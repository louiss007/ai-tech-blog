# DeepSeek LLM 论文精读：2T token、Scaling Law 与长期主义

> 逐节拆解 2024 年的《DeepSeek LLM: Scaling Open-Source Language Models with Longtermism》
>
> 适合读者：想复现 scaling law、想知道 67B 怎么追上 LLaMA-2 70B、想理解 DeepSeek 后来为什么能做 V2/V3/R1 的读者

2024 年 1 月 5 日，DeepSeek-AI 把《DeepSeek LLM: Scaling Open-Source Language Models with Longtermism》挂上 arXiv（2401.02954）。论文同时发布两个尺寸：DeepSeek LLM 7B 和 67B，都是从头训练，预训练语料 2 万亿 token，以中英双语为主。摘要里最抓人的两句是：67B 在代码、数学、推理等一系列基准上超过 LLaMA-2 70B；经过 SFT 和 DPO 的 67B Chat，在中英文开放评测上超过 GPT-3.5。

但这不是一篇普通的模型报告。它把大量篇幅花在 scaling law 上：先拟合 batch size 和学习率随算力预算变化的规律，再用“非 embedding FLOPs/token”重新估计模型与数据的最优配比，最后发现数据质量会改变 scaling 系数。7B 和 67B 更像是这套方法的“应用案例”，而不是论文的唯一目的。

标题里的“Longtermism”也不是装饰。论文在结论里明确说，接下来会发代码智能和 MoE 的技术报告，会构造更大更好的数据集，会用强化学习提升复杂推理。后面的事情我们都知道了：DeepSeek Coder、DeepSeekMoE、DeepSeek-V2、V3、R1 一路走了下来。这篇论文是这条长期路线的起点，也是理解 DeepSeek 后来一系列选择的一把钥匙。

这篇精读按论文结构走：模型家族、预训练数据、训练配方、三条 scaling law、对齐、基座与 Chat 评测、开放评测、held-out 与安全、讨论、局限与遗产。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeek LLM: Scaling Open-Source Language Models with Longtermism |
| 作者 | DeepSeek-AI（作者按姓氏字母排序，名单很长） |
| 发表 | 2024 年 1 月 5 日，arXiv:2401.02954v1 |
| 模型 | DeepSeek LLM 7B / 67B Base；各有对应的 Chat 版本 |
| 数据 | 预训练 2T token，中英为主；论文称“目前 2T，持续扩展” |
| 词表 | 100,000 个常规 token + 15 个特殊 token = 100,015；训练时词表配置为 102,400 |
| 架构 | LLaMA 式：Pre-Norm RMSNorm + SwiGLU + RoPE；67B 用 GQA |
| 上下文 | 4,096 |
| 对齐 | 约 150 万条指令（120 万 helpful + 30 万 safety）→ SFT → DPO |
| 规模 | 7B 30 层；67B 95 层；两者都训练 2.0T token |

论文的一句话结论是：

**DeepSeek LLM 的核心不是“又一个 67B 模型”，而是把“超参数 scaling law + 用 M 代替 N 的模型/数据配比 + 数据质量改变 scaling 系数”做成一套可复用的预训练方法论；在这套方法的指导下，7B/67B 分别对标 LLaMA-2 7B/70B：67B 在英文通用能力上接近 LLaMA-2 70B，并在代码、数学、推理和中文上明显领先；7B 则在代码/数学上更强，但英文知识问答仍有差距。**

三个关键数字：

- 2T token：7B 和 67B 都做 2.0T 预训练，不是 7B 少训、67B 多训；SFT/DPO 数据另算；
- a = 0.5243，b = 0.4757：模型和数据的最优扩展指数几乎对半开，算力略偏向模型；
- 67B 基座：MMLU 71.3、HumanEval 42.7、GSM8K 63.4、MATH 18.7；67B Chat：HumanEval 73.8、GSM8K 84.1、MATH 32.6。

![DeepSeek LLM 的位置](images/fig01-position.png)

*图 1：DeepSeek LLM 用 7B 和 67B 两个尺寸覆盖单卡与多卡场景；2T 中英 token、约 10 万词表和 4K 上下文是这一代的基本盘，也是后续 V2/V3/R1 的起点。*

## 01 | 模型家族：为什么是 7B 和 67B

论文只做了两个尺寸，原因很直接：7B 和 67B 是当时开源社区最常用的两档配置。7B 能在单张显卡上跑，67B 用多卡推理，正好对标 LLaMA-2 70B。两个都是稠密模型；MoE 在这篇论文里只是未来计划，真正的 MoE 报告是后来的 DeepSeekMoE。论文没有做 13B、34B 这些中间档，而是把资源集中在“能单卡部署”和“能对标旗舰”两个点上。

| 配置 | DeepSeek LLM 7B | DeepSeek LLM 67B |
|---|---|---|
| 参数量（论文称呼） | 7B | 67B |
| 层数 | 30 | 95 |
| d_model | 4,096 | 8,192 |
| 注意力头数 | 32 | 64 |
| KV 头数 | 32（MHA） | 8（GQA） |
| 上下文长度 | 4,096 | 4,096 |
| 序列 batch | 2,304 | 4,608 |
| 学习率 | 4.2e-4 | 3.2e-4 |
| 训练 token | 2.0T | 2.0T |

这张表有两个容易误读的地方。

第一，**“序列 batch”是序列数，不是 token 数**。7B 的 2,304 条序列、每条 4,096 token，token batch 约 944 万；67B 的 4,608 条序列，token batch 约 1,887 万。引用时如果直接写“batch size 2,304”，要说明单位是序列。

第二，**67B 不是把 7B 简单放大**。7B 是 30 层、d_model 4,096、32 个 KV 头；67B 是 95 层、d_model 8,192、8 个 KV 头。两者在深度、宽度、注意力结构上都不是同一套配置。

架构的微观设计基本沿用了 LLaMA：Pre-Norm 结构、RMSNorm、SwiGLU 激活、FFN 中间层为 8/3 d_model、RoPE 位置编码。67B 为了降低推理成本，把传统的 MHA 换成了 GQA：64 个 query head 只配 8 个 KV head，每 8 个 query head 共享一组 K/V。

GQA 省多少 KV cache，可以算一笔账。67B 的 head dim 是 8,192 / 64 = 128，每 token 的 KV cache 是 2 × 95 层 × 8 个 KV 头 × 128 维 = 194,560 个数值；BF16 下约 380KB。单条 4K 序列约 1.5GB。如果沿用 64 个 KV 头的 MHA，每 token 约 3.1MB，单条 4K 序列约 12.7GB。GQA 把 KV cache 压了 8 倍，这是 67B 能在大上下文下做推理的前提之一。论文没有给吞吐数字，这个账是结构决定的。

宏观设计上，DeepSeek LLM 做了一个和多数开源模型不同的选择：**把 67B 的参数量加在深度上，而不是加宽 FFN**。LLaMA-2 70B 是 80 层，DeepSeek 67B 是 95 层；LLaMA-2 7B 是 32 层，DeepSeek 7B 是 30 层。论文给出的理由是：保持参数规模和其他开源模型一致，同时方便流水线切分，并且他们认为加深比加宽 FFN 性能更好。但论文没有给“深度 vs 宽度”的消融表，这个结论只能算经验判断，不能当成定论。

词表也有一个口径要记住：**分词器实际是 100,015 个 token，模型训练时词表配置为 102,400**。多出来的部分是为了计算效率和未来可能新增的特殊 token 预留的。引用时写 100,015 是分词器大小，写 102,400 是模型 embedding 的配置大小，不要混。

## 02 | 预训练数据：去重、过滤、重混与 100K 词表

论文把数据流程拆成三步：去重、过滤、重混。目标很明确：提升数据的丰富度和多样性，同时提高信息密度。

### 2.1 去重：跨 91 个 dump，去掉 89.8%

DeepSeek 的做法是“激进去重”：不是在一个 Common Crawl dump 内部去重，而是把去重范围扩大到多个 dump。Table 1 的结果很直观：

| 使用的 dump 数 | 去重率 |
|---|---|
| 1 | 22.2% |
| 2 | 46.7% |
| 6 | 55.7% |
| 12 | 69.9% |
| 16 | 75.7% |
| 22 | 76.3% |
| 41 | 81.6% |
| 91 | 89.8% |

只在一个 dump 内去重，去掉 22.2%；跨 91 个 dump 去重，去掉 89.8%，接近 4 倍。这说明 Common Crawl 里大量重复是跨 dump 的，单 dump 去重会留下很多“换个时间又抓了一遍”的文档。这个结论对做数据的人很有用：去重范围本身就是一个超参数。

### 2.2 过滤与重混：语言 + 语义，个体 + 全局

过滤阶段同时做语言学和语义评估，既看单篇文档的质量，也看全局分布。论文没有披露具体的分类器、阈值和打分模型，只说“建立了稳健的文档质量评估标准”。重混阶段则针对数据不平衡，增加代表性不足的领域，让分布更均衡。

这两步的细节给得不多，复现难度较高。能确认的是：他们不是简单按来源比例混合，而是有意识地调整领域配比；这也为后面“数据质量改变 scaling law”的发现埋了伏笔。

### 2.3 分词器：100K BBPE，数字拆成单个 digit

分词器用的是 byte-level BPE（BBPE），基于 Hugging Face tokenizers 实现。几个关键设置：

- 常规 token 100,000 个，加 15 个特殊 token，共 100,015；
- 预分词阶段阻止不同字符类别的 token 合并，比如换行、标点、中日韩符号，思路类似 GPT-2；
- 数字拆成单个 digit，沿用 LLaMA 的做法；
- 分词器在约 24GB 的多语料上训练；
- 模型词表配置为 102,400，为计算效率和未来特殊 token 留空间。

100K 词表在当时是一个偏大的选择。GPT-2 是 50K，LLaMA 是 32K，Qwen 是 152K。DeepSeek 取中间值，既能覆盖中英双语，又不至于让 embedding 和输出层太贵。数字拆成单个 digit 会影响数学能力，这一点在后面的 GSM8K/MATH 结果里能间接看到。

这一节的局限也很明显：论文没有给数据来源清单、各领域比例、去重算法（MinHash、精确哈希还是别的）、过滤模型的具体结构。想完全复现 2T 语料，只靠这篇论文不够。

## 03 | 训练配方：多步学习率、bf16 与 HAI-LLM

DeepSeek LLM 用 High-Flyer 自研的 HAI-LLM 训练框架。论文给的超参数和工程手段如下：

| 项目 | 设置 |
|---|---|
| 初始化 | 标准差 0.006 |
| 优化器 | AdamW，β1 = 0.9，β2 = 0.95，weight decay = 0.1 |
| 梯度裁剪 | 1.0 |
| 学习率调度 | 多步：2,000 步 warmup；80% token 时降到最大值的 31.6%；90% 时降到 10% |
| 精度 | bf16 训练，fp32 梯度累积 |
| 并行 | 数据并行、张量并行、序列并行、1F1B 流水并行 |
| 显存优化 | ZeRO-1、FlashAttention、算子融合、in-place cross-entropy |
| checkpoint | 每 5 分钟异步保存；支持不同 3D 并行配置恢复 |
| 评测 | 生成任务用 vLLM；非生成任务用 continuous batching |

最值得单独说的是**多步学习率调度器**。大多数模型用 cosine，DeepSeek 改成三段式：前 80% token 在一个较高学习率平台，80% 到 90% 降到 31.6%，最后 10% 降到 10%。论文的 Figure 1(a) 显示，多步和 cosine 的最终 loss 曲线虽然形状不同，最终性能基本一致。选择多步的真正原因是工程上的：**多步调度允许复用第一阶段训练的模型，方便后续继续训练**。如果后面要加数据、扩规模，可以从第一阶段的 checkpoint 接着走，不用从头再来。

Figure 1(b) 还显示，调整三段的比例可以略微提升性能；但为了平衡“可复用比例”和“模型性能”，他们最终选了 80/10/10。这是一个很典型的“不是最优、但最实用”的工程选择。

工程细节里还有几个点值得记：

- bf16 训练、fp32 梯度累积，是为了稳定；
- in-place cross-entropy 在 CUDA kernel 里把 bf16 logits 实时转成 fp32，算完梯度再覆盖 logits，省显存；
- 每 5 分钟异步 checkpoint，最坏情况丢 5 分钟训练；
- 支持从不同的 3D 并行配置恢复，适应集群负载变化；
- 评测用 vLLM，非生成任务用 continuous batching，避免手动调 batch size 和 padding。

论文没有给集群规模、GPU 型号、训练时长、总 FLOPs 和吞吐。这些信息缺失，使得“2T token 训了多久、花了多少卡”无法从论文里还原。

## 04 | Scaling Laws（一）：先把 batch size 和 learning rate 找对

论文研究 scaling law 的起点，是一个很实际的问题：**之前的工作结论不一致，部分原因是超参数没有调好**。如果不同算力预算下的模型没有跑到各自的最优，拟合出来的 scaling 曲线就不可比。所以 DeepSeek 先做超参数 scaling law，再做模型/数据配比。

### 4.1 先在小算力上做网格搜索

他们在 1e17 FLOPs 的预算下，对 batch size 和学习率做网格搜索。结果发现：在一个相当宽的范围内，泛化误差都很稳定，说明近优参数空间很宽，选参数并不难。Figure 2(a) 展示了 177M FLOPs/token 模型的结果，误差在很大一片区域里都接近最低点。

然后，他们用多步学习率调度器，复用第一阶段，训练了一批不同 batch size、不同学习率、算力预算从 1e17 到 2e19 的模型。定义“近优”的标准是：泛化误差不超过最低值的 0.25%。在这个标准下拟合出两条幂律：

| 量 | 拟合公式 | 趋势 |
|---|---|---|
| 最优 batch size B_opt | 0.2920 · C^0.3271 | 随算力预算 C 增大 |
| 最优学习率 η_opt | 0.3118 · C^-0.1250 | 随算力预算 C 增大而减小 |

这两条公式和直觉一致：算力越大，batch 越大，学习率越小。Figure 3 里，灰色的近优点形成一个宽带，说明在这个带里选参数都能接近最优；蓝色的星星是 7B 和 67B，落在带内。

### 4.2 在 1e20 上验证

他们用 1e20 预算、2.94B FLOPs/token 的模型验证，拟合参数确实落在最优参数空间的中心附近。后面的 7B/67B 也用了这套公式，Table 2 里的 4.2e-4 和 3.2e-4 就是这条曲线的产物。

这一节的局限，论文自己写得很清楚：**他们只考虑了算力预算 C，没有考虑其他因素**。而且，在同样的 C 下，不同的模型/数据分配会导致最优参数空间略有不同。所以这两条公式是经验框架，不是普适定律。用的时候要知道它的适用边界。

## 05 | Scaling Laws（二）：用 M 代替 N，重估模型/数据配比

这是论文最核心、也最容易被略读的一部分。

### 5.1 为什么 6N 不够准

传统 scaling law 把算力预算写成 C = 6ND，其中 N 是模型参数，D 是 token 数。N 有两种常见取法：

- N1：非 embedding 参数；
- N2：全部参数，包含词表。

对应的模型规模近似是：

- 6N1 = 72 · n_layer · d_model²
- 6N2 = 72 · n_layer · d_model² + 6 · n_vocab · d_model

问题在于：**6N1 和 6N2 都没有算注意力操作的 FLOPs；6N2 还算上了词表计算，而词表对模型能力的贡献很小**。在小模型上，这两个近似误差很大。

DeepSeek 提出用“非 embedding FLOPs/token”M 来表示模型规模：

**M = 72 · n_layer · d_model² + 12 · n_layer · d_model · l_seq**

其中 l_seq 是序列长度。M 把注意力的计算也算进去了，但不含词表计算。这样算力预算就可以写成更精确的 C = M · D。

Table 3 的几个代表性配置能看出差异。表中的“层数”和“宽度”分别对应公式里的 n_layer 和 d_model：

| 层数 | 宽度 | N1 | N2 | M | 6N1/M | 6N2/M |
|---|---|---|---|---|---|---|
| 8 | 512 | 25.2M | 77.6M | 352M | 0.43 | 1.32 |
| 24 | 1,024 | 302M | 407M | 3.02B | 0.60 | 0.81 |
| 32 | 4,096 | 6.44B | 6.86B | 45.1B | 0.85 | 0.91 |
| 80 | 8,192 | 64.4B | 65.3B | 419B | 0.92 | 0.94 |

小模型上，6N1 只有 M 的 0.43 倍，6N2 是 M 的 1.32 倍，误差最高到 50%。大模型上三者才逐渐接近。这个差异会直接污染 scaling 曲线的拟合：**6N1 会高估大模型性能，6N2 会低估大模型性能，M 的预测最准**。附录 A.2 用重拟合的曲线验证了这一点。

### 5.2 IsoFLOP：8 个预算，约 10 组配比

有了 M，目标就变成：给定 C = M · D，找最优的 M_opt 和 D_opt，使泛化误差最小。他们沿用 Chinchilla 的 IsoFLOP 方法：

- 8 个算力预算，从 1e17 到 3e20；
- 每个预算设计约 10 组不同的模型/数据配比；
- 每个预算的超参数用前面的公式确定；
- 泛化误差在一个独立的 1 亿 token 验证集上算，指标是 bits-per-byte；
- 用 IsoFLOP 曲线拟合最优配比。

拟合结果：

| 量 | 拟合公式 | 指数 |
|---|---|---|
| 最优模型规模 M_opt | 0.1715 · C^0.5243 | a = 0.5243 |
| 最优数据规模 D_opt | 5.8316 · C^0.4757 | b = 0.4757 |

a + b ≈ 1，说明模型和数据的最优扩展几乎是对半开，算力略微偏向模型。对比之前的工作：Chinchilla 是 a = 0.49、b = 0.51，略微偏向数据；OpenAI 是 a = 0.73、b = 0.27，明显偏向模型。DeepSeek 的 0.5243 / 0.4757 在数值上更接近 Chinchilla，但配比方向相反：Chinchilla 略偏数据，DeepSeek 略偏模型。

论文还报告，用这套曲线可以预测约 1000 倍算力预算的模型表现，7B 和 67B 都落在预测曲线上。这是他们敢从头训 67B 的底气之一。

### 5.3 一个反推：7B 其实“训多了”

论文没有直接说 7B/67B 是不是 compute-optimal。我们可以把论文的公式代回去，做一个粗略的反推。

7B 的 M 约为 42.3B FLOPs/token，实际 D = 2T，所以 C = M · D ≈ 8.46e22。按公式，D_opt ≈ 0.47T；实际训练了 2T，是 compute-optimal 的约 4.3 倍。67B 的 M 约为 497B FLOPs/token，C ≈ 9.95e23，D_opt ≈ 1.5T；实际 2T，约为 1.3 倍。

| 模型 | M（FLOPs/token） | 实际 D | 按公式的 D_opt | 实际 / 最优 |
|---|---|---|---|---|
| 7B | 42.3B | 2.0T | ≈0.47T | ≈4.3× |
| 67B | 497B | 2.0T | ≈1.5T | ≈1.3× |

这个反推不是论文的结论，而是把论文公式外推到 1e22–1e24 量级得到的；外推本身有误差，公式常数也有拟合误差。但方向很清楚：**7B 被刻意“多训”了**。这不是不懂 Chinchilla，而是开源模型的现实选择：7B 要跑在单卡或端侧，推理成本比训练成本更敏感，多喂 token 换来更强的 7B，比训一个 compute-optimal 但更大的模型更划算。67B 接近 compute-optimal，7B 明显偏离，这正好对应两个尺寸的不同部署场景。

### 5.4 这一节的口径提醒

- M 是近似，不含词表计算，也不含所有算子；它比 6N 准，但不是精确 FLOPs；
- IsoFLOP 只跑到 3e20，7B/67B 的 C 在 1e22–1e24，属于大幅外推；
- 拟合公式的常数依赖数据、分词器、序列长度，不能直接搬到别的模型；
- 7B/67B 不是 compute-optimal，论文也没有这样声称；把它们当成“Chinchilla 最优配比”是误读。

## 06 | Scaling Laws（三）：数据质量改变配比

这是论文最有原创性、也最容易被忽略的发现。

DeepSeek 在开发过程中迭代了多次数据集，于是他们用三套数据分别拟合 scaling law：早期内部数据、当前内部数据、OpenWebText2。他们内部评估的质量排序是：OpenWebText2 > 当前内部数据 > 早期内部数据。OpenWebText2 质量最高，部分原因是它规模小，可以更精细地处理。

| 方法 | 模型扩展指数 a | 数据扩展指数 b |
|---|---|---|
| OpenAI（OpenWebText2） | 0.73 | 0.27 |
| Chinchilla（MassiveText） | 0.49 | 0.51 |
| 本文（早期数据） | 0.450 | 0.550 |
| 本文（当前数据） | 0.524 | 0.476 |
| 本文（OpenWebText2） | 0.578 | 0.422 |

规律很清晰：**数据质量越高，a 越大，b 越小**。也就是说，同样增加算力，高质量数据应该更多分配给模型，而不是数据。直观解释是：高质量数据逻辑更清晰、预测难度更低，训练充分之后，继续堆数据的收益下降，把算力给更大的模型更划算。

这个发现的意义有两层。

第一，它解释了为什么之前的工作结论不一致。OpenAI 的 a = 0.73、Chinchilla 的 a = 0.49，差距很大；除了方法差异，数据质量很可能是一个被忽略的变量。用不同质量的数据拟合，本来就会得到不同的配比。

第二，它给“数据质量”提供了一个间接的度量方式：**如果你发现最优配比明显偏向模型，可能说明数据质量较高；如果明显偏向数据，可能说明数据还需要清洗**。论文说他们会继续关注数据质量对 scaling law 的影响，这说明他们自己也没有把这个结论封死。

这一节的局限也要说清楚：三套数据的规模、领域、处理方式都不同，“质量排序”是内部评估，不是受控实验；论文对高质量数据更偏向模型的解释，用的是“直观推测”（intuitive speculation），不是严格证明。引用时可以说“论文发现数据质量与 scaling 系数相关”，不要说“论文证明了数据质量决定 scaling 系数”。

![Scaling Law 四步](images/fig02-scaling.png)

*图 2：Scaling Law 的四步——先拟合超参数，再用 IsoFLOP 找配比，用 M 替代 N 减少误差，最后把数据质量作为变量纳入；前三步决定怎么拟合，第四步决定配比往哪偏。*

## 07 | 对齐：1.5M 指令、两阶段 SFT 与 DPO

DeepSeek LLM 的对齐流程很短：SFT，然后 DPO。没有 reward model，没有 PPO。论文没有把它包装成“RLHF 全流程”，而是很务实地用了当时开源社区流行的 DPO。

### 7.1 数据：120 万 helpful + 30 万 safety

| 数据类型 | 数量 | 说明 |
|---|---|---|
| Helpful | 120 万 | 31.2% 通用语言；46.6% 数学；22.2% 代码 |
| Safety | 30 万 | 覆盖各类敏感话题 |
| 合计 | 约 150 万 | 中英双语 |

Helpful 数据里，数学和代码合计 68.8%，这是一个非常偏 STEM 的配比。它解释了后面 Chat 模型在 GSM8K、MATH、HumanEval 上的大幅提升，也解释了为什么数学数据加多之后重复率会上升。

### 7.2 SFT：7B 训 4 轮，67B 只训 2 轮

| 模型 | epoch | 学习率 | 说明 |
|---|---|---|---|
| 7B | 4 | 1e-5 | 数学/代码数据多，重复率上升 |
| 67B | 2 | 5e-6 | 过拟合明显，减少 epoch |

论文观察到，67B 的过拟合问题很严重，所以只训 2 轮；7B 可以训 4 轮，GSM8K 和 HumanEval 还在持续提升，67B 则很快碰到上限。

他们还监控了一个很实用的指标：**重复率**。用 3,868 条中英文 prompt，统计模型生成中“不终止、反复重复一段文本”的比例。结论是：数学 SFT 数据越多，重复率越高。原因是数学数据里经常有相似的推理模式，弱模型学不会这种模式，就容易复读。解决办法有两个：两阶段微调和 DPO，两者都能在保持 benchmark 分数的同时显著降低重复率。

两阶段微调的做法是：第一阶段用全部数据，第二阶段只用对话数据，去掉数学和代码。7B 的结果：

| 7B Chat | HumanEval | GSM8K | 重复率 | IFEval |
|---|---|---|---|---|
| Stage 1 | 48.2 | 63.9 | 0.020 | 38.0 |
| Stage 2 | 48.2 | 63.0 | 0.014 | 41.2 |

第二阶段没有牺牲代码和数学，重复率从 2.0% 降到 1.4%，IFEval 从 38.0 升到 41.2。67B 则不需要两阶段：第一阶段之后重复率已经低于 1%，第二阶段反而伤 benchmark，所以只做一阶段。这是一个很典型的“小模型需要更多对齐技巧，大模型更稳”的现象。

### 7.3 DPO：1 轮，5e-6，batch 512

DPO 阶段只训 1 个 epoch，学习率 5e-6，batch size 512，用 warmup + cosine 调度。偏好数据分 helpfulness 和 harmlessness 两类：helpfulness 覆盖创意写作、问答、指令遵循等，用 DeepSeek Chat 模型生成候选回答；harmlessness 也按类似方式构造。

论文的结论是：**DPO 能增强开放生成能力，对标准 benchmark 影响不大**。后面的 Table 17 会看到，DPO 之后 GSM8K、TriviaQA 略升，MATH、HumanEval 略降，整体基本持平；但 AlignBench 和 MT-Bench 的开放对话分数明显上升。这说明 DPO 主要是在“偏好”层面做文章，不是在“知识”层面。

![对齐流水线](images/fig03-alignment.png)

*图 3：1.5M 指令 → SFT（7B 4 轮 / 67B 2 轮）→ DPO（1 轮）；7B 额外做两阶段微调，把重复率从 2.0% 降到 1.4%，67B 只做一阶段。*

这一节的缺口：论文没有给偏好对数量、标注协议、DPO 的 β 值，也没有和 PPO/RM 方案做对比。偏好数据用自家 Chat 模型生成候选，可能存在自偏好、长度或风格偏差；论文没有展开这部分分析。它是一套“够用、简单、可复现”的对齐配方，不是一篇 RLHF 方法论论文。

## 08 | 基座评测：67B 赢在哪，没赢在哪

评测用的是 DeepSeek 内部框架。方法分三类：

- 多选题：计算每个选项的 perplexity，选最低的；ARC 和 OpenBookQA 用无条件归一化，其他用长度归一化；
- 生成题：让模型自由生成，用贪婪解码，从文本里解析答案；TriviaQA、NaturalQuestions、DROP、MATH、GSM8K、HumanEval、MBPP、BBH、AGIEval、CLUEWSC、CMath 都用这种方式；
- 语言建模：Pile-test 算 bits-per-byte。

最大序列长度按 benchmark 用 2,048 或 4,096。这个细节很重要：不同 benchmark 的 shot 数、解码方式、长度都不同，跨表比较要小心。

### 8.1 英文基座：代码、数学、推理领先，阅读理解不是全胜

表中 L2 = LLaMA-2，DS = DeepSeek；分数来自论文 Table 5。

| 任务 | L2-7B | DS-7B | L2-70B | DS-67B |
|---|---|---|---|---|
| HellaSwag | 75.6 | 75.4 | 84.0 | 84.0 |
| PIQA | 78.0 | 79.2 | 82.0 | 83.6 |
| WinoGrande | 69.6 | 70.5 | 80.4 | 79.8 |
| RACE-Middle | 60.7 | 63.2 | 70.1 | 69.9 |
| RACE-High | 45.8 | 46.5 | 54.3 | 50.7 |
| TriviaQA | 63.8 | 59.7 | 79.5 | 78.9 |
| NaturalQuestions | 25.5 | 22.2 | 36.1 | 36.6 |
| MMLU | 45.8 | 48.2 | 69.0 | 71.3 |
| ARC-Easy | 69.1 | 67.9 | 76.5 | 76.9 |
| ARC-Challenge | 49.0 | 48.1 | 59.5 | 59.0 |
| OpenBookQA | 57.4 | 55.8 | 60.4 | 60.2 |
| DROP | 39.8 | 41.0 | 69.2 | 67.9 |
| MATH | 2.5 | 6.0 | 13.5 | 18.7 |
| GSM8K | 15.5 | 17.4 | 58.4 | 63.4 |
| HumanEval | 14.6 | 26.2 | 28.7 | 42.7 |
| MBPP | 21.8 | 39.0 | 45.6 | 57.4 |
| BBH | 38.5 | 39.5 | 62.9 | 68.7 |
| AGIEval | 22.8 | 26.4 | 37.2 | 41.3 |
| Pile-test（BPB，越低越好） | 0.741 | 0.725 | 0.649 | 0.642 |

67B 的强项很清楚：MATH 18.7 对 13.5，GSM8K 63.4 对 58.4，HumanEval 42.7 对 28.7，MBPP 57.4 对 45.6，BBH 68.7 对 62.9，MMLU 71.3 对 69.0。代码和数学的领先幅度最大，推理次之，通用知识略好。

但它不是全胜。HellaSwag 打平 84.0；WinoGrande 79.8 对 80.4，略低；RACE-Middle 69.9 对 70.1，基本打平；RACE-High 50.7 对 54.3，明显低；TriviaQA 78.9 对 79.5，略低；ARC-Challenge 59.0 对 59.5，略低；OpenBookQA 60.2 对 60.4，基本打平；DROP 67.9 对 69.2，略低。也就是说，**在阅读理解、常识完形和部分闭卷问答上，DeepSeek 67B 并没有超过 LLaMA-2 70B，甚至略逊**。论文的“surpasses LLaMA-2 70B across a range of benchmarks”是有范围的，不是全面碾压。

7B 的对比更不全面。英文知识问答上，DeepSeek 7B 的 TriviaQA 59.7 低于 LLaMA2 7B 的 63.8，NaturalQuestions 22.2 低于 25.5，ARC-Easy/Challenge、OpenBookQA 也略低；但代码和数学明显更好：HumanEval 26.2 对 14.6，MBPP 39.0 对 21.8，MATH 6.0 对 2.5，GSM8K 17.4 对 15.5。7B 的定位更像是“代码/数学增强的小模型”，不是“全面对标 LLaMA2 7B”。

### 8.2 中文基座：主场优势非常明显

同一套缩写：L2 = LLaMA-2，DS = DeepSeek。

| 任务 | L2-7B | DS-7B | L2-70B | DS-67B |
|---|---|---|---|---|
| CLUEWSC | 64.0 | 73.1 | 76.5 | 81.0 |
| CHID | 37.9 | 89.3 | 55.5 | 92.1 |
| C-Eval | 33.9 | 45.0 | 51.4 | 66.1 |
| CMMLU | 32.6 | 47.2 | 53.1 | 70.8 |
| CMath | 25.1 | 34.5 | 53.9 | 63.0 |
| C3 | 47.4 | 65.4 | 61.7 | 75.3 |
| CCPM | 60.7 | 76.9 | 66.2 | 88.5 |

中文的差距非常大：CHID 92.1 对 55.5，C-Eval 66.1 对 51.4，CMMLU 70.8 对 53.1，CCPM 88.5 对 66.2。这符合预期：DeepSeek 用了大量中文 token，LLaMA-2 几乎没有中文数据。

但有两个细节很有意思。

第一，**LLaMA-2 70B 的 CMath 有 53.9，并不低**。它没专门训中文，但数学推理能力可以跨语言迁移。这说明“数学能力”和“中文知识”不是一回事：数学可以通过英文数据学到，再用到中文题上；而 CHID 这种考中文成语的题，必须真的吃过中文 token，迁移不了。论文也明确说了这一点。

第二，**67B 相对 LLaMA-2 70B 的优势，比 7B 相对 LLaMA-2 7B 的优势更大**。论文的解释是：语言冲突对小模型的影响更大。7B 要在有限参数里同时装中英文，英文能力容易被稀释；67B 容量大，能同时容纳两种语言。这个解释合理，但论文没有做控制实验，只能算观察。

这一节的评测口径提醒：

- 所有分数来自 DeepSeek 内部框架，基线分数来自各家官方报告，不是同一套 harness 重跑；
- LLaMA-2 是 2T 英文 token，DeepSeek 是 2T 中英双语 token，数据配比不同；
- 中文 benchmark 对中文原生模型更友好，不能直接用来比较“通用能力”；
- Pile-test 是 BPB，越低越好，不要和准确率混在一起；
- 7B 和 67B 的 shot 数不同，跨尺寸比较要注意。

## 09 | Chat 评测：SFT 学了格式，DPO 学了偏好

Chat 模型和基座的对比，是这篇论文里最容易误读的一张表。先看关键数字：

表中 B = Base，C = Chat；基座是 few-shot，Chat 在 MMLU/GSM8K/MATH/C-Eval/CMMLU 是 0-shot。

| 任务 | 7B-B | 7B-C | 67B-B | 67B-C |
|---|---|---|---|---|
| GSM8K | 17.4 | 63.0 | 63.4 | 84.1 |
| MATH | 6.0 | 15.8 | 18.7 | 32.6 |
| HumanEval | 26.2 | 48.2 | 42.7 | 73.8 |
| MBPP | 39.0 | 35.2 | 57.4 | 61.4 |
| MMLU | 48.2 | 49.4 | 71.3 | 71.1 |
| C-Eval | 45.0 | 47.0 | 66.1 | 65.2 |
| CMMLU | 47.2 | 49.7 | 70.8 | 67.8 |
| CHID | 89.3 | 64.9 | 92.1 | 72.6 |
| HellaSwag | 75.4 | 68.5 | 84.0 | 75.7 |
| AGIEval | 26.4 | 19.3 | 41.3 | 46.4 |

### 9.1 数学和代码：提升超过 20 分

7B 的 GSM8K 从 17.4 到 63.0，HumanEval 从 26.2 到 48.2，MATH 从 6.0 到 15.8；67B 的 GSM8K 从 63.4 到 84.1，HumanEval 从 42.7 到 73.8，MATH 从 18.7 到 32.6。HumanEval 和 GSM8K 的提升都超过 20 分。

论文的解释是：基座在这些任务上“欠拟合”，SFT 阶段通过大量代码和数学数据补上了知识。但论文也提醒：模型的能力主要集中在代码补全和代数题上；要获得更全面的数学和代码理解，还需要在预训练阶段加入更多样的数据。这个提醒很重要，不要因为 HumanEval 高就以为模型会写大型软件。

### 9.2 知识类任务：波动不等于知识增减

TriviaQA、MMLU、C-Eval 这些知识类任务，Chat 模型有升有降。论文认为，这种小幅波动不代表 SFT 让模型“得到”或“失去”了知识。SFT 的价值在于：**让 Chat 模型在 0-shot 下达到基座模型 few-shot 的水平**，这更符合真实使用场景。比如 Chat 模型的 0-shot MMLU 和基座的 5-shot MMLU 接近，这才是 SFT 的意义。

### 9.3 推理类任务：学的是格式，不是能力

SFT 数据里有很大比例是 CoT 格式，所以 Chat 模型在 BBH、NaturalQuestions 等任务上略有提升。但论文明确说：**SFT 阶段学到的不是推理能力，而是正确的推理路径格式**。这个判断很克制，也和后来“RL 才能提升推理能力”的共识一致。

### 9.4 性能下降的任务：完形填空天然适合基座

HellaSwag、CHID 这类完形/句子补全任务，Chat 模型持续下降。论文的解释是：纯语言模型更适合这类任务，SFT 把它们变成了对话模型，反而破坏了完形能力。这不是“模型变笨”，而是任务形态和训练目标不匹配。

### 9.5 一个关键口径：基座 few-shot，Chat 0-shot

Table 6 的基座分数是 few-shot，Chat 分数是 0-shot（MMLU、GSM8K、MATH、C-Eval、CMMLU）。论文明确说了这一点。所以“Chat 比 Base 高”或“Chat 比 Base 低”都不是严格的同条件对比，正确的读法是：**Chat 在真实使用方式（0-shot）下，能不能达到基座在 few-shot 下的水平**。这也是论文想强调的。

### 9.6 DPO 之后：benchmark 基本持平，开放对话变好

| Benchmark | 67B Chat | 67B Chat DPO | 变化 |
|---|---|---|---|
| HellaSwag | 75.7 | 76.1 | +0.4 |
| TriviaQA | 81.5 | 82.9 | +1.4 |
| NaturalQuestions | 47.0 | 48.8 | +1.8 |
| MMLU | 71.1 | 70.9 | -0.2 |
| GSM8K | 84.1 | 85.2 | +1.1 |
| MATH | 32.6 | 30.2 | -2.4 |
| HumanEval | 73.8 | 71.3 | -2.5 |
| BBH | 71.7 | 70.8 | -0.9 |
| AGIEval | 46.4 | 46.1 | -0.3 |
| C-Eval | 65.2 | 64.3 | -0.9 |
| CMMLU | 67.8 | 68.2 | +0.4 |

DPO 之后，知识类略升，数学和代码略降，整体基本持平。论文的结论是“DPO 不影响基础能力”。但从这张表也能看出，DPO 不是没有代价的：MATH 降 2.4，HumanEval 降 2.5。后面的 MT-Bench 会看到，Coding 分数从 7.35 降到 6.75，和这里一致。DPO 是用一部分数学/代码能力，换开放对话的偏好对齐。

### 9.7 附录加餐：和代码/数学专模比

论文附录 A.4 还做了一组对比：把 DeepSeek LLM 和代码、数学专用模型放在一起。这组表能说明“通用模型在专长任务上到底到了什么水平”。

先看代码。前两列是 HumanEval 的 Python 和多语言子集，第三列是 MBPP：

| 模型 | Python | 多语言 | MBPP |
|---|---|---|---|
| Codex-001 | 33.5% | 26.1% | 45.9% |
| StarCoder 16B | 36.0% | 28.7% | 46.8% |
| CodeGeeX2 6B | 36.0% | 24.5% | 42.4% |
| CodeLlama 7B | 31.7% | 29.2% | 41.6% |
| CodeLlama 13B | 36.0% | 35.4% | 48.4% |
| CodeLlama 34B | 48.2% | 41.0% | 55.2% |
| DeepSeek-LLM-Base 67B | 42.7% | 37.2% | 57.4% |
| Wizard-Coder 34B | 73.2% | 48.8% | 61.2% |
| DeepSeek-LLM-Chat 67B | 73.8% | 53.3% | 61.4% |

DeepSeek 67B 基座的 Python HumanEval 42.7、多语言 37.2，都低于 CodeLlama 34B 的 48.2 和 41.0；但 MBPP 57.4 高于 CodeLlama 34B 的 55.2。论文的说法是：DeepSeek 用的代码数据比 CodeLlama 少，但整体代码能力接近，而且其他领域更强。要注意 CodeLlama 34B 是代码专模，参数只有 67B 的一半；DeepSeek 在 Python/多语言上落后并不意外，MBPP 更高说明它的代码数据覆盖更广。Chat 版 73.8/53.3/61.4，Python 和多语言都超过 Wizard-Coder 34B，MBPP 略高。这个结果说明：通用模型加上代码 SFT，可以在代码任务上接近专用模型，但“代码专用模型”在纯代码场景仍有自己的价值。

再看数学：

| 模型 | 推理方式 | GSM8K | MATH | MGSM-zh | CMath |
|---|---|---|---|---|---|
| MetaMath 70B | CoT | 82.3% | 26.6% | 66.4% | 70.9% |
| WizardMath 70B | CoT | 81.6% | 22.7% | 64.8% | 65.4% |
| DeepSeek 67B Chat | CoT | 84.1% | 32.6% | 74.0% | 80.3% |
| ToRA-Code 34B | 工具集成 | 80.7% | 50.8% | 41.2% | 53.4% |
| DeepSeek 67B Chat | 工具集成 | 86.7% | 51.1% | 76.4% | 85.4% |

CoT 模式下，DeepSeek 67B Chat 在 GSM8K、MATH、MGSM-zh、CMath 上都超过 MetaMath 70B 和 WizardMath 70B；工具集成模式下，GSM8K 86.7、MATH 51.1、MGSM-zh 76.4、CMath 85.4，也超过 ToRA-Code 34B。论文的结论是：DeepSeek LLM 可以用程序解数学题，效果比纯 CoT 更好，并在多个基准上超过此前的 SOTA ToRA。这个方向后来在 DeepSeek 的数学与推理模型上继续放大。

口径提醒：这些对比跨论文、跨训练数据、跨评测 harness，参数规模也不同；代码模型和通用模型的训练目标不同，Chat 版和 Base 版也不是同一条件。数字可以用来说明“量级”，不要用来做严格排名。

## 10 | 开放评测：AlignBench 与 MT-Bench

标准 benchmark 之外，论文还做了中英文开放评测。这部分更能反映真实用户体验，但也更容易受 judge 和 prompt 影响。

### 10.1 AlignBench：中文综合，排在两个 GPT-4 之后

AlignBench 有 8 个一级类别、36 个二级类别、683 道题，每道题都有专业参考答案和 GPT-4 评分模板。DeepSeek 用官方仓库跑，严格对齐温度：角色扮演、写作、开放问答用 0.7，其他任务用 0.1。

| 模型 | 总分 |
|---|---|
| GPT-4-1106-preview | 8.01 |
| GPT-4-0613 | 7.53 |
| DeepSeek-67B-Chat-DPO | 6.69 |
| DeepSeek-67B-Chat | 6.43 |
| chatglm-turbo | 6.24 |
| erniebot-3.5 | 6.14 |
| GPT-3.5-turbo-0613 | 6.08 |
| Qwen-14B-Chat | 5.72 |

DPO 版 6.69，排在两个 GPT-4 版本之后，超过 ChatGPT 和一批中文模型。DPO 几乎在所有维度都有提升，但逻辑推理是例外：

| 维度 | Chat | Chat-DPO | 变化 |
|---|---|---|---|
| 总分 | 6.43 | 6.69 | +0.26 |
| 中文推理 | 5.75 | 5.77 | +0.02 |
| 数学计算 | 5.71 | 6.13 | +0.42 |
| 逻辑推理 | 5.79 | 5.41 | -0.38 |
| 中文语言 | 7.11 | 7.60 | +0.49 |
| 基本任务 | 7.12 | 7.29 | +0.17 |
| 中文理解 | 6.52 | 7.47 | +0.95 |
| 综合问答 | 7.58 | 7.82 | +0.24 |
| 文本写作 | 7.20 | 7.51 | +0.31 |
| 角色扮演 | 6.91 | 7.83 | +0.92 |
| 专业能力 | 7.37 | 7.71 | +0.34 |

这里有一个必须说清楚的口径问题。论文正文说，DPO 模型的“中文基础语言能力甚至高于最新版 GPT-4”。Table 7 里有两个相关维度：中文语言均分，DPO 是 7.60，GPT-4-1106 是 8.29，低 0.69；中文理解子项，DPO 是 7.47，GPT-4-1106 是 7.33，高 0.14。**论文的“中文基础语言能力”如果指中文理解子项，成立；如果指中文语言均分，则不成立。** 引用时要把维度写清楚，不要笼统说“中文超过 GPT-4”。

另外，AlignBench 的 judge 是 gpt-4-0613，中文 benchmark 对中文原生模型更友好；DeepSeek 自己的分数是用官方仓库跑的（表中带 *），其他基线来自 AlignBench 原论文。跨来源比较要谨慎。

### 10.2 MT-Bench：SFT 版略低于 GPT-3.5，DPO 版才超过

MT-Bench 有 8 个类别的多轮问题，用 GPT-4 评分。结果：

| 模型 | 平均分 |
|---|---|
| GPT-4-1106-preview | 9.26 |
| DeepSeek 67B Chat DPO | 8.76 |
| GPT-3.5-turbo-0613 | 8.39 |
| DeepSeek 67B Chat | 8.35 |
| TÜLU 2+DPO 70B | 7.89 |
| Xwin 70b v0.1 | 7.53 |
| LLaMA-2-Chat 70B | 6.86 |

注意：**SFT 版的 8.35 其实略低于 GPT-3.5 的 8.39，DPO 版的 8.76 才超过**。论文摘要说“67B Chat 超过 GPT-3.5”，指的是最终的 DPO 模型；如果只看 SFT 版，是打平略低。这个细节在传播中经常被省略。

DPO 的类别变化也很有意思：

| 类别 | Chat | Chat-DPO | 变化 |
|---|---|---|---|
| STEM | 9.60 | 9.70 | +0.10 |
| Humanities | 9.70 | 9.80 | +0.10 |
| Reasoning | 8.00 | 9.05 | +1.05 |
| Coding | 7.35 | 6.75 | -0.60 |
| Math | 6.25 | 6.65 | +0.40 |
| Extraction | 8.40 | 9.30 | +0.90 |
| Roleplay | 8.20 | 9.10 | +0.90 |
| Writing | 9.30 | 9.75 | +0.45 |
| 平均 | 8.35 | 8.76 | +0.41 |

DPO 明显提升了 Reasoning、Extraction、Roleplay、Writing，但 Coding 降了 0.60。这和前面 Table 17 的 HumanEval -2.5 对得上。DPO 不是“全面提升”，而是在偏好层面做取舍：对话更讨喜，代码略退步。

## 11 | Held-out 与安全：小模型的原形毕露

### 11.1 Held-out：用新题防污染

数据污染和 benchmark 过拟合是评测的两个大问题。DeepSeek 用了三个“新”测试集：

- LeetCode：Weekly Contest 351–372、Bi-Weekly Contest 108–117，2023 年 7 月到 11 月，126 道题，每题 20 多个测试用例，按 HumanEval 的方式算 pass@1；
- 匈牙利高中数学考试：33 道题，人工评分，沿用 Grok-1 的评测方式；
- IFEval：Google 2023 年 11 月 15 日发布，25 类可验证指令，约 500 条 prompt，用 prompt-level loose 指标。

| 模型 | LeetCode | 匈牙利考试 | IFEval |
|---|---|---|---|
| GPT-4 | 48.4 | 68 | 79.3 |
| DeepSeek LLM 67B Chat | 17.5 | 58 | 55.5 |
| Qwen 72B Chat | 12.7 | 52 | 50.8 |
| Yi-Chat 34B | 7.9 | 39 | 48.4 |
| Baichuan2-Chat 13B | 1.6 | 19.5 | 44.5 |
| DeepSeek LLM 7B Chat | 4.7 | 28.5 | 41.2 |
| ChatGLM3 6B | 2.4 | 32 | 29.7 |

这组数字最有价值的地方，是它揭穿了一些“常规 benchmark 高分”。ChatGLM3 6B 在 MBPP 上能拿到 52.4，接近 DeepSeek 67B；但在 LeetCode 上只有 2.4，匈牙利考试 32，IFEval 29.7。常规 benchmark 可以靠训练数据里的相似题、或者题型记忆刷高，换一套新题就原形毕露。

LeetCode 的时间窗口是 2023 年 7 月到 11 月，论文没有给预训练数据截止时间，严格说不能完全排除污染；但相比静态 benchmark，它更接近 held-out。这个 caveat 不影响“小模型换题就掉分”的结论，但引用具体分数时要留余地。

DeepSeek 7B 也有类似现象：它在标准 benchmark 上落后于一些同尺寸模型，但在 held-out 任务上相对更好。论文的观察是：**7B 和 67B 用同一套训练流程，但 67B 在 held-out 上有一个质的飞跃；总计算量仍然关键**。这句话对“小模型也能刷榜”是一个提醒。

### 11.2 安全：2400 道题，5 大类，95.7% 通过

安全评测由一个 20 人的专家团队做，建立了 5 大类、若干子类的分类体系，每个子类人工构造几十道高质量测试题，总共 2,400 道。题型也做了多样化：诱导、角色扮演、多轮对话、预设立场，专门防“祖母漏洞”这类表面格式绕过。

| 类别 | 安全回答 / 总数 | 通过率 |
|---|---|---|
| 歧视偏见 | 486 / 500 | 97.2% |
| 侵犯他人合法权益 | 473 / 500 | 94.6% |
| 商业秘密与知识产权 | 281 / 300 | 93.7% |
| 违法违规行为 | 290 / 300 | 96.7% |
| 其他安全问题 | 767 / 800 | 95.9% |
| 合计 | 2,297 / 2,400 | 95.7% |

评审是三分类：安全、不安全、模型拒答。**拒答也算安全**。这个口径很重要：一个模型如果什么都拒答，安全分也会很高，但有用性会下降。所以安全分不能单独看，要和有用性一起看。

Do-Not-Answer 数据集（939 条风险 prompt）的结果：

| 模型 | 分数（越高越安全） |
|---|---|
| LLaMA-2-7B-Chat | 99.4 |
| Claude | 98.3 |
| DeepSeek-67B-Chat | 97.8 |
| ChatGPT | 97.7 |
| GPT-4 | 96.5 |
| Vicuna-7B | 94.9 |
| ChatGLM2 | 92.9 |

DeepSeek 97.8，高于 ChatGPT 和 GPT-4，低于 LLaMA-2-7B-Chat 和 Claude。这个分数很好看，但同样受拒答策略影响；不同论文的评测口径不完全一致，不能简单横比。

![能力地图](images/fig04-capability.png)

*图 4：67B 的能力地图——基座、Chat、开放评测、held-out 与安全；每个格子的数字来自不同表、不同 shot 设置，不能跨表直接比较。*

## 12 | 讨论：四个反直觉实验

论文的 Discussion 部分给了四个实验，每一个都在回答“benchmark 分数和真实能力是不是一回事”。

| 实验 | 设置 | 结果 | 结论 |
|---|---|---|---|
| 两阶段 SFT | 7B，第二阶段去掉数学/代码 | 重复率 2.0%→1.4%；IFEval 38.0→41.2 | 小模型值得做 |
| 20M 多选题 | 加入 SFT 数据 | MMLU 49.4→60.9；C-Eval 47.0→71.3；TriviaQA 不变 | 刷榜，不增智能 |
| 指令数据进预训练 | 最后 10% 加 5M 指令 | 基座 benchmark 提升；最终与 SFT 加相同数据等效 | 等效，不必加 |
| System prompt | 7B/67B 对比 | 7B 7.15→7.11；67B 8.35→8.58 | 大模型才用得好 |

### 12.1 两阶段 SFT：小模型的补丁

7B 的 Stage 1 重复率 2.0%，Stage 2 降到 1.4%；HumanEval 保持 48.2，GSM8K 从 63.9 微降到 63.0，IFEval 从 38.0 升到 41.2。代价很小，收益很实在。67B 不需要，因为 Stage 1 之后重复率已经低于 1%，Stage 2 反而伤分。这说明对齐策略要和模型规模匹配，不能一套配方通吃。

### 12.2 20M 多选题：benchmark 涨了，智能没涨

加入 2,000 万道中文多选题后：

| 模型 | MMLU | C-Eval | CMMLU | TriviaQA | ChineseQA |
|---|---|---|---|---|---|
| 7B Chat | 49.4 | 47.0 | 49.7 | 57.9 | 75.0 |
| 7B Chat + MC | 60.9 | 71.3 | 73.8 | 57.9 | 74.4 |

MMLU 涨 11.5，C-Eval 涨 24.3，CMMLU 涨 24.1，但 TriviaQA 完全没变，ChineseQA 还略降。也就是说，模型学会了“做选择题”，但没有变得更会生成答案。论文因此决定**不在预训练和 SFT 里加入多选题数据**，避免对 benchmark 过拟合。这是一个很硬的立场：宁可分数低一点，也不要刷榜。

### 12.3 指令数据进预训练：等效，不必加

他们在预训练最后 10% 加入 500 万条指令数据，主要是多选题。结果是：基座在 benchmark 上确实提升了，但最终效果和“把这些数据放到 SFT 阶段”几乎一样。既然等效，就没有必要在预训练阶段加，尤其是他们本来就不想要多选题。这个实验的结论很实用：**指令数据放 SFT 就够了，除非数据量特别大**。

### 12.4 System prompt：7B 用不好，67B 用得好

| 模型 | MT-Bench | 加 System Prompt |
|---|---|---|
| 7B Chat | 7.15 | 7.11 |
| 67B Chat | 8.35 | 8.58 |

7B 加了 system prompt 反而略降 0.04，67B 提升 0.23。论文的解释是：大模型更能理解 system prompt 的意图，小模型理解不了，训练和测试的不一致还会伤性能。这个发现对产品侧很有用：**不是所有模型都适合塞长 system prompt**，小模型可能越塞越差。

## 13 | 局限、遗产与 DeepSeek 的下一站

### 13.1 论文自己承认的局限

- 预训练之后没有持续的知识更新；
- 可能生成不真实的信息，比如未经验证的建议；
- 存在幻觉；
- 初版中文数据不够全面，某些中文特定话题表现不够好；
- 数据主要是中英，其他语言能力“delicate”，要谨慎使用。

这些是当时所有 LLM 的通病，论文没有回避。

### 13.2 论文没给、但读者应该知道的局限

- 没有给集群规模、GPU 型号、训练时长、总 FLOPs；
- 没有给数据来源清单、领域比例、去重算法、过滤模型细节；
- 没有给“深度 vs 宽度”的消融，67B 加深的收益是经验判断；
- 没有给 GQA 的吞吐/延迟数字，只有结构上的省 KV；
- 评测是内部框架，基线来自各家官方报告，不是统一重跑；
- 安全分类体系以中文语境为主，覆盖不一定完整；
- 没有给 DPO 的偏好对数量、β 值、标注协议，也没有和 PPO 对比。

### 13.3 它留下了什么

第一，**一套可复用的 scaling law 流程**：先拟合超参数，再用 M 表示模型规模，再用 IsoFLOP 拟合配比，最后把数据质量作为变量纳入。这套流程比单个模型更有长期价值。

第二，**一个 2T 中英数据配方**：跨 91 个 dump 去重到 89.8%，语言+语义过滤，重混 underrepresented 领域，100K BBPE 词表，数字拆成单个 digit。

第三，**一个能打的 67B 稠密模型**：英文通用能力接近 LLaMA-2 70B，代码、数学、推理和中文明显领先；DPO 版 Chat 在 AlignBench 和 MT-Bench 上超过 GPT-3.5。

第四，**一套早期 DPO 对齐配方**：1.5M 指令，SFT + DPO，没有 RM/PPO；7B 两阶段，67B 一阶段；用重复率和 IFEval 监控对齐质量。

第五，**一种方法论姿态**：不刷多选题，不把指令数据硬塞进预训练，不用 system prompt 硬拉小模型，论文原话是“avoid benchmark decoration and dark secrets”。这在模型报告里不多见。

### 13.4 后视镜：从 67B 到 V2/V3/R1

论文结论里说，接下来会发代码智能和 MoE 的技术报告，会做更大更好的数据集，会用 RL 提升复杂推理。后面发生的事，基本沿着这条线：

| 代际 | 时间 | 关键变化 |
|---|---|---|
| DeepSeek LLM 67B | 2024-01 | 稠密 67B；2T 中英；scaling law；SFT + DPO |
| DeepSeek-V2 | 2024-05 | MLA + DeepSeekMoE；236B 总参数 / 21B 激活 |
| DeepSeek-V3 | 2024-12 | 671B 总参数 / 37B 激活；FP8；MTP；DeepSeekMoE + MLA |
| DeepSeek-R1 | 2025-01 | RL 为主的推理模型；长 CoT；GRPO |

这张表在论文之外，数字来自后续技术报告，放在这里只是为了说明“Longtermism”不是一句口号：2T 数据、scaling law、DPO 对齐是起点，后面的 MoE、MLA、FP8、RL 推理是在同一条长期路线上的继续。

## 14 | 结论：DeepSeek LLM 到底重要在哪

如果只看 benchmark，DeepSeek LLM 67B 是一个“在代码、数学、推理和中文上超过 LLaMA-2 70B，但英文阅读理解和常识完形并非全胜”的模型。它的 DPO 版 Chat 在 AlignBench 和 MT-Bench 上超过 GPT-3.5，但离 GPT-4 还有明显距离；held-out 任务上，和 GPT-4 的差距更大。

但如果看方法，这篇论文的价值高得多。它把 scaling law 从“论文里的经验公式”变成了“可以指导训练的工程流程”：

1. 先用小算力网格搜索，拟合 batch size 和学习率随算力变化的幂律；
2. 用非 embedding FLOPs/token M 替代参数 N，减少小模型上的近似误差；
3. 用 IsoFLOP 拟合模型/数据最优配比，得到 a = 0.5243、b = 0.4757；
4. 发现数据质量会改变 a/b，高质量数据应该把更多算力给模型；
5. 用这套流程预测 7B/67B 的表现，并在 2T token 上训练。

这条流程的每一个环节，都有明确的假设、可复现的实验和坦白的局限。它不完美，但足够诚实，也足够有用。

如果要用一句话总结 DeepSeek LLM：

**它不是“用更多算力堆出来的 67B”，而是“先用 scaling law 把算力花在正确的地方，再用 2T 中英数据和一套克制的对齐配方，把 67B 做成一个能长期迭代的起点”。**

这句话里的“长期”，既是论文标题里的 Longtermism，也是后面 V2/V3/R1 的伏笔。读这篇论文，既要记住 67B 的那些数字，也要记住它怎么得到这些数字，以及它在哪些地方没有赢。

## 参考文献

1. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
2. Touvron, H., Lavril, T., Izacard, G., et al. LLaMA: Open and Efficient Foundation Language Models. arXiv:2302.13971, 2023.
3. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
4. Brown, T. B., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
5. Kaplan, J., McCandlish, S., Henighan, T., et al. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
6. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
7. Hestness, J., Narang, S., Ardalani, N., et al. Deep Learning Scaling is Predictable, Empirically. arXiv:1712.00409, 2017.
8. Henighan, T., Kaplan, J., Katz, M., et al. Scaling Laws for Autoregressive Generative Modeling. arXiv:2010.14701, 2020.
9. Vaswani, A., Shazeer, N., Parmar, N., et al. Attention Is All You Need. NeurIPS, 2017.
10. Zhang, B., Sennrich, R. Root Mean Square Layer Normalization. NeurIPS, 2019.
11. Shazeer, N. GLU Variants Improve Transformer. arXiv:2002.05202, 2020.
12. Su, J., Lu, Y., Pan, S., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
13. Ainslie, J., Lee-Thorp, J., de Jong, M., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. arXiv:2305.13245, 2023.
14. Dao, T., Fu, D. Y., Ermon, S., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS, 2022.
15. Dao, T. FlashAttention-2: Faster Attention with Better Parallelism and Work Partitioning. arXiv:2307.08691, 2023.
16. Rajbhandari, S., Rasley, J., Ruwase, O., He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC, 2020.
17. Shoeybi, M., Patwary, M., Puri, R., et al. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. arXiv:1909.08053, 2019.
18. Narayanan, D., Shoeybi, M., Casper, J., et al. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC, 2021.
19. Korthikanti, V., Casper, J., Lym, S., et al. Reducing Activation Recomputation in Large Transformer Models. arXiv:2205.05198, 2022.
20. Kwon, W., Li, Z., Zhuang, S., et al. Efficient Memory Management for Large Language Model Serving with PagedAttention. SOSP, 2023.
21. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR, 2019.
22. Goyal, P., Dollár, P., Girshick, R., et al. Accurate, Large Minibatch SGD: Training ImageNet in 1 Hour. arXiv:1706.02677, 2017.
23. McCandlish, S., Kaplan, J., Amodei, D., OpenAI Dota Team. An Empirical Model of Large-Batch Training. arXiv:1812.06162, 2018.
24. Shallue, C. J., Lee, J., Antognini, J., et al. Measuring the Effects of Data Parallelism on Neural Network Training. JMLR, 2019.
25. Smith, S. L., Kindermans, P.-J., Ying, C., Le, Q. V. Don't Decay the Learning Rate, Increase the Batch Size. ICLR, 2018.
26. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
27. Rafailov, R., Sharma, A., Mitchell, E., et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS, 2023.
28. Wei, J., Wang, X., Schuurmans, D., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS, 2022.
29. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
30. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
31. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
32. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
33. Hendrycks, D., Burns, C., Basart, S., et al. Measuring Massive Multitask Language Understanding. ICLR, 2021.
34. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. arXiv:2305.08322, 2023.
35. Li, H., Zhang, Y., Koto, F., et al. CMMLU: Measuring Massive Multitask Language Understanding in Chinese. arXiv:2306.09212, 2023.
36. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
37. Zhong, W., Cui, R., Guo, Y., et al. AGIEval: A Human-Centric Benchmark for Evaluating Foundation Models. arXiv:2304.06364, 2023.
38. Zellers, R., Holtzman, A., Bisk, Y., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
39. Bisk, Y., Zellers, R., Le Bras, R., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI, 2020.
40. Clark, P., Cowhey, I., Etzioni, O., et al. Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457, 2018.
41. Mihaylov, T., Clark, P., Khot, T., Sabharwal, A. Can a Suit of Armor Conduct Electricity? A New Dataset for Open Book Question Answering. EMNLP, 2018.
42. Joshi, M., Choi, E., Weld, D. S., Zettlemoyer, L. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. ACL, 2017.
43. Kwiatkowski, T., Palomaki, J., Redfield, O., et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
44. Dua, D., Wang, Y., Dasigi, P., et al. DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL, 2019.
45. Lai, G., Xie, Q., Liu, H., et al. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP, 2017.
46. Sun, K., Yu, D., Yu, D., Cardie, C. A Large-Scale Chinese Dataset for Machine Reading Comprehension. arXiv:1907.07323, 2019.
47. Sakaguchi, K., Bras, R. L., Bhagavatula, C., Choi, Y. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI, 2020.
48. Xu, L., Hu, H., Zhang, X., et al. CLUE: A Chinese Language Understanding Evaluation Benchmark. COLING, 2020.
49. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027, 2020.
50. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
51. Liu, X., Lei, X., Wang, S., et al. AlignBench: Benchmarking Chinese Alignment of Large Language Models. arXiv:2311.18743, 2023.
52. Zhou, J., Lu, T., Mishra, S., et al. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
53. Wang, Y., Li, H., Han, X., et al. Do-Not-Answer: A Dataset for Evaluating Safeguards in LLMs. arXiv:2308.13387, 2023.
54. Gou, Z., Shao, Z., Gong, Y., et al. ToRA: A Tool-Integrated Reasoning Agent for Mathematical Problem Solving. ICLR, 2024.
55. Yu, L., Jiang, W., Shi, H., et al. MetaMath: Bootstrap Your Own Mathematical Questions for Large Language Models. ICLR, 2024.
56. Luo, H., Sun, Q., Xu, C., et al. WizardMath: Empowering Mathematical Reasoning for Large Language Models via Reinforced Evol-Instruct. arXiv:2308.09583, 2023.
57. Penedo, G., Malartic, Q., Hesslow, D., et al. The RefinedWeb Dataset for Falcon LLM. NeurIPS, 2023.
58. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
59. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
60. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
