# 模型推理与推理加速（四）：推理慢在哪？五层瓶颈与一张排查表

> 不要问“为什么慢”，要问“慢在哪一段”
>
> 适合读者：正在排查线上延迟、吞吐和 OOM 问题的工程师

“推理太慢了。”

这句话不是诊断，只是症状。

同样表现为慢，可能是排队、Tokenization、Prefill、Decode、后处理，也可能是网络或网关。不同原因对应完全不同的优化手段，方向错了，投入越多越糟。

这一篇把推理性能拆成五层：计算、显存、带宽、调度、服务。最后给出一张症状对照表。

## 01 | 计算瓶颈

计算瓶颈主要出现在 Prefill 和高并发 Decode。

四个热点：

- 矩阵乘法：QKV 投影、输出投影、FFN 线性层；
- FFN：参数量约占 2/3，Prefill 的绝对大头；
- Attention：短上下文占比小，长上下文按平方增长；
- 输出层：词表很大时，Decode 每步都要算一遍。

判断方法：看 GPU 的 SM 利用率、Tensor Core 利用率、MFU。

如果 MFU 高但延迟仍高，说明计算量本身太大，要考虑更小模型、FP8、缩短上下文，而不是继续堆卡。

## 02 | 显存容量瓶颈

显存占用不是只有权重：

```text
总显存 ≈ 权重 + KV Cache + 激活
        + 工作区 + 框架开销 + 碎片
```

- 权重：参数量乘精度字节数，70B FP16 约 140GB；
- KV Cache：长上下文和高并发下可能超过权重；
- 激活：Prefill 时较大，Decode 时很小；
- 工作区：cuBLAS workspace、通信 buffer、CUDA Graph 空间；
- 碎片：静态和动态分配都会产生。

工程上通常要预留 10% 到 20% 的显存余量。

“显存利用率 95%”不是好事，而是事故前兆。长请求或流量尖峰一来，就是 OOM。

## 03 | 显存带宽瓶颈：Decode 的核心

这是最容易被误判的一层。

FP16、batch=1 时，每生成一个 Token，要读取全部权重 `2P` 字节，计算 `2P` FLOPs，算术强度约 1 FLOP/byte。

H100 的 BF16 算力约 989 TFLOPS，HBM 带宽约 3.35TB/s，机器平衡点约 295 FLOP/byte。

单请求 Decode 的算术强度只有平衡点的 1/300。GPU 99% 以上的算力在闲置，时间花在等显存。

怎么判断？

**GPU 利用率很低，显存带宽利用率很高，TPOT 下不去。**

这时加算力没用，应该优先量化、GQA、减少 KV 读取、增大 batch。

增大 batch 能让权重读一次服务多个 Token，提升算术强度。但 batch 受 KV 容量限制，也会增加单步时间。

这就是吞吐和延迟的根本张力。

## 04 | 调度瓶颈

请求一异构，调度就难。

**长度差异。** 一个 8K 输入、2K 输出的请求，和一个 200 输入、50 输出的请求放一起，短请求要等长请求。

**队头阻塞。** 静态 batch 的完成时间由最慢的请求决定，短请求的用户体验被牺牲。

**动态拼批。** 请求到达时间不同、长度不同，如何在不浪费显存的前提下拼 batch，是在线装箱问题。

**流式输出。** 每个 Token 都要及时推送，调度器不能靠“攒一批再返回”来优化。

**抢占恢复。** 显存不足时要换出请求，恢复时还要保证状态一致。

判断方法：看 queue time 占总延迟的比例。

如果 P99 主要是排队，优先扩容或改调度，而不是优化模型。

## 05 | 服务层瓶颈

模型之外的环节，在高 QPS 下经常成为主角：

- 网络延迟：跨地域、TLS 握手、HTTP 配置不当；
- 序列化：大 JSON 的解析和生成；
- Tokenizer：正则分词、特殊 Token、超长文本分块；
- 网关：鉴权、限流、日志、审计串行执行；
- 负载均衡：按连接数而不是按负载分发；
- 多租户：一个大客户的批量任务挤占所有人。

一个常见现象：GPU 利用率不高，但 P99 很高。

原因往往不是模型慢，而是 GPU 在等 CPU，或者请求在网关排队。

## 06 | 端到端延迟怎么拆

排查第一步，永远是把延迟拆开：

```text
E2E = 网络
    + 网关排队
    + 鉴权
    + Tokenization
    + 调度排队
    + Prefill
    + Decode
    + 后处理
    + 网络回传
```

具体做法：

1. 在客户端、网关、引擎三处打时间戳，用 trace_id 串联；
2. 每个阶段分别统计 P50、P95、P99；
3. Prefill 和 Decode 分开计时；
4. 区分模型时间和非模型时间；
5. 在真实流量分布下压测。

举个例子。

一次请求端到端 3.2 秒，其中网关排队 300ms、分词 20ms、调度排队 200ms、Prefill 400ms、Decode 2.2 秒、后处理 30ms、网络 50ms。

结论很清楚：Decode 占 69%，排队也占了 500ms。

先优化 Decode，比如量化和批处理；再处理排队，比如扩容和调度。这比直接换模型更有效。

如果非模型时间超过 20%，先优化服务层，收益通常比换模型更快。

![延迟拆解](images/fig07-latency-breakdown.png)

*图 7：3.2 秒请求的延迟拆解，Decode 约占七成。*

## 07 | 症状对照表

| 现象 | 最可能原因 | 优先动作 |
| --- | --- | --- |
| TTFT 高，TPOT 正常 | 排队、分词、Prefill | 看 queue time，开 Prefix Cache |
| TTFT 正常，TPOT 高 | Decode 带宽、KV 读取 | 量化，增大 batch，查 GQA |
| 两者都高，GPU 利用率低 | 调度、批处理不足 | 上连续批处理，查 batch 组成 |
| P99 远高于 P50 | 长请求、队头阻塞、抖动 | 隔离长请求，限制输出长度 |
| 周期性 OOM | KV 峰值、碎片 | 分页 KV，限并发，留余量 |
| 吞吐上不去但延迟正常 | 并发不足、限流、负载不均 | 提并发，查负载均衡 |
| GPU 利用率低但带宽高 | Decode 带宽瓶颈 | 量化权重和 KV |

这张表不能替代 tracing，但能帮你快速缩小范围。

![五层瓶颈](images/fig08-five-bottlenecks.png)

*图 8：五层瓶颈的排查顺序，从用户等待查到资源占用。*

## 08 | 排查顺序

建议按这个顺序走：

1. 先看 queue time，确认是不是容量或调度问题；
2. 再看 Tokenization 和网关，排除非模型开销；
3. 再看 Prefill 和 Decode 的占比；
4. 最后看 GPU 利用率和显存带宽，判断是算力还是带宽；
5. 用真实长度分布复现，不要只用固定 512 Token 的合成请求。

很多“模型慢”的案子，最后发现是排队、分词或序列化。

还有一个扩容判断：如果 queue time 高、GPU 利用率也高，说明容量真的不够，扩容是对的；如果 queue time 高但 GPU 利用率低，说明调度或服务层有问题，扩容只是把浪费放大。

先把账算清，再谈优化。

## 09 | 小结

计算、显存容量、显存带宽、调度、服务，是五层不同的瓶颈。

Prefill 更多受算力限制，Decode 更多受带宽限制，长上下文受容量限制，高并发受调度限制，高 QPS 受服务层限制。

下一篇进入加速技术：量化和 FlashAttention，分别解决带宽和注意力 IO 的问题。

*下一篇：加速技术全景，从量化到 FlashAttention*

## 参考文献

1. Pope, R., et al. Efficiently Scaling Transformer Inference. MLSys 2023.
2. Yu, G.-I., et al. Orca: A Distributed Serving System for Transformer-Based Generative Models. OSDI 2022.
3. Kwon, W., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
4. Agrawal, A., et al. Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve. OSDI 2024.
5. Zhong, Y., et al. DistServe: Disaggregating Prefill and Decoding for Goodput-optimized Large Language Model Serving. OSDI 2024.
6. Qin, R., et al. Mooncake: A KVCache-centric Disaggregated Architecture for LLM Serving. arXiv:2407.00079, 2024.
