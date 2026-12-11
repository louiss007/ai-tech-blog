# Prefix-Tuning 论文精读：连续前缀的表达力、证据与边界

> 逐节拆解 ACL 2021 论文，回答三个问题：前缀为什么能替代微调、它赢在哪里、什么时候不够用
>
> 适合读者：用过 PEFT 或 prompt tuning，但想弄清 prefix-tuning 到底训练了什么的人

Prefix-tuning 经常被简化成一句话：训练几个 soft token，冻住模型，就能打平全量微调。

这句话只说对了一半。它确实冻结了语言模型，也确实只训练很少的参数；但它训练的不是输入层的几个词向量，而是**每一层、每一个前缀位置上的激活**。这个区别决定了它和后来的 prompt tuning、P-tuning 不是同一件事，也决定了它为什么能在表格到文本任务上打平微调，却在摘要任务上退了一步。

这篇精读按论文的结构走一遍：问题、方法、实验、机理、边界。重点不是记住 0.1% 这个数字，而是弄清这个数字背后交换了什么。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Prefix-Tuning: Optimizing Continuous Prompts for Generation |
| 作者 | Xiang Lisa Li, Percy Liang |
| 机构 | Stanford University |
| 发表 | ACL 2021；arXiv:2101.00190v2，2021 年 1 月 |
| 模型 | GPT-2 medium / large、BART-large |
| 任务 | 表格到文本（E2E、WebNLG、DART）、摘要（XSUM） |

论文的一句话结论是：

**冻结语言模型参数，只优化一段连续的、任务特定的前缀，让后续 token 把它当作「虚拟 token」来注意；在只训练约 0.1% 参数的情况下，表格到文本可以打平全量微调，低资源和外推设置更好，摘要任务则略有下降。**

三个关键数字：

- 表格到文本：E2E 和 WebNLG 各约 250K 可训练参数，DART 约 500K，对比 GPT-2 的 345M；
- 存储：论文口径是比全量微调少约 1000 倍；
- 低资源：在 E2E 的 50/100/200/500 条样本设置下，平均比全量微调高 2.9 BLEU。

这三个数字都有口径。0.1% 是任务特定参数，不是训练总计算量；1000 倍是存储，不是显存；2.9 BLEU 是 E2E 的平均值，不是所有任务。后面会逐条拆开。

论文发表于 2021 年初，正好卡在两条路线中间：一边是 GPT-3 的 in-context learning，不训练但受限于上下文窗口和离散 prompt；另一边是 adapter，参数少但要在每层插入新模块。Prefix-tuning 想回答的是：能不能既不改变模型结构，又比离散 prompt 更有表达力？

## 01 | 问题：全量微调贵在哪，轻量微调又缺什么

条件生成任务可以写成 p_φ(y|x)：输入是 x，输出是 y。表格到文本里，x 是线性化的表格，y 是描述；摘要里，x 是文章，y 是摘要。

全量微调为每个任务学一组新的 φ。问题是 φ 和整个模型一样大：GPT-2 有 774M 参数，GPT-3 有 175B。每多一个任务，就多一份完整副本，多一份存储、部署和运维。

已有的两条轻量路线，各有各的缺口。

**Adapter** 在 Transformer 层之间插入小模块，冻结原模型。Houlsby 等人的版本只增加约 2–4% 的任务参数，效果接近全量微调。但 adapter 改变了网络结构：前向要多走一层，带来额外计算；不同用户的 adapter 也很难在同一个 batch 里混跑。

**Prompting** 不训练任何参数，只在输入前拼一段自然语言指令和几个例子。GPT-3 靠这个做 in-context learning。但它的限制很硬：上下文窗口有限，离散 token 的搜索空间巨大，而且效果高度依赖模型规模。论文脚注里写得很直接：在初步实验里，GPT-2 和 BART 用自然语言指令都失败了，只有 GPT-3 例外。

还有一条中间路线：不优化离散 token，而优化连续的词嵌入。它比离散 prompt 更有表达力，因为不再要求向量对应真实单词；但如果只优化输入层嵌入，上层仍然由冻结的 Transformer 计算，表达力又不够。

论文把这条谱系写得很清楚：

```text
离散 prompt  <  只调输入嵌入  <  prefix-tuning  <  干预所有层的激活
```

Prefix-tuning 选择的位置是：优化前缀在**所有层**的激活，但不直接改写中间层的激活。它比只调嵌入更有表达力，又比逐层干预更克制。这个位置是整篇论文的方法核心。

## 02 | 方法：把前缀当作虚拟 token 的激活

全量微调的目标是最大化输出部分的对数似然：

```text
max_φ  Σ_{i∈Y_idx} log p_φ(z_i | h_<i)
```

Prefix-tuning 用的是同一个目标，只是把可训练参数从 φ 换成 θ。先看自回归语言模型。把输入和输出拼成 z=[x;y]，第 i 个时间步的激活记作 h_i。h_i 不是单个向量，而是所有层激活的拼接：

```text
h_i = [h_i^(1); ...; h_i^(n)]
```

Prefix-tuning 在序列最前面拼上一段前缀：

```text
z = [Prefix; x; y]
```

然后定义一个可训练矩阵 P_θ，形状是 |P_idx| × dim(h_i)。|P_idx| 是前缀长度，dim(h_i) 是每层激活拼起来后的维度。前缀位置的激活不再由 Transformer 计算，而是直接从这里取：

```text
h_i = P_θ[i, :]            if i ∈ P_idx
h_i = LM_φ(z_i, h_<i)      otherwise
```

语言模型参数 φ 冻结，只有前缀参数 θ 参与训练。目标函数和全量微调一样，都是最大化 y 的对数似然；变的只是可训练参数的集合。

这里有两个容易忽略的点。

**第一，前缀不是 token。** 它不经过词嵌入查表，也不对应任何真实单词。它是一组自由参数，直接作为激活注入。模型可以把它们当作「虚拟 token」来注意，但它们没有词表里的身份。

**第二，前缀影响的是所有后续位置。** 当前缀出现在左上下文里，即使后面的 x 和 y 位置仍然由 Transformer 计算，它们的激活也会通过注意力读到前缀。所以论文说，h_i 对所有 i 都是 P_θ 的函数：前缀位置直接复制，非前缀位置间接依赖。

对 encoder-decoder 模型，前缀要放两处：

```text
z = [Prefix; x; Prefix'; y]
```

编码器前放一段 `Prefix`，解码器前放一段 `Prefix'`。编码器是双向的，`x` 的每个位置都能看到 `Prefix`；解码器是自回归的，`y` 的每个位置能看到 `Prefix'` 和编码器输出。这样前缀既影响「从输入里读什么」，也影响「往输出里写什么」。

为什么是「所有层」？因为 dim(h_i) 把每一层的激活拼在一起，P_θ 的每一行实际上为每个前缀位置存了每一层的向量。GPT-2 里每个 key/value 的维度是 1024，前缀矩阵因此是「前缀长度 × 层数 × 每层维度」的量级。论文强调，prefix-tuning 优化的是前缀的所有层，而不是只优化输入嵌入。

![全量微调与前缀微调的对比](images/fig01-finetune-vs-prefix.png)

*图 1：全量微调为每个任务存一份完整模型；前缀微调只存一段前缀，基座共享。*

![前缀在自回归模型与 encoder-decoder 中的位置](images/fig02-prefix-architecture.png)

*图 2：自回归模型把前缀放在 x 前；encoder-decoder 在编码器和解码器前各放一段。*

## 03 | 训练细节：为什么直接优化前缀会不稳定

论文在初步实验里发现，直接更新 P_θ 对学习率和初始化很敏感，优化不稳定，效果还会略降。于是加了一层重参数化：

```text
P_θ[i, :] = MLP_θ(P'_θ[i, :])
```

P'_θ 是一个更小的矩阵，行数仍然是前缀长度，列数缩到 k：表格到文本取 512，摘要取 800。MLP 把 k 维映射回 dim(h_i)。训练完成后，重参数化部分可以整个丢掉，只保存 P_θ。

这个设计的直觉是：不要让前缀参数直接暴露在优化器下，而是让它通过一个从低维到高维的 MLP 映射去适配每一层的维度。论文没有把它包装成理论，只说这是经验上更稳定的做法。

初始化也很关键。论文发现，在低资源设置下，随机初始化效果差、方差大；用真实单词的激活来初始化前缀，效果显著更好。更进一步，用任务相关词（如 “summarization”“table-to-text”）初始化，比任务无关词（正文举例 “elephant”“divide”，附录举例 “elephant”“banana”）略好，但只要是真实单词，就比随机好。

这个发现和「尽量保留预训练模型」的思路一致：初始前缀落在语言模型已经理解的激活区域里，优化从一个小扰动开始，而不是从噪声开始。

论文给出的默认训练配置是：10 个 epoch、batch size 5、学习率 5e-5、前缀长度 10。但附录的表 5 按数据集做了覆盖，实际配置并不统一：

| 数据集 | 学习率 | Epoch | Batch | 前缀长度 |
|---|---|---|---|---|
| E2E | 8e-05 | 5 | 10 | 5 |
| WebNLG | 5e-05 | 5 | 5 | 5 |
| DART | 5e-05 | 10 | 5 | 10 |
| XSUM | 5e-05 | 30 | 14 | 100 |

训练成本方面，论文报告在 22K 样本上，prefix-tuning 每 epoch 约 0.2 小时，全量微调约 0.3 小时。省的是梯度和优化器状态，不是前向计算；冻结的基座仍然要跑完整个前向和反向。

## 04 | 实验设置：四个数据集与两类基线

论文选了四个生成数据集，覆盖从单领域到开放领域、从短输出到长输入：

| 数据集 | 任务 | 规模与特点 |
|---|---|---|
| E2E | 表格到文本 | 约 50K 样本，8 个字段，单一餐厅领域，平均输出 22.9 词 |
| WebNLG | 表格到文本 | 22K 样本，14 个领域，训练见 9 类、测试另有 5 类未见，平均输出 22.5 词 |
| DART | 表格到文本 | 82K 样本，开放领域，来自 WikiSQL、WikiTableQuestions、E2E、WebNLG，平均输出 21.6 词 |
| XSUM | 摘要 | 225K 样本，新闻文章，平均输入 431 词、输出 23.3 词 |

模型方面，表格到文本用 GPT-2 medium 和 GPT-2 large（论文写作 345M 参数），摘要用 BART-large。输入表格被线性化成 `name : Starbucks || type : coffee shop` 这样的文本；摘要输入截断到 512 个 BPE token。

基线有四个：全量微调、只调最后两层（FT-top2）、adapter 3%、adapter 0.1%。其中同参数预算的比较是 adapter 0.1% 对 prefix 0.1%；adapter 3% 用来对照更高的参数预算。

评测指标按数据集官方脚本：E2E 报 BLEU、NIST、METEOR、ROUGE-L、CIDEr；WebNLG 报 BLEU、METEOR、TER；DART 额外报 MoverScore、BERTScore、BLEURT；XSUM 报 ROUGE-1/2/L。

一个容易被忽略的设计是 WebNLG 的 S/U/A 三列：S 是训练见过的类别，U 是只在测试出现的类别，A 是两者合并。很多「prefix 大幅超过微调」的说法，真正拉开差距的是 U 列，不是 S 列。

## 05 | 主结果：表格到文本，0.1% 打平或更好

先看 GPT-2 medium 的 BLEU。四个方法在三个数据集上的结果如下：

| 数据集 | 全量微调 | Adapter 3% | Adapter 0.1% | Prefix 0.1% |
|---|---|---|---|---|
| E2E | 68.2 | 68.9 | 66.3 | 69.7 |
| WebNLG（All） | 46.5 | 54.9 | 50.2 | 55.1 |
| DART | 46.2 | 45.2 | 42.4 | 46.4 |

E2E 上，prefix 比全量微调高 1.5 BLEU；DART 上基本打平，高 0.2；WebNLG 的 All 列高 8.6。但 WebNLG 的涨幅主要来自 Unseen 类别，下一节会单独拆。

和同参数预算的 adapter 0.1% 比，prefix 在三个数据集上分别高 3.4、4.9、4.0 BLEU，平均 4.1。这是论文最直接的「参数效率」证据：同样只训练 0.1%，前缀比 adapter 更有效。

GPT-2 large 上，趋势类似但不完全一致：

| 数据集 | 全量微调 | Prefix 0.1% |
|---|---|---|
| E2E | 68.5 | 70.3 |
| WebNLG（All） | 55.5 | 56.3 |
| DART | 47.0 | 46.7 |

E2E 高 1.8，WebNLG 高 0.8，DART 低 0.3。论文的结论是「comparable or better」，不是「全面碾压」。DART 上的这 0.3 说明：0.1% 的前缀不是在所有数据分布上都稳赢全量微调。

论文还给了 SOTA 参照：E2E 上 prefix 的 69.7 高于 SOTA 的 68.6；WebNLG 上 SOTA 是 63.9 / 52.8 / 57.1（Seen / Unseen / All），prefix 是 62.9 / 45.6 / 55.1，Unseen 和 All 仍低于 SOTA；DART 没有官方模型。这个对比提醒：prefix 的比较对象是「同参数预算的轻量方法」和「全量微调」，不是「所有已发表系统」。

![E2E 与 DART 上的 BLEU 对比](images/fig03-table-to-text.png)

*图 3：GPT-2 medium，E2E 与 DART 的 BLEU；prefix 在 E2E 略高，DART 基本打平。*

还有一个存储账值得算一下。E2E 和 WebNLG 的前缀约 250K 参数，DART 约 500K，GPT-2 是 345M。250K / 345M 约 0.072%，500K / 345M 约 0.145%。论文统一说「约 0.1%」，是一个方便的口径；「1000 倍」也是量级说法，实际在 690 倍到 1380 倍之间。真正部署时，基座仍然要存一份，省下来的是每个任务的增量。

## 06 | 摘要：同一方法在更复杂任务上的退步

表格到文本的好消息没有完整复制到摘要。XSUM 上，BART-large 的结果是：

| 方法 | ROUGE-1 | ROUGE-2 | ROUGE-L |
|---|---|---|---|
| 全量微调 | 45.14 | 22.27 | 37.25 |
| Prefix 2% | 43.80 | 20.93 | 36.05 |
| Prefix 0.1% | 42.92 | 20.03 | 35.05 |

2% 参数时，ROUGE-L 是 36.05，比全量微调的 37.25 低 1.2；0.1% 时降到 35.05，低 2.2。论文的措辞是「slightly underperforms」，没有回避这个退步。

为什么表格到文本能打平，摘要不行？论文给了三个差异：

1. XSUM 的样本量约为三个表格数据集的 4 倍；
2. 输入文章比线性化表格长 17 倍；
3. 摘要可能更复杂，需要阅读理解，从长文里判断哪些内容重要。

这三个差异指向同一个问题：前缀的容量和位置预算。前缀长度有限，能承载的任务信息有限；输入越长、任务越复杂，光靠一段前缀去「指挥」冻结的模型就越吃力。表格到文本的输入是结构化、短、字段明确的，前缀更容易抓住要点。

这也是读这篇论文时最该保留的判断：**prefix-tuning 的有效性依赖任务形态，不是所有生成任务都吃这一套。**

![XSUM 上的 ROUGE 对比](images/fig04-summarization.png)

*图 4：BART-large 在 XSUM 上，prefix 的 ROUGE 全面低于全量微调；2% 比 0.1% 更接近。*

## 07 | 低资源：前缀的主场

论文在 E2E 和 XSUM 上构造低资源设置：从全量数据里采样 50、100、200、500 条训练样本，每个规模采样 5 个不同的子集，每个子集跑 2 个随机种子，共 10 个模型取平均。开发集取训练集的 30%，用于选超参和早停。

结论是：数据越少，prefix 的相对优势越明显；数据变多，差距收窄。论文报告在 E2E 上平均高 2.9 BLEU。

这个数字要读准：2.9 BLEU 是 E2E 的，不是 XSUM 的。XSUM 用 ROUGE 评测，论文在低资源部分也给了 ROUGE 曲线，但没有把 2.9 这个 BLEU 数字套到摘要上。

低资源下的定性例子更能说明问题。论文 Figure 3 左侧给了一张表：

```text
name : The Eagle || type : coffee shop || food : Chinese
price : cheap || customer rating : average || area : riverside
family friendly : no || near : Burger King
```

真实评分是 average。全量微调在 100 条和 200 条样本时，生成了「low customer rating」，与表格不符；prefix 在同样数据量下生成了「average customer ratings」，是忠实的。论文的观察是：两种方法在低数据下都会漏掉表格内容（undergenerate），但全量微调更容易生成不真实的内容，prefix 更倾向于少说而不是说错。

这背后的解释不神秘：prefix 只训练极少的参数，低资源下过拟合风险更小；同时冻结的基座保留了预训练学到的语言知识，不需要靠少量样本重新学「怎么说人话」。

![低资源下的方向性结论与忠实度例子](images/fig05-low-data.png)

*图 5：左为低资源趋势示意（非逐点数值）；右为论文中的忠实度例子。*

## 08 | 外推：没见过的话题

外推（extrapolation）是这篇论文最有意思的部分：训练和测试覆盖不同主题，看模型能不能把任务能力迁移到没见过的领域。

**WebNLG** 天然适合做这个实验。训练和验证集包含 9 个 DBpedia 类别，测试集后半部分是 5 个训练时没见过的类别。结果如下：

| 方法 | Seen | Unseen | All |
|---|---|---|---|
| 全量微调（GPT-2 medium） | 64.2 | 27.7 | 46.5 |
| Prefix 0.1%（GPT-2 medium） | 62.9 | 45.6 | 55.1 |
| 全量微调（GPT-2 large） | 65.3 | 43.1 | 55.5 |
| Prefix 0.1%（GPT-2 large） | 63.4 | 47.7 | 56.3 |

在 Seen 类别上，prefix 反而略低：medium 低 1.3，large 低 1.9。但在 Unseen 类别上，prefix 大幅领先：medium 高 17.9，large 高 4.6。All 列的提升几乎全部来自 Unseen。

这个对比很关键。它说明 prefix 不是「在所有地方都更强」，而是在**分布偏移**时更稳。论文的解释是：冻结预训练参数保留了通用语言知识，模型不需要为了拟合训练类别而改写整个网络，因此面对新类别时退化更少。Adapter 也有类似的外推优势，说明这可能是「保留基座」这个共同属性的作用，而不是 prefix 独有的机制。论文也明确说，原因仍是开放问题。

![WebNLG 上 Seen 与 Unseen 的 BLEU](images/fig06-webnlg-seen-unseen.png)

*图 6：GPT-2 medium 在 WebNLG 上，prefix 的 Seen 略低，Unseen 大幅领先；All 的提升由 Unseen 驱动。*

**XSUM** 上，论文构造了两个外推切分：

- news-to-sports：用新闻训练，用体育测试；
- within-news：用 world、UK、business 训练，用其余新闻子领域测试。

| 切分 | 方法 | ROUGE-1 | ROUGE-2 | ROUGE-L |
|---|---|---|---|---|
| news-to-sports | 全量微调 | 38.15 | 15.51 | 30.26 |
| news-to-sports | Prefix | 39.23 | 16.74 | 31.51 |
| within-news | 全量微调 | 39.20 | 16.35 | 31.15 |
| within-news | Prefix | 39.41 | 16.87 | 31.47 |

两个切分、三个指标，prefix 全部更高。幅度不大，但方向一致。

定性上，论文的观察是：面对未见类别，prefix 更倾向于漏掉表格内容（undergenerate），全量微调更倾向于生成与表格不符的内容（untruthful）。前者是「少说」，后者是「说错」；在生成任务里，少说通常比说错更容易被接受。

![XSUM 两个外推切分上的 ROUGE](images/fig07-extrapolation.png)

*图 7：news-to-sports 与 within-news 两个切分上，prefix 在三个 ROUGE 指标上都略高。*

## 09 | 内在评估：前缀该多长、放在哪、怎么初始化

论文第 7 节做了四组消融，回答的是「前缀本身怎么设计」。

**前缀长度。** 性能随前缀长度增加先升后降，阈值在摘要约 200、表格到文本约 10。超过阈值后，训练损失继续下降，但测试性能略降，说明开始过拟合。论文还提到，更长的前缀对推理速度影响可以忽略，因为整段前缀的注意力计算在 GPU 上是并行的。但「速度影响小」不等于「没有成本」：前缀仍然占用序列位置和 KV 缓存。

**只调嵌入 vs 全前缀。** 论文把「只优化虚拟 token 的输入嵌入、上层交给 Transformer」作为消融，叫 embedding-only。E2E 上，完整 prefix 的 BLEU 是 69.7；embedding-only 在长度 10 时只有 62.2，长度 20 时 61.9，长度 1 时 48.1。差距很大，说明只调输入层不够表达任务。

论文由此给出表达力链：

```text
离散 prompt  <<  只调嵌入  <<  prefix-tuning
```

离散 prompt 被 embedding-only 上界住，因为离散 token 的嵌入必须对应真实单词；prefix 又比 embedding-only 更有表达力，因为它优化所有层。

**前缀 vs 中缀。** 把可训练激活放在 x 和 y 之间，叫 infix-tuning。E2E 上，infix 的 BLEU 在 66.7–67.9 之间，低于 prefix 的 69.7。论文的解释是：prefix 能影响 x 的编码和 y 的生成，infix 只能影响 y 的生成。

**初始化。** 低资源下，真实单词激活初始化显著优于随机初始化；任务相关词略优于任务无关词。这个结论在论文 Figure 5 和附录 Figure 7 都有。

| 配置（E2E） | BLEU | ROUGE-L |
|---|---|---|
| Prefix | 69.7 | 71.4 |
| Embedding-only，长度 10 | 62.2 | 66.4 |
| Embedding-only，长度 20 | 61.9 | 65.6 |
| Infix，长度 10 | 67.2 | 69.9 |
| Infix，长度 20 | 66.7 | 70.0 |

![前缀长度与前缀变体的消融](images/fig08-intrinsic.png)

*图 8：左为前缀长度的示意曲线；右为 E2E 上完整前缀、只调嵌入、中缀的 BLEU。*

## 10 | 讨论：三个被低估的性质

论文第 8 节讨论了 prefix-tuning 的工程性质，这部分比主结果更值得今天回看。

**个性化。** 如果每个用户是一个独立任务，可以为每个用户训练一段前缀。新增用户就加一段前缀，删除用户就删掉，不会交叉污染。这比每个用户存一份全量模型便宜得多，也比 adapter 更容易做隔离。

**跨用户 batching。** 这是 prefix 相对 adapter 的一个结构性优势。多个用户共享同一个冻结的 LM，只是前缀不同；把各自的前缀拼到输入前，就可以在同一个 batch 里跑。Adapter 的个性化模块插在共享层之间，不同用户的 adapter 很难在同一个 batch 里混跑（除非用专门的路由或 mask）。

**归纳偏置。** Prefix 和 adapter 都冻结预训练参数，外推实验里都表现更好。论文的假设是：保留在通用语料上学到的参数，有助于迁移到训练时没见过的领域。但这只是相关性证据，论文自己说「原因仍是开放问题」。

论文还引用了 Aghajanyan 等人的内在维度工作：过参数化模型的有效维度远小于参数维度，存在低维重参数化，效果可以接近全量微调。这解释了为什么只更新一小部分参数也能做好下游任务。Prefix-tuning 是这条线索上的一个生成任务实例。

## 11 | 边界与口径：十二条容易读错的结论

1. **0.1% 是任务特定参数，不是训练计算量。** 冻结基座仍然要跑前向和反向；省的是梯度、优化器状态和每任务存储。
2. **1000 倍是存储口径，且是量级。** 250K / 345M 约 0.072%，500K / 345M 约 0.145%，实际在 690–1380 倍之间。
3. **「comparable」不是「全面更好」。** 表格到文本可以打平或略好，摘要明确略低；DART large 上 prefix 还低 0.3。
4. **前缀不是 token，也不是输入嵌入。** 它是每一层、每个前缀位置的激活；只调输入嵌入的 embedding-only 明显更差。
5. **前缀占用上下文预算。** 更长的前缀对推理速度影响小，但会占序列位置和 KV 缓存；过长还会过拟合（阈值约 10 / 200）。
6. **主结果没有误差棒。** 低资源结果是 10 个模型平均；主表里零点几 BLEU 的差异不要过度解读。
7. **WebNLG 的提升主要来自 Unseen。** Seen 列 prefix 反而略低；引用「+8.6」时要说清是 All，且由 U 驱动。
8. **不同任务用不同基座。** 表格到文本是 GPT-2，摘要是 BART-large；跨任务的数字不能直接横比。
9. **XSUM 的全量微调行来自 Lewis et al. (2020)，不是论文重跑。** Prefix 行才是这篇论文的训练结果。
10. **低资源 +2.9 BLEU 是 E2E 的。** 不是 XSUM，也不是所有任务的统一增益。
11. **外推优势不是 prefix 独有。** Adapter 也表现好，说明可能是「冻结基座」的共同作用；机制未定论。
12. **这是 2021 年的栈。** GPT-2 345M、BART-large、单数据集摘要；论文没有在 GPT-3 上做规模化实验，「潜力」不是「证据」。

还有两个小口径值得记：

- 正文说初始化用任务无关词 “elephant”“divide”，附录写的是 “elephant”“banana”，例子不一致，不影响结论；
- 表 1 里 GPT-2 large 的 Prefix 行没有标 0.1%，但论文的对比口径仍是 0.1% 量级。

## 12 | 结论：Prefix-Tuning 真正贡献了什么

如果只记三句话：

1. **训练对象变了。** 不是权重，不是离散 prompt，也不是输入嵌入，而是每一层、每个前缀位置的连续激活；语言模型完全冻结。
2. **证据有明确的边界。** 0.1% 参数在表格到文本上打平或略好，低资源和外推更好，摘要有 1–2 个 ROUGE 点的退步；它赢在「任务形态匹配 + 分布偏移」，不是无条件更强。
3. **它打开了一条路线。** 连续前缀、软 prompt、P-tuning、prompt tuning 都在这条线上；后来的 LoRA 又把它和低秩权重更新并列，成为 PEFT 的两大分支。

用一句话收束：

**Prefix-tuning 不是把 prompt 写得更长，而是把 prompt 从 token 空间搬到激活空间；它省的是每个任务的增量，不是基座；它有效的范围是生成任务里数据不充分、分布会漂移的场景。**

这也是今天看 PEFT 时最值得保留的判断：先问任务是不是「生成型、低资源、会漂移」，再问前缀长度和初始化，最后才看参数排行榜。0.1% 从来不是免费的午餐，它只是把成本从「每个任务一份模型」换成了「每个任务一段激活」。

## 参考文献

1. Li, X. L., & Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
2. Radford, A., et al. Language Models are Unsupervised Multitask Learners. 2019.
3. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
4. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
5. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
6. Lewis, M., et al. BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension. ACL 2020. arXiv:1910.13461.
7. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
8. Lin, Z., Madotto, A., & Fung, P. Exploring Versatile Generative Language Model via Parameter-Efficient Transfer Learning. Findings of EMNLP 2020.
9. Rebuffi, S.-A., Bilen, H., & Vedaldi, A. Learning Multiple Visual Domains with Residual Adapters. NeurIPS 2017.
10. Pfeiffer, J., et al. AdapterFusion: Non-Destructive Task Composition for Transfer Learning. EACL 2021. arXiv:2005.00247.
11. Shin, T., et al. AutoPrompt: Eliciting Knowledge from Language Models with Automatically Generated Prompts. EMNLP 2020. arXiv:2010.15980.
12. Liu, X., et al. GPT Understands, Too (P-Tuning). arXiv:2103.10385, 2021.
13. Lester, B., Al-Rfou, R., & Constant, N. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
14. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
15. Aghajanyan, A., Zettlemoyer, L., & Gupta, S. Intrinsic Dimensionality Explains the Effectiveness of Language Model Fine-Tuning. ACL 2021. arXiv:2012.13255.
16. Novikova, J., Dušek, O., & Rieser, V. The E2E Dataset: New Challenges for End-to-End Generation. SIGDIAL 2017. arXiv:1706.09254.
17. Gardent, C., et al. The WebNLG Challenge: Generating Text from RDF Data. INLG 2017.
18. Radev, D., et al. DART: Open-Domain Structured Data Record to Text Generation. NAACL 2021. arXiv:2007.02871.
19. Narayan, S., Cohen, S. B., & Lapata, M. Don't Give Me the Details, Just the Summary! Topic-Aware Convolutional Neural Networks for Extreme Summarization. EMNLP 2018. arXiv:1808.08745.
20. Keskar, N. S., et al. CTRL: A Conditional Transformer Language Model for Controllable Generation. arXiv:1909.05858, 2019.
