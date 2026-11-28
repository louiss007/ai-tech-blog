# 模型推理与推理加速（八）：五个推理栈实战，从单请求到选型

> 同一台机器、同一个模型、同一组请求，vLLM、SGLang、TensorRT-LLM、llama.cpp 和原生 PyTorch 到底差多少？
>
> 适合读者：正在选推理框架、准备压测或做技术选型的工程师

前七篇讲原理，这一篇开始动手。

网上对比文章很多，但口径经常不同：模型不一样、精度不一样、并发不一样，有的只测单请求，有的只测峰值吞吐。

这次把五个栈放在同一台机器上，用同一套客户端跑同一组请求。

先给结论：单请求下，框架之间的差距只有约 2 倍；到 32 并发，差距才真正拉开；不用框架也能跑，但代价在并发。

## 01 | 五个栈，一张卷子

五个栈分别是：

- vLLM 0.19.1，PagedAttention + 连续批处理；
- SGLang 0.5.23，RadixAttention + 前缀缓存；
- TensorRT-LLM 1.2.1，PyTorch 后端；
- llama.cpp b9299，BF16 GGUF，layer split；
- 原生 PyTorch + Transformers，`device_map="auto"`。

前三个是服务端引擎，默认按 TP=2 跑；llama.cpp 把整层分到两张卡；原生 PyTorch 按层切分，做 layer pipeline。

前三个引擎和 llama.cpp 都支持 OpenAI 兼容接口；原生 PyTorch 没有服务层，单独用 `native_bench.py` 在进程内计时。

测试环境：

| 项目 | 配置 | 说明 |
| --- | --- | --- |
| GPU | 2 × RTX 4090 24GB | 无 NVLink，P2P 不可用 |
| 模型 | Qwen2.5-14B-Instruct | BF16，8K 上下文 |
| 请求 | 512 输入 / 256 输出 | 温度 0，强制输出 256 |
| 并发 | 1 / 2 / 4 / 8 / 16 / 32 | 每点先 warmup |
| 指标 | TTFT / ITL / 输出吞吐 | 同时看 P50 与 P95 |

为什么选 14B？它是单机双卡能放下的典型尺寸：BF16 权重约 28GiB，TP=2 后每卡 14GiB，剩下的显存留给 KV Cache 和 CUDA Graph。7B 单卡就能跑，看不出 TP 的差异；70B 又需要更多卡，变量太多。

公平性上尽量压变量：同一个模型目录、同一份 BF16 权重、温度 0、固定输入输出长度；除前缀复用外，每个请求用不同片段，避免命中前缀缓存；每点先 warmup 再计时；同一时间只启动一个栈，独占两张卡。

三个引擎的 `max_model_len=8192`；llama.cpp 用 32K 总上下文、32 个 slot；原生 PyTorch 只测并发 1。

所有请求走 OpenAI 兼容的 `/v1/completions`，客户端完全一致：

```python
from openai import OpenAI

client = OpenAI(base_url=URL, api_key="EMPTY")
resp = client.completions.create(
    model=MODEL,
    prompt=PROMPT,
    max_tokens=256,
    temperature=0,
    extra_body={"ignore_eos": True},
)
```

`ignore_eos` 用来避免模型提前结束，保证每个请求都输出 256 个 token。

## 02 | 单请求：三个引擎几乎打平

| 栈 | 输出 tok/s | TTFT P50 |
| --- | ---: | ---: |
| vLLM | 56.6 | 102 ms |
| SGLang | 56.2 | 104 ms |
| TensorRT-LLM | 56.1 | 104 ms |
| llama.cpp | 31.9 | 123 ms |
| 原生 PyTorch | 27.1 | 57 ms |

![五种栈的单请求对比](images/fig15-five-stacks.png)

*图 15：输入 512 / 输出 256 / 并发 1。三个引擎几乎重合，llama.cpp 和原生 PyTorch 的 decode 明显更慢。*

三个服务端引擎的输出都在 56 tok/s 左右，差距不到 1%。这个差距在单次压测的噪声范围内，不能据此说谁更快。

llama.cpp 这里用 BF16 GGUF，而不是常见的 Q4_K_M，是为了和三个引擎的 BF16 精度对齐；量化版本会把权重读取量降到约 1/4，结论会完全不同，后面会单独说。

llama.cpp 是 31.9 tok/s，约为引擎的 56%；原生 PyTorch 是 27.1 tok/s，约为 48%。

TTFT 反而很接近：三个引擎 102–104 ms，llama.cpp 123 ms，原生 PyTorch 57 ms。

原生 PyTorch 的 57 ms 不能直接比：它是在进程内用 `LogitsProcessor` 打的点，不包含 HTTP 和 detokenization；三个引擎的 TTFT 是首 chunk 到达客户端。

真正能说明问题的是 ITL：三个引擎 17 ms 左右，llama.cpp 30.9 ms，原生 PyTorch 36.7 ms。

TTFT 是“多久看到第一个字”，ITL 是“字蹦得多快”，输出吞吐是“一秒能产多少字”。三个指标分别对应首字体验、流式体验和容量。

单次压测的 P95 很容易被一两个离群值主导。比如 SGLang 在 c1 出现过一次 4.9 秒的 CUDA Graph 抖动，P99 被拉到 3434 ms，但 P50 仍是 103.7 ms。所以同时看 P50 和 P95，并说明离群值。

也不要只看平均值：平均值会把长尾摊平，用户感知到的往往是 P95 和 P99。

**为什么单请求差不大？** 并发 1 时，decode 每生成一个 token，都要把两张卡合计约 28GiB 的 BF16 权重从显存读一遍。

瓶颈是显存带宽，不是调度器。

三个引擎都做了算子融合和 KV Cache，但谁也无法把 28GiB 的读取量变少，所以单请求吞吐自然接近。

以 4090 约 1TB/s 的显存带宽估算，单卡读 14GiB 权重，理论上限约 70 token/s；TP=2 把权重分到两张卡，实际 56 tok/s 已经利用了约 80% 的带宽。这个估算不精确，但能解释为什么三个引擎都卡在 56 附近。反过来，单请求吞吐也有上限：调度器再优化，也突破不了显存带宽。

llama.cpp 和原生 PyTorch 更慢，是因为它们没有 tensor parallel：llama.cpp 的 layer split 每个时刻只有一张卡算当前层；原生 PyTorch 的 `device_map` 是逐层 pipeline，每生成一个 token 激活要跨卡往返。

这解释了一个常见误区：单请求跑分接近，不代表服务能力接近。引擎的价值要到并发才体现。

**指标怎么读？** 建议按三个顺序：

1. 先看单请求：确认模型能不能跑、精度对不对、显存够不够；
2. 再看 SLO 下的并发：TTFT P95 能不能压在 1 秒内，这时吞吐才有意义；
3. 最后看峰值吞吐：它对应的是 2 秒以上的首字，适合离线批处理。

只拿峰值吞吐做选型，很容易选到一个“跑分高、体验差”的配置。

对聊天类应用，TTFT P95 不超过 1 秒是更常见的约束；对离线摘要、批量标注，峰值吞吐才更重要。

**先记住三组数字。** 第一组，单请求输出吞吐：三个引擎约 56 tok/s，llama.cpp 31.9，原生 PyTorch 27.1。第二组，32 并发输出吞吐：vLLM 915、SGLang 906、TensorRT-LLM 876、llama.cpp 459 tok/s；原生 PyTorch 没有连续批处理，无法直接服务。第三组，前缀命中后的 TTFT：三个引擎 48–53 ms，llama.cpp 63.5 ms；冷启动都在 366–595 ms。

最后提醒：这是两张消费级 4090，没有 NVLink。换到 H100/B200，绝对值会变，排序也可能变；本文的结论只适用于这套硬件和这个模型。

## 03 | 并发：曲线几乎重合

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

llama.cpp 也有连续批处理，但它是 layer split，每个时刻只有一张卡算当前层，没有 TP=2 的并行度，32 并发只到 459 tok/s。它的 459 也不是线性外推的结果：它同样受 batch、KV 和层间通信限制，只是限制比三个引擎更早出现。

原生 PyTorch 没有连续批处理，也没有跨请求 KV 复用；32 并发需要多份模型或多进程，24GB×2 放不下，所以只测 c1。

## 04 | 交互式 SLO：都停在 8 并发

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

## 05 | 长上下文：TensorRT-LLM 最吃亏

| 栈 | 4K 输入 c1 | 4K 输入 c4 |
| --- | ---: | ---: |
| vLLM | 705 ms | 2157 ms |
| SGLang | 683 ms | 2635 ms |
| TensorRT-LLM | 909 ms | 3495 ms |
| llama.cpp | 895 ms | 2865 ms |
| 原生 PyTorch | 473 ms | — |

单位是 TTFT P95，输入 4096、输出 128。

![长上下文 4K 输入的 TTFT](images/fig18-long-context.png)

*图 18：长上下文下，llama.cpp 的 TTFT 不算最差，但输出吞吐只有三个引擎的六成左右。*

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

## 06 | 前缀复用：都有效

| 栈 | 冷启动 | 命中缓存 |
| --- | ---: | ---: |
| vLLM | 375 ms | 52.1 ms |
| SGLang | 377 ms | 48.5 ms |
| TensorRT-LLM | 366 ms | 52.8 ms |
| llama.cpp | 595 ms | 63.5 ms |

测试用 2048 token 共享前缀 + 64 token 后缀，单位是 TTFT。命中后 prefill 只算新增的 64 token，KV 直接复用；冷启动要算 2048 token，所以差 7 倍。

![前缀复用：冷启动 vs 命中缓存](images/fig19-prefix-cache.png)

*图 19：llama.cpp 的前缀缓存也能把 TTFT 降到 63.5 ms，但冷启动比三个引擎更高。*

三个引擎都把冷启动从 366–377 ms 降到 48–53 ms，加速 6.9–7.8 倍；llama.cpp 从 595 ms 降到 63.5 ms，加速 9.37 倍。

这个结果和很多人的直觉不太一样：SGLang 的 RadixAttention 并没有在“单一共享前缀”上拉开明显差距。

原因是 vLLM 的 APC 也是按 block 哈希复用 KV，单个固定前缀正好是它最容易命中的情况；TensorRT-LLM 的 `enable_block_reuse` 默认开启，也能命中。vLLM 按 block 哈希，SGLang 按 radix tree；单前缀两者都能命中，多前缀/多轮时树形结构更有优势。

三家的差距只有 3–4 ms（约 7%）。真正决定收益的是“前缀能不能稳定复用”，而不是“用哪家的前缀树”。

SGLang 的优势要在更复杂的场景才会显现：多个不同前缀、多轮对话中前缀逐步增长、Agent 反复追加工具结果。这些场景本文没有测，不能据此说 SGLang 的前缀缓存“更强”。

前缀缓存也要占显存：缓存越长，能留给并发请求的 KV 越少。生产环境要按命中率和并发量权衡，不能无限开缓存。

## 07 | 输出一致性：同一个模型，不同 token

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
- 换引擎后要重新跑质量评估。

最后提醒：本文只测 BF16 dense 14B、单机双卡；量化、MoE、多机会改变排序。

## 08 | 框架之外：llama.cpp 与原生 PyTorch

前面比较的是服务端引擎。这一节看框架之外，回答“不用 vLLM、SGLang、TensorRT-LLM，到底会损失多少”。

**llama.cpp：能跑，但不是高并发服务。** llama.cpp 用 BF16 GGUF，28GB 权重，`--split-mode layer` 把整层分到两张卡，32 个 slot。

GGUF 是 llama.cpp 的模型格式，转换脚本把 HF safetensors 转成单文件；`-c 32768 -np 32` 表示总上下文 32768，分给 32 个 slot，每个 1024 token，刚好放下 512+256。

单请求 31.9 tok/s，约为三个引擎的 56%；32 并发 459 tok/s，约为一半。

TTFT 在 c8 是 1148 ms，已经超过 1 秒；c32 是 4134 ms，而三个引擎是 2354–2572 ms。

长上下文 4K、c4：TTFT 2865 ms，输出 62.6 tok/s。TTFT 介于 SGLang 和 TensorRT-LLM 之间，但 decode 明显更慢。

前缀复用倒是有效：冷启动 595 ms，命中后 63.5 ms，加速 9.37 倍；绝对值比三个引擎慢约 10 ms。

启动命令不长：

```bash
llama-server -m qwen2.5-14b.gguf \
  -c 32768 -ngl 99 -np 32 \
  --split-mode layer
```

`--split-mode layer` 是本文选的配置。也测了 `row`：它让两张卡同时算一层，但 4090 没有 P2P，all-reduce 走 PCIe，TTFT 700 ms、decode 33.7 ms，比 layer 更差。

为什么慢？因为它没有 tensor parallel。layer split 每个时刻只有一张卡算当前层，另一张卡在等；它能装下 14B，但不会把单 token 的计算分摊到两张卡。

llama.cpp 也有连续批处理，但调度和 KV 管理不是为高并发 GPU 服务设计的。它的优势在 GGUF 量化、CPU/Metal/端侧和单二进制部署。

如果模型能放进单卡，或只需要本地单用户，llama.cpp 的部署成本最低；一旦要在两张卡上服务几十个并发，它就不是最优解。

本文用 BF16 是为了和三个引擎对齐；换成 Q4_K_M，权重读取量降到约 1/4，单流吞吐很可能超过这里的 BF16 引擎。这是 llama.cpp 的正确用法，也是下一步值得补的实验。

Q4_K_M 的 14B 约 9GB，单卡就能放下；如果质量可接受，单流吞吐会明显高于本文的 BF16 多卡配置。代价是量化误差，需要用自己的评测集确认。

**原生 PyTorch：不用框架会损失什么。** 原生 PyTorch 用 `device_map="auto"`，层 0–21 在 GPU0，层 22–47 和 lm_head 在 GPU1。

这不是 tensor parallel：每一层只在其中一张卡上算，激活逐层传递；参数没有按头或按列切开，所以两张卡不能同时算同一个 token。

单请求 27.1 tok/s，约为三个引擎的 48%；ITL 36.7 ms，是引擎的两倍。

4K 输入、c1：TTFT 473 ms，输出 19.5 tok/s。Prefill 很快，但 decode 被逐层 pipeline 拖住。

最小代码：

```python
model = AutoModelForCausalLM.from_pretrained(
    MODEL, torch_dtype=torch.bfloat16,
    device_map="auto",
)
out = model.generate(**inputs, max_new_tokens=256)
```

它没有 PagedAttention，KV 只能按请求整块分配；没有连续批处理，并发只能靠多进程；没有 tensor parallel，decode 只能 layer pipeline。

`generate` 默认会带 KV Cache，但只在单请求内有效；请求结束，KV 就释放，不能跨请求复用。

它的 TTFT 57 ms 看起来比引擎还低，但这是进程内 `LogitsProcessor` 打的点，不包含 HTTP、调度和 detokenization，不能直接比。

为什么 TTFT 反而低？一是没有 HTTP 服务层，二是 layer pipeline 在短 prefill 上通信少；但 decode 每 token 都要跨卡，ITL 就露馅了。

原生 PyTorch 是教学基线：它证明 14B 在两张 24GB 卡上“不用框架也能跑”，也正好暴露了引擎到底提供了什么。

并发为什么只测 c1？一个进程已经占满两张卡；再起一个进程需要另一份 28GB 权重，24GB×2 放不下。要并发只能上引擎。

## 09 | 部署成本：显存与启动

| 栈 | 峰值显存/卡 | 启动 |
| --- | ---: | ---: |
| vLLM | 20.6–21.8 GiB | 101s 冷 / 31s 热 |
| SGLang | 22.2–22.8 GiB | 78s |
| TensorRT-LLM | 19.3–20.7 GiB | 46s |
| llama.cpp | 15.2–17.4 GiB | 约 7s |
| 原生 PyTorch | 13.4–16.8 GiB | 5.3s |

llama.cpp 和原生 PyTorch 的启动数字不能和引擎直接比：它们用 mmap 或页缓存加载权重，进程启动后很快响应；三个引擎要把权重搬进显存、分配 KV Cache、捕获 CUDA Graph。

llama.cpp 的显存也更低，因为 layer split 只保留一份分层权重和 32K 上下文的 KV；原生 PyTorch 没有 KV 池和 CUDA Graph，显存最低，但代价是 decode 慢。

所以启动时间要结合场景看：需要快速拉起、频繁扩缩容，mmap 有优势；需要稳定高吞吐，引擎的预加载和 CUDA Graph 更值钱。

## 10 | 选型：先问三个问题

先问三个问题：模型是否固定？硬件是否 NVIDIA？负载是否前缀共享？三个答案基本能定位到表里的一行。

| 场景 | 首选 | 理由 |
| --- | --- | --- |
| 通用在线 API、多模型 | vLLM | 生态最广，OpenAI 兼容好，本文吞吐和 TTFT 最好 |
| Agent/RAG、多轮、前缀共享 | SGLang | RadixAttention + 结构化输出，复杂前缀更有优势 |
| NVIDIA 固定模型、离线批处理 | TensorRT-LLM | 需要预编译 engine、FP8/FP4、NVLink 才能发挥 |
| 本地/端侧、量化模型 | llama.cpp | GGUF 量化、CPU/Metal 支持好，不适合高并发 |
| 教学、自研验证 | 原生 PyTorch | 没有 PagedAttention/连续批处理，只适合验证 |

落地顺序建议：

1. 先用 vLLM 建基线，跑真实流量的 TTFT、ITL、吞吐；
2. 用真实流量回放，而不是单一 benchmark；
3. 前缀复用占比高，再试 SGLang；
4. 模型固定、硬件是 NVIDIA、愿意维护编译/MPI 链路，才上 TensorRT-LLM 的完整形态；
5. 本地/端侧或量化，优先看 llama.cpp。

三个引擎在这套硬件上的差距小于 5%；真正的杠杆是模型大小、量化、上下文长度和批处理策略。

如果是 MoE、超长上下文或多机部署，三个引擎的排序还会变；本文的 dense 14B 结论不能直接套。

## 11 | 一句话总结

先把模型、量化和 KV Cache 算清楚，再谈引擎选型。

引擎之间的差距，通常小于模型和负载带来的差距。

如果只能带走一句话：先把模型、量化和 KV Cache 算清楚，再谈引擎选型。

选型之前先定 SLO：是 1 秒首字，还是 3 秒首字；是单用户，还是 32 并发。SLO 不同，答案完全不同。

## 参考文献

1. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
2. Zheng et al. SGLang: Efficient Execution of Structured Language Model Programs. NeurIPS 2024.
3. vLLM 官方文档：部署、Prefix Caching、Continuous Batching 与 OpenAI 兼容服务。
4. llama.cpp 官方仓库：GGUF、llama-server、split-mode 与量化。
5. Hugging Face Transformers：device_map 与 generate 文档。
6. Hugging Face Text Generation Inference（已归档）。
