# Transformer-XL 论文精读：段级递归与相对位置，如何越过定长上下文

> 逐节拆解 Dai、Yang 等 2019 年论文 Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context（arXiv:1901.02860）
>
> 适合读者：用过 Transformer、知道位置编码和 KV cache，但想弄清“长上下文”在 2019 年是怎么做的人

2019 年 1 月，CMU 和 Google Brain 的六位作者提交了一篇论文，标题里写着一个很具体的限制：语言模型被“定长上下文”卡住了。

当时的 Transformer 已经在机器翻译上证明了自己，但用到语言建模时有一个尴尬：整篇文档太长，只能切成固定长度的段，一段一段地训练。段与段之间没有信息流动，模型永远看不到段边界之外的内容；切分又常常落在句子中间，导致每段开头几个 token 缺少上下文。论文把后者叫作 context fragmentation（上下文碎片化）。

Transformer-XL 的两个改动，正好对应这两个问题：

- **段级递归（segment-level recurrence）**：把上一段算好的 hidden state 缓存下来，作为当前段的 memory，让信息跨段流动；
- **相对位置编码（relative positional encoding）**：让被复用的状态仍然能分清彼此隔多远，避免段间位置混淆。

结果是五个语言建模数据集都拿到新的最好结果：WikiText-103 从 20.5 降到 18.3，enwik8 论文称首次降到 1.0 bpc 以下（0.99），text8 1.08，One Billion Word 21.8，Penn Treebank 54.52（限定在不做两步微调的设置）；评估阶段最高加速 1,874 倍。

这篇精读按论文结构走：先看定长上下文的两笔账，再拆段级递归和相对位置编码的公式，然后逐张表核对五个数据集、消融、有效上下文长度和速度，最后说清楚它的边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context |
| 作者 | Zihang Dai、Zhilin Yang、Yiming Yang、Jaime Carbonell、Quoc V. Le、Ruslan Salakhutdinov |
| 机构 | Carnegie Mellon University、Google Brain |
| 发表 | arXiv:1901.02860，2019 年 1 月首次提交；ACL 2019 |
| 任务 | 词级与字符级语言建模 |
| 模型 | 在 Transformer 上加入段级递归与相对位置编码；16 层 10 头（WikiText-103） |
| 数据 | WikiText-103、enwik8、text8、One Billion Word、Penn Treebank |
| 主结果 | 论文报告五个数据集刷新最好结果（PTB 限定无两步微调）；评估最高 1,874× 加速 |

把论文压成一句话：

**把上一段的 hidden state 缓存下来作为当前段的 memory，再用相对位置编码消除段间的位置混淆；Transformer-XL 在五个语言建模数据集上刷新 SOTA，并把评估加速到 1,800 倍以上。**

三个关键数字：

- 18.3 对 20.5：WikiText-103 困惑度，此前最好来自 Adaptive Input；
- 0.99：enwik8 的 bpc，论文称首次在广泛研究的字符级基准上低于 1.0；
- 1,874×：评估阶段相对 Al-Rfou 等人 vanilla Transformer 的加速。

先提醒三个口径：

- Penn Treebank 的 54.52 是“不做两步微调”里的最好；MoS + Finetune 的 54.44 仍然略低，所以这个 SOTA 有定语；
- 摘要里的“比 RNN 长 80%、比 vanilla Transformer 长 450%”不是同一个模型算出来的，后面会拆；
- “1,800+ 倍”是评估加速，不是训练加速；训练阶段仍然要做段内反向传播。

## 01 | 问题：定长上下文的两笔账

语言模型要估计整篇 token 序列的联合概率，通常自回归分解：

```text
P(x) = Π_t P(x_t | x_<t)
```

Transformer 要把任意长的上下文压成一个固定大小的表示。理论上可以一次处理整篇文档，但显存和计算都不允许；实践中只能把语料切成固定长度的段，在每段内部训练。Al-Rfou 等人的字符级 Transformer 就是这么做的：段与段之间没有任何信息流，前向和反向都不跨段。

这带来两个问题。

**第一，最大依赖长度被段长 L 卡死。** 字符级语言模型的段长通常只有几百个字符，模型再深、注意力再直接，也看不到 L 之外的 token。self-attention 本来比 RNN 更不容易受梯度消失影响，但这个优势在定长段里发挥不出来。

**第二，上下文碎片化。** 切分是为了效率，通常直接按固定长度切，不尊重句子或其他语义边界。于是一段的前几个 token 可能正好落在句子中间，缺少必要的左侧上下文；模型只能用不完整的信息去预测，优化效率低，效果也差。论文把这个问题命名为 context fragmentation。

评估阶段还有一笔账。vanilla 模型每次读入和训练时一样长的段，但只在最后一个位置做一次预测；下一步窗口右移一个 token，整段又要从头算一遍。这样能保证每个预测都用上训练时见过的最长上下文，也缓解了训练时的碎片化，但代价极高：生成长文本时，计算量随生成长度线性增长，每一步都在重复计算几乎相同的内容。

那为什么不直接把段拉长？因为 self-attention 对段长的代价是二次的，显存也吃不消；而且段再长，仍然是定长，问题只是被推迟，没有被解决。RNN 有天然的时间递推，但有效上下文平均只有约 200 个词，梯度消失和爆炸也不好优化。

论文的目标因此很明确：**把递归引入纯 self-attention 模型，让信息跨段流动，同时不破坏时间上的一致性。** 后一句是关键：状态一旦被复用，位置信息就必须重新设计，否则模型分不清“上一段的第 j 个位置”和“当前段的第 j 个位置”。

![定长上下文的两笔账](images/fig01-fixed-context.png)

*图 1：定长分段让依赖被 L 截断，切分又造成上下文碎片化；评估时窗口每次右移 1 个 token，整段重算。*

## 02 | 方法一：段级递归与状态复用

先把记号定下来。两段连续的长度为 L 的序列记作：

```text
s_τ     = [x_{τ,1}, ..., x_{τ,L}]
s_{τ+1} = [x_{τ+1,1}, ..., x_{τ+1,L}]
```

第 n 层对第 τ 段产生的 hidden state 记作 h_τ^n ∈ R^{L×d}，d 是 hidden 维度。Transformer-XL 在计算第 τ+1 段时，不再从零开始，而是把上一段的 hidden state 缓存下来，和当前段的输入拼在一起：

```text
h~_{τ+1}^{n-1} = [ SG(h_τ^{n-1}) ◦ h_{τ+1}^{n-1} ]
q, k, v = h~ W_q, h~ W_k, h~ W_v
h_{τ+1}^n = TransformerLayer(q, k, v)
```

其中 SG(·) 是 stop-gradient，◦ 表示沿长度维度拼接。关键在两点：

- **K 和 V 条件在扩展上下文上**：当前段的每个 query 不仅能看到当前段，还能看到上一段缓存下来的 key/value；
- **缓存部分是 stop-gradient**：梯度只在当前段内反传，不会穿过缓存回到上一段。

这和 RNN 的递推不完全一样。RNN 是同一层在时间上递推；Transformer-XL 的递归依赖会“下沉一层”：h_{τ+1}^n 依赖的是 h_τ^{n-1}，不是 h_τ^n。因此，最大依赖长度会随层数 N 和段数一起线性增长，量级是 O(N×L)。论文把它类比成 truncated BPTT：都只反传有限步；区别在于 Transformer-XL 缓存的是一整段 hidden state，而不只是最后一个状态，而且必须配合相对位置编码才能用。

缓存也不限于上一段。理论上可以缓存任意多段，只要显存允许；论文把缓存起来的 M 个位置的 hidden state 记作 memory m_τ^n ∈ R^{M×d}。训练时 M 设为段长 L，评估时可以增大到数倍，让模型看到更长的上下文。

这个设计同时带来三个收益：

1. **更长的依赖**：信息可以通过递归连接跨段传播，最大依赖从 L 变成 O(N×L)；
2. **缓解碎片化**：当前段开头能拿到上一段结尾的上下文，不必从零猜；
3. **更快的评估**：上一段的表示可以复用，不用像 vanilla 模型那样每次右移都整段重算。

第三条是很多人忽略的：Transformer-XL 不只把困惑度做低了，还把长文本生成的评估成本降了一个数量级。后面的 Table 9 会给出 1,874× 的数字。

![段级递归与状态复用](images/fig02-recurrence.png)

*图 2：上一段的 hidden state 被 stop-gradient 缓存为 memory，当前段的 K/V 因此看到扩展上下文；递归依赖下沉一层。*

## 03 | 方法二：相对位置编码

段级递归有一个必须先解决的问题：位置信息怎么办？

标准 Transformer 把绝对位置编码 U ∈ R^{L_max×d} 加到输入 embedding 上，第 i 行 U_i 对应段内第 i 个绝对位置。如果直接把同一套 U_{1:L} 用到每一段，那么 x_{τ,j} 和 x_{τ+1,j} 会拿到完全相同的 U_j。模型没有任何信息区分这两个位置，缓存复用的 hidden state 就会产生时间上的混淆，论文称之为 temporal confusion。

一个自然的想法是给不同段加上段号，或者用更大的绝对位置表；但段长和段数都不固定，绝对位置表很难覆盖，模型也没法泛化到训练时没见过的长度。

Transformer-XL 的选择是：**只编码相对位置。** 当 query q_{τ,i} 去注意 key k_{τ,j} 时，它不需要知道 j 的绝对下标，只需要知道 i-j。绝对位置可以从相对距离递归恢复，所以时间信息不会丢。

论文没有直接另起一套公式，而是从标准注意力的四项分解出发。对同一段内的 query i 和 key j，绝对位置下的注意力分数可以写成：

```text
A_abs(i,j) = E_i^T W_q^T W_k E_j     (a)
           + E_i^T W_q^T W_k U_j     (b)
           + U_i^T W_q^T W_k E_j     (c)
           + U_i^T W_q^T W_k U_j     (d)
```

四项分别对应：内容对内容、内容对位置、位置对内容、位置对位置。论文做了三处重参数化：

- 把 (b)、(d) 里的绝对位置 U_j 换成相对位置 R_{i-j}；
- 把 (c)、(d) 里的 query 位置项 U_i^T W_q 换成可训练向量 u 和 v；
- 把 key 的投影拆成两个矩阵：W_{k,E} 产生内容 key，W_{k,R} 产生位置 key。

于是相对位置下的分数变成：

```text
A_rel(i,j) = E_i^T W_q^T W_{k,E} E_j       (a)
           + E_i^T W_q^T W_{k,R} R_{i-j}   (b)
           + u^T W_{k,E} E_j               (c)
           + v^T W_{k,R} R_{i-j}           (d)
```

每一项都有直观含义：

- (a) 是纯内容寻址：query 和 key 的内容越匹配，分数越高；
- (b) 是内容相关的位置偏置：同样的相对距离，对不同内容可以有不同的权重；
- (c) 是全局内容偏置：与 query 位置无关，只跟 key 的内容有关；
- (d) 是全局位置偏置：只跟相对距离有关，与内容无关。

为什么要用可训练的 u、v 替换 query 位置项？论文的理由是：query 在所有位置上共享同一个位置偏置，所以“对不同词的注意力偏好”不应该随 query 的绝对位置变化。u 和 v 把这个全局偏置从 query 的具体位置里解耦出来。

这里的 R 是正弦编码矩阵，没有可学习参数；只有 u、v、W_{k,E}、W_{k,R} 是可训练的。这一点和 Shaw 等人的相对位置表示不同：

- Shaw 的公式只保留了 (a) 和 (b)，丢掉了 (c)、(d) 两个偏置项；
- Shaw 把 W_k R 合并成一个可训练矩阵 R̂，等于放弃了正弦编码自带的归纳偏置；
- Transformer-XL 保留正弦 R，并把内容 key 和位置 key 的投影分开。

保留正弦形式的好处是长度外推：模型在某个 memory 长度上训练，评估时把 memory 拉长几倍，位置编码仍然有意义。这也是论文敢在评估阶段把 attention length 从 128 拉到 640 的原因之一。

最后一个工程细节：如果对每一对 (i, j) 都算 W_{k,R} R_{i-j}，复杂度是 O(L²)。但 i-j 的取值范围只有 0 到 M+L-1，可以先把所有可能的 W_{k,R} R_d 算成一个矩阵，再用一次矩阵乘加若干次左移得到全部结果，把这一项的代价降到线性。注意，这只省掉了相对位置项的额外开销；attention 本身对扩展上下文的复杂度仍然是二次的。

![相对位置编码](images/fig03-relative-position.png)

*图 3：绝对位置在段间重复，模型无法区分；相对位置只编码 i-j，并把四项重参数化成内容项与位置项。*

## 04 | 实验设置

论文在五个语言建模数据集上评测，覆盖词级和字符级：

- **WikiText-103**：1.03 亿训练 token，2.8 万篇文章，平均每篇 3,600 token，是当时最大的长依赖词级基准；训练 attention length 384，评估 1,600；使用 adaptive softmax 和 adaptive input；
- **enwik8**：1 亿字节的原始维基百科文本；训练 attention length 784，评估 3,800；分别训练 12、18、24 层；
- **text8**：1 亿字符的预处理维基百科文本，只保留小写字母和空格；直接沿用 enwik8 的最佳模型和超参数，不再调；
- **One Billion Word**：句子被打乱，不保留长程依赖，主要测试短程建模；
- **Penn Treebank**：只有 100 万训练 token，测试小数据上的泛化；使用 variational dropout 和权重平均。

WikiText-103 的主模型在附录 D 的注意力可视化里写明是 16 层、10 头，memory 长度 640；标准版 151M 参数，large 版 257M。enwik8 的 12 层模型 41M，18 层 88M，24 层 277M。One Billion Word 的 base 是 0.46B，large 是 0.8B。

| 数据集 | 模型规模 | 上下文设置 |
|---|---|---|
| WikiText-103 | 151M / 257M | 384 → 1,600 |
| enwik8 | 41M / 88M / 277M | 784 → 3,800 |
| text8 | 277M | 沿用 enwik8 配方 |
| One Billion Word | 0.46B / 0.8B | 句子已打乱 |
| Penn Treebank | 24M | 100 万 token |

这张表里最值得注意的是“训练长度 → 评估长度”这一列。WikiText-103 训练时只看 384 个 token，评估时拉到 1,600；enwik8 训练 784，评估 3,800。相对位置编码的作用就在这里：绝对位置表很难从 384 外推到 1,600，而相对距离可以。

## 05 | 主结果：五个数据集

先看 WikiText-103。此前最好的单模型是 Baevski 和 Auli 的 Adaptive Input，困惑度 20.5；Transformer-XL large 做到 18.3，标准版 24.0。这是论文最核心的一个数字，因为 WikiText-103 的文章平均长度 3,600 token，正好考验跨段依赖。

enwik8 上，12 层 Transformer-XL 做到 1.06 bpc，比 Al-Rfou 的 12 层 vanilla Transformer（1.11）低 0.05；同时追平了对方的 64 层模型（1.06），而参数量只有 41M 对 235M，约 17%。把模型加大到 18 层、24 层，分别做到 1.03 和 0.99；论文称 0.99 是当时广泛研究的字符级基准上第一次低于 1.0。重要的是，Transformer-XL 没有用 Al-Rfou 的辅助损失，全部收益归功于架构。

text8 上，24 层模型做到 1.08 bpc，此前最好是 Al-Rfou 64 层的 1.13。论文没有为 text8 单独调参，直接套用 enwik8 的配方，这说明增益不是调出来的。

One Billion Word 的句子被打乱，理论上不需要长程依赖。Transformer-XL base 做到 23.5，large 做到 21.8；此前单模型最好是 23.7。论文用这个结果说明：方法不只对长序列有效，对短序列也有增益。

Penn Treebank 只有 100 万 token。Transformer-XL 做到 54.52，超过此前不做两步微调的最好结果 55.3；但 MoS + Finetune 的 54.44 仍然略低。所以这里的准确说法是“不做两步微调的新 SOTA”，不是“所有设置下的 SOTA”。

| 数据集 | Transformer-XL | 此前最好 |
|---|---|---|
| WikiText-103（PPL） | 18.3（257M） | 20.5（247M） |
| enwik8（bpc） | 0.99（24L，277M） | 1.06（64L，235M） |
| text8（bpc） | 1.08（24L，277M） | 1.13（64L，235M） |
| One Billion Word（PPL） | 21.8（0.8B） | 23.7（1.0B） |
| Penn Treebank（PPL） | 54.52（24M） | 55.3（24M） |

三个口径提醒：

- enwik8 的 0.99 是 24 层对 64 层；如果按同层数比，12 层是 1.06 对 1.11，差 0.05；
- Penn Treebank 的 55.3 是“无两步微调”基线；带两步微调的 54.44 更低，Transformer-XL 并没有全面超过它；
- 五个数据集的指标不完全可比：PPL 和 bpc 是两种尺度，参数量也从 24M 到 0.8B 不等。

![五个数据集的相对提升](images/fig04-main-results.png)

*图 4：按相对降幅看，WikiText-103 降 10.7%，One Billion Word 降 8.0%，enwik8 和 text8 各降约 4.5%，Penn Treebank 降 1.4%。*

## 06 | 消融：递归和相对位置都不能少

论文在 WikiText-103 上做了一组 128M 参数的消融，比较递归、位置编码和损失口径。核心结果：

| 设置（128M） | PPL best | 评估 attn len |
|---|---|---|
| 递归 3 段 + 本文编码 + full | 26.77 | 500 |
| 递归 3 段 + Shaw 编码 + full | 27.94 | 256 |
| 无递归 + 绝对位置 + half | 30.97 | 120 |
| 无递归 + Al-Rfou 编码 + half | 31.16 | 120 |

先解释“full”和“half”：full 是对段内所有位置都算交叉熵；half 是只对最近一半位置算。论文发现，绝对位置编码只有在 half 损失下才工作得好，因为 half 排除了训练时 attention 长度很短的位置，泛化更好。这也解释了为什么 vanilla Transformer 的基线要用 half。

从表里能读出三件事：

1. **递归和本文编码要一起用**：26.77 是最好的组合；换成 Shaw 编码掉到 27.94；去掉递归、换成绝对位置掉到 30.97 或 31.16。
2. **相对位置决定了评估时能不能拉长 attention**：本文编码可以把评估 attention 拉到 500（151M 模型甚至到 640），Shaw 编码只能到 256，绝对位置只能停在 120。也就是说，训练时 backprop 长度只有 128，但评估时能看多长，取决于位置编码的形式。
3. **递归段数不是越多越好**：表里把递归从 3 段加到 7 段，PPL 反而变差（29.02 / 30.10 对 26.77）。论文没有展开解释这个现象；它至少说明“缓存更多”本身不是收益来源，训练与评估的长度匹配、优化难度都会影响结果。

151M 模型的结论类似：PPL init 23.43，评估 attention 拉到 300 / 450 / 640 时，PPL best 分别是 23.35 / 23.16 / 23.09。只有用本文的相对位置编码，拉长评估上下文才会持续降 PPL。

论文还在 One Billion Word 上做了一个更干净的控制实验。这个数据集没有长程依赖，所以任何提升都只能归因于“解决上下文碎片化”。结果是：有递归 25.2，无递归 27.1；换成 Shaw 编码 25.7。也就是说，即使不需要长程依赖，段级递归仍然有 1.9 个点的提升，这支持了“递归同时缓解碎片化”的解释。

最后，论文在相同 GPU 显存的约束下比较（附录 A 的 Table 10）：即使把 backprop 长度缩短，Transformer-XL 仍然优于基线。这说明收益不是靠“多用显存”换来的。

![消融与有效上下文](images/fig05-evidence.png)

*图 5：左：128M 消融，递归加本文编码最好；右：RECL，Transformer-XL 的有效上下文明显更长。*

## 07 | RECL 与速度：怎么量化“更长”

“依赖更长”不能只看困惑度，还要有直接的度量。Khandelwal 等人提出过 Effective Context Length（ECL）：增加上下文长度，如果带来的增益超过某个阈值，就认为这个长度是有效的。但 ECL 有一个问题：一个模型如果只用很短的上下文就把困惑度做得很低，再增加上下文本来就很难有提升；用同一个绝对阈值比较不同模型不公平。

论文提出 Relative Effective Context Length（RECL）。做法是：

- 把一组同参数预算的模型放在一起比较；
- 对每个位置，用组内所有模型在短上下文下的最小损失作为基线；
- 只统计长上下文相对这个基线的相对困惑度下降；
- 还可以用参数 r 只保留“短上下文表现最差”的 top-r 难例；
- 相对增益低于 1% 时，就认为到达有效上下文长度。

结果如下（单位：词）：

| 模型（同参数预算分组） | r = 0.1 | r = 1.0 |
|---|---|---|
| Transformer-XL 151M | 900 | 700 |
| Transformer-XL 128M | 700 | 500 |
| QRNN | 500 | 300 |
| LSTM | 400 | 200 |
| Transformer | 128 | 128 |

151M 模型在 r=0.1 时能建模约 900 个词的依赖，这是论文正文里“900 words”的来源。论文接着说，Transformer-XL 的 RECL 比 RNN 长 80%，比 vanilla Transformer 长 450%。这两个百分比要对上具体的行：

- 80% 对得上 151M 的 900 对 QRNN 的 500（900/500 = 1.8）；
- 450% 对得上 128M 的 700 对 Transformer 的 128（700/128 ≈ 5.47，即长 447%）。

也就是说，这两个百分比不是同一个模型、同一个分组算出来的。引用时最好带上“同参数预算”和具体行，否则容易把 900 和 128 直接相除，得到 603% 这种对不上的数字。

速度方面，论文在 One Billion Word 上比较了每 token 的评估时间：

| 方法 | PPL | 相对 Al-Rfou 的加速 |
|---|---|---|
| Transformer-XL | 25.2 | 1,874× |
| 换 Shaw 编码 | 25.7 | 1,409× |
| 去掉递归 | 27.1 | 773× |

加速来自状态复用：vanilla 模型每右移一个 token 就要把整段重算，Transformer-XL 直接复用上一段缓存。注意，这是评估加速，不是训练加速；训练时仍然要做段内反向传播，缓存也占显存。

## 08 | 生成与注意力

论文只用 WikiText-103 训练，就尝试生成数千 token 的文本。生成设置是：从测试集随机取最多 512 个 token 作为种子，每一步在 top-40 的分布里采样，生成 500 或 1,000 个 token，不做挑选。附录 E 给了三个例子；论文的说法是“相对连贯、有细节瑕疵”，其中一个例子能按月份和日期叙述 1805 年的战役，只在结尾把 1805 写成了 1804。

注意力可视化在附录 D。模型是 16 层、10 头，共 160 个头，memory 长度 640。论文挑了三个注意力范围较宽的头：

- 第 1 层第 8 个头：几乎均匀地看整个 memory，像是在为高层筛选信息；
- 第 8 层第 78 个头：稀疏地散落在整个 memory，不同 query 位置共享一些关注点；
- 第 16 层第 158 个头：每个 query 位置有自己独立的稀疏焦点。

论文还把注意力分数拆回四项看：内容项 (a) 平均后基本均匀，只有少数语义相近的词被突出；内容相关位置项 (b) 的整体趋势和完整注意力最像，说明“偏向附近 token”主要来自这一项；全局位置项 (d) 也偏向附近，但更平缓、覆盖更长。这些观察是描述性的，不是严格的机制证明，但和“相对位置在起作用”的直觉一致。

## 09 | 边界与影响

Transformer-XL 很强，但它没有解决所有问题。

**第一，梯度仍然被截断。** 缓存是 stop-gradient 的，反向传播只在当前段内进行。模型学会了“使用”memory，但没有通过 memory 去优化更早的历史。这和 truncated BPTT 是同一类折中：能学长依赖，但不是全历史反传。

**第二，memory 有成本。** 缓存多少段受显存限制；评估时可以加大 memory，但不可能无限加。论文的“beyond a fixed-length context”是“越过定长段”，不是“无限上下文”。

**第三，attention 仍然是二次的。** 相对位置项的高效计算只把额外开销降到线性；当前段加 memory 的注意力矩阵仍然随上下文长度平方增长。这也是后来长上下文研究继续要处理的问题。

**第四，验证范围是语言建模。** 论文没有做下游预训练/微调实验，没有 GLUE、SQuAD 这类任务；它的主张是“语言建模可以越过定长上下文”，不是“所有 NLP 任务都因此变好”。

**第五，结果都有定语。** Penn Treebank 是“不做两步微调”的 SOTA；One Billion Word 是单模型、且句子已打乱；RECL 依赖 1% 阈值和 top-r 的选择；五个数据集的参数量、指标都不同。引用时要带上这些条件。

**第六，消融里递归 3 段优于 7 段。** 这说明“记忆更长”不等于“效果更好”；训练长度、评估长度、优化难度要匹配。论文没有把这一点展开，读的时候不必把它当成“记忆越多越好”的证据。

影响方面，Transformer-XL 至少留下了三条线：

- **相对位置编码**：Shaw 等人把相对位置加进 Key/Value，Transformer-XL 把它重参数化成四项、保留正弦 R，并用于状态复用；后来的 XLNet、T5 的相对位置 bias、RoPE、ALiBi 都在这条线上继续走；
- **段级记忆**：XLNet 直接建立在 Transformer-XL 之上；Compressive Transformer 进一步把旧 memory 压缩，以覆盖更长的历史；后来的长上下文模型大多要回答“旧状态怎么存、怎么取”；
- **纯 self-attention 可以打过 RNN**：论文明确说，Transformer-XL 是第一个在字符级和词级语言建模上都显著优于 RNN 的 self-attention 模型。

这里要避免一个常见混淆：Transformer-XL 的 memory 和今天推理里的 KV cache 不是一回事。KV cache 是在同一条序列的增量解码中缓存已经算过的 K/V，避免重复计算；Transformer-XL 的 memory 是跨段缓存 hidden state，目的是建立递归连接、扩展上下文。两者都叫“缓存”，但动机和粒度不同。

另一条线是 GPT-2/3：它们没有采用段级递归，而是直接扩大上下文窗口、扩大模型和数据。Transformer-XL 是同时期的另一条分支；它的相对位置和记忆思路，后来以不同形式进入了长上下文研究。

## 10 | 结论：三句话

1. **问题**：定长分段让依赖被 L 截断，切分又造成上下文碎片化；评估时逐 token 重算，成本极高。
2. **方法**：把上一段的 hidden state 以 stop-gradient 缓存为 memory，让 K/V 看到扩展上下文；用相对位置编码替代绝对位置，使状态复用不产生时间混淆。两者缺一不可。
3. **结果**：五个语言建模数据集刷新 SOTA，RECL 比 RNN 长 80%、比 vanilla Transformer 长 450%（注意分组），评估最高加速 1,874×；但梯度仍截断、注意力仍二次、上下文仍受 memory 限制。

用一句话收束：

**Transformer-XL 的关键不是“把上下文变长”，而是“让被复用的状态仍然知道彼此隔多远”——段级递归负责把信息带过边界，相对位置负责让这份记忆不失去时间感。**

## 参考文献

1. Dai, Z., Yang, Z., Yang, Y., Carbonell, J., Le, Q. V., & Salakhutdinov, R. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019. arXiv:1901.02860.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Al-Rfou, R., et al. Character-Level Language Modeling with Deeper Self-Attention. AAAI 2019. arXiv:1808.04444.
4. Shaw, P., Uszkoreit, J., & Vaswani, A. Self-Attention with Relative Position Representations. NAACL 2018. arXiv:1803.02155.
5. Merity, S., et al. Pointer Sentinel Mixture Models. ICLR 2017. arXiv:1609.07843.
6. Merity, S., et al. Regularizing and Optimizing LSTM Language Models. ICLR 2018. arXiv:1708.02182.
7. Baevski, A., & Auli, M. Adaptive Input Representations for Neural Language Modeling. ICLR 2019. arXiv:1809.10853.
8. Grave, E., et al. Efficient Softmax Approximation for GPUs. ICML 2017. arXiv:1609.04309.
9. Chelba, C., et al. One Billion Word Benchmark for Measuring Progress in Statistical Language Modeling. arXiv:1312.3005, 2013.
10. Khandelwal, U., et al. Sharp Nearby, Fuzzy Far Away: How Neural Language Models Use Context. ACL 2018. arXiv:1805.04623.
11. Mikolov, T., et al. Recurrent Neural Network Based Language Model. Interspeech 2010.
12. Hochreiter, S., & Schmidhuber, J. Long Short-Term Memory. Neural Computation, 1997.
13. Yang, Z., et al. XLNet: Generalized Autoregressive Pretraining for Language Understanding. NeurIPS 2019. arXiv:1906.08237.
14. Rae, J. W., et al. Compressive Transformers for Long-Range Sequence Modelling. ICLR 2020. arXiv:1911.05507.
15. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
16. Press, O., et al. Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation. ICLR 2022. arXiv:2108.12409.
17. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
18. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
19. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
