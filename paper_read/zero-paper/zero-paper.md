# ZeRO 论文精读：16 字节/参数、三级切分与 100B 模型的 15 PFLOPS

> 逐节拆解微软 2020 年论文 ZeRO: Memory Optimizations Toward Training Trillion Parameter Models
>
> 适合读者：想知道“模型状态到底占了多少显存、数据并行还能怎么改”的人

2020 年 5 月，GPT-2 的 1.5B 参数已经不算小，但它的 fp16 权重只有 3GB，却仍然很难在单张 32GB 的 V100 上训练。原因不在权重，而在权重之外：梯度、fp32 主权重、Adam 的一阶矩和二阶矩，以及激活、临时缓冲和显存碎片。微软的 ZeRO（Zero Redundancy Optimizer）论文把这几笔账逐项拆开，然后给出一个很朴素的答案：**既然数据并行在每张卡上都复制了同样的训练状态，那就把这些状态切开，谁负责哪一块，就只存哪一块。**

这篇论文没有提出新模型，也没有提出新优化器。它提出的是一套内存管理方案：ZeRO-DP 把模型状态分成优化器状态、梯度、参数三级来切；ZeRO-R 处理激活、临时缓冲和碎片。用这套方案，论文在 400 张 V100 上把模型做到 170B，在 8B–100B 上平均聚合吞吐 15 PFLOPS，相对当时最好的基线最高约 10 倍加速；不借助模型并行，也能在 128 张卡上训练 13B 模型；微软的 17B Turing-NLG 也是用它端到端训练的。

三个数字先记住：

- **16Ψ**：混合精度 + Adam 下，每个参数要占 16 字节；1.5B 光模型状态就要 24GB，1T 要 16TB；
- **4x / 8x / Nd**：三级切分分别把每卡模型状态降到约 1/4、1/8、1/Nd；通信量是 2Ψ、2Ψ、3Ψ；
- **170B / 400 张 V100 / 15 PFLOPS**：这是 ZeRO-100B 的实测；13B 不用模型并行，17B Turing-NLG 是它的另一个注脚。

读这篇论文最容易混淆的一点，是把“ZeRO”当成一个东西。它其实有三层：ZeRO-DP 是三级切分，ZeRO-R 是三块残差内存优化，ZeRO-100B 是论文真正实现并评测的子集——只做了 Pos+g 和 ZeRO-R，没有做第三级 Pp。后面会反复区分这三层。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | ZeRO: Memory Optimizations Toward Training Trillion Parameter Models |
| 作者 | Samyam Rajbhandari、Jeff Rasley（共同一作）、Olatunji Ruwase、Yuxiong He |
| 机构 | Microsoft |
| 发表 | arXiv:1910.02054v3（2020-05-13）；SC 2020 |
| 方法 | ZeRO-DP 三级切分 + ZeRO-R 三块残差内存优化 |
| 实现 | ZeRO-100B：Pos+g + ZeRO-R，PyTorch，无需改模型 |
| 硬件 | 400 张 V100（25 台 DGX-2），跨机 800 Gbps |
| 结果 | 170B / 400 GPU；15 PFLOPS；13B 无 MP；17B Turing-NLG |

论文的一句话结论是：

**不需要换更大的卡，也不需要重写模型；只要把数据并行中冗余的模型状态按生命周期切开、按需重建，就能用 DP 的计算粒度和通信量，换到 MP 的显存效率。**

先把三种并行和这篇论文的关系摆清楚：

- **数据并行（DP）**：每张卡放一份完整模型，把 batch 切开；反向传播后 all-reduce 梯度。计算粒度大、通信量小，但每卡内存不降。
- **模型并行（MP）**：把一层内的矩阵乘切开，每张卡算一部分；每层都要通信。显存能降，但计算粒度变细，跨机效率掉得快。
- **流水并行（PP）**：按层切，前几层在 GPU A、后几层在 GPU B，用 micro-batch 填流水线；有气泡，batch 要随流水段数增大。
- **ZeRO**：不改模型结构，只改训练状态在 DP 进程间的存放方式。它要的是 DP 的易用性和效率，同时拿到 MP 的显存节省。

论文的标题写的是“Toward Training Trillion Parameter Models”，但真正训练到的最大模型是 170B；1T 是显存和通信分析给出的可行性上界。这个区别很重要，后面“边界”一节会展开。

## 01 | 问题：一张 32GB 的 V100 为什么装不下 1.5B

先算最朴素的账。混合精度训练里，前向和反向用 fp16 的权重和激活；但为了更新参数，优化器还要保留一份 fp32 主权重，以及 Adam 的一阶矩和二阶矩。

| 存储项 | 每参数字节 | 1.5B 合计 |
|---|---|---|
| fp16 权重 | 2 | 3 GB |
| fp16 梯度 | 2 | 3 GB |
| fp32 主权重 | 4 | 6 GB |
| Adam 一阶矩 | 4 | 6 GB |
| Adam 二阶矩 | 4 | 6 GB |
| 合计 | 16 | 24 GB |

论文用 Ψ 表示参数个数，用 K 表示优化器状态的内存倍数。混合精度 Adam 的 K = 12，所以模型状态总共是：

```text
2Ψ（fp16 权重）+ 2Ψ（fp16 梯度）+ KΨ（优化器状态）
= 2Ψ + 2Ψ + 12Ψ
= 16Ψ 字节
```

1.5B 参数就是 24GB。这还没算激活。论文给了一个具体数字：1.5B 的 GPT-2，序列长度 1K、batch 32，激活大约要 60GB；即使用了 activation checkpointing，把激活降到大约平方根级别，也还要约 8GB，而且会带来约 33% 的重算开销。论文脚注给了激活的估算：大约 12 × hidden × batch × seq × layers；层数、hidden、序列、batch 任何一个翻倍，激活都会线性增长。

模型状态之外，还有三块“残差内存”：

- **激活**：前向存下来给反向用。1.5B、seq 1K、batch 32 约 60GB；100B 模型即使做了 checkpointing，也要约 60GB。
- **临时缓冲**：梯度 all-reduce、梯度范数计算等操作，常把所有梯度拼成一个扁平 buffer 来提高带宽。1.5B 的 fp32 扁平 buffer 要 6GB；3B 模型要 12GB。
- **碎片**：显存里明明还有空余，但没有足够大的连续块，分配就会失败。论文观察到，极端情况下还有超过 30% 的显存可用，却已经 OOM。

所以“1.5B 权重只有 3GB”和“单卡训不起来”并不矛盾。权重只是 16Ψ 里的 2Ψ；真正的大头是优化器状态和激活。

![16 字节/参数的显存账](images/fig01-memory.png)

*图 1：1.5B GPT-2 的模型状态约 24GB，激活约 60GB，临时缓冲约 6GB；32GB 的 V100 在模型状态这一层就已经很紧张。*

现有的几条路为什么不够：

**数据并行不降内存。** 每张卡都复制完整的 16Ψ。论文说，32GB 的 GPU 上，基本数据并行在超过 1.4B 参数时就 OOM；不用 ZeRO 时，DP 能跑的最大模型不到 1.5B。

**模型并行降内存，但效率掉得快。** MP 把一层切开，计算粒度变细，每层都要通信；单机内 NVSwitch 有 300 GB/s，跨机 InfiniBand EDR 只有 12.5 GB/s。论文测了一个 40B 模型，用 Megatron-LM 跨两台 DGX-2，每张 V100 只有约 5 TFLOPS，不到硬件峰值的 5%。Megatron 在单台 DGX-2 内能接受的模型规模大约是 16–20B；再往上跨机，效率就撑不住了。

**流水并行有它自己的约束。** GPipe 式的 PP 要把 batch 做到与流水段数成正比，才能填满气泡；batch 太大会影响收敛，也会让激活内存变大。PipeDream 用多份 stale 参数来填气泡，内存效率又下来了。水平切分还会让权重共享、batch norm 这类模型功能变得难实现。

**CPU offload 受 PCIe 带宽限制。** 论文引用此前的工作：最多有 50% 的训练时间花在 GPU-CPU-GPU 的搬运上。

**省内存的优化器会改变优化过程。** Adafactor 一类方法用更粗粒度的统计量换内存，可能影响收敛；ZeRO 不想动优化器本身。

这就是 ZeRO 的出发点：**保留 DP 的计算粒度和通信量，只把冗余的模型状态去掉。**

## 02 | 核心洞察：不是所有状态都必须一直存在

ZeRO-DP 建立在三个观察上：

1. **DP 的扩展效率比 MP 好。** MP 降低计算粒度、增加通信；过了某个点，单卡效率下降，跨机更明显。DP 的计算粒度更高、通信量更低。
2. **DP 的内存效率差，是因为模型状态被复制了。** MP 把状态切开，所以省内存。
3. **DP 和 MP 都把整个训练过程需要的状态静态地留在显存里，但并不是所有状态时刻都需要。** 比如某一层的参数，只在这一层的前向和反向时需要；优化器状态只在参数更新时需要。

第三点是 ZeRO 的关键。它把“存什么”从静态变成动态：**每个进程只长期保存自己负责的那一份；需要别人的部分时，再通信取回来；用完就释放。**

按这个思路，论文把内存分成两类：

| 类别 | 内容 | 对应方案 |
|---|---|---|
| 模型状态 | 优化器状态、梯度、参数 | ZeRO-DP |
| 残差状态 | 激活、临时缓冲、碎片 | ZeRO-R |

ZeRO-DP 的最终目标是：每卡模型状态随 DP 度数 Nd 线性下降，同时通信量尽量接近标准 DP。ZeRO-R 的目标是：把模型状态之外的三块也压下去，避免它们成为第二瓶颈。

## 03 | 第一级 Pos：切优化器状态

假设 DP 度数是 Nd。把优化器状态分成 Nd 份，第 i 个进程只保存、只更新第 i 份。这样每个进程只需要 Nd 分之一的优化器状态，也只更新 Nd 分之一的参数。一个训练 step 结束后，再做一次 all-gather，把所有人更新后的参数收集完整。

内存账变成：

```text
fp16 权重 2Ψ + fp16 梯度 2Ψ + 优化器状态 12Ψ/Nd
= 4Ψ + 12Ψ/Nd
```

当 Nd 很大时，第二项趋近于 0，每卡模型状态从 16Ψ 降到约 4Ψ，也就是 **4 倍**。

论文的例子是 7.5B 模型、Nd=64、K=12：

```text
标准 DP：16 × 7.5 = 120 GB
Pos：    4 × 7.5 + 12 × 7.5 / 64
       = 30 + 1.406
       = 31.4 GB
```

120GB 降到 31.4GB，刚好压到 32GB 以下。

为什么是 4 倍，而不是 16 倍？因为 16Ψ 里，优化器状态占 12Ψ，权重和梯度占 4Ψ。Pos 只把 12Ψ 切成 1/Nd，4Ψ 仍然每卡一份；当 Nd 很大时，12Ψ/Nd 趋近 0，剩下的就是 4Ψ。所以 Pos 的天花板是 4 倍，不是 16 倍。

通信方面，标准 DP 的梯度 all-reduce 可以拆成 reduce-scatter + all-gather，各移动 Ψ 个元素，总共 2Ψ。Pos 只让每个进程拿到自己负责的那一份梯度，所以梯度归约可以用 reduce-scatter，只移动 Ψ；参数更新后再 all-gather 一次，也移动 Ψ。两项相加还是 2Ψ，和标准 DP 相同。

这就是论文说的“Pos 有 4 倍内存节省，通信量与 DP 相同”。但要注意，Pos 只切了优化器状态：**参数和梯度仍然每卡一份**，所以每卡还有 4Ψ 的下限。

## 04 | 第二级 Pg：再切梯度

既然每个进程只更新自己那一份参数，它其实只需要那一份参数对应的、已经归约好的梯度。别的梯度对它没用。

于是 Pg 的做法是：反向传播中，每层梯度一产生，就只 reduce 到负责该参数分片的进程；归约完立刻释放，不再保留完整梯度。实现上用一个 bucketization 策略，把一个分片对应的梯度装进 bucket，整桶做 reduce，和 NVIDIA AMP 把梯度 all-reduce 分桶的思路类似，只是这里做的是 reduce-scatter 而不是 all-reduce。

内存账变成：

```text
fp16 权重 2Ψ + （fp16 梯度 2Ψ + 优化器状态 12Ψ）/ Nd
= 2Ψ + 14Ψ/Nd
```

Nd 很大时，第二项趋近于 0，每卡模型状态从 16Ψ 降到约 2Ψ，也就是 **8 倍**。

7.5B、Nd=64：

```text
2 × 7.5 + 14 × 7.5 / 64
= 15 + 1.64
= 16.6 GB
```

从 120GB 降到 16.6GB。通信量仍然是 2Ψ：梯度 reduce-scatter Ψ + 参数 all-gather Ψ。

为什么是 8 倍？因为 Pg 把梯度的 2Ψ 和优化器状态的 12Ψ 一起切了，只有权重的 2Ψ 还完整保留；14Ψ/Nd 趋近 0 时，剩下的就是 2Ψ。8 倍是 Pos+g 的天花板。

这一级就是后来 DeepSpeed 里的 ZeRO stage 2，也是 ZeRO-100B 实际使用的最高切分级别。

## 05 | 第三级 Pp：再切参数

第三级把参数本身也切开。每个进程只长期保存自己负责的那 1/Nd 参数；前向传播到某一层时，负责该分片的进程把参数 broadcast 给所有人，算完就丢掉；反向传播再按相反顺序 all-gather 一次。

内存账最简单：

```text
16Ψ / Nd
```

7.5B、Nd=64：120GB / 64 = 1.88GB。128B、Nd=64：2048GB / 64 = 32GB。1T、Nd=1024：16000GB / 1024 = 15.6GB。

这就是论文说的“模型大小可以随设备数线性扩展”：只要设备足够多，聚合显存总是能把模型状态装下。论文的原话是“arbitrary size”，但这句话只针对模型状态；激活、临时缓冲和算力仍然是限制。

通信量增加到 3Ψ：

```text
前向 all-gather 参数：Ψ
反向 all-gather 参数：Ψ
梯度 reduce-scatter：  Ψ
合计：                3Ψ = 1.5 × 标准 DP
```

前向的 all-gather 可以按分片流水化：算到哪一片，就取哪一片，算完就释放，不需要一次性把所有参数 materialize 出来。反向同理，只是顺序反过来。这就是“用时间换空间”的具体做法：参数在需要时临时存在，不需要时不在显存里。

为什么是 Nd 倍？因为 Pp 把 16Ψ 全部切开，连权重也不留完整副本；每卡只剩 16Ψ/Nd。代价是每次前向和反向都要从别的进程取参数。可以用一个简化的时间线理解：

```text
前向：取 P0 → 算第 0 段 → 释放 P0
      取 P1 → 算第 1 段 → 释放 P1
      ...
反向：按相反顺序再取一遍，算梯度
更新：每个进程只更新自己的分片
```

这就是“按需 materialize”：同一时刻显存里只有当前段需要的参数，而不是整个模型。

这一级对应后来的 DeepSpeed ZeRO stage 3 和 PyTorch FSDP 的核心思想。但要注意：**论文写作时，ZeRO-100B 只实现了 Pos+g，没有实现 Pp。** 论文说计划在 2020 年 5 月底发布完整实现，并扩展到 1T；1T 的数字是分析，不是实测。

![三级切分与内存账](images/fig02-stages.png)

*图 2：Pos 只切优化器状态，Pos+g 再切梯度，Pos+g+p 再切参数；每卡模型状态依次是 16Ψ、4Ψ、2Ψ、16Ψ/Nd。*

## 06 | 一张表看清三级切分

论文 Table 1 给了三个模型规模、不同 Nd 下的每卡模型状态。挑三组关键数字：

| 模型与阶段 | 每卡模型状态 | 说明 |
|---|---|---|
| 7.5B · 标准 DP | 120 GB | 16Ψ |
| 7.5B · Pos（Nd=64） | 31.4 GB | 刚好进 32GB |
| 7.5B · Pos+g（Nd=64） | 16.6 GB | 8x |
| 7.5B · Pos+g+p（Nd=64） | 1.88 GB | 64x |
| 128B · 标准 DP | 2048 GB | 16Ψ |
| 128B · Pos（Nd=64） | 536 GB | 约 4x |
| 128B · Pos+g（Nd=64） | 284 GB | 约 8x |
| 128B · Pos+g+p（Nd=64） | 32 GB | 刚好进 32GB |
| 1T · 标准 DP | 16 TB | 16Ψ |
| 1T · Pos（Nd=1024） | 4011 GB | 约 4x |
| 1T · Pos+g（Nd=1024） | 2013 GB | 约 8x |
| 1T · Pos+g+p（Nd=1024） | 15.6 GB | 1024x |

这张表只算模型状态，不含激活、临时缓冲和碎片。它的意义是给出一个上界：**如果连模型状态都装不下，后面的优化无从谈起；如果模型状态装下了，还要看 ZeRO-R 能不能把残差内存压下去。**

以 7.5B 为例，Nd=16 时 Pos 是 35.6GB，还进不了 32GB；Nd=64 时 Pos 是 31.4GB，才刚进去。Pos+g 在 Nd=16 时是 21.6GB，Pos+g+p 在 Nd=16 时是 7.5GB。也就是说，同样一个 7.5B 模型，想用 16 张卡跑，就要至少上到 Pos+g；想用 64 张卡跑，Pos 就够了。这张表不是“越大越好”，而是“给定卡数，选成本最低的级别”。

![三个模型规模的每卡模型状态](images/fig03-ledger.png)

*图 3：7.5B 用 Pos 就能进 32GB；128B 要三级全开；1T 要 1024 路三级全开。蓝色表示不超过 32GB。*

论文还有一张 Table 2，把 MP 和 DP 组合起来算理论上限：

| 并行配置 | Pos+g+p 理论最大模型 | 实测 Pos 最大模型 |
|---|---|---|
| 1 路 MP × 64 GPU | 128B | 6.2B |
| 2 路 MP × 128 GPU | 256B | 12.5B |
| 4 路 MP × 256 GPU | 0.5T | 25B |
| 8 路 MP × 512 GPU | 1T | 50B |
| 16 路 MP × 1024 GPU | 2T | 100B |

这张表要小心读。左边是理论值，右边是实测的 Pos（不是 Pos+g+p）；论文说实测与理论“吻合”，但 64 GPU 那一行理论 Pos 是 7.6B，实测是 6.2B，并不是精确相等。更准确的说法是：**理论值给出的是乐观上界，实测值受激活、碎片和实现开销影响，会低一些。**

## 07 | ZeRO-R：模型状态之外的三块内存

ZeRO-DP 把模型状态压下去之后，残差内存就成了第二瓶颈。ZeRO-R 针对三块分别处理。

### Pa：切分激活检查点

模型并行有一个隐藏的内存浪费：MP 切了参数，但激活常常是复制的。比如一个线性层按列切到两张卡，每张卡都要完整的输入激活才能算自己那一列。于是同一个激活在每张 MP 卡上都存了一份。

Pa 的做法是：前向算完一层后，把输入激活按 MP 度数切分，每张卡只存自己那一份；反向需要重算时，再用 all-gather 把完整激活临时拼出来，算完释放。它和 activation checkpointing 配合使用：存的是切分后的 checkpoint，而不是复制版。

论文的例子：100B 模型、batch 32、seq 1024、MP=16，每层存一个激活检查点，复制版要每卡约 33GB；Pa 之后降到约 2GB，正好是 16 倍。如果显存还是不够，可以把这些切分后的检查点 offload 到 CPU，也就是 Pa+cpu，激活内存几乎降到 0，代价是 CPU 与 GPU 之间多一倍的数据移动（相对 Pa）。

Pa 的通信开销很小。Megatron 的一个 Transformer block，在带 activation checkpointing 时，前向 2 次 all-reduce、重算 2 次、反向 2 次，共 6 次 all-reduce；每次 all-reduce 的通信量是 2×seq×hidden，所以总共是 12×seq×hidden。Pa 只增加一次 all-gather，通信量是 seq×hidden，约为原来的 1/12，也就是不到 10%。

Pa 还有一个间接收益：激活内存降了，batch 就能开大。MP 度数最多 16（一台 DGX-2），batch 最多可以放大 16 倍；而 DP 的通信量与 batch 成反比，所以 DP 通信量最多可以降一个数量级。这是“用 MP 通信换 DP 通信”的 trade-off。

### CB：固定大小的临时缓冲

梯度 all-reduce、梯度范数等操作，喜欢把所有参数拼成一个扁平 buffer，因为大消息的 all-reduce 带宽更高。但这个 buffer 的大小随模型线性增长：3B 模型的 32 位 buffer 要 12GB。

CB 的做法是：模型大到一定程度后，不再用“和模型一样大”的 buffer，而是用一个固定大小的、性能仍然不错的 buffer。buffer 大小不再随模型增长，内存上限就可控了。

### MD：显存碎片整理

碎片来自长生命周期和短生命周期张量的交错。前向带 checkpointing 时，被丢弃的激活是短生命，checkpoint 是长生命；反向时，参数梯度是长生命，激活梯度和临时 buffer 是短生命。反复分配、释放，就会出现“总空闲够、连续块不够”的情况。

MD 的做法是：预分配连续的显存块，把 activation checkpoint 和梯度在产生时复制进去。这样既避免了 OOM，也减少了分配器寻找连续块的时间。论文观察到，极端情况下 30% 显存可用却 OOM；MD 就是针对这种场景。

碎片最难排查的地方在于，它不表现为“显存不够”，而表现为“明明还有显存却分配失败”。训练脚本看到的 free memory 可能很乐观，但分配器要的是连续块；一旦碎片化，报错点会落在一次看似普通的小分配上，和前一次大分配没有明显关系。

| 组件 | 针对的内存 | 做法 |
|---|---|---|
| Pa | 激活检查点 | 按 MP 度数切分，用时 all-gather |
| CB | 临时缓冲 | 固定大小，不随模型线性增长 |
| MD | 碎片 | 预分配连续块，搬运检查点和梯度 |

要注意，Pa 主要针对 MP 场景：纯 DP 下每张卡的激活对应不同数据，本来就不是“复制”的。所以 ZeRO-R 的 Pa 是和 MP 配合使用的；如果没有 MP，ZeRO-DP 仍然是主角。

## 08 | 通信账：2Ψ、2Ψ、3Ψ

ZeRO 省了内存，代价是什么？论文把通信量算得很清楚。

标准 DP 的梯度 all-reduce 用两步实现：先 reduce-scatter，把不同部分归约到不同进程；再 all-gather，把归约结果收集到所有进程。两步各移动 Ψ 个元素，总共 2Ψ。

| 方案 | 通信量 | 相对标准 DP |
|---|---|---|
| 标准 DP（all-reduce） | 2Ψ | 1× |
| Pos | 2Ψ | 1× |
| Pos+g | 2Ψ | 1× |
| Pos+g+p | 3Ψ | 1.5× |

Pos 和 Pos+g 之所以能保持 2Ψ，是因为它们把“梯度 all-reduce”换成了“梯度 reduce-scatter + 参数 all-gather”：前者 Ψ，后者 Ψ，合计还是 2Ψ。Pp 多出来的一次 all-gather，是前向按需取参数；反向还要再取一次，所以总共 3Ψ。

这里有两个容易误读的地方。

第一，**1.5 倍是字节数，不是端到端时间。** 论文的通信分析假设带宽 bound，忽略了延迟；实际训练中，all-gather 和 reduce-scatter 可以和计算重叠，Pp 的参数 all-gather 也可以按层流水。所以 1.5 倍通信量不一定带来 1.5 倍训练时间。

第二，**“通信量与 DP 相同”是就模型状态切分而言的。** ZeRO-R 的 Pa 会增加 MP 通信，虽然不到 10%，但它换来的是激活内存下降和 batch 放大；Pa+cpu 还会增加 CPU-GPU 搬运。这些都要单独算。

![通信量的三级账](images/fig04-comm.png)

*图 4：标准 DP、Pos、Pos+g 都是 2Ψ；Pp 是 3Ψ。Pa 只给每层 MP 通信增加约 1/12。*

## 09 | 实现：ZeRO-100B 到底实现了什么

论文的实现叫 ZeRO-100B，目标是高效支持约 100B 参数的模型——比当时最大的公开模型大一个数量级，又在 1K V100 的算力范围内。

它实现了：

- ZeRO-DP 的 Pos 和 Pg（也就是 stage 1 + stage 2），没有实现 Pp（stage 3）；
- ZeRO-R 的 CB、MD、Pa，以及可选的 Pa+cpu；
- PyTorch 实现，接口兼容任意 torch.nn.Module；用户只需要包一层，不需要改模型；
- 可以和 Megatron-LM 的 MP 组合使用。

为什么论文没有先实现 Pp？因为 Pp 的参数 all-gather 要按层调度，和反向传播顺序、activation checkpointing、bucket 划分都耦合，实现复杂度比 Pos/Pg 高。论文选择先把 Pos+g 做扎实，用 170B 证明“纯 DP + 两级切分”已经能覆盖 100B 量级，再把 Pp 留作下一步。这个取舍也解释了为什么论文的 1T 数字是分析而不是实测。

论文用的集群是 400 张 V100（25 台 DGX-2），跨机 800 Gbps。基线有两个：不用 MP 时用 PyTorch DDP；用 MP 时用 2019 年 9 月版的 Megatron-LM。

论文把不同优化组合编成 C1–C5：

| 配置 | ZeRO-DP | ZeRO-R |
|---|---|---|
| C1 | Pos | CB + MD |
| C2 | Pos | CB + MD + Pa |
| C3 | Pos+g | CB + MD |
| C4 | Pos+g | CB + MD + Pa |
| C5 | Pos+g | CB + MD + Pa+cpu |

实验模型都是 GPT-2 风格的 Transformer，层数、hidden size、注意力头数随规模变化。挑几个配置看 MP 度数：

| 模型 | 层 / hidden | ZeRO 的 MP |
|---|---|---|
| 1.5B | 48 / 1600 | 1 |
| 8B | 72 / 3072 | 4 |
| 40B | 88 / 6144 | 4 |
| 60B | 132 / 6144 | 16 |
| 100B | 125 / 8192 | 16 |
| 170B | 212 / 8192 | 16 |

这里按 Table 5 的 Figure 2 配置取 40B/60B 的 hidden=6144；论文 Table 4 把这两档写成 4096，和 Table 5 对不上，按参数量估算 6144 更合理。

可以看到，ZeRO 尽量把 MP 限制在单机 16 路以内，跨机部分交给 DP。这正是它相对“跨机 MP”的优势：不需要让模型并行跨节点；跨机只剩 DP 的梯度/参数通信，不会每层都撞上 12.5 GB/s 的跨机带宽。

ZeRO 和 MP 也不是二选一。论文说，有了 ZeRO，单纯为了“装下模型”而使用 MP 的必要性下降；ZeRO-DP 在降每卡内存上至少和 MP 一样有效，有时还更好，因为 MP 不一定能把模型均分。但 MP 仍有两个用途：一是配合 ZeRO-R 降激活内存；二是在小模型上，当纯 DP 的聚合 batch 太大、影响收敛时，用 MP 来限制 batch。两者组合时，每卡内存最多可以降 Nd × Nm 倍。这也是论文说“1T 可以放在 1024 张卡上，用 16 路 MP + 64 路 DP”的依据。

## 10 | 结果：170B、15 PFLOPS、10x

先看模型规模和速度。

论文的核心结果是：**ZeRO-100B 在 400 张 V100 上跑 170B 参数模型，模型规模是 Megatron-LM 的 8 倍以上；8B–100B 的平均聚合吞吐达到 15 PFLOPS，超过峰值的 30%；相对当时最好的基线，最高有 10 倍加速。**

几个具体数字：

- 100B 模型：每 GPU 约 38 TFLOPS，400 张卡聚合超过 15 PFLOPS；
- 170B 模型：400 张卡，MP=16，需要 Pa+cpu 才能不 OOM；
- 13B 模型：不用 MP，128 张卡，每 GPU 平均超过 40 TFLOPS；
- 17B Turing-NLG：每 GPU 41.4 TFLOPS，Webtext-103 困惑度 10.21。

基线为什么掉得快？因为 Megatron 要用越来越大的 MP 才能装下大模型，而 MP 一跨节点，带宽就从 NVSwitch 的 300 GB/s 掉到 InfiniBand EDR 的 12.5 GB/s。论文测的 40B 模型跨两台 DGX-2，每张 V100 只有约 5 TFLOPS，不到峰值的 5%。

挑几组 Figure 2 的配置，能看出对比口径：

| 模型 | ZeRO（MP / batch） | 基线（MP / batch） |
|---|---|---|
| 1.5B | 1 / 24 | 2 / 16 |
| 8B | 4 / 64 | 8 / 8 |
| 40B | 4 / 12 | 32 / 4 |
| 60B | 16 / 64 | 64 / 4 |
| 80B | 16 / 32 | 128 / 4 |
| 100B | 16 / 32 | 128 / 2 |
| 120B | 16 / 24 | 128 / 2 |
| 140B | 16 / 16 | 128 / 2 |
| 170B | 16 / 12 | 256 / 2 |

ZeRO 这一侧都是 400 张卡；基线因为 MP 度数要整除 GPU 数，取了 384 或 256。这张表里有三个重要口径：

1. **基线的 GPU 数有时是 384 或 256，不是 400。** 因为 MP 度数必须整除 GPU 数，而论文只有 400 张卡；基线取的是能装下模型的最小 2 的幂。作者明确说，这反而给了基线优势：卡更少，通信压力更小；170B 那行基线甚至是 DP=1，没有 DP 通信。
2. **ZeRO 的 per-GPU batch 通常更大。** 比如 8B 是 64 对 8，100B 是 32 对 2。ZeRO 省了内存，就能开更大的 batch，提高算术强度；所以“10 倍加速”里有一部分来自 batch 变大，不只是通信变少。
3. **基线是 2019 年 9 月的 Megatron-LM。** 更晚的 Megatron 实现会更强；这篇论文比的是当时的状态。

### 超线性扩展：吞吐涨得比 GPU 快

论文观察到一个反直觉的现象：在 64–400 张卡的区间，GPU 数翻倍，吞吐不止翻倍。Figure 3 用 60B 模型做了这个实验：

| GPU 数 | 每卡 batch | 全局 batch |
|---|---|---|
| 64 | 16 | 64 |
| 128 | 48 | 384 |
| 256 | 48 | 768 |
| 400 | 64 | 1600 |

原因是 ZeRO-DP 的内存节省随 DP 度数增加：卡越多，每卡模型状态越小，能开的 per-GPU batch 越大；batch 越大，算术强度越高，每卡吞吐就越高。于是总吞吐随 GPU 数超线性增长。

但这不是“固定工作量下的超线性加速”。全局 batch 从 64 涨到 1600，涨了 25 倍；GPU 只涨了 6.25 倍。读这个结果时，要把它理解成“ZeRO 让大 batch 变得可行，从而提高了吞吐”，而不是“同样的训练任务，用更多卡能超线性缩短时间”。论文自己也说，batch 太大可能影响收敛，只是在这些大模型上，即使 1K GPU，batch 仍然在合理范围内。

### 13B 不用模型并行

论文的另一个结果是“民主化”：ZeRO-100B 可以在 128 张 GPU 上训练 13B 模型，不需要 MP 或 PP，也不需要改模型。每 GPU 平均超过 40 TFLOPS。相比之下，不用 ZeRO 时，PyTorch DDP 在 1.4B 就 OOM，能跑的最大模型不到 1.5B，每 GPU 不到 20 TFLOPS。

13B 这个数字比当时公开的最大模型 T5-11B 还大。它的意义不是“单卡能训 13B”，而是“不需要模型并行专家，也能用纯 DP 训 13B”。因为纯 DP 没有 MP 的层内通信，这类模型可以在没有 NVLink/NVSwitch 这类高速互联的低端节点上训练。当然，128 张卡仍然是一笔不小的资源；“民主化”是相对 MP/PP 的使用门槛而言的。

### Turing-NLG：17B 的注脚

论文写作时，微软用 ZeRO-100B 端到端训练了 17B 的 Turing-NLG，成为当时最大的语言模型。它在 Webtext-103 上的困惑度是 10.21，每 GPU 41.4 TFLOPS，训练了 300K 迭代。论文把它和 Megatron-LM 8.3B 的验证困惑度曲线放在一起，作为 ZeRO 能训大模型的证据。

这个结果要注意时间：论文说“as of May 12th, 2020”是当时最大；后来很快被更大的模型超过。它是一个历史注脚，不是永久纪录。

### 不同优化组合的收益

论文用 C1–C5 拆解了每个优化的贡献。最大可训练模型规模大致是：

| 配置 | 最大模型 | 关键变化 |
|---|---|---|
| C1 | 40B | Pos |
| C2 | 60B | 加 Pa，激活降 16 倍 |
| C4 | 140B | 加 Pos+g，模型状态减半 |
| C5 | 150B | 加 Pa+cpu，激活几乎归零 |

论文没有单列 C3 的上限；C3 是 C4 去掉 Pa，激活内存更大，所以上限低于 C4。从 C1 到 C2，模型从 40B 涨到 60B，靠的是 Pa 把激活内存降了 16 倍；从 C2 到 C4，涨到 140B，靠的是 Pos+g 把模型状态减半；从 C4 到 C5，涨到 150B，靠的是把切分后的激活检查点 offload 到 CPU。170B 则需要 C5 才能跑起来。

但 C5 不是免费的。论文的 Figure 8 显示，60B 模型用 C5 反而比 C4 慢：虽然内存更省，但激活要在 CPU 和 GPU 之间搬。只有在模型大到不用 C5 就 OOM，或者不用 C5 只能开很小 batch 时，C5 才划算。论文还观察到，40B 模型从 C4 到 C5，PyTorch 的 cached memory 并没有下降；100B 才明显下降，因为激活内存占比更大。论文说，训练时会根据情况决定是否打开 Pa+cpu。

![从 1.5B 到 1T：实测与推算](images/fig05-ladder.png)

*图 5：1.4B 是 DDP 的 OOM 边界；13B 可以纯 DP；100B/170B 是 ZeRO-100B 的实测；1T 是 1024 卡上的可行性分析。*

## 11 | 1T 参数：可行性分析与算力缺口

论文最常被引用的一句话是“1T 参数可以在 1024 张 GPU 上训练”。这句话的完整语境是：

- 1T 参数、混合精度 Adam，模型状态约 16TB；
- 1024 张 32GB V100，总显存 32TB；
- 16TB / 1024 = 16GB/卡，装得下；
- 如果用 Pos+g+p，每卡模型状态就是 16Ψ/Nd = 15.6GB；
- 如果再叠加 16 路 MP + 64 路 DP，理论上可以装下 2T。

这只是显存账。论文紧接着算了算力账：

- BERT-Large 在 1024 张 DGX-2H 上训 67 分钟；
- 1T 模型的计算量大约是 BERT-Large 的 3000 倍（1T / 330M）；
- 即使假设序列长度和样本数与 BERT-Large 相同，也要约 140 天；
- 实际中样本数和序列长度都会随模型增大而增加，训练时间会超过一年；
- 要在合理时间内训 1T，需要 exaflop 级系统。

所以论文的结论是谨慎的：**ZeRO 解决了“装得下”这个系统问题，但没有解决“算得起”。** 1T 是一个可行性上界，不是一篇训练报告。

## 12 | 边界：这篇论文没解决什么

把论文自己的说明和读表时能看到的问题放在一起，有几条必须记住。

**第一，ZeRO-100B 不是完整的 ZeRO。** 它只实现了 Pos+g，没有实现 Pp（stage 3）。170B 是实测，1T 是分析；论文说完整实现计划在 2020 年 5 月底发布。把“ZeRO 能训 1T”当成“论文已经训了 1T”，是误读。

**第二，“8 倍模型规模”的基线有歧义。** 论文一处说 Megatron 在单台 DGX-2 内能接受 16–20B，170B / 20B ≈ 8.5 倍；另一处说 Megatron 不能高效扩展到 40B 以上，170B / 40B ≈ 4.25 倍。两个说法都对，但比较对象不同：8 倍是相对“能高效训练的最大模型”，4 倍是相对“还能跑但效率已经不好的阈值”。引用时要写清基线。

**第三，“10 倍加速”不是通用加速比。** 它是相对当时的 SOTA 基线、在相同模型规模下测的，而且 ZeRO 的 per-GPU batch 通常更大，基线有时还用更少的 GPU。这个数字说明 ZeRO 在大模型上优势明显，不能外推成“任何模型都能快 10 倍”。

**第四，超线性是吞吐的超线性，不是固定工作量的超线性。** 60B 实验里，全局 batch 从 64 涨到 1600；GPU 翻倍时吞吐不止翻倍，部分原因是 batch 也变大了。固定 batch 下的扩展曲线会不一样。

**第五，通信分析是带宽 bound 的。** 论文算的是字节数，忽略了延迟、拥塞和重叠。1.5x 通信量不等于 1.5x 时间；反过来，实际系统里 all-gather/reduce-scatter 的重叠效果也会影响结论。

**第六，Table 1 只算模型状态。** 它不含激活、临时缓冲和碎片；真正的“能不能装下”要看 ZeRO-R。论文的 C1–C5 实验就是用来说明这一点的：同样的模型状态，激活处理不好，还是 OOM。

**第七，Pos/Pg 的“通信量与 DP 相同”依赖具体实现。** 它假设梯度用 reduce-scatter、参数用 all-gather；如果实现里仍然做完整 all-reduce，再额外 all-gather 参数，通信量就会变成 3Ψ。论文的账是算法层的账，落到代码还要看 bucket、重叠和通信库。

**第八，Pa 主要针对 MP。** 纯 DP 下每张卡的激活对应不同数据，不存在“MP 复制激活”的问题；Pa 的收益主要在 MP + DP 组合的场景。Pa+cpu 还会引入 PCIe 搬运，并不总是更快。

**第九，Turing-NLG 的“最大”有时效。** 论文说的是 2020 年 5 月 12 日当时最大；这个纪录很快就被刷新了。它是一个工程证据，不是长期结论。

**第十，基线是 2019 年 9 月的 Megatron-LM。** 更晚的 Megatron-LM、Megatron-DeepSpeed 和 FSDP 都进步了；这篇论文的对比是当时的状态，不是今天的 SOTA。

**第十一，模型配置不是受控的 scaling law 实验。** 不同规模改了层数、hidden size、注意力头数，也改了 MP 和 batch；它证明的是“这套系统能跑这么大”，不是“规模与精度的因果关系”。

**第十二，评测以吞吐为主。** 下游精度只给了 Turing-NLG 的 Webtext-103 困惑度；没有做多任务、零样本或微调的系统评测。ZeRO 不改优化器，理论上不影响收敛，但大 batch 对收敛的影响论文只是引用此前工作，没有自己展开。

**第十三，Table 2 的“实测与理论吻合”要打折。** 64 GPU 那一行，理论 Pos 是 7.6B，实测是 6.2B；论文把它描述为“提供现实的上界”，而不是精确相等。读表时把理论值当上限，把实测值当参考。

**第十四，论文没有讨论训练状态的保存与恢复。** Pp 把参数切到不同进程后，checkpoint 不再是简单保存一份完整模型；恢复时也要按分片重组。对超大规模训练来说，这是工程上必须补的一课，但不在论文范围内。

**第十五，论文没有讨论容错和弹性。** 400 张卡训练几天到几周，节点故障是常态；ZeRO 的切分让状态分布更复杂，故障恢复也更复杂。论文的评测是理想集群上的吞吐，不是生产环境的可用性。

## 13 | 结论：ZeRO 留下了什么

把论文放回 2020 年的语境，它的贡献可以概括为三条。

**第一，一笔算清楚的显存账。** 16Ψ 的分解——2Ψ 权重、2Ψ 梯度、12Ψ 优化器状态——成了后来讲大模型显存时最常用的起点。它把“模型多大”拆成“模型状态多大、激活多大、碎片多少”，让显存优化从经验变成可以逐项计算的工程。

**第二，一套按生命周期切分的方案。** 优化器状态、梯度、参数分三级切；每级对应不同的内存节省和通信量：4x/2Ψ、8x/2Ψ、Nd/3Ψ。这套方案的美妙之处在于，它没有改变优化器，也没有改变模型结构，只是改变了状态在进程间的存放方式。

**第三，一个可复用的系统证据。** 170B、400 张 V100、15 PFLOPS、13B 无 MP、17B Turing-NLG。它证明了纯 DP 路线也能训大模型，不必一上来就写 MP/PP。论文开源的 DeepSpeed 后来把 ZeRO stage 1/2/3 变成大模型训练的基础设施；FSDP 也走了同一条“切参数、按需 all-gather”的路。这些是论文之后的事，但源头在这篇论文里。

如果只记三句话：

1. **显存账先算清**：16 字节/参数，模型状态是大头，激活、临时缓冲和碎片是第二战场；1.5B 的 3GB 权重只是冰山一角。
2. **切分要按生命周期**：优化器状态、梯度、参数分三级切；每卡内存从 16Ψ 降到 4Ψ、2Ψ、16Ψ/Nd，通信量从 2Ψ 到 3Ψ。
3. **ZeRO 的边界要记住**：它用 DP 的易用性换 MP 的显存效率；100B/170B 是实测，1T 是可行性分析；超线性是吞吐故事，不是固定工作量的加速故事。

用一句话收束：

**ZeRO 的真正贡献，不是把某一个模型训大，而是把“大模型装不下”从硬件问题，变成了一个可以按状态生命周期来管理、可以逐项算通信账的系统问题。**

## 参考文献

1. Rajbhandari, S., Rasley, J., Ruwase, O., and He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC 2020. arXiv:1910.02054.
2. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
3. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
4. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., and Sutskever, I. Language Models are Unsupervised Multitask Learners. 2019.
5. Devlin, J., Chang, M.-W., Lee, K., and Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
6. Huang, Y., et al. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019. arXiv:1811.06965.
7. Harlap, A., et al. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. 2018. arXiv:1806.03377.
8. Narayanan, D., et al. PipeDream: Generalized Pipeline Parallelism for DNN Training. SOSP 2019.
9. Shazeer, N., et al. Mesh-TensorFlow: Deep Learning for Supercomputers. NeurIPS 2018. arXiv:1811.02084.
10. Chen, T., Xu, B., Zhang, C., and Guestrin, C. Training Deep Nets with Sublinear Memory Cost. 2016. arXiv:1604.06174.
11. Micikevicius, P., et al. Mixed Precision Training. ICLR 2018. arXiv:1710.03740.
12. Kingma, D. P., and Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
13. Shazeer, N., and Stern, M. Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML 2018. arXiv:1804.04235.
14. Anil, R., Gupta, V., Koren, T., and Singer, Y. Memory-Efficient Adaptive Optimization for Large-Scale Learning. 2019. arXiv:1901.11150.
15. Pudipeddi, B., Mesmakhosroshahi, M., Xi, J., and Bharadwaj, S. Training Large Neural Networks with Constant Memory using a New Execution Algorithm. 2020. arXiv:2002.05645.
16. Rhu, M., Gimelshein, N., Clemons, J., Zulfiqar, A., and Keckler, S. W. vDNN: Virtualized Deep Neural Networks for Scalable, Memory-Efficient Neural Network Design. MICRO 2016.
17. Jain, A., Phanishayee, A., Mars, J., Tang, L., and Pekhimenko, G. Gist: Efficient Data Encoding for Deep Neural Network Training. ISCA 2018.
18. Jain, P., et al. Checkmate: Breaking the Memory Wall with Optimal Tensor Rematerialization. 2019. arXiv:1910.02653.
19. Wang, L., et al. SuperNeurons: Dynamic GPU Memory Management for Training Deep Neural Networks. 2018. arXiv:1801.04380.
20. McCandlish, S., Kaplan, J., Amodei, D., and OpenAI Dota Team. An Empirical Model of Large-Batch Training. 2018. arXiv:1812.06162.
21. Microsoft. Turing-NLG: A 17-billion-parameter language model by Microsoft. 2020.
22. Rajbhandari, S., et al. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC 2021. arXiv:2101.06840.
23. Rajbhandari, S., et al. ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning. SC 2021. arXiv:2104.07857.
24. Zhao, Y., et al. PyTorch FSDP: Experiences on Scaling Fully Sharded Data Parallel. VLDB 2023. arXiv:2304.11277.
25. Narayanan, D., et al. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC 2021. arXiv:2104.04473.
26. Smith, S., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model. 2022. arXiv:2201.11990.
27. Zhang, S., et al. OPT: Open Pre-trained Transformer Language Models. 2022. arXiv:2205.01068.
28. Scao, T. L., et al. BLOOM: A 176B-Parameter Open-Access Multilingual Language Model. 2022. arXiv:2211.05100.
29. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
30. NVIDIA. NVIDIA Tesla V100 GPU Architecture. 2017.
