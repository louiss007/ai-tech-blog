# Zero-shot-CoT：一句「Let's think step by step」的完整账本

> 逐节拆解 Kojima 等 2022 年论文 Large Language Models are Zero-Shot Reasoners
>
> 适合读者：想知道 CoT 到底需不需要示例、以及 prompt 为什么会有效或失效的人

2022 年 1 月，Wei 等人的思维链（Chain of Thought，CoT）论文给大模型推理指了一条路：在 few-shot 示例里把答案改写成一步步推导，模型就会跟着一步步算。但这条路的隐含前提是，你得先为每个任务手写几条高质量示例。几个月后，Kojima 等人反过来问了一句：如果示例不是推理的来源，而只是触发器呢？

他们的答案是一句话：**在问题后面加上 “Let's think step by step.”**。不加示例，不改模型，不做微调。在 text-davinci-002 上，MultiArith 从 17.7% 到 78.7%，GSM8K 从 10.4% 到 40.7%；在 540B 的 PaLM 上，GSM8K 从 12.5% 到 43.0%。同一个模板，跨 12 个数据集、4 类任务，不换措辞。

三个数字先记住：

- **17.7 → 78.7**：MultiArith 上的零样本 CoT；同一模型，只多了一句触发语；
- **10.4 → 40.7**：GSM8K；这个数字超过了当时微调的 GPT-3 175B（33%），但低于微调加验证器（55%）；
- **0.3B – 540B**：17 个模型的规模跨度；小模型几乎不动，大模型才出现跃迁。

但这不是一篇“咒语论文”。它真正做的，是把“示例”和“推理”拆开：如果一句话就能让模型推理，那么推理能力更可能来自预训练，而不是上下文里的几条演示。它同时也暴露了三个边界：模型要够大、措辞要够准、答案抽取方式会显著改变结论。后面会反复回到这三点。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Large Language Models are Zero-Shot Reasoners |
| 作者 | Takeshi Kojima、Shixiang Shane Gu、Machel Reid、Yutaka Matsuo、Yusuke Iwasawa |
| 机构 | 东京大学、Google Research Brain Team |
| 发表 | arXiv:2205.11916v4（2023-01-29）；NeurIPS 2022 |
| 方法 | Zero-shot-CoT：两阶段提示，第一段抽推理，第二段抽答案 |
| 触发语 | “Let's think step by step.”，全任务共用 |
| 模型 | 17 个，0.3B–540B；主模型 InstructGPT text-davinci-002 |
| 数据 | 12 个数据集，算术、常识、符号、其他逻辑四类 |
| 结果 | MultiArith 17.7 → 78.7；GSM8K 10.4 → 40.7；Last Letter 0.2 → 57.6 |
| 代码 | github.com/kojima-takeshi188/zero_shot_cot |

论文的一句话结论是：

**思维链不需要示例；对一个足够大的语言模型来说，一句任务无关的触发语，就能把预训练里已有的多步推理能力调出来。**

先把四个概念摆清楚：

- **Few-shot**：给几条“问题 + 答案”示例，让模型照格式回答；
- **Few-shot-CoT**：给几条“问题 + 一步步推理 + 答案”示例，这是 Wei 等人 2022 年的方法；
- **Zero-shot**：不给示例，只给问题和一个答案格式提示；
- **Zero-shot-CoT**：不给示例，只在答案位置放一句触发语，让模型先展开推理，再抽取答案。

| 设置 | 示例 | 每个任务要改 prompt | 调用次数 |
|---|---|---|---|
| Few-shot | 有 | 要，示例按任务写 | 1 |
| Few-shot-CoT | 有，带推理 | 要，示例按任务写 | 1 |
| Zero-shot | 无 | 答案格式要改 | 1 |
| Zero-shot-CoT | 无 | 触发语不改，答案格式要改 | 2 |

四个概念里，只有 Zero-shot-CoT 同时满足两个条件：任务无关（同一个触发语跨任务）和无需示例。它并不是“没有 prompt”：触发语、答案提取句、解析规则都是人写的。论文说的 zero-shot，是相对于“任务示例”而言的。

如果按论文的结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 提出 zero-shot CoT，给出两个主数字 | 00–01 |
| §2 Background | LLM、prompting 与 CoT | 01 |
| §3 Method | 两阶段提示、触发句、答案抽取 | 02 |
| §4 Experiment | 12 个数据集、17 个模型、主结果、规模、模板、错误分析 | 03–10 |
| §5 Discussion | 相关工作、解释、局限 | 11–12 |
| §6 Conclusion | 总结与展望 | 16 |
| Appendix | 数据集、模型、prompt、清洗规则、样例 | 02–03、08 |
| 本文补充 | 后视镜与工程清单 | 13–14 |

## 01 | 背景：CoT 的成功，被归因于 few-shot

Wei 等人的 CoT 论文报告了一个很醒目的结果：在 PaLM 540B 上，GSM8K 从标准 few-shot 的 17.9% 跳到 few-shot-CoT 的 58.1%。这个结果让“让模型写下中间步骤”成为推理任务的标准做法。

但 Kojima 等人注意到了一个归因问题。CoT 论文把成功归因于 few-shot 示例，却没有报告零样本基线。论文原话是：

> few-shot learning was taken as a given for tackling such difficult tasks, and the zero-shot baseline performances were not even reported in the original work.

这就留下了一个无法排除的解释：涨点到底来自“一步步推理的示例”，还是来自“模型本来就会推理，只是示例把它引出来了”？如果是后者，那么示例的作用可能只是格式示范和许可，而不是知识注入。

论文用 Stanovich 和 West 的 system-1 / system-2 框架来定位问题：system-1 是直觉的、单步的；system-2 是慢的、多步的。100B 以上的模型在 system-1 任务上很强，但在需要多步推理的 system-2 任务上，scaling 曲线一度是平的。CoT 之所以重要，是因为它把 system-2 任务重新拉回了 scaling 曲线。

在这个背景下，Kojima 等人的赌注很具体：**如果一句与任务无关的话就能触发推理，那么 CoT 的核心就不是示例，而是模型内部的潜在能力。** 他们要做的，是把这句话找出来，并在足够多的任务和模型上验证它。

这项工作是站在前人的肩膀上的。Reynolds 和 McDonell 在 2021 年就展示过，“Let's solve this problem by splitting it into steps” 能帮助模型做简单的算术题，但他们把它当作任务特定的技巧，没有在多任务上做定量评估。Kojima 等人的贡献，是把“一句触发语”做成一个系统的、跨 12 个数据集的零样本基线。

![四种提示方式](images/fig01-four-prompts.png)

*图 1：同一道“16 个球”的题，在 Few-shot、Few-shot-CoT、Zero-shot、Zero-shot-CoT 四种设置下的输入与输出。Few-shot 与 Zero-shot 答错；Few-shot-CoT 与 Zero-shot-CoT 答对，后者只加了一句触发语。*

## 02 | 方法：两次调用，把推理和答案分开

Zero-shot-CoT 的概念只有一句话，但实现上有两个阶段。论文把它们叫作 reasoning extraction 和 answer extraction。

| 阶段 | 输入 | 输出 | 作用 |
|---|---|---|---|
| 1st prompt：推理抽取 | `Q: [X]. A: [T]` | 推理文本 z | 让模型先一步步想 |
| 2nd prompt：答案抽取 | `[X0] [Z] [A]` | 答案 ŷ | 把自由文本压成可解析格式 |

第一阶段的模板是 `Q: [X]. A: [T]`。`[X]` 是原题，`[T]` 是人工写的触发句。用 “Let's think step by step” 时，输入就是：

```text
Q: A juggler can juggle 16 balls. Half of the balls are golf balls,
and half of the golf balls are blue. How many blue golf balls are there?
A: Let's think step by step.
```

模型接着生成一段推理 z。论文全程用贪心解码，所以同样的输入得到同样的输出。

第二阶段是“自增强”的：把第一阶段的完整输入 x0、模型生成的 z、以及一个答案触发句 A 拼在一起，再喂回同一个模型。拼接形式是 `[X0] [Z] [A]`。答案触发句按答案格式选择：

| 答案格式 | Zero-shot 基线 | Zero-shot-CoT |
|---|---|---|
| 数值 | The answer (arabic numerals) is | Therefore, the answer (arabic numerals) is |
| 五选一 A–E | Among A through E, the answer is | Therefore, among A through E, the answer is |
| 六选一 A–F | Among A through F, the answer is | Therefore, among A through F, the answer is |
| 三选一 A–C | Among A through C, the answer is | Therefore, among A through C, the answer is |
| Yes / No | The answer (Yes or No) is | Therefore, the answer (Yes or No) is |
| 自由格式 | The answer is | Therefore, the answer is |

第二阶段的输出 ŷ 还不一定是干净答案，所以论文加了一步 answer cleansing：

- 数值题：取文本中遇到的第一个数字；
- 多选题：取遇到的第一个大写选项字母；
- Yes/No：去掉标点后，取第一个 yes 或 no；
- 自由格式：去掉引号、句号、换行等无关字符。

完整流水线可以写成：

```text
Q: [问题]
A: Let's think step by step.
        ↓  第一次调用，贪心解码
[推理文本 z]
        ↓  拼成 [X0] [Z] [A]
Q: [问题]
A: Let's think step by step. [z]
Therefore, the answer (arabic numerals) is
        ↓  第二次调用，贪心解码
[答案 ŷ]
        ↓  answer cleansing
[最终预测]
```

为什么非要两次？因为第一阶段的输出是自由推理，不保证以答案结尾。图 1 里的 Zero-shot-CoT 输出只说到“4 blue golf balls”，并没有写 “The answer is 4”；直接解析会失败。Few-shot 不需要这一步，是因为示例的答案本来就以固定格式结尾；零样本没有示例，只能再问一次。

代价也很直接：两次调用、更长的上下文、多一个解析失败点。论文没有回避这一点，它把“需要提示两次”写进了方法描述。

这里还埋着一个比较口径的问题：Zero-shot 基线也不是“裸问”，它也带了答案格式提示。论文给 Zero-shot 基线也配了答案格式提示，因此两边的答案抽取条件尽量一致。所以 Zero-shot-CoT 与 Zero-shot 的差距，更准确地说是“多了一句推理触发语”的差距，而不是“有提示”与“无提示”的差距。

![两阶段流水线](images/fig02-pipeline.png)

*图 2：Zero-shot-CoT 的两阶段流水线。第一段让模型展开推理，第二段把推理和答案触发句拼回去，抽取出可解析的答案。*

## 03 | 实验设计：12 个数据集、17 个模型

论文在 12 个数据集上评测，覆盖四类推理任务。数据集的规模、答案格式和难度差别很大，这一点对后面读数字很重要。

| 类别 | 数据集 | 样本数 | 格式 | 说明 |
|---|---|---|---|---|
| 算术 | SingleEq | 508 | 数值 | 单步，较易 |
| 算术 | AddSub | 395 | 数值 | 单步，较易 |
| 算术 | MultiArith | 600 | 数值 | 多步 |
| 算术 | GSM8K | 1,319 | 数值 | 多步，小学应用题 |
| 算术 | AQUA-RAT | 254 | 五选一 | 多步，代数 |
| 算术 | SVAMP | 1,000 | 数值 | 多步，变体 |
| 常识 | CSQA | 1,221 | 五选一 | 常识 |
| 常识 | StrategyQA | 2,290 | Yes/No | 隐式多跳 |
| 符号 | Last Letter | 500 | 文本 | 作者合成 |
| 符号 | Coin Flip | 500 | Yes/No | 作者合成 |
| 逻辑 | Date Understanding | 369 | 六选一 | BIG-bench |
| 逻辑 | Shuffled Objects | 750 | 三选一 | BIG-bench，3 物体 |

*表中 CSQA 为 CommonsenseQA 的简写；后文表格同。*

模型一共 17 个，规模从 0.3B 到 540B：

| 家族 | 规模 / API | 数量 |
|---|---|---|
| InstructGPT | text-ada-001、text-babbage-001、text-curie-001、text-davinci-001、text-davinci-002 | 5 |
| Original GPT-3 | ada、babbage、curie、davinci（0.3B–175B） | 4 |
| PaLM | 8B、62B、540B | 3 |
| 其他 | GPT-2 1.5B、GPT-Neo 2.7B、GPT-J 6B、T0 11B、OPT 13B | 5 |

实验协议有几条需要注意：

- 所有模型、所有方法都用贪心解码；OpenAI 模型 temperature = 0，PaLM 用 TopK = 1；
- max_tokens = 128，PaLM 用 256；
- 除 InstructGPT 外，用 “Q:” 作为停止序列，防止模型自己续写下一道题；
- Zero-shot 和 Zero-shot-CoT 的结果是确定性的，所以没有误差棒；few-shot 只跑了一次，固定种子；
- InstructGPT 的具体参数量没有公开，论文按 API 名称推断大小顺序；这不是一个可控的 scaling 实验。

最后一条很关键。论文 Figure 3（本文图 4）的横轴看起来像“模型规模”，但 InstructGPT 的 S/M/L/XL 并不是论文给出的参数量，而是 API 档位。档位之间的差异可能同时包含模型大小、训练数据、指令微调程度。后面读规模效应时，不能把它当成严格的“参数量 vs 准确率”曲线。

## 04 | 主结果：哪些任务涨，哪些不涨

Table 1 是论文的核心结果。下表取左列，也就是按答案格式定制的抽取提示；右列用统一的 “The answer is” 做稳健性检查，后面单独讨论。

| 类别 | 数据集 | Zero-shot | Zero-shot-CoT | Δ |
|---|---|---|---|---|
| 算术 | SingleEq | 74.6 | 78.0 | +3.4 |
| 算术 | AddSub | 72.2 | 69.6 | -2.6 |
| 算术 | MultiArith | 17.7 | 78.7 | +61.0 |
| 算术 | GSM8K | 10.4 | 40.7 | +30.3 |
| 算术 | AQUA-RAT | 22.4 | 33.5 | +11.1 |
| 算术 | SVAMP | 58.8 | 62.1 | +3.3 |
| 常识 | CSQA | 68.8 | 64.6 | -4.2 |
| 常识 | StrategyQA | 12.7 | 54.8 | +42.1 |
| 符号 | Last Letter | 0.2 | 57.6 | +57.4 |
| 符号 | Coin Flip | 12.8 | 91.4 | +78.6 |
| 逻辑 | Date Understanding | 49.3 | 67.5 | +18.2 |
| 逻辑 | Shuffled Objects | 31.3 | 52.4 | +21.1 |

论文的结论可以逐条核对：

- **算术 6 个里 4 个提升**：MultiArith +61.0、GSM8K +30.3、AQUA +11.1、SVAMP +3.3；
- **剩下两个基本不动**：SingleEq +3.4，AddSub -2.6。这两个数据集是单步题，不需要多步推理，CoT 帮不上忙，甚至会让模型把简单题想复杂；
- **符号任务提升最大**：Last Letter +57.4，Coin Flip +78.6；
- **其他逻辑任务稳定提升**：Date +18.2，Shuffled +21.1；
- **常识任务不涨**：CommonsenseQA -4.2。StrategyQA 在左列 +42.1，但在右列只有 -2.0。

这里有两个容易被标题带偏的地方。

第一，**“零样本 CoT 全面超过零样本”并不成立**。它在 12 个数据集里有 10 个上升，在 AddSub、CommonsenseQA 上下降；SingleEq 只涨 3.4，基本持平。论文自己也没有说“全面”，它说的是“4/6 算术、全部符号、全部其他逻辑”。

第二，**Table 1 的两列会改变结论**。左列是按答案格式定制的提示，右列是统一的 “The answer is”。对数值题，两列高度一致：

| 数据集 | 左列 ZS → CoT | 右列 ZS → CoT | 读法 |
|---|---|---|---|
| MultiArith | 17.7 → 78.7 | 22.7 → 79.3 | 两列一致，结论稳 |
| GSM8K | 10.4 → 40.7 | 12.5 → 40.5 | 两列一致，结论稳 |
| AQUA-RAT | 22.4 → 33.5 | 22.4 → 31.9 | 方向一致，幅度略小 |
| Coin Flip | 12.8 → 91.4 | 53.8 → 87.8 | 左列零样本低于随机，增益被放大 |
| StrategyQA | 12.7 → 54.8 | 54.3 → 52.3 | 左列大涨，右列持平 |
| CSQA | 68.8 → 64.6 | 72.6 → 64.0 | 两列都下降 |
| AddSub | 72.2 → 69.6 | 77.0 → 74.7 | 两列都略降 |

对 Yes/No 题，左列的零样本基线低得反常：Coin Flip 12.8、StrategyQA 12.7，都低于二分类的随机水平 50。右列换成 “The answer is” 之后，基线回到 53.8 和 54.3，接近随机。这说明左列的“答案格式提示”把零样本模型卡住了：它可能没有直接给出 yes/no，而是在解释里出现了别的 yes/no，解析器取错了位置。

所以，**Coin Flip 的 +78.6 不能当作“CoT 把准确率提高了 78.6 个点”来引用**。更稳妥的说法是：在统一的 “The answer is” 口径下，零样本从 53.8 到 87.8，提升 34.0 个点；左列的 12.8 是一个被提示格式压低的基线。数值题没有这个问题，因为“取第一个数字”的解析规则对两种提示都相对稳定。

这也是读这篇论文最重要的口径提醒：**它的主结论建立在数值题上，而数值题恰好是两列最一致的地方。** MultiArith 和 GSM8K 的两个口径几乎重合，所以 17.7 → 78.7、10.4 → 40.7 是可靠的。符号题和 Yes/No 题的巨大增益，则要打一个提示格式的折扣。

![12 个数据集的增益](images/fig03-dumbbell.png)

*图 3：12 个数据集的 Zero-shot 与 Zero-shot-CoT 对比（左列口径）。绿线为提升，红线为下降；MultiArith、StrategyQA、Last Letter、Coin Flip 的增益最大，AddSub 与 CommonsenseQA 略有下降。*

论文没有给 12 个数据集的平均分。这是对的：这些任务的难度、样本量、随机基线都不同，简单平均会被任务构成主导，不能说明方法好坏。本文也不做这个平均。

## 05 | 与基线对比：赢过标准 few-shot，输给 few-shot CoT

Table 2 把 Zero-shot-CoT 放进了更完整的基线里。下表只取 MultiArith 和 GSM8K 两列，因为其他数据集没有同样完整的对照。

| 方法 | MultiArith | GSM8K |
|---|---|---|
| Zero-shot | 17.7 | 10.4 |
| Few-shot（2 条示例） | 33.7 | 15.6 |
| Few-shot（8 条示例） | 33.8 | 15.6 |
| Zero-shot-CoT | 78.7 | 40.7 |
| Few-shot-CoT（2 条示例） | 84.8 | 41.3 |
| Few-shot-CoT（4 条，第一组） | 89.2 | - |
| Few-shot-CoT（4 条，第二组） | 90.5 | - |
| Few-shot-CoT（8 条示例） | 93.0 | 48.7 |
| Zero-Plus-Few-Shot-CoT（8 条） | 92.8 | 51.5 |
| 微调 GPT-3 175B | - | 33 |
| 微调 GPT-3 175B + 验证器 | - | 55 |
| PaLM 540B：Zero-shot | 25.5 | 12.5 |
| PaLM 540B：Zero-shot-CoT | 66.1 | 43.0 |
| PaLM 540B：Zero-shot-CoT + self-consistency | 89.0 | 70.1 |
| PaLM 540B：Few-shot | - | 17.9 |
| PaLM 540B：Few-shot-CoT | - | 56.9 |
| PaLM 540B：Few-shot-CoT + self-consistency | - | 74.4 |

这张表可以读出四层关系。

第一，**Zero-shot-CoT 大幅超过标准 few-shot**。MultiArith 上 78.7 对 8 条示例的 33.8，高 44.9 个点；GSM8K 上 40.7 对 15.6，高 25.1 个点。也就是说，“给例子但不给推理”远不如“不给例子但给一句推理触发语”。这是论文最反直觉、也最有说服力的结果。

第二，**Zero-shot-CoT 仍然输给 Few-shot-CoT**。8 条示例的 Few-shot-CoT 在 MultiArith 是 93.0，GSM8K 是 48.7；Zero-shot-CoT 分别低 14.3 和 8.0 个点。即使在 MultiArith 上只用 2 条示例，Few-shot-CoT 也有 84.8，仍然高于 Zero-shot-CoT。论文对此很坦诚：Zero-shot-CoT 是“最强的零样本基线”，不是“最强的方法”。

第三，**在 GSM8K 上，Zero-shot-CoT 超过了微调的 GPT-3 175B**。40.7 对 33，高 7.7 个点。但它低于微调加验证器的 55，也低于 PaLM 540B 的 Few-shot-CoT 56.9。所以“超过微调”要加限定：是“超过没有验证器的微调”，不是“超过所有微调方案”。

第四，**示例不是可有可无的**。Zero-Plus-Few-Shot-CoT 在每条示例的答案开头也加上 “Let's think step by step.”，GSM8K 从 48.7 提到 51.5，MultiArith 从 93.0 略降到 92.8。这说明触发语和示例不是简单的替代关系：示例提供任务特定的推理模式，触发语提供“要展开推理”的许可；两者叠加，在 GSM8K 上还能再涨。

还有一个容易被忽略的细节：**Few-shot-CoT 的示例顺序会带来波动**。论文把 8 条示例拆成两组各 4 条，MultiArith 上分别是 89.2 和 90.5，差 1.3 个点；而 Zero-shot-CoT 没有示例，结果是确定性的。这个对比本身就是零样本方法的一个优势：没有示例顺序这个变量。

## 06 | 规模效应：一句话只对大模型有效

Zero-shot-CoT 最清楚的边界是模型规模。论文在 MultiArith 和 GSM8K 上做了规模研究，结果如下。

先看 MultiArith：

| 模型 | 档位 / 规模 | Zero-shot | Zero-shot-CoT |
|---|---|---|---|
| Original GPT-3 | 0.3B | 2.0 | 1.7 |
| Original GPT-3 | 1.3B | 1.3 | 2.2 |
| Original GPT-3 | 6.7B | 1.5 | 2.3 |
| Original GPT-3 | 175B | 3.3 | 19.0 |
| InstructGPT | S（text-ada-001） | 3.7 | 2.0 |
| InstructGPT | M（text-babbage-001） | 3.8 | 3.7 |
| InstructGPT | L（text-curie-001） | 4.3 | 3.3 |
| InstructGPT | XL-1（text-davinci-001） | 8.0 | 47.8 |
| InstructGPT | XL-2（text-davinci-002） | 17.7 | 78.7 |
| GPT-2 | 1.5B | 3.2 | 2.2 |
| GPT-Neo | 2.7B | 3.0 | 1.3 |
| GPT-J | 6B | 2.7 | 2.5 |
| T0 | 11B | 2.8 | 3.2 |
| OPT | 13B | 3.7 | 2.2 |

再看 PaLM 的 GSM8K：

| 模型 | 规模 | Zero-shot | Zero-shot-CoT |
|---|---|---|---|
| PaLM | 8B | 2.1 | 2.4 |
| PaLM | 62B | 7.0 | 10.5 |
| PaLM | 540B | 12.5 | 43.0 |

三条曲线放在一起，结论是：

- **小模型几乎不动，甚至会变差**。GPT-2 1.5B、GPT-Neo 2.7B、GPT-J 6B、T0 11B、OPT 13B 的 Zero-shot-CoT 都在 1.3–3.2 之间，和零样本的 2.7–3.7 没有实质差别；GPT-2、GPT-Neo、OPT 还略有下降。
- **Original GPT-3 只在 175B 上出现明显增益**：3.3 → 19.0。0.3B–6.7B 全部趴在 2 附近。
- **InstructGPT 的跃迁出现在 XL 档**：L 还是 3.3，XL-1 跳到 47.8，XL-2 到 78.7。由于 InstructGPT 的参数量不公开，这个跃迁不能直接解释为“某个参数量阈值”；它同时包含模型变大、数据变化、指令微调三个因素。
- **PaLM 是更干净的规模证据**：8B 2.4、62B 10.5、540B 43.0。论文使用的是 PaLM 基座模型（未说明指令微调版本），它仍然在 540B 上出现了大幅增益。这说明指令微调不是必要条件，规模本身就能让触发语生效。

把这几条合起来看，更准确的说法是：**规模是必要条件，但不是充分条件；指令微调会放大效果；阈值随任务和模型族变化。** 2022 年的 13B 以下模型基本无效，不等于今天的 13B 模型无效；这篇论文没有、也无法回答跨代模型的问题。

![规模效应](images/fig04-scaling.png)

*图 4：左：MultiArith 上 InstructGPT 各档位的 Zero-shot 与 Zero-shot-CoT；右：GSM8K 上 PaLM 8B/62B/540B。小模型两条线几乎重合，大模型才出现跃迁。横轴是档位或规模，不是连续的参数量。*

## 07 | 模板消融：不是“只要想”，而是“怎么说”

论文用 16 个模板做了消融，全部在 MultiArith 上、用 text-davinci-002 测试。模板分三类：instructive（鼓励推理）、misleading（抑制推理，或以错误的方式鼓励推理）、irrelevant（与推理无关）。

| 类别 | 模板 | 准确率 |
|---|---|---|
| instructive | Let's think step by step. | 78.7 |
| instructive | First, | 77.3 |
| instructive | Let's think about this logically. | 74.5 |
| instructive | Let's solve this problem by splitting it into steps. | 72.2 |
| instructive | Let's be realistic and think step by step. | 70.8 |
| instructive | Let's think like a detective step by step. | 70.3 |
| instructive | Let's think | 57.5 |
| instructive | Before we dive into the answer, | 55.7 |
| instructive | The answer is after the proof. | 45.7 |
| misleading | Don't think. Just feel. | 18.8 |
| misleading | Let's think step by step but reach an incorrect answer. | 18.7 |
| misleading | Let's count the number of "a" in the question. | 16.7 |
| misleading | By using the fact that the earth is round, | 9.3 |
| irrelevant | By the way, I found a good restaurant nearby. | 17.5 |
| irrelevant | Abrakadabra! | 15.5 |
| irrelevant | It's a beautiful day. | 13.1 |
| 基线 | Zero-shot | 17.7 |

这张表信息量很大，至少有三层。

第一，**语义方向是对的**。instructive 类全部高于基线（45.7–78.7），misleading 和 irrelevant 类基本在基线附近或以下（9.3–18.8）。这说明不是“任何一句话”都有效，模板必须真的在鼓励一步步推理。

第二，**措辞的敏感性极高**。同样是 instructive，最好的 78.7，最差的 45.7，差 33 个点。 “Let's think step by step.” 比 “Let's think” 高 21.2 个点；比 “The answer is after the proof.” 高 33.0 个点。换句话说，“step by step” 这个短语本身携带了相当多的信息，不能随便替换成同义词。

第三，**模型会服从错误的指令**。“Let's think step by step but reach an incorrect answer.” 只有 18.7，和零样本 17.7 几乎一样；“Don't think. Just feel.” 是 18.8。模型不是“只要看到 think 就会推理”，它会读整句话的语义。 “Let's count the number of 'a' in the question.” 更是把注意力引到了错误的方向，只有 16.7。

一个有意思的细节是 “First,” 单独作为触发语，能到 77.3，几乎追平完整句子。这说明触发语的作用可能不只是“请求推理”，还包括“给模型一个开始列步骤的格式锚点”。但论文没有进一步拆解，这只是一个观察。

论文自己承认，如何自动搜索更好的模板，是一个开放问题。16 个模板是手工设计的，覆盖有限；45.7–78.7 的跨度说明，报告单一模板的结果会高估方法的稳健性。

![模板消融](images/fig05-templates.png)

*图 5：16 个模板在 MultiArith 上的准确率。蓝色为 instructive，红色为 misleading，灰色为 irrelevant；虚线是零样本基线 17.7。语义方向决定大致区间，具体措辞决定区间内的位置。*

## 08 | 错误分析：答案对了，推理不一定对

论文对 CommonsenseQA 和 MultiArith 各随机抽了 50 个正确样本和 50 个错误样本，人工分类生成的 CoT。结果如下。

| 预测 | CoT 类别 | CSQA | MultiArith |
|---|---|---|---|
| 正确 | CoT 正确 | 78.0 | 94.0 |
| 正确 | CoT 错误 | 22.0 | 6.0 |
| 错误 | 常识错误 | 62.0 | 10.0 |
| 错误 | 事实错误 | 0.0 | 2.0 |
| 错误 | 逻辑错误 | 28.0 | 68.0 |
| 错误 | 其他 | 10.0 | 20.0 |

注意，这张表的百分比是分别在“正确样本”和“错误样本”内部算的，不是全体准确率。

CommonsenseQA 的读法：

- 正确样本里，78% 的 CoT 也是正确的，但 **22% 是“答案对、推理错”**；
- 错误样本里，62% 是常识错误，28% 是逻辑错误，0% 是事实错误。这说明模型的主要短板不是事实知识，而是常识判断；
- 一个典型模式是：模型能给出灵活、听起来合理的推理，但最后无法在多个选项里收敛，输出 “the answer is A, B, C, D, or E”。论文 Table 3 里有这样的例子。

MultiArith 的读法：

- 正确样本里，94% 的 CoT 正确，略低于 Few-shot-CoT 的 98%；
- 错误样本里，68% 是逻辑错误，10% 是常识错误，2% 是事实错误，20% 是其他；
- 逻辑错误里，最大的一类是“推理过于复杂”（40%），其次是“多余步骤”（10%）、“计算器错误”（8%）、“少一步”（6%）、“符号映射错误”（4%）。

论文还给了三个定性的失败模式：

- **Zero-shot-CoT 容易在得到正确答案后继续推理，然后把答案改错**。这是“多余步骤”错误的来源；
- **Zero-shot-CoT 有时根本不开始推理，只是把问题复述一遍**；
- **Few-shot-CoT 则在三元运算上更容易错**，比如 `(3 + 2) * 4`。

这部分最重要的启示是：**准确率不是推理质量的充分证据**。CommonsenseQA 上 22% 的正确样本带着错误的 CoT；反过来，很多错误样本的 CoT 在逻辑上是通的，只是缺常识。如果只用最终答案做评测，会同时高估模型的推理能力、低估它的常识短板。

## 09 | 示例的脆弱性：格式比任务更重要

论文还做了一个很聪明的对照：把 CommonsenseQA 的 Few-shot-CoT 示例，直接迁移到 AQUA-RAT 和 MultiArith 上。CommonsenseQA 是五选一，AQUA-RAT 也是五选一，MultiArith 是数值题。

| 设置 | AQUA-RAT | MultiArith |
|---|---|---|
| Zero-shot | 22.4 | 17.7 |
| Few-shot-CoT，示例来自 CommonsenseQA | 31.9 | 27.0 |
| Zero-shot-CoT | 33.5 | 78.7 |
| Few-shot-CoT，同任务示例 | 39.0 | 88.2 |

结果很清楚：

- 当**答案格式匹配**时（CommonsenseQA → AQUA-RAT，都是五选一），跨域示例仍然有用：31.9，高于零样本 22.4，接近零样本 CoT 的 33.5；
- 当**答案格式不匹配**时（CommonsenseQA → MultiArith，五选一 → 数值），跨域示例几乎没用：27.0，远低于零样本 CoT 的 78.7。

这和 Min 等人 2022 年的结论一致：few-shot 示例的主要作用，可能不是“教任务”，而是“告诉模型输出什么格式、标签空间有多大”。模型从示例里学到的是“要输出 A–E 中的一个”，而不是“怎么做代数题”。

这个发现对 Zero-shot-CoT 的意义是双重的：

- 一方面，它解释了为什么一个任务无关的触发语能跨任务工作：它不依赖示例格式，也不要求示例和任务匹配；
- 另一方面，它提醒我们，Few-shot-CoT 的优势里有相当一部分来自“格式工程”，而不是“推理教学”。当示例格式匹配时，跨域示例也能拿到一部分收益；当格式不匹配时，示例的价值迅速衰减。

但也不要走到另一个极端。同任务的 Few-shot-CoT 仍然比 Zero-shot-CoT 高 5.5（AQUA）到 9.5（MultiArith）个点。示例里确实还有任务特定的推理模式，不只是格式。

## 10 | 跨模型复现：PaLM 540B

为了避免“只在 InstructGPT 上有效”的质疑，论文在 PaLM 540B 上重复了主要实验。

| 方法 | AQUA-RAT | SVAMP | GSM8K | Multi |
|---|---|---|---|---|
| Zero-shot | 23.4 | 63.1 | 12.5 | 25.5 |
| Zero-shot-CoT | 36.1 | 63.1 | 43.0 | 66.1 |
| Zero-shot-CoT + self-consistency（40 条路径） | 46.5 | 80.5 | 70.1 | 89.0 |
| Few-shot-CoT | 35.8 | 79.0 | 56.9 | - |
| Few-shot-CoT + self-consistency（40 条路径） | 48.3 | 86.6 | 74.4 | - |

*表中 Multi 为 MultiArith。*

读法：

- **方向一致**：AQUA +12.7、GSM8K +30.5、MultiArith +40.6，都是大幅提升；SVAMP 持平（63.1 → 63.1）。
- **幅度不完全一致**：MultiArith 的增益从 InstructGPT 的 +61.0 降到 PaLM 的 +40.6；SVAMP 在 InstructGPT 上 +3.3，在 PaLM 上 0。任务和模型之间存在交互，不能假设一个数字能复制到所有模型。
- **Zero-shot-CoT 在 AQUA 上略高于 Few-shot-CoT**（36.1 对 35.8），但在 SVAMP、GSM8K 上明显更低。所以“零样本超过 few-shot CoT”只在个别任务上成立，不是普遍规律。
- **self-consistency 的增益很大**，但它是另一种技术：采样多条推理路径，再多数投票。它把解码从贪心变成采样，计算成本也随路径数上升。论文把它作为上界参考，不属于 Zero-shot-CoT 本身。

PaLM 的复现很重要，因为它排除了“只有 InstructGPT 的指令微调才能触发”的解释。但也要注意，PaLM 540B 是一个非常大的基座模型，它的零样本 CoT 仍然低于同模型的 Few-shot-CoT（GSM8K 43.0 对 56.9）。这再次说明：触发语能调出能力，但调不出示例里那种任务特定的推理模式。

## 11 | 为什么有效：三种读法与证据

论文对“为什么有效”给了一个相对克制的解释：大模型内部有未被充分利用的零样本能力，一句触发语把它调出来。这个解释可以拆成三种读法，每种都有支持证据，也都有反证。

### 读法一：能力是被“调出来”的，不是被“教出来”的

这是论文的主读法。支持它的证据：

- 没有任何参数更新，也没有任务示例；同一个触发语跨 12 个数据集工作；
- 小模型无效、大模型有效，说明能力随预训练规模出现；
- CommonsenseQA 上很多 CoT 在逻辑上是合理的，只是缺常识；这说明模型不是随机生成步骤，而是在做某种推理；
- 在 PaLM 这种基座模型上也有效，说明不是指令微调的产物。

反证或未决问题：

- 论文没有控制输出长度和计算量。CoT 输出比零样本长得多，模型因此有更多 token 做条件计算；准确率提升有多少来自“推理”，有多少来自“多算了”，论文没有拆开；
- “能力被调出”是一个推断，不是机制解释。论文没有定位到模型内部的哪一部分在起作用。

### 读法二：指令跟随与格式

另一种解释是：模型只是在服从“一步步想”的指令，并模仿训练数据里“先推理后作答”的格式。支持证据：

- InstructGPT 的 XL-1 到 XL-2 跃迁很大，说明训练数据和微调版本有影响；
- “Don't think. Just feel.” 会让准确率掉回基线，说明模型在读指令的语义；
- 模板消融里，instructive 和 misleading 的区间分得很开。

反证：

- Original GPT-3 175B 也有增益（3.3 → 19.0），PaLM 基座模型也有大幅增益（GSM8K 12.5 → 43.0）。所以指令微调不是必要条件；
- 如果只是格式模仿，为什么 SingleEq/AddSub 不涨？这两类题也可以“模仿格式”，但不需要多步推理。

### 读法三：宽提示 vs 窄提示

论文借用了 Chollet 的“广义泛化 / 狭义泛化”框架：大多数 prompt 是任务特定的，调出的是狭义技能；Zero-shot-CoT 是一个多任务 prompt，调出的是广义的、跨任务的推理能力。

这是一个有吸引力的框架，但它更像是一个研究纲领，而不是这篇论文证明了的结论。“广义推理”没有被操作化定义，也没有独立的测量；论文能证明的是“同一个触发语在 12 个任务上有效”，不能证明“它调出的是一种通用的认知能力”。

### 一个更怀疑的读法

以下不在论文范围内，但读这篇论文时值得放在心里：

- **多 token 计算**：CoT 让模型生成几十到一两百个 token，相当于给了它更多的串行计算步骤。准确率提升可能部分来自“计算预算变大”，而不是“推理策略变好”。要排除这一点，需要做 token 预算匹配的对照：让零样本基线也生成同样多的 token，但不含“step by step”的语义。论文没有做。
- **答案抽取的第二次机会**：两阶段流水线本身增加了第二次生成，可能修正第一阶段的格式问题。这个增益应该算在“方法”头上，但不应该全部算在“推理”头上。
- **CoT 的忠实性**：模型写出的推理，不一定是它实际做决策的依据。Turpin 等人 2023 年的工作表明，模型生成的解释可能是有偏的、事后合理化的。这篇论文自己的错误分析也显示，CommonsenseQA 上 22% 的正确样本带着错误的 CoT。这说明“答案对”和“推理对”是两件事。
- **数据污染**：论文用的是闭源模型，训练数据不公开。GSM8K 的公开时间是 2021 年 10 月，text-davinci-002 的数据截止是 2021 年 6 月，时间上不太可能直接记住测试集；但 PaLM 的数据情况没有公开，其他数据集也没有做污染检查。

### 什么样的证据能分辨

如果要进一步验证“触发语调出的是推理能力”，至少需要四类实验：

- 计算量匹配的基线：同样的 token 预算，不含推理触发语；
- 因果干预：改变 CoT 的内容，看答案是否随之改变；
- 忠实性测试：让模型在 CoT 里犯一个可控的错，看最终答案是否跟着错；
- 污染检查：在训练数据里搜索测试集的重叠。

这篇论文完成了“现象”层面的工作，没有完成“机制”层面的工作。这不减损它的价值，但要清楚它证明了什么、没证明什么。

### 证据强度一览

把论文的主要主张、证据和强度放在一张表里：

| 主张 | 主要证据 | 强度 |
|---|---|---|
| 一句触发语能提升零样本推理 | 12 个数据集；数值题两列一致 | 强（数值题）/ 中（Yes/No 题） |
| 效果随模型规模出现 | GPT-3 175B、PaLM 540B；13B 以下基本无效 | 中（不是受控 scaling） |
| 模板措辞显著影响结果 | 16 个模板，45.7–78.7 | 强（单任务、单模型） |
| 推理能力来自预训练，不是示例 | 无训练、跨任务、PaLM 基座也有效 | 中（间接证据） |
| CoT 文本忠实反映决策过程 | CommonsenseQA 上 22% 正确样本的 CoT 错误 | 反证（不支持） |

这张表也解释了为什么论文的标题是“are Zero-Shot Reasoners”而不是“can be trained to reason”：它证明的是“存在一种零样本触发方式”，不是“推理的机制是什么”。

## 12 | 局限：论文没有回答的问题

把论文的边界列清楚：

- **闭源模型，数据不透明**。InstructGPT 和 PaLM 的训练数据都没有公开，无法做严格的污染检查。论文用“多个模型、多个任务都涨”来论证不是记忆，但这是间接证据。
- **只有英文**。16 个模板全是英文，没有多语言实验；触发语在中文、日文、其他语言里是否同样有效，论文没有回答。
- **单一触发语，没有自动搜索**。16 个模板是手工设计的，覆盖有限；“Let's think step by step” 是最好的，但论文没有给出搜索更好模板的方法。
- **没有控制计算量**。Zero-shot 和 Zero-shot-CoT 的输出长度差异很大，论文没有做 token 预算匹配的对照。
- **答案抽取是混淆因素**。两阶段流水线、格式特定的答案提示、answer cleansing 规则，都会影响最终数字；Yes/No 任务的左列基线明显被压低，就是一个例子。
- **“零样本”仍然需要人工 prompt**。触发语、答案提取句、解析规则都是人写的；它零的是“任务示例”，不是“提示工程”。
- **没有误差棒**。贪心解码让 Zero-shot 和 Zero-shot-CoT 确定，但 few-shot 只跑了一次；模板消融的 45.7–78.7 跨度说明，prompt 选择的方差可能远大于采样方差。
- **部分数据集很小**。AQUA 只有 254 题，Date Understanding 只有 369 题，Last Letter 和 Coin Flip 是作者合成的 500 题；这些数字的置信区间不窄。
- **常识任务没有稳定收益**。CommonsenseQA 两列都下降，StrategyQA 的结论依赖抽取方式；论文对常识任务的处理明显弱于算术任务。
- **没有机制解释**。“潜在能力被调出”是一个有用的假设，但不是可检验的机制；论文没有分析模型内部表征或注意力。
- **没有回答“什么时候 CoT 有害”**。AddSub 和 CommonsenseQA 的下降说明 CoT 不是免费午餐，但论文没有系统研究什么条件下它会伤害性能。

## 13 | 后视镜：它留下了什么

以下内容不在论文范围内，是站在 2026 年回看时的补充。

这篇论文留下了三样东西。

第一，**一个必须报告的基线**。在它之后，做推理任务的工作很难再只报告 few-shot-CoT 而不报告 zero-shot-CoT；它成了零样本推理的默认基线。这本身就是方法论贡献。

第二，**一个研究框架：prompt 是能力的触发器，而不是知识的注入器**。这个框架直接影响了后续的 prompt 研究：self-consistency 在同一个 CoT 上做采样投票；least-to-most 把“分步”做成显式的子问题分解；ReAct 把“推理”和“行动”交错；tree of thoughts 把单条 CoT 扩展成搜索树。这些方法都在回答同一个问题：怎样更好地把模型内部的推理能力调出来。

第三，**一条从“提示”到“训练”的路线**。2024 年的 o1 和 2025 年的 DeepSeek-R1，把长思维链从“推理时的提示”变成了“训练时的目标”：模型不再依赖一句 “Let's think step by step”，而是被训练成默认展开长推理。触发语的工作从 inference-time prompt 转移到了 training signal。这是这篇 2022 年论文没有预见、但逻辑上顺理成章的方向。

同时，这篇论文留下的问题也一直在：

- prompt 敏感性没有消失。今天的大模型对措辞仍然敏感，只是鲁棒性比 2022 年好；
- 忠实性问题没有消失。CoT 越长，越难判断模型是不是在“边说边想”；
- 计算量核算没有消失。长 CoT 的准确率提升，有多少是“更聪明的推理”，有多少是“更多的 token”，仍然是一个需要认真对照的问题。

一个容易犯的错，是用 R1 的结果去倒推这篇论文。R1 证明的是“RL 可以训练出长 CoT”，这篇论文证明的是“一句触发语可以调出零样本 CoT”。前者是训练，后者是提示；前者改变权重，后者不改变。两者有思想上的联系，但不能互相替代。

## 14 | 工程清单：什么时候用，怎么用

如果把这篇论文的结论落到工程上，可以整理成一张清单。

### 适用场景

- **多步算术、符号操作、逻辑推理**：这些是论文里收益最稳定的任务；
- **没有标注示例，或示例成本很高**：Zero-shot-CoT 不需要任务示例；
- **模型足够大**：论文里 13B 以下的 2022 年模型基本无效；今天的阈值不同，但仍建议先做小规模验证；
- **可以接受两次调用和更长的输出**：成本要按两次调用和更长输出估算。

### 不适用场景

- **单步任务**：SingleEq、AddSub 这类题，CoT 不涨甚至略降；
- **常识问答**：CommonsenseQA 两列都下降，StrategyQA 的结果依赖抽取方式；
- **小模型**：GPT-2、GPT-Neo、GPT-J、T0、OPT 在论文里都没有收益；
- **严格低延迟**：两次调用加长输出，成本明显高于单次零样本；
- **输出格式必须绝对稳定**：两阶段流水线多了一个解析失败点，需要额外的容错。

### Prompt 设计

- 用**祈使句、短句、语义明确**的触发语；“Let's think step by step.” 是一个强基线，但不要假设它是唯一解；
- 至少测试 3–5 个模板；论文的 16 个模板跨度 45.7–78.7，单一模板的结果不能代表方法的上限；
- 避免误导性、无关的模板；“Don't think. Just feel.” 这类话会把性能拉回基线；
- 把触发语放在答案位置（`A:` 之后），保持问题格式稳定；
- 答案抽取用**格式特定**的提示（数值、选项、Yes/No 分开），并写健壮的解析器；
- 记录原始输出，不要只记录解析后的答案；否则无法区分“推理错”和“解析错”。

### 评测与成本

- **同时报告答案准确率和 CoT 正确率**；CommonsenseQA 上 22% 的正确样本带着错误 CoT，只看答案会高估推理质量；
- **控制 token 预算**：如果要在 Zero-shot 和 Zero-shot-CoT 之间做公平比较，让两边生成相近的 token 数，或者至少报告输出长度；
- **报告完整的 prompt 原文**：模板是方法的一部分，不公开模板的结果不可复现；
- **贪心解码优先**：论文的结论建立在贪心解码上；如果要用采样，需要单独评估方差；
- **成本按两次调用算**：第一段生成长推理，第二段再生成答案；上下文长度约为“问题 + 推理 + 触发句”。

## 15 | 关键数字与口径速查

| 数字 | 出处 | 口径 |
|---|---|---|
| 17.7 → 78.7 | Table 1 | MultiArith，text-davinci-002，左列，贪心 |
| 10.4 → 40.7 | Table 1 | GSM8K，text-davinci-002，左列，贪心 |
| 0.2 → 57.6 | Table 1 | Last Letter，作者合成的 500 题 |
| 12.8 → 91.4 | Table 1 | Coin Flip 左列；零样本基线低于随机，增益被放大 |
| 53.8 → 87.8 | Table 1 | Coin Flip 右列；“The answer is” 口径 |
| 68.8 → 64.6 | Table 1 | CommonsenseQA，下降 |
| 72.2 → 69.6 | Table 1 | AddSub，下降 |
| 74.6 → 78.0 | Table 1 | SingleEq，基本持平 |
| 78.7 / 93.0 / 33.8 | Table 2 | MultiArith：Zero-shot-CoT / 8-shot CoT / 8-shot 标准 |
| 40.7 / 48.7 / 33 / 55 | Table 2 | GSM8K：Zero-shot-CoT / 8-shot CoT / 微调 / 微调+验证器 |
| 66.1 / 43.0 | Table 2 | PaLM 540B：MultiArith / GSM8K |
| 89.0 / 70.1 | Table 2 | PaLM 540B + self-consistency（40 条路径） |
| 45.7 – 78.7 | Table 4 | instructive 模板的准确率区间 |
| 9.3 – 18.8 | Table 4 | misleading 模板的准确率区间 |
| 12 / 17 / 0.3B–540B | §4 | 数据集数 / 模型数 / 规模跨度 |
| 2 次 / 128 token / 贪心 | §3、A.4 | 调用次数 / max_tokens（PaLM 256）/ 解码 |

十条口径提醒：

- 17.7 → 78.7 和 10.4 → 40.7 是 **text-davinci-002** 的成绩，不是 PaLM 的；PaLM 是 25.5 → 66.1 和 12.5 → 43.0；
- 这两个数字是**左列**（格式特定答案提示）的结果；右列（“The answer is”）分别是 22.7 → 79.3 和 12.5 → 40.5，数值题两列一致；
- Coin Flip 的 12.8 → 91.4 要谨慎引用：左列零样本低于随机，右列基线是 53.8，增益是 34.0 而不是 78.6；
- StrategyQA 的左列 +42.1 与右列 -2.0 并存，结论依赖答案抽取方式；
- “Zero-shot-CoT 超过微调 GPT-3”仅指 GSM8K 上 40.7 对 33；微调加验证器是 55，仍然更高；
- Zero-shot-CoT 仍然低于 Few-shot-CoT：MultiArith 78.7 对 93.0，GSM8K 40.7 对 48.7；
- Zero-shot-CoT + self-consistency 不是 Zero-shot-CoT 本身；它改变了采样策略和计算预算；
- InstructGPT 的 S/M/L/XL 是 API 档位，不是公开参数量；论文 Figure 3（本文图 4）的横轴不是严格的参数规模；
- 16 个模板的准确率跨度是 45.7–78.7，单一模板的结果不能代表方法的稳健性；
- 论文没有给 12 个数据集的平均分；任何“平均提升”都需要说明任务构成和权重。

两个容易误读的数字：

- **0.2 → 57.6（Last Letter）**：这是符号任务，不是通用推理；它的规则简单、答案自由格式，CoT 的作用更接近“把步骤写出来”，不能外推到开放域推理；
- **91.4（Coin Flip）**：这是四步翻硬币的合成任务，答案空间只有 Yes/No；高准确率不代表模型会做复杂的因果推理。

## 16 | 结论

这篇论文的贡献，可以概括成一句“把示例和推理拆开”。

在它之前，CoT 的成功被归因于 few-shot 示例；在它之后，我们知道示例不是必需的。一个足够大的模型，只要一句 “Let's think step by step”，就能在算术、符号、逻辑任务上展开多步推理。这个发现把“推理能力来自哪里”的问题，从“上下文学习”推回到了“预训练”。

但它也把三个成本摆在了桌面上：

- **规模成本**：在论文的模型范围内，小模型无效，大模型才有效；触发语不是免费的午餐，它需要足够的参数和预训练；
- **措辞成本**：45.7–78.7 的模板跨度说明，prompt 是一个需要认真调的超参数，不是一句万能咒语；
- **评测成本**：答案抽取方式会改变结论，答案对不等于推理对；只看准确率，会同时高估推理、低估常识短板。

所以，更准确的说法不是“大模型是零样本推理者”，而是：**大模型内部有零样本推理的潜力，一句措辞合适的触发语可以把它调出来；但调出来的效果，取决于模型规模、模板措辞、答案抽取和任务类型。** 这篇论文的价值，在于它把这个潜力变成了一个可测量、可复现、可批评的基线；它的边界，也正好是后续所有 CoT 研究要解决的问题。

## 参考文献

1. Kojima, T., Gu, S. S., Reid, M., Matsuo, Y., and Iwasawa, Y. Large Language Models are Zero-Shot Reasoners. NeurIPS 2022. arXiv:2205.11916.
2. Wei, J., Wang, X., Schuurmans, D., Bosma, M., Chi, E., Le, Q., and Zhou, D. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.
3. Wang, X., Wei, J., Schuurmans, D., Le, Q., Chi, E., and Zhou, D. Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR 2023. arXiv:2203.11171.
4. Brown, T., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
5. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
6. Chowdhery, A., et al. PaLM: Scaling Language Modeling with Pathways. 2022. arXiv:2204.02311.
7. Rae, J. W., et al. Scaling Language Models: Methods, Analysis and Insights from Training Gopher. 2021. arXiv:2112.11446.
8. Cobbe, K., et al. Training Verifiers to Solve Math Word Problems. 2021. arXiv:2110.14168.
9. Roy, S., and Roth, D. Solving General Arithmetic Word Problems. EMNLP 2015.
10. Koncel-Kedziorski, R., Hajishirzi, H., Sabharwal, A., Etzioni, O., and Ang, S. D. Parsing Algebraic Word Problems into Equations. TACL 2015.
11. Hosseini, M. J., Hajishirzi, H., Etzioni, O., and Kushman, N. Learning to Solve Arithmetic Word Problems with Verb Categorization. EMNLP 2014.
12. Ling, W., Yogatama, D., Dyer, C., and Blunsom, P. Program Induction by Rationale Generation: Learning to Solve and Explain Algebraic Word Problems. ACL 2017.
13. Patel, A., Bhattamishra, S., and Goyal, N. Are NLP Models Really Able to Solve Simple Math Word Problems? NAACL 2021.
14. Talmor, A., Herzig, J., Lourie, N., and Berant, J. CommonsenseQA: A Question Answering Challenge Targeting Commonsense Knowledge. NAACL 2019.
15. Geva, M., Khashabi, D., Segal, E., Khot, T., Roth, D., and Berant, J. Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies. TACL 2021.
16. Srivastava, A., et al. Beyond the Imitation Game: Quantifying and Extrapolating the Capabilities of Language Models. 2022. arXiv:2206.04615.
17. Chollet, F. On the Measure of Intelligence. 2019. arXiv:1911.01547.
18. Stanovich, K. E., and West, R. F. Individual Differences in Reasoning: Implications for the Rationality Debate? Behavioral and Brain Sciences 23(5), 2000.
19. Min, S., Lyu, X., Holtzman, A., Artetxe, M., Lewis, M., Hajishirzi, H., and Zettlemoyer, L. Rethinking the Role of Demonstrations: What Makes In-Context Learning Work? EMNLP 2022. arXiv:2202.12837.
20. Reynolds, L., and McDonell, K. Prompt Programming for Large Language Models: Beyond the Few-Shot Paradigm. CHI Extended Abstracts 2021.
21. Webson, A., and Pavlick, E. Do Prompt-Based Models Really Understand the Meaning of Their Prompts? NAACL 2022.
22. Lu, Y., Bartolo, M., Moore, A., Riedel, S., and Stenetorp, P. Fantastically Ordered Prompts and Where to Find Them: Overcoming Few-Shot Prompt Order Sensitivity. ACL 2022.
23. Sanh, V., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization. ICLR 2022.
24. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., and Sutskever, I. Language Models are Unsupervised Multitask Learners. 2019.
25. Black, S., Gao, L., Wang, P., Leahy, C., and Biderman, S. GPT-Neo: Large Scale Autoregressive Language Modeling with Mesh-Tensorflow. 2021.
26. Wang, B., and Komatsuzaki, A. GPT-J-6B: A 6 Billion Parameter Autoregressive Language Model. 2021.
27. Zhang, S., et al. OPT: Open Pre-trained Transformer Language Models. 2022. arXiv:2205.01068.
28. Ahn, M., et al. Do As I Can, Not As I Say: Grounding Language in Robotic Affordances. 2022. arXiv:2204.01691.
29. Nye, M., et al. Show Your Work: Scratchpads for Intermediate Computation with Language Models. 2021. arXiv:2112.00114.
30. Zelikman, E., Wu, Y., and Goodman, N. D. STaR: Bootstrapping Reasoning with Reasoning. NeurIPS 2022. arXiv:2203.14465.
31. Rajani, N. F., McCann, B., Xiong, C., and Socher, R. Explain Yourself! Leveraging Language Models for Commonsense Reasoning. ACL 2019.
32. Shwartz, V., West, P., Le Bras, R., Bhagavatula, C., and Choi, Y. Unsupervised Commonsense Question Answering with Self-Talk. EMNLP 2020.
33. Thoppilan, R., et al. LaMDA: Language Models for Dialog Applications. 2022. arXiv:2201.08239.
34. Smith, S., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model. 2022. arXiv:2201.11990.
35. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
36. Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
37. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
38. Liu, P., et al. Pre-train, Prompt, and Predict: A Systematic Survey of Prompting Methods in Natural Language Processing. 2021. arXiv:2107.13586.
39. Gao, T., Fisch, A., and Chen, D. Making Pre-trained Language Models Better Few-Shot Learners. ACL 2021.
40. Schick, T., and Schütze, H. It's Not Just Size That Matters: Small Language Models Are Also Few-Shot Learners. NAACL 2021.
41. Shin, T., Razeghi, Y., Logan IV, R. L., Wallace, E., and Singh, S. AutoPrompt: Eliciting Knowledge from Language Models with Automatically Generated Prompts. EMNLP 2020.
42. Merity, S., Xiong, C., Bradbury, J., and Socher, R. Pointer Sentinel Mixture Models. 2016. arXiv:1609.07843.
43. Gao, L., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. 2020. arXiv:2101.00027.
44. Zhou, D., Schuurmans, D., Le, Q., Ed Chi, and Wei, J. Least-to-Most Prompting Enables Complex Reasoning in Large Language Models. ICLR 2023. arXiv:2205.10625.
45. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
46. Yao, S., et al. Tree of Thoughts: Deliberate Problem Solving with Large Language Models. NeurIPS 2023. arXiv:2305.10601.
47. Lightman, H., et al. Let's Verify Step by Step. ICLR 2024. arXiv:2305.20050.
48. Turpin, M., Michael, J., Perez, E., and Bowman, S. R. Language Models Don't Always Say What They Think: Unfaithful Explanations in Chain-of-Thought Prompting. NeurIPS 2023. arXiv:2305.04388.
49. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. 2025. arXiv:2501.12948.
50. OpenAI. Learning to Reason with LLMs. 2024.
51. Kojima, T., et al. Zero-shot-CoT: Official Code. github.com/kojima-takeshi188/zero_shot_cot.
