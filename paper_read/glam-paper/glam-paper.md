# GLaM 论文精读：1.2 万亿参数，每个 token 只激活 96.6B

> 逐节拆解 Du 等 2021 年论文 **GLaM: Efficient Scaling of Language Models with Mixture-of-Experts**（ICML 2022，arXiv:2112.06905）
>
> 适合读者：知道 MoE 有“专家”和“门控”，但想知道 1.2T 参数怎么训、96.6B 激活怎么算、三分之一能耗是什么口径的人

2021 年 12 月，Google 在 arXiv 挂出 GLaM。标题里的关键词是 Efficient Scaling 和 Mixture-of-Experts。论文给出的数字很直接：最大模型 1.2 万亿参数，约为 GPT-3 的 7 倍；每个 token 只激活 96.6B 参数，推理 FLOPs 约为 GPT-3 的一半；训练能耗约为 GPT-3 的三分之一；在 29 个 NLP 任务的平均分上，zero、one、few-shot 三种设置都高于 GPT-3。

如果只记住这些数字，很容易把它读成“又一个更大的模型”。但 GLaM 真正值得读的是三本账：**总参数、每 token 激活参数、训练与推理成本**。它把“模型容量”和“每 token 计算”拆开了，然后用一套 2D 分片把 1.2T 参数放进 1024 张 TPU-v4。这篇文章按“问题 → 架构 → 数据 → 评测 → 缩放 → 效率 → 边界”展开，尽量把每个数字的口径也写清楚。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | GLaM: Efficient Scaling of Language Models with Mixture-of-Experts |
| 作者 | Nan Du、Yanping Huang、Andrew M. Dai 等（Google） |
| 发表 | ICML 2022；arXiv:2112.06905（v1 2021-12，v2 2022-08） |
| 问题 | 稠密模型把容量和每 token 计算绑在一起，继续放大成本过高 |
| 方法 | decoder-only；每隔一层把 FFN 换成 64 专家、top-2 门控的 MoE |
| 规模 | 1.2T 总参数 / 96.6B 每 token 激活 / 1.6T token 语料池 |
| 训练 | 1,024 TPU-v4；600B token 的训练与能耗账；Adafactor；bf16 |
| 评测 | 29 个任务（8 个 NLG + 21 个 NLU），zero / one / few-shot |
| 关键词 | 稀疏激活、MoE、top-2 门控、2D 分片、能效 |

把论文压成一句话：

**把 Transformer 的 FFN 每隔一层换成 64 个专家，每个 token 只走 top-2，于是总参数可以堆到 1.2T，而每 token 计算只由 2 个专家决定；代价是显存、通信和工程复杂度仍然随总参数增长。**

三个关键数字：

- **1.2T / 96.6B / 8%**：最大模型的总参数 / 每 token 激活参数 / 激活占比；
- **350 → 180 GFLOPs/token**：GPT-3 与 GLaM 的推理计算量，约减半；
- **1,287 → 456 MWh**：GPT-3 与 GLaM 的训练能耗，约三分之一。

先提醒三个口径：

- 1.2T 是**总参数**，不是每 token 计算；每 token 只激活 96.6B，但显存里仍然要放下 1.2T；
- “三分之一能耗”是**只算训练**、按 600B token 计的账；如果只看追平 GPT-3 所需的 280B token，是 1/6，不含推理和硬件制造；
- 29 个任务是 GPT-3 评测集的**子集**，而且报的是任务平均分，不是每个任务都赢。

## 01 | 问题：稠密模型的成本墙

GPT-3 把 decoder-only 语言模型推到 175B 参数，靠 in-context learning 在大量任务上做零样本和少样本。但它的账很重：每个 token 约 350 GFLOPs，训练能耗约 1,287 MWh。Gopher 280B、Megatron-Turing NLG 530B 继续把参数往上推，成本也一起往上走。

稠密模型的结构决定了这件事：总参数等于每 token 激活参数，`nparams = nact-params`。每预测一个 token，所有参数都要参与计算，所以 FLOPs 随参数量线性增长。参数翻倍，单 token 计算翻倍，训练和推理的成本都翻倍。

MoE 提供的是另一条路：放很多个专家，但每个 token 只激活其中少数几个。这样，**容量由总参数决定，计算由激活专家数决定**，两者可以分开。Shazeer 等 2017 年用 top-4 门控把 MoE 做到 137B，GShard 用 top-2 把 encoder-decoder 做到 600B 做翻译，Switch 用 top-1 把模型做到 1.6T 做微调。GLaM 的差别在于：它是 **decoder-only**，评测的是 **few-shot in-context learning**，而且第一次在这个 setting 下、这个规模上，系统性地比较稀疏模型和同算力稠密模型。

论文把四本账分得很清楚，后面会反复用到：

- **容量**：总参数，决定模型能存多少知识；
- **计算**：每个 token 的浮点运算，决定训练和推理的算力；
- **显存**：参数、优化器状态、激活，决定一张卡能放多少；
- **通信**：专家输入输出跨设备传输，决定集群效率。

MoE 省的是第二本账，不是第一、第三、第四本。把“稀疏”理解成“参数少”或“显存省”都是误读。GLaM 的 1.2T 参数仍然要占 1.2T 的显存，只是每个 token 不必把 1.2T 全部算一遍。

| 账本 | 稠密模型 GPT-3 | GLaM 64B/64E |
|---|---|---|
| 容量（总参数） | 175B | 1.2T |
| 每 token 计算 | 350 GFLOPs | 180 GFLOPs |
| 显存 / 通信 | 随总参数 | 仍随总参数，不随激活参数 |

这张表是整篇文章的骨架。GLaM 的收益来自第二行，压力来自第三行。

![稠密模型与稀疏 MoE 的账本](images/fig01-dense-vs-sparse.png)

*图 1：稠密模型把所有参数都算一遍；GLaM 只把 top-2 专家算一遍，总参数和每 token 计算被拆成两本账。*

## 02 | 架构：每隔一层，把 FFN 换成 64 个专家

GLaM 是 decoder-only 的 Transformer。最大模型 64 层，模型维度 8,192，128 个注意力头，每个头 128 维，FFN 隐层 32,768。它没有每一层都用 MoE，而是**每隔一层**把标准 FFN 换成一个 MoE 层，共 32 个 MoE 层；每个 MoE 层有 64 个专家，每个 token 选 top-2。

![GLaM 的整体结构](images/fig02-architecture.png)

*图 2：每隔一层把 FFN 换成 MoE；门控从 64 个专家里选 top-2，加权求和后进入下一层。*

MoE 层的计算可以写成：

```text
g = Softmax(x · W_g)
S = Top2(g)
y = Σ_{i∈S} g_i · Expert_i(x)
```

门控是一个可学习的线性层加 softmax。对每个 token，它给出 64 个专家的概率分布，取最大的两个，按权重把两个专家的输出加起来。实现上通常会对 top-2 的权重重新归一化，让两个权重和为 1；论文没有把这个细节展开，但这是 MoE 的常见做法。

这里有两个容易误解的点。

第一，**“64 个专家”不等于“每个 token 算 64 个专家”**。每个 token 在每个 MoE 层只算 2 个专家，32 个 MoE 层一共算 64 个专家 FFN。专家数从 64 加到 256，每 token 的计算几乎不变，变的是总参数、显存和路由的选择空间。

第二，**O(E²) 说的是组合数，不是计算量**。论文说 top-2 带来 O(E²) 种专家组合；64 个专家时，数量级是 64² ≈ 4,000 种。它描述的是模型可以走的不同路径，不是说每个 token 要算 4,000 个专家。

除了 MoE，GLaM 还改了两处标准 Transformer 的细节：

- 用**逐层相对位置偏置**（Dai 等 2019，Transformer-XL）替换绝对位置嵌入；
- 非 MoE 层的 FFN 用 **GLU + GELU**：先做两个线性变换的逐元素乘积，再过 GELU。

这些改动不是论文的重点，但它们说明 GLaM 不是“把 GPT-3 的 FFN 直接换成 MoE”那么简单，底层还对位置编码和 FFN 做了调整。

### 1.2T 和 96.6B 是怎么来的

GLaM 的命名容易让人误会。`GLaM (64B/64E)` 里的 `64B` 不是总参数，而是**稠密底座大小**；`64E` 是每个 MoE 层的专家数。总参数是 1.2T，激活参数是 96.6B。

论文没有给出每个专家的精确参数量。按 1.2T 的总量级和 2,048 个专家粗摊，可以建立一个量级账：

```text
32 层 × 64 专家 = 2,048 个专家
1.2T 总参数 - 约 64B 非专家部分 ≈ 1.1T
每个 token 激活 32 层 × 2 = 64 个专家
64 个专家 + 约 64B 非专家部分 ≈ 96.6B
```

平均每个专家约 0.5B 参数；每个 token 在 32 个 MoE 层各选 2 个专家，共 64 个专家 FFN，约 32B 激活参数；加上约 64B 非专家部分，就是 96.6B。这个拆法是近似，和论文的 1.2T/96.6B 有舍入，但足够解释“为什么总参数是激活参数的 12 倍”。

论文训练了一整个家族，用来做同算力对比：

| 模型 | 总参数 | 每 token 激活 |
|---|---|---|
| 0.1B | 130M | 130M |
| 0.1B/64E | 1.9B | 145M |
| 1.7B | 1.7B | 1.7B |
| 1.7B/32E | 20B | 1.878B |
| 1.7B/64E | 27B | 1.879B |
| 1.7B/128E | 53B | 1.881B |
| 1.7B/256E | 105B | 1.886B |
| 8B | 8.7B | 8.7B |
| 8B/64E | 143B | 9.8B |
| 137B | 137B | 137B |
| 64B/64E | 1.2T | 96.6B |

这张表最值得注意的是 `8B/64E`：总参数 143B，是 `8B` 稠密模型的 16 倍多，但每 token 激活只有 9.8B，和 8B 稠密模型同一档。`64B/64E` 也是一样：总参数 1.2T，激活 96.6B，低于 137B 稠密模型，但论文报告它的平均分更高。

![GLaM 模型家族](images/fig03-model-family.png)

*图 3：横轴是每 token 激活参数，纵轴是总参数；MoE 把模型推到远离对角线的位置，总参数涨、激活参数不涨。*

### 2D 分片：让一个专家跨多张卡

1.2T 参数不可能放在一张 TPU 上。GLaM 用的是 Xu 等 2021 的 **2D 分片**算法（GSPMD）：

```text
专家权重 [E, M, H]：沿 E 和 H 切
激活     [B, S, M]：沿 B 和 M 切
同一专家下标跨 MoE 层放在同一组设备
```

`E` 是专家数，`M` 是模型维度，`H` 是 FFN 隐层。把专家权重沿专家维和隐层维切开，意味着**一个专家可以跨多张设备**，不必像 Switch-C 那样要求一个专家塞进一个 TPU 核。把激活沿 batch 和模型维切开，则保证数据和计算在所有设备上没有冗余。

论文还有一个工程细节：把不同 MoE 层里**相同下标的专家放在同一组设备**上，这样重复的 MoE 模块可以包进一个 while 循环，编译一次、复用多次，降低编译时间。剩下的张量分片属性由 GSPMD 的编译器 pass 自动推导。

这套分片是 GLaM 能把 1.2T 跑在 1,024 张 TPU-v4 上的关键。它解决的是“放得下、算得动”的问题，不改变 MoE 的算术：总参数还是 1.2T，每 token 还是只算 top-2。

## 03 | 数据：质量比数量更重要

GLaM 构建了一个约 **1.6T token** 的语料池，来源包括网页、对话、书籍、维基百科、论坛和新闻。网页占大头，但原始网页质量参差不齐，所以论文先训练了一个**文本质量分类器**。

分类器是 feature hash 的线性分类器，正例是人工筛选的文本（维基百科、书籍、少量精选网站），负例是其他网页。它给每个网页打一个质量分，然后按 **Pareto 分布**采样：高分网页更常被抽到，但低分网页也有机会进入，避免分类器带来系统性偏差。最终从约 **7T token** 的原始网页里，筛出 **143B token** 的过滤网页。

| 数据源 | 可用 token | 混合权重 |
|---|---|---|
| 过滤网页 | 143B | 0.42 |
| 对话 | 174B | 0.28 |
| 书籍 | 390B | 0.20 |
| 维基百科 | 3B | 0.06 |
| 论坛 | 247B | 0.02 |
| 新闻 | 650B | 0.02 |

这张表有一个非常重要的读法：**“可用 token”是各数据源的池子大小，“混合权重”是采样权重，两者不能直接相乘当成最终占比。** 新闻有 650B token，但权重只有 0.02；维基百科只有 3B token，权重却有 0.06。权重是按小模型上的表现调的，同时要避免维基百科这类小而高质量的数据源被过度采样。6 个权重加起来是 1.00。

![GLaM 的数据管线](images/fig04-data-mixture.png)

*图 4：约 7T 原始网页先过质量分类器，筛出 143B；再按权重和其他来源混合成 1.6T 语料池，训练时从中采样。*

论文还做了一个干净的数据质量对照实验：用 1.7B/64E 模型，一组用过滤后的网页，一组把过滤网页换回未过滤网页，混合比例不变。结果是**过滤数据在 NLG 和 NLU 上都更好，而且 NLG 的提升更大**。作者的解释是：NLG 要求模型生成高质量语言，预训练语料的质量直接影响生成能力；NLU 更多是判别，对语料质量的敏感度低一些。

这个结论和“数据越多越好”的直觉不完全一样。GLaM 的立场是：**如果目标是高质量的自回归语言模型，不应该为了数量牺牲质量。** 这句话放在 2021 年，和后来强调数据清洗、去重、质量分类的路线是一致的。

### 训练配方

| 项目 | 设置 |
|---|---|
| 序列长度 | 1,024 |
| batch | 最多 1M token |
| dropout | 0 |
| 优化器 | Adafactor |
| 学习率 | 0.01 前 10K 步，之后 1/√t |
| 辅助损失 | 0.01 |
| 词表 | SentencePiece 256K |
| 精度 | 权重 fp32，激活 bf16 |
| 硬件 | 1,024 TPU-v4 |

几个细节值得注意：

- **dropout 设为 0**。训练语料的 token 数远大于训练过程处理的 token 数，作者认为不需要 dropout 正则；
- **Adafactor** 用 factored second-moment estimation 省显存，β1 = 0、β2 = 0.99、更新裁剪 1.0；
- **辅助损失系数 0.01**，来自 GShard，用来鼓励专家负载均衡，避免所有 token 挤到少数专家；
- **权重 fp32、激活 bf16**，在 1.2T 规模下兼顾数值稳定和显存；
- **batch 最多 1M token**，这是“大 batch”能摊薄专家并行通信开销的前提。

训练万亿参数模型没有多少调参空间，论文分享了三条稳定性经验：

1. **先训小模型到收敛**，尽早暴露数据和基础设施问题；
2. 如果梯度里出现 NaN/Inf，**跳过这个 batch 的权重更新**；如果更新后变量出现 Inf，就从更早的检查点重启；
3. 遇到罕见的大波动或 NaN/Inf，**从健康的早期检查点重启**，并利用重新加载 batch 的随机性跳出失败状态。

这些不是漂亮的算法，而是大规模训练的真实工程。GLaM 的贡献之一，就是把这些“脏活”写进了论文。

## 04 | 评测：29 个任务，平均分赢，但不是每个都赢

GLaM 的评测集来自 GPT-3，但做了裁剪：去掉 7 个合成任务（算术、单词重排）和 6 个机器翻译任务，剩下 **29 个任务**，包括 8 个自然语言生成（NLG）任务和 21 个自然语言理解（NLU）任务。

NLG 任务是 TriviaQA、NQs、WebQS、SQuADv2、LAMBADA、DROP、QuAC、CoQA；NLU 任务包括 HellaSwag、StoryCloze、Winograd、WinoGrande、RACE、PIQA、ARC、OpenBookQA、BoolQ、COPA、RTE、WiC、MultiRC、WSC、ReCoRD、CB、ANLI 等。NLU 大多被改写成“从选项里选一个”的形式，用归一化的 log-likelihood 打分；ReCoRD 和 COPA 用未归一化的 loss 更好，所以单独处理。

评测协议是 zero-shot、one-shot、few-shot：

- zero-shot 大多直接在开发集上评；
- one/few-shot 从该任务的训练集里随机抽示例，示例和评测样本之间用两个换行拼接；
- 生成任务用 beam search，宽度 4；
- 毒性分析用 top-k 采样，k = 40，温度 1。

先看总账。Table 1 的对比是整篇论文最常被引用的数字：

| 设置 | GPT-3 175B | GLaM 64B/64E |
|---|---|---|
| Zero-shot | 56.9 | 62.7 |
| One-shot | 61.6 | 65.5 |
| Few-shot | 65.2 | 68.1 |

![29 个任务的平均分](images/fig05-benchmarks.png)

*图 5：29 个任务分成 8 个 NLG 和 21 个 NLU；GLaM 在 zero、one、few-shot 三档的平均分都高于 GPT-3。*

把 29 个任务拆成 NLG 和 NLU 两组，差距更清楚：

| 设置 | NLG 平均（GPT-3 → GLaM） | NLU 平均（GPT-3 → GLaM） |
|---|---|---|
| Zero-shot | 47.6 → 54.6 | 60.8 → 66.2 |
| One-shot | 52.9 → 58.4 | 65.4 → 68.6 |
| Few-shot | 58.8 → 61.6 | 68.4 → 71.4 |

GLaM 在 7 个任务类别里有 6 个平均更好，只有一类落后。这个“6/7”是论文 Figure 1 的说法，指的是类别平均，不是 29 个任务逐个都赢。

### 赢在哪里，输在哪里

把具体任务摊开，模式很明显：**GLaM 在知识密集、开放域问答类任务上优势最大，在一些语言建模和常识任务上并不占优。**

| 任务 | GPT-3（zero / few） | GLaM（zero / few） |
|---|---|---|
| TriviaQA | 64.3 / 71.2 | 71.3 / 75.8 |
| NQs | 14.6 / 29.9 | 24.7 / 32.5 |
| DROP | 23.6 / 36.5 | 57.3 / 58.6 |
| SQuADv2（EM） | 52.6 / 64.9 | 64.7 / 67.0 |
| BoolQ | 60.5 / 77.5 | 83.1 / 83.1 |
| WSC | 65.4 / 75.0 | 85.3 / 85.6 |
| LAMBADA | 76.2 / 86.4 | 64.2 / 86.6 |
| HellaSwag | 78.9 / 79.3 | 76.6 / 77.2 |
| CoQA | 81.5 / 85.0 | 78.8 / 79.6 |

TriviaQA、NQs、DROP、SQuADv2、BoolQ、WSC 这些任务，GLaM 的优势很大；LAMBADA、HellaSwag、CoQA 这些任务，GPT-3 在 zero-shot 上更好，few-shot 则接近或互有胜负。论文的解释是：MoE 的额外容量主要提升了**知识型任务**的表现，开放域问答就是最直接的检验；而语言建模类的任务，稠密模型在同等 FLOPs 下并不吃亏。

TriviaQA 值得单独看，因为它是“容量存知识”的典型：

| 模型 | 设置 | 分数 |
|---|---|---|
| GPT-3 | zero-shot（dev） | 64.3 |
| GPT-3 | one-shot（dev） | 68.0 |
| GPT-3 | 64-shot（test） | 71.2 |
| KG-FiD large | 微调（test） | 69.8 |
| Switch-C | 微调（dev） | 47.5 |
| GLaM | one-shot（dev） | 75.8 |
| GLaM | one-shot（test） | 75.0 |

GLaM 只用 **1 个示例**，在 dev 上拿到 75.8，比之前微调的 SOTA（KG-FiD，69.8）高 8.6%；在 test server 上拿到 75.0，比 GPT-3 的 64-shot 高 5.3%。这说明在开放域问答上，1.2T 总参数带来的容量确实转化成了知识存储能力，而每 token 只激活 96.6B 并不妨碍它调用这些知识。

### 社会维度：WinoGender 与毒性

论文花了单独一节做伦理分析，这在 2021 年的大模型论文里不算常见。

WinoGender 测的是代词消解里的性别偏见。GLaM 在 one-shot 设置下拿到 **71.7%**，GPT-3 是 64.2%；更有意思的是，`he` 示例 70.8%、`she` 示例 72.5%，刻板示例和反刻板示例都是 71.7%。论文声称，据作者所知，这是第一次在 WinoGender 上把刻板与反刻板的差距压到零。这个结果只能说明这个基准上的差距变小了，不等于模型没有性别偏见；论文自己也强调，大模型的偏见测量还缺更严格的方法。

毒性方面，论文用 RealToxicityPrompts 和 Perspective API，对 10K 个 prompt 各生成 25 条续写，看 prompt 毒性和续写毒性的关系。结论是：**毒性退化随模型规模大致不变**，0.1B/64E 这个小 MoE 变体有点不稳定；即使 prompt 的毒性很低，25 条续写里也可能有一条被判为有毒。这个结论对大模型部署很重要：平均毒性不随规模恶化，不代表单次生成就安全。

### 数据污染

1.6T token 的语料池很大，评测集可能混进预训练数据。论文按 GPT-3 和 FLAN 的方法做了 n-gram 重叠分析，结论是“与之前工作大致相当”。但具体数字值得看一眼：

| 数据集 | 重叠（dirty / total） | 干净比例 |
|---|---|---|
| StoryCloze | 1,871 / 1,871 | 0.0% |
| QuAC | 7,353 / 7,354 | 0.01% |
| ReCoRD | 9,861 / 10,000 | 1.39% |
| DROP | 9,361 / 9,536 | 1.84% |
| BoolQ | 3,013 / 3,270 | 7.86% |
| COPA | 3 / 100 | 97.0% |
| NQs | 141 / 3,610 | 96.09% |
| WinoGrande | 6 / 1,767 | 99.66% |

StoryCloze、QuAC、ReCoRD、DROP 这几个任务的重叠很高，读它们的分数时要保留一分警惕。n-gram 碰撞不等于模型背答案，但它会削弱“零样本泛化”的强度。论文的态度是“和之前工作差不多”，这个说法是诚实的，但不足以让所有任务都变成干净的泛化测试。

### 附：29 个任务逐项分数

下面这张表把 Table 11 的 29 个数据集摊开，列是“GPT-3 zero / few”和“GLaM zero / few”。few-shot 的示例数在论文里各不相同，GPT-3 和 GLaM 也可能不同，所以这张表适合看趋势，不适合逐项横比。

| 任务 | GPT-3 zero / few | GLaM zero / few |
|---|---|---|
| TriviaQA | 64.3 / 71.2 | 71.3 / 75.8 |
| NQs | 14.6 / 29.9 | 24.7 / 32.5 |
| WebQS | 14.4 / 41.5 | 19.0 / 41.1 |
| LAMBADA | 76.2 / 86.4 | 64.2 / 86.6 |
| HellaSwag | 78.9 / 79.3 | 76.6 / 77.2 |
| StoryCloze | 83.2 / 87.7 | 82.5 / 86.7 |
| Winograd | 88.3 / 88.6 | 87.2 / 88.6 |
| WinoGrande | 70.2 / 77.7 | 73.5 / 79.2 |
| DROP | 23.6 / 36.5 | 57.3 / 58.6 |
| CoQA | 81.5 / 85.0 | 78.8 / 79.6 |
| QuAC | 41.5 / 44.3 | 40.3 / 42.7 |
| SQuADv2（F1） | 62.1 / 69.8 | 71.1 / 71.8 |
| RACE-m | 58.4 / 58.1 | 64.0 / 66.9 |
| RACE-h | 45.5 / 46.8 | 46.9 / 49.3 |
| PIQA | 81.0 / 82.3 | 80.4 / 81.8 |
| ARC-e | 68.8 / 70.1 | 71.6 / 78.9 |
| ARC-c | 51.4 / 51.5 | 48.0 / 52.0 |
| OBQA | 57.6 / 65.4 | 53.4 / 63.0 |
| BoolQ | 60.5 / 77.5 | 83.1 / 83.1 |
| COPA | 91.0 / 92.0 | 90.0 / 93.0 |
| RTE | 63.5 / 72.9 | 67.9 / 76.2 |
| WiC | 0.0 / 55.3 | 50.3 / 56.3 |
| MultiRC | 72.9 / 74.8 | 73.7 / 77.5 |
| WSC | 65.4 / 75.0 | 85.3 / 85.6 |
| ReCoRD | 90.2 / 89.0 | 90.3 / 90.6 |
| CB | 46.4 / 82.1 | 48.2 / 84.0 |
| ANLI R1 | 34.6 / 36.8 | 39.2 / 44.3 |
| ANLI R2 | 35.4 / 34.0 | 37.3 / 41.2 |
| ANLI R3 | 34.5 / 40.2 | 41.3 / 44.7 |

*表注：OBQA = OpenBookQA；WiC 的 GPT-3 zero-shot 在论文原表里是 0.0，可能是评测格式导致的异常值，不宜当作真实能力；SQuADv2 这里用 F1，EM 在正文里单列。*

## 05 | 缩放：更多专家，更多数据，更少算力

GLaM 的缩放研究有三条轴：**同算力下 MoE vs 稠密、专家数量、数据量**。

### 同算力：MoE 在更大规模上拉开差距

Figure 3 的核心结论是：在每 token 有效 FLOPs 相近的情况下，MoE 模型的平均分高于稠密模型；小规模时两者接近，规模越大，MoE 的优势越明显。NLG 和 NLU 都是这个趋势。

这不是“MoE 一定更好”的定理，而是“在这个数据、这个训练配方、这个规模区间里，MoE 的容量换来了更高的分数”。超过这个区间会怎样，论文没有给出外推。

![MoE 与稠密模型的缩放](images/fig06-scaling.png)

*图 6：左图是同算力下 MoE 与稠密模型的分数曲线；右图是固定 1.7B 底座、把专家数从 1 加到 256，收益存在但递减。*

### 专家数量：从 1 到 256，收益递减

附录 B 做了一个干净的实验：固定 1.7B 的稠密底座，把每个 MoE 层的专家数从 1 加到 256。专家数指数增长，但每 token 激活参数几乎不变（1.7B → 1.886B），所以每 token FLOPs 基本不变。

结果是：**在固定每 token 计算预算下，增加专家数一般会提升预测性能，但收益递减。** 1 → 4 → 16 → 64 → 256，曲线往上走，但斜率越来越小。这个实验支撑了 GLaM 的核心主张：稀疏激活把“加参数”和“加计算”解耦了，至少在专家这个维度上，加参数可以不以加计算为代价。

但“收益递减”也说明，专家不是免费的。总参数从 1.7B 涨到 105B（约 62 倍），激活只从 1.7B 涨到 1.886B（约 1.1 倍），分数提升却是有限的。容量有收益，但不是线性的。

### 数据效率：280B token 追平 GPT-3 的 300B

Figure 4 比较了 MoE 和稠密模型的学习曲线，横轴是训练 token 数。论文的结论是：**GLaM 64B/64E 用 280B token 训练，在 6 个设置里有 4 个大幅超过 GPT-3 的 300B token 结果，另外 2 个打平。**

这 6 个设置是 zero/one/few-shot × NLG/NLU。4 个大幅超过的是 zero-shot NLU、one-shot NLU、one-shot NLG、few-shot NLG；打平的是 zero-shot NLG。换句话说，GLaM 不是靠“看得更多”赢的，它在更少的 token 上就追平或超过了 GPT-3。这和“数据质量比数量更重要”的结论互相呼应。

### 算力与能耗：两笔账要分开

论文的能效数字有两套，很容易混：

- **600B token 的完整训练**：456 MWh，约为 GPT-3 1,287 MWh 的 1/3；
- **280B token 追平 GPT-3**：213 MWh，约为 GPT-3 的 1/6；1,024 张 TPU-v4 跑 574 小时。

| 指标 | GPT-3 175B | GLaM 64B/64E |
|---|---|---|
| 推理 FLOPs / token | 350G | 180G |
| 训练能耗（600B token） | 1,287 MWh | 456 MWh |
| 追平 GPT-3 的能耗（280B token） | — | 213 MWh |
| 训练 CO2 | 552 t（GPT-3 全程） | 18.7 t（280B token） |

能耗估算的口径是：数据中心 PUE 1.11（GPT-3 是 1.10），每张 TPU-v4 实测系统功率 326W；280B token 对应 18.7 吨净 CO2e，600B token 对应 40.2 吨。GPT-3 的 552 吨来自 Patterson 等 2021 的估算。这些数字只覆盖训练，不含推理、不含硬件制造、不含数据中心建设。

![训练能耗与推理计算](images/fig07-efficiency.png)

*图 7：推理 FLOPs 约减半；训练能耗按 600B token 是 1/3，按 280B token 追平 GPT-3 是 1/6；两笔账不能混。*

推理侧，论文报的是 FLOPs/token：350G → 180G，约减半。但 FLOPs 不等于延迟。MoE 推理要在每层做 token 的 dispatch/combine，跨设备通信；1.2T 参数也意味着所有专家都要常驻在集群的显存里。论文在 Discussion 里明确说：稀疏模型参数多、需要的设备多，**在服务流量低的时候，单位请求的服务成本反而更高**。这是 MoE 的固有 trade-off，不是 GLaM 的实现问题。

## 06 | 边界：哪些数字不能直接搬

把这篇论文读成“1.2T 打败 175B”是不够的。下面这些边界，决定了它的结论能用到哪里。

**第一，总参数和激活参数是两本账。** 1.2T 是总参数，96.6B 是每 token 激活；显存、通信、服务成本仍然随 1.2T 走。论文的“约 7 倍于 GPT-3”是总参数口径（1.2T / 175B ≈ 6.9），激活参数只有 GPT-3 的 55%。说“GLaM 比 GPT-3 大 7 倍”时，最好补一句“但每 token 只算一半”。

**第二，“三分之一能耗”是训练账，而且是 600B token 的账。** 如果只看追平 GPT-3 的 280B token，是 1/6；如果算推理和硬件，比例会变。论文没有给出推理总能耗，只给了 FLOPs/token。

**第三，1.6T 是语料池，不是 64B/64E 的实际训练 token 数。** 论文主实验的学习曲线到 631B token，能耗账按 600B token 计；“1.6T token 数据集”指的是可用的语料规模。把 1.6T 当成实际训练量，会把能耗和成本算错。

**第四，FLOPs/token 不是延迟。** MoE 的 AllToAll 通信、专家并行的负载不均、batch 大小都会影响实际吞吐。论文报的是理论计算量，不是端到端服务延迟。

**第五，29 个任务是子集，平均分不是每个任务。** GLaM 在 7 个类别里赢 6 个，但 LAMBADA、HellaSwag、CoQA 等任务上 GPT-3 在 zero-shot 上更好，few-shot 也互有胜负。把“平均更高”说成“全面更好”是过度概括。

**第六，评测集有污染。** 论文自己报了 n-gram 重叠，StoryCloze、QuAC、ReCoRD、DROP 的重叠很高。虽然作者说和之前工作相当，但这些任务上的零样本分数不宜当作纯粹的泛化证据。

**第七，数据不可复现，模型未公开。** 1.6T token 的语料、质量分类器、训练细节都在 Google 内部；论文没有公开 checkpoint。论文的工程细节很多，但复现门槛极高。

**第八，只做英文，只做基座模型。** 29 个任务都是英文；GLaM 没有做指令微调，和后来的 InstructGPT、FLAN 不是同一条线。它的“few-shot”是 in-context learning，不是指令遵循。

**第九，top-2 是折中，不是定理。** 论文说选 2 个专家是预测性能与训练/服务效率之间的 trade-off；把 k 调大，每 token FLOPs 更高，模型更“稠密”；k 太小，容量又不够。2 不是 universally optimal。

**第十，路由不可解释。** 论文没有分析专家学到了什么，也没有证明专家有语义 specialization。门控是动态的，同一个 token 在不同上下文里可能走不同专家；把它当成“可解释的模块化”是过度解读。

**第十一，WinoGender 的“差距归零”只在一个基准上。** 论文的共现分析仍然显示明显的联想偏见，毒性分析也显示低毒 prompt 仍可能生成有毒续写。一个基准的进步不等于偏见消失。

**第十二，能耗是估算，不是审计。** 326W/TPU、PUE 1.11、0.088 tCO2e/MWh 都是论文给出的参数；没有第三方审计，也没有包含硬件制造和数据中心建设。

这些边界不是要否定论文，而是提醒：GLaM 的强项是“在给定算力下把容量做大”，不是“所有维度都更便宜”。它的收益和代价都很具体。

## 07 | 位置：从 GShard 到后来的 MoE

把 GLaM 放进 MoE 的谱系里，它处在几个节点的交叉口：

- **Shazeer 等 2017**：稀疏门控 MoE 的起点，LSTM + top-4，证明千亿参数可以只算少数专家；
- **GShard 2020**：top-2、专家容量、辅助损失、GSPMD 自动分片，把 MoE 做到 600B，做 100 语言翻译；
- **Switch 2021**：top-1、1.6T，证明稀疏模型可以在微调任务上工作，但训练稳定性需要额外配方；
- **GLaM 2021**：decoder-only、64 专家 top-2、1.2T，第一次在 few-shot in-context learning 上系统性地展示稀疏模型对同算力稠密模型的优势；
- **ST-MoE 2022**：router z-loss、微调协议，把稀疏专家的稳定性往前推；
- **DeepSeekMoE 2024、Mixtral 2024**：细粒度专家、共享专家、开放权重，把 MoE 带进开源社区。

GLaM 的直接影响不一定是“大家都去训 1.2T”，而是它把几个问题摆到了台面上：**总参数和激活参数要分开报、训练能耗要按 token 数说清楚、MoE 的收益主要在知识型任务、服务成本在低流量时反而更高。** 这些口径后来成了 MoE 论文的常规检查项。

![MoE 的谱系](images/fig08-lineage.png)

*图 8：从 Shazeer 2017 的稀疏门控，到 GShard、Switch、GLaM，再到 ST-MoE 与 DeepSeekMoE；GLaM 的位置是“decoder-only + few-shot + 1.2T”。*

另一个容易被忽略的点是数据。GLaM 用一整节讲质量分类器和过滤网页，结论是“质量比数量更重要”。在 2021 年，这个结论和“大力出奇迹”的主流叙事不完全一致；后来数据清洗、去重、质量分类成为大模型预训练的标配，GLaM 是早期的系统证据之一。

## 08 | 结论

GLaM 的核心不是“1.2T”这个数字，而是**把容量和每 token 计算拆开**：64 个专家、top-2 门控，让总参数可以到 1.2T，而每 token 只算 96.6B；代价是显存、通信和服务复杂度仍然随总参数走。

它的成绩单要按口径读：推理 FLOPs 约为 GPT-3 的一半，600B token 训练能耗约为三分之一，280B token 追平 GPT-3 时约为六分之一；29 个任务平均分更高，但知识型任务赢得多，语言建模类任务不一定赢。

如果只用一句话总结这篇论文：**稀疏激活买的是“更大的容量、更低的每 token 计算”，不是“更便宜的显存和通信”；GLaM 证明这笔交易在 1.2T 规模上划算，但也把它的边界写得很清楚。**

## 参考文献

1. Du, N., Huang, Y., Dai, A. M., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML 2022. arXiv:2112.06905.
2. Brown, T., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS 2020.
3. Shazeer, N., Mirhoseini, A., Maziarz, K., et al. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR 2017. arXiv:1701.06538.
4. Lepikhin, D., Lee, H., Xu, Y., et al. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR 2021. arXiv:2006.16668.
5. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 2022. arXiv:2101.03961.
6. Zoph, B., Bello, I., Kumar, S., et al. ST-MoE: Designing Stable and Transferable Sparse Expert Models. 2022. arXiv:2202.08906.
7. Dai, Z., Yang, Z., Yang, Y., et al. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019.
8. Dauphin, Y. N., Fan, A., Auli, M., Grangier, D. Language Modeling with Gated Convolutional Networks. ICML 2017.
9. Hendrycks, D., Gimpel, K. Gaussian Error Linear Units (GELUs). 2016. arXiv:1606.08415.
10. Xu, Y., Lee, H., Chen, D., et al. GSPMD: General and Scalable Parallelization for ML Computation Graphs. 2021. arXiv:2105.04663.
11. Shazeer, N., Stern, M. Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML 2018.
12. Kudo, T., Richardson, J. SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing. EMNLP 2018.
13. Kaplan, J., McCandlish, S., Henighan, T., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
14. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. NeurIPS 2022.
15. Rae, J. W., Borgeaud, S., Cai, T., et al. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. 2021. arXiv:2112.11446.
16. Smith, S., Patwary, M., Norick, B., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model. 2022. arXiv:2201.11990.
17. Patterson, D., Gonzalez, J., Le, Q., et al. Carbon Emissions and Large Neural Network Training. 2021. arXiv:2104.10350.
18. Rudinger, R., Naradowsky, J., Leonard, B., Van Durme, B. Gender Bias in Coreference Resolution. NAACL 2018.
19. Gehman, S., Gururangan, S., Sap, M., et al. RealToxicityPrompts: Evaluating Neural Toxic Degeneration in Language Models. Findings of EMNLP 2020.
20. DeepSeek-AI. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. 2024. arXiv:2401.06066.
