# ZeRO-Offload 论文精读：单卡 13B 的 16M 账本与 4M 通信

> 逐节拆解微软 DeepSpeed 团队 2021 年的论文 ZeRO-Offload: Democratizing Billion-Scale Model Training（arXiv:2101.06840；USENIX ATC 2021）
>
> 适合读者：已经知道混合精度 Adam 的显存构成，想知道“把优化器搬到 CPU”为什么能成立、又在哪里失效的人

2021 年，GPT-3 的 175B 参数把大模型训练的门槛抬到了 GPU 集群。同一时期，微软 DeepSpeed 团队发了 ZeRO-Offload：在一张 32GB 的 V100 上训练 13B 参数模型，相对 PyTorch 单卡上限提高约 10 倍；10B 模型还能跑到 40 TFLOPs/GPU，并且在 128 张卡上接近线性扩展。它没有改模型结构，也没有要求用户重写训练循环，只改了几行配置。

它做的事情可以用一句话概括：**把 fp16 梯度、全部 fp32 优化器状态和优化器计算搬到 CPU，GPU 只留 fp16 参数和前后向计算。** 每个训练迭代，GPU 与 CPU 之间只搬 4M 字节（M 为参数量）；GPU 上的模型状态从 16M 降到 2M，省 8 倍。

三个数字先记住：

- **16M → 2M**：混合精度 Adam 的模型状态是 16 字节/参数；offload 后 GPU 只剩 p16 的 2 字节/参数，GPU 模型状态省 8 倍；
- **4M / 迭代**：2M 梯度下传 + 2M 参数回传；论文证明这是“全量模型状态 offload”下的最小通信量；
- **1.12–1.59x**：小 batch 下，一步延迟更新（DPU）把 CPU 优化器藏到 GPU 计算后面的吞吐收益；代价是参数陈旧一步。

版本说明：本文以 arXiv:2101.06840v1（2021-01-18）为准，会议版为 USENIX ATC 2021。论文里 1.4B 与 1.2B 两个单卡基线并存，正文会指出；下文用 `Figure N` 指论文原图，用 `图 N` 指本文的 5 张配图。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | ZeRO-Offload: Democratizing Billion-Scale Model Training |
| 作者 | Jie Ren、Samyam Rajbhandari、Reza Yazdani Aminabadi、Olatunji Ruwase、Shuangyan Yang、Minjia Zhang、Dong Li、Yuxiong He |
| 机构 | Microsoft（DeepSpeed）、University of California, Merced |
| 发表 | USENIX ATC 2021；arXiv:2101.06840（2021-01-18） |
| 方法 | 梯度 + 优化器状态 + 优化器计算 offload 到 CPU；p16 与前后向留在 GPU；与 ZeRO-2 分片共生 |
| 实现 | DeepSpeed 开源；CPU-Adam（AVX512 + 循环展开 + OpenMP）+ 一步延迟更新 |
| 硬件 | 单台 DGX-2：16 张 V100 32GB、2 颗 Xeon 8168、1.5TB DDR4、32GB/s PCIe；扩展性用 8 台 DGX-2 + InfiniBand |
| 结果 | 单卡 13B；10B 达 40 TFLOPs/GPU；128 卡近线性；单 DGX-2 节点 70B（配合 MP） |
| 收敛 | GPT-2 预训练 100K 步、BERT-Large SQuAD 微调；DPU 下 F1 92.8，与基线一致 |

论文的一句话结论是：

**模型状态里最该搬走的不是参数，而是梯度和优化器状态；把优化器计算一起搬到 CPU，能用 4M/迭代的 PCIe 流量换来 GPU 模型状态 8 倍的下降——这是数据流图上的最小割，也是 ZeRO-Offload 的全部设计起点。**

论文的组织方式也值得注意：第 3 节先用数据流图推出“搬什么”，第 4 节给出单卡/多卡调度，第 5 节解决 CPU 执行的工程问题，第 6 节用实验验证。读的时候可以把第 3 节当成“为什么”，第 4–5 节当成“怎么做”，第 6 节当成“做到了多少”。

## 01 | 16 字节/参数：墙在哪里

先算账。混合精度训练 + Adam 的模型状态由五部分组成：

| 组成 | 字节/参数 | 说明 |
|---|---|---|
| p16（fp16 参数） | 2 | 前向/反向实际读写的权重 |
| g16（fp16 梯度） | 2 | 反向算出的梯度 |
| p32（fp32 主参数） | 4 | 优化器更新的高精度副本 |
| m32（一阶动量） | 4 | Adam 的 momentum |
| v32（二阶动量） | 4 | Adam 的 variance |
| 合计 | 16 | 记作 16M；M 为参数量 |

这 16 字节里，真正参与前向/反向的只有 p16 的 2 字节；其余 14 字节都是为“更新”服务的。Adam 需要 p32 保存高精度主副本（4 字节）、m32/v32 保存一阶/二阶动量（8 字节），g16 是反向的产物（2 字节）。所以优化器状态是最大的一块，也是 offload 收益最高的部分。

于是：

- 1.4B 模型的状态约 **22.4GB**，32GB 显卡只剩 9.6GB 给激活、临时缓冲和 CUDA context；
- 10B 约 **160GB**，是单卡容量的 5 倍；
- 13B 约 **208GB**，是单卡容量的 6.5 倍。

这就是论文反复说的“内存墙”。更麻烦的是，墙的高度由模型状态决定，不由激活决定。激活可以用 checkpointing 换计算，模型状态却每一步都在；只要参数、梯度、优化器状态还在 GPU 上，模型规模就卡在 10 亿到 20 亿参数。

论文把已有的路线分成两类：

| 路线 | 做法 | 局限 |
|---|---|---|
| scale-out | 模型并行、流水并行、ZeRO 分片 | 需要足够多的 GPU，聚合显存才装得下模型状态 |
| scale-up | checkpointing、低精度、外部内存 | 大多只 offload 数据，不 offload 计算；早期工作多面向 CNN、模型小于 500M、单卡 |

外部内存这条路尤其接近 ZeRO-Offload 的想法。但论文指出，之前的工作有两个共同限制：**第一，几乎都只用 CPU 内存，不用 CPU 算力；第二，大多只在单卡上验证，没有清晰的多卡扩展路径。** L2L 是一个代表：它把 Transformer 按层流式搬进 GPU，单卡能训到 17B，但每层都要搬权重、梯度、优化器状态，通信量高达 28M，而且不支持多卡扩展。

ZeRO-Offload 的目标不是“把模型塞进 CPU 内存”这么简单，而是：

1. 用 CPU 内存扩大容量；
2. 用 CPU 算力分担优化器计算；
3. 把 GPU↔CPU 通信压到最低；
4. 在多卡上仍然能扩展。

论文明确划了边界：**只 offload 模型状态，不 offload 激活。** 激活、临时缓冲、碎片不在分析范围内；需要时可以和 checkpointing、低精度等方法叠加。这一点后面会反复出现，因为它是 13B 单卡上限的直接原因。

![16 字节/参数的账本](images/fig01-memory.png)

*图 1：混合精度 Adam 的 16 字节/参数；1.4B 已占 22.4GB，10B/13B 远超 32GB。offload 后 GPU 只留 p16 的 2M，CPU 承担 14M。*

## 02 | 数据流图：为什么是“梯度 + 优化器状态 + 优化器计算”

要决定“什么放 GPU、什么放 CPU”，直觉是不够的。论文把一次训练迭代画成一张带权有向图：

- 圆形节点是数据：p16、g16、p32、m32、v32；
- 矩形节点是计算：FWD、BWD、param update、float2half；
- 边的权重是这次迭代流过的字节数：源节点产生 fp16 状态就是 2M，产生 fp32 状态就是 4M。

一次 offload 策略，就是在这张图上切一刀：切在 GPU 一侧的节点留在 GPU，切在 CPU 一侧的节点搬到 CPU；跨过切口的边的权重之和，就是 GPU↔CPU 通信量。

把图简化成四个关键节点后，边的账是这样：

| 边 | 权重 | 含义 |
|---|---|---|
| FWD-BWD → p16 | 4M | 前向读、反向读/写 p16 |
| FWD-BWD → g16 | 2M | 反向产出梯度 |
| g16 → Update | 2M | 优化器读梯度 |
| Update → p16 | 2M | 更新后的参数回写 |

如果四个节点全在 GPU，通信是 0，但显存是 16M；只要把 g16 和 Update 放到 CPU，跨切口的边就是 FWD-BWD → g16（2M）和 Update → p16（2M），合计 4M。g16 → Update 在 CPU 内部，不跨 PCIe。

论文用三个约束把可行解一步步缩小。

### 约束一：CPU 只做 O(M) 的计算

CPU 的算力比 GPU 低几个数量级。一次迭代里，前向和反向的计算复杂度是 **O(MB)**（M 为模型规模，B 为有效 batch），优化器更新、norm 等是 **O(M)**。如果把 O(MB) 的前向/反向搬到 CPU，训练会被 CPU 算力拖死。

所以第一条结论很硬：**FWD 和 BWD 必须留在 GPU；只有 O(M) 的 param update 可以下放。** 论文把 FWD 和 BWD 合成一个“FWD-BWD Super Node”，固定在 GPU 上。

### 约束二：通信量的理论下界是 4M

CPU 内存带宽至少比 PCIe 快一个数量级，GPU 显存又比 CPU 内存快一个数量级。所以 GPU↔CPU 的 PCIe 是最窄的一段，必须把过街数据压到最低。

论文的论证分三步：

1. 把 FWD 和 BWD 合并后，图里每个节点都在环上；任何切分至少要切断两条边，每条边至少 2M，所以通信量下界是 **4M**。
2. 所有 fp32 状态必须和它的生产者、消费者放在一起。否则切分至少要切断一条 4M 的边加一条 2M 的边，通信量至少 6M。于是 p32、m32、v32、param update、float2half 被合并成一个“Update Super”。
3. p16 必须和 FWD-BWD 放在一起。两者之间的边是 4M；分开会变成 6M（4M + 2M）。

做完这三步，图里只剩四个节点：FWD-BWD、p16、g16、Update Super。FWD-BWD 和 p16 在 GPU；g16 和 Update Super 待定。

### 约束三：在 4M 的前提下，把显存省到最大

剩下两个节点的放置有四种组合，论文列了 Table 1：

| 放置（g16 / Update） | GPU 模型状态 | 节省 |
|---|---|---|
| GPU / GPU（无 offload） | 16M | 1x |
| CPU / GPU | 14M | 1.14x |
| GPU / CPU | 4M | 4x |
| CPU / CPU | 2M | 8x |

结论是：**把 g16 和 Update Super 都放到 CPU，GPU 只剩 p16 的 2M，省 8 倍，通信量仍然是 4M。** 这是唯一同时满足“CPU 计算可控、通信最小、显存最省”的解；论文称它为 unique optimal。

这里有一个容易被忽略的细节：**Update Super 里包含 float2half。** 也就是说，p32 在 CPU 上更新完，先在 CPU 转成 p16，再把 2M 的 p16 传回 GPU；如果只搬 p32（4M）到 GPU 再转，回传量会翻倍。这个设计是 4M 能成立的一部分。

另外，Table 1 最后一行的“4M”与“8x”对不上：16M 的基线省 8 倍应该是 2M，而 8x 也对应 16/2。按前文“GPU 只剩 p16”的结论，这里应是 **2M**；论文表格里的 4M 更像笔误，正文的 8x 才是准的。

最终的放置是：

| 设备 | 存放内容 |
|---|---|
| GPU | p16：2M/参数；FWD、BWD |
| CPU | g16：2M/参数；p32、m32、v32：12M/参数；param update、float2half |

这套切法的直觉解释是：**参数每一步被读很多次，必须留 GPU；梯度每一步写一次，优化器状态每一步读写一次，适合放 CPU。** 把“访问频率低、体量大”的状态搬走，把“访问频率高、计算密集”的部分留下。

最后要说清楚“唯一最优”的前提：它假设模型状态是全量 offload、只考虑 GPU↔CPU 两层、不 offload 激活、通信只算 PCIe。论文脚注也承认，如果允许部分 offload，通信量还能进一步降低；如果引入 NVMe 或更复杂的层级，最优解会变。ZeRO-Offload 的“最优”是在这套假设内的最优，不是所有可能方案里的最优。

另外，论文的数据流图默认用 activation checkpointing 把激活压小，避免激活在 CPU/GPU 之间迁移；这不是 offload 策略的一部分，而是让 4M 的账更干净。实际部署时，激活能不能放进 GPU 剩余显存，仍然是 13B 单卡能否成立的前提。

![数据流图](images/fig02-dataflow.png)

*图 2：FWD/BWD 与 p16 留 GPU，g16 与 Update Super 下 CPU；切两条 2M 的边，合计 4M；GPU 只剩 2M。*

## 03 | 单卡调度：4M 怎么走

有了放置策略，还要有调度。单卡上的一个迭代可以写成：

```text
前向：GPU 用 p16 算 loss                （0 通信）
反向：GPU 逐层算 g16
      每算完一层/一组，就把 g16 下传到 CPU
      下传与剩余反向重叠                （2M 下传）
更新：CPU 用 g16 更新 p32、m32、v32
      CPU 上 float2half：p32 → p16
      分块把 p16 回传 GPU
      回传与 CPU Adam 重叠              （2M 回传）
```

三个阶段里，只有两个产生 PCIe 流量：

| 方向 | 数据 | 体积 |
|---|---|---|
| GPU → CPU | g16 | 2M |
| CPU → GPU | p16 | 2M |
| 合计 | — | 4M |

注意没有 p32 的回传：p32 一直在 CPU，更新完只在 CPU 转成 p16，回传的是 2M 而不是 4M。也没有 p16 的下传：前向开始前 p16 已经在 GPU 上。

前向不需要通信，是因为 p16 在每一步开始时已经在 GPU 上；如果连参数也 offload，每层前向都要从 CPU 取一次权重，通信量会随层数爆炸。这正是数据流图里“p16 必须和 FWD-BWD 同侧”的工程含义。

### 为什么梯度可以“随算随传”

反向传播是按层倒着算的。第 L 层的梯度算完时，第 L-1 层还没开始算；这时就可以把第 L 层的 g16 放进一个很小的 GPU 缓冲，异步传到 CPU，然后继续算第 L-1 层。传输和计算重叠，GPU 不需要等所有梯度都算完再统一搬。

论文没有要求“一层一传”，也可以按小分组传；关键是**不要等整个反向结束**。这样 GPU 上只需要很小的临时梯度缓冲，不需要额外留 2M 的完整 g16。

### 为什么参数可以“分块回传”

CPU Adam 更新完 p32 后，要把 p16 传回 GPU。如果等整个模型更新完再传，GPU 会在下一步前空等。论文的做法是分块：CPU 更新当前 tile 时，把上一个 tile 的 p16 写回 GPU；Adam 计算和 PCIe 传输并行。

这个 tile 机制同时解决了两件事：**回传与更新重叠**，以及**GPU 不用等整个 14M 的 CPU 状态都处理完**。对 10B 模型，一次更新要读写 p32/g32/m32/v32 约 160GB 的 CPU 内存；如果串行，PCIe 和 CPU 都会空转。

### 4M 在 10B 上是什么量级

把数字代进去，能更直观地看到 4M 的分量。以 10B 模型、每卡 batch 10、序列长度 1024（GPT-2 常见配置）、6 FLOPs/参数/token 估算：

```text
每迭代 token 数 ≈ 10 × 1024 = 10,240
计算量 ≈ 6 × 10B × 10,240 ≈ 6.1 × 10^14 FLOPs
40 TFLOPs/GPU 下，计算时间 ≈ 15.4s
4M = 40GB；PCIe 双向 32GB/s（每向 16GB/s）下，
串行搬完 ≈ 20/16 + 20/16 = 2.5s
```

2.5s 相对 15.4s 不算致命，但也不是可以忽略的常数；如果梯度和参数回传不能与计算重叠，它会把端到端时间拉长一截。ZeRO-Offload 的调度价值就在这里：**把 2.5s 尽量藏进 15.4s 里**。这也是为什么论文反复强调“梯度随算随传”和“分块回传”，而不是只算 4M 的账。

### 13B 单卡的显存账

以 13B 为例：

| 项目 | 大小 |
|---|---|
| GPU p16 | 26GB |
| GPU 激活/临时/context | 约 6GB 余量 |
| CPU g16 + 优化器状态 | 182GB |
| 每卡 batch（Table 3） | 4 |

26GB 的 p16 已经把 32GB 显卡吃掉大半，剩下的 6GB 还要放激活、临时缓冲、CUDA context。论文给 13B 配的每卡 batch 是 4，不是随便定的；再大就可能 OOM。10B 的 p16 是 20GB，余量 12GB，每卡 batch 可以到 10。

这也解释了为什么 ZeRO-Offload 的单卡上限是 13B 左右，而不是 17B：**它把全部 p16 留在 GPU，参数本身就占 2 字节/参数；17B 的 p16 是 34GB，单卡已经放不下。** L2L 能跑 17B，是因为它连权重都按层搬，代价是 28M 的通信和无法多卡扩展。

![单卡调度](images/fig03-schedule.png)

*图 3：前向不通信；反向边算边把 g16 下传；CPU Adam 更新期间分块回传 p16。一个迭代合计 4M。*

## 04 | CPU Adam：让 O(M) 不变成瓶颈

把优化器搬到 CPU 后，CPU 要在一张 10B 模型上更新 120GB 的 p32/m32/v32（12 字节/参数），还要读 20GB 的 g16。这个计算量是 O(M)，比 GPU 的 O(MB) 小，但绝对时间并不小。

论文做了三层优化：

- **SIMD：** 用 AVX512 向量指令，一次处理多个 float；
- **循环展开：** unroll_width 取 8，提高指令级并行，方便打满内存带宽；
- **OpenMP 多线程：** 把参数切给多个 CPU 核心并行更新。

核心循环是若干条 FMA（fused multiply-add）：

```text
m = FMA(g, 1-β1, β1*m)
v = FMA(g*g, 1-β2, β2*v)
g' = FMA(sqrt(v), bias2, eps)
g' = m / g'
p = FMA(g', bias1, p)
p32, m32, v32 = p, m, v
```

论文的 CPU-Adam 与 PyTorch CPU Adam 的延迟对比（Table 4，单位秒）：

| 参数量 | CPU-Adam | PyTorch CPU / GPU |
|---|---|---|
| 1B | 0.22 | 1.39 / 0.10 |
| 2B | 0.51 | 2.75 / 0.26 |
| 4B | 1.03 | 5.71 / 0.64 |
| 8B | 2.41 | 11.93 / 0.87 |
| 10B | 2.57 | 14.76 / 1.00 |

相对 PyTorch CPU，CPU-Adam 在所有配置上快 5 倍以上，1B 时快 6.4 倍。相对 GPU Adam，它仍然慢：10B 时 2.57s vs 1.00s，约 2.6 倍。论文的判断是“差距不算大，而且 CPU 计算不是训练吞吐的瓶颈”——因为 GPU 的前向/反向通常要更久，CPU 更新可以藏在里面。

一个自然的问题是：GPU Adam 明明更快（10B 时 1.00s vs 2.57s），为什么不把优化器留在 GPU？因为那样 p32/m32/v32 就必须留在 GPU，8x 的显存节省不成立；把计算一起搬走，才能让 12M 的优化器状态长期住在 CPU。CPU-Adam 的目标不是赢过 GPU Adam，而是“足够快，不拖后腿”。

这个判断有边界。CPU-Adam 的 6.4x 是相对 **PyTorch CPU**，不是相对 GPU；它依赖 AVX512、足够的内存带宽和多个空闲核心。如果 CPU 被其他任务占用，或者内存带宽不够，2.57s 会变成更大的数。论文的实验平台是双路 Xeon 8168 + 1.5TB DDR4，不是普通工作站。

从带宽角度看，CPU-Adam 更像一个内存密集型 kernel，而不是浮点密集型 kernel。10B 模型一步要读写 p32/m32/v32/g32，按 16 字节/参数估算约 160GB；2.57s 对应约 62GB/s 的有效带宽。SIMD、循环展开、OpenMP 的目的，都是把这段内存流量打满；如果只看浮点峰值，会低估它的瓶颈。

还有一个实现细节：论文正文说“Algorithm 1”，但排版里的算法框标的是“Algorithm 2 CPU-ADAM”。这是编号不一致，不影响方法本身。

## 05 | 一步延迟更新：用 1 步陈旧换重叠

即使 CPU-Adam 很快，小 batch 下仍可能出问题。GPU 的计算量是 O(MB)，batch 越小，GPU 越快算完；CPU 的更新量是 O(M)，不随 batch 缩小。当 GPU 计算时间接近 CPU 更新时间时，CPU 就成了串行链路上的一环。

论文的解法是一步延迟更新（Delayed Parameter Update，DPU）：

```text
前 N-1 步：正常训练（GPU 算 g，CPU 更新 p）
第 N 步：  GPU 算 g(N)；跳过 CPU 更新；p16 不变
第 N+1 步：GPU 用 p(N-1) 算 g(N+1)
           CPU 同时用 g(N) 更新 p(N)
           步末把 p(N) 回传 GPU
第 N+2 步：GPU 用 p(N) 算 g(N+2)
           CPU 同时用 g(N+1) 更新 p(N+1)
```

关键在第 N+1 步：GPU 的前向/反向和 CPU 的优化器更新同时进行。GPU 用的是 p(N-1)，比“正常应该用的 p(N)”旧一步；CPU 用第 N 步的梯度补上 p(N)。从第 N+1 步开始，GPU 永远落后一步，但 CPU 更新完全被 GPU 计算盖住。

为什么只延迟一步，而不是两步？一步已经足够让 CPU 更新和下一步 GPU 计算重叠；再往后延迟只会增加陈旧度，不会带来额外的重叠收益，因为 CPU 更新通常比一个完整的 GPU 迭代短。论文选择 1 步，是在重叠收益和收敛风险之间取最小可行值。

### 为什么不从第 0 步就打开

训练初期梯度变化快，参数延迟一步可能破坏稳定性。论文的做法是先正常训练几十步，再打开 DPU；实验里是第 40 步之后。论文没有给“为什么是 40”的推导，只说“after a few dozen iterations”。

### 收益与收敛

在 micro batch 8 下，DPU 让吞吐提高 **1.12–1.59x**，覆盖多个模型规模。batch 越小，收益越明显，因为 CPU 更新在串行链路里的占比越高。

收敛方面，论文给了两组证据：

- **GPT-2 预训练 100K 步：** 不开 DPU 的 ZeRO-Offload 与原始 GPT-2 的 loss 曲线完全重合（因为只做系统优化，不改训练动态）；开 DPU 的曲线在最初 2K–5K 步略慢，之后追上，最终一致。
- **BERT-Large 在 SQuAD 上微调：** 不改超参，DPU 的最终 F1 是 **92.8**，与基线相同。

这说明 1 步陈旧在“训练已经稳定”之后是可以被迭代过程吸收的。直觉上，SGD 本来就在噪声梯度上走，参数延迟一步相当于用略旧的梯度；只要学习率不是极大、训练已过初期，影响会被后续迭代吸收。但这不是定理：论文只验证了 GPT-2 和 BERT 两个负载，没有 13B 预训练的收敛实验，也没有下游任务/生成质量的评测。DPU 改变了训练语义，使用时要自己做收敛验证。

另外，论文里“1.12–1.59, updated times higher throughput”是笔误，意思是 1.12–1.59 倍，不是“更新次数”。

![一步延迟更新](images/fig04-dpu.png)

*图 4：第 N 步跳过更新；第 N+1 步 CPU 用 g(N) 更新 p(N)，GPU 同时用 p(N-1) 算 g(N+1)；GPU 参数落后一步。*

## 06 | 多卡：与 ZeRO-2 共生

单卡方案要扩展到多卡，不能简单地在每个 GPU 上重复一套 offload。

### 为什么“数据并行 + offload”会失败

标准数据并行在每个 GPU 上复制全部模型状态，也复制优化器计算。如果把优化器搬到 CPU：

- 每个 GPU 都往 CPU 搬一份完整的梯度和优化器状态，CPU 内存需求随 DP 度线性增长；
- 每个 GPU 都算一遍完整的优化器更新，CPU 计算也随 DP 度线性增长；
- GPU↔CPU 通信同样被复制。

所以“DP + offload”只能省单卡显存，不能扩展；卡越多，CPU 侧越浪费。

### ZeRO-2 的分片正好补上

ZeRO-2 已经把优化器状态和梯度按 GPU 切分：每张 GPU 只保存并更新自己那一份，参数仍然每卡一份。ZeRO-Offload 把它和 offload 结合：

- 每张 GPU 只把自己负责的 g16 分片下传到 CPU；
- 每张 GPU 对应的 CPU 进程只更新自己那份优化器状态；
- 更新完的参数分片回传 GPU，再做 all-gather（论文图里画成一系列 broadcast）。

这样，**CPU 上始终只有一份优化器状态**（按 GPU 分片存放），不会随 DP 度复制；CPU 计算也按 GPU 分片并行，卡越多，单卡要更新的部分越小。聚合的 GPU↔CPU 通信量保持常数，CPU 更新总时间反而随卡数下降。

把账写成公式：P 张卡时，每卡只下传 2M/P 的梯度分片、回传 2M/P 的参数分片，单卡 PCIe 流量是 **4M/P**；聚合仍是 **4M**。CPU 状态总量是 14M，不随 P 变；CPU 更新计算按 P 并行，单卡分到的更新量是 O(M/P)。这就是“卡越多，CPU 更新总时间反而下降”的原因，也是它能从单卡扩到 128 卡的设计基础。

| 设备 | 存放内容 |
|---|---|
| GPU | p16 全量（每卡一份）；g16 的自己那一份；反向的 reduce-scatter |
| CPU | g16 分片；p32/m32/v32 分片；对应的 param update |

一个多卡迭代的流程是：

```text
前向：每卡用自己的 batch 算 loss（p16 全量在 GPU）
反向：算 g16；GPU 上 reduce-scatter，得到自己负责的梯度分片
     把该分片下传到 CPU
更新：每个 CPU 进程并行更新自己的优化器状态分片
     分块把 p16 分片回传 GPU
同步：GPU 上 all-gather，把各卡的参数分片拼成完整 p16
```

注意 all-gather 发生在 GPU 上，走 NVLink/IB，不经过 CPU；CPU 只负责自己那一份的更新。这和 ZeRO-2 的通信模式一致，只是把优化器部分搬到了 CPU。

这次 all-gather 的收发量约为每卡 2M（每卡拿回完整的 p16），走 GPU 间网络；如果把它也搬到 CPU，会多一次 PCIe 往返，得不偿失。ZeRO-Offload 只把“优化器相关”的 g16 和 p16 分片过 PCIe，GPU 间的集合通信仍然留在 GPU 侧。

### 与模型并行组合

ZeRO-Offload 还可以和 Megatron-LM 式的张量模型并行组合：每个 MP 进程把自己对应的梯度、优化器状态和更新搬到 CPU，GPU 上保留该 MP 分片的 p16。论文在单台 DGX-2（16 卡）上用 MP=8 训到 70B，相对 Megatron 单独使用时的 15B 提高 4.5 倍。

这里的 70B 不是单卡，也不是纯数据并行：它是 **16 卡 + MP=8 + offload** 的结果。单卡上限仍然是 13B。

### 扩展性为什么能接近线性

论文的解释是：CPU 更新按分片并行，卡越多，每张卡分到的更新量越小；GPU↔CPU 的聚合通信量不随卡数增长；GPU 之间的 all-gather 和 ZeRO-2 一样。于是增加 GPU 时，计算和 CPU 更新都能分走，通信没有同步放大。

但这个“近线性”有边界。Figure 11 里，10B 模型在 1–16 卡时 ZeRO-2 直接 OOM，ZeRO-Offload 是唯一能跑的选择；32 卡时 ZeRO-Offload 略优，因为它省出的显存允许更大的 micro batch；到 64/128 卡，ZeRO-2 开始反超——两者都能跑差不多的 batch，计算效率接近，而 ZeRO-Offload 还要付 CPU↔GPU 的额外通信。论文自己的说法是：**ZeRO-Offload 与 ZeRO-2 互补，把大模型训练从单设备延伸到数千设备。**

## 07 | 评测：三张成绩单

实验平台是一台 DGX-2：

| 项目 | 配置 |
|---|---|
| GPU | 16 张 NVIDIA V100 32GB |
| CPU | 2 颗 Intel Xeon Platinum 8168 |
| 内存 | 1.5TB 2666MHz DDR4 |
| PCIe | 双向 32GB/s |
| 扩展性 | 8 台 DGX-2，InfiniBand，648 端口 Mellanox CS7500 |

负载是 GPT-2 风格的 Transformer，通过改 hidden size 和层数得到不同规模；收敛实验用 GPT-2 预训练和 BERT-Large SQuAD 微调。主要配置如下：

| 模型 | 每卡 batch / MP | 层数 / hidden |
|---|---|---|
| 1–2B | 32 / 1 | 20、40 / 2048 |
| 6–8B | 16 / 1 | 53、72 / 3072 |
| 10–11B | 10、8 / 1 | 50、55 / 4096 |
| 12–13B | 4 / 1 | 60、65 / 4096 |
| 15B | 8 / 2 | 78 / 4096 |
| 20–60B | 8 / 2 | 25、50、75 / 8192 |
| 70B | 8 / 8 | 69 / 9216 |

### 模型规模

| 方案 | 单 GPU 上限 | 单 DGX-2 节点上限 |
|---|---|---|
| PyTorch DDP | 1.4B | 1.4B |
| Megatron（MP） | 1.4B | 15B |
| ZeRO-2 | 1.4B | 约 8–9B |
| L2L | 17B | 17B |
| ZeRO-Offload | 13B | 70B（MP=8） |

单卡上，Megatron 和 ZeRO-2 都不增加可训规模，因为它们靠多卡聚合显存；PyTorch 的上限是 1.4B；ZeRO-Offload 到 13B，约 9 倍。L2L 单卡能到 17B，比 ZeRO-Offload 更大，但它不能多卡扩展，吞吐也更低。

单节点上，ZeRO-Offload 的 70B 相对 PyTorch 是 50x、相对 Megatron 是 4.5x、相对 ZeRO-2 是 7.8x、相对 L2L 是 4.2x。这四个倍数不是同一基线，引用时要写清楚分母。

### 吞吐

单卡对 L2L：在 batch 512、相同 micro batch、关闭 DPU 的条件下，ZeRO-Offload 平均高 **14%**，最高高 **22%**。原因有两个：

- 通信量 4M vs L2L 的 28M，少 7 倍；
- CPU-Adam 虽比 GPU Adam 慢，但已经接近“不成为瓶颈”的水平。

这个对比对 L2L 不算完全公平：L2L 的目标是“单卡训更大的模型”，它可以把 17B 放进一张卡，但每层都要搬权重/梯度/优化器状态，通信量 28M；ZeRO-Offload 的目标是“在可扩展的前提下保持吞吐”，4M 通信是它赢的地方。两者优化的是不同目标，13B vs 17B 也不是同一场比赛。

多卡单节点：在 1–15B 范围，ZeRO-Offload 的吞吐最高，相对 PyTorch、ZeRO-2、Megatron 分别最高 **1.33x、1.11x、1.64x**。原因不是 offload 本身更快，而是它省出的显存允许更大的 micro batch，且不需要模型并行的跨卡通信。

论文还给了一个容易误读的对比：10B 模型在单卡上达到 **40 TFLOPs/GPU**，而不 offload 的 1.2B/1.4B 模型只有 **30 TFLOPs**。这不是“offload 让同一个模型更快”，而是两个不同模型、不同 batch 配置的对比；它想说明的是“大模型 + offload 的效率没有崩”，不是“offload 有加速魔法”。大模型本身计算密度更高，micro batch 也不同，不能直接相减。

### 扩展性

| GPU 数 | 现象 |
|---|---|
| 1–16 | ZeRO-2 对 10B 直接 OOM；ZeRO-Offload 可训 |
| 32 | ZeRO-Offload 略优于 ZeRO-2（更大 batch） |
| 64–128 | ZeRO-2 反超；ZeRO-Offload 仍近线性、每卡 >30 TFLOPs |

“128 卡近线性”指的是**聚合吞吐**随卡数近似线性，不是每卡吞吐不变；每卡仍在 30 TFLOPs 以上。到 64/128 卡，ZeRO-2 因为不需要 CPU↔GPU 通信而反超，这也说明 ZeRO-Offload 的定位不是“大规模集群的最优解”，而是“单卡/小规模也能训大模型”的补位。

32 卡时，ZeRO-Offload 的优势来自显存：它能开更大的 micro batch，GPU 计算效率更高；64/128 卡时，ZeRO-2 的聚合显存已经足够放下同样的 batch，计算效率拉平，ZeRO-Offload 多出的 CPU↔GPU 通信就成了净开销。这不是实现退步，而是两种方法的最优区间不同。

![模型规模与扩展性](images/fig05-scale.png)

*图 5：单卡 13B、单节点 70B；1–16 卡 ZeRO-2 OOM，32 卡 Offload 略优，64–128 卡 ZeRO-2 反超。*

## 08 | 边界与常见误读

- **“10x”是相对 PyTorch 的单卡上限。** 13B / 1.4B ≈ 9.3x；论文引言另写 1.2B，13B / 1.2B ≈ 10.8x。摘要取整成 10x，正文两个基线并存，引用时要说明。
- **40 vs 30 TFLOPs 不是同模型对比。** 40 是 10B、每卡 batch 10；30 是 1.2B/1.4B、每卡 batch 32。它证明的是“大模型 + offload 效率没崩”，不是“offload 让 1.4B 变快”。
- **13B 单卡需要 182GB CPU 内存。** 按 14 字节/参数算，10B 要 140GB，13B 要 182GB；论文的 DGX-2 有 1.5TB。普通 64GB 工作站跑不了 13B，这不是“笔记本民主化”。
- **13B 的 GPU 只剩约 6GB 给激活。** p16 占 26GB，32GB 显卡还要放激活、临时缓冲、CUDA context；论文给 13B 配的每卡 batch 是 4。再大就可能 OOM，必要时还要 activation checkpointing。
- **只 offload 模型状态，不 offload 激活。** 激活、临时缓冲、碎片不在论文范围内；长序列/大 batch 的激活问题要靠 checkpointing 或其他方法解决。
- **8x 是 GPU 模型状态的节省，不是总内存。** 总量仍是 16M，只是从 GPU 搬到 CPU；CPU 内存成为新的约束。省的是“贵的显存”，不是“所有内存”。
- **4M 是通信体积，不是墙钟时间。** 梯度下传与反向重叠、p16 回传与 Adam 重叠，实际暴露的通信时间小于 4M/BW；PCIe 带宽、CPU 内存带宽、重叠程度都会影响端到端。
- **4M 是特定假设下的下界。** 假设全量模型状态 offload、只考虑 GPU↔CPU、不 offload 激活。论文脚注说部分 offload 可以进一步降低通信；ZeRO-Infinity 把层级扩到 NVMe，最优解也会变。
- **7x 是相对 L2L 的通信量。** 4M vs 28M ≈ 7x，不是端到端 7x 加速；L2L 的吞吐差距是 14%–22%。
- **DPU 改变了训练语义。** 参数陈旧一步；论文先正常训练 40 步再打开；只在 GPT-2 预训练和 BERT 微调上验证收敛，没有 13B 预训练、没有下游生成质量评测。
- **CPU-Adam 的 6.4x 是相对 PyTorch CPU。** 相对 GPU Adam，10B 时仍慢约 2.6 倍（2.57s vs 1.00s）；它的价值是“不成为瓶颈”，不是“比 GPU 快”。
- **“128 卡近线性”是聚合吞吐。** 每卡 >30 TFLOPs，但不是每卡不变；64/128 卡时 ZeRO-2 反超，因为 offload 仍有 CPU↔GPU 开销。
- **70B 不是单卡。** 它是单台 DGX-2、16 卡、MP=8 的结果；单卡上限仍是 13B。
- **50x / 4.5x / 7.8x / 4.2x 的分母不同。** 分别是 PyTorch 1.4B、Megatron 15B、ZeRO-2 约 8–9B、L2L 17B；不是同一基线下的四个加速比。
- **L2L 单卡能训 17B，比 ZeRO-Offload 的 13B 更大。** ZeRO-Offload 赢在吞吐、多卡扩展和 4M 通信；它不是“单卡最大模型”的纪录保持者。
- **Table 1 最后一行的 4M 与 8x 对不上。** 16M 省 8 倍应是 2M；正文的 8x 和“GPU 只剩 p16”都指向 2M，表格里的 4M 更像笔误。
- **收敛证据只覆盖两个负载。** GPT-2 100K 步、BERT-Large SQuAD F1 92.8；没有 13B 预训练收敛，也没有 DPU 对生成质量的影响。
- **硬件相关。** AVX512、OpenMP、DDR4 带宽、PCIe 32GB/s、V100 32GB 都是论文的设置；换到 A100、PCIe 4.0/5.0、不同 CPU 上，比例会变。
- **“10x 模型规模”不等于“10x 训练速度”。** 模型规模、吞吐、扩展性是三条不同的曲线；论文的 10x 指可训规模，40 TFLOPs 指吞吐，128 卡指扩展性。
- **论文的“唯一最优”是假设内的最优。** 允许部分 offload、激活 offload、NVMe 层级，或者改变通信模型，结论都可能变；不要把它当成数学上无条件的全局最优。

## 09 | 在 ZeRO 家族中的位置

ZeRO-Offload 不是 ZeRO 的替代品，而是 ZeRO 在“设备层级”上的一次扩展。把几代方法放在一起看：

| 方法 | 切什么 / 搬什么 | 边界 |
|---|---|---|
| ZeRO-1 | 切优化器状态；不 offload | 省 4x；仍需多卡装下参数和梯度 |
| ZeRO-2 | 切优化器状态 + 梯度；不 offload | 省 8x；参数仍每卡一份 |
| ZeRO-3 | 切参数 + 梯度 + 优化器状态；不 offload | 省 Nd；通信 3M |
| ZeRO-Offload | 沿用 ZeRO-2 分片；g16 + 优化器状态 + 更新计算 → CPU | GPU 模型状态 8x；4M PCIe；单卡 13B |
| ZeRO-Infinity | ZeRO-3 分片；CPU + NVMe offload | 面向万亿参数；层级更多、通信更复杂 |
| FSDP CPU offload | 全量分片；参数/梯度/优化器 → CPU | 与 ZeRO-3 思路接近，实现不同 |
| L2L | 按层流式；权重/梯度/优化器逐层搬 | 单卡 17B；28M 通信；无多卡扩展 |

几个关系值得说清楚：

- **ZeRO-Offload 与 ZeRO-2 是共生关系。** 它保留 ZeRO-2 的梯度/优化器分片，再把分片搬到 CPU；没有 ZeRO-2 的分片，多卡 offload 会复制 CPU 状态和计算。
- **它与模型并行/流水并行正交。** 可以在每个 MP/PP 进程上单独 offload，论文的 70B 就是 MP=8 + offload。
- **它是 ZeRO-Infinity 的前身。** ZeRO-Infinity 把 offload 层级从 CPU 内存扩到 NVMe，面向万亿参数；ZeRO-Offload 则专注“CPU 内存 + CPU 计算”，把 4M 通信和 8x 显存节省做扎实。
- **它和 FSDP 的 CPU offload 解决的是同一类问题。** 都是把模型状态从 GPU 搬到 CPU，区别在分片方式、调度和实现；理解 ZeRO-Offload 的数据流分析，再看 FSDP offload 会容易很多。

从方法论上看，ZeRO-Offload 的数据流分析比它的具体实现更值得带走：先按计算复杂度决定哪些计算不能下放，再按最小割决定哪些数据可以过街，最后在通信相同的解里挑显存最省的。这个框架可以用来分析 FSDP offload、ZeRO-Infinity，甚至未来的异构训练方案。

如果画一张“设备层级”图：ZeRO-1/2/3 只在 GPU 显存内部切；ZeRO-Offload 把 CPU 内存和 CPU 计算加进来；ZeRO-Infinity 再把 NVMe 加进来。层级越多，能装的模型越大，但每一层的带宽越低、调度越复杂。ZeRO-Offload 的选择是“只加一层 CPU”，把这一层的通信压到 4M，换取实现简单和效率可控。

### 什么时候值得用

适合：

- 模型状态是主要瓶颈（大 Transformer、激活相对可控）；
- 只有单卡或少量卡，买不起大集群；
- CPU 内存足够（至少 14 字节/参数），PCIe 带宽不太差；
- batch 不是特别小，或者愿意用 DPU 并做收敛验证；
- 激活能放进 GPU 剩余显存，必要时配合 checkpointing。

不适合：

- 激活是主要瓶颈（超长序列、小模型大 batch）；
- CPU 内存不足，或者 CPU 被其他任务占满；
- batch 极小且不能接受参数陈旧；
- 已经有高速互联的大集群，ZeRO-2/3 的纯 GPU 路径更简单；
- 追求单卡最大模型规模（L2L 能到 17B）或万亿参数（ZeRO-Infinity）。

## 10 | 三条贡献与三句话

论文的贡献可以归成三条：

1. **一个最优 offload 策略。** 用数据流图证明：FWD/BWD 留 GPU，g16 + 优化器状态 + 更新计算下 CPU，是 4M 通信、8x 显存节省的唯一最优解（在论文假设内）。
2. **一套可扩展的多卡设计。** 与 ZeRO-2 分片共生，让 CPU 状态不随 DP 度复制、CPU 计算并行；再与模型并行组合，单 DGX-2 节点到 70B。
3. **一组让 CPU 不拖后腿的工程。** CPU-Adam 比 PyTorch CPU 快 5–6.4 倍；DPU 用 1 步陈旧把 CPU 更新藏到 GPU 计算后面；DeepSpeed 开源，几行代码启用。

三句话总结：

- **省显存的本质是换设备，不是变魔术：** 16M 的模型状态没有消失，只是从 GPU 搬到 CPU；GPU 只留 2M 的 p16，所以省 8 倍。
- **4M 是这套设计的骨架：** 2M 梯度下传 + 2M 参数回传；梯度与反向重叠、参数与 Adam 重叠，才让 PCIe 不成为墙。
- **它的边界和它的贡献一样清楚：** 单卡 13B 需要 182GB CPU 内存和约 6GB 激活余量；小 batch 要靠 DPU；大规模集群里 ZeRO-2/3 仍可能更快。

如果把 ZeRO-Offload 放回 2021 年的语境，它的意义不是“又一个并行技巧”，而是把“大模型训练”从“必须买很多 GPU”变成“一张 GPU + 足够大的 CPU 内存也能开始”。这个“开始”有明确的代价和边界；理解这些代价，比记住 13B 这个数字更重要。

如果继续往下读，建议按三条线扩展：ZeRO-Infinity 看 NVMe 层级怎么把规模推到万亿；FSDP 看 PyTorch 原生实现怎么处理分片和 offload；activation checkpointing 看激活侧怎么和模型状态 offload 组合。三条线合起来，才是完整的“大模型训练显存工程”。

## 参考文献

1. Ren, J., Rajbhandari, S., Aminabadi, R. Y., Ruwase, O., Yang, S., Zhang, M., Li, D., and He, Y. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC 2021. arXiv:2101.06840.
2. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC 2020. arXiv:1910.02054.
3. Rajbhandari, S., Ruwase, O., Rasley, J., Smith, S., and He, Y. ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning. SC 2021. arXiv:2104.07857.
4. Wang, G., Qin, H., Jacobs, S. A., Wu, X., Holmes, C., Yao, Z., Rajbhandari, S., Ruwase, O., Yan, F., Yang, L., and He, Y. ZeRO++: Extremely Efficient Collective Communication for Large Model Training. ICLR 2024. arXiv:2306.10209.
5. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
6. Huang, Y., Cheng, Y., Bapna, A., Firat, O., Chen, D., Chen, M., Lee, H., Ngiam, J., Le, Q. V., Wu, Y., and Chen, Z. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019. arXiv:1811.06965.
7. Harlap, A., Narayanan, D., Phanishayee, A., Seshadri, V., Devanur, N., Ganger, G., and Gibbons, P. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. 2018. arXiv:1806.03377.
8. Pudipeddi, B., Mesmakhosroshahi, M., Xi, J., and Bharadwaj, S. Training Large Neural Networks with Constant Memory using a New Execution Algorithm. 2020. arXiv:2002.05645.
9. Chen, T., Xu, B., Zhang, C., and Guestrin, C. Training Deep Nets with Sublinear Memory Cost. 2016. arXiv:1604.06174.
10. Micikevicius, P., Narang, S., Alben, J., Diamos, G., Elsen, E., Garcia, D., Ginsburg, B., Houston, M., Kuchaiev, O., Venkatesh, G., and Wu, H. Mixed Precision Training. ICLR 2018. arXiv:1710.03740.
11. Kingma, D. P., and Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
12. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
13. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., and Sutskever, I. Language Models are Unsupervised Multitask Learners. OpenAI Blog, 2019.
14. Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
15. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
16. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
17. Rajpurkar, P., Zhang, J., Lopyrev, K., and Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
18. Li, S., Zhao, Y., Varma, R., Salpekar, O., Noordhuis, P., Li, T., Paszke, A., Smith, J., Vaughan, B., Damania, P., and Chintala, S. PyTorch Distributed: Experiences on Accelerating Data Parallel Training. VLDB 2020. arXiv:2006.15704.
19. Zinkevich, M., Weimer, M., Smola, A., and Li, L. Parallelized Stochastic Gradient Descent. NeurIPS 2010.
20. Shallue, C. J., Lee, J., Antognini, J., Sohl-Dickstein, J., Frostig, R., and Dahl, G. E. Measuring the Effects of Data Parallelism on Neural Network Training. JMLR 2019. arXiv:1811.03600.
21. Hildebrand, M., Khan, J., Trika, S., Lowe-Power, J., and Akella, V. AutoTM: Automatic Tensor Movement in Heterogeneous Memory Systems using Integer Linear Programming. ASPLOS 2020.
22. Huang, C.-C., Jin, G., and Li, J. SwapAdvisor: Pushing Deep Learning Beyond the GPU Memory Limit via Smart Swapping. ASPLOS 2020.
23. Peng, X., Shi, X., Dai, H., Jin, H., Ma, W., Xiong, Q., Yang, F., and Qian, X. Capuchin: Tensor-based GPU Memory Management for Deep Learning. ASPLOS 2020.
24. Rhu, M., Gimelshein, N., Clemons, J., Zulfiqar, A., and Keckler, S. W. vDNN: Virtualized Deep Neural Networks for Scalable, Memory-Efficient Neural Network Design. MICRO 2016.
25. Wang, L., Ye, J., Zhao, Y., Wu, W., Li, A., Song, S. L., Xu, Z., and Kraska, T. SuperNeurons: Dynamic GPU Memory Management for Training Deep Neural Networks. PPoPP 2018.
26. Jin, H., Liu, B., Jiang, W., Ma, Y., Shi, X., He, B., and Zhao, S. Layer-Centric Memory Reuse and Data Migration for Extreme-Scale Deep Learning on Many-Core Architectures. ACM TACO 2018.
27. Ren, J., Luo, J., Wu, K., Zhang, M., Jeon, H., and Li, D. Sentinel: Efficient Tensor Migration and Allocation on Heterogeneous Memory Systems for Deep Learning. HPCA 2020.
28. Villa, O., Stephenson, M., Nellans, D., and Keckler, S. Buddy Compression: Enabling Larger Memory for Deep Learning and HPC Workloads on GPUs. ISCA 2020.
29. Mitra, G., Johnston, B., Rendell, A., McCreath, E., and Zhou, J. Use of SIMD Vector Operations to Accelerate Application Code Performance on Low-Powered ARM and Intel Platforms. 2013.
30. Velkoski, G., Gusev, M., and Ristov, S. The Performance Impact Analysis of Loop Unrolling. MIPRO 2014.
31. Zhao, Y., Gu, A., Varma, R., Luo, L., Huang, C.-C., Xu, M., Wright, L., Shojanazeri, H., Ott, M., Shleifer, S., et al. PyTorch FSDP: Experiences on Scaling Fully Sharded Data Parallel. VLDB 2023. arXiv:2304.11277.
32. DeepSpeed Team. DeepSpeed: Extreme-Scale Model Training for Everyone. 2020.
33. DeepSpeed Team. ZeRO-Offload Tutorial. https://www.deepspeed.ai/tutorials/zero-offload/.
34. NVIDIA. Automatic Mixed Precision for Deep Learning. 2019.
35. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
