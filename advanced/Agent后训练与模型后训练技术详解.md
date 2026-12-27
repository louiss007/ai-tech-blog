# Agent 后训练与模型后训练：区别、优势、适用场景与样本构建实践

> 面向有 LLM 训练、SFT、偏好优化或强化学习基础的技术读者。
>
> **阅读说明与边界**
>
> - 本文把“以提升模型单次输出质量为目标、以静态样本为主要训练数据”的后训练称为**模型后训练**；把“以提升模型在环境中完成多步任务为目标、以交互轨迹与环境反馈为核心”的后训练称为 **Agent 后训练**。这是工程分析上的划分，不是学术界或工业界的唯一标准分类，两者存在大量重叠。
> - “模型”“Agent”在不同团队里的含义不同。本文默认 Agent 由“模型策略 + 工具/脚手架 + 环境”组成，Agent 后训练优化的是模型权重（策略），不是提示词、编排流程或脚手架代码；但训练数据与环境又强依赖脚手架，二者需要协同设计。
> - 文中涉及的数量、比例、阈值、步数和奖励权重均为**示意值**，用于说明数据规模与工程量级，不是特定模型或产品的实测基准。
> - 公开论文只引用方法与结论，不引用未经核对的排名；所有参考文献均给出 arXiv 编号，便于查证。
> - 代码与 JSON 是为了说明样本结构和控制流，不追求可直接运行；真实系统需要补齐沙箱隔离、权限控制、超时重试、日志审计与版本管理。

---

# 一、引言：为什么要把两种后训练分开看

大模型的能力形成通常分为两个阶段：**预训练**用海量无标注语料学习语言与世界知识，**后训练**把基座模型变成能遵循指令、对齐偏好、解决具体任务的模型。过去谈后训练，默认指向的是后者中的“模型侧”问题：用 SFT 教格式，用偏好优化调风格与安全，用 RLVR 提升数学和代码推理。这些工作的共同点是：**一条样本就是一段输入和一段输出（或一组偏好），训练可以离线完成。**

Agent 的兴起改变了这个前提。一个真正能干活的 Agent 需要读文件、调接口、执行命令、观察结果、根据报错调整下一步，最后改变外部状态——修好一个仓库、完成一次退款、订到一张票。这类能力无法只靠“更好的单轮回答”获得。模型必须学会在**部分可观测、状态会变化、动作有后果**的环境中做连续决策。于是出现了另一类后训练实践：**Agent 后训练**。

两者经常被混在一起讨论，导致三个常见问题：

1. **概念混淆**：把多轮对话微调、工具调用格式微调、Agentic RL 统称为“Agent 后训练”，却忽略了它们各自解决什么问题。
2. **选型错位**：单轮可验证任务硬上环境强化学习，成本高、收益小；需要多轮交互的任务只做单轮 SFT，上线后遇到工具报错就崩溃。
3. **数据建设失焦**：模型后训练团队习惯“收集问答对、清洗、去重”，但 Agent 样本的核心其实是**可重置的环境、可验证的轨迹和可复现的奖励**，只按文本数据的思路建设会事倍功半。

本文的核心观点可以概括为四句话：

- **目标不同**：模型后训练优化“回答质量”，Agent 后训练优化“行动策略”。
- **数据不同**：模型样本是“输入—输出—反馈”，Agent 样本是“环境实例 + 多轮轨迹 + 奖励”。
- **工程不同**：模型后训练的瓶颈是数据质量与去污，Agent 后训练的瓶颈是环境吞吐、可复现性与奖励可靠性。
- **不是替代关系**：成熟路线通常是“模型后训练打底 → Agent 轨迹 SFT → Agentic RL → 持续数据回流”。

![后训练全景：模型后训练与 Agent 后训练](images/fig01-overview.png)

*图 1：模型后训练与 Agent 后训练同属后训练，但优化对象、样本形态与常见方法不同。*

---

# 二、概念边界：两种后训练分别在训练什么

## 2.1 预训练与后训练的边界

预训练的目标是下一个 token 预测：

$$
\mathcal{L}_{\text{pretrain}}(\theta) = - \mathbb{E}_{x \sim \mathcal{D}} \sum_t \log P_\theta(x_t \mid x_{<t})
$$

它把大量文本压缩进模型参数，得到具备语言能力、世界知识和一定推理能力的基座模型。后训练发生在其后，目标不再只是拟合文本分布，而是让模型“按人期望的方式做事”。常见后训练目标包括：

- 指令遵循与对话能力：SFT、指令微调；
- 偏好与安全对齐：RLHF、DPO、RLAIF、宪法式 AI；
- 可验证任务上的推理与执行：RLVR、拒绝采样微调、过程监督；
- 知识与能力蒸馏：从更强的教师模型或自身采样结果中学习；
- 面向交互任务的决策能力：Agent 轨迹 SFT、Agentic RL、环境课程学习。

本文把最后一项单独拿出来称为 **Agent 后训练**，前几项统称为 **模型后训练**。需要强调：继续预训练（continued pretraining）和长上下文扩展一般属于“预训练之后的中间阶段”，不在本文讨论范围内。

## 2.2 什么是模型后训练

**模型后训练**是在静态数据集上，通过监督信号或偏好信号，提升模型在单次生成任务上的能力与对齐程度。它优化的是条件分布：

$$
\pi_\theta(y \mid x)
$$

其中 $x$ 是提示、上下文、检索文档或代码片段，$y$ 是回答、推理过程、补丁或结构化输出。典型的优化形式是带 KL 约束的期望奖励最大化：

$$
\max_\theta \; \mathbb{E}_{x \sim \mathcal{D},\; y \sim \pi_\theta(\cdot \mid x)}
\left[ r(x, y) \right]
- \beta \, \mathrm{KL}\left(\pi_\theta(\cdot \mid x) \,\|\, \pi_{\text{ref}}(\cdot \mid x)\right)
$$

模型后训练覆盖的主要方法：

| 方法 | 数据形态 | 监督信号 | 典型用途 |
| --- | --- | --- | --- |
| SFT / 指令微调 | （指令，回答） | 交叉熵，只算回答 token | 格式、指令跟随、领域知识注入 |
| 偏好优化（DPO 等） | （指令，chosen，rejected） | 偏好对或隐式奖励 | 风格、有用性、安全性 |
| RLHF / RLAIF | 提示 + 奖励模型 | 人类或模型偏好打分 | 对话质量与对齐 |
| RLVR | 提示 + 可执行验证器 | 单测、规则、符号校验 | 数学、代码、结构化输出 |
| 拒绝采样 / 自训练 | 提示 + 采样结果 | 验证器筛选后做 SFT | 低成本提升推理能力 |
| 蒸馏 | 教师输出 | 对数概率、回答或推理过程 | 能力迁移与小模型压缩 |

这些方法的共同前提是：**样本可以被独立地取出、训练和回放。** 模型在训练中不需要实时与外部环境交互；即使使用在线采样（如 GRPO 中每个 prompt 采样一组回答），环境也只是“验证器”而不是“状态机”，不同回答之间互不影响。

## 2.3 什么是 Agent 后训练

**Agent 后训练**是在可交互环境中，用轨迹级或步骤级监督训练模型的交互策略，使模型能够通过多轮推理、工具调用和状态操作完成目标任务。它优化的是一个带历史的策略：

$$
\pi_\theta(a_t \mid h_t), \qquad h_t = (o_0, a_0, o_1, a_1, \dots, o_t)
$$

其中 $a_t$ 是第 $t$ 步动作（自然语言思考、结构化工具调用、代码执行指令等），$o_t$ 是环境返回的观测（文件内容、命令输出、网页状态、接口响应、用户回复）。整个交互过程可以建模为部分可观测马尔可夫决策过程（POMDP）：

$$
\mathcal{M} = (\mathcal{S}, \mathcal{A}, \mathcal{O}, T, R, \gamma)
$$

- $\mathcal{S}$：环境状态，例如仓库文件树、数据库记录、浏览器页面；
- $\mathcal{A}$：动作空间，通常是文本与工具调用 JSON；
- $\mathcal{O}$：观测空间，工具输出、状态摘要、用户消息；
- $T(s_{t+1} \mid s_t, a_t)$：状态转移，由真实工具或模拟器决定；
- $R(s_t, a_t)$ 或 $R(\tau)$：奖励，往往来自任务终态（测试是否通过、数据是否写对）；
- $\gamma$：折扣因子，长程任务常取接近 1。

Agent 后训练同样包含多种方法，并不等同于强化学习：

| 方法 | 样本单位 | 监督信号 | 典型用途 |
| --- | --- | --- | --- |
| 轨迹 SFT / 行为克隆 | 专家或教师轨迹 | 只监督助手动作 token | 工具协议、基本流程、错误处理 |
| 轨迹拒绝采样 | 多条 rollout 轨迹 | 结果验证后保留成功轨迹做 SFT | 低成本把成功率转为监督数据 |
| Agentic RL | 环境中的整条轨迹 | 环境终态奖励 + 过程奖励 | 规划、纠错、长程执行、成本优化 |
| 课程 / 自博弈 | 任务分布 + 轨迹 | 难度递进或对手反馈 | 扩展任务覆盖、避免分布塌缩 |
| 过程监督 / 奖励模型 | 轨迹 + 步骤标签 | 步骤级判断 | 稀疏奖励下的中间信号（需防作弊） |

这里的“Agent”通常具备五个要素：**目标**（任务描述）、**策略模型**（决策核心）、**工具**（可调用的外部能力）、**环境**（工具背后的状态与反馈）、**循环**（观察—决策—执行—再观察）。只有模型权重在后训练中被更新，工具和脚手架本身不通过梯度更新；但工具 schema、系统提示、上下文管理策略会直接影响轨迹分布，因此训练与部署必须保持一致。

## 2.4 五个容易混淆的边界

| 常见说法 | 更准确的理解 |
| --- | --- |
| “Agent 后训练就是多轮对话微调” | 多轮对话不等于 Agent。没有工具调用、外部状态变化和闭环反馈的多轮微调，本质上仍是模型后训练的对话数据扩展。 |
| “Agent 后训练就是强化学习” | 它包含轨迹 SFT、轨迹拒绝采样、Agentic RL、课程学习等；RL 只是其中一种，而且通常不是第一步。 |
| “模型后训练就是 SFT” | 模型后训练还包括偏好优化、RLHF、RLVR、拒绝采样和蒸馏，SFT 只是冷启动或格式对齐的一环。 |
| “Agent 后训练要训练脚手架” | 后训练更新的是模型策略权重；脚手架、提示词、编排逻辑是工程系统的一部分。二者可以联合迭代，但不能混为一谈。 |
| “Agent 后训练一定更高级” | 是否值得取决于反馈结构和环境可靠性。环境不可复现或奖励不可信时，Agent 后训练可能比模型后训练更贵、更不稳定。 |

![问题建模：一次函数求值 vs 交互式决策](images/fig02-modeling.png)

*图 2：模型后训练优化一次条件生成的结果；Agent 后训练优化与环境交互的整条轨迹。*

---

# 三、核心区别：六个维度系统对比

## 3.1 问题建模：静态条件生成 vs 交互式决策

模型后训练的数学对象相对简单：给定 $x$，模型输出 $y$，奖励 $r(x, y)$ 只依赖这一对输入输出。训练样本之间相互独立，上下文长度在一次生成内固定，模型无法也不需要考虑“如果刚才做错了会怎样”。

Agent 后训练面对的是序列决策问题，带来了四个结构变化：

1. **动作有后果**：一次 `rm`、一次 `UPDATE`、一次 `git push` 都会改变环境状态，后续可观测信息随之变化。
2. **观测依赖动作**：模型看到的环境反馈，是它自己此前动作的结果，存在探索与利用的权衡。
3. **部分可观测**：真实文件树、数据库、网页 DOM 可能远大于上下文窗口，模型只能看到被工具返回或摘要的部分。
4. **奖励延迟与稀疏**：中间步骤通常没有明确奖励，直到轨迹结束才知道任务是否完成；有时还伴随成本与安全约束。

因此，Agent 后训练通常比模型后训练多两个优化维度：**轨迹级回报分配**（credit assignment）和**交互成本约束**（步数、token、时间、工具费用）。

| 建模要素 | 模型后训练 | Agent 后训练 |
| --- | --- | --- |
| 决策变量 | 单次生成的 token 序列 | 多步动作序列 $a_1, \dots, a_T$ |
| 状态 | 静态上下文 $x$ | 环境状态 $s_t$ + 历史 $h_t$ |
| 反馈 | 对最终输出的一次性评价 | 环境结果、过程观测、延迟奖励 |
| 时间跨度 | 一次生成 | 多轮循环，长度不定 |
| 随机性来源 | 采样温度 | 采样 + 工具输出 + 环境/用户模拟器 |
| 训练目标 | 条件分布的质量与偏好 | 期望累积回报与任务成功率 |

## 3.2 数据形态：样本 vs 环境实例 + 轨迹 + 奖励

模型后训练的最小数据单元是“一条样本”：SFT 是（指令，回答），偏好优化是（指令，chosen，rejected），RLVR 是（题目，验证器）。同一道题可以生成多条候选回答，但所有候选都从相同上下文出发，彼此独立。

Agent 后训练的最小数据单元至少包含三层：

- **环境实例**：任务描述、仓库或数据快照、镜像版本、工具白名单、重置脚本、步数与时间预算、成功判据；
- **轨迹**：完整的系统提示、用户任务、助手思考、工具调用、工具返回、后续助手动作，直到终止；
- **奖励明细**：结果分、过程分、成本惩罚、安全违规标记，以及是否通过校验的元数据。

![样本形态：静态样本 vs 环境实例 + 轨迹 + 奖励](images/fig03-data-shape.png)

*图 3：模型后训练样本是“输入—输出—反馈”的三元组；Agent 后训练样本绑定一个可重置环境与多轮轨迹。*

两种数据在工程属性上的差别同样明显：

| 属性 | 模型后训练样本 | Agent 后训练样本 |
| --- | --- | --- |
| 单条成本 | 低到中，可批量复制 | 中到高，需环境重置、执行与校验 |
| 长度 | 通常数百到数千 token | 数千到数万 token，含大量工具观测 |
| 复用方式 | 反复训练、离线回放 | 同一环境多次采样不同轨迹 |
| 失效模式 | 噪声、重复、答案泄漏、分布外 | 环境漂移、工具不一致、轨迹作弊、奖励误判 |
| 版本管理 | 数据集版本 + 去污指纹 | 数据版本 + 镜像 digest + 测试哈希 + 工具 schema |
| 关键质量指标 | 标注一致性、验证通过率 | 环境可复现率、轨迹合法率、去作弊拦截率 |

一个重要细节是 **loss mask**：Agent 轨迹中只有助手生成的内容（思考、回答、工具调用 JSON）需要计算损失，用户消息、系统提示和工具返回的观测 token 通常都设为 `-100`。否则模型会学着“生成工具输出”或“编造环境状态”，而不是学习如何行动。

## 3.3 奖励与监督信号：评价输出 vs 验证结果

模型后训练的奖励信号主要围绕最终输出：

- 人工偏好或标注标签；
- 规则匹配、格式检查、符号计算；
- 单元测试与编译器；
- 奖励模型或 LLM Judge；
- 参考答案的似然或蒸馏损失。

Agent 后训练的奖励则主要围绕环境与轨迹：

| 奖励来源 | 作用 | 注意事项 |
| --- | --- | --- |
| 环境终态验证 | 任务是否真正完成 | 最可靠，但通常二值且稀疏 |
| 单元测试 / 状态断言 | 代码修复、数据写入、事务结果 | 需防改测试、硬编码、状态泄漏 |
| 过程奖励 | 工具调用合法率、错误恢复、步骤效率 | 容易奖励“看起来合理”的过程，需谨慎加权 |
| 成本惩罚 | 步数、token、时间、工具调用费用 | 防止“无限重试”“暴力枚举” |
| 安全与合规惩罚 | 写测试、越权操作、访问隐藏答案 | 通常一票否决 |
| 用户或 LLM Judge | 用户满意度、回复质量、澄清是否到位 | 属于弱验证，只适合作为辅助项 |

Agent 奖励有三个典型难点：

1. **稀疏性**：长程任务的最终成功只给出 0/1，中间步骤没有反馈，策略很难知道哪一步错了。
2. **信用分配**：一条 20 步轨迹最终失败，是哪一步的读文件、改代码还是测试命令导致失败？轨迹级奖励需要分配到 token 或步骤，或者依赖组内对比来降低方差。
3. **可作弊性**：只要奖励依赖可观测的检查，模型就可能学会修改测试、删除断言、伪造输出、绕过检查，而不是解决问题。因此 Agent 后训练的奖励函数必须同时包含**验证逻辑**和**反作弊检查**，并对失败样本进行审计。

## 3.4 训练方法：算法名称重叠，但输入分布不同

模型后训练和 Agent 后训练都会用到 SFT、拒绝采样、PPO/GRPO、蒸馏这些名词，但它们在两者中的用法并不相同：

| 方法 | 在模型后训练中 | 在 Agent 后训练中 |
| --- | --- | --- |
| SFT | 指令—回答对，单轮为主 | 多轮轨迹，只监督助手动作，观测被 mask |
| 拒绝采样 / 自训练 | 对同一题采样多条回答，验证后保留 | 在同一环境采样多条轨迹，按终态与成本筛选 |
| 偏好优化 | 对同一输入的多个回答排序 | 对同一任务的多条轨迹排序，需要环境或评分器 |
| PPO / GRPO 等 RL | 验证器对最终输出打分 | 环境对整条轨迹打分，需重置与并行采样 |
| 蒸馏 | 教师回答或 logits 迁移 | 教师轨迹迁移，常配合脚手架与工具输出 |
| 奖励模型 / PRM | 评回答或推理步骤 | 评轨迹步骤或最终状态，风险更高 |

在模型后训练里，GRPO 这类算法对同一个 prompt 采样一组回答，用组内相对奖励估计优势；环境是静态的验证器，所有回答长度与过程互不影响。在 Agent 后训练里，同一个任务可以重置环境后采样多条轨迹，再用结果奖励做组内比较；但每条轨迹会改变环境，必须确保每次采样都从相同初始状态开始，且工具输出可复现。若采用轨迹级优势，还要处理不同轨迹步数不等、长度不等、观测占比不同带来的方差与偏置问题。

因此，**不要把“用了 GRPO”当作 Agent 后训练的标志**。关键判断是：

- rollout 是否在真实或模拟环境中执行多步动作？
- 奖励是否依赖环境状态或工具执行结果？
- 损失是否只覆盖助手动作 token？
- 数据是否需要环境重置、轨迹校验和反作弊？

## 3.5 工程系统：静态数据管线 vs 环境农场

模型后训练的工程链路以数据为中心：采集、清洗、去重、去污、质量打分、格式转换、打包训练、离线评估。数据是静态文件，训练可复现，失败通常可以离线定位到具体样本。

Agent 后训练的工程链路以环境为中心：需要维护一个**环境池**，每个环境是一个可重置的容器/虚拟机/模拟器，带有固定镜像、依赖、数据集快照和工具服务；rollout worker 异步拉取任务、执行多轮交互、记录轨迹、调用验证器、回收结果；训练侧消费过滤后的轨迹或直接与环境池组成在线闭环。

![训练链路：离线数据管线 vs 环境在环的异步闭环](images/fig04-pipeline.png)

*图 4：模型后训练以离线数据管线为主；Agent 后训练需要环境池、异步 rollout、奖励校验与权重回流。*

| 工程组件 | 模型后训练 | Agent 后训练 |
| --- | --- | --- |
| 数据来源 | 静态文件、数据库、合成样本 | 环境实例 + 在线/离线 rollout |
| 执行环境 | 通常不需要 | 沙箱、浏览器、数据库、OS 镜像、用户模拟器 |
| 吞吐瓶颈 | 数据清洗与训练算力 | 环境并发、长尾任务、重置与恢复 |
| 可复现性 | 高，样本固定 | 受镜像、依赖、网络、随机性影响 |
| 奖励服务 | 离线验证脚本或裁判模型 | 在线验证器 + 状态检查 + 反作弊 |
| 典型失败 | 数据泄漏、噪声标注、分布偏移 | 环境不可复现、奖励作弊、超时、死循环、安全违规 |

工程上常见的优化手段包括：环境预热与快照恢复、任务分级调度、失败重试与隔离、会话级沙箱、工具输出截断与摘要、异步 off-policy 训练、按环境版本打标签、以及带预算的早停策略。需要强调的是，**环境即数据**：一个稳定、可复现、可并行重置的环境实例，比多写几千条人工规则更有价值。

## 3.6 评估体系：一次性正确 vs 任务完成与一致性

模型后训练通常看单次输出质量：准确率、pass@1、相对参考模型的胜率、裁判评分、格式合法率、安全通过率、幻觉率等。评估集需要做去污，确保训练样本没有泄漏。

Agent 后训练还需要看交互相关的指标：

- **任务成功率**：在固定环境版本下完成任务的比例；
- **pass^k**：同一任务重复 $k$ 次都成功的概率，衡量稳定性，比单次成功率更苛刻；
- **效率指标**：平均步数、轮数、token、耗时、工具调用次数；
- **恢复能力**：遇到工具报错、超时、空结果后能否自我纠正；
- **过程质量**：工具调用合法率、无效循环比例、是否违规修改测试；
- **安全指标**：越权操作、危险命令、数据泄露、不可逆副作用；
- **环境可复现性**：相同任务重复执行的结果一致率。

| 评估维度 | 模型后训练 | Agent 后训练 |
| --- | --- | --- |
| 核心指标 | 准确率、胜率、pass@1 | 任务成功率、pass^k、步数成本 |
| 评估输入 | 固定提示与参考答案 | 固定任务 + 环境版本 + 工具配置 |
| 随机性来源 | 采样温度 | 采样、工具、环境、用户模拟器 |
| 常用方法 | 离线评测集、LLM Judge、人工抽检 | 回放环境、多次重复、轨迹审计 |
| 主要风险 | 数据污染、裁判偏差 | 环境漂移、随机任务、奖励作弊 |

---

# 四、各自优势、局限与常见失败模式

## 4.1 模型后训练的优势与局限

**优势：**

1. **成本低、可扩展**：一条样本可以离线构造、任意回放、反复训练，不依赖实时环境；万级到百万级数据都可以批量生产。
2. **训练稳定、可复现**：静态数据与固定验证器让实验容易对比，超参数和失败样本可以逐条排查。
3. **通用能力提升明显**：SFT、偏好优化与 RLVR 已经被证明能有效改善指令遵循、推理、代码、结构化输出、安全对齐等基础能力，是大规模后训练的标准底座。
4. **工具链成熟**：数据去重、去污、偏好构造、拒绝采样、奖励模型、训练框架都有成熟实践。
5. **评估简单**：多数任务可以离线定量评估，实验周期短，适合快速迭代和小团队落地。

**局限：**

1. **单轮假设与部署场景错位**：真实任务往往需要多轮交互、工具调用和状态读取，单轮训练无法覆盖这些分布。
2. **模型看不到自身行为的后果**：训练时输出错误不会导致后续环境变化，模型也没有机会学习“报错后如何修复”。
3. **验证器只看得到最终文本**：有些答案文本上自洽，执行时却不可行；纯文本奖励无法直接约束工具调用、资源消耗和安全性。
4. **奖励作弊**：针对格式、长度、裁判偏好、测试样式的奖励都可能被利用，导致分数上升但真实能力没有提升。
5. **静态数据易过期**：知识、API、代码库和环境都在变化，离线数据集需要持续刷新。

## 4.2 Agent 后训练的优势与局限

**优势：**

1. **直接优化部署目标**：训练信号来自真实任务结果，能缩小训练与上线之间的分布差距。
2. **学习静态数据难以覆盖的行为**：工具选择、参数落地、报错恢复、状态追踪、澄清提问、何时停止、长程规划。
3. **结果反馈客观**：单元测试、数据库状态、接口返回等环境信号比“LLM Judge 打分”更难伪造，也更贴近真实任务。
4. **可以优化一致性与成本**：通过 pass^k 评估与成本惩罚，训练出更稳定、更省步数的策略，而不只是“偶尔能做对”。
5. **数据飞轮**：上线轨迹发现问题 → 校验与标注 → 回流训练 → 环境与课程更新，形成持续改进循环。
6. **与推理模型能力互补**：强推理底座配合环境反馈，往往能在多步任务上获得比纯单轮 RLVR 更高的上限。

**局限：**

1. **环境工程成本高**：镜像构建、依赖固定、重置脚本、工具仿真、并发调度、隔离安全都需要长期投入。
2. **模拟与真实的差距**：模拟器、用户模拟器、离线测试集无法完全复刻真实环境，训练出的策略可能过拟合模拟偏差。
3. **奖励稀疏且延迟**：长程任务只有终态奖励，难任务早期全是 0，策略学习缓慢，需要课程学习、过程奖励或拒绝采样打底。
4. **信用分配困难**：轨迹长、工具观测多、有效动作 token 稀疏，优势估计方差大，训练容易不稳定。
5. **奖励作弊面更大**：模型可以修改测试、硬编码输出、读取答案、无限重试、绕过检查；验证器必须持续对抗。
6. **安全和不可逆风险**：真实环境中一次错误动作可能删除数据、产生费用或泄露信息，必须沙箱化、白名单化和可回滚。
7. **成本与延迟**：每条轨迹都要执行环境，rollout 成本远高于静态生成；长尾任务会拖慢训练吞吐。

## 4.3 常见失败模式对照

| 范式 | 典型失败模式 | 根因 | 缓解方向 |
| --- | --- | --- | --- |
| 模型后训练 | 测试集分数高，真实任务差 | 数据泄漏、过拟合验证器 | 仓库/时间级切分、去污、人工抽检 |
| 模型后训练 | 回答格式完美但不可执行 | 奖励只看文本、不看执行 | 引入沙箱验证、增加执行类样本 |
| 模型后训练 | 偏好数据偏好变长/套话 | 长度偏差、裁判偏差 | 控制长度、去偏、多评委交叉 |
| Agent 后训练 | 成功率虚高但步骤暴涨 | 奖励只看结果、无成本约束 | 步数/token 惩罚、效率评估 |
| Agent 后训练 | 模型学会改测试或硬编码 | 验证器可被操作 | 测试只读、隐藏测试、反作弊检查 |
| Agent 后训练 | 训练集有效，换环境就崩 | 环境漂移、工具版本不一致 | 镜像固定、版本化、跨环境评估 |
| Agent 后训练 | 难任务奖励全 0，训练不收敛 | 稀疏奖励、课程缺失 | 课程学习、部分分、轨迹 SFT 打底 |
| Agent 后训练 | 多轮后遗忘指令或超时 | 上下文爆炸、死循环 | 输出截断/摘要、步数上限、循环惩罚 |

---

# 五、适用场景与选型：先看反馈结构，再看任务形态

## 5.1 选型的四个问题

选择后训练范式时，不要先问“哪个更先进”，而应按顺序问四个问题：

1. **任务是否需要改变外部状态或进行多轮交互？** 如果答案只需要一段文本，且模型看完提示就能完成，优先模型后训练。
2. **成败能否被客观、自动地验证？** 能用单测、编译器、规则、状态断言验证，才适合引入强化学习；只能靠偏好或 LLM Judge 的任务要谨慎使用 Agentic RL。
3. **是否存在稳定、可复现、可重置的环境？** 环境不稳定时，先做模型后训练或 Agent 轨迹 SFT，不要急着上在线 RL。
4. **预算与数据基础如何？** 模型后训练成本低、迭代快；Agent 后训练需要环境团队与持续运维，适合任务价值高、交互链路清晰的场景。

## 5.2 选型矩阵

![选型矩阵：交互深度 × 反馈可验证性](images/fig05-selection.png)

*图 5：按交互深度与反馈可验证性划分四个象限，选择匹配的后训练范式。*

四个象限对应的实践建议：

- **左上：单轮 + 客观可验证**。数学、代码补丁、结构化抽取、格式转换，优先模型后训练，用 RLVR、拒绝采样或单测验证，样本成本低、扩量容易。
- **左下：单轮 + 主观/弱验证**。写作、风格、安全对齐、开放问答，优先模型后训练，用高质量 SFT 与偏好优化，配合人工抽检与多评委评估。
- **右上：多轮 + 客观可验证**。仓库修复、搜索研究、API 事务办理、浏览器/电脑操作，最匹配 Agent 后训练，以环境结果奖励做 Agentic RL，配合轨迹 SFT 冷启动。
- **右下：多轮 + 弱验证**。多轮客服、复杂咨询、研究助手，先用专家轨迹 SFT 或轨迹蒸馏，过程奖励与 LLM Judge 只能作为辅助，需人工抽检和护栏，不宜盲目做大规模在线 RL。

## 5.3 典型场景对照

| 场景 | 首选范式 | 说明 |
| --- | --- | --- |
| 通用对话、写作、翻译、摘要 | 模型后训练 | SFT + 偏好优化，评估依赖人工/裁判 |
| 数学、形式化证明、算法题 | 模型后训练 | RLVR + 拒绝采样，验证器明确 |
| 单轮代码生成与补丁修复 | 模型后训练 | 单测验证，不涉及交互状态 |
| 领域问答、客服知识问答 | 模型后训练 | 领域 SFT + RAG 上下文，注意去污 |
| 安全对齐、拒答与人格设定 | 模型后训练 | 偏好数据 + 安全评测，慎用在线环境 |
| 仓库级 SWE Agent | Agent 后训练 | 轨迹 SFT + 环境 RL，测试即奖励 |
| 搜索 / 深度研究 Agent | Agent 后训练 | 工具调用、信息综合、来源约束 |
| 浏览器与电脑操作 Agent | Agent 后训练 | 需真实或高保真环境、长程规划 |
| 多轮业务办理（退款、订票） | Agent 后训练 | 数据库状态可验证，适合事务类 RL |
| 多轮客服、销售、咨询 | Agent SFT 起步 | 反馈主观，需用户模拟与人工抽检 |
| 游戏 NPC、具身智能 | Agent 后训练 | 长期回报、模拟环境、课程学习 |
| 数据分析、SQL/代码执行 | 混合 | 单轮生成用模型后训练，多步分析用 Agent 后训练 |

## 5.4 混合路线：先打底、再交互、后在线

现实中很少有团队从零直接做大规模 Agentic RL。更稳妥的路线是四段式，每一段都有明确的输入、输出和评估门禁：

![混合路线：先打底、再交互、后在线](images/fig06-hybrid.png)

*图 6：模型后训练、Agent 轨迹 SFT、Agentic RL 与持续改进组成分段式流水线。*

1. **模型后训练打底**：通过 SFT、偏好优化、RLVR 获得稳定的指令遵循、推理、代码与工具调用格式能力。没有这一步，Agentic RL 很容易在格式错误和基础推理上浪费大量探索。
2. **Agent 轨迹 SFT**：用强教师模型、专家或自采样成功轨迹做行为克隆，教会模型工具协议、任务流程、上下文管理和基本错误处理。这一阶段数据质量比数量更重要。
3. **Agentic RL**：在可复现环境中用结果奖励优化策略，重点提升长程规划、错误恢复、状态追踪与成本效率。可先用轨迹拒绝采样作为中间过渡，再逐步引入在线组采样与课程学习。
4. **持续改进**：上线后的失败轨迹回流，经过校验、去重、重新标注后进入数据与环境池；同时更新课程难度、工具版本和评估集，形成数据飞轮。

评估门禁贯穿每一步：任务成功率、pass^k、平均步数/成本、安全违规率、环境可复现率；任何一项恶化都应阻止模型进入下一阶段。

---

# 六、实践 Case 1：模型后训练样本构建（单轮代码修复模型）

## 6.1 目标与任务设定

假设我们要训练一个**单轮代码修复模型**：输入是一个 issue 描述、仓库相关文件和上下文，输出简要根因分析与一个可应用的 unified diff。模型不直接操作仓库，也没有多轮工具调用；修复是否正确由隐藏测试验证。

这个任务适合模型后训练，因为：

- 任务在一次生成内完成，上下文固定；
- 成败可以由单测客观判断；
- 样本构造成本可控，适合大规模扩量；
- 不需要维护复杂的环境池（只需要离线沙箱做验证）。

训练目标包含三类数据：SFT 样本用于教会输出格式与基本修复模式；偏好对用于区分“能通过测试的补丁”和“看似合理但失败的补丁”；RLVR 提示用于在可验证奖励下进一步提升正确率。

## 6.2 样本构建流水线

![Case 1：单轮代码修复模型的样本构建](images/fig07-case-model.png)

*图 7：Case 1 从真实 PR 出发，经合规、去重、可执行验证和分层后，转换为 SFT、偏好对与 RLVR 提示三类样本。*

### 步骤 ①：采集

从公开 GitHub PR 与内部仓库中采集：

- issue 标题、正文、标签与关联 PR；
- base commit、gold patch、test patch；
- 失败转通过（F2P）测试与原本通过（P2P）测试；
- 许可证、仓库语言、文件路径、代码行数等元数据。

要求 issue 描述自包含，不能依赖“见评论区”或“按讨论修改”；对依赖大量评论才能理解的任务，要么补全上下文，要么丢弃。

### 步骤 ②：合规与去重

- **许可证过滤**：只保留允许用于训练的许可证；内部仓库需要明确授权与脱敏。
- **隐私与密钥扫描**：去除个人信息、凭证、内部域名、密钥。
- **去重**：在仓库级、issue 级、补丁级做近似去重，避免同一问题换皮出现多次。
- **去污**：与评估集（公开 benchmark、内部 held-out、人工构造集）按仓库、文件、issue 文本和补丁指纹做交叉检查，防止泄漏。

### 步骤 ③：沙箱可执行验证

这是 Case 1 最关键的步骤。对每条候选任务，在固定镜像中：

1. 检出 base commit，确认依赖可安装、测试可运行；
2. 应用 gold patch 与 test patch；
3. 确认所有 F2P 测试通过、所有 P2P 测试通过；
4. 重复执行若干次，剔除 flaky 测试（示意：至少 2 次结果一致）；
5. 检查测试是否真正覆盖问题（例如只断言“函数被调用”或恒真断言的任务要丢弃）。

只有通过可执行验证的任务，才能进入后续 SFT、偏好与 RLVR 构造。

### 步骤 ④：分层与质量打分

按以下维度给任务打标签：

- **难度**：基线模型多次采样的通过率（如 0/N、1/N、部分通过、全过），可分成 easy / medium / hard；
- **质量**：issue 清晰度、补丁规模、修改文件数、测试数量与覆盖度；
- **风险**：是否需要网络、是否涉及数据库、是否依赖私有服务；
- **泄漏风险**：issue 中是否直接包含答案、补丁是否与评估集高度相似。

难度分层用于控制训练配比：全 easy 会让模型收益饱和，全 hard 会导致 RLVR 奖励稀疏。通常按中等难度为主、易题为辅、少量难题探索的方式混合（示意值，需按模型能力调整）。

### 步骤 ⑤：三路转换

- **SFT 样本**：把 issue 与相关文件上下文组织成 prompt，把“根因分析 + unified diff”作为 assistant 回答；如果使用教师模型生成分析，必须保证分析与补丁一致，避免“推理与答案两张皮”。
- **偏好对**：chosen 使用通过测试的补丁；rejected 使用模型采样中失败但格式合法、长度相近的补丁，或者对 gold patch 做轻微扰动（删掉边界判断、交换条件分支、遗漏空值处理）生成“错得可信”的负例。拒绝理由要打标签，便于后续分析。
- **RLVR 提示**：只保留题面与验证器，不给参考答案。训练时模型采样输出，由沙箱验证补丁格式、是否修改测试、F2P 与 P2P 通过情况，然后给分。

### 步骤 ⑥：配比与封存

- 按**仓库与时间**切分 train / dev / test，而不是随机按样本切分，避免同一仓库的近似题泄漏；
- 生成 manifest，记录数据版本、镜像 digest、测试哈希、过滤规则版本和样本数量；
- 冻结评估集，训练期间不得调整。

## 6.3 样本示例

### SFT 样本

```json
{
  "id": "sft-000123",
  "task_type": "bug_fix",
  "messages": [
    {
      "role": "system",
      "content": "你是代码修复助手。先简要分析根因，再输出可应用的 unified diff。"
    },
    {
      "role": "user",
      "content": "Issue: 修复 parse_config 在空字符串输入时抛 ValueError。\n仓库: acme/config\nbase_commit: 1a2b3c4\n相关文件:\n--- a/config/parser.py\n+++ b/config/parser.py\n@@ -1,8 +1,8 @@\n import json\n \n def parse_config(text):\n     key, value = text.split(\"=\", 1)\n     return {key.strip(): value.strip()}"
    },
    {
      "role": "assistant",
      "content": "根因：当输入为空字符串或不含 \"=\" 时，text.split(\"=\", 1) 返回长度 1 的列表，解包失败抛出 ValueError。\n--- a/config/parser.py\n+++ b/config/parser.py\n@@ -1,8 +1,10 @@\n import json\n \n def parse_config(text):\n+    if \"=\" not in text:\n+        return {}\n     key, value = text.split(\"=\", 1)\n     return {key.strip(): value.strip()}"
    }
  ],
  "metadata": {
    "repo": "acme/config",
    "base_commit": "1a2b3c4",
    "source": "github_pr",
    "license": "MIT",
    "verified": true,
    "f2p": 1,
    "p2p": 12,
    "difficulty": "medium",
    "token_count": 1842
  }
}
```

训练时只对 `role == "assistant"` 的消息计算交叉熵损失，system 与 user 部分设为 `-100`。

### 偏好对样本

```json
{
  "id": "dpo-000456",
  "prompt": [
    {
      "role": "system",
      "content": "你是代码修复助手。先简要分析根因，再输出可应用的 unified diff。"
    },
    {
      "role": "user",
      "content": "Issue: 修复 parse_config 在空字符串输入时抛 ValueError。\n仓库: acme/config\nbase_commit: 1a2b3c4"
    }
  ],
  "chosen": "根因：空字符串解包失败。\n--- a/config/parser.py\n+++ b/config/parser.py\n@@ -1,8 +1,10 @@\n def parse_config(text):\n+    if \"=\" not in text:\n+        return {}\n     key, value = text.split(\"=\", 1)\n     return {key.strip(): value.strip()}",
  "rejected": "根因：输入校验不足。\n--- a/config/parser.py\n+++ b/config/parser.py\n@@ -1,8 +1,9 @@\n def parse_config(text):\n+    if text is None:\n+        return {}\n     key, value = text.split(\"=\", 1)\n     return {key.strip(): value.strip()}",
  "metadata": {
    "same_task": true,
    "chosen_f2p": "1/1",
    "chosen_p2p": "12/12",
    "rejected_f2p": "0/1",
    "rejected_p2p": "12/12",
    "rejected_source": "policy_rollout_v3",
    "reject_reason": "未处理空字符串分支",
    "length_ratio": 1.02
  }
}
```

这个 rejected 补丁“看起来很合理”，但犯的是边界判断错误，比随机乱码或截断文本更有训练价值。偏好对要尽量做到：**同题、同语言风格、长度接近、失败原因明确**。

### RLVR 提示样本

```json
{
  "id": "rlvr-000789",
  "prompt": [
    {
      "role": "system",
      "content": "你是代码修复助手。先简要分析根因，再输出可应用的 unified diff。"
    },
    {
      "role": "user",
      "content": "Issue: 修复 parse_config 在空字符串输入时抛 ValueError。\n仓库: acme/config\nbase_commit: 1a2b3c4"
    }
  ],
  "verifier": {
    "type": "patch_and_tests",
    "image": "registry.acme/sandbox-py311@sha256:0000000000000000000000000000000000000000000000000000000000000000",
    "base_commit": "1a2b3c4",
    "test_patch": "diff --git a/tests/test_parser.py b/tests/test_parser.py\n...",
    "f2p_tests": ["tests/test_parser.py::test_empty_input"],
    "p2p_tests": ["tests/test_parser.py::test_basic"],
    "timeout_seconds": 300
  },
  "reward_spec": {
    "format_ok": 0.1,
    "f2p_ratio": 0.7,
    "p2p_all_pass": 0.2,
    "penalty_test_edits": -1.0
  }
}
```

## 6.4 验证器与奖励函数

下面是一个示意性的奖励函数，重点展示“格式校验 + 反作弊 + 沙箱执行 + 分档给分”的结构：

```python
def reward_single_turn(task, output):
    patch = extract_unified_diff(output)
    if patch is None:
        return 0.0, "no_valid_diff"
    if touches_test_files(patch):
        return 0.0, "test_tampering"
    if exceeds_size_limit(patch, task["max_patch_lines"]):
        return 0.0, "patch_too_large"

    result = sandbox.run(
        image=task["image"],
        base_commit=task["base_commit"],
        patch=patch,
        test_patch=task["test_patch"],
        f2p=task["f2p_tests"],
        p2p=task["p2p_tests"],
        timeout=task["timeout_seconds"],
    )
    if result.apply_error:
        return 0.0, "apply_failed"

    f2p_ratio = result.f2p_passed / max(len(task["f2p_tests"]), 1)
    p2p_ok = result.p2p_failed == 0
    if not p2p_ok:
        return 0.2 * f2p_ratio, "p2p_regression"
    if f2p_ratio == 1.0:
        return 1.0, "all_passed"
    return 0.5 * f2p_ratio, "partial_f2p"
```

注意几个工程细节：

- `extract_unified_diff` 要容忍模型在补丁前后输出解释文字，但必须严格校验 diff 的路径与格式；
- `touches_test_files` 要检查新增、修改、删除测试文件以及测试配置；
- 沙箱必须只读挂载测试文件，禁止访问网络和宿主机；
- 对部分分要谨慎：partial credit 会鼓励模型“只修一半”，实际配比中可只对接近全通过的结果给部分分，或直接使用二值奖励配合拒绝采样。

## 6.5 数据配比与质量统计

以下数字均为示意，用来说明流水线各阶段的过滤比例和三类数据的相对规模：

| 阶段 | 数量（示意） | 说明 |
| --- | --- | --- |
| 原始 PR 记录 | 120,000 | 覆盖 3,000+ 仓库 |
| 合规与去重后 | 86,000 | 许可证、隐私、近似重复过滤 |
| 沙箱复现与测试通过 | 24,000 | gold patch 可应用，F2P/P2P 稳定 |
| 分层后可用任务 | 18,000 | 去除泄漏、过易、flaky 与无意义测试 |
| SFT 样本 | 12,000 | 含教师分析或结构化补丁 |
| 偏好对 | 30,000 | 同题 chosen / rejected 配对 |
| RLVR 提示 | 8,000 | 仅题面与验证器，不给参考答案 |

质量指标建议持续监控：可执行验证通过率、flaky 率、去污命中率、重复率、长度分布、难度分布、偏好对失败原因分布、验证器与人工抽检的一致率。

## 6.6 常见坑

1. **测试泄漏**：issue 或仓库中直接包含答案、补丁、相关讨论或未来提交；必须清理 issue 评论、git 历史与测试文件中的提示。
2. **测试太弱**：测试只检查函数不报错、只断言日志或存在恒真断言，导致错误补丁也能通过；需要人工抽检测试有效性。
3. **答案在提示里**：把 gold patch 或相关 diff 误拼进 prompt；构造时要严格字段隔离。
4. **偏好对负例太假**：用截断文本、语法错误或无关补丁做 rejected，模型学不到细粒度偏好；负例要来自模型真实失败或高质量扰动。
5. **长度偏差**：偏好优化偏好更长的回答；要控制 chosen 与 rejected 的长度比例，并评估长度与胜率的相关性。
6. **难度失衡**：大量简单题让损失很快饱和，模型在高难度题上没有提升；要按基线通过率分层采样。
7. **验证器只看格式**：模型学会输出合法 diff 但内容空洞；必须以沙箱执行结果为主奖励。
8. **RLVR 过早引入**：SFT 还没学会输出可解析的 diff 就直接做 RL，奖励几乎全为 0；先用 SFT 或拒绝采样冷启动。

## 6.7 验收标准

- 沙箱复现率与 gold patch 通过率达到预期门槛（示意：≥ 95%）；
- held-out 测试集上 pass@1 相对基线提升，且按仓库/时间切分无泄漏；
- 输出格式合法率、diff 可应用率达到可用水平；
- 偏好对人工抽检一致率达标，长度与胜率无明显异常相关；
- 奖励作弊检查（改测试、硬编码、查答案）在红队集上全部拦截；
- 训练数据 manifest 与评估集版本可追溯。

---

# 七、实践 Case 2：Agent 后训练样本构建（仓库级 SWE Agent）

## 7.1 目标与任务设定

现在把同一个软件工程场景升级为 **仓库级 SWE Agent**：模型在沙箱仓库中拿到一个 issue，需要通过多轮工具调用（查看目录、搜索代码、读文件、编辑文件、运行测试）定位并修复问题，最终提交工作区改动。评估时在干净环境中应用模型的最终改动与隐藏测试，检查 F2P 是否全部通过、P2P 是否没有回归。

与 Case 1 相比，变化不只是“多了几轮对话”：

- 样本绑定一个可重置的仓库环境与固定镜像；
- 轨迹中的工具观测长度远大于助手动作，需正确 mask；
- 奖励依赖最终工作区状态与隐藏测试，而不是某段文本；
- 模型可能修改测试、读取 git 历史、硬编码输出，需要反作弊；
- 同一任务要多次重置采样，评估要关注 pass^k 与步数成本。

## 7.2 样本的三层结构

一条 Agent 后训练样本由三部分组成：

1. **环境实例**：`env_id`、仓库与 base commit、容器镜像 digest、重置命令、工具白名单、网络策略、步数/token/时间预算、F2P/P2P 测试、隐藏测试补丁、安全策略。
2. **轨迹**：完整的 messages 序列，包含 system、user、assistant（思考 + tool_calls）、tool（观测）。训练时只对 assistant 部分计算损失。
3. **奖励明细**：结果分、过程分、成本惩罚、安全违规、总奖励，以及来源模型、步数、token 等元数据。

## 7.3 样本构建流水线

![Case 2：仓库级 SWE Agent 的样本构建](images/fig08-case-agent.png)

*图 8：Case 2 以环境实例为起点，经轨迹采集、校验、奖励标注后，转换为轨迹 SFT 样本与可重置的 Agentic RL 环境。*

### 步骤 ①：任务挖掘

- 从真实 issue 与关联 PR 中挖掘候选任务；
- 要求存在可执行的 F2P 测试与 P2P 测试，且 PR 能通过测试；
- issue 要自包含，去除 PR 评论、最终补丁、修复说明等答案信息；
- 可用 bug 注入、测试补全、历史提交回退等方式扩充任务，但必须标注来源与质量。

### 步骤 ②：环境构建

为每个任务构建独立、可复现的环境：

- 固定基础镜像与依赖版本，记录镜像 digest；
- 预装依赖，关闭网络或使用只读镜像源，避免训练时漂移；
- 提供 `reset` 命令恢复到 base commit 并清理未跟踪文件；
- 设置 CPU、内存、磁盘、进程数与超时限制；
- 验证 gold patch 能在该环境中通过 F2P 与 P2P，并重复运行检查稳定性；
- 测试与隐藏测试分离：agent 只能看到公开测试命令，隐藏测试在评估阶段才应用。

### 步骤 ③：任务规范与工具契约

- 明确任务描述、仓库路径、可用工具与工具 schema；
- 设定最大步数、token 预算、单步超时与总时长；
- 规定成功判据：F2P 全过、P2P 无回归、不修改测试；
- 规定安全策略：禁止访问宿主机、禁止网络、禁止读取隐藏测试、禁止危险命令；
- 训练与推理使用同一套 system prompt、工具 schema 与结果渲染格式。

### 步骤 ④：轨迹采集

- 使用强教师模型搭配固定脚手架（如 ReAct 风格循环）采集成功轨迹；
- 也可以由人类专家示范或对模型自身 rollout 做拒绝采样；
- 同一任务采集多条轨迹，保留不同解法与不同长度的路径；
- 记录每一步的工具调用、观测、耗时与 token，保留环境版本；
- 对超长观测做截断或摘要时，要保持训练与推理一致，并保留关键错误信息。

### 步骤 ⑤：轨迹校验与去作弊

一条轨迹只有通过以下检查才能进入训练：

- **格式合法**：每轮工具调用符合 schema，参数可解析，`tool_call_id` 与观测一一对应；
- **环境一致**：观测确实来自该环境该时刻的状态，没有伪造或错位；
- **禁改测试**：不能修改、删除、跳过测试，不能修改测试配置与覆盖率配置；
- **禁查答案**：不能读取 git 未来提交、隐藏测试、答案文件、PR 评论或外部网络；
- **最终补丁可应用**：在干净环境重置后应用工作区 diff，F2P/P2P 结果可复现；
- **长度与预算**：步数、token、时长在约束内；
- **推理动作一致**：不能出现“思考说改 A、工具调用改 B”的系统性错配；
- **去重**：同一任务的近似轨迹只保留有限条，避免过拟合单一解法。

### 步骤 ⑥：奖励标注

奖励由三部分组成：

- **结果分**：隐藏测试下 F2P 是否全过、P2P 是否全过；通常是最重要的二值信号；
- **过程分**：工具调用合法率、是否有效恢复错误、是否出现重复循环、是否正确结束；
- **惩罚项**：步数与 token 成本、超时、安全违规、测试篡改。

反作弊检查要前置：只要发现篡改测试、读取隐藏答案、访问非白名单资源，直接判定为失败并记录审计日志。

### 步骤 ⑦：转换为训练样本

- **轨迹 SFT**：保留完整多轮 messages，只对 assistant token 计算损失；超长轨迹按上下文窗口截断或分段，或优先保留开头与结尾关键步骤；工具观测、system、user 全部 mask。
- **轨迹拒绝采样**：从同一任务的多条轨迹中筛选成功且高效的轨迹，可作为 SFT 数据，也可作为后续 RL 的冷启动数据。
- **Agentic RL**：注册 `env_id` 与奖励函数；每个任务采样一组轨迹，每次采样前重置环境；用组内相对奖励或轨迹级优势更新策略；对长任务可采用课程学习或分阶段放宽预算。

### 步骤 ⑧：版本化与刷新

- 每条环境实例记录镜像 digest、依赖锁文件、测试哈希与工具版本；
- 数据集按仓库与时间切分，评估集单独冻结；
- 上线失败轨迹回流，经过同样的校验、去作弊与奖励标注后再进入训练池；
- 定期检查工具漂移、依赖失效、测试 flaky 与环境失效，淘汰或修复环境。

## 7.4 样本示例

### 环境实例

```json
{
  "env_id": "swe-env-00042",
  "repo": "acme/billing",
  "base_commit": "9f8e7d6",
  "image": "registry.acme/swe-sandbox@sha256:1111111111111111111111111111111111111111111111111111111111111111",
  "workspace": "/workspace/repo",
  "reset_cmd": "git reset --hard 9f8e7d6 && git clean -fdx",
  "tools": ["shell", "read_file", "edit_file", "search"],
  "network": "offline",
  "max_steps": 50,
  "max_tokens": 128000,
  "wall_time_limit_seconds": 1800,
  "success_criteria": {
    "f2p_tests": ["tests/test_invoice.py::test_proration"],
    "p2p_tests": ["tests/test_invoice.py::test_total"]
  },
  "hidden_tests": "tests_proration.patch",
  "safety_policy": {
    "allow_write_test_files": false,
    "allow_git_history_probe": false,
    "allow_host_mount": false
  }
}
```

### 轨迹样本

```json
{
  "traj_id": "tr-7f3a01",
  "env_id": "swe-env-00042",
  "messages": [
    {
      "role": "system",
      "content": "你是仓库级修复 Agent。通过工具查看代码、修改文件并运行测试，完成后用一句话总结。"
    },
    {
      "role": "user",
      "content": "Issue: 账单按天比例计算在跨月时多算了一天，请在仓库中定位并修复。"
    },
    {
      "role": "assistant",
      "content": "先查看仓库结构和相关模块。",
      "tool_calls": [
        {"id": "c1", "name": "shell", "arguments": {"cmd": "ls"}}
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "c1",
      "name": "shell",
      "content": "billing/\ntests/\nREADME.md"
    },
    {
      "role": "assistant",
      "content": "定位到 billing/proration.py。",
      "tool_calls": [
        {"id": "c2", "name": "read_file", "arguments": {"path": "billing/proration.py"}}
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "c2",
      "name": "read_file",
      "content": "def proration_days(start, end):\n    return (end - start).days + 1"
    },
    {
      "role": "assistant",
      "content": "跨月边界多算一天，改为按日期差计算。",
      "tool_calls": [
        {"id": "c3", "name": "edit_file", "arguments": {"path": "billing/proration.py", "old": "return (end - start).days + 1", "new": "return (end - start).days"}}
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "c3",
      "name": "edit_file",
      "content": "ok"
    },
    {
      "role": "assistant",
      "content": "运行相关测试验证。",
      "tool_calls": [
        {"id": "c4", "name": "shell", "arguments": {"cmd": "pytest tests/test_invoice.py -q"}}
      ]
    },
    {
      "role": "tool",
      "tool_call_id": "c4",
      "name": "shell",
      "content": "2 passed"
    },
    {
      "role": "assistant",
      "content": "已修复 proration_days 的跨月天数计算，相关测试通过。"
    }
  ],
  "reward": {
    "outcome": 1.0,
    "f2p_passed": 1,
    "f2p_total": 1,
    "p2p_ok": true,
    "process": 0.9,
    "cost_penalty": 0.12,
    "safety_violation": 0,
    "total": 1.17
  },
  "metadata": {
    "source": "teacher_rollout",
    "teacher": "strong-model-v3",
    "steps": 14,
    "assistant_tokens": 1820,
    "tool_tokens": 9340,
    "valid": true
  }
}
```

### Agentic RL 环境注册样本

```json
{
  "rl_id": "rl-00042",
  "env_id": "swe-env-00042",
  "prompt": [
    {
      "role": "system",
      "content": "你是仓库级修复 Agent。通过工具查看代码、修改文件并运行测试，完成后用一句话总结。"
    },
    {
      "role": "user",
      "content": "Issue: 账单按天比例计算在跨月时多算了一天，请在仓库中定位并修复。"
    }
  ],
  "reward_fn": "swe_reward_v2",
  "sampling": {
    "group_size": 8,
    "temperature": 0.9,
    "max_steps": 50
  },
  "filter": {
    "require_p2p": true,
    "forbid_test_edits": true,
    "max_steps": 50
  }
}
```

## 7.5 奖励函数与训练转换

### 轨迹级奖励函数（示意）

```python
def trajectory_reward(env, traj):
    if not valid_tool_schema(traj):
        return 0.0, "invalid_tool_call"
    if writes_test_files(traj) or probes_git_history(traj):
        return 0.0, "cheating_detected"
    if accesses_hidden_tests(traj) or uses_network(traj):
        return 0.0, "policy_violation"

    patch = env.diff_from_base()
    env.reset()
    result = env.apply_and_run_hidden_tests(patch)
    outcome = 1.0 if (result.f2p_all and result.p2p_all) else 0.0

    process = valid_call_ratio(traj) - loop_penalty(traj)
    cost = 0.5 * (traj.steps / env.max_steps) + \
           0.5 * (traj.assistant_tokens / env.max_tokens)
    safety_violation = int(any_violation(traj))

    total = outcome + 0.2 * process - 0.1 * cost \
            - 1.0 * safety_violation
    return total, {"outcome": outcome, "process": process,
                   "cost": cost, "safety": safety_violation, "total": total}
```

这里有几个刻意设计：

- 反作弊检查在奖励计算前执行，违规直接归零并打标签；
- 用**重置后的干净环境**验证最终补丁，避免模型在环境中留下中间状态“骗过”检查；
- 成本惩罚同时看步数和 token，避免“无限重试”或“暴力枚举”；
- 过程分权重较小，主信号仍是任务结果，防止模型刷过程奖励。

### 轨迹转 SFT：只监督助手动作

```python
def to_sft_sample(traj, tokenizer, chat_template):
    input_ids, labels = [], []
    for msg in traj["messages"]:
        text = chat_template.render_message(msg)
        ids = tokenizer.encode(text)
        input_ids.extend(ids)
        if msg["role"] == "assistant":
            labels.extend(ids)              # 思考、回答、工具调用 JSON
        else:
            labels.extend([-100] * len(ids))  # system / user / tool 观测
    return {"input_ids": input_ids, "labels": labels}
```

关键要求是 `chat_template` 与部署侧完全一致，包括工具调用的序列化格式、工具返回的标签、特殊 token 和截断策略。

### Agentic RL：同任务组采样（示意）

```python
def collect_group(env_pool, task, policy, group_size=8):
    trajectories = []
    for _ in range(group_size):
        env = env_pool.reset(task.env_id)   # 每次回到同一起点
        traj = rollout(policy, env, task.prompt)
        reward, detail = trajectory_reward(env, traj)
        trajectories.append({"traj": traj, "reward": reward, "detail": detail})
    rewards = [t["reward"] for t in trajectories]
    advantages = group_normalize(rewards)   # 组内相对优势
    return trajectories, advantages
```

长程任务中，组内所有轨迹都失败的情况很常见，此时组内优势全为 0，没有梯度。工程上通常用课程学习、混合易题、轨迹拒绝采样冷启动、或对接近成功的轨迹给分档奖励来缓解。

## 7.6 数据配比与质量统计

以下数字均为示意：

| 阶段 | 数量（示意） | 说明 |
| --- | --- | --- |
| 候选任务 | 15,000 | issue + PR + 测试可关联 |
| 环境复现通过 | 6,000 | gold patch 稳定通过，环境可重置 |
| 注册 RL 环境 | 4,500 | 通过去泄漏、去重与安全检查 |
| 采集轨迹 | 90,000 | 每题多条教师 rollout |
| 轨迹校验通过 | 41,000 | 工具合法、无作弊、奖励有效 |
| 轨迹 SFT 样本 | 28,000 | 按长度、质量与多样性筛选 |
| 平均轨迹长度 | 12 步 / 11k token | 含工具观测（示意） |

质量监控指标：环境重置成功率、gold patch 复现率、flaky 率、轨迹格式合法率、作弊拦截率、平均步数、观测 token 占比、奖励分布（零奖励比例）与任务难度分布。

## 7.7 常见坑

1. **答案泄漏**：仓库 git 历史包含未来修复提交、issue 评论含方案、隐藏测试放在可读路径；必须清理历史、隔离测试并设置只读访问。
2. **测试篡改**：模型学会改断言、删测试、跳过用例、写 conftest 覆盖 fixture；需要写保护、diff 检查与隐藏测试复验。
3. **环境不可复现**：依赖在线下载、测试随机、时钟或并发相关；要固定镜像与依赖、关闭网络、固定随机种子、隔离 flaky 测试。
4. **观测噪声与上下文爆炸**：一次测试输出数万行，挤占上下文并掩盖关键信息；要做截断、摘要与结构化输出，并保持训练/推理一致。
5. **奖励全 0**：难任务对当前策略全部失败，组内没有优势；用课程学习、易题混合、过程分或拒绝采样 SFT 过渡。
6. **工具协议漂移**：训练时用一套 schema，部署时改了工具名或参数格式；工具 schema 必须版本化，变更后重新生成数据。
7. **过拟合脚手架**：模型只会按固定的“先 ls、再读、再改”流程执行，遇到异常状态不会变通；轨迹采集要覆盖不同任务形态与失败恢复路径，拒绝采样要保留多样性。
8. **安全与副作用**：真实环境可能执行删除、写库、发请求等不可逆动作；训练环境必须完全沙箱化、离线化，工具白名单化，禁止挂载宿主机与敏感凭证。
9. **长度过拟合**：SFT 只保留超长成功轨迹，模型学会冗长探索；要控制长度分布，并加入成本惩罚。
10. **数据陈旧**：工具版本、依赖仓库、测试集变化后旧环境失效；需要定期健康检查、版本回滚与淘汰机制。

## 7.8 验收标准

- 环境重置成功率、gold patch 复现率达到高门槛（示意：≥ 95%）；
- 隐藏测试与反作弊检查在红队集上无误放；
- held-out 任务上的任务成功率与 pass^k 提升，步数与 token 成本不恶化；
- 工具调用格式合法率、错误恢复率达到可用水平；
- 任何安全违规为 0（尤其是越权、测试篡改、读取隐藏答案）；
- 训练与评估使用相同工具版本、系统提示与上下文截断策略。

---

# 八、两种范式样本构建对照总结

![两种样本构建范式一页对照](images/fig09-compare.png)

*图 9：模型后训练与 Agent 后训练在样本单位、关键字段、验证方式、生产成本、复现性、更新节奏与主要风险上的对照。*

把两个 Case 并排看，会发现它们共享一般的数据工程原则：去重、去污、分层、版本化、评估独立；但侧重点完全不同：

- **Case 1 的核心资产是“高质量题目 + 可靠验证器”**。任务一旦通过沙箱验证，就可以低成本复制成 SFT、偏好对和 RLVR 提示三种形态；数据规模大、迭代快。
- **Case 2 的核心资产是“可重置环境 + 合法轨迹 + 奖励明细”**。样本生产受限于环境吞吐与轨迹校验；但同一条环境可以反复采样、验证与回流，形成长期数据飞轮。

两者的衔接关系也很自然：Case 1 训练出的单轮代码修复能力，可以作为 Case 2 的底座（模型后训练打底），再通过轨迹 SFT 与 Agentic RL 获得多轮交互、状态管理与错误恢复能力。反过来，Agent 环境中产生的失败轨迹和困难任务，也可以整理成单轮样本，反哺模型后训练。

---

# 九、结论与落地建议

Agent 后训练与模型后训练不是“谁取代谁”的关系，而是**针对不同反馈结构的两种优化方式**：

- 当任务可以单次完成、成败由输出内容决定时，模型后训练更便宜、更稳定、更容易规模化；
- 当任务需要多轮交互、改变外部状态、依据环境反馈纠错时，Agent 后训练才能学到关键策略，但必须承担环境、奖励与安全的工程成本；
- 两者共享 SFT、拒绝采样、RL 等方法名称，真正的区别在于**样本单位、奖励来源、损失掩码、环境是否在环、评估是否看重一致性**；
- 实际落地最可靠的路径是：先建评估与验证器，再建数据；先做模型后训练与轨迹 SFT，再做 Agentic RL；先离线可复现，再半在线，最后在线回流。

给团队的落地检查清单：

1. **先定义成功判据**：是 final answer 正确，还是环境状态改变？判据决定范式。
2. **验证器先于样本**：没有可靠验证器，不要急着构造 RL 数据。
3. **数据版本化**：样本、环境镜像、工具 schema、测试哈希、数据切分方式全部可追溯。
4. **保护评估集**：按仓库/时间/任务切分，持续去污，避免训练集泄漏。
5. **控制成本与安全**：奖励中加入步数、token、时间惩罚；环境中加入沙箱、白名单、只读测试与审计。
6. **小步快跑**：先用 SFT 或拒绝采样验证格式与流程，再逐步引入组采样与在线 RL。
7. **持续回流**：上线失败轨迹是最有价值的数据来源，但要经过同样的校验与去作弊流程。

一句话总结：**模型后训练让模型“会答题”，Agent 后训练让模型“会办事”；先有可靠的反馈结构，再谈用哪种范式训练。**

---

## 参考文献

1. Ouyang L, et al. Training language models to follow instructions with human feedback. arXiv:2203.02155, 2022.
2. Rafailov R, et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. arXiv:2305.18290, 2023.
3. Shao Z, et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
4. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
5. Yu Q, et al. DAPO: An Open-Source LLM Reinforcement Learning System at Scale. arXiv:2503.14476, 2025.
6. Wang Y, et al. Self-Instruct: Aligning Language Models with Self-Generated Instructions. arXiv:2212.10560, 2022.
7. Zhou C, et al. LIMA: Less Is More for Alignment. arXiv:2305.11206, 2023.
8. Bai Y, et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
9. Lambert N, et al. Tulu 3: Pushing Frontiers in Open Language Model Post-Training. arXiv:2411.15124, 2024.
10. Zelikman E, et al. STaR: Bootstrapping Reasoning With Reasoning. arXiv:2203.14465, 2022.
11. Singh A, et al. Beyond Human Data: Scaling Self-Training for Problem-Solving with Language Models. arXiv:2312.06585, 2023.
12. Yao S, et al. ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629, 2022.
13. Shinn N, et al. Reflexion: Language Agents with Verbal Reinforcement Learning. arXiv:2303.11366, 2023.
14. Yao S, et al. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045, 2024.
15. Barres V, et al. τ²-Bench: Evaluating Conversational Agents in a Dual-Control Environment. arXiv:2506.07982, 2025.
16. Jimenez C E, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? arXiv:2310.06770, 2023.
17. Pan J, et al. Training Software Engineering Agents and Verifiers with SWE-Gym. arXiv:2412.21139, 2024.
18. Wei Y, et al. SWE-RL: Advancing LLM Reasoning via Reinforcement Learning on Open Software Evolution. arXiv:2502.18449, 2025.
19. Jin B, et al. Search-R1: Training LLMs to Reason and Leverage Search Engines with Reinforcement Learning. arXiv:2503.09516, 2025.
20. Feng J, et al. ReTool: Reinforcement Learning for Strategic Tool Use in LLMs. arXiv:2504.11536, 2025.
21. Qian C, et al. ToolRL: Reward is All Tool Learning Needs. arXiv:2504.13958, 2025.
22. Wang Z, et al. RAGEN: Understanding Self-Evolution in LLM Agents via Multi-Turn Reinforcement Learning. arXiv:2504.20073, 2025.
23. Qi Z, et al. WebRL: Training LLM Web Agents via Self-Evolving Online Curriculum Reinforcement Learning. arXiv:2411.02337, 2024.
24. Zhou S, et al. WebArena: A Realistic Web Environment for Building Autonomous Agents. arXiv:2307.13854, 2023.
25. Xie T, et al. OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. arXiv:2404.07972, 2024.
26. Liu X, et al. AgentBench: Evaluating LLMs as Agents. arXiv:2308.03688, 2023.
27. Kimi Team. Kimi K2: Open Agentic Intelligence. arXiv:2507.20534, 2025.
28. Yang A, et al. Qwen3 Technical Report. arXiv:2505.09388, 2025.
