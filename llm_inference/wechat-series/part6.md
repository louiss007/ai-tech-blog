# 模型推理与推理加速（六）：高吞吐服务，连续批处理、分页 KV 与投机解码

> 模型不变，吞吐为什么能差好几倍？
>
> 适合读者：做推理引擎选型、调度优化和高并发服务的同学

同样一个模型，同样一张卡，有的服务只能跑几十并发，有的能跑几百。

差距往往不在模型，而在服务层：怎么拼 batch，怎么管 KV，怎么调度请求。

这一篇讲四个关键机制：连续批处理、分块 Prefill、PagedAttention、投机解码，最后给出并行策略和一段调度伪代码。

## 01 | 静态 batch 的问题

最朴素的批处理是“攒一批，一起跑完”。

```text
batch = [req1, req2, req3]
for step in range(max_len):
    out = model(batch)
```

问题很明显：

- 请求到达时间不同，先到的要等后到的；
- 输入输出长度不同，短请求完成后位置仍被占着；
- 一个长请求拖慢整个 batch；
- 不适合流式输出，用户要等整批结束。

静态 batch 的完成时间，由最慢的请求决定。

## 02 | Dynamic Batching 的局限

Dynamic Batching 在短时间窗口内收集请求，凑一批执行。

它适合 Embedding、分类、短文本生成这类一次性前向任务。

但对长输出生成不够好：batch 内请求的完成时间差异很大，短请求早完成却要等长请求；窗口本身也增加延迟。

它是“请求级”批处理，不是“迭代级”批处理。

## 03 | Continuous Batching

连续批处理把调度粒度从“请求”降到“迭代”。

每个 Decode step 开始时：

- 完成的请求移出 batch；
- 等待的请求在显存允许时加入；
- 然后在当前 batch 上执行一步。

batch 的组成每个 Token 都可能变化，GPU 几乎不会因为等某个请求结束而空转。

它需要三个配套能力：

1. KV Cache 支持非连续分配，否则动态加入会产生严重碎片；
2. 每步有 Token 预算，防止长 Prompt 撑爆显存；
3. 支持优先级和抢占，防止一个大客户饿死其他人。

连续批处理是高吞吐 LLM 服务的基础。

它把“batch 完成时间由最慢请求决定”，变成了“每个 step 都尽量满载”。

![静态 batch 与连续批处理](images/fig11-continuous-batching.png)

*图 11：静态 batch 的槽位空转，对比连续批处理的动态补位。*

## 04 | Chunked Prefill

连续批处理解决了 Decode 的动态性，但 Prefill 仍可能阻塞。

一个 32K Token 的长 Prompt，Prefill 可能要几百毫秒甚至数秒。这段时间其他请求的 Decode 被推迟，TPOT 出现尖峰。

分块 Prefill 把长 Prompt 切成多块，每块和当前 Decode 请求一起调度。

结果是：长请求的 TTFT 略增，但其他请求的 TPOT 更稳定，整体 P99 明显改善。

这是一个典型的取舍：牺牲一点单请求指标，换系统长尾稳定。

## 05 | PagedAttention

PagedAttention 借鉴操作系统分页，管理 KV Cache。

做法是：

- 把 KV 切成固定大小的 block，比如 16 个 Token；
- 每个序列维护 block table，记录逻辑块到物理块的映射；
- 物理块按需分配，不要求连续；
- 序列结束就释放，块可以被其他请求复用。

收益有四个：

**碎片接近零。** 传统预分配按最大长度留空间，浪费严重；分页只浪费最后一个块的尾部。

**支持更灵活的 batch。** 新请求可以在任意 step 加入，只要有空闲块。

**支持前缀共享。** 相同前缀的序列指向同一组物理块，通过引用计数和写时复制管理。

**支持抢占。** 换出时只记录 block table，恢复时重新映射。

结合连续批处理，显存利用率可以从六七成提升到接近满载，直接转化为更大的 batch 和更高的吞吐。

vLLM 是这套方案的代表实现，其论文对分页 KV 和共享机制有详细描述。

要注意边界：PagedAttention 主要解决显存管理和调度，不改变注意力数学；它需要配套的分页注意力 kernel；block 太大浪费尾部，太小增加元数据开销，需要按负载调优。

![PagedAttention 的块表](images/fig12-paged-attention.png)

*图 12：逻辑块通过 block table 映射到物理块，共享前缀只存一份。*

## 06 | 投机解码

投机解码利用“小模型生成快、大模型验证可并行”。

流程是：

1. 小模型快速生成 γ 个候选 Token；
2. 大模型对 γ+1 个位置做一次前向；
3. 从左到右比较，接受匹配的 Token；
4. 第一个不匹配的位置，从大模型分布重新采样；
5. 被接受的 Token 直接输出，进入下一轮。

标准实现下，输出分布与大模型单独采样完全一致。

所以它是无损加速，不是用质量换速度。

为什么能快？

小模型生成 γ 个 Token 很便宜；大模型验证 γ 个 Token 只需要一次前向，形状接近 Prefill，GPU 利用率高。

若接受率为 α，草稿长度为 γ，每次验证的期望接受 Token 数为：

```text
E = (1 - α^(γ+1)) / (1 - α)
```

γ=5、α=0.8 时，E 约 3.7。若草稿成本是大模型单步的 20%，加速比约 3 倍。

实际受 batch、调度和验证开销影响，常见在 1.5 到 3 倍。

适用场景：

- 输出较长；
- 小模型和大模型分布接近；
- 对质量要求高，但希望降延迟；
- GPU 还有闲置算力。

局限也很明显：

- 需要额外模型或额外训练；
- 接受率不稳定，温度越高通常越低；
- 短输出收益有限；
- 高并发下可能降低吞吐，因为它用更多计算换延迟；
- 和连续批处理的变长验证调度复杂。

一个务实建议：先把 Prefill、KV Cache、批处理做好，再考虑投机解码。

前者是把利用率从 20% 提到 70%，后者是在 70% 上再挤一点延迟。

## 07 | 并行策略怎么选

| 策略 | 适合 | 主要代价 |
| --- | --- | --- |
| 张量并行 TP | 单机多卡，模型单机放不下 | 每层通信，受互联带宽限制 |
| 流水线并行 PP | 超大模型跨节点 | 气泡，单请求延迟高 |
| 数据并行 DP | 模型可单机容纳，高吞吐 | 需要负载均衡 |
| 专家并行 EP | 超大 MoE | All-to-All 通信，负载不均 |

工程上的常见组合：

- 中小模型：多副本 DP 加连续批处理；
- 70B 级：单机 TP=8，机间 DP；
- 数百 B 级：TP 乘 PP，或 MoE 用 EP；
- 超长上下文：TP 加序列并行，配合分页 KV；
- 大规模服务：Prefill 池和 Decode 池分离。

## 08 | 一段简化调度伪代码

```python
while running:
    budget = MAX_TOKENS

    # 1. 准入：显存够就加入
    while waiting and budget > 0:
        req = waiting[0]
        if not kv.can_alloc(req):
            break
        kv.alloc(req)
        active.append(req)
        waiting.pop(0)

    # 2. Prefill：长请求分块
    for req in active:
        if req.state == "PREFILL":
            n = min(req.rest, CHUNK)
            engine.prefill(req, n)
            req.rest -= n
            budget -= n
            if req.rest == 0:
                req.state = "DECODE"

    # 3. Decode：每请求一个 Token
    for req in active:
        if req.state == "DECODE":
            tok = engine.decode_one(req)
            stream(req, tok)

    # 4. 清理：释放 KV
    for req in list(active):
        if req.done() or req.timeout():
            kv.free(req)
            active.remove(req)
```

这段伪代码省略了分布式执行、抢占、前缀缓存和采样约束，但骨架就是连续批处理：

每一轮迭代，动态决定“这一轮算哪些请求的哪些 Token”。

## 09 | 小结

连续批处理决定 GPU 利用率，分页 KV 决定显存利用率，分块 Prefill 决定长尾稳定性，投机解码决定串行解码还能不能更快。

它们解决的是不同层面的问题，组合起来才是高吞吐服务。

下一篇讲服务化和落地：架构怎么分层，指标怎么监控，优化按什么顺序做，以及最常见的几个坑。

*下一篇：服务架构、监控指标与落地建议*

## 参考文献

1. Yu, G.-I., et al. Orca: A Distributed Serving System for Transformer-Based Generative Models. OSDI 2022.
2. Kwon, W., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
3. Agrawal, A., et al. Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve. OSDI 2024.
4. Leviathan, G., et al. Fast Inference from Transformers via Speculative Decoding. ICML 2023.
5. Chen, C., et al. Accelerating Large Language Model Decoding with Speculative Sampling. arXiv:2302.01318, 2023.
6. Cai, T., et al. Medusa: Simple LLM Inference Acceleration Framework with Multiple Decoding Heads. arXiv:2401.10774, 2024.
7. Li, Y., et al. EAGLE: Speculative Sampling Requires Rethinking Feature Uncertainty. ICML 2024.
8. Shoeybi, M., et al. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. arXiv:1909.08053, 2019.
9. Huang, Y., et al. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019.
10. Lepikhin, D., et al. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR 2021.
