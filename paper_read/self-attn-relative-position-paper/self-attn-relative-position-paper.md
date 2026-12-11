# Self-Attention with Relative Position Representations 精读：把位置从输入挪进注意力

> 逐节拆解 Shaw、Uszkoreit、Vaswani 2018 年 NAACL 论文（arXiv:1803.02155）
>
> 适合读者：用过 Transformer、知道位置编码，但想弄清“相对位置”到底改了哪一步的人

2017 年的 Transformer 用注意力替换了循环和卷积，代价是模型本身不再知道顺序。原论文的解法是把正弦位置编码加到每个输入 token 上——这是绝对位置。2018 年 3 月，Google 的 Peter Shaw、Jakob Uszkoreit 和 Ashish Vaswani 发了一篇 4 页的短文，提出另一种做法：不动输入，而是把相对位置向量直接加进 self-attention 的 Key 和 Value 里。

结论很直接：在 WMT 2014 英德上，big 模型比绝对位置基线高 1.3 BLEU；英法高 0.3 BLEU。更值得注意的是，把相对位置和绝对位置叠加，并没有进一步提升；而且在英德上，只保留 Key 侧的相对位置、去掉 Value 侧，BLEU 不变。

这篇精读按论文结构走：先看 Transformer 的位置问题，再看两条改动的公式、裁剪距离与高效实现，然后逐张表核对实验和消融，最后说清楚它的边界和影响。重点不只是复述“相对位置更好”，而是把每个数字的口径、每个设计选择的代价、以及论文没有验证的部分讲清楚。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Self-Attention with Relative Position Representations |
| 作者 | Peter Shaw、Jakob Uszkoreit、Ashish Vaswani |
| 机构 | Google Research / Google Brain |
| 发表 | arXiv:1803.02155，2018-03-06 首次提交；NAACL 2018 |
| 任务 | WMT 2014 英德、英法机器翻译 |
| 模型 | 标准 Transformer base / big；只改 self-attention 里位置信息的注入方式 |
| 核心改动 | 在 QK^T 和加权求和两处加入成对相对位置向量 |
| 主结果 | 英德 big +1.3 BLEU，英法 big +0.3 BLEU（相对绝对位置基线） |
| 代码 | tensor2tensor |

把论文压成一句话：

**把“绝对位置加到输入”换成“相对位置加到注意力”，英德 big 提升 1.3 BLEU、英法 big 提升 0.3 BLEU；相对位置可以替代绝对位置，两者叠加没有额外收益；英德上 Value 侧的相对位置也可以去掉。**

三个关键数字：

- 29.2 对 27.9：英德 big，相对位置对绝对位置；
- 41.5 对 41.2：英法 big，相对位置对绝对位置；
- 约 7%：相对位置带来的每秒训练步数下降。

先提醒一个口径：这里的 27.9 是作者自己重跑的基线，不是原 Transformer 论文的 28.4。直接拿 29.2 减 28.4 得到 0.8，会低估改动；正确的比较对象是同一套代码、同一套配置下的 27.9。

## 01 | 背景：Transformer 为什么需要位置

Transformer 的 self-attention 对输入顺序是置换不变的：把 token 打乱，attention 输出的集合不变。所以必须显式注入位置，否则模型分不清“狗咬人”和“人咬狗”。

原论文的做法是正弦位置编码，直接加到 encoder 和 decoder 的输入上：

```text
PE(pos, 2i)   = sin(pos / 10000^(2i/d))
PE(pos, 2i+1) = cos(pos / 10000^(2i/d))
```

这是绝对位置：每个位置有一个固定向量，和它在序列里的绝对下标绑定。原论文当时的假设是，正弦编码能帮模型学到“按相对位置注意”，从而泛化到训练时没见过的长度；但位置向量本身仍是绝对的，而且只在最底层加一次，之后靠残差往下传。

对比另外两类结构：
- RNN 按时间步递推，顺序天然在结构里，不需要额外编码；
- 卷积在 kernel 内天然看到相对位置，但超出感受野就要靠堆层；
- Transformer 两者都没有，位置信息怎么给，是一个必须回答的问题。

这篇论文的出发点很直接：与其在输入上告诉模型“你在第几位”，不如在每一层注意力里告诉它“这两个位置隔多远”。

## 02 | 核心思路：把输入看成一个带标签的有向图

论文把 self-attention 的输入序列看成一个**带标签的有向全连接图**：
- 每个 token 是一个节点；
- 任意两个节点 i、j 之间有一条有向边；
- 边的标签是相对位置 j - i。

对每条边，学习两个向量：
- `a_ij^V`：加到 Value 上；
- `a_ij^K`：加到 Key 上。

为什么是两个而不是一个？因为它们在两个不同的地方被直接使用：`a_ij^K` 进入 QK 点积，决定“i 该给 j 多少注意力”；`a_ij^V` 进入加权求和，决定“j 把什么内容贡献给 i”。分开学，就不需要额外的线性变换，表达也更直接。两个向量的维度都是 d_a，论文取 d_a = d_z，也就是每个头的维度。

这个框架不只适用于序列。如果把“边”换成任意关系标签，它就是一般的 relation-aware self-attention。论文在结尾把“带标签的有向图输入”列为未来方向，说明作者清楚：相对位置只是这个框架在线性序列上的一个特例。

## 03 | 两条公式：相对位置加在哪里

标准 self-attention 是：

```text
z_i = Σ_j α_ij (x_j W^V)
α_ij = softmax_j(e_ij)
e_ij = (x_i W^Q)(x_j W^K)^T / √d_z
```

论文改了两处。

第一处，Value 侧，式 (3)：

```text
z_i = Σ_j α_ij (x_j W^V + a_ij^V)
```

第二处，Key 侧，式 (4)：

```text
e_ij = x_i W^Q (x_j W^K + a_ij^K)^T / √d_z
```

注意加法的位置：
- `a_ij^K` 加在 `x_j W^K` 上，再和 `x_i W^Q` 做点积，改变的是“i 对 j 的匹配分数”；
- `a_ij^V` 加在 `x_j W^V` 上，再被 α_ij 加权，改变的是“j 贡献给 i 的内容”。

两个边向量都是 (i, j) 的函数，所以同一对位置共享同一个边表示；但不同层、不同头可以有不同的边表示。论文强调，用简单加法而不是拼接或双线性，是为了后面能高效实现。

还有一个容易忽略的细节：相对位置不是加在输入 embedding 上，而是加在每一层的 Key 和 Value 投影之后。这意味着每层都能重新读取相对位置，而不是只靠残差从底层往上带。

## 04 | 相对位置表示：裁剪到 [-k, k]

对线性序列，相对位置就是 j - i。论文没有为每个可能的距离都学一个向量，而是裁剪：

```text
a_ij^K = w^K_{clip(j-i, k)}
a_ij^V = w^V_{clip(j-i, k)}
clip(x, k) = max(-k, min(k, x))
```

于是只需要 2k+1 个相对位置标签：从 -k 到 +k，超出的距离全部压到 ±k。

两个理由：
- 假设：超过一定距离的精确相对位置作用不大；
- 工程：裁剪让模型能泛化到训练时没见过的序列长度——相对位置表示与序列总长度无关。

这点和绝对位置形成对比：绝对位置向量是“第几位”，长度一变就要处理新位置；相对位置只关心“隔多远”，天然对长度不变。这也是论文和原 Transformer 正弦编码在动机上的接点：两者都希望对未见长度更友好，但一个从输入侧做，一个从注意力侧做。

base 用 k=16，big 用 k=8。这个选择本身也说明：窗口不需要很大，后面的消融会验证这一点。

![绝对位置与相对位置](images/fig01-absolute-vs-relative.png)

*图 1：绝对位置给每个 token 加固定向量；相对位置给每对 (i, j) 一条带距离标签的边。*

## 05 | 高效实现：为什么只慢 7%

问题在于：标准 attention 可以把所有位置的 e_ij 一次矩阵乘算完，因为每个位置只有一个 Key 表示。加入相对位置后，Key 的表示随 (i, j) 变化，不能直接一次算完；如果为每个头、每个位置对都存一份边向量，空间会到 O(h·n²·d_a)。

论文的解法是把式 (4) 拆成两项：

```text
e_ij = [x_i W^Q (x_j W^K)^T
        + x_i W^Q (a_ij^K)^T] / √d_z
```

第一项和标准 attention 完全一样，照旧用批量矩阵乘；第二项只涉及相对位置，用张量 reshape 做成 n 组并行的小矩阵乘，再和第一项相加。式 (3) 同理。

空间上，论文给出两个共享方式（是否启用取决于具体配置）：
- 相对位置表示可以**在头之间共享**，把存储从 O(h·n²·d_a) 降到 O(n²·d_a)；
- 相对位置表示还可以**跨序列共享**，因为同一组偏移对每个样本都一样。

于是 self-attention 的总空间从 O(b·h·n·d_z) 变成 O(b·h·n·d_z + n²·d_a)。在 d_a = d_z 时，相对增量取决于 n / (b·h)。

代价是：P100 上每秒训练步数下降约 7%，但模型规模和 batch 大小可以保持不变。这个数字很关键——它不是“免费的”，但也不是“贵到不能用”。

这里还有一个实现与配置的细微差别：论文说边表示“可以”在头间共享，但 base 实验实际用的是“每层每头独立”，big 才是“每层独立、头间共享”。也就是说，O(n²·d_a) 的省法主要对应 big 的配置；base 并没有用满这个省法。比较两个规模的结果时，要把这层差异记住。

![关系感知自注意力的计算](images/fig02-relation-aware-attention.png)

*图 2：a^K 加在 Key 上改变匹配分数，a^V 加在 Value 上改变内容贡献；两项拆分让矩阵乘仍然可用。*

## 06 | 实验设置

数据是 WMT 2014：
- 英德约 450 万句对；
- 英法约 3600 万句对；
- 32,768 的 word-piece 词表。

训练细节基本沿用 Transformer：
- batch 按长度分桶，每张 GPU 的输入/输出 token 上限 4096，最终每个 batch 约 25,000 source + 25,000 target token；
- Adam，β1=0.9，β2=0.98，ε=1e-9；
- 4,000 步 warmup，之后按原论文的策略衰减；
- label smoothing 0.1；
- beam search，beam size 4，length penalty 0.6。

两种规模：

| 配置 | base | big |
|---|---|---|
| 层数 | 6 + 6 | 6 + 6 |
| d_x | 512 | 1024 |
| d_z（每头） | 64 | 64 |
| 头数 | 8 | 16 |
| FFN 内层 | 1024 | 4096 |
| dropout | 0.1 | 0.3（英德）/ 0.1（英法） |
| 裁剪距离 k | 16 | 8 |
| 边表示 | 每层每头独立 | 每层独立（头间共享） |
| 训练 | 8×K40，100K 步 | 8×P100，300K 步 |
| checkpoint | 不做平均 | 最后 20 个平均 |

两个容易忽略的点：
- base 的 FFN 是 1024，不是原论文的 2048；这是 tensor2tensor 的默认配置。比较时要以论文自己重跑的基线为准，不要跨论文混用数字。
- base 用 8 张 K40、训 100K 步、不做 checkpoint 平均；big 用 8 张 P100、训 300K 步、平均最后 20 个 checkpoint。两个规模的训练配方并不相同。

## 07 | 结果：1.3 BLEU 的账

Table 1 是四组对比，测试集是 newstest2014：

| 模型 | 位置信息 | 英德 | 英法 |
|---|---|---|---|
| base | 绝对位置 | 26.5 | 38.2 |
| base | 相对位置 | 26.8 | 38.7 |
| big | 绝对位置 | 27.9 | 41.2 |
| big | 相对位置 | 29.2 | 41.5 |

拆开看增量：
- base 英德 +0.3，英法 +0.5；
- big 英德 +1.3，英法 +0.3。

摘要里的“1.3 和 0.3”是 big 模型的数字。base 的增益更小，而且英法上 base 的 +0.5 反而比 big 的 +0.3 大。所以“相对位置在英德上大幅领先”主要是一个 big 模型的现象，不能读成“所有设置都稳定涨 1 个点以上”。

更值得注意的两点：

第一，论文明确写到，把正弦绝对位置**叠加**到相对位置上，没有观察到进一步提升。相对位置可以完全替代绝对位置，而不是补充。这是一个很干净的结论：位置信息不是“越多越好”，两种注入方式有重叠。

第二，英德 big 的 29.2 是相对 27.9 的 +1.3；如果拿它和原 Transformer 的 28.4 比，只有 +0.8。差的那 0.5 来自基线重跑，不是方法本身。引用时要么用 27.9 做分母，要么明确说明口径。

![BLEU 结果](images/fig03-bleu-results.png)

*图 3：相对位置在两个任务、两种规模上都更好；英德的 big 增益最大。*

## 08 | 消融：裁剪距离和两个边向量

所有消融都在 base、无绝对位置、英德 dev（newstest2013）上做，所以数字和 Table 1 的 test BLEU 不能直接比。

先看裁剪距离 k：

| k | dev BLEU |
|---|---|
| 0 | 12.5 |
| 1 | 25.5 |
| 2 | 25.8 |
| 4 | 25.9 |
| 16 | 25.8 |
| 64 | 25.9 |
| 256 | 25.8 |

两个结论：
- k=0 等于没有位置信息，BLEU 掉到 12.5，说明位置信息是必需的；
- k≥2 之后基本是平台，25.8 到 25.9 之间波动，继续放大窗口没有收益。

论文的解释是：多层 encoder 可以让精确的相对位置信息传播到裁剪距离之外，所以单层的窗口不用很大。这也是 base 用 k=16、big 用 k=8 仍然够用的原因。反过来说，k 的“最优值”并不敏感，真正重要的是让模型看到 ±2 以内的距离，再大的窗口收益有限。

再看两个边向量的消融：

| a^V | a^K | dev BLEU |
|---|---|---|
| 有 | 有 | 25.8 |
| 无 | 有 | 25.8 |
| 有 | 无 | 25.3 |
| 无 | 无 | 12.5 |

关键在第二行：去掉 Value 侧的 `a^V`，BLEU 不变。也就是说，在这组英德翻译实验里，只保留 Key 侧的相对位置就够了；Value 侧的边向量没有带来可测收益。

论文的措辞很谨慎：“可能只在确定元素间兼容性时加入相对位置就够了，但是否适用于其他任务还需要进一步研究。”这是一个单任务、单数据集的结论，不能直接外推到所有任务。比如在需要“边类型影响输出内容”的图任务里，Value 侧的边信息可能就不可省。

![消融](images/fig04-ablations.png)

*图 4：裁剪距离 k≥2 即进入平台；英德上去掉 a^V 不掉点。*

## 09 | 边界：这篇论文没证明什么

第一，只在翻译上验证。英德、英法各一个测试集，没有语言理解、生成、长文本等任务。相对位置是否普遍更好，这篇给不出答案。

第二，增益不均匀。big 英德 +1.3 很亮眼，但 big 英法只有 +0.3，base 英德也只有 +0.3。单次运行、没有报告方差，0.3 这个量级要谨慎看待；在翻译任务上，零点几个 BLEU 有时会落在噪声范围里。

第三，加法式边表示是设计选择。论文用简单加法换高效实现；拼接、双线性、非线性兼容函数都没有系统比较，只把非线性列为未来工作。所以“相对位置有效”成立，但“这种加法形式是最优的”没有证明。

第四，相对位置不是“更强的绝对位置”，而是“另一种注入位置的方式”。它解决的是长度外推和成对关系建模，不是注意力本身的复杂度。self-attention 的 O(n²) 还在，这篇没有碰。

第五，Value 侧可去，但结论有边界。英德上 `a^V` 无用，不代表在需要边类型影响输出的任务里也无用。论文自己把“带标签的有向图”列为未来方向，说明它清楚这一点。

第六，7% 的减速是在 P100、特定实现下测的；换硬件、换框架，这个比例会变。论文没有给出完整的吞吐或显存曲线。

## 10 | 影响：它留下了什么

这篇论文是“相对位置”进入 Transformer 主流的早期关键一步。它给出的两个想法后来被反复使用：
- **把位置信息加进 attention 的分数里**，而不是只加在输入上；
- **裁剪相对距离**，用有限的标签覆盖长序列。

后来的很多工作沿着这条线走。T5 用分桶的相对位置 bias，Transformer-XL 用相对位置编码做长上下文，都是“在注意力里注入相对位置”的不同实现。另一条线是 RoPE、ALiBi：RoPE 把位置编进 Q/K 的旋转，ALiBi 在注意力分数上加线性偏置；形式不同，但问题意识相同——绝对位置不够好，模型需要的是相对关系。

不过要避免两个常见误读：

一是把它当成“相对位置编码的起点”。在它之前，Parikh 等人的 decomposable attention 已经用过基于距离的注意力偏置，卷积网络也天然带相对位置；这篇的贡献是把相对位置干净地接进 Transformer 的 self-attention，并给出可复现的翻译实验和高效实现。

二是把它当成“终点”。这篇只处理线性序列的相对距离，边表示是加性的、裁剪的、与内容无关的。后面 RoPE 把位置做成旋转、ALiBi 把偏置做成线性惩罚，都是在回答同一个问题的不同分支。

它被频繁引用的原因，可能恰恰是“改动小、可验证、可复现”：只改 self-attention 的两处加法，就能在标准翻译任务上稳定涨点，且实现代价可控。

## 11 | 结论：三句话

1. **问题**：Transformer 对顺序置换不变，绝对位置编码是“在输入上贴标签”，和序列长度绑定。
2. **方法**：把输入看成带标签的有向全连接图，给每对 (i, j) 学 Key/Value 两个相对位置向量，裁剪到 [-k, k]，用两项拆分保持矩阵乘效率。
3. **结果**：英德 big +1.3 BLEU、英法 big +0.3；相对位置可替代绝对位置，叠加无额外收益；英德上 Value 侧可去；代价约 7% 吞吐。

一句话收束：

**这篇论文没有改 Transformer 的骨架，只改了“位置从哪里进来”——从输入上的一次性加法，变成每层注意力里的成对加法。正是这个位置，让相对位置成为后来长上下文和外推研究的常用入口。**

## 参考文献

1. Shaw, P., Uszkoreit, J., & Vaswani, A. Self-Attention with Relative Position Representations. NAACL 2018. arXiv:1803.02155.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Bahdanau, D., et al. Neural Machine Translation by Jointly Learning to Align and Translate. ICLR 2015. arXiv:1409.0473.
4. Gehring, J., et al. Convolutional Sequence to Sequence Learning. ICML 2017. arXiv:1705.03122.
5. Kalchbrenner, N., et al. Neural Machine Translation in Linear Time. arXiv:1610.10099, 2016.
6. Parikh, A. P., et al. A Decomposable Attention Model for Natural Language Inference. EMNLP 2016.
7. Sukhbaatar, S., et al. End-to-End Memory Networks. NeurIPS 2015. arXiv:1503.08895.
8. Veličković, P., et al. Graph Attention Networks. ICLR 2018. arXiv:1710.10903.
9. Ba, J. L., et al. Layer Normalization. arXiv:1607.06450, 2016.
10. Kingma, D. P., & Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
11. Szegedy, C., et al. Rethinking the Inception Architecture for Computer Vision. CVPR 2016. arXiv:1512.00567.
12. Wu, Y., et al. Google's Neural Machine Translation System. arXiv:1609.08144, 2016.
13. Sutskever, I., et al. Sequence to Sequence Learning with Neural Networks. NeurIPS 2014. arXiv:1409.3215.
14. Cho, K., et al. Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation. EMNLP 2014. arXiv:1406.1078.
15. Luong, M.-T., et al. Effective Approaches to Attention-based Neural Machine Translation. EMNLP 2015. arXiv:1508.04025.
16. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
17. Dai, Z., et al. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019. arXiv:1901.02860.
18. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
19. Press, O., et al. Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation. ICLR 2022. arXiv:2108.12409.
