# Semi-supervised Sequence Learning 精读：预训练 + 微调的史前史

> 逐节拆解 Dai 与 Le 2015 年论文 Semi-supervised Sequence Learning（arXiv:1511.01432，NIPS 2015）
>
> 适合读者：想搞懂 GPT/BERT 之前，“无监督预训练 + 有监督微调”在 NLP 里怎么起步的人

2018 年，ULMFiT、GPT-1、BERT 接连出现，“先在大规模无标签文本上预训练，再在有标签任务上微调”成了 NLP 的默认范式。很多人把这条路线追溯到 2018 年，其实它的直接前身之一要再早三年：2015 年 11 月，Google 的 Andrew Dai 和 Quoc Le 提交了 Semi-supervised Sequence Learning。

这篇论文的想法很朴素：LSTM 在长文档上很难训，调参稍一激进就梯度爆炸；那就先让它在无标签文本上做一件更难但不需要标签的事——要么预测下一个词，要么把整篇文档读成一个向量再重建出来——再用得到的权重去初始化分类模型。作者在 IMDB、Rotten Tomatoes、20 Newsgroups、DBpedia 四个文本数据集上做了实验，结论是预训练让 LSTM “更稳、泛化更好”。

这篇论文后来常被一句话带过：“Dai 和 Le 最早提出用语言模型预训练再微调，但需要数百万篇域内文档。”这句话不算错，但它只抓住了论文的一面。全文要反复拆三件事：

第一，**这篇论文的预训练不是“通用预训练”，而是“同域预训练”。** 基础结果里，IMDB 用 IMDB 的无标签文本、20 Newsgroups 用 20 Newsgroups 的训练文本、DBpedia 用 DBpedia 的训练文本。它和 ULMFiT 的“通用语料预训练 + 目标域微调”是两种不同的迁移设定。Rotten Tomatoes 上最漂亮的 16.7%，还额外用了 790 万条 Amazon 影评。所以“无标签数据有用”是真的，但“通用预训练”在这篇里还不是主角。

第二，**Table 1 里的“SA-LSTM”不是同一种方法。** IMDB 的 7.24% 是普通 SA-LSTM；Rotten Tomatoes 的 16.7% 是 SA-LSTM 加外部 Amazon 数据；DBpedia 的 1.19% 是三层 SA-LSTM 加 linear label gain。普通 SA-LSTM 在 DBpedia 上是 2.34%，反而输给此前最好的 1.74%；在 Rotten Tomatoes 上是 20.3%，也输给 CNN-non-static 的 18.5%。所以“一个方法在所有数据集上超过此前最好”这句话，要按“每个数据集选最佳配置”来读。

第三，**论文最扎实的贡献是“稳定性”，不是“刷榜”。** 它证明预训练能把 LSTM 从“加隐藏单元、加反传步数就崩”变成“这些超参怎么动都不太崩”，这是让循环网络在长文档上真正可用起来的关键。但论文没有报告多次运行的均值或方差，很多一到两个百分点的提升，在单次运行和小测试集上可能只是噪声。

这篇文章会沿论文结构走：先看问题，再看两种预训练目标和三个辅助技巧，然后逐个数据集看实验，最后做批判性阅读，把它放回预训练与微调的历史里。重点不只是复述结论，而是把每个数字的口径、每个技巧的代价、以及论文没有验证的部分讲清楚。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Semi-supervised Sequence Learning |
| 作者 | Andrew M. Dai、Quoc V. Le |
| 机构 | Google Inc. |
| 发表 | arXiv:1511.01432，2015-11-04 首次提交；NIPS 2015 |
| 定位 | 用无监督目标预训练 LSTM，再在有标签文本分类任务上全量微调；是 2018 年“预训练 + 微调”浪潮的早期直接前身之一 |
| 两种预训练 | LM-LSTM：预测下一个词；SA-LSTM：读入整篇再重建整篇，编码器与解码器共享权重 |
| 基座 | 标准 LSTM（输入门、遗忘门、输出门）；IMDB 用 1,024 记忆单元、512 维输入嵌入 |
| 评测 | IMDB、Rotten Tomatoes、20 Newsgroups、DBpedia、CIFAR-10 |
| 主结果 | 按每个数据集的最佳配置，4 个文本数据集都追平或超过此前最好；CIFAR-10 上 LM 预训练有增益，但远不及卷积网络 |
| 辅助技巧 | 输入维度 dropout、词 dropout、linear label gain、joint training、截断 BPTT |
| 代码 | 论文未附公开代码链接 |

把论文压成一句话：

**用同域无标签文本，先以“预测下一个词”或“读入整篇再重建整篇”为目标预训练一个 LSTM，再把词嵌入和循环权重一起放到有标签的分类任务上微调；预训练显著稳定了长文档上的 LSTM 训练，并在 IMDB、Rotten Tomatoes、20 Newsgroups、DBpedia 上追平或超过此前的单任务最好结果——但 Table 1 的“SA-LSTM”并不是同一种配置，RT 的 16.7% 依赖 790 万条外部影评，DBpedia 的 1.19% 依赖三层网络加 linear label gain。**

论文自己列出的贡献可以概括为五条：

- 提出两种无监督预训练目标：循环语言模型、序列自编码器。
- 证明预训练能让 LSTM 在长文档上稳定训练，并泛化更好。
- 在 4 个文本数据集上追平或超过此前最好结果，在 CIFAR-10 上验证 LM 目标可以跨模态。
- 探索 linear label gain、joint training 等辅助训练技巧。
- 给出“无标签数据可以在一定程度上替代有标签数据”的实证。

先把十个容易混的概念摆清楚：

| 概念 | 含义 | 在这篇论文里 |
|---|---|---|
| 循环语言模型（LM） | 给定前缀，预测下一个 token | 去掉自编码器的编码器部分，只保留“预测下一个词” |
| 序列自编码器（SA） | 读入整个序列到一个向量，再重建输入 | 编码器与解码器共享权重，EOS 之后开始重建 |
| SA-LSTM | 用序列自编码器初始化的 LSTM | 论文主推的方法 |
| LM-LSTM | 用循环语言模型初始化的 LSTM | 论文的对照方法 |
| linear label gain | 每个时间步都加分类损失，权重从 0 线性升到 1 | 把梯度注入更早的时间步 |
| joint training | 分类任务与自编码器联合训练 | IMDB 上反而明显更差 |
| 截断 BPTT | 反向传播只保留最近若干步 | 论文从序列末尾回传 400 步 |
| 输入维度 dropout | 随机丢弃词嵌入的维度 | IMDB 80%、RT 95%、20NG 70% |
| 词 dropout | 随机把输入词替换成未知词或丢弃 | RT 50%、20NG 75% |
| 同域无标签预训练 | 预训练语料与目标任务同分布 | 基础结果都是同域；RT 额外用了外部数据 |

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 问题、两种方法、五条贡献 | 00–01 |
| §2 SA and recurrent LMs | 序列自编码器、循环语言模型的定义与假设 | 02–03 |
| §3 Overview of methods | LSTM、SA-LSTM、LM-LSTM、linear gain、joint training | 04 |
| §4 Experiments | 5 个数据集、8 张表 | 05–11 |
| §5 Discussion | 总结 | 12–13 |
| Figure 1 | 序列自编码器 | 03 |
| Table 1–8 | 主结果与逐数据集结果 | 06–11 |

关键数字先放在这里：

| 数字 | 出处 | 说明 |
|---|---|---|
| 25,000 / 50,000 / 25,000 | §4.1 | IMDB 有标签训练 / 无标签训练 / 测试 |
| 241 / 2,526 | §4.1 | IMDB 平均 / 最长词数 |
| 10,662 | §4.2 | Rotten Tomatoes 文档数，80/10/10 切分 |
| 22 / 52 | §4.2 | RT 平均 / 最长词数 |
| 11,293 / 7,528 | §4.3 | 20 Newsgroups 训练 / 测试 |
| 267 / 11,925 | §4.3 | 20NG 平均 / 最长词数 |
| 560,000 / 70,000 | §4.4 | DBpedia 训练 / 测试 |
| 300 / 13,467 | §4.4 | DBpedia 平均 / 最长字符数 |
| 60,000 / 10 | §4.5 | CIFAR-10 图像数 / 类别数 |
| 约 500K / 128 | §4 | 预训练步数 / batch size |
| 400 | §4 | 截断 BPTT 的步数窗口 |
| 1,024 / 512 / 512 | §4.1 | IMDB LSTM 记忆单元 / 输入嵌入 / 分类隐藏层 |
| 512 / 128 | §4.4 | DBpedia 两层 LSTM 隐藏单元 / 字符嵌入 |
| 80% / 95% / 70% | §4.1–4.3 | IMDB / RT / 20NG 的输入维度 dropout |
| 50% / 75% | §4.2–4.3 | RT / 20NG 的词 dropout |
| 7.24% / 7.42% | Table 1、2 | IMDB SA-LSTM / 此前最好（Paragraph Vectors） |
| 16.7% / 18.5% | Table 1、4 | RT SA-LSTM（加 Amazon）/ 此前最好（CNN-non-static） |
| 15.6% / 17.1% | Table 1、6 | 20NG SA-LSTM / 此前最好（SVM + BoW） |
| 1.19% / 1.74% | Table 1、7 | DBpedia 三层 SA + linear gain / 此前最好 |
| 2.34% | Table 7 | DBpedia 普通 SA-LSTM，输给 1.74% |
| 20.3% / 18.6% / 16.7% | Table 4 | RT 普通 SA / 加 IMDB / 加 Amazon |
| 20.5% | Table 4 | RT 用 word2vec Google News 初始化的 LSTM |
| 13.50% / 86.5% | Table 2、§4.1 | IMDB 普通 LSTM 错误率 / 准确率 |
| 7.64% / 8.98% | Table 2、§4.1 | IMDB LM-LSTM，表格与正文矛盾 |
| 71.6% | Table 6 | 20NG 普通 LSTM + linear gain，灾难性结果 |
| 14.70% | Table 2 | IMDB SA-LSTM + joint training |
| 18.0% / 21.1% | Table 8 | CIFAR-10 两层 LM-LSTM / Conv DBN |
| 790 万 / 215,154 | §4.2 | Amazon 影评数 / Socher 等的额外标注短语数 |

下文用 Figure 指论文原图，用“图”指本文配图；两者编号不同，引用时注意区分。

## 01 | 问题：2015 年，LSTM 为什么还不好用

2015 年，循环神经网络在语音识别、机器翻译、语言建模上已经很活跃，但在文本分类上还不是主流。论文开篇就说得很直白：RNN 对序列建模很强，但用随时间反向传播（BPTT）训练它很困难；正因如此，尽管它擅长表示序列结构，却很少被用于文本分类这类 NLP 任务。

这个“困难”有两层。

第一层是**优化本身不稳**。论文在 IMDB 上的实验很有代表性：把隐藏状态设成 512 维、把反传截断到 400 步，再加上嵌入维度 dropout 和词 dropout，普通 LSTM 能到大约 86.5% 的测试准确率（约 13.5% 错误率），比当时多数基线差大约 5 个百分点。更麻烦的是，这个结果很脆弱：只要把隐藏单元调大、或者把反传步数调多，训练就很快崩掉，目标函数即便小心地做梯度裁剪也会爆炸。论文的结论是，LSTM 对长文档的超参数非常敏感。

第二层是**长程依赖难学**。文本分类的判别信号经常藏在相隔很远的词之间，比如修饰语和它的对象被很多无关词隔开。按理说，保留顺序信息的循环模型应该比词袋、n-gram 更强；但因为难训，实际做分类时大家还是更愿意用词袋加线性模型，或者用卷积网络。

在预训练这条线上，2015 年之前主要有几种做法：

- **词向量。** Word2Vec、GloVe 只预训练模型的第一层；任务模型的主体仍然从零训练。
- **上下文表示。** 后来的 CoVe、ELMo 用其他任务提供上下文相关的表示，但主任务模型还是从零训练，预训练表示常被冻结或拼接。
- **无监督文档/句子向量。** Paragraph Vectors 学文档向量，Skip-Thought 学句子向量，但它们要么不容易微调，要么根本不微调。

论文对 Skip-Thought 的定位说得很清楚：它和本文相关，但有两处不同。第一，Skip-Thought 的目标更难，因为它要预测相邻句子；第二，Skip-Thought 是纯无监督学习，没有微调。本文强调的是“无监督预训练 + 有监督微调”这条组合路线。

作者相信，相比 Paragraph Vectors 这类无监督序列学习方法，他们的半监督方法有一个优势：**容易微调**。这是全文的立论基础——预训练不是为了得到一个固定的特征提取器，而是为了得到一个更好的初始化。

![整体流程](images/fig01-pipeline.png)

*图 1：整体流程。先用同域无标签文本做无监督预训练（语言模型或序列自编码器），再把词嵌入和 LSTM 权重一起迁移到有标签的分类任务上微调。*

## 02 | 方法一：循环语言模型（LM-LSTM）

第一种预训练目标是最常见的语言模型：给定前面的词，预测下一个词。

在论文的框架里，循环语言模型就是“把序列自编码器的编码器部分去掉”，只留下解码器：一个 LSTM 从左到右读入文档，在每个时间步用当前隐状态预测下一个 token。预训练完成后，词嵌入和 LSTM 的权重被拿来初始化一个有监督的分类网络。

语言模型的直觉是：要学会预测下一个词，模型必须掌握词法、句法、语义和一定的篇章结构。这些知识对下游分类应该有用。论文用约 50 万步、batch size 128 来训练它，然后进入微调阶段。

但论文后来对语言模型有一个重要的保留意见。在 IMDB 的分析里，作者写道：用语言模型做初始化效果不错，但不如序列自编码器；一个可能的解释是，**语言建模是一个“短期目标”，隐状态主要捕捉的是预测接下来几个词的能力**，而不是记住整篇文档的内容。这个解释是推测性的，但它点出了两种目标的差别：语言模型关心“局部下一步”，序列自编码器关心“整篇的压缩与还原”。

值得一提的是，论文在 IMDB 上给出的 LM-LSTM 数字自相矛盾：正文说它达到 8.98%，Table 2 却写的是 7.64%。这不是一个可以忽略的小数点问题，而是论文内部口径没有对齐。后面批判性阅读会专门说。

## 03 | 方法二：序列自编码器（SA-LSTM）

第二种预训练目标是论文的主推方法：序列自编码器。

它的结构借自 seq2seq：一个循环网络做编码器，把输入序列读成一个隐状态；另一个循环网络做解码器，从这个隐状态出发，把输入序列重新生成出来。和标准的机器翻译 seq2seq 不同，这里的目标不是生成另一种序列，而是**重建输入序列本身**；而且编码器和解码器的权重是共享的（tied weights）。

用论文 Figure 1 的例子：输入是 “WXYZ”，编码器把它读成一个向量，解码器再把这个向量还原成 “WXYZ”。整个文档被压进最后一个隐状态，再展开重建。

为什么这会有用？论文给了一个假设，注意它明确写的是 hypothesis：**网络在读入之后，已经能够“记住”输入序列；再加上梯度存在捷径，所以序列自编码器是一个好的、稳定的初始化方式。** 换句话说，重建任务迫使模型把整篇文档的信息压进隐状态，这种“记忆 + 还原”的能力，可能比只预测下一个词更接近分类任务需要的“理解整篇”。

实现上，有几个细节值得记下来：

- 训练时让模型在读完所有输入词之后，再开始重建；输入序列末尾加一个句子结束标记（EOS），模型从 EOS 之后开始输出原序列。
- **前向不截断、不开窗**：模型完整读入整篇文档，不做窗口切分。
- **反向只回传最后 400 步**：为了速度和显存，截断 BPTT 只保留从序列末尾往前 400 步的梯度。
- 预训练约 50 万步，batch size 128；之后把词嵌入和 LSTM 权重一起拿去初始化分类网络。

第三点最容易被忽略。论文说“训练它重建整篇文档，不做任何截断或开窗”，但紧接着又说“反向传播只回传最后 400 步”。对一篇 2,526 词的 IMDB 影评、或者一篇 11,925 词的 20 Newsgroups 邮件来说，这意味着**前向确实读完了整篇，但重建损失的梯度主要落在序列尾部**。所以“重建整篇”更准确的理解是：前向完整读入，反向只在最后 400 步内优化。这个细节在后面讨论长文档效果时很重要。

和 Skip-Thought 相比，序列自编码器不预测相邻句子，而是重建自己；和 Paragraph Vectors 相比，它的权重可以直接微调，不是固定的文档向量。这两点差异，是论文认为自己方法更适合下游任务的理由。

![语言模型与序列自编码器](images/fig02-lm-vs-sa.png)

*图 2：两种预训练目标。左边是 LM-LSTM：读入前缀，预测下一个词；右边是 SA-LSTM：编码器把整篇读成一个隐状态，解码器再从它重建整篇，编码器与解码器共享权重。*

## 04 | 三个辅助技巧：linear label gain、joint training、输出位置

预训练解决“初始化”，微调阶段还有几个设计选择。论文主要试了三种。

### 4.1 默认：用最后一个时间步的输出分类

大多数实验里，分类器只读 LSTM 在最后一个时间步的隐状态，再接一个隐藏层和 softmax。这和当时很多序列分类模型的做法一致。

问题也很明显：如果关键信号出现在文档中间，而模型只读最后一步，信息就可能丢。对长文档尤其如此。

### 4.2 linear label gain：每个时间步都加损失

针对上面的问题，论文试了一个叫 linear label gain 的技巧：**在每个时间步都放一个分类目标，并让这些目标的权重从 0 线性增加到 1。** 这样，早期时间步也能收到梯度，模型不必只靠最后一步往回传。

这个想法来自视频分类里的多步监督（论文引的是 Ng 等 2015）。直觉是：让每一层、每一步都“顺便”学一点分类，可以缓解长序列上的梯度稀释。

结果非常分裂：

- 在 DBpedia 字符级任务上，它是全场最大的功臣：普通 LSTM 从 13.64% 降到 1.32%；和 SA-LSTM 组合后到 1.23%；三层 SA-LSTM 加它到 1.19%。
- 在 20 Newsgroups 上，它直接翻车：普通 LSTM 从 18.0% 变成 71.6%，几乎不可用。
- 在 IMDB 上，它也让结果变差：SA-LSTM 从 7.24% 变成 9.17%。

所以 linear label gain 不是“加上就更好”的通用技巧，而是一个高度依赖数据集和序列表示方式的选择。论文把它作为一个探索性组件报告，没有给出统一解释。

### 4.3 joint training：分类和重建一起训

第三个技巧是 joint training：把有监督的分类目标和序列自编码器的重建目标放在一起联合训练。

直觉上，这像是“边学任务边保持语言能力”，应该能防止遗忘。但 IMDB 的结果相反：普通 SA-LSTM 是 7.24%，joint training 是 14.70%，几乎翻倍。论文没有深入分析原因，但这个结果至少说明：**“先预训练、再微调”的两段式，在这篇论文里明显优于“联合训练”的一段式。**

![linear label gain](images/fig03-linear-label-gain.png)

*图 3：linear label gain。默认只在最后一步分类；linear label gain 在每一步都加分类损失，权重从 0 线性升到 1，把梯度注入更早的时间步。它在 DBpedia 上极有效，在 20 Newsgroups 上却是灾难。*

## 05 | 实验设置：五个数据集，一套预训练配方

论文在五个数据集上做实验，覆盖情感分析、主题分类和图像分类（下表用 RT 代指 Rotten Tomatoes，20NG 代指 20 Newsgroups）：

| 数据集 | 任务 | 类别数 | 训练 / 测试 | 长度（平均 / 最长） |
|---|---|---|---|---|
| IMDB | 情感分析 | 2 | 25,000 有标签 + 50,000 无标签 / 25,000 | 241 / 2,526 词 |
| RT | 情感分析 | 2 | 10,662 篇，80/10/10 切分 | 22 / 52 词 |
| 20NG | 主题分类 | 20 | 11,293 / 7,528 | 267 / 11,925 词 |
| DBpedia | 主题分类 | 14 | 560,000 / 70,000 | 300 / 13,467 字符 |
| CIFAR-10 | 图像分类 | 10 | 50,000 / 10,000 | 32×32 图像 |

这个组合是刻意拉开跨度的：IMDB 是长段落、中等规模；Rotten Tomatoes 是短句、小规模；20 Newsgroups 是超长邮件；DBpedia 是超大规模、字符级输入；CIFAR-10 则把“序列”换成图像的逐行像素，用来测试方法能否跨模态。

预处理方面，论文做了几件通用的事：

- 标点当作独立 token。
- DBpedia 里忽略非英文字符和词。
- 去掉只出现一次的词。
- 不做词干化，也不做词频加权。

预训练配方是统一的：约 50 万步，batch size 128，反向传播截断到 400 步。微调时，词嵌入和 LSTM 权重都参与训练（全量微调），用验证集上错误率开始上升作为早停信号；dropout 率在验证集上选。

模型规模按数据集调整：

| 数据集 | 模型规模 |
|---|---|
| IMDB | 1,024 个记忆单元；输入嵌入 512 维；分类前隐藏层 512 维、dropout 50% |
| 后续实验 | 同 IMDB，但最后隐藏层改为 30 维 |
| DBpedia | 两层 LSTM，每层 512 隐藏单元；字符嵌入 128 维 |
| CIFAR-10 | 400 单元；按行输入像素 |

dropout 的设置值得单独列出来，因为它直接反映了“小数据靠正则化硬扛”：

| 数据集 | 输入维度 dropout | 词 dropout |
|---|---|---|
| IMDB | 80% | — |
| Rotten Tomatoes | 95% | 50% |
| 20 Newsgroups | 70% | 75% |

这里有三个口径问题要提前标注：

- **dropout 是逐数据集在验证集上调的，而且比例非常高。** 这支持“预训练 + 强正则化能让 LSTM 工作”的结论，但也说明所谓“一套方法”背后有大量逐任务调参。
- **预训练计算量不小。** 50 万步、batch 128，论文没有报告 GPU 小时，也没有做“同算力下预训练 vs 从零训练”的对比。
- **所有结果都是单次运行。** 论文没有报告多次运行的均值或方差。

## 06 | 主结果：一张被误读的 Table 1

论文的主结果集中在 Table 1：

| 数据集 | SA-LSTM | 此前最好 |
|---|---|---|
| IMDB | 7.24% | 7.42% |
| Rotten Tomatoes | 16.7% | 18.5% |
| 20 Newsgroups | 15.6% | 17.1% |
| DBpedia | 1.19% | 1.74% |

表面看，四个文本数据集全部赢了。但把每个数字拆开，会发现“SA-LSTM”这一列并不是同一种配置：

- **IMDB 的 7.24%**：普通 SA-LSTM，加 80% 输入维度 dropout。这是最“干净”的一个。
- **Rotten Tomatoes 的 16.7%**：SA-LSTM 在预训练时额外用了 IMDB 和 790 万条 Amazon 影评；不用外部数据时是 20.3%。
- **20 Newsgroups 的 15.6%**：普通 SA-LSTM，加 70% 输入维度 dropout 和 75% 词 dropout。
- **DBpedia 的 1.19%**：三层 SA-LSTM 加 linear label gain；普通 SA-LSTM 是 2.34%，SA-LSTM 加 linear gain 是 1.23%。

也就是说，Table 1 是“每个数据集挑最佳配置”的汇总，而不是“一个固定方法在四个数据集上的表现”。论文的措辞是“用 SA-LSTM 我们能在所有数据集上追平或超过已报告结果”，这句话本身没错，但读者容易把它理解成“同一种 SA-LSTM 在四个数据集上都赢”。实际不是。

再算一下相对降幅和绝对降幅：

| 数据集 | 此前最好 | 论文最佳 | 相对降幅 | 绝对降幅 |
|---|---|---|---|---|
| IMDB | 7.42 | 7.24 | 2.4% | 0.18 |
| Rotten Tomatoes | 18.5 | 16.7 | 9.7% | 1.8 |
| 20 Newsgroups | 17.1 | 15.6 | 8.8% | 1.5 |
| DBpedia | 1.74 | 1.19 | 31.6% | 0.55 |

这张表说明两件事。

第一，**提升幅度差异很大。** DBpedia 相对降了 31.6%，但绝对只降 0.55 个百分点；IMDB 相对只降 2.4%，绝对 0.18 个百分点。相对数字会被基数放大或压小，必须和绝对数字一起看。

第二，**IMDB 的优势非常薄。** 7.24% 对 7.42%，只差 0.18 个百分点。IMDB 测试集是 25,000 篇，0.18% 大约是 45 篇文档。在单次运行、没有方差的情况下，这个差距完全可能是抽样波动。论文自己也承认，此前最好结果来自不同方法，比较并不完全对齐。

![主结果](images/fig04-main-results.png)

*图 4：四个文本数据集的主结果。柱子上标出了每个数字对应的具体配置：IMDB 是普通 SA-LSTM，RT 用了外部 Amazon 数据，DBpedia 用了三层网络加 linear label gain。*

## 07 | IMDB：稳定性的第一个证据

IMDB 是论文最重要的实验，因为它同时展示了“普通 LSTM 有多难训”和“预训练有多能救”。

数据集有 25,000 篇有标签训练文档、50,000 篇无标签训练文档、25,000 篇测试文档；平均 241 词，最长 2,526 词。论文用 15% 的有标签训练文档做验证集。

普通 LSTM 的表现是：隐藏状态 512 维、反传截断 400 步，加上嵌入维度 dropout 和词 dropout，测试准确率约 86.5%（错误率 13.50%），比多数基线差约 5 个百分点。更关键的是不稳定：把隐藏单元调大、或把反传步数调多，训练很快崩，目标函数爆炸，梯度裁剪也救不回来。

换成 SA-LSTM 后，情况变了。论文的说法是：用序列自编码器初始化后，改变隐藏状态大小或反传步数，几乎不影响训练；模型变得“更实际可训”。为了防过拟合，他们对输入嵌入做 80% 的维度 dropout。

Table 2 是 IMDB 的完整对比：

| 模型 | 测试错误率 |
|---|---|
| 普通 LSTM（调参 + dropout） | 13.50% |
| 用 word2vec 初始化的 LSTM | 10.00% |
| LM-LSTM | 7.64% |
| SA-LSTM | 7.24% |
| SA-LSTM + linear gain | 9.17% |
| SA-LSTM + joint training | 14.70% |
| Full+Unlabeled+BoW | 11.11% |
| WRRBM + BoW | 10.77% |
| NBSVM-bi | 8.78% |
| seq2-bow n-CNN | 7.67% |
| Paragraph Vectors | 7.42% |

这张表至少能读出四件事。

**第一，预训练把错误率从 13.50% 拉到 7 字头。** 无论是语言模型还是序列自编码器，提升都很大；而且都明显好于只用 word2vec 初始化（10.00%）。这说明“全量微调预训练权重”比“只换第一层词向量”更有效。

**第二，SA-LSTM 只比 Paragraph Vectors 好 0.18 个百分点。** 7.24% 对 7.42%，在 25,000 篇测试集上约 45 篇文档。考虑到论文没有报告方差，这个优势不能算稳固。论文把它写成“追平或超过”，是诚实的；但如果转述成“SA-LSTM 显著超过 Paragraph Vectors”，就过了。

**第三，linear gain 和 joint training 在 IMDB 上都帮倒忙。** linear gain 让 7.24% 变成 9.17%，joint training 让 7.24% 变成 14.70%。这两个结果很重要：它们说明论文列出的“辅助技巧”不是默认应该打开的选项。

**第四，LM-LSTM 的数字有内部矛盾。** 正文说 LM-LSTM 达到 8.98%，Table 2 写的是 7.64%。引用时更稳妥的做法是以表格为准，同时注明正文与表格不一致。这个矛盾不影响“预训练有用”的大结论，但影响对“SA 比 LM 好多少”的判断——如果按正文的 8.98%，SA 领先 1.74 个点；按表格的 7.64%，只领先 0.40 个点。

论文还给了 Table 3，展示一些 SA-LSTM 分对、而 bigram NBSVM 分错的例子。这些例子大多含长程依赖或反讽，短短语模型抓不到。这是定性证据，说明序列模型确实能利用顺序信息；但它不能替代统计检验。

![稳定性](images/fig05-stability.png)

*图 5：稳定性示意。普通 LSTM 对隐藏单元数、反传步数很敏感，调大就崩；预训练后的 LSTM 对这些超参不敏感，训练曲线更平。论文的定性结论来自多次实验观察，但没有给出方差。*

## 08 | Rotten Tomatoes：外部无标签数据的真正价值

Rotten Tomatoes 是论文里最能说明“无标签数据可以替代标签”的实验，也是最容易被误读的实验。

数据集只有 10,662 篇文档，按 80/10/10 切成训练、验证、测试；平均 22 词，最长 52 词。它比 IMDB 小得多，也短得多。论文的第一个观察是：这个数据集比 IMDB 好训，普通 LSTM、LM-LSTM、SA-LSTM 之间的差距也更小，因为影评是句子而不是段落。

但小数据带来的问题是过拟合。普通 SA-LSTM 要配 95% 输入维度 dropout 和 50% 词 dropout，才能到 20.3% 的测试错误率；进一步在验证集上调参可以到 19.3%。Table 4 记录的是 20.3%。

接下来是论文的关键一步：**往自编码器的预训练里加外部无标签数据。**

- 加 IMDB 的无标签文档：错误率降到 18.6%（论文正文把这步写成 20.5% → 18.6%，起点用的是 word2vec 基线；Table 4 里普通 SA-LSTM 是 20.3%）。
- 加 Amazon 影评（从 3,400 万条商品评论里取 790 万条电影评论）：错误率降到 16.7%。

论文还做了一个对照：用 Google News 上训练的 word2vec 初始化 LSTM，错误率是 20.5%，和普通 SA-LSTM 的 20.3% 基本持平，甚至略差。论文正文说“word2vec 只有 0.5% 的小增益”，但 Table 4 里 20.5% 对 20.3% 其实是更差 0.2 个点。这里的对照口径有点模糊，读者要注意：**无论怎么算，只预训练词向量的收益都远小于预训练整个循环网络。**

Table 4 的完整结果：

| 模型 | 测试错误率 |
|---|---|
| 普通 LSTM（调参 + dropout） | 20.3% |
| LSTM + linear gain | 21.1% |
| LM-LSTM | 21.7% |
| SA-LSTM | 20.3% |
| LSTM + word2vec Google News | 20.5% |
| SA-LSTM + IMDB 无标签数据 | 18.6% |
| SA-LSTM + Amazon 影评 | 16.7% |
| MV-RNN | 21.0% |
| NBSVM-bi | 20.6% |
| CNN-rand | 23.5% |
| CNN-non-static | 18.5% |

这张表最重要的读法，不是“16.7% 赢了 18.5%”，而是：

**第一，普通 SA-LSTM 的 20.3% 其实输给了 CNN-non-static 的 18.5%。** 如果不加外部数据，这篇论文在 RT 上并没有超过此前最好。16.7% 的胜利，是靠 790 万条 Amazon 影评换来的。

**第二，18.6% 和 16.7% 是“无标签数据规模”的两个台阶。** 加 IMDB（5 万篇量级）降 1.7 个点；加 Amazon（790 万篇量级）再降 1.9 个点。这个趋势支持“更多无标签数据 → 更好泛化”的论点，但也说明收益不是线性的，而且高度依赖外部数据的相关性（Amazon 影评和 RT 影评同属电影评论）。

**第三，和 Socher 等的比较不是同数据对比。** 论文把 16.7% 和 Socher 等用 215,154 条额外标注短语得到的约 15% 放在一起，说自己在“没有大量标签”的情况下排第二。这个比较有意义，但不是严格对照：数据来源、标注量、任务切分都不同。Table 5 里 RNTN 的 14.6% 仍然更好。所以更准确的说法是：**无标签数据把 RT 的错误率从 20% 附近拉到了 17% 附近，接近但仍未超过使用大量标注数据的最强模型。**

![RT 无标签数据阶梯](images/fig06-rt-unlabeled.png)

*图 6：Rotten Tomatoes 上的无标签数据阶梯。普通 SA-LSTM 20.3%；加 IMDB 无标签数据 18.6%；加 790 万条 Amazon 影评 16.7%。CNN-non-static 的 18.5% 是一条参考线：不加外部数据时，SA-LSTM 并没有赢它。*

## 09 | 20 Newsgroups：长文本与 linear gain 的翻车

20 Newsgroups 用来测试“文档很长时还行不行”。训练集 11,293 篇，测试集 7,528 篇；每篇是一封邮件，平均 267 词，最长 11,925 词。论文去掉了附件、PGP 密钥、重复和空消息。

在此之前，大家普遍认为循环网络在这种长文档上学不到东西，最好的方法往往是简单的词袋。论文的结果是：SA-LSTM 配 70% 输入维度 dropout 和 75% 词 dropout，测试错误率 15.6%，明显好于此前的分类器。

Table 6：

| 模型 | 测试错误率 |
|---|---|
| 普通 LSTM | 18.0% |
| LSTM + linear gain | 71.6% |
| LM-LSTM | 15.3% |
| SA-LSTM | 15.6% |
| Hybrid Class RBM | 23.8% |
| RBM-MLP | 20.5% |
| SVM + Bag-of-words | 17.1% |
| Naive Bayes | 19.0% |

这张表有三个值得注意的点。

**第一，LM-LSTM 的 15.3% 其实略好于 SA-LSTM 的 15.6%。** 这直接挑战了“序列自编码器普遍优于语言模型”的叙事。在 IMDB 上 SA 更好，在 20NG 上 LM 更好，在 DBpedia 上 LM（1.50%）也明显好于普通 SA（2.34%）。所以两种目标没有绝对的优劣，取决于数据集和序列长度。

**第二，linear gain 在 20NG 上是灾难。** 普通 LSTM 从 18.0% 变成 71.6%，虽然还没到随机猜（20 类，随机约 95% 错误率），但已经远差于任何可用模型。这和 DBpedia 上 linear gain 的神效形成鲜明对比。论文没有解释这个不对称，但它提醒读者：**linear label gain 是一个需要逐数据集验证的技巧，不能默认打开。**

**第三，长文档的收益是“从很差到能用”，不是“碾压”。** 15.6% 对 SVM 词袋的 17.1%，提升约 1.5 个百分点；对 7,528 篇测试集，大约是 113 篇文档。这个提升比 IMDB 的 0.18 个点更实，但仍然没有方差报告。

## 10 | DBpedia：字符级任务与“headline 不是 vanilla”

DBpedia 是字符级分类：把维基百科摘要一个字符一个字符地读进去，分到 14 个类别。训练 560,000 篇，测试 70,000 篇；平均 300 字符，最长 13,467 字符。因为数据量大，论文没有做 dropout，模型是两层 LSTM，每层 512 隐藏单元，字符嵌入 128 维。

Table 7：

| 模型 | 测试错误率 |
|---|---|
| 普通 LSTM | 13.64% |
| LSTM + linear gain | 1.32% |
| LM-LSTM | 1.50% |
| SA-LSTM | 2.34% |
| SA-LSTM + linear gain | 1.23% |
| 三层 SA-LSTM + linear gain | 1.19% |
| SA-LSTM（词级） | 1.40% |
| Bag-of-words | 3.57% |
| Small ConvNet | 1.98% |
| Large ConvNet | 1.73% |

这张表是全文最容易被误读的地方，因为它包含了论文的“headline 数字”（1.19%）和“普通方法”（2.34%）两个截然不同的结果。

**第一，普通 SA-LSTM 的 2.34% 输给了 Large ConvNet 的 1.73%。** 也就是说，如果不加 linear gain、不加层数，序列自编码器在 DBpedia 上并没有超过此前的卷积网络。Table 1 里写的“SA-LSTM 1.19%”，对应的是三层 SA-LSTM 加 linear gain，不是普通 SA-LSTM。

**第二，linear gain 在这里是决定性的。** 普通 LSTM 从 13.64% 降到 1.32%，提升超过 12 个百分点；SA-LSTM 从 2.34% 降到 1.23%。字符级任务需要把梯度传到很早的时间步，linear gain 正好提供了这个通道。这和 20NG 上的灾难形成对照：同样的技巧，在字符级长序列上有效，在词级长文档上失效。

**第三，LM-LSTM 的 1.50% 好于普通 SA-LSTM 的 2.34%。** 再一次说明“SA 一定比 LM 好”不成立。

**第四，headline 数字是“三层 + linear gain + SA”的复合配置。** 论文在正文里说“SA-LSTM 加 linear gain 达到 1.19%”，严格说 1.19% 是三层 SA-LSTM 加 linear gain；SA-LSTM 加 linear gain 是 1.23%，再加到三层是 1.19%。差距只有 0.04 个百分点，但这提醒我们：Table 1 的一个数字，背后可能是多个组件的组合。

还有一个小口径问题：Table 1 把 DBpedia 的“此前最好”写成 1.74%，而 Table 7 里 Large ConvNet 是 1.73%。两个数字差 0.01，可能是四舍五入或不同基线，不影响结论，但说明论文的表格之间没有完全对齐。

![DBpedia 各变体](images/fig07-dbpedia-variants.png)

*图 7：DBpedia 上的各变体。普通 LSTM 13.64%；普通 SA-LSTM 2.34%，输给 Large ConvNet 的 1.73%；LM-LSTM 1.50%；加 linear gain 后降到 1.2% 附近；headline 的 1.19% 是三层 SA-LSTM 加 linear gain。*

## 11 | CIFAR-10：跨模态的边界

论文最后把方法用到图像上，测试它是否只对文本有效。

做法是：把 32×32 的彩色图像按行展开，每个时间步输入一整行像素，读完最后一行后预测类别。预训练有两种：LM 版本预测下一行像素，SA 版本按行重建图像，损失用预测行和目标行之间的欧氏 L2 距离。数据增强沿用 Krizhevsky 等 2012 的做法。

Table 8：

| 模型（400 单元） | 测试错误率 |
|---|---|
| 一层 LSTM | 25.0% |
| 一层 LM-LSTM | 23.1% |
| 一层 SA-LSTM | 25.1% |
| 两层 LSTM | 26.0% |
| 两层 LM-LSTM | 18.0% |
| 两层 SA-LSTM | 25.1% |
| Convolution DBN | 21.1% |

这张表的信息很清楚：

**第一，LM 预训练能跨模态。** 两层 LM-LSTM 达到 18.0%，超过了 Convolution DBN 的 21.1%，也明显好于不预训练的 LSTM（26.0%）。论文强调，这个结果没有用任何卷积。

**第二，SA 预训练在图像上不 work。** 一层 SA-LSTM 25.1%，和普通 LSTM 25.0% 基本一样；两层 SA-LSTM 25.1%，也没有改善。重建图像行的目标，没有像重建文本那样提供有用的初始化。

**第三，它远不及当时的卷积网络。** 18.0% 只是超过了论文列出的 Conv DBN 基线，离真正的 SOTA 卷积网络还差得远。论文自己也说“没有达到 SOTA 卷积网络的结果”。

所以 CIFAR-10 的结论应该这样读：**LM 目标（预测下一行）可以迁移到非文本序列，SA 目标（重建）在图像上没有表现出优势；跨模态是“有边界”的，不是“通用”。** 这也和论文 Discussion 里“五个 benchmark 都追平或超过此前最好”的说法有张力——CIFAR-10 并没有超过 SOTA 卷积网络。

![边界与不稳定](images/fig08-boundaries.png)

*图 8：两个边界。左边是 CIFAR-10：两层 LM-LSTM 18.0% 超过 Conv DBN 21.1%，但 SA-LSTM 没有增益；右边是 linear label gain 在不同数据集上的效果，DBpedia 上极有效，20NG 上灾难性失效。*

## 12 | 批判性阅读：哪些结论站得住，哪些被表格掩盖了

这篇论文的核心主张是站得住的：**无监督预训练能稳定 LSTM 的训练，并提升文本分类的泛化。** 这个结论在四个文本数据集上都有支持。但如果把论文当成“一个通用方法在四个数据集上全面超过 SOTA”，就会高估它。下面把主要口径问题列成一张表。

| 问题 | 论文里的证据 | 应该怎么读 |
|---|---|---|
| Table 1 的 SA-LSTM 不是同一配置 | IMDB 7.24% 是普通 SA；RT 16.7% 加 Amazon；DBpedia 1.19% 是三层 + linear gain | 是“每个数据集的最佳配置”，不是“一个固定方法” |
| RT 的 headline 依赖外部数据 | 16.7% 用 790 万条 Amazon 影评；普通 SA 是 20.3% | 不加外部数据时，SA 输给 CNN-non-static 的 18.5% |
| DBpedia 的 headline 依赖额外机制 | 1.19% 是三层 + linear gain；普通 SA 是 2.34% | 普通 SA 输给 Large ConvNet 的 1.73% |
| LM-LSTM 数字自相矛盾 | 正文 8.98%，Table 2 是 7.64% | 引用以表格为准，但要标注矛盾 |
| “SA 优于 LM”的结论不统一 | IMDB、RT 上 SA 更好；20NG 上 LM 15.3% 好于 SA 15.6%；DBpedia 上 LM 1.50% 好于 SA 2.34% | 两种目标没有绝对优劣，取决于数据和长度 |
| linear label gain 极不稳定 | DBpedia 上 13.64% 降到 1.32%；20NG 上 18.0% 变成 71.6%；IMDB 上 7.24% 变成 9.17% | 不是通用技巧，必须逐数据集验证 |
| joint training 伤 IMDB | 7.24% 变成 14.70% | 联合训练不是默认更好 |
| “五个 benchmark 全部超过”过宽 | CIFAR-10 远不及 SOTA 卷积网络；DBpedia 普通 SA 也输 | 限定为“所列基线 + 每个数据集的最佳配置” |
| 单次运行、无方差 | 论文没有报告均值或方差 | 一到两个点的差距可能是噪声 |
| 小测试集 | RT 测试集约 1,066 篇；20NG 7,528 篇；IMDB 25,000 篇 | IMDB 的 0.18% 约等于 45 篇文档 |
| 截断 BPTT 400 步 | 前向不截断，反向只回传序列末尾 400 步 | 长文档的“重建整篇”要打折扣 |
| 同域预训练，不是通用预训练 | 基础结果都用同域无标签文本 | 与 ULMFiT 的通用语料预训练是不同设定 |
| 逐数据集高 dropout | IMDB 80%、RT 95%、20NG 70% 输入 dropout；RT 50%、20NG 75% 词 dropout | “一套方法”的说法被削弱 |
| 计算成本未报告 | 约 50 万步、batch 128 | 无法做同算力比较 |
| “记住输入 / 梯度捷径”是假设 | §2 明确写 hypothesis | 没有探测实验或表示分析支持 |
| word2vec 对照叙述与表格不符 | 正文说 0.5% 增益；表里 20.5% 比 20.3% 更差 | 对照口径模糊 |

再展开几个最容易被误读的点。

**第一，Table 1 是“最佳配置汇总”，不是“单一方法”。** 这是全文最重要的一条。RT 的 16.7% 需要 790 万条外部影评；DBpedia 的 1.19% 需要三层网络加 linear gain。去掉这些额外条件，普通 SA-LSTM 在 RT 上是 20.3%（输给 CNN-non-static 18.5%），在 DBpedia 上是 2.34%（输给 Large ConvNet 1.73%）。所以“SA-LSTM 在四个文本数据集上全部超过此前最好”这句话，严格说是“每个数据集的最佳变体都超过了此前最好”。论文没有撒谎，但传播时容易失真。

**第二，LM-LSTM 的 8.98% 和 7.64% 是论文内部矛盾。** 正文在 IMDB 分析里说 LM-LSTM 达到 8.98%，Table 2 写的是 7.64%。这不是四舍五入能解释的差距。一种可能是正文引用了另一组实验或笔误；无论如何，引用时应该以表格为准，并注明正文不一致。这个细节影响“SA 比 LM 好多少”的判断：按正文是 1.74 个点，按表格是 0.40 个点。

**第三，“SA 优于 LM”不是普遍规律。** 论文在 IMDB 上解释 SA 更好，理由是语言模型是短期目标、隐状态只捕捉预测下几个词的能力。但在 20 Newsgroups 上，LM-LSTM 的 15.3% 略好于 SA-LSTM 的 15.6%；在 DBpedia 上，LM-LSTM 的 1.50% 明显好于普通 SA-LSTM 的 2.34%。所以更准确的说法是：**两种目标各有适用场景，SA 在 IMDB 这类段落级情感任务上有优势，LM 在长文档和字符级任务上不落下风。**

**第四，linear label gain 的“神效”和“灾难”同样重要。** 在 DBpedia 上它是最大的功臣，在 20NG 上它让模型几乎失效，在 IMDB 上它也让结果变差。论文把它作为一个“可以试”的技巧报告，而不是“应该开”的默认项。读者如果只记住“linear label gain 把 DBpedia 从 13.64% 降到 1.32%”，就会忽略它在另外两个数据集上的负面结果。

**第五，joint training 的结果说明“两段式”比“一段式”好。** IMDB 上 7.24% 对 14.70%，差距很大。论文没有深入解释，但这个结果至少提示：预训练和微调分开做，比把重建目标和分类目标混在一起训更稳。这个观察和后来“先预训练、再微调”的主流做法一致。

**第六，单次运行、无方差，是小数据集结论的最大软肋。** IMDB 的 0.18 个百分点约等于 45 篇文档；RT 的 1.8 个百分点约等于 19 篇文档（测试集约 1,066 篇）。在这种规模上，一次运行的波动完全可能覆盖这些差距。论文没有报告多次运行的均值或标准差，所以“超过此前最好”应该读成“数值上略好”，而不是“统计上显著更好”。

**第七，截断 BPTT 400 步影响对“重建整篇”的理解。** 论文说前向不截断、完整读入，但反向只回传最后 400 步。对 IMDB 平均 241 词、最长 2,526 词的文档，400 步还能覆盖大部分；但对 20NG 最长 11,925 词的邮件，重建损失的梯度只覆盖尾部。所以“序列自编码器重建整篇”这个说法，在长文档上要加一个限定：前向读完了，反向只优化了尾部。

**第八，同域预训练是这篇论文和 ULMFiT 最关键的区别。** 本文的基础结果都是在目标数据集自己的无标签文本上预训练：IMDB 用 IMDB、20NG 用 20NG、DBpedia 用 DBpedia。这要求你在目标域有一批无标签文本。ULMFiT 的贡献恰恰是把这个前提去掉：先在通用语料（WikiText-103）上预训练，再在目标域上微调。所以 ULMFiT 说 Dai & Le“需要数百万篇域内文档”，对 RT 的 Amazon 结果成立，对基础结果不完全成立；更准确的说法是：**本文依赖同域无标签数据，这限制了它在缺少域内文本时的适用性。**

**第九，“五个 benchmark 全部超过此前最好”是过度概括。** 论文 Discussion 的原话是“在五个 benchmark 上，LSTM 能达到或超过所有此前基线的水平”。但 CIFAR-10 上，18.0% 只超过了 Conv DBN 的 21.1%，远不及 SOTA 卷积网络；DBpedia 上普通 SA-LSTM 也没有超过 Large ConvNet。所以这句话应该限定为“在论文列出的基线范围内，用每个数据集的最佳配置”。

**第十，计算成本和“通用方法”的说法没有被认真对待。** 预训练 50 万步、batch 128，是一笔不小的算力；dropout 逐数据集调到 80%–95%；linear gain 和层数也逐数据集调。这些都不影响“预训练有用”的结论，但影响“一套通用方法”的强度。论文没有报告 GPU 小时，也没有做同算力对比，所以不能说“预训练比从零训练更划算”——只能说“在给定算力下，预训练能得到更好的泛化”。

## 13 | 历史位置：从 seq2seq 到 ULMFiT、GPT、BERT

把这篇论文放回时间线，它的位置会清楚很多。

| 时间 | 工作 | 与本文的关系 |
|---|---|---|
| 2010 | Erhan 等，无监督预训练 | 深度学习早期的预训练传统；本文属于同一思路在 RNN 上的延续 |
| 2013 | word2vec | 只预训练第一层词向量；本文强调全量微调 |
| 2014 | seq2seq（Sutskever 等） | 序列自编码器的结构来源 |
| 2014 | Paragraph Vectors（Le & Mikolov） | 无监督文档向量，但不易微调 |
| 2015 | Skip-Thought（Kiros 等） | 无监督句子向量，纯无监督、不微调 |
| 2015 | 本文 | LM/SA 预训练 + 全量微调，文本分类 |
| 2018-01 | ULMFiT | 通用域预训练 + 目标域微调 + 判别式学习率、STLR、逐步解冻 |
| 2018-06 | GPT-1 | Transformer 解码器 + 生成式预训练 + 判别式微调 |
| 2018-10 | BERT | Transformer 编码器 + 掩码语言模型 + 下一句预测 + 全层微调 |
| 2019–2020 | GPT-2 / GPT-3 | 规模化、零样本与少样本 |
| 2023 以后 | 大模型时代 | 预训练 + 指令微调/对齐成为主流 |

这条线的主轴是“预训练信号”和“架构”的演化：

- **第一代：词向量。** 预训练只影响第一层，任务模型从零训练。代表是 word2vec、GloVe。
- **第二代：无监督序列预训练。** 预训练整个循环网络的权重，再全量微调。本文是这一代在文本分类上的早期代表。
- **第三代：通用域预训练 + 微调。** 预训练语料不再要求与目标任务同域，而是在通用语料上学语言，再到目标域适配。ULMFiT、GPT、BERT 属于这一代。
- **第四代：规模化与对齐。** 模型越来越大，微调从全参数转向参数高效，再到指令微调、RLHF、上下文学习。

本文留下的东西，至少有这么几样：

- **“无监督预训练 + 有监督微调”的完整流程。** 先在没有标签的文本上学一个目标，再把学到的权重迁移到有标签任务上全量微调。这个流程后来成了 NLP 的默认操作。
- **两种可复用的预训练目标。** 预测下一个词（语言模型）和重建输入（序列自编码器）。前者成了 GPT 系列的基础，后者在长文档、低资源场景仍有价值。
- **全量微调，而不是只换词向量。** 本文明确把词嵌入和 LSTM 权重一起迁移，这比只用 word2vec 初始化更进一步。
- **对“无标签数据可以替代部分标签”的实证。** RT 上 16.7% 对 20.3%，说明无标签数据确实能补上标签的缺口。
- **linear label gain 的早期形式。** 每个时间步加辅助损失、权重逐步上升，这个思路后来以各种“辅助损失 / 多步监督”的形式延续。

本文没有解决、后来被补上的东西也很清楚：

- **通用域预训练。** 本文依赖同域无标签数据；ULMFiT 改成通用语料预训练 + 目标域微调，才让方法在缺少域内文本时也能用。
- **防灾难性遗忘的微调策略。** 本文用高 dropout 和早停硬扛；ULMFiT 提出判别式微调、STLR、逐步解冻，把“怎么微调”变成一套可复用的方法。
- **架构与规模。** LSTM 后来被 Transformer 取代；本文的 50 万步预训练，在今天看来规模很小。
- **统计严谨性。** 本文单次运行、无方差；后来的预训练论文通常会在多个种子、多个数据集上报告均值和方差。

关于 ULMFiT 对本文的引用，值得平衡地看。ULMFiT 的原话是：Dai 和 Le 最早提出微调语言模型，但“需要数百万篇域内文档才能取得好效果，这严重限制了它的适用性”。这句话对 RT 的 Amazon 结果成立——16.7% 确实用了 790 万条影评；但对 IMDB（7.24%，用 5 万条 IMDB 无标签）、20NG（15.6%，同域）、DBpedia（1.19%，同域加 linear gain）并不完全成立。更准确的理解是：**本文证明了同域无标签预训练的价值，但没有解决“没有同域无标签数据时怎么办”；ULMFiT 补上的正是这一块。**

![演化线](images/fig09-lineage.png)

*图 9：从 word2vec、seq2seq 到本文、ULMFiT、GPT、BERT 的演化。本文是“无监督序列预训练 + 全量微调”这一代在文本分类上的早期代表；通用域预训练和防遗忘的微调策略，是 ULMFiT 之后才补齐的。*

## 14 | 工程判断：如果今天要借鉴这篇论文

如果把这篇论文当成一份工程参考，可以提炼出十条判断。

**第一，有同域无标签文本时，先做无监督预训练，再全量微调。** 这是本文最稳的结论。IMDB 从 13.50% 降到 7.24%，20NG 从 18.0% 降到 15.6%，都说明“先学语言、再学任务”比直接从零训练更稳。

**第二，预训练语料与目标任务越接近，收益越大。** RT 加 IMDB 降 1.7 个点，加 790 万条 Amazon 影评再降 1.9 个点。如果没有同域数据，优先找近邻域（同一体裁、同一语言、同一主题），而不是随便找一个大语料。

**第三，LM 目标便宜、通用；SA 目标对长文档可能更好，但训练更贵。** 如果预算有限，先用语言模型预训练；如果任务依赖整篇文档的压缩表示，再试序列自编码器。不要默认“SA 一定比 LM 好”——20NG 和 DBpedia 上 LM 都不差。

**第四，预训练后要全量微调，不要只冻住。** 本文把词嵌入和循环权重一起微调，效果明显好于只用 word2vec 初始化（IMDB 7.24% 对 10.00%）。只换第一层词向量，救不了长文档。

**第五，小数据上，输入维度 dropout 和词 dropout 是防过拟合的关键。** IMDB 80%、RT 95%、20NG 70% 的输入 dropout，说明这篇论文在小数据上主要靠强正则化硬扛。dropout 率要在验证集上调，不要照搬。

**第六，linear label gain 不是默认项。** 它在 DBpedia 上极有效，在 20NG 上灾难性失效，在 IMDB 上也让结果变差。只有在“需要把梯度传到很早的时间步”的任务上（比如字符级长序列）才值得一试，而且必须先在小验证集上确认。

**第七，joint training 不一定好。** IMDB 上 7.24% 对 14.70%，两段式明显更稳。先把预训练做完，再微调，不要一上来就联合训练。

**第八，截断 BPTT 窗口要覆盖任务信号。** 论文用 400 步；对更长的文档，要么加大窗口，要么用层次化/分块的方法。不要以为“前向读完了整篇”就等于“反向也优化了整篇”。

**第九，报告方差和测试集规模。** IMDB 的 0.18 个点、RT 的 1.8 个点，在小测试集上都可能是噪声。做复现时，至少跑多个种子，报告均值和标准差。

**第十，今天不必复现 LSTM 配方，但原则仍然成立。** 具体架构已经过时；但如果你的任务是低资源、长文档、领域特殊，而你又有一批同域无标签文本，“先无监督预训练、再全量微调、用强正则化”仍然是一个划算的起点。更现代的版本是：用预训练 Transformer 做初始化，用目标域数据做继续预训练或参数高效微调。

还可以加一条：**如果你没有同域无标签数据，这篇论文的方法会打折扣。** 这时应该走 ULMFiT/GPT/BERT 的路线：先在通用语料上预训练，再在目标域上微调。本文的历史价值，恰恰在于它把“同域无标签预训练”这条路走通了；它的局限，也正是后来通用预训练要解决的问题。

## 15 | 关键数字速查与三句话结论

| 数字 | 含义 |
|---|---|
| 25,000 / 50,000 / 25,000 | IMDB 有标签训练 / 无标签训练 / 测试 |
| 241 / 2,526 | IMDB 平均 / 最长词数 |
| 10,662 | Rotten Tomatoes 文档数 |
| 22 / 52 | RT 平均 / 最长词数 |
| 11,293 / 7,528 | 20 Newsgroups 训练 / 测试 |
| 267 / 11,925 | 20NG 平均 / 最长词数 |
| 560,000 / 70,000 | DBpedia 训练 / 测试 |
| 300 / 13,467 | DBpedia 平均 / 最长字符数 |
| 约 500K / 128 | 预训练步数 / batch size |
| 400 | 截断 BPTT 窗口 |
| 1,024 / 512 / 512 | IMDB 记忆单元 / 输入嵌入 / 分类隐藏层 |
| 512 / 128 | DBpedia 两层 LSTM 隐藏 / 字符嵌入 |
| 80% / 95% / 70% | IMDB / RT / 20NG 输入维度 dropout |
| 50% / 75% | RT / 20NG 词 dropout |
| 7.24% / 7.42% | IMDB SA-LSTM / Paragraph Vectors |
| 16.7% / 18.5% | RT SA-LSTM（加 Amazon）/ CNN-non-static |
| 15.6% / 15.3% | 20NG SA-LSTM / LM-LSTM |
| 1.19% / 2.34% / 1.74% | DBpedia 三层 SA + linear gain / 普通 SA / Large ConvNet |
| 20.3% / 18.6% / 16.7% | RT 普通 SA / 加 IMDB / 加 Amazon |
| 13.50% / 7.64% / 8.98% | IMDB 普通 LSTM / LM-LSTM 表格 / LM-LSTM 正文 |
| 71.6% | 20NG 普通 LSTM + linear gain |
| 14.70% | IMDB SA-LSTM + joint training |
| 18.0% / 21.1% | CIFAR-10 两层 LM-LSTM / Conv DBN |
| 790 万 / 215,154 | Amazon 影评数 / Socher 等额外标注短语数 |

三句话结论：

**第一，这篇论文用两种无监督目标（预测下一个词、序列自编码器）预训练 LSTM，再全量微调，证明预训练能稳定长文档上的 LSTM 训练，并在四个文本数据集上追平或超过此前最好结果。**

**第二，但 Table 1 的“SA-LSTM”是每个数据集的最佳配置：RT 的 16.7% 依赖 790 万条 Amazon 影评，DBpedia 的 1.19% 依赖三层网络加 linear label gain；普通 SA-LSTM 在 RT 和 DBpedia 上都不如此前最好，而且论文的 LM-LSTM 数字前后矛盾、linear label gain 极不稳定、所有结果都没有方差。**

**第三，它的历史意义在于把“无监督预训练 + 有监督微调”这条路走通了，成为 ULMFiT、GPT、BERT 的直接前身；它的局限是依赖同域无标签数据、缺少防灾难性遗忘的微调策略、也没有统计严谨性，这些问题要等 2018 年的工作来补。**

## 参考文献

1. Dai, A. M., & Le, Q. V. (2015). Semi-supervised Sequence Learning. NIPS 2015. arXiv:1511.01432.
2. Howard, J., & Ruder, S. (2018). Universal Language Model Fine-tuning for Text Classification. ACL 2018. arXiv:1801.06146.
3. Radford, A., Narasimhan, K., Salimans, T., & Sutskever, I. (2018). Improving Language Understanding by Generative Pre-Training. OpenAI Technical Report.
4. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
5. Sutskever, I., Vinyals, O., & Le, Q. V. (2014). Sequence to Sequence Learning with Neural Networks. NIPS 2014. arXiv:1409.3215.
6. Mikolov, T., Sutskever, I., Chen, K., Corrado, G., & Dean, J. (2013). Distributed Representations of Words and Phrases and their Compositionality. NIPS 2013. arXiv:1310.4546.
7. Le, Q. V., & Mikolov, T. (2014). Distributed Representations of Sentences and Documents. ICML 2014. arXiv:1405.4053.
8. Kiros, R., Zhu, Y., Salakhutdinov, R., Zemel, R. S., Torralba, A., Urtasun, R., & Fidler, S. (2015). Skip-Thought Vectors. NIPS 2015. arXiv:1506.06726.
9. Hochreiter, S., & Schmidhuber, J. (1997). Long Short-Term Memory. Neural Computation, 9(8), 1735–1780.
10. Gers, F. A., Schmidhuber, J., & Cummins, F. (2000). Learning to Forget: Continual Prediction with LSTM. Neural Computation, 12(10), 2451–2471.
11. Greff, K., Srivastava, R. K., Koutník, J., Steunebrink, B. R., & Schmidhuber, J. (2015). LSTM: A Search Space Odyssey. arXiv:1503.04069.
12. Werbos, P. J. (1974). Beyond Regression: New Tools for Prediction and Analysis in the Behavioral Sciences. PhD thesis, Harvard University.
13. Rumelhart, D. E., Hinton, G. E., & Williams, R. J. (1986). Learning Representations by Back-Propagating Errors. Nature, 323, 533–536.
14. Hochreiter, S., Bengio, Y., Frasconi, P., & Schmidhuber, J. (2001). Gradient Flow in Recurrent Nets: The Difficulty of Learning Long-Term Dependencies. In A Field Guide to Dynamical Recurrent Neural Networks.
15. Maas, A. L., Daly, R. E., Pham, P. T., Huang, D., Ng, A. Y., & Potts, C. (2011). Learning Word Vectors for Sentiment Analysis. ACL 2011.
16. Pang, B., & Lee, L. (2005). Seeing Stars: Exploiting Class Relationships for Sentiment Categorization with Respect to Rating Scales. ACL 2005.
17. Lang, K. (1995). Newsweeder: Learning to Filter Netnews. ICML 1995.
18. Lehmann, J., Isele, R., Jakob, M., Jentzsch, A., Kontokostas, D., Mendes, P. N., et al. (2014). DBpedia – A Large-scale, Multilingual Knowledge Base Extracted from Wikipedia. Semantic Web.
19. Zhang, X., & LeCun, Y. (2015). Character-level Convolutional Networks for Text Classification. NIPS 2015. arXiv:1509.01626.
20. Kim, Y. (2014). Convolutional Neural Networks for Sentence Classification. EMNLP 2014. arXiv:1408.5882.
21. Johnson, R., & Zhang, T. (2014). Effective Use of Word Order for Text Categorization with Convolutional Neural Networks. NAACL 2014. arXiv:1412.1058.
22. Wang, S. I., & Manning, C. D. (2012). Baselines and Bigrams: Simple, Good Sentiment and Topic Classification. ACL 2012.
23. Socher, R., Perelygin, A., Wu, J. Y., Chuang, J., Manning, C. D., Ng, A. Y., & Potts, C. (2013). Recursive Deep Models for Semantic Compositionality over a Sentiment Treebank. EMNLP 2013.
24. Socher, R., Huval, B., Manning, C. D., & Ng, A. Y. (2012). Semantic Compositionality through Recursive Matrix-Vector Spaces. EMNLP 2012.
25. McAuley, J., & Leskovec, J. (2013). Hidden Factors and Hidden Topics: Understanding Rating Dimensions with Review Text. RecSys 2013.
26. Zaremba, W., Sutskever, I., & Vinyals, O. (2014). Recurrent Neural Network Regularization. arXiv:1409.2329.
27. Krizhevsky, A., Sutskever, I., & Hinton, G. E. (2012). ImageNet Classification with Deep Convolutional Neural Networks. NIPS 2012.
28. Krizhevsky, A. (2010). Convolutional Deep Belief Networks on CIFAR-10. Technical report, University of Toronto.
29. Srivastava, N., Mansimov, E., & Salakhutdinov, R. (2015). Unsupervised Learning of Video Representations using LSTMs. ICML 2015. arXiv:1502.04681.
30. Ng, J. Y. H., Hausknecht, M. J., Vijayanarasimhan, S., Vinyals, O., Monga, R., & Toderici, G. (2015). Beyond Short Snippets: Deep Networks for Video Classification. CVPR 2015. arXiv:1503.08909.
31. Erhan, D., Bengio, Y., Courville, A., Manzagol, P.-A., Vincent, P., & Bengio, S. (2010). Why Does Unsupervised Pre-training Help Deep Learning? JMLR, 11, 625–660.
32. Ando, R. K., & Zhang, T. (2005). A Framework for Learning Predictive Structures from Multiple Tasks and Unlabeled Data. JMLR, 6, 1817–1853.
33. Mikolov, T., Karafiát, M., Burget, L., Cernocký, J., & Khudanpur, S. (2010). Recurrent Neural Network Based Language Model. INTERSPEECH 2010.
34. Pan, S. J., & Yang, Q. (2010). A Survey on Transfer Learning. IEEE Transactions on Knowledge and Data Engineering, 22(10), 1345–1359.
35. Ruder, S. (2018). NLP's ImageNet Moment Has Arrived. The Gradient. https://thegradient.pub/nlp-imagenet/.
