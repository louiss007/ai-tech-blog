# RAG 重排：从 cross-encoder 到 LLM 排序的工程实践

重排是 RAG 里最容易被低估的一层。召回决定证据有没有进来，重排决定证据排在第几。很多系统召回不差，答案却仍然错误，原因是真正包含答案的块排在第 12 位，随后被 top 5 截断。

这篇文章讲四件事：重排的收益边界、三类重排器怎么选、训练数据怎么准备、工程上怎么把延迟和成本压住。

## 01 | 重排救不回没召回的文档

先看一个典型链路：

```text
查询理解 → 召回 → 融合去重
→ 重排 → 上下文组装 → 生成
```

重排位于召回和组装之间。它拿到的是一小批候选，输出一份更短、更准的排序。它不负责把文档从全量索引里找出来，也不负责把文档拼成最终 prompt。

这个位置决定了两个性质。第一，重排的收益受召回上限约束：如果 Recall@50 只有 60%，重排最多把 60% 里的排好，另外 40% 永远丢失。第二，重排的成本随候选数线性增长：cross-encoder 每个候选都要做一次前向，候选从 20 加到 100，延迟大约翻几倍。

候选数 k 不是越大越好。典型的收益曲线是：k 从 10 加到 30，nDCG 提升明显；从 30 加到 50，提升变缓；从 50 加到 100，提升很小，延迟和成本却接近翻倍。正确做法是画一条 k—nDCG—延迟曲线，用边际收益决定 k，而不是拍脑袋取 100。

三个常见的失败现场：

- 答案块排第 12，被 top 5 截掉；
- 通用 reranker 不认识内部错误码，把语义相近的排到精确匹配前面；
- LLM rerank 有位置偏差，同一个 query 多次调用结果不稳定。

它们的共同点是：重排不是加一个模型就结束，它需要候选集、模型、预算和评估一起设计。

三个常见误解也要先排除：

| 误解 | 实际情况 |
|---|---|
| 重排能救回没召回的文档 | 不能，只在候选集内工作 |
| 重排模型越大越好 | 精度更高，延迟和成本也更高 |
| 分数可以设固定阈值 | 尺度随 query 变化，必须先校准 |

重排的收益上限可以用 oracle 实验估计：先固定召回 top-k，再用人工标签标出候选集里所有相关文档，假设重排器完美地把它们排到最前，计算 oracle nDCG 和当前 nDCG 的差值。差值只有 2 个点，说明瓶颈在召回；差值有 15 个点，说明排序是主要问题。

| 阶段 | 目标 | 候选规模 |
|---|---|---|
| 召回 | 高 Recall | 50–200 |
| 重排 | 高 Precision | 20–100 |
| 组装 | 高上下文效率 | 5–10 |

判断要不要加重排，先做 oracle 分析：假设重排器完美，把候选集里的相关文档全部排到前面，看 nDCG 能涨多少。如果涨幅只有 2 个点，瓶颈在召回；如果有 15 个点，才值得投入重排。

![重排在 RAG 流水线中的位置](images/fig01-rerank-position.png)

*图 1：召回做覆盖，重排做精度，生成做取舍。*

## 02 | 三类重排器：cross-encoder、late interaction、LLM

Cross-encoder 把 query 和文档拼成一个序列，联合编码后输出一个分数：

```text
[CLS] query [SEP] document [SEP]
→ Transformer → score
```

它比双塔精度高，因为 query 和文档在编码阶段就发生了交互。代价是不能预计算文档表示，每个候选都要跑一次前向，所以只能用于几十到几百个候选的重排。

输入构造对效果影响很大。最简的是直接拼接；更稳的做法是加上标题、章节路径或元数据。长 chunk 不要直接截断，先用 BM25 定位最相关的句子窗口，再把窗口连同前后各一句送进模型。否则答案在 chunk 后半段时，模型根本看不到。

Late interaction 的代表是 ColBERT。它保留 token 级向量，用 MaxSim 打分：每个 query token 在文档里找最相似的 token，再求和。文档向量可以离线算好，所以它比 cross-encoder 便宜，但存储是 token 级的，比单向量高很多。

LLM rerank 把排序变成生成任务，常见三种方式：

- pointwise：逐个判断文档是否相关；
- pairwise：两个文档比较哪个更相关；
- listwise：一次给多个文档，让模型输出完整排序。

Listwise 效果通常最好，但 prompt 最长、输出最不稳定。LLM 还有位置偏差：prompt 里靠前的文档更容易被选中。缓解方法是随机打乱顺序、多轮投票、交换位置做一致性检查。

| 模型 | 优势 | 代价 |
|---|---|---|
| Cross-encoder | 精度最高，部署简单 | 延迟随候选数线性增长 |
| Late interaction | 文档可预计算，延迟低 | 存储成本高 |
| LLM rerank | 能理解复杂约束 | 成本高、延迟高、不稳定 |

一句话：late interaction 用存储换延迟，cross-encoder 用延迟换精度，LLM 用成本换理解力。

具体选型可以按场景分：

| 场景 | 推荐 |
|---|---|
| 通用中文 RAG | BGE reranker |
| 跨语言检索 | Jina / Cohere |
| 无 GPU、快速上线 | 托管 Rerank API |
| 大规模低延迟 | ColBERT 类方案 |
| 高价值低 QPS | LLM rerank + 蒸馏 |
| 领域术语多 | 领域微调 cross-encoder |

中文场景要重点看三件事：错误码和产品名是否被正确处理，中文 query 检索英文文档时跨语言能力是否足够，中文 chunk 的 token 密度和英文不同、序列长度要重新评估。

模型尺寸也要按预算选。工程估算（单张 GPU，batch 32，序列 512）：6 层小模型处理 50 个候选约 20–50 ms，12 层 base 约 50–120 ms，24 层 large 约 120–300 ms，7B LLM 则要 1–5 秒。CPU 推理通常慢 5–20 倍，生产环境要优先考虑 GPU 或专用推理服务。

长文档不要直接整篇重排。RAG 的重排粒度通常是 chunk，块级重排更适合生成，因为生成需要的是证据片段。如果答案需要跨块拼接，可以用父子块、邻接扩展，或者把标题和章节路径加入子块输入。

LLM rerank 的成本近似为调用次数乘输入输出 token 乘单价。对 50 个候选做 listwise 重排，如果每窗 10 个、窗口重叠 50%，大约需要 9–10 次调用，每个 prompt 很容易超过 8k token。所以它只适合低 QPS、高价值查询，或者作为教师模型离线使用。

![三类重排器的取舍](images/fig02-model-spectrum.png)

*图 2：没有全能模型，只有给定预算下的最佳取舍。*

## 03 | 训练重排器，难点在数据

重排模型的网络结构不复杂，真正决定效果的是数据。

| 来源 | 优点 | 风险 |
|---|---|---|
| 人工标注 | 质量高、可分级 | 贵、慢、规模小 |
| 点击日志 | 规模大、真实分布 | 位置偏差、只覆盖曝光结果 |
| LLM 标注 | 便宜、可扩展 | 噪声、领域偏差 |
| 合成 query | 覆盖长尾 | 词汇泄漏、分布不真实 |

最稳的组合是人工标注做黄金集，点击日志做大规模训练，LLM 标注做补充。只用点击日志时要注意位置偏差：排在前面的结果被点击得多，不代表它真的更相关。可以用逆倾向加权，或者只把点击当作弱标签。

损失函数常用三类：

| 损失 | 输入 | 适用 |
|---|---|---|
| Pointwise BCE | 单个文档 + 标签 | 二值标签，简单稳定 |
| Pairwise RankNet | 正例 + 负例 | 偏好数据、点击日志 |
| Listwise | 一个 query 的文档列表 | 分级标签，数据量足够 |

负样本的质量决定上限。随机负样本太容易，BM25 hard negative 能教会模型区分词面相似和真正相关，模型 hard negative 更难。跨 batch 负样本还能增加多样性，把同 batch 其他 query 的正例当负例。

| 负样本 | 作用 |
|---|---|
| 随机负样本 | 提供基础区分能力 |
| BM25 hard negative | 区分词面相似与真正相关 |
| 模型 hard negative | 提升困难样本上的排序 |
| 教师负样本 | 用强模型挑出高置信负例 |

核心风险是 false negative：被标成负例的文档其实相关。缓解方法是多信号交叉验证、设置 margin、人工抽查，以及用教师模型过滤明显相关的样本。

一个可执行的训练流程是：先采样 query，再对每个 query 召回 20–50 个候选，然后用人工或 LLM 标注，接着用 pointwise 或 pairwise 损失训练，最后在独立 golden set 上评估。训练集、验证集和测试集要按文档或时间去重切分，避免同一篇文档的相邻块同时出现在训练和测试里。

LLM rerank 最大的工程价值不是在线调用，而是蒸馏：用 LLM 给候选打分或排序，把结果转成软标签，训练 cross-encoder 学生模型。在线只跑学生模型，既保留排序能力，又把延迟降回几十毫秒。

蒸馏分三步：先用 LLM 对一批 query-候选对打分或排序；再把排序转成软标签或 pairwise 偏好；最后训练学生模型。只蒸馏教师有信心的样本，低置信样本可能引入噪声。学生模型太小会欠拟合，太大又失去成本优势，通常从 base 尺寸开始试。

领域微调通常比换更大的模型更有效。从业务日志采样 1k–10k 个 query，每个召回 20–50 个候选，人工或 LLM 标注相关性，再用 pointwise 或 pairwise 损失微调。数据少于 1k 时，建议冻结底层、只训练顶层，避免过拟合。训练集和测试集要按文档或时间去重，防止同一篇文档的相邻块同时出现在两边。

| 坑 | 对策 |
|---|---|
| 标签噪声 | 多标注、软标签、抽查 |
| 长度偏差 | 截断、长度归一化、分层评估 |
| 数据泄漏 | 按文档或时间去重切分 |
| 负样本太简单 | 引入 hard negative |
| 过拟合 benchmark | 用业务 golden set 做最终判断 |

## 04 | 级联：把预算花在刀刃上

单个重排器很难同时满足精度高、延迟低、成本低。生产系统通常用级联：

```text
混合召回 top 100
→ 小模型 100 → 30
→ 大模型 30 → 10
→ LLM（可选）20 → 5
```

第一级用小 cross-encoder 快速过滤，第二级用大模型精排，第三级只在低 QPS、高价值场景启用。

| 层级 | 模型 | 候选 |
|---|---|---|
| 召回 | BM25 + 向量 | 100 |
| 第一级 | 小 cross-encoder | 100 → 30 |
| 第二级 | 大 cross-encoder | 30 → 10 |
| 第三级 | LLM rerank | 20 → 5 |

级联的关键是候选数和模型能力匹配。让小模型处理 100 个、大模型处理 10 个是合理的；反过来则是浪费。

工程上还要做批处理、长度分桶、FP16 或 INT8 量化、ONNX/TensorRT 推理。长度分桶是把长度相近的样本放在一起，减少 padding 浪费；动态 batch 是把同一批 query 的候选拼成一个 batch，提高 GPU 利用率。FP16 在支持的 GPU 上通常有 1.5–2 倍加速，INT8 更快，但要评估精度损失。

查询归一化和分数缓存也能省不少重复计算，key 用 query 哈希、文档 ID 和模型版本，文档更新时失效。模型升级、分块策略变化也要让旧缓存失效，否则会出现“排序结果和模型版本对不上”的问题。

重排服务要设超时和降级：超时回退到融合排序，而不是直接报错。回退率要监控，持续升高说明重排服务容量不足。

一个实用的服务接口至少要返回这些东西：

```text
POST /rerank
{query, documents[], top_n, model}
→ {results[], latency_ms,
   model_version}
```

`model_version` 用于排查“为什么今天排序变了”。如果分数要用于阈值判断，接口还应返回校准后的概率或分位数，而不是原始 logit。

一个典型的在线预算（工程估算，P95）：

| 阶段 | 延迟 |
|---|---|
| 查询改写 | 0–300 ms |
| 混合召回 | 10–50 ms |
| 第一级重排 | 30–100 ms |
| 第二级重排 | 80–250 ms |
| LLM 重排（可选） | 1–5 s |

预算紧时，按顺序砍：去掉 LLM 重排、减少第二级候选、换小模型、减少召回路线、关闭查询改写。

![三级重排漏斗](images/fig03-cascade.png)

*图 3：每往下一级，候选更少、模型更强、单位成本更高。*

## 05 | 分数不可比，阈值要校准

Cross-encoder 输出的 logit 不是概率，也不具备跨 query 的可比性。同一个模型，对“差旅报销标准”可能给 8.2 分，对“ERR_CONN_REFUSED 怎么排查”最高只有 3.1 分。用固定阈值 5.0 判断相关，第二个 query 的所有文档都会被判成不相关。

这不是模型错了，而是分数的尺度随 query 变化。校准的目标是把分数映射成相关概率，让不同 query 可比。

| 方法 | 做法 | 适用 |
|---|---|---|
| Platt scaling | logistic 回归拟合 | 数据量中等 |
| Isotonic | 单调分段拟合 | 数据量大 |
| 分位数映射 | 映射到候选集内分位 | 只做 query 内比较 |

校准必须在独立验证集上做。校准后也不等于业务阈值，因为阈值还取决于误判成本：把“没答案”判成“有答案”，代价是幻觉和误导；反过来，代价是拒答率上升。一个实用方法是画 precision-recall 曲线，选满足业务约束的阈值。例如要求误答率不超过 2%，就选 precision 不低于 0.98 的阈值，同时接受 recall 下降。阈值要按领域、语言和文档类型分别校准，一个全局阈值很容易在某个领域上崩掉。

如果 top-k 高度重复，还要做去重和多样性。MMR 的公式是：

```text
MMR = argmax [λ·sim(q,d)
  - (1-λ)·max sim(d,s)]
```

RAG 通常取 λ 0.7–0.9，因为相关性仍是主要目标。先去重，再考虑 MMR；如果 top-k 没有重复，MMR 的收益通常很小。DPP 比 MMR 更全局，但计算更贵，普通 RAG 用不上。

校准的可靠性取决于验证集是否覆盖真实分布。如果验证集全是简单 query，校准出来的阈值在困难 query 上会失效。建议按 query 类型分层校准，并定期用新日志重训校准器。

重排之后通常还要加一层业务规则：过期文档降权、无权限文档过滤、官方文档优先、敏感内容过滤。这些规则不要塞进模型，否则模型会学到不稳定的业务偏好。模型负责相关性排序，规则负责硬约束。

![不同 query 的分数分布](images/fig04-score-calibration.png)

*图 4：分数尺度随 query 变化，绝对阈值必须先校准。*

## 06 | 评估与一套默认方案

重排的 golden set 至少要有 100–300 个真实 query，每个 query 标注 20–50 个候选的分级相关性：0 不相关、1 主题相关、2 部分答案、3 直接答案。

候选集要固定快照。如果每次评估都重新召回，重排模型的变化和召回的变化会混在一起，无法归因。

标注规范要写清 0/1/2/3 的边界，尤其是 1 和 2 的区分。不同标注者的分歧往往集中在这里。规模上，100–300 个 query 可以判断方向；要检测 1–2 个点的提升，需要更大的样本和配对显著性检验，例如 paired bootstrap 或 permutation test。

| 指标 | 看什么 |
|---|---|
| nDCG@10 | 整体排序质量 |
| MRR@10 | 第一个正确答案的位置 |
| Hit@k | top-k 是否有答案 |
| 延迟 P95 | 用户体验 |
| 每千次成本 | 经济性 |

线上还要看答案正确率、引用点击率、回退率和超时率。离线涨了 1 个点，不一定线上有效，要做配对显著性检验。

重排出问题时，按层归因：

| 现象 | 可能原因 |
|---|---|
| 正确答案不在 top-k | 召回不足 |
| 在候选集但排后 | 重排不准 |
| 分数普遍偏低 | 校准或阈值问题 |
| 结果不稳定 | LLM 位置偏差或温度 |
| 领域术语排不上 | 领域不匹配 |

一个可执行的默认方案：

```text
召回 top 100
→ RRF 融合 + 去重
→ 小模型 100 → 30
→ 大模型 30 → 10
→ 上下文 5–8 块
```

| 参数 | 起点 |
|---|---|
| 召回 k | 50–100 |
| 第一级重排 | 100 → 30 |
| 第二级重排 | 30 → 10 |
| 最终上下文 | 5–8 块 |
| 最大序列长度 | 512 |
| 重排超时 | 300 ms |

上线前设三道门禁：离线 nDCG 不下降，延迟 P95 不超预算，每千次查询成本可控。任何一道不满足，先灰度 5%–10% 流量，观察一周再扩大。

线上评估可以用 A/B 测试，也可以用 interleaving：把两个重排器的结果交错展示，用更少的流量判断用户偏好。A/B 要注意样本量和实验周期，避免周末和工作日的分布差异把结论带偏。重排超时率、回退率和每千次成本要作为一等指标持续监控，而不是只看离线 nDCG。

![默认重排架构](images/fig05-default-architecture.png)

*图 5：先保证召回，再用级联把精度拉满。*

最后记住三句话：重排救不回没召回的文档，先看 Recall@k；重排不是越强越好，而是在预算内把精度拉满；没有 golden set 的重排调参都是碰运气。

## 参考文献

1. Nogueira, R., Cho, K. Passage Re-ranking with BERT. arXiv:1901.04085, 2019.
2. Khattab, O., Zaharia, M. ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. SIGIR 2020.
3. Santhanam, K., et al. ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction. NAACL 2022.
4. Sun, W., et al. Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents. EMNLP 2023.
5. Pradeep, R., et al. RankZephyr: Effective and Robust Zero-Shot Listwise Reranking is a Breeze! arXiv:2312.02724, 2023.
6. Zhuang, S., et al. A Setwise Approach for Effective and Highly Efficient Zero-shot Ranking with Large Language Models. arXiv:2310.09497, 2023.
7. Burges, C., et al. Learning to Rank using Gradient Descent. ICML 2005.
8. Cao, Z., et al. Learning to Rank: From Pairwise Approach to Listwise Approach. ICML 2007.
9. Xiong, L., et al. Approximate Nearest Neighbor Negative Contrastive Learning for Dense Text Retrieval. ICLR 2021.
10. Qu, Y., et al. RocketQA: An Optimized Training Approach to Dense Passage Retrieval for Open-Domain Question Answering. NAACL 2021.
11. Chen, J., et al. BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. arXiv:2402.03216, 2024.
12. Xiao, S., et al. C-Pack: Packed Resources For General Chinese Embeddings. SIGIR 2024.
13. Muennighoff, N., et al. MTEB: Massive Text Embedding Benchmark. EACL 2023.
14. Thakur, N., et al. BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS 2021 Datasets and Benchmarks.
15. Järvelin, K., Kekäläinen, J. Cumulated Gain-based Evaluation of IR Techniques. ACM TOIS 2002.
16. Carbonell, J., Goldstein, J. The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. SIGIR 1998.
17. Liu, N. F., et al. Lost in the Middle: How Language Models Use Long Contexts. TACL 2024.
