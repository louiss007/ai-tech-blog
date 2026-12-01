# RAG 检索（二）：混合检索、学习型稀疏与多向量

> 单一召回路线不够时，怎么把召回做厚，又不把延迟做爆
>
> 适合读者：已经上线基础 RAG、正在优化召回质量的工程师

上一篇的结论是：稀疏和稠密的盲区几乎不重叠。

这一篇讲三件事：怎么融合、怎么升级表示、怎么控制索引成本。

## 01 | 为什么“两路都跑”还不够

最直觉的混合检索是：

```text
BM25 取 top 50
向量取 top 50
合并，取前 10
```

这个做法经常比单路差，原因是分数不可比。

BM25 的分数可能是 18.6，余弦相似度是 0.72。直接相加，向量那一路几乎不起作用。

举个例子：BM25 返回 d1=18.6、d2=12.1，向量返回 d3=0.72、d1=0.68。

直接相加，d1 的 19.28 远大于 d3 的 0.72，向量那一路等于没参与。

两种常见解法：

| 方法 | 做法 | 风险 |
|---|---|---|
| 分数归一化 | 缩放到同一区间再加权 | 受极值影响 |
| 排名融合 | 只看名次，不看分数 | 丢失分数信息 |

分数归一化也有坑。min-max 会被极值拉偏，z-score 需要稳定统计量。

不同查询的分数分布不一样，固定权重很容易过拟合。

生产上更稳的是排名融合，也就是 RRF。

## 02 | 混合检索与 RRF

RRF 的公式很简单：

```text
RRF(d) = Σ 1 / (k + rank_i(d))
```

`rank_i(d)` 是文档在第 i 路结果里的名次，`k` 常取 60。

`k` 的作用是压低头部差距。k 越大，排名靠前的优势越小，融合越平滑；k 越小，头部效应越强。

60 是经验值，不是唯一解。

看一个例子：

```text
BM25 排名：d1, d2, d3
向量排名：d3, d1, d4

d1 = 1/61 + 1/62 ≈ 0.0325
d2 = 1/62        ≈ 0.0161
d3 = 1/63 + 1/61 ≈ 0.0323
d4 = 1/63        ≈ 0.0159
```

`d1` 和 `d3` 都出现在两路结果里，得分最高；只出现一次的 `d2`、`d4` 排在后面。

RRF 有三个好处：

- 不需要分数归一化；
- 对不同分数量纲鲁棒；
- 实现简单，效果稳定。

也有两个局限：

- 完全忽略分数大小；
- 如果某一路质量很差，会拉低整体。

如果真的要用分数加权，至少先做归一化：

```text
score = α · norm(bm25)
      + (1-α) · norm(dense)
```

`α` 要在评估集上调，不要凭感觉。没有标注数据时，RRF 是更稳的默认。

也可以给路线加权重：

```text
RRF(d) = Σ w_i / (k + rank_i(d))
```

`w_i` 用评估集调，通常保持在 0.5–2 之间，避免一路独大。

所以路线不是越多越好。先保证每一路都“值得被融合”。

![混合检索与 RRF 融合](images/fig04-hybrid-fusion.png)

*图 1：多路召回，按名次融合，而不是按分数相加。*

## 03 | 学习型稀疏：SPLADE

传统 BM25 的权重来自统计，SPLADE 的权重来自模型。

它的核心思路是：

1. 用 BERT 给词表里的每个词打分；
2. 通过 ReLU 和 log 饱和，得到稀疏权重；
3. 查询侧也做扩展，比如把“停机”扩展到“shutdown”。

简化表示：

```text
w_t = log(1 + ReLU(MLM(t, text)))
score = Σ w_t(query) · w_t(doc)
```

和 BM25 相比：

| 维度 | BM25 | SPLADE |
|---|---|---|
| 权重来源 | 统计 | 模型学习 |
| 查询扩展 | 无 | 有 |
| 同义匹配 | 弱 | 强 |
| 索引大小 | 小 | 大几倍 |

SPLADE 的价值是：**用倒排索引拿到接近稠密检索的语义能力。**

它不需要 GPU 做在线检索，更新和过滤也方便。

SPLADE 通常用蒸馏训练：先用 cross-encoder 给查询-文档对打分，再让稀疏模型拟合。这样既保留倒排效率，又学到语义。

代价是索引膨胀。每个文档可能激活几百个词项，倒排表比 BM25 大好几倍。

举个量级：BM25 每个文档可能只有几十个词项，SPLADE 可能激活几百个。

倒排表大几倍，内存和重建成本都会上升。

所以 SPLADE 适合“语义要求高、文档量可控”的场景。

落地时不必一上来就自己训练，可以先用 BGE-M3 的 sparse 输出或现成模型做基线。

BGE-M3 更进一步：一次编码同时输出 dense、sparse 和 multi-vector 三种表示。

工程上可以用一套模型服务，同时喂给三种索引。

三种输出可以分别建索引：dense 走向量库，sparse 走倒排，multi-vector 走向量加 late interaction。

查询时三路融合，通常比单路稳。

## 04 | 多向量：ColBERT 的 late interaction

双塔把整个文档压成一个向量，文档越长，信息损失越大。

ColBERT 保留 token 级向量，用 late interaction 打分：

```text
score(q, d) = Σ max (E_q[i] · E_d[j])
```

对查询的每个 token，找到文档中最相似的 token，取最大相似度，再求和。

这比双塔保留了更多细节，又比 cross-encoder 便宜，因为文档 token 向量可以离线算好。

代价是存储：

| 方法 | 每个块的向量数 |
|---|---|
| 双塔 | 1 |
| ColBERT | 等于 token 数 |

一个 256 token 的块，存储是双塔的 256 倍。

算一笔账：ColBERT 的 token 向量通常是 128 维。一个 256 token 的块约 64KB（float16），100 万块就是 64GB。

这就是为什么残差压缩很关键。

ColBERTv2 做了两件事：残差压缩和去噪训练。

PLAID 引擎再用倒排索引先粗筛候选，只对少量候选算 MaxSim，让 late interaction 变得可用。

在线计算量可以估一下：查询 3 个 token、文档 6 个 token，就要算 18 次点积。文档越长，延迟越高。

三种方法的成本对比：

| 方法 | 存储 | 延迟 |
|---|---|---|
| 双塔 | 1× | 低 |
| ColBERT | 10–100× | 中 |
| cross-encoder | 不建索引 | 高 |

它适合“精度要求高、能接受更高存储和延迟”的场景。

对普通企业知识库，混合检索加 cross-encoder 重排通常更划算。

一句话：**多向量是用存储换精度。**

除了 token 级多向量，还有几种多表示思路：

| 方式 | 做法 |
|---|---|
| 多字段 | 标题、正文分别编码 |
| 多视角 | 摘要、问题、关键词 |
| 多粒度 | 句、段、节分别索引 |

共同点是：不要指望一个向量表达所有信息。

![ColBERT 的 late interaction](images/fig05-late-interaction.png)

*图 2：查询 token 与文档 token 逐对匹配，再取最大。*

## 05 | ANN 索引：HNSW 与 IVF

向量多了，精确检索算不起。

100 万条 768 维向量，一次全量比较约 7.7 亿次乘加，在线不可接受。

所以要用 ANN：用少量召回率换几个数量级的加速。

**IVF** 的思路是先聚类再搜索：

```text
nlist = 4096 个簇
查询只搜最近的 nprobe 个簇
```

`nprobe` 越大，召回越高，延迟越大。起点可以用 `nlist ≈ sqrt(N)`，`nprobe` 从 8 到 32 调。

**PQ** 的思路是压缩向量：

```text
768 维 float32 = 3072 字节
PQ 切成 96 段     = 96 字节
压缩 32 倍
```

代价是量化误差，适合内存受限的场景。

IVF 和 PQ 经常一起用：IVF 先缩小候选簇，PQ 再压缩存储。

FAISS 里这叫 IVF-PQ，是千万级语料最常见的组合。

**HNSW** 是目前最常用的图索引。

它建多层图，查询从顶层入口逐层贪心下降，在底层用候选集做局部搜索。

三个关键参数：

| 参数 | 作用 | 起点 |
|---|---|---|
| M | 每个节点邻居数 | 16–32 |
| efConstruction | 建图候选数 | 100–500 |
| efSearch | 查询候选数 | 64–128 |

`M` 决定图的连通性，是召回率的上限；`efSearch` 只是搜索预算。

建图参数决定索引质量，查询参数决定在线预算。建索引时可以慢，查询时必须快，两者要分开调。

再算一笔账：100 万条 768 维 float32 向量约 3GB，图结构再加 20%–50%。内存预算要先算清楚，再选 M。

只调 `efSearch` 不管 `M`，是常见的调参误区。

真实业务还要带 metadata 过滤，比如租户、文档类型、生效日期：

| 方式 | 做法 | 问题 |
|---|---|---|
| 后过滤 | 先 ANN 再过滤 | 可能不足 k 条 |
| 前过滤 | 先过滤再搜索 | 候选大时慢 |
| 分区索引 | 按租户/类型分片 | 实现复杂 |

高选择性过滤用分区或前过滤；低选择性过滤用后过滤加扩大 k。

数据上亿时，HNSW 的内存放不下。DiskANN 把图放在 SSD 上，内存只放压缩向量，用延迟换内存。

ScaNN 则用各向异性量化优化内积误差，适合大规模高维检索。

选型可以记一张表：

| 场景 | 推荐 |
|---|---|
| 10 万以内 | 暴力 / HNSW |
| 10 万–1000 万 | HNSW |
| 1000 万以上 | IVF-PQ / DiskANN |
| 强 metadata 过滤 | 分区索引 |

没有万能索引，只有召回率、延迟、内存的三角取舍。

![精确检索与 ANN 索引](images/fig06-ann-index.png)

*图 3：IVF 缩小搜索范围，HNSW 用图导航。*

## 06 | 多路召回架构

一个典型的多路召回长这样：

```text
查询
 ├→ BM25            → top 50
 ├→ 稠密向量         → top 50
 ├→ 学习型稀疏       → top 50
 └→ metadata 过滤    → top 20
        ↓
     RRF 融合 + 去重
        ↓
     cross-encoder 重排
        ↓
     top 5–10 给模型
```

路线不是越多越好。每多一路，延迟、成本、维护复杂度都上升。

两路是起点，三到四路通常已经够用。每多一路，都要多一份索引、多一次在线查询、多一份运维成本。

常见起点是“BM25 + 一个稠密模型”，足够覆盖大多数场景；再按失败案例加路线。

还可以按查询特征路由：

| 查询特征 | 优先路线 |
|---|---|
| 含错误码、编号 | BM25 |
| 自然语言问句 | 稠密 |
| 短查询 | 双路 + 扩展 |
| 多跳、比较 | 分解 + 迭代 |

比如查询里出现引号或全大写 token，优先走 BM25；查询是完整问句，优先走向量；查询超过 20 个字，考虑分解。

规则可解释、易调试，适合起步；有标注数据后再上分类器。

## 07 | 小结

把召回做厚，有三个层次：

1. **融合层**：先用 RRF 把多路结果合起来，不要手调分数权重；
2. **表示层**：需要更强语义就上学习型稀疏或多向量，但要算清索引成本；
3. **索引层**：用 HNSW / IVF-PQ 控制延迟和内存，参数要按召回率调。

一个实用的判断顺序：

- 先看每一路的 Recall@50，确认它值得被融合；
- 再看融合后的 Recall@20，确认融合没有丢证据；
- 最后看重排后的 nDCG@10，确认排序有效。

如果只能做一件事，先把每一路的 Recall@50 测出来。

某一路很低，融合只会把它拖后腿。

混合检索的收益不是线性的。两路通常拿到大部分收益，第三路开始边际递减。

先用评估集证明每一路的增量，再决定是否保留。

下一篇进入查询改写、重排和评估：怎么从“召回对”走到“答案对”。

*下一篇：查询改写、重排与评估。*

---

## 参考文献

1. Cormack, G. V., Clarke, C. L. A., Büttcher, S. Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods. SIGIR 2009.
2. Formal, T., et al. SPLADE: Sparse Lexical and Expansion Model for First Stage Ranking. SIGIR 2021.
3. Khattab, O., Zaharia, M. ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. SIGIR 2020.
4. Santhanam, K., et al. ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction. NAACL 2022.
5. Malkov, Y., Yashunin, D. Efficient and Robust Approximate Nearest Neighbor Search Using Hierarchical Navigable Small World Graphs. IEEE TPAMI 2020.
6. Jégou, H., et al. Product Quantization for Nearest Neighbor Search. IEEE TPAMI 2011.
7. Chen, J., et al. BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. arXiv:2402.03216, 2024.
8. Karpukhin, V., et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP 2020.
