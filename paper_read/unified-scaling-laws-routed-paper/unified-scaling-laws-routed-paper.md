# Unified Scaling Laws 论文精读：把路由模型的 loss 写成 N、E 与 (F, B)

> 逐节拆解 Clark、de las Casas、Guy、Mensch 等《Unified Scaling Laws for Routed Language Models》（arXiv:2202.01169v2，2022 年 2 月；ICML 2022）
>
> 适合读者：知道 MoE 里的“专家数 E”“激活参数 N”“总参数 P”，但想知道它们怎样进入 scaling law、为什么路由收益会随模型变大而递减、有效参数 N̄ 与 N_cutoff 怎么算、S-BASE / RL-R / HASH 三种路由到底差在哪的人

2022 年 2 月 9 日，DeepMind 的 Aidan Clark、Diego de las Casas、Aurelia Guy、Arthur Mensch 等把《Unified Scaling Laws for Routed Language Models》更新到 arXiv v2；同年发表在 ICML。它要回答的问题很直接：Kaplan 等 2020 年的 scaling law 只写了稠密模型参数 N 与 loss 的关系，而路由网络（Routing Network）同时有两条轴——基础模型规模 N 和专家数 E。能不能把 loss 也写成这两个变量的函数？

答案不是“MoE 又赢了”，而是一套可拟合、可改写、可比较的公式。论文训练了 168 个模型，覆盖 S-BASE、RL-R、HASH 三种路由技术，基础规模 15M 到 1.3B，专家数 2 到 512，最大到约 200B 总参数，所有模型统一训练 130B token。然后依次做了四件事：

1. 在 (N, E) 上拟合 L(N, E)，从可分离幂律走到双线性，再加强有界饱和；
2. 把变量换成 (F, B)——每 token 前向计算 F 与参数利用率 B——让不同的 K 和路由频率 R 落到几乎同一条曲线上；
3. 定义一个“有效参数 N̄”，把所有稠密与路由模型折叠到同一条幂律；
4. 比较三种路由技术，并给出实践建议（K = 1、E ∈ {64, 128}、路由频率 0.5 ≤ R ≤ 1 等）。

这篇精读的主线是：**它怎样把路由模型的 loss 变成一个可计算的公式，公式里每个系数在说什么，以及这些公式在什么范围内可信、哪些地方只是外推。**

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Unified Scaling Laws for Routed Language Models |
| 作者与机构 | Aidan Clark*、Diego de las Casas*、Aurelia Guy*、Arthur Mensch* 等；DeepMind、Google Research |
| 发表 | arXiv:2202.01169v2，2022 年 2 月 9 日；ICML 2022 |
| 问题 | 路由网络有 N（稠密/激活规模）与 E（专家数）两条缩放轴，稠密 scaling law 无法描述 |
| 方法 | 168 个模型；S-BASE / RL-R / HASH 三种路由；N 15M–1.3B、E 2–512；130B token；拟合 L(N,E) 并改写为 L(F,B) |
| 结论 | 双线性 log-loss + 饱和变换；有效参数 EPC 统一稠密与路由；S-BASE 缩放最好；给出 K/R/E 建议 |
| 关键词 | 路由网络、MoE、scaling law、有效参数、Sinkhorn、REINFORCE、专家并行 |

把论文压成一句话：

**把路由模型的验证 loss 写成 log N 与饱和后的 log Ê 的双线性函数；再用前向计算 F 与参数利用率 B 统一不同 K/R；最后折叠成有效参数 N̄，让稠密与路由模型共享同一条幂律。**

三个关键数字：

- **168 / 130B**：3 种技术 × 6 个稠密规模 × 9 个专家数 + 6 个稠密基线 = 168 个模型；所有模型训练 130B token；
- **0.078 / 3.568e13**：本文稠密拟合的 α_N 与 N_c；Kaplan 等 2020 是 0.076 与 8.8e13；
- **937B / 85B / 83B**：S-BASE、RL-R、HASH 的 N_cutoff，即按拟合公式路由不再带来收益的基础模型规模（外推值）。

先提醒五个口径：

- **N 不是总参数。** N 是“每个 token 实际交互的稠密模型规模”（类似激活参数），P 才是总参数；路由模型里 P ≈ N·E（比例取决于路由结构），F ≈ 2N 是每 token 前向计算。
- **168 个模型的算式对应 6 个规模，但 Table 4 列了 7 个。** 3×6×9+6 = 168，Fig. 2 也画了 6 个规模；Table 4 多出的 870M 主要出现在 K/R 补充实验和 Fig. 19 里。
- **“converged”是宽松说法。** 所有模型只训练到 130B token，论文附录 F 自己承认连 15M 都远未收敛；这些 scaling law 是“130B token 预算下”的规律，不是渐近收敛值。
- **N_cutoff 是外推。** 训练只覆盖 N ≤ 1.3B（另有不同设置的 7B RL-R 补充实验）；论文自己说 b 只差 0.01，N_cutoff 就会移动几个数量级。
- **“S-BASE 最好”是在三种技术内部比较。** 主扫描里没有把 vanilla Switch / GShard 单独列为方法；S-BASE 也仍然使用平衡损失和容量 C = 2 的 token 丢弃。

## 01 | 问题：为什么稠密 scaling law 不够用

Kaplan 等 2020 年的稠密 scaling law 把收敛后的验证 loss 写成参数 N 的幂律：

```text
log L(N) = a log N + d
即 L(N) = (Nc / N)^αN
```

论文先用自家稠密模型重新拟合了一遍：α_N = 0.078，N_c = 3.568e13；Kaplan 等是 α_N = 0.076，N_c = 8.8e13。α_N 非常接近，N_c 的差异来自数据集、词表、分词器和模型结构的不同。这个重拟合既是 sanity check，也为后面把路由模型映射回稠密模型提供了参照。

路由网络则不一样。对一个层 f_θ，创建 E 份参数 θ_1, …, θ_E，每一份叫一个专家；再引入路由器 ρ(x) 决定用哪个专家。K = 1 时，`h(x) = f_{ρ(x)}(x)`。K 路路由时，输出是选中的 K 个专家之和。本文把路由应用到 decoder-only Transformer 上，默认每隔一层替换一个 FFN（路由频率 R = 0.5），所有路由层使用相同的 E，默认 K = 1。这和 GShard、Switch 的做法一致。

于是路由网络有两条独立的缩放轴：

- **N（dense model size）**：单个输入实际交互的参数数量，决定每 token 的计算和基础模型规模；
- **E（expert count）**：每层专家数量，提高总参数 P ≈ N·E，但不显著增加每 token 计算 F ≈ 2N。

对稠密模型，P = N，参数与计算绑定；对路由模型，P 和 F 分开。正因为如此，只写 L(N) 不够：两个总参数相同的模型，可能是 N 大 E 小，也可能是 N 小 E 大，loss 完全不同。必须写 L(N, E)。

先把记号统一（全文都会用）：

| 符号 | 含义 |
|---|---|
| N | 稠密模型规模 / 每 token 交互参数（dense model size） |
| E | 每层专家数量（expert count） |
| P | 总参数；稠密 P = N，路由 P ≈ N·E |
| F | 每 token 前向计算，单位 TeraFLOPs；近似 F ≈ 2N |
| B | 参数利用率 P / F |
| K | 每个 token 选中的专家数（默认 1） |
| R | 路由频率：被替换为路由层的比例（默认 0.5） |
| Ê | E 的饱和变换 |
| N̄ | 有效参数（EPC）：与路由模型 loss 相同的稠密模型规模 |
| N_cutoff | 路由不再带来收益的基础模型规模阈值 |

![N 与 E 两条轴](images/fig01-two-axes.png)

*图 1：左上是稠密模型，P = N、F ≈ 2N；右上是路由模型，每个 token 只走一个专家，P ≈ N·E 而 F 仍约为 2N。下方是 168 个模型的扫描设计与统一的 130B token 训练预算。*

## 02 | 三种路由技术：S-BASE、RL-R、HASH

路由器输出是离散选择，不可微，这正是路由训练的核心难点。论文选了三条路线，代表“用加权近似”“用强化学习”“完全不用学习”三类思路。

### S-BASE：SMOE + Sinkhorn 重分配

SMOE（Shazeer 等 2017）用线性路由器给出 logits，取 top-k 专家的 softmax 概率作为门控权重：

```text
g(x) = softmax(W x + b)
h(x) = Σ_{i∈topk} g_i(x) f_i(x)
```

这样梯度能回传到 W 和 b，但门控只改变专家输出的幅度，并不直接优化“选哪个专家”。大多数 SMOE（含 Switch）依赖辅助负载均衡损失；BASE 进一步用 Hungarian 匹配对路由结果后处理，保证各专家被均匀选择。

本文的 S-BASE 把 Hungarian 换成 Sinkhorn 正则化最优传输。把输入批量折叠成 T 个 token，路由器输出 T×E 的 logits；Sinkhorn 求解带双约束的熵正则最优传输问题：每个 token 对专家的选择概率和为 1，每个专家收到的总份额相等（约 T/E）。算法交替更新行、列缩放，直到约束违反度低于 etol = 1e-2；然后对每个 token 取 argmax，选出一个专家。

几个实现细节：

- 复杂度 O(T·E)，对比 BASE 拍卖算法的 O((T·E)^{3/2})，更适合 TPU/GPU 批量计算；
- 在每台设备上做 Sinkhorn，并加入 token 随机打乱（shuffling）；作者说打乱对大模型稳定性是必要的；
- S-BASE 仍保留平衡损失 + 容量因子 C = 2，超容量 token 会被丢弃；
- 端到端相对 Switch 的开销约 1%–3%，论文认为换来的路由收益远大于开销；
- 对平衡损失的权重不敏感（1e-3 到 1 都较稳），这是相对 Switch 的一个优势。

### RL-R：用策略梯度训练路由器

RL-R 把每个路由器看作一个策略：观测是传给路由器的激活，动作是每层选哪个专家。前向结束后，模型给正确 token 的概率作为奖励（最大化它等价于最小化 NLL）。目标函数是语言模型损失加上 REINFORCE 策略梯度项与平衡损失（`L = LM_loss + policy_gradient_loss + balance_loss`）。

论文用的是 REINFORCE + 可学习基线（RLR-B），再加策略熵正则化鼓励策略集中；还比较了两个变体：

- **RLR-G**：贪心选 top-k，不加辅助损失；
- **RLR-S**：用 nucleus sampling（top-p = 0.9）从截断分布采样，减少低概率探索；
- **RLR-B**：学习一个基线（单隐层，宽度 d_model/8，Huber 损失）并加策略熵权重 -5e-4；实验里最稳、随 E 和 N 扩展最好，所以主文的 RL-R 指它。

论文也承认一个理论问题：最优专家选择依赖于网络其余部分的参数，所以严格来说这不是一个 Markov 决策过程；已有工作观察到这不影响实际效果。RL-R 的梯度方差大、对超参数（尤其平衡权重）敏感，鲁棒性和可扩展性不如 S-BASE。论文说这是首次在大型 Transformer 语言模型上系统实验 RL 路由。

### HASH：token ID 取模

HASH 最简单：用 SentencePiece 给 token 分配的整数 ID，直接取模专家数 E（`expert_id = token_id mod E`）。没有路由器参数，也不需要联合训练 ρ 和 θ。由于 SentencePiece 的 token 索引大致按频率排序，这个取模方案比随机分配略均衡，但仍然是静态的：同一个 token 永远进同一个专家，不随上下文变化。Figure 9 显示 E 增大时碎片化/不均衡变严重（modulo 和 random 的溢出率上升，balanced greedy 只在中段 E=64 有帮助）。

![三种路由训练技术](images/fig02-three-techniques.png)

*图 2：S-BASE 用线性路由器 + Sinkhorn 最优传输 + argmax；RL-R 把路由器当策略，用 REINFORCE 与学习基线训练；HASH 用 token ID 对 E 取模，不学习路由器。*

三种技术的关键区别可以压成一张表：

| 技术 | 路由信号 | 拟合特征（Table 3） |
|---|---|---|
| S-BASE | 学习的线性路由器 + Sinkhorn 重分配 | E_start = 1.847，E_max = 314.5，c = 0.009 |
| RL-R | 策略梯度（REINFORCE + 基线） | E_start = 1.880，E_max = 470.0，c = 0.012 |
| HASH | token ID mod E，无参数 | E_start = 4.175，E_max = 477.7，c = 0.012 |

注意 c 和 E_start/E_max 的含义后面会展开：S-BASE 的 c 最小，说明它在模型变大时衰减最慢；HASH 的 E_start 最大，说明小 E 端初始开销大；RL-R 和 HASH 的 E_max 更大，说明它们更晚饱和，但这并不等于整体更好。

## 03 | 实验设置：168 个模型与固定 130B token

模型是 decoder-only Transformer，相对位置编码（Transformer-XL 风格），SentencePiece 词表 32,000（带 byte-level backoff），FFW 宽度固定为 d_model 的 4 倍，KV 维度与 key/value 维度一致。参数用 bfloat16 存储，优化器统计用 float32；注意力与路由器的 softmax 显式上转为 float32 以保稳定。优化器 AdamW，ZeRO Stage 1 切分优化器状态，TPU + JAX，结合数据并行、专家并行和分片并行。

Table 4 的 7 个模型规模：

| 名称 | 配置（d_model / 层数 / 头数 / KV） | 实际参数 |
|---|---|---|
| 15M | 512 / 6 / 8 / 32 | 16,527,360 |
| 25M | 512 / 8 / 8 / 64 | 27,279,360 |
| 55M | 640 / 10 / 12 / 64 | 57,369,600 |
| 130M | 896 / 12 / 16 / 64 | 132,163,584 |
| 370M | 1536 / 12 / 12 / 128 | 368,123,904 |
| 870M | 2048 / 16 / 16 / 128 | 872,546,304 |
| 1.3B | 2048 / 24 / 16 / 128 | 1,308,819,456 |

训练设置对所有规模相同：序列长度 2048，batch 256，训练 250,000 步，即 130B token，与 N 无关。学习率预热 1500 步到 2e-4，然后余弦衰减到 2e-5。训练时容量因子 C = 2（超过容量的 token 随机丢弃，跳过该 Transformer 块，靠残差连接兜底）；评估时不做容量限制，所有 token 都路由到目标专家。专家并行通常每设备放 4–8 个本地专家（论文说“一专家一设备”是特定基础设施的实现细节，不是普适规则）。

主扫描的规模集合：N ∈ {15M, 25M, 55M, 130M, 370M, 1.3B}（Fig. 2 展示的 6 个），E ∈ {2, 4, 8, 16, 32, 64, 128, 256, 512}。三种技术 × 6 个规模 × 9 个专家数 = 162，再加 6 个稠密基线（E = 1）就是摘要中的 168 个模型。Table 4 多列了一个 870M，它出现在后面的 K/R 变体实验（N ∈ {15M, 370M, 870M}）和 Fig. 19 里。

关于可重复性：作者没有给所有模型跑多 seed。他们只在 130M、100k 步的设置上跑了 3 个 seed（覆盖 8 和 256 专家与稠密基线），发现 100k 步后不同 seed 的 loss 差异不超过 0.01；Kaplan 等 2020 提到约 0.02 的误差范围作为参照。

## 04 | 缩放律：从可分离到双线性，再到有界饱和

这是论文最核心的一节。作者按“先最简单猜测，再逐项加复杂性”的顺序，用 Table 1 的留一法 RMSLE（对数空间）验证每一层修正是否值得。

### 第一步：可分离幂律（Eq. 5）失败

先假设固定 N 时，专家数 E 也服从幂律 `log L_N(E) = b log E + d'`（Eq. 4）。如果 b 在不同 N 下是常数，就可以和稠密幂律合并成可分离形式：

```text
log L(N,E) = a log N + b log E + d   (5)
```

对每个 N 单独拟合 Eq.(4) 会发现：b(N) 随 N 单调变化，而且绝对值越来越小。Table 6 的 S-BASE 值是：

- 15M：b = -0.035
- 25M：b = -0.031
- 130M：b = -0.029
- 370M：b = -0.024
- 1.3B：b = -0.019

RL-R 从 -0.033 变到 -0.016，HASH 从 -0.031 变到 -0.015，趋势一致。b 变负得更少，意味着**模型越大，每增加一个专家带来的 loss 改善越小**——路由收益递减。Eq.(5) 强迫 b 为常数，因此在 N 和 E 都大时系统性高估效果，偏差可超过 0.2 loss；Table 1 中 RMSLE 是 80–90×10⁻⁴，明显差于后面。

### 第二步：双线性交互（Eq. 7）

为了刻画“路由斜率随 N 变平”，加入 log N 与 log E 的交互项：

```text
log L(N,E) = a log N + b log E
             + c log N log E + d   (7)
a(E) = a + c log E
b(N) = b + c log N
```

它有一个好性质：固定一个变量时，对另一个变量的 log-log 斜率是线性的。三个技术的 c 都是正数，因此 b(N) 随 N 增大而靠近 0，正好对应 Table 6 观察；a(E) 也随 E 变化（Table 8 里 S-BASE 的 a(E) 从 E=4 的 0.077 降到 E=512 的 0.060，说明交互是对称的）。论文还给出两种等价的非对数写法（Eq. 9a/9b），用来和可分离形式对比。

拟合效果：Table 1 中双线性把 RMSLE 降到 60/57/60×10⁻⁴（S-BASE/RL-R/HASH），Fig. 4 的虚线能贴合每个 N 的曲线。并且它通过稠密等价检查：α_N ≈ a，N_c ≈ exp(d/a)。

**c 的解读**：c > 0 表示路由收益随基础模型变大而递减；c 越小，缩放行为越好。论文明确把“提出 c ≈ 0 的路由方法”列为未来目标。Table 3 的饱和拟合给出 S-BASE c = 0.009，低于 RL-R 和 HASH 的 0.012（Table 7 的纯双线性拟合也显示 S-BASE 的 c 最小）。

### 第三步：有界饱和（Eq. 1）

E 的两端都有偏离幂律的理由。小 E 端可能有固定开销（例如辅助损失干扰），使实际性能比幂律更差；大 E 端也可能因为梯度方差、路由退化等原因变差。论文用一个双边饱和变换 Ê 把 E 映射到 (E_start, E_max)：

```text
1/Ê = 1 / [E - 1 + (1/Estart - 1/Emax)^(-1)]
      + 1/Emax              (10)
```

这里 E_min 固定为 1；Ê(E_min) = E_start，E → ∞ 时 Ê → E_max。E_start 可以理解为“小 E 端的初始开销”（HASH 4.175 最大），E_max 表示饱和上限（越大越晚饱和）。最终 scaling law 是 `log L(N,E) = a log N + b log Ê + c log N log Ê + d`（Eq. 1）。

Table 3 给出三个技术各自的 6 个系数：

| 方法 | 系数（a, b, c, d） | 饱和参数（E_start, E_max） |
|---|---|---|
| S-BASE | -0.082, -0.108, 0.009, 1.104 | 1.847, 314.5 |
| RL-R | -0.083, -0.126, 0.012, 1.111 | 1.880, 470.0 |
| HASH | -0.087, -0.136, 0.012, 1.157 | 4.175, 477.7 |

Table 1 的拟合误差对比（RMSLE ×10⁻⁴）：

| 方法 | 可分离 Eq.(5) | 双线性 + 饱和 Eq.(1) |
|---|---|---|
| S-BASE | 80 | 58 |
| RL-R | 90 | 56 |
| HASH | 90 | 56 |

双线性 Eq.(7) 介于两者之间：S-BASE 60、RL-R 57、HASH 60。作为参照，逐个 N 单独拟合专家轴的“下界”是 46/29/19×10⁻⁴。Fig. 2(d) 把三种技术的拟合预测叠加在一起：S-BASE 在所有规模上最好，RL-R 在小 N 接近 S-BASE，HASH 最弱。可以看到饱和项带来的改进不大但一致，而且主要改善最大/最小的 E 端；作者强调，真正重要性的原因会在后面 N_cutoff 和 N̄_max 的上限性质中体现。

一个直观例子：等损失曲线意味着 N = 5M、E = 128 的模型，可以追平 N = 55M、E = 1 的稠密模型，而前者的每 token 推理计算只有后者的约 1/11。这就是路由的价值：用更多总参数买容量，但不把每 token 计算按同比例放大。

![从可分离到双线性与饱和](images/fig03-bilinear-saturation.png)

*图 3：左图是固定 N 时 loss 随 E 降低、但 N 越大曲线越平的示意；右图是 Table 1 的 RMSLE 对比；下方是 Table 3 的 Eq.(1) 系数。*

## 05 | 换变量：(N, E) → (F, B)，统一 K 与 R

Eq.(1) 是在默认 K = 1、R = 0.5 下拟合的。改变 K（每个 token 选几个专家）或 R（路由频率）时，(N, E) 上的等损失曲线会移动，不能共用同一组系数。作者的办法是换变量，并对 B 做同样的饱和变换 B → B̂：

```text
F = 每 token 前向 TeraFLOPs（近似 F = 2N）
P = 总参数
B = P / F                    （参数利用率）
log L(F,B) = a log F + b log B̂
             + c log F log B̂ + d   (2)
```

为了验证，作者做了两组实验：K ∈ {1, 2, 4}，R ∈ {0.25, 0.5, 1.0}；每组都覆盖 E ∈ {8, 64, 256}、N ∈ {15M, 370M, 870M}。

结果很直观：在 (N, E) 坐标系里，不同 K、不同 R 的等损失线明显错开；在 (F, B) 坐标系里它们几乎重叠，可以共用一个拟合（R = 0.25 略微偏离，作者在附录 D.4 讨论是因为第一层路由的位置/频率效应）。**换句话说，K 和 R 这些架构细节几乎不影响缩放行为；loss 主要由每 token 计算 F 和总参数 P 决定。** 这让 Eq.(2) 可以复用到同一路由技术的不同 K/R 变体上。

附录 D 还检查了鲁棒性：在 512E / 55M 的设定上，RL-R 对超参数最敏感（调好的配置能追平 S-BASE，差的配置还不如 HASH），S-BASE 对平衡损失权重 1e-3 到 1 较稳。

这个换变量也解释了 K 的选择：

- 高 K 在每个训练步上 loss 更好（每 token 走更多专家），但每步也更贵；
- 在固定 FLOPs 下，K = 1 始终位于帕累托前沿（Fig. 14）；
- 论文实测把 K 减半大约带来 2× 训练/推理加速（专家并行通信和计算都减少）。

R 的选择也类似：路由频率越高，loss 越好；S-BASE 从更高频率持续受益，HASH 在高频段变平。共享路由决策（只在第一层路由，之后复用）会显著削弱 S-BASE，说明“每层分别学习路由”是关键；HASH 因为本来就是静态的，共享与否不影响。只路由单层时，HASH 和 S-BASE 差不多，说明当路由层很少时更简单的策略就够用。

![(FF,B) 换变量统一 K 与 R](images/fig04-fb-generalization.png)

*图 4：左图在 (N, E) 下不同 K 的等损失线错开；右图换到 (F, B) 后几乎重叠。下方是 K/R 的权衡与实验网格。*

## 06 | 应用一：有效参数 EPC 与 N_cutoff

有了 Eq.(1)，可以把任意路由模型 (N, E) 映射成一个 loss 相同的稠密模型规模 N̄，称为有效参数（Effective Parameter Count，EPC）。令 L(N̄, 1) = L(N, E)，解得：

```text
N̄ = N^(α(Ê)/α(Estart))
    · (Ê/Estart)^(b/α(Estart))
α(E) = a + c log E          (11)
log L(N,E) = a log N̄ + d
log N_cutoff = -b / c
```

也就是说，无论稠密还是路由、无论 E 多大，把横轴换成 N̄ 后，所有模型落在同一条幂律上；论文 Fig. 1(c) 展示了这条统一曲线横跨约四个数量级。

EPC 带来两个重要推论。

**第一，N_cutoff：路由终将失效的基础模型规模。** N_cutoff 定义为 N̄(N, E) ≤ N 的边界，即再增加专家也无法让模型优于同规模稠密模型的位置。由 Eq.(11) 可以解出 `log N_cutoff = -b / c`。论文估计 S-BASE 的 N_cutoff 为 937B，RL-R 为 85B，HASH 为 83B。也就是说，按拟合公式，S-BASE 路由能一直带来收益到基础模型规模约 900B 以上；RL-R 和 HASH 在约 85B 就到达上限。这里的 937B 是 N（基础模型/每 token 规模），不是总参数 P；带 E 个专家后总参数会大得多。

**第二，最大有效参数 N̄_max(N) 的折线形状。** 对固定 N 取最好的 E（E_max），得到 N̄_max(N)：当 N ≤ N_cutoff 时，它是一条 log-log 斜率为正的分段直线；当 N ≥ N_cutoff 时，它退化为 N̄_max = N。论文强调：路由永远不会让你训练出有效参数超过 N_cutoff 的模型，而且这个上限的存在依赖于 Eq.(10) 的饱和项；如果把饱和项去掉（E_max → ∞），N̄_max 会变成无界——这正是为什么作者认为饱和不是可有可无的修正。

![有效参数 EPC 与 N_cutoff](images/fig05-epc-cutoff.png)

*图 5：左图是 N̄_max(N) 的示意；S-BASE 的上限 937B，RL-R/HASH 约 85B/83B。右图是同一模型 N = 110M、E = 32 的 EPC 示例：验证集是 370M，但 LAMBADA 和 The Pile 的 EPC 不同。*

**敏感性与补充实验。** 附录 G 专门警告：N_cutoff 对 b 极敏感，b 在第二位小数上差 0.01 就会让 N_cutoff 移动几个数量级。作者额外训练了一个大 RL-R 模型：N > 7B、E = 64、d_model 4096、32 层、32 头、KV 128，但改动了不少设置（batch 1024、100k 步，Fig. 19 在 100B token 处评估；策略梯度权重 1e-1、平衡权重 1e-1）。这个 7B 模型仍显著优于同规模稠密基线；作者举了个例子：如果 b 比拟合值小 0.01，按公式 RL-R 的 N_cutoff 会落到 9B 附近，而实际 7B 仍在受益，说明拟合的 b 不太可能被明显高估。但这也只是方向性证据，不能做精确外推。

论文 §5.3 还给实践者六条建议：① N ≤ 1.3B 时使用路由；② S-BASE 作为默认算法，RL-R 在小 N 有时能匹配但不够稳健可扩展；③ 目标 E ∈ {64, 128}，更大的 E 仍会提升但收益递减；④ 使用 K = 1，路由频率 0.5 ≤ R ≤ 1，更低频率会掉点；⑤ 未来研究应聚焦 c 与 E_max，它们代表任意扩展的限制；⑥ 新路由技术必须在多个 N、E 上验证，单点结果不能外推。

## 07 | 应用二：下游任务与零样本迁移（App E）

主文的 scaling law 拟合的是验证集 NLL；下游任务怎么办？附录 E 用 LAMBADA、The Pile、Curation Corpus、WikiText-103、C4 五个零样本任务做了初步分析。为了可解释，作者忽略了饱和项，用双线性 Eq.(7) 分别拟合每个任务的系数 a、b、c。

结论是：**不同任务的缩放系数差别很大，任务之间的排序也不稳定。**

- WikiText-103 的 b 更大、a 更小，意味着增加专家比增大基础模型更划算；验证集 loss 的趋势不能直接照搬；
- RL-R 在 LAMBADA 上有更好的 b(N)，直到 N ≈ 410M 才被 S-BASE 反超；但在 C4 上 S-BASE 始终优于 RL-R；
- HASH 和 RL-R 的排名也随任务变化，甚至互相交叉；
- 同一个网络在不同任务上 EPC 不同：N = 110M、E = 32 的模型，在验证集上 EPC 是 370M，在 LAMBADA 上是 284M，在 The Pile 上是 535M。

作者由此提醒：仅凭验证集 loss 的 scaling law，无法预测每个下游任务会从路由中得到多少收益；路由对不同任务的增益可能被放大，也可能被削弱。Table 9 的系数差异很直观：S-BASE 在验证集是 a = -0.081、b = -0.092、c = 0.008，在 LAMBADA 变成 -0.211、-0.152、0.012，在 The Pile 是 -0.110、-0.117、0.008。论文也承认，这只是五个零样本任务的初步探索，专门的下游 scaling 研究仍然缺位。

![证据边界与后续谱系](images/fig06-boundaries.png)

*图 6：左列是论文自己列出的边界；右列是它之后的外部谱系（Mixtral、细粒度 MoE 缩放、DeepSeek-V3/OLMoE）。不同类型、不同 token 预算的模型不能直接套用同一组系数。*

## 08 | 边界：这篇论文没有回答什么

把边界列清楚，比记住 937B 这个数字更有用。

1. **并没有真正“收敛”。** 所有模型只训练 130B token；附录 F 训练 15M 模型 4 倍更久（1M 步、约 500B token），loss 仍下降 0.05，512E 模型下降 0.07。作者自己说“convergence is not a proper criteria”，所以 scaling law 应理解为“在特定 token 数下的规律”，而不是渐近极限。
2. **所有 N 共用 130B token，不是 compute-optimal。** 小模型被训练得相对充分，大模型相对不足；这与不久后 Chinchilla（Hoffmann 等 2022）讨论的 N/D 等比例最优是两条路线。跨 token 预算外推系数要重新拟合。
3. **b 依赖 token 数与学习率 schedule。** 附录 F 训练同一组 15M 模型 75k/250k/1M 步，发现 b 随 token 数变化，并且在给定 token 数下也受 cosine schedule 位置影响；作者还发现 Kaplan 的 L(N,S) 加法形式难以拟合自家学习曲线（Fig. 18），但没有声称彻底推翻 Kaplan（训练设置不同）。
4. **主要指标是验证 NLL。** 下游只有 5 个零样本任务；没有 instruction tuning、few-shot、生成质量、代码/数学、多语言或鲁棒性评测；任务间系数与 EPC 都不同，验证 loss 不是下游的充分统计量。
5. **几乎没有误差棒。** 绝大多数模型只训练一次；3 seed 检查只做了 130M、100k 步；拟合误差只报留一法 RMSLE，没有系数的置信区间。
6. **N_cutoff 是高度敏感的外推。** 训练覆盖 N 15M–1.3B，外加一个设置不同的 7B RL-R；937B/85B/83B 都来自 Eq.(11) 的外推。论文自己指出 b 只差 0.01 就足以让 N_cutoff 变几个数量级。
7. **六个规模 vs 七个模型的内部不一致。** §4 说主扫描用了“six model sizes”，但 Table 4 列了 7 个（多 870M）；168 = 3×6×9+6 对应 6 个，Fig. 2 也是 6 个；870M 出现在 K/R 补充实验和 Fig. 19。
8. **S-BASE 只在三种技术里最好。** 主扫描没有把 vanilla Switch top-1 或 GShard top-2 作为独立方法拟合；S-BASE 是基于 BASE 的 SMOE 变体，保留平衡损失、容量 C = 2 和 token 丢弃；1%–3% 开销是相对 Switch 而言的。
9. **RL-R 的理论与稳定性问题。** 最优专家选择依赖网络其余参数，严格来说不是 MDP；策略梯度方差大、对超参（尤其平衡权重）敏感；论文选出的 RLR-B 加了不少稳定器（学习基线、熵正则、平衡损失）。它在小 N 有竞争力，但不如 S-BASE 稳健和可扩展。
10. **HASH 是静态的。** 同一个 token 永远进同一个专家，不利用上下文；E 增大时不均衡与溢出变严重；E_start = 4.175 说明小 E 端开销大。但在单层路由时 HASH 与 S-BASE 接近，说明“路由层少时简单策略就够”。
11. **Eq.(2) 的共享拟合只在 S-BASE 的 K/R 变体上验证。** 论文说 K、R 几乎不影响缩放、loss 可由 F 与 P 预测，但没有证明它跨三种技术、跨任意路由结构都成立；R = 0.25 也出现偏离。F = 2N 本身忽略了注意力、路由器开销与不同层的差异，B = P/F 也是简化。
12. **饱和变换是经验选择。** E_start、E_max 的数值依赖 Eq.(10) 的具体形式；作者说在宽范围内换个阈值函数拟合差不多，但 N_cutoff 的存在依赖“有界”这一性质，去掉饱和项 N̄_max 会无界。
13. **稠密等价的记号细节。** 未饱和的 Eq.(7) 在 E = 1 精确回到稠密幂律；但饱和 Eq.(1) 满足 Ê(E_min) = E_start 而非 1（S-BASE 的 E_start 是 1.847），严格说 Eq.(1) 并不在 E = 1 处自动等于稠密 law。论文验证稠密等价用的是 Eq.(7)，这一点在阅读时容易忽略。
14. **训练数据与复现。** 参数量、优化器和精度在附录有交代，但数据来自 Gopher 语料（Rae 等 2021）的 130B token 子集，未公开完整配方/权重；S-BASE 的 Sinkhorn 与 RL-R 的细节虽多，仍缺少独立复现。
15. **系统与容量因子未纳入 scaling law。** 训练时容量 C = 2、token 丢弃率、专家并行 4–8 本地专家/设备、AllToAll 通信等都会影响墙钟与有效批量；论文只拟合 loss，不拟合训练成本、吞吐或通信开销，也没有报告各模型的丢弃率。
16. **最大的模型规模有限。** 主扫描 N 到 1.3B、E 到 512，总参数到约 200B；7B RL-R 是不同设置下的单点验证；从 1.3B 外推到 937B 基础模型跨了约三个数量级。
17. **任务推荐有时代与预算边界。** “N ≤ 1.3B 用路由、E 64–128、K = 1、R 0.5–1”是在 2022 年、130B token、三种技术下的建议；后来的 Mixtral 用 top-2、粗粒度 8 专家，DeepSeekMoE 用细粒度 + 共享专家，DeepSeek-V3 用 aux-loss-free 均衡，背后是不同的 token 预算、数据和架构取舍，不能把旧系数直接套到新模型上。
18. **一句话的“routing improves across all sizes”有范围。** 它只覆盖测试过的 3 种技术、N 15M–1.3B、E 2–512 和 130B token；且 c > 0 表明收益递减，N_cutoff 之后可能不再有益，不能读成“路由永远更好”。

## 09 | 影响与定位：MoE 缩放研究的共同语言

这篇论文的长期价值不在于“S-BASE 赢了”，而在于它给路由模型提供了一套统一语言和可检验的分解：

- **术语**：N（稠密/激活规模）、E（专家数）、P（总参数）、F（前向计算）、B（参数利用率）、K（每 token 专家数）、R（路由频率）、N̄（EPC）；
- **公式**：可分离幂律 → 双线性交互 → 饱和变换，每一步都用留一法误差定量说明为什么需要；
- **方法**：S-BASE 把 Sinkhorn 最优传输引入大规模 MoE 路由，RL-R 首次系统测试策略梯度路由，HASH 作为无学习基线；
- **结论**：路由收益随 N 递减（c > 0）；S-BASE 缩放更好；K = 1 在 FLOPs 上帕累托最优；路由频率越高越好（0.5 ≤ R ≤ 1）；E 推荐 64–128；N_cutoff 提醒“规模继续变大后路由可能失效”。

它和后续工作的关系：

| 工作 | 路由 / 结构 | 与本文的关系 |
|---|---|---|
| GShard（2020） | top-2；隔层 FFN；600B | 路由规模化前作；本文沿隔层 FFN 设定 |
| Switch（2021） | top-1；1.6T | top-1 路由；本文默认 K=1 |
| GLaM（2022） | 64 专家 top-2；1.2T / 97B | 同时期的规模化 MoE |
| 本文（2022） | 3 种技术；N、E 双轴；130B token | 给出统一 scaling law 与 EPC |
| Mixtral（2024） | 8 专家 top-2；47B 总 / 13B 激活；32k | 开源粗粒度 MoE；K=2 与本文建议不同 |
| 细粒度 MoE 缩放（2024） | 引入粒度 G；G=1 相对最优多花 1.7–2.2× FLOPs | 在本文 N/E 轴上加了第三个维度 |
| DeepSeekMoE / V3（2024） | 细粒度 + 共享专家；aux-loss-free；671B/37B | 改变专家结构与均衡策略 |
| OLMoE（2025） | 64 专家 top-8；6.9B 总 / 1.3B 激活；全开放 | 开放数据和检查点，支持受控复核 |

对今天的读者，最实用的三条是：

1. **分清 N 与 P。** 说一个 MoE “多大”，必须同时说清基础/激活规模 N 与总参数 P，否则 scaling 比较没有意义；
2. **路由收益不是无限的。** 在固定 token 预算下，增加 E 的边际收益随 N 增大而减小；要把路由和模型规模、token 预算一起看；
3. **看公式先看范围。** S-BASE/RL-R/HASH 的系数、N_cutoff、K/R 建议都绑定在 130B token、特定架构和数据上；换设置就要重新拟合。

## 10 | 三句话结论

1. **问题与形式**：路由模型把参数容量（E、P）和每 token 计算（N、F）解耦，因此 loss 必须写成 L(N, E)；论文用双线性 log-log 形式加饱和变换，拟合误差显著优于可分离幂律，并且 c > 0 说明路由收益随模型规模递减。
2. **统一与应用**：改用 (F, B) 后不同 K/R 的等损失线几乎重合；EPC 把路由与稠密模型折叠到同一条幂律；S-BASE 的 N_cutoff 约 937B、RL-R 85B、HASH 83B，S-BASE 缩放最好，K=1 在 FLOPs 上最优。
3. **证据边界**：所有结论基于 130B token、N ≤ 1.3B（外加 7B 补充实验）、验证 loss 和 5 个零样本任务；模型未收敛，系数依赖 token 数与学习率调度，N_cutoff 是高度敏感的外推；它是 MoE 缩放研究的基础框架，而不是可直接套到任意新模型上的常数表。

## 参考文献

1. Clark, A., de las Casas, D., Guy, A., Mensch, A., Paganini, M., Hoffmann, J., Damoc, B., Hechtman, B., Cai, T., Borgeaud, S., et al. 2022. Unified Scaling Laws for Routed Language Models. ICML. arXiv:2202.01169.
2. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
3. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
4. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
5. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–40. arXiv:2101.03961.
6. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
7. Lewis, M., Bhosale, S., Dettmers, T., Goyal, N., and Zettlemoyer, L. 2021. BASE Layers: Simplifying Training of Large, Sparse Models. ICML.
8. Roller, S., Sukhbaatar, S., Szlam, A., and Weston, J. 2021. Hash Layers for Large Sparse Models. NeurIPS. arXiv:2106.04426.
9. Bengio, Y., Léonard, N., and Courville, A. 2013. Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation. arXiv:1308.3432.
10. Williams, R. J. 1992. Simple Statistical Gradient-Following Algorithms for Connectionist Reinforcement Learning. Machine Learning 8:229–256.
11. Cuturi, M. 2013. Sinkhorn Distances: Lightspeed Computation of Optimal Transport. NeurIPS.
12. Kool, W., Maddison, C. J., and Mnih, A. 2021. Unbiased Gradient Estimation with Balanced Assignments for Mixtures of Experts. arXiv:2109.11817.
13. Rae, J. W., Borgeaud, S., Cai, T., Millican, K., Hoffmann, J., Song, F., Aslanides, J., Henderson, S., Ring, R., Young, S., et al. 2021. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. arXiv:2112.11446.
14. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. 2020. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC20.
15. Artetxe, M., Bhosale, S., Goyal, N., Mihaylov, T., Ott, M., Shleifer, S., Lin, X. V., Du, J., Iyer, S., Pasunuru, R., et al. 2021. Efficient Large Scale Language Modeling with Mixtures of Experts. arXiv:2112.10684.
16. Dai, Z., Yang, Z., Yang, Y., Carbonell, J., Le, Q. V., and Salakhutdinov, R. 2019. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL. arXiv:1901.02860.
17. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. 2019. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. arXiv:1909.08053.
18. Hoffmann, J., Borgeaud, S., Mensch, A., Buchatskaya, E., Cai, T., Rutherford, E., de las Casas, D., Hendricks, L. A., Welbl, J., Clark, A., et al. 2022. Training Compute-Optimal Large Language Models. arXiv:2203.15556.
19. Jiang, A. Q., Sablayrolles, A., Roux, A., Mensch, A., Savary, B., Bamford, C., Chaplot, D. S., de las Casas, D., Hanna, E. B., Bressand, F., et al. 2024. Mixtral of Experts. arXiv:2401.04088.
20. Krajewski, J., Ludziejewski, J., Adamczewski, K., Pióro, M., Krutul, M., Antoniak, S., Ciebiera, K., Król, K., Odrzygóźdź, T., Sankowski, P., et al. 2024. Scaling Laws for Fine-Grained Mixture of Experts. arXiv:2402.07871.
21. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
22. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
23. Muennighoff, N., Soldaini, L., Groeneveld, D., Lo, K., Morrison, J., Min, S., Shi, W., et al. 2025. OLMoE: Open Mixture-of-Experts Language Models. ICLR. arXiv:2409.02060.
24. McCandlish, S., Kaplan, J., Amodei, D., and OpenAI Dota Team. 2018. An Empirical Model of Large-Batch Training. arXiv:1812.06162.
