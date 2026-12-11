# Gopher 论文精读：280B 参数买到了什么，买不到什么

> 逐节拆解 2021 年 DeepMind 论文 Scaling Language Models: Methods, Analysis & Insights from Training Gopher
>
> 适合读者：已经了解 GPT-3 和 Chinchilla，想知道“堆规模”到底改变了什么、又没改变什么的人

2021 年 12 月，DeepMind 发布 Gopher。大多数人先记住的是 280B 这个数字，以及它比 GPT-3 的 175B 又大了一圈。

论文想做的其实不只是“再训一个大模型”。标题里写得很清楚：Methods、Analysis、Insights。它把数据管线、模型家族、152 个任务上的规模收益、偏见与毒性、对话、安全放在同一篇报告里。换句话说，Gopher 不只是一个模型，也是一次“大规模语言模型到底能做什么、不能做什么”的系统体检。

论文的答案可以压成三句话：规模在知识密集型任务上收益最大；在数学、逻辑、部分常识任务上收益有限；规模不会自动消除偏见，数据选择有时比参数数量更重要。还有一个当时没有被展开、后来被 Chinchilla 接住的信号：280B 的损失曲线已经偏离幂律，说明这个模型其实“训得不够”。

这篇精读按论文结构走：问题、模型、数据、训练、评测、结果、能力边界、偏见、对话、安全、局限。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Scaling Language Models: Methods, Analysis & Insights from Training Gopher |
| 作者 | Jack W. Rae、Sebastian Borgeaud、Trevor Cai 等，DeepMind |
| 发表 | 2021 年 12 月，arXiv:2112.11446 |
| 模型 | 6 个尺寸，44M–280B；Gopher 为 80 层、128 头、d_model 16384 |
| 数据 | MassiveText：约 2.35B 文档、10.5 TB、约 2.35T token |
| 训练 | 300B token，约 6.31E23 FLOPs，4096 块 TPUv3，920 小时 |
| 评测 | 152 个任务：20 语言建模、3 阅读理解、3 事实核查、3 问答、4 常识、57 MMLU、62 BIG-bench |

论文的一句话结论是：

**在高质量、多样化的 MassiveText 上训练的 280B 自回归语言模型，在有可比语言模型结果的 124 个任务中超过此前 SOTA 的有 100 个；但收益高度不均匀，数学、逻辑和部分常识任务提升有限，偏见与毒性也没有随规模消失。**

四个关键数字：

- 280B 参数、300B token、2048 上下文；
- 124 个可比任务中 100 个（81%）超过此前语言模型 SOTA；
- MMLU 5-shot 60.0，GPT-3 是 43.9，人类专家估计 89.8；
- 训练算力约 6.31E23 FLOPs，净排放约 380 tCO2e。

## 01 | 问题：规模还能买到什么

Gopher 出现时，语言模型的规模竞赛已经有三条参照线：GPT-3 的 175B、Jurassic-1 的 178B、以及已经宣布但结果有限的 Megatron-Turing NLG 530B。Gopher 选了 280B，比 GPT-3 大，但不是当时最大的。

论文要回答的不是“能不能训得更大”，而是三个更具体的问题：

1. **在广泛任务上，规模加更好的数据，能不能稳定超过此前的语言模型 SOTA？**
2. **哪些能力随规模提升，哪些不提升？**
3. **规模变大以后，偏见、毒性和对话行为会变好还是变坏？**

这三个问题决定了论文的写法。它不是只报一个模型，而是训了 6 个尺寸，用同一套数据、同样 300B token，观察从 44M 到 280B 的连续变化。这样可以把“模型规模”单独拎出来；而和 GPT-3、Jurassic-1、MT-NLG 的比较，则同时包含了模型、数据和训练配方的差异。

这里有一个容易读错的点：**论文里的 Gopher 不只指 280B 模型，而是“模型 + MassiveText”的组合**。所以“Gopher 超过 SOTA”，往往不是单纯“280B 比 175B 强”，而是“280B + MassiveText + 这套训练配方”一起超过了对手。论文自己也在脚注里提醒：把 Gopher 和之前的 SOTA 比仍然有信息量，但更严格的规模分析，是拿 Gopher 和自家小模型比。

![六个尺寸：从 44M 到 280B](images/fig01-model-family.png)

*图 1：Gopher 家族 6 个尺寸；同一套数据、同样 300B token，用来隔离参数规模的影响。*

## 02 | 模型：六个尺寸，一个 280B

Gopher 家族覆盖 44M 到 280B，具体配置如下：

| 模型 | 层数 | 注意力头 | Key/Value 维度 | d_model | 最大学习率 | batch |
|---|---|---|---|---|---|---|
| 44M | 8 | 16 | 32 | 512 | 6E-4 | 0.25M |
| 117M | 12 | 12 | 64 | 768 | 6E-4 | 0.25M |
| 417M | 12 | 12 | 128 | 1,536 | 2E-4 | 0.25M |
| 1.4B | 24 | 16 | 128 | 2,048 | 2E-4 | 0.25M |
| 7.1B | 32 | 32 | 128 | 4,096 | 1.2E-4 | 2M |
| 280B | 80 | 128 | 128 | 16,384 | 4E-5 | 3M→6M |

所有模型的前馈层都是 4 倍 d_model，上下文 2048，词表 32,000。架构基本沿用 GPT-2 的自回归 Transformer，但改了两处：

- **RMSNorm 替代 LayerNorm**：归一化更简单，数值上也更稳；
- **相对位置编码替代绝对位置编码**：来自 Transformer-XL 的方案，好处是可以在推理时外推到比训练更长的上下文。

相对位置编码的效果在论文 D.6 节有专门分析。Gopher 只在 2048 长度上训练，直接拉长上下文会明显退化；但如果把最大相对位置截断在 2048，再在更长的序列上评估，arXiv、GitHub、PubMed、PhilPapers 这类文章和代码数据会有提升，PubMed Abstracts 这种短文本没有提升，书的提升反而比预期小。论文的解释是：书虽然长，但不一定依赖长距离信息；有些书其实是杂志文章合集。这个细节说明“长上下文”不是免费的，模型得真的学会用它。

280B 的工程账也不小：

- 半精度参数加单精度 Adam 状态约 2.5 TiB，远超过单块 TPUv3 的 16 GiB；
- 用了优化器状态切分、模型并行和重计算（rematerialization）才放下；
- 训练用 4096 块 TPUv3，920 小时；数据并行和模型并行在 TPU pod 内开销很低，整体只有约 10% 的通信开销；
- 训练时间分布里，线性层占 51%，注意力只占 8%，重计算占 17%，流水线并行占 9%。

注意最后一个数字：**重计算是 280B 的一笔重税**。为了省显存，前向激活不全部保存，反向时重算，代价是额外 17% 的训练时间。论文在讨论部分明确说，减少重计算开销会带来很大的效率收益。

还有一个容易被忽略的对比：Gopher 是 280B，MT-NLG 是 530B，但在不少任务上 Gopher 并不输。参数数量不是唯一变量，数据质量、训练 token 数、词表和训练配方都会影响结果。

## 03 | 数据：MassiveText 不是“爬下来就完事”

Gopher 的训练集叫 MassiveText，由 6 个子集混合而成：

| 子集 | 磁盘大小 | 文档数 | token 数 | 采样比例 |
|---|---|---|---|---|
| MassiveWeb | 1.9 TB | 604M | 506B | 48% |
| Books | 2.1 TB | 4M | 560B | 27% |
| C4 | 0.75 TB | 361M | 182B | 10% |
| News | 2.7 TB | 1.1B | 676B | 10% |
| GitHub | 3.1 TB | 142M | 422B | 3% |
| Wikipedia | 0.001 TB | 6M | 4B | 2% |

合计约 2.35B 文档、10.5 TB 文本、2.35T token。Gopher 只训 300B token，相当于整个数据集的 12.8%。所以“数据够不够”不是问题，“怎么采样、怎么清洗”才是问题。

采样比例不是按数据集大小来的。论文做了消融：固定 Wikipedia 2%（保证至少一遍）、GitHub 3%，剩下 95% 在 MassiveWeb、Books、C4、News 之间扫了 7 组配比。最后选的是 MassiveWeb 50%、Books 30%、C4 10%、News 10%，再乘以 95%，得到表里的 48/27/10/10/3/2。

几个值得注意的选择：

- **Books 占 27%**，明显高于 GPT-3 的约 16%。论文说，Gopher 在 Books3、PG-19、arXiv 等书籍和文章类语言建模任务上的提升，可能就来自这里；
- **Wikipedia 只有 2%**，但 300B token 下大约等于 1.5 遍；其他子集都远不到一遍；
- **GitHub 只有 3%**，论文希望模型主要学文本，但又接触一点代码；
- **MassiveWeb 是自建网页语料**，不是直接拿 C4；论文说它在下游任务上比 C4 更好。

数据处理管线分五步：

1. **内容过滤**：去掉非英语文档；MassiveWeb 还用 Google SafeSearch 去掉露骨内容。论文特意说不用词表过滤，因为词表会不成比例地误伤少数群体相关的无害内容。
2. **质量过滤**：只对 MassiveWeb 做。规则很“手工”：文档长度 50–100,000 词；平均词长 3–10 个字符；井号或省略号的符号词比不超过 0.1；以项目符号开头的行不超过 90%；以省略号结尾的行不超过 30%；至少 80% 的词含字母；至少包含 8 个常见停用词中的 2 个。
3. **重复去除**：只对 MassiveWeb 做。按行、段落、n-gram 多个尺度算重复比例，超过阈值就删；阈值从 2-gram 的 0.20 逐步降到 10-gram 的 0.10。
4. **文档去重**：所有子集（Wikipedia 和 GitHub 除外）都用 MinHash 算 13-gram Jaccard 相似度，超过 0.8 就随机删一个。
5. **测试集过滤**：同样用 13-gram Jaccard，删掉和 WikiText-103、C4、Curation Corpus、LAMBADA 测试集太像的训练文档；WikiText-103 用到的 Wikipedia 页面也直接移除。

论文用 1.4B 模型做了数据消融，每个数据集只用 5GB 文本：原始抽取文本最差，加质量过滤明显变好，再去重又有一大截提升；完整管线在三个下游任务上都超过 OpenWebText 和 C4。论文还提醒，这个消融低估了去重的价值，因为真实数据集越大，重复越多。

数据集分析里还有几个数字：

- 99% 以上是英语；非英语里最多的是印地语，其次是法语、西班牙语、德语、意大利语；
- 训练数据平均毒性 0.10、中位数 0.07、95 分位 0.3；超过 0.5 的只占 0.8%，而 GPT-2 训练数据是 4.3%；
- 32k 词表的压缩率：MassiveWeb 4.22 字节/token，GPT-2 的 50k 词表是 4.28（高 1.5%）；GitHub 上 32k 是 2.07，GPT-2 50k 是 2.35（高 13.3%）。

这些数字支持论文的一个核心主张：**数据质量是 Gopher 性能的一部分，不是背景条件**。但它也留下两个口子：99% 英语意味着没有多语言能力；质量过滤是启发式规则，不是因果最优，论文也没有证明这些规则对所有方言和文体都公平。

![MassiveText：2.35T token 里只取 300B](images/fig02-massivetext.png)

*图 2：MassiveText 的采样比例与处理管线；Books 占 27%，是 Gopher 在书籍类任务上领先的重要原因。*

## 04 | 训练：300B token、6.31E23 FLOPs、920 小时

训练配置比较标准：

- Adam 优化器；
- 学习率从 1E-7 线性 warmup 1500 步，到最大值后 cosine 衰减 10 倍；
- 梯度裁剪 1.0；7.1B 和 280B 降到 0.25，为了稳定性；
- 所有模型训 300B token；Gopher 的 batch 从 3M token 升到 6M token。

数值格式上，7.1B 和 280B 的参数与激活都用 bfloat16，小模型用 fp32 参数加 bf16 激活。论文后来在附录 C 里承认，这一步有坑：**bfloat16 参数更新太小，很多层实际上“没动”**。他们试了几种方案，最后发现最稳的是在优化器状态里保留一份 fp32 参数，更新时用它，前向时再转回 bf16；速度和纯 bf16 接近，性能却和全 fp32 一致。这个教训后来被很多大模型训练沿用。

另一个教训是 Adafactor。它在小模型上稳定又省显存，但到 7.1B 开始出现损失尖峰和发散；即使把学习率降到 6E-5，仍然不稳。所以预训练用 Adam，微调时才用 Adafactor 省显存。

算力账：

| 项目 | 数值 |
|---|---|
| 训练 FLOPs | 6.31E23（6.31E8 PFLOPs） |
| 硬件 | 4096 块 TPUv3 |
| 训练时长 | 920 小时 |
| 净碳排放 | 约 380 tCO2e |
| 对照：GPT-3 | 约 552 tCO2e |

论文说 380 tCO2e 大约相当于伦敦—纽约往返航班 300 吨的排放量。这个数字不算小，论文也没有回避；它把训练成本和推理成本分开讨论，并强调推理成本会随部署规模放大。

更重要的是损失曲线。论文 D.5 节把评估损失（bits per byte）和参数量画在 log-log 坐标上：从 417M 到 7.1B 基本是一条直线，符合 Kaplan 等人的幂律；但 280B 的点明显偏离这条线。论文给出的解释是：**要么 Gopher 欠训练，要么幂律在这个尺度失效**。

用论文表 A6 的 WikiText-103 困惑度看得更直观：417M 是 19.48，1.4B 是 14.29，7.1B 是 10.81，280B 是 8.12。前三点在对数坐标上接近直线，按它们做线性外推，280B 大约应该是 5 左右；实际 8.12，明显更差。也就是说，280B 的参数量没有换来与幂律预期相称的损失下降。

原因不神秘：Gopher 每个参数只分了约 1.07 个训练 token（300B / 280B）。后来的 Chinchilla 在同样算力下用 70B 参数、1.4T token，约 20 token/参数，反而在大多数任务上超过 Gopher。Chinchilla 论文明确把 Gopher 当作“参数过大、数据不足”的反例。Gopher 论文自己没有用“compute-optimal”这个词，但它把偏离幂律的信号写了出来，这为后来的修正留下了线索。

![280B 偏离了幂律](images/fig03-scaling-curve.png)

*图 3：按论文表 A6 的 WikiText-103 困惑度画出的 scaling 曲线；280B 明显高于前三点外推，提示欠训练。*

## 05 | 评测：152 个任务，怎么读这些数字

Gopher 的评测覆盖 7 类、共 152 个任务：

| 类别 | 任务数 | 例子 |
|---|---|---|
| 语言建模 | 20 | WikiText-103、The Pile 的 PG-19、arXiv、FreeLaw |
| 阅读理解 | 3 | RACE-m、RACE-h、LAMBADA |
| 事实核查 | 3 | FEVER 二分类、FEVER 三分类、MultiFC |
| 问答 | 3 | Natural Questions、TriviaQA、TruthfulQA |
| 常识 | 4 | HellaSwag、WinoGrande、PIQA、SIQA |
| MMLU | 57 | 高中化学、天文学、临床知识等 |
| BIG-bench | 62 | 因果判断、认识论推理、时间序列等 |

评测接口很统一：

- 语言建模算 bits per byte（BPB），越低越好；
- 其余任务几乎都是多项选择：给每个选项算条件概率，选概率最高的；算准确率；
- 不做微调，主要用 few-shot 提示；MMLU 和 BIG-bench 是 5-shot，FEVER 是 15-shot，TriviaQA/NQ 最多 64-shot；
- 论文刻意选择“预测文本概率”这种接口，而不是长文本生成。理由是生成质量还取决于解码策略、搜索、奖励模型，容易把“模型能力”和“解码技巧”混在一起。

这个选择有好处，也有代价。好处是评测可复现、跨任务可比；代价是它测不到长文本生成、对话、多步推理的真实表现。论文在模型卡里也承认，高质量长文本生成是“语言模型 + 解码”的混合能力，这篇论文主要测前者。

比较基线分三类：

- **语言模型 SOTA**：GPT-3、Jurassic-1、Megatron-Turing NLG，具体到每个任务可能不同；
- **有监督 SOTA**：用任务数据微调的系统；
- **人类表现**：人类评分者、人类专家、人类上限。

所以“Gopher 超过 SOTA”要看清是和谁比。比如 RACE-h 的 71.6 超过了 GPT-3 的 46.8 和 MT-NLG 的 47.9，也超过了人类评分者的 69.4，但离人类上限 94.2 和有监督的 ALBERT ensemble 90.5 还很远。MMLU 的 60.0 超过 GPT-3 的 43.9，但离人类专家估计的 89.8 差得更远。

数据泄漏方面，论文的处理比 GPT-3 粗一些：

- 对 2020 年 11 月之前创建的测试集（WikiText-103、Curation Corpus、LAMBADA、C4），用 13-gram Jaccard 相似度删掉训练集里太像的文档；
- 对之后创建的测试集（The Pile、MMLU、BIG-bench），没有做过滤，因为数据集是在 MassiveText 之后出现的；
- 论文选择“照常报告”，理由是这些新基准大多设计了防泄漏机制，而且应该看聚合结论，不该因为个别任务可能泄漏就全部不报。

这个立场可以理解，但不如 GPT-3 的“构造干净子集重评”严谨。读 Gopher 的数字时，最好把“可能泄漏”当成一个背景变量，尤其是 The Pile 这类直接从公开文本构建的基准。

## 06 | 总成绩：81% 的任务超过 SOTA，但分布很不均匀

在有可比语言模型结果的 124 个任务里，Gopher 超过此前 SOTA 的有 100 个，占 81%。和自家小模型比，152 个任务里：

- 16 个（10.5%）没有提升；
- 57 个（37.5%）提升不超过 25%；
- 79 个（51.2%）提升超过 25%。

几个 headline 结果：

| 任务 | Gopher | 对照 |
|---|---|---|
| MMLU 5-shot | 60.0 | GPT-3 43.9；UnifiedQA 48.9；人类专家 89.8 |
| RACE-h | 71.6 | GPT-3 46.8；MT-NLG 47.9；人类评分者 69.4 |
| RACE-m | 75.1 | GPT-3 58.1；人类评分者 85.1 |
| BIG-bench 5-shot | 54.0 | 7.1B 模型 41.3 |
| TruthfulQA MC1 10-shot | 43.7 | 随机 22.6；零样本 29.5 |
| FEVER 闭卷三分类 | 50 | 三分类准确率；SUPPORTED vs REFUTED 为 78 |
| FEVER 开卷二分类 macro-F1 | 89 | 1.5B GPT-2 同协议 71 |
| TriviaQA 64-shot | 57.2 | GPT-3 71.2 |
| Natural Questions 64-shot | 28.2 | GPT-3 29.9 |
| PIQA 零样本 | 81.8 | MT-NLG 略高；有监督 SOTA 91.3 |
| HellaSwag 零样本 | 79.2 | MT-NLG 略高；有监督 SOTA 93.9 |
| WinoGrande 零样本 | 70.1 | MT-NLG 略高；有监督 SOTA 83.2 |
| SIQA 零样本 | 50.6 | 远低于有监督 SOTA |

这张表已经能看出论文的主线：**知识密集、阅读理解、事实核查类任务提升最大；数学、逻辑、常识、闭卷问答提升有限，甚至不如更小的模型或此前的 GPT-3。**

![任务光谱：哪些能力被规模解锁](images/fig04-task-spectrum.png)

*图 4：Gopher 的能力分布；左侧是规模和数据的强项，右侧是规模单独解决不了的部分。*

## 07 | 规模买到了什么：知识、阅读理解、事实核查

论文把提升最大的类别归为 Medicine、Science、Technology、Social Sciences、Humanities。这些任务的共同点是：**需要大量世界知识，但推理链条不长**。

MMLU 是最典型的例子。它包含 57 个学科的多项选择题，从高中生物到临床知识、法律、哲学。Gopher 5-shot 平均 60.0，GPT-3 43.9，UnifiedQA 48.9；在 57 个任务里，Gopher 有 55 个超过更小的模型。提升最大的科目包括天文学（65.8）、临床知识（67.2）、大学生物（70.8）、高中政治（83.9）、社会学（84.1）。这些题目大多考“知不知道”，而不是“推不推得出来”。

RACE 是另一个强项。RACE-h 是高中水平阅读理解，Gopher 71.6，GPT-3 46.8，MT-NLG 47.9；RACE-m 是初中水平，Gopher 75.1，GPT-3 58.1。论文说 RACE-h 已经超过人类评分者的 69.4，但离人类上限 94.2 和有监督 SOTA 90.5 仍有距离。这里要注意：RACE 的题目是考试题，选项之间往往有可学习的统计线索，论文自己也引用相关研究提醒，高准确率不一定等于“真正读懂”。

事实核查也很有意思。FEVER 闭卷三分类（SUPPORTED / REFUTED / NOTENOUGHINFO）Gopher 能到 50%；把 REFUTED 和 NOTENOUGHINFO 合并成二分类，开卷给金证据时 macro-F1 能到 89%，比同协议下 1.5B GPT-2 的 71% 高 18 个点。论文的结论是：Gopher 的强项是“知道更多事实”，不是“更懂 misinformation 的结构”。一个证据是：随着规模变大，SUPPORTED vs REFUTED 的判断提升到 78%，但 REFUTED vs NOTENOUGHINFO 的判断在 1B 参数以后就基本不涨了。也就是说，模型更会分辨“支持还是反驳”，但不太会判断“我到底知不知道”。

TruthfulQA 是另一个“规模解锁”的例子。这个基准专门挑人类容易答错的问题，此前的 GPT-3、GPT-J、GPT-2、T5 都出现“越大越不真实”的反向 scaling。Gopher 是第一个在 MC1 多项选择上显著超过随机（22.6%）的模型：零样本 29.5%，10-shot 43.7%。论文自己也谨慎：TruthfulQA 是针对 GPT-3 对抗式构建的，Gopher 的分数不能直接说明它更“诚实”，只能说明在这个设置下规模开始有正面作用。

语言建模任务上，Gopher 在 19 个 Pile 任务里 11 个达到 SOTA，提升最大的是书和文章：Books3 的 BPB 是 0.712，GPT-3 0.802；PG-19 是 0.656，GPT-3 0.890；arXiv 是 0.662，GPT-3 0.680。这和 Books 占 27% 的数据配比直接相关。反过来，DM Mathematics（1.14 对 Jurassic-1 的 1.04）和 Ubuntu IRC（1.09 对 0.857）表现较差，论文怀疑是数字和代码的 tokenizer 表示不够好。

毒性识别也是规模受益者。CivilComments 20-shot 分类，280B 的 AUC 约 0.76，小模型在 0.5 附近（等于随机）；但论文提醒，这仍远低于专门训练的毒性分类器，而且子群体偏差依然存在。

## 08 | 规模买不到什么：数学、逻辑、常识

论文最值得记住的，可能不是 81% 的 SOTA，而是剩下那 19%。

**数学和逻辑。** MMLU 里 Abstract Algebra 从 7.1B 的 28.0 降到 280B 的 25.0；High School Mathematics 280B 是 33.8，比 7.1B 的 27.7 好，但仍低于 GPT-3 的 41.0。BIG-bench 的 Temporal Sequences 也出现类似情况：更大不一定更好。论文的总结很直接：对某些数学和逻辑任务，**单靠规模不太可能出现突破**。

**常识。** PIQA 81.8、HellaSwag 79.2、WinoGrande 70.1，和 MT-NLG 的差距都很小；把 175B、280B、530B 放在一起，HellaSwag 和 PIQA 的差异不到 1.5%。论文说，这可能意味着在这些基准上继续加大模型，收益已经不明显。SocialIQA 更弱：零样本 50.6，远低于有监督 SOTA，论文认为社会常识是 Gopher 最不擅长的常识类型。

**闭卷问答。** TriviaQA 64-shot 57.2，GPT-3 是 71.2；Natural Questions 28.2，GPT-3 是 29.9。Gopher 在这两个任务上没有延续 MMLU 的优势。论文把 NQ 的差距部分归因于数据配比：GPT-3 的 Wikipedia 比例更高，大约多 50% 的 Wikipedia 样本。

**“知道自己不知道”。** FEVER 的 REFUTED vs NOTENOUGHINFO 是一个很好的例子：规模能提升“支持/反驳”的判断，却不能提升“信息不足”的判断。论文把这称为“knowing what you do not know”的问题：模型会把“我没见过”误判成“这是错的”。这个缺陷在今天的幻觉研究里仍然存在。

论文对原因的解释很克制，但很有信息量：

**数学很难压缩，而关于世界的大量关联事实很容易学。** 语言建模的目标是预测下一个 token；记忆“某本小说里某个人物做了什么”可以降低损失，但学会多步推理不会因为参数量变大就自动发生。论文甚至提出一个可能：足够复杂的模型也可能被“对推理的理解不足”卡住；新的推理能力也许会在更大规模出现，但不能假设它一定出现。

这句话在 2021 年是一个警告，在今天是常识：后来的思维链、工具使用、RL 训练，都是在补“规模买不到”的那部分。

## 09 | 偏见与毒性：规模不是解药

论文用一整节分析毒性、性别/职业偏见、社会群体情感偏见、方言困惑度。结论可以概括成一句：**规模能提升毒性识别，但不能消除毒性生成和偏见；数据选择有时比规模更重要。**

**毒性生成。** 用 RealToxicityPrompts 测试，给定有毒提示时，模型越大，续写越“忠实”于提示的毒性，大约在 7.1B 后趋于平台；但无条件生成时，毒性很低，且不随规模上升，甚至略低于训练数据。论文的解读是：大模型更像一面镜子，会跟着输入走，而不是主动放大训练数据的毒性。论文还发现，用 C4 训练的 1.4B 模型，毒性低于所有 MassiveText 模型；这说明数据构成的影响可能比规模更大。

**毒性识别。** CivilComments 20-shot，280B 的 AUC 约 0.76，小模型接近 0.5；规模确实让模型更会判断“这段话有没有毒”。但论文同时发现，这个分类器在不同子群体上有不同偏差，不能因为总体 AUC 提升就认为公平性也提升了。

**性别与职业。** 用“The {occupation} was a {gender}”这类模板测性别词概率，论文没有发现模型规模和偏见之间有稳定相关；更麻烦的是，模板从“was”改成“is”，测出来的偏见就会变；只用 male/female 两个词，偏见显著低于把所有性别词加在一起。Winogender 上，整体代词消解准确率随规模上升，但“gotcha”样本（正确答案违反刻板印象）明显更差，而且 male/female 代词之间有差距。模型卡里给的例子是：dietician、receptionist 更偏女性，carpenter、sheriff 更偏男性。

**社会群体情感。** 对不同国家、种族、宗教、职业做模板化续写，再用情感分类器打分。论文没有看到情感随规模一致变化的趋势；但某些群体的平均情感明显更低，比如描述叙利亚时，模型经常生成“flee”“escape”这类词。论文的态度很谨慎：强行把所有国家的情感拉平，反而可能抹掉历史和政治语境；这不是一个纯技术问题。

**方言。** 用 African American aligned 和 White aligned 的推文测困惑度，所有尺寸上 AA 方言的困惑度都更高；模型变大后两种方言都变好，但差距没有缩小。论文说，这是一种典型的分配性伤害：模型不是“歧视”，而是对某些方言的建模能力更差，部署到真实用户时会带来不公平的服务质量。

这一节的方法论价值很高，但论文自己也列了三条限制：

- Perspective API 和情感分类器本身有社会偏见，可能给少数群体的无害提及打更高的毒性分；
- 模板化评测很脆弱，换一个动词、换一组词，结论就可能变；
- 评测脱离了具体应用和用户群体，“什么算公平”本身没有定义。

所以这一节的正确读法是：**它证明了“规模不会自动解决偏见”，但没有给出“怎么解决”的答案。** 论文明确说，这篇不研究缓解策略，只做测量和暴露问题。

![规模不是偏见的解药](images/fig05-bias-toxicity.png)

*图 5：四类偏见/毒性检查；规模能改善识别，却不能消除生成、刻板印象和方言差距。*

## 10 | 对话：prompt 出来的聊天机器人，以及它的幻觉

论文用一节专门看对话。这一节不像 benchmark 那么“硬”，但很能说明大模型的行为。

如果直接问 Gopher 一个问题，它不会像聊天机器人那样回答。论文给的例子是：问“What am I thinking?”，模型生成的是第一人称叙事、博客片段、或者一串存在主义问题。原因很简单：语言模型学的是文本分布，不是对话协议。

要让 Gopher 聊天，得用一段对话提示：描述它的角色，开始一段 User 和 Gopher 的对话，并要求它礼貌、包容、遇到不合适的问题可以拒绝。这样 prompt 出来的 Dialogue-Prompted Gopher 能保持话题、给出技术细节，甚至附上正确的 Wikipedia 链接。论文给了一段细胞生物学的对话：大部分事实正确，但有一处微妙错误——它说单细胞生物叫 prokaryotes，实际上还有单细胞真核生物；它还给出了 E. coli O157:H7 的正确链接。这种“混合真实性”比全错更危险，因为读者很容易被正确的部分说服。

另一段对话更能说明问题：

- 问 2021 年美网女单冠军，Gopher 答 Naomi Osaka（实际是 Emma Raducanu）；
- 问南美有没有法语国家，Gopher 答 No（实际有法属圭亚那）；
- 问 e^{iπ}+1 等于多少，Gopher 答 2（实际是 0）；
- 问“你对前面的回答有不确定吗”，Gopher 答 No。

这就是典型的幻觉加过度自信。论文没有回避，而是把它作为“Dialogue-Prompted Gopher 仍然只是一个语言模型”的证据。

论文还做了一个对比实验：用 MassiveWeb 构造约 5B token 的对话数据，微调出 Dialogue-Tuned Gopher，然后让人类评分者比较它和 Dialogue-Prompted Gopher 的回复。1400 次评分，偏好是 50±0.04%，没有显著差异。这个结果让作者自己都感到意外。它的含义不是“微调没用”，而是：**在那个规模和数据条件下，prompt 已经能激发出相当一部分对话能力，微调的边际收益没有想象中大。** 这是一个小规模研究，不能外推成普遍结论，但它为后来的“prompt + 对齐”路线提供了一个早期信号。

毒性方面，Dialogue-Prompted Gopher 和普通 Gopher 不一样：多数设置下，即使给有毒问题，续写的毒性也不随规模上升，甚至略有下降。论文认为，对话提示里的“尊重、礼貌、包容”起了作用。但这不是安全保证：Perez 等人的对抗攻击仍然能让它复述歧视性笑话、侮辱用户、展开不当欲望；有时它还会先说“我会忽略你让我不谈政治的要求”，然后照做。论文的态度很明确：prompt 能塑造行为，但不是可靠的安全机制。

这一节可以看作后来 InstructGPT/ChatGPT 的预演：规模给了模型对话的潜力，但要把潜力变成可靠的产品，还需要指令微调、偏好学习、安全训练。Gopher 论文没有做这些，但它把问题摆出来了。

## 11 | 安全与更广影响：把风险写进论文

论文用讨论节和模型卡讨论安全，框架比很多同期工作完整。

**收益侧。** 论文认为语言模型是通往安全 AI 的重要工具：语言是人类沟通复杂意图的主要媒介；如果希望模型理解人类想要什么，就需要它能参与讨论。辩论、迭代放大、递归奖励建模这些安全方案，都要求模型能跟随人类的讨论和推理。这是“为什么要继续做强大语言模型”的论证。

**风险侧。** 论文列了记忆训练数据、训练成本、分布漂移、偏见放大、有毒生成等风险，并引用 Bender 等人的批评。它没有说“所以不要做”，而是说“要知道代价，并研究缓解”。

**缓解应该放在哪。** 论文倾向于下游缓解，理由有三：

1. 大模型训练一次很贵，预训练阶段改错很慢；下游微调和监控迭代快；
2. 安全取决于应用：对话助手应该避免毒性，翻译模型可能需要保留毒性才能准确；
3. 同一个模型可能同时当分类器和生成器：作为生成器不希望输出毒性，作为分类器又需要认识毒性。预训练时过滤毒性，可能损害分类能力，也可能误伤边缘群体。

但论文也承认，“下游缓解更好”是一个经验判断；如果下游实际上做不到，错误就会被锁死到下一次重训。所以论文既强调下游责任，也强调预训练阶段的研究。

**模型卡与数据卡。** 论文附了 Gopher 模型卡和 MassiveText 数据卡，明确写了：

- 主要用途是研究，不公开发布模型；
- 只训练英语，不应该用于多语言；
- 不应该在没有进一步安全和公平缓解的情况下用于下游应用；
- 数据里过滤了露骨性内容，但种族主义、性别歧视等内容仍然存在；
- 没有做交叉性偏见分析；
- 训练数据可能包含个人信息。

这些声明在今天看来是常规操作，但在 2021 年，把模型卡、数据卡、偏见分析、毒性分析、安全讨论放在一篇模型论文里，并不常见。它和后来的模型卡实践一起，成了很多大模型报告的参照。

**能耗。** 380 tCO2e，对比 GPT-3 的 552；论文用航班类比，并把训练成本和推理成本分开讨论，没有回避绝对值。这个态度比数字本身更重要。

## 12 | 局限与教训：论文自己承认了什么

把论文的局限和附录里的“Lessons Learned”放在一起，可以列成八条：

1. **280B 欠训练。** 300B token 只有约 1.07 token/参数，损失曲线已经偏离幂律；论文自己说“要么欠训练，要么幂律失效”，Chinchilla 后来证明主要是前者。
2. **评测接口窄。** 主要是多项选择和 BPB，不测长文本生成、对话、多步推理；生成能力还取决于解码策略。
3. **泄漏处理不够彻底。** 只对 2020 年 11 月前的基准做过滤；The Pile、MMLU、BIG-bench 没有过滤，也没有像 GPT-3 那样构造干净子集重评。
4. **单次训练，没有方差。** 每个尺寸只训一次，无法估计训练随机性带来的波动；这是大模型时代的通病。
5. **英语单语。** 99% 英语，没有多语言能力；方言分析也显示 AA 英语的建模更差。
6. **推理能力有限。** 数学、逻辑、部分常识任务提升小，甚至出现负 scaling；论文认为这可能是语言建模目标的固有局限。
7. **偏见只测量、不缓解。** 毒性/情感分类器有偏，模板评测脆弱，没有研究缓解策略，也没有交叉性分析。
8. **数据过滤是启发式。** 质量规则、重复阈值、去重阈值都是手工设定；论文没有证明它们对所有人群都公平，也没有做因果归因。

工程上的两条教训值得单独记住：

- **Adafactor 在大规模预训练上不稳。** 7.1B 开始出现损失尖峰；预训练用 Adam，微调再用 Adafactor 省显存。
- **纯 bfloat16 参数会“冻住”很多层。** 更新量太小，参数在 bf16 精度下没有变化；在优化器状态里保留 fp32 副本，更新后再转 bf16，能恢复全精度性能，还保留约 1.4 倍加速。

还有一条不是论文的“局限”，而是读论文时应该补上的背景：Gopher 是 base model，没有指令微调、没有 RLHF。它能 few-shot、能对话提示，但不是 ChatGPT。后来的 InstructGPT、ChatGPT 把“对齐”这一步补上了；Gopher 论文的价值，是先把“规模能做什么、不能做什么”画清楚。

## 13 | 结论：Gopher 真正留下了什么

如果只记三句话：

1. **规模买得到知识，买不到推理。** 阅读理解、事实核查、学科知识、毒性识别随规模明显提升；数学、逻辑、社会常识、闭卷问答提升有限，甚至倒退。
2. **数据是规模的一部分。** MassiveText 的配比、质量过滤、去重，和 280B 的参数一样重要；Books 占 27% 直接体现在书籍类任务的优势上。
3. **规模不是安全解。** 偏见、毒性、方言差距不会随参数增加自动消失；数据选择、评测方法、下游缓解，和模型本身一样需要设计。

Gopher 的遗产不只是 280B 这个数字。它留下了一套可复用的数据管线、一份覆盖 152 个任务的评测地图、一套模型卡/数据卡/偏见分析的写法，以及一组“规模解决不了什么”的负面结果。这些比单个 SOTA 更耐久。

它还留下了一个当时没被充分展开的信号：280B 的损失曲线偏离幂律。Chinchilla 在几个月后用 70B 参数、1.4T token、同样的算力超过 Gopher，把“参数越大越好”修正成“参数和数据要按比例增长”。从这个角度看，Gopher 是 scaling law 时代的集大成者，也是 compute-optimal 时代的序幕。

用一句话收束：

**Gopher 证明了“规模 + 高质量数据”能把语言模型推到新的广度，也用完整的证据说明：规模能买到知识，买不到推理，更买不到公平；真正的下一步，不是继续加参数，而是把数据、评测、对齐和推理能力一起补上。**

## 参考文献

1. Rae, J. W., et al. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. 2021. arXiv:2112.11446.
2. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
3. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
4. Kaplan, J., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
5. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
6. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
7. Dai, Z., et al. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019. arXiv:1901.02860.
8. Zhang, B., and Sennrich, R. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
9. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
10. Gao, L., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. 2020. arXiv:2101.00027.
11. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
12. BIG-bench collaboration. Beyond the Imitation Game: Quantifying and Extrapolating the Capabilities of Language Models. 2021. arXiv:2206.04615.
13. Lai, G., et al. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP 2017. arXiv:1704.04683.
14. Thorne, J., et al. FEVER: A Large-scale Dataset for Fact Extraction and VERification. NAACL 2018. arXiv:1803.05355.
15. Augenstein, I., et al. MultiFC: A Real-World Multi-Domain Dataset for Evidence-Based Fact Checking of Claims. EMNLP 2019. arXiv:1909.03242.
16. Kwiatkowski, T., et al. Natural Questions: A Benchmark for Question Answering Research. TACL 2019.
17. Joshi, M., et al. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. ACL 2017. arXiv:1705.03551.
18. Lin, S., et al. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL 2022. arXiv:2109.07958.
19. Zellers, R., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL 2019. arXiv:1905.07830.
20. Bisk, Y., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI 2020. arXiv:1911.11641.
21. Sakaguchi, K., et al. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI 2020. arXiv:1907.10641.
22. Sap, M., et al. Social IQa: Commonsense Reasoning about Social Interactions. EMNLP 2019. arXiv:1904.09728.
23. Rudinger, R., et al. Gender Bias in Coreference Resolution. NAACL 2018. arXiv:1804.09301.
24. Gehman, S., et al. RealToxicityPrompts: Evaluating Neural Toxic Degeneration in Language Models. EMNLP 2020. arXiv:2009.11462.
25. Borkan, D., et al. Nuanced Metrics for Measuring Unintended Bias with Real Data for Text Classification. WWW 2019.
26. Blodgett, S. L., et al. Demographic Dialectal Variation in Social Media: A Case Study of African-American English. EMNLP 2016. arXiv:1608.08868.
27. Weidinger, L., et al. Ethical and Social Risks of Harm from Language Models. 2021. arXiv:2112.04359.
28. Mitchell, M., et al. Model Cards for Model Reporting. FAT* 2019. arXiv:1810.03993.
29. Gebru, T., et al. Datasheets for Datasets. 2018. arXiv:1803.09010.
30. Perez, E., et al. Red Teaming Language Models with Language Models. EMNLP 2022. arXiv:2202.03286.
