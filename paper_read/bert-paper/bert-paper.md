# BERT 论文精读：双向 Transformer 如何重写 NLP 预训练

> 逐节拆解 2018 年 Google 论文 BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding
>
> 适合读者：知道 Transformer、用过预训练模型，但想弄清 BERT 到底“预训练了什么”的人

2018 年，NLP 的预训练竞赛已经开跑。ELMo 用两个单向 LSTM 分别从左到右、从右到左编码，再把两个方向的表示拼起来；OpenAI GPT 用 decoder-only Transformer 做从左到右的语言模型，再把整套参数微调到下游任务。两者都证明了“预训练 + 微调”有效，但都留下一个结构性限制：每个 token 的表示，要么只看左边，要么只是两个单向模型的浅层拼接。

BERT 的切入点很直接：能不能让每一层都同时看到左右上下文，并且仍然稳定训练？

答案是把“预测下一个词”换成“完形填空”：随机遮住 15% 的 token，让模型根据左右两侧的上下文还原它们。这个目标叫 Masked LM。再加一个判断两句是否相邻的 Next Sentence Prediction，BERT 在 11 项 NLP 任务上刷新 SOTA：GLUE 官方榜 80.5（+7.7），MultiNLI 86.7%（+4.6），SQuAD v1.1 F1 93.2（ensemble，+1.5），SQuAD v2.0 F1 83.1（+5.1）。

这篇精读按论文结构走一遍：问题、框架、模型、两个预训练任务、数据与算力、微调、实验、消融、边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding |
| 作者 | Jacob Devlin, Ming-Wei Chang, Kenton Lee, Kristina Toutanova |
| 机构 | Google AI Language |
| 发表 | NAACL 2019；arXiv 2018-10-11，v2 2019-05-24 |
| 模型 | 多层双向 Transformer 编码器；BASE 与 LARGE 两个尺寸 |
| 规模 | BERT_BASE 110M；BERT_LARGE 340M |
| 数据 | BooksCorpus 800M 词 + English Wikipedia 2,500M 词 |
| 任务 | GLUE 八项、SQuAD v1.1、SQuAD v2.0、SWAG |

论文的一句话结论是：

**把单向语言模型换成 Masked LM + Next Sentence Prediction，就能预训练一个深度双向 Transformer；它用一个统一架构加一个输出层，在 11 项句级和词级任务上刷新 SOTA。**

三个关键数字：

- 11 项 NLP 任务超过此前最好；
- GLUE 官方榜 80.5，对比 OpenAI GPT 的 72.8，绝对提升 7.7；
- MultiNLI 86.7，对比 GPT 的 82.1，绝对提升 4.6。

## 01 | 问题：单向预训练的天花板

在 BERT 之前，把预训练表示用到下游任务，主要有两条路线。

第一条是 **feature-based**，代表是 ELMo。预训练模型本身不动，把它的上下文表示当作额外特征，喂给一个为任务定制的架构。ELMo 用两个独立的单向 LSTM：一个从左到右，一个从右到左；每个 token 的表示，是两个方向输出的拼接。

第二条是 **fine-tuning**，代表是 OpenAI GPT。预训练一个从左到右的 Transformer 语言模型，然后在下游任务上微调全部参数；任务特定参数很少，通常只加一个输出层。

两条路线共享同一个预训练目标：单向语言模型。论文认为，这个限制会同时伤害两类任务：

- 对句级任务，比如自然语言推理、句子相似度，判断两个句子之间的关系需要同时看两边；
- 对 token 级任务，比如问答、命名实体识别，答案往往依赖目标 token 左右两侧的上下文。

GPT 的注意力是受约束的：每个 token 只能 attend 到左侧。ELMo 虽然有两个方向，但只是两个独立单向模型的拼接，不是每一层都双向。论文的原话是，这种“浅层拼接”不如“深度双向”。

BERT 的选择是：

- 用 Masked LM 预训练，让每个位置都能利用左右上下文；
- 用 Next Sentence Prediction 预训练句对关系；
- 下游任务不改造模型，只加一个输出层，全部参数一起微调。

论文据此提出三点贡献：第一，证明双向预训练对语言表示很重要；第二，预训练表示可以减少大量任务特定架构的设计；第三，在 11 项 NLP 任务上刷新 SOTA，并开源代码和预训练模型。

需要说清楚的是，BERT 不是第一个做预训练的工作。ELMo、GPT、ULMFiT 都在它前面。BERT 的差别在于：把预训练目标从单向语言模型改成掩码语言模型，并且用同一个 Transformer 编码器覆盖句级和词级任务。

## 02 | 框架：预训练 + 微调，一个架构

BERT 的框架只有两步。

**第一步，预训练。** 在无标注文本上，同时训练两个自监督任务：Masked LM 和 Next Sentence Prediction。预训练阶段使用两个任务，但只有 Transformer 编码器会被下游复用。

**第二步，微调。** 用预训练参数初始化 BERT，再在具体任务的标注数据上端到端微调所有参数。每个下游任务有一个自己的微调副本，但它们都从同一个预训练 checkpoint 出发。

这套框架的关键词是 **unified architecture**：预训练和下游任务的架构几乎一样，差别只在输入拼接和最后的输出层。分类任务加一个线性层，问答任务加两个向量，序列标注加一个 token 级分类层；Transformer 主体不动。

这和 feature-based 路线形成对比。ELMo 把预训练表示当特征，下游仍要设计任务特定架构；GPT 虽然也是微调，但预训练是单向的。BERT 把“双向预训练”和“统一架构微调”放在了一起。

![三条预训练路线](images/fig01-three-architectures.png)

*图 1：BERT 是深度双向；GPT 是从左到右的单向 Transformer；ELMo 是两个单向 LSTM 的顶层拼接。*

论文 Figure 1 画了预训练和微调的对照：左边是未标注句子对进 BERT，输出 Masked LM 和 NSP 的预测；右边是问答任务，问题和段落拼成一条序列进同一个 BERT，输出 start/end span。除了输出层，两边是同一套架构。

## 03 | 模型与输入：L、H、A 与三种 embedding

先看整体结构：

![BERT 的整体结构](images/fig02-architecture.png)

*图 2：三种 embedding 相加后过 L 层双向 Transformer 编码器；[CLS] 的 C 接句级输出，各 token 的 T_i 接词级输出。*

BERT 的模型是一个多层双向 Transformer 编码器，结构基于 Vaswani et al. (2017)，实现来自 tensor2tensor。论文说它和原始 Transformer 几乎一样，因此没有重复展开架构细节。

记层数为 `L`，隐藏维度为 `H`，注意力头数为 `A`。FFN 的内层维度固定为 `4H`。论文报告了两个尺寸：

| 配置 | BERT_BASE | BERT_LARGE |
|---|---|---|
| 层数 L | 12 | 24 |
| 隐藏维度 H | 768 | 1024 |
| 注意力头 A | 12 | 16 |
| FFN 内层 | 3072 | 4096 |
| 参数量 | 110M | 340M |

BERT_BASE 的尺寸是刻意选的：和 OpenAI GPT 一样大，方便做受控比较。两者真正的差别不是参数量，而是注意力 mask：GPT 是受约束的自注意力，每个 token 只能看左侧；BERT 是双向自注意力。

输入表示由三部分逐元素相加：

- **Token Embeddings**：WordPiece 词表，30,000 个 token；
- **Segment Embeddings**：用 `E_A` 和 `E_B` 区分句子 A 和句子 B；
- **Position Embeddings**：每个位置一个可学习向量。

每条序列的第一个 token 固定是 `[CLS]`，它的最终隐藏向量记作 `C`，用于句级分类。句子对被打包成一条序列，句子之间和序列末尾都用 `[SEP]` 分隔。第 i 个输入 token 的最终隐藏向量记作 `T_i`，用于 token 级任务。

论文里的“sentence”不是严格的语言学句子，而是一段连续文本；“sequence”才是送进 BERT 的 token 序列，可以是单句，也可以是两句拼接。最大长度是 512 个 token。

![BERT 的输入表示](images/fig03-input-representation.png)

*图 3：token、segment、position 三种 embedding 相加；[CLS] 用于句级分类，[SEP] 分隔句子。*

这里有一个容易混淆的点：BERT 的“双向”不是 BiLSTM 那种双向循环，而是 Transformer 编码器里的全注意力。每个 token 在每一层都能看到序列里所有 token；训练时靠 mask 制造预测目标，而不是靠改变注意力方向。

## 04 | 预训练任务一：Masked LM

标准语言模型只能从左到右或从右到左训练。如果直接做双向条件，每个词都能在输入里看到自己，模型会直接抄答案，预测目标就变得没有意义。

BERT 的做法是 **Masked LM（MLM）**：随机选 15% 的 WordPiece token，遮住它们，让模型根据左右上下文预测原词。论文说这个目标受 Cloze 任务启发。

具体做法不是简单地把 15% 都替换成 `[MASK]`。训练数据生成器对选中的 token 做三种处理：

- 80% 替换成 `[MASK]`；
- 10% 替换成一个随机 token；
- 10% 保持原 token 不变。

然后，模型只在这些被选中的位置上计算交叉熵，预测它们对应的原词。用公式写：

```text
L_MLM = -Σ log P(x_i | x_left, x_right)
```

求和只遍历被遮住的位置集合。

为什么要 80/10/10？论文的解释是：如果预训练时全部用 `[MASK]`，而微调时 `[MASK]` 根本不会出现，就会产生预训练和微调的不匹配。加入随机词和原词，可以缓解这个问题。随机替换只占全部 token 的 1.5%（15% × 10%），论文认为这不足以伤害模型的语言理解能力。

这个设计的代价也很直接：

- 每个 batch 只有 15% 的 token 参与预测，所以同样的训练步数下，MLM 看到的监督信号比标准 LM 少；
- 论文附录 C.1 的消融显示，MLM 的收敛确实比从左到右的 LM 略慢，但绝对准确率几乎立刻就超过了后者。

还有一个没有被完全消除的张力：`[MASK]` 在微调阶段不会出现。80/10/10 只是缓解，不是根治。这个“预训练-微调不一致”后来一直是 BERT 类模型讨论的话题。

另外，MLM 不是去噪自编码器。它只预测被遮住的词，不要求重建整个输入；论文特别强调了这一点。

## 05 | 预训练任务二：Next Sentence Prediction

很多下游任务不是单句分类，而是判断两个句子之间的关系：问答需要知道问题和段落是否匹配，NLI 需要判断前提和假设的关系。这些关系无法靠单纯的词级语言模型直接学到。

BERT 加了第二个任务：**Next Sentence Prediction（NSP）**。构造训练样本时，选两个句子 A 和 B：

- 50% 的情况下，B 是 A 的真实下一句，标签是 `IsNext`；
- 50% 的情况下，B 是从语料里随机抽的句子，标签是 `NotNext`。

模型用 `[CLS]` 的最终向量 `C` 接一个二分类层，预测这两个句子是否相邻。

论文特别提醒：`[CLS]` 本身不是有意义的句子表示，因为它是在 NSP 任务里学出来的；它的价值要在微调之后才体现。

NSP 的效果在消融里能看到：去掉 NSP 后，QNLI 从 88.4 掉到 84.9，MNLI 从 84.4 掉到 83.9，SQuAD 从 88.5 掉到 87.9。论文据此认为 NSP 对 QA 和 NLI 都有帮助。

但要保留一个时间视角：NSP 的必要性在论文发表后受到了挑战。RoBERTa（Liu et al., 2019）去掉了 NSP，改用动态 mask、完整句子和更大的 batch，结果反而更好。这说明 NSP 在 BERT 的配方里有效，但不一定是双向预训练的必要条件。读 BERT 时，应该把 NSP 当作“论文验证过的设计”，而不是“不可替代的组件”。

![两个预训练任务](images/fig04-pretraining-tasks.png)

*图 4：Masked LM 随机遮住 15% 的 token；NSP 以 50/50 构造正负句对。*

## 06 | 预训练数据与算力：3.3B 词、128k token/batch

BERT 的预训练语料由两部分组成：

- BooksCorpus：800M 词，7,000 多本未出版的书；
- English Wikipedia：2,500M 词，只取正文段落，忽略列表、表格和标题。

合计约 3.3B 词。论文强调要用 **文档级** 语料，而不是像 1B Word Benchmark 那样按句子打乱。原因是 BERT 需要长段连续文本，才能学到长距离依赖和句间关系。

序列长度方面，90% 的预训练步数用 128 个 token，最后 10% 用 512 个 token。先短后长，是为了降低大部分训练的计算成本，同时让模型在最后阶段学到位置 embedding 的长序列行为。

核心训练配置如下：

| 项目 | 设置 |
|---|---|
| Batch | 256 条序列 × 512 token = 128k token |
| 训练步数 | 1,000,000 步（约 40 个 epoch） |
| 优化器 | Adam，学习率 1e-4 |
| 优化器参数 | β1=0.9，β2=0.999 |
| 正则 | L2 weight decay 0.01，dropout 0.1 |
| 学习率调度 | 前 10,000 步 warmup，之后线性衰减 |
| 激活函数 | GELU |
| 硬件 | BASE：4 台 Cloud TPU（16 芯片）；LARGE：16 台（64 芯片） |

两个尺寸的预训练各花了 4 天。这个数字放在 2018 年很夸张，放在今天不算大，但它说明了一件事：BERT 的收益不是靠一个巧妙的输出层，而是靠大规模预训练 + 双向目标。

## 07 | 微调：四种任务形态，一个编码器

微调阶段的原则是：把下游任务的输入拼成 BERT 能吃的序列，把输出接到 BERT 的表示上，然后端到端训练所有参数。

论文把下游任务归成四类，对应 Figure 4 的四种形态：

1. **句对分类**：`[CLS] A [SEP] B [SEP]`，用 `C` 接线性层，输出标签。代表任务：MNLI、QQP、QNLI、STS-B、MRPC、RTE。
2. **单句分类**：`[CLS] Sentence [SEP]`，同样用 `C` 接线性层。代表任务：SST-2、CoLA。
3. **抽取式问答**：`[CLS] Question [SEP] Paragraph [SEP]`，在每个 token 的 `T_i` 上预测答案 span 的起点和终点。代表任务：SQuAD v1.1、SQuAD v2.0。
4. **序列标注**：`[CLS] Tok 1 ... Tok N [SEP]`，每个 token 的 `T_i` 接一个分类层。代表任务：CoNLL-2003 NER。

![微调：四种任务形态](images/fig05-fine-tuning.png)

*图 5：句级任务用 [CLS] 的 C；词级任务用每个 token 的 T_i；任务差异只在输入和输出层。*

问答任务的输出层值得单独说。BERT 引入两个可学习向量：起点向量 `S` 和终点向量 `E`。第 i 个 token 作为答案起点的概率，是 `T_i` 与 `S` 的点积再对所有 token 做 softmax：

```text
P(start = i) = softmax(S · T_i)
```

从位置 i 到位置 j 的候选 span 得分是：

```text
score(i, j) = S · T_i + E · T_j
```

取 `j >= i` 的最高分 span 作为预测。训练目标是正确答案起点和终点的对数似然之和。

SQuAD v2.0 增加了“段落里没有答案”的情况。BERT 的处理很简洁：把“无答案”也当成一个 span，起点和终点都落在 `[CLS]` 上，得分记为 `s_null`，也就是 `S·C + E·C`；再和最好的非空 span 比较，超过阈值 `τ` 就判为无答案。`τ` 在开发集上选，用来最大化 F1。

微调的成本比预训练低得多。论文说，所有结果都可以在单台 Cloud TPU 上 1 小时内复现，或者在 GPU 上花几个小时；从同一个预训练模型出发即可。常见配置是 batch size 32、训练 3 个 epoch，学习率在 5e-5、4e-5、3e-5、2e-5 里按任务选。

论文还提到一个实践细节：BERT_LARGE 在小数据集上微调有时不稳定。他们的解决办法是在开发集上做随机重启：用同一个预训练 checkpoint，但重新打乱微调数据、重新初始化分类层，跑几次选最好的。

| 项目 | 设置 |
|---|---|
| Batch size | 32（多数任务） |
| Epochs | 3（SQuAD 2.0 用 2；SWAG 用 3） |
| 学习率 | 5e-5 / 4e-5 / 3e-5 / 2e-5 中选 |
| Dropout | 0.1 |
| 序列长度 | 512（多数任务） |

## 08 | 实验结果：GLUE、SQuAD、SWAG

BERT 在 11 项任务上评测：GLUE 的 8 项（MNLI、QQP、QNLI、SST-2、CoLA、STS-B、MRPC、RTE），加上 SQuAD v1.1、SQuAD v2.0、SWAG。论文没有报 WNLI，脚注里的说法是为了排除这个有问题的数据集。

先看 GLUE。下表是 BERT_LARGE 与此前最好结果的对比：

| 任务 | BERT_LARGE | 此前最好 |
|---|---|---|
| MNLI（m/mm） | 86.7 / 85.9 | 80.6 / 80.1 |
| QQP | 72.1 | 66.1 |
| QNLI | 92.7 | 82.3 |
| SST-2 | 94.9 | 93.2 |
| CoLA | 60.5 | 35.0 |
| STS-B | 86.5 | 81.0 |
| MRPC | 89.3 | 86.0 |
| RTE | 70.1 | 61.7 |

论文 Table 1 的平均分是：BERT_BASE 79.6，BERT_LARGE 82.1，OpenAI GPT 75.1。相对 GPT，BASE 和 LARGE 分别提升 4.5 和 7.0 个点。GLUE 官方榜上，BERT_LARGE 是 80.5，GPT 是 72.8，绝对提升 7.7。

这里有两个“平均分”口径，读论文时容易混：

- Table 1 的 Average 是论文对表内各列做的平均，BERT_LARGE 为 82.1；
- 官方 GLUE 分数是 80.5，计算方式略有不同。

论文自己也加了脚注，说明 Table 1 的 Average 和官方 GLUE 分数有差异。两个数字不矛盾，但不能混着引用。

MultiNLI 是提升最显眼的任务之一：BERT_LARGE 86.7，对比 OpenAI GPT 的 82.1，绝对提升 4.6。论文认为这来自双向上下文和 NSP 的共同作用。

再看 SQuAD v1.1。BERT_LARGE 单模型在测试集上 EM 85.1、F1 91.8；7 个模型 ensemble 后 EM 87.4、F1 93.2。

| 系统 | Dev EM / F1 | Test EM / F1 |
|---|---|---|
| BERT_LARGE 单模型 | 84.1 / 90.9 | 85.1 / 91.8 |
| BERT_LARGE ensemble | 85.8 / 91.8 | 87.4 / 93.2 |
| 人类 | - | 82.3 / 91.2 |
| 榜首 ensemble | - | 86.0 / 91.7 |

ensemble 比榜首高 1.5 F1；单模型比此前最好的单模型高 1.3 F1。论文还做了一个数据消融：不用 TriviaQA 做额外微调，只损失 0.1 到 0.4 F1，仍然明显超过此前的系统。

SQuAD v2.0 的结果：

| 系统 | Dev EM / F1 | Test EM / F1 |
|---|---|---|
| BERT_LARGE 单模型 | 78.7 / 81.9 | 80.0 / 83.1 |
| 人类 | - | 86.9 / 89.5 |
| 此前最好 | - | 74.8 / 78.0 |

测试集 F1 83.1，比此前最好高 5.1。注意它仍然低于人类的 89.5；“超过人类”的说法只适用于 SQuAD v1.1 的 F1（93.2 对 91.2），不适用于 v2.0。

SWAG 上，BERT_LARGE 测试准确率 86.3，OpenAI GPT 78.0，作者自己的 ESIM+ELMo 基线 59.2。相对基线提升 27.1 个点，相对 GPT 提升 8.3 个点。

这些数字的共同背景是：BERT 是单任务微调，没有做多任务联合训练；SQuAD 的 93.2 是 ensemble，单模型是 91.8；GLUE 的部分小数据集（RTE 2,500 条、MRPC 3,500 条）方差很大，BERT_LARGE 还需要随机重启。引用结果时要把这些条件带上。

## 09 | 消融：每个设计值多少

论文做了五组消融：预训练任务、模型尺寸、feature-based 用法、预训练步数、mask 策略。

### 预训练任务

用同样的数据、微调方案和超参数，比较四个版本：

| 设置 | MNLI-m | SQuAD F1 |
|---|---|---|
| BERT_BASE | 84.4 | 88.5 |
| 去掉 NSP | 83.9 | 87.9 |
| LTR & 去掉 NSP | 82.1 | 77.8 |
| LTR & 去掉 NSP + BiLSTM | 82.1 | 84.9 |

结论很直接：

- 去掉 NSP，QNLI 掉 3.5，MNLI 掉 0.5，SQuAD 掉 0.6；
- 把 MLM 换成从左到右的 LM（LTR），所有任务都变差，MRPC 从 86.7 掉到 77.5，SQuAD 从 88.5 掉到 77.8；
- 在 LTR 上再加一个随机初始化的 BiLSTM，SQuAD 能回到 84.9，但 GLUE 没有变好，MRPC 只有 75.7。

论文的解释是：BiLSTM 只能补一点表层双向信息，补不回每一层的深度双向表示。他们也提到，可以像 ELMo 那样训练独立的 LTR 和 RTL 模型再拼接，但成本翻倍，对 QA 不直观，而且严格弱于深度双向。

### 模型尺寸

| 配置（L/H/A） | MNLI-m | SST-2 |
|---|---|---|
| 3 / 768 / 12 | 77.9 | 88.4 |
| 6 / 768 / 3 | 80.6 | 90.7 |
| 6 / 768 / 12 | 81.9 | 91.3 |
| 12 / 768 / 12 | 84.4 | 92.9 |
| 12 / 1024 / 16 | 85.7 | 93.3 |
| 24 / 1024 / 16 | 86.6 | 93.7 |

模型越大，表里的三个 GLUE 指标都单调上升，包括只有 3,600 条训练样本的 MRPC。论文认为，这是第一份有说服力的证据：只要预训练足够充分，把模型 scaling 到很大，也能显著改善小数据任务。这个结论后来被 GPT-3 和更广泛的 scaling law 研究继续放大。

### Feature-based 用法

BERT 不只能微调，也可以像 ELMo 一样抽特征。论文在 CoNLL-2003 NER 上比较：

| 方法 | Dev F1 |
|---|---|
| 微调 BERT_LARGE | 96.4 |
| 取 embedding | 91.0 |
| 取最后一层 | 94.9 |
| 拼接最后四层 | 96.1 |

拼接最后四层只比全模型微调低 0.3 F1。这说明 BERT 的表示本身就有很强的迁移能力，不一定非要微调全部参数。对算力有限、或者需要预计算特征的场景，这是一条可用的路。

### 预训练步数与 mask 策略

预训练从 500k 步加到 1M 步，BERT_BASE 在 MNLI 上还能再涨约 1.0 个点。MLM 比 LTR 收敛慢，但几乎立刻在准确率上超过 LTR。

mask 策略的消融显示，微调对 80/10/10、100% MASK、100% 随机词这些策略相当鲁棒；但 feature-based NER 对策略更敏感：全用 `[MASK]` 会掉到 94.0，全用随机词会掉到 94.6，80/10/10 是 94.9。

### 与 GPT、ELMo 的对照

论文附录 A.4 把 BERT 和 GPT 的差异列得很清楚：

- 数据：GPT 只用 BooksCorpus 800M 词；BERT 加了 Wikipedia，共 3.3B 词；
- 特殊 token：GPT 的 `[SEP]`、`[CLS]` 只在微调时引入；BERT 在预训练时就学习它们和句子 A/B embedding；
- batch：GPT 是 1M 步、每批 32,000 词；BERT 是 1M 步、每批 128,000 词；
- 学习率：GPT 所有微调任务都用 5e-5；BERT 按任务选；
- 注意力：GPT 从左到右；BERT 双向。

论文承认，这些差异是刻意让 BERT 尽量接近 GPT，以便做对照；但它也把主要收益归因于两个预训练任务和双向性，而不是这些训练细节的差异。

## 10 | 边界：论文没有解决什么

BERT 很强，但它的边界同样清楚。

**第一，`[MASK]` 的预训练-微调不一致。** 预训练时有 80% 的被选 token 变成 `[MASK]`，微调时却没有 `[MASK]`。80/10/10 缓解了这个问题，但没有消除。后来的 ELECTRA 用“替换 token 检测”绕开了这个矛盾，是沿着这条线继续做的。

**第二，NSP 不是必需的。** 论文里 NSP 有效，但 RoBERTa 去掉 NSP、改用动态 mask 和更多数据后效果更好。这说明 BERT 的配方不是唯一解，NSP 的收益可能和具体训练设置绑定。

**第三，512 token 的硬限制。** 超过 512 的文档要截断或切分；问答、摘要、长文理解都受这个限制。后来的 Longformer、BigBird、稀疏注意力都在解这个问题。

**第四，预训练成本高。** BASE 要 16 个 TPU 芯片跑 4 天，LARGE 要 64 个芯片跑 4 天；3.3B 词的语料也不是个人能轻易复现的。论文开源了模型，但没有降低预训练本身的门槛。

**第五，只覆盖英文。** 词表是英文 WordPiece，预训练语料是英文 BooksCorpus 和 Wikipedia。多语言版本是后来的 mBERT 和 XLM 系列做的事。

**第六，它是编码器，不是生成器。** BERT 擅长分类、抽取、序列标注，不擅长自由生成。GPT 系列的 decoder-only 路线后来在生成任务上成为主流，BERT 则留在理解、检索和表示学习场景。

**第七，评测本身有时代局限。** GLUE 的很多任务今天已经接近饱和；小数据集上的几个点提升，不能直接等同于“语言理解能力”提升了多少。论文用随机重启来稳定 BERT_LARGE 的小数据结果，这本身就是一个方差信号。

## 11 | 影响：BERT 留下了什么

BERT 的影响可以分成三层。

**第一层，范式。** 它把“预训练 + 微调”变成了 NLP 的默认做法。2019 到 2021 年，大量 NLP 任务的标准起点都是“加载一个 BERT checkpoint，再加一个任务头”。这套流程后来被 RoBERTa、ALBERT、DistilBERT、ELECTRA、DeBERTa、SpanBERT 等模型继承和改写。

**第二层，表示。** BERT 的 token 表示和 `[CLS]` 向量，成了句子嵌入、检索、聚类、去重等工作的起点。Sentence-BERT 用孪生 BERT 做句向量；DPR、ColBERT 用 BERT 做稠密检索；很多中文任务直接用 `bert-base-chinese`。这些应用不一定再微调 BERT 的全部参数，但都建立在它的预训练表示上。

**第三层，分析。** 围绕 BERT 出现了“BERTology”：probing 每一层学到了什么、注意力头在做什么、句法信息在哪一层出现。这些研究没有改变 BERT 的用法，但改变了我们理解预训练模型的方式。

也要看到路线的分叉。BERT 之后，NLP 的主流逐渐分成两条：

- **理解/表示路线**：BERT、RoBERTa、DeBERTa、Sentence-BERT、DPR、ColBERT；今天仍在分类、NER、检索、rerank、端侧部署里大量使用；
- **生成路线**：GPT-2、GPT-3、InstructGPT/ChatGPT，以及后来的大语言模型；decoder-only、生成式预训练、指令微调和 RLHF 成为主线。

两条路线不是简单的替代关系。BERT 证明了“双向上下文 + 大规模预训练”的价值，GPT 系列证明了“生成式预训练 + scaling”的价值；今天的 LLM 在生成路线上走得更远，但检索、分类、嵌入这些“理解型”工作，仍然大量依赖 BERT 式编码器。

## 12 | 结论：BERT 真正贡献了什么

如果只记三句话：

1. **预训练目标变了**：从“预测下一个词”变成“遮住 15% 再还原”，让每一层都能利用左右上下文。
2. **架构统一了**：句级任务用 `[CLS]`，词级任务用 `T_i`，下游只加一个输出层，主体不动。
3. **规模验证了**：11 项任务 SOTA，GLUE 80.5，SQuAD v1.1 F1 93.2；双向预训练 + 更大模型 + 更多数据，确实能迁移到小数据任务。

用一句话收束：

**BERT 不是“更大的 Transformer”，而是“双向预训练目标 + 统一微调架构”的组合证明。它把 NLP 从“为每个任务设计架构”推向“一个预训练编码器 + 轻量输出层”，也让“预训练 + 微调”成为此后几年 NLP 的标准起点。**

## 参考文献

1. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Peters, M. E., et al. Deep Contextualized Word Representations. NAACL 2018. arXiv:1802.05365.
4. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
5. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
6. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
7. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. 2019. arXiv:1907.11692.
8. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
9. Sanh, V., et al. DistilBERT, a distilled version of BERT: smaller, faster, cheaper and lighter. 2019. arXiv:1910.01108.
10. Clark, K., et al. ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators. ICLR 2020. arXiv:2003.10555.
11. He, P., et al. DeBERTa: Decoding-enhanced BERT with Disentangled Attention. ICLR 2021. arXiv:2006.03654.
12. Joshi, M., et al. SpanBERT: Improving Pre-training by Representing and Predicting Spans. TACL 2020. arXiv:1907.10529.
13. Reimers, N., & Gurevych, I. Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks. EMNLP 2019. arXiv:1908.10084.
14. Karpukhin, V., et al. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP 2020. arXiv:2004.04906.
15. Khattab, O., & Zaharia, M. ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT. SIGIR 2020. arXiv:2004.12832.
16. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
17. Rajpurkar, P., et al. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
18. Rajpurkar, P., et al. Know What You Don't Know: Unanswerable Questions for SQuAD. ACL 2018. arXiv:1806.03822.
19. Zellers, R., et al. SWAG: A Large-Scale Adversarial Dataset for Grounded Commonsense Inference. EMNLP 2018. arXiv:1808.05326.
20. Tenney, I., et al. BERT Rediscovers the Classical NLP Pipeline. ACL 2019. arXiv:1905.05950.
