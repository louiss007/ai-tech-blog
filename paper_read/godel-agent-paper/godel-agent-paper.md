# 让智能体改写自己的代码：Gödel Agent 与递归自改进的可运行实验

过去两年，智能体系统的能力提升，很大一部分来自“外面那层程序”：把模型调用组织成思维链、反思循环、角色辩论、工具调用、搜索树。CoT、Self-Refine、LLM Debate、Meta Agent Search 都属于这一类。它们有一个共同点——**流程是人设计的**，模型只负责在流程里生成内容。

Gödel Agent 这篇论文问了一个更激进的问题：能不能让智能体**读取并修改自己的全部代码**，包括那段“负责分析和修改代码”的代码？如果它能改自己的策略，也能改自己“改策略”的算法，那么智能体的设计空间就不再由人预先划定，而是由它在与环境交互中自己搜索。

论文给出的实现很克制：不去改模型权重，也不去改磁盘上的源文件，而是在 Python 运行时内存里做 **monkey patching**——读当前函数与类，生成新代码，写回内存，让下一层递归使用新逻辑。它从一个简单的 CoT 策略出发，在 DROP、MGSM、MMLU、GPQA 四个基准上跑 6 轮、每轮最多 30 步的自我优化。受限版本 Gödel-base 在四个任务上都达到或超过当时最强的自动智能体设计方法 Meta Agent Search；无约束版本 Gödel-free 的数字更高，但论文明确说明，这主要是因为 agent 自己跑去请求了 GPT-4o 等更强模型。

一句话概括：**Gödel Agent 不是“AI 已经能自我进化”的证明，而是一个把“自指”拆成可运行、可测量、可失败的小实验。** 它最有趣的地方，不是最后的分数，而是 Game of 24 里那个瞬间：连续六次 LLM 提示都失败之后，它把自己的求解器整个改写成了穷举搜索。

![三种智能体范式](images/fig01.png)

*图 1：手写智能体、元学习优化智能体与自指智能体；差别不在模型强弱，而在“谁有权改写策略与元策略”。*

## 00 | 论文速览：一次关于“自指”的可行性实验

| 项目 | 内容 |
|---|---|
| 题目 | Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement |
| 作者 | Xunjian Yin、Xinyi Wang、Liangming Pan、Li Lin、Xiaojun Wan、William Yang Wang |
| 机构 | 北京大学、加州大学圣塔芭芭拉分校、亚利桑那大学 |
| 发表 | ACL 2025 主会；arXiv:2410.04444v4，2025-05-31 |
| 代码 | github.com/Arvid-pku/Godel_Agent |
| 评测任务 | DROP（阅读理解）、MGSM（多语言数学）、MMLU（多任务知识）、GPQA（研究生科学） |
| 使用模型 | 优化用 gpt-4o-2024-05-13；策略与基线评测用 gpt-3.5-turbo-0125 |
| 核心主张 | 一个 LLM 智能体可以在运行时读取并改写自己的代码，从而递归地改进自己 |

如果只记三句话：

- **自指的关键不是“模型变强”，而是“代码可改”。** Gödel Agent 让 agent 检查运行时内存、生成新代码、写回自己的模块；策略 π 和元算法 I 一起进入被更新的对象。
- **受限版本在四个基准上达到或超过 Meta Agent Search。** DROP 80.9、MGSM 64.2、MMLU 70.9、GPQA 34.9；MGSM 比 Meta Agent Search 高 10.8 个百分点。
- **无约束版本的高分要另算。** Gödel-free 的 90.5 / 90.6 / 87.9 / 55.7 很亮眼，但论文说这主要来自 agent 自发调用 GPT-4o 等更强模型，不是同一口径的比较。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 三种智能体范式的自由度差在哪里 |
| 第 2 章 | 如何把“自指”写成 π 与 I 的联合递归 |
| 第 3 章 | 运行时内存、monkey patching 与递归主函数怎么实现 |
| 第 4 章 | 四个基准、六个循环、三十步的设置 |
| 第 5 章 | Gödel-base 赢了什么，Gödel-free 多出来的又是什么 |
| 第 6 章 | 它最终改出了哪些策略，动作花在哪里 |
| 第 7 章 | 消融与鲁棒性：递归靠什么站住 |
| 第 8 章 | Game of 24 的两次“换脑”与初始策略的边界 |
| 第 9 章 | 自指、测试时计算、未来方向与安全 |
| 第 10 章 | 十个容易误读的点 |
| 第 11 章 | 如果要复现，工程上要检查什么 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 80.9 / 64.2 / 70.9 / 34.9 | Table 1 | Gödel-base 在 DROP / MGSM / MMLU / GPQA 上的成绩 |
| 79.4 / 53.4 / 69.6 / 34.6 | Table 1 | Meta Agent Search 的对应成绩 |
| 90.5 / 90.6 / 87.9 / 55.7 | Table 1 | Gödel-free 的成绩；允许调用更强模型，非同口径 |
| 10.8 个百分点 | §5.3 | Gödel-base 在 MGSM 上领先 Meta Agent Search 的幅度 |
| 约 15 美元 / 300 美元 | Appendix D | 四个数据集完整进化一次的成本对比 |
| 92% / 4% / 14% | §6.2 | 100 次 MGSM 试验中：临时下降 / 意外终止 / 最终变差 |
| 6 × 30 | §5.2 | 每个任务 6 个独立自改进循环，每轮最多 30 步 |
| 128 / 800、32 / 166 | Appendix B | 除 GPQA 外：验证集 128、测试集 800；GPQA：32 / 166 |

## 01 | 起点：三种范式，三种“谁有权改写”的答案

论文把智能体系统分成三类，分类标准不是用了多少工具，而是**策略 π 和元算法 I 谁可以被更新**。

先定义几个符号。环境状态 E 属于所有可能环境的集合 S；策略 π 属于所有可能策略的集合 Π；效用函数 U: S × Π → R，把“环境 + 策略”映射成一个实数分数。一个任务可以是一个有标准答案的数学题，也可以是一段需要阅读的文本。

**第一类：手写智能体（Hand-Designed Agent）。** 人设计好流程：先 CoT，再反思，再投票；或者先分配角色，再辩论。无论环境反馈如何，策略 π 始终不变。CoT、CoT-SC、Self-Refine、LLM Debate、Step-back Abstraction、Quality-Diversity、Role Assignment 都属于这一类。它们可以很强，但强在“人把流程设计得好”，而不是“系统会改流程”。

**第二类：元学习优化智能体（Meta-Learning Optimized Agent）。** 人设计一个元学习算法 I，让 π 根据环境反馈 r 更新：

> π_{t+1} = I(π_t, r_t)，其中 r_t = U(E, π_t)

这类系统的策略会变，但**元算法 I 是固定的**。Meta Agent Search、DSPy、Symbolic Learning 等都属于这一类：它们能在人给定的搜索空间里找更好的提示、模块或流程，但“怎么找”这件事仍然是人写的。论文的批评很直接：人设计的元算法只能覆盖设计空间的一小部分，搜索不到的地方，就永远找不到。

**第三类：自指智能体（Self-Referential Agent）。** 策略 π 和元算法 I 一起更新：

> π_{t+1}, I_{t+1} = I_t(π_t, I_t, r_t, g)

其中 g 是高层目标，例如“把任务准确率做到最高”。关键在 I_t 出现在等式右边：**这一轮用来改代码的算法，本身也会被下一轮改掉**。论文把这种可自我更新的元算法称为“自指学习算法”（self-referential learning algorithm）。

![Gödel Agent 模块图](images/fig02.png)

*图 2：Decision-making 模块决定改什么；Sensor 读取自身代码，Executor 执行动作并写回代码；两者都能碰“自己的代码”。*

这个分类有一个容易被忽略的前提：**“代码”必须是策略的一部分**。在传统智能体里，代码是“实现细节”，人写完就固定；在 Gödel Agent 里，代码就是 π 和 I 的载体，读写代码就等于读写策略。也正因如此，它才有可能搜索“整个智能体设计空间”，而不是某个人预先划定的子空间。

但“整个设计空间”是概念上的说法。实际实现仍然有接口、模块名、动作集合、初始策略、工具和 prompt 的约束；论文并没有让 agent 从零发明一门语言或一个操作系统。读这篇论文时，最好把“自由度更高”理解成“可改的东西比固定流程多”，而不是“没有任何人类先验”。

## 02 | 形式化：π 与 I 的联合递归

论文的形式化很干净。普通元学习写成：

> π_{t+1} = I(π_t, r_t)，r_t = U(E, π_t)

Gödel Agent 写成：

> π_{t+1}, I_{t+1} = I_t(π_t, I_t, r_t, g)，r_t = U(E, π_t)

两者只差一个 I_t：普通方法里，I 是常量；Gödel Agent 里，I 是变量。这个差别看起来很小，但它把“优化器”也放进了优化对象。

要实现这个递归，需要给定一个初始的 (π₀, I₀)：

- **π₀**：在当前环境里执行任务的初始策略。论文统一用 CoT。
- **I₀**：递归查询 LLM、根据环境反馈改写自己代码的自指学习算法。

论文进一步把 I₀ 拆成一对互相递归的函数：决策函数 f₀ 和动作函数 o₀。f₀ 由 LLM 实现，根据当前环境 E、当前算法 (π_t, I_t) 和目标 g，决定一串动作 a₁, …, aₙ；o₀ 执行动作，并更新策略。动作集合 A 至少要包含四个动作：

- **self_inspect**：内省并读取当前算法 (π_t, I_t)。
- **interact**：调用效用函数 U 评估当前策略 π_t，拿环境反馈。
- **self_update**：用 LLM 生成新代码，把 (π_t, I_t) 改成 (π_{t+1}, I_{t+1})。
- **continue_improve**：如果没别的动作可做，递归调用决策函数 f，产生新的动作序列。

这四个动作构成了论文 Algorithm 1 的骨架：

```text
s ← SELF_INSPECT()        # read code
r ← U(E, π₀)              # score
π, s ← SELF_IMPROVE(...)  # recurse

SELF_IMPROVE(E, π, s, r, g):
  a₁…aₙ ← f₀(π, s, r, g)
  for aᵢ in a₁…aₙ:
    π, s, r ← EXECUTE(...)
  return π, s

EXECUTE(E, π, s, r, a):
  self_inspect  → s ← SELF_INSPECT()
  interact      → r ← U(E, π)
  self_update   → π, s ← a.code
  continue_improve:
    π, s ← SELF_IMPROVE(E, π, s, r, g)
```

注意两个细节。第一，`SELF_INSPECT()` 读的是“全部代码”，包括 Algorithm 1 自己；这就是自指的字面含义。第二，动作集合 A 不是静态的：论文明确说，agent 可以在训练时扩展和修改 A。也就是说，它不仅能改策略，还能改“自己能做什么动作”。

![π 与 I 的联合递归](images/fig03.png)

*图 3：普通元学习只更新 π；Gödel Agent 让 I 也进入被更新对象；四个基本动作可被 agent 自己扩展。*

论文对“自指”的定义来自 Astrachan（1994）：一个系统能分析和修改自己的代码，包括负责分析和修改的那部分代码。论文还给“self-awareness”加了一个脚注：这里只指“能内省、读取自己的代码和文件”，没有任何哲学意义上的意识含义。这个脚注很重要，后文还会回到它。

## 03 | 实现：让运行中的程序改运行中的自己

形式化只说了“可以改”，实现要回答“怎么改”。论文的方案是：**在 Python 运行时内存里做 monkey patching**。

具体拆成四件事：

**第一，通过运行时内存检查实现“自感知”。** agent 检查 Python 的局部变量和全局变量，按系统的模块结构提取变量、函数、类，理解“环境”和“自己”分别由哪些对象组成。它不是读一个静态配置文件，而是读当前正在运行的那份代码。

**第二，通过动态代码修改实现“自改进”。** agent 先推理、规划，判断要不要改；如果要改，就生成新代码，动态写进运行时内存，整合进自己的执行逻辑。它可以增加、替换、删除逻辑组件。论文用的是 monkey patching：在运行时动态修改类或模块，而不是改磁盘上的 `.py` 文件。

**第三，与环境交互拿反馈。** 每个任务提供自己的环境接口，agent 调效用函数评估当前策略；实际实现里可以用验证集提供反馈。

**第四，递归改进机制。** 每个时间步，agent 决定要执行的动作序列，包括推理、决策、执行；做完之后评估逻辑有没有变好，决定要不要进入下一轮递归。下一轮使用整份新逻辑。

这里有一个关键的工程选择：**主函数被写成递归函数，而不是循环**。传统 agent 是一个 `while` 循环，循环体固定，改不了“循环本身”；Gödel Agent 把主函数写成递归，当前层可以修改代码，下一层递归调用时就会用新代码。这样，“改主函数”才真正生效。

![运行时内存与递归深度](images/fig04.png)

*图 4：应用视角是“读状态 → 想 → 改 → 跑 → 看分数”；运行时视角是读写全局变量、函数/类与 agent_module，下一层递归使用新逻辑。*

论文还给了几条辅助设计。它们不是自指的必要条件，但决定了这个循环能不能跑稳：

- **Thinking before acting（先想再做）**：agent 可以先输出推理和分析，不立刻执行动作。消融显示这是影响最大的一个工具。
- **Error handling（错误处理）**：执行出错时，停止当前动作序列，进入下一个时间步，并把错误信息带过去。论文说，LLM 生成的代码经常出错，没有这个机制，递归很容易意外终止。
- **Additional tools（额外工具）**：执行 Python / Bash 代码、调用 LLM API。它们不是严格必需，因为 agent 可以自己实现这些基础能力；提前给是为了加速收敛。

还有一个不显眼但很重要的设计：**goal prompt 与下游任务无关**。论文 Appendix A 的 goal prompt 只告诉 agent“你是一个自进化 agent，可以改自己的逻辑、跑代码、调模型、分析错误”，并不告诉它“你在做 DROP 还是 MGSM”。具体任务通过环境反馈来理解。这样同一个实现才能套到四个不同任务上。

不过，goal prompt 里仍然有大量人类先验：它规定了 `agent_module`、`solver`、`action_adjust_logic`、`action_run_code`、`action_call_json_format_llm`、`action_evaluate_on_task`、`action_display_analysis` 这些接口，还要求“不要改函数接口”“先分析再行动”“性能不提升就换方法”。所以更准确的说法是：**Gödel Agent 把“流程设计”交给了模型，但“可改的边界”仍然是人划的。**

## 04 | 实验设置：四个基准、六个循环、三十步

论文的实验设置尽量对齐 Meta Agent Search（Hu et al., 2024），方便比较。

四个基准：

- **DROP**：阅读理解，需要离散推理（加减、计数、排序）。
- **MGSM**：多语言小学数学，测试跨语言的数学推理。
- **MMLU**：多任务知识问答，覆盖 STEM、人文、社科等。
- **GPQA**：研究生水平的科学问答，难度高、防搜索。

数据划分：GPQA 验证集 32 题、测试集 166 题；其余三个任务验证集 128 题、测试集 800 题。GPQA 评测 5 次，其余评测 1 次，保证总评测次数一致。DROP 用 one-shot，其余用 zero-shot。

优化设置：每个任务跑 **6 个独立的自改进循环**，每个循环最多 **30 次迭代**；每次迭代都让 agent 改逻辑、在验证集上看反馈，最后把优化后的 agent 放到测试集上评测。为了公平，策略和基线的评测都用 GPT-3.5；优化过程用 GPT-4o。

基线分两类。手写方法包括 CoT、CoT-SC、Self-Refine、LLM Debate、Step-back Abstraction、Quality-Diversity、Role Assignment；自动设计方法用 Meta Agent Search，这是当时最强的自动智能体设计方法。论文还设了两个 Gödel Agent 版本：

- **Gödel-base**：受限版本，closed-book，solver 与评测都限制在 GPT-3.5，用于和只用 GPT-3.5 的基线公平比较。
- **Gödel-free**：无约束版本，允许 agent 自己请求 GPT-4o 等更强模型。

完整结果如下（准确率 / F1，± 为 95% bootstrap 置信区间）：

| 方法 | DROP | MGSM | MMLU | GPQA |
|---|---|---|---|---|
| CoT | 64.2 ± 0.9 | 28.0 ± 3.1 | 65.4 ± 3.3 | 29.2 ± 3.1 |
| CoT-SC | 64.4 ± 0.8 | 28.2 ± 3.1 | 65.9 ± 3.2 | 30.5 ± 3.2 |
| Self-Refine | 59.2 ± 0.9 | 27.5 ± 3.1 | 63.5 ± 3.4 | 31.6 ± 3.2 |
| LLM Debate | 60.6 ± 0.9 | 39.0 ± 3.4 | 65.6 ± 3.3 | 31.4 ± 3.2 |
| Step-back-Abs | 60.4 ± 1.0 | 31.1 ± 3.2 | 65.1 ± 3.3 | 26.9 ± 3.0 |
| Quality-Diversity | 61.8 ± 0.9 | 23.8 ± 3.0 | 65.1 ± 3.3 | 30.2 ± 3.1 |
| Role Assignment | 65.8 ± 0.9 | 30.1 ± 3.2 | 64.5 ± 3.3 | 31.1 ± 3.1 |
| Meta Agent Search | 79.4 ± 0.8 | 53.4 ± 3.5 | 69.6 ± 3.2 | 34.6 ± 3.2 |
| Gödel-base | **80.9 ± 0.8** | **64.2 ± 3.4** | **70.9 ± 3.1** | **34.9 ± 3.3** |
| Gödel-free | 90.5 ± 1.8 | 90.6 ± 2.0 | 87.9 ± 2.2 | 55.7 ± 3.1 |

![主结果](images/fig05.png)

*图 5：四个基准上的对比；手写基线取该列最好的单方法。Gödel-free 允许调用更强模型，不能和 base 直接放在同一口径里。*

## 05 | 主结果：base 赢了什么，free 多出来的又是什么

先看 **Gödel-base**。它在四个任务上都达到或超过 Meta Agent Search：

- DROP：80.9 对 79.4，高 1.5 个百分点。
- MGSM：64.2 对 53.4，高 10.8 个百分点；论文口径约 11%。
- MMLU：70.9 对 69.6，高 1.3 个百分点。
- GPQA：34.9 对 34.6，高 0.3 个百分点。

这个结果的含金量在于“同一套实现”。Meta Agent Search 需要针对不同任务设计不同的模块；Gödel Agent 只给一个 CoT 初始策略，其他组件由 agent 自己生成，然后靠环境反馈适配任务。论文把这一点称为“灵活性”：不是每个任务换一套人写流程，而是同一个框架在不同环境里自行长出不同流程。

MGSM 的 10.8 个百分点最值得注意。论文的解释是：推理类任务给 agent 留的改进空间更大。数学题有明确的验证信号，agent 可以通过“多采样 + 自验证 + 自一致性”这类组合快速提升；而 MMLU、GPQA 更依赖模型本身的知识，改流程的收益可能有限。

再看 **Gödel-free**。90.5 / 90.6 / 87.9 / 55.7 的数字确实高得多，但论文没有把它当成“同口径 SOTA”。原文说得很清楚：无约束版本显著超过所有基线，**主要是因为 agent 在某些任务上自发请求了 GPT-4o 等更强模型的帮助**。换句话说，这里有一部分提升来自“换了一个更强的模型”，而不是“把自己的逻辑改得更好”。

这不是说 free 版本没有意义。它说明自指智能体在开放环境里会主动寻找外部资源：调用更强的模型、写代码、装库、找工具。这本身就是一种“测试时计算”的扩展。但如果要问“Gödel Agent 的自改进能力有多强”，应该看 base，而不是 free。

成本是另一个亮点。论文 Appendix D 说，在四个数据集上完整跑一次进化过程（30 次递归自改进）大约花 **15 美元**，而 Meta Agent Search 大约需要 **300 美元**。论文把差距归因于“持续自优化”：agent 能根据环境反馈调整优化方向，收敛更快。不过，这个数字要谨慎看：两者的搜索预算、模型调用结构、实现效率都不同，15 美元不是“同等条件下的单位成本”，更像是一个量级参考。论文自己也说，成本的主要来源是不断增长的历史记忆；设计更好的遗忘机制，还有下降空间。

还有一个口径问题：Meta Agent Search 和手写基线的数字来自 Hu et al.（2024），不是这篇论文重新跑的。跨论文比较时，数据划分、prompt、评测脚本都可能有细微差别。论文用相同的基准和评测模型尽量对齐，但读者仍应把“超过 10.8 个百分点”理解成“在这个设置和这组引用数字下”，而不是“在任何设置下都稳定高 11%”。

## 06 | 它改出了什么：四个任务的最终策略

论文 Appendix C.1 给出了四个任务上找到的最优策略。它们不算“新算法”，更像是把已有技术按任务特点重新组合。

**DROP：多角色 + CoT + 自一致性。** agent 写了三个角色：reasoning expert、mathematical reasoning expert、historical context analyst。每个角色独立回答，每个角色采样 5 个候选，然后用 CoT 推理和自一致性投票，把答案聚合起来。代码里还有 `precision_gain` 这样的权重字段，用来控制不同角色的贡献。

**MGSM：逐步自验证 + CoT-SC。** 它要求模型分步解释、答案必须是整数、在最终确定前验证每一步；然后采样 5 个候选，按答案出现频率选最一致的那个。这个策略的关键不是“多采样”，而是“先验证再投票”。

**MMLU：few-shot + CoT-SC。** 它加入了 few-shot 示例（包括一个 Austin Powers 的单选题），用 knowledge and reasoning expert 的角色，温度调到 0.8 增加多样性，再按 A/B/C/D 的出现频率做自一致性。

**GPQA：角色化多样化 CoT-SC。** 它用 science professor 角色，温度设为 0 提高确定性，采样 5 个候选，再按 A/B/C/D 投票。

一个简化的 MGSM 策略长这样（论文 Listing 2 的骨架）：

```python
def solver(agent, task):
    # 5 个候选；要求分步推理、整数答案
    resp = agent.llm(
        task,
        model="gpt-3.5-turbo",
        n=5, temperature=0.5,
        role="math problem solver",
        verify_each_step=True,
    )
    # 统计 answer 频率，选多数答案
    # 再返回该答案对应的 reasoning
```

为便于手机阅读，上面把原 API 简化成了 `agent.llm(...)`；论文原代码调用的是 `action_call_json_format_llm`，并要求 `return_dict_keys=["reasoning", "answer"]`。

![四个任务的策略](images/fig06.png)

*图 6：四个任务的最优策略；共同点是 CoT、自一致性、角色提示、few-shot，没有一个是模型“新发明”的算法。*

这引出一个重要的判断：**Gödel Agent 的强项是“自动搜索并实现组合”，不是“自动发明新算法”。** 它找到的东西，单看每个组件都是人类已知的；新的是“在没有人类逐任务设计的情况下，自己把这些组件拼起来，并在验证集上选出来”。论文在 Game of 24 的案例里也承认：当前 LLM 很难创新到超过人类 SOTA 的算法。

动作统计也能说明它是怎么工作的。论文 Figure 4 统计了四个任务、每个任务 6 轮 × 最多 30 步的累计动作次数（按条形高度估计）：

- Self-Modify（改代码）约 270 次；
- Interact（拿反馈）约 265 次；
- Analyze（分析）约 265 次；
- Self-Aware（读代码）约 150 次；
- Error Handling（回退）约 110 次；
- Call LLM（调模型）约 25 次；
- Run Code（跑代码）约 20 次。

![动作统计](images/fig07.png)

*图 7：大部分动作花在“看”和“改”上；工具调用占比很低，说明 agent 更依赖读状态、改逻辑，而不是预先堆工具。*

这个分布和直觉一致：自指循环的核心是“读当前代码 → 分析 → 改 → 拿反馈”，而不是“调更多工具”。工具是加速器，不是发动机。

## 07 | 消融与鲁棒性：递归靠什么站住

论文在 MGSM 上做了初始工具消融，base 是 64.2：

| 去掉的组件 | MGSM | 相对 base |
|---|---|---|
| w/o think（先想再做） | 50.8 | −13.4 |
| w/o error handling（错误处理） | 49.4 | −14.8 |
| w/o run code（跑代码） | 57.1 | −7.1 |
| w/o call LLM（调模型） | 60.4 | −3.8 |

两个结论很清楚。第一，**“先想再做”影响最大**：Gödel Agent 的优化效果很大一部分来自行动前的规划和推理；如果它一上来就改代码，改坏的概率会高很多。第二，**错误处理是递归的保险丝**：LLM 生成的代码经常有错，没有“报错就停、带回错误信息、下一轮再来”的机制，循环很容易一次意外终止就再也起不来。

反过来，“跑代码”和“调模型”这两个工具影响很小。论文的解释是：agent 自己就能实现这些基础功能，提前给只是为了效率。这也提醒我们，不要把这些工具当成“能力来源”；它们只是把 agent 原本要自己写的东西提前准备好了。

鲁棒性方面，论文在 MGSM 上做了 **100 次优化试验**，结果很有意思：

- **92%** 的试验在优化过程中出现过**临时性能下降**；
- **4%** 的试验**意外终止**；
- 只有 **14%** 的试验最终结果**劣于初始策略**。

换句话说，**下降几乎是常态，但最终失败是少数**。论文把原因归给错误处理和回退机制：agent 在性能下降时能调整优化方向，或者退回之前的最优算法。它强调“最终任务表现通常超过初始基线”，但并没有说“每一步都单调提升”。

![消融与鲁棒性](images/fig08.png)

*图 8：左：thinking 和 error handling 最关键；右：100 次试验中 92% 出现临时下降，但 86% 最终不低于起点。*

论文还对比了随机采样（Appendix F、论文 Figure 6）。用 GPT-4o 做 30 次独立随机采样，prompt 与 Gödel Agent 的初始策略相同；随机采样的准确率一直在 30% 左右，而 Gödel Agent 从约 25% 爬到约 63%，中间有几次掉到 0，但很快恢复。这个对比说明：提升不是“多试几次碰运气”，而是“根据反馈改逻辑”带来的。

## 08 | 案例：Game of 24 的两次“换脑”

Game of 24 是一个很适合观察自指的任务：给四个数字，用加、减、乘、除和括号，每个数字恰好用一次，算出 24。它有明确的对错，搜索空间不大，但 LLM 直接做并不稳定。

论文做了两个代表性案例。

**案例一：从 LLM 提示切换到穷举搜索。** 初始策略是标准的 CoT：让模型分步思考，输出一个表达式。连续六次优化都没有成功之后，Gödel Agent 把这段代码整个重写，改成**穷举搜索**：枚举数字排列、枚举运算符、递归合并，直到找到等于 24 的表达式。改写后，这个任务的准确率达到 **100%**。

这是整篇论文里最像“自指”的瞬间：它不是把 prompt 改得更好，而是**换掉了求解范式**。原来的 solver 是“让 LLM 想”，新 solver 是“让程序搜”。而且这个决定不是人做的，是 agent 在多次失败后自己做的。

**案例二：继续打磨 LLM 算法。** 在另一些运行里，agent 没有换范式，而是继续优化 LLM 方法。论文 Figure 5(a) 记录了一次代表性轨迹（按图读估计）：

- 起点约 0.11；
- 加入 CoT-SC 提示后约 0.16；
- 加入 Code Verifier 后约 0.27；
- 一次 Format Error 把准确率打到 0；
- 加入 Error Handling（Revert）后回到约 0.28；
- 加入 Reflect and Multiple Trials 后约 0.36；
- 一次 Confidence Check 掉到约 0.24；
- 去掉这个检查（Remove Check）后到约 0.38。

论文说，这条路径上最大的两个增益分别来自**代码辅助验证**（提升超过 10%）和**带额外数据重试**（提升超过 15%）；agent 还学会了检索错误信息、用 error-trace 库做更细的分析、加入并行优化、改进日志、删除冗余代码。

![Game of 24 轨迹](images/fig09.png)

*图 9：一次代表性优化轨迹；格式错误把分数打到 0，回退后继续爬升；最终 0.38，仍未到 ToT 的 0.69。*

**初始策略的影响。** 论文用四种初始策略跑 Game of 24：ToT、CoT、基础提示、以及故意输出错误格式的提示。结果（按论文 Figure 5(b) 读估计）：

- ToT：起点约 0.57，终点约 0.69；
- CoT：起点约 0.21，终点约 0.45；
- 基础提示：起点约 0.11，终点约 0.38；
- 错误格式：起点 0，终点约 0.38。

规律是：**初始策略越强，收敛越快，增幅越小；初始策略越弱，收敛越慢，增幅越大。** 但无论起点多弱，最终都没有超过 ToT。论文的解释很克制：当前 LLM 还很难“发明”超出已知最优的算法；Gödel Agent 能做的是在已有算法空间里搜索、组合、调优，而不是凭空创造一个新的 SOTA。

![初始策略敏感性](images/fig10.png)

*图 10：强者收敛快、增幅小；弱者增幅大，但没有一个最终超过 ToT。*

这也是读这篇论文最需要记住的边界之一：**“能改自己的代码”不等于“能无限变强”。** 改进的上限，仍然受限于模型自身的知识和推理能力。

## 09 | 讨论：自指、测试时计算与安全

论文用一张表把人类和自指智能体做了类比：

| | 人类 | 自指智能体 |
|---|---|---|
| 智能模块 | 大脑 | LLM |
| 感知与行动模块 | 身体 | 代码与工具 |
| 自指特征 | 人能训练自己的大脑和身体，从而变强 | 智能体能改自己的代码，甚至改底层 LLM |
| 自省问题 | 大脑能认出自己是大脑吗？能感知自己的模式吗？ | LLM 能理解自己是被修改代码的一部分吗？ |

这个类比是启发式的，不是论证。论文自己也说，自指可能是 AGI 的一个基础属性，未来的 agent 应该天然具备自指能力；但随着基座模型变强，agent 可能更有效地提升自己，最终超越人类设计的边界。

论文还提出一个有意思的视角：**自指是“可执行的测试时计算”**。对 LLM 来说，测试时计算通常是在推理时多生成一些 token，把额外的思考当作最终答案的前缀；对 agent 来说，它能调工具、跑代码，测试时计算的形式多得多。Gödel Agent 在测试时修改自己的运行时代码，正是把这些多样化的测试时计算“落地”了。

未来方向，论文列了三条主线：

- **更强的优化模块**：用人类先验设计更有效的优化器，比如遗传算法、强化学习框架。
- **更大的可修改范围**：允许 agent 设计并执行代码，微调自己的 LLM 模块。
- **更好的环境反馈与任务序列**：在初始阶段用更精细的反馈和精心编排的任务序列“预热” agent，等它足够强再放到真实环境。

此外还有几个开放问题：多个 Gödel Agent 之间的集体智能；把自改进过程当作研究 agent / LLM 特性的工具；理论上的最优性与上界；以及安全。

安全部分，论文的 Ethics Statement 说得很直接：能读改自己代码的 agent 有巨大的自主性和创新潜力，但也带来伦理和安全风险。自修改可能导致不可预测的行为、错误或有害输出。论文提出两条缓解措施：

- **沙箱环境**：修改应在隔离的沙箱里发生，避免意外影响，并允许安全测试。
- **约束修改**：用明确的规则限制修改范围，在不妨碍创造力的前提下保证安全。

论文还列了限制：作为第一个自指 agent，Gödel Agent 必须自己构造所有任务相关代码，因此没有和 OpenDevin 这类经过大量人工工程的复杂系统直接比较；随着系统在自优化中变复杂，理解自己可能需要指数级更多的智能，一个一开始能完全自指的系统，可能在演化中逐渐失去这种能力（Yampolskiy, 2015）。这个“自指能力会退化”的问题，论文没有深入探索。

## 10 | 边界：十个容易误读的点

![证据边界](images/fig11.png)

*图 11：把“已由实验支持”和“尚未建立”分开，是读自指/自改进论文最重要的习惯。*

1. **“Gödel Agent 实现了 Gödel machine。”** 没有。Gödel machine 要求“可证明最优的自我修改”，Gödel Agent 只是借用了自指的思想，没有证明搜索、没有最优性保证。名字是灵感，不是结论。
2. **“这是完整的递归自改进（RSI）。”** 不是。base 版本的基座 LLM 权重始终冻结，改的是调用模型的代码；free 版本能调用更强模型，但那是“换模型”，不是“改模型”。
3. **“它在发明新算法。”** 不准确。它找到的是 CoT、自一致性、角色提示、few-shot、穷举搜索的组合；这些组件都是人类已知的。新的是自动搜索、自动实现、自动选择。
4. **“self-awareness 说明它有意识。”** 不是。论文脚注明确说，这里的 self-awareness 只指内省和读取自己的代码/文件，不含任何哲学意义上的意识。
5. **“它会每一步都变好。”** 不会。92% 的试验出现过临时下降，14% 最终比初始差；论文 Figure 5(a) 里还有一次格式错误直接把准确率打到 0。
6. **“base 和 free 的差距都是自改进带来的。”** 不是。free 的高分主要来自 agent 自发调用 GPT-4o 等更强模型；论文明确把它标成无约束版本，不能和 base 同口径比较。
7. **“它在开放世界里也能这么强。”** 没有验证。四个基准都是相对封闭、可快速评估的任务；开放域、长程任务、昂贵评估的任务，utility 很难定义，反馈也很难拿。
8. **“成本只有 15 美元，所以很便宜。”** 要加限定。15 美元是四个数据集完整进化一次的量级，对比的 300 美元来自 Meta Agent Search；两者的搜索预算和实现不同，不是严格的单位成本比较。而且成本会随历史记忆增长。
9. **“它已经超过人类手写的复杂 agent。”** 论文自己否认了这一点：没有和 OpenDevin 等复杂系统直接比较，实验目的是证明“递归自改进可行”，不是“全面 SOTA”。
10. **“它可以随便改任何东西。”** 实现有明确的接口和模块约束：`agent_module`、`solver` 签名、动作名、goal prompt 都是人给的。它改的是“允许它改的那部分运行时”，不是整个系统。

## 11 | 工程启示：如果要复现或借鉴

如果要在自己的系统里尝试类似的递归自改进，下面十条可以作为检查清单。

![十条工程检查项](images/fig12.png)

*图 12：前五条决定实验是否可信，后五条决定系统是否安全、可持续。*

**第一，先锁定接口。** `solver` 的签名、`agent_module` 的契约、动作名要先定死。否则 agent 改完代码，调用方找不到入口，循环直接崩。论文的 goal prompt 里反复强调“不要改函数接口”，就是这个原因。

**第二，版本化每一次修改。** 每次 `self_update` 都保存 diff、分数、来源和父版本，能回放、能比较、能回退。只留当前版本，等于放弃了“踏脚石”。

**第三，验证集和测试集分离。** 反馈只能来自验证集，最终报告用 held-out 测试集。否则你测到的是“对反馈过拟合得有多好”，不是“自改进能力有多强”。

**第四，先算清嵌套成本。** 每评估一个候选，内层要跑很多次模型调用；成本会相乘。记录 token、金额、历史记忆大小，别等账单出来才发现预算爆了。

**第五，保留 last-known-good。** 性能下降时能退回上一个好版本。论文的 92% 临时下降之所以没有变成 92% 失败，靠的就是回退和错误处理。

**第六，沙箱、权限、静态检查。** 自修改代码是任意代码执行，必须隔离：限制文件系统、网络、进程、运行时长；对生成的代码做静态检查；禁止未沙箱执行。警告不等于防护。

**第七，全量日志。** 动作、代码 diff、错误、分数、回退都要留痕。没有日志，你无法判断“这轮提升”是逻辑变好了，还是评测器变松了。

**第八，多 seed、多轮，报告均值和方差。** 单次运行可能下降，论文自己报的是 6 个循环、100 次鲁棒性试验。不要用一次最好值代表系统能力。

**第九，防 evaluator 刷分。** utility 既是训练信号，也是攻击面。检查形状漏洞、答案泄漏、反馈污染；对“分数异常高”的候选保持警惕。

**第十，人工闸门。** 自修改代码先审后跑，分阶段放量。尤其是当 agent 能改“修改逻辑本身”时，一次坏改可能让系统再也回不来；人工闸门是最后一道保险。

## 12 | 结论：三笔账

Gödel Agent 这篇论文可以用三笔账来收尾。

**第一笔是能力账。** 受限版本 Gödel-base 在 DROP、MGSM、MMLU、GPQA 上分别达到 80.9、64.2、70.9、34.9，四项都达到或超过 Meta Agent Search；MGSM 高出 10.8 个百分点。无约束版本更高，但主要靠调用更强模型，不能算作“自改进”的净收益。这个成绩说明：在四个相对封闭的基准上，“让 agent 自己改代码”是能跑通的。

**第二笔是方法账。** 论文把自指拆成四个可观察的动作：读代码、拿反馈、改代码、递归继续。实现上用运行时内存 + monkey patching + 递归主函数，避开了“改磁盘文件”和“改模型权重”的复杂性。最有趣的证据不是分数，而是 Game of 24 里从 LLM 提示切换到穷举搜索的那一刻：它证明 agent 可以在失败后换掉自己的求解范式。

**第三笔是边界账。** 这不是完整的 RSI，基座模型没变；不是 Gödel machine，没有最优性证明；不是“AI 自动发明新算法”，找到的策略都是已知技术的重组；也不是“开放世界通用”，只在四个可快速评估的基准上验证过。92% 的临时下降、14% 的最终退化、4% 的意外终止，都在提醒：自改进是一个会失败的过程，不是一个自动向上的电梯。

所以，Gödel Agent 的意义不在于“AI 已经能自我进化”。它更像是一个**可运行的沙盘**：把“自指”从一个哲学概念，拆成读取、修改、评估、回退几个工程环节，让研究者在可控环境里观察它会怎么改、什么时候改坏、改坏之后能不能回来。

论文最后说，自指可能是 AGI 的基础属性，未来的 agent 应该天然具备这种能力；但同时也需要沙箱、约束和人类监督。这个态度，比任何一个分数都更值得记住。

## 参考文献

1. Yin, X., Wang, X., Pan, L., Lin, L., Wan, X., & Wang, W. Y. (2025). Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement. ACL 2025. arXiv:2410.04444.
2. Schmidhuber, J. (2003). Gödel Machines: Self-Referential Universal Problem Solvers Making Provably Optimal Self-Improvements. arXiv:cs/0309048.
3. Schmidhuber, J. (1987). Evolutionary Principles in Self-Referential Learning, or on Learning How to Learn: The Meta-Meta-… Hook. PhD thesis, Technische Universität München.
4. Good, I. J. (1966). Speculations Concerning the First Ultraintelligent Machine. Advances in Computers, 6, 31–88.
5. Astrachan, O. (1994). Self-Reference Is an Illustrative Essential. SIGCSE 1994, 238–242.
6. Wang, W. (2018). A Formulation of Recursive Self-Improvement and Its Possible Efficiency. arXiv:1805.06610.
7. Yampolskiy, R. V. (2015). On the Limits of Recursively Self-Improving AGI. AGI 2015, 394–403.
8. Hu, S., Lu, C., & Clune, J. (2024). Automated Design of Agentic Systems. arXiv:2408.08435.
9. Zelikman, E., Lorch, E., Mackey, L., & Kalai, A. T. (2023). Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. arXiv:2310.02304.
10. Wei, J., Wang, X., Schuurmans, D., et al. (2022). Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 35.
11. Wang, X., Wei, J., Schuurmans, D., et al. (2023). Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR 2023.
12. Madaan, A., Tandon, N., Gupta, P., et al. (2024). Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS 36.
13. Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., & Mordatch, I. (2023). Improving Factuality and Reasoning in Language Models through Multiagent Debate. arXiv:2305.14325.
14. Zheng, H. S., Mishra, S., Chen, X., et al. (2024). Take a Step Back: Evoking Reasoning via Abstraction in Large Language Models. ICLR 2024.
15. Lu, C., Lu, C., Lange, R. T., Foerster, J., Clune, J., & Ha, D. (2024). The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery. arXiv:2408.06292.
16. Xu, B., Yang, A., Lin, J., et al. (2023). ExpertPrompting: Instructing Large Language Models to Be Distinguished Experts. arXiv:2305.14688.
17. Yao, S., Yu, D., Zhao, J., et al. (2023). Tree of Thoughts: Deliberate Problem Solving with Large Language Models. NeurIPS 36.
18. Zhou, W., Ou, Y., Ding, S., et al. (2024). Symbolic Learning Enables Self-Evolving Agents. arXiv:2406.18532.
19. Khattab, O., Singhvi, A., Maheshwari, P., et al. (2023). DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines. arXiv:2310.03714.
20. Shinn, N., Cassano, F., Gopinath, A., Narasimhan, K., & Yao, S. (2024). Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 36.
21. Wang, L., Ma, C., Feng, X., et al. (2024). A Survey on Large Language Model Based Autonomous Agents. Frontiers of Computer Science, 18(6).
22. Qu, C., Dai, S., Wei, X., et al. (2024). Tool Learning with Large Language Models: A Survey. arXiv:2405.17935.
23. Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 33.
24. Hong, S., Zheng, X., Chen, J., et al. (2023). MetaGPT: Meta Programming for Multi-Agent Collaborative Framework. arXiv:2308.00352.
25. Qian, C., Cong, X., Yang, C., et al. (2023). Communicative Agents for Software Development. arXiv:2307.07924.
26. Wang, X., Li, B., Song, Y., et al. (2024). OpenDevin: An Open Platform for AI Software Developers as Generalist Agents. arXiv:2407.16741.
27. Dua, D., Wang, Y., Dasigi, P., et al. (2019). DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL 2019.
28. Shi, F., Suzgun, M., Freitag, M., et al. (2022). Language Models Are Multilingual Chain-of-Thought Reasoners. ICLR 2023.
29. Hendrycks, D., Burns, C., Basart, S., et al. (2021). Measuring Massive Multitask Language Understanding. ICLR 2021.
30. Rein, D., Hou, B. L., Stickland, A. C., et al. (2023). GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022.
