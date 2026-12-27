# 注意力机制详解（一）：RNN 的瓶颈，和“查字典”式的 QKV

> 从固定上下文向量，到按需读取的注意力机制
>
> 适合读者：有深度学习或大模型基础的技术同学

先看一个翻译场景。

中文句子：我喜欢在周末读关于深度学习的论文。

模型生成英文 papers 时，最该关注的是“论文”；生成 weekends 时，最该关注的是“周末”。

但早期 Seq2Seq 模型做不到这种“按需回看”。

它会把整句压缩成一个固定向量，Decoder 每一步都只能看同一个向量。

注意力机制，就是为了打破这个瓶颈。

这个系列共六篇，从直觉、公式、架构一路讲到 KV Cache、FlashAttention 和工程避坑。

第一篇先讲清楚：为什么需要注意力，以及 Q、K、V 到底是什么。

## 01 | RNN 的四道坎

在 Transformer 出现之前，序列建模主要靠 RNN，后来有 LSTM 和 GRU。

它们的基本计算是：

```text
h_t = f(h_{t-1}, x_t)
```

每一步都要等上一步的隐藏状态算完，才能算当前步。

这带来四个结构性问题。

第一，长距离依赖难建模。

信息从第 1 个 token 传到第 L 个 token，要经过 L-1 次循环更新。LSTM 的门控能缓解梯度消失，但远距离信息仍然容易衰减。

第二，顺序计算难并行。

计算 h_t 必须等 h_{t-1}。序列越长，GPU 越难吃满并行度。

第三，信息被压进固定长度向量。

不管输入 10 个词还是 1000 个词，标准 Seq2Seq 的 Encoder 最后只给 Decoder 一个上下文向量 c。

第四，长序列训练和推理效率低。

串行链条长，反向传播和状态维护都不便宜。双向 RNN、分层 RNN 能缓解，但没有改变顺序依赖的本质。

## 02 | Seq2Seq 的信息瓶颈

Seq2Seq 通常由 Encoder 和 Decoder 组成，常用于翻译、摘要和问答。

Encoder 读入源序列，产出隐藏状态，再汇总成一个上下文向量：

```text
c = Encoder(x_1, ..., x_L)
s_t = f(s_{t-1}, y_{t-1}, c)
```

问题在于：Decoder 生成每一个目标词时，拿到的都是同一个 c。

句子一长，c 不可能无损保存每个源词的信息。

生成“论文”时，它本应重点看“论文”；生成“周末”时，本应重点看“周末”。但在固定向量方案里，这些信息全挤在一起。

![Seq2Seq 把整句信息压进一个固定向量](images/fig01.png)

*图 1：Encoder 输出一个固定向量 c，Decoder 每一步都只能看它。*

这就是 Seq2Seq 的信息瓶颈：Encoder 有分步表示，Decoder 却只能通过一个固定向量间接访问。

## 03 | 注意力的核心：按需读取

注意力的做法很直接：Decoder 每一步生成时，先回头看 Encoder 的所有隐藏状态，再决定读哪些。

计算分为三步：

```text
e_ij = score(s_{i-1}, h_j)
alpha_ij = softmax_j(e_ij)
c_i = sum_j alpha_ij * h_j
```

其中：

- e_ij 是当前解码状态 s_{i-1} 和源位置 h_j 的匹配分数；
- alpha_ij 是归一化后的注意力权重；
- c_i 是当前步专属的上下文向量。

这样，每一步都有不同的 c_i，模型可以动态地把注意力放到不同源位置。

注意力的本质不是“平均看所有词”，而是：根据当前查询动态计算相关性权重，再按权重聚合信息。

## 04 | 从查字典理解 Q、K、V

理解注意力最直观的类比，是查字典或查图书馆目录。

| 角色 | 类比 | 作用 |
|---|---|---|
| Query | 你想查什么 | 当前查询向量 |
| Key | 书本的标签或目录 | 每个候选的匹配索引 |
| Value | 书里的正文 | 真正被取出的内容 |

你用 Query 和每本书的 Key 比较，匹配度高的书获得更高权重，最后把所有书的内容按权重汇总。

在模型里，Q、K、V 都是输入 X 的线性投影：

```text
Q = X W_Q
K = X W_K
V = X W_V
```

为什么不直接用原始 token 向量互相点积？

因为“我是什么”“我想查什么”“我能提供什么”是三种不同角色。

Q、K、V 用三套不同投影，模型就能在不同表示空间里学习“怎么匹配”和“取什么内容”。同一个 token 在不同上下文里，作为 Query 和作为 Key 时可以有不同表示。

![Query 与 Key 匹配，再按权重读取 Value](images/fig02.png)

*图 2：一次注意力计算：打分、softmax、加权求和。*

## 05 | 一个三 token 的小例子

假设序列里只有 A、B、C 三个 token，当前 Query 是 A。

打分后得到三个 logits：

```text
e_A = [1.6, 0.4, -0.8]
```

做 softmax：

```text
exp:     [4.953, 1.492, 0.449]
sum:     6.894
weights: [0.718, 0.216, 0.065]
```

这表示 A 对自身关注 71.8%，对 B 关注 21.6%，对 C 关注 6.5%。

假设三个 Value 是：

```text
v_A = [1, 0]
v_B = [0, 1]
v_C = [1, 1]
```

加权求和：

```text
o_A = 0.718 * [1, 0]
    + 0.216 * [0, 1]
    + 0.065 * [1, 1]
    = [0.783, 0.281]
```

输出不是简单平均，而是根据当前 Query 与各个 Key 的匹配程度，有选择地聚合 Value。

Query 变了，权重就会重新分配，输出也会变。这就是内容寻址。

## 06 | 本篇小结

- RNN 的串行计算和固定向量瓶颈，限制了长序列建模。
- 注意力让 Decoder 每一步动态回看源序列，按相关性加权读取信息。
- Q 是查询，K 是被匹配的索引，V 是真正取出的内容。
- Q、K、V 是不同的线性投影，让模型能在不同表示空间里完成匹配和读取。

下一篇，我们进入 Transformer 的核心：Scaled Dot-Product Attention、Self-Attention 和 Mask。

*下一篇：注意力机制详解（二）·从 Seq2Seq Attention 到 Self-Attention*

## 参考文献

1. Elman, J. L. Finding Structure in Time. Cognitive Science, 14(2), 1990.
2. Hochreiter, S., & Schmidhuber, J. Long Short-Term Memory. Neural Computation, 9(8), 1997.
3. Cho, K., et al. Learning Phrase Representations using RNN Encoder-Decoder for Statistical Machine Translation. EMNLP 2014. arXiv:1406.1078.
4. Sutskever, I., et al. Sequence to Sequence Learning with Neural Networks. NeurIPS 2014. arXiv:1409.3215.
5. Bahdanau, D., Cho, K., & Bengio, Y. Neural Machine Translation by Jointly Learning to Align and Translate. ICLR 2015. arXiv:1409.0473.
6. Luong, M.-T., et al. Effective Approaches to Attention-based Neural Machine Translation. EMNLP 2015. arXiv:1508.04025.
7. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
