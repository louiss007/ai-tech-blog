# RAG Chunking 技术详解：分块方法、文档类型适配与工程实践

> 面向读者：正在构建 RAG 系统、知识库问答、文档检索或 Agent 记忆系统的工程师与架构师。
>
> 文章定位：不把 chunking 当成“按 512 个 Token 切开”的预处理细节，而是把它作为 RAG 的**索引结构设计**来讨论：有哪些分块方法、各自解决什么问题、对不同文档类型应该怎么切、如何评估和落地。
>
> 版本：v1.0（2026-12）

---

## 摘要

RAG 系统里，chunking 经常被当成一个不起眼的预处理步骤：把文档按固定长度切开、加一点重叠、送去 embedding，然后就开始调检索和 Prompt。但在真实系统里，chunk 同时是**检索单元**和**上下文单元**：它决定了向量索引能表示什么、关键词检索能命中什么、重排器能比较什么，也决定了模型最终看到的证据是否完整。

分块一旦做错，后面的 embedding、rerank、Prompt 工程都很难补救。一个表格的表头被切到上一个块，模型就不知道那行数字属于哪个字段；一条合同条款和它的“但书”被切开，检索到的义务就可能被解释反；一个函数的 import 被留在另一个块，代码补全就缺少依赖信息。

本文按“问题 → 方法 → 文档类型 → 工程落地”展开：

- 先建立 chunking 的目标函数和核心取舍：检索精度与上下文完整性为什么天然冲突；
- 再系统介绍十余类分块方法，包括固定长度、递归字符、结构感知、句子/段落/命题、语义分块、LLM/Agentic 分块、父子层级、句子窗口、多向量、上下文检索、延迟分块、RAPTOR 与 GraphRAG；
- 然后给出十类文档的具体分块示例：Markdown 技术文档、PDF 论文、合同、财报表格、源代码、网页、FAQ、邮件、PPT/会议、书籍；
- 最后给出 metadata schema、代码实现、增量更新、质量检查、评估方法和常见误区。

核心观点只有一句：**分块的目标不是“切得整齐”，而是让正确的证据在正确的粒度上被检索到，并以足够的上下文交给模型。** 结构可靠时优先用结构，结构不可靠时再用语义或模型；任何参数都应该由评估集决定，而不是由直觉决定。

---

## 阅读约定

1. 文中“Token”均指目标 embedding 模型或生成模型 tokenizer 下的 Token，而不是字符数。中文、英文、代码的 Token/字符比例差异很大。
2. 文中引用的实验数字均来自对应论文或技术报告，只代表其评测设置；不同语料、embedding 模型和查询分布下结论可能不同。
3. 文档示例均为合成或改写后的片段，不对应真实合同、财报或代码仓库。
4. chunking 不是孤立模块。本文默认读者已有基本的向量检索、BM25、rerank 和 RAG 评估概念。

---

## 目录

1. 引言：为什么 chunking 决定了 RAG 的上限
2. 基本概念与核心取舍
3. Chunking 方法全景
4. 方法对比与选型
5. 不同文档类型的分块实战
6. 工程实现
7. 常见误区
8. 趋势
9. 总结：一个可执行的默认方案
10. 参考文献

---

# 一、引言：为什么 chunking 决定了 RAG 的上限

## 1.1 RAG 流水线中的 chunking

一个典型的 RAG 流水线可以简化为：

```text
离线：文档 → 解析 → 清洗 → 分块 → 元数据富化 → 嵌入 → 索引
在线：查询 → 改写 → 检索（向量 / BM25 / 混合）→ 重排 → 上下文组装 → 生成
```

RAG 最早由 Lewis 等人提出 [1]，后续综述 [2] 把检索、增强和生成拆成可工程化的模块。chunking 位于解析和嵌入之间。它前面是解析器，后面是嵌入模型和检索器。这个位置决定了它的两个性质：

- **它是信息损失的第一现场。** 解析器丢掉的表格结构、页眉页脚、阅读顺序，分块器无法恢复；分块器切开的标题、定义、代码块，嵌入模型也无法理解。
- **它是检索与生成之间的契约。** 检索器只能返回已经建索引的块，生成器只能看到被召回的块。如果答案所需的证据从来没有落在一个完整的块里，后面的模块再强也无能为力。

可以用数据库设计来类比：embedding 模型是存储引擎，rerank 是查询优化器，Prompt 是查询语言，而 chunking 是**表结构设计**。表结构设计错了，加索引、改查询、换引擎都只能缓解，不能根治。

## 1.2 一个失败案例

假设有一份运维手册，里面有这样一张表：

```markdown
| 参数 | 开发环境 | 生产环境 |
|---|---|---|
| pool_size | 5 | CPU 核数 × 2–4 |
| pool_timeout | 30s | 10s |
```

用户问：“PostgreSQL 连接池的最大连接数建议设多少？”

一个按 256 个字符硬切的分块器，可能把表头切在块 A 的末尾，把数据行切在块 B 的开头。检索命中块 B，模型看到的是：

```text
| pool_size | 5 | CPU 核数 × 2–4 |
```

它不知道第一列是参数名、第三列是生产环境，也不知道这行属于“连接池”而不是“超时时间”。模型可能回答“5”，也可能把 30s 当成连接数。

再比如合同：

```text
5.2 乙方应在收到首付款后 30 日内完成交付；逾期交付的，每逾期一日，
按合同总价的 0.5% 向甲方支付违约金，但累计不超过合同总价的 10%。
5.3 本合同所称“交付”，是指乙方将全部设备运抵甲方指定地点并经甲方验收合格。
```

如果 5.2 和 5.3 被切到两个块，用户问“逾期交付怎么赔”，检索可能只召回 5.2。模型看到了违约金比例，却不知道“交付”的完整定义，也无法判断“运抵但未验收”是否算逾期。答案看似有依据，实际上是不完整的。

这两个例子说明：chunking 的错误不是“检索不到”，而是**检索到了错误的或不完整的证据**。后者更危险，因为系统会自信地给出一个似是而非的答案。

## 1.3 三个常见误解

**误解一：“chunk size 设 512 就行。”**

512 是一个常见的默认值，不是通用最优值。FAQ 的一问一答可能只有 80 个 Token，硬切 512 会把多个问题混在一起；合同的一个条款可能 1200 个 Token，硬切 512 会把“但书”和主句分开；代码的一个函数可能 2000 个 Token，硬切会切断语法结构。chunk size 应该由文档结构、查询类型和 embedding 模型共同决定。

**误解二：“overlap 越大越安全。”**

重叠确实能缓解边界切断，但代价是索引膨胀、检索结果重复、上下文里出现多份相同内容。Chroma 的评测 [11] 在其设置下发现，200 Token、无重叠的递归切分反而表现很好；重叠不是一个应该默认开启的“保险”，而是一个需要评测的变量。只在边界无法用语义或结构确定时，才用 5%–15% 的小重叠兜底。

**误解三：“语义分块一定比固定分块好。”**

语义分块用 embedding 判断句子之间的主题变化，听起来更“智能”。但多项评测显示，它的收益高度依赖语料：在结构清晰、主题连续的文档上，递归字符切分已经足够；在噪声大、主题跳跃的文本上，语义分块才可能带来提升。Chroma 的评测 [11] 中，200 Token 的递归切分召回率为 88.1%，其自研的语义分块为 87.3%；NAACL 2025 的论文 [9] 也指出，语义分块的计算开销并不总能被稳定的性能收益抵消。

## 1.4 Chunking 的目标函数

把 RAG 回答正确的条件拆开，chunking 主要影响四件事：

| 因素 | 含义 | chunking 的影响 |
|---|---|---|
| 证据召回率 | 回答所需的证据是否出现在 top-k 结果中 | 块太大导致语义稀释，块太小导致证据不完整 |
| 上下文充分性 | 召回的块是否包含理解证据所需的最小上下文 | 标题、定义、表头、代码依赖是否被保留 |
| 噪声比例 | 召回内容中与问题无关的部分 | 块越大、主题越杂，噪声越多 |
| 索引与检索成本 | 块数量、embedding 调用量、检索 Token 数 | 块越小、重叠越大，成本越高 |

可以用一个不严谨但有用的目标函数表示：

```text
最大化  证据召回率 × 上下文充分性
约束    检索 Token 预算 ≤ B
        索引成本 ≤ C
        端到端延迟 ≤ L
```

这个目标函数解释了一个核心事实：**chunking 没有全局最优解，只有在给定文档、查询和预算下的局部最优解。** 同一套参数，在 FAQ 上可能很好，在合同上可能很糟；在事实型问答上可能很好，在总结型问答上可能很糟。

---

# 二、基本概念与核心取舍

## 2.1 Chunk 的双重身份：检索单元与上下文单元

理解 chunking 最重要的一步，是把“检索单元”和“上下文单元”分开。

| 身份 | 决定什么 | 典型粒度 |
|---|---|---|
| 检索单元 | embedding 表示什么、BM25 匹配什么、rerank 打分什么 | 128–512 Token |
| 上下文单元 | 生成模型最终看到什么 | 512–2048 Token，甚至整节 |

在朴素的 RAG 里，两者是同一个块：检索到什么，就把什么塞给模型。这在小块上会导致上下文不足，在大块上会导致检索稀释。

成熟系统通常把两者解耦：

- **父子块**：用小子块建索引，命中后返回父块；
- **句子窗口**：用单句建索引，命中后返回前后若干句；
- **多向量**：用摘要或生成问题建索引，返回原始长文；
- **层级检索**：在叶子节点检索，按命中比例自动合并到父节点。

这个解耦是后文很多高级方法的基础。记住一句话：**检索要“准”，上下文要“全”，两者不一定要用同一个块。**

## 2.2 四个基本参数

任何分块器，最终都要回答四个问题：

| 参数 | 作用 | 常见取值 | 主要风险 |
|---|---|---|---|
| size | 单块的目标长度 | 128–1024 Token | 太大稀释语义，太小丢失上下文 |
| overlap | 相邻块的重叠长度 | 0–15% | 索引膨胀、结果重复、成本上升 |
| boundary | 在哪里切开 | 段落、句子、标题、条款、函数、表格行 | 切错结构导致证据不完整 |
| metadata | 随块保存的结构信息 | 标题路径、页码、来源、类型、权限 | 缺失后无法过滤、引用和调试 |

四个参数里，**boundary 最重要，metadata 最容易被忽视。** 很多团队花大量时间调 size 和 overlap，却不保留标题层级和页码；结果检索效果不稳定，也无法做引用溯源和权限过滤。

## 2.3 粒度谱系

分块粒度不是“大”和“小”两个选项，而是一条从 Token 到文档、再到命题和实体的谱系：

| 粒度 | 典型长度 | 检索精度 | 上下文完整性 | 适合的查询 | 主要风险 |
|---|---|---|---|---|---|
| Token 窗口 | 128–512 | 高 | 低 | 事实定位、日志检索 | 句子/表格/代码被切断 |
| 句子 | 20–80 | 很高 | 很低 | FAQ、定义、单点事实 | 指代不明、缺少前提 |
| 段落 | 100–400 | 高 | 中 | 操作步骤、解释型问答 | 段落主题可能不单一 |
| 章节 | 500–2000 | 中 | 高 | 总结、对比、方案说明 | 语义稀释、噪声多 |
| 整篇文档 | 2000+ | 低 | 很高 | 全局总结 | 成本高、lost in the middle |
| 命题 | 20–80 | 高 | 低 | 多跳事实、原子事实检索 | LLM 成本、改写失真 |
| 实体/关系 | 不定 | 取决于图质量 | 高（图结构） | 多跳、全局、关系型问题 | 抽取成本、实体消歧 |

这张表解释了一个常见现象：**同一个知识库，事实型问题和总结型问题需要不同的粒度。** 如果只建一种索引，就只能在两者之间妥协；更好的做法是建多粒度索引，或使用父子/层级结构。

## 2.4 核心矛盾：检索精度与上下文完整性

小块和大块各有各的失败模式：

**小块的问题：**

- **指代不清。** “该参数默认为 30 秒”中的“该参数”在块外；
- **定义缺失。** 合同里的“交付”“服务”“关联方”定义在另一节；
- **结构丢失。** 表格的数据行没有表头，代码的函数没有 import；
- **跨块推理断裂。** 多跳问题的两个证据分别在两个块里，但只召回了一个。

**大块的问题：**

- **语义稀释。** 一个块里混了多个主题，embedding 变成“平均语义”，与具体问题的相似度下降；
- **噪声比例高。** 召回 1000 Token，其中只有 100 Token 有用，模型容易被无关内容干扰；
- **lost in the middle [8]。** 即使证据在上下文里，位于中间位置的信息也更容易被模型忽略；
- **成本上升。** 检索 Token 数、rerank 成本、生成延迟都随块大小增长。

所以不存在“最优块大小”，只有“在当前查询分布下，召回率和充分性的最佳平衡点”。而这个平衡点，必须通过评估集来找。

## 2.5 影响选择的五个变量

| 变量 | 具体影响 | 实践含义 |
|---|---|---|
| 文档结构质量 | 标题、条款、表格、代码结构是否可靠 | 结构可靠时，结构感知分块几乎总是优于纯文本切分 |
| 查询类型 | 事实型、操作型、对比型、总结型、多跳型 | 事实型偏小块，总结型偏大块或层级检索 |
| embedding 模型 | 最大输入长度、有效语义窗口、语言/领域能力 | 块不应超过模型有效窗口；长输入模型不等于长文本检索更好 |
| 生成模型 | 上下文窗口、lost in the middle、指令遵循 | 大窗口不等于应该塞满；证据位置和噪声同样重要 |
| 成本与更新频率 | embedding 调用量、索引大小、增量更新难度 | 块越小、重叠越大、富化越多，索引成本越高 |

一个常见的错误是只考虑 embedding 模型的最大长度。比如某个模型支持 8192 Token，就把块设成 8000 Token。但“能编码”不等于“能检索”：模型的有效语义表示往往在更短的窗口内更稳定，长块还会把多个主题平均掉。**最大长度是硬约束，不是目标值。**

## 2.6 评估：没有 golden set 就没有 chunking

chunking 的调参如果只靠肉眼观察几个例子，很容易过拟合到个别文档。一个可用的评估流程至少包含三层指标。

**第一层：检索指标。**

| 指标 | 衡量什么 | 计算方式 | 注意事项 |
|---|---|---|---|
| Recall@k | 证据是否被召回 | top-k 中是否包含 gold evidence | 最核心；按查询类型分层看 |
| nDCG@k | 排序质量 | 按相关性折扣累计 | 适合比较 rerank |
| MRR | 第一个相关结果的位置 | 1/rank | 适合单证据查询 |
| Token-level recall | 证据 Token 的覆盖比例 | 召回块与 gold span 的交集 / gold span | 比块级召回更细 |
| IoU | 召回块与 gold span 的重合度 | 交集 / 并集 | 惩罚冗余和过大块 |

**第二层：生成指标。**

- **Context Precision**：召回内容中有多少是真正相关的；
- **Context Recall**：回答所需的信息有多少被召回；
- **Faithfulness**：回答是否忠于召回内容，没有编造；
- **Answer Correctness**：最终答案是否正确。

这些指标可以用 RAGAS [12] 一类框架计算，也可以人工抽检。关键是**不要只看最终答案**：答案错了，可能是检索没召回、块不完整、rerank 排错、Prompt 不会用，必须分层定位。

**第三层：工程指标。**

- 每篇文档的块数、块长度分布（均值、P50、P95、最大值）；
- 索引大小、embedding 调用量、索引构建时间；
- 每次查询的检索 Token 数、rerank 调用量、P95 延迟；
- 重复块比例、空块比例、元数据缺失率。

**Golden set 的构建：**

1. 从真实查询日志中采样 100–300 个问题，覆盖不同查询类型；
2. 为每个问题标注 gold evidence span（原文位置或块 ID），而不是只标“相关文档”；
3. 加入 10%–20% 的不可回答问题，用来评估系统是否会编造；
4. 冻结 embedding 模型、检索器和 rerank 配置，每次只改一个 chunking 变量；
5. 用 bootstrap 置信区间比较，不要只看平均值的小数点差异。

---

# 三、Chunking 方法全景

## 3.0 分类框架

分块方法可以从两个维度看：

- **边界信号**：靠什么决定在哪里切开——固定长度、分隔符、文档结构、语义相似度、LLM 判断；
- **上下文策略**：切开之后如何补回上下文——扁平索引、父子层级、句子窗口、上下文增强、树/图结构。

| 方法族 | 边界信号 | 上下文策略 | 代表实现 |
|---|---|---|---|
| 固定长度 | Token/字符数 | 扁平 | 自定义、TokenTextSplitter |
| 递归字符 | 分隔符优先级 | 扁平/重叠 | RecursiveCharacterTextSplitter |
| 结构感知 | 标题、DOM、条款、AST | 扁平 + 元数据 | MarkdownHeaderTextSplitter、Docling、tree-sitter |
| 句子/段落 | 标点、空行 | 扁平 | SentenceSplitter、spaCy |
| 命题 | LLM 改写 | 扁平 + 回源 | Dense X Retrieval |
| 语义 | 相邻句 embedding 距离 | 扁平 | SemanticChunker、SemanticSplitterNodeParser |
| LLM/Agentic | LLM 判断主题边界 | 扁平 | LumberChunker |
| 父子/层级 | 结构 + 多粒度 | 小块检索、父块返回 | HierarchicalNodeParser、AutoMergingRetriever |
| 句子窗口 | 句子 | 单句检索、窗口返回 | SentenceWindowNodeParser |
| 多向量 | 任意 | 摘要/问题检索、原文返回 | MultiVectorRetriever |
| 上下文检索 | 原分块 + LLM 上下文 | 块前拼接上下文 | Anthropic Contextual Retrieval |
| 延迟分块 | 原分块 + 全文编码 | Token 级池化 | Late Chunking |
| 树/图 | 聚类/实体关系 | 多层级/图检索 | RAPTOR、GraphRAG |

一个实用的选型决策树：

```text
文档有可靠结构（标题/条款/表格/AST）？
├─ 是 → 结构感知切分
│         └─ 某节仍超长 → 在节内递归/语义切分
└─ 否 → 主题边界是否明显？
          ├─ 是 → 语义分块或 LLM 分块
          └─ 否 → 递归字符切分（默认）

答案是否需要跨块上下文？
├─ 是 → 父子块 / 句子窗口 / 上下文检索 / 延迟分块
└─ 否 → 扁平索引

是否需要全局总结或多跳关系？
└─ 是 → RAPTOR / GraphRAG
```

下面逐类展开。

## 3.1 固定长度切分

**原理。** 按固定 Token 数或字符数切片，步长为 `size - overlap`：

```text
chunk_i = tokens[i × stride : i × stride + size]
stride  = size - overlap
```

**代码示例（按 Token）：**

```python
def fixed_token_chunks(text, tokenizer, size=512, overlap=0):
    ids = tokenizer.encode(text)
    stride = max(1, size - overlap)
    for start in range(0, len(ids), stride):
        yield tokenizer.decode(ids[start:start + size])
```

**优点：**

- 实现简单、速度快、块长度均匀；
- 索引大小可预测，便于容量规划；
- 适合作为 baseline，用来判断其他方法是否真的带来提升。

**缺点：**

- 完全忽略句子、段落、标题、表格和代码结构；
- 边界处的语义必然被切断；
- 中文按字符切和按 Token 切差异很大，容易低估或高估长度。

**适用场景：**

- 日志、聊天记录等结构弱、主题连续的同质文本；
- 快速原型和 baseline；
- 作为其他分块器的兜底：当结构信息不可用时，退化为固定长度切分。

**不建议：** 合同、财报、代码、技术文档等结构强、边界敏感的文档。

## 3.2 递归字符切分

**原理。** 维护一个分隔符优先级列表，先用最粗的边界（如空行）切，再对仍然超长的片段用更细的边界（如换行、句号、逗号）递归切，最后把相邻小片段合并到目标大小。它试图在“不切断语义单元”和“控制块大小”之间取得平衡。

LangChain 的 `RecursiveCharacterTextSplitter` 是这一类的代表。默认分隔符是 `["\n\n", "\n", " ", ""]`，对中文需要补充中文标点：

```python
from langchain_text_splitters import RecursiveCharacterTextSplitter

splitter = RecursiveCharacterTextSplitter(
    chunk_size=600,
    chunk_overlap=60,
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
    keep_separator=True,
)
chunks = splitter.split_text(text)
```

注意：LangChain 的 `chunk_size` 默认按**字符数**计算，不是 Token 数。如果要按 Token 控制，需要传入 `length_function`：

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    return len(enc.encode(text))

splitter = RecursiveCharacterTextSplitter(
    chunk_size=600,
    chunk_overlap=60,
    length_function=count_tokens,
    separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
)
```

这里的 tokenizer 应该尽量与 embedding 模型一致；如果不一致，至少要在评估集上校准。

**优点：**

- 比固定长度更尊重段落和句子边界；
- 不依赖外部模型，成本低、结果稳定；
- 对大多数无结构文本是一个很强的默认方案；
- 可以作为结构感知分块后的“节内切分器”。

**缺点：**

- 仍然不理解标题层级、表格、代码块；
- 分隔符列表对语言和文档类型敏感；
- 可能出现远小于目标大小的碎块；
- 重叠会引入重复内容。

**适用场景：**

- 无结构或弱结构的长文本；
- 新闻、博客、报告正文；
- 结构感知分块后的二级切分。

## 3.3 结构感知切分

**原理。** 利用文档自身的结构信号决定边界：Markdown 标题、HTML DOM、DOCX 标题样式、PDF 版面、LaTeX 章节、代码 AST、合同条款、财报表格。结构感知分块不是一种具体算法，而是一组“先解析结构，再按结构切分”的策略。

| 文档类型 | 结构信号 | 推荐切分单元 |
|---|---|---|
| Markdown | `#`–`######` 标题、代码围栏、列表、表格 | 最小完整小节 |
| HTML | `article`、`h1`–`h6`、`section`、`main` | 标题分组 + 段落 |
| DOCX | Heading 样式、表格、编号列表 | 标题层级 + 段落 |
| PDF | 版面分析、阅读顺序、章节标题、表格/图注 | 章节 + 表格 + 图注 |
| LaTeX | `\section`、`\subsection`、公式、图表环境 | 小节 + 公式/图表 |
| 源代码 | AST、类/函数/方法、import、docstring | 函数/类/模块 |
| 合同 | 编/章/节/条/款/项、定义条款 | 条款 + 父条 |
| 财报 | Item、报表、表格、脚注 | 章节 + 整表/行组 |

结构感知分块的通用规则：

1. **从最可靠的结构层级开始切。** Markdown 用标题，合同用条款，代码用 AST；
2. **合并过小的同级块。** 如果一个小节只有一两句话，和相邻同级小节合并，但保留各自的 `section_path`；
3. **拆分过大的块。** 在节内按下一级标题、段落、句子递归切分；
4. **原子块不切。** 代码块、表格、公式、引用块尽量保持完整；
5. **每个块都带面包屑。** 把标题路径写进正文开头，也写进 metadata；
6. **永远不要丢掉标题。** 标题本身就是最强的检索信号之一。

**Markdown 示例：**

```python
from langchain_text_splitters import MarkdownHeaderTextSplitter

headers = [("#", "h1"), ("##", "h2"), ("###", "h3")]
md_splitter = MarkdownHeaderTextSplitter(
    headers_to_split_on=headers,
    strip_headers=False,  # 标题保留在正文里，利于 BM25 和阅读
)
sections = md_splitter.split_text(markdown_text)
```

`MarkdownHeaderTextSplitter` 会按标题分组，并把标题层级写入 metadata。之后可以再用递归切分器处理超长小节。注意 `strip_headers=False`：如果去掉标题，检索时块就失去了“它属于哪一节”的线索。

**优点：**

- 边界与文档语义高度一致；
- 天然产生 `section_path`、页码、条款号等高质量 metadata；
- 便于做父子检索、引用溯源和权限过滤；
- 对技术文档、合同、论文、代码通常显著优于纯文本切分。

**缺点：**

- 效果高度依赖解析器质量；
- 结构不规范的文档（扫描 PDF、乱排版 HTML）可能解析失败；
- 跨节引用（“见第 5.3 条”“如上图所示”）仍然会断；
- 需要针对文档类型写路由和清洗规则。

**适用场景：** 技术文档、合同、论文、财报、代码、网页正文——几乎所有有结构的文档。

## 3.4 句子、段落与命题切分

**句子切分。** 按句号、问号、叹号、分号切分。中文需要注意：

- 句号可能是全角 `。`；英文句点 `.` 可能出现在小数、版本号、缩写中；
- 引号内的句号不应切断句子；
- 省略号 `……`、破折号 `——` 的处理；
- 中英文混排时的边界。

生产系统建议用成熟的句子切分器（spaCy、pysbd、LlamaIndex `SentenceSplitter`），而不是简单的正则。

**段落切分。** 按空行或换行切分。段落通常是一个相对完整的语义单元，长度多在 100–400 Token。对于结构弱的文本，段落切分往往比句子切分更稳。

**命题切分。** 命题（proposition）是指把一段话改写成若干条**自包含的原子事实**，每条都能独立回答一个问题。例如：

原文：

```text
公司在 2024 年将云服务收入提高了 18%，增长主要来自亚太区，
其中中国企业客户贡献了新增收入的六成。
```

命题：

```text
1. 公司在 2024 年将云服务收入提高了 18%。
2. 云服务收入增长主要来自亚太区。
3. 中国企业客户贡献了云服务新增收入的 60%。
```

每条命题都消除了指代和跨句依赖，适合做细粒度事实检索。Dense X Retrieval [3] 的工作表明，命题级粒度在 top-k 检索上可以优于段落级；但代价是需要 LLM 逐段改写，而且改写可能失真、丢失原始语境。

一个常用的改写约束是：只保留原文事实、补全指代、不引入外部知识、每条命题独立可读。例如：

```text
把下面段落改写成若干条自包含的命题。每条命题只表达一个事实，
补全代词和省略的主语/时间/对象，不要添加原文没有的信息。
输出 JSON 数组，每项包含 proposition 和 source_sentence_id。
```

**适用场景：**

- 句子：FAQ、定义、单点事实、对话；
- 段落：新闻、博客、报告正文；
- 命题：多跳事实问答、知识密集型检索、需要高精度定位的场景。

## 3.5 语义分块

**原理。** 先按句子切分，再用 embedding 计算相邻句子（或句子窗口）的语义距离，在距离超过阈值的位置断开。核心假设是：主题变化处，相邻句子的语义差异会变大。

典型算法：

1. 把文档切成句子 `s1, s2, ..., sn`；
2. 对每个句子（或 `buffer_size` 个句子的窗口）计算 embedding；
3. 计算相邻窗口的余弦距离 `d_i = 1 - cos(e_i, e_{i+1})`；
4. 选择距离的高百分位（如 95th percentile）作为断点；
5. 在断点处切分，并强制最小/最大块长度。

LlamaIndex 的实现：

```python
from llama_index.core.node_parser import SemanticSplitterNodeParser
from llama_index.embeddings.openai import OpenAIEmbedding

splitter = SemanticSplitterNodeParser(
    buffer_size=1,
    breakpoint_percentile_threshold=95,
    embed_model=OpenAIEmbedding(),
)
nodes = splitter.get_nodes_from_documents(documents)
```

`buffer_size` 控制比较时合并多少句，`breakpoint_percentile_threshold` 越低，切出的块越多。LangChain 也有 `SemanticChunker`（位于 `langchain_experimental`），思路类似。

**优点：**

- 能在没有标题结构的文本中找到主题边界；
- 对叙事、访谈、会议记录等“结构弱但主题有起伏”的文本有帮助；
- 块内主题通常比固定长度更集中。

**缺点：**

- 需要额外 embedding 调用，索引成本增加数倍；
- 阈值对语料敏感，换一个领域就要重调；
- 短句、列表、表格、对话轮次容易产生噪声；
- 不保证块长度均匀，可能产生极小块或极长块；
- 不保证比简单方法更好。

**证据。** Chroma 的评测 [11] 在其设置下发现，200 Token 的递归字符切分召回率为 88.1%，其语义分块为 87.3%；LLM 语义分块的召回率更高（91.9%），但精确率很低（3.9%）。NAACL 2025 的论文 [9]（《Is Semantic Chunking Worth the Computational Cost?》）进一步指出，语义分块的开销并不总能被稳定的收益抵消，收益高度依赖任务和语料。

**适用场景：** 无结构叙事、访谈、播客转写、主题跳跃的报告。**不建议**作为所有文档的默认方案。

## 3.6 LLM / Agentic 分块

**原理。** 让 LLM 判断主题边界，而不是依赖固定规则或句子相似度。代表性工作是 LumberChunker [10]：

1. 把文档按段落切分，给每个段落编号；
2. 从当前位置开始拼接段落，直到超过阈值 θ；
3. 把这一段候选文本和段落编号交给 LLM，问“从哪个段落开始，内容进入了新主题？”；
4. 在 LLM 返回的段落 ID 处切开；
5. 从下一个段落继续，直到文档结束。

Prompt 可以约束为：

```text
下面是文档的连续段落，每段以 [P<n>] 开头。
请判断从哪一段开始，内容进入了新的主题。
只返回段落编号，例如 P12；如果整段属于同一主题，返回 -1。
不要解释，不要返回其他文本。
```

LumberChunker [10] 在 GutenQA 基准上比最强 baseline 提升 7.37% DCG@20，平均块长约 334 Token。作者也指出，这种方法可能“过度复杂”：对于结构清晰的文档，Markdown 分块就能达到类似效果，而 LLM 分块的成本和可扩展性是明显短板。

**Prompt 设计要点：**

- 输出必须受约束，例如只返回段落 ID 或 JSON，不要返回自由文本；
- 只给候选窗口，不要每次都塞整篇文档；
- 校验返回的 ID 是否存在，失败时回退到语义/递归分块；
- 缓存结果，按文档内容哈希去重；
- 用较小模型做边界判断，大模型只处理疑难文档。

**优点：**

- 能利用世界知识和篇章理解，处理规则难以覆盖的文本；
- 适合叙事、法律、医学等边界错误代价高的文档；
- 可以同时输出主题标签、摘要等富化信息。

**缺点：**

- 成本高、延迟高、结果不确定；
- 可能产生幻觉边界；
- 难以复现和调试；
- 不适合高吞吐、实时入库的场景。

**适用场景：** 高价值、低更新频率、结构弱的文档；离线索引；需要高质量主题切分的知识库。

## 3.7 父子 / 层级切分

**原理。** 用小块建索引以保证检索精度，命中后返回包含它的父块以保证上下文完整。常见层级：

```text
文档 → 章节（2048）→ 段落（512）→ 句子/子块（128）
```

索引只建最底层（叶子节点），检索命中叶子后，根据父子关系取回父块，或者当同一个父块下的多个叶子被命中时，自动合并成父块。

LlamaIndex 的实现：

```python
from llama_index.core import StorageContext, VectorStoreIndex
from llama_index.core.node_parser import HierarchicalNodeParser, get_leaf_nodes
from llama_index.core.retrievers import AutoMergingRetriever
from llama_index.core.storage.docstore import SimpleDocumentStore

parser = HierarchicalNodeParser.from_defaults(
    chunk_sizes=[2048, 512, 128]
)
nodes = parser.get_nodes_from_documents(documents)
leaf_nodes = get_leaf_nodes(nodes)

docstore = SimpleDocumentStore()
docstore.add_documents(nodes)
storage_context = StorageContext.from_defaults(docstore=docstore)

index = VectorStoreIndex(leaf_nodes, storage_context=storage_context)
vector_retriever = index.as_retriever(similarity_top_k=6)
retriever = AutoMergingRetriever(
    vector_retriever,
    storage_context,
    simple_ratio_thresh=0.4,  # 同一父块下 40% 的叶子命中就合并
)
```

**优点：**

- 同时获得小块的检索精度和大块的上下文完整性；
- 适合“问题很具体，但答案需要前后文”的场景；
- 可以按查询动态选择返回粒度。

**缺点：**

- 索引和存储更复杂，需要维护父子映射；
- 父块可能超出上下文预算；
- 多个查询命中同一父块时，返回内容重复；
- 权限继承、增量更新、版本管理都更复杂。

**适用场景：** 技术文档、论文、合同、书籍——任何“定位在细节、理解在上下文”的文档。

## 3.8 句子窗口

**原理。** 用单个句子建索引，命中后返回该句子前后各 k 句组成的窗口。它比父子块更轻量：不需要显式的层级解析，只需要在 metadata 里保存窗口文本。

LlamaIndex 的实现：

```python
from llama_index.core.node_parser import SentenceWindowNodeParser
from llama_index.core.postprocessor import MetadataReplacementPostProcessor

node_parser = SentenceWindowNodeParser.from_defaults(
    window_size=3,
    window_metadata_key="window",
    original_text_metadata_key="original_text",
)
nodes = node_parser.get_nodes_from_documents(documents)

query_engine = index.as_query_engine(
    node_postprocessors=[
        MetadataReplacementPostProcessor(target_metadata_key="window")
    ]
)
```

**优点：**

- 检索粒度极细，适合事实型问题；
- 返回窗口提供局部上下文，缓解指代和省略；
- 实现简单，不需要层级解析。

**缺点：**

- 窗口可能跨越主题边界；
- 不适合表格、代码、结构化条款；
- 窗口大小需要按文档类型调整；
- 存储窗口文本会增加索引体积。

**适用场景：** FAQ、对话、事实型问答、句子级知识库。

## 3.9 多向量与摘要索引

**原理。** 一个块可以有多个“表示”：原始文本、摘要、生成的假设问题、关键词。用摘要或问题建索引，命中后返回原始文本。这样可以用更贴近用户查询的语言去匹配，而不改变最终给模型的证据。

常见做法：

| 表示 | 建索引 | 返回 | 适合的查询 |
|---|---|---|---|
| 原始块 | 是 | 原始块 | 关键词、术语精确匹配 |
| 块摘要 | 是 | 原始块 | 概括型、主题型查询 |
| 生成问题 | 是 | 原始块 | 自然语言问句 |
| 关键词/实体 | 是（稀疏索引） | 原始块 | 专有名词、代码符号 |
| 多向量（ColBERT [14]） | Token 级向量 | 原始块 | 细粒度语义匹配 |

LangChain 的 `MultiVectorRetriever` 把“检索表示”和“原始文档”分开存储：向量库存摘要/问题的 embedding，docstore 存原始块，通过 ID 关联。

**优点：**

- 缓解查询与文档的词汇不匹配；
- 适合长文档、技术文档、摘要型问答；
- 不改变最终上下文，只改变检索入口。

**缺点：**

- 生成摘要/问题需要 LLM 成本；
- 索引体积和 embedding 调用量增加；
- 摘要可能失真，导致检索到错误原文；
- 需要维护表示与原文的映射。

**适用场景：** 长文档、术语密集的技术资料、用户提问方式与原文差异大的知识库。

## 3.10 上下文增强：Contextual Retrieval 与 Late Chunking

前面的大多数方法在“切”的层面做文章。上下文增强则在“嵌入”层面补上下文，解决“块本身语义不完整”的问题。

### 3.10.1 Contextual Retrieval

Anthropic 在 2024 年提出的 Contextual Retrieval [5] 方法：对每个块，用 LLM 结合整篇文档生成一段 50–100 Token 的上下文说明，拼在块前面，然后再做 embedding 和 BM25 索引。

例如原始块：

```text
公司收入增长了 3%，高于上一季度。
```

LLM 生成的上下文：

```text
本段来自 ACME 公司 2024 年 Q2 财报的“收入”章节，
讨论的是云服务业务收入，对比对象是 2024 年 Q1。
```

拼接后的索引文本：

```text
本段来自 ACME 公司 2024 年 Q2 财报的“收入”章节，
讨论的是云服务业务收入，对比对象是 2024 年 Q1。

公司收入增长了 3%，高于上一季度。
```

Anthropic 报告的结果（top-20 检索失败率，1 − recall@20）：

| 配置 | 失败率 | 相对下降 |
|---|---|---|
| baseline | 5.7% | — |
| 上下文 embedding | 3.7% | 35% |
| + 上下文 BM25 | 2.9% | 49% |
| + rerank | 1.9% | 67% |

这些是相对下降，且来自工程博客而非同行评审论文；在不同语料上绝对值会变化。成本方面，Anthropic 估计使用 prompt caching 后约为每百万文档 Token 1.02 美元（2024 年口径），实际价格随模型和缓存策略变化。

Prompt 的核心是让模型只输出“定位信息”，不要重写原文：

```text
<document>
{whole_document}
</document>

Here is the chunk we want to situate within the whole document:
<chunk>
{chunk}
</chunk>

Please give a short succinct context to situate this chunk within the
overall document for the purposes of improving search retrieval of the
chunk. Answer only with the succinct context and nothing else.
```

**优点：**

- 不改变原有分块，改造成本低；
- 能显著缓解“块内缺少实体/时间/章节信息”的问题；
- 对 BM25 和向量检索都有效；
- 与 rerank 叠加效果更好。

**缺点：**

- 索引期需要 LLM 调用，成本随文档量线性增长；
- 生成的上下文可能幻觉或引入错误信息；
- 需要缓存、批处理和失败重试；
- 块很多时，LLM 调用量可能不可接受。

### 3.10.2 Late Chunking

Late Chunking [4] 的思路更彻底：**先编码整篇文档，再切块池化。** 传统做法是“先切块，再分别编码”，每个块看不到其他块；Late Chunking 先用长上下文编码器处理完整文档，得到每个 Token 的上下文表示，然后按照块边界对 Token 向量做 mean pooling，得到块向量。

```text
传统：chunk → encoder → pooled vector
Late：document → encoder → token vectors → 按块边界 pool → chunk vectors
```

论文 [4] 在三个 embedding 模型和四个 BeIR 数据集上报告：以句子边界切分时，平均 nDCG@10 相对提升 3.63%（绝对提升 1.9 个点）；固定长度边界提升 3.46%（绝对 1.8）；语义边界提升 2.70%（绝对 1.5）。块越小，收益越明显。

**优点：**

- 不需要 LLM，索引成本低于 Contextual Retrieval；
- 每个块向量都包含文档级上下文；
- 对边界选择更鲁棒，固定切分也能获益。

**缺点：**

- 需要能输出 Token 级表示的长上下文 embedding 模型；
- 只返回单个 pooled vector 的 API 无法使用；
- 文档超过模型上下文窗口时需要分段处理；
- 需要自己实现池化和边界对齐。

**两者对比：**

| 维度 | Contextual Retrieval | Late Chunking |
|---|---|---|
| 上下文来源 | LLM 生成的文本 | 长上下文编码器的 Token 表示 |
| 索引成本 | LLM 调用 | 长文档编码 |
| 对模型的要求 | 任意 embedding 模型 | 支持 Token 级输出的长上下文模型 |
| 可解释性 | 高（能看到生成的上下文） | 低（隐式表示） |
| 适用场景 | 通用知识库、已有分块 | 有长上下文 embedding 能力的团队 |

## 3.11 树与图：RAPTOR 与 GraphRAG

**RAPTOR [6]。** 递归地对块做聚类和摘要，构建一棵自底向上的摘要树：

1. 把文档切成块并嵌入；
2. 对块做聚类；
3. 对每个簇生成摘要；
4. 把摘要再嵌入、再聚类、再摘要，直到根节点；
5. 检索时同时检索叶子块和摘要节点。

这样既能检索细节，也能检索跨段落的主题总结。RAPTOR 论文 [6] 报告在 QuALITY 基准上使用 GPT-4 时有约 20 个百分点的绝对准确率提升。代价是索引期需要大量 LLM 摘要调用，且摘要可能失真。

**GraphRAG [7]。** 从文档块中抽取实体和关系，构建知识图谱，再做社区检测和社区摘要。检索时可以用局部搜索（围绕实体）或全局搜索（社区摘要）回答多跳和全局性问题。

GraphRAG 对 chunking 有额外要求：

- 块要包含完整的实体提及和关系上下文，避免实体被切断；
- 需要 coreference resolution（代词消解），否则“它”“该公司”无法连到实体；
- 实体抽取的质量直接受块边界影响；
- 索引成本很高，适合高价值、关系密集的语料。

**适用场景：** 跨文档总结、多跳问答、关系分析、全局性“这份语料在讲什么”的问题。不适合作为普通事实型 RAG 的默认方案。

## 3.12 特殊模态的分块策略

| 模态 | 核心问题 | 基本策略 |
|---|---|---|
| 表格 | 表头与数据行分离、单位丢失 | 整表优先；超长按行组切，重复表头；保留标题、单位、脚注 |
| 代码 | 语法结构被切断、依赖丢失 | AST 切分；函数/类为单元；附带 import 和文件路径 |
| 图片/图表 | 文本检索无法表示视觉信息 | 图注 + OCR + 周围正文；多模态 embedding；保留页码/图号 |
| 公式 | 公式与解释分离 | 公式与环境保持原子；附带前后解释；LaTeX 原文 |
| 对话/转写 | 说话人、时间、上下文 | 按说话轮次/时间窗切；保留 speaker、timestamp；主题分段 |
| 幻灯片 | 要点碎片化、缺少上下文 | 单页或 2–3 页一组；标题 + 要点 + 备注；保留页码 |

这些策略在第五节会结合具体文档展开。

---

# 四、方法对比与选型

## 4.1 切分方法横向对比

| 方法 | 边界信号 | 索引成本 | 检索精度 | 上下文完整性 | 最适用 | 主要风险 |
|---|---|---|---|---|---|---|
| 固定长度 | Token/字符 | 低 | 中 | 低 | baseline、同质文本 | 切断结构 |
| 递归字符 | 分隔符 | 低 | 中高 | 中 | 无结构长文本 | 忽略结构 |
| 结构感知 | 标题/条款/AST | 中 | 高 | 高 | 技术文档、合同、代码 | 解析质量 |
| 句子/段落 | 标点/空行 | 低 | 高 | 低 | FAQ、新闻 | 指代缺失 |
| 命题 | LLM 改写 | 高 | 高 | 低 | 多跳事实 | 成本/失真 |
| 语义 | embedding 距离 | 中高 | 中高 | 中 | 叙事、访谈 | 阈值敏感 |
| LLM/Agentic | LLM 判断 | 高 | 高 | 中高 | 高价值叙事 | 不确定/成本 |

## 4.2 上下文策略横向对比

| 策略 | 检索单元 | 返回单元 | 额外成本 | 最适用 | 主要风险 |
|---|---|---|---|---|---|
| 扁平 | 块 | 块 | 无 | 简单问答 | 上下文不足 |
| 父子/层级 | 子块 | 父块 | 存储/映射 | 技术文档、论文 | 父块过大 |
| 句子窗口 | 句子 | 窗口 | 存储 | FAQ、事实问答 | 跨主题 |
| 多向量 | 摘要/问题 | 原文 | LLM/索引 | 长文档、术语密集 | 摘要失真 |
| 上下文检索 | 块 + LLM 上下文 | 块 | LLM 调用 | 通用知识库 | 成本/幻觉 |
| 延迟分块 | Token 级表示 | 块向量 | 长上下文编码 | 有长上下文模型 | 模型限制 |
| RAPTOR | 叶子 + 摘要 | 多层级 | LLM 摘要 | 全局总结 | 成本/失真 |
| GraphRAG | 实体/关系 | 子图/社区摘要 | LLM 抽取 | 多跳、关系型 | 成本/消歧 |

## 4.3 参数起点

下面是一组**起点**，不是通用最优值。实际值应在 golden set 上评估后确定。

| 场景 | chunk size | overlap | top-k | 上下文策略 |
|---|---|---|---|---|
| FAQ / 客服 | 256–384 | 0–10% | 3–5 | 扁平或句子窗口 |
| 技术文档 | 400–800 | 0–10% | 5–10 | 父子（节 → 段） |
| 合同/法规 | 条款 300–800 | 0 | 5–10 | 条款 → 父条 |
| 财报/表格 | 整表或行组 | 0 | 3–5 | 表格摘要 + 行组 |
| 源代码 | 函数 200–800 | 0 | 5–10 | 函数 → 类/文件 |
| 论文 | 小节 500–1000 | 0–10% | 5–10 | 小节 → 章节 |
| 网页/新闻 | 段落 300–600 | 0–10% | 5 | 扁平 |
| 对话/转写 | 轮次 200–500 | 10% | 5 | 句子窗口/时间窗 |
| 书籍/叙事 | 场景 500–1000 | 5–10% | 5–10 | 场景 → 章节，或 RAPTOR |

## 4.4 一个默认的生产方案

如果要从零搭一个 RAG 系统，可以按下面的顺序落地：

1. **先用结构解析器。** Markdown 用标题，PDF 用版面解析，HTML 用正文抽取，代码用 AST；
2. **按文档类型路由。** 不同文档走不同分块器，不要一套参数打天下；
3. **结构优先，递归兜底。** 先按最小完整小节切，超长再用递归/语义切；
4. **起始参数 512 Token、0–10% 重叠。** 用目标 embedding 模型的 tokenizer 计数；
5. **原子块不切。** 代码、表格、公式、引用块保持完整；
6. **每个块带面包屑和 metadata。** 标题路径、来源、页码、类型、权限；
7. **需要上下文就上父子块。** 子块 128–256，父块 512–1024；
8. **块内语义不完整就上上下文增强。** 优先 Contextual Retrieval；有长上下文 embedding 模型再考虑 Late Chunking；
9. **检索用混合 + 重排。** 向量 + BM25，召回 20–50 条，rerank 到 5–10 条；
10. **建 golden set，持续评估。** 不要凭感觉调参。

Wang 等人的系统实验 [13] 也表明，检索器、重排器和分块策略的组合效果，往往比单独优化某一个模块更重要。

---

# 五、不同文档类型的分块实战

这一节用具体例子说明：同一套原则，在不同文档上如何落地。每个例子包含文档特征、切分目标、推荐方法、示例和常见错误。

## 5.1 Markdown 技术文档

**文档特征。** 标题层级清晰，代码块、列表、表格、提示框多；同一节内可能既有说明又有示例；跨节引用常见。

**切分目标。** 保持“节”的完整性；代码块不被切断；每个块都知道自己属于哪一节；标题本身可被检索。

**推荐方法。** `MarkdownHeaderTextSplitter` 按标题分组 → 合并过小小节 → 超长小节用递归切分 → 代码块原子化 → 每个块加面包屑。

**示例。**

原始 Markdown：

````markdown
# 部署指南

## 3. 配置数据库

### 3.1 PostgreSQL 连接

生产环境建议使用连接池，并将最大连接数设置为 CPU 核数的 2–4 倍。

```yaml
database:
  host: db.internal
  port: 5432
  pool_size: 20
```

### 3.2 执行迁移

升级前先备份，然后执行：

```bash
alembic upgrade head
```
````

切分结果：

````text
chunk_id: deploy-guide::s3.1::p1
section_path: ["部署指南", "3. 配置数据库", "3.1 PostgreSQL 连接"]
content_type: prose+code
text:
# 部署指南 > 3. 配置数据库 > 3.1 PostgreSQL 连接

生产环境建议使用连接池，并将最大连接数设置为 CPU 核数的 2–4 倍。

```yaml
database:
  host: db.internal
  port: 5432
  pool_size: 20
```
````

````text
chunk_id: deploy-guide::s3.2::p1
section_path: ["部署指南", "3. 配置数据库", "3.2 执行迁移"]
content_type: prose+code
text:
# 部署指南 > 3. 配置数据库 > 3.2 执行迁移

升级前先备份，然后执行：

```bash
alembic upgrade head
```
````

**规则说明。**

- 代码围栏是原子块，不能从中间切开；如果代码超过大小上限，按顶层语句切，并在每段开头标注“代码续”和所属小节；
- 如果某节小于 80 Token，与相邻同级节合并，但 metadata 保留各自的 `section_path`；
- 如果某节超过 800 Token，按段落切分，每个块都带面包屑；
- 标题保留在正文开头，既利于 BM25，也利于模型理解。

**常见错误。** 把标题和正文切到两个块；把代码围栏切成两半；把多个不相关的小节合并成一个大块；丢掉 `section_path`，导致检索结果无法溯源。

## 5.2 PDF 学术论文

**文档特征。** 双栏排版、页眉页脚、公式、图表、脚注、参考文献；阅读顺序不是简单的从上到下；图表标题可能远离图表。

**切分目标。** 还原阅读顺序；按章节切分；表格、图注、公式保持完整；参考文献单独处理。

**推荐方法。** 用版面解析器（Docling、Unstructured、MinerU、Marker 等）抽取元素和阅读顺序 → 按章节标题分组 → 表格/图注/公式作为独立元素 → 参考文献单独集合。

**示例。**

解析后的元素：

```text
[Title] Late Chunking: Contextual Chunk Embeddings ...
[SectionHeader] 3 Method
[SectionHeader] 3.2 Late Chunking
[Paragraph] 与先切块再分别编码不同，late chunking 先让长上下文编码器
处理完整文档，再在 Token 级表示上按块边界做池化。
[Equation] ...
[TableCaption] Table 2: nDCG@10 on BeIR ...
[Table] ...
[FigureCaption] Figure 1: ...
[Footnote] ...
```

切分结果：

```text
chunk_id: paper-17::abstract::p1
section_path: ["Abstract"]
content_type: abstract
text:
[论文] Late Chunking: Contextual Chunk Embeddings Using Long-Context Embedding Models
[作者] ...
[摘要] ...
```

```text
chunk_id: paper-17::s3.2::p1
section_path: ["3 Method", "3.2 Late Chunking"]
page: 4
content_type: prose+equation
text:
[章节] 3 Method > 3.2 Late Chunking
[正文] 与先切块再分别编码不同，late chunking 先让长上下文编码器
处理完整文档，再在 Token 级表示上按块边界做池化。
[公式] ...
[脚注] ...
```

```text
chunk_id: paper-17::table2::p1
section_path: ["4 Experiments", "4.2 Results"]
page: 5
content_type: table
text:
[表 2] nDCG@10 on BeIR（单位：点）
| 模型 | SciFact | NFCorpus | FiQA | TREC-COVID |
|---|---|---|---|---|
| ... | ... | ... | ... | ... |
[脚注] ...
```

**规则说明。**

- 双栏论文必须按阅读顺序还原，不能先读左栏到底再读右栏；
- 页眉、页脚、页码、arXiv 水印在清洗阶段移除；
- 表格按整表切，保留表题、单位、脚注；跨页表格合并或按行组切并重复表头；
- 图注与图分开时，图注 chunk 保留图号、页码和图片引用；
- 参考文献单独索引或不索引，避免污染正文检索；
- 公式与前后解释保持在同一块，或至少在 metadata 中互相引用。

**常见错误。** 双栏顺序错乱；把脚注混进正文；表格被切成只有数据行没有表头；参考文献被当成正文召回；图注与图分离后无法回答“图 3 说明了什么”。

## 5.3 法律法规与合同

**文档特征。** 编/章/节/条/款/项层级严格；定义条款、交叉引用、“但书”、附件多；一个条款可能同时包含义务、条件、例外和违约后果。

**切分目标。** 保持条款完整；不把“但书”与主句分开；保留条款号和定义；支持交叉引用扩展。

**推荐方法。** 按“条”切分；条款过长时按“款/项”切，但主句与但书必须同块；定义条款单独建索引；metadata 记录条款号、定义术语、交叉引用。

**示例。**

原文：

```text
第五条 付款
5.1 甲方应在本合同生效后 10 个工作日内支付首付款。
5.2 乙方应在收到首付款后 30 日内完成交付；逾期交付的，每逾期一日，
按合同总价的 0.5% 向甲方支付违约金，但累计不超过合同总价的 10%。
5.3 本合同所称“交付”，是指乙方将全部设备运抵甲方指定地点并经甲方验收合格。
```

切分结果：

```text
chunk_id: contract-9::art5::cl5.2
section_path: ["第五条 付款", "5.2 交付期限与违约金"]
content_type: clause
metadata:
  contract_id: HT-2025-009
  article_no: 5
  clause_no: 5.2
  defined_terms: ["交付"]
  references: ["5.3"]
text:
[合同] 设备采购合同（合同编号：HT-2025-009）
[条款] 第五条 付款 > 5.2 交付期限与违约金
[正文] 乙方应在收到首付款后 30 日内完成交付；逾期交付的，每逾期一日，
按合同总价的 0.5% 向甲方支付违约金，但累计不超过合同总价的 10%。

context_text:
[关联定义] “交付”：乙方将全部设备运抵甲方指定地点并经甲方验收合格（第 5.3 条）。
```

**规则说明。**

- “但累计不超过合同总价的 10%”是但书，必须与违约金主句同块；
- 定义条款单独建一个“定义索引”，检索到含定义术语的条款时，可以把定义作为 `context_text` 附加，而不改变原文；
- 交叉引用（“见第 8.2 条”）写入 metadata，检索时可选择扩展召回；
- 如果一条超过 800 Token，按款切分，但每块都带条标题和合同标识；
- 合同版本、生效日期、适用法域写入 metadata，避免新旧版本混检。

**常见错误。** 把但书切到下一块；定义与使用定义的条款分离；附件和正文混在一起；新旧版本同时入库；忽略“本合同所称……”这类定义句。

## 5.4 财报、表格与 10-K

**文档特征。** 章节 + 表格 + 脚注；表格有单位、币种、期间、同比/环比；跨页表格常见；数字密集，切错一行就可能答错。

**切分目标。** 表格完整；表头与数据行不分离；单位、期间、脚注不丢失；支持“整表总结”和“单行查询”两种粒度。

**推荐方法。** 表格作为原子块；超长表格按行组切分，每组重复表头；为每张表生成一个摘要块；行级查询可以建“表头 + 单行”的小块。

**示例。**

原始表格：

```markdown
表 4：按业务分部划分的收入（单位：百万美元）
| 分部 | 2023 | 2024 | 2025 |
|---|---|---|---|
| 云服务 | 12,400 | 15,800 | 19,200 |
| 广告 | 8,100 | 9,300 | 10,050 |
| 硬件 | 3,200 | 2,900 | 2,600 |
| 合计 | 23,700 | 28,000 | 31,850 |
```

切分结果：

```text
chunk_id: ar2025::item7::table4
section_path: ["Item 7. Management's Discussion", "收入", "按业务分部"]
content_type: table
metadata:
  table_id: table4
  unit: 百万美元
  scale: million
  currency: USD
  fiscal_year: 2025
  period_end: 2025-12-31
  row_count: 4
text:
[文档] 2025 年年度报告（10-K）
[章节] Item 7 > 收入 > 按业务分部
[表 4] 按业务分部划分的收入（单位：百万美元；财年截至 12 月 31 日）
| 分部 | 2023 | 2024 | 2025 |
|---|---|---|---|
| 云服务 | 12,400 | 15,800 | 19,200 |
| 广告 | 8,100 | 9,300 | 10,050 |
| 硬件 | 3,200 | 2,900 | 2,600 |
| 合计 | 23,700 | 28,000 | 31,850 |
[脚注] 云服务收入包含...
```

**规则说明。**

- 整表小于约 600 Token 时保持原子；超过时按 20 行一组切分，每组重复列头、表题、单位；
- 为每张表生成一个 100–200 Token 的摘要块，回答“2025 年各分部收入趋势”这类全局问题；
- 行级查询可以建“表题 + 列头 + 单行”的块，但必须保留列头；
- 数字保留原始格式和单位，不要在分块阶段做单位换算；
- 脚注与表格同块或通过 `table_id` 关联；
- 跨页表格先合并再切，避免同一张表被拆成两个互不相关的块。

**常见错误。** 表头和数据行分家；单位丢失；负号、百分号、括号负数被清洗掉；脚注被当成正文；同比/环比列被误读；同一张表跨页后重复建索引。

## 5.5 源代码

**文档特征。** 语法结构严格；函数、类、方法、import、docstring、注释、装饰器；调用关系和依赖关系重要；代码块不能随便按行切。

**切分目标。** 保持语法单元完整；每个块能独立理解；保留文件路径、import、类上下文；支持按符号检索。

**推荐方法。** 用 AST（Python `ast`、tree-sitter）按模块/类/函数/方法切分；每个块附带文件路径、符号名、起止行、import、docstring；超长函数按逻辑块切分并保留函数签名。

**示例。**

原始代码：

```python
# rag/retriever.py
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    chunk_id: str
    score: float

class Retriever:
    def __init__(self, index, top_k=5):
        self.index = index
        self.top_k = top_k

    def search(self, query: str) -> list[SearchResult]:
        ...
```

切分结果：

```text
chunk_id: repo-1::rag/retriever.py::module
metadata:
  repo: acme/rag
  path: rag/retriever.py
  language: python
  symbol_type: module
  start_line: 1
  end_line: 10
text:
# file: rag/retriever.py
import logging
from dataclasses import dataclass

logger = logging.getLogger(__name__)

@dataclass
class SearchResult:
    chunk_id: str
    score: float
```

```text
chunk_id: repo-1::rag/retriever.py::Retriever.search
metadata:
  repo: acme/rag
  path: rag/retriever.py
  language: python
  symbol: Retriever.search
  symbol_type: method
  start_line: 17
  end_line: 34
  imports: ["logging", "dataclasses.dataclass"]
text:
# file: rag/retriever.py
# symbol: Retriever.search
# lines: 18-34
import logging
from dataclasses import dataclass

class Retriever:
    def __init__(self, index, top_k=5):
        self.index = index
        self.top_k = top_k

    def search(self, query: str) -> list[SearchResult]:
        ...
```

**规则说明。**

- 函数/方法是最小单元，不能从函数体中间切；
- 每个块都带文件路径和 import，否则模型不知道 `SearchResult` 是什么；
- 类太大时，按方法切分，每个方法块带类签名和类级 docstring；
- 超长函数按逻辑块切分，每块带函数签名和“第 x/y 段”标记；
- 装饰器、类型注解、docstring 与函数同块；
- metadata 记录 commit、分支、语言、符号类型，便于增量更新和引用。

**常见错误。** 按行数硬切函数；import 被切到另一个块；类方法和类定义分离；把测试代码和生产代码混在一起；notebook 的 cell 顺序丢失；生成代码或压缩代码没有特殊处理。

## 5.6 HTML 网页与新闻

**文档特征。** 导航、广告、评论、推荐位等噪声多；正文有标题、作者、日期、章节；页面可能动态渲染；同一内容可能被多个站点转载。

**切分目标。** 只保留正文；按标题/段落切分；保留标题、作者、发布时间、来源 URL；去除导航和广告。

**推荐方法。** 用 Readability、trafilatura、BeautifulSoup 等抽取正文 → 按 `h1`–`h3` 分组 → 段落递归切分 → 元数据记录 canonical URL、作者、发布时间、站点。

**示例。**

原始 HTML（简化）：

```html
<article>
  <h1>如何选择向量数据库</h1>
  <p class="byline">作者：张三 · 2025-11-20</p>
  <h2>背景</h2>
  <p>随着 RAG 应用增多，向量数据库的选型成为...</p>
  <h2>关键指标</h2>
  <p>延迟、召回率、过滤能力、运维成本是四个核心指标...</p>
  <aside>相关推荐：...</aside>
</article>
```

切分结果：

```text
chunk_id: web-88::s-key-metrics::p1
section_path: ["如何选择向量数据库", "关键指标"]
metadata:
  url: https://example.com/vector-db
  author: 张三
  published_at: 2025-11-20
  site: example.com
  content_type: article
text:
[标题] 如何选择向量数据库
[作者] 张三 · 2025-11-20
[章节] 关键指标
[正文] 延迟、召回率、过滤能力、运维成本是四个核心指标...
```

**规则说明。**

- 导航、广告、评论、相关推荐、页脚在清洗阶段移除；
- 标题、作者、日期保留在每个块或至少保留在 metadata；
- 动态渲染页面用无头浏览器或预渲染，不要只抓 HTML 骨架；
- 同一内容多个 URL 时，用 canonical URL 去重；
- 付费墙/登录墙内容要标记，避免把摘要当全文。

**常见错误。** 把导航和广告当正文；标题与正文分离；评论区被当成文章内容；转载内容重复入库；发布时间丢失，导致时效性问题无法回答。

## 5.7 FAQ 与客服对话

**文档特征。** 一问一答，长度短，问题措辞多样；答案可能依赖产品/版本；多轮对话中上下文重要；存在大量相似问题和过期答案。

**切分目标。** 一问一答为一个块；问题保留在答案前面；记录产品、版本、更新时间；多轮对话保留必要上下文。

**推荐方法。** 按 Q/A 对切分；答案过长时按步骤切分，但每段重复问题；metadata 记录 intent、product、version、updated_at；多轮对话按会话切分或按主题窗口切分。

**示例。**

原始 FAQ：

```text
Q: 如何重置密码？
A: 在登录页点击“忘记密码”，输入注册邮箱，系统会发送重置链接。
   链接 30 分钟内有效。如果未收到邮件，请检查垃圾邮件箱。

Q: 支持哪些浏览器？
A: 支持 Chrome 100+、Edge 100+、Safari 15+、Firefox 100+。
```

切分结果：

```text
chunk_id: faq-3::reset-password
metadata:
  product: 云盘企业版
  version: v3.2+
  intent: account.reset_password
  updated_at: 2025-10-01
text:
[产品] 云盘企业版 v3.2+
[问题] 如何重置密码？
[答案] 在登录页点击“忘记密码”，输入注册邮箱，系统会发送重置链接。
链接 30 分钟内有效。如果未收到邮件，请检查垃圾邮件箱。
```

**规则说明。**

- 一个问题一个块，不要把多个 Q/A 混在一起；
- 答案超过 400 Token 时，按步骤切分，每个块重复问题；
- 记录适用版本，检索时优先返回当前版本；
- 多轮对话按会话 ID 和时间窗切分，保留必要的上一轮问题；
- 相似问题可以合并为一个 canonical 块，其他问法作为“别名问题”建索引。

**常见错误。** 问题和答案分开；多个问题混块；过期答案与新答案同时返回；多轮对话只取最后一轮，丢失上下文；把用户隐私信息写入索引。

## 5.8 邮件线程

**文档特征。** 一封邮件包含头部（From/To/Subject/Date）、正文、引用回复、签名、附件；线程有回复关系；同一内容在引用中重复出现。

**切分目标。** 每封邮件一个块；去除引用重复；保留线程关系；附件内容单独处理。

**推荐方法。** 按邮件消息切分；解析并剥离引用文本，放入 `quoted_context`；记录 `thread_id`、`message_id`、`in_reply_to`；为长线程生成线程摘要块。

**示例。**

原始邮件：

```text
From: alice@example.com
To: bob@example.com
Subject: Re: Q3 预算
Date: 2025-09-12 10:04

我同意把云服务预算上调 15%，但硬件采购需要再讨论。
另外，市场部的差旅预算应该压缩。

> On 2025-09-11 18:20, bob@example.com wrote:
> 我建议云服务预算上调 20%，硬件采购维持不变。
```

切分结果：

```text
chunk_id: thread-882::msg-3
metadata:
  thread_id: thread-882
  message_id: msg-3
  in_reply_to: msg-2
  from: alice@example.com
  to: bob@example.com
  subject: Re: Q3 预算
  date: 2025-09-12T10:04:00
text:
[线程] Q3 预算
[邮件] 2025-09-12 10:04，Alice → Bob
[主题] Re: Q3 预算
[正文] 我同意把云服务预算上调 15%，但硬件采购需要再讨论。
另外，市场部的差旅预算应该压缩。
[引用摘要] 上一封邮件：Bob 建议云服务预算上调 20%，硬件采购维持不变。
```

**规则说明。**

- 引用文本不要重复建索引，只保留摘要或 `quoted_context`；
- 线程摘要块用于回答“这个线程最后决定了什么”；
- 附件单独解析，metadata 记录 `parent_message_id`；
- 签名、免责声明、HTML 样式在清洗阶段移除；
- 隐私信息（邮箱、电话）按合规要求脱敏。

**常见错误。** 引用内容导致同一信息重复召回；只索引最新邮件，丢失决策背景；附件内容不可检索；时间顺序错乱；把签名当正文。

## 5.9 PPT 与会议纪要

**文档特征。** 幻灯片以标题 + 要点 + 备注为主，单页信息量小、上下文弱；会议纪要有说话人、时间戳、决议、待办；ASR 转写有错字和口语化表达。

**切分目标。** 幻灯片按页或按主题分组，保留页码和标题；会议按话题/时间窗切分，保留说话人和时间；抽取决议和待办。

**推荐方法。**

- PPT：单页一块，或 2–3 页相关幻灯片一组；正文 = 标题 + 要点 + 备注；metadata 记录 deck、slide_no、section；
- 会议：按说话轮次或时间窗切分；按主题分段；为决议/待办单独建块；metadata 记录 meeting_id、speaker、timestamp。

**示例（会议纪要）：**

```text
chunk_id: meeting-55::topic-2::00:12:30
metadata:
  meeting_id: meeting-55
  date: 2025-11-20
  topic: 检索质量
  start: 00:12:30
  end: 00:15:10
  speakers: ["张三", "李四"]
text:
[会议] 2025-11-20 产品周会
[话题] 检索质量
[时间] 00:12:30–00:15:10
[发言] 张三：当前 chunk size 统一 512，合同类文档的条款经常被切断。
[发言] 李四：建议按文档类型路由，合同走条款级切分。
[决议] 下个迭代按文档类型拆分分块策略。
[待办] 张三：整理合同分块规则，11 月 27 日前提交。
```

**规则说明。**

- 幻灯片要点往往不完整，必须带标题和备注；
- 会议转写按话题切分，不要按固定 5 分钟硬切；
- 决议和待办单独建块，便于任务型检索；
- 保留时间戳，支持“什么时候决定的”这类问题；
- ASR 错字在清洗阶段做术语替换，但保留原始文本以便追溯。

**常见错误。** 单页幻灯片信息太少无法检索；要点脱离标题；会议按固定时间切分导致话题断裂；说话人识别错误；待办没有负责人和截止时间。

## 5.10 书籍与长叙事

**文档特征。** 章节长、叙事连续、人物和指代多、主题边界不明显；章节可能上万字；对话和场景切换频繁。

**切分目标。** 保持章节/场景完整；保留人物和情节上下文；支持章节级和场景级检索；支持全局总结。

**推荐方法。** 按章节切分；章节过长时按场景/主题切分（语义或 LLM 分块）；metadata 记录书名、章节、人物、时间线；全局问题用 RAPTOR 或章节摘要。

**示例。**

```text
chunk_id: book-7::part2-ch7::scene3
metadata:
  book: 示例小说
  part: 第二部
  chapter: 第 7 章
  scene: 3
  characters: ["林默", "周岚"]
  timeline: "第三天傍晚"
text:
[书籍] 示例小说
[章节] 第二部 > 第 7 章 > 场景 3
[人物] 林默、周岚
[时间] 第三天傍晚
[正文] 林默推开门时，周岚正站在窗前...
```

**规则说明。**

- 章节是天然边界，优先按章节切；
- 章节过长时，用语义分块或 LumberChunker 找场景边界；
- 人物别名、代词消解写入 metadata 或做 coreference；
- 全局总结、人物关系问题用 RAPTOR/GraphRAG 或章节摘要；
- 对话密集的段落不要按句子切得太碎。

**常见错误。** 按固定长度切断章节；场景切换处没有边界；人物别名导致检索不到；对话脱离上下文；全局问题只召回零散片段。

## 5.11 文档类型对照表

| 文档类型 | 主要结构信号 | 切分单元 | 上下文策略 | 关键 metadata |
|---|---|---|---|---|
| Markdown 技术文档 | 标题、代码围栏 | 最小完整小节 | 节 → 段父子 | section_path、content_type |
| PDF 论文 | 版面、章节、图表 | 小节/表格/图注 | 小节 → 章节 | page、section_path、table_id |
| 合同/法规 | 条款号、定义、但书 | 条款 | 条款 → 父条 | article_no、clause_no、defined_terms |
| 财报/10-K | Item、报表、脚注 | 整表/行组 | 表格摘要 + 行组 | table_id、unit、period |
| 源代码 | AST、符号 | 函数/类/模块 | 函数 → 类/文件 | path、symbol、start_line |
| 网页/新闻 | DOM、标题 | 段落/小节 | 扁平 | url、author、published_at |
| FAQ/客服 | Q/A 对、会话 | 单 Q/A | 句子窗口 | product、version、intent |
| 邮件线程 | 邮件头、引用 | 单封邮件 | 线程摘要 | thread_id、message_id、date |
| PPT/会议 | 幻灯片、说话人、时间 | 单页/话题 | 页组/时间窗 | slide_no、speaker、timestamp |
| 书籍/叙事 | 章节、场景 | 章节/场景 | 章节 → 场景，RAPTOR | book、chapter、characters |

---

# 六、工程实现

## 6.1 处理流水线

一个可维护的分块流水线应该把“解析、路由、切分、富化、校验”分开：

```text
原始文件
  → 解析（PDF/DOCX/HTML/Markdown/代码）
  → 清洗（去页眉页脚、导航、广告、签名）
  → 文档类型路由
  → 结构感知切分
  → 超长/过小后处理
  → metadata 富化
  → 质量校验
  → embedding
  → 索引
```

每一步都要可重放、可版本化。尤其是解析和切分，应该保存中间结果，否则出了问题无法定位是解析错了还是切分错了。

## 6.2 Metadata schema

建议至少包含以下字段：

| 字段 | 类型 | 说明 |
|---|---|---|
| doc_id | string | 文档稳定 ID |
| chunk_id | string | 块稳定 ID（内容哈希 + 位置） |
| source_uri | string | 原始文件/URL |
| title | string | 文档标题 |
| section_path | list[string] | 标题/条款层级 |
| page | int/null | PDF 页码 |
| bbox | list[float]/null | 版面坐标 |
| content_type | enum | prose/table/code/figure/transcript/qa |
| language | string | 语言 |
| created_at | datetime | 文档创建时间 |
| updated_at | datetime | 文档更新时间 |
| version | string | 文档版本 |
| acl | list[string] | 访问控制标签 |
| content_hash | string | 块内容哈希 |

按文档类型追加：

- 表格：`table_id`、`unit`、`currency`、`period`、`row_range`；
- 代码：`repo`、`path`、`symbol`、`symbol_type`、`start_line`、`end_line`、`commit`；
- 合同：`contract_id`、`article_no`、`clause_no`、`defined_terms`、`references`；
- 会议：`meeting_id`、`speaker`、`timestamp`、`topic`；
- 网页：`url`、`author`、`published_at`、`canonical_url`。

metadata 不是“有就行”，它直接影响检索质量：按 `section_path` 过滤、按 `version` 去旧、按 `acl` 做权限、按 `content_type` 路由到不同检索器。

## 6.3 统一 Chunk 数据结构

```python
from dataclasses import dataclass, field
from typing import Optional

@dataclass
class Chunk:
    chunk_id: str
    doc_id: str
    text: str
    metadata: dict = field(default_factory=dict)
    context_text: Optional[str] = None   # 供 embedding/BM25 的增强文本
    parent_id: Optional[str] = None
    prev_id: Optional[str] = None
    next_id: Optional[str] = None
```

`text` 是最终给模型的原文；`context_text` 是用于检索的增强文本（如 Contextual Retrieval 生成的上下文 + 原文）；两者分开，避免把生成内容当成证据交给模型。

## 6.4 代码示例

### 6.4.1 按 Token 计数

```python
import tiktoken

enc = tiktoken.get_encoding("cl100k_base")

def count_tokens(text: str) -> int:
    return len(enc.encode(text))
```

注意：这里用的是 `cl100k_base`，实际应与 embedding 模型 tokenizer 对齐。中文场景下，不同 tokenizer 的 Token/字符比差异可能很大。

### 6.4.2 Markdown 结构感知 + 递归兜底

```python
from langchain_text_splitters import (
    MarkdownHeaderTextSplitter,
    RecursiveCharacterTextSplitter,
)

def split_markdown(markdown_text: str, count_tokens):
    headers = [("#", "h1"), ("##", "h2"), ("###", "h3")]
    md_splitter = MarkdownHeaderTextSplitter(
        headers_to_split_on=headers,
        strip_headers=False,
    )
    sections = md_splitter.split_text(markdown_text)

    recursive = RecursiveCharacterTextSplitter(
        chunk_size=600,
        chunk_overlap=0,
        length_function=count_tokens,
        separators=["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""],
    )
    chunks = recursive.split_documents(sections)
    # 实际使用时把 metadata 中的 h1/h2/h3 拼成面包屑，写入 text 开头
    return chunks
```

### 6.4.3 代码 AST 切分

```python
import ast

def split_python(source: str, path: str):
    tree = ast.parse(source)
    header = []
    for node in tree.body:
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            header.append(ast.get_source_segment(source, node))

    chunks = []
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            body = ast.get_source_segment(source, node)
            chunks.append({
                "path": path,
                "symbol": node.name,
                "symbol_type": type(node).__name__,
                "start_line": node.lineno,
                "end_line": node.end_lineno,
                "text": "\n".join(header) + "\n\n" + body,
            })
    return chunks
```

生产环境建议用 tree-sitter 支持多语言，并处理装饰器、嵌套类、超长函数和语法错误。

### 6.4.4 表格序列化

```python
def table_to_markdown(title: str, headers: list[str], rows: list[list[str]],
                      unit: str = "") -> str:
    lines = [f"[表格] {title}（单位：{unit}）"] if unit else [f"[表格] {title}"]
    lines.append("| " + " | ".join(headers) + " |")
    lines.append("|" + "|".join(["---"] * len(headers)) + "|")
    for row in rows:
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)
```

表格块应保留标题、列头、单位、脚注；不要把单元格拆开，也不要在分块阶段做单位换算。

### 6.4.5 Contextual Retrieval 富化

```python
CONTEXT_PROMPT = """<document>
{whole_document}
</document>

Here is the chunk we want to situate within the whole document:
<chunk>
{chunk}
</chunk>

Please give a short succinct context to situate this chunk within the
overall document for the purposes of improving search retrieval of the
chunk. Answer only with the succinct context and nothing else."""

def contextualize(llm, whole_document: str, chunk: str) -> str:
    context = llm(
        CONTEXT_PROMPT.format(whole_document=whole_document, chunk=chunk)
    )
    return context.strip() + "\n\n" + chunk
```

`contextualize` 的结果用于 embedding 和 BM25；最终给模型的 `text` 仍然保留原文，避免生成上下文被当作证据。

## 6.5 增量更新

分块系统最容易出问题的地方不是首次入库，而是更新：

1. **稳定 ID。** `chunk_id` 应由 `doc_id + section_path + 内容哈希` 生成，避免章节重新编号导致全量重建；
2. **内容哈希。** 每个块保存 `content_hash`，更新时只重新嵌入变化的块；
3. **删除墓碑。** 文档删除或章节移除时，显式删除对应块，避免残留；
4. **版本字段。** 同一文档多版本共存时，检索默认过滤旧版本；
5. **父子关系重建。** 父块变化时，子块的 `parent_id` 要同步更新；
6. **索引双写。** 大版本更新可以双写新旧索引，验证后再切换。

## 6.6 质量检查

分块后至少跑以下检查：

| 检查项 | 目的 | 失败处理 |
|---|---|---|
| 空块/极短块 | 避免无意义索引 | 合并或丢弃 |
| 超长块 | 避免超出 embedding 窗口 | 二次切分 |
| 标题孤立 | 标题与正文分离 | 合并到下一块 |
| 代码围栏未闭合 | 代码块被切断 | 修复或标记 |
| 表格缺表头 | 数据无法解释 | 补表头或整表重切 |
| 重复块比例 | 重叠/引用导致冗余 | 去重 |
| 元数据缺失 | 无法过滤/溯源 | 回填或告警 |
| 语言识别异常 | 多语言混块 | 按语言切分 |
| PII/敏感信息 | 合规 | 脱敏或隔离 |

## 6.7 评估 harness

一个评估流程的伪代码（省略了索引构建和指标实现）：

```python
def evaluate_chunker(chunker, docs, qa_pairs, retriever, k=5):
    # 每个分块策略只建一次索引
    chunks = []
    for doc_id, text in docs.items():
        chunks.extend(chunker(doc_id, text))
    index = build_index(chunks)

    results = []
    for qa in qa_pairs:
        hits = retriever.search(index, qa["question"], top_k=k)
        gold = qa["gold_span"]
        recall = any(overlap(hit.span, gold) for hit in hits)
        results.append({
            "query_type": qa["query_type"],
            "recall_at_k": recall,
            "retrieved_tokens": sum(hit.token_count for hit in hits),
        })
    return aggregate_by_type(results)
```

真实评估要比这复杂：需要缓存索引、复用 embedding、做置信区间、分层统计。但核心逻辑就是：**固定检索器和生成器，只改变分块策略，看证据级召回和 Token 效率如何变化。**

---

# 七、常见误区

**1. 所有文档用同一套参数。** FAQ、合同、代码、财报的结构差异巨大，一套 512/20% 不可能同时最优。按文档类型路由，至少区分“结构化”和“非结构化”。

**2. 默认加 20% 重叠。** 重叠会放大索引和检索冗余。Chroma 的评测 [11] 在其设置下发现无重叠表现很好；只有在边界无法确定时才用 5%–15% 兜底。

**3. 认为语义分块一定更好。** 语义分块的成本高、阈值敏感，收益依赖语料。结构清晰的文档优先用结构，不要为了“先进”而增加成本。

**4. 认为块越小越精确。** 小块提高检索精度，但会丢失定义、表头、代码依赖和跨句推理。小块 + 父块/窗口才是完整方案。

**5. 忽略 embedding 模型的有效窗口。** 模型支持 8192 Token 不等于 8192 Token 的块检索效果更好。块大小应通过评估确定，而不是贴着最大长度设。

**6. 按字符数而不是 Token 数。** 中文、英文、代码的字符/Token 比例差异很大。按字符设 512，实际可能是 100–600 Token，跨语言时完全不可控。

**7. 把表格和代码当普通文本。** 表格切断表头就失去意义，代码切断函数就失去语法。它们需要原子化处理和专门的 metadata。

**8. 不保留标题层级和页码。** 没有 `section_path` 就无法过滤、引用和调试；没有页码就无法溯源。metadata 是分块系统的一半。

**9. 切完不做质量检查。** 空块、超长块、断代码、缺表头、重复块都会悄悄进入索引，等到线上答错才发现。

**10. 只评估文档级召回。** 文档召回不等于证据召回。要标注 gold evidence span，评估块级/Token 级覆盖。

**11. 更新时全量重建。** 全量重建成本高、切换风险大。用内容哈希和稳定 ID 做增量更新。

**12. 把 chunking 和检索/重排割裂。** 分块、embedding、检索、rerank 是一个联合系统。块大小变化后，top-k、rerank 模型和上下文组装都要重新评估。

**13. 认为长上下文模型可以替代 chunking。** 长上下文解决“一次能看多少”，不解决“如何低成本地找到相关证据”“如何引用溯源”“如何增量更新”。RAG 和长上下文是互补关系。

**14. 中文按空格或英文标点切分。** 中文没有空格，句号是全角，还有引号、省略号、破折号。直接用英文分隔符会切出大量碎块。

---

# 八、趋势

**结构解析正在成为分块的前置能力。** Docling、MinerU、Marker、Unstructured 等工具把 PDF/版面解析做得越来越好，分块器可以直接消费“标题、段落、表格、图注、阅读顺序”等结构化元素。未来分块的质量差距，很大一部分会来自解析质量。

**上下文增强正在下沉到 embedding 层。** Contextual Retrieval 在索引前拼上下文，Late Chunking 在编码时保留全文上下文，Voyage 等模型开始提供“上下文感知的块嵌入”。分块不再只是“切文本”，而是“如何为块生成一个有上下文的表示”。

**多粒度检索成为默认。** 单一粒度很难同时满足事实型和总结型查询。父子块、句子窗口、多向量、RAPTOR 的共同思路是：检索和返回用不同粒度。未来更多系统会默认建多粒度索引。

**动态/查询自适应分块。** 与其在索引期固定一种粒度，不如在查询期根据问题类型选择粒度：事实型查小块，总结型查父块/摘要，多跳型走图。已经有一些研究和产品在探索“按查询动态合并/展开块”。

**Agentic 分块从研究走向工程。** LLM 判断边界、生成命题、抽取实体，效果上限高但成本也高。更现实的形态是“规则/结构先切，LLM 只处理疑难段落”，并配合缓存、校验和回退。

**多模态分块。** 文档不只是文本：表格、图表、扫描件、幻灯片、视频转写都需要分块。多模态 embedding 和“文本 + 图像 + 版面”联合索引会逐渐普及。

**评估标准化。** 分块评估长期缺乏统一基准。近两年的综述和系统评测开始强调证据级召回、Token 效率和跨语料泛化；未来会出现更多可复现的 chunking benchmark。

---

# 九、总结：一个可执行的默认方案

如果只记一件事：**chunk 同时是检索单元和上下文单元，最好的系统会把两者解耦。**

一个可执行的默认方案：

1. **解析结构。** Markdown 用标题，PDF 用版面解析，HTML 用正文抽取，代码用 AST；
2. **按文档类型路由。** 不要一套参数打天下；
3. **结构优先，递归兜底。** 先按最小完整小节切，超长再用递归/语义；
4. **起始参数 512 Token、0–10% 重叠。** 用目标 embedding 模型的 tokenizer 计数；
5. **原子块不切。** 表格、代码、公式、引用块保持完整；
6. **每个块带面包屑和 metadata。** 标题路径、页码、来源、类型、权限、版本；
7. **需要上下文就上父子块。** 子块 128–256，父块 512–1024；
8. **块内语义不完整就上上下文增强。** 优先 Contextual Retrieval；有长上下文 embedding 模型再考虑 Late Chunking；
9. **检索用混合 + 重排。** 向量 + BM25，召回 20–50 条，rerank 到 5–10 条；
10. **建 golden set，持续评估。** 看证据级召回、上下文充分性、Token 效率和成本，而不是只看几个例子。

分块没有“最佳实践”，只有“在你的文档、查询和预算下的最佳权衡”。把结构信号用足，把上下文策略用对，把评估做扎实，chunking 就从“预处理细节”变成了 RAG 系统真正的质量杠杆。

---

# 参考文献

1. Lewis, P., Perez, E., Piktus, A., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. arXiv:2005.11401.
2. Gao, Y., Xiong, Y., Gao, X., et al. Retrieval-Augmented Generation for Large Language Models: A Survey. arXiv:2312.10997, 2023.
3. Chen, T., Wang, H., Chen, S., et al. Dense X Retrieval: What Retrieval Granularity Should We Use? EMNLP 2023. arXiv:2312.06648.
4. Günther, M., Mohr, I., Williams, D. J., Wang, B., Xiao, H. Late Chunking: Contextual Chunk Embeddings Using Long-Context Embedding Models. arXiv:2409.04701, 2024.
5. Anthropic. Introducing Contextual Retrieval. 2024-09-19. https://www.anthropic.com/engineering/contextual-retrieval
6. Sarthi, P., Abdullah, S., Tuli, A., Khanna, S., Goldie, A., Manning, C. D. RAPTOR: Recursive Abstractive Processing for Tree-Organized Retrieval. ICLR 2024. arXiv:2401.18059.
7. Edge, D., Trinh, H., Cheng, N., et al. From Local to Global: A Graph RAG Approach to Query-Focused Summarization. arXiv:2404.16130, 2024.
8. Liu, N. F., Lin, K., Hewitt, J., et al. Lost in the Middle: How Language Models Use Long Contexts. TACL 2024. arXiv:2307.03172.
9. Qu, R., Tu, R., Bao, F. S. Is Semantic Chunking Worth the Computational Cost? Findings of NAACL 2025. arXiv:2410.13070.
10. Duarte, A. V., Marques, J., Graça, M., Freire, M., Li, L., Oliveira, A. LumberChunker: Long-Form Narrative Document Segmentation. Findings of EMNLP 2024. arXiv:2406.17526.
11. Smith, B., Troynikov, A. Evaluating Chunking Strategies for Retrieval. Chroma Technical Report, 2024. https://research.trychroma.com/evaluating-chunking
12. Es, S., James, J., Espinosa-Anke, L., Schockaert, S. RAGAS: Automated Evaluation of Retrieval Augmented Generation. EACL 2024 Demo. arXiv:2309.15217.
13. Wang, X., Wang, Z., Gao, X., et al. Searching for Best Practices in Retrieval-Augmented Generation. EMNLP 2024. arXiv:2407.01219.
14. Khattab, O., Zaharia, M. ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. SIGIR 2020. arXiv:2004.12832.
