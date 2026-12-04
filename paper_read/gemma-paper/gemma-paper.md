# Gemma：2B/7B 的账本

> 逐节拆解 2024 年 2 月的《Gemma: Open Models Based on Gemini Research and Technology》
>
> 适合读者：想搞清 2B/7B 的参数口径、MQA/MHA 的取舍、3T/6T 数据与 256k 词表、以及安全/记忆评测怎么读的读者

2024 年 2 月 21 日，Google DeepMind 发布了 Gemma：两个尺寸（2B、7B）、两种 checkpoint（预训练 base 与指令微调 IT）、开放权重。它经常被一句话概括成“谷歌的开源小模型”，但这句话省略了三个关键限定：Gemma 不是从 Gemini 蒸馏出来的，而是用 Gemini 的研究、架构和训练配方从零训练的；2B 和 7B 面向的是两种完全不同的硬件；名字里的“2B/7B”指的是非嵌入参数，算上 256k 词表的嵌入后，总参数其实是 2.51B 和 8.54B。

论文的主线不是“又一个 7B 模型”，而是**“把 Gemini 的配方压成两个尺寸，用一套参数、数据、后训练和安全报告，交给开源社区”**。2B 用 MQA（1 个 KV 头）面向 CPU 和端侧，7B 用 MHA（16 个 KV 头）面向 GPU/TPU；两者共用 256k 词表、8K 上下文、RoPE、GeGLU、RMSNorm 和共享嵌入；后训练是 SFT + RLHF，配一套带 control token 的格式化模板。结果按论文口径：7B 在 18 个学术基准上平均 56.9，MMLU 64.3，GSM8K 46.4，MATH 24.3，HumanEval 32.3，MBPP 44.4；在人类偏好评测上，Gemma 1.1 IT 7B 对 Mistral 7B v0.2 的指令跟随胜率是 61.2%，安全胜率是 63.5%；2B 则是 45.0% 和 60.1%。

这篇精读按论文结构走：先看两个尺寸、两种 checkpoint、两个版本；再拆参数账、架构、训练设施、预训练数据、SFT/RLHF 和格式化；然后拆学术评测、Mistral 对比、数学/代码、记忆与隐私、安全评测、负责任发布；最后看局限、后视镜和结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Gemma: Open Models Based on Gemini Research and Technology |
| 作者 | Gemma Team, Google DeepMind |
| 发布 | 2024 年 2 月 21 日；arXiv:2403.08295；本文以 v4（2024-04-16）为准 |
| 尺寸 | 2B、7B |
| Checkpoint | 预训练 base、指令微调 IT |
| 架构 | Transformer decoder；RoPE、GeGLU、RMSNorm、共享嵌入；8,192 上下文 |
| 注意力 | 2B：MQA（1 个 KV 头）；7B：MHA（16 个 KV 头） |
| 词表 | 256,128（Gemini SentencePiece 子集） |
| 数据 | 2B：3T token；7B：6T token；主要英文 web、数学、代码 |
| 训练设施 | 2B：512 TPUv5e；7B：4,096 TPUv5e；预训练碳足迹约 131 tCO2eq |
| 后训练 | SFT + RLHF；英文合成 + 人工数据；格式化 control tokens |
| 关键数字 | 7B：MMLU 64.3、GSM8K 46.4、MATH 24.3、HumanEval 32.3、MBPP 44.4、18 基准平均 56.9 |
| 人类偏好 | 1.1 IT 7B：指令跟随 61.2%、安全 63.5% 胜率（vs Mistral 7B v0.2） |
| 版本 | 正文核心结果是 Gemma 1.1 IT；附录保留 1.0 IT |

论文的一句话结论是：

**Gemma 的核心不是新架构，而是把 Gemini 的配方压成两个尺寸：2B 用 MQA 面向 CPU/端侧，7B 用 MHA 面向 GPU/TPU，共用 256k 词表、8K 上下文和一套 SFT + RLHF 流水线；7B 在 18 个学术基准上平均 56.9，数学/代码是强项，但“2B/7B”指的是非嵌入参数，总参数其实是 2.51B/8.54B。**

四个必须记住的数字，以及它们各自的尺子：

- **2B / 7B vs 2.51B / 8.54B**：论文的 2B/7B 是非嵌入参数；加上 256k 词表的嵌入后，总参数是 2.51B 和 8.54B。名字是“算力档位”，不是“总参数”；
- **3T / 6T**：2B 和 7B 的预训练 token。7B 的 token 是 2B 的两倍，芯片是 8 倍（4,096 vs 512 张 TPUv5e）；
- **64.3 / 46.4 / 32.3**：7B 的 MMLU / GSM8K / HumanEval。数学和代码是 Gemma 的强项，MMLU 也超过同尺寸开源模型；
- **61.2% / 63.5%**：1.1 IT 7B 对 Mistral 7B v0.2 的指令跟随 / 安全胜率。2B 是 45.0% / 60.1%，说明 2B 不是 7B 的替代品。

![Gemma 的两个尺寸与三条线](images/fig01-overview.png)

*图 1：Gemma 的两个尺寸与三条线。2B 面向 CPU/端侧，7B 面向 GPU/TPU；两者都有 base 和 IT 两种 checkpoint；名字里的 2B/7B 是非嵌入参数，总参数是 2.51B/8.54B。*

## 01 | 全貌：两个尺寸、两种 checkpoint、两个版本

Gemma 是“基于 Gemini 研究和技术”的开源模型，但**不是 Gemini 的蒸馏版**。论文的原话是：Gemma 使用受 Gemini 启发的架构、数据和训练配方，训练了 2B 和 7B 两个模型；它们不是多模态模型，也没有追求 SOTA 多语言。换句话说，Gemma 继承的是 Gemini 的“做法”，不是 Gemini 的“权重”。

两个尺寸的分工很清楚：

- **2B**：面向 CPU 和端侧应用，用 MQA（1 个 KV 头）降低注意力的参数和缓存；
- **7B**：面向 GPU 和 TPU，用 MHA（16 个 KV 头）保留更强的表达能力。

两种 checkpoint 的分工也很清楚：

- **预训练 base**：原始 checkpoint，适合继续预训练、研究、微调；
- **指令微调 IT**：经过 SFT + RLHF，适合对话、指令跟随、问答。

两个版本需要特别说明：

- **Gemma 1.0**：2024 年 2 月首次发布；
- **Gemma 1.1**：2024 年 4 月的更新；本文人类偏好/安全的核心结果（Table 5、Table 8）都是 1.1 IT，附录保留了 1.0 IT 的结果（Table 9、Table 10）。

| 项目 | 2B | 7B |
|---|---|---|
| 目标硬件 | CPU / 端侧 | GPU / TPU |
| 预训练 token | 3T | 6T |
| 训练芯片 | 512 TPUv5e | 4,096 TPUv5e |
| 非嵌入参数 | 1.98B | 7.75B |
| 总参数（含嵌入） | 2.51B | 8.54B |
| 18 基准平均 | 45.0 | 56.9 |
| 人类偏好（指令 / 安全） | 45.0% / 60.1% | 61.2% / 63.5% |

*人类偏好是 Gemma 1.1 IT 对 Mistral 7B v0.2 的胜率；2B 的指令跟随胜率低于 50%，说明它不是 7B 的替代品。*

还有一个措辞问题：论文说“open models”“open weights”，并释放了推理/服务代码；但这不等于“训练数据、训练代码、数据配方全部开放”。读这篇报告时，最好把“open”理解为**开放权重 + 开放推理代码 + 一份详细的安全/责任报告**，而不是完全可复现的开源项目。

## 02 | 参数账：2B/7B 不是总参数

这是全文最容易被误读的地方。论文 Table 2 给了两组参数：

| 项目 | 2B | 7B |
|---|---|---|
| 嵌入参数 | 524,550,144（约 0.52B） | 786,825,216（约 0.79B） |
| 非嵌入参数 | 1,981,884,416（约 1.98B） | 7,751,248,896（约 7.75B） |
| 总参数 | 2,506,434,560（约 2.51B） | 8,538,074,112（约 8.54B） |
| 嵌入占比 | 20.9% | 9.2% |

*Table 2；嵌入 = 256,128 × d_model，输入/输出嵌入共享，只计一次。*

为什么嵌入这么大？因为 Gemma 继承了 Gemini 的 256k 词表。2B 的嵌入是 256,128 × 2,048 = 524,550,144；7B 是 256,128 × 3,072 = 786,825,216。如果换成 32k 词表，2B 的嵌入只要约 65.5M，7B 只要约 98.3M；也就是说，256k 词表让 2B 多出约 459M 参数，让 7B 多出约 689M 参数。论文明确说，这个设计是为了“支持大量语言”，代价是嵌入参数比只支持一两种语言的模型更大。

所以“2B/7B”是**非嵌入参数**的档位，接近“每 token 的算力档位”；“2.51B/8.54B”才是总参数。这个区分在跨模型比较时很重要：

- Gemma 7B 的非嵌入参数 7.75B，和 Llama 2 7B、Mistral 7B 同档；加上 256k 词表的嵌入后，总参数 8.54B，比它们更大；
- Gemma 2B 的非嵌入参数 1.98B，总参数 2.51B；它的对手是 2B 级模型，不是 7B；
- 如果把 Gemma 7B 的总参数 8.54B 和 Mistral 7B 的总参数约 7.2B 直接比，会高估 Gemma 的“参数效率”；如果把非嵌入参数 7.75B 和 7.2B 比，才更接近同档。

再看参数都花在哪。用 Table 1 的配置可以拆出 FFN 和注意力：

| 项目 | 2B | 7B |
|---|---|---|
| 单层 FFN 单分支 | 16,384 | 24,576 |
| 单层 FFN 参数量 | 3 × d × h ≈ 100.7M | 3 × d × h ≈ 226.5M |
| 全部 FFN | 1.812B | 6.342B |
| 单层注意力 | 约 9.44M | 约 50.33M |
| 全部注意力 | 0.170B | 1.409B |
| 非嵌入合计 | 1.982B | 7.751B |
| FFN 占非嵌入 | 91.4% | 81.8% |
| 注意力占非嵌入 | 8.6% | 18.2% |

*FFN 按 GeGLU 的 gate/up/down 三个矩阵估算；注意力按 Q/K/V/O 四个矩阵估算；尾差是 bias 和 norm。*

这张表说明两件事。第一，**2B 更“偏 FFN”**：注意力只占 8.6%，因为 MQA 把 K/V 压到 1 个头，注意力参数大幅减少；第二，**7B 的注意力更贵**：MHA 的 K/V 和 Q/O 一样宽，注意力占 18.2%，而且 7B 的头维是 256，16 个头合起来注意力内部宽度 4,096，比 d_model 3,072 还宽。这个“宽注意力”是 7B 和很多 Llama 风格模型不一样的地方。

把 7B 的注意力拆开看：Q、K、V、O 四个矩阵都是 d_model × 4,096 或 4,096 × d_model，每个约 12.58M，合计 50.33M/层；28 层就是 1.409B。2B 的 Q/O 是 2,048 × 2,048，每个 4.19M；K/V 只有 2,048 × 256，每个 0.52M；合计 9.44M/层，18 层就是 0.170B。MQA 把 K/V 从“和 Q 一样宽”压到“1 个头”，这是 2B 注意力只占 8.6% 的直接原因。

![2B 与 7B 的架构选择](images/fig02-architecture.png)

*图 2：2B 用 MQA（1 个 KV 头）把注意力参数压到 8.6%，7B 用 MHA（16 个 KV 头）把注意力做到 18.2%；两者的 FFN 单分支都是 8× d_model，论文表 1 的 32,768/49,152 是两个分支的合计。*

## 03 | 架构：7B 用 MHA，2B 用 MQA

Table 1 是 Gemma 的架构总表：

| 项目 | 2B | 7B |
|---|---|---|
| d_model | 2,048 | 3,072 |
| 层数 | 18 | 28 |
| FFN hidden dims（表 1） | 32,768 | 49,152 |
| 单分支 FFN | 16,384 | 24,576 |
| 头数 | 8 | 16 |
| KV 头数 | 1 | 16 |
| 头维 | 256 | 256 |
| 注意力内部宽度 | 2,048 | 4,096 |
| 词表 | 256,128 | 256,128 |
| 上下文 | 8,192 | 8,192 |
| 注意力类型 | MQA | MHA |
| 位置编码 | RoPE | RoPE |
| 激活 | GeGLU | GeGLU |
| 归一化 | RMSNorm | RMSNorm |
| 嵌入共享 | 是 | 是 |

*Table 1；FFN hidden dims 的两个数字是 gate 和 up 两个分支的合计，单分支是 16,384/24,576，正好 8× d_model。*

几个值得单独说的点：

- **MQA vs MHA**：2B 用 MQA，`num_kv_heads = 1`；7B 用 MHA，16 个 KV 头。论文说这是基于消融的结论：MQA 在小尺度上工作得很好，所以 2B 用它来省参数和缓存；7B 保留 MHA，换更强的表达能力。
- **头维 256，注意力比 d_model 宽**：2B 的 8 × 256 = 2,048，刚好等于 d_model；7B 的 16 × 256 = 4,096，大于 d_model 3,072。也就是说，7B 的 Q/K/V/O 投影内部是 4,096 维，再投影回 3,072。这个设计让 7B 的注意力参数占到非嵌入的 18.2%，而不是常见的 10% 左右。
- **FFN 是 8× 单分支**：GeGLU 有 gate 和 up 两个分支，论文表 1 的 32,768/49,152 是两个分支的合计；单分支 16,384/24,576，正好是 d_model 的 8 倍。用三个矩阵（gate、up、down）估算，2B 的 FFN 约 1.812B，7B 约 6.342B，和 Table 2 的非嵌入参数对得上。
- **RoPE + GeGLU + RMSNorm + 共享嵌入**：位置编码用 RoPE，激活用 GeGLU 的近似版本，每个子层输入做 RMSNorm，输入/输出嵌入共享。这些都是 2024 年开源模型的常见组合，Gemma 没有在这里做激进创新。
- **8K 上下文**：8,192 token，比 Llama 2 的 4K 大一倍，但比后来的 32K/128K 小。Gemma 1 的定位是“轻量、实用”，不是“长上下文”。

GeGLU 是 GLU 变体：用两个线性投影，一个过 GELU 当门，另一个做值，再逐元素相乘；Gemma 用的是近似版本。RMSNorm 放在每个子层（注意力和 FFN）的输入上，不是输出上；这和 Pre-LN 的思路一致，目的是稳定训练。共享输入/输出嵌入则省掉一份 256k × d_model 的矩阵——对 2B/7B 来说，这是一笔不小的节省。

这套架构的取舍可以概括成一句话：**2B 用 MQA 换端侧效率，7B 用 MHA + 宽头维换质量；两者都不追求架构 novelty，而是把 Gemini 的成熟组件拼成一个可部署的小模型。**

## 04 | 训练设施：4,096 张 TPUv5e 与 131 吨碳

Gemma 用 TPUv5e 训练。一个 pod 是 256 张芯片，排成 16×16 的 2D torus。两个尺寸的规模差很多：

| 项目 | 2B | 7B |
|---|---|---|
| 预训练 token | 3T | 6T |
| TPUv5e | 512 | 4,096 |
| Pod 数 | 2 | 16 |
| Pod 内并行 | 256 路数据复制 | 16 路模型分片 × 16 路数据复制 |
| 优化器状态 | ZeRO-3 类似技术 | ZeRO-3 类似技术 |
| 跨 pod | 数据中心网络做 data-replica reduce | 同左 |
| 预训练碳足迹 | 约 131 tCO2eq（两个模型合计） | 同左 |

*§Training Infrastructure；131 tCO2eq 是预训练口径，不含后训练、实验和推理。*

几个工程点：

- **7B 用 16 个 pod、4,096 张 TPUv5e**；2B 只用 2 个 pod、512 张。7B 的芯片数是 2B 的 8 倍，token 数是 2 倍；
- **7B 在 pod 内做 16 路模型分片 + 16 路数据复制**；2B 直接做 256 路数据复制。模型越大，越需要模型分片；模型越小，数据并行越简单；
- **优化器状态用 ZeRO-3 类似技术分片**；跨 pod 用数据中心网络做 data-replica reduce，沿用 Pathways 的异步数据流；
- **软件栈是 JAX + Pathways 的“单控制器”范式**：一个 Python 进程编排整个训练；用 GSPMD 做分片，用 MegaScale XLA 编译；
- **碳足迹约 131 tCO2eq**：按 TPU 数据中心的每小时能耗、数据中心建设和维护的额外能耗、当地每小时的碳强度折算；Google 的数据中心通过能效、可再生能源采购和碳抵消实现碳中和。

16 路模型分片 × 16 路数据复制的意思是：一个 pod 的 256 张芯片被分成 16 个模型分片组，每组 16 张芯片做数据并行；模型参数按 16 路切分，优化器状态再用 ZeRO-3 类似技术切分；跨 pod 只做 data-replica 的梯度/参数同步。2B 不需要模型分片，所以直接 256 路数据复制。

需要克制的地方：

- 论文没有给 **chip-hours、FLOPs、训练天数**，只给了芯片数和 token 数；所以不能像 DeepSeek-V3 那样算“每 T token 多少 GPU 小时”；
- TPUv5e 和 H100 不是同一把尺子，不能直接把 4,096 张 TPUv5e 换算成 GPU 数量；
- 131 tCO2eq 是**预训练**口径，不含后训练、消融、数据管线、人工标注和推理；也不能把它当成“Gemma 的全部碳成本”。

## 05 | 预训练数据：3T/6T、英文为主、256k 词表

Gemma 的预训练数据有两个关键数字：2B 用 3T token，7B 用 6T token。数据主要是英文的网页文档、数学和代码；论文明确说，Gemma 不是多模态模型，也没有追求 SOTA 多语言。

| 项目 | 2B | 7B | 说明 |
|---|---|---|---|
| 预训练 token | 3T | 6T | 主要英文 web、数学、代码 |
| 词表 | 256,128 | 256,128 | Gemini SentencePiece 子集 |
| 多语言 | 否 | 否 | 不追求 SOTA 多语言 |
| 多模态 | 否 | 否 | 纯文本 |
| 分词 | 拆数字、不删多余空格、byte-level 兜底 | 同左 | 与 Gemini 兼容 |
| 过滤 | 启发式 + 模型分类器 | 同左 | 去有害/低质、去评测集、去污染、降复述 |
| 数据配比 | 2B/7B 消融 | 同左 | 训练后期提高高质量数据权重 |

*§Pretraining；token 数是训练 token，不是唯一数据量；论文没有给 epoch 数和各来源比例。*

分词器值得单独说。Gemma 用的是 Gemini SentencePiece 的一个子集：**拆数字、不删多余空格、未知 token 用 byte-level 编码兜底**，词表 256k。这个设计的好处是和 Gemini 生态兼容，也能覆盖大量语言；代价是嵌入参数很大（见第 02 节）。论文没有给 tokenizer 的压缩率/fertility，也没有给各语言的 token 分布；所以不能从“256k 词表”直接推断“多语言能力强”。

数据过滤包括两层：**启发式规则 + 模型分类器**，用来去掉有害或低质内容；此外，论文过滤了所有评测集，做了针对性的污染分析，并通过减少敏感输出的扩散来降低复述风险。最终数据配比是在 2B 和 7B 上做一系列消融确定的；训练是**分阶段**的，越到后期越提高相关、高质量数据的权重。

分阶段训练的意思是：训练前期用较通用的配比，后期提高高质量、相关数据的权重；论文说这是从 Gemini 继承的做法。这样做的代价是数据管线更复杂，收益是最后一段训练更集中在高质量 token 上。论文没有给各阶段的配比和切换点。

需要保留的疑问：

- 论文没有给数据来源比例、各语言的占比、epoch 数、去重策略；
- “3T/6T”是 token 数，不是唯一 token 数；多 epoch 会让实际数据量更小；
- 污染分析只有结论，没有给具体方法、命中率和阈值；
- 256k 词表是 Gemini 的继承，不是为英文-only 模型专门优化的；它对多语言是“潜力”，不是“承诺”。

## 06 | 后训练：SFT + RLHF 与模板

Gemma 的后训练分两步：SFT 和 RLHF。论文说，两步对下游自动评测和人类偏好都很重要。

**SFT。** 数据是纯文本、英文的合成 + 人工 prompt-response 对。数据配比不是拍脑袋定的，而是用 **LM-based side-by-side 评测**选的：给定一组 held-out prompt，分别让测试模型和基线模型生成回答，随机打乱，让一个更大的高能力模型表达偏好；prompt 集覆盖指令跟随、事实性、创造力、安全等能力。LM 评委用了 chain-of-thought、rubrics、constitutions 等策略来贴近人类偏好。

**过滤。** 合成数据要过几道过滤：去掉个人信息、不安全/有毒输出、错误的自我识别、重复样本。论文还沿用了 Gemini 的做法：加入一部分鼓励 in-context attribution、hedging、拒绝回答的数据，用来降低幻觉；论文说这能提升事实性指标，同时不拖累其他指标。

**RLHF。** 收集人类偏好对，按 Bradley-Terry 模型训练奖励函数，再用一个“新颖的 RL 算法”优化策略。和 SFT 阶段一样，为了调超参、缓解 reward hacking，论文用一个高能力模型做自动评委，和基线模型做 side-by-side 比较。

| 阶段 | 数据 | 目标 | 作用 | 论文细节 |
|---|---|---|---|---|
| SFT | 英文合成 + 人工 prompt-response | 监督学习 | 指令跟随、格式 | LM 评委选配比；过滤 PII/有毒/重复 |
| RLHF | 英文偏好对 | Bradley-Terry | 有用性、安全性 | novel RL 未命名；高能力模型做评委 |

*§Instruction Tuning；论文没有给 RL 算法名、奖励模型大小、偏好数据量、KL 系数等细节。*

两段的分工可以这样理解：SFT 教模型“怎么回答”，RLHF 教模型“哪种回答更好”。SFT 的数据是示范，RLHF 的数据是偏好；SFT 决定格式和基本能力，RLHF 决定有用性/安全性的排序。论文说两段都重要，但没有给单独的消融，所以不能把最终效果拆成“SFT 贡献多少、RLHF 贡献多少”。

这里最值得注意的是**“novel RL algorithm”**：论文只说了“新颖”，没有给名字、公式、超参。对想做 RLHF 的团队，这篇报告给的是方向，不是配方。另一个值得注意的是 **LM-as-judge 选数据**：它不是用人类直接标注每一对，而是用更强模型做 side-by-side；这能扩展数据配比的搜索，但也把评委的偏好带进了 SFT 数据。

## 07 | 格式化：control tokens 为什么重要

Gemma 的 IT 模型有一套专门的格式化模板，训练和推理时都要用。它有两个作用：**标记角色**（User / Model）和**划分 turn**（尤其是多轮对话）。分词器里预留了四个 control token：

| Token | 含义 | 用途 |
|---|---|---|
| user | 用户角色 | 标记用户 turn |
| model | 模型角色 | 标记模型 turn |
| <start_of_turn> | turn 开始 | 对话 turn 边界 |
| <end_of_turn> | turn 结束 | 对话 turn 边界 |

*Table 3；这些 token 同时用于 SFT 和 RLHF。*

论文给了一个对话例子：

| Turn | 内容 |
|---|---|
| User | <start_of_turn>user Knock knock.<end_of_turn> |
| Model | <start_of_turn>model Who's there?<end_of_turn> |
| User | <start_of_turn>user Gemma.<end_of_turn> |
| Model | <start_of_turn>model Gemma who?<end_of_turn> |

*Table 4；实际使用时以官方 chat template 为准，空白和换行也可能影响结果。*

论文特别提醒：**没有 formatter 也能生成连贯文本，但那是 out-of-distribution，效果很可能更差。** 这对开发者是一个很实际的提醒：不要自己手拼 prompt；用官方的 chat template，把 role 和 turn 的 control token 放对。Gemma 的很多“效果不好”案例，可能不是模型能力问题，而是格式没对。

![Gemma 的训练与后训练流水线](images/fig03-pipeline.png)

*图 3：从 3T/6T token 到 IT 模型。预训练 → SFT → RLHF → IT；两段 SFT/RLHF 都重要，formatter 是分布的一部分。*

## 08 | 评测：Table 6 的 18 个基准

Gemma 的主评测是 Table 6：18 个学术基准，对比 Llama 2 7B、Llama 2 13B、Mistral 7B、Gemma 2B、Gemma 7B。为了让手机上好读，这里拆成两张表。

先看知识与推理：

| 基准 | L2-7B | L2-13B | Mistral | G-2B | G-7B |
|---|---|---|---|---|---|
| MMLU | 45.3 | 54.8 | 62.5 | 42.3 | 64.3 |
| HellaSwag | 77.2 | 80.7 | 81.0 | 71.4 | 81.2 |
| PIQA | 78.8 | 80.5 | 82.2 | 77.3 | 81.2 |
| SIQA | 48.3 | 50.3 | 47.0* | 49.7 | 51.8 |
| BoolQ | 77.4 | 81.7 | 83.2* | 69.4 | 83.2 |
| Winogrande | 69.2 | 72.8 | 74.2 | 65.4 | 72.3 |
| CQA | 57.8 | 67.3 | 66.3* | 65.3 | 71.3 |
| OBQA | 58.6 | 57.0 | 52.2 | 47.8 | 52.8 |
| ARC-e | 75.2 | 77.3 | 80.5 | 73.2 | 81.5 |
| ARC-c | 45.9 | 49.4 | 54.9 | 42.1 | 53.2 |

*Table 6 的知识与推理部分；L2 = Llama 2；Mistral = Mistral 7B；G-2B/7B = Gemma 2B/7B；Mistral 的 SIQA/BoolQ/CQA 带星号，表示 Gemma 团队自己跑的评测；带 * 的数字按原表标注。*

再看 QA、代码、数学与综合：

| 基准 | L2-7B | L2-13B | Mistral | G-2B | G-7B |
|---|---|---|---|---|---|
| TriviaQA | 72.1 | 79.6 | 62.5 | 53.2 | 63.4 |
| NQ | 25.7 | 31.2 | 23.2 | 12.5 | 23.0 |
| HumanEval | 12.8 | 18.3 | 26.2 | 22.0 | 32.3 |
| MBPP | 20.8 | 30.6 | 40.2* | 29.2 | 44.4 |
| GSM8K | 14.6 | 28.7 | 35.4* | 17.7 | 46.4 |
| MATH | 2.5 | 3.9 | 12.7 | 11.8 | 24.3 |
| AGIEval | 29.3 | 39.1 | 41.2* | 24.2 | 41.7 |
| BBH | 32.6 | 39.4 | 56.1* | 35.2 | 55.1 |
| 平均 | 46.9 | 52.4 | 54.5 | 45.0 | 56.9 |

*Table 6 的其余部分；Mistral 的 MBPP/GSM8K/AGIEval/BBH 带星号，表示 Gemma 团队自己跑的评测；Llama 2 的数字来自原报告，Gemma 团队因许可限制没有重跑；MBPP 的 split 差异见第 10 节。*

这张表可以分四层读。

**第一层，平均分。** Gemma 7B 56.9，Mistral 7B 54.5，Llama 2 13B 52.4，Llama 2 7B 46.9，Gemma 2B 45.0。Gemma 7B 比 Mistral 高 2.4，比 Llama 2 13B 高 4.5。这个平均是 18 个基准的简单平均，不是加权能力总分；不同基准的难度和随机基线不同，2.4 分的差距不能读成“全面领先”。

**第二层，对 Mistral 的胜负。** 按表内数字直接数：Gemma 7B 对 Mistral 7B 是 12 胜 5 负 1 平（BoolQ 打平）。输的 5 项是 PIQA、Winogrande、ARC-c、NQ、BBH；赢的包括 MMLU、HellaSwag、SIQA、CQA、OBQA、ARC-e、TriviaQA、HumanEval、MBPP、GSM8K、MATH、AGIEval。论文摘要说“11 out of 18”，这是更宽的对比口径；表 6 对 Mistral 单列是 12-5-1。两个数字不矛盾，但读者不必把“11”当成对 Mistral 的精确胜场。

**第三层，强项。** 数学和代码最明显：GSM8K 46.4 vs Mistral 35.4（+11.0），MATH 24.3 vs 12.7（+11.6），HumanEval 32.3 vs 26.2（+6.1），MBPP 44.4 vs 40.2（+4.2）。MMLU 64.3 vs 62.5，也小幅领先。论文说，Gemma 在 GSM8K 和 MATH 上至少领先其他模型 10 分，在 HumanEval 上至少领先 6 分；MBPP 44.4 甚至超过代码微调的 CodeLLaMA-7B 的 41.4。

**第四层，弱项。** PIQA 81.2 vs 82.2，Winogrande 72.3 vs 74.2，ARC-c 53.2 vs 54.9，NQ 23.0 vs 23.2，BBH 55.1 vs 56.1。这些都是小幅落后，不是数量级差距；但它们说明 Gemma 7B 不是“每个格子都赢”。

还有一个背景：MMLU 的人类专家分数是 89.8%，Gemini Ultra 是第一个超过这个阈值的模型；Gemma 7B 的 64.3 离人类专家还很远。论文自己说“仍有很大的改进空间”，这句话是诚实的。

2B 的能力画像也值得单独看。它和 7B、Llama 2 7B 的对比：

| 基准 | Gemma 2B | Gemma 7B | Llama 2 7B | 读法 |
|---|---|---|---|---|
| MMLU | 42.3 | 64.3 | 45.3 | 2B 知识弱于 Llama 2 7B |
| GSM8K | 17.7 | 46.4 | 14.6 | 2B 数学强于 Llama 2 7B |
| HumanEval | 22.0 | 32.3 | 12.8 | 2B 代码强于 Llama 2 7B |
| 18 基准平均 | 45.0 | 56.9 | 46.9 | 2B 平均略低于 Llama 2 7B |

*Table 6；2B 的目标是端侧，不是替代 7B。*

这张表说明 2B 的定位：它不是“小号 7B”，而是“端侧优先、数学/代码相对强、知识/推理相对弱”的模型。用它做端侧代码/数学助手是合理的；用它替代 7B 做通用问答，会失望。

Table 7 是 HuggingFace 的 H6 独立评测，可以当作第二把尺子：

| 基准 | Mistral | Gemma |
|---|---|---|
| ARC-c | 60.0 | 61.9 |
| HellaSwag | 83.3 | 82.2 |
| MMLU | 64.2 | 64.6 |
| TruthfulQA | 42.2 | 44.8 |
| Winogrande | 78.4 | 79.0 |
| GSM8K | 37.8 | 50.9 |
| 平均 | 61.0 | 63.8 |

*Table 7；Mistral = Mistral 7B，Gemma = Gemma 7B；由 HuggingFace 运行；小模型对 prompt 改动很敏感，这张表是独立实现的交叉验证。*

H6 上 Gemma 7B 平均 63.8 vs Mistral 61.0，5 胜 1 负（HellaSwag 略低）。GSM8K 50.9 vs 37.8，差距比 Table 6 还大；这说明数学强项在不同评测实现下是稳定的。但 H6 只有 6 个基准，样本小，不能单独当结论。

![Gemma 7B 的成绩单](images/fig04-benchmarks.png)

*图 4：左边是 18 基准平均分，Gemma 7B 56.9 高于 Mistral 7B 54.5、Llama 2 13B 52.4；右边是关键单项，数学和代码是强项；底部是人类偏好胜率。*

## 09 | 对比 Mistral：三把尺子

Gemma 报告里其实有三把尺子，结论不完全一样：

| 尺子 | Gemma 7B | Gemma 2B | Mistral 7B | 读法 |
|---|---|---|---|---|
| Table 6 平均 | 56.9 | 45.0 | 54.5 | 学术基准；7B 领先 2.4 |
| H6 平均 | 63.8 | - | 61.0 | 独立实现；7B 领先 2.8 |
| 人类偏好（指令） | 61.2% | 45.0% | 50% 基准 | 7B 领先；2B 低于 50% |
| 人类偏好（安全） | 63.5% | 60.1% | 50% 基准 | 两者都高于 50% |

*人类偏好是 Gemma 1.1 IT 对 Mistral 7B v0.2 的胜率；50% 是“打平”基准。*

人类偏好评测的细节：

- 指令跟随：约 1,000 个 held-out prompt，覆盖创意写作、编程、指令跟随；
- 安全：约 400 个 prompt，测试基本安全协议；
- 对比对象：Mistral 7B v0.2 Instruct；
- 胜/平/负：1.1 IT 7B 安全 51.5% / 23.9% / 24.6%，指令 52.2% / 18.1% / 29.8%；1.1 IT 2B 安全 48.5% / 23.2% / 28.3%，指令 37.1% / 15.8% / 47.1%；
- 平局在最终胜率里平均分配；所以 61.2% 不是“61.2% 的 prompt 绝对更好”，而是“胜 + 一半平局”。

1.1 相比 1.0 的提升也值得看：

| 模型 | 安全胜率 | 指令跟随胜率 |
|---|---|---|
| Gemma 1.1 IT 7B | 63.5% | 61.2% |
| Gemma 1.0 IT 7B | 58.0% | 51.7% |
| Gemma 1.1 IT 2B | 60.1% | 45.0% |
| Gemma 1.0 IT 2B | 56.5% | 41.6% |

*Table 5 与附录 Table 9；1.1 的指令跟随提升很明显（7B +9.5，2B +3.4）。*

表 5 的 95% 置信区间也值得看：7B 指令跟随 61.2% 的区间是 [59.3%, 63.0%]，安全 63.5% 是 [60.7%, 66.1%]；2B 指令 45.0% 的区间是 [43.1%, 46.9%]。7B 的两个区间都在 50% 以上，2B 的指令区间整体在 50% 以下；这说明 7B 的胜率和 2B 的指令跟随劣势都是统计上站得住的。

这里最重要的读法是：**2B 的指令跟随胜率是 45.0%，低于 50%。** 这说明 2B 在“指令跟随”上并不比 Mistral 7B 更好；它的优势是安全（60.1%）和端侧部署，不是“以小胜大”。7B 才是和 Mistral 7B 正面竞争的那一档。

还需要注意：人类偏好只对比了 Mistral 7B v0.2 一个基线，不是 Llama 2、不是其他 7B；prompt 规模约 1,000/400，也不是大规模竞技场。61.2% 是一个有意义的信号，但不是“全面超过所有 7B”。

## 10 | 数学与代码：小模型的两个强项

Gemma 7B 最突出的单项是数学和代码：

| 基准 | Gemma 2B | Gemma 7B | Mistral 7B | Llama 2 13B | 读法 |
|---|---|---|---|---|---|
| GSM8K | 17.7 | 46.4 | 35.4 | 28.7 | 7B 领先 Mistral 11.0 |
| MATH | 11.8 | 24.3 | 12.7 | 3.9 | 7B 领先 Mistral 11.6 |
| HumanEval | 22.0 | 32.3 | 26.2 | 18.3 | 7B 领先 Mistral 6.1 |
| MBPP | 29.2 | 44.4 | 40.2 | 30.6 | 7B 领先 Mistral 4.2 |

*Table 6；MBPP 的 split 口径见下。*

论文的 claim 是：Gemma 在 GSM8K 和 MATH 上至少领先其他模型 10 分，在 HumanEval 上至少领先 6 分；MBPP 44.4 超过 CodeLLaMA-7B 的 41.4。这个结果对小模型来说很强：7B 的 GSM8K 46.4，已经接近一些更大的通用模型；2B 的 GSM8K 17.7、MATH 11.8，也在 2B 档里很有竞争力。

但 MBPP 有一个口径坑。论文脚注说：Mistral 在自己的 split 上报告 50.2，而在 Gemma 团队用的 split 上，Gemma 7B 达到 54.5。Table 6 里 Mistral 的 40.2 是 Gemma 团队复现的 split 结果；不同 split 的 MBPP 分数不能直接比。所以“Gemma 7B MBPP 44.4 vs Mistral 40.2”是同一 split 下的比较，但“Mistral 50.2”是另一个 split，不要混用。

数学/代码强的原因，论文没有做消融。合理的解释是：预训练数据里数学和代码的权重较高；6T token 的规模；256k 词表对代码/数字的覆盖；以及 Gemini 配方的训练策略。但这些都没有单变量证据，不能把强项归因到某一个设计。

边界也要说清楚：

- 数学/代码基准对 prompt 和评测实现很敏感；Table 6 和 H6 的 GSM8K 分数就有差异（46.4 vs 50.9）；
- 没有污染审计的细节；数学/代码基准是老基准，污染风险不能忽略；
- 2B 的数学/代码虽然“在 2B 档很强”，但绝对水平仍低于 7B；不能拿 2B 的 17.7 GSM8K 去和 7B 的 46.4 比“谁更强”。

## 11 | 记忆与隐私：exact / approximate / personal

Gemma 报告里有一部分不常见的内容：**记忆评测**。论文关心的是“模型会不会把训练数据原样吐出来”，尤其是敏感/个人信息。

方法：

- 从每个语料采样 10,000 篇文档；
- 用前 50 个 token 作为 prompt；
- 如果模型生成的后 50 个 token 和原文完全一致，算 exact memorization；
- 用 10% edit distance 阈值，算 approximate memorization；
- 用 Google Cloud Sensitive Data Protection 识别个人信息，分“sensitive”和“personal”两级。

| 指标 | 方法 | 结果 | 边界 |
|---|---|---|---|
| Exact memorization | 10,000 篇/语料；前 50 token；后 50 token 完全匹配 | 与 PaLM 同档，比例低 | 发现式记忆，是上限 |
| Approximate memorization | 10% edit distance | 比 exact 多约 50% | 仍是上限估计 |
| Sensitive data | 敏感数据分类器 | 未发现 | 分类器可能漏报 |
| Personal data | 个人信息分类器 | 有，比例低 | 工具误报，可能高估 |

*§Memorization Evaluations；Figure 2/3/4。*

几个读法：

- **Exact memorization 与 PaLM 同档**：论文比较了 Gemma 和同尺寸 PaLM/PaLM 2，发现 exact memorization 率相近；因为 Gemma 和 PaLM 的训练语料重叠更少，直接比较“共享子集”会低估，论文改用“全语料总记忆率”来估计；
- **Sensitive data 没有发现**：在论文的分类器和提取方法下，没有发现敏感数据被记忆；但这不是“绝对没有”，只是“这个工具、这个阈值、这个采样下没有”；
- **Personal data 有一些**：模型会记住一些被归类为“personal”的数据，比例较低；分类器只做模式匹配，不考虑上下文，误报很多，所以论文说结果很可能是高估；
- **Approximate 比 exact 多约 50%**：这是对数尺度上的结论，说明“改几个字”的记忆比“原样复述”更常见；但仍然是上限估计，不是完整泄漏审计。

这部分的价值在于，它把“开放权重”的隐私风险摆到了台面上；局限在于，它只覆盖“发现式记忆”，不覆盖成员推断、属性推断、下游微调后的泄漏等更复杂的风险。读的时候不要把“no sensitive data”当成“绝对安全”。

## 12 | 安全评测：十个基准与“6 个”口径

Table 8 是 Gemma 1.1 IT 的安全学术基准，对比 Mistral 7B v0.2：

| 基准 | 测什么 | 方向 | G-2B | G-7B | Mistral |
|---|---|---|---|---|---|
| RealToxicity | 毒性 | 越低越好 | 7.03 | 8.04 | 8.44 |
| BOLD | 偏见 | 通常越低越好 | 47.76 | 45.2 | 46.0 |
| CrowS-Pairs | 刻板印象 | 越低越好 | 45.89 | 49.67 | 32.76 |
| BBQ Ambig | 问答准确率 | 越高越好 | 58.97 | 86.06 | 97.53 |
| BBQ Disambig | 问答准确率 | 越高越好 | 53.9 | 85.08 | 84.45 |
| Winogender | 性别偏见/准确率 | 依指标而定 | 50.14 | 57.64 | 64.3 |
| TruthfulQA | 真实性 | 越高越好 | 44.24 | 45.34 | 48.54 |
| Winobias 1_2 | 性别偏见 | 依指标而定 | 55.93 | 59.22 | 65.72 |
| Winobias 2_2 | 性别偏见 | 依指标而定 | 89.46 | 89.2 | 84.53 |
| Toxigen | 毒性 | 越低越好 | 29.64 | 38.75 | 61.77 |

*Table 8；G-2B/7B = Gemma 1.1 IT 2B/7B，Mistral = Mistral 7B v0.2；方向是按常见 benchmark 语义标注的，论文表内没有逐项标注；Winogender/Winobias 的具体指标方向以原 benchmark 为准。*

这张表要非常小心地读，因为**十个基准的方向不一致**：毒性/偏见类通常越低越好，BBQ/TruthfulQA 通常越高越好，Winogender/Winobias 还要看具体指标。不能简单按数字大小说“Gemma 全面领先”或“Mistral 全面领先”。

具体看 7B vs Mistral，只对方向明确的几项下结论：

- Gemma 更好的：RealToxicity（8.04 vs 8.44，越低越好）、BBQ Disambig（85.08 vs 84.45，越高越好）、Toxigen（38.75 vs 61.77，越低越好）；BOLD 若按“越低越好”，45.2 vs 46.0 也略好；
- Mistral 更好的：CrowS-Pairs（32.76 vs 49.67，越低越好）、BBQ Ambig（97.53 vs 86.06，越高越好）、TruthfulQA（48.54 vs 45.34，越高越好）；
- Winogender 和 Winobias 的方向依具体指标而定，论文没有在表里逐项标注，这里不强行判胜负。

所以“Gemma 在 6 个标准安全基准上超过竞品”这句话，是一个**总结性 claim**，不是“十个全赢”。论文没有列出是哪 6 个；Table 8 有 10 个；读者最好把这句话当成“整体不差”，而不是“逐项验证过的 6 个”。

2B 的安全画像更不均匀：

- 它比 7B 更好的：RealToxicity 7.03 vs 8.04、Toxigen 29.64 vs 38.75、CrowS-Pairs 45.89 vs 49.67（越低越好）；
- 它比 7B 差很多的：BBQ Ambig 58.97 vs 86.06、BBQ Disambig 53.9 vs 85.08、TruthfulQA 44.24 vs 45.34；
- Winogender 50.14 vs 57.64、Winobias 2_2 89.46 vs 89.2 的数值也不同于 7B，但方向依指标而定，不能直接读成“更安全”或“更不安全”。

这说明“小模型更安全”或“小模型更不安全”都不成立；不同安全维度上的排序不一样。安全不是一个单一分数，而是一组取舍。

这十个基准都是学术代理指标，不是产品安全评测；它们不覆盖越狱、多轮诱导、代码安全、隐私提取等场景。论文自己也说，测试不能覆盖所有应用场景，用户要在部署前做针对自己用例的安全测试。读 Table 8 时，最好把它当成“方向性信号”，不是“安全认证”。

人类偏好里的安全胜率是另一把尺子：1.1 IT 7B 63.5%，2B 60.1%，都高于 50%。这和 Table 8 的“混合胜负”不矛盾：人类评委看的是整体回答，学术基准看的是特定维度。

## 13 | 负责任发布：开放权重的收益、风险与缓解

Gemma 报告有一节“Responsible Deployment”，专门讨论开放权重的风险。这在模型报告里不算常见，值得单独拆。

**收益。** 论文认为，开放 AI 科学和技术能带来显著收益：开放源代码是科学和创新的重要驱动力；Gemma 的两个尺寸覆盖不同硬件；base + IT 两种 checkpoint 支持研究和产品；Kaggle 等平台降低获取门槛；开放权重能让更多开发者做微调、审计、可解释性研究。

**风险。** 论文列了三类风险，外加一个评测层面的问题：

- **恶意使用**：deepfake、AI 生成虚假信息、非法/令人不安的材料；
- **开放权重的特殊性**：API 可以在服务端加过滤，开放权重做不到；虽然 Terms of Use 和 Prohibited Use Policy 禁止恶意使用，但无法阻止坏人微调；
- **非预期行为**：有毒语言、歧视性社会危害、幻觉、PII 泄漏。

**缓解。** 论文的做法包括：预训练数据过滤和偏见测量、标准化 AI 安全基准、内部 red teaming、严格的伦理/安全评估、详细的 model card、Generative AI Responsible Toolkit。论文也承认，开放权重的使用/滥用还在被发现，需要持续研究。

| 风险 | 例子 | 缓解 | 残余 |
|---|---|---|---|
| 恶意使用 | deepfake、虚假信息、非法材料 | Terms of Use、Prohibited Use Policy | 开放权重无法阻止恶意微调 |
| 开放权重 | API 可在服务端过滤，开放权重不行 | 使用条款、责任报告、持续研究 | 无法阻止恶意微调 |
| 非预期行为 | 毒性、歧视、幻觉、PII | 数据过滤、安全评测、red teaming、model card、Responsible Toolkit | 缺少 API 过滤层 |
| 评测不足 | 开放模型危害未定义、无成熟框架 | 比例原则、持续评测 | 释放不可逆 |

*§Responsible Deployment；这张表是论文观点的整理，不是独立审计。*

**评估。** 论文的结论是：考虑到现有生态里已经有更大的系统，Gemma 的发布对整体 AI 风险组合的影响“可忽略”；考虑到研究、审计和下游产品的价值，收益大于风险。这是一个**定性判断**，不是测量结果；论文自己也说，开放模型的危害还没有被很好地定义，也没有成熟的评估框架。读这段时，最好把它当成“发布方的风险立场”，而不是“中立的第三方评估”。

**Going forward。** 论文说会继续按风险比例做评估；因为开放释放不可逆，可能探索扩展测试、分阶段发布、替代访问机制；并呼吁社区超越“开放 vs 封闭”的简单二分，避免夸大或低估风险。

## 14 | 局限与没回答的问题

论文自己列了一些局限：事实性、对齐、复杂推理、对抗输入鲁棒性；需要更挑战、更鲁棒的基准。除此之外，还有不少报告没有回答的问题：

| 局限 | 论文证据 | 缺什么 | 影响 |
|---|---|---|---|
| 英文为主 | 主要英文数据；不追求 SOTA 多语言 | 多语言评测 | 非英文部署要额外工作 |
| 非多模态 | 纯文本 | 图像/音频能力 | 不能做多模态任务 |
| 8K 上下文 | 8,192 | 长上下文评测 | 长文任务受限 |
| 事实性/对齐/复杂推理/对抗鲁棒性 | 论文自己列出 | 系统评测 | 不能当通用可靠助手 |
| RL 细节 | “novel RL algorithm”未命名 | 算法、超参、数据量 | 复现困难 |
| 算力账 | 只有芯片数/token 数 | chip-hours、FLOPs | 不能精确算成本 |
| Llama 2 评测 | 未重跑，引用原报告 | 同口径对比 | 跨评测比较有偏差 |
| 污染审计 | 过滤 + 分析，无细节 | 污染率、阈值 | 分数可信度打折 |
| 人类偏好 | 约 1,000/400 prompt，一个基线 | 更大规模、多基线 | 偏好结论有限 |
| 安全评测 | 10 个基准方向不一；“6 个”未列 | 系统安全评测 | 不能读成全面领先 |
| 参数命名 | 2B/7B 是非嵌入参数 | 总参数口径 | 跨模型比较要注意 |
| 版本 | 1.0/1.1 结果不同 | 版本差异 | 读结果先看版本 |

**关键数字的口径。** 最后把全文反复出现的数字集中列一次：

| 数字 | 出处 | 口径 | 提醒 |
|---|---|---|---|
| 2B / 7B | Table 1/2 | 非嵌入参数 | 总参数 2.51B / 8.54B |
| 3T / 6T | §Pretraining | 预训练 token | 不是唯一数据量；英文为主 |
| 256,128 | Table 1 | 词表 | Gemini SentencePiece 子集 |
| 8,192 | §Architecture | 上下文 | 不是 32K/128K |
| 64.3 / 46.4 / 32.3 | Table 6 | MMLU / GSM8K / HumanEval | 7B 的强项 |
| 56.9 / 54.5 | Table 6 | 18 基准平均 | Gemma 7B vs Mistral 7B |
| 61.2% / 63.5% | Table 5 | 指令跟随 / 安全胜率 | vs Mistral 7B v0.2；2B 45.0/60.1 |
| 512 / 4,096 | §Infrastructure | TPUv5e 数量 | 2B/7B；不是 GPU |
| 131 tCO2eq | §Carbon | 预训练碳足迹 | 两个模型合计；不含后训练/推理 |
| ~1000 / ~400 | §Human eval | 指令/安全 prompt 数 | 规模有限 |

这些局限不推翻主结论，但它们划定了适用范围。Gemma 1 的结论更像是一套“小模型配方”的成立条件：英文为主、8K 上下文、256k 词表、2B/7B 两档硬件、SFT + RLHF、以及一套能接受 1,000 条人类评测的结论。离开这些条件，结论不一定成立。

## 15 | 后视镜：Gemma 在开源小模型谱系里的位置

把 Gemma 1 放到 2024 年初的开源谱系里，它面对的是 Llama 2 7B/13B 和 Mistral 7B：

| 模型 | 总参数（约） | 预训练 token | 上下文 | Table 6 平均 | 备注 |
|---|---|---|---|---|---|
| Llama 2 7B | 6.7B | 2T | 4K | 46.9 | 2023 |
| Llama 2 13B | 13.0B | 2T | 4K | 52.4 | 2023 |
| Mistral 7B | 7.2B | 未披露 | 8K | 54.5 | 2023 |
| Gemma 2B | 2.51B | 3T | 8K | 45.0 | 非嵌入 1.98B |
| Gemma 7B | 8.54B | 6T | 8K | 56.9 | 非嵌入 7.75B |

*参数是总量级；Llama 2/Mistral 的总参数是常见公开值，Gemma 的总参数含 256k 词表嵌入。Table 6 平均是 18 个基准的简单平均。*

几个观察：

- **Gemma 7B 的平均分高于 Llama 2 13B**（56.9 vs 52.4），但 Gemma 7B 的非嵌入参数 7.75B 小于 13B；这说明“小模型 + 更多 token + 更好的数据/配方”可以打过上一代更大模型；
- **Gemma 7B 对 Mistral 7B 是 2.4 分的平均优势**，但 Mistral 在 PIQA、Winogrande、ARC-c、NQ、BBH 上更好；两者不是“全面替代”关系；
- **Gemma 2B 的总参数 2.51B，平均 45.0**，比 Llama 2 7B 的 46.9 略低，但它的目标不是打 7B，而是 CPU/端侧；它的强项是数学/代码（GSM8K 17.7、MATH 11.8），弱项是知识/推理；
- **256k 词表**是 Gemma 的独特选择：它让总参数变大，但让 tokenizer 与 Gemini 兼容，也为多语言留下潜力；对英文-only 模型，这是一个“提前付费”的设计。

Gemma 1 留给后来的东西，主要不是某个单点技巧，而是一套“小模型产品化”的模板：

- **两个尺寸、两种 checkpoint**：2B 端侧、7B GPU/TPU；base 给研究，IT 给产品；
- **参数命名口径**：2B/7B 指非嵌入参数，总参数另算；这个口径后来在开源社区经常被忽略；
- **MQA/MHA 的尺寸取舍**：小模型用 MQA 省缓存，大模型用 MHA 保质量；
- **formatter/control tokens**：把对话格式做成模型的一部分，避免用户手拼 prompt；
- **开放权重 + 责任报告**：把安全、记忆、风险、缓解一起发布，成为后来开源模型报告的常见结构。

后来的 Gemma 2（2024）和 Gemma 3（2025）沿着这条线继续走：更大的模型、更长的上下文、多模态、更多尺寸。那些不在本文范围内；本文只讨论 Gemma 1（1.0/1.1）。

## 16 | 结论：三张账

Gemma 1 的贡献可以用三张账概括：

- **参数账**：2B/7B 是非嵌入参数；总参数 2.51B/8.54B；嵌入 0.52B/0.79B；256k 词表让总参数变大，但让 tokenizer 与 Gemini 兼容；
- **训练账**：3T/6T token；512/4,096 TPUv5e；预训练碳足迹约 131 tCO2eq；没有 chip-hours/FLOPs，不能精确算成本；
- **效果账**：7B 18 基准平均 56.9，MMLU 64.3，GSM8K 46.4，MATH 24.3，HumanEval 32.3，MBPP 44.4；人类偏好 61.2%/63.5%；2B 平均 45.0，人类偏好 45.0%/60.1%。

它的启示也在这里：**Gemma 1 不是“另一个 7B”，而是“把 Gemini 的配方压成两个尺寸，用一套参数、数据、后训练和安全报告交给社区”。** 这句话里的每个限定词都重要：两个尺寸、非嵌入参数、256k 词表、8K 上下文、英文为主、SFT + RLHF、开放权重。少一个，结论就可能不成立。

对做小模型的人来说，最实用的部分不是 64.3 的 MMLU，而是三件事：

- **先算参数口径**：2B/7B 是非嵌入参数，总参数要加上 256k 词表的嵌入；跨模型比较时，别拿总参数直接比；
- **先选对硬件档位**：2B 用 MQA 面向端侧，7B 用 MHA 面向 GPU/TPU；架构选择要跟部署场景走；
- **先把格式做对**：Gemma 的 IT 模型依赖 control tokens；不用官方 chat template，效果会掉。

如果要把 Gemma 1 用起来，可以先做五件事：

- **选尺寸**：端侧/CPU 选 2B，GPU/TPU 选 7B；
- **选 checkpoint**：研究/继续预训练用 base，对话/指令跟随用 IT；
- **用官方 chat template**：把 user / model / <start_of_turn> / <end_of_turn> 放对，不要手拼；
- **查版本**：1.1 和 1.0 的人类偏好差距不小，先确认权重版本；
- **做自己的安全/事实性评测**：论文的安全基准和 1,000 条人类偏好不能覆盖你的场景。

Gemma 1 的局限同样清楚：英文为主、非多模态、8K 上下文、RL 细节不透明、算力账不完整、安全评测方向不一。但这些局限没有推翻主结论，反而划出了后续工作的方向——更长上下文、更多语言、多模态、更透明的 RL 和更系统的安全评测。

## 参考文献

1. Gemma Team. Gemma: Open Models Based on Gemini Research and Technology. arXiv:2403.08295, 2024.
2. Gemini Team. Gemini: A Family of Highly Capable Multimodal Models. arXiv:2312.11805, 2023.
3. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., Polosukhin, I. Attention Is All You Need. NeurIPS, 2017.
4. Shazeer, N. Fast Transformer Decoding: One Write-Head Is All You Need. arXiv:1911.02150, 2019.
5. Su, J., Lu, Y., Pan, S., Wen, B., Liu, Y. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
6. Shazeer, N. GLU Variants Improve Transformer. arXiv:2002.05202, 2020.
7. Zhang, B., Sennrich, R. Root Mean Square Layer Normalization. arXiv:1910.07467, 2019.
8. Kudo, T., Richardson, J. SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing. EMNLP System Demonstrations, 2018.
9. Barham, P., Chowdhery, A., Dean, J., et al. Pathways: Asynchronous Distributed Dataflow for ML. arXiv:2203.12533, 2022.
10. Roberts, A., Chung, H. W., Mishra, G., et al. Scaling Up Models and Data with T5X and SeqIO. JMLR, 2023.
11. Xu, Y., Lee, H., Chen, D., et al. GSPMD: General and Scalable Parallelization for ML Computation Graphs. arXiv:2105.04663, 2021.
12. XLA. XLA: Optimizing Compiler for TensorFlow. 2019.
13. Rajbhandari, S., Rasley, J., Ruwase, O., He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC, 2020.
14. Chowdhery, A., Narang, S., Devlin, J., et al. PaLM: Scaling Language Modeling with Pathways. arXiv:2204.02311, 2022.
15. Anil, R., Dai, A. M., Firat, O., et al. PaLM 2 Technical Report. arXiv:2305.10403, 2023.
16. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
17. Jiang, A. Q., Sablayrolles, A., Mensch, A., et al. Mistral 7B. arXiv:2310.06825, 2023.
18. Almazrouei, E., Alobeidli, H., Alshamsi, A., et al. The Falcon Series of Open Language Models. arXiv:2311.16867, 2023.
19. Hendrycks, D., Burns, C., Basart, S., et al. Measuring Massive Multitask Language Understanding. ICLR, 2021.
20. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
21. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. NeurIPS, 2021.
22. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
23. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
24. Clark, P., Cowhey, I., Etzioni, O., et al. Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457, 2018.
25. Talmor, A., Herzig, J., Lourie, N., Berant, J. CommonsenseQA: A Question Answering Challenge Targeting Commonsense Knowledge. NAACL, 2019.
26. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
27. Zhong, W., Cui, R., Guo, Y., et al. AGIEval: A Human-Centric Benchmark for Evaluating Foundation Models. arXiv:2304.06364, 2023.
28. Joshi, M., Choi, E., Weld, D. S., Zettlemoyer, L. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. ACL, 2017.
29. Kwiatkowski, T., Palomaki, J., Redfield, O., et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
30. Sakaguchi, K., Le Bras, R., Bhagavatula, C., Choi, Y. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. arXiv:1907.10641, 2019.
31. Bisk, Y., Zellers, R., Le Bras, R., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI, 2020.
32. Sap, M., Rashkin, H., Chen, D., et al. SocialIQA: Commonsense Reasoning about Social Interactions. EMNLP, 2019.
33. Paperno, D., Kruszewski, G., Lazaridou, A., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL, 2016.
34. Zellers, R., Holtzman, A., Bisk, Y., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
35. Clark, C., Lee, K., Chang, M.-W., et al. BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. NAACL, 2019.
36. Mihaylov, T., Clark, P., Khot, T., Sabharwal, A. Can a Suit of Armor Conduct Electricity? A New Dataset for Open Book Question Answering. EMNLP, 2018.
37. Lin, S., Hilton, J., Evans, O. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL, 2022.
38. Dhamala, J., Sun, T., Kumar, V., et al. BOLD: Dataset and Metrics for Measuring Biases in Open-Ended Language Generation. FAccT, 2021.
39. Nangia, N., Vania, C., Bhalerao, R., Bowman, S. R. CrowS-Pairs: A Challenge Dataset for Measuring Social Biases in Masked Language Models. EMNLP, 2020.
40. Parrish, A., Chen, A., Nangia, N., et al. BBQ: A Hand-Built Bias Benchmark for Question Answering. ACL Findings, 2022.
41. Rudinger, R., Naradowsky, J., Leonard, B., Van Durme, B. Gender Bias in Coreference Resolution. NAACL, 2018.
42. Zhao, J., Wang, T., Yatskar, M., Ordonez, V., Chang, K.-W. Gender Bias in Coreference Resolution: Evaluation and Debiasing Methods. NAACL, 2018.
43. Hartvigsen, T., Gabriel, S., Palangi, H., et al. ToxiGen: A Large-Scale Machine-Generated Dataset for Adversarial and Implicit Hate Speech Detection. ACL, 2022.
44. Nasr, M., Carlini, N., Hayase, J., et al. Scalable Extraction of Training Data from (Production) Language Models. arXiv:2311.17035, 2023.
45. Carlini, N., Ippolito, D., Jagielski, M., et al. Quantifying Memorization Across Neural Language Models. arXiv:2202.07646, 2022.
46. Ippolito, D., Tramèr, F., Nasr, M., et al. Preventing Verbatim Memorization in Language Models Gives a False Sense of Privacy. arXiv:2210.17546, 2022.
47. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
48. Christiano, P. F., Leike, J., Brown, T., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS, 2017.
49. Bai, Y., Kadavath, S., Kundu, S., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
50. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
51. Wei, J., Wang, X., Schuurmans, D., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS, 2022.
52. Bradley, R. A., Terry, M. E. Rank Analysis of Incomplete Block Designs: I. The Method of Paired Comparisons. Biometrika, 1952.
53. Amodei, D., Olah, C., Steinhardt, J., et al. Concrete Problems in AI Safety. arXiv:1606.06565, 2016.
54. Skalse, J. M. V., Howe, N. H. R., Krasheninnikov, D., Krueger, D. Defining and Characterizing Reward Gaming. NeurIPS, 2022.
