# Transformer 论文精读：只用注意力，如何重写序列建模

> 逐节拆解 NeurIPS 2017 论文 Attention Is All You Need
>
> 适合读者：用过 Transformer，但想弄清原始设计取舍的人

2017 年，Google 的 8 位作者发表了一篇 15 页的论文。它没有提出新的训练目标，也没有新数据集，只做了一件事：把序列建模里的循环和卷积全部拿掉，只留注意力。

结果很直接：WMT 2014 英德 28.4 BLEU，比此前最好的 ensemble 高 2 分；英法 41.8 BLEU；big 模型在 8 张 P100 上训练 3.5 天。

今天几乎所有大语言模型都建立在这个架构上。但论文里有很多细节被忽略了：为什么 dot-product 要除以 √dk、为什么是 8 个头、为什么位置编码用正弦函数、self-attention 到底比 RNN 快在哪。

这篇精读按论文结构走一遍：背景、架构、注意力、为什么有效、训练、结果、边界。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Attention Is All You Need |
| 作者 | Ashish Vaswani, Noam Shazeer, Niki Parmar, Jakob Uszkoreit, Llion Jones, Aidan N. Gomez, Łukasz Kaiser, Illia Polosukhin |
| 机构 | Google Brain / Google Research / University of Toronto |
| 发表 | NeurIPS 2017（NIPS 2017） |
| 任务 | WMT 2014 英德、英法翻译；英语句法分析 |
| 模型 | base：6 层，d_model=512，8 头，65M；big：6 层，d_model=1024，16 头，213M |
| 代码 | tensorflow/tensor2tensor |

论文的一句话结论是：

**用多头自注意力替代循环和卷积，训练可以高度并行；在 WMT 2014 英德上达到 28.4 BLEU，英法 41.8 BLEU，用更少的训练成本达到 SOTA。**

三个关键数字：

- 英德 28.4 BLEU，比此前最好的 ensemble（26.36）高 2 分以上；
- 英法 41.8 BLEU，单模型 SOTA；
- big 模型 8 张 P100 训练 3.5 天，base 模型 12 小时。

## 01 | 背景：RNN 的问题不是效果，是顺序

在 Transformer 之前，序列建模的主流是 RNN、LSTM 和 GRU。它们的效果很好，但计算方式有一个硬约束：

```text
h_t = f(h_{t-1}, x_t)
```

第 t 步依赖第 t-1 步，所以一个训练样本内部无法并行。序列越长，这个问题越严重：显存限制了 batch 大小，训练时间随序列长度线性增长。

卷积路线（ByteNet、ConvS2S）可以并行，但两个远距离位置之间的路径长度会随距离增长：ConvS2S 是线性，ByteNet 是对数。路径越长，学长距离依赖越难。

注意力本身并不新。Bahdanau 等人在 2015 年就用它做翻译，但通常是“RNN + attention”的组合。Transformer 的问题是：如果注意力已经能建模全局依赖，为什么还要 RNN？

## 02 | 总览：Encoder 和 Decoder 各堆 6 层

Transformer 沿用 encoder-decoder 结构。Encoder 把输入序列映射成连续表示 z；Decoder 以自回归方式生成输出，每一步都依赖前面已生成的符号。

Encoder 是 6 层相同结构，每层两个子层：

- multi-head self-attention；
- position-wise feed-forward network。

每个子层外面都有残差连接和 LayerNorm，输出是：

```text
LayerNorm(x + Sublayer(x))
```

Decoder 也是 6 层，但每层有三个子层：

- masked multi-head self-attention；
- encoder-decoder attention；
- feed-forward network。

第一层 self-attention 加了 mask，防止当前位置看到未来的 token；decoder 的输入是右移一位的输出序列，mask 加上这个偏移，保证位置 i 的预测只能依赖位置 i 之前的已知输出。encoder-decoder attention 的 Q 来自 decoder，K、V 来自 encoder 输出。所有子层和 embedding 的输出维度都是 d_model=512。

base 模型用 6 层、512 维、8 头、FFN 内层 2048；big 模型把 d_model 提到 1024、头数 16、FFN 4096，参数从 65M 到 213M。

6 层、512 维不是理论推导出来的，而是计算预算下的选择；后面的消融和 big 模型说明，加深、加宽都还能涨点。

| 部分 | 子层 | 作用 |
|---|---|---|
| Encoder | Self-Attention → FFN | 编码输入 |
| Decoder | Masked Self-Attn → Cross-Attn → FFN | 自回归生成 |
| 每层 | 残差 + LayerNorm | 稳定深层训练 |

![Transformer 整体结构](images/fig01-transformer-architecture.png)

*图 1：Encoder 和 Decoder 各 6 层；Decoder 比 Encoder 多一个 cross-attention。*

## 03 | 注意力：Q、K、V 到底在算什么

注意力可以看成一个“软检索”：

- Query 是当前要查什么；
- Key 是每个位置的索引；
- Value 是每个位置的内容；
- 输出是所有 Value 的加权和，权重由 Query 和 Key 的匹配度决定。

Transformer 用的是 scaled dot-product attention：

```text
Attention(Q, K, V)
  = softmax(QK^T / √dk) · V
```

Q 和 K 的维度是 dk，V 的维度是 dv。先算 QK^T，除以 √dk，过 softmax 得到权重，再乘 V。QK^T 是一个 n×n 矩阵，softmax 按行归一化；复杂度 O(n²·d)，这也是 Transformer 长序列成本高的根源。

为什么要除以 √dk？论文给了一个很实用的解释：假设 q 和 k 的每个分量都是均值 0、方差 1 的独立随机变量，那么点积的方差是 dk。dk 越大，点积越大，softmax 越容易进入梯度极小的区域。除以 √dk 把方差拉回 1，训练更稳。

论文也比较了 additive attention 和 dot-product attention：两者理论复杂度相近，但 dot-product 可以用高度优化的矩阵乘法实现，实际更快、更省空间。

Decoder 里的 mask 也是在这一步做的：把不允许连接的位置设成 -∞，softmax 后权重就是 0。

![注意力机制](images/fig02-attention.png)

*图 2：左边是 scaled dot-product attention，右边是多头注意力的拆分与拼接。*

## 04 | 多头：为什么要拆成 8 个头

如果只做一次 attention，模型只有一个表示子空间。多头注意力的做法是：把 Q、K、V 分别做 h 次线性投影，在低维空间里并行做 attention，再把结果拼起来，最后过一层线性变换。

```text
MultiHead(Q, K, V)
  = Concat(head_1, ..., head_h) · W^O
head_i = Attention(QW_i^Q, KW_i^K, VW_i^V)
```

论文用 h=8，每个头的 dk=dv=d_model/h=64。因为每个头的维度变小了，总计算量和单头全维度差不多；参数量上，每个头有 3 个投影矩阵（Q、K、V），再加一个共享的输出投影 W^O，8 个头拼起来，和一次全维度投影的量级相同。

多头的直觉是：不同的头可以关注不同的表示子空间。有的头看局部搭配，有的头看长距离依赖，有的头做指代消解。单头做平均会把这些模式混在一起；多头让它们并行存在。

Transformer 里 multi-head attention 有三种用法：

- Encoder 的 self-attention：Q、K、V 都来自上一层 encoder；
- Decoder 的 masked self-attention：Q、K、V 都来自 decoder，但只能看到当前位置及之前；
- Encoder-decoder attention：Q 来自 decoder，K、V 来自 encoder 输出。

## 05 | 其余组件：FFN、残差、LayerNorm、位置编码

注意力之外，还有四个组件决定了 Transformer 能不能堆深、能不能用。

**Position-wise FFN。** 每个位置独立做两层线性变换，中间加 ReLU：

```text
FFN(x) = max(0, xW1 + b1)W2 + b2
```

d_model=512，内层 d_ff=2048。它等价于两个 kernel size 为 1 的卷积；不同层参数不同，不同位置共享参数。

**残差 + LayerNorm。** 每个子层外面都是 `LayerNorm(x + Sublayer(x))`。残差让梯度能直接回传，LayerNorm 稳定激活分布；没有这两样，6 层以上很难训。

**Embedding 共享。** 输入 embedding、输出 embedding 和 softmax 前的线性层共享同一个权重矩阵；embedding 还要乘 √d_model。这减少了参数，也让输入输出空间对齐。

**位置编码。** self-attention 本身不知道顺序，所以要把位置信息加到 embedding 上。论文用不同频率的正弦和余弦函数：

```text
PE(pos, 2i)   = sin(pos / 10000^(2i/d_model))
PE(pos, 2i+1) = cos(pos / 10000^(2i/d_model))
```

波长从 2π 到 10000·2π 按几何级数增长。论文的假设是：对任意固定偏移 k，PE(pos+k) 可以表示成 PE(pos) 的线性函数，模型更容易学相对位置。他们还试了可学习的位置编码，结果几乎一样（25.7 对 25.8 dev BLEU）；选正弦版，是希望它能外推到比训练更长的序列。

| 组件 | 作用 |
|---|---|
| FFN | 逐位置非线性变换 |
| 残差 + LayerNorm | 稳定深层训练 |
| 共享 embedding | 减少参数、对齐输入输出 |
| 位置编码 | 注入顺序信息 |

## 06 | 为什么 self-attention：复杂度、并行度、路径长度

论文用三个指标比较 self-attention、RNN 和卷积：

- 每层计算复杂度；
- 最少需要多少顺序操作（并行度）；
- 任意两个位置之间的最长路径。

| 层类型 | 每层复杂度 | 最大路径 |
|---|---|---|
| Self-Attention | O(n²·d) | O(1) |
| Recurrent | O(n·d²) | O(n) |
| Convolution | O(k·n·d²) | O(log_k n) |

self-attention 的顺序操作是 O(1)，RNN 是 O(n)；self-attention 的最长路径是 O(1)，RNN 是 O(n)。这就是“所有位置直接相连”的含义。

代价是二次复杂度：注意力矩阵是 n×n，计算和显存都是 O(n²)。当序列长度 n 小于表示维度 d 时，self-attention 比 RNN 快；序列很长时，这个优势会消失。论文把“只看局部邻域的 restricted self-attention”留作未来工作：复杂度 O(r·n·d)，路径 O(n/r)。

卷积要把所有位置连起来，需要堆 O(n/k) 层（连续卷积）或 O(log_k n) 层（膨胀卷积）；分离卷积的复杂度和“self-attention + FFN”相当。

论文还提到一个 side benefit：注意力可视化显示，不同的头确实学到了不同模式。附录给了两个例子：一个头把动词 making 和远处的 difficult 连起来；两个头在句子 “The Law will never be perfect, but its application should be just” 里，把 its 分别指回 Law 或 application。这些案例说明头在学不同的关系，但它们是案例，不是系统性证明。

![RNN 与 self-attention 的路径对比](images/fig03-self-attention.png)

*图 3：RNN 要按时间步递推，self-attention 让所有位置直接相连。*

## 07 | 训练：8 张 P100，base 12 小时

数据方面，英德用 WMT 2014，约 450 万句对，BPE 共享词表约 37K；英法用 3600 万句，32K word-piece 词表。句子按近似长度分批，每个 batch 约 25K source token + 25K target token。

硬件是 8 张 NVIDIA P100。base 模型每步约 0.4 秒，训练 100K 步，约 12 小时；big 模型每步约 1.0 秒，训练 300K 步，约 3.5 天。

优化器用 Adam，β1=0.9，β2=0.98，ε=1e-9。学习率不是固定的：

```text
lrate = d_model^(-0.5)
        · min(step^(-0.5),
              step · warmup^(-1.5))
```

前 4000 步线性 warmup，之后按步数的平方根倒数衰减。这个 schedule 后来成了 Transformer 训练的默认写法之一。

正则化用了三样：

- residual dropout：base 0.1，big 0.3；
- label smoothing：0.1；
- checkpoint averaging：base 取最后 5 个，big 取最后 20 个。

label smoothing 会让 perplexity 变差，但会提升 BLEU；这是一个“指标不一致”的典型例子。推理时用 beam search，beam size 4，length penalty 0.6，最大输出长度是输入长度 +50。

## 08 | 结果：28.4 BLEU，成本更低

先看英德。Transformer big 是 28.4 BLEU，比此前最好的 ensemble（ConvS2S ensemble，26.36）高 2 分以上；base 也有 27.3，已经超过此前所有单模型和 ensemble。

| 模型 | 英德 BLEU | 训练 FLOPs |
|---|---|---|
| Transformer base | 27.3 | 3.3e18 |
| Transformer big | 28.4 | 2.3e19 |
| ConvS2S ensemble | 26.36 | 7.7e19 |
| GNMT+RL ensemble | 26.30 | 1.8e20 |

英法上，base 是 38.1，big 是 41.8。此前的单模型 SOTA 是 MoE 的 40.56、ConvS2S 的 40.46；此前的 ensemble 最好到 41.29。Transformer big 的 41.8 是新的单模型 SOTA。

这里有一个论文自身的小矛盾：6.1 节正文写英法 41.0，但摘要和 Table 2 都是 41.8。本文以摘要和表格为准，正文的 41.0 可能是笔误或早期结果。

训练成本方面，base 是 3.3e18 FLOPs，big 是 2.3e19；此前最好的几个 ensemble 在 7.7e19 到 1.2e21 之间。也就是说，Transformer big 用更少的估算算力，拿到了更高的 BLEU。

论文正文还说，英法的训练成本不到此前 SOTA 的 1/4。但 Table 2 只给了英德的 FLOPs，英法成本没有列出，所以这个倍数只能作为论文的陈述，不能从表里直接复算。

注意，这些 FLOPs 是论文按“训练时间 × GPU 数 × 硬件持续算力”估算的，不是实测墙钟；跨硬件比较时要保留这个口径。

![BLEU 与训练成本](images/fig04-bleu-cost.png)

*图 4：横轴是估算 FLOPs，纵轴是英德 BLEU；Transformer 在左上角。*

## 09 | 消融与泛化：哪些设计真的重要

论文的论证结构很完整：先用翻译 SOTA 证明效果，再用消融证明每个组件的必要性，最后用句法分析证明不是只对翻译有效。

论文在英德 dev（newstest2013）上做了消融，base 的 dev BLEU 是 25.8。

| 变化 | dev BLEU | 结论 |
|---|---|---|
| 8 头 → 1 头 | 25.8 → 24.9 | 多头有用 |
| dk 64 → 16 | 25.8 → 25.1 | key 维度不能太小 |
| 深度 2 / 4 / 8 | 23.7 / 25.3 / 25.5 | 更深更好 |
| dropout 0 / 0.1 | 24.6 / 25.8 | dropout 有用 |
| 可学习位置编码 | 25.7 | 与正弦几乎一样 |

几个细节：

- 单头比 8 头低 0.9 BLEU；16 头仍是 25.8，32 头降到 25.4。8 头是一个平衡点，不是越多越好。
- dk 从 64 降到 16，BLEU 掉 0.7。说明 Query-Key 匹配不是随便用低维点积就能做好。
- 加宽也有效：d_model 从 512 到 1024，BLEU 从 25.8 到 26.0；d_ff 从 2048 到 4096，到 26.2。
- 可学习位置编码和正弦编码几乎一样（25.7 对 25.8），论文选正弦是为了外推。

big 模型在 dev 上是 26.4 BLEU，test 28.4；配置是 6 层、d_model 1024、16 头、d_ff 4096、dropout 0.3、213M 参数。

为了证明不是只会翻译，论文还做了英语句法分析。用 4 层 Transformer、d_model=1024，在 WSJ 上训练：

| 设置 | 此前最好 | Transformer |
|---|---|---|
| WSJ only | 91.7 | 91.3 |
| semi-supervised | 92.1 | 92.7 |
| 生成式 RNN Grammar | 93.3 | 92.7 |

WSJ only 上，Transformer 略低于 Dyer 的 91.7；半监督设置下 92.7，超过此前最好的 92.1。只有 RNN Grammar 的 93.3 仍然更高。论文没有做任务特定的结构改造，只调了 dropout、学习率和 beam size，这说明架构本身有泛化能力。

## 10 | 边界：Transformer 没解决什么

Transformer 解决的是“训练并行度”和“长距离路径”的问题，但它没有解决所有问题。

第一，推理仍然是自回归的。训练时可以并行处理整个序列，但生成时还是一个 token 一个 token 地出；论文说的“更可并行”主要指训练，不是解码。

第二，注意力是 O(n²)。序列越长，注意力矩阵越大；这篇论文自己也把 restricted self-attention 留作未来工作。今天的长上下文优化，很多都在处理这个二次复杂度。

第三，位置编码是绝对的正弦编码。论文没有系统研究相对位置；后来的相对位置编码、RoPE 等，都是在补这一块。

第四，LayerNorm 放在残差之后（Post-LN）。后来的 Pre-LN 等改动让深层 Transformer 更稳定；这是原论文没有展开的工程细节。

第五，实验只覆盖翻译和句法分析，没有预训练+微调的通用范式。BERT、GPT、T5 等把 Transformer 推广到通用预训练，是后来的故事。

第六，BLEU 和 FLOPs 都有口径问题：BLEU 是单一指标，FLOPs 是估算值；跨硬件、跨数据集的比较要谨慎。

论文结论还列了三个方向：把 Transformer 扩展到文本以外的模态（图像、音频、视频）；研究局部/受限注意力来处理超大输入；让生成过程更少依赖序列。今天的长上下文、ViT、音频 Transformer，基本都沿着这三条线走。后来的架构改动，大多没有推翻这套块结构，而是替换局部零件：Pre-LN 改 LayerNorm 的位置，RoPE/相对位置改位置编码，FlashAttention/稀疏注意力改注意力的计算方式，MoE 改 FFN。

但它的影响是基础性的。今天的主流模型，几乎都沿用了这套结构：堆叠的 self-attention、残差 + LayerNorm、FFN、位置编码。论文里的一些选择——8 头、Post-LN、正弦位置编码——后来被修改或替代，但“用注意力做序列混合”这个核心没有变。

读标题也要注意：“Attention Is All You Need” 的意思是“不需要循环和卷积”，不是“只需要注意力”。FFN、残差、LayerNorm、embedding 仍然是架构的一部分；消融也显示，单头会掉 0.9 BLEU，多头不是可选项。

## 11 | 结论：Transformer 真正贡献了什么

如果只记三句话：

1. **计算方式变了**：从“按时间步递归”变成“所有位置直接交互”，训练可以并行，长距离路径变成 O(1)。
2. **架构块成型了**：多头注意力 + 残差/LayerNorm + FFN + 位置编码，组成可堆叠、可扩展的通用块。
3. **代价也留下了**：O(n²) 的注意力和自回归解码的顺序性，是后来长上下文与推理优化的起点。

用一句话收束：

**Transformer 的贡献不是“注意力”这个算子，而是把注意力变成了可扩展的架构。它让序列建模从“一步一步算”变成“一次看全局”，也让后面的 BERT、GPT、T5 有了共同的底座。**

## 参考文献

1. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
2. Bahdanau, D., et al. Neural Machine Translation by Jointly Learning to Align and Translate. ICLR 2015. arXiv:1409.0473.
3. Cho, K., et al. Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation. EMNLP 2014. arXiv:1406.1078.
4. Sutskever, I., et al. Sequence to Sequence Learning with Neural Networks. NeurIPS 2014. arXiv:1409.3215.
5. Gehring, J., et al. Convolutional Sequence to Sequence Learning. ICML 2017. arXiv:1705.03122.
6. Kalchbrenner, N., et al. Neural Machine Translation in Linear Time. arXiv:1610.10099, 2016.
7. He, K., et al. Deep Residual Learning for Image Recognition. CVPR 2016. arXiv:1512.03385.
8. Ba, J. L., et al. Layer Normalization. arXiv:1607.06450, 2016.
9. Kingma, D. P., & Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
10. Srivastava, N., et al. Dropout: A Simple Way to Prevent Neural Networks from Overfitting. JMLR, 2014.
11. Szegedy, C., et al. Rethinking the Inception Architecture for Computer Vision. CVPR 2016. arXiv:1512.00567.
12. Wu, Y., et al. Google's Neural Machine Translation System: Bridging the Gap between Human and Machine Translation. arXiv:1609.08144, 2016.
13. Shazeer, N., et al. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR 2017. arXiv:1701.06538.
14. Sennrich, R., et al. Neural Machine Translation of Rare Words with Subword Units. ACL 2016. arXiv:1508.07909.
15. Vinyals, O., et al. Grammar as a Foreign Language. NeurIPS 2015. arXiv:1412.7449.
16. Dyer, C., et al. Recurrent Neural Network Grammars. NAACL 2016. arXiv:1602.07776.
