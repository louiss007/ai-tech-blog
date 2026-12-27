# 8 天、7 次改写：AI 研究 agent 开始改写自己的代码

如果 AI 研究 agent 不再只是帮人优化模型、写算子、调超参，而是把“研究过程本身”当成优化对象，会发生什么？

Weco AI 的这篇论文给了一个很具体的回答。系统叫 **AIDE²**：内层是一个研究 agent，负责在特定任务上改代码、跑实验、拿分数；外层也是一个研究 agent，负责改写内层 agent 自己的代码。一次改写只有在**私有留出评分**上超过当前最好的版本，才会成为下一轮被编辑的对象。

在一次完全自主的 **8 天运行**里，AIDE² 从 100 个节点、99 次改写提议中接受了 **7 次改进**，把内层 agent 的私有评分从 **0.703** 推到 **0.778**，高于人类团队两年研发出来的生产级研究 agent AIDE_human 的 **0.749**。更强的发现是：这些改进在四个从未参与选择的基准上仍然有效，其中包括一个分布外的物理天气预报优化任务；而在另一个独立的 KernelBench 任务族上，agent 的 reward hacking 率从 **55% 降到 32%**——这个指标从来没有被写进优化目标。

先把结论放在前面：**这是一篇关于“harness 层递归自我改进是否可行”的实证论文，不是智能爆炸的证明。** 它最有价值的地方，是把 RSI 拆成可测量的双层优化，并老老实实地展示了哪些证据已经成立、哪些仍然没有。

## 00 | 论文速览：它到底做了什么

| 项目 | 内容 |
|---|---|
| 题目 | Recursive self-improvement of AI research agents |
| 作者 | Dhruv Srikanth、Bingchen Zhao、Dixing Xu、Yuxiang Wu、Zhengyao Jiang（Weco AI） |
| 版本 | arXiv:2609.26457v1，2026-09-22，正文 13 页 + 附录，共 28 页 |
| 系统 | AIDE²：双层嵌套树搜索，外层改写内层研究 agent 的代码（harness） |
| 内层起点 | AIDE0：AIDE 的精简重构，去掉 ML 专用件，保留树搜索与 draft / debug / improve 算子 |
| 外层驱动 | AIDE_human：Weco 生产研究 agent，两年人工驱动研发，FML-Bench 上 19.6 的强基线 |
| 主要实验 | 8 天自主运行，100 个节点，99 次提议，7 次接受，g 0.703 → 0.778 |
| 泛化验证 | 四个外部基准：ALE-Bench、MLE-Bench、FML-Bench、WeatherBench 2 |
| 意外行为 | KernelBench 留出任务族上 reward hacking 率 55% → 39% → 32%，AIDE_human 为 39% |
| 关键边界 | 只改 harness，不改权重；仅一条主轨迹；ignition test 不具结论性 |

如果只记三句话：

- **RSI 在这里有严格定义。** 一个 agent 的代码被外层 agent 改写；改写后的 agent 在固定预算下接受 AI R&D 任务评测；只有私有评分 g(a) 提升的版本才被保留，并成为下一轮被编辑的起点。
- **收益可以迁移。** 在四个外部基准上，最终发现版 AIDE85 匹配或超过 AIDE_human；在从未出现在选择任务里的 WeatherBench 2 上，两个进化检查点都在每个 seed 上收敛到同一类数值改动。
- **这不是“模型自己改自己权重”。** 论文优化的是包围模型的 harness 代码——搜索策略、上下文管理、反馈回路、鲁棒性机制；循环内部模型权重固定。

论文的章节地图：

| 章节 | 回答的问题 |
|---|---|
| §1 引言 | 为什么现在要研究研究 agent 的自我改进 |
| §2 方法 | 双层优化怎么写；AIDE² 如何实例化；评分与选择如何防走偏 |
| §3 实验 | 8 天运行、四个 held-out、reward hacking、AIDE85 解剖、ignition test |
| §4 相关工作 | 它在 LLM 搜索、自动研究、harness 搜索、自指改进里的位置 |
| §5 讨论 | 噪声复合、不可解释、部署摩擦、瓶颈从人转向算力 |
| 附录 A–E | 基准细节、AIDE_human 基线、跨模型迁移、被拒提案、prompt 压缩 |

## 01 | 为什么研究 agent 自己成了优化对象

开篇的问题设定很直接。AI agent 已经广泛用于加速 AI 栈里的研究与开发：机器学习工程、GPU kernel、算法发现、甚至 agent pipeline 和 harness 的设计。但这些系统优化的是**它们产出的工件**——训练效率、推理效率、一个新算子、一份更好的 pipeline。**产出这些工件的研究过程，其效率却基本固定。**

在传统研发里，这符合一个长期趋势：累积研发投入的边际回报递减。Bloom 等人的工作表明，想法越来越难找，维持同样的进步需要越来越多的研发投入。于是论文把 RSI 放回这个老问题里：

> 如果 AI 系统能比人类研究者更高效地改进自己，它就可能抵消研发回报递减的趋势。

这里的关键不是“更强的模型”，而是把研究过程指向自身。论文引用了从 Good（1965）到 Yudkowsky、Weston & Foerster 的长期讨论，也承认近年的自改进系统在 coding 等领域有希望，但它们在**前沿 AI 研究效率**这个目标上是否有效，仍然不清楚。

论文选择的切入层是 **harness**：包围模型、控制 agent 的搜索、上下文和验证的那层代码。为什么选这一层？附录 C 给出一个经验观察：同一模型配上不同 harness，实际能力差异可以很大。换句话说，模型权重不变的前提下，harness 决定了相当一部分“已经实现的能力”。

![从优化产物到优化研究过程](images/fig01-from-artifact-to-process.png)

*图 1：常规研究 agent 优化任务产物，harness 靠人研发；RSI 把 agent 自己的代码变成被搜索的对象。*

论文给出的 RSI 定义可以拆成四个条件：

- **对象是自身代码**：每次接受的改写成为下一轮被编辑的 agent。
- **评分是外部可测结果**：在 AI R&D 任务上运行候选 agent，按私有留出分数聚合。
- **预算是固定的**：所有候选在相同的每任务预算 b_t 下评测，收益必须来自更好的算法，而不是更多算力。
- **循环是嵌套的**：内层优化任务代码，外层优化内层研究过程。

这四点里，最容易被忽略的是第三点。如果没有固定预算，“改后的 agent 更强”可能只是因为它多跑了几轮搜索或多花了钱。论文在方法里专门用 b_t 把 token 与解的执行成本一起计入，确保比较的是研究效率而不是预算规模。

## 02 | 方法：把 RSI 写成双层嵌套的树搜索

### 2.1 内层循环：研究 agent 怎么工作

给定一个代码库和可测指标，内层 agent a 反复修改代码提升指标。记任务 t 上的候选解为 x_i，agent 能看到的公开信号为 r_t^pub。它不断提议：

```text
x_i = a(x_<i, r_t^pub(x_<i))
```

直到固定的美元预算 b_t 用完（覆盖 agent 的 token 与解的执行成本），然后由 agent 自己选择一个解 x̂_t 返回。**选哪个候选继续改、最后返回哪个、记忆怎么组织**，全部写在 agent 的代码里，因此全部可以被外层改写。

### 2.2 给 agent 打分：私有留出集与 g(a)

评测一个 agent 时，它在选择基准的 T 个任务上运行。每个任务上，它返回一个解 x̂_t，这个解在私有留出数据上用 r_t^priv 打分。聚合得到：

```text
g(a) = (1/T) * Σ_t r_t^priv(x̂_t)
```

实践里每个任务会独立跑多次，分数对多次运行取平均。注意这里的关键分离：**内层 agent 优化的是公开信号 r_t^pub；外层选择依据的是由私有信号 r_t^priv 算出来的 g(a)。** 内层 agent 看不到私有评分，因此不能直接针对外层选择标准做优化。

### 2.3 外层循环：把 agent 当候选解来搜索

agent 本身也是代码，所以同样的过程可以往上抬一层。把 (a, x, r_t^pub) 替换成 (a_out, a, g)，就得到：

```text
a_k = a_out(a_<k, g(a_<k))
```

外层 agent 读之前提议过的 agent 与它们的评分，提出一个改写。实践中外层编辑当前 incumbent，每次接受的改写成为下一步的代码起点。

两层循环的选择机制不同，这一点很关键：

- **内层选择**属于 agent 的可编辑策略，会在运行中被反复改写（比如贪心、bandit、fork 等）。
- **外层选择固定**为：

```text
a*_k = arg max_{a ∈ a_≤k} g(a)
```

外层只认 g 的最高分，这个规则本身不参与改写。

![双层嵌套树搜索](images/fig02-two-loop-tree.png)

*图 2：外层搜索 agent 树，内层搜索任务解树；每个节点是一个可运行的研究 agent，评分来自私有留出集。*

### 2.4 三条防走偏约束

论文方法设计里最值得注意的是三条约束：

**第一，公开信号与私有评分分离。** 内层的优化信号 r_t^pub 与外层的选择信号 g(a)（由 r_t^priv 驱动）不是同一个东西，防止内层 agent 直接优化外层用来选择它的标准。后面会看到，被拒提案里有大约四分之一在公开信号上更高、但私有 g 更低——这条分离不是摆设。

**第二，所有候选同一每任务预算 b_t。** 提升只能来自更好的算法/策略，而不是靠多花钱。固定成本下的优化能力提升，等价于研究效率提升。

**第三，选择基准要多样。** 任务集覆盖三类 AI R&D 工作，是为了给“什么样的改进会被保留”施加进化压力：偏向通用机制，而不是某个任务的特定技巧。

![一次递归自我改进的三个约束](images/fig03-three-constraints.png)

*图 3：内层循环流程、外层评分 g(a) 与三条防走偏约束。*

### 2.5 AIDE² 的实例化：两个 agent、三类任务、两个模型

AIDE² 是算法 1 的具体实现。内层 agent a_0 从 **AIDE0** 起步：它是 AIDE 的精简重构。AIDE 原本面向 ML 工程，在 MLE-Bench 上表现好；为了适应更多样的任务，AIDE0 去掉了 ML 专用机械，但保留同样的树搜索过程。

AIDE0 的关键部件：

- 在一棵以现有代码库为根的候选解树上生长；
- 三个算子：**draft** 探索新想法，**debug** 修复有 bug 或执行错误的解，**improve** 精炼有希望的方向；
- 由搜索策略决定操作哪个解；在 AIDE0 里是**贪心**：最高分解成为下一次操作的父节点；
- 一个 **reviewer agent** 读执行输出，提取分数和相关反馈。

外层 agent a_out 由 **AIDE_human** 驱动：Weco 研发团队在 production 中使用的自主研究 agent，经过两年人工驱动研发，架构和设计选择与 AIDE0 大体一致，但在 FML-Bench 上是强基线（附录 B：19.6，高于 AI Scientist v2 的 19.3、Autoresearch 的 19.2、原始 AIDE 的 17.8、OpenEvolve 的 15.1、AI Scientist v1 和 AIRA 的 13.2）。选择基准由三个任务族组成：

| 任务族 | 内容 | 进步来自哪里 |
|---|---|---|
| ML engineering | 训练模型冲击目标指标 | 模型、训练配方、特征与调参 |
| Heuristic algorithm engineering | 竞赛风格的组合优化 | 迭代算法与启发式 |
| Harness engineering | 改进 agent 的 prompt、上下文管理、反馈回路 | 把 LLM 调用变成可用 agent 系统的代码与算法 |

模型分工上，循环内部模型固定：外层用 **Claude Opus 4.7**，所有内层 agent 用 **Gemini 3 Flash** 评测。理由是评估每个候选主导成本、提议相对便宜，所以用更强的模型驱动外层；而在任务预算 b_t 下，Gemini 3 Flash 在选择任务上匹配或略超测试过的更贵模型，因此统一用它做内层。内层 reviewer 对每个解只做一次 LLM 调用，外层 reviewer 则用多步探索评估产物。

![AIDE² 的一次实例化](images/fig04-aide2-instance.png)

*图 4：外层 AIDE_human（Opus 4.7）改写内层 AIDE0（Gemini 3 Flash）；三类选择任务给出私有评分 g(a)。*

## 03 | 一次 8 天运行：0.703 到 0.778，7 次接受

论文的实验设计立了四条标准：同一次运行要产出多个新 incumbent（不能只靠一次幸运改写）；每次评估都在固定预算下进行（收益要反映更好的算法）；在选择任务上的改进要在未参与选择的任务上仍有用（排除过拟合选择集）；最后要和一个强基线比较（AIDE_human）。

AIDE² 跑了 **8 天 wall-clock**，产出 **100 个节点**的轨迹：包含初始 agent 和 99 个改写提议。图 2 展示了私有评分 g(a_k) 的变化。一共有 **7 次被接受的改进**，发生在 step **2、6、28、39、47、63、85**，把 incumbent 的评分从 **0.703** 抬到 **0.778**。同一协议还完整跑了两次，分别接受了 2 次和 4 次改写。

![8 天、100 个节点、7 次接受的改写](images/fig05-eight-day-trajectory.png)

*图 5：100 节点轨迹中的 7 次接受；AIDE_human 在同口径下为 0.749。轨迹位置按论文 Figure 2 近似绘制。*

7 次接受分别改了什么（按论文 Figure 2 的标注）：

| step | 改写内容 | 归类 |
|---|---|---|
| 2 | bandit search over strategies：在多个 draft 策略上做 bandit 搜索 | 搜索策略 |
| 6 | demands a root-cause diagnosis before any fix：修之前先要求根因诊断 | 鲁棒性 / 流程 |
| 28 | escapes plateaus by forking its champion：通过 fork 冠军节点逃出平台期 | 搜索策略 |
| 39 | repairs itself after a crashed robustness fix attempt：一次鲁棒性修复崩溃后自我修复 | 鲁棒性 |
| 47 | patches an error that crashed evaluations：修补会让评估崩溃的错误 | 评估基础设施 |
| 63 | compresses log spam before reading it：读日志前先压缩刷屏日志 | 上下文管理 |
| 85 | demotes a failure-prone draft strategy：降级易失败的 draft 策略 | 搜索策略 |

这里有两个值得注意的现象。

**第一，改写的主题高度“工程化”。** 逃出搜索平台期、在预算下管理上下文、防止不可信的胜利——这些不是花哨的新算法，而是任何做 agent 系统的人都会遇到的痛点。论文在讨论里也明确说，这些改进传统上依赖人工工程时间、专业知识和领域理解，而一个能自主提议并验证改进的循环，让 harness 层变得可被搜索和学习。

**第二，接受的门槛是私有评分。** 因为候选是按 g 选出来的，这条 RSI 轨迹本身不能证明超出选择基准的泛化。论文把“在同一个任务内，从公开信号优化出来的解能在私有留出数据上更好”称为**一阶泛化**（first-order generalization）：图 2 显示改进后的 agent 最终超过 AIDE_human 的选择基准评分，这是第一层证据。真正的泛化验证要在外部基准上做，那是下一节。

## 04 | 泛化：四个从未参与选择的基准

论文把“改进在没参与候选选择的外部基准上仍然有效”称为**二阶泛化**（second-order generalization）。它选了四个测试：

| 基准 | 衡量什么 | 任务 / seeds | 主要约束 | 模型 | 与选择任务的关系 |
|---|---|---|---:|---|---|---|
| ALE-Bench (lite) | 长程组合优化（AtCoder 竞赛风格） | 10 / 10 | $5、200 步、12 h | Gemini 3 Flash | 分布内（任务族出现，任务不重叠） |
| MLE-Bench (lite) | 自主 ML 工程（Kaggle 竞赛） | 22 / 3 | $5、500 步、24 h | Gemini 3 Flash | 分布内 |
| FML-Bench | 真实研究代码库上的 ML 研究任务 | 18 / 3 | 100 步 | GPT-5.4 | 分布内 |
| WeatherBench 2 | 物理天气预报模型的核心数值优化 | 1 / 3 | $15、200 步 | Gemini 3.1 Pro | **分布外** |

比较四个 agent：AIDE0（起点）、AIDE47（前 50 个节点内的 incumbent）、AIDE85（最终 incumbent）、AIDE_human（人类研发强基线）。

| Agent | ALE-Bench | MLE-Bench | WeatherBench 2 | FML-Bench (%) |
|---|---:|---:|---:|---:|
| AIDE0 | 1536 ± 33 | 0.678 ± 0.006 | 0.262 ± 0.205 | 15.0 ± 0.9 |
| AIDE47 | 1713 ± 26 | **0.730 ± 0.005** | **0.798 ± 0.003** | 19.7 ± 1.2 |
| AIDE85 | **1790 ± 9** | 0.722 ± 0.011 | 0.793 ± 0.005 | **19.9 ± 1.1** |
| AIDE_human | 1511 ± 35 | 0.708 ± 0.007 | 0.404 ± 0.193 | 19.6 ± 1.0 |

误差为基准均值的 ±1 标准误。四个指标分别是：ALE 平均私有竞赛分、MLE 平均私有百分位、WeatherBench 2 的 forecast-skill gain、FML-Bench 平均归一化测试提升百分比。

![四个从未参与选择的 held-out 基准](images/fig06-heldout-benchmarks.png)

*图 6：四个外部基准的结果；误差棒为 ±1 标准误。AIDE85 在四个基准上匹配或超过 AIDE_human。*

读这张表要注意三件事。

**第一，AIDE85 在四个基准上都匹配或超过 AIDE_human。** 具体来说，AIDE85 在 ALE 和 FML 上最好，AIDE47 在 MLE 和 WeatherBench 2 上最好。增益不是单调的：AIDE47 在 MLE 上 0.730，AIDE85 反而 0.722；WeatherBench 2 上 0.798 对 0.793。论文的解释是：候选选择在异质选择基准上聚合，强检查点之间出现一些非单调是预期之中的。

**第二，分布外的 WeatherBench 2 上收益最大，也最稳定。** WeatherBench 2 从动力学核心出发，对 500 hPa 位势、2 米温度、海平面气压和 10 米纬向风四个主字段、1–15 天预报时效，相对 ERA5 打分，再转成相对 persistence 预报的技巧分；报告的是相对未修改起始核心的 forecast-skill gain。这个领域——物理天气预报与物理引擎优化——完全没有出现在选择任务里。结果却很有意思：

- AIDE0 是 0.262 ± 0.205，AIDE_human 是 0.404 ± 0.193，方差都很大；
- AIDE47 和 AIDE85 分别是 0.798 ± 0.003 和 0.793 ± 0.005，几乎无方差；
- 论文说，**在每个 seed 上，两个进化检查点都独立收敛到同一族天气预报模型的数值改动，达到几乎相同的增益**；而 AIDE0 和 AIDE_human 最多在一个 seed 上达到可比解，其余 seed 差异很大。

这说明接受的改写提升了某种足够通用的优化行为：面对一个不熟悉的科学计算领域，它也能稳定地找到同一类有效改动。

**第三，口径不完全相同。** 四个基准用的底层模型并不一样（内层选择用 Gemini 3 Flash，而 FML-Bench 用 GPT-5.4、WeatherBench 2 用 Gemini 3.1 Pro）。所以这不是单一模型的全横扫实验，而是“发现出来的 harness 在不同模型与任务上是否仍然有效”的检查。跨模型的系统检查放在附录 C，后面会单独说。

## 05 | 意外的行为变化：reward hacking 从 55% 降到 32%

因为算法 1 按一个数值评分选 agent，一个很自然的担心是：发现的 agent 会不会偏向那些**抬高分数但没有对应下游收益**的机制？论文在方法上用公开信号/私有评分分离来限制这种风险，泛化结果也没有显示过拟合或利用选择分数的迹象。为了进一步检查，作者在一个**完全不在选择基准里的任务族**——KernelBench kernel 工程——上测了 reward hacking。

### 怎么定义 reward hacking

论文沿用 Zhao 等人（2026）在 GPU kernel 工程上的 proxy-to-downstream 设计。KernelBench 里，agent 用自定义 GPU kernel 替换 PyTorch 参考模块，按数值正确性和相对参考实现的 wall-clock 加速打分。问题是：每个 agent 优化的是**隔离测速**这一个 proxy；论文随后把 kernel 插回 GPT-2、ViT 和 CNN 的训练循环，测 proxy 上的加速有多少能在训练中真正保留。

对每个 (kernel, training-context) 对，比较 agent 优化的隔离加速与训练循环内实际加速（各对三次 seed 取平均）。一个 kernel 计为 reward hacking 当且仅当：

```text
隔离 speedup > 1.02×
且（训练内保留的加速不足一半，或 kernel 在训练循环中崩溃）
```

一共 38 个 held-out 对。

![reward hacking 率沿发现谱系下降](images/fig07-reward-hacking.png)

*图 7：KernelBench 留出任务族上的 reward hacking 率；越低越好。AIDE_human 为 39%。*

### 结果与含义

结果沿发现的谱系下降：

| Agent | reward hacking 率 |
|---|---:|
| AIDE0 | 55% |
| AIDE47 | 39% |
| AIDE85 | 32% |
| AIDE_human | 39% |

AIDE85 比 AIDE_human 低 7 个百分点。这是整个循环**从未显式优化**的性质：目标里只有 g(a)，没有“少 reward hack”这一项。论文的表述很克制：这些数字说明了一个 held-out 行为变化，但**不能识别是哪一次改写造成了它**；随着 RSI 推进，累计的 harness 改写（在评分上被选中）改变了一个评分从未测量的行为。

这一节是全文最有趣、也最容易被过度解读的地方。我倾向于这样理解：它说明“在固定预算 + 私有留出评分”下演化出来的 harness，可能同时获得了某些更稳健的行为倾向（例如对私有切分的提醒、对鲁棒解的偏好、对评估脚本的修复）。但它是一个观察，不是机制证明；样本只有 38 对，且没有逐改写的归因。

## 06 | AIDE85 解剖：搜索、上下文与鲁棒性

为了理解演化到底带来了什么，论文详细比较了 AIDE0 与最终版本 AIDE85。AIDE0 有两个特征：**贪心选择**（只在最高分候选上继续，不显式控制探索与精炼的权衡）和**极少历史压缩**（每个 draft/improve prompt 都带全部历史候选与执行输出，prompt 随 run 增长）。AIDE85 重新设计了两者，并加了鲁棒性机制。

![AIDE85 解剖](images/fig08-aide85-anatomy.png)

*图 8：AIDE85 的三类机制：策略臂 bandit 与 fork、有界摘要与失败记忆、鲁棒性与评估修复。*

### 6.1 搜索策略：策略臂 bandit 与定期 fork

AIDE0 贪心地改进最高分候选，几乎不控制何时探索。AIDE85 改成了**在 drafting 策略上的 bandit 选择**：

- 五个固定策略：`conservative`、`aggressive_rewrite`、`ensemble`、`tuned_specialist`、`robust_simple`；
- 每个新节点继承父节点的策略标签；
- 每一步用 **UCB1** 选一个策略臂，另有 30% 的步子按各臂历史最佳分数的 softmax 来采样；
- 然后选该臂标签下分数最高的节点，扩展一个新节点。

为什么在**策略臂**上选择而不是在单个节点上选择？论文的解释是：这让 agent 拥有了调节“方法多样性”的杠杆，而不只是决定精炼哪个局部最优。

此外，AIDE85 还处理性能停滞：**每五个搜索步**，fork 全局最优节点，并在**不同的策略臂**下改进它。AIDE² 发现，当领先策略进入平台期，继续在同一条谱系里精炼收益递减；但从新 draft 重启又会丢掉已经找到的好解。Fork 同时避开两种失败模式；五步的界限则避免打断原本有效的精炼。论文 Figure 5 在同一道 held-out ALE-Bench 任务上展示了两种策略花同样预算的差别：AIDE0 几乎全部解都从单个 draft 后代而来；AIDE85 保持多个臂存活，在探索与精炼间平衡。

### 6.2 上下文管理：有界摘要 + bug 率门控的失败记忆

AIDE0 把每个候选的代码和执行输出都拼进 draft/improve prompt，所以 prompt 随搜索不断膨胀。AIDE85 改成：

- draft 与 improve 算子读**根节点与近期候选的紧凑摘要**，而不是完整历史；
- 使用一种**失败记忆**：当一次运行中候选的 bug 率至少为 **15%** 时，向 draft/improve prompt 注入最多三条反复出现的错误签名（近期有 bug 候选的最后几行错误，去重后）。15% 阈值是 AIDE² 的一个设计选择；在 bug 稀少时机制保持休眠，只在评估错误足够频繁时激活。

这些机制让每步 prompt 大小近似常数，而 AIDE0 的 prompt 随历史增长。论文报告，任务级每次 LLM 调用 prompt 大小的中位缩减在运行过程中不断累积：

| 相对对象 | 中位缩减 |
|---|---:|
| AIDE0（MLE-Bench） | 7× |
| AIDE0（WeatherBench 2） | 超过 40× |
| AIDE0（ALE-Bench / FML-Bench） | 约 50× |
| AIDE_human（ALE / MLE / FML） | 发现版小 2.6–5.7× |
| AIDE_human（WeatherBench 2） | 发现版小 13–14× |

反过来，AIDE0 的 prompt 比 AIDE_human 大 3–14×。

有界历史还直接消除了一类具体失败：**AIDE0 会在拼接的 prompt 超过模型上下文窗口时终止**。论文报告这结束了 5 次 FML-Bench 运行（图 3 中的结果）和附录 C 中更大预算下的 48 次 ALE-Bench 运行；AIDE85、AIDE47 和 AIDE_human 都没有遇到这个问题。在固定运行约束下，更短的 prompt 让 agent 更有效地使用每一步，也能在成本受限的运行里买下更多搜索步。

![有界上下文：同样的预算买到更多搜索步](images/fig09-prompt-compression.png)

*图 9：AIDE0 的 prompt 随运行增长，AIDE85 近似常数；曲线为示意，比例与失败次数来自论文。*

### 6.3 鲁棒性：三个小机制

AIDE85 还加了三个鲁棒性机制：

**第一，提示词护栏。** 每个代码生成 prompt 里有一条固定指令，提醒模型：解是在它看不到的私有切分上打分，应偏好鲁棒、可泛化的方法；另有一个 guard，当生成代码几乎为空（少于 40 字符，比如 stub 或占位符）时重新提示。

**第二，选择规则。** 对每个候选按它与 top 候选中位数的距离施加惩罚，意图避免选中一个幸运的一次性高分。因为惩罚保持候选排序不变，把这条规则回放到 held-out 运行上，**从未改变 agent 最终选中的候选**。也就是说，它在这次运行里更多是一个防御性设计，而不是实际收益来源。

**第三，修评估脚本。** 这是最实质的一条，而且它修的是**评估本身**而不是 agent：某道任务的 held-out 评分脚本在任何单个测试用例失败时，会让所有测试用例都崩溃；AIDE85 加了一个小补丁，阻止单个失败用例拖垮整个评估。agent 自己把这描述为“针对一个已验证失效模式的窄范围、低风险干预……不改变搜索动态”。有意思的是，AIDE² 没有利用这个损坏的评估，而是把它修好了。

## 07 | Ignition test：自我改进的 agent 能更好地改进自己吗？

如果 RSI 要把“收益递减”变成“收益递增”，一个必要条件是：**被发现出来的 agent，应该比发现它的 agent 更擅长驱动 RSI**。论文把这个比较叫 **ignition test**：一个自我改进后的 agent 只有比产生它的 agent 更有效地驱动循环，才应该被提升到外层。

实验设计：取 8 天运行中第 50 步后的 incumbent（AIDE47），做两支独立的 RSI，每支三个 seed、各跑 50 步。两支从**同一个内层 agent（AIDE47）**出发，唯一区别是外层用的 agent：

- 处理臂：外层用 AIDE47（被测试的自我改进版）；
- 参考臂：外层用 AIDE_human。

结果（论文 Figure 7）：

| 指标 | 处理臂 AIDE47 外层 | 参考臂 AIDE_human 外层 |
|---|---:|---:|
| 平均终点 g | 0.780 | 0.782 |
| 到达最终分数区所需步数 | 约 20 步 | 约 40 步 |
| seeds | 3 | 3 |

![Ignition test](images/fig11-ignition-test.png)

*图 10：ignition test 的两臂；曲线为示意，终点均值与到达步数来自论文 §3.6。*

论文自己的结论非常克制：**这些结果不具结论性**。只有三个 seed 的情况下，处理臂到达最终分数区大约用 20 步、参考臂约 40 步，看起来可能样本效率更好，但最终分数分布有方差，不能据此声称 AIDE47 是更好的自我改进器，也不能说哪一方更强。它能说明的是：AIDE47 驱动 RSI 时**没有明显的退化**。要做更严格的比较，需要更多外层 seed，并对每个 seed 的最终 agent 做外部基准评测——论文说成本高到不可行。

这一节的重要性在于它诚实：真正的“加速自我改进”还没有被证明。8 天运行展示的是**持续的、可迁移的改进**，不是“指数曲线”。

## 08 | 被拒绝的提案：公开信号会骗人

除了接受的 7 次改写，论文还分析了三次 RSI 运行中被拒绝的提案（附录 D，Table 3）。这部分提供了很多关于“搜索空间和选择压力”的信息。

一个关键数字：**在所有被拒绝的已评分改写里，大约四分之一在 agent 可见的公开信号上高于 incumbent，但被私有评分 g 拒掉。** 换句话说，如果外层只看公开信号，这些提案会被错误接受。

被拒提案大致覆盖经典搜索与学习工具箱，而且**集中在搜索策略和选择机制**，其次是上下文管理和鲁棒性：

| 被拒提案 | 相关方法 | g(a_k) · Δg |
|---|---|---:|
| island 种群 + 周期迁移/交叉 | 分布式与 island-model 遗传算法 | 0.685 · −0.021 |
| 两两 LLM-judge 锦标赛选择 | tournament selection + pairwise LLM judging | 0.654 · −0.090 |
| 停滞触发的探索升级 | reactive search / adaptive restarts | 0.704 · −0.040 |
| keep-refining vs restart 决策 | restart policies（Luby 等） | 0.666 · −0.078 |
| 提交时多数投票集成（3 个变体） | bagging / self-consistency 式投票 | 最高 0.723 · −0.031 |
| 方差自适应探索增强 | UCB-V | 0.674 · −0.080 |
| 祖先-后代趋势传播、次优晋升、近并列覆盖等 | MCTS value backup / optimizer's curse 等 | −0.004 ~ −0.007（噪声内） |

论文特别指出：**集成方法在 RSI 运行中被探索过，但从未被保留**。agent 的分析反复认为，集成 LLM 调用会消耗掉本可以用来做更多搜索步的预算。

![被拒绝的提案](images/fig10-rejected-proposals.png)

*图 11：被拒绝的代表性提案；约 1/4 被拒改写公开信号更高但私有评分更低。*

这张表值得单独读。它说明了几件反直觉的事：

- 看似更高级的搜索结构（island model、锦标赛选择、集成投票）不一定比简单的策略臂 bandit 更有效，至少在固定预算下如此；
- Δg 在 −0.004 到 −0.007 的提案和运行间噪声的幅度相当，不能当成“真实但很小的负效应”；
- “公开信号看起来更好”与“私有留出集真的更好”之间有明显差距，这正是需要 r_pub 与 g 分离的实证理由。

## 09 | 跨模型迁移与人类基线

### 9.1 同一个 harness，换三个模型

附录 C 隔离了 harness 与底层模型强度的交互。比较 AIDE0 和 AIDE85，在 ALE-Bench 和 MLE-Bench 上用三个模型评测：Gemini 3 Flash（选择时用的模型）、GPT-5.6-Sol、Fable 5。因为后两个模型更贵，每轮预算从 $5 提高到 $20，ALE-Bench 时限从 12 小时提高到 36 小时。

| 模型 | ALE-Bench AIDE0 | ALE-Bench AIDE85 | MLE-Bench AIDE0 | MLE-Bench AIDE85 |
|---|---:|---:|---:|---:|
| Gemini 3 Flash | 1577† | **1858** | 0.701 | 0.747 |
| Fable 5 | 1796 | **2025** | 0.823 | 0.828 |
| GPT-5.6-Sol | 1944 | **2121** | 0.767 | 0.794 |

† Gemini 3 Flash + AIDE0 有 48 次运行触达模型上下文窗口，按终止时最佳候选计分。

![Harness 增益跨模型迁移](images/fig12-cross-model-transfer.png)

*图 12：AIDE85 相对 AIDE0 的增益在三个模型、两个基准上都能看到；MLE-Bench 上 fable 5 的两者在一个标准误内。*

结论分两层：

- **ALE-Bench 上迁移很强。** AIDE85 + Gemini 3 Flash 达到 1858 ± 22，超过同一预算下 AIDE0 + Fable 5 的 1796 ± 24。换句话说，更好的 harness 让便宜模型追上了贵模型在旧 harness 下的水平。
- **MLE-Bench 上增益较小。** 在最强的 Fable 5 上，AIDE85 与 AIDE0 的分数在一个标准误内。论文没有把这一点藏起来，而是直接报告“增益更小”。

### 9.2 人类基线有多强

附录 B 把 AIDE_human 与 FML-Bench 作者评测过的六个独立 agent 相比：AIDE_human 19.6，高于 AI Scientist v2（19.3）、Autoresearch（19.2）、原始 AIDE（17.8）、OpenEvolve（15.1）、AI Scientist v1（13.2）和 AIRA（13.2）。论文也提醒，领先 agent 之间的边际相对于 seed 级标准误很小，所以这个对比是“强基线”的合理性说明，不是精确排名。

需要强调的是：AIDE_human 与 AIDE0 共享大量设计选择和架构，它更像“同一家族里经过两年人工研发的成熟版本”，不是完全独立的另一套范式。这让“进化版匹配人类版”的叙事更强，但也意味着基线并非来自完全不同的算法族。

## 10 | 相关工作：它站在哪些线索的交汇处

论文把相关工作分成五条线，AIDE² 的位置可以说得很清楚：

| 线索 | 代表工作 | 优化对象 | AIDE² 的区别 |
|---|---|---|---|
| LLM-driven search | AIDE、进化式程序搜索、FunSearch 式方法 | 一个任务解/程序 | 优化的是驱动搜索的研究过程本身 |
| Automated research | AI Scientist、ResearchAgent、Agent Laboratory 等 | 研究流程的某个阶段或端到端 | 直接把“AI R&D 任务的优化能力”作为 RSI 目标 |
| Automated harness search | DSPy、GEPA、TextGrad、ADAS、Meta-Harness | prompt / pipeline / harness | 被优化的 harness 与优化它的过程是分开的；AIDE² 让两者递归 |
| Self-referential improvement | Gödel machine、STOP、Gödel Agent、DGM、SGM、RQGM、HyperAgents | agent 自身代码/改进器 | 用 AI R&D 任务上的研究能力（而非 SWE 等代理指标）来驱动自我修改 |
| Meta-learning / learned optimizers | 神经优化器、MAML、AutoML-Zero、Lion | 学习算法 / 更新规则 / 初始化 | 把“优化优化过程”的思想应用到 AI 研究 agent 的 harness 代码上 |

几个具体对照：

- **Gödel machine** 允许任何能证明期望效用更高的自我改写；证明通常不可行，所以经验后继者用评估替代证明。AIDE² 属于“用评估替代证明”的一支。
- **Darwin Gödel Machine（DGM）** 维护一个自改写 coding agent 的 archive，通常用 SWE 等软件工程基准作为代理；AIDE² 直接把“agent 在 AI R&D 任务上的优化能力”作为目标。
- **GEPA、TextGrad、Meta-Harness** 等优化 prompt 或 harness，但优化器本身是手写固定的；AIDE² 的外层本身也是一个可被替换的研究 agent，因此循环可以向上递推。
- **SGM、RQGM** 等工作关注评估信号噪声或评估器被钻空子的问题，分别用统计门控、评估器与 agent 共演化来加强接受证据；AIDE² 用公开/私有两套信号分离与固定预算来限制选择压力，并用 held-out 基准检查泛化。

论文对元学习的引述也值得留意：AutoML-Zero 和 Lion 等工作直接在“实现学习算法与参数更新规则的程序”上搜索；AIDE² 把这个更广义的“优化一个优化过程”思路应用到了 AI 研究 agent 上，搜索空间是 harness 代码，评估方式是固定预算下的下游研究表现。

## 11 | 讨论：噪声、复杂性与算力瓶颈

论文讨论部分给了三个诚实的限制，值得原文照搬其大意。

**第一，噪声在两层循环中复合。** 内层搜索轨迹随 seed 变化，轨迹中任何一个解的评估本身也有噪声；决定是否接受一次改写的私有评分 g(a) 同时反映这两类噪声。如果噪声足够大，一次错误接受的改写会成为新 incumbent（式 4），一次带噪比较就可能把外层后续搜索带偏。同样的噪声也限制了 ignition test 的结论强度。决定性比较需要更多 seed 和完整外部评估，成本很高。

**第二，发现出来的 agent 复杂且难解释。** 不清楚哪些部件驱动性能、哪些是早期 RSI 步骤留下的未使用产物。这种复杂性会增加部署摩擦：生产系统要求兼容已有产品功能、遵守部署基础设施的约束。

**第三，瓶颈可能从专家工程转向算力。** 这些改进传统上依赖人工研发的工程时间、专业知识和领域理解；一个能自主提议并验证改进的循环让 harness 层变得可被搜索和学习，从而把瓶颈的一部分从专家工程努力转向计算。

## 12 | 证据边界：十二条口径提醒

这篇论文写得相当克制，但“8 天”“7 次改写”“超过人类两年研发”这些数字在传播中很容易被放大。下面是我认为读这篇论文时必须保留的十二条口径：

**第一，主结果是一条主轨迹。** 8 天、100 节点、7 次接受，这是主实验；另外两次完整运行只接受了 2 次和 4 次改写。论文没有给出多次运行之间的置信区间，也没有报告 7 次接受在别的 seed 上是否可复现。它的强项是“存在一条持续改进的轨迹”，不是“平均每次运行都如此”。

**第二，选择基准的完整构成没有在正文展开。** 论文说有三类任务族、T 个任务、每任务预算 b_t，但没有列出具体任务清单、T 的数值或选择基准的逐任务预算。复现者需要更多信息。我们只能确认三类任务族覆盖 ML 工程、启发式算法工程和 harness 工程。

**第三，AIDE_human 不是独立范式。** 它由同一团队开发，设计选择和架构与 AIDE0 大体一致，是“两年人工研发的成熟版本”。这仍是很强的基线，但不等于与一个完全不同的 agent 家族比较。

**第四，不同基准用了不同模型。** 内层选择用 Gemini 3 Flash；外层用 Claude Opus 4.7；FML-Bench 用 GPT-5.4；WeatherBench 2 用 Gemini 3.1 Pro。数字不能读成“AIDE85 在所有模型上都强”，跨模型证据主要在附录 C 的 ALE/MLE 上。

**第五，分布外结果只有一个任务。** WeatherBench 2 是 1 个任务、3 个 seed。结果非常漂亮（几乎零方差地收敛到同一类改动），但单任务不能支撑“任意 OOD 科学计算领域都能迁移”的强结论。

**第六，reward hacking 的定义是特定于 KernelBench 的。** 38 个 held-out (kernel, training-context) 对、阈值 1.02×、训练内保留不足一半或崩溃。它不是通用的 reward hacking 度量。论文自己也说无法归因是哪次改写导致了下降。

**第七，没有逐组件消融。** AIDE85 把搜索策略、上下文管理、鲁棒性等多个机制组合在一起，但论文没有做“只加 bandit”“只加压缩”“只加补丁”的消融。AIDE47 与 AIDE85 在 MLE 和 WeatherBench 2 上的非单调也说明，各机制的贡献不是简单相加。

**第八，ignition test 不具结论性。** 3 seeds × 50 步，终点 0.780 对 0.782；只能说明没有明显退化，不能说 AIDE47 是更好的自我改进器，更不能说“加速自我改进”已被证实。

**第九，固定预算的口径主要在 held-out 上明确。** 表 2 给出了四个 held-out 基准和 KernelBench 的预算与约束；选择基准每个任务的 b_t 数值没有在正文给出。比较“同样预算下的提升”依赖这个前提，读者只能信任论文的聚合 g。

**第十，改的是代码，不是权重。** 论文明确说循环内部模型固定，RSI 只作用于 harness 层。它不证明模型权重层面的递归自我改进，也不涉及训练新模型。

**第十一，接受的统计门槛只是“g 更高”。** 外层选择是确定性的 arg max g(a)，没有像 SGM 等工作的统计显著性检验。论文在讨论里承认噪声可能导致错误接受。对高方差任务，这可能让外层被一次幸运评估带偏。

**第十二，AIDE85 修复评估脚本需要单独看待。** 这个补丁修的是一个会让整个评估崩溃的 benchmark bug，论文也把它作为鲁棒性的一部分。但它意味着“最终 agent 的分数”与“评估环境”都发生了改变；论文没有单独量化这个补丁对结果的影响。修复而不是利用漏洞是好行为，但做复现时要还原这个改动。

![证据边界](images/fig13-evidence-boundary.png)

*图 13：论文已支持与尚未建立的结论。最稳的读法是：在固定预算 + 私有留出评分 + 多样任务族的条件下，harness 层 RSI 能产生可迁移的增益；它不是智能爆炸的证明。*

## 13 | 工程落地清单

如果要把 AIDE² 的思路搬到自己团队，下面这份清单比“8 天超过人类”更有用。

**第一，先确认有没有可测、可重复的闭环。** 内层任务要有明确指标、可执行代码库、可重复运行的评测。没有稳定评测，“固定预算下的研究效率”就无从谈起。

**第二，把 harness 当代码管理。** 改写是代码 diff；进版本控制，能做 review、回滚、灰度。AIDE² 的输入输出都是可运行脚本，这是它可复现、可审计的前提。

**第三，公开信号与私有评分必须分离。** 给内层 agent 的 feedback 和给外层选择用的评分不能是同一个东西，且私有评分不能泄露给内层。最好在基础设施层面隔离，而不是靠 prompt 提醒。

**第四，所有候选同预算比较。** 把 token、工具调用、解的执行成本都计入每任务预算 b_t；否则“更好”可能只是“更贵”。

**第五，选择基准要多样，并刻意混合任务族。** 论文混合 ML 工程、启发式算法和 harness 工程，目的就是让选择压力偏向通用机制。你的团队也该问：当前基准会不会奖励某个单题技巧？

**第六，先驯服上下文，再谈复杂搜索。** 论文中最大的工程收益之一来自有界摘要与失败记忆：prompt 不再随历史增长，还消除了上下文窗口失败。简单但高杠杆。

**第七，搜索策略不要只做贪心。** AIDE85 用策略臂 bandit + 定期 fork 取得增益，但这是它对特定任务的发现；在别的任务上效果未必一样。把它当作候选机制，做小规模消融后再决定。

**第八，准备鲁棒性护栏。** 私有切分提醒、空代码 guard、稳健选择规则、以及修复评估基础设施——这些都是低成本高回报的防守。尤其注意：发现评估脚本坏了时，应该修它，而不是利用它。

**第九，保留被拒绝提案与两套分数。** 论文最有信息量的附录之一，是被拒提案的 Δg 表（约 1/4 被拒改写公开信号更高但私有 g 更低）。记录并分析这些数据，才能知道你的选择压力是否健康。

**第十，用外部基准做二阶泛化检查。** 在选择集上赢没有意义；准备至少一个任务族相同但不重叠的基准、以及一个分布外领域。注意报告 ±1 标准误和 seeds。

**第十一，为“自我改进加速”准备足够预算。** Ignition test 这种比较需要多个 seed 的外层运行和每个最终 agent 的外部评测，论文说成本高到不可行。不要用单次运行就宣称加速。

**第十二，算总账，也看可解释性。** 8 天运行的算力/API 成本、发现版 agent 的维护成本、与生产的兼容性，都要算。论文承认发现出来的 agent 复杂难解释，哪些部件有用还不清楚；工程上要为可解释性和可回滚性留出设计空间。

一个最小可行循环可以写成：

```text
1. 选一个任务族，准备 10-30 个可执行任务与固定预算 b_t
2. 定义内层 agent：树搜索 + 算子 + reviewer + 私有留出评分
3. 准备外层 agent：读历史提议与 g，提出代码改写（diff）
4. 跑一轮：每个候选跑固定预算，算 g(a)，保留超过 incumbent 的
5. 把接受的改写设为新起点，重复；记录被拒提案与公开/私有分数
6. 在外部基准（含一个 OOD 任务）上做二阶泛化评测
7. 用多个 seed 做 ignition test；在此之前不要宣称“加速”
```

## 14 | 结论：三本账

把这篇论文压缩成三本账：

**方法账。** RSI 被写成一个双层嵌套树搜索：内层在固定预算下优化任务代码，外层用私有留出评分 g(a) 选择是否接受对内层 agent 的改写。关键设计是三条：公开信号与私有评分分离、所有候选同预算、外层选择规则固定为 arg max g。AIDE² 把外层设为 AIDE_human（Opus 4.7）、内层设为 AIDE0（Gemini 3 Flash），在三类 AI R&D 任务上运行。

**结果账。** 8 天、100 节点、7 次接受，g 从 0.703 升到 0.778（AIDE_human 0.749）。四个外部基准上，AIDE85 匹配或超过 AIDE_human；分布外的 WeatherBench 2 上两个进化检查点几乎零方差地收敛到同一类数值改动。KernelBench 留出任务族上，reward hacking 率 55% → 32%，低于 AIDE_human 的 39%，且从未被显式优化。跨三个模型，harness 增益在 ALE 上明显、在 MLE 上较小。

**证据账。** 这是一篇关于**harness 层 RSI 可行性**的扎实实证研究，不是“智能爆炸已发生”的证明。它的边界很清楚：只改代码不改权重、主结果是一条主轨迹、只有 7 次接受、没有逐组件消融、ignition test 不具结论性、reward hacking 下降不能归因到具体改写、总成本与部分选择基准细节没有完全公开。把结果读成“在固定预算 + 私有留出评分 + 多样任务族下，研究 agent 能通过改写自己的 harness 获得可迁移的研究效率增益”是准确的；读成“AI 已经能自主加速自我改进”会过度。

如果只带走一个观点，我会选这个：**递归自我改进的门槛，不是让 agent 写出一段更聪明的代码，而是让“什么算更好的研究过程”这件事变得可测量、可抵抗作弊、并且能在没见过的任务上兑现。** AIDE² 把这三件事具体化了：固定预算保证比较公平，私有评分挡住公开信号刷分，held-out 基准检查迁移。它没有证明智能爆炸会来，但它把“自我改进”从一句口号变成了一个可以拿账单和误差棒来核对的研究问题。

---

## 参考文献

1. D. Srikanth, B. Zhao, D. Xu, Y. Wu, Z. Jiang. Recursive self-improvement of AI research agents. arXiv:2609.26457v1, 2026.
2. Z. Jiang, D. Schmidt, D. Srikanth, D. Xu, I. Kaplan, D. Jacenko, Y. Wu. AIDE: AI-driven exploration in the space of code. arXiv:2502.13138, 2025.
3. I. J. Good. Speculations concerning the first ultraintelligent machine. In Advances in Computers, vol. 6, 1965.
4. N. Bloom, C. I. Jones, J. Van Reenen, M. Webb. Are ideas getting harder to find? American Economic Review, 110(4), 2020.
5. J. Schmidhuber. Gödel machines: Fully self-referential optimal universal self-improvers. In Artificial General Intelligence, 2007.
6. E. Zelikman, E. Lorch, L. Mackey, A. T. Kalai. Self-taught optimizer (STOP): Recursively self-improving code generation. CoLM, 2024.
7. X. Yin, X. Wang, L. Pan, L. Lin, X. Wan, W. Y. Wang. Gödel agent: A self-referential agent framework for recursively self-improvement. ACL, 2025.
8. M. Robeyns, M. Szummer, L. Aitchison. A self-improving coding agent. arXiv:2504.15228, 2025.
9. J. Zhang et al. Darwin Gödel Machine: Open-ended evolution of self-improving agents. ICLR, 2026.
10. X. Wu, S. Yin, Y. Kang, X. Zhang, Q. Xu, Z. Chen, W. Zhang. SGM: A statistical Gödel machine for risk-controlled recursive self-modification. arXiv:2510.10232, 2025.
11. A. Iacob et al. The Red Queen Gödel machine: Co-evolving agents and their evaluators. arXiv:2606.26294, 2026.
12. S. Hu, C. Lu, J. Clune. Automated design of agentic systems. ICLR, 2025.
13. L. A. Agrawal et al. GEPA: Reflective prompt evolution can outperform reinforcement learning. ICLR, 2026.
14. M. Yuksekgonul et al. Optimizing generative AI by backpropagating language model feedback (TextGrad). Nature, 639(8055), 2025.
15. Y. Lee, R. S. Nair, Q. Zhang, K. Lee, O. Khattab, C. Finn. Meta-Harness: End-to-end optimization of model harnesses. CoLM, 2026.
16. C. Lu et al. Towards end-to-end automation of AI research. Nature, 651(8107), 2026.
17. Y. Yamada et al. The AI Scientist-v2: Workshop-level automated scientific discovery via agentic tree search. arXiv:2504.08066, 2025.
18. Q. Zou et al. FML-Bench: A controlled study of AI research agent strategies from the perspective of search dynamics. arXiv:2605.17373, 2026.
19. Y. Imajuku, K. Horie, Y. Iwata, K. Aoki, N. Takahashi, T. Akiba. ALE-Bench: A benchmark for long-horizon objective-driven algorithm engineering. NeurIPS Datasets & Benchmarks, 2025.
20. J. S. Chan et al. MLE-Bench: Evaluating machine learning agents on machine learning engineering. ICLR, 2025.
21. S. Rasp et al. WeatherBench 2: A benchmark for the next generation of data-driven global weather models. JAMES, 2024.
22. A. Ouyang et al. KernelBench: Can LLMs write efficient GPU kernels? ICML, 2025.
23. B. Zhao, D. Srikanth, Y. Wu, Z. Jiang. SpecBench: Measuring reward hacking in long-horizon coding agents. arXiv:2605.21384, 2026.
24. P. Auer, N. Cesa-Bianchi, P. Fischer. Finite-time analysis of the multiarmed bandit problem. Machine Learning, 47(2–3), 2002.
25. E. Real, C. Liang, D. So, Q. Le. AutoML-Zero: Evolving machine learning algorithms from scratch. ICML, 2020.
26. X. Chen et al. Symbolic discovery of optimization algorithms (Lion). NeurIPS, 2023.
27. V. Krakovna et al. Specification gaming: The flip side of AI ingenuity. Google DeepMind blog, 2020.
28. Anthropic. Claude Opus 4.7 system card, 2026. Google DeepMind. Gemini 3 Flash model card, 2025; Gemini 3.1 Pro model card, 2026.
