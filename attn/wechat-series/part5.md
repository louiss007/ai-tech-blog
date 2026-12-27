# 注意力机制详解（五）：FlashAttention、稀疏注意力与长上下文工具箱

> 不改变注意力公式，也能让长序列快很多
>
> 适合读者：关心训练速度、长上下文和推理成本的工程师

上一篇算清了长上下文的账：计算是 O(L² d)，KV Cache 随长度增长，Decode 受显存带宽限制。

这一篇讲三类优化：

- FlashAttention：从 IO 和显存访问角度优化精确注意力；
- 滑动窗口、稀疏、线性注意力：改变连接模式或计算形式；
- 长上下文组合拳：位置、缓存、检索和上下文组织一起上。

## 01 | 标准 Attention 慢在哪

很多人以为注意力慢只是因为 FLOPs 多。

但在 GPU 上，还有一笔更隐蔽的账：内存搬运。

标准实现大致是：

1. 计算 S = QK^T / sqrt(d_k)，把 L×L 矩阵写到 HBM；
2. 从 HBM 读 S，做 softmax，写回 P；
3. 从 HBM 读 P 和 V，计算 PV；
4. 反向传播还要读写中间结果。

HBM 容量大但慢，SRAM 容量小但快。

L×L 矩阵反复在 HBM 和 SRAM 之间搬运，长序列时 IO 成本非常高。显式存储注意力矩阵也很占显存。

## 02 | FlashAttention 的核心：分块 + online softmax

FlashAttention 不改变注意力的数学定义，而是改变计算顺序和内存访问。

核心有三点。

第一，分块（tiling）。

把 Q 按行分块，把 K/V 按列分块。每次只把当前需要的块加载到 SRAM，计算局部分数、局部 softmax 和局部加权和。

第二，online softmax。

softmax 需要整行的最大值和指数和，但分块时一次只能看到一部分 Key。

FlashAttention 维护三个量：

```text
m：当前已见 Key 的最大分数
l：当前指数和
O：当前未归一化的输出累加器
```

来了新块后，先更新最大值 m，再把旧的 l 和 O 乘以一个缩放因子，重新对齐到新的最大值，然后累加新块的贡献。

遍历完所有块，最后输出 O / l。

这和一次性对整行做 softmax 在实数运算下等价。

第三，反向重计算。

FlashAttention 在反向传播时不保存完整的 L×L 注意力矩阵，而是保存 Q、K、V 和 softmax 统计量，需要时重新计算注意力块。

这是用额外计算换显存和 IO。

![FlashAttention 分块计算与 online softmax](images/fig10.png)

*图 1：不把完整 L×L 矩阵写回 HBM，只在 SRAM 中流式计算。*

## 03 | FlashAttention 的收益和边界

收益：

- 不显式存储 L×L 注意力矩阵，额外显存降到 O(L) 级别；
- 减少 HBM 读写，提高 GPU 利用率；
- 长序列 attention 的 forward 和 backward 都有加速；
- 训练和推理 prefill 阶段收益明显；
- 支持 dropout、causal mask、RoPE、ALiBi 等常见组合。

边界：

- 计算复杂度仍然是 O(L² d)；
- 依赖专用 CUDA/Triton kernel 和特定硬件；
- 复杂 mask、动态稀疏、非标准 head_dim 可能无法完全享受加速；
- Decode 阶段 Query 很短，更受 KV 读取限制，需要 PagedAttention、FlashDecoding、GQA 等配合；
- 数学等价，但浮点加法顺序不同，可能有细微数值差异。

一句话：FlashAttention 优化的是“怎么算、怎么搬”，不是“换一个注意力公式”。

## 04 | 滑动窗口、稀疏与线性注意力

如果连 O(L²) 的计算量都想降下来，就需要改变连接模式或计算形式。

| 方法 | 核心做法 | 代价与适用场景 |
|---|---|---|
| Sliding Window | 每个 token 只看最近 w 个位置 | 单层可见范围受限；适合局部依赖和流式文本 |
| Sparse Attention | 局部窗口 + 全局 token 或块稀疏 | 模式设计复杂；适合长文档和结构化序列 |
| Linear Attention | 用特征映射和结合律避免显式 L×L | 通常不是 softmax 精确等价；质量和稳定性需验证 |

滑动窗口注意力的计算是 O(L w d)。多层堆叠后，感受野可以通过中间 token 间接扩大，但不是直接看到所有位置。

稀疏注意力常见模式包括局部窗口加全局 token、随机连接、块稀疏等。它可能在长序列上更省，但稀疏模式不一定适合所有任务，动态稀疏在 GPU 上也不一定快。

线性注意力的思路是用特征映射 phi 替代指数核：

```text
exp(q^T k) ≈ phi(q)^T phi(k)
```

于是可以先计算状态：

```text
S = sum_j phi(k_j) v_j^T
```

再对每个 Query 计算：

```text
o_i ∝ phi(q_i)^T S
```

复杂度从 O(L² d) 变成与 L 线性相关，但通常是近似或替代形式，不是标准 softmax attention 的精确等价。实际选型要同时看理论复杂度、kernel 效率和任务质量。

## 05 | 长上下文优化组合拳

长上下文不是单一技术能解决的。

![长上下文注意力工具箱](images/fig11.png)

*图 2：位置、计算、缓存和上下文组织要一起优化。*

常见手段包括：

- RoPE scaling：用位置插值、NTK-aware 缩放、YaRN 等扩展位置范围，通常需要长上下文训练或微调；
- Sliding Window：降低单层计算和缓存，配合少量全局层或全局 token；
- Attention Sink：保留开头少量 sink token 和最近窗口，稳定流式生成；
- Landmark / Global Token：设置全局 token，保留远程信息通路；
- Retrieval / RAG：先检索相关片段再放进上下文，降低长度、提高信息密度；
- Context Compression：摘要、token 压缩、软提示、KV 压缩，用信息损失换成本；
- Prefix Cache：复用共享前缀的 KV，降低重复 prefill 和首 token 延迟。

没有银弹。

位置编码解决“能不能表示长位置”，FlashAttention 解决“怎么高效算”，GQA 解决“KV 缓存太大”，检索和压缩解决“上下文里到底该放什么”。

## 06 | 本篇小结

- FlashAttention 用分块、online softmax 和重计算减少显存和 HBM 访问，数学上仍是标准注意力。
- 它没有改变 O(L² d) 的计算复杂度，但显著降低了实际 IO 开销。
- 滑动窗口、稀疏和线性注意力通过改变连接模式或计算形式降低复杂度，但有信息损失或质量权衡。
- 长上下文需要位置编码、注意力 kernel、KV Cache、检索和上下文压缩协同优化。

下一篇是收尾：代码实现、工程避坑、常见误区和未来趋势。

*下一篇：注意力机制详解（六）·代码、工程避坑、误区与未来*

## 参考文献

1. Child, R., et al. Generating Long Sequences with Sparse Transformers. arXiv:1904.10509, 2019.
2. Beltagy, I., Peters, M. E., & Cohan, A. Longformer: The Long-Document Transformer. arXiv:2004.05150, 2020.
3. Katharopoulos, A., et al. Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention. ICML 2020. arXiv:2006.16236.
4. Zaheer, M., et al. Big Bird: Transformers for Longer Sequences. NeurIPS 2020. arXiv:2007.14062.
5. Dao, T., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS 2022. arXiv:2205.14135.
6. Dao, T. FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning. ICLR 2024. arXiv:2307.08691.
7. Shah, J., et al. FlashAttention-3: Fast and Accurate Attention with Asynchrony and Low-precision. NeurIPS 2024. arXiv:2407.08608.
8. Chen, S., et al. Extending Context Window of Large Language Models via Positional Interpolation. arXiv:2306.15595, 2023.
9. Peng, B., et al. YaRN: Efficient Context Window Extension of Large Language Models. ICLR 2024. arXiv:2309.00071.
10. Xiao, G., et al. Efficient Streaming Language Models with Attention Sinks. ICLR 2024. arXiv:2309.17453.
11. Jiang, A. Q., et al. Mistral 7B. arXiv:2310.06825, 2023.
