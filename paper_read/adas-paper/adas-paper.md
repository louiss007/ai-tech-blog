# 让 AI 自己发明 Agent：Automated Design of Agentic Systems 精读

今天的 LLM Agent 仍然主要是人手设计的：提示词怎么写、什么时候反思、要不要多角色辩论、工具调用接在哪一步、多个模块如何串起来，几乎都由研究者或工程师提前决定。过去两年，社区确实积累了一批有效组件——Chain-of-Thought、Self-Refine、工具调用、多智能体协作、记忆与检索——但把它们组合成针对具体任务的系统，仍要大量手工试错。

机器学习的历史反复给出同一个方向：手工特征最终被学到的特征取代，手工架构最终被搜索架构取代，手工损失函数最终被学到的损失函数取代。既然 Agent 的提示、工具、工作流本质上都是可写的代码，为什么不让 AI 自己来写、自己来试、自己来改？

这正是论文《Automated Design of Agentic Systems》要回答的问题。作者 Shengran Hu、Cong Lu 和 Jeff Clune 提出了一个新研究领域 ADAS（Automated Design of Agentic Systems），把它形式化为“搜索空间、搜索算法、评估函数”三件套，并给出一个简单但有效的算法 **Meta Agent Search**：让一个 meta agent 读归档、写代码、做两轮自反思，再在验证集上评估，把通过的新 agent 存进归档，如此迭代。

论文给出的结果很直接：在 ARC 上，搜索出的 agent 用 GPT-3.5 达到 13.7% 准确率，超过最强人工设计基线 8.0%；在四个推理与问题求解域上，DROP 的 F1 达到 79.4（最强人工 65.8）、MGSM 达到 53.4%（39.0%）、MMLU 达到 69.6%（65.9%）、GPQA 达到 34.6%（31.6%）。更值得注意的是，从数学域搜出的 agent 迁移到 GSM8K 上达到 69.5%，比最强人工基线高 25.9 个百分点；换到 Claude 3.5 Sonnet 后，ARC 最佳发现 agent 接近 50%。

一句话概括：**ADAS 不是“AI 已经能设计 AGI”的证明，而是第一次把“设计 Agent”本身变成一个可测量、可复现、可迭代的搜索问题；它最有价值的发现不是某个惊人分数，而是“代码空间 + 历史归档 + 自反思 + 验证集评估”这个循环真的能自己组合出更好的 Agent 设计。**

![Agent 设计的四代做法](images/fig01-paradigms.png)

*图 1：从手工设计、提示词优化、结构搜索到 ADAS：搜索空间逐步扩大到完整代码。*

## 00 | 论文速览：让 meta agent 在代码空间里写 agent

| 项目 | 内容 |
|---|---|
| 题目 | Automated Design of Agentic Systems |
| 作者 | Shengran Hu、Cong Lu、Jeff Clune |
| 机构 | 不列颠哥伦比亚大学、Vector Institute、Canada CIFAR AI Chair |
| 发表 | ICLR 2025；arXiv:2408.08435v2，2025-03-02（v1 2024-08-15），34 页 |
| 代码 | github.com/ShengranHu/ADAS |
| 评测 | ARC；DROP、MGSM、MMLU、GPQA；迁移到 GSM8K、GSM-Hard、SVAMP、ASDiv 等 |
| 模型 | meta agent：GPT-4o-2024-05-13（正文称 GPT-4）；被评估 agent：GPT-3.5-turbo-0125；迁移：Claude 3 Haiku、GPT-4o、Claude 3.5 Sonnet |
| 核心主张 | 把整个 agent 定义成 Python 代码，让 meta agent 迭代写新 agent，用验证集性能筛选并存入归档 |

如果只记三句话：

- **搜索空间选代码。** 不只是提示词，而是提示、工具调用、控制流、多模块协作全部以 Python 表达；语言图灵完备，理论上能表示任何 agent 设计。
- **搜索算法是 Meta Agent Search。** meta agent 读历史归档，写出 thought、name、code，做两轮自反思，跑验证集；报错就带错误信息自反思重跑，最多 5 次，最后把 agent 与分数加入归档。
- **结果与边界同样清楚。** 在 ARC 与四个域上超过选定的“最强人工设计”和 OPRO；但只做单步问答，被评估 agent 是 GPT-3.5，基座模型权重冻结，meta agent 本身不进化，也没有做多目标优化与系统化安全评测。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么“手工设计 Agent”迟早会被搜索取代 |
| 第 2 章 | ADAS 的定义、范围与相邻工作的区别 |
| 第 3 章 | 为什么把搜索空间选成代码，而不是图或提示词 |
| 第 4 章 | Meta Agent Search 的具体算法、提示词与框架 |
| 第 5 章 | 实验设置：ARC、四个域、基线、模型与评估协议 |
| 第 6 章 | ARC 结果：13.7% 是怎么一步步长出来的 |
| 第 7 章 | 四个域的主结果与“为什么差距大小不同” |
| 第 8 章 | 跨域与跨模型迁移：哪些成立，哪些有例外 |
| 第 9 章 | 搜索到底发现了什么样的 Agent |
| 第 10 章 | 初始化消融：种子有用，但不是必需 |
| 第 11 章 | 成本、安全讨论与九条未来方向 |
| 第 12 章 | 证据边界与十个容易误读的点 |
| 第 13 章 | 十条工程启示与结论 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 13.7% vs 8.0% | Figure 3a、Table 3 | ARC，GPT-3.5 评估；最强人工基线是 COT-SC 8.0% |
| 48.3% | Table 3 | ARC 最佳发现 agent 迁到 Claude 3.5 Sonnet；论文称“接近 50%” |
| 79.4 vs 65.8 | Table 1 | DROP F1；+13.6 个百分点 |
| 53.4 vs 39.0 | Table 1 | MGSM 准确率；+14.4 个百分点 |
| 69.6 vs 65.9 | Table 1 | MMLU 准确率；+3.7 个百分点 |
| 34.6 vs 31.6 | Table 1 | GPQA 准确率；+3.0 个百分点 |
| 69.5 vs 43.6 | Table 2、Table 4 | MGSM 搜出的 agent 迁到 GSM8K；+25.9 |
| 31.2 vs 18.0 | Table 2、Table 4 | 迁到 GSM-Hard；+13.2 |
| 67.5 vs 53.4 | Table 6 | 空初始化 vs 带基线种子，MGSM 上反而空初始化更高 |
| 25 / 30 轮 | §4.1、§4.2 | ARC 搜索 25 次迭代；四个域各 30 次 |
| 2 轮 / 5 次 | §3、Appendix H | 设计后 2 轮自反思；运行报错最多重试 5 次 |
| 不到 100 行 | §3 | 提供给 meta agent 的基础框架代码规模（不含注释） |
| $500 / $300 | Appendix J | ARC 单次搜索+评估；推理域单次运行，2024 年 API 价格 |

## 01 | 起点：手工设计的 Agent，正在成为新的“手工特征”

论文开篇给了一个很清晰的类比。计算机视觉早期依赖 HOG 这类人工设计的特征，后来被 CNN 从数据里学到的特征取代；模型架构从人工设计走向 Neural Architecture Search；对齐中的损失函数也开始由 FM 自动写（如 DiscoPOP）。这条线索被称为 AI-Generating Algorithms（AI-GAs）与 AutoML：把系统里原本由人拍板的部分，交给搜索或学习。

Agent 领域正处在类似的节点。论文把已有组件分成几类：提示技术、基于思维链的规划与推理、反思、外部记忆与 RAG、工具使用、多角色协作、自我指令等。类似地，The AI Scientist 展示了自动化研究流水线，OMNI-EPIC 让 FM 自动生成机器人学习环境，FunSearch、EoH 让 FM 写优化算法。问题是，这些组件只是“已发现清单”的一部分，还有大量尚未发明的组件；即使组件都被发现，把它们组合成针对海量真实任务的有效系统，组合方式仍然多到人力难以穷举。论文因此提出：**能不能自动化 agentic system 的设计？**

形式化定义非常朴素：

> Automated Design of Agentic Systems（ADAS）是这样一个过程：使用搜索算法，在搜索空间中发现 agentic system，使其优化某个评估函数。

![ADAS 的三个组件](images/fig02-three-components.png)

*图 2：ADAS 的三个组件：搜索空间定义“哪些 agent 能被表示”，搜索算法定义“如何探索”，评估函数定义“什么算好”。*

三个组件各自回答一个问题：

- **搜索空间（Search Space）**：哪些 agent 能被表示？例如 PromptBreeder 只改提示词文本，DyLAN 搜索节点连接，ADAS 这篇论文选择“完整代码空间”。
- **搜索算法（Search Algorithm）**：如何在巨大的空间里探索？需要权衡探索与利用；已有工作用强化学习或 FM 迭代生成，本文用 Meta Agent Search。
- **评估函数（Evaluation Function）**：什么算好？可以是性能、成本、时延、安全等；本文只优化验证集性能这一个目标。

这个框架本身没有复杂数学，但很有用：它把“发明 Agent”从一种含糊的工程直觉，拆成了三个可以分别改进、也可以分别被质疑的部件。后面读实验时，我们会反复回到这三项：搜索空间够不够广、搜索算法有没有退化、评估函数有没有偏。

## 02 | 定义与边界：什么算 Agent，ADAS 又改了什么

论文承认，社区对“Agent”还没有统一术语定义。本文所说的 agent，指的是**以基础模型（FM）为模块的工作流系统**，通过规划、使用工具、执行多个迭代步骤来完成任务。换句话说，一个 Agent 可以是单次调用加提示词，也可以是多模块、多轮交互的程序；关键是整个系统由代码组织，而 FM 只是其中一个可调用模块。

需要区分三件容易被混在一起的事：

| 做法 | 搜索/修改的对象 | 不动的部分 | 代表工作 |
|---|---|---|---|
| 提示词优化 | 提示词文本、角色描述 | 工作流、工具、控制流 | OPRO、PromptBreeder |
| 工作流/结构搜索 | 图节点连接、少量组件或工作流语言 | 很多组件仍固定；搜索空间受限 | DyLAN、DSPy、Trace、GPTSwarm、AutoFlow |
| 工具学习 | 工具集合或工具调用策略 | 提示与工作流大体固定 | AgentOptimizer 等 |
| ADAS（本文） | 整个 Agent 的 Python 代码 | FM 权重冻结；搜索框架固定 | Meta Agent Search、Agent Symbolic Learning 等尝试 |

论文把自己的位置说得很清楚：它不是训练模型权重，也不是只调提示词，而是**让“整个 agentic system 的实现代码”成为可搜索对象**。一个重要限定是：本文实验都在**单步问答任务**（single-step QA）上评估，虽然 Agent 内部可以多次调用 FM、做反思与集成，但并不与真实环境进行多步交互，也不调用真实搜索/数据库工具。这一点决定了结论的外推边界，后面第 12 章会展开。

## 03 | 为什么是代码空间：四个理由与一个现实折扣

ADAS 里最关键的取舍是“用什么表示 Agent”。论文选择 Python 代码，给出四个理由：

1. **表达完整性。** 大多数编程语言是图灵完备的。理论上，只要搜索得足够充分，代码空间能发现任何可能的 agentic system，包括新提示、工具调用、工作流以及任意组合。相比之下，只改提示词永远发现不了新的控制流，只在图上改边永远发现不了新的节点逻辑。
2. **可解释与可审计。** 程序代码通常人类可读，设计模式可以检查、调试、审计。对于安全治理，这比一个不可读的权重或隐式策略更有优势；论文也把“显式、可解释的工作流”视为 ADAS 提升安全性的一个论据。
3. **能继承人类已有成果。** 代码空间可以直接调用 LangChain 等框架里的工具、RAG、搜索引擎，不必从零重写。人类已经写好的组件，可以作为 meta agent 的积木。
4. **利用 FM 的编码先验。** 现代 FM 在代码上训练充分；让 FM 在代码空间里搜索，比让它在自定义图空间或 DSL 里搜索更顺手。自定义搜索空间缺少这些先验，搜索效率可能低得多。

但“图灵完备”是一个**理论陈述**，不是实验保证。实际搜索受到多重约束：基础框架只提供有限的 FM 接口与工具；搜索只跑 25 或 30 轮；每轮 meta agent 只能看有限长度的上下文；评估函数只给一个标量分数；生成代码必须能运行且不超出框架能力。更重要的是，**代码空间虽然理论上包含一切 Agent，但搜索算法只能到达它“想得到且写得对”的那一小块**。所以读结果时，更准确的说法是：“代码空间为 ADAS 提供了一个表达力强、且能利用 FM 编码能力的搜索空间”，而不是“理论上已经能搜到所有 Agent”。

这也解释了论文为什么给 meta agent 一个不到 100 行的框架，而不是完全空白：完全从零写 FM API、提示拼接、重试逻辑既低效也容易出错；提供基础函数，让 meta agent 只写核心的 `forward()`，类似 FunSearch 只要求搜索算法写核心函数。

## 04 | Meta Agent Search：算法、提示词与“不到 100 行”的框架

### 4.1 算法流程

论文附录 H 给出了完整伪代码，主循环非常短：

```text
Input:  目标域验证数据，最大迭代次数 N
Output: 发现 agent 的归档 A

用基线 agent 初始化归档 A（如 Chain-of-Thought、Self-Refine）
for i = 1 to N do
  Design Step:
    meta agent 生成新 agent：
      (a) 输出设计理由（thought）
      (b) 用代码实现设计（name + code）
      (c) 两轮自反思，确保新颖且无明显错误
  Evaluation Step:
    在目标域验证数据上评估新 agent：
      (a) 如果运行出错，带错误信息自反思并修订，最多 5 次
      (b) 每次修订后重新评估
  Update Step:
    把通过评估的 agent 及其指标加入归档 A
end for
return A
```

几个细节值得注意：

- **每轮只生成 1 个新 agent**，不是一次生成一批再挑。ARC 跑 25 轮，四个域各跑 30 轮。
- **归档是外部记忆。** 新 agent 的设计以整个归档为条件；归档里既有高分设计，也有暂时不高分的中间设计。论文强调 observe 归档里的 insights、lessons、stepping stones。
- **“有趣”没有形式化指标。** 与开放探索工作类似，论文用人类式的“interestingness”措辞引导 meta agent：要有新意、有价值，避免和已有 agent 太像；但不计算显式的新颖性分数。是否真的新颖，靠提示词里的自反思来把关。
- **评估只看验证集性能。** 论文用成功率或 F1 作为 meta agent 要最大化的指标；评估函数在本文中就是“在验证集上跑一遍，返回分数”。

![Meta Agent Search 循环](images/fig03-meta-loop.png)

*图 3：Meta Agent Search 的一轮：读归档与框架 → 写 thought/name/code → 两轮自反思 → 验证集评估（报错最多修 5 次）→ 入档，进入下一轮。*

### 4.2 提示词：把“怎么想”和“怎么写”分开

论文附录 B 公开了 meta agent 使用的主要提示词。结构可以拆成五块：

| 提示词块 | 内容要点 |
|---|---|
| 系统提示 | 要求返回格式良好的 JSON |
| 主提示 | 扮演“测试各种 agentic system 的机器学习专家”；给出领域描述；目标是最大化性能指标；要求仔细观察归档、总结洞见与踏脚石、从相关论文找灵感，最后写“THINK OUTSIDE THE BOX” |
| 框架代码 | 提供 Info、FM_Module、AgentSystem 等基础 API |
| 输出说明 | 先给 thought，再给 name，最后给 code；要求写完整、可靠、可复用代码 |
| 归档 | 已发现 agent 的列表，每轮更新 |
| 易错示例 | 列出常见实现错误，供自反思检查 |

输出 JSON 的三个字段是：

- `thought`：为什么设计这个新 Agent、整体概念、实现步骤；
- `name`：Agent 的名字（由 meta agent 自己起）；
- `code`：完整的 `forward()` 函数代码。

生成之后还有**两轮自反思**：

- 第一轮围绕三点：**Interestingness**（和归档里的实现到底差在哪、够不够新）、**Implementation Mistakes**（对照易错示例找 bug）、**Improvement**（在不改变整体设计的前提下优化细节，避免与上一个 agent 过于相似）。
- 第二轮要求继续对照“WRONG Implementation examples”修订代码，重复上一轮的 thought 和 name，只更新 reflection 与 code。

评估时如果代码运行报错，还会进入**运行时自反思**：把错误信息给 meta agent，让它保持同一设计思路，写出 debug thought 并修代码；最多重复 5 次。这个机制很工程化，但很重要：它把“写错代码”从搜索失败变成了可修复的噪声，避免因为语法/接口错误浪费一次迭代。

### 4.3 框架：只写一个 forward()

基础框架不到 100 行（不含注释），核心只有三块：

- `Info`：一个 namedtuple，字段是 name、author、content、iteration_idx。任务信息、FM 输出、反馈、工具结果都封装成 Info；多个 Info 可以拼接成结构化 prompt。
- `FM_Module`：封装一次 FM 调用。属性包括 output_fields、name、role、model、temperature；`generate_prompt()` 拼接系统与用户提示，`query()` / `__call__()` 发起调用并返回若干 Info。
- `AgentSystem.forward(taskInfo)`：唯一需要 meta agent 实现的方法；输入 taskInfo，返回 Info 或字符串答案。

![框架与 forward 示例](images/fig04-framework.png)

*图 4：框架提供 Info、FM_Module 与 AgentSystem；meta agent 只需要实现 forward()。右侧为原论文 Self-Refine 示例的精简示意。*

这个设计让搜索空间既足够开放（任意 Python 控制流都行），又有共同接口（每个 agent 都实现 forward，评估器可以统一调用）。从工程角度看，它相当于给 meta agent 一套最小 SDK，再要求它写一个函数。

## 05 | 实验设置：ARC、四个域，以及“同一套算法”

论文在两类场景上验证 Meta Agent Search：

**第一类是 ARC（Abstraction and Reasoning Corpus）挑战。** ARC 每个任务给出若干输入-输出网格示例，要求从示例中推断变换规则，再预测测试网格的输出；每道题的规则都不同，考验少样本学习、计数、几何与拓扑能力。本文遵循常见做法，要求 agent **写代码实现变换规则**而不是直接输出答案；框架里提供了两个工具函数：检查生成代码能否解示例网格、把代码应用到测试网格得到答案。数据从“Public Training Set (Easy)”中 grid 尺寸 ≤ 5×5 的题目采样，验证集 20 题、测试集 60 题；为降低 FM 随机采样方差，验证和测试各评估 5 次。搜索跑 25 轮；meta agent 用 GPT-4o-2024-05-13（正文称 GPT-4），被搜索 agent 与基线用 GPT-3.5-turbo-0125 评估以降低成本。

**第二类是四个推理与问题求解域。** 每个域独立搜索，跑 30 轮：

| 域 | 基准 | 指标 | 验证集 / 测试集 | 提问风格 | 说明 |
|---|---|---|---|---|---|
| 阅读理解 | DROP | F1 | 128 / 800 | one-shot | 段落离散推理 |
| 数学 | MGSM | 准确率 | 128 / 800 | zero-shot | 多语言小学数学 |
| 多任务 | MMLU | 准确率 | 128 / 800 | zero-shot | 多学科选择题 |
| 科学 | GPQA | 准确率 | 32 / 166 | zero-shot | GPQA diamond；评估 5 次 |

基线分为两类。第一类是五个通用 Agent 设计：

- Chain-of-Thought（COT）：先输出推理再作答；
- COT-SC：采 5 个 COT 答案再集成（多数投票或 FM 汇总）；
- Self-Refine：最多 5 轮反思修正，critic 判定正确则提前停止；
- LLM Debate：不同角色（如物理、化学专家）辩论两轮；
- Quality-Diversity：简化版 Intelligent Go-Explore，做 3 轮多样答案收集与集成。

第二类只用于四个推理域：Step-back Abstraction（先抽象原则再解题）与 Role Assignment（先选角色再作答）。此外还对比了提示词优化方法 OPRO，用来说明“学整个 Agent”优于“只优化提示词”。所有基线都用同一套框架实现，保证公平；这些基线也作为初始归档种子（ARC 5 个，四个域 7 个）。整套算法在不同任务上实现相同，唯一变化是提示词里的领域描述。

## 06 | ARC：13.7% 是怎么一步步长出来的

先看 ARC 上的结果。在 GPT-3.5 评估下，五个强人工基线分别是：COT 6.0、COT-SC 8.0、LLM Debate 4.0、Self-Refine 6.7、Quality-Diversity 7.0。Meta Agent Search 的最佳发现 agent 达到 **13.7%**，比最强人工基线 COT-SC 的 8.0% 高 5.7 个百分点，相对提升约 71%。

![ARC 搜索轨迹](images/fig05-arc-search.png)

*图 5：ARC 搜索轨迹（按 Figure 3a 读图近似）：第 3 轮出现“多 COT 生成→精炼→集成”的关键踏脚石，之后逐步叠加反馈、专家与集成，最终达到 13.7%。*

这条曲线最值得看的不是终值，而是**中间设计如何成为后续踏脚石**：

- **第 3 轮**出现一个重要模式：用多个 COT 生成候选答案，逐一精炼，再集成为最终答案。这个模式后面被反复复用。
- 之后陆续出现：**多样反馈**（第 5 轮）、**用专家评估多种特质**（效率、简洁等，第 11 轮）、**模拟类人反馈**（第 12 轮）。
- 到后期，这些部件被组合进一个更复杂的反馈机制；最终最佳 agent 并不是“突然发明”的，而是把几个早期踏脚石拼起来。

最终最佳 agent 叫 **Structured Feedback and Ensemble Agent**，结构如图 6：

![ARC 最佳发现 agent](images/fig06-arc-agent.png)

*图 6：ARC 最佳发现 agent：5 个候选 COT → 代码测试与三类反馈 → 最多 3 轮精炼 → 按通过示例数取 Top-3 → 最终决策模块生成代码。*

按附录 D 的代码，它的流程是：

1. 用 5 个初始 COT 模块（temperature=0.8）分别生成“思考 + 代码”，并立即在示例网格上运行代码，**只保留至少通过 1 个示例的候选**；
2. 对每个候选收集三类反馈：代码在示例上的执行反馈、一个“类人反馈”模块的启发式建议、三个专家（Efficiency Expert、Readability Expert、Simplicity Expert）的定向反馈；
3. 把所有反馈文本拼起来、去重，交给 Refinement Module 最多精炼 3 轮；每轮重新运行示例，保留仍能通过至少 1 个示例的版本，并更新 `correct_count`；
4. 按 `correct_count` 排序取 Top-3，连同任务、thinking、code、feedback 一起交给 Final Decision Module（temperature=0.1）生成最终代码；
5. 把最终代码应用到测试网格，预测输出并计算 Exact Match。

读代码时会发现两个有趣的细节。第一，所谓“结构化反馈”其实很粗糙：附录 D 里是 `' '.join(set(combined_feedback.split()))`，按空格切词后集合去重，**顺序会丢失**；它更多是一个可运行的想法，而不是精心设计的反馈表示。第二，这个设计明显是多个早期想法的叠加：多候选、代码执行反馈、类人反馈、专家评审、集成，分别在前几轮出现，最后一轮把它们组合起来。这也说明 Meta Agent Search 的“创新”更像是**受评估信号引导的组合搜索**，而不是 meta agent 凭空的灵感。

## 07 | 四个域：哪些提升大，哪些提升小

四个域的结果来自 Table 1：

| Agent | DROP（F1） | MGSM（Acc %） | MMLU（Acc %） | GPQA（Acc %） |
|---|---|---|---|---|
| Chain-of-Thought | 64.2 ± 0.9 | 28.0 ± 3.1 | 65.4 ± 3.3 | 29.2 ± 3.1 |
| COT-SC | 64.4 ± 0.8 | 28.2 ± 3.1 | 65.9 ± 3.2 | 30.5 ± 3.2 |
| Self-Refine | 59.2 ± 0.9 | 27.5 ± 3.1 | 63.5 ± 3.4 | 31.6 ± 3.2 |
| LLM Debate | 60.6 ± 0.9 | 39.0 ± 3.4 | 65.6 ± 3.3 | 31.4 ± 3.3 |
| Step-back Abstraction | 60.4 ± 1.0 | 31.1 ± 3.2 | 65.1 ± 3.3 | 26.9 ± 3.0 |
| Quality-Diversity | 61.8 ± 0.9 | 23.8 ± 3.0 | 65.1 ± 3.3 | 30.2 ± 3.1 |
| Role Assignment | 65.8 ± 0.9 | 30.1 ± 3.2 | 64.5 ± 3.3 | 31.1 ± 3.1 |
| Prompt Optimization（OPRO） | 69.1 ± 0.9 | 30.6 ± 3.2 | 67.6 ± 3.2 | 32.9 ± 3.2 |
| **Meta Agent Search** | **79.4 ± 0.8** | **53.4 ± 3.5** | **69.6 ± 3.2** | **34.6 ± 3.2** |

![四域主结果](images/fig07-results.png)

*图 7：四个域的“最强人工设计 vs OPRO vs Meta Agent Search”对比；数值为 Table 1 中位数与 95% bootstrap 置信区间（图略去误差条）。*

可以看到三点：

- **每个域都超过最强人工设计。** 相对提升为：DROP +13.6 点、MGSM +14.4 点、MMLU +3.7 点、GPQA +3.0 点。
- **阅读理解与数学提升最大。** 论文的解释是：这两个域中 FM 已具备足够知识，错误主要来自幻觉或计算失误，好的 agentic system（多候选、反思、验证、集成）能有效缓解；而 GPQA 与 MMLU 很多题是知识型难题，FM 本身知识不足，优化 Agent 结构能补的有限。这个解释合理但**没有直接实验验证**，更像是一个待检验的假说。
- **只优化提示词的 OPRO 明显不够。** Meta Agent Search 在四个域都超过 OPRO（+10.3、+22.8、+2.0、+1.7），尤其在数学上差距最大。这支持论文的核心论点：搜索整个 Agent 的代码（提示、工作流、控制流、多模块协作）比只调提示词有更大空间。

不过，“最强人工设计”是一个**被选定的基线集合**，不是所有已知人工 Agent 的穷举；这些基线由作者在同一框架内重新实现，数值不完全等同于各原始论文报告的最优结果。称它们“state-of-the-art hand-designed”时，读者应理解成“该文选定的七个代表性人工设计”。

## 08 | 迁移：跨域、跨模型，以及“一致”的例外

### 8.1 从数学域迁到其他数学任务

论文把在 MGSM 上搜索出的 top 3 agent 迁移到 held-out 数学基准 GSM8K、GSM-Hard、SVAMP、ASDiv。三个 agent 的名字同样由 meta agent 自动生成：Dynamic Role-Playing Architecture、Structured Multimodal Feedback Loop、Interactive Multimodal Feedback Loop。

| Agent | MGSM | GSM8K | GSM-Hard | SVAMP | ASDiv |
|---|---|---|---|---|---|
| 最强人工设计（各列不同） | 39.0 ± 3.4 | 43.6 ± 3.4 | 18.0 ± 2.7 | 78.5 ± 2.8 | 89.2 ± 2.2 |
| Dynamic Role-Playing Architecture | 53.4 ± 3.5 | 69.5 ± 3.2 | 31.2 ± 3.2 | 81.5 ± 2.6 | 91.8 ± 1.8 |
| Structured Multimodal Feedback Loop | 50.2 ± 3.5 | 64.5 ± 3.4 | 30.1 ± 3.2 | 82.6 ± 2.6 | 89.9 ± 2.1 |
| Interactive Multimodal Feedback Loop | 47.4 ± 3.5 | 64.9 ± 3.3 | 27.6 ± 3.2 | 80.6 ± 2.8 | 89.8 ± 2.1 |

三者在所有 held-out 数学域上都超过最强人工设计。最显眼的是 GSM8K 的 69.5% 对 43.6%，提升 25.9 个百分点；GSM-Hard 的 31.2% 对 18.0%，提升 13.2 个百分点。SVAMP 与 ASDiv 上人工基线已经很高（78.5、89.2），提升空间小，但仍有 2.6–4.1 个点。注意“最强人工设计”是各列的最优基线，并非同一个 agent；例如 MGSM 最优是 LLM Debate，GSM8K 最优也是 LLM Debate，GSM-Hard 最优是 Role Assignment，SVAMP/ASDiv 最优是 Self-Refine。

### 8.2 从数学迁到非数学任务

更让人意外的是，数学域搜出的 agent 也能迁移到非数学域：

| 迁移 agent（MGSM 搜索） | MMLU（Acc %） | DROP（F1） | GPQA（Acc %） |
|---|---|---|---|
| 最强人工设计（各列不同） | 65.9 ± 3.2 | 65.8 ± 0.9 | 31.6 ± 3.2 |
| Dynamic Role-Playing Architecture | 62.4 ± 3.4 | 70.4 ± 0.9 | 28.6 ± 3.1 |
| Structured Multimodal Feedback Loop | 67.0 ± 3.2 | 70.4 ± 0.9 | 28.7 ± 3.1 |
| Interactive Multimodal Feedback Loop | 64.8 ± 3.3 | 71.9 ± 0.8 | 29.9 ± 3.2 |

在 DROP 上三者都明显超过最强人工基线（最高 71.9 对 65.8）；在 MMLU 上只有 Structured Multimodal Feedback Loop（67.0）略高于 65.9，另外两个低于最强基线（62.4、64.8）；在 GPQA 上三者都低于 31.6。论文的表述是“在阅读理解与多任务上超过，或在科学上匹配”，但严格看数字，**MMLU 不是三个都赢，GPQA 是都没赢**；更准确的说法是“跨域仍具竞争力，但在知识密集的科学域没有优势”。这也和作者对 GPQA 的解释一致：知识不足时，Agent 结构优化的上限有限。

### 8.3 跨模型：从 GPT-3.5 迁到 Haiku、GPT-4o、Sonnet

论文在 ARC 上取 GPT-3.5 评估下测试准确率最高的 3 个 agent，直接迁移到 Claude 3 Haiku、GPT-4o（文中称 GPT-4）与 Claude 3.5 Sonnet：

| Agent | GPT-3.5 | Claude 3 Haiku | GPT-4o | Claude 3.5 Sonnet |
|---|---|---|---|---|
| Chain-of-Thought | 6.0 ± 2.7 | 4.3 ± 2.2 | 17.7 ± 4.4 | 25.3 ± 5.0 |
| COT-SC | 8.0 ± 3.2 | 5.3 ± 2.5 | 19.7 ± 4.5 | 26.3 ± 4.9 |
| LLM Debate | 4.0 ± 2.2 | 1.7 ± 1.5 | 19.0 ± 4.5 | 24.7 ± 4.8 |
| Self-Refine | 6.7 ± 2.7 | 6.3 ± 2.8 | 23.0 ± 5.2 | 39.3 ± 5.5 |
| Quality-Diversity | 7.0 ± 2.9 | 3.3 ± 2.2 | 23.0 ± 4.7 | 31.7 ± 5.3 |
| Structured Feedback and Ensemble Agent | 13.7 ± 3.9 | 5.0 ± 2.5 | 30.0 ± 5.2 | 38.7 ± 5.5 |
| Hierarchical Committee Reinforcement Agent | 13.3 ± 3.8 | 8.3 ± 3.2 | 32.3 ± 8.9 | 39.7 ± 5.5 |
| Dynamic Memory and Refinement Agent | 12.7 ± 3.9 | 9.7 ± 3.3 | 37.0 ± 5.3 | 48.3 ± 5.7 |

![迁移结果](images/fig08-transfer.png)

*图 8：跨数学域、跨非数学域与跨模型迁移。下方每组柱左为最强人工设计，右为该模型上最佳发现 agent。*

概览来看，发现 agent 在四种模型上都取得了比最强人工基线更好的最佳结果：GPT-3.5 13.7 vs 8.0、Haiku 9.7 vs 6.3、GPT-4o 37.0 vs 23.0、Sonnet 48.3 vs 39.3；Sonnet 上接近 50%。

但“consistently outperform”并不是逐格成立：Structured Feedback 在 Haiku 上 5.0 < 6.3，在 Sonnet 上 38.7 < 39.3；也就是说，**top 3 里有个别组合低于最强基线，只是每个模型上最佳的那个都更高**。另外，这三个 agent 是按 GPT-3.5 上的测试准确率选出的，选择本身用了测试集，存在轻微的选择偏差；好在迁移到其他模型时，评估是独立的。

论文还从跨模型结果里读出一个关于 FM 的洞见：在 GPT-3.5 上最好的 agent 有复杂反馈机制；但换到更强的模型后，反馈更简单、精炼次数更多的 Dynamic Memory and Refinement Agent 更好（Sonnet 上 48.3%）。作者推测 GPT-3.5 评估与修正答案的能力较弱，所以需要复杂反馈来补偿；更强模型则从“简单反馈 + 多轮精炼”中获益更多。这个解释有意思，但同样属于事后分析，并没有控制实验。

另外，这三个 agent 的名字并不全是自动生成的：Table 3 的脚注说明，Dynamic Memory and Refinement Agent 的原生成名令人困惑，作者手动改过名字；其余名字由 meta agent 生成。

## 09 | 搜索发现了什么：三个可读的 Agent 设计

除了数字，附录 G 给出了三个被搜索出的 agent 的完整结构，如图 9：

![三个发现的 agent](images/fig09-discovered.png)

*图 9：三个由 meta agent 命名的发现 agent：跨角色互评、分而治之、先造图再验证。*

**Multi-Step Peer Review Agent（多步同行评审）。** 四个专家模块（Physics Expert、Chemistry Expert、Biology Expert、Science Generalist）先各自作答；然后每个专家的答案由另外三个 critic（Physics Critic、Chemistry Critic、Biology Critic、General Critic）分别给反馈；每个专家带着收到的三份反馈重新作答；最后把所有专家的新 thinking 与 answer 交给 Final Decision 模块汇总。它把“多角色辩论”改造成了一个有结构的交叉评审 + 个人修订流程。

**Divide and Conquer Agent（分而治之）。** 先用 Decomposition 模块把原问题拆成若干子问题，按换行切分；再让子问题轮流分配给 Physics/Chemistry/Biology/General 四个专家（`i % len(experts)`）；最后用 Integration 模块把所有子问题解答整合成最终答案（temperature=0.1）。这是一个很经典的人类解题策略，但被 meta agent 写成了可运行的代码。

**Verified Multimodal Agent（先验证再求解）。** 它让 FM 先把问题“画出来”——生成一个文字版图示/图形表示；再用 Verification 模块检查这个表示是否准确、给出反馈与修订；最后 CoT 模块基于“已验证表示”逐步作答。需要注意的是，名字里虽然有“Multimodal”，但附录 G 的代码没有图像输入模型，它仍然是纯文本 FM 流程：所谓“visual representation”是 FM 生成的一段文字描述。名字由 meta agent 自己起，听起来很唬人，读实现才知道实际做了什么。

这也带出两点观察：

- **发现的设计模式并不神秘。** 多候选、反思、角色分工、拆解、验证、集成，这些都是人类 Agent 论文里已有的模式；Meta Agent Search 的贡献在于能针对具体域把它们组合、调整顺序、加反馈回路，而不是发明了全新的基础概念。
- **不要望名字生义。** agent 名字由 meta agent 生成，可能夸大其词；读论文附录代码比读名字可靠。附录 G 还有一个明显笔误：它把 GPQA 写成“Reading Comprehension domain (GPQA)”，而正文中 GPQA 是 Science 域、DROP 才是阅读理解；按基准名判断，这两段应来自 Science 域搜索。

## 10 | 初始化消融：种子有用，但不是必需

一个自然的问题是：如果归档里一开始没有那些强基线，Meta Agent Search 还能工作吗？附录 I 的 Table 6 给了空初始化（不放入任何人工设计）与带种子初始化的对比：

| 设置 | DROP（F1） | MGSM（Acc %） | MMLU（Acc %） | GPQA（Acc %） |
|---|---|---|---|---|
| 最强人工设计（各列不同） | 65.8 ± 0.9 | 39.0 ± 3.4 | 65.9 ± 3.2 | 31.6 ± 3.2 |
| Meta Agent Search（空初始化） | 73.9 ± 0.9 | 67.5 ± 3.3 | 68.5 ± 3.3 | 32.7 ± 3.2 |
| Meta Agent Search（基线种子） | 79.4 ± 0.8 | 53.4 ± 3.5 | 69.6 ± 3.2 | 34.6 ± 3.2 |

![初始化消融](images/fig10-init.png)

*图 10：空初始化在四个域都超过全部人工基线；数学域上空初始化反而比带种子高 14.1 个点。*

结果有两层含义：

- **代码空间本身可用。** 即使不给任何人工设计种子，空初始化也在四个域都超过了全部人工基线，说明 meta agent 能从空白归档里自己写出有效 agent，不依赖“抄基线”。
- **种子有时会限制探索。** 在阅读理解、多任务、科学三个域，带种子初始化更好；但在数学域，空初始化的 67.5% 反而高于带种子的 53.4%，差了 14.1 个点。论文的猜测是：预置的人工设计模式在有限 30 轮里限制了探索多样性，而数学题需要更多样的推理策略；没有预置模式时，搜索反而找到了更有潜力的方向。这个解释很诱人，但每个设置只报告了一次搜索，没有多种子方差，也没有控制搜索预算的细粒度消融，所以只能当作一个值得复现的现象。

同时要指出：**本文只做了初始化消融，没有做其他组件的消融**。两轮自反思、每次最多 5 次错误修复、归档里保留全部历史、提示词里的“THINK OUTSIDE THE BOX”、自动生成名字等，各自贡献多少，论文没有单独测量。这为后续工作留下了很清楚的实验缺口。

## 11 | 成本、安全与未来工作

### 11.1 成本

附录 J 给出：ARC 上一次搜索 + 评估约花 **$500**；推理与问题求解域上一次运行约花 **$300**（均为 2024 年 OpenAI API 价格）。主要开销不是 meta agent 设计，而是**评估时反复调用 gpt-3.5-turbo-0125** 来跑候选 agent 与基线。论文还指出，当时新出的 gpt-4o-mini 价格不到 gpt-3.5-turbo-0125 的三分之一、性能更好，换成它有望在更低成本下得到更好结果。

这个成本结构说明 ADAS 的瓶颈在评估：每轮都要在验证集上跑完整评测，而且当前评估只返回一个标量分数，丢掉了运行日志里的失败信息。论文把“更智能的评估函数”列为未来工作：让 meta agent 分析详细日志，从而更好地诊断失败模式；同时设计适用于主观题、无标准答案任务以及通用 Agent 的评估。

### 11.2 安全

论文的安全讨论比较克制。作者承认，在当前 FM 设置下，模型生成的代码很可能不会表现出明显的恶意行为，但由于模型能力与对齐的局限，代码仍可能造成破坏。为此他们做了三件事：**所有生成代码在隔离容器里执行；人工检查有害行为；代码库里给出清晰警告**，并称这与 SWE-Bench、Voyager 等工作的安全实践一致。

论文还讨论了“是否应该公开”：

- 发布净收益更大，因为它揭示了**用 API 访问 FM 就能实现强大 ADAS，不需要昂贵 GPU**，让社区知道这种能力的可及性与影响；
- ADAS 也可能通过自动设计显式、可解释的工作流来增强安全性，提高可控性与可审计性；
- 建议未来研究“安全 ADAS”，例如引入 Constitutional AI 之类的机制。

但要注意，这只是论文的立场与风险意识，**不是对发现 agent 的安全评测结果**：论文没有做红队、鲁棒性测试或越权行为统计。读“ADAS 更可审计”时，应把它理解为“代码表示带来审计可能性”，而不是“已经审计安全”。

![成本、安全与未来工作](images/fig11-cost-safety.png)

*图 11：成本约 $300–$500/次；安全措施为容器隔离、人工检查与警告；未来方向覆盖高阶 ADAS、在线学习、多目标、评估函数与更复杂环境等。*

### 11.3 九条未来方向

论文第 6 节列出九条未来工作，几乎每一条都对应本文的一个边界：

1. **高阶 ADAS**：meta agent 自己也是 Agent，因此可以递归地用 ADAS 改进 meta agent，甚至 meta-meta agent。本文的 meta agent 是固定的。
2. **在线持续学习**：Agent 部署后能从环境与用户反馈中持续改进；ADAS 可把这种改进自动化。
3. **多目标 ADAS**：本文只优化性能，实际还需考虑成本、时延、鲁棒性等；可结合多目标搜索算法。
4. **更好地理解 FM**：从搜索出的架构反推模型能力；例如 GPT-3.5 需要复杂反馈、更强模型更适合简单反馈 + 多精炼。
5. **更复杂的域**：本文只做单步问答，未来要扩展到多步交互、真实环境与工具。
6. **用更多现有组件做种子**：接入搜索、RAG、LangChain 工具、多模态能力与多个不同 FM，让 meta agent 按任务难度、隐私要求等灵活选择模型。
7. **更好的新颖性搜索算法**：引入 Quality-Diversity、开放探索、AI-GAs 等更精细的探索机制；本文只靠提示词鼓励“有趣”。
8. **更智能的评估函数**：分析日志、处理主观题、搜索通用型 Agent，而不是只在一个域里优化性能。
9. **从人类组织理解复杂性涌现**：Agent 系统主要运行在人类可读的自然语言上，与人类组织结构有相似性；ADAS 或可帮助我们观察简单规则如何自举出复杂组织。

## 12 | 证据边界与十个容易误读的点

把“实验测到的”与“论文希望指向的”分开，可以得到这张边界表：

| 已被实验支持 | 尚未建立 |
|---|---|
| 代码空间 + Meta Agent Search 在 ARC 与四域超过所选人工基线与 OPRO | 更新 FM 权重；所有实验仍是冻结模型上的代码编排 |
| 发现 agent 可迁移到多个数学/非数学域与四种模型（多数组合） | meta agent 自己进化（高阶 ADAS） |
| 空初始化在四个域仍超过全部人工基线 | 多步交互、真实环境与工具使用 |
| 搜索过程中早期组合成为后期踏脚石 | 多目标优化（成本/时延/安全未进评估） |
| 单次搜索 + 评估约 $300–$500（2024 年 API 价） | 发现 agent 的系统性安全与鲁棒性评测 |
| 提示词、框架与若干发现 agent 的代码公开可复现 | 多次搜索种子、自反思轮数、归档机制的消融 |

![证据边界](images/fig12-evidence.png)

*图 12：哪些结论能带走，哪些仍只是动机与未来工作。*

十个容易误读的点：

1. **“自动设计”是设计代码，不是训练模型。** 全程 FM 权重冻结；发现的是提示、控制流、工具调用与多模块协作的代码。它更接近“自动写 Agent 程序”，而非“自动造更强的基座模型”。
2. **被搜索的是下游 Agent，meta agent 固定。** 负责写新 Agent 的 meta agent 本身不在归档里、也不被改写；递归改进 meta agent 被明确列为未来工作（高阶 ADAS）。
3. **图灵完备是理论表达力，不是实验保证。** 代码空间理论上包含所有 Agent，但实际只跑了 25/30 轮，依赖有限框架、有限上下文、标量评估与 meta agent 的编码能力，搜不到的地方依然搜不到。
4. **被评估 Agent 用的是 GPT-3.5。** meta agent 用 GPT-4o，被搜索 Agent 与基线用 GPT-3.5-turbo-0125；因此这些成绩不能直接当作今天最强模型上的 SOTA，也不能代表 GPT-4 级别上的排序。
5. **“最强人工设计”是选定基线集。** 七个人工设计在同一框架里重新实现，数值来自本文实验而非各原论文最优；它们代表常见模式，但不是全部人工 Agent 的穷举。
6. **ARC 是小规模易题子集。** 数据来自 Public Training Set (Easy) 中 grid ≤ 5×5 的题，验证 20、测试 60，各评 5 次；13.7% 不是完整 ARC 上的成绩，且 GPT-3.5 本身很弱（人工基线也只有 4–8%）。
7. **置信区间不包含搜索随机性。** Table 1–6 报的是 95% bootstrap 置信区间，反映测试集/多次评估的不确定性；论文每个设置只报告了一组搜索结果，没有报告多个搜索种子的方差。因此“空初始化在数学上更高 14.1 点”这类差异，可能是搜索噪声。
8. **“迁移一致更好”存在例外。** Haiku 上 Structured Feedback 5.0 < 最强基线 6.3；Sonnet 上 38.7 < 39.3；GPQA 迁移 28.6–29.9 < 31.6；MMLU 三个迁移 agent 只有 1 个超过 65.9。准确说法是“最佳发现 agent 在多数设置上更好，但并非逐格全胜”。
9. **空初始化在数学上反超，说明种子不是越多越好。** 带 7 个基线种子的 MGSM 是 53.4，空初始化是 67.5；这可能支持“预置模式限制多样性”的假说，但也可能只是单次搜索波动。其他三个域则是带种子更好。
10. **细节与笔误要读原文。** 附录 G 把 GPQA 写成 Reading Comprehension；Verified Multimodal Agent 并没有图像输入；“结构化反馈”在附录 D 代码里只是按空格切词后 set 去重。这些都不影响主结论，但说明“自动发现的 Agent”不一定优雅，读实现比读名字重要。

此外还有几个实验缺口值得点名：论文没有对两轮自反思、错误重试 5 次、归档保留全部历史、提示词中的新颖性要求做单独消融；没有做与更强/更大规模搜索的算力匹配比较；也没有在真实多步工具环境中验证。它们不否定论文的贡献，但决定了“ADAS 已经解决了 Agent 自动设计”这个说法远远过早。

## 13 | 十条工程启示与结论

如果要在自己的项目里借鉴这套方法，这篇论文给出了十条可以直接落地的检查项：

1. **把搜索空间选成代码，而不是几个 prompt 字段。** 代码能同时表达提示、工具调用、控制流与多模块协作；用 Python 还直接借用 FM 的编码先验。
2. **给 meta agent 一个最小但完整的 SDK。** Info、FM_Module、forward() 这类接口把“写 Agent”变成“写一个函数”，比从零实现整个系统稳定得多。
3. **先让它写设计理由，再写代码。** thought → name → code 的顺序迫使模型先想清楚整体概念与实现步骤，而不是直接堆代码。
4. **把自反思拆成具体检查项。** 新颖性、实现错误、改进点分条检查，并附“常见错误示例”，比泛泛说“再检查一遍”有效。
5. **把运行错误当成可修复噪声。** 带错误信息让 meta agent 反思修代码，最多重试 5 次；否则一次接口写错就会浪费一个搜索名额。
6. **用归档当外部记忆，并保留中间设计。** 新设计以全部历史为条件；早期的高分或低分组合都可能成为后来设计的踏脚石，剪掉它们会失去组合创新的来源。
7. **评估函数决定搜索方向。** 本文只优化验证集性能，因此搜出来的都是“性能导向”的 Agent；如果把成本、时延、安全写进评估，搜索才会朝那些方向走。
8. **初始化种子有用，但要允许空初始化。** 种子能帮模型快速进入状态，也可能限制探索；至少在探索性项目里把空初始化当对照。
9. **报告不确定性，且区分评估方差与搜索方差。** 本文用 bootstrap CI 处理测试/评估噪声，但只跑一次搜索；复现时最好多次搜索并报告搜索种子方差。
10. **把迁移当成真正的泛化检验。** 同分布涨分可能只是针对验证集过拟合；跨任务、跨模型、跨语言的零样本迁移，才能区分“通用设计模式”与“背题”。

**结论：能力账、方法账、边界账。**

- **能力账**：在 ARC 上，Meta Agent Search 用 GPT-3.5 把最佳 Agent 从最强人工基线 8.0% 提升到 13.7%，迁到 Claude 3.5 Sonnet 达到 48.3%；在 DROP、MGSM、MMLU、GPQA 四域上都超过最强人工设计与 OPRO；从 MGSM 搜出的 Agent 迁到 GSM8K 达到 69.5%，比最强人工基线高 25.9 个百分点。
- **方法账**：它把“自动设计 Agent”形式化为搜索空间、搜索算法、评估函数三件套，选择完整代码作为搜索空间，用“读归档 → 写 thought/code → 两轮自反思 → 验证集评估 → 入档”的简单循环迭代；框架不到 100 行，提示词与代码全部公开，复现门槛不高（一次运行约 $300–$500）。
- **边界账**：基座 FM 权重冻结，meta agent 不进化，实验限于单步问答；被评估 Agent 是 GPT-3.5；搜索只有 25/30 轮且每个设置一次搜索；只优化性能一个目标；没有系统性安全评测；迁移并非逐格全胜。

读这篇论文，最值得带走的不是“AI 已经能自己发明超级 Agent”的夸张叙事，而是一个更朴素、也更可复制的发现：**当 Agent 被表示成代码、被评估函数打分、被归档保存为历史，一个足够强的 FM 就能在有限轮次里不断组合、修补、迭代出比人手工选的基线更好的设计。** 它把“Agent 设计”从一次性的人类灵感，变成了一个有记忆、有反馈、可积累的搜索过程；而它的局限，也恰好标出了下一阶段最值得做的事：更真实的评估、更复杂的环境、更安全的约束、以及让 meta agent 本身也进入这个循环。

## 参考文献

1. Hu, S., Lu, C., & Clune, J. Automated Design of Agentic Systems. ICLR 2025；arXiv:2408.08435, 2025.
2. Clune, J. AI-GAs: AI-generating algorithms, an alternate paradigm for producing general artificial intelligence. arXiv:1905.10985, 2019.
3. Sutton, R. The Bitter Lesson. 2019.
4. Hutter, F., Kotthoff, L., & Vanschoren, J. Automated Machine Learning: Methods, Systems, Challenges. Springer, 2019.
5. Elsken, T., Metzen, J. H., & Hutter, F. Neural Architecture Search: A Survey. JMLR, 20(55):1–21, 2019.
6. Romera-Paredes, B., et al. Mathematical Discoveries from Program Search with Large Language Models (FunSearch). Nature, 625:468–475, 2024.
7. Liu, F., et al. Evolution of Heuristics: Towards Efficient Automatic Algorithm Design Using Large Language Model (EoH). ICML, 2024.
8. Lu, C., et al. Discovering Preference Optimization Algorithms with and for Large Language Models (DiscoPOP). NeurIPS, 2024.
9. Ma, Y. J., et al. Eureka: Human-Level Reward Design via Coding Large Language Models. ICLR, 2024.
10. Faldor, M., Zhang, J., Cully, A., & Clune, J. OMNI-EPIC: Open-Endedness via Models of Human Notions of Interestingness with Environments Programmed in Code. arXiv:2405.15568, 2024.
11. Wei, J., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS, 2022.
12. Wang, X., et al. Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR, 2023.
13. Madaan, A., et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
14. Shinn, N., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
15. Du, Y., et al. Improving Factuality and Reasoning in Language Models through Multiagent Debate. arXiv:2305.14325, 2023.
16. Lu, C., Hu, S., & Clune, J. Intelligent Go-Explore: Standing on the Shoulders of Giant Foundation Models. arXiv:2405.15143, 2024.
17. Zheng, H. S., et al. Take a Step Back: Evoking Reasoning via Abstraction in Large Language Models. ICLR, 2024.
18. Xu, B., et al. ExpertPrompting: Instructing Large Language Models to be Distinguished Experts (Role Assignment). arXiv:2305.14688, 2023.
19. Yang, C., et al. Large Language Models as Optimizers (OPRO). ICLR, 2024.
20. Fernando, C., et al. Promptbreeder: Self-Referential Self-Improvement via Prompt Evolution. ICML, 2024.
21. Khattab, O., et al. DSPy: Compiling Declarative Language Model Calls into State-of-the-Art Pipelines. ICLR, 2024.
22. Liu, Z., et al. Dynamic LLM-Agent Network: An LLM-Agent Collaboration Framework with Agent Team Optimization (DyLAN). arXiv:2310.02170, 2023.
23. Zhuge, M., et al. GPTSwarm: Language Agents as Optimizable Graphs. ICML, 2024.
24. Li, Z., et al. AutoFlow: Automated Workflow Generation for Large Language Model Agents. arXiv:2407.12821, 2024.
25. Chollet, F. On the Measure of Intelligence (ARC). arXiv:1911.01547, 2019.
26. Dua, D., et al. DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning Over Paragraphs. NAACL, 2019.
27. Shi, F., et al. Language Models are Multilingual Chain-of-Thought Reasoners (MGSM). ICLR, 2023.
28. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding (MMLU). ICLR, 2021.
29. Rein, D., et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
30. Cobbe, K., et al. Training Verifiers to Solve Math Word Problems (GSM8K). arXiv:2110.14168, 2021.
31. Gao, L., et al. PAL: Program-Aided Language Models (GSM-Hard). ICML, 2023.
32. Patel, A., Bhattamishra, S., & Goyal, N. Are NLP Models Really Able to Solve Simple Math Word Problems? (SVAMP). NAACL, 2021.
33. Miao, S.-Y., Liang, C.-C., & Su, K.-Y. A Diverse Corpus for Evaluating and Developing English Math Word Problem Solvers (ASDiv). ACL, 2020.
34. Lu, C., Lu, C., Lange, R. T., Foerster, J., Clune, J., & Ha, D. The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery. arXiv:2408.06292, 2024.
