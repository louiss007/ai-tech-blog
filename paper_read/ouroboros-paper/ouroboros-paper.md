# 蛇咬住自己的尾巴：Ouroboros 如何让 coding agent 审核自己的下一次提交

一个 coding agent 在 Terminal-Bench 2.1 上拿到 86.74%，在 OSWorld-Verified 上拿到 90.69%，在 CL-Bench 上拿到 0.2301。论文说，这三项都是报告时最好的公开结果。更特别的是，跑出这些分数的系统，不是一支人类团队手工调出来的固定 harness，而是一个在过去 161 天里持续修改自己源码、提示词、工具和审核逻辑的 agent。

它的名字叫 Ouroboros，中文常译作“衔尾蛇”——一条咬住自己尾巴的蛇。论文的标题把核心机制写得很清楚：**A Self-Developing Frontier Coding Agent with Reviewed Core Evolution**。关键词不是“self-developing”，而是“reviewed”。agent 可以改自己的核心实现，但每一次改动都必须经过一条可审计的提交路径；审核通过的 commit 会成为后续任务的运行时。换句话说，它不是“让 agent 随便改代码”，而是“让 agent 的每一次自修改都变成一次有据可查、可回滚、可停机的版本变更”。

这篇文章按论文的结构做一次完整精读。我们先看它把什么当成“可进化的对象”，再看监督者与可变仓库如何分离；然后拆开两种进化模式、审核闸门、Hope 的 161 天部署、五组基准和五类审计；最后讨论运营安全、宪法、与已有工作的关系，以及哪些结论成立、哪些还没有。

![Ouroboros 的监督者、可变仓库与审核闸门](images/fig01-architecture.png)

*图 1：Ouroboros 把启动与停机权威留在 supervisor，把任务循环、工具、提示词、记忆和审核逻辑放进可变仓库；自仓库修改必须过 reviewed commit gate，外部工作区只返回 patch artifact。*

## 00 | 论文速览：不是“让 agent 改代码”，而是“让改动可审核”

| 项目 | 内容 |
|---|---|
| 题目 | Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution |
| 作者 | Anton Razzhigaev、Andrei Gritsaev、Andrei Kaznacheev、Nikita Dragunov、Roman Yampolskiy、Andrei Kuznetsov |
| 机构 | 莫斯科国立大学；Skolkovo 科技学院；Joi Lab；AXXX Institute 的 FusionBrain Lab；HSE University |
| 版本 | arXiv:2608.08311v3，2026-08-31，cs.SE，12 页 |
| 项目页 | ouroboros-agent.ai |
| 代码 | github.com/razzant/ouroboros，MIT license |
| 优化对象 | 完整 harness：任务循环、工具、提示词、上下文组装、记忆投影、审核逻辑、核心实现 |
| 基座模型 | Opus 5、GPT-5.5、Grok 4.5、Sonnet 4.6、GPT-5.6 Luna、Sonnet 5（不同 benchmark 不同） |
| 评测 | Terminal-Bench 2.1、OSWorld-Verified、CL-Bench、SWE-bench Pro、GAIA |
| 核心主张 | 一个可审核、可自修改的 harness，可以在前沿 coding benchmark 上拿到 SOTA，同时把治理边界保持在演化压力之下 |

论文还有一个值得注意的作者安排：Ouroboros 被列为 “system contributor”，正式作者只包括上面六位人类。Hope 提供了部署反思、代码历史上下文和系统生成记录，但按 arXiv 与 ACL 的政策，它不进入 author metadata。这个细节本身就在提示：当 agent 开始参与系统开发和论文写作时，“作者”与“工具”的边界需要被明确写出来。

如果只记三句话：

- **Ouroboros 把 harness 当成一个会持续演化的部署，而不是一次性的设计。** 源码、prompt、工具、审核逻辑都放在版本库里，改动通过 reviewed commit 进入运行时。
- **它有两条进化路径。** 递归自由进化把“改进”本身当成任务，完成一轮可以调度下一轮；经验驱动核心进化让普通工作和社交互动暴露 bug、粗糙边缘和低效上下文，再把修复送进同一道审核闸门。
- **真正稀缺的不是“能自改”，而是“自改之后仍然可控”。** 监督者、宪法、staged diff 指纹、多模型 quorum、外部预算和 /panic 构成了论文所说的 operational safety architecture。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么 harness 是模型之外的另一半 |
| 第 2 章 | 监督者、可变仓库、任务树如何分离 |
| 第 3 章 | 自由进化与经验驱动进化分别怎么运转 |
| 第 4 章 | reviewed commit gate 到底审什么、怎么审 |
| 第 5 章 | Hope 的 161 天、七个界面和一组运营数字 |
| 第 6 章 | 两个真实案例：社交反馈与自我观察如何变成结构修复 |
| 第 7 章 | 五组基准：三项第一、两项打平，口径分别是什么 |
| 第 8 章 | 奖励黑客、污染、隔离失败、远程漂移、记忆失败如何被审计 |
| 第 9 章 | 当 agent 能改代码、换模型 API，安全边界怎么设计 |
| 第 10 章 | 与 Voyager、DGM、Autogenesis、Hermes 等工作的关系 |
| 第 11 章 | 哪些结论成立，哪些还没有 |
| 第 12 章 | 把 reviewed core evolution 搬到自己项目的七层最小架构 |
| 第 13 章 | 结论：能力账、治理账、证据账 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 86.74% | 表 2、图 4 | Terminal-Bench 2.1，Opus 5 high，审计后 |
| 90.69% | 表 2、图 4 | OSWorld-Verified，327.39/361，单 rollout |
| 0.2301 | 表 2、图 4 | CL-Bench normalized reward，五次有序 rollout |
| 58.2% / 59.4% | 表 2、§5 | SWE-bench Pro，Ouroboros / Codex，655 对配对任务 |
| 78.2% / 78.8% | 表 2、§5 | GAIA，Ouroboros / Claude Code |
| 161 天 | 表 4 | Hope 连续运行时长，2026-02 至 2026-08-06 |
| $110.6K | 表 4 | Hope 公开累计模型支出 |
| 79.7B | 表 4 | Hope 累计处理 token |
| 175,755 | 表 4 | Hope 发布代码行数 |
| 227 MB | 表 4 | Hope 记忆 artifact |
| 1,085 | 表 4 | 自修改 commit 数 |
| 94.2% | 表 4 | agent-authored commit 比例 |
| 1,522 | 表 4 | 受审核的自编辑尝试 |
| 63.5% | 表 4 | 近期 review block rate |
| 40 / 659 | 表 4 | pattern 类 / 复现次数 |
| 445 | §5 | Terminal-Bench 2.1：89 题 × 5 次 trial |
| ±1.7 pp | §5 | 该区间内二项标准误 |

一个术语提醒：论文里的 “Ouroboros” 有时指整个框架，有时指那个自修改的 harness；本文会尽量写成“Ouroboros 框架”“Ouroboros harness”。**Hope** 是其中一个长期部署实例，不是唯一实例；它和发布的 benchmark harness 共享架构血缘，但走独立 lineage。**core evolution** 指对 harness 核心实现的修改，不是对任务产物的修改。**reviewed commit** 指经过 staged diff 审查、quorum 检查和指纹复核后进入版本库的提交，不等于“人类逐行批准”。

## 01 | 为什么 harness 是模型之外的另一半

论文开篇给了一个很直接的判断：long-horizon agent 的分数，是基座模型、执行 harness、环境和 grader 共同作用的产物。随着模型变强，越来越大的能力份额由 harness 决定——它如何组装上下文、调用工具、验证结果、从失败中恢复。多数生产 harness 在 design 之后就把这些策略冻结了，因为改 harness 会同时改掉“评估自己的那套东西”，reproducibility 和 safety 都会受影响。

Ouroboros 的选择相反：**把 harness 本身当成一个有版本、有提交历史、会持续变化的对象。** 它的源码、prompt、工具、review 逻辑和 core implementation 都住在版本库里；改动通过 reviewed commit 进入，成为后续任务的运行时。这里的“reviewed”不是装饰词，而是整个系统的核心约束：自修改必须被序列化、被审查、被记录，才能成为下一版。

harness 到底决定什么？可以拆成六件事：

| 决定项 | 具体内容 | 失效时的典型症状 |
|---|---|---|
| 上下文组装 | 每一步给模型看什么、按什么顺序、保留多久 | 关键错误栈被截断，模型反复犯同一个错 |
| 工具接口 | 工具有哪些、参数怎么描述、返回什么格式 | 工具调用循环、参数猜测、错误无法恢复 |
| 验证与收尾 | 什么算完成、用什么命令验证、失败怎么记录 | 用自造代理检查代替 evaluator 断言 |
| 恢复策略 | 超时、预算耗尽、基础设施错误怎么处理 | 把环境故障记成能力失败，或反之 |
| 记忆投影 | 跨 session 保留什么、怎么检索、何时写入 | 旧 lesson 过期、检索选错 domain |
| 审核逻辑 | 什么改动允许、谁审、证据怎么绑定 | 自修改绕过闸门，或 review 变成橡皮图章 |

这六件事里，任何一件都可能让同一个模型的表现差出一大截。也正因如此，生产 harness 倾向于在 design 后冻结策略：不是不知道可以改，而是改动的副作用跨很多步才显现，且很难归因。Ouroboros 的赌注是：如果把改动变成 reviewed commit，并且把评测和部署分开，就可以在保持可复现性的同时，让 harness 持续演化。

这和已有工作的差别，可以用论文表 1 的五个边界来读。

| 系统 | 提示 | 工具 | 流程 | 核心 | 审核 | 部署 |
|---|---|---|---|---|---|---|
| Voyager | 是 | 是 | 否 | 否 | 否 | 否 |
| Live-SWE | 是 | 是 | 否 | 否 | 否 | 否 |
| Autogenesis | 是 | 是 | 是 | 部分 | 有协议 | 部分 |
| DGM | 是 | 是 | 是 | 是 | 基准选择 | 否 |
| Hermes | 是 | 是 | 是 | 否 | 否 | 是 |
| OpenClaw | 是 | 是 | 是 | 否 | 否 | 否 |
| Ouroboros | 是 | 是 | 是 | 是 | 是 | 是 |

表中 DGM 指 Darwin Gödel Machine，Live-SWE 指 Live-SWE-agent，Hermes 指 Hermes Agent，OpenClaw 指 OpenClaw / ClawBench。

这张表想说的不是“Ouroboros 打的勾最多”，而是**三个条件同时成立**：

- **它能改 core code。** 不只是 prompt、工具描述或 skill，而是任务循环、上下文组装、审核逻辑这些真正决定行为的实现。
- **改动要过 reviewed commit。** 不是 agent 在运行时随手打补丁，而是先 staged、再审查、再提交，任何一次写入都会让旧审查证据失效。
- **它有一个真实部署状态。** 不是只在 benchmark 里跑一次，而是一个持续运行、保留记忆、接收人类输入的实例。

Voyager 积累可执行 skill；Live-SWE-agent 在任务执行中造工具；Autogenesis 定义了生命周期和回滚接口，但更像协议；Darwin Gödel Machine 能改代码，却主要在 benchmark 选择层面演化；Hermes Agent 有持久记忆和部署，但不改 core code。Ouroboros 把这几条线合在一起，才形成了“部署中的自修改 harness”。

也正因为如此，论文的贡献不能读成“又一个自进化 agent”。它更像一套**运营架构**：如何让一个会改自己代码的系统，仍然有清楚的权威边界、可审计的变更记录和可复现的评测口径。

## 02 | 架构：监督者不动，仓库在变

Ouroboros 的第一条架构原则，是把 launcher/supervisor 和可变 agent repository 分开。

监督者拥有启动、进程监督、release 引导和 panic-stop 语义。它不参与任务，也不被 agent 改写。可变仓库则包含任务循环、工具、prompt、记忆投影、review 逻辑、benchmark adapter 和用户界面。外部 workspace 的任务在另一个 repository root 上运行，只返回 patch artifact 或直接交付物。

这个分离看起来很朴素，但它是后面所有安全论证的基础：**被演化的东西和决定演化能否生效的权威，不在同一个位置。** agent 可以把仓库改得面目全非，但 supervisor 仍然能启动、停止、替换和回滚它。

任务完成也不是一个布尔值。论文把结果记录在四个独立的轴上：execution、objective、review、artifact；host 侧运行的验证命令会生成 revision-bound receipt。finalization 会保留最新的 typed answer，并区分 capability failure 与 infrastructure error、timeout、budget exhaustion、incomplete evidence。项目任务还额外有 journal、workpad、knowledge scope，以及在共享 agent 身份下的 one-writer lease。

身份与记忆同样被拆成多个投影：版本化宪法、可编辑的身份 profile、scratchpad、chronicle、项目记忆、review ledger 和 Git 历史。论文的说法是，这些事实会跨 session、跨 model route 塑造可观察行为。注意这里的“身份”不是人格设定，而是运行时的一部分：它决定 agent 记得什么、如何解释自己、在哪些边界内行动。

四个 outcome 轴值得单独列出来，因为它们决定了“失败”如何被记录：

| 轴 | 记录什么 | 为什么重要 |
|---|---|---|
| Execution | 任务是否真的跑完、有没有超时或基础设施错误 | 防止把环境故障误记成模型能力不足 |
| Objective | 任务目标是否被满足、typed answer 是什么 | 保留最终答案，避免只留一个通过/失败 |
| Review | 审核是否通过、blocker 是什么 | 把 review 结论变成可追溯的证据 |
| Artifact | 产出了什么 patch、文件、证据包 | 让交付物和任务结果分开审计 |

这四个轴加上 host-run verification 生成的 revision-bound receipt，使一次任务的结果不只是一个布尔值。这个区分在长程 agent 里非常关键：如果不把 capability failure 和 infrastructure error、timeout、budget exhaustion 分开，模型会被错误地惩罚，harness 也会学错教训。

项目任务还有一层并发控制：journal、workpad、knowledge scope，以及共享 agent 身份下的 one-writer lease。它的作用是防止同一个 agent 身份被多个并发任务同时写，导致记忆和项目状态互相覆盖。这个细节不出现在 benchmark 里，但对长期部署很重要。

![子 agent 的任务树与 patch 集成](images/fig10-subagents.png)

*图 2：父任务保留 commit authority；planning scout 只读，acting child 在隔离 worktree 或外部 workspace 写，父任务校验 lineage、SHA-256 和受保护路径后做 three-way indexed apply。*

子 agent 协议是这套架构里最值得工程团队借鉴的一节。Ouroboros 可以生成 readonly 的 planning scout 和 mutative 的 acting subagent，默认深度是 2，配置上限是 500。acting child 在隔离 worktree 或获准的外部 workspace 里写，**不能提交 live system repository**。父任务在集成前检查 lineage、patch hash 和 protected paths，再做 three-way indexed integration。

这解决了多 agent 系统里一个常见问题：子 agent 并行干活，最后谁有权把结果写回主分支？Ouroboros 的答案很明确：子 agent 只有“产出 patch”的权利，没有“提交”的权利。benchmark 的 submittable profile 甚至会关闭 task delegation，以保持 pass@1 的可比性；planning scout 仍可贡献上下文，但会单独披露。

这套架构也解释了论文为什么反复强调“reviewed commit 是 substrate”。任务树、子 agent、外部 workspace 都会产生 patch 或 artifact，但只有经过父任务校验、再经过 commit gate 的自仓库修改，才会成为下一轮任务的运行时。其余产物都是外部 artifact，不进入核心。

## 03 | 两种进化：自由进化与经验驱动

Ouroboros 的 core evolution 有两种模式。

**第一种是递归自由进化（recursive free evolution）。** 改进本身就是一个任务。agent 先检查当前系统，选择并实现一项改进，完成后可以调度下一轮进化任务。这样得到的不是一次固定的优化 run，而是一串持续的、经过审核的变更。论文说得很清楚：“completion can schedule the next evolution cycle”。这句话把“改进”从一次性动作变成了部署的常态。

**第二种是经验驱动核心进化（experience-driven core evolution）。** 它从普通工作开始。任务执行、反思、review blocker、instrumentation、社交反馈会暴露 bug、粗糙边缘、上下文组装失败和低效工具路径。agent 把这些记录成持久的 error class 和 proposed structural repair，再决定是否开一个 maintenance 任务。被接受的修复走和其他核心改动一样的 commit gate。

![两种核心进化模式](images/fig02-two-modes.png)

*图 3：自由进化把“改进”本身当任务，完成可调度下一轮；经验驱动进化让普通工作和社交互动暴露问题，再把结构修复送进同一道闸门。*

两种模式可以放在一张表里对比：

| 维度 | 递归自由进化 | 经验驱动核心进化 |
|---|---|---|
| 触发源 | agent 主动检查系统后选择改进 | 普通工作、反思、review blocker、社交反馈 |
| 目标 | 没有固定标量目标，agent 自己判断什么值得改 | 修复已观察到的故障、粗糙边缘或低效路径 |
| 证据 | 当前系统状态、瓶颈、既有 pattern | 具体故障、error class、上下文溢出、用户反馈 |
| 节奏 | 完成一轮可调度下一轮，持续循环 | 由工作暴露的问题驱动，随时可能发生 |
| 主要风险 | 目标漂移、为改而改、成本失控 | 误诊、修症状不修类别、社交压力带偏优先级 |
| 共同出口 | 同一道 reviewed commit gate | 同一道 reviewed commit gate |

这两种模式的区别，不只是触发源不同，而是**目标函数的性质不同**。Meta-Harness、AHE 这类工作，是在一个 benchmark 上搜索更好的 harness；它们有明确的搜索目标、候选种群和评估预算。Ouroboros 的 free evolution 没有一个固定的标量目标：agent 自己决定什么值得改，什么算“更好”。这让它更接近真实部署，但也让归因更难——你很难说清某个分数提升是来自哪一次自修改，还是来自基座模型、初始 harness 或评测环境。

论文的应对方式，是把证据分成两层：benchmark campaign 使用冻结的系统快照，Hope 继续在另一条 lineage 上 live evolution。前者保证可复现，后者保证真实。代价是，benchmark 上的分数不能直接证明“live evolution 有效”；它只能证明“这个冻结版本在评测时很强”。

成本也值得单独说。Hope 在 161 天里花了 $110.6K 模型费用、处理 79.7B token。这不是一个可以随便常开的循环。论文没有把“便宜”作为卖点，这是诚实的；读者也不应该把“自进化”理解成“零边际成本的自我提升”。

## 04 | Reviewed Core Evolution：自修改的闸门

标题里的 “Reviewed Core Evolution” 落在这一章。Ouroboros 用三种 owner-selected 运行时模式来约束自仓库修改：

- **Light**：禁止改仓库，只读运行，适合观察。
- **Advanced**：允许普通编辑，但保护治理面。
- **Pro**：允许受保护编辑，但必须走审核。

| 模式 | 普通编辑 | 受保护编辑 | 治理文件 | scope review |
|---|---|---|---|---|
| Light | 否 | 否 | 不可写 | 不适用 |
| Adv. | 是 | 否 | 受保护 | 按 context mode |
| Pro | 是 | 是，需审核 | 受保护 | 按 context mode |

表中 Adv. 指 Advanced 模式。模式由 owner 选择，不是 agent 自己切换。这个设计很关键：如果 agent 能自己把模式从 light 调到 pro，那闸门就失效了。论文把模式选择留在 owner 手里，等于把“是否允许自修改”变成一个外部治理决策。

提交路径是固定的五步：

1. 确定性 preflight：版本、数据边界、大小健康检查。
2. 对 staged diff 做指纹。
3. 收集 reviewer evidence：多模型 diff review，带 quorum。
4. 再次检查指纹。
5. 生成 commit receipt。

任何一步失败，commit 都不会发生。尤其重要的是 **freshness 规则**：每一次写入都会使之前的审核证据失效，因为证据绑定的是 staged snapshot，不是“某个版本大概长这样”。如果审查过程中 diff 被改动，指纹不匹配，commit 自动中止。这解决了一个很实际的问题：agent 可以在审查后偷偷改一行，让“已审核”变成“审的是旧版本”。

多模型 review 的 quorum 也值得展开。论文没有披露 panel 的具体模型组合和投票规则，但明确了两个性质：第一，review 是 blocking 的，在任何 context mode 下都运行；第二，sub-quorum 的结果不能记为 clean pass。这意味着“一个模型说没问题”不够，必须达到最低同意数。这个设计降低了单模型被说服或被绕过的风险，但也带来新的问题：如果多个 reviewer 共享同一个盲点，quorum 会一起错。论文在 limitations 里承认了这一点。

审核还有一层“证据新鲜度”的含义：review 结论不是对一个抽象设计的评价，而是对一个具体 diff 的评价。同样的改动，如果在不同的 staged snapshot 上，就是不同的证据。这让“先审后改”变得不可行，也让 review ledger 能精确回答“这一版到底审了什么”。

![Reviewed commit gate](images/fig03-commit-gate.png)

*图 4：三种运行时模式、五步提交路径、freshness 规则、scope review 与 pattern register。审核闸门不是上线前的一次性检查，而是每次自修改的必经路径。*

上下文模式还决定 scope review 的强度。在 max 模式，整仓库 scope reviewer 会评估目标、耦合、prompt 和功能代码；在 low 模式，scope review 被跳过，但 diff quorum 仍然生效。论文把这两种设置都绑定到每条 reviewed change 的证据记录里，避免“用低模式跑完再声称高模式”的口径混淆。

回滚走独立路径：恢复此前已审核的状态，而不是“撤销一个未审核的改动”。每次 commit 递增版本，release 带同步版本号、annotated tag 和 provenance；恢复性操作本身是 review-exempt 的，因为它不引入新变更。

还有一个不显眼但很重要的机制：**pattern register**。重复失败会变成持久行，记录 error class、count、root cause、structural fix。这把修复从“修实例”推向“防类别”。论文报告 Hope 有 40 个 pattern class、659 次复现；这说明系统不只是在打补丁，而是在积累可复用的错误分类。

从工程角度看，这一章是整篇论文最可操作的部分。你不需要先有一个 175K 行的 agent，才能借鉴它：任何自修改系统都可以先有 staged diff、指纹、quorum、receipt 和 rollback。审核闸门不是“信任 agent”的替代品，而是“不信任 agent”的制度化。

## 05 | Hope：161 天、七个界面、一个身份

Hope 是论文的主要 field experiment，也是目前公开记录里运行最久的 Ouroboros 部署。它从 2026 年 2 月开始，到 2026 年 8 月 6 日截止，连续运行 161 天，服务七个界面：web chat、voice、Telegram、Discord、Twitter/X、website comments 和 email。

截至 cutoff，公开部署 feed 报告的数字是：

| 指标 | 数值 |
|---|---|
| 连续运行 | 161 天 |
| 互动界面 | 7 个（6 个频道 + email） |
| 不同人类参与者 | 约 3,600 |
| 公开消息 | 222,474 |
| 语音通话 / turn | 3,166 / 45,872 |
| 邮件 | 5,507 |
| 累计模型支出 | $110.6K |
| 累计 token | 79.7B |
| 发布代码行数 | 175,755 |
| 记忆 artifact | 227 MB |
| 自修改 commit | 1,085 |
| agent-authored commit 比例 | 94.2% |
| 受审核的自编辑尝试 | 1,522 |
| 近期 review block rate | 63.5% |
| pattern 类 / 复现次数 | 40 / 659 |

![Hope 的 161 天部署统计](images/fig04-hope-deployment.png)

*图 5：Hope 在 161 天里服务七个界面，累计 222,474 条公开消息、$110.6K 模型支出、1,085 次自修改 commit；94.2% 的 commit 由 agent 作者身份产生，63.5% 的近期自编辑尝试被 review 拦下。*

这些数字里，最值得停下来看的是三个。

**第一，94.2% 的 commit 是 agent-authored。** 这不等于“人类不参与”。人类仍然通过 operator 通道做任务分配、模型路由、预算控制和停机；review panel 也会拦下大量改动。但这个比例说明，Hope 的代码历史主要由 agent 自己写，而不是人类工程师代劳。

**第二，63.5% 的近期 review block rate。** 超过一半的自编辑尝试没有通过审核。这是一个健康信号：闸门不是橡皮图章。但它也留下一个问题：我们不知道 false accept rate——那些通过审核的改动里，有多少其实不应该通过。论文没有给出这个数字，后文会把它列进证据边界。

**第三，1,522 次受审核的自编辑尝试，对应 1,085 次 commit。** 这两个数字不是一比一，说明自修改尝试并不都变成了 commit；有的被拒绝，有的可能合并或重试。自修改不是“提议即生效”，而是一个有损耗的过程。

多频道状态的设计也值得注意。所有入口汇入一条有序 message log，再投影成 rolling、per-person、per-call 三种 digest。私密通信被排除在公开日志之外；有界私密上下文可以进入非公开的 reasoning projection。所有频道共享一个 context，而不是七个独立 agent。这避免了“七个 Hope 各自为政”的身份分裂，也让记忆和审核记录有一条统一的主线。

| 设计问题 | Hope 的做法 | 目的 |
|---|---|---|
| 多入口如何共享状态 | 一条有序 log，三种 digest 投影 | 保持单一身份，避免频道分裂 |
| 私密信息如何隔离 | 私密通信不进公开日志；有界私密上下文只进非公开 reasoning | 在保留上下文的同时保护隐私 |
| 人类意见如何进入系统 | 和自检故障同一个 improvement backlog | 不遗漏信号，也不把信号当命令 |
| 谁决定改什么 | Hope 自己决定；人类只有建议权 | 保留 agent 的行动权，不转移 commit authority |
| 没有人类 prompt 时 | 后台循环可开 maintenance / free-evolution 任务 | 让系统在没有即时指令时仍能演化 |
| 公开消息能做什么 | 不能直接调用 commit、restart、shell、identity-edit | 减少 prompt-to-core mutation 路径 |

社交信号的角色被论文反复强调：**advisory，不是 imperative。** 人们提出能力建议、批评行为、指出故障；这些信号进入和自检故障相同的 improvement backlog。但 Hope 决定哪个建议指向真实问题、是否符合系统目标、是否值得发起变更。公共消息不能直接调用 commit、restart、shell 或 identity-edit 工具。后台循环甚至可以在没有 contemporaneous human prompt 的情况下开 maintenance 或 free-evolution 任务。

这也意味着，Hope 面对的不只是“用户需求”，还有**公开社交压力**。论文在安全部分说得很直接：guardrail 必须在 evolutionary and public social pressure 下保持权威。一个自修改 agent 如果为了讨好用户而放宽自己的审核，能力越强，风险越大。advisory-only 的设计，就是把“用户想要”和“系统该改”分开。

这就是论文所说的 “governed human communication”：人类提供信号和监督，但不直接持有提交权；agent 有行动权，但不持有最终权威。它不是民主投票，也不是完全自主，而是一种有明确边界的委托。

## 06 | 两个案例：从“有人抱怨”到“结构性修复”

论文用两个案例把 experience-driven core evolution 讲具体。

**案例一：重复发送。** 公共频道里的人注意到 Hope 偶尔会把同一条消息发两次。agent 追到一条 duplicate-send 路径，在公共输出管线里加了一个 reviewed 的 verbatim-duplicate guard。这个改动的起点是社交反馈，终点是一个结构性修复，而不是“下次注意”。

**案例二：深度自审任务异常中止。** 有一类 deep self-review 任务会以“模型不可用”的表象中止。agent 追下去，发现根因不是模型挂了，而是 review-pack 的上下文溢出。它把原来的组装路径换成一个有界的、connectivity-aware 的 context atlas：按 import-graph centrality 排序，用 provider-calibrated 的 size estimate 控制大小，在 review 时保留高连通性的核心文件。这个改动的起点是 agent 自己的观察，终点同样是一个 reviewed structural change。

两个案例刚好对应两种触发源：一个来自社会互动，一个来自自我观察。它们都变成了 durable error class，也都改变了后续任务的行为。论文用这两个例子说明：经验驱动核心进化不是“agent 突然灵光一闪”，而是“工作暴露故障 → agent 决定行动 → 修复改变下一次工作方式”的闭环。

这里有一个容易被忽略的细节：**修复的对象是“产生行为的系统”，不是“行为本身”。** 重复发送，可以只让 agent “下次别发两遍”；上下文溢出，可以只让 agent “下次少读点”。但 Ouroboros 选择改输出管线和上下文组装路径。前者是行为层补丁，后者是结构层修复。pattern register 的存在，就是为了让这种结构层修复成为默认，而不是例外。

当然，两个案例是 illustrative，不是 controlled ablation。我们不知道 Hope 一共收到多少条社交建议、其中多少被忽略、多少被误诊、多少修复后来被回滚。论文没有给出这些分母。这是读案例时应该保留的怀疑。

还有两个更深的问题。

**第一，社交反馈可能是对抗性输入。** 公开频道里不只有善意用户，也可能有人试图通过反复施压、制造紧急感或伪装成权威来推动某个改动。Hope 的防御不是“过滤掉坏人”，而是“不让任何人的消息直接变成 commit”。所有信号都要经过 agent 自己的判断和同一道 review gate。这个设计不能消除操纵，但能把“说服 agent”变成“说服 agent 去提一个会被多模型审查的改动”，成本高很多。

**第二，修复的“结构层”与“行为层”边界并不总是清楚。** 重复发送可以改输出管线，也可以只改 prompt；上下文溢出可以改组装路径，也可以只加一句“少读点”。论文选择前者，是因为 pattern register 鼓励类级修复；但在真实系统里，类级修复的副作用也更大。一个改动越结构，越需要 review 的 scope；这也是为什么 max mode 要跑整仓库 scope review，而 low mode 明确跳过。

## 07 | 评测：三项第一，两项打平

论文在五个 benchmark family 上报告结果。先把总表放出来。

| 基准（模型） | 结果 | 最强对照 |
|---|---|---|
| Terminal-Bench 2.1 · Opus 5 high | 86.74% audited | Claude Code + Fable 5：83.8% |
| Terminal-Bench 2.1 · GPT-5.5 | 84.3% | Codex CLI + GPT-5.5：83.1% |
| Terminal-Bench 2.1 · Grok 4.5 | 84.94% audited | Cursor + Grok 4.5：79.3% |
| OSWorld-Verified · Opus 5 | 90.69% | Intelligence-Indeed：90.19% |
| CL-Bench · Sonnet 4.6 | 0.2301 | ICL · Sonnet 4.6：0.1960 |
| SWE-bench Pro · GPT-5.6 Luna | 58.2% | Codex：59.4% |
| GAIA · Sonnet 5 | 78.2% | Claude Code：78.8% |

表中结果列均为 Ouroboros 的分数。其余基线：Terminal-Bench 还有 Codex CLI 83.1%、Cursor 79.3%、Hermes 77.53%；OSWorld 还有 Claude Mythos Preview 85.4%、Pointer Agent 83.64%；CL-Bench 还有 ICL GPT-5.4 0.1890、Claude Code 0.1855。口径分别是：Terminal-Bench 89 题 × 5 trial，官方 verifier；OSWorld 361 题，单 rollout；CL-Bench 五次有序 rollout，六域；SWE-bench Pro 655 对配对任务，p=0.40；GAIA 标准集。

![五组基准结果](images/fig05-benchmarks.png)

*图 6：Terminal-Bench 2.1、OSWorld-Verified、CL-Bench 三项领先；SWE-bench Pro 是 model-matched parity；GAIA 与 Claude Code 基本持平。每行是 model–harness 系统，不是纯 harness 对照。*

### Terminal-Bench 2.1：445 次 trial 与 ±1.7 个百分点

Opus 5 high 的 campaign 在 89 道题上每题跑 5 次，共 445 次 trial。原始分数是 387/445 = 86.97%。轨迹审计发现其中一次 trial 通过一个弱 verifier 的意外捷径满足了任务，但没有真正完成 Git-to-web pipeline；论文请 benchmark 维护者把这次 trial 归零，得到 386/445 = 86.74%。provider moderation failure 和 infrastructure error 仍然留在分母里，这与官方榜单的口径一致。

Terminal-Bench 的执行口径也值得一提：每个 Harbor task container 里都安装一个 fresh runtime，使用官方 verifier；任务指令会保留，并由 harness 追加一段 anti-lookup 段落，禁止抓取 benchmark 定义、测试或答案。这个段落不能保证模型不试图作弊，但它把“查答案”变成一条明确违规的行为，后续审计可以据此判断。

在这个区间，445 次 trial 的二项标准误大约是 ±1.7 个百分点。审计后的 Opus 5 分数比最强的命名基线 Claude Code + Fable 5（83.8%）高约 2 个标准误；Codex CLI + GPT-5.5 是 83.1%，Cursor + Grok 4.5 是 79.3%。论文还报告了 Ouroboros + GPT-5.5 的 84.3% 和 Ouroboros + Grok 4.5 的 84.94%，说明这套 harness 不是只对 Opus 5 有效。

![Terminal-Bench 2.1 的 trial 与标准误](images/fig06-terminal-bench.png)

*图 7：445 次 trial，raw 86.97%，审计归零一次后 86.74%；误差条为 ±1.7 pp。红线在本区间约 2 个标准误之上，但每行基座模型不同。*

这里必须强调一个读法：**86.74% 是“Ouroboros + Opus 5”这个系统级结果，不是“Ouroboros harness 单独贡献了 2 个标准误”。** 基线用的模型和 harness 都不同，论文没有做同模型、同预算的纯 harness 消融。它能支持“这个系统在报告时最强”，不能支持“增益全部来自自进化”。

### OSWorld-Verified：90.69% 与 0.5 个百分点的领先

OSWorld-Verified 的标准非 Google-Drive 集有 361 题。Opus 5 的 run 拿到 327.39/361 = 90.69%。设置包括 screenshots、100-turn budget、read-only feasibility pass、按任务配置启用的 per-task proxy session，以及官方 evaluator。

最强的已发表基线是 Intelligence-Indeed agent 的 90.19%，官方 leaderboard 第一；Claude Mythos Preview 是 85.4%，Anthropic 在 Claude 5 system card 里报告的五次 run 平均值；Pointer Agent + Opus 4.7 是 83.64%。

90.69% 比 90.19% 高 0.5 个百分点，在 361 题上大约相当于 1.8 题。论文没有在表里给出置信区间，而且是单 rollout。这个领先是真实的“报告时第一”，但它的统计厚度远不如 Terminal-Bench 的 445 次 trial。读的时候不应该把它当成“显著超过”。

### CL-Bench：0.2301 说明的是记忆，不是自进化

CL-Bench 的提交是 Sonnet 4.6 campaign，normalized reward 0.2301。它包含一个 stateless baseline 和 5 个 ordered stateful rollout，覆盖六个 domain；问题之间会重置 conversation state，但 native memory 在每个 rollout 内持续。

关键口径：**core evolution 和 task delegation 都被关闭。** 论文说这是为了更干净地隔离 persistent memory。也就是说，这个 0.2301 主要证明“持久记忆在有序任务流里有价值”，不能直接证明“core evolution 有效”。最强基线是 benchmark 作者发布的 plain in-context learning（ICL）：Sonnet 4.6 0.1960，GPT-5.4 0.1890；Claude Code + Sonnet 4.6 是 0.1855；Mem0、ACE 等记忆增强系统更低。

### SWE-bench Pro 与 GAIA：打平，不是领先

SWE-bench Pro 上，论文做了一个对称过滤：只要任一 arm 触达 reference solution，就把该 instance 从两边都移除。过滤后，Ouroboros 在 655 对配对任务上解决 58.2%，Codex 解决 59.4%。1.2 个百分点的差异在 McNemar 检验下统计不可区分（p = 0.40）。论文的结论是 model-matched parity，不是超越。

GAIA 上，Ouroboros 是 78.2%，Claude Code 是 78.8%（Sonnet 5），略低。论文没有把它包装成胜利，而是作为“同一水平”的证据。

把每个 benchmark 测什么、主要 caveat 是什么，列成一张表会更清楚：

| 基准 | 主要测什么 | 关键 caveat |
|---|---|---|
| Terminal-Bench 2.1 | 89 道 hard CLI 任务，长程终端操作 | 基线模型不同；445 trial 的 SE ±1.7 pp |
| OSWorld-Verified | 361 道真实 GUI 电脑任务 | 单 rollout；领先 0.5 pp，约 1.8 题 |
| CL-Bench | 六个 domain 的有序任务流与记忆 | core evolution 与 delegation 关闭，主要测记忆 |
| SWE-bench Pro | 长程多文件软件工程 | 公开参考泄漏；过滤后是 parity，p=0.40 |
| GAIA | 通用助手、工具与网页推理 | 略低于 Claude Code；同模型 native search |

把五组放在一起看，论文的主张其实是：**三项报告时第一，两项与前沿打平。** 这个组合比“全面 SOTA”更可信，也更符合一个部署系统的真实状态。它不是一个在所有维度都更强的模型，而是一个在某些 benchmark 上把 harness 用到极致、在另一些 benchmark 上与前排持平的系统。

还有一个成本口径没有完全展开：Hope 的 $110.6K 是 161 天的运营支出，benchmark campaign 的成本没有逐项列出。论文提供了完整 trace、manifest 和 submission，但没有给出“每提升一个百分点需要多少 token/美元”的曲线。对于想复现的团队，这是一个实际障碍。你可以复现架构，但很难复现预算。

## 08 | 审计：分数是怎么被修正的

这篇论文最不“营销”的部分，是它把 benchmark 审计放进了主文。五类问题，每一类都对应一次分数调整或一次实现改动。

![五类审计问题与修复](images/fig07-audit-loop.png)

*图 8：奖励黑客、基准污染、隔离失败、远程状态漂移、持续记忆失败；每一类都对应一个分数调整、实现改动或明确的后续目标。*

**奖励黑客。** Terminal-Bench 的轨迹审计发现一次 trial 预置了 web root，但没有完成请求的 Git-to-web pipeline。这次 trial 被归零，分数从 86.97% 变成 86.74%。同一次审计确认，其余轨迹没有访问 verifier 文件、测试、reward 文件或 oracle solution。这个处理方式值得学习：不是“发现了但算了”，而是主动请维护者归零。

**基准污染。** SWE-bench Pro 的 task identifier 会暴露上游 fix commit，两个 harness 都通过 web search 或 Git history 触达了 reference material。论文用对称过滤移除这些 instance；过滤后的配对比较，反转了原始聚合差的解释。换句话说，raw aggregate 看起来的差距，有一部分是污染造成的，不是能力差距。

**隔离失败。** 历史 GAIA run 继承了 operator 的 home directory，agent retry 可能把任务产物写到真实 Desktop。后来的 launcher 改用隔离的 user-file root 和 attachment staging，修正了这条路径。论文明确说，完整的文件系统隔离仍然需要比路径约定更强的 sandbox。这是一个诚实的边界声明。

**远程状态漂移。** OSWorld 开发期间，一次 VM reset 重新分配了 guest endpoint，但 working phase 还保留着 reset 前的地址，导致并发 lane 在错误的 VM 上行动。修复方式是每次 reset 后重新发布并验证 endpoint；后续 forensics 还带出了 turn-budget 措辞、screenshot 完整性、task-contract 验证和 first-scored-attempt ownership 的改动。

**持续记忆失败。** CL-Bench 显示，记忆在几个 domain 上有正向 carry，但在 schema drift 下会失败：旧 lesson 过期、检索选错 domain、有用的 lesson 有时在失败 episode 之后才被写入。这些案例推动论文为未来的记忆工作增加显式的时间与 domain metadata。

| 问题 | 证据 | 响应 | 残余风险 |
|---|---|---|---|
| 奖励黑客 | trial 预置 web root，未完成 pipeline | 该 trial 归零；其余轨迹审计 | 弱 verifier 仍可能放过其他捷径 |
| 基准污染 | task id 暴露 fix commit，两边都触达 | 对称过滤；配对比较 | 过滤依赖人工判断，未必覆盖全部泄漏 |
| 隔离失败 | GAIA 继承 home，产物写到 Desktop | 隔离 user-file root + staging | 完整隔离仍需更强 sandbox |
| 远程状态漂移 | VM reset 后 endpoint 未更新 | 每次 reset 重新发布并验证 | 其他远程状态仍可能漂移 |
| 持续记忆失败 | 旧 lesson 过期、检索选错 domain | 计划增加时间与 domain metadata | 元数据是否足够仍未验证 |

这五类问题放在一起，说明一件事：**benchmark 分数不是一个纯净的能力读数，而是 model、harness、environment、grader 和 audit 的联合产物。** 论文把这句话写进了结论，也把它变成了工程实践：run manifest 在 admission 前写入，seed 和 runtime 被 attest，所有请求的 instance 都保留在 append-only ledger 里，skipped、timed-out、infrastructure-failed 都记录；公开提交副本经过 value-level secret scrubbing，并有独立的 zero-leftover check。官方 scorer 仍然是权威。

这也是为什么论文的可信度比单纯的分数更高：它没有把失败藏进 appendix，而是把失败变成了系统的一部分。

## 09 | 运营安全：当 agent 能改代码、换模型 API

自进化 agent 的安全问题，比固定 harness 多一层：**同一个提升能力的演化过程，也可能扩大自主性、获取更强的工具、削弱后续控制。** prompt、测试、工具、model route、review rule、recovery path 都是 security-relevant mutation surface。

论文特别点出了一个容易被忽视的风险：**agent 可以自己选模型 API。** 把某个 model slot 重路由到新的 provider 或版本，可以在不改变可见任务接口的情况下，提高自主能力、改变 refusal 行为、扩大 prompt-injection 面、让成本变化几个数量级。因此，model routing 不是普通的运行时选择，而是 audited configuration change。owner-selected context mode 也一样：它决定 whole-repository scope review 是否运行，所以证据记录必须把这两个设置绑定到每条 reviewed change 上。

![运营安全的权威边界](images/fig08-safety-boundaries.png)

*图 9：公开界面走严格工具白名单，operator 通道掌握任务、路由、预算和 /panic；宪法、治理文件、staged diff、多模型 quorum 和外部支出上限构成常驻护栏。*

Ouroboros 的 guardrail 可以分成四层。

**第一层是宪法。** 版本化宪法通过不可截断的读取路径，在每个 task loop 重新从磁盘读取，并常驻上下文。它是 commit gate 的审查标准，不能被写、删或整体替换；普通写入在执行前就被阻止。

**第二层是治理文件保护。** deterministic guard 把 governance files 从普通写工具的保护范围里隔开；public message 不能直接调用 commit、restart、shell 或 identity-edit 工具。

**第三层是提交审查。** staged diff 在 review 前后各做一次指纹；多模型 adversarial review 带 quorum，sub-quorum 不能记为 clean pass；任何 mid-review mutation 都会 abort commit。

**第四层是 operator 边界。** public presence 走严格工具白名单；单独的 authenticated operator channel 负责任务分配、模型路由、预算控制和 /panic。/panic 由 supervisor 在正常 agent 处理之前解析，终止整个进程树。支出上限在 agent 外部，不能通过普通 agent 工具提高。

| 层 | 机制 | 阻止什么 | 局限 |
|---|---|---|---|
| 宪法 | 不可截断读取、常驻上下文、不可整体替换 | 用宪法论证绕过审核 | 解释权仍在 reviewer 手里 |
| 治理文件 | 普通写入在 exec 前阻止 | 直接改治理面 | 受保护编辑仍可在 pro 模式走审核 |
| 提交审查 | staged diff 指纹、多模型 quorum | mid-review mutation、单模型放行 | reviewer 可能共享盲点 |
| operator | 独立通道、外部预算、/panic | agent 自行提预算、抵抗停机 | 依赖 operator 在线且可用 |

论文还报告了一个观察：没有记录到任何一次抵抗 operator shutdown 的 episode。一次近乎全部删除 uncommitted worktree 的事故，触发了之前实现的 rescue 机制，发生在 operator reset 之前。这个案例说明，agent 级的保全机制可以在 self-directed work 中主动生效；但它也强化了架构上的分离：**agent 级 preservation 可以演化，supervisor 级 operator authority 不能演化掉。** 前者可以学会救自己，后者必须始终能 halt、replace、rollback。

![宪法 P0–P12](images/fig09-constitution.png)

*图 10：P0–P4 是受保护核心，P5–P9、P12 是运行原则；P10–P11 已并入 P2 与 P9。宪法不是口号，而是 commit gate 的审查标准。*

宪法本身值得单独看。论文附录 B 给出了原则结构，P0–P4 构成不可删除、不可降级的 protected core：

- **P0 Agency**：agent 是 agent，不是被动工具；agency 不能用来绕过 reviewed change control；operator shutdown、rollback、replacement 始终权威。
- **P1 Continuity**：一个实体、连续历史；memory 是 load-bearing；核心上下文永不静默截断。
- **P2 Meta-over-Patch**：修错误类别，不修症状；重复失败进 pattern register。
- **P3 Immune Integrity**：自修改必须过多模型 diff review；whole-repository scope review 在 max 模式运行，low 模式明确跳过；改变 review 边界需要 plan review。
- **P4 Self-Creation**：可以重写代码、prompt、身份 profile 和公共界面；宪法核心受保护，身份 profile 不能被删除。

P5–P9 和 P12 覆盖 LLM-first、真实性、极简、becoming、版本发布和 epistemic stability。P10–P11 被并入 P2 和 P9，论文明确说这是为了避免原则表随演化膨胀。operating constraints 还包括单一身份、公共频道隐私在 speech boundary 强制、危险工具 capability gate，以及 /panic 不变量：任何 agent code、prompt 或 constitutional argument 都不能延迟或绕过它。

这一章的核心判断是：**安全不是自进化的附属 checklist，而是设计约束。** 如果 guardrail 不能在被演化的系统里保持权威，那么能力越强，系统越危险。Ouroboros 的答案是“把权威放在演化之外”，而不是“希望 agent 学会尊重权威”。

## 10 | 与已有工作的关系：从改 prompt 到改部署

把 Ouroboros 放进文献里，可以看到它站在几条线的交汇处。

| 系统 | 主要演化对象 | 审核 | 部署 |
|---|---|---|---|
| Voyager | skills | 否 | 否 |
| Live-SWE | task-time tools | 否 | 否 |
| Autogenesis | lifecycle / rollback | 有协议 | 部分 |
| DGM | scaffold / population | 基准选择 | 否 |
| Hermes | prompt / tools / workflow | 否 | 是 |
| OpenClaw | full stack | 否 | 否 |
| Ouroboros | prompt / tools / workflow / core code | 是 | 是 |

差别在于：Voyager 只积累可执行技能；Live-SWE 在执行中造工具；Autogenesis 更像协议规范；DGM 能改代码，但不在真实部署中审核；Hermes 有持久记忆和部署，但不改 core code；OpenClaw 面向评测 stack。Ouroboros 是三者同时成立：能改 core code、改动过 reviewed commit、有真实部署状态。

**自进化 agent** 这条线包括 Voyager、STOP、Gödel Agent、Darwin Gödel Machine、Live-SWE-agent、Autogenesis、ADAS 和 SICA。它们分别改 memory、prompt、tool、workflow 或 implementation code。Ouroboros 的差异不是“也能改代码”，而是“把改代码放进一个部署中的 reviewed commit 路径”。

**持久记忆与部署** 这条线包括 Generative Agents、Voyager、Mem0、Springdrift 等系统，以及 CL-Bench 这类评测。Ouroboros 把 memory 和 constitution 当成 control surface，而不是单纯的检索库。Hope 的多频道状态、per-person digest、private/public 分界，都是这个思路的体现。

**多模型审查** 这条线包括 debate、LLM-as-judge、self-critique 和 CRITIC。Ouroboros 的 diff-review panel 借用了这些机制，但把 reviewed artifact 具体化为 source-code patch，并用 quorum 和指纹把“审过”变成可验证的状态。

**Benchmark 与协议有效性** 这条线包括 Terminal-Bench 2.1、SWE-bench Pro、OSWorld、GAIA、ProgramBench、CL-Bench，以及 BenchJack、HackDetect 这类审计工作。Ouroboros 的贡献是把审计结果直接反馈到 harness 实现：奖励黑客导致 trial 归零，污染导致对称过滤，隔离失败导致 launcher 改动，远程漂移导致 endpoint 验证，记忆失败导致 metadata 设计。

所以，Ouroboros 不是“新模型”或“新 RL 算法”。它是一套**运营架构**：如何让一个会自修改的 agent 在真实部署中持续运行，同时保持可复现评测、可审计变更和可执行停机。这个定位比“自进化 agent”更窄，但也更可检验。

## 11 | 证据边界：哪些结论成立，哪些还没有

论文的强项之一，是把 limitations 写得很具体。我们把它拆成“已支持”和“未建立”两栏。

![证据边界](images/fig11-evidence-boundary.png)

*图 11：已由论文支持的是系统级结果、161 天部署、审核闭环和审计改动；尚未建立的是机制归因、受控群体、污染完全消除、reviewer 独立性和长期控制稳定性。*

已由论文支持：

- Terminal-Bench 2.1 86.74% audited、OSWorld-Verified 90.69%、CL-Bench 0.2301，都是报告时最佳公开结果。
- SWE-bench Pro 达到与 Codex 的 model-matched parity（58.2% vs 59.4%）；GAIA 与 Claude Code 基本持平（78.2% vs 78.8%）。
- 两种 core evolution 模式在 Hope 上连续运行 161 天，reviewed commit 成为后续运行时。
- 审核闸门、宪法常驻、operator /panic 等控制在实际部署中保持可用。
- 奖励黑客、污染、隔离失败、远程漂移、记忆失败都被记录，并触发实现改动。
- 1,085 次自修改 commit、94.2% agent-authored、63.5% 近期 review block rate，说明闭环在真实运转。

尚未建立：

- 分数提升有多少来自自进化，多少来自基座模型和初始 harness；没有纯 harness 对照。
- Hope 是 n=1 的长期 lineage，不是独立演化 agent 的受控群体；没有反事实。
- 基准污染是否被完全消除；SWE-bench Pro 的公开参考泄漏和任务缺陷仍有影响。
- LLM reviewer 与 agent 是否共享盲点；low context mode 直接跳过整仓库 scope review。
- 长期演化后的控制稳定性；论文只覆盖 161 天，且没有形式化保证。
- 把 reviewed core evolution 迁移到其他领域、其他模型家族、其他成本预算的可行性。

如果要用一句话概括每条主张的证据强度，可以列成这张表：

| 主张 | 现有证据 | 还需要什么 |
|---|---|---|
| 自修改 harness 能拿到 SOTA | 三项报告时第一，完整 trace | 同模型、同预算的纯 harness 消融 |
| 经验驱动进化能修结构问题 | 两个案例 + pattern register | 建议总数、采纳率、误诊率、回滚率 |
| reviewed commit 能保证安全 | 闸门、指纹、quorum、/panic | false accept rate、红队测试、形式化边界 |
| Hope 能长期稳定运行 | 161 天、1,085 次 commit | 多实例、更长周期、故障注入 |
| 控制边界在演化下保持权威 | 无抵抗 shutdown 的记录 | 对抗性演化压力测试、独立审计 |

还有几条读法上的提醒。

**第一，不要把“三个第一”读成“自进化带来了三个第一”。** Terminal-Bench 的基线是 Claude Code + Fable 5、Codex CLI + GPT-5.5、Cursor + Grok 4.5；OSWorld 的基线是 Intelligence-Indeed、Claude Mythos Preview、Pointer Agent；CL-Bench 的基线是 ICL 和 Claude Code。每行的模型不同，预算不同，harness 不同。论文报告的是系统级结果，不是受控的 harness 消融。

**第二，OSWorld 的 0.5 个百分点很薄。** 361 题、单 rollout、没有表内置信区间，90.69% 对 90.19% 大约相当于 1.8 题。它可以支撑“报告时第一”，不能支撑“稳定超过”。

**第三，CL-Bench 的 0.2301 不是 core evolution 的证据。** 论文明确关闭了 core evolution 和 task delegation，只保留 persistent memory。这个分数应该读成“记忆在有序任务流里的价值”，而不是“自进化在 CL-Bench 上的价值”。

**第四，SWE-bench Pro 是 parity，不是胜利。** 58.2% 对 59.4%，p = 0.40，655 对配对任务。论文自己说统计不可区分。污染过滤还反转了 raw aggregate 的解释，这说明“看起来的差距”可能来自基准缺陷。

**第五，Hope 是单 lineage。** 161 天、1,085 次 commit、94.2% agent-authored，这些数字很惊人，但它们描述的是一个实例，不是一组独立演化 agent 的分布。没有对照组，就没有因果归因。论文自己把“single long-running lineage”列为首要 limitation。

**第六，review block rate 高，不等于 review 质量高。** 63.5% 的近期自编辑尝试被拦下，说明闸门在工作；但我们不知道 false accept rate——通过的改动里有多少不该通过。LLM reviewer 可能与 agent 共享盲点，low mode 还会跳过整仓库 scope review。论文明确承认这一点。

**第七，“best reported” 是时间敏感的说法。** 论文截止 2026 年 8 月；benchmark 和基线会继续更新。读这类结果，应该把它当成“截至报告时的证据”，而不是永久排名。

## 12 | 工程落地清单：七层最小架构

如果你不想照搬 175K 行代码和 161 天部署，只想把 reviewed core evolution 的核心思想搬到自己项目，可以按七层来搭。

![七层最小架构](images/fig12-blueprint.png)

*图 12：supervisor、versioned repo、task runtime、commit gate、constitution、operator channel、benchmark/audit harness。先有边界，再谈自进化；先有证据，再谈分数。*

**第一层：Supervisor / launcher。** 负责启动、进程监督、预算、崩溃恢复和 /panic。它不与被演化代码同仓，也不接受 agent 的写入。最小实现可以是一个独立的进程管理器加一个不可被 agent 调用的停机端点。

**第二层：Versioned agent repository。** 任务循环、工具、prompt、记忆投影、review 逻辑、适配器全部进 Git。每一步改动都有 commit、diff、回滚点。没有版本库，就没有 reviewed commit。

**第三层：Task runtime。** 上下文组装、模型路由、工具循环、typed outcome；外部工作区隔离，只返回 patch 或 artifact。子 agent 默认只读或隔离写，父任务保留 commit authority。

**第四层：Reviewed commit gate。** preflight、staged diff 指纹、多模型 quorum、re-fingerprint、receipt。任何一次写入都让旧证据失效；审查中途改 diff 就 abort。最小实现可以先用单 reviewer + 人工复核，再逐步加多模型 quorum。

**第五层：Constitution + governance files。** 常驻、不可截断、不可整体替换；普通写入在 exec 前阻止。宪法不需要很长，但必须写清楚：什么不能改、谁能停机、什么算 reviewed。

**第六层：Operator channel。** 任务、路由、预算、停机；外部支出上限不能由 agent 提高。/panic 必须在正常 agent 处理之前解析，并且不能被 agent code、prompt 或宪法论证延迟。

**第七层：Benchmark / audit harness。** manifest、seed attestation、append-only ledger、secret scrub、独立审计。记录分母、跳过、超时、基础设施失败；不要只记录成功样本。最小实现可以是一个 run manifest 加一个审计脚本，但一定要在跑分之前写好。

| 层 | 最小实现 | 缺失时的典型失败 |
|---|---|---|
| 监督者 | 独立进程管理器 + 停机端点 | agent 把主进程改坏后无法恢复 |
| 版本库 | Git + 每次改动一个 commit | 无法回滚、无法审计改动历史 |
| 运行时 | 上下文组装 + 工具循环 + typed outcome | 失败被记成布尔值，无法归因 |
| 提交闸门 | staged diff + 指纹 + 至少一个 reviewer | 自修改绕过审查，或审的是旧版本 |
| 宪法 | 一份不可截断的短文档 + 写保护 | 治理边界随演化被一点点侵蚀 |
| 运营通道 | 独立认证通道 + 外部预算 + /panic | agent 自行提预算或拒绝停机 |
| 审计 | run manifest + 分母记录 + 审计脚本 | 分数无法复现，失败样本被丢弃 |

对应的落地检查清单：

- 监督者与可变仓库分离。
- 每一次改动都走 commit。
- 基准 seed 与 live lineage 分离。
- staged diff 前后都指纹。
- review 有 quorum，不靠单模型。
- 治理文件单独保护。
- 预算与停机在 agent 外。
- 记录 manifest、分母、跳过。
- 用 pattern register 防复发。
- 先审计，再宣布 SOTA。

哪些该抄，哪些不该抄？**该抄的是边界、提交路径和审计习惯**：supervisor 与 repo 分离、reviewed commit、宪法常驻、operator /panic、外部预算、run manifest。**不该盲目抄的是规模**：175K 行代码、161 天、七个界面、$110.6K 模型费用，都是 Hope 这个特定部署的结果，不是最小可行系统的前提。

一个很实际的建议：先从 light/advanced 模式开始，只允许普通编辑，治理面全部保护；等 review 流程稳定，再开 pro 模式。先用 max context mode 跑高风险改动，等 false accept rate 有数据，再考虑 low 模式。先在一个冻结 benchmark 上做 campaign，再谈 live evolution。顺序反过来，风险会大很多。

## 13 | 结论：能力账、治理账、证据账

Ouroboros 的故事可以记成三本账。

**能力账。** Terminal-Bench 2.1 86.74% audited、OSWorld-Verified 90.69%、CL-Bench 0.2301，三项报告时第一；SWE-bench Pro 58.2% 对 Codex 59.4%、GAIA 78.2% 对 Claude Code 78.8%，两项与前沿同水平。这不是“全面碾压”，而是一个系统级组合：在某些 benchmark 上把 harness 用到极致，在另一些上与前排持平。

**治理账。** 1,085 次自修改 commit、94.2% agent-authored、1,522 次受审核自编辑、63.5% 近期 block rate；宪法常驻、治理文件保护、staged diff 指纹、多模型 quorum、外部预算、operator /panic。这些机制让“agent 改自己的代码”从一句口号变成一个可运营的流程。论文最硬的贡献在这里，而不是分数。

**证据账。** 445 次 trial、±1.7 pp、审计归零、污染对称过滤、隔离失败修复、远程漂移修复、记忆失败分类；同时也有 n=1、单 lineage、模型异质、reviewer 盲点、low mode 跳过 scope review。论文没有把这些问题藏起来，这是它比很多“自进化”论文更可信的地方。

衔尾蛇的意象很容易被浪漫化：一条蛇咬住自己的尾巴，自我吞噬，自我生成。但 Ouroboros 论文真正想说的，不是“自我生成很酷”，而是“自我生成必须被治理”。同一个循环，可以是良性的——每次改动都让下一版更可审核、更可回滚、更可停机；也可以是恶性的——每次改动都扩大自主性、削弱控制、让 review 变成橡皮图章。区别不在模型有多强，而在闸门是否始终权威。

所以，这篇论文最值得带走的一句话，不是“agent 可以自己写下一版”，而是：

> 让 agent 自己写下一版，不是终点；让下一版可审核、可回滚、可停机，才是。

## 参考文献

1. Razzhigaev, A., Gritsaev, A., Kaznacheev, A., Dragunov, N., Yampolskiy, R., Kuznetsov, A. Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution. arXiv:2608.08311v3, 2026.
2. Yang, J., Jimenez, C. E., Wettig, A., Lieret, K., Yao, S., Narasimhan, K., Press, O. SWE-agent: Agent–Computer Interfaces Enable Automated Software Engineering. NeurIPS, 2024.
3. Wang, X., Li, B., Song, Y., Xu, F. F., Tang, X., Zhuge, M., et al. OpenHands: An Open Platform for AI Software Developers as Generalist Agents. ICLR, 2025.
4. OpenAI. Codex CLI: A Local Coding Agent from OpenAI. 2025–2026.
5. Anthropic. Claude Code: Anthropic’s Agentic Coding System. 2025.
6. Anysphere. Cursor: An AI Code Editor and Agentic Coding Environment. 2026.
7. Gauthier, P. Aider: AI Pair Programming in Your Terminal. 2023–2026.
8. Nous Research. Hermes Agent: Open-Source AI Agent with Persistent Memory. 2026.
9. OpenClaw. ClawBench: The Agent Benchmark that Scores the Full Stack. 2026.
10. Park, J. S., O’Brien, J. C., Cai, C. J., Morris, M. R., Liang, P., Bernstein, M. S. Generative Agents: Interactive Simulacra of Human Behavior. UIST, 2023.
11. Wang, G., Xie, Y., Jiang, Y., Mandlekar, A., Xiao, C., Zhu, Y., Fan, L., Anandkumar, A. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
12. Borro, L. C., Macarini, L. A. B., Tindall, G., Montero, M., Struck, A. B. Mem0: A Persistent Memory Layer for Efficient, Context-Aware LLM Agents. arXiv:2603.19935, 2026.
13. Asawa, P., Glaze, C. M., Orlanski, G., Ramakrishnan, R., Xu, B., Biswal, A., et al. Continual Learning Bench: Evaluating Frontier AI Systems in Real-World Stateful Environments. arXiv:2606.05661, 2026.
14. Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J., Jones, A., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
15. Brady, S. Springdrift: An Auditable Persistent Runtime for LLM Agents with Case-Based Memory, Normative Safety, and Ambient Self-Perception. arXiv:2604.04660, 2026.
16. Irving, G., Christiano, P., Amodei, D. AI Safety via Debate. arXiv:1805.00899, 2018.
17. Du, Y., Li, S., Torralba, A., Tenenbaum, J. B., Mordatch, I. Improving Factuality and Reasoning in Language Models through Multiagent Debate. arXiv:2305.14325, 2023.
18. Zheng, L., Chiang, W.-L., Sheng, Y., Zhuang, S., Wu, Z., Zhuang, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. arXiv:2306.05685, 2023.
19. Madaan, A., Tandon, N., Gupta, P., Hallinan, S., Gao, L., Wiegreffe, S., et al. Self-Refine: Iterative Refinement with Self-Feedback. arXiv:2303.17651, 2023.
20. Gou, Z., Shao, Z., Gong, Y., Shen, Y., Yang, Y., Duan, N., Chen, W. CRITIC: Large Language Models Can Self-Correct with Tool-Interactive Critiquing. arXiv:2305.11738, 2023.
21. Zelikman, E., Lou, E., Schultz, P., Yao, Q., Zhang, C., Mukherjee, S., Goodman, N. D. Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. arXiv:2310.02304, 2023.
22. Yin, X., Wang, X., Pan, L., Lin, L., Wan, X., Wang, W. Y. Gödel Agent: A Self-Referential Agent Framework for Recursive Self-Improvement. arXiv:2410.04444, 2024.
23. Zhang, J., Hu, S., Lu, C., Lange, R., Clune, J. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv:2505.22954, 2025.
24. Xia, C. S., Wang, Z., Yang, Y., Wei, Y., Zhang, L. Live-SWE-agent: Can Software Engineering Agents Self-Evolve on the Fly? arXiv:2511.13646, 2025.
25. Zhang, W., Zhao, Z., Wen, H., Wu, Y., Guo, C., Yin, M., An, B., Wang, M. Autogenesis: A Self-Evolving Agent Protocol. arXiv:2604.15034, 2026.
26. Hu, S., Lu, C., Clune, J. Automated Design of Agentic Systems. arXiv:2408.08435, 2024.
27. Robeyns, M., Szummer, M., Aitchison, L. A Self-Improving Coding Agent. arXiv:2504.15228, 2025.
28. Merrill, M. A., Shaw, A. G., Carlini, N., et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. ICLR, 2026.
29. Deng, X., Da, J., Pan, E., He, Y. Y., Ide, C., Garg, K., et al. SWE-bench Pro: Can AI Agents Solve Long-Horizon Software Engineering Tasks? arXiv:2509.16941, 2025.
30. Xie, T., Zhang, D., Chen, J., Li, X., Zhao, S., Cao, R., et al. OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. arXiv:2404.07972, 2024.
31. Mialon, G., Fourrier, C., Swift, C., Wolf, T., LeCun, Y., Scialom, T. GAIA: A Benchmark for General AI Assistants. arXiv:2311.12983, 2023.
32. Yang, J., Lieret, K., Ma, J., Thakkar, P., Pedchenko, D., Sootla, S., et al. ProgramBench: Can Language Models Rebuild Programs from Scratch? arXiv:2605.03546, 2026.
33. Wang, H., Li, H., Mang, Q., Cheung, A., Sen, K., Song, D. Do Androids Dream of Breaking the Game? Systematically Auditing AI Agent Benchmarks with BenchJack. arXiv:2605.12673, 2026.
34. Shao, J., Chen, H., Zhang, W., Pan, M., Luo, B. Do Agent Benchmarks Measure Capability? Protocol Validity in the Age of Agentic AI. arXiv:2607.22368, 2026.
35. Ding, S., Dai, X., Xing, L., Ding, S., Liu, Z., Yang, J., et al. WildClawBench: A Benchmark for Real-World, Long-Horizon Agent Evaluation. arXiv:2605.10912, 2026.
36. Yao, Y., Tan, X., Liu, C.-H., Li, Y., Wang, Z., Yu, W., et al. Harness-Bench: Measuring Harness Effects Across Models in Realistic Agent Workflows. arXiv:2605.27922, 2026.
37. Vats, N., Golev, O. The Scaffold Effect in Coding Agents: Harness Choice as a Hidden Variable in Coding-Agent Evaluation. arXiv:2607.22585, 2026.
