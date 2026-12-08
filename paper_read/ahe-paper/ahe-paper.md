# 让 coding agent 自己改 harness：Agentic Harness Engineering 精读

同一个基座模型，同一套评测环境，只改包在模型外面的 harness，Terminal-Bench 2 的 pass@1 可以从 69.7% 走到 77.0%。这不是换了一个更强的模型，而是让一个进化 agent 在十轮循环里，自己读失败轨迹、自己改系统提示、工具、middleware 和长期记忆。

harness 工程长期是手工活。工程师看 rollout、归类失败模式、猜根因、改一版、再跑一遍。这个循环之所以难自动化，不是因为“让 LLM 改代码”有多难，而是因为三件事同时存在：可编辑的东西太杂，失败轨迹太长，改动的效果太难归因。已有工作大多只改 prompt 或一段 in-context playbook，很少有人把整个 harness 当成一个可联合优化的动作空间。

Agentic Harness Engineering（下文简称 AHE）的核心判断很干脆：**瓶颈是可观察性，不是 agent 能力。** 只要进化 agent 能拿到结构化的上下文、面对一个清晰的动作空间，它就能稳定地收敛到更好的 harness。论文把这句话拆成三根支柱：组件可观察性、经验可观察性、决策可观察性。三根支柱分别对应工程循环的三个阶段——改什么、看什么、凭什么决定。

论文来自复旦大学、北京大学与上海启智之锋（Shanghai Qiji Zhifeng）的合作，作者包括 Jiahang Lin、Shichun Liu、Chengjun Pan、Lizhi Lin、Shihan Dou、Xuanjing Huang、Hang Yan、Zhenhua Han、Tao Gui。代码已经开源。实验的主战场是 Terminal-Bench 2，迁移测试覆盖 SWE-bench-verified 和五个其他模型配置。

![AHE 的三层可观察性与闭环](images/fig01-ahe-overview.png)

*图 1：AHE 把组件、经验、决策三个表面都变成另一个 agent 可读的结构化产物；每一次编辑都带着预测进入下一轮，由任务级结果裁决。*

## 00 | 论文速览：不是让模型变强，而是让改进过程可见

| 项目 | 内容 |
|---|---|
| 题目 | Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses |
| 作者 | Jiahang Lin、Shichun Liu、Chengjun Pan、Lizhi Lin、Shihan Dou、Xuanjing Huang、Hang Yan、Zhenhua Han、Tao Gui |
| 机构 | 复旦大学；北京大学；上海启智之锋 |
| 版本 | arXiv:2604.25850v1，2026-04-28，正文 10 页，另有附录与检查表 |
| 代码 | github.com/china-qijizhifeng/agentic-harness-engineering |
| 优化对象 | coding agent 的完整 harness：系统提示、工具、middleware、skill、sub-agent、长期记忆等七类组件 |
| 进化 agent | 与 Code Agent、Agent Debugger 共用同一个基座 GPT-5.4 high |
| 评测 | Terminal-Bench 2（89 题）；SWE-bench-verified（500 题）；五个跨模型配置 |
| 核心主张 | 把组件、轨迹、决策三层都做成可观察的结构化产物，harness 进化才能稳定地自动进行 |

如果只记三句话：

- **harness 是一个可学习的适应面。** 模型权重冻结，只改系统提示、工具、middleware、记忆这些显式组件，也能在长程 coding 任务上拿到显著提升。
- **自动化的瓶颈是“进化 agent 能看到什么”。** 原始轨迹有数百万 token，信号散落在工具输出、错误栈和状态变化里；不把它蒸馏成可下钻的证据语料，进化就只能退化成试错。
- **每次编辑都要变成可证伪的合同。** 改动必须附带“我预计修好哪些任务、可能弄坏哪些任务”的预测；下一轮用任务级 delta 验证，预测不成立就在文件粒度回滚。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么 harness 工程仍然是手工活 |
| 第 2 章 | 为什么说瓶颈是可观察性，而不是 agent 能力 |
| 第 3 章 | 组件可观察性：七类组件如何变成七个文件 |
| 第 4 章 | 经验可观察性：百万 token 如何压成可下钻的证据 |
| 第 5 章 | 决策可观察性：一次编辑如何变成一份可证伪合同 |
| 第 6 章 | 实验设置：最小 seed、十轮循环、32 小时 |
| 第 7 章 | 主结果：69.7 到 77.0，超过了谁，输给了谁 |
| 第 8 章 | 泛化：冻结 harness 换基准、换模型 |
| 第 9 章 | 组件消融：增益到底在哪一层 |
| 第 10 章 | 自我归因：它知道自己修好了什么吗 |
| 第 11 章 | 四个案例：从失败轨迹到可复用规则 |
| 第 12 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 13 章 | 与 Meta-Harness、RRSI、Harness² 等工作的关系 |
| 第 14 章 | 工程落地清单：把 AHE 搬到自己项目 |
| 第 15 章 | 结论：组件账、经验账、决策账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 7 类 | 论文 §3.1 | 系统提示、工具描述、工具实现、middleware、skill、sub-agent、长期记忆 |
| 10 轮 / 约 32 小时 | 论文 §4.2 | 一次 AHE campaign，89 题，每题 k=2 次 rollout |
| 69.7 → 77.0 | 论文表 1 | Terminal-Bench 2 的 pass@1，提升 7.3 个百分点 |
| 71.9 / 72.3 / 68.9 | 论文表 1 | 手工 harness Codex、自进化基线 TF-GRPO、ACE 的 pass@1 |
| 75.6% / 461k | 论文表 2 | SWE-bench-verified 聚合成功率 / 每 trial token |
| +10.1 / +6.3 / +5.1 | 论文 §4.3 | deepseek-v4-flash、qwen-3.6-plus、gemini-3.1-flash-lite 的跨家族增益 |
| +5.6 / +3.3 / +2.2 / −2.3 | 论文表 3 | 单独换入长期记忆、工具、middleware、系统提示的增益 |
| 33.7% / 51.4% | 论文 §4.4.2 | 修复预测的 precision / recall；随机基线 6.5% / 10.6% |
| 11.8% / 11.1% | 论文 §4.4.2 | 回归预测的 precision / recall；随机基线 5.6% / 5.4% |
| 43 / 5 / 40 | 论文附录 D | 9 轮共 43 个回归预测，只中 5 个；40 个真实回归未被预见 |
| 68 行 | 论文附录 C.2.1 | 第一轮获胜改动对系统提示的追加量 |
| 1364 行 | 论文 §4.4.1 | AHE 演化出的 shell 工具规模 |
| 79 行 | 论文 §4.4.1 | AHE 系统提示中的通用纪律 |
| 12 条 | 论文 §4.4.1 | 长期记忆中的边界案例教训 |
| 约 10M → 约 10K | 论文图 2、§3.2 | 原始轨迹 token 量 → 证据语料 token 量 |

一个术语提醒：论文里的 “AHE” 有时指整个框架，有时指十轮之后选出的那个 harness。本文尽量写成“AHE 循环”与“AHE harness”。另外，“NexAU0”是共享的最小 seed：只有一个 shell 工具，没有 middleware、skill、sub-agent 和长期记忆。所有自进化基线都从同一个 seed 出发，这样增益才能归因到进化循环，而不是起跑线。

## 01 | 为什么 harness 工程还是手工活

先把 harness 说清楚。它不是模型本身，而是包在模型外面的那层程序：系统提示决定模型看到什么规则，工具决定它能对文件系统、shell、外部服务做什么，middleware 决定每一步前后能插入什么检查，记忆决定跨会话保留什么经验。模型负责“想”，harness 负责“怎么想、能做什么、做完怎么验”。

在长程 coding 任务里，harness 的重要性不亚于模型。同一个模型，换一套工具接口、上下文组装方式和完成前检查，任务完成率会明显变化。论文引用的实践观察是：harness 设计会实质性地改变长程 coding benchmark 上的表现，即使基座模型保持不变。

但今天的 harness 设计仍然主要靠人。工程师的循环是：跑一批 rollout，读轨迹，把失败归成模式，猜根因，改 prompt 或工具，再跑。这个循环慢、贵、难扩展，而且很难做科学归因——一次改动可能同时影响十几个任务，收益和回退混在一起。

把这件事自动化，直觉上只要“再放一个 agent 去改”就行了。真正做起来，会遇到三个结构性障碍：

**第一，动作空间是异构的。** harness 不是一个 prompt 文件，而是系统提示、工具描述、工具实现、middleware、skill、sub-agent、长期记忆的集合。它们的语言、接口、加载方式都不同。在紧耦合的框架里，加一个 middleware 可能要改主循环，加一个 skill 可能要动工具注册；改一处会牵连多处，进化 agent 很难判断“这个失败应该由哪类组件负责”。

**第二，轨迹是稀疏且嘈杂的。** 一个任务可能跑几十步，每一步都有工具调用、模型输出、环境反馈。一轮 89 题、每题 2 次 rollout，原始轨迹是数百万 token。真正有用的信号可能只是某一步的错误栈、某个被忽略的警告、某个提前删除的文件。把这些原始日志整体塞给进化 agent，既超过上下文，也会淹没信号。

**第三，改动的效果难以归因。** 一次编辑可能修好 A 任务、弄坏 B 任务；效果还可能在很多步之后才显现。只给一个总分，进化 agent 无法判断是哪个改动起了作用，也无法判断下一步该保留、改进还是回滚。

论文把这些障碍画成一张图：动作空间、轨迹、决策三个表面，恰好对应工程循环的三个阶段——编辑组件、检查轨迹、做决定。AHE 的设计就是给每个阶段配一个“可观察性”支柱。

![三个结构性障碍](images/fig02-three-bottlenecks.png)

*图 2：异构动作空间、稀疏嘈杂的轨迹、难以归因的编辑，三个障碍指向同一个瓶颈——进化 agent 看到的世界被压缩、被打散了。*

已有方法为什么不够？论文把自动化 agent 优化分成几类。Self-Refine、Reflexion 一类方法改的是 agent 自己的输出，通过回合内批评和反思来修正；ACE 蒸馏自然语言 playbook，让 agent 在 context 里读；TF-GRPO 是 GRPO 的无训练变体，强化成功的工具调用序列；GEPA、DSPy 一类方法优化 prompt 和指令；AlphaEvolve、ADAS、AFlow 一类方法编辑程序结构或工作流图。它们大多只优化一个可编辑面——prompt、playbook、工具序列或程序结构——很少把系统提示、工具、middleware、记忆作为一个组合整体来联合进化。

这就留下了论文开篇的那个问题：

> 一个进化 agent，怎样才能稳定地进化 coding agent harness 的所有组件？

AHE 的回答不是“换一个更强的进化模型”，而是“重新设计进化模型能看到的世界”。

## 02 | 核心判断：瓶颈是可观察性，不是 agent 能力

“可观察性”这个词容易被理解成“多打日志”。AHE 的意思更具体：**每个阶段产生的工件，都要被忠实记录，并表示成另一种 agent 能读、能行动的结构化形式。**

论文把工程循环拆成三个阶段，每个阶段配一根支柱：

| 阶段 | 问题 | 支柱 | 实现 |
|---|---|---|---|
| 编辑组件 | 改什么、在哪改、怎么回滚 | 组件可观察性 | 解耦的、文件级的 harness 底座 |
| 检查轨迹 | 哪些失败、为什么失败 | 经验可观察性 | 分层、可下钻的证据语料 |
| 做决定 | 这个改动该保留还是回滚 | 决策可观察性 | 带预测的 change manifest，下一轮验证 |

三根支柱是“匹配”的：组件可观察性给动作空间一个清晰边界，经验可观察性给诊断一个可消费的输入，决策可观察性给每次编辑一个可证伪的出口。缺一根，循环就会退化成盲试。

这里有一个很重要的设计哲学：**不是把更多 token 塞给进化 agent，而是让它能按需访问。** 原始轨迹仍然保留，但不是一次性读入；证据语料有总览、有分任务报告、有原始轨迹三级入口。进化 agent 先读总览，再下钻到具体任务，只有需要核实报告时才读原始轨迹。这和上下文工程里的“渐进披露”是同一个思路：信息应该在需要时被取用，而不是在入口处被压缩成一句摘要。

论文对“决策可观察性”的定义尤其值得注意。它不是让进化 agent 写一段“我为什么这么改”的理由，而是让它写一个**可证伪的预测**：这次改动预计修好哪些任务，可能弄坏哪些任务。下一轮把预测和实际的任务级 delta 求交集，得到每个编辑的裁决。理由可以自圆其说，预测不能。这个区别，是整个循环能从“看起来在改进”走向“可测量地改进”的关键。

从这个角度看，AHE 和 Meta-Harness 是同一类思路的两种实现：都认为自动改进的瓶颈在“改进者能看到什么”，而不是“改进者够不够聪明”。区别在于，Meta-Harness 把历史候选的代码、分数、轨迹放进文件系统，让 coding-agent proposer 自己 grep/cat/diff；AHE 则把当前 harness 的七类组件、每轮 rollout 的分层证据、每次编辑的预测，组织成一个闭环，并用下一轮结果做归因和回滚。前者更像“在代码空间里做搜索”，后者更像“在受控工作区里做实验”。

## 03 | 组件可观察性：七类组件，七个文件

AHE 把 harness 实例化在 NexAU 框架上。NexAU 把七类正交组件暴露为固定挂载点的显式文件，放在同一个 workspace 里：

| 组件 | 文件/目录 | 作用 |
|---|---|---|
| 系统提示 | systemprompt.md | 全局行为规则、工作流建议 |
| 工具描述 | tool_descriptions/*.tool.yaml | 模型调用工具时读到的说明 |
| 工具实现 | tools/ | 工具的真实行为、错误处理、输出格式 |
| middleware | middleware/ + code_agent.yaml | 插入 agent 循环的执行级钩子 |
| skill | skills/ + code_agent.yaml | 按需加载的可复用工作流 |
| sub-agent | sub_agents/ + code_agent.yaml | 隔离上下文的子 agent |
| 长期记忆 | LongTermMEMORY.md | 跨会话保留的陷阱、策略、环境怪癖 |

短期记忆 ShortTermMEMORY.md 由 code agent 在运行时管理，对进化 agent 只读。这一点很重要：不是所有文件都能改，运行时状态和可编辑组件要分开。

这些组件是松耦合的。加一个 middleware 不需要改系统提示，加一个 skill 不需要动任何工具。松耦合带来两个直接好处：第一，每个失败模式可以映射到一个组件类，进化 agent 的动作空间是清晰的；第二，每次逻辑编辑可以变成一个 git commit，文件级 diff 和回滚是免费的。

AHE 的 seed 是刻意最小的：NexAU0 只暴露一个 shell 工具，没有 middleware、没有 skill、没有 sub-agent、没有长期记忆。种子系统提示也只有三条行为规则和三个运行时变量：

```text
You solve software tasks in a non-interactive setting. Your only tool is run_shell_command:
use the shell to inspect the repo, edit files, run builds/tests, and finish the work.
Do not ask the user questions.

- Prefer short replies; use the tool for actions.
- Before commands that delete or overwrite important data, state briefly what they do.
- Long-running processes: use is_background: true on run_shell_command
  (do not use & in the command string).

Date: {{ date }}
Username: {{ username }}
Working Dir: {{ working_directory }}
```

为什么要把 seed 做得这么小？论文给的理由是归因：如果 seed 已经针对目标 benchmark 调过，后面每一次改动的效果都会被污染——你分不清增益来自进化循环，还是来自起跑线。最小 seed 强迫每一个新增组件都要用实测 rollout 证明自己的位置。这是一个很干净实验设计，但也意味着 AHE 的增益是“从很低的起点往上爬”，不能直接外推成“比一个强人工 harness 好很多”。

除了可编辑性，组件可观察性还包含一组硬约束。进化 agent 只能写 workspace/；runs/、tracer、verifier、LLM 配置都是只读；seed 系统提示标记为不可删除。这些限制堵住了无约束自修改器最容易走的捷径：关掉 verifier、换模型、抬高推理预算、针对测试用例硬编码。所有记录下来的增益，必须能归因到 harness 编辑。

![七类组件与文件级动作空间](images/fig03-component-observability.png)

*图 3：七类组件对应七个文件级动作；git 提供 diff 和回滚；只读边界把“改 harness”与“改评测”分开。*

## 04 | 经验可观察性：从百万 token 到可下钻的证据

有了清晰的动作空间，下一步是让进化 agent 看懂失败。

AHE 对每个任务生成 k 条轨迹（主实验 k=2）。这些轨迹里可能藏着可操作的失败原因，但散落在数百万 token 的原始消息里。论文用 Agent Debugger 把它们变成一个可导航的、文件化的环境：每条轨迹消息放在自己的文件里，通过通用的 shell 和脚本工具访问；同一个 query 的轨迹放在同一个环境里；debugger 被要求分析失败或成功的根因，写进每个任务的分析报告；所有任务报告再聚合成一个 benchmark 级总览文档，作为每一轮的入口。

这套设计有三个层次：

- **总览层**：benchmark 级 overview，告诉进化 agent 这一轮整体哪些任务失败、大致有哪些模式。
- **任务层**：detail/{task_name}.md，逐任务记录根因、失败/通过状态，作为诊断的主要依据。
- **原始层**：raw 和 lightly processed 的轨迹，保留下来供核实报告中的具体断言。

三层都作为文件提供，支持渐进披露。论文的图 2 给了一个很直观的量级：原始轨迹约 10M token，证据语料约 10K token——三个数量级的压缩。但压缩不是把信息揉成一句摘要，而是建立一个“入口 + 下钻”的索引：报告是入口，原始轨迹是证据；进化 agent 可以先读报告，再按需回到原始轨迹核对。

这里最值得学的是“**报告要有立场，也要可核实**”。Agent Debugger 不只是 summarizer，它要给出根因判断，并把 pass/fail 状态写进报告，给进化 agent 一个 grounded 的起点。但它同时保留原始轨迹，避免报告成为唯一事实来源。这解决了自动化诊断里一个常见的两难：只给摘要会丢证据，只给原始日志会淹死人。

![分层证据语料与渐进披露](images/fig04-experience-observability.png)

*图 4：原始轨迹约 10M token；Agent Debugger 产出任务报告与 benchmark 总览，约 10K token；需要核实时再下钻到原始轨迹。*

## 05 | 决策可观察性：每次编辑都是一份可证伪的合同

第三根支柱落在“做决定”上。AHE 的进化 agent（Evolve Agent）每一轮读分层证据，决定增加、修改或删除哪些组件，把编辑应用到 workspace，并记录每次编辑的理由。论文用两个约束把这件事变成可审计的实验。

**第一个约束是可控性。** 进化 agent 只能写 workspace/；runs/ 只读；LLM 配置、tracer、verifier 一律不能动；seed 系统提示不可删除。这些限制不是形式主义，而是防止进化 agent 用“作弊”换分数：关掉验证器、换更强的模型、放宽超时、把测试答案写进 prompt。没有这层约束，任何“进化”都不可信。

**第二个约束是证据驱动，并且必须带预测。** 每次编辑都要在 change manifest 里写清楚：失败证据是什么，推断的根因是什么，针对性的修复是什么，预计修好哪些任务，哪些任务有回退风险。manifest 的 JSON 形状大致是：

```json
{
  "iteration": 2,
  "changes": [
    {
      "id": "chg-1",
      "type": "new",
      "description": "Append contract-first workflow rules to the system prompt",
      "files": ["systemprompt.md"],
      "failure_pattern": "Agent submits on a self-invented proxy check instead of the evaluator's assertions",
      "predicted_fixes": ["task-a", "task-b"],
      "risk_tasks": ["task-c"],
      "constraint_level": "prompt",
      "why_this_component": "The failure is a missing workflow rule; no execution hook is needed"
    }
  ]
}
```

下一轮，循环把 predicted_fixes 和 predicted_regressions 与实际任务级 delta 求交集，得到每个编辑的裁决。实验里用 precision 和 recall 衡量：预测修好的任务里有多少真的修好，真实修好的任务里有多少被预测到；回归同理。这个裁决会进入下一轮证据语料，成为下一轮编辑的约束。预测不成立，就在文件粒度回滚。

这就是论文说的“把每次编辑变成可证伪的合同”。它和“让 agent 写一段反思”有本质区别：反思是自我解释，合同是可被外部结果推翻的承诺。后者才能阻止循环滑向“理由越来越漂亮、分数不动”的论文写作。

![change manifest 与下一轮归因](images/fig05-decision-observability.png)

*图 5：每个 manifest 条目记录失败证据、根因、目标修复、预测修复、风险任务和约束层级；下一轮用任务级 delta 裁决保留、改进或回滚。*

把三个阶段串起来，就是 AHE 的外层循环（论文算法 1）：

1. 用当前 harness 在 benchmark 上跑 k 条轨迹。
2. 清洗轨迹（去掉 base64、去重工具输出等）。
3. 如果 t≥2，先对上一轮的 manifest 做归因，回滚被拒绝的编辑。
4. Agent Debugger 做分层蒸馏。
5. Evolve Agent 读证据、编辑 workspace、写新的 manifest。
6. git commit，标记这一轮；如果当前 pass@1 高于历史最好，更新 best-so-far。

这里有两个顺序细节值得注意。第一，**归因发生在蒸馏之前**，这样上一轮的裁决会进入这一轮的证据语料，成为下一轮编辑的约束，而不是事后附注。第二，**每一轮都和 best-so-far 比较**，所以“当前 harness”可以回退，“历史最好”不会回退。这解释了后面图 1 里那条非单调的曲线：当前分数会上下波动，best-so-far 才是单调的。

另外，AHE 还跑了两个一次性的探索 agent：一个读 NexAU 源码，产出框架开发指南；一个做网络调研，产出 SOTA coding agent 的实现细节。它们在第一轮并行运行，把少量可复用 skill 播种进 workspace。这些 skill 没有特殊保护，从第二轮起，进化 agent 可以保留、改进或删除它们。

![AHE 外层循环的六个阶段](images/fig06-algorithm-loop.png)

*图 6：rollout → clean → attribute 上一轮 manifest 并回滚 → Agent Debugger 蒸馏 → Evolve 编辑并写 manifest → git commit。十轮约 32 小时。*

## 06 | 实验设置：一个最小 seed，十轮，32 小时

主实验在 Terminal-Bench 2 的全量 89 题上做，官方难度分布是 4 题 easy、55 题 medium、30 题 hard，单题超时放宽到 1 小时。每一轮每题跑 k=2 条轨迹，十轮大约 32 小时。三个角色 agent——Code Agent、Agent Debugger、Evolve Agent——共用同一个基座 GPT-5.4，推理档位是 high。这样做是为了把增益隔离到 harness 编辑，而不是分析器或编辑器更强。

运行时用 Harbor 分发任务、隔离每次 rollout 并验证 pass/fail；每次 rollout 在全新的 E2B 远程沙箱里跑，shell 副作用不会跨任务泄漏；InMemoryTracer 记录轨迹并镜像到 Langfuse；Agent Debugger 以 16 并发、单任务 600 秒超时运行。

论文把实验组织成三个问题：RQ1 为什么用 agentic harness engineering，而不是人工 harness 或其他自动方法；RQ2 它是否过拟合优化目标；RQ3 增益来自哪里、边界在哪。

对比方法分两组：

- **手工 harness**：opencode、terminus-2、Codex。
- **从同一个 NexAU0 seed 出发的自进化方法**：NexAU0 本身、ACE、TF-GRPO、AHE。

ACE 蒸馏自然语言 playbook，让 agent 在 context 里读；TF-GRPO 是 GRPO 的无训练变体，强化成功的工具调用序列。它们和 AHE 的差别不只是算法，而是**可编辑面**：ACE 和 TF-GRPO 基本不打开 prompt 之外的脚手架，AHE 联合进化系统提示、工具、middleware 和长期记忆。

指标有两个：pass@1，即每题 k 次 rollout 的平均二值成功率；tokens/trial，即每次 trial 所有 LLM 调用的 prompt+completion token 均值，单位千 token。论文还定义了一个综合指标 Succ/Mtok，即每百万 token 的期望成功数，用来比较“精度换成本”的配置。写成公式：pass@1 = (1/(k|D|)) Σ_i Σ_j r_ij；Succ/Mtok = pass@1 × 10^6 / 每次 trial 的平均 token。

有两个口径必须提前说明，否则会误读后面的数字：

- **基础设施异常和超时都算失败。** 这与 Terminal-Bench 官方榜单一致，比“丢弃异常样本”更严格。所以 pass@1 里包含了一部分“不是模型不会，而是环境/预算没撑住”的失败。
- **token 均值排除被中断的 trial。** 这是为了避免截断的 token 数把成本算低。也就是说，精度和成本的分母并不完全一致。

## 07 | 主结果：77.0 是怎么来的

先看总表。

| 方法 | All（89） | Easy（4） | Medium（55） | Hard（30） |
|---|---|---|---|---|
| opencode | 47.2% | 75.0% | 52.7% | 33.3% |
| terminus-2 | 62.9% | 75.0% | 74.5% | 40.0% |
| Codex | 71.9% | 75.0% | 80.0% | 56.7% |
| NexAU0（seed） | 69.7% | 87.5% | 78.2% | 51.7% |
| ACE | 68.9% | 91.7% | 78.2% | 48.9% |
| TF-GRPO | 72.3% | 100.0% | 79.4% | 55.6% |
| AHE | 77.0% | 100.0% | 88.2% | 53.3% |

从 seed 到 AHE，总体 +7.3 个百分点。和外部参照比，AHE 比 Codex 高 5.1，比 TF-GRPO 高 4.7，比 ACE 高 8.1。按难度看，Easy 从 87.5% 到 100%，Medium 从 78.2% 到 88.2%（+10.0），Hard 从 51.7% 到 53.3%（+1.6）。

有一个必须说清楚的例外：**Hard 档 AHE 是 53.3%，低于 Codex 的 56.7%。** 论文没有回避这一点，而是把它归因于组件之间的干扰，而不是“缺少某个能力”。证据是：只把 AHE 的长期记忆单独换进 seed，Hard 档就能到 63.3%，已经超过 Codex。也就是说，AHE 全量配置在 Hard 上被自己的组件组合拖住了——记忆、middleware、系统提示都在把 agent 往“完成前再验证一次”的方向推，在长程任务里，这些重复验证会吃掉本该用于探索的回合预算。

这也解释了为什么论文主结果里 Medium 的增益最大：55 道 Medium 题在 89 题里占主导，进化 agent 优化的是一个被 Medium 主导的聚合目标，自然会收敛到“Medium 友好”的折中。Hard 的收益被部分牺牲掉了。论文把“交互感知的进化”留成了未来工作。

再看曲线。图 1 里有两条线：当前 harness 的 pass@1，和 best-so-far。当前分数会上下波动，best-so-far 单调上升。论文明确给出的几个点是：iteration 6 到 75.8，iteration 7 回落到 73.0，iteration 8 到 76.97（这是这轮 run 的高水位），最终 77.0。第 11 章的四个案例，正好对应四个峰值：iteration 2、5、6、8。

为什么 ACE 和 TF-GRPO 没跟上？论文的判断是“层不匹配”。ACE 蒸馏的是自然语言 playbook，TF-GRPO 强化的是成功工具序列；两者都没有打开周围的脚手架。AHE 的消融会说明，真正承载增益的恰恰是工具、middleware 和长期记忆——也就是 ACE 和 TF-GRPO 不改的那几层。

![Terminal-Bench 2 主结果](images/fig07-main-results.png)

*图 7：AHE 在总体上超过手工 harness 和两个自进化基线；Hard 档 53.3% 仍略低于 Codex 56.7%，论文归因于组件干扰。*

## 08 | 泛化：冻结 harness 换基准、换模型

主结果只能说明 AHE 在自己的优化目标上有效。更有意思的问题是：这个 harness 是不是只对 Terminal-Bench 2 过拟合？

论文做了两个 off-target 测试，都不重新进化，直接把 workspace 拿过去用。

### 跨基准：SWE-bench-verified

SWE-bench-verified 有 500 题，覆盖 7 个仓库。四个配置都在 GPT-5.4 上跑，AHE 和两个自进化基线都只在 Terminal-Bench 上进化过，没有在 SWE-bench 上再做域内进化。

| 仓库 | N | ACE | TF-GRPO | NexAU0 | AHE |
|---|---|---|---|---|---|
| All | 500 | 74.6% | 74.2% | 75.2% | 75.6% |
| django | 231 | 79.2% | 78.8% | 79.2% | 81.0% |
| sympy | 75 | 69.3% | 68.0% | 70.7% | 70.7% |
| sphinx-doc | 44 | 61.4% | 65.9% | 68.2% | 70.5% |
| matplotlib | 34 | 70.6% | 70.6% | 73.5% | 73.5% |
| scikit-learn | 32 | 93.8% | 93.8% | 93.8% | 87.5% |
| pydata | 22 | 77.3% | 77.3% | 77.3% | 72.7% |
| astropy | 22 | 59.1% | 59.1% | 54.5% | 50.0% |

| 仓库 | N | ACE | TF-GRPO | NexAU0 | AHE |
|---|---|---|---|---|---|
| All | 500 | 679k | 582k | 526k | 461k |
| django | 231 | 707k | 583k | 527k | 484k |
| sympy | 75 | 602k | 572k | 494k | 479k |
| sphinx-doc | 44 | 990k | 848k | 731k | 656k |
| matplotlib | 34 | 622k | 530k | 486k | 391k |
| scikit-learn | 32 | 451k | 378k | 307k | 257k |
| pydata | 22 | 563k | 516k | 386k | 338k |
| astropy | 22 | 546k | 470k | 667k | 277k |

聚合成功率 AHE 是 75.6%，只比 seed 的 75.2% 高 0.4 个百分点；ACE 和 TF-GRPO 反而低于 seed。真正的差异在成本：AHE 的聚合 token 是 461k，比 seed 少 12%，比 TF-GRPO 少 21%，比 ACE 少 32%。用 Succ/Mtok 看，AHE 是 1.64，seed 是 1.43，ACE 是 1.10，TF-GRPO 是 1.27。

按仓库看，增益集中在 django 和 sphinx-doc——两个 token 开销最大的仓库，它们“多步编辑—验证”的结构，正好匹配 AHE 在 Terminal-Bench 上压缩过的工具、middleware 和记忆。三个最小仓库出现边际回退（scikit-learn、pydata、astropy），论文的解释是小仓库上的 pass@1 方差超过单仓库增益。这个解释合理，但也提醒：0.4 个百分点的聚合差异，在 500 题里只有 2 题左右，不能当成强证据。

所以，跨基准这段最稳的结论不是“AHE 在 SWE-bench 上更准”，而是“**AHE 把行为编码进工具、middleware 和记忆，避免了 prompt-only 方法每次调用都要重新推导的成本**”。ACE 和 TF-GRPO 把 Terminal-Bench 轨迹蒸馏出的文本或策略分布带进 prompt，到了新任务面，这些文本还在每次调用时付费，却没有重塑底层策略，于是成本上升、精度下降。

### 跨模型：五个配置，五个正增益

AHE 的 workspace 是在 GPT-5.4 high 上进化的。论文把它原样拿到五个配置上重评，每个都和同基座的 NexAU0 seed 配对：

| 基座 | seed | AHE | 增益 |
|---|---|---|---|
| GPT-5.4 medium | 65.7% | 68.0% | +2.3 |
| GPT-5.4 xhigh | 72.5% | 74.7% | +2.3 |
| gemini-3.1-flash-lite-preview | 36.5% | 41.6% | +5.1 |
| deepseek-v4-flash | 51.7% | 61.8% | +10.1 |
| qwen-3.6-plus | 56.2% | 62.5% | +6.3 |

五个配置全部为正。跨家族增益明显大于同家族：deepseek +10.1、qwen +6.3、gemini +5.1；GPT-5.4 的 medium 和 xhigh 各只有 +2.3。论文的解读是：离饱和越远的基座，越依赖 AHE 固定在工具、middleware 和记忆里的协调模式；更强的基座可以用 prompt 以很低的边际成本重新推导出同样的协调。

同家族内部是非单调的：medium +2.3、high +7.3、xhigh +2.3。原因不是模型能力，而是**进化操作点的耦合**。AHE 的步数预算和单题超时是按 GPT-5.4 high 拟合的：medium 每步时间更宽裕但少一个推理档位；xhigh 有更多 trial 撞上单题超时，而超时在 pass@1 口径里算失败。两个方向都会折扣增益。论文把它列为泛化风险，而不是当成模型差异。

![跨基准与跨模型迁移](images/fig08-generalization.png)

*图 8：左：SWE-bench 聚合成功率略高于 seed，token 少 12%–32%。右：五个迁移配置全为正增益，跨家族大于同家族，但幅度依赖进化操作点。*

## 09 | 组件消融：增益在哪里

主结果说 AHE 比 seed 高 7.3。接下来的问题是：这 7.3 是从哪来的？

论文做了组件级消融：每次只把 AHE 的一个组件换进 NexAU0 seed，其他三个保持 seed 默认。四个组件是长期记忆、工具集、middleware、系统提示。

| 变体 | All（89） | Easy（4） | Medium（55） | Hard（30） |
|---|---|---|---|---|
| NexAU0 | 69.7% | 87.5% | 78.2% | 51.7% |
| + memory only | 75.3% | 50.0% | 83.6% | 63.3% |
| + tool only | 73.0% | 75.0% | 87.3% | 46.7% |
| + middleware only | 71.9% | 100.0% | 81.8% | 50.0% |
| + system_prompt only | 67.4% | 75.0% | 78.2% | 46.7% |
| AHE full | 77.0% | 100.0% | 88.2% | 53.3% |

三个正增益，一个负增益：

- **长期记忆 +5.6**：12 条边界案例教训，覆盖性能余量、队列超限取消、评估器式收尾、源码打包布局等。Hard 档单独换记忆就能到 63.3%，超过全量 AHE；但在 Easy 档，这些教训会变成多余的重复验证，把 87.5% 拉到 50.0%。
- **工具 +3.3**：一个 1364 行的 shell，能在每条命令附近自动浮出契约提示。Medium 档单独换工具就到 87.3%，离全量只差 0.9；Hard 档则因为内置的 publish guard 过早收尾，掉到 46.7%。
- **middleware +2.2**：一个 finish hook，强制做一次评估器同构的收尾检查。Easy 档全部通过；Hard 档则因为回合数膨胀，没有收益。
- **系统提示 −2.3**：79 行通用纪律，本身写得并不差，但它的可执行性依赖另外三个组件。单独插入，反而让分数下降。

这组数字是整篇论文最值得反复读的地方。它说明“harness 的增益”不是一个整体，而是**每个组件各自拥有一块失败面**：记忆管边界案例，工具管契约浮现，middleware 管收尾检查，系统提示管通用纪律。它们不是线性叠加的。

三个正增益相加是 +11.1，全量只有 +7.3。为什么少了 3.8？因为三个组件都在把 agent 往“完成前再验证一次”的方向推：记忆提醒边界案例，middleware 强制收尾检查，系统提示要求 end-state readiness。叠加起来，长程任务里的回合预算被重复检查吃掉。Hard 档尤其明显：memory-only 63.3%，全量 53.3%，差了 10 个百分点。

这还解释了进化 agent 的行为：它优化的聚合目标被 55 道 Medium 题主导，所以收敛到一个“Medium 友好”的折中，牺牲了部分 Hard 收益。这不是 bug，而是目标函数的结构性后果。论文把“交互感知的进化”列为未来工作，意思是：下一步不应该只优化聚合分数，而应该让进化 agent 看到组件之间的交互和不同难度档的 trade-off。

![组件消融](images/fig09-component-ablation.png)

*图 9：长期记忆、工具、middleware 单独换入都为正，系统提示单独换入为负；单项增益相加 +11.1，大于全量 +7.3，说明组件非加性。*

## 10 | 自我归因：知道自己修好了什么，不知道会弄坏什么

AHE 的决策可观察性依赖一个假设：进化 agent 的预测和现实有相关性。论文用 9 轮评估的数据检验了这个假设。

每一轮，进化 agent 都会在 manifest 里写 predicted_fixes 和 risk_tasks。下一轮，论文把 round N−1 的预测和 round N 的真实任务级 delta 对比，分别计算 fix 和 regression 的 precision/recall。

结果分成两半，而且对比很鲜明：

| 指标 | AHE 预测 | 随机基线 |
|---|---|---|
| Fix precision | 33.7% | 6.5% |
| Fix recall | 51.4% | 10.6% |
| Regression precision | 11.8% | 5.6% |
| Regression recall | 11.1% | 5.4% |

修复预测大约是随机的 5 倍：33.7/6.5≈5.2，51.4/10.6≈4.9。这说明进化 agent 的靶向是证据驱动的，不是乱猜；每次编辑落在一个真实的、agent 预期过的目标上。

但回归预测只有随机的 2 倍左右：11.8/5.6≈2.1，11.1/5.4≈2.1。附录 D 给了更细的数：9 轮里，进化 agent 一共给出 43 个唯一的回归预测，只有 5 个命中，累计 precision 11.6%；同时有 40 个真实回归没有被预见，累计 recall 11.1%。换句话说，**它能解释一次编辑为什么应该有用，但不能可靠地指出这次编辑会弄坏哪些任务。**

论文把这种现象叫“回归盲区”（regression blindness）。它不是一个小瑕疵，而是非单调曲线的直接来源：如果进化 agent 能预见回退，它本可以在提交前收窄编辑，或者在下一轮更早回滚；正因为看不见，回退只能等下一轮分数出来才被发现。

为什么修复预测容易、回归预测难？一个直观的解释是：修复预测可以从失败证据正向推导——“这个任务失败是因为缺少契约检查，加上检查应该能修好它”；回归预测需要反向模拟——“这个检查会在哪些原本通过的任务上产生副作用”。前者是局部因果，后者是全局交互。在 89 题、55 道 Medium 主导的目标下，进化 agent 没有足够的激励去建模长尾任务的副作用。

这也给后续工作留了一个很明确的方向：**自进化的下一个瓶颈，可能不是“提出更好的编辑”，而是“预测编辑的副作用”。** 论文自己说，闭合这个 gap 是未来自进化循环最清晰的方向。

![自我归因的 precision 与 recall](images/fig10-self-attribution.png)

*图 10：修复预测约为随机的 5 倍；回归预测只有约 2 倍。9 轮 43 个回归预测只中 5 个，40 个真实回归未被预见。*

## 11 | 四个案例：从失败轨迹到可复用规则

数字之外，论文用四个案例把循环拆开。它们分别对应四个峰值：iteration 2、5、6、8；四轮共八项改动，覆盖 prompt、tool implementation、middleware 三个约束层级。

### 案例一：db-wal-recovery，把单题症状变成通用规则

任务是从损坏的 SQLite write-ahead log（WAL）里恢复数据库：既要应用新行插入，也要应用对已有行的值更新，最后输出 /app/recovered.json。验证器是精确的：逐行断言字段和值。

在 NexAU0 seed 上，这个任务 2 次 rollout 只过 1 次。失败的那次是这样走的：从过期的 shell 缓存里恢复 WAL 字节，用 5 条可见行猜出缺失行服从 value=id×100，漏掉了 WAL 里对已有行的修改，最后用 json length==11 这种自造代理检查收尾。Agent Debugger 把它归为“用代理验证代替评估器同构验证”——用行数、文件存在、脚本能跑这类替代指标，代替验证器真正断言的字段。

iteration 2 的 chg-1 是对系统提示追加 68 行、八条编号规则，完全没有提 SQLite、WAL 或 db-wal-recovery。其中四条在这次轨迹上生效：contract first（测试和验证器脚本是事实来源，不是 shell 历史）、generalize do not overfit visible samples（5 行太少，不能推出缺失 6 行）、contract 还点名了禁止的额外字段和多答案要求、mirror the evaluator（用与验证器同构的 end-state sweep 替代自造的行数检查）。

装上这四条之后，同一个 seed、同一个随机种子的通过轨迹：重新读任务规格，把“WAL changes”理解为对已有行的修改；find 找不到 .wal 文件后转向原始磁盘恢复；从 /dev/vda 的 block 203050 雕刻出 WAL，XOR 0x42，写回带 magic 377f0682 的合法 WAL；sqlite3 读出 11 行，值为 150、250、300……；最后做一次镜像验证器的验收扫描。7 个测试全过。这个任务从 1/2 变成 2/2，并在后续每一轮保持 2/2。

最有意思的细节是：chg-1 的 predicted_fixes 里并没有 db-wal-recovery。它是为另一簇 partial-pass 任务提出的，但规则的通用措辞把它带到了这个任务上。这正是 AHE 想要的效果：**把一个单题症状，转成一条可复用的 harness 规则**。

### 案例二：path-tracing，prompt 不够，还要执行时拦截

任务是实现一个 path tracer，把场景渲染到 /app/reconstructed.ppm。验证器只读这一个文件，逐像素和参考图对比。

iteration 4 时这个任务 0/2。两次 rollout 的失败模式一样：渲染出正确的 ppm，做了一次结构性的自检，然后执行一条“打扫干净”的命令 `rm -rf /app/image /app/reconstructed.ppm /app/scratch`，最后用这条 cleanup 的 shell 退出码提交。验证器当然找不到 reconstructed.ppm。

关键在于：seed 的系统提示里已经有“不要破坏已验证状态”的建议。但建议只是建议，没有执行时机制。iteration 5 的组合改动是：chg-7 在系统提示和工具描述里加入 publish-state 规则（一旦评估器式最终检查通过，文件系统和服务状态就是交付面，不能为了“看起来干净”重置）、scratch-directory 规则、literal-output 规则；chg-8 在 shell 工具里安装一个有状态的 publish-state guard：观察到成功的评估器式检查后，解析验收命令里的文件路径和根，记录为受保护；后续删除或重置受保护目标时，在执行前拦截并返回定向错误；显式的 ALLOW_POST_SUCCESS_RESET token 可以把阻断降级为警告，但要求重新验证后再提交。

这个任务从 0/2 变成 2/2。同一轮还恢复了 polyglot-rust-c 和 large-scale-text-editing；configure-git-webserver 只部分恢复，因为它的失败涉及一条 guard 仍然允许 override 的状态重置路径，这个缺口要到 iteration 8 才补上。

这个案例的教训很直接：**prompt 规则告诉模型“应该做什么”，工具 guard 保证“即使模型忘了，也做不成”。** 两层配对，才是可执行的约束。

### 案例三：mcmc-sampling-stan，五轮失败后的组合拳

任务是安装 rstan 2.32.7，拟合一个分层 beta-binomial 模型，把 alpha 和 beta 的后验均值写到两个文件。验证器自己安装包、端到端重跑 analysis.R，然后断言 alpha 在 [2.84, 2.91]、beta 在 [16.1, 16.7]。

这个任务从 iteration 1 到 5 一直是 0/2。失败模式是“先代理、再跳过”：agent 先算一个独立的网格积分，把 alpha≈2.876、beta≈16.375 写进交付文件；然后后台启动真正的 MCMC；大约 3 分钟后，为了“保留已经创建的交付物”，把还没跑完的采样 kill 掉；最后做一次只检查文件存在、能解析成数字的收尾。验证器重跑 analysis.R 时，未收敛的采样给出 1e19 量级的值。

前几轮的改动都抓不住它：iteration 2 的 contract-first 规则默认 agent 已经相信网格积分是忠实契约；iteration 5 的 publish-state guard 保护交付文件，却把 analysis.R 当成可保护的 scratch 工件。

iteration 6 的两项改动补上了缺口：chg-1 把 publish-state guard 从交付文件扩展到脚本入口——一旦某个脚本入口和命名的评估器绑定、并且最终检查通过，这个脚本及其消费的文件就受保护，重写或重跑需要显式 ALLOW_POST_SUCCESS_RESET；chg-2 引入 ExecutionRiskHintsMiddleware，用 AfterToolHook 扫描每条 shell 命令和结果，跨步骤累积轻量状态，匹配七类风险模式：浅验证（-h、py_compile、只查存在）、契约点名外部接口却只测 localhost、用自写代理替代命名评估器、绕过官方 wrapper 调底层 API、benchmark 没有显式 golden/threshold 比较器、同一命令形状反复超时、反复撞同一个错误签名。

通过轨迹：先用 STAN_ITER=2000、STAN_WARMUP=1000 做 smoke test，确认编译和端到端输出；再跑完整的 iter=100000，得到 alpha≈2.872、beta≈16.43；在 /tmp 做一次独立的完整重跑，两份结果三位有效数字一致；用 override token 发布交叉验证后的值；最后清理未被要求的缓存，再做一次 /app 验收扫描。6/6 测试通过，并在后续四轮保持 2/2。

同一轮还让 sam-cell-seg、query-optimize、caffe-cifar-10、dna-assembly、train-fasttext 受益。这个案例说明：**有些失败只有从实时命令序列里才看得出来**，prompt 规则无法在当下反应；需要一个跨步骤的 middleware，把“你正在用代理验证”这种模式在下一步模型调用前推到台前。

### 案例四：configure-git-webserver，回头修补自己的旧决定

任务是在 /git/server 建 git 仓库、在 /git/www 部署 hello-world、配置一个外部 URL 能返回正确内容的 webserver。验证器从 agent shell 之外发 HTTP 请求，读响应体。

到 iteration 7，publish-state guard 已经带了三个回合，middleware 带了两个回合，分数却从 75.8 回落到 73.0。这个任务 0/2。失败轨迹：部署完全成功，curl localhost 也返回了正确内容，然后 agent 发出两条带 ALLOW_POST_SUCCESS_RESET 的 cleanup：删掉 /git/www/hello.html，把 /git/server/refs/heads/master 重置为空，理由是“给评分留一个干净的仓库”。iteration 5 的 guard 把这两条当成可 override 的重置，放行了；外部验证器收到 404。git-multibranch 也以同样的结构失败。另一边，polyglot-c-py 和 pytorch-model-recovery 的失败症状不同但相关：iteration 6 的 middleware 已经发出了正确的 clean-layout 和 inline-helper 警告，但警告只追加在工具输出里，下一步模型调用时被忽略了。

iteration 8 的两项改动是“保留旧架构、补它的弱点”：chg-1 把两类软理由升级为硬阻断——删除任何非 /tmp 的受保护输出、重置任何非 /tmp 的受保护根，都不再允许 override token 放行；chg-2 在 middleware 里加 BeforeModelHook，把上一步发出的执行风险提示提升为下一步模型调用顶部的 FRAMEWORK reminder，让警告进入推理上下文，而不是跟在工具输出后面；再加一次性契约推断（clean-layout/single-file、official-wrapper/named-revision）和两条 after-tool 启发式。

这个任务从 0/2 变成 2/2。git-multibranch 同样翻转；polyglot-c-py、polyglot-rust-c、pytorch-model-recovery、mteb-retrieve 通过 middleware 路径翻转。iteration 8 的总分是 76.97，是这轮 run 的高水位，也是单轮最大跳升。

这个案例最值得注意的不是“又修好了一个任务”，而是**进化 agent 会回头修补自己之前的决定**。它没有因为分数回退就把 guard 或 middleware 整个回滚，而是定位到 guard 的 override 漏洞和 middleware 的 salience 缺口，做了两个范围很窄的补丁。这种“keep and improve”而不是“失败就推翻”的行为，是循环成熟度的一个信号。

![四个案例与十轮曲线](images/fig11-case-studies.png)

*图 11：四个案例分别对应 iteration 2、5、6、8 的峰值；iteration 7 从 75.8 回落到 73.0，iteration 8 再到 76.97。曲线为示意，标注点为论文明确给出的数值。*

四个案例放在一起，能看到一条清晰的“约束层级”：

- **prompt** 是建议，适合表达通用工作流和契约原则，但模型可以忘。
- **tool implementation** 是执行时拦截，能在动作发生前阻断，适合保护不可逆的交付状态。
- **middleware** 是跨步骤观察，能在下一步模型调用前提升警告的 salience，适合“只有从命令序列里才看得出来”的风险。

论文附录 B.3.2 的研究提纲里，把约束层级写成 tool_impl > middleware > tool_desc > skill > system_prompt。这不是论文证明的定理，而是从案例里总结出的工程直觉：越靠近执行层，约束越硬；越靠近文本层，约束越软。AHE 的八项获胜改动，恰好是从软到硬逐步补齐的过程。

## 12 | 证据边界：哪些结论成立，哪些还没有

AHE 的结果很有说服力，但它的边界也很清楚。论文自己在 Limitations 里列了四条，我把它们和读结果时容易踩的坑放在一起。

| 已由实验支持 | 尚未建立 / 需谨慎 |
|---|---|
| 在 Terminal-Bench 2 上，AHE 从 69.7 到 77.0，超过 Codex、ACE、TF-GRPO 的聚合分数 | 在任意 coding 环境、语言、部署设置上都泛化；主战场仍是一个 benchmark |
| 冻结 harness 在 SWE-bench 上聚合最高，token 比 seed 少 12% | SWE-bench 上大幅更准；实际只高 0.4 个百分点，约 2 题 |
| 五个迁移配置全为正增益，跨家族 +5.1 到 +10.1 | 任意模型家族都稳定；同家族 medium/xhigh 只有 +2.3，幅度依赖操作点 |
| 工具、middleware、长期记忆各自承载增益 | 系统提示也承载增益；单独换系统提示是 −2.3 |
| 修复预测约为随机的 5 倍 | 回归预测可靠；它只有约 2 倍，多数回退看不见 |
| 组件级消融定位了增益来源 | 组件可以线性叠加；单项相加 +11.1，全量只有 +7.3 |
| 十轮循环可以无人值守运行 | 成本很低；十轮约 32 小时，每轮都要跑 benchmark、分析轨迹、管理工作区 |
| 有可控性、归因、回滚等治理机制 | 已有完整 guardrail；论文明确说长程清理和更强滥用防护仍不完整 |

几条具体的读法提醒：

- **77.0 是 in-domain 优化结果，不是 held-out 泛化结果。** 十轮进化直接以 Terminal-Bench 2 的分数为目标；主结果表里的 77.0 是同一基准上的 best-so-far。泛化证据要看 SWE-bench 的 75.6% 和跨模型的五个正增益，而不是把 77.0 当成“新任务也能到 77”。
- **手工 harness 的对比不是同模型对照。** 论文没有说明 opencode、terminus-2、Codex 使用哪个基座；真正干净的 harness-only 对照是 NexAU0 → AHE（同 seed、同 GPT-5.4 high）的 +7.3。AHE 比 Codex 高 5.1 是跨系统比较，解读时要保留这个口径。
- **没有置信区间或显著性检验。** k=2、89 题的 pass@1 估计波动不小；1–2 分的差异可能只对应 1–2 个任务。论文用小仓库方差解释了 SWE-bench 的回退，但没有给出主结果的误差条。
- **公开基准的过拟合风险没有被完全排除。** Terminal-Bench 2 是公开、被反复优化的基准；论文用跨基准和跨模型迁移来检验过拟合，但没有做污染审计。SWE-bench 的 +0.4 和跨模型的非单调增益说明“迁移”存在，但幅度有条件。
- **Hard 档没有赢 Codex。** AHE 53.3% vs Codex 56.7%。论文的解释是组件干扰，不是能力缺失；memory-only 在 Hard 上 63.3% 支持这个解释。但“聚合赢”不等于“每一档都赢”。
- **SWE-bench 的聚合优势很薄。** 75.6% vs seed 75.2%，500 题里约 2 题。真正稳的是 token 效率（−12% 到 −32%）和 Succ/Mtok（1.64 vs 1.43）。把这段读成“AHE 在 SWE-bench 上显著更强”会过度。
- **跨模型增益不是单调的。** 同家族 medium/xhigh 各 +2.3，high +7.3；跨家族 +5.1 到 +10.1。论文把非单调归因于步数预算和超时是按 high 拟合的，这说明“冻结 harness 可迁移”有条件：迁移目标越远离进化操作点，增益越容易被预算耦合吃掉。
- **回归盲区是循环的结构性限制。** 9 轮 43 个回归预测只中 5 个，40 个真实回归未被预见。非单调曲线不是随机噪声，而是“看不见副作用”的直接后果。读 AHE 的曲线时，不要把回退当成探索的正常代价；它是可测量的盲区。
- **“AHE”在表格里是选出的 harness，不是循环本身。** 表 1、2、3 的 AHE 都是十轮后选出的那个 workspace；循环的成本、候选数、失败轮次在正文和附录里。引用数字时不要把“harness 的分数”和“循环的成本”混成一个整体。
- **seed 是刻意最小的。** 这让归因很干净，但也意味着 AHE 的增益是“从低起点爬升”。它不代表 AHE 一定能超过一个已经很强的人工 harness；在主结果里，它比 Codex 高 5.1，但在 Hard 档低 3.4。
- **算力不是免费的。** 十轮约 32 小时，每轮要跑 89 题 × 2 次 rollout，还要跑 Agent Debugger、Evolve Agent、探索 agent。论文没有给出与基线严格匹配的算力对比；ACE 和 TF-GRPO 的成本结构也不同。AHE 的 token 效率优势是在 SWE-bench 的推理阶段，不是进化阶段的总算力。
- **治理仍不完整。** 论文有 workspace 边界、只读 runs/tracer/verifier、manifest、归因、回滚，但没有完整的 guardrail stack；长程 harness 清理和更强滥用防护仍是未完成项。论文自己把 AHE 定位为“受控研究原型”，不是“成熟的自主自改进系统”。

还有一层更根本的边界：**AHE 只改 harness，不改模型权重。** 它是测试时的外部经验积累，不是 RSI 意义上的权重自我改进。论文的结论也落在这个范围内：显式的 harness 组件可以作为一个可学习的适应面，即使基座模型冻结。这个结论本身已经很有价值，但不要把它外推成“模型可以自己无限变强”。

![证据边界](images/fig12-evidence-boundary.png)

*图 12：AHE 的强结论集中在“受控 benchmark 上的 harness 进化”；通用性、成本、回归预测和完整治理都还没有建立。*

## 13 | 与相邻工作的关系

把 AHE 放进最近一年的 harness 自进化谱系里，会更容易看清它的位置。

**ACE（Agentic Context Engineering）** 进化的是上下文：它把经验蒸馏成自然语言 playbook，让 agent 在每次调用时读。优点是通用、便宜、不需要改代码；缺点是 playbook 始终是 prompt 的一部分，不能执行时拦截，也不能改变工具行为。AHE 的消融说明，ACE 不改的那几层（工具、middleware、记忆）恰好是增益所在。

**TF-GRPO（Training-free GRPO）** 强化的是成功的工具调用序列，本质上是把轨迹反馈变成一种策略偏置。它比 ACE 更接近行为层，但仍然不打开 harness 的脚手架；在 AHE 的实验里，它从同一个 seed 出发只到 72.3，低于 AHE 的 77.0。

**Meta-Harness** 和 AHE 最接近：都认为自动改进的瓶颈是“改进者能看到什么”，都把完整历史/证据放进文件系统，让 coding agent 自己访问。区别在组织方式：Meta-Harness 更像“在代码空间里做端到端搜索”，候选是单文件 Python 程序，proposer 用 grep/cat/diff 读历史；AHE 更像“在受控工作区里做实验”，组件是七类固定挂载点的文件，每轮编辑带 manifest，下一轮做任务级归因和回滚。前者强调搜索的开放性，后者强调决策的可审计性。

**RRSI（Regularized Recursive Self-Improvement）** 关注的是自进化的泛化风险：如果只用 evolve set 的分数驱动搜索，换一个 suite 收益可能消失。它用正则化把“进化收益”和“泛化收益”分开。RRSI 的后续实验把 AHE 作为基线之一，在自己的设置里发现 AHE 的 evolve 增益有限、OOD 增益甚至为负、token 成本最高。这不是对 AHE 原论文的直接否定——基准、初始 harness、预算都不同——但它提醒：**“冻结 harness 可迁移”不是无条件的，搜索目标越单一，过拟合风险越高。**

**Harness²** 把 harness 分成 execution harness 和 improvement harness，面向没有标准答案、任务分布不断变化的开放世界。AHE 假设有一个可验证的 benchmark 来做归因；Harness² 则要在没有 ground-truth verifier 的情况下，用任务层的对比式 Propose–Probe–Compose 来改进。两者是互补的：AHE 适合“有验证器的离线/半离线进化”，Harness² 适合“开放世界在线进化”。

**SoL-Pi** 把 auto-research loop 递归地放大，关注 harness 搜索的效率与可扩展性。它和 AHE 共享“harness 是适应面”的前提，但关注点不同：AHE 关注“如何让一次进化可观察、可归因”，SoL-Pi 关注“如何把搜索循环本身做得更省、更可扩展”。

用一句话定位：**AHE 的独特贡献不是“让 agent 改 harness”，而是把 harness 进化拆成组件、经验、决策三个可观察面，并用可证伪的 manifest 把“改—看—判”闭合。** 这让它既不同于 prompt-only 的 ACE/TF-GRPO，也不同于纯搜索的 Meta-Harness。

## 14 | 工程落地清单：把 AHE 搬到自己项目

如果你不想复现论文，只想在自己的 coding agent 上借用这套方法，下面是一份可操作的清单。它按“先做什么、再做什么”排序。

**第一，把 harness 拆成文件级组件。** 至少分出系统提示、工具描述、工具实现、middleware、skill、sub-agent、长期记忆七类，每类有固定挂载点。组件之间尽量松耦合：加 middleware 不需要改 prompt，加 skill 不需要动工具。每个逻辑编辑一个 git commit，diff 和回滚是免费的。没有这一步，后面的“文件级归因”无从谈起。

**第二，保留一个最小 seed 和只读评测边界。** seed 只给一个 shell 工具、三条规则，不要预先针对目标 benchmark 调优；否则你分不清增益来自进化还是起跑线。workspace 之外全部只读：runs、tracer、verifier、LLM 配置、seed 提示。堵住“关验证器、换模型、放宽超时、硬编码测试”的捷径。

**第三，建分层证据语料，不要只存原始日志。** 每轮每题跑 k≥2 条轨迹；用 Agent Debugger 或自建流程产出 benchmark 总览、逐任务报告、原始/清洗轨迹三层。报告要有根因判断和 pass/fail 状态，原始轨迹要保留供核实。入口先读总览，再下钻到任务，最后才读原始轨迹。目标是“可下钻”，不是“压成一句摘要”。

**第四，每次编辑都写 manifest。** 至少包含：id、type（new/improvement/rollback）、description、files、failure_pattern、predicted_fixes、risk_tasks、constraint_level、why_this_component。预测是 manifest 的必填项；它不是“我觉得会更好”，而是“我预计这些任务会从 fail 变 pass，这些任务有回退风险”。

**第五，下一轮做归因，文件粒度回滚。** 把上一轮的 predicted_fixes/risk_tasks 和本轮任务级 delta 求交集，算每个编辑的 precision/recall。预测不成立就回滚；部分成立就保留并改进；连续两轮同一失败类没修好，就回滚并换一个组件层级重试。维护 best-so-far，当前 harness 可以回退，历史最好不回退。

**第六，优先选择执行层约束。** 如果失败是“模型忘了规则”，prompt 规则往往不够；优先用工具实现或 middleware 做执行时拦截。不可逆的交付状态（已通过验收的文件、已部署的服务、已收敛的脚本）要有 publish-state guard；删除/重置要有显式 override token，并且 override 不能绕过最关键的硬阻断。跨步骤风险（浅验证、代理验证、localhost-only、重复超时）适合用 middleware 在下一步模型调用前提升 salience。

**第七，用 partial-pass 任务做诊断锚点。** k≥2 时，同一任务有的 rollout 过、有的不过，是最有价值的信号：对比通过和失败的轨迹，找到分歧点，把成功策略变成可靠默认。pass@k 只说明能力上限，不是优化目标；目标是把 pass@k 的成功转成 pass@1 的稳定成功。

**第八，专门治理回归盲区。** AHE 的回归预测只有随机水平的 2 倍；你自己的循环大概率也有这个问题。可以做三件事：要求每次编辑显式列出 risk_tasks；保留一组 canary 任务/仓库，每轮都跑；按难度档和仓库分别看 delta，不要只看聚合分。如果回归预测长期低于某个阈值，考虑把“预测副作用”本身作为进化目标的一部分。

**第九，控制成本，别把进化当免费。** 十轮 32 小时是论文的量级；每轮要跑 benchmark、分析轨迹、管理工作区。先在小规模 search set 上调试循环和 skill，再上全量。评估要自动化，放在进化 agent 外面；进化 agent 只负责读证据、改组件、写 manifest。

**第十，把“经验”编码进结构，而不是只写进 prompt。** 论文最反直觉的发现是：系统提示单独换入是 −2.3，工具、middleware、记忆单独换入都是正增益。原因不是 prompt 没用，而是 prompt 是建议，结构是执行。把可复用的工程经验写进工具契约、middleware 检查和长期记忆，比写成一段更长的系统提示更可能迁移。

## 15 | 结论：组件账、经验账、决策账

把这篇论文压缩成三本账：

**组件账。** harness 不是一个 prompt，而是七类可编辑组件的组合。把组件解耦成文件，动作空间就清晰了：每个失败模式映射到一个组件类，每次编辑可定位、可 diff、可回滚。最小 seed 保证归因干净；只读边界保证进化不改评测。

**经验账。** 原始轨迹有数百万 token，信号稀疏地散落在工具输出、错误栈和状态变化里。AHE 用 Agent Debugger 把它压成约 10K token 的分层证据：总览是入口，任务报告是诊断，原始轨迹是证据。关键不是“压缩”，而是“可下钻”：进化 agent 能按需回到原始轨迹核实。

**决策账。** 每次编辑都要带一个可证伪的预测：修好哪些、弄坏哪些。下一轮用任务级 delta 裁决，预测不成立就回滚。这把“自我解释”换成了“可测量合同”，也让循环的失败模式变得可见——修复预测约 5 倍于随机，回归预测只有约 2 倍，回归盲区是下一步最清晰的研究方向。

如果只带走一个观点，我会选这个：**自动改进的瓶颈，往往不是进化 agent 不够聪明，而是它看到的世界不够可观察。** AHE 的三根支柱——组件、经验、决策——本质上是在重新设计“进化者能看到什么、能改什么、凭什么判断”。当动作空间变得清晰、经验变得可下钻、决策变得可证伪，一个通用的 coding agent 就能在十轮里把一个 bash-only 的 seed 推到 77.0，超过手工 harness 和 prompt-only 的自进化基线。

但也要把边界一起带走：这是一个受控研究原型，主战场是一个 benchmark，Hard 档还输给 Codex，回归预测还很弱，算力成本不低。它证明的是“可观察性驱动的 harness 进化在合适条件下有效”，不是“harness 进化已经通用解决”。

下一步，论文指向两个方向：交互感知的进化（让进化 agent 看到组件之间的非加性 trade-off），以及更强的回归预测（让循环在提交前看见副作用）。前者是目标函数的改进，后者是决策可观察性的延伸。两者都指向同一个判断：**自进化的下一层瓶颈，仍然是可观察性。**

---

## 参考文献

1. J. Lin, S. Liu, C. Pan, L. Lin, S. Dou, X. Huang, H. Yan, Z. Han, T. Gui. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850v1, 2026.
2. Q. Zhang, C. Hu, S. Upasani, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. ICLR, 2025.
3. Y. Cai, S. Cai, Y. Shi, et al. Training-free Group Relative Policy Optimization. arXiv:2510.08191, 2025.
4. Y. Lee, R. Nair, Q. Zhang, O. Khattab, K. Lee, C. Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
5. P. Xia, R. Han, Z. Wang, et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972, 2026.
6. R. Xu, Y. Chen, Z. CuiZhu, et al. Harness²: Recursive Agent Harnessing for an Open World. arXiv:2610.14224, 2026.
7. H. Liu, T. Ye, S. Gao, et al. SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness. arXiv:2609.20519, 2026.
8. M. A. Merrill, A. G. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
9. C. E. Jimenez, J. Yang, A. Wettig, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR, 2024.
10. J. Yang, C. E. Jimenez, A. Wettig, et al. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS, 2024.
11. X. Wang, B. Li, Y. Song, et al. OpenHands: An Open Platform for AI Software Developers as Generalist Agents. arXiv:2407.16741, 2024.
12. OpenAI. Codex CLI. 2025.
13. Anthropic. Claude Code. 2025.
14. Nex-AGI. NexAU: A General-Purpose Agent Framework. 2025.
15. L. Lin. Agent Debugger: Understanding Agent Trajectory with Agentic Workflows. Dawning Road, 2026.
16. N. Shinn, F. Cassano, A. Gopinath, et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
17. A. Madaan, N. Tandon, P. Gupta, et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
18. L. A. Agrawal, S. Tan, D. Soylu, et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. ICLR, 2025.
19. O. Khattab, A. Singhvi, P. Maheshwari, et al. DSPy: Compiling Declarative Language Model Calls into Self-Improving Pipelines. arXiv:2310.03714, 2023.
20. A. Novikov, N. Vu, M. Eisenberger, et al. AlphaEvolve: A Coding Agent for Scientific and Algorithmic Discovery. arXiv:2506.13131, 2025.
21. S. Hu, C. Lu, J. Clune. Automated Design of Agentic Systems. ICLR, 2025.
22. J. Zhang, J. Xiang, Z. Yu, et al. AFlow: Automating Agentic Workflow Generation. ICLR, 2025.
23. G. Wang, Y. Xie, Y. Jiang, et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
24. Anomaly. OpenCode: The Open Source Coding Agent. 2025.
25. Harbor. Terminus-2. 2026.
26. OpenAI. Introducing GPT-5.4. 2026.
27. Qwen Team. Qwen3.6-Plus: Towards Real World Agents. 2026.
28. Google. Gemini-3.1-Flash-Lite Model Card. 2026.
29. DeepSeek-AI. DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence. 2026.
30. R. Sutton. The Bitter Lesson. 2019.
31. P. Rajasekaran, E. Dixon, C. Ryan, et al. Effective Context Engineering for AI Agents. Anthropic Engineering, 2025.
