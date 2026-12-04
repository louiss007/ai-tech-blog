# ELMo 论文精读：深度上下文词向量如何改变预训练

> 逐节拆解 2018 年 Allen AI / UW 论文 Deep contextualized word representations
>
> 适合读者：用过 word2vec / GloVe，想知道“上下文词向量”最初怎么做的人

2018 年初，NLP 还处在“词向量”时代。word2vec、GloVe 给每个词一个固定向量；一个 `play` 只有一个表示，既可能是“踢球”，也可能是“演戏”。模型要靠下游任务自己从上下文里猜出区别。

ELMo 换了一个思路：词向量不应该是查表结果，而应该是整个句子的函数。它先在大规模文本上预训练一个双向语言模型（biLM），再把每一层的内部状态按任务学习权重组合起来，得到上下文相关的词向量。

结果很直接：六项 NLP 任务全部刷新 SOTA。

- SQuAD F1 从 81.1 到 85.8，相对误差降低 24.9%；
- SRL F1 从 81.4 到 84.6；
- Coref F1 从 67.2 到 70.4；
- NER F1 从 90.15 到 92.22；
- SST-5 准确率从 51.4 到 54.7；
- SNLI 准确率从 88.0 到 88.7。

这篇精读按论文结构走：问题、biLM、模型、ELMo 表示、下游用法、实验、分析、边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Deep contextualized word representations |
| 作者 | Matthew E. Peters, Mark Neumann, Mohit Iyyer, Matt Gardner, Christopher Clark, Kenton Lee, Luke Zettlemoyer |
| 机构 | Allen Institute for AI；University of Washington |
| 发表 | NAACL 2018；arXiv 2018-02-15，v2 2018-03-22 |
| 模型 | 2 层 biLSTM，4096 隐藏单元，512 维投影，字符级 CNN |
| 数据 | 1B Word Benchmark，约 30M 句 |
| 任务 | SQuAD、SNLI、SRL、Coref、NER、SST-5 |

论文的一句话结论是：

**用预训练 biLM 的所有层内部状态，按任务学习权重组合成上下文词向量；在六项 NLP 任务上刷新 SOTA，证明“深层、上下文相关、全层融合”比单一静态词向量更强。**

三个关键数字：

- 六项任务全部超过强基线；
- SQuAD F1 +4.7，相对误差降低 24.9%；
- SRL / Coref F1 各 +3.2，NER F1 +2.06。

## 01 | 问题：一个词一个向量不够

传统词向量的核心假设是“一个词型（word type）对应一个向量”。这在很多任务上够用，但遇到多义词就露出破绽：

- `play` 可以是动词“玩 / 演奏”，也可以是名词“戏剧”；
- `bank` 可以是“银行”，也可以是“河岸”；
- 同一个词在不同句法结构里，角色也不同。

word2vec、GloVe 把所有上下文压成一个向量，模型只能学到这些用法的“平均”。到了下游任务，分类器还得自己从上下文里重新区分。

另一个问题是未登录词（OOV）。传统词表是固定的，遇到没见过的词只能给一个 `UNK`；而形态变化、专有名词、拼写变体又很常见。

在 ELMo 之前，已经有一些上下文表示的工作：

- **context2vec**：用双向 LSTM 编码目标词周围的上下文；
- **CoVe**：用机器翻译编码器生成上下文向量，但依赖平行语料；
- **TagLM**：用 biLM 做序列标注，但只取最顶层。

这些工作证明“上下文表示”有价值，但都有局限：要么只用一个方向，要么只用最顶层，要么依赖翻译数据。ELMo 的切入点是：用纯单语文本预训练 biLM，把**所有层**都暴露给下游任务，让任务自己学怎么组合。

## 02 | biLM：两个方向，共享输入与输出

ELMo 的底座是一个双向语言模型（biLM）。

给定 token 序列 `(t_1, ..., t_N)`，前向语言模型计算：

```text
p(t_1, ..., t_N) = Π p(t_k | t_1, ..., t_{k-1})
```

后向语言模型反过来，用右侧上下文预测当前词：

```text
p(t_1, ..., t_N) = Π p(t_k | t_{k+1}, ..., t_N)
```

biLM 联合最大化两个方向的对数似然。论文的一个关键设计是：**前向和后向共享 token 表示和 Softmax 层，但 LSTM 参数各自独立。**

为什么用语言模型做预训练？因为它不需要标注：给定一段文本，下一个词（或上一个词）就是天然的监督信号。要预测得准，模型必须同时学到词法、句法和一定的语义；两个方向各预测一侧，再把表示拼起来，就得到了比静态词向量更丰富的上下文表示。

共享设计有两个好处：

- 两个方向看到的是同一个词表示和同一个输出词表，避免各学一套；
- LSTM 仍然可以各自专注一个方向，不需要在每一层做复杂的双向融合。

设 biLM 有 `L` 层。对每个 token，每一层都会输出一个上下文相关的表示；前向和后向在第 `j` 层的输出拼起来，记作 `h_{k,j}`。最顶层的输出用来预测下一个（或上一个）token。

这里要区分清楚：ELMo 的“双向”是两个单向 LSTM 的拼接，不是每一层都同时看左右。前向 LSTM 只看左侧，后向 LSTM 只看右侧；它们共享输入和输出层，但在每一层内部仍然是单向的。BERT 后来把这一点作为主要批评之一，改用 Masked LM 做“深度双向”。

![ELMo 的 biLM 架构](images/fig01-bilm-architecture.png)

*图 1：字符级 CNN 生成 token 表示；前向、后向两层 LSTM 分别建模，共享 token 表示与 Softmax。*

## 03 | 模型与预训练：字符 CNN + 两层 LSTM

ELMo 的 biLM 规格如下：

| 项目 | 设置 |
|---|---|
| 层数 | 2 层 biLSTM |
| 隐藏单元 | 每层 4096 |
| 投影维度 | 512 |
| 残差连接 | 第 1 层到第 2 层 |
| 字符 CNN | 2048 个字符 n-gram 过滤器 |
| 词表示 | 字符 CNN + 2 层 Highway + 线性投影到 512 |
| 每 token 层数 | 3 层（token 表示 + 2 层 LSTM） |

字符级 CNN 是 ELMo 处理 OOV 的关键。输入不是查词表，而是词的字符序列；2048 个字符 n-gram 过滤器做卷积，再经过两层 Highway 和线性投影，得到 512 维的 token 表示。因为完全基于字符，训练集里没见过的词也能得到表示。

这里要强调：ELMo 的预训练目标就是标准语言模型，不是 BERT 那种 Masked LM。序列里每个位置都有预测目标，不需要遮词；两个方向各自预测一侧，再通过共享 token 表示和 Softmax 耦合。这个选择让 ELMo 的训练信号很密，但也决定了它只能是两个单向模型的拼接。

预训练数据是 **1B Word Benchmark**，约 30M 句。训练 10 个 epoch 后，前向和后向的平均困惑度是 39.7；作为对比，前向 CNN-BIG-LSTM 是 30.0。论文说两个方向的困惑度大致相当，后向略低。注意困惑度不能直接横向比较：ELMo 的模型把隐藏维度减半，还多了后向任务，这个数字主要说明 biLM 训练正常，而不是“比 CNN-BIG-LSTM 更强”。

这里有一个时代背景：后来的 BERT 论文指出，1B Word Benchmark 是按句子打乱的语料，不是文档级语料。它能提供大量单句上下文，但学不到跨句、跨段的长距离结构。BERT 特意改用 BooksCorpus + Wikipedia 的文档级语料，就是针对这个限制。

## 04 | ELMo 表示：2L+1 个向量，任务学习权重

对每个 token `k`，biLM 给出：

- `h_{k,0}`：上下文无关的 token 表示（字符 CNN 输出）；
- `h_{k,1} ... h_{k,L}`：每一层前向和后向隐藏状态的拼接。

所以一个 token 一共有 `2L + 1` 个向量：1 个 token 表示，加上每层 2 个方向。`L = 2` 时就是 5 个。

ELMo 不直接用某一层，而是把所有层加权求和：

```text
ELMo_k = γ · Σ s_j · h_{k,j}
```

其中：

- `s_j` 是 softmax 归一化的层权重；
- `γ` 是任务特定的标量缩放；
- `s_j` 和 `γ` 都在下游任务训练时学习，biLM 本身冻结。

论文给了一个直观解释：不同层编码不同信息。低层更偏句法，高层更偏语义；不同任务需要的层不一样，所以让任务自己学权重，比人工选一层更稳。

在最简单的情况下，只取最顶层，就是 TagLM / CoVe 的做法。ELMo 的推广是：把所有层都摆出来，让任务模型自己决定每一层值多少。这个“全层混合”是 ELMo 最有辨识度的设计之一。

![ELMo 的表示与加权](images/fig02-elmo-representation.png)

*图 2：每个 token 的 token 表示和两层 biLSTM 输出，经 softmax 权重和 γ 缩放后合成 ELMo 向量，再拼到任务输入上。*

论文还加了两种正则：

- 对 ELMo 向量做 dropout；
- 有时对层权重做 L2 正则，把权重拉向“平均所有层”，避免任务过拟合到某一层。

论文还观察了学到的层权重（Figure 2）：在输入层，Coref 和 SQuAD 的任务模型强烈偏好第一层 biLSTM；输出层的权重则比较平均，略微偏向低层。不同任务的权重分布不一样，说明“哪一层最有用”确实取决于任务，不能用一个固定层代替。

## 05 | 下游用法：冻结 biLM，拼接 ELMo

ELMo 是 **feature-based** 方法，不是 fine-tuning。下游任务使用时，biLM 的参数完全冻结，只训练任务模型和 ELMo 的层权重。

最基本的用法是：把 ELMo 向量和原来的 token 表示拼起来，送进任务模型。

```text
输入 = [x_k ; ELMo_k]
```

对序列标注、问答这类任务，任务模型通常是一个 BiLSTM 或注意力网络；ELMo 加在输入层，相当于给每个 token 多了一份“预训练好的上下文特征”。

论文还发现，某些任务把 ELMo 加到**输出层**也有效：把任务 BiLSTM 的输出 `h_k` 换成 `h_k` 与 `ELMo_k` 的拼接，再接注意力或分类层。这样任务模型不仅能在输入时看到 ELMo，还能在高层直接访问 biLM 的内部表示。

放置位置对效果有影响。论文在开发集上比较了三种方式：

| 任务 | 只加输入 | 输入 + 输出 |
|---|---|---|
| SQuAD | 85.1 | 85.6 |
| SNLI | 88.9 | 89.5 |
| SRL | 84.7 | 84.3 |

只加输出的结果分别是 SQuAD 84.8、SNLI 88.7、SRL 80.9。可以看到：

- SQuAD 和 SNLI 在输入、输出都加 ELMo 最好；
- SRL 只在输入加最好，加到输出反而下降。

论文的解释是：SQuAD 和 SNLI 在 BiLSTM 之后还有注意力层，把 ELMo 放到输出，注意力可以直接对准 biLM 的内部表示；SRL 的结构不同，额外加在输出没有同样收益。这个细节说明 ELMo 不是“插上就涨”的万能模块，放在哪里要结合任务架构。

## 06 | 实验：六项任务全部 SOTA

论文在六个差异很大的任务上评测：问答、文本蕴含、语义角色标注、指代消解、命名实体识别、情感分类。指标不统一：SQuAD / SRL / NER 用 F1，SNLI / SST-5 用准确率，Coref 用平均 F1。

| 任务 | 基线 → ELMo | 提升（相对误差） |
|---|---|---|
| SQuAD | 81.1 → 85.8 | +4.7（24.9%） |
| SNLI | 88.0 → 88.7 | +0.7（5.8%） |
| SRL | 81.4 → 84.6 | +3.2（17.2%） |
| Coref | 67.2 → 70.4 | +3.2（9.8%） |
| NER | 90.15 → 92.22 | +2.06（21%） |
| SST-5 | 51.4 → 54.7 | +3.3（6.8%） |

对比此前最好结果，六项分别是：SQuAD 84.4、SNLI 88.6、SRL 81.7、Coref 67.2、NER 91.93、SST-5 53.7。ELMo 全部超过。

几个任务的细节：

**SQuAD。** 基线是 BiDAF + self-attention，测试 F1 81.1。加 ELMo 后 85.8，相对误差降低 24.9%，把单模型 SOTA 又提高 1.4%。11 个模型的 ensemble 达到 87.4。作为对照，加 CoVe 只提升 1.8%，ELMo 提升 4.7%，说明“深层 + 全层”比“翻译编码器的上下文”更有效。

**SNLI。** 基线是 ESIM，准确率 88.0。ELMo 平均提升 0.7%，五个随机种子的结果 88.7 ± 0.17；五模型 ensemble 89.3，超过此前最好的 ensemble 88.9。这个任务的提升最小，说明不是所有任务都能从 ELMo 拿到同样大的收益。

**SRL。** 复现 He et al. (2017) 的 8 层 BiLSTM；单模型 F1 从 81.4 到 84.6，比此前最好的 ensemble 还高 1.2%。论文特别指出，和 Peters et al. (2017) 的关键差别是：这里让任务学习所有层的加权平均，而不是只用最顶层。

**Coref。** 基线是 Lee et al. (2017) 的端到端 span 模型；平均 F1 从 67.2 到 70.4，比此前最好的 ensemble 高 1.6%。

**NER。** CoNLL 2003，基线是词向量 + 字符 CNN + 两层 BiLSTM + CRF；F1 从 90.15 到 92.22，五次运行平均。

**SST-5。** 基线是 BCN；把 CoVe 换成 ELMo，准确率从 51.4 到 54.7，比此前 SOTA 高 1.0 个百分点。

![六项任务的绝对提升](images/fig03-six-tasks.png)

*图 3：六项任务相对各自强基线的绝对提升；括号内是相对误差降低。*

这些数字的共同背景是：ELMo 是 feature-based，没有微调 biLM；六项任务都用了各自的任务架构；SQuAD 的 87.4 是 ensemble，单模型是 85.8；SNLI 的 +0.7 是五个种子的平均。引用时要把这些条件带上。

## 07 | 分析：层权重、放置位置与语言学信息

论文的分析部分回答了四个问题：全层混合有没有用、ELMo 放在哪里、每一层学到了什么、数据效率如何。

### 全层混合

在开发集上比较“只用最后一层”“全层平均”“全层学习权重”：

| 任务 | 基线 | 全层加权（λ=0.001） |
|---|---|---|
| SQuAD | 80.8 | 85.2 |
| SNLI | 88.1 | 89.5 |
| SRL | 81.6 | 84.8 |

只用最后一层时，SQuAD / SNLI / SRL 分别是 84.7 / 89.1 / 84.1；全层平均（λ=1）是 85.0 / 89.3 / 84.6；学习权重（λ=0.001）再涨到 85.2 / 89.5 / 84.8。

也就是说：

- 只用最后一层，已经比基线高很多；
- 把各层平均，还能再涨 0.3 左右；
- 让任务学权重，再涨 0.2 左右。

论文说，λ 通常取小一点更好，让权重有更大的自由度；NER 这种小数据集对 λ 不敏感。这个消融说明“全层”不是装饰：每一层都携带了最后一层没有的信息。

### 放在哪里

上一节的表已经说明：SQuAD / SNLI 适合输入 + 输出，SRL 适合只加输入。论文的解释是任务架构差异，尤其是 BiLSTM 之后有没有注意力层。这个结论没有“通用最优解”，需要按任务试。

### 每一层学到了什么

论文用两个 intrinsic 任务探测 biLM 的层：

- **词义消歧（WSD）**：用 1-nearest-neighbor 在 ELMo 空间里找最近邻，看能不能区分词义；
- **词性标注（POS）**：用线性分类器直接从 ELMo 表示预测词性。

结果正好相反：

| 任务 | 第一层 | 第二层 |
|---|---|---|
| WSD F1（biLM） | 67.4 | 69.0 |
| POS Acc（biLM） | 97.3 | 96.8 |

WSD 第二层更好，POS 第一层更好。作为对照，CoVe 也是同样的方向但整体更低：WSD 59.4 / 64.7，POS 93.3 / 92.8。论文的结论是：**低层更偏句法，高层更偏语义**；同时暴露所有层，任务才能选到适合自己的信号。

![层间分工](images/fig04-layer-probing.png)

*图 4：WSD 在第二层更好，POS 在第一层更好；biLM 两层都优于 CoVe。*

论文还给了 `play` 的最近邻例子：GloVe 的邻居集中在体育义（playing、game、players），而 biLM 能根据上下文把“戏剧演出”的 `play` 和“体育比赛”的 `play` 分开。这说明 ELMo 的上下文表示确实在区分词义，而不只是记住词型。

### 数据效率

ELMo 在小数据上收益更大。论文的 Figure 1 显示：训练数据越少，ELMo 相对基线的提升越大；SRL 用 1% 的训练数据，就能达到基线用 10% 数据的效果。

另一个数字更直观：SRL 不加 ELMo 时，要 486 个 epoch 才达到最高开发集 F1；加 ELMo 后，第 10 个 epoch 就超过基线的最高值，达到同样效果所需的参数更新减少了 98%。

### 微调 biLM 与 γ

论文主结果冻结 biLM，但附录也试了在任务训练集上微调 biLM 一个 epoch，然后再冻结。这样能显著降低困惑度（例如 SNLI 从 72.1 降到 16.8），SNLI 最好的单模型从 88.9 提到 89.5；情感分类则基本不变。这说明 biLM 可以做一些领域适配，但不是 ELMo 的主要卖点。

另一个实践细节是 `γ` 不能省。附录说，如果没有 `γ`，只用最后一层的配置在 SNLI 上会明显低于基线，在 SRL 上甚至训练失败。原因是 biLM 各层激活的分布和任务表示差异很大，需要一个任务特定的缩放来对齐。

## 08 | 边界：ELMo 没有解决什么

ELMo 很强，但它的边界也很清楚。

**第一，它是 feature-based，不是 fine-tuning。** biLM 冻结，任务模型仍然是任务特定的；ELMo 只是额外特征。下游架构要怎么拼、拼在哪一层，需要人工设计。BERT 后来把所有参数一起微调，减少了这部分工程。

**第二，“双向”是浅层拼接。** 前向和后向是两个独立的 LSTM，只在输入和输出层共享；每一层内部仍然是单向的。BERT 用 Masked LM 让单个编码器在每一层都同时看左右，这是两者最根本的区别。

**第三，架构是 LSTM，不是 Transformer。** 2 层 biLSTM、4096 隐藏单元，没有自注意力。它在 2018 年初很强，但扩展性和并行效率不如 Transformer。

**第四，预训练语料是句子级打乱的。** 1B Word Benchmark 约 30M 句，但不是文档级连续文本；跨句、跨段的长距离结构学不到。BERT 特意改用文档级语料，并把这个点写进了论文。

**第五，表示是冻结的。** 主结果不更新 biLM；虽然后缀实验说明微调一个 epoch 有收益，但 ELMo 的主要用法仍是“冻结 + 任务权重”。这意味着 biLM 的领域偏差会原样传给下游。

**第六，任务范围有限。** 六项任务都是理解型任务：问答、蕴含、SRL、指代、NER、情感。ELMo 不解决生成，也不处理长文档；它的目标是词级/句级表示。

**第七，评测有时代局限。** 六项任务都是 2018 年的基准，ELMo 的 SOTA 很快被 BERT 等模型超过；引用“SOTA”时要带上时间。

**第八，工程成本。** 每个 token 要保留 `2L+1` 个向量，显存和计算都比单一词向量高；虽然 biLM 冻结，但前向计算仍要跑。ELMo 的收益很大一部分来自“多了一层表示”，这部分成本不能忽略。

## 09 | 影响：ELMo 留下了什么

ELMo 的影响可以分成三层。

**第一层，概念。** 它把“词向量”从查表变成了句子的函数。上下文相关表示、OOV 的字符级处理、全层融合，这三件事后来成了预训练模型的默认配置。

**第二层，范式。** ELMo 和 ULMFiT、GPT-1 一起，证明了“大规模无标注预训练 + 下游迁移”的可行性。ELMo 走的是 feature-based 路线，GPT 走的是 fine-tuning 路线；BERT 后来把 fine-tuning 推到主流，但 ELMo 是这条路上最重要的前驱之一。

**第三层，分析。** ELMo 的 WSD / POS 探测，以及“低层句法、高层语义”的结论，开启了对预训练模型内部表示的系统分析。后来的 BERTology、probing 研究，都能看到这条线的影子。

ELMo 的“全层加权”后来以不同形式出现在很多模型里：有的模型学习层间标量混合，有的模型直接拼接多层；核心思想是一样的——不要假设最后一层就是最好的表示。

BERT 论文对 ELMo 的评价很直接：ELMo 是“两个独立单向语言模型的浅层拼接”，不是深度双向。这个批评是对的，但它也承认 ELMo 证明了双向预训练表示的价值。BERT 的 Masked LM 可以看作是对 ELMo 的“双向性”问题的回应：既然浅层拼接不够，那就用一个编码器、每一层都看左右。

从今天的视角看，ELMo 在主要 benchmark 上已经被 BERT 及后续模型超越；但在 2018 年初，它让“上下文词向量”在大规模任务上稳定地赢过静态词向量。这个转向比具体分数更重要。

## 10 | 结论：ELMo 真正贡献了什么

如果只记三句话：

1. **词向量不再是一个词一个向量**：它是整个句子的函数，同一个词在不同上下文里有不同表示。
2. **所有层都有用**：低层偏句法、高层偏语义；让任务学习层权重，比人工选一层更稳。
3. **冻结 biLM + 任务适配**：ELMo 证明了预训练语言模型的内部状态可以直接迁移，六项任务全部 SOTA。

用一句话收束：

**ELMo 不是“更好的 word2vec”，而是“预训练语言模型 + 上下文表示 + 全层融合”的组合证明。它把 NLP 从静态词向量推向上下文表示，也为 BERT 的深度双向预训练铺了路。**

## 参考文献

1. Peters, M. E., et al. Deep contextualized word representations. NAACL 2018. arXiv:1802.05365.
2. Peters, M. E., et al. Semi-supervised sequence tagging with bidirectional language models. ACL 2017.
3. McCann, B., et al. Learned in Translation: Contextualized Word Vectors. NIPS 2017. arXiv:1708.00107.
4. Melamud, O., et al. context2vec: Learning Generic Context Embedding with Bidirectional LSTM. CoNLL 2016.
5. Mikolov, T., et al. Distributed Representations of Words and Phrases and their Compositionality. NIPS 2013.
6. Pennington, J., et al. GloVe: Global Vectors for Word Representation. EMNLP 2014.
7. Chelba, C., et al. One Billion Word Benchmark for Measuring Progress in Statistical Language Modeling. INTERSPEECH 2014. arXiv:1312.3005.
8. Józefowicz, R., et al. Exploring the Limits of Language Modeling. 2016. arXiv:1602.02410.
9. Kim, Y., et al. Character-Aware Neural Language Models. AAAI 2016. arXiv:1508.06615.
10. He, L., et al. Deep Semantic Role Labeling: What Works and What's Next. ACL 2017.
11. Lee, K., et al. End-to-end Neural Coreference Resolution. EMNLP 2017. arXiv:1707.07045.
12. Chen, Q., et al. Enhanced LSTM for Natural Language Inference. ACL 2017. arXiv:1609.06038.
13. Clark, C., & Gardner, M. Simple and Effective Multi-Paragraph Reading Comprehension. 2017. arXiv:1710.10723.
14. Seo, M., et al. Bidirectional Attention Flow for Machine Comprehension. ICLR 2017. arXiv:1611.01603.
15. Rajpurkar, P., et al. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
16. Bowman, S. R., et al. A Large Annotated Corpus for Learning Natural Language Inference. EMNLP 2015. arXiv:1508.05326.
17. Tjong Kim Sang, E. F., & De Meulder, F. Introduction to the CoNLL-2003 Shared Task: Language-Independent Named Entity Recognition. CoNLL 2003.
18. Socher, R., et al. Recursive Deep Models for Semantic Compositionality Over a Sentiment Treebank. EMNLP 2013.
19. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
20. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
21. Howard, J., & Ruder, S. Universal Language Model Fine-tuning for Text Classification. ACL 2018. arXiv:1801.06146.
