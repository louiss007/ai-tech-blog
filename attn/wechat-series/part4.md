# 注意力机制详解（四）：长上下文为什么贵，KV Cache 怎么省

> 平方复杂度、Prefill 与 Decode、KV Cache、MQA 和 GQA
>
> 适合读者：做大模型推理、部署或性能优化的工程师

注意力有一个绕不开的问题：序列长度 L 变大时，它不是一个“稍微慢一点”的操作，而是会按平方增长。

这一篇算三笔账：计算、显存和带宽。

然后再看推理阶段最核心的优化：KV Cache，以及 MHA、MQA、GQA 的取舍。

## 01 | 平方复杂度：L 翻倍，计算翻 4 倍

标准 Self-Attention 的主要计算是：

```text
Q K^T:      [L, d] x [d, L] -> [L, L]
softmax:    [L, L]
weights V:  [L, L] x [L, d] -> [L, d]
```

时间复杂度是：

```text
O(L^2 * d)
```

加上多头就是 O(L^2 * d_model)。

空间上，朴素实现要显式保存 L×L 的 scores 和 weights。多头、多层、大 batch 再乘上去，显存会非常快爆炸。

长度从 4K 增加到 128K，长度变 32 倍，注意力矩阵元素数量变 32² = 1024 倍。

![长度增长带来的平方级压力](images/fig07.png)

*图 1：长度 ×32，注意力矩阵元素数量 ×1024。*

## 02 | Prefill 和 Decode，瓶颈不一样

推理分为两个阶段。

Prefill 阶段一次处理整个 prompt。所有 token 的 Q/K/V 可以并行计算，通常是 compute-bound。

Decode 阶段每次只生成一个新 token。计算量小，但每一步都要读取全部历史 K/V，通常是 memory-bound。

| 阶段 | 主要任务 | 典型瓶颈 |
|---|---|---|
| Prefill | 并行处理 prompt | 计算和显存 |
| Decode | 逐 token 生成 | 显存带宽和 KV Cache 容量 |

所以“注意力慢”要分开看：长 prompt 的 prefill 怕平方计算，长生成的 decode 怕 KV 读取。

## 03 | KV Cache：历史 K/V 只算一次

自回归生成时，历史 token 的 Key 和 Value 不会变。

如果每一步都重新计算整个前缀的 K/V，会产生大量重复工作。

KV Cache 的做法是：

- Prefill 阶段计算所有 prompt token 的 K/V，执行注意力，并把每一层的 K、V 存下来；
- Decode 阶段只计算新 token 的 q、k、v，把新的 k/v 追加到缓存，然后用新 q 读取所有历史 K/V；
- 历史 K/V 不再重复投影，只做读取和注意力计算。

![KV Cache 的 Prefill 与 Decode 流程](images/fig08.png)

*图 2：Prefill 写缓存，Decode 只算新 token 并追加。*

注意：缓存的是 K 和 V，不是 Q。因为历史 token 的 Q 只用于当时那一次查询，不会在后续步骤复用。

KV Cache 不改变注意力公式，也不改变模型输出（忽略浮点误差）。它是用显存换时间。

## 04 | KV Cache 的形状和显存

常见形状：

```text
K Cache: [B, num_layers, num_kv_heads,
          seq_len, head_dim]
V Cache: [B, num_layers, num_kv_heads,
          seq_len, head_dim]
```

显存公式：

```text
KV Memory ≈ B * L * num_layers
          * num_kv_heads * head_dim
          * 2 * bytes_per_element
```

其中 2 表示 K 和 V 两份，bytes_per_element 是精度：FP16/BF16 为 2 字节，INT8 为 1 字节。

举一个 70B 级模型的例子：

```text
num_layers     = 80
num_kv_heads   = 8（GQA）
head_dim       = 128
seq_len        = 32768
batch_size     = 1
precision      = FP16（2 字节）
```

每个 token 每层：

```text
8 * 128 * 2 * 2 bytes = 4 KiB
```

80 层：

```text
80 * 4 KiB = 320 KiB / token
```

32768 个 token：

```text
32768 * 320 KiB = 10 GiB
```

这还只是 batch=1。batch=16 时大约是 160 GiB。

如果换成 MHA，KV 头数是 64，KV Cache 会是 GQA 的 8 倍，单序列 32K 就要 80 GiB。

这就是 MQA/GQA 对大模型推理如此重要的原因。

## 05 | MHA、MQA、GQA

区别只在 Key/Value 头怎么共享，Query 头数量不变。

| 变体 | 结构 | 取舍 |
|---|---|---|
| MHA | 每个 Query 头都有独立 K/V 头 | 质量基准，KV Cache 最大 |
| MQA | 所有 Query 头共享 1 组 K/V | 缓存最小、decode 最快，质量可能下降 |
| GQA | Query 头分组，每组共享 1 组 K/V | 质量和速度折中，现代 LLM 常用 |

![MHA、MQA、GQA 的 KV 头共享方式](images/fig09.png)

*图 3：KV Cache 大小由 KV 头数决定，而不是 Query 头数量。*

GQA 中，如果 h 个 Query 头分成 g 组，KV Cache 是 MHA 的 g/h。

例如 LLaMA 2 70B 使用 64 个 Query 头、8 个 KV 头，KV Cache 缩小为 MHA 的 1/8。

LLaMA 3 8B、Mistral 7B 等也使用 8 个 KV 头。具体配置要看模型的 config。

实现时要注意 Q 头与 KV 组的对齐。常见做法是把 KV 头沿 head 维重复，或者把 Q reshape 成 [B, g, h/g, L, D]，利用广播和专用 kernel 处理 GQA。

## 06 | KV Cache 的优化清单

除了 MQA/GQA，还有这些常见优化：

- KV 量化：把缓存从 FP16 降到 INT8/FP8，减少显存和带宽，但要注意量化误差；
- PagedAttention：把 KV 分成固定大小的块，按需分配，减少碎片，支持前缀共享；
- Prefix Cache：复用相同系统提示词或长文档前缀的 KV，降低重复 prefill；
- Sliding Window Cache：只保留最近窗口的 KV，显存降为 O(w)；
- CPU/GPU 分层：把不活跃的 KV 放到 CPU 内存，用传输延迟换容量；
- Cache 淘汰与压缩：丢弃或合并不重要的历史 KV，属于近似方法，要评估任务质量。

一个容易被误解的点：KV Cache 本身不会降低答案质量。

如果开启缓存后效果变差，优先检查位置索引、缓存写入位置、量化、淘汰策略和 mask 实现，而不是归因于“缓存有损”。

## 07 | 本篇小结

- 标准注意力的计算复杂度是 O(L² d)，朴素实现的空间也是 O(L²)。
- Prefill 偏计算，Decode 偏显存带宽。
- KV Cache 缓存历史 K 和 V，用显存换时间，本身无损。
- KV Cache 大小与 KV 头数成正比，MQA/GQA 通过共享 KV 头显著压缩缓存。
- 长上下文推理要同时优化计算、缓存容量、显存带宽和调度。

下一篇讲 FlashAttention：为什么它不改变注意力公式，却能让长序列快很多。

*下一篇：注意力机制详解（五）·FlashAttention、稀疏注意力与长上下文工具箱*

## 参考文献

1. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
2. Shazeer, N. Fast Transformer Decoding: One Write-Head is All You Need. arXiv:1911.02150, 2019.
3. Pope, R., et al. Efficiently Scaling Transformer Inference. MLSys 2023. arXiv:2211.05102.
4. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023. arXiv:2305.13245.
5. Kwon, W., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023. arXiv:2309.06180.
6. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
7. Xiao, G., et al. Efficient Streaming Language Models with Attention Sinks. ICLR 2024. arXiv:2309.17453.
