# ZeRO-Infinity 论文精读：单节点 1T 参数与 32T 的异构显存账本

> 逐节拆解微软 DeepSpeed 团队 2021 年的论文 ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning（arXiv:2104.07857；SC 2021）
>
> 适合读者：已经了解 ZeRO/ZeRO-Offload 的分片与 offload，想知道“当模型状态比整个集群的 GPU 显存还大时，训练为什么还能继续”的人

2021 年，GPT-3 的 175B 参数已经把“大模型训练”变成一项系统工程。三年里，最大的稠密模型从 ELMo 的 100M 涨到 175B，超过 1000 倍；同一时期，单张 GPU 的显存只从 16GB 涨到 80GB，5 倍。模型规模的增长，主要靠多卡聚合显存和多维并行撑住；但 GPU 显存这堵墙并没有消失，只是被推到了集群边缘。

ZeRO-Infinity 要回答的是下一阶段的问题：**如果模型状态本身就有几十 TB 到几 PB，靠“买更多 GPU”还撑不撑得住？** 论文给出的答案是：把 GPU、CPU、NVMe 当成一个按带宽分层的内存池，用分片换聚合带宽，用预取把慢内存藏进计算。结果是 32 台 DGX-2（512 张 V100）训到 32T 参数，单台 DGX-2（16 张 V100）微调 1T 参数，512 卡聚合吞吐超过 25 PFLOPS（峰值的 40%），1T 模型从 64 卡到 512 卡还是超线性扩展。

三个数字先记住：

- **20M**：混合精度 + Adam 的模型状态是 20 字节/参数；1T 参数就是 20TB，32T 是 640TB，100T 是 2PB；
- **1T / 32T**：单台 DGX-2 用 16 张 V100 加 28TB NVMe 训 1T；32 台 DGX-2 训 32T，相对 3D 并行的 650B 是 50 倍；
- **25 PFLOPS / 49 TFLOPS/GPU**：512 卡聚合吞吐 25 PFLOPS，约为峰值的 40%；5T 模型上单卡 49 TFLOPS，1T 模型从 64 卡到 512 卡超线性。

版本说明：本文以 arXiv:2104.07857v1（2021-04-16）为准，会议版为 SC 2021。论文用 20 字节/参数的口径，和 ZeRO/ZeRO-Offload 的 16 字节/参数不同；正文会专门解释。下文用 `Figure N` 指论文原图，用 `图 N` 指本文的 5 张配图。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning |
| 作者 | Samyam Rajbhandari、Olatunji Ruwase、Jeff Rasley、Shaden Smith、Yuxiong He |
| 机构 | Microsoft（DeepSpeed） |
| 发表 | SC 2021；arXiv:2104.07857v1（2021-04-16） |
| 方法 | ZeRO-3 全分片 + infinity offload engine（GPU/CPU/NVMe）+ memory-centric tiling + bandwidth-centric partitioning + overlap-centric design |
| 实现 | DeepSpeed 开源；PyTorch hook 自动搬运；DeepNVMe C++ 库；初始化时自动切分 |
| 硬件 | 32 台 DGX-2，512 张 V100 SXM3 32GB，节点间 800Gbps |
| 结果 | 32T 参数（512 卡）；单节点 1T；>25 PFLOPS（40% 峰值）；1T 弱扩展超线性；最高 49 TFLOPS/GPU |
| 边界 | 系统吞吐评测；没有收敛/精度实验；100T 是容量可行性分析，不是实跑 |

论文的一句话结论是：

**模型状态不必装进 GPU 显存；把 GPU、CPU、NVMe 当成一个分层内存池，用 allgather 把每条 PCIe 都用起来，用 NC/CG/GG 预取把慢内存藏进计算，用 tiling 把单层工作集切小，就能在有限 GPU 上训练比聚合显存大一个数量级的模型。**

论文的组织方式也清楚：第 3 节算显存账，第 4 节算带宽账，第 5 节给出五个设计，第 6 节讲三个关键优化，第 7 节讲怎么做到不改模型代码，第 8 节给评测，第 9 节讨论未来硬件。读的时候可以把第 3–4 节当成“为什么必须换思路”，第 5–7 节当成“怎么实现”，第 8 节当成“做到了多少”。

### 背景：DP、MP、PP 与 ZeRO

论文把并行分成三类：

| 并行 | 切什么 | 局限 |
|---|---|---|
| 数据并行（DP） | 切 batch；模型状态每卡复制 | 模型状态不随卡数下降 |
| 模型并行（MP） | 把单层张量切到多卡 | 代码重构、层内通信多 |
| 流水并行（PP） | 按层切成 stage | 负载均衡、流水气泡 |

3D 并行把三者组合起来，能高效扩展到万亿参数，但要求数据科学家重构模型：把单卡算子换成 tensor-sliced 版本，把模型切成负载均衡的 pipeline stage；依赖关系复杂的模型很难切。更根本的是，模型规模仍受聚合 GPU 显存限制。

ZeRO 系列换了一个方向：不切计算，先切模型状态。ZeRO-1 切优化器状态，ZeRO-2 再切梯度，ZeRO-3 把参数也切了；每卡只保留自己那一份，需要时用 allgather/broadcast 把参数拼回来。这样，模型状态从“每卡复制”变成“全集群分摊”，通信量从 2M 量级增加到 3M 量级，但显存节省随 DP 度线性增长。

ZeRO-Offload 在 ZeRO-2 之上再走一步：把梯度、优化器状态和优化器计算搬到 CPU，GPU 只留 p16。它把单卡可训规模推到 13B，但参数仍然全量留在 GPU、每卡一份，所以模型规模受单卡显存限制；参数从 CPU 搬到 owner GPU 时只有一条 PCIe 在工作，所以它需要较大的 batch 才能保持效率。

相关工作里还有一类异构内存方案：AutoTM、SwapAdvisor、Capuchin、vDNN、SuperNeurons、Sentinel 等，把张量在 GPU/CPU 之间迁移或换出；它们大多只 offload 数据，不 offload 优化器计算，且多面向 CNN 或较小模型。Zhao 等人的分层参数服务器把稀疏参数放到 SSD，面向广告系统，不是通用稠密模型训练。ZeRO-Infinity 的差异是：**把 CPU 和 NVMe 同时当作容量与计算资源，面向通用稠密 Transformer，并且在多卡上保持聚合带宽。**

激活侧，论文与 activation checkpointing 配合：checkpointing 用约 0.33x 额外重算换激活内存，ZeRO-Infinity 再把 checkpoint 按需 offload 到 CPU。Adam 和混合精度是论文的默认配方；20 字节/参数的账本就是把这两者合起来算的。

## 01 | 显存墙：1000 倍的模型，5 倍的显存

先把墙的高度算清楚。论文的模型状态账本是 20 字节/参数：

| 组成 | 字节/参数 |
|---|---|
| p16（fp16 参数） | 2 |
| g16（fp16 梯度） | 2 |
| p32（fp32 主参数） | 4 |
| g32（fp32 梯度） | 4 |
| m32（一阶动量） | 4 |
| v32（二阶动量） | 4 |
| 合计 | 20 |

这 20 字节里，只有 p16 的 2 字节参与前向/反向的矩阵计算；其余 18 字节都是为“反向”和“更新”服务的。论文把 p32、g32、m32、v32 合称优化器状态，共 16 字节；g16 是反向的产物，p16 是前向的输入。

这里有一个必须说清楚的差异：**ZeRO 和 ZeRO-Offload 的经典口径是 16 字节/参数**，即 p16 2 + g16 2 + p32 4 + m32 4 + v32 4，不含 fp32 梯度；ZeRO-Infinity 把 g32 也算进优化器状态，得到 20 字节。两套口径差 25%，跨论文比较时不能直接拿 16M 和 20M 相减。本文一律用 20 字节/参数；如果你在读 ZeRO 系列的其他文章，看到 16M，先确认它有没有把 g32 算进去。

Transformer 的参数总量可以近似为：

```text
参数量 ≈ 12 × n_l × h_d²
模型状态 ≈ 240 × n_l × h_d² 字节
```

12 来自每个 Transformer block 的四个线性层：(h_d, 3h_d)、(h_d, h_d)、(h_d, 4h_d)、(4h_d, h_d)，合计 12h_d²。乘以 20 字节，就是 240h_d²。

把数字代进去，墙的形状就出来了：

| 模型 | 20 字节状态 | 需要什么 |
|---|---|---|
| 100B | 2TB | 64 张 V100（64×32GB）刚好装状态 |
| 1T | 20TB | 640 张 V100；或单节点 28TB NVMe |
| 10T | 200TB | 6250 张 V100，超过 1536 卡集群 |
| 32T | 640TB | 32 节点 / 512 卡的 NVMe（896TB） |
| 100T | 2PB | 96 节点 NVMe（2.7PB） |

注意最后两行不是“GPU 装得下”，而是“NVMe 装得下”。100B 需要 64 张 GPU 才装得下模型状态，还没算激活；1T 需要 640 张 GPU，超过论文实验集群的 512 张；10T 已经超出 1536 张卡的聚合显存。3D 并行在 512 张 V100 上的上限约 650B；要装 1T，论文说需要 800 张 V100，换成 80GB 的 A100 也要 320 张。100T 即使假设未来 GPU 显存再涨 5 倍，仍要超过 6000 张卡。

这就是“GPU 显存墙”：**模型状态的增长速度，已经超过单卡显存和集群聚合显存的增长速度。** 继续靠 3D 并行，只能把墙往后推一点，不能把墙拆掉。论文还补了一刀：3D 并行要求模型代码重构，把单卡算子换成 tensor-sliced 版本，把模型切成负载均衡的 pipeline stage；依赖关系复杂的模型很难切。对大多数数据科学家来说，这不是“多买卡”能解决的问题。

论文用三个问题收束动机：

1. 下一个 1000 倍（从 175B 到几十万亿）靠什么支撑？
2. 没有几百张 GPU 的数据科学家，怎么用上今天的大模型？
3. 能不能不做模型重构、不组合多种并行，就把规模做大？

ZeRO-Infinity 的答案是：可以，但要换一套内存层级和调度。

### 激活与工作集：显存墙不止模型状态

模型状态之外，还有两类 residual state：

- **激活 checkpoint**：前向保存、反向重算的中间结果，公式是 `2 × bsz × seq × h_d × n_l / c_i` 字节；
- **工作集**：跑最大单层时，GPU 上必须同时存在的参数、梯度、激活和临时缓冲。

论文把工作集拆成两个概念：

| 概念 | 含义 | 量级 |
|---|---|---|
| MSWM | 最大单层算子在前向/反向时需要的最小 GPU 内存 | 约 16h_d² 字节（h_d × 4h_d 的参数 + 梯度，各 2 字节） |
| AWM | 两个 checkpoint 之间、反向重算时需要保留的激活 | 约 bsz × seq × c_i × (16h_d + 2 × heads × seq) |

它们在不同规模下先后变成瓶颈：

| 模型 | MSWM | AWM |
|---|---|---|
| 100B | 1.95GB | 1.63GB |
| 1T | 9.77GB | 3.56GB |
| 10T | 64GB | 8GB |
| 100T | 400GB | 18GB |

MSWM 在 10T 时已经 64GB，超过单张 32GB V100；AWM 在 10T 时 8GB，还能放下，但到 100T 是 18GB。MSWM 的问题不是总容量，而是**连续内存**：即使卡上还有零散空间，分配不出 64GB 的连续块也会 OOM。3D 并行用模型并行把单层切开；ZeRO-Infinity 的 memory-centric tiling 则把单层切成更小的 tile，顺序执行，不需要模型并行。

激活 checkpoint 的数字也值得记住：10T 模型每个节点约 0.76TB，能放进 1.5TB CPU 内存；100T 约 3.08TB，需要下一代节点的 CPU 内存。ZeRO-Infinity 可以选择把 checkpoint offload 到 CPU，代价是 PCIe 带宽；论文的选择是“必要时才 offload”，并用重叠把开销压小。

![20 字节/参数的显存账](images/fig01-memory.png)

*图 1：20 字节/参数；100B 是 2TB，1T 是 20TB，100T 是 2PB。GPU/CPU/NVMe 三层容量差约 1 : 3 : 56，带宽差约 600 : 48 : 25 GB/s。*

## 02 | 带宽墙：三条状态，三种带宽

容量够了，不代表训练就快。把数据放到 CPU 或 NVMe 上，最直接的问题是带宽：CPU 内存比 GPU 显存慢一个数量级，NVMe 又比 CPU 内存慢一个数量级；从 GPU 读它们，还要过 PCIe，再慢一截。

论文用一个极简的效率模型把“带宽够不够”量化。假设计算和通信完全不重叠：

```text
compute_time      = total_computation / peak_tp
communication_time = total_data_movement / bw
efficiency         = compute_time / (compute_time + communication_time)
                   = ait × bw / (ait × bw + peak_tp)
```

其中 `ait` 是算术强度（arithmetic intensity），即“每搬 1 字节能做多少次浮点运算”；`peak_tp` 是可达峰值算力，不是硬件峰值。论文在 V100 上关掉所有非 GPU 通信，实测 62–78 TFLOPS/GPU，取平均 70 TFLOPS 作为 `peak_tp`。

这个公式的直觉是：**AIT 越高，同样的带宽能养活的算力越多；带宽越低，效率越差。** 对深度学习训练，三类状态的 AIT 完全不同。

论文先算每个迭代的总计算量。前向约 `2 × bsz × seq × params` FLOPs，反向约前向的 2 倍，activation checkpointing 的重算再加 1 次前向，所以：

```text
computation_per_iter = 2 × 4 × bsz × seq × params
                     = 8 × bsz × seq × params
```

然后分别算三类状态的数据移动量和 AIT：

| 状态 | 数据移动与 AIT | 效率目标所需带宽 |
|---|---|---|
| 参数 + 梯度 | 4 × params（8 字节/参数）；AIT = bsz × seq | 70GB/s（batch 1，50%） |
| 优化器状态 | 2 × 16 × params（32 字节/参数）；AIT = bsz × seq / 4 | 约 1.5TB/s（batch 2，90%） |
| 激活 checkpoint | 2 × checkpoint 字节数；AIT = 24 × h_d × c_i | 1–4GB/s（h_d 2K–64K） |

三条结论：

- **参数 + 梯度**：前向读一次、反向读一次、checkpoint 重算再读一次、梯度写一次，合计 4 次参数搬运；按 fp16 算就是 8 字节/参数。AIT = bsz × seq。seq 1024、batch 1 时 AIT 是 1024 FLOP/byte；要 50% 效率，带宽约 70GB/s，已经接近 DGX-2 的 GPU-GPU 带宽。单条 PCIe 只有 12GB/s，刚好卡在 50% 附近。
- **优化器状态**：更新时要读一次、写一次，共 2 × 16 = 32 字节/参数；AIT 只有 bsz × seq / 4。batch 2 时要 90% 效率，需要约 1.5TB/s，比 GPU 显存带宽还高。更糟的是，优化器更新发生在整个前向/反向结束之后，**不能像参数搬运那样和计算重叠**。
- **激活 checkpoint**：保存一次、取回一次；AIT = 24 × h_d × c_i，随 hidden size 线性增长。h_d 2K 时 2GB/s 就能超过 50%，h_d 8K 以上不到 1GB/s 就够 50%。这是三类状态里最容易 offload 的。

于是“带宽墙”的形状是：**参数/梯度要 70GB/s，优化器状态要 1.5TB/s，激活只要 1–4GB/s；单条 PCIe 12GB/s 对前两者都不够，对激活却绰绰有余。** 这解释了为什么 ZeRO-Infinity 要把优化器状态更新分散到所有 GPU/CPU 上并行做，也解释了为什么参数和梯度必须用 allgather 把聚合带宽拉起来。

![三条状态的带宽曲线](images/fig02-bandwidth.png)

*图 2：参数/梯度、优化器状态、激活 checkpoint 的效率-带宽曲线。PCIe 12GB/s 对参数/梯度只是勉强 50%，对优化器状态差约两个数量级，对激活够用。*

需要强调：这三条曲线是**分别**假设其他状态带宽无限算出来的，目的是隔离每一类状态的带宽需求，不是端到端预测。真实训练里三类搬运会互相争抢 PCIe 和 NVMe 带宽，重叠程度也取决于实现。论文把它们当成量级指南，而不是定理。

## 03 | 五个设计：把三层内存接起来

有了显存账和带宽账，设计目标就明确了：**容量上，让模型状态能落到 NVMe；带宽上，让慢内存的搬运不拖垮计算；易用性上，不让用户改模型代码。** 论文给出五个技术，正好对应这三件事。

| 技术 | 作用 |
|---|---|
| ① Infinity offload engine | 模型状态可在 GPU/CPU/NVMe 之间按需放置，100T 能放进 96 节点 NVMe |
| ② Memory-centric tiling | 把大算子切成 tile，单层工作集除以 tile 数，免模型并行 |
| ③ Bandwidth-centric partitioning | 参数切到所有 DP rank，allgather 聚合所有 PCIe/NVMe 带宽 |
| ④ Overlap-centric design | NC/CG/GG 三步与计算重叠，预取 i+3、i+2、i+1 |
| ⑤ Ease-inspired implementation | hook + 初始化切分，不改模型代码，不手工切 pipeline |

先把放置关系摆清楚。论文的 Table 2 比较了各代方法的设备放置：

| 方案 | 优化器 + 梯度（设备/切分） | 参数（设备/切分） |
|---|---|---|
| Data Parallel | GPU / 否 | GPU / 否 |
| ZeRO-2 | GPU / 是 | GPU / 否 |
| ZeRO-Offload | CPU,GPU / 是 | GPU / 否 |
| 3D Parallelism | GPU / 是 | GPU / 是 |
| ZeRO-3 | GPU / 是 | GPU / 是 |
| ZeRO-Inf-CPU | CPU,GPU / 是 | CPU,GPU / 是 |
| ZeRO-Inf-NVMe | NVMe,CPU,GPU / 是 | NVMe,CPU,GPU / 是 |

关键差异在最后三行：

- **ZeRO-Offload** 把优化器状态和梯度切分并放到 CPU，但**参数仍然全量留在 GPU，且每卡一份**。所以它的模型规模受单卡显存限制，单卡上限约 13B；它也要求较大的 batch，因为参数要先从 CPU 搬到 owner GPU，只有一条 PCIe 在工作。
- **ZeRO-3** 把参数也切分，但仍在 GPU 之间；模型规模受聚合 GPU 显存限制。
- **ZeRO-Infinity** 沿用 ZeRO-3 的全分片，但允许把任意分片放到 CPU 或 NVMe，GPU 只保留当前算子需要的部分。

所以“单节点 1T”不是把 1T 参数塞进 16 张 32GB 卡，而是：

| 资源 | 存放内容 |
|---|---|
| GPU（16×32GB） | 当前层/当前 tile 的 p16、g16、临时缓冲 |
| CPU（1.5TB） | 激活 checkpoint（约 0.2TB）、pinned buffer、部分优化器 chunk |
| NVMe（28TB） | 全部模型状态（20TB）：p16、g16、p32、g32、m32、v32 |

GPU 只在需要时 allgather 出当前层的完整参数，算完就释放；优化器状态按 chunk 从 NVMe 搬到 CPU 更新，再写回。这样，单节点的瓶颈从“GPU 装不下”变成“NVMe 带宽和 CPU 内存是否够用”。

论文的 Figure 4 画了四张 DP rank 的快照：每层的参数 P 被切成 P⁰、P¹、P²、P³，分别属于四张 GPU；反向时先把梯度 reduce-scatter 成四份，再和参数分片一起 offload 到慢内存。这个快照是理解后面所有优化的基础。

![三级内存与五个设计](images/fig03-hierarchy.png)

*图 3：GPU 0.5TB、CPU 1.5TB、NVMe 28TB 的三级容量；五个设计分别解决放置、工作集、带宽聚合、重叠和易用性。*

## 04 | 显存三件套：模型状态、激活、工作集

ZeRO-Infinity 的显存管理可以拆成三块，每块的策略不同。

### 模型状态：全部切分，按需下放

模型状态是 20 字节/参数，也是最大的一块。ZeRO-Infinity 的做法是：

1. 用 ZeRO-3 把 p16、g16、p32、g32、m32、v32 全部切成 DP 份；
2. 每个 rank 只保留自己那一份；
3. 根据剩余 GPU 内存，把分片放在 GPU、CPU 或 NVMe；
4. 前向/反向需要某个算子时，allgather 出完整参数；用完立即释放。

因为参数也被切分，GPU 不需要为“完整的一层”留空间，只需要为“当前 tile”留空间。这是它能把模型规模推到聚合 NVMe 容量的原因。

### 激活：可选 offload，按带宽权衡

激活 checkpoint 的公式是：

```text
checkpoint_bytes = 2 × bsz × seq × h_d × n_l / c_i
```

`c_i` 是两个 checkpoint 之间的 Transformer block 数；`c_i` 越大，checkpoint 越少，重算越多。论文默认每个 block 一个 checkpoint，即 `c_i = 1`。

按每个节点 16 张 GPU、每卡 batch 2–8 估算：

| 模型 | 每节点 checkpoint | 放在哪 |
|---|---|---|
| 1T | 约 0.20TB | CPU（1.5TB） |
| 10T | 约 0.76TB | CPU（1.5TB） |
| 100T | 约 3.08TB | 下一代 CPU 内存 |

0.20TB 是 Figure 2a 按每卡 batch 2 的估算；Table 1 的 1T 配置用 batch 7，checkpoint 约 0.75TB，仍能放进 1.5TB CPU 内存。

激活 offload 的收益是省 GPU 显存，代价是 PCIe 带宽。论文的 Figure 6e 显示：小 hidden size 下，offload 会让吞吐下降最多 1.2 倍；hidden size 32K/64K 时影响很小，因为计算量足够大，搬运能被重叠掉。所以 ZeRO-Infinity 不强制 offload 激活，而是把它当成一个可调选项。

### 工作集：tiling 解决“单层也装不下”

即使模型状态全部 offload，跑一个算子时仍要在 GPU 上放它的参数、梯度和激活。对 Transformer，最大的算子是把 hidden 从 `h_d` 变到 `4h_d` 的线性层，参数 + 梯度约 `4 × h_d × 4h_d = 16h_d²` 字节，这就是 MSWM。

| 模型 | h_d | MSWM（32GB 卡能否放下） |
|---|---|---|
| 1T | 25K | 9.77GB（能放，但连续块开始紧张） |
| 10T | 64K | 64GB（放不下） |
| 100T | 160K | 400GB（远放不下） |

10T 时 MSWM 已经 64GB，超过单卡容量；100T 时 400GB。3D 并行的解法是用 tensor slicing 把单层切到多张卡上；ZeRO-Infinity 的解法是 **memory-centric tiling**：把一个大线性算子表示成若干个数学等价的小线性算子，每个算子只处理参数的一个 tile，顺序执行。

配合 ZeRO-3 的“取参数—算—释放”模式，每个 tile 的参数和梯度可以单独 fetch/release，工作集大约降到 `1/k`（k 是 tile 数）。论文在一个人为制造 2GB 连续内存碎片的实验里，不用 tiling 最大只能训 hidden 8K；用 tiling factor 16，可以训到 hidden 64K。这个实验同时说明 tiling 解决两件事：**单层太大**和**连续内存碎片**。

tiling 的代价是额外的小算子开销和调度复杂度；它不会减少总计算量，只是把工作集切小。对 hidden 很大、单层放不下的模型，这是避免模型并行的关键；对 hidden 不大的模型，收益有限。

## 05 | 带宽中心切分：一条 PCIe 变十六条

现在进入 ZeRO-Infinity 最关键的一个设计：**bandwidth-centric partitioning**。它要解决的是“参数从 CPU/NVMe 搬到 GPU 时，只有一条 PCIe 在工作”的问题。

在 ZeRO 和 ZeRO-Offload 里，每一层的参数由一个 DP rank 拥有；需要时，owner 先把参数从 CPU/NVMe 搬到自己的 GPU，再 broadcast 给其他 rank。问题在于：

- 搬运阶段只有 owner 的一张 GPU 在过 PCIe，其他 15 条 PCIe 闲着；
- 所以 CPU/NVMe→GPU 的聚合带宽被卡在单条 PCIe 的 12GB/s，不随 DP 度增长；
- 为了让 12GB/s 够用，只能增大 batch（提高 AIT），但大 batch 会让激活内存变大，也会让有效 batch 过大，影响收敛。

ZeRO-Infinity 改成：**每个参数不再由一个 rank 完整拥有，而是切成 dp 份，分散在所有 rank 上；需要时每个 rank 从自己的 CPU/NVMe 搬 1/dp，再在 GPU 上 allgather 成完整参数。**

这样，所有 rank 的 PCIe 同时工作，聚合带宽随 DP 度线性增长。论文在 DGX-2（16 卡）上的数字：

| 方式 | 谁搬 | 聚合带宽 |
|---|---|---|
| broadcast | owner 先搬全量，再 GPU broadcast | 约 12GB/s，不随 dp 增长 |
| allgather | 每个 rank 搬 1/dp，GPU allgather | 48GB/s（CPU）/ 25GB/s（NVMe），每卡 3.0/1.6GB/s |

48GB/s 和 25GB/s 是单台 DGX-2 的聚合值；到 64 台 DGX-2，CPU 聚合带宽超过 3TB/s，NVMe 超过 1.5TB/s。论文说这就从“带宽不够”变成“带宽多到用不完”，足以支撑 10T 以上模型的参数搬运。

一个容易误解的点：**如果数据本来就在 GPU 上，broadcast 和 allgather 的通信量是一样的。** 两者都要把完整参数发给所有 rank，字节数相同；GPU-only 训练时没有区别。差别只在慢内存：broadcast 只有一个 rank 先过 PCIe，allgather 让所有 rank 并行过 PCIe。所以 bandwidth-centric partitioning 不是“GPU 通信优化”，而是“慢内存带宽聚合”。

它也有部署前提：每个 rank 的分片必须放在**本地** CPU/NVMe 上，才能并行搬运；如果所有 rank 都去抢同一个共享存储，聚合带宽不会线性增长。这是多节点部署时要检查的。

![带宽中心切分与预取流水](images/fig04-pipeline.png)

*图 4：broadcast 只有一个 rank 先搬全量，聚合 12GB/s；allgather 每个 rank 搬 1/dp，所有 PCIe 并行。下半部分是“算 op i 时为 i+3/i+2/i+1 预取”的流水。*

## 06 | 重叠中心设计：NC → CG → GG

带宽聚合解决了“总量”问题，但还有一个“串行”问题：从 NVMe 取一个参数到 GPU，要经过三步：

```text
NC：NVMe → CPU 内存
CG：CPU 内存 → GPU 显存
GG：GPU 显存 → 所有 GPU（allgather）
```

如果串行做，总时间就是三步之和。即使每一步的带宽都够，加起来也可能拖垮效率。ZeRO-Infinity 的 overlap-centric design 就是把这三步拆开，和计算以及其他参数的三步重叠。

核心是一个**动态预取器**：它在前向/反向执行时追踪算子顺序，维护一张“接下来要算哪些算子”的图。执行第 i 个算子时，它同时为：

- 第 i+3 个算子做 NC（NVMe→CPU）；
- 第 i+2 个算子做 CG（CPU→GPU）；
- 第 i+1 个算子做 GG（GPU allgather）。

这三件事都和 op i 的计算并行。等轮到 op i+1 时，参数已经在 GPU 上；轮到 op i+2 时，数据已经在 CPU 里；轮到 op i+3 时，NVMe 的读取已经完成。三步的延迟被错开，而不是相加。

反向传播也类似：

| 反向动作 | 重叠对象 |
|---|---|
| reduce-scatter 第 i+1 个算子的梯度 | 第 i 个算子的反向计算 |
| 第 i+2 个算子的梯度分片下传到 CPU/NVMe | 第 i 个算子的反向计算 |
| 第 i+1 个算子的参数释放/offload | 第 i 个算子的反向计算 |

论文的 Figure 6d 给了消融：在 8B 模型、64 卡、小 batch 下，打开预取和重叠对吞吐很关键；batch 越大，影响越小，因为计算时间变长，搬运更容易被自然盖住。Figure 6c 则比较了 ZeRO-Infinity 和 ZeRO-Offload 的梯度 offload：8B 模型、64 卡时，ZeRO-Infinity 快接近 2 倍，原因是它用上了聚合 PCIe 带宽，而不是单条 PCIe。

需要强调：**重叠不减少字节数，只隐藏延迟。** 如果总带宽不够，或者算子太小、计算太短，重叠也救不了。论文的预取深度是 3 个算子，这是一个工程选择：太浅盖不住 NVMe 延迟，太深会占用更多 pinned buffer 和 GPU 显存。

## 07 | 无限 offload 引擎：DeepNVMe 与 pinned memory

五个设计里最“脏活累活”的部分，是 infinity offload engine。它要保证 NVMe 的读写接近峰值，还要避免 CPU/GPU 内存碎片。

论文的 DeepNVMe 是一个 C++ 库，几个关键点：

| 机制 | 作用 |
|---|---|
| 批量异步读写 | 一次提交多个 I/O，异步完成，和计算/通信重叠 |
| 显式 flush | 需要时等待未完成的读写，保证一致性 |
| 并行 I/O 请求 | 单线程或多线程并发，打满单盘/多盘带宽 |
| 智能调度 + 零拷贝 | 减少无效拷贝和等待 |
| pinned memory 层 | 复用少量 pinned buffer，承载几十 TB 的 offload |

pinned memory 是这里最容易被忽略的工程。GPU 直接读写 CPU 内存时，源/目标必须是 pinned（页锁定）内存；但 pinned buffer 是稀缺资源，一个进程超额占用会让系统不稳定。ZeRO-Infinity 的做法是复用少量（几十 GB）pinned buffer 来 offload 整个模型状态（可达几十 TB），并提供 pinned 的 PyTorch tensor，让优化器可以原地计算，算完直接写回 NVMe，避免额外拷贝。

这层还解决碎片：数据在 NVMe、CPU、GPU 之间来回搬，即使总内存够，也可能因为碎片分配失败。pinned buffer 的复用把分配模式固定下来，减少碎片。

NVMe 上的优化器更新是分块的：

```text
把 NVMe 上的优化器状态按 chunk 搬到 CPU 内存
在 CPU 上更新这个 chunk（Adam）
把更新后的 chunk 写回 NVMe
重复下一个 chunk
```

这样做的限制是 NVMe↔CPU 带宽：优化器状态有 16 字节/参数，1T 模型就是 16TB，更新一轮要读写 32TB。单节点 NVMe 聚合带宽 25GB/s，理论上一轮要 1280 秒；所以论文强调要“接近单节点 NVMe 峰值”，并且用多节点聚合带宽。它也把 NVMe 读、NVMe 写和 CPU 计算重叠起来，避免串行。

## 08 | 易用性：不改模型代码

ZeRO-Infinity 的第五个设计叫 ease-inspired implementation。论文的目标是：用户像写普通 PyTorch 数据并行一样写模型，不需要手动切 tensor、不需要把模型拆成 pipeline stage。

实现靠三件事：

| 问题 | 机制 |
|---|---|
| 参数什么时候该在 GPU 上 | 在 submodule 的前向/反向前后注入 hook：前向前 allgather，前向后重新切分/offload |
| 跨模块共享的参数 | external parameter 注册 + 自动探测：拦截 partitioned parameter 的访问，检查 forward 返回值 |
| 初始化时模型就装不下 | 装饰 `torch.nn.Module.__init__`，每个 submodule 创建后立即切分，不先复制完整模型 |

第一件事是递归 hook。PyTorch 模型是 module 树；ZeRO-Infinity 在每个 submodule 的 forward 开始时检查参数是否在 GPU，不在就发 allgather 并阻塞等待；forward 结束后重新切分，按需 offload。反向同理。论文说 overlap-centric design 对减少阻塞很关键。

第二件事是 external parameter。理想情况下，一个 submodule 的参数只在自己的 forward/backward 里用；但有些模型不是：

- GPT 的 embedding 权重在模型开头和结尾共享（weight tying）；
- Megatron-LM 的 linear 层 forward 会返回 bias，给父级 Transformer layer 用。

这些参数定义在一个 submodule，却在另一个 submodule 里被访问。ZeRO-Infinity 提供注册 API；同时自动探测：替换 PyTorch module 存储参数的哈希表，拦截 partitioned parameter 的访问；检查每个 submodule forward 的返回值，发现分片参数就收集并注册。这样用户不用改代码。

第三件事是初始化切分。一个 500B 模型用 fp16 存是 1TB；如果按传统数据并行先在每个 rank 复制完整模型，8 张 GPU 的节点需要 8TB 聚合 CPU/GPU 内存，节点根本装不下。ZeRO-Infinity 在 `__init__` 阶段就切分：每个 submodule 创建后立即把参数分给各 rank，完整模型从未在单个 rank 上实例化。500B 模型初始化只需要 1TB 聚合 CPU 内存，和 DP 度无关。

这三件事让“1T 单节点”在用户看来只是一次普通的 DeepSpeed 启动；但“不改模型代码”不等于“零配置”：仍然要选 batch size、checkpoint 频率、offload 层级、pinned buffer 大小，仍然要处理数据加载和故障恢复。论文的贡献是把模型侧的改动降到零，不是把系统调优降到零。

## 09 | 评测：32T、25 PFLOPS、超线性

实验平台是 32 台 DGX-2：

| 项目 | 配置 |
|---|---|
| GPU | 512 张 NVIDIA V100 SXM3 32GB |
| 节点 | 32 台 DGX-2（16 卡/台） |
| 节点间 | 800Gbps |
| 单节点内存 | 1.5TB CPU、28TB NVMe |
| 基线 | PyTorch DDP、Megatron-LM、3D 并行、ZeRO、ZeRO-Offload |

负载是 GPT 风格的 Transformer，序列长度固定 1024，通过 hidden size 和层数调整规模。主要配置如下：

| 模型 | 配置 | 放置 |
|---|---|---|
| 10B | 1 节点，hidden 4K，50 层，batch/GPU 8 | p16 GPU，优化器 GPU |
| 100B | 1 节点，hidden 8K，125 层，batch/GPU 24 | p16 CPU，优化器 NVMe |
| 1T | 1 节点，hidden 25K，128 层，batch/GPU 7 | p16 NVMe，优化器 NVMe |
| 20T | 32 节点，hidden 88K，205 层，batch/GPU 1.25，MP 8 | p16 NVMe，优化器 NVMe |

### 模型规模

ZeRO-Infinity 最大能装 32T 参数；3D 并行在同样 512 张卡上的上限约 650B。32T / 650B ≈ 49，论文取整为 **50 倍**。如果看实测吞吐，3D 在 500B 左右还能跑，ZeRO-Infinity 跑到 20T，是 **40 倍**；32T 是容量上限，20T 是吞吐评测的上限。这两个数字不要混。

单节点上，ZeRO-Infinity 能训 1T；3D 并行在超过 20B 时就 OOM。1T / 20B = 50，这是论文说的“单节点 50 倍”。相对纯数据并行的 1.4B，1T 是 **700 倍**。三个“50x/700x”的分母不同，后面会专门列。

### 吞吐

512 卡上的吞吐（TFLOPS/GPU）：

| 模型 | 3D 并行 | ZeRO-Infinity |
|---|---|---|
| 0.5T | 47 | 46 |
| 5T | OOM | 49 |
| 10T | OOM | 43 |
| 20T | OOM | 34 |

0.5T 时两者几乎持平（47 vs 46），说明 ZeRO-Infinity 在 3D 能跑的区间没有明显掉效率；5T 时 3D 已经 OOM，ZeRO-Infinity 还能跑到 49 TFLOPS/GPU；10T 降到 43，20T 降到 34。论文明确说，20T 的下降**不是因为 NVMe 带宽**（10T 和 20T 都用 NVMe offload），而是因为每卡 batch 只有 1.25，以及 CPU 内存不足以存更多激活 checkpoint。换句话说，瓶颈从“显存”转移到了“batch 太小”和“CPU 内存”。

聚合吞吐方面，512 张 V100 超过 **25 PFLOPS**，约为峰值的 40%；4 台 DGX-2（64 卡）就有 2.8 PFLOPS，44 TFLOPS/GPU。这个数字说明 NVMe 聚合带宽在中等规模也够用，不是只有 512 卡才能跑。

### 超线性扩展

1T 模型从 4 台 DGX-2（64 卡）扩到 32 台（512 卡），ZeRO-Infinity 做到了**超线性**：吞吐增长超过卡数增长。论文的解释是弱扩展（weak scaling）实验：每节点的 batch 保持不变，总 batch 随节点数线性增长；同时，聚合 PCIe/NVMe 带宽和 CPU 优化器算力也随节点数线性增长。当通信和 CPU 更新不再是瓶颈时，增加节点带来的计算能力可以超过线性。

这个结果要读对：**超线性不是强扩展**（固定总 batch），也不是“卡越多越划算”的普遍规律；它依赖“每节点 batch 不变、总 batch 变大”，而且只在 1T 模型、64→512 卡这个区间成立。换成固定总 batch 的强扩展，曲线会不一样。

### 单节点：1T 的民主化

单台 DGX-2（16 卡、无模型并行）的吞吐：

| 模型 | 吞吐 |
|---|---|
| 10B | 48 TFLOPS/GPU |
| 100B | 44 TFLOPS/GPU |
| 1T | 33 TFLOPS/GPU |

10B 到 100B 都在 40 TFLOPS/GPU 以上；1T 降到 33，但仍然可用。3D 并行在超过 20B 时就 OOM，所以对“只有一台 DGX-2”的用户，ZeRO-Infinity 把可微调的模型从 20B 推到 1T，这是论文说的“democratizing large model training”的实际含义。

注意：1T 单节点仍然需要 28TB NVMe 和 1.5TB CPU 内存；它不是“一张 32GB 显卡”的民主化，而是“一台满配 DGX-2”的民主化。普通工作站没有这个 NVMe 容量和带宽。

### 各特性的贡献

论文用一组消融拆开五个技术的贡献：

| 特性 | 效果 |
|---|---|
| 设备放置 | DP 1.4B；ZeRO-2/Offload 13B（9x）；CPU 参数 ~100B；NVMe 1T（700x） |
| Memory-centric tiling | 2GB 碎片下，最大 hidden 从 8K 提到 64K（factor 16） |
| 梯度 offload + 聚合 PCIe | 8B、64 卡，比 ZeRO-Offload 快接近 2x |
| 预取 + 重叠 | 小 batch 下关键；大 batch 下影响变小 |
| 激活 checkpoint offload | 小 hidden 最多慢 1.2x；32K/64K 影响很小 |

这张表说明：**ZeRO-Infinity 不是单一技巧，而是“容量—带宽—重叠—易用性”四个问题的组合解。** 只搬 NVMe 不聚合带宽，会慢；只聚合带宽不重叠，会等；只重叠不 tiling，单层放不下；都做了但要求改模型代码，用户用不起来。

![规模与吞吐](images/fig05-scale.png)

*图 5：左：DP 1.4B → ZeRO-2/Offload 13B → CPU 参数 ~100B → NVMe 1T → 容量 32T；右：512 卡吞吐 46–49 TFLOPS/GPU，20T 降到 34；单节点 1T 为 33。*

## 10 | 边界与常见误读

- **20 字节/参数不是 16 字节/参数。** ZeRO-Infinity 把 fp32 梯度 g32 也算进优化器状态（16 字节），加上 p16/g16 共 20 字节；ZeRO/ZeRO-Offload 的 16 字节不含 g32。两套口径差 25%，跨论文比较要先统一。
- **32T 是容量上限，不是吞吐成绩。** 论文实测吞吐到 20T；32T 是在 32 节点 / 512 卡的 NVMe 容量里“装得下”的结果，不能理解为 32T 模型跑到了某个 TFLOPS。
- **“50x”有三个不同分母。** 集群级 32T vs 3D 的 650B ≈ 50x；实测 20T vs 3D 的 500B = 40x；单节点 1T vs 3D 的 20B = 50x；单节点 1T vs DP 的 1.4B = 700x。引用时必须写清楚比的是谁。
- **25 PFLOPS 是 512 卡的聚合吞吐，约为峰值 40%，不是单卡。** 单卡最高 49 TFLOPS（5T 模型）；20T 时降到 34，原因是每卡 batch 1.25 和 CPU 激活内存，不是 NVMe 带宽。
- **超线性是弱扩展，不是强扩展。** 它保持每节点 batch 不变、总 batch 随节点数增长；固定总 batch 的强扩展不会有同样曲线。
- **“单节点 1T”需要 28TB NVMe + 1.5TB CPU。** 不是一张 32GB 显卡；1T 的模型状态是 20TB，NVMe 是主要容量来源，GPU 只是当前层的计算缓存。
- **“无模型并行”不等于“单卡”。** 单节点 1T 仍然用 16 路数据并行；没有 tensor/pipeline 并行，但有 DP 和 ZeRO-3 分片。
- **100T 是容量可行性分析，不是实跑。** 论文用 96 节点（1536 卡）的 2.7PB NVMe 说明 100T 模型状态装得下，但没有 100T 的训练吞吐或收敛结果；算力需求也远超论文实验。
- **GPU 显存不是“零”。** 当前 tile 的参数、梯度、AWM、临时缓冲仍要放在 GPU；tiling 把工作集除以 k，不是消灭工作集。10T 的 MSWM 是 64GB，tiling factor 16 才能放进 32GB。
- **NVMe 带宽是每节点聚合 25GB/s，不是每卡。** 每卡约 1.6GB/s；要得到 TB/s 级带宽，必须多节点聚合。单节点训练 1T 时，NVMe 仍是瓶颈之一。
- **allgather 的收益有部署前提。** 每个 rank 的分片要在本地 CPU/NVMe 上，所有 PCIe 才能并行；如果共享同一个存储，聚合带宽不会线性增长。
- **allgather 不改变 GPU-only 的通信量。** 数据在 GPU 上时，broadcast 和 allgather 字节数相同；差别只在慢内存搬运。
- **优化器状态需要 1.5TB/s，是最难的一块。** NVMe 上的优化器更新按 chunk 进行，受 NVMe↔CPU 带宽限制；CPU 计算可以并行，但不能凭空变出带宽。
- **重叠不减少字节数。** 预取和 NC/CG/GG 重叠只隐藏延迟；带宽不够或算子太小时，仍然会慢。
- **激活 offload 不是免费的。** 小 hidden 下最多慢 1.2x；hidden 32K/64K 时影响小，是因为计算足够长，能把搬运盖住。
- **8K→64K tiling 是在人为 2GB 碎片下测的。** 它证明 tiling 能对抗碎片，不代表所有真实分配器都能复现同样数字；tiling factor 16 也有额外开销。
- **external parameter 自动探测不保证覆盖所有架构。** GPT 的 weight tying、Megatron 的 bias 是论文点名的场景；更奇特的跨模块共享可能需要手动注册 API。
- **没有收敛/精度实验。** 论文是系统论文，评测的是吞吐、规模、扩展性；没有 loss 曲线、下游任务精度或生成质量。1T“可微调”是容量和吞吐结论，不是“微调后效果一样”。
- **配置是 GPT 风格、序列 1024。** 长上下文会显著改变激活、AWM 和 checkpoint 内存；论文没有覆盖 8K/32K 上下文，不能直接外推。
- **Table 1 的 1T 行有口径问题。** 32 节点 / 512 卡的 GPU 总容量是 16TB，而 1T 的 20 字节状态是 20TB；表里写“p16 GPU、优化器 GPU”与容量对不上。读表时以正文和图为准：1T 的吞吐/容量实验依赖 NVMe。
- **故障恢复、NVMe 寿命、多租户隔离没有展开。** 几十 TB 的 NVMe offload 会带来新的运维问题；论文的重点是训练系统设计，不是生产部署。

## 11 | 在 ZeRO 家族中的位置

ZeRO-Infinity 不是 ZeRO-Offload 的替代品，而是 ZeRO 在“设备层级”上的再一次扩展。把几代方法放在一起：

| 方法 | 切什么 / 搬什么 | 边界 |
|---|---|---|
| ZeRO-1 | 切优化器状态；不 offload | 省 4x；参数和梯度仍每卡一份 |
| ZeRO-2 | 切优化器状态 + 梯度；不 offload | 省 8x；参数仍每卡一份 |
| ZeRO-3 | 切参数 + 梯度 + 优化器状态；不 offload | 省 Nd；通信 3M |
| ZeRO-Offload | ZeRO-2 + 梯度/优化器/更新到 CPU | 4M PCIe；单卡 13B；参数仍在 GPU |
| ZeRO-Infinity | ZeRO-3 + CPU/NVMe + tiling + 聚合带宽 + 重叠 | 单节点 1T；32T/512 卡；20 字节状态 |
| ZeRO++ | 量化 + 分层通信 | 把 3M 通信压到 0.75M 量级 |

几个关系值得说清楚：

- **ZeRO-Infinity 与 ZeRO-Offload 是不同区间。** Offload 面向“单卡/小集群，CPU 内存够大”，把 13B 做得扎实；Infinity 面向“模型状态远超 GPU 显存，NVMe 容量够大”，把 1T/32T 做成可跑。Offload 的 4M 通信是极简调度；Infinity 的 NC/CG/GG 三步更复杂，但能利用 NVMe 和多节点聚合带宽。
- **它与 3D 并行正交，但目标是替代模型并行。** memory-centric tiling 让单层不需要 tensor slicing；用户不需要把模型切成 pipeline stage。复杂依赖图、负载不均衡的模型，用 Infinity 比 3D 更容易启动。
- **它与 ZeRO++ 解决不同问题。** Infinity 解决“装不下”和“慢内存带宽”；ZeRO++ 解决“GPU 间集合通信太贵”。两者可以叠加：Infinity 管分层内存，ZeRO++ 管 GPU 间通信。
- **它与 FSDP 的 CPU offload 思路相近。** 都是全分片 + 把状态搬到 CPU；区别在 Infinity 多了 NVMe 层级、bandwidth-centric allgather、tiling 和预取调度。理解 Infinity 的分层，再看 FSDP 的 offload 会容易很多。

### 未来硬件：显存墙之后是带宽墙

论文最后一节把问题推到未来。如果加速器算力再涨 10 倍、100 倍，保持效率所需的慢内存带宽和 GPU-GPU 带宽也要同步涨：

| 指标 | V100 | 10x / 100x |
|---|---|---|
| 设备数 | 512 | 512 / 512 |
| 单设备峰值 | 0.07 PFLOPS | 0.70 / 7.00 PFLOPS |
| 慢内存带宽/设备 | 3 GB/s | 30 / 300 GB/s |
| 慢内存聚合带宽 | 1.5 TB/s | 15 / 150 TB/s |
| GPU-GPU 带宽 | 70 GB/s | 700 / 7000 GB/s |

论文的结论是：**当 GPU 显存不再是限制，瓶颈会转移到算力和设备间带宽。** 10 倍算力时，每设备 30GB/s 的慢内存带宽就够；这已经可以通过 NVLink 把 CPU 内存接到 GPU 实现（Summit 的 V100 到 CPU 内存是 40GB/s/GPU）。100 倍算力时，需要 300GB/s/设备，这是下一代互连要解决的问题。

所以 ZeRO-Infinity 的意义不只是“训得更大”，而是把系统设计的焦点从“HBM 容量”移到“分层带宽”：只要聚合带宽够，慢而便宜的内存也能参与训练；反过来，如果带宽不够，再大的显存也救不了吞吐。

### 什么时候值得用

适合：

- 模型状态远超 GPU 聚合显存（百 B 到 T 级）；
- 有 NVMe 或大容量 CPU 内存，且节点间带宽不太差；
- 只有少量 GPU，想微调/训练大模型；
- 模型依赖关系复杂，不想做 tensor/pipeline 切分；
- 能接受吞吐权衡，愿意调 batch、checkpoint 和 offload 层级。

不适合：

- 小模型（10B 以下）或 GPU 显存足够；
- 对延迟/吞吐极敏感，不能接受 NVMe 往返；
- 没有 NVMe，CPU 内存也小；
- batch 极小且无法通过重叠隐藏延迟；
- 需要论文级别的收敛/精度保证（这篇论文没有给）；
- 长上下文、超大激活，且没有额外的激活管理方案。

## 12 | 三条贡献与三句话

论文的贡献可以归成三条：

1. **一套显存/带宽 characterization。** 20 字节/参数的模型状态账本、三类状态的 AIT 与带宽需求、MSWM/AWM 工作集，把“为什么 GPU 显存不够”拆成可计算的量。
2. **五个系统技术。** infinity offload engine、memory-centric tiling、bandwidth-centric partitioning、overlap-centric design、ease-inspired implementation；分别解决容量、工作集、聚合带宽、延迟隐藏和易用性。
3. **一组极限规模评测。** 32T/512 卡、单节点 1T、25 PFLOPS、1T 超线性、700x vs DP；并开源到 DeepSpeed。

三句话总结：

- **显存墙不是靠更大的 GPU 推倒的，而是靠把模型状态拆到 GPU/CPU/NVMe 三层，再用聚合带宽把慢内存接起来。** 20 字节/参数没有消失，只是从“必须放 GPU”变成“可以放 NVMe”。
- **带宽中心切分和重叠是两根支柱。** allgather 让每条 PCIe 都工作，把 12GB/s 变成 48/25GB/s；NC/CG/GG 预取把三步延迟错开，藏进计算。
- **它的边界和它的贡献一样清楚。** 1T 单节点要 28TB NVMe、1.5TB CPU；优化器状态要 1.5TB/s；没有收敛实验；32T 是容量不是吞吐。理解这些边界，比记住 32T 这个数字更重要。

如果把 ZeRO-Infinity 放回 2021 年的语境，它的意义不是“又一个 offload 技巧”，而是把大模型训练的显存问题重新定义成**分层带宽问题**：GPU 显存不再是唯一的家，CPU 和 NVMe 也能参与，只要你能把带宽聚合起来、把延迟藏起来。这个思路后来在 ZeRO++、FSDP、推理 offload 和长上下文训练里反复出现；它也是理解“为什么今天的训练系统都在讲 memory hierarchy”的一个起点。

如果继续往下读，建议按三条线扩展：ZeRO-Offload 看 4M 通信和单卡 13B 的极简调度；ZeRO++ 看 GPU 间通信怎么量化/分层；activation checkpointing 和 FSDP 看激活与参数分片怎么和 offload 组合。三条线合起来，才是完整的“大模型训练显存工程”。

## 参考文献

1. Rajbhandari, S., Ruwase, O., Rasley, J., Smith, S., and He, Y. ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning. SC 2021. arXiv:2104.07857.
2. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC 2020. arXiv:1910.02054.
3. Ren, J., Rajbhandari, S., Aminabadi, R. Y., Ruwase, O., Yang, S., Zhang, M., Li, D., and He, Y. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC 2021. arXiv:2101.06840.
4. Wang, G., Qin, H., Jacobs, S. A., Wu, X., Holmes, C., Yao, Z., Rajbhandari, S., Ruwase, O., Yan, F., Yang, L., and He, Y. ZeRO++: Extremely Efficient Collective Communication for Large Model Training. ICLR 2024. arXiv:2306.10209.
5. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
6. Huang, Y., Cheng, Y., Bapna, A., Firat, O., Chen, D., Chen, M., Lee, H., Ngiam, J., Le, Q. V., Wu, Y., and Chen, Z. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019. arXiv:1811.06965.
7. Harlap, A., Narayanan, D., Phanishayee, A., Seshadri, V., Devanur, N., Ganger, G., and Gibbons, P. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. 2018. arXiv:1806.03377.
8. Narayanan, D., Phanishayee, A., Shi, K., Chen, X., and Zaharia, M. Memory-Efficient Pipeline-Parallel DNN Training. 2020. arXiv:2006.09503.
9. Chen, T., Xu, B., Zhang, C., and Guestrin, C. Training Deep Nets with Sublinear Memory Cost. 2016. arXiv:1604.06174.
10. Jain, P., Jain, A., Nrusimha, A., Gholami, A., Abbeel, P., Keutzer, K., Stoica, I., and Gonzalez, J. E. Checkmate: Breaking the Memory Wall with Optimal Tensor Rematerialization. 2019. arXiv:1910.02653.
11. Micikevicius, P., Narang, S., Alben, J., Diamos, G., Elsen, E., Garcia, D., Ginsburg, B., Houston, M., Kuchaiev, O., Venkatesh, G., and Wu, H. Mixed Precision Training. ICLR 2018. arXiv:1710.03740.
12. Kingma, D. P., and Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
13. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
14. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., and Sutskever, I. Language Models are Unsupervised Multitask Learners. OpenAI Blog, 2019.
15. Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
16. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
17. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
18. Peters, M. E., Neumann, M., Iyyer, M., Gardner, M., Clark, C., Lee, K., and Zettlemoyer, L. Deep Contextualized Word Representations. NAACL 2018. arXiv:1802.05365.
19. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
20. Gholami, A., Yao, Z., Kim, S., Mahoney, M. W., and Keutzer, K. AI and Memory Wall. RiseLab Medium Post, 2021.
21. Li, S., Zhao, Y., Varma, R., Salpekar, O., Noordhuis, P., Li, T., Paszke, A., Smith, J., Vaughan, B., Damania, P., and Chintala, S. PyTorch Distributed: Experiences on Accelerating Data Parallel Training. VLDB 2020. arXiv:2006.15704.
22. Zhao, Y., Gu, A., Varma, R., Luo, L., Huang, C.-C., Xu, M., Wright, L., Shojanazeri, H., Ott, M., Shleifer, S., et al. PyTorch FSDP: Experiences on Scaling Fully Sharded Data Parallel. VLDB 2023. arXiv:2304.11277.
23. Hildebrand, M., Khan, J., Trika, S., Lowe-Power, J., and Akella, V. AutoTM: Automatic Tensor Movement in Heterogeneous Memory Systems using Integer Linear Programming. ASPLOS 2020.
24. Huang, C.-C., Jin, G., and Li, J. SwapAdvisor: Pushing Deep Learning Beyond the GPU Memory Limit via Smart Swapping. ASPLOS 2020.
25. Peng, X., Shi, X., Dai, H., Jin, H., Ma, W., Xiong, Q., Yang, F., and Qian, X. Capuchin: Tensor-based GPU Memory Management for Deep Learning. ASPLOS 2020.
26. Rhu, M., Gimelshein, N., Clemons, J., Zulfiqar, A., and Keckler, S. W. vDNN: Virtualized Deep Neural Networks for Scalable, Memory-Efficient Neural Network Design. MICRO 2016.
27. Wang, L., Ye, J., Zhao, Y., Wu, W., Li, A., Song, S. L., Xu, Z., and Kraska, T. SuperNeurons: Dynamic GPU Memory Management for Training Deep Neural Networks. PPoPP 2018.
28. Jin, H., Liu, B., Jiang, W., Ma, Y., Shi, X., He, B., and Zhao, S. Layer-Centric Memory Reuse and Data Migration for Extreme-Scale Deep Learning on Many-Core Architectures. ACM TACO 2018.
29. Ren, J., Luo, J., Wu, K., Zhang, M., Jeon, H., and Li, D. Sentinel: Efficient Tensor Migration and Allocation on Heterogeneous Memory Systems for Deep Learning. HPCA 2020.
30. Zhao, W., Xie, D., Jia, R., Qian, Y., Ding, R., Sun, M., and Li, P. Distributed Hierarchical GPU Parameter Server for Massive Scale Deep Learning Ads Systems. 2020.
31. Jain, A., Phanishayee, A., Mars, J., Tang, L., and Pekhimenko, G. Gist: Efficient Data Encoding for Deep Neural Network Training. ISCA 2018.
32. DeepSpeed Team. DeepSpeed: Extreme-Scale Model Training for Everyone. 2020.
33. NVIDIA. NVIDIA DGX SuperPOD Delivers World Record Supercomputing to Any Enterprise. 2019.
34. Foley, D., and Danskin, J. Ultra-Performance Pascal GPU and NVLink Interconnect. IEEE Micro, 2017.
35. Oak Ridge National Laboratory. ORNL Launches Summit Supercomputer. 2018.
36. Ben-Nun, T., and Hoefler, T. Demystifying Parallel and Distributed Deep Learning: An In-Depth Concurrency Analysis. ACM Computing Surveys, 2019.
