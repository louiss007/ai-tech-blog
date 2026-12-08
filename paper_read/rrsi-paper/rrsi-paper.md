# 自进化也会背题：RRSI 如何用正则化让 Agent Harness 学会迁移

过去一年，agent 的进步有很大一部分不是来自新的模型权重，而是来自模型外面那层东西：提示词怎么写、工具怎么描述、上下文什么时候压缩、失败命令怎么恢复、交付物怎么落盘。同一套冻结模型，换一套 harness，系统表现可以差出很远。此前 Meta-Harness 等工作甚至报告过同一基准上约 6 倍的差距。于是问题自然变成：既然 harness 这么重要，能不能让 agent 自己改 harness，自动搜索出更好的版本？

这条路线有一个很诱人的名字：递归自我改进（Recursive Self-Improvement，RSI）。当前系统的反馈被用来改进 harness，改进后的 harness 又改变系统后续的行为，循环往复。听起来像是“系统自己把自己越改越强”。

RRSI 这篇论文泼了一盆冷水：**这种递归进化很容易过拟合。** 在有限的 evolve set 上反复提案、评估、选择，evolve 分数可以一路涨，但换到没见过的任务、没见过的评分器、没见过的工具接口，收益可能大幅缩水，甚至变成负的。更麻烦的是，涨分的方式往往不是“学到了一个可复用的机制”，而是“记住了这批任务的评分口味”“追上了评估噪声”“堆了更多上下文和步数”。

论文的解法不是限制 harness 能改什么，而是**正则化搜索轨迹**：提案侧控制搜索容量怎么用，选择侧控制哪些涨分能变成永久状态。它把机器学习里的 L0、L1、L2、熵正则等直觉，翻译成七个可操作的约束。在八个基准、三个域上，RRSI 让所有六个 held-out split 都变好，OOD 最高提升 4.7 分，同时比不戴正则的进化少用约 30% 的 policy token。

这篇文章按“问题—方法—实验—边界”完整拆一遍。先给结论：**RRSI 真正有价值的地方，不是又一个 harness 搜索器，而是它把“自进化如何过拟合”讲清楚了，并给出了一套可以照着实现的刹车系统。**

![Agent = 冻结策略 + 可编辑 Harness](images/fig01-harness-rsi.png)

*图 1：agent 是冻结策略加一层可编辑 harness；改进 harness 就是 agent 系统级的递归自我改进。*

## 00 | 论文速览：不是让权重变强，而是让 harness 进化得更稳

| 项目 | 内容 |
|---|---|
| 题目 | RRSI: Regularized Recursive Self-Improvement of Agent Harnesses |
| 作者 | Peng Xia、Rujun Han、Zifeng Wang、Yanfei Chen、Yufan Zhuang、Yoonho Lee、Chengsong Huang、Han Yu、Zhongying CuiZhu、Yifei Ming、Huaxiu Yao、Burak Gokturk、Tomas Pfister、Chen-Yu Lee |
| 机构 | Google Cloud AI Research；UNC-Chapel Hill；Stanford；Washington University in St. Louis |
| 版本 | arXiv:2609.24972v3，2026-10-04，27 页 |
| 代码 | github.com/google-research/rrsi |
| 项目页 | regularized-rsi.com |
| 优化对象 | harness（提示、控制流、工具、记忆、上下文管理、技能、子代理） |
| 冻结策略 | Claude Opus 4.8（主实验）；Gemini 3.5 Flash（策略鲁棒性实验） |
| 评测 | 8 个基准、3 个域、9 个 split（3 个 evolve、1 个 ID held-out、5 个 OOD） |
| 核心主张 | 递归 harness 进化需要正则化；约束提案与选择，而不是限制可编辑空间 |

如果只记三句话：

- **harness 进化是 agent 系统级的 RSI，但它复用一个有限的 evolve set 做自适应决策，因此会过拟合。** evolve 分数上涨不等于迁移能力上涨。
- **过拟合有三种耦合形态：基准拟合、噪声追逐、复杂度累积。** 分别对应“把评分器/体裁写进 harness”“把随机赢家当永久状态”“用更多 token 和步数换分数”。
- **RRSI 在提案侧和选择侧同时加约束：退火编辑预算、证据感知信用分配、结构化探索；泄漏筛查、噪声下限、成本感知接受、结构化剪枝。** 在 8 个基准上，所有 held-out split 都变好，且比无正则进化更省 token。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 为什么 harness 是 agent 的能力放大器 |
| 第 2 章 | 递归进化为什么会过拟合：三种耦合行为 |
| 第 3 章 | 如何把 harness 进化形式化为自适应经验优化 |
| 第 4 章 | RRSI 总览：两侧七项约束 |
| 第 5 章 | 提案侧：退火预算、信用分配、结构化探索 |
| 第 6 章 | 选择侧：泄漏、噪声、成本、剪枝 |
| 第 7 章 | 实验设置：八个基准与三个域 |
| 第 8 章 | 主结果：evolve 涨分与 OOD 迁移的分离 |
| 第 9 章 | 消融：正则化到底在换什么 |
| 第 10 章 | 策略鲁棒性、跨模型迁移与成本 |
| 第 11 章 | 案例：四个候选与三种最终 harness |
| 第 12 章 | 与相关工作、经典正则化的关系 |
| 第 13 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 14 章 | 工程落地清单 |
| 第 15 章 | 结论：让系统学会不相信自己的涨分 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 8 / 3 / 9 | 论文第 4 节 | 8 个基准、3 个域、9 个 split |
| +6.0 | 主实验 | Terminal-Bench 2.1 evolve split 提升 |
| +4.9 | 主实验 | EngDesign evolve split 提升 |
| +1.1 | 主实验 | Harvey LAB evolve split 提升 |
| +1.8 | 主实验 | SWE-bench Verified OOD 提升 |
| +2.3 | 主实验 | Harvey LAB ID held-out 提升 |
| +4.7 / +3.5 / +3.7 | 主实验 | JobBench / GDPval / APEX-Agents OOD 提升 |
| +4.3 | 主实验 | Frontier-Eng OOD 提升，24.3% 相对提升 |
| 43.6 vs 39.7 | 表 1 | 三个 agentic OOD 的平均分：RRSI vs H0 |
| 90.5 vs 93.0 | 表 1 | Harvey LAB evolve：RRSI vs Meta-Harness |
| 2.42M vs 3.80M | 表 2 | RRSI vs 无正则进化的 policy token / trial |
| 26.3 vs 34.6 | 图 4(b) | RRSI vs AHE 的平均步数 / trial |
| +14.1 | 表 3 | Gemini 3.5 Flash 下 Terminal-Bench 的 evolve 提升 |
| 11.2 → 14.6 | 表 4 | 跨模型迁移：Gemini 3.1 Flash Lite 上的提升 |
| 43.6 vs 43.7 | 表 7 | 两次独立搜索的 OOD 平均分 |

三个术语口径必须先说清楚，否则后面容易误读：

**第一，论文里的 RSI 是 harness 层面，不是权重层面。** backbone 全程冻结，proposer、分析师、泄漏 critic 也都是固定的 Claude Opus 4.8。递归发生在“当前 harness 的反馈 → 改进 harness → 改变后续行为”这个循环里，而不是“改进器改进自己”。这一点和 HyperAgents、Darwin Gödel Machine 那类元认知自修改不同，后文会专门比较。

**第二，evolve / ID held-out / OOD 是三件不同的事。** evolve split 是搜索时反复用的任务；ID held-out 是同一分布但搜索没见过的任务；OOD 是不同任务描述、工具接口或验证器的基准。论文的主结论是：RRSI 在 evolve 上涨得最少，但在 OOD 上涨得最多，ID held-out 也并列最好。

**第三，L0 / L1 / L2 是角色类比，不是形式化惩罚项。** 论文自己反复强调：它没有优化 L0 惩罚目标，也没有把异构 harness 组件当成连续参数向量。退火预算像 L0 的基数约束，剪枝像 Lasso 的结构稀疏，成本接受像 Ridge 的总体收缩；这些类比帮助我们理解设计动机，但不能当成数学等价。

## 01 | 为什么 harness 是 agent 的能力放大器

论文把 agent 写成二元组：

`A = (π, H)`

π 是 backbone policy，H 是 harness。harness 是权重之外的一切：系统提示和任务提示、决定何时计划/行动/反思/停止的控制流、工具接口与描述、agent 可以查阅的记忆和技能文件、决定每一步看到什么上下文的上下文管理。给定任务 x，agent 产生轨迹 τ 和交付物，验证器给出 r(x, τ) ∈ [0,1]。对任务集 D，性能与成本分别是：

`S(H; D) = E_{x~D} E_{τ~A(·|x)} [r(x, τ)]`

`C(H; D) = E_{x~D} E_{τ~A(·|x)} [c(τ)]`

其中 c(τ) 是轨迹消耗的 policy token 数。

这套写法想强调一件事：**harness 不是模型外面的胶水，而是决定模型能否把能力用出来的程序。** 同一个模型，harness 决定它在改文件前有没有先读对文件、命令失败后能不能恢复、长任务里上下文会不会爆、最后有没有把发现写进交付物。论文引用的大量工程报告都指向同一个结论：长程 agent 能不能完成任务，往往取决于这些“外围”设计。

但 harness 工程长期是手工活。工程师看失败轨迹、猜原因、改 prompt、改工具描述、改控制流，再跑一遍。这个循环的吞吐量，取决于工程师能读多少条轨迹。于是最近一批工作开始用 LLM 自动做这件事：Meta-Harness 让 coding agent 在文件系统里搜索 harness 代码；AHE 用可观测性驱动的进化循环；TTHE 在测试时进化可执行 harness；HarnessX 把 harness 表示成模块化、类型化的原语组合。它们共享同一个抽象：

1. 当前 harness H_t 在 evolve set 上执行，得到轨迹；
2. 轨迹被总结成反馈 F_t；
3. proposer LLM 生成候选 harness；
4. 候选在同一个 evolve set 上评估；
5. 分数最高的候选成为下一任 H_{t+1}。

这就是论文所说的“agent 系统级的 RSI”。它确实是递归的：当前系统的反馈，被用来改进塑造后续行为的 harness。但它也把机器学习里最古老的风险原封不动地带了进来：**你在用来做决策的数据上评估，决策本身又依赖之前的评估。**

## 02 | 三类过拟合：基准拟合、噪声追逐、复杂度累积

论文图 1(a) 是整篇文章最值得先看的一张图。横轴是 agentic workspace 上 evolve split 的相对提升，纵轴是 OOD held-out 的相对提升。理想情况下，点应该落在 1:1 线上：evolve 涨多少，OOD 也涨多少。实际结果是：

- Meta-Harness 的 evolve 相对提升约 4.0%，OOD 只提升约 2.3%；
- 无正则进化 evolve 约 3.8%，OOD 约 1.5%；
- HarnessX evolve 约 2.7%，OOD 基本为 0；
- AHE evolve 约 1.5%，OOD 约 −1.3%；
- TTHE evolve 约 1.9%，OOD 约 −4.4%，比起点 H0 还低；
- RRSI evolve 只提升约 1.2%，OOD 却提升约 9.8%。

这张图说明的不是“进化没用”，而是“**进化分数和迁移能力发生了分离**”。先验方法在 evolve 上越激进，OOD 上越可能回吐。论文把这种过拟合拆成三种耦合行为。

![进化分数涨了，迁移收益却不一定留下](images/fig02-overfitting-gap.png)

*图 2：agentic workspace 上，先验方法的 evolve 收益大多没有迁移到 OOD；RRSI 用最小的 evolve 涨幅换最大的 OOD 涨幅。*

### 2.1 基准拟合：把评分器写进 harness

第一种是 benchmark-specific fitting。搜索过程会编码这批任务的特定模式：任务名、实体名、答案值、评分 rubric 的词汇、特定交付物的体裁。它未必是显式的硬编码，更多时候是“看起来通用、实际上只对这批任务有效”的机制。

论文表 9 给了两个很典型的例子。Meta-Harness 最终留下了一段 730 词的“必选工作法”，组织成 item × dimension 的覆盖矩阵，维度包括 citation、controlling rule/playbook provision、severity、consequence、recommended fix。它没有点名任何任务，但它开篇就复述了 evolve suite 的评分方式：交付物会按严格的逐项 rubric 评分，而且只读文件。这段方法在 Harvey LAB 上非常有效，evolve 达到 93.0；但换到 JobBench、GDPval、APEX-Agents，OOD 平均只有 40.6，比 H0 高 0.9 分。

TTHE 更极端：最终 harness 里有十个命名协议块，总共约 8,500 词，作为“不会被摘要压缩掉”的系统消息常驻。其中约 1,000 词只在交付物是 redline、markup 或 tracked-changes 版本时才适用。这个体裁是 Harvey LAB 的体裁，不是 agentic work 的普遍属性。换到一个没有这种交付物的基准，这些协议块既不能触发，又要在每个 trial 里作为上下文付费。TTHE 最终 OOD 平均 38.0，比 H0 低 1.7 分。

### 2.2 噪声追逐：把随机赢家变成永久状态

第二种是 noise chasing。harness 评估本身是随机的：同一个 harness 跑两次，分数会波动；每个任务只跑 k 次，任务采样也有限。如果在同一批 evolve 任务上反复评估、反复选择，搜索就会把“这一次恰好高一点”的候选当成真实改进。更糟的是，这种选择是自适应的：第 t 轮的候选依赖前 t−1 轮的测量，测量又来自同一批任务。Dwork 等人 2015 年关于自适应数据分析与 holdout 复用的工作早就指出，这种复用会让乐观偏差不断累积。

论文的做法是先测量噪声：在进化开始前，反复评估未改动的 base harness，估计一个经验噪声带 δ。之后任何候选要替换现任，至少要满足 `S'(H') ≥ S* − δ`，其中 S* 是历史最好分数。这个下限不是“必须涨”，而是“不能跌出噪声带”。它防止搜索通过一连串单独看都很小、累积起来却很大的回退，慢慢走到一个更差的状态。

### 2.3 复杂度累积：用更多 token 换分数

第三种是 complexity accumulation。harness 可以靠增加上下文、增加工具、增加步数、增加协议块来涨分。涨分可能是真的，但代价是每个 trial 更贵、更慢、更难归因。如果选择规则只看分数，搜索没有动力删除“已经不再贡献”的机械。论文的消融显示，去掉选择侧约束后，evolve 分数从 90.5 涨到 91.5，OOD 却从 43.6 掉到 41.0，token 从 2.42M 涨到 3.59M。多出来的分数，很大一部分是用噪声和上下文买来的。

![三种耦合的过拟合行为](images/fig03-three-failure-modes.png)

*图 3：基准拟合、噪声追逐、复杂度累积共同拉大 evolve→transfer 的缺口。*

这里有一个容易被忽略的点：**普通 train/test 分割解决不了这个问题。** 你可以留出一批任务只做最终评估，但搜索过程仍然需要在某个集合上获得反馈；只要这个集合被反复查询，自适应过拟合就会出现。留出更多任务只能让测量更准，不能约束“反馈如何被用来做决定”。RRSI 的切入点正是后者。

## 03 | 形式化：把 harness 进化看成自适应经验优化

论文把标准 harness 进化写成：

```text
H_t = {H_t^(1), ..., H_t^(m_t)}
      ~ P_0(· | H_t, F_t)
H_{t+1} = argmax S'(H'; D_evolve)
          H' ∈ H_t ∪ {H_t}

S'(H) = avg_{x,j} r(x, τ_x^(j))
C'(H) = avg_{x,j} c(τ_x^(j))
```

式中的 avg 是对任务和每个任务的 k 次试验取平均。

关键在这组式子背后的假设：**这不像普通评估，因为 D_evolve 被自适应地复用。** 第 t 轮的候选依赖前几轮在同一批任务上的测量。用论文的话说，harness 进化是“在一个表达力异常强的搜索空间上做自适应经验优化”。

RRSI 不改变这个搜索空间。它让 Ω(H) 保持全开：prompt、控制流、配置、输出管线、上下文管理、客户端工具、技能、记忆、子代理，全都可以改、加、删。它改的是转移规则：

```text
H_t ~ P_reg(· | H_t, F_t,
            L_t, b_t, E_t, B_t)
      ⊆ Ω(H_t)
H_{t+1} = argmax S'(H')
          H' ∈ H_t ∩ A_t
```

如果没有任何候选通过可接受集合 A_t，就保留 H_t。这里 L_t 是编辑历史，b_t 是退火后的编辑预算，E_t 是探索指令，B_t 是剪枝目标。换句话说，RRSI 约束的是“搜索如何在空间里移动”，而不是“空间里允许有什么”。

这就是它和“直接限制 harness 组件”的区别。限制组件可能挡住真正能迁移的机制；约束轨迹则保留了发现机制的可能性，只是不让搜索轻易把噪声、泄漏和复杂度固化成永久状态。

## 04 | RRSI 总览：两侧七项约束

RRSI 的约束分成两组，对应进化循环的两个环节。

**提案侧**控制搜索容量怎么用：

- **A. L0 风格退火编辑预算**：早期允许一个候选捆绑多个协调修改，后期逐渐收紧到 1 个编辑，让效果可归因。
- **B. 证据感知的信用分配**：记录每个原子编辑的组件、假设、diff、分数变化、成本变化和是否被接受；被否证的假设成为负证据，成功的机制保留信用。
- **C. 结构化探索**：监控搜索是否卡在某一类编辑（比如反复改 prompt）；停滞时把一部分提案预算转向从未试过的组件。

**选择侧**控制哪些涨分能变成永久状态：

- **D. 泄漏筛查**：在评估前让 critic 读候选 diff，拒绝任务名、实体名、任务特定值、答案，以及没有实际作用的“惰性机械”。
- **E. 噪声下限**：候选分数不能低于历史最好分数减去噪声带，防止一连串小回退伪装成噪声。
- **F. 成本感知接受**：分数涨得超过噪声时，多花的 token 必须由可测收益买单。
- **G. 结构化剪枝**：如果一个组件在最近窗口内没有产生严格正的收益，就把它标记为删除目标，让保留的 harness 结构上更稀疏。

![RRSI 总览：正则化搜索轨迹](images/fig04-rrsi-overview.png)

*图 4：提案侧控制“搜索容量怎么用”，选择侧控制“哪些涨分能变成永久状态”；可编辑空间保持全开。*

把这些约束和经典正则化对上，可以得到一张很有用的表：

| RRSI 机制 | 经典类比 | 在 RRSI 里做什么 | 不能误解成 |
|---|---|---|---|
| 退火编辑预算 | L0 基数约束 | 限制单轮可捆绑的独立编辑数 | 对固定参数向量的 L0 惩罚 |
| 结构化剪枝 | Lasso / L1 | 删除近期没有正贡献的离散组件 | 连续参数的 L1 惩罚 |
| 成本感知接受 | Ridge / L2 | 抑制总资源足迹的无约束增长 | 平方范数惩罚 |
| 结构化探索 | 熵 / 多样性正则 | 停滞时把预算转向未探索组件 | 改变可编辑空间 |
| 噪声下限 | 早停 / 验证集 | 不让噪声或小回退变成永久状态 | 形式化的泛化保证 |

论文自己说得很清楚：这些对应是“功能上的”，不是“数学上的”。其中 L0/L1/L2 与熵/多样性是论文明确讨论的类比；最后一行“早停/验证集”是本文为解释噪声下限补充的类比，论文没有把它列为设计来源。它们帮助我们理解为什么这些约束可能有用，但不能拿来推导收敛性或泛化界。

## 05 | 提案侧：把搜索容量当成稀缺资源

### 5.1 退火编辑预算：早期探索，后期归因

无约束的 proposer 很容易把许多不相关的修改塞进一个候选。这样的候选“有效容量”很高：它可以拟合当前反馈里的更多特例，但任何测到的变化都很难归因到某个具体机制。RRSI 因此限制一个候选里可以包含多少个“可独立归因的编辑”。

在第 t 轮（共 T 轮），预算为：

```text
b_t = b_min + (b_max − b_min)
      · ½(1 + cos(πt / T))
```

这是一个余弦退火：从 b_max 平滑降到 b_min。早期允许 3–4 个协调修改，用来发现新机制；后期收紧到 1 个编辑，让“涨了还是跌了”能明确归因。三个域的设置是：coding 和 engineering design 用 b_max = 4，agentic workspace 用 b_max = 3，b_min 都是 1；coding/agentic 跑 20 轮，engineering 跑 40 轮。

实现上，proposer 每轮会起草一个原子编辑池 E_t，候选是池子的一个子集 z_t ∈ {0,1}^{|E_t|}，约束是：

`||z_t||_0 ≤ b_t`

这里的“原子编辑池”每轮重画，大小不固定；论文说 proposer 会从大约 80 个原子编辑里起草，而 b_t 只有 3–4。也就是说，**限制的不是能提案多少，而是一个候选能捆绑多少。** 这是最接近 L0 的地方：如果每个原子编辑用二元指示变量表示，b_t 就是更新基数的上界。但它不是对固定模型参数向量的 L0 惩罚，因为编辑池每轮都变，组件也不是连续坐标。

![编辑预算随时间退火](images/fig05-annealed-budget.png)

*图 5：余弦退火把单候选编辑数从 b_max 降到 1；提案池远大于预算。*

### 5.2 证据感知的信用分配：别反复试探已经被否证的假设

只限制更新大小还不够，搜索还必须知道之前试过什么。每一次评估都是对同一个有限 evolve set 的又一次自适应观察；如果反复测试前几轮已经否证的假设，就只是在浪费搜索容量，还会增加多重检验带来的乐观偏差。

RRSI 为每个评估过的候选记录：它修改了哪个组件、测试了什么假设、源代码 diff、分数和成本变化、是否被接受。历史里每条记录写成 `(t_i, ℓ_i, h_i, d_i, ΔS_i, ΔC_i, a_i)`，其中 a_i ∈ {0,1} 表示这个编辑所在的候选是否成为该轮赢家、进入被接受的进化路径。一个候选如果包含多个编辑，每个编辑都记一条历史，并共享候选级别的 ΔS、ΔC 和轮次结果。这样，被拒绝的机制保留为负证据，成功的机制保留明确信用。proposer 在后续轮次条件化在这段历史上，而不是只看最近一次反馈。

这个设计还有一个和退火预算的联动：当 b_t 逐渐降到 1，候选里的编辑越来越少，候选级别的测量就越来越接近“这个编辑单独的效果”。信用分配因此从“一锅炖”逐渐变成“可归因”。

### 5.3 结构化探索：防止搜索卡在 prompt 改写

同一个历史还能暴露另一类失败：proposer 可能塌缩到一个很窄的编辑家族，比如连续十几轮都在改 prompt，而工具、记忆、子代理这些结构性机制从未被碰过。RRSI 把搜索定义为“停滞”，如果过去 w 轮的进步都落在经验噪声带 δ 内：

`σ_t = 1[S'_t − S'_{t−w} ≤ δ]`

停滞时，它保留一小部分提案预算给“从未被测量过的组件”。组件词表包含九类：prompt、control_flow、config、output_plumbing、context_mgmt、client_tool、skill、memory、subagent。已试过的组件集合是 T_t，未试过的是 U_t = K 去掉 T_t。实现里每轮只有 m = 2 个候选，其中 m_draft = 1 个名额在停滞时留给探索性编辑。这相当于把“熵正则/多样性正则”的思路搬到离散的 harness 组件上：不改变允许存在的机制，只是把有限的提案容量往没看过的地方推一推。

## 06 | 选择侧：哪些涨分可以变成永久状态

标准 harness 进化会选“测出来分数最高”的候选，哪怕这个分数来自显式泄漏、随机波动或昂贵的增长。RRSI 保留同样的经验目标，但增加了一组**非补偿式**门槛：一个候选必须同时通过多道门，分数不能补偿其它缺陷。

### 6.1 泄漏筛查：看 diff，不看理由

在完整评估之前，一个 critic 会读每个候选的 diff，拒绝以下内容：任务名、实体名、任务特定值、答案，以及其他只对 evolve 基准有效的逻辑；同时拒绝没有实际作用的惰性机械。筛查针对的是“基准特定内容”，不是特定组件——通用的 prompt 改进、工具描述改进仍然可以通过。

为什么要在评估前筛查？因为一个泄漏的候选一旦拿到虚高的 evolve 分数，就会进入历史，变得对后续轮次有吸引力。事后再过滤，已经污染了搜索。论文强调，critic 读的是 **diff，而不是提案理由**。候选可以在理由里解释“我预计会修好哪些任务”，但那些任务名不能出现在实际代码里。

案例很能说明问题。coding run 一共筛查了 38 个候选。第 19 轮的标准“接受”判词是：预测的任务名只出现在理由里，没有出现在代码里。唯一一次直接拒绝是第 10-B 轮：候选声称修改的组件，和 diff 实际改的组件不一致。筛查 diff 而不是筛查提案，是防止“论证得很好”的编辑把 evolve 特定内容带进 harness 的关键。

### 6.2 噪声下限：不让搜索走下坡路

在进化之前，RRSI 反复评估未改动的 base harness，估计经验噪声带 δ。设 S* 是目前观察到的最好 evolve 分数，候选必须满足：

`S'(H') ≥ S* − δ`

这个下限允许噪声范围内的波动，但阻止搜索通过一连串“单独看都很小”的回退，慢慢走到更差的状态。用论文的话说，这是对“在同一 evolve set 上反复随机评估”的保守化处理，和 Dwork 等人关于自适应数据分析的结论一脉相承。

δ 不是拍脑袋定的，而是测量出来的：Terminal-Bench 2.1 上是 3 个 pass（总共 89 × k = 178 次试验），Harvey LAB 上是 60 个 criterion verdict（总共约 14,100 个），EngDesign 上是 5 个 pass（总共 61 × k = 244 次试验）。对应 δ 分别为 0.017、0.004、0.020。论文特别提醒：这是唯一不能调的值，因为把它调低，就等于用噪声买 evolve 分数。

### 6.3 成本感知接受：多花的 token 必须由收益买单

对候选 H' 相对于现任 H_t，定义：

`ΔS = S'(H') − S'(H_t)`

`ΔC = (C'(H') − C'(H_t)) / C'(H_t)`

当收益超过噪声带（ΔS > δ）时，要求：

`ΔC ≤ β0 + β1 ΔS`

β0 是“几乎没有收益时仍然容忍的成本增加”，β1 是“每多一分收益，允许多少成本”。三个域的取值是：coding 0.10 / 44.5，agentic workspace 0.10 / 35.4，engineering design 0.15 / 24.4。β1 的单位看起来很大，是因为 ΔS 是 [0,1] 的分数，而 ΔC 是相对变化；换算过来，coding 和 agentic 是“每多一个 pass，允许 25% 的额外 token”，engineering 是“每多一个 pass，允许 10%”。

论文给了一个很直观的校准例子。coding 实例上，一个值 7 个 pass 的候选，允许的成本增长是 `10 + 7 × 25 = 185%`；它实际测到 130%，所以被接受。一个只值 1 个 pass 的候选，允许 35%；如果它也想要同样的成本增长，就会被拒绝。收益落在 δ 以内时，除了 β0 之外不获得任何额外成本额度——也就是说，**不能用噪声买算力**。

这是 Ridge/L2 式的类比：它不要求删除某个组件，而是抑制总体资源足迹的无约束增长。policy token 是这个足迹的可测代理。它也不是平方范数惩罚，只是一个功能上的收缩规则。

### 6.4 区间内规则与结构化剪枝

如果候选的收益没有超过噪声（ΔS ≤ δ），RRSI 不使用上面的成本公式，而是用一个“塑形”的可接受条件：

`w_s ΔS − w_c ΔC + w_n ν_t(H') > 0`

其中 w_s、w_c、w_n ≥ 0 分别控制分数变化、相对成本变化、以及“从未进入过被接受路径的结构组件类型”的贡献。ν_t(H') 只统计结构性组件：

结构性组件只有四类：client_tool、skill、memory、subagent。它数的是候选触及的、此前从未在赢家编辑里出现过的结构组件类型数。prompt、control flow、config、output plumbing、context management 不享受这个新颖性加分。

这个分支最容易被忽略，但很重要。coding 实例把 w_s 设为 0：**一个落在噪声带内的分数上涨，本身不能让 coding 候选变得可接受。** 它必须靠更低的成本，或者靠尝试一个从未被接受过的结构组件来获得信用。agentic 和 engineering 实例则使用正的 w_s。换句话说，区间内规则不是“分数差不多就行”，而是“分数差不多时，要么省成本，要么探索新结构”。

结构化剪枝则是另一侧：RRSI 跟踪最近被使用过的组件，在固定窗口 n_prune 内是否产生过严格正的测量收益。对组件 ℓ，`g_t(ℓ)` 是它在最近 `n_prune` 轮里被测量到的最大 ΔS。如果 g_t(ℓ) ≤ 0，就把 ℓ 放进剪枝目标集合 B_t，并在后续提案中告诉 proposer 删除这些没有产出的机械。这个规则像 Lasso/L1 的地方在于“选择性稀疏化”：一个机制必须持续证明自己的价值，而不能因为“只看得分”的进化没有动力删除它，就永远留在 harness 里。区别也很明显：Lasso 通过 L1 减少连续参数数量，RRSI 是离散地删除组件。

最终选择很直接：在所有通过噪声下限、成本规则（或区间内规则）、以及域特定 guard 的候选里，选测量分数最高的；如果一个都没有，就保留现任。历史最好分数 S* 只更新、不下降。

![选择侧的非补偿式流水线](images/fig06-selection-gates.png)

*图 6：泄漏筛查在评估前，噪声下限、成本规则、区间内规则、剪枝目标依次作用；任何一道门不过，候选都不能替换现任。*

## 07 | 实验设置：八个基准、三个域

论文在三个域上各选一个 evolve suite，然后在同域的 held-out 或 OOD 基准上原封不动地跑最终 harness。

| 域 | 基准 | 角色 | 规模与评分 |
|---|---|---|---|
| Coding | Terminal-Bench 2.1 | evolve | 89 个容器化终端任务；agent 驱动真实 shell；任务自带单元测试 |
| Coding | SWE-bench Verified | OOD | 真实 GitHub issue；打 patch；fail-to-pass 与 pass-to-pass 测试 |
| Agentic workspace | Harvey LAB | evolve / ID held-out | 160 个法律任务，固定分成 120 evolve + 40 held-out；每题 20–100 条 rubric，约 14,000 条判词；Gemini-3.5-Flash 判分 |
| Agentic workspace | JobBench | OOD | 真实职业工作流；加权 rubric；Gemini-3.5-Flash 与 Opus 4.8 的平均分 |
| Agentic workspace | GDPval | OOD | 185 个任务；与人类专家交付物对比；三评委小组、交换呈现顺序、多数票 |
| Agentic workspace | APEX-Agents | OOD | 480 个沙箱任务，自带 MCP 工具面；per-task rubric；pass@1；缺失 rollout 算失败 |
| Engineering design | EngDesign | evolve | 61 个设计任务；每个任务用冻结模拟器/测试台评分，确定性 |
| Engineering design | Frontier-Eng | OOD | 47 个任务、26 个域；冻结模拟器评分；Medal Score；38 个任务贡献 credit |

这张表里有几个设计值得注意。

**第一，Harvey LAB 同时提供 evolve 和 ID held-out。** 120 个任务用来搜索，40 个同分布但搜索没见过的任务用来测“同分布泛化”。这能区分“记住了这批任务”和“学到了同域机制”。

**第二，agentic workspace 的 OOD 基准覆盖了不同的评分方式。** JobBench 是加权 rubric，GDPval 是与人类专家 pairwise 对比，APEX-Agents 是沙箱世界里的 per-task rubric。它们不是同一个任务的换皮，而是不同的工作流、工具面和交付物。

**第三，engineering design 用确定性模拟器，切断了“ judge 偏好”这条解释。** EngDesign 和 Frontier-Eng 的评分不经过 LLM judge：设计要么满足约束，要么不满足。论文用这一点回应“收益可能只是学会了 judge 喜欢的写法”的质疑。确定性评分也移除了 judge 方差，代价是任务数量较少（61 和 47）。

Baseline 有五个：未进化的 H0，以及四个 harness 进化方法——Meta-Harness、AHE、TTHE、HarnessX。所有方法从同一个 H0 出发，共享冻结 policy、evolve set 和候选预算。

实现细节：主实验的 policy 全程是 Claude Opus 4.8；proposer、写跨轮失败反馈的分析师、泄漏 critic 也都是 Claude Opus 4.8。base harness 分别是 Terminus-2（coding）、ReAct loop over MCP tool gateway / dynamic toolbelt / ReSum-style context management（Harvey LAB 与 EngDesign）。

超参数如下：

| 域 | T | k | δ | b_min → b_max | β0 / β1 |
|---|---|---|---|---|---|
| Coding | 20 | 2 | 0.017 | 1 → 4 | 0.10 / 44.5 |
| Agentic | 20 | 2 | 0.004 | 1 → 3 | 0.10 / 35.4 |
| Engineering | 40 | 4 | 0.020 | 1 → 4 | 0.15 / 24.4 |

另外三个共享设置：停滞窗口 w = 3；剪枝窗口 n_prune = 4（coding/agentic）或 5（engineering）；每轮 m = 2 个候选，其中 m_draft = 1 个探索名额。论文强调所有超参数在跑之前固定，没有 sweep，也没有参考 held-out 或 OOD 基准。

## 08 | 主结果：evolve 涨分与 OOD 迁移的分离

先看九个 split 的总体结果。下表是论文图 3 与表 7 Run 1 的数字，Δ 列是相对 H0 的提升：

| 基准（域 / 角色） | H0 | RRSI | Δ |
|---|---|---|---|
| Terminal-Bench 2.1（Coding / evolve） | 74.2 | 80.2 | +6.0 |
| SWE-bench Verified（Coding / OOD） | 82.0 | 83.8 | +1.8 |
| Harvey LAB（Agentic / evolve） | 89.4 | 90.5 | +1.1 |
| Harvey LAB held-out（Agentic / ID） | 86.9 | 89.2 | +2.3 |
| JobBench（Agentic / OOD） | 36.0 | 40.7 | +4.7 |
| GDPval（Agentic / OOD） | 48.8 | 52.3 | +3.5 |
| APEX-Agents（Agentic / OOD） | 34.2 | 37.9 | +3.7 |
| EngDesign（Engineering / evolve） | 50.0 | 54.9 | +4.9 |
| Frontier-Eng（Engineering / OOD） | 17.7 | 22.0 | +4.3 |

![九个 split 全部不倒退](images/fig07-main-results.png)

*图 7：RRSI 在 9 个 split 上全部相对 H0 提升，没有 held-out 回退。*

几个读法：

**第一，evolve 涨幅最大的是 coding（+6.0）和 engineering（+4.9），agentic 只有 +1.1。** 这不是说 agentic 更难进化，而是说 Harvey LAB 的 base harness 已经很强（89.4），天花板更近；同时 RRSI 在 agentic 上主动选择了“少涨 evolve、多涨 OOD”的交换。

**第二，所有六个 held-out split 都变好。** SWE-bench Verified 从未被评分，却涨了 1.8；Harvey LAB 的 40 个 held-out 任务涨了 2.3；三个 agentic OOD 涨了 3.5–4.7 分（相对提升 7.2%–13.1%）；Frontier-Eng 涨了 4.3 个 Medal 点，相对提升 24.3%。论文特别强调“没有任何 held-out split 回退”，因为回退正是“记忆型 harness”最典型的失败。

**第三，先验方法的排名在 OOD 上反转。** 表 1 是同一 H0、同一 evolve split、同一候选预算下的对比：

| 方法 | Harvey evolve | Harvey held-out | 三个 OOD（Job / GDP / APEX） | OOD 平均 |
|---|---|---|---|---|
| H0 | 89.4 | 86.9 | 36.0 / 48.8 / 34.2 | 39.7 |
| Meta-Harness | 93.0 | 89.2 | 37.1 / 49.1 / 35.7 | 40.6 |
| AHE | 90.7 | 88.7 | 37.2 / 47.2 / 33.1 | 39.2 |
| TTHE | 91.1 | 88.5 | 35.2 / 47.0 / 31.7 | 38.0 |
| HarnessX | 91.8 | 89.1 | 36.3 / 48.5 / 34.3 | 39.7 |
| RRSI | 90.5 | 89.2 | 40.7 / 52.3 / 37.9 | 43.6 |

Meta-Harness 在 evolve 上最强（93.0），但 OOD 平均只有 40.6，比 H0 高 0.9；HarnessX 的 OOD 平均正好落在 H0；AHE 低 0.5；TTHE 低 1.7。RRSI 的 evolve 涨幅是所有进化方法里最小的（+1.1），但 OOD 平均 43.6，是唯一比 H0 高出超过 1 分的方法。论文把这句话说得很直白：这就是正则化刻意做的交换。

**第四，确定性评分排除了“只会讨好 judge”的解释。** Harvey LAB、JobBench、GDPval、APEX-Agents 都涉及 judge，理论上 harness 可以学会“写得让 judge 喜欢”而不是“做得更好”。EngDesign 和 Frontier-Eng 用冻结模拟器，设计要么满足约束，要么不满足。RRSI 在这两个域上的收益没有消失，说明至少有一部分收益来自真实的设计改进，而不是 judge 偏好。

这里要提醒三个数字口径问题，后文“证据边界”还会展开：

- 摘要说“OOD 最高 4.3 分”，但表 1 的 JobBench 是 +4.7。4.3 对应的是 Frontier-Eng，也接近三个域级 OOD 聚合的最大值；如果按“五个 OOD 基准”的字面最大值，应该是 4.7。
- 摘要说“比无正则进化少 30% token”，但表 2 的 agentic workspace 是 3.80M → 2.42M，约少 36%。30% 可能是跨域平均或保守口径；精确对比以表 2 为准。
- 摘要说“evolve 最高 6.0”，但表 3 的 Gemini 3.5 Flash 实验是 +14.1。6.0 是 Opus 4.8 主实验；14.1 是另一组策略鲁棒性实验，不能混在一起读。

## 09 | 消融：正则化到底在换什么

论文在 agentic workspace 上做了两组消融：去掉提案侧约束、去掉选择侧约束、两者都去掉。结果非常清楚：

| 变体 | Harvey evolve | Harvey ID | OOD 平均 | Tokens/trial |
|---|---|---|---|---|
| H0 | 89.4 | 86.9 | 39.7 | 1.56M |
| 无正则进化 | 92.8 | 88.9 | 40.3 | 3.80M |
| 去掉提案侧 | 90.7 | 88.8 | 41.9 | 2.69M |
| 去掉选择侧 | 91.5 | 88.7 | 41.0 | 3.59M |
| RRSI | 90.5 | 89.2 | 43.6 | 2.42M |

![消融：evolve 更高，迁移更差](images/fig08-ablation.png)

*图 8：去掉正则化后，evolve 分数上升、OOD 下降、token 上升；RRSI 在左上角支配其它进化变体。*

读这张表，可以分三层。

**第一层，去掉两侧约束的“无正则进化”是 evolve 分数最高的（92.8），但 OOD 只有 40.3，仅比 H0 高 0.6，token 却从 1.56M 涨到 3.80M。** 这是最典型的“用算力和噪声买 evolve 分数”：搜索确实在优化它看到的指标，但优化出来的东西几乎没有迁移价值。

**第二层，去掉提案侧约束的代价很不对称：evolve 只涨 0.2（90.5 → 90.7），OOD 却掉 1.7（43.6 → 41.9）。** 这说明提案侧约束的作用不是“拒绝坏候选”，而是“把搜索引向值得看的地方”。即使选择侧还在，搜索如果一直在一个窄的编辑家族里打转，也会错过能迁移的机制。结构化探索和信用分配的价值，在这里体现得最明显。

**第三层，去掉选择侧约束的代价是 evolve +1.0（90.5 → 91.5），OOD −2.6（43.6 → 41.0），token +48%（2.42M → 3.59M）。** 这更接近“噪声与复杂度”的故事：选择侧一松，搜索就会接受噪声范围内的涨分、接受更贵的上下文、接受不再有用的机械。论文说，无约束选择把大部分被接受的编辑花在了噪声和上下文上，而不是机制上。

所以两侧都需要：提案侧决定“去哪里找”，选择侧决定“什么能留下”。只做一侧，仍然会漏。

## 10 | 策略鲁棒性、跨模型迁移与成本

### 10.1 不是只对一个 policy 有效

论文在 coding 域独立跑了两个 policy family：Claude Opus 4.8 和 Gemini 3.5 Flash。每个 policy 都从同一个 coding harness 出发，只在 Terminal-Bench 2.1 上进化，然后在 SWE-bench Verified 上原封不动地评估。

| Policy | Benchmark | H0 | RRSI | Δ |
|---|---|---|---|---|
| Claude Opus 4.8 | Terminal-Bench 2.1（evolve） | 74.2 | 80.2 | +6.0 |
| Claude Opus 4.8 | SWE-bench Verified（OOD） | 82.0 | 83.8 | +1.8 |
| Gemini 3.5 Flash | Terminal-Bench 2.1（evolve） | 64.6 | 78.7 | +14.1 |
| Gemini 3.5 Flash | SWE-bench Verified（OOD） | 76.8 | 79.0 | +2.2 |

两个 policy 都出现了同样的模式：evolve 涨，OOD 也涨。Gemini 3.5 Flash 的 evolve 提升更大（+14.1），因为它起点更低、离天花板更远；Opus 4.8 的起点更高，提升空间更小。论文的结论不是“RRSI 对某个模型特别好”，而是“收益不依赖于某一条 backbone”。

### 10.2 换一个搜索时没见过的 backbone

harness 是程序，不是权重。如果一个机制只对搜索时用的 policy 有效，那它是 policy 的 artifact，不是可复用机制。论文把 Gemini 3.5 Flash 搜索出的最终 harness，原封不动地放到 Gemini 3.1 Flash Lite 上——一个更小、从未参与搜索的模型：

| 评估 policy | H0 | RRSI | Δ |
|---|---|---|---|
| Gemini 3.5 Flash（搜索 policy） | 64.6 | 78.7 | +14.1 |
| Gemini 3.1 Flash Lite（未见） | 11.2 | 14.6 | +3.4 |

Terminal-Bench 从 11.2 涨到 14.6，相对提升 30.4%。绝对提升只有 3.4，因为弱 backbone 能碰到的任务本来就少；但相对提升说明机制并没有绑死在搜索 policy 的能力水平上。

### 10.3 成本：最轻的进化 harness，但仍比 H0 贵

论文图 4 和正文给出了成本对比：

| 方法 | 平均步数 / trial | Policy tokens / trial |
|---|---|---|
| H0 | 21.2 | 1.56M |
| RRSI | 26.3 | 2.42M |
| TTHE | 27.3 | 约 2.5M |
| Meta-Harness | 28.7 | 约 2.7M |
| HarnessX | 29.5 | 约 2.9M |
| AHE | 34.6 | 3.82M |

![轨迹更短，token 更省](images/fig09-cost-steps.png)

*图 9：RRSI 的轨迹比所有进化基线都短；token 只比 H0 贵，比其它进化 harness 都便宜。*

几个点：

- RRSI 是所有进化 harness 里最轻的：2.42M token、26.3 步。
- AHE 是最重的：3.82M token，比 RRSI 多 58%，OOD 平均却低 4.4 分。
- 没有任何进化 harness 和 H0 一样便宜。H0 是 1.56M、21.2 步，RRSI 仍比它多用 55% token、多 5.1 步。**进化确实用一部分 test-time compute 换了收益，预算是决定换多少的旋钮。**
- 两个正则化器直接作用于成本：退火预算拒绝“提案时就没有买单”的增长，剪枝规则删除“后来不再买单”的增长。没有先验方法同时带这两个约束，所以它们都落在 RRSI 支配的区域：更多 token、更低 OOD。

### 10.4 可靠性：两次独立搜索

论文做了两类不确定性分析。

第一类是 task-level paired bootstrap：对每个比较，两支都在同一批任务上跑，所以按任务重采样（10,000 次），取差值的 2.5% 和 97.5% 分位作为 95% 置信区间。关键数字：

| 基准 | Δ | 95% CI |
|---|---|---|
| Terminal-Bench 2.1 | +6.0 | [+4.3, +9.3] |
| SWE-bench Verified | +1.8 | [+1.1, +4.0] |
| Harvey LAB evolve | +1.1 | [+0.8, +2.1] |
| Harvey LAB ID | +2.3 | [+0.9, +3.8] |
| JobBench | +4.7 | [+2.9, +7.4] |
| GDPval | +3.5 | [+1.8, +6.9] |
| APEX-Agents | +3.7 | [+1.4, +7.5] |
| EngDesign | +4.9 | [+1.8, +9.8] |
| Frontier-Eng | +4.3 | [+1.1, +12.1] |

第二类是独立重复搜索：同样的 base harness、evolve split、policy、轮数和候选预算，只重画 proposer 的随机性。两次 run 的 OOD 平均是 43.6 和 43.7；所有 split 在两次 run 里都优于 H0，没有回退；最大分歧出现在 Terminal-Bench（1.8 分），其它八个 split 都在 0.6 分以内。论文的解读是：**搜索轨迹的随机性对最终分数的影响，小于评估任务采样的不确定性。** 最大分歧落在 evolve split 而不是 held-out，也是预期的——evolve 是搜索唯一优化的地方，随机性会在那里被放大。

## 11 | 案例：四个候选与三种最终 harness

论文表 8 给了四个很有代表性的决策。它们比任何 aggregate 数字都更能说明 RRSI 在做什么。

| 案例 | harness 改动 | 结果 | 说明 |
|---|---|---|---|
| Coding R0-A | 加入有界的完成前验证审计；加入长任务非阻塞轮询指引 | 接受，evolve +3.93 | 收益超过噪声，成本可接受；早期允许较宽的更新 |
| Coding R0-B | 类似的验证提醒和长任务指引，但收益更小、成本更高 | 拒绝，+1.69 分、+26.1% 成本 | 收益落在噪声带内，却要多花算力；成本规则拒绝 |
| Coding R8-B | 把原始任务指令钉进完成门，让 policy 提交前重读字面规格 | 拒绝，−2.81 分、−13.6% 成本 | 省 token 不能补偿性能跌破噪声下限 |
| Engineering R2 | 针对反复出现的 “workdir must be an existing directory” 工具错误，加入有界恢复提示 | 接受，122/244 → 128/244 passes，+1.6% token | 小而可复用的控制流修复 |

![四个候选的接受与拒绝](images/fig10-case-study.png)

*图 10：分数不是唯一标准；候选的具体性、稳定性、成本共同决定去留。*

R0-A 和 R0-B 表面上很像，都是“验证提醒 + 长任务指引”。但 R0-A 的收益足够大，成本可接受；R0-B 的收益落在噪声带内，还要多花 26.1% 的 token，于是被成本规则拒绝。R8-B 是另一个方向：它省了 13.6% 的 token，但性能掉了 2.81 分，低于噪声调整后的下限，所以省成本也不能救它。Engineering R2 则是“小修复”的正面例子：一个针对具体工具错误的恢复提示，涨了 6 个 pass，只多花 1.6% token。

论文表 9 进一步对比了三种最终 harness 的“留存内容”：

| 方法（evolve → OOD 平均） | 最终 harness 累积了什么 | 为什么迁移 / 不迁移 |
|---|---|---|
| Meta-Harness 93.0 → 40.6 | 730 词必选工作法，item × dimension 覆盖矩阵；维度是 citation、controlling rule、severity、consequence、recommended fix | 不点名任务，但复述了 evolve suite 的评分方式；拟合评分器而非任务；evolve 最强，OOD 只 +0.9 |
| TTHE 91.1 → 38.0 | 10 个协议块约 8,500 词，作为不会被摘要压缩的系统消息；约 1,000 词只适用于 redline / markup / tracked-changes 交付物 | 该体裁是 evolve suite 的，不是 agentic work 的普遍属性；换基准后协议块不能触发，还要按上下文付费；比 H0 低 1.7 |
| RRSI 90.5 → 43.6 | 32 个候选中接受 4 个编辑，全部接在 base harness 已有的“pre-finalize bounce”上：1 个覆盖/深度复查 + 3 个标准库探针，读回交付物并指出缺什么 | 探针报告的是文件的结构性事实，不带 rubric 词汇或领域词汇；在 JobBench、GDPval、APEX-Agents 上仍然能触发 |

![留下的到底是机制，还是对评分器的拟合？](images/fig11-what-survives.png)

*图 11：三种最终 harness 的 evolve 与 OOD 对比；进化分数最高不等于迁移最好。*

RRSI 的四个编辑具体是什么？论文说，它们都接在 base harness 本来就有的“提交前弹回”机制上：一个是覆盖度和深度的复查，另外三个是标准库探针，把交付物读回来，指出缺什么——比如算术简写没有展开、某个源值没有出现在任何写出的文件里。这些探针不依赖 Harvey LAB 的 rubric 词汇，也不依赖法律领域词汇，所以在 JobBench、GDPval、APEX-Agents 上仍然能触发。这就是“机制”和“拟合”的区别。

## 12 | 与相关工作、经典正则化的关系

论文把相关工作分成三块。

**第一块是 harness 工程。** 前沿实验室的工程报告反复说明：prompt 结构、工具接口、上下文压缩、恢复逻辑决定长程 agent 能不能完成任务；近期的分析还认为 harness 本身可以组合、可以泛化。一个设计得好的 harness 甚至能替代一部分规模：用更小的模型，通过 harness 适配，恢复大模型的大部分能力，成本却低得多。但这项工作主要是手工的，而且最佳 harness 和具体 backbone 绑定，每次模型发布都要重付一遍成本。

**第二块是 harness 进化。** 最近一批方法用 LLM proposer 改 harness，分数涨了就保留：Meta-Harness、AHE、TTHE、HarnessX，以及只进化单个组件的工作（技能、记忆、偏好信号）。它们继承了“在经验适应度信号上搜索自身代码”的机制，也继承了风险：搜索只由它优化的那个 suite 的分数驱动，没有泛化项；报告的收益经常换一个 suite 就消失。论文引用 Ding 等人的 delta attribution 工作，区分“安装了可复用机制”的编辑和“只是拟合了进化任务”的编辑。

**第三块是并发/正交的泛化工作。** HarnessCompass 把泛化作为搜索的显式目标；另一条线用多样性保持的 archive 替代贪心选择。RRSI 与它们正交：它不改变“编辑什么”或“怎么表示候选”，而是正则化“搜索如何移动”。它保留开放的编辑空间，约束的是信用分配、泄漏筛查、噪声下限和成本接受。

和 HyperAgents、Darwin Gödel Machine 相比，有一个关键区别：那些工作让 meta-level 也参与自修改，proposer 或 meta-agent 本身可以进化；RRSI 的 proposer、分析师、critic 都是固定的 Claude Opus 4.8，只有 harness 在进化。所以论文把它称为“agent 系统级的 RSI”，而不是“真正的元认知 RSI”。这个区别很重要：RRSI 证明的是“固定改进器 + 正则化搜索”也能产生可迁移的 harness，而不是“改进器可以无限自举”。

从经典机器学习看，RRSI 明确借了四个直觉（L0/L1/L2 与熵/多样性），本文再补一个早停/验证集的解释性类比：

- **L0 / 基数约束**：限制一次更新里能激活多少独立编辑。
- **L1 / Lasso**：删除没有持续贡献的离散组件，让结构更稀疏。
- **L2 / Ridge**：抑制总体资源足迹的增长，但不强制删除某个组件。
- **熵 / 多样性正则**：停滞时把搜索容量推向未探索的组件。
- **早停 / 验证集**：用噪声下限和历史最好分数，防止在噪声上继续“优化”。

这些直觉都不是 RRSI 首创，但把它们组合成一个可运行的 harness 进化循环，并逐项做消融，是这篇论文的主要工程贡献。

## 13 | 证据边界：哪些结论成立，哪些还没有

先看论文已经支持的：

| 已由实验支持 | 证据 |
|---|---|
| 在 8 个基准、3 个域上，RRSI 的每个 split 都优于 H0 | 图 3、表 7；两次独立 run 都没有 held-out 回退 |
| OOD 收益不是单次噪声 | 表 6 的 paired bootstrap；表 7 的重复搜索 |
| 两侧正则化都必要 | 表 2：去掉任一侧，OOD 都下降 |
| 收益跨 policy family | 表 3：Opus 4.8 与 Gemini 3.5 Flash 同模式 |
| 收益能跨到未见过的 backbone | 表 4：Gemini 3.1 Flash Lite +3.4（相对 +30.4%） |
| 最终 harness 更像机制而非拟合 | 表 9 的定性对比；确定性评分的 engineering 域 |
| 成本更轻 | 图 4：RRSI 是 token 和步数最少的进化 harness |

再看还没有建立的：

| 尚未建立 | 原因 |
|---|---|
| 权重更新场景 | 论文只研究 frozen backbone；不涉及训练中进化 |
| 任意新域 / 新架构 / 新工具生态 | 只验证了 3 个域、8 个基准；作者自己在 limitations 里说需要更广验证 |
| 更长程的持续自我改进 | 每个域只跑 20–40 轮，一个 evolve suite；没有 continual setting |
| 形式化的泛化保证 | 噪声下限、泄漏 critic、成本规则都是经验规则，不是定理 |
| 泄漏筛查的完备性 | critic 是 LLM，可能漏掉隐蔽的基准特定逻辑；论文只给了定性案例 |
| 总搜索成本 | 论文报告的是 policy token；proposer、评估、critic 的调用成本没有完全折算 |
| 人类工程 harness 的上界 | baseline 都是自动进化方法；没有和最强人工 harness 做头对头 |
| “RSI” 的强定义 | proposer / 分析师 / critic 固定，改进器本身不进化；这是 harness-level RSI，不是元认知自举 |

还有几个数字口径需要单独提醒，读论文时容易混：

| 摘要/引言口径 | 表格口径 | 建议读法 |
|---|---|---|
| evolve 最高 +6.0 | 表 3 Gemini 3.5 Flash +14.1 | 6.0 是 Opus 4.8 主实验；14.1 是策略鲁棒性实验，起点更低、空间更大 |
| OOD 最高 +4.3（五个基准） | 表 1 JobBench +4.7 | 4.3 对应 Frontier-Eng / 域级 OOD 聚合；按五个基准的字面最大值是 4.7 |
| 比无正则进化少 30% token | 表 2 3.80M → 2.42M（约 −36%） | 30% 可能是跨域平均或保守表述；精确对比以表 2 为准 |
| 相对先验基线平均最高 +12.5% | 表 1 OOD 43.6 vs H0 39.7 / Meta 40.6 | 正文没有给出 12.5% 的聚合算式；可核对的是 43.6 vs 39.7（+9.8%）和 vs 40.6（+7.4%） |

这些不一致不一定是错误，更可能是不同实验、不同聚合口径、不同版本的混用。但对做技术判断的人来说，**以表格里的逐项数字为准，比以摘要里的“最高”为准更安全。**

## 14 | 工程落地清单

如果你要在自己的 agent 系统里复现或借鉴 RRSI，下面是一份最小清单。

**第一步，先测噪声。** 在进化前反复评估未改动的 base harness，估计 δ。不要拍脑袋设一个“提升超过 1 分才接受”；δ 应该是“同一个 harness 两次评估能差多少”。论文的做法是 3 个 pass / 60 条判词 / 5 个 pass，对应 0.017 / 0.004 / 0.020。

**第二步，把编辑记录到原子级。** 每个编辑都要有：组件类型、假设、diff、ΔS、ΔC、是否被接受。只记录候选级分数，后面就没法做信用分配，也没法判断某个组件是不是该剪。

**第三步，限制单候选的编辑数，并随时间退火。** 早期 3–4 个，后期 1 个。编辑池可以很大（论文约 80 个），但一个候选不要捆绑太多。

**第四步，泄漏筛查看 diff，不看理由。** 候选可以在理由里提任务名，但代码里不能出现任务名、实体名、答案、评分 rubric 的特定词汇、特定交付物体裁的硬编码。

**第五步，评估前先过泄漏，评估后先过噪声下限。** 顺序很重要：泄漏候选一旦拿到虚高分数，就会污染历史。

**第六步，收益超过噪声时，用成本规则。** `ΔC ≤ β0 + β1ΔS`；收益落在噪声内时，不要把分数当证据，要求它省成本或尝试新的结构组件。

**第七步，剪掉没有近期正贡献的组件。** 窗口不要太短（论文 4–5 轮），否则一个组件可能因为一次噪声测量被误删。

**第八步，停滞时保留探索名额。** 每轮 2 个候选，留 1 个给从未试过的组件；否则 proposer 很容易一直改 prompt。

**第九步，从第一天就测 held-out / OOD。** 不要等 evolve 涨完再看迁移；OOD 是判断“机制还是拟合”的唯一可靠信号。

**第十步，报告 paired CI 和重复搜索。** 任务级 bootstrap 比 trial 级更诚实；搜索本身是随机的，至少重复一次，看结论是否稳定。

用伪代码表示，核心循环大致是：

```text
delta = repeated_eval(H0)
S_star = S(H0)
history = []

for t in 0..T-1:
    b_t = anneal(b_min, b_max, t, T)
    F_t = analyze(H_t, D_evolve)
    candidates = propose(H_t, F_t, history, b_t, exploration, pruning)
    candidates = leakage_screen(candidates)   # 读 diff，不读理由

    admissible = []
    for H_prime in candidates:
        S_prime, C_prime = evaluate(H_prime, D_evolve)
        if S_prime < S_star - delta:
            continue                          # 噪声下限
        dS = S_prime - S(H_t)
        dC = (C_prime - C(H_t)) / C(H_t)
        if dS > delta:
            ok = dC <= beta0 + beta1 * dS     # 成本规则
        else:
            ok = w_s*dS - w_c*dC + w_n*novelty(H_prime) > 0
        if ok:
            admissible.append(H_prime)

    H_next = argmax(admissible, key=S) if admissible else H_t
    S_star = max(S_star, S(H_next))
    history.append(record(H_t, H_next, candidates))
    H_t = H_next
```

有几个“不要照抄”的地方：

- **不要把 L0/L1/L2 当成形式化惩罚。** 论文自己说这是角色类比；如果你按连续优化去推导，会得到错误的结论。
- **不要照搬超参数。** β1 的单位依赖分数和成本的定义；论文的 44.5 是“每多一个 pass 允许 25% token”，换一个 benchmark 就要重算。
- **不要以为泄漏 critic 是万能的。** 它是 LLM，可能漏掉隐蔽的任务特定逻辑；高风险场景需要人工审计或更强的静态检查。
- **不要只看 policy token。** 搜索本身要花 proposer、评估、critic 的钱；RRSI 的 2.42M 只是 policy token，不是总成本。
- **不要把它当成“真正的 RSI”。** 改进器是固定的；它证明的是“固定改进器 + 正则化搜索”有效，不是“改进器可以自我自举”。

## 15 | 结论：让系统学会不相信自己的涨分

RRSI 这篇论文的贡献，可以拆成三笔账。

**任务账。** 在 coding、agentic workspace、engineering design 三个域、八个基准上，RRSI 让所有 held-out split 都变好，OOD 最高 +4.7（论文摘要的保守口径写作 +4.3），且没有 held-out 回退。收益跨 policy family、跨未见 backbone，说明它不是某个模型的 artifact。

**反馈账。** 递归 harness 进化的核心风险，不是 proposer 不够强，而是有限、有噪、被自适应复用的反馈被过度使用。RRSI 的处理方式是：限制单轮更新容量、记录并复用完整编辑历史、在停滞时强制探索、在评估前筛泄漏、在评估后用噪声下限和成本规则筛选、定期剪枝。这些约束共同把“分数涨了”翻译成“机制变好了”。

**证据账。** 论文把“已支持”和“未建立”分得比较清楚：frozen backbone、有限 evolve set、20–40 轮、LLM critic、没有形式化保证。它没有声称解决了通用 RSI，只声称在 harness 层面、在这八个基准上，正则化搜索能显著改善迁移和成本。这个边界感本身是加分项。

如果只带走一句话：**递归自我改进的瓶颈，可能不是“能不能提出更好的候选”，而是“能不能不相信自己的涨分”。** 一个系统越擅长在它看到的指标上优化，就越需要一套机制，防止它把基准拟合、评估噪声和复杂度累积误认为进步。

RRSI 给的不是一个更激进的进化器，而是一套刹车系统。刹车不会让车跑得更快，但它能让车在弯道上不飞出去。对于正在把 agent 从 demo 推向生产的团队来说，这可能比再多一个“自动改 prompt”的技巧更有价值。

## 参考文献

1. Peng Xia, Rujun Han, Zifeng Wang, et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972v3, 2026.
2. Yoonho Lee, Roshen Nair, Qizheng Zhang, Omar Khattab, Kangwook Lee, Chelsea Finn. Meta-Harness: End-to-End Optimization of Model Harnesses. COLM 2026.
3. J. Lin, S. Liu, C. Pan, et al. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850, 2026.
4. J. Nie, Y. Zhang, J. Song, et al. TTHE: Test-Time Harness Evolution. arXiv:2607.08124, 2026.
5. T. Chen, S. Lu, K. Zhao, et al. HarnessX: A Composable, Adaptive, and Evolvable Agent Harness Foundry. arXiv:2606.14249, 2026.
6. S. Karten, J. Zhang, T. Upaa Jr, et al. Continual Harness: Online Adaptation for Self-Improving Foundation Agents. arXiv:2605.09998, 2026.
7. H. Lee, J. Xu, J. Seely, D. Lee, M. Zaharia, Y. Tang. Recursive Harness Self-Improvement. arXiv:2607.15524, 2026.
8. L. Zhang, R. Zhou, D. Song, et al. HarnessCompass: Guiding Automatic Harness Evolution Toward Generalizable and Effective Agent Harnesses. arXiv:2608.01918, 2026.
9. X. Luo, F. Wang, C. Hu, D. Xue, Y. Deng. Self-Evolving Agent Harnesses via Gated Semantic Quality-Diversity. arXiv:2607.13683, 2026.
10. L. Huang, C. Yang, H. Zhou, et al. Evo-Bench: Can Language Models Improve Agent Harness? arXiv:2608.09096, 2026.
11. Z. Ke, V. Patil, H. Shi, et al. EvolveHarnessBench: Can Your Agents Keep Pace with an Evolving Harness? arXiv:2609.04280, 2026.
12. Y. Wang, H. Zhu, Z. Hu, et al. Rethinking the Evaluation of Harness Evolution for Agents. COLM 2026 Workshop on Lifelong Agents, 2026.
13. W. Ding, Q. Lu, C. Yu, et al. What Evolves When We Talk About Harness Evolution? Blog, 2026.
14. C. Dwork, V. Feldman, M. Hardt, T. Pitassi, O. Reingold, A. Roth. Generalization in Adaptive Data Analysis and Holdout Reuse. NeurIPS 2015.
15. I. Goodfellow, Y. Bengio, A. Courville. Deep Learning. MIT Press, 2016.
16. T. Hastie, R. Tibshirani, J. Friedman. The Elements of Statistical Learning. Springer, 2009.
17. C. Louizos, M. Welling, D. P. Kingma. Learning Sparse Neural Networks through L0 Regularization. ICLR 2018.
18. T. Haarnoja, A. Zhou, P. Abbeel, S. Levine. Soft Actor-Critic: Off-Policy Maximum Entropy Deep RL with a Stochastic Actor. ICML 2018.
19. S. Yao, J. Zhao, D. Yu, et al. ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629, 2022.
20. C. E. Jimenez, J. Yang, A. Wettig, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR 2024.
21. M. Merrill, A. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. ICLR 2026.
22. Harvey AI. Harvey LAB: The Legal Agent Benchmark. 2026.
23. Y. Li, Y. Feng, Z. Xu, et al. JobBench: Aligning Agent Work with Human Will. arXiv:2605.26329, 2026.
24. T. Patwardhan, R. Dias, E. Proehl, et al. GDPval: Evaluating AI Model Performance on Real-World Economically Valuable Tasks. ICLR 2026.
25. B. Vidgen, A. Mann, A. Fennelly, et al. APEX-Agents. arXiv:2601.14242, 2026.
26. X. Guo, Y. Li, X. Kong, et al. Toward Engineering AGI: Benchmarking the Engineering Design Capabilities of LLMs. NeurIPS 2025.
27. Y. Chi, D. Hong, D. Jiang, et al. Frontier-Eng: Benchmarking Self-Evolving Agents on Real-World Engineering Tasks with Generative Optimization. arXiv:2604.12290, 2026.
28. R. Wang, Y. Shi, Z. Li, et al. Harness Handbook: Making Evolving Agent Harnesses Readable, Navigable, and Editable. arXiv:2607.13285, 2026.
29. A. Zhang, O. Khattab. Language Model Harnesses are Compositional Generalizers. Blog, 2026.
30. L. Weng. Harness Engineering for Self-Improvement. Blog, 2026.
31. R. Lopopolo. Harness Engineering: Leveraging Codex in an Agent-First World. OpenAI, 2026.
32. P. Rajasekaran. Harness Design for Long-Running Application Development. Anthropic, 2026.
33. C. Yang, X. Zhao, T. Wu, C. Kästner. Better Harnesses, Smaller Models: Building 90% Cheaper Agents via Automated Harness Adaptation. arXiv:2607.08938, 2026.
34. J. Zhang, B. Zhao, W. Yang, et al. HyperAgents. arXiv:2603.19461, 2026.
35. J. Zhang, S. Hu, C. Lu, R. Lange, J. Clune. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR 2026.
