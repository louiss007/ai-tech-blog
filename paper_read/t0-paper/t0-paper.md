# T0：多任务提示训练如何换来零样本泛化

> 逐节拆解 Sanh、Webson、Raffel、Bach 等 2021 年论文 Multitask Prompted Training Enables Zero-Shot Task Generalization
>
> 适合读者：想搞懂“指令微调为什么能让模型做没见过的任务”、又不想被排行榜带偏的人

GPT-3 让很多人相信：零样本能力是预训练“顺带学会”的。模型在海量文本上预测下一个词，文本里本来就混着问答、摘要、推理、翻译，于是它在预训练中隐式地做了多任务学习；参数足够大，这种能力就“涌现”出来。

T0 这篇论文要问一个更朴素的问题：如果把多任务学习从“隐式”改成“显式”，也就是把大量 NLP 数据集改写成“指令 + 输入 → 输出”的提示，再拿它们有监督地微调模型，能不能直接训练出零样本泛化？如果可以，它需要多大的模型？对提示的措辞有多敏感？

论文的答案可以压成三句话。第一，显式多任务提示训练确实能带来跨任务的零样本泛化：11B 的 T0 在 11 个留出数据集中的 9 个上追平或超过 175B 的 GPT-3，在 BIG-bench 的 14 个任务里 13 个有 T0 变体超过所有基线。第二，训练时每个数据集给的提示越多，留出任务的中位表现越好、方差越小；但增加数据集数量只稳定抬高均值，不一定降低方差。第三，这套方法对模型规模的要求比想象中低：3B 的 T0 也能比未做提示训练的 11B T5+LM 更好。

但它不是一篇“小模型打败大模型”的爽文。9/11 是和 GPT-3 单提示结果的对比，13/14 是和 BIG-bench 维护者提供的初步基线对比；论文真正受控的实验，是同一个基座、同一套提示、同一套评测下的消融。后面会反复回到三个账本：**泛化账、提示账、规模账**。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Multitask Prompted Training Enables Zero-Shot Task Generalization |
| 作者 | Victor Sanh、Albert Webson、Colin Raffel、Stephen H. Bach（共同一作）等 42 位作者 |
| 机构 | Hugging Face、Brown University、BigScience 协作组等 |
| 发表 | ICLR 2022；arXiv:2110.08207v3（2022-03-17），初版 2021-10 |
| 定位 | 用显式多任务提示训练，研究零样本“任务”泛化，而不只是留出数据集泛化 |
| 基座 | T5+LM（LM-adapted T5），主模型 11B（XXL），另有 3B（XL）消融 |
| 数据 | P3（Public Pool of Prompts）：本论文使用 62 个数据集、12 类任务；P3 当时共 2,073 个提示、177 个数据集 |
| 训练 | 多任务混合、有监督、输入输出都写成自然语言；主模型 T0 训练 39 个数据集 |
| 评测 | 11 个留出数据集（NLI、指代、句子补全、词义消歧）+ BIG-bench 14 个任务 |
| 主结果 | 9/11 留出数据集追平或超过 GPT-3（约小 16 倍）；13/14 BIG-bench 任务有变体超过所有基线（约小 6 倍） |
| 发布 | 模型与提示全部开源：bigscience-workshop/t-zero、promptsource、P3 |

把论文的结论压成一句话：

**在同一个 T5+LM 基座上，把大量 NLP 数据集改写成多样化的自然语言提示、做有监督多任务微调，可以显式地训练出跨任务的零样本泛化；提示的数量与多样性是这套方法的关键变量，而模型规模不是唯一门槛。**

先把八个容易混的概念摆清楚：

| 概念 | 含义 | 在这篇论文里 |
|---|---|---|
| 隐式多任务学习 | 预训练语料里天然混着多种任务，模型预测下一个词时“顺便”学会 | GPT-2/GPT-3 的假说；T0 要对照的对象 |
| 显式多任务学习 | 把多个任务放进同一次有监督训练 | 本文的方法；Caruana 1997 的老思路 |
| 任务（task） | 一组测试同一种 NLP 能力的数据集 | 本文按“格式”分 12 类，不按“技能”分 |
| 数据集（dataset） | 具体的标注数据 | 62 个；T0 训练 39 个 |
| 提示（prompt） | 把一条样本渲染成“输入文本 + 目标文本”的模板 | 每个数据集多个模板，措辞多样 |
| P3 | Public Pool of Prompts，公开提示池 | 2,073 个提示、177 个数据集 |
| 留出任务（held-out task） | 训练时完全没见过的任务类别 | NLI、指代、句子补全、词义消歧 |
| 排序分类（rank classification） | 对每个候选答案算对数似然，取最高者 | 多选题的零样本评测方式 |

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 隐式 vs 显式、两个研究问题、主结果 | 00–01 |
| §2 Related Work | 多任务、提示、FLAN 之前的路线 | 01、10 |
| §3 Measuring Generalization | 任务分类、留出哪四类、BIG-bench | 03 |
| §4 A Unified Prompt Format | PromptSource、P3、模板多样性 | 02 |
| §5 Experimental Setup | T0/T0+/T0++、训练细节、评测口径 | 03–04 |
| §6.1 Held-out Results | 11 个留出数据集、BIG-bench | 05–06 |
| §6.2 Prompt Robustness | p 消融、d 消融、GPT-3 对照 | 07–09 |
| §7 Discussion | 与 FLAN 的差异、HellaSwag、规模 | 10 |
| §8 Conclusion | 总结与发布 | 13 |
| Appendix B–F | 碳排、偏见、任务分类细节、污染分析、全量结果 | 04、12、15 |

## 01 | 问题：零样本泛化是“涌现”，还是“可以训练出来”

GPT-2 的论文提出一个影响很大的假说：语言模型在预训练中之所以能零样本做新任务，是因为预训练语料本身包含了大量隐式的任务演示。模型为了预测下一个词，被迫学会问答的格式、摘要的结构、推理的衔接。GPT-3 把这个假说推到 175B：只要模型足够大，提示措辞大致对，很多任务就能做。

但这个解释有两个缺口。第一，“隐式”到底有多隐式？互联网上本来就有大量问答列表、教程、百科，这些内容在预训练里就是显式的监督信号。第二，如果零样本能力主要来自规模，那么小模型是不是永远没机会？

T0 的选择是把变量挑明：不再依赖预训练语料里“碰巧有”的任务，而是人工收集一批有监督数据集，给每个数据集写多个自然语言提示，然后直接做多任务微调。这样一来，“多任务”不再是假说，而是训练目标本身。

论文提出两个研究问题：

| 问题 | 操作化 | 主要证据 |
|---|---|---|
| 多任务提示训练能否改善对留出任务的泛化？ | 训练时留出 4 类任务，评测 11 个数据集 | T0 在 9/11 上追平或超过 GPT-3；对 T5+LM 全部提升 |
| 训练更多提示能否提升对措辞的鲁棒性？ | 改变每个数据集的提示数 p、数据集数 d | p 增加稳定改善中位数与方差；d 增加只稳定改善中位数 |

这里有一个关键区分：**留出数据集**和**留出任务**不是一回事。此前很多多任务工作（UnifiedQA、CrossFit、MetaICL）是在一批数据集上训练，在另一批同类型数据集上测试；T0 要求的是训练时完全没见过“自然语言推理”这个任务类别，再到 NLI 数据集上零样本评测。这个要求更严，也更接近“任务泛化”的字面意思。

| 维度 | 隐式多任务（GPT-3 路线） | 显式多任务（T0 路线） |
|---|---|---|
| 任务来源 | 预训练语料中自然出现 | 人工收集并改写成提示 |
| 监督信号 | 下一个词 | 指令输入 → 目标输出 |
| 规模依赖 | 很强；论文认为是主因 | 较弱；3B 也能受益 |
| 提示敏感性 | 高；换措辞分数波动大 | 可训练得更稳；仍非完全稳健 |
| 可解释性 | 任务边界模糊 | 任务、数据集、模板都可枚举 |
| 主要风险 | 语料污染难排查 | 任务分类与模板质量由人决定 |

![隐式多任务与显式多任务](images/fig01-implicit-vs-explicit.png)

*图 1：两条路线。左边是 GPT-3 式的隐式多任务：预训练语料里混着任务，模型靠规模把能力“逼”出来；右边是 T0 式的显式多任务：把任务写成提示，有监督地训练。T0 的问题不是“哪个更强”，而是“显式训练能不能独立地产生零样本泛化”。*

## 02 | P3：把 62 个数据集写成提示

要把大量数据集变成统一的训练信号，先要解决“格式”问题。T0 用的是编码器—解码器架构：输入文本进编码器，解码器自回归生成目标文本。因此每个数据集都需要一对模板：

- **输入模板**：把原始样本的字段拼成一段自然语言；
- **目标模板**：把标签或答案渲染成一段自然语言；
- **元数据**：选项列表、评测指标、模板作者等。

以自然语言推理为例，原始样本有 `Premise`、`Hypothesis`、`Label` 三个字段。一个输入模板可以写成“如果 {Premise} 为真，那么 {Hypothesis} 也为真吗？”，目标模板用 `Choices[label]` 把 0/1/2 映射成 yes/maybe/no。换一个模板，同样的样本就变成完全不同的句子。

这套模板语言和配套的交互式编辑器叫 **PromptSource**。论文通过公开征集，让社区贡献提示：36 位贡献者、24 家机构、8 个国家参与。收集到的提示集合叫 **P3（Public Pool of Prompts）**。截至写作时，P3 有 2,073 个提示，覆盖 177 个数据集，平均每个数据集 11.7 个提示。

同一条样本可以渲染成完全不同的措辞。以 QQP（判断两个问题是否重复）为例，一个模板可以写成“问题一：{Question1}；问题二：{Question2}。这两个问题是否重复？”，目标输出“重复 / 不重复”；另一个模板可以写成“我是 Quora 的管理员，有两个帖子，一个问 {Question1}，另一个问 {Question2}。如果它们在问同一件事，我就可以合并。请问我能合并吗？”，目标输出同样的标签。语义相同，句长、语气、字段顺序都不同。T0 的训练目标不是让模型记住某一个模板，而是让它在这些变体之间提取“任务是什么”。这也是为什么后文的 p 消融把“提示数量”当作核心变量。

| P3 数字 | 值 | 说明 |
|---|---|---|
| 提示数 | 2,073 | 公开池的总量 |
| 数据集数 | 177 | 公开池的总量 |
| 平均提示/数据集 | 11.7 | 2,073 / 177 |
| 贡献者 | 36 人 | 来自 24 家机构、8 个国家 |
| 本论文使用数据集 | 62 个 | 经过英文、公开、无有害内容等筛选 |
| 本论文任务类别 | 12 类 | 按任务格式划分 |
| T0 实际训练数据集 | 39 个 | 其余用于留出或后续变体 |

论文对提示的约束很克制：必须语法正确、能被没有任务经验的英语母语者看懂；去掉需要显式计数或数字索引的提示，改成自然语言；鼓励正式与创意并存，鼓励不同的字段顺序。除此之外不规定“好提示”长什么样。原因很直接：当时还没有公认的“好提示”标准，而论文的目标恰恰是让模型对措辞鲁棒，所以训练时就要见到足够多样的措辞。

有一个容易被忽略的设计：P3 里有一部分提示并不对应数据集的原始任务。比如给一个答案，让模型生成一个合理的问题；给一篇文章的摘要，让模型反推文档。这类“非原始任务提示”只进训练集，不进评测，因为它们偏离了原数据集的指标与基线。论文后来发现，这些提示对留出任务的泛化也有帮助（§07）。

论文把 62 个数据集按“任务格式”分成 12 类：

| 任务类别 | 代表数据集 | 为什么这样分 |
|---|---|---|
| 多项选择问答 | Cosmos QA、DREAM、QASC、Social IQA、WiQA、PIQA | 从若干选项中选一个 |
| 闭卷问答 | ARC、HotpotQA、TriviaQA、Web Questions、WikiQA | 不给原文，靠参数知识回答 |
| 抽取式问答 | SQuAD v2、Quoref、TyDiQA、DuoRC、ROPES | 从给定段落里抽答案 |
| 情感分析 | IMDB、Yelp、Amazon Polarity、Rotten Tomatoes | 给文本判极性 |
| 主题分类 | AG News、DBpedia、TREC | 给文本判类别 |
| 释义识别 | MRPC、QQP、PAWS | 判断两句是否同义 |
| 自然语言推理 | ANLI、RTE、CB | 判断前提与假设的关系 |
| 指代消解 | WSC、Winogrande | 判断代词指谁 |
| 句子补全 | COPA、StoryCloze、HellaSwag | 选最合理的续写 |
| 词义消歧 | WiC | 判断词在不同句中的义项 |
| 摘要 | CNN/DailyMail、Gigaword、Multi-News、SamSum、XSum | 长文压成短文 |
| 结构到文本 | CommonGen、WikiBio | 结构化输入生成文本 |

这张表解释了一个方法论选择：论文按“格式”而不是“技能”分类。因为“常识”“推理”这类技能边界太模糊，而“多项选择”“抽取式”这类格式至少可以操作。代价是同一类里可能混着不同能力，后文的“留出任务”也因此只是一个近似。

![P3 的构建流程](images/fig02-p3-pipeline.png)

*图 2：从原始数据集到提示训练样本。每个数据集配多个输入/目标模板，模板把字段渲染成自然语言；PromptSource 负责编辑与版本管理，P3 负责汇集。36 位贡献者、24 家机构、8 个国家，最终汇成 2,073 个提示、177 个数据集。*

## 03 | 留出什么：任务分类与三套模型

明确了任务分类，接下来要决定留出哪些任务。论文留出四类：自然语言推理（NLI）、指代消解、句子补全、词义消歧。

理由分三层。第一，人类对这几类任务也近似零样本：大多数人没有被明确训练过“判断前提是否蕴含假设”，但做起来并不难。第二，这几类任务的输入输出格式与训练任务差异足够大，能检验“任务泛化”而不是“模板记忆”。第三，句子补全与 NLI 太像，干脆一起留出，避免“训练了相似任务却自称零样本”的质疑。

| 留出任务 | 数据集 | 数量 | 备注 |
|---|---|---|---|
| 自然语言推理 | ANLI R1/R2/R3、CB、RTE | 5 | 人类也常零样本做 |
| 指代消解 | WSC、Winogrande | 2 | 与句子补全有重叠 |
| 句子补全 | COPA、StoryCloze、HellaSwag | 3 | COPA 与 NLI 接近，仍留出 |
| 词义消歧 | WiC | 1 | 单数据集任务 |
| 合计 | — | 11 | 全部用 accuracy |

此外，论文还在 BIG-bench 的 14 个任务上评测。BIG-bench 是社区构建的高难度基准，任务类型与训练集差异大，且全部留出。评测子集的选择标准是：有维护者提供的初步基线、文本在 T5 词表内、纯英文、不含 emoji 等特殊字符。

三套模型的定义如下：

| 模型 | 初始化 | 训练数据集数 d | 留出任务 | 用途 |
|---|---|---|---|---|
| T5+LM | T5+LM 11B | 0 | 全部 | 无提示训练的基线 |
| T0 | T5+LM 11B | 39 | 4 类传统任务 + BIG-bench | 主模型 |
| T0+ | T5+LM 11B | 49 | 更少（加入 GPT-3 评测集） | 检验更多数据集 |
| T0++ | T5+LM 11B | 55 | NLI + BIG-bench | 检验最多数据集 |
| T0 (3B) | T5+LM 3B | 39 | 同 T0 | 检验规模下限 |

这里有个常被误读的点：T0、T0+、T0++ 不是三个不同架构，而是同一个 11B 基座、同一套超参数、逐步增加训练数据集。T0+ 加入 GPT-3 的评测数据集，T0++ 再加入 SuperGLUE（RTE 与 CB 除外），于是到 T0++ 时，传统任务里只剩 NLI 和 BIG-bench 还是留出的。这也意味着 T0++ 的部分分数不再是严格零样本，读表时要看灰色标注。

![任务分类与留出](images/fig03-task-taxonomy.png)

*图 3：12 类任务、4 类留出、11 个留出数据集。T0 训练 39 个数据集；T0+ 加到 49，T0++ 加到 55。留出的是“任务类别”，不是随机抽几个数据集。*

## 04 | 训练与评测：一把尺子

基座是 T5+LM。T5 原本用掩码语言建模式的目标在 C4 的 1T token 上预训练；Lester 等人又用标准语言建模目标在额外 100B C4 token 上训练，得到 T5+LM。T0 从 T5+LM 初始化，再做多任务提示微调。选编码器—解码器而不是 GPT 式解码器，有一个直接后果：模型只被训练生成目标，不会被要求生成输入。

训练细节如下：

| 项目 | 设置 | 说明 |
|---|---|---|
| 基座 | T5+LM 11B（XXL） | 主模型；3B（XL）做规模消融 |
| 输入/目标截断 | 1,024 / 256 token | 超长输入截断 |
| 打包 | 多条样本拼进一条序列 | 沿用 T5 做法，提高利用率 |
| batch | 1,024 条序列 | 约 220 个输入 token / 条 |
| 优化器 | Adafactor | 省显存 |
| 学习率 | 1e-3 | T5 微调常用值 |
| dropout | 0.1 | — |
| 采样上限 | 超过 50 万样本的数据集按 50 万 / 模板数计 | 防止大数据集淹没小数据集 |
| checkpoint 选择 | 训练集验证集上的最高分 | 不使用任何留出任务样本 |

采样上限这一条值得展开。不同数据集的样本量差两个数量级，如果按原始样本数混合，大数据集会主导梯度。论文沿用 T5 的做法：对超过 50 万样本的数据集，按“50 万 / 该数据集的模板数”计入采样。这样既保留数据，又不让它压过小数据集。注意，这不是按任务等权，也不是按数据集等权，而是一个工程折中。

checkpoint 选择也有讲究。论文在训练数据集的验证集上选最高分，但明确不使用留出任务的任何样本。因此它仍然满足“真零样本”（true zero-shot）的定义：模型没有通过留出任务的验证集调过任何东西。

评测方式有两个关键选择。第一，多选题用**排序分类**：对每个候选答案算模型的对数似然，取最高者，不做长度归一化。第二，报告每个数据集在**所有提示**上的中位数与四分位距（IQR），不挑提示。第二点尤其重要：如果在验证集上挑一个最好的提示再报告，就等于从评测集泄漏信息，不再是真零样本。中位数衡量典型表现，IQR 衡量对措辞的敏感度。

| 评测选择 | 做法 | 为什么 |
|---|---|---|
| 多选题 | 排序分类，不长度归一化 | 与 GPT-3 的评测方式可比 |
| 提示选择 | 不选，报告所有提示的中位数 | 避免从评测集泄漏 |
| 离散度 | 报告 IQR（Q3 − Q1） | 衡量提示鲁棒性 |
| 数据划分 | 报告验证集 | 与原文基线一致 |
| 指标 | accuracy | 所有留出数据集统一 |

![训练与评测流水线](images/fig04-training-eval.png)

*图 4：一条流水线。左边把 62 个数据集经 PromptSource/P3 渲染成提示样本，按采样上限混合后微调 T5+LM；右边在 11 个留出数据集上，对每个提示做排序分类，再汇总成中位数与 IQR。*

## 05 | 主结果一：11B 对 175B，9/11

先看最受控的对比：同一个 T5+LM 11B，做不做多任务提示训练。论文的 Figure 4 显示，T0 在全部 11 个留出数据集上都优于 T5+LM。这不是“和小模型比”，而是同规模、同提示、只差训练方式的对照，因此最能说明方法本身有效。

具体中位数如下：

| 任务 | 数据集 | T5+LM 中位 | T0 中位 | Δ |
|---|---|---|---|---|
| 指代 | WSC | 57.69 | 64.42 | +6.73 |
| 指代 | Winogrande | 50.71 | 60.46 | +9.75 |
| NLI | ANLI R1 | 32.85 | 44.70 | +11.85 |
| NLI | ANLI R2 | 32.90 | 39.40 | +6.50 |
| NLI | ANLI R3 | 33.75 | 42.42 | +8.67 |
| NLI | CB | 33.93 | 78.57 | +44.64 |
| NLI | RTE | 51.81 | 81.23 | +29.42 |
| 补全 | COPA | 55.00 | 90.79 | +35.79 |
| 补全 | HellaSwag | 27.73 | 33.65 | +5.92 |
| 补全 | StoryCloze | 48.85 | 94.71 | +45.86 |
| 词义 | WiC | 50.24 | 57.21 | +6.97 |

CB 和 StoryCloze 的提升接近 45 个点，RTE 和 COPA 接近 30 个点；提升最小的是 HellaSwag（+5.92）和 ANLI R2（+6.50）。这说明方法不是对所有任务均匀有效：格式越接近训练任务、答案空间越规整，收益越大；需要细粒度常识或长程续写的任务，收益更有限。

再看和 GPT-3 的对比。论文把 T0 的中位数与 GPT-3 各尺寸（6.7B、13B、175B）的单提示结果比较，结论是 T0 在 9/11 个数据集上追平或超过所有 GPT-3 模型，而参数量约为 175B 的 1/16。两个例外是 Winogrande 和 HellaSwag。

| 对比 | 结果 | 口径 |
|---|---|---|
| T0 vs T5+LM（同 11B） | 11/11 提升 | 最受控；只差训练方式 |
| T0 vs GPT-3（≤175B） | 9/11 追平或超过 | GPT-3 只报单提示；T0 报中位数 |
| T0 在 NLI 上 | 全部超过 GPT-3 | 双方都没训练 NLI |
| 例外 | Winogrande、HellaSwag | 需要常识/续写，指令可能冗余 |

9/11 这个数字要小心读。GPT-3 的每个数据集只报一个提示，而 T0 报的是所有提示的中位数。论文自己也指出，GPT-3 报告的那个提示很可能是人工在验证集上调过的“最好提示”（脚注 2）。所以这不是“同等提示预算下的公平对比”，而是“T0 用一整套未挑选的提示，对比 GPT-3 的一个精选提示”。即便这样 T0 还赢 9/11，结论才有分量。

为什么 CB、StoryCloze、COPA、RTE 的跳变特别大？一个直观解释是“格式匹配”。这四类任务的答案空间很小（是/否/中性、几个续写选项、蕴含/矛盾），而 T0 的训练集里已经包含了大量多项选择、NLI 与句子补全格式的任务。模型不需要学新的世界知识，只需要把“读指令、对选项打分”这套动作迁移过来。HellaSwag 和 ANLI R2 的收益小，则是因为它们更依赖细粒度常识与对抗性构造：格式对了，知识不够仍然答不对。这个解释是事后归纳，论文没有做受控实验验证，但它和 p 消融的结果一致——格式与措辞的覆盖比任务数量更直接。

![主结果：T5+LM 与 T0 的中位数](images/fig05-heldout-results.png)

*图 5：11 个留出数据集上，T5+LM（灰）与 T0（蓝）的中位数。每一对都是同一个 11B 基座、同一套提示，只差是否做多任务提示训练。CB、StoryCloze、COPA、RTE 的跨度最大；HellaSwag 与 ANLI R2 最小。*

## 06 | 主结果二：BIG-bench，13/14

传统留出数据集只有 11 个，任务类型也有限。为了检验更广的泛化，论文在 BIG-bench 的 14 个任务上评测 T0、T0+、T0++，并与 BIG-bench 维护者训练的 8.5B/28B/68B 语言模型基线比较。

结论是：除 StrategyQA 外，13 个任务上至少有一个 T0 变体超过所有基线。T0 系列约 11B，基线最大 68B，约小 6 倍。多数任务上，训练数据集越多，表现越好（T0++ > T0+ > T0），但不是每个任务都单调。

| BIG-bench 任务 | T0 | T0+ | T0++ | 观察 |
|---|---|---|---|---|
| Code Description | 36.67 | 53.33 | 58.33 | 随数据增加明显上升 |
| Conceptual | 62.50 | 81.25 | 75.00 | T0+ 最高，T0++ 回落 |
| Hindu Knowledge | 36.00 | 38.29 | 40.00 | 缓升 |
| Known Unknowns | 63.04 | 63.04 | 52.17 | T0++ 明显回落 |
| Language ID | 20.68 | 20.80 | 22.17 | 几乎不变 |
| Logic Grid | 39.60 | 39.50 | 39.40 | 基本持平 |
| Logical Deduction | 55.40 | 44.20 | 43.60 | 随数据增加下降 |
| Misconceptions | 52.51 | 52.97 | 54.79 | 缓升 |
| Movie Dialog | 53.83 | 54.05 | 53.97 | 持平 |
| Novel Concepts | 15.62 | 31.25 | 28.12 | T0+ 最高 |
| Strategy QA | 52.73 | 54.00 | 54.39 | 唯一未超过所有基线 |
| Syllogisms | 51.79 | 50.53 | 50.31 | 略降 |
| Vitamin C | 64.73 | 66.24 | 70.00 | 稳定上升 |
| Winowhy | 47.38 | 45.84 | 48.15 | 波动 |

这张表有两个读法。第一，宏观上“更多数据更好”成立：14 个任务里，T0++ 在 Code Description、Hindu Knowledge、Misconceptions、Strategy QA、Vitamin C 等任务上最高。第二，微观上并不单调：Logical Deduction 从 55.40 一路降到 43.60，Known Unknowns 从 63.04 降到 52.17，Conceptual 和 Novel Concepts 都是 T0+ 最高。论文的说法是“多数情况下随数据集增加而改善”，而不是“每个任务都改善”。把 13/14 理解成“全面碾压”会过度解读。

StrategyQA 是唯一例外。它需要多步隐式推理，T0 系列的中位数在 52–54 之间，没有超过所有基线。论文没有给出确定解释，只把它列为例外。这也提醒读者：13/14 是“至少一个变体超过所有基线”的计数，不是每个变体在每个任务上都赢。

![BIG-bench 上的 T0 变体](images/fig06-bigbench.png)

*图 6：14 个 BIG-bench 任务上 T0、T0+、T0++ 的准确率。多数任务随训练数据集增加而上升，但 Logical Deduction、Known Unknowns、Conceptual、Novel Concepts 出现回落；StrategyQA 是唯一没有任何变体超过所有基线的任务。*

## 07 | 消融一：每个数据集给多少提示

第一个消融固定数据集数量 d，改变每个数据集的平均提示数 p。四个设置：

| 设置 | p | 含义 |
|---|---|---|
| T5+LM | 0 | 不做提示训练 |
| T0 (p=1) | 1 | 每个数据集随机选一个原始任务提示 |
| T0 (p=5.7) | 5.7 | 每个数据集所有原始任务提示 |
| T0 (p=8.03) | 8.03 | 再加上非原始任务提示（主模型） |

结果分两步。第一步，p 从 1 增到 5.7：中位数在 8/11 个数据集上提升，IQR 在 7/11 个上下降。第二步，p 从 5.7 增到 8.03：中位数在 9/11 个上提升，IQR 在 8/11 个上下降。也就是说，**增加提示数量既抬高典型表现，也降低对措辞的敏感度**；而且“非原始任务提示”不是噪声，反而有帮助。

| 比较 | 中位数提升 | IQR 下降 | 结论 |
|---|---|---|---|
| p=1 → 5.7 | 8/11 | 7/11 | 更多原始任务提示有效 |
| p=5.7 → 8.03 | 9/11 | 8/11 | 非原始任务提示也有效 |
| p=1 → 8.03（合并） | 9/11 | 8/11 | 提示数量与多样性都重要 |

这里要区分“中位数”和“均值”。中位数提升说明典型提示变好；IQR 下降说明提示之间的差距变小。两者同时改善，才叫“更鲁棒”。如果只看均值，少数极端好的提示会把结果拉高，掩盖大多数提示仍然很差的事实。论文用中位数 + IQR，正是为了避免这种错觉。

还有一个细节：p=1 时，模型已经比 T5+LM 有明显提升，但 IQR 不一定下降。这说明“只要有一个提示”就能触发多任务学习，但要“对措辞稳健”，需要多个提示。这与后文的解释一致：提示既传递任务信息，也充当一种格式正则化。

![提示数量消融与鲁棒性](images/fig07-prompt-ablation.png)

*图 7：左：每数据集提示数 p 从 0 到 8.03 的消融，中位数提升与 IQR 下降的计数；右：RTE 上 T0 与 GPT-3 的提示鲁棒性对照（GPT-3 中位数 52.96、IQR 1.28）。提示越多，典型表现越好，提示间差距越小。*

## 08 | 消融二：给多少个数据集

第二个消融固定 p（使用全部提示），改变数据集数量 d：T0 为 39，T0+ 为 49，T0++ 为 55。评测用 5 个仍然留出的数据集：RTE、CB、ANLI R1/R2/R3。

| 数据集 | T0 (d=39) | T0+ (d=49) | T0++ (d=55) |
|---|---|---|---|
| RTE | 81.23 | 64.98 | 84.84 |
| CB | 78.57 | 71.43 | 83.93 |
| ANLI R1 | 44.70 | 45.80 | 49.80 |
| ANLI R2 | 39.40 | 41.10 | 44.50 |
| ANLI R3 | 42.42 | 41.17 | 46.42 |

从 d=39 到 49，5 个数据集的中位数全部提升；从 49 到 55，5 个也全部提升。但 IQR 只在 1/5（第一步）和 2/5（第二步）的数据集上下降。论文的结论因此很克制：**增加数据集数量能稳定抬高典型表现，但不能稳定降低提示方差。**

RTE 和 CB 的波动值得注意。T0+ 在 RTE 上从 81.23 掉到 64.98，CB 从 78.57 掉到 71.43，到 T0++ 又升到 84.84 和 83.93。这种非单调波动说明：数据集增加带来的收益不是线性的，新数据可能与旧数据竞争容量，也可能改变提示的“有效措辞”。论文没有给出机制解释，只把它作为观察记录。

ANLI 的三个子集则比较一致：R1 44.70 → 45.80 → 49.80，R2 39.40 → 41.10 → 44.50，R3 42.42 → 41.17 → 46.42。总体上升，中间有小回落。这符合“更多数据、更多任务格式有助于 NLI”的直觉，但也说明提升幅度有限，远没有 CB/StoryCloze 那种几十个点的跳变。

## 09 | 提示鲁棒性：T0 与 GPT-3 的 RTE 对照

论文还做了一次直接的鲁棒性对照：在 RTE 上用同样的 10 个提示评测 GPT-3（davinci），再和 T0 比较。结果很尖锐：

| 模型 | 中位数 | IQR | 备注 |
|---|---|---|---|
| GPT-3 (davinci) | 52.96 | 1.28 | 10 个提示，多数接近随机 |
| T0 (11B) | 81.23 | — | 同数据集，所有 P3 提示 |

更细的细节是：这 10 个提示里有一个与 GPT-3 论文第 59 页报告的提示完全相同，它在本次评测中得 58.8%，低于论文报告的 63.5%。其余 9 个提示的中位数约 52.96%，IQR 只有 1.28%，基本是随机猜测。论文的解读是：GPT-3 报告的分数很可能来自人工挑选过的好提示，换一个措辞就崩；T0 在更多提示上保持较高中位数，说明多提示训练确实提升了对措辞的鲁棒性。

这个对照也有口径限制。第一，只测了 RTE 一个数据集，不能外推到所有任务。第二，GPT-3 是闭源 API，无法控制版本与解码细节。第三，T0 的 81.23 是所有 P3 提示的中位数，而 GPT-3 只测了 10 个提示，两者的提示集合不同。因此它更像一个“方向性证据”，而不是严格的等条件实验。

IQR = 1.28% 这个数字意味着什么？它表示 10 个提示里排第 25 和第 75 百分位的准确率只差 1.28 个点，几乎是一条水平线。换句话说，GPT-3 在 RTE 上不是“换个说法就略差”，而是“几乎所有说法都接近随机”。T0 的中位数为 81.23%，但论文没有在正文给出它的 IQR；从 Figure 4 的散点看，T0 的提示间分布明显更宽但仍整体偏高。所以更准确的说法是“T0 的典型提示远好于 GPT-3 的典型提示”，而不是“T0 的每个提示都稳定在 81%”。

## 10 | 与 FLAN 的对话

T0 与 FLAN 是同一时期、相似思路的两篇论文。FLAN 用 137B 的解码器模型，为每个留出任务训练一个单独的模型；T0 用 11B 的编码器—解码器模型，用一个模型同时留出多个任务。两篇论文的对比很有信息量。

| 维度 | FLAN | T0 |
|---|---|---|
| 模型 | 137B 解码器（LaMDA） | 11B 编码器—解码器（T5+LM） |
| 留出方式 | 每个任务一个模型 | 一个模型留出多任务 |
| 提示 | 指令模板，零样本评测 | 零样本指令，模板更短更多样 |
| 相对结果 | CB、RTE 较弱 | CB、RTE 更强 |
| 相对结果 | StoryCloze、COPA 接近 | 接近 |
| 相对结果 | Winogrande、ANLI 更强 | 较弱；T0++ 追平 |
| 规模 | 137B | 11B（约小 10 倍） |

论文的总结是：T0 在 CB、RTE 上更好，在 StoryCloze、COPA 上接近，在 Winogrande、ANLI 上更差；T0++ 在 CB、RTE、COPA 上超过 FLAN，在 Winogrande、ANLI 上追平。关键是 T0 比 FLAN 小 10 倍以上。这不是说“小模型全面更好”，而是说“在编码器—解码器 + 多任务留出的设置下，小模型也能达到可比水平”。

两篇论文还有两个技术分歧，值得记录。

第一，HellaSwag 的“指令冗余”。FLAN 猜测：对于可以格式化成“续写句子”的任务，加指令是冗余的。论文按这个思路去掉 HellaSwag 的指令，T0 的中位数从 33.65% 升到 57.93%，与 FLAN 持平。Winogrande 则没有明显变化（62.15%）。这说明“指令是否有用”依赖任务格式，不能一概而论。

第二，8B 规模上的相反结论。FLAN 报告：在约 8B 的模型上，多任务提示训练后留出任务表现反而下降；T0 则发现，3B 的 T0 仍能比 11B 的 T5+LM 更好。论文给出两个可能解释：一是 T0 用编码器—解码器 + 掩码语言建模预训练，二是 T0 的提示在长度与创意上更多样。论文没有做受控实验区分这两点，所以这仍是一个开放问题。

3B 的结果值得单独看：

| 数据集 | T5+LM 11B | T0 3B | T0 11B |
|---|---|---|---|
| WSC | 57.69 | 64.42 | 64.42 |
| Winogrande | 50.71 | 50.51 | 60.46 |
| ANLI R1 | 32.85 | 33.65 | 44.70 |
| CB | 33.93 | 50.00 | 78.57 |
| RTE | 51.81 | 64.08 | 81.23 |
| COPA | 55.00 | 74.92 | 90.79 |
| StoryCloze | 48.85 | 85.09 | 94.71 |
| WiC | 50.24 | 50.39 | 57.21 |

3B T0 在 WSC、CB、RTE、COPA、StoryCloze 上明显超过 11B T5+LM，在 Winogrande、WiC 上基本持平，在 ANLI R1 上略高。这说明多任务提示训练的收益不完全依赖规模；但 3B 与 11B T0 之间仍有明显差距，规模仍然是重要变量。

![T0 与 FLAN 的路线差异](images/fig08-flan-compare.png)

*图 8：两条并行的路线。FLAN 用 137B 解码器、每个留出任务一个模型；T0 用 11B 编码器—解码器、一个模型留出多任务。T0 在 CB/RTE 更强，FLAN 在 Winogrande/ANLI 更强，T0++ 基本追平；规模差约 10 倍。*

## 11 | 为什么有效：三种解释与证据强度

论文对“为什么有效”保持克制。它只主张提示是一种适合多任务训练的自然格式，经验上支持留出任务泛化；至于是“模型真的理解了指令”，还是“提示只是提供了一种格式正则化”，论文明确说不下结论。

把可能的解释摆出来：

| 解释 | 主张 | 支持证据 | 反证/边界 |
|---|---|---|---|
| 指令语义 | 模型学会把提示当任务说明，从而迁移到新任务 | 零样本 NLI 全部超过 GPT-3；T0++ 随数据增加 | Webson & Pavlick 发现提示语义不一定重要 |
| 格式正则化 | 多提示训练让模型学会“读输入、对目标”，不依赖特定措辞 | p 增加降低 IQR；非原始任务提示也有效 | 只能解释鲁棒性，不解释任务迁移 |
| 显式归纳偏置 | 有监督多任务比隐式预训练更直接地塑造任务表征 | 3B T0 超过 11B T5+LM；同规模对照 11/11 提升 | 3B 与 11B 仍有差距，规模仍重要 |
| 数据覆盖 | 62 个数据集覆盖了足够多的格式，留出任务只是“近邻” | 12 类任务、39–55 个训练数据集 | 留出任务边界模糊，可能并非真正“新” |

论文自己的立场接近第二、第三种的混合：提示是“多任务训练的自然格式”，多任务训练提供了比纯语言建模更强的归纳偏置；但它不承诺提示的语义解释。这个立场很重要，因为后续很多“提示工程”叙事把提示的语义作用夸大了，而 T0 的数据其实同时支持“语义”和“格式”两种解释。

另一个常被忽略的证据是：p=1 就能带来明显提升，但 p 增加才降低方差。这更像“格式正则化”：一个提示足以让模型进入多任务模式，多个提示才让模型不依赖某一种措辞。如果提示的主要作用是语义指令，那么一个精心设计的提示应该就够了；但数据说不是。

## 12 | 局限与口径：十四件事

这篇论文的结论有明确的边界。下面十四条，读数字时最好逐条对照。

- **中位数不是均值**：所有主结果都是提示级中位数，少数极好或极差的提示不会主导结论；但这也不等于“平均用户会看到的分数”。
- **9/11 的对比不完全对等**：GPT-3 每个数据集只报一个提示，T0 报所有提示的中位数；论文自己指出 GPT-3 的提示可能经过验证集挑选。
- **13/14 是“至少一个变体”**：不是每个 T0 变体在每个 BIG-bench 任务上都超过基线；StrategyQA 是明确例外。
- **留出任务不是“预训练没见过”**：留出只保证不在指令微调集合里；预训练语料可能包含相关文本。
- **任务分类是启发式**：按格式而非技能划分，NLI 与句子补全、指代与续写之间边界模糊。
- **62 个数据集不等于 62 个训练数据集**：T0 只训练 39 个；T0+/T0++ 加到 49/55，且部分评测数据集进入训练。
- **T0++ 的部分分数不是零样本**：加入 SuperGLUE 后，WSC、Winogrande 等进入训练；Table 6 的灰色单元格要避开。
- **3B 的对照是不同规模**：3B T0 超过 11B T5+LM，说明方法有效，但不能推出“3B 等于 11B”。
- **BIG-bench 基线是初步结果**：维护者提供的基线是诊断性的，不是精心调过的 SOTA。
- **污染分析有限**：论文只做了长公共子串匹配；HellaSwag 9.12% 匹配、RTE 假设 5.2% 匹配，不能完全排除记忆。
- **LAMBADA 被剔除**：GPT-3 训练集包含约 57% 的 LAMBADA 测试样本；T0 在该数据集上表现也差，论文选择不报告。
- **提示池是英文的**：P3 当时以英文为主，结论不能直接外推到多语言。
- **排序分类不长度归一化**：这会影响不同长度选项的比较，论文沿用 GPT-3 的做法以保持可比。
- **碳排与偏见有记录**：全部实验约 8.9 tCO2e；T0++ 会输出“地球是平的：是”这类错误，论文在附录中明确列出。

其中“留出任务不是预训练没见过”最容易被忽略。零样本泛化的严格定义要求模型在训练时没见过该任务；但预训练语料规模巨大，很难保证没见过相关文本。论文做了污染分析，发现 ANLI 前提和 RTE 前提有较高匹配，但假设部分重叠很低；HellaSwag 有 9.12% 匹配。这些数字说明污染不是零，但在多选题格式下，直接记忆答案的难度较高。论文因此认为结论仍成立，但读者应把它当作“弱零样本”而不是“绝对零样本”。

## 13 | 后视镜：T0 在指令微调史里的位置

把 T0 放回时间线，会看得更清楚。

| 时间 | 工作 | 贡献 | 与 T0 的关系 |
|---|---|---|---|
| 2019 | T5 | text-to-text 统一框架 | T0 的基座 |
| 2020 | GPT-3 | 上下文学习、规模假说 | T0 的对照对象 |
| 2021.04 | UnifiedQA | 20 个 QA 数据集统一格式 | 多数据集统一格式的先例 |
| 2021.04 | Natural Instructions | 详细指令、跨任务泛化 | 提示多样性的先例 |
| 2021.09 | FLAN | 指令微调、任务簇留出 | 同期工作，最直接对照 |
| 2021.10 | T0 / P3 | 显式多任务提示训练、开源提示池 | 本文 |
| 2022.04 | Super-Natural Instructions | 1,500+ 任务 | 把任务数推高 |
| 2022.10 | Flan 2022 | 1,836 任务、混合 prompt、CoT | 把 T0 的路线规模化 |
| 2022.03 | InstructGPT | RLHF、人类偏好 | 在指令微调之上加人类反馈 |

T0 的历史作用有三个。第一，它把“指令微调”从 FLAN 的单任务留出扩展成“一个模型留出多任务”，并用开源模型和提示池降低了复现门槛。第二，它把“提示数量与多样性”变成可消融的变量，给后续 Flan 2022 的数据配方提供了直接经验。第三，它明确区分了“隐式多任务”和“显式多任务”，让后续研究可以分别讨论“规模带来的涌现”和“数据带来的泛化”。

T0 的发布物也值得单独记一笔。论文开放了三样东西：模型（t-zero 仓库）、提示（PromptSource）和物化后的提示数据（P3）。这三样东西的组合，让“指令微调”从一篇论文里的方法变成了一组可复现的工件。后续很多工作不需要重新写模板，可以直接在 P3 上做消融；FLAN 与 Super-Natural Instructions 也都受益于这种“提示作为公共基础设施”的思路。代价是维护成本：177 个数据集的 2,073 个模板需要持续修 bug、处理许可证、跟进数据集版本，这些工作在论文里看不到，但对复现至关重要。

但它也留下了未解问题。3B 与 8B 上的相反结论没有被机制解释；提示的语义作用与格式作用没有被分离；留出任务的边界仍然是启发式的。后续工作（Flan 2022、Super-Natural Instructions、OPT-IML）主要在“更多任务、更多模板、更多设置”上推进，而没有完全回答“为什么”。这也是为什么今天回看 T0，它的价值不只在 9/11，更在于它把问题定义清楚了。

## 14 | 工程清单：如果今天要复现或借鉴

| 环节 | 建议 | 理由 |
|---|---|---|
| 何时用 | 需要零样本跨任务、且任务格式可枚举时 | 显式多任务比纯规模更可控 |
| 数据 | 每个数据集至少 5–8 个提示，包含非原始任务提示 | p 消融显示数量与多样性都有效 |
| 任务划分 | 按格式留出，不要按数据集随机留出 | 才能检验任务泛化 |
| 采样 | 对超大数据集设上限，防止淹没小数据集 | 论文用 50 万 / 模板数 |
| 基座 | 编码器—解码器优先；T5+LM 是现成选择 | 只生成目标，不生成输入 |
| 规模 | 3B 可起步，11B 更稳 | 3B 已能超过未训练的 11B |
| 评测 | 报告所有提示的中位数与 IQR，不挑提示 | 避免验证集泄漏 |
| 多选题 | 排序分类；长度归一化要单独说明 | 与 GPT-3 可比 |
| 污染 | 做长公共子串检查，至少检查前提/假设 | 零样本结论依赖污染程度 |
| 发布 | 模型、提示、数据一起开源 | 可复现性是指令微调研究的基础 |

如果只能记一条：**先保证提示的数量与多样性，再谈模型规模。** T0 的数据显示，p 从 1 到 8 带来的鲁棒性提升，往往比把模型从 3B 加到 11B 更便宜、更直接。

## 15 | 关键数字与口径速查

| 数字 | 出处 | 说明 |
|---|---|---|
| 42 | 作者列表 | 共同一作 4 人，BigScience 协作 |
| 11B / 3B | §5 | 主模型 / 规模消融 |
| 1T + 100B | §5 | T5 预训练 C4 token + LM 适应 token |
| 12 / 62 | §3 | 任务类别 / 数据集 |
| 2,073 / 177 / 11.7 | §4 | P3 提示数 / 数据集数 / 平均提示数 |
| 36 / 24 / 8 | §4 | 贡献者 / 机构 / 国家 |
| 39 / 49 / 55 | §6.2 | T0 / T0+ / T0++ 训练数据集数 |
| 11 | §5 | 留出数据集数 |
| 14 | §6.1 | BIG-bench 评测任务数 |
| 9/11 | §6.1 | T0 追平或超过 GPT-3 的数据集数 |
| 13/14 | §6.1 | 至少一个 T0 变体超过所有基线的任务数 |
| 16× / 6× | 摘要 | 相对 175B GPT-3 / 68B BIG-bench 基线 |
| 8.03 / 5.7 / 1 | §6.2 | 主模型 / 全部原始任务 / 单提示的平均提示数 |
| 8/11, 7/11 | §6.2 | p=1→5.7 的中位数提升 / IQR 下降 |
| 9/11, 8/11 | §6.2 | p=5.7→8.03 的中位数提升 / IQR 下降 |
| 52.96 / 1.28 | §6.2 | GPT-3 在 RTE 10 提示上的中位数 / IQR |
| 33.65 → 57.93 | §7 | HellaSwag 去指令后的中位数 |
| 57.69 → 64.42 | 表 6 | WSC 上 T5+LM → T0 的中位数 |
| 78.57 / 81.23 | 表 6 | CB / RTE 上 T0 的中位数 |
| 8.9 tCO2e | 附录 B | 全部实验的估算碳排 |

十二条口径提醒：

- **9/11 不是“全面超过 GPT-3”**：两个例外是 Winogrande 和 HellaSwag。
- **13/14 不是“每个变体都赢”**：是“至少一个变体超过所有基线”。
- **T0 的 11B 是 XXL，不是 11B 参数的解码器**：编码器—解码器，和 GPT-3 不同架构。
- **62 个数据集不是 62 个训练集**：T0 只训练 39 个。
- **T0++ 有非零样本单元格**：加入 SuperGLUE 后，部分评测数据集进入训练。
- **留出任务不等于预训练没见过**：污染分析显示 HellaSwag 9.12%、RTE 假设 5.2% 匹配。
- **中位数不是均值**：少数极端提示不会主导结论。
- **IQR 小不等于所有提示都好**：可能只是都差得差不多。
- **p=8.03 包含非原始任务提示**：这些提示不进评测。
- **3B 超过 11B T5+LM 不代表 3B 等于 11B T0**：后者仍明显更强。
- **BIG-bench 基线是初步的**：不是 SOTA 对比。
- **排序分类不长度归一化**：换实现方式分数会变。

五个容易误读的数字：

- **16×**：是 175B / 11B 的参数量比，不是“效果高 16 倍”；
- **9/11**：是数据集计数，不是“90% 的任务”；
- **+45.86**：StoryCloze 上 T0 相对 T5+LM 的中位数提升，不是相对 GPT-3；
- **52.96**：GPT-3 在 RTE 10 个提示上的中位数，接近随机，不是 GPT-3 的 RTE 官方分数；
- **8.9 tCO2e**：全部实验的估算，不是单次 T0 训练（单次约 0.9 tCO2e）。

三个账本，最后再对一次：

| 账本 | 收入 | 支出 | 净结论 |
|---|---|---|---|
| 泛化账 | 9/11 追平或超 GPT-3；13/14 BIG-bench | 2 个例外；部分任务随数据下降 | 显式多任务能训练出跨任务零样本 |
| 提示账 | p 增加改善中位数与 IQR；非原始任务提示有效 | d 增加只稳定改善中位数 | 提示数量与多样性是关键变量 |
| 规模账 | 3B 超过 11B 未训练基线；11B 接近 137B FLAN | 3B 与 11B 仍有差距；8B 结论相反 | 规模不是唯一门槛，但仍重要 |

## 参考文献

1. Sanh, V., Webson, A., Raffel, C., Bach, S. H., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization. ICLR 2022. arXiv:2110.08207.
2. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020.
3. Brown, T., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS 2020.
4. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., Sutskever, I. Language Models are Unsupervised Multitask Learners. 2019.
5. Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., Du, N., Dai, A. M., Le, Q. V. Finetuned Language Models Are Zero-Shot Learners. ICLR 2022. arXiv:2109.01652.
6. Bach, S. H., Sanh, V., Yong, Z.-X., et al. PromptSource: An Integrated Development Environment and Repository for Natural Language Prompts. ACL 2022 Demo.
7. Caruana, R. Multitask Learning. Machine Learning, 28(1):41–75, 1997.
8. Collobert, R., Weston, J. A Unified Architecture for Natural Language Processing: Deep Neural Networks with Multitask Learning. ICML 2008.
9. Hashimoto, K., Xiong, C., Tsuruoka, Y., Socher, R. A Joint Many-Task Model: Growing a Neural Network for Multiple NLP Tasks. EMNLP 2017.
10. McCann, B., Keskar, N. S., Xiong, C., Socher, R. The Natural Language Decathlon: Multitask Learning as Question Answering. arXiv:1806.08730, 2018.
11. Khashabi, D., Khot, T., Sabharwal, A., Tafjord, O., Clark, P., Hajishirzi, H. UnifiedQA: Crossing Format Boundaries with a Single QA System. EMNLP Findings 2020.
12. Ye, Q., Lin, B. Y., Ren, X. CrossFit: A Few-Shot Learning Challenge for Cross-Task Generalization in NLP. EMNLP 2021.
13. Mishra, S., Khashabi, D., Baral, C., Hajishirzi, H. Cross-Task Generalization via Natural Language Crowdsourcing Instructions. ACL 2022.
14. Vu, T., Wang, T., Munkhdalai, T., et al. Exploring and Predicting Transferability across NLP Tasks. EMNLP 2020.
15. Schick, T., Schütze, H. Exploiting Cloze Questions for Few Shot Text Classification and Natural Language Inference. EACL 2021.
16. Webson, A., Pavlick, E. Do Prompt-Based Models Really Understand the Meaning of Their Prompts? NAACL 2022.
17. Logan, R., Balazevic, I., Wallace, E., Petroni, F., Singh, S., Riedel, S. Cutting Down on Prompts and Parameters: Simple Few-Shot Learning with Language Models. ACL Findings 2022.
18. Perez, E., Kiela, D., Cho, K. True Few-Shot Learning with Language Models. NeurIPS 2021.
19. Zhao, Z., Wallace, E., Feng, S., Klein, D., Singh, S. Calibrate Before Use: Improving Few-Shot Performance of Language Models. ICML 2021.
20. Reynolds, L., McDonell, K. Prompt Programming for Large Language Models: Beyond the Few-Shot Paradigm. CHI Extended Abstracts 2021.
21. Lester, B., Al-Rfou, R., Constant, N. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021.
22. Roberts, A., Raffel, C., Shazeer, N. How Much Knowledge Can You Pack into the Parameters of a Language Model? EMNLP 2020.
23. Wang, A., Pruksachatkun, Y., Nangia, N., Singh, A., Michael, J., Hill, F., Levy, O., Bowman, S. R. SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS 2019.
24. Wang, A., Singh, A., Michael, J., Hill, F., Levy, O., Bowman, S. R. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019.
25. Williams, A., Nangia, N., Bowman, S. R. A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference. NAACL 2018.
26. Nie, Y., Williams, A., Dinan, E., Bansal, M., Weston, J., Kiela, D. Adversarial NLI: A New Benchmark for Natural Language Understanding. ACL 2020.
27. Levesque, H., Davis, E., Morgenstern, L. The Winograd Schema Challenge. KR 2012.
28. Sakaguchi, K., Bras, R. L., Bhagavatula, C., Choi, Y. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI 2020.
29. Roemmele, M., Bejan, C. A., Gordon, A. S. Choice of Plausible Alternatives: An Evaluation of Commonsense Causal Reasoning. AAAI Spring Symposium 2011.
30. Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., Choi, Y. HellaSwag: Can a Machine Really Finish Your Sentence? ACL 2019.
31. Mostafazadeh, N., Chambers, N., He, X., et al. A Corpus and Cloze Evaluation for Deeper Understanding of Commonsense Stories. NAACL 2016.
32. Pilehvar, M. T., Camacho-Collados, J. WiC: The Word-in-Context Dataset for Evaluating Context-Sensitive Meaning Representations. NAACL 2019.
33. Clark, C., Lee, K., Chang, M.-W., Kwiatkowski, T., Collins, M., Toutanova, K. BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. NAACL 2019.
34. De Marneffe, M.-C., Simons, M., Tonhauser, J. The CommitmentBank: Investigating Projection in Naturally Occurring Discourse. EMNLP 2019.
35. Dagan, I., Glickman, O., Magnini, B. The PASCAL Recognising Textual Entailment Challenge. MLCW 2005.
36. Paperno, D., Kruszewski, G., Lazaridou, A., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL 2016.
37. BIG-bench collaboration. Beyond the Imitation Game: Measuring and Extrapolating the Capabilities of Language Models. arXiv:2206.04615, 2022.
38. Shazeer, N., Stern, M. Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML 2018.
39. Devlin, J., Chang, M.-W., Lee, K., Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019.
40. Baevski, A., Edunov, S., Liu, Y., Zettlemoyer, L., Auli, M. Cloze-Driven Pretraining of Self-Attention Networks. EMNLP 2019.
41. Lhoest, Q., Villanova del Moral, A., Jernite, Y., et al. Datasets: A Community Library for Natural Language Processing. EMNLP 2021 Demo.
42. Longpre, S., Hou, L., Vu, T., et al. The Flan Collection: Designing Data and Methods for Effective Instruction Tuning. ICML 2023.
43. Chung, H. W., Hou, L., Longpre, S., et al. Scaling Instruction-Finetuned Language Models. JMLR 2024.
44. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022.
45. Wang, Y., Mishra, S., Alipoormolabashi, P., et al. Super-NaturalInstructions: Generalization via Declarative Instructions on 1600+ NLP Tasks. EMNLP 2022.
46. Iyer, S., Lin, X. V., Pasunuru, R., et al. OPT-IML: Scaling Language Model Instruction Meta Learning through the Lens of Generalization. arXiv:2212.12017, 2022.
47. Muennighoff, N., Rush, A., Barak, B., et al. Scaling Data-Constrained Language Models. NeurIPS 2023.
48. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. NeurIPS 2022.
49. Kaplan, J., McCandlish, S., Henighan, T., et al. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
50. Bender, E. M., Gebru, T., McMillan-Major, A., Shmitchell, S. On the Dangers of Stochastic Parrots: Can Language Models Be Too Big? FAccT 2021.
51. Bommasani, R., Hudson, D. A., Adeli, E., et al. On the Opportunities and Risks of Foundation Models. arXiv:2108.07258, 2021.
52. Patterson, D., Gonzalez, J., Le, Q., et al. Carbon Emissions and Large Neural Network Training. arXiv:2104.10350, 2021.
53. Strubell, E., Ganesh, A., McCallum, A. Energy and Policy Considerations for Deep Learning in NLP. ACL 2019.
54. Schwartz, R., Dodge, J., Smith, N. A., Etzioni, O. Green AI. Communications of the ACM, 2020.
55. Gao, L., Tow, J., Biderman, S., et al. A Framework for Few-Shot Language Model Evaluation. Zenodo, 2021.
56. Lee, K., Ippolito, D., Nystrom, A., Zhang, C., Eck, D., Callison-Burch, C., Orr, L. Deduplicating Training Data Makes Language Models Better. ACL 2022.
57. Pruksachatkun, Y., Phang, J., Liu, P. M., et al. Intermediate-Task Transfer Learning with Pretrained Language Models: When and Why Does It Work? ACL 2020.
58. Pavlick, E., Kwiatkowski, T. Inherent Disagreements in Human Textual Inferences. TACL 2019.
59. Khashabi, D., Chaturvedi, S., Roth, M., Upadhyay, S., Roth, D. Looking Beyond the Surface: A Challenge Set for Reading Comprehension over Multiple Sentences. NAACL 2018.
60. Wei, J., Wang, X., Schuurmans, D., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022.
