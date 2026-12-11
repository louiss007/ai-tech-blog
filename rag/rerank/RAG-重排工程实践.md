# RAG 重排工程实践：从 cross-encoder 到 LLM 排序的选型、训练与评估

## 摘要

重排是 RAG 流水线里最容易被低估的一层。召回决定“证据有没有进来”，重排决定“证据排在第几”。很多系统在召回阶段做得不差，最终答案却仍然错误，原因不是模型不会答，而是真正包含答案的块被排在第 12 位，随后被 top 5 截断。

本文围绕五条主线展开：

1. **重排是排序问题，不是召回问题**：它只能重新排列已经进入候选集的文档，救不回没被召回的文档。先看 Recall@k，再谈重排。
2. **重排器是一个谱系，不是单一模型**：cross-encoder、late interaction、LLM rerank 各有自己的精度、延迟和成本曲线，生产系统通常用级联而不是单选。
3. **训练重排器，难点在数据而不是网络结构**：负样本怎么挖、标签怎么分级、蒸馏怎么做，比换一个 backbone 更影响效果。
4. **分数不可比是重排工程的核心陷阱**：不同 query 的分数尺度不同，绝对阈值必须经过校准，否则会把“没答案”判成“低分相关”。
5. **重排必须被评估约束**：离线看 nDCG/MRR，线上看 A/B 和延迟，任何“感觉更准”都要落到 golden set 和回归门禁上。

本文面向已经做过 RAG、正在被“召回对了但排序不对”困扰的工程师。所有延迟数字都标注为工程估算；模型能力和 benchmark 结论只做定性描述，具体数值以官方模型卡和你的评估集为准。

## 阅读约定

- **召回**：从全量索引中取回候选集合的过程，目标是高 Recall。
- **重排**：对候选集合重新打分并截断的过程，目标是高 Precision。
- **候选集**：进入重排的文档集合，通常来自多路召回融合后的 top-k。
- **cross-encoder**：把 query 和 document 拼接后联合编码，输出相关性分数的模型。
- **bi-encoder**：query 和 document 分别编码成向量，用点积或余弦比较的模型。
- **late interaction**：query 和 document 各自保留 token 级向量，在打分时做轻量交互。
- **pointwise / pairwise / listwise**：重排模型处理样本的三种方式，分别看单个文档、文档对、文档列表。
- **nDCG**：Normalized Discounted Cumulative Gain，考虑相关性等级和排序位置的指标。
- **级联重排**：用多个成本不同的重排器逐级缩小候选集。

文中“默认值”只是起点，不是结论。任何参数都要用你自己的查询分布和 golden set 验证。

## 目录

1. 引言：重排是排序问题，不是召回问题
2. 基本概念：相关性、候选集与排序质量
3. Cross-encoder：最常用的重排器
4. Late interaction 与多向量重排
5. LLM rerank：能力、成本与偏差
6. 训练一个重排模型
7. 选型：模型、语言与文档类型
8. 级联重排与工程实现
9. 分数校准、阈值与多样性
10. 评估与上线
11. 常见误区
12. 趋势
13. 总结：一套可执行的默认方案

---

# 一、引言：重排是排序问题，不是召回问题

## 1.1 重排在流水线中的位置

一个典型的 RAG 在线链路可以写成：

```text
查询理解 → 召回 → 融合去重 → 重排 → 上下文组装 → 生成
```

重排位于“召回”和“上下文组装”之间。它拿到的是一小批候选文档，输出的是一份更短、更准的排序。它不负责把文档从全量索引里找出来，也不负责把文档拼成最终 prompt。

这个位置决定了重排的两个性质：

- **它的收益受召回上限约束**：Recall@50 只有 60%，重排最多把 60% 里的排好，另外 40% 永远丢失；
- **它的成本随候选数线性增长**：cross-encoder 每个候选都要做一次前向，候选从 20 加到 100，延迟大约翻几倍。

所以重排不是“越强越好”，而是“在召回率和延迟预算之内，把精度拉到最高”。

## 1.2 三个失败案例

**案例一：答案块排第 12，被 top 5 截掉。**

混合召回返回了 80 个候选，真正包含参数表的块排在第 12 位。系统直接取 top 5 交给生成，模型只能看到两段故障排查日志，最后给出了一个“看起来合理但没有依据”的答案。问题不在召回，也不在生成，而在排序和截断。

**案例二：通用 reranker 对领域术语失准。**

团队换上了通用 cross-encoder，通用问答的 nDCG 涨了，但内部工单里的错误码、产品型号、条款号仍然排不上来。原因是 reranker 在通用语料上训练，没见过这些领域 token；它把“语义相近”排到了“精确匹配”前面。

**案例三：LLM rerank 把正确文档排到后面。**

团队用 LLM 对 top 50 做 listwise 排序，发现同一个 query 多次调用结果不稳定，长文档经常被排到后面。原因是 LLM 有位置偏差，prompt 里的文档顺序会影响输出；同时长文档被截断，关键段落没有进入模型。

这三个案例的共同点是：**重排不是“加一个模型”就结束，它需要候选集、模型、预算和评估一起设计。**

## 1.3 四个常见误解

| 误解 | 实际情况 |
|---|---|
| 重排能救回没召回的文档 | 不能。重排只在候选集内工作 |
| 重排模型越大越好 | 大模型精度更高，但延迟和成本也更高；要按预算选 |
| 重排分数可以跨 query 设阈值 | 分数尺度随 query 变化，未校准的绝对阈值不可靠 |
| LLM rerank 一定优于 cross-encoder | LLM 理解复杂约束更强，但成本、延迟和稳定性更差 |

## 1.4 重排的目标函数与收益边界

重排优化的是“给定候选集，把相关文档排到前面”的能力。它不优化召回率，也不优化答案的忠实度。可以把目标写成：

```text
在候选集 C 上最大化排序质量
同时满足延迟 <= L、成本 <= B
```

收益边界由三件事决定：

- **候选集里有没有正确答案**：没有，重排无能为力；
- **候选集里正确答案的初始排名**：排得太靠后，重排的提升空间大，但也更容易被截断；
- **重排器是否理解这个领域**：通用模型在专业文档上可能不如 BM25 的精确匹配。

一个实用的判断方法是做 **oracle 分析**：假设重排器完美，把候选集里的相关文档全部排到前面，看 nDCG 能涨多少。如果 oracle 的涨幅很小，说明瓶颈在召回；如果涨幅很大，才值得投入重排。

---

# 二、基本概念：相关性、候选集与排序质量

## 2.1 相关性不是一个布尔值

重排的第一件事是定义“相关”。工程上至少有三种粒度：

| 粒度 | 含义 | 适用 |
|---|---|---|
| 二值 | 相关 / 不相关 | 简单过滤、点击日志 |
| 分级 | 0 不相关、1 部分相关、2 高度相关、3 完全答案 | nDCG、人工标注 |
| 多维 | 主题相关、答案包含、时效性、权威性 | 复杂业务、多目标排序 |

RAG 最常用的是分级相关：一个块可能“提到了主题但没有答案”，也可能“包含答案但需要跨段拼接”。如果只标二值，重排器学不到“部分相关”和“完全相关”的区别。

## 2.2 召回、重排、组装的分工

| 阶段 | 目标 | 候选规模 | 主要模型 |
|---|---|---|---|
| 召回 | 高 Recall | 50–200 | BM25 / 双塔 |
| 重排 | 高 Precision | 20–100 | cross-encoder / LLM |
| 组装 | 高上下文效率 | 5–10 | 规则 / 去重 / MMR |

三层解决的是不同问题。用同一个 top-k 同时追求覆盖率、精度和上下文效率，通常三件都做不好。

## 2.3 候选集：k 的选择与收益曲线

重排的输入候选数 k 是一个成本参数，不是越大越好。典型的收益曲线是：

- k 从 10 加到 30，nDCG 提升明显；
- k 从 30 加到 50，提升变缓；
- k 从 50 加到 100，提升很小，延迟和成本却接近翻倍。

选择 k 的方法不是拍脑袋，而是画一条 **k—nDCG—延迟** 曲线：

```text
for k in [10, 20, 30, 50, 100]:
    candidates = recall(query, k)
    ranked = rerank(query, candidates)
    ndcg = evaluate(ranked[:10], labels)
```

如果 k=50 之后 nDCG 不再涨，就没有必要把 100 个候选送进重排。反过来，如果 Recall@20 明显低于 Recall@50，说明候选集太小，应该先扩大召回，而不是换更大的重排模型。

## 2.4 排序指标：MRR、MAP、nDCG

**MRR@k**：第一条相关结果的排名倒数。适合“只有一个正确答案”的查询。

```text
MRR@k = (1/|Q|) Σ_q 1 / rank_q
```

**MAP**：对每个 query 计算 Average Precision，再取平均。适合多个相关结果。

```text
AP = (1/R) Σ_{i=1..k} Precision@i · rel_i
MAP = (1/|Q|) Σ_q AP_q
```

**nDCG@k**：考虑相关性等级和位置折扣。RAG 最常用。

```text
DCG@k  = Σ_{i=1..k} (2^rel_i - 1) / log2(i + 1)
nDCG@k = DCG@k / IDCG@k
```

三个指标的选择取决于业务：

| 场景 | 首选指标 | 原因 |
|---|---|---|
| 单答案问答 | MRR@10 | 只关心第一个正确答案 |
| 多证据问答 | nDCG@10 | 关心多个相关块的排序 |
| 检索式推荐 | MAP | 关心整体排序质量 |

## 2.5 重排的收益上限

重排的收益可以用一个简单的 oracle 实验估计：

1. 对每个 query，取召回 top-k；
2. 用人工标签或 LLM judge 标出候选集中所有相关文档；
3. 假设重排器完美，把它们排到最前面；
4. 计算 oracle nDCG 和当前 nDCG 的差值。

这个差值就是重排的理论上限。如果上限只有 2 个点，不值得上大模型；如果有 15 个点，说明排序是主要瓶颈。

注意：oracle 分析用的是“候选集内”的标签，不是全量标签。它回答的是“重排还能不能提升”，不是“召回够不够”。

## 2.6 评估集的最小构成

一个能支撑重排迭代的 golden set 至少包含：

- 100–300 个真实 query，覆盖主要业务意图；
- 每个 query 有 20–50 个候选文档的 graded relevance 标注；
- 标注规范写明 0/1/2/3 的边界和例子；
- 固定随机种子和候选集快照，保证每次评估可比。

候选集快照很重要。如果每次评估都重新召回，重排模型的变化和召回的变化会混在一起，无法归因。

---

# 三、Cross-encoder：最常用的重排器

## 3.1 联合编码

Cross-encoder 把 query 和 document 拼成一个序列，送进 Transformer，取 `[CLS]` 或池化后的表示，接一个线性头输出相关性分数：

```text
[CLS] query [SEP] document [SEP] → Transformer → score
```

它和 bi-encoder 的区别在于“有没有联合编码”：

| 维度 | Bi-encoder | Cross-encoder |
|---|---|---|
| 编码方式 | query、document 分开 | 拼接后联合编码 |
| 文档预计算 | 可以 | 不可以 |
| 精度 | 中 | 高 |
| 延迟 | 低 | 高，每个候选一次前向 |
| 适用 | 全量召回 | 小候选集重排 |

因为不能预计算文档表示，cross-encoder 只能用于几十到几百个候选的重排，不能用于全量检索。

## 3.2 输入构造

输入构造对效果的影响经常被低估。常见的做法有：

- **纯拼接**：`query [SEP] chunk`，最简单；
- **加标题**：`query [SEP] title [SEP] chunk`，帮助模型理解块的来源；
- **加元数据**：部门、文档类型、时间，但要注意不要引入噪声；
- **截断策略**：优先保留 chunk 开头，还是 query 命中位置附近的窗口。

对长 chunk，直接截断到 512 token 可能丢掉答案。更稳的做法是：

1. 先用 BM25 或 embedding 定位 chunk 内最相关的句子窗口；
2. 把窗口连同前后各一句送进 cross-encoder；
3. 记录窗口位置，方便回溯。

## 3.3 输出与损失

Cross-encoder 的输出通常是一个标量 logit。训练时常用：

- **Pointwise BCE**：每个 (query, doc) 独立二分类；
- **Pairwise RankNet**：输入 (query, d+, d-)，优化 `-log σ(s+ - s-)`；
- **Listwise softmax**：对一个 query 下的多个文档做 softmax，优化相关性分布。

推理时只需要逐条打分，不需要 pairwise 或 listwise 的输入结构。训练方式和推理方式可以不同。

## 3.4 模型尺寸与延迟

Cross-encoder 的延迟近似与“候选数 × 序列长度 × 模型参数量”成正比。工程估算（单张 GPU，batch 32，序列 512）：

| 模型规模 | 50 候选延迟 | 适用 |
|---|---|---|
| MiniLM / 6 层 | 20–50 ms | 第一级粗排 |
| BERT-base / 12 层 | 50–120 ms | 通用重排 |
| BERT-large / 24 层 | 120–300 ms | 高价值场景 |
| 7B LLM | 1–5 s | 低 QPS、离线或高价值 |

这些数字会随 GPU、batch、序列长度和框架变化，只能作为预算起点。CPU 推理通常慢 5–20 倍，生产环境要优先考虑 GPU 或专用推理服务。

## 3.5 代表模型与适用场景

| 模型家族 | 特点 | 适用 |
|---|---|---|
| BGE reranker 系列 | 中英文覆盖好，有 base/large 和多语言版本 | 通用 RAG、中文场景 |
| MS MARCO MiniLM 系列 | 轻量、速度快 | 第一级粗排、CPU 场景 |
| Jina Reranker 系列 | 多语言、长文本版本 | 跨语言检索 |
| Cohere Rerank | 托管 API，免运维 | 快速上线、无 GPU 团队 |
| Voyage rerank | 托管 API，长上下文 | 高价值、长文档 |
| mxbai-rerank | 开放权重，尺寸可选 | 自托管、可微调 |

选型不要只看 benchmark 排名。通用 benchmark 上的第一名，在你的领域数据上可能排不进前三。正确做法是：选 3–5 个候选，在同一份 golden set 上做 A/B，比较 nDCG、延迟和成本。

## 3.6 局限

Cross-encoder 的局限主要有四个：

- **长文档截断**：答案在 chunk 后半段时，模型看不到；
- **跨段证据**：答案需要两个块拼起来，单块重排无法判断；
- **领域漂移**：通用模型对专业术语、内部编号不敏感；
- **候选集依赖**：候选集里没有正确答案，重排无能为力。

前两个问题要靠分块和上下文扩展解决，后两个要靠领域微调和 hard negative 训练解决。

---

# 四、Late interaction 与多向量重排

## 4.1 ColBERT 的 MaxSim

Late interaction 的代表是 ColBERT。它把 query 和 document 都编码成 token 级向量，然后用 MaxSim 打分：

```text
score(q, d) = Σ_i max_j sim(q_i, d_j)
```

每个 query token 在 document 里找最相似的 token，再对所有 query token 求和。它比 bi-encoder 保留了更多细节，又比 cross-encoder 便宜，因为 document 的 token 向量可以离线算好。

## 4.2 ColBERTv2 与 PLAID

ColBERTv2 做了两件关键的事：

- **去噪监督**：用更干净的训练信号，减少 false negative；
- **残差压缩**：把 token 向量压缩到更小的存储，降低索引成本。

PLAID 是配套的高效检索引擎，用聚类和剪枝加速 late interaction 的打分。它让 ColBERT 从“论文里的高精度方案”变成“可以上生产的检索器”。

## 4.3 作为召回器还是重排器

Late interaction 可以放在两个位置：

- **作为召回器**：直接在全量索引上检索，精度高于双塔，存储和延迟也更高；
- **作为重排器**：先由双塔召回，再用 late interaction 对候选集重新打分。

作为重排器时，它的优势是 document token 向量可以预计算，不需要每个候选都跑一次 Transformer。代价是存储：一个文档要存几十到几百个向量，而不是一个向量。

## 4.4 成本与适用边界

| 维度 | Cross-encoder | Late interaction |
|---|---|---|
| 文档预计算 | 不可以 | 可以 |
| 存储 | 低 | 高，token 级向量 |
| 精度 | 最高 | 高，接近 cross-encoder |
| 延迟 | 随候选数线性增长 | 轻量匹配，低于 cross-encoder |
| 适用 | 20–100 候选 | 大规模候选、存储可接受 |

一句话：**late interaction 是用存储换延迟，cross-encoder 是用延迟换精度。**

对普通企业知识库，混合召回 + cross-encoder 重排通常更划算；对大规模、低延迟、精度要求高的场景，ColBERT 类方案值得评估。

---

# 五、LLM rerank：能力、成本与偏差

## 5.1 三种范式

LLM 做重排有三种常见方式：

**Pointwise**：逐个判断“这个文档和查询相关吗”，输出分数或 yes/no。

```text
问题：……
文档：……
这个文档能回答问题吗？输出 0–10 分。
```

**Pairwise**：把两个文档一起给模型，判断哪个更相关。

**Listwise**：把多个文档一起给模型，让它输出完整排序。

```text
请根据与问题的相关性对以下文档排序。
问题：……
文档：
[1] ……
[2] ……
[3] ……
输出：3, 1, 2
```

Listwise 通常效果最好，因为它能同时比较多个文档；但 prompt 更长，输出格式更不稳定。

## 5.2 滑动窗口与多轮排序

LLM 的上下文有限，不能一次放入 50 个长文档。常见做法是滑动窗口：

1. 把候选集按初始排名切成窗口，例如每窗 10 个；
2. 每个窗口内做 listwise 排序；
3. 用滑动步长重叠窗口，减少边界效应；
4. 多轮迭代，直到排序稳定。

RankGPT 提出的 listwise sliding window 是这一类方法的代表。它让 LLM 在零样本条件下做重排，效果可以超过一些有监督基线，但成本也高得多。

## 5.3 代表工作

| 工作 | 核心思路 | 局限 |
|---|---|---|
| RankGPT | Listwise + 滑动窗口，零样本重排 | 成本高、位置偏差 |
| RankZephyr | 用强模型蒸馏出开源 listwise 重排器 | 依赖教师模型质量 |
| Setwise | 用集合比较代替全排列，缩短 prompt | 集合大小需要调 |
| monoT5 | 把重排转成 seq2seq 的“true/false”生成 | 需要微调，延迟较高 |

这些工作的共同趋势是：**用更强的模型做教师，把能力蒸馏到更小、更便宜的学生模型。**

## 5.4 位置偏差与输出稳定性

LLM rerank 有三个工程上必须处理的问题：

- **位置偏差**：模型倾向于选择 prompt 中靠前的文档。缓解方法是随机打乱顺序、多轮投票、交换位置做一致性检查。
- **输出不稳定**：同一输入多次调用可能给出不同排序。缓解方法是降低温度、使用结构化输出、对多次结果做聚合。
- **长文档截断**：文档太长时，关键段落可能被截掉。缓解方法是先做块级重排，再把块级分数聚合到文档级。

## 5.5 成本模型

LLM rerank 的成本近似为：

```text
成本 ≈ 调用次数 × (输入 token + 输出 token) × 单价
```

对 50 个候选做 listwise 重排，如果每窗 10 个、窗口重叠 50%，大约需要 9–10 次调用。每个 prompt 包含 query 和 10 个文档，输入 token 很容易超过 8k。高 QPS 场景下，这个成本通常不可接受。

所以 LLM rerank 的合理位置是：

- 低 QPS、高价值查询；
- 离线评估和标注；
- 作为教师模型蒸馏小模型；
- 对 cross-encoder 的 top 20 做最后一轮精排。

## 5.6 蒸馏回小模型

LLM rerank 的最大工程价值不是在线调用，而是**蒸馏**：

1. 用 LLM 对一批 query-候选对打分或排序；
2. 把 LLM 的排序转成软标签或 pairwise 偏好；
3. 训练 cross-encoder 学生模型；
4. 在线只跑学生模型。

这样既保留了 LLM 的排序能力，又把延迟降回几十毫秒。蒸馏时要注意：

- 教师模型的分数要做校准，否则软标签尺度不一致；
- 只蒸馏教师“有信心”的样本，低置信样本可能引入噪声；
- 学生模型的容量要匹配任务复杂度，太小会欠拟合。

---

# 六、训练一个重排模型

## 6.1 数据来源

重排训练数据有四种常见来源：

| 来源 | 优点 | 风险 |
|---|---|---|
| 人工标注 | 质量高、可分级 | 贵、慢、规模小 |
| 点击日志 | 规模大、真实分布 | 位置偏差、只覆盖曝光结果 |
| LLM 标注 | 便宜、可扩展 | 噪声、领域偏差 |
| 合成 query | 覆盖长尾 | 词汇泄漏、分布不真实 |

最稳的组合是：人工标注做黄金集，点击日志做大规模训练，LLM 标注做补充，合成 query 做长尾覆盖。

## 6.2 损失函数

| 损失 | 输入 | 优化目标 | 适用 |
|---|---|---|---|
| Pointwise BCE | (q, d, label) | 单文档相关性概率 | 二值标签、简单 |
| Pairwise RankNet | (q, d+, d-) | 正例分数高于负例 | 偏好数据、点击日志 |
| Listwise ListNet | (q, [d1..dn]) | 相关性分布 | 分级标签 |
| ListMLE | (q, 排列) | 真实排列的似然 | 完整排序标注 |
| LambdaMART | 特征 + 标签 | 加权 information gain | 传统 LTR、可解释 |

RAG 重排最常用的是 pointwise BCE 和 pairwise RankNet。前者简单稳定，后者更贴近“排序”目标。数据量足够时，listwise 通常更好，但对标注质量要求更高。

## 6.3 负样本

负样本的质量决定重排器的上限。常见策略：

- **随机负样本**：从语料随机抽，简单但太容易；
- **BM25 hard negative**：用 BM25 召回但不相关，能教会模型区分“词面相似”和“真正相关”；
- **模型 hard negative**：用当前模型召回的高分不相关文档，难度更高；
- **跨 batch 负样本**：把同 batch 其他 query 的正例当负例，增加多样性；
- **教师负样本**：用 LLM 或大模型挑出“看起来相关但实际不相关”的文档。

Hard negative 的核心风险是 **false negative**：被标成负例的文档其实相关。缓解方法：

1. 用多个信号交叉验证，只保留高置信负例；
2. 设置 margin，不惩罚“接近正例”的负例；
3. 人工抽查 hard negative 样本；
4. 用教师模型过滤明显相关的样本。

## 6.4 蒸馏

蒸馏的常见形式：

- **分数蒸馏**：学生拟合教师的分数；
- **排序蒸馏**：学生拟合教师的 pairwise 偏好或 listwise 分布；
- **特征蒸馏**：学生拟合教师的中间表示。

对重排任务，排序蒸馏通常比分数蒸馏更稳，因为教师分数的尺度可能随 query 变化。

## 6.5 领域微调

通用 reranker 在专业领域失准时，领域微调通常比换更大的模型更有效。步骤：

1. 从业务日志中采样 1k–10k 个 query；
2. 对每个 query 召回 20–50 个候选；
3. 人工或 LLM 标注相关性；
4. 用 pointwise 或 pairwise 损失微调；
5. 在独立 golden set 上评估，避免过拟合。

微调时建议冻结底层、只训练顶层，或者用较小的学习率。数据量小于 1k 时，全量微调很容易过拟合。

## 6.6 训练常见坑

| 坑 | 表现 | 对策 |
|---|---|---|
| 标签噪声 | 模型学到错误偏好 | 多标注、软标签、抽查 |
| 长度偏差 | 长文档更容易被排高 | 截断、长度归一化、分层评估 |
| 数据泄漏 | 离线指标虚高 | 按文档/时间去重切分 |
| 负样本太简单 | 线上提升小 | 引入 hard negative |
| 过拟合 benchmark | 换领域就崩 | 用业务 golden set 做最终判断 |

---

# 七、选型：模型、语言与文档类型

## 7.1 通用 reranker 家族

| 类型 | 代表 | 部署 | 适合 |
|---|---|---|---|
| 开源 cross-encoder | BGE、Jina、mxbai、MiniLM | 自托管 | 有 GPU、要可控 |
| 托管 rerank API | Cohere、Voyage | API | 快速上线、免运维 |
| Late interaction | ColBERT 系列 | 自托管 | 大规模、低延迟 |
| LLM reranker | GPT/Claude/开源 LLM | API 或自托管 | 低 QPS、高价值 |

## 7.2 中文与多语言

中文场景要重点看三件事：

- **分词与领域词**：错误码、产品名、缩写是否被正确处理；
- **多语言混合**：中文 query 检索英文文档时，跨语言能力是否足够；
- **长文本**：中文 chunk 的 token 密度和英文不同，序列长度要重新评估。

BGE 系列在中文上覆盖较好；Jina、Cohere、Voyage 的多语言能力也值得评估。最终还是要用自己的中文 golden set 做对比。

## 7.3 长文档与块级重排

重排的粒度通常不是整篇文档，而是 chunk。长文档有两种处理方式：

- **块级重排**：每个 chunk 独立打分，取 top-k 块；
- **文档级重排**：先聚合块分数到文档，再对文档排序。

块级重排更适合 RAG，因为生成需要的是证据片段，不是整篇文档。文档级重排适合“先定位文档，再读全文”的场景。

如果答案需要跨块拼接，单块重排会低估相关性。缓解方法是：

1. 用父子块，把父块摘要或标题加入子块输入；
2. 用邻接扩展，把相邻块一起送进重排；
3. 用多向量表示，让块保留章节上下文。

## 7.4 托管 API vs 自托管

| 维度 | 托管 API | 自托管 |
|---|---|---|
| 上线速度 | 快 | 慢 |
| 运维成本 | 低 | 高 |
| 数据隐私 | 依赖供应商 | 可控 |
| 单位成本 | 按调用计费 | 固定 GPU 成本 |
| 可定制 | 有限 | 可微调 |

QPS 低、团队小，优先托管；QPS 高、数据敏感、需要领域微调，优先自托管。

## 7.5 Benchmark 怎么读

BEIR 和 MTEB 是常用的检索/嵌入 benchmark，MTEB 也包含 reranking 任务。读 benchmark 时要注意：

- **零样本 vs 微调**：很多排名靠前的模型在目标数据集上微调过；
- **任务分布**：benchmark 的 query 长度、文档长度和你的业务可能差很远；
- **指标口径**：nDCG@10、MRR@10、MAP 不能直接横比；
- **延迟和成本**：benchmark 通常不报告推理成本。

Benchmark 只用来筛候选，最终选型必须回到自己的 golden set。

## 7.6 选型矩阵

| 场景 | 推荐方案 | 理由 |
|---|---|---|
| 通用中文 RAG | BGE reranker + 混合召回 | 中文覆盖好，可自托管 |
| 跨语言检索 | Jina / Cohere / BGE-M3 | 多语言能力强 |
| 无 GPU、快速上线 | Cohere Rerank / Voyage | 托管 API，免运维 |
| 大规模低延迟 | ColBERT / late interaction | 文档向量可预计算 |
| 高价值低 QPS | LLM rerank + 蒸馏 | 理解复杂约束 |
| 领域术语多 | 领域微调 cross-encoder | 通用模型不够敏感 |

---

# 八、级联重排与工程实现

## 8.1 为什么需要级联

单个重排器很难同时满足“精度高、延迟低、成本低”。级联的思路是：

- 用便宜的小模型快速过滤大部分候选；
- 用更贵的大模型只处理少量高潜力候选；
- 用 LLM 只处理最后的 top 20。

每一级都在“更少的候选、更强的模型、更高的单位成本”之间做权衡。

## 8.2 典型三级漏斗

```text
混合召回 top 100
  → 小 cross-encoder top 100 → 30
  → 大 cross-encoder top 30 → 10
  → LLM rerank（可选）top 20 → 5
  → 上下文组装
```

第一级可以用 MiniLM 或 6 层模型，延迟低；第二级用 BGE-large 或 12–24 层模型；第三级只在低 QPS、高价值场景启用。

级联的关键是 **每级之间的候选数要匹配模型能力**。让小模型处理 100 个候选、大模型处理 10 个，是合理的；反过来则是浪费。

## 8.3 批处理与推理优化

Cross-encoder 的吞吐主要取决于 batch 和序列长度。工程上可以做：

- **动态 batch**：把同一批 query 的候选拼成一个 batch，减少 padding；
- **长度分桶**：把相近长度的样本放在一起，减少 padding 浪费；
- **FP16/BF16**：在支持的 GPU 上通常有 1.5–2 倍加速；
- **INT8 量化**：进一步降延迟，但要评估精度损失；
- **ONNX Runtime / TensorRT**：推理图优化，适合固定模型；
- **模型蒸馏**：把大模型压成小模型，往往比量化更有效。

## 8.4 缓存、去重与预计算

重排层可以做的工程优化：

- **查询归一化**：大小写、空格、标点归一化后再做缓存 key；
- **分数缓存**：key 用 `(query_hash, doc_id, model_version)`，文档更新时失效；
- **候选去重**：在重排前用 URL、标题、内容哈希去重，避免重复块占用候选位；
- **预计算**：late interaction 的文档 token 向量可以离线算好；cross-encoder 不能预计算，但可以缓存结果。

缓存要注意版本一致：模型升级、分块策略变化、文档更新，都要让旧缓存失效。

## 8.5 延迟预算与降级

一个典型的在线预算（工程估算，P95）：

| 阶段 | 延迟 |
|---|---|
| 查询改写 | 0–300 ms |
| 混合召回 | 10–50 ms |
| 融合去重 | < 10 ms |
| 第一级重排 | 30–100 ms |
| 第二级重排 | 80–250 ms |
| LLM 重排（可选） | 1–5 s |
| 上下文组装 | < 10 ms |

如果预算紧，按顺序砍：

1. 去掉 LLM 重排；
2. 减少第二级候选数；
3. 用小模型替代大模型；
4. 减少召回路线；
5. 关闭查询改写。

降级策略要显式设计：重排超时或服务不可用时，回退到融合排序，而不是直接报错。回退率要监控，持续升高说明重排服务容量不足。

## 8.6 服务化接口

一个实用的重排服务接口：

```text
POST /rerank
{
  "query": "...",
  "documents": [{"id": "...", "text": "..."}],
  "top_n": 10,
  "model": "bge-reranker-large"
}
→
{
  "results": [{"id": "...", "score": 0.83}],
  "latency_ms": 84,
  "model_version": "..."
}
```

接口要返回 `model_version` 和 `latency_ms`，方便排查“为什么今天排序变了”。如果分数要用于阈值判断，还要返回校准后的概率或分位数。

---

# 九、分数校准、阈值与多样性

## 9.1 为什么分数不可比

Cross-encoder 输出的 logit 不是概率，也不具备跨 query 的可比性。同一个模型：

- 对“公司差旅报销标准是什么”可能给出 8.2 的高分；
- 对“ERR_CONN_REFUSED 怎么排查”可能最高只有 3.1。

如果用一个固定阈值 5.0 判断“相关”，第二个 query 的所有文档都会被判成不相关。这不是模型错了，而是分数的尺度随 query 变化。

## 9.2 校准方法

校准的目标是把分数映射成“相关概率”，让不同 query 的分数可比。常见方法：

| 方法 | 做法 | 适用 |
|---|---|---|
| Platt scaling | 用 logistic 回归拟合分数到概率 | 数据量中等 |
| Isotonic regression | 单调分段拟合 | 数据量大、非线性 |
| Temperature scaling | 只调一个温度参数 | 神经网络 logit |
| 分位数映射 | 映射到候选集内分位数 | 只做 query 内比较 |

校准必须在独立验证集上做，不能在同一份训练集上拟合。校准后仍然不等于“业务阈值”，因为阈值还取决于误判成本。

## 9.3 阈值与拒答

如果系统需要判断“没有答案”，阈值就不能只看相关性，还要看：

- 误判为“有答案”的成本：生成幻觉、用户误导；
- 误判为“没答案”的成本：拒答率上升、用户体验下降。

一个实用的做法是画 **precision-recall 曲线**，选择满足业务约束的阈值。例如：

```text
要求：误答率 <= 2%
→ 选择 precision >= 0.98 的阈值
→ 接受 recall 下降
```

阈值要按领域、语言、文档类型分别校准。一个全局阈值通常在某个领域上表现很好，在另一个领域上崩掉。

## 9.4 多样性：MMR 与 DPP

重排的 top-k 经常高度重复：同一个答案被多个相似块重复表达。多样性重排可以缓解：

**MMR**：

```text
MMR = argmax_{d in C\S} [λ sim(q, d) - (1-λ) max_{s in S} sim(d, s)]
```

λ 接近 1 偏相关性，接近 0 偏多样性。RAG 通常取 0.7–0.9，因为相关性仍然是主要目标。

**DPP**：用行列式点过程选择一组既相关又多样的文档。它比 MMR 更全局，但计算更贵。

对 RAG，多样性不是越高越好。生成需要的是覆盖不同证据，而不是覆盖不同话题。先去重，再考虑 MMR；如果 top-k 已经没有重复，MMR 的收益通常很小。

## 9.5 业务规则与硬约束

重排之后通常还要加一层规则：

- 时效性：过期文档降权；
- 权限：无权限文档直接过滤；
- 权威性：官方文档优先于论坛帖子；
- 业务优先级：某些产品线文档优先展示；
- 安全：敏感内容过滤。

这些规则不要塞进重排模型，否则模型会学到不稳定的业务偏好。更好的做法是：模型负责相关性排序，规则负责硬约束和加权。

---

# 十、评估与上线

## 10.1 Golden set

重排的 golden set 要包含：

- query 分布：真实日志采样，覆盖主要意图和长尾；
- 候选集：固定快照，保证每次评估可比；
- 标签：graded relevance，至少 3 级；
- 元数据：领域、语言、query 类型、难度。

规模上，100–300 个 query 可以支撑方向判断；要检测 1–2 个点的提升，需要更大的样本和显著性检验。

## 10.2 分级相关性标注

一个可操作的 0–3 标注规范：

| 等级 | 定义 | 例子 |
|---|---|---|
| 3 | 直接包含答案，无需推理 | 参数表、明确结论 |
| 2 | 包含答案的一部分，需要拼接 | 相关段落、部分步骤 |
| 1 | 主题相关，但不回答问题 | 背景介绍、相关概念 |
| 0 | 不相关或误导 | 无关文档、过时信息 |

标注时要给边界例子，尤其是 1 和 2 的区分。不同标注者的分歧往往集中在这里。

## 10.3 离线指标

| 指标 | 看什么 | 注意 |
|---|---|---|
| nDCG@10 | 整体排序质量 | 需要 graded relevance |
| MRR@10 | 第一个正确答案的位置 | 适合单答案 |
| Hit@k | top-k 是否有答案 | 不区分位置 |
| Precision@k | top-k 的噪声比例 | 适合上下文预算紧 |
| 延迟 P95 | 用户体验 | 不能只看平均值 |
| 成本/千次 | 经济性 | 包含 GPU 和 API 费用 |

离线评估要做 **配对显著性检验**，例如 paired bootstrap 或 permutation test。只看均值涨了 1 个点，可能只是噪声。

## 10.4 线上 A/B 与 interleaving

离线指标涨了，线上不一定涨。线上评估要看：

- 答案正确率 / 用户采纳率；
- 引用点击率、展开率；
- 重排延迟 P95 / P99；
- 回退率、超时率；
- 每千次查询成本。

Interleaving 可以把两个重排器的结果交错展示，用更少的流量判断偏好，适合排序类改动。A/B 测试要注意样本量和实验周期，避免周末/工作日分布差异。

## 10.5 失败归因

重排出问题时，按层归因：

| 现象 | 可能原因 | 检查 |
|---|---|---|
| 正确答案不在 top-k | 召回不足 | Recall@k |
| 正确答案在候选集但排后 | 重排不准 | oracle nDCG |
| 分数普遍偏低 | 校准/阈值问题 | 分数分布 |
| 延迟超标 | 候选太多/模型太大 | 分级耗时 |
| 结果不稳定 | LLM 位置偏差/温度 | 多次调用一致性 |
| 领域术语排不上 | 领域不匹配 | 分领域 nDCG |

## 10.6 回归门禁

重排模型上线前，至少设三道门禁：

1. **离线 nDCG 不下降**：在 golden set 上，整体和分领域都不低于基线；
2. **延迟不超预算**：P95 在阈值内，回退率可接受；
3. **成本可控**：每千次查询成本在预算内。

任何一道不满足，都不应该全量上线。可以先灰度 5%–10% 流量，观察一周再扩大。

---

# 十一、常见误区

| 误区 | 后果 | 正确做法 |
|---|---|---|
| 先换重排模型，不看召回 | 上限没变，白花钱 | 先做 oracle 分析和 Recall@k |
| 候选集越小越好 | 重排没有发挥空间 | 保证 Recall@k，再定 k |
| 重排分数直接设阈值 | 跨 query 误判 | 校准后再设阈值 |
| 只用通用 benchmark 选型 | 领域效果差 | 用业务 golden set 对比 |
| 忽略延迟和成本 | 上线后不可用 | 把延迟纳入离线评估 |
| LLM rerank 全量上线 | 成本和延迟爆炸 | 只用于 top 20 或蒸馏 |
| 重排后不去重 | 重复块占满上下文 | 先去重，再 MMR |
| 不做显著性检验 | 把噪声当提升 | paired bootstrap |

---

# 十二、趋势

**1. 从单模型到级联。** 生产系统越来越少用单个重排器，而是小模型粗排、大模型精排、LLM 处理高价值 query。

**2. 从判别式到生成式。** LLM 的 listwise 重排把排序变成生成任务，能理解更复杂的约束；但成本和稳定性仍是瓶颈。

**3. 从在线调用到蒸馏。** LLM rerank 的主要价值正在从“在线服务”转向“教师模型”，把能力蒸馏到可上生产的 cross-encoder。

**4. 从单向量到多向量。** Late interaction 和 ColBERT 类方案在大规模、低延迟场景重新受到关注，存储成本随着压缩技术进步而下降。

**5. 从通用到领域。** 通用 reranker 的天花板越来越接近，差异化来自领域数据、hard negative 和业务评估集。

**6. 从离线到闭环。** 重排评估正在从静态 benchmark 转向线上 A/B、interleaving 和用户反馈闭环。

---

# 十三、总结：一套可执行的默认方案

如果你现在要从零搭一个 RAG 重排层，可以按下面的默认方案起步：

```text
离线：
  分块 → 混合索引（BM25 + 稠密向量）
  准备 100–300 条 golden set
  选 3 个候选 reranker 做离线对比

在线：
  1. 查询改写（可选）
  2. 混合召回 top 100
  3. RRF 融合 + 去重
  4. 小 cross-encoder：100 → 30
  5. 大 cross-encoder：30 → 10
  6. LLM rerank（可选）：20 → 5
  7. 上下文组装 + 生成
```

参数起点：

| 参数 | 默认值 | 说明 |
|---|---|---|
| 召回 k | 50–100 | 先保证 Recall@k |
| 第一级重排 | 100 → 30 | 小模型、低延迟 |
| 第二级重排 | 30 → 10 | 大模型、看精度 |
| 最终上下文 | 5–8 块 | 按 Token 预算调整 |
| 最大序列长度 | 512 | 长块先定位窗口 |
| batch | 32–64 | 按 GPU 显存调 |
| 超时 | 300 ms | 超时回退融合排序 |
| 阈值 | 校准后按业务定 | 不直接用原始分数 |

最后记住三句话：

- **重排救不回没召回的文档**，先看 Recall@k；
- **重排不是越强越好**，而是在预算内把精度拉满；
- **没有 golden set 的重排调参都是碰运气**。

---

# 参考文献

1. Nogueira, R., Cho, K. Passage Re-ranking with BERT. arXiv:1901.04085, 2019.
2. Khattab, O., Zaharia, M. ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. SIGIR 2020.
3. Santhanam, K., et al. ColBERTv2: Effective and Efficient Retrieval via Lightweight Late Interaction. NAACL 2022.
4. Santhanam, K., et al. PLAID: An Efficient Engine for Late Interaction Retrieval. CIKM 2022.
5. Sun, W., et al. Is ChatGPT Good at Search? Investigating Large Language Models as Re-Ranking Agents. EMNLP 2023.
6. Pradeep, R., et al. RankZephyr: Effective and Robust Zero-Shot Listwise Reranking is a Breeze! arXiv:2312.02724, 2023.
7. Zhuang, S., et al. A Setwise Approach for Effective and Highly Efficient Zero-shot Ranking with Large Language Models. arXiv:2310.09497, 2023.
8. Nogueira, R., et al. Document Ranking with a Pretrained Sequence-to-Sequence Model. EMNLP Findings 2020.
9. Burges, C., et al. Learning to Rank using Gradient Descent. ICML 2005.
10. Cao, Z., et al. Learning to Rank: From Pairwise Approach to Listwise Approach. ICML 2007.
11. Xia, F., et al. Listwise Approach to Learning to Rank: Theory and Algorithm. ICML 2008.
12. Burges, C. From RankNet to LambdaRank to LambdaMART: An Overview. Microsoft Research Technical Report MSR-TR-2010-82, 2010.
13. Xiong, L., et al. Approximate Nearest Neighbor Negative Contrastive Learning for Dense Text Retrieval. ICLR 2021.
14. Qu, Y., et al. RocketQA: An Optimized Training Approach to Dense Passage Retrieval for Open-Domain Question Answering. NAACL 2021.
15. Hinton, G., et al. Distilling the Knowledge in a Neural Network. arXiv:1503.02531, 2015.
16. Izacard, G., Grave, E. Distilling Knowledge from Reader to Retriever for Question Answering. ICLR 2021.
17. Xiao, S., et al. C-Pack: Packed Resources For General Chinese Embeddings. SIGIR 2024.
18. Chen, J., et al. BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation. arXiv:2402.03216, 2024.
19. Thakur, N., et al. BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models. NeurIPS 2021 Datasets and Benchmarks.
20. Muennighoff, N., et al. MTEB: Massive Text Embedding Benchmark. EACL 2023.
21. Järvelin, K., Kekäläinen, J. Cumulated Gain-based Evaluation of IR Techniques. ACM TOIS 2002.
22. Carbonell, J., Goldstein, J. The Use of MMR, Diversity-Based Reranking for Reordering Documents and Producing Summaries. SIGIR 1998.
23. Chen, L., et al. Fast Greedy MAP Inference for Determinantal Point Process to Improve Recommendation Diversity. NeurIPS 2018.
24. Liu, N. F., et al. Lost in the Middle: How Language Models Use Long Contexts. TACL 2024.
