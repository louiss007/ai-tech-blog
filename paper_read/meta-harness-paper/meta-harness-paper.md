# 让搜索看见全部经验：Meta-Harness 端到端优化模型 Harness 精读

同一个模型，换一套 harness，在同一个基准上可以差出 6 倍。这里的 harness 不是玄学，而是一段具体代码：它决定模型每一步看到什么上下文、把什么写进记忆、什么时候检索、检索回来的内容怎么呈现。模型权重不变，只改这段代码，系统表现就会显著变化。

既然 harness 如此重要，为什么它主要还靠手工设计？因为 harness 工程不是“写一句更好的提示词”。它是在一个长程、有状态、会累积经验的程序里做修改：今天决定“把哪些例子存进记忆”，可能影响几十步之后的检索和判断；一次看似局部的改动，失败可能要到很晚才显现。人工调 harness 的循环是：看失败案例、猜原因、改一版、再跑。Meta-Harness 问的是：这个循环本身能不能自动化？

论文的答案不是“让 LLM 直接改 prompt”，而是给一个 coding agent 一个文件系统，里面放着所有历史候选的源代码、分数和执行轨迹，让它自己决定看什么、诊断什么、改什么。这个外层系统本身也是一个 harness——它决定 proposer 能看到什么信息。所以论文把它命名为 Meta-Harness：一个用来优化 harness 的 harness。

论文来自 Stanford、MIT 与 KRAFTON 的合作，作者包括 Yoonho Lee、Roshen Nair、Qizheng Zhang、Omar Khattab、Kangwook Lee、Chelsea Finn。它在三个差异很大的任务上验证了同一套循环：在线文本分类、检索增强的奥赛数学推理、以及 TerminalBench-2 上的 agentic coding。

![Agent = Model + Harness](images/fig01-harness-definition.png)

*图 1：harness 是包在模型外面的有状态程序，决定存什么、取什么、怎么呈现。模型冻结，只换 harness，系统表现就可能出现数量级差异。*

## 00 | 论文速览：不是让模型变强，而是让“改进经验”完整可见

| 项目 | 内容 |
|---|---|
| 题目 | Meta-Harness: End-to-End Optimization of Model Harnesses |
| 作者 | Yoonho Lee、Roshen Nair、Qizheng Zhang、Omar Khattab、Kangwook Lee、Chelsea Finn |
| 机构 | Stanford；MIT；KRAFTON |
| 版本 | arXiv:2603.28052v1，2026-03-30，26 页 |
| 项目页 | yoonholee.com/meta-harness |
| 代码 | github.com/stanford-iris-lab/meta-harness-tbench2-artifact（TerminalBench-2 复现件） |
| 优化对象 | 任务特定的 harness 代码；实验中每个 harness 是一个单文件 Python 程序 |
| Proposer | Claude Code + Claude Opus 4.6 |
| 评测 | 在线文本分类、检索增强数学推理、TerminalBench-2 |
| 核心主张 | 让 coding-agent proposer 通过文件系统选择性访问全部历史代码、分数与执行轨迹，可以端到端搜索 harness 代码 |

如果只记三句话：

- **harness 是决定模型“看到什么”的代码，和模型权重一样是一等公民。** 同一个模型换 harness，性能可以差 6 倍；但 harness 目前仍主要靠人工迭代。
- **现有文本优化器把反馈压缩得太狠。** 它们只给当前候选、标量分数、短模板或 LLM 摘要，而 harness 的作用跨越很多步，压缩会抹掉“把下游失败归因到早期决策”所需的信息。
- **Meta-Harness 把完整历史放进文件系统，让 coding agent 自己 grep、cat、diff。** 在文本分类上比 ACE 高 7.7 分且上下文少 4 倍；在数学检索上单个 harness 跨五个模型平均 +4.7；在 TerminalBench-2 上超过手工基线。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么 harness 工程仍然是手工活 |
| 第 2 章 | 反馈带宽差在哪里：从 0.002 到 10 MTok |
| 第 3 章 | Meta-Harness 的形式化、搜索循环与实现 |
| 第 4 章 | 为什么要在代码空间搜索，而不是在模板或摘要上搜索 |
| 第 5 章 | 在线文本分类：主结果、Pareto、消融 |
| 第 6 章 | 检索增强数学推理：一个 harness 如何跨模型迁移 |
| 第 7 章 | TerminalBench-2：自动搜索能否打赢手工 harness |
| 第 8 章 | 定性分析：六次回退之后，proposer 如何找到加性修改 |
| 第 9 章 | 泛化、成本与可检查性 |
| 第 10 章 | 与文本优化、代码搜索、记忆系统的关系 |
| 第 11 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 12 章 | 工程落地清单：论文附录 D 的六条经验 |
| 第 13 章 | 结论：任务账、反馈账、证据账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 6× | 引言 | 同一个基准上，换 harness 可造成的性能差 |
| 0.002–0.026 MTok | 论文表 1 | 已有文本优化器每次评估产生的反馈上下文 |
| 10.0 MTok | 论文表 1 | Meta-Harness 每次评估产生的日志上下文，约高三个数量级 |
| 7.7 / 4× | 论文表 2 | 文本分类平均分比 ACE 高 7.7，上下文 token 少约 4 倍 |
| 48.6 / 11.4K | 论文表 2 | Meta-Harness 选定 harness 的平均准确率与上下文 token |
| 40.9 / 50.8K | 论文表 2 | ACE 的平均准确率与上下文 token |
| 50.0 / 56.7 | 论文表 3 | 完整文件系统接口的准确率中位数 / 最好值 |
| 34.6 / 41.3 | 论文表 3 | 只给分数与代码的消融结果 |
| 34.9 / 38.7 | 论文表 3 | 分数 + LLM 摘要、不给原始轨迹的消融结果 |
| 4 次 | 论文图 1、图 4 | 追平最强文本优化器最终精度所需的评估次数 |
| 4.7 | 论文表 6 | 数学检索 harness 相对无检索基线的五模型平均提升 |
| 38.8 / 37.5 | 论文表 6 | Meta-Harness 与 BM25 检索的五模型平均准确率 |
| 73.1 / 70.2 | 论文表 5 | 九个 OOD 文本分类数据集上相对 ACE 的平均准确率 |
| 76.4 / 74.7 | 论文表 7 | TerminalBench-2，Opus 4.6 下相对 Terminus-KIRA |
| 37.6 / 35.5 | 论文表 7 | TerminalBench-2，Haiku 4.5 下相对 Goose |
| 82 个文件 | 论文表 8 | proposer 每轮读取文件数的中位数，范围 69–99 |
| 41% / 40% | 论文表 8 | 读取内容中源代码与执行轨迹的占比 |
| 80 行 | 附录 B.3 | TerminalBench-2 获胜 harness 在 Terminus-KIRA 上新增的代码量 |
| 535,356 | 论文表 10 | 数学检索语料的问题总数 |

一个必须提前说明的术语问题：论文在表格里用 “Meta-Harness” 指代**搜索到的最优 harness**，在正文其他地方又用它指代**整个搜索流程**。本文会尽量写成“Meta-Harness 流程”与“选定 harness”，避免把两者混为一谈。

## 01 | 为什么 harness 工程仍然是手工活

开篇给了一个很硬的动机：论文引用的一项基准（SWE-bench Mobile）上，同一个模型换 harness 可以产生 6 倍性能差。这个数字是否在每一个基准上都成立并不重要，重要的是它说明 harness 不是“模型外面的胶水”，而是决定模型能否把能力用出来的关键变量。

形式化地，一个 harness H 是一个有状态程序，包住固定的语言模型 M。任务实例 x 从分布 X 中采样，执行产生轨迹 τ ~ p_M(H, x)：harness 构造 prompt，模型响应，harness 更新状态，循环往复。奖励函数 r(τ, x) 给轨迹打分。目标是：

`H* = argmax_H E[r(τ, x)]`

期望同时对任务分布 X 和 harness 诱导的轨迹分布 τ ~ p_M(H, x) 取。当准确率和上下文成本等多个目标同时重要时，论文不把它们压成一个标量，而是用 Pareto 支配关系评估候选，报告得到的 frontier。这一点在文本分类实验里很关键：Meta-Harness 不是只追一个“最高分”，而是给出一条“多用上下文换多少精度”的曲线。

传统上，这个搜索由人类工程师完成：看失败案例、调整 prompt、改记忆规则、改工具调用逻辑、再跑一遍。论文想自动化的正是这个循环。

但直接把现有的文本优化器搬过来，会遇到一个结构性错配。论文把已有方法分成三类：

- **只看当前候选**：Self-Refine、OPRO、TextGrad 一类方法，条件化在当前解或当前文本反馈上，历史窗口很短。
- **主要看标量分数**：AlphaEvolve、AdaEvolve 一类方法，proposer 拿到的是程序数据库和评估分数，分数之外的诊断信息很少。
- **看摘要或短模板**：GEPA、Feedback Descent 一类方法，虽然给了 rollout 反馈，但被压缩成固定格式的反思或摘要。

论文特别强调：**这是一种为了可扩展性的工程选择，不是“长程依赖没有信息”的证据。** harness 恰恰是长程的：一次“存什么、何时取、怎么呈现”的选择，可能影响很多步之后的行为。压缩反馈经常把“下游失败对应哪个早期 harness 决策”这条线索剪断。

这个判断可以用一个很简单的例子理解。假设一个 coding agent 在第 3 步把某个中间文件删掉了，第 40 步才发现测试失败。如果 proposer 只看到“最终分数下降”，它可能去改测试命令；如果它能读到第 3 步的工具调用和第 40 步的错误栈，它才有机会把两件事连起来。Meta-Harness 的设计就是围绕“让这种连线成为可能”展开的。

## 02 | 反馈带宽：从 0.002 到 10 MTok

论文表 1 是整篇文章最值得先看的一张表。它把几种代表性文本优化器的“每次评估能产生多少反馈上下文”放在一起比较：

| 方法 | 历史范围 | 日志内容 | MTok/次 |
|---|---|---|---|
| OPRO | Window | 过去的（解，分数）对 | 0.002 |
| TextGrad | Last | 对当前产物的文本反馈 | 0.015 |
| AlphaEvolve | Window | 程序数据库 + 评估分数 | 0.022 |
| GEPA | Summary | 来自 rollout 轨迹的反思反馈 | 0.008 |
| Feedback Descent | Summary | 对比 + 文本反馈 | 0.012 |
| TTT-Discover | Window | 上一个解的片段 | 0.026 |
| Meta-Harness | Full | 全部日志与分数 | 10.0 |

单位是百万 token（MTok）。已有方法大致落在 0.002 到 0.026 MTok 之间，Meta-Harness 是 10.0 MTok。论文的说法是“约高三个数量级”；严格算，10 / 0.026 ≈ 385 倍，10 / 0.002 = 5000 倍，量级说法是粗略的，但方向很清楚。

这张表真正想说的不是“上下文越多越好”。如果是那样，把所有日志塞进一个超长 prompt 就行了。论文的关键论点是：**harness 搜索需要的不是“更多 token”，而是“可选择性访问的诊断信息”。** 一次评估可能产生上千万 token 的代码、工具调用、模型输出和状态更新；这些信息不可能整体放进 proposer 的上下文窗口，也不应该整体放进去。正确做法是让 proposer 自己决定看哪些文件、看哪一段轨迹、对比哪两个候选。

这和后训练里的“检索增强”“记忆增强”是同一个思路：外部知识或长输入不应该被一次性吞下，而应该被自适应地访问。论文把这种访问模式从“模型读外部知识”迁移到了“proposer 读历史经验”。

![反馈带宽差三个数量级](images/fig02-feedback-bandwidth.png)

*图 2：已有文本优化器每次评估的反馈上下文在 0.002–0.026 MTok；Meta-Harness 把全部代码、分数、轨迹写入文件系统，单次评估可产生约 10 MTok 的诊断信息。*

## 03 | 方法：一个用文件系统做反馈通道的 coding agent

Meta-Harness 的搜索循环非常简单，甚至可以说是“故意留白”：

1. 初始化一个候选 harness 种群 H，逐个评估，把代码、分数、轨迹写入文件系统 D。
2. 每一轮，proposer 查询 D，提出 k 个新 harness。
3. 新 harness 通过接口校验后，在 search set 上评估，结果写回 D。
4. 重复固定轮数，最后在 Pareto frontier 上做一次 test 评估。

用伪代码表示：

```text
Input: tasks X, model M, proposer P, N
Init: population H, D = empty

for H in H:
    D += (H, Evaluate(H, M, X))

for t = 1..N:
    P queries D      # grep/cat
    {H1..Hk} = P.propose()
    for H in {H1..Hk}:
        if H passes check:
            D += (H, Evaluate(H, M, X))

return Pareto_frontier(D)
```

这里有四个设计选择值得展开。

**第一，proposer 是 coding agent，不是裸 LLM。** 论文明确说，这个选择不是“用更强的模型”那么简单。原因是经验量很快超过上下文窗口，proposer 必须自己决定检查什么、如何验证修改。一个裸 LLM 只能在一个由外层循环拼好的固定 prompt 上做 next-token 预测；coding agent 可以调用 grep、cat、diff、edit，直接把“搜索”变成“在代码库里工作”。论文说，这更贴近前沿 coding assistant 被训练时的 read–write–execute 工作流。

**第二，文件系统是反馈通道，不是数据库。** 每个评估过的 harness 都有一个目录，里面有源代码、评估分数、执行轨迹（prompt、工具调用、模型输出、状态更新等）。proposer 不是把文件系统整体读进上下文，而是用终端工具按需查询。论文在 TerminalBench-2 的运行里统计：proposer 每轮读取文件数的中位数是 82，范围 69–99；其中 41% 是历史 harness 源代码，40% 是执行轨迹，6% 是分数摘要，13% 是其他文件。它还经常在一轮里引用 20 个以上历史候选。

这组数字很重要，因为它证明 proposer 的行为是**非马尔可夫的**：它不是只看上一个父代，而是经常检查大部分可用历史。这正是它和“窗口式”文本优化器的区别。

**第三，不设父代选择规则。** Meta-Harness 维护种群和 Pareto frontier，但不规定“只能从哪个父代变异”。proposer 可以看任何一个历史 harness 及其轨迹，自己决定是从强基线出发做局部修改，还是把两条成功 lineage 合并，还是重写。论文说，实践中 proposer 经常从强先验 harness 出发，但这是**涌现策略**，不是硬编码规则。

**第四，proposer 看不到 test set。** 它唯一的反馈来自 search set 和 search 运行中记录的轨迹。最终只在 Pareto frontier 上做一次 test 评估。这个隔离是实验公平性的基础，也是后面读结果时要盯住的口径。

实现上，每个 harness 是一个单文件 Python 程序，修改任务特定的 prompt、检索、记忆和编排逻辑。proposer 是 Claude Code + Opus-4.6，配一个很小的领域 skill，告诉它去哪里写新 harness、怎么检查历史、哪些文件不能改。论文说，一次典型运行大约评估 60 个 harness、跑 20 轮；具体到每个实验：文本分类是 20 轮 × 2 个候选 = 40 个候选；数学是 40 轮 = 109 个候选；TerminalBench-2 是 10 轮。

![搜索循环](images/fig03-search-loop.png)

*图 3：每个候选的代码、分数、轨迹写入文件系统；proposer 用 grep/cat/diff 选择性读取，提出新 harness；评估结果再写回。外层循环不规定父代选择，也不把历史压成摘要。*

## 04 | 为什么在代码空间搜索：从“它失败了”到“为什么失败”

harness 优化发生在代码空间，而不是 prompt 模板空间。这个区别不是实现细节，而是方法能否成立的前提。

论文给的理由是：harness 里的小改动会影响很多步之后的行为。改检索顺序、改记忆写入条件、改上下文组装方式，可能在第 5 步看不出问题，到第 50 步才以“工具调用循环”或“提前结束”的形式暴露。局部搜索启发式——比如只改一个模板、只调一个阈值——和这种长程因果关系不匹配。

执行轨迹的作用，是让 proposer 可以问“为什么”，而不只是“是多少”。论文举了 TerminalBench-2 的例子：proposer 发现前两个候选都把“结构性修复”和“prompt 模板重写”捆在一起，而两者都回退了。它于是提出一个明确的因果假设：回退的共同因素不是结构修复，而是 cleanup 导向的 prompt 让 agent 删掉了必要状态。它把 prompt 改回原样，只测试结构修复，损失从 -6.7 收窄到 -1.1，支持了这个假设。这个“识别混杂因素—隔离变量—再测试”的过程，只靠一个标量分数是做不到的。

代码空间还提供一个论文称为“自然正则化偏置”的东西：coding model 倾向于提出连贯的算法，而不是脆弱的硬编码 if-chain。这会把搜索引向可复用的上下文管理过程，而不是“针对某个测试用例打补丁”。当然，这个偏置不是保证；论文也承认需要人工检查和正则审计来防泄漏。

最后，代码空间让修改的粒度可以很粗也可以很细：从改一个检索参数，到重写整个控制流。相比之下，模板式文本优化只能在预设的槽位里填内容。论文说，Meta-Harness 的 proposer 可以“在算法结构层面修改 harness”，这是它和“prompt 优化”最本质的区别。

![代码空间与因果诊断](images/fig04-code-space-diagnosis.png)

*图 4：压缩反馈只能告诉 proposer“分数降了”；完整轨迹让它能提出“哪个早期决策导致了后面的失败”，再隔离变量、做针对性修改。*

## 05 | 实验一：在线文本分类

### 5.1 设置

任务设置沿用 Zhang et al. 与 Ye et al. 的在线文本分类：LLM 一次接收一个带标签的样本，更新记忆，最后在 held-out test set 上评估。基座模型是 GPT-OSS-120B。三个数据集覆盖不同难点：

| 数据集 | 任务 | 标签空间 |
|---|---|---|
| USPTO-50k | 从产物分子预测前体反应物 | 180 类 |
| Symptom2Disease | 从症状描述预测疾病 | 22 类 |
| LawBench | 从案情描述预测罪名 | 215 类 |

初始种群来自该设置下的主要基线：zero-shot、few-shot、ACE、MCE。搜索跑 20 轮、每轮 2 个候选，共 40 个候选 harness。对比方法包括 zero-shot、few-shot（N = 4/8/16/32/all）、ACE、MCE，以及文本优化器 GEPA、Best-of-N、OpenEvolve、TTT-Discover。文本优化器的对比使用同一个 proposer 配置（Opus-4.6 + max reasoning），只按 search-set 表现选候选，test set 留到最后。

### 5.2 主结果：平均 +7.7，上下文反而少 4 倍

| Harness | USPTO | S2D | Law | 平均 | 上下文 token |
|---|---|---|---|---|---|
| Zero-shot | 12.0 | 63.2 | 7.0 | 27.4 | 0 |
| Few-shot (8) | 14.0 | 67.9 | 21.0 | 34.3 | 2.0K |
| Few-shot (32) | 13.0 | 72.2 | 21.0 | 35.4 | 7.9K |
| Few-shot (all) | 15.0 | 78.3 | 29.0 | 40.8 | 12.3K |
| MCE | 14.0 | 83.0 | 23.0 | 40.0 | 28.5K |
| ACE | 16.0 | 77.8 | 29.0 | 40.9 | 50.8K |
| Meta-Harness | 14.0 | 86.8 | 45.0 | 48.6 | 11.4K |

选定的 harness 平均 48.6%，比 ACE 高 7.7 分，比 MCE 高 8.6 分；上下文只用 11.4K token，约为 ACE 的 1/4.5（论文取整为 4×）。这个结果有两面，读的时候要同时看到：

- **增益不是每个数据集都均匀。** USPTO 上 Meta-Harness 是 14.0，低于 ACE 的 16.0，也低于 few-shot(all) 的 15.0。平均分的提升主要来自 Symptom2Disease（86.8，比 ACE 高 9.0）和 LawBench（45.0，比 ACE 高 16.0）。所以更准确的说法是：搜索找到了一个在 LawBench 和 S2D 上明显更强、在 USPTO 上略有回退的 harness；平均收益来自任务间的取舍，不是全面碾压。
- **上下文成本的比较是“选定 harness”的，不是“搜索过程”的。** 11.4K 是部署时每次推理的额外上下文；搜索本身消耗的 token 另算。论文在文本分类里说 Meta-Harness 用 0.1× 的评估次数追平最强文本优化器，这是搜索成本的优势；部署成本的优势则是 11.4K 对 50.8K。两个账要分开看。

论文还报告了精度—上下文 Pareto 曲线。因为搜索是在代码空间做自由优化，proposer 可以根据“当前指标 + 期望的 trade-off”发现不同操作点，而不是预先锁定一个标量目标。论文表 9 给出了八个 Pareto 变体，从低上下文的 Draft Verification（40.1 分、5.4K 字符）到高精度的 Label-Primed Query（48.6 分、45.5K 字符）。注意论文表 9 的 Ctx 单位是千字符，论文表 2 是千 token；45.5K 字符大致对应 11.4K token，两者并不矛盾。

![文本分类主结果](images/fig05-text-classification.png)

*图 5：三个数据集与平均分。Meta-Harness 的平均增益主要来自 Symptom2Disease 与 LawBench；USPTO 上略低于 ACE。上下文 token 为 11.4K，低于 ACE 的 50.8K。*

![精度—上下文 Pareto](images/fig06-pareto-frontier.png)

*图 6：Meta-Harness 的八个 Pareto 变体与基线。横轴是额外上下文字符数（千），纵轴是平均准确率。搜索给出的不是单点，而是一条可选的精度—成本曲线。*

### 5.3 和文本优化器比：4 次评估追平，最终高 10 分以上

| 方法 | 准确率中位数 | 最好准确率 |
|---|---|---|
| GEPA | 32.6 | 40.2 |
| Best-of-N | 34.0 | 44.2 |
| OpenEvolve | 39.1 | 43.3 |
| TTT-Discover | 34.1 | 45.6 |
| Meta-Harness | 50.0 | 56.7 |

这张表是“搜索接口”差异最直接的证据。Meta-Harness 的**中位数**（50.0）高于所有对比方法的**最好值**（最高 45.6）。论文说，它在 0.1× 的评估次数内追平最强文本优化器的最终精度，最终最好值再高出 11.1 分（56.7 对 45.6）；论文图 4 的搜索曲线显示，它在第 4 次评估就达到了 OpenEvolve 与 TTT-Discover 的最终水平，之后继续上升。

这里有两个容易混淆的预算数字：引言说 next-best 文本优化器用了 60 次提议才达到最终精度，Meta-Harness 只用 4 次就追平；方法节说 Meta-Harness 自己跑了 40 个候选（20 轮 × 2）。60 是对比方法的提议预算，40 是 Meta-Harness 的候选数，不是同一口径；引用时建议同时注明。

### 5.4 消融：原始执行轨迹是关键

| 条件 | 分数 | 代码 | 摘要 | 轨迹 | 中位数 | 最好值 | 超过 zero-shot 的次数 |
|---|---|---|---|---|---|---|---|
| Scores Only | ✓ | ✓ | × | × | 34.6 | 41.3 | 26 |
| Scores + Summary | ✓ | ✓ | ✓ | × | 34.9 | 38.7 | 23 |
| Meta-Harness (full) | ✓ | ✓ | - | ✓ | 50.0 | 56.7 | 39 |

这个消融是全文最干净的一处因果证据。三种条件都给了代码和分数；第二种额外给 LLM 生成的摘要，但不给原始轨迹；第三种给原始执行轨迹。结果是：只给分数 34.6/41.3，加摘要 34.9/38.7，给轨迹 50.0/56.7。**完整接口的中位数，高于两个消融的最好值。** 摘要没有恢复缺失的信号，甚至可能因为压缩掉诊断细节而更差。

论文的解读是：原始执行轨迹是接口里最重要的成分。这个结论也有边界：它证明的是“在这个任务、这个 proposer、这个预算下，轨迹比摘要更有用”，不是说“任何情况下摘要都没用”。摘要更便宜、更容易扩展；当轨迹量大到 proposer 无法有效导航时，摘要可能是必要的折中。Meta-Harness 的选择是先把完整轨迹放进文件系统，再用 grep/cat 做选择性访问，而不是在入口处压缩。

![消融与文本优化器对比](images/fig07-ablation-and-optimizers.png)

*图 7：左：只给分数、加摘要、给完整轨迹三种接口的准确率；右：与 GEPA、Best-of-N、OpenEvolve、TTT-Discover 的中位数/最好值对比。*

### 5.5 搜出来的 harness：两种“问记忆”的方式

论文附录 B.1 给了两个代表性端点，正好对应 Pareto 曲线的两端：

- **Draft Verification（低上下文端）。** 两次短调用。第一次检索 5 个最相似的已标注样例，让模型给出一个草稿标签；第二次以“查询 + 草稿标签”为条件重新检索，取 5 个同标签的确认样例和 5 个不同标签的挑战样例，问模型“维持还是修正”。关键设计是第二次检索同时依赖查询和草稿预测，所以它能针对模型的当前猜测找反例，而不是只找通用近邻。如果已标注样例不足 5 个，就退回单次 few-shot。
- **Label-Primed Query（高精度端）。** 一次较大的调用，由三部分组成：先列出所有合法标签（label primer），再为每个标签检索一个与当前查询最相关的代表样例（coverage block），最后加入“查询锚定的对比对”（contrastive block）——把高度相似但标签不同的样例并排放。检索用 TF-IDF，配对规则是查询锚定，而不是与标签无关的最近邻。

两者都维护一个不断增长的已标注样例记忆，差别在于控制流：一个用两次短调用去“质疑第一猜”，一个用一次长调用把标签空间和局部决策边界都摊开。这不是人工设计的模板，而是搜索在“精度—上下文”权衡下找到的两个操作点。

## 06 | 实验二：检索增强数学推理

### 6.1 设置：不是“加检索”，而是“找对检索策略”

数学推理里的检索有一个反直觉的现象：检索在事实型任务上很有效，但在推理密集型数学基准上一直不太成功。论文的判断是，问题不在“检索本身”，而在“检索策略”：朴素的近邻检索很难在正确的形式下、把正确的解题轨迹送到模型面前。

所以论文把检索策略本身交给 Meta-Harness 搜索。语料包含八个开源数据集的 535,356 道已解问题。预处理做得很细：

- NuminaMath-1.5 过滤到竞赛数学子集；
- OpenMathReasoning 去重到每题一个解，保留独立 verifier 通过率最高的解；
- 移除来源匹配 IMO、AIME、HMMT、SMT、USAMO、Putnam 等评测家族的问题；
- 对整个语料做 exact prefix + fuzzy Jaccard（阈值 0.8）去污染，匹配评测集或 search set 的条目全部丢弃；
- 解的长度截断到 5,000 字符；运行时再限制为长度小于 4,000 字符的非空解；插入 prompt 时截断到 3,000 字符；
- 几何 route 额外构造一个难度大于 6 的 NuminaMath 硬参考索引。

搜索跑 40 轮，search set 是 250 道奥赛难度题（OlympiadBench + Omni-MATH hard），产生 109 个候选检索 harness。初始种群是 zero-shot、few-shot、ACE。最后用 GPT-OSS-20B 在 search set 上选一个 harness，在 200 道未见过的 IMO 级题目上评估：

| 评测集 | 题数 |
|---|---|
| IMO-AnswerBench | 100 |
| IMO-ProofBench | 60 |
| ArXivMath Dec. 2025 | 17 |
| ArXivMath Jan. 2026 | 23 |
| 合计 | 200 |

五个评测模型是 GPT-5.4-nano、GPT-5.4-mini、Gemini-3.1-Flash-Lite、Gemini-3-Flash、GPT-OSS-20B。除 GPT-OSS-20B 参与搜索外，另外四个模型在搜索中从未出现。指标是 pass@1，每题采样三次取平均。

对比基线里，Dense 检索使用独立的 text-embedding-3-small 编码器；BM25 是稀疏词法检索；Random Few-shot 从语料随机抽例子。Meta-Harness 不引入额外稠密编码器，它和 BM25 基线共用同一套 BM25 词法检索栈，差别在于搜出来的路由、去重、重排和截断策略。

### 6.2 结果：单个 harness 跨五个模型全部为正

| 方法 | GPT-5.4-nano | GPT-5.4-mini | Gemini-3.1-FL | Gemini-3-Flash | GPT-OSS-20B | 平均 |
|---|---|---|---|---|---|---|
| 无检索 | 23.0 | 28.8 | 28.6 | 42.6 | 47.6 | 34.1 |
| Dense k=1 | 27.1 (+4.1) | 24.5 (-4.3) | 31.3 (+2.7) | 42.3 (-0.3) | 46.9 (-0.7) | 34.4 (+0.3) |
| Dense k=5 | 31.1 (+8.1) | 28.3 (-0.5) | 37.1 (+8.5) | 47.2 (+4.6) | 46.7 (-0.9) | 38.1 (+4.0) |
| Random Few-shot | 23.1 (+0.1) | 24.5 (-4.3) | 31.0 (+2.4) | 40.4 (-2.2) | 41.8 (-5.8) | 32.2 (-1.9) |
| BM25 | 30.2 (+7.2) | 29.2 (+0.4) | 32.8 (+4.2) | 46.6 (+4.0) | 48.9 (+1.3) | 37.5 (+3.4) |
| Meta-Harness | 31.7 (+8.7) | 30.4 (+1.6) | 34.9 (+6.3) | 46.3 (+3.7) | 50.6 (+3.0) | 38.8 (+4.7) |

三个观察：

- **五个模型全部为正。** 提升从 +1.6 到 +8.7，平均 +4.7。这是“一个 harness 迁移到未见模型”的直接证据，也是全文最强的泛化结果。
- **它比最强的固定基线略好，但优势不大。** 相对 BM25 平均 +1.3（38.8 对 37.5），相对 Dense k=5 平均 +0.7（38.8 对 38.1）。真正的价值不是“大幅超过稠密检索”，而是“在稠密检索会回退的模型上不回退”：Dense k=5 在 GPT-5.4-mini 和 GPT-OSS-20B 上分别 -0.5 和 -0.9，Meta-Harness 在这两个模型上是 +1.6 和 +3.0。随机 few-shot 在三个模型上回退（GPT-5.4-mini、Gemini-3-Flash、GPT-OSS-20B），Meta-Harness 没有。
- **提升的分布不均匀。** GPT-5.4-nano 上 +8.7，GPT-5.4-mini 上只有 +1.6。论文没有把这一点解释成普遍规律，只报告了现象。比较合理的读法是：检索策略的价值取决于模型本身是否“缺”这类上下文；弱模型受益更大，强模型可能已经能自己补上。

### 6.3 搜出来的 harness 长什么样

最终 harness 是一个四路由的 BM25 程序。它不是“一个检索器”，而是一个按题型分流的策略：

| Route | 触发 | 检索与重排 | 返回 |
|---|---|---|---|
| 组合数学 | 关键词 / 正则 | BM25 取 20，去重到 8，按词法分与难度重排 | top 3 |
| 几何 | 几何记号正则 | 1 条难度大于 6 的 NuminaMath 硬参考 + 2 条原始 BM25 近邻，不重排 | 3 条 |
| 数论 | 关键词 | BM25 取 12，按词法分、难度、以及“解早期点明技巧”的小加分重排 | top 3 |
| 代数 / 其他 | 默认 | BM25 取 10，按词法分与难度重排，按 top 分数集中度自适应决定条数 | 自适应 |

所有 route 共用 BM25，但 tokenizer 是数学感知的，会把 `\frac`、`^{2}` 这类 LaTeX token 当作原子单位。几何 route 偏爱原始结构匹配，组合数学 route 偏爱去重 + 难度重排；这两条路线来自搜索中两条不同的成功 lineage，最后被 proposer 自主合并。

这个 harness 很能说明“代码空间搜索”和“prompt 搜索”的差别。它不是一段“请参考相似题目”的提示词，而是一个带路由、过滤、重排、去重、截断、自适应条数的完整程序。论文说，这类 harness 的完整实现通常在 100–1000 行代码量级。

![数学检索 harness 与结果](images/fig08-math-harness.png)

*图 8：上：四路由 BM25 检索 harness；下：五个评测模型相对无检索基线的提升。单个 harness 在五个模型上全部为正，平均 +4.7。*

## 07 | 实验三：TerminalBench-2 agentic coding

### 7.1 设置：把公开基准当作 discovery problem

TerminalBench-2 包含 89 个困难任务，要求长程、完全自主执行，涉及复杂依赖和大量领域知识。论文用两个强开源基线初始化搜索：Terminus 2 与 Terminus-KIRA。

这里有一个重要的实验设计选择：**搜索和最终评估使用同一个 89 题基准。** 论文的理由是，TerminalBench-2 本身就是一个“发现型问题”（discovery problem）：公开榜单上已经有多支队伍针对它反复迭代 harness；基准又小又贵，强行切一个 search/test split 会显著削弱搜索信号。论文还做了两项防过拟合检查：人工检查，以及用正则审计 evolved harness 是否把任务特定字符串硬编码进去。

这个选择意味着：TerminalBench-2 的结果不能被读成“在未见任务上的泛化”。它是一个“在公开、被反复优化的基准上，自动搜索能否打到前沿”的测试。论文自己也说，得到的 harness 是 specialized to the TerminalBench-2 regime；但它同时论证，长程自主完成任务是核心能力，而这个基准包含很多前沿模型和重工程 harness 都挣扎的任务。

### 7.2 结果：Opus 上 #2，Haiku 上 #1

| 模型 | Harness | 是否自动 | Pass (%) |
|---|---|---|---|
| Claude Opus 4.6 | ForgeCode | × | 81.8 |
| Claude Opus 4.6 | Meta-Harness | ✓ | 76.4 |
| Claude Opus 4.6 | Capy | × | 75.3 |
| Claude Opus 4.6 | Terminus-KIRA | × | 74.7 |
| Claude Opus 4.6 | MAYA-V2 | × | 72.1 |
| Claude Opus 4.6 | TongAgents | × | 71.9 |
| Claude Opus 4.6 | Droid | × | 69.9 |
| Claude Opus 4.6 | Mux | × | 66.5 |
| Claude Opus 4.6 | Terminus 2 | × | 62.9 |
| Claude Opus 4.6 | Claude Code | × | 58.0 |
| Claude Haiku 4.5 | Meta-Harness | ✓ | 37.6 |
| Claude Haiku 4.5 | Goose | × | 35.5 |
| Claude Haiku 4.5 | Terminus-KIRA | × | 33.7 |
| Claude Haiku 4.5 | Mini-SWE-Agent | × | 29.8 |
| Claude Haiku 4.5 | Terminus 2 | × | 28.3 |
| Claude Haiku 4.5 | Claude Code | × | 27.5 |
| Claude Haiku 4.5 | OpenHands | × | 13.9 |

在 Opus 4.6 上，Meta-Harness 达到 76.4%，超过手工工程的 Terminus-KIRA（74.7%），在 Opus 4.6 的所有 agent 中排第 2。唯一更高的是 ForgeCode（81.8%）；论文说，他们无法仅凭公开代码复现 ForgeCode 的结果，怀疑其榜单分数依赖公开仓库之外的组件。这个说明很重要：它不是“我们输了 5.4 分”，而是“我们无法验证那个更高的数”。

在更弱的 Haiku 4.5 上，提升更大：37.6%，超过次优的 Goose（35.5%）2.1 分，排第 1。

### 7.3 搜出来的 harness：80 行的环境快照

TerminalBench-2 的获胜 harness 建立在 Terminus-KIRA 之上，继承了它的原生工具调用、30KB 输出上限、多视角完成检查清单。Meta-Harness 发现的主要修改只有一个：**在 agent loop 开始前，注入环境快照。**

具体做法是：在第一次 LLM 调用之前，运行一条复合 shell 命令，收集工作目录、`/app` 目录列表（大目录截断到 20 条）、可用的编程语言及版本（Python、GCC、G++、Node、Java、Rust、Go）、包管理器（pip、apt-get）、可用内存，然后把结果作为 `[Environment Snapshot]` 块拼进初始 prompt。这条命令有 15 秒超时，失败时静默跳过，不会在异常环境里把 agent 弄坏。整个实现大约在 Terminus-KIRA 上新增 80 行。

这个修改听起来很朴素，但它的作用机制很清楚：在依赖重的任务里，agent 通常要花 2–4 个回合去试探环境里有什么；如果任务预算紧，或者早期错误假设会级联，这几回合就是 pass 与 fail 的差别。论文报告，相比 Terminus-KIRA，这个 harness 在 89 个任务中的 7 个上有提升，提升最大的是 protein-assembly 和 path-tracing；这些任务的共同点是依赖无法预先假设的领域工具（生物信息学库、渲染管线、棋类引擎、密码学工具、CoreWars 模拟器）。

![TerminalBench-2 结果](images/fig09-terminalbench.png)

*图 9：TerminalBench-2 通过率。Opus 4.6 上 Meta-Harness 76.4，排第 2；Haiku 4.5 上 37.6，排第 1。ForgeCode 的 81.8 未能从公开代码复现。*

## 08 | 定性分析：六次回退之后，proposer 如何找到加性修改

这一节是全文最有意思的部分，也是“为什么要给完整轨迹”最直观的证据。论文附录 A.2 复盘了 TerminalBench-2 的一次搜索，基线是 Terminus-KIRA，搜索日志里的基线分数是 64.4%。

先提醒一个口径：**这个 64.4% 是搜索日志里的基线，和论文表 7 最终评估的 74.7% 不是同一组数字。** 论文没有在正文解释差异来源；一种可能是搜索时的评估配置、任务子集或运行条件不同。读的时候不要把 64.4 与 76.4 直接相减，也不要拿 58.9 这样的搜索分数去对论文表 7 的最终榜单。

搜索轨迹大致是这样：

| 轮次 | 提议的修改 | 结果 | proposer 的判断 |
|---|---|---|---|
| 1 | 去掉泄漏的 CMDEND 标记 + 加循环中断 + 新的 cleanup prompt | 58.9（-5.6） | 认为标记泄漏导致模型陷入无工具调用循环 |
| 2 | 去掉 double-confirmation 完成机制 + 沿用新 prompt | 57.8（-6.7） | 认为验证螺旋来自完成标志被重置 |
| 3 | 识别混杂：共同因素不是结构修复，而是 cleanup prompt | 63.3（-1.1） | 回退 prompt，只测试标记清理与循环中断 |
| 4 | 直接修状态机：删掉重置完成标志的两行 | 仍回退 | 引用了具体轨迹：agent 解题后仍陷入 30–60 步验证螺旋 |
| 5 | 软化 cleanup 语言但保留确认 | 大幅回退 | 仍然动了 prompt |
| 6 | 智能等待：终端输出没变时轮询，减少空回合 | 回退 | 系统级优化，但仍未避开高风险区域 |
| 7 | **纯加性修改：环境快照注入初始 prompt** | **本 run 最好** | 不碰完成流程、不碰 prompt 模板、不碰观察处理 |
| 8 | 组合环境快照 + 标记清理/循环中断 | 尝试组合 | 两个正交修复，针对独立失败模式 |
| 10 | 跨 run 迁移：引用另一次搜索里“不要 cleanup 服务产物”价值 +18pp | 迁移经验 | 把别的 run 的教训带进来 |

关键转折在第 3 轮：proposer 注意到前两个候选虽然改了不同的结构，但共享同一个 prompt 重写；它明确写出“结构修复被有害的 prompt 改动混淆了”，然后把 prompt 改回原样，只测结构修复。损失从 -6.7 收窄到 -1.1，支持了这个诊断。

第 7 轮更关键：在连续六次回退之后，proposer 没有继续在控制流上打补丁，而是换了一个方向——**只做加法，不动已有机制**。它给出的理由是：前六次都改了完成流程、prompt 模板或观察处理，而这些是高风险的；环境快照只在初始 prompt 里加信息，对已经通过的任务几乎不可能造成回退，对依赖重的任务则能省掉早期探索回合。这个“为什么这次更安全”的论证，比“这次分数更高”更能说明 proposer 在做因果推理，而不是随机变异。

![proposer 的搜索轨迹](images/fig10-proposer-trajectory.png)

*图 10：TerminalBench-2 搜索轨迹。前六轮集中在控制流与 prompt，反复回退；第 7 轮转向纯加性的环境快照，成为本 run 最好候选；第 8 轮尝试组合，第 10 轮跨 run 迁移经验。*

这段轨迹也解释了为什么“只给分数”不够。如果 proposer 只看到第 1、2 轮都是 -5.6 和 -6.7，它可能得出“结构修复没用”的错误结论；只有读到两轮共享的 prompt 改动，它才能把“结构修复”和“prompt 重写”分开。论文说，这正是全历史文件系统访问能支持、而压缩反馈优化器不能支持的因果推理。

## 09 | 泛化、成本与可检查性

### 9.1 OOD 文本分类：平均 73.1，6/9 最好

论文在九个搜索中未见过的文本分类数据集上评估选定的 harness。为方便手机阅读，论文表 5 拆成三张；三张表的“平均”列相同。上下文 token 单独列在表后。

| Harness | SciC | FiNER | Amz5 | 平均 |
|---|---|---|---|---|
| Zero-shot | 32.7 | 56.0 | 52.7 | 67.0 |
| Few-shot (8) | 34.0 | 63.0 | 54.0 | 68.9 |
| Few-shot (32) | 38.7 | 62.0 | 53.3 | 69.6 |
| Few-shot (all) | 35.3 | 61.0 | 50.0 | 68.2 |
| ACE | 40.7 | 74.0 | 48.0 | 70.2 |
| Meta-Harness | 53.3 | 67.0 | 60.0 | 73.1 |

| Harness | FPB | GoEmo | Bank77 | 平均 |
|---|---|---|---|---|
| Zero-shot | 90.0 | 42.0 | 80.7 | 67.0 |
| Few-shot (8) | 90.0 | 44.0 | 82.7 | 68.9 |
| Few-shot (32) | 90.7 | 43.3 | 86.0 | 69.6 |
| Few-shot (all) | 93.3 | 42.7 | 80.7 | 68.2 |
| ACE | 96.7 | 44.0 | 83.3 | 70.2 |
| Meta-Harness | 94.0 | 46.0 | 82.7 | 73.1 |

| Harness | News | SciT | TwHate | 平均 |
|---|---|---|---|---|
| Zero-shot | 84.7 | 89.3 | 75.3 | 67.0 |
| Few-shot (8) | 84.7 | 91.3 | 76.7 | 68.9 |
| Few-shot (32) | 85.3 | 90.7 | 76.7 | 69.6 |
| Few-shot (all) | 84.0 | 90.0 | 76.7 | 68.2 |
| ACE | 86.0 | 90.7 | 68.7 | 70.2 |
| Meta-Harness | 86.7 | 91.3 | 77.3 | 73.1 |

上下文 token（九个数据集平均）：Zero-shot 0；Few-shot (8) 2.2K；Few-shot (32) 5.2K；Few-shot (all) 7.4K；ACE 11.7K；Meta-Harness 7.3K。

平均 73.1，比 ACE 高 2.9，比最好的 few-shot 高 3.5；在 9 个数据集中的 6 个上最好，上下文只用 7.3K token（ACE 是 11.7K）。论文还观察到一个反直觉现象：few-shot 例子从 32 增加到“全部”，在 9 个任务中的 7 个上反而变差。这说明“更多例子”不等于“更好上下文”；Meta-Harness 找到的策略更像是在做“选哪些例子、怎么组织”，而不是“堆更多例子”。

同样要看到边界：Meta-Harness 不是 9/9 最好。FiNER 上 67.0，低于 ACE 的 74.0；Bank77 上 82.7，低于 ACE 的 83.3；FPB 上 94.0，低于 ACE 的 96.7。平均优势来自 SciC（+12.6）、Amz5（+12.0）等任务。这符合“一个通用 harness 在不同任务上有取舍”的预期，也提醒读者不要把它读成“每个任务都更强”。

![OOD 与跨模型迁移](images/fig11-generalization.png)

*图 11：左：九个 OOD 文本分类数据集的平均准确率；右：一个数学检索 harness 在五个模型上的提升。OOD 平均 73.1（ACE 70.2），数学五模型全部为正、平均 +4.7。*

### 9.2 成本与可检查性

论文给的成本画像是：

- 一次搜索在数小时 wall-clock 内完成；
- proposer 每轮读 82 个文件（中位数），单次评估可产生约 10 MTok 日志；
- 文本分类里，4 次评估就追平最强文本优化器的最终精度，说明“单次评估更贵”可以换来“总评估次数更少”；
- 数学搜索 40 轮产生 109 个候选，最终只选一个 harness，跨五个模型评估；
- TerminalBench-2 搜索 10 轮，最终 harness 只比 Terminus-KIRA 多 80 行。

论文还强调一个被低估的优点：**代码空间的过拟合是可检查的。** 如果搜索出一个脆弱的 if-chain、硬编码的类别映射、或者针对测试任务字符串的特判，人工检查和正则审计能看见；权重空间的过拟合看不见。这个“可审计性”在安全与合规场景里可能比几分性能更重要。

## 10 | 与已有工作的关系

论文把自身定位在三条线的交叉处：外部记忆的自适应访问、可执行代码搜索、文本优化。

| 方法族 | 代表工作 | 做什么 | 与 Meta-Harness 的区别 |
|---|---|---|---|
| 文本优化 | OPRO、TextGrad、ProTeGi、GEPA、Feedback Descent | 迭代改进 prompt 或文本产物 | 反馈被窗口/标量/摘要压缩；一次只看一个候选或短历史 |
| 进化式代码搜索 | AlphaEvolve、OpenEvolve、FunSearch | 用 LLM 变异/交叉搜索程序 | 目标是单函数、无状态、标量目标；harness 是有状态、长程、跨样本累积的 |
| agent 设计搜索 | ADAS、AFlow、MemEvolve | 搜索 agent 工作流或记忆设计 | 有固定 scaffold 或预定义搜索空间；Meta-Harness 让 proposer 自由读写完整 harness |
| 外部记忆 / 自适应访问 | RAG、IRCoT、MemGPT、Recursive Language Models | 让模型按需访问外部知识 | 访问的是知识；Meta-Harness 访问的是“改进 harness 的历史经验” |
| prompt 编排框架 | LMQL、LangChain、DSPy | 提供结构化接口组织 LLM 程序 | 仍需手工设计检索/记忆/编排；Meta-Harness 搜索这些策略的实现 |

论文对 GEPA 的评价很具体：GEPA 是反馈最丰富的近邻，给每个候选的 rollout 轨迹；但它一次处理一个候选，反馈被固定 critique 格式压缩到 2–8K token，而且 critique 格式必须预先猜“什么信息相关”。Meta-Harness 让 proposer 同时访问所有历史候选，自己决定看什么。这个区别在“一个候选的失败”上不明显，在“跨候选比较、找共同混杂因素”上会被放大。

对 AlphaEvolve / OpenEvolve，论文的区别是“状态性”和“目标结构”：AlphaEvolve 类方法适合数学猜想、调度启发式、硬件 kernel 这类“单函数、干净标量目标、局部变异”的问题；harness 是跨样本累积状态、一次选择级联很多步的程序，局部变异不够。

对 DSPy / LangChain / LMQL，论文的区别是“优化层级”：这些框架让开发者更容易组织和指定 LLM 程序，但检索策略、记忆更新、编排逻辑仍要手工设计；Meta-Harness 把这些策略的实现本身当作搜索对象。

和 harness 自我改进线的关系也值得点一句。Harness² 那类工作做的是**在线、无标签**的 harness 改进：没有训练集，靠行为对比和模型判断；Meta-Harness 做的是**离线、有 search set** 的 harness 搜索：有可评估的任务集，搜出一个 harness 再部署。两者不是替代关系，而是不同约束下的两种工具：有可靠 search set 时，Meta-Harness 的端到端搜索很强；没有标签、任务分布持续变化时，在线方法更合适。Harness² 论文把 Meta-Harness 当作离线基线，并指出它使用了训练半区的优势；读两篇论文时要把这个口径差异记住。

## 11 | 证据边界：哪些结论成立，哪些还没有

Meta-Harness 的实验做得扎实，但它不是“任意领域、任意预算下的通用结论”。下面这些边界，读论文和引用数字时都值得盯住。

| 论文已支持 | 尚未建立 |
|---|---|
| 在三个差异很大的任务上，自动搜索的 harness 超过手工/已有优化器基线 | 在任意新领域都能复现同样的增益；领域适配仍需写 skill、搭 search set、写评估 |
| 给完整执行轨迹比给分数/摘要显著更好（文本分类消融） | “轨迹”是唯一关键变量；proposer 能力、文件系统结构、skill 质量也都在起作用 |
| 一个数学检索 harness 可以迁移到五个模型，平均 +4.7 | 迁移到任意模型家族、任意数学分布都成立；提升在 +1.6 到 +8.7 之间波动 |
| OOD 文本分类平均 73.1，6/9 最好 | 9/9 都最好；FiNER、Bank77、FPB 上仍低于 ACE |
| TerminalBench-2 上 Opus #2、Haiku #1 | 在未见任务上的泛化；搜索与最终评估使用同一基准，本质是 discovery problem |
| proposer 能从完整轨迹里做因果诊断（定性） | 这种诊断在所有 run 中都稳定出现；论文只复盘了一个详细案例 |
| 代码空间过拟合可检查 | 检查一定抓得住；论文用的是人工检查 + 正则审计，不是形式化保证 |

![证据边界](images/fig12-evidence-boundary.png)

*图 12：论文已支持的结论与尚未建立的结论。最稳的读法是“在合适 search set 与强 proposer 下，完整诊断经验能显著提升自动 harness 工程”，而不是“harness 搜索已通用解决”。*

再把几条具体的读法提醒列出来：

- **TerminalBench-2 不是 held-out 测试。** 搜索和最终评估都在 89 题上；论文明确说这是 discovery problem，并用人工检查与正则审计防泄漏。76.4 应该读成“在这个公开、被反复优化的基准上，自动搜索能打到前沿”，而不是“在未知任务上也能到 76.4”。
- **89 题基准的分数颗粒度很粗。** 76.4 对 74.7 是 1.7 分，约等于 1.5 个任务；Capy 75.3 与 Meta 76.4 只差 1.1 分，约 1 个任务。小差距要谨慎，论文没有报告置信区间或显著性检验。
- **榜单数字来自不同团队、不同条件。** 论文表 7 的对比方法分数取自官方 leaderboard；ForgeCode 的 81.8 论文无法从公开代码复现。跨 harness 的比较不是同一实验条件下的受控对照。
- **文本分类的平均增益不均匀。** USPTO 上 Meta-Harness 低于 ACE；OOD 的 FiNER、Bank77、FPB 也低于 ACE。平均 +7.7 是三个数据集的平均，不是每个数据集都 +7.7。
- **“Meta-Harness”在表格里是选定 harness，不是搜索流程。** 论文表 2、5、6、7 的 “Meta-Harness” 都是搜索后选出的那个 harness；搜索过程本身的成本、候选数、失败率在正文和附录里。
- **上下文单位有两套。** 论文表 2/5/6 的 Ctx 是千 token；论文表 9 的 Ctx 是千字符。45.5K 字符 ≈ 11.4K token，不要拿 45.5 和 11.4 直接比。
- **“4 次评估追平”要说清是和谁比。** 引言里的 60 次提议是对比方法的预算，方法节里的 40 个候选是 Meta-Harness 自己的预算；核心结论以论文图 1、图 4 的 4 次评估为准，引用时不要把 60 和 40 混成一个数。
- **搜索成本不是零。** 10 MTok/次的日志、82 文件/轮的读取、数十到上百个候选的评估，都是实打实的算力。论文说“数小时 wall-clock”，但没有给出与基线严格匹配的算力对比；文本分类的 0.1× 评估次数是一个维度，不能推广成“所有场景都更省”。
- **proposer 只有 Claude Code + Opus-4.6。** 论文自己在 Discussion 里说，更广泛的 proposer 研究是未来工作；skill 文本的质量是搜索质量最强的杠杆。换一个更弱的 proposer，结果可能不同。
- **没有模型权重更新，也没有 harness–权重协同进化。** 论文把 co-evolve harness 与权重列为未来方向；当前方法只改外部代码。
- **“压缩反馈是失败原因”是间接证据。** 消融比较的是“分数/摘要/轨迹”三种接口，但接口变化同时也改变了 proposer 能采取的行动空间（能否读原始代码、能否跨候选比较）。它能支持“轨迹接口更好”，但不能把收益完全归因于“反馈带宽”这一个变量。
- **数学语料的去污染做得很细，但不等于零污染。** exact prefix + fuzzy Jaccard 0.8 是强过滤，仍可能有语义等价但字面不同的问题漏过；论文没有报告污染率的上界。
- **200 道 IMO 题的评估集不大。** pass@1 三次采样取平均，单题波动会传导到平均值；+1.6 这种小提升要谨慎。
- **定性案例只有一个详细复盘。** 附录 A.2 的六轮回退很有说服力，但它是单个 run、单个任务的叙事；不能据此估计“proposer 在多大概率上会做因果诊断”。

## 12 | 工程落地清单：附录 D 的六条经验

论文附录 D 给了一份很实用的“如何在新领域跑 Meta-Harness”清单。它不是科学结论，而是工程经验；但对想复现或落地的人，可能比主结果更有用。

**第一，写好 skill。** skill 文本是搜索的主要接口，质量是“循环能不能工作”的最强杠杆。skill 应该约束输出格式和安全相关行为，说明什么被禁止、要产出什么 artifact、优化什么目标；但不要把 proposer 的诊断过程写死，要留它自由检查分数、轨迹、历史代码。论文的经验是：迭代 skill 文本对搜索质量的影响，比调迭代次数或种群大小更大；正式跑之前，先跑 3–5 轮短搜索来调试 skill。

**第二，从一个“对它足够难”的 baseline 和 search set 开始。** 先写一个简单 baseline（比如 few-shot），然后要么筛选 baseline 做错的样例，要么选一个多样化的困难子集。如果 baseline 已经饱和，搜索没有可优化的空间。search set 控制在一次 run 约 50 次完整评估的量级：分类实验 50–100 个样例，数学检索 88 道题。一个快速、有区分度的评估，比一个大而慢的评估更有价值。

**第三，把所有东西记成容易导航的格式。** 评估代码应该把代码、分数、执行轨迹写成 proposer 能可靠查询的形式：JSON 等机器可读格式、层次化目录、一致的文件名、对正则搜索友好的命名。文件系统是 proposer 的“记忆”，目录结构就是它的索引。

**第四，可选地做一个小 CLI。** 每个 harness 一个目录，历史长了以后，裸文件系统会变得难用。一个短 CLI 能列出 Pareto frontier、显示 top-k harness、对比两个 run 的代码和结果，会显著降低 proposer 的导航成本。这类 CLI 的查询方式也正好贴近 coding agent 的训练分布。如果已有离线经验（其他模型的 rollout、已解问题语料、相关论文），转成同样的目录结构，可以做 warm start。

**第五，在昂贵评估之前做轻量校验。** 写一个小测试：import 模块、实例化类、在几个样例上调用两个方法。候选 harness 先过这个测试，再进入完整评估。一个简单的测试脚本能在几秒内抓住大部分格式错误或不可运行的候选，把失败成本压到接近零。

**第六，把评估自动化，放在 proposer 外面。** 跑评估本身很简单，不值得让 proposer 做。一个独立的 harness 负责给候选打分、把结果写回文件系统；proposer 只负责读历史、提候选、改代码。

再加两条论文正文里的实现细节：每个 harness 用单文件 Python，接口校验放在评估之前；proposer 用 Claude Code + Opus-4.6，配一个最小领域 skill；一次典型 run 约 20 轮、60 个候选。这些默认值不是理论最优，但能跑通。

## 13 | 结论：任务账、反馈账、证据账

把这篇论文压缩成三本账：

**任务账。** 同一个模型换 harness 可以差 6 倍，harness 是和权重同等重要的变量。Meta-Harness 在三个差异很大的任务上证明：只要能把 harness 写成可执行代码、能提供一个可评估的 search set，端到端搜索就可以超过手工基线和已有文本优化器。文本分类 +7.7 且上下文少 4 倍；数学检索一个 harness 跨五个模型 +4.7；TerminalBench-2 在 Opus 上 #2、Haiku 上 #1。

**反馈账。** 这篇论文最核心的贡献不是“让 agent 改代码”，而是**重新设计了改进者能看到什么**。已有文本优化器把反馈压缩到 0.002–0.026 MTok；Meta-Harness 把全部代码、分数、轨迹放进文件系统，单次评估约 10 MTok，让 proposer 用 grep/cat/diff 选择性访问。消融显示：只给分数 34.6/41.3，加摘要 34.9/38.7，给原始轨迹 50.0/56.7。摘要不能替代轨迹；选择性访问比“塞进一个超长 prompt”更关键。TerminalBench-2 的六轮回退复盘进一步说明，完整轨迹让 proposer 能识别混杂因素、隔离变量、在连续失败后转向更安全的加性修改。

**证据账。** 结果很强，但边界很清楚：TerminalBench-2 的搜索与评估同基准，是 discovery problem，不是泛化测试；89 题基准的 1–2 分差距只有 1–2 个任务；文本分类和 OOD 的增益都不均匀；proposer 只测了 Claude Code + Opus-4.6；搜索本身消耗大量 token。把这篇论文读成“harness 搜索已经通用解决”会过度；读成“在合适条件下，给改进者完整诊断经验可以显著提升自动 harness 工程”是准确的。

如果只带走一个观点，我会选这个：**自动改进的瓶颈，往往不是 proposer 不够聪明，而是它看到的世界被压缩得太厉害。** Meta-Harness 的名字很贴切——它本身是一个 harness，优化的是“proposer 在搜索时能看到什么”。当搜索空间变得可访问，一个通用的 coding agent 就可能超过手工设计的搜索结构。这也是论文最后引用的“ bitter lesson”式判断：不是设计更精巧的变异算子，而是让通用 agent 直接面对可访问的搜索空间。

下一步，论文提出把 harness 与模型权重协同进化：让策略塑造模型学什么，也让模型反过来塑造策略。这条路还没有实验结果，但方向很清楚。对工程实践来说，更现实的下一步可能是：先把“日志、轨迹、可查询的文件系统”这一层做好，再谈让 agent 自动改 harness。没有可诊断的经验，搜索就只能在分数上打转。

---

## 参考文献

1. Y. Lee, R. Nair, Q. Zhang, O. Khattab, K. Lee, C. Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052v1, 2026.
2. L. A. Agrawal, S. Tan, D. Soylu, et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. arXiv:2507.19457, 2025.
3. A. Novikov, N. Vu, M. Eisenberger, et al. AlphaEvolve: A Coding Agent for Scientific and Algorithmic Discovery. arXiv:2506.13131, 2025.
4. A. Sharma. OpenEvolve: An Open-Source Evolutionary Coding Agent. GitHub, 2025.
5. M. Yuksekgonul, F. Bianchi, J. Boen, et al. TextGrad: Automatic “Differentiation” via Text. arXiv:2406.07496, 2024.
6. C. Yang, X. Wang, Y. Lu, et al. Large Language Models as Optimizers. ICLR, 2024.
7. R. Pryzant, D. Iter, J. Li, et al. Automatic Prompt Optimization with “Gradient Descent” and Beam Search. arXiv:2305.03495, 2023.
8. Y. Lee, J. Boen, C. Finn. Feedback Descent: Open-Ended Text Optimization via Pairwise Comparison. arXiv:2511.07919, 2025.
9. M. Yuksekgonul, D. Koceja, X. Li, et al. Learning to Discover at Test Time. arXiv:2601.16175, 2026.
10. Q. Zhang, C. Hu, S. Upasani, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. arXiv:2510.04618, 2025.
11. H. Ye, X. He, V. Arak, et al. Meta Context Engineering via Agentic Skill Evolution. arXiv:2601.21557, 2026.
12. M. A. Merrill, A. G. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
13. KRAFTON AI, Ludo Robotics. Terminus-KIRA: Boosting Frontier Model Performance on Terminal-Bench with Minimal Harness. GitHub, 2026.
14. S. Hu, C. Lu, J. Clune. Automated Design of Agentic Systems. ICLR, 2025.
15. J. Zhang, J. Xiang, Z. Yu, et al. AFlow: Automating Agentic Workflow Generation. arXiv:2410.10762, 2025.
16. G. Zhang, H. Ren, C. Zhan, et al. MemEvolve: Meta-Evolution of Agent Memory Systems. arXiv:2512.18746, 2025.
17. P. Lewis, E. Perez, A. Piktus, et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS, 2020.
18. H. Trivedi, N. Balasubramanian, T. Khot, A. Sabharwal. Interleaving Retrieval with Chain-of-Thought Reasoning. ACL, 2023.
19. C. Packer, V. Fang, S. G. Patil, et al. MemGPT: Towards LLMs as Operating Systems. arXiv:2310.08560, 2023.
20. A. L. Zhang, T. Kraska, O. Khattab. Recursive Language Models. arXiv:2512.24601, 2026.
21. O. Khattab, A. Singhvi, P. Maheshwari, et al. DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines. arXiv:2310.03714, 2023.
22. L. Beurer-Kellner, M. Fischer, M. Vechev. Prompting Is Programming: A Query Language for Large Language Models. PLDI, 2023.
23. R. Xu, Y. Chen, Z. CuiZhu, et al. Harness²: Recursive Agent Harnessing for an Open World. arXiv:2610.14224, 2026.
24. R. Sutton. The Bitter Lesson. 2019.
