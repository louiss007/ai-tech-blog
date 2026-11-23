# 模型推理与推理加速（二）：一次大模型推理，到底发生了什么？

> 从 Token 到第一个字，再到最后一个字
>
> 适合读者：想系统理解 LLM 推理流程的工程师

用户点下发送，到屏幕上出现第一个字，中间发生了什么？

再往后，为什么有时候字出得很快，有时候像挤牙膏？

这一篇按时间顺序拆开一次推理：Tokenization、Embedding、Transformer Block、Logits、采样，以及最容易被误解的自回归生成。

最后讲清 Prefill 和 Decode 的区别，以及五个必须分开看的延迟指标。

## 01 | Tokenization：文本先变成数字

模型不直接读文字，而是读 Token ID。

Tokenization 用 BPE、WordPiece 或 SentencePiece，把文本切成子词单元，再映射成整数 ID。

几个工程上必须知道的点：

- Token 不等于字，也不等于词。英文大约 4 个字符 1 个 Token；中文在不同 tokenizer 下，可能 1 到 2 个汉字 1 个 Token；代码和 JSON 符号密集，Token 往往更多。
- 词表大小影响输出层成本。现代模型词表从 32K 扩到 128K、151K 甚至 200K，输出层参数和计算随之翻倍。
- Tokenizer 本身有开销。正则分词、特殊 Token 处理、超长文本分块，在高 QPS 下会占用可观的 CPU 时间。
- Tokenizer 版本必须和模型绑定。换 tokenizer 等于换输入分布，轻则效果下降，重则输出乱码。

Token 数是计费和容量的基本单位。

成本模型、上下文管理、限流策略，都应该以 Token 为单位，而不是“请求数”。

## 02 | Embedding 与位置编码

Token ID 经过 Embedding 矩阵查表，变成 hidden 维向量。

然后叠加位置信息。现在主流是 RoPE，旋转位置编码：把位置编码成对 Query 和 Key 的旋转，使注意力分数天然携带相对位置。

位置编码对推理的影响主要在长上下文。

RoPE 的基频、缩放策略、最大训练长度，决定了模型超出训练长度后还能不能保持效果。推理框架要支持对应的 rope scaling 配置，否则长上下文会出现质量断崖。

## 03 | Transformer Block：真正干活的地方

一个 Decoder Block 有四类组件。

**Self-Attention。** 输入经过三个线性投影得到 Q、K、V：

```text
Q = X Wq,  K = X Wk,  V = X Wv
Attn = softmax(Q K^T / sqrt(d) + mask) V
```

`Q K^T` 计算每个 Token 和历史 Token 的相关性，复杂度是 O(N²d)。因果掩码保证每个位置只能看到自己和之前的位置。

**多头结构。** MHA 每个头有独立 K/V，表达强但 KV Cache 大；MQA 所有头共享一组 K/V，KV 缩到 1/头数；GQA 分组共享，是两者的折中，已成为主流；MLA 用低秩压缩，把 KV 压到隐向量。

这些结构的直接收益，都是降低 KV Cache 的显存和 Decode 带宽。

**FFN。** 两层线性变换加激活，现代模型多用 SwiGLU。FFN 参数量约占模型总参数的 2/3，是 Prefill 的主要计算来源。

**归一化与残差。** RMSNorm 比 LayerNorm 更省；残差保证深层网络稳定。推理时通常把归一化、残差和相邻算子融合，减少显存往返。

一个 Block 可以简写为：

```text
x = x + Attention(RMSNorm(x))
x = x + FFN(RMSNorm(x))
```

![一次推理的流水线](images/fig03-inference-pipeline.png)

*图 3：一次推理的流水线；每生成一个 Token，都要再跑一次循环。*

## 04 | Logits 与采样

最后一层隐状态经过 lm_head 投影到词表维度，得到每个 Token 的分数：

```text
logits = h_last · W_lm
```

这里有一个容易被忽略的成本：输出层参数量。

以 hidden=8192、vocab=128K 为例，lm_head 约 10 亿参数，FP16 下约 2GB。对 7B 模型来说，这是 14% 的额外显存。而且 Decode 每一步都要算一遍，词表越大，固定成本越高。

拿到 logits 后，才进入采样。常见策略：

| 策略 | 适合 | 代价 |
| --- | --- | --- |
| Greedy | 抽取、分类、代码补全 | 容易重复，缺乏多样性 |
| Temperature | 通用对话 | 温度过高会胡言乱语 |
| Top-k | 创意生成 | k 固定，不适应分布 |
| Top-p | 通用对话、写作 | 计算略复杂 |
| Beam Search | 翻译、结构化生成 | 计算成倍增加 |
| 约束解码 | 工具调用、JSON | 实现复杂，可能降质 |

生产环境最常用的是 temperature + top-p + 重复惩罚 + stop token。

Agent 和工具调用还会叠加 JSON Schema 约束解码，保证输出能被程序解析。

## 05 | 自回归：100 个 Token 为什么要算 100 次

这是 LLM 推理最重要的结构特征。

生成过程是自回归的：每次只生成一个 Token，把它追加到输入末尾，再预测下一个。

```text
输入: 今天 天气 真
第1步: 模型(今天 天气 真) -> 好
第2步: 模型(今天 天气 真 好) -> ，
第3步: 模型(今天 天气 真 好 ，) -> 适合
```

为什么不能一次算出 100 个 Token？

因为第 t 个 Token 依赖第 t-1 个 Token，而第 t-1 个 Token 是模型自己采样出来的。在它确定之前，第 t 步的输入不完整。

采样是随机的、离散的，无法对“尚未生成的 Token”做并行前向。

这和 Prefill 形成鲜明对比：Prefill 的输入是完整 Prompt，所有位置已知，因果掩码允许每个位置并行计算。

由此得到两个复杂度结论（P 为参数量，T 为长度）：

- Prefill 计算量约为 `2PT`，注意力部分额外约 `4LT²d`；
- Decode 每步约为 `2P`，总计算量约为 `2P × 输出长度`。

输出长度对成本和延迟的影响是线性的，而且无法通过并行消除。

## 06 | Prefill 与 Decode：两种完全不同的负载

**Prefill** 处理完整输入，一次性计算所有输入 Token 的隐状态，生成 KV Cache。

它高度并行、计算密集，长上下文时注意力成本按平方增长。它决定 TTFT。

**Decode** 每次生成一个新 Token，复用历史 KV Cache，不重复计算历史。

它并行度极低、显存带宽密集。单请求单步只有一个 Token 的有效计算，GPU 大量算力闲置。它决定 TPOT。

| 维度 | Prefill | Decode |
| --- | --- | --- |
| 输入规模 | 整个 Prompt | 1 个新 Token + 历史 KV |
| 并行度 | 高 | 低，时间上串行 |
| 瓶颈 | GPU 算力 | HBM 带宽、KV 容量 |
| 优化 | FlashAttention、FP8 | 量化、GQA、批处理 |
| 对应指标 | TTFT | TPOT、ITL |

Decode 为什么是带宽瓶颈？

FP16、batch=1 时，每生成一个 Token 要读全部权重 `2P` 字节，只算 `2P` FLOPs，算术强度约 1 FLOP/byte。

H100 的 BF16 算力约 989 TFLOPS，HBM 带宽约 3.35TB/s，机器平衡点约 295 FLOP/byte。

也就是说，单请求 Decode 的算术强度只有平衡点的 1/300，99% 以上的算力在闲置。

提高算术强度主要靠增大 batch：权重读一次，服务 B 个 Token。这就是连续批处理重要的原因。

但 batch 受 KV Cache 容量限制，还会增加单步时间，影响 TPOT。

![Prefill 与 Decode](images/fig04-prefill-decode.png)

*图 4：Prefill 高度并行、计算密集；Decode 逐 Token 串行、带宽密集。*

## 07 | 五个必须分清的延迟指标

**TTFT，首 Token 延迟。** 从请求发出到第一个 Token 返回。包含网络、排队、鉴权、Tokenization、Prefill。

**TPOT，每输出 Token 时间。** 近似为 `(端到端时间 - TTFT) / (输出长度 - 1)`。它决定输出速度。

**ITL，相邻 Token 间隔。** TPOT 是平均值，ITL 是瞬时值。ITL 抖动会让用户感觉“一顿一顿”。

**E2E，端到端延迟。** 近似为 `TTFT + (输出长度 - 1) × TPOT`，再加上后处理和网络。

**Throughput，吞吐。** 分请求吞吐和 Token 吞吐。最常用的是每秒输出 Token 数。

还有一个更实用的指标：**Goodput**，满足 SLO 的有效吞吐。

一个吞吐很高但大量请求超时的系统，有效产出可能很低。

换算关系是：系统输出吞吐约等于并发请求数乘以单请求输出速度。

但并发受 KV Cache 限制，单请求速度受带宽限制，两者不能同时无限增长。

## 08 | 小结

一次推理，前半段是 Prefill：并行、计算密集、决定首字什么时候出现。

后半段是 Decode：串行、带宽密集、决定字出得有多快。

把这两段混在一起谈“推理慢”，优化一定会跑偏。

下一篇讲 KV Cache：它为什么是大模型推理的显存黑洞，一个公式怎么算清容量，以及为什么长上下文服务最难做。

*下一篇：KV Cache，大模型推理的显存黑洞*

## 参考文献

1. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017.
2. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
3. Shazeer, N. Fast Transformer Decoding: One Write-Head is All You Need. arXiv:1911.02150, 2019.
4. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023.
5. Holtzman, A., et al. The Curious Case of Neural Text Degeneration. ICLR 2020.
6. Pope, R., et al. Efficiently Scaling Transformer Inference. MLSys 2023.
7. Dao, T., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS 2022.
