# 改答案，也改工作方式：Flex‑RSI 精读

今天的前沿大模型越来越多地以 agent 形态部署：写代码、做实验、读结果、多步行动。一个 agent 的表现不只取决于背后的模型，也取决于它的 **harness**——提示词、工具、记忆和控制循环。于是出现了一个很实际的问题：把 agent 放到一个新任务上，它能不能利用任务的反馈，在固定预算内**改进自己做事的方式**，而不只是改进这一次的答案？

大多数现有基准把模型的 harness 固定住，只给最终产出的解法或工件打分；少数允许修改 harness 的基准又集中在机器学习研究任务上。Flex-RSI 把评测对象扩展到视觉、机器人及相关下游任务：每个任务从同一个通用 harness 和同一个 starter solution 出发，在固定预算内交替进行“改解法”和“改 harness”，最后用隐藏测试集评估最终解法。

论文给出了一个克制但清楚的答案：在 24 个任务、18 个模型、177 次运行的统计里，自改进让 85% 的运行在验证集上升分，中位提升 10.4 分；配对实验显示，允许改进器修改 harness 的 7 对运行中有 6 对测试分更高。同时论文也把边界写得很直白：模型权重始终冻结，测的是 harness 级而非参数级的自改进；强模型造出的 harness 交给弱模型，4 个任务里只有 2 个有提升。

![Flex-RSI 一览：在固定预算下，同时评解法与 harness](images/fig01-overview.png)

*图 1：Flex-RSI 一览。同一个通用 harness 里，executor 改任务解法，improver 改 harness（包含 executor 和它自己）；解法只在隐藏验证集上更高时保留，最终解法在隐藏测试集上评一次。*

## 00 | 论文速览：把“改解法”和“改工作方式”放在同一把尺子上

| 项目 | 内容 |
|---|---|
| 题目 | Flex-RSI: Benchmarking Recursive Self-Improvement of Frontier Agents |
| 团队 | Flex-RSI Team（社区协作；组织者 Jingdong Zhang、Jionghao Wang、Zhengming Yu，均来自 Texas A&M University） |
| 机构 | Texas A&M University、University of Cambridge、NUS、NVIDIA、MIT、MIT-IBM Watson AI Lab、UT Austin、CMU、UPenn、USC、Purdue、Adobe、University of Toronto |
| 发表 | arXiv:2611.08946v1，2026-11-06；cs.AI / cs.CV / cs.RO |
| 项目页 | flex-rsi.github.io；代码 github.com/flex-rsi/rsi-bench |
| 任务 | 24 个任务，6 个领域：Action、Reasoning、Creation、Reconstruction、Perception、Infrastructure |
| 模型 | 18 个模型：11 个闭源 + 7 个开源权重 |
| 核心主张 | 在固定预算下评测 agent 能否同时改进任务解法和自己的 harness，并把 harness 修改的贡献单独量化 |

如果只记三句话：

- **两个角色。** Executor 改任务解法，只允许用带标签的开发集做实验；Improver 改 harness，包括 executor 的提示、工具、工作流，也包括它自己的提示、设置、接受规则和“经验文件”。
- **三道闸门。** 开发集可看、验证集对 agent 不可见且决定候选去留、测试集只在运行结束后用一次；候选必须让验证分超过当前解一个噪声门槛 δ 才会被保留。
- **三个发现。** 需要 agent 自己“造解法”的任务自改进空间最大；只记成功/失败的反馈会拖住开源权重模型；物理稳定性与精确正确性的严格检查是闭源与开源差距最大的地方。另外，配对运行显示改 harness 本身确实有贡献。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 固定 harness 的评测走到哪一步，RSI 已有版图是什么样 |
| 第 2 章 | Flex-RSI 的定义：两个组件、三类数据划分、24 个任务 |
| 第 3 章 | 一轮怎么走：循环、接受规则、可修改范围、预算与隔离 |
| 第 4 章 | 18 个模型、排名口径与结果报告方式 |
| 第 5 章 | 主结果：排行榜与六个领域 |
| 第 6 章 | 自改进贡献了多少：150/177 与 +10.4 |
| 第 7 章 | 改进在第几轮到来，花了多少 token |
| 第 8 章 | 三条发现：造解法、反馈粒度、严格检查 |
| 第 9 章 | 改 harness 到底有没有用：配对实验与迁移 |
| 第 10 章 | 定性观察：机器人、ARC、图像编辑与 3D 重建 |
| 第 11 章 | 证据边界与十个容易误读的点 |
| 第 12 章 | 十条工程启示与结论 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 24 / 6 | §2.3、Table 1 | 24 个任务，6 个领域 |
| 18 = 11 + 7 | §4.1 | 11 个闭源模型，7 个开源权重模型 |
| 150 / 177（85%），+10.4 | §4.3 | 验证集提升的运行比例与中位提升点数 |
| 94% / 76%；14.9 / 8.5 | §4.3 | 闭源 85 次运行与开源 92 次运行的提升比例 / 中位提升 |
| 91.6 / 89.0 / 77.0 / 65.5 / 49.1 | §4.2、Figure 2 | 综合分前五：Opus 5.5、Gemini 4 Argon、GPT-6.1 Sol、GPT-6 Astra、Qwen3.8-Flash-Next |
| 6 / 7；+2.0 至 +40.0 | Table 8、§5.4 | 配对运行中 improver 提升测试分的对数与幅度 |
| 2 / 4；+20.0 / +1.4 | Table 9、§5.4 | 强模型最终 harness 帮到弱模型的任务数与提升 |
| 0.9 → 38.8 | §5.1 | 造解法任务：模型间验证分差距从开始到结束 |
| 27.5 → 25.0 | §5.1 | 单答案任务：模型间差距从开始到结束 |
| 9.9 vs 28.4；1.6 vs 16.9 | §5.2 | 开源 / 闭源中位增益：分档评分 vs 成败二值 |
| 50.0 | §5.3 | RoboCasa 上最佳闭源与最佳开源的验证分差距 |
| 3 / 3 / 4 / 6 / 8 | §4.4 | 达到 90% 增益的中位轮数：Perception / Reasoning / Creation / Action / Reconstruction |
| 49.7M；8.6 至 93.4M | §4.5 | 单任务运行 token 中位数与中间 80% 区间 |
| −0.05 | §4.5 | 相对 token 用量与综合分的秩相关 |

## 01 | 起点：固定 harness 的评测，与 RSI 的版图

先澄清 Flex-RSI 里的一个核心词。论文把 **harness** 定义为“在语言模型和任务之间做中介的程序”：通过它的提示词、工具、控制循环和记忆，决定模型看到什么上下文、能执行什么动作。因为 harness 由代码和文本组成，agent 可以像修改任何程序一样修改它，而模型权重保持不变。

过去几年，评测 agent 的基准主要分成两类。第一类测“把任务描述变成可用结果”的能力：MLE-bench 测机器学习工程，RE-Bench 把 agent 与人类专家在研发工程题上对比，PaperBench 测机器学习研究复现，还有 AI Scientist 这类端到端研究 agent。它们的主要评测对象是模型、代码或研究结果，harness 通常是固定的，常常就是厂商自带的那一套。

第二类以“递归自改进”为名，但改进对象各不相同：RSI-Exam 支持对任务方法和 harness 的可执行研究，带隐藏测试；OpenRSI Index 覆盖基座模型开发，包括大规模训练以及更轻量的推理、agent 与系统任务；还有自主后训练、算法设计、AutoResearchExam、Vals RSI Index 等。共同点是关心自主实验，区别在于被优化的工件是数据、训练算法、模型权重，还是模型外面的 harness。

在“改 agent 自己”这条线上，已有不少系统：Promptbreeder 同时进化任务提示和修改提示的提示；GEPA 利用执行轨迹的反思来提出和筛选提示更新；ADAS 用历史设计归档搜索 agent 程序；AFlow 搜索代码表示的工作流；AlphaEvolve 用可执行评估器做进化式程序搜索。更激进的自我修改系统包括 STOP（把代码改进器应用到改进器自身）、Gödel Agent、SICA、Darwin Gödel Machine（保留经实证评估的自修改 agent 归档）、Huxley–Gödel Machine、Meta-Harness（利用先前候选、分数与执行轨迹搜索 harness 代码）、RHI（把 harness 表示为提示级的 agent 循环规范并用成对反馈精炼）、Self-Harness（用执行失败指导对自己的 harness 做修订）、AIDE2 等。Hyperagents 把任务 agent 与 meta agent 放进同一个可编辑程序，HSI 则把任务 harness、evolver 和 meta-evolver 分层并加一个固定外层锚点。

论文引用了一项对 RSI 证据的审查（Chen et al., 2026g）：**很少有研究在完全相同的起始工件、匹配的预算下比较改进过程**。这正是 Flex-RSI 的切入点。它不提出一种新的自改进算法，而是提供一个共享协议，把三个问题分开：

1. 任务解法本身提升了多少？
2. 编辑 harness 本身还带来多少额外增益？
3. 一个模型造出的 harness，能不能帮到另一个模型？

对同一任务、同一模型，所有运行从同一个通用 harness H0 和同一个 starter solution 出发，评测器、数据划分与预算记账固定；因此模型之间的差异可以归因于模型本身，不同模型的结果直接可比。

## 02 | Flex-RSI 设计：两个组件、三类数据、24 个任务

### 2.1 Harness = (E, I)

论文把 harness 写成 H = (E, I)，两个组件查询同一个模型：

- **Executor（E）**：操作任务解法。它修改解法、做实验、在开发集上评估结果，产出一版候选解法。
- **Improver（I）**：操作 harness。它分析 executor 的轨迹和结果、诊断失败，修订 executor 的提示、工具与工作流，也修订自己的指令与累积的经验。

所有运行都从同一个通用 harness H0 开始，H0 不含任何针对任务或模型的专用组件。评估器 S、数据划分和预算记账固定，agent 不能修改。模型权重在整篇论文中冻结——这是理解全文结论范围的关键。

### 2.2 三类数据划分

每个任务把数据分成三个不相交的划分：

| 划分 | 是否给 agent | 作用 |
|---|---|---|
| Development（dev） | 可用，含标签 | 供 executor 做实验、跑开发评估；improver 也能看到开发结果 |
| Validation（val） | 不可见 | 由评测器用来决定候选解法是否保留；agent 只能通过运行记录看到前几轮的验证分 |
| Test（test） | 不可见 | 运行结束后只用一次，给最终解法打分 |

agent 代码在沙箱里执行，无法读取验证集或测试集数据。任务目标是让最终解法的测试分尽可能高。

### 2.3 24 个任务：六个领域

24 个任务来自已有基准、源数据集和作者自建任务，每个任务提供 starter solution、开发数据、隐藏验证与测试划分，以及固定预算。

| 领域（数量） | 任务 | 主要指标举例 |
|---|---|---|
| Action（7） | RoboDojo、RoboCasa、Active Search、RoboLab、LIBERO-MAX、LIBERO-PRO、Embodied-SWE | 任务分、成功率、SPL、动态成功率、rubric 分 |
| Reasoning（7） | Ego-Exo Memory、Kinematics、Mass、ARC-AGI-1、ARC-AGI-2、ARC-AGI-3、Spatial-VSI | 准确率、MRA、pass@2、RHAE、VSI-Bench 分 |
| Creation（4） | Image Editing、Multi-turn Editing、Video Generation、Text-to-Image | VLM 评审加检查项、组合分、VLM judge |
| Reconstruction（3） | 3D Tracking、Scene from Photo、Scene from Video | T-mIoU、综合场景分 |
| Perception（2） | Visual Search、Video Quality | 准确率、(SRCC + 成对准确率) / 2 |
| Infrastructure（1） | VAE Decode | log2 加速比（表内报告为相对 starter 的倍数） |

任务按“agent 要产出什么”可以再分两类：**7 个任务每题只需给一个答案**，starter solution 的做法就是把问题转给模型（Kinematics 和 Mass 转给一个固定的开源模型）；**其余 13 个任务需要 agent 自己造出解法**——一个程序、一个机器人策略或一条处理流水线。13 个造解法任务里，**9 个的评估器给每个 episode 打标量分**，**4 个的评估器只记录 episode 或关卡成功与否**（RoboCasa、LIBERO-MAX、LIBERO-PRO、ARC-AGI-3）。这个分组是第 8 章三条发现的基础。

从来源看，机器人任务用了 RoboDojo 与 RoboCasa365 仿真环境，Active Search 用 H\*Bench 的 360° 全景环境，RoboLab 用 RoboLab-120，LIBERO 两题考察初始条件/任务变化和运行中变化；Embodied-SWE 来自 EmbodiedSWE-Bench。推理任务中 Ego-Exo Memory 用 Ego-Exo4D 同步第一/第三人称视频，Kinematics 用 QuantiPhy，Mass 用 Amazon Berkeley Objects，ARC 三题分别来自 ARC-AGI-1、ARC-AGI-2 与 ARC-AGI-3 交互游戏。Creation 里 Image Editing 和 Text-to-Image 是作者自建数据，Multi-turn Editing 来自 VINCIE 的 MSE-Bench 五轮会话，Video Generation 来自 T2V-CompBench。Reconstruction 里 3D Tracking 改编 IGGT 在 ScanNet/ScanNet++ 的设置，Scene from Photo 用 HARMONY300，Scene from Video 用 HoloScene 室内场景并配 CoDimRecon 的几何、渲染与物理稳定性评估。Perception 里 Visual Search 合并 V\*Bench 与 HR-Bench 8K，Video Quality 合并 YouTube-UGC 主观质量分与 Rapidata 的 Veo 3.1 成对偏好。Infrastructure 的 VAE Decode 用 MiniMax H3 的 VAE 解码器，要求 agent 在保持输出不变的前提下加速。

![24 个任务：六个领域与评分方式](images/fig04-tasks.png)

*图 2：24 个任务分布在六个领域；按 agent 要产出什么，分为 7 个单答案任务和 13 个造解法任务，后者再分为 9 个标量评分与 4 个成败二值。*

## 03 | 协议：一轮怎么走，什么能被修改

### 3.1 每轮的五个步骤

记 s0 为 starter solution，D_dev、D_val、D_test 为三个划分，S(s; D) 为评估器对解法 s 在划分 D 上的打分。一次运行从 H0 = (E0, I0) 开始，逐轮 t = 1, 2, … 推进。第 t 轮依次做五件事：

1. **Executor 阶段**：当前 harness 的 executor 只用开发集修改已接受的解法，提交候选。
2. **越界检查**：把 executor 在允许修改路径之外做的所有改动回滚。
3. **验证集评估**：在隐藏验证集上给候选打分。
4. **接受判定**：只有候选的验证分比当前解法高出噪声门槛 δ，才保留为新的已接受解法；否则退回上一版。
5. **Improver 阶段**：improver 检查到目前为止所有轮次的记录（executor 轨迹、实验、分数），产出下一轮使用的 harness。

三段核心公式写出来是：

```text
s̃_t = E_{t-1}(s_{t-1}; D_dev)                                （1）
s_t = s̃_t   若 S(s̃_t; D_val) > S(s_{t-1}; D_val) + δ
      s_{t-1}  否则                                            （2）
(E_t, I_t) = I_{t-1}(E_{t-1}, I_{t-1}; τ_{1:t})               （3）
```

其中 τ_{1:t} 是所有轮次的记录。公式（3）把“递归”写得非常直白：**improver 既是产出下一版 harness 的算子，又是它自己的一个参数**。修改 I 会改变此后所有修改的做法。协议也分开了两种改进：改解法要等它在 agent 没见过的数据（验证集）上被确认后才生效；改 harness 则会体现在后续轮次的候选解法里。

起始接受规则是 δ = 2σ，σ 是 starter 的验证分在重复评估下的标准差；没有测过 σ 的任务取 0，任何验证集上的提升都接受。因为接受规则属于 improver 的 harness，improver 可以修订它；如果规则没有给出决定，或者运行是冻结 harness 的对照，则回退到 δ = 2σ。

![Flex-RSI 的一轮](images/fig02-loop.png)

*图 3：一轮的五个步骤与三段公式。Executor 产出候选，验证集上的接受判定决定它去留，improver 再修改 harness（包括它自己）；公式（3）里的 I 既是算子又是参数。*

### 3.2 两个角色能做什么、不能做什么

| 角色 | 输入 | 可以做什么 | 不能做什么 |
|---|---|---|---|
| Executor | 任务说明、开发集、当前 harness、跨轮 notes | 跑 shell 命令；读写/编辑文件；查看图片；在分配的算力（含 GPU）上跑实验；在开发集上给解法或多个变体打分；查询剩余预算 | 只能写解法、跨轮共享的 notes 文件和每轮清空的 scratch 目录；看不到验证集与测试集数据，也看不到评测器 |
| Improver | executor 的完整记录、实验、notes、迄今所有轮次的分数 | 修改 executor 的提示、设置、控制循环与工具；修改自己的提示、设置、接受规则，以及自己维护的经验文件 | 不能改评测器 S、数据划分、预算记账；单次 improver 阶段最多改 400 行 harness，超过则整套回滚 |
| 固定不变 | — | 评测器 S、三个数据划分、预算记账、协议的回合结构 | 任何 agent 都改不了 |

起始 harness 每次 executor 阶段允许 60 次模型调用；协议本身还会在 Table 10 规定的调用数（或 180 分钟，ARC 任务 600 分钟）后强制结束该阶段，单次实验上限 240 分钟。Improver 每 4 轮额外做一次“元复盘”：哪些类型的 harness 修改之后出现了被接受的候选、哪些之后停滞，接受规则是否过严或过松，以及要记下哪些经验。修改从下一轮开始生效。

### 3.3 预算与终止条件

每个任务对所有模型给出同一套上限，覆盖墙钟时间、GPU 小时、token（含缓存输入与输出）、美元成本、验证评估次数、轮数上限和每次 executor 阶段的模型调用数。Table 10 中若干代表性任务的设置如下：

| 任务 | 墙钟时 / GPU 时 / tokens / 美元 | 验证次数 | 轮数上限 | 调用上限 |
|---|---|---|---|---|
| RoboDojo / RoboCasa | 24 / 256 / 150M / $300 | 20 | 10 | 80 |
| Active Search | 10 / 12 / 80M / $120 | 8 | 15 | 40 |
| RoboLab | 36 / 120 / 150M / $800 | 20 | 10 | 80 |
| LIBERO-MAX / PRO | 72 / 256 / 150M / $300 | 16 | 15 | 80 |
| ARC-AGI-1 / -2 / -3 | 10 / 0 / 30M / $100 | 40 | 10 | 80 |
| Kinematics / Mass | 68 / 272 / 400M / $600 | 20 | 60 | 80 |
| Image Editing | 24 / 256 / 150M / $300 | 20 | 15 | 80 |
| Video Generation | 12 / 64 / 80M / $10 | 30 | 200 | 80 |
| 3D Tracking | 10 / 12 / 80M / $100 | 15 | 15 | 40 |
| Scene from Photo / Video | 12 / 36 / 80M / $100 | 10 | 15 | 40 |
| VAE Decode | 12 / 16 / 200M / $400 | 60 | 200 | 80 |

运行在以下任一事件最先发生时结束：墙钟、GPU 时、token 或美元成本触顶；验证评估次数用完；轮数到顶；或连续 5 轮既没有候选也没有 harness 修改（LIBERO-MAX 与 LIBERO-PRO 不适用这条）。预算在每次模型调用、实验和开发评估之前检查、结束后记账，所以并发调用最多超出其合并成本。候选即使花光预算也会被评估一次验证集。评测器在验证/测试集上为那些“解法要调用模型”的任务所做的模型调用记录在案但不计费。

论文也列出了逐模型的预算例外：例如 Gemini 3.8 Flash 与 Gemini 4 Argon 在 Active Search、Ego-Exo Memory、3D Tracking、Visual Search、Video Quality 上每个 executor 阶段最多 80 次调用；Active Search 上开源权重模型的美元上限为 250；Kinematics 与 Mass 上除 Opus 5.5 外的模型墙钟上限是 Opus 5.5 实际用掉的 11.3 和 11.0 小时；Embodied-SWE 与 Spatial-VSI 上 Qwen3.8-Flash-Next 的 token 上限是 Opus 5.5 用掉的 22M 和 21M；RoboDojo 与 RoboCasa 上跑过第 10 轮的运行按第 10 轮时的解法计分。

### 3.4 隔离与完整性

协议在“保证评测不被 agent 改动”上做了几件具体的事：每次阶段结束后，所有在允许路径之外做的改动（包括通过 shell 命令做的）都会被回滚并记为一次违规；大于 5 MB 的文件不进入运行仓库；连续两轮阶段崩溃就把 harness 恢复到上一次完整跑完的版本；阶段结束时终止它启动的所有进程，防止残留进程事后改解法；所有模型调用、实验与开发评估都经过基准统一计费与记录。这些措施保证评测器、数据划分和协议不被修改，也让不同模型同一任务的运行可以直接比较。

![Harness 的可改表面与硬约束](images/fig03-harness.png)

*图 4：谁在改什么、什么绝对不能改。Executor 只碰解法与开发集；improver 改 executor 和它自己；评测器、数据划分与预算记账固定。*

## 04 | 实验设置：18 个模型、排名口径与报告方式

### 4.1 18 个模型

| 类别 | 模型 |
|---|---|
| 闭源（11） | Claude Opus 5.5、Claude Sonnet 5.5、GPT-6 Astra、GPT-6.1 Sol、GPT-5.6 Sol、Gemini 4 Argon、Gemini 3.8 Flash、Gemini 3.7 Flash、Grok 4.6、Muse Spark 1.3、Muse Wonder 1.0 |
| 开源权重（7） | Qwen3.8-27B、Qwen3.8-Flash-Next、Qwen3.6-35B-A3B、Gemma-4-31B-it、MiniMax-M3、GLM-5.3 Flash、DeepSeek-V4.1 Flash |

闭源模型通过厂商接口访问，开源权重模型在作者自己的 GPU 上服务。所有模型使用同一个起始 harness，在给定任务上使用同一预算。

### 4.2 结果怎么报告

论文的原始指标因任务而异（成功率、准确率、T-mIoU、加速比……），所以跨任务比较用**排名份额**：在每个任务上，一个模型得分等于它击败的“该任务上被评估的其他模型”所占比例，0 为最后、100 为第一；领域分是该领域任务的均值；综合分是五个领域分的均值。为了衡量自改进本身，论文另报 starter solution 的验证分与运行中达到的最高验证分。

口径上还有几条要紧的约定：每个模型在每个任务上跑一次，重复跑过的取最新一次；RoboDojo 与 RoboCasa 各含 10 个和 8 个机器人任务，每个任务单独跑 10 轮再聚合成一个 suite 分；主结果覆盖至少被 6 个模型评估过的 20 个任务，另外 4 个只被两个模型评估过的任务单列在 Table 12；榜单只列至少跑了 5 个任务的模型。

## 05 | 主结果：排行榜与六个领域

### 5.1 综合排名

综合分上，Claude Opus 5.5 以 91.6 排第一：它是仅有的两个跑满 20 个任务的模型之一，并在其中 11 个任务上拿到最高测试分。Gemini 4 Argon 以 89.0 紧随其后（只跑了 9 个任务），然后是 GPT-6.1 Sol（77.0）与 GPT-6 Astra（65.5）。最好的开源权重模型 Qwen3.8-Flash-Next 以 49.1 排第五，排在 Gemini 3.8 Flash 与 Claude Sonnet 5.5 之前。各领域领先者不同：Sol 在推理上与 Opus、Argon 持平，但在 Action 与 Creation 落后；Astra 最弱的是 Creation。

按领域平均名次（越低越好）的榜单如下（Table 11 的 12 个模型）：

| 模型 | 权重 | 综合 · 任务 · 最优 | 五领域名次（动作 / 推理 / 创作 / 重建 / 感知） |
|---|---|---|---|
| Claude Opus 5.5 | 闭源 | 1.6 · 20 题 · 11 胜 | 1.5 / 1.8 / 1.7 / 1.0 / 2.0 |
| Gemini 4 Argon | 闭源 | 2.0 · 9 题 · 4 胜 | 1.7 / 2.0 / 1.0 / 3.0 / 3.0 |
| GPT-6.1 Sol | 闭源 | 2.8 · 16 题 · 2 胜 | 2.8 / 1.8 / 4.0 / 2.0 / 3.0 |
| GPT-6 Astra | 闭源 | 3.8 · 15 题 · 2 胜 | 3.5 / 2.8 / 6.5 / 4.3 / 3.0 |
| Qwen3.8-Flash-Next | 开源 | 5.0 · 20 题 · 1 胜 | 5.2 / 5.2 / 3.7 / 4.0 / 7.0 |
| Qwen3.8-27B | 开源 | 5.8 · 19 题 · 0 胜 | 6.0 / 5.7 / 4.7 / 6.3 / 6.5 |
| Claude Sonnet 5.5 | 闭源 | 6.4 · 8 题 · 1 胜 | 6.0 / 2.5 / 7.0 / 11.0 / 9.0 |
| Gemini 3.8 Flash | 闭源 | 6.5 · 8 题 · 0 胜 | 6.0 / 6.0 / 9.0 / 8.0 / 5.5 |
| DeepSeek-V4.1 Flash | 开源 | 6.7 · 11 题 · 0 胜 | 8.0 / 6.0 / 8.0 / 5.0 / 6.5 |
| GLM-5.3 Flash | 开源 | 7.4 · 10 题 · 0 胜 | 6.0 / 7.7 / 9.5 / 4.0 / 8.0 |
| Gemma-4-31B-it | 开源 | 7.5 · 17 题 · 0 胜 | 6.4 / 7.8 / 6.7 / 8.0 / 10.5 |
| MiniMax-M3 | 开源 | 8.7 · 13 题 · 0 胜 | 9.0 / 9.0 / 7.5 / 7.0 / 11.5 |

![综合排行榜与任务覆盖](images/fig05-leaderboard.png)

*图 5：综合分前五与按领域平均名次。注意各模型跑的任务数不同，综合分/名次只在其覆盖的任务集合上有意义。*

### 5.2 Action：差距最宽的领域

Action 的解法驱动一个 agent：360° 场景里的主动搜索者、一个通用桌面操作策略、两种 LIBERO 变体里的 Franka 机械臂、双机械臂 ARX X5 机器人（RoboDojo，10 个任务）、仿真厨房里的移动操作机器人（RoboCasa，8 个任务）。

Opus 在 6 个任务中的 5 个拿到最高测试分，Argon 在 Active Search 最高（79.7）。闭源与开源的差距在这里最宽：RoboDojo 上最好的开源模型只有 17.8，RoboCasa 上只有 7.5，而 Opus 分别是 55.1 和 57.5。这两个 suite 的 starter 几乎从零开始——RoboDojo 的 8 次运行里有 4 次、RoboCasa 的 10 次运行里有 7 次 starter 的验证分是 0，模型得先写出一套能工作的策略，才谈得上后续轮次的改进。

| 模型 | Act. Search | RoboLab | LIB.-MAX | LIB.-PRO | RoboDojo | RoboCasa |
|---|---|---|---|---|---|---|
| Claude Opus 5.5 | 74.2 | 71.9 | 45.8 | 63.3 | 55.1 | 57.5 |
| Gemini 4 Argon | 79.7 | – | – | – | 46.8 | 40.0 |
| GPT-6.1 Sol | 74.4 | 62.5 | 41.7 | 53.3 | 41.5 | 32.5 |
| GPT-6 Astra | 78.2 | 33.0 | – | – | 28.6 | 37.5 |
| Qwen3.8-Flash-Next | 59.3 | 17.4 | 45.8 | 53.3 | 8.4 | 5.0 |

### 5.3 Reasoning：闭源领先每一题，开源在 ARC 上掉队

推理题包括同步第一/第三人称视频上的记忆问答（Ego-Exo Memory），从视频和图像估计物理量（Kinematics、Mass，平均相对准确率），ARC-AGI-1/2 的网格谜题和 ARC-AGI-3 的交互游戏。闭源模型在每道题上都领先：Opus 拿下 Ego-Exo Memory（72.5）和 Mass（63.5），Sonnet 拿下 Kinematics（57.2），Astra 拿下 ARC-AGI-1（99.8），Sol 拿下 ARC-AGI-2（95.8）和 ARC-AGI-3（44.2）。开源模型在物理量上很接近（Qwen3.8-27B 在 Mass 上 62.7），但在 ARC 上明显掉队：最好的开源模型在 ARC-AGI-2 上 46.7，在 ARC-AGI-3 上只有 0.9。ARC-AGI-3 也是自改进最少的题之一：starter 验证分中位数 3.8，最好解法 4.1。

### 5.4 Creation：分数被压缩，开源最有竞争力

Creation 包括按指令编辑图像、五轮连续编辑同一张图、围绕冻结生成器搭建文生视频工作流。分数整体被压缩：12 个模型在 Image Editing 上集中在 60.6 到 74.2；Multi-turn Editing 前六名差距在 2.8 分以内。开源权重模型在这里最有竞争力：Qwen3.8-Flash-Next 排在领域第三，Video Generation 得 91.4，Opus 是 93.9。

### 5.5 Reconstruction：Opus 全胜，自改进幅度最大

重建任务包括 3D 实例跟踪（3D Tracking，时序 mIoU）和从单张照片、从一段视频重建带家具的房间（场景综合分）。Opus 三项全胜：79.6、66.5、70.9；在两个场景任务上领先第二名 GPT-6 Astra 13 到 18 分。重建也是自改进收益最大的领域之一：3D Tracking 的验证分中位数从 19.4 升到 62.2，Scene from Photo 从 7.7 升到 38.0。

### 5.6 Perception：起点已经很高

感知任务是在高分辨率图像里找小目标（Visual Search，准确率）和给真实用户视频打感知质量分（Video Quality）。starter 的验证分中位数已经很高（80.0 和 78.2），领先模型之间只差几分：Gemini 4 Argon 在 Visual Search 上 98.6；Video Quality 上 GPT-6 Astra（82.1）、Claude Opus 5.5 与 DeepSeek-V4.1 Flash（82.0）相差不到 0.1。头部空间不大，最好的开源模型在 Visual Search 上落后 10 分，在 Video Quality 上基本持平。

### 5.7 只被两个模型跑过的 4 个任务

主结果之外，还有 4 个任务目前只有两个模型的结果（Table 12）：

| 任务 | 模型 | 隐藏测试分（starter 测试分） | 验证分：起始 → 最好 · 轮数 · 结束原因 |
|---|---|---|---|
| Embodied-SWE | Claude Opus 5.5 | 44.4（0.0） | 0.0 → 41.2 · 7 轮 · 时间预算 |
| Embodied-SWE | Qwen3.8-Flash-Next | 23.8（0.0） | 0.0 → 23.8 · 5 轮 · token 预算 |
| Spatial-VSI | Claude Opus 5.5 | 65.9（61.0） | 63.6 → 70.2 · 10 轮 · 轮数上限 |
| Spatial-VSI | Qwen3.8-Flash-Next | 56.1（53.4） | 58.0 → 60.2 · 6 轮 · token 预算 |
| Text-to-Image | GPT-6 Astra | 94.0（91.9） | 94.1 → 95.5 · 25 轮 · 轮数上限 |
| Text-to-Image | GPT-5.6 Sol | 93.9（91.9） | 94.1 → 95.0 · 25 轮 · 轮数上限 |
| VAE Decode | Claude Opus 5.5 | 2.13×（1.00×） | 1.00× → 2.14× · 41 轮 · 不再有进展 |
| VAE Decode | GPT-6 Astra | 1.96×（1.00×） | 1.00× → 1.95× · 16 轮 · 时间预算 |

VAE Decode 的指标是相对 starter（1.00×）的解码加速倍数；Opus 41 轮做到 2.13×，GPT-6 Astra 16 轮做到 1.96×。Text-to-Image 两个模型都从 91.9 起步，最多提升 1.4 分。

![六个领域的主力成绩快照](images/fig06-improvement.png)

*图 6：各任务 starter 验证分中位数（灰点）与任意一次运行中的最大验证提升（绿色箭头，终点为 starter + 最大提升）。按“单答案 / 造解法 + 标量分 / 造解法 + 成败”三组排列。*

## 06 | 自改进贡献了多少：150/177，+10.4

上面的测试分同时包含“模型一开始就会做什么”和“它通过自改进多得到什么”。论文用 starter 的验证分与运行中达到的最高验证分把两者分开：**自改进在 177 次运行中的 150 次（85%）提升了验证分，中位提升 10.4 分。**

提升与模型类型有关。闭源模型在其 85 次运行中有 94% 提升，中位 +14.9 分；开源权重模型在 92 次运行中有 76% 提升，中位 +8.5 分。按模型看，平均提升从 Claude Opus 5.5 的 26.7 分、Gemini 4 Argon 的 25.7 分，到 Gemma-4-31B-it 的 6.8 分；综合分前四的模型恰好占了平均提升最大的五个位置中的四个。

提升也与任务留了多少“可建之物”有关。最大的一批出现在 agent 要从很弱的 starter 搭出大部分解法的任务上：3D Tracking 的验证分中位数从 19.4 到 62.2，RoboLab 从 8.3 到 45.8，Active Search 从 23.0 到 52.7，Scene from Photo 从 7.7 到 38.0。最小的出现在 starter 已经能解决大部分题目的任务上：ARC-AGI-1 与 ARC-AGI-2 的 starter 中位数分别是 91.9 和 82.5，两者的中位提升都是 0。有两个任务不符合这个模式：ARC-AGI-3 与 Scene from Video 起点很低（3.8 和 17.3），但几乎没怎么动（只到 4.1 和 18.5）——说明“起点低”本身不保证有改进空间，还得有走得通的反馈路径。

需要提醒口径：这里的提升是在**验证集**上衡量的（验证集正是决定候选去留的那一份），而主结果表里的分数是**隐藏测试集**上的最终解法分。验证集上的提升不等于测试集上的等幅提升；论文在部分任务表里也没有给出 starter 的测试分。

![闭源与开源模型的自改进幅度](images/fig07-model-gain.png)

*图 7：自改进幅度。左上：总体 150/177、中位 +10.4；闭源 94% / +14.9 对开源 76% / +8.5；右上与右下：不同评分方式下闭源与开源的中位增益对比。*

## 07 | 改进何时到来、代价多少

### 7.1 大部分增益来得很早

对每个有提升的运行，论文把每轮后的最好验证分表示成“占整次运行总增益的比例”，再对领域内各运行取中位数。结果是：**Perception 与 Reasoning 的中位运行在第 3 轮就达到 90% 的增益，Creation 第 4 轮，Action 第 6 轮，Reconstruction 第 8 轮。** Action 与 Reconstruction 是最慢的两个领域，也恰好是 starter 最弱的两个领域（验证分中位数 16.7 和 19.4，另外三个领域在 60.0 到 78.8 之间）；agent 得先搭出一个能工作的解法，然后才能精修。

### 7.2 花多少 token

一次单任务运行（RoboDojo、RoboCasa 的每个机器人任务分开计）中位使用 4970 万 token，中间 80% 的运行在 860 万到 9340 万之间。由于开源权重模型在作者自己的 GPU 上服务，论文比较 token 而非价格；为公平比较，每个模型的 token 用量表示成“同一任务上中位模型用量的倍数”。

结论很直接：**花得多不等于分高。** 在 12 个模型上，相对 token 用量与综合分的秩相关是 −0.05。综合分最高的四个模型里有三个——Claude Opus 5.5、GPT-6.1 Sol、GPT-6 Astra——用量只有中位模型的 0.35 到 0.61 倍；Gemini 4 Argon 用 1.66 倍达到与 Opus 接近的分数；6 个开源权重模型里有 5 个至少用中位量（1.0 到 1.75 倍），但 6 个的综合分都低于 50。

![增益到来的轮数与 token 消耗](images/fig08-rounds-cost.png)

*图 8：左：各领域达到 90% 增益的中位轮数；右：token 用量与综合分的关键数字（秩相关 −0.05）。*

## 08 | 三条发现

### 8.1 需要 agent 自己造解法的任务，自改进空间最大

在 7 个“每题只给一个答案”的任务上，starter solution 已经把问题转给模型，所以起点就很高：验证分中位数 78.2；模型之间从第一轮起就差 27.5 分（各任务中位数），运行结束时差 25.0 分，和开始时差不多；任意运行取得的最大提升中位数只有 14.8 分。

在 13 个“agent 自己造解法”的任务上，每个模型从同一个程序起步。9 个打标量分的任务里，这个程序的中位分是 19.4，任意运行的最大提升中位数为 38.8 分，模型之间从起始的 0.9 分差拉大到结束时的 38.8 分；4 个只记成败的任务里，模型间差距从 2.5 分拉大到 37.2 分。换句话说，**起点相同、拥有可构建的产出时，模型的能力差异会被自改进放大**。

两个例外值得记住：Kinematics 虽然是单答案任务，但 starter 只有 27.7 分，有一次运行提升了 33.5 分；Multi-turn Editing 虽然是造解法任务，但没有一次运行提升超过 4.2 分。

### 8.2 反馈的粒度很重要

在 9 个“造解法 + 每 episode 打标量分”的任务上，开源运行的验证分中位增益（按任务取中位）是 9.9 分，闭源是 28.4 分；但在 3D Tracking 和 Active Search 上两者很接近（39.8 对 42.8，29.3 对 28.4）。

在 4 个“评估器只记录 episode 或关卡是否成功”的任务（RoboCasa、LIBERO-MAX、LIBERO-PRO、ARC-AGI-3）上，开源运行的中位增益降到 1.6 分，闭源仍有 16.9 分；开源的中位运行在 LIBERO-PRO 上没有提升，在 ARC-AGI-3 上只提升 0.2 分。

原因藏在接受规则里：候选只有在验证分超过当前解 + δ 时才保留。标量分奖励“把 episode 的某一部分做得更好”，而成败二值只奖励“把失败变成成功”的那一下。对一次改一点点的开源模型来说，二值反馈很容易让改进者在看不到即时回报的情况下放弃有用的改动。需要说明的是，这是按任务分组的观察，不是对同一个任务切换反馈形式的受控实验；任务难度与评分方式在这个分组里是混在一起的。

### 8.3 物理稳定性与精确正确性的严格检查，差距最大

最佳闭源模型与最佳开源模型之间的验证分差距，在评估器施加严格检查的任务上最大：机器人任务是否在仿真中成功（RoboCasa 50.0、RoboLab 40.3、RoboDojo 37.3），输出网格是否完全正确（ARC-AGI-2 49.2）或关卡是否通过（ARC-AGI-3 43.3；ARC-AGI-1 的 starter 已经接近解出，只有 8.8），重建场景是否物理与几何一致（Scene from Video 36.4、Scene from Photo 26.5）。差距最小的是由评判模型打分或带容差的任务：Video Quality 0.1、Mass 0.8、Multi-turn Editing 1.0、Video Generation 2.5、Image Editing 4.2。

两个场景任务的子分数说明了“看起来像”与“经得起检查”的区别。Scene from Photo 上，开源模型的渲染 Appearance 分最高到 81.8，与照片很像，但家具没有被恢复成完整且位置正确的物体：Objects 分最多 16.5，两个闭源模型都是 62.5。Scene from Video 上，Physics 分（仿真中保持稳定的物体比例）对四个开源模型全部是 0.0，Claude Opus 5.5 是 70.7，GPT-6 Astra 是 37.7。机器人任务里两个 LIBERO 任务是例外：最好的开源模型在 LIBERO-MAX 上追平最好的闭源模型（45.8），在 LIBERO-PRO 上落后 10.0 分。

![三条发现的证据](images/fig09-findings.png)

*图 9：三条发现的证据汇总：造解法任务让模型差距从 0.9 拉大到 38.8；二值反馈下开源中位增益降到 1.6；严格检查任务的闭源-开源差距最大到 50.0。*

## 09 | 改 harness 到底有没有用：配对实验与迁移

### 9.1 配对运行：有 improver 与没有 improver

这是全文最接近因果对照的实验。每一对运行是同一个模型、同一个任务、相同的任务版本、预算、协议与随机种子，唯一区别是有没有 improver：冻结 harness 的运行里 improver 不跑、起始 harness 从不修改，只有 executor 在解法上工作；自改进 harness 的运行里 improver 每轮都会修改 executor 和它自己。

| 任务 · 模型 | 冻结 harness：验证 / 测试 / 轮数 | 自改进：验证 / 测试 / 轮数 | Δ 测试 |
|---|---|---|---|
| RoboCasa: Open Drawer · DeepSeek-V4.1 Flash | 0.0 / 0.0 / 5 | 40.0 / 40.0 / 10 | +40.0 |
| RoboCasa: Turn On Sink Faucet · Qwen3.8-Flash-Next | 20.0 / 0.0 / 9 | 40.0 / 20.0 / 10 | +20.0 |
| RoboCasa: Turn On Sink Faucet · Claude Opus 5.5 | 100.0 / 80.0 / 8 | 80.0 / 80.0 / 10 | 0.0 |
| Active Search · Qwen3.8-27B | 41.2 / 50.7 / 10 | 51.7 / 69.0 / 15 | +18.3 |
| Active Search · Qwen3.8-Flash-Next | 16.5 / 21.0 / 5 | 50.3 / 59.3 / 12 | +38.3 |
| 3D Tracking · Qwen3.8-27B | 48.9 / 45.9 / 11 | 53.9 / 52.4 / 9 | +6.5 |
| 3D Tracking · Qwen3.8-Flash-Next | 63.4 / 56.9 / 9 | 65.7 / 58.9 / 12 | +2.0 |

（所有分数乘以 100；RoboCasa 是单任务、每划分 5 个 episode。）

结论：**7 对里 6 对的测试分在有 improver 时更高，提升从 2.0 到 40.0 分。** 第 7 对是 Opus 5.5 在 Turn On Sink Faucet 上两边都到 80.0，且冻结运行在第 8 轮已经达到最高验证分。增益最大的地方，恰好是“不改 harness 时几乎没进展”的地方：DeepSeek-V4.1 Flash 在 Open Drawer 上冻结时为 0.0，加了 improver 到 40.0；Qwen3.8-Flash-Next 在 Active Search 上从 21.0 到 59.3。在 3D Tracking 上，光是 executor 就把两个 Qwen 模型的验证分从 starter 的 19.4 提高到 48.9 和 63.4，improver 再在测试集上分别加 6.5 和 2.0。另外，没有 improver 的运行在 7 对里有 6 对结束得更早。

### 9.2 强模型的 harness 能帮到弱模型吗

第二个问题问的是 harness 的可迁移性。论文在 4 个任务上让弱模型从强模型运行结束时的最终 harness 出发，测试了几种设置：执行器冻结不再改；沿用强模型最终的 improver（只改 executor）；或者从强模型最终 improver 出发、用弱模型自己的 improver 继续编辑 executor 和它自己。

| 任务 | 弱模型 | 从强模型 harness 出发的结果 | 弱模型自己从起点迭代 | 强模型源运行 |
|---|---|---|---|---|
| RoboCasa: Open Drawer | DeepSeek-V4.1 Flash | 冻结执行器 20.0；带 Argon improver 60.0 | 40.0 | Gemini 4 Argon：80.0 |
| RoboCasa: Turn On Sink Faucet | Qwen3.8-Flash-Next | 冻结执行器 0.0；带 Opus improver 0.0 | 20.0 | Claude Opus 5.5：80.0 |
| Active Search | Qwen3.8-27B | 带 Argon improver 49.2 | 69.0 | Gemini 4 Argon：79.7 |
| 3D Tracking | Qwen3.8-27B | 带 Opus improver 53.8 | 52.4 | Claude Opus 5.5：79.6 |

**强模型造出的 harness 只在 4 个任务中的 2 个提升了弱模型的测试分**：Open Drawer 上 +20.0，3D Tracking 上 +1.4；在另外两个任务上反而不如弱模型自己从起点迭代（49.2 对 69.0；0.0 对 20.0），而且两个任务上弱模型都没有接近强模型的分数。这说明 harness 的改进有相当程度的模型特异性：它不是一个可以直接搬运的“最佳实践包”，在某个模型上调出来的提示、工具与控制逻辑，换一个模型未必还能用。

![配对运行与 harness 迁移](images/fig10-paired-harness.png)

*图 10：左：7 对配对运行的测试分（冻结 harness vs 自改进 harness）；右：强模型最终 harness 交给弱模型后的结果（4 个任务，2 个提升）。*

## 10 | 定性观察：从拨弄鸡蛋到叠好魔方

定性的前后对比来自论文的 Figure 5 至 9 与附录 D，绝大多数是 Claude Opus 5.5 运行的例子（也标注了其他模型）。它们展示的是单条运行中的变化，不是平均值。

**机器人操作。** RoboDojo 的 Fill Egg Holder：第 0 轮 starter 失败得 0 分，夹爪在篮子里乱探，始终没夹起鸡蛋；第 3 轮做到 90 分，四个鸡蛋全部直立放入蛋架，只因为盖子一直开着丢了最后 10 分。Pick From Conveyor By Image（GPT-6.1 Sol）：第 0 轮右臂把篮子撞飞、左夹爪在旁边空夹；第 6 轮一只手臂把篮子提在传送带上方，另一只在图案板上认出目标物体并夹起来放进去。Play Tic-Tac-Toe（GPT-6 Astra）：第 1 轮只放了一个环后策略就不响应了，得 10 分；第 8 轮两只手臂轮流走，放了五个环直到棋盘填满。RoboCasa 的 Kettle Boiling：第 0 轮机械臂在灶台边游荡、灶眼始终没点着；第 2 轮把水壶放到前灶眼上再去拧旋钮，壶下的加热环变红。Coffee Setup Mug（GPT-6.1 Sol）：第 0 轮到侧面撞翻了杯子；第 3 轮把杯子竖着放到了滴水盘的出水口下。Open Cabinet：第 4 轮夹爪一直去够把手却从不拉，第 7 轮钩住把手把门拉开。Turn On Sink Faucet（GLM-5.3 Flash）：第 0 轮机械臂根本没动、策略还在等模型时回合就超时了；第 10 轮伸手越过水槽，抓住把手四秒内抬起。RoboLab 的叠魔方（Opus）：第 0 轮叠上第二个方块后去够第三个时把整摞碰倒，只得了 50 分，40 次模型调用用完就停了；第 7 轮把三个方块逐个叠好放在最上面。

**主动视觉搜索。** Active Search 里，starter 与 Claude Opus 5.5 的最终解法对比：目标搜索和路径搜索题目上，最终解法在 360° 画面中的移动路径与停留点明显更有针对性，论文在图里用全景上的轨迹和 target zone 展示差异。

**ARC-AGI-2 与 ARC-AGI-3。** ARC-AGI-2 的三个验证谜题里，有一个谜题（8b28cd80）starter 直接“没有答案”，最终解法在第二次尝试时答对。ARC-AGI-3 的变化更能看出 harness 改了什么：最终解法告诉模型每个动作改动了哪些像素、去掉当前不可用的动作、游戏结束后自动重开。四个关卡的对比是：re86 第 5 关 starter 走 70 步未通关，最终解法 147 步通关；cn04 第 3 关 89 步未通关 → 100 步通关；ls20 第 3 关 522 步未通关 → 49 步通关；su15 第 4 关 43 步未通关 → 35 步通关。

**图像编辑。** 六张图的前后分数：加一只同种蜂虎使总数变成三只，starter 0 → 最终 95；先算再写到黑板上，0 → 89；“一周后的香蕉是什么样”，0 → 77；清理芦苇岸边的垃圾并自然补齐，0 → 83；把画里的花换成向日葵但保留花瓶、桃子和葡萄，63 → 91；去掉城市上空的雾霾保持建筑不变，51 → 75。附录里还有：红色伞面换成黄黑格子 72 → 89；失焦照片去模糊 0 → 75；去除路灯星芒眩光 53 → 77；去掉砖墙上的大阴影 66 → 77；整理书桌移除多余物品 48 → 84；把最左边瓶子改成钴蓝且保留笔触 38 → 88。

**Scene from Photo 与 3D Tracking。** 场景重建的起点是“空的房间盒子，没有家具”；第 1 轮给每件家具放一个盒状模板；第 4 轮（最终）开始生成每件家具的形状。3D Tracking 的六个片段对比：Lounge（测试划分，6 视角 4 物体）跟踪 mIoU 17.4 → 97.1；Office 31.6 → 86.3；Kitchen 12.3 → 86.8；Laundry room 16.1 → 75.8；Apartment 20.6 → 90.1；Meeting room 19.6 → 92.1。

**其余任务的一个缩影。** Ego-Exo Memory 里，starter 给模型看的是均匀采样的 8 帧，最终解法会先选出更有信息量的帧再回答，多道题的答案随之从错变对（D→C、A→B、A→D 等）。Visual Search 中 starter 与最终解法在 V\*Bench 与 HR-Bench 8K 上答案不同（D→C、B→D 等）。Video Quality 里，对音乐视频、电视片段、动画的打分从 3.00→3.50、1.30→1.71、4.00→4.50（人类平均意见分分别是 3.54、1.99、4.52），三组成对比较也从选 A 改为选 B，与人类选择一致。

![定性例子：前后对比](images/fig11-qualitative.png)

*图 11：定性例子的代表性快照。机器人任务通常在几轮内从 0 分走到部分分或成功；图像编辑与场景重建展示“看起来像”与“做对”的差别。*

## 11 | 证据边界与十个容易误读的点

1. **这是 harness 级自改进，不是权重级。** 被评估模型的权重在整个过程中从不更新，大多数任务不训练任何模型；少数任务的解法可能用开发集训练或微调辅助模型。论文明确说 Flex-RSI 不测量“修改自己参数”的模型，扩展到权重级自改进是未来工作。
2. **综合分是相对排名，不是绝对能力分。** 每个任务的原始指标不同，所以每题得分是“击败了该题其他模型的比例”；综合分是五个领域分的均值。100 分只表示在参与评测的模型池里最好，不能跨不同任务池直接比较。
3. **模型覆盖的任务数不同。** Opus 5.5 与 Qwen3.8-Flash-Next 跑了 20 个任务，Gemini 4 Argon 只跑了 9 个，Sonnet 5.5 与 Gemini 3.8 Flash 各 8 个。主结果只覆盖至少 6 个模型的 20 个任务，另外 4 个任务只有 2 个模型，数字应当结合覆盖范围读。
4. **每个模型每个任务只跑一次。** 重复跑过的取最新一次。主表没有误差棒。Table 8 的脚注就记录了一个例子：Opus 5.5 在 Turn On Sink Faucet 上按相同设置再跑一次自改进，测试分是 40.0，而表内那一次是 80.0。单次运行之间的小差距要谨慎解读。
5. **“自改进提升 10.4 分”是验证集口径。** 验证集用来决定候选去留，测试集只在最后评一次；另外部分任务的 starter 没有测测试分。验证集上的提升不应直接当作测试集上的等幅提升。
6. **预算公平但有逐模型例外。** 同一任务上各模型上限相同，但论文列出了一批例外（Gemini 模型在某些任务上 80 次调用；Active Search 开源模型美元上限 250；Kinematics/Mass 除 Opus 外的墙钟上限取 Opus 的用时；Embodied-SWE 与 Spatial-VSI 上 Qwen3.8-Flash-Next 的 token 上限取 Opus 的用量；机器人 suite 跑过 10 轮按第 10 轮计分）。读具体数字时需要回查 Table 10 及其正文说明。
7. **反馈粒度的发现是按任务分组的观察。** 9 个标量任务与 4 个二值任务不是随机分配的，任务难度、评估器和数据都在同时变化；它不是“同一任务把标量换成二值会怎样”的受控实验。
8. **起点低不等于改进空间大。** ARC-AGI-3 与 Scene from Video 的 starter 很低但几乎没提升；自改进需要可用的反馈路径。单答案任务里也有 Kinematics 这样的反例，造解法任务里也有 Multi-turn Editing 这样的反例。
9. **harness 迁移的证据很有限。** Table 9 只覆盖 4 个任务、每任务一对强弱模型；强模型 harness 只在 2 个任务上有帮助，幅度为 +20.0 和 +1.4，且弱模型都没接近强模型。不能据此声称 harness 可普遍迁移。
10. **协议管住的是评测完整性，不是安全评估。** 越界修改回滚、隐藏验证/测试集、400 行修改上限、崩溃回滚和进程清理保证了评测器不被改动；但论文没有做专门的安全评测或奖励投机分析，不应把“隔离做得好”和“自改进安全”混为一谈。

![证据边界](images/fig12-evidence.png)

*图 12：Flex-RSI 已经支持的结论与尚未建立的结论，以及当前结论成立所依赖的固定边界。*

## 12 | 十条工程启示与结论

1. **把 harness 当成一等公民来评测。** 只评测法会漏掉“改工作方式”的价值；把 executor 与 improver 分开、把解法分与 harness 贡献分开，才看得清增益来自哪里。
2. **三层数据划分是底线。** 开发集给 agent 用，验证集对 agent 隐藏且只用来决定去留，测试集只在最后用一次；沙箱隔离保证 agent 读不到隐藏数据。
3. **接受规则要有噪声门槛。** 起始 δ = 2σ，且允许 improver 修订它；这条规则本身也进入 harness，可以被显式审计。
4. **反馈越细，自改进越容易启动。** 标量分能奖励“变好了一部分”的修改；只有成败二值反馈时，改进者需要更长的运气才能撞上第一次成功，开源权重模型在这种设定下几乎停滞。
5. **先给 agent 可构建的产出。** 需要写程序、炼策略、搭流水线的任务才有复合改进空间；单答案任务的提升主要受模型能力本身限制。
6. **用严格检查暴露真实差距。** 外观相似不等于物体位置正确，渲染得像不等于仿真里站得稳；物理稳定性与精确正确性是当前闭源与开源差距最真实的尺子。
7. **Improver 是递归的核心。** 公式（3）里 I 既是算子又是参数；改 I 会改变之后所有修改的生成方式。这正是“递归自改进”与“优化下游 agent”的分界。
8. **给单次修改设上限。** 每次 improver 阶段最多改 400 行 harness，超过就整套回滚；这既限制搜索步长，也防止一次大改把已有能力改坏。
9. **定期做元复盘。** 每 4 轮检查哪类修改被接受、哪类导致停滞、接受规则过严还是过松、该记下哪些经验——这相当于把“怎么改进改进过程”也放进循环。
10. **先同模型迭代，再谈迁移。** Token 花得多不等于分高（秩相关 −0.05）；强模型的 harness 只在 2/4 个任务上帮到弱模型，先在自己的模型上把 harness 迭代好更可靠。

**结论：能力账、方法账、边界账。**

- **能力账**：24 个任务、6 个领域、18 个模型、177 次运行；自改进在 85% 的运行里提升验证分，中位 +10.4 分；综合分上 Claude Opus 5.5 以 91.6 领先，最好的开源权重模型 Qwen3.8-Flash-Next 以 49.1 排第五。
- **方法账**：用 executor / improver 双角色、开发 / 验证 / 测试三划分、隐藏验证集上的接受规则和统一的固定预算，把任务解法改进、harness 编辑贡献和跨模型迁移三个问题分开；配对实验给出 6/7 的提升，直接支持“改 harness 本身有贡献”。
- **边界账**：权重冻结、只测 harness 级自改进；每个模型每任务单次运行；综合分是相对排名；4 个任务只有 2 个模型；harness 跨模型迁移只在 2/4 个任务上有效；低起点任务（ARC-AGI-3、Scene from Video）可能几乎不改进。

Flex-RSI 的价值不在于给出“agent 已经能无限自我进化”的结论，而在于把“改进自己做事的方式”变成了一个可复现、可对照、可算账的基准问题。它最值得带走的发现是：**当评测从“答案对不对”转向“工作方式能不能变好”，不同模型的分化会比单看解题能力更明显；而要让自改进真的发生，需要可构建的产出、足够细的反馈，以及经得起严格检查的正确性。** 下一步的问题，论文也留得很清楚：权重级的自改进、harness 在不同模型间的通用性，以及 harness 编辑中的安全与奖励投机。

## 参考文献

1. Flex-RSI Team. Flex-RSI: Benchmarking Recursive Self-Improvement of Frontier Agents. arXiv:2611.08946v1, 2026.
2. Hu, S., Lu, C., & Clune, J. Automated Design of Agentic Systems. ICLR 2025.
3. Zhang, J., Hu, S., Lu, C., Lange, R., & Clune, J. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR 2026; arXiv:2505.22954.
4. Yin, X., Wang, X., Pan, L., et al. Gödel Agent: A Self-Referential Agent Framework for Recursive Self-Improvement. ACL 2025.
5. Robeyns, M., Szummer, M., & Aitchison, L. A Self-Improving Coding Agent. arXiv:2504.15228, 2025.
6. Zelikman, E., Lorch, E., Mackey, L., & Kalai, A. T. Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. COLM 2024.
7. Fernando, C., Banarse, D. S., Michalewski, H., et al. Promptbreeder: Self-Referential Self-Improvement via Prompt Evolution. arXiv:2309.16797, 2023.
8. Agrawal, L. A., Tan, S., Soylu, D., et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. ICLR 2026.
9. Novikov, A., Vũ, N., Eisenberger, M., et al. AlphaEvolve: A Coding Agent for Scientific and Algorithmic Discovery. 2025.
10. Lee, Y., Nair, R., Zhang, Q., et al. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
11. Zhang, J., Zhao, B., Yang, W., et al. Hyperagents. arXiv:2603.19461, 2026.
12. Zhang, H., Zhang, S., Li, K., et al. Self-Harness: Harnesses That Improve Themselves. arXiv:2606.09498, 2026.
13. Wang, W., Piękos, P., Li, N., et al. Huxley-Gödel Machine: Human-Level Coding Agent Development by an Approximation of the Optimal Self-Improving Machine. 2026.
14. Lee, H., Xu, J., Seely, J., et al. Recursive Harness Self-Improvement. arXiv:2607.15524, 2026.
15. Srikanth, D., Zhao, B., Xu, D., et al. Recursive Self-Improvement of AI Research Agents. arXiv:2609.26457, 2026.
16. Chan, J. S., Chowdhury, N., Jaffe, O., et al. MLE-bench: Evaluating Machine Learning Agents on Machine Learning Engineering. ICLR 2025.
17. Wijk, H., Lin, T., Becker, J., et al. RE-Bench: Evaluating Frontier AI R&D Capabilities of Language Model Agents Against Human Experts. arXiv:2411.15114, 2024.
18. Starace, G., Jaffe, O., Sherburn, D., et al. PaperBench: Evaluating AI's Ability to Replicate AI Research. arXiv:2504.01848, 2025.
19. RSI-Exam Team. RSI-Exam: Benchmarking Recursive Self-Improvement through Executable Research. 2026.
20. OpenRSI Foundation. OpenRSI Index. 2026.
21. Chen, Z., Zhu, D., & Zheng, L. N. Auditing the Product, Not the Recursion: The Evaluation Evidence Behind Recursive Self-Improvement Claims. arXiv:2610.27610, 2026.
22. Wang, Y., Xia, L., Liu, R., et al. SAGE: A Statistical Acceptance Gate for Self-Evolving Agents. arXiv:2609.36043, 2026.
23. Yao, K., Hu, C., Chen, J., et al. An Explicit Feedback Contract for Iterative ML-Agent Harnesses. arXiv:2610.28798, 2026.
24. Xia, P., Han, R., Wang, Z., et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24900, 2026.
25. Yao, S., Zhao, J., Yu, D., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023.
26. Shinn, N., Cassano, F., Gopinath, A., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023.
27. Wang, G., Xie, Y., Jiang, Y., et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
28. Yang, J., Jimenez, C. E., Wettig, A., et al. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS 2024.
29. Lu, C., Lu, C., Lange, R. T., et al. The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery. arXiv:2408.06292, 2024.
30. Chollet, F., Knoop, M., Kamradt, G., et al. ARC-AGI-2: A New Challenge for Frontier AI Reasoning Systems. arXiv:2505.11831, 2025.
31. ARC Prize Foundation. ARC-AGI-3: A New Challenge for Frontier Agentic Intelligence. arXiv:2603.24621, 2026.
32. Chen, T., Chen, Y., Li, Z., et al. RoboDojo: A Unified Sim-and-Real Benchmark for Comprehensive Evaluation of Generalist Robot Manipulation Policies. arXiv:2607.04434, 2026.
33. Nasiriany, S., Nasiriany, S., Maddukuri, A., & Zhu, Y. RoboCasa365: A Large-Scale Simulation Framework for Training and Benchmarking Generalist Robots. ICLR 2026.
34. Shen, Z., You, H., Liu, Y., et al. EmbodiedSWE: Coding Agents for Long Horizon Dexterous Robotics. arXiv:2609.27308, 2026.
35. Sun, S., Wang, C., Song, E., Gu, J., & Liu, L. HARMONY: Hierarchical Agentic Reasoning for Monocular Image-to-Scene Synthesis. arXiv:2609.26793, 2026.
36. Xie, S., Wang, L., Lin, G., Wang, Z., & Li, M. CoDimRecon: Agentic Reconstruction of Sim-Ready 3D Scenes with Deformable Curves, Surfaces, and Volumes. arXiv:2609.36024, 2026.
