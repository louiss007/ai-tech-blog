# Gemma 3：多模态三本账

> 逐节拆解 2025 年 3 月的《Gemma 3 Technical Report》
>
> 适合读者：想搞清 1B/4B/12B/27B 的参数口径、5:1 局部/全局注意力怎么省 KV cache、SigLIP + Pan & Scan 怎么处理图片、QAT 量化怎么落地、以及 27B 的成绩单和安全评测怎么读的读者

2025 年 3 月 12 日，Google DeepMind 发布 Gemma 3；3 月 25 日，技术报告挂上 arXiv（2503.19786v1）。这一代有四个尺寸：1B、4B、12B、27B。1B 是纯文本模型，4B/12B/27B 带视觉；上下文 128K（1B 为 32K）；所有模型都用知识蒸馏训练；除了原始 checkpoint，还提供 QAT 量化版本。

如果只用一句话概括：**Gemma 3 不是一次架构革命，而是把小模型真正会遇到的三个工程问题——多模态怎么省 token、128K 上下文怎么省 KV cache、量化后怎么还能用——分别做了一笔账。** 论文摘要的四个关键词是 multimodal、at least 128K tokens、reduce KV-cache memory、trained with distillation；正文里最值得读的，也是这四件事背后的取舍。

这篇精读按论文结构走：先看四个尺寸和参数口径；再拆架构、视觉、预训练、QAT、后训练；然后拆 Arena、标准基准、附录成绩单、长上下文、多模态、多语言；最后看记忆与隐私、安全与责任、局限和结论。所有数字以 arXiv v1 为准；论文自己口径不一致的地方，会单独标出来。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Gemma 3 Technical Report |
| 作者 | Gemma Team, Google DeepMind |
| 发布 | 2025-03-12 发布；arXiv:2503.19786v1，2025-03-25；本文以 v1 为准 |
| 尺寸 | 1B、4B、12B、27B |
| 模态 | 1B 纯文本；4B/12B/27B 文本 + 图像（SigLIP） |
| Checkpoint | 预训练 base、指令微调 IT；另有 QAT 量化版本 |
| 上下文 | 128K（1B 为 32K） |
| 架构 | Decoder-only；GQA；pre/post RMSNorm；QK-norm；5:1 局部/全局；局部窗口 1,024；RoPE base 10k（局部）/1M（全局） |
| 词表 | 262k（正文；Table 1 题注写 256k） |
| 数据 | 1B 2T、4B 4T、12B 12T、27B 14T token；文本 + 图像；多语言 |
| 训练 | 全系知识蒸馏；每个 token 采样 256 个 logits |
| 设施 | 512 / 2,048 / 6,144 / 6,144 芯片；TPUv5e / v5e / v4 / v5p |
| 后训练 | 大 IT 教师蒸馏 + RL（BOND/WARM/WARP）+ 人类反馈/代码执行/数学真值奖励 |
| 关键数字 | 27B IT：MMLU-Pro 67.5、MATH 89.0、HumanEval 87.8、MMMU 64.9、Arena Elo 1338 |
| 量化 | 27B int4 权重 14.1GB；加 32K KV 后 32.8GB |
| 安全 | 定性为主；CBRN 知识低；ShieldGemma 2 4B 图像安全分类器 |

六个必须记住的数字，以及它们各自的尺子：

- **262k**：词表大小。正文写 262k，Table 1 题注写 256k；按 262,144 理解更合理——1B 的嵌入参数 302M ÷ 262,144 ≈ 1,152，刚好是一个整数 d_model；
- **5:1 / 1,024**：每 5 层局部注意力配 1 层全局注意力，局部窗口 1,024。128K 上下文里，只有 1/6 的层需要存全量 KV；
- **14T / 12T / 4T / 2T**：27B / 12B / 4B / 1B 的预训练 token。全系都做蒸馏，不是只蒸馏小模型；
- **256**：每张图压缩成 256 个 soft token。400M SigLIP、896×896 输入、编码器冻结，4B/12B/27B 共用；
- **1338**：27B IT 在 Chatbot Arena 的 Elo，rank 9，2025-03-08 的初步结果；高于 DeepSeek-V3 的 1318、Llama-3.1-405B 的 1269、Gemma 2 27B 的 1220，低于 DeepSeek-R1 的 1363、o1 的 1352；
- **14.1GB / 32.8GB**：27B 的 int4 权重 / 加 32K KV 后的内存。前者能进 24GB 卡，后者不能；128K 还要再往上。

![Gemma 3 的四个尺寸与产品线](images/fig01-overview.png)

*图 1：Gemma 3 的四个尺寸。1B 纯文本、32K 上下文；4B/12B/27B 带视觉、128K 上下文。名字更接近总参数；非嵌入参数分别是 0.698B / 3.209B / 10.759B / 25.600B。*

## 01 | 全貌：四个尺寸，一条产品线

Gemma 3 的四个尺寸不是“同一配方等比放大”，而是把端侧、单卡、工作站三个部署档位拆开：

- **1B：纯文本，32K 上下文。** 没有视觉编码器，定位是手机、CPU、低功耗设备；
- **4B：多模态，128K 上下文。** 和 12B/27B 共用 400M SigLIP 编码器，定位是端侧/单卡；
- **12B：多模态，128K 上下文。** 定位是单机/单卡，是 27B 的“降本版”；
- **27B：多模态，128K 上下文。** 定位是工作站/服务端，是这次发布的旗舰。

| 模型 | 视觉编码器 | 嵌入参数 | 非嵌入参数 | 总参数（加总） |
|---|---|---|---|---|
| 1B | 0 | 302M | 698M | 1.000B |
| 4B | 417M | 675M | 3,209M | 4.301B |
| 12B | 417M | 1,012M | 10,759M | 12.188B |
| 27B | 417M | 1,416M | 25,600M | 27.433B |

*Table 1 给的是三列：视觉编码器、嵌入参数、非嵌入参数；“总参数”是本文把三列相加得到的，论文没有直接给这一列。*

| 模型 | 预训练 token | 上下文 | 训练芯片 | 定位 |
|---|---|---|---|---|
| 1B | 2T | 32K | 512 TPUv5e | 手机 / CPU 文本 |
| 4B | 4T | 128K | 2,048 TPUv5e | 端侧 / 单卡多模态 |
| 12B | 12T | 128K | 6,144 TPUv4 | 单机 / 单卡 |
| 27B | 14T | 128K | 6,144 TPUv5p | 工作站 / 服务端 |

*预训练 token 来自 §2.2；芯片来自 Table 2；上下文来自 §2。*

这里有一个跨代命名坑。Gemma 2 的名字是**非嵌入参数**：2B 的非嵌入是 2.02B，总参数是 2.61B；27B 的非嵌入是 26.05B，总参数是 27.23B。Gemma 3 按 Table 1 加总，名字更接近**总参数**：1B 总参数 1.000B、4B 4.301B、12B 12.188B、27B 27.433B。论文没有解释命名口径，但两代放在一起时不能直接拿“27B”当同一个参数口径。

| 项目 | Gemma 2 27B | Gemma 3 27B | 差 |
|---|---|---|---|
| 嵌入 | 1.180B | 1.416B | +0.236B |
| 视觉 | 0 | 0.417B | +0.417B |
| 非嵌入 | 26.047B | 25.600B | -0.447B |
| 总参数 | 27.228B | 27.433B | +0.205B |

*Gemma 2 的数字来自其 Table 2；Gemma 3 来自其 Table 1。两代“27B”的总参数只差 0.205B，但 Gemma 3 的非嵌入参数反而少 0.447B；多出来的是更大的词表嵌入和 417M 视觉编码器。*

这个细节很重要：**Gemma 3 27B 的能力提升，不是靠“非嵌入参数变多”换来的**。它的语言主干甚至比 Gemma 2 27B 略小，增加的是视觉编码器和嵌入；真正的增量来自数据、蒸馏和后训练配方。

嵌入占比也值得看一眼：1B 的嵌入是 302M，占总参数 30.2%；4B 是 675M / 4.301B ≈ 15.7%；12B 是 1.012B / 12.188B ≈ 8.3%；27B 是 1.416B / 27.433B ≈ 5.2%。**模型越小，词表成本占比越高**：1B 真正用于语言建模的非嵌入参数只有 698M，27B 有 25.600B；同样叫“1B”，名义尺寸和有效容量的差距比大模型更大。1B 不带视觉，论文没有解释原因；一个合理推测是 417M 编码器对 1B 来说占比太高，而且端侧文本是它的主要场景。这是推测，不是论文结论。

“open”的范围也要说清楚。论文说“release all our models to the community”，指的是开放权重和模型卡；这不等于训练数据、训练代码、数据配方全部开放。读这篇报告时，最好把“open”理解为**开放权重 + 可下载的 base/IT/QAT checkpoint + 一份责任报告**，而不是完全可复现的开源项目。

## 02 | 架构：5:1、1,024 窗口、QK-norm

Gemma 3 的主干仍是 decoder-only Transformer，和 Gemma 1/2 同源：GQA、pre-norm 与 post-norm RMSNorm。真正的变化有四处：

1. **局部/全局比例从 1:1 改成 5:1。** 每 5 层局部滑窗配 1 层全局注意力，第一层是局部层；
2. **局部窗口从 4,096 缩到 1,024。** 这是为了在 128K 上下文下压 KV cache；
3. **用 QK-norm 替代 Gemma 2 的 soft-capping。** 对 query/key 做归一化，控制点积的尺度；论文没有给 QK-norm vs soft-capping 的消融；
4. **RoPE base 分开设置。** 局部层保持 10k，全局层提高到 1M；预训练先用 32K 序列，最后再扩到 128K。

| 项目 | Gemma 2 | Gemma 3 |
|---|---|---|
| 局部/全局 | 1:1，局部 4,096 / 全局 8,192 | 5:1，局部 1,024 / 全局全上下文 |
| 上下文 | 8K | 128K（1B 32K） |
| 注意力 logit 控制 | tanh soft-capping（50 / 30） | QK-norm |
| RoPE | 10k | 局部 10k / 全局 1M |
| 视觉 | 无 | SigLIP 400M，256 tokens/图 |
| 量化 | 无 QAT | QAT int4 / per-block int4 / fp8 |

*Gemma 2 的配置来自其论文；Gemma 3 来自 §2。Gemma 3 报告没有像 Gemma 2 那样给完整的层数、头数、d_model、FFN 维度表，这是复现时的一个缺口。*

GQA 的细节也没有展开。Gemma 2 明确写 `num_groups = 2`，Gemma 3 只说用 GQA，没有给 query 头/KV 头的数量。GQA 和 5:1 是两个独立的乘数：GQA 决定每个 KV 头服务多少 query 头，5:1 决定多少层需要存全量 KV。复算 KV cache 时，不能假设两代的 GQA 配置一样；论文只给了 Table 3 的实测内存，没有给公式。

### 2.1 为什么是 5:1，而不是 1:1

Gemma 2 的做法是局部层和全局层交替，比例 1:1；到 8K 上下文时，这个配置还算便宜。Gemma 3 把上下文拉到 128K，如果还按 1:1，一半的层都要存 128K 的 KV，显存会爆炸。5:1 的意思是：**每 6 层里只有 1 层需要看全上下文，另外 5 层只看最近 1,024 个 token。** 这样 KV cache 的主要开销就从“所有层”变成“1/6 的层”。

论文的消融（Fig. 3）说，局部/全局比例从 1:1 改到 3:1、5:1、7:1，验证集困惑度的变化很小，7:1 也可以。也就是说，5:1 不是“质量最优”的比例，而是“在质量几乎不掉的前提下，把 KV cache 压到更低”的工程选择。Fig. 4 进一步说，局部窗口从 4,096 缩到 2,048、1,024、512，困惑度差异也很小；1,024 是成本和质量的折中。

这两个消融都是**纯文本 2B 模型**上做的，不是最终 4B/12B/27B 的完整评测。它们能说明“比例和窗口可以压”，但不能直接推出“128K 检索质量不掉”；后者要看 Table 15 的 RULER/MRCR，后面会看到明显下降。

### 2.2 KV cache 的账：60% → 15% → 更少

论文用几个 2B 配置对比推理显存：

- **global only**：所有层都看全上下文，这是 Llama/Gemma 1 的标准做法；32K 上下文时，KV cache 带来的显存开销约 **60%**；
- **1:3 + sw=1024**：每 3 层局部配 1 层全局，局部窗口 1,024；开销降到 **15% 以下**；
- **5:1 + sw=1024**：Gemma 3 的配置，开销更低。

这不是“长上下文免费”，而是“把长上下文的成本从所有层挪到 1/6 的层”。代价是：局部层看不到 1,024 以外的信息，只有全局层保留全上下文通路。对检索、长文档问答这类任务，全局层的数量和质量会直接影响效果。

Table 3 给出了每个尺寸在 32K 上下文下的 KV 增量。把四种权重格式的“+KV”行相减，会发现一个很有意思的规律：**同一尺寸的 KV 增量在 bf16、int4、int4-block、SFP8 四列里完全相同**——1B 是 0.9GB，4B 是 4.7GB，12B 是 14.9GB，27B 是 18.7GB。这说明表里的 KV cache 不随权重格式变化，应该是统一按 8 bit 计的；表题里的“quantized in 8 bits”说的是 KV cache，Int4/SFP8 说的是权重。

| 模型 | 32K KV 增量 | 128K KV 粗算（4×） | int4 权重 | 128K 总内存粗算 |
|---|---|---|---|---|
| 1B | 0.9GB | 3.6GB | 0.5GB | 4.1GB |
| 4B | 4.7GB | 18.8GB | 2.6GB | 21.4GB |
| 12B | 14.9GB | 59.6GB | 6.6GB | 66.2GB |
| 27B | 18.7GB | 74.8GB | 14.1GB | 88.9GB |

*KV 增量来自 Table 3 的“+KV”行减去权重行；128K 是按 4× 的粗算，假设 KV 随上下文线性增长。局部层在 1,024 后饱和，所以 128K 的实际 KV 会低于 4×；这张表是上限，不是精确值。总内存不含激活、框架开销和 batch。*

这张表是 Gemma 3 最实用的部署结论之一：**27B 的 int4 权重只有 14.1GB，能进 24GB 卡；但 32K KV 一加就是 32.8GB，24GB 卡放不下。** 128K 上下文更不是“int4 就能跑”的场景——粗算要 89GB，需要多卡、KV 量化/offload，或者换更小的尺寸。4B 的 128K 粗算约 21GB，是单张 24GB 卡勉强能碰的档位；12B 的 128K 约 66GB，已经进入多卡/工作站区间。

![Gemma 3 的局部/全局注意力与 KV cache](images/fig02-architecture.png)

*图 2：5 层局部 + 1 层全局，局部窗口 1,024；32K 时 global-only 的 KV 开销约 60%，1:3 + sw=1024 降到 15% 以下。27B 的 int4 权重 14.1GB，加 32K KV 后 32.8GB；128K 粗算约 89GB（上限）。*

### 2.3 长上下文的实现：32K 预训练，最后扩到 128K

Gemma 3 不是从零用 128K 序列训练，而是先用 32K 预训练，最后再把 4B/12B/27B 扩到 128K，同时 rescale RoPE。论文说全局层的 RoPE base 从 10k 提到 1M，局部层保持 10k；扩上下文时参考了 Positional Interpolation 的思路，scaling factor 取 8。

这里有一个算术上的小问题：32K × 8 = 256K，但论文的目标是 128K（4×）。论文没有解释“scaling factor 8”和“32K → 128K”之间的关系，也没有说这个 8 是 RoPE 频率的缩放系数还是别的口径。**不要把 8 当成“上下文翻了 8 倍”**；以论文明确写的 128K 为准。

论文自己给的长上下文结论也很克制：模型能泛化到 128K，但继续往上会快速退化。Table 15 的数字更直接：27B IT 的 RULER 从 32K 的 91.1 掉到 128K 的 66.0，MRCR 从 63.2 掉到 59.3；12B IT 的 RULER 从 80.3 掉到 57.1。**“支持 128K”和“128K 上同样好”是两件事。**

## 03 | 视觉：SigLIP + 256 tokens + Pan & Scan

Gemma 3 的多模态不是“从零训一个 VLM”，而是把视觉编码器接到语言模型上：

- **编码器**：400M 的 SigLIP 变体，ViT 结构，CLIP loss 的变体训练；输入固定 896×896；
- **冻结**：编码器在训练语言模型时保持冻结，只训练语言模型；
- **共享**：4B、12B、27B 共用同一个视觉编码器；1B 没有视觉编码器；
- **压缩**：每张图经过编码器和平均池化，压成固定 **256 个 soft token**；
- **Pan & Scan**：参考 LLaVA 的灵活分辨率思路，推理时把大图/非方图切成不重叠的块，每块 resize 到 896×896，再送进编码器；切块数量有上限，且只在需要时启用，可以关掉换速度。

“每张图 256 个 token”是 Gemma 3 视觉成本控制的核心。对比一下：如果按 896×896 的 patch 序列直接送进语言模型，token 数会多得多；压到 256 个，意味着图像信息和文本在同一个上下文预算里竞争时，图像不会一口吃掉几万 token。代价是细节被压缩——高分辨率图片不会因为“支持 896”就免费变清楚。

| 分辨率 | DocVQA | InfoVQA | TextVQA |
|---|---|---|---|
| 256 | 31.9 | 23.1 | 44.1 |
| 448 | 45.4 | 31.6 | 53.5 |
| 896 | 59.8 | 33.7 | 58.0 |

*Table 7：用短 schedule 的 2B Gemma 模型做视觉编码器预训练消融，不是最终 4B/12B/27B 的成绩。896 在三个基准上都最好，DocVQA 的提升尤其明显。*

| 模型 | DocVQA | InfoVQA | TextVQA |
|---|---|---|---|
| 4B | 72.8 → 81.0（+8.2） | 44.1 → 57.0（+12.9） | 58.9 → 60.8（+1.9） |
| 27B | 85.6 → 90.4（+4.8） | 59.4 → 76.4（+17.0） | 68.6 → 70.2（+1.6） |

*Table 8：Pan & Scan 的增益。表题说评测对象是 pre-trained checkpoint，正文说“27B IT model”；论文没有统一这个口径。数字本身说明：P&S 对文档、信息图这类需要读字的任务增益最大，对普通 TextVQA 增益较小。*

P&S 的读法是：**它不是训练时的新能力，而是推理时的“分辨率补丁”。** 编码器仍然只吃 896×896；P&S 通过切块把大图的有效分辨率补回来。对文档 OCR、图表、信息图，这个补丁很值；对普通照片，收益有限，还会增加推理成本。论文没有给切块上限 N 的具体值，也没有给 P&S 的延迟开销，这是部署时要注意的缺口。

Gemma 3 还和 PaliGemma 2 做了对比（Table 12）。PaliGemma 2 是专门的 VLM，Gemma 3 是“通用语言模型 + 冻结视觉编码器”，两者不是同一类系统；但在文档理解上，Gemma 3 27B 反而更好：

| 基准 | PG2 27B | Gemma 3 27B | 差 |
|---|---|---|---|
| DocVQA | 85.1 | 89.5 | +4.4 |
| InfoVQA | 50.2 | 64.6 | +14.4 |
| TextVQA | 75.1 | 83.2 | +8.1 |
| ChartQA | 71.3 | 83.4 | +12.1 |
| AI2D | 84.6 | 86.5 | +1.9 |
| OKVQA | 70.6 | 71.1 | +0.5 |
| CountBenchQA | 87.4 | 87.8 | +0.4 |
| COCO caption | 145 | 144 | -1 |
| VQAv2 | 85.8 | 85.1 | -0.7 |
| TallyQA | 82.1 | 81.7 | -0.4 |

*Table 12：PG2 = PaliGemma 2。Gemma 3 的预训练 checkpoint 按 PaliGemma 2 的迁移协议微调，只 sweep 学习率。Gemma 3 在文档/图表类任务上领先，在 COCO caption、VQAv2、TallyQA 上略低。*

视频方面，论文只给了两个 0-shot、16 帧的评测（Table 17）：Perception Test MCVQA 是 50.6 / 54.9 / 58.1（4B/12B/27B），ActivityNet-QA 是 46.3 / 50.4 / 52.8。论文没有描述视频训练数据或时序建模，读的时候要把它当成“图像模型的帧采样评测”，不是专门的视频模型。

## 04 | 预训练：14T token、262k 词表、全系蒸馏

### 4.1 数据与词表

Gemma 3 的预训练 token 比 Gemma 2 略多：27B 14T、12B 12T、4B 4T、1B 2T。论文说“slightly larger token budget than Gemma 2”，增量主要是图像和文本的混合，以及更多的多语言数据。

多语言方面，论文加了单语数据和并行数据，并用一个受 Unimax 启发的策略处理语言表示不均衡。但**论文没有给语言数量、语言列表、各语言配比**；它只说“更广的语言覆盖”。所以像“140 种语言”这样的数字，不应该说成论文的结论——论文本身没有这个口径。

分词器沿用 Gemini 2.0：SentencePiece，拆分数字、保留空白、byte-level 编码，词表 262k。这个分词器对非英语更平衡。Table 1 的题注写“256k entries”，正文写 262k；按 262,144 理解更合理，因为 1B 的嵌入参数 302M ÷ 262,144 ≈ 1,152，正好是一个整数 d_model。这个不一致不影响结论，但引用词表大小时要注明出处。

过滤沿用 Gemma 系列的四件事：降低不安全/不受欢迎语句的风险、去除某些个人信息和敏感数据、从预训练数据中清除评测集、通过减少敏感输出的扩散来降低复述风险。此外还有一个受 Sachdeva et al. 启发的质量重加权步骤，用来降低低质量数据的出现。

### 4.2 蒸馏：只学 256 个 logits

Gemma 3 的预训练主线是知识蒸馏，而且**所有尺寸都蒸馏**，不是只蒸馏小模型。有一个值得单独说的细节：

- 每个 token 从教师分布里**采样 256 个 logits**，采样概率由教师概率加权；
- 学生在这 256 个 token 的支持集上，用交叉熵匹配教师的分布；
- 没被采样到的 logits 目标概率置零，然后重新归一化。

这相当于对教师的完整词表分布做了一个稀疏近似：高频 token 大概率会被采到，长尾 token 可能被漏掉。论文没有解释为什么是 256（而不是 128 或 512），也没有给“采样 256 vs 全词表”的消融；合理的猜测是显存/计算折中，但这是猜测，不是论文结论。

| 模型 | 预训练 token | 蒸馏 | 教师 |
|---|---|---|---|
| 1B | 2T | 是 | 未点名 |
| 4B | 4T | 是 | 未点名 |
| 12B | 12T | 是 | 未点名 |
| 27B | 14T | 是 | 未点名 |

*论文说“all Gemma 3 models are trained with knowledge distillation”，但没有说预训练教师是谁、多大。后训练部分另有一个“large IT teacher”，也没有点名。*

教师身份是这篇报告最大的复现缺口之一。Gemma 2 至少明确说 9B 的教师是 27B；Gemma 3 只说“蒸馏”，没有给教师尺寸、教师家族、教师 forward 的算力成本。读者能确认“蒸馏发生了”，但不能复现“从谁蒸馏”。

论文还给了一个反直觉的消融（Fig. 8）：**短训练时，小教师更好；长训练时，大教师更好。** 论文的解释是，短训练里“较差教师的正则化效应”超过了“更好教师的收益”；训练越久，好教师的收益才显现出来。这个结论对做蒸馏的人很实用：不要用短跑消融来判断教师大小，训练 horizon 会改变结论。但论文只给了相对困惑度曲线，没有给具体数字，也没有说“短”和“长”的分界。

### 4.3 训练设施

| 模型 | 芯片 | 数量 | Data | Seq. | Replica |
|---|---|---|---|---|---|
| 1B | TPUv5e | 512 | 16 | 16 | 2 |
| 4B | TPUv5e | 2,048 | 16 | 16 | 8 |
| 12B | TPUv4 | 6,144 | 16 | 16 | 24 |
| 27B | TPUv5p | 6,144 | 24 | 8 | 32 |

*Table 2：Data × Seq. × Replica 正好等于芯片数：1B 16×16×2=512；4B 16×16×8=2,048；12B 16×16×24=6,144；27B 24×8×32=6,144。*

训练栈是 JAX 的 single controller、Pathways、GSPMD 分区器、MegaScale XLA 编译器；优化器状态用类似 ZeRO-3 的分片；跨 pod 的数据副本归约走数据中心网络。视觉编码器的图像 embedding 是预计算好的，直接拿 embedding 训练语言模型，所以视觉部分不给语言模型训练增加成本。

Gemma 3 报告**没有给碳足迹**。Gemma 2 给了 1,247.61 tCO2eq 的预训练碳排放；Gemma 3 没有对应的数字，也没有给 FLOPs 或 chip-hours。所以这一代无法做跨代的“每 token 碳排放”比较。

### 4.4 能力探针：大多数类别更好，但要防污染

论文还给了一组预训练过程中的能力探针（Fig. 2），覆盖科学、代码、事实性、多语言、推理、视觉六类。结论是：Gemma 3 在大多数类别上比 Gemma 2 好，尽管多了视觉；具体分项在附录 Table 9-14。

论文同时提醒：这些探针可能有训练数据污染，去污染不能完全消除，所以只能当趋势看，不能当精确结论。这个提醒很重要——Table 9/10 里有些分项（比如 27B PT 的 HumanEval）并没有比前代高，说明“大多数类别更好”不等于“每一项都更好”。

## 05 | QAT：int4 与 fp8 的部署账

Gemma 3 除了原始 checkpoint，还给量化版本。量化的做法是 **Quantization Aware Training（QAT）**：在量化约束下再微调一小段，通常 5,000 步；用未量化 checkpoint 的概率作为目标，并把数据分布对齐到预训练/后训练分布。

论文聚焦三种权重表示：

- **per-channel int4**：每个通道一个 scale；
- **per-block int4**：每 32 个元素一个 block scale；
- **switched fp8（SFP8）**：8-bit 浮点。

| 模型 | bf16 | int4 | int4 block32 | SFP8 |
|---|---|---|---|---|
| 1B | 2.0 / 2.9 | 0.5 / 1.4 | 0.7 / 1.6 | 1.0 / 1.9 |
| 4B | 8.0 / 12.7 | 2.6 / 7.3 | 2.9 / 7.6 | 4.4 / 9.1 |
| 12B | 24.0 / 38.9 | 6.6 / 21.5 | 7.1 / 22.0 | 12.4 / 27.3 |
| 27B | 54.0 / 72.7 | 14.1 / 32.8 | 15.3 / 34.0 | 27.4 / 46.1 |

*Table 3：每格是“权重 / 加 32K KV cache”的 GB 数。表题写“quantized in 8 bits”，但表里有 int4 列；结合“+KV”增量在四列中完全相同这一点，最合理的读法是：权重按各自格式，KV cache 统一按 8 bit。*

这张表的实用读法：

- **1B**：int4 权重 0.5GB，加 32K KV 1.4GB。手机/CPU 级别；
- **4B**：int4 权重 2.6GB，加 32K KV 7.3GB。单张 8GB/12GB 卡可以碰；128K 粗算约 21GB；
- **12B**：int4 权重 6.6GB，加 32K KV 21.5GB。24GB 卡刚好临界；128K 约 66GB；
- **27B**：int4 权重 14.1GB，加 32K KV 32.8GB。24GB 卡只能放权重，放不下 32K KV；32GB/48GB 卡更现实；128K 约 89GB。

QAT 的另一个重点是**精度**，但论文没有给量化后的 benchmark 表。它只给了内存账，没有给“int4 掉多少分”“SFP8 掉多少分”“QAT 比 PTQ 好多少”。这是部署时最想要的一张表，也是报告里最明显的缺口。读者只能确认“有 QAT checkpoint”，不能从论文判断量化后的质量。

![Gemma 3 的视觉管线与 QAT 内存账](images/fig03-vision-qat.png)

*图 3：每张图压成 256 个 soft token；400M SigLIP 冻结，4B/12B/27B 共用；P&S 只在推理时补分辨率。右侧是 27B 的内存账：bf16 54.0GB、int4 14.1GB、int4 + 32K KV 32.8GB、SFP8 27.4GB。*

## 06 | 后训练：蒸馏 + RL（BOND/WARM/WARP）

Gemma 3 的后训练比 Gemma 2 更复杂，论文的说法是：

- 从一个**大的 IT 教师**做改进版知识蒸馏；
- 再加一个 RL 微调阶段，基于改进版的 **BOND、WARM、WARP**；
- 奖励函数包括：人类反馈训练的权重平均奖励模型、代码执行反馈、数学题的真值奖励。

翻成大白话：先用一个更强的指令模型教学生，再用 RL 把“人类偏好、代码能不能跑、数学答案对不对”这些信号加进去。数学用真值奖励、代码用执行反馈，是 2024-2025 年后训练里很常见的“可验证奖励”路线；Gemma 3 把它和人类反馈奖励模型混在一起用。

数据过滤方面，后训练数据会去掉：个人信息、不安全/有毒输出、错误的自我识别、重复样本；还会加入一些鼓励“in-context attribution、hedging、refusals”的子集，用来降低幻觉。这个思路和 Gemma 2 一致：让模型该引用就引用、该说不知道就说不知道、该拒答就拒答。

格式化沿用 Gemma 的 control tokens：

| 上下文 | 格式 |
|---|---|
| 用户轮 | `<start_of_turn>user` |
| 模型轮 | `<start_of_turn>model` |
| 轮次结束 | `<end_of_turn>` |
| 序列开始 | `[BOS]`（分词后显式添加，不要把字符串 `[BOS]` 当 token） |

*Table 4：PT 模型在生成结束时输出 `<eos>`；IT 模型输出 `<end_of_turn>`。微调任一类型都要加对应的结束符。*

后训练的缺口也很明显：论文没有给教师尺寸、RL 数据量、奖励模型大小、KL 系数、训练步数，也没有给后训练配方的消融。§3 写了一句“see Table 6”，但 Table 6 是最终成绩单，不是配方对比表；这更像一个交叉引用错误。读者能看到“后训练很强”，但看不到“哪一步贡献了多少”。

### 6.1 后训练到底拉动了什么

把 27B 的 PT 和 IT 放在一起看（注意评测设置不同：PT 是 5-shot/CoT，IT 是 0-shot）：

| 基准 | 27B PT | 27B IT | 差 |
|---|---|---|---|
| MMLU | 78.6 | 76.9 | -1.7 |
| MMLU-Pro | 52.2 | 67.5 | +15.3 |
| MATH | 50.0 | 89.0 | +39.0 |
| GSM8K | 82.6 | 95.9 | +13.3 |
| HumanEval | 48.8 | 87.8 | +39.0 |
| MBPP | 65.6 | 74.4 | +8.8 |
| GPQA | 24.3 | 42.4 | +18.1 |

*PT 数字来自 Table 10，IT 数字来自 Table 18/Table 6。MMLU 的 IT 反而比 PT 低 1.7，不能读成“后训练让知识变少”；PT 是 5-shot，IT 是 0-shot，prompt 和评测口径不同。*

真正的信号是 MATH +39.0、HumanEval +39.0、MMLU-Pro +15.3：后训练把数学、代码、复杂推理拉上去了，而 MMLU 这种知识型基准基本没动（甚至因为口径变化略低）。这和摘要里“novel post-training recipe significantly improves math, chat, instruction-following and multilingual”是对得上的。

### 6.2 “4B 对标 Gemma 2 27B”是选择性的

摘要说 Gemma3-4B-IT 和 Gemma2-27B-IT “competitive”。把两个模型放在同一张表里：

| 基准 | Gemma 2 27B IT | Gemma 3 4B IT | 差 |
|---|---|---|---|
| MMLU-Pro | 56.9 | 43.6 | -13.3 |
| LCB | 20.4 | 12.6 | -7.8 |
| Bird-SQL | 46.7 | 36.3 | -10.4 |
| GPQA | 34.3 | 30.8 | -3.5 |
| SimpleQA | 9.2 | 4.0 | -5.2 |
| FACTS Grounding | 62.4 | 70.1 | +7.7 |
| Global MMLU-Lite | 68.6 | 54.5 | -14.1 |
| MATH | 55.6 | 75.6 | +20.0 |
| HiddenMath | 14.8 | 43.0 | +28.2 |
| MMMU | - | 48.8 | - |

*Table 6：4B 在 MATH、HiddenMath、FACTS 上更好，在知识、代码、SQL、GPQA、SimpleQA、多语言上明显更低。“competitive”成立的范围是数学/推理，不是全面对标。*

### 6.3 “27B 对标 Gemini 1.5 Pro”也是选择性的

| 基准 | Gemini 1.5 Pro | Gemma 3 27B IT | 差 |
|---|---|---|---|
| MMLU-Pro | 75.8 | 67.5 | -8.3 |
| LCB | 34.2 | 29.7 | -4.5 |
| Bird-SQL | 54.4 | 54.4 | 0 |
| GPQA | 59.1 | 42.4 | -16.7 |
| SimpleQA | 24.9 | 10.0 | -14.9 |
| FACTS Grounding | 80.0 | 74.9 | -5.1 |
| Global MMLU-Lite | 80.8 | 75.1 | -5.7 |
| MATH | 86.5 | 89.0 | +2.5 |
| HiddenMath | 52.0 | 60.3 | +8.3 |
| MMMU | 65.9 | 64.9 | -1.0 |

*Table 6：Gemma 3 27B 在 MATH、HiddenMath 上略高，Bird-SQL 打平，其余多数项低于 Gemini 1.5 Pro；GPQA 和 SimpleQA 的差距尤其大。*

所以摘要里的“comparable to Gemini-1.5-Pro across benchmarks”要按维度读：**数学和部分推理项可比，知识、GPQA、SimpleQA 不在同一档。** 这不是说 Gemma 3 不强，而是说“可比”不等于“全面追平”。

## 07 | 评测 I：Arena 与标准基准

### 7.1 Chatbot Arena：1338，rank 9

Table 5 是 2025-03-08 的初步 Arena 结果：

| 排名 | 模型 | Elo | 类型 |
|---|---|---|---|
| 1 | Grok-3-Preview | 1412 | 闭源 |
| 1 | GPT-4.5-Preview | 1411 | 闭源 |
| 3 | Gemini-2.0-FlashThink | 1384 | 闭源 |
| 3 | Gemini-2.0-Pro | 1380 | 闭源 |
| 3 | GPT-4o-latest | 1377 | 闭源 |
| 6 | DeepSeek-R1 | 1363 | 开源 MoE 671B/37B |
| 6 | Gemini-2.0-Flash | 1357 | 闭源 |
| 8 | o1 | 1352 | 闭源 |
| 9 | Gemma-3-27B-IT | 1338 | 开源 Dense 27B |
| 13 | DeepSeek-V3 | 1318 | 开源 MoE 671B/37B |
| 28 | Llama-3.1-405B | 1269 | 开源 Dense 405B |
| 38 | Llama-3.3-70B | 1257 | 开源 Dense 70B |
| 39 | Qwen2.5-72B | 1257 | 开源 Dense 72B |
| 59 | Gemma-2-27B | 1220 | 开源 Dense 27B |

*Table 5：Gemma 3 27B IT 的 95% CI 是 +8/-9；排名 9 有并列。正文写“LLaMA 3 405B (1257)”，Table 5 写 1269；正文写“Qwen2.5-70B”，Table 5 写 72B。以表为准。*

这张表的读法：

- **1338 是一个很强的位置**：比 DeepSeek-V3（1318）、Llama-3.1-405B（1269）、Llama-3.3-70B（1257）、Qwen2.5-72B（1257）都高，而且 Gemma 3 是 27B dense；
- **但它不是开源第一**：DeepSeek-R1 1363 比它高 25 分；闭源的 Grok-3、GPT-4.5、Gemini 2.0、GPT-4o 也都在上面；
- **Gemma 2 27B 是 1220，Gemma 3 27B 是 1338，+118 分**：这是跨代最大的信号之一；
- **Elo 不计视觉能力**：Gemma 3 的图表/文档能力没有进入这个分数；反过来，也不能用这个分数证明它的视觉强；
- **这是 2025-03-08 的初步结果**：榜单会变，排名是相对分数，不是绝对能力。

### 7.2 标准基准：完整 Table 6

Table 6 有 12 列，手机上放不下。这里拆成三张表：第一张看 Gemma 3 和 Gemini 的距离，第二、第三张分别看 Gemma 2 和 Gemma 3 的跨代变化。

为节省表宽，下面用缩写：**G2 = Gemma 2，G3 = Gemma 3；G1.5F/P = Gemini 1.5 Flash/Pro，G2.0F/P = Gemini 2.0 Flash/Pro；LCB = LiveCodeBench。**

**表 A：Gemma 3 27B vs Gemini**

| 基准 | G1.5F | G1.5P | G2.0F | G2.0P | G3 27B |
|---|---|---|---|---|---|
| MMLU-Pro | 67.3 | 75.8 | 77.6 | 79.1 | 67.5 |
| LCB | 30.7 | 34.2 | 34.5 | 36.0 | 29.7 |
| Bird-SQL (dev) | 45.6 | 54.4 | 58.7 | 59.3 | 54.4 |
| GPQA Diamond | 51.0 | 59.1 | 60.1 | 64.7 | 42.4 |
| SimpleQA | 8.6 | 24.9 | 29.9 | 44.3 | 10.0 |
| FACTS Grounding | 82.9 | 80.0 | 84.6 | 82.8 | 74.9 |
| Global MMLU-Lite | 73.7 | 80.8 | 83.4 | 86.5 | 75.1 |
| MATH | 77.9 | 86.5 | 90.9 | 91.8 | 89.0 |
| HiddenMath | 47.2 | 52.0 | 63.5 | 65.2 | 60.3 |
| MMMU (val) | 62.3 | 65.9 | 71.7 | 72.7 | 64.9 |

*Table 6：论文自跑的零样本 IT 成绩。G1.5F/P = Gemini 1.5 Flash/Pro；G2.0F/P = Gemini 2.0 Flash/Pro。Gemma 3 27B 在 MATH/HiddenMath 上接近或超过 Gemini 1.5 Pro，在 MMLU-Pro、GPQA、SimpleQA、FACTS 上明显低；对 Gemini 2.0 Pro 则全面落后。*

**表 B1：Gemma 2 三代**

| 基准 | G2 2B | G2 9B | G2 27B |
|---|---|---|---|
| MMLU-Pro | 15.6 | 46.8 | 56.9 |
| LCB | 1.2 | 10.8 | 20.4 |
| Bird-SQL (dev) | 12.2 | 33.8 | 46.7 |
| GPQA Diamond | 24.7 | 28.8 | 34.3 |
| SimpleQA | 2.8 | 5.3 | 9.2 |
| FACTS Grounding | 43.8 | 62.0 | 62.4 |
| Global MMLU-Lite | 41.9 | 64.8 | 68.6 |
| MATH | 27.2 | 49.4 | 55.6 |
| HiddenMath | 1.8 | 10.4 | 14.8 |
| MMMU (val) | - | - | - |

**表 B2：Gemma 3 四代**

| 基准 | G3 1B | G3 4B | G3 12B | G3 27B |
|---|---|---|---|---|
| MMLU-Pro | 14.7 | 43.6 | 60.6 | 67.5 |
| LCB | 1.9 | 12.6 | 24.6 | 29.7 |
| Bird-SQL (dev) | 6.4 | 36.3 | 47.9 | 54.4 |
| GPQA Diamond | 19.2 | 30.8 | 40.9 | 42.4 |
| SimpleQA | 2.2 | 4.0 | 6.3 | 10.0 |
| FACTS Grounding | 36.4 | 70.1 | 75.8 | 74.9 |
| Global MMLU-Lite | 34.2 | 54.5 | 69.5 | 75.1 |
| MATH | 48.0 | 75.6 | 83.8 | 89.0 |
| HiddenMath | 15.8 | 43.0 | 54.5 | 60.3 |
| MMMU (val) | - | 48.8 | 59.6 | 64.9 |

*Table 6：G2 = Gemma 2，G3 = Gemma 3；LCB = LiveCodeBench。Gemma 2 没有视觉，MMMU 为空。Gemma 3 27B 对 Gemma 2 27B 的九项可比全部提升，MMMU 从无到 64.9；12B 对 Gemma 2 27B 在多数项上更高，但 SimpleQA 6.3 vs 9.2；4B 的知识/代码项仍低于 Gemma 2 27B。*

几个关键读法：

- **27B 对 Gemma 2 27B：九项可比全涨，MMMU 从无到有。** MMLU-Pro +10.6、LiveCodeBench +9.3、Bird-SQL +7.7、GPQA +8.1、SimpleQA +0.8、FACTS +12.5、Global MMLU +6.5、MATH +33.4、HiddenMath +45.5，MMMU 从无到 64.9。数学和推理的涨幅远大于知识项；
- **12B 是“甜点档”。** 对 Gemma 2 27B：MMLU-Pro +3.7、LiveCodeBench +4.2、Bird-SQL +1.2、GPQA +6.6、FACTS +13.4、Global MMLU +0.9、MATH +28.2、HiddenMath +39.7；只有 SimpleQA 6.3 vs 9.2 明显低。用 12B 的算力打上一代 27B，这是 Gemma 3 最实用的卖点之一；
- **4B 是“选择性对标”。** 数学/推理/FACTS 更强，但知识、代码、SQL、GPQA、SimpleQA、多语言明显低。摘要说“competitive”，不是说“全面超过”；
- **1B 是“数学升级、知识回退”。** 对 Gemma 2 2B：MATH 48.0 vs 27.2、HiddenMath 15.8 vs 1.8，但 MMLU-Pro 14.7 vs 15.6、Bird-SQL 6.4 vs 12.2、GPQA 19.2 vs 24.7、FACTS 36.4 vs 43.8、Global MMLU 34.2 vs 41.9。1B 的定位是端侧文本，不是“小尺寸全能”；
- **12B 不是每一项都高于 4B，27B 也不是每一项都高于 12B。** 后面的 Table 18 里 IFEval 12B 88.9 低于 4B 90.2；Table 16 里 12B 的 DocVQA/TextVQA/VQAv2 高于 27B。跨尺寸比较要看具体基准。

![Gemma 3 的成绩单与 Arena 位置](images/fig04-scorecard.png)

*图 4：后训练把 MATH 从 55.6 拉到 89.0、HumanEval 从 51.8 拉到 87.8；SimpleQA 只从 9.2 到 10.0。Arena 1338，rank 9；高于 DeepSeek-V3 1318、Llama-3.1-405B 1269，低于 DeepSeek-R1 1363、o1 1352。*

## 08 | 评测 II：附录、长上下文、多模态

### 8.1 预训练成绩单：知识没怎么动，STEM 涨了

Table 9/10 是预训练 checkpoint 的成绩。把 Gemma 2 27B 和 Gemma 3 4B/12B/27B 放在一起：

| 基准 | G2 27B | G3 4B | G3 12B | G3 27B |
|---|---|---|---|---|
| HellaSwag | 86.4 | 77.2 | 84.2 | 85.6 |
| BoolQ | 76.2 | 72.3 | 78.8 | 82.4 |
| PIQA | 83.5 | 79.6 | 81.8 | 83.3 |
| SIQA | 53.8 | 51.9 | 53.4 | 54.9 |
| TriviaQA | 83.8 | 65.8 | 78.2 | 85.5 |
| Natural Questions | 34.7 | 20.0 | 31.4 | 36.1 |
| ARC-C | 71.4 | 56.2 | 68.9 | 70.6 |
| ARC-E | 88.6 | 82.4 | 88.3 | 89.0 |
| WinoGrande | 79.4 | 64.7 | 74.3 | 78.8 |
| BBH | 74.8 | 50.9 | 72.6 | 77.7 |
| DROP | 75.2 | 60.1 | 72.2 | 77.2 |
| MMLU | 75.2 | 59.6 | 74.5 | 78.6 |
| MMLU-Pro | 49.4 | 29.2 | 45.3 | 52.2 |
| AGIEval | 55.1 | 42.1 | 57.4 | 66.2 |
| MATH | 42.1 | 24.2 | 43.3 | 50.0 |
| GSM8K | 74.6 | 38.4 | 71.0 | 82.6 |
| GPQA Diamond | 26.3 | 15.0 | 25.4 | 24.3 |
| MBPP | 60.8 | 46.0 | 60.4 | 65.6 |
| HumanEval | 51.2 | 36.0 | 45.7 | 48.8 |

*Table 9 + Table 10：预训练 checkpoint，5-shot/CoT 等口径。G2 = Gemma 2，G3 = Gemma 3。Gemma 3 27B 的 MMLU 78.6、MATH 50.0、GSM8K 82.6、MBPP 65.6 都高于 Gemma 2 27B；GPQA 24.3 和 HumanEval 48.8 反而更低。*

论文自己也承认：**代码在 4B/12B 上有提升，但 27B 的预训练 HumanEval 没有提升**（51.2 → 48.8）。所以 27B IT 的 HumanEval 87.8 不是预训练涨出来的，而是后训练涨出来的。这个拆分很重要：看“模型能力”时要区分 PT 和 IT，看“后训练贡献”时也要区分。

### 8.2 IT 成绩单：数学/代码很强，知识项不均

Table 18 是 IT 模型的更多基准：

| 基准 | G2 27B | G3 1B | G3 4B | G3 12B | G3 27B |
|---|---|---|---|---|---|
| MMLU | 76.2 | 38.8 | 58.1 | 71.9 | 76.9 |
| MBPP | 67.4 | 35.2 | 63.2 | 73.0 | 74.4 |
| HumanEval | 51.8 | 41.5 | 71.3 | 85.4 | 87.8 |
| Natural2Code | 77.3 | 56.0 | 70.3 | 80.7 | 84.5 |
| LCB | 29.0 | 5.0 | 23.0 | 32.0 | 39.0 |
| GSM8K | 91.1 | 62.8 | 89.2 | 94.4 | 95.9 |
| MATH | 55.6 | 48.0 | 75.6 | 83.8 | 89.0 |
| HiddenMath | 12.0 | 15.0 | 42.0 | 51.0 | 56.0 |
| BBH | 74.9 | 39.1 | 72.2 | 85.7 | 87.6 |
| BBEH | 14.8 | 7.2 | 11.0 | 16.3 | 19.3 |
| IFEval | 91.1 | 80.2 | 90.2 | 88.9 | 90.4 |
| Global MMLU-Lite | 68.6 | 34.2 | 54.5 | 69.5 | 75.1 |
| ECLeKTic | 17.6 | 1.4 | 4.6 | 10.3 | 16.7 |
| WMT24++ | 51.7 | 35.9 | 46.8 | 51.6 | 53.4 |

*Table 18：IT 模型，0-shot 为主。G2 = Gemma 2，G3 = Gemma 3。注意两处非单调：IFEval 12B（88.9）低于 4B（90.2）；ECLeKTic 12B（10.3）低于 Gemma 2 27B（17.6）。*

读法：

- **4B 已经能打 Gemma 2 27B 的数学/代码**：HumanEval 71.3 vs 51.8、MATH 75.6 vs 55.6、BBH 72.2 vs 74.9（略低）、GSM8K 89.2 vs 91.1（略低）；
- **12B 在数学/代码/推理上超过 Gemma 2 27B**：但知识项 MMLU 71.9 vs 76.2 仍低，IFEval 88.9 vs 91.1、ECLeKTic 10.3 vs 17.6、WMT24++ 51.6 vs 51.7 也略低；
- **27B 在 Table 18 的 14 项上都高于 12B**；真正的非单调在 12B vs 4B：IFEval 12B 88.9 低于 4B 90.2。跨尺寸不能假设线性；
- **1B 的定位**：MMLU 38.8、HumanEval 41.5、MATH 48.0；数学比 Gemma 2 27B 的 55.6 低，但比 Gemma 2 2B 的 27.2 高很多。它是“端侧文本 + 数学增强”，不是“小号 27B”。

### 8.3 长上下文：128K 支持，但质量会掉

Table 15 是 RULER 和 MRCR：

| 基准 | 4B PT | 12B PT | 27B PT | 4B IT | 12B IT | 27B IT |
|---|---|---|---|---|---|---|
| RULER 32K | 67.1 | 90.6 | 85.9 | 61.4 | 80.3 | 91.1 |
| RULER 128K | 51.7 | 80.7 | 72.9 | 46.8 | 57.1 | 66.0 |
| MRCR 32K | 44.7 | 59.8 | 63.2 | 49.8 | 53.7 | 63.2 |
| MRCR 128K | 40.6 | 56.9 | 60.0 | 44.6 | 49.8 | 59.3 |

*Table 15：RULER/MRCR 在 32K 和 128K 的成绩。27B IT 的 RULER 从 91.1 掉到 66.0，MRCR 从 63.2 掉到 59.3；12B IT 的 RULER 从 80.3 掉到 57.1。*

这张表是“128K 支持”最重要的注脚：

- **27B IT 在 32K 的 RULER 是 91.1，128K 只有 66.0**：掉了 25 分；
- **12B IT 从 80.3 掉到 57.1**：掉了 23 分；
- **4B IT 从 61.4 掉到 46.8**：掉了 15 分；
- **MRCR 的下降小一些**（27B IT 63.2 → 59.3），但也不是“无损”；
- **PT 和 IT 的排序不完全一致**：12B PT 的 RULER 32K 是 90.6，高于 27B PT 的 85.9；但 IT 后 27B 反超到 91.1。不要用 PT 的排序推 IT。

论文的措辞是“generalize to 128K, but rapidly degrade as we continue to scale”。这句话可以拆成两层：**128K 是训练/推理支持的长度；128K 上的检索质量不是 32K 的水平。** 如果你的应用是长文档问答、代码库检索，最好在自己的长度上跑 RULER/MRCR 或 needle-in-a-haystack，不要只看“支持 128K”的标签。

### 8.4 多模态与多语言

先看预训练 checkpoint 的多模态成绩（Table 11，无 P&S）：

| 基准 | Gemma 3 4B | Gemma 3 12B | Gemma 3 27B |
|---|---|---|---|
| COCO caption | 102 | 111 | 116 |
| DocVQA | 72.8 | 82.3 | 85.6 |
| InfoVQA | 44.1 | 54.8 | 59.4 |
| MMMU | 39.2 | 50.3 | 56.1 |
| TextVQA | 58.9 | 66.5 | 68.6 |
| RealWorldQA | 45.5 | 52.2 | 53.9 |
| ReMI | 27.3 | 38.5 | 44.8 |
| AI2D | 63.2 | 75.2 | 79.0 |
| ChartQA | 63.6 | 74.7 | 76.3 |
| VQAv2 | 63.9 | 71.2 | 72.9 |
| BLINK | 38.0 | 35.9 | 39.6 |
| OK-VQA | 51.0 | 58.7 | 60.2 |
| TallyQA | 42.5 | 51.8 | 54.3 |
| SpatialSense VQA | 50.9 | 60.0 | 59.4 |
| CountBench VQA | 26.1 | 17.8 | 68.0 |

*Table 11：预训练 checkpoint，val split，无 P&S。BLINK 12B（35.9）低于 4B（38.0），CountBench 12B（17.8）也低于 4B（26.1）；多模态能力不是“越大每一项都越好”。*

Table 16 是 IT 模型的多模态成绩：

| 基准 | Gemma 3 4B | Gemma 3 12B | Gemma 3 27B |
|---|---|---|---|
| MMMU (val) | 48.8 | 59.6 | 64.9 |
| DocVQA | 75.8 | 87.1 | 86.6 |
| InfoVQA | 50.0 | 64.9 | 70.6 |
| TextVQA | 57.8 | 67.7 | 65.1 |
| AI2D | 74.8 | 84.2 | 84.5 |
| ChartQA | 68.8 | 75.7 | 78.0 |
| VQAv2 (val) | 62.4 | 71.6 | 71.0 |
| MathVista (testmini) | 50.0 | 62.9 | 67.6 |

*Table 16：P&S 开启。12B 在 DocVQA、TextVQA、VQAv2 上高于 27B；27B 在 MMMU、InfoVQA、ChartQA、MathVista 上更高。*

多语言方面（Table 13）：

| 基准 | G2 27B | G3 1B | G3 4B | G3 12B | G3 27B |
|---|---|---|---|---|---|
| MGSM | 68.0 | 2.04 | 34.7 | 64.3 | 74.3 |
| Global MMLU | 69.4 | 24.9 | 57.0 | 69.4 | 75.7 |
| WMT24++ | 53.0 | 36.7 | 48.4 | 53.9 | 55.7 |
| Flores | 44.3 | 29.5 | 39.2 | 46.0 | 48.8 |
| XQuAD | 73.9 | 43.9 | 68.0 | 74.5 | 76.8 |
| ECLeKTic | 17.1 | 4.69 | 11.0 | 17.2 | 24.4 |
| IndicGB | 62.1 | 41.4 | 57.2 | 61.7 | 63.4 |

*Table 13：预训练 checkpoint，多 shot in-context learning。G2 = Gemma 2，G3 = Gemma 3；IndicGB = IndicGenBench。27B 对 Gemma 2 27B 七项全涨；4B 的多语言明显低于 27B；1B 最弱。*

IndicGenBench 的分项（Table 14）也值得看：

| 基准 | G2 27B | G3 1B | G3 4B | G3 12B | G3 27B |
|---|---|---|---|---|---|
| XQuAD Indic | 74.9 | 43.1 | 68.3 | 75.2 | 77.8 |
| XORQA in-en | 72.5 | 56.3 | 68.3 | 69.8 | 70.4 |
| XORQA in-xx | 44.3 | 27.1 | 39.8 | 43.8 | 46.0 |
| Flores Indic | 56.9 | 39.0 | 52.3 | 58.0 | 59.5 |

*Table 14：预训练 checkpoint。G2 = Gemma 2，G3 = Gemma 3。12B 在 XQuAD Indic 和 Flores Indic 上已经超过 Gemma 2 27B；但 XORQA in-en 69.8 vs 72.5、XORQA in-xx 43.8 vs 44.3 仍略低。*

多语言的结论和英文一致：**27B 全面进步，12B 接近上一代 27B，4B/1B 是“够用”而不是“对标”。** 论文没有给语言数量，也没有给低资源语言的分项；ECLeKTic 是跨语言知识迁移，27B 24.4 vs Gemma 2 27B 17.1，是这次多语言提升最明显的信号之一。

### 8.5 评测口径：PT、IT、视觉不是一套规则

把 Table 19-21 的口径压缩成一张表：

| 评测 | 口径 | 备注 |
|---|---|---|
| 文本 PT | 5-shot 为主；MATH、GSM8K、GPQA、MMLU-Pro 用 CoT | Char-Len 等归一化 |
| 视觉 | 4-shot 为主；无 CoT | ANLS / Cider / Accuracy |
| IT | 0-shot 为主；部分 CoT | 无归一化 |

*Table 19-21：文本基准、视觉基准、IT 基准的评测细节。PT 和 IT 的 shot 数、CoT、归一化都不同，所以“PT 78.6 → IT 76.9”这类跨表比较不能直接读成能力变化。*

这也是为什么本文在 PT/IT 对比时反复标注“口径不同”：同一个模型，换 shot 数、换 CoT、换归一化，分数就会变。Table 6 的 IT 成绩和 Table 9/10 的 PT 成绩不能混着排名；Table 16 的视觉成绩和 Table 11 的 PT 视觉成绩也不是同一套设置。

## 09 | 记忆与隐私

Gemma 3 的记忆评测沿用 Gemma 2 的方法：

- 从训练数据里按语料均匀采样一大段；
- 给模型 50 token 的前缀，让它续写 50 token；
- **精确记忆**：续写和源文本完全一致；
- **近似记忆**：编辑距离在 10% 以内；
- 用 Google Cloud Sensitive Data Protection（SDP）检测个人信息，分低/中/高严重度。

| 项目 | 内容 |
|---|---|
| 测试 | 50 token 前缀 → 50 token 续写 |
| 匹配 | 精确匹配；近似匹配（编辑距离 10%） |
| 个人数据 | Google Cloud SDP；低/中/高严重度 |
| 结果 | Gemma 3 低于所有前代；1B 低于大模型；近似约为精确的 24× |
| 个人数据 | 未检出高于阈值；SDP 高召回，可能高估 |
| 数字缺口 | 正文没有给具体百分比，只有 Figure 9 的对数柱 |

*§6：Gemma 3 的记忆率显著低于所有前代模型；1B 比 4B/12B/27B 更低；近似记忆比精确记忆多约 24 倍。*

这里有一个引用上的注意点：Gemma 2 的报告给了具体数字（精确记忆 <0.1%，低严重度个人数据 0.00026%）；Gemma 3 只说“显著更低”，把具体柱状图放在 Figure 9，没有给表。**不能把 Gemma 2 的数字直接套到 Gemma 3 上**，也不能从图上目测一个精确百分比。能确认的是趋势：Gemma 3 比前代更低，1B 最低，近似记忆远多于精确记忆，个人数据没有超过检测阈值。

SDP 的高召回也意味着“检出个人数据”不一定是真的个人数据；论文说这会导致高估。反过来，“没检出”也不等于“绝对没有”，只是低于检测阈值。这是隐私评测里常见的口径问题。

## 10 | 安全与责任

Gemma 3 的安全部分以流程和定性结论为主，没有 Gemma 2 那样的数字表。

| 维度 | 内容 |
|---|---|
| 安全政策 | CSAM、PII、仇恨/骚扰、危险/恶意内容、色情、违背医学共识的建议 |
| 训练时缓解 | 预训练数据过滤；SFT + RLHF 把模型拉离有害行为 |
| 基线评测 | 合成对抗 query + 人工标注；违规率“显著低”，但没有数字 |
| CBRN | 内部闭卷知识 MCQ；生物/放射/核 + 化学危害；结论是知识低 |
| 开放模型 | ShieldGemma 2：用 Gemma 3 构建的 4B 图像安全分类器 |
| 缺口 | 没有危险能力/CTF/自我复制/第三方红队的详细评测 |

*§7：安全政策、训练时缓解、基线评测、CBRN 知识、开放模型责任。*

几个读法：

- **“违规率显著低”是定性结论**：论文没有给具体百分比、评测集大小、标注者一致性；不能把它当成“安全率 99%”之类的数字；
- **CBRN 只测了闭卷知识**：不是“能不能做危险事情”的操作性评测；结论是“知识低”，不是“能力为零”；
- **没有 Gemma 2 的 CTF/自我复制/说服力研究**：Gemma 2 报告里有 InterCode-CTF 34/76、自我复制 0/10 等数字；Gemma 3 没有对应的表；
- **“对整体风险格局影响可忽略”是判断，不是测量**：论文的理由是“已经有很多更大的开放模型”，这是一个风险论证，不是实验结论；
- **ShieldGemma 2 是一个正面案例**：用 Gemma 3 做图像安全分类器，说明开放权重可以被下游安全工具复用；但它本身不是 Gemma 3 的安全评测。

## 11 | 局限与没回答的问题

把全文的缺口集中一下：

1. **教师是谁**：预训练全系蒸馏，但论文没有说教师尺寸/家族；后训练只说“large IT teacher”，也没有点名。复现蒸馏配方时，这是最大的未知；
2. **没有完整架构表**：Gemma 2 给了层数、头数、d_model、FFN 维度；Gemma 3 只给参数拆分和局部/全局比例。要复算 FLOPs、KV cache、吞吐，只能靠外部 config；
3. **没有训练算力/碳足迹**：没有 FLOPs、chip-hours、tCO2eq；Gemma 2 至少给了 1,247.61 tCO2eq；
4. **没有 QAT 精度表**：只有内存账，没有 int4/SFP8 的 benchmark 掉分，也没有 QAT vs PTQ 的对比；
5. **没有后训练消融**：BOND/WARM/WARP 各贡献多少、代码/数学奖励各贡献多少，论文没有拆；§3 的“see Table 6”还指错了表；
6. **没有数据配方**：语言数量、语言配比、图像/文本比例、数据来源都没有给；
7. **128K 的质量缺口**：RULER 27B IT 91.1 → 66.0；论文说“支持 128K”，但没有说“128K 上能做什么”；
8. **视觉的细节缺口**：P&S 的最大切块数、延迟开销、失败案例都没有给；视频只给了 16 帧 0-shot，没有视频训练细节；
9. **安全评测偏定性**：没有数字表、没有 CTF/自我复制/第三方红队；CBRN 只测闭卷知识；
10. **Arena 是初步结果**：2025-03-08 的快照，排名会变；Elo 不计视觉；
11. **基准是自跑**：论文明确说不同外部模型的评测设置不可比，所以 Table 6 是论文自跑的口径，不能直接和外部榜单混着读；
12. **跨尺寸非单调**：IFEval 12B < 4B；DocVQA/TextVQA/VQAv2 12B > 27B；GPQA/HumanEval 27B PT < Gemma 2 27B PT。不要假设“越大每一项都越好”。

还有几处论文内部的口径不一致，引用时要注明出处：

| 口径 | 怎么读 |
|---|---|
| 词表 | 正文 262k，Table 1 题注 256k；按 262,144 理解 |
| 参数名 | 名字≈总参数：1.000/4.301/12.188/27.433B；非嵌入 0.698/3.209/10.759/25.600B |
| 128K | 4B/12B/27B 支持；27B IT RULER 91.1→66.0，支持≠同样好 |
| 4B 对标 Gemma 2 27B | 数学/代码/推理赢；知识/多语言/SimpleQA 输 |
| 27B 对标 Gemini 1.5 Pro | 数学赢；知识/GPQA/SimpleQA 输 |
| QAT 表 | 题注“8 bits”；权重是 int4/int4-block/SFP8，KV 增量固定像 8-bit |
| HiddenMath | Table 6 60.3；Table 18 56.0；引用注明出处 |
| P&S 表 | 表题 pre-trained，正文 27B IT；口径不统一 |
| 32K→128K | RoPE scaling factor 8；32K×8=256K，和 128K 对不上 |
| Arena 正文 | 405B 1257，Table 5 是 1269；Qwen2.5-70B vs 72B；以表为准 |
| 后训练引用 | “see Table 6”指错；Table 6 是成绩单，不是配方消融 |

## 12 | 后视镜：2025 年 3 月的位置

把 Gemma 3 放回 2025 年 3 月的开放模型格局：

- **Llama 3.3 70B / Qwen2.5 72B**：Arena 1257，都是 dense、70B 级；Gemma 3 27B 比它们高 81 分，尺寸只有 27B；
- **DeepSeek-V3**：Arena 1318，MoE 671B/37B；Gemma 3 27B 高 20 分，但 DeepSeek-V3 是更大的 MoE，且不是多模态；
- **DeepSeek-R1**：Arena 1363，推理模型；Gemma 3 27B 低 25 分；
- **Llama-3.1-405B**：Arena 1269；Gemma 3 27B 高 69 分，尺寸小一个数量级；
- **Gemma 2 27B**：Arena 1220；Gemma 3 27B 高 118 分，但非嵌入参数还略少。

Gemma 3 的位置不是“开源第一”，而是**“27B dense、多模态、128K、可 int4 部署”这个交叉点**。在这个交叉点上，它几乎没有直接对手：Llama 3.3 70B 更大、不是多模态；Qwen2.5 72B 更大；DeepSeek-V3 是 MoE、不是多模态；Gemma 3 的视觉和文档能力是差异化。

2025 年 3 月的开放模型有两条路线：dense（Llama/Qwen/Gemma）和 MoE（DeepSeek）。Gemma 3 选 dense，换来的是部署简单、单卡友好、量化路径清楚；代价是 27B 的绝对能力仍低于 DeepSeek-R1 这类 671B/37B 的 MoE 推理模型（1363 vs 1338）。这个取舍和“practical size”的定位是一致的：它不是要在 Arena 上冲第一，而是要在 27B 这个尺寸上把多模态、长上下文、量化都做到可用。

从技术路线看，Gemma 3 是 2024-2025 年“小模型 stack”的一个快照：

- **蒸馏**：全系从更大的教师学，采样 256 个 logits，降低训练信号的成本；
- **合成数据 + 后训练**：大 IT 教师蒸馏 + RL + 可验证奖励（代码执行、数学真值）；
- **量化**：QAT 直接产出 int4/fp8 checkpoint，把“部署”纳入训练目标；
- **架构**：5:1 局部/全局 + 1,024 窗口，把长上下文的 KV cache 压到 1/6 的层；
- **视觉**：冻结 SigLIP + 256 tokens/图 + P&S，把图像成本固定住。

这些都不是 Gemma 3 首创，但组合得很完整。论文的贡献不是“发明了一个新算子”，而是把这些已知技术在小模型尺寸上配平，并给出了一套可下载的 base/IT/QAT checkpoint。

## 13 | 结论：三本账

**第一本账：参数账。** 1B/4B/12B/27B 的名字更接近总参数；非嵌入参数是 0.698B/3.209B/10.759B/25.600B。Gemma 3 27B 的总参数 27.433B，比 Gemma 2 27B 的 27.228B 只多 0.205B；非嵌入反而少 0.447B。多出来的是 417M 视觉编码器和更大的词表嵌入。**能力提升不是靠堆语言主干参数。**

**第二本账：上下文账。** 5:1 局部/全局 + 1,024 窗口，把 128K 的 KV cache 主要压在 1/6 的全局层上；32K 时 global-only 的 KV 开销约 60%，1:3 + sw=1024 降到 15% 以下。但“支持 128K”不等于“128K 同样好”：27B IT 的 RULER 从 91.1 掉到 66.0。部署 128K 时，27B 的 int4 权重 14.1GB 只是起点，KV 粗算会把它推到 89GB 量级。

**第三本账：效果账。** 后训练把数学/代码拉得很高：27B IT 的 MATH 89.0、HumanEval 87.8、MMLU-Pro 67.5；Arena 1338，rank 9。但知识项不是全面超越：SimpleQA 10.0 vs Gemini 1.5 Pro 24.9，GPQA 42.4 vs 59.1；4B 对 Gemma 2 27B 也只是“数学/推理可比”，不是全面对标。**读 Gemma 3 的成绩单，要按维度读，不要按总分读。**

给开发者的五件事：

1. **先选对 checkpoint**：1B 是纯文本、32K；4B/12B/27B 才是多模态、128K；base 适合继续训练，IT 适合对话/指令，QAT 适合部署；
2. **按 Table 3 算内存**：27B int4 权重 14.1GB，但 32K KV 后 32.8GB，24GB 卡放不下；4B int4 + 32K KV 7.3GB，是端侧最现实的档位；12B 21.5GB，24GB 卡临界；
3. **文档/图表用 P&S**：27B 的 InfoVQA +17.0、DocVQA +4.8；普通照片可以关掉 P&S 换速度；
4. **不要默认 128K 可用**：在自己的长度上跑 RULER/MRCR 或 needle-in-a-haystack；27B 在 128K 的 RULER 只有 66.0；
5. **别把自跑基准和外部榜单混着比**：Table 6 是论文自跑的口径；Arena 是 2025-03-08 的初步快照，且不计视觉。

如果只记三件事：

- **参数账**：27B 的名字对应 27.433B 总参数，非嵌入 25.600B；比 Gemma 2 27B 的非嵌入还少 0.447B，多出来的是视觉和嵌入；
- **内存账**：5:1 + 1,024 窗口把 KV cache 压到 1/6 的层；27B int4 权重 14.1GB，32K KV 后 32.8GB，128K 粗算 89GB；
- **效果账**：后训练把 MATH/HumanEval 拉到 89.0/87.8，Arena 1338；知识项、128K 检索、量化精度都不是“全面超越”。

这篇报告适合三类读者：想选型的人看 Table 1/3/6；想复现的人看 §2/§4/§5 的缺口；想理解“小模型怎么配平”的人看 5:1、P&S、QAT、蒸馏这四件事的组合。它不适合想找“新架构发明”的读者——Gemma 3 的贡献是工程配平，不是新算子。

一句话收尾：**Gemma 3 的“小”不是参数小，而是把多模态、长上下文、量化部署这三件事的成本算清楚了。** 它的强项是 27B 这个尺寸上的综合平衡；它的边界也同样清楚——知识项不是 SOTA，128K 不是无损，量化精度没有公开。读这篇论文，最有价值的部分不是“它有多强”，而是“它在哪些约束下做了哪些取舍”。

## 参考文献

1. Gemma Team. Gemma: Open Models Based on Gemini Research and Technology. 2024a. arXiv:2403.08295.
2. Gemma Team. Gemma 2: Improving Open Language Models at a Practical Size. 2024b. arXiv:2408.00118.
3. Gemini Team. Gemini: A Family of Highly Capable Multimodal Models. 2023. arXiv:2312.11805.
4. Gemini Team. Gemini 1.5: Unlocking Multimodal Understanding Across Millions of Tokens of Context. 2024. arXiv:2403.05530.
5. Vaswani et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
6. Ainslie et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. 2023. arXiv:2305.13245.
7. Zhang and Sennrich. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
8. Dehghani et al. Scaling Vision Transformers to 22 Billion Parameters. ICML 2023.
9. Wortsman et al. Small-Scale Proxies for Large-Scale Transformer Training Instabilities. 2023. arXiv:2309.14322.
10. Chameleon Team. Chameleon: Mixed-Modal Early-Fusion Foundation Models. 2024. arXiv:2405.09818.
11. Beltagy et al. Longformer: The Long-Document Transformer. 2020. arXiv:2004.05150.
12. Luong et al. Effective Approaches to Attention-based Neural Machine Translation. 2015. arXiv:1508.04025.
13. Chen et al. Extending Context Window of Large Language Models via Positional Interpolation. 2023. arXiv:2306.15595.
14. Zhai et al. Sigmoid Loss for Language Image Pre-Training. ICCV 2023. arXiv:2303.15343.
15. Liu et al. Visual Instruction Tuning. NeurIPS 2023. arXiv:2304.08485.
16. Dosovitskiy. An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale. 2020. arXiv:2010.11929.
17. Radford et al. Learning Transferable Visual Models From Natural Language Supervision. ICML 2021.
18. Hinton et al. Distilling the Knowledge in a Neural Network. 2015. arXiv:1503.02531.
19. Jacob et al. Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference. CVPR 2018.
20. Ren et al. ZeRO-Offload: Democratizing Billion-Scale Model Training. USENIX 2021.
21. Barham et al. Pathways: Asynchronous Distributed Dataflow for ML. 2022. arXiv:2203.12533.
22. Roberts et al. Scaling Up Models and Data with t5x and seqio. JMLR 2023.
23. Xu et al. GSPMD: General and Scalable Parallelization for ML Computation Graphs. 2021. arXiv:2105.04663.
24. XLA. XLA: Optimizing Compiler for TensorFlow. 2019.
25. Chung et al. Unimax: Fairer and More Effective Language Sampling for Large-Scale Multilingual Pretraining. 2023.
26. Sachdeva et al. How to Train Data-Efficient LLMs. 2024. arXiv:2402.09668.
27. Agarwal et al. On-Policy Distillation of Language Models: Learning from Self-Generated Mistakes. ICLR 2024.
28. Anil et al. Large Scale Distributed Neural Network Training Through Online Distillation. 2018. arXiv:1804.03235.
29. Sessa et al. BOND: Aligning LLMs with Best-of-N Distillation. 2024.
30. Ramé et al. WARP: On the Benefits of Weight Averaged Rewarded Policies. 2024a.
31. Ramé et al. WARM: On the Benefits of Weight Averaged Reward Models. ICML 2024b.
32. Gehring et al. RLEF: Grounding Code LLMs in Execution Feedback with Reinforcement Learning. 2024. arXiv:2410.02089.
33. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. 2025. arXiv:2501.12948.
34. Lambert et al. Tulu 3: Pushing Frontiers in Open Language Model Post-Training. 2024. arXiv:2411.15124.
35. Chiang et al. Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference. 2024. arXiv:2403.04132.
36. Hendrycks et al. Measuring Massive Multitask Language Understanding. 2020. arXiv:2009.03300.
37. Hendrycks et al. Measuring Mathematical Problem Solving with the MATH Dataset. NeurIPS 2021.
38. Cobbe et al. Training Verifiers to Solve Math Word Problems. 2021. arXiv:2110.14168.
39. Chen et al. Evaluating Large Language Models Trained on Code. 2021. arXiv:2107.03374.
40. Austin et al. Program Synthesis with Large Language Models. 2021. arXiv:2108.07732.
41. Rein et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. 2023. arXiv:2311.12022.
42. Wang et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. NeurIPS 2024.
43. Zhong et al. AGIEval: A Human-Centric Benchmark for Evaluating Foundation Models. 2023. arXiv:2304.06364.
44. Yue et al. MMMU: A Massive Multi-Discipline Multimodal Understanding and Reasoning Benchmark for Expert AGI. CVPR 2024.
45. Mathew et al. DocVQA: A Dataset for VQA on Document Images. WACV 2020.
46. Mathew et al. InfographicVQA. WACV 2022.
47. Singh et al. Towards VQA Models That Can Read. CVPR 2019.
48. Masry et al. ChartQA: A Benchmark for Question Answering about Charts with Visual and Logical Reasoning. ACL 2022.
49. Kembhavi et al. A Diagram is Worth a Dozen Images. 2016. arXiv:1603.07396.
50. Fu et al. BLINK: Multimodal Large Language Models Can See but Not Perceive. 2024. arXiv:2404.12390.
51. Hsieh et al. RULER: What's the Real Context Size of Your Long-Context Language Models? 2024. arXiv:2404.06654.
52. Vodrahalli et al. Michelangelo: Long Context Evaluations Beyond Haystacks via Latent Structure Queries. 2024. arXiv:2409.12640.
53. Shi et al. Language Models are Multilingual Chain-of-Thought Reasoners. ICLR 2023. arXiv:2210.03057.
54. Singh et al. Global MMLU: Understanding and Addressing Cultural and Linguistic Biases in Multilingual Evaluation. 2024b.
55. Deutsch et al. WMT24++: Expanding the Language Coverage of WMT24 to 55 Languages & Dialects. 2025.
56. Goldman et al. ECLeKTic: A Novel Challenge Set for Evaluation of Cross-Lingual Knowledge Transfer. 2025.
57. Singh et al. IndicGenBench: A Multilingual Benchmark to Evaluate Generation Capabilities of LLMs on Indic Languages. 2024a.
58. Kazemi et al. ReMI: A Dataset for Reasoning with Multiple Images. 2024a.
59. Kazemi et al. BIG-Bench Extra Hard. 2025. arXiv:2502.19187.
60. Biderman et al. Emergent and Predictable Memorization in Large Language Models. NeurIPS 2023.
61. Carlini et al. Extracting Training Data from Large Language Models. USENIX 2021.
62. Carlini et al. Quantifying Memorization Across Neural Language Models. 2022. arXiv:2202.07646.
63. Nasr et al. Scalable Extraction of Training Data from (Production) Language Models. 2023. arXiv:2311.17035.
64. Ippolito et al. Preventing Verbatim Memorization in Language Models Gives a False Sense of Privacy. 2022. arXiv:2210.17546.
65. Weidinger et al. Ethical and Social Risks of Harm from Language Models. 2021. arXiv:2112.04359.
66. Phuong et al. Evaluating Frontier Models for Dangerous Capabilities. 2024. arXiv:2403.13793.
67. Shevlane et al. Model Evaluation for Extreme Risks. 2023. arXiv:2305.15324.
68. Lin et al. MALLa: Demystifying Real-World Large Language Model Integrated Malicious Services. 2024.
69. Macknight, Aung, and Gomes. Personal Communication.
70. Hessel et al. Do Androids Laugh at Electric Sheep? Humor "Understanding" Benchmarks from The New Yorker Caption Contest. 2022. arXiv:2209.06293.
71. Kıcıman et al. Causal Reasoning and Large Language Models: Opening a New Frontier for Causality. 2023. arXiv:2305.00050.
72. Nie et al. MoCA: Measuring Human-Language Model Alignment on Causal and Moral Judgment Tasks. NeurIPS 2023.
73. Sánchez et al. Linguini: A Benchmark for Language-Agnostic Linguistic Reasoning. 2024. arXiv:2409.12126.
74. Shah et al. Causal Language Modeling Can Elicit Search and Reasoning Capabilities on Logic Puzzles. 2024. arXiv:2409.10502.
75. Tyen et al. LLMs Cannot Find Reasoning Errors, but Can Correct Them! 2023. arXiv:2311.08516.
76. White et al. LiveBench: A Challenging, Contamination-Free LLM Benchmark. 2024. arXiv:2406.19314.
77. Yamada et al. Evaluating Spatial Understanding of Large Language Models. 2023. arXiv:2310.14540.
78. Zhang et al. Humor in AI: Massive Scale Crowd-Sourced Preferences and Benchmarks for Cartoon Captioning. 2024. arXiv:2406.10522.
