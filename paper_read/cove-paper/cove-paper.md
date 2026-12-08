# CoVe 精读：在翻译里学到的上下文词向量

> 逐节拆解 Salesforce Research 2017 年的论文 Learned in Translation: Contextualized Word Vectors（NIPS 2017）
>
> 适合读者：用过 word2vec / GloVe，想弄清“上下文词向量”和“预训练迁移”从哪里来的人

2017 年 8 月 1 日，Salesforce Research 的 Bryan McCann、James Bradbury、Caiming Xiong、Richard Socher 把这篇论文挂上 arXiv；同年 12 月，它出现在 NIPS 2017。半年后，ELMo 出场；再往后，是 GPT 和 BERT。

今天回看，CoVe 像一块过渡期的化石：它已经有了“预训练编码器 + 下游迁移”的骨架，却还带着 LSTM、平行语料和冻结特征三件旧行李。它的绝对成绩不算惊人，但它是“把整个编码器借给别的任务”这条路线的一次完整演示。

先用三句话概括：

- CoVe 是一个 2 层双向 LSTM 编码器在英德翻译任务上训练后，对每个 token 输出的 600 维上下文向量；它和 300 维 GloVe 拼成 900 维，喂给下游模型。
- 在 7 项任务上，CoVe-L 在验证集上都优于只用 GloVe；但测试集上只有 SST-5 和 SNLI 达到 SOTA，领先幅度分别只有 0.6 和 0.1 个百分点。
- 它真正留下的不是某个分数，而是一个范式：在一个数据充足的源任务上预训练深层编码器，把 token 级表示迁移到其他任务；ELMo 后来把源任务从翻译换成了语言模型。

这篇精读按论文结构走：先交代问题，再拆 MT-LSTM、CoVe、BCN 与 DCN，然后看七项任务的结果、三组对照、证据边界，最后讨论它在预训练谱系里的位置，以及如果今天复现应该先问什么。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Learned in Translation: Contextualized Word Vectors |
| 作者 | Bryan McCann、James Bradbury、Caiming Xiong、Richard Socher |
| 机构 | Salesforce Research |
| 发表 | arXiv:1708.00107，v1 2017-08-01，v2 2018-06-20；NIPS 2017 |
| 源任务 | 英德机器翻译 |
| 源数据 | Multi30k 3 万句对；IWSLT 约 21 万；WMT 2017 约 700 万 |
| 编码器 | 2 层 BiLSTM，隐藏 300，每个 token 输出 600 |
| 下游任务 | SST-2、SST-5、IMDb、TREC-6、TREC-50、SNLI、SQuAD |
| 表示 | 300 维 GloVe + 600 维 CoVe = 900 维；全部冻结 |
| 指标 | 分类准确率；SQuAD 的 EM / F1 |
| 一句话 | 把翻译编码器的 token 级输出当作上下文特征，冻结后拼到下游模型上 |

论文的论证链条很短：先用 ImageNet 预训练 CNN 的惯例，说明 NLP 只初始化第一层是不够的；再训练一个翻译编码器，把它的输出定义为 CoVe；然后用一个通用分类模型和一个问答模型，在七项任务上对比 GloVe、字符 n-gram 和 CoVe；最后用三组对照说明“更多翻译数据更好”“CoVe 与字符特征互补”“CoVe 优于 skip-thought”。

论文的六个主要发现：

| 发现 | 一句话 |
|---|---|
| 翻译编码器可迁移 | CoVe-L 在 7 项任务验证集都优于 GloVe |
| 数据量正向相关 | CoVe-S → M → L，6/7 任务整体上涨 |
| 小数据可能有害 | CoVe-S 在 IMDb、TREC-6、SNLI 上低于 GloVe |
| 字符 n-gram 互补 | CoVe-L 全面优于 char；拼接后再涨 |
| SOTA 只有两项 | SST-5 +0.6、SNLI +0.1；其余未夺冠 |
| 冻结也能涨 | 不微调编码器，SQuAD 验证 F1 从 75.6 到 79.9 |

论文的结构地图：

| 章节 | 回答的问题 |
|---|---|
| §1 | 为什么 NLP 只初始化第一层；ImageNet 类比是否成立 |
| §2 | 相关工作：迁移学习、NMT、skip-thought |
| §3 | MT-LSTM 怎么训练，为什么只留编码器 |
| §4 | CoVe 怎么定义，为什么是逐 token 拼接 |
| §5 | BCN 分类模型怎么把两句话互相条件化 |
| §6 | DCN 问答模型怎么接入 CoVe |
| §7 | 七个数据集与训练细节 |
| §8 | 主结果、数据量、字符、skip-thought 四组实验 |
| §9 | 结论、代码与开源 |

关键数字先放在这里，后文逐个解释口径：

| 量 | 数值 | 说明 |
|---|---|---|
| CoVe 维度 | 600 | 双向 2 × 300 |
| 拼接后维度 | 900 | 300 GloVe + 600 CoVe |
| MT 数据 | 3 万 / 21 万 / 700 万 | Small / Medium / Large |
| MT BLEU | 38.5 / 25.54 / 28.96 | 各自测试集，不可横向比较 |
| 验证集增益 | +0.2 ～ +3.5 | 相对 GloVe，7 项任务 |
| 最大增益 | +3.5 F1 | SQuAD |
| SOTA | 2 项 | SST-5、SNLI |
| SOTA 领先 | 0.6 / 0.1 | 百分点 |
| SQuAD 验证 | 71.3 EM / 79.9 F1 | 未提交测试 |
| skip-thought | 4800 维 | 句向量对照 |

![CoVe 的两段式流程：先学翻译，再借编码器](images/fig01-pipeline.png)

## 01 | 问题的起点：只初始化第一层

2012 年 AlexNet 之后，计算机视觉形成了一个惯例：在 ImageNet 上预训练一个 CNN，再把权重迁到检测、分割、图像描述、视觉问答。迁移的不是某一层特征，而是整个骨干网络。

NLP 的惯例不同。word2vec 和 GloVe 只给模型的第一层提供词向量；上面的 LSTM、注意力、分类器仍然从零训练。词向量是“预训练”的，但模型本身不是。

为什么会有这种不对称？论文没有展开，但可以从当时的现实推出来：

- 词向量便宜。无监督、几乎任何语料都能训，几亿词就能得到一套可用的表示。
- 深层 NLP 模型长期是任务定制的。分类、序列标注、问答的结构不同，权重不容易直接搬。
- 有监督的大规模 NLP 数据少。ImageNet 有百万级标签；大多数 NLP 任务只有几千到几十万样本。

机器翻译是例外。平行语料相对充足，任务要求模型把一整句话编码成能还原意义的状态，编码器又恰好是下游常用的 LSTM。论文的赌注是：**MT 编码器可以扮演 NLP 里的 ImageNet-CNN。**

这个类比有一个关键差别：ImageNet 的标签是图像类别，MT 的标签是另一种语言的句子。前者是“分类监督”，后者是“序列到序列的生成监督”。CoVe 的编码器不是为“理解”训练的，而是为“翻译”训练的；它学到的上下文是否适合情感分析、蕴含、问答，需要实验来回答。

静态词向量的局限很直观。GloVe 给每个词型一个向量：

- bank 在“河岸”和“银行”里是同一个向量；
- play 在“踢球”和“演戏”里是同一个向量；
- 模型只能学到这些用法的平均。

上下文表示不是 CoVe 首创。在它之前，至少有三条路线：

- **context2vec**：用目标词周围的上下文训练一个双向 LSTM，得到上下文相关的词表示；
- **skip-thought**：用相邻句子做监督，训练一个句编码器，输出整句向量；
- **TagLM**：用双向语言模型的表示做序列标注，但只取最顶层。

CoVe 的差异有四点：源任务是监督的机器翻译；输出是逐 token 的，不是整句一个向量；编码器训练完就冻结；迁移时与 GloVe 拼接，而不是替换。

逐 token 这一点很重要。下游的 LSTM、注意力、指针网络都期望一个序列；如果只给一个句向量，就要先广播或对齐，序列内部的依赖也丢了。CoVe 保持序列长度不变，把编码器在每个时间步的状态直接交给下游；论文在相关工作里特意把它和 Hill 等人“只迁移定长句向量”的做法区分开。

![静态词向量与上下文向量：一个词，两种命运](images/fig02-static-contextual.png)

## 02 | 源任务：为什么选机器翻译

论文的翻译模型基于 OpenNMT（Klein 等人，2017），是一个带注意力的序列到序列模型。源句记作 wˣ，目标句记作 wᶻ。

编码器是一个标准的 2 层双向 LSTM，隐藏大小 300。因为双向，每个时间步拼起来是 600 维。论文把它叫作 MT-LSTM，强调“这就是后面要迁移的那个编码器”。

编码过程可以写成：

h = MT-LSTM(GloVe(wˣ))

解码器是 2 层单向 LSTM。每个时间步，它根据上一个目标词向量 zₜ₋₁ 和上一个上下文调整状态 h̃ₜ₋₁ 更新：

hₜᵈᵉᶜ = LSTM([zₜ₋₁; h̃ₜ₋₁], hₜ₋₁ᵈᵉᶜ)

然后用解码器状态对编码器所有时间步打分，得到注意力权重：

αₜ = softmax(H(W₁hₜᵈᵉᶜ + b₁))

其中 H 是把编码器状态按时间堆起来的矩阵。注意力加权求和后，和解码器状态拼起来，过一个 tanh，得到上下文调整状态：

h̃ₜ = tanh(W₂[Hᵀαₜ; hₜᵈᵉᶜ] + b₂)

最后投影到目标词表：

p(ŵₜᶻ | X, w₁ᶻ…wₜ₋₁ᶻ) = softmax(W_out h̃ₜ + b_out)

这些公式不需要逐项背，关键是理解两件事：编码器必须把源句压成一组状态，让解码器在每一步都能取用；注意力让解码器知道当前该看源句的哪个位置。**翻译训练出来的状态，天然携带“哪个词和哪个词有关系”的信息。**

训练细节如下：

- 源端词向量用 CommonCrawl-840B GloVe，300 维，**完全固定**；目标端词向量随机初始化。
- 编码器和解码器的 LSTM 隐藏大小都是 300；编码器双向，输出 600。
- SGD，学习率从 1 开始；验证困惑度首次上升后，每个 epoch 减半。
- 编码器和解码器所有层的输入、输出都加 dropout，比例 0.2。
- 用 Moses 工具分词。

固定源端 GloVe 是一个刻意的约束：编码器不能靠微调词向量来“偷懒”，必须学会如何使用预训练向量做翻译。这也让 CoVe 的输入和下游的 GloVe 完全对齐。

论文用了三个规模的英德数据集：

| 名称 | 句对 | 领域 | BLEU |
|---|---|---|---|
| MT-Small / Multi30k | 30,000 | Flickr 图像描述 | 38.5 |
| MT-Medium / IWSLT 2016 | 209,772 | TED 演讲 | 25.54 |
| MT-Large / WMT 2017 | 约 700 万 | 新闻、网络、议会、欧盟文件 | 28.96 |

三个 BLEU 分别在不同测试集上：Multi30k 2016、IWSLT 2014、WMT 2016。它们不能横向比较；Multi30k 的 38.5 高，是因为图像描述句子短、领域窄。论文自己说，这些是各自数据集上的强基线，不是 SOTA 翻译系统。

这也解释了论文的动机：它不追求翻译分数，而是追求一个“见过大量语言”的编码器。翻译只是手段。标题里的 Learned in Translation，说的就是这件事：表示是在翻译里顺带学到的。

迁移时只保留编码器。解码器在翻译任务完成后丢弃；CoVe 是编码器每个时间步的输出，不是解码器的状态，也不是整句的池化向量。

![MT-LSTM：为翻译而生的两层双向编码器](images/fig03-mt-lstm.png)

## 03 | CoVe：把编码器的每个 token 状态留下来

CoVe 的定义只有一行：

CoVe(w) = MT-LSTM(GloVe(w))

给定一个词序列 w，先查 GloVe 得到 300 维向量序列，再送进 MT-LSTM，得到 600 维状态序列。下游使用时再拼一次：

w̃ = [GloVe(w); CoVe(w)]

拼接后每个 token 是 900 维。论文的 Figure 1b 画的就是这个结构：CoVe 不是替换输入，而是在输入旁边加一路上下文特征。

把 CoVe 的属性列成表：

| 属性 | 取值 | 含义 |
|---|---|---|
| 维度 | 600 | 双向各 300 |
| 粒度 | 每个 token | 序列长度不变 |
| 上下文 | 整句 | 双向 LSTM 的两端都看过 |
| 训练信号 | 英德翻译 | 监督、需要平行语料 |
| 下游适配 | 无 | 冻结，不微调 |
| 使用方式 | 与 GloVe 拼接 | 900 维 |

有四个容易混淆的点，需要在这里说清楚。

**第一，CoVe 不是一张新的词向量表。** 它是一个句子级的函数。同一个词在不同句子里得到不同的 CoVe；同一个句子每次计算结果相同，因为编码器是确定的、冻结的。它更像“每个句子的特征提取器”，而不是“词表”。

**第二，CoVe 不是把 GloVe 替换掉。** 论文所有主实验都是拼接；没有“只用 CoVe”的消融。作者的理由是两者互补：GloVe 保留词级语义，CoVe 提供上下文和句法信息。但“拼接一定优于替换”不是论文证明的结论，只是一个合理的设计选择。

**第三，CoVe 不是任务特定的。** 它在 MT 上训练一次，之后冻结。下游任务只训练自己的分类器或问答模型，不更新编码器。这降低了迁移成本，也避免了在小数据集上微调大编码器的过拟合；代价是编码器无法针对下游任务调整。

**第四，CoVe 不是无监督的。** 它需要平行语料。这是它和 ELMo 最大的区别：ELMo 用单语语言模型，数据几乎无限；CoVe 用翻译，数据受平行语料限制。论文把 MT 当作“数据充足的源任务”，但“充足”是相对于当时的 NLP 监督数据而言，不是相对于今天的单语文本。

成本也要算。每个 token 从 300 维变成 900 维，下游 LSTM 的输入层变大；每句话多一次 2 层 BiLSTM 前向。好处是编码器冻结，如果下游语料固定，可以离线预计算所有 CoVe，训练时只读特征；如果是在线服务，延迟和显存都要另算。论文没有给推理成本、吞吐或延迟数字。

![CoVe 的拼贴：每个 token 900 维](images/fig04-concatenation.png)

## 04 | 下游模型：一个分类底座，一个问答模型

为了测试 CoVe 是否“普遍有用”，论文没有只挑一个任务，而是搭了一个能处理单句和句对的分类模型，叫 BCN（Biattentive Classification Network），另外改了 DCN 做问答。

### 4.1 BCN：让两句话互相看

BCN 的输入是两条序列 x 和 y。单句任务（比如 SST、IMDb）把同一句话复制成两路，这样就统一成了句对任务。

每一路先过一个 ReLU 前馈网络 f，再过一个 BiLSTM，得到任务特定的表示：

x = biLSTM(f(w̃ˣ))
y = biLSTM(f(w̃ʸ))

然后把两个序列按时间堆成矩阵 X 和 Y，做双向注意力（biattention）：

A = XYᵀ

对 A 做行归一化和列归一化，得到两组注意力权重；再用它们对另一条序列加权求和，得到上下文摘要 Cx 和 Cy。当 x = y 时，这实际上是一种自注意力。

接下来把原表示、与上下文摘要的差、与原表示的逐元素乘积拼起来：

X|y = biLSTM([X; X − Cy; X ⊙ Cy])
Y|x = biLSTM([Y; Y − Cx; Y ⊙ Cx])

这个设计的意思是：保留原信号（X），显式编码“和对方差多少”（X − Cy），再用逐元素乘积放大或抑制某些维度（X ⊙ Cy）。然后沿时间做四种池化：max、mean、min、self-attentive；拼成一个向量，过 3 层带 BatchNorm 的 maxout 网络，输出类别分布。

BCN 不是论文的主要贡献。它的作用是提供一个统一的测试底座：同一个模型结构，只换输入表示（GloVe、char、CoVe），就能比较不同表示的价值。这比每个任务调一个专用模型更干净。

### 4.2 DCN：问答模型只换输入

问答任务用 Dynamic Coattention Network（DCN）。和 BCN 类似，两条序列先过前馈和 BiLSTM；区别是前馈网络 g 用 tanh 而不是 ReLU。一条序列是文档，一条是问题；后面接 DCN 原本的 coattention 和动态解码器，预测答案在文档中的起止位置。

这里的关键不是 DCN 的结构，而是：**CoVe 可以插进一个并非为它设计的模型，并且仍然带来提升。** 这比“在某个定制模型上刷分”更能说明表示的通用性。

![BCN：先把两句话互相看一遍](images/fig05-bcn.png)

## 05 | 实验设置：七项任务，三种 CoVe

论文选了七项常见任务，覆盖单句分类、句对分类和抽取式问答：

| 数据集 | 任务 | 训练规模 | 指标 |
|---|---|---|---|
| SST-2 | 二分类情感 | 56.4k | 准确率 |
| SST-5 | 五分类情感 | 94.2k | 准确率 |
| IMDb | 二分类情感 | 22.5k | 准确率 |
| TREC-6 | 六分类问题 | 5k | 准确率 |
| TREC-50 | 五十分类问题 | 5k | 准确率 |
| SNLI | 蕴含三分类 | 550k | 准确率 |
| SQuAD | 抽取式问答 | 87.6k | EM / F1 |

几个数据处理细节：

- SST 用所有长度大于 3 的子树；SST-2 去掉中性样本后约 56,400 条，SST-5 约 94,200 条。
- IMDb 有 25,000 条多句影评，截断到前 200 词，留 2,500 条做验证，训练集 22,500 条。
- TREC 留 452 条做验证，5,000 条训练。
- SNLI 有 550,152 条训练、10,000 条验证、10,000 条测试。
- SQuAD 有 87,599 条训练、10,570 条开发集；答案假定在段落中原样出现。

下游训练设置：

- GloVe 和 MT-LSTM 全部冻结；只训练 BCN / DCN。
- LSTM 隐藏大小 300。
- Adam，学习率 0.001。
- 所有前馈层之前加 dropout，比例在 0.1、0.2、0.3 中选。
- maxout 池化 4 个通道，维度依次降 2、4 或 8 倍，再降 2 倍，最后投影到输出维度。

评估协议需要特别注意：

- 主表（Table 2）报的是**验证集**，不是测试集。
- 测试表（Table 4）报的是每个任务在验证集上选出的最佳配置，再报测试集。
- SQuAD 只报验证集，论文明确说没有提交测试服务器。
- 论文没有报告多次运行的均值、方差或显著性检验。

这四点决定了后面所有数字的解读方式：它们是一次运行的、经过验证集选择的点估计，不是带误差棒的结论。

## 06 | 主结果：七项任务都涨，但 SOTA 只有两项

先看验证集。为了排版，把表拆成两张：第一张是 Random、GloVe、Char 三个基线；第二张是三种 CoVe 和“GloVe + Char + CoVe-L”的组合。

| 数据集 | Random | GloVe | Char |
|---|---|---|---|
| SST-2 | 84.2 | 88.4 | 90.1 |
| SST-5 | 48.6 | 53.5 | 52.2 |
| IMDb | 88.4 | 91.1 | 91.3 |
| TREC-6 | 88.9 | 94.9 | 94.7 |
| TREC-50 | 81.9 | 89.2 | 89.8 |
| SNLI | 82.3 | 87.7 | 87.7 |
| SQuAD | 65.4 | 76.0 | 78.1 |

| 数据集 | CoVe-S | CoVe-M | CoVe-L | 全部拼接 |
|---|---|---|---|---|
| SST-2 | 89.0 | 90.9 | 91.1 | 91.2 |
| SST-5 | 54.0 | 54.7 | 54.5 | 55.2 |
| IMDb | 90.6 | 91.6 | 91.7 | 92.1 |
| TREC-6 | 94.7 | 95.1 | 95.8 | 95.8 |
| TREC-50 | 89.6 | 89.6 | 90.5 | 91.2 |
| SNLI | 87.3 | 87.5 | 87.9 | 88.1 |
| SQuAD | 76.5 | 77.1 | 79.5 | 79.9 |

表头的 CoVe-S/M/L 是论文的写法。因为 Eq. 6 始终把 CoVe 和 GloVe 拼接，这三列实际上是 GloVe+CoVe，不是 CoVe 单独使用；“全部拼接”是 GloVe+Char+CoVe-L。SQuAD 列是 F1，其余是准确率。

相对 GloVe 的增量：

| 数据集 | CoVe-S | CoVe-M | CoVe-L |
|---|---|---|---|
| SST-2 | +0.6 | +2.5 | +2.7 |
| SST-5 | +0.5 | +1.2 | +1.0 |
| IMDb | −0.5 | +0.5 | +0.6 |
| TREC-6 | −0.2 | +0.2 | +0.9 |
| TREC-50 | +0.4 | +0.4 | +1.3 |
| SNLI | −0.4 | −0.2 | +0.2 |
| SQuAD | +0.5 | +1.1 | +3.5 |

从这张表能读出三件事：

- CoVe-L 在七项任务上全部为正；最大的增益在 SQuAD（+3.5 F1），最小在 SNLI（+0.2）。
- CoVe-S 在 IMDb、TREC-6、SNLI 上是负增益；小翻译模型不一定帮上忙。
- 增益不是均匀的。SST-2 和 SQuAD 受益明显，SNLI 几乎不动。均值约 +1.5 个点（SQuAD 按 F1 计），但分布很宽。

测试集的结果更克制：

| 任务 | 本文最好 | 此前最好 | 差值 | 结果 |
|---|---|---|---|---|
| SST-2 | 90.3 | 91.8 | −1.5 | 未夺冠 |
| SST-5 | 53.7 | 53.1 | +0.6 | SOTA |
| IMDb | 91.8 | 94.1 | −2.3 | 未夺冠 |
| TREC-6 | 95.8 | 96.1 | −0.3 | 未夺冠 |
| TREC-50 | 90.2 | 97.2 | −7.0 | 未夺冠 |
| SNLI | 88.1 | 88.0 | +0.1 | SOTA |

此前最好的模型：SST-2 是 bmLSTM，SST-5 是 NTI，IMDb 是 Virtual，TREC-6 是 LSTM-CNN，TREC-50 是规则系统 Rules，SNLI 是 600D ESIM。

论文摘要说得很准确：CoVe 所在的最佳模型（BCN+Char+CoVe）把“细粒度情感分析”和“蕴含”推到 SOTA，也就是 SST-5 和 SNLI；它没有说七项都 SOTA。SST-5 领先 0.6 个百分点，SNLI 领先 0.1 个百分点。SNLI 测试集 10,000 条，0.1 个百分点约等于 10 条样本；这个领先幅度在没有方差信息时非常脆弱。

SQuAD 单独看：

| 模型 | EM | F1 |
|---|---|---|
| LR | 40.0 | 51.0 |
| DCR | 62.5 | 72.1 |
| hM-LSTM+AP | 64.1 | 73.9 |
| DCN+Char | 65.4 | 75.6 |
| BiDAF | 68.0 | 77.3 |
| R-NET | 71.1 | 79.5 |
| DCN+Char+CoVe | 71.3 | 79.9 |

这是验证集。CoVe 把 DCN+Char 从 65.4/75.6 推到 71.3/79.9，提升 5.9 EM / 4.3 F1，超过已发表 R-NET 的验证成绩 0.2 EM / 0.4 F1。论文没有提交测试集，所以这只是开发集上的比较，不能等同于排行榜成绩。

这里有一个需要打问号的细节：表里的“DCN+Char”是 65.4/75.6，恰好等于 DCN 原论文单模型的 dev 分数；而 DCN 原文只用了固定的 GloVe，没有字符 n-gram。论文说“原 DCN 已经用了字符 n-gram”，但数字和来源对不上。可能是复现时加了 char 后成绩巧合相同，也可能这个基线其实是 DCN 原版。无论哪种，SQuAD 的 +5.9 EM 里有多少来自 CoVe、有多少来自基线配置，读者应该保留一点怀疑。

逐任务看，CoVe 的效果并不神秘：

- **SST-2**：验证集 +2.7，是七项里第二大的；但测试 90.3 仍低于 bmLSTM 的 91.8。二分类情感本来就被语言模型式的方法占优。
- **SST-5**：验证集 +1.0，测试 53.7 超过 NTI 的 53.1。五分类更难，上下文信息更有用。
- **IMDb**：验证集 +0.6，测试 91.8 远低于 Virtual 的 94.1。IMDb 是长文本、多句，论文把输入截断到前 200 词；CoVe 也只能看到这 200 词，截断之外的信息帮不上。
- **TREC-6 / 50**：问题分类数据只有 5,000 条，CoVe 的增益有限；TREC-50 上规则系统 97.2 远高于神经模型 90.2，说明这个数据集的性质特殊。
- **SNLI**：验证集 +0.2，测试 +0.1。蕴含需要句对推理，CoVe 是单句编码，对句对交互的帮助有限；主要贡献来自 BCN 的 biattention。
- **SQuAD**：验证集 +3.5 F1，是最大的；问答需要把问题词和文档词对齐，CoVe 的上下文表示正好补上了词级 GloVe 缺少的部分。

![七项任务的增益：CoVe-L 相对 GloVe](images/fig06-gains.png)

## 07 | 三个对照：数据量、字符、skip-thought

### 7.1 翻译数据越多，下游越好吗

论文训练了三个 MT-LSTM：3 万、21 万、700 万句对。把 CoVe-S/M/L 的验证成绩和 GloVe 相减，得到第 06 节那张增量表。

趋势是清楚的：CoVe-L 在七项任务上全部为正；CoVe-M 在六项为正、SNLI 为负；CoVe-S 在四项为正、三项为负。七个任务里有六个随数据量整体上涨（TREC-50 中段持平），只有 SST-5 从 M 到 L 略微回落（54.7 → 54.5）。

论文的结论是“MT 数据量与下游表现正相关”。这个结论在方向上成立，但证据强度有限：

- 只有三个数据点，无法拟合 scaling law。
- 三个数据集不只是“大小”不同：Multi30k 是图像描述，句子短、领域窄；IWSLT 是 TED 演讲，口语化；WMT 是新闻、议会、网络文本，领域最杂。数据量、领域、语言复杂度三个变量一起变，无法单独归因。
- 没有控制“同样领域、不同大小”的对照。所以“更多数据更好”和“更复杂的数据更好”在这篇论文里是混在一起的。

### 7.2 CoVe 与字符 n-gram

论文把 CoVe 和字符 n-gram 做了对比。CoVe-L 在七项任务上都高于 Char；把 CoVe、char、GloVe 三者拼接后，所有任务都不低于任一单独使用。论文据此说，CoVe 提供的信息与词级 GloVe、字符级 n-gram 都互补。

这个结论有一个方法上的缺口：主表里没有“GloVe+Char”这一列。表里有 GloVe、Char、CoVe、GloVe+Char+CoVe，但没有 GloVe+Char 的完整数字。因此，CoVe 在“GloVe+Char 之上”的增量只能从 Figure 3b 的图形趋势看，不能从表里逐项核对。论文说“拼接字符特征还能再涨”，这很可能是真的，但读者拿不到精确的对照数字。

### 7.3 CoVe 与 skip-thought

skip-thought 是当时有代表性的句向量迁移方法：无监督训练一个编码器，把句子压成 4800 维向量，再迁移到分类任务。论文在五个分类任务上做了对照：

| 数据集 | Skip-Thought | GloVe+Char+CoVe-L | 差值 |
|---|---|---|---|
| SST-2 | 88.7 | 91.2 | +2.5 |
| SST-5 | 52.1 | 55.2 | +3.1 |
| TREC-6 | 94.2 | 95.8 | +1.6 |
| TREC-50 | 89.6 | 91.2 | +1.6 |
| SNLI | 86.0 | 88.1 | +2.1 |

CoVe 全面更高。但这不是一个干净的对照：

- 维度不同：skip-thought 是 4800 维句向量，CoVe 是 600 维 token 向量；前者要先适配到下游序列，后者直接拼接。
- 粒度不同：一个是句级，一个是 token 级；任务越依赖词序，token 级越占优。
- 监督信号不同：skip-thought 是无监督相邻句，CoVe 是监督翻译；数据量和任务难度都不同。
- 论文提到 4800 维 skip-thought 让训练更不稳定，600 维 CoVe 更好训；这也是维度差异带来的，不完全是方法优劣。

所以这张表能说明“在这套实验设置下，CoVe 更适合分类迁移”，但不能说明“翻译监督优于 skip-thought 的无监督目标”。要回答后者，需要控制维度、粒度和数据量。

![更多翻译数据，是否带来更好的下游表示？](images/fig07-data.png)

## 08 | 为什么有效，以及证据的边界

论文没有做表示分析：没有 probing，没有可视化，没有逐层消融。它只能从结果反推机制。比较合理的解释有四条：

**第一，翻译要求保真。** 编码器要把源句压成一组状态，让解码器还原出目标句；如果它只记住词袋，翻译会失败。因此，CoVe 里可能包含词序、句法结构、词与词的关系，这些是情感、蕴含、问答都可能用到的信息。

**第二，逐 token 输出与下游结构兼容。** 下游的 LSTM、注意力、指针网络都按序列工作；CoVe 保持序列长度，编码器状态之间的依赖也一起迁移过去。句向量做不到这一点。

**第三，它与 GloVe、字符特征互补。** GloVe 给词级语义，字符 n-gram 给形态信息，CoVe 给上下文；三者拼接，下游可以自己学权重。实验上，三者组合确实最高。

**第四，数据量正向相关。** 更大的翻译模型见过更多领域、更复杂的句子，编码器的表示更通用。CoVe-S 在三个任务上负增益，CoVe-L 全为正，说明“翻译编码器有用”是有条件的：它需要足够的数据和足够好的翻译质量。

但这些解释都是推断，不是论文证明的。下面这些边界，决定了结论能走多远。

**边界一：增益是温和的。** 七项任务平均约 +1.5 个点（SQuAD 按 F1 计）；SOTA 只有两项，领先 0.6 和 0.1。论文的贡献是“方向可行”，不是“大幅提升”。

**边界二：没有方差信息。** 论文没有报告多次种子、均值、标准差或显著性检验。SST-5 的 +0.6、SNLI 的 +0.1 很可能落在运行噪声里；不能把它们当作稳定的排序。

**边界三：小数据会伤。** CoVe-S 在 IMDb（−0.5）、TREC-6（−0.2）、SNLI（−0.4）上低于 GloVe。这不是“CoVe 永远有用”，而是“翻译数据足够多、领域足够匹配时才有用”。

**边界四：没有 GloVe+Char 完整基线。** 如第 07 节所说，主表缺少这一列；CoVe 在最强基线之上的增量，只有图形证据。要严格证明“CoVe 比字符特征更好”，应该补一张 GloVe+Char 的表。

**边界五：没有微调消融。** 论文把所有编码器冻结，没有比较“冻结 vs 微调”。后来的工作普遍发现微调更强；CoVe 的“冻结也能涨”是一个有价值的结论，但不能推广成“冻结优于微调”。

**边界六：SQuAD 只报验证集。** 论文明确没有提交测试；DCN+Char 基线的标签和数字还有疑问。SQuAD 的 +5.9 EM 是整篇论文最大的增益，也是最需要谨慎解读的数字。

**边界七：只有英德到英语。** 源语言是英语，目标语言是德语；下游全是英语任务。没有多语言、跨语言、低资源语言的实验。“翻译编码器可迁移”是否适用于其他语言对，论文没有回答。

**边界八：成本没有分析。** 900 维输入、每句多一次 BiLSTM 前向；论文没有给训练时间、推理延迟、显存占用。对于当时的 GPU，这些成本可能可接受；对于今天的服务，需要重新算账。

**边界九：ImageNet 类比只测了一个源任务。** 论文没有比较“翻译编码器”和“语言模型编码器”在同等数据、同等维度下的效果；它只和 skip-thought 做了不完全公平的对照。ELMo 后来用语言模型证明，不需要平行语料也能得到更好的上下文表示。

**边界十：测试集选择。** 每个任务在验证集上选最佳配置（GloVe / CoVe / char 的组合），再报测试。这是常见做法，但会带来轻微的选择偏差；如果配置多了，测试分数会被高估一点。

把常见的转述偏差列成表：

| 常见说法 | 论文实际 | 需要补充的边界 |
|---|---|---|
| CoVe 是新的词向量 | 是 MT 编码器的 token 输出 | 不是词表；每句重算 |
| CoVe 全面 SOTA | 只有 SST-5、SNLI | 其余四项未夺冠 |
| CoVe 一定比 GloVe 好 | CoVe-L 全胜；CoVe-S 会伤 | 数据量小可能负增益 |
| CoVe 不需要标注 | 需要平行语料 | 与 ELMo 的无监督 LM 不同 |
| CoVe 可以替代 GloVe | 论文始终拼接 | 没有单独使用的消融 |
| 增益来自“上下文” | 论文没有表示分析 | 机制是推断 |
| CoVe 适用于所有语言 | 只做英德到英语 | 跨语言未验证 |
| 冻结优于微调 | 论文没比 | 后来微调普遍更强 |

## 09 | 历史位置：CoVe → ELMo → GPT/BERT

CoVe 的意义，要放回 2017 到 2018 年的预训练谱系里看。它挂上 arXiv 时，Transformer 已经发表两个月；但 CoVe 仍用 LSTM，因为当时的 NMT 和大多数下游模型都以 RNN 为主。

| 模型 | 信号 | 架构 | 表示 | 用法 |
|---|---|---|---|---|
| skip-thought（2015） | 无监督相邻句 | GRU | 整句 4800 维 | 冻结 |
| CoVe（2017） | 监督英德翻译 | 2 层 BiLSTM | token 600 维 | 冻结拼接 |
| ELMo（2018） | 无监督 biLM | 2 层 biLSTM，4096 | 全层加权 | 冻结 |
| GPT（2018） | 无监督 LM | Transformer | 全层 | 微调 |
| BERT（2018） | 无监督 MLM | Transformer | 全层 | 微调 |

**CoVe 与 ELMo 的相同点**：都是 feature-based 迁移；都冻结预训练编码器；都把 token 级上下文表示交给下游；都在多个任务上验证。

**不同点**：

- 预训练信号：CoVe 用平行语料做翻译；ELMo 用单语文本做语言模型。后者的数据几乎无限，也不受语言对限制。
- 架构：CoVe 是 2 层、300 隐藏的 BiLSTM；ELMo 是 2 层、4096 隐藏的 biLSTM，加字符 CNN 和投影。
- 表示：CoVe 只用最顶层输出；ELMo 把每一层都暴露给下游，让任务学习加权组合。
- 结果：ELMo 在六项任务上大幅刷新 SOTA；CoVe 只在 SST-5 和 SNLI 两项上达到 SOTA，提升温和得多。两者的基线、数据划分和评测口径不同，不能直接比分数。
- 影响：ELMo 之后，“上下文词向量”成为标准术语；CoVe 的“context vectors”逐渐被归入前史。

**CoVe 与 GPT/BERT 的分岔**：GPT 和 BERT 把“预训练 + 微调”做成端到端范式，Transformer 取代 LSTM，任务特定结构被一个统一模型加分类头替代。CoVe 的“冻结特征 + 拼接”路线没有消失，但在 NLP 主线上让位给了微调。今天仍然能在检索、聚类、轻量级分类里看到 feature-based 的影子，但主流是微调或提示。

CoVe 留下的三件事：

- token 级迁移：表示保持序列长度，可以直接接下游序列模型；
- 预训练编码器可迁移：源任务不必是下游任务，只要数据足够、任务要求保真；
- 上下文表示比静态词向量多一层信息：同一个词在不同句子里应该不同。

被替换的三件事：

- 源任务：翻译 → 单语语言模型；
- 架构：2 层 LSTM → 深层 Transformer；
- 用法：冻结拼接 → 端到端微调。

从这个角度看，CoVe 是 ELMo 之前的重要一步，也是“预训练 + 迁移”从 CV 搬到 NLP 的一次早期尝试。它证明了方向，但没有给出最终答案。

论文还开源了 PyTorch 代码和最佳 MT-LSTM，并给出从编码器生成 CoVe 的示例；这让它成为当时少数可以直接复现的迁移表示工作。

![CoVe 在预训练谱系里的位置](images/fig08-lineage.png)

## 10 | 工程启示：如果今天复现 CoVe

如果把这篇论文落到工程实践，最先要问的不是“CoVe 能涨多少”，而是“我的基线够不够强、我的评估够不够干净”。

论文的结论可以转成五条工程判断：

| 论文的结论 | 工程上的含义 |
|---|---|
| 翻译编码器可迁移 | 选一个数据多、要求保真的源任务 |
| token 级表示有用 | 保持序列长度，别急着池化 |
| 冻结也能涨 | 先做 feature-based 基线，再尝试微调 |
| 数据越多越好 | 源数据规模和领域都要看 |
| 小数据可能伤 | 先跑 S/M/L 对照，别默认正增益 |

如果今天要复现或改造 CoVe，建议按这个顺序：

1. **先复现最强基线。** 至少要有 GloVe、字符 n-gram、GloVe+Char 三条线；否则无法判断 CoVe 的增量是不是来自“多了一路特征”。
2. **固定随机种子，跑多次。** 至少 3 次，报告均值和方差；SST-5、SNLI 这种 0.1 到 0.6 的差距，没有方差信息说明不了问题。
3. **用验证集选配置，测试集只报一次。** 不要在同一测试集上反复调参；如果必须调，用交叉验证或留出集。
4. **报告所有任务。** 不要只报 SOTA；把没赢的任务也列出来，读者才能判断方法的适用范围。
5. **做数据量对照。** 至少 Small / Medium / Large 三档，控制领域和预处理；否则“数据越多越好”只是相关，不是因果。
6. **做表示消融。** CoVe alone、GloVe+CoVe、GloVe+Char+CoVe、替换 vs 拼接，至少四组；论文缺的，复现时应该补上。
7. **做冻结 vs 微调对照。** 冻结是论文的设定，不是唯一选择；微调通常更强，但成本和小数据过拟合要另算。
8. **算推理成本。** 900 维输入、额外一次 BiLSTM 前向；离线预计算和在线计算的账完全不同。
9. **检查领域匹配。** 翻译数据是新闻、议会、网络文本；下游如果是医疗、法律、口语，分布差异可能吃掉增益。
10. **如果目标是无平行语料场景，直接看 ELMo 路线。** CoVe 的前提是平行语料；没有这个前提，它的方法不适用。

一句话：先把基线、方差、测试集三件事做干净，再谈 CoVe 的增量。顺序反了，很容易把运行噪声当成方法收益。

![如果今天复现 CoVe：先问五个问题](images/fig09-checklist.png)

## 11 | 三句话结论

- CoVe 把翻译编码器的 token 级输出当作上下文特征，和 GloVe 拼接后冻结迁移；CoVe-L 在七项任务的验证集上全部优于 GloVe，但测试集只有 SST-5 和 SNLI 达到 SOTA（BCN+Char+CoVe），领先 0.6 和 0.1 个百分点。
- 它的价值不在分数，而在范式：证明了“在一个数据充足的源任务上预训练深层编码器，再把 token 级表示迁移到其他任务”可行；ELMo 随后把源任务换成语言模型，把这条路推到了主流。
- 读这篇论文时，最该记住的是它的边界：增益温和、没有方差、小数据可能伤、SQuAD 只报验证集、没有 GloVe+Char 完整基线；这些边界比“CoVe 比 GloVe 好”更重要。

## 参考文献

1. McCann, B., Bradbury, J., Xiong, C., Socher, R. Learned in Translation: Contextualized Word Vectors. arXiv:1708.00107, 2017. NIPS 2017.
2. Pennington, J., Socher, R., Manning, C. D. GloVe: Global Vectors for Word Representation. EMNLP, 2014.
3. Mikolov, T., Chen, K., Corrado, G., Dean, J. Efficient Estimation of Word Representations in Vector Space. ICLR Workshop, 2013.
4. Kiros, R., Zhu, Y., Salakhutdinov, R., et al. Skip-Thought Vectors. NIPS, 2015.
5. Peters, M. E., Neumann, M., Iyyer, M., et al. Deep Contextualized Word Representations. NAACL, 2018.
6. Radford, A., Narasimhan, K., Salimans, T., Sutskever, I. Improving Language Understanding by Generative Pre-Training. Technical Report, 2018.
7. Devlin, J., Chang, M.-W., Lee, K., Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL, 2019.
8. Howard, J., Ruder, S. Universal Language Model Fine-tuning for Text Classification. ACL, 2018.
9. Vaswani, A., Shazeer, N., Parmar, N., et al. Attention Is All You Need. NIPS, 2017.
10. Xiong, C., Zhong, V., Socher, R. Dynamic Coattention Networks For Question Answering. ICLR, 2017.
11. Seo, M., Kembhavi, A., Farhadi, A., Hajishirzi, H. Bidirectional Attention Flow for Machine Comprehension. ICLR, 2017.
12. Wang, W., Yang, N., Wei, F., et al. Gated Self-Matching Networks for Reading Comprehension and Question Answering. ACL, 2017.
13. Bowman, S. R., Angeli, G., Potts, C., Manning, C. D. A Large Annotated Corpus for Learning Natural Language Inference. EMNLP, 2015.
14. Socher, R., Perelygin, A., Wu, J., et al. Recursive Deep Models for Semantic Compositionality Over a Sentiment Treebank. EMNLP, 2013.
15. Maas, A. L., Daly, R. E., Pham, P. T., et al. Learning Word Vectors for Sentiment Analysis. ACL, 2011.
16. Rajpurkar, P., Zhang, J., Lopyrev, K., Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP, 2016.
17. Voorhees, E. M., Tice, D. M. The TREC-8 Question Answering Track Evaluation. TREC, 1999.
18. Specia, L., Frank, S., Sima'an, K., Elliott, D. A Shared Task on Multimodal Machine Translation and Crosslingual Image Description. WMT, 2016.
19. Cettolo, M., Niehues, J., Stüker, S., et al. The IWSLT 2015 Evaluation Campaign. IWSLT, 2015.
20. Koehn, P., Hoang, H., Birch, A., et al. Moses: Open Source Toolkit for Statistical Machine Translation. ACL, 2007.
21. Klein, G., Kim, Y., Deng, Y., et al. OpenNMT: Open-Source Toolkit for Neural Machine Translation. arXiv:1701.02810, 2017.
22. Bahdanau, D., Cho, K., Bengio, Y. Neural Machine Translation by Jointly Learning to Align and Translate. ICLR, 2015.
23. Sutskever, I., Vinyals, O., Le, Q. V. Sequence to Sequence Learning with Neural Networks. NIPS, 2014.
24. Luong, T., Pham, H., Manning, C. D. Effective Approaches to Attention-based Neural Machine Translation. EMNLP, 2015.
25. Hashimoto, K., Xiong, C., Tsuruoka, Y., Socher, R. A Joint Many-Task Model: Growing a Neural Network for Multiple NLP Tasks. arXiv:1611.01587, 2016.
26. Hill, F., Cho, K., Jean, S., Bengio, Y. The Representational Geometry of Word Meanings Acquired by Neural Machine Translation Models. Machine Translation, 2017.
27. Melamud, O., Levy, O., Dagan, I. context2vec: Learning Generic Context Embedding with Bidirectional LSTM. CoNLL, 2016.
28. Peters, M. E., Ammar, W., Bhagavatula, C., Power, R. Semi-supervised Sequence Tagging with Bidirectional Language Models. ACL, 2017.
29. Goodfellow, I. J., Warde-Farley, D., Mirza, M., et al. Maxout Networks. ICML, 2013.
30. Ioffe, S., Szegedy, C. Batch Normalization: Accelerating Deep Network Training by Reducing Internal Covariate Shift. ICML, 2015.
31. Krizhevsky, A., Sutskever, I., Hinton, G. E. ImageNet Classification with Deep Convolutional Neural Networks. NIPS, 2012.
32. Conneau, A., Kiela, D., Schwenk, H., et al. Supervised Learning of Universal Sentence Representations from Natural Language Inference Data. EMNLP, 2017.
33. Salesforce Research. CoVe: Contextualized Word Vectors. GitHub, salesforce/cove, 2017.
