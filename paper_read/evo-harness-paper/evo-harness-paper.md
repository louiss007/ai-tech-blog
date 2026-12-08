# 把一次执行编译成技能：Evo-Harness 在线 Harness 学习精读

同一个模型，权重不动，只改它外面的技能库，五个基准上的成功率可以同时上升。这里的关键不是“再让模型反思一下”，而是把每一次执行——尤其是失败的那一次——编译成一条可复用、可检索、可编辑的技能，并在后续任务开始前注入上下文。

这件事听起来像记忆系统，但论文的立场更具体：**经验复用是“召回过去的案例”，技能编译是“把案例变成指导未来的规则”。** 前者回答“上次遇到类似任务时发生了什么”，后者回答“下次遇到这类任务应该怎么做”。在开放任务流里，后者才是 agent 真正需要的东西。

Evo-Harness 来自 UIUC、Amazon、Penn State、Emory、AG2 AI 与 Northeastern 的合作，作者包括 Tianxin Wei、Zhan Shi、Minhua Lin、Bing He、Dakuo Wang、Jingrui He、Hanqing Lu 等 17 人。论文把问题形式化为 **online harness learning**：模型冻结，agent 通过持续更新一个结构化的外部 harness，在顺序任务流上变强。方法核心是 **context-to-harness skill compilation**：把嘈杂的单次执行上下文，蒸馏成通用技能与主题技能两层 harness。

如果只记一句话：**Evo-Harness 不是在改模型，而是在改模型每次执行前看到的那一小段“操作手册”；这份手册由失败经验编译而来，由进化器筛选、合并、改写，而不是把轨迹原样追加。**

![两种经验使用方式](images/fig01-compile-vs-retrieve.png)

*图 1：经验复用把过去案例当作检索库，遇到相似任务时召回；技能编译把执行上下文压成可执行的指导，遇到新任务时注入。前者是“看案例”，后者是“按手册行动”。*

## 00 | 论文速览：不是让模型变强，而是让技能库在线生长

| 项目 | 内容 |
|---|---|
| 题目 | Evo-Harness: Context-to-Harness Skill Compilation for Self-Evolving Agents |
| 作者 | Tianxin Wei、Zhan Shi、Minhua Lin、Bing He 等 17 人（完整名单见参考文献） |
| 机构 | UIUC；Amazon；Penn State；Emory；AG2 AI；Northeastern |
| 版本 | EMNLP 2026 主会；arXiv:2608.15071v1，2026-08-15；v2，2026-08-30；16 页 |
| 代码 | github.com/A-EVO-Lab/a-evolve/tree/release/evo-harness |
| 评测 | WebArena-Infinity、TerminalBench-2、SWE-bench Lite、CL-Bench、TAU-Bench |
| 默认求解器 / 进化器 | Claude Opus 4.6；消融另用 Opus 4.7、Opus 4.5、Kimi-K2.5、GPT-OSS |
| 技能选择器 | Claude Sonnet 4.5（所有实验统一） |
| Harness 形态 | Markdown 技能文件 + 轻量 YAML 元数据；通用技能最多 5 条，每个主题最多 5 条 |
| 核心主张 | 冻结 agent 在顺序任务流上，把单次执行上下文编译成两层技能 harness，可以持续提升后续任务的成功率 |

如果只记三句话：

- **现实中的 agent 拿到的不是干净训练集，而是一次性执行流。** 每个任务只有一次机会，轨迹里同时混着可迁移的教训和任务特有的噪声；把过去案例原样检索回来，往往不够。
- **Evo-Harness 把“反思”做成“编译”。** 失败执行先被反思成候选记忆，再由进化器以 ADD、MERGE、REVISE、SKIP 四种编辑写入 harness；产出的不是日志，而是通用跨任务模式与主题级操作程序两层指导。
- **五个基准上都有提升，但提升有条件。** TerminalBench-2 提升最大（+10.11）；反馈必须来自环境而非模型自判；强求解器更能用上技能，弱求解器甚至可能被技能拖累。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么“召回过去案例”在在线任务流里不够 |
| 第 2 章 | 冻结求解器 + 外部 harness 的形式化 |
| 第 3 章 | 一次失败如何被编译成一条技能 |
| 第 4 章 | 五个基准、五种模型、六个基线的实验设置 |
| 第 5 章 | 主结果：五个基准全部提升，TerminalBench-2 最大 |
| 第 6 章 | Harness 实际学到了什么：环境决定技能形态 |
| 第 7 章 | General 与 Topic 两层技能的分工 |
| 第 8 章 | 训练分流迁移、在线更新与求解器—进化器配对 |
| 第 9 章 | 反馈 grounding：自我判断为什么不如环境信号 |
| 第 10 章 | 为什么有效：编译而非检索，结构而非堆积 |
| 第 11 章 | 与 Reflexion、ACE、XSkill、Meta-Harness、Harness² 等工作的关系 |
| 第 12 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 13 章 | 工程落地清单：把在线技能编译搬到自己项目 |
| 第 14 章 | 结论：任务账、技能账、证据账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| +4.48 / +10.11 | 表 1 | CL-Bench / TerminalBench-2 相对 No-Evolve 的绝对提升 |
| +3.33 / +4.24 / +3.75 | 表 1 | SWE-bench Lite / τ-bench / WebArena-Infinity 的相对提升 |
| +5.18 / +3.44 | 表 1 计算 | 五基准平均相对 No-Evolve / 相对最强基线 XSkill |
| 34.02 / 67.00 | 表 1 | CL-Bench 与 SWE-bench Lite 的绝对成功率 |
| 33.70 / 30.28 | 表 3 | CL-Bench：Topic Only / General Only |
| 66.67 / 64.33 | 表 3 | SWE-bench Lite：General Only / Topic Only |
| 73.4 / 75.0 | 论文图 5 | 训练分流迁移 / 测试流在线更新（No-Evolve 68.8） |
| 76.0 / 75.3 | 论文图 6 | Opus 4.7：Cross / Same（No-Evolve 70.7） |
| 55.7 / 55.3 / 58.0 | 论文图 6 | Sonnet 4.5：Cross / Same / No-Evolve |
| 27.96 / 61.67 | 表 4 | Self-Generated 反馈，低于 No-Evolve |
| 34.02 / 67.00 | 表 4 | Standard 反馈 |
| 16 / 5+5 | 附录 F | 批大小 / 通用技能与每主题技能上限 |
| 约 10 万美元 | 附录 I | 全部实验的 API 成本 |

一个必须提前说明的术语问题：论文里的 “harness” 在这一篇里特指**外部技能库 + 选择/注入逻辑**，不是完整的代码运行时；论文把求解器参数冻结，harness 只由自然语言技能条目组成，工具接口和基础系统提示不是这篇的优化对象。另外，“online” 是**批级在线**：每 16 个任务更新一次，不是每做完一题就更新。后文会反复回到这两个口径。

## 01 | 问题：为什么“把上次的案例找回来”不够

先把背景摆清楚。一个 agent 可以写成 **Agent = Model + Harness**。模型提供推理能力，harness 提供运行时：什么进入上下文、能调用什么工具、工作如何拆分、哪些行为由代码强制执行。模型权重不变，只换 harness，同一个模型的表现就可能差很多。

围绕“从经验中学习”，已经有三条成熟路线：

- **反思**：Reflexion 一类方法让模型在任务内或任务后批评自己，把批评写回上下文。
- **记忆**：MemoryBank、A-MEM、Mem0 一类方法维护长期观察历史，按需检索。
- **技能**：Voyager、AutoManual、Trace2Skill、XSkill 一类方法把经验整理成可复用的技能或操作手册。

这些方法大多默认一个前提：**经验可以离线积累，模式可以反复挖掘。** 先跑一堆任务，把轨迹存下来，离线分析、聚类、提炼，再把提炼出的知识部署到下一批任务。这个前提在训练环境里成立，在真实部署里经常不成立。

论文把真实部署的约束拆成三条：

**第一，任务是一次性的。** agent 在真实环境里不断遇到新任务，每个任务通常只有一次执行机会。它不能“先跑一百遍，再总结”，只能在执行完之后，从这一次执行里学到点什么。

**第二，上下文是嘈杂的。** 一次执行会产生指令、动作轨迹、观察、工具输出、结果、反馈。里面有真正可迁移的教训，也有大量任务特有的细节、部分失败、偶发的工具痕迹。把整条轨迹原样存进记忆，下一次检索回来的可能是一堆与当前任务无关的噪声。

**第三，已有工作很少在复杂真实任务上系统验证，也很少拆开“到底是什么在起作用”。** 论文的措辞很直接：prior works rarely validate their effectiveness on complex real-world tasks or isolate the underlying drivers of improvement。

这三点合起来，指向一个和“经验复用”不同的动作：**不是把过去的案例找回来，而是把这一次执行编译成指导未来的规则。** 论文用一张对比图说明了这一点（本文重绘为图 1）：左边是 case bank，过滤、检索、套用到相似任务；右边是 skill harness，把上下文编译成指导，再注入新任务。

![离线学习与在线任务流](images/fig02-offline-vs-online.png)

*图 2：离线方法先收集大量执行、离线挖掘模式、再部署；真实在线流里，任务一个接一个到来，每个任务只给一次执行机会；Evo-Harness 在流上把每次执行编译进 harness，让 H1 逐步长成 H2、H3、H4。*

论文把这种设定命名为 **online harness learning**：

> 一个冻结的 agent，在一个顺序任务流上，通过持续更新一个结构化的外部 harness 来改进；改进的对象不是模型参数，而是模型每次执行前看到的外部指导。

这个定义有两个关键词。**冻结**：求解器参数不动，排除“模型自己变强”的解释。**结构化**：harness 不是一堆自由文本日志，而是一组有触发条件、有作用范围、有预算上限的指导条目。

## 02 | 形式化：冻结的求解器，生长的 Harness

论文的形式化很朴素，但每个符号都对应一个工程选择。

任务流被组织成批次 `{B_1, ..., B_K}`，其中 `B_i = {x_{i,1}, ..., x_{i,m_i}}`。在批次 `B_i` 开始前，agent 有一个当前 harness：

`H_i = {h_{i,1}, ..., h_{i,n_i}}`

`H_i` 是一个结构化的指导条目集合，位于冻结求解器之外。它不是原始轨迹存储，而是从既往执行中蒸馏出来的紧凑指导；它通过“选择 + 注入”影响后续行为。

对每个任务 `x_{i,j}`，agent 先选一个不超过预算 `b` 的条目子集：

`S_{i,j} = Select(x_{i,j}, H_i; b)`，`|S_{i,j}| <= b`

然后把选中的指导注入任务：

`x~_{i,j} = Inject(x_{i,j}, S_{i,j})`

冻结求解器 `A` 执行：

`(tau_{i,j}, y_{i,j}, f_{i,j}) = A(x~_{i,j})`

其中 `tau` 是动作轨迹，`y` 是结果，`f` 是可用反馈（验证器结果、单元测试输出、工具诊断、judge 反馈等）。一次执行的上下文是：

`c_{i,j} = (x_{i,j}, tau_{i,j}, y_{i,j}, f_{i,j})`

在线 harness 学习的目标，就是从这些上下文把 `H_i` 更新成 `H_{i+1}`，同时保持求解器参数不变。

这里有四个设计选择值得展开：

**第一，harness 是外部的。** 它不写进权重，也不改系统提示的固定部分；它是一个独立的、可读、可编辑、可迁移的文件集合。论文用 Markdown + YAML 存储技能，每条包含触发条件、简短规则或程序、可选证据、作用范围。这个选择牺牲了“端到端可微”，换来了可解释性和可审计性。

**第二，harness 是紧凑的。** 它不存整条轨迹，只存蒸馏后的指导。附录 F 给了两个硬上限：通用技能最多 5 条，每个主题最多 5 条。上限的作用不是省 token，而是逼进化器合并重叠、删掉过于具体的记录。没有上限，技能库会退化成日志堆。

**第三，注入是选择性的。** 每个任务只注入一个子集，由选择器按任务相关性挑。论文在所有实验里统一用 Claude Sonnet 4.5 做选择器。这意味着系统里其实有三个模型角色：求解器、进化器、选择器；只有求解器是“冻结”的，另外两个也在消耗算力。

**第四，更新是批级的。** 进化器在看完一个批次的所有执行后才更新 harness。这样它才能跨任务比较，提炼“通用模式”；如果每做完一题就更新，它只能看到单任务，退化成主题级更新。论文明确说，`|B_i| = 1` 时，整个形式化退化为 task-type updating。主实验的批大小是 16。

![Evo-Harness 循环](images/fig03-evo-loop.png)

*图 3：求解器用当前 harness 解一个任务批次；每次执行产生上下文；反思把上下文变成候选记忆；进化器对比候选记忆与当前 harness，分别编译主题程序与跨任务模式，再应用编辑得到下一版 harness。*

## 03 | 编译：从一次失败到一条技能

这一节是全文的方法核心。论文把“上下文到 harness”拆成两个阶段：**执行反思**（execution reflection）与 **harness 进化**（harness evolution）。前者从单次执行里抽取学习信号，后者把信号整合进 harness。

### 3.1 执行反思：只在失败时反思

对每个执行上下文 `c_{i,j}`，求解器只在执行失败或收到负反馈时，产出一条候选记忆：

`r_{i,j} = Reflect(c_{i,j})`

为什么只反思失败？论文的理由是：失败暴露了求解器当前的能力边界——错误的假设、遗漏的约束、无效的工具使用、薄弱的验证、失败的恢复。这些信号对 harness 改进最直接；成功执行里往往混着任务特有的细节，容易把噪声写进技能库。

反思阶段看到的是任务侧的全部上下文：指令、轨迹、观察、工具输出、结果、反馈。它**不与当前 harness 对比**，所以它的输出不是最终更新，而是一个“失败 grounded”的候选信号。

每条候选记忆是一个四元组：

`r = (lesson, trigger, evidence, scope_hint)`

- `lesson`：这次失败教会我们什么；
- `trigger`：什么情况下应该召回这条技能；
- `evidence`：它来自哪次执行、哪个验证信号；
- `scope_hint`：它更像跨任务模式，还是某个主题下的局部程序。

这个四元组的设计很关键。它把“一条经验”拆成了“内容、适用条件、证据、作用范围”四个面。没有 `trigger`，技能无法被正确检索；没有 `evidence`，技能无法被审计；没有 `scope_hint`，技能会在通用与局部之间摇摆。

### 3.2 Harness 进化：四种编辑，两层技能

一个批次结束后，候选记忆组成 `R_i = {r_{i,j}}`。进化器同时拿到候选记忆和当前 harness：

`O_i = Evolver(H_i, R_i)`

`O_i` 是一组 harness 编辑。对每条候选，进化器在四种动作里选一个：

`o ∈ {ADD, MERGE, REVISE, SKIP}`

- **ADD**：新增一条技能；
- **MERGE**：与已有技能合并，去重、补全；
- **REVISE**：改写已有技能，修正错误或收窄范围；
- **SKIP**：丢弃噪声、过于具体、或对未见任务没有帮助的候选。

然后应用编辑：

`H_{i+1} = ApplyEdits(H_i, O_i)`

论文特别强调：**候选记忆不是直接追加的。** 这正是 harness 与 memory store 的区别。记忆系统可以“写完就存”，harness 必须“编译后再写”；编译过程包含过滤、合并、改写、提升，产出的条目要能影响未来的规划、行动、验证和恢复。

进化器同时做两条编译路径：

- `CompileTaskType`：保留局部化的操作程序，面向重复出现的任务格式、接口或领域；
- `CompileCrossTask`：跨任务比较候选记忆，提炼共享的操作结构。

这就产生了 harness 的两层：

| 层级 | 内容 | 适合什么 | 例子 |
|---|---|---|---|
| 通用技能（general） | 跨任务模式 | 多个任务共享的规划、验证、恢复、工具使用纪律 | “提交前先读完整失败断言” |
| 主题技能（topic） | 任务类型程序 | 某个格式、接口、领域的局部操作知识 | “WebArena 的自动标签：创建与禁用是两个独立操作” |

论文强调，这两层**不是预先给每个执行打的标签**，而是进化器在过滤、比较、整合候选记忆时涌现出来的。这个说法很重要：它把“通用/局部”从人工分类变成了编译器的输出。但从工程角度看，它也意味着两层的边界依赖进化器的判断，缺少形式化约束。

![一次编译的解剖](images/fig04-compilation-anatomy.png)

*图 4：一次编译的解剖。左侧是候选记忆四元组；中间是进化器的四种编辑；右侧是两层 harness 与预算上限。编译的目标不是保存轨迹，而是产出可检索、可编辑、有作用域的指导。*

### 3.3 算法与提示词

Algorithm 1 把整个循环写得很清楚：

```text
Input: task batches {B1..BK}, frozen solver A, initial harness H1
for i = 1..K:
    Ri = empty
    for each task x_ij in Bi:
        S_ij = Select(x_ij, Hi; b)
        x~_ij = Inject(x_ij, S_ij)
        (tau_ij, y_ij, f_ij) = A(x~_ij)
        c_ij = (x_ij, tau_ij, y_ij, f_ij)
        r_ij = Reflect(c_ij)
        Ri = Ri ∪ {r_ij}
    O_type = CompileTaskType(Hi, Ri)
    O_cross = CompileCrossTask(Hi, Ri)
    Oi = O_type ∪ O_cross
    H_{i+1} = ApplyEdits(Hi, Oi)
Output: evolved harness H_{K+1}, task results
```

论文附录 E 给了三段压缩后的提示词，正好对应三个角色：

| 角色 | 输入 | 关键指令 |
|---|---|---|
| 求解器侧提议（Proposal） | 评测结果、验证器细节或 rubric 反馈、轨迹信号、压缩轨迹、相关已有技能 | 分析执行；对每个问题指出具体缺失的动作/命令/工具调用/导航步骤/领域规则；提出可复用技能；选择 broad topic；决定 NEW / ENHANCE / NONE；写触发式描述；给短要点；**激进过滤**通用建议、基础工具用法、任务复现 |
| 进化器侧策展（Curator） | 主题、当前技能库、预算、本批提议 | 对每条提议选 ACCEPT / MERGE / SKIP；优先合并而非重复；遵守预算；要求清晰触发条件；内容短而可行动；用“对多个未见任务是否有用”做泛化测试 |
| 通用技能策展（General Curator） | 跨任务提议 | 只在模式跨多个上下文出现时才创建/更新通用技能；避免上下文特定引用；编码能指导规划、验证、恢复、工具使用的程序 |

这三段提示词透露了一个重要设计：**“编译”不是一次 LLM 调用，而是两个角色的分工。** 求解器侧负责“从自己的失败里提出假设”，进化器侧负责“站在全局视角审查假设”。前者有第一手上下文，后者有全局库；两者分开，比让一个模型既反思又审查更不容易自洽地犯错。

### 3.4 编译器的隐喻与它的边界

论文用“compilation”这个词，是有意为之。一次执行上下文像源程序，候选记忆像中间表示，harness 编辑像目标代码；反思是前端，进化器是优化器/链接器，选择器是运行时加载器。

这个隐喻帮助理解方法，但也暴露了边界：**真正的编译器有类型系统、有语义检查、有可执行目标；Evo-Harness 的“编译”只有自然语言规则和预算约束，没有正确性保证。** 一条技能写得再漂亮，也可能在下一个任务上误导求解器。论文用“选择 + 注入预算 + 进化器审查”来降低这个风险，但没有形式化验证。

## 04 | 实验设置：五个基准、五种模型、六个基线

论文在五个差异很大的真实基准上评估：

| 基准 | 任务数 | 领域 | 评测信号 |
|---|---|---|---|
| WebArena-Infinity | 80 | Web 导航 | 状态验证器 |
| TerminalBench-2 | 89 | CLI / 脚本 | Docker 验证器 |
| SWE-bench Lite | 300 | 软件工程 | 单元测试 |
| CL-Bench | 1899 | 自适应推理 | Rubric judge |
| TAU-Bench | 165 | 工具使用 | 状态验证器 |

五个基准合计 2533 个任务，覆盖了 Web、命令行、代码仓库、推理、工具调用五类能力，评测信号也从程序化状态检查到单元测试再到 rubric judge，梯度很全。

几个基准的细节：WebArena-Infinity 的 80 题来自 email-centered “superhuman-general” 设置，要求创建标签、改设置、用邮件过滤器、协调日历/邮件等状态化操作；TerminalBench-2 的 89 题覆盖软件工程、数据处理、科学计算、安全、系统管理等 CLI 场景，最终由 Docker 内的可执行验证器判定；SWE-bench Lite 的 300 题来自 12 个 Python 仓库，补丁由仓库测试判定；CL-Bench 的 1899 题分 DKR/EDS/PTE/RSA 四类，用 rubric 评分；TAU-Bench 的 165 题覆盖航空与零售客服，检查最终数据库状态。

**模型设置。** 默认求解器和进化器都是 Claude Opus 4.6。模型消融另用 Opus 4.7、Opus 4.5、Kimi-K2.5、GPT-OSS。技能选择器在所有实验里统一用 Claude Sonnet 4.5。这个“三模型”配置是理解结果的关键：求解器冻结，但进化器和选择器不是。

**基线设置。** 论文对比了五类代表性方法（六个配置）：

- **AWM**（Agent Workflow Memory）：复用 agent 的工作记忆；
- **Dynamic Cheatsheet**（DC-Cu、DC-RS）：维护自适应外部 cheat sheet，两个变体；
- **Evo-Memory**：从执行中进化可复用记忆；
- **ACE**：优化 agent 上下文；
- **XSkill**：把经验与技能分开，做持续复用。

这些基线覆盖了 experience、memory、skill 三条线。论文说它们在“同一任务切分与评测协议”下重跑，但正文没有给出每个基线的实现细节和预算匹配，这一点后文会作为证据边界讨论。

**实现细节。** Harness 存成 Markdown 技能文件 + 轻量 YAML 元数据；每条包含触发条件、简短规则、可选证据、作用范围。批大小 16；通用技能最多 5 条，每个主题最多 5 条。性能取三次运行平均，任务打乱用固定种子 42。单个基准配置通常 16 个并行 worker，一次完整运行约 2–8 小时；全部实验的 API 成本约 10 万美元。

## 05 | 主结果：五个基准全部提升，TerminalBench-2 最大

先看主表。默认求解器是 Claude Opus 4.6，分数是成功率（%），越高越好：

| 方法 | CL-Bench | Terminal-2 | SWE-Lite | τ-bench | WebArena |
|---|---|---|---|---|---|
| No Evolve | 29.54 | 62.92 | 63.67 | 72.73 | 72.50 |
| AWM | 28.91 | 62.92 | 62.67 | 70.91 | 70.00 |
| DC-Cu | 29.23 | 60.67 | 63.00 | 72.12 | 71.25 |
| DC-RS | 29.07 | 61.80 | 61.67 | 70.91 | 70.00 |
| Evo-Memory | 29.38 | 64.04 | 64.00 | 72.12 | 72.50 |
| ACE | 29.70 | 61.80 | 63.67 | 72.73 | 71.25 |
| XSkill | 31.44 | 66.29 | 64.67 | 73.94 | 73.75 |
| Evo-Harness | 34.02 | 73.03 | 67.00 | 76.97 | 76.25 |

Terminal-2 = TerminalBench-2；SWE-Lite = SWE-bench Lite；WebArena = WebArena-Infinity。

Evo-Harness 在五个基准上都是第一。相对 No-Evolve 的提升是：

| 基准 | No-Evolve | Evo-Harness | 提升 | 约合任务数 |
|---|---|---|---|---|
| CL-Bench | 29.54 | 34.02 | +4.48 | 约 85 / 1899 |
| TerminalBench-2 | 62.92 | 73.03 | +10.11 | 约 9 / 89 |
| SWE-bench Lite | 63.67 | 67.00 | +3.33 | 约 10 / 300 |
| τ-bench | 72.73 | 76.97 | +4.24 | 约 7 / 165 |
| WebArena-Infinity | 72.50 | 76.25 | +3.75 | 约 3 / 80 |

五基准平均从 60.27 升到 65.45，平均 +5.18；相对最强基线 XSkill 的平均 62.02，平均 +3.44。

这张表有三个读法：

**第一，TerminalBench-2 的提升最大，也最符合“可复用程序结构”的假设。** 命令行任务需要检查文件、执行命令、解释错误、从失败操作里恢复；这些动作有清晰的程序结构，容易被编译成技能。论文的判断是：当任务暴露可复用的操作结构时，harness 进化最有用。

**第二，最强基线 XSkill 也被全面超过，但差距不是碾压。** 五个基准上，Evo-Harness 相对 XSkill 的领先是 +2.58（CL）、+6.74（Terminal）、+2.33（SWE）、+3.03（τ）、+2.50（WebArena）。Terminal 的领先最大，其余在 2–3 分区间。

**第三，有些基线低于 No-Evolve。** AWM 在五个基准里有四个低于 No-Evolve、一个持平；DC-RS 在五个基准上都低于 No-Evolve；ACE 在 Terminal 和 WebArena 上低于 No-Evolve。论文的解读是：外部经验复用不是自动有益的，检索到或进化出的指导可能噪声大、过于具体、或与求解器不匹配。这个观察很重要——它说明“加记忆”本身不是答案，**怎么编译、怎么选择、怎么注入**才是。

![主结果](images/fig05-main-results.png)

*图 5：五个基准上的 No-Evolve、最强基线 XSkill 与 Evo-Harness。Evo-Harness 全部第一；TerminalBench-2 的领先最大，WebArena 与 SWE 的绝对差距较小。*

### 5.1 类别与模型泛化：程序性任务最稳，探索性任务最不稳

论文在 CL-Bench 上做了类别级分析。CL-Bench 分四类：DKR（领域知识推理）、EDS（经验发现与模拟）、PTE（程序性任务执行）、RSA（规则系统应用）。五种模型的总体提升是：

表 2 的分数四舍五入到一位小数，与表 1 的 29.54 / 34.02 是同一结果。

| 模型 | No-Evolve | Evo-Harness | 总分提升 |
|---|---|---|---|
| Opus 4.7 | 30.8 | 34.5 | +3.7 |
| Opus 4.6 | 29.5 | 34.0 | +4.5 |
| Opus 4.5 | 27.3 | 31.1 | +3.8 |
| Kimi-K2.5 | 22.9 | 23.9 | +1.1 |
| GPT-OSS | 16.6 | 17.5 | +0.8 |

类别级增量更能说明问题：

| 模型 | DKR | EDS | PTE | RSA | 总分 |
|---|---|---|---|---|---|
| Opus 4.7 | +1.7 | +0.5 | +7.2 | +3.7 | +3.7 |
| Opus 4.6 | +4.2 | -2.5 | +9.8 | +3.5 | +4.5 |
| Opus 4.5 | +1.2 | +1.0 | +9.8 | +3.0 | +3.8 |
| Kimi-K2.5 | +0.3 | +1.0 | +4.2 | -0.7 | +1.1 |
| GPT-OSS | +0.3 | -1.0 | +0.8 | +2.1 | +0.8 |

两个规律：

**PTE 最稳。** 五个模型在程序性任务执行上全部提升；Opus 4.6 和 Opus 4.5 都拿到 +9.8。这和 TerminalBench-2 的结果一致：任务越有可复用的操作结构，技能越容易起作用。

**EDS 最不稳。** Opus 4.6 在 EDS 上 -2.5，GPT-OSS -1.0。论文的解释是：探索性任务对过于具体的指导更敏感；当任务需要试错、发现、模拟时，一条从旧任务编译来的“操作程序”可能反而限制了探索。

模型维度上，**强模型受益更大**：Opus 4.7/4.6/4.5 分别 +3.7/+4.5/+3.8；Kimi-K2.5 和 GPT-OSS 只有 +1.1/+0.8。论文的解释是：更强的求解器更能理解、遵循、迁移进化出的指导。这个解释合理，但也留下一个混淆：模型家族、指令遵循能力、上下文长度都在一起变化，不能把差异全部归因于“能力”。

![模型泛化](images/fig06-model-generality.png)

*图 6：左：CL-Bench 总分提升，强 Claude 模型明显高于开源模型；右：Opus 4.6 的类别增量，PTE +9.8，EDS -2.5。*

## 06 | Harness 学到了什么：环境决定技能形态

论文分析了进化出的技能在五个基准上的分布。论文 Figure 4 是一张 100% 堆叠条形图，按五类技能统计：

- **Workflow / procedure**：工作流与操作程序；
- **Tool / API operation**：工具/API 操作；
- **Verification / recovery**：验证与恢复；
- **Domain / data reasoning**：领域/数据推理；
- **Output / constraints**：输出与约束处理。

五个基准的分布很不一样：

| 基准 | 主要技能形态 | 近似占比 |
|---|---|---|
| WebArena-Infinity | 工作流/操作程序 | 约 100% |
| TerminalBench-2 | 验证/恢复 | 约 80%；工作流约 20% |
| SWE-bench Lite | 工作流/操作程序 | 约 91%；验证 4%；输出约束 5% |
| τ-bench | 工具/API 操作 | 约 60%；领域/数据推理约 40% |
| CL-Bench | 输出/约束 + 领域/数据推理 | 约 47% + 38%；验证 9%；工作流 5% |

这张图想说的不是“技能有五种类型”，而是：**harness 会适应环境。** WebArena 的任务是状态化 UI 操作，学到的几乎全是“先点哪里、再确认什么”的工作流；TerminalBench 的任务是可执行反馈循环，学到的以“失败后怎么缩小问题、怎么重建”的恢复程序为主；τ-bench 是客服工具调用，学到的以“选哪个工具、按什么状态改”的 API 操作为主；CL-Bench 是异构推理，学到的更分散，输出约束和领域推理占大头。

![技能分布](images/fig07-skill-taxonomy.png)

*图 7：五个基准的进化技能分布。WebArena 几乎全是工作流；TerminalBench 以验证/恢复为主；SWE 以工作流为主；τ-bench 以工具/API 为主；CL-Bench 更分散。*

论文附录 B 给了五个具体案例，能看出“技能”到底长什么样：

| 基准 / 任务 | 基线失败信号 | 进化后学到的技能 |
|---|---|---|
| WebArena `task_h10` | 轨迹声称两个子目标都完成，但验证器发现 “Support Ticket” 仍启用 | 关闭已有自动标签要“切换”而不是“删除”；创建与禁用是两个独立操作，要分别验证 |
| WebArena `task_h65` | 收件人名字对，但域名错（acme.com 而非 acmecorp.com） | 从权威角色来源取联系人，保留精确邮箱地址，不要推断或规范化域名 |
| TerminalBench `adaptive-rejection-sampler` | 反复重跑同一条 R 测试命令，正式测试失败 | 反复相似失败后停下来，缩小案例、构造最小复现、再逐步加回复杂度 |
| SWE-bench `django__django-11133` | 源码搜索后超时，测试尝试失败 | 先读完整失败断言，匹配精确期望行为，提交前跑针对性测试 |
| TAU-Bench `retail_task_5` | 数据库验证失败，疑似部分执行或工具选错 | 枚举每一个请求操作，按订单状态选工具，确认响应覆盖完整列表 |

这些技能的共同点：**它们不是“更聪明的推理”，而是“更具体的操作纪律”。** “创建和禁用是两个操作”“保留精确邮箱”“先读完整失败断言”“枚举所有请求操作”——这些都是可以从一次失败里提炼、又能在后续任务里复用的局部规则。

论文还给了“哪些任务更容易被改进”的分类（附录 C 的表 6）与支持统计（附录 D 的 Figure 7）：

- WebArena：设置状态类任务占 fail-to-pass 案例的 24%；相关 UI 技能出现在 72% 的改进运行里；身份 grounding 失败占 32%。
- TerminalBench：可执行反馈与恢复模式占 fail-to-pass 案例的 100%。
- SWE-bench：Django 与 Sympy 两个仓库占 fail-to-pass 案例的 66.7%。
- TAU-Bench：零售工作流占 85.2%；“完整工具执行”技能出现在 100% 的改进运行里。
- CL-Bench：规则应用、程序性任务、领域知识三类占主导。

论文明确提醒：这些百分比是描述性的，不是单技能因果消融；一次改进可能同时注入了多条技能，有些基准也没有在每条结果里记录注入了哪些技能。所以它们只能说明“哪类任务容易 turnaround”，不能说明“某条技能一定修好了某个任务”。

![五个案例](images/fig08-cases.png)

*图 8：五个代表性案例。左边是基线失败信号，右边是进化后学到的技能；技能的内容是操作纪律，不是泛泛的“要更仔细”。*

## 07 | 消融：General 与 Topic 的分工

论文在 CL-Bench 和 SWE-bench Lite 上做了三组消融：

- **No Propose**：去掉求解器侧的候选记忆提议；
- **General Only**：只保留跨任务通用技能；
- **Topic Only**：只保留主题级局部技能。

结果如下：

| 方法 | CL-Bench | SWE-bench Lite |
|---|---|---|
| No Evolve | 29.54 | 63.67 |
| No Propose | 33.28 | 65.33 |
| General Only | 30.28 | 66.67 |
| Topic Only | 33.70 | 64.33 |
| Evo-Harness | 34.02 | 67.00 |

这张表是全文最干净的一组“结构证据”：

**第一，两层都需要。** 完整方法在两个基准上都最好；去掉任何一层都会掉分。这不是“通用技能更好”或“主题技能更好”的单一结论，而是“两层组合更好”。

**第二，哪个层更重要，取决于任务异质性。** 在 CL-Bench 上，Topic Only 33.70，接近完整的 34.02；General Only 只有 30.28。CL-Bench 的任务类型高度异质，局部化的主题程序更有用。在 SWE-bench Lite 上，General Only 66.67，接近完整的 67.00；Topic Only 只有 64.33。SWE 的任务是仓库级调试，通用的调试、验证、仓库检查程序更有用。

**第三，提议与编译是互补的。** No Propose 在两个基准上都高于 No Evolve（33.28/65.33），说明即使没有求解器侧的候选提议，进化器也能从执行上下文里榨出一些信号；但它仍低于完整方法，说明“求解器先提出假设、进化器再审查”这套分工确实有额外价值。

![消融](images/fig09-ablation.png)

*图 9：相对 No-Evolve 的增益。CL-Bench 上 Topic Only 接近完整方法，SWE-bench Lite 上 General Only 接近完整方法；两层组合在两个基准上都最好。*

这组消融对工程实践的直接启示是：**不要只做一种粒度的技能库。** 只做通用技能，会在异构任务上丢掉局部操作知识；只做主题技能，会在仓库级/长程任务上丢掉跨任务的调试纪律。两层都保留，让进化器决定每条经验放哪一层，是更稳的设计。

## 08 | 迁移与配对：在线更新最好，但不是所有模型都能用

论文用 SWE-bench Lite 做了两组“谁能用上技能”的实验。

### 8.1 训练分流迁移 vs 在线更新

第一组比较三种设置：

- **No-Evolve**：不更新 harness；
- **Train-Split Transfer**：用 Claude Sonnet 4.5 在训练分流上进化技能，再用 Opus 4.7 在测试分流上评估；
- **Online-Updated**：在测试任务流上直接更新 harness。

| 设置 | SWE-bench Lite |
|---|---|
| No-Evolve | 68.8 |
| Train-Split Transfer | 73.4 |
| Online-Updated | 75.0 |

三个数字说明两件事：

**技能可以跨任务、跨模型迁移。** Sonnet 4.5 在训练分流上进化出的技能，拿到 Opus 4.7 的测试分流上，仍然把 68.8 提到 73.4（+4.6）。这说明技能不是“某个模型的私有 prompt”，而是可读、可迁移的外部工件。

**在线更新更好。** 在测试流上直接更新，比冻结的训练分流技能再高 1.6 分（75.0 对 73.4）。论文的解释是：在线更新能适配测试流的局部分布和失败模式；训练分流的技能再通用，也不如“边做边改”贴得近。

这组数字也带回一个口径问题：表 1 的 SWE-bench Lite 是 63.67 → 67.00（Opus 4.6），论文 Figure 5 的 No-Evolve 是 68.8（Opus 4.7）。两组数字不是同一套模型/切分，不能直接相减。后文证据边界会再提醒。

### 8.2 求解器—进化器配对：同模型不一定最好

第二组比较两种求解器（Opus 4.7、Sonnet 4.5）和两种进化器配置：

- **Same**：求解器与进化器是同一个模型；
- **Cross**：求解器与进化器是不同模型。

| 求解器 | No-Evolve | Same | Cross |
|---|---|---|---|
| Opus 4.7 | 70.7 | 75.3 | 76.0 |
| Sonnet 4.5 | 58.0 | 55.3 | 55.7 |

结果很有意思：

**对强求解器，Cross 略好于 Same。** Opus 4.7 用 Sonnet 4.5 做进化器，76.0，比 Same 的 75.3 高 0.7；两者都明显高于 No-Evolve 的 70.7。论文的解释是：不同的进化器可以产出仍然有用、甚至更有用的指导，前提是下游求解器有能力解释和应用它。

**对弱求解器，两种进化都伤害了性能。** Sonnet 4.5 做求解器时，Same 55.3、Cross 55.7，都低于 No-Evolve 的 58.0。也就是说，Sonnet 进化出的技能能帮 Opus，却不一定能帮 Sonnet 自己。

这个对比是全文最重要的边界之一：**harness 进化的收益，不只取决于技能工件，还取决于求解器的能力。** 如果求解器不能可靠地遵循、上下文化、适配指导，进化可能反而添乱。论文的措辞是：harness transfer depends not only on the skill artifact but also on the base solver's capability。

![迁移与配对](images/fig10-transfer-pairing.png)

*图 10：左：训练分流迁移 73.4，在线更新 75.0，均高于 No-Evolve 68.8；右：Opus 4.7 上 Cross 略高于 Same，但 Sonnet 4.5 上两种进化都低于 No-Evolve。*

这也解释了为什么“同一模型自改”不是默认最优：进化器需要站在比求解器更高的位置看问题；如果两者一样弱，进化器产出的指导可能既不够好，也不够被理解。实际系统里，**求解器可以冻结，但进化器未必要和求解器同模型**；当然，前提是求解器足够强，能用上更强的指导。

## 09 | 反馈 grounding：自我判断不如环境信号

论文用三组反馈设置做对照：

- **Self-Generated**：让 LLM 自己判断执行是否成功、应该学到什么；
- **Minimal**：只给环境级成功/失败信号（命令、验证器、测试是否通过）；
- **Standard**：给 grounded 诊断反馈（失败消息、错误栈、验证器输出、测试失败）。

结果：

| 反馈来源 | CL-Bench | SWE-bench Lite |
|---|---|---|
| No Evolve | 29.54 | 63.67 |
| Self-Generated | 27.96 | 61.67 |
| Minimal | 29.86 | 67.33 |
| Standard | 34.02 | 67.00 |

最刺眼的一行是 Self-Generated：**它在两个基准上都低于 No-Evolve。** CL-Bench 从 29.54 掉到 27.96，SWE 从 63.67 掉到 61.67。论文的解释是：当模型的自我判断不 grounded 在外部执行证据上时，会引入误导性更新；模型可能把“看起来完成了”当成“真的完成了”，把错误归因写进技能库。

Minimal 和 Standard 都使用环境提供的信号，整体更可靠。两者的差别取决于任务：

- **CL-Bench 上 Standard 明显更好**（34.02 对 29.86）。自适应推理任务需要理解“为什么失败”，更丰富的诊断能编译出更好的指导。
- **SWE-bench Lite 上 Minimal 略好**（67.33 对 67.00），但只差 0.33 分，约 1 个任务，不能过度解读。论文的推测是：详细错误消息可能让 harness 过度绑定到具体失败，稀疏的 pass/fail 反而鼓励更通用的指导。

这组结果给了一个很硬的工程结论：**自我改进的第一前提不是“让模型反思”，而是“有一个可信的外部裁判”。** 没有验证器、没有测试、没有状态检查，模型自判会把噪声当成信号；有了 grounded 反馈，哪怕只是 pass/fail，也比自判可靠。

![反馈 grounding](images/fig11-feedback.png)

*图 11：相对 No-Evolve 的增益。Self-Generated 在两个基准上都为负；Minimal 和 Standard 为正；CL-Bench 上 Standard 明显更好，SWE 上两者接近。*

## 10 | 为什么有效：编译而非检索，结构而非堆积

把论文的方法拆开，会发现它有效的机制主要有四个。

**第一，失败 grounded 的信号更干净。** 只反思失败，等于把学习信号集中在“求解器当前的能力边界”上。成功执行里当然也有可复用的程序，但也混着大量任务特有细节；失败执行里的“缺了什么”更直接。这个选择有代价：成功经验被丢掉了。论文没有做“成功也反思”的消融，这是一个开放问题。

**第二，编译式更新抑制了技能库膨胀。** ADD/MERGE/REVISE/SKIP 四种编辑，加上“通用 5 条 + 每主题 5 条”的预算上限，逼进化器做减法。记忆系统常见的问题是“越存越多、检索越来越吵”；Evo-Harness 的设计是“存进去之前先编译”，把重复的合并、错误的改写、没用的丢掉。这个机制比“更好的检索器”更根本：如果库里全是噪声，检索再好也没用。

**第三，两层技能匹配了任务的粒度。** 通用技能承载跨任务的纪律，主题技能承载局部操作知识；CL-Bench 和 SWE-bench 的消融说明，任务越异质，主题技能越重要；任务越偏向仓库级长程调试，通用技能越重要。两层都保留，等于给进化器一个“作用域”维度，让它不必把所有经验都压成一种粒度。

**第四，在线更新贴合局部分布。** 训练分流迁移能到 73.4，在线更新能到 75.0；论文把这 1.6 分解释为“对测试流局部失败模式的适配”。这说明技能不是越通用越好；在任务分布持续变化的场景里，边做边编译比一次性离线挖掘更贴地。

但“编译”这个隐喻也有三个未兑现的承诺：

- **没有类型系统。** 一条技能没有形式化的适用条件，`trigger` 是自然语言，选择器靠语义匹配；错配是可能的。
- **没有正确性检查。** 编译器能保证目标代码可执行；Evo-Harness 不能保证一条技能在下一个任务上不误导。
- **没有真正的“目标代码”。** 技能是自然语言指导，不是可执行程序；它能影响模型的行为，但不能强制模型执行。论文在局限里明确说，只用了自然语言指导，没有覆盖可执行代码技能或结构化程序。

所以更准确的说法是：**Evo-Harness 是一个“自然语言的、带预算约束的、失败驱动的技能编译器”，不是一个形式化编译器。** 它的价值在于把“经验”变成“可审计、可迁移、可编辑的指导”，而不是提供正确性保证。

## 11 | 与相邻工作的关系

把 Evo-Harness 放回“agent 自我改进”的地图里，它站在几条线的交叉处：

| 方法族 | 代表工作 | 做什么 | 与 Evo-Harness 的区别 |
|---|---|---|---|
| 回合内反思 | Reflexion、Self-Refine | 任务内/任务后批评并修正输出 | 不跨任务积累；编译进外部技能库 |
| 上下文/记忆进化 | ACE、Dynamic Cheatsheet、A-MEM | 维护可检索的记忆或 playbook | 多为被动存储；Evo-Harness 用编辑操作策展 |
| 工作流记忆 | AWM | 复用过去的任务工作流 | 召回案例；Evo-Harness 编译成两层指导 |
| 技能库 | XSkill、Trace2Skill、SkillOS | 从经验中构建可复用技能 | 单次执行、批级在线、两层 scope |
| 离线 harness 搜索 | Meta-Harness | 用 coding agent 搜索 harness 代码 | 需 search set 与代码；Evo-Harness 在线、自然语言 |
| 在线 harness 改进 | Harness²、RRSI、AHE | 在开放世界里改 harness | 无标签对比 / 正则化 / 可观察性；Evo-Harness 做技能编译 |
| 权重 + harness 协同 | SIA | 同时改 harness 与权重 | 冻结权重，只改外部技能库 |

几个值得单独说的关系：

**与 Reflexion 的区别。** Reflexion 是“这次任务做错了，写一段反思进上下文，下一次同一任务再试”；Evo-Harness 是“这次任务做错了，把教训编译进跨任务技能库，下一个任务开始前按需注入”。前者是任务内的，后者是任务间的；前者不解决“技能如何组织、如何检索、如何避免膨胀”，后者必须解决。

**与 ACE / Dynamic Cheatsheet 的区别。** 这两者都维护一个外部上下文/cheatsheet，但更新方式更接近“追加/编辑一段文本”；Evo-Harness 把更新拆成提议与策展两个角色，并用两层 scope 和预算约束来组织。消融里的 No Propose 与 General/Topic Only 说明，这个分工和分层不是装饰。

**与 XSkill 的区别。** XSkill 是最强基线，也强调经验与技能的分离；Evo-Harness 在五个基准上都超过它，但领先幅度 2.3–6.7 分。两者的差异主要在“单次执行、批级在线、失败驱动、两层 scope”这几个设计上；论文没有做逐项对齐的消融，所以不能把全部领先归因于某一个设计。

**与 Meta-Harness 的区别。** Meta-Harness 是离线搜索：有 search set、有可执行 harness 代码、有 coding agent 读写文件系统；Evo-Harness 是在线技能编译：没有 search set、harness 是自然语言技能、进化器按批更新。两者不是替代关系，而是不同约束下的工具：有可靠 search set 时，离线搜索更强；没有标签、任务流持续变化时，在线编译更合适。

**与 Harness² / RRSI / AHE 的区别。** 这几篇都在“在线改 harness”这条线上，但改的对象和信号不同：Harness² 用无标签的行为对比做 Propose–Probe–Compose；RRSI 在提案/选择两侧做正则化；AHE 把组件、经验、决策三层做成可观察的工件；Evo-Harness 把“技能”作为 harness 的载体，用执行反馈做失败驱动的编译。它们共同说明一件事：**harness 自我改进已经从“改 prompt”走向“改一个有结构、有预算、有作用域的外部系统”。**

## 12 | 证据边界：哪些结论成立，哪些还没有

论文的实验做得扎实，但它的结论有明确边界。下面这张表是读数字时最该盯住的：

| 论文已支持 | 尚未建立 |
|---|---|
| 五个真实基准上，Evo-Harness 都高于 No-Evolve 与六个经验/记忆/技能基线 | 在任意新领域、任意任务分布上都能复现同样增益 |
| TerminalBench-2 提升最大（+10.11），程序性任务最受益 | 所有任务类型都受益；EDS 上 Opus 4.6 反而 -2.5 |
| 两层技能组合最好；CL 偏 Topic，SWE 偏 General | 两层的边界可以形式化；每个组件的贡献可加 |
| grounded 反馈显著优于自我判断；Self-Generated 低于 No-Evolve | 任何任务都有可靠验证器；没有验证器时如何做 |
| 训练分流技能可跨模型迁移；在线更新再高 1.6 | 任意模型对之间都能迁移；跨基准也能迁移 |
| 强求解器更能用上技能；弱求解器可能被拖累 | 所有弱模型都必然受损；如何预先判断“能不能用上” |
| 进化出的技能可读、可审计、可迁移 | 技能一定正确；自然语言指导能强制模型执行 |

再把具体的口径问题列出来：

**第一，“online” 是批级在线，不是逐题在线。** 主实验批大小 16；若把全量任务当作一个流，80 题的 WebArena 只有 5 个批次，1899 题的 CL-Bench 有 119 个批次。论文没有分析“更新次数”与增益的关系，也没有给出批大小消融。更新次数在不同基准间差异很大，这是一个潜在混淆。

**第二，主表的评测口径没有完全交代。** 论文说任务按流处理、求解器用当前 harness、进化器在观察结果后更新；但正文没有明确主表分数是“在线平均”还是“最终 harness 重评”，也没有给出每个基准的训练/测试切分比例。4.5 节的 train-split transfer 明确区分了训练分流与测试分流，说明切分存在；读者若要复现，必须先把这个问题问清楚。

**第三，没有置信区间和显著性检验。** 论文报告三次运行平均，但没有给方差。SWE +3.33 约 10 个任务，WebArena +3.75 约 3 个任务，τ +4.24 约 7 个任务；这些差距在 80–300 题的基准上不算大。论文 Figure 6 里 Opus 的 Cross 76.0 对 Same 75.3 只差 0.7 分（约 2 个任务），不能当成强结论。相对地，Sonnet 上两种进化都低于 No-Evolve 2.3–2.7 分（约 7–8 个任务），负面结论更稳。

**第四，默认求解器 = 进化器，存在自进化混淆。** 主实验里 Opus 4.6 既执行又进化；配对实验缓解了这个问题，但没有完全分离“技能质量”与“求解器遵循能力”。Sonnet 的结果说明，同一个技能工件对不同求解器的价值可以完全相反。

**第五，反馈来源是基准验证器/rubric judge。** 论文的 grounded 反馈来自状态验证器、Docker 验证器、单元测试、rubric judge；真实业务里未必有这么干净的裁判。Self-Generated 的负面结果说明，没有外部裁判时，这个方法的核心前提不成立。CL-Bench 的 rubric judge 细节（judge 模型、评分一致性）正文没有展开，也是一个噪声源。

**第六，harness 只到自然语言。** 论文明确把“可执行代码技能/结构化程序”列为未覆盖；这意味着它不能新增工具、不能写新的控制流、不能强制模型执行某条程序。它的“编译”是自然语言层面的编译，不是代码层面的编译。

**第七，只反思失败，成功经验被丢弃。** 论文给了理由，但没有做“成功也反思”的消融。成功执行里可能包含可复用的程序，尤其是“这次为什么能做对”的隐性知识；这部分在方法里没有被利用。

**第八，跨任务是基准内的跨任务。** 论文的实验按基准分别跑，harness 也按基准组织；论文 Figure 4 的技能分布说明它在适配各自环境。论文没有报告“一个 harness 跨五个基准”的迁移；摘要里的 “cross-domain” 更应读成“跨任务/跨主题”，不是“跨基准通用”。

**第九，初始 harness 与注入预算没有完全交代。** 论文定义了注入预算 `b`，但正文没有给具体数值；附录给了库容量上限（通用 5 条、每主题 5 条），没有给每次注入多少条。初始 harness `H_1` 的内容/规模也没有在正文说明。复现时这些都是要先查代码的缺口。

**第十，成本与延迟没有按任务拆分。** 论文给了总 API 成本约 10 万美元、16 个 worker、单配置 2–8 小时；但没有给“每个任务多花多少 token/多少钱/多少延迟”。在线技能编译的代价不只是求解器，还包括选择器、反思、进化器；这些开销在真实部署里必须算进去。

**第十一，基线是重跑的，但匹配细节有限。** 论文说同一任务切分与评测协议，但没有给每个基线的超参数、预算、实现差异。XSkill 是最强基线，差距 2.3–6.7 分；这个差距是真实的，但不能排除实现细节的影响。

**第十二，任务顺序与随机种子只给了一个。** 固定种子 42 保证可复现，但没有报告不同顺序下的方差。在线学习的顺序敏感性是一个真实风险，尤其是批大小为 16 时。

![证据边界](images/fig12-evidence-boundary.png)

*图 12：论文已支持与尚未建立的结论。最稳的读法是：在“可靠反馈 + 可复用任务结构 + 有能力求解器”三个条件同时满足时，在线技能编译能稳定带来增益；它不是通用的自我进化解决方案。*

## 13 | 工程落地清单

如果要把 Evo-Harness 搬到自己项目，下面这份清单比主结果更有用。

**第一，先确认有没有可信裁判。** 状态验证器、单元测试、数据库检查、程序化 rubric 都可以；如果只有模型自判，先不要做自动进化。Self-Generated 在两个基准上都低于 No-Evolve，这是最硬的负面结果。

**第二，把 harness 设计成“可编译的条目”，不是“日志”。** 每条至少包含：触发条件（什么时候召回）、简短规则/程序（怎么做）、证据（来自哪次执行/哪个信号）、作用范围（通用还是主题）。没有这四样，技能库会退化成噪声堆。

**第三，保留两层 scope。** 通用技能放跨任务的规划/验证/恢复纪律；主题技能放某个接口、格式、领域的局部操作。两层都设上限；上限不是为了省 token，而是逼进化器合并和删除。

**第四，用批级更新，不要逐题更新。** 批级让进化器能跨任务比较，提炼通用模式；逐题更新会退化成主题级补丁。批大小要跟任务量匹配：小基准（80 题）用 16 会只有 5 次更新，可能不够；可以考虑更小的批或更多的流。

**第五，把“提议”和“策展”分开。** 让执行模型从自己的失败里提假设，让另一个角色（可以是更强的模型）审查、合并、改写。消融显示，去掉提议仍能涨，但完整分工更好；同模型自改不一定最优，强求解器可以配不同进化器。

**第六，反馈粒度按任务选。** 推理型任务用详细诊断（Standard）；仓库级/长程任务可以先用稀疏 pass/fail（Minimal），避免技能过拟合到具体错误。SWE 上 Minimal 略好，但只差 1 个任务，不要当成硬规律。

**第七，只从失败里学，但保留“成功也反思”的开关。** 论文的失败驱动设计是合理的起点；工程上可以加一个低权重的成功反思通道，观察它是否带来可复用的程序，别一上来就把成功轨迹全丢掉。

**第八，选择器要独立评估。** 论文统一用 Sonnet 4.5 选择技能；选择器的召回质量直接决定注入质量。上线前先测“选中的技能是否相关”，再谈进化器。

**第九，记录每次注入了哪些技能。** 论文承认有些基准没有在结果里记录注入技能，导致案例无法做单技能归因。工程上至少记录：任务 ID、注入条目 ID、harness 版本、结果、反馈；否则无法审计“哪条技能起了作用”。

**第十，把 harness 当代码管理。** 用 Markdown/YAML 存，进 Git，做 diff、review、回滚；技能也是生产资产，需要版本控制和审计。论文的 harness 可读、可迁移，这是它相对权重方法的优势，不要浪费。

**第十一，评估要分“在线平均”和“最终 harness”。** 两种口径回答不同问题：在线平均衡量“边做边学的累计收益”，最终 harness 衡量“学完之后的能力”。上线前把两个数都跑出来，别混在一起。

**第十二，算清楚成本。** 在线技能编译的账单包括求解器、选择器、反思、进化器四部分；论文的总成本约 10 万美元，但没有按任务拆分。先在小流量上测“每任务额外成本”，再决定是否全量。

一个最小可行循环可以写成：

```text
1. 选一个 50-100 任务的流，确保有程序化验证器
2. 写一个空/极小的初始 harness，定义条目 schema
3. 每 8-16 个任务：
   a. 对失败执行做反思，产出候选四元组
   b. 让策展模型做 ADD/MERGE/REVISE/SKIP
   c. 应用编辑，跑下一批
4. 记录每次注入与结果；对比 No-Evolve
5. 先看在线平均，再看最终 harness 重评
```

## 14 | 结论：任务账、技能账、证据账

把这篇论文压缩成三本账：

**任务账。** 五个真实基准上，Evo-Harness 全部高于 No-Evolve 和六个经验/记忆/技能基线；TerminalBench-2 提升最大（+10.11），CL-Bench +4.48，τ-bench +4.24，WebArena +3.75，SWE-bench Lite +3.33。程序性任务最稳，探索性任务（EDS）最不稳；强模型受益更大，弱模型可能用不上。

**技能账。** 核心不是“存更多经验”，而是“把一次失败编译成一条可检索、可编辑、有作用域的技能”。失败反思产出候选四元组，进化器用 ADD/MERGE/REVISE/SKIP 做策展，通用与主题两层 scope 共同工作；grounded 反馈是前提，自然语言是载体，预算是约束。消融说明：两层都需要，任务异质性决定哪层更重要；提议与策展互补；自我判断不如环境信号。

**证据账。** 这是一篇扎实的在线 harness 学习实证研究，不是“通用自我进化已解决”。它的边界很清楚：批级在线、主表评测口径未完全交代、没有置信区间、默认求解器=进化器、反馈依赖基准验证器、harness 只到自然语言、每个基准单独进化、初始 harness 与注入预算未完全公开。把结果读成“在可靠反馈 + 可复用结构 + 有能力求解器的条件下，在线技能编译能稳定带来增益”是准确的；读成“任何 agent 都能靠自我反思变强”会过度。

如果只带走一个观点，我会选这个：**自我改进的瓶颈，往往不是模型不会写技能，而是它拿到的反馈不够真、编译不够狠、使用技能的能力不够强。** Evo-Harness 把这三件事拆得很清楚：反馈靠环境验证器，编译靠提议/策展分工与预算约束，使用靠求解器能力。三者缺一，技能库就会从资产变成负债。

这也是它和“让模型多反思几次”最根本的区别：反思只是原料，编译才是产品。

---

## 参考文献

1. T. Wei, Z. Shi, M. Lin, B. He, Z. Liu, Y. Sang, Y. Bei, X. Ning, J. Zou, T.-W. Li, X. Lin, Y. Zhao, C. Wang, B. Dumoulin, D. Wang, J. He, H. Lu. Evo-Harness: Context-to-Harness Skill Compilation for Self-Evolving Agents. EMNLP 2026; arXiv:2608.15071, 2026.
2. N. Shinn, F. Cassano, A. Gopinath, K. Narasimhan, S. Yao. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
3. A. Madaan, N. Tandon, P. Gupta, et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
4. Q. Zhang, C. Hu, S. Upasani, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. arXiv:2510.04618, 2025.
5. M. Suzgun, M. Yuksekgonul, F. Bianchi, D. Jurafsky, J. Zou. Dynamic Cheatsheet: Test-Time Learning with Adaptive Memory. arXiv:2504.07952, 2025.
6. Z. Z. Wang, J. Mao, D. Fried, G. Neubig. Agent Workflow Memory. arXiv:2409.07429, 2024.
7. T. Wei, N. Sachdeva, B. Coleman, et al. Evo-Memory: Benchmarking LLM Agent Test-Time Learning with Self-Evolving Memory. arXiv:2511.20857, 2025.
8. G. Jiang, Z. Su, X. Qu, Y. R. Fung. XSkill: Continual Learning from Experience and Skills in Multimodal Agents. arXiv:2603.12056, 2026.
9. J. Ni, Y. Liu, X. Liu, et al. Trace2Skill: Distill Trajectory-Local Lessons into Transferable Agent Skills. arXiv:2603.25158, 2026.
10. M. Chen, Y. Li, Y. Yang, S. Yu, B. Lin, X. He. AutoManual: Constructing Instruction Manuals by LLM Agents via Interactive Environmental Learning. NeurIPS, 2024.
11. S. Ouyang, J. Yan, Y. Chen, et al. SkillOS: Learning Skill Curation for Self-Evolving Agents. arXiv:2605.06614, 2026.
12. Y. Yang, J. Li, Q. Pan, et al. AutoSkill: Experience-Driven Lifelong Learning via Skill Self-Evolution. arXiv:2603.01145, 2026.
13. Y. Lee, R. Nair, Q. Zhang, K. Lee, O. Khattab, C. Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
14. R. Xu, Y. Chen, Z. CuiZhu, et al. Harness²: Recursive Agent Harnessing for an Open World. arXiv:2610.14224, 2026.
15. P. Xia, R. Han, Z. Wang, et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972, 2026.
16. J. Lin, S. Liu, C. Pan, et al. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850, 2026.
17. A. Razzhigaev, A. Gritsaev, A. Kaznacheev, N. Dragunov, R. Yampolskiy, A. Kuznetsov. Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution. arXiv:2608.08311, 2026.
18. P. Hebbar, Y. Manawat, S. Verboomen, et al. SIA: Self Improving AI with Harness & Weight Updates. arXiv:2605.27276, 2026.
19. S. Yao, N. Shinn, P. Razavi, K. Narasimhan. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045, 2024.
20. C. E. Jimenez, J. Yang, A. Wettig, S. Yao, K. Pei, O. Press, K. R. Narasimhan. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR, 2024.
21. M. A. Merrill, A. G. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
22. S. Zhou. WebArena-Infinity: Generating Browser Environments with Verifiable Tasks at Scale. 2026.
23. S. Dou, M. Zhang, Z. Yin, et al. CL-Bench: A Benchmark for Context Learning. arXiv:2602.03587, 2026.
24. W. Zhong, L. Guo, Q. Gao, H. Ye, Y. Wang. MemoryBank: Enhancing Large Language Models with Long-Term Memory. AAAI, 2024.
25. P. Chhikara, D. Khant, S. Aryan, T. Singh, D. Yadav. Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory. arXiv:2504.19413, 2025.
26. W. Xu, K. Mei, H. Gao, J. Tan, Z. Liang, Y. Zhang. A-MEM: Agentic Memory for LLM Agents. arXiv:2502.12110, 2025.
27. G. Wang, Y. Xie, Y. Jiang, et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
28. S. Ouyang, J. Yan, I. Hsu, et al. ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory. arXiv:2509.25140, 2025.
29. Anthropic. Introducing Claude Opus 4.5 / 4.6 / 4.7. 2025–2026.
