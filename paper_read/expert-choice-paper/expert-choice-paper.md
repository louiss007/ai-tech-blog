# Expert Choice 论文精读：让专家挑 token，负载均衡不再靠辅助损失

> 逐节拆解 Zhou、Lei、Liu 等《Mixture-of-Experts with Expert Choice Routing》（NeurIPS 2022；arXiv:2202.09368）
>
> 适合读者：知道 MoE 的 top-k 路由，但想知道“反过来让专家选 token”为什么能更快、负载均衡到底保证了什么、以及它在自回归模型上卡在哪里的人

2017 年，Shazeer 等人把稀疏门控 MoE 放进 LSTM，证明了“总参数可以远大于每 token 计算”。2020 年，GShard 用 top-2 路由、专家容量和辅助负载均衡损失，把 MoE 推到 600B。2021 年，Switch Transformer 把 top-2 简化成 top-1，把路由、容量和通信一起砍半，推到 1.6T。

这三篇有一个共同点：**都是 token 选专家。** 每个 token 独立地给自己的专家打分，取分数最高的一个或两个。路由器是一个“每 token 分类器”，它只看见自己，看不见全局负载。于是负载均衡只能靠两样东西补：一个软的辅助损失，一个硬的专家容量。辅助损失想把 token 推均匀，主损失想让它去最合适的专家，两者经常打架；容量满了，多出来的 token 直接被丢掉。

Expert Choice 的切入点只有一句话：**把路由矩阵转置，让每个专家挑 token。** 每个专家从整个 batch 里选 top-k 个 token，k 是固定桶大小。这样每个专家恰好收到 k 个 token，负载均衡由构造保证，不需要辅助损失；每个 token 可以被不同数量的专家选中，计算量按 token 的重要性分配。

这篇精读的主线不是“又一个 MoE 变体”，而是“把路由反过来之后，哪本账变好了，哪本账变差了”。按“问题 → 方法 → 为什么有效 → 训练效率 → 下游 → 异构性 → 系统 → 边界 → 影响”展开。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Mixture-of-Experts with Expert Choice Routing |
| 作者 | Yanqi Zhou、Tao Lei、Hanxiao Liu、Nan Du、Yanping Huang、Vincent Zhao、Andrew Dai、Zhifeng Chen、Quoc Le、James Laudon |
| 机构 | Google |
| 发表 | NeurIPS 2022；arXiv:2202.09368v2，2022 年 10 月 |
| 问题 | token-choice 路由天然负载不均；辅助损失只能软约束，容量溢出会丢 token；每个 token 固定 k 个专家，计算不随输入难度变化 |
| 方法 | 每个专家对全 batch token 做 top-k；k = n·c/e；完美专家级负载均衡；token 可变专家数；无辅助损失 |
| 实验 | GLaM 1.6T token 预训练；16–128 专家；8B/64E；GLUE / SuperGLUE 11 任务微调；容量因子、capped EC、Hash Layer 消融 |
| 关键词 | 混合专家、专家选择、负载均衡、异构计算、容量因子、路由 |

把论文压成一句话：

**把 token-to-expert 的 top-k 从“每行选专家”改成“每列选 token”；每个专家恰好处理 k 个 token，负载均衡由构造保证，token 按学到的亲和度拿到可变数量的专家，不需要辅助损失。**

三个关键数字：

- **2×**：8B/64E 的 EC-CF2 在相同每 token 激活计算下，达到 GShard top-2 同等困惑度所需步数不到一半；GShard 每步还慢 20%；
- **92.6 / 90.3 / 88.9**：8B/64E 在 11 个 GLUE / SuperGLUE 任务上的平均分；Expert Choice 92.6，GShard top-2 90.3，Switch top-1 88.9；
- **23% / 3%**：100M/64E 的路由统计；23% 的 token 被 3–4 个专家选中，约 3% 被 4 个以上选中，多数 token 只被 1–2 个专家选中。

先提醒三个口径：

- **2× 是“相同激活计算下、达到同等困惑度的步数”，不是“任何设置都快 2 倍”。** 它对比的是 GShard top-2，模型是 8B/64E，容量因子 2；换规模、换基线、换容量因子，数字会变；
- **“完美负载均衡”是专家级，不是 token 级。** 每个专家恰好 k 个 token；但 token 可以一个专家都没有，也可以被很多专家选中。均衡的对象从专家换成了 token；
- **8B/64E 不是 8B 激活。** 它的总参数是 143B，每 token 激活约 9.8B；稠密对照是 8.7B。名字里的 8B 是量级标签，不是精确的激活参数。

## 01 | 问题：token 选专家，为什么会失衡

先把 token-choice 的流程写清楚。一个 batch 有 n 个 token，e 个专家，隐藏维 d。路由器是一个矩阵 W_r ∈ R^{d×e}，对每个 token 算一组专家分数：

```text
p_i = softmax(W_r · x_i)
T_i = top-k(p_i)
p_i ∈ R^e
```

然后每个专家有一个容量 C，通常是：

```text
C = (n / e) × capacity_factor
```

如果某个专家收到的 token 超过 C，多出来的 token 就不经过这个专家，直接走残差。为了让 token 别都挤到少数专家，再加一个辅助负载均衡损失：

```text
loss_aux = α · e · Σ_i f_i · P_i
f_i = 派给 i 的 token 比例
P_i = 路由器给 i 的概率质量
```

这套流程在 Switch 和 GShard 里都工作，但论文认为它有三个结构性缺陷。

**第一，负载不均。** 每个 token 独立做 top-k，没有人对全局负载负责。论文观察到，在 token-choice 里，某些专家的 over-capacity ratio 可以达到 20%–40%——也就是说，派给这些专家的 token 里有相当一部分会被丢掉。被丢掉的 token 这一层只靠残差，专家容量被浪费；同时，step latency 由最忙的专家决定，最忙的专家越满，整步越慢。辅助损失能缓解，但它是一个软约束，尤其在训练早期，路由器还没有学会分工时，均衡效果有限。

**第二，专家欠专业化。** 理想情况下，路由器应该把相似或相关的 token 送到同一个专家，让专家形成分工。但辅助损失越大，路由器越倾向于“为了均匀而均匀”，把 token 推给不是最合适的专家；辅助损失越小，负载又越不均。论文说，在 token-choice 下，要同时找到“足够均衡”和“足够专业化”的辅助损失权重很难。结果可能是冗余专家，或者每个专家都学了一点、但都不精。

**第三，每个 token 的计算固定。** token-choice 里每个 token 恰好拿 k 个专家，不管它是“the”这样的功能词，还是罕见实体、关键推理步。条件计算的初衷是“按需激活”，但 token-choice 只做到了“按 token 激活固定数量的参数”，没有做到“按 token 难度分配不同计算”。论文的假设是：**不同 token 的重要性不同，计算应该可多可少。**

这三个缺陷有一个共同的根：**token-choice 是一个去中心化的决定。** 每个 token 只优化自己的亲和度，全局负载是涌现出来的，不是设计出来的。你只能用辅助损失去“劝”，用容量去“卡”。劝得住就均衡，劝不住就丢 token。

论文的切入点因此不是“把辅助损失调得更好”，而是“换一个谁来做决定的人”：**让专家来做选择。** 专家看得见整个 batch，它可以只挑自己最想要的 k 个 token；每个专家都挑满 k 个，负载自然就平了。至于每个 token 被几个专家挑走，交给路由器学。

在相关工作里，论文把这条路和几种替代方案区分开：

- **Base Layers（Lewis 等，2021）** 把路由写成一个线性分配问题，在“每个专家收到相同数量 token”的约束下最大化 token-expert 亲和度；
- **Hash Layers（Roller 等，2021）** 用哈希把 token 映射到专家，天然均衡，但不学习亲和度；
- **Hard MoE（Gross 等，2017）** 用 k-means 或固定分组做路由；
- **Expert Choice** 用学到的亲和度做每个专家的 top-k，既保证均衡，又保留学习能力，并且系统评估了下游微调。

## 02 | 方法：把路由矩阵转置

### 从“每行 top-k”到“每列 top-k”

输入是 X ∈ R^{n×d}，n 是 batch 里的 token 数（batch size × sequence length），d 是隐藏维。路由器权重 W_g ∈ R^{d×e}。先算 token-to-expert 的亲和度矩阵：

```text
S = softmax(X · W_g)
S ∈ R^(n×e)
```

S 的每一行是一个 token 对所有专家的概率分布。token-choice 对每一行取 top-k；expert choice 对 S 的转置取 top-k：

```text
G, I = TopK(S^T, k)
P    = Onehot(I)
G ∈ R^(e×k)
P ∈ R^(e×k×n)
```

这里 k 不是“每个 token 选几个专家”，而是“每个专家选几个 token”：

```text
k = n × c / e
```

c 是容量因子。在 expert choice 里，c 的含义是“平均每个 token 被几个专家选中”：总分配数是 e × k = n × c。c = 2 时，总共有 2n 次 token-expert 分配，和 top-2 的总计算量对齐；c = 1 时和 top-1 对齐；c = 0.5 时只有 0.5n 次分配，平均每个 token 只有半个专家。

三个输出矩阵的分工：

- **I ∈ R^{e×k}**：第 i 个专家选中的第 j 个 token 的索引；
- **G ∈ R^{e×k}**：对应的门控权重，直接取自 S；
- **P ∈ R^{e×k×n}**：I 的 one-hot 版本，用来把 token 收集到专家。

然后做 shuffle：

```text
X_in = P · X
X_in ∈ R^(e×k×d)
∀i: X_e[i] =
  GeLU(X_in[i] · W_1[i]) · W_2[i]^T
```

每个专家拿到 k 个 token，做一次标准 FFN。最后做 unshuffle，把专家输出按 P 和 G 加权求和，送回原来的 token 位置：

```text
X_out[l,d] =
  Σ P[i,j,l] · G[i,j] · X_e[i,j,d]
```

这两步都可以用 einsum 实现：一次按专家聚集 token，一次按 token 散射回输出。论文没有展开通信细节，但在分布式实现里，这两步对应 AllToAll 的 dispatch 和 combine。

### 一个 8 token、4 专家的例子

设 n = 8，e = 4，c = 2，则 k = 8 × 2 / 4 = 4。每个专家选 4 个 token，总分配 16 次，平均每个 token 2 个专家。

假设四个专家选中的 token 是：

| 专家 | 选中的 token | 数量 |
|---|---|---|
| E1 | t1, t2, t3, t4 | 4 |
| E2 | t1, t2, t5, t6 | 4 |
| E3 | t1, t3, t5, t7 | 4 |
| E4 | t2, t4, t6, t7 | 4 |

数一下每个 token 被几个专家选中：

| token | 专家数 | token | 专家数 |
|---|---|---|---|
| t1 | 3 | t5 | 2 |
| t2 | 3 | t6 | 2 |
| t3 | 2 | t7 | 2 |
| t4 | 2 | t8 | 0 |

t8 一个专家都没被选中，它的 MoE 输出是 0，只靠残差通过这一层；t1 被 3 个专家选中，它的输出是 3 个专家输出的加权和。总分配数仍然是 16，每个专家仍然是 4 个 token——**专家级完美均衡，token 级不均衡。**

这个例子说明了两件事。第一，“完美负载均衡”说的是每个专家的桶一样满，不是说每个 token 拿到的计算一样。第二，expert choice 把 token-choice 的“专家溢出、token 被丢”换成了“token 可能一个专家都没有”。前者是专家视角的浪费，后者是 token 视角的浪费；哪个更划算，取决于任务和数据。

还有一个容易被忽略的细节：**G 没有在选中专家之间重新归一化。** G[i,j] 就是 S 里对应位置的 softmax 分数。一个 token 被多个专家选中时，它的输出是这些专家输出的加权和，权重和不超过 1（因为 softmax 在所有专家上求和为 1，选中子集的和自然 ≤ 1）。如果它一个专家都没被选中，权重和就是 0。这一点和 token-choice 的“top-k 后重新 softmax”不同，读公式时要注意。

### 可选约束：capped expert choice

论文还考虑了一个正则化版本：限制每个 token 最多被 b 个专家选中。做法是解一个熵正则化的线性规划：

```text
max_A  <S^T, A> + λ H(A)
s.t.   ∀i: Σ_j A[i,j] = k
       ∀j: Σ_i A[i,j] ≤ b
       0 ≤ A[i,j] ≤ 1
```

A ∈ R^{e×n} 是“专家 i 是否选 token j”的软矩阵；H(A) 是逐元素熵；λ 是熵正则系数。论文用 Dykstra 算法在三个凸集的交集上交替投影，λ = 0.001，最多 100 次迭代。解出 A 之后，再用 top-k 得到 I。

这个版本不是主方法，主要用于消融：它回答“如果强行把每个 token 的专家数压到 2 或 3，会损失多少”。后面会看到，压到 2 会掉 0.8 分，压到 3 基本不掉。

### 架构细节

Expert Choice 的骨架和 Switch / GShard 一样：Transformer 每隔一层，把 FFN 换成 MoE 层；注意力、LayerNorm、残差不变。论文还用了几个当时已经常见的改动：

- 用 per-layer relative positional bias 替代标准位置嵌入（来自 Transformer-XL）；
- 非 MoE 的 FFN 里，把第一个线性投影和激活换成 GLU（Gated Linear Unit）+ GELU；
- 路由用 softmax，和传统 MoE 一致；
- MoE 层插入 shuffle / unshuffle 两个阶段，分别对应 Eq. 3 和 Eq. 4；
- 8B/64E 用 GSPMD 的 2D sharding，在 512 张 TPU v4 上训练。

这些改动不是 expert choice 的核心，但它们会影响和 Switch / GShard 的数字对比。读实验时要把“路由”和“架构/数据/训练配方”分开。

![token-choice 与 expert-choice](images/fig01-token-vs-expert-choice.png)

*图 1：左：token-choice，每个 token 独立选 top-k，E2 过载、E4 空闲，溢出 token 被丢；右：expert-choice，每个专家从全 batch 选 k 个 token，四个桶一样满，token 拿到的专家数不同。*

![路由矩阵与 einsum](images/fig02-routing-matrix.png)

*图 2：S 是 n×e 的 token-to-expert 分数；转置后对每个专家取 top-k，得到 I、G、P；P 把 token 聚集到专家，算完再散射回原位置。*

## 03 | 为什么有效：三本账

Expert Choice 的卖点可以拆成三本账：负载均衡、专家专业化、按 token 分配计算。三本账的含金量不一样。

### 第一本账：负载均衡，从“劝”变成“构造”

token-choice 的均衡是软约束：辅助损失通过可微的 P_i 影响路由器，但实际分配 f_i 来自 argmax，不可微；辅助损失再大，也不能保证每个专家恰好收到同样多的 token。容量是硬约束，但它是“上限”，不是“配额”：有的专家满了，有的专家还空着。

expert choice 的均衡是构造出来的：每个专家对 S^T 的一行取 top-k，恰好 k 个，不多不少。没有专家会过载，也没有专家会闲置；step latency 由 k 决定，不由“最忙的专家”决定。论文说，这正是 GShard top-2 每步慢 20% 的原因：token-choice 的 step 被最忙的专家拖住，expert choice 的每个专家工作量一样。

更重要的是，**不需要辅助损失。** 这省掉了一个超参数，也省掉了“均衡 vs 专业化”的拉扯。路由器可以专心学“哪个 token 适合哪个专家”，不用分心去满足一个全局配额。

但要注意：这只是专家级的均衡。token 级呢？一个 token 可以被 0 个专家选中，也可以被 4 个以上选中。论文的 Fig. 3 显示，在 100M/64E 模型里，多数 token 被 1–2 个专家选中，23% 被 3–4 个选中，约 3% 被 4 个以上选中。如果 23% 拿了 3–4 个、3% 拿了 4 个以上，剩下的 token 平均只有约 1.4 个专家；是否有一部分 token 拿 0 个，论文没有单独报告，也没有分析这些 token 的质量损失。这是后面“边界”里要展开的一个盲点。

### 第二本账：专家专业化，靠学到的亲和度

负载均衡本身不保证专家有用。Hash Layers 也能做到完美均衡：用 token ID 对专家数取模，每个专家拿到差不多多的 token。但论文的消融显示，Hash Layers 在 11 个任务上平均 81.3，expert choice 是 84.0，差了 2.7 分，而且 Hash Layers 的方差更大（±1.0 对 ±0.2）。这说明：**均衡只是必要条件，不是充分条件；专家必须按学到的亲和度分工，才有用。**

expert choice 的路由器仍然是一个 softmax 分类器，只是选择的方向反了。每个专家的那一列 W_g[:, i] 可以看成一个“专家查询向量”，它和所有 token 做点积，挑出最匹配的 k 个。这个视角很像注意力：token-choice 是“每个 token 对所有专家做 attention”，expert choice 是“每个专家对所有 token 做 attention”。两种都是学到的亲和度，只是谁做 query 不同。

不过，论文没有直接测量“专家到底学到了什么”。没有专家探针，没有按词性、频率、句法或语义分析路由；我们只知道路由有效，不知道它学到的分工是什么。这是这篇论文在可解释性上的空白。

### 第三本账：按 token 分配计算

这是 expert choice 最有野心的一点。token-choice 里每个 token 恰好 k 个专家；expert choice 里每个 token 的专家数是一个学出来的分布。论文的假设是：重要的、难的 token 应该拿到更多专家，简单的 token 可以少拿甚至不拿。

Fig. 3 的分布支持这个假设的“形状”：多数 token 1–2 个，少数 3–4 个，极少数 4 个以上。但论文没有把“专家数”和任何“重要性”指标关联起来——没有看专家数是否和 token 频率、loss、熵、句法角色相关。所以“重要 token 拿更多专家”目前是一个解释，不是一个被测量的结论。

容量因子 c 是控制这本账的旋钮。c = 2 时总分配 2n，和 top-2 对齐；c = 1 时总分配 n，和 top-1 对齐；c = 0.5 时总分配 0.5n，平均每个 token 只有半个专家；如果分配均匀，约一半 token 没有专家。论文的消融显示，c 从 2 降到 1，困惑度变差，但仍优于 top-1；降到 0.5，仍然优于 top-1。这个结果后面会详细拆。

![路由分布与负载](images/fig03-routing-distribution.png)

*图 3：左：expert choice 的每个专家桶恰好 k 个 token，token-choice 的专家负载参差；右：100M/64E 的 token 专家数分布，多数 1–2 个，23% 为 3–4 个，约 3% 为 4 个以上。*

## 04 | 训练效率：2× 是怎么算的

### 实验设置

预训练数据是 GLaM 用的 1.6T token 高质量语料：分类器筛过的网页，加上书籍、Wikipedia、对话、论坛和新闻。序列长度 1024，SentencePiece 词表 256K。优化器 Adafactor，β1 = 0，β2 = 0.99；前 10K 步常数学习率，之后 inverse square root 衰减。dropout 为 0，因为训练 token 数远大于数据总量。最大的 8B/64E 在 512 张 TPU v4 上训练。

最关键的一条：**不使用任何辅助负载均衡损失。** 这是 expert choice 和 Switch / GShard 在训练配方上最直接的差别。

模型规模如下（Table 1）：

| 模型 | 总参数 / 激活参数 | 结构 |
|---|---|---|
| 0.1B dense | 130M / 130M | 12 层，d=768，H=3072 |
| 0.1B/16E | 548M / 145M | 12 层，d=768，16 专家 |
| 0.1B/32E | 1.0B / 145M | 12 层，d=768，32 专家 |
| 0.1B/64E | 1.9B / 145M | 12 层，d=768，64 专家 |
| 0.1B/128E | 3.7B / 145M | 12 层，d=768，128 专家 |
| 8B dense | 8.7B / 8.7B | 32 层，d=4096，H=16384 |
| 8B/64E | 143B / 9.8B | 32 层，d=4096，64 专家 |

“0.1B”和“8B”指的是激活参数量级，不是总参数。0.1B/64E 的总参数是 1.9B，激活 145M；8B/64E 的总参数是 143B，激活 9.8B。EC 对 GShard top-2 是同模型、同激活计算；但 8B/64E 的 9.8B 比稠密 8B 的 8.7B 多约 13%，所以 EC 对稠密 8B 的“同等激活计算”是近似，不是精确相等。

### 2× 的算法

论文用 EC-CF2（容量因子 2）对齐 GShard top-2 的每 token 激活计算，跑相同的步数，比较验证困惑度。结论是：

- EC-CF2 达到 GShard top-2 同等困惑度所需步数**不到一半**；
- GShard top-2 的每步时间比 expert choice **慢 20%**，原因是负载不均，step 被最忙的专家拖住。

所以：

- **按步数**：不到 0.5×，即 >2× 加速；
- **按墙钟**：EC 步数不到 GS 的一半，每步又比 GS 快 20%，所以 EC 用时不到 GS 的 0.5 / 1.2 ≈ 0.42，墙钟加速 >2.4×。论文只声称“>2×”，墙钟数字没有单独画图，这个 2.4× 是按文中数字推算的，不是论文直接报告的。

这个 2× 的边界要说清楚：它对比的是 GShard top-2，模型是 8B/64E，容量因子 2，数据是 GLaM 1.6T，训练配方是论文自己的一套。它不是“expert choice 比所有 MoE 快 2 倍”，也不是“比稠密模型快 2 倍”。论文的贡献段说“相比 top-1 和 top-2 路由都快 2 倍以上”，但正文的定量对比主要是 GShard top-2；top-1 的对比更多是在下游任务和容量因子消融里。

![收敛速度与专家扩展](images/fig04-convergence.png)

*图 4：左：EC-CF2 达到 GShard top-2 同等困惑度的步数不到一半；右：固定专家大小，专家数从 16 增到 128，验证困惑度持续下降，expert choice 在各规模上优于 top-2。*

### 专家数扩展

论文固定每个专家的大小（100M 级），把专家数从 16 加到 128。两种方法（EC 和 GShard top-2）都随专家数增加而改善困惑度，但 expert choice 在每个规模上都更好。这说明“更多专家 = 更多容量”这条轴对 expert choice 仍然成立，而且它的路由没有因为专家变多而失效。

这里要注意：专家数增加时，总参数线性增长，但每 token 激活参数基本不变；增加的是容量，不是每 token 计算。这个结论和 Switch 的“专家数是独立扩展轴”一致，但 expert choice 用的是“每专家固定桶大小”，不是“每 token 固定 k”。

### 容量因子消融

论文把 c 从 2 降到 1，再降到 0.5，和 Switch top-1 比困惑度：

- c = 2：最好，和 GShard top-2 同计算；
- c = 1：困惑度变差，但仍优于 top-1；总计算和 top-1 对齐；
- c = 0.5：继续变差，但仍优于 top-1；总计算只有 top-1 的一半。

c = 0.5 这个结果很反直觉：总分配数是 0.5n，平均每个 token 只有半个专家；如果分配均匀，约一半 token 没有专家，只靠残差；但它仍然比“每个 token 都走一个专家”的 top-1 好。一个合理的解释是两点：负载均衡让每个专家都训练得更充分；重要的 token 可以拿到多个专家，弥补了被跳过的 token。这个解释合理，但论文没有做更细的归因（比如把“跳过 token”和“多专家 token”分开测）。

### 和稠密模型比

论文还比较了 expert choice 和稠密模型在预训练上的困惑度与收敛时间。结论是 expert choice 在 100M 和 8B 两个规模上都更好；在 100M 规模上，稀疏门控的收益更明显。这个结果不意外：小模型里，专家带来的容量增益相对更大；大模型里，稠密模型的容量已经很大，稀疏的边际收益变小。

但“更好”不等于“同等计算下更好”。8B/64E 的激活参数是 9.8B，稠密 8B 是 8.7B；总参数更是 143B 对 8.7B。预训练困惑度的比较是在“激活计算近似对齐”下做的，但总显存、总通信、总参数都不对等。这是所有 MoE 论文的共同口径问题，读数字时要记住。

## 05 | 下游：11 个任务

预训练困惑度只是上游指标。论文在 GLUE 和 SuperGLUE 里选了 11 个任务做微调：BoolQ、CB、CoLA、MNLI、MRPC、QNLI、QQP、RTE、SST2、WiC、WNLI。比较三个方法：Switch top-1（ST）、GShard top-2（GS）、expert choice 容量因子 2（EC-CF2）。

### 四个规模的平均分

| 规模 | ST top-1 / GS top-2 | EC-CF2 |
|---|---|---|
| 100M/128E | 81.0 / 81.3 | 82.6 |
| 100M/64E | 78.4 / 82.2 | 84.0 |
| 100M/32E | 80.6 / 83.5 | 85.0 |
| 8B/64E | 88.9 / 90.3 | 92.6 |

三个观察：

1. **EC 在所有四个规模上都赢。** 对 GS top-2 的增益是 1.3–2.3 分；对 ST top-1 的增益是 1.6–5.6 分。8B/64E 上，EC 比 GS 高 2.3，比 ST 高 3.7。
2. **100M/32E 是 EC 和 GS 的最好规模，不是 64E 或 128E。** 32E 的总容量比 64E/128E 小，但下游平均分更高（EC 85.0 对 84.0 对 82.6）。论文明确说：**好的预训练困惑度不一定转化为更好的下游表现。** 这是一个很重要的反例，提醒我们不要用上游曲线直接预测下游。
3. **ST top-1 在 100M/64E 上明显掉队（78.4）。** 论文说 100M/128E 更适合 ST top-1，100M/32E 更适合 GS top-2 和 EC。也就是说，每种路由都有自己的“最佳专家数”，不能用一个固定的规模比较所有方法。

### 8B/64E 对稠密 8B

| 任务 | Dense 8B | EC-CF2 8B/64E |
|---|---|---|
| BoolQ | 88.2 | 89.2 |
| CB | 100 | 100 |
| CoLA | 86.4 | 89.1 |
| MNLI | 91.3 | 91.1 |
| MRPC | 86.7 | 90.6 |
| QNLI | 94.7 | 95.0 |
| QQP | 91.2 | 93.8 |
| RTE | 92.2 | 95.2 |
| SST2 | 97.2 | 97.7 |
| WiC | 75.6 | 83.8 |
| WNLI | 78.1 | 92.8 |
| 平均 | 89.2 | 92.6 |

EC 在 11 个任务里赢了 9 个，CB 打平（都是 100），MNLI 略低（91.1 对 91.3）。平均 +3.4。WiC（+8.2）和 WNLI（+14.7）的增益最大，这两个任务样本少、难度高，稀疏专家的容量优势可能更明显；但也要注意，WNLI 的训练集只有几百条，方差很大，单次微调的数字不宜过度解读。

论文的摘要和贡献段还有一个说法：**8B/64E 在 11 个任务里赢了 T5 11B 稠密模型 7 个。** 这个说法在正文里没有对应的逐任务表格；正文的稠密对照是 Dense 8B（Table 3），不是 T5 11B。8B/64E 的激活参数 9.8B，比 T5 11B 少约 11%，所以“更小的激活成本赢 7/11”在方向上成立，但具体数字没有在正文展开。引用时最好把它当成“论文声称”，而不是“论文完整报告”。

### 微调配方不同

还有一个容易忽略的混淆：稠密 8B 和 MoE 8B/64E 的微调配方不一样。

- 稠密 8B：常数学习率 1e-4，dropout 0.1，**冻结注意力和 FFN**，只训练 embedding 和 LayerNorm；
- MoE 8B/64E：从预训练学习率继续，用平方根衰减，**不冻结任何参数**；
- 100M 模型：常数学习率 1e-4，不用 dropout。

论文说每个设置都是各自最优的，所以这是“最佳稠密配方 vs 最佳 MoE 配方”的比较，不是严格控制变量的架构消融。+3.4 的平均分里，有多少来自路由、多少来自微调配方，论文没有拆开。这是读下游结果时要注意的一个口径。

另外，主表 Table 2 是单次微调，dev split，没有误差棒；只有 100M/64E 的消融（Table 4 / 附录 B）做了 3 次独立微调并报告标准差。100M 规模上 1–2 分的差距，可能落在 run-to-run 方差里；8B 规模的 +2.3 / +3.4 更大，但也只有一个种子。论文没有给主结果的标准差，这是证据强度上的一个缺口。

![下游任务平均分](images/fig05-downstream.png)

*图 5：四个规模上 11 个任务的平均分；EC-CF2 在每个规模上都高于 Switch top-1 和 GShard top-2；100M/32E 是 EC 和 GS 的最佳规模，说明上游困惑度和下游表现不总是同步。*

## 06 | 异构性：变量专家到底值多少

Expert Choice 的名字里，“heterogeneous”是一个关键词：每个 token 可以拿不同数量的专家。这个设计到底贡献了多少？论文用三个消融回答。

### 路由分布

在 100M/64E 模型上统计 token 被几个专家选中：

- 多数 token：1–2 个专家；
- 23%：3–4 个专家；
- 约 3%：4 个以上专家。

平均是 c = 2。这个分布说明路由器确实在“按 token 分配计算”，而不是所有 token 都拿 2 个。论文的假设是：重要的 token 拿到更多专家，简单的 token 拿到更少。但如前面所说，论文没有把“专家数”和“重要性”做相关分析，所以这仍然是一个解释性结论。

### Capped EC：把变量专家压成固定上限

论文用 3.3 节的熵正则化线性规划，把每个 token 的专家数上限压到 2 或 3，再和原始 EC-CF2 比：

| 方法 | 最大专家数 | 11 任务平均 |
|---|---|---|
| GShard top-2 | 2 | 83.0 ± 0.3 |
| EC-CAP2 | 2 | 83.2 ± 0.4 |
| EC-CAP3 | 3 | 84.0 ± 0.4 |
| EC-CF2 | 无上限 | 84.0 ± 0.2 |
| Hash Layers | 无 | 81.3 ± 1.0 |

读法：

- **压到 2：掉 0.8 分**（84.0 → 83.2）。说明“让一部分 token 拿 3 个以上专家”确实有用，但作用有限；
- **压到 3：基本不掉**（84.0 → 84.0）。因为只有约 3% 的 token 拿 4 个以上，压到 3 影响的人很少；
- **Hash Layers：81.3**。完美均衡但不学习亲和度，比 EC 低 2.7 分，方差也更大。说明均衡本身不是全部，学到的亲和度才是主要贡献。

这个消融对“异构性”的贡献做了一个诚实的量化：**变量专家有价值，但价值不大。** 主要的增益来自“负载均衡 + 学到的亲和度”，而不是“每个 token 拿不同数量的专家”。如果只记一个结论：expert choice 首先是一个更好的均衡路由，其次才是一个异构计算方案。

### 0 专家 token 的盲点

在 c = 2 时，总分配数是 2n。如果 23% 的 token 拿 3–4 个、3% 拿 4 个以上，剩下的 token 平均只有约 1.4 个专家；是否有一部分 token 拿 0 个，取决于学到的分配，论文没有报告。论文的 Fig. 3 画了 0 这一档，但没有报告具体比例，也没有分析这些 token 的质量影响。

在 c = 0.5 时，这个问题更极端：总分配数 0.5n，平均每个 token 只有半个专家；如果分配均匀，约一半 token 没有专家。论文只报告了“c = 0.5 仍优于 top-1”的困惑度，没有拆开“被跳过的 token”和“拿多个专家的 token”各自的贡献。这是一个重要的未解问题：**expert choice 的收益，有多少来自“给重要 token 更多计算”，有多少来自“给不重要 token 更少计算”？** 论文的消融只回答了前者的一部分（capped EC），没有回答后者。

## 07 | 系统与实现：einsum、GSPMD、显存

Expert Choice 的实现可以拆成三步：

1. **算 S 和 top-k**：S = softmax(X W_g)，对 S^T 的每一行取 top-k。这个 top-k 是在整个 batch 的 token 维上做的，不是每个 token 独立做；
2. **shuffle**：用 P 把 token 聚集到专家，得到 X_in ∈ R^{e×k×d}；每个专家处理 k 个 token；
3. **unshuffle**：专家输出 X_e 用 P 和 G 加权散射回 X_out ∈ R^{n×d}。

论文说这两步可以用 einsum 高效实现。在分布式环境里，P 是一个全局选择矩阵：一个 token 可能被送到任意专家所在的设备，所以 shuffle / unshuffle 通常需要 AllToAll。论文用 GSPMD 的 2D sharding 把 8B/64E 放到 512 张 TPU v4 上，但没有给出 AllToAll 的通信量、step 时间分解或扩展效率。这是系统层面证据的一个空白。

和 token-choice 比，expert choice 的通信模式有相似之处：两者都需要 dispatch / combine。区别在于分配的来源：token-choice 是每个 token 本地选专家，expert choice 是每个专家在全局 token 上选 top-k。后者需要一次全局的排序或归约，才能让每个专家知道自己要哪些 token；前者只需要本地 top-k，再按容量截断。这个差别在单机上是常数，在跨设备上可能变成同步和通信的额外开销。论文没有量化这一点。

显存方面，expert choice 没有改变 MoE 的基本账：总参数随专家数线性增长，每 token 激活参数基本不变。8B/64E 的总参数是 143B，论文用 512 张 TPU v4 训练；稠密 8B 的总参数是 8.7B。论文在 Limitations 里明确说：**稀疏激活省的是动态功耗，不省静态/预留功耗。** 专家越多，需要预留的硬件越多；设备闲置时，预留的功耗不会自动消失。这是 MoE 部署的长期问题，expert choice 没有解决。

推理方面，论文没有做延迟、吞吐或服务实验。相反，Limitations 直接指出了两个部署难题：

- **自回归生成**：当前实现用“过去和未来”的 token 做 top-k，不是因果的；不能直接用在 decoder-only 的逐 token 生成上。一个可能的解法是把同一序列的 token 分到不同组，每组单独做 expert choice；论文没有实验；
- **小 batch 服务**：batch 很小时，全局 top-k 的统计不稳定；可以用全局 top-k 加上每个专家/ token 的选择次数上限，但论文没有评估。

这两条决定了 expert choice 更像一个“预训练/编码器”方案，而不是“decoder 推理”方案。

## 08 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **2× 是特定设置下的步数加速。** 它对比 GShard top-2，模型 8B/64E，容量因子 2，数据 GLaM 1.6T；不是所有规模、所有基线都快 2 倍。墙钟数字没有单独画图，按 20% 步时差推算的 >2.4× 是本文的推导，不是论文的直接报告。
2. **“完美负载均衡”是专家级，不是 token 级。** 每个专家恰好 k 个 token；token 可以 0 个，也可以很多个。论文没有报告 0 专家 token 的比例和质量影响；c = 0.5 时这个问题最明显。
3. **路由是 batch 依赖的。** 同一个 token 的专家分配取决于同 batch 的其他 token；换一个 batch，分配可能变。推理时 batch 组成会改变结果；论文的 Limitations 承认这一点，但没有量化。
4. **自回归生成不直接适用。** top-k 用了未来 token，破坏因果性；论文提出按序列分组、组内做 expert choice 的思路，但没有实验。小 batch 服务也没有评估。
5. **没有辅助损失，不等于没有稳定性问题。** 论文没有报告 router z-loss、选择性精度、bfloat16 下的稳定性；它只证明了“去掉负载均衡损失”这一项可行。稀疏路由的其他不稳定来源（softmax 数值、专家初始化、学习率）没有被系统分析。
6. **对比不是纯路由消融。** ST / GS / EC 的对比在同一代码和数据（GLaM 1.6T）下完成，路由是主要变量；但架构改动（每隔一层 MoE、per-layer relative bias、GLU）与原始 Switch / GShard 论文不同，稠密 8B 的微调配方也不同。跨论文比较时，不能把这里的 ST / GS 数字直接当成原论文的数字。
7. **7/11 对 T5 11B 是摘要/贡献段的说法，正文没有逐任务表。** 正文的稠密对照是 Dense 8B（Table 3），+3.4；T5 11B 的 7/11 没有在正文展开。引用时要注意证据等级。
8. **8B/64E 不是精确的 8B 激活。** 它的激活参数是 9.8B，稠密 8B 是 8.7B，多约 13%。+3.4 的平均分里，有多少来自路由、多少来自更多的激活参数，没有拆开。
9. **微调配方不同。** 稠密 8B 冻结注意力和 FFN、常数学习率；MoE 8B 继续预训练学习率、平方根衰减、不冻结。这是“最佳配方 vs 最佳配方”，不是控制变量的架构消融。
10. **主结果是单次微调、dev split、无误差棒。** 只有 100M/64E 的消融做了 3 次并报告标准差；100M 规模上 1–2 分的差异可能落在方差里，8B 规模也只有一个种子。
11. **变量专家的增益有限。** 压到 2 个专家掉 0.8 分，压到 3 个基本不掉；只有约 3% 的 token 拿 4 个以上。异构性是真实存在的，但它不是主要增益来源；主要增益来自均衡 + 学到的亲和度。
12. **专家专业化没有被直接测量。** 没有专家探针，没有按词性、频率、句法、语义分析路由；“重要 token 拿更多专家”是解释，不是测量。
13. **显存和静态功耗没有解决。** 8B/64E 总参数 143B，论文用 512 张 TPU v4 训练；稀疏激活省动态功耗，不省预留功耗。论文在 Limitations 里承认，但没有给部署方案。
14. **没有推理/服务实验。** 没有延迟、吞吐、batch 敏感性、量化或蒸馏；部署层面的证据为零。
15. **数据和模态有限。** 预训练是 GLaM 英文高质量语料（未公开），下游是 11 个英文 NLU 任务；没有多语言、生成、视觉或语音。expert choice 在生成任务上的行为没有被测试。
16. **没有和 Base Layers 做实证对比。** 论文在相关工作里引用了 Base Layers 的线性分配，但没有把它放进实验；最接近的 capped EC 是熵正则化 LP，不是 Base Layers 的分配算法。谁更好、贵多少，论文没有回答。
17. **容量因子的语义和 token-choice 不同。** 在 token-choice 里，c 是每个专家的缓冲倍数；在 expert choice 里，c 是平均每个 token 的专家数。两者都写成 k = n·c/e，但“同 c”不代表“同 per-token 计算分布”：expert choice 的 per-token 计算是变动的，只有总量对齐。
18. **路由权重的归一化没有被分析。** G 是原始 softmax 分数，没有在选中专家之间重新归一化；一个 token 被选中的那些专家的权重和 ≤ 1，0 专家时等于 0。论文没有讨论这种缩放对训练动态的影响。

## 09 | 影响：expert choice 之后

Expert Choice 的长期价值，不是“又一个 SOTA”，而是它给出了一个干净的反例：**负载均衡可以是构造约束，不必是损失项。** 在它之前，MoE 的默认配方是“top-k + 容量 + 辅助损失”；在它之后，至少多了一条“专家挑 token”的路可以比较。

它和几条相关路线的关系：

| 路线 | 均衡方式与限制 |
|---|---|
| Hash Layers | 哈希，天然均衡；不学习亲和度；专家分工靠哈希，质量差 |
| Base Layers | 线性分配，每专家等量；学习亲和度；需要解分配问题，成本高 |
| Expert Choice | 每专家 top-k，构造均衡；学习亲和度；batch 依赖，非因果 |
| Switch / GShard | 辅助损失 + 容量，软均衡；学习亲和度；负载不均，可能丢 token |
| DeepSeek-V3 | aux-loss-free 偏置调整；学习亲和度；仍是 token-choice，需要因果路由 |

几条具体的继承关系：

- **Base Layers** 把路由写成“带均衡约束的分配问题”；expert choice 可以看成它的一个贪心近似：不求解全局最优分配，而是每个专家独立取 top-k。capped EC 的熵正则化 LP 则更接近“可微的分配”，但只用于消融。
- **Hash Layers** 证明了“均衡本身不够”；expert choice 用学到的亲和度补上了这一块，同时保留了构造均衡。
- **Switch / GShard** 的辅助损失路线仍然是主流。DeepSeek-V3 的 aux-loss-free 偏置调整，目标也是“去掉辅助损失对主损失的干扰”，但机制不同：它保持 token-choice，用专家偏置来均衡；expert choice 则把选择权交给专家。两者是同一问题的两种解法。
- **自回归 LLM 的主流仍然是 token-choice。** GLaM、ST-MoE、DeepSeekMoE、Mixtral、DeepSeek-V3 都没有换成 expert choice。原因很实际：decoder 推理需要因果、逐 token 的路由；expert choice 的全局 top-k 需要看整个 batch，和 KV cache、连续批处理、小 batch 服务都不太兼容。expert choice 更自然的场景是编码器、prefix-LM、或者大批量预训练。
- **“路由即分配”的思路**在后续的 MoE 研究中反复出现：optimal transport、Sinkhorn、线性分配、强化学习路由，都可以看成“在 token 和专家之间做匹配”。Expert Choice 是这条线上最简单、最可复现的一个点。

如果只记一件事：**Expert Choice 把 MoE 的负载均衡从“损失函数里的软约束”变成了“路由结构里的硬约束”，并证明了这个交换在预训练和 NLU 微调上是划算的。** 它没有解决自回归推理，也没有解决显存和静态功耗；但它把“谁选谁”这个设计空间打开了一格。

![路由路线与影响](images/fig06-lineage.png)

*图 6：两条路由路线：token-choice（Switch / GShard / GLaM / DeepSeek）和 expert-choice（Expert Choice / Base Layers / Hash Layers）。前者适合因果推理，后者把均衡写进结构；expert choice 的“路由即分配”思路在后续 MoE 研究里以不同形式延续。*

## 10 | 三句话结论

1. **结构**：把 token-to-expert 矩阵转置，让每个专家对全 batch token 做 top-k；k = n·c/e，每个专家恰好 k 个 token，负载均衡由构造保证，token 拿到可变数量的专家，不需要辅助损失。
2. **证据**：在相同每 token 激活计算下，8B/64E 的 EC-CF2 达到 GShard top-2 同等困惑度的步数不到一半；11 个 GLUE / SuperGLUE 任务平均 92.6，对 GShard top-2 是 +2.3，对 Switch top-1 是 +3.7，对稠密 8B 是 +3.4；专家数从 16 到 128 持续改善困惑度。
3. **边界**：均衡是专家级不是 token 级，路由是 batch 依赖且非因果，变量专家的增益有限（压到 2 个掉 0.8 分），主结果是单次微调，7/11 对 T5 11B 没有正文表格。Expert Choice 是一个干净的存在性证明，不是自回归 MoE 的通用替代品。

## 参考文献

1. Zhou, Y., Lei, T., Liu, H., Du, N., Huang, Y., Zhao, V., Dai, A., Chen, Z., Le, Q., and Laudon, J. 2022. Mixture-of-Experts with Expert Choice Routing. NeurIPS 2022. arXiv:2202.09368.
2. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
3. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2021. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR. arXiv:2006.16668.
4. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–40. arXiv:2101.03961.
5. Lewis, M., Bhosale, S., Dettmers, T., Goyal, N., and Zettlemoyer, L. 2021. Base Layers: Simplifying Training of Large, Sparse Models. ICML. arXiv:2103.16716.
6. Roller, S., Sukhbaatar, S., Szlam, A., and Weston, J. 2021. Hash Layers for Large Sparse Models. NeurIPS. arXiv:2106.04426.
7. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
8. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
9. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
10. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
11. Jiang, A. Q., Sablayrolles, A., Roux, A., Mensch, A., Bamford, C., Chaplot, D. S., de las Casas, D., Hanna, E. B., El Sayed, W., et al. 2024. Mixtral of Experts. arXiv:2401.04088.
12. Gross, S., Ranzato, M., and Szlam, A. 2017. Hard Mixtures of Experts for Large Scale Weakly Supervised Vision. CVPR.
13. Dua, D., Bhosale, S., Goswami, V., Cross, J., Lewis, M., and Fan, A. 2021. Tricks for Training Sparse Translation Models. arXiv:2110.11207.
14. Dykstra, R. L. 1985. An Iterative Procedure for Obtaining I-Projections onto the Intersection of Convex Sets. The Annals of Probability, 975–984.
15. Xu, Y., Lee, H., Chen, D., Hechtman, B., Huang, Y., Joshi, R., Krikun, M., Lepikhin, D., Ly, A., Maggioni, M., et al. 2021. GSPMD: General and Scalable Parallelization for ML Computation Graphs. arXiv:2105.04663.
16. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. 2017. Attention Is All You Need. NeurIPS. arXiv:1706.03762.
17. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. 2020. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21:1–67. arXiv:1910.10683.
18. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
