# Flan Collection：指令微调的四个设计决定

> 逐节拆解 Longpre 等 2023 年 ICML 论文 The Flan Collection: Designing Data and Methods for Effective Instruction Tuning
>
> 适合读者：想搞懂指令微调的数据配方、消融口径与工程边界的人

2022 年，指令微调从一篇论文里的技巧，变成了一排公开集合。Flan 2021 用 62 个数据集证明零样本可以跨任务簇；P3/T0 把 PromptSource 的模板变成 11B 模型的训练数据；Super-Natural Instructions 把任务数推到上千；OPT-IML 把指令微调、输入反转和多语言混在一起。每个集合都说自己更强，但读者很难判断：差异到底来自任务更多、模板更好、模型更大，还是训练方法不同？

Longpre 等人的这篇论文，选择把变量固定下来。它不训练新的大模型，而是用同一个 T5-XL 3B 基座、同一套评测，比较不同公开集合和 Flan 2022 的四个设计决定。用作者的话说，Chung et al. (2022) 关心的是 Flan 2022 + PaLM 540B 能到多高；这篇论文关心的是指令微调方法本身的细节。

结果可以压成三句话。第一，同样的 3B，Flan 2022 在 10 个 zero-shot/few-shot 指标里有 9 个优于此前的 3B 公开集合，差距从 +3.3 到 +17.6 个点。第二，拆开看，四个方法各自负责不同指标：混合 prompt 管 few-shot，CoT 数据管推理，输入反转管 Held-Out 泛化，数据源配平管整体。第三，指令微调后的 Flan-T5 不只是零样本模型，它还是单任务微调的更好起点，收敛更快、峰值更高。

但这不是一篇“3B 打败 175B”的爽文。3B 对 175B 的比较是跨模型、跨预训练的；论文真正受控的比较，是同一个 3B 基座上的集合与方法消融。后面会反复回到三个账本：**配方账、规模账、起点账**。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | The Flan Collection: Designing Data and Methods for Effective Instruction Tuning |
| 作者 | Shayne Longpre、Le Hou、Tu Vu、Albert Webson、Hyung Won Chung、Yi Tay、Denny Zhou、Quoc V. Le、Barret Zoph、Jason Wei、Adam Roberts |
| 机构 | Google Research（第一作者当时为 MIT 学生研究员） |
| 发表 | ICML 2023；arXiv:2301.13688v2（2023-02-14） |
| 定位 | 不是新模型论文，而是 Flan 2022 的数据与方法消融论文 |
| 基座 | T5-LM adapted，XL 3B；所有消融都用同一尺寸与 checkpoint |
| 数据 | Flan 2022 集合：Flan 2021 + P3++ + Super-Natural Instructions + 推理/对话/程序合成数据；论文 Figure 2 标 1,836 个任务、15M 样本 |
| 评测 | Held-In 8 个任务、CoT 5 个任务、Held-Out MMLU 57 个任务 + BBH 23 个任务 |
| 主结果 | 10 个 zero-shot/few-shot 指标中 9 个优于次优 3B 集合；3B 在 MMLU 与 BBH few-shot 上超过 OPT-IML-Max 30B/175B |
| 第二个结果 | Flan-T5 作为单任务微调起点，12 个任务全部 Pareto 改善，收敛更快 |
| 代码 | github.com/google-research/FLAN/tree/main/flan/v2 |

把论文的结论压成一句话：

**在同一个 3B 基座和同一套评测下，Flan 2022 的优势主要来自数据配方——混合 prompt 设置、任务规模化、输入反转、数据源配平——而不是单纯堆数据；这些方法各自改善不同指标，且指令微调后的 checkpoint 还是更好的单任务微调起点。**

先把七个容易混的概念摆清楚：

| 概念 | 含义 | 在这篇论文里 |
|---|---|---|
| Instruction tuning | 用“指令 + 输入 → 输出”的多任务数据微调语言模型 | 研究对象；固定 T5-XL 3B 做消融 |
| Collection | 任务、模板、数据源的集合 | Flan 2021、P3++、SNI、OPT-IML、Flan 2022 |
| Template | 把一条样本改写成指令的格式 | 按 zero-shot、few-shot、CoT 三种设置组织 |
| Prompt setting | 训练或推理时给不给示例、给不给推理步骤 | zero-shot、few-shot、CoT；本文主张混合训练 |
| Held-In | 训练集合里出现过的任务的验证集 | 8 个 QA/NLI 任务；衡量“保持”而非“泛化” |
| Held-Out | 训练集合里没有的任务 | MMLU、BBH；衡量“迁移” |
| Input inversion | 把 (x, y) 反过来变成 (y, x) | 例如给答案，让模型生成问题；本文按 30% 混入 |
| Mixture balancing | 调整不同数据源的采样权重 | 防止大来源淹没小来源；本文用留一法排序 |

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 问题、贡献、三个主结果 | 00–01 |
| §2 Public Collections | 公开集合的三波浪潮、人类反馈、开源 | 01 |
| §3.1 Ablations | 四个方法的逐一扣除、与三个集合对比 | 02–03 |
| §3.2 Mixed Prompts | 混合 zero-shot/few-shot/CoT 训练 | 04 |
| §3.3 Task Scaling | 8 → 1,836 个任务、五种模型尺寸 | 05 |
| §3.4 Input Inversion | 输入反转、30% 混入比例 | 06 |
| §3.5 Balancing Sources | 留一法、等权 vs 加权 | 07 |
| §3.6 Discussion | 与 OPT-IML 的差异、模板工程 | 03、07、09 |
| §4 Single-Task FT | Pareto 改善、收敛加速、绿色 AI | 08 |
| §5 Related Work | 预训练、参数高效微调、对齐 | 09、11 |
| §6 Conclusions | 总结 | 13 |
| Appendix A–B | 训练/评测细节、输入反转示例 | 02、06、10 |

## 01 | 背景：公开集合的三波浪潮

这篇论文的 Figure 2 是一张很好的地图。它把 2020–2022 年的公开指令微调集合按时间排开，标出基座、规模、训练 prompt、任务数和核心方法。把这张图读一遍，就知道 Flan 2022 站在什么位置。

| 时间 | 集合 | 基座 / 规模 | 训练 prompt | 任务数 |
|---|---|---|---|---|
| 2020.05 | UnifiedQA | RoBERTa 110–340M | zero-shot | 46 |
| 2021.04 | CrossFit | BART 140M | few-shot | 115 |
| 2021.04 | Natural Instructions v1 | BART 140M | zero-shot/few-shot | 61 |
| 2021.09 | Flan 2021 | LaMDA 137B | zero-shot/few-shot | 62 |
| 2021.10 | P3 / T0 | T5-LM 3–11B | zero-shot | 62 |
| 2021.10 | MetaICL | GPT-2 770M | few-shot | 100 |
| 2021.11 | ExMix | T5 220M–11B | zero-shot | 72 |
| 2022.04 | Super-Natural Instructions | T5-LM/mT5 11–13B | zero-shot/few-shot | 1,556 |
| 2022.10 | GLM-130B | GLM 130B | few-shot | 65 |
| 2022.11 | xP3 | BLOOM/mT5 13–176B | zero-shot | 53 |
| 2022.12 | Unnatural Instructions | T5-LM 11B | zero-shot | 约 20 |
| 2022.12 | Self-Instruct | CPT-3 175B | zero-shot | 未公开 |
| 2022.12 | OPT-IML Bench | OPT 30–175B | zero-shot/few-shot/CoT | 约 2,067 |
| 2022.10 | Flan 2022（本文） | T5-LM/PaLM 10M–540B | zero-shot/few-shot/CoT | 1,836 |

（表中任务数按 Figure 2 的标注；不同工作对“任务”的定义不同，数字只能作量级参考。方法标签放在下一段，避免表格在手机上过宽。）

这些集合的方法贡献可以并排看：UnifiedQA 把任务统一成 QA 格式；CrossFit 做跨任务 few-shot；Natural Instructions 写详细的 k-shot 指令；Flan 2021 强调模板多样性；P3 加模板多样性 + 输入反转；MetaICL 用输入反转 + noisy channel；ExMix 把多任务当预训练；Super-Natural Instructions 加详细 k-shot + 多语言；GLM-130B 加预训练 + 双语；xP3 做大规模多语言；Unnatural Instructions 和 Self-Instruct 用合成数据；OPT-IML 把模板多样性、输入反转、多语言合在一起；Flan 2022 则在此之上加 CoT 和混合 prompt。

这张表可以分成三波。

**第一波**是“把 NLP 任务集合起来，写成指令”。Natural Instructions、Flan 2021、P3 都在做这件事：收集大量数据集，给每个数据集写模板，让模型在 zero-shot 指令上训练，再迁移到没见过的任务。MetaICL 走的是另一条路：不给指令，给几条输入输出示例，训练模型“在上下文里学会任务”，也就是 few-shot prompting。这一波已经发现两个规律：任务和模板的多样性会带来规模收益；把输入输出反过来，可以造出新任务。

**第二波**是“把集合做大、做多语言、加思维链”。Super-Natural Instructions 把任务数推到 1,500 以上；xP3 把多语言指令微调做成大规模资源；Flan 2022 和 OPT-IML 则把前面的集合（以及集合的集合）合并，再加上 CoT 数据。论文说，Flan 和 OPT-IML 已经覆盖了此前集合里的大部分任务，所以“再收集更多任务”本身的边际收益在下降，方法细节变得更重要。

**第三波**是两条新方向：合成数据（Unnatural Instructions、Self-Instruct）和人类反馈（InstructGPT、Sparrow、Constitutional AI）。这篇论文明确不碰人类反馈，理由有两个：人类反馈数据远不如指令数据公开，而且往往和具体模型绑定；仅靠指令泛化，就已经能在开放任务和传统 NLP 指标上带来提升。作者把人类反馈视为“可以叠加在指令微调之上的下一层”，而不是这篇论文要解决的问题。

这也解释了论文为什么只做开源集合。GPT-3、InstructGPT 的数据不公开，社区无法复现和拆解；这篇论文把任务、模板、方法都开放出来，目的是让“指令微调”从少数实验室的工程变成可比较的研究对象。

但“公开”还不够，还需要一把同样的尺子。此前的工作往往在不同模型、不同任务集、不同评测上报告结果：Flan 2021 用 137B LaMDA，T0 用 11B T5，OPT-IML 用 30B/175B OPT。模型、预训练数据、tokenizer 都不一样，直接比分数没有意义。这篇论文的做法是：**固定 T5-XL 3B 和预训练 checkpoint，只换数据集合与训练方法。** 这是它最重要的方法论选择，也是后面所有数字的前提。

![公开指令微调集合的时间线](images/fig01-collections-timeline.png)

*图 1：公开指令微调集合的三波浪潮。第一波把任务写成指令，第二波把集合做大、做多语言、加 CoT，第三波转向合成数据与人类反馈；Flan 2022 是第二波的集大成者。*

在进入逐项消融之前，先把四个方法摆在一起。它们不是四个“越多越好”的开关，而是四种不同的数据组织方式；后面的 Table 1 正是把它们逐个拿掉，看各自的边际贡献。

![四个设计决定](images/fig02-four-methods.png)

*图 2：四个设计决定——混合 prompt、任务规模化、输入反转、数据源配平。它们改善不同指标，不能互相替代；模板工程可能是第五个因素，但论文没有专门消融。*

## 02 | 实验设置：一把尺子量所有配方

论文的基座是 T5-LM adapted，也就是带 prefix language model 目标的 T5；所有消融都用 XL 3B，除非特别说明。训练用 T5X，指令微调的细节沿用 Chung et al. (2022)。作者解释了为什么选 3B：它足够大，能看出方法差异；又足够小，可以跑大量系统消融。这个选择很务实，但也决定了结论的边界——论文没有在 PaLM 540B 上重复这套消融。

评测分三组：

| 评测套件 | 包含 | 作用 | 口径提醒 |
|---|---|---|---|
| Held-In | BoolQ、ARC Easy、ARC Challenge、AI2 Middle School Science、ANLI R1/R2/R3、RTE | 训练集合里出现过的任务，衡量“保持” | 不是训练准确率，是验证集；不能当泛化 |
| CoT | GSM8K、StrategyQA、SVAMP、ASdiv、CommonsenseQA | 需要逐步推理的任务 | 5 个验证集；训练里有 CoT 数据 |
| Held-Out | MMLU 57 个考试、BBH 23 个任务 | 训练集合里没有的任务，衡量“迁移” | MMLU 已从 SNI 中删除；BBH 按集合设计留出 |

三个细节值得先记住。

第一，**Held-In 不是“见过这个数据集”那么简单。** 论文保证每次任务子集采样都包含 Held-In 任务，所以 Held-In 衡量的是“模型在加入大量新任务后，还能不能保持原有任务的表现”。它和 Held-Out 是两种能力：前者是保持，后者是迁移。后面 Figure 4 会出现二者分道扬镳的现象，根子就在这里。

第二，**Held-Out 不等于“预训练没见过”。** 论文把 MMLU 从 Super-Natural Instructions 部分删除，确保它不在指令微调集合里；但 T5 的预训练语料里有没有 MMLU 相关内容，论文没有做污染分析。BBH 也一样。所以“Held-Out”准确的说是“不在指令微调集合里”，不是“模型从未见过”。

第三，**Table 1 每个单元格是 zero-shot / few-shot 两个数。** 例如 `73.8 / 74.8` 不是两个模型，而是同一个模型在两种推理设置下的分数。读表时不要把斜杠两边混在一起，也不要把某一列的 zero-shot 和另一列的 few-shot 直接比。

论文的主表是 Table 1。它分上下两部分：上半部分是方法消融，从 Flan 2022 里逐个扣掉 CoT、输入反转、配平、few-shot 模板；下半部分是集合对比，用同样的 T5-XL 3B 分别训练 Flan 2021、P3++、Super-Natural Instructions，再加上 OPT-IML 和 GLM 的公开数字。所有数字都是 Held-In、CoT、MMLU、BBH、BBH-CoT 五个指标各自的任务平均。

论文没有报告误差棒，也没有多种子方差；主表是单次运行的任务平均。这一点很重要：后面看到 +0.1、+0.0 这类差异时，不要当成稳定效应；看到 +8、+17 这类差异时，才可以讨论趋势。

![评测设置](images/fig03-eval-setup.png)

*图 3：三组评测。Held-In 衡量对已见任务的保持，CoT 衡量推理格式，Held-Out（MMLU、BBH）衡量对新任务的迁移；Table 1 的每个单元格再分成 zero-shot / few-shot 两个数。*

## 03 | 总账：Table 1 怎么读

先把主表完整摆出来。斜杠左边是 zero-shot，右边是 few-shot。

| 模型 | Held-In | CoT | MMLU | BBH | BBH-CoT |
|---|---|---|---|---|---|
| T5-XL Flan 2022 | 73.8 / 74.8 | 35.8 / 34.1 | 50.3 / 52.4 | 26.2 / 39.3 | 33.9 / 35.2 |
| − CoT | 73.3 / 73.2 | 28.8 / 24.6 | 47.5 / 46.9 | 18.2 / 30.0 | 18.2 / 12.0 |
| − Input Inversion | 73.8 / 74.1 | 32.2 / 23.5 | 41.7 / 41.2 | 18.4 / 24.2 | 15.7 / 13.0 |
| − Mixture Balancing | 71.2 / 73.1 | 32.3 / 30.5 | 45.4 / 45.8 | 15.1 / 24.3 | 13.8 / 15.4 |
| − Few Shot Templates | 72.5 / 62.2 | 38.9 / 28.6 | 47.3 / 38.7 | 27.6 / 30.8 | 18.6 / 23.3 |
| T5-XL Flan 2021 | 68.4 / 56.3 | 24.6 / 22.7 | 41.4 / 34.8 | 28.1 / 28.3 | 26.0 / 26.9 |
| T5-XL P3++ | 70.5 / 62.8 | 25.6 / 25.6 | 46.1 / 34.1 | 26.0 / 30.8 | 23.4 / 26.1 |
| T5-XL Super-Natural Inst. | 50.3 / 42.2 | 13.8 / 14.3 | 35.6 / 31.1 | 10.4 / 15.6 | 8.0 / 12.5 |
| GLM-130B† | – | – | – / 44.8 | – | – |
| OPT-IML-Max 30B† | – | – | 46.3 / 43.2 | – / 30.9 | – |
| OPT-IML-Max 175B† | – | – | 49.1 / 47.1 | – / 35.7 | – |
| Flan 2022 − 次优 3B | +3.3 / +12.0 | +10.2 / +8.5 | +4.2 / +17.6 | −1.9 / +8.5 | +7.9 / +8.3 |

（† 为论文引用 OPT-IML 与 GLM-130B 的公开结果，不是作者自己训练；横杠表示未报告。）

先看下半部分的集合对比。Flan 2022 在 10 个 zero-shot/few-shot 单元格里赢了 9 个，唯一输的是 **zero-shot BBH**：26.2，低于 Flan 2021 的 28.1，差 1.9。论文没有回避这个负结果，表里直接写了 −1.9。除此之外，差距从 +3.3 到 +17.6：

| 指标 | Flan 2022 | 次优 3B | 差值 | 次优是谁 |
|---|---|---|---|---|
| Held-In zero-shot | 73.8 | 70.5 | +3.3 | P3++ |
| Held-In few-shot | 74.8 | 62.8 | +12.0 | P3++ |
| CoT zero-shot | 35.8 | 25.6 | +10.2 | P3++ |
| CoT few-shot | 34.1 | 25.6 | +8.5 | P3++ |
| MMLU zero-shot | 50.3 | 46.1 | +4.2 | P3++ |
| MMLU few-shot | 52.4 | 34.8 | +17.6 | Flan 2021 |
| BBH zero-shot | 26.2 | 28.1 | −1.9 | Flan 2021 |
| BBH few-shot | 39.3 | 30.8 | +8.5 | P3++ |
| BBH-CoT zero-shot | 33.9 | 26.0 | +7.9 | Flan 2021 |
| BBH-CoT few-shot | 35.2 | 26.9 | +8.3 | Flan 2021 |

这张表把“3–17%”拆开了。论文摘要说“3-17%+”，正文说“zero-shot 多数 +3–10%，few-shot +8–17%”；但具体到单元格，zero-shot 有 −1.9，也有 +10.2。所以正确的读法是：**3–17% 是一个跨指标、跨设置的范围，不是每个指标都涨 3–17%。** 如果有人只引用 +17.6，你要知道那是 few-shot MMLU；如果有人只引用 −1.9，你也要知道那是 zero-shot BBH。

再看 3B 对 30B/175B 的比较：

| 模型 | 规模 | MMLU zero | MMLU few | BBH few |
|---|---|---|---|---|
| Flan 2022（T5-XL） | 3B | 50.3 | 52.4 | 39.3 |
| OPT-IML-Max 30B | 30B | 46.3 | 43.2 | 30.9 |
| OPT-IML-Max 175B | 175B | 49.1 | 47.1 | 35.7 |
| GLM-130B | 130B | – | 44.8 | – |

在 MMLU 的两个设置和 BBH few-shot 上，3B 的 Flan 2022 都超过了 30B/175B 的 OPT-IML-Max。这个结果很醒目，但必须加三个限定：第一，OPT-IML 的 BBH zero-shot 没有报告，不能比较；第二，这是跨模型比较，OPT 和 T5 的预训练数据、架构、tokenizer 都不同；第三，3B 与 175B 的“58 倍”是参数量比，不是算力比。论文自己在 §3.6 也承认，这些差异可能来自预训练、模型架构和指令微调的任何组合。

所以，真正干净的结论是上半部分：**同一个 T5-XL 3B，Flan 2022 的配方比此前公开集合的配方更好。** 跨模型的 3B 胜 175B 是一个有传播力的观察，但不是因果实验。

## 04 | 方法一：混合 prompt 设置

第一个设计决定，是把 zero-shot、few-shot、CoT 三种 prompt 设置混在一起训练。

此前的公开集合大多“只针对一种设置”：Flan 2021、T0、Natural Instructions 主要用 zero-shot 模板；MetaICL 用 few-shot 示例；Super-Natural Instructions 两者都有，但格式自成一套。直觉上，如果训练时只见过 zero-shot，模型在 few-shot 推理时可能不适应；反过来也一样。所以作者原本预期，混合训练会带来“此消彼长”的 trade-off，尤其对 3B 这种小模型。

结果相反：混合训练在两种设置上都更好。论文 Figure 3 给出两个面板（Held-In、Held-Out MMLU），每个面板两条曲线；横轴是训练时 few-shot 模板的比例：

- 只加 **5%** 的 few-shot 模板，zero-shot 表现就明显上升；
- 加 **10% 以上**的 zero-shot 数据，few-shot 表现也会上升；
- Held-In 和 Held-Out 的峰值都落在 **10–90%** 的 few-shot 比例之间，但都高于“只用一种设置”。

论文没有给出 Figure 3 的逐点数值，只给了趋势和峰值区间。这点要注意：不要从图上读出一个精确的“最佳比例”，它不是一个可以照搬的超参数。

Table 1 里，把 few-shot 模板整个去掉（− Few Shot Templates），变化是这样的：

| 设置 | Held-In | CoT | MMLU | BBH | BBH-CoT |
|---|---|---|---|---|---|
| Flan 2022 完整 | 73.8 / 74.8 | 35.8 / 34.1 | 50.3 / 52.4 | 26.2 / 39.3 | 33.9 / 35.2 |
| − Few Shot Templates | 72.5 / 62.2 | 38.9 / 28.6 | 47.3 / 38.7 | 27.6 / 30.8 | 18.6 / 23.3 |
| 变化（zero / few） | −1.3 / −12.6 | +3.1 / −5.5 | −3.0 / −13.7 | +1.4 / −8.5 | −15.3 / −11.9 |

这张表里有一个容易被忽略的细节：去掉 few-shot 模板后，**zero-shot CoT 和 zero-shot BBH 反而略高**（38.9 vs 35.8；27.6 vs 26.2）。这说明混合训练不是“每一格都涨”；它主要买的是 few-shot 的鲁棒性，代价是少数 zero-shot 指标的小幅波动。论文的结论“both settings 都更好”是整体和曲线意义上的，不是每个单元格都成立。

为什么混合有效？论文没有给机制证明，但可以从数据格式上理解：

1. **减少训练/推理的格式错配。** 如果训练只见过“指令 + 输入”，推理时给几条示例，输入分布就变了；混合训练让模型见过两种格式。
2. **让模型学会“从示例中推断任务”。** few-shot 模板把“示例 → 输出”的映射写进训练数据，模型不只学任务，还学“怎么用示例”。
3. **CoT 数据教的是推理格式，不只是答案。** 论文把 CoT 作为单独一类训练数据；Table 1 里去掉 CoT，CoT 指标从 35.8/34.1 掉到 28.8/24.6，BBH-CoT 从 33.9/35.2 掉到 18.2/12.0，幅度最大。

工程上，这条结论很直接：**不要只针对一种 prompt 设置造数据。** 哪怕你的线上主要是 zero-shot，混入 5–10% 的 few-shot 模板也可能有帮助；反过来，如果你主要做 few-shot，混入一部分 zero-shot 数据同样有价值。比例不需要精确到个位数，10–90% 的宽区间都行，但要有。

![混合 prompt 设置](images/fig04-mixed-prompts.png)

*图 4：混合 zero-shot 与 few-shot 模板的示意。少量 few-shot 模板就能抬高 zero-shot，少量 zero-shot 数据也能抬高 few-shot；峰值落在 10–90% 的宽区间。原图只给趋势，不给逐点数值。*

## 05 | 方法二：任务规模化

第二个设计决定，是把任务数从 8 个一路加到 1,836 个。

论文用 T5 家族的五个尺寸（Small、Base、Large、XL、XXL），在随机抽取的任务子集上训练：8、25、50、100、200、400、800，以及全部 1,836 个。每次抽样都保证包含 Held-In 任务，这样才能观察“加入更多任务后，原有任务还能不能保持”。

结果分成两条曲线，方向相反：

| 观察 | 现象 | 解释 | 边界 |
|---|---|---|---|
| Held-In | 在约 200 个任务附近见顶，之后下降；大模型见顶更晚、下降更少 | 容量被更多任务分摊，已见任务的精度被稀释 | 任务不是越多越好；要监控已见任务 |
| Held-Out | 随任务数近似 log-linear 上升，到 1,836 个最高 | 任务多样性提升迁移能力 | 只有 Small 在 1,836 之前见顶；更大的模型还在涨 |
| 模型规模 | 同一任务数下，越大的模型越高；大模型从更多任务中获益更多 | 容量更大，能容纳更多任务 | 示意曲线是趋势，不是逐点数值 |

这个“Held-In 见顶、Held-Out 继续涨”的分叉，是论文最值得记住的发现之一。它说明“更多任务”不是一个单一的好事：对已经会做的任务，过多任务可能带来负迁移或容量竞争；对没见过的任务，更多任务仍然在提供多样性。论文的解释是容量：小模型把容量用来记住更多任务，留给“学会新任务”的余量就少了；大模型容量更大，能同时容纳。

但这个解释是假设，不是证明。论文没有做逐层容量分析，也没有分离“任务数量”和“任务多样性”。Figure 4 的横轴是任务数，但不同任务子集的来源、难度、领域并没有控制；所谓“随机抽取”也可能带来分布波动。

还有一个必须指出的内部不一致：§3.3 开头写任务子集是“8, 25, 50, 100, 200, 400, 800, all 1873”，后文又说“all 1836 tasks”，Figure 2 也标 1,836。**1,873 与 1,836 在论文里同时出现，作者没有解释。** 引用时建议用 1,836（与 Figure 2 和摘要一致），并注明正文另有一处 1,873。

论文还提醒：这个分析假设“所有任务都被平等定义和计数”。但 §3.5 会说明，并非所有数据源都同样有益；Super-Natural Instructions 的任务很多，但格式独特，可能饱和。所以“任务数超过 1,800 还会继续涨”这个外推要谨慎——它只在“任务多样性和质量不变”的假设下成立。

工程上，这条结论可以压成两句话：**如果你关心的是已见任务的保持，任务不是越多越好，约 200 个附近可能是一个甜点；如果你关心的是新任务迁移，任务数在 1,800 以内仍然值得加，但要同时看来源配比和质量。**

![任务规模化](images/fig05-task-scaling.png)

*图 5：任务数与模型规模的双面板示意。左图 Held-In 在约 200 个任务后回落，大模型见顶更晚、回落更少；右图 Held-Out MMLU 随任务数近似 log-linear 上升，只有 Small 提前见顶。按论文 Figure 4 的趋势重绘，不是逐点数据。*

## 06 | 方法三：输入反转

第三个设计决定，是把输入输出反过来，造出新任务。

设原始监督样本是 (x, y)。输入反转就是训练模型从 y 生成 x。论文举了几个例子：

- 问答：原本是“给问题 x，生成答案 y”；反转后是“给答案 y，生成问题 x”；
- 对话：原本是“给对话历史，生成下一轮”；反转后是“给当前轮，生成之前的对话历史”；
- 程序合成：原本是“给代码问题，生成代码”；反转后是“给代码，生成它解决的问题”；
- 思维链：把 query、answer、explanation 三元组做各种排列，至少让其中一个出现在输出里。

这不是这篇论文的发明。P3 把这类模板叫“prompts not intended for the original task”，MetaICL 叫“noisy channel”。但此前的工作没有在“上百个数据源、上千个任务”的规模上检验它是否还有用；这篇论文补上了这个检验。

做法是：对 Flan 2022 里尚未包含反转的数据集（对话、程序合成、CoT），生成反转任务，按 **30%** 的比例混入——每 10 条常规样本配 3 条反转样本。这个比例是作者为了简单起见选的，大致对齐此前工作，没有做扫描。

Table 1 的结果很清楚：输入反转对 Held-In 几乎没用，对 Held-Out 很有用。

| 设置 | Held-In | CoT | MMLU | BBH | BBH-CoT |
|---|---|---|---|---|---|
| Flan 2022 完整 | 73.8 / 74.8 | 35.8 / 34.1 | 50.3 / 52.4 | 26.2 / 39.3 | 33.9 / 35.2 |
| − Input Inversion | 73.8 / 74.1 | 32.2 / 23.5 | 41.7 / 41.2 | 18.4 / 24.2 | 15.7 / 13.0 |
| 变化（zero / few） | 0.0 / −0.7 | −3.6 / −10.6 | −8.6 / −11.2 | −7.8 / −15.1 | −18.2 / −22.2 |

Held-In 的 zero-shot 没变，few-shot 只掉 0.7；但 MMLU 掉 8.6/11.2，BBH 掉 7.8/15.1，BBH-CoT 掉 18.2/22.2。也就是说，输入反转买的是**迁移**，不是**保持**。这和第 5 节的“Held-In 见顶、Held-Out 继续涨”是同一个逻辑：能帮助模型处理新任务的东西，往往不会让它在旧任务上更高分。

为什么反转有用？一个直观解释是：它强迫模型学习输入和输出之间的双向关系，而不是背一个固定的“x → y”映射。问答的反转要求模型理解“什么样的答案对应什么样的问题”；对话的反转要求模型理解“当前轮和历史的依赖”；程序合成的反转要求模型理解“代码和问题描述”的对应。这些能力在遇到新任务时更容易迁移。

但这条结论也有边界。第一，30% 是启发式，不是最优；论文没有比较 10%、50%、100%。第二，不是所有任务都能反转：分类任务反转后可能变成“给标签生成文本”，质量参差；生成任务反转后可能变成“给长文本生成短问题”，难度变化很大。第三，反转数据的模板和格式很重要；论文只说了“为剩余数据集生成反转”，没有展开每个任务的模板质量。第四，Table 1 的 −Input Inversion 是“去掉反转”，不是“反转单独训练”，所以它和混合 prompt、配平有交互，不能把 8.6 个点全归给反转。

工程上，输入反转是一个便宜的数据增广：不需要新标注，只需要写反向模板。但要做三件事：选可反转的任务、控制比例、检查反转样本的质量。30% 可以作为起点，不要当成定律。

![输入反转](images/fig06-input-inversion.png)

*图 6：输入反转的三种例子。问答从“问题 → 答案”变成“答案 → 问题”，对话从“历史 → 下一轮”变成“当前轮 → 历史”，CoT 对 query/answer/explanation 做排列；论文按 30% 混入。*

## 07 | 方法四：数据源配平

第四个设计决定，是给不同数据源分配权重。

Flan 2022 不是一堆平等的数据集，而是几个来源的混合：Flan 2021、T0-SF（P3++ 里不在 Flan 2021 的部分，SF = sans Flan）、Super-Natural Instructions、CoT、Dialog、Program Synthesis。每个来源的任务数、样本数、格式都不同。如果按样本数等权采样，大来源会淹没小来源；如果按任务数等权，任务多的来源又会占主导。

论文用留一法（leave-one-source-out）来排序：从等权混合里每次去掉一个来源，看三个指标怎么变。

| 训练混合 | Held-In | CoT | MMLU |
|---|---|---|---|
| All（等权） | 64.9 | 41.4 | 47.3 |
| All − Flan 2021 | 55.3 | 38.6 | 45.7 |
| All − T0-SF | 63.2 | 43.4 | 44.7 |
| All − Super-Natural Inst. | 65.9 | 42.2 | 46.8 |
| All − CoT | 65.6 | 29.1 | 46.8 |
| All − Program Synthesis | 66.9 | 42.3 | 46.8 |
| All − Dialog | 65.4 | 40.3 | 47.1 |
| All（加权） | 66.4 | 40.1 | 48.1 |

从 MMLU 看，最重要的来源是 **Flan 2021**（去掉后 47.3 → 45.7）和 **T0-SF**（47.3 → 44.7），其次是 Super-Natural Instructions 和 CoT（都到 46.8），最后是 Dialog 和 Program Synthesis（47.1 和 46.8）。这个排序大致对应作者最终采用的权重：Flan 2021 约 46%（实际是 Muffin，含 Flan 2021 + 对话/程序合成），P3 约 28%，SNI 约 25%，其余来源权重很小。

但“重要性”是指标依赖的。看 CoT 列：去掉 CoT 数据，CoT 指标从 41.4 掉到 29.1，跌幅 12.3，是所有来源里最大的；可它在 MMLU 上只掉 0.5（47.3 → 46.8）。看 Held-In 列：去掉 Flan 2021 掉 9.6，去掉 Program Synthesis 反而涨 2.0。**同一个来源，在不同指标上的作用可以相反。** 所以“哪个来源最重要”没有唯一答案，要看你优化什么。

等权 vs 加权的对比也很有意思：

| 指标 | All（等权） | All（加权） | 变化 |
|---|---|---|---|
| Held-In | 64.9 | 66.4 | +1.5 |
| CoT | 41.4 | 40.1 | −1.3 |
| MMLU | 47.3 | 48.1 | +0.8 |

加权让 Held-In 和 MMLU 更好，但 CoT 掉了 1.3。这不是“加权全面更好”，而是一次取舍：作者把权重往 Flan 2021/P3 倾斜，换来了更广的任务覆盖和 MMLU，代价是 CoT 数据的相对权重下降。论文没有报告权重搜索的完整过程，只说“用留一法缩小搜索空间，再用实践者直觉定权重”。这句话很诚实，也说明这套权重不是最优解，而是一个可用的起点。

与 OPT-IML 的对比也值得记一笔。论文估计，在 OPT-IML 的 2,207 个任务里，约 94%（2,067 个）也出现在 Flan 2022 里（按 OPT-IML 的任务定义，不去重）。任务重叠这么高，为什么分数差？作者认为最大差异可能在**模板工程**：指令放在 few-shot 示例之前还是之后、示例之间的分隔符、选择题选项的格式、选项是否出现在输入或示例里。这些细节没有专门的消融，作者说“没有做多轮迭代的对照实验，但反复看到性能提升”。这是一个重要的未解因素：它提醒我们，指令微调的差异不只在“用了哪些任务”，还在“任务怎么写”。

还有一个版本细节：Appendix A.1 注明，论文实验用的是比最终发布版稍早的 Flan 2022 集合，模板有少量改进。复现时如果直接用发布版，数字可能有小幅差异；引用具体分数时，要注明是论文实验版还是发布版。

工程上，数据源配平可以这样做：先用留一法排序来源，再按目标指标定权重；不要按样本数等权；给 CoT 这种“任务少但格式关键”的来源保留固定配额；监控每个来源的边际收益，防止一个大来源饱和。论文的 46/28/25 是一个参考，不是标准答案。

![数据源配平](images/fig07-source-balance.png)

*图 7：留一法的 MMLU 结果。去掉 Flan 2021 或 T0-SF 掉得最多，去掉 Dialog/Program Synthesis 影响最小；但换到 CoT 指标，去掉 CoT 数据的跌幅最大。来源的重要性取决于你优化哪个指标。*

## 08 | 起点账：指令微调模型更适合做单任务微调

论文的第二个主结果，不在“零样本”，而在“微调起点”。

在实际应用里，大多数人不是拿一个通用模型直接零样本上线，而是拿它做单任务微调（single-task finetuning）。此前的研究已经知道，中间任务微调或多任务微调可以帮下游任务；但“指令微调后的模型作为起点”这件事，还没有被系统研究。论文设计了三种设置：

1. **T5 → FT**：直接用 T5-XL 在目标任务上微调，这是传统基线（蓝色）；
2. **T5 → Flan**：用 Flan-T5，不再微调，直接评测（米色）；
3. **T5 → Flan → FT**：先用 Flan-T5 做起点，再在目标任务上微调（红色）。

在 12 个任务上（7 个 Held-In、5 个 Held-Out），红色在 12 个任务上都不低于蓝色，多数更高。绿色数字是红色减蓝色的提升：

| 任务 | 类型 | Flan→FT 相对 T5→FT 的提升 |
|---|---|---|
| ANLI | Held-In | +4.0 |
| ARC | Held-In | +8.7 |
| BoolQ | Held-In | +2.7 |
| CosmosQA | Held-In | +1.0 |
| RTE | Held-In | +7.8 |
| SQuAD v2 | Held-In | +2.4 |
| AI2 Science | Held-In | +16.7 |
| CondaQA | Held-Out | +2.6 |
| CxC | Held-Out | +0.0 |
| MedNLI | Held-Out | +0.1 |
| PubmedQA | Held-Out | +2.3 |
| WANLI | Held-Out | +1.6 |

这张表里，AI2 Science 的 +16.7 最醒目，ARC +8.7、RTE +7.8、ANLI +4.0 也很明显；CxC、MedNLI 的提升接近 0，WANLI 也只有 +1.6。论文的说法是“Pareto 改善”：在测试的 12 个任务上，Flan→FT 没有比 T5→FT 更差，且多数更好。注意“Pareto”的范围是这 12 个任务，不是所有 NLP 任务；+0.0 和 +0.1 也不该当成稳定收益。

更有意思的是米色柱：**在某些任务上，Flan-T5 不再微调就超过了 T5 微调。** 一个清楚的例子是 PubmedQA：米色约 53，蓝色约 47，红色约 50。论文的解释是，当目标任务的微调数据有限时，指令微调带来的通用能力可以补上数据不足。这个现象不是普遍规律：在 ANLI、BoolQ、CosmosQA、SQuAD v2 等任务上，米色低于蓝色。所以它更像“数据少、任务接近指令格式”时的一种可能，而不是默认结论。

第二个好处是收敛速度。Figure 6 在 5 个 Held-Out 任务上画了微调曲线：Flan-T5 作为起点，通常用更少的步数达到更高的准确率，峰值也更高。论文没有给出“少多少步”的统一数字，因为每个任务的曲线不同；但方向是一致的。作者用这个结果论证“绿色 AI”：指令微调本身比单任务微调贵，但它是一次性成本；如果把它作为标准起点，可以在大量下游任务上省掉反复的微调步数。这个账要整体算，不能只看单次微调。

这里要加三个限定。第一，单任务微调的超参数是固定的：100,000 步、恒定学习率 0.001、dropout 0.1、batch 128 条 512 token 序列；没有为 T5 和 Flan-T5 分别调参。如果基线调得更好，提升可能缩小。第二，训练数据少于 1K 的任务报了 3 个随机种子的平均，其他任务没有多种子；+0.0/+0.1 这类差异的方差未知。第三，论文只测了 T5-XL 3B；更大的模型、更小的模型、decoder-only 模型是否同样受益，需要另做实验。

工程上，这条结论可以这样用：**如果你已经有一个指令微调 checkpoint，先试它作为单任务微调的起点，再试原始预训练模型；同时比较“零样本直接用”和“微调后使用”。** 在数据少、任务格式接近指令的任务上，前者可能省掉一轮微调；在数据多、任务特殊的任务上，微调仍然必要，但起点更好通常会带来更快收敛。

![单任务微调](images/fig08-single-task.png)

*图 8：左图是 12 个任务上 Flan→FT 相对 T5→FT 的提升，AI2 Science +16.7、ARC +8.7、RTE +7.8 最明显；右图是收敛示意，Flan-T5 起点通常用更少步数达到更高峰值。右图按论文 Figure 6 的趋势重绘，不是逐点数据。*

## 09 | 为什么有效：六条解释与证据强度

论文没有提出统一理论，但可以把它的解释拆成六条，并按证据强度排序。

| 解释 | 机制 | 证据 | 强度 |
|---|---|---|---|
| 任务多样性 | 见过更多任务和来源，更容易迁移到新任务 | 集合对比 9/10 胜；任务规模化 Held-Out log-linear；留一法来源排序 | 强 |
| 格式多样性 | 混合 zero-shot/few-shot/CoT，减少训练与推理的格式错配 | Figure 3；−Few Shot Templates 的 few-shot 大跌 | 强 |
| 输入反转 | 把 (x,y) 反过来，扩充任务空间，强迫学习双向关系 | −Input Inversion 的 Held-Out 大跌，Held-In 不变 | 中偏强 |
| 数据源配平 | 防止大来源淹没小来源，保留 CoT 等关键格式 | −Mixture Balancing 全面下跌；等权 vs 加权 | 中 |
| 容量 | 3B 足够大，能同时容纳多任务与指令跟随；更大模型收益更多 | Figure 4 的模型尺寸曲线 | 中偏弱（假设） |
| 模板工程 | 指令位置、分隔符、选项格式等细节影响很大 | 与 OPT-IML 的定性对比；无专门消融 | 弱（定性） |

前两条是论文的主证据：任务多样性和格式多样性都有多组实验支撑。输入反转的证据也很直接：去掉它，Held-Out 掉得比 Held-In 多得多，符合“增强迁移”的预期。数据源配平的证据是留一法和等权/加权对比，但它依赖具体指标，强度中等。容量解释是作者用来解释 Figure 4 的假设，没有独立验证。模板工程是作者认为最可能解释“任务高度重叠但分数不同”的因素，但论文明确说没有做专门消融，所以只能算定性观察。

把这篇论文放回研究脉络，它的位置很清楚：

- **相对 Flan 2021**：Flan 2021 证明了“指令微调可以跨任务簇零样本”；这篇论文证明“同一个基座下，数据配方还能再挤出 3–17 个点”，并把配方拆成四个可操作的决定。
- **相对 T0/P3**：T0 证明了 11B 也能做零样本指令微调；这篇论文用 3B 做系统消融，强调混合 prompt 和配平，而不是只堆模板。
- **相对 OPT-IML**：OPT-IML 是最接近的同期工作，任务重叠约 94%；这篇论文认为差异主要在模板和混合 prompt 格式，而不是任务集合本身。
- **相对 InstructGPT**：InstructGPT 在指令微调之上加人类反馈；这篇论文不碰人类反馈，专注“指令泛化”这一层。两者是上下游关系，不是替代关系。

论文的 Related Work 还梳理了四条线：预训练谱系（从 word2vec、BERT、T5 到 GPT-3/PaLM）、架构与预训练目标（decoder-only 与 encoder-decoder 的取舍；T5 的非顺序目标在 zero/few-shot 上更有优势）、参数高效微调（prompt tuning、LoRA 等可以与指令微调叠加）、对齐（指令微调是 alignment 的一环，但不等同于人类反馈）。这些线索解释了为什么 Flan 2022 选 T5 而不是 decoder-only，也提醒读者：指令微调的效果依赖预训练基座，不能把 3B 的结论直接搬到所有架构上。

## 10 | 局限与口径：读这篇论文要盯住的 14 件事

这篇论文的实验很扎实，但它的结论有明确边界。下面 14 条，是引用或落地前最该检查的。

| 局限或口径 | 影响 |
|---|---|
| 消融只在 T5-XL 3B 上做 | 没有 PaLM 540B 的逐项消融；规模结论不能直接外推到最大模型 |
| “Held-Out”不等于“预训练没见过” | MMLU 已从 SNI 删除，但 T5 预训练污染未分析；BBH 也没有污染分析 |
| Held-In 是“保持”，不是“泛化” | 它是训练集合内任务的验证集；Held-In 高不代表新任务强 |
| Table 1 是 zero-shot / few-shot 对 | 不要把斜杠两边混用，也不要把不同列的 zero/few 直接比 |
| “3–17%”是跨指标范围 | zero-shot BBH 是 −1.9；+17.6 是 few-shot MMLU；不是每个指标都涨 |
| “次优 3B”只含 T5-XL 集合 | 不含 OPT-IML 30B/175B；跨模型比较不是受控实验 |
| 3B vs 175B 是跨模型比较 | OPT 与 T5 的预训练、架构、tokenizer 不同；“58 倍”是参数量比，不是算力比 |
| 任务数 1,873 与 1,836 不一致 | 正文开头写 1,873，后文与 Figure 2 写 1,836；论文未解释 |
| 任务被假设为“平等计数” | 来源质量、难度、多样性没有量化；SNI 可能饱和 |
| 输入反转比例 30% 是启发式 | 没有 10%/50%/100% 的扫描；不是所有任务都可反转 |
| 数据源权重靠“实践者直觉” | 留一法只缩小搜索空间，不是完整优化；46% 实际是 Muffin |
| 主表没有误差棒/多种子 | 单次运行的任务平均；+0.1、+0.0 不应过度解读 |
| 单任务微调超参数固定 | 100k 步、LR 0.001、batch 128×512；基线调参后提升可能缩小 |
| Pareto 只在 12 个任务上 | 不是所有 NLP 任务；+0.0/+0.1 的方差未知 |

再展开三条最容易被忽略的。

**第一，Held-In 的“下降”不是灾难。** Figure 4 里 Held-In 在 200 个任务后回落，但这不代表模型变差；它代表模型把容量分给了更多任务。对实际部署来说，如果你只关心一个任务，应该用更少、更聚焦的任务集；如果你关心多任务通用性，Held-In 的小幅回落可能是值得的代价。论文没有给出“如何选任务数”的决策规则，只给了两条曲线的形状。

**第二，模板工程是一个“未测量的变量”。** 论文与 OPT-IML 的任务重叠约 94%，但分数差距不小；作者认为最大差异可能在模板：指令在示例前还是后、分隔符、选项格式。这些细节没有专门消融，所以“Flan 2022 比 OPT-IML 好”不能全归给四个方法；模板质量可能是第五个、甚至更大的因素。读这篇论文时，不要把“四个方法”当成完整配方；它只是被测量到的四个。

**第三，“3B 打败 175B”要带条件引用。** 准确的说法是：在 MMLU zero/few-shot 和 BBH few-shot 上，T5-XL 3B 的 Flan 2022 超过了 OPT-IML-Max 30B/175B；BBH zero-shot 没有可比的 OPT-IML 数字；这不是受控的参数量实验。把这个结果说成“3B 全面打败 175B”，会超出论文证据。

## 11 | 后视镜：Flan Collection 留下了什么

站在今天回看，这篇论文的遗产可以分三层。

**第一层是 checkpoint。** Flan-T5 系列成为开源社区最常用的指令微调起点之一；Flan-PaLM 则把同一套配方推到 540B，展示了任务数、模型规模、CoT 三条轴的规模化行为。今天很多 SFT 流水线仍然从 Flan-T5 或类似的指令微调模型开始，而不是从原始 T5 开始。

**第二层是数据配方。** 论文的四个方法——混合 prompt、任务规模化、输入反转、数据源配平——已经变成 SFT 数据的常见操作。尤其是“混合 zero-shot/few-shot/CoT”和“不要按样本数等权”这两条，在后来的对话模型、推理模型的数据配比里反复出现。输入反转则更像一个“便宜的增广技巧”：不是每个任务都用，但在数据有限、任务可逆时很好用。

**第三层是评测意识。** 论文把 Held-In 和 Held-Out 分开、把 zero-shot 和 few-shot 分开、把“次优 3B”和“175B”分开，这种“先固定变量再比较”的做法，比某个具体分数更有价值。它提醒我们：读任何“指令微调涨点”的论文，先问四个问题——基座是否相同？任务是否重叠？Held-Out 是否真的没在训练里？涨的是哪个 prompt 设置？

这篇论文没有覆盖的东西也很清楚：人类反馈、安全对齐、合成数据、数据质量筛选、长上下文、多模态。它是一篇“指令泛化”的论文，不是“通用助手”的论文。周边的 InstructGPT、DPO、RLAIF、Self-Instruct 等工作，补上了它没碰的部分；但“任务多样性 + 格式多样性 + 配平”的底层逻辑，仍然成立。

| 后续工作 | 与本文的关系 | 留下的问题 |
|---|---|---|
| Flan-PaLM（Chung et al., 2022） | 同一配方，三条规模化轴 | 540B 上的逐项消融；CoT 数据的最优配比 |
| InstructGPT（Ouyang et al., 2022） | 在 SFT 之上加 RLHF | 人类反馈与指令泛化的交互；对齐税 |
| OPT-IML（Iyer et al., 2022） | 同期最接近的集合 | 模板/混合格式的受控对比 |
| Self-Instruct / Unnatural Instructions | 合成数据扩任务 | 合成数据的质量、去重、难度配比 |
| 今天的 SFT 流水线 | 继承混合格式与配平 | 数据质量、去污染、评测饱和 |

## 12 | 工程清单：怎么把这套配方用起来

如果把论文的结论压成一份可执行清单：

| 环节 | 建议 |
|---|---|
| 何时用 | 需要多任务通用模型，或需要更好的单任务微调起点；不是任务专用数据的替代品 |
| 基座 | 从指令微调 checkpoint 开始（如 Flan-T5）；没有的话，从 T5-LM 开始做指令微调 |
| prompt 设置 | 混合 zero-shot、few-shot、CoT；不要只针对一种；few-shot 示例可用 2/3/5 条 |
| 任务规模 | 关心迁移就加到上千任务；关心保持就控制任务数，监控 Held-In 曲线 |
| 输入反转 | 对可逆任务做反转，按 30% 左右混入；先小规模验证质量 |
| 数据配平 | 用留一法排序来源；不要按样本数等权；给 CoT 保留固定配额 |
| 评测 | Held-In 与 Held-Out 分开；zero-shot 与 few-shot 分开；用 MMLU/BBH/CoT 多指标 |
| 部署 | 指令微调是一次性成本；单任务微调省步数；推理成本不变，要整体算账 |

一个训练样本可以长这样（zero-shot）：

```text
Instruction: Answer the question.
Input: Which element has the atomic number 1?
Target: Hydrogen
```

few-shot 模板则在前面放几条示例：

```text
Instruction: Answer the question.
Input: Which element has the atomic number 2?
Target: Helium
Input: Which element has the atomic number 3?
Target: Lithium
Input: Which element has the atomic number 1?
Target: Hydrogen
```

CoT 模板要求模型先写推理，再给答案：

```text
Instruction: Answer the question. Think step by step.
Input: A box has 3 red balls and 2 blue balls. How many balls in total?
Target: There are 3 red and 2 blue, so 3 + 2 = 5. The answer is 5.
```

输入反转则是把上面的输入输出对调，并配一条反向指令：

```text
Instruction: Write a question that has the following answer.
Input: Hydrogen
Target: Which element has the atomic number 1?
```

评测上，至少要做四件事：

- **按任务来源留出 Held-Out**，而不是只留出样本；同一来源的其他任务会泄漏格式；
- **同时报 zero-shot 和 few-shot**；两者的差距就是 prompt 敏感度；
- **同时报 Held-In 和 Held-Out**；前者看保持，后者看迁移；
- **和同基座、同尺寸的集合对比**；跨模型对比只能当参考。

部署上要记住：论文的“3B 胜 175B”是在特定指标上的跨模型观察，不是产品选型建议。选模型时还要看延迟、成本、领域适配、安全评估。指令微调能省的是下游微调步数，不是推理成本；这笔账要按总拥有成本算。

## 13 | 关键数字与口径速查

| 数字 | 出处 | 说明 |
|---|---|---|
| 3B | §3 | T5-XL；所有消融的固定基座 |
| 1,836 / 15M | Figure 2 | Flan 2022 任务数 / 样本数；正文另有一处 1,873 |
| 8 / 5 / 57 / 23 | §3、A.3 | Held-In / CoT / MMLU / BBH 的任务数 |
| 73.8 / 74.8 | Table 1 | Flan 2022 Held-In，zero-shot / few-shot |
| 35.8 / 34.1 | Table 1 | Flan 2022 CoT，zero-shot / few-shot |
| 50.3 / 52.4 | Table 1 | Flan 2022 MMLU，zero-shot / few-shot |
| 26.2 / 39.3 | Table 1 | Flan 2022 BBH，zero-shot / few-shot |
| 33.9 / 35.2 | Table 1 | Flan 2022 BBH-CoT，zero-shot / few-shot |
| +3.3 / +12.0 | Table 1 | Held-In 对次优 3B 的 zero/few 提升 |
| +10.2 / +8.5 | Table 1 | CoT 对次优 3B 的 zero/few 提升 |
| +4.2 / +17.6 | Table 1 | MMLU 对次优 3B 的 zero/few 提升 |
| −1.9 / +8.5 | Table 1 | BBH 对次优 3B 的 zero/few 提升（zero 为负） |
| +7.9 / +8.3 | Table 1 | BBH-CoT 对次优 3B 的 zero/few 提升 |
| 50.3 / 52.4 vs 49.1 / 47.1 | Table 1 | 3B Flan 2022 vs 175B OPT-IML 的 MMLU |
| 39.3 vs 35.7 | Table 1 | 3B Flan 2022 vs 175B OPT-IML 的 BBH few-shot |
| 64.9 / 41.4 / 47.3 | Table 2 | 等权混合的 Held-In / CoT / MMLU |
| 66.4 / 40.1 / 48.1 | Table 2 | 加权混合的 Held-In / CoT / MMLU |
| 30% | §3.4、B | 输入反转的混入比例（每 10 条常规配 3 条反转） |
| 94% / 2,067 / 2,207 | §3.6 | 与 OPT-IML 的任务重叠（按 OPT-IML 定义，不去重） |
| 46% / 28% / 25% | §3.6 | Flan 2022 的 Flan 2021 / P3 / SNI 权重；46% 实际是 Muffin |
| +16.7 / +8.7 / +7.8 | Figure 5 | 单任务 FT 提升：AI2 Science / ARC / RTE |
| +2.6 / +0.0 / +0.1 | Figure 5 | 单任务 FT 提升：CondaQA / CxC / MedNLI |
| 100k / 0.001 / 128×512 | A.2 | 单任务 FT 步数 / 学习率 / batch |

十二条口径提醒：

- **Table 1 的斜杠是 zero-shot / few-shot**，不是两个模型，也不是两个数据集；
- **“3–17%”是跨指标范围**，zero-shot BBH 是 −1.9，+17.6 是 few-shot MMLU；
- **“次优 3B”只含 T5-XL 集合**，不含 OPT-IML 30B/175B；
- **3B 胜 175B 是跨模型比较**，不是受控的参数量实验；
- **Held-Out 只是“不在指令微调集合里”**，不是“预训练没见过”；
- **Held-In 是保持，不是泛化**；它高不代表新任务强；
- **任务数 1,873 与 1,836 不一致**；引用用 1,836，并注明另一处；
- **输入反转 30% 是启发式**，不是最优比例；
- **数据源权重靠直觉**，留一法只缩小搜索空间；
- **主表没有误差棒**，+0.1/+0.0 不要过度解读；
- **单任务 FT 超参数固定**，基线调参后提升可能缩小；
- **Pareto 只在 12 个任务上**，不是所有 NLP 任务。

五个容易误读的数字：

- **+17.6**：这是 few-shot MMLU 对次优 3B（Flan 2021 的 34.8）的提升，不是对 175B 的提升；
- **−1.9**：这是 zero-shot BBH，Flan 2022 的 26.2 低于 Flan 2021 的 28.1；论文唯一输的单元格；
- **50.3 vs 49.1**：3B Flan 2022 与 175B OPT-IML 的 MMLU zero-shot 只差 1.2；真正拉开差距的是 few-shot（52.4 vs 47.1）；
- **1,836 / 1,873**：同一篇论文的两个任务数；Figure 2 和摘要用 1,836，§3.3 开头用 1,873；
- **+16.7**：这是单任务微调里 AI2 Science 的提升，不是 BoolQ，也不是零样本提升。

三个账本收尾。

**配方账。** 同一个 3B 基座，Flan 2022 在 10 个 zero-shot/few-shot 指标里赢了 9 个，差距 +3.3 到 +17.6；四个方法各管一段：混合 prompt 管 few-shot，CoT 管推理，输入反转管 Held-Out，配平管整体。配方不是“更多数据”，而是“更合理地组织数据”。

**规模账。** 任务数不是越多越好：Held-In 在约 200 个任务后回落，Held-Out 到 1,836 仍在涨；模型越大，越能容纳更多任务。规模和方法不是替代关系，而是互补关系：方法决定“同样的规模能到多高”，规模决定“同样的方法能到多大”。

**起点账。** 指令微调后的 checkpoint 是更好的单任务微调起点：12 个任务全部实现 Pareto 改善（没有更差，多数更好），多数任务收敛更快；在数据少的任务上，零样本 Flan-T5 甚至能超过 T5 微调。指令微调的一次性成本，可以摊到很多下游任务上。

如果只记一句话：

**Flan Collection 证明了指令微调的胜负不只在“用了多少数据”，更在“怎么混合、怎么反转、怎么配平、怎么评测”；这四个设计决定，比某个具体分数更值得带走。**

## 参考文献

1. Aghajanyan, A., Gupta, A., Shrivastava, A., Chen, X., Zettlemoyer, L., & Gupta, S. (2021). Muppet: Massive Multi-task Representations with Pre-Finetuning. EMNLP 2021.
2. Aribandi, V., Tay, Y., Schuster, T., Rao, J., Zheng, H. S., Mehta, S. V., et al. (2021). ExT5: Towards Extreme Multi-Task Scaling for Transfer Learning. arXiv:2111.10952.
3. Bach, S., Sanh, V., Yong, Z. X., Webson, A., Raffel, C., Nayak, N. V., et al. (2022). PromptSource: An Integrated Development Environment and Repository for Natural Language Prompts. ACL 2022 Demo.
4. Bai, Y., Jones, A., Ndousse, K., Askell, A., Chen, A., DasSarma, N., et al. (2022a). Training a Helpful and Harmless Assistant with Reinforcement Learning from Human Feedback. arXiv:2204.05862.
5. Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J., Jones, A., et al. (2022b). Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073.
6. Bommasani, R., Hudson, D. A., Adeli, E., Altman, R., Arora, S., von Arx, S., et al. (2021). On the Opportunities and Risks of Foundation Models. arXiv:2108.07258.
7. Brown, T., Mann, B., Ryder, N., Subbiah, M., Kaplan, J. D., Dhariwal, P., et al. (2020). Language Models are Few-Shot Learners. NeurIPS 2020.
8. Chowdhery, A., Narang, S., Devlin, J., Bosma, M., Mishra, G., Chung, H. W., et al. (2022). PaLM: Scaling Language Modeling with Pathways. arXiv:2204.02311.
9. Chung, H. W., Hou, L., Longpre, S., Zoph, B., Tay, Y., Fedus, W., et al. (2022). Scaling Instruction-Finetuned Language Models. arXiv:2210.11416.
10. Clark, C., Lee, K., Chang, M.-W., Kwiatkowski, T., Collins, M., & Toutanova, K. (2019). BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. NAACL 2019.
11. Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., & Tafjord, O. (2018). Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457.
12. Cobbe, K., Kosaraju, V., Bavarian, M., Hilton, J., Nakano, R., Hesse, C., & Schulman, J. (2021). Training Verifiers to Solve Math Word Problems. arXiv:2110.14168.
13. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019.
14. Gao, L., Biderman, S., Black, S., Golding, L., Hoppe, T., Foster, C., et al. (2020). The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027.
15. Geva, M., Khashabi, D., Segal, E., Khot, T., Roth, D., & Berant, J. (2021). Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies. TACL 9.
16. Glaese, A., McAleese, N., Trębacz, M., Aslanides, J., Firoiu, V., Ewalds, T., et al. (2022). Improving Alignment of Dialogue Agents via Targeted Human Judgements. arXiv:2209.14375.
17. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., & Steinhardt, J. (2020). Measuring Massive Multitask Language Understanding. ICLR 2021.
18. Hoffmann, J., Borgeaud, S., Mensch, A., Buchatskaya, E., Cai, T., Rutherford, E., et al. (2022). Training Compute-Optimal Large Language Models. NeurIPS 2022.
19. Honovich, O., Scialom, T., Levy, O., & Schick, T. (2022). Unnatural Instructions: Tuning Language Models with (Almost) No Human Labor. arXiv:2212.09689.
20. Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., & Chen, W. (2021). LoRA: Low-Rank Adaptation of Large Language Models. arXiv:2106.09685.
21. Huang, L., Le Bras, R., Bhagavatula, C., & Choi, Y. (2019). Cosmos QA: Machine Reading Comprehension with Contextual Commonsense Reasoning. EMNLP 2019.
22. Iyer, S., Lin, X. V., Pasunuru, R., Mihaylov, T., Simig, D., Yu, P., et al. (2022). OPT-IML: Scaling Language Model Instruction Meta Learning through the Lens of Generalization. arXiv:2212.12017.
23. Jin, Q., Dhingra, B., Liu, Z., Cohen, W., & Lu, X. (2019). PubMedQA: A Dataset for Biomedical Research Question Answering. EMNLP 2019.
24. Khashabi, D., Min, S., Khot, T., Sabharwal, A., Tafjord, O., Clark, P., & Hajishirzi, H. (2020). UnifiedQA: Crossing Format Boundaries with a Single QA System. Findings of EMNLP 2020.
25. Lester, B., Al-Rfou, R., & Constant, N. (2021). The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021.
26. Lewis, M., Liu, Y., Goyal, N., Ghazvininejad, M., Mohamed, A., Levy, O., et al. (2020). BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension. ACL 2020.
27. Liu, A., Swayamdipta, S., Smith, N. A., & Choi, Y. (2022a). WANLI: Worker and AI Collaboration for Natural Language Inference Dataset Creation. arXiv:2201.05955.
28. Liu, H., Tam, D., Muqeeth, M., Mohta, J., Huang, T., Bansal, M., & Raffel, C. (2022b). Few-Shot Parameter-Efficient Fine-Tuning is Better and Cheaper than In-Context Learning. NeurIPS 2022.
29. Longpre, S., Wang, Y., & DuBois, C. (2020). How Effective is Task-Agnostic Data Augmentation for Pretrained Transformers? Findings of EMNLP 2020.
30. Longpre, S., Hou, L., Vu, T., Webson, A., Chung, H. W., Tay, Y., et al. (2023). The Flan Collection: Designing Data and Methods for Effective Instruction Tuning. ICML 2023. arXiv:2301.13688.
31. McCann, B., Keskar, N. S., Xiong, C., & Socher, R. (2018). The Natural Language Decathlon: Multitask Learning as Question Answering. arXiv:1806.08730.
32. Miao, S.-Y., Liang, C.-C., & Su, K.-Y. (2020). A Diverse Corpus for Evaluating and Developing English Math Word Problem Solvers. ACL 2020.
33. Min, S., Lewis, M., Zettlemoyer, L., & Hajishirzi, H. (2022). MetaICL: Learning to Learn In Context. NAACL 2022.
34. Mishra, S., Khashabi, D., Baral, C., & Hajishirzi, H. (2021). Cross-Task Generalization via Natural Language Crowdsourcing Instructions. arXiv:2104.08773.
35. Muennighoff, N., Wang, T., Sutawika, L., Roberts, A., Biderman, S., Le Scao, T., et al. (2022). Crosslingual Generalization through Multitask Finetuning. arXiv:2211.01786.
36. Nie, Y., Williams, A., Dinan, E., Bansal, M., Weston, J., & Kiela, D. (2020). Adversarial NLI: A New Benchmark for Natural Language Understanding. ACL 2020.
37. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C. L., Mishkin, P., et al. (2022). Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022.
38. Parekh, Z., Baldridge, J., Cer, D., Waters, A., & Yang, Y. (2021). Crisscrossed Captions: Extended Intramodal and Intermodal Semantic Similarity Judgments for MS-COCO. EACL 2021.
39. Patel, A., Bhattamishra, S., & Goyal, N. (2021). Are NLP Models Really Able to Solve Simple Math Word Problems? NAACL 2021.
40. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., et al. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21(140).
41. Rajpurkar, P., Jia, R., & Liang, P. (2018). Know What You Don’t Know: Unanswerable Questions for SQuAD. ACL 2018.
42. Ravichander, A., Gardner, M., & Marasović, A. (2022). CondaQA: A Contrastive Reading Comprehension Dataset for Reasoning about Negation. arXiv:2211.00295.
43. Roberts, A., Chung, H. W., Levskaya, A., Mishra, G., Bradbury, J., Andor, D., et al. (2022). Scaling Up Models and Data with T5X and SeqIO. arXiv:2203.17189.
44. Romanov, A., & Shivade, C. (2018). Lessons from Natural Language Inference in the Clinical Domain. EMNLP 2018.
45. Sanh, V., Webson, A., Raffel, C., Bach, S. H., Sutawika, L., Alyafeai, Z., et al. (2021). Multitask Prompted Training Enables Zero-Shot Task Generalization. ICLR 2022.
46. Srivastava, A., Rastogi, A., Rao, A., Shoeb, A. A. M., Abid, A., Fisch, A., et al. (2022). Beyond the Imitation Game: Quantifying and Extrapolating the Capabilities of Language Models. arXiv:2206.04615.
47. Suzgun, M., Scales, N., Scharli, N., Gehrmann, S., Tay, Y., Chung, H. W., et al. (2022). Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261.
48. Talmor, A., Herzig, J., Lourie, N., & Berant, J. (2019). CommonsenseQA: A Question Answering Challenge Targeting Commonsense Knowledge. NAACL 2019.
49. Tay, Y., Dehghani, M., Tran, V. Q., Garcia, X., Bahri, D., Schuster, T., et al. (2022a). Unifying Language Learning Paradigms. arXiv:2205.05131.
50. Tay, Y., Wei, J., Chung, H. W., So, D. R., Shakeri, S., Garcia, X., et al. (2022b). Transcending Scaling Laws with 0.1% Extra Compute. arXiv:2210.11399.
51. Thoppilan, R., De Freitas, D., Hall, J., Shazeer, N., Kulshreshtha, A., Cheng, H.-T., et al. (2022). LaMDA: Language Models for Dialog Applications. arXiv:2201.08239.
52. Vu, T., Lester, B., Constant, N., Al-Rfou’, R., & Cer, D. (2022). SPoT: Better Frozen Model Adaptation through Soft Prompt Transfer. ACL 2022.
53. Wang, T., Roberts, A., Hesslow, D., Le Scao, T., Chung, H. W., Beltagy, I., et al. (2022a). What Language Model Architecture and Pretraining Objective Work Best for Zero-Shot Generalization? ICML 2022.
54. Wang, Y., Kordi, Y., Mishra, S., Liu, A., Smith, N. A., Khashabi, D., & Hajishirzi, H. (2022b). Self-Instruct: Aligning Language Models with Self-Generated Instructions. arXiv:2212.10560.
55. Wang, Y., Mishra, S., Alipoormolabashi, P., Kordi, Y., Mirzaei, A., Arunkumar, A., et al. (2022c). Benchmarking Generalization via In-Context Instructions on 1,600+ Language Tasks. arXiv:2204.07705.
56. Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., et al. (2021). Finetuned Language Models Are Zero-Shot Learners. ICLR 2022.
57. Wu, C.-J., Raghavendra, R., Gupta, U., Acun, B., Ardalani, N., Maeng, K., et al. (2022). Sustainable AI: Environmental Implications, Challenges and Opportunities. MLSys 2022.
58. Ye, Q., Lin, B. Y., & Ren, X. (2021). CrossFit: A Few-Shot Learning Challenge for Cross-Task Generalization in NLP. EMNLP 2021.
59. Zeng, A., Liu, X., Du, Z., Wang, Z., Lai, H., Ding, M., et al. (2022). GLM-130B: An Open Bilingual Pre-Trained Model. arXiv:2210.02414.
60. Zhang, S., Roller, S., Goyal, N., Artetxe, M., Chen, M., Chen, S., et al. (2022). OPT: Open Pre-trained Transformer Language Models. arXiv:2205.01068.
