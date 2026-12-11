# GShard 论文精读：6000 亿参数的 MoE，和一套自动分片的编译器

> 逐节拆解 Lepikhin 等 2020 年论文 GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding（arXiv:2006.16668）
>
> 适合读者：知道 MoE 和模型并行，但想知道“千亿参数怎么在 2048 张 TPU 上 4 天训完”、以及“自动分片到底自动了什么”的人

2020 年 6 月，Google 把 GShard 投到 arXiv。标题把两件事并列：条件计算（conditional computation）和自动分片（automatic sharding）。论文给出的成绩单很醒目：一个 6000 亿参数的 MoE Transformer，在 2048 张 TPU v3 上训练 4 天，把 100 种语言翻译成英语，平均 BLEU 44.3，比 100 个各自训练的双语模型高 13.5；总成本 22.4 TPU core-years，而 100 个双语基线合计 29 core-years。作为对照，一个 23 亿参数的稠密 96 层 Transformer 要 235.5 core-years，平均 BLEU 只有 36.9。

但这篇论文真正的主角不是 600B，而是 GShard 本身：一组轻量注解 API，加一个 XLA 编译器里的 SPMD 分区器。模型开发者像在“一台有巨大显存的设备”上写代码，只在少数张量上标注 replicate、split 或 shard，编译器自动把计算切到几千张设备上，而且编译时间不随设备数增长。MoE 只是第一个用它跑起来的大模型。

这篇精读按“问题 → 模型 → 门控 → 抽象 → 编译器 → 实验 → 效率 → 边界 → 影响”展开，把每个数字的口径写清楚。主线不是“600B 有多大”，而是“容量、计算、显存、通信、可编程性这五本账，怎么同时算得过来”。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding |
| 作者 | Dmitry Lepikhin、HyoukJoong Lee、Yuanzhong Xu、Dehao Chen、Orhan Firat、Yanping Huang、Maxim Krikun、Noam Shazeer、Zhifeng Chen |
| 机构 | Google |
| 发表 | 2020；arXiv:2006.16668（预印本） |
| 问题 | 大模型训练的计算成本、编程难度、并行实现三件事难以同时解决 |
| 方法 | GShard 注解 API + XLA SPMD 分区器；MoE Transformer（top-2 门控） |
| 实验 | 100 语言→英语多语翻译；最大 600B 参数；2048 张 TPU v3 |
| 关键词 | 条件计算、MoE、自动分片、SPMD、专家容量、AllToAll |

把论文压成一句话：

**用条件计算把“容量”和“每 token 计算”解耦，用自动分片把“模型描述”和“并行实现”解耦，于是 600B 模型可以在 2048 张 TPU 上 4 天训完，质量还超过 100 个双语模型。**

三个关键数字：

- 600B / 2：最大模型总参数约 6000 亿，每个 token 最多激活 2 个专家；
- 16× → 3.6×：参数从 37.5B 到 600B 涨 16 倍，计算成本从 6 到 22 core-years 只涨 3.6 倍；
- 44.3 / 13.5：600B 在 100 语言→英语上平均 BLEU 44.3，比双语基线高 13.5。

先提醒三个口径：

- **600B 是总参数，不是每 token 计算。** 每个 token 只走 top-2 专家，单 token 计算量大致不随专家数增长；
- **“4 天”是 2048 张 TPU v3 的墙钟时间。** 成本要按 22.4 TPU core-years 算，不能把 4 天理解成“一台机器 4 天”；
- **质量基线是 100 个双语模型。** 每个约 0.4B、按语言单独调过；不是和单个稠密大模型比。和稠密模型比的是 2.3B 的 T(96L)。

## 01 | 问题：容量涨了，训练成本不能跟着爆

过去十年，深度学习的主线之一就是“更大模型 + 更多数据”。scaling law 的结论是：模型质量与数据量、计算量、模型规模呈幂律关系。但把模型做大，不只是“多买几张卡”：

- **计算**：全模型激活时，参数和数据一起涨，训练成本近似超线性增长；
- **显存**：单卡放不下，必须把权重、激活、优化器状态切开；
- **通信**：切开之后，设备之间要传张量，带宽可能成为瓶颈；
- **可编程性**：每一种切法都要改模型代码，改架构会牵动底层通信。

论文把实际困难归纳成四条：

1. **架构相关的模型并行支持缺失。** TensorFlow、PyTorch 里的朴素图切分，会因网络的串行依赖和梯度优化而严重低效。用户通常要把模型迁到专用框架，比如 GPipe 或 Mesh-TensorFlow。
2. **计算成本随模型规模超线性。** 加深或加宽至少线性增加 step time；层切分又带来通信开销和设备利用率下降。多加设备解决不了这个比例关系。
3. **巨型模型的图表示本身不可扩展。** 跨 D 张设备做层间切分，图可能有 O(D) 个节点；切分 gather 或 transpose 时，通信边可到 O(D²)。图构建和编译时间会先爆炸。
4. **分区策略的实现成本高。** 图级切分要调度串行依赖；算子级切分要为每种算子设计不同通信模式（累加、重排、广播）。框架算子又多，手工处理不现实。

GShard 的答案不是“再写一个专用框架”，而是三条设计原则：

- **Sub-linear scaling**：用条件计算，让每个 token 只激活一个子网络，容量涨、每 token 计算和通信基本不涨；
- **The power of abstraction**：把模型描述和分区实现分开，只注解少数关键张量，其余交给编译器；
- **Scalable compilers**：用 SPMD（Single Program Multiple Data），生成一个程序跑所有设备，编译时间与设备数无关。

这里先立一个后面反复用的区分：**总参数（容量）、每 token 计算、每设备显存、跨设备通信、可编程性**。MoE 省的是第二本账；GShard 的编译器管的是第三、第四、第五本账。把“稀疏”理解成“参数少”或“显存省”，都是误读。

## 02 | 模型：每隔一层 FFN，换成一个 MoE

标准 Transformer 的编码器是 self-attention 加 FFN 交替堆叠，解码器再多一个 cross-attention。GShard 的做法很直接：**把编码器和解码器里每隔一层的 FFN，换成一个 position-wise 的 MoE 层。** 其余结构不变，残差和 LayerNorm 保留。

MoE 层由 E 个前馈网络 FFN_1 … FFN_E 组成：

```text
Gs,E = GATE(xs)                        (1)
FFN_e(xs) = wo_e · ReLU(wi_e · xs)     (2)
ys = Σ_e Gs,e · FFN_e(xs)              (3)
```

其中 xs 是送进 MoE 层的 token，wi 和 wo 是专家（也就是前馈层）的输入、输出投影矩阵。门控向量 Gs,E 对每个专家给一个非负权重，绝大多数是 0；每个 token 最多被派给 2 个专家，对应的两个分量非零，表示这两个专家对最终输出的贡献比例。ys 就是被选中专家输出的加权平均。

专家和普通 FFN 同形：一个输入层、一个 ReLU 隐层、一个输出层。所以 MoE 不是把模型“变宽”成一个大 FFN，而是把 FFN 复制成 E 份，再按 token 路由。**总参数随 E 线性增长，单 token 计算只随 top-k 增长。**

论文把训练设备数直接绑成“每层专家数”，128、512、2048 个专家分别对应 128、512、2048 张 TPU。这不是硬性要求，只是为了简化实验。训练时权重和激活都用 float32，以保证数值稳定；这一点后面还会提到。

![MoE Transformer 的结构](images/fig01-moe-transformer.png)

*图 1：标准 Transformer 编码器（左）；每隔一层 FFN 换成 MoE（中）；多设备下 MoE 专家分片、其余层复制（右）。*

## 03 | 门控：top-2、专家容量、分组派发、辅助损失、随机路由

门控是 MoE 的核心。论文给它定了两个目标：

- **负载均衡**：不能总把 token 派给少数几个专家。否则这些专家输入缓冲爆炸、其余专家训练不足，整体变慢；
- **大规模效率**：门控的计算成本至少是 O(N·E)（N 个 token、E 个专家）。N 在百万量级、E 在千量级，串行实现会让大部分算力闲置。

围绕这两个目标，GShard 的门控有五个部件。Algorithm 1 的流程是：

```text
gS,E = softmax(wg · xS)   # token 的专家权重
mE = (1/S) Σ_s gs,E       # 每个专家平均门控
for s in 1..S:
    g1,e1,g2,e2 = top_2(gs,E)
    g1 = g1 / (g1 + g2)
    if c_e1 < C: Gs,e1 = g1
    c_e1 += 1
l_aux = (1/E) Σ_e (c_e / S) · m_e
for s in 1..S:
    g1,e1,g2,e2 = top_2(gs,E)
    g2 = g2 / (g1 + g2)
    rnd = uniform(0, 1)
    if c_e2 < C and 2·g2 > rnd: Gs,e2 = g2
    c_e2 += 1
```

**第一，专家容量（expert capacity）。** 每个专家能处理的 token 数有一个统一上限 C，取 O(N/E)。门控为每个专家维护计数器 c_e；当 token 选中的两个专家都已满，这个 token 就成了“溢出 token”，Gs,E 退化成零向量，它的表示 xs 通过残差连接直接传到下一层。容量是硬约束：它保证单个专家不会被打爆，代价是溢出 token 这一次不经过 MoE。

**第二，局部分组派发（local group dispatching）。** 把整个 batch 的 N 个 token 均匀分成 G 组，每组 S = N/G 个，各组独立并行处理。每个组拿到每个专家的“分数容量” 2N/(G·E)，组内保证不超过这个数。这样既保住了容量约束，又让门控可以并行，整体负载也均衡。这一步是把 O(N·E) 的串行门控变成可扩展实现的关键。

**第三，辅助损失（auxiliary loss）。** 门控不能总选同样的几个专家，否则少数专家容量溢出、其余专家闲置。论文沿用 Shazeer 等（2017）的思路加一个辅助项：

```text
l_aux = (1/E) Σ_e (c_e / S) · m_e
L = l_nll + k · l_aux
```

c_e/S 是路由到专家 e 的 token 比例，本来想最小化它的均方；但 c_e 来自 top-2，不可微，所以用每个专家的平均门控 m_e 作为可微近似，把 (c_e/S)² 换成 m_e·(c_e/S)。k 是一个常数乘子，要手调。

**第四，随机路由（random routing）。** 因为 ys 是选中专家的加权平均，如果第二名的权重 g2 很小，就没必要为它占一个容量。于是门控以正比于 g2 的概率把 token 派给第二好的专家：条件写成 `2·g2 > rnd`，rnd 是 0 到 1 的均匀随机数。这样能省下容量，也带来一点随机性。

**第五，top-2 归一化。** 两个被选中的门控值要重新归一化成 g1/(g1+g2) 和 g2/(g1+g2)，保证加权平均的系数和为 1。

和 2017 年那篇稀疏门控 MoE 相比，这套门控换了几个部件：

- 没有 noisy top-k 的高斯噪声，直接 softmax 后取 top-2；
- 用“硬容量”兜住负载，而不是只靠 CV² 软损失；
- 用分组派发换取并行性；
- 辅助损失用“平均门控 × 路由比例”，而不是 importance / load 两个 CV²；
- 新增随机路由来节省第二专家的容量。

后来的 MoE 系统里常见的 capacity factor、token dropping、aux loss，基本都能在这里找到原型。区别是：GShard 的容量是每个组固定分数，overflow 直接丢弃；今天的系统更多用可调的 capacity factor，并配合更稳定的路由损失。

![top-2 门控与容量](images/fig02-top2-gating.png)

*图 2：softmax 门控 → top-2 → 容量检查与分组派发 → dispatch / combine；超容量的 token 走残差，辅助损失和随机路由分别管均衡与效率。*

这里要克制两点。第一，top-2 是不可微的离散选择，辅助损失只是用平均门控做近似，不保证真正均衡。第二，容量溢出意味着信息丢失：溢出 token 这一层不经过专家，只靠残差。论文没有量化这种丢失对质量的影响，只用“没有观察到明显问题”带过。

## 04 | 抽象：在“单设备”上写模型，用注解描述分片

GShard 的第一层贡献是编程模型。它只要求用户在模型代码里注解少数关键张量，提供三个 API：

- `replicate(tensor)`：把张量复制到所有分区，常用于非 MoE 层的权重；
- `split(tensor, split_dimension, num_partitions)`：沿某一维切分，第 i 片放到第 i 张设备；
- `shard(tensor, device_assignment)`：更通用的多维切分，可以指定每个分片放在哪张设备。

`shard` 的 device_assignment 是一个和张量同秩的整数数组，元素个数等于分区数，每个元素是占据对应数据切片的设备 ID。比如形状 [3, 16, 64] 的张量配 [1, 2, 4] 的 device assignment，会切成 [3, 8, 16] 的分片。

关键在于：**这些调用只加注解，不改变用户程序里的逻辑形状。** 用户仍然按完整形状写代码，不用关心“切不匀怎么办”。注解是逐张量的，所以模型的不同部分可以用不同切法：attention 按 batch 切、权重复制；MoE 的专家按 expert 维切到很多设备。模型在两种模式之间来回切换，这正是 MoE Transformer 的需要。

MoE 层本身用线性代数表达。Algorithm 2 把整个集群当成一台设备，用 einsum 写核心计算：

```text
gates = softmax(einsum("GSM,ME->GSE", inputs, wg))
combine_weights, dispatch_mask = Top2Gating(gates)
dispatched = einsum("GSEC,GSM->EGCM",
                   dispatch_mask, reshaped_inputs)
h = einsum("EGCM,EMH->EGCH", dispatched, wi)
h = relu(h)
expert_outputs = einsum("EGCH,EHM->GECM", h, wo)
outputs = einsum("GSEC,GECM->GSM",
                 combine_weights, expert_outputs)
```

字母下面的下划线表示这一维会被切分：G 是组、E 是专家。combine_weights 是一个 4 维张量 [G, S, E, C]，combine_weights[g, s, e, c] 非零，表示第 g 组的第 s 个 token 被送到专家 e 的第 c 个缓冲位置；对固定的 (g, s)，这个切片里最多两个非零值。dispatch_mask 就是把非零值全部置 1 的二值版本。

对应的分片注解很短：

```text
inputs = split(inputs, 0, D)      # 沿组维切
wg = replicate(wg)                # 门控权重复制
...
# 改沿专家维切
dispatched = split(dispatched, 0, D)
```

**用户不需要注解每个张量。** 论文的建议是：只注解少数重要算子（比如 einsum），编译器用迭代的数据流分析，从已注解的算子向邻居传播分片信息，尽量让相邻算子的切法一致、减少 reshard。反向传播的图通常由前端框架自动生成，用户拿不到那些张量，所以编译器必须能推断缺失的分片。这也是为什么强调“注解少数关键张量”而不是“全注解”。

GShard 还允许手工分区和自动分区混用。典型例子是 Gather：框架的 Gather 定义不携带索引范围信息，编译器只能保守地加通信；但用户可能知道某个 Gather 只在分区内打乱，就可以手动缩小维度、做局部 Gather。论文给了一段 auto 和 manual 分区互相转换的伪代码，说明这种“用户在关键点上接管”的能力是设计的一部分，不是补丁。

复杂度上，论文给了一个账：在每组 token 数 O(1)、G = O(D)、S = O(1)、E = O(D)、每组容量 C = O(1/D) 的设定下，每设备 FLOPs = O(D) + 3·O(1)，而 O(D) 那一项被 H 和 S 压住，实际上可视为 O(1)；跨设备通信是 O(√D)。这就是“sublinear scaling”的定量含义。

## 05 | 编译器：SPMD 分区器，一个程序跑所有设备

GShard 的第二层贡献是编译器。它的核心选择是 **SPMD，而不是 MPMD**。

以 4 张设备上切一个点积 [M, K] × [K, N] = [M, N] 为例，两个操作数都沿收缩维 K 切，每张设备算局部结果，再用 AllReduce 合并：

- **MPMD**：为每张设备生成一套独立算子，图里节点数随设备数线性增长；设备越多，编译越慢；
- **SPMD**：生成一个程序，所有设备跑同一份代码，只是分到的数据不同；编译时间与设备数无关。

论文明确说，SPMD 是能扩到几千个分区的关键。它把“分区”从图的层面下沉到算子层面：编译器逐个算子地把“全尺寸算子”改写成“分区尺寸算子”，再插入必要的跨设备通信。

![MPMD 与 SPMD](images/fig03-spmd-vs-mpmd.png)

*图 3：同一个点积在 4 张设备上的两种切法。MPMD 为每张设备生成独立算子，图节点随设备数增长；SPMD 生成一个程序，所有设备共用，编译时间与设备数无关。*

通信原语有四类：

| 原语 | 作用 | 扩展性 |
|---|---|---|
| CollectivePermute | 按源-目标对搬数据；用于重排和 halo 交换 | 固定输入下 O(1) |
| AllGather | 把各分片拼成复制张量 | O(D) |
| AllReduce | 对 partial 结果做逐元素归约 | TPU 上 O(1) |
| AllToAll | 把一个维度上的分片重排到另一个维度 | 2D TPU 上 O(√D) |

其中 AllReduce 和 AllToAll 是 MoE 的两个关键原语：AllReduce 用来合并 partial 结果，AllToAll 用来做 reshard。

Einsum 是最关键的算子。XLA 把它表示成 Dot，维度分三类：

- **batch 维**：天然并行，LHS、RHS、输出都有，每个输出元素只依赖对应 batch；
- **contracting 维**：只出现在操作数里，LHS 和 RHS 必须一致，最后求和消掉；
- **non-contracting 维**：只出现在一个操作数和输出里，各自继承。

分片传播优先让 batch 维在 LHS、RHS、输出上取相同切法，这样不需要通信。做不到时，出现三种通信：

1. **Resharding**：算完局部 Einsum 后，把结果从 G 维切法换成 E 维切法。MoE 的 dispatch 就是这种，正好用 AllToAll，因为 resharding 在 TPU 上便宜（图 4 的 ①）。
2. **累加 partial 结果**：如果沿 contracting 维切，每张设备只有部分和，需要 AllReduce 合并（图 4 的 ②）。
3. **循环切片**：如果两个操作数都沿 non-contracting 维切，不能直接算局部 Einsum；把一个操作数复制又可能放不下。论文用类似 Cannon 算法的循环，一次算一片，用 CollectivePermute 传输入，整个过程不产生全尺寸张量（图 4 的 ③）。

![Einsum 分区与通信](images/fig04-einsum-partition.png)

*图 4：三种 Einsum 分片与通信：G→E 的 AllToAll reshard、contracting 维的 AllReduce、以及循环切片里的 CollectivePermute。*

除了 Einsum，编译器还要支持“完整算子集”，这带来三类麻烦：

- **静态形状与不整除切分**：XLA 要求形状静态。维度不能被分区数整除时，向上取整到倍数，填充区可以是任意值；但算 Reduce-Add 时必须填单位元 0。论文用 Iota + 分区偏移 + 比较 + select 来 mask 掉填充区。
- **静态算子配置**：卷积的 padding、stride、dilation 是静态的，但不同分区可能需要不同的 padding。编译器会选择让某些分区多算一点，再切掉多余部分。
- **Halo 交换**：卷积、ReduceWindow 这类窗口算子，相邻分区需要重叠的输入。用 CollectivePermute 交换 halo；由于 halo 大小可能随分区变化，还要配合 padding、DynamicSlice 和 masking。Slice、Pad、Reshape、Reverse 这些改变形状或边界的算子，也可能需要类似的 halo 交换。

这些细节听起来琐碎，但它们是“能编译到几千张设备”和“编译不出来”的分界线。论文最后用 XLA 的 fusion 和 code motion 把切片、填充、拼接、mask 的开销藏掉，运行时开销通常可以忽略。

## 06 | 实验设置：100 种语言、250 亿句对、每个模型 1 万亿 token

GShard 选择多语机器翻译来验证，因为它是天然的多任务学习：一个模型同时学多个语言对。

数据是从网页挖的并行语料，覆盖 100 种语言与英语互译，合计约 250 亿个训练样本。数据噪声大、领域杂，语言之间严重不均衡，从高资源语言的数十亿样本到低资源语言的数万样本，呈陡峭的幂律。论文聚焦“100 种语言 → 英语”，实际用于训练的约 130 亿样本。评估时排除了哈萨克语和拉丁语到英语。

基线有两类：

- **100 个双语模型**：每种语言单独训练、单独调参，每个约 0.4B 参数，合计约 29 TPU core-years；
- **稠密 T(96L)**：96 层 Transformer 编码器-解码器，2.3B 参数，用 GPipe 在 2048 张 TPU v3 上训练超过 6 周，约 235.5 core-years，是论文最强的单稠密模型基线。

MoE 模型家族沿两条轴变化：层数 L（12、36、60）和每层专家数 E（128、512、2048）。训练设备数等于每层专家数。每个模型都训练到看见 1 万亿 token；论文说在这个点上没有观察到过拟合，继续训练 loss 还会降。

| 模型（E, L） | 总权重 | 训练核心数 |
|---|---|---|
| MoE(128E, 12L) | 12.5B | 128 |
| MoE(128E, 36L) | 37B | 128 |
| MoE(512E, 12L) | 50B | 512 |
| MoE(512E, 36L) | 150B | 512 |
| MoE(2048E, 12L) | 200B | 2048 |
| MoE(2048E, 36L) | 600B | 2048 |
| MoE(2048E, 60L) | 1T | 2048（未纳入结果） |

最后一行是 1T 参数的模型，用 bfloat16 激活训练。论文说它可以训，但需要大量手工诊断，且遇到数值稳定性问题，所以没有把结果放进来。**这篇论文的正式结果上限是 600B，不是 1T。**

模型细节在附录：模型维 1024，FFN 和 MoE 隐层 8192，16 个注意力头，key/value 维 128，dropout 0.1；Adafactor 优化器（factorized 二阶矩、β1 = 0、β2 = 0.99、1 − t^−0.8 调度、更新裁剪 1.0、学习率 1.0 在 10k 步后按平方根衰减）；SentencePiece 词表，源侧 102 种语言共享 64000，目标侧英语 32000。

## 07 | 结果一：两条扩展轴，和一条容量瓶颈

实验结果可以拆成两条轴。

**第一条轴是深度。** 固定每层专家数，把层数从 12 加到 36，三个专家规模都涨：

- 128E：36.7 → 39.0，+2.3；
- 512E：40.0 → 43.7，+3.7；
- 2048E：41.3 → 44.3，+3.0。

论文概括为“平均 +2 到 3 BLEU”，对高资源和低资源都有提升。

**第二条轴是专家数。** 固定深度，把每层专家数从 128 加到 512，再 512 加到 2048：

- 12L：128→512 是 36.7 → 40.0，+3.3；512→2048 是 40.0 → 41.3，+1.3；
- 36L：128→512 是 39.0 → 43.7，+4.7；512→2048 是 43.7 → 44.3，+0.6。

这里出现论文最重要的一个定性结论：**容量瓶颈在 128 到 512 个专家之间。** 从 128 扩到 512，质量大幅跳升；从 512 再扩到 2048，收益明显变小。一旦容量瓶颈被解开，继续加深度才划算：12L 到 36L 在 512E 上能拿到 +3.7；但如果容量没解开，加深度的收益也有限。

高资源和低资源的反应也不一样。**加专家主要帮高资源语言**：它增加的是“每任务可用容量”，同时减少了共享子网络，低资源语言能蹭到的正迁移反而变少。**加深度主要帮低资源语言**：共享子网络更多，迁移带宽更大。论文拿稠密 T(96L) 和浅层 MoE(128E, 12L) 比：在高资源到中资源区间差距不大，越往低资源走，T(96L) 的优势越明显，因为它的共享子网络是 100%。而 MoE(128E, 36L) 用 37B 参数就能达到相近的低资源迁移效果。

训练效率上（Table 2），更深的模型样本效率更高：

| 模型 | 到 loss 0.7 的 token 数 | 到 loss 0.6 的 token 数 |
|---|---|---|
| MoE(2048E, 36L) | 82B | 175B |
| MoE(2048E, 12L) | 176B | 484B |
| MoE(512E, 36L) | 66B | 170B |
| MoE(512E, 12L) | 141B | 486B |
| MoE(128E, 36L) | 321B | 1074B |
| MoE(128E, 12L) | 995B | — |

深度从 12 加到 36，达到同一 loss 需要的 token 数少 2 到 3 倍。另一个有趣的点：MoE(512E, 36L) 只用 66B token 就到 0.7，比 600B 的 82B 还快。这再次说明 512 专家已经把容量瓶颈解开，再往上加参数，样本效率不再明显改善。

一句话总结这一节：**参数多不等于所有指标都更好。容量、深度、迁移是一组互相牵制的变量；先解开容量瓶颈，再加深度，是对的顺序。**

![两条扩展轴](images/fig05-scaling-axes.png)

*图 5：深度与专家两条轴。深度在三个专家规模上都带来 +2.3 到 +3.7 BLEU；专家数在 128→512 收益大、512→2048 收益小；容量瓶颈大约在 128 到 512 之间。*

## 08 | 结果二：600B 用 4 天，质量和成本一起算

把所有模型放到同一张表里（Table 3 + Figure 6）：

| 模型 | 成本 / 墙钟 | 平均 BLEU（Δ） |
|---|---|---|
| MoE(2048E, 36L) 600B | 22.4 core-years / 4.0 天 | 44.3（+13.5） |
| MoE(2048E, 12L) 200B | 7.5 / 1.4 天 | 41.3（+10.5） |
| MoE(512E, 36L) 150B | 15.5 / 11.0 天 | 43.7（+12.9） |
| MoE(512E, 12L) 50B | 4.9 / 3.5 天 | 40.0（+9.2） |
| MoE(128E, 36L) 37B | 6.1 / 17.3 天 | 39.0（+8.2） |
| MoE(128E, 12L) 12.5B | 1.9 / 5.4 天 | 36.7（+5.9） |
| T(96L) 稠密 2.3B | ~235.5 / ~42 天 | 36.9（+6.1） |
| 100 个双语基线 | ~29 / — | 30.8（—） |

读这张表要注意四件事。

**第一，16 倍参数只花 3.6 倍成本。** 从 37B 到 600B，参数涨 16 倍，成本从 6.1 到 22.4 core-years，约 3.6 倍；墙钟从 17.3 天降到 4 天，是因为同时把核心数从 128 加到了 2048。这是“容量与计算解耦”的直接体现：多出来的参数主要放在专家里，每个 token 只算 2 个专家。口径上，Figure 1 把 37B 写作 37.5B、把 6.1 写作 6，比例不变。

**第二，600B 比 100 个双语模型更便宜，质量更高。** 22.4 vs 29 core-years，约省 23%；平均 BLEU 44.3 vs 30.8，高 13.5。而且这是一个模型覆盖 100 个方向，不是 100 个模型各自为战。

**第三，和稠密模型比，优势更大。** T(96L) 用 235.5 core-years、约 42 天，平均 BLEU 36.9；600B 用 22.4 core-years、4 天，44.3。成本约为 1/10.5，BLEU 高 7.4。论文的结论是：条件计算比稠密扩展“实际得多”。

**第四，顶端收益在递减。** 150B 的 43.7 已经非常接近 600B 的 44.3；从 150B 到 600B，参数 4 倍、成本 +45%，只换来 +0.6 BLEU。如果目标是“够用的质量”，150B 可能是更划算的点；如果目标是“榜单最好”，600B 才值得。论文没有回避这一点，它把“容量瓶颈”和“正迁移”的权衡摆在了明面上。

还有一个容易忽略的对比：200B 的 12L 模型（41.3）反而不如 150B 的 36L 模型（43.7），虽然后者更贵（15.5 vs 7.5 core-years）。这说明在容量瓶颈已经解开之后，**深度比单纯堆专家更值钱**；堆专家买到的是容量，堆深度买到的是样本效率和迁移。

![规模、质量与成本](images/fig06-quality-cost.png)

*图 6：参数从 37.5B 到 600B 涨 16 倍，计算成本只涨 3.6 倍；600B 比 100 个双语模型（29 core-years）便宜、比 2.3B 稠密 T(96L)（235.5 core-years）便宜约 10.5 倍，质量更高。*

## 09 | 效率：O(1) 显存、1.7 倍步时、√D 通信

大模型论文很容易只报质量，GShard 花了整整一节报系统效率。

**显存。** 每设备的显存有三类：复制的权重（非 MoE 层）、分片的权重（MoE 专家）、激活。固定层数、增加专家数时，权重和激活的每设备占用基本不变，所以是 O(1)；固定专家数、增加层数时，两者线性增长。论文的 Figure 7 显示，600B（2048E, 36L）每设备约 12GB；60L 的激活反而比 36L 小，因为显存不够时编译器自动做 rematerialization，反向时重算一部分激活。重算开销：36L 和 60L 分别有 28% 和 34% 的周期花在重算上，12L 和 24L 能放下，0%。

**运行时。** 模型从 128 专家扩到 2048 专家（16 倍），每设备时间只增加 1.7 倍。相对 roofline（假设计算、显存、通信各自能跑满峰值）的利用率，128 专家时超过 70%，2048 专家时仍有 48%。其中：

- FFN 和 Transformer 投影是大的矩阵乘，达到峰值的 85% 以上；
- attention 是 batch matmul，序列短时受显存带宽限制，只有 30% 以上；
- 门控的 Einsum 在 16 倍专家下时间约 2 倍，但占比很小；
- 门控里的 Cumsum 是串行的，2048 专家时占 MoE + Transformer 总时间不到 10%；
- 最重的是 dispatch / combine 的 AllToAll：16 倍专家下时间约 3.75 倍，占比从 16% 升到 36%。

**通信。** 这是 GShard 最值得记的一组数：

- AllReduce 在 TPU 上时间与设备数无关，约 O(1)；
- AllToAll 约 O(√D)：分区从 16 增到 2048（128 倍），时间只增约 9 倍；
- 在 2D TPU 集群上，若带宽受限，t = d·h/l = O(D·√D/D) = O(√D)；若延迟受限，t = O(h) = O(√D)。

Table 4 给了常见算子的扩展性：Add、Matmul（沿 batch 或 contracting 维）、Reduce 基本都是每设备 O(1) 计算；只有两个操作数切法不匹配的 Matmul 会出现每设备 O(D) 计算和 O(D) 通信。这不是分区算法低效，而是全算子的总计算本来就是 O(D²)，不同切法只是在 AllGather 和 CollectivePermute 之间做选择。

![效率与扩展](images/fig07-efficiency.png)

*图 7：左：固定层数、增加专家数时，每设备显存基本不变；右：128→2048 专家（16 倍）步时只增 1.7 倍，roofline 利用率从 >70% 降到 48%，AllToAll 仍是 O(√D)。*

这里有一个隐含的上限：容量 C = O(1/D)，而 C 至少要等于 1，所以这套参数化不能无限扩。论文说“扩到几千个专家够用”，但没有说能扩到几十万。通信占比升到 36% 也说明：规模越大，AllToAll 越像是新的主角。

## 10 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **600B 是总参数，不是每 token 计算。** 每个 token 只激活 top-2 专家；600B 的“大”主要大在专家池，不在单次前向。
2. **1T 模型的结果没有进论文。** 2048E、60L 的 1T 模型用 bfloat16 训练时遇到数值稳定性问题，需要大量手工诊断，结果被排除。正式结论的上限是 600B。
3. **“4 天”是墙钟，不是成本。** 4 天对应 2048 张 TPU，成本 22.4 core-years；和 100 个双语模型的 29 core-years 比，是“1 个模型 vs 100 个模型”的总成本比较。
4. **质量基线是 100 个双语模型。** 每个约 0.4B、按语言调参；这不是和“单个最强稠密模型”比。和稠密模型比的是 2.3B 的 T(96L)，成本 235.5 core-years、BLEU 36.9。
5. **顶端收益递减。** 150B → 600B 只 +0.6 BLEU，成本 +45%，参数 4 倍；论文自己也说容量瓶颈解开后，继续加专家收益变小。
6. **容量瓶颈是实验观察，不是定理。** “128 到 512 之间”是针对这个参数量、语言数、数据量的设置；换数据或换模型，位置可能移动。
7. **专家更多偏向高资源，深度偏向低资源。** 参数多不等于所有语言都更好；稠密 T(96L) 在低资源端有更强的正迁移。
8. **负载均衡是硬容量 + 软损失。** 溢出 token 直接丢弃（走残差），辅助损失只是软约束，k 要手调；论文没有量化丢弃对质量的影响。
9. **训练稳定性依赖一整套配方。** float32、Adafactor、warmup 与平方根衰减、更新裁剪；bfloat16 的 1T 实验就遇到数值稳定性问题，结果被排除。缺一个细节，可能就训不起来。
10. **推理没有单独优化。** 解码是自回归的，每个解码 MoE 层、每个 token 都要 dispatch / combine 跨设备通信；论文的推理用与训练相同的集群和设备数。附录 A.1 只提了 flat beam search 这种解码技巧：把 beam 展平成一条序列，避免每轮重排 key/value。推理延迟和成本不是这篇论文的重点。
11. **只做了翻译。** 没有语言理解、生成、下游微调任务；数据是内部网页语料，不可复现；评估排除了哈萨克语和拉丁语到英语。
12. **BLEU 是相对双语基线的 ΔBLEU。** 它回答“一个多语模型比单独的双语模型好多少”，不是“在所有翻译系统里绝对最强”。
13. **路由的可解释性没有分析。** 专家是否按语言、句法或语义专业化，论文没有给探针；2017 年那篇至少给了 Table 9 的定性证据，这篇连这样的观察都没有。
14. **O(1) 显存是“随专家数”的 O(1)。** 随层数仍然线性；rematerialization 是用计算换显存；60L 的激活比 36L 小，代价是 34% 的重算周期。
15. **通信是主要成本。** 2048 专家时 AllToAll 占 MoE + Transformer 的 36%；AllToAll 仍是 O(√D)，规模越大越贵。GShard 没有消除通信，只是让它可接受。
16. **GShard 是编译器 + 注解，MoE 只是一个应用。** 论文证明了这套抽象能跑 MoE，但没有证明它对所有模型、所有并行模式都是最优解。

## 11 | 影响：从 GShard 到 GSPMD、Switch、GLaM、DeepSeek

GShard 留下的不是某个具体网络，而是两层可复用的东西。

**第一层是编译器抽象。** 注解 + SPMD 分区器 + 通信原语，把“模型描述”和“并行实现”分开。这条线后来被 GSPMD（Xu 等，2021）推广成通用的自动并行：同一套思路进入 XLA，成为 JAX 的 sharding / pjit 一脉的基础。今天说“写单设备代码，编译器自动切到多设备”，源头基本都能追到这里。

**第二层是 MoE 配方。** top-2 门控、专家容量、分组派发、辅助损失、随机路由，构成了 Transformer MoE 的早期工程模板。后续路线大致是：

| 模型 | 关键变化 | 规模 |
|---|---|---|
| GShard (2020) | top-2 + 容量 + 辅助损失 + SPMD | 600B |
| Switch Transformer (2021) | 简化成 top-1，降低通信和实现复杂度 | 1.6T |
| GLaM (2022) | 每 token 激活更少，强调能效 | 1.2T 总 / 97B 激活 |
| ST-MoE (2022) | router z-loss、训练稳定性 | 269B |
| DeepSeekMoE (2024) | 细粒度专家 + 共享专家 | 16B/145B |
| DeepSeek-V3 (2024) | aux-loss-free 均衡、FP8、MTP | 671B 总 / 37B 激活 |

![GShard 的影响](images/fig08-lineage.png)

*图 8：GShard 留下两条线。编译器线是注解 + SPMD，后来一般化成 GSPMD 与 JAX sharding；模型线是 Transformer MoE，后来演化出 Switch、GLaM、ST-MoE、DeepSeekMoE 和 DeepSeek-V3。*

几条具体的继承关系：

- **capacity factor**：GShard 的“每专家容量”就是后来 capacity factor 的原型；今天把它做成一个可调乘子，再配合 token dropping。
- **aux loss**：GShard 用平均门控 × 路由比例做可微近似；后来的 ST-MoE 加 router z-loss 稳定路由，DeepSeek-V3 干脆用 aux-loss-free 的偏置调整。
- **top-1 vs top-2**：Switch 用 top-1 换更低的通信和更简单的实现；GShard 的 top-2 是质量和成本之间的中间点。
- **AllToAll 专家并行**：GShard 的 dispatch / combine 就是专家并行的雏形；今天的 MoE 训练系统仍然围绕 AllToAll 做优化。
- **自动分片**：GShard 的注解 API 是“编译器接管并行”的早期产品化；GSPMD 和 JAX sharding 把它一般化。

如果只记一件事：**GShard 的长期价值，可能不在 600B 这个数字，而在“让模型代码不感知设备数”这个抽象。** MoE 会换配方，TPU 会换代，但“写一份程序、编译器负责切分和通信”这个方向，一直延续到了今天。

## 12 | 三句话结论

1. **结构**：把 Transformer 每隔一层的 FFN 换成 top-2 MoE；专家分片、其余层复制；每个 token 只算 2 个专家，总参数与每 token 计算解耦。
2. **系统**：注解 API + XLA SPMD 分区器，生成一个程序跑所有设备，编译时间与设备数无关；AllToAll / AllReduce / AllGather / CollectivePermute 把分片接起来。
3. **证据**：600B / 2048 TPU / 4 天 / 22.4 core-years，100 语言→英语平均 BLEU 44.3（+13.5）；16 倍参数只花 3.6 倍成本，平均质量超过 100 个双语模型和 2.3B 稠密模型；但顶端收益递减，通信占比随规模上升到 36%。

## 参考文献

1. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
2. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
3. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. 2017. Attention Is All You Need. NeurIPS. arXiv:1706.03762.
4. Huang, Y., Cheng, Y., Bapna, A., Firat, O., Chen, D., Chen, M., Lee, H., Ngiam, J., Le, Q. V., Wu, Y., and Chen, Z. 2019. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS. arXiv:1811.06965.
5. Shazeer, N., Cheng, Y., Parmar, N., Tran, D., Vaswani, A., Koanantakool, P., Hawkins, P., Lee, H., Hong, M., Young, C., et al. 2018. Mesh-TensorFlow: Deep Learning for Supercomputers. NeurIPS. arXiv:1811.02084.
6. Xu, Y., Lee, H., Chen, D., Hechtman, B., Huang, Y., Joshi, R., Krikun, M., Lepikhin, D., Ly, A., Maggioni, M., et al. 2021. GSPMD: General and Scalable Parallelization for ML Computation Graphs. arXiv:2105.04663.
7. Fedus, W., Zoph, B., and Shazeer, N. 2021. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961.
8. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
9. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
10. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
11. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
12. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
13. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. 2020. Language Models are Few-Shot Learners. arXiv:2005.14165.
14. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. 2019. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. arXiv:1910.02054.
15. Shazeer, N., and Stern, M. 2018. Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML. arXiv:1804.04235.
16. Kudo, T., and Richardson, J. 2018. SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing. EMNLP. arXiv:1808.06226.
17. Arivazhagan, N., Bapna, A., Firat, O., Lepikhin, D., Johnson, M., Krikun, M., Chen, M. X., Cao, Y., Foster, G., Cherry, C., et al. 2019. Massively Multilingual Neural Machine Translation in the Wild: Findings and Challenges. arXiv:1907.05019.
18. Johnson, M., Schuster, M., Le, Q. V., Krikun, M., Wu, Y., Chen, Z., Thorat, N., Viégas, F., Wattenberg, M., Corrado, G., et al. 2017. Google's Multilingual Neural Machine Translation System: Enabling Zero-Shot Translation. TACL 5:339–351.
19. Cannon, L. E. 1969. A Cellular Computer to Implement the Kalman Filter Algorithm. PhD thesis, Montana State University.
20. Jia, Z., Zaharia, M., and Aiken, A. 2019. Beyond Data and Model Parallelism for Deep Neural Networks. SysML.
