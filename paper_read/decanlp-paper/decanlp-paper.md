# decaNLP：在 BERT 之前，把十个任务写成同一个问题

> 逐节拆解 McCann、Keskar、Xiong、Socher 2018 年论文 The Natural Language Decathlon: Multitask Learning as Question Answering
>
> 适合读者：想理解“多任务统一”从哪里来、又在哪里遇到边界的人

2018 年 6 月，NLP 的主流还是“一个任务一套模型”。问答一套、机器翻译一套、摘要一套、自然语言推理一套，连评价指标都各说各话。Salesforce 的这篇论文提出 decaNLP：十个任务、十个数据集，全部改写成“上下文、问题、答案”三元组；再训练一个没有任何任务专用模块的模型 MQAN，让它同时学十个任务。

它想回答的不是“哪个任务能刷到 SOTA”，而是更基础的问题：**任务能不能变成一段自然语言问题，从而让一个模型共用一套参数、一个输出空间、一个损失函数？**

论文的答案可以压成三句话。第一，十个任务统一成问答后，把十个单任务分数相加，一个 MQAN 联合训练的总分只比这个和低约 2.5%；但逐任务看有赢有输，结构化输出和生成任务损失最大。第二，多指针生成器是关键：模型学会在“生成词表词、复制上下文、复制问题”之间切换，这既解释了分类任务的零样本能力，也解释了翻译和对话为什么更依赖词表。第三，反课程学习——先只训 SQuAD，再联合训练——比完全联合略好；而“先易后难”的课程学习反而显著变差。

但它不是“一个模型解决 NLP”的终局。它的绝对分数不高，不少任务只是基线水平；所谓零样本，主要是新领域、新标签和数据集构造出来的新关系，不是任意新任务；论文是 2018 年的预印本，没有报告参数量、算力、随机种子。后面会反复回到三个账本：**统一账、多任务账、零样本账**。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | The Natural Language Decathlon: Multitask Learning as Question Answering |
| 作者 | Bryan McCann、Nitish Shirish Keskar、Caiming Xiong、Richard Socher |
| 机构 | Salesforce Research |
| 发表 | arXiv:1806.08730v1，2018-06-20；首页标注 Preprint. Work in progress. |
| 定位 | 用问答统一十个 NLP 任务，研究无任务专用模块的多任务学习 |
| 数据 | 10 个公开数据集，约 188 万条训练样本 |
| 模型 | MQAN：双 coattention 编码器 + 多指针生成器解码器 |
| 训练 | 从零训练；GloVe + 字符 n-gram；按任务轮转采样 |
| 评测 | 10 个任务指标相加成 decaScore（0–1000） |
| 主结果 | 联合训练 decaScore 571.7；接近十个单任务模型的总和；WikiSQL 单任务 SOTA |
| 发布 | 代码开源于 GitHub：salesforce/decaNLP |

把论文的结论压成一句话：

**把十个任务都写成“给定上下文，回答问题”，用一个没有任务专用参数的 MQAN 联合训练，可以在总量上接近十个单任务模型，并在生成、复制、分类之间学到可解释的切换；但逐任务不均衡，绝对水平仍是 2018 年的基线级。**

先把八个容易混的概念摆清楚：

| 概念 | 含义与在论文里 |
|---|---|
| decaNLP | 十个任务的“十项全能”基准；10 个数据集，统一成问答 |
| decaScore | 十个指标相加的总分；0–1000，等权相加 |
| MQAN | 多任务问答网络；一个模型，无任务专用模块 |
| 双 coattention | 上下文与问题互相注意；两个方向都更新表示 |
| 多指针生成器 | 词表生成 + 上下文复制 + 问题复制；γ 与 λ 两个开关 |
| 反课程学习 | 先训难任务，再联合；先只训 SQuAD |
| QA-ZRE | 零样本关系抽取数据集；测试关系在训练中未出现 |
| MWSC | 修改版 Winograd 指代消解；80/82/100，答案限定为上下文单词 |

按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 十个任务、问答统一、MQAN | 00–01 |
| §2 Tasks and Metrics | 十个数据集与 decaScore | 02 |
| §3 MQAN | 编码器、解码器、多指针生成器 | 03–04 |
| §4.1 Baselines and MQAN | 单任务与多任务主结果 | 06 |
| §4.2 Optimization | 课程与反课程 | 08 |
| §4.3 Analysis | 指针切换、迁移、零样本 | 07、09 |
| §5 Related Work | 迁移、多任务、遗忘、元学习 | 11 |
| §6 Conclusion | 总结 | 14 |
| 附录 B | 预处理与超参数 | 05 |
| 附录 C | 编码器细节 | 04 |
| 附录 D | 课程学习全表 | 08 |

## 01 | 问题：十个任务，十套模型

2018 年中的 NLP，处在一个尴尬的过渡期。ELMo 和 ULMFiT 刚刚证明“预训练表示可以迁移”，GPT-1 在同月出现，但 BERT 还没来。绝大多数任务仍然由专门设计的模型完成：SQuAD 用带边界预测的阅读理解模型，机器翻译用 seq2seq，摘要用 pointer-generator，NLI 用句子匹配网络。每个任务有自己的数据集、指标、预处理和架构技巧。

这种分工带来两个问题。第一，模型之间不能共享知识。SQuAD 上学会的“从上下文找答案”，不会自动帮到 NLI；翻译里学到的句法，也不会自动帮到摘要。第二，工程不可复用。每换一个任务，就要重新设计输入格式、输出层、解码策略和评价脚本。

当时有两条现成的路。一条是**迁移学习**：先在大规模文本上预训练词向量或语言模型，再把表示或权重迁到下游任务。Word2Vec、GloVe、CoVe、ELMo、ULMFiT 都属于这条线。另一条是**多任务学习**：让多个任务共享底层参数，再给每个任务加一个头或模块。Collobert 与 Weston 2008 年的统一架构、Hashimoto 等人的 joint many-task 模型、Luong 等人的多任务 seq2seq、Kaiser 等人的 One model to learn them all，都是先例。

decaNLP 的选择更激进：**不用任务头，也不用任务 ID，而是用一段自然语言问题来描述任务。** 所有任务都变成“给定上下文 c，回答问题 q，输出答案 a”。模型不需要知道“现在是 MNLI 还是 SST”，它只需要读问题。问题里写着“这是蕴含、中性还是矛盾”，或者“把这句话从英语翻译成德语”，任务信息就在文本里。

这个选择有两个直接后果。好处是任务规格变成了模型输入的一部分，模型可以处理训练时没见过的新任务描述；坏处是“任务”与“问题”混在一起，模型可能只是在匹配问题的表面形式，而不是理解任务语义。后文的零样本实验，正是在测试这个边界。

| 维度 | 任务专用模型 | decaNLP 的统一问答 |
|---|---|---|
| 任务规格 | 独立的头、损失、数据管道 | 自然语言问题 |
| 输出空间 | 任务各自定义 | 统一的 token 序列 |
| 参数 | 每任务一套 | 一套参数，无任务专用模块 |
| 迁移 | 靠预训练表示或权重 | 靠共享参数与问题描述 |
| 主要风险 | 无法跨任务复用 | 任务间负迁移、问题表面匹配 |

![十个任务，一种问法](images/fig01-ten-tasks-one-format.png)

*图 1：decaNLP 的核心操作。上方是统一的 (context, question, answer) 三元组，下方是十个任务与十个数据集；它们共享同一个 MQAN 和同一个 decaScore。任务不再写在模型结构里，而是写在问题里。*

## 02 | 十个任务与十把尺子

decaNLP 的十个任务，覆盖了当时 NLP 的主要形态：抽取式问答、机器翻译、摘要、自然语言推理、情感分类、语义角色标注、关系抽取、对话状态跟踪、语义解析、指代消解。每个任务用一个公开数据集代表。

| 任务 / 数据集 | 训练 / 验证 / 测试 | 指标 | 答案形态 |
|---|---|---|---|
| 问答 SQuAD | 87,599 / 10,570 / 9,616 | nF1 | 上下文中的片段 |
| 翻译 IWSLT | 196,884 / 993 / 1,305 | BLEU | 德语词序列 |
| 摘要 CNN/DM | 287,227 / 13,368 / 11,490 | ROUGE | 摘要文本 |
| 推理 MNLI | 392,702 / 20,000 / 20,000 | EM | 蕴含、中性、矛盾 |
| 情感 SST | 6,920 / 872 / 1,821 | EM | 正面或负面 |
| 语义角色 QA-SRL | 6,414 / 2,183 / 2,201 | nF1 | 上下文中的论元 |
| 关系 ZRE | 840,000 / 600 / 12,000 | cF1 | 实体或空 |
| 对话 WOZ | 2,536 / 830 / 1,646 | dsEM | 槽位值 |
| 解析 WikiSQL | 56,355 / 8,421 / 15,878 | lfEM | SQL 查询 |
| 指代 MWSC | 80 / 82 / 100 | EM | 上下文中的单词 |

十个训练集相加，共 1,876,717 条，约 188 万条。这个数字今天看来不大，但它是十个异构数据集的总和，而且模型本身没有做大规模语言模型预训练，只用了 GloVe 词向量。

指标需要单独解释，因为 decaScore 的很多争议都来自这里：

| 指标 | 全称 | 怎么算 | 注意 |
|---|---|---|---|
| nF1 | normalized F1 | 去掉冠词和标点后的词级 F1 | SQuAD、QA-SRL |
| BLEU | bilingual evaluation understudy | 语料级 n-gram 重合 | 翻译，越高越好 |
| ROUGE | recall-oriented understudy | ROUGE-1/2/L 三项平均 | 摘要，越高越好 |
| EM | exact match | 完全匹配 | 分类、指代 |
| cF1 | corpus-level F1 | 精确率只算非空回答，召回率算有答案的样本 | QA-ZRE |
| dsEM | dialogue state exact match | 对话状态完全匹配 | WOZ |
| lfEM | logical form exact match | SQL 逻辑形式完全匹配 | WikiSQL |

decaScore 把这十个指标直接相加，每个指标在 0–100 之间，总分在 0–1000 之间。论文的理由很直接：这样不需要给不同指标加权，也不会因为某个指标尺度大而主导总分。代价同样直接：它假设 1 点 BLEU 和 1 点 EM 同等重要，也假设十个任务等权。MWSC 只有 100 条测试样本，二分类，接近随机也有 50 分；它在总分里和 SQuAD、MNLI 一样占 100 分。读 decaScore 时，必须同时看逐任务表。

十个任务的数据量差异极大。最大的 QA-ZRE 有 84 万条训练样本，最小的 MWSC 只有 80 条，相差 10,500 倍。这个不平衡会直接影响训练：如果按样本均匀采样，MWSC 几乎不会出现；如果按任务轮转，MWSC 又会被反复过采样。论文选择的是后者，后文会展开。

![十个任务的数据量](images/fig02-data-scale.png)

*图 2：十个数据集训练样本数的对数刻度。QA-ZRE 84 万，MWSC 80，相差 10,500 倍。decaScore 等权相加，但训练时的任务曝光并不等权。*

## 03 | 统一格式：上下文、问题、答案

decaNLP 的每条样本都是三元组：上下文 c、问题 q、答案 a。不同任务的区别，只在于这三个位置放什么。

| 任务 | 问题 | 答案 |
|---|---|---|
| SQuAD | 南加州对加州和美国的主要意义是什么？ | major economic center |
| IWSLT | 把这句话从英语翻译成德语。 | Der Großteil der Erde ist Meerwasser |
| CNN/DM | 这篇新闻的摘要是什么？ | Harry Potter star Daniel Radcliffe gets £320M fortune |
| MNLI | 假设：产品与地理是奶油撇取的核心。前提：奶油撇取有两个基本维度。是蕴含、中性还是矛盾？ | Entailment |
| SST | 这句话是正面还是负面？ | positive |
| QA-SRL | 谁给了帮助？ | Susan |
| QA-ZRE | 谁画了《Cycle of the Werewolf》的插图？ | Bernie Wrightson |
| WOZ | 对话状态变了什么？ | food: Eritrean |
| WikiSQL | 把这个问题翻译成 SQL。 | SELECT notes FROM table WHERE Current Slogan = South Australia |
| MWSC | 谁给了帮助，Susan 还是 Joan？ | Susan |

这张表暴露了一个关键设计：**问题不一定是真正的信息寻求问题，它更像一段用疑问句写成的任务说明。** 翻译任务的问题是“把这句话从英语翻译成德语”，SQL 任务的问题是“把这个问题翻译成 SQL”，分类任务的问题里直接列出候选标签。模型读到的不是任务 ID，而是这些描述。

这带来三个统一。

第一，**输入统一**。上下文和问题分开编码，不再把两者拼成一条序列。这个改动看似小，却直接导致了后文的架构消融：分开之后，模型失去了从问题复制标签词的能力，于是必须加问题指针。

第二，**输出统一**。所有答案都序列化成 token 序列。分类输出一个标签词，翻译输出德语词序列，SQL 输出一串关键字和列名，对话状态输出“槽位: 值”。模型只有一个解码器、一个 token 级负对数似然损失。

第三，**参数统一**。没有任务专用的输出层、没有任务嵌入、没有任务分类器。十个任务共享同一套编码器和解码器参数。

但“统一”不等于“没有任务工程”。预处理仍然是任务特定的：所有数据小写；SQuAD 上下文超过 400 token 的样本被丢弃；CNN/DM 截断到 400 token；MNLI 标签为“-”的样本被过滤；WOZ 训练时逐轮预测状态变化，评测时只看累计状态。SQL 和对话状态也要先序列化成文本。论文说的“无任务专用模块”，指的是模型参数，不是数据管道。

这个区分很重要。很多读者把“统一格式”理解为“所有任务一视同仁”，但 decaNLP 的统一发生在模型层，数据层仍有大量人工决定。后文讨论复现时，这些决定和超参数一样重要。

## 04 | MQAN：双 coattention 与多指针生成器

MQAN 是一个编码器—解码器模型。编码器分别读上下文和问题，解码器逐词生成答案。论文的贡献不在某个全新模块，而在两个组合：**双 coattention** 和 **多指针生成器**。

先看编码器。它分六步：

| 步骤 | 做什么 | 关键细节 |
|---|---|---|
| 独立编码 | 上下文、问题分别过线性层，再进共享 BiLSTM | 共享参数，不共享输入 |
| 对齐 | 两个方向的点积注意力 | 加 dummy embedding，避免强制对齐 |
| 双注意力 | 用对齐权重互相汇总信息 | 两个方向都更新表示 |
| 压缩 | 拼接四种表示，再过 BiLSTM | 把维度压回 d |
| 自注意力 | 多头缩放点积 + FFN + LayerNorm | 捕捉长距离依赖 |
| 最终编码 | 两个 BiLSTM | 输出 C_fin 与 Q_fin |

双 coattention 是 DCN（Xiong 等，2017）的扩展。原始 coattention 主要产出对齐后的上下文表示；MQAN 同时保留对齐后的上下文与问题表示，并把两者都送进解码器。对齐时给两边各加一个 dummy embedding，让 token 可以选择“不对齐任何东西”；算完后再把 dummy 那一列丢掉。这个细节是为了避免强行对齐，尤其是当问题里的词在上下文里没有对应时。

压缩层把四种表示拼起来：投影后的输入、独立编码、对方汇总、coattention 结果。每个序列得到一个新的 BiLSTM 表示。随后是自注意力层，用多头缩放点积捕捉序列内部的长距离依赖，再经过残差 FFN 和 LayerNorm。最后再用两个 BiLSTM 聚合时间信息，得到 C_fin 和 Q_fin。

解码器不是标准的 Transformer 解码器，而是“LSTM + 注意力 + 答案自注意力”的混合结构：

| 步骤 | 做什么 | 关键细节 |
|---|---|---|
| 答案表示 | 投影 + 位置编码 | 训练时用教师强制 |
| 答案自注意力 | 对已输出词做因果自注意力 | 防止看到未来 |
| 上下文注意力 | 对 C_fin 做多头注意力 | 准备解码 |
| LSTM | 结合上一词与循环上下文 | 得到 h_t |
| 上下文/问题注意力 | 分别算 α_C 与 α_Q | 两个分布 |
| 多指针生成器 | 混合词表、上下文、问题 | γ 与 λ |

解码器先对答案做自注意力，让每个位置知道前面生成了什么；然后对上下文做多头注意力；再与投影、自注意力结果相加后过 FFN，得到 A_self。接着用一个 LSTM 结合上一时刻的答案表示和循环上下文状态，得到 h_t。再用 h_t 分别对 C_fin 和 Q_fin 做注意力，得到上下文权重 α_C 和问题权重 α_Q。

多指针生成器是最后一步。它有三个候选分布：

| 分布 | 公式 | 含义 |
|---|---|---|
| 词表分布 | p_v = softmax(W_v c̃_t) | 从 5 万词表生成 |
| 上下文指针 | p_c(w) = Σ α_C(i)，i 满足 c_i = w | 复制上下文中的词 |
| 问题指针 | p_q(w) = Σ α_Q(i)，i 满足 q_i = w | 复制问题中的词 |
| 混合 | p = γ p_v + (1−γ)[λ p_c + (1−λ) p_q] | 三个来源加权 |

γ 和 λ 是两个标量开关，由 sigmoid 从当前状态算出。γ 控制“生成还是复制”，λ 控制“复制上下文还是复制问题”。三个分布都被扩展到上下文、问题、词表的并集上，缺失项补零，所以最终分布覆盖 l+m+v 个候选。

这个设计的动机很具体。SQuAD 式问答假设答案能从上下文复制，但 decaNLP 的任务不满足这个假设：翻译的德语词不在上下文里，摘要需要生成新词，分类的标签在问题里，SQL 的关键字在词表里。单一指针不够，必须有“从问题复制”这一路。

论文的消融证明了这一点。把上下文和问题分开后，只加 coattention（+CAtt）的模型在 MNLI 上从 72.8 掉到 34.7，在 MWSC 上从 52.4 掉到 40.4。原因不是 coattention 本身，而是分开输入后，模型不能再从问题里复制“Entailment”“Susan”这些答案词。加上问题指针（+QPtr）后，MNLI 回到 72.8，MWSC 回到 52.4。这是整篇论文最干净的一个因果证据：**问题指针不是为了锦上添花，而是分开编码后的必要补偿。**

单任务消融的数字更直观：

| 模型 | SQuAD nF1 | MNLI EM | WikiSQL lfEM |
|---|---|---|---|
| S2S | 48.2 | 67.5 | 60.0 |
| + 自注意力 | 68.2 | 68.5 | 72.4 |
| + 双注意力 | 74.6 | 34.7 | 72.3 |
| + 问题指针 | 75.5 | 72.8 | 72.6 |

coattention 让 SQuAD 涨了 6.4，却让 MNLI 掉了 33.8；问题指针把 MNLI 拉回 72.8。这个对比说明，架构模块的收益不能只看一个任务。

论文没有报告参数量。按配置推断：5 万词表、400 维输入、d=200、5 个 BiLSTM、2 层自注意力与解码注意力，参数量在千万级，而不是十亿级。这个规模今天看来很小，但它是 2018 年从零训练十个任务的结果，也是它能在一套参数里装下十个任务的前提。

![MQAN 架构](images/fig03-mqan-architecture.png)

*图 3：MQAN 的编码器与解码器。左边：上下文和问题分别编码，经双 coattention、压缩、自注意力、最终 BiLSTM；右边：答案自注意力、上下文注意力、LSTM，最后由多指针生成器在词表、上下文、问题三个分布之间加权。*

## 05 | 训练配方：从零训练十个任务

论文的训练细节都在附录 B，主文只有一句“见附录”。这些细节对复现很关键。

| 项目 | 设置 |
|---|---|
| 输入表示 | GloVe 300 维 + 字符 n-gram 100 维 = 400 维 |
| 未登录词 | 零向量 |
| 内部维度 d | 200 |
| FFN 隐层 f | 150 |
| 注意力头数 | 3 |
| 自注意力与解码注意力层数 | 各 2 层 |
| dropout | 0.2 |
| 优化器 | Adam，β1=0.9，β2=0.98，ε=1e-9 |
| 学习率 | 800 步 warmup 到 2.5e-3，之后按 1/√k 衰减 |
| batch | 单任务、动态，context + question + 5×answer ≤ 10,000 token |
| 词表 | 50,000，取所有任务训练集合并后的高频词 |
| 分词 | RevTok，可逆 |
| 截断 | SQuAD 上下文超过 400 丢弃；CNN/DM 截断到 400 |
| 解码 | 贪心，不用 beam search |

几个选择值得展开。

第一，**可逆分词**。生成任务需要把模型输出的 token 序列还原成文本，再算 BLEU 或 ROUGE。如果分词不可逆，去重空格、标点就会引入误差。RevTok 的设计目标就是可逆，论文明确说这是为了 detokenize 后评测。

第二，**单任务 batch 与动态 batch size**。每个 batch 只来自一个任务，按 token 预算动态装样本，预算公式是上下文 token + 问题 token + 5 倍答案 token，总和不超过 10,000。这个 5 倍权重是论文设定的；一个直观解释是答案通常比输入短，但又不能忽略，它让长答案任务（摘要、翻译）不会被过度压缩。

第三，**任务轮转采样**。训练时按固定顺序轮转十个任务，每个任务出一个 batch。注意，这是“任务级等批”，不是“样本级等权”。MWSC 只有 80 条训练样本，却和 84 万条的 QA-ZRE 一样频繁出 batch；MWSC 被反复过采样，QA-ZRE 则被大量欠采样。论文没有消融这个选择，但它是理解结果的关键：decaScore 等权，训练也近似任务等权，代价是大数据集的样本没有被充分利用。

第四，**不用 beam search**。论文明确说，所有任务都用贪心解码，不做任务特定的后处理。好处是统一、干净；坏处是生成任务（IWSLT、CNN/DM）的分数可能被低估。后文看这两项的低分时，要记得这一点。

第五，**从零训练**。模型只用了 GloVe 词向量和字符 n-gram，没有用大规模语言模型预训练。这与 ELMo、ULMFiT、BERT、T5 的路线不同。decaNLP 的“多任务”是唯一的知识来源；它没有先在网页语料上学一遍语言。

最后，“无任务专用模块”要加一个注脚：模型参数确实没有任务专用的部分，但数据管道有。小写、截断、过滤、序列化，都是人为决定。论文的贡献是模型层的统一，不是端到端的零工程。

## 06 | 主结果：一个模型对十个模型

先看 decaScore 的推进。论文从最简单的 seq2seq 开始，逐步加自注意力、coattention、问题指针，最后加反课程：

| 模型 | decaScore | 说明 |
|---|---|---|
| 多任务 S2S | 473.6 | 上下文与问题拼接成单输入 |
| + 自注意力 | 546.4 | 编码器/解码器加自注意力层 |
| + coattention | 533.8 | 分开上下文与问题，反而掉分 |
| + 问题指针 | 562.7 | MQAN，完全联合训练 |
| + 反课程（SQuAD 先行） | 571.7 | 最佳 |

这条曲线有两个转折。自注意力带来 +72.8，是最大的一次提升；coattention 反而让总分掉了 12.6，因为分开输入后模型不能从问题复制标签；问题指针把分数拉回并超过，+28.9。这说明架构消融不是单调堆模块，而是在修一个具体的能力缺口。

再看逐任务。下表把“单任务训练的最佳 MQAN（+QPtr）”和“多任务训练的最佳 MQAN（+ACurr）”放在一起：

| 任务 | 单任务 +QPtr | 多任务 +ACurr | 变化 |
|---|---|---|---|
| SQuAD | 75.5 | 74.3 | −1.2 |
| IWSLT | 25.5 | 13.7 | −11.8 |
| CNN/DM | 24.0 | 24.6 | +0.6 |
| MNLI | 72.8 | 69.2 | −3.6 |
| SST | 88.1 | 86.4 | −1.7 |
| QA-SRL | 75.2 | 77.6 | +2.4 |
| QA-ZRE | 15.6 | 34.7 | +19.1 |
| WOZ | 84.4 | 84.1 | −0.3 |
| WikiSQL | 72.6 | 58.7 | −13.9 |
| MWSC | 52.4 | 48.4 | −4.0 |
| 合计（本文相加） | 586.1 | 571.7 | −14.4 |

最后一行是本文自己加的：把十个单任务分数直接相加，得到 586.1。论文没有给单任务 decaScore，因为“十个分别训练的模型”没有一个自然的模型选择机制，加总没有明确定义。这个 586.1 只是描述性对照，不是论文的官方数字。即便如此，它说明一件事：联合训练 571.7，比十个单任务之和低 14.4，约 2.5%。

从总量看，“接近十个单任务模型”是成立的。但从逐任务看，故事完全不同：

- **赢的三个**：QA-ZRE +19.1，QA-SRL +2.4，CNN/DM +0.6；WOZ −0.3 基本持平。
- **输的六个**：WikiSQL −13.9，IWSLT −11.8，MWSC −4.0，MNLI −3.6，SST −1.7，SQuAD −1.2。

最大的赢家是 QA-ZRE。它是零样本关系抽取：测试集的关系类型在训练时没出现，模型要从问题描述里泛化到新关系。论文认为这支持“多任务可以改善零样本泛化”的假设；一个合理推测是，多任务让模型见到更多“问题到答案”的映射。

最大的输家是 WikiSQL 和 IWSLT。两者都要求精确的序列生成：SQL 的逻辑形式必须完全匹配，翻译的 BLEU 对词序和词形敏感。共享参数在这里变成竞争：模型要把容量分给十个任务，结构化输出和低资源翻译最先受损。论文没有给出机制解释，但趋势很清楚：**多任务的收益集中在“格式可迁移”的任务，损失集中在“输出必须精确”的任务。**

这里还有一个口径问题。论文正文说“QA-ZRE 比最高的单任务模型高 11 个 F1 点”，但表 2 里最高的单任务是 20.0，多任务 +QPtr 是 28.0，差 8.0；+ACurr 是 34.7，差 14.7。11 这个数字对不上任何一个明确的对照。它可能来自某个中间基线（例如 +CAtt 的 16.6 到 28.0，差 11.4），但论文没有说明。读这个结论时，最好直接看表，而不是记正文的 11。

![单任务与多任务逐任务对比](images/fig04-single-vs-multitask.png)

*图 4：十个任务的单任务 +QPtr（灰）与多任务 +ACurr（蓝）对比。QA-ZRE 提升最大，WikiSQL 和 IWSLT 下降最多；总量接近，但逐任务并不均衡。*

## 07 | 多指针生成器学到了什么

论文最有意思的分析，是看模型在每一步选了哪个输出来源。它没有被显式监督，却学会了按任务切换：

| 任务 | 主要输出方式 | 原因 |
|---|---|---|
| SQuAD | 上下文指针 | 答案在上下文 |
| QA-SRL | 上下文指针 | 论元在上下文 |
| WikiSQL | 上下文指针 | 列名和值在表格 |
| CNN/DM | 上下文指针为主 | 摘要多为原文词 |
| SST | 问题指针 | 标签词在问题里 |
| MNLI | 问题指针 | 标签词在问题里 |
| MWSC | 问题指针 | 两个候选在问题里 |
| IWSLT | 词表生成 | 德语词不在上下文 |
| WOZ | 词表生成 | 槽位值常不在上下文 |
| QA-ZRE | 避免复制 | 一半样本要生成 unanswerable |

这个表是定性归纳，论文的 Figure 3 只给了聚合统计，没有逐任务数值。能说的是方向：抽取式任务偏向上下文指针，分类任务偏向问题指针，生成任务偏向词表。

为什么分类任务偏偏用问题指针？因为答案词就写在问题里。MNLI 的问题列出“蕴含、中性、矛盾”，SST 的问题列出“正面、负面”，MWSC 的问题列出“Susan 还是 Joan”。从行为上看，模型可以只从问题里复制一个，而不必理解这些词的意思。这也解释了为什么“标签改名”实验能成立：把 positive/negative 换成 happy/angry，模型仍然从问题里复制新标签，性能只小幅下降。论文没有给具体数字，但这个机制是清楚的。

论文还报告了两个抽样观察：德语词只在英德翻译时出现，情感分析只输出 positive 或 negative。作者用这两点说明模型没有混淆任务。这个证据有说服力，但强度有限：它是抽样输出，不是系统的混淆矩阵；它证明模型在多数情况下能区分任务，不能证明它在所有边界上都可靠。

更重要的是，这种“任务识别”可能依赖问题的表面形式。问题里的标签词、语言名、SQL 关键词，都是强线索。模型可能学的是“看到这些词就做这个动作”，而不是“理解任务语义”。论文没有做“把问题换成任务 ID”或“打乱问题措辞”的对照，所以这个边界没有被完全排除。后文把这一点列为局限。

![三种输出方式与任务偏好](images/fig05-pointer-switch.png)

*图 5：多指针生成器的三种来源与任务偏好。实心表示该任务主要使用这一来源，空心表示较少使用。分类任务依赖问题指针，抽取任务依赖上下文指针，翻译和对话依赖词表生成。*

## 08 | 课程学习：为什么“先易后难”反而更差

多任务训练要决定任务的出场顺序。论文试了三类策略：完全联合、课程学习（先易后难）、反课程学习（先难后易）。

难度用“单任务收敛所需迭代数”衡量。论文把任务分成两组：最容易的“难任务”所需迭代数，仍超过最难的“易任务”的两倍。易任务组是 SST、QA-SRL、QA-ZRE、WOZ、WikiSQL、MWSC；难任务组是 SQuAD、IWSLT、CNN/DM、MNLI。

| 策略 | 第一阶段 | decaScore |
|---|---|---|
| 完全联合 | 所有任务 | 562.7 |
| 课程（先易） | SST、QA-SRL、QA-ZRE、WOZ、WikiSQL、MWSC | 499.6 |
| 反课程（SQuAD） | SQuAD | 571.7 |
| 反课程（SQuAD+IWSLT+CNN/DM） | 三个任务 | 546.2 |
| 反课程（再加 MNLI） | 四个任务 | 557.2 |

结果很反直觉。先易后难的课程学习，把 decaScore 从 562.7 拉到 499.6，掉了 63.1 分；SQuAD 从 70.8 掉到 43.4，IWSLT 从 16.1 掉到 4.3，MNLI 从 70.5 掉到 58.9。相反，先只训 SQuAD 的反课程，把总分拉到 571.7，是五种策略里最高的。

论文的解释是：易任务可能不会迫使模型学出对其他任务有用的表示；更激进的说法是，**过早加入易任务，会让模型更难学到有用的共享表示。** 这和 Caruana 1997 的观点一致：多任务的价值来自任务之间的相关性和互补性，不是任务数量本身。一个直观理解是，易任务容易学，梯度很快饱和，模型会把容量花在简单的表面模式上。

SQuAD 先行为什么有效？论文给出两条理由。第一，所有任务都被写成问答，先训 SQuAD 可以教会模型“从上下文检索信息、用多指针生成器复制”，这是一切问答式任务的基础技能。第二，已有工作（Min 等，2017）发现 SQuAD 预训练能改善 NLI，说明这种迁移有先例。论文的措辞很谨慎：这是动机，不是机制证明。

反课程也有代价。SQuAD 先行让 IWSLT 从 16.1 掉到 13.7，WikiSQL 从 62.0 掉到 58.7；它换来了 SQuAD +3.5、QA-ZRE +6.7、QA-SRL +1.8、WOZ +3.5。总分 +9.0，但不是帕累托改进。

还有一个细节：把 IWSLT、CNN/DM、MNLI 加进第一阶段，并没有比“只训 SQuAD”更好。加三个任务得 546.2，加四个得 557.2，都低于 571.7。论文的解读是：起作用的是 SQuAD 与问答格式的“契合”，不是第一阶段的任务丰富度。换句话说，热身任务要选“与目标格式最接近的那个”，而不是“越多越好”。

这个结论的边界也要说清楚：它是在这一套模型、这一组任务、这一种难度划分下得到的；论文没有报告随机种子，也没有做多种顺序的完整扫描。它可以作为一个经验法则，不能当成普遍定律。

![课程学习与反课程](images/fig06-curriculum.png)

*图 6：五种训练策略的 decaScore。完全联合 562.7，先易后难 499.6，SQuAD 先行 571.7，加 IWSLT/CNN/DM 546.2，再加 MNLI 557.2。反课程不是“越难越好”，而是“选对热身任务”。*

## 09 | 迁移与零样本：三种不同的证据

论文在摘要里说，MQAN 在机器翻译和 NER 上展示了迁移学习，在情感分析和 NLI 上展示了领域适应，在文本分类上展示了零样本能力。这三句话对应三种不同的实验，证据强度也不同。

| 证据 | 设置 | 结果 | 口径 |
|---|---|---|---|
| 新任务迁移 | 英到捷克翻译、OntoNotes NER | 预训练 MQAN 收敛更快、最终更好 | 只有学习曲线，无具体数值 |
| 领域适应 | SNLI（MNLI 在训练中） | 微调 87% EM；不微调 62% | 同任务、新领域 |
| 领域适应 | Amazon、Yelp（SST 在训练中） | 82.1%、80.8% | 同任务、新领域 |
| 标签改名 | positive/negative 换成 happy/angry 等 | 小幅下降 | 无具体数值 |

第一类是**新任务迁移**。论文在英到捷克翻译和 NER 上比较“decaNLP 预训练”与“随机初始化”。结果是预训练模型需要更少迭代、最终性能更好。证据是 Figure 4 的两条学习曲线，没有表格，也没有具体分数。能说的是方向，不能量化。

第二类是**领域适应**。SNLI 与 MNLI 都是 NLI，但领域不同；decaNLP 训练了 MNLI，所以到 SNLI 上微调时，任务已经见过。微调后 87% EM，比随机初始化高 2 个点，也比当时的 SOTA 高 2 个点。不微调、直接零样本评测，是 62%。Amazon 和 Yelp 同理：SST 是情感分类，decaNLP 训练过 SST，所以到 Amazon/Yelp 上是新领域、同任务，零样本 82.1% 和 80.8%。

第三类是**标签改名**。把问题里的 positive/negative 换成 happy/angry 或 supportive/unsupportive，模型仍然能从问题里复制新标签，性能只小幅下降。这测试的是问题指针的灵活性：模型不是绑定在某个标签 ID 上，而是绑定在“从问题复制一个词”这个动作上。

这三类证据经常被混为一谈。严格说：

- QA-ZRE 的零样本是**数据集构造**出来的：测试关系在训练中未出现，这是真正的“新关系”零样本，但它是任务内的关系泛化，不是任意新任务。
- SNLI、Amazon、Yelp 是**新领域、同任务**，应该叫领域适应，不是零样本任务泛化。
- 标签改名是**新标签、同任务**，测试的是输出词表的灵活性，不是任务理解。

论文自己用的是“zero-shot domain adaptation”和“zero-shot capabilities for text classification”，措辞是准确的。读者容易把它读成“模型会做没见过的任务”，这就过度了。

SNLI 的 62% 也值得单独看。SNLI 是三分类，多数类基线大约 34%；62% 明显高于随机，但离微调后的 87% 还有 25 个点。它说明 decaNLP 的表示有迁移价值，不说明零样本接近 SOTA。Amazon 82.1%、Yelp 80.8% 是二分类，基线 50%，这个提升更明显，但仍然是同任务迁移。

![迁移与零样本证据](images/fig07-transfer-zeroshot.png)

*图 7：三类证据。左：SNLI 上微调 87%、不微调 62%；中：Amazon 82.1%、Yelp 80.8%，均为零样本领域适应；右：英到捷克翻译与 NER 的迁移只有学习曲线，预训练模型收敛更快、最终更好，但论文没有给具体数值。*

## 10 | 单任务 SOTA：WikiSQL 的旁证

除了多任务，论文还有一个单任务结果：MQAN 在 WikiSQL 上刷新了 SOTA。

| 设置 | lfEM | 执行准确率 |
|---|---|---|
| 此前 SOTA（Dong 与 Lapata，2018） | 71.7 | 78.5 |
| MQAN 单任务 | 72.4 | 80.4 |

这是测试集结果；表 2 里的 72.6 是验证集，两者不要混。提升是 +0.7 lfEM、+1.9 执行准确率，幅度不大，但它是“通用问答架构不用 SQL 专用结构也能打”的证据。

为什么 WikiSQL 能成？一个直观解释是：SQL 被序列化成 token 序列，列名和值可以从上下文复制，SQL 关键字（SELECT、WHERE）从词表生成。多指针生成器正好覆盖这两种来源。lfEM 要求逻辑形式完全匹配，任何列名或条件错一个词就失败，所以 72.4 不是“差不多”，而是精确匹配的结果。

但这条证据的边界很清楚。第一，它是单任务设置，不是多任务；不能用来证明联合训练更好。第二，只在一个数据集上，不能外推到所有结构化任务。第三，提升只有 0.7 个 lfEM，换一个随机种子可能就没了；论文没有报告方差。

SQuAD 的单任务结果是 75.5 nF1（验证集），不是 SOTA。论文的措辞很克制：它“匹配第一波使用直接片段监督的 SQuAD 模型”，并且是“在 SQuAD 上训练、但不显式建模片段抽取的模型中最好的”。换句话说，它是一个有条件的“最好”，不是全面 SOTA。翻译 25.5 BLEU、摘要 24.0 ROUGE 也都是基线级，不是任务专用模型的水平。

所以单任务的证据是混合的：WikiSQL 强，SQuAD 有竞争力但不领先，翻译和摘要偏弱。论文用 WikiSQL 证明架构的通用性，但没有说它在所有任务上都强。

## 11 | 与相关工作：它站在哪些肩膀上

decaNLP 不是凭空出现的。它把几条线接在一起：

| 路线 | 代表工作 | 做法 | decaNLP 的差异 |
|---|---|---|---|
| 预训练表示迁移 | Word2Vec、GloVe、CoVe、ELMo、ULMFiT | 预训练表示或权重，迁到下游 | 从零训练，只用 GloVe |
| 多任务共享架构 | Collobert 与 Weston 2008；Hashimoto 等 2017；Luong 等 2015；Kaiser 等 2017 | 共享底层 + 任务头或模块 | 无任务专用模块，问题指定任务 |
| 零样本翻译 | Johnson 等 2017 | 多语言对联合训练 | 十个异构任务，不是语言对 |
| 灾难性遗忘 | EWC、PathNet、PackNet | 正则、路径、参数打包 | 不做特殊处理，靠联合训练 |
| 元学习 | MAML、记忆增强网络 | 学会学习 | 不是优化层面的元学习，用语言描述任务 |

论文对“第一”的措辞很小心：MQAN 是“第一个在如此多复杂 NLP 任务上取得合理性能、没有任务专用模块或参数、没有明显灾难性干扰、也不依赖句法树/词块/词性等中间表示的单一模型”。这个“第一”有明确限定：2018 年、这十个任务、这个“合理性能”的标准。它不是“第一个多任务模型”，也不是“第一个统一架构”。

与 Collobert 与 Weston 2008 的区别在任务规格：早期统一架构仍然给每个任务一个输出头，任务 ID 是结构的一部分；decaNLP 把任务写进问题，输出头也统一。与 Kaiser 等 2017 的 One model to learn them all 的区别在模态与模块化：后者跨图像、语音、文本，但用了模块化设计；decaNLP 坚持一套参数、纯文本。

与灾难性遗忘文献的区别更明显。EWC、PathNet、PackNet 都试图在学新任务时保护旧任务；decaNLP 不做任何保护，只靠联合训练和参数共享。论文说“几乎没有灾难性干扰”，但没有测遗忘：它没有比较“先训 A 再训 B”后的 A 性能。这是一个重要的缺口，后文会再提。

与元学习的关系是概念上的。MAML 学的是一个好的初始化，decaNLP 学的是一个能用语言描述任务的多任务模型。两者都在追求“快速适应新任务”，但机制不同：前者在参数空间，后者在输入空间。

## 12 | 为什么有效：四种解释与证据强度

论文没有给出机制证明，只给了经验结果。把可能的解释摆出来，能看清证据的边界。

| 解释 | 主张 | 支持证据 | 边界 |
|---|---|---|---|
| 问题即任务描述 | 问题文本告诉模型做什么 | 无任务 ID；标签改名；切换行为 | 问题可能是表面线索；无受控语义实验 |
| 参数共享与正则 | 共享参数迫使模型学通用表示 | 一个模型接近十个；QA-ZRE 提升 | 逐任务有输有赢；容量竞争 |
| 指针与生成的归纳偏置 | 复制/生成的选择匹配任务结构 | 问题指针修复 MNLI/MWSC；WikiSQL SOTA | 生成任务仍弱；贪心解码 |
| 任务覆盖与相关性 | 十个任务覆盖足够多格式 | 多任务对 QA-ZRE 有帮助 | 负迁移；先易课程失败；相关性未度量 |

第一种解释最符合论文的叙事：问题就是任务说明。支持它的是“没有任务 ID”这个设计，以及标签改名后模型仍能工作。但反证也存在：问题里的标签词、语言名、SQL 关键词都是强表面线索；论文没有做“把问题换成中性描述”或“只给任务 ID”的对照。所以“模型理解了任务”这个强主张，证据不足；“问题提供了任务线索”这个弱主张，证据充分。

第二种解释是参数共享。一个模型装下十个任务，参数量远少于十个模型；QA-ZRE 和 QA-SRL 还提升了。但共享也有代价：WikiSQL 和 IWSLT 明显下降。更准确的说法不是“共享总是更好”，而是“共享在相关任务上收益大于干扰”。

第三种解释是指针/生成的归纳偏置。这是证据最硬的一条：+CAtt 掉分、+QPtr 修复，是一个干净的架构消融；WikiSQL 的 SOTA 也说明“复制 + 生成”适合结构化输出。但它在生成任务上不够：IWSLT 只有 13.7 BLEU，CNN/DM 只有 24.6 ROUGE，说明指针/生成的选择不能弥补容量和预训练的不足。

第四种解释是任务覆盖。十个任务覆盖了抽取、生成、分类、结构化输出，格式足够多样，所以留出任务只是“近邻”。但论文没有度量任务相关性，也没有做任务子集消融；先易后难的课程失败，反而说明“任务多”不等于“任务好”。所以这条解释更像假设，不是结论。

把这四条放在一起，论文的立场其实是克制的：它证明这套配方在十个任务上可行，没有证明它为什么可行。最强的因果证据是架构消融和课程消融，不是零样本结果。读这篇论文时，应该把“有效”和“解释”分开。

## 13 | 局限与口径：十八件事

这篇论文的结论有明确边界。下面十八条，读数字时最好逐条对照。

- **预印本，单一机构**：arXiv 只有 v1，首页标注 Preprint. Work in progress.；本文按预印本对待。
- **没有参数量、算力、训练时间、硬件**：无法判断训练成本，也无法复现规模。
- **没有随机种子与方差**：表 2 每个单元格一个数；1–2 个点的差异可能只是噪声。
- **MWSC 太小**：80/82/100 条，二分类，接近随机；它在 decaScore 里占 100 分。
- **decaScore 等权相加**：1 点 BLEU 与 1 点 EM 不等价；它假设十个任务同等重要，但任务难度与可靠性并不相同。
- **单任务 decaScore 未定义**：本文的 586.1 是相加，不是论文数字；“接近十个单任务模型”是逐任务比较。
- **验证集与测试集混用风险**：表 2 是验证集；WikiSQL 72.4/80.4 是测试集；SQuAD 75.5 是验证集。
- **QA-ZRE 的零样本来自构造**：测试关系未在训练中出现，这是数据集设计，不是多任务自发涌现。
- **正文的“+11 F1”对不上表 2**：最高单任务 20.0，多任务 +QPtr 28.0，差 8.0；11 的口径不明。
- **领域适应不是任务泛化**：SNLI、Amazon、Yelp 的任务在训练中见过；不要把 62%、82.1% 读成“新任务零样本”。
- **SNLI 62% 远低于微调 87%**：零样本有迁移价值，但离 SOTA 还有 25 个点。
- **迁移只有曲线**：英到捷克、NER 只有 Figure 4，没有数值表，无法量化。
- **“不混淆任务”是抽样观察**：没有系统的混淆矩阵，不能证明所有边界都可靠。
- **任务识别可能靠表面线索**：问题里的标签词、语言名、SQL 关键词都是强线索；没有语义对照。
- **数据不平衡**：80 到 840,000；任务级轮转不等于样本级等权；论文没有消融采样策略。
- **预处理仍是任务特定**：小写、400 token 截断、MNLI 标签过滤、WOZ 训练/评测口径不同。
- **贪心解码**：没有 beam search；生成任务分数可能被低估。
- **从零训练，无大规模预训练**：与 BERT/T5 路线不同；绝对分数不能和今天比。

其中最容易被忽略的是“没有方差”和“MWSC 太小”。MWSC 只有 82 条验证样本、100 条测试样本；表 2 的 48.4 与 52.4 是验证集，差 4 个点，约 3 个样本。decaScore 把它和 SQuAD 等权，等于让一个高方差的小任务影响 100 分。读总分时，最好把 MWSC 单独拿掉，看看结论是否还成立。

另一个是“decaScore 的等权假设”。十个指标的量纲不同：BLEU 的 1 点、ROUGE 的 1 点、EM 的 1 点，难度并不相同。把它们的原始值相加，等于默认“每个任务、每个指标同等重要”。这是一种可解释的简化，不是中立的聚合。论文用逐任务表补足了这个缺陷，但摘要和标题更容易让人记住总分。

## 14 | 后视镜：decaNLP 在统一 NLP 史里的位置

把 decaNLP 放回时间线，会看得更清楚。

| 时间 | 工作 | 与 decaNLP 的关系 |
|---|---|---|
| 2017.06 | Attention Is All You Need | MQAN 用自注意力层，但主体仍是 BiLSTM |
| 2018.02 | ELMo | 预训练上下文表示；decaNLP 从零训练 |
| 2018.06 | GPT-1 | 生成式预训练 + 微调；与 decaNLP 同月 |
| 2018.06 | decaNLP / MQAN | 十任务问答统一 |
| 2018.10 | BERT | 双向预训练；统一架构但仍需任务头/微调 |
| 2019.10 | T5 | text-to-text 统一，任务前缀 |
| 2020 | UnifiedQA | 多种 QA 格式统一到一个模型 |
| 2021 | FLAN / T0 | 指令微调、零样本任务泛化 |
| 2022 | InstructGPT / Flan-PaLM | RLHF、规模化指令微调 |

decaNLP 提前做对了几件事。

第一，**任务可以写成文本**。它没有用任务 ID，而是用自然语言问题。这个想法后来在指令微调里成为主流：FLAN、T0、InstructGPT 都把任务描述放进输入。

第二，**不要任务专用头**。一套参数、一个输出空间、一个损失，这是后来 text-to-text 和 decoder-only 路线的共同选择。

第三，**混合输出需要指针**。抽取、生成、分类混在一起时，模型必须能选择复制还是生成。这个洞察在今天的 RAG、工具调用、结构化生成里仍然成立。

第四，**课程顺序很重要**。反课程学习的结果说明，多任务不是简单地把数据混在一起；任务顺序会改变共享表示。这个经验在后来的数据配方里反复出现。

但它也错过了几件关键的事。

第一，**规模与预训练**。decaNLP 从零训练 188 万条样本，而 BERT 在 33 亿词、T5 在 1 万亿 token 上预训练。后来的结论是：大规模预训练提供的语言知识，比多任务格式本身更重要。decaNLP 的“多任务”是知识来源，但它没有先学语言。

第二，**Transformer**。MQAN 的主体仍是 BiLSTM + coattention，自注意力只是其中一层。Transformer 的并行性和可扩展性，使它成为后来统一架构的基础；decaNLP 的架构没有跟上。

第三，**自由形式的指令**。decaNLP 的问题仍然是模板化的：翻译的问题是固定句式，SQL 的问题是固定句式。FLAN/T0 用的是更自由、更多样的自然语言指令，覆盖面更广。decaNLP 是“任务写成问题”的早期版本，不是指令微调的完整形态。

第四，**评测的规模化**。decaNLP 只有十个数据集、十个指标；后来的指令微调用上千个任务、几十个基准。decaScore 的等权相加，在大规模评测里不够用。

所以 decaNLP 的历史位置，更像是“统一 NLP 的一个早期原型”，而不是主线祖先。它证明了四件事：任务可以写成文本、一个模型可以没有任务专用头、混合输出需要指针、课程顺序会影响共享表示。它没有证明：这套方法能扩展到任意任务、能靠多任务替代预训练、能在绝对分数上竞争。

![decaNLP 的时间线位置](images/fig08-timeline.png)

*图 8：decaNLP 在统一 NLP 时间线上的位置。它比 BERT 早不到四个月，提出“任务写成问题”；但后来的主线是“大规模预训练 + Transformer + 自由指令”，decaNLP 的 LSTM 架构和从零训练被超越。*

## 15 | 工程清单：如果今天要复现或借鉴

| 环节 | 建议 | 理由 |
|---|---|---|
| 任务选择 | 只统一能自然写成（上下文、问题、答案）的任务 | 翻译、对话、SQL 也能序列化，但格式成本不同 |
| 任务描述 | 把标签选项、目标语言、输出格式写进问题 | 这是无任务 ID 的关键 |
| 输出空间 | 统一为 token 序列；结构化输出序列化 | 一个损失、一个解码器 |
| 模型 | 上下文与问题分开编码；加问题指针 | +CAtt 掉分，+QPtr 修复 |
| 混合输出 | 词表生成 + 上下文复制 + 问题复制 | 分类、抽取、生成都要覆盖 |
| 数据平衡 | 任务级采样；记录每任务曝光 | 80 到 840k 的不平衡 |
| 训练顺序 | 先用高资源锚点任务热身，再联合 | SQuAD 先行 +9.0 |
| 课程 | 不要先易后难 | 先易课程 −63.1 |
| 评测 | 逐任务 + 总分；报告方差 | decaScore 会掩盖任务差异 |
| 零样本 | 区分新任务、新领域、新标签 | 三者证据强度不同 |
| 复现 | 报告参数、算力、种子、预处理 | 论文缺这些 |

如果只能记一条：**先保证“复制/生成”的切换正确，再谈多任务。** MQAN 的分数起落，很大程度上由问题指针决定；没有它，分开编码会让分类任务崩掉。多任务是放大器，不是万能药。

## 16 | 关键数字与口径速查

| 数字 | 出处 | 说明 |
|---|---|---|
| 10 | 摘要 | 任务数；每个任务一个数据集 |
| 1,876,717 | 表 1 相加 | 十个训练集总样本数，约 188 万 |
| 0–1000 | §2 | decaScore 范围，十个 0–100 指标相加 |
| 571.7 | 表 2 | 最佳多任务 decaScore，SQuAD 先行 |
| 562.7 | 表 2 | 完全联合的 decaScore |
| 499.6 | 表 3 | 先易后难课程的 decaScore |
| 586.1 | 本文相加 | 十个单任务 +QPtr 之和，非论文数字 |
| 75.5 / 74.3 | 表 2 | SQuAD 单任务 / 多任务 nF1，验证集 |
| 25.5 / 13.7 | 表 2 | IWSLT 单任务 / 多任务 BLEU |
| 72.6 / 58.7 | 表 2 | WikiSQL 单任务 / 多任务 lfEM，验证集 |
| 72.4 / 80.4 | §4.1 | WikiSQL 测试集 lfEM / 执行准确率 |
| 71.7 / 78.5 | §4.1 | 此前 WikiSQL SOTA |
| 15.6 / 34.7 | 表 2 | QA-ZRE 单任务 / 多任务 cF1 |
| 87 / 62 | §4.3 | SNLI 微调 / 零样本 EM |
| 82.1 / 80.8 | §4.3 | Amazon / Yelp 零样本 EM |
| 50,000 | 附录 B | 生成词表大小 |
| 400 | 附录 B | 输入维度：GloVe 300 + 字符 100 |
| 200 / 150 / 3 | 附录 B | 内部维度 / FFN 隐层 / 注意力头数 |
| 400 | 附录 B | SQuAD 与 CNN/DM 的上下文截断 |
| 10,000 | 附录 B | batch token 预算 |
| 2.5e-3 | 附录 B | 峰值学习率，800 步 warmup |

十二条口径提醒：

- **571.7 是验证集 decaScore**：不是测试集；WikiSQL 的 72.4 才是测试集。
- **586.1 是本文相加**：论文没有单任务 decaScore；不要把它当成官方对照。
- **72.4 与 72.6 不是同一个数**：72.4 是 WikiSQL 测试集 lfEM，72.6 是表 2 验证集。
- **87% 不是零样本**：SNLI 微调后 87%，零样本是 62%。
- **34.7 不是“零样本关系抽取 SOTA”**：它是 +ACurr 的验证集 cF1，QA-ZRE 的零样本来自数据集构造。
- **“+11 F1”对不上表 2**：最高单任务 20.0，多任务 +QPtr 28.0，差 8.0；正文口径不明。
- **十个任务不等于十种能力**：每个任务一个数据集，数据集边界就是任务边界。
- **decaScore 等权**：MWSC 只有 100 条测试样本，也在总分里占 100 分。
- **任务级轮转不等于样本级等权**：80 条的 MWSC 与 84 万的 QA-ZRE 出 batch 频率相同。
- **“无任务专用模块”不等于无任务工程**：预处理仍是任务特定的。
- **没有方差**：每个单元格一个数，1–2 点差异可能是噪声。
- **贪心解码**：没有 beam search，生成任务分数可能偏低。

五个容易误读的数字：

- **571.7**：是 decaScore 总分，不是某个任务的分数，也不是百分比。
- **10,500×**：是 QA-ZRE 与 MWSC 的训练样本比，不是模型参数量比。
- **+19.1**：是 QA-ZRE 上多任务 +ACurr 相对单任务 +QPtr 的提升，不是相对 GPT-3 或 SOTA。
- **62%**：是 SNLI 零样本 EM，不是微调后的 87%，也不是三分类的“准确率上限”。
- **72.4**：是 WikiSQL 测试集 lfEM，不是执行准确率；执行准确率是 80.4。

三个账本，最后再对一次：

| 账本 | 收入 | 支出 | 净结论 |
|---|---|---|---|
| 统一账 | 十个任务一个格式、一套参数、一个损失 | 预处理仍任务特定；结构化输出要序列化 | 模型层统一成立，数据层没有完全统一 |
| 多任务账 | 总量接近十个单任务；QA-ZRE +19.1；WikiSQL 单任务 SOTA | WikiSQL −13.9、IWSLT −11.8；逐任务不均衡 | 多任务是交易，不是免费午餐 |
| 零样本账 | QA-ZRE 新关系；SNLI 62%；Amazon 82.1%、Yelp 80.8%；标签改名可用 | 领域适应不是任务泛化；62% 远低于 87% | 有迁移价值，但不是通用零样本 |

## 参考文献

1. McCann, B., Keskar, N. S., Xiong, C., Socher, R. The Natural Language Decathlon: Multitask Learning as Question Answering. arXiv:1806.08730, 2018.
2. Xiong, C., Zhong, V., Socher, R. Dynamic Coattention Networks for Question Answering. ICLR 2017.
3. See, A., Liu, P. J., Manning, C. D. Get to the Point: Summarization with Pointer-Generator Networks. ACL 2017.
4. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., Polosukhin, I. Attention Is All You Need. NeurIPS 2017.
5. Hochreiter, S., Schmidhuber, J. Long Short-Term Memory. Neural Computation, 9(8):1735–1780, 1997.
6. Graves, A., Schmidhuber, J. Framewise Phoneme Classification with Bidirectional LSTM and Other Neural Network Architectures. Neural Networks, 18(5–6):602–610, 2005.
7. Pennington, J., Socher, R., Manning, C. D. GloVe: Global Vectors for Word Representation. EMNLP 2014.
8. Hashimoto, K., Xiong, C., Tsuruoka, Y., Socher, R. A Joint Many-Task Model: Growing a Neural Network for Multiple NLP Tasks. EMNLP 2017.
9. Caruana, R. Multitask Learning. Machine Learning, 28(1):41–75, 1997.
10. Collobert, R., Weston, J. A Unified Architecture for Natural Language Processing: Deep Neural Networks with Multitask Learning. ICML 2008.
11. Collobert, R., Weston, J., Bottou, L., Karlen, M., Kavukcuoglu, K., Kuksa, P. Natural Language Processing (Almost) from Scratch. JMLR, 12:2493–2537, 2011.
12. Luong, M.-T., Le, Q. V., Sutskever, I., Vinyals, O., Kaiser, L. Multi-Task Sequence to Sequence Learning. arXiv:1511.06114, 2015.
13. Kaiser, L., Gomez, A. N., Shazeer, N., Vaswani, A., Parmar, N., Jones, L., Uszkoreit, J. One Model to Learn Them All. arXiv:1706.05137, 2017.
14. Johnson, M., Schuster, M., Le, Q. V., Krikun, M., Wu, Y., Chen, Z., et al. Google's Multilingual Neural Machine Translation System: Enabling Zero-Shot Translation. TACL, 5:339–351, 2017.
15. Ruder, S., Bingel, J., Augenstein, I., Søgaard, A. Sluice Networks: Learning What to Share between Loosely Related Tasks. arXiv:1705.08142, 2017.
16. Kirkpatrick, J., Pascanu, R., Rabinowitz, N., Veness, J., Desjardins, G., Rusu, A. A., et al. Overcoming Catastrophic Forgetting in Neural Networks. PNAS, 114(13):3521–3526, 2017.
17. McCloskey, M., Cohen, N. J. Catastrophic Interference in Connectionist Networks: The Sequential Learning Problem. Psychology of Learning and Motivation, 24:109–165, 1989.
18. Fernando, C., Banarse, D., Blundell, C., Zwols, Y., Ha, D., Rusu, A. A., Pritzel, A., Wierstra, D. PathNet: Evolution Channels Gradient Descent in Super Neural Networks. arXiv:1701.08734, 2017.
19. Mallya, A., Lazebnik, S. PackNet: Adding Multiple Tasks to a Single Network by Iterative Pruning. CVPR 2018.
20. Finn, C., Abbeel, P., Levine, S. Model-Agnostic Meta-Learning for Fast Adaptation of Deep Networks. ICML 2017.
21. Schmidhuber, J. Evolutionary Principles in Self-Referential Learning, or on Learning How to Learn: The Meta-Meta-... Hook. PhD thesis, Technische Universität München, 1987.
22. Thrun, S., Pratt, L. Learning to Learn: Introduction and Overview. Springer, 1998.
23. Rajpurkar, P., Zhang, J., Lopyrev, K., Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016.
24. Cettolo, M., Niehues, J., Stüker, S., Bentivogli, L., Cattoni, R., Federico, M. The IWSLT 2016 Evaluation Campaign. IWSLT 2016.
25. Hermann, K. M., Kociský, T., Grefenstette, E., Espeholt, L., Kay, W., Suleyman, M., Blunsom, P. Teaching Machines to Read and Comprehend. NeurIPS 2015.
26. Nallapati, R., Zhou, B., dos Santos, C. N., Gülçehre, Ç., Xiang, B. Abstractive Text Summarization Using Sequence-to-Sequence RNNs and Beyond. CoNLL 2016.
27. Williams, A., Nangia, N., Bowman, S. R. A Broad-Coverage Challenge Corpus for Sentence Understanding through Inference. NAACL 2018.
28. Socher, R., Perelygin, A., Wu, J., Chuang, J., Manning, C. D., Ng, A., Potts, C. Recursive Deep Models for Semantic Compositionality over a Sentiment Treebank. EMNLP 2013.
29. Radford, A., Józefowicz, R., Sutskever, I. Learning to Generate Reviews and Discovering Sentiment. arXiv:1704.01444, 2017.
30. He, L., Lewis, M., Zettlemoyer, L. Question-Answer Driven Semantic Role Labeling: Using Natural Language to Annotate Natural Language. EMNLP 2015.
31. Levy, O., Seo, M., Choi, E., Zettlemoyer, L. Zero-Shot Relation Extraction via Reading Comprehension. CoNLL 2017.
32. Wen, T.-H., Vandyke, D., Mrkšić, N., Gašić, M., Rojas-Barahona, L. M., Su, P.-H., Ultes, S., Young, S. A Network-Based End-to-End Trainable Task-Oriented Dialogue System. EACL 2017.
33. Zhong, V., Xiong, C., Socher, R. Seq2SQL: Generating Structured Queries from Natural Language Using Reinforcement Learning. arXiv:1709.00103, 2017.
34. Levesque, H. J., Davis, E., Morgenstern, L. The Winograd Schema Challenge. KR 2012.
35. Winograd, T. Understanding Natural Language. Cognitive Psychology, 3(1):1–191, 1972.
36. Min, S., Seo, M. J., Hajishirzi, H. Question Answering through Transfer Learning from Large Fine-Grained Supervision Data. ACL 2017.
37. Kim, S., Hong, J.-H., Kang, I., Kwak, N. Semantic Sentence Matching with Densely-Connected Recurrent and Co-Attentive Information. arXiv:1805.11360, 2018.
38. Bowman, S. R., Angeli, G., Potts, C., Manning, C. D. A Large Annotated Corpus for Learning Natural Language Inference. EMNLP 2015.
39. Kotzias, D., Denil, M., de Freitas, N., Smyth, P. From Group to Individual Labels Using Deep Features. KDD 2015.
40. Peters, M. E., Neumann, M., Iyyer, M., Gardner, M., Clark, C., Lee, K., Zettlemoyer, L. Deep Contextualized Word Representations. NAACL 2018.
41. Howard, J., Ruder, S. Universal Language Model Fine-Tuning for Text Classification. ACL 2018.
42. McCann, B., Bradbury, J., Xiong, C., Socher, R. Learned in Translation: Contextualized Word Vectors. NeurIPS 2017.
43. Devlin, J., Chang, M.-W., Lee, K., Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019.
44. Radford, A., Narasimhan, K., Salimans, T., Sutskever, I. Improving Language Understanding by Generative Pre-Training. 2018.
45. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., Liu, P. J. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 21:1–67, 2020.
46. Khashabi, D., Khot, T., Sabharwal, A., Tafjord, O., Clark, P., Hajishirzi, H. UnifiedQA: Crossing Format Boundaries with a Single QA System. EMNLP Findings 2020.
47. Wei, J., Bosma, M., Zhao, V. Y., Guu, K., Yu, A. W., Lester, B., Du, N., Dai, A. M., Le, Q. V. Finetuned Language Models Are Zero-Shot Learners. ICLR 2022.
48. Sanh, V., Webson, A., Raffel, C., Bach, S. H., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization. ICLR 2022.
49. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022.
50. Chung, H. W., Hou, L., Longpre, S., et al. Scaling Instruction-Finetuned Language Models. JMLR, 25:1–53, 2024.
