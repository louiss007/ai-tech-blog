# 注意力机制详解（二）：从 Seq2Seq Attention 到 Self-Attention

> QK^T、缩放、Mask 和四种注意力模式，一次讲清
>
> 适合读者：想真正看懂 Transformer 注意力公式的工程师

上一篇我们用“查字典”理解了 Q、K、V。

这一篇把公式拆开：QK^T 在算什么，为什么要除以 sqrt(d_k)，Mask 到底遮什么，以及 Self-Attention 为什么能取代 RNN。

## 01 | 四种注意力，先分清楚

很多概念混在一起，是因为没区分两件事：

- Q 和 K/V 是否来自同一个序列；
- 能不能看到未来 token。

| 类型 | Q 与 K/V 来源 | 典型用途 |
|---|---|---|
| Seq2Seq Attention | Q 来自 Decoder，K/V 来自 Encoder | 早期 RNN 翻译 |
| Self-Attention | Q、K、V 都来自同一序列 | BERT 类理解任务 |
| Cross-Attention | Q 来自查询侧，K/V 来自外部序列 | T5、多模态、RAG |
| Causal Self-Attention | Q、K、V 同源，但只看过去 | GPT 类自回归生成 |

![四种注意力模式](images/fig03.png)

*图 1：先看 Q 与 K/V 是否同源，再看是否允许看未来。*

Seq2Seq Attention 最早用于 RNN 机器翻译。Decoder 每一步用当前隐藏状态查询 Encoder 的所有隐藏状态，权重表示目标词对源词的软对齐。

打分函数有两类：

```text
加性：e = v^T tanh(W_q q + W_k k)
点积：e = q · k / sqrt(d_k)
```

加性注意力用一个小前馈网络打分，适合早期 RNN；点积注意力可以写成矩阵乘法，更适合 GPU 并行。

Self-Attention 让同一个序列内部的 token 互相查询。每个 token 的表示都会融合全局上下文，任意两个 token 之间的信息路径是 O(1)。

Cross-Attention 则是“一个序列查询另一个表示”。Query 和 Key/Value 的长度可以不同，所以注意力矩阵不一定是方阵。

## 02 | Scaled Dot-Product Attention

标准公式：

```text
Attention(Q, K, V)
= softmax(Q K^T / sqrt(d_k)) V
```

逐项拆开：

| 张量 | 形状 | 含义 |
|---|---|---|
| X | [B, L, d_model] | 输入序列 |
| Q / K / V | [B, L, d_k] | 投影后的查询、键、值 |
| scores | [B, L, L] | 每对 Query-Key 的分数 |
| weights | [B, L, L] | softmax 后的权重 |
| output | [B, L, d_k] | 每个位置的聚合结果 |

举例：B=2，L=1024，d_model=512，d_k=64。

```text
X:       [2, 1024, 512]
Q/K/V:   [2, 1024, 64]
Q K^T:   [2, 1024, 1024]
output:  [2, 1024, 64]
```

scores 的第 i 行第 j 列，表示第 i 个 Query token 对第 j 个 Key token 的关注分数。

softmax 在最后一个维度做，也就是 Key 维度。每一行权重之和为 1。

如果是 Cross-Attention，Query 长度 L_q 和 Key/Value 长度 L_k 不同，scores 的形状就是 [B, L_q, L_k]。

## 03 | 为什么要除以 sqrt(d_k)

点积是 d_k 个分量相乘再相加：

```text
q · k = sum_{i=1..d_k} q_i * k_i
```

假设每个分量独立、均值为 0、方差为 1，那么点积的方差是：

```text
Var(q · k) = d_k
std(q · k) = sqrt(d_k)
```

d_k 越大，logits 波动越大。d_k=64 时标准差是 8，d_k=512 时约 22.6。

这会带来两个问题。

第一，softmax 容易饱和。

如果 logits 是 [10, 0]，softmax 大约是 [0.99995, 0.00005]，模型几乎只关注一个位置。

第二，梯度容易变小。

softmax 的梯度与 p_i(1-p_i) 有关。输出越接近 one-hot，梯度越小，训练越不稳定。

除以 sqrt(d_k) 后，方差变成 1：

```text
Var(q · k / sqrt(d_k)) = d_k / d_k = 1
```

logits 尺度回到稳定范围，不同 head_dim 下的注意力分布更可控。

需要说明：真实模型的 Q/K 分布并不严格满足独立同分布假设，所以这是一个理论启发式。但它显著降低了初始化时因维度增大导致的系统性方差膨胀，是训练稳定的重要细节。

## 04 | Mask：在 softmax 之前挡住位置

注意力默认每个 Query 可以看所有 Key。但有两类位置不该看。

第一类是 Padding Mask。

batch 中短序列会补齐到最大长度，补上的 pad token 不是真实内容。做法是把这些位置的分数设为负无穷，softmax 后权重为 0。

第二类是 Causal Mask。

自回归生成第 i 个 token 时，不能看到 j > i 的未来 token。GPT 类模型使用下三角 mask。

![Mask 在 softmax 之前挡住不该看的位置](images/fig04.png)

*图 2：Causal Mask 只保留下三角；Padding Mask 遮住填充位置。*

长度为 4 的 causal mask 示例：

```text
        Key
Query   0    1    2    3
  0     ✓    ×    ×    ×
  1     ✓    ✓    ×    ×
  2     ✓    ✓    ✓    ×
  3     ✓    ✓    ✓    ✓
```

在 softmax 之前，把不可见位置的分数设为 -inf：

```text
[  0, -inf, -inf, -inf ]
[  0,    0, -inf, -inf ]
[  0,    0,    0, -inf ]
[  0,    0,    0,    0 ]
```

softmax 后，被遮住的位置权重精确为 0。

## 05 | Mask 的三个实现细节

第一，Mask 必须加在 softmax 之前。

先 mask 再 softmax，归一化分母才会排除被遮住的位置。如果先 softmax 再乘 mask，剩下的权重不再归一化。

第二，注意全 mask 行。

如果某一行的所有位置都被遮住，softmax 的输入全是 -inf，输出会变成 NaN。真实 token 行通常至少能看到自己，但 padding query 行要特别小心。

第三，注意布尔语义和广播。

不同框架中，True 可能表示“允许”，也可能表示“遮住”，混用会得到完全相反的结果。

常见 scores 形状是 [B, H, L_q, L_k]，padding mask 要广播成 [B, 1, 1, L_k]：

```python
key_padding_mask = mask[:, None, None, :]
scores = scores.masked_fill(
    key_padding_mask, float("-inf")
)
```

不同模块的 mask 规则也不同：

- Encoder Self-Attention：双向，只 mask padding；
- Decoder Causal Self-Attention：causal mask + padding mask；
- Cross-Attention：通常只 mask source padding，目标侧按解码方式处理。

## 06 | 本篇小结

- 四种注意力的关键区别是 Q/K/V 是否同源，以及是否允许看未来。
- Scaled Dot-Product Attention 的核心是 QK^T、缩放、softmax 和加权求和。
- 除以 sqrt(d_k) 是为了控制 logits 方差，避免 softmax 饱和和梯度消失。
- Mask 必须加在 softmax 之前，并注意全 mask 行、布尔语义和广播维度。

下一篇讲多头注意力、位置编码，以及 Transformer 中 Encoder、Decoder 和 Cross-Attention 的具体用法。

*下一篇：注意力机制详解（三）·多头、位置编码与 Transformer 的三种注意力*

## 参考文献

1. Bahdanau, D., Cho, K., & Bengio, Y. Neural Machine Translation by Jointly Learning to Align and Translate. ICLR 2015. arXiv:1409.0473.
2. Luong, M.-T., et al. Effective Approaches to Attention-based Neural Machine Translation. EMNLP 2015. arXiv:1508.04025.
3. Parikh, A. P., et al. A Decomposable Attention Model for Natural Language Inference. EMNLP 2016. arXiv:1606.01933.
4. Lin, Z., et al. A Structured Self-attentive Sentence Embedding. ICLR 2017. arXiv:1703.03130.
5. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
6. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
7. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI Technical Report, 2019.
8. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 21(140), 2020. arXiv:1910.10683.
