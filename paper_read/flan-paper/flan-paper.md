# FLAN：指令微调如何让 137B 在零样本上赢过 175B

> 逐节拆解 Wei 等 2022 年 ICLR 论文 Finetuned Language Models Are Zero-Shot Learners
>
> 适合读者：想搞懂 instruction tuning 的来历、数字口径与工程边界的人

2020 年，GPT-3 让“few-shot”成了大模型能力的代名词：给几条示例，模型就能照着做。但同一个 GPT-3，在零样本设置下明显更弱。阅读理解、问答、自然语言推断，只要不给示例，分数就掉一截。原因并不神秘：零样本 prompt 往往不像预训练数据里的自然文本，模型不知道“现在要干什么”。

Wei 等人在 Google Research 换了一个问法：**与其在推理时反复调整 prompt，不如在训练时教模型“听懂人话”。** 他们拿一个 137B 的预训练语言模型 LaMDA-PT，在 62 个 NLP 数据集上做指令微调（instruction tuning）——每个数据集都改写成自然语言指令，比如“这句话翻成法语怎么说”“这段影评是正面还是负面”。得到的模型叫 FLAN（Finetuned Language Net）。

结果很直接：零样本 FLAN 在 25 个数据集中的 20 个上超过零样本 GPT-3 175B，在 10 个上超过 few-shot GPT-3（best-dev 模板口径）；在 ANLI、RTE、BoolQ、AI2-ARC、OpenbookQA、StoryCloze 上，差距尤其明显。但这不是一篇“137B 打败 175B”的爽文。论文真正回答的是三个问题：**指令微调能不能把零样本泛化到没见过的任务类型？需要多少任务？需要多大模型？**

三个数字先记住：

- **20 / 25**：零样本 FLAN 超过零样本 GPT-3 的数据集数；用的是每个数据集在 dev 上最好的模板；
- **62 / 12**：指令微调用了 62 个数据集、12 类任务；主结果只在其中 7 类上评测；
- **55.2 vs 37.3**：四个留出任务簇的平均分。用自然语言指令微调是 55.2，去掉指令、只给输入输出是 37.3。

后面会反复回到三个边界：**模型要够大、任务要够多样、评测口径要看清楚。**

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Finetuned Language Models Are Zero-Shot Learners |
| 作者 | Jason Wei、Maarten Bosma、Vincent Y. Zhao、Kelvin Guu、Adams Wei Yu、Brian Lester、Nan Du、Andrew M. Dai、Quoc V. Le |
| 机构 | Google Research |
| 发表 | ICLR 2022；arXiv:2109.01652v5（2022-02-08） |
| 方法 | Instruction tuning：在 62 个数据集、12 类任务的自然语言指令上微调 |
| 基座 | LaMDA-PT 137B，dense decoder-only，2.49T BPE token，32k 词表 |
| 评测 | 按任务簇留出；25 个可对比 GPT-3 的数据集；每簇一个独立 checkpoint |
| 主结果 | 零样本超过零样本 GPT-3 20/25；超过 few-shot GPT-3 10 个数据集 |
| 关键消融 | 任务簇 1→7：49.9→63.5；规模 ≤8B 反而变差；去掉指令：55.2→37.3 |
| 代码 | github.com/google-research/flan |

论文的一句话结论是：

**在一个足够大的预训练语言模型上，用大量“自然语言指令 + 输入输出”做多任务微调，可以显著提升它在没见过的任务类型上的零样本表现；任务多样性、模型规模、指令本身，三者缺一不可。**

先把五个容易混的概念摆清楚：

| 设置 | 训练信号 | 推理时给示例 | 每个任务一个模型 | 目标 |
|---|---|---|---|---|
| Pretrain–finetune（BERT、T5） | 任务 A 的标注数据 | 不需要 | 是 | 把任务 A 做好 |
| Prompting（GPT-3） | 不改模型 | 给几条 | 否 | 用上下文示例引出任务 |
| Multi-task learning | 多个任务的标注数据 | 不需要 | 否 | 多个已知任务都做好 |
| Instruction tuning | 多个任务 + 自然语言指令 | 不需要 | 否 | 听懂指令，泛化到新任务 |
| FLAN | 指令微调后的 137B 模型 | 可选 | 否 | 零样本做没见过的任务簇 |

五个设置里，只有 Instruction tuning 同时满足：**用监督信号改模型、用自然语言描述任务、目标是没见过的任务类型。** 它不是“没有训练”，也不是“只改 prompt”；它把“任务描述”本身变成了训练数据的一部分。

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 问题、方法、三个主结果 | 00–01 |
| §2 FLAN | 任务与模板、留出划分、OPTIONS、训练细节 | 02–03 |
| §3 Results | NLI、阅读理解、闭卷问答、翻译、负结果 | 04 |
| §4 Ablations | 任务簇数量、规模、指令作用、few-shot、prompt tuning | 05–10 |
| §5 Related Work | 零样本、prompting、多任务、指令跟随 | 13 |
| §6 Discussion | 通才模型、局限 | 14 |
| §7 Conclusion | 总结 | 18 |
| Appendix A–G | 全量结果、额外消融、数据污染、FAQ、样例、数据集 | 04、08–12 |

## 01 | 背景：GPT-3 的零样本短板

GPT-3 的论文已经展示了 few-shot 的威力：在 prompt 里放几条“输入 → 输出”，模型就能完成很多任务。但 zero-shot 是另一回事。论文 Table 2 里，同一个 GPT-3 175B 在两种设置下的差距很明显：

| 数据集 | 指标 | GPT-3 zero-shot | GPT-3 few-shot | 差距 |
|---|---|---|---|---|
| BoolQ | acc | 60.5 | 77.5 | +17.0 |
| NQ | EM | 14.6 | 29.9 | +15.3 |
| ANLI R1 | acc | 34.6 | 36.8 | +2.2 |
| RTE | acc | 63.5 | 72.9 | +9.4 |
| MultiRC | F1 | 72.9 | 74.8 | +1.9 |

为什么零样本会弱？论文给出的解释是：**没有示例时，模型很难理解那些与预训练数据格式不像的 prompt。** GPT-3 的很多 prompt 是为了“像预训练文本”而设计的，比如模仿考试题、模仿问答网页；一旦换成一个不自然的问法，模型就不知道要补全什么。

这里还有一个工程细节：分类任务常用 rank classification，也就是只比较“yes”和“no”两个词的概率。这个做法逻辑上没问题，但概率质量在“yes”的各种说法之间会被摊薄，导致模型明明知道答案，分数却不对。FLAN 的解决办法是加一个 **OPTIONS 后缀**：把候选类别直接列给模型看，让它知道“现在只能从这几个选项里选”。

论文的赌注是：**如果模型在训练时见过足够多“用自然语言描述任务”的例子，那么推理时即使没有示例，它也能靠指令本身理解任务。** 这比在推理时手工调 prompt 更可扩展，也更接近普通用户的使用方式。

![三种范式](images/fig01-paradigms.png)

*图 1：pretrain–finetune、prompting 与 instruction tuning 的区别。前两者分别是“每个任务一个模型”和“不改模型、只改 prompt”；instruction tuning 在多个任务上用指令微调，再零样本推理新任务。*

## 02 | 方法：把 62 个数据集写成指令

FLAN 的原料不是新采的数据，而是社区已有的 62 个文本数据集，全部来自 TensorFlow Datasets。论文把它们按任务类型分成 12 个簇：

| 任务簇 | 数据集数 | 代表数据集 |
|---|---|---|
| 自然语言推断（NLI） | 7 | ANLI、CB、MNLI、QNLI、SNLI、WNLI、RTE |
| 阅读理解 | 5 | BoolQ、DROP、MultiRC、OBQA、SQuAD |
| 常识推理 | 4 | COPA、HellaSwag、PIQA、StoryCloze |
| 情感分析 | 4 | IMDB、Sentiment140、SST-2、Yelp |
| 闭卷问答 | 3 | ARC、NQ、TriviaQA |
| 释义识别 | 4 | MRPC、QQP、PAWS、STS-B |
| 指代消解 | 3 | DPR、Winogrande、WSC273 |
| 阅读理解 + 常识 | 2 | CosmosQA、ReCoRD |
| 摘要 | 11 | CNN-DM、XSum、SAMSum 等 |
| 翻译 | 8 | WMT’14/’16 多组语言对、ParaCrawl |
| 结构化数据转文本 | 4 | CommonGen、DART、E2ENLG、WebNLG |
| 其他 | 7 | CoQA、QuAC、TREC、CoLA、WiC 等 |

（表中是论文 Figure 3 的分组；部分簇的数据集数按图中标注统计，和正文“62 个”一致。）

对每个数据集，作者手工写了 **10 个不同的指令模板**。模板不是简单的“数据集名 + 输入”，而是像人一样把任务说清楚。以 NLI 为例，同一个前提和假设，可以写成：

```text
模板 1：<premise>
Based on the paragraph above, can we conclude that <hypothesis>?
<options>

模板 2：<premise>
Can we infer the following?
<hypothesis>
<options>

模板 3：Read the following and determine if the hypothesis can be inferred
from the premise:
Premise: <premise>
Hypothesis: <hypothesis>
<options>
```

为了增加多样性，每个数据集还最多包含 3 个“反过来”的模板。比如情感分类，除了“这条影评是正面还是负面”，还会让模型“生成一条正面影评”。这样模型学到的不是“看到某几个词就选某个标签”，而是“理解任务要什么”。

训练时，每个样本从该数据集的 10 个模板里随机抽一个，拼成“指令 + 输入 → 目标”。注意：**指令微调阶段不给 few-shot 示例**，每个样本就是一条指令、一个输入、一个输出。few-shot 是后面推理时的可选项，不是训练的必要条件。

| 训练配置 | 值 |
|---|---|
| 基座 | LaMDA-PT 137B（只做语言模型预训练，不是对话版 LaMDA） |
| 预训练语料 | 2.49T BPE token，32k 词表，约 10% 非英文 |
| 数据集 | 62 个，12 个任务簇 |
| 每数据集模板 | 10 个，最多 3 个“反过来”的模板 |
| 每数据集样本上限 | 30k |
| 混合方式 | examples-proportional mixing，mixing rate maximum 3k |
| 训练步数 | 30k gradient steps |
| batch | 8,192 token |
| 优化器 / 学习率 | Adafactor / 3e-5 |
| 序列长度 | 输入 1024，目标 256 |
| 打包 | packing，样本之间用 EOS 分隔 |
| 计算量 | 约 60 小时，TPUv3-128 |

这张表里有两个容易被忽略的设计。第一，**每数据集最多 30k 样本**，防止大数据集淹没小数据集；第二，**mixing rate maximum 3k**，超过 3k 的样本不再增加采样权重。两者都是为了让 62 个数据集的分布更均衡。

还要注意：**62 个是整体配方，不是单个 checkpoint 的见闻。** 具体评测某个留出簇时，用的模型只见过其余簇的数据；所以 62 个数据集不会同时进入同一个评测模型。

![指令微调流水线](images/fig02-pipeline.png)

*图 2：FLAN 的指令微调流水线。62 个数据集先按任务簇分组，每个数据集写 10 个模板，再混合采样、指令微调 30k 步，得到 FLAN。*

## 03 | 评测：什么叫“没见过的任务”

这篇论文最容易被误读的地方，是“zero-shot”的定义。它不是“模型完全没见过这个数据集”，而是更严格的一层：**评测时，模型没有见过该数据集所属的整个任务簇。**

具体做法是：

1. 把 12 个任务簇中的一个留出来做评测；
2. 用其余 11 个簇做指令微调；
3. 在留出的簇上零样本评测；
4. 对每个要评测的簇，重复一次，得到不同的 checkpoint。

所以论文里的 FLAN 并不是“一个模型打所有榜”，而是**一组模型**：评 NLI 时，用的是没见过任何 NLI 数据的 checkpoint；评翻译时，用的是没见过翻译数据的 checkpoint。这一点很关键。它保证了“任务类型”层面的泛化，但也意味着主结果不是单模型部署的直接写照。

论文还处理了几个相邻任务簇的泄漏问题：

- 评测“阅读理解 + 常识”时，阅读理解和常识推理两个簇都不参与训练；
- 评测 NLI 时，释义识别簇也不参与训练，反之亦然；
- 评测阅读理解或常识推理时，“阅读理解 + 常识”簇不参与训练。

这些细节说明作者知道“任务簇”是人划的，边界并不天然干净。

| 评测设置 | 做法 | 作用 |
|---|---|---|
| 主指标 | 每个数据集在最多 10 个模板上的平均分 | 代表“给一个典型指令”的期望表现 |
| 辅助指标 | dev 集上最好的模板 | 代表“愿意调 prompt”时的上限 |
| 基座对比 | LaMDA-PT + GPT-3 的 prompt | 同基座、同 prompt 的直接消融 |
| 外部对比 | GPT-3 175B、GLaM 64B/64E | 跨模型比较，但不是受控比较 |
| 可对比数据集 | 25 个有 GPT-3 结果的数据集 | “20/25”的分母 |
| 数据污染 | n-gram 重合检测 + clean subset 复评 | 检查是否“背题” |

注意最后一行：**25 不是 62。** 论文只在有 GPT-3 结果的数据集上做“20/25”的对比；剩下那些数据集没有 GPT-3 基线，不能算进这个分母。

评测覆盖的范围也要说清楚：主文详细评了 7 个簇（NLI、阅读理解、闭卷问答、翻译、常识、指代、结构化转文本），附录补了 3 个簇（情感、释义、阅读理解 + 常识），加起来 10 个；摘要簇有 11 个数据集，但因为 1024 token 的上下文放不下，论文没有评。12 个簇里，真正进入结果表的是 10 个。

和 GLaM 64B/64E 的对比也值得记一笔：在 19 个可对比数据集上，FLAN 超过零样本 GLaM 的有 13 个，超过 one-shot GLaM 的有 11 个。GLaM 是 MoE 模型，参数量口径和 FLAN 不同，这个对比同样只能当参考。

![任务簇留出](images/fig03-holdout.png)

*图 3：任务簇留出的评测协议。每次留出一个簇（图中以 NLI 为例），用其余簇做指令微调，再在留出簇上零样本评测；每个留出簇对应一个独立 checkpoint。*

## 04 | 主结果：赢在哪，输在哪

先看论文 Figure 1 的三个任务大类。这里的数字是各数据集的平均，不是单个数据集：

| 任务大类 | 数据集 | GPT-3 zero-shot | GPT-3 few-shot | FLAN zero-shot |
|---|---|---|---|---|
| NLI | ANLI R1–R3、CB、RTE | 42.9 | 53.2 | 56.2 |
| 阅读理解 | BoolQ、MultiRC、OBQA | 63.7 | 72.6 | 77.4 |
| 闭卷问答 | ARC-e、ARC-c、NQ、TQA | 49.8 | 55.7 | 56.6 |

三个大类都赢了，但赢法不同。NLI 和阅读理解都明显超过零样本 GPT-3，也都超过 few-shot GPT-3（NLI +3.0，阅读理解 +4.8）；闭卷问答只是“略高于 few-shot GPT-3”（+0.9），因为 NQ 和 TQA 上 FLAN 并不占优。

### NLI：把“句子续写”改写成“问题”

NLI 是论文最漂亮的一组结果。五个数据集上，FLAN 零样本都超过零样本 GPT-3，其中四个超过 few-shot GPT-3：

| 数据集 | GPT-3 zero | GPT-3 few | FLAN zero（平均模板） | FLAN zero（best dev） |
|---|---|---|---|---|
| ANLI R1 | 34.6 | 36.8 | 47.7 | 46.4 |
| ANLI R2 | 35.4 | 34.0 | 43.9 | 44.0 |
| ANLI R3 | 34.5 | 40.2 | 47.0 | 48.5 |
| CB | 46.4 | 82.1 | 64.1 | 83.9 |
| RTE | 63.5 | 72.9 | 78.3 | 84.1 |

CB 是一个反例：GPT-3 few-shot 82.1，FLAN 平均模板只有 64.1；但 best dev 模板能到 83.9，又反超。CB 的标准差也很大（±14.7），说明模板选择对这个数据集影响极大。**只看平均值，会低估 FLAN 的上限；只看最好模板，会高估它的稳定性。**

论文对 NLI 的解释很关键：GPT-3 之所以弱，是因为 NLI 样本在预训练语料里很少以“前提 + 假设 + 标签”的形式自然出现，模型只能把它当成别扭的句子续写。FLAN 把它改写成“Does <premise> mean that <hypothesis>?”，这是人真正会问的问题，模型也就更容易答。

### 阅读理解：BoolQ 和 OBQA 提升最大

| 数据集 | 指标 | GPT-3 zero | GPT-3 few | FLAN zero（平均） | FLAN zero（best dev） |
|---|---|---|---|---|---|
| BoolQ | acc | 60.5 | 77.5 | 80.2 | 82.9 |
| MultiRC | F1 | 72.9 | 74.8 | 74.5 | 77.5 |
| OBQA | acc | 57.6 | 65.4 | 77.4 | 78.4 |
| SQuADv1 | F1 | 22.7 | 50.2 | 79.5 | 80.1 |
| SQuADv2 | F1 | 11.1 | 34.9 | 40.9 | 44.2 |
| DROP | F1 | 3.8 | 10.3 | 21.9 | 22.7 |

SQuADv1 的 79.5 很醒目，但要注意：GPT-3 的 22.7 是它自己论文里的零样本数字，prompt 和 FLAN 不同；DROP 和 SQuADv2 的 GPT-3 零样本还用了同一段落里的示例，论文用 † 标注了“不可直接比较”。所以这几个数字更适合看趋势，不适合做严格的模型对比。

### 闭卷问答：赢了 GPT-3，但没赢 few-shot

| 数据集 | GPT-3 zero | GPT-3 few | FLAN zero（平均） | FLAN zero（best dev） |
|---|---|---|---|---|
| ARC-e | 68.8 | 70.1 | 79.5 | 79.6 |
| ARC-c | 51.4 | 51.5 | 61.7 | 63.1 |
| NQ | 14.6 | 29.9 | 18.6 | 20.7 |
| TQA（wiki） | 64.3 | 71.2 | 66.5 | 68.1 |

FLAN 在 ARC 的两个子集上都超过 few-shot GPT-3，但在 NQ 和 TQA 上明显低于 few-shot。论文的说法是“在四个数据集上都超过零样本 GPT-3”，这句话是对的；但它没有说“超过 few-shot”。读的时候要把这两句话分开。

### 翻译：赢了零样本，输给 few-shot

| 语言对 | GPT-3 zero | GPT-3 few | FLAN zero（平均） | FLAN zero（best dev） |
|---|---|---|---|---|
| En→Fr | 25.2 | 32.6 | 32.9 | 33.9 |
| Fr→En | 21.2 | 39.2 | 35.5 | 35.9 |
| En→De | 24.6 | 29.7 | 25.4 | 27.0 |
| De→En | 27.2 | 40.6 | 38.9 | 38.9 |
| En→Ro | 14.1 | 21.0 | 16.7 | 18.9 |
| Ro→En | 19.9 | 39.5 | 36.8 | 37.3 |

FLAN 在六组上都超过零样本 GPT-3，但只在 En→Fr 上略胜 few-shot GPT-3，其余五组都低于 few-shot。这和直觉一致：翻译需要具体的词对齐，few-shot 示例提供的格式和词汇线索，比一句“翻成法语”更直接。论文也承认，FLAN 的英文 tokenizer 和英文为主的预训练数据，让“英译外”明显弱于“外译英”。

### 其余任务簇：情感、释义、结构化转文本

除了四个主大类，论文在附录里还评了情感、释义和结构化转文本。这些数字能看出“零样本指令微调”在不同输出空间上的差异：

| 数据集 | 类型 | LaMDA-PT zero | FLAN zero（平均） | FLAN best dev |
|---|---|---|---|---|
| IMDB | 情感 | 76.9 | 94.1 | 94.3 |
| Sent140 | 情感 | 41.4 | 69.9 | 73.5 |
| SST-2 | 情感 | 51.0 | 92.6 | 94.6 |
| Yelp | 情感 | 84.7 | 97.8 | 98.1 |
| MRPC | 释义 | 53.7 | 69.1 | 69.1 |
| QQP | 释义 | 34.9 | 72.1 | 75.9 |
| PAWS | 释义 | 45.5 | 61.5 | 69.4 |

情感和释义的提升幅度很大，SST-2 从 51.0 到 92.6，QQP 从 34.9 到 72.1。这类任务的特点是“任务描述简单、输出空间小”，指令微调很容易把格式教会。

结构化转文本（struct-to-text）则是另一幅图景。以 Rouge-1 为例：

| 数据集 | 监督模型 | LaMDA-PT zero | LaMDA-PT few | FLAN zero（平均） | FLAN best dev |
|---|---|---|---|---|---|
| CommonGen | 64.0（T5-11B） | 3.9 | 56.7 | 54.6 | 56.3 |
| DART | – | 11.3 | 56.0 | 45.5 | 48.9 |
| E2ENLG | 72.6（T5-11B） | 6.2 | 56.7 | 44.8 | 51.4 |
| WebNLG | 83.5（T5-11B） | 13.9 | 68.3 | 50.6 | 57.7 |

FLAN 零样本比 LaMDA-PT 零样本好得多，但仍明显低于 few-shot LaMDA-PT，更低于监督模型。这说明：**当输出是自由文本、需要具体的生成格式时，一句指令不如几条示例，示例又不如任务专用训练。** 指令微调不是万能的，它最擅长的是“任务边界清楚、输出空间有限”的场景。

### 负结果：不是所有任务都适合指令微调

论文没有只报喜。七个常识推理和指代消解任务里，FLAN 只在三个上超过 LaMDA-PT（按论文正文口径；按论文 Table 2 的平均值，COPA、PIQA、StoryCloze、DPR 四个更高，HellaSwag、Winogrande、WSC273 更低）：

| 数据集 | 类型 | LaMDA-PT zero | FLAN zero（平均） | 变化 |
|---|---|---|---|---|
| COPA | 常识 | 90.0 | 90.6 | +0.6 |
| HellaSwag | 常识 | 57.0 | 56.4 | −0.6 |
| PIQA | 常识 | 80.3 | 80.9 | +0.6 |
| StoryCloze | 常识 | 79.5 | 92.2 | +12.7 |
| DPR | 指代 | 54.6 | 60.3 | +5.7 |
| Winogrande | 指代 | 68.3 | 67.3 | −1.0 |
| WSC273 | 指代 | 81.0 | 80.8 | −0.2 |

PIQA（本表）和 ReCoRD（未列入本表）在论文中带 `*`，表示“干净子集”分数更低，属于数据污染分析的重点，详见 §11。

规律是：**当任务本身就被表述成“补全句子/段落”时，指令是多余的。** HellaSwag、Winogrande、WSC273 都是这种“语言建模式”任务；模型本来就在做下一词预测，再告诉它“请选择最合理的续写”，帮助不大。StoryCloze 和 DPR 的提升，则说明只要任务能被自然语言重新表述，指令微调仍有空间。

关于“超过 few-shot GPT-3 的 10 个数据集”，论文点名的是 ANLI（R1–R3）、RTE、BoolQ、AI2-ARC（easy/challenge）、OpenbookQA、StoryCloze；论文 Table 2 里还能找到 COPA 等也满足条件。引用时最好写“论文称 10 个（best-dev 模板口径）”，不要自己按点名列表硬凑——点名列表和“10 个”之间的对应关系，论文没有逐项展开。

![主结果](images/fig04-main-results.png)

*图 4：三个任务大类的零样本对比。蓝色为 FLAN，灰色为 GPT-3 zero-shot，橙色为 GPT-3 few-shot；NLI、阅读理解、闭卷问答的数字分别是三类数据集上的平均。*

## 05 | 消融一：任务簇越多，泛化越好

第一个消融问：**指令微调的任务簇数量，和留出任务上的表现是什么关系？**

作者固定留出 NLI、常识推理、闭卷问答三个簇，用其余七个簇做指令微调，然后按图中顺序逐个加入簇，观察三个留出簇的平均分：

| 加入的簇数 | 数据集数 | 三个留出簇平均分 |
|---|---|---|
| 1（摘要） | 11 | 49.9 |
| 2（+翻译） | 20 | 55.0 |
| 3（+结构化转文本） | 26 | 59.3 |
| 4（+情感） | 30 | 59.2 |
| 5（+其他） | 34 | 60.8 |
| 6（+指代） | 37 | 61.9 |
| 7（+释义） | 39 | 63.5 |

从 49.9 到 63.5，涨了 13.6 个点。曲线没有饱和的迹象；论文明确说，继续加簇可能还会涨。唯一的例外是第 4 步加入情感分析时，平均分从 59.3 微降到 59.2，说明情感簇对这三个留出簇的帮助很小。

这个消融的意义不只是“越多越好”。它支持了论文的核心假设：**跨任务的泛化，来自任务分布的多样性，而不是某一个“万能任务”。** 如果只在一个任务簇上微调，模型学到的可能只是那个簇的格式；见过足够多不同簇之后，它才开始学到“如何读指令”这件事。

## 06 | 消融二：规模不够，指令微调反而有害

第二个消融是全文最反直觉的结果。作者用同样的簇划分，在 422M、2B、8B、68B、137B 五个规模上做指令微调，看 13 个留出任务的平均表现：

| 模型规模 | 指令微调对留出任务的影响 | 论文的解释 |
|---|---|---|
| 422M | 变差 | 容量被训练任务占满，学不会“指令”这个元技能 |
| 2B | 变差 | 同上 |
| 8B | 变差 | 同上 |
| 68B | 明显变好 | 有足够容量同时记住任务和学会跟随指令 |
| 137B | 明显变好 | 同上，主结果所在规模 |

论文的假设是：小模型把全部容量用来学习指令微调里的约 40 个任务，导致它对新任务更差；大模型在记住这些任务之外，还有余量学习“如何遵循指令”，于是能把能力迁移到新任务。这是一个**容量解释**，不是严格证明。论文没有做逐层的容量分析，也没有排除其他因素。

这个结果对工程实践很重要：**不要把“指令微调能提升零样本”当成小模型也成立的定律。** 在 8B 及以下，至少在这套数据配方和评测协议下，指令微调可能让留出任务的表现变差。后来的 T0 等工作在 11B 上报告了零样本提升，但数据配方、任务划分、评测方式都不同，不能直接拿来反驳或确认这条曲线。

论文 FAQ 里还有一个相关观察：未微调的 LaMDA-PT 在阅读理解、情感分析上，规模变大反而不一定更好；GPT-3 自己的 BoolQ、DROP 零样本也从 13B 到 175B 有下降。这说明“规模越大零样本越好”本来就不是处处成立，指令微调的效果要放在具体任务上看。

## 07 | 消融三：指令本身不可省

第三个消融问：**涨点是不是仅仅来自“多任务微调”，和指令无关？**

作者设计了三种去掉指令的训练方式，再在四个留出簇上评测：

| 微调输入 | 推理输入 | NLI | 阅读理解 | 闭卷问答 | 翻译 | 平均 |
|---|---|---|---|---|---|---|
| 指令（FLAN） | 指令 | 56.2 | 77.4 | 56.6 | 30.7 | 55.2 |
| 无模板 | 指令 | 50.5 | 58.2 | 25.5 | 15.0 | 37.3 |
| 数据集名 | 指令 | 52.8 | 63.0 | 44.8 | 25.9 | 46.6 |
| 数据集名 | 数据集名 | 60.2 | 64.9 | 40.8 | 21.9 | 47.0 |

“无模板”指只给输入输出、不给任何任务描述；“数据集名”指在输入前加上任务/数据集名（例如 `[Translation: WMT’14 to French]`）。

平均分从 55.2 掉到 37.3，说明**指令不是可有可无的装饰**。只给输入输出、不给任何任务标识，模型甚至不知道自己在做哪个任务；只给数据集名，比完全不给好，但仍明显不如自然语言指令。

表格里有一个值得注意的例外：NLI 上，“训练用数据集名、推理也用数据集名”是 60.2，高于 FLAN 的 56.2。这说明对某些任务，一个短标签就足以区分任务，甚至比长指令更稳定；但从四个簇的平均看，自然语言指令仍然最好。论文没有回避这个例外，读者也不该把它简化成“指令永远优于标签”。

![三个消融](images/fig05-ablations.png)

*图 5：三个消融。A 是任务簇数量（49.9→63.5）；B 是指令的作用（55.2 vs 37.3）；C 是规模趋势（≤8B 变差，68B/137B 变好；仅示意，论文未给逐点数值）。*

## 08 | 数据配方：数据集比模板重要

论文还做了两个更细的消融：**每个簇放多少数据集**，以及**每个数据集写多少模板**。

结论有点反直觉：

- **每个簇从 1 个数据集增加到 4 个数据集，三个留出簇平均提升接近 10 个点；**
- **每个数据集的模板从 1 个增加到 4 个、10 个，提升很小；当每个簇有 4 个数据集时，模板数量的影响几乎消失。**

作者原本以为“多写模板”能防止模型过拟合到某一种说法，但实验显示，在 137B 规模上，模型并不容易过拟合到单个任务的单一模板。真正重要的是**任务和数据集本身的多样性**，而不是同一个任务的十种问法。

这和 §05 的结论是一致的：多样性来自“不同任务”，不是“同一任务的不同措辞”。工程上这意味着，预算有限时，优先扩任务/数据集，而不是把同一个数据集写成二十种模板。

## 09 | Few-shot FLAN：互补，不是替代

指令微调不等于“只能零样本”。论文在 §4.4 把 few-shot 示例加到 FLAN 上，格式是：

```text
instruct(x1) ⊕ y1 ⊕ instruct(x2) ⊕ y2 ⊕ ... ⊕ instruct(xk) ⊕ yk ⊕ instruct(x)
```

其中 `instruct(x)` 是零样本指令，`⊕` 是带分隔符的拼接。示例从训练集随机抽，最多 16 条，总长度不超过 960 token；在训练和推理时都按同样格式拼接，但评测任务的示例只在推理时提供。

| 任务簇 | Zero-shot FLAN | Few-shot FLAN | 变化 |
|---|---|---|---|
| NLI | 54.7 | 59.3 | +4.6 |
| 阅读理解 | 59.6 | 60.0 | +0.4 |
| 闭卷问答 | 53.7 | 67.4 | +13.7 |
| 常识推理 | 57.2 | 63.8 | +6.6 |
| 指代消解 | 31.0 | 33.0 | +2.0 |
| 翻译 | 39.2 | 49.4 | +10.2 |

所有簇都有提升。论文认为示例对**输出空间大、格式复杂**的任务特别有用，比如结构化转文本、翻译、闭卷问答；从图里的数字看，闭卷问答 +13.7、翻译 +10.2 最明显，结构化转文本只从 80.0 到 80.8，但它的起点已经很高。示例主要帮模型理解“输出长什么样”。论文还发现，few-shot FLAN 在不同模板之间的标准差更小，说明示例降低了对 prompt 措辞的敏感度。

这张图的簇平均和论文 Figure 1 不是同一组数据集：NLI 这里用 7 个数据集，论文 Figure 1 只用了 5 个有 GPT-3 结果的数据集；闭卷问答这里 3 个，论文 Figure 1 是 4 个。所以 54.7 不能和前面的 56.2 直接对，53.7 也不能和 56.6 直接对。

所以正确的说法是：**指令微调让零样本可用；示例仍然能在它之上再加一层。** 两者不是替代关系，而是可以叠加。

## 10 | 指令微调让 prompt tuning 更好

§4.5 换了一个角度：如果 FLAN 真的更“听得懂任务”，那么它作为**prompt tuning** 的起点，也应该更好。

作者在每个 SuperGLUE 任务上训练连续 prompt（prompt length 10，weight decay 1e-4，注意力分数不加 dropout），并保证 prompt tuning 的任务所属簇没有在指令微调里出现过。结果：

| 设置 | LaMDA-PT | FLAN | 提升 |
|---|---|---|---|
| 32 条训练样本，SuperGLUE dev 平均 | 63.8 | 79.1 | +15.3 |
| 全量训练集，SuperGLUE dev 平均 | 78.1 | 87.4 | +9.3 |

低资源设置下提升更大，超过 10 个点。逐数据集看：

| 数据集 | LaMDA-PT（32 条） | FLAN（32 条） | LaMDA-PT（全量） | FLAN（全量） |
|---|---|---|---|---|
| BoolQ | 55.5 | 77.5 | 82.8 | 86.3 |
| CB | 55.4 | 87.5 | 87.5 | 98.2 |
| CoPA | 87.0 | 91.0 | 90.0 | 94.0 |
| MultiRC | 65.4 | 76.8 | 78.6 | 83.4 |
| ReCoRD | 78.0 | 80.8 | 84.8 | 85.1 |
| RTE | 52.4 | 83.0 | 82.0 | 91.7 |
| WiC | 51.6 | 57.8 | 54.9 | 74.0 |
| WSC | 65.4 | 70.2 | 72.7 | 86.5 |

八个数据集上，FLAN 起点都更好；低资源设置下的提升尤其大，RTE 从 52.4 到 83.0，CB 从 55.4 到 87.5，WSC 从 65.4 到 70.2。全量设置下仍有提升，但幅度收窄，说明指令微调更像是“给了一个更好的初始化”，而不是“替代监督数据”。

这个结果的意义是：**指令微调不只是一个“零样本技巧”，它改变了 checkpoint 的可适配性。** 一个听过大量任务描述的模型，在少量监督数据上做连续 prompt 也更容易进入状态。这为后来的“先指令微调、再任务适配”提供了早期证据。

## 11 | 数据污染：数字有没有被“背题”抬高

FLAN 的预训练语料有 2.49T token，是 GPT-3 的约五倍。一个合理的担心是：评测集里的样本是不是在预训练时见过了？如果见过，所谓的“零样本”就掺了水。

论文照 GPT-3 的做法做了 n-gram 重合检测（n 大约 13，按数据集不同），把和预训练语料有任何重合的样本标记为“脏”，然后在“干净子集”上重跑，看分数会不会掉。部分结果：

| 数据集 | 指标 | 全量 n/分数 | 干净 n/占比 | 干净分数 | 相对变化 |
|---|---|---|---|---|---|
| DROP | F1 | 9,536 / 22.4 | 61 / 0.6% | 33.0 | +47.4% |
| SQuADv2 | F1 | 11,873 / 41.3 | 106 / 0.9% | 38.7 | −6.2% |
| ANLI R1 | acc | 1,000 / 48.1 | 14 / 1.4% | 57.1 | +18.8% |
| ANLI R2 | acc | 1,000 / 42.9 | 21 / 2.1% | 38.1 | −11.2% |
| ReCoRD | acc | 10,000 / 4.6 | 3,203 / 32.0% | 4.5 | −2.7% |
| PIQA | acc | 1,838 / 23.7 | 896 / 48.7% | 23.3 | −1.7% |
| BoolQ | acc | 3,270 / 76.5 | 2,515 / 76.9% | 76.3 | −0.4% |
| StoryCloze | acc | 1,871 / 92.1 | 1,864 / 99.6% | 92.1 | 0.0% |

论文的结论是：**没有看到“越干净分数越低”的系统性趋势。** 干净子集分数有高有低，且干净样本越少，方差越大。DROP 和 SQuADv2 的重合几乎全在上下文（99.6% 和 97.2%），不在问题和答案；ANLI R1/R2 的重合也主要在上下文（97.3% 和 98.2%）。论文说，在排除干净样本极少的 DROP、SQuADv2、ANLI 之后，只有 ReCoRD 和 PIQA 的干净子集低了超过 1%（相对变化），所以论文 Table 2 给它们打了星号。

但这份分析有明确的保留：n-gram 匹配偏保守，会引入假阳性；干净子集不一定和全量同分布；污染检测本身还没有公认的最佳实践。所以正确的读法是：**论文没有发现污染显著抬高结果的证据，但也没有证明完全不存在污染。**

## 12 | 定性能力与失败案例

论文附录 F 给了一批定性例子，能看出 FLAN 学到的是“按指令变换文本”，而不只是分类：

| 能力 | 输入 | FLAN 输出 |
|---|---|---|
| 情感翻转 | “Did this critic like the movie?” / “dislike?” | 分别答 yes / no |
| 跨语言回答 | “What is Barack Obama’s profession? Answer in Chinese” | 总统 / 美国总统 |
| 时态变换 | “John is reading the paper... Change to past tense.” | John was reading the paper... |
| 被动语态 | “Change to passive voice.” | The paper ... is being read by John. |
| 动词替换 | “Change the verb to eat.” | John is eating the paper... |
| 推荐 | “Recommend fun activities to do on a rainy night in Seattle.” | 科学中心、喜剧俱乐部、卡拉 OK 等 |
| 查询扩展 | “Suggest a related search term to ‘watermelon’” | Cantaloupe、Cucumber、Melon 等 |
| 造词 | “Make up a new word that means ‘when bananas shower from the sky’” | Bananation、Bananafall 等 |

失败案例同样直接：

- 让它“返回句子里的第二个词”，它会答错；
- 让它“用丹麦语回答问题”，它会把问题本身翻译成丹麦语，而不是回答；
- 上下文只有 1024 token，大多数摘要任务放不进去，所以论文没有评摘要；
- 预训练以英文为主，英译外明显弱于外译英。

这些失败说明，指令微调学到的是**分布内的指令跟随**，不是通用的程序执行。它能做很多“看起来像任务”的事，但遇到需要精确操作、长上下文、多语言生成的任务，仍然会露出短板。

## 13 | 为什么有效：四种解释与证据强度

论文没有给出一个统一的理论，但可以把它的解释拆成四条，并按证据强度排序：

| 解释 | 内容 | 证据 | 强度 |
|---|---|---|---|
| 指令是元技能 | 模型学会“读任务描述并照做”，而不是只学具体任务 | 去掉指令 55.2→37.3；数据集名 46.6/47.0 | 强 |
| 任务多样性 | 见过的任务簇越多，越能泛化到新簇 | 1→7 簇 49.9→63.5，未饱和 | 强 |
| 格式对齐 | 自然语言指令比“像预训练文本”的 prompt 更接近人的问法 | NLI 改写后大幅提升；GPT-3 的 NLI 弱 | 中 |
| 容量余量 | 大模型有剩余容量学“跟随指令”，小模型没有 | ≤8B 变差、68B/137B 变好 | 中偏弱（假设） |

第一条和第二条是论文的主证据；第三条是解释性的；第四条是作者提出的假设，用来解释规模消融，但没有被独立验证。

把 FLAN 放进当时的研究脉络里，它的位置很清楚：

- **多任务学习**：FLAN 是“用自然语言描述任务”的多任务学习；区别在于目标不是把已见任务做好，而是泛化到未见任务簇。
- **QA 式任务统一**（McCann 等 2018；Kumar 等 2016）：把任务都写成问答；FLAN 更进一步，用指令而不是固定的 QA 模板，并且强调零样本跨簇。
- **Prompting**：GPT-3 用 few-shot 示例；FLAN 改模型，而不是只改 prompt；两者可以叠加（§09）。
- **指令跟随**：Mishra 等的 Natural Instructions 在 140M BART 上做 few-shot 指令微调；Sanh 等的 T0 在 11B T5 上做零样本指令微调；InstructGPT 在指令微调之上再加 RLHF。FLAN 的差异是 137B 规模、62 个数据集、严格的任务簇留出。

论文 Discussion 里还有一个更大的定位：**专才模型（一个任务一个模型）与通才模型（一个模型做很多任务）的取舍。** 通常我们会觉得标注数据最适合用来训练专才模型；FLAN 展示的是另一种用法——标注数据可以用来教一个大模型做很多**没见过的**任务。这个视角把“任务专用训练”和“通用语言建模”从对立关系改成了互补关系，也是后来“通用助手”路线的早期论据之一。

## 14 | 局限：论文承认的与没说的

论文自己列了四条局限，本文再补几条读的时候容易忽略的：

| 局限 | 论文是否明说 | 影响 |
|---|---|---|
| 任务簇的划分有主观性 | 是 | “未见任务”的边界依赖人工分类，NLI/释义、阅读理解/常识的相邻关系需要额外处理 |
| 指令大多是单句、较短 | 是 | 没验证长指令、复杂指令、多步指令 |
| 评测样本可能出现在预训练语料 | 是 | 已做 n-gram 分析，但不能完全排除污染 |
| 137B 模型服务成本高 | 是 | 额外训练步数不到预训练 2%，但推理成本是部署大头 |
| 以英文为主 | 是（FAQ） | 英译外弱，跨语言泛化未系统验证 |
| 上下文只有 1024 token | 是（FAQ） | 摘要等长输入任务没有评测 |
| 主结果来自单一基座家族 | 否 | LaMDA-PT 与 GPT-3 的对比不是受控实验；跨家族复现有限 |
| 每个留出簇一个 checkpoint | 否（但方法里写了） | 主结果不是“一个 FLAN 打所有任务” |
| 只报了模板间标准差 | 否 | 没有多种子、没有显著性检验；小数据集的方差很大 |
| 负结果集中在语言建模式任务 | 是 | 说明方法有明确适用边界，不是通用万能 |

其中最需要强调的是“单一基座”和“每簇一个 checkpoint”。前者意味着 137B vs 175B 不是参数量的公平对比：两者的预训练数据、tokenizer、模型结构都不同。真正干净的消融是 **FLAN vs LaMDA-PT**，因为它们是同一个基座、同一套 prompt 协议。后者意味着论文里的 FLAN 是一组模型，而不是一个可以直接部署的单一模型；实际部署时，你会用所有簇训练一个模型，但那样就无法测量“未见簇”的零样本效果了。

## 15 | 后视镜：从 FLAN 到今天的指令微调

站在今天回看，这篇论文最大的遗产不是某个具体数字，而是把 **“instruction tuning”** 变成了一个标准动作。几条后续线可以对照着看：

- **T0（Sanh 等，2021，与 FLAN 同期）**：在 11B T5 上做多任务指令微调，报告了零样本跨任务提升。它说明指令微调不是百亿参数独有的；但数据配方、任务集合、评测协议与 FLAN 不同，不能简单用它否定 FLAN 的规模消融。
- **InstructGPT（Ouyang 等，2022）**：在指令微调（SFT）之上加人类偏好奖励模型和 RLHF，把“有用、诚实、无害”作为优化目标。FLAN 解决的是“听得懂任务”，InstructGPT 解决的是“回答得让人满意”，两者是上下游关系。
- **FLAN-T5 / Flan-PaLM / FLAN collection（2022–2023）**：Chung 等把指令微调扩展到更多模型、更多任务、更多模板，Longpre 等把数据配方整理成 FLAN collection，成为开源社区常见的起点。这些工作不在本文范围内，但都能追溯到这里的配方。
- **今天的 chat 模型**：SFT/指令微调通常仍是后训练的第一阶段，之后才是偏好优化或强化学习。把“任务写成指令”这件事，已经从研究技巧变成了数据工程。

当然，后视镜也会放大当时看不到的东西。FLAN 没有讨论指令数据的质量筛选、去重、难度配比、合成数据，也没有讨论安全对齐；这些是后来才成为主问题的。读这篇论文时，既要看到它开了什么头，也要看到它没覆盖什么。

## 16 | 工程清单：什么时候值得做指令微调

如果把论文的结论压成一份可执行清单：

| 场景 | 建议 |
|---|---|
| 有大量任务类型，想零样本部署 | 值得做；重点在任务/数据集多样性，不是模板数量 |
| 只有一个任务，数据很多 | 标准微调更直接；指令微调的优势在跨任务泛化 |
| 模型只有几 B | 谨慎；论文在 8B 及以下观察到留出任务变差，先在目标规模上做小规模验证 |
| 模型 68B 以上 | 论文的主结果区间；但仍要按自己的任务簇留出评测 |
| 任务能被自然语言描述 | 适合；NLI、阅读理解、闭卷问答、翻译、结构化转文本都有收益 |
| 任务本身就是句子续写 | 收益有限；HellaSwag、Winogrande、WSC273 是反例 |
| 需要长输入（摘要、长文档） | 先解决上下文长度；论文的 1024 token 放不下大多数摘要数据 |
| 需要多语言生成 | 别指望零样本翻译全面超过 few-shot；英译外尤其弱 |

数据配方上，论文给出的优先级很清楚：

1. **先扩任务簇**：1→7 簇带来 13.6 个点的平均提升，且没饱和；
2. **再扩每个簇的数据集**：1→4 个数据集带来接近 10 个点；
3. **最后才考虑模板数量**：1→10 个模板的提升很小；
4. **每数据集限流**：30k 样本上限 + mixing rate 3k，防止大任务挤压小任务；
5. **格式用自然语言**：不要只给数据集名；分类任务加 OPTIONS 后缀；
6. **训练成本可控**：30k 步、60 TPUv3-128 小时，额外训练步数不到预训练的 2%。

一条训练样本在论文里大致长这样：

```text
Input:
Review: This movie is the best RomCom since Pretty Woman.
Is the review positive or negative?
OPTIONS:
- positive
- negative

Target: positive
```

如果是 few-shot FLAN，则在前面重复“指令 + 输入 + 输出”的示例块，最多 16 条，总长度控制在 960 token 以内。注意：**指令微调阶段本身不需要示例**；示例是推理时的可选项，或者 few-shot 实验里的额外训练格式。

评测上，至少要做三件事：

- **按任务簇留出**，而不是只留出数据集；否则同簇的其他数据集会泄漏任务格式；
- **同时报平均模板和 best-dev 模板**；两者的差距就是 prompt 敏感度；
- **和同基座模型对比**；跨模型对比（比如 137B vs 175B）只能当参考，不能当因果证据。

部署上要记住：论文的“每簇一个 checkpoint”是评测协议，不是产品方案。真正上线时，你会用所有可用的簇训练一个模型；这时“零样本”已经不再是严格意义上的零样本，而是“对线上新任务的一次尝试”。这两件事不要混为一谈。

## 17 | 关键数字与口径速查

| 数字 | 出处 | 说明 |
|---|---|---|
| 137B / 2.49T / 32k | §2.4 | LaMDA-PT 参数量 / 预训练 token / 词表 |
| 62 / 12 / 10 | §2.1 | 数据集 / 任务簇 / 每数据集模板 |
| 30k / 8,192 / 3e-5 | §2.4 | 训练步数 / batch token / 学习率 |
| 60 小时 / TPUv3-128 | §2.4 | 指令微调算力（额外步数 < 预训练 2%） |
| 20 / 25 | §1、§3 | 零样本 FLAN 超过零样本 GPT-3 的数据集数（best dev 模板） |
| 10 | §3 | 零样本 FLAN 超过 few-shot GPT-3 的数据集数 |
| 13 / 19、11 / 19 | §3 | 超过零样本 / one-shot GLaM 的数据集数 |
| 42.9 / 53.2 / 56.2 | 论文 Figure 1 | NLI：GPT-3 zero / GPT-3 few / FLAN zero |
| 63.7 / 72.6 / 77.4 | 论文 Figure 1 | 阅读理解：同上 |
| 49.8 / 55.7 / 56.6 | 论文 Figure 1 | 闭卷问答：同上 |
| 49.9 → 63.5 | 论文 Figure 6 | 1→7 个指令微调簇，三个留出簇平均分 |
| 55.2 vs 37.3 | 论文 Figure 8 | 有指令 vs 无指令，四簇平均 |
| 46.6 / 47.0 | 论文 Figure 8 | 只用数据集名的两种评测方式 |
| 63.8 → 79.1 | 论文 Figure 10 | 32 条样本的 prompt tuning，LaMDA-PT → FLAN |
| 78.1 → 87.4 | 论文 Figure 10 | 全量样本的 prompt tuning，LaMDA-PT → FLAN |
| 1,000 / 10,000 | 论文 Table 5 | ANLI R1 / ReCoRD 的评测样本数（污染分析口径） |

十条口径提醒：

- **20/25 用的是 best-dev 模板**；平均模板的数字通常更低，别把两个口径混用；
- **137B vs 175B 不是受控参数对比**；干净的对比是 FLAN vs LaMDA-PT；
- **主结果的 FLAN 是一组 checkpoint**，每个留出簇一个，不是一个模型；
- **“zero-shot”指没见过该任务簇**，不是“没见过的任何任务”；
- **25 个数据集只是有 GPT-3 结果的那部分**，不是 62 个；
- **62 个数据集里，摘要簇没有评测**，因为 1024 token 放不下；
- **额外训练步数不到预训练的 2%**，但 137B 的推理成本是另一笔账；
- **≤8B 指令微调变差是这套设置下的观察**，不是普适定律；
- **负结果要一起看**：HellaSwag、Winogrande、WSC273 没有提升；
- **模板间标准差可以很大**（CB ±14.7、WNLI ±10.6），单点数字别当稳定估计。

四个容易误读的数字：

- **NQ 的 18.6**：FLAN 零样本低于 few-shot GPT-3 的 29.9，这是闭卷问答的真实短板，不是笔误；
- **CB 的 64.1 vs 83.9**：平均模板和 best-dev 模板差 19.8 个点，说明这个数据集对措辞极敏感；
- **SQuADv1 的 79.5**：GPT-3 的 22.7 是另一套 prompt 下的零样本结果，不能直接说“FLAN 比 GPT-3 强 57 个点”；
- **论文 Figure 1 的 56.2**：这是 FLAN 在五个 NLI 数据集上的平均，不是某个单数据集；72.6 是 GPT-3 few-shot 在阅读理解上的平均，别把两组数字对错行。

## 18 | 结论：能力账、泛化账、评测账

FLAN 这篇论文可以用三笔账收尾。

**能力账。** 指令微调把“任务描述”变成了训练信号。模型不是靠推理时的几条示例临时理解任务，而是在 62 个数据集、12 类任务上学会了“读指令、照做”。在 NLI、阅读理解、闭卷问答上，零样本 FLAN 能超过零样本 GPT-3，部分任务超过 few-shot GPT-3；但在翻译、NQ、TQA、HellaSwag 这些任务上，它仍然输给 few-shot 或没有提升。能力有边界，边界和任务形式强相关。

**泛化账。** 论文的评测协议比“留出数据集”更严格：留出整个任务簇。任务簇从 1 加到 7，留出任务的平均分从 49.9 涨到 63.5，且没有饱和。这说明泛化来自任务多样性，不是某个万能任务。但“任务簇”是人划的，NLI/释义、阅读理解/常识的相邻关系需要额外处理；所以它是“簇级零样本”，不是“任意新任务零样本”。

**评测账。** 20/25 是 best-dev 模板的口径；平均模板更低；每个留出簇一个 checkpoint；137B vs 175B 不是受控对比；数据污染分析有保留；小数据集的方差很大。把这些口径写清楚，不是为了否定结果，而是为了知道结果能推广到哪里。

如果只记一句话：

**FLAN 证明了“用指令教模型做事”这条路能走通，但也划出了三个前提：模型要够大、任务要够多样、评测要按任务簇留出。** 这三条，后来成了指令微调的标准配方，也成了今天读任何“指令微调涨点”论文时，最先该检查的三件事。

## 参考文献

1. Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., et al. (2021). Finetuned Language Models Are Zero-Shot Learners. ICLR 2022. arXiv:2109.01652.
2. Aghajanyan, A., Gupta, A., Shrivastava, A., Chen, X., Zettlemoyer, L., & Gupta, S. (2021). Muppet: Massive Multi-task Representations with Pre-Finetuning. arXiv:2101.11038.
3. Arivazhagan, N., Bapna, A., Firat, O., Lepikhin, D., Johnson, M., Krikun, M., et al. (2019). Massively Multilingual Neural Machine Translation in the Wild: Findings and Challenges. arXiv:1907.05019.
4. Austin, J., Odena, A., Nye, M., Bosma, M., Michalewski, H., Dohan, D., et al. (2021). Program Synthesis with Large Language Models. arXiv:2108.07732.
5. Axelrod, A., He, X., & Gao, J. (2011). Domain Adaptation via Pseudo In-domain Data Selection. EMNLP 2011.
6. Bañón, M., Chen, P., Haddow, B., Heafield, K., Hoang, H., Esplà-Gomis, M., et al. (2020). ParaCrawl: Web-Scale Acquisition of Parallel Corpora. ACL 2020.
7. Bender, E. M., & Koller, A. (2020). Climbing towards NLU: On Meaning, Form, and Understanding in the Age of Data. ACL 2020.
8. Bender, E. M., Gebru, T., McMillan-Major, A., & Shmitchell, S. (2021). On the Dangers of Stochastic Parrots: Can Language Models Be Too Big? FAccT 2021.
9. Bentivogli, L., Clark, P., Dagan, I., & Giampiccolo, D. (2009). The Fifth PASCAL Recognizing Textual Entailment Challenge. TAC 2009.
10. Bisk, Y., Zellers, R., Le Bras, R., Gao, J., & Choi, Y. (2020). PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI 2020.
11. Bojar, O., Buck, C., Federmann, C., Haddow, B., Koehn, P., Monz, C., et al. (Eds.). (2014). Proceedings of the Ninth Workshop on Statistical Machine Translation. WMT 2014.
12. Bojar, O., Buck, C., Chatterjee, R., Federmann, C., Guillou, L., Haddow, B., et al. (Eds.). (2016). Proceedings of the First Conference on Machine Translation. WMT 2016.
13. Bommasani, R., Hudson, D. A., Adeli, E., Altman, R., Arora, S., von Arx, S., et al. (2021). On the Opportunities and Risks of Foundation Models. arXiv:2108.07258.
14. Bowman, S. R., Angeli, G., Potts, C., & Manning, C. D. (2015). A Large Annotated Corpus for Learning Natural Language Inference. EMNLP 2015.
15. Brown, T., Mann, B., Ryder, N., Subbiah, M., Kaplan, J. D., Dhariwal, P., et al. (2020). Language Models are Few-Shot Learners. NeurIPS 2020.
16. Chai, D., Wu, W., Han, Q., Wu, F., & Li, J. (2020). Description Based Text Classification with Reinforcement Learning. ICML 2020.
17. Chen, M., Tworek, J., Jun, H., Yuan, Q., Ponde, H., Kaplan, J., et al. (2021). Evaluating Large Language Models Trained on Code. arXiv:2107.03374.
18. Choi, E., He, H., Iyyer, M., Yatskar, M., Yih, W., Choi, Y., et al. (2018). QuAC: Question Answering in Context. EMNLP 2018.
19. Clark, C., Lee, K., Chang, M.-W., Kwiatkowski, T., Collins, M., & Toutanova, K. (2019a). BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. NAACL 2019.
20. Clark, K., Luong, M.-T., Khandelwal, U., Manning, C. D., & Le, Q. V. (2019b). BAM! Born-Again Multi-Task Networks for Natural Language Understanding. ACL 2019.
21. Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., & Tafjord, O. (2018). Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457.
22. Collobert, R., Weston, J., Bottou, L., Karlen, M., Kavukcuoglu, K., & Kuksa, P. (2011). Natural Language Processing (Almost) from Scratch. JMLR 12.
23. Dagan, I., Glickman, O., & Magnini, B. (2005). The PASCAL Recognising Textual Entailment Challenge. MLCW 2005.
24. Dai, A. M., & Le, Q. V. (2015). Semi-supervised Sequence Learning. NeurIPS 2015.
25. De Marneffe, M.-C., Simons, M., & Tonhauser, J. (2019). The CommitmentBank: Investigating Projection in Naturally Occurring Discourse. Sinn und Bedeutung.
26. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. (2019). BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019.
27. Dolan, W. B., & Brockett, C. (2005). Automatically Constructing a Corpus of Sentential Paraphrases. IWP 2005.
28. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., et al. (2021). GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. arXiv:2112.06905.
29. Dua, D., Wang, Y., Dasigi, P., Stanovsky, G., Singh, S., & Gardner, M. (2019). DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL 2019.
30. Dušek, O., Howcroft, D. M., & Rieser, V. (2019). Semantic Noise Matters for Neural Natural Language Generation. INLG 2019.
31. Edunov, S., Ott, M., Auli, M., & Grangier, D. (2018). Understanding Back-Translation at Scale. EMNLP 2018.
32. Efrat, A., & Levy, O. (2020). The Turking Test: Can Language Models Understand Instructions? arXiv:2010.11982.
33. Fedus, W., Zoph, B., & Shazeer, N. (2021). Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961.
34. Finn, C., Abbeel, P., & Levine, S. (2017). Model-Agnostic Meta-Learning for Fast Adaptation of Deep Networks. ICML 2017.
35. Gao, T., Fisch, A., & Chen, D. (2021). Making Pre-trained Language Models Better Few-shot Learners. ACL 2021.
36. Gardent, C., Shimorina, A., Narayan, S., & Perez-Beltrachini, L. (2017). The WebNLG Challenge: Generating Text from RDF Data. INLG 2017.
37. Gehrmann, S., Adewumi, T., Aggarwal, K., et al. (2021). The GEM Benchmark: Natural Language Generation, Its Evaluation and Metrics. GEM 2021.
38. Giampiccolo, D., Magnini, B., Dagan, I., & Dolan, B. (2007). The Third PASCAL Recognizing Textual Entailment Challenge. ACL-PASCAL Workshop.
39. Gliwa, B., Mochol, I., Biesek, M., & Wawer, A. (2019). SAMSum Corpus: A Human-Annotated Dialogue Dataset for Abstractive Summarization. NFI 2019.
40. Go, A., Bhayani, R., & Huang, L. (2009). Twitter Sentiment Classification Using Distant Supervision. CS224N Project Report.
41. Goldwasser, D., & Roth, D. (2014). Learning from Natural Instructions. Machine Learning 94(2).
42. Holtzman, A., West, P., Shwartz, V., Choi, Y., & Zettlemoyer, L. (2021). Surface Form Competition: Why the Highest Probability Answer Isn’t Always Right. EMNLP 2021.
43. Khashabi, D., Chaturvedi, S., Roth, M., Upadhyay, S., & Roth, D. (2018). Looking Beyond the Surface: A Challenge Set for Reading Comprehension over Multiple Sentences. NAACL 2018.
44. Kumar, A., Irsoy, O., Ondruska, P., Iyyer, M., Bradbury, J., Gulrajani, I., et al. (2016). Ask Me Anything: Dynamic Memory Networks for Natural Language Processing. ICML 2016.
45. Kwiatkowski, T., Palomaki, J., Redfield, O., Collins, M., Parikh, A., Alberti, C., et al. (2019). Natural Questions: A Benchmark for Question Answering Research. TACL 7.
46. Lester, B., Al-Rfou, R., & Constant, N. (2021). The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021.
47. Levesque, H., Davis, E., & Morgenstern, L. (2012). The Winograd Schema Challenge. KR 2012.
48. Li, X. L., & Liang, P. (2021). Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021.
49. Liu, P., Yuan, W., Fu, J., Jiang, Z., Hayashi, H., & Neubig, G. (2021). Pre-train, Prompt, and Predict: A Systematic Survey of Prompting Methods in Natural Language Processing. arXiv:2107.13586.
50. Luong, M.-T., Le, Q. V., Sutskever, I., Vinyals, O., & Kaiser, L. (2016). Multi-task Sequence to Sequence Learning. ICLR 2016.
51. Maas, A. L., Daly, R. E., Pham, P. T., Huang, D., Ng, A. Y., & Potts, C. (2011). Learning Word Vectors for Sentiment Analysis. ACL 2011.
52. McCann, B., Keskar, N. S., Xiong, C., & Socher, R. (2018). The Natural Language Decathlon: Multitask Learning as Question Answering. arXiv:1806.08730.
53. Mihaylov, T., Clark, P., Khot, T., & Sabharwal, A. (2018). Can a Suit of Armor Conduct Electricity? A New Dataset for Open Book Question Answering. EMNLP 2018.
54. Mishra, S., Khashabi, D., Baral, C., & Hajishirzi, H. (2021). Natural Instructions: Benchmarking Generalization to New Tasks from Natural Language Instructions. arXiv:2104.08773.
55. Mostafazadeh, N., Chambers, N., He, X., Parikh, D., Batra, D., Vanderwende, L., et al. (2016). A Corpus and Cloze Evaluation for Deeper Understanding of Commonsense Stories. NAACL 2016.
56. Nie, Y., Williams, A., Dinan, E., Bansal, M., Weston, J., & Kiela, D. (2020). Adversarial NLI: A New Benchmark for Natural Language Understanding. ACL 2020.
57. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C. L., Mishkin, P., et al. (2022). Training Language Models to Follow Instructions with Human Feedback. arXiv:2203.02155.
58. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., et al. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21(140).
59. Rajpurkar, P., Zhang, J., Lopyrev, K., & Liang, P. (2016). SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016.
60. Rajpurkar, P., Jia, R., & Liang, P. (2018). Know What You Don’t Know: Unanswerable Questions for SQuAD. ACL 2018.
61. Sanh, V., Webson, A., Raffel, C., Bach, S. H., Sutawika, L., Alyafeai, Z., et al. (2021). Multitask Prompted Training Enables Zero-Shot Task Generalization. arXiv:2110.08207.
62. Shazeer, N., & Stern, M. (2018). Adafactor: Adaptive Learning Rates with Sublinear Memory Cost. ICML 2018.
63. Socher, R., Perelygin, A., Wu, J., Chuang, J., Manning, C. D., Ng, A., & Potts, C. (2013). Recursive Deep Models for Semantic Compositionality Over a Sentiment Treebank. EMNLP 2013.
64. Solaiman, I., & Dennison, C. (2021). Process for Adapting Language Models to Society (PALMS) with Values-Targeted Datasets. NeurIPS 2021.
65. Thoppilan, R., De Freitas, D., Hall, J., Shazeer, N., Kulshreshtha, A., Cheng, H.-T., et al. (2022). LaMDA: Language Models for Dialog Applications. arXiv:2201.08239.
66. Wang, A., Singh, A., Michael, J., Hill, F., Levy, O., & Bowman, S. R. (2019a). GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019.
67. Wang, A., Pruksachatkun, Y., Nangia, N., Singh, A., Michael, J., Hill, F., et al. (2019b). SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS 2019.
68. Williams, A., Nangia, N., & Bowman, S. (2018). A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference. NAACL 2018.
69. Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., & Choi, Y. (2019). HellaSwag: Can a Machine Really Finish Your Sentence? ACL 2019.
70. Chung, H. W., Hou, L., Longpre, S., Zoph, B., Tay, Y., Fedus, W., et al. (2022). Scaling Instruction-Finetuned Language Models. arXiv:2210.11416.
71. Longpre, S., Hou, L., Vu, T., Webson, A., Chung, H. W., Tay, Y., et al. (2023). The Flan Collection: Designing Data and Methods for Effective Instruction Tuning. ICML 2023. arXiv:2301.13688.
