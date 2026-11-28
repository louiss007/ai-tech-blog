# 模型推理与推理加速（七）：服务架构、监控与落地建议

> 把技术放回生产环境：架构、指标、顺序和坑
>
> 适合读者：负责推理平台、AI 网关和服务稳定性的架构师与工程师

前面六篇讲原理和技术，这一篇讲怎么把它们组装成一个能上线的服务。

架构怎么分层，指标怎么设，优化按什么顺序做，哪些坑最容易踩。

最后给出一份可以直接拿去开会的落地清单。

## 01 | 架构的九个模块

一个生产级推理服务，通常包含九块。

**API Gateway。** 负责鉴权、租户配额、限流、路由、灰度、审计和计费。限流最好按 Token 数，而不是只按请求数，因为成本在 Token 上。

**Request Scheduler。** 负责优先级队列、准入控制、超时、抢占和动态批处理。它决定过载时是优雅降级还是雪崩。

**Tokenizer Service。** 独立部署，按 CPU 扩缩容。负责模板、分词、截断和常见输入缓存，避免占用 GPU 节点的 CPU。

**Inference Engine。** 模型加载、KV Cache 管理、批调度、采样、流式输出。常见实现有 vLLM、TensorRT-LLM、TGI、SGLang、llama.cpp 等。

**Model Registry。** 管理模型版本、量化版本、tokenizer 版本和推理配置。四者必须绑定，否则线上会出现难以定位的错乱。

**Cache Layer。** Prompt Cache 缓存完整响应，Prefix Cache 缓存公共前缀的 KV，Response Cache 做语义复用。语义缓存要谨慎，可能返回过期答案。

**Observability。** 指标、链路追踪、日志。用 trace_id 串联网关、调度器、分词和引擎，才能定位延迟到底花在哪。

**Autoscaling。** 基于队列长度、TTFT、GPU 利用率、KV 使用率扩缩容，而不是只看 QPS。模型加载慢，需要预热池。

**Safety & Policy。** 输入审核、输出过滤、PII 脱敏、多租户隔离和审计。

![推理服务的九个模块](images/fig13-serving-architecture.png)

*图 13：推理服务的九个模块与主请求路径。*

## 02 | 一个请求的完整路径

1. 客户端通过 HTTPS 或 SSE 发起请求；
2. 网关鉴权、限流、配额检查，注入 trace_id；
3. 调度器入队，按优先级等待；
4. Tokenizer 应用模板、分词、检查长度；
5. 引擎检查 KV 块，分配显存，加入 active batch；
6. Prefill 计算 KV，采样首 Token，流式推送；
7. 每步 Decode 生成一个 Token，完成的请求释放 KV；
8. 返回 usage，记录计费和指标。

这条路径上，任何一段慢，用户看到的都是“模型慢”。

所以监控必须分段，不能只测端到端。

## 03 | 监控指标怎么设

| 层级 | 核心指标 | 告警重点 |
| --- | --- | --- |
| 用户体验 | TTFT、TPOT、P99 | 超过 SLO 持续 5 分钟 |
| 吞吐 | 输出 Token/s、并发数 | 低于容量基线 |
| 资源 | GPU 利用率、显存、KV 使用率 | 显存超 90%，KV 超 85% |
| 成本 | 每千 Token 成本、GPU 利用率 | 环比上涨，长期空闲 |
| 稳定性 | 错误率、超时率、OOM、排队时间 | 超时超 1%，任何 OOM |

设计指标时有四个原则。

**分层。** 用户指标、服务指标、资源指标、成本指标要能互相解释。下层异常要能说明上层为什么变差。

**看分位数。** 所有延迟都看 P50、P95、P99，平均值会掩盖长尾。

**按维度下钻。** 租户、模型、版本、输入长度分桶、输出长度分桶。很多问题只出现在某个桶里。

**告警要有动作。** 每条告警都关联扩容、回滚、限流或降级，否则就是噪音。

## 04 | 优化按什么顺序做

**第一步，定目标。** 是降 TTFT、降 TPOT、提吞吐、降成本，还是支持更长上下文？一次只优化一个主目标。

**第二步，建基准。** 固定模型、量化、引擎版本、输入输出长度分布、并发模式和采样参数。记录 P50、P95、P99 和吞吐。

**第三步，拆瓶颈。** 按网络、排队、分词、Prefill、Decode、后处理拆开，判断主矛盾。

**第四步，选策略。** 不同场景的首选手段完全不同：

| 场景 | 首选 | 避免 |
| --- | --- | --- |
| 短输入高并发 | 连续批处理、多副本 | 投机解码 |
| 长上下文 | Prefix Cache、KV 量化 | 盲目加 batch |
| 长输出 | 连续批处理、投机解码 | 静态 batch |
| 显存不足 | 量化、TP、分页 KV | 提高并发上限 |
| 成本过高 | 小模型路由、缓存、量化 | 单纯降质量 |
| P99 差 | 隔离长请求、超时、限流 | 只看平均值 |

**第五步，回归验证。** 质量、安全、性能、稳定性四类都要测。灰度 1% 到 10% 到 50% 到 100%，设置自动回滚。

![推理优化的闭环](images/fig14-optimization-loop.png)

*图 14：推理优化的五步闭环，真实流量既是起点也是终点。*

## 05 | 六个最常见的误区

**误区一：只看单请求延迟，不看吞吐。**

为了压低单请求延迟用极小 batch，GPU 利用率极低，单位成本高得离谱。应该看 goodput，也就是满足 SLO 的吞吐。

**误区二：只看平均延迟。**

平均 600ms、P99 8 秒的服务，每天仍有大量用户遇到长等待。所有延迟都要看分位数。

**误区三：认为量化一定无损。**

困惑度几乎不变，不代表长上下文、JSON 格式、拒答行为不变。上线前必须做业务回归。

**误区四：盲目增大 batch。**

吞吐上去了，TTFT 和 TPOT 可能崩了。交互流量和批处理流量要分开调度。

**误区五：忽略 KV Cache 和服务层开销。**

容量规划只算权重，上线就 OOM；只盯 GPU，结果时间花在分词、序列化和网关上。

**误区六：没有真实流量基准。**

用固定 512 Token 压测，上线后被长请求和突发流量打崩。压测必须覆盖真实长度分布和 P99 场景。

## 06 | 未来会往哪走

**更高效的注意力。** 滑窗、稀疏、线性注意力、混合架构，目标都是把长上下文的平方成本降下来。

**更省的 KV。** MLA、KV 量化、分层存储、前缀共享、稀疏保留。上下文走向百万级后，KV 会比权重更贵。

**更低精度。** FP8 正在成为默认，INT4 和块级微缩放继续成熟。竞争点从“能不能压”转向“压了业务指标稳不稳”。

**更多 Token 预测。** 投机解码、Medusa、EAGLE、多 Token 预测头，把串行解码变成并行验证。

**模型路由与级联。** 简单问题走小模型，复杂问题升级大模型，用路由降平均成本。

**推理时计算 scaling。** 难题多采样、多验证，简单题少算，把计算花在刀刃上。

**MoE 与 Agent 优化。** 专家并行、All-to-All 通信、跨调用前缀缓存、工具定义压缩，会成为新的优化重点。

**服务标准化。** OpenAI 兼容 API、Kubernetes Operator、标准化指标，让推理服务像普通微服务一样可运维。

## 07 | 给工程团队的十二条建议

1. 先建立端到端基准，再做优化。没有基准的优化都是盲人摸象。
2. 把 TTFT、TPOT、P95 和 Token 吞吐作为核心指标，用 goodput 衡量有效产出。
3. 区分 Prefill 和 Decode 瓶颈，两者优化手段完全不同。
4. 优先用成熟推理引擎，不要从零写 kernel。
5. 长上下文场景先算清 KV 占用和最大并发，再决定量化、分页和缓存。
6. 高并发场景优先做连续批处理和准入控制。
7. 量化上线前必须做业务质量回归，灰度并保留回滚。
8. 用真实请求长度分布压测，覆盖 P99 长度和突发流量。
9. 设置队列上限、最大输出 Token 和超时，快速失败优于无限排队。
10. 多租户服务必须做限流、配额和优先级隔离。
11. Agent 场景按任务统计总调用成本，而不是只看单次调用。
12. 监控 OOM、超时、排队时间和 P99，每条告警都要有动作。

如果只能记住一句话：

**推理优化的目标，不是让某个 benchmark 更快，而是在真实流量下，用最低的成本稳定满足用户体验。**

## 参考文献

1. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017.
2. Pope, R., et al. Efficiently Scaling Transformer Inference. MLSys 2023.
3. Dao, T., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS 2022.
4. Dao, T. FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning. 2023.
5. Kwon, W., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
6. Yu, G.-I., et al. Orca: A Distributed Serving System for Transformer-Based Generative Models. OSDI 2022.
7. Agrawal, A., et al. Taming Throughput-Latency Tradeoff in LLM Inference with Sarathi-Serve. OSDI 2024.
8. Leviathan, Y., et al. Fast Inference from Transformers via Speculative Decoding. ICML 2023.
9. Frantar, E., et al. GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers. ICLR 2023.
10. Lin, J., et al. AWQ: Activation-aware Weight Quantization for LLM Compression and Acceleration. MLSys 2024.
11. Xiao, G., et al. SmoothQuant: Accurate and Efficient Post-Training Quantization for Large Language Models. ICML 2023.
12. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. 2024.
