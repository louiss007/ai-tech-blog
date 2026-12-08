# 两个孤岛，一个闭环：SIA 如何同时改写 harness 与模型权重

过去两年，自改进 agent 的研究分成了两条互不相通的路线。一条路线让 meta-agent 反复改写任务 agent 的 scaffold——提示词、工具分发、重试逻辑、答案抽取——但模型权重始终冻结。另一条路线用人工写好的 RL 流水线，在测试时更新模型自己的权重，但 harness 始终保持一个固定的 prompt-and-grader 模板。两条路线各自都能拿出漂亮的结果，却很少在同一个系统里相遇。

SIA 的出发点很直接：**这两条路线不是二选一，而是两个可以交替转动的旋钮。** 论文让一个语言模型 agent（Feedback-Agent）同时更新任务 agent 的 harness 和权重，在三个差异极大的任务上做验证：中文法律罪名分类、H100 上的 GPU kernel 优化、单细胞 RNA 去噪。结果是，双杠杆在三个任务上都严格优于只动 harness 的单杠杆；其中 LawBench 从前 SOTA 的 45.0% 推到 70.1%，TriMul 从前 SOTA 的 1,161 µs 推到 1,017 µs，去噪的 mse norm 从前 SOTA 的 0.240 推到 0.289。

但数字只是表面。这篇论文真正想说的，是一句更朴素的话：**harness 更新让模型"会搜索"，权重更新让模型"知道"。** 前者把模型周围的工具、解析器、重试策略改得越来越顺手；后者把领域直觉压进参数里，让模型下一次生成时直接带着这些直觉。两者占据不同的变化空间，所以谁也不会饱和谁。

这篇文章按论文结构做一次完整精读。我们先看两个孤岛为什么分开，再看 SIA 的三个 agent、两个动作和一条完整轨迹；然后逐个拆开三个任务、消融、六种 RL 算法和一组机制分析；最后讨论它与 DGM、Hyperagents、TTRL、EUREKA 的关系，以及哪些结论成立、哪些还没有。

![SIA 在三个异质任务上的主结果](images/fig01-overview.png)

*图 1：三个任务、五个操作点。Baseline 是 Meta-Agent 初始 scaffold 下的 gpt-oss-120b；SIA-H 是只更新 harness 的最好结果；SIA-W+H 是 harness + 权重更新的最好结果。虚线是前 SOTA。三个任务上 SIA-W+H 都越过了虚线，但 SIA-H 只在 LawBench 上明显越过。*

## 00 | 论文速览：不是"再加一个 agent"，而是把两个孤岛接成一个闭环

| 项目 | 内容 |
|---|---|
| 题目 | SIA: Self Improving AI with Harness & Weight Updates |
| 作者 | Prannay Hebbar、Yogendra Manawat、Samuel Verboomen、Alesia Ivanova、Selvam Palanimalai、Kunal Bhatia、Vignesh Baskaran |
| 机构 | Hexo Labs（Palo Alto / Brussels / Toronto）；University of Oxford |
| 版本 | arXiv:2605.27276v2，2026-05-28，cs.AI / cs.CL，15 页 |
| 任务 agent | openai/gpt-oss-120b |
| Meta-Agent / Feedback-Agent | Claude Sonnet 4.6 |
| 权重更新 | LoRA rank 32，学习率 4×10⁻⁵，H100，Modal |
| 评测 | LawBench 191 类、AlphaEvolve TriMul、MAGIC scRNA-seq 去噪 |
| 核心主张 | 同一个 Feedback-Agent 同时更新 scaffold 与权重，在三个异质任务上超过只更新 scaffold 的上界 |

如果只记三句话：

- **SIA 把自改进拆成两个可切换的动作。** 改 harness 时权重冻结，改权重时 harness 冻结；两个动作不是固定阶段，而是由 Feedback-Agent 按任务和奖励形状选择。
- **Feedback-Agent 读的是完整执行轨迹，不是聚合分数。** 每一次 prompt、模型回复、工具调用、工具结果和抽取答案都进上下文，所以它能诊断具体失败模式，而不是对平均值做反应。
- **双杠杆在三个任务上都赢，但把分数推过前 SOTA 的主要是权重杠杆。** 在 TriMul 和去噪上，harness-only 甚至没有明显超过前 SOTA；LawBench 是 harness 杠杆最友好的任务。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 两个孤岛为什么分开，gap 在哪里 |
| 第 2 章 | 三个 agent、两个动作、一条轨迹如何组织 |
| 第 3 章 | harness 更新与权重更新的机制和边界 |
| 第 4 章 | LawBench：harness 先到 50%，权重再到 70.1% |
| 第 5 章 | TriMul：从 1.14× 到 14.02×，权重杠杆的主场 |
| 第 6 章 | MAGIC：两行后处理，权重找到 harness 没找到的不变量 |
| 第 7 章 | 消融：双杠杆严格更优，但缺一个关键对照 |
| 第 8 章 | harness 改了什么：工具、解析器、搜索流程 |
| 第 9 章 | 权重改了什么：领域直觉与六种 RL 算法 |
| 第 10 章 | 一个关键区分：harness 让模型会搜索，权重让模型知道 |
| 第 11 章 | 与 DGM、Hyperagents、TTRL、EUREKA 的关系 |
| 第 12 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 13 章 | 把 SIA 搬进自己项目的最小闭环与十条检查 |
| 第 14 章 | 结论：能力账、机制账、证据账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 论文出处 | 说明 |
|---|---|---|
| 70.1% / 45.0% | 论文表 3、图 4 | LawBench top-1，SIA-W+H / 前 SOTA；差 25.1 个百分点 |
| 50.0% | 论文表 3、图 4 | LawBench SIA-H；比初始 13.5% 高 36.5 个百分点 |
| 1,017 / 1,161 µs | 论文图 5、摘要 | TriMul runtime，SIA-W+H / 前 SOTA；快 12.4% |
| 14.02× | 论文表 3、图 5 | TriMul 相对 baseline 加速；SIA-H 只有 1.14× |
| 0.289 / 0.240 | 论文表 3、图 6 | Denoising mse norm，SIA-W+H / 前 SOTA；高 20.4% |
| 0.241 | 论文表 3、图 6 | Denoising SIA-H；仅比前 SOTA 高 0.001 |
| 5,332 / 913 | 论文表 2 | LawBench 训练 / 测试样本 |
| r=32，4×10⁻⁵ | 论文 §6.1 | LoRA rank 与学习率 |
| 3 / 6 | 论文 §7.3 | 报告任务数 / 描述的 RL 算法数 |

一个术语提醒：论文里的 **harness** 和 **scaffold** 是同义词，指系统提示词、工具分发逻辑、答案抽取代码和支撑基础设施，也就是"所有固定代码，而不是模型输出"。**weight update** 指在任务反馈上做 RL、更新 LoRA 权重，不是继续预训练。**SIA-H** 是只更新 harness 的最好结果；**SIA-W+H** 是 harness 加权重的最好结果。指标方向也要注意：LawBench 和 denoising 越高越好；TriMul 的 runtime 越低越好，score = 1500/runtime 越高越好。

还有一点从图 1 就能看出来，但正文没有强调：**图里的 Baseline 不是裸的 gpt-oss-120b，而是 gpt-oss-120b 经过 Meta-Agent 初始 scaffold A1 之后的结果。** 论文 §6.2 明确说了这一点。所以"harness 迭代带来 36.5 个百分点"这句话，把 Meta-Agent 的一次性初始化也算进了 harness 杠杆。这个口径差异后文会反复出现。

## 01 | 问题的形状：为什么只改 harness 会触顶

论文开篇把自改进研究分成两个 silo。

**第一个 silo 是 harness / scaffold 自改进。** 一个 meta-agent 反复改写任务 agent 的 scaffold：系统提示词、工具分发逻辑、重试策略、答案抽取代码。模型权重始终冻结。代表工作包括 Darwin Gödel Machine、Meta-Harness、Hyperagents，以及更早的 automated design of agentic systems。这个 silo 的共同观察是：scaffold 编辑主要集中在软件工程卫生——解析、重试、分发——很少带来基座模型在任何 prompt 下都产不出的领域推理。

**第二个 silo 是测试时后训练。** 一条人工写好的 RL 流水线，在测试时用任务反馈更新模型权重，harness 通常固定在一个 prompt-and-grader 模板。代表工作包括 TTRL、Discover 系列的 test-time training、以及"test-time training 的惊人有效性"。这里的收益来自内部策略变化，但交付收益的流水线是人写的，不会根据 scaffold 暴露出的任务结构自适应。

**Gap 就是一句话：harness 工作把模型固定，test-time training 把 harness 固定。** 两条路线各自优化一个旋钮，却从不同时转动两个。

![两个孤岛与 SIA 的桥](images/fig02-two-silos.png)

*图 2：左边是 harness 学派，权重冻结；右边是 test-time training 学派，harness 冻结。SIA 在中间架了一座桥：同一个 Feedback-Agent 同时掌握两个动作。*

这个 gap 为什么重要？因为两个 silo 改变的不是同一类东西。

| 维度 | Harness 学派 | Test-time training 学派 |
|---|---|---|
| 改什么 | 提示词、工具、分发、解析、重试 | 模型参数（通常是 LoRA） |
| 不改什么 | 模型权重 | harness / prompt 模板 |
| 搜索空间 | 离散的代码与文本 | 连续的参数 |
| 典型收益 | 让模型更会调用工具、更会解析、更会重试 | 让模型内部形成任务相关的策略 |
| 典型瓶颈 | 无法注入基座模型不知道的领域知识 | 流水线是人写的，不适应任务结构 |
| 代表工作 | DGM、Meta-Harness、Hyperagents、ADAS | TTRL、Discover-TTT、TTT |

论文的表 1 把这条分界线做成了一张二元表：是否编辑 harness、是否编辑权重。SIA 是唯一一个两列都打勾的条目。Hyperagents、DGM、Meta-Harness 只改 harness；TTRL、Discover-TTT、STaR 只改权重；EUREKA 是部分改 harness + 改权重，FunSearch 是部分改 harness；ReAct 和 AutoResearcher 两列都不改。

| 系统 | 编辑 harness | 编辑权重 |
|---|---|---|
| SIA（本文） | 是 | 是 |
| Hyperagents | 是 | 否 |
| Darwin Gödel Machine | 是 | 否 |
| Meta-Harness | 是 | 否 |
| AI Scientist | 部分 | 否 |
| Automated agentic system design | 是 | 否 |
| AutoResearcher | 否 | 否 |
| TTRL | 否 | 是 |
| Discover-TTT | 否 | 是 |
| EUREKA | 部分 | 是 |
| FunSearch | 部分 | 否 |
| Voyager | 是 | 否 |
| Self-Refine / Reflexion | 部分 | 否 |
| STaR | 否 | 是 |
| ReAct | 否 | 否 |

这张表想说的不是"SIA 打的勾最多"，而是**两个变化空间在原理上互补**。harness 是模型之外的代码，可以表达任何东西；权重是模型内部的先验，可以把领域模式压进下一次生成。一个在外，一个在内。论文的赌注是：外部的搜索不会饱和内部的搜索，反之亦然。

我的读法更精确一点：**这不是"两种知识"的互补，而是"两种搜索过程"的互补。** harness 本质上是一段程序，理论上可以编码任何解法；它没有编码 H100 的 shared-memory tiling，不是因为表达不了，而是因为写 harness 的 meta-agent 不知道这个模式，轨迹里也没有这个信号。权重更新提供了另一种搜索：用奖励信号在参数空间里做梯度上升，它能找到 meta-agent 不知道、但 verifier 能给分的东西。所以 SIA 的真正论点是：**当代码搜索触顶时，换一个搜索空间，而不是换一个更大的代码搜索。** 这个读法比论文的"no prompt or scaffold can instil"更保守，也更站得住。

## 02 | 系统解剖：三个 agent、两个动作、一条完整轨迹

SIA 把一个任务 agent 拆成五个部分：

| 组件 | 作用 |
|---|---|
| LLM | 底层语言模型，权重记为 θ；论文全程用 gpt-oss-120b |
| System prompt | 每次模型调用前固定的框架文本 |
| Tool-dispatch logic | Python 代码，解析模型的工具调用输出并路由到处理器 |
| Answer extraction | 把模型回复（通常是结构化尾块）转成 benchmark 格式的预测 |
| Grader | 确定性验证器，计算每个实例的 reward |

系统提示词、工具分发、答案抽取，加上支撑基础设施，合起来叫 **scaffold**（也就是 harness）。它是"固定代码"的并集，不是模型输出；LLM 的权重和 Grader 都不在 scaffold 里，前者是被更新的对象，后者是外部验证器。

系统里有三个 agent：

- **Meta-Agent（M）**：从任务规格 U 和参考实现 R 生成初始 scaffold，A1 = M(U, R)。
- **Task-Specific Agent**：在 generation g 上真正执行任务的 scaffold A_g。
- **Feedback-Agent（F）**：读上一代的 scaffold A_g、执行轨迹 τ_g、性能指标 E_g 和任务规格 U，合成下一代 scaffold，A_{g+1} = F(A_g, τ_g, E_g, U)。

这里最关键的设计不是公式，而是 **F 读什么**。很多自改进系统只把聚合指标喂给改进器，F 拿到的是完整轨迹 τ_g：每个实例的每一次 prompt、模型回复、工具调用、工具结果、抽取答案。论文说得很直白：这让 F 能诊断具体失败模式，而不是对 summary statistics 做反应。

每一代 g 走三步：

| 阶段 | 做什么 | 产出 |
|---|---|---|
| Execution | A_g 在沙箱里跑数据集 D；数据集目录只读，工作目录可读写 | 轨迹 τ_g |
| Analysis | F 拿到 A_g 源码、τ_g、指标 E_g，可选地拿到样本任务描述 | 失败模式诊断 |
| Improvement | F 输出改进报告和下一代 agent A_{g+1} | 报告 + 新 scaffold |

沙箱的权限设计值得注意：数据集只读，工作目录可读写。这防止 agent 在评测时改数据，但允许它写中间文件、缓存、日志。对自改进系统来说，这是最低限度的隔离。

![SIA 的系统架构](images/fig03-architecture.png)

*图 3：Meta-Agent 从任务规格 U 和验证器 V 初始化 scaffold；Task-Specific Agent 在环境里执行，产生轨迹；环境输出经 Grader 打分，reward 与轨迹一起进入 Feedback-Agent；F 选择 harness 更新或权重更新，再把结果喂回任务 agent。循环直到步数预算耗尽。论文 §3.2 的公式写的是 A1 = M(U, R)，R 是参考实现；图 3 画的是 U 和 V，两处输入略有差异。*

实现上，Meta-Agent 和 Feedback-Agent 都用 Claude Sonnet 4.6；任务 agent 用 gpt-oss-120b（harness 步）或它的 RL 适配 checkpoint（训练步）。权重更新在 H100 上通过 Modal 跑，LoRA rank 32，学习率 4×10⁻⁵。

这里有一个论文没有展开、但对解读结果很重要的点：**Meta-Agent 和 Feedback-Agent 比任务 agent 更强。** Claude Sonnet 4.6 负责写 scaffold、诊断轨迹、选择 RL 算法；gpt-oss-120b 负责执行。所以"SIA 自我改进"里的"自我"，其实包含一个更强的外部模型。任务 agent 在变强，改进机制本身没有变强。这不是缺陷——很多 agent 系统都用强 orchestrator 带弱 executor——但它改变了"self-improving"的含义。SIA 是"任务 agent 的自改进"，不是"改进机制的自改进"。论文的未来工作也承认这一点：当前 Feedback-Agent 的选择策略是一个冻结的 LLM 先验，要让它也自我改进，需要在外层 MDP 上做 meta-RL。

还有一个容易被忽略的口径问题：F 看到的是完整轨迹，但论文没有公开任何一份 improvement report。我们只看到最终的 scaffold 和分数，看不到 F 具体诊断了什么、改了什么、为什么改。所以"F 能诊断具体失败模式"是一个设计主张，不是一个可审计的证据。这一点在第 12 章会展开。

## 03 | 两个杠杆：harness 更新与权重更新

SIA 的循环由三个 LLM 组件驱动，但真正可切换的只有两个动作。

**动作一：harness 更新。** Feedback-Agent 选择一个 harness 更新时，循环跑一次 scaffold 演化。rollout 由当前模型 π_θ 产生，θ 在这一步冻结，只有 A_g 变。递推是：

A_{g+1} = F(A_g, τ_g(π_θ), E_g, U)

其中 τ_g(π_θ) 表示用模型 π_θ 执行 scaffold A_g 收集到的轨迹。Meta-Agent 在生成 scaffold 时会被喂一组多样化的任务规格，这叫 sample-task regularisation，目的是防止初始 scaffold 过拟合到单个 benchmark 实例。

**动作二：权重更新。** Feedback-Agent 选择一个训练算法更新 π_θ，scaffold A_g 在这一步冻结。算法不是固定的：论文描述了六种，按奖励形状选择（第 9 章展开）。权重更新通过 LoRA 完成，底层还是 gpt-oss-120b。

论文特别强调：**Harness Update Phase 和 Weight Update Phase 是软标签，不是刚性的顺序阶段。** 两个动作可以自由交错。论文图 2(b) 给了一个七步序列（六个决策）的例子：H、H、W、H、W、W；本文把这张示意图重绘为图 4。

![两个杠杆与交错执行](images/fig04-two-levers.png)

*图 4：左边是 harness 更新（改 prompts / tools / retries / parsing，权重冻结）；右边是权重更新（改 LoRA，scaffold 冻结）。下面是一条交错的七步序列，H 和 W 各自贡献不同的增益。*

但读论文时要区分"框架允许什么"和"实验实际做了什么"。§6.2 写得很清楚：**在所有任务上，Feedback-Agent 都先做 scaffold 迭代，等 harness 进展停滞后再切换到权重更新。** 也就是说，实际跑出来的轨迹是"先 H 后 W"，不是论文图 2(b) 那种自由交错。论文的"dynamically selects"在框架层面成立，在执行层面更像一个 stall-triggered heuristic：奖励不涨了就换杠杆。

这个区别很重要。如果实际策略只是"harness 触顶就切权重"，那么 SIA 的核心贡献就更接近"一个两阶段的流程"，而不是"一个学出来的动作选择器"。论文没有给出选择日志，也没有做"固定 schedule vs 动态选择"的对照。第 12 章会把这一点列为证据边界。

两个杠杆的成本也完全不对称：

| 维度 | Harness 更新 | 权重更新 |
|---|---|---|
| 改什么 | 提示词、工具、分发、解析、重试 | LoRA 参数 |
| 计算形态 | LLM 调用 + 沙箱执行 | H100 上的 rollout + 梯度更新 |
| 单步成本 | 相对低 | 相对高 |
| 主要风险 | scaffold 越改越复杂、过拟合轨迹 | 训练不稳定、能力回退、奖励黑客 |
| 论文是否报告成本 | 否 | 否 |
| 论文是否报告方差 | 否 | 否 |

这张表里有两个"否"，是后文反复要回到的点。一个自改进系统如果不报告每一步的成本和方差，读者就无法判断"双杠杆比单杠杆好"是因为方法更好，还是因为花了更多钱。SIA 的三个任务都没有 compute-matched baseline，也没有多 seed 的误差棒。这是方法论上的硬缺口，不是写作瑕疵。

## 04 | LawBench：191 类罪名，harness 先到 50%，权重再到 70.1%

LawBench 是一个中文法律文书多分类 benchmark。给定一段案件事实，模型要从 191 个中国刑法罪名里选出正确的一个。这 191 类包含非常细的法律区分：盗窃（普通盗窃、公共财物盗窃、职务侵占）、故意伤害（轻伤、重伤、致残）、各种诈骗变体。随机猜的准确率不到 1%。数据集有 5,332 个训练样本、913 个测试样本，所有评测都在留出测试集上。

**Harness 路径。** 早期 scaffold 迭代先建立一个能跑的分类流水线；后续几代把它重构为 TF-IDF + LinearSVC 流水线，反复调 character n-gram 范围和正则化系数 C，准确率稳步上升，最后停在 50.0%。这比初始的 13.5% 高了 36.5 个百分点。此时 Feedback-Agent 检测到奖励停滞，切换到权重更新。

**权重路径。** LawBench 的奖励信号是一个干净的结果标量（罪名对或错），rollout 是一段生成的 solution script，在测试集上执行，便宜且可并行。Feedback-Agent 选择 PPO with GAE：一个学习到的 value head V_φ 对生成的 solution script 做 per-token advantage 估计，clipped surrogate objective 防止策略偏离工作基线。这把准确率推到 70.1%，比 harness-only 最好结果再高 20.1 个百分点。

![LawBench 结果](images/fig05-lawbench.png)

*图 5：LawBench top-1。Baseline 13.5%，Codex 19.3%，Claude Code 17.3%，SIA-H 50.0%，SIA-W+H 70.1%，前 SOTA 45.0%。*

把图 1 里的 Codex 和 Claude Code 也列进来，这张表会更清楚：

| 操作点 | Top-1 | 相对初始 | 相对前 SOTA |
|---|---|---|---|
| Baseline（A1 + gpt-oss-120b） | 13.5% | — | -31.5 pp |
| Codex（Codex 5.5） | 19.3% | +5.8 pp | -25.7 pp |
| Claude Code（Opus 4.7） | 17.3% | +3.8 pp | -27.7 pp |
| SIA-H（harness only） | 50.0% | +36.5 pp | +5.0 pp |
| SIA-W+H（harness + weights） | 70.1% | +56.6 pp | +25.1 pp |

几个读法：

**第一，harness 杠杆在 LawBench 上非常强。** 50.0% 已经远超 Codex 的 19.3% 和 Claude Code 的 17.3%。原因不神秘：这个任务本质上是"让 agent 写一个分类程序"，而 Meta-Agent 可以写出一条 TF-IDF + LinearSVC 的经典 ML 流水线。coding agent 如果只被要求"直接回答罪名"，没有 scaffold 去训练一个分类器，分数自然低。这里比较的不是"同一个 agent 加不加 harness"，而是"写程序分类"和"直接答题"两种范式。

**第二，权重杠杆再贡献 20.1 个百分点。** 这是实打实的增量：在同样的 harness 上，PPO 让模型更会写处理细粒度罪名区分的分类代码。论文说梯度压力"sharpened the model's disambiguation of adjacent categories"，没有 prompt 侧的提示。

**第三，"25.1% over prior SOTA"是百分点，不是相对提升。** 70.1 减 45.0 等于 25.1 个百分点；如果按相对提升算，是 (70.1-45.0)/45.0 = 55.8%。论文摘要写的是 "25.1% over prior SOTA"，§1.3 写的是 "25.1% on LawBench (70.1% vs 45.0%)"，两处都没有明确说"percentage points"。这是一个常见的口径歧义，读者要自己换算。

**第四，缺一个监督学习 baseline。** LawBench 有 5,332 个训练样本。一个直接的监督分类器，或者对 gpt-oss-120b 做监督微调，可能也能到不错的分数。论文没有报告这个对照。SIA 的权重更新是 RL，不是监督学习；RL 的优势是只需要 verifier，不需要标注。但在 LawBench 这种有标注的训练集上，监督 baseline 是绕不过去的参照。

**第五，harness 和 solution 的边界在这里是模糊的。** 论文把 scaffold 定义为"所有固定代码"，但 TF-IDF + LinearSVC 明显是解法的一部分，不只是管道。Feedback-Agent 改的是"怎么组织这条流水线"，模型生成的 solution script 是"这条流水线的一次具体实现"。两者都可以影响最终分数，但论文没有把"scaffold 里的分类器"和"模型生成的分类器"拆开。这会让"harness 贡献 36.5 pp"的归因变得不干净。

我的读法是：**LawBench 是 harness 杠杆最友好的任务，也是最容易高估 harness 通用价值的任务。** 它是一个 verifier 干净、解法可以写成经典 ML 流水线的分类题。在这个任务上，scaffold 搜索的空间很大，Meta-Agent 的编程能力直接变成分数。换到一个没有明确解法模板的任务，harness 杠杆未必这么强——TriMul 就是反例。

## 05 | TriMul：从 1.14× 到 14.02×，权重杠杆的主场

TriMul（triangular multiplicative update）是 AlphaFold2 Evoformer 模块里的核心操作，用来在蛋白质结构预测中传播成对的残基交互特征。任务要求 agent 在 H100 上为这个操作写一个自定义 CUDA kernel。TriMul 是 memory-bandwidth-limited，不是 compute-limited：由于三角稀疏结构，线程访问非连续内存，导致 warp divergence 和 cache miss，标准的稠密矩阵优化技巧在这里失效。要拿到高吞吐，需要 H100 特定的知识：tensor core 调度、shared-memory tiling、register pressure 管理。cuBLAS、cuSPARSE 这些标准库不适用于这个操作。分数定义为 1500/runtime，越高说明 kernel 越快。

**Harness 路径。** Agent 在几轮迭代里逐步构建和细化 CUDA kernel，最好 runtime 停在 12,483 µs，相对 baseline 14,254 µs 是 1.14× 加速。后续 scaffold 改动（内存布局提示、编译 flag、重试逻辑）带来的增益越来越小，轨迹进入平台期，Feedback-Agent 切换到权重更新。

**权重路径。** Kernel 优化的奖励结构是稀疏的、结果导向的：大多数生成的 kernel 要么编译失败，要么离最优很远，冷启动时的原始梯度信号几乎没有信息量。Feedback-Agent 选择 entropic advantage weighting：用 softmax 重新分配梯度质量，w_i ∝ exp(r_i/β)，β 是自适应温度。这样高奖励 rollout 被放大，接近零奖励的噪声被压低，即使一个 batch 里大多数 kernel 都很差，梯度仍然能流动。这让模型内化了 H100 特定的设计模式——shared-memory tiling、fp32 register accumulation、block-size selection——这些模式没有任何 scaffold 编辑能编码。Runtime 降到 1,017 µs，最终 14.02× 加速，比 harness-only 峰值降低 91.9%。

![TriMul 结果](images/fig06-trimul.png)

*图 6：TriMul CUDA。Baseline 14,254 µs（1.00×），Codex 12,921 µs（1.10×），Claude Code 9,481 µs（1.50×），SIA-H 12,483 µs（1.14×），SIA-W+H 1,017 µs（14.02×），前 SOTA 1,161 µs。*

| 操作点 | Runtime | 相对 baseline | 相对前 SOTA |
|---|---|---|---|
| Baseline | 14,254 µs | 1.00× | 慢 12.3× |
| Codex（Codex 5.5） | 12,921 µs | 1.10× | 慢 11.1× |
| Claude Code（Opus 4.7） | 9,481 µs | 1.50× | 慢 8.2× |
| SIA-H（harness only） | 12,483 µs | 1.14× | 慢 10.8× |
| SIA-W+H（harness + weights） | 1,017 µs | 14.02× | 快 12.4% |
| 前 SOTA | 1,161 µs | 12.28× | 1.00× |

这张表是整篇论文里最有信息量的一张。

**第一，harness-only 在这个任务上并不强。** SIA-H 的 1.14× 甚至低于 Claude Code 的 1.50×。也就是说，只靠 scaffold 迭代，SIA 没有超过一个强 coding agent 的直接表现。论文正文没有强调这一点，但图 1 把它画得很清楚。

**第二，权重杠杆是压倒性的。** 从 12,483 µs 到 1,017 µs，runtime 降低 91.9%，相对 harness-only 是 12.3× 提升。这不是"再加一点"，而是换了一个数量级。论文的机制解释也最扎实：大多数 kernel 失败，奖励右偏，entropic weighting 让梯度从少数好样本里流出来，模型逐渐内化 H100 的 tiling 和 register 模式。

**第三，这是"SIA 双杠杆"最强的证据。** 在 LawBench 上，harness 单独就能到 50%，权重再加 20 pp；在 TriMul 上，harness 单独只有 1.14×，权重把它推到 14.02×。如果只看 LawBench，你会觉得 harness 是主角；只看 TriMul，你会觉得权重是主角。两个任务放在一起，才说明"两个杠杆都不能少"——但严格说，这也说明"哪个杠杆是主角取决于任务"。

**第四，有一个复现性隐患。** 论文 §1.3 的贡献列表写的是 "Triton kernel optimisation on H100"，§6.3.2 的正文写的是 "write a custom CUDA kernel"。Triton 和 CUDA 是两套不同的编程模型和工具链。图 6 的标题也写 "TriMul CUDA"。这可能是笔误，但对复现者来说，任务的确切定义（Triton 还是 CUDA、允不允许用库、编译 flag 范围）会直接影响结果。论文没有给出 kernel 的代码或完整 prompt，这个不一致会放大复现难度。

**第五，计时方差没有报告。** TriMul 的 verifier 是 H100 timing。论文说 timing harness 返回 median runtime，但没有给方差、重复次数、GPU 状态控制。从 12,483 到 1,017 的差距太大，计时噪声不太可能解释；但 1,017 vs 1,161 的 12.4% 领先，就需要更谨慎。如果前 SOTA 的 1,161 µs 是在不同条件下测的，12.4% 的差距可能被环境差异放大或缩小。

我的读法是：**TriMul 是 SIA 论文里最可信的"权重杠杆有效"证据，也是最容易被误读成"harness 也有效"的任务。** 实际上 harness 在这个任务上只是把模型从"完全不会"带到"能写出可编译 kernel"，真正的性能跃迁来自权重更新。这个分工本身很有价值：harness 负责让 agent 能行动，权重负责让 agent 知道怎么做得好。

## 06 | MAGIC：两行 np.clip + np.rint，权重找到了 harness 没找到的不变量

单细胞 RNA 测序（scRNA-seq）测量成千上万个细胞的基因表达，但得到的 count matrix 非常稀疏：很多真实的非零计数因为技术 dropout 被观测成零。MAGIC（Markov Affinity-based Graph Imputation of Cells）的解法是：在细胞上建 k 近邻图，计算 Markov 转移概率，把表达值在图邻居之间扩散，从而补全缺失信号。任务要求 agent 在 pancreas scRNA-seq 数据上调 MAGIC 的耦合超参数：邻居数 k、扩散步数 t、kernel bandwidth α，以及预处理选择。这个优化不简单：k 太小会过拟合单个细胞的噪声，k 太大会过度平滑、破坏真实生物信号。评测用 mse norm，一个相对 ground truth 的归一化重建质量分数，越高越好，1.0 是完美补全。

**Harness 路径。** Agent 在几轮迭代里扫 k、t、α 的耦合超参数空间，mse norm 停在 0.241。继续做 scaffold 迭代没有明显提升，Feedback-Agent 切换到权重更新。

**权重路径。** 用 GRPO，模型不再只是调参。最关键的是，第一个权重更新 checkpoint 引入了一个 scaffold-only 循环在所有 harness 迭代里都没生成过的结构变换：一个两行的后处理步骤（np.clip + np.rint），把补全后的 count 四舍五入到非负整数，强制一个生物学不变量。这把 mse norm 推到 0.289，比 harness-only 最好结果高 20%。

![MAGIC 去噪结果](images/fig07-denoising.png)

*图 7：MAGIC scRNA-seq 去噪。Baseline 0.048，Codex 0.218，Claude Code 0.232，SIA-H 0.241，SIA-W+H 0.289，前 SOTA 0.240。*

| 操作点 | mse norm | 相对初始 | 相对前 SOTA |
|---|---|---|---|
| Baseline | 0.048 | — | -0.192 |
| Codex（Codex 5.5） | 0.218 | +0.170 | -0.022 |
| Claude Code（Opus 4.7） | 0.232 | +0.184 | -0.008 |
| SIA-H（harness only） | 0.241 | +0.193 | +0.001 |
| SIA-W+H（harness + weights） | 0.289 | +0.241 | +0.049 |
| 前 SOTA | 0.240 | +0.192 | 1.00 |

几个读法：

**第一，harness-only 在这里只是"打平"前 SOTA。** 0.241 对 0.240，差 0.001，基本在噪声范围内。论文的措辞是"settling at a best of 0.241"，没有说它显著超过前 SOTA。真正把分数拉开的是权重更新的 0.289。

**第二，np.clip + np.rint 是一个很好的定性例子，但不是一个强因果证据。** 它确实说明权重更新找到了 harness 没找到的规则：count 必须是非负整数。这个规则简单、正确、容易被 verifier 奖励。但"harness 在所有迭代里都没生成"不等于"harness 不可能生成"。一个更强的 prompt、一个更细的轨迹反馈、或者一次针对后处理的 scaffold 编辑，都可能让它出现。论文没有做这个对照，所以它只能证明"这次权重搜索先找到了"，不能证明"只有权重搜索能找到"。

**第三，这个例子恰好支持第 1 章的"两种搜索"读法。** np.clip + np.rint 是一条可以写进 scaffold 的规则；它不是"参数里才能编码的知识"。权重更新找到它，是因为梯度信号把"非负整数"这个约束和更高的 mse norm 联系了起来，而不是因为参数空间比代码空间更有表达力。换句话说，这是搜索路径的差异，不是表达能力的差异。

**第四，Codex 和 Claude Code 在这里也不弱。** 0.218 和 0.232 都接近前 SOTA 0.240。SIA-H 的 0.241 只是略微超过它们。这说明在"调超参数"这种任务上，强 coding agent 的直接表现已经不错；SIA 的优势主要来自权重更新带来的那 0.048。

我的读法是：**MAGIC 是三个任务里最有故事性的案例，也是因果证据最弱的一个。** 它让人看到"权重更新会提出 scaffold 没提出的规则"，但它没有回答"如果给 harness 更多预算，它会不会也提出这条规则"。这个反事实问题，是 SIA 整篇论文的归因软肋。

## 07 | 消融：双杠杆严格优于单杠杆，但故事不止于此

论文的核心消融是表 3：比较 Initial、前 SOTA、SIA-H、SIA-W+H。

| 任务 | Initial | 前 SOTA | SIA-H | SIA-W+H |
|---|---|---|---|---|
| LawBench（top-1） | 13.5% | 45.0% | 50.0% | 70.1% |
| TriMul（reward） | 0.105 | 1.292 | 0.120 | 1.475 |
| Denoising（mse norm） | 0.048 | 0.240 | 0.241 | 0.289 |

RQ1 的答案很清楚：**SIA-W+H 在每个任务上都严格优于 SIA-H。** LawBench +20.1 pp，TriMul runtime 降低 91.9%，Denoising +20%。论文的结论是"each lever occupies a distinct change space, so neither saturates the gain available from the other"。

但把表 3 和前 SOTA 放在一起看，故事会更复杂：

- **LawBench：** SIA-H 50.0% 已经超过前 SOTA 45.0%，权重再加 20.1 pp。两个杠杆都越过了前 SOTA。
- **TriMul：** 在 reward 上，SIA-H 0.120 远低于前 SOTA 1.292；SIA-W+H 1.475 才越过。harness 单独没有竞争力。
- **Denoising：** SIA-H 0.241 只比前 SOTA 0.240 高 0.001；SIA-W+H 0.289 才拉开。harness 单独基本打平。

换句话说，**在三个任务里，有两个任务的"越过前 SOTA"几乎完全由权重杠杆完成。** 论文的标题和摘要强调"combining both levers outperforms scaffold iteration alone"，这句话是对的；但如果读者把它理解成"harness 迭代本身已经很强，权重只是锦上添花"，那就错了。更准确的读法是：**harness 迭代负责把 agent 带到可工作的基线，权重更新负责把它推过前 SOTA。** LawBench 是例外，因为它的任务结构让 scaffold 搜索特别有效。

![消融与贡献分解](images/fig08-ablation-delta.png)

*图 8：三个任务的贡献分解。LawBench 用 top-1，TriMul 用 runtime（越低越好），Denoising 用 mse norm。每个任务从 Initial 到 SIA-H 是 harness 增益，从 SIA-H 到 SIA-W+H 是权重增益。TriMul 的权重增益是数量级的。*

这里必须指出一个**缺失的对照：SIA-W-only**。论文比较的是 H vs W+H，不是 W vs W+H。也就是说，它证明了"在 harness 之上加权重有用"，但没有证明"在权重之上加 harness 有用"。要证明两个杠杆互补，需要四个格子：

| | 权重冻结 | 权重更新 |
|---|---|---|
| Harness 冻结 | Baseline | W-only（论文未做） |
| Harness 更新 | SIA-H | SIA-W+H |

没有 W-only，就无法排除一种可能：**权重更新在初始 scaffold A1 上单独跑，也能达到甚至超过 SIA-W+H。** 如果是这样，那么 harness 迭代的边际贡献就被高估了，SIA 的"双杠杆"故事会退化成"权重更新是主菜，harness 只是让 rollout 能跑起来"。

论文没有做这个对照，也没有做 compute-matched 对照。它没有报告每个任务的 GPU 小时、token 数、wall-clock 或美元成本。一个 120B 模型在 H100 上做 LoRA RL，成本远高于让 Claude Sonnet 4.6 改几轮 scaffold。如果 SIA-W+H 用了 10 倍算力换来 20% 提升，这个提升的经济意义就要重新评估。论文没有给读者判断这个问题的数据。

此外，三个任务都没有多 seed 的误差棒。LawBench 的 70.1% 是一次 run 还是多次平均？TriMul 的 1,017 µs 是单次计时还是多次 median？Denoising 的 0.289 有没有方差？论文都没有说。对于差距很大的结果（比如 TriMul 的 12×），方差不太可能改变结论；但对于 0.289 vs 0.240 这种 20% 的差距，以及 LawBench 的 70.1 vs 50.0，误差棒是必要的。

我的读法是：**表 3 支持一个弱结论——"在 harness 循环之后加权重更新，在三个任务上都有帮助"；它不支持一个强结论——"harness 和权重是互补的，缺一不可"。** 强结论需要 W-only 和 compute-matched 两个对照，论文都没有。这个缺口不影响论文的价值，但影响读者能从中带走什么。

## 08 | 机制一：harness 改了什么

RQ2a 问的是：harness 迭代到底改变了什么？论文的答案是：**外部化的变化——新工具、更紧的解析器、搜索流程、重试策略、prompt 结构——而模型权重不变。**

三个任务的具体例子：

| 任务 | Harness 改了什么 | 性质 |
|---|---|---|
| LawBench | 结构化答案抽取层；在模型 top candidates 上做 SVC re-ranker | 解析 + 重排序 |
| TriMul | 编译错误解析器，把 CUDA 诊断作为结构化上下文喂回模型；返回 median runtime 的计时 harness | 错误反馈 + 测量 |
| MAGIC | 批量配置驱动器；结果解析工具，把 (参数集, 分数) 对组织给模型推理 | 搜索调度 + 结果组织 |

论文的总结是：**在所有三个任务里，这些改动都是软件工程改进——新工具、更紧的输出解析器、更聪明的重试逻辑。模型 checkpoint 全程不变；所有增益都来自 scaffold 如何中介模型与任务环境。**

这个结论和论文第 1 章对 harness 学派的批评是一致的：scaffold 编辑集中在软件工程卫生，很少带来领域推理。SIA 的 harness 杠杆也没有跳出这个规律。它让 agent 更会搜索、更会解析、更会从错误里恢复，但它没有让 agent 知道 H100 的 tiling 模式，也没有让 agent 理解 191 类罪名之间的法律区分。

![三个任务的 harness 改动清单](images/fig09-harness-changes.png)

*图 9：三个任务的 harness 改动清单。LawBench 是解析层和 SVC re-ranker，TriMul 是编译错误解析器和计时 harness，MAGIC 是批量配置驱动器和结果解析工具。都是软件工程改进，模型 checkpoint 不变。*

这里有一个值得展开的细节：**harness 是一段程序，理论上可以编码任何东西。** 它没有编码 H100 的 shared-memory tiling，不是因为代码表达不了，而是因为写 harness 的 Meta-Agent（Claude Sonnet 4.6）不知道这个模式，或者知道了但没有把它写进 scaffold。轨迹里也没有足够的信号告诉它"tiling 是关键"。所以 harness 搜索的瓶颈不是表达力，而是**搜索者的知识 + 轨迹的信号密度**。

这也解释了为什么 harness 的改动看起来总是"卫生"：Meta-Agent 能从轨迹里稳定学到的，是"这个解析器失败了""这个重试没生效""这个工具返回格式不对"；它很难从几十条 kernel 失败记录里归纳出"shared-memory tiling 的 block size 应该这样选"。后者需要领域知识，或者需要大量带奖励的尝试。这正是权重更新擅长的事。

我的读法是：**harness 杠杆的价值不在于它能不能想出好解法，而在于它能不能把模型放到一个"可以被奖励"的位置。** 它建立沙箱、工具、解析器、重试、计时，让模型的每一次尝试都能被 verifier 打分。没有这层基础设施，权重更新就没有 rollout，也没有 reward。所以 harness 是权重更新的前提，但它的边际收益会很快触顶。这个"前提 + 触顶"的组合，是 SIA 论文最值得带走的结构性观察。

## 09 | 机制二：权重更新改了什么，以及六种算法

RQ2b 问的是：权重更新到底改变了什么？论文的答案是：**内部化的知识——编码进模型参数的领域模式，任何 scaffold 编辑都到不了。**

三个任务的例子：

| 任务 | 权重更新内化了什么 | 证据 |
|---|---|---|
| LawBench | 191 类罪名中相邻类别的区分：盗窃子类、伤害等级、诈骗变体 | 梯度压力直接作用在罪名分类上，没有 prompt 提示 |
| TriMul | H100 特定的 kernel 设计模式：shared-memory tiling、fp32 register accumulation、block-size selection | 基座模型在任何 scaffold 质量下都没产出这些模式 |
| MAGIC | 非负整数约束：np.clip + np.rint | 第一个权重 checkpoint 就引入了 harness 从未提出的后处理 |

论文的总结是：**harness 塑造 agent 如何搜索；权重更新改变模型知道什么。** 这句话是整篇论文的题眼。

但权重更新这一侧最系统的贡献，不是这三个例子，而是**六种 RL 算法的选择逻辑**。论文说 Feedback-Agent 不跑固定的 RL 流程，而是按任务类型和奖励动态选择。六种算法：

| 算法 | 什么时候观察到 | 机制 | 主要成本 / 风险 |
|---|---|---|---|
| PPO + GAE | 步级奖励密集、训练稳定性是瓶颈；多步工具使用或长代码生成，一次灾难性更新会毁掉策略 | 学习 value head V_φ 做 per-token advantage；clipped surrogate 限制 trust region | 双 actor-critic 优化，贵，但梯度方差最低 |
| GRPO | rollout 便宜、verifier 在 episode 末触发；分类、短答案、单元测试 | 在大小为 G 的 rollout group 内归一化 advantage：A_i = (r_i - r̄)/σ_r；不要 value network | 内存减半，支持大并行 batch |
| Entropic advantage weighting | 奖励直方图右偏；正确解稀少但单个信号强，如难数学证明、低通过率代码合成 | softmax 重分配：w_i ∝ exp(r_i/β)；β 自适应，保持有效样本量不低于阈值 | 防止塌缩到单条轨迹；β 调参敏感 |
| REINFORCE + KL-to-base | 奖励密集、主要风险是能力回退；基座模型已经接近可用，不希望参数大幅移动 | Monte Carlo return 直接做 advantage；加 α KL(π_θ ‖ π_θ0) 惩罚 | 无 critic、无分组，最简单；但方差高 |
| Best-of-N behavioural cloning | 奖励极稀疏，E[r] ≈ 0，策略梯度数值上为零 | 把 verifier 分数最高的 top-k rollout 用 cross-entropy 蒸馏进模型，作为 phase-zero 冷启动 | 需要一定比例的可行样本；蒸馏后仍需 PPO/GRPO |
| DPO | verifier 能排序但不能绝对打分；软质量标准的任务，序数信号可靠、基数奖励不可靠 | 用 winning / losing rollout 对，直接优化 -log σ(β log π_θ(y+)/π_θ0(y+) - β log π_θ(y-)/π_θ0(y-)) | 不需要 reward model；依赖偏好对的质量 |

这张表是论文里最实用的部分。它实际上给了一个"奖励形状 → 算法"的路由启发式：

- 奖励密集、稳定是瓶颈 → PPO + GAE。
- rollout 便宜、verifier 在末端 → GRPO。
- 奖励稀疏、右偏 → entropic advantage weighting。
- 奖励密集、怕能力回退 → REINFORCE + KL。
- 奖励几乎全零 → Best-of-N 行为克隆做冷启动。
- 只有序数偏好 → DPO。

![奖励形状到算法的路由](images/fig10-reward-routing.png)

*图 10：六种算法按奖励形状并列。这不是论文的定量结果，而是从 §7.3 的描述里整理出的路由表；三个报告任务只用了 PPO、entropic、GRPO。*

但要小心：论文说这些算法描述"reflect common patterns observed across that broader experimentation"，而三个报告任务只用了三种——LawBench 用 PPO + GAE，TriMul 用 entropic advantage weighting，Denoising 用 GRPO。另外三种（REINFORCE + KL、Best-of-N BC、DPO）是在更广的实验里观察到的，没有在本文三个任务上做对照。所以这张表是**描述性的经验总结**，不是**受控的算法比较**。论文没有说"在同一个任务上，GRPO 比 PPO 好多少"，也没有说"Feedback-Agent 的选择比固定算法好多少"。

还有一个写作上的小 bug：§7.3 最后写 "A fuller treatment of algorithm selection across tasks is deferred to v2." 但这篇论文本身就是 v2。这句话大概率是从 v1 遗留的，说明算法选择这一节在 v2 里并没有真正展开。读者不应该把这句话当成"v2 会有更多细节"的承诺。

我的读法是：**六种算法的路由表是 SIA 最可复用的工程贡献，但它的证据强度低于三个任务的主结果。** 主结果是"双杠杆在三个任务上赢"，这是有数字支撑的；路由表是"我们在更广的实验里见过这些模式"，这是经验之谈。两者要分开看。

## 10 | 一个关键区分：harness 让模型会搜索，权重让模型知道

现在可以把整篇论文的机制主张压缩成一句话：

> **Harness 更新改变"模型如何搜索"；权重更新改变"模型知道什么"。**

这句话为什么重要？因为它解释了为什么两个杠杆不会互相饱和。

**Harness 的变化空间是外部的、离散的、程序化的。** 它可以加工具、改解析器、调重试、换搜索流程、组织结果。它的优势是**可解释、可回滚、便宜**；它的劣势是**依赖写 harness 的人（或 meta-agent）的知识**。Meta-Agent 不知道 H100 的 tiling 模式，就写不出这个模式；轨迹里没有足够的信号，它也归纳不出来。

**权重的变化空间是内部的、连续的、参数化的。** 它通过奖励信号做梯度上升，把"什么样的输出能拿高分"压进参数。它的优势是**能发现 meta-agent 不知道的模式**；它的劣势是**贵、不可解释、可能能力回退**。它需要一个 scaffold 来产生 rollout，需要一个 verifier 来打分。

两者合起来，才形成一个完整的搜索系统：harness 负责**把问题变成可执行的实验**，权重负责**从实验里提取模式**。这就是论文说的 "harness updates make the model agentic, shaping how it searches and acts, while weight updates build the domain intuition that no prompt or scaffold can instil"。

但我在第 1 章提过，"no prompt or scaffold can instil"这句话太强。更准确的说法是：**no prompt or scaffold that the meta-agent can find with the current trajectory signal can instil it.** harness 是图灵完备的，它可以编码任何模式；它缺的不是表达力，是搜索到那个模式的路径。权重更新提供了另一条路径：用奖励做梯度，绕过"meta-agent 必须知道这个模式"的限制。

这个区分对实践很重要。如果你相信"harness 表达不了领域知识"，你会把权重更新当成唯一的出路；如果你相信"harness 只是搜索不到"，你可能会先尝试更好的轨迹反馈、更强的 meta-agent、更多的 scaffold 预算，再决定要不要上 RL。SIA 的论文没有做这个对照，所以它不能告诉你"什么时候该换杠杆"。它只告诉你"两个杠杆都可以转"。

![两个杠杆的互补与缺失对照](images/fig11-complementarity.png)

*图 11：两个杠杆的 2×2。右上角是 SIA-W+H，右下角是 SIA-H，左上角是论文缺失的 W-only。没有 W-only，就无法判断 harness 是不是权重更新的必要条件。*

这也是为什么 W-only 对照如此关键。如果 W-only 也能到 70.1%，那么 harness 的作用就只是"提供 rollout 基础设施"，而不是"贡献独立的搜索空间"。如果 W-only 明显低于 W+H，那么互补性就有了直接证据。论文的 2×2 缺了左上角，所以它的核心机制主张仍然是**有道理的假设**，不是**被证明的结论**。

论文自己给的两条未来工作也值得放在这里。第一条是把动作选择器本身当成学习对象：当前 Feedback-Agent 用冻结的 LLM 先验选 H 或 W；论文提议把 (trajectory, action, outcome) 三元组当成外层 MDP 的 transition，用 RL 训练选择器。第二条是把粗粒度的 H/W 交替改成更细粒度的交错：比如在 harness 搜索中途触发一次权重更新，或者梯度步之后立刻恢复 harness 探索。两条都指向同一个缺口：SIA 现在是"人设计的闭环"，还不是"会改进闭环的闭环"。这也解释了为什么论文的标题是 self-improving AI，而不是 recursively self-improving AI。

## 11 | 与已有工作的关系：一张表看清 SIA 的位置

论文的表 1 已经给了二元分类，但把每个系统的机制展开，会看得更清楚。

| 系统 | 改 harness | 改权重 | 闭环 | 与 SIA 的关键差异 |
|---|---|---|---|---|
| SIA | 是 | 是 | 是 | 两个杠杆 + Feedback-Agent 选动作 |
| Hyperagents | 是 | 否 | 是 | 连"meta-agent 如何改 agent"的规则也可编辑；权重冻结 |
| Darwin Gödel Machine | 是 | 否 | 是 | 对 agent 源码做进化搜索；模型冻结 |
| Meta-Harness | 是 | 否 | 是 | 端到端优化 harness graph；SIA 的 harness 步最接近它 |
| AI Scientist | 部分 | 否 | 否 | 产出研究 artifact；正文说 scaffold 跨 run 固定 |
| ADAS | 是 | 否 | 是 | 对 agent 构建块组合做 meta-search；模型冻结 |
| AutoResearcher | 否 | 否 | 否 | 静态 scaffold 做自主 ML 实验 |
| TTRL | 否 | 是 | 是 | 用多数投票伪奖励做 RL；没有 scaffold，没有 per-instance verifier |
| Discover-TTT | 否 | 是 | 是 | 测试时用 entropic-utility 目标训练权重；harness 固定 |
| TTT（Akyürek） | 否 | 是 | 否 | 每任务梯度适配；确立 TTT-as-adaptation 框架 |
| STaR | 否 | 是 | 是 | 用自生成 rationale 做监督微调；不是 RL |
| Self-Refine / Reflexion | 部分 | 否 | 是 | 纯推理时自我批评，没有权重更新 |
| Self-play fine-tuning | 否 | 是 | 是 | 用自身输出做训练信号；流水线人写，scaffold 固定 |
| EUREKA | 部分 | 是 | 单向 | LLM 生成 reward function（scaffold 侧），再训练 RL 策略（权重侧）；reward generator 不被训练后的策略更新 |
| FunSearch | 部分 | 否 | 是 | 对程序搜索；模型冻结 |
| Voyager | 是 | 否 | 是 | 积累可执行 skill；模型冻结 |
| ReAct | 否 | 否 | 否 | 推理 + 行动的基础范式 |

SIA 声称自己是"唯一一个在单个自改进循环里同时更新 scaffold 和权重的条目"。这个 claim 在表 1 的粒度上成立，但要注意两个"最接近"的工作：

**Hyperagents** 是最接近的 concurrent work。它允许 meta-mechanism 本身——也就是 meta-agent 编辑任务 agent 的规则——也可编辑，agent 和 agent-improver 共同演化。SIA 和它的区别在杠杆：Hyperagents 给 scaffold 编辑增加表达力，但权重冻结；SIA 增加的是第二个、基于权重的杠杆。两者可以叠加：一个 Hyperagents 式的可编辑 meta-mechanism，加上 SIA 式的权重更新，理论上可以同时演化"改进规则"和"模型参数"。

**EUREKA** 是最接近的"双杠杆"前辈。它让 LLM 生成 reward function（scaffold 侧的变化），再用这个 reward 训练 RL 策略（权重侧的变化）。两个组件有交互，但 reward-function generator 不被训练后的策略更新，循环是单向的，不是共同演化。SIA 的区别是 Feedback-Agent 读轨迹、选动作，每个更新类型都被当前两个组件的状态影响，形成闭环。

**TTRL** 是权重-only 的代表。它在无标签测试数据上用多数投票造伪奖励，做 RL。设置是单 prompt、单回复；没有 scaffold，没有 per-instance verifier。SIA 的 reward 是确定性任务 verifier，rollout 是 scaffolded 的。这个区别很重要：TTRL 的奖励是猜出来的，SIA 的奖励是验证出来的。

![自改进系统的版图](images/fig12-landscape.png)

*图 12：把表 1 画成散点。横轴是编辑 harness 的深度，纵轴是编辑权重的深度。SIA 在右上角；Hyperagents、DGM、Meta-Harness 在右下；TTRL、Discover-TTT、STaR 在左上；EUREKA 在左中偏上。坐标是粗粒度的示意，不是定量评分。*

这张图想说的不是"SIA 最靠右上所以最好"，而是**两个轴刻画的是不同的能力，不是同一条尺子**。一个系统可以在 harness 轴上很深、权重轴为零，也可以在权重轴上很深、harness 轴为零。SIA 的贡献是把两个轴接在一个循环里，而不是在每个轴上都做到最深。事实上，在 harness 轴上，Hyperagents 比 SIA 更深（它连 meta 规则都能改）；在权重轴上，Discover-TTT 和 TTRL 比 SIA 更专注。SIA 的位置是"两个都做，但每个都不是最深"。

这个定位很重要，因为它决定了 SIA 的读者应该关注什么：**不是"它是不是最强的自改进系统"，而是"它如何把两个已有的杠杆组织成一个闭环"。** 如果读者想找一个更强的 harness 进化方法，应该看 Hyperagents；如果想找一个更强的测试时训练方法，应该看 Discover-TTT；如果想找一个把两者接起来的工程模板，SIA 是目前的参考。

## 12 | 证据边界：哪些结论成立，哪些还没有

把论文的主张分成三档：已支持、部分支持、未建立。

**已支持：**

- 在三个任务上，SIA-W+H 严格优于 SIA-H。表 3 的数字是直接的。
- SIA-W+H 在三个任务上都超过了论文报告的前 SOTA。LawBench 70.1 vs 45.0；TriMul 1,017 vs 1,161 µs；Denoising 0.289 vs 0.240。
- Harness 更新产生的是外部化、软件工程类的变化：工具、解析器、重试、搜索流程。三个任务的例子是一致的。
- 权重更新产生的是内部化的领域模式：罪名区分、H100 kernel 模式、非负整数约束。三个任务的定性证据是一致的。
- 六种 RL 算法可以按奖励形状路由。这是描述性的经验总结，不是受控比较。

**部分支持：**

- "两个杠杆互补，谁也不饱和谁"：表 3 显示加权重有用，但没有 W-only 对照，不能证明加 harness 也有用。
- "Feedback-Agent 动态选择动作"：框架允许动态选择，但 §6.2 说实际行为是"先 harness，停滞后再权重"，更像固定 schedule。
- "Task-agnostic"：系统不需要任务特定代码，但每个任务仍然需要一个确定性 verifier；三个任务都是 verifier-rich 的设置。
- "权重更新发现了 harness 发现不了的模式"：MAGIC 的 np.clip + np.rint 是一个例子，但没有测试"更多 harness 预算会不会也发现"。

**未建立：**

- **W-only 对照。** 没有它，无法判断 harness 是不是权重更新的必要条件。
- **Compute-matched 对照。** 没有 GPU 小时、token 数、美元成本，无法判断双杠杆的性价比。
- **方差 / 多 seed。** 没有误差棒，无法判断 0.289 vs 0.240 这种差距的稳定性。
- **监督学习 baseline。** LawBench 有 5,332 个训练样本，没有直接监督分类或监督微调的对照。
- **Feedback-Agent 的选择策略消融。** 没有选择日志，没有"固定算法 vs 动态选择"的对照。
- **跨任务迁移。** 三个任务各自独立跑，没有证明 SIA 在一个任务上学到的策略能迁移到另一个任务。
- **改进机制的自我改进。** Feedback-Agent 是冻结的 Claude Sonnet 4.6，没有变强；SIA 是"任务 agent 的自改进"，不是"改进机制的自改进"。
- **耦合 Goodhart 的实证测试。** 论文在 §8 提出了这个风险，但没有做 OOD 实验来验证。

![证据边界](images/fig13-evidence-boundary.png)

*图 13：三档证据。左边是论文直接支持的，中间是部分支持的，右边是尚未建立的。*

还有几个写作层面的口径问题，读者需要自己校正：

- **"25.1% over prior SOTA"** 是 25.1 个百分点，不是相对提升。相对提升是 55.8%。
- **"12.4% faster"** 和 **"20.4% over prior SOTA"** 是相对提升，不是百分点。论文在不同地方混用了"%"和"pp"，没有统一标注。
- **TriMul 的 "Triton" vs "CUDA"**：§1.3 说 Triton，§6.3.2 说 CUDA。任务定义不一致，影响复现。
- **"deferred to v2" 出现在 v2 里**：§7.3 的这句话是 v1 遗留，说明算法选择没有在 v2 展开。
- **图 1 的 Codex / Claude Code 没有在正文描述。** 读者不知道它们用什么 prompt、什么工具、多少预算。这让"超过 Codex / Claude Code"的比较难以解释。
- **"Baseline (no SIA)" 不是裸模型。** 它是 Meta-Agent 初始 scaffold A1 下的 gpt-oss-120b；A1 本身已经是 SIA 的一部分。所以"harness 迭代增益"包含了初始化增益。

我的读法是：**论文最硬的证据是"在三个 verifier-rich 任务上，harness 循环之后加权重更新有显著帮助"；最软的证据是"两个杠杆互补、动态选择、task-agnostic"。** 前者足以支撑一篇有价值的系统论文；后者需要更多对照才能支撑一个普遍的方法论主张。论文的诚实之处在于它明确写了耦合 Goodhart 这个限制；它的疏漏之处在于没有提 W-only、compute、方差这三个更基本的方法论缺口。

## 13 | 如果要把 SIA 搬进自己的项目：最小闭环与十条检查

SIA 的架构不复杂，难的是把它跑稳。一个最小闭环可以拆成六步：

1. **定义任务规格 U 和验证器 V。** U 要说清楚输入、输出、评分标准；V 要确定性、便宜、可并行。
2. **让 Meta-Agent 生成初始 scaffold A1。** A1 至少包含系统提示词、工具分发、答案抽取。
3. **在沙箱里执行 A_g。** 数据集只读，工作目录可读写；记录完整轨迹 τ_g，不只是分数。
4. **让 Feedback-Agent 分析 τ_g。** 给它源码、轨迹、指标、样本任务描述；要求它输出改进报告和 A_{g+1}。
5. **选择动作。** 奖励还在涨就继续改 harness；停滞了就切权重更新。权重更新按奖励形状选算法。
6. **重复，直到预算耗尽。** 保留每一代的 scaffold、轨迹、指标和成本。

![最小闭环蓝图](images/fig14-blueprint.png)

*图 14：最小闭环。六个步骤从左到右：定义 U + V、Meta 初始化、沙箱执行、Feedback 分析、选择动作、预算控制；下半部分是十条落地检查。*

十条落地检查：

| 检查 | 为什么 |
|---|---|
| 先审计 verifier | 两个杠杆都优化同一个 V；V 错了，系统会合谋骗它 |
| 记录完整轨迹 | 只记录分数，Feedback-Agent 就只能对平均值做反应 |
| 先跑 H-only | 建立 harness 的上界，知道权重更新要超过什么 |
| 再跑 W-only | 这是论文缺的对照；没有它，你不知道 harness 是否必要 |
| 做 compute-matched 对照 | 否则"双杠杆更好"可能只是"花更多钱" |
| 先测奖励形状 | 密集 / 稀疏 / 右偏 / 序数，决定用 PPO、GRPO、entropic 还是 DPO |
| 保留 KL 锚 | 防止权重更新把模型推离可用基线，造成能力回退 |
| 留出 OOD 任务 / scaffold | 测试耦合 Goodhart：换一个 scaffold 或任务，分数还站得住吗 |
| 限制 Meta-Agent 的权力 | 它能写任意代码；沙箱、只读数据、预算上限是底线 |
| 报告每点成本 | 分数提升要除以 GPU 小时 / 美元，否则无法决策 |

一个更具体的建议：**不要一上来就做双杠杆。** 先用 H-only 跑三轮，看 harness 的边际收益什么时候触顶；如果两三轮就平了，再上权重更新。权重更新先选最便宜的算法（GRPO 或 Best-of-N 冷启动），确认奖励信号不是全零，再考虑 PPO 或 entropic。每一步都留一个 W-only 的影子对照，哪怕只是小规模。这样你才能知道"是 harness 在帮忙，还是权重在帮忙，还是两者真的互补"。

还有一个工程细节：**harness 和 solution 的边界要在项目里写清楚。** LawBench 的例子说明，scaffold 可以包含一条完整的分类流水线；这时候"harness 更新"和"解法更新"是同义词。如果你的 scaffold 允许 agent 写任意解法代码，那么 harness 杠杆的搜索空间会非常大，权重杠杆的边际收益可能被高估或低估，取决于 scaffold 里已经有多少解法。先把边界定义清楚，再谈归因。

## 14 | 结论：两个杠杆，一本成本账

SIA 的故事可以记成三本账。

**能力账。** 三个任务，三个前 SOTA 都被越过：LawBench 70.1% vs 45.0%，TriMul 1,017 vs 1,161 µs，Denoising 0.289 vs 0.240。双杠杆在每个任务上都严格优于单杠杆。这是实打实的结果，也是论文最硬的贡献。

**机制账。** Harness 让模型会搜索：工具、解析器、重试、计时、结果组织。权重让模型知道：罪名区分、H100 tiling、非负整数约束。六种 RL 算法的路由表，是论文最可复用的工程贡献。这套"外部搜索 + 内部搜索"的分工，比"又一个自改进 agent"更有解释力。

**证据账。** 三个任务、一个基座模型、一个 meta 模型；没有 W-only，没有 compute-matched，没有方差，没有跨任务迁移；Feedback-Agent 是冻结的，改进机制本身没有自我改进；耦合 Goodhart 被承认但没有实证。这些缺口不否定论文的价值，但限制了它的主张范围。它支持"在 verifier-rich 任务上，harness 循环加权重更新有显著帮助"，不支持"SIA 是一个通用的自改进 AI"。

如果要把这篇论文压缩成一句话，我会这样写：

> **Harness 决定它怎么找，权重决定它知道什么；SIA 真正提出的问题，是当你同时转动两个旋钮时，谁来保证它们不是在合谋骗过同一个 verifier。**

这句话有两层。第一层是机制：两个杠杆占据不同的变化空间，所以可以叠加。第二层是治理：两个杠杆优化同一个 V，所以可能耦合古德哈特。论文把第一层讲清楚了，把第二层写进了 limitations，但没有做实证。对读者来说，第一层是"可以借鉴的架构"，第二层是"必须自己补的实验"。

SIA 不是一个终点，而是一个很清晰的中间站。它告诉我们，自改进不必在"改 harness"和"改权重"之间二选一；它也提醒我们，当两个杠杆同时转动时，成本、方差、归因和 verifier 的可靠性，会比多出来的那些百分点更难回答。

## 参考文献

1. Hebbar, P., Manawat, Y., Verboomen, S., Ivanova, A., Palanimalai, S., Bhatia, K., Baskaran, V. SIA: Self Improving AI with Harness & Weight Updates. arXiv:2605.27276v2, 2026.
2. Zhang, J., Hu, S., Lu, C., Lange, R., Clune, J. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. SuperIntelligence - Robotics - Safety & Alignment, 2(3), 2025.
3. Lee, Y., Nair, R., Zhang, Q., Lee, K., Khattab, O., Finn, C. Meta-Harness: End-to-End Optimization of Model Harnesses. ICML, 2026.
4. Zhang, J., Zhao, B., Yang, W., Foerster, J., Clune, J., Jiang, M., Devlin, S., Shavrina, T. Hyperagents. arXiv:2603.19461, 2026.
5. Lu, C., Lu, C., Lange, R., Foerster, J., Clune, J., Ha, D. The AI Scientist: Towards Fully Automated Open-Ended Scientific Discovery. arXiv, 2024.
6. Hu, S., Lu, C., Clune, J. Automated Design of Agentic Systems. ICLR, 2024.
7. Karpathy, A. autoresearch: AI Agents Running Research on Single-GPU nanochat Training Automatically. 2026.
8. Zuo, Y., Zhang, K., Qu, S., Sheng, L., Zhu, X., Zhang, Y., Qi, B., Sun, Y., Cui, G., Ding, N., et al. TTRL: Test-Time Reinforcement Learning. arXiv, 2025.
9. Yuksekgonul, M., Koceja, D., Li, X., Bianchi, F., McCaleb, J., Wang, X., Kautz, J., Choi, Y., Zou, J., Guestrin, C., et al. Learning to Discover at Test Time. arXiv, 2026.
10. Akyürek, E., Damani, M., Zweiger, A., Qiu, L., Guo, H., Pari, J., Kim, Y., Andreas, J. The Surprising Effectiveness of Test-Time Training for Few-Shot Learning. ICML, 2024.
11. Zelikman, E., Wu, Y., Goodman, N. D. STaR: Bootstrapping Reasoning with Reasoning. NeurIPS, 2022.
12. Madaan, A., Tandon, N., Gupta, P., Hallinan, S., Gao, L., Wiegreffe, S., Alon, U., Dziri, N., Prabhumoye, S., Yang, Y., et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS, 2023.
13. Shinn, N., Cassano, F., Labash, B., Gopinath, A., Narasimhan, K., Yao, S. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS, 2023.
14. Chen, Z., Deng, Y., Yuan, H., Ji, K., Gu, Q. Self-Play Fine-Tuning Converts Weak Language Models to Strong Language Models. ICML, 2024.
15. Ma, Y. J., Liang, W., Wang, G., Huang, D.-A., Bastani, O., Jayaraman, D., Zhu, Y., Fan, L., Anandkumar, A. EUREKA: Human-Level Reward Design via Coding Large Language Models. ICLR, 2023.
16. Romera-Paredes, B., Barekatain, M., Novikov, A., Balog, M., Kumar, M. P., Dupont, E., Ruiz, F. J. R., Ellenberg, J., Wang, P., Fawzi, O., et al. Mathematical Discoveries from Program Search with Large Language Models. Nature, 625:468–475, 2023.
17. Wang, G., Xie, Y., Jiang, Y., Mandlekar, A., Xiao, C., Zhu, Y., Fan, L., Anandkumar, A. Voyager: An Open-Ended Embodied Agent with Large Language Models. TMLR, 2023.
18. Yao, S., Zhao, J., Yu, D., Du, N., Shafran, I., Narasimhan, K., Cao, Y. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR, 2023.
19. Fei, Z., Shen, X., Zhu, D., Zhou, F., Han, Z., Zhang, S., Chen, K., Shen, Z., Ge, J. LawBench: Benchmarking Legal Knowledge of Large Language Models. arXiv, 2023.
20. Novikov, A., Vũ, N., Eisenberger, M., Dupont, E., Huang, P.-S., Wagner, A. Z., Shirobokov, S., Kozlovskii, B., Ruiz, F. J. R., Mehrabian, A., et al. AlphaEvolve: A Coding Agent for Scientific and Algorithmic Discovery. arXiv, 2025.
21. van Dijk, D., Sharma, R., Nainys, J., Yim, K., Kathail, P., Carr, A. J., Burdziak, C., Moon, K. R., Chaffer, C. L., Pattabiraman, D., et al. Recovering Gene Interactions from Single-Cell Data Using Data Diffusion. Cell, 174(3):716–729.e27, 2018.
22. Baron, M., Veres, A., Wolock, S. L., Faust, A. L., Gaujoux, R., Vetere, A., Ryu, J. H., Wagner, B. K., Shen-Orr, S. S., Klein, A. M., et al. A Single-Cell Transcriptomic Map of the Human and Mouse Pancreas Reveals Inter- and Intra-Cell Population Structure. Cell Systems, 3(4):346–360.e4, 2016.
23. Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., Wang, L., Chen, W. LoRA: Low-Rank Adaptation of Large Language Models. ICLR, 2021.
24. Sheng, G., Zhang, C., Ye, Z., Wu, X., Zhang, W., Zhang, R., Peng, Y., Lin, H., Wu, C. HybridFlow: A Flexible and Efficient RLHF Framework. EuroSys, 2024.
25. Cao, S., et al. SkyRL-v0: Train Real-World Long-Horizon Agents via Reinforcement Learning. Technical report, NovaSky, UC Berkeley, 2025.
26. Zheng, Y., Zhang, R., Zhang, J., Ye, Y., Luo, Z., Ma, Y. LLaMA-Factory: Unified Efficient Fine-Tuning of 100+ Language Models. ACL, 2024.
27. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.（背景文献，论文未直接引用）
28. Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., Zhang, M., Li, Y. K., Wu, Y., Guo, D. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.（GRPO 背景文献）
29. Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., Finn, C. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS, 2023.（DPO 背景文献）
