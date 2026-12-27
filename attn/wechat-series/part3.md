# 注意力机制详解（三）：多头、位置编码与 Transformer 的三种注意力

> 为什么一个头不够？Self-Attention 又为什么天生不知道顺序？
>
> 适合读者：想理解 BERT、GPT、T5 注意力结构差异的工程师

上一篇讲完了单个注意力头。

这一篇回答三个常见问题：

- 为什么要多个头？
- 位置编码到底加在哪里？
- Encoder、Decoder、Cross-Attention 有什么不同？

## 01 | 为什么需要多头

序列里的关系不止一种。

有局部邻近关系，比如当前词关注前一个词；有句法关系，比如动词关注主语；有指代关系，比如代词关注先行词；还有长距离语义和特殊分隔符。

单个注意力头只有一组 Q/K/V 投影，只能在一种表示子空间里分配注意力，很难同时表达这些不同关系。

多头注意力的做法是：把表示空间拆成多个子空间，每个头独立算注意力，再拼接起来。

```text
head_i = Attention(
  Q W_i^Q, K W_i^K, V W_i^V
)
MultiHead = Concat(
  head_1, ..., head_h
) W_O
```

注意，多头不保证每个头都对应人类可命名的功能。实际模型的头往往是分布式、部分冗余和部分专业化的混合。

但多头确实增加了模型同时建模多种关系的能力。

![多头注意力：各头独立计算，再拼接融合](images/fig05.png)

*图 1：QKV 投影后拆成多个头，分别做注意力，最后拼接并经 W_O 融合。*

## 02 | 多头的形状变化

以 B=2，L=1024，d_model=512，h=8 为例，每个头 d_k=64。

```text
输入 X:        [2, 1024, 512]
QKV 合并投影:   [2, 1024, 1536]
拆成 Q/K/V:    各 [2, 1024, 512]
reshape 多头:  [2, 1024, 8, 64]
transpose:     [2, 8, 1024, 64]
scores:        [2, 8, 1024, 1024]
单头输出:      [2, 8, 1024, 64]
拼回:          [2, 1024, 512]
```

实现上有四个细节：

- QKV 通常合并成一次线性投影，提高矩阵乘法和 kernel 效率；
- 先 `view` 拆出 heads，再 `transpose(1, 2)` 把 head 放到 sequence 前面；
- 拼回时用 `transpose(1, 2).contiguous().view(...)`；
- 最后的 W_O 输出投影负责融合不同头，不能省略。

## 03 | 头数不是越多越好

在 d_model 固定时，头数 h 越多，单个头的维度 d_k 越小。

这会带来权衡：

- 头多可以关注更多关系模式；
- 但每个头维度变小，表达能力受限；
- 很多头可能冗余，训练后可以剪枝；
- MHA 下 KV Cache 随头数线性增长。

所以头数、head_dim、模型维度和硬件效率要一起考虑，不是简单的“越多越好”。

## 04 | 位置编码：Self-Attention 天生不知道顺序

Self-Attention 的计算只依赖 token 之间的内容匹配。

如果没有位置编码，它是置换等变的：把输入顺序打乱，输出也按同样方式打乱，每个 token 的表示不变。

模型无法区分“我喜欢你”和“你喜欢我”。

所以必须显式注入位置信息。

常见方案可以分成五代：

| 方案 | 核心做法 | 外推与代表模型 |
|---|---|---|
| Sinusoidal | 固定 sin/cos 函数加到 embedding | 理论可外推，实际有限；原始 Transformer |
| Learned Absolute | 每个位置学习一个 embedding | 受最大长度限制；BERT、GPT-2 |
| Relative Bias | 在 attention logits 上加相对距离偏置 | 长文本较友好；T5、DeBERTa |
| RoPE | 按位置旋转 Q/K，点积含相对距离 | 现代 LLM 主流；LLaMA、Qwen、Mistral |
| ALiBi | 在 logits 上加线性距离惩罚 | 外推友好；BLOOM、MPT |

### RoPE 的核心

RoPE 不加位置向量，而是把 Q 和 K 按位置旋转。

对每个二维子空间，选择频率 theta，位置 m 的旋转角度是 m * theta：

```text
x' = x cos(mθ) - y sin(mθ)
y' = x sin(mθ) + y cos(mθ)
```

旋转矩阵有一个性质：

```text
(R_m q)^T (R_n k) = q^T R_(n-m) k
```

所以点积只依赖相对位置 n-m。

RoPE 只旋转 Q/K，不旋转 V；不增加可学习参数；和标准点积注意力兼容。长上下文场景需要对 RoPE 做插值、NTK 缩放或 YaRN 等扩展。

![RoPE 通过旋转把位置信息注入 Q/K](images/fig06.png)

*图 2：位置 m 和 n 分别旋转后，点积中自然出现相对位置 n-m。*

### ALiBi 的核心

ALiBi 更简单：直接在注意力分数上加线性距离惩罚。

```text
score_ij = q_i · k_j / sqrt(d_k)
           - m * |i - j|
```

每个头有固定的斜率 m。它不修改 Q/K，不增加位置 embedding，对长度外推比较友好。

## 05 | Transformer 的三种注意力模式

同一个注意力公式，配上不同 mask 和输入来源，就得到三种常见模式。

| 模式 | 可见性 | 典型模型与用途 |
|---|---|---|
| Encoder Self-Attention | 双向，mask padding | BERT；分类、检索、标注 |
| Decoder Causal Self-Attention | 下三角，mask padding | GPT、LLaMA；自回归生成 |
| Encoder-Decoder Cross-Attention | Query 来自 Decoder，K/V 来自 Encoder | T5、BART；翻译、摘要 |

Encoder 的每个 token 可以看到所有非 padding token，适合理解任务。

Decoder 的每个 token 只能看当前位置及之前，训练时可以并行计算所有位置的损失，推理时逐个生成。

Cross-Attention 让 Decoder 在生成每个 token 时查询 Encoder 的输出。它在结构上把源序列和目标序列解耦，源序列可以双向编码，目标序列保持自回归。

现代 decoder-only 的 RAG 系统通常把检索文档直接拼进上下文，用 causal self-attention 关注文档，不一定有独立的 cross-attention 模块。两者信息流类似，但实现结构不同。

### Prefix-LM

还有一种常见的混合模式：prefix 部分双向，生成部分因果。

前缀 token 之间可以互相看见，但生成 token 不能看未来的生成内容。

它适合“先完整理解条件，再续写”的任务，例如条件生成和统一预训练框架。

## 06 | 本篇小结

- 多头让模型在多个子空间并行建模不同关系，输出投影负责融合。
- Self-Attention 本身不知道顺序，必须靠位置编码注入位置信息。
- RoPE 通过旋转 Q/K 让点积包含相对位置，是现代 LLM 的主流方案。
- Encoder 双向、Decoder 因果、Cross-Attention 跨序列查询，三者都只是同一个注意力公式的不同 mask 和输入组合。

下一篇讲长上下文为什么贵，以及 KV Cache、MQA 和 GQA 如何优化推理。

*下一篇：注意力机制详解（四）·长上下文为什么贵，KV Cache 怎么省*

## 参考文献

1. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
2. Shaw, P., Uszkoreit, J., & Vaswani, A. Self-Attention with Relative Position Representations. NAACL 2018. arXiv:1803.02155.
3. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
4. Dong, L., et al. Unified Language Model Pre-training for Natural Language Understanding and Generation. NeurIPS 2019. arXiv:1905.03197.
5. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 21(140), 2020. arXiv:1910.10683.
6. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
7. Press, O., et al. Train Short, Test Long: Attention with Linear Biases Enables Input Length Extrapolation. ICLR 2022. arXiv:2108.12409.
8. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI Technical Report, 2019.
