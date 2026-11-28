# 模型推理与推理加速（八）：五个推理栈，同一张卷子

> 同一台机器、同一个模型、同一组请求，vLLM、SGLang、TensorRT-LLM、llama.cpp 和原生 PyTorch 到底差多少？
>
> 适合读者：正在选推理框架、准备压测或做技术选型的工程师

前七篇讲原理，这一篇开始动手。

网上对比文章很多，但口径经常不同：模型不一样、精度不一样、并发不一样，有的只测单请求，有的只测峰值吞吐。

这次把五个栈放在同一台机器上，用同一套客户端跑同一组请求。

先给结论：单请求下，框架之间的差距只有约 2 倍；到 32 并发，差距才真正拉开。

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

llama.cpp 这里用 BF16 GGUF，而不是常见的 Q4_K_M，是为了和三个引擎的 BF16 精度对齐；量化版本会把权重读取量降到约 1/4，结论会完全不同，第十篇会单独说。

llama.cpp 是 31.9 tok/s，约为引擎的 56%；原生 PyTorch 是 27.1 tok/s，约为 48%。

TTFT 反而很接近：三个引擎 102–104 ms，llama.cpp 123 ms，原生 PyTorch 57 ms。

原生 PyTorch 的 57 ms 不能直接比：它是在进程内用 `LogitsProcessor` 打的点，不包含 HTTP 和 detokenization；三个引擎的 TTFT 是首 chunk 到达客户端。

真正能说明问题的是 ITL：三个引擎 17 ms 左右，llama.cpp 30.9 ms，原生 PyTorch 36.7 ms。

TTFT 是“多久看到第一个字”，ITL 是“字蹦得多快”，输出吞吐是“一秒能产多少字”。三个指标分别对应首字体验、流式体验和容量。

单次压测的 P95 很容易被一两个离群值主导。比如 SGLang 在 c1 出现过一次 4.9 秒的 CUDA Graph 抖动，P99 被拉到 3434 ms，但 P50 仍是 103.7 ms。所以下面同时看 P50 和 P95，并说明离群值。

也不要只看平均值：平均值会把长尾摊平，用户感知到的往往是 P95 和 P99。

## 03 | 为什么单请求差不大

并发 1 时，decode 每生成一个 token，都要把两张卡合计约 28GiB 的 BF16 权重从显存读一遍。

瓶颈是显存带宽，不是调度器。

三个引擎都做了算子融合和 KV Cache，但谁也无法把 28GiB 的读取量变少，所以单请求吞吐自然接近。

以 4090 约 1TB/s 的显存带宽估算，单卡读 14GiB 权重，理论上限约 70 token/s；TP=2 把权重分到两张卡，实际 56 tok/s 已经利用了约 80% 的带宽。

这个估算不精确，但能解释为什么三个引擎都卡在 56 附近。反过来，单请求吞吐也有上限：调度器再优化，也突破不了显存带宽。

llama.cpp 和原生 PyTorch 更慢，是因为它们没有 tensor parallel：llama.cpp 的 layer split 每个时刻只有一张卡算当前层；原生 PyTorch 的 `device_map` 是逐层 pipeline，每生成一个 token 激活要跨卡往返。

这解释了一个常见误区：单请求跑分接近，不代表服务能力接近。引擎的价值要到并发才体现。

## 04 | 指标怎么读

看这套数字，建议按三个顺序：

1. 先看单请求：确认模型能不能跑、精度对不对、显存够不够；
2. 再看 SLO 下的并发：TTFT P95 能不能压在 1 秒内，这时吞吐才有意义；
3. 最后看峰值吞吐：它对应的是 2 秒以上的首字，适合离线批处理。

只拿峰值吞吐做选型，很容易选到一个“跑分高、体验差”的配置。

对聊天类应用，TTFT P95 不超过 1 秒是更常见的约束；对离线摘要、批量标注，峰值吞吐才更重要。

最后提醒：这是两张消费级 4090，没有 NVLink。换到 H100/B200，绝对值会变，排序也可能变；本文的结论只适用于这套硬件和这个模型。

## 05 | 先记住三组数字

这三组数字分别对应单请求、并发和前缀复用，也是后面两篇的骨架。

第一组，单请求输出吞吐：三个引擎约 56 tok/s，llama.cpp 31.9，原生 PyTorch 27.1。

第二组，32 并发输出吞吐：vLLM 915、SGLang 906、TensorRT-LLM 876、llama.cpp 459 tok/s；原生 PyTorch 没有连续批处理，无法直接服务。

第三组，前缀命中后的 TTFT：三个引擎 48–53 ms，llama.cpp 63.5 ms；冷启动都在 366–595 ms。

下一篇先看并发、长上下文和前缀复用，解释这三组数字是怎么来的。

*下一篇：32 并发时，差距为什么从 1% 变成 2 倍。*

## 参考文献

1. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
2. Zheng et al. SGLang: Efficient Execution of Structured Language Model Programs. NeurIPS 2024.
3. vLLM 官方文档：部署、PagedAttention 与 OpenAI 兼容服务。
4. llama.cpp 官方仓库：GGUF、llama-server 与多 GPU 参数。
