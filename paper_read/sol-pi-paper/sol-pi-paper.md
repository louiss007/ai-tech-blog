# 省钱的递归自我改进：SoL-Pi 如何自动搜出更高效的 Agent Harness

递归自我改进（Recursive Self-Improvement，RSI）听起来像是 AI 领域最诱人的一条曲线：系统用当前版本的反馈，去改进下一个版本，下一个版本又产生更好的反馈，循环往复。但这条曲线有一个很现实的摩擦：**每一次“尝试变强”都要花 token。** 读轨迹、提假设、改代码、跑实验、做验证，每一步都是模型调用；候选越差，浪费越大。于是问题变成：在把 RSI 规模化之前，能不能先让 AI 把 AI 变便宜？

NVIDIA 等机构的 SoL-Pi 就是在 harness 层回答这个问题。它没有训练新模型，也没有发明新的推理算法，而是把“改进 coding agent 的外层程序”本身变成一个可扩展的自动研究流程：152 个提案方向、535 个可执行环境、3000 多次运行、60000 多次 agent–环境交互，最后只有 4 个机制通过筛选，组合成 SoL-Pi。

结果很有冲击力：在 51 个公开任务的 EdgeBench 上，SoL-Pi 的 Efficiency 工作点把记录到的 token traffic 降低 44.7%–49.0%，API 等价成本降低约三分之一，同时保留 Pi 约 94% 的平均分；相对原生 harness（Codex 在 Sol 上、Claude Code 在 Opus 上），API 成本分别低 50.0% 和 54.3%。但这不是免费午餐：在 Terminal-Bench 4 上它比 Pi 少解 3 题，在 IMO 2026 上通过数与 Pi 持平、低于 Codex。**它赢的是“同样预算下做更多有效探索”，不是“每个任务都更强”。**

这篇文章按“问题—方法—机制—证据—边界”完整拆一遍。先给结论：**SoL-Pi 真正有价值的，不是那四个省 token 的小技巧，而是它展示了一条把 harness 改进变成可隔离、可并行、可验证的自动研究流水线；四个机制只是这条流水线跑出来的证据。**

![SoL-Pi 总览](images/fig01-overview.png)

*图 1：研究环境 → 自动研究循环 → 四个幸存机制 → 合并、冻结、held-out 评估；右侧是 Efficiency 工作点的主要数字。*

## 00 | 论文速览：先让改进本身变便宜

| 项目 | 内容 |
|---|---|
| 题目 | SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness |
| 作者 | Haozhe Liu、Tian Ye（共同一作）、Sensen Gao、Qihang Cao、Yitong Li（核心贡献）等 14 人 |
| 机构 | NVIDIA、NTU、MIT |
| 版本 | arXiv:2609.20519v1，2026-09-17，15 页，8 图 4 表 |
| 代码 | github.com/NVlabs/SoL-Pi（MIT） |
| 项目页 | nvlabs.github.io/SoL-Pi |
| 研究基座 | Pi coding agent；模型冻结，改的是 harness |
| 评测 | EdgeBench（51 个公开任务）、Terminal-Bench 4（63 个 CPU 任务）、IMO 2026（6 题，Lean 4 验证）、kernel 优化 swarm |
| 核心主张 | 在 harness 层做“受能力约束的效率搜索”；隔离验证；四个机制组合成 SoL-Pi |
| 搜索规模 | 152 个提案方向、535 个可执行环境、3000+ 次运行、60000+ 次 agent–环境交互 |

如果只记三句话：

- **RSI 的成本瓶颈在 harness 层：** 长轨迹里重复的编辑—运行往返、反复重放的大工具输出、迟迟不压缩的上下文、用前沿模型硬读长日志，都会随任务时长累积。
- **SoL-Pi 用“宽→深”的漏斗搜机制：** 外层并行探索 152 个方向，内层用可丢弃的 skill 模板做实现、独立审查、训练集验证；held-out 只在候选冻结后使用，结果不回流。
- **四个机制都只做“减少重复工作 + 保留证据”这一件事：** Action Fusion、Online Context Compact、ObservationPack、Evidence-Preserving Reducer。它们不是更聪明的推理，而是更少浪费的交互。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 01 | 为什么 token 效率是 RSI 的一阶问题 |
| 02 | 宽→深漏斗、可丢弃 lineage、两道验收门 |
| 03 | 535 个搜索环境怎么构造，EdgeBench 怎么隔离 |
| 04 | 四个机制分别在 agent 循环的哪个位置起作用 |
| 05 | EdgeBench 主结果：两个工作点、跨模型迁移、成本账 |
| 06 | Terminal-Bench 4、IMO 2026、agent swarm 的边界 |
| 07 | 消融：每个机制省多少、分数怎么变、机制怎么合并 |
| 08 | 案例：Action Fusion 的 27 次迭代 |
| 09 | 与 harness 自动化、RSI、上下文压缩工作的关系 |
| 10 | 证据边界：哪些结论成立，哪些还没有 |
| 11 | 工程落地清单：十步、伪代码、五个“不要照抄” |
| 12 | 更大的图景：pretraining the harness 与递归效率改进 |
| 13 | 结论：任务账、反馈账、证据账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 152 / 535 / 4 | 论文第 1、2 节 | 提案方向 / 搜索环境 / 幸存机制 |
| 44.7%–49.0% | 摘要、表 1/2 | Efficiency 点相对 Pi 的 token traffic 降幅 |
| 约 1/3 | 摘要 | Efficiency 点相对 Pi 的 API 成本降幅 |
| 93.7% / 94.3% | 表 1/2 | Efficiency 点保留的 Pi 平均分比例（Sol / Opus） |
| +5.3% / +12.8% | 表 1/2 | Performance 点相对 Pi 的平均分提升（Sol / Opus） |
| 9.8% / 18.2% | 表 1/2 | Performance 点相对 Pi 的 token 效率提升 |
| 50.0% / 54.3% | 论文图 1(b) | 相对 Codex / Claude Code 的 API 成本降幅 |
| 15 vs 18 | 表 3 | Terminal-Bench 4 解出题数：SoL-Pi vs Pi/Codex |
| 3 vs 5 | 表 3 | IMO 2026 通过数：SoL-Pi vs Codex |
| −26.8% | 论文图 5 | SoL-Pi swarm 相对 Pi swarm 的 API 成本降幅 |

三个术语口径必须先说清楚，否则后面容易误读：

**第一，harness 是模型权重之外的那层程序。** 它决定模型每一步看到什么状态、能调用哪些工具、工具结果怎么呈现、什么时候压缩上下文、失败后怎么恢复、什么时候停止。论文把 agent 写成 `A = (π, H)`：π 是冻结的 backbone policy，H 是可编辑的 harness。SoL-Pi 不改 π，只改 H。

**第二，这里的 RSI 是 harness 层的递归，不是权重层的自我进化。** 当前 harness 的轨迹反馈被用来改进 harness，改进后的 harness 又改变后续行为；但改进器本身没有被递归修改。它更接近“自动化的 harness 工程”，而不是 Darwin Gödel Machine 那种“连改进程序本身都可编辑”的元认知自修改。

**第三，Efficiency 和 Performance 是两个工作点，不能混着引用。** Efficiency 点是固定四机制全栈，追求最省 token；Performance 点是每个后端从单机制里挑平均分最高的那个，追求更高分。前者约 94% 的 Pi 分数、省三分之一成本；后者分数更高、但 token 节省少得多。后文会反复区分。

## 01 | 问题：为什么 token 效率是 RSI 的一阶问题

过去两年，coding agent 的能力提升有很大一部分来自 harness，而不是新权重。SWE-agent 很早就展示过：围绕同一个模型，重新设计 agent–computer interface（怎么读文件、怎么编辑、怎么执行、怎么呈现反馈），就能显著改变仓库级软件工程的表现。到了长程任务，这种“外围设计”的权重更大：轨迹从几分钟变成几小时，上下文不断累积，工具输出反复重放，模型往返次数线性增长，token 成本也就从“小钱”变成“一阶系统问题”。

论文把已有的降本路线归成三类：更快 attention kernel 和更好的 serving（降低每 token 价格）、量化/压缩（降低模型成本）、更便宜模型或模型路由（把请求分给小子模型）。这三类都很重要，但都是**模型侧或基础设施侧**的优化。SoL-Pi 走的是正交的第四条路：**harness 侧**——不改权重，改模型与环境之间的交互方式，减少无效 token。

这条路径的难点在于耦合。工具使用、上下文管理、验证、委派、恢复、终止这些模块互相咬合：一个局部看起来省钱的改动，可能把成本推到后面的阶段；一个看起来更快的终止，可能让 agent 少做了必要的验证；一个更激进的压缩，可能把后续决策需要的证据删掉。于是 harness 工程长期是手工活：工程师读长轨迹、找重复失败模式、猜原因、改 prompt 或工具 schema、再跑一遍。吞吐量取决于人能读多少条轨迹。

SoL-Pi 的做法，是把这件事交给一个 RSI 风格的自动研究循环：

1. 研究 AI 观察另一个 agent 在基础 harness 上的执行轨迹；
2. 从轨迹里找重复的 overhead，形成候选 harness 改动；
3. 在准备好的研究环境里实现、测试、筛选；
4. 能力与效率两道门决定去留；
5. 留下的结果指导下一次提案。

这个循环确实是递归的：当前系统的反馈，被用来改进塑造后续行为的 harness。但它也继承了机器学习里最古老的风险：**你在用来做决策的数据上评估，决策本身又依赖之前的评估。** 如果搜索反复在同一个 evolve set 上试错，它很容易把“这批任务的评分口味”写进 harness，而不是学到一个可迁移的机制。论文引用的 Wang 等人工作就发现：一些进化出来的 harness 在 held-out 任务上收益有限，甚至会被高估。

所以 SoL-Pi 的第一原则不是“搜得更猛”，而是“**把搜索反馈和最终验证分开**”。这也是它和很多 harness 进化工作的关键区别。

![RSI 的成本循环与三条设计原则](images/fig02-problem.png)

*图 2：harness 层的 RSI 循环；四条降本路线；以及 SoL-Pi 用来防止“拟合任务”的三条设计原则。*

## 02 | 方法：宽→深漏斗，把失败隔离在 lineage 里

### 2.1 外层：152 个方向，先做 Oracle 分析

SoL-Pi 的搜索从一个很宽的假设池开始：152 个提案方向，分成六个家族——Context（24）、Progress（26）、Tools（26）、Delegation（15）、Prompt & Policy（15）、Improvement & Evaluation（46，家族计数来自项目页）。这些家族按“假设从哪里来”分类，而不是限制“改动必须实现在哪里”。比如 ObservationPack 最初来自两个 Context 假设（C23、C24），最后落点在 observation boundary，而不是上下文管理器。

在分配 rollout 预算之前，系统先做一轮 **Oracle Analysis**：只读已有开发轨迹，估算“基础 harness 里哪些工作是可以避免的”。每个被选中的方向必须指出一个具体的 overhead 来源，并提出一个对应的 harness 改动。这个前置筛选很关键：它避免把预算花在“听起来很酷但说不清省什么”的方向上，也让后面的失败更容易归因。

### 2.2 内层：每个 lineage 是一份可丢弃的 skill 模板

每个独立搜索都是一个“一次性”的 skill 模板实例：复制模板、设参数、跑完、保留候选与证据、丢弃改过的 orchestration 代码。这样做的原因很实际：如果所有实验共享一套不断膨胀的协调代码，每加一个实验就要改分支、加测试、维护兼容性；而一次性模板把“扩展”变成“复制实例”，而不是“继续扩张一个中心协调器”。

论文把每个 lineage 的内部循环写成：

```text
propose → implement → independent review
        → in-trajectory validation
        → retain / revise / discard
```

它沿用了 Karpathy 的 autoresearch 实验循环（提案、实现、跑固定实验、看结果、保留或丢弃），但加了三处改造：

- **Ralph Loop 式实现：** 实现 agent 反复改，直到满足一个显式的完成标准；然后由另一个独立 reviewer 检查行为契约，失败就返修。
- **Map–Reduce 分析：** 多条探索轨迹分别交给独立 analyzer，每个 analyzer 只看一条轨迹，找重复动作、上下文增长、大 observation、稀疏诊断信号；reducer 再把它们汇总成候选级证据，喂给下一轮提案。
- **两段式验证：** 先在训练集上筛查，候选冻结后再上 held-out；held-out 的轨迹不进入后续分析，失败只拒绝候选，不回到搜索里修补。

这三个改造对应三个工程问题：实现质量、多轨迹归因、验证隔离。它们都不“聪明”，但都是把自动研究从 demo 变成流水线的必要零件。

### 2.3 两道验收门：能力下限 + 效率改进

SoL-Pi 在搜索开始前就固定三样东西：能力指标、可接受容差、效率指标。它们对优化 agent 不可见，防止它“改评分标准”。候选要过两道门：

1. **能力门：** 每个能力指标都必须落在预先声明的容差内；
2. **效率门：** 至少一个声明的效率指标必须改善。

过门之后，保留在声明指标下不被支配的候选（nondominated）。注意这是**逐机制**的门：单个机制允许很小的能力损失，组合起来可能累积；所以最终全栈只保留约 94% 的 Pi 分数，论文对此是明说的。它真正排除的是“靠少干活省 token”——提前停、跳过验证、删掉完成任务所需的证据。

### 2.4 为什么“计数”不是 scaling law

论文反复强调：152 个方向、535 个环境、3000+ 次运行、60000+ 次交互，这些数字描述的是**搜索规模**，不是一条可外推的 scaling law。它没有做“环境数 × 想法数 → 收益”的受控实验，也没有证明继续加倍就一定有收益。这个自我限制很重要；后文讲“pretraining the harness”时还会回到这一点。

![宽→深漏斗](images/fig03-funnel.png)

*图 3：152 个方向、六个家族、Oracle 分析、独立 lineage、4 个幸存机制；失败 lineage 不影响其他 lineage。*

### 2.5 项目页补充：三种 orchestration 设计

论文正文对“怎么组织几百个并发实验”讲得比较克制，项目页给了一段很有价值的工程史：他们试过三种设计。

| 设计 | 编排放在哪 | 优点 | 规模化时先坏在哪 |
|---|---|---|---|
| 编译式 workflow | YAML 描述、编译成固定图 | 交接清晰 | 固定图覆盖不了边界情况，频繁停下来人工修 |
| 代码编排 | 一个 lead agent 写协调代码、运行时组装 | 运行时灵活 | 协调器代码持续膨胀，启动新实验可能要改十几个小时 |
| 一次性 skill loop | 一份最小循环模板，每次复制、跑完丢弃 | 易并行扩展 | 模板本身必须一直保持正确 |

最后选了一次性 skill loop。这不是说它更“先进”，而是它在“几百个想法 × 几百次研究迭代”的规模下，把维护成本放到了唯一一个共享依赖上：模板。这个细节对想做自动研究流水线的人，比四个机制本身更有参考价值。

## 03 | 搜索环境：535 个可执行环境，与 EdgeBench 严格隔离

搜索能不能发现可迁移的机制，很大程度上取决于“在什么环境里搜索、在什么环境里验证”。SoL-Pi 用了两个完全分开的集合。

### 3.1 两个环境家族

**仓库派生（495 个）。** 每个环境从一个 GitHub issue–PR 对出发：issue 定义任务，PR 提供被接受的 patch 和变更历史，作为参考轨迹。环境恢复到修复前的 commit，离线安装依赖；PR 和 maintainer 的回归测试对 agent 隐藏。只有满足“patch 前测试失败、patch 后测试通过”的环境才会被保留。这样任务、参考轨迹、验证器三者是一致的。

**Verifier 驱动（40 个）。** 先生成一个可执行的 verifier 来定义成功，再围绕它构造任务环境。它不需要参考轨迹，允许多条正确路径；主要使用 Terminal-Bench-2 风格的 verifier 接口。它的作用是让搜索不局限于仓库历史，覆盖更开放的问题求解。

两个家族合计 535 个可执行环境，支撑“自动评估 + 真实软件变更 + 开放问题”的组合。

### 3.2 EdgeBench 的隔离

EdgeBench 的 51 个公开任务完全不参与搜索。论文把它留到候选冻结之后：其中 11 个用于单向验收冻结候选，40 个用于最终泛化评估。任务、verifier、反馈都不进入搜索循环；held-out 结果不回流，失败只拒绝候选，不触发修补或新一轮搜索。

论文还强调：不使用 EdgeBench 的数据或 verifier 作为环境合成的来源或模板。这样 EdgeBench 分数才是“对未见任务和 verifier 设计的迁移证据”，而不是“搜索时已经见过的答案”。

![535 个搜索环境与 EdgeBench 的隔离](images/fig04-environments.png)

*图 4：495 个仓库任务 + 40 个 verifier 任务 = 535 个搜索环境；候选冻结后才进入 EdgeBench（11 个单向验收 + 40 个最终评估），结果不回流。*

## 04 | 四个机制：只做“减少重复 + 保留证据”

四个机制都通过能力约束筛选，分别作用在 agent 循环的四个位置：

| 机制（作用位置） | 关键设计 |
|---|---|
| AF（动作执行） | 编辑/写入后紧跟测试、构建、运行命令时，合成一次工具调用，返回一个 observation；需要检查修改结果的命令仍分开。 |
| OCC（上下文） | 在 `update_plan` 的计划步完成边界，估算剩余请求与压缩收益；过成本门才压缩，接近窗口上限时强制压缩。 |
| OP（观察） | 单次工具结果 > 10 KiB：前两次请求完整发送，第三次起换成句柄 + 头尾摘录；原文本地归档，可按页召回。 |
| EPR（委派阅读） | 白名单命令的 build/test 日志 ≥ 4 KiB：便宜模型抽证据成 receipt，确定性 verifier 校验；失败/凭证可疑/无压缩则回退原文。 |

*AF = Action Fusion；OCC = Online Context Compact；OP = ObservationPack；EPR = Evidence-Preserving Reducer。*

![四个机制的执行路径](images/fig05-mechanisms.png)

*图 5：四个机制分别作用于编辑、上下文、观察、阅读四个阶段；灰色是基线路径，绿色是机制路径，红色是失败/回退。*

### 4.1 Action Fusion：把“编辑—运行”合成一次往返

基础 Pi 经常出现这样的序列：编辑一个文件，然后单独发一条命令去测试、构建或运行。Action Fusion 把这两个动作合成一次工具请求：harness 在本地应用修改并执行跟进命令，把两个结果放在一个 observation 里返回，省掉中间那次模型决策。

它不是无脑合并。需要先看修改结果才能决定下一步的命令，仍然保持分开；Action Fusion 只合并那些“编辑后紧跟一个可预测验证命令”的局部序列。实现上，它给文件修改工具加了一个可选的 `then_run` 参数。

这个机制很窄，但收益来源很干净：它省的是**一次模型往返**，不是少做验证。本文第 08 节的案例研究显示，Oracle 分析估计 12.3% 的跨轮转换存在这种相邻动作，bash 占观察到的下一动作的 85.1%；在全触发反事实下，模型轮数可降 10.8%，token 可降 11.5%。注意这是轨迹派生投影，不是实测重跑。

### 4.2 Online Context Compact：在计划步边界算压缩账

大多数 harness 的压缩触发是“上下文快到窗口上限了”。这个时钟有两个问题：一是太晚，前面已经为重复上下文付了很多钱；二是太粗，压缩可能发生在任务中途，破坏正在使用的信息。

Online Context Compact 换了一个时钟：**计划步完成**。agent 通过 `update_plan` 维护计划；每当一个计划步完成，harness 重新评估是否值得压缩。它用两个量估计未来请求数：

- 已完成步之间的实际请求数，推算剩余步还需要多少请求；
- 按当前上下文增长速度，填满窗口还需要多少请求。

两者取较小值，作为“如果不压缩，未来还要发多少请求”的估计。然后过一道成本门：**预计的输入节省，是否大于重写 prompt cache 的额外成本？** 只有划算才调用 Pi 的原生压缩；如果接近窗口上限，即使不划算也要压缩，前提是压缩确实能缩短上下文。

还有两个细节：越往后压缩，之前没回收的重写成本越高，所以要求的节省边际更大；成本门只按上下文大小和 cache-write/read 价格比估算重写开销，不单独给 summarization 调用定价。仓库示例配置里的 `cacheWriteReadRatio` 是 12.5。

这个机制最容易被误解成“更早压缩”。它其实不是：它是在**语义完成点**重新考虑压缩，并且用经济账决定做不做。早压缩不一定省，因为 cache 重写本身要钱；晚压缩也不一定贵，因为长前缀可能一直被复用。

### 4.3 ObservationPack：大输出只发两次，之后给句柄

长轨迹里，一个大工具结果（文件内容、搜索结果、构建日志）会在后续每次请求里重复出现，哪怕其中大部分内容已经不再影响决策。ObservationPack 的做法是给大结果一个生命周期：

- 超过 10 KiB 的结果，本地归档；
- 接下来的**两次** provider 请求，仍然完整发送；
- 从第三次请求开始，替换成稳定句柄、原始大小、以及头尾完整行的短摘录（约 1 KB）；
- agent 可以按句柄召回精确分页；小结果不变。

项目页给了 V2 的实现参数：头 2,048 字节、尾 1,536 字节、两次完整发送；实现缩到 315 行、两个 hook，契约是 fail-open。配对 A/B 的结果是：provider 账单降 23.58%，单次响应成本降 23.73%，归一化分数 +22.92%，响应数只变 +0.20%。最后这个数字很重要：它说明省的是“每次响应更便宜”，不是“少发响应/少做事”。

### 4.4 Evidence-Preserving Reducer：把读日志委派给便宜模型，但收据必须可验证

build/test 日志往往很长，但真正影响下一步决策的只有几行。Evidence-Preserving Reducer 把“第一次读日志”委派给一个便宜模型（论文用 GPT-5.6 Luna at high），让它把关键证据抽成一张紧凑 receipt；但主 agent 不会直接相信这张收据，而是先过一个确定性 verifier：

- schema 是否正确；
- source hash 是否匹配归档原文；
- exit status 是否一致；
- 引用的原文片段是否逐字匹配；
- 收据是否真的更小。

任何一项失败、或者怀疑日志里有凭证、或者收据没有带来尺寸收益，就回退到原始日志。Reducer 只处理预定义命令的 build/test 日志；文件读取和搜索结果绕过它。它先于 ObservationPack 处理；ObservationPack 识别到 receipt 标记后跳过，避免把已验证的证据再压缩掉。

这个机制的设计哲学很值得学：**委派可以便宜，但证据不能便宜。** 便宜模型只负责“提取”，不负责“诊断和行动选择”；主 agent 仍然对后者负责。这也是它和“让模型总结一下日志”最大的区别：总结是概率性的，收据是确定性的、可核对的。

### 4.5 四个机制为什么能组合

它们作用在不同阶段，覆盖不同的浪费来源：

- 编辑时：Action Fusion 省一次往返；
- 输出时：Reducer 把长日志变成可验证收据，ObservationPack 避免大结果反复重放；
- 上下文增长时：Online Compact 在计划步边界算账；
- 阅读时：Reducer 把“读”委派出去，但保留证据链。

论文的合并分析显示，四个机制全开时，每个机制在各自触发任务上的 token 效率增益都高于单独启用（27.4/29.0/29.0/28.7 vs 24.7/20.9/20.1/10.2）。ObservationPack 在全栈里变得更挑剔（触发率 80.4%→56.9%，强度 8.59→1.66），很可能是因为和 Reducer 在“大 observation”上重叠。论文的措辞很谨慎：这是“与互补性一致的模式”，不是严格的交互效应分解。

## 05 | 实验设置与主结果：两个工作点，两种取舍

### 5.1 评测设置

论文在四个场景上评估：

- **EdgeBench：** 51 个公开任务（共 134 个），长程 coding agent 任务；论文用公开集评估，其中 11 个用于冻结候选的单向验收，40 个留作最终泛化评估。
- **Terminal-Bench 4：** 63 个 CPU-only 任务；GPU 依赖任务因基础设施限制被排除。
- **IMO 2026：** 6 道题，要求用 Lean 4 形式化并验证；每题最多 150 分钟。
- **Kernel 优化 swarm：** Anthropic 原始的 performance take-home，用模拟机器 cycles 计分；20 个 worker，两小时一轮。

指标有三个：平均分、记录到的 token traffic（十亿）、API 等价成本。Token 效率定义为“每单位平均分的 API 成本”（$/score）。所有对比都在 xhigh 推理强度下跑；成本按 2026-08-17 的 API 价格计算。

### 5.2 EdgeBench 主结果

先看 GPT-5.6 Sol（搜索后端）：

| 配置 | Tokens (B) | API cost | 平均分 | 效率 ($/score) |
|---|---|---|---|---|
| Codex | 3.054 | $1,787 | 34.7 | 1.0086 |
| Pi | 2.154 | $1,339 | 44.8 | 0.5855 |
| SoL-Pi Efficiency | 1.099 | $894 | 42.0 | 0.4174 |
| SoL-Pi Performance | 2.022 | $1,271 | 47.2 | 0.5280 |

Efficiency 点用 1.10B token，比 Pi 少 49.0%；API 成本低 33.2%；平均分 42.0，保留 Pi 的 93.7%。Performance 点把平均分从 44.8 提到 47.2（+5.3%），token traffic 只降 6.1%，token 效率提升 9.8%。

再看 Opus 5（held-out 后端；SoL-Pi 在 Sol 上开发，未做任何再搜索或适配）：

| 配置 | Tokens (B) | API cost | 平均分 | 效率 ($/score) |
|---|---|---|---|---|
| Claude Code | 2.005 | $2,535 | 43.7 | 1.1377 |
| Pi | 2.370 | $1,741 | 44.8 | 0.7625 |
| SoL-Pi Efficiency | 1.310 | $1,158 | 42.2 | 0.5376 |
| SoL-Pi Performance | 2.102 | $1,605 | 50.5 | 0.6235 |

Efficiency 点在 Opus 上保留 94.3% 的 Pi 分数，token traffic 降 44.7%，API 成本降 33.5%。Performance 点更夸张：平均分 50.5，比 Pi 高 12.8%，token traffic 还少 11.3%，token 效率高 18.2%。

这就是论文摘要里“comparable performance + 44.7–49.0% fewer tokens + about one third lower cost”的来源：它说的是 **Efficiency 点**。如果你只记“分数更高”，那对应的是 **Performance 点**，它的 token 节省小得多。两个点都合理，但适用场景不同。

![成本—分数平面](images/fig06-frontier.png)

*图 6：两个后端的成本—分数平面。Efficiency 点更便宜但分数略低；Performance 点更便宜且更高分，但 token 节省更少；Codex/Claude Code 在各自后端都更贵、分数更低。*

### 5.3 相对原生 harness

论文图 1(b) 给了更直观的对比：

- GPT-5.6 Sol：Codex $1,787 → SoL-Pi $894，省 50.0%；
- Opus 5：Claude Code $2,535 → SoL-Pi $1,158，省 54.3%。

按论文的估算，专业研究者在一道题上连续工作一小时，SoL-Pi 相对原生 Codex/Claude Code 每小时省 $8.75–$13.50，相对 Pi 省 $4.36–$5.71。这个数字是 API 等价价格下的估算，不是实际账单；真实节省取决于模型后端、缓存价格、服务层级和重试策略。

### 5.4 Token 降了 49%，为什么成本只降 33%？

因为 token traffic 和账单不是一回事。Token traffic 包含 input、cache read、cache write、output 四类，价格不同；压缩上下文会减少 cache read，但可能增加 cache write。论文表 4 显示：在 GPT-5.6 Sol 上，全栈把 cache-read 从 2.1326B 降到 1.0605B，cache-write 从 0.0141B 升到 0.0316B，总成本仍从 $1,339 降到 $894。

这也是论文反复强调的一个评测原则：**看整个任务的总成本，不要只看 cache 命中率。** 保留长前缀不一定最便宜；缩短上下文也不一定最贵，关键是把重写成本和后续节省一起算。

### 5.5 跨模型迁移：触发变少，但触发时仍有效

SoL-Pi 只在 GPT-5.6 Sol 的轨迹上搜索，Opus 5 是 held-out 后端。结果显示：Opus 上四个机制的触发率和触发强度整体更低，但每个配置在触发任务上仍然改善 token 效率，全栈也保持了相似的“分数—效率”权衡。

最明显的迁移落差是 Online Context Compact：触发率从 92.2% 降到 33.3%，增益从 20.9% 降到 10.2%。Action Fusion 的触发率几乎不变（78.4%→76.5%），但平均触发强度从 70.58 降到 13.54；ObservationPack 的增益从 35.8% 降到 25.5%。这些差异说明：**机制的可迁移性不一样**。和具体计划结构、缓存价格、模型行为强相关的机制，换后端后会更“挑食”。

## 06 | 跨基准与 swarm：效率是通用的，能力不是

### 6.1 Terminal-Bench 4：少解 3 题，但总成本低 26.3%

| Harness | 解出 / 63 | 总模型成本 | 每题成本 |
|---|---|---|---|
| Codex | 18 | $272.35 | $15.13 |
| Pi | 18 | $286.45 | $15.91 |
| SoL-Pi | 15 | $211.12 | $14.07 |

SoL-Pi 解出 15 题，比 Codex/Pi 少 3 题；总成本比 Pi 低 26.3%，每题成本低 11.6%。论文的结论是“效率增益泛化到 EdgeBench 之外，且总成本更低”——这句话成立，但它没有说“能力不降”。读这张表要同时看两列：**成本赢了，解出数输了。**

### 6.2 IMO 2026：与 Pi 持平，低于 Codex

| Harness | 通过 / 6 | 总模型成本 | 每题成本 |
|---|---|---|---|
| Codex | 5 | $114.47 | $22.89 |
| Pi | 3 | $75.95 | $25.32 |
| SoL-Pi | 3 | $62.69 | $20.90 |

SoL-Pi 通过 3 题，和 Pi 持平，低于 Codex 的 5 题；总成本最低，每题通过成本也最低（$20.90）。这再次说明：它优化的是“单位预算的有效性”，不是“绝对能力上限”。

### 6.3 Agent swarm：更省的 worker 让集体搜索走得更远

Swarm 实验用的是 kernel 优化：一个 Codex（GPT-5.6 Sol xhigh）协调 20 个 GPT-5.6 Luna xhigh worker，五个小组、每组四人，组内有共享证据板，协调器在组间传递发现；只有协调器提交不可变候选快照、并通过独立验证的严格改进，才更新共享最优。

| 配置 | 最终 cycles（越低越好） | 模型成本 | 速度阈值 |
|---|---|---|---|
| 单 agent（Sol） | 1,333 | $39.20 | 8/8 |
| 20 × Pi worker | 1,366 | $82.12 | 7/8 |
| 20 × SoL-Pi worker | 1,127 | $60.11 | 8/8 |

SoL-Pi swarm 比 Pi swarm 少 17.5% cycles、低 26.8% 成本，并通过全部 8 个速度阈值；Pi swarm 只过 7 个，差在最后一个“少于 1,363 cycles”的门槛。但单 agent 仍然是最便宜的（$39.20），只是 cycles 更多（1,333）。所以正确的读法是：**SoL-Pi 让“20 个 worker 的集体搜索”在同样预算下更有效，而不是让 swarm 比单 agent 更便宜。**

![跨基准结果](images/fig07-cross-benchmark.png)

*图 7：Terminal-Bench 4、IMO 2026、swarm 三个场景。SoL-Pi 在成本上普遍占优，但在 TB4 少解 3 题、IMO 与 Pi 持平。*

## 07 | 消融：每个机制都省钱，但分数账不一样

### 7.1 单机制加一评估

论文表 4 的做法是“从 Pi 出发，每次只加一个机制”，在两个后端上各跑一遍：

| 配置（Sol） | Tokens (B) | API cost | 平均分 | 效率 ($/score) |
|---|---|---|---|---|
| Pi | 2.154 | $1,339 | 44.8 | 0.5855 |
| + AF | 1.897 | $1,235 | 46.7 | 0.5190 |
| + OCC | 1.288 | $935 | 42.0 | 0.4365 |
| + EPR | 1.938 | $1,200 | 44.6 | 0.5274 |
| + OP | 2.022 | $1,271 | 47.2 | 0.5280 |
| 全栈 | 1.099 | $894 | 42.0 | 0.4174 |

*AF = Action Fusion；OCC = Online Context Compact；EPR = Evidence-Preserving Reducer；OP = ObservationPack。*

在 Opus 5 上，排序变了：Action Fusion 的平均分最高（50.482），ObservationPack 的成本最低（$1,176），全栈仍然是最低 token/成本（1.310B / $1,158），但平均分 42.224。论文的总结是：每个组件在两个后端都降低总 token；Sol 上 ObservationPack 分数最高，Opus 上 Action Fusion 分数最高；全栈在两个后端都是最低 token 和最低成本。

这张表最有信息量的不是“谁最好”，而是**每个机制的能力代价不同**：

- Action Fusion 在 Sol 上 +1.83 分、省 7.8% 成本；在 Opus 上 +5.73 分、省 7.8% 成本。几乎是“白捡”。
- Online Compact 在 Sol 上 −2.84 分、省 30.2% 成本；在 Opus 上 +4.40 分、省 11.7%。它的收益高度依赖后端和任务结构。
- Evidence Reducer 在 Sol 上 −0.20 分、省 10.4%；在 Opus 上 −1.35 分、省 16.4%。省得越多，能力代价越明显。
- ObservationPack 在 Sol 上 +2.38 分、省 5.1%；在 Opus 上 +2.29 分、省 32.4%。它是“低风险、后端相关”的省法。
- 全栈在 Sol 上 −2.83 分、省 33.2%；在 Opus 上 −2.53 分、省 33.5%。逐机制的小损失确实会累积。

![单机制消融](images/fig08-ablation.png)

*图 8：每个机制相对 Pi 的成本降幅与分数变化。绿色是 Sol，青色是 Opus；所有机制都降成本，但分数账差异很大。*

### 7.2 激活模式：Opus 上更“挑食”

论文图 6 给了四个机制在两个后端上的触发率、触发强度和触发任务上的 token 效率增益。几个值得记的数：

| 机制 | Sol 触发率 | Opus 触发率 | Sol 增益 | Opus 增益 |
|---|---|---|---|---|
| AF | 78.4% | 76.5% | 23.3% | 24.7% |
| OCC | 92.2% | 33.3% | 20.9% | 10.2% |
| EPR | 39.2% | 23.5% | 20.9% | 20.1% |
| OP | 80.4% | 68.6% | 35.8% | 25.5% |

*AF = Action Fusion；OCC = Online Context Compact；EPR = Evidence-Preserving Reducer；OP = ObservationPack。*

Online Compact 是迁移落差最大的：它在 Sol 上几乎每个任务都触发（92.2%），在 Opus 上只有三分之一（33.3%），增益也从 20.9% 掉到 10.2%。这不奇怪：它的触发依赖 `update_plan` 的计划步结构、上下文增长速度和 cache 价格比；换一个模型，这些分布都会变。

Action Fusion 的触发率很稳，但强度从 70.58 降到 13.54。也就是说，Opus 上仍然会在“编辑后运行”的场景触发，但每个触发任务里的平均触发次数少了很多。它的增益反而略高（23.3%→24.7%），说明单次融合的质量没有下降。

### 7.3 合并：互补性一致，但不是严格分解

论文图 7 比较“单独启用”和“四机制全开”：

| 机制 | 增益（单独→全栈，%） | 触发率（%） | 强度 |
|---|---|---|---|
| AF | 24.7→27.4 | 78.4→92.2 | 70.6→55.3 |
| OCC | 20.9→29.0 | 92.2→92.2 | 2.0→2.4 |
| EPR | 20.1→29.0 | 39.2→41.2 | 3.4→7.7 |
| OP | 10.2→28.7 | 80.4→56.9 | 8.6→1.7 |

每个机制在全栈里的增益都高于单独启用；ObservationPack 变得更挑剔（触发率和强度都降），很可能是因为 Reducer 先处理了一部分大日志，二者在“大 observation”上重叠。论文明确说：这些比较用的是各自触发任务子集，不能隔离交互效应；它只能说“与互补性一致”，不能说“已经分解出交互项”。

![迁移与合并](images/fig09-activation.png)

*图 9：Opus 上触发率整体更低；全栈下每个机制的增益都高于单独启用，但各自触发子集不同。*

## 08 | 案例：Action Fusion 的 27 次迭代

Action Fusion 是四个机制里最适合讲“自动研究到底怎么工作”的一个，因为它的轨迹完整、指标清晰、失败也可见。论文记录了 27 次迭代，分四个阶段：

| 阶段 | 迭代 | 关键结果 |
|---|---|---|
| 01 Oracle 分析 | 0–1 | 12.3% 的跨轮转换是相邻编辑/写入→命令；bash 占 85.1% |
| 02 基线构建 | 1–6 | 纯 prompt 触发不可靠；扩展工具 schema 后 87.7% 采用率、0 次非法调用 |
| 03 Prompt/schema 优化 | 7–24 | 10 个搜索 batch；触发率非单调，最终 100%；任务分 87.0 |
| 04 最终验证 | 26–27 | 独立最终检查；发布行为确认 |

几个细节值得展开：

**第一，Oracle 分析先量化机会。** 它没有直接说“加一个融合工具吧”，而是先测：12.3% 的跨轮转换存在相邻的编辑/写入→命令；bash 占观察到的下一动作的 85.1%。然后做一个反事实投影：如果 149 个候选全部触发，模型轮数从 1,386 降到 1,237（−10.8%），token 从 32.38M 降到 28.64M（−11.5%）。这是“轨迹派生投影”，不是实测重跑；它的作用是证明机会存在，不是证明收益一定实现。

**第二，纯 prompt 触发不可靠。** 基线阶段发现，只靠提示词让模型主动使用融合动作，采用率不稳定；于是 agent 修改了工具 schema，把融合动作直接暴露出来，得到 87.7% 的采用率和 0 次非法调用。这个转折很关键：**机制的可发现性和可执行性，往往比提示词措辞更重要。**

**第三，agent 自己发明了中间指标。** 在 prompt/schema 优化阶段，它把“触发率”加入验收指标，而不是只看最终任务分。在 18 次探索里，触发率曾低到 28.3%；10 个保留 batch 中，第 10 个达到 100% 触发、87.0 任务分，被选中。这个行为说明自动研究不只是“改 harness”，它还会**发明用于指导自己的测量**。

**第四，最终验证是独立的。** 候选冻结后，跑独立最终检查，确认发布行为，才进入组合 harness。这一步看起来平淡，但它是“自动研究”和“自动调参”的分界线：前者需要在冻结后接受一次不回流的外部检验。

![Action Fusion 的 27 次迭代](images/fig10-action-fusion.png)

*图 10：Action Fusion 的四阶段时间线、10 个搜索 batch 的触发率曲线，以及全触发反事实的轮数/token 投影。*

## 09 | 相关工作：它在谱系里的位置

### 9.1 Agent harness 与自动 agent 设计

SWE-agent 最早系统性地展示了 agent–computer interface 的重要性：同一个模型，换一套读写/执行/反馈接口，仓库级任务表现会显著不同。后续工作把 interface、context management、tool use、delegation 当成系统级设计问题；到了长程任务，这些选择的复利更大。

自动 agent 设计这条线，目标各不相同：GEPA 通过反思执行轨迹改进 prompt；ADAS 把 agent 设计表述成代码搜索；AFlow 搜索 workflow 结构；AgentSquare 搜索模块化组件。RSI 方向的理论根子是 Gödel Machine；Darwin Gödel Machine 让 agent 迭代修改并评估自己的代码；Hyperagents 进一步把“元层改进程序”也变成可编辑的。SoL-Pi 借用的是这条线的“自动研究”框架，但把搜索对象收窄到 harness 机制，并保持底层模型冻结。

### 9.2 自动 harness 优化

直接相关的工作包括：

- **AutoHarness：** 合成环境特定的代码 guard，某些设置下合成完整代码策略；
- **RHI（Recursive Harness Self-Improvement）：** 针对单个任务迭代改进 agent loop 的 prompt 级规范；
- **Meta-Harness：** 搜索可执行 harness 程序，用先验代码、分数、执行轨迹维护“任务性能—上下文成本”的 Pareto 前沿；
- **AHE（Agentic Harness Engineering）：** 从轨迹证据进化模块化 coding harness 组件，并评估跨任务/跨模型迁移；
- **MemoHarness：** 存执行经验，在推理时按测试用例适配 harness 配置。

这些工作都在回答“怎么自动改 harness”。SoL-Pi 的差异主要在三点：**搜索目标被约束成“能力下限内的效率改进”**；**搜索过程用宽→深漏斗 + 隔离验证**；**最终交付的是四个可组合的机制，而不是一个端到端的 harness 程序**。它不声称自己比所有方法都强，只声称这条流水线能产出可迁移的效率机制。

Wang 等人的 held-out 评估批评是这条线共同的警钟：如果搜索和评估任务重叠，进化出来的 harness 很容易被高估。SoL-Pi 的回应不是“我们的搜索更好”，而是“我们把最终验证隔离了，并且明确报告能力代价”。

### 9.3 上下文与 token 高效 agent

上下文压缩这条线也很拥挤：LLM-as-Code 把确定性控制流搬进代码，减少上下文累积；AgentDiet 删除冗余/过时的轨迹内容；ACON 优化 observation 和交互历史的压缩；Context-Folding/AgentFold 用轨迹折叠和压缩管理上下文；Context as a Tool 把上下文维护变成显式 agent 动作；ACE 通过执行反馈积累和精炼可复用策略。

SoL-Pi 与它们的区别是“发现方式”而不是“压缩算法”：它不提出一个新的 summarizer，而是把“什么时候压缩、压缩什么、怎么保留证据”当成 harness 机制，交给自动研究去发现和筛选。四个机制里，Online Compact 和 ObservationPack 都能在现有上下文工作里找到影子；SoL-Pi 的贡献是把它们放进同一条受约束的搜索流水线，并验证组合效果。

## 10 | 证据边界：哪些结论成立，哪些还没有

这篇论文的写作相对克制，但公众号转述时很容易把“Efficiency 点”和“Performance 点”混在一起，把“约 94% 分数”说成“持平”，把“两个后端”说成“通用”。下面把边界拆开。

### 10.1 论文支持的

- **EdgeBench 上的效率收益：** Efficiency 点在两个后端都降低 44.7%–49.0% token traffic、约三分之一 API 成本，保留约 94% 的 Pi 平均分。
- **相对原生 harness 的成本优势：** 对 Codex 省 50.0% API 成本，对 Claude Code 省 54.3%（论文图 1(b)）。
- **Performance 点的分数/效率提升：** 相对 Pi，平均分 +5.3%–12.8%，token 效率 +9.8%–18.2%。
- **跨模型零样本迁移：** 在 Sol 上开发，直接用到 Opus，仍然保持相似的分数—效率权衡；触发率下降，但触发时仍有效。
- **机制可组合：** 全栈在两个后端都是最低 token/成本；合并后每个机制的增益高于单独启用（在各自触发子集上）。
- **Swarm 成本收益：** 相对 20×Pi worker，SoL-Pi swarm 少 17.5% cycles、低 26.8% 成本，并通过全部速度阈值。

### 10.2 尚未建立的

- **所有任务上的能力持平：** Terminal-Bench 4 少解 3 题（15 vs 18），IMO 2026 通过 3 题 vs Codex 5 题。Efficiency 点的“约 94%”是平均分口径，不是“每个任务都不降”。
- **完全自主的 RSI：** 人类在项目里提供了早期 harness 先验、筛掉了探索价值低的方向（比如基础 harness 超参搜索）、在候选幸存后理解机制并把代码重构成可维护实现。论文和项目页都把这当作混合循环，而不是“无人值守的自我进化”。
- **Harness scaling law：** 152/535/3000/60000 是搜索规模描述；论文明确说这些计数不建立 scaling law。“pretraining the harness”是假设，不是已证实的规律。
- **多于两个后端、更多基准：** 只有 GPT-5.6 Sol 和 Opus 5，基座只有 Pi，公开 EdgeBench 只有 51 题。跨模型结论是“初步证据”，不是“通用规律”。
- **短任务上的节省：** 省 token 需要长轨迹累积；项目页明确说 EdgeBench 被选中是因为它支持约 2–12 小时的连续工作，短基准（Terminal-Bench 2.1、SWE-bench 等通常一小时内结束）可能看不到这种差异。
- **递归效率复利：** “recursive efficient improvement”是长期愿景：更高效的 harness 降低下一轮自动研究的成本，从而在固定预算下覆盖更多环境/轨迹/想法。论文没有证明这种复利已经发生。

### 10.3 读表时的三个细节

**第一，Performance 点的选型用了 EdgeBench 结果。** 论文说 Performance 点是“每个后端从表 4 里挑平均分最高的单机制”：Sol 是 ObservationPack，Opus 是 Action Fusion。这个选择本身使用了 EdgeBench 上的分数，所以它更像“部署时的选型”，而不是一个完全独立的 held-out 估计。论文没有把它包装成后者，但读表时要分清：Efficiency 点是预先固定的全栈，Performance 点是事后挑的最优单机制。

**第二，token traffic ≠ 账单 token。** 论文记录四类 token（input、cache read、cache write、output），成本按固定 API 价格折算。实际账单还会受缓存折扣、服务层级、重试、并发、provider 计费方式影响。所以“省 49% token”不等于“省 49% 钱”；论文自己也报告成本只降约三分之一。

**第三，点估计没有误差棒。** 论文表格给的是平均分点估计，没有报告置信区间或多次运行方差。对于 1–3 分的差异（比如表 4 里某些机制的 ±2 分），读者应该保留噪声的意识；论文的“comparable”“preliminary”措辞也是这个意思。

### 10.4 四个论文没有回答的问题

第一，**能力下限的敏感性**。论文的能力门是预先声明的容差，但全栈最终只保留约 94% 的 Pi 分数。如果把容差收紧到 98% 或 99%，这四个机制还能过门吗？哪些会被淘汰？论文没有扫这条曲线。对部署方来说，这比“平均省 33%”更关键：你能不能接受 6% 的回退，决定了该选哪个工作点。

第二，**搜索本身花了多少钱**。论文报告了 152 个方向、535 个环境、3000+ 次运行、60000+ 次交互，但没有报告自动研究过程的总 API 成本或 wall-clock。因此我们无法计算“发现这四个机制”的投资回报率：省下的推理成本，要多久才能覆盖搜索成本？这是 RSI 经济学里绕不开的一笔账。

第三，**人类清理贡献了多少**。项目页说，候选幸存后，人类会理解机制并把代码重构成可维护实现。论文没有隔离“自动发现”与“人类重构”的贡献。我们不知道最终收益里，有多少来自搜索找到的机制，有多少来自人类把它写对了。这不是否定结果，而是提醒：这是一条混合流水线。

第四，**基座依赖性**。四个机制都实现在 Pi 的扩展 API 上；Action Fusion 依赖 Pi 的文件修改工具，Online Compact 依赖 `update_plan` 和 Pi 的原生压缩，ObservationPack 依赖 provider 请求生命周期。换到 Codex 或 Claude Code，这些机制还能以同样形式存在吗？项目页说 v2 支持 Codex/Claude Code，但论文没有给出跨基座的对照实验。

![证据边界](images/fig11-evidence.png)

*图 11：论文支持的结论与尚未建立的结论；底部是读数字的三个口径。*

## 11 | 工程落地：如果要在自己的 agent 上复刻

SoL-Pi 的方法可以拆成一套可执行的清单。下面十步不是论文原文，而是按论文和项目页整理的落地版。

### 11.1 十步清单

| 步骤 | 做什么 | 关键检查 |
|---|---|---|
| 1 | 把目标写成“受约束的效率”：能力下限 + 效率指标 | 指标/容差在搜索前冻结，优化器不可见 |
| 2 | 构造可执行环境：仓库任务 + verifier 任务 | 仓库任务必须 fail-before/pass-after；PR/测试隐藏 |
| 3 | 先做 Oracle 分析，量化可避免的工作 | 每个方向必须指出具体 overhead，否则不分配预算 |
| 4 | 宽口径提假设，按来源分家族 | 100+ 方向起步；接受低转化率（152→4） |
| 5 | 每个 lineage 用一次性 skill 模板 | 跑完丢弃 orchestration 代码，只留候选与证据 |
| 6 | 实现与审查分离 | 实现 agent 满足显式完成标准；独立 reviewer 检查契约 |
| 7 | 多轨迹 map-reduce 分析 | 每条轨迹独立 analyzer；reducer 汇总证据再提案 |
| 8 | 候选冻结后做单向验收 | held-out 结果不回流；失败只拒绝，不修补 |
| 9 | 合并幸存机制，重跑能力门 | 逐机制的小损失会累积；看全栈而不是单机制 |
| 10 | 在长程任务、多后端上评估 | 同时报告能力与成本；不要只报 token 降幅 |

### 11.2 验收伪代码

```text
for c in candidates:
  if cap_out_of_tolerance(c):
    reject(c)
  elif not improves_efficiency(c):
    reject(c)
  else:
    retain_if_nondominated(c)

freeze(retained)
eval_once_on_heldout(frozen)
# no feedback from held-out
```

这段伪代码的重点不是逻辑复杂，而是**顺序**：能力门在前，效率门在后；冻结在评估前；评估结果不回流。很多自动研究系统失败，不是因为没有好想法，而是因为把评估结果拿去修补候选，最后把 held-out 变成了训练集。

### 11.3 一个保守的配置示例

项目页给了一个“只开两个本地机制”的保守配置：

```json
{
  "version": 1,
  "actionFusion": true,
  "observationPack": true,
  "evidencePreservingReducer": false,
  "onlineContextCompact": false,
  "cacheWriteReadRatio": 12.5
}
```

Action Fusion 和 ObservationPack 不额外调用模型，也不停止正在运行的任务，适合先上线观察；Evidence Reducer 会把日志发给另一个模型，涉及数据边界，必须先看安全说明；Online Compact 会触发原生压缩并开启新 turn，行为变化更大。这个“按风险分批启用”的思路，比一次性全开更接近生产实践。

### 11.4 五个“不要照抄”

- **不要照抄“49% token 降幅”当 KPI。** 它对应 Efficiency 点，分数约 94%；如果你的场景不能接受 6% 的能力回退，应该看 Performance 点或重新调能力门。
- **不要只优化 cache 命中率。** 压缩会减少 cache read，但增加 cache write；论文的全栈就是“cache-read 降、cache-write 升、总成本仍降”。
- **不要相信没有验证的摘要。** Reducer 的关键不是“用小模型总结”，而是“确定性 verifier + 回退原文”；没有这层，省下的 token 可能用错误决策还回去。
- **不要让优化器看 held-out。** 哪怕只是一次“看一眼再修”，也会把最终评估变成搜索反馈。
- **不要把 152/535 当 scaling law。** 这些数字是规模描述；真正的 scaling law 需要受控地改变环境数、想法数、预算，并测量收益曲线。

## 12 | 更大的图景：pretraining the harness

论文的讨论部分给了三个方向，项目页还补充了“人的位置”；值得单独说。

### 12.1 Pretraining the harness

如果把 harness 当成“可训练的对象”，那么自动研究循环就像它的预训练：harness 在许多任务上执行，从轨迹中更新，保留跨分布幸存下来的机制。论文假设：同时扩大**可执行环境**和**研究想法多样性**，可以带来持续收益。这就是“pretraining the harness”。

这个类比有吸引力，但要小心：模型预训练有明确的参数更新和损失函数；harness 搜索是离散的、带验证的、稀疏的。它更像“大规模经验筛选”，而不是梯度下降。论文自己也只是把它当作长期方向，没有给出 scaling law。

### 12.2 Multi-backend training

当前 harness 只从单一 LLM（GPT-5.6 Sol）的轨迹更新；换到 Opus 5，机制触发更少、更弱。一个自然的下一步是：在多个后端上训练和验证 harness，让它对模型行为差异更鲁棒。这和“模型无关的 harness 机制”是一个有意思的张力：越具体的机制越容易被某个后端触发，越通用的机制越难在单个后端上被搜索发现。

### 12.3 Recursive efficient improvement

效率也可能是递归的：更高效的 harness 降低下一轮自动研究的成本；固定预算下，同样的钱可以覆盖更多环境、更多轨迹、更多想法；更多搜索又可能发现更高效的 harness。论文把这叫“recursive efficient improvement”，并明确说这是长期愿景，不是本研究已经展示的复利效应。

这个想法最值得关注的地方，是它把“效率”从结果变成了**资源**。在 RSI 里，算力/ token 是搜索的燃料；如果 harness 本身更省，燃料效率就提高，搜索规模就能扩大。这也是 SoL-Pi 标题里“recursively scaling auto-research loops”的真正含义：不是“harness 自己无限变强”，而是“改进 harness 的研究循环可以递归地扩大”。

### 12.4 人的位置

论文和项目页都没有把 SoL-Pi 描述成“完全自主”。人的作用至少有三处：

- **给先验：** 早期 harness 原则、哪些方向值得探索；
- **筛方向：** 在扩大想法池之前，过滤掉探索价值低的方向；
- **清理实现：** 候选幸存后，理解机制、把代码重构成可维护实现。

这留下一个开放问题：在开放式 RSI 里，目标漂移、证据漂移、实现漂移都可能在人类注意到之前复利。人应该在哪些节点给先验、卡预算、审接受、清代码？哪些节点可以退后？SoL-Pi 是一个工程样本，不是这个问题的答案。

## 13 | 结论：任务账、反馈账、证据账

把 SoL-Pi 放回 RSI 的大图里，它其实在算三本账。

**任务账：** 一个 agent 在长轨迹里到底把多少 token 花在“重复的活”上？编辑—运行往返、大输出重放、过晚压缩、用前沿模型读长日志，都是可避免的浪费。四个机制分别从四个位置削掉一部分，合计在两个后端省 44.7%–49.0% token、约三分之一成本。

**反馈账：** 自动研究怎么用轨迹反馈改进 harness，而不把反馈变成“背题”？答案是宽→深漏斗、一次性 lineage、独立审查、两段验证、冻结后不回流。152 个方向只活下来 4 个，转化率约 2.6%；这个低转化率不是失败，而是搜索规模的代价。

**证据账：** 省 token 不能靠少干活。能力门、确定性 verifier、原文归档、精确召回、失败回退，都是为了让“效率”不侵蚀“证据”。这也是 SoL-Pi 和“让模型总结一下”最本质的区别。

所以，这篇论文最值得带走的不是“四个省 token 技巧”，而是一个更朴素的判断：**递归自我改进的第一步，可能不是让系统更聪明，而是让改进本身变得便宜且可信。** 当每次尝试都更省、每次验证都更干净，搜索才敢扩大；搜索扩大了，才更可能碰到那些真正可迁移的机制。

SoL-Pi 的四个机制是这条路上的一个样本。它们不华丽，但都有一个共同点：**去掉的是重复，保留的是证据。** 这大概也是所有 agent harness 效率工作应该守住的底线。

## 参考文献

1. Haozhe Liu, Tian Ye, Sensen Gao, Qihang Cao, Yitong Li, et al. SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness. arXiv:2609.20519, 2026.
2. John Yang, Carlos Jimenez, Alexander Wettig, Kilian Lieret, Shunyu Yao, Karthik Narasimhan, Ofir Press. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS 2024.
3. Yoonho Lee, Roshen Nair, Qizheng Zhang, Kangwook Lee, Omar Khattab, Chelsea Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
4. Hyunin Lee, Jinglue Xu, Jeffrey Seely, Donghyun Lee, Matei Zaharia, Yujin Tang. Recursive Harness Self-Improvement. arXiv:2607.15524, 2026.
5. Jiahang Lin, Shichun Liu, Chengjun Pan, et al. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850, 2026.
6. Yike Wang, Huaisheng Zhu, Zhengyu Hu, et al. Rethinking the Evaluation of Harness Evolution for Agents. arXiv:2607.12227, 2026.
7. Jenny Zhang, Shengran Hu, Cong Lu, Robert Lange, Jeff Clune. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR 2026.
8. Jenny Zhang, Bingchen Zhao, Wannan Yang, et al. Hyperagents. arXiv:2603.19461, 2026.
9. Jürgen Schmidhuber. Gödel Machines: Fully Self-Referential Optimal Universal Self-Improvers. In Artificial General Intelligence, 2007.
10. Lakshya A. Agrawal, Shangyin Tan, Dilara Soylu, et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. ICLR 2026.
11. Shengran Hu, Cong Lu, Jeff Clune. Automated Design of Agentic Systems. ICLR 2025.
12. Jiayi Zhang, Jinyu Xiang, Zhaoyang Yu, et al. AFlow: Automating Agentic Workflow Generation. ICLR 2025.
13. Yu Shang, Yu Li, Keyu Zhao, et al. AgentSquare: Automatic LLM Agent Search in Modular Design Space. ICLR 2025.
14. Xinghua Lou, Miguel Lázaro-Gredilla, Antoine Dedieu, et al. AutoHarness: Improving LLM Agents by Automatically Synthesizing a Code Harness. arXiv:2603.03329, 2026.
15. Yue Huang, Wenjie Wang, Han Bao, et al. MemoHarness: Agent Harnesses That Learn from Experience. arXiv:2607.14159, 2026.
16. Junjia Qi, Zichuan Fu, Jingtong Gao, et al. LLM-as-Code Agentic Programming for Agent Harness. arXiv:2606.15874, 2026.
17. Yuan-An Xiao, Pengfei Gao, Chao Peng, Yingfei Xiong. Reducing Cost of LLM Agents with Trajectory Reduction. FSE 2026.
18. Minki Kang, Wei-Ning Chen, Dongge Han, et al. ACON: Optimizing Context Compression for Long-Horizon LLM Agents. arXiv:2510.00615, 2025.
19. Weiwei Sun, Miao Lu, Zhan Ling, et al. Scaling Long-Horizon LLM Agent via Context-Folding. arXiv:2510.11967, 2025.
20. Rui Ye, Zhongwang Zhang, Kuan Li, et al. AgentFold: Long-Horizon Web Agents with Proactive Context Management. arXiv:2510.24699, 2025.
21. Shukai Liu, Bo Jiang, Jian Yang, et al. Context as a Tool: Context Management for Long-Horizon SWE-Agents. ACL 2026 Findings.
22. Qizheng Zhang, Changran Hu, Shubhangi Upasani, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. ICLR 2026.
23. Leo Gao, John Schulman, Jacob Hilton. Scaling Laws for Reward Model Overoptimization. ICML 2023.
24. Anthropic. Effective Harnesses for Long-Running Agents. Anthropic Engineering, 2025.
25. Earendil Works. Pi: Coding Agent Toolkit. github.com/earendil-works/pi, 2026.
