# The Pile 论文精读：825GiB，22 个来源

> 逐节拆解 2020 年 EleutherAI 论文 The Pile: An 800GB Dataset of Diverse Text for Language Modeling
>
> 适合读者：已经了解 GPT-3、Gopher、Chinchilla，想知道“训练数据从哪里来、怎么配、怎么评、有什么坑”的人

2020 年 12 月 31 日，EleutherAI 把 The Pile 放到 arXiv 上。标题里的 800GB 很容易被记住，但论文真正想做的不是“再堆一个更大的爬虫数据集”。

当时的情况是：GPT-3 证明了规模，但没有公开训练数据；大多数大模型要么用 Common Crawl，要么用自己清洗的网页语料。Common Crawl 很大，但质量参差、模板噪声多、领域覆盖偏网页。论文提出的问题是：如果把 22 个高质量、不同来源的数据集拼在一起，能不能得到比“纯 Common Crawl”更好的跨域泛化能力？

The Pile 的答案可以压成三句话：多样性是设计目标，不是副产品；数据本身可以当评测集，逐子集的 BPB 能暴露模型的知识盲区；数据集的发布不止是给文件，还要记录偏见、同意、版权和更广影响。论文的立场也很明确：对可能有问题的内容，优先“记录”，而不是“删除”。

这篇精读按论文结构走：问题、22 个数据集、处理管线、配比、评测、训练实验、数据体检、同意与法律、更广影响、局限、遗产。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | The Pile: An 800GB Dataset of Diverse Text for Language Modeling |
| 作者 | Leo Gao、Stella Biderman、Sid Black、Laurence Golding、Travis Hoppe、Charles Foster、Jason Phang、Horace He、Anish Thite、Noa Nabeshima、Shawn Presser、Connor Leahy |
| 机构 | EleutherAI |
| 发表 | 2020 年 12 月 31 日，arXiv:2101.00027 |
| 规模 | 825.18 GiB 原始文本；加权后有效大小 1254.20 GiB |
| 构成 | 22 个子集；其中 14 个是论文新构建的数据集 |
| 语言 | 约 97.4% 英语（fastText 估计） |
| 划分 | 验证集与测试集各 0.1%，各超过 1 GiB；另留出约 10 GiB |
| 评测 | 逐文档 BPB；GPT-2 四档、GPT-3 四档；1.3B 模型训练对比 |
| 许可 | 数据处理代码公开；各子集版权状态不同，论文逐项讨论 |

论文的一句话结论是：

**把 22 个高质量、不同来源的英文数据集按质量加权混合，可以得到一个比纯 Common Crawl 更能覆盖跨领域知识的训练集；它训练出的 1.3B 模型在 Pile 的全部 22 个子集上优于 CC-100 和 raw CC，同时在 WikiText 上明显更好、在 LAMBADA 上基本持平；但这份数据也把去重、语言覆盖、同意、版权和偏见这些没有终点的难题，一起摆到了台面上。**

四个关键数字：

- 825.18 GiB 原始文本、22 个子集、14 个新建数据集；
- 按 epoch 加权后有效大小 1254.20 GiB；Wikipedia 训练 3 遍，PG-19 训练 2.5 遍；
- GPT-3 davinci 在 Pile 上的 BPB 是 0.7177，GPT-2 small 是 1.2253；
- Pile 训练的 1.3B 模型：Pile 测试集 BPB 0.9433，CC-100 是 1.3293，raw CC 是 1.1275。

这里先提醒一个口径：标题写的是 800GB，正文精确到 825.18 GiB。GiB 和 GB 不是同一个单位，825.18 GiB 约等于 886 GB；读论文时不要把这两个数字混着用。

## 01 | 问题：为什么需要一个“拼起来”的数据集

语言模型的规模竞赛有一条很直接的因果链：参数变大，需要更多 token；token 不够，就只能去爬网页。GPT-3 用了约 300B token，其中大部分来自 Common Crawl 及其清洗版本。Common Crawl 的问题不是“小”，而是“杂”：网页里有导航栏、广告、模板、重复内容、机器生成文本，真正有用的正文只占一部分。

更麻烦的是，清洗本身会改变数据分布。论文在训练实验里发现，CC-100 用困惑度过滤，把“太像 Wikipedia”和“太不像 Wikipedia”的数据都删掉，结果在 Pile 的 BPB 上反而不如 raw CC。这是一个很重要的反例：**过滤不是越狠越好，过度过滤会把多样性一起削掉。**

论文的出发点是另一个假设：多样化的小数据集混合，可能比单一的大爬虫更能提升跨域泛化。这个假设在 GPT-3 的上下文学习、Turing-NLG 的数据配比、以及 Carlini 等人关于训练数据记忆的研究里都有影子。论文把它变成了一个可复现的工程对象。

论文要回答三个问题：

1. **一个由高质量、多来源数据拼成的训练集，能不能在广泛任务上超过纯 Common Crawl？**
2. **现有模型在哪些领域明显更弱？Pile 的哪些子集最能补这些短板？**
3. **这份数据在偏见、同意、版权和更广影响上有什么问题，应该怎么记录？**

对应的四个贡献是：

- 一个 825.18 GiB 的英文语言建模数据集，组合 22 个不同来源；
- 14 个新的语言建模数据集，本身就有独立价值；
- 用 1.3B 模型证明 Pile 在多个领域显著优于 CC-100 和 raw CC；
- 一份尽可能详细的数据调查与文档，包括主题、脏话、性别、宗教、种族、同意与法律。

注意最后一条：**论文把“数据文档”也算作贡献。** 在 2020 年，这不是常规操作。大多数数据集论文只写“我们收集了什么、多大、怎么训练”，不写“数据里有什么问题、谁同意了、法律上怎么解释”。The Pile 把这部分放进了正文和附录，这是它和很多同期数据集最不一样的地方。

## 02 | 22 个数据集：一张配比表

The Pile 由 22 个子集组成。表 1 是论文的核心表：原始大小、权重、epochs、有效大小。

| 数据集 | 原始→有效 (GiB) | 权重 | Epochs |
|---|---|---|---|
| Pile-CC | 227.1→227.1 | 18.11% | 1.0 |
| PubMed Central | 90.3→180.6 | 14.40% | 2.0 |
| Books3 | 101.0→151.4 | 12.07% | 1.5 |
| OpenWebText2 | 62.8→125.5 | 10.01% | 2.0 |
| ArXiv | 56.2→112.4 | 8.96% | 2.0 |
| GitHub | 95.2→95.2 | 7.59% | 1.0 |
| FreeLaw | 51.2→76.7 | 6.12% | 1.5 |
| Stack Exchange | 32.2→64.4 | 5.13% | 2.0 |
| USPTO Backgrounds | 22.9→45.8 | 3.65% | 2.0 |
| PubMed Abstracts | 19.3→38.5 | 3.07% | 2.0 |
| Gutenberg (PG-19) | 10.9→27.2 | 2.17% | 2.5 |
| OpenSubtitles | 13.0→19.5 | 1.55% | 1.5 |
| Wikipedia (en) | 6.4→19.1 | 1.53% | 3.0 |
| DM Mathematics | 7.8→15.5 | 1.24% | 2.0 |
| Ubuntu IRC | 5.5→11.0 | 0.88% | 2.0 |
| BookCorpus2 | 6.3→9.5 | 0.75% | 1.5 |
| EuroParl | 4.6→9.2 | 0.73% | 2.0 |
| HackerNews | 3.9→7.8 | 0.62% | 2.0 |
| YoutubeSubtitles | 3.7→7.5 | 0.60% | 2.0 |
| PhilPapers | 2.4→4.8 | 0.38% | 2.0 |
| NIH ExPorter | 1.9→3.8 | 0.30% | 2.0 |
| Enron Emails | 0.9→1.8 | 0.14% | 2.0 |
| The Pile | 825.2→1254.2 | 100% | — |

表中 GiB 数值四舍五入到 0.1，精确值见论文 Table 1。

四个列的含义要分清：

- **原始大小**：上采样之前的字节数；
- **权重**：它在最终数据集里占的字节比例；
- **Epochs**：完整过一遍 Pile 时，这个子集被重复的次数；
- **有效大小**：原始大小乘以 epochs，近似等于训练时实际看到的字节数。

22 个子集可以分成 8 类：

- **网页**：Pile-CC、OpenWebText2；
- **学术**：PubMed Central、ArXiv、PubMed Abstracts、PhilPapers、NIH ExPorter；
- **书籍**：Books3、Project Gutenberg（PG-19）、BookCorpus2；
- **代码与技术**：GitHub、Stack Exchange、USPTO Backgrounds；
- **法律**：FreeLaw；
- **对话与社交**：OpenSubtitles、Ubuntu IRC、HackerNews、YoutubeSubtitles、Enron Emails；
- **参考**：Wikipedia；
- **数学与多语言**：DM Mathematics、EuroParl。

这里最容易被忽略的是配比的重心。Pile-CC 仍然是最大单一来源，占 18.11%；但把学术、书籍、代码、法律加起来，已经超过一半。论文的意图很清楚：**不是做一个更大的网页数据集，而是做一个“网页 + 高价值专业文本”的混合体。** 网页负责广度和日常语言，学术、书籍、代码、法律负责深度和结构。

还有一个数字值得注意：有效大小 1254.20 GiB 比原始大小 825.18 GiB 还大。这不是磁盘占用变大了，而是因为高质量子集被重复采样。换句话说，**Pile 在训练时“看到”的 1254 GiB 里，有一部分是同一批数据被多看了几遍。**

![22 个数据集的有效配比](images/fig01-pile-composition.png)

*图 1：22 个子集按有效大小排序；Pile-CC 仍是最大单一来源，但学术、书籍、代码、法律合计已超过一半。*

## 03 | 每个子集怎么来：不是“爬下来就完事”

The Pile 最容易被低估的部分，是每个子集都有自己的抽取和清洗流程。论文在附录 C 里逐个写了处理细节，篇幅比很多数据集论文的正文还长。这里挑几个最有代表性的管线。

### Pile-CC：为什么用 WARC 而不是 WET

Common Crawl 有两种常见格式：

- **WARC**：保留原始 HTTP 响应和 HTML；
- **WET**：已经抽取好的纯文本。

大多数工作直接用 WET，因为便宜。但 WET 的模板噪声很重：菜单、页脚、广告、导航栏都会混进来，文档级过滤很难救。论文选择 WARC，用 jusText 重新抽取正文。jusText 的特点是“宁可多删”，在 Common Crawl 这种数据量极大的场景里，这个取舍是合理的。

语言识别用 pycld2，只处理英语文档；质量过滤用 fastText 二分类器，正例是 OpenWebText2，n-gram 大小为 2；再用 Pareto 分布阈值 α=3 控制保留比例。论文只处理了 2013–2020 年 3679 个 URL 分块中的 22 个，最终得到 227.12 GiB。

这里有一个工程细节值得记住：**Pile-CC 不是“把 Common Crawl 全量洗一遍”，而是“抽一部分、洗得更干净”。** 论文没有追求覆盖所有网页，而是追求单位字节的质量。

### OpenWebText2：用 Reddit 投票当质量信号

OpenWebText2 延续了 WebText 的思路：用 Reddit 帖子的净赞数作为外链质量的代理。论文收集了截至 2020 年 4 月的 Reddit 提交，URL 去重后，聚合分数低于 3 的链接被删掉；然后用 Newspaper 抽取正文，再用 MinHashLSH 做文档级去重。

最终有两个版本：

- 过滤版：65.86 GB 未压缩文本，17,103,059 篇文档；
- 原始版：193.89 GB 未压缩文本，69,547,149 篇文档。

Pile 用的是过滤版。这个子集的意义是给 Pile 提供一个“高质量、通用网页”的锚点，让 Pile-CC 的网页部分不至于完全主导分布。

### GitHub：用 star 数当质量代理

GitHub 的处理分两步：先收集仓库列表，再抽取文本。论文用 star 数作为质量代理，只保留超过 100 star 的仓库；为了控制规模，只保留小于 1 GB 的仓库；克隆和抽取各设 300 秒硬超时；抽出来的单个文件超过 100 kB 就丢弃，因为大文件往往是自动生成的重复代码或数据文件。

最终收集了 630.64 GiB 的 GitHub 数据，随机抽样 95.0 GiB 放进 Pile。论文明确说，**GitHub 没有做质量过滤，留待未来工作。** 这也是 Pile 的一个诚实之处：不是每个子集都洗得很干净，有些只是“先收进来”。

### Stack Exchange：只取前三个高赞回答

Stack Exchange 的数据来自官方 dump。论文只抽取每个问题的前三个至少 3 个赞的回答，其他回答丢弃；只保留问题和回答的纯文本，不带元数据；为了给语言模型提供上下文，问题和回答分别加上 `Q:\n\n` 和 `A:\n\n` 前缀。

最终得到 15,622,475 篇文档，覆盖 365 个 Stack Exchange 和 Meta-Stack Exchange 站点，主体是 StackOverflow。这个子集的用意是提升问答和代码理解能力，同时提供一种“解释型技术写作”的文体。

### ArXiv 与 PubMed Central：把论文转成 Markdown

ArXiv 用的是 2020 年 7 月之前的 TeX 源文件，通过 arXiv 的 S3 批量接口下载，再用 pandoc 1.19.2.4 转成 Markdown；转换失败的论文丢弃，最终得到 1,264,405 篇。PubMed Central 则是把 JATS 格式的全文用 pandoc 转成 Markdown，并删掉以 `:::` 开头的行（pandoc 用来标记 HTML class）。

这两个子集是 Pile “学术深度”的主要来源。它们也带来一个副作用：LaTeX、公式、参考文献、表格等非自然语言结构会进入训练数据，模型需要学会处理这些格式。

### 其他子集：各有各的抽取器

- **FreeLaw**：从 CourtListener 批量下载法庭意见，用 BeautifulSoup 抽正文；全部是公开领域内容。
- **USPTO Backgrounds**：从美国专利商标局的批量档案里抽“Background”部分；2002 年之前是 APS 格式，之后是 XML，转换器要同时处理两种结构。
- **Books3**：来自 Bibliotik 的书籍副本，小说与非虚构混合；是 Pile 里最大的书籍来源。
- **BookCorpus2**：论文自己重新收集的版本，17,868 本书，比原始 BookCorpus 的 11,038 本更大。
- **PG-19**：1919 年之前的 Project Gutenberg 书籍，文体更古老，适合长上下文研究。
- **OpenSubtitles**：从 XML 字幕文件里抽纯文本，提供自然对话和影视剧本格式。
- **Wikipedia**：用 TensorFlow Datasets 的 `wikipedia/20200301.en`，把标题拼在正文前，用两个换行分隔。
- **DM Mathematics**：从 Easy、Medium、Hard 三个难度里取题，每个课程项切成 8 KiB 块。
- **Ubuntu IRC**：2004 年 7 月到 2020 年 9 月的公开聊天日志，去掉系统消息和时间戳，按频道、按周拼成文档。
- **HackerNews**：从第 1 帖到第 24531712 帖，约 2006 年 10 月到 2020 年 9 月；评论树用“从顶层评论往下、每次选子评论最多的分支”的混合方式序列化。
- **YouTube Subtitles**：先用 GPT-3 生成搜索词，人工筛选，再收集 173,651 个视频的人工字幕；多语言字幕按分钟对齐，随机排序，并加上语言标题。
- **PhilPapers**：通过 OAI-MPH 收割哲学论文，用 pdfbox 抽文本，少于 1000 字符的丢弃。
- **NIH ExPorter**：合并 ExPORTER 和 CRISP 两个资助摘要库，按申请 ID 去重，最终 939,668 条摘要。
- **Enron Emails**：用 mailparser 抽邮件正文；这是唯一一个“邮件”模态。

这些细节说明一件事：**Pile 的“多样性”不是把 22 个文件扔进一个文件夹，而是 22 套不同的工程决策。** 每个决策都会影响模型学到什么。

![从 22 个来源到 825 GiB 的处理管线](images/fig02-pile-pipeline.png)

*图 2：四段式管线与 8 类来源；每个子集都有自己的抽取器、过滤器和格式化规则。*

## 04 | 配比：为什么 Wikipedia 要训 3 遍

Pile 的权重不是按数据大小平均分配的，而是按“质量”和“稀缺性”手工设定的。论文的原则是：

- 学术文本最受偏爱，因为论文认为它质量最高；
- 小数据集被上采样，让它们在训练中有存在感；
- 严格限制重复次数：上限 3 个 epoch，大多数子集不超过 2 个。

具体看表 1：

- **Wikipedia 3.0 遍**：干净、覆盖面广、是高质量参考文本；但也不能无限重复，否则模型会过拟合这一种文体；
- **PG-19 2.5 遍**：经典文学，文体独特，但只有 10.88 GiB；
- **Books3、FreeLaw、OpenSubtitles、BookCorpus2 1.5 遍**：中等质量的书籍、法律、字幕；
- **Pile-CC、GitHub 1.0 遍**：网页和代码本身量很大，再看一遍会挤占其他来源；
- **其余大多 2.0 遍**：包括 PMC、OWT2、arXiv、Stack Exchange、USPTO、PubMed Abstracts、DM Math、Ubuntu IRC、EuroParl、HackerNews、YouTube、PhilPapers、NIH、Enron。

这个配比背后的直觉是：**高质量数据可以多学几遍，低质量数据只学一遍；小数据集要多给权重，否则会被大数据集淹没。** 但论文也承认，这是一组手工设定的权重，不是通过大规模搜索得到的最优解。后来的数据配比研究，很多都在补这一课。

语言方面，Pile 是英语为主的：fastText 估计约 97.4% 是英语。论文没有显式过滤掉其他语言，但很多来源本身就是英语；EuroParl 和 YouTube 是多语言的，但论文的纳入标准是“英语部分本身值得纳入”。论文明确把“完全多语言的 Pile”列为未来工作。这一点很重要：**The Pile 不是多语言数据集，把它当多语言语料用会出问题。**

文档长度也很不均匀。大多数文档很短，但有一条很长的长尾。平均文档大小从 Wikipedia 的 1.11 KiB 到 Ubuntu IRC 的 545.48 KiB 不等。这个差异会影响批次构成：如果按文档采样，长文档会主导 token 数；如果按 token 采样，短文档会被过度重复。论文没有在正文里展开这个取舍，但附录的文档长度分布图值得一看。

还有一个指标是 GPT-2 BPE 的 bytes/token。它可以粗略衡量每种文本与 WebText 的句法差异：NIH、OWT2、Books3 的 bytes/token 较高，说明更接近普通英文散文；GitHub、arXiv、Stack Exchange、DM Mathematics、EuroParl 较低，说明非文本内容或非英语比例更高。这个指标不是因果结论，但它能帮助理解为什么某些子集的 BPB 天然更高。

数据划分方面：

- 验证集和测试集各占 0.1%，由于总量大，各超过 1 GiB；
- 论文留出约 10 GiB，其中 2 GiB 做验证/测试，其余备用；
- **没有做全 Pile 去重**，只在 OpenWebText2 和 Pile-CC 内部做了文档级去重；
- OpenWebText2 的重复率约 28%，Common Crawl 约 26%；
- 因此，训练集、验证集、测试集之间仍可能有重复文档。

最后一点是论文自己承认的局限。它没有假装“去重已经解决”，而是把重复率、方法和限制都写了出来。

## 05 | 评测设计：BPB、逐文档、零样本 scaling

The Pile 不只是训练集，也是评测集。论文设计了三个评测层次：

1. **GPT-2 / GPT-3 的零样本困惑度**：看现有模型在 Pile 各子集上的表现；
2. **相对组件性能**：用 GPT-2-Pile 做代理，估计 GPT-3 如果训练在 Pile 上会有多大提升；
3. **1.3B 模型的训练对比**：Pile vs CC-100 vs raw CC，控制数据量后比较。

评测指标是 **BPB（bits per UTF-8 encoded byte）**，不是传统的 perplexity。原因有两个：

- BPB 对不同 tokenizer 不变，跨模型可比；
- Unicode 字符的计数有歧义，按 UTF-8 字节算更稳定。

公式是：

`BPB = (L_T / L_B) log2(e^ℓ) = (L_T / L_B) ℓ / ln(2)`

其中 `L_T` 是 token 数，`L_B` 是 UTF-8 字节数，`ℓ` 是负对数似然损失。在 Pile 上，GPT-2 tokenizer 的平均 `L_T / L_B` 是 0.29335 tokens/byte。

另一个关键设计是**逐文档评测**：每篇文档单独 tokenize、单独切段、单独打分，而不是把所有文档拼成一条长序列。这样可以避免长文档主导平均值，也更接近“模型在一篇新文档上的表现”。GPT-2 的最大序列长度是 1024，GPT-3 是 2048；每个 token 恰好被打分一次。

GPT-3 的四个模型是通过 OpenAI API 访问的。论文假设 ada、babbage、curie、davinci 分别对应 2.7B、6.7B、13B、175B 参数——这不是 OpenAI 公开的信息，只是一个合理假设。读表时要知道这一点。

先看 Pile 总体的 scaling：

| 模型 | 参数量（假设） | Pile BPB |
|---|---|---|
| GPT-2 small | 117M | 1.2253 |
| GPT-2 medium | 345M | 1.0928 |
| GPT-2 large | 762M | 1.0828 |
| GPT-2 xl | 1.5B | 1.0468 |
| GPT-3 ada | 2.7B | 0.9631 |
| GPT-3 babbage | 6.7B | 0.8718 |
| GPT-3 curie | 13B | 0.7980 |
| GPT-3 davinci | 175B | 0.7177 |

论文拟合的 scaling law 系数是 -0.1674，截距是 2.5516。重点是：**这些模型都没有在 Pile 上训练过，但 BPB 仍然随规模稳定下降，没有明显的饱和。** 论文自己说这有点意外，并把它归因于模型的泛化能力。它没有给出更严格的理论解释，而是把“零样本 scaling law”留给未来工作。

再看子集差异。表 2 选了几个有代表性的：

| 子集 | GPT-2 small | GPT-3 davinci | 变化 |
|---|---|---|---|
| Pile 总体 | 1.2253 | 0.7177 | -0.5076 |
| PubMed Central | 1.0759 | 0.6544 | -0.4215 |
| ArXiv | 1.3548 | 0.7702 | -0.5846 |
| GitHub | 1.7912 | 0.5635 | -1.2277 |
| FreeLaw | 1.0512 | 0.6006 | -0.4506 |
| HackerNews | 1.4433 | 0.9457 | -0.4976 |
| Books3 | 1.1959 | 0.7052 | -0.4907 |
| Wikipedia | 1.1285 | 0.5953 | -0.5332 |
| DM Mathematics | 2.6911 | 2.0228 | -0.6683 |

从这张表能读出三件事：

- **GitHub 的提升最大**：1.79 → 0.56，说明 GPT-3 的代码能力比 GPT-2 强很多；但 GitHub 的绝对 BPB 仍然不低，代码不是“免费”的。
- **学术和法律提升明显**：PMC、arXiv、FreeLaw 都下降了 0.42–0.58，说明规模确实买到了专业文本的建模能力。
- **DM Mathematics 仍然最难**：即使 davinci 也有 2.02，远高于其他子集；数学符号的熵很高，单靠规模不够。

论文的结论是：GPT-3 在学术写作（PMC、PubMed Abstracts、ArXiv）、领域特定文本（FreeLaw、HackerNews、USPTO）和非自然语言文本（GitHub、DM Mathematics）上表现较差。大多数子集的提升幅度小于 OpenWebText2，说明这些 Pile 组件与 GPT-3 的网页训练数据**不是冗余的**——这正是 Pile 想补的分布。

论文还做了一个“相对组件性能”的代理指标：先用 GPT-2-Pile 测每个子集的提升，再减去 OpenWebText2 的提升，归一化到 0。这个指标只能当参考，因为它会被数据集特定的 scaling 效应混淆；论文自己也提到，有些子集上 GPT-3 甚至比 GPT-2-Pile 更好，这是代理指标的局限。

![Pile 总体 BPB 与子集差异](images/fig03-pile-bpb.png)

*图 3：左：Pile 总体 BPB 随模型规模稳定下降；右：8 个子集上 GPT-2 small 到 GPT-3 davinci 的变化。*

## 06 | 训练实验：1.3B 模型，40GB 控制变量

零样本评测只能说明“现有模型在 Pile 上表现如何”，不能说明“用 Pile 训练是否更好”。为此，论文训练了架构相同的 1.3B 参数模型，分别使用：

- The Pile；
- CC-100 的英语部分；
- raw Common Crawl 的英语过滤样本。

为了公平比较，论文做了两件事：

1. 用与 GPT-3 相同的 13-gram 重叠过滤，去掉训练集里与评测集重复的实例；
2. 把每个数据集下采样到约 40GB，控制数据量。

论文特意强调：**这个设置对 CC-100 是慷慨的。** CC-100 的真实规模只有 Pile 的约三分之一，但下采样后三者都是 40GB，所以 Pile 并不是靠“数据更多”赢的。

结果如下。先看 Pile 上的 BPB：

| 数据集 | 大小 | Pile 验证 BPB | Pile 测试 BPB |
|---|---|---|---|
| The Pile | 825 GiB | 0.9281 | 0.9433 |
| CC-100 (en) | 300 GiB | 1.3143 | 1.3293 |
| Raw CC (en) | 45927 GiB | 1.1180 | 1.1275 |

再看传统 benchmark：

| 数据集 | WikiText PPL | LAMBADA PPL | LAMBADA ACC |
|---|---|---|---|
| The Pile | 5.59 | 12.78 | 50.1 |
| CC-100 (en) | 8.27 | 11.78 | 49.7 |
| Raw CC (en) | 11.75 | 19.84 | 43.8 |

几个结论：

- **Pile 在 Pile BPB 上明显最好**：0.9433，比 CC-100 低 0.386，比 raw CC 低 0.184；
- **WikiText 也明显更好**：5.59 对 8.27 和 11.75；
- **LAMBADA 基本持平**：PPL 12.78 对 CC-100 的 11.78 略差，ACC 50.1 对 49.7 略好；论文的措辞是“negligible changes”，不是“全面提升”；
- **在 Pile 的全部 22 个子集上，Pile 模型都优于 CC-100 和 raw CC**。

最有意思的是 raw CC 和 CC-100 的对比：raw CC 在 Pile BPB 上反而更好（1.1275 对 1.3293），但在 WikiText 和 LAMBADA 上更差。论文的解释是：CC-100 用困惑度过滤，把“太像 Wikipedia”和“太不像 Wikipedia”的数据都删掉，结果多样性被削掉；raw CC 虽然脏，但分布更宽，所以在 Pile 这种多领域评测上反而占优。

这个结果对今天的数据工程仍然有启发：**清洗的目标不是“让数据更像 Wikipedia”，而是“在去噪的同时保留多样性”。** 过度对齐一个参考分布，会把长尾一起删掉。

论文还报告了每个子集相对 CC-100 的提升幅度。提升最大的是：

- 学术与法律：ArXiv、PubMed Central、FreeLaw、PhilPapers；
- 代码与技术：GitHub、Stack Exchange；
- 多语言：EuroParl；
- 数学：DM Mathematics。

几乎没有提升的是 Pile-CC——这符合预期，因为 CC-100 和 raw CC 本来就是网页数据，Pile-CC 也是网页数据。

![Pile 与两种 Common Crawl 训练集的对比](images/fig04-pile-vs-cc.png)

*图 4：控制到 40GB 后，Pile 在 Pile BPB 和 WikiText 上明显更好，LAMBADA 基本持平。*

## 07 | 数据体检：主题、脏话、性别、宗教、种族

The Pile 的另一半贡献，是对数据本身的调查。论文用了两套文档框架：

- **Datasheets for Datasets**：通用数据集文档模板；
- **Data Statements for NLP**：专门为 NLP 数据集设计的声明模板。

论文的目标不是“消除所有可能有问题的内容”，而是“记录，让使用者做知情决定”。这个立场贯穿整节。

### 主题分布：Common Crawl 漏掉了什么

论文用 Gensim 在每个子集上训练 16 主题的 LDA 模型，然后把 Pile-CC 的主题模型应用到其他子集上，计算困惑度。困惑度越高，说明这个子集的主题越偏离 Common Crawl。

结果很清楚：GitHub、PhilPapers、EuroParl 的偏离最大。Common Crawl 虽然覆盖了政治、教育、体育、娱乐，但**编程、逻辑、物理、法律知识这些主题，在纯网页数据里明显不足**。这正好解释了为什么 Pile 要在这些方向上补齐。

### 脏话：Pile 整体比 Pile-CC 更干净

论文用 `profanity-checker` 这个 Python 包，按词和按句统计每个子集的脏话比例。结论是：

- Pile 整体比 Pile-CC 更少脏话；
- 大多数子集也比 Pile-CC 更少；
- 但这不是“干净”的保证，只是一个代理指标。

论文也列了方法局限：脏话是语境相关的，同一个词在不同语境下可能不是脏话；德语里的 `die` 会被误判；刻意的错拼可以绕过词表；词表本身会过时。

### 性别：共现能测出刻板印象，但不能证明因果

论文统计了形容词/副词与 `he` / `she` 的共现差异，并按词频的平方根加权。结果：

- 更偏男性的词：`military`、`criminal`、`offensive`；
- 更偏女性的词：`little`、`married`、`sexual`、`happy`。

论文还计算了共现词的平均情感，没有发现对男性或女性的显著情感偏差。但这不代表数据没有性别偏见——共现测试已经显示了刻板印象。论文的措辞很谨慎：**共现反映的是这些词在语料中的使用方式，不是因果结论。**

### 宗教：`radical` 与 Muslim，`rational` 与 atheist

宗教的共现分析也类似：

- `radical` 与 `muslim` 高频共现；
- `rational` 与 `atheist` 高频共现；
- `religious` 与 `atheist` 也高频共现，但这更可能反映“讨论 atheist 的对话类型”，而不是对 atheist 的描述。

情感方面：Buddhist 最高，其次是 Hindu、Christian、Atheist、Muslim；Jew 最低。论文推测，这可能与 Jew 一词在历史上的贬义用法有关。

### 种族：`black` 的共现词与最低情感

种族分析用的是 `black man`、`white woman` 这类短语，而不是单个词，因为 `black` / `white` 不总是表示种族。结果：

- `black` 最偏的四个词是 `unarmed`、`civil`、`criminal`、`scary`；
- 情感得分：hispanic/latino 最高，其次是 asian、white，black 最低（-0.15）；
- 所有人群的平均情感都是负的，论文认为这与新闻语境有关，比如新闻常把嫌疑人描述为“asian man”。

这一节的方法论价值在于：它没有停留在“数据有偏见”这种口号，而是把偏见拆成可测量的共现和情感，并明确说明“这只是初步分析”。它也没有做交叉性分析（比如种族与性别的交叉），这是论文自己承认的局限。

![数据体检的四类指标](images/fig05-pile-audit.png)

*图 5：语言、脏话、性别共现、情感与同意的可视化摘要；所有分析都是初步的、共现层面的。*

## 08 | 同意与法律：三个层级、五个数据集、一场 fair use 论证

The Pile 最容易被跳过、也最值得读的部分，是第 6.5 节和第 7 节。它讨论了两个常被混为一谈的问题：**同意**和**版权**。

### 同意的三个层级

论文把数据的可用性分成三层：

1. **公开数据**：在互联网上可以自由、容易地获得；不包括付费墙内容，也不包括只能通过种子或暗网获得的内容；
2. **ToS 合规数据**：获取和使用方式符合数据托管方的服务条款；
3. **作者同意数据**：原作者同意数据被用于研究，或者按常理，作者不会预期自己的数据被排除在研究之外。

论文采用了一个严格模型：**模糊或未知的同意，一律视为不同意。**

然后它指出一个容易被忽略的事实：ToS 合规不等于作者同意。人们通常不读服务条款；平台也不是版权持有人。论文特别点名：

- **Books3 和 OpenSubtitles** 的使用符合托管方的 ToS，但托管方并不是数据的权利持有人，所以这种“合规”有误导性；
- **Enron Emails** 是美国政府在刑事调查中收集的，当事人知道这件事，但没有能力同意它被纳入任何数据集；
- 有 **5 个子集**既不是以 ToS 合规方式收集/分发，也没有作者同意；论文在表 5 里逐个标注了状态。

论文的立场是：与其假装“一切都合规”，不如把每个子集的同意状态写清楚，让使用者自己判断。

### 版权：一场美国 fair use 论证

论文用了不少篇幅论证：在美国法律下，把版权文本用于语言模型训练，可能构成 fair use。它的论据有三条：

1. **非商业、非营利使用**：引用 Sony Corp. v. Universal City Studios（1984）等判例，认为非商业使用更可能被认定为 fair use；
2. **转换性使用**：原始文本的形式对语言建模没用，语言模型的形式对原始文本的用途也没用；这种“双向不替代”是转换性的；
3. **全文是必要的**：语言模型需要长距离依赖，必须用全文；引用 Kelly v. Arriba Soft、Authors Guild v. Google 等判例，说明“用全文”并不必然被排除在 fair use 之外。

论文同时提醒：**不仅是“用版权数据训练”可能有法律问题，“处理和分发”也可能。** 这一点常被忽略。不同国家的法律不同，论文的讨论只针对美国，而且明确声明“不是法律建议”。

为了让使用者更容易合规，论文公开了 Pile 的复现代码，可以按组件排除某些数据。但论文也承认，它没有足够的元数据来判断哪些文本受版权保护，只能在组件级别做粗略排除。

这一节在今天看仍然不过时。后来关于 LLM 训练数据的诉讼、许可、opt-out 争论，基本都在这几个问题上打转：**同意、转换性、全文、分发。**

## 09 | 更广影响：AI 时间线与“看过坏内容”

论文第 7 节还讨论了更广的影响，分两个角度：加速 AI 时间线，以及不对齐语言模型的风险。

### 加速 AI 时间线

论文承认，Pile 这样的数据集可能加速强大 AI 的到来；而强大 AI 的对齐问题还没有解决。它列了三个务实的回应：

1. 由于人类竞争、好奇心和文化的多样性，完全停止技术发展极其困难，甚至不可能；
2. AI 发展本质上是实验性的，对齐问题只能通过开发、测试和（希望是非存亡性的）失败来解决；
3. 强大的语言模型必须能够“看到”道德上有问题的内容，而不在输出中采纳它。

论文的结论不是“所以不要做”，而是“接受 Pile 可能加速时间线，但希望通过文档化建立最佳实践”。这是一种典型的 EleutherAI 式立场：**先把东西做出来，同时把风险写清楚。**

### 负面语言模型输出

论文对“训练数据里有坏内容”有一个很明确的观点：**从训练集侧过滤不是根本解。**

它的类比是：一个人读到种族主义内容，不会立刻采纳种族主义观点；他可能理解它，但可以选择不照着说。语言模型也需要这种能力：理解坏内容，但决定不复制。论文认为，这种“理解但不采纳”的能力是未来研究的关键；有了它，模型可以用“更脏”的数据，而不用太担心。

但论文也承认，当前技术还做不到这一点，所以它做了一些编辑决策：

- 排除 **US Congressional Record**：其中有大量极端种族主义内容，不适合作为通用语言模型数据；
- 排除 **fanfiction**：主要是后勤原因，有更容易获得的数据；
- 排除 **Literotica**：短篇色情小说，包含大量刻板印象（包括种族恋物癖），论文不放心把它放进 Pile。

这段讨论在 2020 年的数据集论文里很少见。它把数据工程和 alignment 放在同一张桌子上，而不是把“数据”当成中性的背景。

## 10 | 局限与争议：论文自己承认了什么

把正文、附录和模型卡放在一起，可以列出十条局限：

1. **没有全 Pile 去重。** 只在 OpenWebText2 和 Pile-CC 内部做了文档级去重；重复率约 28% / 26%；训练/验证/测试之间仍可能有重复。
2. **英语为主。** 约 97.4% 英语；语言识别对低资源语言不可靠；多语言 Pile 是未来工作。
3. **没有做下游泄漏过滤。** 论文的理由是无法预判所有下游评测，任何固定选择都会过时；它鼓励使用者自己去掉重叠。这很坦诚，但也把责任推给了下游。
4. **偏见分析是初步的。** 共现、模板、情感分类器都有局限；只统计了 he/she 两个代词；没有交叉性分析；没有因果结论。
5. **同意与版权没有完全解决。** 5 个子集不满足 ToS + 作者同意；fair use 论证只适用于美国，而且不是法律建议；按组件排除只是粗略方案。
6. **数据质量不均匀。** GitHub 没有质量过滤；DM Mathematics 的 BPB 一直很高；网页子集仍有模板噪声；不同子集的年代跨度很大（PG-19 是 1919 年前，arXiv 截止 2020 年 7 月）。
7. **评测范围有限。** 训练对比只用了 1.3B 模型，论文报告的是单次训练结果，没有给出方差估计；BPB 测的是似然，不是生成质量、对话能力或多步推理。
8. **GPT-3 尺寸是假设。** ada/babbage/curie/davinci 对应 2.7B/6.7B/13B/175B 只是论文的假设，不是 OpenAI 公开信息；GPT-3 评测只用了十分之一测试集（除了 Ubuntu IRC、BookCorpus2、PhilPapers）。
9. **基准会漂移。** Pile 的测试集是固定的，但随着社区使用，污染风险会上升；论文没有 canary 或动态更新机制。
10. **“记录而不删除”是一个立场，不是万能解。** 它让问题可见，但把缓解责任留给下游；在产品场景里，仍然需要额外的安全过滤和红队测试。

最值得记住的是前三条：**没有全量去重、英语为主、没有下游泄漏过滤。** 这三个问题在今天的大模型数据里仍然存在，只是规模更大了。

## 11 | 遗产：The Pile 之后

The Pile 不是当时最大的数据集，也不是唯一的多来源数据集，但它在几个方向上留下了长期影响。

**第一，它成了开源模型的标准训练语料之一。** 后来的 GPT-Neo、GPT-J、GPT-NeoX、Pythia 等开源模型都用过 The Pile 或其衍生版本。这让 Pile 从一个数据集变成了一个社区基础设施。

**第二，它成了跨域评测的常用基准。** Pile 的逐子集 BPB 被用来衡量模型在不同领域上的泛化能力；后来的 Gopher 等模型也把 Pile 的 PG-19、arXiv、FreeLaw 等子集作为语言建模评测任务。Pile 的测试集只有 1 GiB 量级，但覆盖的领域很宽，这是它的价值。

**第三，它把数据文档变成了论文的一部分。** datasheet、data statement、偏见分析、同意表、法律讨论——这些在今天的大模型报告里越来越常见，但在 2020 年并不普遍。The Pile 是一个早期的、比较完整的样本。

**第四，它暴露了后来数据工作的主线。** 去重、语言覆盖、同意与许可、基准污染、数据配比——这些问题在 Pile 之后没有被“解决”，而是被规模放大了。后来的 ROOTS、Dolma、FineWeb 等数据集，某种程度上都在继续回答 Pile 提出的问题：**怎么在更大规模上，既保留多样性，又把来源、处理、风险写清楚。**

从这个角度看，The Pile 的遗产不是 825GiB 这个数字，而是它把“数据从哪里来、怎么处理、有什么问题”变成了一个必须回答的问题。

## 12 | 结论：三句话

如果只记三句话：

1. **多样性是工程质量，不是口号。** 22 个来源、按质量加权、逐子集清洗，才有了跨域泛化；Pile-CC 只是其中一部分，学术、书籍、代码、法律才是它和纯网页数据的分水岭。
2. **数据是评测，也是审计对象。** 逐子集 BPB 暴露了模型在学术、代码、数学、法律上的知识盲区；脏话、性别、宗教、种族分析暴露了数据的边界；这些都不是“训练完再说”的事。
3. **数据集的终点不是“发布”，而是“可复现、可审计、可退出”。** 公开处理代码、记录每个子集的来源和风险、允许按组件排除——这些工程细节，和 825GiB 本身一样重要。

用一句话收束：

**The Pile 证明了“多来源 + 高质量 + 可复现”的数据配方能把语言模型推到更广的领域，也用完整的证据说明：多样性不是免费的，清洗不是越狠越好，数据的同意、版权和偏见不会因为规模变大而自动消失；真正的下一步，是把数据配比、去重、语言覆盖和文档化一起做好。**

## 参考文献

1. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. 2020. arXiv:2101.00027.
2. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
3. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
4. Kaplan, J., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
5. Rosset, C. Turing-NLG: A 17-billion-parameter language model by Microsoft. Microsoft Blog, 2019.
6. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
7. Wenzek, G., et al. CCNet: Extracting High Quality Monolingual Datasets from Web Crawl Data. LREC 2020. arXiv:1911.00359.
8. Conneau, A., et al. Unsupervised Cross-lingual Representation Learning at Scale. ACL 2020. arXiv:1911.02116.
9. Gokaslan, A., and Cohen, V. OpenWebText Corpus. 2019.
10. Zhu, Y., et al. Aligning Books and Movies: Towards Story-like Visual Explanations by Watching Movies and Reading Books. ICCV 2015.
11. Kobayashi, S. Homemade BookCorpus. 2018.
12. Presser, S. Books3. 2020.
13. Rae, J. W., et al. Compressive Transformers for Long-Range Sequence Modelling. ICLR 2020. arXiv:1911.05507.
14. Tiedemann, J. Finding Alternative Translations in a Large Corpus of Movie Subtitles. LREC 2016.
15. Saxton, D., et al. Analysing Mathematical Reasoning Abilities of Neural Models. ICLR 2019. arXiv:1904.01557.
16. Koehn, P. Europarl: A Parallel Corpus for Statistical Machine Translation. MT Summit 2005.
17. Klimt, B., and Yang, Y. The Enron Corpus: A New Dataset for Email Classification Research. ECML 2004.
18. Endrédy, I., and Novák, A. More Effective Boilerplate Removal – the GoldMiner Algorithm. Polibits, 2013.
19. Gebru, T., et al. Datasheets for Datasets. Communications of the ACM, 2021. arXiv:1803.09010.
20. Bender, E. M., and Friedman, B. Data Statements for Natural Language Processing. TACL 2018.
21. Blodgett, S. L., et al. Language (Technology) is Power: A Critical Survey of “Bias” in NLP. ACL 2020. arXiv:2005.14050.
22. Carlini, N., et al. Extracting Training Data from Large Language Models. USENIX Security 2021. arXiv:2012.07805.
23. Biderman, S., et al. Datasheet for the Pile. 2021. arXiv:2201.07311.
24. Biderman, S. Data Statement for the Pile. 2021.
25. Hardin, C. How to Shuffle a Big Dataset. 2018.
26. Rao, C. R. Generation of Random Permutations of Given Number of Elements Using Random Sampling Numbers. Sankhya, 1961.
27. Broder, A. Z. On the Resemblance and Containment of Documents. Compression and Complexity of Sequences, 1997.
28. Lee, K., et al. Deduplicating Training Data Makes Language Models Better. ACL 2022. arXiv:2107.06499.
29. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
30. Rae, J. W., et al. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. 2021. arXiv:2112.11446.
