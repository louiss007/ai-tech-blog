# 模型推理与推理加速（三）：KV Cache，大模型推理的显存黑洞

> 权重装得下，不代表服务跑得起来
>
> 适合读者：做容量规划、长上下文服务和推理优化的同学

一个 70B 模型，FP16 权重约 140GB。

8 张 80GB 的 H100，权重按张量并行切开，每卡只放 17.5GB，看起来余量很大。

但上线 32 并发、8K 上下文后，服务 OOM 了。

吃掉显存的不是权重，是 KV Cache。

这一篇讲清楚：KV Cache 为什么存在，一个公式怎么算容量，它带来哪些瓶颈，以及有哪些优化手段。

## 01 | 为什么需要 KV Cache

自回归注意力里，第 t 个 Token 要和所有历史 Token 的 Key、Value 做计算。

如果没有缓存，每生成一个新 Token，都要把整个历史序列重新前向一遍，重新算所有层的 K/V。

- 无 KV Cache：生成第 t 个 Token 要处理 t 个 Token，总计算量约 O(N²P)。
- 有 KV Cache：历史 K/V 存在显存里，每步只算新 Token 的 K/V，总计算量约 O(NP + N²d)。

对长输出，这是数量级的差异。

更直观地说：**KV Cache 把“重复计算历史”变成了“重复读取历史”**，用显存换计算。

注意，只缓存 Key 和 Value，不缓存 Query。

因为 Query 只用于当前步，历史 Query 不会再次参与计算。

## 02 | 一个公式算清显存

KV Cache 的大小由六个因素决定：

- batch size：同时驻留的序列数；
- seq len：每个请求的当前长度；
- num layers：Transformer 层数；
- kv heads：K/V 头数，GQA/MQA 下小于注意力头数；
- head dim：每个头的维度；
- bytes：精度，FP16 是 2 字节。

概念公式：

```text
KV ≈ batch × seq × layers
     × kv_heads × head_dim
     × 2 × bytes
```

最后的 2，表示 Key 和 Value 各一份。

这个公式说明：KV Cache 随 batch 和序列长度线性增长，没有任何“摊薄”效应。

## 03 | 70B 模型算例

以 Llama-3-70B 级别模型为例：80 层、64 个注意力头、8 个 KV 头、head_dim=128、FP16。

先算每 Token 每层：

```text
2 × 8 × 128 × 2 = 4096 字节 = 4KB
```

再算每 Token 全部层：

```text
4KB × 80 = 320KB
```

然后：

- 8K 上下文单请求：320KB × 8192 ≈ 2.6GB；
- 32 并发、8K 上下文：2.6GB × 32 ≈ 84GB。

而权重只有 140GB。

在 32 并发、8K 上下文的场景下，KV Cache 已经接近权重的一半。如果上下文到 32K，KV 会超过权重。

如果这个模型用 MHA，也就是 64 个 KV 头而不是 8 个，KV 再大 8 倍：单请求 8K 就要 21GB，32 并发根本不可能。

这个算例解释了三件事：

1. 为什么 GQA、MQA、MLA 成为标配；
2. 为什么长上下文服务的并发上不去；
3. 为什么 PagedAttention 重要。

反过来，也可以从显存反推并发上限：

```text
最大并发 ≈ 可用 KV 显存 / 单请求 KV
```

可用 KV 显存等于总显存减去权重、激活、工作区和余量。

8 卡 H100 共 640GB，权重 140GB，留 20% 余量后约 370GB 可用于 KV。按 8K 单请求 2.6GB 算，理论上限约 140 并发。

但实际还要给长请求、碎片和流量波动留空间，通常按七到八成估算。

![KV Cache 的增长](images/fig05-kv-growth.png)

*图 5：70B 模型下，32K 上下文时 KV Cache 已是权重的两倍多。*

## 04 | KV Cache 带来的四个瓶颈

**显存容量。** KV 是动态增长的，服务必须为最坏情况留空间，否则长请求一来就 OOM。结果是最大并发被压缩，GPU 利用率上不去。

**长上下文压力。** 上下文从 8K 到 128K，KV 线性增长 16 倍。长上下文服务的容量规划必须以 KV 为核心，而不是权重。

**碎片。** 按最大长度预分配会浪费，按实际长度频繁分配会产生外部碎片。请求长度越不一致，浪费越严重。

**多轮对话管理。** 历史轮次的 KV 可以复用，但要识别公共前缀、处理截断、管理生命周期。没有前缀缓存，每轮都要重新 Prefill 整个历史。

多轮对话是 Prefix Cache 收益最大的场景。

假设系统提示 800 Token、历史 2000 Token，每轮都重新 Prefill，输入成本会随轮次累积。命中前缀后，只需计算新增的用户问题和输出，TTFT 和 Prefill 算力都会明显下降。

代价是要维护前缀哈希、引用计数和淘汰策略。

## 05 | 六类优化手段

| 方法 | 收益 | 代价 |
| --- | --- | --- |
| MQA / GQA / MLA | KV 降数倍 | 质量或实现复杂度 |
| KV 量化 | 显存和带宽降 2 到 4 倍 | 精度风险，需校准 |
| PagedAttention | 碎片接近零 | 需要引擎支持 |
| Prefix Cache | 复用公共前缀，降 TTFT | 命中率依赖流量 |
| 滑窗 / 淘汰 | KV 上限可控 | 丢失远距离信息 |
| CPU/GPU 分层 | 扩展有效容量 | 传输延迟和调度复杂 |

几点工程经验。

**Prefix Cache 的收益取决于命中率。** 系统提示、工具定义、RAG 模板这类固定前缀，命中率可以很高；用户自由输入的前缀，命中率很低。

**KV 量化要用业务评测验证。** 困惑度变化很小，不代表长上下文检索、工具调用格式、拒答行为没有退化。

**滑窗和淘汰是有损的。** 它们适合“最近上下文更重要”的场景，不适合需要精确回忆远处信息的任务。

**分层缓存要算传输账。** 把 KV 换到 CPU 再换回来，PCIe 带宽可能成为新瓶颈，只有复用率足够高才划算。

![KV Cache 的四类优化](images/fig06-kv-optimizations.png)

*图 6：KV Cache 优化的四个方向，先判断瓶颈再选手段。*

## 06 | 三个常见误判

**误判一：只按权重选卡。**

看到 70B FP16 是 140GB，就认为两张 80GB 卡够了。实际还要加 KV、激活、工作区和余量，32 并发 8K 上下文下，两张卡远远不够。

**误判二：以为 KV 是小头。**

短上下文、低并发时确实如此；长上下文、高并发时，KV 会超过权重。容量规划必须按业务的最长上下文和峰值并发算。

**误判三：量化只量化权重。**

权重解决了显存的一部分，但长上下文场景下 KV 才是大头。权重 INT4 加 KV FP8，往往比只做权重量化更有效。

## 07 | 小结

KV Cache 是 LLM 推理性能和显存管理的核心。

它决定了最大并发、长上下文能力、batch 大小和单位成本。GQA、KV 量化、PagedAttention、Prefix Cache，都是围绕它展开的。

下一篇换个角度：把“推理慢”拆成五层瓶颈，并给出一张可以直接用于排查的症状对照表。

*下一篇：推理慢在哪？五层瓶颈与一张排查表*

## 参考文献

1. Shazeer, N. Fast Transformer Decoding: One Write-Head is All You Need. arXiv:1911.02150, 2019.
2. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023.
3. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
4. Kwon, W., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP 2023.
5. Hooper, C., et al. KVQuant: Towards 10 Million Context Length LLM Inference with KV Cache Quantization. NeurIPS 2024.
6. Zhang, Z., et al. H2O: Heavy-Hitter Oracle for Efficient Generative Inference of Large Language Models. NeurIPS 2023.
7. Xiao, G., et al. Efficient Streaming Language Models with Attention Sinks. ICLR 2024.
