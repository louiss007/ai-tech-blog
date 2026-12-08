# ZeRO++ 论文精读：把 ZeRO-3 的 3M 通信压到 0.75M

> 逐节拆解微软 DeepSpeed 团队 2023–2024 年的论文 ZeRO++: Extremely Efficient Collective Communication for Large Model Training（ICLR 2024）
>
> 适合读者：已经知道 ZeRO/FSDP 在切什么，想知道“切完之后通信为什么贵、还能怎么省”的人

ZeRO-3 用显存换来了大模型的可训练性，也留下了一笔通信账：每个训练迭代要做两次参数 all-gather、一次梯度 reduce-scatter，按论文口径合计 3M；标准数据并行的一次梯度 all-reduce 只要 2M。在 800Gbps 的胖树集群里，这笔账还能被计算盖住；一旦跨机带宽掉到 100Gbps，或者为了让全局 batch 不爆炸而把每卡 batch 压得很小，通信就会变成墙。

ZeRO++ 没有改模型结构，也没有改优化器。它只做一件事：**把 ZeRO-3 的三次集合通信分别换掉**。前向 all-gather 用分块量化压成 INT8（qwZ）；反向 all-gather 用节点内副分片把跨机流量消掉（hpZ）；梯度 reduce-scatter 改成“先量化、两级 all-to-all、归约前恢复精度”的 qgZ。三项合起来，跨节点通信量从 3M 降到 0.75M，名义上是 4 倍。

三个数字先记住：

- **3M → 0.75M**：前向 0.5M、反向 0、梯度 0.25M；4 倍是通信量，不是端到端加速比；
- **2.16x / 2.4x / 3.3x**：384 卡 18B 的表格最高值、部分配置的峰值、RLHF 的加速；三者不是同一个实验；
- **8.9x**：hpZ 用显存换通信的代价——100B 模型、1024 卡、节点内 16 卡时，每卡模型状态从 1.56GB 涨到 14.06GB。

版本说明：本文以 ICLR 2024 的 camera-ready 版本为准，同时参考 arXiv:2306.10209v1。arXiv 初版标题是“Giant Model Training”，实验范围比 ICLR 版小；ICLR 版改名为“Large Model Training”，补上了 RLHF、A100、10GbE 和 13B/30B 的收敛实验。两版的 3M→0.75M 主账一致，但实验范围不同，引用时要说清楚用的是哪一版。下文用 `Figure N` 指论文原图，用 `图 N` 指本文的 5 张配图。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | ZeRO++: Extremely Efficient Collective Communication for Large Model Training |
| 作者 | Guanhua Wang、Heyang Qin（共同一作）、Sam Ade Jacobs、Xiaoxia Wu、Connor Holmes、Zhewei Yao、Samyam Rajbhandari、Olatunji Ruwase、Feng Yan、Lei Yang、Yuxiong He |
| 机构 | Microsoft DeepSpeed、OpenAI、Snowflake、University of Houston、University of Nevada Reno |
| 发表 | ICLR 2024；arXiv:2306.10209（2023-06-16） |
| 方法 | qwZ 分块量化 + hpZ 分层分片 + qgZ 两级 all-to-all 量化归约 |
| 实现 | DeepSpeed 开源实现，自定义量化/反量化/重排 CUDA kernel |
| 硬件 | 24 台 DGX-2、384 张 V100 32GB；InfiniBand 800Gbps；另有 32 张 A100、10GbE 集群 |
| 结果 | 跨节点通信 3M→0.75M；384 卡最高 2.16x；部分配置 2.4x；RLHF 3.3x；10GbE 最高 4x |
| 收敛 | 预训练到 13B（8/6-bit），微调到 30B（4/2-bit），loss/perplexity 与 ZeRO-3 接近 |

论文的一句话结论是：

**ZeRO-3 的通信瓶颈不在“切分”本身，而在三次集合通信都跨了节点；只要把每次通信换成“更低精度”或“更局部的层级”，就能在不改模型的前提下把跨节点字节数压到四分之一。**

先把 ZeRO-3 的三次通信摆清楚。先约定口径：论文用 M 表示一次集合通信要搬的模型数据量，FP16 下约等于 2×参数量（字节）。每个训练迭代：

| 集合通信 | 作用 | 体积 |
|---|---|---|
| 前向 all-gather 参数 | 每层算之前把完整权重取回来 | M |
| 反向 all-gather 参数 | 反向要重新取一遍权重 | M |
| 反向 reduce-scatter 梯度 | 归约梯度并按分片送回 | M |
| 合计 | 两次 gather + 一次 scatter | 3M |

标准数据并行的梯度 all-reduce 可以拆成 reduce-scatter + all-gather，各 M，合计 2M。所以 ZeRO-3 的通信量是标准 DP 的 1.5 倍；2M 与 3M 的差别，就是 ZeRO-3 常说的“通信量是 DP 的 1.5 倍”。

```text
ZeRO-3：前向 all-gather M
        + 反向 all-gather M
        + 梯度 reduce-scatter M
        = 3M
标准 DP：梯度 all-reduce = reduce-scatter M + all-gather M = 2M
```

![ZeRO-3 的三笔通信账](images/fig01-ledger.png)

*图 1：前向 all-gather、反向 all-gather、梯度 reduce-scatter 各 M；合计 3M，是标准 DP 的 1.5 倍。*

问题在于，这 3M 里有两次是“把权重从别的节点搬过来”，一次是“把梯度送到别的节点归约”。在节点内，NVLink/NVSwitch 的带宽是跨机 InfiniBand 的数倍；一旦跨机，3M 就变成了实打实的等待。

### 两个让 ZeRO-3 变慢的场景

论文把问题归结为两类场景。

**第一，低带宽集群。** 不是每个集群都有 800Gbps 的胖树。很多云环境的跨机链路只有 100Gbps 甚至 10GbE。Figure 1(a) 给了 64 卡和 384 卡在 8/4/2/1 条 IB 下的每卡吞吐：

| 带宽 | 64 卡（TFLOPs/GPU） | 384 卡（TFLOPs/GPU） |
|---|---|---|
| 8 IB（800Gbps） | 61 | 47 |
| 4 IB（400Gbps） | 57 | 40 |
| 2 IB（200Gbps） | 44 | 37 |
| 1 IB（100Gbps） | 28 | 26 |

64 卡从 800Gbps 降到 100Gbps，每卡吞吐从 61 掉到 28，约 2.2 倍；384 卡从 47 掉到 26，约 1.8 倍。模型没变，卡没变，变的是网络。

**第二，每卡 batch 太小。** 全局 batch 不能无限涨，否则收敛会变差；卡越多，分到每张卡的 token 越少。Figure 1(b) 是 18B 模型在 64/384 卡、2K/1K/512 token 下的每卡吞吐：

| 每卡 batch | 64 卡（TFLOPs/GPU） | 384 卡（TFLOPs/GPU） |
|---|---|---|
| 2K tokens | 47 | 61 |
| 1K tokens | 31 | 48 |
| 512 tokens | 16 | 28 |

384 卡从 2K 降到 512 token，每卡吞吐从 61 掉到 28，约 2.2 倍；64 卡从 47 掉到 16，约 2.9 倍。原因很直接：计算量随 token 数线性下降，通信量不随 token 数下降，通信/计算比就上去了。

可以用一个粗略的式子理解。设每卡 token 数为 T、有效带宽为 B、峰值算力为 F，忽略延迟和重叠：

```text
通信时间 ∝ 3M / B
计算时间 ∝ 6 × P × T / F        （P 为参数量，6 为前向+反向的 FLOPs/参数/token）
通信/计算 ∝ F / (B × T)         （代入 M ≈ 2P 字节，常数因子约掉）
```

模型规模 P 被约掉了。也就是说，**在固定模型下，通信/计算比只取决于带宽和每卡 token 数**；全局 batch 固定时，卡越多、每卡 token 越少，这个比值越大。这就是“小 batch 也是通信问题”的原因。

### 为什么现有压缩方法不能直接搬过来

论文在相关工作里逐条排除了几条捷径：

| 方法 | 假设 | 为什么不能直接用 |
|---|---|---|
| 1-bit SGD / 1-bit Adam / 1-bit LAMB | 需要完整的梯度或优化器状态视图 | ZeRO-3 把梯度和优化器状态切开了，每卡只有 1/P |
| 直接对 reduce-scatter 做量化 | 可以在低精度上归约 | 低精度归约会累积误差，训练精度明显下降 |
| ring/tree 上逐跳量化 | 每跳都能恢复精度 | 量化/反量化次数等于 GPU 数，延迟高、误差层层放大 |
| MiCS 式分组合复制 | 在子组内复制整个模型状态 | 显存开销比 hpZ 大；论文的 16 卡二级组下 18B 会 OOM |

ZeRO++ 的出发点就是：**不能假设模型状态是复制的，也不能在低精度上做归约；要针对 ZeRO-3 的分片结构重新设计通信。**

## 01 | 设计总览：三次通信，三把刀

ZeRO++ 的三个技术分别对准三次集合通信，互不替代：

| 集合通信 | 技术（做法） | 跨节点体积 |
|---|---|---|
| 前向 all-gather 参数 | qwZ：FP16 权重分块量化成 INT8，收到后反量化 | 0.5M |
| 反向 all-gather 参数 | hpZ：每个节点保留按节点内切分的副分片，反向只在本节点 gather | 0 |
| 反向 reduce-scatter 梯度 | qgZ：先量化，两级 all-to-all，归约前反量化 | 0.25M |
| 合计 | 三次通信各换一种 | 0.75M |

![三次通信与三把刀](images/fig02-three.png)

*图 2：qwZ 压前向 all-gather，hpZ 消掉反向 all-gather 的跨节点部分，qgZ 改梯度归约；3M 变成 0.75M。*

三个技术有一个共同点：**把“跨节点的大流量”换成“节点内的高带宽”或“更低精度的数据”。** 这不是某一个单点的技巧，而是一套分层思路：节点内多做事，跨节点少搬数据。

下面逐个别拆。

## 02 | qwZ：前向 all-gather 的分块量化

前向 all-gather 的任务是把每层权重从所有分片收集成完整权重。qwZ 的做法很直接：在发送端把 FP16 权重量化成 INT8，在接收端反量化回 FP16，再算这一层。

通信量从 M 降到 0.5M。如果量化到 6-bit，是 0.375M；4-bit 是 0.25M；2-bit 是 0.125M。论文的主账按 INT8 算，低比特作为精度实验展开。也就是说，0.75M 是“8-bit 权重 + 4-bit 梯度”的主账；权重再降到 6/4-bit，账面还能更低，但要拿精度换。

### 为什么是“分块”量化

直接对整个权重张量做 per-tensor 量化，会遇到一个问题：权重里有个别离群值，把整个张量的动态范围拉得很大，大多数值被压到很少的几个量化格子里，误差就上去了。

分块量化把每个权重张量切成小块，每块用自己的缩放系数：

```text
对每个块：scale = max(|x|) / 127
          x_q = round(x / scale)
反量化：  x' = scale × x_q
```

块越小，动态范围越局部，量化误差越小；代价是每块要多存一个 scale，元数据变多。论文在 BERT 权重上做了对比：分块量化把欧氏距离误差降低了约 3 倍；Figure 11 还扫了 1、16、64、512、2048 块，块数越多误差越小，但收益会逐渐变平。

### 精度证据

论文给了两组证据。

**预训练：** GPT-350M 和 GPT-13B 在 Pile 上训练。8-bit 非分块量化在初期就发散了，图上没有可见数据；8-bit 分块量化与 FP16 基线贴合；6-bit 分块量化在 13B 上也与基线贴合。这是“分块”比“比特数”更关键的直接证据。

**微调：** OPT-1.3B、OPT-13B、LLaMA-30B，qwZ 用 FP6/INT4/INT2，qgZ 用 INT4。4-bit 的困惑度相对 FP16 的偏差在 0.27%–1.44% 之间，取决于模型；2-bit 在小模型上会明显掉点。具体数字在“收敛”一节展开。

### 附带收益：训练完就是量化模型

qwZ 量化的是“为了通信临时 gather 出来的权重”，本地的权重分片仍然是 FP16，优化器状态也不动。所以它不会把量化误差写进长期参数里；但反过来说，这也意味着“训练完即可量化推理”只适用于那些用 qwZ 权重去推理的场景。

论文把附带收益列了三条：

- **自动量化：** 训练过程中就把权重量化到低比特，省掉 post-training quantization（PTQ）或 quantization-aware training（QAT）的一步；论文称 2-bit 微调模型可以直接拿去推理。
- **省显存：** 对冻结的权重（LoRA、多模态训练里的冻结塔），不需要长期保留 FP16 副本，可以按低比特存储，从而开更大 batch 或减少卡数。
- **省推理带宽：** 低比特权重从显存读出的数据更少，推理可能更快。

它和 QLoRA 的相似之处是“权重低比特 + 省显存”；区别是 ZeRO++ 仍然保留了 ZeRO 的权重分片，因此能支持比 QLoRA 大得多的模型。

### 代价与边界

qwZ 不是免费的：

- 量化、反量化都是额外的 kernel；如果 kernel 不够快，省下的通信时间会被算力开销吃回去。论文专门写了 CUDA kernel 和重叠调度，原因就在这里。
- 8-bit 分块是相对安全的；6-bit 在 13B 预训练上接近基线；4-bit 在微调上可用但要看模型；2-bit 只在大模型/特定任务上“可接受”，小模型会明显掉点。
- “2-bit 可直接推理”是论文的主张，但论文没有给出低比特推理的延迟、吞吐和下游任务评测；它证明的是训练侧精度，不是推理侧的产品指标。

## 03 | hpZ：用显存换掉反向 all-gather

反向 all-gather 是 ZeRO-3 里最“冤”的一次通信：前向刚把权重 gather 过来，算完就扔了；反向要算梯度，又得从别的节点再 gather 一遍。可这两个时刻之间，权重根本没有变。

hpZ 的观察是：**既然前向和反向用的是同一份权重，那就在节点内留一份副本，反向只在本节点 gather。**

### 两级分片

hpZ 把参数分成两套分片：

- **primary partition（主分片）：** 和 ZeRO-3 一样，所有模型状态在全局 P 张卡上切分；优化器更新、前向 all-gather 都按这套走。
- **secondary partition（副分片）：** 额外保留一份 FP16 权重，只在“子全局”范围（默认是一个节点，N 张卡）内切分；每个节点都有一份完整的权重副本，副本内部按 N 张卡切开。

以 64 个节点、每节点 8 张卡为例：primary 把权重切在 512 张卡上；secondary 把同样的权重切在每节点的 8 张卡上，64 个节点各有一份完整副本。每张卡多存的是“1/N 的 FP16 权重”，不是整个模型。

### 一个训练迭代怎么走

```text
前向：按 primary 分片 all-gather（跨所有 GPU）
      算完前向 → 按 secondary 分片重新切（节点内）
反向：按 secondary 分片 all-gather（只在节点内，无跨机）
      算梯度 → 按 primary 分片 reduce-scatter
更新：按 primary 分片更新参数和优化器状态
```

关键在“前向算完到反向开始”这一步：权重没变，所以可以把它从 primary 分片重排成 secondary 分片；反向需要时，只在节点内 gather。节点内走 NVLink/NVSwitch，带宽远高于跨机 IB，这次 all-gather 的跨节点流量就是 0。

单独看 hpZ，端到端通信从 3M 降到 2M，约 1.5 倍；它不解决前向 all-gather，也不解决梯度 reduce-scatter。要和 qwZ、qgZ 合起来，才有 0.75M。

### 显存账

hpZ 的代价是每张卡多存一份副分片。论文给的每卡模型状态公式是：

```text
标准 DP：  (2 + 2 + K) × M = 16M
ZeRO-3：   16M / P
hpZ：      16M / P + 2M / N
```

其中 K=12（混合精度 Adam 的优化器状态倍数），P 是全局卡数，N 是 secondary group 的卡数。论文 Figure 12 的原始写法是 `((2+2+K)M + 2αM) / P`，其中 α=P/N，化简后就是 `16M/P + 2M/N`。

以 100B 参数、P=1024、N=16 为例：

| 方案 | 每卡模型状态 | 100B 实例 |
|---|---|---|
| 标准 DP | 16M | 1.6TB |
| ZeRO-3 | 16M / P | 1.56GB |
| hpZ | 16M / P + 2M / N | 14.06GB |

计算过程：`16 × 100GB / 1024 = 1.56GB`；`2 × 100GB / 16 = 12.5GB`；合计 14.06GB。相对 ZeRO-3 是 8.9 倍，但相对标准 DP 仍然省 114 倍。论文的判断是：这点显存换来的节点内高带宽通信是划算的，因为百亿/千亿参数模型本来就装不进单卡，14GB 的额外开销可以接受。

![hpZ 两级分片](images/fig03-hpz.png)

*图 3：primary 分片负责全局切分和更新，secondary 分片只负责反向的节点内 gather；N 越大越省显存、越多跨机通信。*

### N 是一个旋钮

N 不是固定的，它控制“显存—通信”的取舍：

- **N=1：** 每张卡存完整 FP16 权重，反向的权重 all-gather 完全不用通信；显存最贵。
- **N=一个节点（8/16 卡）：** 默认配置；节点内带宽高，跨机流量为 0；显存多 2M/N。
- **N=P：** 副分片退化为全局分片，反向 all-gather 重新跨机；不再有通信收益，显存仍多 2M/P。

论文默认取节点大小，因为当前硬件的节点内带宽是跨机的数倍；如果模型大到单节点放不下副分片，可以把 N 扩到多个节点，代价是反向 all-gather 重新出现跨机流量。

### 和 MiCS 的区别

hpZ 和 MiCS 都是“分组复制、减少跨组通信”，但复制的对象不同：

| 方法 | 二级组里复制什么 | 结果 |
|---|---|---|
| MiCS | 整个模型状态（参数、梯度、优化器状态） | 显存开销大；16 卡二级组下 18B 会 OOM |
| hpZ | 只有 FP16 权重 | 显存开销小；同样 16 卡二级组能跑 18B |

论文在 4 节点、每节点 16 张 V100 上对比：18B、1K token 时，ZeRO 是 51.47 TFLOPs/GPU，hpZ 是 52.42，MiCS 直接 OOM；18B、2K token 时，ZeRO 60.94，hpZ 61.44，MiCS 仍然 OOM。hpZ 的吞吐和 ZeRO 接近，但多出来的显存换来了反向的节点内通信。

### 代价与边界

- **显存不是免费的：** 8.9 倍是 100B/1024/16 这个具体配置的结果；P 或 N 变了，比例会变。显存紧张的集群要先算这笔账。
- **模型要能放进一个节点：** 默认 N=节点，意味着单节点显存要装得下完整 FP16 权重；装不下就得扩 N，跨机通信又会回来。
- **只消掉反向的跨节点 all-gather：** 前向 all-gather 仍然是全局的；primary 副本和优化器状态仍然按全局分片更新。
- **副分片要维护：** 前向之后要重排，反向之后要回收；这是一次额外的显存写和重排开销，论文用实现优化把它压低了，但不是零。

## 04 | qgZ：把 reduce-scatter 改成两级 all-to-all

梯度归约是三者里最难的一个。权重可以“少传一点”，梯度却要“加起来”；如果在低精度上直接 reduce，误差会随着归约累积。

### 朴素做法：ring 上逐跳量化

最直接的做法是在现有 ring reduce-scatter 的每一跳注入量化和反量化：

```text
收到上一个 GPU 的梯度 → 反量化 → 本地归约
→ 再量化 → 发给下一个 GPU
```

这样确实能省带宽，但有两个问题：

- **量化/反量化次数等于 GPU 数 n。** 每一跳都要 Q/D，延迟随规模线性增长。
- **误差层层累积。** 每一跳都在低精度上做一次归约，n 跳之后误差被放大 n 次。

树形集合通信（如 Blink）能把顺序 kernel 数从 n 降到 log(n)，但“多跳低精度归约”的精度问题仍然存在。

### 1-hop all-to-all：只量化一次

qgZ 干脆放弃 ring，改成 all-to-all：

```text
量化一次 → all-to-all → 反量化 → 在 FP16 上本地归约
```

每个 GPU 把自己的梯度切片发给所有 GPU；收到后先反量化，再做高精度归约。量化/反量化次数从 n 降到 1，延迟和误差累积都解决了。

但 1-hop 有一个新问题：**跨节点流量反而变大了。** 设模型数据量为 M、每节点 N 张卡、量化压缩比为 Z：

```text
ring reduce-scatter 的跨节点量：M
1-hop all-to-all 的跨节点量：每卡向其他节点发 M/Z
                            每节点 N × M/Z
```

因为 all-to-all 是“每张卡对其他每个节点都发一份”，压缩后的 M/Z 乘以 N 张卡，跨机流量反而比原来的 M 大。Z=4 时，N×M/4 仍然可能大于 M。

### 2-hop all-to-all：先节点内，再跨节点

解决办法是分层：先做节点内 all-to-all，把每卡的数据量从 M/Z 降到 M/(Z×N)，再做跨节点 all-to-all。节点内归约完要再量化一次，跨节点发的仍是压缩数据。

```text
第一步（节点内）：每卡 M/Z → all-to-all → 反量化 → 归约 → 再量化
                  每卡只剩 M/(Z×N)
第二步（跨节点）：每卡发 M/(Z×N)
                  每节点 N × M/(Z×N) = M/Z
```

这样跨节点量是 M/Z；INT4 时 Z=4，就是 0.25M。代价是总通信量增加了（一次节点内、一次跨节点），但节点内走 NVLink/NVSwitch，开销可以忽略；真正贵的跨节点部分被压下去了。

![qgZ 的两级 all-to-all](images/fig04-qgz.png)

*图 4：ring 逐跳量化有 n 次 Q/D；1-hop 只量化一次但跨节点量爆成 N×M/Z；2-hop 先在节点内归约，再跨节点，跨节点量回到 M/Z。*

### 梯度错位与切片重排

2-hop 还有一个实现坑：all-to-all 之后，梯度的“落位”会错。

论文用 2 台机器、每台 2 张卡举例。每张卡先把梯度切成 4 片，做节点内 all-to-all：

- G0 拿到第 1、2 片的局部归约结果；
- G1 拿到第 3、4 片；
- G2 拿到第 1、2 片，G3 拿到第 3、4 片。

但 G1 本来应该持有第 2 片，G2 应该持有第 3 片；跨节点 all-to-all 之后，G1 和 G2 的梯度就错位了。

修正方法是在节点内 all-to-all 之前，先交换第 2、3 片的顺序。这样 G1 拿到第 2 片、G2 拿到第 3 片；跨节点 all-to-all 之后，所有卡都落在正确的位置，不需要再换一次。一般的映射是：

```text
before: [0, 1, 2, 3, ..., YX-3, YX-2, YX-1]
after:  [0, X, 2X, ..., (Y-1)X, 1, X+1, ..., YX-1]
```

其中 X 是每节点 GPU 数，Y 是节点数。直白地说：把“按节点连续”的切片顺序，重排成“先跨节点、再节点内”的顺序；这样两级的 all-to-all 各归约一次，最终每张卡拿到自己该拿的那一片。

### 精度设计：量化只发生在通信里

qgZ 的精度关键不是“INT4 有多准”，而是“归约发生在什么精度上”：

- 发送前量化到 INT4/INT8；
- 收到后先反量化回 FP16；
- 在 FP16 上做归约；
- 本地的权重分片和优化器状态始终是 FP16/FP32，不参与量化。

所以误差只来自“通信前的量化”，不会在归约里逐层累积。这和“直接在 INT4 上 reduce”是两件事。论文还用理论工作（QSGD 等）说明：小的梯度扰动不影响 O(1/√T) 的收敛阶；但它没有做误差反馈（error feedback），并把它列为未来工作。

### 重叠与 kernel

qgZ 的两级 all-to-all 有一个天然的串行依赖：跨节点要等节点内做完。朴素实现会让节点内和跨节点链路轮流空闲。论文的做法是把梯度张量切块，做 2-stage pipeline：第 1 块做节点内时，第 2 块可以准备跨节点；反之亦然。

切块又会影响切片重排：pipeline 阶段越多，切片越细，重排的映射也越复杂。论文给了通用的重排算法（Algorithm 2），把 stages、nodeSize、nodes 作为参数，覆盖有/无 pipeline 的情况。

kernel 方面，论文做了两件事：

- **量化/反量化库：** 16B 对齐、向量化访存、指令级并行，尽量跑满显存带宽；块大小调到能铺满 SM，同时在寄存器里缓存未量化的值。
- **融合：** 把 tensor reshape 和量化融成一个 kernel；把反量化、归约、再量化融成一个 kernel；qgZ 里的总显存流量因此降了 9 倍。

## 05 | 通信账：3M 到 0.75M

把三项合起来，得到论文的核心表：

| 集合通信 | ZeRO-3 → ZeRO++ | 手段 |
|---|---|---|
| 前向 all-gather 参数 | M → 0.5M | qwZ：INT8 分块量化 |
| 反向 all-gather 参数 | M → 0 | hpZ：节点内副分片 |
| 反向 reduce-scatter 梯度 | M → 0.25M | qgZ：INT4 + 两级 all-to-all |
| 合计 | 3M → 0.75M | 4x |

```text
3M → 0.5M + 0 + 0.25M = 0.75M
```

这个账有三条重要的注释。

**第一，0.75M 是跨节点体积。** 论文明确说，节点内通信走 NVLink/NVSwitch，带宽高，所以在算账时忽略；表中的 M 是跨节点部分。hpZ 的“0”是“跨节点 all-gather 为 0”，不是“反向完全不通信”——节点内还要 all-gather。qgZ 的 2-hop 也增加了一次节点内 all-to-all，总流量其实是增加的，只是节点内便宜。

**第二，0.75M 已经低于标准 DP 的 2M。** ZeRO-3 原本是 3M，比 DP 多 1M；ZeRO++ 把它压到 0.75M，比 DP 还少 1.25M。代价是 hpZ 的显存和量化/反量化的算力。这个对比很有意思：ZeRO++ 不是“把 ZeRO 的额外开销补回来”，而是“在通信上反超 DP”。

**第三，4x 是字节数，不是端到端时间。** 如果训练是纯带宽 bound，3M→0.75M 最多对应 4x；实际还有计算、节点内通信、量化 kernel、反量化、归约、负载不均、all-to-all 的延迟。所以论文的端到端加速比在 1.0x–4x 之间，取决于配置；这一点后面会用实验展开。

## 06 | 实现：让账面上的 4x 变成墙上的 2x

通信量省了 4 倍，不等于训练快 4 倍。论文花了很大篇幅讲实现，核心是两条：重叠和 kernel。

### 权重 all-gather 的重叠

qwZ 的量化如果串在通信前面，就会变成“先算 Q，再通信”，通信和算力轮流空转。论文的做法是：

- 跟踪模型层的执行顺序，知道下一层什么时候要取权重；
- 保证量化 kernel 是异步的：不阻塞、不做隐式同步（比如 tensor concatenation）；
- 当前层在通信时，下一层的量化在另一个 CUDA stream 上同时跑；下一层要用时再同步。

这样量化的开销被当前层的通信时间盖住。注意这不是“把量化变没”，而是“把量化藏到通信窗口里”；如果通信本身很短，或者量化很慢，还是会被暴露出来。

### 梯度通信的重叠

qgZ 的两级 all-to-all 也有同样的问题：节点内和跨节点互相等待。论文把梯度张量切成 chunk，做 2-stage pipeline：

```text
chunk 1：节点内 all-to-all → 跨节点 all-to-all
chunk 2：       节点内 all-to-all → 跨节点 all-to-all
          （chunk 2 的节点内与 chunk 1 的跨节点重叠）
```

这样节点内链路和跨节点链路尽量同时忙。代价是需要更细的切片和更复杂的重排；论文用通用重排算法解决。

### kernel 优化的收益

论文在 18B 模型、64 张 V100 上做了 kernel 消融（Table 3）：

| 配置（Q=量化 kernel，F=融合 kernel） | TFLOPs/GPU | 相对基线 |
|---|---|---|
| ZeRO-3 基线 | 15 | 1.00x |
| ZeRO++（Q 否，F 否） | 19.73 | 1.32x |
| ZeRO++（Q 否，F 是） | 21.6 | 1.44x |
| ZeRO++（Q 是，F 否） | 31.40 | 2.09x |
| ZeRO++（Q 是，F 是） | 36.16 | 2.41x |

这组数字说明两件事：

- 不做优化 kernel，只把算法换掉，吞吐从 15 到 19.73，约 1.32x；4x 通信量并没有自动变成 4x 吞吐。
- 优化量化 kernel 的贡献最大：从 19.73 到 31.40，约 1.59x；融合再贡献到 36.16。论文说量化 kernel 相对 PyTorch 量化有 1.67x 的端到端加速，融合有 1.15x。

也就是说，**ZeRO++ 的 4x 通信账，必须配上“能量化得足够快”的 kernel，才能在墙上兑现。** 这是这篇论文作为系统论文，而不是纯算法论文的关键。

## 07 | 评测：384 张 V100 上的结果

### 设置

| 项目 | 配置 |
|---|---|
| 集群 | 24 台 DGX-2，每台 16 张 V100 SXM3 32GB，共 384 张 |
| 互联 | InfiniBand + NVIDIA SHARP；8 条 IB 合计 800Gbps，可降到 1/2/4 条 |
| 基线 | ZeRO-3（DeepSpeed） |
| 模型 | GPT/OPT/LLaMA 风格，18B/49B/91B/138B；18B 做扩展性 |
| 每卡 batch | 1K / 2K tokens；10GbE 实验另加 512 |
| 峰值口径 | V100 FP16 峰值 120 TFLOPs；峰值利用率 = 实测 TFLOPs / 120 |
| 额外平台 | 32 张 A100；64 张 V100 的 10GbE 集群 |

### 扩展性：18B，64→384 卡

Figure 6 的 18B 结果（按柱读数，TFLOPs/GPU）：

| 场景 | ZeRO-3 → ZeRO++ | 倍数 |
|---|---|---|
| 1 IB，1K tokens | 14 → 31 | 2.21x |
| 1 IB，2K tokens | 26 → 46 | 1.77x |
| 8 IB，1K tokens | 31 → 38 | 1.23x |
| 8 IB，2K tokens | 47 → 54 | 1.15x |

低带宽下，1K token 的加速最明显：14→31，约 2.2x；2K token 是 26→46，约 1.8x。高带宽下，增益缩到 1.15–1.23x——不是算法变弱了，而是通信不再是唯一瓶颈，计算和节点内通信占了更大比例。

论文正文在这里写的是“30% 和 38.3% 峰值、最高 2.4x”，与 Figure 6 的 384 卡柱读数（31/120≈25.8%，46/120≈38.3%）略有出入；2.4x 对应的是 64 卡 1K 的 15→36。引用时最好把“64 卡的 2.4x”和“384 卡的 2.16x”分开说。

### 不同模型规模：18B–138B

Table 1(a) 是 384 张 V100、1 条 IB 的结果（TFLOPs/GPU）：

| 模型 · batch | ZeRO-3 → ZeRO++ | 倍数 |
|---|---|---|
| 138B · 2K | 19.96 → 37.90 | 1.90x |
| 138B · 1K | 11.25 → 21.81 | 1.94x |
| 91B · 2K | 19.99 → 38.06 | 1.90x |
| 91B · 1K | 11.27 → 21.93 | 1.95x |
| 49B · 2K | 20.06 → 38.08 | 1.90x |
| 49B · 1K | 11.27 → 21.95 | 1.95x |
| 18B · 2K | 25.98 → 46.40 | 1.79x |
| 18B · 1K | 14.15 → 30.57 | 2.16x |

8 条 IB（800Gbps）时：

| 模型 · batch | ZeRO-3 → ZeRO++ | 倍数 |
|---|---|---|
| 138B · 2K | 47.55 → 55.30 | 1.16x |
| 138B · 1K | 34.19 → 44.38 | 1.30x |
| 91B · 2K | 47.74 → 56.26 | 1.18x |
| 91B · 1K | 34.49 → 44.36 | 1.29x |
| 49B · 2K | 48.05 → 56.24 | 1.17x |
| 49B · 1K | 34.54 → 44.46 | 1.29x |
| 18B · 2K | 47.31 → 53.65 | 1.13x |
| 18B · 1K | 31.27 → 37.87 | 1.21x |

规律很清楚：**batch 越小、带宽越低，加速越大。** 1K token 的倍数普遍高于 2K；1 IB 的倍数普遍高于 8 IB。18B 的 2K 只有 1.79x，因为它的每卡 batch 相对计算量更大，通信占比更低；18B 的 1K 能到 2.16x，是因为通信占比更高。

Table 1 的 camera-ready 版本把“加速倍数”写成了“90%”“94%”这样的百分数；它表示“吞吐提高 90%”，等价于 1.90x，不是 0.90x。读表时要换算。

### A100 和 10GbE

论文还在 32 张 A100 上做了验证（Table 1(b)）：

| 场景 | ZeRO-3 → ZeRO++ | 倍数 |
|---|---|---|
| 18B · 2K · 1 IB | 64.99 → 111.66 | 1.72x |
| 18B · 1K · 1 IB | 34.52 → 65.20 | 1.89x |
| 18B · 2K · 4 IB | 134.65 → 134.94 | 1.002x |
| 18B · 1K · 4 IB | 85.16 → 93.12 | 1.09x |

A100 的绝对吞吐更高，但规律一样：低带宽有 1.7–1.9x，高带宽 2K 只剩 0.2%——说明 4 IB 的 A100 上，通信已经不是主要瓶颈，ZeRO++ 没有多少可省的空间。

10GbE 的结果更能说明问题（Table 8，64 张 V100）：

| 模型 · batch | ZeRO-3 → ZeRO++ | 倍数 |
|---|---|---|
| 18B · 2K | 9.72 → 31.94 | 3.29x |
| 18B · 1K | 4.98 → 19.16 | 3.85x |
| 18B · 512 | 2.51 → 10.03 | 4.00x |
| 7.5B · 2K | 10.07 → 24.51 | 2.43x |
| 7.5B · 1K | 4.81 → 15.90 | 3.31x |
| 7.5B · 512 | 2.48 → 7.32 | 2.95x |

18B 的 2K 是 9.72→31.94（3.29x）；512 token 是 2.51→10.03（4.00x）。论文说“最高 4x”，这个 4x 就是 10GbE 上最通信受限的配置。带宽越低，越接近“4x 通信量”的理论上限；这也反过来证明，前面的 1.1–1.3x 不是算法上限，而是瓶颈已经转移。

### 降低带宽门槛

Figure 7 比较了“2 条 IB 的 ZeRO++”与“8 条 IB 的 ZeRO-3”：

- 18B、2K token：ZeRO++ 在 200Gbps 下达到 41.6% 峰值，ZeRO-3 在 800Gbps 下是 39.1%；4 倍低的带宽，反而略高。
- 138B、2K token：论文说两者都达到 40% 峰值，但 Figure 7 的柱读数显示 2 IB 的 ZeRO++ 约 40 TFLOPs、8 IB 基线约 48 TFLOPs；这里读图与正文有出入，引用时保留论文口径。

这个结果的意义是：**ZeRO++ 降低的不是“训练大模型的最低卡数”，而是“训练大模型的最低跨机带宽”。** 对云上租用普通以太网节点的团队，这比单纯的吞吐数字更有价值。

### RLHF：3.3x

RLHF 的负载和预训练不同：它一边训练、一边生成，生成阶段也要走通信。论文在 RLHF 的第 3 步（训练与生成都有）测了吞吐（Figure 8）：

| 模型 | 64 GPU | 128 GPU |
|---|---|---|
| Llama-2-70B | 3.28x | 2.03x |
| OPT-30B | 2.98x | 1.80x |

论文正文写“3.3x 和 2.97x”，Figure 8 的柱读数是 3.28x 和 2.98x；差异来自四舍五入。这个 3.3x 不是“预训练加速 3.3x”，而是“RLHF 在 64 卡、8 IB 下的加速”；卡数翻到 128 后，加速降到 2.03x/1.80x，因为每卡 batch 和通信占比都变了。

![不同场景的加速比](images/fig05-speedup.png)

*图 5：10GbE 上可到 4x，RLHF 约 3.3x，1 IB 预训练 1.8–2.2x，8 IB 只剩 1.1–1.3x；同一套技术，瓶颈越硬收益越大。*

## 08 | 收敛：省下的通信有没有伤模型

通信优化最怕“吞吐上去了，模型废了”。论文从预训练和微调两条线做了收敛评估。

### 预训练

GPT-350M 和 GPT-13B 在 Pile 上训练，比较 ZeRO-3、8-bit 分块 qwZ、8-bit 非分块 qwZ、6-bit 分块 qwZ：

| 实验 | 量化方式 | 结果 |
|---|---|---|
| GPT-350M | 8-bit 非分块 | 初期发散，图上无数据 |
| GPT-350M | 8-bit 分块 | 与 FP16 基线贴合 |
| GPT-13B | 8-bit 分块 | 与 FP16 基线贴合 |
| GPT-13B | 6-bit 分块 | 与 FP16 基线贴合 |

这组结果最重要的信息不是“8-bit 够用”，而是“**分块**才够用”。同样是 8-bit，非分块在 350M 上就发散了；分块把动态范围局部化，才把误差压到可训练的范围。

看原始数字，GPT-350M 在 23400 步：FP16 验证 loss 2.220746，INT8 是 2.246421，差约 1.2%；GPT-13B 同一阶段 FP16 2.181079，INT8 2.184269，差约 0.15%。曲线是贴合的，但不是逐位相同；“贴合”要理解为趋势一致，而不是无损。

### 微调

OPT-1.3B、OPT-13B、LLaMA-30B 在开源指令数据上微调，qwZ 用 FP6/INT4/INT2，qgZ 用 INT4，指标是困惑度（越低越好）：

| 模型 · 精度 | 困惑度 | 相对 FP16 |
|---|---|---|
| OPT-1.3B · FP16 | 1.804 | — |
| OPT-1.3B · 6-bit | 1.809 | +0.3% |
| OPT-1.3B · 4-bit | 1.830 | +1.4% |
| OPT-1.3B · 2-bit | 2.218 | +23.0% |
| OPT-13B · FP16 | 1.698 | — |
| OPT-13B · 6-bit | 1.705 | +0.4% |
| OPT-13B · 4-bit | 1.705 | +0.4% |
| OPT-13B · 2-bit | 1.809 | +6.5% |
| LLaMA-30B · FP16 | 1.490 | — |
| LLaMA-30B · 6-bit | 1.500 | +0.7% |
| LLaMA-30B · 4-bit | 1.494 | +0.3% |
| LLaMA-30B · 2-bit | 1.544 | +3.6% |

论文的结论是“4-bit 只有 0.27%–0.41% 的偏差”。这个区间对应的是 OPT-13B（+0.4%）和 LLaMA-30B（+0.3%）；OPT-1.3B 的 4-bit 是 +1.4%，不在这个区间里。2-bit 的差异更大：LLaMA-30B +3.6%，OPT-13B +6.5%，OPT-1.3B +23%。所以“2-bit 可接受”要看模型规模和任务，不能一概而论。

### 为什么量化没有伤到长期参数

论文特别解释了 ZeRO 的结构：ZeRO 里有两类权重。

- **临时权重：** 为了算某一层，从所有 GPU all-gather 出来的完整权重；算完就丢。
- **本地权重分片：** 长期保存、每次 optimizer step 更新的那一份。

qwZ 只量化“临时权重”，本地分片始终是 FP16，所以量化误差不会写进永久参数；梯度是从量化后的临时权重算出来的，会有小误差，但本地分片本身不带量化误差，误差不会随着通信跳数累积。这是 ZeRO++ 能在低比特下保持收敛的结构性原因。

### 收敛证据的边界

- 预训练只到 13B，微调只到 30B；没有 100B+ 的收敛实验。
- 指标是 loss/perplexity，没有下游任务、RLHF 奖励质量、长上下文能力的系统评测。
- GPT-13B 的 Pile 训练步数有限，不是完整训练；曲线贴合说明“没有明显跑偏”，不等于“训到收敛终点完全一致”。
- 没有用 error feedback；论文把它列为未来工作，并认为对 1-bit/2-bit 和小模型可能有帮助。

## 09 | 边界：这篇论文没解决什么

把论文自己的说明和读表时能看到的问题放在一起，有十六条需要记住。

**第一，4x 是跨节点字节数，不是端到端加速比。** 0.75M 不含节点内通信；qgZ 的 2-hop 总流量其实增加了；量化/反量化、归约、all-to-all 的延迟都没有算进这 4x。墙上的加速比是 1.0x–4x。

**第二，2.16x、2.4x、3.3x 不是同一个实验。** 2.16x 是 384 卡、18B、1 IB、1K token（Table 1）；2.4x 是 64 卡、18B、1 IB、1K token（Figure 6 的 15→36），论文正文把它写到了 384 卡，但 384 卡的柱读数是 14→31，约 2.2x；3.3x 是 RLHF、Llama-2-70B、64 卡；10GbE 的最高加速是 4x。引用时必须带配置。

**第三，“最高 2.4x”与“384 卡 2.16x”的口径要分开。** 论文摘要说“384 卡 scale 下最高 2.16x”，引言说“10–138B 最高 2.4x”；前者对应 Table 1，后者对应 Figure 6 的 64 卡点。两个数都真实，但不是同一件事。

**第四，基线是 ZeRO-3，不是 ZeRO-1/2，也不是 DDP。** ZeRO-1/2 的通信量本来就低，ZeRO++ 的收益会小很多；DDP 没有参数 all-gather，也不适用这套账。论文的对比对象是“大模型场景下最常用的 ZeRO-3”。

**第五，hpZ 用显存换通信，代价是 8.9x。** 100B/1024/16 的例子里，每卡模型状态从 1.56GB 涨到 14.06GB；P 或 N 变了，比例会变。显存紧的集群要先算这笔账，不能只看“反向 0 通信”。

**第六，hpZ 的 0 只是跨节点。** 节点内还要 all-gather；primary 副本和优化器状态仍按全局分片更新；副分片要重排、要维护。它消掉的是“反向 all-gather 的跨机部分”，不是“反向 all-gather 本身”。

**第七，qgZ 依赖 all-to-all 友好的拓扑。** 论文的集群是 DGX-2 + InfiniBand + SHARP 的胖树，all-to-all 有足够带宽；在 oversubscribed、环状或跨域链路上，all-to-all 的“每卡对多卡”模式可能比 ring 更差。换拓扑要先做小规模验证。

**第八，4x 账忽略了节点内通信。** qgZ 的 2-hop 增加了一次节点内 all-to-all；hpZ 的反向 all-gather 也还在节点内。总字节数不是“全网下降 4 倍”，而是“跨节点下降 4 倍”；节点内带宽不够时，收益会被吃掉。

**第九，量化精度是分级的。** 8-bit 分块是安全区；8-bit 非分块会发散；6-bit 在 13B 预训练上接近基线；4-bit 在微调上可用，但 OPT-1.3B 的 4-bit 已经 +1.4%；2-bit 只在大模型上“可接受”，小模型会明显掉点。不要把“8-bit 的结论”外推到 2-bit。

**第十，“训练完即可量化推理”有条件。** 只有 qwZ 的权重是量化过的；qgZ 的梯度不会存成 INT4；低比特推理还需要相应的 kernel 和运行时支持。论文没有给低比特推理的延迟/吞吐评测，这个收益是“结构性可能”，不是“已测指标”。

**第十一，收敛证据的范围有限。** 预训练 13B、微调 30B；没有 100B+；没有下游任务、RLHF 质量、长上下文；GPT-13B 的训练步数也有限。它证明“没有明显伤收敛”，不证明“所有规模、所有任务都无损”。

**第十二，Table 1 的百分数列要换算。** camera-ready 的 Speedup 列写“90%”“94%”，含义是“吞吐提高 90%/94%”，即 1.90x/1.94x；不是 0.90x。正文用 x 倍数，表里用百分比，读的时候要统一。

**第十三，引言说 10–138B，主表从 18B 开始。** 10B 的结果没有在主表出现；引用“10–138B”时，最好说明这是论文的总体范围，具体表格覆盖 18B/49B/91B/138B。

**第十四，384 卡是最大评测规模。** 论文的愿景是 trillion-level，但没有 1T 实验；1T 的通信/显存账是外推，不是实测。不要把它当成“已经训了 1T”。

**第十五，ZeRO++ 不省激活和优化器状态。** 它只改通信；ZeRO-3 的激活内存、优化器状态、临时缓冲仍然要占。它也不替代 TP/PP；在极端规模下，3D 并行仍然有用。ZeRO++ 可以和 TP/PP 组合，但论文没有系统评测组合场景。

**第十六，没有讨论容错和弹性。** 384 卡训练几天到几周，节点故障是常态；all-to-all 对慢节点和链路抖动更敏感。论文的评测是理想集群上的吞吐，不是生产环境的可用性。

## 10 | 和相邻工作的位置

把 ZeRO++ 放回 2023–2024 年的系统版图，它站在几条线的交叉点。

**ZeRO 家族。** ZeRO-1/2/3 解决“模型状态怎么切”；ZeRO-Offload/Infinity 把状态进一步放到 CPU/NVMe；ZeRO++ 不改变切分，只优化切分之后的通信。它假设你已经用了 ZeRO-3，并且跨节点通信是瓶颈。

**FSDP / HSDP / MiCS。** 这些工作也在做“分片 + 分层复制”。HSDP 在节点内分片、节点间复制；MiCS 把集群分成子组，在子组内分片、子组间复制。hpZ 和它们相似，但只复制 FP16 权重，不复制梯度/优化器状态，所以显存开销小得多；代价是它只解决反向 all-gather，不解决前向和梯度。

**量化通信。** QSGD、1-bit SGD、1-bit Adam、1-bit LAMB、error feedback 都在做“用低精度换带宽”。它们大多假设模型状态是复制的，或者需要在优化器层面做误差补偿；ZeRO-3 把状态切开了，这些假设不成立。ZeRO++ 的 qgZ 选择“通信量化、归约前恢复”，避开了低精度归约的误差累积；它没有用 error feedback，论文认为两者正交，可以叠加。

**量化本身。** 分块量化来自 8-bit Optimizers、ZeroQuant、Q-BERT 这一线；离群值处理有 outlier channel splitting；PTQ 有 GPTQ；QLoRA 把“低比特权重 + 省显存”用在微调上。qwZ 的差异是“在 ZeRO 的 all-gather 路径上量化临时权重”，所以它既能省通信，又不会把误差写进长期参数；附带效果是训练完的权重天然低比特。

**集合通信。** ring、tree、Blink 这些工作优化的是“单个 collective 怎么跑得快”；ZeRO++ 优化的是“哪一次 collective 需要跨节点、能不能换成节点内或低精度”。它依赖 NCCL/SHARP 的底层实现，但算法层的账可以独立看。

一句话定位：**ZeRO++ 不是新的并行策略，而是 ZeRO-3 的通信层；它把“分片后的通信”当成一等公民，用分层和量化把跨节点流量压下来。**

## 11 | 结论：ZeRO++ 留下了什么

把论文放回它要解决的问题，贡献可以概括为三条。

**第一，一笔以“集合通信”为单位的账。** 3M = 前向 all-gather M + 反向 all-gather M + 梯度 reduce-scatter M。这个拆法比“通信量是 DP 的 1.5 倍”更具体：它告诉你哪一次通信最贵、哪一次可以消掉、哪一次必须跨节点。后面所有优化都是对着这三笔账做的。

**第二，三种“分层”手段。** qwZ 把精度分层（FP16 算、INT8 传）；hpZ 把范围分层（全局 primary、节点内 secondary）；qgZ 把归约分层（节点内先归约、跨节点再归约）。三者不是三个孤立的 trick，而是同一个思想的三次应用：**节点内多做事，跨节点少搬数据。**

**第三，一次系统级的兑现。** 4x 通信量不会自动变成 4x 吞吐；没有自定义量化 kernel、没有通信/计算重叠、没有 pipeline，算法账只能停在纸上。论文用 15→36.16 TFLOPs/GPU 的消融说明：系统实现本身就是贡献的一部分。

如果只记三句话：

1. **ZeRO-3 的通信账是 3M**：两次参数 all-gather、一次梯度 reduce-scatter，每次 M；标准 DP 是 2M。
2. **ZeRO++ 把它压到 0.75M**：前向 INT8 量化 0.5M、反向节点内副分片 0、梯度 INT4 两级 all-to-all 0.25M；4x 是跨节点字节数。
3. **收益取决于瓶颈**：10GbE 可到 4x，1 IB 约 1.8–2.2x，8 IB 约 1.1–1.3x，RLHF 约 3.3x；高带宽、大 batch 下不要期待线性加速。

用一句话收束：

**ZeRO++ 的真正贡献，不是“又省了 4 倍通信”，而是把 ZeRO-3 的通信从“一个必须整体承受的开销”，拆成了三次可以分别用精度、范围和层级去谈判的集合通信。**

### 什么时候值得用

| 场景 | 判断 |
|---|---|
| 跨机只有 100Gbps 或 10GbE，per-GPU batch 小 | 收益最大，优先试 |
| 800Gbps 以上胖树，batch 较大 | 预期 1.1–1.3x；先确认通信是瓶颈 |
| RLHF / 训练与生成交替 | 收益可达 3x 量级，值得测 |
| 显存紧、单节点放不下副分片 | hpZ 可能不适用，或要把 N 调大 |
| 需要 2-bit 小模型 | 精度风险高，先做收敛与下游评测 |
| 拓扑不是胖树 / all-to-all 不友好 | qgZ 收益要打问号，先小规模验证 |

## 参考文献

1. Wang, G., Qin, H., Jacobs, S. A., Wu, X., Holmes, C., Yao, Z., Rajbhandari, S., Ruwase, O., Yan, F., Yang, L., and He, Y. ZeRO++: Extremely Efficient Collective Communication for Large Model Training. ICLR 2024. arXiv:2306.10209.
2. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC 2020. arXiv:1910.02054.
3. Rajbhandari, S., Ruwase, O., Rasley, J., Smith, S., and He, Y. ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning. SC 2021. arXiv:2104.07857.
4. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC 2021. arXiv:2101.06840.
5. Zhao, Y., Gu, A., Varma, R., Luo, L., Huang, C.-C., Xu, M., Wright, L., Shojanazeri, H., Ott, M., Shleifer, S., Desmaison, A., Balioglu, C., Damania, P., Chauhan, G., Li, Y., and Li, S. PyTorch FSDP: Experiences on Scaling Fully Sharded Data Parallel. VLDB 2023. arXiv:2304.11277.
6. Zhang, Z., Zheng, S., Wang, Y., Chiu, J., Karypis, G., Chilimbi, T., Li, M., and Jin, X. MiCS: Near-linear Scaling for Training Gigantic Model on Public Cloud. 2022. arXiv:2205.00119.
7. Smith, S., Patwary, M., Norick, B., LeGresley, P., Rajbhandari, S., Casper, J., Liu, Z., Prabhumoye, S., Zerveas, G., Korthikanti, V., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model. 2022. arXiv:2201.11990.
8. Narayanan, D., Shoeybi, M., Casper, J., LeGresley, P., Patwary, M., Korthikanti, V., Vainbrand, D., Kashinkunti, P., Bernauer, J., Catanzaro, B., Phanishayee, A., and Zaharia, M. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC 2021. arXiv:2104.04473.
9. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
10. Huang, Y., Cheng, Y., Bapna, A., Firat, O., Chen, D., Chen, M., Lee, H., Ngiam, J., Le, Q. V., Wu, Y., and Chen, Z. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019. arXiv:1811.06965.
11. Narayanan, D., Harlap, A., Phanishayee, A., Seshadri, V., Devanur, N., Ganger, G., and Gibbons, P. PipeDream: Generalized Pipeline Parallelism for DNN Training. SOSP 2019.
12. Seide, F., Fu, H., Droppo, J., Li, G., and Yu, D. 1-bit Stochastic Gradient Descent and its Application to Data-Parallel Distributed Training of Speech DNNs. Interspeech 2014.
13. Tang, H., Gan, S., Awan, A. A., Rajbhandari, S., Li, C., Lian, X., Liu, J., Zhang, C., and He, Y. 1-bit Adam: Communication Efficient Large-Scale Training with Adam's Convergence Speed. ICML 2021. arXiv:2102.02888.
14. Li, C., Awan, A. A., Tang, H., Rajbhandari, S., and He, Y. 1-bit LAMB: Communication Efficient Large-Scale Large-Batch Training with LAMB's Convergence Speed. 2021. arXiv:2104.06069.
15. Alistarh, D., Grubic, D., Li, J., Tomioka, R., and Vojnovic, M. QSGD: Communication-Efficient SGD via Gradient Quantization and Encoding. NeurIPS 2017.
16. Dettmers, T., Lewis, M., Shleifer, S., and Zettlemoyer, L. 8-bit Optimizers via Block-wise Quantization. ICLR 2022.
17. Dettmers, T., Pagnoni, A., Holtzman, A., and Zettlemoyer, L. QLoRA: Efficient Finetuning of Quantized LLMs. 2023. arXiv:2305.14314.
18. Frantar, E., Ashkboos, S., Hoefler, T., and Alistarh, D. GPTQ: Accurate Post-Training Quantization for Generative Pre-trained Transformers. 2022. arXiv:2210.17323.
19. Yao, Z., Aminabadi, R. Y., Zhang, M., Wu, X., Li, C., and He, Y. ZeroQuant: Efficient and Affordable Post-Training Quantization for Large-Scale Transformers. NeurIPS 2022.
20. Shen, S., Dong, Z., Ye, J., Ma, L., Yao, Z., Gholami, A., Mahoney, M. W., and Keutzer, K. Q-BERT: Hessian Based Ultra Low Precision Quantization of BERT. AAAI 2020.
21. Zhao, R., Hu, Y., Dotzel, J., De Sa, C., and Zhang, Z. Improving Neural Network Quantization without Retraining using Outlier Channel Splitting. ICML 2019.
22. Wang, G., Venkataraman, S., Phanishayee, A., Thelin, J., Devanur, N. R., and Stoica, I. Blink: Fast and Generic Collectives for Distributed ML. MLSys 2020.
23. NVIDIA. NVIDIA Collective Communications Library (NCCL). 2017.
24. NVIDIA. NVIDIA InfiniBand Adaptive Routing Technology (SHARP). 2021.
25. NVIDIA. NVIDIA DGX-2. 2018.
26. NVIDIA. NVIDIA Tesla V100 GPU Architecture. 2017.
27. Biderman, S., Bicheno, K., and Gao, L. Datasheet for the Pile. 2022. arXiv:2201.07311.
28. Zhang, S., Roller, S., Goyal, N., Artetxe, M., Chen, M., Chen, S., Dewan, C., Diab, M., Li, X., Lin, X. V., et al. OPT: Open Pre-trained Transformer Language Models. 2022. arXiv:2205.01068.
29. Touvron, H., Martin, L., Stone, K., Albert, P., Almahairi, A., Babaei, Y., Bashlykov, N., Batra, S., Bhargava, P., Bhosale, S., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. 2023. arXiv:2307.09288.
30. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
31. Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
32. Gorbunov, E., Hanzely, F., and Richtárik, P. A Unified Theory of SGD: Variance Reduction, Sampling, Quantization and Coordinate Descent. AISTATS 2020.
33. Ramezani-Kebrya, A., Faghri, F., Markov, I., Aksenov, V., Alistarh, D., and Roy, D. M. NUQSGD: Provably Communication-Efficient Data-Parallel SGD via Nonuniform Quantization. JMLR 2021.
34. Markov, I., Vladu, A., Guo, Q., and Alistarh, D. Quantized Distributed Training of Large Models with Convergence Guarantees. 2023. arXiv:2302.02390.
35. Wu, J., Huang, W., Huang, J., and Zhang, T. Error Compensated Quantized SGD and its Applications to Large-Scale Distributed Optimization. ICML 2018.
36. DeepSpeed Team. DeepSpeed: Extreme-Scale Model Training for Everyone. 2020.
