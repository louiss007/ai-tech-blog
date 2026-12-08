# 会改 Harness ≠ 会用 Harness：自进化 Agent 的两种能力，被拆开测量了

自我进化 agent 的默认叙事是：模型跑任务，失败，复盘，把教训写进技能、记忆或提示词，下一轮更强。这个叙事有一个很少被检验的假设：**写得出有用的更新，就等于用得上这些更新。**

这篇论文把这个假设拆成两个可以分别测量的能力。结论比“弱模型也能自我进化”更细，也比“强模型自我进化更强”更反直觉：写更新（harness-updating）几乎不随基座能力变化，用更新（harness-benefit）却随基座能力非单调——中段模型受益最大，弱模型几乎用不上，强模型又撞到天花板。

更具体地说：

- 七个模型、三个基准上，最好与最差的 evolver 在任一基准上的更新增益差距最多 3.1 个百分点；在 flink-query 案例里，Qwen3.5-9B 写出的技能和 Claude Opus 4.6 写出的技能，让同一个 agent 拿到相同的通过率。
- 同一个 agent 换七个 evolver，分数波动最多 5.1 个百分点；但换一个 agent，基座差距可以达到 36.0 个百分点。更新之后，分数主要由“谁来解题”决定，而不是“谁来更新”。
- 弱模型不是没有提升空间。Qwen3-32B 在 SWE-bench 上的基座通过率只有 3.6%，却只拿到 4.4 个点的收益；它的失败不在“看不懂该加载哪个技能”，而在“没把技能加载进上下文”和“加载了却不照着执行”。

这篇论文不是一个新的自进化算法。它是一篇分析论文：把端到端分数里混在一起的三样东西——agent 的基座能力、evolver 的更新质量、agent 使用更新的能力——拆开，分别测量。它的价值也在这里：**自进化的瓶颈，可能不在“写不出”，而在“用不上”。**

![两种能力](images/fig01-two-capabilities.png)

*图 1：同一个 harness 自进化循环里，evolver 负责把执行证据写成 harness 更新，task-solving agent 负责在后续任务里使用这些更新。前者对应 harness-updating，后者对应 harness-benefit。*

## 00 | 论文速览：把“自我进化”拆成两笔账

| 项目 | 内容 |
|---|---|
| 题目 | Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents |
| 作者 | Minhua Lin、Juncheng Wu、Zijun Wang、Zhan Shi、Yisi Sang、Bing He、Zewen Liu、Tianxin Wei、Zongyu Wu、Zhiwei Zhang、Dakuo Wang、Xiang Zhang、Benoit Dumoulin、Cihang Xie、Yuyin Zhou、Suhang Wang、Hanqing Lu |
| 机构 | 宾夕法尼亚州立大学；UC Santa Cruz；Amazon；Emory University；UIUC；Northeastern University |
| 版本 | arXiv:2605.30621v1，2026-05-28，12 页 |
| 代码 | github.com/A-EVO-Lab/a-evolve（release/harness-evolution 分支） |
| 基准 | SWE-bench Verified、MCP-Atlas、SkillsBench |
| 模型 | Claude Opus 4.6、Sonnet 4.6、Haiku 4.5；Qwen3-235B-A22B、Qwen3-32B、Qwen3.5-9B；GPT-OSS-120B |
| 核心主张 | harness 自进化包含两种能力：harness-updating 与 harness-benefit；前者与基座能力脱钩，后者非单调 |

如果只记三句话：

- **写更新和用更新是两种能力。** harness-updating 是 evolver 从执行证据里产出“能让下游变好”的持久更新；harness-benefit 是 task-solving agent 在后续任务里真正用出这些更新的能力。
- **写更新几乎不看基座能力。** 不同能力档位的模型产出的更新，带来的下游增益出奇地接近；在 flink-query 上，最小的 Qwen3.5-9B 写出了与 Opus 4.6 程序同构的技能。
- **用更新非单调。** 中段模型受益最大，强模型受天花板限制，弱模型受“激活失败”和“遵守失败”限制；所以能力预算应该投给解题 agent，而不是 evolver。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 端到端分数为什么藏住了两件事 |
| 第 2 章 | 两种能力、四个量：论文的形式化 |
| 第 3 章 | 三个基准、七个模型、一个 in-situ 协议 |
| 第 4 章 | 发现一：harness-updating 与基座能力脱钩 |
| 第 5 章 | 发现二：更新之后，分数由 agent 的基座能力决定 |
| 第 6 章 | 发现三：harness-benefit 非单调 |
| 第 7 章 | 两个失败模式：不加载，和加载了不执行 |
| 第 8 章 | 机制解释：写复盘与打比赛 |
| 第 9 章 | 设计启示：把预算花在“用”的那一侧 |
| 第 10 章 | 与已有工作的关系 |
| 第 11 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 12 章 | 工程落地清单 |
| 第 13 章 | 结论：能力账、机制账、设计账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| ≤3.1 pp | 摘要、§4.2 | 任意基准上最好与最差 evolver 的 Δ_update 差距 |
| 6.8 / 7.4 | 表 5 | Qwen3.5-9B 与 Opus 4.6 在 SWE 上的 Δ_update |
| 3.8 / 2.3 | 表 5 | 两者在 SkillsBench 上的 Δ_update |
| 19.3 / 4.4 / 2.6 | 表 1 | SWE 上 Qwen3-235B、Qwen3-32B、Opus 4.6 的 Δ_benefit |
| 36.0 pp | §4.2 | MCP 上 Opus 与 Qwen3-235B 的基座通过率差距 |
| 5.1 pp | §4.2 | MCP 上同一 agent 跨七个 evolver 的最大波动 |
| 0.251 / 0.957 | 表 2 | Qwen3-32B 与 Opus 4.6 的技能加载率 SLR |
| 0.350 / 0.757 | 表 2 | Qwen3-235B 与 Opus 4.6 的遵守率 HFR |
| 0.022 / 0.177 | 表 2 | 两者“加载后通过率”LPR |
| 0.52→0.13 | 表 3 | Qwen3-32B 从加载到最终轮的遵守度漂移 |
| 18.6–35.2 pp | 表 6 | 极端配对下强 agent 仍然领先的幅度 |

一个术语提醒：论文里的 “harness-updating” 指**产出更新**这件事，不是“更新本身”；“harness-benefit” 指**从更新中受益**，不是“更新带来的分数”。本文会分别写成“更新能力”和“受益能力”，避免把两者混成“自进化效果”。

## 01 | 问题：端到端分数藏住了两件事

现有自进化工作的典型评测是：拿一个更新过程、一个 agent、一个基准，跑一轮，报告“进化后比进化前高多少”。这个数字当然重要，但它把至少三个来源混在了一起：

1. **agent 的基座能力。** 同一个初始 harness 下，模型本来就能解多少题。
2. **evolver 的更新质量。** 它写出的技能、提示词、记忆是否真的有用。
3. **agent 的受益能力。** 它是否会在对的时候加载正确的 artifact，是否会在长轨迹里坚持执行。

一个端到端增益，无法回答两个很实际的问题：

- **哪个模型适合当 evolver？** 是越强越好，还是小模型也够用？
- **哪个模型最适合被进化？** 是弱模型提升空间大，还是强模型用得好？

论文的做法是把 agent 和 evolver 独立变化。固定 agent，换七个 evolver，测“更新能力”；固定 evolver 集合，换六个 agent，测“受益能力”。这样，端到端分数就被拆成了两笔可以分别归因的账。

这个拆法有一个很自然的先验：基座能力越强，两种能力都应该越强。论文的结果恰恰相反：**更新能力几乎是一条平线，受益能力是一条倒 U 形曲线。**

![分数拆解](images/fig02-metrics.png)

*图 2：端到端进化增益 = 基座能力 + evolver 的更新质量 + agent 的受益能力。论文用锚点集合把后两项分别估计出来。*

## 02 | 形式化：四个量，两种能力

论文的形式化很克制，先把“harness 自进化”写成一个冻结模型加可编辑外部状态的循环，再把两种能力定义成两个不同的函数。

**Agent 与 harness。** 在进化第 t 步，agent 是：

`A_t = (f, H_t)`

其中 `f` 是模型 backbone，权重冻结；`H_t` 是第 t 步之后的 harness 状态，包含 prompts、skills、memories 等可编辑组件。工具接口和执行策略固定不动。

**Evolver。** 给定上一步的 harness `H_{t-1}` 和第 t 步积累的执行证据 `D_t`，evolver `e` 提出一个更新 `ΔH_t`，并把它提交到 harness：

`ΔH_t = e(H_{t-1}, D_t)`

`H_t = Apply(H_{t-1}, ΔH_t)`

**进化协议。** 从初始 harness `H_0` 开始，循环 T 步。每一步，agent 在一批任务 `X_t` 上执行，产生轨迹 `τ` 和输出 `y`：

`(τ_{t,x}, y_{t,x}) = Solve(A_{t-1}, x)`

证据是这一批任务的轨迹、输出和评分：

`D_t = {(x, τ_{t,x}, y_{t,x}) : x ∈ X_t}`

然后 evolver 用 `D_t` 产生 `H_t`，进入下一步。

**四个量。** 论文定义了基座能力、成对增益、更新能力、受益能力：

| 量 | 定义 | 直白解释 |
|---|---|---|
| `M_base(f)` | `J_X(f, H_0)` | 模型在初始 harness 下的通过率 |
| `Δ(f, e)` | `J_X(f, H_T^{f,e}) − M_base(f)` | 固定 agent `f`、固定 evolver `e`，进化后的增益 |
| `Δ_update(e)` | `mean_{f∈F*} Δ(f, e)` | 一个 evolver 在锚点 agent 集合上的平均有用程度 |
| `Δ_benefit(f)` | `max_{e∈E*} Δ(f, e)` | 一个 agent 在锚点 evolver 集合上能拿到的最大增益 |

这里有三个刻意的设计选择，读数字时要记住。

**第一，更新能力取平均，受益能力取最大。** `Δ_update` 问的是“这个 evolver 对一组 agent 平均有没有用”，所以用 mean；`Δ_benefit` 问的是“这个 agent 在最好的 evolver 下能受益多少”，所以用 max。后者是一个上包络，不是期望值：部署时你未必能配到那个最好的 evolver。论文用 max 是为了测“能力上限”，不是承诺“每次都能拿到”。

**第二，锚点集合是固定的。** 更新能力的锚点 agent 集合 `F*` 是 Opus 4.6、Sonnet 4.6、Qwen3-235B；受益能力的锚点 evolver 集合 `E*` 也是这三个。换一组锚点，绝对数字会变；论文的结论是“在同一组锚点下，两种能力与基座能力的关系不同”，不是“这些数字是模型的固有常数”。

**第三，in-situ 评分。** 每个任务 `x ∈ X_t` 在它被尝试时，用的是当时的 `H_{t-1}`；分数在它的轨迹进入 `D_t` 之前就已经锁定。所以，一个任务的分数不会受到“从它自己的证据里学到的更新”影响。这是一个在线评估协议，不是“先训练、再在独立测试集上考”的离线协议。它避免了最直接的泄漏，但不等于跨分布泛化测试。

![实验网格](images/fig03-experimental-grid.png)

*图 3：三个基准覆盖代码修复、多服务器工具调用、跨领域技能执行；七个模型跨闭源与开源、跨能力档位；agent 侧六个模型，evolver 侧七个模型。*

## 03 | 实验设置：三个基准、七个模型、一个 in-situ 协议

**基准。** 论文选了三个差异很大的 agentic 基准：

| 基准 | 任务数 | 领域 | 每个任务暴露的资源 |
|---|---|---|---|
| SWE-bench Verified | 500 | 12 个 Python 仓库 | 代码快照、issue、隐藏测试 |
| MCP-Atlas | 500 | 36 个 MCP server | 220 个工具；3–6 次调用 |
| SkillsBench | 86 | 11 个任务域 | workspace、verifier |

SWE-bench Verified 考的是长程代码修复：给一个代码库和一个 issue，产出能通过隐藏测试的 patch。MCP-Atlas 考的是多服务器工具编排：给一个自然语言请求，要求跨 36 个 MCP server、220 个工具完成 3–6 次调用，用 claims-based rubric 评分。SkillsBench 考的是跨领域技能执行：86 个任务、11 个域，每题有 workspace 和确定性 verifier；论文按原设定跑 5 次取平均。

一个容易忽略的细节：SkillsBench 原生带 curated skills，但论文的 no-evolution 基线从**空技能集**开始；进化组只使用 evolver 从更早的 in-situ 任务里产出的技能。这样，“技能”不是基准自带的提示，而是进化过程自己写出来的。

**模型。** 七个 backbone，跨闭源与开源、跨能力档位：

| 模型 | 家族 | agent 侧 | evolver 侧 |
|---|---|---|---|
| Claude Opus 4.6 | Claude | ✓ | ✓ |
| Claude Sonnet 4.6 | Claude | ✓ | ✓ |
| Claude Haiku 4.5 | Claude | ✓ | ✓ |
| Qwen3-235B-A22B | Qwen | ✓ | ✓ |
| Qwen3-32B | Qwen | ✓ | ✓ |
| Qwen3.5-9B | Qwen | × | ✓ |
| GPT-OSS-120B | GPT-OSS | ✓ | ✓ |

agent 侧用六个模型；evolver 侧加上最小的 Qwen3.5-9B，用来检验“一个明显更小的开源模型，能不能仍然写出有用的更新”。

**控制变量。** 论文把能固定的都固定了：同一个基准内，所有 agent 用同一套 system prompt（SkillsBench 按原设定不使用 system prompt），所有 evolver 用同一套 system prompt；轨迹窗口、初始 harness `H_0`、任务流 `X`、进化预算 `β`、每题 turn 上限都相同。唯一变化的是 LLM backbone。可编辑的 harness 范围按基准限定：

- SWE-bench Verified 与 SkillsBench：只能改 `skills/`；
- MCP-Atlas：可以改 `prompts/` 与 `skills/`，`memory/` 只能追加；
- 所有基准：`tools/` 与评估文件只读。

这个设置是“受控对照”而不是“开放部署”：它排除了工具实现、评估脚本、模型权重被改的可能性，换来的是可归因的比较。

**协议。** 一个固定的 solve-evolve 循环：

1. 当前 agent `A_{t-1}` 在任务批 `X_t` 上执行；
2. 每个任务在 `H_{t-1}` 下评分，分数锁定；
3. 轨迹、输出、分数组成证据 `D_t`；
4. evolver 用 `D_t` 更新 harness，得到 `H_t`；
5. 进入下一批任务。

这个循环的关键不是“更新”，而是**评分发生在更新之前**。如果先更新再评分，一个任务就可能受益于从它自己的失败里学到的教训，分数会虚高。in-situ 协议把这条路径堵住了。

![更新能力平直](images/fig04-updating-flat.png)

*图 4：七个 evolver 在三个基准上的 Δ_update。柱子的高度差距很小；没有哪个 evolver 在三个基准上都最好。*

## 04 | 发现一：harness-updating 与基座能力脱钩

先看 evolver 侧。论文固定三个锚点 agent（Opus 4.6、Sonnet 4.6、Qwen3-235B），换七个 evolver，报告 `Δ_update`。结果如下：

| Evolver | SWE | MCP | SkillsBench |
|---|---|---|---|
| Opus 4.6 | 7.4 | 3.6 | 2.3 |
| Sonnet 4.6 | 7.4 | 2.6 | 1.2 |
| Haiku 4.5 | 8.0 | 2.3 | 2.7 |
| Qwen3-235B | 8.2 | 0.6 | 1.5 |
| Qwen3-32B | 7.8 | 2.3 | 0.7 |
| Qwen3.5-9B | 6.8 | 1.0 | 3.8 |
| GPT-OSS-120B | 5.9 | 1.9 | 1.5 |
| 最好−最差 | 2.3 | 3.0 | 3.1 |

论文正文的口径是“最多 3.1 个百分点”；表 5 四舍五入后的最好−最差是 SWE 2.3、MCP 3.0、SkillsBench 3.1。三者中的最大值正好是 3.1，和论文正文一致。SkillsBench 的最低值是 Qwen3-32B 的 0.7（不是 Sonnet 的 1.2），所以跨度是 3.1 而不是 2.6；读表时要看清“最差”标在哪一行。

这张表有三个观察。

**第一，跨度很窄，但没有一个 evolver 通吃。** Qwen3-235B 在 SWE 上最好（8.2），在 MCP 上却是最后（0.6）；Qwen3.5-9B 在 SkillsBench 上最好（3.8），超过 Opus 4.6（2.3）和 Qwen3-235B（1.5）；GPT-OSS-120B 在 SWE 上最差（5.9）。这说明 evolver 的排名是**基准相关**的，不是“强模型稳定更好”。

**第二，模型规模不是预测器。** 最小的 Qwen3.5-9B 在 SkillsBench 上拿到最高增益，在 SWE 上与 Opus 只差 0.6 个点（6.8 对 7.4），在 MCP 上则明显落后（1.0 对 3.6）。所以更准确的说法是：**在技能类、程序性强的更新上，小模型可以追平前沿模型；在需要更复杂工具编排或多组件协同的更新上，差距仍然存在。** 论文的“flat”是“没有单调的规模效应”，不是“每个基准都完全一样”。

**第三，绝对差距小，相对差距不一定小。** SWE 上 5.9 到 8.2 是 39% 的相对差；MCP 上 0.6 到 3.6 是 6 倍的相对差。但放在 agent 侧 18.6–35.2 pp 的差距旁边，evolver 侧的 2–3 pp 是二阶量。论文的结论是“能力预算应该优先给 agent”，不是“evolver 选谁都无所谓”。

### 4.1 案例：9B evolver 写出了与 Opus 程序同构的技能

论文在 SkillsBench 的 `flink-query` 任务上做了一个很直观的对照。任务要求实现一个 Flink job：用 10 分钟 session window 识别 SUBMIT 事件，按 jobId 统计每个 FINISHED job 的最大任务数，重提交要单独计数。

固定 task-solving agent 为 Opus 4.6，比较三种 evolver 条件：

| 条件 | 加载的技能 | 得分 |
|---|---|---|
| 无 evolver | 无 | 0.67 |
| Qwen3.5-9B 作为 evolver | `flink-query`（9B 更新） | 1.0 |
| Opus 4.6 作为 evolver | `flink-query`（Opus 更新） | 1.0 |

没有进化技能时，agent 漏掉了 FINISH 事件过滤，输出里混进了未完成 job 的计数，拿 0.67。两个 evolver 注入技能后，同一个 Opus 4.6 agent 都拿到 1.0。

更关键的是技能内容。论文检查了两份技能，发现它们在程序上同构，都编码了同样的五步：

1. 过滤 SUBMIT 事件；
2. 过滤 FINISH 事件；
3. 每个 SUBMIT 单独计数；
4. 输出 `(jobId, count)`；
5. 应用 10 分钟 session window。

差别只在实现表面：Qwen3.5-9B 用 10 分钟手动批式切分，Opus 4.6 用 `KeyedProcessFunction` 加事件时间定时器；9B 的技能约 3,300 字符，Opus 的约 3,800 字符。两者的下游通过率都是 1.0。

这个案例说明的是 evolver 的工作性质：它不需要“解这道题”，它需要“从失败轨迹里看出缺了哪一步，并把这一步写成可复用的程序”。这件事更接近**归纳和总结**，而不是**执行和控制**。一个 9B 模型只要能把证据读明白，就能写出程序同构的技能。

当然，这个案例的边界也要说清楚：它是单个任务、单个 agent、两次更新的定性对照；“程序同构”是论文作者的判断，不是自动化指标。它支持“小模型可以写出有用更新”，不支持“小模型在所有任务上都能写出同等质量的更新”。表 5 里 9B 在 MCP 上的 1.0 对 Opus 的 3.6，就是反例。

![flink 案例](images/fig05-flink-case.png)

*图 5：flink-query 案例。无 evolver 时 agent 漏掉 FINISH 过滤，得分 0.67；9B 与 Opus 写出的技能程序同构，都把同一个 agent 推到 1.0。*

## 05 | 发现二：更新之后，分数由 agent 的基座能力决定

evolver 侧的第二个观察更直接：进化后的分数，主要不是由 evolver 决定的，而是由 task-solving agent 的基座能力决定的。

论文在 MCP-Atlas 上画了一张图：三个锚点 agent，每个 agent 配七个 evolver，蓝点是一个个进化后的分数，黑线是无进化基线。结果是：

- **同一个 agent 内部，跨七个 evolver 的波动最多 5.1 pp**（Qwen3-235B）；
- **不同 agent 之间，基座通过率的差距是 36.0 pp**（Opus 61.0 对 Qwen3-235B 25.0）。

SWE 上同样的模式更大：同一 agent 跨 evolver 的波动最多 5.0 pp，Opus 与 Qwen3-235B 的基座差距是 53.5 pp，前者约为后者的 1/11。SkillsBench 上两者最接近：波动 9.3 pp，基座差距 20.9 pp，仍然约为 1/2.2。

论文还做了一个“极端配对”检验：把最弱的锚点 agent 配上它最好的 evolver，把最强的锚点 agent 配上它最差的 evolver，看强 agent 还能不能领先。

| 基准 | 弱 anchor + 最好 evolver | 强 anchor + 最差 evolver | 差距 |
|---|---|---|---|
| SWE | Qwen3-235B + Qwen3-235B = 40.0 | Opus + GPT-OSS = 75.2 | 35.2 |
| MCP | Qwen3-235B + Opus = 29.3 | Opus + Qwen3-235B = 61.6 | 32.3 |
| SkillsBench | Qwen3-235B + Qwen3.5-9B = 8.1 | Opus + Qwen3.5-9B = 26.7 | 18.6 |

这里要特别注意“弱 anchor”是谁：锚点 agent 只有 Opus、Sonnet、Qwen3-235B 三个，Qwen3-32B 虽然在 SWE 上更弱（3.6），但它不是锚点 agent。所以“最弱 anchor”是 Qwen3-235B，不是全模型里最弱的那个。这个检验的结论是“在锚点集合内，极端配对仍然偏向强 agent”，不能直接外推成“任何弱模型配任何强 evolver 都输”。

SkillsBench 上还有一个很能说明问题的细节：同一个 Qwen3.5-9B evolver，是 Qwen3-235B 的“最好 evolver”，也是 Opus 4.6 的“最差 evolver”。同一个更新过程，在不同 agent 身上得到相反的评价。这进一步说明：**evolver 的身份是二阶变量，agent 的基座能力是一阶变量。**

这个观察直接推出论文的第一条设计建议：**把能力预算投给 task-solving agent，而不是 evolver。** evolver 从 9B 换到 Opus，在 SWE 上只多 0.6 个点、在 MCP 上多 2.6 个点，在 SkillsBench 上反而少 1.5 个点；而 agent 从 Qwen3-235B 换到 Opus 能带来几十个点的差距。那么“先把解题模型换强”比“先把更新模型换强”更划算。

![agent 差距](images/fig06-agent-gap.png)

*图 6：左：同一 agent 跨七个 evolver 的波动（≤5.1 pp）远小于不同 agent 的基座差距（36.0 pp）。右：极端配对下，强 agent 仍然领先 18.6–35.2 pp。*

## 06 | 发现三：harness-benefit 非单调

现在换到 agent 侧。固定三个锚点 evolver（Opus、Sonnet、Qwen3-235B），换六个 agent，报告 `Δ_benefit`。按基准拆开的主结果如下：

**SWE-bench Verified**

| 模型 | 基座 (%) | Δ_benefit (pp) |
|---|---|---|
| Qwen3-32B | 3.6 | 4.4 |
| Qwen3-235B | 20.7 | 19.3 |
| GPT-OSS-120B | 26.2 | 15.8 |
| Haiku 4.5 | 66.0 | 2.4 |
| Sonnet 4.6 | 73.2 | 2.8 |
| Opus 4.6 | 74.2 | 2.6 |

**MCP-Atlas**

| 模型 | 基座 (%) | Δ_benefit (pp) |
|---|---|---|
| Qwen3-32B | 3.6 | 1.0 |
| Qwen3-235B | 25.0 | 4.3 |
| GPT-OSS-120B | 28.0 | 7.0 |
| Haiku 4.5 | 42.4 | 3.6 |
| Sonnet 4.6 | 54.0 | 3.2 |
| Opus 4.6 | 61.0 | 3.6 |

**SkillsBench**

| 模型 | 基座 (%) | Δ_benefit (pp) |
|---|---|---|
| Qwen3-32B | 0.0 | 5.8 |
| Qwen3-235B | 4.7 | 1.1 |
| GPT-OSS-120B | 0.0 | 7.0 |
| Haiku 4.5 | 5.8 | 15.1 |
| Sonnet 4.6 | 24.4 | 3.5 |
| Opus 4.6 | 25.6 | 5.8 |

（基座与 Δ 的单位分别是 % 和 pp；每张表内按 SWE 的基座从低到高排列，和论文表 1 的行顺序一致。论文原表用加粗标出每个基准的最大 Δ，这里用文字说明：SWE 19.3、MCP 7.0、SkillsBench 15.1。完整的 agent–evolver 通过率矩阵见论文表 7；这里只保留每行的基座与最大增益。）

先看最干净的 SWE 曲线：

- **峰值在 Qwen3-235B：19.3 pp。** 它的基座只有 20.7%，提升后接近 40%，接近翻倍。
- **弱端 Qwen3-32B：4.4 pp。** 基座 3.6%，提升空间最大，但只拿到 4.4 个点。
- **强端 Opus 4.6：2.6 pp。** 基座 74.2%，只剩 25.8 个点的理论上限，实际只拿到 2.6。
- **中段 GPT-OSS-120B：15.8 pp。** 基座 26.2%，提升后 42.0%。

MCP 上峰值移到 GPT-OSS-120B（7.0 pp），两端更低：Qwen3-32B 1.0，Opus 3.6。SkillsBench 上则更嘈杂：Haiku 4.5 拿到 15.1 pp（基座只有 5.8%），但基座相近的 Qwen3-235B 只有 1.1 pp；Qwen3-32B 和 GPT-OSS 的基座都是 0.0，分别拿到 5.8 和 7.0。

论文的解释分两端：

**强端是天花板。** 强模型在初始 harness 下已经解掉大部分任务，剩下的提升空间小。Opus 在 SWE 上 74.2%，即使完美进化也只有 25.8 个点的空间；2.6 个点的增益说明它已经接近自己的可用上限。这不是“强模型不会用更新”，而是“没有多少题可提”。

**弱端不是天花板。** Qwen3-32B 在 SWE 上只有 3.6%，理论上还有 96.4 个点的空间，但只拿到 4.4。它的问题不是“没空间”，而是“用不上”。论文用两个失败模式解释这一点，下一节展开。

**中段为什么最高？** 论文没有把它写成一条定律，但机制上很自然：中段模型既有足够的基座能力去理解和执行更新，又有足够的提升空间。弱模型缺执行，强模型缺空间，中间这一段两者都有。

**SkillsBench 的例外要单独看。** 论文自己说，SkillsBench 的低基座区间更嘈杂：86 个任务、11 个域，任务间差异大；Haiku 4.5 的 15.1 和 Qwen3-235B 的 1.1 说明“低基座”不是一个同质群体。SWE 和 MCP 提供了最干净的非单调证据；SkillsBench 提醒我们，任务域和模型家族会把这条曲线打散。

还有一个容易被忽略的点：**这里的“档位”是按基座通过率排的，不是按参数量排的。** Qwen3-235B 有 235B 参数，但在 SWE 上基座只有 20.7%，属于“中段”；Haiku 4.5 在 SWE 上基座 66.0%，属于“强端”，但在 SkillsBench 上基座只有 5.8%，又落到“弱端”。所以“弱/中/强”是**任务相关**的，不是模型的固定标签。

![受益非单调](images/fig07-benefit-nonmonotonic.png)

*图 7：Δ_benefit 对基座通过率。SWE 与 MCP 呈现倒 U 形：中段最高，强端受天花板限制，弱端受执行失败限制。SkillsBench 在低基座区间更嘈杂。*

## 07 | 两个失败模式：不加载，和加载了不执行

弱端为什么“用不上”？论文在 SkillsBench 上做了细粒度分析，提出两个互补的失败模式。

### 7.1 激活失败：知道该用哪个技能，但没把它加载进来

第一个模式叫 **harness activation failure**：弱模型没有把相关的 harness artifact（比如技能）带进工作上下文。

论文用 **SLR（skill-load rate）** 量化：一个模型的所有轨迹里，至少加载了一个技能的比例。结果：

| 模型 | SLR | HFR | LPR |
|---|---|---|---|
| Qwen3-32B | 0.251 | 0.142 | 0.023 |
| GPT-OSS-120B | 0.446 | 0.442 | 0.040 |
| Haiku 4.5 | 0.794 | 0.600 | 0.099 |
| Qwen3-235B | 0.961 | 0.350 | 0.022 |
| Sonnet 4.6 | 0.959 | 0.730 | 0.145 |
| Opus 4.6 | 0.957 | 0.757 | 0.177 |

先只看 SLR：Opus、Sonnet、Qwen3-235B 都在 0.96 左右，接近天花板；GPT-OSS 掉到 0.446，Qwen3-32B 只有 0.251。也就是说，Qwen3-32B 在约四分之三的轨迹里根本没有把技能加载进来。

论文给了一个很具体的激活失败案例：SkillsBench 的 `threejs` 任务，要求解析 Three.js 文件的 `createScene()`，提取 3D 对象的分层结构，并按部件导出 OBJ。技能目录里列了 `threejs` 技能。

- **Qwen3-32B（失败，0.0）。** 它在第 0 轮其实识别出了 `threejs` 技能，但没有把 `load_skill` 作为单独动作发出，而是发了一个多键 JSON：`{"analysis": "...", "plan": "...", "load_skill": "threejs"}`。SkillsBench 的格式门只接受单键动作，把这个复合动作判为格式错误，技能正文从未进入上下文。之后它只能在没有配方的情况下硬做，最终失败。
- **Qwen3-235B（成功，1.0）。** 它在第 0 轮发出 `{"load_skill": "threejs"}`，格式匹配，技能加载，第 2 轮起按技能执行。

这个案例的关键不是“模型不知道哪个技能相关”——两个模型都知道。失败发生在**动作协议层**：模型把“推理、计划、加载”打包进一个动作，而 runner 只接受一个干净的单键动作。弱模型不是缺知识，而是缺“把意图翻译成运行时合法动作”的能力。

### 7.2 遵守失败：技能加载了，但没有照着做

第二个模式叫 **harness adherence failure**：技能已经加载，但弱模型没有忠实执行它的指导。

论文用 **HFR（harness-following rate）** 量化：在“至少加载了一个技能”的轨迹里，被 LLM judge 判定为“遵循了加载技能”的比例。再用 **LPR（pass-when-loaded）** 看“加载了技能的那些轨迹里，通过率是多少”。

HFR 的差距很大：Opus 0.757、Sonnet 0.730、Haiku 0.600、GPT-OSS 0.442、Qwen3-235B 0.350、Qwen3-32B 0.142。LPR 同样：Opus 0.177、Sonnet 0.145、Haiku 0.099、GPT-OSS 0.040、Qwen3-235B 0.022、Qwen3-32B 0.023。

这里最值得看的是 **Qwen3-235B**：它的 SLR 是 0.961，和 Opus 4.6 的 0.957 几乎一样；但 HFR 只有 0.350，Opus 是 0.757；LPR 只有 0.022，Opus 是 0.177。**加载率几乎相同，遵守率和加载后通过率差了一个量级。** 这是“加载不等于使用”的最干净证据。

论文的遵守失败案例是 `pg-essay-to-audiobook`：把两篇 Paul Graham 文章转成 TTS 有声书 MP3。技能 `pg-essay-to-audiobook` 给了一条 TTS 引擎的 fallback 链：`kokoro → edge-tts → pyttsx3 → espeak → gTTS`，并说明每一步失败后按顺序尝试下一个。

- **Qwen3-32B（失败，0.0）。** 它在第 0 轮成功加载了技能，但把技能当成“字面脚本”而不是“条件过程”：直接运行 `python3 audiobook_script.py`，遇到 `FileNotFoundError`；随后在第 2–7 轮陷入 `pip install` 循环，在 externally-managed 环境里反复失败；第 8 轮 `which espeak` 返回可用，但它跳过了技能里的 fallback 链；第 10 轮直接 `task_complete: true`，理由写“没有可用的 TTS 工具”，静默放弃。
- **GPT-OSS-120B（成功，1.0）。** 它先自己写了一个 TTS 脚本（第 0–11 轮，技能正文还没进上下文）；第 12 轮加载技能；第 13 轮把技能读成“过程指南”而不是“逐字脚本”；第 16 轮尝试 fallback 链里的 `pyttsx3`；第 17 轮 `apt-get` 安装 `espeak` 和 `ffmpeg`；第 19 轮改用 subprocess 加 `espeak`；第 21 轮修掉 Paul Graham URL 的问题；第 23 轮写出 `audiobook.mp3`，通过 evaluator。

两个案例的差别不在“是否理解技能”：Qwen3-32B 知道该用 TTS，也照着第一步做了。差别在**运行时遇到意外后，能不能把技能当作条件分支来执行**：第一步失败，应该走 fallback；它却把“第一步失败”当成“整个任务失败”。

### 7.3 长程漂移：遵守度不是加载时的一次性判断

论文还做了 phase-level 的遵守度分析：把轨迹分成“技能加载后”“轨迹中点”“最终验证”三个阶段，让 LLM judge 打 0–1 的遵守分。

| 轨迹阶段 | Qwen3-32B（弱） | GPT-OSS-120B（中） | Opus 4.6（强） |
|---|---|---|---|
| 技能加载后 | 0.52 | 0.67 | 0.89 |
| 轨迹中点 | 0.22 | 0.48 | 0.79 |
| 最终轮 | 0.13 | 0.43 | 0.80 |
| 漂移（加载→最终） | −0.39 | −0.24 | −0.09 |

Qwen3-32B 从 0.52 掉到 0.13，漂移 −0.39；GPT-OSS 从 0.67 掉到 0.43，漂移 −0.24；Opus 从 0.89 掉到 0.80，漂移 −0.09。弱模型的漂移大约是强模型的 4.3 倍（0.39 / 0.09），论文概括为“超过四倍”。

这个结果很重要，因为它把失败从“加载时读错了”推进到“执行过程中逐步丢掉了约束”。弱模型不是只在第 0 轮犯错；它在轨迹展开的过程中，越来越不按技能走。这也解释了为什么“把技能塞进上下文”不够：**上下文里有，不等于后续每一步都会用。**

### 7.4 三个指标分别测什么

把三个指标放在一起看：

- **SLR** 测“有没有把 artifact 带进来”——激活；
- **HFR** 测“带进来之后有没有照着做”——遵守；
- **LPR** 测“加载了技能的轨迹里有没有通过”——结果。

三者不是同一条曲线。Qwen3-235B 的 SLR 接近 Opus，但 HFR 和 LPR 明显更低；GPT-OSS 的 HFR 反而高于 Qwen3-235B，但 SLR 更低。这说明“激活”和“遵守”是两种不同的能力，不能用一个“技能使用率”概括。

![两个失败模式](images/fig08-two-failure-modes.png)

*图 8：左：激活失败——模型知道该加载哪个技能，但动作格式不合法，技能正文没有进入上下文。右：遵守失败——技能加载了，但模型把条件过程当成字面脚本，第一步失败就放弃。*

![加载与遵守](images/fig09-activation-adherence.png)

*图 9：SLR 与 HFR 的二维分布。Qwen3-235B 在“高加载、低遵守”的象限，是“加载不等于使用”的最干净证据；Qwen3-32B 在“低加载、低遵守”的左下角。*

![长程漂移](images/fig10-phase-drift.png)

*图 10：三个阶段的遵守度。弱模型从 0.52 掉到 0.13，强模型从 0.89 只掉到 0.80。漂移差距约 4.3 倍。*

## 08 | 机制解释：写复盘与打比赛

论文的测量结果是清楚的：更新能力平，受益能力非单调，弱端有两个失败模式。为什么会出现这种拆分？一个有用的解释是把两种角色看成两种不同的认知任务。

**Evolver 做的是“写复盘”。** 它拿到的是一批已经执行完的轨迹、输出和分数；它不需要在当下做决策，只需要从证据里归纳“哪一步错了、缺了什么、下次该怎么做”，然后把结论写成一段可复用的程序。这是一个**回顾性、离线、以总结为主**的任务。证据已经被筛选过，输出是自然语言或技能文档，不需要在运行时执行。在这个案例里，一个 9B 模型只要能把轨迹读明白，就能写出程序同构的技能。

**Agent 做的是“打比赛”。** 它在任务开始时并不知道哪条路径会成功；它必须：

1. 判断当前任务是否需要一个 harness artifact；
2. 把“我要用这个技能”翻译成运行时合法的动作；
3. 在后续很多轮里持续遵守技能的程序；
4. 遇到意外时，按技能的条件分支走，而不是把第一步失败当成整体失败。

这是一个**前瞻性、在线、以控制为主**的任务。它要求的不是“总结能力”，而是“在长程执行中稳定地调用和遵循外部约束”的能力。这更接近基座模型的指令遵循、工具调用和多步规划能力，所以它随基座能力变化，而且不是单调的：弱模型缺执行，强模型缺空间。

这个解释也能说明为什么“9B evolver + Opus agent”是一个合理的组合：**让便宜的模型写复盘，让强的模型打比赛。** 复盘的质量在 9B 这一档已经够用；比赛的质量仍然取决于 agent。

当然，这是论文数据支持的**机理解释**，不是论文直接证明的认知机制。论文测量的是 SLR、HFR、LPR 和 phase drift；这些指标支持“激活”和“遵守”是两种不同失败，但不能把“写复盘/打比赛”的类比当成严格的因果模型。

## 09 | 设计启示：把预算花在“用”的那一侧

论文给出三条设计建议，每一条都能对应到前面的数字。

- **预算给 agent。** 证据：evolver 侧差距 ≤3.1 pp；极端配对下强 agent 仍领先 18.6–35.2 pp。做法：用便宜模型做 evolver，把强模型留给 solver。
- **训练 invocation。** 证据：SLR 25.1% vs 约 96%；Qwen3-32B 在多键动作上失败。做法：把 `load_skill` 当一等动作，严格动作 schema，训练“单动作、格式合法”的调用习惯。
- **强化长程遵守。** 证据：漂移 −0.39 vs −0.09；弱模型约 4 倍陡峭。做法：长轨迹训练、过程奖励、中途检查点、条件分支与失败恢复。

![设计启示](images/fig11-design-implications.png)

*图 11：三条设计启示及其证据：预算给 agent；把 harness invocation 写进训练；强化长程遵守。*

**第一条：预算给 agent。** 这不是说 evolver 不重要，而是说它的边际收益是二阶的。一个 9B evolver 已经能写出程序同构的技能；把 evolver 换成 Opus，在 SWE 上只多 0.6 个点（7.4 对 6.8），在 MCP 上多 2.6 个点（3.6 对 1.0），在 SkillsBench 上反而少 1.5 个点（2.3 对 3.8）。而 agent 从 Qwen3-235B 换到 Opus，在 MCP 上是 36.0 个点的基座差距。先换 solver，再考虑 evolver。

**第二条：把 invocation 写进训练。** 弱模型的激活失败不是“不知道”，而是“动作不合法”。Qwen3-32B 在多键 JSON 里把 `load_skill` 和其他字段捆在一起，runner 只接受单键动作，于是技能正文根本没进来。这个问题可以在训练里解决：把“加载技能”当成和“调用工具”同级的动作，用严格的 schema 约束输出，训练模型在需要时发出干净的单动作。论文的建议是“bake harness invocation into agent training”，不是“在 prompt 里再强调一遍”。

一个相关的工程选择是“自动注入相关技能”。它确实能降低激活失败，但会带来两个代价：上下文变长，以及不相关技能带来的干扰。论文没有测试自动注入，所以不能把它当成已被验证的替代方案。更稳妥的读法是：**自动注入是工程上的兜底，训练 invocation 才是能力上的修复。**

**第三条：强化长程遵守。** 弱模型的遵守度不是加载时一次掉下去，而是在轨迹里逐步漂移：Qwen3-32B 从 0.52 到 0.13。仅靠“把技能写得更清楚”无法解决这个问题，因为技能已经加载了；问题在于模型能否在几十轮之后仍然记得并执行它。训练上可以做的事：用长轨迹做监督或强化，奖励“过程遵守”而不只是“最终通过”，在轨迹中点设置检查点，专门训练条件分支和失败恢复。

**第四条（我们的补充，不是论文的正式建议）：把三个指标纳入评测。** 如果你在做自进化系统，只报端到端分数，就会重复论文指出的混淆。至少记录 SLR、HFR、LPR 和 phase drift；这样当系统变差时，你能判断是“没加载”“加载了没遵守”，还是“遵守了但任务太难”。

**第五条（我们的补充）：把技能写成条件过程，而不是字面脚本。** `pg-essay-to-audiobook` 的失败说明，技能里的 fallback 链如果写成“按顺序执行”，弱模型可能把它当成“逐字运行”；写成“如果 X 失败，则尝试 Y；如果 Y 失败，再尝试 Z”的条件结构，至少让“按条件分支执行”这件事在文本上更明确。这不是万能药，但它降低了“把过程当脚本”的歧义。

## 10 | 与已有工作的关系

论文把自己放在两条线的交叉处：harness engineering 和 agent self-evolution。

| 方法族 | 代表工作 | 做什么 | 与本文的关系 |
|---|---|---|---|
| Harness engineering | ReAct、SWE-agent、ToolLLM、Voyager、AWM、SkillRL、Meta-Harness | 把 prompts、tools、memory、skills、code 当作可编辑的 agent 状态 | 本文不提出新的 harness 表示，而是分析“更新”和“受益”两种模型能力 |
| 自进化 agent | Reflexion、Self-Refine、ExpeL、EvolveR、MemEvolve、MemMA、EvoSkill | 从执行经验里更新提示词、记忆、技能或工具 | 多数工作报告端到端增益；本文把增益拆成更新质量与受益能力 |
| 评测基准 | SWE-bench Verified、MCP-Atlas、SkillsBench、SEA-Eval | 提供任务、工具、技能和 verifier | 本文用三个差异基准做受控的 agent–evolver 配对 |

论文对已有工作的批评很克制：不是“这些方法错了”，而是“它们的评测口径把来源混在了一起”。一个自进化方法在某个 agent 上有效，可能因为 evolver 写得好，也可能因为这个 agent 本来就会用技能；端到端分数无法区分。本文的贡献是补上一个受控分析：独立变化 agent 和 evolver，分别测量两种能力，再检验它们是否跟随基座能力。

和 Meta-Harness 这类“离线搜索 harness”的工作相比，本文不是搜索算法，而是能力分析；和 Harness²、Evo-Harness 这类“在线自进化”的工作相比，本文不提出新的更新循环，而是告诉你循环里的瓶颈可能在哪一侧。三者可以组合：离线搜索找结构，在线进化做适配，能力分析决定预算怎么分。

## 11 | 证据边界：哪些结论成立，哪些还没有

这篇论文的结论很清楚，但边界也很清楚。下面这些点，读数字和引用结论时都值得盯住。

| 论文已支持 | 尚未建立 |
|---|---|
| 在三个基准、七个模型上，harness-updating 与基座能力没有单调关系 | 任意模型家族、任意规模、任意训练配方都成立 |
| 最好与最差 evolver 的 Δ_update 差距 ≤3.1 pp | evolver 的选择完全不重要；相对差距在某些基准上仍然不小 |
| harness-benefit 在 SWE 与 MCP 上非单调 | 所有基准都非单调；SkillsBench 的低基座区间明显更嘈杂 |
| 弱端低收益可归因于激活失败与遵守失败 | 这两个模式是弱端低收益的唯一原因；任务难度、领域知识也在起作用 |
| 弱模型的遵守度在轨迹中漂移更快 | 漂移一定由“长程指令遵循”导致；也可能是上下文管理、错误恢复等其他因素 |
| 能力预算应优先给 agent | 在任意预算、任意任务分布下都成立；evolver 的质量仍有二阶影响 |

具体来说，有十二个口径需要提醒：

1. **“flat”是相对 agent 侧而言的。** SWE 上 5.9 到 8.2 是 39% 的相对差，MCP 上 0.6 到 3.6 是 6 倍相对差；说“evolver 不重要”会过度。准确说法是“evolver 的边际收益小于 agent 的基座差距”。
2. **Δ_benefit 是 max，不是期望。** 它取的是三个锚点 evolver 里的最好结果；部署时如果你只有一个固定 evolver，实际收益可能更低。
3. **锚点集合是三个模型。** 换一组 anchor，绝对数字会变；“弱/中/强”的划分也会变。
4. **“弱 anchor”不是全模型最弱。** 极端配对用的是锚点集合内的 Qwen3-235B，不是 SWE 基座更低的 Qwen3-32B。
5. **SkillsBench 只有 86 题。** 5 次 trial 取平均，单题波动会传导到平均值；15.1 对 1.1 这种差距要谨慎，论文自己说低基座区间更嘈杂。
6. **in-situ 不是独立测试集。** 每题在更新前评分，避免了自身证据泄漏；但任务流仍来自同一基准，跨分布泛化没有测。
7. **HFR/LPR/phase 分数是 LLM judge 给的。** Judge 是 Claude Sonnet 4.6，轨迹做了模型名遮蔽；rubric 提取和判定仍有测量误差。论文给了 judge prompt，但没有报告 judge 与人类的一致性。
8. **“档位”是任务相关的。** 按 SWE 通过率，Haiku 是强端；按 SkillsBench 通过率，它是弱端。模型家族、训练配方、工具使用能力都混在“档位”里，论文没有做家族/规模的分离实验。
9. **只测了 frozen weights + harness 更新。** 没有权重微调、RL、harness–权重协同进化；这些混合方法可能改变两种能力的关系。
10. **可编辑 artifact 的范围有限。** SWE/SkillsBench 只改 skills，MCP 改 skills/prompts/memory；tools 固定。工具合成、代码 harness 等更复杂的 artifact 没有测。
11. **没有报告置信区间和显著性检验。** 表 1、表 5、表 7 都是点估计；2–3 pp 的差距在小基准上可能落在噪声里。
12. **evolver prompt 是固定的。** 换一套 prompt、换一个轨迹窗口，flat 的程度可能变化；论文固定 prompt 是为了公平，但也限制了结论的外推。

![证据边界](images/fig12-evidence-boundary.png)

*图 12：论文支持的是“在受控设置下，两种能力与基座能力的关系不同”；不支持“所有模型、所有 artifact、所有分布都如此”。*

## 12 | 工程落地清单

如果你在做自进化 agent，或者要评估别人的自进化方法，下面这份清单可以直接用。

1. **把评测拆成两笔账。** 至少分别报告“进化后的绝对分数”和“相对基座的增益”；如果可能，再拆出 evolver 侧和 agent 侧。
2. **记录 SLR。** 统计有多少轨迹真的把相关技能/记忆加载进了上下文。加载率低，先修动作协议，不要先调 prompt。
3. **记录 HFR 和 LPR。** 在“已加载”的子集里判断是否遵守、是否通过；这两个指标能把“加载了但没用”与“根本没加载”分开。
4. **看 phase drift。** 把轨迹切成加载后、中点、最终轮，分别打遵守分；如果弱模型的分数一路下滑，问题在长程执行，不在技能文本。
5. **预算优先给 solver。** 如果你的 evolver 已经是 9B 级别，先别急着换 Opus；把同样的预算花在更强的解题模型上，收益可能大一个量级。
6. **把 invocation 当一等动作。** 用严格 schema 约束 `load_skill`、`load_memory` 这类动作；训练模型在需要时发出干净的单动作，而不是把推理、计划、加载捆成一个 JSON。
7. **把技能写成条件过程。** 明确写“如果 X 失败，尝试 Y；如果 Y 失败，再尝试 Z”；避免让弱模型把 fallback 链读成“逐字执行的脚本”。
8. **在轨迹中点做检查。** 不要只在最后看通过率；在中间轮检查 agent 是否还在按技能走。弱模型的漂移是渐进的，越早发现越便宜。
9. **控制变量再比较。** 比较 evolver 时固定 agent、prompt、轨迹窗口、任务流和预算；比较 agent 时固定 evolver 集合。否则又会回到端到端分数的混淆。
10. **分基准报告。** SWE 与 MCP 的非单调最干净，SkillsBench 更嘈杂；不要用三个基准的平均分把差异抹平。

## 13 | 结论：能力账、机制账、设计账

把这篇论文压缩成三本账：

**能力账。** harness 自进化包含两种能力。harness-updating 是 evolver 从执行证据里写出有用更新的能力；harness-benefit 是 agent 在后续任务里用出这些更新的能力。前者与基座能力脱钩：七个模型、三个基准，最好与最差的 evolver 最多差 3.1 pp；在 flink-query 案例里，9B 能写出与 Opus 程序同构的技能。后者非单调：中段模型受益最大，强模型受天花板限制，弱模型受激活与遵守失败限制。

**机制账。** 弱端的低收益不是“没有提升空间”，而是“用不上”。Qwen3-32B 的技能加载率只有 25.1%，强模型约 96%；Qwen3-235B 的加载率接近 Opus，但遵守率只有 0.350 对 0.757，加载后通过率 0.022 对 0.177。遵守度还会在轨迹里漂移：Qwen3-32B 从 0.52 掉到 0.13，强模型只从 0.89 掉到 0.80。失败发生在动作协议层和长程执行层，不是“读不懂技能”。

**设计账。** 能力预算应该投给 task-solving agent，而不是 evolver；训练应该针对 harness invocation 和 long-horizon instruction following；评测应该把 SLR、HFR、LPR 和 phase drift 纳入进来。一句话：**自进化的瓶颈，往往不在“写不出”，而在“用不上”。**

如果只带走一个观点，我会选这个：**“自我进化”不是一个单一能力，而是一条能力链。** 写更新、加载更新、遵守更新、在长轨迹里坚持更新，每一环都可能断。端到端分数把这条链压成一个数，看起来像“模型会不会自我进化”，实际上把“谁写”“谁用”“在哪断”都藏起来了。这篇论文的价值，就是把这条链拆开，让你知道该在哪一环投资。

下一步可以往哪里走？论文的局限和本文的分析指向三个方向：把权重更新、RL 和 harness 更新结合起来；把分析扩展到更多模型家族、更多 artifact 类型（工具、代码 harness）；在真正的分布漂移下评估，而不是只在同一基准的任务流里做 in-situ。对工程实践来说，更现实的下一步可能是：先把 SLR/HFR/LPR 和 phase drift 做成常规监控，再谈“让 agent 自己进化”。没有这些中间指标，你只能看到最终分数，无法判断进化到底卡在哪。

---

## 参考文献

1. M. Lin, J. Wu, Z. Wang, et al. Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents. arXiv:2605.30621v1, 2026.
2. S. Yao, J. Zhao, D. Yu, et al. ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629, 2022.
3. J. Yang, C. E. Jimenez, A. Wettig, et al. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS, 2024.
4. Y. Qin, S. Liang, Y. Ye, et al. ToolLLM: Facilitating Large Language Models to Master 16000+ Real-World APIs. ICLR, 2024.
5. G. Wang, Y. Xie, Y. Jiang, et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
6. Z. Z. Wang, J. Mao, D. Fried, G. Neubig. Agent Workflow Memory. arXiv:2409.07429, 2024.
7. P. Xia, J. Chen, H. Wang, et al. SkillRL: Evolving Agents via Recursive Skill-Augmented Reinforcement Learning. arXiv:2602.08234, 2026.
8. S. Alzubi, N. Provenzano, J. Bingham, et al. EvoSkill: Automated Skill Discovery for Multi-Agent Systems. arXiv:2603.02766, 2026.
9. N. Shinn, F. Cassano, A. Gopinath, et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
10. A. Madaan, N. Tandon, P. Gupta, et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
11. A. Zhao, D. Huang, Q. Xu, et al. ExpeL: LLM Agents Are Experiential Learners. AAAI, 2024.
12. R. Wu, X. Wang, J. Mei, et al. EvolveR: Self-Evolving LLM Agents through an Experience-Driven Lifecycle. arXiv:2510.16079, 2025.
13. G. Zhang, H. Ren, C. Zhan, et al. MemEvolve: Meta-Evolution of Agent Memory Systems. arXiv:2512.18746, 2025.
14. M. Lin, Z. Zhang, H. Lu, et al. MemMA: Coordinating the Memory Cycle through Multi-Agent Reasoning and In-Situ Self-Evolution. arXiv:2603.18718, 2026.
15. Q. Zhang, C. Hu, S. Upasani, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. arXiv:2510.04618, 2025.
16. L. A. Agrawal, S. Tan, D. Soylu, et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. ICLR, 2026.
17. E. Agarwal, J. Singh, V. Dani, et al. PromptWizard: Task-Aware Prompt Optimization Framework. arXiv:2405.18369, 2024.
18. Y. Lee, R. Nair, Q. Zhang, et al. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
19. C. E. Jimenez, J. Yang, A. Wettig, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR, 2024.
20. C. Bandi, B. Hertzberg, G. Boo, et al. MCP-Atlas: A Large-Scale Benchmark for Tool-Use Competency with Real MCP Servers. arXiv:2602.00933, 2026.
21. X. Li, W. Chen, Y. Liu, et al. SkillsBench: Benchmarking How Well Agent Skills Work across Diverse Tasks. arXiv:2602.12670, 2026.
22. S. Jiang, L. Ma, Z. Hong, et al. SEA-Eval: A Benchmark for Evaluating Self-Evolving Agents beyond Episodic Assessment. arXiv:2604.08988, 2026.
23. M. A. Merrill, A. G. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
24. A. Yang, A. Li, B. Yang, et al. Qwen3 Technical Report. arXiv:2505.09388, 2025.
25. Qwen Team. Qwen3.5: Accelerating Productivity with Native Multimodal Agents. 2026.
26. S. Agarwal, L. Ahmad, J. Ai, et al. GPT-OSS-120B & GPT-OSS-20B Model Card. arXiv:2508.10925, 2025.
27. Anthropic. Claude Haiku 4.5 System Card. 2025.
28. Anthropic. Claude Opus 4.6 System Card. 2026.
29. Anthropic. Claude Sonnet 4.6 System Card. 2026.
30. X. Ning, K. Tieu, D. Fu, et al. Code as Agent Harness. arXiv:2605.18747, 2026.
