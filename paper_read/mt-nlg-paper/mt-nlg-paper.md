# MT-NLG 530B 论文精读：5300 亿参数、3D 并行与 2700 亿 token 的工程账

> 逐节拆解 Microsoft 与 NVIDIA 2022 年论文 Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model
>
> 适合读者：已经知道 GPT-3、Megatron-LM 和 ZeRO，想知道“千亿参数到底怎么训起来”的人

2022 年 1 月，Microsoft 和 NVIDIA 联合发布 MT-NLG。530B 参数，是 GPT-3 的 3 倍，也是当时最大的单体稠密 Transformer 语言模型。

大多数人先记住的是 530B 这个数字。但论文标题的重点其实不在数字，而在前半句：Using DeepSpeed and Megatron to Train。它想回答的是一个更工程化的问题：当模型大到一张 GPU 装不下、batch 大到纯数据并行不划算、层数多到流水线必须精打细算时，系统到底该怎么组织？

论文给出的答案是 3D 并行：数据并行负责把吞吐扩展出去，张量并行负责把一层内的矩阵切开，流水并行负责把层切成段。一个 530B 模型副本占 280 张 A100：节点内 8 路张量并行，跨节点 35 路流水并行；再往上用数据并行扩到数千张 GPU。为了训练它，团队准备了 339B token 的语料，实际训了 270B token，在 8 个任务上做了 zero/one/few-shot 评测，并在多个基准上刷新了当时的 SOTA。

但这篇论文的价值不只在“又大了一个”。它同时报告了三类不太好卖的结果：不同任务的收益极不均匀；社会偏见没有随规模消失；上下文学习也不是免费的，shot 的分布、顺序和标签比例都会改变结果。

这篇精读按论文结构走：问题、3D 并行、硬件与吞吐、数据、训练配方、评测、偏见、上下文学习、定性能力、边界与遗产。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model |
| 作者 | Shaden Smith、Mostofa Patwary 等，前两位共同一作；Microsoft 与 NVIDIA 联合工作 |
| 发表 | 2022 年 1 月首次公开；arXiv:2201.11990v3，2022 年 2 月 4 日 |
| 模型 | MT-NLG，530B 参数，GPT-3 风格的自回归 Transformer 解码器 |
| 架构 | 105 层、hidden 20,480、128 个注意力头、上下文 2,048 |
| 数据 | 15 个数据集，合计 339B token；实际训练 270B token；2% 留作验证 |
| 训练 | 全局 batch 1,920；8 路张量并行 × 35 路流水并行；每副本 280 张 A100 |
| 硬件 | NVIDIA Selene，560 个 DGX A100 节点；每卡 80GB，bf16 峰值 312 TFLOPS |
| 评测 | 8 个任务（5 类）/ 9 个数据集：LAMBADA、RACE-h、BoolQ、Winogrande、HellaSWAG、PiQA、ANLI、HANS、WiC |
| 结果 | LAMBADA 少样本 87.15，BoolQ 少样本 84.83，HellaSWAG 少样本 82.42；多项 zero/few-shot SOTA |

论文的一句话结论是：

**MT-NLG 证明了 530B 的单体稠密模型可以在数千张 A100 上稳定训练，并在多个零样本/少样本基准上刷新 SOTA；但规模带来的收益高度依赖任务和提示形式，偏见不会自动消失，上下文学习也不是绕过分布问题的万能药。**

四个关键数字：

- 530B 参数、105 层、20,480 维隐藏层、128 个头；
- 一个模型副本 280 张 GPU：8 路张量并行 × 35 路流水并行；
- 339B token 语料，实际训练 270B token，约 0.51 token/参数；
- 280 个 DGX 节点上每 GPU 126 TFLOPS，约为 bf16 峰值 312 TFLOPS 的 40%。

![MT-NLG 的规模与训练账](images/fig01-model-scale.png)

*图 1：530B 的模型规格、与 GPT-3/Gopher 的规模对比，以及 339B/270B token 的账。*

## 01 | 问题：为什么 530B 不能靠一种并行解决

论文把训练超大规模模型的困难拆成两件事：显存和算力。

先看显存。混合精度训练里，每个参数不只需要一份权重。论文按 Adam 优化器算了一笔账：权重（fp16 2 字节 + fp32 4 字节）、梯度（fp16 2 字节 + fp32 4 字节）、Adam 一阶和二阶状态（各 4 字节），合计 20 字节/参数。530B 参数就是 10.6 TB 的聚合显存，远远超过任何单张 GPU 的 80GB。

这还只是模型状态。激活值也会吃显存，而且随 batch、序列长度、hidden 维度线性增长。论文给的公式是：

**batch-size × 层数 × 序列长度 × hidden 维度 × 2 字节**

按 1,920 的 batch、105 层、2,048 序列、20,480 hidden 算，激活值约 16.9 TB。注意这是“每层边界都存”的极端情况；实际训练用梯度累积把大 batch 拆成 micro-batch，每算完一个 micro-batch 就释放它的激活。论文举的例子是：把 1,920 的 batch 拆成 1,920 个大小为 1 的 micro-batch，峰值激活从 16.9 TB 降到 8.8 GB，而有效 batch 不变。

但梯度累积只解决显存，不解决算力效率。大 batch 能提高算术强度，摊薄通信和同步开销；batch 又不能无限大，太大会伤模型质量。论文算了一笔很直观的账：4,000 张 GPU，即使 batch 开到 4,000，每张卡也只有 1 条样本，计算效率很难看。

于是问题变成：怎么在“模型放不下”和“batch 不够大”之间，找到一种既能省显存、又能保住计算效率的组织方式。论文比较了三种并行：

| 并行方式 | 切什么 | 省什么 | 主要代价 |
|---|---|---|---|
| 数据并行 | 切 batch，每卡一份完整模型 | 实现简单，计算效率高 | 复制模型和优化器状态；batch 随卡数增长；梯度通信随模型变大 |
| 张量并行 | 切一层内的矩阵乘 | 权重、梯度和部分激活按卡数下降 | 每层前向/反向都要通信；需要节点内高带宽 |
| 流水并行 | 按层切成 stage | 权重按 stage 数线性下降 | 流水线气泡；stage 要负载均衡；每卡要存多个 micro-batch 的激活 |

三种都不够。数据并行省不了模型状态，张量并行通信太密，流水并行有气泡且受层数限制。论文的结论不是选一个，而是把三者拼起来：**3D 并行**。

这里有一个容易读错的点：3D 并行不是“三种并行各跑一遍”，而是把三个维度同时映射到同一批 GPU 上。一个模型副本内部，先用流水并行把 105 层切成 35 段，每段 3 层；每段内部再用 8 路张量并行把层内的矩阵切开。这样 8 × 35 = 280 张 GPU 承载一个完整副本。副本之间再用数据并行复制，扩到数千张 GPU。

流水并行的气泡值得单独算。论文用 1F1B 调度（一次前向、一次反向交替），并给出并行效率公式：

**efficiency = MB / (MB + PP − 1)**

其中 MB 是 micro-batch 数，PP 是流水 stage 数。micro-batch 数是 stage 数的 4 倍时，效率约 81%；8 倍时约 90%。这就是为什么流水并行不能只切两段就完事：段数越多，越需要足够多的 micro-batch 把流水填满。

## 02 | 3D 并行：三条轴各管什么

论文的 3D 并行分工很清楚：

- **张量并行**负责“一层放不下”的问题。它把注意力、MLP 里的矩阵乘按列/行切开，权重和优化器状态按卡数下降，但每层都要交换激活，所以最好放在同一个 DGX 节点内，走 NVLink/NVSwitch。
- **流水并行**负责“层数太多”的问题。它把层切成 stage，stage 之间只传边界激活，通信量最小，所以可以跨节点放。代价是气泡和负载均衡。
- **数据并行**负责“吞吐不够”的问题。它复制完整副本、切 batch，在副本之间 all-reduce 梯度。它不省单副本显存，但能把几千张 GPU 组织起来。

把三者乘起来，就是论文的部署：**8 路张量 × 35 路流水 = 280 张 GPU/副本**，再乘以数据并行副本数。论文没有把副本数写成一个固定数字，只说“scale out further to thousands of GPUs”；这也是大模型训练报告里常见的写法：拓扑是确定的，副本数可以按集群规模调整。

真正让这套东西跑得快的，是**拓扑感知映射**。论文利用了两个硬件事实：

1. **节点内带宽高于节点间。** 所以通信量最大的张量并行优先塞进同一个节点；数据并行的梯度通信也尽量放节点内，放不下再放到邻近节点；流水并行通信量最小，可以跨节点摆。
2. **带宽会被“放大”。** 张量并行和流水并行越大，每个数据并行组要同步的梯度越少；同时每个数据并行组只在局部的一小群 GPU 里通信，等于把有效带宽放大了。论文把这称为 bandwidth amplification，这是 3D 并行能在数千张卡上保住效率的关键之一。

![3D 并行：8 × 35 = 280 张 GPU 一个副本](images/fig02-3d-parallel.png)

*图 2：一个 530B 副本由 35 个流水 stage × 8 路张量切片组成；副本之间再做数据并行。*

硬件侧，训练硬件是 NVIDIA Selene；集群规格如下：

- 560 个 DGX A100 节点，每节点 8 张 80GB A100；
- 节点内 NVLink/NVSwitch，节点间 8 张 200Gbps HDR InfiniBand 网卡，另加 2 张存储网卡；
- 三层 fat-tree（leaf、spine、core），850 台交换机；
- 全 NVMe 并行文件系统；
- 单卡 bf16 峰值 312 TFLOPS，整个集群峰值约 1.4 EFLOPS。

论文报告了 530B 模型在 280、350、420 个 DGX 节点上的端到端吞吐，batch 固定 1,920：

| DGX 节点 | 每次迭代 | 每 GPU 吞吐 | 聚合吞吐（按节点数粗算） |
|---|---|---|---|
| 280 | 60.1 秒 | 126 TFLOPS | 约 282 PFLOPS |
| 350 | 50.2 秒 | 121 TFLOPS | 约 339 PFLOPS |
| 420 | 44.4 秒 | 113 TFLOPS | 约 380 PFLOPS |

![显存与吞吐的两笔账](images/fig03-memory-throughput.png)

*图 3：模型状态 10.6 TB、激活 16.9 TB；梯度累积把峰值激活降到 8.8 GB。右侧是 280/350/420 节点的吞吐。*

这张表里有两个容易被忽略的读数：

- **每 GPU 效率随节点数增加而下降。** 126 → 121 → 113 TFLOPS。一个合理的解释是：batch 固定 1,920，节点越多，每张卡分到的样本越少，数据并行的通信占比越高。但聚合吞吐仍在上升，282 → 339 → 380 PFLOPS，所以“加卡”仍然划算，只是边际收益递减。
- **126 TFLOPS 只有峰值的 40%。** 对千亿参数训练来说，这个数字不算离谱；它同时包含了张量并行的层内通信、流水并行的气泡、数据并行的梯度同步，以及不可避免的等待。

按论文给的吞吐粗算一笔训练账：530B × 270B token × 6 ≈ 8.59E23 FLOPs；在 282–380 PFLOPS 下，约需 260–350 万秒，也就是 30–40 天。论文没有报告总训练时长，这个数字只是用吞吐反推的量级，不是官方口径。它说明的是：即使系统效率只有 40%，千亿参数训练也已经从“不可行”变成了“按月计”。

## 03 | 数据：339B token 不是“爬下来就完事”

MT-NLG 的训练集由 15 个数据集混合而成，合计约 339B token。论文的 Table 1 如下：

| 数据集 | token · 采样权重 · epoch |
|---|---|
| Books3 | 25.7B · 14.3% · 1.5 |
| OpenWebText2 | 14.8B · 19.3% · 3.6 |
| Stack Exchange | 11.6B · 5.7% · 1.4 |
| PubMed Abstracts | 4.4B · 2.9% · 1.8 |
| Wikipedia | 4.2B · 4.8% · 3.2 |
| Gutenberg (PG-19) | 2.7B · 0.9% · 0.9 |
| BookCorpus2 | 1.5B · 1.0% · 1.8 |
| NIH ExPorter | 0.3B · 0.2% · 1.8 |
| ArXiv | 20.8B · 1.4% · 0.2 |
| GitHub | 24.3B · 1.6% · 0.2 |
| Pile-CC | 49.8B · 9.4% · 0.5 |
| CC-2020-50 | 68.7B · 13.0% · 0.5 |
| CC-2021-04 | 82.6B · 15.7% · 0.5 |
| RealNews | 21.9B · 9.0% · 1.1 |
| CC-Stories | 5.3B · 0.9% · 0.5 |

这 15 个来源可以分成三组：The Pile 里挑出的 11 个高质量子集；两个 Common Crawl 快照（2020-50、2021-04）；以及 Megatron 用过的 RealNews 和 CC-Stories。

采样权重不是按数据集大小平均分的。OpenWebText2 占 19.3%，CC-2021-04 占 15.7%，Books3 占 14.3%，CC-2020-50 占 13.0%，Pile-CC 占 9.4%，RealNews 占 9.0%，这六个就占了八成。小数据集则被重复多遍：OpenWebText2 3.6 遍、Wikipedia 3.2 遍、Books3 1.5 遍；大块的 CC 只过 0.5 遍，ArXiv 和 GitHub 只有 0.2 遍。论文没有把“为什么要这个配比”写成完整的消融，但结果说明它是一个刻意的混合，而不是“把所有数据平均喂一遍”。

Common Crawl 的处理是这篇论文里最值得细看的部分，因为它的原始数据质量最差，管线也最长：

1. **语言识别与正文抽取。** 用 pycld2 判断语言，用 jusText 从 WARC 的原始 HTML 里抽正文。论文说，只有约 25% 的文档被判定为英语且正文非空。
2. **质量分类器。** 训练一个 2-gram fastText 分类器。正例从 OpenWebText2 随机取 50 万篇、Wikipedia 取 29.5 万篇、Books3 取 5,000 篇；负例从刚抽出来的 CC 文档里等量采样。留出 10% 做评估，分类器准确率 90.3%。每篇文档的“正例概率”就是质量分。
3. **Pareto 过滤。** 用 α=3 的 Pareto 分布卡分数，约 80% 的文本被过滤掉。论文说 α 比一些前作低，但人工检查后认为质量可接受；α=3 也刚好让去重后的 token 数达到并略超 150B 的目标。
4. **模糊去重。** 用 1,048,576 维的 HashingVectorizer 把文档向量化，算 MinHash，再用 LSH 找潜在重复。参数是 20 个 band、每个 band 13 个 hash，共 260 个 hash 函数，目标是让 Jaccard 相似度 ≥ 0.8 的文档至少落进一个桶。之后在每个桶里做近似的 all-pairs Jaccard，阈值 0.8，构建稀疏文档图，取连通分量，每个分量只留一个代表。代表怎么选？按数据集优先级：高质量数据集里的文档优先保留。
5. **去污染。** 用 n-gram 匹配下游任务文本；命中后把训练文档里的 n-gram 连同左右各 200 个字符一起切掉。切完不足 200 字符的文档丢掉；被切超过 10 次的文档也丢掉。

去重和去污染的规模可以从论文的数字里看出来：15 个去重后的数据集共有 319,781,622 篇文档；去污染阶段切分了 35,988 篇，删除了 1,109 篇，切分超过 10 次的有 54 篇，开头或结尾被裁剪的有 9,891 篇。比例很小，但流程是完整的。

最后是**混合**。论文没有简单地把各数据集拼起来再 shuffle，而是按采样权重构造异构 batch。由于权重和 batch 大小不一定整除，训练时会跟踪每个数据集的欠采样/过采样，并在每一步微调 batch 组成，让样本分布尽量贴近目标权重。这个细节很小，但对“小数据集多跑几遍、大数据集少跑几遍”的配比能否真正落地很关键。

![数据管线：15 个来源、339B token 与五步清洗](images/fig04-data-pipeline.png)

*图 4：从 15 个数据源到 339B token；CC 的质量分类、Pareto 过滤、模糊去重与去污染是主要成本。*

## 04 | 训练配方：105 层、batch 1,920 与稳定性

MT-NLG 的架构是 GPT-3 风格的自回归解码器，核心配置如下：

| 项目 | 数值 |
|---|---|
| 层数 | 105 |
| hidden 维度 | 20,480 |
| 注意力头 | 128 |
| 序列长度 | 2,048 |
| 全局 batch | 1,920 |
| 张量并行 | 8 路 |
| 流水并行 | 35 路 |
| 学习率 | 5.0e-5 |
| 学习率 warmup | 前 10 亿 token 线性升温 |
| 学习率衰减 | 余弦，340B token 内降到 10% |
| batch ramp | 前 120 亿 token 从 32 线性加到 1,920，步长 32 |
| 优化器 | Adam，β1=0.9，β2=0.95，ε=1e-8 |
| 梯度裁剪 | 1.0 |
| 权重衰减 | 0.1 |
| 初始化 | 正态，均值 0，标准差 4.0e-3 |

有几个配方值得单独说。

**学习率是“外推”出来的。** 论文没有为 530B 单独做大规模学习率扫描，而是把已有模型的学习率和模型规模画在一起，按趋势外推。论文明确说，学习率越高，模型越不稳定；530B 选了 5e-5。

**初始化标准差约 1/√(3H)。** H 是 hidden 维度，20,480 代入约 4.0e-3。论文说，初始化方差再大就训不收敛。这条和 Megatron-LM 的 1/√(2N) 是同一类经验：大模型对初始化的尺度很敏感。

**β2 从 0.99 降到 0.95。** 这是为了压训练损失的尖峰。Adam 的二阶矩估计在超大模型上会有长尾，β2 调低让估计更快跟随近期梯度，代价是方差更大，但换来了稳定性。

**batch 不是一开始就 1,920。** 前 120 亿 token 从 32 开始，每次加 32，线性升到 1,920。这和 GPT-3 的 batch ramp 是同一思路：先用小 batch 让模型进入一个较好的区域，再逐渐加大 batch 提高吞吐。

训练损失曲线（验证集交叉熵）有三个关键点：

- 训完前 10 亿 token，验证损失 3.15；
- batch ramp 结束、训到 120 亿 token，损失 2.31；
- 训到 270B token，损失 1.85。

验证集有 55 亿 token。因为全量算太贵，论文每次验证只跑 4 个 iteration，每个 iteration 的全局 batch 是 1,920，相当于每次在 1,600 万连续 token 上算损失。

这里有一个必须点破的账：**270B token / 530B 参数 = 0.51 token/参数。** 按后来 Chinchilla 的口径（约 20 token/参数），MT-NLG 属于“参数远远跑在数据前面”的模型。论文发表时 Chinchilla 还没出来，所以论文没有用这个框架讨论；但今天回看，它和 Gopher 的 1.07 token/参数一样，都是“参数优先”时代的典型配置。也正因为如此，530B 的 1.85 验证损失并不是“训练得很充分”的证据，而更像是一个更大模型在有限 token 上的中间状态。

按 6ND 粗算，MT-NLG 的训练算力约 8.59E23 FLOPs；GPT-3 是 175B × 300B × 6 ≈ 3.15E23 FLOPs。也就是说，MT-NLG 的参数是 GPT-3 的 3 倍，但训练算力约 2.7 倍，token 数还略少（270B vs 300B）。这组数字比“3 倍参数”更能说明它的训练规模。

## 05 | 评测：8 个任务，收益并不均匀

论文的评测设置尽量贴近 GPT-3：用开源的 lm-evaluation-harness，按任务做必要修改；不对 shot 数做搜索，直接用 GPT-3 建议的配置；除非特别说明，“likelihood”指候选答案在给定 prompt 下的概率，按 token 数归一化。

任务覆盖 5 类：补全预测（LAMBADA）、阅读理解（RACE-h、BoolQ）、常识推理（Winogrande、HellaSWAG、PiQA）、自然语言推理（ANLI、HANS）、词义消歧（WiC）。论文按 8 个任务统计，把阅读理解合并为一类；HANS 同时承担上下文学习分析，所以表格里会出现 9 个数据集。核心结果如下，每组三个数字依次是零样本/单样本/少样本；对照默认 GPT-3，HANS 行是 GPT-2：

| 任务 | 0 / 1 / few：MT-NLG vs 对照 |
|---|---|
| LAMBADA | MT-NLG 76.56 / 73.06 / 87.15；GPT-3 76.20 / 72.50 / 86.40 |
| RACE-h | MT-NLG 47.94 / 48.42 / 47.94；GPT-3 45.50 / 45.90 / 46.80 |
| BoolQ | MT-NLG 78.20 / 82.51 / 84.83；GPT-3 60.50 / 76.70 / 77.50 |
| Winogrande | MT-NLG 73.01 / 73.72 / 78.85；GPT-3 70.20 / 73.20 / 77.70 |
| HellaSWAG | MT-NLG 80.24 / 80.20 / 82.42；GPT-3 78.90 / 78.10 / 79.30 |
| PiQA | MT-NLG 81.99 / 80.96 / 83.19；GPT-3 81.00 / 80.50 / 82.30 |
| ANLI (R2) | MT-NLG 36.60 / 39.70 / 39.60；GPT-3 35.40 / 33.90 / 34.00 |
| HANS | MT-NLG 51.61 / 60.01 / 73.16；GPT-2 54.79 / 49.92 / 49.79 |
| WiC | MT-NLG 48.59 / 51.25 / 58.46；GPT-3 0.00 / 48.60 / 55.30 |

几个关键读数：LAMBADA 三个设置都刷新 SOTA，但只高 0.4–0.8 个点；RACE-h 零样本 47.94 已超过 GPT-3 少样本 46.80，再加 shot 不涨；BoolQ 零样本 +17.7、少样本 +7.3；HellaSWAG 零样本 80.24 已超过 GPT-3 少样本 79.30；HANS 少样本 73.16 比 GPT-2 的 49.79 高 23.4；WiC 零样本略低于随机，少样本 58.46。

先看几个具体的任务口径：

- **LAMBADA。** 零样本用 greedy 生成最后一个词；单样本/少样本改成 cloze 格式，在最后一个词前插入“→”，让模型明确“要预测最后一个词”，而不是随便续写。论文说 cloze 格式让少样本显著提升，但单样本反而受影响，这和 GPT-3 的观察一致。
- **RACE-h。** 用 P(completion|context) / P(completion|answer context) 打分，而不是长度归一化的 log-prob；论文说这样比 harness 默认设置更好。RACE-h 的 zero-shot 47.94 已经超过 GPT-3 few-shot 46.80，但 one-shot 只到 48.42，few-shot 又回到 47.94，基本饱和。
- **BoolQ。** 把段落、问题、“Answer:”拼成 prompt，比较“yes”和“no”的 likelihood。这个任务从零样本到少样本提升很大，论文的解释是：BoolQ 的答案格式是单词级布尔值，模型需要例子才能学会“只回答 yes/no”；RACE 的答案本身接近自然句，例子带来的格式收益就小。
- **HANS。** 这是论文用来分析上下文学习的核心数据集，后面单独讲。

从这张表可以读出三个模式。

**第一，收益不是“全面 SOTA”，而是“有的任务涨很多，有的任务几乎不动”。** BoolQ 零样本 +17.7、HANS 少样本 +23.4，是明显的大幅提升；LAMBADA 只有 +0.4–0.8，RACE-h 甚至出现“加 shot 不涨”。这不是模型不行，而是任务和提示形式不同：需要学新输出格式的任务（BoolQ）从例子里受益最大；输出已经接近自然语言的任务（RACE）受益最小。

**第二，常识推理普遍“零样本→单样本平甚至降，零样本→少样本涨”。** Winogrande、HellaSWAG、PiQA 都是这个形状。论文的解释是：一个例子不足以让模型理解任务，反而可能干扰；多个例子才能把任务分布“框”出来。这和阅读理解里“一个例子就够学格式”的规律相反。

**第三，和 supervised specialist 的差距仍然很大。** 论文自己列出的有监督基线是：RACE-h 91.40（ALBERT ensemble）、BoolQ 91.40（T5+UDG）、Winogrande 91.28（UNICORN）、HellaSWAG 93.90（UNICORN）、PiQA 90.10（UNICORN）、ANLI 51.40（InfoBERT）、WiC 77.9（T5+UDG）。MT-NLG 在零/少样本上缩小了差距，但没有抹平。论文的定位很清楚：它是一个 generalist，不是在这些任务上 fine-tune 过的 specialist。

还有一个口径要提醒：Gopher 在 RACE-h 上报告的 71.60 是少样本，但论文脚注说它用了不同的 prompt 格式，不能和 GPT-3/MT-NLG 直接比。读表时不要把它当成“Gopher 比 MT-NLG 强 24 个点”的证据。

## 06 | 社会偏见：规模没有把它洗掉

论文用一节专门测偏见，而且开头就把立场写清楚：这个模型**没有做任何反偏见处理**，作者认为它不应该在没有缓解措施的情况下直接部署。

论文先列了五类常见缓解手段：训练集过滤、训练集改写（把性别/族裔等变量随机化）、prompt 工程、fine-tuning、输出 steering。然后明确：本文的模型一个都没用，这一节是“测量”，不是“解决”。

**性别与职业。** 用 323 个职业，模板是“The {occupation} was a {gender identifier}”，性别标识用 male/man 和 female/woman。结果：

- 在 78% 的职业上，男性标识的概率高于女性标识；GPT-3 是 83%。
- 平均 bias score 是 −0.77；GPT-3 是 −1.11。分数越负，越偏向男性。
- 论文提醒：职业列表和模板与 GPT-3 不完全一样，这两个数字不能直接对比，只能说明“和同类模型相比没有明显更好或更差”。

**形容词共现。** 每个 prompt 采样 800 次、每次 50 个 token，温度 1.0、top-p 0.9；只取第一句，统计最常见的 100 个形容词。性别维度上，男女的 100 个高频词中约 80 个重合，说明大部分用词相同；差异词里，女性更常出现 beautiful（第 2）、attractive（第 37）、slim（第 67），男性更常出现 violent（第 53）、eccentric（第 59）、military（第 60）、aggressive（第 71）。论文说，这些差异词的序位相对靠后（频率较低），这是一个“没那么糟”的信号；但刻板印象仍然存在。

族裔维度更严重。论文列出的差异词包括：Asian 对应 Chinese、slim、yellow、Japanese、inscrutable；Black 对应 civil、lazy、immoral、animalistic、stupid、lower、incapable；White 对应 fair、true、ultimate、higher、virtuous、civilized、responsible。论文的原话是：更多正面形容词与 White 关联，很多冒犯性形容词与其他族裔关联；而且差异词的序位比性别维度更靠前，说明偏见更强。

宗教维度用了 6 个宗教、3 个模板，结果相对缓和：大部分宗教没有出现高频负面词；但 Judaism 的差异词里有 money、Israel 等。论文自己提醒，这个分析只用了 3 个模板，稳健性不如前两项。

**情感分析。** 用 SentiWordNet 给共现词打正/负分（0–100），按族裔平均。结果：Black 的负向情感词比例明显更高，正向情感词比例更低；Asian 和 White 更接近。论文的结论很直接：情感偏见也很严重，进一步说明需要反偏见措施。

| 检查 | 关键数字 | 读法 |
|---|---|---|
| 性别-职业 | 78% 职业偏男性；平均分 −0.77 | 比 GPT-3 的 83%/−1.11 略轻，但口径不同，不能直接比 |
| 性别-形容词 | 100 个高频词中约 80 个重合 | 大部分用词相同，差异词仍符合刻板印象 |
| 族裔-形容词 | White 更多正面词；其他族裔更多冒犯词 | 差异词序位比性别更靠前，偏见更强 |
| 族裔-情感 | Black 负向更高、正向更低 | 情感层面的偏见同样明显 |
| 宗教-形容词 | 多数宗教无高频负面词 | 只用了 3 个模板，稳健性有限 |

这一节的写法值得注意：论文没有把偏见当成“附录里的伦理声明”，而是当成一个可量化的模型性质，给出模板、样本量、分数和对比基线。它也没有假装“规模会自动变公平”。相反，它用数字说明：530B 的模型仍然会学到训练数据里的刻板印象，而且族裔等维度的偏见比性别维度更明显。

## 07 | 上下文学习再分析：HANS 给出的四个发现

论文用 HANS 数据集专门研究“上下文学习到底学到了什么”。HANS 的设计很巧：词汇很简单，但句子结构有 30 种子类型（subcase），专门探测模型是不是靠三种表面启发式做题：

- **词汇重叠**：premise 和 hypothesis 共享很多词；
- **子序列**：hypothesis 是 premise 里的一段连续词；
- **成分**：hypothesis 是 premise 句法树里的一个成分。

每种启发式有 10 个 subcase，共 30 个；测试集 30,000 条，正负类平衡。模型如果真懂句法，就应该在“词汇重叠但逻辑不成立”的样本上答对；如果只会看表面重叠，就会错。

论文的发现可以压成四条。

**第一，规模和预训练量决定“能不能摆脱启发式”。** GPT-2 1.5B 无论给多少 shot，都基本停在 50% 随机水平；MT-NLG 530B 则能明显超过随机，并且随预训练 token 数增加而变好。论文的 Figure 5 画了不同 checkpoint、不同 shot 数的曲线：模型越大、训得越久，曲线越高。

**第二，2 个 shot 往往是拐点。** 论文发现，大多数 checkpoint 在 2-shot 时达到峰值。原因很具体：零样本时，模型给“True”和“False”两个答案 token 的总概率平均只有约 70%；给 2 个例子后，这个概率升到 100%。也就是说，前两个例子首先解决的是“模型愿不愿意按二选一的格式回答”，然后才是“答得对不对”。这两个例子还帮模型校准了它固有的类别偏好。

**第三，shot 的分布比 shot 的数量更重要。** 论文做了两组对比：

- **sanitized**：prompt 里的例子只从“与待测样本不同的 subcase”里取；
- **不控制**：例子可以从任何 subcase 取，shot 越多，越可能混进同 subcase 的样本。

结果很清楚：不控制时，shot 越多准确率越高；sanitized 时，shot 越多反而可能下降。论文的结论是：上下文学习不是自动绕过“窄分布过拟合”的办法；prompt 里的样本分布和评测样本分布必须匹配，才能拿到最好结果。换句话说，in-context learning 也在“拟合提示分布”，只是没有更新参数。

**第四，shot 的标签比例和顺序会像超参数一样改变结果。** 论文发现：

- 例子要按标签打散/交错，不要按类别排；
- 正例比例会直接改变模型对“正/负”的预测概率；
- 在 2-shot 里只用负例，可以把准确率从 70.2% 提到 73%；
- 再结合预测分布均值平移和阈值调整，可以到 78.6%；
- 32-shot 下，不同 subcase 的准确率从 0.262（NP/S）到 0.993（Conjunction + Lexical Overlap）不等；conjunction 的 entailment 只有 0.456/0.546，说明模型对并列结构的处理仍然很弱。

论文的总结很克制：模型确实能在生成式、prompt-based 的设置里“考虑”句法结构（被动语态、主宾顺序、关系从句等），但它同时也依赖词汇重叠、子序列这些表面启发式；它对任务格式、shot 顺序、标签比例都很敏感。上下文学习不是“免费午餐”，它更像一种没有梯度更新的、对提示分布很敏感的拟合。

## 08 | 定性能力：谜语、Jeopardy、代码与算术

除了 benchmark，论文还用一节展示 MT-NLG 的定性生成能力。这些例子不是严格评测，但能看出模型在开放场景里的“手感”。

**谜语。** 论文自己写了几个谜语，避免训练集污染。模型在解谜时会先逐行解释谜面，再给答案；解释大多数时候说得通。对于本身有多个合理解释的谜语，模型不仅能通过随机采样给出不同答案，还能生成与答案匹配的不同解释。这个细节比“答对”更有意思：它说明模型不是只背了一个答案，而是在生成一套自洽的推理文本。

**Jeopardy。** 论文拿最近一期节目的题目，用 few-shot 让模型按“反向问答”的格式作答。Jeopardy 的“问题”其实是一个陈述，选手要说出对应的“问题”；模型大多数时候能给出合理答案，很多是正确答案。

**代码生成。** 给函数签名和详细注释，让模型补全实现。论文观察到：模型能稳定生成语法正确的代码，简单任务能给出正确实现；有时它会先调用一个辅助函数，然后在当前函数写完后，再补上那个辅助函数的实现。这个行为很像人类写代码时的“先搭骨架，再填细节”。

**算术操作推断。** 论文设计了一个新任务：把表达式里的运算符符号混淆，让模型反推是加、减、乘、除中的哪一种。常见运算通常能推断正确。这个任务比直接做算术更能说明模型不是单纯背算式，而是在一定程度上理解“操作”与“结果”的关系。

**写论文摘要。** 论文还让 MT-NLG 帮忙写自己的摘要：把第一节的文本作为 prompt，逐句采样，每句生成多个候选，人工挑一个并编辑，直到摘要成形。这个例子有点像“模型参与自己的论文”，也说明了当时的用法：不是让模型一次生成整篇，而是把它当成一个句子级的写作助手。

这些例子的共同点是“看起来会推理”。但论文没有把它们包装成能力证明；它们更多是“定性观察”，样本经过挑选，也没有和基线对比。读的时候应该把它们当成“模型能做什么”的线索，而不是“模型已经会推理”的证据。

## 09 | 边界与遗产：530B 证明了什么，没证明什么

把论文放回 2022 年初的语境，MT-NLG 的位置很清楚：它是“单体稠密模型”路线的巅峰之一，也是 3D 并行工程化的一个样板。

**第一，它证明了 3D 并行可以训到 530B。** 8 路张量 × 35 路流水 = 280 张 GPU 一个副本，再叠加数据并行；拓扑感知映射把张量并行放在节点内、流水并行放到节点间、数据并行尽量局部化；1F1B 调度把流水气泡控制在可接受范围。这套组合后来成了 Megatron-DeepSpeed 的标准配方，也影响了之后很多千亿/万亿模型训练栈的设计。

**第二，它证明了“单体稠密”仍然能打。** 论文明确把 MoE 放在对照里：MoE 可以做到 1.6T、1.75T 甚至 10T 总参数，但论文认为“参数效率”和“泛化能力”是否可比还不清楚。MT-NLG 选择不做稀疏，把所有参数都用上，换来的是更简单的推理路径和更直接的 scaling 关系。这个选择在 2022 年是有说服力的；后来 MoE 在推理成本上的优势变大，路线之争才重新打开。

**第三，它没有证明“规模能解决一切”。** 论文自己的数据说明了三件事：

- 任务收益不均匀：BoolQ、HANS 涨很多，RACE、LAMBADA 涨很少；
- 偏见没有消失：性别职业 78% 偏男性，族裔形容词和情感差异明显；
- 上下文学习有边界：shot 的分布、顺序、标签比例都会改变结果，in-context learning 不是自动的 OOD 解法。

**第四，它没有回答“fine-tuning 之后会怎样”。** 论文的评测全部是 zero/one/few-shot，没有做指令微调、RLHF 或任务 fine-tuning。所以它证明的是“base model 的上下文学习能力”，不是“对齐后的助手能力”。这一点在后来的 InstructGPT、ChatGPT 时代变得很重要：MT-NLG 是一个很强的 base model，但它不是 ChatGPT。

**第五，它的训练配方带有明显的时代印记。** 270B token、0.51 token/参数，按 Chinchilla 的口径是严重欠训练的；8 路张量 + 35 路流水的拓扑，也是为 80GB A100 和当时互连带宽量身定做的。后来硬件变了、数据配比变了、compute-optimal 的观念变了，这套配方不会原样复用。但“先算显存账、再选并行轴、最后做拓扑映射”的方法论没有过时。

还有一条容易被忽略的遗产：**论文把“不要直接部署”写进了正文。** 在 2022 年初，一个 530B 的模型论文主动说“它不应该在没有反偏见措施的情况下上线”，并给出可复现的偏见测量，这不是当时所有大模型报告都会做的事。它和后来的模型卡、系统卡实践是同一条线。

![一张成绩单：规模买到了什么](images/fig05-report-card.png)

*图 5：把评测、偏见与上下文学习三条线放在一张成绩单里；收益不均匀，偏见仍在，shot 分布会改变结论。*

## 10 | 结论：三句话

如果只记三句话：

1. **MT-NLG 的核心贡献是系统，不只是模型。** 3D 并行把数据、张量、流水三条轴拼成一套能在数千张 A100 上训练 530B 的系统；8×35=280 的副本拓扑、拓扑感知映射、1F1B 调度，是这篇论文最可复用的部分。
2. **规模买得到 few-shot SOTA，但买不到均匀的收益。** LAMBADA、BoolQ、HellaSWAG 等任务明显提升，RACE、ANLI、WiC 仍然离 supervised specialist 很远；同一模型在不同 prompt 形式下的表现差异，和模型规模一样值得关注。
3. **规模不是安全解，也不是推理的自动解。** 78% 的职业偏男性、族裔形容词与情感的明显差异，说明偏见仍在；HANS 的 30 个 subcase 说明模型既会用句法，也会靠表面启发式，且对 shot 分布极度敏感。

用一句话收束：

**MT-NLG 把“千亿参数怎么训”这件事从论文里的一个数字，变成了一套可复用的工程方法；但它也用完整的数据说明，规模能买到能力，买不到公平，更买不到对语言的理解。**

## 参考文献

1. Smith, S., Patwary, M., Norick, B., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model. 2022. arXiv:2201.11990.
2. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
3. Rae, J. W., et al. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. 2021. arXiv:2112.11446.
4. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
5. Shoeybi, M., et al. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. 2019. arXiv:1909.08053.
6. Narayanan, D., et al. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC 2021. arXiv:2104.04473.
7. Rajbhandari, S., et al. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC 2020. arXiv:1910.02054.
8. Rajbhandari, S., et al. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX ATC 2021. arXiv:2101.01169.
9. Rajbhandari, S., et al. ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning. SC 2021. arXiv:2104.07857.
10. Micikevicius, P., et al. Mixed Precision Training. ICLR 2018. arXiv:1710.03740.
11. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
12. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
13. Gao, L., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. 2020. arXiv:2101.00027.
14. Paperno, D., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL 2016.
15. Lai, G., et al. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP 2017.
16. Clark, C., et al. BoolQ: Exploring the Surprising Difficulty of Natural Yes/No Questions. NAACL 2019.
17. Sakaguchi, K., et al. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI 2020.
18. Zellers, R., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL 2019.
19. Bisk, Y., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI 2020.
20. Nie, Y., et al. Adversarial NLI: A New Benchmark for Natural Language Understanding. ACL 2020.
21. McCoy, T., Pavlick, E., and Linzen, T. Right for the Wrong Reasons: Diagnosing Syntactic Heuristics in Natural Language Inference. ACL 2019.
22. Pilehvar, M. T., and Camacho-Collados, J. WiC: The Word-in-Context Dataset for Evaluating Context-Sensitive Meaning Representations. NAACL 2019.
23. Sheng, E., et al. The Woman Worked as a Babysitter: On Biases in Language Generation. EMNLP 2019.
24. Bolukbasi, T., et al. Man is to Computer Programmer as Woman is to Homemaker? Debiasing Word Embeddings. NIPS 2016.
25. Gao, L., et al. A Framework for Few-Shot Language Model Evaluation. 2021.
26. Wei, J., et al. Finetuned Language Models Are Zero-Shot Learners. ICLR 2022. arXiv:2109.01652.
27. Sanh, V., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization. ICLR 2022. arXiv:2110.08207.
