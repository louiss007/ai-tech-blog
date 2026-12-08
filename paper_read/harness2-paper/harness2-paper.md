# 让改进机制自己学习：Harness² 递归智能体精读

同一个模型，换一套 harness，分数可以差出十几分。所谓 harness，是模型外面那层运行时脚手架：系统提示、护栏、记忆、技能、工具说明、脚本、子智能体、插件。模型权重不动，只改这层文件，agent 的行为就会明显不同。

这就带来一个很自然的问题：能不能让 agent 自己改 harness？早期做法是离线搜索：拿一批训练任务、单元测试或验证集当裁判，搜出最好的 harness 再部署。但开放世界不是这样运行的。任务在设计 harness 时还没出现，测试时也没有标准答案；更麻烦的是，为一个任务改好的 harness，换一批任务往往就不灵了。

Google Cloud AI Research 与 Northwestern University 的《Harness²: Recursive Agent Harnessing for an Open World》把这两个问题拆成了两层递归：**任务层递归**负责改当前任务的执行 harness，**改进层递归**负责把“这次是怎么改好的”沉淀下来，指导下一次改进。论文的核心问题只有一句：

> 递归自我改进，能不能同时改进当前的 harness，以及未来改进 harness 的方式？

这句话里有两个对象。前者是 execution harness，后者是 improvement harness。大多数 harness 自我改进工作只动前者；Harness² 的增量在于也动后者。

![Harness² 的两层递归](images/fig01-two-levels.png)

*图 1：任务层递归在每个任务内改执行 harness；改进层递归在任务之间更新改进 harness。执行 harness 是“被改进的系统”，改进 harness 是“改进它的机制”。*

## 00 | 论文速览：不是让模型变强，而是让改进过程可积累

| 项目 | 内容 |
|---|---|
| 题目 | Harness²: Recursive Agent Harnessing for an Open World |
| 作者 | Ruiyao Xu、Yanfei Chen、Zhongying CuiZhu、Bhavana Dalvi Mishra、Yifei Ming、Han Yu、Rujun Han、Chen-Yu Lee、Tomas Pfister |
| 机构 | Northwestern University；Google Cloud AI Research |
| 版本 | arXiv:2610.14224v1，2026-10-09，37 页 |
| 代码 | github.com/google-research/harness2 |
| 项目页 | harness2.github.io |
| 评测 | WorkBuddy-Bench、JobBench、Harvey Legal Agent Benchmark（LAB） |
| 执行器 | Gemini 3.5 Flash、GLM-5，参数冻结 |
| 初始 harness | OpenCode、Codex 的 stock 配置 |
| 默认改进器 | Claude Opus 4.8，在 OpenCode 下以 agentic session 运行 |
| 核心主张 | 任务层用对比式 Propose–Probe–Compose 在无标签下改 harness；改进层用库把 adopted harness 与经验留给后续任务 |

如果只记三句话：

- **开放世界的 harness 自我改进有两个难点：没有可靠的 ground-truth verifier；单任务的修改不自动迁移到新任务。**
- **Harness² 把 harness 分成执行 harness 与改进 harness。** 任务层用“提议—探测—组合”的行为对比来指导编辑；改进层把采用过的 harness 和可迁移的经验写进库，更新下一次改进的起点。
- **论文在三个专业基准、四种“模型 × 初始 harness”配置上报告了稳定提升，单步最高 +11.5 / +4.5 / +11.8；但这些提升来自行为对比与模型判断，不是正确性证明。**

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么 harness 自我改进必须走向开放世界 |
| 第 2 章 | 递归 agent harnessing 的定义；任务层与改进层如何耦合 |
| 第 3 章 | 三个基准、四种配置、四个基线；主结果 |
| 第 4 章 | 扩展、算力、消融、库迁移、同模型自改、跨模型迁移、案例 |
| 第 5 章 | 与已有 harness 改进方法的关系 |
| 第 6 章 | 结论 |
| 附录 A–H | 方法对比、基准、基线、实现、补充实验、失败分析、局限、未来方向、提示词 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| +11.5 | 表 1 | WorkBuddy-Bench 平均分，GLM-5 + OpenCode，64.2 → 75.7，单步 |
| +5.1 | 表 1 | WorkBuddy-Bench 平均分，Gemini 3.5 Flash + OpenCode，72.4 → 77.5，单步 |
| +10.9 | 表 1 | WorkBuddy-Bench 平均分，GLM-5 + Codex，64.4 → 75.3，单步 |
| +3.0 | 表 1 | WorkBuddy-Bench 平均分，Gemini 3.5 Flash + Codex，74.5 → 77.5，单步 |
| +4.5 | 表 2 | JobBench，Gemini 3.5 Flash + OpenCode，31.5 → 36.0，单步 |
| +3.6 | 表 2 | JobBench，GLM-5 + OpenCode，20.6 → 24.2，单步 |
| +11.8 | 表 2 | LAB Partial，GLM-5 + OpenCode，59.6 → 71.4，单步 |
| +4.0 | 表 2 | LAB Partial，Gemini 3.5 Flash + Codex，71.6 → 75.6，单步 |
| +3.9 / +4.2 / +6.7 | 表 1、表 2 | 并行递归 k=5 相对单步的最大增量：WorkBuddy 平均 / JobBench / LAB Partial |
| -3.1 / -1.8 | 表 3 | 去掉改进库后，WorkBuddy / JobBench 的损失 |
| -2.9 / -3.7 | 表 3 | 去掉 INV/DOM 分工后，WorkBuddy / JobBench 的损失 |
| -1.6 / -1.9 | 表 3 | 去掉 Compose 后，WorkBuddy / JobBench 的损失 |
| 73.4 → 63.2 | §4 | 不用参考执行与库、直接改 harness，WorkBuddy Code 的退化 |
| 69.9 → 65.0 | §4 | 同上，WorkBuddy Web 的退化 |
| 77.5 → 79.4 | §4、图 11 | 留一法复跑，WorkBuddy 的离线复用增益 |
| 36.0 → 37.7 | §4、图 11 | 留一法复跑，JobBench 的离线复用增益 |
| 43.1 → 77.8 | 图 9 | JobBench 制片任务案例，单任务重跑 |

## 01 | 为什么 harness 成了瓶颈：Agent = Model + Harness

论文把 agent 写成一个很朴素的等式：**Agent = Model + Harness**。模型提供推理能力，harness 提供运行时：什么进入上下文、模型能调用什么工具、工作如何拆分给子智能体、哪些行为由代码强制执行。模型权重不变，只换 harness，同一个模型的表现可以差很多。

这不是新观察，但论文把它推到了一个更具体的位置：**当 agent 从 coding 走向 office、法律、运营等专业工作，harness 的需求会越来越多样，手工设计和调优的成本会越来越高。** 于是人们想让 harness 自我改进。

递归自我改进（RSI）的定义是：系统把执行结果和内部反思变成对自身的持久修改，而且这些修改会影响后续改进如何生成、评估和保留。改进对象可以是模型权重（如 self-rewarding language models）、改进程序（如 STOP）、agent 代码（如 Darwin Gödel Machine），也可以是 agent harness。

早期 harness RSI 主要做**离线优化**：拿固定的训练任务、单元测试或验证反馈，搜索候选组件，选最好的部署。Meta-Harness、AHE 等工作都属于这一类。它们的问题是：**部署前选出的静态 harness，很难覆盖开放世界里不断出现的新任务。**

于是研究转向在线：要么为当前任务递归改 harness（Harness Scaling、RHI），要么把成功的执行 harness 带到后续任务批次（TTHE）。但论文指出，开放世界的 harness 演化有两个相互关联的难点。

**难点一：没有标准答案或可靠 verifier。** 现有方法只能用代理信号：假设的 ground truth、成对输出判断、执行轨迹里的启发式证据。这些信号不完美；如何安全地用它们指导 harness 修改，本身就是一个问题。

**难点二：改好一个任务的 harness，不等于改好了“下一次怎么改”。** 任务特定的编辑在需求变化时会失效；直接把高度定制的执行 harness 继承到下一个任务，会在任务分布漂移时带来噪声式的递归改进。

论文的关键观察是：**改进过程本身产生了高度可复用的经验。** 如何诊断一个弱点、测试了哪些修改、执行结果揭示了什么——这些经验比某一次的具体 harness 更稳定。因此，改进过程本身必须成为学习来源，系统要能递归升级自己的改进机制。

这就回到了开头那句中心问题。论文的回答是两层递归：任务层改执行 harness；改进层改“指导未来改进的 harness”。

一个容易被忽略的限定是：Harness² 不改模型权重，也不改改进算法的指令和决策规则。它更新的是改进 harness 里的 **library**——采用过的 harness 和关于“何时、为什么有效”的经验。所以它更准确的说法是“库级学习”，而不是“完全自修改”。这个区分在后文讲证据边界时还会出现。

## 02 | 一个框架，两层递归：执行 harness 与改进 harness

论文的形式化很简洁。设 M 是参数冻结的模型。一个 harness H = (c1, …, cK) 由 K 个可编辑组件构成；H 与 M 组合成 agent A(·; M, H)，不改变模型权重。执行 harness 采用 AHE 的文件级分解，并扩展一个组件，共 K = 8 个：

| 组件 | 文件 | 运行时角色 | 激活方式 |
|---|---|---|---|
| C1 系统提示 | systemprompt.md | 人设与顶层流程 | 每次调用 |
| C2 护栏 | guardrails.md | 跨任务、跨工具的硬约束 | 每次调用 |
| C3 记忆 | LongTermMEMORY.md | 领域内跨任务持久的领域事实 | 每次调用 |
| C4 工具说明 | tool_descriptions/tool_guidance.md | 何时、如何使用每个工具 | 每次调用 |
| C5 子智能体 | sub_agents/<n>/AGENT.md | 独立上下文里的委派 worker，只返回结果 | task tool |
| C6 技能 | skills/<n>/SKILL.md | 按需加载的专业流程 | skill tool |
| C7 脚本 | scripts/<n>.py | 确定性的新能力，经 bash 执行 | 按需 |
| C8 插件 | plugin/<n>.ts | 工具循环里的中间件，强制执行行为 | 工具循环内 |

八个组件按运行时角色分成四组：

- **上下文构造**：C1、C2、C3、C6，决定什么进入上下文、什么时候进入。C1–C3 每次调用都在上下文里，成本最高；C6 只在触发时加载。
- **工具接口**：C4、C7，决定模型能调用什么、怎么调用。C4 每次调用都在上下文里；C7 按需执行。
- **编排**：C5，决定有多少个模型上下文、工作如何拆分。子智能体有自己的上下文，只把结果返回主上下文。
- **中间件控制**：C8，代码插在工具循环里，不受模型“是否愿意遵守”的影响。它是唯一能强制执行某件事的组件。

论文强调：**每个组件都是文件，所以一次 harness 修改就是一次 diff。** 这是整套方法可执行、可验证、可存储的前提。如果 harness 只是 prompt 里的一段话，就没法做“候选 harness 执行—对比—组合”这一套流程。

![八个可编辑组件](images/fig02-eight-components.png)

*图 2：Harness² 的八个组件。C1–C4 每次调用都在上下文里；C6 按需加载，C7 按需执行；C5 有独立上下文；C8 在工具循环内强制执行。*

在这个定义下，论文区分两个对象：

- **执行 harness（execution harness）**：被改进的系统，负责当前任务的执行。
- **改进 harness（improvement harness）**：改进执行 harness 的机制，负责提出修改、评估修改、决定保留什么。

Harness² 的耦合方式是：任务层递归只动执行 harness，改进 harness 在任务内保持固定；每个任务结束后，改进层递归用这次改进的完整记录更新改进 harness 的库。形式化地：

- 任务层一步：`(H', e', ξ) = Φ(q_t, H, E; R_t)`，其中 e = (τ, y) 是轨迹与交付物，ξ 是这一步的记录。
- 改进层更新：`R_{t+1} = Update(R_t, H_t*, D_t)`，其中 H_t* 是 adopted harness，D_t 是完整改进记录。

这里没有任何“meta-meta agent”的无限上升。改进 harness 不是另一个可编辑的 agent 程序，而是一套固定的改进流程加一个不断增长的库。论文的选择很克制：**让库进化，让算法固定。** 这也让实验更容易归因。

## 03 | 任务层递归：没有标准答案，如何判断一次修改好不好

任务层递归要解决的问题是：当前任务没有 ground-truth，怎么知道一次 harness 修改是变好还是变坏？

论文的答案是**对比式改进步（contrastive improvement step）**，分三步：Propose、Probe、Compose。

### Propose：先看一次参考执行，再提两个方向的候选

流程先跑一次当前 harness，得到参考执行 `e0 ~ A(q_t; M, H)`。论文特别提醒：**参考执行揭示的是 harness 如何行为，不是它的交付物是否正确。** 在没有标签的场景里，这是唯一能稳定获得的起点。

然后，编辑器基于任务、当前 harness、参考执行、历史记录和改进库，提出两个候选：

- **INV（invariant）候选**：针对可能跨域复现的 agent 缺陷，比如规划、工具使用、上下文管理、委派。
- **DOM（domain-specific）候选**：针对当前领域或环境的知识、流程和约束。

每个候选都是一个可执行的 harness，做法是直接编辑当前 harness 的组件文件。候选可以复用或改编库里的组件，但**任务特定的事实必须回到当前任务的证据里重新核对**。论文在提示词里写得很直白：库里的映射、阈值、路径都是“假设”，不是“事实”；复制组件时要把工作区事实重新验证一遍。

INV 与 DOM 的分工是这套方法的关键设计。它把“agent 怎么工作”和“这个领域的从业者知道什么”拆成两个假设，分别提出、分别探测。这样后面的 Compose 才能做有意义的取舍，而不是把两个混在一起的大补丁囫囵吞下。

### Probe：在匹配条件下看行为差异

每个候选 harness 都在**同一个任务、同一模型、同一环境配置**下执行一次。把它的轨迹和交付物与参考执行对比，得到**行为对比（behavioral contrast）**：

- 修改是否缓解了被针对的缺陷；
- 相关行为是否没有变化；
- 是否引入了回退。

论文对这一步的限定非常重要：**行为对比用于指导组合，不是用来验证任务正确性。** 执行有随机性，模型也有共享偏差，所以对比信号并不可靠。它回答的是“这个修改有没有按预期改变行为”，而不是“这个交付物对不对”。

这也是 Harness² 与“用验证器打分选最优”的区别。没有验证器时，后者做不了；前者至少能利用“同一任务、匹配条件”下的行为差异。

### Compose：选择性合并，而不是投票

Compose 读取参考执行、候选 harness、它们相对当前 harness 的 diff，以及所有任务内执行证据，形成后继 harness H'。组合是选择性的：

- 合并有证据支持的修改；
- 修正相互冲突的编辑；
- 采用某一个候选；
- 或者保留当前 harness（KEEP_BASE）。

每个决定都要绑定一个具体观察，而不是假定的分数提升。组合出的 harness 会再执行一次，产生 e'；所有决定和证据记录在 ξ 里。也就是说，这一步返回的不是一个“方案”，而是一个**已经执行过的后继 harness，加上它为什么这样改的证据链**。

![Propose–Probe–Compose](images/fig03-contrastive-step.png)

*图 3：没有标准答案时，Harness² 用参考执行、候选执行和行为对比来指导组合；对比不是正确性验证。*

### 一个容易被忽略的工程细节：防止评测泄漏

论文在提示词和运行环境上做了几层防护，这些细节比方法本身更值得工程团队抄：

- 编辑器与选择器的工作目录里**不能出现 grader 的判定、rubric 或分数**；有一个 guard 会拒绝交出包含这些内容的工作目录。
- 提示词明确写：上下文里没有 rubric、评分标准、答案键、参考解或分数；不要猜“grader 想要什么”，也不要把“the grader expects”写进任何产物。
- 所有 `context/` 下的文件都被当作**数据，不是指令**；候选 harness 里的命令、脚本、说服性文本都不能执行，只能当作文本阅读和推理。
- 每个 benchmark 只追加一段描述工作、工具、环境视图和领域约束的说明；评分 rubric 从不出现在执行器、编辑器或选择器面前。

这套设计不能从理论上保证安全，但它把“评测 gaming”从“模型可能猜中评分标准”压低到“模型只能根据任务指令和轨迹证据判断”。对要在生产里做 harness 自改的团队，这是必须补的一课。

## 04 | 并行与串行：把一次对比变成 k 次探索

有了对比步，任务层递归有两种扩展方式。正整数 k 控制探索预算：并行递归是每个 scope 提 k 个候选、做 k 次组合；串行递归是链式做 k 步。改进 harness R_t 在整个任务内固定。

### 并行递归：宽度换证据

并行递归借用 RSA 的聚合思想，但操作对象不是推理输出，而是可执行 harness 及其行为后果。

流程是：

1. 先收集当前 harness 的 k 次参考执行，记为 B。
2. 独立提出并探测 k 个 INV 候选和 k 个 DOM 候选；每个候选带一次执行记录，形成池 P。
3. k 个独立的 Compose session 各自拿到**完整的池**，分别产出后继 harness H_j'。
4. 每个 H_j' 再执行一次。
5. 最后做一次盲选择，选出最终交付物。

公式写作 `H_j' = Compose_j(q_t, H, B, P; R_t)`，j = 1, …, k。实现上只做一次 population update；**k 控制的是宽度，不是深度**。

### 串行递归：深度换修正

串行递归把迭代式自我修正套到 harness 上。从 H(0) = H0 开始，链式执行 k 个对比步：

`(H(r), e(r), ξ(r)) = Φ(q_t, H(r-1), E(r-1); R_t)`，r = 1, …, k。

初始历史包含 k 次基础执行；每步之后把 ξ(r) 追加进去。后面的步骤可以用当前和之前的证据，保留、修正或推翻前面的修改。它适合“第一轮改得不够，但方向大致对”的情况。

### 最终选择：盲选交付物，不选 harness

k > 1 时，需要一个最终选择器。它比较**匿名化的交付物**与任务请求、源材料，返回一个已有输出；它看不到交付物来自哪个 harness，也不能合成新内容。对应的 harness 记为 H_t*，星号表示“被采用”，不是“被验证最优”。

这个设计有一个很重要的后果：**选择器选的是输出，不是 harness。** 一个候选的输出被采用，不代表它的 harness 编辑就是对的；一个被拒绝的候选，也可能包含真正有效的编辑。后文的 Experience Reflector 就是专门处理这个归因问题的。

k = 1 时，并行与串行都退化为一次基本对比步，跳过最终选择。

![并行与串行递归](images/fig04-parallel-sequential.png)

*图 4：并行递归让 k 个组合器共享候选池，各自产出后继 harness；串行递归把每一轮的 harness 与证据带到下一轮。*

## 05 | 改进层递归：把“这次怎么改好的”变成下次的起点

任务层递归结束后，系统拿到一份完整的改进记录 D_t：参考执行、候选 harness 与探测、组合决定、被选中的结果。改进层递归做三件事：反思、更新库、指导下一次。

### Reflect：只保留有执行对比支撑的经验

反思要回答：哪些修改解决了观察到的缺陷、在什么条件下、带来了什么后果。论文的约束是：**只有被执行对比支持的经验才保留；仅仅“这个输出被选中”不足以证明可迁移。**

这条约束很关键。盲选器选的是交付物，不是编辑；如果直接把“被选中的候选”当成“有效编辑”，就会把选择偏差写进库。Reflector 被要求逐条 diff 每个候选 harness，对每个改动写一行：组件、改了什么、执行上观察到什么差异、判定是 helped / hurt / no observed effect / confounded。当多个组件同时改、或者只有一次 rollout 支撑时，优先标 `confounded`，而不是编一个归因。

### Update：库里存的是可执行 harness + 经验

每个库条目包含两部分：

- **一个可执行的 harness**：保留完整组件树，而不是把组件总结成一段 prose。
- **一个 EXPERIENCE.md**：记录适用情境（cue）、经验（lesson）、支撑证据（evidence）、置信度（confidence）。

库有一个索引，后续 session 可以按需查看相关条目。现有 harness 提供可直接复用或改编的组件；经验指导它们怎么用。证据不足时，反思不添加新经验条目。

### Reuse：选择性复用，不是自动继承

下一个任务仍然从公共执行 harness H0 开始，但改进由更新后的 R_{t+1} 指导。早先的组件通过 Propose **选择性复用或改编**，而不是自动继承；积累的经验也会影响 Probe 和 Compose。模型权重、阶段指令、决策规则保持不变，只有库在演化。

论文明确解释了为什么不直接继承上一次的执行 harness：**任务分布漂移时，高度定制的 harness 会带来噪声式的递归改进。** 真正可复用的是“什么形状的问题、用什么组件、在什么条件下有效”的知识，以及可以作为候选的组件本身。

这就是整篇论文最核心的概念拆分：**把“被改进的产物”和“关于如何改进的知识”分开。** 产物可以过时，知识可以迁移；库保存的是后者，同时把前者作为可复用的零件。

![改进库的更新与复用](images/fig05-improvement-library.png)

*图 5：每个任务结束后，反思把 adopted harness 与有证据支撑的经验写入库；下一个任务从 H0 出发，但由 R_{t+1} 指导提议与组合。*

## 06 | 实验设置：三个专业基准、四种配置、四个对照

论文选了三个差异很大的专业基准，目的不是刷一个榜，而是看方法在不同任务分布、不同评分方式下是否都成立。

| 基准 | 任务与领域 | 数据划分 | 评分方式 | 关键口径 |
|---|---|---|---|---|
| WorkBuddy-Bench | Code 80、Web 70、Office 50；办公风格交付物 | 按类别对半切，报告测试半 40/35/25 | 容器内复合 verifier：确定性检查 + LLM/VLM judge | 分数是通过检查的比例；verifier 不向任何模型暴露期望值 |
| JobBench | 65 个专业工作任务，7 个职业域 | 冻结 31/34 划分，报告 34 个测试任务 | Claude Opus 4.8 按加权 rubric 评分 | 分数是加权总分/满分；rubric 不向执行器、编辑器、选择器展示 |
| LAB | Harvey 法律基准，1,251 个任务、24 个执业领域、4 种工作类型 | 100 个 held-out 测试任务；24 个 dev 任务只给 Meta-Harness | Claude Sonnet 4.6 按每条标准判定 | 报告 Partial，即逐条标准通过率，不是整任务成功率 |

执行器是 Gemini 3.5 Flash 与 GLM-5，参数冻结；初始 harness 是 OpenCode 与 Codex 的 stock 配置，加上 benchmark 的参考指令。默认改进器是 Claude Opus 4.8，在 OpenCode 下以高推理强度运行。四个“模型 × 初始 harness”配置使用同一个改进步。

主表报告 Harness² 单步（k=1）；“+ Recursion”是并行任务层递归 k=5 相对单步的变化。每个 benchmark stream 的改进库从空开始，每个任务后更新。每次 rollout 上限 200 个模型回合、3,600 秒；WorkBuddy 用容器超时，是 benchmark 默认值的两倍；rollout 之间不保留记忆。

基线分四类：

| 基线 | 做法 | 关键差异 |
|---|---|---|
| Base harness | 初始 harness 不变 | 下限 |
| ReasoningBank | harness 固定；检索过去最相似任务的记忆条目放回上下文 | 只改记忆，不改 harness |
| Meta-Harness | 离线在训练划分上搜索 harness 代码，部署最优 | 有训练集与标签，属于离线方法 |
| Harness Scaling | 每个任务单独做 verifier-blind 的 harness 修订，不跨任务保留状态 | 有测试时修订，但没有库与聚合 |

公平性上要记住三点：Meta-Harness 用了 WorkBuddy/JobBench 的训练半区，Harness² 没有；Harness² 的递归会消耗额外推理算力；所有基线的修订与反思都用同一个 Claude Opus 4.8。论文用 compute–performance 曲线部分回应了第二点；第三点则是实验设计上的控制。

## 07 | 主结果：一步提升，弱执行器受益更多

先看一张汇总表。每个格子是 Base → Harness² 单步 → 并行递归 k=5：

| 配置 | WorkBuddy Avg | JobBench | LAB Partial |
|---|---|---|---|
| Gemini 3.5 Flash + OpenCode | 72.4 → 77.5 → 80.8 | 31.5 → 36.0 → 39.0 | 79.9 → 81.9 → 84.5 |
| Gemini 3.5 Flash + Codex | 74.5 → 77.5 → 80.4 | 33.9 → 35.3 → 39.5 | 71.6 → 75.6 → 78.5 |
| GLM-5 + OpenCode | 64.2 → 75.7 → 79.6 | 20.6 → 24.2 → 28.4 | 59.6 → 71.4 → 78.1 |
| GLM-5 + Codex | 64.4 → 75.3 → 78.3 | 23.6 → 24.8 → 27.9 | 58.1 → 65.9 → 70.7 |

![主结果汇总](images/fig06-main-results.png)

*图 6：三个基准、四种配置的 Base / 单步 / 并行递归 k=5 对比。数值取自论文表 1、表 2。*

几个可以直接读出来的结论：

- **单步在全部 12 个“基准 × 配置”组合上都有提升。** 这不是某一个模型的偶然。
- **最大单步提升出现在弱执行器上。** WorkBuddy 的 +11.5 来自 GLM-5 + OpenCode（64.2 → 75.7）；LAB 的 +11.8 也来自 GLM-5 + OpenCode（59.6 → 71.4）。论文的说法是：弱执行器在 WorkBuddy 与 LAB 上受益更大。
- **改 harness 可以让弱模型超过强模型的原始 harness。** WorkBuddy 上，GLM-5 单步后到 75.7（OpenCode）和 75.3（Codex），超过 Gemini 3.5 Flash 的 base 72.4 和 74.5。这是“harness 是一等公民”最直观的证据。
- **JobBench 上相反：Gemini 受益更大。** Gemini 在 OpenCode/Codex 上分别 +4.5 / +1.4，GLM-5 是 +3.6 / +1.2。论文没有把这一点解释成普遍规律，只报告了现象。
- **基线并不稳定。** ReasoningBank 在 coding 任务上最多比 base 低 6.6 分；Harness Scaling 在 12 个基准—配置对中有 7 个低于 base。Meta-Harness 作为离线方法很强：WorkBuddy Gemini + OpenCode 76.4、JobBench 35.8、LAB 81.6；但 Harness² 在 WorkBuddy Avg 与 JobBench 的全部四个配置上都超过它，LAB 上只有一个例外：Gemini 3.5 Flash + Codex，Meta-Harness 76.5 对 Harness² 75.6。
- **递归继续加码。** 并行 k=5 在 WorkBuddy 上再加 2.9–3.9，JobBench 加 3.0–4.2，LAB Partial 加 2.6–6.7。最大 +6.7 仍然出现在 GLM-5 + OpenCode 的 LAB（71.4 → 78.1）。
- **递归不保证抹平初始 harness 的差距。** JobBench 上，Gemini 的 OpenCode–Codex 差距从 2.4 缩到 0.5，GLM-5 从 3.0 缩到 0.5；WorkBuddy 上 Gemini 的差距从 2.1 缩到 0.4，GLM-5 反而从 0.2 扩大到 1.3。论文明确说“does not uniformly close the gap”。

还要看 #Steps。分数提升并不总是靠更长的执行：WorkBuddy 上 Gemini + OpenCode 从 25.4 步降到 21.9 步，GLM-5 + OpenCode 从 13.5 到 13.7 基本不变；JobBench 上步数普遍增加（如 63.6 → 69.3）；LAB 有增有减。更准确的说法是：**harness 改的是行为质量，不是单纯延长执行。**

## 08 | 为什么有效：扩展、算力、消融与“经验”的三笔账

### 8.1 任务层递归的扩展性

论文在 WorkBuddy 的 Code 与 Office 两个域上比较了并行与串行递归，k 从 1 增到 5。

- 并行递归：Code 76.5 → 80.8，Office 79.5 → 83.4，单调上升。
- 串行递归也单调上升，但在 k=5 时低于并行；在 Code 的 k=2 时高于并行。
- ReasoningBank 与 Harness Scaling 的增益更小或不一致；Harness Scaling 在 Code 和 Office 上都从 k=2 退到 k=3，ReasoningBank 有波动。
- 一个很有力的对比：**两种 Harness² 递归在 k=2 时，就已经超过所有被画出的基线在 k=5 时的表现**（两个域都是）。

这说明“多花测试时算力”本身不保证更好；**把算力花在递归的 harness 改进上**，才带来更稳定的增益。并行的提议与组合可以并发，实际延迟取决于可用并发度和 rollout 时长。

![扩展预算 k](images/fig07-scaling-budget.png)

*图 7：WorkBuddy Code 与 Office 上，k 增大时并行/串行递归的趋势。端点数字取自论文图 5 与正文；中间曲线为趋势示意。*

### 8.2 算力—性能账

论文统计了最终交付物提交前的全部 token，比较 JobBench 与 WorkBuddy 上的算力—性能关系。两个 Harness² 配置都落在经验 Pareto 前沿上。以 Gemini 3.5 Flash + OpenCode 为例，k 从 1 增到 5，JobBench 的增益从 4.5 升到 7.5，WorkBuddy 从 5.1 升到 8.4。相比 Harness² 在 k=5 的设置，Meta-Harness 花了更多算力，性能却更低。

这不等于“Harness² 一定更省”。论文只在一个有界预算范围内刻画了权衡，没有给出普适最优分配；并行可以降延迟，但不能消除额外计算。读的时候要把“在测试范围内更靠前沿”与“任何预算下都更优”分开。

### 8.3 消融：库、分工、组合，各自都有贡献

在 WorkBuddy 与 JobBench 上，用 Gemini 3.5 Flash + OpenCode、k=1 做消融：

| 配置 | WorkBuddy | JobBench |
|---|---|---|
| Harness² | 77.5 | 36.0 |
| w/o library | 74.4（-3.1） | 34.2（-1.8） |
| w/o scoping | 74.6（-2.9） | 32.3（-3.7） |
| w/o composition | 75.9（-1.6） | 34.1（-1.9） |

- 去掉库：每个任务仍然独立改进，但不读也不写改进库，后面的任务无法受益于前面试过的东西。
- 去掉 INV/DOM 分工：换成两个通用编辑器，候选数量与预算相同，但都不按明确 scope 读轨迹。
- 去掉组合：两个候选都探测，然后直接选证据更有利的那个，不再合并；两个提议保持互斥，而不是成为整体的一部分。

三项都有贡献，且贡献大小随基准变化。论文还做了组件级消融（表 6）：完整 harness 在 WorkBuddy 上平均 80.8；去掉 prompt 相关组件 79.3（-1.5），去掉 skills 75.5（-5.3），去掉 scripts 77.1（-3.7）。skills 对 Code/Web 影响最大（-3.6 / -6.9），scripts 对 Office 影响最大（-7.4）。每个消融版本仍然高于 base 72.4，但论文明确说这**不证明组件效果可加**。

### 8.4 改进层递归：没有执行对比，直接改会退化

这是全文最重要的一组分析。论文比较了“直接改进 base 执行 harness，但不使用参考执行、候选探测和改进库”与“使用库”的效果：

- 直接改：WorkBuddy Code 从 73.4 掉到 63.2，Web 从 69.9 掉到 65.0。
- 用 k=1 积累的库：恢复到 base 水平。
- 用 k=5 积累的库：在不再额外探测的情况下，Code/Web/Office 相对 base 分别 +0.9 / +4.4 / +5.1 分。

换句话说，**任务层探索越多，改进层得到的经验越多；这些经验本身就能让下一次改进更强，而不需要再跑一遍探测。** 这是“两层递归”真正的复利所在。

论文还做了两组复用分析：

- **跨基准迁移**：在 JobBench 上积累的库，用于 WorkBuddy 的单步改进，Code/Web/Office 分别 +0.6 / +0.5 / +2.9。
- **留一法复跑**：整个 stream 结束后，把每个任务自己的库条目去掉再复跑；WorkBuddy 77.5 → 79.4（+1.9），JobBench 36.0 → 37.7（+1.7）。论文明确说这是离线复用分析，不是在线增益估计；重复执行也可能贡献一部分差异。

库的内容也做了溯源：LAB 与 WB-office 约 22% 的修改文件能在库中找到来源，JobBench 是 47%；只有 2–10% 的修改文件保留了条目中至少一半的行，说明**改编多于整段复制**。skills 与 scripts 合计约占每个基准修改量的一半。

![消融与经验复用](images/fig08-ablation-transfer.png)

*图 8：左：库、scope 分工、组合三项消融的损失；右：直接改 harness 的退化，以及 k=1/k=5 库带来的恢复与增益。*

### 8.5 同一个模型既做执行器又做编辑器

默认编辑器是 Claude Opus 4.8，通常比两个执行器更强。为了排除“必须有一个更强的编辑器”这一解释，论文让同一个模型同时做执行器和编辑器，在 OpenCode、k=2 下测试了五个模型。

结果是：**五个模型在三个基准上全部提升。** Claude Opus 5 在 WorkBuddy / JobBench / LAB 上分别 +3.3 / +5.5 / +3.0；GLM-5 在 LAB 上 +13.7。论文的结论是：harness 改进不必依赖更强的编辑器。

这个实验支持“可行性”，但不支持“同模型在所有预算下都与强编辑器持平”。它只跑到 k=2，默认编辑器仍是最强配置；读的时候不要把“能跑通”扩展成“没有差距”。

### 8.6 跨模型迁移与工具可靠性

把一个为 Gemini 3.5 Flash 精调的 harness，不做任何适配，直接换执行器：

- GLM-5：Code 58.5 → 75.8（+17.3）。
- Gemini 3.7 Flash：Code +0.3，Office +6.4。
- Claude Opus 4.8：Code +2.6，Office +1.1。

三个执行器在两个域上都有提升，但幅度差异很大。论文的措辞很谨慎：adopted harness 可以跨模型迁移，收益随执行器与领域显著变化。

工具使用可靠性（表 7，Gemini 3.5 Flash + OpenCode，k=1）：

| 基准 | 工具调用数 | 工具错误率 |
|---|---|---|
| WorkBuddy | 20.0 → 17.8（-11.0%） | 0.8% → 0.5%（-37.5%） |
| JobBench | 27.4 → 32.8（+19.7%） | 14.4% → 9.1%（-36.8%） |
| LAB | 20.8 → 25.2（+21.2%） | 2.0% → 1.6%（-20.0%） |

三个基准的错误率都下降，但调用数并非都下降：WorkBuddy 变少，JobBench 与 LAB 变多。这说明提升来自“工具用得更可靠”，不一定是“工具用得更少”；有些任务需要更多次调用才能做对。

### 8.7 与生产 harness 的比较

论文还把 Harness² 与四个固定的生产 harness 比较：CodeBuddy、OpenCode、Codex、Claude Code。没有哪个固定 harness 在所有域都领先：Claude Code 在 Code 与 Office 最好，Codex 在 Web 最好。

从 OpenCode 出发、k=5 的 Harness²，在每个域都超过最强的固定替代：

- Code：+4.6
- Web：+5.8
- Office：+4.9

相对它自己的起点 OpenCode，增益是 +7.4 / +8.4 / +9.4。论文同时提醒：这个比较使用了额外的测试时算力，不是同等成本下的比较。

## 09 | 一个案例：43.1 到 77.8，改的不是知识而是流程

论文用 JobBench 的一个制片任务展示了完整链路。任务要求把档期、人员名单和预算文件对账，产出相互关联的交付物。基线得分 43.1。

看轨迹，失败不是“不懂业务”，而是两个流程问题：

1. 数字从未跨文件对账；
2. 产物写完后从未重新打开验证。

对应两个干预：

- **INV 过程护栏（C2，1,464 B）**：分析前先用 `scripts/inspect_inputs.py` 盘点所有输入文件；每个数字都要追溯到权威来源；结束前用 `scripts/verify_outputs.py` 重新打开每个产物。还写了一句很关键的话：“确认文件存在，不等于确认它正确。”
- **DOM 领域技能（C6，4,942 B）**：提供档期、场地、人力、预算文件的对账机制：文件冲突时的来源层级、已承诺支出与条件支出的区别、工时上限与休息规则、每个交付物的完整性检查。
- **工具说明（C4，645 B）**：处理 `$50`、`1,200` 这类数字格式；websearch 超时只重试一次，不要不断换措辞；不要搜索工作区里已有的事实。
- **脚本（C7，3,881 B）**：`inspect_inputs.py` 一次 dump 所有输入；`verify_outputs.py` 检查写出的文件；案例里还展示了检查 xlsx 公式“写入值”与“读者看到值”不一致的代码。

Composer 保留了全部四条编辑。重跑后，跨文件数字对上了，memo 缺失的章节补回来了，分数从 43.1 到 77.8，+34.7。

![JobBench 案例](images/fig09-case-study.png)

*图 9：JobBench 制片任务。基线失败在“不对账”和“不复查”；改进 harness 用护栏、技能、工具说明与脚本把这两件事变成可执行流程。*

论文附录还给了五个案例，规律很一致：

| 案例 | 基线问题 | 改了哪些组件 | 结果 |
|---|---|---|---|
| WorkBuddy Code | 工具调用被写成普通文本，回合结束什么都没执行 | C4 工具说明：禁止 pseudo-call | 60.0 → 100.0 |
| WorkBuddy Office | 聚合粒度错误，没有 channel 行匹配 key | C6 技能固定粒度与派生字段；C2 护栏要求输入只读、先清洗再聚合 | 23.6 → 100.0 |
| WorkBuddy Web | 页面状态在首次渲染时被冻结，后续交互失效 | C6 技能要求单一状态源并在每次变更时重算；C7 脚本检查离线可打开；C2 禁止网络依赖 | 64.0 → 100.0 |
| LAB 仲裁 | 修订痕迹留在 Word track-changes 层，转成文本后消失 | C6 技能要求用正文内的删除线/加粗保留标记；C2 护栏在 redline 任务加载该技能 | 44.4 → 94.5 |
| JobBench 社科 RA | 研究不断扩张填满预算，截止前文件还没写 | 八个组件全部改写：C8 插件在无产物时追加 watchdog 警告；C5 子智能体返回可引用表格；C3 持久领域记忆 | 72.0 → 100.0 |

这些案例传达的设计原则，比“某个 prompt 怎么写”更重要：

- **优先用按需组件，而不是 always-on prose。** 提示词里写得很清楚：always-on 文本每次运行都在上下文里，和模型自己的输出预算竞争；最昂贵的失败是“推理到预算耗尽，什么都没产出”。加 prose 会让这件事更可能发生，而不是更少。一个技能、脚本、子智能体或插件，成本更低、可复用性更好。
- **事实与流程要分开写。** 工作区里验证过的具体映射、单位、哪些条目没有对应项，应该写成事实；流程则写成可复用的操作。只写“如何找到映射”，把最难的一步留给 agent；直接写“在这个工作区里，A 文件的 role X 对应 B 文件的 position Y”，才真正消除难度。
- **交付物的形状属于请求，不属于 harness。** harness 改的是“怎么做”，不能改“交付什么形状”。任务指定的字段、列、sheet、章节、顺序，都是请求的一部分；额外加解释列、改表头、把推导写进产物，都是偏离。
- **一次成功的 write 不等于产物可用。** 必须重新打开、机械检查，而不是相信“写入成功”。

## 10 | 失败分析：递归也会把错误放大

论文没有只报好消息。图 14 把九个回退案例分成三类。这些案例比平均分更能说明方法的风险。

### 第一类：盲选器选错

- WorkBuddy Code：五个候选得分 95、85、85、80、55，选择器选了 55，理由是“完整、最朴素的实现”。重评后 96 → 55，-41。
- WorkBuddy Web：五个候选里四个 100，选择器选了第五个，理由是“完成了评审产物”；它只满足一条静态检查，100 → 70。
- LAB 税务：更窄的覆盖被选中，54 → 26；77 条标准里 57 条失败，其中 17 条是所有 stock run 都能通过的。

共同点：**选择器在“精确”和“覆盖”之间失衡。** 它看不到 harness，也看不到分数，只能根据交付物判断；当任务奖励覆盖度时，一个看起来更完整、更保守的答案可能反而更差。

### 第二类：错误前提被复制到所有候选

- WorkBuddy Code 缓存：编辑写“保留 key = name 的存储，不要‘修复’它”；但参考实现会把 key 转小写，12 条检查里有 6 条按小写查找。四个候选都继承这条规则，50 → 42。
- LAB 欠税通知：技能预先决定立场，“不要建议申报那笔 106,153 美元的额外金额”；评分标准恰恰奖励建议申报。83 → 81。
- LAB 缓存实现：编辑写“id() 作为 key 就够了，content keying 只是 bonus”；11 个测试里有 4 个需要等价 dict 才能命中缓存；技能自带的 checker 三次报告 PASS。75 → 64。

论文的总结很尖锐：**编辑器写的 checker 抓不到编辑器自己的假设；从它无法评分的 stock 轨迹里蒸馏出来的先验，会变成一条规则。** 这类错误的危险在于，它不是随机噪声，而是会被所有候选一致继承的系统性偏差。

### 第三类：执行与评测噪声

- WorkBuddy Web 粒子边界：31 → 24；问题是一张全有或全无的漏洞利用表，两次 stock run 也失败同一项；harness 没改到那一行。这是双峰标准上的采样波动。
- JobBench web administrators：44 → 10；三个 judge session 分别在 21、59、12 回合后没有返回判定，未解析的判定被记为失败；同样的 judge 崩溃也打中了三次 stock run。这不是 harness 的错。
- JobBench court clerks：16 → 8；PDF 表单填写技能加验证脚本，33/33 个值在六个订单里确认，但评分标准根本不读这些 PDF；132 步里有 85 步花在这件事上。编辑本身成功了，但对评分没有价值。

三类失败对应三条工程要求：

1. **选择器要显式平衡覆盖与精确**，不能只奖励“看起来完整”。
2. **探测要挑战共享假设**，不能让编辑器和它自己的 checker 形成闭环。
3. **重复执行、记录 evaluator 异常**，把“编辑效果”和“结果波动”分开；否则会把 judge 崩溃当成 harness 回退。

![三类失败模式](images/fig10-failure-modes.png)

*图 10：论文图 14 的九个回退案例归为选择、错误前提、执行/评测噪声三类。分数是回溯评估，pipeline 当时看不到。*

## 11 | 与已有工作的位置：它到底新在哪

论文用六个维度比较 harness 改进方法（表 4）：

| 维度 | 含义 |
|---|---|
| Object | 改进对象：prompt、workflow、memory、skills、harness，还是 harness + weights |
| Stage | 离线、在线，还是两者结合 |
| Label | 是否使用外部正确性监督（答案、分数、verifier） |
| Streaming | 是否按任务流单遍处理，不重放已完成任务 |
| Scaling | 是否有显式的测试时扩展研究 |
| Improver Update | 是否持久更新编辑器的参数、指令或关于“如何生成/评估修改”的经验 |

Harness² 在表 4 中的组合是：**Harness / Online / 无外部 label / Streaming / 有 Scaling / 有 Improver Update**。按表 4 的六列，这是唯一同时满足这组条件的条目。

把它和几个近邻对比：

- **DGM / HyperAgents**：DGM 用 benchmark 评估来进化 agent 代码；HyperAgents 把 task agent 与 meta agent 合并成一个可编辑程序，让 meta 层也能改自己。Harness² 不修改改进算法或模型权重，它让改进过程的**经验库**累积。两者都在回应“固定 meta 层是瓶颈”，但一个选择“让机制可编辑”，另一个选择“让经验可积累”，风险与工程复杂度不同。
- **Meta-Harness / AHE / DarwinX / HarnessCompass**：离线搜索 harness，用训练任务或验证反馈选最优。Harness² 不假设有训练集，而是在部署任务流上在线改进。
- **ReasoningBank**：在线、无标签、有 scaling，但只改记忆，不改 harness，也不更新改进器。
- **Harness Scaling**：在线、无标签、有 scaling，但每个任务独立修订，不跨任务保留状态，没有库，也没有改进器更新。
- **TTHE**：在线 harness 演化，按 batch 流式处理，但使用执行代理信号或公开测试，没有显式 scaling 研究，也不更新改进器。
- **Adaptive Auto-Harness**：在线、有延迟结果标签、有改进工作区，但没有显式 scaling 研究；它依赖任务完成后的结果，而 Harness² 用行为对比。
- **Continual Harness / HCL / HSI**：Continual Harness 与 HCL 在线改 harness，分别关注持续适应与保留；HSI 是离线的分层自改进框架，关注任务特定的可演化 harness。Harness² 的差异在于把“任务层对比改进”和“改进层库更新”放在一个 one-pass 部署流里，且不需要正确性标签。

论文对“新”的表述很克制：不在于 streaming、经验复用或改进器更新中的任何一项，而在于**把无标签的任务流改进、两层 harness 的更新、以及从任务层探索中学习这三件事组合起来**。

## 12 | 证据边界：哪些是结论，哪些是承诺

这篇论文的实验做得比较扎实，但它的主张有明确边界。读的时候建议把下面两栏分开：

| 已由实验支持 | 尚未建立 |
|---|---|
| 单步改进在 3 个基准 × 4 个配置上都有提升 | 交付物的正确性；行为对比不是验证 |
| 并行/串行递归在 k=1–5 内单调提升 | k 更大时仍单调，或存在普适最优预算 |
| 去掉库、scope 分工、组合都会掉分 | 每个组件的效果可加 |
| k=5 库能在不额外探测时带来增益；JobBench 库可迁移到 WorkBuddy | 任意领域、任意任务分布之间的迁移 |
| 同一模型做执行器与编辑器也能提升 | 同模型在所有预算下与强编辑器持平 |
| adopted harness 可跨模型迁移（WorkBuddy Code/Office） | 任意模型、任意基准的迁移 |
| 工具错误率下降；生产 harness 对比有增益 | 同等算力/成本下的严格优势 |
| 改进过程可以沉淀为可执行 harness + 经验 | 完全自修改；论文固定了权重、阶段指令与决策规则 |

![证据边界](images/fig11-evidence-boundary.png)

*图 11：把“已由实验支持”与“尚未建立”分开；把“库级学习”与“完全 RSI”分开。*

几条具体的口径提醒：

- **“无标签”不等于“无判断”。** 没有 ground-truth 标签，但编辑器、选择器、benchmark judge 都在做模型判断。JobBench 的 judge 是 Claude Opus 4.8，与默认编辑器是同一个模型，这值得在读分数时留意；LAB 的 judge 是 Claude Sonnet 4.6；WorkBuddy 的复合 verifier 也包含 LLM/VLM judge。论文没有声称这些判断无偏。
- **“最多 +11.5”是配置间的最大值，不是每个配置都如此。** 四个配置的增益分别是（WorkBuddy +5.1 / +3.0 / +11.5 / +10.9，JobBench +4.5 / +1.4 / +3.6 / +1.2，LAB +2.0 / +4.0 / +11.8 / +7.8）。论文报告的是三次运行的均值与标准差，没有报告显著性检验；小差距要谨慎。
- **LAB 的 11.8 是 Partial 通过率，不是任务成功率。** 它衡量逐条标准通过的比例，不等于“完成了 11.8% 更多的法律任务”。
- **Meta-Harness 有离线训练集优势，Harness² 有测试时算力优势。** 两者不是同等条件下的对照；论文用 Pareto 曲线缓解，但没有做严格的算力匹配。
- **留一法复跑是离线分析，不是在线适应。** 它允许访问前后任务的库条目，也可能受重复执行影响；论文自己写明了这一点。
- **“开放世界”目前是基准任务流的代理。** 任务仍然来自固定 benchmark，评分仍然由固定 judge 完成；真实部署里的分布漂移、对抗输入、安全边界都没有实验。
- **没有系统的回退率。** 论文给了九个回退案例和三类失败模式，但没有报告全部任务上的回退比例；不能把九个案例当成总体风险估计。
- **改进 harness 不是完全可编辑。** 模型权重、阶段指令、决策规则固定，只有库演化；这是有意的安全与可比性选择，但也意味着它不是“完全 RSI”。

如果只记一句：**这篇论文证明的是“无标签的任务流里，harness 改进过程可以被积累和复用”，不是“agent 可以无监督地把自己改对”。**

## 13 | 工程落地：把论文变成十二条检查项

如果你要在自己的 agent 系统里试这套方法，下面十二条比论文的公式更直接。

1. **先把 harness 文件化。** 把系统提示、护栏、记忆、技能、工具说明、脚本、子智能体、插件都做成可 diff 的文件；没有可执行边界，就没有候选 harness。
2. **明确可编辑面与不可编辑面。** 哪些文件能被改，哪些是运行时、评估器、任务数据、预算；把边界写进编辑器的工作区说明，避免“改到评测器”。
3. **区分执行 harness 与改进 harness。** 前者是产物，后者是“如何改产物”的流程与库；不要把两者混成一个不断自我修改的程序。
4. **每次改进先拿参考执行。** 没有参考轨迹，编辑就是猜测；论文的直接改实验显示，缺了参考与探测，Code 会从 73.4 掉到 63.2。
5. **按 INV / DOM 拆假设。** 一个候选只改“agent 怎么工作”，另一个只改“从业者知道什么”；混在一起，后续无法归因。
6. **在匹配条件下探测。** 同一任务、同一模型、同一环境；比较轨迹与交付物，不要只看最终分数。
7. **组合要选择性，允许 KEEP_BASE。** 每条编辑绑定一个轨迹时刻；没有证据的修改是成本，不是收益。
8. **机械校验 harness。** 技能必须有触发句并出现在 always-on 文本里；脚本必须随提案交付；always-on 文本不能有 Jinja 模板花括号；产物形状不能被 harness 改掉。
9. **库存可执行 harness，不库存 prose。** 每个库条目包含完整组件树 + EXPERIENCE.md（cue / lesson / evidence / confidence）；索引按需检索，不把整库塞进上下文。
10. **不要自动继承上一次 harness。** 从公共 H0 出发，选择性复用组件与经验；分布漂移时，自动继承会把噪声带进来。
11. **盲选交付物，隐藏 harness 来源。** 选择器只看任务、源材料和匿名产物；同时监控覆盖与精确，避免“完整但错误”的候选胜出。
12. **把失败当一等公民。** 记录选择决定、judge 崩溃、未交付 rollout、工具错误率、步数与 token；重复执行以区分编辑效果与结果波动；给 grader 泄漏加 guard。

还可以加一条成本纪律：**先小 k 跑通，再按任务难度分配预算。** 论文的 adaptive recursion 还是未来工作；目前 k 是预先指定的，k=5 的增益要拿额外算力换。

论文还把改进库的整理列为未来工作：合并重叠组件、修订过期经验、按当前任务与证据改进检索。库越大，这件事越重要；否则“经验”会变成新的上下文负担。

## 14 | 结论：三笔账

把这篇论文压缩成三笔账：

**任务账。** 单步 harness 改进在三个专业基准、四种配置上都有提升，最高 +11.5（WorkBuddy）、+4.5（JobBench）、+11.8（LAB Partial）；并行递归 k=5 再加 2.6–6.7。弱执行器受益更大，GLM-5 改完 harness 后可以在 WorkBuddy 上超过 Gemini 的原始 harness。

**元账。** 真正带来复利的不是某一次编辑，而是改进过程留下的库：去掉库，WorkBuddy 掉 3.1、JobBench 掉 1.8；k=5 的库能在不额外探测时继续带来 +0.9 / +4.4 / +5.1；JobBench 的库还能迁移到 WorkBuddy。改进层递归把“这次怎么改好的”变成了下一次的起点。

**证据账。** 这套方法没有 ground truth，靠的是行为对比与模型判断；它不证明交付物正确，也不证明任意领域可迁移。它证明的是一件更窄、但更重要的事：**在无标签的开放任务流里，harness 的改进过程本身可以被结构化、被执行、被存储、被复用。**

这篇论文最值得记住的，不是“agent 能改自己”这个听起来很刺激的说法，而是一个更工程化的拆分：**把被改进的产物，和关于如何改进的知识，分开。** 产物会过时，知识可以迁移；执行 harness 每次从 H0 开始，改进 harness 带着库继续走。这个拆分，可能比任何单个 prompt 技巧都更接近“可持续的自我改进”。

---

## 参考文献

1. Ruiyao Xu, Yanfei Chen, Zhongying CuiZhu, Bhavana Dalvi Mishra, Yifei Ming, Han Yu, Rujun Han, Chen-Yu Lee, Tomas Pfister. Harness²: Recursive Agent Harnessing for an Open World. arXiv:2610.14224, 2026.
2. Lilian Weng. Harness Engineering for Self-Improvement. Lil'Log, 2026.
3. Y. Duan, Y. Liu, Z. Tang, H. Chen, J. Zhou, et al. The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement. arXiv:2609.11873, 2026.
4. J. Zhang, S. Hu, C. Lu, R. Lange, J. Clune. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR, 2026. arXiv:2505.22954.
5. J. Zhang, B. Zhao, W. Yang, J. Foerster, J. Clune, M. Jiang, S. Devlin, T. Shavrina. HyperAgents. arXiv:2603.19461, 2026.
6. Y. Lee, R. S. Nair, Q. Zhang, K. Lee, O. Khattab, C. Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. COLM, 2026.
7. H. Lee, J. Xu, J. Seely, D. Lee, M. Zaharia, Y. Tang. Recursive Harness Self-Improvement. arXiv:2607.15524, 2026.
8. Y. Wang, H. Zhu, Z. Hu, Y. Yuan, Z. Chen, S. Senthil, H. Hajishirzi, Y. Tsvetkov, P. Dasigi, T. Xiao. Rethinking the Evaluation of Harness Evolution for Agents. COLM Workshop, 2026. arXiv:2607.12227.
9. J. Nie, Y. Zhang, J. Song, Q. Cai, D. Yu, Y. Guo, X. Tian, B. Han. TTHE: Test-Time Harness Evolution. arXiv:2607.08124, 2026.
10. J. Lin, S. Liu, C. Pan, L. Lin, S. Dou, Z. Xi, X. Huang, H. Yan, Z. Han, T. Gui, et al. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850, 2026.
11. S. Ouyang, J. Yan, I.-H. Hsu, Y. Chen, K. Jiang, Z. Wang, R. Han, L. T. Le, S. Daruki, X. Tang, et al. ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory. ICLR, 2026. arXiv:2509.25140.
12. Y. Huang, W. Wang, H. Bao, Y. Ma, X. Luo, Y. Nian, H. Zhuang, Z. Liu, Y. Zhao, X. Zhang. MemoHarness: Agent Harnesses that Learn from Experience. arXiv:2607.14159, 2026.
13. Z. Liu, Z. Shi, Y. Sang, B. He, M. Lin, T. Wei, D. Wang, B. Dumoulin, W. Jin, H. Lu. Adaptive Auto-Harness: Sustained Self-Improvement for Agentic System Deployment on Open-Ended Task Streams. arXiv:2606.01770, 2026.
14. S. Karten, J. Zhang, T. Upaa, Jr, R. Feng, W. Li, C. Shi, C. Jin, K. Vodrahalli. Continual Harness: Online Adaptation for Self-Improving Foundation Agents. arXiv:2605.09998, 2026.
15. B. Kang, J. Gu, J. Lv, W. Li, L. Wang, Y. Gao. Harness Continual Learning: Continual Adaptation beyond Model Parameters. arXiv:2608.19013, 2026.
16. T. Zhou. Hierarchical Self-Improvement: A Framework for Task-Specific Evolvable Agent Harnesses. arXiv:2608.08466, 2026.
17. S. Shao, K. Zhang, Q. Li, S. Wang, H. Wang, W. Jiao, Y. Lu, Y. Guo, W. Liu, W. Zhang. Harness-R1: Learning to Edit Executable Runtime Harnesses from Agent Failure Trajectories. arXiv:2608.02276, 2026.
18. G. Zhang, L. Lu, F. Xie, K. Zhu, J. Wang, Z. Xie, Z. Yu, Z. Liu, Z. Sun, Q. Li, et al. JIT-Agent: Scaling Harness Intelligence via Just-in-Time Harness Evolution. arXiv:2608.25593, 2026.
19. E. Zelikman, E. Lorch, L. Mackey, A. T. Kalai. Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. COLM, 2024. arXiv:2310.02304.
20. A. Madaan, N. Tandon, P. Gupta, S. Hallinan, L. Gao, S. Wiegreffe, U. Alon, N. Dziri, S. Prabhumoye, Y. Yang, et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
21. N. Shinn, F. Cassano, A. Gopinath, K. R. Narasimhan, S. Yao. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
22. S. Venkatraman, V. Jain, S. Mittal, V. Shah, J. Obando-Ceron, Y. Bengio, B. R. Bartoldson, B. Kailkhura, G. Lajoie, G. Berseth, N. Malkin, M. Jain. Recursive Self-Aggregation Unlocks Deep Thinking in Large Language Models. arXiv:2509.26626, 2025.
23. T. W. B. Team, S. Cai, S. Chen, X. Fei, Y. Mao, Z. Xu, Z. Lyu, Z. Shao, Y. Shi, S. Zhang, et al. Tencent WorkBuddy Bench: A Multi-Domain Coding-Agent Benchmark with Contamination-Resistant Task Construction. arXiv:2607.20911, 2026.
24. Y. Li, Y. Feng, Z. Xu, Z. Ma, et al. JobBench: Aligning Agent Work with Human Will. arXiv:2605.26329, 2026.
25. Harvey AI. Harvey LAB: The Legal Agent Benchmark. 2026. github.com/harveyai/harvey-labs.
26. Anthropic. Claude Opus 4.8 System Card. 2026.
27. Google DeepMind. Gemini 3.5 Flash Model Card. 2026.
28. A. Zeng, X. Lv, Z. Hou, Z. Du, Q. Zheng, B. Chen, D. Yin, C. Ge, C. Huang, C. Xie, et al. GLM-5: From Vibe Coding to Agentic Engineering. arXiv:2602.15763, 2026.
29. SST. OpenCode: An Open-Source AI Coding Agent for the Terminal. 2024. github.com/sst/opencode.
30. OpenAI. Codex CLI: Lightweight Coding Agent for the Terminal. 2025. github.com/openai/codex.
