# Scaling Laws for Fine-Grained MoE 论文精读：专家粒度、算力最优与 20×–40× 的边界

> 逐节拆解 2024 年 2 月的《Scaling Laws for Fine-Grained Mixture of Experts》
>
> 适合读者：想理解 MoE 的粒度与扩展率、想知道 G=1 为什么不够、想判断“MoE 永远更省”能信到什么程度的读者

2024 年 2 月 12 日，华沙大学、IDEAS NCBR、IPPT PAN、TradeLink 与 Nomagic 的十二位研究者把《Scaling Laws for Fine-Grained Mixture of Experts》挂上 arXiv（2402.07871）。论文只有二十页，但它处理的是一桩持续了两年的公案：MoE 的效率优势，到底会不会随着模型变大而消失？

2022 年，Clark 等人在《Unified Scaling Laws for Routed Language Models》里给出过一个偏悲观的结论：在固定数据集、固定训练时长的条件下，路由模型只在某个规模之前比稠密模型划算，模型继续变大，稠密模型会追上来，甚至反超。这个结论后来被广泛引用，成了“MoE 只适合中等规模”的证据之一。

这篇论文说：那个结论不是 MoE 的宿命，而是两个默认假设的产物——训练 token 数固定、专家大小固定为 FFN。把这两个变量放开，再加一个新的超参数“粒度”（granularity，G），重新做算力最优分配，结论就反过来了：**在同等算力预算下，MoE 不仅始终比稠密 Transformer 更省，而且预算越大，省得越多；常见的“专家大小等于 FFN”（G=1）几乎从不是最优解。**

论文给出的数字很抓人：算力最优的 MoE 在 10²⁰ FLOPs 预算下，抵得上 20 倍预算的稠密模型；预算超过 10²⁵ FLOPs 后，这个倍数超过 40。与之相比，把 G 从 1 调到最优，只能再省大约 2 倍——但它是“免费”的架构收益，不需要多花算力。

这篇精读按论文的逻辑走：先说清它和 Clark 等人的分歧在哪里，再定义 E、G、N_act 这三个记号，接着拆三条经验规律和一个联合 scaling law，然后算 FLOPs 账、算力最优配置和主结论，最后讨论粒度为什么有用、为什么不能无限细，以及这篇论文的边界。读完之后，你应该能自己判断：哪些数字是实验测出来的，哪些是从拟合曲线外推出去的。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Scaling Laws for Fine-Grained Mixture of Experts |
| 作者 | Jakub Krajewski、Jan Ludziejewski、Kamil Adamczewski、Maciej Pióro、Michał Krutul、Szymon Antoniak、Kamil Ciebiera、Krystian Król、Tomasz Odrzygóźdź、Piotr Sankowski、Marek Cygan、Sebastian Jaszczur |
| 单位 | 华沙大学、IDEAS NCBR、IPPT PAN、TradeLink、Nomagic |
| 发表 | 2024 年 2 月 12 日，arXiv:2402.07871v1 |
| 代码 | github.com/llm-random/llm-random |
| 数据 | C4，GPT-2 tokenizer，decoder-only Transformer |
| 实验规模 | 100+ 次训练；总参数 129M–3.7B；训练 token 16B–130B；G ∈ {1,2,4,8,16} |
| 固定项 | 扩展率 E=64；每个 token 激活 1 个 FFN 当量的专家参数 |
| 路由 | Expert Choice（专家选 token），group size 256，无辅助负载均衡损失 |
| 关键结论 | 算力最优的 MoE 始终优于稠密模型；10²⁰ FLOPs 时省 20×，10²⁵ 后省 40×+；G=1 几乎从不是最优 |

论文的一句话结论是：

**MoE 的效率优势不是“在某个规模之前有效”，而是“在 N、D、G 联合做算力最优分配时始终有效”；固定训练时长和固定专家大小，会把 MoE 的优势误判成会消失。**

三个关键数字：

- **20× / 40×**：10²⁰ FLOPs 预算下，MoE 抵得上 20 倍预算的稠密模型；10²⁵ FLOPs 之后超过 40×；
- **约 2×**：同样的算力，G=1 的普通 MoE 需要约 1.7–2.2 倍的 FLOPs 才能追上算力最优的 G；这是“细粒度”这一项单独的贡献；
- **43×**：E=64 时，总非嵌入参数约是激活参数的 43 倍；论文 Table 2 里的“64 × 1T”是 1T 激活参数，对应约 43T 总参数，不是 1T 总参数。

![论文的位置](images/fig01-problem.png)

*图 1：Clark 等人的结论建立在“固定 D、固定专家大小”上；本文把 D 和 G 都放开，在同等 FLOPs 下比较各自的最优配置，于是 MoE 的优势不再消失。*

## 01 | 分歧的起点：Clark 等人到底做了什么

先把 Clark 等人的实验设计说清楚，否则很容易把两篇论文的结论当成直接矛盾。

Clark 等人在 2022 年研究的是“路由语言模型的统一 scaling law”。他们的做法是：固定一个 130B token 的数据集，改变模型规模 N 和专家扩展率 E，观察损失怎么变。在这个设定下，他们得到两个结论：

1. 路由模型在中小规模上比稠密模型更省算力；
2. 模型大到一定程度（论文里提到 1T 参数附近），路由模型的优势消失，稠密模型反超。

这个实验设计有一个隐含前提：**训练 token 数不随模型规模变化**。当 N 从 1B 涨到 1T，D 仍然是 130B，模型会越来越“欠训练”。稠密模型的每个参数都在每个 token 上更新；MoE 只激活一部分参数，多出来的容量需要更多 token 才能喂饱。固定 D 时，MoE 的额外参数先变成负担，而不是优势。于是“MoE 在更大规模上输给稠密”并不奇怪——它输给的是欠训练，不是架构。

本文把这件事拆成两个可以放松的假设：

| 维度 | Clark 等人（2022） | 本文（2024） |
|---|---|---|
| 训练 token D | 固定 130B | 随算力预算优化 |
| 专家大小 | 固定等于 FFN（G=1） | 可变粒度 G |
| 比较方式 | 同 N 或同 D 下比较 | 同 FLOPs 下，各自取最优 N、D、G |
| 结论 | MoE 优势在大模型上消失 | MoE 始终更省，差距随预算扩大 |

这个对比是全文的方法论核心。**“MoE 是否更省”不能脱离“怎么花这笔算力”来问。** 如果给 MoE 和稠密模型同样的 FLOPs，但让稠密模型把预算全花在参数上、让 MoE 把预算花在少量激活参数上，然后固定 MoE 的数据量，那当然可能得出 MoE 不划算的结论。公平的比较是：两边都按自己的 scaling law 选最优的 N、D，再比达到同样损失需要多少 FLOPs。

本文的贡献可以概括为三件事：

1. 引入粒度 G，把“专家多大”变成一个可调超参数；
2. 拟合一个包含 N、D、G 的 MoE scaling law；
3. 在给定 FLOPs 预算下求最优 N、D、G，证明 MoE 始终更省，且 G=1 几乎从不是最优。

## 02 | 记号：E、G、N_act 与“一个 FFN 的算力”

这篇论文的记号不复杂，但很容易和 DeepSeekMoE 的“细粒度专家”混淆。先把定义钉死。

标准 Transformer 的 FFN 是两层线性变换，中间隐藏维通常取 d_ff = 4·d_model。MoE 把这个 FFN 换成一排专家。论文用两个超参数描述这排专家：

**扩展率 E（expansion rate）**：MoE 层的总参数量，相对于一个标准 FFN 的倍数。

- E = N_MoE / N_ff；
- 也可以理解成“总专家参数 / 激活专家参数”，因为每个 token 只走一部分专家。

**粒度 G（granularity）**：标准 FFN 的隐藏维，相对于单个专家隐藏维的倍数。

- G = d_ff / d_expert；
- G=1 就是常见的做法：每个专家和 FFN 一样大；
- G>1 就是把每个专家沿隐藏维切成 G 份，每份是原来的 1/G。

两者合起来决定专家总数：

- N_expert = G · E。

这个式子是全篇的钥匙。E=64、G=1 时，有 64 个专家，每个 1 个 FFN 大，每个 token 选 1 个，激活 1 个 FFN 的算力；E=64、G=8 时，有 512 个专家，每个 1/8 个 FFN 大，每个 token 选 8 个，激活仍然是 1 个 FFN 的算力；E=64、G=16 时，有 1024 个专家，每个 1/16 个 FFN 大，每个 token 选 16 个，激活还是 1 个 FFN。总专家参数始终是 64 个 FFN，激活专家参数始终是 1 个 FFN。

| 配置 | 专家数 G·E | 单个专家大小 | 平均激活专家数 | 激活专家参数 | 总专家参数 |
|---|---|---|---|---|---|
| G=1 | 64 | 1.00 × FFN | 1 | 1 × FFN | 64 × FFN |
| G=2 | 128 | 0.50 × FFN | 2 | 1 × FFN | 64 × FFN |
| G=4 | 256 | 0.25 × FFN | 4 | 1 × FFN | 64 × FFN |
| G=8 | 512 | 0.125 × FFN | 8 | 1 × FFN | 64 × FFN |
| G=16 | 1024 | 0.0625 × FFN | 16 | 1 × FFN | 64 × FFN |

这里要特别说明：**本文的 G 同时是“切分倍数”和“每 token 激活的专家数”**，因为论文把每个 token 的激活专家参数固定为 1 个 FFN。DeepSeekMoE 里的 m 是切分倍数，K 是激活数，两者可以独立变化；本文不是那个设定。把两者混为一谈，会得出错误的映射。

再看参数账。设 d_model = d，层数为 L。每个 Transformer 块里：

- 注意力参数约 4d²；
- 标准 FFN 参数约 8d²（d→4d→d，两个矩阵各 4d²）；
- MoE 层的总专家参数约 8E·d²；
- 所以 MoE 层的总非嵌入参数约 (8E + 4)·d²；
- 每个 token 的激活参数约 (8 + 4)·d² = 12d²。

于是总参数与激活参数之比是：

- N_total / N_act = (8E + 4) / 12。

E=64 时，这个比值是 516 / 12 = 43。**这就是“43×”的来源。** 论文的实验里，最大的模型是 64×85M 激活参数，总参数约 3.7B；最小的 64×3M，总参数约 129M。你把 85M 乘 43，正好是 3.65B。

![粒度 G 的定义](images/fig02-granularity.png)

*图 2：G=1 是 64 个 1.0 的专家、top-1；G=8 是 512 个 0.125 的专家、top-8；G=16 是 1024 个 0.0625 的专家、top-16。总专家参数始终是 64 个 FFN，激活始终是 1 个 FFN；变的是“这 1 个 FFN 的算力由几个专家、以什么组合来花”。*

## 03 | 实验：100+ 次训练，0.13B–3.7B

论文的训练设置是标准的 decoder-only Transformer 配方，重点是控制变量。

| 项目 | 设置 |
|---|---|
| 数据 | C4 |
| 分词器 | GPT-2 tokenizer |
| batch | 每批 0.5M token，packed 成 2048 条序列 |
| 优化器 | AdamW，weight decay 0.1 |
| 学习率 | 最大 2e-4，1% 线性 warmup，cosine 衰减到 2e-5 |
| 初始化 | 截断正态，缩小尺度（Follow Switch Transformer） |
| 精度 | 混合精度；注意力和 router 保持高精度 |
| 路由 | Expert Choice，group size 256 |
| 稳定性 | MoE 输出前加 LayerNorm；G>1 时这一步很关键 |
| FLOPs 对齐 | 每个 MoE 层每 token 激活 8d² 的专家参数，与稠密 FFN 对齐 |
| 数据假设 | 无限数据；所有训练 token 数都小于语料总量 |
| 拟合目标 | 平滑后的训练损失（smoothed training loss） |

模型网格覆盖 6 个 MoE 尺寸和 6 个稠密尺寸。MoE 侧的核心配置如下（“64×3M”表示 E=64、激活参数 3M）：

| 激活参数 | d_model | 层数 | 头数 | 训练 token | G |
|---|---|---|---|---|---|
| 64×3M | 256 | 4 | 4 | 16B / 33B / 66B | 1–16 |
| 64×7M | 384 | 4 | 6 | 16B / 33B / 66B | 1–16 |
| 64×13M | 512 | 4 | 8 | 16B / 33B / 66B / 130B | 1–16（130B 只跑 1–4） |
| 64×25M | 512 | 8 | 8 | 16B / 33B / 66B | 1–16（66B 只跑 1–8） |
| 64×49M | 640 | 10 | 10 | 16B / 33B / 66B | 1–16（66B 只跑 1–4） |
| 64×85M | 768 | 12 | 12 | 33B | 1–4 |

稠密侧对应 3M、6M、13M、25M、49M、85M 六个非嵌入参数规模，d_model 从 256 到 768，层数从 4 到 12，训练 16B–66B token。

这个网格的设计意图很清楚：**在便宜的小模型上把 G 的曲线拟合出来，再看它能不能外推。** 最大的 MoE 总参数 3.7B，最大的训练 token 130B；除了第一个点之外，算力最优预测都落在这个范围之外，这是后面要反复提醒的边界。

还有一个容易被忽略的细节：论文用 **Expert Choice（EC）路由**，而不是常见的 token-choice top-k。EC 路由让每个专家选固定数量的 token，天然保证负载均衡，不需要辅助损失，也不需要 GShard 式的容量丢弃。代价是它依赖 batch：路由结果是在一个 group（这里是 256 个 token）内联合决定的，推理时和训练时的行为不完全一样。论文的 scaling law 是在 EC 路由下拟合的，换一种路由，系数可能会变。这一点在讨论“结论能不能直接搬到生产 MoE”时很重要。

这也意味着，“每个 token 激活 G 个专家”在 EC 下是**平均值**：单个 token 可能被多于或少于 G 个专家选中，论文按平均 8d² 的激活专家参数来对齐 FLOPs。Table 2 和 Figure 1 的“64 × N_act”都是这个平均口径。

## 04 | 三条经验规律

论文先不急着给联合公式，而是分别看三个方向上的经验关系。

### 4.1 固定 N、D，损失随 G 呈幂律下降

固定模型大小和训练 token 数，只改 G，损失会下降，但下降速度越来越慢，最后趋于一个正数。把纵轴换成 L − c（c 是数据的内在熵），横轴取 log G，点落在一条直线上：

- L_N,D(G) = g_N,D / G^γ_N,D + h_N,D。

这就是式（4）。γ 是幂律指数，拟合出来约 0.58。它的含义是：**G 每翻一倍，粒度带来的那部分损失只剩原来的约 2^−0.58 ≈ 0.67，也就是下降三分之一左右。** 收益递减，但不是没有。

### 4.2 固定 G，损失随 N、D 服从 Chinchilla 形式

固定 G，分别改变 N 和 D，损失仍然可以用 Chinchilla 的三项式描述：

- L_G(N, D) = c_G + a_G / N^α_G + b_G / D^β_G。

Figure 3(b) 展示了 G=4 时不同 D 下的损失-参数曲线；论文说其他 G 的图在附录 F，形状类似。也就是说，**粒度没有破坏 Chinchilla 的基本结构**，它只是改变了公式里的系数。

### 4.3 D 和 G 几乎没有交互

第三个观察来自 Figure 3(c)：把训练 token 从 16B 增加到 66B（论文图注写作 65B），不同 G 下的损失下降幅度几乎一样，约 0.2。换句话说，**“多给数据”和“把专家切细”这两件事的收益近似可加，没有明显的交互项。**

这个观察直接决定了联合公式的形式：如果 D 和 G 有强交互，最优 G 会随 D 大幅变化，公式里就必须有交叉项；现在可以假设 b_G / D^β_G = b / D^β，把 D 和 G 分开。

![三条经验规律](images/fig03-laws.png)

*图 3：(a) 固定 N、D 时，log(L−c) 与 log G 近似线性；(b) 固定 G 时，损失仍服从 N、D 的幂律；(c) 16B→66B token 的收益在不同 G 下几乎相同，说明 D 与 G 没有明显交互。*

## 05 | 联合 scaling law：为什么长这样

有了上面三条，就可以拼联合公式了。论文的推导不是从第一性原理出发，而是“先设一个可拟合的形式，再用约束把参数减少”。

起点是每个 G 都有自己的 Chinchilla 公式：

- L_G(N, D) = c_G + a_G / N^α_G + b_G / D^β_G。

然后加三个约束：

**约束一：c_G = c。** 当 N、D 都趋于无穷，损失趋近 c_G。c 代表数据的内在熵，不应该随架构变化。所以所有 G 共享同一个 c。

**约束二：b_G / D^β_G = b / D^β。** 这就是 4.3 的“无交互”假设：数据项与 G 无关。

**约束三：α 不随 G 变，只有 a_G 随 G 变。** 把式（4）在固定 N、D 下与式（5）对齐，可以得到 a_G 的形式是 a + g / G^γ。这里 γ 就是 4.1 的幂律指数。

合起来就是论文的核心公式（式 9）：

**L(N, D, G) = c + (a + g / G^γ) / N^α + b / D^β。**

这个公式的结构值得解释：

- c 是数据的内在熵，拟合值 0.47；
- a / N^α 是“参数不够”的惩罚；a 是 G→∞ 时的极限参数项；
- g / G^γ 是“粒度不够”的额外惩罚；G 越大，这一项越小；
- b / D^β 是“数据不够”的惩罚，与 G 无关。

为什么要有 a，而不是直接把粒度项写成 g / G^γ？论文给了一个很有意思的理由：如果去掉 a，那么当 G 趋于无穷、N 固定时，损失会趋近 c，等于说“一个激活参数很少的稀疏 MoE 可以达到完美损失”，这显然不成立。a 的作用是保证：**粒度只能带来边际改善，不能让 MoE 超过同等总参数、全部激活的稠密模型。** 这是一个建模假设，不是定理，但它符合直觉。

拟合方法：Huber loss，δ=0.1；BFGS；weight decay 5e-4。拟合结果是 RMSE=0.015。为了验证稳定性，论文把损失最低的 20% 模型排除，只用剩下的点重新拟合，系数几乎不变（Table 5），验证 RMSE=0.019。Figure 5(a) 是预测损失对观测损失的散点图，点基本落在对角线上。

| 模型 | a | α | b | β | g | γ | c |
|---|---|---|---|---|---|---|---|
| MoE | 18.1 | 0.115 | 30.8 | 0.147 | 2.1 | 0.58 | 0.47 |
| Dense | 16.3 | 0.126 | 26.7 | 0.127 | — | — | 0.47 |

几个系数的读法：

**α_MoE = 0.115 < α_Dense = 0.126。** MoE 的参数项衰减得更慢。这不是说 MoE 更差，而是因为 N 是总参数，MoE 每个 token 只激活其中一部分；同样增加总参数，MoE 能拿到的算力收益更小。所以比较必须放到 FLOPs 上做，不能只看 N。

**β_MoE = 0.147 > β_Dense = 0.127，b_MoE = 30.8 > b_Dense = 26.7。** 论文的解读是：MoE 需要更长的训练才能进入有竞争力的区间，但一旦进入，数据带来的收益更大。换句话说，MoE 更“吃数据”，也更“值得喂数据”。这也是为什么固定 130B token 会把 MoE 判死刑。

**g = 2.1，γ = 0.58。** 粒度项的系数不大，a=18.1 远大于 g=2.1。这意味着粒度是一个“边际改进”：G=1 时粒度项是 2.1，G=8 时降到 2.1 / 8^0.58 ≈ 0.63，G=16 时约 0.42，G=64 时约 0.19。从 G=1 到 G=8 拿到大部分收益，之后递减。这也解释了为什么最优 G 不会无限大，以及为什么 G=1 的代价只有约 2 倍 FLOPs，而不是数量级。

这三个约束里，c_G=c 和“D 与 G 无交互”是经验假设，α 不随 G 变是为了让公式可辨识，a 的存在是为了防止外推到“无限粒度达到完美损失”的荒谬结论。它们把七个系数压到可拟合的数量，但也意味着：如果真实关系在更大规模出现 D×G 交互，公式会系统性偏差。论文用 Figure 3(c) 和留出验证支持这些假设，但没有给出替代模型（例如带交叉项的版本）的拟合对比。这是 scaling law 论文常见的取舍：先要一个能外推的简洁形式，再接受它可能不是唯一正确的形式。

![拟合结果](images/fig04-fit.png)

*图 4：按论文 Figure 4 重绘的拟合示意（具体数值请查原文）。不同颜色是不同模型大小，实线是拟合曲线，点表示实验值的位置（示意）；公式在 G=1–16 的范围内贴合得不错，这也是它后来被用来外推更远预算的基础。*

## 06 | 算力账：路由不是免费的

粒度越高，路由开销越大。论文没有把路由当成零成本，而是显式写进 FLOPs：

- F = (12·d_model²·c_f + d_model·E·G·c_r) · D · n_blocks。

其中：

- 12d_model² 是每个 Transformer 块的激活参数（注意力 4d² + 激活 FFN 8d²）；
- c_f = 6，是每个“激活参数 × token”的 FLOPs 系数（前向 2 + 对输入反向 2 + 对权重反向 2）；
- d_model·E·G 是路由网络的参数量；
- c_r = 14，是路由操作的 FLOPs 系数；
- D 是训练 token 数，n_blocks 是层数。

路由项的 14 是这么拆的：前向算 logits 2、反向对输入 2、反向对权重 2、前向 token→专家 2、前向专家→token 并乘分数 2、反向梯度 token→专家 2、反向梯度专家→token 2，共 14。论文承认实际实现可能在 6–20 之间，但说主结论对这个常数不敏感。

这个公式带来一个关键观察：**路由开销与 G 成正比，而 FFN 开销与 d_model² 成正比。** 所以：

- 小模型、大 G：路由项占比高，G 的收益容易被开销吃掉；
- 大模型、同样的 G：路由项占比低，高 G 更划算。

手算两个例子。d_model=384、E=64、G=16 时，路由项约 5.5M FLOPs/token/层，非路由项约 10.6M，路由占 34%；同样 G=16，把 d_model 换成 4096，非路由项涨到约 1.21B，路由项只有约 58.7M，占比降到 4.6%。这就解释了为什么论文的最优 G 随模型变宽而上升：不是“大模型更喜欢细粒度”，而是大模型摊得起路由。

论文在 Figure 5(b) 里给了一个直接例子：N=64×7M（d_model=384）、D=66B 时，按 FLOPs 算 G=16 应该更好，但按墙钟时间，G=8 才是最好的；G=16 的路由开销已经超过了粒度带来的收益。这就是“FLOPs 最优 ≠ 墙钟最优”的第一个证据。

论文还用 d_model = 64·n_blocks 的假设把 N 和 d_model 绑起来，得到总参数公式：

- N = d_model² · (8E + 4) · n_layers。

有了 F 和 N 的约束，给定 F，就可以在 N、D、G 三个变量上最小化 L。论文用 Brent 方法解这个一维化后的优化问题，并用 bootstrap（80% 数据采样 100 次）给出 10/90 分位数。

![FLOPs 最优与墙钟最优](images/fig05-wallclock.png)

*图 5：N=64×7M、D=66B 时，按 GPU-hours 计，G=8 的损失最低，G=16 反而更差；G 越高，路由开销越早成为瓶颈。右侧是路由项占每 token 算力的比例，d_model 越小，占比越高。*

## 07 | 算力最优配置：预算越大，G 越细

论文 Table 2 给出了不同预算下的最优配置。先把表原样放出来，再解释它的记法。

| N（E×N_act） | D | G | FLOPs | Loss |
|---|---|---|---|---|
| 64 × 100M | 4.37B | 8 | 2.95e+18 | 3.133 |
| 64 × 1B | 28.94B | 16 | 1.93e+20 | 2.491 |
| 64 × 3B | 72.90B | 16 | 1.41e+21 | 2.245 |
| 64 × 7B | 137.60B | 32 | 6.46e+21 | 2.076 |
| 64 × 70B | 941.07B | 32 | 4.16e+23 | 1.694 |
| 64 × 300B | 2.96T | 64 | 5.69e+24 | 1.503 |
| 64 × 1T | 7.94T | 64 | 4.97e+25 | 1.367 |

这张表最容易误读的地方是 N 这一列。论文的记法是 **E × N_act**：64 是扩展率，后面的 100M、1B、1T 是**激活参数**，不是总参数。E=64 时，总非嵌入参数约是激活参数的 43 倍。所以“64 × 1T”不是 1T 总参数，而是 1T 激活参数、约 43T 总参数。按论文的 d_model = 64·n_blocks 反推，这一行大约是 273 层、d_model≈17,472。

注意：公式（9）里的 N 是**总非嵌入参数**；Table 2 为了直观，把 N 写成 E × N_act，列的是**激活参数**。这两个 N 差 43 倍，读表时不要混用。

把这个换算补全，得到一张更直观的表：

| 激活参数 N_act | 总参数 ≈43× | 最优 D | 最优 G | D / N_act | D / N_total |
|---|---|---|---|---|---|
| 100M | 4.3B | 4.37B | 8 | 43.7 | 1.02 |
| 1B | 43B | 28.94B | 16 | 28.9 | 0.67 |
| 3B | 129B | 72.90B | 16 | 24.3 | 0.57 |
| 7B | 301B | 137.60B | 32 | 19.7 | 0.46 |
| 70B | 3.01T | 941.07B | 32 | 13.4 | 0.31 |
| 300B | 12.9T | 2.96T | 64 | 9.87 | 0.23 |
| 1T | 43T | 7.94T | 64 | 7.94 | 0.19 |

这张表里有两个趋势：

**第一，最优 G 随预算单调上升。** 100M 激活参数时是 8，1B–3B 是 16，7B–70B 是 32，300B–1T 是 64。预算越大，模型越宽，路由开销相对越便宜，越值得把专家切细。

**第二，D / N_act 随规模下降。** 100M 时每个激活参数配 43.7 个 token，1B 时 28.9，7B 时 19.7，1T 时 7.94。论文的表述是：小模型需要相对更长的训练，大模型可以相对短一些。注意这里的“相对”是相对于激活参数；如果拿总参数做分母，所有配置的 D/N_total 都远小于 Chinchilla 的 20 token/参数——因为 MoE 的大部分参数是“记忆容量”，不参与每个 token 的计算。

这也是 MoE 最反直觉的地方：**用总参数看，它永远“训练不足”；用激活参数看，它的数据配比是合理的。** 算力最优的“最优”是 FLOPs 意义上的，不是“每个参数都被充分训练”意义上的。

论文还给了 bootstrap 的 10/90 分位数（Table 6）。G 的区间相对窄：100M 是 (8,8)，1B 是 (16,16)，3B 是 (16,32)，7B 是 (32,32)，70B 是 (32,64)，300B 和 1T 都是 (64,64)。D 的区间宽得多，比如 1B 是 (21.17B, 40.73B)，70B 是 (638.49B, 1.59T)。这说明 **G 的预测比 D 的预测更稳**；数据量的最优值对拟合细节更敏感。

![算力最优配置](images/fig06-budget.png)

*图 6：预算越大，最优 G 越细；同时 D/N_act 随规模下降。左图是 G，右图是 D/N_act；虚线标出 Chinchilla 的 20 token/参数，仅作参照。*

## 08 | 主结论：MoE 的省算力优势随规模扩大

把 Table 2 的最优配置连成曲线，和稠密模型的算力最优曲线放在同一张图上，就是论文 Figure 1(a)。结论是：

- 在 10¹⁸–10²⁶ FLOPs 的整个区间，MoE 曲线都在稠密曲线下方；
- 预算越大，两条线的垂直差距（损失）不一定变大，但换算成 FLOPs 的倍数会变大；
- 10²⁰ FLOPs 时，MoE 抵得上 20 倍预算的稠密模型；
- 10²⁵ FLOPs 之后，这个倍数超过 40。

Figure 1(b) 把这个倍数拆成两条线：

- **稠密 Transformer**：从图 1(b) 的虚线看，需要约 13×（10¹⁸）到 40×+（10²⁶）的 FLOPs，才能追上算力最优的 MoE；
- **G=1 的普通 MoE**：从橙色线看，需要约 1.7×–2.2× 的 FLOPs，才能追上算力最优的 G。

这两个数字要分开看。**MoE vs 稠密**是数量级的差异，来自“总参数多、激活参数少”的结构；**G=1 vs 最优 G**是约 2 倍的差异，来自“专家切多细”的选择。论文的标题和摘要强调前者，但后者才是这篇论文新增的那部分。

这里的“20×”是达到同一损失所需的 FLOPs 之比，即 F_dense / F_MoE，不是参数量之比，也不是显存之比。读这张图时，横轴是 FLOPs，不是时间；纵轴是损失，不是下游分数。

为什么 Clark 等人会得出相反的结论？论文的解释很直接：在他们的设定里，D 固定，N 增大，两个模型都越来越欠训练；MoE 的额外参数需要更多数据，固定数据下先变成负担。于是当 N 大到一定程度，稠密模型反超。本文让 D 随 N 一起最优增长，MoE 的数据项（β 更大）开始发挥作用，优势就回来了。

这里要克制一下“always”这个词。论文的“always”有四个限定：

1. **在同 FLOPs 下**，不是同 N、同 D、同显存；
2. **两边都取算力最优配置**，不是任意一个 MoE 和任意一个稠密模型；
3. **在拟合的 scaling law 范围内**，而实验只到 3.7B 总参数、130B token、约 2×10¹⁹ FLOPs；
4. **以损失为目标**，不是下游任务、推理延迟或训练稳定性。

把这四个限定去掉，就会把“算力最优前沿上的 MoE 更省”误读成“任何 MoE 在任何情况下都更省”。

![算力最优前沿](images/fig07-frontier.png)

*图 7：按论文 Figure 1 重绘的算力最优前沿。实线是 MoE，虚线是稠密；颜色表示该预算下的最优 G。右侧标注了 10²⁰ 的 20× 和 10²⁵ 之后的 40×+。*

## 09 | 粒度为什么有用，又为什么不能无限细

粒度带来的收益，直觉上来自“组合空间”。

G=1、E=64 时，每个 token 从 64 个专家里选 1 个，只有 64 种选择；G=8 时，从 512 个专家里选 8 个，组合数是 C(512,8)，约 1.1×10¹⁷；G=16 时，从 1024 个里选 16 个，组合数约 6.2×10³⁴。组合空间越大，路由器越可能用一组更贴合的专家去表示当前 token，而不是被迫用一个“大而全”的专家。

这个逻辑和 DeepSeekMoE 的“细粒度专家切分”是一样的：总参数和激活参数都不变，变的是路由的精度。但本文多给了一层定量约束：粒度收益是幂律递减的，γ≈0.58；而且路由开销线性增长。两者相抵，就得到一条有最优点的曲线。

论文在讨论部分给了三个“不能无限细”的理由：

**第一，极端粒度会掉点。** 在 d_model=256、E=64、G=64 的配置下，性能出现明显下降。原因之一是路由网络的参数量超过了实际专家的激活参数量：d_model·E·G ≈ 1.05M，而单 token 激活的专家参数只有 8d_model² ≈ 0.52M，路由比专家还大。路由本身成了计算的大头，模型把容量花在了“选专家”而不是“算专家”上。

**第二，高 G 只对大模型有意义。** 同样的 G，d_model 越小，路由项占 FLOPs 的比例越高。小模型上，G=16 可能还不如 G=8；这就是 Figure 5(b) 的墙钟结果。

**第三，实现细节会放大或吃掉收益。** 论文特别提到，在 MoE 输出前加 LayerNorm 对标准 MoE 只是小改进，但对 G>1 的模型“至关重要”。这说明细粒度 MoE 不是一个改改配置就能复现的架构，它需要配套的归一化和初始化。论文还猜测，更好的专家初始化或路由算法可以进一步提升极高 G 的表现，但留作未来工作。

从工程角度看，粒度是一个“用路由换表达力”的旋钮。它不增加激活算力，但增加：

- 路由计算；
- 专家调度的复杂度；
- all-to-all 通信的碎片化；
- 显存里需要放置的专家数量。

论文的 FLOPs 模型只把第一项算进去了，后三项在单机小模型上可以忽略，在大规模分布式训练里不能忽略。这是“论文最优 G”与“生产可用 G”之间最大的缝隙。

## 10 | 和 DeepSeekMoE 的关系：同一方向，不同坐标

这篇论文和 DeepSeekMoE 几乎同期：DeepSeekMoE 在 2024 年 1 月 11 日挂上 arXiv，本文在 2 月 12 日。两篇都指向“把专家切细”，但坐标不同。

**DeepSeekMoE 的坐标**是“在固定总参数和激活参数下，怎么组织专家”。它把 FFN 切成 m 份，激活 mK 个，再加上 K_s 个共享专家；2B 模型用 1 个共享 + 63 个路由、每个专家 0.25 个 FFN、激活 7 个路由，16B 用 2 个共享 + 64 个路由、激活 6 个。它的证据是“同参数同算力下打平更大的 GShard / Dense 上界”，以及三个行为探针。

**本文的坐标**是“在给定 FLOPs 下，N、D、G 怎么联合取最优”。它固定 E=64、每个 token 激活 1 个 FFN，把 G 作为唯一的架构变量，拟合出 scaling law，再反推最优配置。它没有共享专家，也没有辅助负载均衡损失，路由用的是 EC。

两者不能直接换算：

- 本文的 G 同时是切分倍数和激活专家数；DeepSeekMoE 的 m 和 K 是分开的；
- 本文的 E=64，总参数/激活参数约 43×；DeepSeekMoE 16B 是 16.4B/2.8B≈5.9×，145B 是 144.6B/22.2B≈6.5×；
- 本文没有共享专家；DeepSeekMoE 的核心动作之一就是共享专家隔离。

但两者的结论可以互相印证：**G=1（专家大小等于 FFN）不是自然常数，只是历史默认值；把专家切细，在总参数和激活算力不变的前提下，能提升参数效率。** 本文进一步给出了“切多细”的定量答案：在 E=64 的设定下，预算从 10¹⁸ 到 10²⁵，最优 G 从 8 涨到 64；G=1 大约要多吃 2 倍 FLOPs。

对生产模型的启示要谨慎。DeepSeek-V2/V3 这类模型并没有把 G 推到本文建议的 32–64；它们用更少的专家数、相对更大的单专家，加上共享专家、MLA、aux-loss-free 路由等工程手段。原因不是本文的结论错了，而是本文优化的是“FLOPs 意义上的损失”，生产还要优化显存、通信、吞吐、稳定性和推理成本。**本文告诉你旋钮往哪边转，没告诉你转到底。**

## 11 | 局限与边界

这篇论文的写作很克制，该说的限制基本都说了；但有些边界藏在记法和外推里，需要读者自己补。

**第一，只测损失，不测下游任务。** 全文的因变量是 C4 上的平滑训练损失，没有 MMLU、HellaSwag、代码或数学评测。损失更低的模型不一定在下游更好；MoE 的偏科（知识题强、多选题弱）在这篇论文里没有数据。这是它和 DeepSeekMoE、ST-MoE 那类“带下游评测”的论文最大的区别。

**第二，实验范围远小于外推范围。** 实验最大是 3.7B 总参数、130B token、约 2×10¹⁹ FLOPs、G≤16；Table 2 外推到 43T 总参数、7.94T token、4.97×10²⁵ FLOPs、G=64。总参数外推了约 4 个数量级，FLOPs 外推了约 6 个数量级。scaling law 的外推是这篇论文的方法基础，但读者必须知道：**10²⁰ 之后的“20×”、10²⁵ 之后的“40×”，是拟合曲线的预测，不是训练出来的结果。**

**第三，E=64 是固定的。** 论文自己说，选 64 是跟随 Clark 等人的建议，也是 GLaM、Expert Choice、Switch 的最佳配置之一；但 E 决定总参数/激活参数的比例，直接影响显存和通信。附录 D 做了 E=16 的初步实验：系数变了（a=19.64、α=0.124、b=57.07、β=0.169、g=1.18、γ=0.986），但“G 随预算上升”的结论仍然成立，1T 激活下的最优 G 区间是 32–128；不过实验更少、训练更短，10/90 区间更宽。E 没有被纳入主公式，这是论文明确留下的未来工作。

**第四，路由算法是特定的。** EC 路由无辅助损失、天然均衡，但它依赖 batch，和 token-choice top-k 的工程行为不同。论文的系数是在 EC 下拟合的；换路由、加负载均衡损失、丢 token，系数可能变。论文没有做这种敏感性分析。

**第五，FLOPs 不是墙钟、不是显存、不是通信。** 论文的 FLOPs 公式只包含 FFN、注意力和路由计算，没有建模 all-to-all、专家并行的通信、显存带宽、kernel 效率。Figure 5(b) 已经说明，在小模型上 G=16 的墙钟不如 G=8；在大规模分布式训练里，这个差距可能更大。论文的“最优 G”是 FLOPs 最优，不是系统最优。另外，稠密基线也是论文在同一套 C4 训练上重新拟合的（a=16.3、α=0.126、b=26.7、β=0.127），不是直接引用 Chinchilla 的系数；跨论文比较“20×/40×”时，要注意两边的拟合口径。

**第六，总参数/激活参数的 43× 是一个巨大的内存账单。** E=64 时，64×1T 激活对应约 43T 总参数；即使 64×7B 也对应约 301B 总参数。算力最优不等于显存可行。论文在讨论里承认，E 应该根据目标显存来选；但在主结论里，E=64 的配置被当作默认。读者如果把 Table 2 当成“应该训练的模型”，会低估内存和通信成本。

**第七，训练损失而非验证损失。** 论文说遵循 Hoffmann 等人的做法，用平滑后的训练损失做分析；所谓“validation”是把损失最低的 20% 模型留出做拟合验证，不是留出数据。训练损失和验证损失的 gap 可能随模型大小、G、数据重复程度变化；在这篇论文的“无限数据”假设下 gap 应该很小，但没有被量化。

**第八，没有共享专家。** DeepSeekMoE 的结果表明，共享专家能把公共知识从路由专家里抽出来，显著改变参数效率。本文的 G 是在“没有共享专家”的设定下拟合的；如果加上共享专家，最优 G 可能会移动。论文把 Dai 等人（2024）列为 concurrent work，但没有做联合实验。

**第九，没讨论训练稳定性。** MoE 常见的 loss spike、路由坍缩、专家重启，论文没有给数据。EC 路由本身避免了负载不均导致的坍缩，但大规模训练的数值稳定性、初始化敏感性，仍然是小模型实验覆盖不到的。

**第十，附录 D 的表格标签有个小笔误。** 正文说这一节是 E=16 的实验，Table 9 也用“16 × 100M”这样的记法，但 Table 7 的表头仍写作“64x3M”“64x7M”等。按上下文，Table 7 的“64×”应该是“16×”的笔误。这不影响结论，但引用具体配置时要注意。

## 12 | 结论：G=1 不是自然常数

回到论文的标题。它叫“Scaling Laws for Fine-Grained Mixture of Experts”，但真正的新东西不是“细粒度”这个架构，而是**把粒度放进 scaling law，然后重新做算力分配**。

这篇论文留下了三样东西。

**第一，一个可复用的比较框架。** 比较 MoE 和稠密模型，不要在同一个 N 或同一个 D 上比；要在同一个 FLOPs 上，让两边各自选最优的 N、D（以及 MoE 的 G），再比损失。这个框架比任何一个具体数字都重要。Clark 等人的“MoE 优势消失”和本文的“MoE 始终更省”，差异主要来自比较方式，不是来自模型本身。

**第二，一组可引用的定量结论。** 在 E=64、C4、EC 路由、0.13B–3.7B 总参数的设定下：

- G=1 不是最优；最优 G 从 10¹⁸ 量级的 8 涨到 10²⁵ 量级的 64；
- G=1 大约需要 1.7–2.2 倍 FLOPs 才能追上最优 G；
- 算力最优的 MoE 相对稠密模型，在 10²⁰ 时省 20×，10²⁵ 后省 40×+；
- E=64 时，总参数约是激活参数的 43 倍；Table 2 的“64×1T”是 1T 激活、约 43T 总参数。

**第三，一个明确的工程方向。** 专家大小不必等于 FFN；粒度是一个应该和模型宽度、算力预算一起调的超参数；路由开销决定了 G 的上限；LayerNorm、初始化、路由算法这些实现细节，在 G>1 时会从“小技巧”变成“必要条件”。

它的局限同样清楚：只测损失，不外推到下游；实验范围远小于预测范围；E 固定为 64；路由是 EC；FLOPs 不等于墙钟、显存和通信；没有共享专家；没有稳定性数据。这些局限没有推翻主结论，但决定了你应该怎么使用它——**把它当成“方向 + 量级”的依据，而不是“照抄配置”的配方。**

如果只记一句话，我会记这句：

**G=1 不是自然常数，它只是“专家和 FFN 一样大”这个历史默认值；当总算力和训练数据都可以随规模调整时，把专家切细、把路由做准，是 MoE 在同等算力下继续变便宜的一条独立杠杆。**

## 参考文献

1. Krajewski, J., Ludziejewski, J., Adamczewski, K., Pióro, M., Krutul, M., Antoniak, S., Ciebiera, K., Król, K., Odrzygóźdź, T., Sankowski, P., Cygan, M., Jaszczur, S. Scaling Laws for Fine-Grained Mixture of Experts. arXiv:2402.07871, 2024.
2. Clark, A., de las Casas, D., Guy, A., Mensch, A., Paganini, M., Hoffmann, J., Damoc, B., Hechtman, B., Cai, T., Borgeaud, S., et al. Unified Scaling Laws for Routed Language Models. arXiv:2202.01169, 2022.
3. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., Amodei, D. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
4. Hoffmann, J., Borgeaud, S., Mensch, A., Buchatskaya, E., Cai, T., Rutherford, E., de las Casas, D., Hendricks, L. A., Welbl, J., Clark, A., et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
5. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q. V., Hinton, G. E., Dean, J. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR, 2017.
6. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961, 2021.
7. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., Chen, Z. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR, 2021.
8. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML, 2022.
9. Zhou, Y., Lei, T., Liu, H., Du, N., Huang, Y., Zhao, V., Dai, A. M., Chen, Z., Le, Q. V., Laudon, J. Mixture-of-Experts with Expert Choice Routing. NeurIPS, 2022.
10. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066, 2024.
11. Lewis, M., Bhosale, S., Dettmers, T., Goyal, N., Zettlemoyer, L. BASE Layers: Simplifying Training of Large, Sparse Models. ICML, 2021.
12. Roller, S., Sukhbaatar, S., Szlam, A., Weston, J. Hash Layers for Large Sparse Models. arXiv:2106.04426, 2021.
13. Puigcerver, J., Riquelme, C., Mustafa, B., Houlsby, N. From Sparse to Soft Mixtures of Experts. arXiv:2308.00951, 2023.
14. Liu, Z. L., Dettmers, T., Lin, X. V., Stoyanov, V., Li, X. Towards a Unified View of Sparse Feed-Forward Network in Pretraining Large Language Model. arXiv:2305.13999, 2023.
15. Frantar, E., Riquelme, C., Houlsby, N., Alistarh, D., Evci, U. Scaling Laws for Sparsely-Connected Foundation Models. arXiv:2309.08520, 2023.
16. Artetxe, M., Bhosale, S., Goyal, N., Mihaylov, T., Ott, M., Shleifer, S., Lin, X. V., Du, J., Iyer, S., Pasunuru, R., et al. Efficient Large Scale Language Modeling with Mixtures of Experts. EMNLP, 2022.
17. Jiang, A. Q., Sablayrolles, A., Roux, A., Mensch, A., Savary, B., Bamford, C., Chaplot, D. S., de las Casas, D., Hanna, E. B., Bressand, F., et al. Mixtral of Experts. arXiv:2401.04088, 2024.
18. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
19. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
20. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 2020.
21. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR, 2019.
22. Huber, P. J. Robust Estimation of a Location Parameter. The Annals of Mathematical Statistics, 35(1):73–101, 1964.
23. Brent, R. P. An Algorithm with Guaranteed Convergence for Finding a Zero of a Function. The Computer Journal, 14(4):422–425, 1971.
24. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., Sutskever, I. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
25. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
