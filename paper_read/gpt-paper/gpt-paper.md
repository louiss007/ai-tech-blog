# GPT-1 论文精读：预训练 + 微调，如何改写 NLP 迁移范式

> 逐节拆解 2018 年 OpenAI 论文 Improving Language Understanding by Generative Pre-Training
>
> 适合读者：用过 GPT 系列，但想弄清“预训练 + 微调”最初怎么做的人

2018 年，OpenAI 的 4 位作者发表了一篇 12 页的预印本。它没有提出新架构——用的还是 Transformer；也没有提出新任务——测的是 GLUE、SNLI、RACE 这些老 benchmark。

它提出的是一套训练范式：先在大量无标注文本上做生成式预训练，再在具体任务上做判别式微调。

结果：12 个任务里 9 个 SOTA；Story Cloze +8.9，RACE +5.7，MultiNLI +1.5。

这篇论文后来被称为 GPT-1。它没有 GPT-2 的零样本、GPT-3 的 in-context learning 那么出圈，但“预训练 + 微调”这套范式，以及任务输入变换、辅助 LM 目标，都是从这篇开始的。

这篇精读按论文结构走一遍：问题、框架、架构、输入变换、实验、分析、边界。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Improving Language Understanding by Generative Pre-Training |
| 作者 | Alec Radford, Karthik Narasimhan, Tim Salimans, Ilya Sutskever |
| 机构 | OpenAI |
| 发表 | 2018 年预印本（常称 GPT-1） |
| 模型 | 12 层 decoder-only Transformer，768 维，12 头，3072 FFN |
| 数据 | BooksCorpus（7,000+ 本书）；12 个 NLU 数据集 |
| 任务 | NLI、QA、语义相似度、分类 |

论文的一句话结论是：

**在 BooksCorpus 上做生成式 LM 预训练，再用任务感知的输入变换做判别式微调；12 个任务里 9 个 SOTA，证明“预训练 + 微调”可以作为通用 NLP 范式。**

三个关键数字：

- 12 个数据集里 9 个超过此前最好；
- Story Cloze +8.9，RACE +5.7，MultiNLI +1.5；
- 去掉预训练，平均分从 74.7 掉到 59.9，少 14.8 分。

## 01 | 问题：标注数据少，词向量不够

NLP 的经典困境是：无标注文本很多，标注数据很少。

词向量（word2vec、GloVe）解决了一部分问题，但它只迁移词级信息；句子级、篇章级的语义，还是要靠下游任务自己学。

论文把“从无标注文本里学更多”拆成两个问题：

- 用什么预训练目标，学到的表示才适合迁移？
- 学到表示后，怎么把它迁移到具体任务？

此前的工作试过语言建模、机器翻译、篇章连贯性等目标，也试过给每个任务改模型结构、加辅助损失。问题是：没有共识，且任务定制成本高。

GPT-1 的选择是：只做两件事——生成式预训练 + 判别式微调；模型结构尽量不改。

严格说，GPT-1 不是第一个做“预训练 + 微调”的工作。Dai & Le (2015) 和 ULMFiT 都用 LSTM 做过类似的两阶段训练。GPT-1 的差别在于三点：用 Transformer 替代 LSTM，用更大的 BooksCorpus，以及用任务感知的输入变换把多种任务塞进同一个模型。换句话说，它的贡献不是发明了范式，而是把范式做成了可扩展的通用方案。

为什么用 Transformer？论文的理由是长距离依赖和“更结构化的记忆”，比 LSTM 更适合迁移。

## 02 | 框架：生成式预训练 + 判别式微调

第一阶段是无监督预训练。给定 token 序列，最大化标准语言模型目标：

```text
L1(U) = Σ log P(u_i | u_<i; Θ)
```

模型是一个多层 Transformer decoder。输入先过 token embedding 和位置 embedding，再经过若干 Transformer block，最后用 token embedding 的转置做 softmax，预测下一个 token。

注意，预训练用的是标准的 next-token prediction，没有 mask 以外的特殊目标；这也是它和 BERT 掩码 LM 的根本区别。

第二阶段是监督微调。给定标注数据 (x, y)，把输入喂给预训练模型，取最后一个 Transformer block 的激活 h，接一个线性层预测 y：

```text
P(y | x) = softmax(h · W_y)
L2(C) = Σ log P(y | x)
```

论文还加了一个辅助语言模型目标：

```text
L3(C) = L2(C) + λ · L1(C)
```

λ 设为 0.5。论文说它有两个好处：改善泛化、加速收敛。微调阶段真正新增的参数只有分类头 W_y 和分隔符 token 的 embedding；主体架构不变。

预训练和微调优化的是同一个 log-likelihood 目标，区别只在于数据有没有标签。预训练阶段，标签就是下一个 token；微调阶段，标签是任务标签。这种一致性让参数可以平滑迁移，不需要在阶段之间改模型。

| 阶段 | 数据 | 目标 |
|---|---|---|
| 预训练 | 无标注 BooksCorpus | 语言模型 L1 |
| 微调 | 标注任务数据 | L2 + 0.5·L1 |

![GPT-1 的两阶段训练](images/fig01-two-stage.png)

*图 1：先在 BooksCorpus 上学下一个 token，再复制参数到下游任务做微调。*

## 03 | 架构与训练：12 层 decoder-only

先看整体结构：

![GPT-1 的整体结构](images/fig02-architecture.png)

*图 2：token 和位置 embedding 相加后过 12 层 decoder block；最后加一层 LayerNorm，再接线性层 + softmax 预测下一个 token。*

GPT-1 的模型规格如下：

- 12 层 decoder-only Transformer；
- 768 维 hidden state，12 个 attention head；
- FFN 内层 3072；
- 40,000 个 BPE merge；
- 512 token 的上下文窗口；
- 100 个 epoch，batch size 64；
- Adam，最大学习率 2.5e-4，前 2000 步线性 warmup，之后 cosine 衰减；
- GELU 激活；
- 可学习位置编码，不是正弦编码；
- dropout 0.1，L2 正则 0.01。

dropout 加在 residual、embedding 和 attention 上；L2 只作用在非 bias、非 gain 的权重上。预处理用 ftfy 清洗文本、spaCy 分词。论文没有解释为什么换掉正弦位置编码；从后来的实践看，可学习位置编码在固定上下文长度下更灵活，但不能直接外推。

微调阶段的配置更轻：学习率 6.25e-5，batch size 32，训练 3 个 epoch，线性衰减，warmup 占 0.2%；分类头 dropout 0.1。

| 项目 | 预训练 | 微调 |
|---|---|---|
| 优化器 | Adam 2.5e-4 | Adam 6.25e-5 |
| batch | 64 | 32 |
| 训练量 | 100 epochs | 3 epochs |
| 正则 | dropout 0.1 / L2 0.01 | dropout 0.1 |

预训练语料是 BooksCorpus：7,000 多本未出版的书，包含 Adventure、Fantasy、Romance 等类型。论文强调它“有长段连续文本”，这对学习长距离结构很重要。

论文还对比了 1B Word Benchmark：它和 BooksCorpus 体量相近，但被按句子打乱，破坏了长距离结构。GPT-1 选 BooksCorpus，是为了让模型看到连续的上下文。

这里要注意一个架构选择：GPT-1 是 decoder-only、因果 mask，和 BERT 的 encoder-only、双向 mask 是两条路线。GPT 走生成式预训练，BERT 走掩码语言模型；两者都用 Transformer，但目标和下游用法不同。

为什么选 decoder-only？因为 GPT-1 的预训练目标是标准语言模型，只需要看到左侧上下文；causal mask 正好对应“预测下一个 token”。BERT 的目标是掩码语言模型，需要双向上下文，所以用 encoder-only。两条路线在 2018 年分叉，后来分别长成了 GPT 系列和 BERT 系列。

这个规模在 2018 年不算大：12 层、768 维，和 BERT-base 同一量级；但它已经足够验证“预训练 + 微调”的可行性。GPT-1 的价值不在参数量，而在训练流程。

## 04 | 微调：任务感知的输入变换

GPT-1 的另一个关键设计是：不改模型结构，而是改输入格式。

具体做法是把结构化输入拍平成一条 token 序列，用 [Start]、[Extract] 和分隔符把不同部分隔开：

- 分类：`[Start] Text [Extract]`；
- 蕴含：`[Start] Premise [Delim] Hypothesis [Extract]`；
- 相似度：`[Start] Text1 [Delim] Text2 [Extract]`，同时跑 `Text2 / Text1` 的反向顺序，两个表示逐元素相加；
- 问答/常识：`[Start] Context [Delim] Question [Delim] Answer_i [Extract]`，对每个候选答案分别打分，再 softmax。

所有任务共用同一套 Transformer；任务差异被吸收到输入格式和最后的输出层里。这样微调时只需要加一个分类头，不需要为每个任务设计新网络。

论文实际用的是随机初始化的 start/end token 和分隔符 `$`；这里用 [Start]、[Extract]、[Delim] 代指。相似度任务要跑两个顺序，是因为模型不知道哪句是前提、哪句是假设；问答任务要对每个候选答案分别打分，是因为答案空间是离散的，不能直接生成。

[Start] 和 [Extract] 是随机初始化的特殊 token；分类时取 [Extract] 位置的表示接线性层，这是 GPT-1 的固定套路。

这套方法的代价是：每个任务都要手写模板，模板设计得好不好会影响效果。它不是一个通用的“自然语言指令”接口，而是“把任务结构翻译成 token 序列”的工程方法。

![任务感知的输入变换](images/fig03-input-transforms.png)

*图 3：分类、蕴含、相似度、问答都被拍平成 token 序列；分隔符和 [Extract] 是任务适配的一部分。*

这套“task-aware input transformations”是 GPT-1 最容易被忽略的贡献。它证明了：只要输入格式设计得好，一个通用模型可以覆盖多种任务结构。

## 05 | 实验：9/12 SOTA，但不是全赢

论文的基线包括 ESIM+ELMo、CAFE、Stochastic Answer Network、GenSen、Multi-task BiLSTM+Attn、Dynamic Fusion Net、BiAttention MRU、TF-KLD、Sparse byte mLSTM、ECNU ensemble 等。它没有只挑弱基线，很多对比对象是当时的 SOTA 或 ensemble；9/12 的含金量来自这里。

论文在 12 个数据集上评测，覆盖四类任务：

- NLI：MNLI、SNLI、SciTail、QNLI、RTE；
- QA/常识：Story Cloze、RACE；
- 语义相似度：MRPC、QQP、STS-B；
- 分类：CoLA、SST-2。

NLI 判断两句是蕴含、矛盾还是中立；Story Cloze 从两个结尾里选正确的一个；RACE 是考试阅读理解的多选题。MRPC/QQP 判断两句是否同义，STS-B 给相似度打分；CoLA 判断句子语法是否可接受，SST-2 做情感分类。

| 数据集 | GPT-1 | 此前最好 |
|---|---|---|
| MNLI-m | 82.1 | 80.6 |
| SNLI | 89.9 | 89.3 |
| SciTail | 88.3 | 83.3 |
| QNLI | 88.1 | 82.3 |
| RTE | 56.0 | 61.7 |
| Story Cloze | 86.5 | 77.6 |
| RACE | 59.0 | 53.3 |
| MRPC | 82.3 | 86.0 |
| QQP | 70.3 | 66.1 |
| STS-B | 82.0 | 81.0 |
| CoLA | 45.4 | 35.0 |
| SST-2 | 91.3 | 93.2 |

9 个数据集超过此前最好，3 个没有：RTE（56.0 对 61.7）、SST-2（91.3 对 93.2）、MRPC（82.3 对 86.0）。

几个提升比较明显：

- Story Cloze +8.9；
- RACE +5.7；
- QNLI +5.8；
- SciTail +5.0；
- CoLA +10.4（45.4 对 35.0）。

MNLI 的两个指标都赢：82.1/81.4 对 80.6/80.1。RACE 的整体 59.0 由 RACE-m 62.9 和 RACE-h 57.4 组成。

GLUE 总分 72.8，表里此前最好是 68.9，高 3.9 个点。论文引言写“5.5%”，按表算是约 5.7% 的相对提升；两个口径不同。

RTE 是一个值得注意的反例：它只有 2,490 条训练样本，GPT-1 输给多任务 BiLSTM。这说明“通用预训练”不是在所有小数据集上都自动更好。

CoLA 的提升虽然大（+10.4），但 CoLA 本身只有约 10k 条训练样本，指标噪声不小；45.4 的 Matthews correlation 也不能直接理解为“语法能力提升了 10 个点”。读这类小数据集的结果，要保留方差意识。

![9 胜 3 负](images/fig04-deltas.png)

*图 4：12 个数据集里 9 个超过此前最好；RTE、SST-2、MRPC 三个没有。*

## 06 | 分析：预训练、层数、零样本、消融

论文的分析部分回答了三个问题：预训练到底贡献了什么、每一层有没有用、模型有没有零样本能力。

**层数迁移。** 把预训练模型的前 k 层迁移到下游，k 从 0 增加到 12。结果是：只迁移 embedding 就有提升；每多一层都继续涨；完整迁移在 MultiNLI 上最多带来 9% 的提升。说明 12 层里没有“完全没用”的层。

只迁移 embedding 就有提升，说明词级/位置表示本身可迁移；每加一层继续涨，说明高层语义也在起作用；完整迁移最好，说明预训练没有把某层“训废”。

**零样本行为。** 论文用一组启发式规则，让生成式模型直接做任务：

- CoLA：算句子的平均 token log-prob，再卡阈值；
- SST-2：在句尾加 “very”，把输出限制在 positive / negative；
- RACE：选平均 token log-prob 最高的答案；
- DPRD：把代词替换成候选，比较替换后序列的 log-prob。

这些零样本指标随预训练步数稳定上升；LSTM 的方差更大，说明 Transformer 的归纳偏置更利于迁移。

这些启发式规则不是训练出来的，而是直接把生成式模型的 token 概率拿来做判别。它们说明：语言模型预训练本身已经学到了一些任务相关的能力，不需要额外的监督头。

**消融。** 论文比较了四个版本：

| 设置 | 平均分 | 说明 |
|---|---|---|
| 完整模型 | 74.7 | 基线 |
| 无预训练 | 59.9 | -14.8 |
| 无辅助 LM | 75.0 | 平均略高，NLI 降 |
| LSTM | 69.1 | -5.6 |

这里有一个容易被误读的点：去掉辅助 LM 目标后，平均分反而从 74.7 升到 75.0。但 NLI 从 81.8 降到 81.1，QNLI 从 88.1 降到 86.9。论文的结论是：辅助目标对 NLI 和大数据集有帮助，对小数据集不一定。

LSTM 版本平均低 5.6 分；它只在 MRPC 上比完整模型高（83.2 对 82.3）。但注意，去掉辅助 LM 的 Transformer 在 MRPC 上是 84.9，仍然高于 LSTM。所以“LSTM 只在 MRPC 赢”这句话，是相对完整模型说的，不是相对所有 Transformer 变体。

预训练是最大贡献：没有它，平均分掉 14.8。Transformer 比 LSTM 好 5.6；辅助 LM 目标是任务相关的，不是无条件有用。

不过，论文对“辅助 LM 目标为什么对大数据集更有用”的解释还是假设性的：它没有做控制变量实验来分离数据规模、任务类型和优化步数。这个结论更适合当作经验观察，而不是定论。

![消融结果](images/fig05-ablation.png)

*图 5：预训练贡献最大；无辅助 LM 平均略高，但 NLI/QNLI 下降。*

## 07 | 边界与影响：GPT-1 留下了什么

GPT-1 确立了三件事：

- 生成式预训练 + 判别式微调的两阶段范式；
- 用任务感知的输入变换，而不是任务特定的架构；
- decoder-only Transformer 可以做 NLU，不只是生成。

但它也有明显的边界：

1. 仍然需要任务特定的微调和标注数据，不是零样本通用模型；
2. 模型很小：12 层、768 维、512 上下文；预训练语料只有 BooksCorpus；
3. 输入变换是手写的，不是指令跟随；每个任务都要设计模板；
4. 不是所有任务都赢：RTE、SST-2、MRPC 都输了；
5. 没有 scaling law、没有 RLHF、没有 instruction tuning；这些是 GPT-2/3 和 InstructGPT 的事；
6. 评测是 2018 年的基准，今天的 SOTA 数字不能直接对比。

它的影响是路线性的：

- GPT-1 → GPT-2（零样本多任务，1.5B）→ GPT-3（in-context learning，175B）→ InstructGPT/ChatGPT（RLHF）；
- BERT 是同时期的另一条路线：encoder-only、掩码 LM、双向上下文；两者都用 Transformer，但预训练目标和下游用法不同；
- “预训练 + 微调”成为标准范式，后来才逐渐转向“预训练 + prompt”。

GPT-1 的 decoder-only 选择，后来成为 GPT-2/3 的基础；BERT 的 encoder-only 选择，则在 NLU 任务上统治了一段时间。两条路线在 2020 年后逐渐合流：大规模生成式预训练 + 指令微调/RLHF 成为主流，而 BERT 式的掩码预训练更多出现在检索、分类和轻量部署场景。

今天读 GPT-1，重点不是 9/12 这个数字，而是它把 NLP 从“每个任务设计一个架构”推向“一个通用模型 + 轻量适配”。这个转向，比具体分数更重要。

论文结论也提到，未来想研究无监督学习、其他领域，以及“预训练为什么有效、什么时候有效”。这三个问题在 GPT-2/3 时代被放大：零样本、few-shot、scaling law，都是沿着这条线继续问的。

## 08 | 结论：GPT-1 真正贡献了什么

如果只记三句话：

1. **预训练目标升级了**：从词向量升级到生成式语言模型，学到的是可迁移的上下文表示。
2. **微调不需要改架构**：任务差异通过输入变换和轻量分类头吸收，模型主体不动。
3. **预训练是最大变量**：去掉它平均掉 14.8 分；Transformer 比 LSTM 好 5.6；辅助 LM 目标看任务。

用一句话收束：

**GPT-1 不是“更大的模型”，而是“先预训练，再微调”的范式证明。它把 NLP 从“每个任务设计一个架构”推向“一个通用模型 + 轻量适配”，也为后来的 GPT-2、GPT-3 和整个大模型时代铺了路。**

## 参考文献

1. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
4. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
5. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
6. Dai, A. M., & Le, Q. V. Semi-supervised Sequence Learning. NeurIPS 2015.
7. Howard, J., & Ruder, S. Universal Language Model Fine-tuning for Text Classification. ACL 2018. arXiv:1801.06146.
8. Peters, M. E., et al. Deep Contextualized Word Representations. NAACL 2018. arXiv:1802.05365.
9. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
10. Bowman, S. R., et al. A Large Annotated Corpus for Learning Natural Language Inference. EMNLP 2015. arXiv:1508.05326.
11. Williams, A., et al. A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference. NAACL 2018. arXiv:1704.05426.
12. Lai, G., et al. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP 2017. arXiv:1704.04683.
13. Mostafazadeh, N., et al. A Corpus and Cloze Evaluation for Deeper Understanding of Commonsense Stories. NAACL 2016. arXiv:1604.01696.
14. Warstadt, A., et al. Neural Network Acceptability Judgments. TACL 2019. arXiv:1805.12471.
15. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
