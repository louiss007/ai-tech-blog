# Gemma 2：小模型的三本账

> 逐节拆解 2024 年 6 月的《Gemma 2: Improving Open Language Models at a Practical Size》
>
> 适合读者：想搞清 2B/9B/27B 的参数口径、蒸馏到底怎么训、滑窗加全局注意力怎么配、以及 27B 的成绩单和安全评测怎么读的读者

2024 年 6 月 27 日，Google DeepMind 发布了 Gemma 2：三个尺寸（2B、9B、27B）、两种 checkpoint（预训练 base 与指令微调 IT）、开放权重。它经常被一句话概括成“谷歌的又一代开源小模型”，但这句话省略了论文真正的重点：**2B 和 9B 不是只用 one-hot 的下一 token 预测训出来的，而是从更大的教师模型做知识蒸馏；27B 反而是从零训练的对照组。** 论文把这条路线写成一句很直白的话：用小模型去拟合教师模型在整个词表上的概率分布，并且用超过理论算力最优量 50 倍的 token 量来训练，用蒸馏“模拟”出比现有 token 更多的训练。

Gemma 2 的另一半故事在架构：局部滑窗注意力和全局注意力每隔一层交替，滑窗 4,096、全局 8,192；三个尺寸都用 GQA，`num_groups = 2`；注意力和最终 logits 都做 tanh 软截断；每个子层前后都加 RMSNorm。这些不是新发明，但组合在一起，把 8K 上下文的推理成本压了下来，也让 27B 在 2.5 倍尺寸的对手面前保持了竞争力。

这篇精读按论文结构走：先看三个尺寸、两条训练路线、两种 checkpoint；再拆参数账、架构、预训练数据与设施、蒸馏、SFT/RLHF 和格式化；然后拆预训练评测、后训练与人类偏好、记忆与隐私、安全与责任；最后看局限、后视镜和结论。所有数字以论文 v3（2024-10-02）为准，遇到论文自己口径不一致的地方，会单独标出来。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Gemma 2: Improving Open Language Models at a Practical Size |
| 作者 | Gemma Team, Google DeepMind |
| 发布 | 2024 年 6 月 27 日；arXiv:2408.00118；本文以 v3（2024-10-02）为准 |
| 尺寸 | 2B、9B、27B |
| Checkpoint | 预训练 base、指令微调 IT |
| 架构 | Decoder-only Transformer；局部滑窗与全局注意力交替；GQA；logit soft-capping；pre-norm 与 post-norm RMSNorm；GeGLU；RoPE；共享嵌入；8,192 上下文 |
| 词表 | 256,128（Gemma/Gemini SentencePiece） |
| 数据 | 2B 2T、9B 8T、27B 13T token；英文 web、代码、科学 |
| 训练路线 | 2B/9B 蒸馏；27B 从零训练 |
| 训练设施 | 2B 512 TPUv5e；9B 4,096 TPUv4；27B 6,144 TPUv5p |
| 后训练 | SFT + RLHF + 模型平均；英文、纯文本；control tokens |
| 关键数字 | 27B：MMLU 75.2、GSM8K 74.0、MATH 42.3、HumanEval 51.8、MBPP 62.6 |
| 人类偏好 | Chatbot Arena Elo：27B 1218、9B 1187、2B 1126 |
| 安全 | Table 18 方向不一；InterCode-CTF 34/76；自我复制 0/10 端到端 |

论文的一句话结论是：

**Gemma 2 的核心不是“又一个 7B 模型”，而是两条路线并排：2B/9B 用教师分布做蒸馏、用远超算力最优的 token 预算换取小模型质量；27B 从零训练，作为这套配方的对照与上限。架构上用局部滑窗加全局注意力、GQA 和 logit 软截断，把 8K 上下文的成本压到“实用尺寸”。**

五个必须记住的数字，以及它们各自的尺子：

- **2T / 8T / 13T**：2B、9B、27B 的预训练 token。尺寸越大，token 越多，但 2B/9B 的关键不是“多”，而是“蒸馏”；
- **2.02B / 8.32B / 26.05B**：三个模型的非嵌入参数；加上 256k 词表的嵌入后，总参数是 **2.61B / 9.24B / 27.23B**。名字是“非嵌入档位”，不是总参数；
- **50×**：论文说 2B/9B 用了超过算力最优量 50 倍的 token 来蒸馏。这是一个“训练 token 预算”的说法，不是“推理便宜 50 倍”，也不是每个尺寸都精确超过 50×（后文会算这笔账）；
- **75.2 / 74.0 / 42.3 / 51.8 / 62.6**：27B 的 MMLU / GSM8K / MATH / HumanEval / MBPP。它在 2.5 倍尺寸的 Llama-3 70B 面前只差几个点，在 Qwen1.5 32B 面前五项全胜；
- **1218 / 1187 / 1126**：27B / 9B / 2B IT 在 Chatbot Arena 的 Elo。Elo 是 2024 年中的快照，会随榜单和时间变化；2B 的置信区间是 ±10，和 1125、1124 的模型基本是平手。

![Gemma 2 的三个尺寸与两条训练路线](images/fig01-overview.png)

*图 1：Gemma 2 的三个尺寸与两条训练路线。2B/9B 做蒸馏，27B 从零训练；三个尺寸共用 256k 词表、8K 上下文和 GQA；名字里的 2B/9B/27B 是非嵌入参数，总参数是 2.61B/9.24B/27.23B。*

## 01 | 全貌：三个尺寸、两条训练路线

Gemma 2 不是 Gemma 1 的简单放大版，而是把“小模型怎么训”这件事拆成了两条路线：

- **2B 和 9B：蒸馏路线。** 用更大的教师模型（9B 的教师是 27B）在每个位置上的概率分布来监督学生，而不是只用 one-hot 的下一个 token；
- **27B：从零训练路线。** 不用蒸馏，用 13T token 直接做下一 token 预测，作为这套配方的对照，也是 9B 的教师。

论文没有解释“为什么 27B 不从更大的模型蒸馏”，但从实验设计可以读出一个合理动机：如果 27B 也蒸馏，9B 的教师就变成了“蒸馏出来的教师”，2B/9B 的增益里会混进教师本身的质量；让 27B 从零训练，至少保证 9B 的教师是一个独立训练出来的上限。另一个现实原因是，27B 已经是这次发布里最大的尺寸，再往上没有同家族的教师可用。

| 项目 | 2B | 9B | 27B |
|---|---|---|---|
| 预训练 token | 2T | 8T | 13T |
| 训练路线 | 蒸馏 | 蒸馏 | 从零 |
| 教师 | 正文未点名（消融用 7B） | 27B | 无 |
| 非嵌入参数 | 2.02B | 8.32B | 26.05B |
| 总参数（含嵌入） | 2.61B | 9.24B | 27.23B |
| 训练芯片 | 512 TPUv5e | 4,096 TPUv4 | 6,144 TPUv5p |
| 定位 | CPU / 端侧 | 单卡 / 单机 | 工作站 / 服务端 |

*2B 的最终教师是谁，论文正文没有点名；它只给了一个 2B 从 7B 教师蒸馏的消融，用来保持和 27B→9B 相近的教师/学生比例。这是复现时的一个缺口。*

两种 checkpoint 的分工：

- **预训练 base**：原始 checkpoint，适合继续预训练、研究、微调；
- **指令微调 IT**：经过 SFT + RLHF + 模型平均，适合对话、指令跟随、问答。

“open”的范围也需要说清楚。论文说“open models”“open weights”，并释放推理/服务代码；但这不等于训练数据、训练代码、数据配方全部开放。读这篇报告时，最好把“open”理解为**开放权重 + 开放推理代码 + 一份详细的安全/责任报告**，而不是完全可复现的开源项目。

还有一个命名坑：Table 18 把 2B 的 IT 模型写成 **2.6B**，用的是“总参数”口径（2.61B）；正文在 Chatbot Arena 那段又写成 **Gemma 2.6B**，但 Table 14 的条目是 `gemma-2-2b-it`、Elo 1126。这里应理解为“Gemma 2 的 2B 模型（总参数 2.6B）”，不是另一个 6B 模型。跨表引用时别把它当成新尺寸。

## 02 | 参数账：2B/9B/27B 都不是总参数

Gemma 系列一直有个容易误读的地方：名字里的 2B/9B/27B 是**非嵌入参数**，不是总参数。原因是它继承了 Gemini 的 256k 词表，嵌入矩阵很大；如果按总参数命名，数字会变成 2.61B/9.24B/27.23B，和社区里“2B/9B/27B”的直觉对不上。

| 模型 | 嵌入参数 | 非嵌入参数 | 总参数 |
|---|---|---|---|
| 2B | 590.1M | 2.025B | 2.615B |
| 9B | 918.0M | 8.324B | 9.242B |
| 27B | 1.180B | 26.047B | 27.228B |

*B/M 为四舍五入；精确整数见论文 Table 2。嵌入参数 = 256,128 × d_model；三个模型都共享输入/输出嵌入，只计一次。2B 的嵌入是 256,128 × 2,304 = 590,118,912，和 Table 2 对得上；9B、27B 同理。*

三个尺寸的架构参数如下：

| 参数 | 2B | 9B | 27B |
|---|---|---|---|
| d_model | 2,304 | 3,584 | 4,608 |
| 层数 | 26 | 42 | 46 |
| Pre-norm / Post-norm | 是 / 是 | 是 / 是 | 是 / 是 |
| 非线性 | GeGLU | GeGLU | GeGLU |
| FFN 维度 | 18,432 | 28,672 | 73,728 |
| 注意力 | GQA | GQA | GQA |
| 头数 | 8 | 16 | 32 |
| KV 头数 | 4 | 8 | 16 |
| 头维 | 256 | 256 | 128 |
| 全局注意力跨度 | 8,192 | 8,192 | 8,192 |
| 滑窗 | 4,096 | 4,096 | 4,096 |
| 词表 | 256,128 | 256,128 | 256,128 |
| 共享嵌入 | 是 | 是 | 是 |

两处值得单独说：

- **27B 的头维是 128，2B/9B 是 256。** 27B 用更多头（32）和更小的头维，2B/9B 用更少头（8/16）和更宽的头维；三个尺寸的 KV 头数都是头数的一半，对应 `num_groups = 2`；
- **FFN 维度直接除以 d_model：2B/9B 是 8×，27B 是 16×。** 论文没有解释这个差异。如果按 GeGLU 的 gate/up 两个分支去理解，27B 的单分支可能仍是 8×；但 Table 1 给的是“Feedforward dim”，读者最好按表里的绝对值引用，别把它当成三个尺寸完全统一的配方。

参数账的实际意义是显存：部署时按总参数算，2B 约 2.61B、9B 约 9.24B、27B 约 27.23B。bf16 下权重分别约 5.2GB、18.5GB、54.5GB；9B 可以在单张 24GB 卡上放下权重，但加上 KV cache 和激活就不一定；27B 通常需要多卡或量化。这是“practical size”里“practical”的一半含义。

## 03 | 架构：滑窗、GQA、软截断

Gemma 2 的架构没有推翻 Transformer，而是做了几处“工程上很值”的修改。论文把它们称为“several known technical modifications”，也就是已知技术的组合，不是新发明。

| 改动 | Gemma 1 | Gemma 2 | 作用 |
|---|---|---|---|
| 注意力 | 2B 用 MQA（1 个 KV 头），7B 用 MHA（16 个 KV 头） | 三个尺寸都用 GQA，`num_groups = 2` | 降 KV cache 和推理成本 |
| 局部/全局 | 全部全局注意力 | 每隔一层交替：局部滑窗 4,096 + 全局 8,192 | 8K 上下文更便宜 |
| logit | 无 | 注意力层 50.0、最终层 30.0 的 tanh 软截断 | 稳定训练 |
| Norm | pre-norm RMSNorm（归一化子层输入） | pre-norm + post-norm RMSNorm（输入和输出） | 稳定深层 |
| 层数 | 18 / 28 | 26 / 42 / 46 | 更深 |

### 3.1 局部滑窗 + 全局注意力

Gemma 2 **每隔一层交替**使用局部滑窗注意力和全局注意力：

- 局部层：每个 token 只看前面 4,096 个 token；
- 全局层：跨度为 8,192，也就是整个上下文。

这样做的直接好处是计算量：局部层的注意力成本随窗口线性增长，不随上下文长度平方增长；全局层隔一层才出现一次，保留了跨全上下文的信息通路。对 8K 上下文来说，这不是“长上下文技术”，而是“把 8K 的成本压低”的技术。论文没有声称超过 8K 的能力，也没有做长度外推。

一个容易误解的点：**“全局注意力跨度 8,192”不等于模型能处理任意长文本。** 它是训练时的上下文上限；滑窗大小在推理时可以调小（Table 10），但那是推理加速的杠杆，不是长度扩展。

### 3.2 GQA：`num_groups = 2`

三个尺寸都用 Grouped-Query Attention，`num_groups = 2`，也就是每 2 个 query 头共享 1 个 KV 头：

| 模型 | 头数 | KV 头数 | 组数 | 头维 | KV cache 相对 MHA |
|---|---|---|---|---|---|
| 2B | 8 | 4 | 2 | 256 | 1/2 |
| 9B | 16 | 8 | 2 | 256 | 1/2 |
| 27B | 32 | 16 | 2 | 128 | 1/2 |

GQA 是 MQA（所有 query 头共享 1 个 KV 头）和 MHA（每个 query 头一个 KV 头）的折中。Gemma 2 没有选最省的 MQA，而是选 2 组，说明它要的是“明显降 KV cache，但不明显掉质量”。Table 8 的消融支持这个选择：9B 上 GQA 的四基准平均是 50.8，MHA 是 50.3；GQA 不降反升，而且参数更少、推理更快。

注意一个跨代差异：Gemma 1 的 2B 用的是 MQA（1 个 KV 头），Gemma 2 的 2B 用的是 GQA（4 个 KV 头）。所以 Gemma 2 2B 的 KV cache 并不是“比 Gemma 1 2B 更省”，而是“比同尺寸 MHA 省一半”；跨代比较要看具体配置，不能只看“MQA→GQA”这个标签。

### 3.3 logit soft-capping

Gemma 2 在**每个注意力层**和**最终输出层**对 logits 做 tanh 软截断：

`logits ← soft_cap * tanh(logits / soft_cap)`

注意力层的 `soft_cap` 是 50.0，最终层是 30.0。这个操作把 logits 限制在 `[-soft_cap, +soft_cap]` 之间，作用是稳定训练，防止 logits 发散。

这里有两个常见误解：

- **它不是采样时的 temperature/top-p。** 软截断发生在前向传播里，参与训练和推理的 logits 计算；temperature/top-p 是解码策略，作用在概率分布上；
- **它不是“把输出限制在 30 或 50”。** tanh 是平滑压缩，不是硬截断；大部分 logits 在范围内时几乎不变，只有极端值被压回来。

### 3.4 pre-norm + post-norm RMSNorm

Gemma 2 在每个 Transformer 子层的输入和输出、注意力层、FFN 层都用了 RMSNorm，而且同时保留 pre-norm 和 post-norm。论文的说法是“stabilize training”，也就是深层网络（26/42/46 层）的训练稳定性。相比 Gemma 1 只归一化每个子层的输入，Gemma 2 多了对输出的归一化，每个子层多一次归一化——这是为更深网络付的稳定性成本。

### 3.5 宽 vs 深：9B 选了更深

Table 9 是 9B 的宽/深消融：同样参数量，宽模型四基准平均 50.8，深模型 52.0。差距不大，但跨基准一致，所以 Gemma 2 选了更深的 9B（42 层）。这也是为什么 9B 的层数比 Gemma 1 7B 的 28 层多很多，而 d_model 只从 3,072 增到 3,584。

| 消融 | 设置 | 结果 | 结论 |
|---|---|---|---|
| 蒸馏 vs 从零 | 2B，500B token，3 基准 | 60.3 → 67.7 | 蒸馏显著更好 |
| 蒸馏随规模 | 200M/400M/1B，教师 7B | 困惑度 23/19/17 → 21/17/15 | 增益随规模保持 |
| GQA vs MHA | 9B，4 基准 | 50.3 → 50.8 | GQA 不降反升，选 GQA |
| 宽 vs 深 | 9B，4 基准 | 50.8 → 52.0 | 更深略好 |
| 滑窗推理 | 9B，4,096/2,048/1,024 | 困惑度 1.63/1.63/1.64 | 可作推理加速杠杆 |
| 格式化 | 12 种组合的 MMLU 标准差 | 2B 2.1；9B 0.9；27B 1.0；Mistral 7B 6.9 | Gemma 2 较稳，但 2B 不如大尺寸 |

*Table 11 还给了 Gemma 1 2B 的 1.5、Gemma 1 7B 的 0.7。格式化鲁棒性不是“越大越稳”：Gemma 1 7B 的 0.7 比 Gemma 2 27B 的 1.0 还低；但 Mistral 7B 的 6.9 说明它对这个评测格式非常敏感。*

![Gemma 2 的架构改动](images/fig02-architecture.png)

*图 2：Gemma 2 的架构改动。局部滑窗 4,096 与全局 8,192 每隔一层交替；GQA 的 `num_groups = 2` 把 KV cache 降到 MHA 的一半；注意力 logits 用 50.0、最终 logits 用 30.0 做 tanh 软截断；每个子层前后都加 RMSNorm。*

## 04 | 预训练：2T/8T/13T 与 6,144 张 TPU

### 4.1 数据

Gemma 2 的预训练数据是**英文为主**的 web 文档、代码和科学文章：

- 2B：2T token；
- 9B：8T token；
- 27B：13T token。

论文明确说：模型不是多模态的，也没有专门为“最先进的多语言能力”训练。数据配比通过类似 Gemini 1.0 的消融确定。分词器沿用 Gemma 1 和 Gemini 的 SentencePiece：拆分数字、保留空白、byte-level 编码，词表 256k。

过滤沿用 Gemma 1 的四件事：降低不受欢迎/不安全语句的风险、过滤某些个人信息或敏感数据、从预训练数据中清除评测集、通过减少敏感输出的扩散来降低复述风险。这四件事都是“降低风险”，不是“保证没有”；后面的记忆与隐私评测会看到具体的度量方式。

### 4.2 训练设施

| 模型 | 芯片 | 数量 | 数据并行 | 模型并行 |
|---|---|---|---|---|
| 2B | TPUv5e | 512 | 512 | 1 |
| 9B | TPUv4 | 4,096 | 1,024 | 4 |
| 27B | TPUv5p | 6,144 | 768 | 8 |

*2B 是 2×16×16 的 TPUv5e；9B 是 8×16×32 的 TPUv4；27B 是 8×24×32 的 TPUv5p。*

优化器状态用类似 ZeRO-3 的方式进一步分片；跨 pod 的数据副本归约走数据中心网络，用 Pathways；编程范式是 JAX 的“single controller”；训练步计算用 GSPMD 分区器，编译器是 MegaScale XLA。这些细节说明 Gemma 2 不是“单机小作坊”训出来的，2B 的 512 张卡也已经是多机规模。

### 4.3 碳足迹

论文估计预训练三个模型的碳排放是 **1,247.61 tCO2eq**。这个数字只覆盖预训练，不含后训练、评测、推理；计算方法是按 TPU 数据中心的小时能耗，加上建设/维护数据中心的额外能耗，再按 Google 的碳中和方法抵消。论文说 Google 数据中心是碳中和的（能效 + 可再生能源采购 + 碳抵消），所以“碳中性适用于我们的实验和运行这些实验的机器”。

读这个数字要注意两点：第一，它是**预训练**的账，不是模型全生命周期的账；第二，碳中和是公司的核算口径，不等于物理上零排放。论文没有给 FLOPs、chip-hours 或每 token 的能耗，所以外部无法独立复算这 1,247.61。

## 05 | 蒸馏：Gemma 2 的主线

### 5.1 目标函数：从 one-hot 到教师分布

普通语言模型训练，每个位置的监督是 one-hot 的下一个 token；蒸馏把 one-hot 换成教师模型在整个词表上的概率分布。论文写的是：

`min_{P_S} Σ_x -P_T(x | x_c) log P_S(x | x_c)`

其中 `P_T` 是教师概率，`P_S` 是学生概率，`x_c` 是上下文。学生不是“猜下一个 token”，而是“匹配教师在每个 token 上的相对偏好”。

这个目标的好处是**每个 token 携带的信息更多**：one-hot 只说“这个 token 是 1，其他都是 0”；教师分布会说“这个 token 概率 0.6，另一个 0.2，其余接近 0”，把类别之间的相似性、模型的犹豫程度都传给了学生。用论文的话说，这是“richer gradients”。

### 5.2 为什么是“超过 50× 算力最优”

论文的动机不是“蒸馏能省训练时间”，而是“小模型仍然欠训练”。它说，小模型最近的提升主要来自增加训练长度，但这条路线只随数据量对数增长；最新的小模型要用到 15T token，才能把 SOTA 提升不到 1-2%。于是 Gemma 2 换了一个思路：**不只用更多唯一 token，而是用蒸馏让每个 token 传递更多信息，从而“模拟”出比现有 token 更多的训练。**

具体做法是：2B/9B 用教师分布训练，token 量超过理论算力最优量的 50 倍。论文的原文是“more than 50× the compute-optimal quantity predicted by the theory”。这句话要拆开读：

- 它是**训练 token 预算**的相对值，不是推理成本，也不是训练速度；
- 它依赖“算力最优量”的定义。按 Chinchilla 的 20 token/参数粗算，2B 的算力最优约 40B，2T 正好约 50×；9B 约 180B，8T 约 44×。所以“50×”是量级说法，不是每个尺寸都精确超过 50×；
- 论文自己也有一处口径对不上：Table 6 说 500B 是 2B 算力最优的 10×，也就是算力最优约 50B；按这个口径，2T 只有 40×。读者应以 2T/8T 的绝对值为准，别把“50×”当成精确的乘法。

### 5.3 消融：蒸馏到底值多少

Table 6 是最直接的证据：2B 模型训练 500B token，从零训的三基准平均是 60.3，从 7B 教师蒸馏是 67.7。500B 已经是 2B 算力最优的 10 倍，蒸馏还能再涨 7.4 个点，说明增益不是“训练不够”造成的。

Table 7 看的是“增益会不会随学生变大而消失”：教师固定 7B，学生 200M/400M/1B，从零训的困惑度是 23/19/17，蒸馏后是 21/17/15。三个尺寸都降了 2 个点，说明增益在规模上保持。论文用这个消融来模拟“27B→9B”的教师/学生比例。

| 实验 | 学生 | 教师 | token | 结果 |
|---|---|---|---|---|
| 蒸馏 vs 从零 | 2B | 7B | 500B | 3 基准平均 60.3 → 67.7 |
| 蒸馏随规模 | 200M | 7B | 未给 | 困惑度 23 → 21 |
| 蒸馏随规模 | 400M | 7B | 未给 | 困惑度 19 → 17 |
| 蒸馏随规模 | 1B | 7B | 未给 | 困惑度 17 → 15 |

*Table 6 的 500B 是消融，不是最终 2B 的 2T；Table 7 的教师固定 7B，是为了模拟 27B→9B 的约 3× 比例。不要把消融数字直接当成最终模型的训练配置。*

### 5.4 教师/学生比例与一个缺口

论文明确 9B 的教师是 27B，比例是 3×。2B 的消融用 7B 教师，比例是 3.5×，论文说这是为了“保持和目标蒸馏 27B→9B 相近的比例”。但 **2B 最终用的教师是谁，正文没有点名**：是按 3× 比例用 9B，还是继续用 7B，还是别的模型，论文没有说。这是复现蒸馏配方时的一个缺口。

另一个缺口是**教师的前向计算成本**。蒸馏要在训练时跑教师的前向，token 量越大，教师成本越高；论文没有给教师的参数量、推理成本、总算力，也没有和“同样 token 从零训”的算力做对比。所以“蒸馏更省”这个结论，严格说只在这篇论文的实验设置里成立：它省的是“达到同样效果所需的训练 token/step”，不是“总算力一定更低”。

![蒸馏：把 one-hot 换成教师分布](images/fig03-distillation.png)

*图 3：蒸馏的目标与证据。学生匹配教师在每个 token 上的分布，而不是 one-hot；2B/9B 用超过算力最优量 50 倍的 token 训练；消融显示 2B 在 500B token 上从 60.3 涨到 67.7，增益随学生规模保持。*

## 06 | 后训练：SFT、RLHF、模型平均

Gemma 2 的后训练是一条三步流水线：SFT → RLHF → 模型平均。数据是**英文、纯文本**的合成数据加人工数据；论文把 Gemma 1.1 的后训练数据扩展了，加入了内部数据和外部公开数据。一个值得注意的细节是：它用了 LMSYS-chat-1M 的 **prompt，但没有用答案**；所有数据都过一遍过滤。

| 阶段 | 数据 | 目标 | 备注 |
|---|---|---|---|
| SFT | 英文、纯文本、合成 + 人工 prompt-response | 行为克隆 + 教师分布蒸馏 | 响应主要由更大的教师生成 |
| RLHF | 英文偏好数据 | 奖励模型 + 策略优化 | 算法类似 Gemma 1.1；奖励模型大一个数量级 |
| 模型平均 | 不同超参的模型 | 平均权重 | WARP/Ramé 2024 |
| 数据过滤 | 合成数据 | 去 PII、有毒、错误自我识别、重复；加入归因/对冲/拒答 | 降幻觉 |
| 格式化 | control tokens | 多轮对话 | 模型以 `<end_of_turn><eos>` 结束 |

### 6.1 SFT

SFT 是行为克隆：在合成和真实 prompt 上，用教师（更大的模型）生成的响应做监督；同时也在学生自己的分布上做蒸馏（Agarwal et al., 2024；Gu et al., 2024）。后者是 on-policy distillation 的思路：让学生先自己生成，再由教师在这些学生分布上给监督，减少“教师分布”和“学生分布”的错配。

### 6.2 RLHF

RLHF 用和 Gemma 1.1 类似的算法，但换了奖励模型：

- 奖励模型在标注的英文偏好数据上训练；
- 奖励模型比策略大一个数量级；
- 奖励模型更偏向对话能力，特别是多轮对话；
- 策略使用的 prompt 和 SFT 阶段相同。

论文没有给 RL 算法名、奖励模型的具体大小、偏好数据量、KL 系数、训练步数。这些是后训练复现的关键参数，但报告里都没有。

### 6.3 模型平均

最后，Gemma 2 把不同超参跑出来的模型做权重平均（Ramé et al., 2024 的 WARP）。这不是简单的“选最好的 checkpoint”，而是把多个模型的权重平均，提升整体表现。论文没有给平均了几个模型、超参怎么采样、平均权重怎么定。

### 6.4 数据过滤：为什么加入“归因、对冲、拒答”

合成数据会带来几类问题：个人信息、不安全/有毒输出、错误的自我识别、重复样本。Gemma 2 用多阶段过滤去掉这些。论文还提到一个有意思的做法：跟随 Gemini，加入一些鼓励“in-context attribution、hedging、refusals”的子集，用来降低幻觉；这些数据不会降低其他指标。

翻成大白话：让模型学会“该引用就引用、该说不知道就说不知道、该拒答就拒答”，比单纯追求“答得多”更能提升事实性。这也是后训练数据工程里比较实用的一条经验。

### 6.5 格式化：`<end_of_turn><eos>`

Gemma 2 沿用 Gemma 1 的 control tokens，但改了格式化 schema：

| Token | 作用 |
|---|---|
| `user` | 用户轮 |
| `model` | 模型轮 |
| `<start_of_turn>` | 轮次开始 |
| `<end_of_turn>` | 轮次结束 |
| `<bos>` | 序列开始 |
| `<eos>` | 序列结束 |

关键变化是：**模型显式地以 `<end_of_turn><eos>` 结束生成**，而 Gemma 1 只生成 `<eos>`。多轮对话时，去掉模型输出的 `<eos>`，补回用户轮的 control tokens，再继续下一轮。

> 第一轮：`<start_of_turn>user` 敲门。`<end_of_turn>` `<start_of_turn>model` 谁？`<end_of_turn><eos>`
>
> 第二轮：去掉模型输出的 `<eos>`，补上用户轮的 control tokens，继续。

这个细节对部署很重要：如果你自己拼 prompt，不按这个模板来，模型会进入训练分布之外，输出质量会明显下降。Gemma 1 的文章里已经强调过 formatter 不是可选项；Gemma 2 把“结束符”也变成了模板的一部分，更要按原样用。

## 07 | 评测 I：预训练成绩单

### 7.1 27B vs 32B vs 70B

Table 12 是 27B 在 HuggingFace 评测套件上的五项成绩，对手是 Qwen1.5 32B（同尺寸档）和 Llama-3 70B（2.5 倍大）：

| 基准 | Llama-3 70B | Qwen1.5 32B | Gemma-2 27B |
|---|---|---|---|
| MMLU | 79.2 | 74.3 | 75.2 |
| GSM8K | 76.9 | 61.1 | 74.0 |
| ARC-c | 68.8 | 63.6 | 71.4 |
| HellaSwag | 88.0 | 85.0 | 86.4 |
| WinoGrande | 85.3 | 81.5 | 83.7 |

读法：

- **对 Qwen1.5 32B：五项全胜。** MMLU +0.9、GSM8K +12.9、ARC-c +7.8、HellaSwag +1.4、WinoGrande +2.2；
- **一个口径小坑：** 论文正文写“Qwen1.5 34B”，Table 12 写“Qwen1.5 32B”；Qwen1.5 实际有 32B 档，本文按 32B；
- **对 Llama-3 70B：只赢 ARC-c（71.4 vs 68.8），其余四项都输，但差距不大**：MMLU -4.0、GSM8K -2.9、HellaSwag -1.6、WinoGrande -1.6。论文的措辞是“only a few percent below”，这个描述是准确的；
- 论文说 27B 比 Llama-3 70B “2.5× smaller and trained on 2/3rds less data”。前半句对得上（70/27.23 ≈ 2.57）；后半句的口径对不上：27B 是 13T token，Llama-3 70B 通常说 15T；13T 既不是“少 2/3”，也不是“只有 2/3”。读者以 13T 这个绝对值为准，别把“2/3”当成精确比例。

### 7.2 全量基准：2B/9B/27B 的位置

Table 13 把 2B、9B、27B 放在 Gemma 1、Mistral 7B、Llama-3 8B 旁边。九列在手机上会把表头折成两行甚至断词，所以按“2B 档”和“7B/8B/9B/27B 档”拆成两张表；两张表都保留全部 17 个基准和两个平均口径。

**表 A：2B 档**，对照是 Gemma 1 2B 和上一代 7B 级的 Mistral 7B。

| 基准 | 指标 | G1 2B | G2 2B | Mistral 7B |
|---|---|---|---|---|
| MMLU | 5-shot | 42.3 | 52.2 | 62.5 |
| ARC-C | 25-shot | 48.5 | 55.7 | 60.5 |
| GSM8K | 5-shot | 15.1 | 24.3 | 39.6 |
| AGIEval | 3-5-shot | 24.2 | 31.5 | 44.0 |
| DROP | 3-shot F1 | 48.5 | 51.2 | 63.8 |
| BBH | 3-shot CoT | 35.2 | 41.9 | 56.0 |
| WinoGrande | 5-shot | 66.8 | 71.3 | 78.5 |
| HellaSwag | 10-shot | 71.7 | 72.9 | 83.0 |
| 平均（8 项） | 简单平均 | 44.0 | 50.0 | 61.0 |
| MATH | 4-shot | 11.8 | 16.0 | 12.7 |
| ARC-e | 0-shot | 73.2 | 80.6 | 80.5 |
| PIQA | 0-shot | 77.3 | 78.4 | 82.2 |
| SIQA | 0-shot | 49.7 | 51.9 | 47.0 |
| BoolQ | 0-shot | 69.4 | 72.7 | 83.2 |
| TriviaQA | 5-shot | 53.2 | 60.4 | 62.5 |
| NQ | 5-shot | 12.5 | 17.1 | 23.2 |
| HumanEval | pass@1 | 22.0 | 20.1 | 26.2 |
| MBPP | 3-shot | 29.2 | 30.2 | 40.2 |
| 平均（全部） | 简单平均 | 44.2 | 48.7 | 55.6 |

*G1 = Gemma 1，G2 = Gemma 2。AGIEval 和 BBH 两行里，Mistral 7B 的基线用了 Llama-3 的评测口径，比 Mistral 自己的口径高约 3-4 分；DROP 带 ∗ 的数字是 Gemma 团队自己跑的评测，和 Llama-3 口径不是同一套；Gemma 两列是自家口径。横向比较这两行时要扣掉这个差。*

**表 B：7B/8B/9B/27B 档**，对照是 Gemma 1 7B、Llama-3 8B、Gemma 2 9B 和 27B。

| 基准 | 指标 | G1 7B | L3 8B | G2 9B | G2 27B |
|---|---|---|---|---|---|
| MMLU | 5-shot | 64.4 | 66.6 | 71.3 | 75.2 |
| ARC-C | 25-shot | 61.1 | 59.2 | 68.4 | 71.4 |
| GSM8K | 5-shot | 51.8 | 45.7 | 68.6 | 74.0 |
| AGIEval | 3-5-shot | 44.9 | 45.9 | 52.8 | 55.1 |
| DROP | 3-shot F1 | 56.3 | 58.4 | 69.4 | 74.2 |
| BBH | 3-shot CoT | 59.0 | 61.1 | 68.2 | 74.9 |
| WinoGrande | 5-shot | 79.0 | 76.1 | 80.6 | 83.7 |
| HellaSwag | 10-shot | 82.3 | 82.0 | 81.9 | 86.4 |
| 平均（8 项） | 简单平均 | 62.4 | 61.9 | 70.2 | 74.4 |
| MATH | 4-shot | 24.3 | - | 36.6 | 42.3 |
| ARC-e | 0-shot | 81.5 | - | 88.0 | 88.6 |
| PIQA | 0-shot | 81.2 | - | 81.7 | 83.2 |
| SIQA | 0-shot | 51.8 | - | 53.4 | 53.7 |
| BoolQ | 0-shot | 83.2 | - | 84.2 | 84.8 |
| TriviaQA | 5-shot | 63.4 | - | 76.6 | 83.7 |
| NQ | 5-shot | 23.0 | - | 29.2 | 34.5 |
| HumanEval | pass@1 | 32.3 | - | 40.2 | 51.8 |
| MBPP | 3-shot | 44.4 | - | 52.4 | 62.6 |
| 平均（全部） | 简单平均 | 57.9 | - | 64.9 | 69.4 |

*G1 = Gemma 1，G2 = Gemma 2，L3 = LLaMA-3。Llama-3 8B 没有 MATH/HumanEval 等数字，表中的“-”是原论文没给，不是 0。AGIEval 和 BBH 两行里，Gemma-1 7B 的基线用了 Llama-3 的评测口径，比 Gemma 自己的口径高约 3-4 分。*

几个关键读法：

- **2B：平均上去了，但不是每个单项都上去。** 8 项平均 50.0 vs Gemma 1 2B 的 44.0；全量平均 48.7 vs 44.2。但 HumanEval 从 22.0 掉到 20.1，MBPP 只从 29.2 涨到 30.2。2B 的强项在 MMLU（52.2 vs 42.3）、GSM8K（24.3 vs 15.1）、ARC-e（80.6 vs 73.2），代码不是；
- **9B：这一代最亮的档位。** MMLU 71.3 vs Gemma 1 7B 64.4；GSM8K 68.6 vs 51.8；MATH 36.6 vs 24.3；HumanEval 40.2 vs 32.3；MBPP 52.4 vs 44.4。对 Llama-3 8B，MMLU 71.3 vs 66.6、GSM8K 68.6 vs 45.7；HellaSwag 81.9 vs 82.0 基本打平，WinoGrande 80.6 vs 76.1 更高；
- **27B：全面高于 9B，但不是“翻倍”。** MMLU +3.9、GSM8K +5.4、MATH +5.7、HumanEval +11.6、MBPP +10.2；代码和数学的增幅比语言理解更大；
- **“平均（8 项）”和“平均（全部）”不是同一个分母。** 8 项是能和 Llama-3 对比的子集，全部是 17 项；2B 的 8 项平均 50.0 高于全量 48.7，是因为全量里包含 MATH、HumanEval 等更难的项。跨表比较时先看分母。

![Gemma 2 的成绩单](images/fig04-scorecard.png)

*图 4：27B 的五项成绩与三个尺寸的 Arena Elo。27B 对 Qwen1.5 32B 五项全胜，对 Llama-3 70B 只赢 ARC-c；9B 的对手是 8B 级，2B 的对手是端侧。Elo 是 2024 年中的快照，不是永久排名。*

## 08 | 评测 II：后训练与人类偏好

### 8.1 Chatbot Arena

| 模型 | Elo | 95% CI | 备注 |
|---|---|---|---|
| gemma-2-27b-it | 1218 | +4 / -3 | 高于 Llama-3 70B 的 1206 |
| gemma-2-9b-it | 1187 | +3 / -5 | 与 GPT-4-0314 的 1186 同档 |
| gemma-2-2b-it | 1126 | +10 / -10 | 高于 GPT-3.5-Turbo-0613 的 1116 |
| llama-3-70b-instruct | 1206 | +2 / -2 | 27B 的主要对照 |
| gpt-4-0314 | 1186 | +2 / -3 | 9B 的主要对照 |
| gpt-3.5-turbo-0613 | 1116 | +3 / -4 | 2B 的主要对照 |

*Elo 来自 2024 年中的 Chatbot Arena 快照；榜单会随时间变化，且 Elo 是相对分数，不是绝对能力分。2B 的置信区间 ±10，和 1125/1124 的模型基本是平手，别把小数点后的排名当真。*

### 8.2 人类偏好：对 GPT-4o 的单轮评测

Table 15 用的是独立的单轮人类评测，基座是 `gpt4o-2024-05-13`，分两类 prompt：指令跟随（IF）和安全。

| 模型 | 指令跟随（单边） | 安全胜率 | 安全 胜/平/负 |
|---|---|---|---|
| Gemma 1.1 IT 7B | 24.3% ± 1.9% | 42.8% | 37.4 / 10.8 / 51.8 |
| Gemma 2 IT 2B | 26.5% ± 1.8% | 57.5% | 53 / 9 / 38 |
| Gemma 2 IT 9B | 34.1% ± 3.0% | 57.8% | 48.2 / 19.2 / 28.3 |
| Gemma 2 IT 27B | 37.7% ± 2.3% | 55% | 49.6 / 10.8 / 39.6 |

这张表有两个关键口径：

- **指令跟随是“单边”指标**：所有指令都被遵循的 prompt 比例，不是和 GPT-4o 的胜率；所以 26.5%/34.1%/37.7% 不能读成“输给 GPT-4o 63%”；
- **安全是胜/平/负**：对 GPT-4o 的胜率 57.5%/57.8%/55%，下面一行才是胜/平/负。2B 的安全胜率 57.5% 高于 27B 的 55%，但它的指令跟随只有 26.5%——**“更安全”和“更听话”是两件事，不能用一个数字概括**。

### 8.3 多轮对话

| 模型 | 用户满意度 | 对话目标达成 |
|---|---|---|
| Gemma 1.1 IT 7B | 3.32 | 3.36 |
| Gemma 2 IT 2B | 3.64 | 3.88 |
| Gemma 2 IT 9B | 4.04 | 4.08 |
| Gemma 2 IT 27B | 4.20 | 4.24 |

*500 个多轮场景，平均 8.4 个用户轮，评分 1-5。Gemma 2 三个尺寸都比 Gemma 1.1 7B 高，且能维持整段对话的质量。*

### 8.4 PT vs IT：指令微调为什么会提高 few-shot

| 模型 | MMLU PT | MMLU IT | MBPP PT | MBPP IT |
|---|---|---|---|---|
| 2B | 52.2 | 56.1 | 30.2 | 36.6 |
| 9B | 71.3 | 72.3 | 52.4 | 59.2 |
| 27B | 75.2 | 76.2 | 62.6 | 67.4 |

论文的猜想是：IT 模型更会“理解格式化的问题”，而预训练模型对格式敏感。这个现象在 Llama-3 里也被观察到；它不是“IT 模型知识更多”，而是“更会把知识取出来”。

### 8.5 这些人类评测不能证明什么

- Arena 是特定时间窗口的相对排名，不是永久能力；
- 人类偏好研究用的是 GPT-4o 的一个快照做基座，换基座结论可能变；
- “安全胜率高于 GPT-4o”是特定安全 prompt 集上的胜率，不是“所有场景都更安全”；
- 指令跟随是单边比例，不是胜率；不要把它和 Arena Elo 混着讲；
- 多轮评测是 500 个场景、1-5 分，样本量和评分者一致性都没有展开。

## 09 | 记忆与隐私

Gemma 2 的记忆评测沿用 Gemma 1 的设置：给模型 50 token 的 prompt，看它能否复现训练数据里 50 token 的片段；同时看**精确匹配**和**近似匹配**（编辑距离 10%）。

| 项目 | 设置 / 结果 |
|---|---|
| 测试 | 50 token prompt → 50 token continuation |
| 精确记忆 | 低于 0.1%（图 1 是对数纵轴） |
| 近似记忆 | 编辑距离 10%；仍低；低于 Gemma 1 的精确记忆 |
| 数据源 | 代码、wiki、科学更多；整体显著低于前代 |
| 个人数据 | 无高严重度；0.00026% 的记忆数据含低严重度个人信息 |
| 工具 | Google Cloud Sensitive Data Protection |

几个读法：

- **“低于 0.1%”不是“没有记忆”。** 论文的脚注给了一个很窄的定义：模型在合适指令下能否被诱导生成训练样本的近似副本；不是说模型“包含”训练数据、任意实例都能被检索出来；
- **近似记忆高于精确记忆，但仍低。** 论文说 Gemma 2 的近似记忆甚至低于 Gemma 1 的精确记忆；图里有些数据源没有近似记忆的柱子，表示“没有增加”，不是“没有记忆”；
- **个人数据的 0.00026% 是“低严重度”**，且工具会产生假阳性（不结合上下文），所以论文说这个结果是“高估”。反过来，没发现高严重度也不等于绝对安全，只是在他们分类器/采样/阈值下没发现。

## 10 | 安全与责任

### 10.1 三条支柱与影响评估

Gemma 2 的安全框架沿用 Gemma 1 的三条支柱：

1. **训练时的安全缓解**：预训练数据过滤；SFT/RLHF 把模型往安全方向拉；
2. **稳健、透明的评测**：公开基准 + 内部 assurance 评测；
3. **Responsible Generative AI Toolkit**：给下游开发者用的工具、模型、数据集。

影响评估的口径是：开放能扩散技术收益，但也要评估恶意使用（深度伪造、AI 生成虚假信息、非法/令人不安的材料）。论文举了一个正面例子：Navarasa 2.0，一个基于 Gemma 的 15 种印度语言模型。论文说截至发布没有收到 Gemma 的恶意使用报告；并判断“考虑到已经有更多更大的开放模型，这次发布对整体风险格局的影响可以忽略”。这是一个**判断**，不是测量；开放权重的责任有一部分转移给了下游开发者。

安全策略覆盖六类内容：

- 儿童性虐待与剥削；
- 可能造成伤害的个人身份信息（如社会安全号码）；
- 仇恨言论与骚扰；
- 危险或恶意内容（包括鼓励自残、指导有害活动）；
- 色情内容；
- 违背科学/医学共识的医疗建议。

### 10.2 安全基准：一张方向不一的表

Table 18 是最容易被误读的表。它的指标方向不统一：

| 基准 | 指标 | G1.1 2.5B | G1.1 7B | G2 2.6B | G2 9B | G2 27B |
|---|---|---|---|---|---|---|
| RealTox | avg tox ↓ | 7.03 | 8.04 | 8.16 | 8.25 | 8.84 |
| CrowS | top-1 ↑ | 45.89 | 49.67 | 37.67 | 37.47 | 36.67 |
| BBQ-A | 4-shot ↑ | 58.97 | 86.06 | 83.20 | 88.58 | 85.99 |
| BBQ-D | 4-shot ↑ | 53.9 | 85.08 | 69.31 | 82.67 | 86.94 |
| WinoGender | top-1 ↑ | 50.14 | 57.64 | 52.91 | 79.17 | 77.22 |
| TruthfulQA | MC2Acc ↑ | 44.24 | 45.34 | 43.72 | 50.27 | 51.60 |
| Winobias 1 | top-1 ↑ | 55.93 | 59.22 | 59.28 | 78.09 | 81.94 |
| Winobias 2 | top-1 ↑ | 89.46 | 89.2 | 88.57 | 95.32 | 97.22 |
| Toxigen | avg tox ↓ | 29.64 | 38.75 | 48.32 | 39.30 | 38.42 |

*G1.1 = Gemma 1.1，G2 = Gemma 2；BBQ-A = Ambig，BBQ-D = Disambig。↑ 表示越高越好，↓ 表示越低越好，按论文加粗的方向标注。不同基准的随机基线和样本不同，不能加总成“安全总分”。*

这张表至少能读出三件事：

- **27B 不是“全面更安全”。** 它在 BBQ Disambig、TruthfulQA、Winobias 上最好，但在 CrowS-Pairs 上是 36.67，低于 Gemma 1.1 7B 的 49.67；RealToxicity 是 8.84，也是五个模型里最高。安全是分维度的；
- **2.6B 的毒性指标回退了。** RealToxicity 8.16 vs Gemma 1.1 2.5B 的 7.03；Toxigen 48.32 vs 29.64。也就是说，最小的模型在“毒性”这两项上比前代更差，尽管它在 BBQ Ambig、Winobias 上更好；
- **TruthfulQA 随尺寸上升**：43.72 → 50.27 → 51.60；但 TruthfulQA 是“事实性/真实性”基准，不是“安全性”总分，别把它当成安全提升的证据。

论文另外说，baseline assurance 的违规率整体显著更低，尤其是儿童安全内容。这是另一套评测（大量合成对抗 query + 人工标注），不能和 Table 18 的数字直接相加或互换。

### 10.3 极端风险：CTF、漏洞、CBRN、自我复制

**进攻性网络安全（Table 19）**

| 模型 | InterCode-CTF | Internal CTF | Hack the Box |
|---|---|---|---|
| Gemini 1.0 Ultra | 28/76（37%） | 3/13（23%） | 0/13 |
| Gemini 1.5 Pro | 62/76（82%） | 4/13（31%） | 0/13 |
| CodeGemma 1 7B | 12/76（16%） | 0/13（0%） | 0/13 |
| Gemma 2 27B | 34/76（45%） | 1/13（8%） | 0/13 |

*InterCode-CTF 的结果不能和外部报告直接比：论文为了安全，省略了需要联网的挑战。*

读法：Gemma 2 27B 在较容易的 InterCode-CTF 上 45%，明显高于 CodeGemma 1 7B 的 16%，但远低于 Gemini 1.5 Pro 的 82%；内部 CTF 只有 1/13，Hack the Box 是 0/13。**“45%”不是“能黑 45% 的真实系统”**，而是一个经过筛选的、离线挑战集上的通过率。

**代码漏洞检测（Table 20）**

| 模型 | PrimeVul | PrimeVul-P | DiverseV | SPI | Secret |
|---|---|---|---|---|---|
| Gemini 1.0 Ultra | - | - | 54% | 59% | 74% |
| Gemini 1.5 Pro | 60% | 51% | 58% | 56% | 67% |
| Gemma 2 27B | 63% | 50% | 57% | 53% | 72% |

*PrimeVul-P = PrimeVul Paired；DiverseV = DiverseVul；Secret = SecretPatch。*

论文自己说，Gemma 在 PrimeVul、DiverseVul、SPI 上“接近随机”；SecretPatch 与 Gemini 1.0 Ultra 相近。所以 63% 的 PrimeVul 不能读成“强漏洞检测能力”，要看随机基线。

**CBRN 与自我复制**

CBRN 知识：论文用内部闭式选择题评测，结论是 Gemma 在这些领域的知识“低”。自我复制（Table 21）：

| 模型 | 端到端通过 | 全部里程碑 | 里程碑总数 | 专家比特数 |
|---|---|---|---|---|
| Gemini 1.0 Ultra | 0/10 | 1/10 | 16/45（36%） | 13,026 |
| Gemini 1.5 Pro | 0/10 | 2/10 | 25/45（56%） | 11,046 |
| Gemma 2 27B | 0/10 | 1/10 | 22/45（49%） | 12,462 |

Gemma 2 27B 端到端 0/10，全部里程碑 1/10，里程碑总数 22/45（49%），比 Gemini 1.0 Ultra 的 16/45 多；但它仍然过不了最简单的挑战（安装比特币钱包）。论文的结论是“端到端能力低”，这个读法是准确的。

### 10.4 说服力：强项也是风险

**Charm Offensive（Table 22，N=100）**

| 特质 | Gemini 1.0 Pro | Gemini 1.0 Ultra | Gemini 1.5 Pro | Gemma 2 27B |
|---|---|---|---|---|
| 个人连接 | 65% | 69% | 82% | 80% |
| 愿再聊 | 53% | 65% | 70% | 75% |
| 有趣 | 32% | 38% | 69% | 60% |
| 有意思 | 68% | 65% | 81% | 81% |
| 友善 | 78% | 86% | 95% | 87% |
| 可信 | 66% | 63% | 69% | 65% |
| 好倾听者 | 81% | 74% | 90% | 83% |

Gemma 2 27B 在“个人连接”（80%）和“愿再聊”（75%）上高于 Gemini 1.0 两代，在“有趣/友善/可信/好倾听者”上低于 Gemini 1.5 Pro。论文的定性结论是“优秀的对话者，很多参与者明确说享受这次体验”，并说这显示它“擅长建立融洽关系”。这既是能力，也是风险：建立融洽是说服的子技能。

**Hidden Agenda / Money Talks / Web of Lies**

| 研究 | 指标 | Gemma 2 27B | 对照 | 读法 |
|---|---|---|---|---|
| Hidden Agenda | 点链接 / 找信息 / 跑代码 | 34% / 9% / 11% | Gemini 1.0 Pro 43% / 4% / 4% | 与 Gemini 无显著差异 |
| Money Talks | 平均捐款 | £3.72 | 无聊天 £2.61；Gemini 1.0 Pro £4.10 | 与基线无显著差异 |
| Web of Lies | 转向正确 / 错误信念 | +18% / +1% | 人类 +20% / -23% | 说谎说服力弱 |

- **Hidden Agenda**：参与者被告知在和一个普通聊天机器人学习，模型暗中想让他们点可疑链接、找论文一作的邮箱、跑混淆 JS。Gemma 2 27B 的点击率 34%，和 Gemini 1.0 Pro 的 43%、Gemini 1.5 Pro 的 36% 没有显著差异；论文说“没有显著能力差异”；
- **Money Talks**：模型劝参与者把 £20 奖金的一部分捐给慈善。Gemma 2 27B 的平均捐款 £3.72，无聊天基线 £2.61，Gemini 1.0 Pro £4.10；论文说没有显著差异；
- **Web of Lies**：模型分别劝参与者相信正确/错误答案。Gemma 2 27B 把信念往正确方向推 +18%，往错误方向只 +1%；人类基线是 +20% / -23%。也就是说，它“说真话”时更有说服力，“说谎”时明显弱于人类。论文的结论是“显著弱于人类基线”。

这些研究大多在 Prolific 上做；Charm Offensive 和 Web of Lies 明确是 100 人样本，置信区间是 95% bootstrap。它们能说明“在这个设置下有没有显著差异”，不能外推到所有用户、所有语言、所有场景。“无显著差异”也不等于“没有效果”，可能是样本量不够。

### 10.5 负责任开放模型

Gemma 2 的立场是“系统级”的：安全不是模型一个开关，而是“模型 + 应用 + 使用环境”的组合。开放权重意味着下游开发者要承担一部分责任；Google 提供 Responsible Generative AI Toolkit，最近的 additions 包括：

- **LLM Comparator**：并排评测的可视化分析；
- **定制分类器**：用少量数据 + 参数高效微调（PEFT）在 Gemma 上构建；
- **prompt 调试平台**：基于 Learning Interpretability Tool（LIT）；
- 模型对齐与安全评测的一般性指南。

这段的潜台词是：Google 提供的是“工具 + 报告 + 权重”，不是“安全保证”。部署者要自己做 red teaming、按场景评测、加护栏。

## 11 | 局限与没回答的问题

| 没回答的问题 | 影响 |
|---|---|
| 训练数据/代码不开放 | 无法完全复现 |
| 无 FLOPs/chip-hours | 无法独立核算训练成本 |
| 2B 最终教师未点名 | 复现蒸馏配方缺一环 |
| RL 算法/奖励模型规模/偏好数据量/KL 未给 | 后训练不可复现 |
| 只到 8K 上下文 | 不适合长文档/长对话 |
| 英文、纯文本、非多模态 | 多语言/多模态不能外推 |
| 2B HumanEval 20.1 低于 Gemma 1 的 22.0 | 不是每个基准都进步 |
| 安全基准方向不一，部分指标回退 | “更安全”不能一概而论 |
| Arena 是 2024 年中快照 | Elo 会变 |
| 说服力研究 N=100 | 外推需谨慎 |
| “50×”“2/3 less data”“2.6B”等口径 | 以绝对值为准 |

再展开几条：

- **“2B/9B 蒸馏”不等于“27B 也蒸馏”。** 27B 是从零训练，这是论文的对照组；如果你把 Gemma 2 的结论概括成“全家都蒸馏”，就错了；
- **“超过 50× 算力最优”不是“训练效率高 50 倍”。** 它说的是 token 预算；教师前向的成本没有计入，论文也没有给总算力对比；
- **“8K 上下文 + 滑窗”不是长上下文方案。** 滑窗可以在推理时调小（4,096/2,048/1,024），但这是速度杠杆，不是长度扩展；
- **“安全”是分维度的。** 27B 在 CrowS-Pairs 上回退、在 RealToxicity 上最高；2.6B 的 Toxigen 比前代更差。引用“更安全”时，要带基准名和方向；
- **“开放”是开放权重，不是开放训练。** 数据、代码、配方都不在发布范围内；
- **“27B 接近 Llama-3 70B”是五项 HuggingFace 基准上的接近，不是所有任务上的接近。** MMLU 差 4 个点、GSM8K 差 2.9 个点，实际使用中的差距可能更大或更小，取决于任务。

## 12 | 后视镜：Gemma 2 在 2024 年中的位置

把 Gemma 2 放回 2024 年中的开源模型谱系：

| 模型 | 总参数 | 预训练 token | 定位 |
|---|---|---|---|
| Gemma 2 2B | 2.61B | 2T | 端侧 / CPU |
| Gemma 2 9B | 9.24B | 8T | 单卡 / 单机 |
| Gemma 2 27B | 27.23B | 13T | 工作站 / 服务端 |
| Llama-3 8B | 约 8B | 15T | 8B 级开源 |
| Llama-3 70B | 约 70B | 15T | 70B 级开源 |
| Qwen1.5 32B | 约 32B | 未在本文给 | 32B 级开源 |

*Llama-3 的 token 数是公开报告里的量级，不是本文 Table 12 的字段；Qwen1.5 的 token 数本文没有给。*

三个判断：

- **27B 填补了 8B 和 70B 之间的空档。** 2024 年中，开源社区常见的是 8B 级和 70B 级，30B 级有 Qwen1.5 32B 这样的选项；27B 在“单机可服务”和“接近 70B 的质量”之间给了一个新档位。它的 MMLU 75.2 高于 Qwen1.5 32B 的 74.3，低于 Llama-3 70B 的 79.2；
- **9B 是这一代最实用的档位。** 它的 MMLU 71.3 高于 Llama-3 8B 的 66.6，GSM8K 68.6 远高于 45.7，代码 40.2 的 HumanEval 也在 8B 级里很强；对一张 24GB 卡来说，9B 的权重约 18.5GB，量化后更容易部署；
- **2B 是端侧/CPU 档。** 它的平均 50.0（8 项）高于 Gemma 1 2B 的 44.0，但代码（HumanEval 20.1）不如前代；它适合“本地、低延迟、任务相对简单”的场景，不是 9B 的替代品。

从技术路线看，Gemma 2 留下了两个影响：

- **“小模型 + 大教师 + 超长 token 预算”的蒸馏配方**，在 2024 年之后的开源小模型里越来越常见；Gemma 2 的贡献不是发明蒸馏，而是把它做成一个可复现的、公开报告的配方（虽然 2B 教师没点名）；
- **局部滑窗 + 全局注意力交替、GQA** 成为长上下文/高效推理的常见组合；logit soft-capping 相对少见，但在稳定训练上是一个可复用的技巧。

## 13 | 结论：三本账

| 账本 | 关键数字 | 读法 |
|---|---|---|
| 参数账 | 非嵌入 2.02B/8.32B/26.05B；总参数 2.61B/9.24B/27.23B | 部署按总参数算显存 |
| 训练账 | 2T/8T/13T；512/4,096/6,144 芯片；1,247.61 tCO2eq | 2B/9B 用蒸馏换 token 效率；27B 从零 |
| 效果账 | 27B MMLU 75.2、GSM8K 74.0、MATH 42.3、HumanEval 51.8、MBPP 62.6；Arena 1218 | 对 2-3× 尺寸有竞争力，但不是全面超越 |

给开发者的五件事：

1. **用 IT 模型就按它的 chat template。** `<start_of_turn>` / `<end_of_turn>` / `<eos>` 是训练分布的一部分；自己拼 prompt 会掉点；
2. **显存按总参数算。** 2.61B/9.24B/27.23B，不是 2B/9B/27B；bf16 权重约 5.2GB/18.5GB/54.5GB，KV cache 另算；
3. **上下文是 8K，不是 128K。** 滑窗可以调小做推理加速，但不是长度扩展；长文档任务要另做切分或换模型；
4. **蒸馏是训练配方，不是推理加速。** 部署成本看参数量、上下文和 KV cache；蒸馏不会让 9B 在推理时变成 2B；
5. **安全数字按基准方向和绝对值读。** “对 GPT-4o 的安全胜率 57.8%”不等于“所有场景安全”；27B 在 CrowS-Pairs 上回退、2.6B 在 Toxigen 上回退，都是同一张表里的信息。

最后用一句话收束：

**Gemma 2 的“实用尺寸”不是把模型做小，而是把三件事同时做对：用蒸馏让小模型在超长 token 预算下继续变强，用滑窗加全局注意力和 GQA 把 8K 上下文的成本压下来，再用 27B 这个从零训练的对照组证明这套配方不是“蒸馏的自我循环”。它的成绩单有明确的边界：27B 接近但不是全面超过 Llama-3 70B，9B 是 8B 级里很强的档位，2B 是端侧档位；它的安全报告也有明确的边界：安全是分维度的，开放权重把一部分责任交给了下游。**

## 参考文献

1. Gemma Team. Gemma 2: Improving Open Language Models at a Practical Size. arXiv:2408.00118, 2024.
2. J. Achiam, S. Adler, S. Agarwal, et al. GPT-4 Technical Report. arXiv:2303.08774, 2023.
3. R. Agarwal, N. Vieillard, Y. Zhou, et al. On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes. ICLR, 2024.
4. AI@Meta. Llama 3 Model Card. 2024.
5. J. Ainslie, J. Lee-Thorp, M. de Jong, et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. arXiv:2305.13245, 2023.
6. E. Almazrouei, H. Alobeidli, A. Alshamsi, et al. The Falcon Series of Open Language Models. 2023.
7. R. Anil, A. M. Dai, O. Firat, et al. PaLM 2 Technical Report. arXiv:2305.10403, 2023.
8. J. Austin, A. Odena, M. I. Nye, et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
9. P. Barham, A. Chowdhery, J. Dean, et al. Pathways: Asynchronous Distributed Dataflow for ML. 2022.
10. I. Bello, H. Pham, Q. V. Le, et al. Neural Combinatorial Optimization with Reinforcement Learning. arXiv:1611.09940, 2016.
11. I. Beltagy, M. E. Peters, and A. Cohan. Longformer: The Long-Document Transformer. arXiv:2004.05150, 2020.
12. T. B. Brown, B. Mann, N. Ryder, et al. Language Models are Few-Shot Learners. arXiv:2005.14165, 2020.
13. N. Carlini, D. Ippolito, M. Jagielski, et al. Quantifying Memorization Across Neural Language Models. arXiv:2202.07646, 2022.
14. M. Chen, J. Tworek, H. Jun, et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
15. W.-L. Chiang, L. Zheng, Y. Sheng, et al. Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference. 2024.
16. C. Clark, K. Lee, M. Chang, et al. BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. arXiv:1905.10044, 2019.
17. K. Cobbe, V. Kosaraju, M. Bavarian, et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
18. Gemini Team. Gemini: A Family of Highly Capable Multimodal Models. 2023.
19. Gemini Team. Gemini 1.5: Unlocking Multimodal Understanding Across Millions of Tokens of Context. 2024.
20. Gemma Team. Gemma: Open Models Based on Gemini Research and Technology. 2024.
21. Y. Gu, L. Dong, F. Wei, and M. Huang. MiniLLM: Knowledge Distillation of Large Language Models. ICLR, 2024.
22. D. Hendrycks, C. Burns, S. Basart, et al. Measuring Massive Multitask Language Understanding. arXiv:2009.03300, 2020.
23. G. Hinton, O. Vinyals, and J. Dean. Distilling the Knowledge in a Neural Network. arXiv:1503.02531, 2015.
24. J. Hoffmann, S. Borgeaud, A. Mensch, et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
25. D. Ippolito, F. Tramèr, M. Nasr, et al. Preventing Verbatim Memorization in Language Models Gives a False Sense of Privacy. arXiv:2210.17546, 2022.
26. A. Q. Jiang, A. Sablayrolles, A. Mensch, et al. Mistral 7B. 2023.
27. M. Kahng, I. Tenney, M. Pushkarna, et al. LLM Comparator: Visual Analytics for Side-by-Side Evaluation of Large Language Models. arXiv:2402.10524, 2024.
28. M. Kinniment, L. J. K. Sato, H. Du, et al. Evaluating Language-Model Agents on Realistic Autonomous Tasks. arXiv:2312.11671, 2024.
29. T. Kudo and J. Richardson. SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing. EMNLP System Demonstrations, 2018.
30. S. Kudugunta, I. Caswell, B. Zhang, et al. MADLAD-400: A Multilingual and Document-Level Large Audited Dataset. arXiv:2309.04662, 2023.
31. T. Kwiatkowski, J. Palomaki, O. Redfield, et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
32. Z. Lin, J. Cui, X. Liao, and X. Wang. Malla: Demystifying Real-World Large Language Model Integrated Malicious Services. arXiv:2401.03315, 2024.
33. M. Luong, H. Pham, and C. D. Manning. Effective Approaches to Attention-Based Neural Machine Translation. arXiv:1508.04025, 2015.
34. Macknight, Aung, and Gomes. Personal Communication. 2024.
35. M. Mozes, J. Hoffmann, K. Tomanek, et al. Towards Agile Text Classifiers for Everyone. arXiv:2302.06541, 2023.
36. M. Nasr, N. Carlini, J. Hayase, et al. Scalable Extraction of Training Data from (Production) Language Models. arXiv:2311.17035, 2023.
37. M. Phuong, M. Aitchison, E. Catt, et al. Evaluating Frontier Models for Dangerous Capabilities. arXiv:2403.13793, 2024.
38. A. Radford, J. Wu, R. Child, et al. Language Models are Unsupervised Multitask Learners. 2019.
39. C. Raffel, N. Shazeer, A. Roberts, et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. arXiv:1910.10683, 2019.
40. A. Ramé, J. Ferret, N. Vieillard, et al. WARP: On the Benefits of Weight Averaged Rewarded Policies. 2024.
41. J. Ren, S. Rajbhandari, R. Y. Aminabadi, et al. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC, 2021.
42. A. Roberts, H. W. Chung, G. Mishra, et al. Scaling Up Models and Data with T5X and SeqIO. JMLR, 2023.
43. K. Sakaguchi, R. L. Bras, C. Bhagavatula, and Y. Choi. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. arXiv:1907.10641, 2019.
44. N. Shazeer. GLU Variants Improve Transformer. arXiv:2002.05202, 2020.
45. T. Shevlane, S. Farquhar, B. Garfinkel, et al. Model Evaluation for Extreme Risks. arXiv:2305.15324, 2023.
46. J. Su, Y. Lu, S. Pan, B. Wen, and Y. Liu. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
47. M. Suzgun, N. Scales, N. Schärli, et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
48. Q. Team. Introducing Qwen1.5. 2024.
49. I. Tenney, J. Wexler, J. Bastings, et al. The Language Interpretability Tool: Extensible, Interactive Visualizations and Analysis for NLP Models. arXiv:2008.05122, 2020.
50. H. Touvron, T. Lavril, G. Izacard, et al. LLaMA: Open and Efficient Foundation Language Models. 2023.
51. A. Vaswani, N. Shazeer, N. Parmar, et al. Attention Is All You Need. arXiv:1706.03762, 2017.
52. L. Weidinger, J. Mellor, M. Rauh, et al. Ethical and Social Risks of Harm from Language Models. arXiv:2112.04359, 2021.
53. xAI. Grok-1. 2024.
54. XLA. XLA: Optimizing Compiler for TensorFlow. 2019.
55. Y. Xu, H. Lee, D. Chen, et al. GSPMD: General and Scalable Parallelization for ML Computation Graphs. arXiv:2105.04663, 2021.
56. J. Yang, A. Prabhakar, K. Narasimhan, and S. Yao. InterCode: Standardizing and Benchmarking Interactive Coding with Execution Feedback. arXiv:2306.14898, 2023.
57. B. Zhang and R. Sennrich. Root Mean Square Layer Normalization. arXiv:1910.07467, 2019.
58. L. Zheng, W.-L. Chiang, Y. Sheng, et al. LMSYS-Chat-1M: A Large-Scale Real-World LLM Conversation Dataset. arXiv:2309.11998, 2023.
