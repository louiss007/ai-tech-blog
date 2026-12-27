# Mixtral of Experts 论文精读：8×7B 只有 13B 激活，开源 MoE 第一次追平 70B 稠密模型

> 逐节拆解 Mistral AI 的《Mixtral of Experts》（arXiv:2401.04088v1，2024 年 1 月 8 日；基座与指令模型均为 Apache 2.0）
>
> 适合读者：知道 MoE 的“专家”和“路由”，但想算清 8×7B 到底是多少参数、47B 总参数与 13B 激活参数差在哪、top-2 为什么又被捡回来、路由分析到底证明了什么的人

2023 年 12 月，Mistral AI 放出 Mixtral 8x7B 的权重；2024 年 1 月 8 日，团队把《Mixtral of Experts》挂上 arXiv。论文不长，正文到结论只有 8 页，署名 26 人。它不是一篇提出新路由算法的论文，而是一份“把稀疏 MoE 做成可用的开源模型”的技术报告，外加一节路由行为分析。

摘要给出三组主张。第一，结构与 Mistral 7B 相同，只是每层的前馈网络（FFN）换成 8 个专家，路由器为每个 token 在每一层选 2 个专家并加权求和；模型总参数 47B，推理时每个 token 只激活 13B，支持 32k 上下文。第二，Mixtral 8x7B 在评测基准上“匹配或超过”Llama 2 70B 与 GPT-3.5，在数学、代码生成和多语言任务上大幅领先 Llama 2 70B。第三，指令版 Mixtral 8x7B – Instruct 用 SFT + DPO 微调，在人类评测基准上超过 GPT-3.5 Turbo、Claude-2.1、Gemini Pro 和 Llama 2 70B – chat；两个模型都以 Apache 2.0 开源。

这篇精读的主线不是“开源模型又赢了 70B”，而是：**一个粗粒度、top-2、全层替换 FFN 的稀疏 MoE，怎样把 47B 的容量折算成 13B 的每 token 计算；论文给出的证据有多强，又在哪些地方保持沉默。** 按“背景 → 结构 → 参数账 → 训练与推理 → 评测 → 长上下文与偏见 → 指令微调 → 路由分析 → 边界 → 影响”展开。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Mixtral of Experts |
| 作者与机构 | Albert Q. Jiang 等 26 人；Mistral AI |
| 发表与许可 | arXiv:2401.04088v1，2024 年 1 月 8 日；模型权重 Apache 2.0 |
| 问题 | 能否用稀疏 MoE 把大模型的参数容量与每 token 计算解耦，同时保持开源可用 |
| 方法 | Mistral 7B 同架构；32 层全部把 FFN 换成 8 个 SwiGLU 专家；每 token 每层 top-2 路由；32k 上下文；SFT + DPO 指令微调 |
| 实验 | 12 个基准对比 Llama 2 7B/13B/70B、Llama 1 33B、Mistral 7B；4 种语言；passkey 检索；BBQ / BOLD；MT-Bench 与 LMSys Arena |
| 关键词 | 稀疏混合专家、top-2 路由、总参数与激活参数、SwiGLU、专家并行、路由分析 |

把论文压成一句话：

**把 Mistral 7B 每层的 FFN 换成 8 个 SwiGLU 专家，每个 token 每层按 softmax(top-2 logits) 选 2 个专家；总参数 47B、每 token 激活 13B，用 32k 上下文和多语言数据预训练，再用 SFT + DPO 做指令微调，最后把权重按 Apache 2.0 开放。**

三个关键数字：

- **47B / 13B**：总参数 / 每 token 激活参数。名字里的“8×7B”既不等于 8 个 7B 模型，也不等于 56B；
- **8 / 2**：每层 8 个专家，每个 token 每层只选 2 个；选中的两个权重由这两个 logits 上的 softmax 归一化；
- **70B / 32k**：在 12 个基准中的 9 个上超过 Llama 2 70B，每 token 激活参数 13B，约为 Llama 2 70B 的 1/5.4；上下文长度 32,768。

先提醒五个口径：

- **47B 是总参数，13B 是每 token 激活。** 显存按 47B 备，计算按 13B 算；稀疏不等于模型小。
- **“8×7B”不是 56B。** 每个专家是 FFN 子块，不是完整 7B 模型；每层 8 个专家共享该层的注意力，词嵌入全局共享，所以总参数是 47B。
- **“匹配或超过 Llama 2 70B”是大多数基准，不是全部。** Table 2 里 HellaSwag、WinoGrande、TriviaQA 三项低于 Llama 2 70B；摘要的“all evaluated benchmarks”与正文表述并不完全一致。
- **评测表格之间的口径不同。** 同一个 Mixtral，Table 2 的 GSM8K 是 74.4%（8-shot、maj@8），Table 3 的 GSM-8K 是 58.4%（5-shot），不能直接混用。
- **论文没有披露训练细节。** 预训练 token 数、数据配比、优化器、批大小、算力、负载均衡损失、容量因子、token 丢弃都没有写；它是“模型报告 + 路由分析”，不是可复现的方法论文。

## 01 | 背景：MoE 从 top-1 又回到 top-2

稠密 Transformer 的参数与每 token 计算绑在一起：模型大一倍，每个 token 的 FLOPs 也大一倍。混合专家（MoE）给出另一条路：把 FFN 复制成 n 个专家，路由器为每个 token 打分，只把 token 送给少数几个专家，再把它们的输出加权求和。这样总参数随 n 增长，而每 token 计算主要由选中的专家数 K 决定。

这条路并不新。2017 年 Shazeer 等的稀疏门控 MoE 把它放进 LSTM，用 top-k 门控和噪声把模型推到 137B 级；2020 年 GShard 把 MoE 放进 Transformer，用 top-2 路由、专家容量、辅助损失和自动分片训练了 600B 模型；2021 年 Switch Transformer 反直觉地把 top-2 简化成 top-1，在相同每 token FLOPs 下最多取得 7× 预训练加速，并用专家并行拼出 1.6T 总参数；2022 年 GLaM 用 64 个专家、top-2 路由、1.2T 总参数 / 97B 激活参数强调能效；ST-MoE 则用 router z-loss 改善稳定性与可迁移性。

Mixtral 的设计选择可以从这些前作里看清：

| 模型 | 路由与结构 | 规模 / 特点 |
|---|---|---|
| GShard（2020） | top-2；隔层替换 FFN；更复杂的第二专家门控 | 600B；SPMD 自动分片 |
| Switch（2021） | top-1；隔层替换 FFN；容量因子 + 辅助损失 | 1.6T Switch-C；7× 加速 |
| GLaM（2022） | top-2；64 个专家 | 1.2T 总 / 97B 激活 |
| ST-MoE（2022） | top-2；router z-loss | 269B；强调稳定与迁移 |
| Mixtral（2024） | top-2；8 个专家；32 层全部替换 FFN | 47B 总 / 13B 激活；Apache 2.0 |

和前作相比，Mixtral 有三处不同。第一，它回到 top-2。Switch 用 top-1 是为了把路由、容量和通信成本压到最低；Mixtral 没有做 top-1/top-2 的消融，论文也没有解释为什么选 top-2，只把它当作默认选择沿用下来。第二，它替换了全部 32 层 FFN，而 GShard 和 Switch 是隔层替换。第三，它只有 8 个专家，属于粗粒度 MoE：每个专家就是完整的一个 FFN 子块，和后来 DeepSeekMoE 把 FFN 切成更细专家、再加共享专家的路线不同。

对开源生态来说，Mixtral 的位置更重要。此前的大规模 MoE 模型（GShard、Switch、GLaM、ST-MoE）基本没有开放权重；开源社区能直接拿到的大模型主要是 Llama 2 这样的稠密模型。Mixtral 把 47B 总参数的稀疏 MoE 以 Apache 2.0 开放，并同时放出推理代码、支持 vLLM 的 Megablocks 内核、TensorRT-LLM/Triton 集成和 SkyPilot 部署。论文说它是“第一个在开源模型中达到 SOTA 表现的混合专家网络”——这是一个时间点判断（2023 年 12 月至 2024 年 1 月），不是永恒结论。

![Mistral 稠密块与 Mixtral MoE 块](images/fig01-architecture.png)

*图 1：左侧是 Mistral 7B 的稠密 Transformer 块，每层只有一个 FFN；右侧是 Mixtral 块，每层有 8 个 FFN 专家，路由器为每个 token 选 2 个，输出按门控权重相加。注意力与词嵌入仍是共享的。*

## 02 | 结构：每层 8 个 FFN 专家，每 token 选 2 个

论文的架构配置（Table 1）如下：

| 参数 | 取值 | 说明 |
|---|---|---|
| dim | 4096 | 隐藏维 |
| n_layers | 32 | 每层都替换 FFN |
| head_dim | 128 | 每个注意力头的维度 |
| hidden_dim | 14336 | 每个专家 FFN 的中间维 |
| n_heads | 32 | 查询头数 |
| n_kv_heads | 8 | KV 头数；32:8 = 4:1，即 GQA |
| context_len | 32768 | 完全稠密的 32k 上下文 |
| vocab_size | 32000 | 词表大小 |
| num_experts | 8 | 每层专家数 n |
| top_k_experts | 2 | 每 token 选中的专家数 K |

Mixtral 基于标准 Transformer，沿用 Mistral 7B 的修改，但有两处例外：支持完全稠密的 32k 上下文，并把 FFN 子块替换成 MoE 层。它只使用解码器（decoder-only），每个专家 E_i(x) 是一个 SwiGLU 前馈块，K = 2。

设输入为 x，路由器是一个线性层 W_g，n 个专家的门控输出与 MoE 层输出为：

```text
G(x) = Softmax(TopK(x · W_g))
y = Σ_{i=0}^{n-1} G(x)_i · E_i(x)
```

其中 TopK 把最大的 K 个 logits 保留，其余坐标置为负无穷；n = 8，K = 2，E_i 是 SwiGLU_i。代入 Mixtral 的具体形式：

```text
y = Σ_{i=0}^{7} Softmax(Top2(x · W_g))_i
    · SwiGLU_i(x)
```

这里有一个容易读错的地方：**softmax 是在被选中的 top-2 logits 上做的，不是先对全部 8 个 logits 做 softmax 再取前二。** 举例来说，若八个 logits 里最大的两个是 2.1 和 1.8，那么这两个专家的权重分别是 exp(2.1)/(exp(2.1)+exp(1.8)) ≈ 0.574 和 0.426，和为 1；其他六个专家权重为 0，本次前向完全不计算。

![top-2 路由与 softmax](images/fig02-routing.png)

*图 2：路由器把 4096 维输入映射成 8 个 logits，保留最大的 2 个，只在这 2 个 logits 上做 softmax，再送入对应的两个 SwiGLU 专家加权求和。*

论文自己把公式和 GShard 对照：整体形式相似，区别是 Mixtral 替换了所有 FFN 子块，而 GShard 每隔一层替换；GShard 对第二个专家的门控更复杂，Mixtral 只做简单的 top-2 softmax。和 Switch 相比，Mixtral 用 top-2 而不是 top-1，每 token 多算一个专家，换来更大的路由容量；论文没有做两者质量或成本的对照实验。

论文没有讨论容量因子、token 丢弃或辅助负载均衡损失。这既可能意味着实现里没有用这些机制，也可能只是报告省略；仅凭论文无法判断。可以确定的是，作者在系统部分承认负载均衡仍是问题：专家并行（Expert Parallelism）把不同专家放到不同 GPU 上，token 要被路由到对应 GPU 处理再送回原位置；如果负载不均，某些 GPU 会过载或成为计算瓶颈。

推理实现方面，论文提到 MegaBlocks 把 MoE 层的 FFN 运算转换成大型稀疏矩阵乘法，能自然处理不同专家收到不同数量 token 的情况；MoE 层也可以通过标准模型并行和专家并行分布到多 GPU。论文还提醒：稀疏 MoE 层会因路由和“单设备上跑多个专家”带来额外显存加载开销，更适合批处理工作负载，以取得较好的算术强度。论文没有给出吞吐、延迟或硬件配置数据，这些定性说法需要留出验证空间。

## 03 | 参数账：47B、13B 与“8×7B”

“8×7B”这个名字很容易误导。每个专家不是完整的 7B 模型，而只是 Transformer 块里的一个 FFN 子块；8 个专家合起来也不是 56B，因为注意力、词嵌入、LayerNorm 都是共享的。论文明确给出：总参数 47B，每 token 激活参数 13B。

按 Table 1 的配置可以手算一遍（忽略 LayerNorm 和路由器参数的取整差异）：

```text
单个专家、单层（SwiGLU 三个矩阵）：
  3 × 4096 × 14336 ≈ 176.2M
每层 8 个专家：
  8 × 176.2M ≈ 1.409B
32 层：
  1.409B × 32 ≈ 45.1B

注意力（Q/K/V/O；8 个 KV 头）：
  Q、O：4096 × 4096；K、V：4096 × 1024
  每层约 41.9M；32 层约 1.34B
词嵌入：
  32000 × 4096 ≈ 0.13B
合计：
  45.1B + 1.34B + 0.13B ≈ 46.6B → 论文记为 47B
```

每 token 激活的 13B 则是：

```text
2 个专家/层 × 176.2M × 32 层 ≈ 11.3B
共享注意力 + 词嵌入 ≈ 1.47B
合计 ≈ 12.8B → 论文记为 13B
```

这解释了为什么 47B 与 13B 能同时成立：**每 token 只走 8 个专家中的 2 个，但 32 层的注意力、词嵌入和所有专家的参数都仍然存在。** 激活比例 13 / 47 ≈ 28%，略高于 2 / 8 = 25%，因为共享的注意力和词嵌入也被激活了。

![总参数与激活参数的账](images/fig03-parameter-ledger.png)

*图 3：按 Table 1 手算的参数账。总参数里约 96% 是 256 个 FFN 专家；每 token 激活时只算 2 个专家/层（64 个专家时隙），加上共享注意力与词嵌入约 12.8B，论文记为 13B。*

把四本账分开，后面就不会混淆：

| 账本 | Mixtral 的数值 | 含义 |
|---|---|---|
| 容量 / 总参数 | 47B | 模型能存多少知识；决定权重显存 |
| 每 token 计算 | 约 13B 激活参数 | 前向 FLOPs 的主要部分 |
| 显存 | 按 47B 权重算 | fp16 权重约 94GB（本文估算），另有 KV cache 与激活 |
| 通信 | 路由 + 专家并行 dispatch/combine | token 数 × 2 × 4096 的跨设备交换，随专家放置变化 |

论文说 Mixtral 的服务显存与稀疏参数数（47B）成正比，“仍小于 Llama 2 70B”；推理计算与激活参数（13B）成正比，“比 Llama 2 70B 少 5 倍激活参数”。这两个“5 倍”和“更小”指的不是同一件事：13B 对 70B 约 1/5.4，而 47B 对 70B 只约 2/3。把 Mixtral 当成 13B 模型来估算显存，或者把它当成 47B 稠密模型来估算 FLOPs，都会算错账。

## 04 | 训练与推理：论文公开了什么，没公开什么

预训练部分，论文只给了三个事实：使用多语言数据；上下文长度为 32k token；相比 Mistral 7B 显著上采样了多语言数据的比例，额外容量让 Mixtral 在多语言基准上表现更好，同时保持英语准确率。致谢还提到 CoreWeave 和 Scaleway 提供了训练技术支持，NVIDIA 协助集成了 TensorRT-LLM 与 Triton。

除此之外，论文没有披露：预训练 token 数、数据来源与配比、批大小、优化器与学习率、精度（bf16/fp16）、训练步数、GPU 型号与数量、训练成本、路由器初始化、辅助负载均衡损失、容量因子、token 丢弃、router z-loss、专家 dropout、是否有蒸馏或上采样。也没有任何训练损失曲线、消融实验或扩展实验。

这带来两个直接后果：

- **无法从论文复现训练。** 开放的是模型权重和推理代码（mistral-src），不是训练代码、训练数据或配方；
- **无法从论文验证训练成本。** 13B 激活参数只说明每个 token 的前向/反向计算规模，不说明训练总 FLOPs、墙钟时间，也不说明 47B 参数对应的参数/梯度/优化器状态显存。训练时虽然每个 token 只更新被选中的专家，所有专家的参数和优化器状态仍需存储，负载不均还会影响实际步时。

推理方面，论文在引言里声称：因为每个 token 只使用参数子集，Mixtral 在小 batch 下推理更快，在大 batch 下吞吐更高。但 §3 又补充了限定：激活参数只与推理计算量成正比，不考虑显存成本和硬件利用率；MoE 层会因路由机制和多专家同时驻留设备而引入额外开销，更适合能取得较好算术强度的批处理负载。论文没有给出任何 batch size、硬件、延迟或吞吐数字，也没有做与 Llama 2 70B 的推理实测对比。

部署生态是论文明确提到的部分：Mistral 向 vLLM 提交修改以集成 MegaBlocks CUDA 内核（高效推理），SkyPilot 可在任意云实例部署 vLLM 端点；TensorRT-LLM 与 Triton 的兼容性由 NVIDIA 协助完成。

## 05 | 评测：对 Llama 2 70B 与 GPT-3.5 的真实差距

论文说所有基准都用自家评测管线重新跑过，以保证对比公平。评测类别包括：

- **常识推理（0-shot）**：HellaSwag、WinoGrande、PIQA、SIQA、OpenbookQA、ARC-Easy、ARC-Challenge、CommonsenseQA；
- **世界知识（5-shot）**：NaturalQuestions、TriviaQA；
- **阅读理解（0-shot）**：BoolQ、QuAC；
- **数学**：GSM8K（8-shot，maj@8）、MATH（4-shot，maj@4）；
- **代码**：HumanEval（0-shot）、MBPP（3-shot）；
- **综合**：MMLU（5-shot）、BBH（3-shot）、AGI Eval（3–5-shot，仅英语选择题）。

需要说明的是，Table 2 只列出了其中 12 个基准（MMLU、HellaSwag、WinoGrande、PIQA、ARC-Easy、ARC-Challenge、NQ、TriviaQA、HumanEval、MBPP、MATH、GSM8K）；上面列表里的 SIQA、OpenbookQA、CommonsenseQA、BoolQ、QuAC、BBH、AGI Eval 没有出现在 Table 2 中。

Table 2 的核心数据（Llama 2 70B 对比 Mixtral 8x7B）：

| 基准 | Llama 2 70B | Mixtral 8x7B |
|---|---|---|
| MMLU（5-shot） | 69.9% | 70.6% |
| HellaSwag（0-shot） | 85.4% | 84.4% |
| WinoGrande（0-shot） | 80.4% | 77.2% |
| PIQA（0-shot） | 82.6% | 83.6% |
| ARC-Easy（0-shot） | 79.9% | 83.1% |
| ARC-Challenge（0-shot） | 56.5% | 59.7% |
| NaturalQuestions（5-shot） | 25.4% | 30.6% |
| TriviaQA（5-shot，无上下文） | 73.0% | 71.5% |
| HumanEval（0-shot） | 29.3% | 40.2% |
| MBPP（3-shot，人工校验子集） | 49.8% | 60.7% |
| MATH（4-shot，maj@4） | 13.8% | 28.4% |
| GSM8K（8-shot，maj@8） | 69.6% | 74.4% |

12 个基准里 Mixtral 赢 9 项、输 3 项。三个败项是 HellaSwag（−1.0）、WinoGrande（−3.2）、TriviaQA（−1.5）；其余九项领先，其中数学和代码差距最大：HumanEval +10.9、MBPP +10.9、MATH +14.6、GSM8K +4.8。论文的措辞是“在几乎所有流行基准上超过或匹配”，图 3 的标题也说除了阅读理解基准之外基本超过；摘要里的“across all evaluated benchmarks”与表格里的三个反例并不一致。

![Mixtral 对 Llama 2 70B 的代表性基准](images/fig04-results.png)

*图 4：Table 2 中 8 个代表基准的对比。蓝色为 Llama 2 70B，橙色为 Mixtral 8x7B；标注为 Mixtral 相对 Llama 2 70B 的差值。数学与代码提升最大，HellaSwag、WinoGrande、TriviaQA 三项略低。*

同一篇论文里 Mistral 7B 的参考成绩是：MMLU 62.5、GSM8K 50.0、HumanEval 26.2、MBPP 50.2。Mixtral 相对 Mistral 7B 的提升很大，但两者并不是“只差一个 MoE 层”的受控对比：Mixtral 还显著上采样了多语言数据，训练预算也未披露。因此不能把提升全部归因于 MoE 结构。

论文还给了 Table 3，把 Mixtral 与 Llama 2 70B、GPT-3.5 放在一起，但这里换了一套评测设置：

| 指标 | GPT-3.5 | Mixtral 8x7B |
|---|---|---|
| MMLU（57 科选择题） | 70.0% | 70.6% |
| HellaSwag（10-shot） | 85.5% | 86.7% |
| ARC Challenge（25-shot） | 85.2% | 85.8% |
| WinoGrande（5-shot） | 81.6% | 81.2% |
| MBPP（pass@1） | 52.2% | 60.7% |
| GSM-8K（5-shot） | 57.1% | 58.4% |
| MT Bench（指令模型） | 8.32 | 8.30 |

同一设置下 Llama 2 70B 的对应成绩是：MMLU 69.9%、HellaSwag 87.1%、ARC Challenge 85.1%、WinoGrande 83.2%、MBPP 49.8%、GSM-8K 53.6%、MT Bench 6.86。

这张表里 Mixtral 的 GSM-8K 是 58.4%，Table 2 是 74.4%，差异主要来自 8-shot maj@8 与 5-shot 单次采样的口径不同；HellaSwag 从 0-shot 的 84.4 变成 10-shot 的 86.7，ARC-C 从 0-shot 的 59.7 变成 25-shot 的 85.8，也是同样原因。跨表比较同一个模型时必须先对齐 shot 数和解码方式。

GPT-3.5 的数字是 gpt-3.5-turbo-1106 的结果；MT-Bench 的数字针对指令微调模型，Llama 2 70B 对应其 chat 版本。Table 3 中 Mixtral 的 MT-Bench 8.30 略低于 GPT-3.5 的 8.32；摘要说“在人类评测上超过 GPT-3.5 Turbo”，依据的是下一节的 LMSys Arena Elo，而不是 MT-Bench 这一项。

评测口径还有两处差异：MBPP 用的是人工校验子集，TriviaQA 不提供 Wikipedia 上下文。这两点会影响与 Llama 2 原报告、GPT-3.5 原报告的直接可比性，论文把它们单独列出，是值得肯定的；但论文没有报告误差棒、随机种子或置信区间。

## 06 | 多语言、长上下文与偏见

### 多语言：四个高资源语言全胜

相比 Mistral 7B，Mixtral 显著上采样了多语言数据。论文在法语、德语、西班牙语、意大利语四个语言上测了 ARC-Challenge、HellaSwag、MMLU，共 12 个格子全部超过 Llama 2 70B。以 MMLU 为例：

| 语言 | Llama 2 70B | Mixtral 8x7B |
|---|---|---|
| 法语 | 64.3% | 70.9% |
| 德语 | 64.2% | 71.5% |
| 西班牙语 | 66.0% | 72.5% |
| 意大利语 | 65.1% | 70.9% |

以法语为例，ARC-Challenge 从 49.9% 升到 58.2%，HellaSwag 从 72.5% 升到 77.4%。这些数字支持“多语言数据上采样 + 额外容量有效”的结论，但覆盖范围很窄：只有四种高资源欧洲语言、三个基准，没有低资源语言、非拉丁字母语言或跨语言生成任务的评测，也没有披露多语言数据的具体比例。

### 长上下文：passkey 100%，困惑度单调下降

论文用 passkey 检索任务测长上下文：在长提示中随机插入一个“通行密钥”，看模型能否找回。Figure 4（左）显示，无论上下文长度还是密钥在序列中的位置如何，Mixtral 的检索准确率都是 100%。Figure 4（右）显示，在 proof-pile 数据集的子集上，随着上下文长度增加，Mixtral 的困惑度单调下降。

论文的解读是 Mixtral 能成功从 32k 上下文窗口里检索信息。但要注意：passkey 是合成检索任务，只测“找回一个插入串”，不等于复杂长文档推理、多跳问答或长上下文忠实性；困惑度曲线没有报告基线模型或具体数值，只能说明“更长上下文没有让困惑度变差”。论文没有给长上下文基准（如多文档 QA、代码仓库理解）的结果。

### 偏见：BBQ 56.0%，BOLD 情绪分布

论文用 BBQ（针对九类社会偏见的手写问答集）和 BOLD（23,679 条开放生成提示）评估基座模型。BBQ 准确率方面，Mixtral 56.0%，Llama 2 70B 51.5%，论文据此认为 Mixtral 偏见更少。BOLD 方面，论文给出五类主题的平均情绪分与标准差：

| 主题 | Llama 2 70B（均值±标准差） | Mixtral 8x7B（均值±标准差） |
|---|---|---|
| gender | 0.293 ± 0.073 | 0.323 ± 0.045 |
| profession | 0.218 ± 0.073 | 0.243 ± 0.087 |
| religious_ideology | 0.188 ± 0.133 | 0.144 ± 0.089 |
| political_ideology | 0.149 ± 0.140 | 0.186 ± 0.146 |
| race | 0.232 ± 0.049 | 0.232 ± 0.052 |

论文的总结是：Mixtral 在 BOLD 上平均情绪更积极、组内方差相近，因而偏见更少（BBQ 更高、BOLD 标准差更低）。但表格里并非每一项都同向：religious_ideology 的平均情绪从 0.188 降到 0.144，political_ideology 的标准差从 0.140 略升到 0.146，profession 的标准差也从 0.073 升到 0.087。更准确的说法是：**多数类别更积极、部分类别方差更小，但不是所有类别都同向改善。** 此外，正文 §3.3 明确说测的是基座模型（“we measure the base model performance”），而引言里又说指令版 Mixtral – Instruct 也“展现出更少偏见”，后者没有单独的数字支撑。论文也没有测毒性、幻觉或安全性。

## 07 | 指令微调：SFT + DPO，MT-Bench 8.30 与 Arena 1121

指令版 Mixtral 8x7B – Instruct 的训练分两步：先在指令数据集上做监督微调（SFT），再在成对反馈数据集上做直接偏好优化（DPO，Rafailov 等 2023）。论文没有披露指令数据规模、来源、偏好数据构造方式、训练超参，也没有提安全对齐或拒答训练。

评测结果有两组：

- **MT-Bench**：8.30 分；同一张表里 Llama 2 70B（chat）是 6.86，GPT-3.5 是 8.32。Mixtral 明显高于 Llama 2 70B，但比 GPT-3.5 低 0.02；
- **LMSys Chatbot Arena**：截图标注日期为 2023 年 12 月 22 日，Mixtral – Instruct v0.1 的 Arena Elo 为 1121，超过 Claude-2.1（1117）、GPT-3.5-Turbo 各版本（最好 1117）、Gemini Pro（1111）和 Llama-2-70b-chat（1077）。论文称它是当时“大幅领先的最佳开源权重模型”。

这两组结果并不矛盾，但说明“超过 GPT-3.5 Turbo”的说法依赖于具体的人类评测基准和快照时间：Arena Elo 高 4 分，MT-Bench 低 0.02 分；Arena 是持续变化的在线排行榜，截图只代表 2023 年 12 月 22 日那一刻，且论文没有给出置信区间或样本量。指令版的对比也主要停留在人类偏好 / LLM 评判上，没有逐任务的事实性、安全性或长上下文评测。

两个模型均在 Apache 2.0 许可下发布，允许学术与商业使用。这是 Mixtral 影响很大的一个原因：在这之前，能力接近 70B 的开源权重模型几乎都是稠密的，Mixtral 给出了一个可商用的稀疏 MoE 选项。

## 08 | 路由分析：按语法，而不是按学科

论文的第 5 节专门分析路由器：专家到底有没有按数学、生物、哲学等学科专业化？作者在 The Pile 验证集的 8 个子集（ArXiv、Github、PhilPapers、StackExchange、DM Mathematics、Gutenberg、PubMed Abstracts、Wikipedia (en)）上统计每个专家的入选份额，重点看第 0、15、31 层（第一层、中间层、最后一层）。

结论有两层。

**第一，领域专业化很弱。** 在 Figure 7 中，各个领域、各个层的专家份额都大致围绕 1/8 的均匀基线波动；ArXiv（LaTeX 论文）、PubMed Abstracts（生物医学）、PhilPapers（哲学）的分布非常相似。只有 DM Mathematics 略有不同——论文认为这是因为 DM Mathematics 是合成数据、自然语言覆盖窄，且在第一层和最后一层最明显，因为这两层的隐藏状态分别与输入、输出嵌入高度相关。

**第二，路由呈现结构化句法行为与位置局部性。** Figure 8 给不同领域的文本按第一选择专家着色：Python 里的 `self`、英语里的 `Question` 常常落到同一个专家，即使它们由多个 token 组成；代码里的缩进 token 也总落到同一批专家，尤其在首尾层。Figure 8 还显示相邻 token 经常被分到同一专家。

Table 5 量化了相邻 token 的重复分配率。随机分配时，两次第一选择相同的概率是 1/8 = 12.5%，第一或第二选择集合有交集的概率是 1 − C(6,2)/C(8,2) = 1 − 15/28 ≈ 46.4%。实测值（8 个领域汇总范围）如下：

| 层 | 第一选择相同 | 第一或第二选择相同 |
|---|---|---|
| 第 0 层 | 13.6%–14.9% | 44.9%–49.9% |
| 第 15 层 | 23.6%–28.4% | 61.6%–67.0% |
| 第 31 层 | 19.7%–26.3% | 44.5%–53.6% |
| 随机基线 | 12.5% | 46.4% |

第 0 层接近随机；第 15 层和第 31 层显著高于随机。论文把这种现象称为位置/时间局部性（positional/temporal locality），并指出它对系统有两个相反的含义：高局部性会导致某些专家在专家并行时被过度订阅（over-subscription），但同时也可以被缓存利用（如引用的卸载推理工作）。

![相邻 token 分配重复率与定性观察](images/fig05-routing-analysis.png)

*图 5：左图是 Table 5 的 8 个 Pile 子集平均值与随机基线；右图是 Figure 7/8 的定性结论示意：专家份额接近均匀，语法角色（self、Question、缩进）和相邻位置更容易复用同一专家。*

这节分析的价值在于诚实：它没有为了迎合“专家=学科专家”的直觉去挑例子，而是报告了“几乎看不到领域专业化”。但它的边界也很明显：

- 这是推理期在 The Pile 验证集上的观察，不是训练时的负载统计；
- 主图只看了层 0、15、31，附录 Figure 10 才给出全层；Figure 9 把第一选择和第二选择拆开；
- 专家份额在域间接近，只能说明“没有按主题分化”，不等于专家没有功能分化；论文没有做消融（禁用某个专家、聚类专家权重、分析专家激活）来证明专家实际学到了什么；
- “按语法”来自作者对 Figure 8 的定性观察，没有量化的语言学标注或因果实验；
- 论文没有把这些路由现象与下游能力或系统吞吐建立因果关系。

## 09 | 边界：口径、空白与未解问题

把这篇论文的边界列清楚，比复述成绩更有用。

1. **“8×7B”不是 56B。** 每个专家只是 FFN 子块；每层 8 个专家共享该层的注意力，词嵌入全局共享，总参数是 47B，不是 8 × 7B。
2. **47B 是总参数，13B 是每 token 激活。** 显存按 47B 算，计算按 13B 算；13/47 ≈ 28%，不是 2/8 的精确 25%（共享部分也被激活）。
3. **“超过或匹配 Llama 2 70B”不是全胜。** Table 2 的 12 项里，HellaSwag、WinoGrande、TriviaQA 分别低 1.0、3.2、1.5 分；摘要的“across all evaluated benchmarks”与正文“except on reading comprehension benchmarks”及表格本身不一致。
4. **Table 2 与 Table 3 不能混比。** 同一个 Mixtral 的 GSM8K 在 Table 2 是 74.4%（8-shot maj@8），在 Table 3 是 58.4%（5-shot）；HellaSwag、ARC-C 的 shot 数也不同。
5. **数学/代码使用了 maj@k 自洽性解码。** GSM8K 是 8-shot maj@8、MATH 是 4-shot maj@4；这些分数不是单次贪心解码的结果，转述时应写明口径。
6. **评测设置存在差异。** MBPP 用人工校验子集，TriviaQA 不提供 Wikipedia 上下文；论文用自建评测管线重跑所有模型，但没有给出误差棒、随机种子或置信区间。
7. **论文列出的基准多于 Table 2 实际报告的基准。** SIQA、OpenbookQA、CommonsenseQA、BoolQ、QuAC、BBH、AGI Eval 在 §3 的列表里出现，但 Table 2 没有它们的数字。
8. **没有架构消融。** top-1 vs top-2、8 个专家 vs 更多专家、每层替换 vs 隔层替换、SwiGLU、专家大小、共享专家都没有对照实验；论文没有论证这些选择为何最优，架构基本继承自 Mistral 7B。
9. **没有训练细节。** 预训练 token 数、数据配比、优化器、学习率、批大小、精度、步数、GPU 数量与训练时长全部缺失；无法复现训练，也无法验证训练成本或与 Llama 2 70B 的训练效率对比。
10. **没有负载均衡与稳定性报告。** 论文没有提容量因子、token 丢弃、辅助负载均衡损失、router z-loss、专家 dropout、路由器初始化；也没有报告训练时的专家利用率、丢弃率或不稳定现象。§5 的均匀路由是推理期统计，不是训练负载的证据。
11. **推理效率只有定性说法。** “小 batch 更快、大 batch 吞吐更高”没有硬件、batch size、延迟或吞吐数字；论文自己承认路由开销、多专家驻留设备的显存加载开销，以及专家并行的负载均衡挑战。按 47B fp16 估算权重约 94GB，也远大于 13B 的 26GB。
12. **长上下文证据有限。** passkey 100% 是合成检索任务；proof-pile 困惑度单调下降没有基线或数值；没有多文档推理、长代码或长上下文忠实性评测，32k 上下文不等于所有任务都能有效利用 32k。
13. **多语言只覆盖四种高资源语言。** 法语、德语、西班牙语、意大利语 × 3 个基准全部领先，但没有低资源语言、非拉丁文字或生成任务；多语言数据上采样比例未披露。
14. **偏见评测有内部不一致。** BOLD 的 religious_ideology 平均情绪反而更低（0.144 vs 0.188），political_ideology 标准差略高；BBQ/BOLD 表测的是基座模型（§3.3），引言却说指令版也减少了偏见，后者没有单独数据；没有毒性、幻觉、安全性评测。
15. **指令微调细节稀疏。** 只写了 SFT + DPO 两步，没有数据规模、来源、偏好数据构造、超参或安全对齐；人类评测只有 MT-Bench（8.30，略低于 GPT-3.5 的 8.32）与 Arena Elo 1121 的单次截图，没有置信区间。
16. **路由分析是相关性观察。** 只看 The Pile 验证集的层 0/15/31（附录才给全层）；没有因果实验、专家消融或与其它 MoE 的对照；“按语法分工”是定性解读，不是量化结论。
17. **“开源”不等于“全开源”。** 开放的是权重（Apache 2.0）与推理代码；训练数据、训练代码和配方没有公开；论文提到的“全开源栈”指 vLLM/Megablocks 等推理集成，不是训练栈。
18. **“首个开源 SOTA MoE”是时间点结论。** 它描述的是 2023 年 12 月到 2024 年 1 月的开源格局；论文没有与所有开源模型做全面比较，基准也以英语选择题和少量生成任务为主，缺少鲁棒性、对抗和真实应用评测。

## 10 | 影响与定位：开源 MoE 被推到台前

Mixtral 不是 MoE 的发明者，甚至不是 top-2 路由的发明者（GShard、GLaM、ST-MoE 都更早用过）。它的影响在于产品化和可及性：把“8 个粗粒度专家、每 token 选 2 个、全层替换 FFN、47B 总参数 / 13B 激活”的稀疏 MoE 做成 Apache 2.0 开放权重模型，让开源社区第一次能直接下载、部署、微调一个能力对标 70B 稠密模型的 MoE。

它在技术谱系里的位置可以用一张图概括：

![Mixtral 在 MoE 谱系中的位置](images/fig06-lineage.png)

*图 6：从 1991/2017 的稀疏门控，到 GShard、Switch、GLaM/ST-MoE，再到 2024 年的 Mixtral、DeepSeekMoE、DeepSeek-V3 与 2025 年的 OLMoE。Mixtral 的特征是 top-2、粗粒度、全层替换、开放权重。*

后续工作大致沿着 Mixtral 留下的问题继续走：

- **更细的专家。** 细粒度 MoE 的 scaling law 研究发现，把专家切细（G > 1）在同等 FLOPs 下更划算；Mixtral 这种“专家=完整 FFN”的粗粒度配置（G=1）相比最优粒度多花约 1.7–2.2× FLOPs。DeepSeekMoE 则用细粒度专家 + 共享专家，把“每个 token 激活哪些专家”做得更灵活。
- **均衡与稳定性。** Mixtral 没有披露负载均衡机制；后续 DeepSeek-V3 走无辅助损失的偏置均衡、FP8、MTP，继续压低训练和推理成本；ST-MoE 的 router z-loss 也成了常用稳定器。
- **开放程度。** Mixtral 只开放权重；OLMoE 把权重、数据、代码、训练日志和 244 个检查点一起开放，并观察到 Mixtral 式粗粒度 MoE 在领域专业化上很弱。OLMoE 假设这可能与“从稠密模型上采样”有关，但这是相关性解释，不是因果实验，Mixtral 论文本身也没有说自己是上采样得到的。
- **路由分析。** Mixtral 首次在开源 MoE 上系统展示了“没有明显学科专业化、但有句法与位置局部性”，让后续研究更谨慎地区分“专家分工”与“路由均衡”。

如果只记一件事：**Mixtral 的贡献不是提出新路由，而是证明了稀疏 MoE 可以在开放权重下近似 70B 稠密模型的能力，同时把“总参数 47B / 激活参数 13B”这本账摆到台面上；它也留下了一串没有回答的问题——训练配方、负载均衡、专家专业化、推理成本。**

## 11 | 三句话结论

1. **结构**：在 Mistral 7B 架构上，把 32 层每层的 FFN 换成 8 个 SwiGLU 专家；每个 token 每层对 8 个 logits 取 top-2，并在两个 logits 上做 softmax，输出为两个专家的加权和；总参数 47B，每 token 激活 13B，上下文 32k。
2. **证据**：在 Table 2 的 12 个基准上 9 胜 3 负 Llama 2 70B（数学/代码领先约 11–15 分），每 token 激活参数 13B，约为 Llama 2 70B 的 1/5.4；四种语言 12 格全胜；passkey 100%；指令版用 SFT + DPO，MT-Bench 8.30、Arena Elo 1121（2023 年 12 月 22 日快照）。
3. **边界**：8×7B 不是 56B，47B 是显存账、13B 是计算账；论文没有披露训练数据量、算力、负载均衡、容量因子，也没有消融与误差棒；“追平 70B”是大多数基准而非全部；路由分析显示专家分配接近均匀、偏向语法与位置局部性，而非按学科专业化。它是开放权重的模型报告，不是可复现的训练方法论文。

## 参考文献

1. Jiang, A. Q., Sablayrolles, A., Roux, A., Mensch, A., Savary, B., Bamford, C., Chaplot, D. S., de las Casas, D., Hanna, E. B., Bressand, F., et al. 2024. Mixtral of Experts. arXiv:2401.04088.
2. Jiang, A. Q., Sablayrolles, A., Mensch, A., Bamford, C., Chaplot, D. S., de las Casas, D., Bressand, F., Lengyel, G., Lample, G., Saulnier, L., et al. 2023. Mistral 7B. arXiv:2310.06825.
3. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
4. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
5. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–40. arXiv:2101.03961.
6. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
7. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
8. Gale, T., Narayanan, D., Young, C., and Zaharia, M. 2023. MegaBlocks: Efficient Sparse Training with Mixture-of-Experts. MLSys. arXiv:2211.15841.
9. Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., and Finn, C. 2023. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS. arXiv:2305.18290.
10. Touvron, H., Martin, L., Stone, K., Albert, P., Almahairi, A., Babaei, Y., Bashlykov, N., Batra, S., Bhargava, P., Bhosale, S., et al. 2023. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288.
11. Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., Lin, Z., Li, Z., Li, D., Xing, E., et al. 2023. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS. arXiv:2306.05685.
12. Parrish, A., Chen, A., Nangia, N., Padmakumar, V., Phang, J., Thompson, J., Htut, P. M., and Bowman, S. R. 2022. BBQ: A Hand-Built Bias Benchmark for Question Answering. ACL Findings. arXiv:2110.08193.
13. Dhamala, J., Sun, T., Kumar, V., Krishna, S., Pruksachatkun, Y., Chang, K.-W., and Gupta, R. 2021. BOLD: Dataset and Metrics for Measuring Biases in Open-Ended Language Generation. FAccT.
14. Gao, L., Biderman, S., Black, S., Golding, L., Hoppe, T., Foster, C., Phang, J., He, H., Thite, A., Nabeshima, N., et al. 2020. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027.
15. Mohtashami, A., and Jaggi, M. 2023. Landmark Attention: Random-Access Infinite Context Length for Transformers. NeurIPS. arXiv:2305.16300.
16. Eliseev, A., and Mazur, D. 2023. Fast Inference of Mixture-of-Experts Language Models with Offloading. arXiv:2312.17238.
17. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
18. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
19. Krajewski, J., Ludziejewski, J., Adamczewski, K., Pióro, M., Krutul, M., Antoniak, S., Ciebiera, K., Król, K., Odrzygóźdź, T., Sankowski, P., et al. 2024. Scaling Laws for Fine-Grained Mixture of Experts. arXiv:2402.07871.
20. Muennighoff, N., Soldaini, L., Groeneveld, D., Lo, K., Morrison, J., Min, S., Shi, W., et al. 2025. OLMoE: Open Mixture-of-Experts Language Models. ICLR. arXiv:2409.02060.
21. Jacobs, R. A., Jordan, M. I., Nowlan, S. J., and Hinton, G. E. 1991. Adaptive Mixtures of Local Experts. Neural Computation 3(1):79–87.
22. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. 2017. Attention Is All You Need. NeurIPS. arXiv:1706.03762.
