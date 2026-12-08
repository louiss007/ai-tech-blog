# RL 后训练的 scaling law：63 次实验、0.5B 到 72B 读出的四条规律

预训练的 scaling law 已经有一套大家熟悉的语言：参数量、数据量、算力怎么配，损失大概落在哪里，能不能从小模型外推到大模型。RL 后训练没有这套语言。过去两年，RL 的算力投入涨得很快，方法却更像一门手艺：GRPO 改一下裁剪，DAPO 调一下动态采样，课程学习换一种排序，大家各自在各自的任务上刷分。一个更基本的问题反而很难回答——**RL 后训练的性能，是否也随模型规模、数据量和算力按某种可预测的规律变化？**

《Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning》想补的就是这块。论文由中国科学技术大学、上海人工智能实验室、牛津大学、帝国理工、NUS 等机构的研究者完成，2025 年 9 月首次放到 arXiv（2509.25300），2026 年被 ACL 接收。它没有提出一个新的 RL 算法，而是做了一件更基础的事：以 Qwen2.5 的 0.5B 到 72B 为主线，加上 Llama 3 1B–70B 的跨架构检查，用 63 次 RL 微调、5 万多道数学题，系统测量模型规模、数据量、算力和数据复用之间的关系，再把这些关系拟合成一条可外推的曲线。

结论可以先用四句话概括：

- **更大的模型，在 RL 阶段更省算力，也更省数据。** 同样的算力或同样的唯一数据，大模型的 test loss 更低。
- **性能与资源量呈 log-log 线性关系。** 也就是一条幂律：log L = −k(N)·log X + E(N)，X 可以是算力 C，也可以是数据 D。
- **学习效率 k(N) 会随模型规模上升，但上升会饱和。** 32B 之后，边际效率增益明显变小，逐渐逼近一个拟合出的上限 K_max。
- **数据受限时，总量比“唯一性”更重要。** 固定总训练量，重复因子 τ 不超过 25 时，最终性能几乎不降；到 τ=100 才出现明显过拟合。

这四条结论听起来不刺激，但它们把 RL 后训练从“训着看”往“可测量、可外推”推了一步。下面按论文的结构逐段拆开，最后给出十二条边界和一份工程清单。

![RL 后训练的三种资源约束](images/fig01-three-regimes.png)

*图 1：论文把问题拆成三种约束：算力受限、数据受限、数据复用。三者共用一套 log-log 拟合，区别只在横轴是什么。*

## 00 | 论文速览：这是一次测量，不是一张排行榜

| 项目 | 内容 |
|---|---|
| 题目 | Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning |
| 作者 | Zelin Tan、Hejia Geng、Xiaohang Yu、Mulei Zhang、Guancheng Wan、Yifan Zhou、Qiang He、Xiangyuan Xue、Heng Zhou、Yutao Fan、Zhongzhi Li、Zaibin Zhang、Guibin Zhang、Chen Zhang、Zhenfei Yin、Philip Torr、Lei Bai |
| 机构 | 中国科学技术大学、上海人工智能实验室、牛津大学、帝国理工学院、佐治亚大学、香港中文大学、中国科学院、大连理工大学、新加坡国立大学、武汉大学 |
| 版本 | arXiv:2509.25300；v1 2025-09-29，v4 2026-04-17；ACL 2026 |
| 实验规模 | 63 次 RL 微调；5 万多道数学题；Qwen2.5 0.5B–72B；Llama 3 1B–70B |
| RL 算法 | GRPO；二元可验证奖励（对 1，错 0） |
| 训练框架 | VeRL |
| 主指标 | test loss L = 1 − PassRate；在同分布 500 题留出集上评估 |
| 核心公式 | log L(N,X) = −k(N)·log X + E(N)；k(N) = K_max / (1 + N_0/N) |
| 主要产物 | 一套可拟合、可跨模型/跨时间外推的 RL scaling 描述 |
| 开源 | 代码：github.com/tanzelin430/Mathematical-Reasoning-RL-Scaling-Law；数据：HuggingFace Artemis0430/GURU-MATH-CL |

如果只记三句话：

- **RL 的损失曲线，在观测范围内是一条 log-log 直线。** 斜率是学习效率，截距是曲线的整体高度。
- **大模型更高效，但效率有上限。** k(N) 随 N 上升，32B 之后边际增益变小；这不等于性能已经饱和。
- **数据不够时，重复训练是便宜的杠杆。** 但“重复 25 遍”不是普适常数，更不是越多越好。

论文的章节可以这样读：

| 章节 | 回答的问题 |
|---|---|
| §1 引言 | 为什么 RL 后训练需要自己的 scaling 语言 |
| §2 实验设置 | 用什么模型、数据、算法和评测口径 |
| §3.1 算力受限 | 固定 FLOPs，选哪个模型 |
| §3.2 数据受限 | 固定唯一数据，选哪个模型 |
| §3.3 跨架构 | 换到 Llama 3，规律还在不在 |
| §3.4 数据复用 | 同一批数据能重复多少遍 |
| §3.5 域迁移 | 数学 RL 能不能迁移到代码、STEM、逻辑 |
| §5 讨论 | 这套结论依赖什么、不依赖什么 |
| 附录 | 拟合细节、损失分解模型、GRPO 消融、SOTA 对照 |

关键数字先放在这里，后文会逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| 63 | §1 | 论文口径的 RL 微调总次数，不是 63 个不同尺寸 |
| 0.5B–72B | §2 | Qwen2.5 的七个尺寸；同一架构，规模是唯一变量 |
| 50k+ | §1 | 数学训练题数量；来自 guru-RL-92k 的数学子集 |
| 500 | §2 | 同分布留出评估集；另有多个下游基准 |
| 3 次 | §3 | 每个 Qwen 配置重复三次，报告均值与标准误 |
| R² > 0.99 | §3.1–§3.3 | 主拟合的决定系数；附表最低 0.994 |
| K_max ≈ 0.13–0.16 | 表 4 | Qwen2.5 的效率上限；Base 与 Instruct、Intra 与 Inter 略有差异 |
| N_0 ≈ 11–28B | 表 4 | 效率走到半程的模型规模；不同配置不同 |
| τ ≤ 25 | §3.4 | 数据复用基本无损的区间；τ=100 明显过拟合 |
| 6NT | 附录 C.1 | FLOPs 估算：前向 2NT，反向 4NT |

## 01 | 为什么 RL 需要一套自己的 scaling 语言

预训练 scaling law 的起点很干净：交叉熵损失随模型规模 N、数据量 D、算力 C 平滑下降，通常可以用幂律描述。Kaplan 等人的工作给出了三条幂律，Chinchilla 进一步指出，在固定算力下，参数量和数据量应该近似等比例增长。这套语言之所以有用，是因为它能在小规模实验上拟合，再外推到大规模，指导算力分配。

RL 后训练有几个不一样的地方。

第一，**RL 没有预训练那样一个固定的“环境”**。文本任务的“环境”是人类构造的数据集和奖励函数，不是一个像棋盘或蛋白质结构那样定义清晰的环境。论文在讨论里说得很直接：文本 LLM 缺少一个良定义的 RL 环境，只能用人构造的数据集做代理。

第二，**指标有界**。预训练的损失可以一直降；RL 的通过率在 0 到 1 之间，天然有天花板。用一个有界的指标拟合幂律，必须小心外推。

第三，**RL 的数据会被反复使用**。预训练通常一个 token 只出现一次（或少数几次），RL 的一个提示会被采样多次，策略更新后又会重新采样。数据“唯一性”和“总训练量”不是一回事。

第四，**RL 的曲线更短、更吵**。预训练可以跑几万亿 token，RL 的步数通常少得多，评估点也少；训练不稳定、熵塌缩、长度漂移都会让曲线偏离。

把两套 scaling 放在一起，差别会更清楚：

| 维度 | 预训练 scaling | RL 后训练 scaling |
|---|---|---|
| 横轴 | 参数量、token 数、FLOPs | 模型规模、唯一数据、累计算力、复用因子 |
| 指标 | 交叉熵损失 | test loss = 1 − 通过率 |
| 数据 | 通常单遍 | 可重复采样，策略会变 |
| 曲线 | 幂律 | 观测范围内 log-log 线性，斜率随 N 饱和 |
| 主要误差源 | 优化、数据分布 | 奖励噪声、采样方差、训练不稳定 |

这张表也解释了论文为什么值得做：预训练的 scaling 语言不能直接搬过来，但“用资源量做横轴、用曲线做比较”的方法论可以。

论文因此没有直接套用预训练的幂律，而是先定义了一个统一的测量对象：

> test loss L = 1 − PassRate

这里 PassRate 是模型在留出集上的通过率，L 越低越好。论文特意说明，用“test loss”这个词是为了和经典 neural scaling law 文献保持一致；在 RL 里，最大化奖励等价于最小化 L。

然后，论文把问题拆成三种资源约束：

| 场景 | 固定的量 | 要选的量 | 问题 |
|---|---|---|---|
| 算力受限 | 总算力 C | 模型 N、数据 D | 同样的 FLOPs，哪个模型损失最低 |
| 数据受限 | 唯一数据 D | 模型 N、算力 C | 同样的数据，哪个模型学得最多 |
| 数据复用 | 总数据量 D_total | 重复因子 τ | 同一批数据重复多少遍仍然不伤泛化 |

三种场景共用一个拟合形式。这是论文最核心的方法论选择：**不把 RL 当成一堆互不相干的技巧，而是把它当成一条可以用资源量做横轴的曲线。**

![一条 log-log 直线，两个参数](images/fig02-loglinear-law.png)

*图 2：在 log-log 坐标下，test loss 随资源量近似线性下降。斜率 k(N) 是学习效率，截距 E(N) 是曲线高度；换一条横轴，斜率不变。*

## 02 | 实验设计：把变量控制到只剩模型规模

这篇论文的实验设计，价值不低于结论本身。它尽量把“模型规模”以外的变量固定住。

### 模型：同一家族，七个尺寸

主实验用 Qwen2.5 系列：0.5B、1.5B、3B、7B、14B、32B、72B。七个尺寸共享同一套架构，因此参数量 N 是唯一变化的规模变量。每个尺寸都分 Base 和 Instruct 两个版本，每个配置重复三次，报告均值与标准误。

论文在引言里说“63 个 LLM”（v1 摘要写的是 54 次实验，v4 更新为 63；本文以 v4 为准）。这个数字容易被误读。主实验的 Qwen2.5 部分是 7 个尺寸 × 2 个版本 × 3 次重复 = 42 次；其余来自 Llama 3 跨架构实验和补充消融。**63 是总训练次数，不是 63 个不同尺寸，也不是 63 个独立模型族。**

跨架构实验用 Llama 3：Llama-3.2-1B/3B-Instruct 和 Llama-3.1-8B/70B-Instruct，覆盖 1B 到 70B。它用来回答一个自然的问题：这套规律是 Qwen 特有的，还是 RL 后训练更普遍的性质？

### 数据：数学题，按难度排序

训练数据是 Reasoning360 项目的 guru-RL-92k 数据集的数学子集，经过去重和难度过滤。论文又按难度从易到难排序——难度用 Qwen2.5-7B-Instruct 的通过率来估计，通过率越低越难——以支持课程学习。

这个细节很重要：**数据复用实验里，课程顺序也被保留。** 每个子集内部按难度排序，跨 epoch 重复同样的难度 schedule，而不是重新打乱。这样，不同 τ 之间的差异更可能来自“重复”本身，而不是分布或顺序的偶然变化。

评估分两部分：

- **主指标**：从训练分布中留出的 500 道同分布数学题。
- **泛化旁证**：GSM8K（1319 题）、MATH-500（500 题）、AMC2023（40 题）、AIME2024（30 题）、HumanEval（164 题）、SuperGPQA（200 题）、Zebra Puzzle（200 题）。

### 算法：GRPO + 二元奖励

RL 算法是 GRPO。它对同一个提示采样一组输出，用组内奖励的均值和标准差做归一化，得到优势：

> Â_i,t = (r_i − mean(r)) / std(r)

训练奖励是二元的：答案正确得 1，错误得 0。没有 reward model，没有过程奖励，没有密集奖励。这一点决定了论文的结论不能直接套到 RLHF 或开放式任务上。

超参数如下：

| 超参数 | 取值 |
|---|---|
| 学习率 | 1e-6 |
| 批大小 | 512 |
| KL 系数 | 0.001 |
| Rollout 温度（训练） | 1.0 |
| Rollout 温度（评估） | 0.7 |
| 裁剪比例（上下） | 0.2 |
| 输入长度 | 2048 |
| 输出长度 | 4096 |

### 算力：6NT

论文用 6NT 估算训练 FLOPs：一次前向约 2NT，一次反向约 4NT，合计 6NT。N 是非嵌入参数，T 是处理的 token 数。逐步累计，得到整条训练曲线的 C。

这里有一个复现时要注意的口径：**RL 的算力不只有训练，还有生成。** 论文的 6NT 是训练步的估算；生成侧的开销是否完全计入、如何计入，正文没有展开。如果你要复现“同样的 FLOPs”这个比较，最好按自己的实现把生成和训练的 token 都记清楚，否则横轴会对不齐。

### 两种预测协议

论文用两种方式检验拟合的可预测性：

- **Inter-model Extrapolation（跨模型外推）**：用 0.5B–32B 的曲线拟合参数，预测没参与拟合的 72B。
- **Intra-model Prediction（跨时间预测）**：用某个模型的早期训练点拟合，预测它剩余训练过程的轨迹。

这两个协议回答的问题不同。前者检验“规律能不能跨规模”，后者检验“规律能不能跨时间”。两者都报告 R² > 0.99。

论文的原始数据表还报告了三次重复的标准误：Qwen 各尺寸的 SEM 大约 0.003–0.009（Base）和 0.004–0.008（Instruct），Llama 70B 约 0.024。模型尺寸之间的差距通常远大于这个范围，所以主趋势是稳的；但相邻尺寸的小差距（例如 32B 与 72B 的某些指标）需要把误差条一起看。

![两种预测协议](images/fig03-two-protocols.png)

*图 3：左边是用小模型预测大模型，右边是用早期训练预测后期训练。两种协议共同支撑“可外推”这个主张。*

## 03 | 核心公式：一条直线，两个参数

论文的主公式是：

> log L(N,X) = −k(N)·log X + E(N)

其中 X 可以是累计算力 C，也可以是唯一数据量 D。k(N) 是学习效率，也就是 log-log 图上的斜率绝对值；E(N) 是截距，决定曲线整体高度。

如果 k 是常数，这就是一条标准幂律。论文的发现是，k 不是常数，而是随模型规模 N 变化，并且变化会饱和：

> k(N) = K_max / (1 + N_0/N)

这个式子有三个参数：

| 参数 | 含义 | 直观解释 |
|---|---|---|
| K_max | 学习效率的上限 | 模型再大，斜率也不会超过它 |
| N_0 | 半程规模 | 当 N = N_0 时，k 达到 K_max 的一半 |
| E(N) | 截距 | 曲线在 log X = 0 处的外推高度，不是训练起点的 loss |

把 k(N) 代回主公式，就得到完整的描述：**损失随资源量按幂律下降，但下降的斜率本身随模型规模上升，并逐渐逼近上限。**

论文还证明了算力版和数据版的一致性。假设 C = N·D·φ（φ 是一个正的比例常数），把 C 代入算力公式：

> log L(N,C) = −k_C(N)·log(N·D·φ) + E_C(N)
>
> = −k_C(N)·log D + [E_C(N) − k_C(N)·log(N·φ)]

和数据版 log L(N,D) = −k_D(N)·log D + E_D(N) 逐项比较，可以得到：

> k_C(N) = k_D(N) = k(N)
>
> E_C(N) = E_D(N) + k(N)·log(N·φ)

也就是说，**同一个模型，在算力轴和数据轴上，斜率应该相同，截距相差一个已知的平移。** 论文的拟合结果与这个关系一致。这是公式内部的自洽性检验，不是额外的独立证据，但它说明两条轴不是两个拼凑的故事。

拟合参数如下（表 4，R² 均大于 0.99）：

| 配置 | 场景 | K_max | N_0（B） | R² |
|---|---|---:|---:|---:|
| Qwen2.5 Base · L(N,C) | Intra | 0.135 | 13.1 | 0.996 |
| Qwen2.5 Base · L(N,C) | Inter | 0.152 | 17.4 | 0.994 |
| Qwen2.5 Base · L(N,D) | Intra | 0.135 | 11.5 | 0.995 |
| Qwen2.5 Base · L(N,D) | Inter | 0.163 | 17.0 | 0.995 |
| Qwen2.5 Instruct · L(N,C) | Intra | 0.128 | 17.3 | 0.997 |
| Qwen2.5 Instruct · L(N,C) | Inter | 0.144 | 28.3 | 0.995 |
| Qwen2.5 Instruct · L(N,D) | Intra | 0.133 | 17.1 | 0.997 |
| Qwen2.5 Instruct · L(N,D) | Inter | 0.148 | 27.2 | 0.995 |
| Llama 3 Instruct · L(N,C) | Intra | 0.089 | 11.3 | 0.998 |
| Llama 3 Instruct · L(N,C) | Inter | 0.074 | 8.5 | 0.995 |
| Llama 3 Instruct · L(N,D) | Intra | 0.091 | 12.7 | 0.998 |
| Llama 3 Instruct · L(N,D) | Inter | 0.087 | 11.8 | 0.997 |

这张表有三个读法。

第一，**Intra 和 Inter 的 K_max、N_0 不完全一样，但很接近。** 这说明拟合对“用哪些点”不是特别敏感，但也提醒我们：这些参数是拟合值，不是自然常数。

第二，**Base 和 Instruct 的 K_max 接近，N_0 不同。** Instruct 的 N_0 更大（17–28B vs 11–17B），意味着它达到半程效率所需的模型规模更大；但它的 K_max 略低。两者叠加，就是“起点更高、斜率略低”的曲线。

第三，**Llama 的 K_max 明显更低**（0.074–0.091 vs Qwen 的 0.128–0.163）。函数形式能迁移，绝对效率不能。这一点后文还会展开。

把 K_max 和 N_0 代回 k(N)，可以算出各尺寸的拟合斜率。下面这张表是按论文参数重算的，不是论文原表：

| 模型规模 | Base k(N) | Instruct k(N) | Base 相对上一档 |
|---:|---:|---:|---:|
| 0.5B | 0.0050 | 0.0036 | — |
| 1.5B | 0.0139 | 0.0102 | 2.8× |
| 3B | 0.0252 | 0.0189 | 1.8× |
| 7B | 0.0470 | 0.0369 | 1.9× |
| 14B | 0.0697 | 0.0572 | 1.5× |
| 32B | 0.0958 | 0.0831 | 1.4× |
| 72B | 0.1142 | 0.1032 | 1.2× |

这张表比公式更直观：**从 0.5B 到 3B，k 涨了约 5 倍；从 32B 到 72B，只涨了约 20%。** 所谓“效率饱和”，在数字上就是这个意思。

这条公式能做的，是在观测范围内插值和一档外推；它不能做的，是从第一性原理预测 K_max，也不能保证换任务后参数不变。论文的拟合是现象学的：它把曲线压缩成三个数，方便比较和规划，但不解释为什么是这三个数。读的时候把它当成“可操作的总结”，比当成“自然常数”更合适。

![效率确实在涨，但边际增益在缩小](images/fig04-efficiency-saturation.png)

*图 4：左图是四条 k(N) 曲线，右图是拟合出的 K_max。Qwen 的 K_max 约 0.13，Llama 约 0.09；曲线形状相同，常数不同。*

## 04 | 算力受限：大模型更省算力，但效率增益会饱和

算力受限的问题可以写成：

> 在 FLOPs(N,D) = C_const 的约束下，选择 N 和 D，使 L(N,D) 最小。

论文的观察很直接：在 0.5B–72B 范围内，同样的算力预算下，更大的模型 test loss 更低，Base 和 Instruct 都是如此。损失随算力的下降在 log-log 图上近似一条直线，可以用前面的公式拟合。

更有说服力的是预测实验。论文用 0.5B–32B 的曲线拟合参数，预测 72B 的学习效率；预测线和 72B 的真实轨迹对得很准。另一组实验只用每个模型的早期训练点拟合，预测剩余训练；预测也和真实曲线重合。这就是论文说“可预测”的主要证据。

然后是对 k_C(N) 的分析。k_C(N) 随 N 上升，但在 32B 之后，增量明显变小。论文的原话是：效率增益并不是均匀线性的，超过 32B 后，k_C(N) 的增长减弱，出现效率饱和。

把 k 换算成更直观的量级：在 72B 上，Base 的 k≈0.114（自然对数），算力每增加 10 倍，局部线性近似给出的 loss 下降约 0.114×ln10≈0.26，也就是通过率提高约 26 个百分点；同样一个数量级，7B 的 k≈0.047，只对应约 11 个百分点。这个对比说明“大模型更省算力”不是一句感觉，而是可以算出来的斜率差。注意这是拟合区间内的局部量级，不能无限外推。

这里有一个容易被误读的地方。**“效率饱和”不等于“性能饱和”。** k 是斜率，斜率变小只意味着“同样翻一倍资源，多换来的 loss 下降变少”；只要 k 还是正的，损失仍然可以继续下降。论文拟合的 K_max 是斜率的上限，不是通过率的上限。混淆这两个概念，就会把“边际收益递减”读成“模型再大也没用”。

论文还提到一个更细的现象：在等价算力预算下，32B 在早期可能优于 72B，因为小模型能跑更多训练步；随着预算增加，72B 才体现出更高的效率。这被论文称为“模型规模与训练步数之间的潜在权衡”。

这个说法值得单独标一个问号。在论文的 Base 主图里，72B 的外推虚线在整个重叠区间都低于 32B，并没有画出一个清晰的“先输后赢”的交叉。更稳妥的读法是：**大模型每单位算力的效率更高，但达到同样步数需要更多算力；所谓 trade-off，是“同算力下的 token 数”和“同 token 数下的模型能力”之间的差别，而不是图上一条肉眼可见的交叉线。** 如果你要引用“32B 早期赢 72B”，最好同时说明这是论文的定性表述，主图并不直接支持一个明确的交叉点。

从工程角度看，这一节的结论要加一个限定：**论文比较的是 RL 阶段的算力，不含预训练成本。** 一个 72B 模型在 RL 阶段比 32B 更省算力，不代表从零开始训一个 72B 更划算。预训练账、推理账、RL 账要分开算。

## 05 | 数据受限：换一条横轴，规律还在

数据受限的问题可以写成：

> 在唯一数据量 D = D_const 的约束下，选择 N 和 C，使 L(N,C) 最小。

论文在不同 D 的约束下训练不同尺寸的模型，观察 test loss 随 D 的变化。结果和算力轴高度对称：

- 更大的模型在同样的唯一数据下 test loss 更低，样本效率更高。
- 损失随数据量也呈 log-log 线性，可以用同形式的公式拟合。
- k_D(N) 也随 N 上升，并在 32B 之后饱和。
- 跨模型预测（用 0.5B–32B 预测 72B）和跨时间预测都成立，R² > 0.99。

从拟合参数看，在 intra-model 拟合里，k_C 和 k_D 的 K_max 几乎一样（Base 都是 0.135，Instruct 0.128 vs 0.133），N_0 也很接近。这和上一节的一致性推导吻合：**算力和数据不是两条独立的轴，而是同一条学习曲线在两个坐标下的投影。**

Base 和 Instruct 的差别也值得记一笔。Instruct 的起点更低（同样的算力/数据下 loss 更小），但 k 略低；这意味着它赢在起跑线，而不是赢在斜率。随着资源增加，Base 的曲线可能逐渐追近；论文没有把这一点作为主结论，但参数表里的 K_max 和 N_0 已经暗示了这种“起点 vs 斜率”的交换。

这一节最实用的结论是：**当高质量数据比算力更稀缺时，优先选更大的模型，而不是把算力堆在更小的模型上。** 前提是数据分布和任务不变；如果数据本身很窄，大模型也可能更快过拟合，这一点下一节会讨论。

## 06 | 数据复用：τ≤25 基本无损，τ=100 才过拟合

数据受限的现实版本通常不是“没有数据”，而是“只有一小批数据，但可以反复用”。论文因此设计了数据复用实验。

实验的构造很干净：

- 固定总数据量 D_total。
- 选择重复因子 τ，唯一子集大小 = D_total / τ。
- 每个子集内部按难度排序，跨 epoch 保持同样的课程顺序。
- 每个 run 的子集独立采样，而不是从大子集里嵌套采样，以减少采样偏差。
- 所有 run 的总训练量相同，差异只来自“唯一子集大小”和“重复次数”。

结果可以用一句话概括：**最终性能主要由总训练量决定，而不是由样本唯一性决定。**

具体来说：

- τ ≤ 25 时，最终 test loss 与 τ=1 的差异很小，没有显著退化。
- τ = 50 在图上开始进入过渡带，略高于 τ=25，但论文没有把它单列为阈值。
- τ = 100 时，出现明显的过拟合，最终 loss 上升。

这和“数据受限 scaling”领域的直觉一致，但给出了一个更乐观的区间：在数学 RL、7B 模型、这套课程和 GRPO 设置下，**同一批数据重复二十多遍，几乎不掉点。** 对数据稀缺的团队，这是一个很便宜的杠杆。

但要注意三点。

第一，**25 不是普适常数。** 它依赖任务、模型、数据难度分布、课程顺序和训练步数。换到代码、逻辑、开放式任务，阈值可能移动。

第二，**“无显著退化”说的是最终 test loss，不是每一个中间指标。** 重复数据可能改变训练动态、熵、输出长度，只是最终的同分布通过率没有明显变化。

第三，**τ=100 的过拟合是真实存在的。** 数据复用不是免费的午餐；当重复次数足够高，模型会记住样本，泛化开始受损。

![数据复用：总量比唯一性更重要](images/fig05-data-reuse.png)

*图 5：左边是实验构造，所有 run 的总数据量相同；右边是最终 loss 随 τ 的变化，τ≤25 基本平，τ=100 明显上升。*

## 07 | 跨架构：Llama 3 也拟合得上，但常数不同

Qwen2.5 上的规律，换一个模型家族还成立吗？论文用 Llama 3 Instruct 做了同样的实验：1B、3B、8B、70B，相同的 GRPO 配置，相同的留出评估。

结果是：**函数形式成立，绝对参数不同。**

- 算力轴和数据轴的拟合都达到 R² > 0.99。
- k(N) 仍然随模型规模上升，并呈现饱和形态。
- 但 Llama 的 K_max 只有 0.074–0.091，约为 Qwen 的一半到七成。
- Llama-70B 的留出通过率约 45%–50%，Qwen-72B 约 59%–62%（不同表格口径略有差异）。

论文的解释是：RL 后训练的 scaling 动态更多由优化过程本身决定，而不是由基座架构的某个特定属性决定；所以函数形式可以跨架构，但效率常数会随模型家族、预训练数据、指令微调方式变化。

这个解释要读得细一点。**“architecture-agnostic”说的是曲线形状，不是曲线高度。** 如果只看“R² > 0.99”就宣称“Llama 和 Qwen 的 RL scaling 一样”，那就过度解读了。Llama 的 K_max 低一截，意味着在同样的模型规模下，它每翻一倍资源换来的损失下降更少；这可能是基座能力、数据分布、指令微调、tokenizer 等多种因素的结果，论文没有做进一步归因。

Llama 的 K_max 低，可能是基座能力、预训练数据、tokenizer、指令微调方式共同作用的结果；论文没有做消融，所以只能把它当作“家族差异”，不能归因到单一因素。

从使用角度，这一节的价值是：**这套拟合方法可以迁移，但参数要重新拟合。** 不要拿 Qwen 的 K_max 去预测 Llama，也不要拿 Llama 的 N_0 去套 Qwen。

## 08 | 泛化：数学内部会迁移，数学外部很难

论文用一套多域基准评估 RL 后的模型：数学（GSM8K、MATH-500、AMC2023、AIME2024）、代码（HumanEval）、STEM（SuperGPQA）、逻辑（Zebra Puzzle）。

结果分成三档：

| 基准类型 | 代表任务 | 论文报告的方向 |
|---|---|---|
| 同分布数学 | 500 题留出集 | 稳定下降 |
| 其他数学 | GSM8K、MATH-500、AMC2023、AIME2024 | 同域迁移，通常变好 |
| 代码 / STEM | HumanEval、SuperGPQA | 提升有限，接近持平 |
| 逻辑 | Zebra Puzzle | 较大模型出现负迁移 |

**同域迁移**是清晰的：在没见过的数学题上，test loss 随训练算力/数据下降，说明 RL 学到的不是死记硬背，而是可迁移的数学解题策略。难度越高的基准，提升的绝对值可能越明显，但曲线也更吵。

**跨域迁移**则很弱。论文的总体判断是：数学 RL 对代码和 STEM 的帮助有限，对逻辑推理甚至可能有害。附录的 training-curve 图显示，14B 等较大模型在 Zebra Puzzle 上的 loss 随训练上升，这是一个明确的负迁移信号。

这里有一个读图上的细节值得保留。论文的汇总对比图里，HumanEval 的“预训练 vs RL 后”并不是完全水平的，某些规模上有可见变化；但附录的按训练量展开的曲线又接近持平。两套图的结论不完全一致，论文的正文采用了更保守的“有限迁移”。**引用时用“有限迁移”或“方向性证据”，不要用“完全不迁移”。**

一个可能的解释是：RL 的奖励只覆盖数学答案的对错，策略没有机会学习代码的语法约束、STEM 的事实知识或逻辑题的约束传播；它优化的是一个很窄的目标，因此很容易在分布内变得更强、在分布外保持原样甚至退化。这不是论文证明的机制，但它和“负迁移”的观察一致。

这一节对工程的启示很直接：**如果你的目标是多域能力，不要指望数学 RL 自动带出来。** 需要在数据里显式加入代码、科学、逻辑任务，或者做多域混合训练。数学 RL 是一个专科训练，不是通用推理的开关。

![泛化地图：数学内部会迁移，数学外部很难](images/fig07-generalization-map.png)

*图 6：同分布数学和其他数学基准变好；代码/STEM 提升有限；逻辑任务在较大模型上出现负迁移。*

## 09 | 和 SOTA 对照：RL 后的 Qwen2.5 能打到哪

论文在附录里做了一张 sanity check：把 RL 后的 Qwen2.5 和 Qwen3、GPT-OSS 放在同一个 500 题留出集上比 Pass@1。

| 模型 | 规模 | 类型 | Pass@1 |
|---|---|---:|---:|
| Qwen2.5-Instruct（RL 后） | 7B | Dense | 0.380 |
| Qwen2.5-Instruct（RL 后） | 14B | Dense | 0.488 |
| Qwen2.5-Instruct（RL 后） | 32B | Dense | 0.590 |
| Qwen2.5-Instruct（RL 后） | 72B | Dense | 0.617 |
| Qwen2.5-Base（RL 后） | 32B | Dense | 0.540 |
| Qwen2.5-Base（RL 后） | 72B | Dense | 0.607 |
| Qwen3 | 8B | Dense | 0.366 |
| Qwen3 | 32B | Dense | 0.412 |
| Qwen3 | 235B-A22B | MoE | 0.602 |
| GPT-OSS | 20B | MoE | 0.556 |
| GPT-OSS | 120B | MoE | 0.660 |

读这张表要注意三件事。

第一，**这是论文自己的 500 题留出集，不是标准 benchmark。** 它适合做同口径对照，不适合直接和公开榜单上的 AIME、MATH 分数比较。

第二，**Qwen3 的尺寸是“邻近尺寸”，不是严格同尺寸。** 0.5B/1.5B/3B/7B 列用的是 Qwen3 0.6B/1.7B/4B/8B；30B 是 A3B MoE；235B 是 A22B MoE。跨尺寸、跨架构的比较只能看趋势，不能当严格控制变量。

第三，**同一篇论文的两张表，72B-Instruct 的数字并不完全一致。** 附录的原始数据表给出最终 test loss 0.4320（约 56.8% 通过），SOTA 表给出 Pass@1 0.617。两张表的评估口径（最终点 vs 收敛点、采样方式、是否取最佳 checkpoint）在正文没有完全对齐。引用时保留出处，不要把 0.432 和 0.617 混算。

在这个口径下，论文的结论是：RL 后的 Qwen2.5 32B/72B 能匹配或超过同尺寸的 dense Qwen3；MoE 模型在更大规模上也能达到接近 0.6 的水平；GPT-OSS-120B 在 0.660 领先。这是一个“方法有效”的旁证，不是“SOTA 通杀”的宣言。

## 10 | 附录里的第二套模型：把损失拆开

主公式是一个简洁的现象学描述：log L 对 log X 线性，斜率随 N 饱和。附录里，作者又给了一个更“有结构”的模型，试图解释损失由什么组成。

分解式是：

> L(N,D) = L_∞ + G(N) + λ(N)·P(N,D)

其中：

| 项 | 含义 |
|---|---|
| L_∞ | 不可约损失；任务本身的噪声和不确定性，模型再大、数据再多也消不掉 |
| G(N) | 模型容量造成的地板；有限 N 在无限数据下的渐近损失 |
| λ(N) | 可学习容量；后训练最多能从这个地板之上再降多少 |
| P(N,D) | 学习进度；在数据量 D 下，可学习容量实现了多少，取值 0 到 1 |

这个分解的实用价值在于，它把“该扩模型还是该扩数据”拆成了两个不同的问题：如果 G(N) 很大，扩模型能降低容量地板；如果 λ(N)·(1−P) 很大，扩数据能释放更多可学习容量；如果 L_∞ 很大，说明任务本身噪声高，再多资源也收益有限。论文没有把这三个诊断做成决策规则，但这是它比主公式多出来的一层解释力。

具体参数化是：

> G(N) = (N_0/N)^α
>
> P(N,D) = 1 / (1 + (D/D_0(N))^β)

合起来就是：

> L(N,D) = L_∞ + (N_0/N)^α + λ(N) / (1 + (D/D_0(N))^β)

这个模型拟合同样的数据，用每条曲线前 30% 的训练步数做 intra-model 预测，R² 约 0.995。跨模型外推时，固定全局指数，只为 72B 校准 λ(72B) 和 D_0(72B) 两个参数，曲线也能对上。

拟合参数如下（Base 模型，前 30% 步数）：

| 模型规模 | D_0 | λ | R² |
|---:|---:|---:|---:|
| 3B | 5109.6 | 0.0734 | 0.995 |
| 7B | 3725.6 | 0.1882 | 0.995 |
| 14B | 4554.8 | 0.2520 | 0.995 |
| 32B | 3576.0 | 0.3279 | 0.995 |
| 72B | 5861.6 | 0.3084 | 0.995 |

这张表有两个值得注意的地方。

第一，**λ(N) 并不是严格单调的。** 从 3B 到 32B 上升（0.073 → 0.328），但 72B 反而降到 0.308。论文自己也说，λ(N) 的单调依赖是“非平凡的”，精确建模需要额外假设。这说明这个分解模型的解释力还在早期。

第二，**D_0(N) 也没有简单的单调关系。** 3B 是 5109.6，7B 是 3725.6，14B 是 4554.8，32B 是 3576.0，72B 是 5861.6。它更像是在几千这个量级上波动，而不是随 N 平滑变化。

这个分解模型和主公式怎么接上？论文定义了一个“有效斜率”：

> k(N,D) = −∂log L / ∂log D

对分解式求导，可以得到一个在 D_0 附近达到最大的 k(N,D)，其最大值可以写成：

> k_max(N) = K_max / (1 + S(N))
>
> K_max = β/2
>
> S(N) = 2·(L_∞ + (N_0/N)^α) / λ(N)

也就是说，主公式里的 k(N) 可以看作这个有效斜率的一阶近似：主公式负责“可预测”，分解模型负责“可解释”。

论文把分解模型放在附录，而不是主文，理由是几个关键项还没有被充分确定：λ(N) 怎么构造、D_0(N) 怎么随 N 变化、预训练过程怎么影响后训练、预训练与后训练任务错配怎么建模。这些都没有答案。**所以它是一个研究地图，不是主结论。**

![附录里的第二套模型：把损失拆开](images/fig08-loss-decomposition.png)

*图 7：损失可以拆成不可约地板、容量差距和可学习容量三部分。数据变多，压缩的是可学习部分；地板和容量差距不会消失。*

## 11 | GRPO 的 rollout 消融：G 越大越省数据，最优 G 随算力变

附录里还有一个 7B 上的 GRPO 消融，测试 rollout 组大小 G ∈ {4, 8, 16, 32}。

两个视角：

- **数据视角**：G 越大，同样的唯一样本数下 test loss 越低。G=32 的样本效率最好。直觉是，每个提示采样更多回答，优势估计的方差更小，梯度更新更有效。
- **算力视角**：最优 G 不是固定的，而是随总算力预算变化。低预算时小 G 更划算，高预算时大 G 更优。原因是 G 增大既能降低方差，也会增加每次更新的 FLOPs；两者之间存在权衡。

这个消融只在 7B 上做，不能当成普适定律。但它给了一个很实用的提醒：**G 不是一个“默认值”，而是一个应该随算力预算调整的超参数。** 很多团队把 G 固定成 8 或 16，然后在不同预算下比较方法；如果 G 没有跟着预算调，比较可能不公平。

## 12 | 十二条边界与易误读点

这篇论文的结论很有用，但适用范围比标题看起来窄。下面十二条，是引用时最容易被带偏的地方。

**第一，test loss 不是交叉熵，也不是通用能力。** 它等于 1 − PassRate，是在 500 道同分布数学题上的通过率。它依赖模型、数据、奖励和验证集构造。跨论文、跨数据集比较绝对值，意义有限。另外，500 题本身有抽样误差：在通过率 0.6 附近，二项标准误约 2.2 个百分点，95% 区间约 ±4 个百分点。论文报告的三次运行 SEM 是另一层误差（约 0.3–2.4 个百分点）。两者叠加，小于约 4 个百分点的排名差异不宜过度解读。

**第二，63 是训练次数，不是 63 个尺寸。** 主实验的 Qwen2.5 部分是 7 个尺寸 × 2 个版本 × 3 次重复 = 42 次；其余是 Llama 3 和补充消融。引用“63 个模型”时，最好说“63 次 RL 微调”。

**第三，效率饱和是拟合结果，不是已被证明的物理定律。** K_max 是一个渐近参数；数据只到 72B，超过 72B 的行为没有被验证。论文自己也把“更大规模”列在 limitations 里。

**第四，“大模型更高效”说的是 RL 阶段。** 它不含预训练成本，也不含推理成本。一个 72B 在 RL 阶段比 32B 省算力，不代表从零训 72B 更便宜，也不代表部署 72B 更便宜。

**第五，inter-model 是“预测大一档”，不是任意外推。** 用 0.5B–32B 拟合、预测 72B，是一次跨一个数量级以内的外推。把它说成“可以从 1B 预测 1T”就过度了。

**第六，R² > 0.99 是拟合优度，不是因果证明。** 它说明曲线在观测范围内很直，不说明背后的机制就是幂律，也不保证换任务、换奖励、换算法后仍然成立。

**第七，τ≤25 是局部结论。** 它依赖数学任务、7B 模型、GRPO、课程顺序和这套数据。25 不是常数，τ=100 的过拟合是真实存在的。

**第八，OOD 迁移是方向性证据，不是“完全不迁移”。** 论文的总体判断是有限迁移，但汇总图和附录曲线并不完全一致；HumanEval 在部分规模上有可见变化。引用时用“有限”，不要用“零”。

**第九，32B 早期赢 72B 的说法，在主图上并不明显。** 论文正文有这句定性描述，但主图的 72B 外推线在整个重叠区间都低于 32B。更稳妥的读法是“同算力下的 token 数与同 token 数下的能力之间存在权衡”，而不是“图上有一条清晰的交叉线”。

**第十，只覆盖 dense 模型、GRPO、数学、二元奖励。** Qwen2.5 和 Llama 3 都是 dense；没有 MoE；没有 RLHF、奖励模型、密集奖励、多轮 agent、工具调用。把这些结论直接搬到开放式对话或 agent 任务，是没有依据的。

**第十一，绝对参数不能跨家族套用。** Qwen 的 K_max 约 0.13，Llama 约 0.09；N_0 也不同。函数形式可以迁移，参数必须重新拟合。

**第十二，同一篇论文的两张表，72B-Instruct 的数字不一致。** 原始数据表的 test loss 0.4320（约 56.8% 通过）和 SOTA 表的 Pass@1 0.617，口径没有在正文完全对齐。引用时保留出处，不要混算。

还有一条值得单独说：**“效率饱和”与“性能饱和”不是一回事。** 前者说斜率的上限，后者说通过率的上限。论文有证据支持前者，没有证明后者。把两者混为一谈，会得出“模型再大也没用”的错误结论。

![别把三件事混为一谈](images/fig06-three-concepts.png)

*图 8：水平、斜率、斜率的饱和是三个不同的概念；混用会把“边际收益递减”读成“性能饱和”。*

### 论文没有回答的问题

论文在讨论和 limitations 里列了几个明确的空白：

- **72B 以上会怎样。** 效率饱和的渐近行为没有被更大模型验证。
- **MoE 会怎样。** 只做了 dense 模型；MoE 的路由、专家 specialization 可能改变曲线。
- **多域会怎样。** 主要是数学；代码、科学、逻辑只作为 OOD 旁证，没有做多域联合训练的系统 scaling。
- **换算法会怎样。** 主实验只用 GRPO；DAPO、GSPO、CISPO、PPO 等是否改变 K_max 和 N_0，没有答案。
- **RLHF / 奖励模型 / 密集奖励会怎样。** 论文用的是二元可验证奖励；换成学习到的奖励模型，噪声和奖励黑客会改变曲线。
- **多轮、agent、工具调用会怎样。** 论文的实验是单轮生成 + 可验证答案；agentic RL 的 scaling 被列为 future work。
- **理论机制是什么。** 论文给出的是现象学拟合，不是从优化理论推导出的定律。

这些空白不影响论文的核心贡献，但决定了它的适用范围。把它当成“数学 RL 后训练的第一本测量手册”，比当成“RL 的终极 scaling law”更准确。

## 13 | 工程落地清单：把论文变成十二个检查项

如果要把这篇论文的方法论搬进团队，下面十二项可以直接当检查表。

| 序号 | 检查项 | 判断标准 |
|---:|---|---|
| 1 | 先固定模型、数据、奖励 | 一次只动一个变量，否则曲线不可归因 |
| 2 | 定义清楚的 holdout | 同分布留出；论文用 500 题 |
| 3 | 明确 L 的定义 | L = 1 − PassRate；不要和交叉熵混用 |
| 4 | 记录真实 token | FLOPs 按 6NT 估算；生成和训练的口径要一致 |
| 5 | 先画 log-log 再拟合 | 看是不是直线；不是直线就别硬套幂律 |
| 6 | 检查 k(N) 是否饱和 | 看 32B 之后的边际增益，而不是只看单点 |
| 7 | 分开算力轴和数据轴 | 两条轴都拟合；用 C = N·D·φ 做一致性检查 |
| 8 | 做 inter-model 预测 | 留出最大模型，不要用它参与拟合 |
| 9 | 做 intra-model 预测 | 用早期步数预测后段，检验曲线稳定性 |
| 10 | 数据复用做 τ 阶梯 | 至少测 1、5、25、50、100；固定总训练量 |
| 11 | OOD 单独评估 | 数学变好不等于代码/逻辑变好；注意负迁移 |
| 12 | 报告 R² 和不确定性 | 拟合优度不是因果；参数要带误差边界 |

再加三条流程建议：

- **先在小规模上把曲线跑稳，再谈外推。** 论文的 63 次实验不是一次跑完的；它是先建立拟合，再做跨模型/跨时间验证。
- **不要用单点分数比较方法。** 两个方法在某个预算点上的高低，可能只是曲线位置不同；要看整条曲线的斜率和截距。
- **把数据复用当成一个显式变量。** 如果你的数据很少，先测 τ 阶梯，再决定是扩数据还是加重复；不要默认“重复一定过拟合”。

![把论文变成一张工程检查表](images/fig09-checklist.png)

*图 9：从固定口径到外推验证的八步流程。核心顺序是“先固定、再拟合、后外推”。*

## 14 | 结论：三本账

这篇论文的贡献，可以拆成三本账。

**第一本是能力账。** 它证明了在 0.5B–72B、同分布数学、GRPO、二元奖励的受控设置里，RL 后训练的 test loss 可以用一条 log-log 直线描述；斜率随模型规模上升，并逐渐饱和。这个描述不仅能拟合已有点，还能跨模型预测 72B、跨时间预测后段训练。

**第二本是效率账。** 大模型在 RL 阶段更省算力，也更省数据；但效率增益不是无限的。k(N) 从 0.5B 到 3B 涨了约 5 倍，从 32B 到 72B 只涨约 20%。这不是“大模型没用”，而是“边际收益递减”——只要 k 还是正的，损失就还能降。

**第三本是数据账。** 数据受限时，总量比唯一性更重要。固定总训练量，τ≤25 基本无损，τ=100 才明显过拟合。对数据稀缺的团队，这是一个很便宜的杠杆；但它有边界，不能当成普适常数。

如果用一句话总结这篇论文的方法论：

> 把 RL 后训练当成一条曲线来测量，而不是当成一组技巧来比较；先看斜率，再看斜率的天花板。

这句话听起来不刺激，但它把 RL 后训练从“训着看”往“可测量、可外推”推了一步。对做后训练的人来说，最实际的变化可能不是立刻换掉 GRPO，而是在每次比较方法时，多问一句：**你比的是这个预算点的分数，还是整条曲线的形状？**

论文没有说 RL 的 scaling law 已经像预训练那样成熟。它说的是：至少在一个受控的、可验证奖励的数学推理任务上，RL 的算力—性能关系已经可以被稳定地拟合、外推和复现。剩下的事情——更大规模、MoE、多域、RLHF、agent——是下一批论文的题目。

## 参考文献

1. Zelin Tan, Hejia Geng, Xiaohang Yu, Mulei Zhang, Guancheng Wan, Yifan Zhou, Qiang He, Xiangyuan Xue, Heng Zhou, Yutao Fan, Zhongzhi Li, Zaibin Zhang, Guibin Zhang, Chen Zhang, Zhenfei Yin, Philip Torr, Lei Bai. Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning. arXiv:2509.25300, 2025. ACL 2026.
2. Jared Kaplan, Sam McCandlish, Tom Henighan, Tom B. Brown, Benjamin Chess, Rewon Child, Scott Gray, Alec Radford, Jeffrey Wu, Dario Amodei. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
3. Jordan Hoffmann, Sebastian Borgeaud, Arthur Mensch, Elena Buchatskaya, Trevor Cai, Eliza Rutherford, Diego de Las Casas, Lisa Anne Hendricks, Johannes Welbl, Aidan Clark, et al. Training Compute-Optimal Large Language Models. NeurIPS, 2022.
4. Jacob Hilton, Jie Tang, John Schulman. Scaling Laws for Single-Agent Reinforcement Learning. arXiv:2301.13442, 2023.
5. Niklas Muennighoff, Alexander M. Rush, Boaz Barak, Teven Le Scao, Nouamane Tazi, Aleksandra Piktus, Sampo Pyysalo, Thomas Wolf, Colin Raffel. Scaling Data-Constrained Language Models. NeurIPS, 2023.
6. Danny Hernandez, Tom Brown, Tom Conerly, Nova DasSarma, Dawn Drain, Sheer El-Showk, Nelson Elhage, Zac Hatfield-Dodds, Tom Henighan, Tristan Hume, et al. Scaling Laws and Interpretability of Learning from Repeated Data. arXiv:2205.10487, 2022.
7. Zhoujun Cheng, Shibo Hao, Tianyang Liu, Fan Zhou, Yutao Xie, Feng Yao, Yuexin Bian, Yonghao Zhuang, Nilabjo Dey, Yuheng Zha, et al. Revisiting Reinforcement Learning for LLM Reasoning from a Cross-Domain Perspective. arXiv:2506.14965, 2025.
8. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
9. Zhihong Shao, Peiyi Wang, Qihao Zhu, Runxin Xu, Junxiao Song, Xiao Bi, Haowei Zhang, Mingchuan Zhang, Y. K. Li, Y. Wu, Daya Guo. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
10. Kimi Team. Kimi k1.5: Scaling Reinforcement Learning with LLMs. arXiv:2501.12599, 2025.
11. Qwen Team. Qwen2.5 Technical Report. arXiv:2412.15115, 2025.
12. An Yang, Anfeng Li, Baosong Yang, Beichen Zhang, Binyuan Hui, Bo Zheng, Bowen Yu, Chang Gao, Chengen Huang, Chenxu Lv, et al. Qwen3 Technical Report. arXiv:2505.09388, 2025.
13. OpenAI. gpt-oss-120b and gpt-oss-20b Model Card. arXiv:2508.10925, 2025.
14. Guangming Sheng, Chi Zhang, Zilingfeng Ye, Xibin Wu, Wang Zhang, Ru Zhang, Yanghua Peng, Haibin Lin, Chuan Wu. HybridFlow: A Flexible and Efficient RLHF Framework. arXiv:2409.19256, 2024.
15. Hunter Lightman, Vineet Kosaraju, Yura Burda, Harri Edwards, Bowen Baker, Teddy Lee, Jan Leike, John Schulman, Ilya Sutskever, Karl Cobbe. Let's Verify Step by Step. arXiv:2305.20050, 2023.
16. Karl Cobbe, Vineet Kosaraju, Mohammad Bavarian, Mark Chen, Heewoo Jun, Lukasz Kaiser, Matthias Plappert, Jerry Tworek, Jacob Hilton, Reiichiro Nakano, Christopher Hesse, John Schulman. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
17. Bhrij Patel, Souradip Chakraborty, Wesley A. Suttle, Mengdi Wang, Amrit Singh Bedi, Dinesh Manocha. AIME: AI System Optimization via Multiple LLM Evaluators. arXiv:2410.03131, 2024.
18. KnovelEng. Knovel Engineering AMC-23 Dataset. HuggingFace, 2025.
19. Bill Yuchen Lin. ZeroEval: A Unified Framework for Evaluating Language Models. GitHub, 2024.
20. Mingjie Liu, Shizhe Diao, Ximing Lu, Jian Hu, Xin Dong, Yejin Choi, Jan Kautz, Yi Dong. ProRL: Prolonged Reinforcement Learning Expands Reasoning Boundaries in Large Language Models. arXiv:2505.24864, 2025.
21. Yiping Wang, Qing Yang, Zhiyuan Zeng, Liliang Ren, Liyuan Liu, Baolin Peng, Hao Cheng, Xuehai He, Kuan Wang, Jianfeng Gao, et al. Reinforcement Learning for Reasoning in Large Language Models with One Training Example. arXiv:2504.20571, 2025.
22. Xuefeng Li, Haoyang Zou, Pengfei Liu. LIMR: Less is More for RL Scaling. arXiv:2502.11886, 2025.
23. Weihao Zeng, Yuzhen Huang, Qian Liu, Wei Liu, Keqing He, Zejun Ma, Junxian He. SimpleRL-Zoo: Investigating and Taming Zero Reinforcement Learning for Open Base Models in the Wild. arXiv:2503.18892, 2025.
24. Yang Yue, Zhiqi Chen, Rui Lu, Andrew Zhao, Zhaokai Wang, Shiji Song, Gao Huang. Does Reinforcement Learning Really Incentivize Reasoning Capacity in LLMs Beyond the Base Model? arXiv:2504.13837, 2025.
25. Yu Li, Zhuoshi Pan, Honglin Lin, Mengyuan Sun, Conghui He, Lijun Wu. Can One Domain Help Others? A Data-Centric Study on Multi-Domain Reasoning via Reinforcement Learning. arXiv:2507.17512, 2025.
26. Ganqu Cui, Yuchen Zhang, Jiacheng Chen, Lifan Yuan, Zhi Wang, Yuxin Zuo, Haozhan Li, Yuchen Fan, Huayu Chen, Weize Chen, et al. The Entropy Mechanism of Reinforcement Learning for Reasoning Language Models. arXiv:2505.22617, 2025.
27. Xinji Mai, Haotian Xu, Weinong Wang, Jian Hu, Yingying Zhang, Wenqiang Zhang, et al. Agent RL Scaling Law: Agent RL with Spontaneous Code Execution for Mathematical Problem Solving. arXiv:2505.07773, 2025.
28. Margaret Li, Sneha Kudugunta, Luke Zettlemoyer. (Mis)Fitting Scaling Laws: A Survey of Scaling Law Fitting Techniques in Deep Learning. ICLR, 2025.
29. Tomer Porian, Mitchell Wortsman, Jenia Jitsev, Ludwig Schmidt, Yair Carmon. Resolving Discrepancies in Compute-Optimal Scaling of Language Models. arXiv:2406.19146, 2024.
30. Meta AI. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
