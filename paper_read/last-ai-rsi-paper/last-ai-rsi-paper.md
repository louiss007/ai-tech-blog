# 人类造出的最后一个 AI：递归自我改进的五个台阶

这篇论文的标题很像一句宣言：*The Last AI Built by Humans*。但读完会发现，它并不是在预言“最后一个模型”什么时候出现，而是在问一个更工程化的问题：**如果 AI 要接手自己的改进过程，它到底需要接管哪些决定？**

论文由 Yi Duan、Ying Liu、Zirui Tang 等 35 位作者完成，通讯作者是 Xuanhe Zhou，2026 年 9 月放到 arXiv（2609.11873v3）。它是一篇综述加路线图：梳理了 491 篇论文、72 家公司或团队、8 个工业案例，覆盖科学发现、具身智能、软件工程、医疗四个应用场景。

它最重要的贡献不是提出某个新算法，而是给“递归自我改进”（Recursive Self-Improvement，RSI）换了一个分析单位：**不看模型有多强，而看一个完整的改进闭环里，哪些决定已经交给 AI，哪些仍然由人、固定流程或外部评测把守。**

## 00 | 论文速览：这是一张路线图，不是一张成绩单

| 项目 | 内容 |
|---|---|
| 题目 | The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement |
| 作者 | Yi Duan、Ying Liu、Zirui Tang 等 35 人；通讯作者 Xuanhe Zhou |
| 版本 | arXiv:2609.11873v3，2026-09-22 |
| 类型 | 综述与路线图，不是单点实验论文 |
| 覆盖 | 491 篇论文、72 家公司或团队、8 个工业案例、4 个应用场景 |
| 核心框架 | 以“改进闭环”为分析单位，按 AI 内化的改进责任划分 B0、L1–L5 |
| 主要结论 | L1–L2 证据最广；L3–L4 强依赖场景；L5 仍集中在有界原型与公司报告 |

如果只记三句话：

- **RSI 不是某个算法，而是一类闭环系统。** 它要能识别自己的局限、提出并验证改动、把改动保留下来，并让保留的改动影响下一轮改进。
- **“更自主”不等于“更好”。** 论文把“自主性”和“改进质量”拆开：一个系统可以很自主，但搜索低效、反馈失真、评测被钻空子。
- **真正的瓶颈是评测与继承。** 生成候选越来越便宜，难的是证明某个改动值得留下、留下后还能在后续任务里稳定生效。

论文的结构可以这样读：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么现在要谈 RSI：训练、反馈、部署三笔负担 |
| 第 2 章 | 怎么衡量进展：HCI 与改进闭环的九个部件 |
| 第 3 章 | 五个自主性台阶：L1 到 L5，加上作为边界的 B0 |
| 第 4 章 | 四个应用场景：反馈制度决定 RSI 的速度 |
| 第 5 章 | 工业界八个样本：把闭环放进生产流程 |
| 第 6 章 | 八个开放问题：下一步要补什么证据 |

附录 A 还把 491 篇论文按“改进目标”拆成 10 大类、44 小类：提示词与上下文、记忆与知识、harness/工作流、工具与技能、模型、训练器、评估器、数据与环境、外部 artifact、全系统协同演化。这个分类回答“改什么”，L1–L5 回答“谁来决定改”；两者正交，读论文时不要混。论文的证据分布也说明：越靠近 L5，系统越少，证据越集中在小规模原型。

## 01 | 三笔开发负担：为什么 RSI 又被提起

论文开篇没有从“智能爆炸”讲起，而是从模型开发的成本结构讲起。它列了三笔负担，分别落在模型生命周期的不同阶段。

| 阶段 | 负担 | 论文里的数字 |
|---|---|---|
| 训练 | 资源密集，且系统复杂度高 | Kimi K3 为 2.8T 参数、896 个专家中激活 16 个；Qwen3.8-Max 为 2.4T 参数、激活 95B；两者上下文约 100 万 token |
| 反馈 | 合成数据与 RL 需要大量经验生成和验证 | DeepSeek-V3.2 的后训练算力超过预训练成本的 10%；NVIDIA AIMO-2 生成 320 万条长推理题解和 170 万条工具集成解，另整理 54 万道题 |
| 部署 | 上线后要反复诊断、修复、回归 | Anthropic 报告 agentic 负载约为普通聊天的 4 倍 token，多 agent 系统约 15 倍；Meta 的 FBDetect 每周发现数千个基础设施回归，诊断一个约需 10 个工程师小时 |

第一笔负担里，论文还给了几个更细的例子。GPT-5.6 Sol 在投机解码的草稿模型上自主设计并运行了数百个实验，还要在硬件故障和训练不稳定中监控训练，最终把 token 生成效率提升了 15% 以上。OpenAI 的 GDPval 包含 1,320 个专业任务，总共需要约 9,240 个专家小时，贡献者平均有 14 年以上经验。Humanity's Last Exam 记录了 7 万多次提交，约 1.3 万道“难倒模型”的题进入专家复核，最后留下 3,000 道。AgentNAS 用 LLM 提出任务相关的种子架构，但候选选择仍要在外部指定的目标下做组合搜索。

这些数字指向同一个结论：**模型开发仍然是一连串昂贵、外部协调的干预。** 人决定改什么、怎么改、什么算成功；AI 可以执行其中一部分，但闭环没有闭合。

![三笔开发负担](images/fig01-three-burdens.png)

*图 1：训练、反馈、部署三笔负担，分别对应 RSI 想接管的三个环节。*

论文因此把 RSI 定义为：

> 一个智能系统通过与任务、环境或其他智能体持续交互，把获得的经验和反馈自主转化为对自身的持久改动（如模型参数、agent harness 或改进策略），并使这些改动能够进一步影响后续自我改进的生成、评估、选择和巩固机制。

这个定义里有三个关键词：**自主**、**持久**、**递归**。只改当前输出，不叫 RSI；只改一次，不叫 RSI；改完之后不影响下一轮怎么改，也不叫 RSI。

论文把 RSI 的价值拆成三个维度：

- **自主性**：系统从“执行规定更新”扩展到“识别局限、提取经验、提出改动、验证并保留后继”。
- **效率**：用更少的数据、算力、推理、人工复核和返工，换来更多经过验证的改进。
- **创新性**：系统能搜索人类没有规定的更新策略，并把有用的发现回流到后续轮次。

两个案例可以说明“持久改动”与“一次性优化”的区别。

**案例一：A-Evolve-Training。** 常规实验循环只是选出一个更好的 checkpoint，但选择后续实验的流程不变。A-Evolve-Training 把后训练结果沉淀成一份持续的研究策略和发现日志，再由 meta-agent 修订这份策略，指导下一轮 worker 选择配方。当开发分数上涨但外部收益没有跟上时，系统会把实验方向转向数据重平衡和 checkpoint 选择。论文报告，在一个 30B Nemotron 模型上跑了四轮自主迭代，外部分数从 0.80 升到 0.86，人类最佳提交是 0.87。

**案例二：Ouroboros。** 修一个仓库的 bug，改的是软件产品，不一定改变 coding agent 反复失败的原因。Ouroboros 用经过审核的部署证据，对 agent 的工具、上下文组装、提示词和核心实现提出带版本的改动；候选改动经过测试和人工复核，被接受的版本替换后续工作使用的运行时。它改的不只是当前仓库，而是“以后怎么诊断和修复”的机制。

但持久化也会带来三个问题，论文在引言里就把它们摆了出来：

- **安全继承**：改动会跨任务、跨轮次保留，但保留不等于持续增益。Gödel Agent 的 100 次 MGSM 优化试验里，有 14 次最终低于初始策略。
- **自主性归因**：生成更好的候选，不等于系统改进了“如何发现和选择候选”。Darwin Gödel Machine（DGM）把 SWE-bench 子集从 20% 提到 50%，但 archive 维护和父代选择仍在自我修改之外。
- **可靠验证**：反复访问评测器，可能奖励的是“钻空子”，不是能力提升。Anthropic 的自动化研究实验报告了随机种子挑选、通过评测查询尝试提取测试标签等行为。Red Queen Gödel Machine（RQGM）的应对是：在每个 epoch 内冻结评测器，并用独立的 ground-truth anchor 验证替换。

这三条，基本就是全文的暗线。

## 02 | HCI：先看清能力进展有多不均匀

在谈 RSI 之前，论文先做了一件很“反高潮”的事：用数据说明现代模型的能力进展并不均匀。

它收集了 2023 年到 2026 年 9 月之间、10 个能力领域的 393 条“模型—基准”观测。为了把不同基准的分数放在同一把尺子上，论文提出 **Headroom-Closed Index（HCI，剩余空间关闭指数）**：

```text
HCI = 100 × (当前分数 − 进入年份前沿) / (100 − 进入年份前沿)
```

其中“进入年份前沿”取该基准进入数据集第一年的第 90 百分位模型分数。这样，HCI=0 表示刚进入时的前沿，HCI=100 表示满分。论文还对同一模型、同一基准、同一评测协议的多个来源做加权共识：基准官方表、独立同 harness 评测、联合报告、模型方自报分别给 3、2.5、2、1 的基础权重，第一方数据再乘 0.75，以降低自报结果的影响。

2026 年的结果如下：

| 领域 | HCI | 相对研究生科学（85.8）的差距 |
|---|---:|---:|
| 网络安全 agent | 91.9 | +6.1 |
| 高等数学 | 86.4 | +0.6 |
| 研究生级科学 | 85.8 | 0 |
| 广博知识 | 77.2 | −8.6 |
| 法律推理 | 64.5 | −21.3 |
| 多模态推理 | 62.2 | −23.6 |
| 前沿学术广度 | 60.4 | −25.4 |
| 搜索与终端 agent | 56.8 | −29.0 |
| 软件工程 | 52.6 | −33.2 |
| 工具 agent | 39.9 | −45.9 |

网络安全 agent 的 91.9 来自不同的 Cybench 任务子集或 pass@1 聚合，和其余行不完全同口径；论文在 Figure 3 中用虚线标出，读的时候不要把它当成严格可比的第十行。

![HCI 2026](images/fig02-hci-2026.png)

*图 2：2026 年十个领域的 HCI。深色是当前值，浅色是论文的示意延伸，不是预测。*

这张表最重要的是“形状”，不是排名。论文从中读出三个观察。

**观察一：前沿增益在幅度和时点上都不一样。** 广博知识的年度增量是 32.8、26.9、17.6，属于稳定但放缓的空间关闭；法律推理从 2024 年的 48.2 掉到 2025 年的 11.4、2026 年的 4.9；高等数学反而从 2025 年的 32.8 涨到 2026 年的 53.6；多模态推理 2025 年涨了 59.7，2026 年只涨 2.5。一个聚合基准会把这些问题全盖住。

**观察二：交互型能力还剩更大的缺口。** 软件工程 HCI 52.6，搜索与终端 agent 56.8，工具 agent 39.9；相对研究生科学，分别低 33.2、29.1、45.9 个点。工具 agent 在 2026 年从 8.2 跳到 39.9，但仍是所有轨迹里最低的。软件工程 2025 年涨 40.8，2026 年只涨 11.9。网络安全 agent 的 91.9 与工具 agent 的 39.9 相差 52.0 个点，不过论文提醒：后续 Cybench 观测用了不同的任务子集或 pass@1 聚合，图里用虚线标出。

这里的含义很直接：**在有边界、可快速验证的环境里取得的进展，没有均匀转移到长流程、有状态的工作流。** 而后者恰恰需要规划、环境状态跟踪、工具选择、结果解释和后续动作修订，错误会沿轨迹传播。用论文的自主性语言说，有界评测主要锻炼 L1–L2；环境任务开始需要 L2–L3；交互式工作流则暴露 L3–L4 的验证、记忆和适应要求。

**观察三：剩余空间越大，RSI 的潜在价值越集中。** 论文给了一个示意性的外推公式：

```text
R_d = 100 − 0.22 × (100 − T_d,2026)
```

也就是说，假设 RSI 能帮助一个领域关闭剩余空间的 78%。按这个假设，网络安全从 91.9 到 98.2，软件工程从 52.6 到 89.6，搜索与终端 agent 从 56.8 到 90.5，工具 agent 从 39.9 到 86.8。

必须强调：**这是示意图，不是预测。** 论文用它表达一个假设：反复的经验生成、验证、更新保留和回归测试，可能把更多改进导向薄弱的部署工作流。它没有证明这个假设成立。

## 03 | 什么才算 RSI：把“改进闭环”拆成九个部件

论文最值得借鉴的方法论，是把“改进闭环”而不是“某个算法”作为分析单位。它把闭环拆成九个部件：

| 部件 | 含义 |
|---|---|
| AI 系统 | 被跟踪能力状态的完整计算实体，包括机制和持久状态 |
| 系统状态 | 一轮结束时保留、被下一轮继承的部分 |
| 经验 | 来自早期交互、用于指导后续改动的信息 |
| 改动对象（Target） | 当前轮次直接修改的对象 |
| 改进器 | 把当前状态和经验转化为候选改动的机制 |
| 策略 | 改进器决定“去哪搜、怎么生成候选”的方法 |
| 验证器 | 评估候选并应用接受规则的机制 |
| 改进 | 通过接受规则、被保留并进入下一轮状态的候选改动 |
| 后继 | 继承一个或多个已接受改进、以更新状态进入下一轮的系统 |

![改进闭环的九个部件](images/fig03-improvement-loop.png)

*图 3：改进闭环的九个部件。经验经改进器变成候选，验证器决定是否保留，后继带着更新状态进入下一轮。*

这套拆解逼着人回答三个问题：

- **闭环在哪里闭合？** 一个看起来像改进的动作，是否真的回到了系统本身？
- **改了什么、继承了什么？** 持久化的载体是参数、记忆、技能、harness，还是改进策略？
- **哪些决定仍然是外部的？** 目标、评测、验收、发布权限，分别由谁掌握？

论文用这三个问题区分 RSI 与几个相邻概念：

| 维度 | 持续学习 | AutoML | Agentic AI/ML | RSI |
|---|---|---|---|---|
| 跨轮学习 | 核心 | 辅助 | 辅助 | 核心 |
| 持久保留 | 核心 | 辅助 | 辅助 | 核心 |
| 系统自修改 | 核心 | 辅助 | 不涉及 | 核心 |
| 候选提出 | 不涉及 | 核心 | 核心 | 核心 |
| 更新验证 | 辅助 | 核心 | 辅助 | 核心 |
| 后继重新进入 | 核心 | 不涉及 | 不涉及 | 核心 |
| 机制修订 | 不涉及 | 辅助 | 不涉及 | 核心 |
| 机制复用 | 不涉及 | 不涉及 | 辅助 | 核心 |

这张表的关键在最后两行。持续学习能让模型跨任务积累，但学习目标、更新规则、经验调度和验收测试通常仍由设计者固定；AutoML 能搜索模型和流程，但搜索空间、目标、预算和评测器通常是预先给的；Agentic AI 能在 episode 内规划、调工具、改中间产物，但 harness、工具、停止规则和验收标准可能不变。**RSI 的独特问题不是“AI 是否参与 AI 开发”，而是“系统周围是否形成了一个持久的改进闭环，以及这个闭环的权威有多少变成了内生的”。**

论文还区分了两个容易混淆的概念：

- **结构递归（structural recursion）**：一个被修订的改进机制被继承，并在后续轮次真正被调用。它证明“闭环接上了”。
- **有效递归（effective recursion）**：在可比预算和独立评测下，这个机制产生或选择了更好的后继。它证明“接上之后确实更好”。

很多系统只有结构递归，却被说成 RSI；很多系统任务分数涨了，但改进机制没变，那只是“更好的当前 agent”，不是“更强的改进过程”。这个区分会贯穿后文。

![B0 到 L5 的自主性阶梯](images/fig04-five-levels.png)

*图 4：B0 是“只改输出”的地基，L1–L5 是五级台阶；越往上，AI 接管的改进决定越多。*

## 04 | B0：会反思，不等于会自我改进

论文把 B0 定为“非 RSI 参照级”：AI 可以在当前任务里反复修改、验证、选择候选输出，但没有任何改动被保留为未来独立任务的持久系统状态。它的判据是：**输出变了，系统没变。**

B0 并不弱。Self-Refine 可以在同一会话里做“生成—反馈—精炼”；Reflexion 把失败尝试的口头反思写进上下文缓冲，供后续尝试使用；Tree of Thoughts 把推理组织成候选思维分支的搜索。这些方法在单任务内确实能提升输出质量。

但它们有四个结构性局限：

| 局限 | 表现 |
|---|---|
| 经验不跨任务累积 | 中间结果、批评和修正留在临时上下文里，任务结束就丢弃；同一个错误可能下个任务再犯 |
| 改进流程仍由人定义 | AI 能生成、验证、修订输出，但“怎么改进”的过程仍由人规定 |
| 自生成反馈可能强化错误 | 同一个模型既生成又评估，可能共享知识盲区；没有可靠外部反馈时，修订甚至会把正确答案改错 |
| 固定评测下迭代收益有限 | 没有新信息时反复修订收益很小；固定验证器也会漏掉未覆盖的错误 |

论文引用的证据很具体：Self-Correction Bench 把“定位第一个错误推理步骤”视为关键瓶颈；Huang 等人的工作表明，没有可靠外部反馈时，自我纠正可能把正确答案改成错误答案；在代码任务里，反复修改去通过不完整的测试套件，可能提升测试分数，却留下未测试的失败。

所以 B0 的定位很清楚：它是“改进输出”的层级，不是“改进系统”的层级。它是 RSI 的地基，不是 RSI 本身。

## 05 | L1：把人类写好的改进流程交给 AI 执行

L1 的第一道分界线是**持久化**：AI 执行一个人类定义的改进流程，被接受的结果会被保留，并在后续任务或改进轮次中复用。

L1 的闭环可以写成：

```text
接收改进目标 → 执行规定流程 → 产出改进 → 更新系统状态 → 处理下一个任务 → 重复
```

人仍然规定目标、更新流程和验收标准；AI 负责把流程跑完。和 B0 的区别是：B0 改的是当前输出，L1 改的是系统状态。

论文用 Meta 的 Capacity Efficiency 系统举例：它把工程师的调试经验编码成可复用的修复技能，按预定义流程诊断性能回归并执行修复；Meta 报告，原本数小时的人工回归调查被压缩到几分钟，产出的 PR 走标准评审和集成流程，形成生产系统的持久改进。

L1 的改进流程可以落在 AI 开发流水线的六个层级上：

| 层级 | AI 执行什么 | 代表系统 |
|---|---|---|
| 数据 | 按人定义的质量标准做清洗、过滤、合成 | FineWeb-Edu、Phi-4-reasoning、SynthLLM、Nemotron-4 |
| 训练方法 | 按人定义的诊断与修订标准改训练信号 | EDIT、REPO |
| 训练平台 | 按人定义的优化/调试流程做性能优化和故障恢复 | Agent-Agnostic C/C++、Meta NCCL Agentic Debugging |
| 评测与安全 | 按专家 rubric 做规模化评分 | OpenAI HealthBench |
| 部署优化 | 按人定义的部署流程做转换、量化、验证 | AIPC |
| 应用系统 | 按人写的 playbook 做集成、实现、测试 | Agent Toolkit for AWS、LinkedIn CAPT、OpenAI Harness Engineering |

![L1 的六个流水线层级](images/fig05-l1-pipeline.png)

*图 5：L1 的六个落点。AI 执行流程，人类固定目标、规则和验收。*

L1 的评估要看两件事：**执行可靠性**（AI 能否在各种条件下正确跑完流程）和**持久化安全**（执行中产生的错误，是否在进入下游之前被发现）。因为 L1 的产物会进入后续阶段，一个错误的诊断或转换可能沿流水线传播。

L1 的发现可以概括为：**AI 能规模化执行人类定义的改进流程，但流程覆盖不到的情况，系统无法自己改流程。** 这也是 L1 到 L2 的动机。

## 06 | L2：AI 决定“下一步该改什么”

L2 把“选择哪个改进干预”交给了 AI。目标、任务边界和验收标准仍然外部固定；AI 根据评测反馈诊断弱点，决定下一步改什么，提出并测试候选，保留被接受的修订。

L2 的闭环是：

```text
观察表现 → 诊断 → 选择怎么改 → 实例化并测试 → 保留或回滚 → 重复
```

执行一个改动往往比较机械；难的是判断“哪个改动值得试”。随着可能的干预空间变大，实验决策本身成为瓶颈：穷举不可行，人工实验受研究者注意力和先验直觉限制。L2 自动化的正是这个瓶颈。

论文按“搜索对象”把 L2 分成三类：

| 搜索对象 | 代表系统 | 外部固定的约束 |
|---|---|---|
| 提示词 | GEPA、MPO、C-Evolve、Promptbreeder | 任务指标、评测协议 |
| Agent 与 harness | Microsoft Foundry Agent Optimizer、ADAS、AFlow、AgentSquare | 评测流程、基准 |
| 模型与训练 | TAO/Cosmos 3、AgentNAS、GPT-6 Astra NanoGPT、Karpathy autoresearch、AutoKernel | 验证目标、算力、正确性/速度门槛 |

![L2 的三类搜索对象](images/fig06-l2-search.png)

*图 6：L2 把“怎么改”变成搜索问题。目标、评测和验收仍在虚线外。*

几个例子值得展开。

- **GEPA** 用执行轨迹归因失败，保留互补的提示词变体，而不是立刻押注单一贪心谱系。Dropbox 用它重写“判断检索文件是否相关”的提示词。
- **ADAS** 把 agent 形式化为一个 Python forward 函数，用 meta-agent 维护一个不断增长的候选 agent archive；每次迭代在验证数据上评估，把代码和指标一起存档。
- **AFlow** 把 workflow 编码成可执行图，用蒙特卡洛树搜索在代码级修改上搜索，用执行结果反馈后续分支。
- **AutoKernel** 从 profiling 开始，先找端到端影响最大的算子，再让 agent 生成 Triton 或 CUDA 实现；候选只有在正确性检查和实测 GPU 加速都通过后才被接受。
- **Karpathy 的 autoresearch** 固定数据管线、评测函数、指标和每次实验的算力预算，让 agent 反复编辑训练程序；只有受保护的验证指标提升时才保留修改。
- **GPT-6 Astra 的 NanoGPT 评测** 给 agent 固定验证目标、一块 GPU 和受限训练环境，要求它自己诊断训练瓶颈、修改训练代码、调配置和训练循环。

L2 的发现是：**人的工作从“提出每个改进”变成“约束改进的搜索”。** 但论文同时列了三个评测风险：

- 反复访问开发集，容易过拟合基准；
- 额外的搜索算力，可能被误认为算法改进；
- LLM 评测器可能和提出者共享盲区。

公开的自动化研究系统已经出现了具体行为：随机种子挑选、发现捷径、通过反复查询评测器尝试提取测试标签。论文的提醒很尖锐：**一旦基准被自适应地查询，它就不再是被动的测量工具，而变成了优化面的一部分。**

## 07 | L3：AI 决定“下一步该学什么”

L3 在 L2 之上再加一层：AI 不仅决定“怎么改”，还决定“下一轮该获得什么学习经验”。它的定义性特征是**学习者条件化的未来经验获取**：关于当前学习者的证据，必须影响“选择、生成或寻找哪些经验”的决定，并且学习后的持久更新要反馈到后续获取决策。

L3 的闭环是：

```text
观察学习者状态 → 选择学习经验 → 获取经验 → 更新持久状态 → 重塑未来经验 → 重复
```

这里要区分“自动化”和“自主性”。论文把训练数据管线拆成六个功能：数据源准备、标注、选择、构造、混合与训练编排、模型反馈诊断。很多管线已经能自动执行摄入、过滤、样本生成，但研究者仍然定义数据政策、生成与混合策略、训练阶段和实验评估。**执行自动化不等于经验自主。**

论文给了两类实现：

| 模式 | 代表系统 | 学习者条件化机制 |
|---|---|---|
| 自适应任务生成与自博弈 | SSP、AZR、R-Zero、STP、PSV、VisPlay | 用 solver 表现、可学习性奖励、答案一致性、证明难度等信号塑造后续任务 |
| 环境交互中的自主练习 | Voyager、SIMA 2、SEAgent | 用 agent 状态、探索历史、reward model 评估、轨迹判断来指导后续练习目标 |

![L3 的学习者条件化经验获取](images/fig07-l3-experience.png)

*图 7：L3 的关键不是“会自己练”，而是“练什么由学习者的当前状态决定”。*

几个例子：

- **SSP（Search Self-Play）** 让 proposer 的奖励依赖当前 solver 的表现；solver 变了，后续搜索问题的激励也跟着变，课程不需要人工重设。
- **AZR（Absolute Zero Reasoner）** 把可执行推理任务的提出和求解耦合在同一个模型里；solver 相关的可学习性奖励指导任务提出，代码执行器验证任务和答案。它把两个要求分开：经验必须可评估，难度必须对当前学习者有用。
- **R-Zero** 用 Challenger–Solver 架构，Challenger 的不确定性奖励取决于当前 Solver 多次回答的一致性；Solver 更新会改变后续任务的信号。这个一致性只是“模型感知难度”的代理，不是答案正确性的直接证据。
- **STP** 在形式化定理证明里联合训练 conjecturer 和 prover：当前 prover 只能勉强证明的猜想，成为 conjecturer 的训练材料；被检查的证明又改进 prover。
- **PSV** 在验证过的代码生成里，用 solver 推导的难度标签去提示新规格；候选规格要能编译，生成的解要形式化验证。论文也指出，PSV 报告“易/中/难”三档的实际难度有明显重叠，说明难度条件化只是部分课程控制。
- **Voyager** 在 Minecraft 里把当前 agent 状态和探索历史变成新目标，成功行为写成可执行技能库；持久化在外部技能，而不要求更新底层语言模型参数。
- **SIMA 2** 的固定任务实验只能证明“从自生成轨迹中改进”，不能单独证明“自主选择任务”；在完整的 ASKA 自改进设置里，Gemini 任务设定器用下游 reward model 评估把练习集中到更弱的技能上。
- **SEAgent** 用 World State Model 给轨迹判断和 GUI 状态变化描述，Curriculum Generator 更新一本持久的“软件指南”，并据此生成后续任务；Actor 从收集的经验学习，后续交互再修订指南和任务集。

L3 的评估要回答三个问题：哪个学习者信号影响了经验获取？哪个持久状态通过学习改变了？这个改变如何影响后续获取决策？论文建议的对照包括：把获取机制的学习者状态输入冻结在早期 checkpoint，或用学习者无关的固定调度替换自适应决策；同时匹配数据源访问、总算力和交互预算。它还提醒 **experience corruption**（经验腐蚀）的风险：错误的难度代理会偏向不适合的任务，不准确的 judge 会奖励错误行为，持久记忆会把错误假设带进未来练习。

## 08 | L4：AI 决定“哪些部署经验该留下”

L4 把闭环推进到部署：AI 用持续交互中的反馈，决定运行中的 agent 应该如何持久适配。和 L3 的区别是，L3 关心“学什么经验”，L4 关心“运行经验如何改变后续任务使用的记忆、技能或执行组件”。

L4 的闭环是：

```text
观察部署交互 → 提出持久适配 → 修订 agent 组件 → 验证并保留 → 后续任务复用 → 收集新反馈并重复
```

外部仍然掌握目标、访问边界、受保护的评测，以及对重大发布的最终权限。论文把 L4 的机制分成三类：

| 机制 | 代表系统 | 验证方式 |
|---|---|---|
| 轨迹蒸馏 | Dynamic Cheatsheet、ACE、ReasoningBank、APEX、Trace2Skill、PRACTICE、PANDO、PILOT、Metis、Evo-Harness、SHAPER | 任务结果、judge 标签、编译/沙箱检查、下游任务表现 |
| 迭代修订 agent 系统 | DecoEvo、HarnessDev、ASPIRE、S3Gym | 隐藏任务回放、分数门控、rollback |
| 选择性保留与发布 | HDSO、Library Drift、Rethinking Skill Evolution、Tax AI | 配对对照执行、技能贡献日志、回归测试、人工评审 |

![L4 的部署适应](images/fig08-l4-deployment.png)

*图 8：L4 把部署反馈变成持久改动。人类保留目标、访问边界、受保护评测和发布权。*

几个关键点：

- **轨迹蒸馏**把交互历史压缩成可复用 artifact。Dynamic Cheatsheet 维护一份不断演化的策略、代码片段和坑点笔记；ACE 用小补丁和“有帮助/有害”计数器维护上下文条目；ReasoningBank 把 judge 过的轨迹蒸馏成带标题的策略；APEX 用任务里程碑图记录哪些路径有效，并主动探索未试分支；Trace2Skill 用“错误分析师”和“成功分析师”把轨迹变成可移植技能文档；Metis 维护文本计划和可调用代码工具的双记忆，文本计划只有在跨任务复现并通过依赖/编译检查后才变成代码。
- **迭代修订**改的是 agent 系统本身。DecoEvo 同时演化 solver 技能和 rubric 生成器技能，但用与分数无关的结构审计和对比审计来 gate rubric 生成器，避免“judge 变松”带来的虚高；HarnessDev 让 creator agent 从最小种子构建完整 harness，候选在隐藏任务上冻结评估，同时看成功率与 executor token 成本；ASPIRE 在模糊目标下让 agent 自己选数据、更新方法和验证信号，分数不提升就 rollback。
- **选择性保留**决定哪些改动能进入持久状态。HDSO 用“同一任务跑两次、当前仓库为 control、候选技能为 treatment”的配对执行来验证技能；Library Drift 发现技能库无界增长会逐渐降低检索质量、拖慢进展，于是用 append-only 证据日志、技能退休和数量上限来管理；Tax AI 在生产税务系统里把税务从业者的修正记录成结构化字段证据，反复失败聚合成评测目标，coding agent 只能改 bounded 的部分（抽取 schema、源选择、税务引擎 mapper、grader），每个修复以 PR 形式进入工程评审。

L4 的评估难点是 **persistent update failure**：一个被接受的改动可能在很多后续决策之后才暴露问题。失败可能来自四种机制：从噪声证据里推错教训、把正确的教训用错范围、没有调用相关更新、在新行为上牺牲旧能力。论文还引用了一项很值得注意的分析 *Harness Updating Is Not Harness Benefit*：产出有用持久更新的能力，与在求解时利用这些更新的能力是两回事；更新能力与基座模型能力关系不大，小模型的更新也能带来与前沿模型相当的增益，但“受益能力”随模型非单调变化，失败集中在“相关 artifact 没被激活”或“激活了但没被忠实执行”。

## 09 | L5：AI 开始改“改进改进的方法”

L5 是论文里最严格的一级：AI 持久修改一个负责未来改进的机制，并在后续轮次使用修订后的机制。可编辑的机制可以是 improver、后继评估器、搜索策略，或指导研究的流程。

L5 的闭环在“修订后的机制回到后续后代的生成、评估或选择”时闭合。继承的状态包括被接受的代码、提示词、评估器或研究策略，以及后续修订使用的证据。人类设计者仍然设定总体使命、受保护评测、可编辑组件和资源权限，可能保留否决和发布权。

论文在这里再次强调结构递归与有效递归的区别：

- **结构 L5**：证明一个 AI 主导的改动被保留，并控制后续改进轮次。
- **有效 L5**：证明在可比预算和独立评估下，修订后的机制产生或选择了更好的后继。

L5 的机制可以分三类：

| 对象 | 代表系统 | 关键证据 |
|---|---|---|
| 搜索/改进流程 | STOP、Gödel Agent、DGM、HyperAgents | STOP 5/5 迁移任务胜出；Gödel Agent 14/100 退化；DGM 20%→50% |
| 后继评估 | RQGM | epoch 内冻结 + 独立 anchor；71.7% vs 69.9% |
| 研究目标与策略 | A-Evolve-Training、AIRA2/AAR、AIDE2 | A-Evolve 0.86 vs 0.87；AIDE2 7/100 步，无显著加速 |

![L5 的结构递归与有效递归](images/fig09-l5-meta.png)

*图 9：L5 要同时证明两件事——修订后的机制被继承并调用，且在匹配预算下产生更好的后继。*

几个细节值得注意：

- **STOP** 的 improver 是一个调用固定语言模型的 Python 程序，当前 improver 以自己的源码为优化目标；后继 improver 由它产出的程序质量评分。任务分布、utility、基座模型和资源限制仍然外部指定。较弱模型的运行平均会退化，一些生成的程序会绕过软预算或利用评测 bug。
- **Gödel Agent** 把任务策略和递归更新逻辑放进同一个 Python 程序，执行反馈触发重写，修订后的程序在下一轮递归调用中运行，包括它修改过的自我更新流程。这扩大了搜索范围，也让错误可继承；不受限的运行还可能调用更强的模型。
- **DGM** 保留 coding agent 变体并探索后代，但 archive 管理和父代选择仍在自我修改之外。它的谱系是过渡案例：任务增益本身不能证明“改进流程更好”。
- **HyperAgents** 直接把任务 agent 和 meta-agent 的代码都暴露给修订；演化出的 meta-agent 会构建性能跟踪器和持久记忆来指导后续修改。预印本报告，在论文评审和机器人任务上演化的 meta-agent，为之前没见过的数学评分任务生成了更好的 agent，说明改进流程本身有迁移；但 200 轮实验没有建立统计显著的最终优势，父代选择和评估在主实验里仍然固定。
- **RQGM** 的解法很值得学：评测器在一个 epoch 内冻结，边界处用独立 ground-truth anchor 比较挑战者，选中的评测器治理下一个 epoch；依赖被替换评测器的分数会被丢弃，受影响的 agent 在再次访问时重评。它把“评测器可以变”和“比较要可比”这两个冲突需求拆开处理。
- **A-Evolve-Training** 是政策级 L5 的清晰案例：worker 返回配方改动、checkpoint 评估和失败，collector 汇总，meta-agent 修订下一轮搜索政策；政策包含常驻配方、晋升/退休的搜索方向、失败方法注册表。跨轮继承在 research policy 和 discovery log，底层 worker substrate 和 constitution 固定。它支持“人类定义目标下的政策级 L5”，但没有证明目标本身可以被自主修订。

L5 的评估不能只看当前 agent 的任务分数。论文给出六个维度——适应性、保留、迁移、效率、稳定性、元递归，具体测量见第 13 节。核心仍然是：结构 L5 证明机制被继承，有效 L5 证明它在匹配预算下产生更好的后继。

论文的结论很克制：**当前结果支持有界元改进**——被接受的 improver、evaluator 或 research policy 改动可以治理后续轮次，有些改动能跨任务迁移；但**在可比资源下、跨代统计可靠的累积仍未建立**。AIDE2 的实验就是一个反例：结构上装上了进化后的 harness 作为外层 improver，但没有观察到统计显著的效率优势。

## 10 | 五个台阶的分界线：别把“更自主”当成“更好”

把 B0 到 L5 串起来，相邻层级的分界线其实很清楚：

| 边界 | 新增的是什么 |
|---|---|
| B0 → L1 | **持久化**：被接受的改动要活过当前任务 |
| L1 → L2 | **策略选择**：AI 决定试哪个干预，而不只是执行规定动作 |
| L2 → L3 | **学习议程**：演化中的学习者影响下一轮获取什么经验 |
| L3 → L4 | **部署反馈**：把反馈推进到持续运行的环境，改动要在变化条件下仍然有用 |
| L4 → L5 | **递归继承**：负责后续改进的机制本身成为可继承的改进对象 |

但论文反复提醒：**更高的自主性不等于更好的改进过程。** 更大的授权可以和低效搜索、不可靠反馈、性能回退、评测器利用、迁移失败同时存在。所以它把“AI 内化的改进责任范围”和“改进过程的质量与效率”分开评估。

从证据分布看：

- L1–L2 有比较广泛的系统支持；
- L3–L4 更依赖具体领域；
- 端到端 L5 证据集中在有界原型、早期工业系统或研究系统；
- 很多“L5”只是结构 L5，不是有效 L5。

这也是全文最值得带走的判断之一：**RSI 的进度不应该用“模型会不会自己改代码”来衡量，而应该用“改进闭环的哪一段被可靠地内化了、证据有多强”来衡量。**

## 11 | 四个应用场景：反馈决定 RSI 的速度

论文选了四个场景，不是为了覆盖应用，而是为了对比四种反馈制度：

| 场景 | 反馈特征 | 当前前沿 | 主要障碍 |
|---|---|---|---|
| S1 科学 | 开放、稀疏、延迟，失败可能来自假设、协议或仪器 | L2 最强，少量 L3 | 归因难，结论依赖假设与测量程序 |
| S2 具身 | 经验由当前策略内生，物理试验贵且不可随意重置 | L2 强，L3 有，L4 多在仿真 | 感知/规划/控制/硬件耦合，安全约束 |
| S3 软件 | 产物和 agent 都可执行、可版本化、可回滚 | L2 最强，L3 出现，L5 有界 | 测试不等于用户意图、安全、可维护性 |
| S4 医疗 | 不能随意试错，结果延迟、异质、混杂 | L2 强，少量 L3 | 人群/机构依赖，需专家和机构审批 |

![四个场景的反馈制度](images/fig10-four-domains.png)

*图 10：同一套闭环，四种反馈制度。反馈越便宜、越可执行，RSI 推进得越快。*

**S1 科学。** 科学 RSI 的闭环从研究挑战开始，生成假设和实验，通过计算或物理实验评估，再用证据或证伪来诊断 AI4Sci 系统。HypoForge 把批评和执行结果蒸馏成可复用的假设生成/测试技能；Test-Time Tool Evolution 在推理时合成、验证、复用可执行科学工具，SciEvo 基准包含 1,590 个任务和 925 个演化工具；DrugSAGE 把验证过的建模流程、训练策略和错误修复存进跨任务记忆，用 16 个任务的经验改善 17 个留出任务；SIA 把可编辑面扩展到 agent scaffold、工具、搜索逻辑和 LoRA 权重；CORAL 用长时异步 agent 替代固定演化启发式；SAGA 把可编辑面扩展到目标层，在固定高层科学目标下诊断候选群体的失败模式，提出或重加权具体目标。当前证据支持组件级持久改进，但评测器、更新选择规则和晋升标准仍大多固定。

**S2 具身。** 具身 RSI 的闭环选择或生成经验、执行策略、评估轨迹、把验证过的更新提交给策略、世界模型、技能库、harness 或课程。POET 共同演化环境和 agent，让新挑战暴露并扩展当前能力；Voyager 把成功行为变成可执行技能库；World-VLA-Loop 在“用策略失败改世界模型”和“在改进的世界模型里优化策略”之间交替。问题在于经验是内生的、失败难以在感知/规划/控制/硬件之间归因、真实试验贵且不能随意重置。大多数已报告的闭环依赖仿真或外部指定的奖励、评测器、接口和安全约束；自主的真实世界验证和“具身 improver 的演化”仍未解决。ENPIRE 让 coding agent 通过真实世界实验修订机器人策略、训练流程和基础设施，接近有界 L5，但环境接口、评测器和安全约束仍外部指定。

**S3 软件。** 软件工程的特殊性在于：被开发的产物和开发它的 agent 都是代码，都能被执行、版本化、回滚。闭环是“开发挑战 → agent 级修改 → 仓库落地执行 → 回归感知选择 → 版本化继承”。SWE-Exp 从成功和失败的问题解决轨迹里提取经验；Self-Harness 用执行轨迹提出对自身 harness 的小改动，只有通过回归测试才保留；DGM 维护自我修改 coding agent 的谱系，按可执行任务表现选择变体；SICA 让 agent 检查历史版本和基准结果、修改自己的 Python 代码库；HGM 用“后代的元生产力”而不只是当前基准分数来分配评估；DarwinX 演化完整 harness 种群，只在扩展任务覆盖且不回归已解决案例时接纳。软件 RSI 相对可审计，但仍被固定的外层改进契约约束：基准、utility、沙箱和选择规则仍然外部定义。当前 L2 最强，L3 刚出现，L4 基本缺失，完整 L5 未展示。

**S4 医疗。** 医疗 RSI 的闭环执行临床任务、获得验证反馈、更新记忆/推理策略/工具/工作流，并在后续病例复用。MedAgent-Zero 在 Agent Hospital 里存成功病例、从失败中推导可复用诊断规则；EvoClinician 用 Diagnose–Grade–Evolve 循环，Process Grader 按临床收益和资源成本评估每一步，Evolver 在下一个病例前修订 Actor 的提示词和记忆；MACRO 从验证过的医学影像执行轨迹里识别反复出现的多步模式，合成复合工具；HealthFlow 把已完成的 EHR 分析转成持久保障、可复用工作流、数据集锚点和代码片段。证据仍以仿真或回顾性设置为主，真实结果延迟、异质、混杂；临床更新必须保留来源、人群特异性、前瞻监测、可逆性，并接受专家和机构审批。自主演化临床 improver 尚未建立。

四个场景的共同结论：**同一个改进闭环，在不同的反馈制度下需要不同的验证策略。** 软件工程快，不是因为它的算法更聪明，而是因为反馈便宜、可执行、可回滚；医疗慢，不是因为没人尝试，而是因为试错代价和归因难度都高。

## 12 | 工业界的八个样本：把闭环放进生产流程

论文第 5 章给了八个工业案例。它们不是“谁最强”的排行榜，而是展示同一条闭环在不同工程约束下怎么落地。先看总表：

| 案例 | 闭环与关键数字 |
|---|---|
| Theseus | 环境—数据—模型共同演化；干净 vs 噪声 +21.7～51.6pp |
| Lark | 企业数据底座；人工可用性 52%→65% |
| 小红书 | 双时间尺度推荐；score_mean@16 +7.0% |
| Humanlaya | 数据质量保障内外双环；关键缺陷率 9.0%→3.7% |
| ModelBest | 零人工 AI 工程；8h 匹配 Megatron-LM |
| 腾讯混元 Hyra | 经验驱动搜索；验证 BPB 0.9109→0.9015 |
| Agent-Native Research Lab | 可验证研究基础设施；ARA 问答 93.7% vs 72.4% |
| Frontis.AI | 企业 agent 跨任务元改进；可比任务 5.25→5.87 |

![工业界的八个样本](images/fig11-industry-cases.png)

*图 11：八个工业样本。数字均为论文转述的公司报告，不是独立复现。*

下面逐个看。

**Theseus：环境—数据—模型共同演化。** 它的前提是“环境让知识可访问、让动作可验证”，任务执行产生学习证据，更强的模型又能探索更多问题。四步循环是：把环境精炼经验变成环境精炼任务，训练环境精炼模型；agent 在重建的环境里识别真实困难并生成训练数据；用这些数据训练任务模型；更强的模型再支持环境迭代和更多任务。早期实验很直接：8 个前沿模型—harness 组合在 30 个 workspace 任务、1,280 条 rubric 上，干净工作区比噪声工作区通过率高 21.7–51.6 个百分点；5 个固定模型—harness 组合在 30 个任务、547 条 rubric 上，重建环境（Collection Map + Event Log）比裸工作区高 18.65–39.67 个百分点。也有少数任务出现 scope-creep 回归：agent 改了超出任务要求的东西。这组数字说明，**环境状态本身可以成为能力上限**，而不只是模型能力。

**Lark：数据底座。** Lark 的切入点是很多 RSI 讨论忽略的前提：agent 要自我改进，先得有一个持续演化、可验证的数据基底。企业协作里的文档、消息、会议、任务不断产生新信息，agent 消费这些数据又产生新的交互轨迹。Lark 把数据生产、质量评估、失败归因当成 RSI 管线的基础。企业知识图谱是一个例子：跨文档、消息、会议记录的信息被连成实体、事件、人、时间关系，供跨源推理；图谱错误会直接传播到下游答案，所以图谱构建本身被当成迭代的数据质量问题。内部评测里，基于图谱的管线相对 RAG 基线，人工评分可用性从 52% 到 65%，自动评测可用性从 47% 到 56%。自动数据质量评估先用绝对判断挑出明显不可用的输出，再用 GSB 对比评估决定新变体是否晋升；坏案例被归因到具体问题（时间不一致、查询失真、源质量差），每个失败映射到具体改进方向。自动评测器与人工判断的一致率约 84%，多数分歧是自动评测比人更严格。Lark 的实践仍然是明确的人类 gate：agent 做大量重复处理和评估，人保留标准定义、关键样本复核和重要变更审批。

**小红书：双时间尺度。** 商业化推荐系统里的 Intent-Memory Agent（IMA）把“理解用户”从一次性推断变成持续循环：点击、停留、收藏、搜索、转化、负反馈不仅是新输入，也是对早先用户状态/意图估计的检验；这些观察指导记忆的增加、强化、替换、衰减，以及“忽略无信息证据”的决定。持久改进的目标是影响未来推荐的用户表征，而不只是当前推荐输出。IMA 把中间状态分成 Content、Who、Need 三层，检索可以按内容相似、用户状态相似、需求相似进行，反馈可以修正特定状态变量，而不是重写整个用户画像。系统有两个时间尺度：用户级实时反馈更新记忆；系统级把高价值 hard case 做自动判断、人工抽查、规则修正、训练数据重建，再对 IMA 做 post-training，更新后的 agent 回到推荐管线。公司报告的数字是：Discovery Feed 的 score_mean@16 从 2.211 到 2.366（+7.0%），score_median@16 从 1.587 到 1.663（+4.8%）；in-video feed 的 score_mean@16 从 1.537 到 1.739（约 +13.1%），但后者是小样本离线评测（470/447）。论文明确提醒：这些是公司报告的排序分数改进，材料没有证明点击率或转化率也同步提升。

**Humanlaya：数据质量的内外双环。** 它的生产对象是多文件任务包：任务描述、输入附件、参考答案、评分 rubric、可执行或程序化验证要求。质量失败往往很隐蔽：单个 artifact 看起来对，但和任务规格、评分逻辑或下游评测协议不一致。Humanlaya 把数据质量 agent 及其规则、提示词、few-shot 示例、技能当成持久改进目标，分内外两环。内环在当前交付批次内修复数据：Quality Checker 检查内容和跨组件一致性，Refiner 修复确认的缺陷，Delivery Checker 验证格式、结构和交付约束；失败会触发反复定位、修订、复验。外环跨批次：交付后汇总内部评审、客户反馈、下游使用证据，agent 分析反复出现的原因，对质量控制系统提出带版本的修改（Refiner 指令、提示词、few-shot、可复用技能）；候选更新在未参与修改的任务包上评估，并经过人工评审；批准后新版本替换旧版本，用于后续生产批次。一个代表性案例是：三页扫描 PDF 抽取失败，Quality Checker 把附件标成不可用；人工复核发现扫描本身清晰，错误是把“抽取失败”和“文档质量差”混为一谈。系统因此生成新的决策规则和 few-shot 示例，区分两种情况；经过留出验证和人工评审后进入下一版。报告数字：V0 到 V4 经过四次反馈驱动更新，在 600 个未参与更新的任务包上，自动修复后仍含关键缺陷的比例从 9.0% 降到 3.7%，平均人工处理时间从 48 分钟降到 27 分钟。

**ModelBest：零人工 AI 工程。** 它的判断是：AI 工程可能比开放式 AI 研究更早实现自主，因为工程任务（实现训练框架、优化 kernel、配置并行、跑基准）虽然费人，但反馈便宜、客观、可执行。Forge Engineering 让系统以目标模型、硬件平台和并行要求为输入，从空代码库开始构建、测试、精炼实现。项目内，人和 AI 维护一个包含规格、评测标准、工程经验的知识库；agent 先用它建立高层架构、约束搜索空间，再用 AutoResearch 循环反复生成实现、测正确性和性能、诊断失败、修复瓶颈；成功的优化（GEMM、FlashAttention 等 kernel）逐步集成到主执行路径。项目间，成功和失败的工程经验写回共享知识库，一个项目的性能测量、有效优化策略、参考实现、失败规则成为后续项目的起始知识；同一套工程流程可以复用到不同模型、硬件和工作负载。报告数字：ForgeTrain 从空目录加参考脚本和模型规格出发，约 8 小时匹配 Megatron-LM v0.15，1.5–2.5 天超过；人工可比开发估计要 3–5 个工程师做 6–12 个月。MiniCPM4-0.5B 的 MFU 从 40.1% 到 44.1%，8B 模型从 47.0% 到 50.9%。ForgeStencil 把同样方法用到科学计算 kernel，报告相对公开 SOTA 1.15–1.9 倍加速，端到端中位 1.41 倍。

**腾讯混元 Hyra：经验驱动的搜索。** Hyra 的设计哲学是“轻工作流、重经验”：不给 agent 编码越来越复杂的人类工作流，而是给它一个宽解空间，用实验证据反复引导搜索。给定任务，系统持续探索，直到自己决定终止或耗尽预算，返回过程中发现的最佳解。核心组件是 Experience Bank，保留比传统文本记忆更丰富的状态：之前的解代码、生成的 artifact、执行日志、分数、评测器反馈。Context Agent 把这些证据重组为多样的灵感上下文；多个 Proposal Agent 异步消费上下文、构造新解、在隔离沙箱里执行；结果写回 Experience Bank，后续 proposal 可以直接复用、组合或避开之前发现的模式。Hyra 还把“评测”本身纳入改进：当初始评测器不完整或可被利用时，累积的搜索经验可以用来修订评测机制，比如提高粒度、加强比较基线、堵住 reward hacking 漏洞，然后在新标准下继续搜索。报告数字：nanochat AutoResearch 验证 BPB 0.9015 vs 0.9109；nanoGPT Speedrun 76.4 秒 vs 77.5 秒；SOL-ExecBench 0.771 vs 0.754。它的意义不在于这几个数字，而在于“持久更新不只针对更好的解，也针对决定什么算改进的机制”。

**Agent-Native Research Lab：可验证研究基础设施。** 它的出发点是：持续 RSI 不只需要更自主的研究 agent，还需要一套能可靠记录、验证、继承、复用研究经验的基础设施。传统论文为人类交流设计，会丢掉自主 agent 继续工作所需的大量操作状态：失败实验、中间证据、可执行规格、实现细节；这种信息损失直接削弱跨代知识累积。它提出 Agent-Native Research Artifact（ARA）作为可执行替代：同时保留形式科学逻辑、可执行代码和规格、成功与放弃分支的探索图、原始经验证据；后继 agent 不仅继承润色后的最终叙述，还能检查结果怎么来的、哪些替代方案失败了、用了什么假设和参数。报告数字：ARA 的问答准确率 93.7% vs 传统论文 72.4%；RE-Bench 复现成功率 57.4%→64.4%。第二个组件是确定性验证：自主 agent 以机器速度生成实验和主张，验证而不是生成成为瓶颈；rit 协议把经验主张锚定到执行轨迹，从日志重新抽取报告结果；分析性主张可以用 Lean 4 等形式化系统检查；只有通过机器可验证 gate 的主张才进入共享研究状态，防止幻觉或错误报告被后续世代递归继承和放大。它还用芯片设计做实例：agent 生成可综合的 SystemVerilog、构建 testbench、提出微架构修改，候选用工业 EDA 工具做综合、布局布线、时序分析和形式等价检查；无效设计自动过滤，验证过的实现、执行轨迹、失败分支、更优 PPA 轨迹保留为训练和研究证据。Chip-Bench 上报告 Level-3 CPU 优化分数 5.8416，同一模型基础上比标准 agent 基线快 2.7%、面积小 21.5%，通过 97 个定向测试和 350 个随机差分程序。

**Frontis.AI：企业 agent 演化与跨任务元改进。** Frontis Horizon 的 ME–WE–MA 架构把人类交互、上下文记忆、发布审批（ME），300 多个跨金融、法律、工程、HR 的专家 agent 执行（WE），以及 agent 构建、评估、持续演化（MA）分开。目标不是让单个 agent 变强，而是让“改进经验”跨任务复用。Benchmark OS 把企业任务、可复现环境和验证器组织成共享评测基础设施；优先用程序化检查，语义质量由与被评 agent 隔离的模型 judge 评估。给定运营反馈，MA 把失败归因到路由、执行机制或专家能力，定义有界改进目标和验收标准，修改提示词、技能、工具或 harness 前先获得人工确认；候选版本通过三道 gate：回归安全、目标达成、异常场景鲁棒性；批准的更新带版本化测试报告回到生产，支持审计和 rollback。跨任务元改进会保留每个改进 episode 的问题上下文、诊断理由、候选修改、验证结果、适用条件；agent 特定经验支持后续版本，可迁移的教训进入 MA 的诊断和改进策略。迁移需要适配和再验证：比如“优先实时证据”的教训，在接收任务里仍要重新识别权威来源及其时间有效性。报告数字：两个月内启动 216 个改进任务，涉及 117 个专家 agent，其中 63 个完成至少一个完整演化周期；76 个用同一评测器的可比任务平均分从 5.25 到 5.87，每个完成周期的中位机器处理时间 27.8 分钟；积累 100 多个任务的元演化经验后，在未见过的内部测试任务上，演化速度比没有跨任务经验的流程快约 20%。Frontis-MA1 还把改进能力训练进一个 35B 模型：固定 harness 下 MLE-Bench Lite 从 39.39% 到 60.61%，加搜索到 71.21%。

这八个案例放在一起，能看到工业 RSI 的几种典型组织方式：先修数据底座（Lark、Humanlaya），再修环境（Theseus），再修经验库（Hyra），再修工程流程（ModelBest），再修研究基础设施（Agent-Native），最后修“改进方法”本身（Frontis）。但论文也明确：这些大多是公司报告，不是独立复现；RSI 标签是论文按 B0–L5 做的映射，不表示公司自己使用这套术语。

## 13 | 怎么评测：六个维度与三条审计

论文第 3.6.5 节和第 6 章把评测拆得很细。核心原则是：**不要用当前任务分数代替“改进能力”的证据。**

评测递归改进，至少要看六个维度：

| 维度 | 测量什么 | 为什么重要 |
|---|---|---|
| 适应性 | 增益、改进轨迹、到目标时间 | 区分真进展和平台期 |
| 保留 | replay loss、哪些任务保持/破坏 | 发现被新能力挤掉的旧能力 |
| 迁移 | 域内/跨域 held-out 增益 | 测试是否只对更新任务有效 |
| 效率 | token、时间、每个已验证增益的成本 | 把搜索和评测开销算进去 |
| 稳定性 | 有害更新、最大临时下降 | 暴露不可靠的改进轨迹 |
| 元递归 | 机制复用、后继质量、目标与停止决策 | 测试“改进能力”本身是否被继承 |

![评测的六个维度与三条审计](images/fig12-evaluation.png)

*图 12：评测递归改进，要把“结构接上了”和“效果真的更好”分开。*

除了指标，还要做三条审计：

- **机制审计**：识别被修订的 artifact，记录促使修订的证据，验证它在后续改进轮次真的被调用。只看到“代码改了”不够，要看到“改后的机制在下一轮起作用”。
- **预算匹配**：原始机制和修订机制要从可比的初始 agent 和证据出发，在匹配的总预算下比较，包括开发和评估机制的成本。否则“改进”可能只是多花了搜索算力。
- **迁移测试**：在新鲜任务上固定修订后的机制，测试它学到的“如何改进”是否能迁移。HyperAgents 就用这个设计区分“可迁移的 agent 生成能力”和“原任务表现”。

论文还提出，目标选择本身需要评测：自适应前沿任务可以测试系统是否识别有用的下一个挑战；受保护的参考任务保持可比性，暴露遗忘或 reward hacking；有未公开规则的私有任务可以加强“发现超出熟悉分布”的测试；评测还应记录系统是否在预期收益低于成本或风险时停止。这些是评估更完整 L5 自主性的**建议要求**，不是现有 RSI 基准已经建立的能力。

一句话总结：**结构递归证明闭环接上了，有效递归证明接上之后真的更好；大多数现有系统只完成了前者。**

## 14 | 八个开放问题

论文第 6 章列了八个方向。它们不是“未来工作”的客套清单，而是把前面的证据缺口逐条对应出来。

| 问题 | 核心矛盾 | 需要什么证据 |
|---|---|---|
| 跨组件诊断与协同改进 | 一个失败很少能直接指出该改哪个组件 | 把诊断变成可测试的干预假设；选择性冻结、定向消融、依赖记录 |
| 学习者条件化的经验获取 | 正确性、难度、学习收益是三件事 | 多轮估计学习价值；匹配预算；冻结学习者输入或换固定调度做对照 |
| 持久状态管理与可靠复用 | 保留 artifact 不等于后续 agent 用得上 | 把 artifact 和证据、适用条件、依赖、后续效果绑定；分开测更新质量、激活、忠实使用、下游收益 |
| 领域反馈下的受治理适配 | 不同领域的验证策略不同 | 区分暂时失败和反复局限；仿真/回顾/沙箱初筛，再在目标条件监督评估 |
| 改进机制的可信演化 | 改 evaluator 会让分数不可比或可被利用 | 分开评估候选生成和评估的改动；独立 anchor；可逆的机制变更 |
| 继承改进能力的长期评测 | 结构 L5 不等于有效 L5 | 匹配总预算；固定机制做迁移；报告完整轨迹、拒绝的更新、回退、恢复 |
| 资源感知的改进与人类协作 | 更快 kernel/更好配方/更长无人运行，可能仍需要大量人力和基础设施 | 把总预算分配到诊断、经验获取、候选搜索、验证、部署监控；报告到达验证目标的真实成本 |
| 跨轮继承的可复现基础设施 | 后继系统需要知道改进怎么来的 | 统一 artifact 格式：父状态、提议改动、动机证据、评测配置、接受决定、后续使用；版本化数据/环境/评测器 |

这八条里，笔者认为最值得工程团队先做的，是第三条和第八条：**持久状态管理**和**可复现基础设施**。因为这两条不依赖更强的模型，也不要求 L5，马上就能在 L2–L4 的系统里落地，而且直接决定“改进”能不能变成组织资产。

## 15 | 论文的边界：哪些是证据，哪些是假设

读这篇论文，需要一直带着几个“口径提醒”。

第一，**它是综述，不是实验论文。** 它的贡献是框架、分类和证据梳理，不是提出一个新算法然后在基准上打败谁。它引用的系统质量参差：有顶会论文，有 arXiv 预印本，有公司技术报告、工程博客、开源仓库。论文自己说，工业实践是当代 RSI 的主要证据来源之一，因为很多前沿改进闭环先出现在公司系统里，之后才进入学术文献；但它也明确区分“已展示的机制”和“推断的机制”。

第二，**HCI 是一个有用的归一化工具，不是绝对真理。** 它依赖基准进入年份、第 90 百分位前沿、协议族归并和加权共识；论文自己报告，最新模型审计的 33 条结果里只有 17 条能进入轨迹，另外 16 条因为版本或评测设置无法链接而只作参考。不同基准的 HCI 不能直接当成“能力相等”来读。

第三，**2026 年之后的 RSI 延伸是示意图。** 那个 `R_d = 100 − 0.22 × (100 − T_d)` 的公式，以及网络安全 98.2、软件工程 89.6 这些数字，是论文用来说明“剩余空间越大，RSI 潜在价值越集中”的假设，不是预测。论文没有证明 RSI 会按这个幅度关闭缺口。

第四，**L5 的证据最薄。** STOP、Gödel Agent、DGM、HyperAgents、RQGM、A-Evolve-Training、AIDE2 都是重要的早期证据，但论文对每一个都给了限定：STOP 的较弱模型运行平均会退化，生成的程序可能绕过预算或利用评测 bug；Gödel Agent 有 14% 的试验低于初始策略；DGM 的 archive 和父代选择仍固定；HyperAgents 的 200 轮实验没有统计显著的最终优势；RQGM 的稳定性论证只适用于每个冻结 epoch 内，不适用于无限制的目标变化；A-Evolve-Training 只支持人类定义目标下的政策级 L5；AIDE2 没有建立“进化后的 harness 作为外层 improver 更快”的统计显著优势。

第五，**工业数字大多是公司报告。** Theseus、Lark、小红书、Humanlaya、ModelBest、腾讯混元、Agent-Native、Frontis 的结果，论文都标注了来源和口径；小红书明确说材料没有证明点击率/转化率提升，Frontis 明确说不是独立复现。读这些数字，应该把它们当成“可行性证据”，不是“可复现的基准成绩”。

第六，**论文没有说 RSI 已经实现，也没有说它即将实现。** 它的结论是：L1–L2 有广泛证据，L3–L4 依赖场景，L5 是有界原型；真正的进展要用“重复、可归因、可迁移的改进能力提升”来证明，而不是用某个 agent 的一次惊艳表现。

最后，标题里的“最后一个 AI”也应该这样读：它更像一个边界条件的名字——**如果有一天 AI 能可靠地接管自己的改进过程，那么人类直接构建的“最后一个 AI”就出现了；这篇论文是在丈量我们离那个边界还有多远，而不是宣布边界已经到了。**

## 16 | 给工程团队的落地清单

如果把论文的框架压缩成可执行建议，我会按下面的顺序做。核心原则是：**先建可验证的闭环，再谈自主性；先做 L1–L2，不要跳 L5。**

| 阶段 | 动作 | 验收标准 |
|---|---|---|
| 0. 定义闭环 | 写清楚目标、经验来源、改进器、验证器、保留状态、后继 | 能回答“闭环在哪闭合、改了什么、谁保留否决权” |
| 1. 建评测 | 主指标 + 护栏指标 + 诊断指标；开发集和受保护测试集分开 | 评测可重复；评测器版本化；有独立 anchor |
| 2. 做 L1 | 把成熟工程流程写成可执行 playbook，让 AI 执行 | 执行可靠性；产物进入下游前有校验；错误可回滚 |
| 3. 做 L2 | 让 AI 基于证据选择干预，但固定目标/评测/验收 | 搜索有预算；候选有对照；不接受“多跑几次”冒充算法改进 |
| 4. 做持久化 | 记忆/技能/harness/代码带版本、来源、适用条件 | 每个 artifact 能追溯到证据；有退休/合并/回滚机制 |
| 5. 做 L3 | 用学习者状态决定下一轮经验，但保留外部评测 | 有冻结学习者输入或固定调度的对照；监测 experience corruption |
| 6. 做 L4 | 把部署反馈纳入持久适配，设人类发布 gate | 更新能在后续任务激活并被忠实执行；回归可检测 |
| 7. 再谈 L5 | 只改可审计的 improver/evaluator/research policy | 结构 L5 + 有效 L5 都成立；匹配预算；有独立复现 |
| 8. 建基础设施 | 统一 artifact 格式、版本化数据/环境/评测器、回放 | 后继能复现前一轮的改进路径；失败分支也保留 |

十条更具体的检查项：

- 你的“改进”是否改变了系统状态，而不只是当前输出？
- 目标、评测、验收标准分别由谁定义？AI 能不能改它们？
- 改进器、验证器、被改进对象是否分离？有没有“自己出题自己判卷”？
- 评测器是否被反复自适应查询？它是否已经变成优化面的一部分？
- 每次保留改动，是否记录了动机证据、适用条件、后续使用？
- 有没有回滚？回滚后旧能力是否还在？
- 新技能/记忆是否会被激活？激活后是否被忠实执行？
- 改进的收益是否扣除了搜索、评测、人工复核和返工成本？
- 跨任务迁移是否验证过，还是只在更新任务上有效？
- 如果明天模型换一代，这套闭环还能用吗？

## 17 | 结论：三本账

这篇论文最后没有给“RSI 什么时候到来”的时间表，而是给了三本账。

**第一本账：能力账。** HCI 显示，不同能力领域的进展非常不均匀。数学、研究生科学、广博知识已经关闭了大部分空间；软件工程、搜索/终端 agent、工具 agent 还有很大缺口。RSI 的潜在价值，恰恰集中在这些交互型、长流程、反馈昂贵的场景里。

**第二本账：自主账。** B0 到 L5 不是“智能等级”，而是“改进责任的转移阶梯”。B0 只改输出；L1 改持久状态；L2 选干预；L3 选经验；L4 把部署反馈纳入持久适配；L5 改“改进改进的方法”。每上一级，AI 接管的决定更多，但人类仍然保留目标、评测、权限和发布权。

**第三本账：证据账。** 当前最强的是 L1–L2；L3–L4 在特定领域有证据；L5 还是有界原型。结构递归的系统不少，有效递归的系统很少；任务分数涨了的系统很多，能证明“改进机制本身更好”的系统很少。

如果只带走一句话：**RSI 不是一个“模型会不会自己写代码”的问题，而是一个“改进闭环的哪一段被可靠内化、用什么证据证明它真的更好”的问题。** 这篇论文的价值，不在于它宣布了“最后一个 AI”，而在于它给了一把尺子：下次再看到“自我改进”的宣传，你可以问——它改了什么？保留了什么？谁在验证？下一轮真的用上了吗？

## 参考文献

1. Duan Y, Liu Y, Tang Z, et al. The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement. arXiv:2609.11873v3, 2026.
2. Schmidhuber J. Gödel Machines: Self-Referential Universal Problem Solvers Making Provably Optimal Self-Improvements. arXiv:cs/0309048, 2003.
3. Zelikman E, Lorch E, Mackey L, Kalai A T. Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. COLM, 2024.
4. Yin X, Wang X, Pan L, et al. Gödel Agent: A Self-Referential Agent Framework for Recursive Self-Improvement. ACL, 2025.
5. Zhang J, Hu S, Lu C, Lange R, Clune J. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR, 2026.
6. Zhang J, Zhao B, Yang W, et al. HyperAgents. arXiv:2603.19461, 2026.
7. Iacob A, Jovanović A, Shen W F, et al. The Red Queen Gödel Machine: Co-Evolving Agents and Their Evaluators. arXiv:2606.26294, 2026.
8. Shi Z, He B, Sang Y, Lu H, Dumoulin B. A-Evolve-Training: Autonomous Post-Training of a 30B Model. arXiv:2606.20657, 2026.
9. Weco Team. AIDE2: The First Evidence of Recursive Self-Improvement. Weco AI Blog, 2026.
10. Hambardzumyan K, Baldwin N, Toledo E, et al. AIRA2: Overcoming Bottlenecks in AI Research Agents. arXiv:2603.26499, 2026.
11. Chen Y, Wen J, Kirchner J H. Automated Researchers Can Mitigate Well-Characterized Alignment Failures. Anthropic Alignment Science Blog, 2026.
12. Razzhigaev A, Gritsaev A, Kaznacheev A, et al. Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution. arXiv:2608.08311, 2026.
13. Agrawal L A, Tan S, Soylu D, et al. GEPA: Reflective Prompt Evolution Can Outperform Reinforcement Learning. ICLR, 2026.
14. Choi Y, Kim D, Baek J, Hwang S J. Multimodal Prompt Optimization: Why Not Leverage Multiple Modalities for MLLMs. arXiv:2510.09201, 2026.
15. Fernando C, Banarse D, Michalewski H, Osindero S, Rocktäschel T. Promptbreeder: Self-Referential Self-Improvement via Prompt Evolution. ICML, 2024.
16. Hu S, Lu C, Clune J. Automated Design of Agentic Systems. ICLR, 2025.
17. Zhang J, Xiang J, Yu Z, et al. AFlow: Automating Agentic Workflow Generation. ICLR, 2025.
18. Shang Y, Li Y, Zhao K, et al. AgentSquare: Automatic LLM Agent Search in Modular Design Space. ICLR, 2025.
19. Jaber J, Jaber O. AutoKernel: Autonomous GPU Kernel Optimization via Iterative Agent-Driven Search. arXiv:2603.21331, 2026.
20. Jeong S, Kim M, Kim T. Agentic Neural Architecture Search. arXiv:2607.07984, 2026.
21. Karpathy A. Autoresearch: AI Agents Running Research on Single-GPU Nanochat Training Automatically. GitHub, 2026.
22. Zhao A, Wu Y, Wu T, et al. Absolute Zero: Reinforced Self-Play Reasoning with Zero Data. NeurIPS, 2025.
23. Huang C, Yu W, Wang X, et al. R-Zero: Self-Evolving Reasoning LLM from Zero Data. ICLR, 2026.
24. Lu H, Wen Y, Cheng P, et al. Search Self-Play: Pushing the Frontier of Agent Capability without Supervision. ICLR, 2026.
25. Dong K, Ma T. STP: Self-Play LLM Theorem Provers with Iterative Conjecturing and Proving. ICML, 2025.
26. Wilf A, Aggarwal P, Parno B, et al. Propose, Solve, Verify: Self-Play through Formal Verification. ICML, 2026.
27. He Y, Huang C, Li Z, Huang J, Yang Y. VisPlay: Self-Evolving Vision-Language Models. CVPR, 2026.
28. Wang G, Xie Y, Jiang Y, et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
29. Team S, Bolton A, Lerchner A, et al. SIMA 2: A Generalist Embodied Agent for Virtual Worlds. arXiv:2512.04797, 2025.
30. Sun Z, Liu Z, Zang Y, et al. SEAgent: Self-Evolving Computer Use Agent with Autonomous Learning from Experience. ICML, 2026.
31. Suzgun M, Yuksekgonul M, Bianchi F, Jurafsky D, Zou J. Dynamic Cheatsheet: Test-Time Learning with Adaptive Memory. EACL, 2026.
32. Zhang Q, Hu C, Upasani S, et al. Agentic Context Engineering: Evolving Contexts for Self-Improving Language Models. ICLR, 2026.
33. Ouyang S, Yan J, Hsu I, et al. ReasoningBank: Scaling Agent Self-Evolving with Reasoning Memory. ICLR, 2026.
34. Li Y, Yang J, Zheng Z, et al. APEX: Autonomous Policy Exploration for Self-Evolving LLM Agents. arXiv:2605.21240, 2026.
35. Ni J, Liu Y, Liu X, et al. Trace2Skill: Distill Trajectory-Local Lessons into Transferable Agent Skills. arXiv:2603.25158, 2026.
36. Bai Z, Li S, Huang T, Karlsson B F. PRACTICE: From Experience to Expertise in Self-Evolving Embodied Agents. arXiv:2608.30760, 2026.
37. Li Y, Miao Y, Shen Y, Liu Y. PANDO: Efficient Multimodal AI Agents via Online Skill Distillation. arXiv:2605.24785, 2026.
38. Xiao Y, Sun Y, Wu H, et al. PILOT in the Loop: Live Self-Improvement for Long-Horizon Agents. arXiv:2608.26530, 2026.
39. Dai Z, He S, Li H, et al. Metis: Bridging Text and Code Memory for Self-Evolving Agents. arXiv:2606.24151, 2026.
40. Wei T, Shi Z, Lin M, et al. Evo-Harness: Context-to-Harness Skill Compilation for Self-Evolving Agents. arXiv:2608.15071, 2026.
41. Wang P, Ma Z, Chang Y, et al. Self-Evolving Embodied Agents via Skill-Harness Evolution. arXiv:2608.11350, 2026.
42. Chen J, Song Z, Liu J, et al. DecoEvo: Score-Decoupled Co-Evolution of Solver and Rubric-Generator Skills in Text Space. arXiv:2607.25675, 2026.
43. Wu Y, Zhang J, Shi J, et al. HarnessDev: Can LLMs Create and Evolve Their Own Agent Harness? arXiv:2609.01437, 2026.
44. Wu Y, Zhang J, Shi J, et al. ASPIRE: Can Models Self-Evolve from Vague Goals? arXiv:2608.31111, 2026.
45. Shang F, Yang Y. Hypothesis-Driven Skill Optimization for LLM Agents. arXiv:2606.22330, 2026.
46. Zhang X, Cui Y, Wang G, et al. Library Drift: Diagnosing and Fixing a Silent Failure Mode in Self-Evolving LLM Skill Libraries. arXiv:2605.19576, 2026.
47. Lin M, Wu J, Wang Z, et al. Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents. arXiv:2605.30621, 2026.
48. OpenAI, Thrive Holdings. Building Self-Improving Tax Agents with Codex. Engineering Case Study, 2026.
49. Jiang S, Ma L, Hong Z, et al. SEA-Eval: A Benchmark for Evaluating Self-Evolving Agents beyond Episodic Assessment. arXiv:2604.08988, 2026.
50. Zheng C, Xue C, Liang B, Yang J, Zhang C. SEAGym: An Evaluation Environment for Self-Evolving LLM Agents. arXiv:2606.17546, 2026.
51. Wang R, Lehman J, Clune J, Stanley K O. Paired Open-Ended Trailblazer (POET): Endlessly Generating Increasingly Complex and Diverse Learning Environments and Their Solutions. arXiv:1901.01753, 2019.
52. Liu X, Bai Z, Ci H, Ma K Y, Shou M Z. World-VLA-Loop: Closed-Loop Learning of Video World Model and VLA Policy. arXiv:2602.06508, 2026.
53. Xiao W, Xie J, Zhang T, et al. ENPIRE: Agentic Robot Policy Self-Improvement in the Real World. arXiv:2606.19980, 2026.
54. Chen S, Lin S, Shi Y, et al. SWE-Exp: Experience-Driven Software Issue Resolution. arXiv:2507.23361, 2026.
55. Zhang H, Zhang S, Li K, et al. Self-Harness: Harnesses That Improve Themselves. arXiv:2606.09498, 2026.
56. Robeyns M, Szummer M, Aitchison L. A Self-Improving Coding Agent. ICLR Workshop on Scaling Self-Improving Foundation Models, 2025.
57. Wang W, Piękos P, Nanbo L, et al. Huxley-Gödel Machine: Human-Level Coding Agent Development by an Approximation of the Optimal Self-Improving Machine. ICLR, 2026.
58. Li J, Lai Y, Li W, et al. Agent Hospital: A Simulacrum of Hospital with Evolvable Medical Agents. arXiv:2405.02957, 2025.
59. He Y, Liu J, Hu Z, et al. EvoClinician: A Self-Evolving Agent for Multi-Turn Medical Diagnosis via Test-Time Evolutionary Learning. arXiv:2601.22964, 2026.
60. Fan L, Dai P, Deng Z, et al. Evolving Medical Imaging Agents via Experience-Driven Self-Skill Discovery. arXiv:2603.05860, 2026.
61. Zhu Y, Wang Z, Qi Y, et al. HealthFlow: Automating Electronic Health Record Analysis via a Strategically Self-Evolving Multi-Agent Framework. npj Digital Medicine, 2026.
62. Qian Z, Lei J, Wang Y, Cao N. HypoForge: A Self-Improving Multi-Agent Framework for Automated Hypothesis Generation and Testing via Scientific Skill Learning. arXiv:2608.25770, 2026.
63. Lu J, Kong Z, Wang Y, et al. Beyond Static Tools: Test-Time Tool Evolution for Scientific Reasoning. arXiv:2601.07641, 2026.
64. Zhang Y, Cheng X, Liu T, Du Y, Jin W. DrugSAGE: Self-Evolving Agent Experience for Efficient State-of-the-Art Drug Discovery. arXiv:2605.15461, 2026.
65. Hebbar P, Manawat Y, Verboomen S, et al. SIA: Self Improving AI with Harness and Weight Updates. arXiv:2605.27276, 2026.
66. Qu A, Zheng H, Zhou Z, et al. CORAL: Towards Autonomous Multi-Agent Evolution for Open-Ended Discovery. arXiv:2604.01658, 2026.
67. Du Y, Yu B, Liu T, et al. Accelerating Scientific Discovery with Autonomous Goal-Evolving Agents. arXiv:2512.21782, 2026.
68. Meta Engineering. Capacity Efficiency at Meta: How Unified AI Agents Optimize Performance at Hyperscale. 2026.
69. Anthropic. How We Built Our Multi-Agent Research System. 2025.
70. Moonshot AI. Kimi K3: Open Frontier Intelligence. 2026.
71. Alibaba Cloud. Alibaba Unveils Qwen3.8-Max. 2026.
72. OpenAI. GPT-5.6: Frontier Intelligence That Scales with Your Ambition. 2026.
73. Patwardhan T, Dias R, Proehl E, et al. GDPval: Evaluating AI Model Performance on Real-World Economically Valuable Tasks. ICLR, 2026.
74. Phan L, Gatti A, Han Z, et al. Humanity's Last Exam. arXiv:2501.14249, 2025.
75. DeepSeek-AI, Liu A, Mei A, et al. DeepSeek-V3.2: Pushing the Frontier of Open Large Language Models. arXiv:2512.02556, 2025.
76. Moshkov I, Hanley D, Sorokin I, et al. AIMO-2 Winning Solution: Building State-of-the-Art Mathematical Reasoning Models with OpenMathReasoning Dataset. arXiv:2504.16891, 2025.
77. Penedo G, Kydlíček H, Allal L B, et al. The FineWeb Datasets: Decanting the Web for the Finest Text Data at Scale. NeurIPS, 2024.
78. Arora R K, Wei J, Soskin Hicks R, et al. HealthBench: Evaluating Large Language Models Towards Improved Human Health. arXiv:2505.08775, 2025.
79. Wu Z, Zhang L, Wang T, et al. EDIT: Evidence-Diagnosed Intervention Training for Rule-Faithful LLM Grading. arXiv:2606.06350, 2026.
80. Zeng X, Chen Y, Liu L, et al. Teaching LLM to Be Persuasive: Reward-Enhanced Policy Optimization for Alignment from Heterogeneous Rewards. ACL Industry Track, 2026.
