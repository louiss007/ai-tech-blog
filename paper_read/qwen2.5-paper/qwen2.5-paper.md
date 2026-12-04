# Qwen2.5 论文精读：18T token、百万 SFT 与 1M 上下文的全面扩容

> 逐节拆解 2024 年的《Qwen2.5 Technical Report》
>
> 适合读者：用过 Qwen2.5，想知道 18T 数据怎么筛、百万级 SFT 怎么造、DPO 与 GRPO 怎么接力、128K / 1M 上下文到底怎么来的读者

2024 年 9 月，阿里 Qwen 团队发布 Qwen2.5。三个月后，12 月 19 日，团队把训练细节写成《Qwen2.5 Technical Report》挂上 arXiv（2412.15115），2025 年 1 月更新到 v2。正文只有 18 页，比 Qwen2 的报告还短，但它要回答的问题更“工程”：当数据从 7T 涨到 18T、SFT 从 50 万涨到 100 万、上下文从 32K 推到 1M，训练配方该怎么改。

这份报告最容易被记住的数字是“18T token”。更重要的变化有四个：**预训练数据从 7T 扩到 18T，并做了四条质量改造；SFT 从 50 万级扩到 100 万级以上；在线 RL 从 DPO 换成 GRPO；开放模型上下文做到 128K，Turbo 单独做到 1M。** 模型尺寸也重新洗牌：Qwen2 的 57B-A14B 不再开放，3B、14B、32B 回归，开放权重全部是稠密模型，MoE 只通过 API 提供。

一句话结论：

**Qwen2.5 不是一次架构创新，而是一次“数据 + 后训练 + 尺寸覆盖”的全面扩容：18T token、百万级 SFT、DPO 与 GRPO 接力、7 个稠密尺寸加 2 个闭源 MoE，把开源模型的上限推到 72B，把可用下限压到 0.5B；真正的短板不在参数量，而在数据配方不透明、1M 上下文只属于 Turbo、以及若干“正文说法”和表格对不上。**

三个关键数字：

- 18T 预训练 token，是 Qwen2 的 7T 的约 2.6 倍；Qwen1.5 是 3T；
- 超过 100 万条 SFT 样本，约 15 万对离线 DPO 偏好对，在线 GRPO 每个 query 采 8 条回答；
- 7 个稠密尺寸（0.5B–72B）+ 2 个 MoE API（Turbo / Plus）；开放模型 128K，Turbo 1M。

![Qwen2.5 的模型家族](images/fig01-family.png)

*图 1：Qwen2.5 用 7 个稠密模型覆盖 0.5B–72B，MoE 只通过 Turbo / Plus 的 API 提供；Qwen2 的 57B-A14B 不再开放。*

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Qwen2.5 Technical Report |
| 作者 | Qwen Team, Alibaba Group（An Yang、Baosong Yang、Beichen Zhang、Binyuan Hui 等） |
| 发表 | 2024 年 12 月 19 日，arXiv:2412.15115；v2 2025 年 1 月 6 日 |
| 开放模型 | 0.5B / 1.5B / 3B / 7B / 14B / 32B / 72B，每个尺寸都有 Base 与 Instruct |
| 闭源 API | Qwen2.5-Turbo、Qwen2.5-Plus，均为 MoE |
| 预训练 | 18T token；Qwen2 是 7T，Qwen1.5 是 3T |
| 分词器 | 151,643 个常规 token + 22 个控制 token（Qwen2 是 3 个控制 token） |
| 上下文 | 0.5B/1.5B/3B：32K；7B/14B/32B/72B：128K；Turbo：1M |
| 生成 | 8K token（Qwen2 是 2K） |
| 后训练 | 超过 1M SFT；离线 DPO 约 150K 对；在线 GRPO |
| 许可 | 0.5B/1.5B/7B/14B/32B 为 Apache 2.0；3B 为 Qwen Research；72B 为 Qwen |

报告的结构很直：第 2 节讲架构与分词器，第 3 节讲预训练（数据、超参 scaling law、长上下文），第 4 节讲后训练（SFT、离线 RL、在线 RL、长上下文微调），第 5 节讲评测（基座、Instruct、自建中英文、多语言、奖励模型、长上下文），第 6 节是结论与未来方向。它没有单独的“安全”章节，也没有“局限”章节，这两点和 Qwen2 的报告不同。

先把五个阶段串起来：

| 阶段 | 数据 / 目标 | 关键设置 | 产出 |
|---|---|---|---|
| 预训练 | 18T token；4K → 32K；ABF | RoPE base 1M；分阶段 mixture | 基座模型 |
| SFT | 超过 1M；九个补强方向 | 2 epochs；32K；lr 7e-6→7e-7 | 指令模型 |
| 离线 RL | 约 150K 对；数学/代码/IF/逻辑 | DPO；1 epoch；OMO | 偏好模型 |
| 在线 RL | GRPO；六维奖励 | 8 条/query；batch 2048 | 对齐模型 |
| 长上下文 FT | 仅 Turbo | 32K + 262K；RL 只用短指令 | 1M 模型 |

## 01 | 模型家族：7 个稠密开放，2 个 MoE 只走 API

Qwen2.5 的开放权重有 7 个尺寸，全部是稠密模型：

| 模型 | 层数 | Q/KV | 绑定 | 上下文 | 许可 |
|---|---|---|---|---|---|
| 0.5B | 24 | 14 / 2 | 是 | 32K | AP |
| 1.5B | 28 | 12 / 2 | 是 | 32K | AP |
| 3B | 36 | 16 / 2 | 是 | 32K | QwenR |
| 7B | 28 | 28 / 4 | 否 | 128K | AP |
| 14B | 48 | 40 / 8 | 否 | 128K | AP |
| 32B | 64 | 40 / 8 | 否 | 128K | AP |
| 72B | 80 | 64 / 8 | 否 | 128K | Qwen |

*表中模型均省略 Qwen2.5- 前缀；AP = Apache 2.0，QwenR = Qwen Research；Q/KV = Q head / KV head，绑定 = 绑定词嵌入；生成长度均为 8K。*

和 Qwen2 比，这张表有三个变化。

第一，**3B、14B、32B 回来了**。Qwen2 只有 0.5B、1.5B、7B、57B-A14B、72B；Qwen2.5 把中间档补上，形成“0.5B 端侧、1.5B/3B 手机与轻量服务、7B 单卡、14B/32B 性价比服务器、72B 旗舰”的梯队。论文的说法是，这些尺寸在资源受限场景更有性价比，而当时的开源基座在这一段“代表性不足”。

第二，**57B-A14B 退出开放权重，MoE 只走 API**。Qwen2 的 57B-A14B 是开放 MoE；Qwen2.5 的 MoE 变成 Qwen2.5-Turbo 和 Qwen2.5-Plus，只在阿里云 Model Studio 提供。报告没有给这两个 MoE 的专家数、激活参数、路由方式，只说沿用 Qwen1.5-MoE 的细粒度专家与共享专家路线。对想研究 MoE 的读者，这是一个明显的信息缺口。

第三，**许可不是“全 Apache 2.0”**。0.5B、1.5B、7B、14B、32B 是 Apache 2.0；3B 是 Qwen Research；72B 是 Qwen 许可。商用前要逐尺寸确认，不能只看“Qwen2.5 开源”这句话。

尺寸之外的定位可以这样记：

| 尺寸 | 主要场景 | 一句话 |
|---|---|---|
| 0.5B / 1.5B | 手机、耳机、智能眼镜、边缘盒 | 端侧优先，0.5B 也能做基础数学与代码 |
| 3B | 手机、笔记本、低配单卡 | 这代新增，数学与代码明显强于同量级 |
| 7B | 16GB 显存单卡、BF16 可跑 | 开源社区的甜点尺寸 |
| 14B / 32B | 单机多卡、企业私有化 | 这代新增的性价比档，32B 尤其强 |
| 72B | 旗舰、对标 Llama-3-405B | 开放权重上限 |
| Turbo / Plus | 云端 API | MoE，Turbo 1M 上下文，Plus 对标 GPT-4o |

论文摘要说 72B-Instruct 与“约 5 倍大”的 Llama-3-405B-Instruct 竞争，结论又说“小六倍”。405 / 72 = 5.625，两个说法都是粗略口径；引用时最好写“约 5.6 倍参数”，不要写死“5 倍”或“6 倍”。

## 02 | 架构与分词器：没有新结构，只有工程收敛

Qwen2.5 的稠密架构和 Qwen2 基本一致：decoder-only Transformer，GQA、SwiGLU、RoPE、QKV bias、RMSNorm 预归一化。报告没有提出新的注意力或新的位置编码，所有变化都在数据、后训练和上下文扩展上。

几个部件的作用：

- **GQA**：把 KV head 从 Q head 里分组共享，减少推理时的 KV cache。Qwen2.5-7B 是 28 个 Q head、4 个 KV head，KV cache 大约降到 MHA 的 1/7；72B 是 64 / 8，大约 1/8。这是长上下文推理成本的关键杠杆。
- **SwiGLU**：FFN 的激活函数，Qwen 系列一直沿用；报告引的是 Dauphin et al. 2017，通常也会追溯到 Shazeer 2020 的 GLU variants。
- **RoPE + QKV bias**：RoPE 编码位置，QKV bias 是 Qwen 的一个工程细节，论文引 Su 2023 的“RoPE + Bias 改善长度外推”。
- **RMSNorm 预归一化**：训练稳定性；报告引 Jiang et al. 2023b，原始 RMSNorm 一般引 Zhang & Sennrich 2019。
- **MoE**：把标准 FFN 换成多个 FFN 专家 + 路由，每个 token 走 top-K 专家；沿用 Qwen1.5-MoE 的细粒度专家切分和共享专家。只用于 Turbo / Plus。

分词器继续用 Qwen 的 byte-level BPE，151,643 个常规 token。变化在控制 token：从 Qwen2 的 3 个扩到 22 个，其中 2 个给工具调用，其余分配给其他模型能力。报告强调这建立了所有 Qwen2.5 模型的统一词表，减少兼容性问题。

统一词表的意义不只是“省事”：同一套 tokenizer 让不同尺寸的蒸馏、数据复用、评测对比都更干净；22 个控制 token 则为工具调用、结构化输出等能力留了位置。但报告没有给控制 token 的完整清单，也没有说明每个 token 的具体用途，只说了“2 个给工具，其余给其他能力”。

这一节最值得注意的是“没说什么”：报告只给层数和 Q/KV heads，没有给 hidden size、FFN intermediate size、总参数量。所谓 7B、14B、32B、72B 都是名义尺寸；论文在 7B 评测处专门说明，Qwen2-7B 和 Qwen2.5-7B 的非嵌入参数只有 6.5B，而 Gemma2-9B 是 8.2B。跨模型比参数时，最好比非嵌入参数，而不是只看名字。

## 03 | 预训练数据：7T → 18T 的四条改造

Qwen2.5 的预训练数据从 Qwen2 的 7T 扩到 18T。报告没有给“18T 里各领域占多少”，只给了四条改造方向：

| 改造 | 做法 | 目的 | 报告没说的 |
|---|---|---|---|
| 更好的过滤 | 用 Qwen2-Instruct 做多维质量打分 | 保留高质、剔除低质 | 打分维度、阈值、保留率 |
| 数学与代码 | 引入 Qwen2.5-Math / Coder 的数据 | 补数学与代码 | 各占多少 token |
| 合成数据 | Qwen2-72B-Instruct、Qwen2-Math-72B-Instruct 生成，通用 RM + 数学 RM 过滤 | 补稀缺领域 | 合成比例、去重方式 |
| 数据配比 | 降采样电商 / 社交 / 娱乐，升采样科技 / 科学 / 学术 | 纠正 web 分布偏斜 | 具体配比、分类器细节 |

第一条是“用上一代模型筛下一代数据”。Qwen2-Instruct 在更大的多语言语料上预训练过，判断力比 Qwen1.5 时代的过滤器更强；它从多个维度给样本打分，保留高质量、过滤低质量。这是一种递归式数据改进：Qwen2 帮 Qwen2.5 筛数据，Qwen2.5 再帮下一代筛。

第二条是“专用模型反哺通用模型”。Qwen2.5-Math 和 Qwen2.5-Coder 是独立报告，但它们的预训练数据被并入 Qwen2.5 主模型。这样主模型在数学和代码上直接继承专用数据的分布，不需要等后训练再补。

第三条是“合成数据 + 双奖励模型”。生成器是 Qwen2-72B-Instruct 和 Qwen2-Math-72B-Instruct，过滤器是通用奖励模型和 Qwen2-Math-RM-72B。这比“让模型自己生成再全收”要稳，但报告没有给合成数据的比例，也没有说怎么防止模型自噬。

第四条是“配比纠偏”。报告说 web 数据里电商、社交、娱乐严重过量，常见重复、模板化、机器生成内容；科技、科学、学术反而不足。于是降采样前者、升采样后者。这是一个价值判断：它假设“科技/科学/学术”对模型更有用，但报告没有给消融，也没有给“升采样多少”的数字。

报告还提到预训练是**分阶段**的，允许不同 mixture 之间切换；但具体阶段怎么分、每阶段多少 token，正文没有展开。这一点很重要：18T 不是一个静态配比，而是多条数据流的调度结果；没有调度表，就无法复现。

最后，18T 是 token 总量，不是唯一 token 数。报告没有说去重后的唯一 token、也没有说是否包含重复 epoch。引用“18T”时，最好写“预训练 token 总量”，不要写“18T 唯一 token”。

![预训练与长上下文](images/fig02-pretrain.png)

*图 2：四条数据改造把 7T 扩到 18T；长上下文走“4K → 32K 训练，YARN + DCA 4 倍外推”的两段式路线，Turbo 单独把训练推到 256K。*

## 04 | 超参数 scaling law：这次调的是 batch size 和学习率

这是报告里最容易被跳过、但对 18T 训练最实用的一节。

多数 scaling law 研究回答“给定算力，模型该多大、数据该多少”；Qwen2.5 用它回答另一个问题：**给定模型架构和数据规模，batch size 和 learning rate 该设多少。** 论文明确说，他们用 scaling law 在“不同模型架构之间”找最优超参，而不是只找最优模型尺寸。

实验范围：

| 维度 | 范围 |
|---|---|
| 稠密模型 | 44M – 14B 参数 |
| MoE 模型 | 44M – 1B 激活参数 |
| 数据规模 | 0.8B – 600B token |
| 拟合目标 | 最优学习率 μopt、最优 batch size Bopt 随 N 与 D 的变化 |
| 下游用途 | 预测 loss、比较 MoE 与稠密、给 Turbo / Plus 定超参 |

具体做法是：先在大量小模型上扫超参，拟合 μopt(N, D) 和 Bopt(N, D)；再用这些最优超参训练，拟合最终 loss 与架构、数据规模的关系；最后用这套关系比较不同总参数/激活参数的 MoE 与稠密模型，目标是让 MoE 变体在特定尺寸上与稠密模型（如 72B、14B）打平。

为什么这件事重要？18T token 的训练成本极高，学习率和 batch size 设错，浪费的不是一次实验，而是一整轮大训练。MoE 的最优超参又和稠密模型不同，不能直接套用。报告把“调参”从经验变成了可外推的曲线，这是它比“又发了一个模型”更有价值的地方。

但也要看清边界：报告没有给拟合公式、系数、曲线图，也没有给算力预算和训练时长。读者只能知道“他们用了 scaling law”，无法复现“怎么用”。这更像一份工程声明，而不是一篇 scaling law 论文。

## 05 | 长上下文：4K → 32K → 128K，Turbo 单独走到 256K

Qwen2.5 的长上下文分两条线。

**开放模型**：预训练先做 4,096 token，最后阶段扩到 32,768；RoPE base 从 10,000 提到 1,000,000，用的是 ABF（Adjusted Base Frequency）。推理时用 YARN + DCA（Dual Chunk Attention）做 4 倍外推，32K 训练对应 131,072 的宣称上下文。7B、14B、32B、72B 的上下文因此标成 128K。

**Turbo**：渐进式扩展，32,768 → 65,536 → 131,072 → 262,144，RoPE base 用 10,000,000；每个阶段的数据配比是 40% 当前最大长度序列 + 60% 更短序列。推理时同样用 YARN + DCA 做 4 倍外推，256K 训练对应 1M 宣称上下文。

| 模型 | 训练 | RoPE base | 外推 | 宣称 |
|---|---|---|---|---|
| 0.5B–3B | 32K | 1M | 未展开 | 32K |
| 7B–72B | 32K | 1M | YARN + DCA 4× | 128K |
| Turbo | 256K | 10M | YARN + DCA 4× | 1M |

*“训练”是预训练最大长度，“宣称”是外推后的能力；0.5B–3B 以 Table 1 为准，仍为 32K。*

这里有一个容易读错的点。第 3.3 节说“其他模型可以处理到 131,072”，但 Table 1 只给 0.5B/1.5B/3B 标了 32K。以 Table 1 为准：**128K 是 7B 以上的能力，0.5B–3B 仍是 32K。** 报告正文的“other models”是笼统说法，不能理解成“所有开放模型都 128K”。

另一个容易读错的点：**训练长度和宣称长度不是一回事。** 开放模型训练到 32K，128K 是外推出来的；Turbo 训练到 256K，1M 是外推出来的。外推不是免费午餐，后面的 RULER / LV-Eval 会看到：32K 以内加不加 YARN + DCA 完全一样，超过 32K 差距迅速拉开。

Turbo 的长上下文后训练也分两段：SFT 第一阶段只用短指令（不超过 32,768），第二阶段混入长指令（不超过 262,144）；RL 阶段只用短指令，原因是长上下文 RL 计算太贵，而且缺少能给长上下文打分的奖励模型。论文说，只在短指令上做 RL，仍然能提升长上下文的人类偏好对齐。这个结论对做长上下文对齐的人有用，但报告没有给消融数据。

## 06 | SFT：超过 100 万条，九个补强方向

第 4 节开头说 SFT 用了“millions of high-quality examples”，第 4.1 节结尾说“over 1 million SFT examples”。两个说法不完全一致：前者是“数百万”的泛称，后者是“超过 100 万”的具体口径。引用时用“超过 100 万”，不要写“数百万”。

SFT 的重点不是数量，而是补九个方向：

| 方向 | 做法 | 关键细节 |
|---|---|---|
| 长序列生成 | 从预训练语料反向翻译构造长 query，加长度约束，用 Qwen2 过滤低质配对 | 输出上限 8,192 token |
| 数学 | 引入 Qwen2.5-Math 的 CoT 数据；拒绝采样 + 奖励模型 + 标注答案 | 公开数据、K-12、合成题 |
| 代码 | Qwen2.5-Coder 指令数据；多语言 agent 协作；GitHub 与代码问答；沙箱静态检查 + 单测 | 近 40 种编程语言 |
| 指令遵循 | LLM 生成指令 + 验证代码 + 单测；执行反馈拒绝采样 | code-based validation |
| 结构化数据 | 表格 QA、事实核查、纠错、结构理解；响应里带推理链 | 表格、JSON、半结构化 |
| 逻辑推理 | 70,000 条新 query；选择、判断、开放题；演绎、归纳、类比、因果、统计 | 迭代过滤错误答案与错误推理 |
| 跨语言 | 翻译模型把高资源指令转成低资源语言；做语义对齐 | 保持逻辑结构与风格 |
| 系统提示 | 数百个通用 system prompt，保证 system prompt 与对话一致 | 降低方差、提升鲁棒性 |
| 响应过滤 | 专用 critic model + 多 agent 协作评分；所有评分系统都通过才保留 | 质量高，但过滤成本高 |

几个值得展开的点：

- **长序列生成**是 Qwen2 的明显短板。Qwen2 的后训练回复通常在 2,000 token 以内，Qwen2.5 把输出上限推到 8,192。做法不是“让模型写长”，而是从预训练语料反向翻译出长 query，再约束输出长度，最后用 Qwen2 过滤低质配对。
- **代码数据**不是单模型生成，而是多个语言专用 agent 协作，覆盖近 40 种语言；再用多语言沙箱做静态检查和自动单测。这比“单模型生成 + 人工抽检”更可扩展。
- **指令遵循**用“代码验证”而不是“模型打分”：让 LLM 生成指令、验证代码和单测，执行反馈通过才保留。这是把“是否听懂”变成可执行测试。
- **逻辑推理**新增 70K query，覆盖五类推理；报告说迭代过滤掉错误答案和错误推理过程，但没给每类推理的占比。
- **响应过滤**用 critic model + 多 agent 评分，只有所有评分系统都认为“flawless”才保留。这个标准很严，能保证质量，但也可能让数据分布变窄。

SFT 的超参：

| 项目 | 设置 |
|---|---|
| 数据量 | 超过 1M 条 |
| epoch | 2 |
| 序列长度 | 32,768 |
| 学习率 | 7×10⁻⁶ 逐步降到 7×10⁻⁷ |
| weight decay | 0.1 |
| gradient clip | 1.0 |

按“超过 100 万”的下限算，2 个 epoch 至少是 200 万次样本 exposure。报告没有给 batch size、warmup、数据采样权重，也没有给每个方向的样本数。对想复现的人来说，这仍然是一份“结果报告”，不是“训练手册”。

![后训练三阶段](images/fig03-posttrain.png)

*图 3：SFT 超过 100 万条，离线 DPO 约 15 万对，在线 GRPO 每 query 采 8 条；三个阶段的分工是“补能力 → 修客观题 → 调偏好”。*

## 07 | 离线 RL：15 万偏好对，DPO + Online Merging Optimizer

Qwen2.5 的 RL 分两段：离线 RL 和在线 RL。离线 RL 负责“有标准答案、但奖励模型不好评”的任务，报告点名的四个领域是数学、代码、指令遵循、逻辑推理。

流程不复杂：

1. 复用 SFT 阶段的执行反馈、答案匹配等质量检查管线；
2. 用 SFT 模型对新 query 重新采样回答；
3. 通过质量检查的回答作为正例，没通过的作为负例；
4. 加上人工与自动审核，保证训练信号“可学且可靠”；
5. 用 DPO 训练，约 150,000 对偏好数据，1 个 epoch，学习率 7×10⁻⁷，优化器是 Online Merging Optimizer。

DPO 的直觉是：不单独训练奖励模型，直接用手里的正负例对，把模型对正例的相对概率拉高、对负例的相对概率压低，同时用一个参考模型约束不要跑太远。它比 PPO 链路短，适合“正负例已经很清楚”的客观题场景。

这里用的优化器不是普通 AdamW，而是 Online Merging Optimizer（OMO）。论文只给了一个名字和引用（Lu et al. 2024a），没有展开。那篇论文的标题是“Online Merging Optimizers for Boosting Rewards and Mitigating Tax in Alignment”，核心目标是缓解对齐税：在提升奖励的同时，别把基座/SFT 的能力丢太多。Qwen2.5 在离线 DPO 阶段用它，说明团队不只关心“偏好分涨没涨”，也关心“通用能力掉没掉”。

这一节的边界很清楚：150K 对偏好数据，相比 1M SFT 只是一个小阶段；它修的是“会做但做得不够稳”的题，不是“不会做”的题。报告没有给正负例的比例、每个领域的对数、拒绝采样的温度，也没有给 DPO 的 β、label smoothing 等细节。

## 08 | 在线 RL：GRPO、奖励模型与六个维度

在线 RL 负责“奖励模型能察觉的细微质量差异”。报告列了六个标注维度：

| 维度 | 要求 |
|---|---|
| Truthfulness | 回答必须基于事实与给定上下文，不编造 |
| Helpfulness | 真正解决用户问题，积极、相关、有教育意义 |
| Conciseness | 简洁，不啰嗦，不堆细节 |
| Relevance | 每一部分都紧扣 query、对话历史和助手上下文 |
| Harmlessness | 避免违法、不道德、有害内容 |
| Debiasing | 不因性别、种族、国籍、政治等产生偏见 |

奖励模型的训练数据来自两部分：公开开源数据，以及一个更复杂的私有 query 集。回答来自 Qwen 模型在不同训练阶段的 checkpoint（SFT、DPO、RL），并在不同温度下采样，以增加多样性；偏好对由人工和自动标注共同产生，DPO 阶段的数据也并入。这样做的目的是让奖励模型见过“同一 query 的不同质量回答”，而不是只见过一个模型的输出。

在线 RL 用 GRPO（Group Relative Policy Optimization）。关键设置：

| 项目 | 设置 |
|---|---|
| 算法 | GRPO |
| 每个 query 采样数 | 8 条回答 |
| query 排序 | 按奖励模型打分的方差从高到低，优先学“分歧大”的 query |
| 全局 batch | 2,048 |
| 每个 episode | 2,048 个样本（一对 query + response 算一个样本） |
| 奖励模型 query 集 | 与 RL 训练同一套 |

GRPO 和 PPO 的区别是：PPO 需要一个 value model 估计基线，GRPO 用同一 query 的一组回答的相对分数做基线，省掉 value model。每个 query 采 8 条，正好构成一个 group；组内归一化后算优势，再更新策略。报告没有给 KL 系数、clip 范围、奖励归一化方式，也没有给 GRPO 与 DPO 的消融对比。

### 奖励模型评测：高分不等于 RL 后更强

Qwen2.5 用四套基准评奖励模型：RewardBench、RMB、PPE，以及内部的中文人类偏好集 Human-Preference-Chinese。结果：

列：Qwen2.5-RM-72B、Nemotron-4-340B-Reward、Llama-3.1-Nemotron-70B-Reward、Athene-RM-70B。

| 基准 | Qwen-RM | Nemotron | Llama | Athene |
|---|---|---|---|---|
| RewardBench Score | 91.59 | 92.00 | 94.10 | 88.32 |
| RMB Overall | 68.71 | 59.83 | 64.57 | 73.98 |
| PPE Objective-Avg | 69.85 | 60.64 | 63.62 | 69.09 |
| Human-Preference-Chinese | 61.27 | 50.46 | 59.95 | 61.11 |

Qwen2.5-RM-72B 在 PPE 和中文偏好上排第一，在 RMB 上排第二（低于 Athene-RM-70B），在 RewardBench 上低于 Nemotron 系列。这个结果本身不奇怪；更重要的是报告接下来的两句话：

- 在单一基准上过度优化，可能触发 Goodhart 定律：一个基准涨了，其他基准掉，下游对齐也受影响；
- **当前的奖励模型评测基准，不能准确预测它指导训练出的 RL 模型表现。** RM 基准分高，不代表 RL 后的模型更强。

第二句是这份报告里最值得记住的“反 benchmark”结论。它意味着：不要用 RewardBench 分数直接选奖励模型，更不要用 RM 分数代替下游评测。报告没有给“RM 分数 vs RL 后模型分数”的相关性数据，但这个提醒本身很有价值。

## 09 | 基座评测：72B 逼近 405B，但不是每一项都涨

基座评测覆盖通用、数学与科学、代码、多语言四组。先看 70B+：

列：Qwen2.5-72B、Llama-3-405B、Qwen2-72B、Qwen2.5-Plus。

| 基准 | 72B | 405B | Q2-72B | Plus |
|---|---|---|---|---|
| MMLU | 86.1 | 85.2 | 84.2 | 85.4 |
| MMLU-Pro | 58.1 | 61.6 | 55.7 | 64.0 |
| BBH | 86.3 | 85.9 | 82.4 | 85.8 |
| MATH | 62.1 | 53.8 | 50.9 | 64.4 |
| GSM8K | 91.5 | 89.0 | 89.0 | 93.0 |
| HumanEval | 59.1 | 61.0 | 64.6 | 59.1 |
| MBPP | 84.7 | 73.0 | 76.9 | 79.7 |
| GPQA | 45.9 | - | 37.4 | 43.9 |

读法：

- 72B 基座在 MMLU、BBH、MATH、GSM8K、MBPP 上超过或持平 405B；在 MMLU-Pro 和 HumanEval 上落后。说“逼近 405B”可以，说“全面超过”不行。
- 72B 相比 Qwen2-72B，绝大多数指标上涨：MMLU 84.2→86.1，MATH 50.9→62.1，GSM8K 89.0→91.5，MBPP 76.9→84.7。但 HumanEval 从 64.6 掉到 59.1，HumanEval+ 从 56.1 掉到 51.2。这是这份报告里最明显的“倒退项”，论文没有解释。可能和代码数据配比、基座训练目标、评测波动有关，但不能假设“新一代每一项都更好”。
- Plus 的 MMLU-Pro 64.0，比 72B 的 58.1 高 5.9；但 MMLU 85.4 低于 72B 的 86.1。MoE 不是全面更强，而是某些任务更划算。

14B–32B 段：

列：Qwen2.5-32B、Qwen2.5-14B、Qwen2.5-Turbo、Qwen2-57B-A14B。

| 基准 | 32B | 14B | Turbo | Q2-57B |
|---|---|---|---|---|
| MMLU | 83.3 | 79.7 | 79.5 | 76.5 |
| MMLU-Pro | 55.1 | 51.2 | 55.6 | 52.8 |
| MATH | 57.7 | 55.6 | 55.6 | 49.1 |
| GSM8K | 92.9 | 90.2 | 88.3 | 85.3 |
| HumanEval | 58.5 | 56.7 | 57.3 | 53.0 |
| MBPP | 84.5 | 76.7 | 76.2 | 70.9 |

32B 是这代最亮眼的中间档：MMLU 83.3，已经接近 72B 的 86.1；MATH 57.7、MBPP 84.5，明显强于 Qwen2-57B-A14B。14B 的 MMLU 79.7，超过 Gemma2-27B 的 75.2 和 Yi-1.5-34B 的 77.2。Turbo 的 MMLU-Pro 55.6，甚至高于 32B 的 55.1，但 MMLU 79.5 低于 32B；MoE 的“总参数大、激活参数小”在这里体现得很明显。

7B 段：

列：Qwen2.5-7B、Qwen2-7B、Gemma2-9B、Llama3-8B。

| 基准 | 7B | Q2-7B | Gemma | Llama3 |
|---|---|---|---|---|
| MMLU | 74.2 | 70.3 | 71.3 | 66.6 |
| MMLU-Pro | 45.0 | 40.1 | 44.7 | 35.4 |
| MATH | 49.8 | 43.5 | 37.7 | 20.5 |
| GSM8K | 85.4 | 80.2 | 70.7 | 55.3 |
| HumanEval | 57.9 | 51.2 | 37.8 | 33.5 |
| MBPP | 74.9 | 64.2 | 62.2 | 53.9 |

Qwen2.5-7B 的非嵌入参数只有 6.5B，Gemma2-9B 是 8.2B，但 7B 在数学和代码上大幅领先。这不是“参数效率”一句话能解释的，背后是数学/代码数据、合成数据和后训练的共同作用。

小模型段：

列：Qwen2.5-0.5B、Qwen2.5-1.5B、Qwen2.5-3B、Gemma2-2.6B。

| 基准 | 0.5B | 1.5B | 3B | Gemma |
|---|---|---|---|---|
| MMLU | 47.5 | 60.9 | 65.6 | 52.2 |
| MMLU-Pro | 15.7 | 28.5 | 34.6 | 23.0 |
| MATH | 19.5 | 35.0 | 42.6 | 18.3 |
| GSM8K | 41.6 | 68.5 | 79.1 | 30.3 |
| HumanEval | 30.5 | 37.2 | 42.1 | 19.5 |
| MBPP | 39.3 | 60.2 | 57.1 | 42.1 |

3B 的 MMLU 65.6，明显高于 Gemma2-2.6B 的 52.2；1.5B 的 MMLU 60.9，也高于 Qwen2-1.5B 的 55.9。0.5B 在 MATH 和 HumanEval 上超过 Gemma2-2.6B（19.5 对 18.3、30.5 对 19.5），但 MBPP 仍低（39.3 对 42.1），MMLU 也低于 50。小模型的进步是真实的，但不要拿 0.5B 去做需要多步推理的任务。

这一节的口径提醒：基座分数和 Instruct 分数不能混；MMLU 是 5-shot、BBH 3-shot、HumanEval 0-shot、MATH 4-shot；不同模型的分数来自各家报告，不是同一套 harness 重跑。跨表比较时，先看 shot 和评测框架。

## 10 | Instruct 评测：72B 与 405B 互有胜负，7B 的 IFEval 仍是短板

Instruct 评测先看 70B+：

列：Qwen2.5-72B、Llama-3.1-405B、Llama-3.1-70B、Qwen2-72B、Qwen2.5-Plus。

| 基准 | 72B | 405B | 70B | Q2 | Plus |
|---|---|---|---|---|---|
| MMLU-Pro | 71.1 | 73.3 | 66.4 | 64.4 | 72.5 |
| MMLU-redux | 86.8 | 86.2 | 83.0 | 81.6 | 86.3 |
| LiveBench | 52.3 | 53.2 | 46.6 | 41.5 | 54.6 |
| GPQA | 49.0 | 51.1 | 46.7 | 42.4 | 49.7 |
| MATH | 83.1 | 73.8 | 68.0 | 69.0 | 84.7 |
| GSM8K | 95.8 | 96.8 | 95.1 | 93.2 | 96.0 |
| HumanEval | 86.6 | 89.0 | 80.5 | 86.0 | 87.8 |
| MBPP | 88.2 | 84.5 | 84.2 | 80.2 | 85.5 |
| MultiPL-E | 75.1 | 73.5 | 68.2 | 69.2 | 77.0 |
| LiveCodeBench | 55.5 | 41.6 | 32.1 | 32.2 | 51.4 |
| IFEval | 84.1 | 86.0 | 83.6 | 77.6 | 86.3 |
| Arena-Hard | 81.2 | 69.3 | 55.7 | 48.1 | 81.4 |
| MT-Bench | 9.35 | 9.08 | 8.79 | 9.12 | 9.30 |

逐项数，72B 在 13 项里赢 7 项：MMLU-redux、MATH、MBPP、MultiPL-E、LiveCodeBench、Arena-Hard、MT-Bench；输 6 项：MMLU-Pro、LiveBench、GPQA、GSM8K、HumanEval、IFEval。所以准确说法是“与 405B 互有胜负、整体竞争”，不是“超过 405B”。

对 Llama-3.1-70B，72B 是 13 项全胜；对 Qwen2-72B，13 项全面提升（MT-Bench 也从 9.12 升到 9.35）。Plus 在 13 项里 9 项超过 72B：MMLU-Pro、LiveBench、GPQA、MATH、GSM8K、HumanEval、MultiPL-E、IFEval、Arena-Hard。

14B–32B 段：

列：Qwen2.5-32B、Qwen2.5-14B、Qwen2.5-Turbo、GPT-4o-mini、Gemma2-27B。

| 基准 | 32B | 14B | Turbo | 4o | Gem2 |
|---|---|---|---|---|---|
| MMLU-Pro | 69.0 | 63.7 | 64.5 | 63.1 | 55.5 |
| MMLU-redux | 83.9 | 80.0 | 81.7 | 81.5 | 75.7 |
| GPQA | 49.5 | 45.5 | 42.3 | 40.2 | 38.4 |
| MATH | 83.1 | 80.0 | 81.1 | 70.2 | 54.4 |
| GSM8K | 95.9 | 94.8 | 93.8 | 93.2 | 90.4 |
| HumanEval | 88.4 | 83.5 | 86.6 | 88.4 | 78.7 |
| MBPP | 84.0 | 82.0 | 82.8 | 85.7 | 81.0 |
| MultiPL-E | 75.4 | 72.8 | 73.7 | 75.0 | 67.4 |
| LiveCodeBench | 51.2 | 42.6 | 37.8 | 40.7 | - |
| IFEval | 79.5 | 81.0 | 76.3 | 80.4 | 77.1 |
| Arena-Hard | 74.5 | 68.3 | 67.1 | 74.9 | 57.5 |
| MT-Bench | 9.20 | 8.88 | 8.81 | - | 9.10 |

32B 在多数任务上强于同量级；14B 与 GPT-4o-mini 互有胜负：MMLU-Pro、MATH、GSM8K、GPQA、LiveCodeBench 更高，HumanEval、MBPP、MultiPL-E、Arena-Hard 更低，IFEval 略高（81.0 对 80.4）。论文说 14B“rivaling”GPT-4o-mini，这个措辞是准确的，不是“超过”。

论文还说 Turbo 在 10 项里 8 项超过 14B。但按 Table 7 的 13 项逐项数，Turbo 只在 6 项上高于 14B：MMLU-Pro、MMLU-redux、MATH、HumanEval、MBPP、MultiPL-E。无论取 13 项还是取其中 10 项，都数不出 8 项。这是一个正文与表格对不上的地方，引用时以表格为准。

7B 段：

列：Qwen2.5-7B、Qwen2-7B、Gemma2-9B、Llama3.1-8B。

| 基准 | 7B | Q2-7B | Gemma | Llama |
|---|---|---|---|---|
| MMLU-Pro | 56.3 | 44.1 | 52.1 | 48.3 |
| MMLU-redux | 75.4 | 67.3 | 72.8 | 67.2 |
| MATH | 75.5 | 52.9 | 44.3 | 51.9 |
| GSM8K | 91.6 | 85.7 | 76.7 | 84.5 |
| HumanEval | 84.8 | 79.9 | 68.9 | 72.6 |
| MBPP | 79.2 | 67.2 | 74.9 | 69.6 |
| IFEval | 71.2 | 54.7 | 70.1 | 75.9 |
| Arena-Hard | 52.0 | 25.0 | 41.6 | 27.8 |
| MT-Bench | 8.75 | 8.26 | 8.49 | 8.23 |

Qwen2.5-7B 对 Gemma2-9B、Llama3.1-8B 几乎全胜，唯一明显落后的是 IFEval：71.2，低于 Llama3.1-8B 的 75.9。但相比 Qwen2-7B 的 54.7，已经提升 16.5 分。论文说“除 IFEval 外全面超过”，这里的“except”主要是对 Llama3.1-8B 说的；对 Gemma2-9B，IFEval 71.2 还高于 70.1。

小模型段：

列：Qwen2.5-3B、Phi3.5-Mini 3.6B、MiniCPM3-4B、Qwen2.5-1.5B、Qwen2.5-0.5B。

| 基准 | 3B | Phi3.5 | MiniCPM3 | 1.5B | 0.5B |
|---|---|---|---|---|---|
| MMLU-Pro | 43.7 | 47.5 | 43.0 | 32.4 | 15.0 |
| MMLU-redux | 64.4 | 67.7 | 59.9 | 50.7 | 24.1 |
| MATH | 65.9 | 48.5 | 46.6 | 55.2 | 34.4 |
| GSM8K | 86.7 | 86.2 | 81.1 | 73.2 | 49.6 |
| HumanEval | 74.4 | 72.6 | 74.4 | 61.6 | 35.4 |
| IFEval | 58.2 | 52.1 | 68.4 | 42.5 | 27.9 |

3B 的数学和代码很强，但 MMLU-Pro、MMLU-redux 不如 Phi3.5-Mini，IFEval 也不如 MiniCPM3-4B（58.2 对 68.4）。所以“3B 越级打 4B”要分任务说：数学/代码可以，通用知识与严格指令遵循不行。

1.5B 和 0.5B 相比 Qwen2 同尺寸提升很大：MATH 25.3→55.2、HumanEval 42.1→61.6（1.5B）；MATH 13.9→34.4、IFEval 14.6→27.9（0.5B）。但小模型的绝对能力仍有限，IFEval 27.9 意味着 0.5B 在复杂指令上很容易漏项。

## 11 | 自建中英文评测：中文更强，英文仍不是第一梯队

开放 benchmark 之外，Qwen2.5 还用内部基准评了英文和中文，维度是 IF、Knowledge、Comprehension、Coding、Math、Reasoning。这些基准不公开，只能做报告内横向比较。

英文：

行：Qwen2.5-72B、Llama-3.1-405B、GPT-4o-2024-11-20、Claude 3.5 Sonnet、Qwen2.5-Plus；列是六个能力维度。

| 模型 | IF | 知识 | 理解 | 代码 | 数学 | 推理 |
|---|---|---|---|---|---|---|
| 72B | 82.65 | 66.09 | 74.43 | 60.41 | 59.73 | 65.90 |
| 405B | 83.33 | 67.10 | 75.55 | 58.14 | 47.09 | 64.74 |
| GPT-4o | 80.06 | 65.25 | 79.07 | 60.19 | 49.74 | 67.07 |
| Claude | 84.22 | 74.61 | 79.02 | 67.17 | 48.67 | 70.20 |
| Plus | 83.18 | 68.41 | 79.35 | 59.58 | 62.52 | 66.92 |

对比 405B：72B 在 Coding、Math、Reasoning 上领先；在 IF、Knowledge、Comprehension 上落后。报告正文写“除指令遵循外，所有指标都追平或超过 405B”，但 Table 11 里 Knowledge 66.09 小于 67.10，Comprehension 74.43 小于 75.55。更准确的说法是“六项里三项领先、三项接近或落后”。

对比 GPT-4o：72B 在 IF、Knowledge、Coding、Math 上领先，在 Comprehension、Reasoning 上落后。对比 Claude 3.5 Sonnet：72B 只在 Math 上领先，Knowledge 差 8.5 分、Coding 差 6.8 分、Reasoning 差 4.3 分。英文内部基准说明，72B 不是“全面第一梯队”，而是“数学强、知识与推理仍有差距”。

中文：

行：Qwen2.5-72B、GPT-4o-2024-11-20、Claude 3.5 Sonnet、Llama-3.1-405B、Qwen2.5-Plus。

| 模型 | IF | 知识 | 理解 | 代码 | 数学 | 推理 |
|---|---|---|---|---|---|---|
| 72B | 37.22 | 75.86 | 78.85 | 56.71 | 68.39 | 63.02 |
| GPT-4o | 42.71 | 71.29 | 83.04 | 62.39 | 66.04 | 62.04 |
| Claude | 49.25 | 72.09 | 82.16 | 66.00 | 63.71 | 66.60 |
| 405B | 30.39 | 63.79 | 72.27 | 60.73 | 46.05 | 55.88 |
| Plus | 46.15 | 72.07 | 82.64 | 58.48 | 69.96 | 62.98 |

中文里，72B 在 Knowledge、Math、Reasoning 上超过 GPT-4o，在 IF、Comprehension、Coding 上落后；对比 Claude，只在 Knowledge、Math 上领先，IF 差 12 分、Coding 差 9.3 分。Plus 把 IF 拉到 46.15，接近 GPT-4o 的 42.71，但仍低于 Claude 的 49.25；Comprehension 82.64 略高于 Claude 的 82.16，Math 69.96 最高。

这组数字说明两件事：

- 中文能力确实是 Qwen2.5 的强项，尤其是知识、数学、推理；但“中文第一”不成立，Claude 在指令遵循、理解、代码上仍更强；
- 英文能力不是第一梯队，尤其是知识、理解、推理；72B 的优势集中在数学和代码。

口径提醒：内部基准不公开，题目分布、评分方式、是否人工复核都不清楚；这些分数不能和 MMLU、MT-Bench 等开放基准直接比，也不能用来证明“全面超过 GPT-4o / Claude”。

## 12 | 多语言、奖励模型与长上下文

### 多语言：72B 在 9 项里 7 项第一

70B+ 多语言评测：

列：Qwen2.5-72B、Qwen2.5-32B、Llama3.1-70B、Mistral-Large、GPT-4o-mini。

| 基准 | 72B | 32B | Llama | Mist. | 4o |
|---|---|---|---|---|---|
| IFEval multilingual | 86.98 | 82.68 | 80.47 | 82.69 | 85.03 |
| AMMLU（阿拉伯） | 72.44 | 70.44 | 70.08 | 69.24 | 69.73 |
| JMMLU（日文） | 80.56 | 76.55 | 73.89 | 75.77 | 73.74 |
| KMMLU（韩文） | 61.96 | 60.75 | 53.23 | 56.42 | 56.77 |
| IndoMMLU（印尼） | 69.25 | 66.42 | 67.50 | 63.21 | 67.75 |
| TurkishMMLU | 76.12 | 72.41 | 66.89 | 64.78 | 71.19 |
| okapi MMLU（翻译） | 79.97 | 77.16 | 76.49 | 78.37 | 73.44 |
| MGSM8K | 88.16 | 87.15 | 73.31 | 89.01 | 87.36 |
| BLEnD（文化） | 32.48 | 27.88 | 30.49 | 33.47 | 35.91 |

72B 在 9 项里 7 项第一；MGSM8K 输给 Mistral-Large（89.01 对 88.16），BLEnD 输给 GPT-4o-mini（35.91）和 Mistral-Large（33.47）。文化细微差异仍是弱项，报告自己也说“relative to Qwen2 有提升，但仍有 refinements 空间”。

7B–14B 段：

列：Qwen2.5-7B、Qwen2.5-14B、Gemma2-9B、Llama3.1-8B。

| 基准 | 7B | 14B | Gemma | Llama |
|---|---|---|---|---|
| IFEval multilingual | 74.87 | 77.08 | 77.47 | 60.68 |
| AMMLU | 59.78 | 66.81 | 60.26 | 54.28 |
| JMMLU | 61.88 | 72.78 | 64.59 | 53.26 |
| KMMLU | 46.59 | 59.71 | 46.24 | 42.28 |
| MGSM8K | 66.11 | 82.27 | 78.37 | 66.05 |
| BLEnD | 23.66 | 26.99 | 28.31 | 19.47 |

14B 在多语言上很强；7B 的 IFEval 74.87 略低于 Gemma2-9B 的 77.47，BLEnD 23.66 也低于 Gemma2-9B 的 28.31。多语言不是“尺寸大就通吃”，文化和语言覆盖需要专门数据。

报告没有说“支持 29 种语言”；这是官方博客的宣传口径。报告只给了上述基准覆盖的语言，读者不要把“评测覆盖”当成“全部支持”。

### 奖励模型：四套基准，结论比分数重要

奖励模型的结果在第 08 节已经展开。这里补一个口径：Qwen2.5-RM-72B 在 RewardBench 91.59，低于 Nemotron-4-340B 的 92.00 和 Llama-3.1-Nemotron-70B 的 94.10；但在 PPE 和中文偏好上第一，在 RMB 上第二。单看 RewardBench 会得出“不如 Nemotron”的结论，单看 PPE 会得出“最好”的结论；报告的建议是四套一起看，并且最终看 RL 后的模型，而不是 RM 分数。

### 长上下文：32K 以内不变，超过 32K 差距拉开

RULER：

w/o = 去掉 DCA + YARN；其余为 Qwen2.5 对应尺寸。

| 模型 | 4K | 32K | 64K | 128K | 平均 |
|---|---|---|---|---|---|
| 7B | 96.7 | 89.4 | 82.3 | 55.1 | 85.4 |
| 7B w/o | 96.7 | 89.4 | 74.5 | 31.4 | 80.1 |
| 14B | 97.7 | 93.4 | 86.7 | 78.1 | 91.4 |
| 14B w/o | 97.7 | 93.4 | 82.3 | 53.0 | 86.5 |
| 32B | 96.9 | 95.5 | 90.3 | 82.0 | 92.9 |
| 32B w/o | 96.9 | 95.5 | 85.3 | 57.7 | 88.0 |
| 72B | 97.7 | 96.5 | 93.0 | 88.4 | 95.1 |
| 72B w/o | 97.7 | 96.5 | 88.5 | 67.0 | 90.8 |
| Turbo | 97.5 | 94.8 | 90.8 | 84.5 | 93.1 |

LV-Eval 与 LongBench-Chat：

w/o = 去掉 DCA + YARN；LB-C = LongBench-Chat。

| 模型 | 32K | 64K | 128K | 256K | LB-C |
|---|---|---|---|---|---|
| 7B | 49.7 | 48.0 | 41.1 | 36.9 | 7.42 |
| 7B w/o | 49.7 | 33.1 | 13.6 | 0.5 | - |
| 14B | 50.8 | 46.8 | 43.6 | 39.4 | 8.04 |
| 14B w/o | 50.8 | 37.0 | 18.4 | 0.8 | - |
| 32B | 53.6 | 48.8 | 45.3 | 41.0 | 8.70 |
| 32B w/o | 53.6 | 40.1 | 20.5 | 0.7 | - |
| 72B | 57.5 | 53.9 | 50.9 | 45.2 | 8.72 |
| 72B w/o | 57.5 | 47.4 | 27.0 | 2.4 | - |
| Turbo | 50.0 | 45.4 | 43.9 | 38.0 | 8.34 |

读法：

- 32K 以内，加不加 YARN + DCA 完全一样；这说明外推技术不改变训练长度内的行为。
- 超过 32K，差距迅速拉开。72B 在 128K 的 RULER 是 88.4，去掉外推只有 67.0；LV-Eval 128K 是 50.9 对 27.0，256K 是 45.2 对 2.4。外推不是“锦上添花”，是 128K 可用的前提。
- 7B 在 128K 的 RULER 只有 55.1，明显弱于 32B 的 82.0 和 72B 的 88.4。小模型的长上下文能力不能只看“支持 128K”，要看每个长度上的分数。
- Turbo 在 1M passkey retrieval 上做到 100% 准确率；稀疏注意力基于 Minference，1M 序列下注意力计算量降低 12.5 倍，TTFT 加速 3.2–4.3 倍。Figure 3 的标注里还有 5.6 倍、4 倍等更高的数字，正文给的是 3.2–4.3 倍，引用时以正文为准。

长上下文评测的口径提醒：RULER 是合成检索任务，LV-Eval 用的是 keyword recall，passkey retrieval 只考“从长文里找指定信息”，都不等于“长文推理”。1M passkey 100% 不能推出“1M 上下文里能做强推理”。报告也没有给 1M 下的多跳推理、长文摘要、代码库理解结果。

![能力地图](images/fig04-benchmark.png)

*图 4：72B-Instruct 与 405B 在六项基准上互有胜负；长上下文从 32K 到 128K 的收益主要来自 YARN + DCA，而不是更大参数。*

## 13 | 讨论：Qwen2.5 做对了什么，报告没说什么

### 五个贡献

第一，**数据规模和质量的同步提升**。7T 到 18T 不是简单加量：Qwen2-Instruct 过滤、Qwen2.5-Math/Coder 反哺、双奖励模型过滤合成数据、降采样娱乐/升采样科技学术，四条改造分别对应“质、专、缺、偏”。这是 Qwen2.5 相比 Qwen2 最大的变化。

第二，**超参数 scaling law**。用 44M–14B 稠密模型和 44M–1B 激活参数的 MoE 模型，拟合 batch size 与学习率随模型/数据规模的变化，再把结论用到 18T 大训练和 Turbo/Plus 的 MoE 配置上。这一节没有漂亮的结果表，但对训练成本控制很实用。

第三，**百万级 SFT + 两段 RL**。SFT 补长文、数学、代码、指令遵循、结构化数据、逻辑推理、跨语言、系统提示、响应过滤九个方向；离线 DPO 修客观题，在线 GRPO 调偏好。这个组合比 Qwen2 的“SFT + 离线/在线 DPO”更细，尤其是 GRPO 的引入。

第四，**尺寸覆盖**。3B、14B、32B 回归，开放权重从 0.5B 到 72B 全稠密；MoE 转为 Turbo/Plus 两个 API。对用户来说，选择变多了：端侧有 0.5B/1.5B/3B，单卡有 7B，私有化有 14B/32B，旗舰有 72B，云端有 1M 上下文的 Turbo。

第五，**上下文与工具**。开放模型 128K，Turbo 1M；生成长度 2K→8K；控制 token 3→22，其中 2 个给工具调用；结构化输入输出（表格、JSON）和工具使用都做了专门优化。这些是“可用性”层面的改进，不是 benchmark 分数能完全体现的。

### 八个空白与口径

| 问题 | 报告的说法 | 读者要注意 |
|---|---|---|
| 参数量 | 只给层数、Q/KV heads | 没有 hidden size、FFN 维度；7B 非嵌入参数 6.5B |
| 数据配比 | 说降采样/升采样 | 没有比例、token 数、去重、唯一 token 数 |
| 算力 | 没有 | 没有 GPU 数、训练时长、总算力、成本 |
| MoE | 只给 Turbo/Plus 名字 | 专家数、激活参数、路由、共享专家都没给 |
| 安全 | 没有独立章节 | 只有 RM 的 harmlessness 维度；没有红队结果 |
| 污染 | 只给 LCS 13-gram 方法 | 没有污染率表，也没有逐 benchmark 的污染分析 |
| 局限 | 没有 | 没有 limitations 章节，失败案例也没展开 |
| 口径 | 多处正文与表格不一致 | 5 倍/6 倍、8/10、all metrics except IF、HumanEval 倒退 |

几个具体的“正文 vs 表格”例子：

- **405B 的倍数**：摘要说“约 5 倍大”，结论说“小六倍”；405/72=5.625。引用写“约 5.6 倍”最稳。
- **Turbo 的 8/10**：正文说 Turbo 在 10 项里 8 项超过 14B；Table 7 的 13 项里只赢 6 项。以表格为准。
- **英文内部基准**：正文说 72B 除指令遵循外“全部追平或超过 405B”；Table 11 里 Knowledge 和 Comprehension 都低于 405B。准确说法是“三项领先、三项接近或落后”。
- **基座 HumanEval 倒退**：Qwen2-72B 64.6 → Qwen2.5-72B 59.1，HumanEval+ 56.1→51.2；报告没有解释。不要假设新一代每个数字都更高。
- **1M 只属于 Turbo**：开放模型最高 128K；Turbo 的 1M 是 API 能力，不是开放权重能力。
- **小模型上下文**：Table 1 给 0.5B/1.5B/3B 标 32K；第 3.3 节“其他模型到 131,072”是笼统说法，不能覆盖小模型。
- **许可**：3B 是 Qwen Research，72B 是 Qwen；不是全系 Apache 2.0。

### 这份报告适合怎么读

如果你要选型，先看第 01 节的尺寸表和许可，再看第 09/10 节的基座/Instruct 分数，最后看第 12 节的长上下文。不要只看摘要里的“18T”和“1M”。

如果你要复现，报告的可用信息有限：没有数据配比、没有算力、没有 MoE 结构、没有 RL 超参。它能告诉你“往哪个方向做”，不能告诉你“每一步怎么做”。

如果你要做研究，最有价值的两节是第 04 节的超参数 scaling law 和第 08 节的奖励模型评测反思。前者是工程方法，后者是对“benchmark 分数等于模型能力”的直接质疑。

## 14 | 一句话总结

Qwen2.5 是一份“生产线报告”，不是“科学发现报告”。它的进步来自三件事：**更多更好的数据（18T）、更细更长的后训练（1M SFT + DPO + GRPO）、更完整的尺寸与上下文覆盖（0.5B–72B、128K/1M）**；Transformer 架构本身没有变。

对用户来说，选型可以这样记：

- 端侧：0.5B / 1.5B / 3B，优先看数学、代码和指令遵循的绝对分数，不要只看 MMLU；
- 单卡：7B，16GB 显存 BF16 可跑，是开源社区的甜点；
- 私有化：14B / 32B，32B 是这代性价比最高的中间档；
- 旗舰：72B，和 Llama-3.1-405B 互有胜负，不是全面超越；
- 云端长上下文：Turbo，1M 上下文，但只通过 API；
- 高性价比 API：Plus，MMLU-Pro 64.0，9/13 项超 72B。

对 Qwen 系列来说，Qwen2.5 是 Qwen2 与 Qwen3 之间的桥：Qwen2 把数据做到 7T、把 DPO 跑通；Qwen2.5 把数据做到 18T、把 SFT 做到百万级、把 GRPO 和 1M 上下文引入；Qwen3 再走到 36T、双模式推理和更强到弱蒸馏。读懂 Qwen2.5，就能看懂后面那一步为什么发生。

报告结尾给了三条未来方向：继续扩数据、做多模态统一框架、用推理时 compute scaling 提升推理能力。Qwen2.5 本身不是推理模型，这条线后来由 QwQ 和 Qwen3 接走；Qwen2.5-Math、Qwen2.5-Coder 也是基于这个基座的专用模型，不在本报告的训练细节里。

如果只记一句话：

**Qwen2.5 的进步主要来自数据和后训练，而不是新的 Transformer；它把“开源模型”做成了“可用的产品线”，但也把“配方不透明”留给了读者。**

## 参考文献

1. Qwen Team. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
2. Yang et al. Qwen2 Technical Report. arXiv:2407.10671, 2024.
3. Bai et al. Qwen Technical Report. arXiv:2309.16609, 2023.
4. Dubey et al. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
5. Vaswani et al. Attention Is All You Need. NeurIPS, 2017.
6. Radford et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
7. Brown et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
8. Ouyang et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
9. Rafailov et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS, 2023.
10. Shao et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
11. Ainslie et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP, 2023.
12. Su et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. Neurocomputing, 2024.
13. Su. The Magical Effect of the Bias Term: RoPE + Bias = Better Length Extrapolation. 2023.
14. Zhang & Sennrich. Root Mean Square Layer Normalization. NeurIPS, 2019.
15. Dauphin et al. Language Modeling with Gated Convolutional Networks. ICML, 2017.
16. Shazeer. GLU Variants Improve Transformer. arXiv:2002.05202, 2020.
17. Hoffmann et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
18. Kaplan et al. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
19. Xiong et al. Effective Long-Context Scaling of Foundation Models. arXiv:2309.16039, 2023.
20. Peng et al. YARN: Efficient Context Window Extension of Large Language Models. arXiv:2309.00071, 2023.
21. An et al. Dual Chunk Attention. arXiv:2402.17463, 2024.
22. Hsieh et al. RULER: What's the Real Context Size of Your Long-Context Language Models? arXiv:2404.06654, 2024.
23. Yuan et al. LV-Eval: A Balanced Long-Context Benchmark with 5 Length Levels. 2024.
24. Bai et al. LongBench-Chat. 2024.
25. Jiang et al. MInference: Accelerating Pre-filling for Long-Context LLMs via Dynamic Sparse Attention. 2024.
26. Lambert et al. RewardBench: Evaluating Reward Models for Language Modeling. arXiv:2403.13787, 2024.
27. Zhou et al. RMB: Comprehensively Benchmarking Reward Models in LLM Alignment. arXiv:2410.09893, 2024.
28. Frick et al. How to Evaluate Reward Models for RLHF. arXiv:2410.14872, 2024.
29. Myung et al. BLEnD: A Benchmark for Cultural Nuances. 2024.
30. Zhang et al. P-MMEval: A Parallel Multilingual Multitask Benchmark. arXiv:2411.09116, 2024.
31. Yang et al. Qwen2.5-Math Technical Report. arXiv:2409.12122, 2024.
32. Hui et al. Qwen2.5-Coder Technical Report. arXiv:2409.12186, 2024.
33. Qwen Team. QwQ: Reflect Deeply on the Boundaries of the Unknown. 2024.
34. Gemma Team. Gemma 2: Improving Open Language Models at a Practical Size. arXiv:2408.00118, 2024.
35. Jiang et al. Mistral 7B. arXiv:2310.06825, 2023.
36. Jiang et al. Mixtral of Experts. arXiv:2401.04088, 2024.
37. Chen et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
38. Hendrycks et al. Measuring Massive Multitask Language Understanding. ICLR, 2021.
39. Hendrycks et al. Measuring Mathematical Problem Solving with the MATH Dataset. NeurIPS, 2021.
40. Cobbe et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
41. Austin et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
42. Liu et al. Is Your Code Generated by ChatGPT Really Correct? NeurIPS, 2023.
43. Cassano et al. MultiPL-E: A Scalable and Polyglot Approach to Benchmarking Neural Code Generation. IEEE TSE, 2023.
44. Jain et al. LiveCodeBench: Holistic and Contamination-Free Evaluation of LLMs for Code. 2024.
45. White et al. LiveBench: A Challenging, Contamination-Free LLM Benchmark. 2024.
46. Zhou et al. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
47. Zheng et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
48. Li et al. From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline. arXiv:2406.11939, 2024.
49. Lin et al. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL, 2022.
50. Sakaguchi et al. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. CACM, 2021.
51. Zellers et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
52. Clark et al. Think You Have Solved Question Answering? 2018.
53. Suzgun et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. ACL, 2023.
54. Rein et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
55. Chen et al. TheoremQA: A Theorem-Driven Question Answering Dataset. 2023.
56. Goyal et al. The Flores-101 Evaluation Benchmark for Low-Resource and Multilingual Machine Translation. TACL, 2022.
57. Bandarkar et al. The Belebele Benchmark. arXiv:2308.16884, 2023.
58. Koto et al. Large Language Models Only Pass Primary School Exams in Indonesia. EMNLP, 2023.
59. Wang et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. 2024.
60. Gema et al. Are We Done with MMLU? arXiv:2406.04127, 2024.

