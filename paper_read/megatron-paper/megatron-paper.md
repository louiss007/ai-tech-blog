# Megatron-LM 论文精读：8.3B 参数、512 张 V100 与 76% 的扩展效率

> 逐节拆解 NVIDIA 2019 年论文 Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism
>
> 适合读者：想知道“模型装不进一张卡”之后，工程上到底怎么继续 scale 的人

2019 年，GPT-2 的 1.5B 参数已经让很多人开始讨论“模型太大，不敢放”；BERT-Large 的 336M 还是主流上限。NVIDIA 的这篇论文问了一个更工程化的问题：当参数、梯度和优化器状态已经超过单张 V100 的 32GB，除了换更大的卡，还有没有别的路？

答案不是新编译器，也不是新框架，而是在 PyTorch 里插入几个 all-reduce：把 Transformer 一层里的矩阵乘按列、按行切开，让每张卡只算一部分，算完再同步。用这套办法，论文在 512 张 V100 上训到 8.3B 参数，整个应用维持 15.1 PFLOPS，相对单卡强基线有 76% 的扩展效率；GPT-2 风格的模型在 WikiText103 上做到 10.81 困惑度，LAMBADA 66.51%，BERT 风格的 3.9B 模型在 RACE 上做到 89.5%，5 路集成 90.9%。

三个数字先记住：

- 8.3B 参数，512 张 V100，8 路模型并行；
- 15.1 PFLOPS，单卡基线 39 TFLOPS，76% 扩展效率；
- 每个 Transformer 层，前向 2 次、反向 2 次 all-reduce，一共 4 次通信。

这篇精读按论文结构走：问题、切分方法、MLP 与注意力、Embedding、训练配方、扩展性、GPT-2 与 BERT 结果、边界与结论。最后会单独指出论文里几处容易被误读的口径。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism |
| 作者 | Mohammad Shoeybi、Mostofa Patwary 等 6 人，前两位共同一作 |
| 机构 | NVIDIA |
| 发表 | 2019 年 9 月首次公开；arXiv:1909.08053v4，2020 年 3 月 |
| 模型 | GPT-2 风格 355M / 2.5B / 8.3B；BERT 风格 336M / 1.3B / 3.9B |
| 硬件 | 最多 32 台 DGX-2H，共 512 张 V100 SXM3 32GB |
| 代码 | 已开源：NVIDIA/Megatron-LM（含训练与评测流水线） |
| 方法 | 层内模型并行（intra-layer model parallelism），后来常被称为张量并行 |
| 结果 | 15.1 PFLOPS；WikiText103 10.81 ppl；LAMBADA 66.51%；RACE 89.5%（集成 90.9%） |

论文的一句话结论是：

**不需要新编译器，也不需要重写模型；只要利用 Transformer 中 GEMM 的可切分结构，在 PyTorch 里加少量 all-reduce，就能把 8.3B 参数的模型扩展到 512 张 GPU，并保持 76% 的扩展效率。**

先把三种并行分开，因为后面会反复用到：

- **数据并行**：每张卡放一份完整模型，把 batch 切开；梯度在卡间 all-reduce。
- **流水并行**：按层切，前几层在 GPU A、后几层在 GPU B，用 micro-batch 填流水线；会有气泡。
- **层内模型并行**：把一层内部的 GEMM 切开，每张卡算一部分；每一层都要通信。这篇论文做的是第三种。

论文明确说，自己的方法和流水并行是正交的，可以叠加；但它没有实现流水并行，也没有做端到端对比。这一点在后文“边界”里会展开。

## 01 | 问题：一张 V100 为什么装不下 8.3B

先算一笔最朴素的显存账。混合精度训练里，每个参数通常要占四类存储：权重、梯度、fp32 主权重、Adam 状态。

| 项目 | 每参数字节 | 8.3B 合计 |
|---|---|---|
| fp16 权重 | 2 | 16.6 GB |
| fp16 梯度 | 2 | 16.6 GB |
| fp32 主权重 + Adam 一阶、二阶矩 | 12 | 99.6 GB |
| 合计 | 16 | 132.8 GB |

这是常见实现的账本，论文没有逐项列出；但它足以解释问题：8.3B 参数仅权重和梯度就要 33.2GB，已经超过一张 V100 的 32GB，更不用说 Adam 的状态和激活。即使把优化器状态拿掉，模型也放不进去。

数据并行解决不了这件事。数据并行复制的是完整模型，每张卡的模型状态不变；它只能让 batch 更大、吞吐更高，不能让单卡装下更大的模型。流水并行能按层分摊，但每个流水段仍然要能放进一张卡，而且会引入流水线气泡和 micro-batch 调度。

论文背景里重点讨论了两条相关工作线：GPipe 的流水并行，以及 Mesh-TensorFlow 的分布式张量计算。前者按层切、有气泡；后者需要新的框架和编译器。Megatron 想走第三条路：不改框架，只改 PyTorch 模型代码，用少量 all-reduce 完成层内切分。

层内模型并行的思路是：既然一层里的矩阵乘可以拆，那就把矩阵乘拆到多张卡上，让每张卡只保存一部分权重、只算一部分激活。代价是每层都要同步，所以通信必须足够快。论文的实验环境正好提供了这个条件：同一台 DGX-2H 内，GPU 之间通过 NVSwitch 有 300 GB/s 带宽；服务器间互联只有 100 GB/s。这也解释了后来的一条经验：张量并行尽量放在单机内，跨机交给数据并行或流水并行。

![单卡显存账与三种并行](images/fig01-memory.png)

*图 1：8.3B 参数按 16 字节/参数估算约 132.8GB；层内并行把每卡参数降到约 1B，才让 32GB 的 V100 装得下。*

按 8 路切分，8.3B / 8 ≈ 1.04B 参数/卡，按上面的账本约 16.6GB，再留出激活和临时缓冲，32GB 才够用。论文 Figure 1 的说明也写着“每张 GPU 约 1B 参数”，和这笔账对得上。

## 02 | 关键一招：列并行 + 行并行

论文的起点是一个很普通的 MLP：

```text
Y = GeLU(XA)
```

假设要把权重矩阵 A 切到两张卡上。最直观的切法是按行切 A，同时把输入 X 按列切：

```text
X = [X1, X2]
A = [A1; A2]
Y = GeLU(X1A1 + X2A2)
```

问题在于 GeLU 是非线性的：

```text
GeLU(X1A1 + X2A2) ≠ GeLU(X1A1) + GeLU(X2A2)
```

也就是说，必须先把 X1A1 和 X2A2 加起来，才能过 GeLU；这个加法就是一次同步点。

论文换了一种切法：把 A 按列切，X 保持完整：

```text
A = [A1, A2]
[Y1, Y2] = [GeLU(XA1), GeLU(XA2)]
```

这样每张卡可以独立地做 GEMM、独立地过 GeLU，中间不需要任何通信。接下来第二层 GEMM 按行切：

```text
B = [B1; B2]
Z = Z1 + Z2 = Y1B1 + Y2B2
```

两张卡各算一个部分和，最后做一次 all-reduce 就得到完整的 Z。前向只在末尾同步一次，GeLU 之前不再有同步点。

这就是论文最核心的“列并行 + 行并行”配对。它利用了矩阵乘法的分块性质：先列切再做非线性，最后行切求和，把同步从中间挪到了末尾。

论文用两个共轭算子描述这个过程：

| 算子 | 前向 | 反向 |
|---|---|---|
| f | identity，直接返回 | all-reduce 梯度 |
| g | all-reduce 输入 | identity，直接返回 |

f 和 g 互为共轭：一个在前向做 all-reduce，另一个就在反向做；反之亦然。于是一对 GEMM 只需要“前向一次 g、反向一次 f”。论文给出的 f 实现只有几行：

```python
class f(torch.autograd.Function):
    def forward(ctx, x):
        return x
    def backward(ctx, grad):
        all_reduce(grad)
        return grad
```

g 的实现刚好相反：前向 all-reduce，反向直接返回。论文强调，这两个算子用 PyTorch 就能写，不需要自定义 C++ 或编译器。

## 03 | MLP 块：两块 GEMM，前向一次 all-reduce

把上面的推导落到一个具体的 MLP 块上。Transformer 的 MLP 通常是先升维再降维：

```text
H -> 4H -> H
```

第一层 GEMM 的权重是 H×4H，第二层是 4H×H。论文把第一层按列切、第二层按行切：

- GPU 0 持有 A1（H×2H）和 B1（2H×H）；
- GPU 1 持有 A2（H×2H）和 B2（2H×H）；
- 两张卡各自算 Y1 = GeLU(XA1)、Y2 = GeLU(XA2)；
- 再各自算 Z1 = Y1B1、Z2 = Y2B2；
- 最后 all-reduce 得到 Z = Z1 + Z2。

这里有一个容易被忽略的工程细节：all-reduce 发生在第二层 GEMM 之后，通信量是 b×s×H，而不是 b×s×4H。中间那个 4H 的激活只在每张卡本地存在，不需要跨卡传输。MLP 的扩张倍数越大，这个节省越明显。

第二个细节是 dropout 和残差。论文没有让某一张卡算完再广播，而是让每张卡在 all-reduce 之后各自复制一份 dropout 和残差计算。LayerNorm 的参数也在每张卡上保留一份副本。理由很实际：这些操作的数据量小，广播的通信开销不划算；重复计算反而能让 GPU 保持计算密集。

![MLP 的列并行与行并行](images/fig02-mlp.png)

*图 2：第一层按列切，GeLU 可以本地做；第二层按行切，部分和最后 all-reduce。整个块只有一次前向同步。*

## 04 | Self-attention：按头切，注意力和通信解耦

自注意力块的切分更自然，因为多头注意力本来就是按头独立的。

论文把 Q、K、V 的投影 GEMM 按列切：每张卡拿到一部分注意力头，只计算这些头的 Q、K、V。因为 softmax 是在每个头内部、沿序列维度做的，头与头之间没有交互，所以每张卡可以独立完成自己那几头的注意力，中间不需要通信。

注意力算完之后，输出投影 GEMM 按行切，每张卡算一部分输出，最后 all-reduce 求和。这样，整个自注意力块也只在末尾同步一次。

这种切法有一个硬约束：注意力头数要能被模型并行度整除。论文的配置都满足：8 路并行下，16 头是每卡 2 头，24 头是每卡 3 头，32 头是每卡 4 头。

把 MLP 和自注意力放在一起，一个 Transformer 层的通信次数就清楚了：

- 自注意力块：前向 1 次 all-reduce，反向 1 次；
- MLP 块：前向 1 次 all-reduce，反向 1 次；
- 合计：前向 2 次，反向 2 次，共 4 次。

论文 Figure 4 画的就是这 4 次通信。它的意义在于：层内并行并没有把通信打散到每个算子，而是集中到每个子块的末尾；通信次数与层数成正比，而不是与算子数成正比。

![自注意力的按头切分与每层 4 次通信](images/fig03-attention.png)

*图 3：Q/K/V 按头切，注意力本地算；输出投影按行切后 all-reduce。每层前向 2 次、反向 2 次通信。*

## 05 | Embedding 与输出层：把 b×s×v 压成 b×s

Transformer 语言模型还有两个大矩阵：输入 Embedding 和输出 Embedding，维度都是 H×v，v 是词表大小。GPT-2 的词表是 50,257，输出 logits 的形状是 b×s×v，这个张量很大。

论文的处理分两步。

**输入 Embedding**：把 E 按词表维度列切，E = [E1, E2]。每张卡只保存一部分词表。查表时，包含该 token 的卡给出对应的向量，其他卡给零；然后做一次 all-reduce（g 算子），把各部分加起来，得到完整的 embedding。

**输出 Embedding**：先做并行 GEMM，得到每个词表分片上的 logits，[Y1, Y2] = [XE1, XE2]。如果直接 all-gather 成完整 logits，通信量是 b×s×v，代价太高。论文的做法是把输出 GEMM 和交叉熵损失融合：每张卡只在自己的词表分片上计算局部的损失项，最后只通信 b×s 个标量，而不是 b×s×v 个 logits。

这一步的收益可以用数量级感受：b×s×v 里，v 是几万；b×s 只取决于 batch 和序列长度，和词表大小无关。把 logits 的 all-gather 换成标量的 all-reduce，通信量降到原来的 1/v。

还有一个实现细节：词表被补到了 51,200。原因是 50,257 不能被 128×8 整除，而每张卡的词表分片最好是 128 的倍数，才能用高效的 GEMM。51,200 = 128×8×50，正好满足 8 路并行。这个 padding 不影响模型语义，只是让矩阵形状更友好。

| 位置 | 切分方式 | 通信 |
|---|---|---|
| 输入 Embedding | 按词表列切 | 前向 all-reduce |
| 输出 logits | 按词表列切 | 与交叉熵融合，只传 b×s 个标量 |

因为输入和输出 Embedding 共享权重，这两处必须一起改；只改一处会破坏权重共享。

## 06 | 哪些复制、哪些切分

层内并行不是“把所有东西都切开”。论文的策略可以概括成一句话：**大矩阵切分，小算子复制。**

| 组件 | 策略 | 原因 |
|---|---|---|
| MLP / 注意力的 GEMM | 切分 | 参数和计算的大头 |
| LayerNorm | 每卡复制 | 参数量小，广播不划算 |
| dropout / 残差 | 每卡复制 | 保持计算密集，避免小张量通信 |
| 优化器状态 | 各卡各自持有 | 参数本地或复制，无需同步更新 |

最后一条是这套实现能保持简单的关键。因为每个参数要么只存在于一张卡上，要么在每张卡上完全一致，所以每张卡可以独立地更新自己的参数，不需要在更新后再做一次参数 all-reduce。论文明确说：“不需要通信更新后的参数值。”

随机数也需要特殊处理。Transformer 里有两类 dropout：

- 残差连接上的 dropout 在模型并行区域之外，每张卡必须用相同的 mask，否则残差会对不上；
- 自注意力内部的 dropout 在模型并行区域之内，每张卡必须用不同的 mask，否则各分片会共享同一套 mask，dropout 的随机性被削弱。

论文的做法是：训练开始时用同一个种子初始化残差 dropout 的随机数生成器；模型并行区域内的 dropout 则维护一个单独的、每张卡唯一种子的生成器。这个细节很小，但如果做错，训练会以很难排查的方式变差。

层内并行还可以和数据并行叠加。论文的混合方式是：

| 组 | 范围 | 通信 |
|---|---|---|
| 模型并行组 | 同一台服务器内的 8 张卡 | 每层 all-reduce |
| 数据并行组 | 跨服务器、相同位置的卡 | 反向传播时梯度 all-reduce |

8 路模型并行 × 64 路数据并行 = 512 张卡。梯度 all-reduce 在每个数据并行组内进行；两组通信都通过 PyTorch 调用 NCCL 完成。论文的 8.3B 配置就是这么排的。

## 07 | 训练配方：174GB 数据与一套保守超参

数据方面，论文把几个大语料拼在一起：

| 数据源 | 用途 |
|---|---|
| Wikipedia | 通用百科 |
| CC-Stories | 故事类文本 |
| RealNews | 新闻 |
| OpenWebText | 网页文本 |
| BooksCorpus | 只用于 BERT |

处理流程有四步：

1. 去掉 WikiText103 测试集里出现的 Wikipedia 文章，避免训练集泄漏到评测集；
2. 去掉 CC-Stories 预处理留下的多余换行；
3. 过滤掉长度小于 128 token 的文档；
4. 用局部敏感哈希（LSH）去重，Jaccard 相似度大于 0.7 的内容只保留一份。

去重后的语料是 174GB。BooksCorpus 只给 BERT 用，因为它的内容和 LAMBADA 有重叠，GPT-2 训练时排除。

训练超参方面，通用设置是：

- 混合精度训练 + 动态 loss scaling，利用 V100 的 Tensor Core；
- 权重初始化 N(0, 0.02)；
- 残差层之前的权重再乘 1/√(2N)，N 是 Transformer 层数；
- Adam + weight decay 0.01；
- 全局梯度范数裁剪 1.0；
- dropout 0.1；
- 每个 Transformer 层之后做 activation checkpointing。

那个 1/√(2N) 的缩放值得单独说一句。它让残差分支的方差随层数增长保持稳定，是深层 Transformer 能训起来的一个小但重要的细节。论文没有展开推导，但从结果看，它和后面的 pre-LN 改动一起，构成了“大模型能稳定训练”的工程基础。

GPT-2 和 BERT 的具体配置不同：

| 项目 | GPT-2 | BERT |
|---|---|---|
| 序列长度 | 1024 | 论文未明确给出 |
| batch | 512 | 1024 |
| 迭代数 | 300k | 2M；3.9B 为 1.5M |
| 学习率 | 1.5e-4 | 1.0e-4 |
| warmup | 3k | 10k |
| 学习率衰减 | cosine 衰减 | 线性衰减，覆盖 2M 迭代 |

GPT-2 的学习率按 cosine 衰减，最低到 1e-5。它的 300k 迭代、batch 512×1024，按论文配置推算约 157B token；论文没有直接给这个总数。一个 epoch 是 68,507 次迭代，所以 300k 迭代约 4.4 个 epoch。8.3B 模型在 512 张卡上每个 epoch 约 2.10 天，2.5B 在 128 张卡上约 2.27 天，355M 在 64 张卡上约 0.86 天。8.3B 反而比 2.5B 略快，是因为它用了 4 倍的卡。

BERT 侧还有几个设置：用句子顺序预测（SOP）替换下一句预测（NSP）；使用 whole word n-gram masking；沿用 BERT 原始 30,522 的词表。前两项来自 ALBERT 和 SpanBERT 的经验，不是这篇论文的原创，但它们是 BERT 结果的一部分。

## 08 | 扩展性：15.1 PFLOPS 与 76% 怎么算

论文先定义了一个强基线：1.2B 模型放在单张 V100 上，训练全程维持 39 TFLOPS。按论文口径，这是 DGX-2H 单卡峰值的 30%，所以它是一个不弱的单卡基线。

然后做弱扩展：GPU 越多，模型越大，保持每卡的工作量大致不变。四组配置如下（这组实验把每头维度固定为 96）：

| 参数 | 层 / hidden / 头 | 模型并行 / 模型+数据 GPU |
|---|---|---|
| 1.2B | 40 / 1536 / 16 | 1 / 64 |
| 2.5B | 54 / 1920 / 20 | 2 / 128 |
| 4.2B | 64 / 2304 / 24 | 4 / 256 |
| 8.3B | 72 / 3072 / 32 | 8 / 512 |

结果有两组关键数字：

- 8.3B、8 路模型并行：达到线性扩展的 77%；
- 8.3B、8 路模型并行 + 64 路数据并行、512 张卡：达到 74%；
- 整个应用维持 15.1 PFLOPS，相对 512 张单卡基线的线性总和，扩展效率约 76%。

76% 这个数字可以自己算一遍：

```text
单卡基线：39 TFLOPS
512 卡线性总和：
39 × 512 = 19,968 TFLOPS ≈ 19.97 PFLOPS
实际：15.1 PFLOPS
15.1 / 19.97 ≈ 75.6% ≈ 76%
```

论文摘要写 76%，正文写 8 路 77%、512 卡 74%。三个数字不矛盾，只是口径不同：77% 是 8 卡模型并行的弱扩展，74% 是 512 卡模型+数据的弱扩展，76% 是整个应用相对单卡基线的比例。读的时候要看清比较对象。

模型+数据并行比纯模型并行略低，原因是多了梯度 all-reduce。这个下降在 64 卡时还不明显（96%），到 256 卡降到 83%，512 卡降到 74%。跨机通信开始成为瓶颈。

强扩展是另一组实验：固定 1.2B 模型和 batch 8，只增加 GPU 数。

| GPU 数 | 加速比 | 说明 |
|---|---|---|
| 1 | 1.00× | 基线 |
| 2 | 1.64× | 快 64% |
| 4 | 2.34× | 收益递减 |
| 8 | 2.98× | 通信和带宽占比上升 |

两张卡就有 64% 的加速，说明层内并行不只是“为了装下大模型”，也能加速小模型。但继续加卡，单卡分到的 GEMM 越来越小，通信和显存带宽开始主导，加速比就掉下来了。

还有一个反直觉的调参结论：注意力头数会影响扩展效率。

| 头数 | 每头维度 | 扩展效率 |
|---|---|---|
| 16 | 192 | 82% |
| 24 | 128 | 80% |
| 32 | 96 | 77% |

头数越多，自注意力里的 GEMM 越小，softmax 的元素数越多，通信和调度开销占比越高。论文因此提醒：设计大模型时要在这个超参上平衡速度和精度。最终 8.3B GPT-2 用的是 24 头，而不是扩展性实验里的 32 头；这既是为了效率，也可能是精度上的取舍。

![弱扩展、强扩展与 76% 的算法](images/fig04-scaling.png)

*图 4：8 卡模型并行 77%，512 卡模型+数据 74%；15.1/19.97 ≈ 76%。强扩展在 8 卡时只有 2.98×。*

## 09 | GPT-2 结果：8.3B 的三个数字

GPT-2 风格模型有三个尺寸：

| 模型 | 层 / hidden / 头 | GPU / 每 epoch 天数 |
|---|---|---|
| 355M | 24 / 1024 / 16 | 64 / 0.86 |
| 2.5B | 54 / 1920 / 20 | 128 / 2.27 |
| 8.3B | 72 / 3072 / 24 | 512 / 2.10 |

355M 的规模和配置与 BERT-Large 相当；2.5B 比此前最大的 GPT-2（1.5B）更大；8.3B 按论文说法，是当时最大的从左到右 Transformer 语言模型。注意这个“最大”有定语：它说的是从左到右的生成式语言模型，不是所有 Transformer。

零样本结果如下：

| 模型 | WikiText103 ppl | LAMBADA acc |
|---|---|---|
| 355M | 19.31 | 45.18% |
| 2.5B | 12.76 | 61.73% |
| 8.3B | 10.81 | 66.51% |
| 此前 SOTA | 15.79 | 63.24% |

8.3B 把 WikiText103 的困惑度从 15.79 降到 10.81，LAMBADA 从 63.24% 提到 66.51%。表中的此前 SOTA：WikiText103 的 15.79 来自 kNN-LM，LAMBADA 的 63.24% 来自 GPT-2；8.3B 把这两个数字一起刷新。验证集困惑度最低到 9.27。Figure 6 的曲线还显示：大模型不仅最终损失更低，收敛也更快；355M 在 300k 迭代时还没完全压下去，8.3B 已经进入平台。

这里有两个容易忽略的口径。

第一，2.5B 的 LAMBADA 是 61.73%，其实低于此前的 SOTA 63.24%；真正超过 SOTA 的是 8.3B。论文的叙事是“越大越好”，但表格里的中间尺寸并没有全面超过旧 SOTA。

第二，评测本身有细节。WikiText103 的困惑度按原始 token 数归一化：测试集原始 token 数 T0 = 245,566，分词后 T = 270,329；因为 Transformer 只能看固定 1024 的窗口，论文用重叠滑动窗口，每次前进 32 个 token，只计算最后 32 个 token 的损失。LAMBADA 用 teacher forcing，要求组成答案的所有子词都预测正确才算对。这些处理会直接影响数字，跨论文比较时不能忽略。

数据泄漏方面，论文按 GPT-2 的方法统计了测试集 8-gram 在训练集中的比例：WikiText103 最多 10.8%，LAMBADA 最多 1.4%。论文还指出，WikiText103 测试集本身就和它的训练集有 9.09% 的重叠。作者认为这个比例与之前的工作一致，对结论的影响有限。这个比例不是零，读 SOTA 数字时应该记住。

论文还提到，微软和 NVIDIA 后来用 Megatron 训练了 17B 的 Turing-NLG，规模继续放大后精度继续提升。这是论文之外的一个旁证，不是这篇论文自己的实验。附录 C 还放了 8.3B 的几段生成样例，长程语法和篇章结构相当完整，但也能看到事实错误；论文没有对这些样例做系统评估。

## 10 | BERT 结果：层归一化的位置为什么关键

BERT 侧的故事更有意思。此前的 ALBERT 发现，BERT 超过 BERT-Large 的 336M 之后，继续加大模型反而会变差；ALBERT 的解决办法是参数共享。也就是说，问题不只是“装不下”，还有“装下了也训不好”。

Megatron 的排查指向层归一化的位置。原始 BERT 用的是 post-LN：先做自注意力或 MLP，加上残差，再做 LayerNorm。Megatron 把它改成 pre-LN：先做 LayerNorm，再做自注意力或 MLP，最后加残差。

![post-LN 与 pre-LN](images/fig05-bert-ln.png)

*图 5：原始 BERT 是 post-LN；Megatron 把 LayerNorm 移到子层输入前。336M 时两者都能训，752M 时 post-LN 出现尖峰，pre-LN 保持稳定。*

论文用 336M 和 752M 两个规模做了对比：336M 时，原始架构还能正常训练；752M 时，原始架构出现明显的损失尖峰和不稳定，而 pre-LN 版本的损失更低、更平滑。论文称，据其所知，这是第一次报告“调整 LayerNorm 位置可以让更大的 BERT 稳定训练”。

这个发现的重要性不亚于并行本身：**如果架构不稳定，更多的 GPU 只会让你更快地走到发散。** 并行解决的是“放得下”，架构解决的是“训得动”。

三个 BERT 模型的配置如下（每头维度固定 64）：

| 模型 | 层 / hidden / 头 | GPU |
|---|---|---|
| 336M | 24 / 1024 / 16 | 128 |
| 1.3B | 24 / 2048 / 32 | 256 |
| 3.9B | 48 / 2560 / 40 | 512 |

336M 和 1.3B 训了 2M 迭代；3.9B 训了 1.5M 迭代，论文发表时还在继续训练。1.3B 这个配置对应此前的 BERT-xlarge；在原始架构下它曾比 336M 的 BERT-Large 更差，pre-LN 之后才转为更好。3% 留出集上的验证困惑度分别是 1.58、1.30、1.16，随规模单调下降。

下游结果先看 GLUE 的 MNLI 和 QQP：

| 模型 | MNLI m/mm | QQP |
|---|---|---|
| RoBERTa | 90.2 / 90.2 | 92.2 |
| ALBERT | 90.8 | 92.2 |
| XLNet | 90.8 / 90.8 | 92.3 |
| Megatron-336M | 89.7 / 90.0 | 92.3 |
| Megatron-1.3B | 90.9 / 91.0 | 92.6 |
| Megatron-3.9B | 91.4 / 91.4 | 92.7 |

再看 SQuAD：

| 模型 | SQuAD 1.1 F1/EM | SQuAD 2.0 F1/EM |
|---|---|---|
| RoBERTa | 94.6 / 88.9 | 89.4 / 86.5 |
| ALBERT | 94.8 / 89.3 | 90.2 / 87.4 |
| XLNet | 95.1 / 89.7 | 90.6 / 87.9 |
| Megatron-336M | 94.2 / 88.0 | 88.1 / 84.8 |
| Megatron-1.3B | 94.9 / 89.1 | 90.2 / 87.1 |
| Megatron-3.9B | 95.5 / 90.0 | 91.2 / 88.5 |

RACE 是论文最亮的一项：

| 模型 | RACE m/h | 预训练 token 比 |
|---|---|---|
| RoBERTa | 83.2 (86.5 / 81.8) | 2× |
| ALBERT | 86.5 (89.0 / 85.5) | 3× |
| XLNet | 85.4 (88.6 / 84.0) | 2× |
| Megatron-336M | 83.0 (86.9 / 81.5) | 1× |
| Megatron-1.3B | 87.3 (90.4 / 86.1) | 1× |
| Megatron-3.9B | 89.5 (91.8 / 88.6) | 1× |
| ALBERT ensemble | 89.4 (91.2 / 88.6) | — |
| Megatron-3.9B ensemble | 90.9 (93.1 / 90.0) | — |

3.9B 单模型在 RACE 上做到 89.5，已经超过 ALBERT 的集成 89.4；Megatron 自己的 5 路集成做到 90.9。论文的“trained tokens ratio”一列也值得看：Megatron 三个模型都标 1×，RoBERTa 和 XLNet 是 2×，ALBERT 是 3×。作者想说明的是，Megatron 用的预训练 token 更少，却在多数任务上更高。

微调流程沿用 RoBERTa：每个任务先在 batch size 和学习率上做小范围搜索，再跑 5 个随机种子取中位数；具体超参在附录 A。

但这条比较有三个保留：

- 3.9B 在发表时只训了 1.5M 迭代，还在继续训练，不是最终收敛结果；
- 微调结果是 5 个随机种子的中位数；RACE 测试集先用开发集选 checkpoint，再报告测试结果，流程比单次训练复杂；
- “trained tokens ratio”是相对 336M 模型的归一化口径，不是严格的每参数 token 数，跨模型比较时不能直接当成训练量。

尽管有这些保留，结论仍然清楚：在架构稳定之后，BERT 的下游指标随规模单调上升；pre-LN 是让这条曲线成立的前提。

## 11 | 边界：这篇论文没解决什么

论文自己列出的未来工作，加上读表时能看到的限制，可以归成几类。

**规模上限。** 论文说，超过 16B 的模型会超过一台 DGX-2H 的 16 张卡所能提供的内存；再往上，需要层内并行、层间流水并行和跨机模型并行组合起来。这篇论文只做到 8 路层内并行；512 张卡是靠 64 路数据并行堆出来的，不是 512 路张量并行。

**流水并行没有实现。** 论文反复说自己的方法和流水并行正交、互补，但没有实现 GPipe 式的流水，也没有在同一硬件上做端到端对比。所以它能证明的是“层内并行可以扩展到 8.3B”，不是“层内并行比流水并行更好”。

**优化器显存没有解决。** 16 字节/参数的账本里，Adam 状态占了大头。论文用 activation checkpointing 省的是激活，不是优化器状态；它没有做优化器状态分片。也正因为如此，8.3B 需要 8 张卡，而不是 2 张卡。

**扩展性实验的口径。** 弱扩展的模型并行实验固定 batch 8，这是一个很小的 batch；GPT-2 最终训练用的是 512 的 batch。77%/74% 说明的是“每卡工作量不变时”的效率，不等于大 batch 端到端训练的效率。强扩展在 8 卡时只有 2.98×，也说明层内并行的收益会很快被通信吃掉。

**硬件依赖。** 300 GB/s 的 NVSwitch 是这套方法能在单机内跑好的前提。服务器间互联只有 100 GB/s，所以论文把模型并行组放在服务器内，跨机交给数据并行。换到没有 NVSwitch 的集群，最优排布会不一样。

**评测范围。** GPT-2 只做了零样本的 WikiText103 和 LAMBADA；BERT 只做了 MNLI、QQP、SQuAD 1.1/2.0 和 RACE。论文没有覆盖生成式问答、摘要、对话等任务，这些被列为未来工作。所以“8.3B 更好”这个结论，主要适用于它测过的任务。

**数据与泄漏。** 语料是英文的 174GB，论文没有做数据质量的消融；WikiText103 的 8-gram 重叠最多 10.8%，LAMBADA 1.4%，都不是零。这些是当时大模型评测的共同问题，不影响方法本身，但影响对 SOTA 数字的解读。

**架构结论是经验性的。** pre-LN 为什么更稳，论文没有给出理论分析；它给的是 336M/752M 的训练曲线和下游结果。这个结论后来被广泛采用，但在这篇论文里，它仍然是一个实验观察。

## 12 | 结论：Megatron 留下了三样东西

把论文放回 2019 年的语境，它的贡献可以概括为三条。

**第一，一套可复用的切分配方。** 列并行 GEMM 接行并行 GEMM，中间不同步；f 和 g 两个共轭算子；每个 Transformer 层前向 2 次、反向 2 次 all-reduce。这套配方不依赖特定框架，后来被各种训练系统反复实现，变成了“张量并行”的标准做法。

**第二，一个工程证据。** 8.3B 参数、512 张 V100、15.1 PFLOPS、76% 扩展效率，而且只改了 PyTorch 的少量代码，不需要新编译器。它证明了层内并行不是理论玩具，可以在真实集群上跑出接近线性的弱扩展。

**第三，一条架构经验。** 对 BERT 类模型，LayerNorm 的位置决定了能不能继续 scale；post-LN 在 752M 就开始不稳，pre-LN 可以继续往上。规模本身不会自动带来更好的下游指标，前提是架构稳定。

论文还开源了训练和评测流水线，这也是它能成为后续工作基础设施的原因之一。论文之后，层内并行、流水并行和数据并行被组合成所谓的 3D 并行；Narayanan 等人的 Megatron-LM 续作把流水并行也纳入同一套实现，Megatron-LM 的代码则演进出更完整的训练框架。但这些都是后话。就这篇论文本身而言，它只做了层内并行 + 数据并行，明确把流水并行留作正交方向。

如果只记三句话：

1. **层内并行的本质是 GEMM 切分**：列切让非线性可以本地做，行切让部分和最后相加；同步点从中间挪到末尾。
2. **通信要盯两件事**：每层 4 次 all-reduce，集中在子块末尾；把 logits 通信压成标量，是另一个数量级的优化。
3. **并行解决“放得下”，架构解决“训得动”**：pre-LN 让 BERT 能继续变大；没有这一步，更多的卡只会更快地复现发散。

用一句话收束：

**Megatron-LM 的真正贡献，不是把模型做大，而是把“一层模型如何跨卡”拆成了几组可以复用的 GEMM 与 all-reduce。它让“模型装不进一张卡”从一个硬件问题，变成了一个可以排布、可以调优的工程问题。**

## 参考文献

1. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., and Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
4. Radford, A., et al. Language Models are Unsupervised Multitask Learners. 2019.
5. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
6. Huang, Y., et al. GPipe: Efficient Training of Giant Neural Networks using Pipeline Parallelism. NeurIPS 2019. arXiv:1811.06965.
7. Shazeer, N., et al. Mesh-TensorFlow: Deep Learning for Supercomputers. NeurIPS 2018. arXiv:1811.02084.
8. Jia, Z., et al. Beyond Data and Model Parallelism for Deep Neural Networks. MLSys 2019. arXiv:1807.05358.
9. Harlap, A., et al. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. 2018. arXiv:1806.03377.
10. Chen, T., et al. Training Deep Nets with Sublinear Memory Cost. 2016. arXiv:1604.06174.
11. Micikevicius, P., et al. Mixed Precision Training. ICLR 2018. arXiv:1710.03740.
12. Kingma, D. P., and Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
13. Loshchilov, I., and Hutter, F. Decoupled Weight Decay Regularization. ICLR 2019. arXiv:1711.05101.
14. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
15. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. 2019. arXiv:1907.11692.
16. Yang, Z., et al. XLNet: Generalized Autoregressive Pretraining for Language Understanding. NeurIPS 2019. arXiv:1906.08237.
17. Joshi, M., et al. SpanBERT: Improving Pre-training by Representing and Predicting Spans. TACL 2020. arXiv:1907.10529.
18. Merity, S., et al. Pointer Sentinel Mixture Models. ICLR 2017. arXiv:1609.07843.
19. Paperno, D., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL 2016. arXiv:1606.06031.
20. Lai, G., et al. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP 2017. arXiv:1704.04683.
21. Rajpurkar, P., et al. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
22. Rajpurkar, P., et al. Know What You Don't Know: Unanswerable Questions for SQuAD. ACL 2018. arXiv:1806.03822.
23. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
24. Trinh, T. H., and Le, Q. V. A Simple Method for Commonsense Reasoning. 2018. arXiv:1806.02847.
25. Zellers, R., et al. Defending Against Neural Fake News. NeurIPS 2019. arXiv:1905.12616.
26. Zhu, Y., et al. Aligning Books and Movies: Towards Story-like Visual Explanations by Watching Movies and Reading Books. ICCV 2015. arXiv:1506.06724.
27. Khandelwal, U., et al. Generalization through Memorization: Nearest Neighbor Language Models. ICLR 2020. arXiv:1911.00172.
28. Microsoft. Turing-NLG: A 17-billion-parameter language model by Microsoft. 2020.
29. Narayanan, D., et al. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC 2021. arXiv:2104.04473.
