# T5 论文精读：一个“文本到文本”框架，如何把迁移学习拆开重装

> 逐节拆解 2019 年 Google 论文 Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer
>
> 适合读者：熟悉 Transformer 与 BERT/GPT 的预训练范式，想知道 T5 到底做了什么、哪些结论站得住的人

2019 年的 NLP 迁移学习，是一个方法快速膨胀、却很难横向比较的局面。BERT 用掩码语言模型做双向编码，GPT 用因果语言模型做生成，XLNet 换排列语言模型，RoBERTa 调数据与训练细节，ALBERT 改参数共享，MASS、BART、SpanBERT 又各自改去噪目标。每个工作都在自己的设定里刷新分数，但它们的预训练目标、模型架构、数据、微调方式同时不同，很难说清到底是哪一项带来了收益。

T5 的起点不是再提一个新目标，而是先把“比较”这件事本身做成实验。它把**所有文本任务统一成“文本进、文本出”**，于是预训练、微调、解码可以共用同一套流程；然后在这个统一框架里，一次只改一个因素，系统地比较架构、预训练目标、数据、训练策略和规模。最后把结论叠加起来，用 11B 参数在 24 项任务中的 18 项上刷新 SOTA。

这篇精读按论文的结构走：统一框架、模型、数据、实验方法、五组消融、最终配方、边界与影响。重点不是记住一堆分数，而是理解 T5 为什么这样设计，以及它的结论在什么条件下成立。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer |
| 作者 | Colin Raffel, Noam Shazeer, Adam Roberts, Katherine Lee, Sharan Narang, Michael Matena, Yanqi Zhou, Wei Li, Peter J. Liu |
| 机构 | Google, Mountain View |
| 发表 | JMLR 2020；arXiv 2019-10-23，v4 2023-09-19 |
| 模型 | 编码器-解码器 Transformer；Small / Base / Large / 3B / 11B 五个尺寸 |
| 规模 | 60M / 220M / 770M / 2.8B / 11B 参数 |
| 数据 | C4（Colossal Clean Crawled Corpus），约 750GB 清洗后的英文网页文本 |
| 任务 | GLUE 8 项、SuperGLUE 8 项、CNN/Daily Mail、SQuAD、WMT EnDe / EnFr / EnRo |
| 开源 | 代码、C4 数据集、各尺寸预训练权重 |

论文的一句话结论是：

**把所有文本任务改写成“文本到文本”，就能用同一个模型、同一个损失、同一套解码流程，系统地比较迁移学习的各个因素；把这些结论与规模结合，可以在大量基准上刷新 SOTA。**

三个关键数字：

- 预训练约 1 万亿 token，最大模型 11B 参数；
- GLUE 平均 90.3，SuperGLUE 平均 88.9（人类 89.8）；
- SQuAD 验证集 Exact Match 91.26，超过此前最好（90.1）。

需要先说明一点：T5 是一篇“调研 + 消融 + 规模化”的论文，不是单点创新的论文。它最重要的贡献有三个：text-to-text 统一框架、C4 数据集、以及一份把迁移学习各因素拆开比较的实验地图。

## 01 | 问题：方法太多，无法比较

迁移学习的基本范式是“先在数据丰富的任务上预训练，再在下游任务上微调”。在 NLP 里，预训练通常是无监督的，因为互联网上的无标注文本几乎是无限的——Common Crawl 每月就能产出约 20TB 的网页文本。

问题在于，围绕这个范式长出了太多分支：

- 预训练目标：因果语言模型、掩码语言模型、排列语言模型、去噪自编码、替换检测……
- 模型架构：encoder-only、decoder-only、encoder-decoder、共享参数、前缀语言模型……
- 无标注数据：Wikipedia、BooksCorpus、RealNews、WebText、各种 Common Crawl 变体……
- 微调方式：全参微调、adapter、渐进解冻、多任务联合训练……
- 规模：更大的模型、更多的训练步数、更大的 batch、集成……

这些因素经常被同时改动。一个模型分数更高，可能来自更好的目标，也可能只是数据更多、模型更大、训练更久。论文的判断是：这个领域缺少一套受控的比较，导致很难拆开每个贡献的权重。

T5 的做法是先把“任务形态”这个变量消掉。只要所有任务都能表示成“输入一段文本，输出一段文本”，那么模型、损失函数、训练流程、解码方式就可以固定下来，剩下的架构、目标、数据、策略、规模才能被单独拿出来比较。

论文明确说，它的目标不是提出新方法，而是给出现状的全景，并在此基础上把规模推到现在能到的极限。这也解释了为什么 T5 的实验组织得像一份“消融报告”，而不是一篇“新模型论文”。

## 02 | 统一框架：所有任务都是“读文本、写文本”

T5 的核心设计只有一句话：**把每个 NLP 问题都转成 text-to-text 问题**。输入是文本，输出也是文本；任务之间的区别，靠输入前面加一个**任务前缀**来区分。

几个论文里的例子：

| 任务 | 输入 | 输出 |
|---|---|---|
| 翻译 | `translate English to German: That is good.` | `Das ist gut.` |
| 语法 acceptability | `cola sentence: The course is jumping well.` | `not acceptable` |
| 句子相似度 | `stsb sentence1: ... sentence2: ...` | `3.8` |
| 摘要 | `summarize: state authorities dispatched...` | `six people hospitalized...` |
| 自然语言推理 | `mnli premise: I hate pigeons. hypothesis: ...` | `entailment` |

这套框架带来三个直接好处：

- **一个损失函数**：无论预训练还是微调，都用最大似然（teacher forcing）加交叉熵；
- **一个解码流程**：测试时统一用贪心解码，最终模型对长输出任务再加 beam search；
- **一个模型**：不再为分类、抽取、生成分别设计输出头。

分类任务被转成“生成标签词”。比如 MNLI 的标签是 `entailment`、`neutral`、`contradiction`，模型直接生成其中一个词。如果模型生成了不在标签集合里的词，就算错——论文说实际训练中没有观察到这种情况。任务前缀的措辞本身是一个超参数，但他们发现改动措辞影响有限，所以没有深挖。

有两个任务需要额外处理：

- **STS-B 是回归任务**，目标是 1 到 5 的相似度分数。他们把分数按 0.2 的间隔四舍五入，再转成字符串（例如 2.57 → `2.6`），把一个回归问题变成 21 类分类问题；
- **Winograd 系列任务**（WNLI、WSC、DPR）被改写成“代词指代名词预测”：把歧义代词用星号标出，让模型生成它指代的名词短语。

这套做法的思想来源可以追溯到 McCann 等人的 Natural Language Decathlon（把所有任务写成问答）、GPT-2 的“输入加提示、自回归续写”、以及 Keskar 等人的“把所有任务写成 span 抽取”。T5 的差别是：它保留了显式的编码器和解码器，允许翻译、摘要这类无法枚举输出的生成任务，并且专注于迁移学习而不是零样本。

![Text-to-text 统一框架](images/fig01-text-to-text.png)

*图 1：翻译、分类、相似度、摘要都变成“前缀 + 输入文本 → 输出文本”；模型、损失、解码完全共用。*

## 03 | 模型：编码器-解码器，相对位置

T5 的模型主体是标准的 Transformer 编码器-解码器。论文没有重新发明架构，而是在原始 Transformer 上做了几处简化。

基线模型的配置刻意对齐 BERT_BASE 的单层堆叠：

| 配置 | 基线 Base |
|---|---|
| 编码器层数 | 12 |
| 解码器层数 | 12 |
| d_model | 768 |
| d_ff | 3072 |
| d_kv | 64 |
| 注意力头数 | 12 |
| 参数量 | 约 220M |

因为编码器和解码器各有一套 12 层，总参数量大约是 BERT_BASE 的两倍；但计算成本与一个 12 层的 decoder-only 模型接近，原因是编码器只处理输入、解码器只处理输出。这个“参数翻倍、计算不变”的关系，是后面架构比较的关键前提。

相对原始 Transformer，T5 改了三处：

- 去掉 LayerNorm 的加性 bias，只做缩放；
- 把 LayerNorm 放在残差路径之外（pre-norm 风格）；
- 用**相对位置嵌入**替代绝对位置嵌入。

相对位置的做法值得单独说。它不是给每个位置一个固定向量，而是根据 self-attention 里 key 和 query 的偏移量产生一个学习到的标量，加到注意力 logit 上。T5 用了 32 个位置 embedding，覆盖的偏移范围按对数增长，最远到 128；超过 128 的偏移统一用同一个 embedding。这些参数在所有层之间共享，但同一层内每个注意力头有各自的位置 embedding。单层对超过 128 的偏移不敏感，但后面的层可以通过组合前面层的局部信息，间接建立更长距离的依赖。

论文自己说明，这些架构改动与他们要研究的迁移学习因素正交，所以没有单独做消融，留给后续工作。

训练方面，基线配置如下：

| 项目 | 设置 |
|---|---|
| 优化器 | AdaFactor |
| 预训练步数 | 2^19 = 524,288 |
| 预训练 batch | 128 条 × 512 token，约 2^16 = 65,536 token |
| 预训练 token 总量 | 约 2^35 ≈ 34B |
| 学习率调度 | inverse square root，前 10^4 步 warmup |
| 微调步数 | 2^18 = 262,144 |
| 微调学习率 | 常数 0.001 |
| 解码 | 贪心 |

预训练只用了约 34B token，大约是 BERT 的 1/4、RoBERTa 的 1/64。这是有意为之：把基线控制在一个可承受的算力预算内，后面再单独研究“训练更久”的收益。

词表用 SentencePiece，大小 32,000。因为最终要微调英德、英法、英罗翻译，词表不能只有英文。他们按 10 份英文 C4、1 份德语、1 份法语、1 份罗马尼亚语的混合训练 SentencePiece。代价是模型只能处理词表预先覆盖的语言。

## 04 | 数据：C4 是怎么洗出来的

T5 的预训练语料叫 **C4（Colossal Clean Crawled Corpus）**，来自 Common Crawl。Common Crawl 每月产出约 20TB 网页文本，但大部分不是自然语言：导航菜单、错误提示、重复文本、代码、占位符比比皆是。直接拿来预训练，模型会学到大量噪声。

C4 的清洗规则是一组启发式过滤：

- 只保留以句号、感叹号、问号或结束引号结尾的行；
- 丢掉少于 3 句的页面，只保留至少 5 个词的行；
- 删除包含脏话列表里任一词的页面；
- 删除包含 `Javascript` 的行（很多页面有“请启用 JavaScript”的提示）；
- 删除出现 `lorem ipsum` 的页面；
- 删除包含花括号 `{` 的页面（花括号通常意味着代码）；
- 删除 Wikipedia 的引用标记，如 `[1]`、`[citation needed]`；
- 删除包含 `terms of use`、`privacy policy`、`cookie policy` 等样板文字的行；
- 对重复出现的三句片段去重，只保留一份；
- 用 langdetect 过滤，只保留被判定为英文且概率不低于 0.99 的页面。

最终取 2019 年 4 月的 Common Crawl 做上述清洗，得到约 750GB 文本，发布在 TensorFlow Datasets 上。论文强调，之前的预训练数据集要么过滤规则更少，要么不公开，要么只覆盖新闻、Creative Commons 或平行语料；C4 的目标是一个足够大、足够干净、领域足够广的通用英文语料。

这里有一个容易被忽略的点：C4 的“干净”是启发式的，不是语义级的。它能去掉代码和样板文字，但不能保证每句话都有用。这个局限在后面的数据消融里会以“未过滤版本全面变差”的形式体现出来。

## 05 | 实验方法：坐标上升与基线

T5 的实验组织方式叫 **coordinate ascent（坐标上升）**：从一个合理的基线出发，一次只改一个因素，观察分数变化。

这样做的好处是可控、可解释；代价是会漏掉二阶效应。比如某个预训练目标可能在更大的模型上表现更好，但在基线的 220M 模型上看不出来。把所有因素做组合爆炸式搜索，成本又不可承受。论文承认这个局限，并把它列为未来工作。

基线本身是“现代实践的合理默认值”：

- 标准编码器-解码器 Transformer；
- 去噪目标：随机遮住 15% 的 token，连续的被遮片段用一个唯一的哨兵 token 替代，目标只预测被遮住的片段；
- C4 预训练 2^19 步，约 34B token；
- 每个下游任务单独全参微调 2^18 步。

基线成绩如下（验证集）：

| 基准 | 基线 | 无预训练 |
|---|---|---|
| GLUE | 83.28 | 66.22 |
| CNN/DM（ROUGE-2） | 19.24 | 17.60 |
| SQuAD（EM） | 80.88 | 50.31 |
| SuperGLUE | 71.36 | 53.04 |
| EnDe（BLEU） | 26.98 | 25.86 |
| EnFr（BLEU） | 39.82 | 39.77 |
| EnRo（BLEU） | 27.65 | 24.04 |

这组数字说明两件事。第一，预训练在大多数任务上带来显著提升，尤其是数据少的分类和阅读理解任务；第二，英法翻译几乎不受益，因为它的训练数据足够大，属于高资源场景，预训练带来的数据效率优势不明显。

为了估计实验噪声，他们把基线从头训练 10 次，用这 10 次的方差近似其他变体的方差。大多数任务的标准差小于基线分数的 1%，但 CoLA、CB、COPA 这几个低资源任务方差很大——CB 的验证集只有 56 条。论文在表格里把“距离最好成绩两个标准差以内”的分数加粗，提醒读者不要把小数差当成真实差异。

## 06 | 架构：编码器-解码器赢在哪

T5 比较了三种模型结构，区别在注意力掩码：

- **编码器-解码器**：编码器用全可见掩码（每个位置能看到整个输入），解码器用因果掩码（只能看左侧已生成的输出），中间还有一层 cross-attention 让解码器看编码器输出；
- **语言模型（decoder-only）**：单个 Transformer 堆叠，全程因果掩码，把输入和输出拼在一起做自回归预测；
- **前缀语言模型（prefix LM）**：单个堆叠，输入部分用全可见掩码，输出部分用因果掩码。

为了公平比较，论文用参数量和计算量两个维度对齐：

- L+L 层编码器-解码器：2P 参数，M 计算量；
- 编码器-解码器共享参数：P 参数，M 计算量；
- 编码器-解码器各 L/2 层：P 参数，M/2 计算量；
- L 层 decoder-only：P 参数，M 计算量；
- L 层 prefix LM：P 参数，M 计算量。

其中 P 是一个 BERT_BASE 规模层堆叠的参数量，M 是对应 FLOPs。实验发现，L 层语言模型和 L+L 层编码器-解码器的单步时间几乎相同，所以这个近似是合理的。

结果（去噪目标）：

| 架构 | GLUE | SQuAD |
|---|---|---|
| 编码器-解码器 | 83.28 | 80.88 |
| 编码器-解码器，共享参数 | 82.81 | 80.63 |
| 编码器-解码器，各 6 层 | 80.88 | 77.59 |
| Prefix LM | 81.82 | 78.94 |
| 语言模型 | 74.70 | 61.14 |

结论很明确：

- **编码器-解码器最好**，在所有任务上都领先；
- **共享编码器和解码器参数几乎不损失性能**，参数量却减半；
- 把编码器解码器各砍到 6 层，性能明显下降；
- decoder-only 语言模型最差，SQuAD 从 80.88 掉到 61.14，差距最大；
- prefix LM 介于两者之间，比语言模型好，但仍不如显式的编码器-解码器。

论文的解释是：语言模型的因果掩码迫使输入中第 i 个 token 的表示只能依赖它之前的 token，做“读入前缀、生成输出”的任务时，对前缀的表示是不完整的。prefix LM 用全可见掩码缓解了这一点，但它缺少独立的 cross-attention。共享参数的编码器-解码器仍然优于 prefix LM，说明显式的编码器-解码器注意力是有价值的。

另一个稳定结论是：**去噪目标始终优于纯语言模型目标**。同一架构下，换成因果语言模型目标，分数普遍下降。这和 BERT、Voita 等人、Lample 与 Conneau 的观察一致。

![三种架构与注意力掩码](images/fig02-architectures.png)

*图 2：编码器-解码器、decoder-only 语言模型、prefix LM 的差别，本质是哪些位置能看见哪些位置。*

## 07 | 预训练目标：去噪家族内部差别不大

T5 先比较三类差异较大的目标：

| 目标 | GLUE | SQuAD |
|---|---|---|
| Prefix language modeling | 80.69 | 77.99 |
| BERT-style | 82.96 | 80.65 |
| Deshuffling | 73.17 | 67.61 |

BERT-style 是把 15% 的 token 破坏掉（90% 换成 mask，10% 换成随机词），目标是重建整段原文；deshuffling 是打乱 token 顺序再还原。结果 BERT-style 最好，deshuffling 明显最差。

接着，他们把 BERT-style 往“更省算力”的方向简化：

| 目标 | GLUE | SQuAD |
|---|---|---|
| BERT-style（重建全文） | 82.96 | 80.65 |
| MASS-style（只换 mask，重建全文） | 82.32 | 80.10 |
| 替换被遮片段（基线，只预测被遮片段） | 83.28 | 80.88 |
| 直接删掉被遮 token（只预测被删片段） | 84.44 | 80.52 |

四个变体差距不大。唯一值得注意的是“直接删 token”在 GLUE 上更高，主要来自 CoLA 从约 53.8 涨到 60.0——论文猜测，判断句子是否缺少 token 与判断句子是否合乎语法有关。但它在 SuperGLUE 上更差。总体上，**只预测被遮片段**（基线做法）在效果和速度之间比较平衡，因为目标序列更短。

破坏比例也做了扫描：

| 破坏比例 | GLUE | SQuAD |
|---|---|---|
| 10% | 82.82 | 80.38 |
| 15% | 83.28 | 80.88 |
| 25% | 83.00 | 80.96 |
| 50% | 81.27 | 79.80 |

比例的影响有限，只有 50% 明显变差，而且目标变长会拖慢训练。所以沿用 BERT 的 15%。

最后是**片段破坏（span corruption）**：不再独立决定每个 token 是否被遮，而是成段地遮。给定 15% 的破坏比例和 span 数，片段长度由序列长度反推。比如 500 个 token、遮 15%、25 个 span，平均每个 span 长 3。

| 平均 span 长度 | GLUE | SQuAD |
|---|---|---|
| i.i.d.（基线） | 83.28 | 80.88 |
| 2 | 83.54 | 82.09 |
| 3 | 83.49 | 81.84 |
| 5 | 83.40 | 82.05 |
| 10 | 82.85 | 81.84 |

平均长度 3 略好于 i.i.d.，长度 10 略差。更大的意义在效率：span corruption 的目标序列更短，训练更快。

这一节的总结很重要：**去噪目标整体远好于语言模型和 deshuffling，但去噪家族内部的各种变体差别很小**。所以选择哪个去噪变体，主要应该看计算成本，而不是指望它带来大幅精度提升。论文甚至直言，继续在这类目标上做微调式创新，可能不会带来显著收益，应该去探索完全不同的利用无标注数据的方式。

![Span corruption 目标](images/fig03-span-corruption.png)

*图 3：连续的被遮片段用一个唯一哨兵替代，目标只输出这些片段；比逐 token 独立破坏更短、更快。*

## 08 | 数据：C4、领域与重复

预训练数据本身也是关键变量，但过去很少有工作把它单独拿出来比较。T5 比较了 C4 的几个变体和常见数据集：

| 数据集 | 规模 | GLUE |
|---|---|---|
| C4 | 745GB | 83.28 |
| C4，未过滤 | 6.1TB | 81.46 |
| RealNews-like | 35GB | 83.83 |
| WebText-like | 17GB | 84.03 |
| Wikipedia | 16GB | 81.85 |
| Wikipedia + TBC | 20GB | 83.65 |

几个发现：

- **去掉启发式过滤，所有任务全面变差**。未过滤 C4 有 6.1TB，比 C4 大得多，但分数最低，说明“大”不等于“好”；
- **领域更窄的数据在某些任务上更好**。Wikipedia + TBC 的 SuperGLUE 是 73.24，高于 C4 的 71.36，几乎全部来自 MultiRC：25.78 → 50.93。MultiRC 的阅读理解材料大量来自小说，而 TBC 正是书籍语料；
- RealNews-like 把 ReCoRD 的 EM 从 68.16 提到 73.72，因为 ReCoRD 考的是新闻阅读理解；
- Wikipedia 对 SQuAD 有帮助，因为 SQuAD 的段落本来就来自 Wikipedia。

这引出一个直接的教训：**用域内无标注数据预训练，能提升该领域的下游任务**。但这并不令人满意——如果我们想要一个能适配任意领域的通用模型，就不能总是指望预训练数据刚好覆盖目标领域。而且领域越窄，数据集往往越小。

数据量本身也做了实验。他们把 C4 截断成不同大小，但固定训练 2^35 token，于是小数据集会被重复多遍：

| 数据量（重复次数） | GLUE | SQuAD |
|---|---|---|
| 完整 C4（0 次） | 83.28 | 80.88 |
| 2^29（64 次） | 82.87 | 80.97 |
| 2^27（256 次） | 82.62 | 79.78 |
| 2^25（1,024 次） | 79.55 | 76.27 |
| 2^23（4,096 次） | 76.34 | 70.92 |

重复 64 次以内，性能损失很小；重复 256 次开始下降，4,096 次时明显崩坏。训练损失也随数据量减小而降低，提示模型在记忆预训练集。结论是：**数据重复少量可以接受，但大模型 + 小数据 + 多轮重复会伤下游性能**。既然无标注数据便宜，就应该尽量用大而多样的数据集。

## 09 | 训练策略：全参微调仍然最好

T5 比较了两类“只更新部分参数”的微调方法，和多任务训练。

**Adapter layers**：在每个 Transformer block 的 feed-forward 之后插入一个 dense-ReLU-dense 的小模块，输出维度与输入一致；微调时只更新 adapter 和 LayerNorm 参数。adapter 的内部维度 d 是主要超参数。

**Gradual unfreezing**：微调过程中逐步解冻更多层。T5 把 2^18 步分成 12 段，第 n 段解冻解码器/编码器顶部的 n 层。

| 微调方法 | GLUE | SQuAD |
|---|---|---|
| 全部参数 | 83.28 | 80.88 |
| Adapter，d=32 | 80.52 | 79.32 |
| Adapter，d=128 | 81.51 | 79.47 |
| Adapter，d=512 | 81.54 | 79.18 |
| Adapter，d=2048 | 81.51 | 79.47 |
| Gradual unfreezing | 82.50 | 79.17 |

结论：

- **全参微调仍然最好**；
- adapter 在低资源任务（如 SQuAD）上用小 d 尚可，在高资源任务上需要大 d；翻译任务受影响最大，d=32 时 EnDe 只有 13.84；
- gradual unfreezing 略差于全参微调，但能加速微调。

多任务学习在 text-to-text 框架里，等价于“把多个数据集混在一起采样”。关键是怎么定各任务的采样比例。T5 试了三种：

- **Equal**：每个任务等概率采样；
- **Examples-proportional**：按数据集大小采样，但给每个数据集设一个人为上限 K，避免无标注数据和高资源翻译淹没一切；
- **Temperature-scaled**：把采样率开 1/T 次方再归一化，T 越大越接近等概率。

| 策略 | GLUE | SQuAD |
|---|---|---|
| 预训练 + 微调（基线） | 83.28 | 80.88 |
| Equal | 76.13 | 76.51 |
| Examples-proportional，K=2^16 | 80.45 | 77.25 |
| Examples-proportional，K=2^19 | 81.42 | 79.78 |
| Examples-proportional，K=2^21 | 79.83 | 79.50 |
| Temperature-scaled，T=2 | 81.90 | 79.42 |

多任务训练在大多数任务上不如“先预训练再微调”。Equal 最差，低资源任务过拟合、高资源任务欠拟合、无标注数据也看得不够。Examples-proportional 存在一个“甜点”K，但即便最好的 K，也没有超过基线。

不过，**多任务预训练 + 单任务微调**可以追平基线：

| 策略 | GLUE | SQuAD |
|---|---|---|
| 无监督预训练 + 微调 | 83.28 | 80.88 |
| 多任务训练 | 81.42 | 79.78 |
| 多任务预训练 + 微调 | 83.11 | 80.26 |
| Leave-one-out 多任务训练 | 81.98 | 79.97 |
| 纯监督多任务预训练 | 79.93 | 77.38 |

leave-one-out（预训练时留出一个任务，再微调它）只比完整多任务预训练略差，说明多任务预训练没有造成严重的任务干扰。纯监督多任务预训练在除翻译外的任务上明显更差，说明无监督预训练仍然是通用能力的主要来源。

## 10 | 规模：多给 4 倍算力怎么花

论文用一句很直接的话设定问题：**“你突然多了 4 倍算力，应该怎么花？”**

基线是 220M 参数、预训练 2^19 步、微调 2^18 步。他们比较了五种花法：

- 模型不变，训练步数 ×4；
- 模型不变，batch ×4；
- 模型 ×2，训练步数 ×2；
- 模型 ×4，训练步数不变；
- 训练 4 个独立模型做集成。

| 策略 | GLUE | SQuAD |
|---|---|---|
| 基线 | 83.28 | 80.88 |
| 1× 模型，4× 步数 | 85.33 | 82.45 |
| 1× 模型，4× batch | 84.60 | 82.52 |
| 2× 模型，2× 步数 | 86.18 | 84.18 |
| 4× 模型，1× 步数 | 85.91 | 83.86 |
| 4× 集成 | 84.77 | 83.09 |
| 4× 集成，仅微调不同 | 84.05 | 82.36 |

发现：

- 增加训练步数、batch、模型大小，都能提升性能；
- **模型变大带来的增益，通常大于只增加训练时间或 batch**；
- “2× 模型 + 2× 步数”和“4× 模型 + 1× 步数”差不多，说明**模型大小和训练时长是互补的**；
- 集成是一种正交的提升方式。在 CNN/DM、EnDe、EnRo 上，4 个独立训练的模型集成显著超过其他所有策略；但在 SuperGLUE 上集成没有明显收益；
- 只对同一个预训练模型做 4 个不同微调再集成，也比单模型好，是一种更便宜的集成方式。

不同策略还有性能之外的代价：大模型让下游微调和推理更贵；小模型长训的成本可以在多个下游任务上摊薄；集成 N 个模型的成本约等于一个 N 倍计算量的模型。所以选哪种，要看模型最终怎么用。

这一节的结论，其实已经预告了后来 scaling law 和 GPT-3 路线的主旋律：**规模本身就是一个强变量，而且模型大小与数据/步数需要一起放大**。

## 11 | 拼起来：T5 的最终配方

把前面的结论叠加，T5 的最终配置做了这些改动：

- **目标**：从 i.i.d. 去噪换成 span corruption，平均 span 长度 3，破坏 15%；
- **训练更久**：预训练 100 万步，batch 为 2^11 条 × 512 token，总计约 1 万亿 token，约为基线的 32 倍；因为 C4 足够大，不需要重复数据；
- **模型尺寸**：Small 60M、Base 220M、Large 770M、3B 2.8B、11B 11B；
- **多任务预训练**：把无监督去噪和下游监督任务混在一起预训练，再对每个任务单独微调；
- **单任务微调**：GLUE/SuperGLUE 不再合并成一个任务，而是逐任务微调，batch 降到 8，每 1,000 步存 checkpoint，避免低资源任务过拟合；
- **解码**：翻译和摘要用 beam search，beam width 4，length penalty 0.6；
- **评测**：最终结果报测试集（SQuAD 仍报验证集，因为官方测试服务器算力不够跑最大模型）。

最终成绩（测试集，SQuAD 为验证集）：

| 基准 | T5-11B | 此前最好 |
|---|---|---|
| GLUE 平均 | 90.3 | 89.4 |
| SuperGLUE 平均 | 88.9 | 84.6 |
| SQuAD EM | 91.26 | 90.1 |
| CNN/DM ROUGE-2 | 21.55 | 20.30 |
| EnDe BLEU | 32.1 | 33.8 |
| EnFr BLEU | 43.4 | 43.8 |
| EnRo BLEU | 28.1 | 38.5 |

24 项任务中 18 项 SOTA。几个细节：

- **GLUE 90.3**，在 MNLI、RTE、WNLI 上提升明显；RTE 和 WNLI 的人类成绩分别是 93.6 和 95.9，机器仍未追平；
- **SuperGLUE 88.9**，接近人类 89.8。MultiRC 和 ReCoRD 上机器大幅超过人类，论文认为这提示这两个任务的评测指标可能偏向机器生成的答案；而 COPA 和 WSC 人类是 100%，模型仍差得远；
- **SQuAD EM 91.26**，超过此前最好 1 个多点。但 SQuAD 的人类 EM 约 82.3、F1 约 91.2，论文自己也说，这个基准是否还值得继续刷，已经不好判断；
- **翻译没有 SOTA**。原因有两个：预训练只用英文数据；最好的翻译结果通常还用了回译等数据增强。英文单语预训练 + 规模，并不足以弥补这些方法的优势；
- **CNN/DM** 在 ROUGE-2 上提升明显，但论文提醒，ROUGE 提升不一定等于摘要更连贯，而且抽取式方法在这个数据集上也很强。

最后一个关键对照：T5 的成功有多少来自“非规模”的改动？

| 模型 | GLUE | SQuAD |
|---|---|---|
| 基线（34B token） | 83.28 | 80.88 |
| 基线训练到 1T token | 84.80 | 83.01 |
| T5-Base（1T token + 其他改动） | 85.97 | 85.44 |

“基线-1T”和“T5-Base”的差别，就是论文系统性研究带来的非规模改动。T5-Base 在所有任务上都明显更好，说明**规模不是唯一因素，框架、目标、数据、训练策略的选择同样有贡献**。

![最终配方与规模阶梯](images/fig04-recipe.png)

*图 4：从 60M 到 11B 的规模阶梯，以及“规模 + 非规模改动”叠加后的最终成绩。*

## 12 | 边界与反思：论文自己承认什么

T5 的自我批评写得相当坦诚，值得单独列出来。

**第一，去噪目标可能不是提取知识的有效方式。** 论文说，训练模型去还原被遮片段，可能是一种很简陋的“教模型通用知识”的方法。理想情况下，我们希望不用先训 1 万亿 token 就能获得好的微调性能。这条线后来被 ELECTRA 式的“真假判别”以及更高效的预训练目标继续推进。

**第二，翻译没有 SOTA。** 英文单语预训练不足以在翻译上击败使用回译、跨语言无监督训练的方法。论文把“语言无关的模型”列为未来方向，也承认需要预先指定词表覆盖哪些语言，是一个工程上的不便。

**第三，域内数据的收益缺乏理论。** 他们观察到“预训练数据接近下游领域会有帮助”，但这主要靠“SQuAD 来自 Wikipedia”这种朴素观察。如何形式化地度量预训练任务与下游任务的相似度，论文没有解决。

**第四，大模型不方便。** 模型越大越好，但端侧推理、联邦学习等场景需要小模型。论文呼吁研究更便宜的强模型，比如蒸馏、参数共享、条件计算。

**第五，去噪目标内部的收益在递减。** 他们试了很多变体，差别都很小。继续在这类目标上做小修小补，可能不如探索全新的利用无标注数据的方式。

**第六，评测本身有局限。** SuperGLUE 的阅读理解任务上机器超过人类，提示指标可能有偏；低资源任务（CoLA、CB、COPA）方差很大，CB 验证集只有 56 条；GLUE/SuperGLUE 的平均分会被这些高方差任务拉偏。SQuAD 的人类上限也说明，这个基准的进一步提升未必有意义。

**第七，多任务混合比例没有通用解。** 论文试了 equal、examples-proportional、temperature-scaled，没有一种能稳定超过“预训练 + 微调”。他们只能给出经验性的 K 值范围，给不出原则性的选择方法。

这些边界并不削弱 T5 的价值，反而说明它是一篇诚实的实证论文：它把“哪些结论稳、哪些不稳”一起交了出来。

## 13 | 影响：T5 留下了什么

T5 的影响可以分四层。

**第一层，范式。** text-to-text 把“任务 = 输入前缀 + 输出文本”变成了一个通用接口。后来的 mT5、ByT5、UMT5、FLAN-T5、T0 都沿用了这个框架；指令微调本质上也是“把任务描述写进输入，让模型生成答案”，和 T5 的任务前缀一脉相承。

**第二层，数据。** C4 成了预训练语料的默认选项之一，后续很多模型直接用它，或者用它的清洗流程处理 Common Crawl。它也让“数据清洗规则”本身成为可以被研究和复现的对象。

**第三层，目标。** span corruption + 哨兵 token 成了 encoder-decoder 预训练的标准做法之一。它比 BERT 的逐 token 掩码更适合生成式模型，因为目标序列更短，解码器不需要重建整段输入。

**第四层，方法论。** T5 的“坐标上升 + 统一框架 + 规模叠加”示范了一件事：在方法爆炸的阶段，先把比较做扎实，再谈创新。它的 scaling 实验也提前验证了“模型大小与训练量要一起放大”的经验，为后来的大模型路线提供了早期证据。

也要看到路线的分叉。T5 之后，NLP 的主流逐渐偏向 decoder-only 的生成式大模型：GPT-3、InstructGPT、ChatGPT 以及后来的 LLM，大多不再使用显式的编码器-解码器。但 T5 并没有过时：

- 在翻译、摘要、结构化生成等 seq2seq 任务上，encoder-decoder 仍然有优势；
- T5 的编码器常被拿来做检索、嵌入、rerank；
- FLAN-T5 等指令微调版本，仍是开源社区常用的基座；
- text-to-text 的接口思想，已经融入今天所有“给模型一段提示、让它生成答案”的用法。

换句话说，T5 的**具体架构**可能不是今天的主流，但它的**接口、数据和实验方法**已经沉淀为基础设施。

## 14 | 结论：T5 真正贡献了什么

如果只记三句话：

1. **接口统一了**：所有任务都变成“文本进、文本出”，任务靠前缀区分，模型、损失、解码共用一套。
2. **因素拆开了**：编码器-解码器最好，去噪目标整体优于语言模型，去噪家族内部差别不大，全参微调仍最好，数据要大而干净，规模与非规模改动都重要。
3. **规模验证了**：1 万亿 token、11B 参数，24 项任务 18 项 SOTA，GLUE 90.3、SuperGLUE 88.9、SQuAD EM 91.26。

用一句话收束：

**T5 不是“又一个更大的预训练模型”，而是“用一个统一的文本接口，把迁移学习的每个因素单独称重，再把称出来的结论叠加到规模上”的一次系统实验。它留下的不只是 11B 权重，还有 C4、span corruption，以及一套此后被反复沿用的比较方法。**

## 参考文献

1. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., & Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21, 2020. arXiv:1910.10683.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
4. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
5. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
6. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
7. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. 2019. arXiv:1907.11692.
8. Yang, Z., et al. XLNet: Generalized Autoregressive Pretraining for Language Understanding. NeurIPS 2019. arXiv:1906.08237.
9. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
10. Clark, K., et al. ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators. ICLR 2020. arXiv:2003.10555.
11. Joshi, M., et al. SpanBERT: Improving Pre-training by Representing and Predicting Spans. TACL 2020. arXiv:1907.10529.
12. Song, K., et al. MASS: Masked Sequence to Sequence Pre-training for Language Generation. ICML 2019. arXiv:1905.02450.
13. Lewis, M., et al. BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension. ACL 2020. arXiv:1910.13461.
14. Xue, L., et al. mT5: A Massively Multilingual Pre-trained Text-to-Text Transformer. NAACL 2021. arXiv:2010.11934.
15. Xue, L., et al. ByT5: Towards a Token-Free Future with Pre-trained Byte-to-Byte Models. TACL 2022. arXiv:2105.13626.
16. Wei, J., et al. Finetuned Language Models Are Zero-Shot Learners (FLAN). ICLR 2022. arXiv:2109.01652.
17. Sanh, V., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization (T0). ICLR 2022. arXiv:2110.08207.
18. Shazeer, N., & Stern, M. Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML 2018. arXiv:1804.04235.
19. Kudo, T., & Richardson, J. SentencePiece: A simple and language independent subword tokenizer and detokenizer for Neural Text Processing. EMNLP 2018. arXiv:1808.06226.
20. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
