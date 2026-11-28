# 模型推理与推理加速（十）：llama.cpp、原生 PyTorch 与选型

> 不用框架也能跑，但代价在并发；llama.cpp 适合本地和量化，不适合高并发 GPU 服务。
>
> 适合读者：正在做最终技术选型、或想理解推理引擎到底提供了什么的工程师

前面两篇比较的是服务端引擎。这一篇看框架之外：llama.cpp 和原生 PyTorch。

它们回答的问题是：不用 vLLM、SGLang、TensorRT-LLM，到底会损失多少？

## 01 | llama.cpp：能跑，但不是高并发服务

llama.cpp 用 BF16 GGUF，28GB 权重，`--split-mode layer` 把整层分到两张卡，32 个 slot。

GGUF 是 llama.cpp 的模型格式，转换脚本把 HF safetensors 转成单文件；`-c 32768 -np 32` 表示总上下文 32768，分给 32 个 slot，每个 1024 token，刚好放下 512+256。

单请求 31.9 tok/s，约为三个引擎的 56%；32 并发 459 tok/s，约为一半。

TTFT 在 c8 是 1148 ms，已经超过 1 秒；c32 是 4134 ms，而三个引擎是 2354–2572 ms。

长上下文 4K、c4：TTFT 2865 ms，输出 62.6 tok/s。TTFT 介于 SGLang 和 TensorRT-LLM 之间，但 decode 明显更慢。

![长上下文 4K 输入的 TTFT](images/fig18-long-context.png)

*图 18：长上下文下，llama.cpp 的 TTFT 不算最差，但输出吞吐只有三个引擎的六成左右。*

前缀复用倒是有效：冷启动 595 ms，命中后 63.5 ms，加速 9.37 倍；绝对值比三个引擎慢约 10 ms。

![前缀复用：冷启动 vs 命中缓存](images/fig19-prefix-cache.png)

*图 19：llama.cpp 的前缀缓存也能把 TTFT 降到 63.5 ms，但冷启动比三个引擎更高。*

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

## 02 | 原生 PyTorch：不用框架会损失什么

原生 PyTorch 用 `device_map="auto"`，层 0–21 在 GPU0，层 22–47 和 lm_head 在 GPU1。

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

## 03 | 部署成本：显存与启动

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

## 04 | 选型：先问三个问题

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

## 05 | 一句话总结

先把模型、量化和 KV Cache 算清楚，再谈引擎选型。

引擎之间的差距，通常小于模型和负载带来的差距。

如果只能带走一句话：先把模型、量化和 KV Cache 算清楚，再谈引擎选型。

选型之前先定 SLO：是 1 秒首字，还是 3 秒首字；是单用户，还是 32 并发。SLO 不同，答案完全不同。

*实战篇完。下一篇如果继续，会补 FP8/AWQ、MoE 和 H100 多机对比。*

## 参考文献

1. Kwon et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
2. Zheng et al. SGLang: Efficient Execution of Structured Language Model Programs. NeurIPS 2024.
3. llama.cpp 官方仓库：GGUF、llama-server 与 split-mode。
4. Hugging Face Transformers：device_map 与 generate 文档。
5. Hugging Face Text Generation Inference（已归档）。
