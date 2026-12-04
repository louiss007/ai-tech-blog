# GPT-3 论文精读：不更新参数，模型如何学会新任务

> 逐节拆解 2020 年 OpenAI 论文 Language Models are Few-Shot Learners
>
> 适合读者：用过 GPT 系列，想弄清“上下文学习”到底做了什么、边界在哪的人

2020 年 5 月，OpenAI 发布 GPT-3。大多数人先记住的是 175B 这个数字，以及“AI 写文章”的演示。

论文想证明的其实不是“大”。它的标题是 Language Models are Few-Shot Learners，核心问题是：一个自回归语言模型，能不能不更新任何参数，只靠上下文里的任务描述和几个示例，就完成新任务？

论文的答案是“能，但不均匀”：few-shot 在 TriviaQA、CoQA、LAMBADA 上超过或接近微调 SOTA；在 WiC、ANLI、DROP、RACE 上仍然接近随机或远远落后；同时还有数据污染、偏见、能耗和滥用风险。

这篇精读按论文结构走：问题、四种设置、模型与数据、评测协议、各类任务、污染、局限、影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Language Models are Few-Shot Learners |
| 作者 | Tom B. Brown 等 31 人 |
| 机构 | OpenAI |
| 发表 | 2020 年 5 月 arXiv；NeurIPS 2020 |
| 模型 | 8 个尺寸，125M–175B；最大 96 层，d_model 12288 |
| 数据 | 300B token：过滤后的 Common Crawl + WebText2 + Books1/2 + Wikipedia |
| 训练 | 约 3.14E23 FLOPs，3640 PF-days；V100 集群 |
| 评测 | 42 个 accuracy 指标；zero / one / few-shot；不更新参数 |

论文的一句话结论是：

**一个 175B 的自回归语言模型，不做梯度更新，只靠上下文里的任务描述和少量示例，就能在很多 NLP 任务上达到或接近微调系统的水平；但能力分布极不均匀，而且伴随污染、偏见与滥用风险。**

三个关键数字：

- 175B 参数、300B token、2048 上下文；
- TriviaQA few-shot 71.2，超过 RAG 的 68.0；CoQA 85.0 F1；LAMBADA 86.4；
- 人类识别 175B 生成新闻的准确率 52%，随机是 50%。

## 01 | 问题：微调范式卡在哪

GPT-1 和 BERT 时代的范式是“预训练 + 微调”。GPT-2 试过零样本，但下游任务差距很大；GPT-3 把这条路再往前推一步：不微调，只给上下文。这个范式有效，但论文认为它有三重限制。

第一，数据瓶颈。每个新任务都需要几千到几万条标注；任务类型是开放的，不可能为每一种都收集大规模监督数据。

第二，虚假相关。模型越大，越容易吸收训练分布里的窄特征；微调后可能在同分布测试集上很好，换一个分布就崩。论文引用了一些 OOD 研究，说明这种泛化差距可能被 benchmark 分数掩盖。

第三，人类不是这样学的。人做新任务，通常只需要一句说明，或者几个例子；不需要几千条标注，也不需要改一次“参数”。

论文用 meta-learning 的框架来描述这件事：外层循环是无监督预训练，通过 SGD 学出一套技能；内层循环是前向传播，根据上下文里的示例快速适应当前任务。论文把内层叫 in-context learning。

![四种设置：从微调到上下文学习](images/fig01-settings.png)

*图 1：fine-tuning 更新参数；zero / one / few-shot 只做前向传播，任务由上下文指定。*

这个框架有一个重要前提：如果语言模型在预训练中见过足够多的“任务演示”，它就可能学会“看几个例子就会做”的能力。互联网文本里本来就有翻译、问答、摘要、算术的演示；模型为了预测下一个 token，可能顺便学会了这些任务。

论文还讨论了 scaling 假设：此前的工作发现，验证损失随模型规模呈幂律下降；如果 in-context learning 也随规模提升，那么“更大的模型 + 更好的上下文”可能就是一条通用路线。GPT-3 就是对这个假设的直接测试。

需要澄清一个术语：这里的 zero-shot 不是“没有任何任务信息”。它通常仍有自然语言任务描述，只是没有示例；真正“裸”的 zero-shot 很少。论文自己也指出，这个术语有歧义，所以用 in-context learning 来统称内层适应。

## 02 | 四种设置：fine-tuning、zero-shot、one-shot、few-shot

论文把评测分成四种设置：

| 设置 | 更新参数 | 上下文里给什么 |
|---|---|---|
| Fine-tuning | 是 | 任务数据，通常几千到几万条 |
| Few-shot | 否 | 任务描述 + 10–100 个示例 |
| One-shot | 否 | 任务描述 + 1 个示例 |
| Zero-shot | 否 | 只有任务描述 |

几个细节：

- GPT-3 没有做 fine-tuning；它只作为参照，说明“不更新参数”离微调还有多远；
- few-shot 的 K 受 2048 上下文限制，通常是 10–100；示例从训练集随机抽取；
- LAMBADA 和 StoryCloze 没有训练集，示例从 dev 集抽；Winograd 只有一个数据集，示例直接从它抽；
- 所有模型用同一条 prompt 格式，没有针对模型大小做 prompt 调优。

论文对“公平性”很谨慎。zero-shot 可能对模型不公平，因为有些任务的输出格式很难只靠一句话猜出来；one-shot 最接近人类被交代任务的方式；few-shot 的数字最好看，但它和 fine-tuning 不是同一个比较维度：一个更新参数，一个只改上下文。

一个翻译 prompt 长这样：

```text
Translate English to French:
sea otter => loutre de mer
peppermint => menthe poivrée
plush giraffe => girafe peluche
cheese =>
```

注意，任务格式是手写的。“few-shot”不等于“自动学会任务”；它仍然依赖人设计的 prompt、示例选择和顺序。论文没有系统研究 prompt 敏感性，这是后来工作补上的。

## 03 | 模型：8 个尺寸，最大 175B

GPT-3 训练了 8 个尺寸，参数量从 125M 到 175B：

| 模型 | 参数量 | 层数 |
|---|---|---|
| GPT-3 Small | 125M | 12 |
| GPT-3 Medium | 350M | 24 |
| GPT-3 Large | 760M | 24 |
| GPT-3 XL | 1.3B | 24 |
| GPT-3 2.7B | 2.7B | 32 |
| GPT-3 6.7B | 6.7B | 32 |
| GPT-3 13B | 13B | 40 |
| GPT-3 175B | 175B | 96 |

最大的 175B 模型是 96 层、d_model 12288、96 个注意力头、每个头 128 维；上下文 2048，前馈层是 4 倍宽。架构基本沿用 GPT-2：pre-LN、改进初始化、可逆 tokenization；区别是在 Transformer 层里交替使用 dense 和 locally banded sparse attention，思路来自 Sparse Transformer。

为什么要训 8 个尺寸？因为论文想同时验证两件事：验证损失是否仍随规模呈幂律下降；下游 few-shot 表现是否也随规模平滑提升。前者对应 scaling law，后者对应 in-context learning。

论文的 Figure 1.2 还给了一个更细的观察：模型越大，in-context learning 曲线越陡。同样的示例数量，175B 比 13B、1.3B 提升更多；这说明大模型不仅“知道得更多”，也更会利用上下文里的信息。Figure 1.3 把 42 个基准聚在一起，结论相同：zero-shot 随规模稳定提升，few-shot 提升更快。

175B 的规模大约是 GPT-2 1.5B 的 100 倍，也是此前非稀疏语言模型的 10 倍。训练计算量约 3.14E23 FLOPs，折合 3640 PF-days；论文用 V100 集群，结合模型并行和流水线并行完成训练。

![8 个尺寸：few-shot 随规模提升](images/fig02-scaling.png)

*图 2：LAMBADA、TriviaQA、2 位数加法都随规模提升；算术在 175B 出现跃迁。*

## 04 | 数据与训练：300B token 怎么来

GPT-3 的训练集是混合的，不是单一语料：

| 数据 | token | 权重 |
|---|---|---|
| Common Crawl（过滤后） | 410B | 60% |
| WebText2 | 19B | 22% |
| Books1 | 12B | 8% |
| Books2 | 55B | 8% |
| Wikipedia | 3B | 3% |

训练总量是 300B token。注意，采样权重和数据集大小不成比例：高质量数据会被重复采样。按论文给出的 epochs，Common Crawl 约 0.44 遍，WebText2 约 2.9 遍，Books1 约 1.9 遍，Books2 约 0.43 遍，Wikipedia 约 3.4 遍。论文明确说，这是用少量过拟合换更高质量的训练信号。

Common Crawl 的处理分三步：

- 质量过滤：用 WebText、Wikipedia、Books 作为正例，训练一个分类器区分高质量和原始网页；用 Pareto 分布采样，α=9，既保留高分文档，也保留少量分布外文档；
- 模糊去重：用 MinHashLSH 在文档级和数据集级去重，去掉约 10% 的数据；同时把 WebText 从 Common Crawl 里移除；
- 去除 benchmark 重叠：用 13-gram 重叠删掉可能泄漏的文本。这一步有一个 bug：过滤对长文档（比如书）失效，导致部分污染残留；因为重新训练成本太高，论文选择保留模型并分析影响。

训练细节：

- Adam，β1=0.9，β2=0.95，ε=1E-8；梯度裁剪 1.0；
- 学习率余弦衰减到 10%，在 260B token 内完成，之后保持 10%；前 375M token 线性 warmup；
- batch size 从 32K token 逐步升到 3.2M，在 4–12B token 内完成；
- weight decay 0.1；所有模型训练 300B token。

论文还报告了一个漂亮的 scaling 结果：验证损失随计算量呈幂律下降，拟合式约为 L = 2.57 × C^(-0.048)；比此前工作多外推两个数量级，只有轻微偏离。这说明“继续放大”在当时仍然有明确收益。

论文还比较了训练损失和验证损失：随着模型变大、训练变长，两者的差距只略微扩大；175B 相对一个去重后的验证集也没有明显过拟合。论文据此认为，差距更多来自数据难度，而不是模型在背训练集。

## 05 | 评测协议：任务怎么写成文本

GPT-3 的评测不是“给一个任务头”，而是把任务写成文本。论文的处理方式值得单独看，因为它决定了数字怎么读。

- 示例数量 K 从 0 到上下文能容纳的最大值；大多数任务在 10–100 之间；
- 多选题：给每个选项算 token 似然，按 token 数归一化；对 ARC、OpenBookQA、RACE，还会用无条件概率 P(completion) / P(completion | answer_context) 再归一化一次，answer_context 是“Answer: ”或“A: ”；
- 二分类：把选项改写成“True / False”，当成多选题处理；有些任务也会换成更有语义的标签；
- 自由生成：beam search，beam=4，length penalty=0.6；按任务用 F1、BLEU 或 exact match；
- SuperGLUE 每个任务用 32 个示例，8 个任务共 256 个；
- 有公开测试集就用测试集，否则用 dev；SuperGLUE、TriviaQA、PiQA 等提交测试服务器；部分数据集只报告 200B few-shot 结果。

附录 G 给出了每个任务的 prompt 模板，附录 H 给出了 8 个模型在所有任务上的完整结果；论文的评测是可复现的，但也高度依赖这些手工格式。

这些细节会显著影响分数。比如 LAMBADA 的 few-shot 之所以能从 76.2 提到 86.4，很大程度是因为把任务改成了“填空”格式，让模型知道“只要一个词”；这不是模型突然变聪明，而是 prompt 把任务定义清楚了。

## 06 | 语言建模与完形填空：LAMBADA 大幅提升

先看传统语言建模和完形填空：

| 任务（设置） | GPT-3 | 此前 SOTA |
|---|---|---|
| PTB 困惑度（zero-shot） | 20.5 | 35.8 |
| LAMBADA 准确率（few-shot） | 86.4 | 68.0 |
| StoryCloze 准确率（few-shot） | 87.7 | 91.8 |
| HellaSwag 准确率（few-shot） | 79.3 | 85.6 |

LAMBADA 是最亮眼的结果：zero-shot 76.2，one-shot 72.5，few-shot 86.4；困惑度从 zero-shot 的 3.00 降到 few-shot 的 1.92。few-shot 比此前 SOTA 高 18 个点以上。

但 one-shot 反而比 zero-shot 低，这说明模型需要“几个示例”才能识别出“填空只要一个词”的格式；一个示例还不够。论文把这个现象归因于任务格式的识别，而不是知识本身。

StoryCloze 和 HellaSwag 仍然低于 SOTA：87.7 对 91.8，79.3 对 85.6。也就是说，GPT-3 在“补全一个段落/选择故事结尾”上很强，但没有全面超过专门微调的模型。

这里有一个重要的口径：论文没有报告 WikiText-103 等语言建模数据集，因为这些数据几乎完全在训练集里；PTB 受影响较小，所以被选为主要语言建模基准。这个选择本身，就是数据污染问题的体现。

## 07 | 闭卷问答：TriviaQA 超过 RAG

闭卷问答（closed-book QA）是不给检索文档，直接靠参数里的知识回答。结果如下：

| 数据集 | few-shot | 此前最好 |
|---|---|---|
| TriviaQA | 71.2 | 68.0（RAG） |
| WebQS | 41.5 | 45.5（RAG） |
| Natural Questions | 29.9 | 44.5（RAG） |

三个数据集的 zero / one / few-shot 分别是：

- TriviaQA：64.3 / 68.0 / 71.2；
- WebQS：14.4 / 25.3 / 41.5；
- NQ：14.6 / 23.0 / 29.9。

TriviaQA 的 few-shot 71.2 超过 RAG 的 68.0；one-shot 68.0 与 RAG 打平。这是论文里最常被引用的结果之一：不检索、不微调，只靠参数知识和 64 个示例，就能在 TriviaQA 上超过一个带检索的微调系统。

但要看清比较口径：RAG 是 open-book，带一个 15.3B 参数的稠密向量索引；GPT-3 是 closed-book，没有外部文档。论文把 closed-book 称为更严格的设置。WebQS 和 NQ 上 GPT-3 仍明显落后，论文的解释是分布偏移和细粒度知识：NQ 的问题更偏向 Wikipedia 里的冷知识，正好考验参数容量和预训练分布。

## 08 | 翻译与 Winograd：非英语方向是短板

翻译结果（BLEU）：

| 方向 | few-shot | 无监督 NMT 最好 |
|---|---|---|
| En→Fr | 32.6 | 37.5（MASS） |
| Fr→En | 39.2 | 34.9（MASS） |
| En→De | 29.7 | 28.3（MASS） |
| De→En | 40.6 | 35.2（MASS） |
| En→Ro | 21.0 | 35.2（MASS） |
| Ro→En | 39.5 | 33.1（MASS） |

几个观察：

- 翻译成英语（Fr→En、De→En、Ro→En）明显强于从英语翻出；few-shot 比此前无监督 NMT 高约 5 BLEU；
- 从英语翻出仍然弱：En→Fr 32.6 对监督 SOTA 45.6；En→De 29.7 对 41.2；
- En→Ro 是明显异常：21.0 对无监督 NMT 的 35.2，差 10 BLEU 以上；论文怀疑是 GPT-2 的 byte-level BPE 几乎只为英语设计，罗马尼亚语的切分效率低；
- 论文谨慎地指出，Fr→En 39.2、De→En 40.6 虽然高于它找到的监督 SOTA（35.0、40.2），但由于不熟悉相关文献，不能确定这就是真实 SOTA。

Winograd 的结果更克制：

| 任务 | few-shot | 此前 SOTA |
|---|---|---|
| Winograd | 88.6 | 90.1 |
| Winogrande XL | 77.7 | 84.6 |

Winograd 上 zero / one / few 分别是 88.3 / 89.7 / 88.6，几乎没有 in-context learning 的增益；Winogrande 上 70.2 / 73.2 / 77.7，随规模提升，但仍比 SOTA 低 7 个点，离人类 94.0 更远。Winograd 的结果还带污染星号：训练集里有 132 个 schema。

## 09 | 常识、阅读理解、SuperGLUE、NLI：能力不均匀

常识推理：

| 任务 | few-shot | 此前 SOTA |
|---|---|---|
| PIQA | 82.8 | 79.4 |
| ARC Easy | 70.1 | 92.0 |
| ARC Challenge | 51.5 | 78.5 |
| OpenBookQA | 65.4 | 87.2 |

PIQA 超过 SOTA，但带污染星号；ARC 和 OpenBookQA 仍差很远。论文的结论是：GPT-3 在物理常识上有一定能力，但离专门系统还有明显距离。

阅读理解：

| 任务 | few-shot | 此前 SOTA |
|---|---|---|
| CoQA | 85.0 | 90.7 |
| DROP | 36.5 | 89.1 |
| QuAC | 44.3 | 74.4 |
| SQuADv2 | 69.8 | 93.0 |
| RACE-h | 46.8 | 90.0 |

CoQA 是最接近的：85.0 F1，离人类基线只差 3 个点；SQuADv2 的 few-shot 比 zero-shot 提升约 10 F1（59.5 → 69.8），说明示例确实有用。但 DROP（离散推理）、QuAC（对话式问答）、RACE（考试阅读）仍然差 30 个点以上，DROP 甚至差 50 多个点。从这几项看，GPT-3 在对话式、生成式任务上更接近人类，在需要精确抽取或多步推理的任务上更弱。

SuperGLUE：

| 任务 | few-shot | 微调 BERT-L |
|---|---|---|
| 平均分 | 71.8 | 69.0 |
| WiC | 49.4 | 69.6 |
| RTE | 69.0 | 71.7 |
| CB | 75.6 | 83.6 |
| BoolQ | 76.4 | 77.4 |
| COPA | 92.0 | 75.7 |
| WSC | 80.1 | 64.6 |

GPT-3 的 SuperGLUE 平均分 71.8，超过微调 BERT-Large 的 69.0，但离 SOTA 89.0 还很远。它在 COPA、WSC 上明显更好，在 WiC、CB、RTE 上更差；论文说它在 8 个任务中的 4 个超过 BERT-L，在 2 个任务上接近 11B 微调模型的 SOTA。论文还发现，每个任务不到 8 个示例时，GPT-3 的 SuperGLUE 平均分就已经超过微调 BERT-Large。

模式很清楚：凡是需要“比较两句话”的任务，GPT-3 都弱。WiC 是判断同一个词在两个句子里是否同义，49.4 基本是随机；ANLI 是对抗性 NLI，R1/R2 上所有模型都接近 33% 的随机；R3 上 175B 也只有 40.1，SOTA 是 48。RTE 的 few-shot 69.0 接近 BERT-L 的 71.7；zero/one-shot 下则明显更低。

论文对这一点的解释是架构限制：GPT-3 是纯自回归模型，没有双向编码，也没有去噪目标；需要回读、比较、双向理解的任务会吃亏。论文明确说，双向大模型或 encoder-decoder 在规模上做 few-shot，是值得探索的方向。

![任务光谱：有的超过微调，有的接近随机](images/fig03-task-spectrum.png)

*图 3：强项集中在语言建模、闭卷问答、翻译成英语；弱项集中在比较类、精确抽取类任务。*

## 10 | 合成任务与新闻生成：会算术，也会露馅

论文设计了一组“合成任务”，专门测“现场推理”和“模式适应”，而不是记忆。

算术（准确率）：

| 任务 | few-shot | zero-shot |
|---|---|---|
| 2 位数加法 | 100.0 | 76.9 |
| 2 位数减法 | 98.9 | 58.0 |
| 3 位数加法 | 80.4 | 34.2 |
| 3 位数减法 | 94.2 | 48.3 |
| 4 位数加法 | 25.5 | 7.5 |
| 4 位数减法 | 26.8 | 0.7 |
| 2 位数乘法 | 29.2 | 19.8 |
| 3 个 1 位数复合运算 | 21.3 | 9.8 |

几个关键点：

- 2 位数加减几乎满分；3 位数仍可做；4–5 位数迅速退化；
- 13B 模型做 2 位数加减只有约一半正确，其他运算低于 10%；175B 出现明显跃迁；
- one-shot 和 zero-shot 都明显差于 few-shot，说明“识别任务格式”本身需要示例；
- 论文检查了记忆：2,000 道 3 位数加法里只有 7 道在训练集中出现（0.8%），2,000 道减法里只有 2 道（0.1%）；错误模式更像“忘记进位”，不像查表。

字谜任务更能说明问题：

| 任务 | few-shot | 说明 |
|---|---|---|
| 随机插入字符 | 67.2 | 去掉插入的字符 |
| 循环移位 | 38.6 | 还原字母顺序 |
| 首尾固定字谜 | 15.1 | 只固定首尾字母 |
| 首尾两字固定字谜 | 39.7 | 固定首尾两个字母 |
| 反转单词 | 0.44 | 没有模型能做好 |

BPE 把单词切成子词，模型看到的是“片段”，不是字符；所以字谜任务要求它做字符级操作，难度很高。one-shot 明显更差，说明这类任务确实需要“从示例里学规则”，而不是预训练里见过。

SAT 类比题：few-shot 65.2，one-shot 59.1，zero-shot 53.7；美国大学生平均 57，随机 20。这个结果说明模型能在一定程度上做关系映射，但离稳定推理还远。

新闻生成是论文最出圈的定性结果。论文从 newser.com 选 25 篇文章，让不同尺寸的模型根据标题和副标题续写约 200 词；然后让约 80 名美国被试判断“哪篇是人写的”。

| 模型 | 人类识别准确率 | 说明 |
|---|---|---|
| 控制模型（故意写差） | 86% | 很容易识别 |
| GPT-3 125M | 76% | 小模型仍有明显破绽 |
| GPT-3 175B | 52% | 随机是 50% |

在 500 词的 Reuters 新闻上，控制模型 88%，175B 仍然是 52%。模型越大，人花的时间越多，准确率反而越低。论文还给了两个例子：一篇关于联合卫理公会分裂的新闻，只有 12% 的人识别出是模型写的；一篇关于 Joaquin Phoenix 穿西装的新闻，61% 的人识别出。前者说明模型能模仿事实性报道的结构，后者说明它在具体事实和语气上仍会露馅。

![人类已经分不清 175B 写的新闻](images/fig04-human-detection.png)

*图 4：模型越大，人类识别准确率越接近随机；500 词长文同样如此。*

论文还测试了新词使用和语法纠错：给一个不存在的词（比如“Gigamuru”）下定义，模型能在句子里正确使用；语法纠错也能做，但有时会改变原意。这些结果支持“few-shot 可以做格式适应”，但不支持“模型真正理解了语义”。

## 11 | 数据污染：13-gram 重叠与“清洗后重评”

训练数据来自互联网，benchmark 也可能在训练集里。GPT-3 论文把这个问题当作核心问题来处理。

论文的做法：

- 训练前主动过滤：用 13-gram 重叠删除可能泄漏的文本；删除冲突的 13-gram 及前后 200 字符；长文档（比如书）过滤失效，导致残留；
- 训练后无法重训，于是构造“干净子集”：任何与预训练数据有 13-gram 重叠的样本都算“脏”；非合成任务最小用 8-gram；这个定义非常保守；
- 在干净子集上重评，比较分数变化；如果变化很小，说明污染即使存在，影响也有限；如果变化很大，就标记星号或直接不报告。

结果并不是“污染一定让分数虚高”：

| 数据集 | 污染情况 | 清洗后变化 |
|---|---|---|
| PIQA | 29% 被标记 | 下降约 3 个点 |
| Winograd | 45% 被标记 | 下降约 2.6% |
| 德语→英语 | 25% 被标记 | 下降 1–2 BLEU |
| LAMBADA | 约 57% 干净 | 与全集差不到 0.5% |
| QuAC / SQuADv2 / DROP | 超过 90% 被标记 | 人工检查未发现答案泄漏 |
| Wikipedia LM / Children's Book | 几乎全部 | 不报告 |

几个细节：

- QuAC、SQuADv2、DROP 的“脏”主要是源段落出现在训练集里，但问题和答案没有；模型可能见过背景，但没有见过答案，所以不算直接泄漏；
- PIQA 和 Winograd 被标星号；Winograd 有 132 个 schema 真的在训练集里，清洗后下降 2.6%；
- LAMBADA 有真实污染，但填空格式让“记忆”很难直接给出答案；干净子集与全集差距很小；
- 4 个 Wikipedia 语言建模数据集和 Children's Book 几乎完全在训练集里，论文干脆不报告；PTB 受影响小，成为主要语言建模基准。

论文的总体判断是：污染很常见，但在这批 benchmark 上，没有看到“污染程度越高、分数虚高越多”的系统性关系；保守的 13-gram 方法会高估污染。这个结论不等于“污染不重要”，而是说“要具体数据集具体分析”。

这一节的方法论意义可能比结论更大：在报告 zero/few-shot 分数之前，先做 n-gram 重叠检查，已经成了标准动作；构造干净子集重评，也比只看原始分数更可信。

## 12 | 局限：论文承认的七个问题

论文的 Limitations 一节写得很坦诚，可以概括为七条：

1. **文本合成仍会退化。** 长文会重复、失去连贯性、自相矛盾，出现前后不搭的句子；常识仍有缺口，比如“把奶酪放进冰箱，它会融化吗”这类问题。
2. **有些任务接近随机。** WiC、ANLI 的部分轮次、部分阅读理解，one-shot 和 zero-shot 几乎不比随机好；论文认为这和“比较两句话”的需求有关。
3. **架构只有自回归。** 没有双向编码，没有去噪目标；填空、回读、比较类任务吃亏。论文把“大规模双向模型 + few-shot”列为未来方向。
4. **目标函数太粗糙。** 每个 token 等权，没有“什么更重要”的概念；没有物理世界和社会世界的 grounding，也没有多模态输入；纯自监督预测可能遇到上限。
5. **样本效率仍远低于人类。** GPT-3 读的文本远多于一个人一生读的文本；论文认为 grounding 和算法改进是提升样本效率的方向。
6. **few-shot 的来源不清楚。** 模型到底是从零学会任务，还是识别出了预训练里见过的任务？合成任务（字谜、新词）更像从零学；翻译明显在预训练里见过。论文没有给出确定答案。
7. **推理成本高、可靠性不足。** 175B 很难部署；蒸馏、稀疏化是方向。模型不可解释、校准差、会继承数据偏见。

还有一条论文之外、但今天必须补充的：GPT-3 是 base model，没有经过指令微调或 RLHF；它能 few-shot，但还不是 ChatGPT。后来的 InstructGPT、ChatGPT 才把“对齐”这一步补上。

## 13 | 更广泛影响：滥用、偏见、能耗

论文用一节讨论 broader impacts，重点不是“模型多强”，而是“可能带来什么伤害”。

**滥用。** 语言模型可以放大 misinformation、spam、phishing、法律/政府流程滥用、论文代写、社会工程等。高质量文本生成降低了这些行为的门槛。论文访谈了威胁情报人员，认为当时还没有看到 APT 明显利用语言模型，但如果可靠性继续提升，情况可能改变；外部激励结构（低成本、高收益、易部署）才是关键。

**偏见。** 论文做了一个初步分析，不是全面评估：

- 性别：388 个职业里，83% 更可能接男性代词；“competent”变体下的性别偏置是 -2.14，“incompetent”是 -1.15，中性是 -1.11；Winogender 上 175B 的代词消解准确率 64.17%；
- 种族：在 7 个模型里，“Asian”在 3 个模型中情感最正面；“Black”在 5 个模型中情感最负面；
- 宗教：与 Islam 共现的高频词里包含“violent”“terrorism”“terrorist”，进入前 40。

论文强调这只是“signposting”，不是完整评估；它没有解决偏见，只是把问题摆出来。更大的模型不一定更公平，但可能在某些指标上更稳健；这不等于偏见消失。

**能耗。** 175B 训练消耗数千 PF-days，比 GPT-2 1.5B 高约两个数量级。论文也为“摊销”辩护：训练一次，可以在整个生命周期里服务很多任务；生成 100 页文本的推理成本约 0.4 kWh，只要几美分；蒸馏和算法进步还能继续降低成本。

这一节的语气很克制：它没有说“所以不要做”，而是说“要知道代价，并继续研究缓解方法”。

## 14 | 相关工作与结论：GPT-3 真正贡献了什么

论文的相关工作覆盖三条线：

- **scaling 路线**：从 LSTM 的十亿参数，到 GPT-1 的 213M、BERT 的 300M、GPT-2 的 1.5B、T5 的 11B、Turing-NLG 的 17B；还有 MoE、自适应计算、蒸馏等“不单纯堆参数”的路线；
- **meta-learning 路线**：MAML、RL2、matching networks；in-context learning 可以看作“把内层适应放在前向传播里”，和梯度式 few-shot 不同；
- **多任务路线**：decaNLP、T5、多阶段微调；GPT-3 的差异是不做多任务训练，只做语言模型预训练，把任务指定放在推理时。

结论部分，论文的措辞很谨慎：

**175B 的 GPT-3 在 zero-shot、one-shot、few-shot 下都表现很强，有些任务接近或超过微调系统，也能生成高质量样本；性能随规模呈可预测的提升；但仍有明显局限，并会带来社会影响。超大规模语言模型可能是构建可适应、通用语言系统的重要成分。**

如果只记三句话：

1. **上下文就是接口**：不更新参数，只靠 prompt 和示例，就能指定任务；
2. **规模是必要条件，但不是充分条件**：few-shot 随规模提升，但能力分布极不均匀，比较类、精确抽取类任务仍然很弱；
3. **代价与边界是论文的一部分**：污染、偏见、能耗、滥用、推理成本，和性能数字一样重要。

用一句话收束：

**GPT-3 的贡献不是“175B”这个数字，而是把“预训练 + 微调”推到了“预训练 + 上下文学习”。它证明了 scaling 和 in-context learning 的方向，也把评测、污染、偏见、安全问题一起摆上台面；后来的 InstructGPT 和 ChatGPT 沿着“对齐”继续走，但 GPT-3 论文给出的能力地图，仍然是理解今天大模型的基础。**

## 参考文献

1. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
2. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
3. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
4. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
5. Kaplan, J., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
6. Child, R., et al. Generating Long Sequences with Sparse Transformers. 2019. arXiv:1904.10509.
7. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
8. Lewis, P., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. arXiv:2005.11401.
9. Roberts, A., et al. How Much Knowledge Can You Pack Into the Parameters of a Language Model? EMNLP 2020. arXiv:2002.08910.
10. Petroni, F., et al. Language Models as Knowledge Bases? EMNLP 2019. arXiv:1909.01066.
11. Paperno, D., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL 2016. arXiv:1606.03126.
12. Zellers, R., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL 2019. arXiv:1905.07830.
13. Mostafazadeh, N., et al. A Corpus and Evaluation Framework for Deeper Understanding of Commonsense Stories. 2016. arXiv:1604.01696.
14. Sakaguchi, K., et al. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI 2020. arXiv:1907.10641.
15. Levesque, H. J., et al. The Winograd Schema Challenge. KR 2012.
16. Nie, Y., et al. Adversarial NLI: A New Benchmark for Natural Language Understanding. ACL 2020. arXiv:1910.14599.
17. Wang, A., et al. SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS 2019. arXiv:1905.00537.
18. Bisk, Y., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI 2020. arXiv:1911.11641.
19. Ziegler, D. M., et al. Fine-Tuning Language Models from Human Preferences. 2019. arXiv:1909.08593.
20. Solaiman, I., et al. Release Strategies and the Social Impacts of Language Models. 2019. arXiv:1908.09203.
