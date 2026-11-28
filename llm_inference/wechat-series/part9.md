# 模型推理与推理加速（九）：并发、长上下文与前缀，差距在哪

> 单请求打平，不代表服务能力打平。真正决定成本的是并发、长上下文和前缀复用。
>
> 适合读者：正在做容量规划、SLO 设计和推理成本优化的工程师

上一篇看到：单请求三个引擎都在 56 tok/s，llama.cpp 31.9，原生 PyTorch 27.1。

这一篇把并发拉高，再看长上下文、前缀复用和输出一致性。

## 01 | 并发：曲线几乎重合

| 栈 | 并发 1 | 并发 32 |
| --- | ---: | ---: |
| vLLM | 56.6 | 915.5 |
| SGLang | 56.2 | 905.7 |
| TensorRT-LLM | 56.1 | 876.3 |
| llama.cpp | 31.9 | 459.3 |
| 原生 PyTorch | 27.1 | — |

单位是输出 tokens/s。

![输出吞吐随并发变化](images/fig16-throughput.png)

*图 16：输入 512 / 输出 256。三个引擎的曲线几乎重合，llama.cpp 只有约一半，原生 PyTorch 只有 c1 一个点。*

32 并发时，vLLM 比 SGLang 高 1.1%，比 TensorRT-LLM 高 4.5%。这个差距远小于很多对比文章里的“1.5–2 倍”。

原因是三个引擎都做了连续批处理：把多个请求的 decode 合成一个 batch，摊薄权重读取。batch 越大，单位 token 的权重读取越少，吞吐才从 56 涨到 900。

PagedAttention 让 KV 按块分配，避免显存碎片，才能把 batch 做大；没有它，KV 很快就被碎片撑爆，batch 上不去。

为什么 32 并发只有 900，而不是线性 56×32=1792？因为 batch 越大，单 token 计算越接近算力上限，KV 读取、调度和采样也都有开销；曲线在 c16 之后开始变平。

llama.cpp 也有连续批处理，但它是 layer split，每个时刻只有一张卡算当前层，没有 TP=2 的并行度，32 并发只到 459 tok/s。

原生 PyTorch 没有连续批处理，也没有跨请求 KV 复用；32 并发需要多份模型或多进程，24GB×2 放不下，所以只测 c1。

llama.cpp 的 459 也不是线性外推的结果：它同样受 batch、KV 和层间通信限制，只是限制比三个引擎更早出现。

## 02 | 交互式 SLO：都停在 8 并发

峰值吞吐不是选型的唯一指标。聊天类应用更关心：TTFT P95 不超过 1 秒时，能跑多大吞吐？这个指标叫 goodput，即满足 SLO 的吞吐。

| 栈 | 最高并发 | 输出 tok/s |
| --- | ---: | ---: |
| vLLM | 8 | 375.2 |
| SGLang | 8 | 376.5 |
| TensorRT-LLM | 8 | 363.2 |
| llama.cpp | 4 | 113.0 |
| 原生 PyTorch | 1 | 27.1 |

![TTFT 随并发变化](images/fig17-ttft.png)

*图 17：llama.cpp 的 TTFT 在 c8 之后迅速恶化；原生 PyTorch 只有 c1。*

三个引擎都停在 8 并发：c8 的 TTFT P95 是 662–676 ms，c16 就超过 1.1 秒。请求一排队，首字体验就崩了；吞吐还在涨，但已经没有意义。

也就是说，这套 2×4090 上，交互式 SLO 的“安全吞吐”约 360–377 tok/s，而不是 900 tok/s 的峰值。

900 tok/s 对应的是 2.3–2.6 秒的 TTFT，更适合离线批处理，或者对首字延迟不敏感的异步任务。

llama.cpp 在同样 SLO 下只到 c4 的 113 tok/s；原生 PyTorch 只有 c1 的 27 tok/s。

如果把 SLO 放宽到 2 秒，三个引擎能跑到 c16，约 600 tok/s；SLO 越松，可用吞吐越高。容量规划必须先定 SLO，再看吞吐。

## 03 | 长上下文：TensorRT-LLM 最吃亏

| 栈 | 4K 输入 c1 | 4K 输入 c4 |
| --- | ---: | ---: |
| vLLM | 705 ms | 2157 ms |
| SGLang | 683 ms | 2635 ms |
| TensorRT-LLM | 909 ms | 3495 ms |
| llama.cpp | 895 ms | 2865 ms |
| 原生 PyTorch | 473 ms | — |

单位是 TTFT P95，输入 4096、输出 128。

长上下文是 prefill 密集场景，TTFT 主要由 prefill 的算力和 attention 实现决定。Prefill 是矩阵乘，计算密集；Decode 是逐 token 生成，显存带宽密集。上下文越长，prefill 占比越高。

单请求下，SGLang 最低（683 ms），vLLM 次之（705 ms），TensorRT-LLM 最高（909 ms），差距约 33%。

到 4 并发，差距拉大：vLLM 2157 ms，SGLang 2635 ms，TensorRT-LLM 3495 ms。

TensorRT-LLM 在这组测试里没有占到便宜，可能原因有三个：

1. 它用的是 1.x 的 PyTorch 后端，不是 `trtllm-build` 预编译 engine；
2. 4090 没有 P2P，TP=2 的 all-reduce 走 PCIe，长序列 prefill 的通信占比更高；
3. 它的 chunked prefill 默认关闭，4K 输入一次性 prefill，调度灵活性不如另外两家。chunked prefill 把长 prompt 切成小块，和 decode 交错调度，能降低尾延迟。

llama.cpp 的长上下文 TTFT 介于 SGLang 和 TensorRT-LLM 之间，但 decode 只有 26.5 / 62.6 tok/s，明显低于三个引擎。

原生 PyTorch 的 prefill 很快（473 ms），但 128 个输出 token 的 decode 只有 19.5 tok/s，长上下文会被 decode 拖住。

长上下文场景要同时看 TTFT 和输出吞吐：c4 的吞吐只有 c1 的 2.3 倍，但 TTFT 翻了 3 倍，不能只看其中一个。

## 04 | 前缀复用：都有效

| 栈 | 冷启动 | 命中缓存 |
| --- | ---: | ---: |
| vLLM | 375 ms | 52.1 ms |
| SGLang | 377 ms | 48.5 ms |
| TensorRT-LLM | 366 ms | 52.8 ms |
| llama.cpp | 595 ms | 63.5 ms |

测试用 2048 token 共享前缀 + 64 token 后缀，单位是 TTFT。命中后 prefill 只算新增的 64 token，KV 直接复用；冷启动要算 2048 token，所以差 7 倍。

三个引擎都把冷启动从 366–377 ms 降到 48–53 ms，加速 6.9–7.8 倍；llama.cpp 从 595 ms 降到 63.5 ms，加速 9.37 倍。

这个结果和很多人的直觉不太一样：SGLang 的 RadixAttention 并没有在“单一共享前缀”上拉开明显差距。

原因是 vLLM 的 APC 也是按 block 哈希复用 KV，单个固定前缀正好是它最容易命中的情况；TensorRT-LLM 的 `enable_block_reuse` 默认开启，也能命中。vLLM 按 block 哈希，SGLang 按 radix tree；单前缀两者都能命中，多前缀/多轮时树形结构更有优势。

三家的差距只有 3–4 ms（约 7%）。真正决定收益的是“前缀能不能稳定复用”，而不是“用哪家的前缀树”。

SGLang 的优势要在更复杂的场景才会显现：多个不同前缀、多轮对话中前缀逐步增长、Agent 反复追加工具结果。这些场景本文没有测，不能据此说 SGLang 的前缀缓存“更强”。

前缀缓存也要占显存：缓存越长，能留给并发请求的 KV 越少。生产环境要按命中率和并发量权衡，不能无限开缓存。

## 05 | 输出一致性：同一个模型，不同 token

固定 8 个 prompt、温度 0、每个输出 128 token，对比贪心输出：

| 对比 | 完全一致 | 平均公共前缀 |
| --- | ---: | ---: |
| vLLM vs SGLang | 0/8 | 17.4 token |
| vLLM vs TensorRT-LLM | 0/8 | 17.4 token |
| vLLM vs llama.cpp | 0/8 | 17.8 token |
| SGLang vs TensorRT-LLM | 2/8 | 85.2 token |
| TensorRT-LLM vs llama.cpp | 1/8 | 67.4 token |

vLLM 和另外三家的输出平均在 17 个 token 左右开始分叉；SGLang、TensorRT-LLM、llama.cpp 彼此更接近。

原因是它们的 attention 实现更接近：SGLang 用 FlashInfer，TensorRT-LLM 用 TRTLLM attention，llama.cpp 用 ggml CUDA kernel；vLLM 用 FlashAttention 2，数值路径差异最大。

这不是“谁抄错了”，而是数值路径不同：同样的 BF16 权重，不同 attention 后端、不同 all-reduce 顺序、不同 logits 处理，都会让最后一个 bit 不同。贪心解码会把极小的差异放大成不同的 token。

对工程的含义：

- 不要把“换引擎”当成无损替换；
- 需要 token 级复现的场景，要固定引擎、版本和后端；
- 换引擎后要重新跑质量评估；
- 需要 token 级复现的场景，要固定引擎、版本和后端。

最后提醒：本文只测 BF16 dense 14B、单机双卡；量化、MoE、多机会改变排序。

## 06 | 下一篇

下一篇看框架之外：llama.cpp 和原生 PyTorch，不用框架到底会损失什么。

*下一篇：不用框架也能跑，但代价在并发。*

## 参考文献

1. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
2. Zheng et al. SGLang: Efficient Execution of Structured Language Model Programs. NeurIPS 2024.
3. vLLM 官方文档：Prefix Caching 与 Continuous Batching。
4. SGLang 官方文档：RadixAttention 与调度参数。
