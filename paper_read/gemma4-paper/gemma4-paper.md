# Gemma 4：五档模型，三笔效率账

> 逐节拆解 2026 年 7 月的《Gemma 4 Technical Report》
>
> 适合读者：想搞清 E2B/E4B/12B/26B-A4B/31B 的参数口径、4:1 与 5:1 局部/全局注意力怎么省 KV cache、12B 为什么敢拆掉视觉和音频编码器、QAT 与 MTP 分别省了什么、以及这份只有 17 页的报告到底没回答哪些问题的读者

2026 年 6 月 19 日，Google DeepMind 的 Gemma 4 技术报告定稿；7 月 2 日挂上 arXiv（2607.02770v1），7 月 24 日更新到 v2。这一代有五个型号：E2B、E4B、12B、26B-A4B、31B；全部文本 + 图像，E2B/E4B/12B 额外支持音频；许可证从 Gemma 系列过去的自定义条款换成了 Apache 2.0。

如果只用一句话概括：**Gemma 4 不是“谷歌又发了一个开源小模型”，而是把一条产品线拆成五档，并在参数、内存、计算三件事上分别做了一笔效率账。** 最激进的赌注是 12B：它把视觉编码器和音频编码器整个拆掉，让原始图像 patch 和 40ms 音频块直接进语言模型。

这份报告也很值得“反向阅读”。它只有 17 页、2 张图、12 张表；相比 Gemma 3 的 25 页，它更像“产品说明 + 成绩单”，而不是完整的技术报告。预训练 token 数、数据配比、thinking mode 的 RL 配方、MTP 的加速比、量化后的精度损失，全都没有。**读的时候要把“论文说了什么”和“论文没说什么”分开**；后者同样影响你怎么用这些模型。

这篇精读按论文结构走：先看五个尺寸和参数口径；再拆注意力、视觉、音频、12B 的统一架构、预训练、QAT、MTP、后训练；然后拆 Arena、文本基准、视觉、音频、长上下文；最后看安全、缺口和结论。所有数字以 arXiv v2 为准；论文内部对不上的地方，会单独标出来。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Gemma 4 Technical Report |
| 作者 | Gemma Team, Google DeepMind |
| 发布 | 2026-06-19 定稿；arXiv:2607.02770v1，2026-07-02；v2，2026-07-24 |
| 尺寸 | E2B、E4B、12B、26B-A4B、31B |
| 架构 | Dense + MoE；decoder-only；pre/post RMSNorm；QK-norm |
| 模态 | 全系文本 + 图像；E2B/E4B/12B 加音频；26B-A4B/31B 无音频 |
| 上下文 | 正文未给统一上限；评测触达 ~256K（MTOB Full book） |
| 词表 | 262k |
| 数据 | 网页、代码、图像、音频；截止 2025-01 |
| 训练 | TPUv4 / TPUv6e；ZeRO-3；Pathways；JAX / GSPMD / MegaScale |
| 后训练 | 类似 Gemma 3；新增 thinking mode；格式见 Table 11 |
| 量化 | mobile quantization（int2/int4 权重 + int8 激活）、Q4_0；int8 KV |
| 许可证 | Apache 2.0 |
| 关键数字 | 31B Arena 1451；AIME 2026 89.2；MMLU Pro 85.2；31B Q4_0 19.2GB |

六个必须记住的数字，以及它们各自的尺子：

- **5 / 2.3B–31B**：五个型号，两个 dense 小模型（E2B、E4B）、一个 dense 中模型（12B）、一个 MoE（26B-A4B）、一个 dense 旗舰（31B）。不是“同一配方等比放大”；
- **2.3B / 5B、4.5B / 8B**：E2B、E4B 的 effective 参数与总参数。E2B 的 2,340M、E4B 的 2,820M per-layer embeddings 不计入 effective，但会实实在在占内存；
- **4:1 / 5:1**：E2B 每 4 层局部注意力配 1 层全局，其余型号 5:1。配合 p-RoPE（p=0.25）、global 层 K=V、KV 共享，论文说 global KV cache 最多降 **37.5%**；
- **35M vs 550M**：12B 用 35M 的单个 matmul 替代 550M 视觉编码器；音频侧连 305M 的 USM conformer 也不要了。原始 40ms 音频块是 **640 维**（16kHz × 0.04s）；
- **1451 / 1438 / 1366**：31B、26B-A4B、Gemma 3 27B 在 Arena Text 的 Elo（2026-06-19）。31B 是榜单上最强的 dense open model，但排在它前面的 open 模型几乎都是 744B–1.6T 的 MoE；
- **19.2GB / 16.2GB / 7.65GB**：31B、26B-A4B、12B 的 Q4_0 权重（32K 上下文，文本）。31B 加 int8 KV 后约 20.3GB，理论上能进 24GB 卡；12B 约 7.9GB，是这代最容易落地的多模态档位。

![Gemma 4 的五个尺寸与参数账](images/fig01-overview.png)

*图 1：Gemma 4 的五个尺寸。E2B/E4B 用 per-layer embeddings 把 effective 参数压到 2.3B/4.5B；12B 没有独立编码器；26B-A4B 是 3.8B 激活的 MoE；31B 是 dense 旗舰。名字口径直接决定内存账。*

## 01 | 五个尺寸：一条从端侧到工作站的阶梯

先把产品线摊开。Gemma 4 的五档不是“参数越多越强”这么简单，而是把端侧、单卡、单机、工作站四个部署档位拆开，并且用 dense 与 MoE 两种结构覆盖：

| 型号 | 类型 | 有效/激活 | 总参数（加总） | 视觉 | 音频 | 定位 |
|---|---|---|---|---|---|---|
| E2B | Dense | 2.3B | 5.1B | 150M | 305M | 手机 / 端侧 |
| E4B | Dense | 4.5B | 8.0B | 150M | 305M | 端侧 / 单卡 |
| 12B | Dense | 12B | 12.3B | 无编码器 | 无编码器 | 单卡 / 统一多模态 |
| 26B-A4B | MoE | 3.8B | 26.2B | 550M | 无 | 单机 / 高吞吐 |
| 31B | Dense | 31B | 31.8B | 550M | 无 | 工作站 / 旗舰 |

*“总参数（加总）”是本文把 Table 1 各列相加得到的，论文没有直接给这一列；E2B/E4B 的总参数包含 per-layer embeddings、编码器和 drafter，12B/31B 包含 drafter。*

这里有两个命名口径。**E 是 effective**：E2B、E4B 用 Gemma 3n 式的 per-layer embeddings（PLE），把“真正参与计算的参数”压到 2.3B/4.5B，但总参数仍有 5B/8B。**A 是 active**：26B-A4B 的 26B 是总参数，A4B 是每 token 激活约 3.8B。12B 和 31B 是普通 dense，名字接近总参数。

把 Table 1 拆开看，每个数字的来源更清楚：

| 型号 | 音频 | 视觉 | 嵌入 | 主干 Einsums | Drafter |
|---|---|---|---|---|---|
| E2B | 305M | 150M | 400M+2.3B | 1.87B | 76M |
| E4B | 305M | 150M | 670M+2.8B | 3.94B | 77M |
| 12B | - | - | 1.00B | 10.89B | 400M |
| 26B-A4B | - | 550M | 740M | 24.5/2.8B | 430M |
| 31B | - | 550M | 1.41B | 29.29B | 500M |

*Table 1 的列名是 Audio Encoder、Vision Encoder、Embedder、Einsums、Drafter；本文把 M 换算成 B 以便手机阅读。26B-A4B 的主干是“总 / active”。加总：E2B 5.14B、E4B 7.96B、12B 12.29B、26B-A4B 26.22B、31B 31.75B。“Einsums”论文没有定义；从加总关系看，它对应语言主干的线性层参数。E2B/E4B 的 Embedder 列是“词嵌入 + per-layer embeddings”。*

按这张表，effective 参数是“Einsums + 词嵌入”：

- E2B：1,870M + 400M = 2,270M ≈ 2.3B；
- E4B：3,940M + 670M = 4,610M ≈ 4.6B，论文写 4.5B，差 0.1B；
- 12B：10,890M + 1,000M = 11,890M ≈ 12B；
- 26B-A4B：2,800M + 740M = 3,540M ≈ 3.5B，论文写 3.8B，差 0.26B；
- 31B：29,290M + 1,410M = 30,700M ≈ 31B。

这些 0.1B–0.3B 的差，论文没有解释。可能是取整、共享专家、编码器归属不同，也可能是 active 参数把一部分共享层算进去了。**引用时最好写“论文口径 3.8B / 4.5B”，不要用表里的加总去覆盖它。**

更关键的是 Table 3 的 bf16 内存。E2B 是 4.6GB，E4B 是 9.0GB，26B-A4B 是 52.0GB / 7.6GB，31B 是 64.0GB。按 2 字节/参数反推：

| 型号 | Table 3 bf16（GB） | 反推参数（B） | 对应口径 |
|---|---|---|---|
| E2B | 4.6 | 2.3 | effective，不含 2,340M PLE |
| E4B | 9.0 | 4.5 | effective，不含 2,820M PLE |
| 12B | 24.0 | 12 | dense 总参数 |
| 26B-A4B | 52.0/7.6 | 26/3.8 | 总参数 / active |
| 31B | 64.0 | 32 | dense 总参数（31.75B 取整） |

*反推 = 内存 ÷ 2 字节。E2B/E4B 的 bf16 内存只对应 effective 参数；如果 per-layer embeddings 以 bf16 常驻，E2B 还要加约 4.7GB，E4B 还要加约 5.6GB。论文没有说明 PLE 的存储精度和是否常驻。*

这是这篇报告里最容易被忽略的一个坑：**E2B 的“0.8GB”是 quantized 权重，不含 PLE；E4B 的“2.3GB”同理。** 如果你按“总参数 5B/8B”做容量规划，会低估端侧模型的实际占用。论文没有给 PLE 的量化格式，也没有给“权重 + PLE + KV + 激活”的完整内存表，这是部署时第一个要自己补的实验。

许可证方面，Gemma 4 改用 Apache 2.0，这是相对 Gemma 1/2/3 的实质性变化。但“open”仍然指**开放权重 + 模型卡 + 可下载 checkpoint**，不等于训练数据、训练代码、数据配方全部开放。论文没有给数据配比，也没有给训练 token 数；复现训练仍然不可能。

## 02 | 架构：4:1 / 5:1、p-RoPE、KV 共享

Gemma 4 的主干仍是 decoder-only Transformer：pre-norm 与 post-norm RMSNorm、QK-norm。论文没有给层数、d_model、头数、FFN 维度、GQA 分组；这是复现时最大的缺口。能确认的架构变化集中在长上下文效率上：

1. **局部/全局比例**：E2B 是 4:1，其余型号 5:1。每 4 或 5 层局部滑窗配 1 层全局注意力；
2. **global 层 K=V**：全局层直接把 key 当 value 用（E2B/E4B 除外），省掉一份 V 缓存；
3. **p-RoPE**：全局层用 p=0.25 的 partial RoPE，只对 25% 的维度施加旋转位置编码；局部层用普通 RoPE；
4. **RoPE 频率**：全局层 1M，局部层 10k；
5. **KV 共享**：E2B/E4B 的 KV cache 共享比例是 20/35 和 18/42。

论文的原话是：p-RoPE、KV cache sharing、global 层 K=V 这几项“combined”之后，global KV cache footprint 最多降 **37.5%**。注意这个 37.5% 是**三项合计**，不是 p-RoPE 单独的贡献。很多二手解读会把它写成“p-RoPE 省了 37.5%”，这是误读。

| 项目 | Gemma 3 | Gemma 4 |
|---|---|---|
| 局部/全局 | 5:1 | 4:1（E2B）/ 5:1（其余） |
| 局部窗口 | 1,024 | 论文未给 |
| 位置编码 | RoPE 10k（局部）/ 1M（全局） | p-RoPE p=0.25（全局）+ RoPE（局部）；10k / 1M |
| global 层 K=V | 无 | 有（E2B/E4B 除外） |
| KV 共享 | 无 | 20/35、18/42（E2B/E4B） |
| 归一化 | RMSNorm + QK-norm | 同 |
| 量化 | QAT | QAT + MTP drafter |

*Gemma 3 的配置来自其论文；Gemma 4 来自 §2。Gemma 4 没有给局部窗口大小，不能沿用 Gemma 3 的 1,024。*

p-RoPE 值得单独解释。普通 RoPE 对每个注意力头的全部维度做旋转，位置信息均匀地铺在所有维度上；p-RoPE 只旋转其中一部分维度，剩下的维度不带显式位置信息。p=0.25 意味着只有 25% 的维度参与旋转。论文引用 Barbero et al. 2025 的结论，但没有给 p 的消融，也没有解释为什么 0.25 是甜点。**这是一个“论文说有效、但没给证据”的设计选择**；它可能提升长上下文的外推，也可能只是为 KV 共享让路。

K=V 的取舍更直接：global 层把 key 和 value 绑定，省掉一半的 global KV 存储，代价是 value 的表达被 key 限制。E2B/E4B 不用这个技巧，论文没有解释；一个合理推测是小模型对表达能力更敏感，但这是推测，不是论文结论。

KV 共享的 20/35、18/42 两个分数，论文也没有解释分母。最自然的读法是“参与共享的层数 / 总层数”：E2B 35 层里 20 层共享，E4B 42 层里 18 层共享。但论文没有给层数表，也没有说共享的是 K、V 还是两者，所以只能把它当作一个待确认的口径。**不要拿这两个分数去反推参数量或 KV 大小，论文没有给公式。**

![Gemma 4 的局部/全局注意力与 KV 账](images/fig02-attention.png)

*图 2：E2B 4:1、其余 5:1；global 层 K=V（E2B/E4B 除外），p-RoPE 只作用于 global 层，KV 共享比例 20/35 与 18/42。37.5% 是三项优化的合计，不是 p-RoPE 单项。*

## 03 | 视觉：150M / 550M ViT 与可变分辨率

Gemma 4 的视觉走“双编码器”路线，但 12B 例外：

- **E2B/E4B**：150M ViT，patch size 16；
- **26B-A4B/31B**：550M ViT，patch size 16；
- **12B**：没有 ViT，用 35M 的单个 matmul 把 48×48×3 的 patch 直接投影进 LLM；
- **共同点**：支持可变长宽比，使用 axial 2D-RoPE（非因果注意力）+ 2D 绝对位置嵌入；最大视觉 token 数 Nmax 可取 70、140、280、560、1120。

| 编码器 | d_model | d_MLP | 头数 | 层数 |
|---|---|---|---|---|
| 550M | 1,152 | 4,304 | 16 | 27 |
| 150M | 768 | 3,072 | 12 | 16 |

*Table 10：两个 ViT 的架构。论文没有给 12B 的投影矩阵维度，只给 35M 参数；按 48×48×3 = 6,912 维输入估算，投影到 d_model 的参数量与 35M 同量级。*

可变分辨率的核心是 Algorithm 1。它要解决的是：不同长宽比的图，怎么在固定 token 预算下尽量保留内容。步骤是：

1. 取池化块 \(m = k \times p\)，其中 p 是 patch size（16），k 是池化核（3），所以 m = 48；
2. 目标像素数 \(T = N_{max} \times m^2\)；
3. 缩放因子 \(f = \sqrt{T / (H \times W)}\)；
4. 理想尺寸 \(H_{ideal} = f \times H\)，\(W_{ideal} = f \times W\)；
5. 向下取整到 m 的倍数，得到 \(H_{target}\)、\(W_{target}\)；
6. 用 bicubic 插值 resize 到目标尺寸。

论文 Figure 2 的例子是 572×1024、Nmax=10：先缩到 96×192，得到 72 个 16×16 patch；每 3×3 个 patch 池化成 1 个 token，最后是 8 个 soft token。**注意 8 不是 10**：算法先按目标像素数算缩放，再按 48px 的池化块向下取整，实际 token 数可能小于 Nmax。这一点在复现预处理时很重要。

视觉编码器的 QAT 也值得记一笔：150M 图像编码器做 W8A8，总前向内存从 400MB 降到 200MB（2×），在较新硬件上相对 Gemma 3n 的端侧延迟降 44%。论文没有给 550M 编码器的量化数据，也没有给 W8A8 对视觉精度的影响；这是视觉部署的另一个缺口。

## 04 | 音频：305M USM，以及 12B 的“无编码器”

音频只在 E2B、E4B、12B 上出现；26B-A4B 和 31B 没有音频。论文摘要写“improved vision and audio encoders for all model sizes”，这句话不准确：**不是所有尺寸都有音频编码器，12B 甚至没有编码器。**

E2B/E4B 的音频编码器是 305M 的 USM 变体：

- 输入是 40ms chunk 的 Mel filterbank；
- 结构是 2 层下采样卷积 + 12 层 Conformer；
- 相对 Gemma 3n 的 680M 参数降了 55%；
- 不做 vector quantization，LLM 直接吃连续表示；
- 预训练时冻结，和视觉编码器一样。

12B 则把 305M 的 USM conformer **整个丢掉**。原始音频按 40ms 切块、16kHz 采样，每块正好 640 个采样点，形成 640 维向量，直接投影进 LLM 的 embedding 空间。论文说音频是时间序列，所以不需要额外的位置编码。这个设计非常“物理”：640 维不是学出来的 Mel 特征，就是 40ms 的原始波形。

音频 QAT 的数字：激活 8 bit，权重按层簇取 {2, 4, 8} bit；on-disk footprint 从 Gemma 3n 的 390MB 降到 87MB，降幅 78%。这是端侧音频最实用的一笔账。

## 05 | 12B：一个统一的、无编码器的模型

12B 是这份报告里最值得单独读的架构。它不是“12B 参数 + 一个更大的编码器”，而是从零训练的统一模型：视觉和音频都不再有独立编码器，只有轻量投影模块。

视觉侧：

- 输入 48×48×3 的 RGB patch；
- 用 35M 参数的单个 matmul 替代 550M 视觉编码器；
- 在 patch 表示上直接加 2D 坐标位置嵌入，再过一层 final LayerNorm；
- 没有 ViT 的 27 层、没有 2D-RoPE 的注意力堆栈。

这里的 48 不是随便选的。按 Algorithm 1，m = k×p = 3×16 = 48；48×48 正好是一个 3×3 的 16px patch 池化块。换句话说，**12B 吃的不是原始像素，而是已经按 48px 块池化后的 patch**；35M 的 matmul 把 6,912 维（48×48×3）投影到语言模型维度。这和“把 ViT 最后一层换成一个线性层”不是一回事：它连 ViT 的层级特征都不要了。

音频侧：

- 40ms、16kHz 的原始波形 → 640 维向量；
- 直接投影进 LLM embedding；
- 不加位置编码，因为时间顺序由 chunk 顺序天然给出；
- 305M 的 USM conformer 完全不参与。

这个架构的收益是显存的“碎片”更少：不用同时加载视觉编码器、音频编码器、投影层和语言模型，端侧部署少了几块独立的内存。代价是 LLM 要自己从低层 patch / 原始波形里学特征，没有编码器的归纳偏置。

论文没有给“12B encoder-free vs 12B encoder-based”的对照实验。这是最关键的缺口：**我们能看到 12B 的成绩，但看不到“如果保留编码器会怎样”。** 从 Table 12 的低 token 预算结果看，这个代价是真实存在的：12B 在 280 vision tokens 下的 InfographicVQA 只有 58.7，而 1120 tokens 下是 88.4；OmniDocBench 从 0.164 掉到 0.408。**encoder-free 不是免费午餐，它更依赖 token 预算。**

![12B 的 encoder-free 架构](images/fig03-encoder-free.png)

*图 3：左边是 E4B/31B 的“图像 → ViT、音频 → USM”两段式；右边是 12B 的“图像 patch / 原始音频 → 轻量投影 → LLM”。下面的 572×1024 → 96×192 → 72 patch → 8 token 是 Algorithm 1 的例子。*

## 06 | 预训练：数据、词表、设施

Gemma 4 的预训练“follow a similar pre-training as Gemma 3”，但细节少得多：

- **数据**：网页文档、代码、图像、音频（E2B/E4B/12B），截止日期 **2025 年 1 月**；
- **词表**：沿用 Gemini 的 SentencePiece 分词器，拆分数字、保留空白、byte-level 编码，262k 词表；
- **过滤**：清除评测集污染、降低不受欢迎/不安全语句、降低复述风险；没有 Gemma 3 那么细的质量重加权描述；
- **训练设施**：TPUv4 与 TPUv6e，配置见表 2。

| 型号 | TPU | 芯片数 | Data | Seq | Replica |
|---|---|---|---|---|---|
| E2B | v6e | 4,096 | 16 | 8 | 32 |
| E4B | v6e | 6,144 | 16 | 16 | 24 |
| 12B | v4 | 12,288 | 16 | 16 | 48 |
| 26B-A4B | v6e | 6,144 | 16 | 16 | 24 |
| 31B | v6e | 10,240 | 16 | 16 | 40 |

*Table 2：预训练的分片配置。12B 是唯一用 TPUv4 的型号，也是芯片数最多的型号（12,288）；论文没有解释这个选择。*

训练系统方面，论文给了几个关键词：ZeRO-3 优化器状态分片、多 pod 之间用 Pathways 做数据副本归约、JAX 单控制器 + GSPMD 分区器 + MegaScale XLA 编译器；大模型用 Slice-Granularity Elasticity，在局部故障时用更少的 TPU slice 继续训练，把中断延迟从“很多分钟”降到“几秒”。

但这份报告没有给最关键的三个数：**每个尺寸的预训练 token 数、数据配比、总训练算力。** Gemma 3 至少给了 2T/4T/12T/14T；Gemma 4 一个都没给。你无法从论文判断 31B 是“训练得更久”还是“数据质量更高”，也无法复现 scaling law。这是它和真正技术报告之间最大的距离。

还有一个容易被忽略的时间差：数据截止 2025 年 1 月，模型 2026 年 6 月发布，中间隔了约 17 个月。**Gemma 4 对 2025 年下半年之后的事件基本没有内建知识**；需要时效性时，只能靠检索或工具。

## 07 | QAT：两套格式与一张内存表

Gemma 4 提供两套量化权重，目标是覆盖两类推理引擎：

- **mobile quantization**：per-channel 低位宽权重，int2 与 int4 混合；激活 int8。面向手机/端侧；
- **Q4_0**：blockwise 量化，每个 block 一个 fp16 scale，把激活范围约束在 fp16 内。面向 llama.cpp 这类开源推理引擎。

Table 3 是文本模型在 32K 上下文下的内存账：

| 型号 | bf16（GB） | 量化后（GB） | +KV（32K, GB） | 量化格式 |
|---|---|---|---|---|
| E2B | 4.6 | 0.8 | +0.05 | mobile |
| E4B | 9.0 | 2.3 | +0.14 | mobile |
| 12B | 24.0 | 7.65 | +0.28 | Q4_0 |
| 26B-A4B | 52.0/7.6 | 16.2/2.8 | +0.28 | Q4_0 |
| 31B | 64.0 | 19.2 | +1.10 | Q4_0 |

*Table 3：文本 only，32K 上下文。26B-A4B 的两个数是“总权重 / active 权重”；KV 是 int8。E2B/E4B 的 bf16 不含 per-layer embeddings。*

几个部署结论：

- **31B**：19.2GB 权重 + 1.10GB KV ≈ 20.3GB，理论上能进 24GB 卡；但要留激活、框架和 batch 的开销，实际能不能跑满 32K 要看引擎；
- **26B-A4B**：16.2GB 是全部专家常驻的内存，2.8GB 是 active 工作集。**MoE 省的是计算，不是显存**；你不能只按 2.8GB 规划容量，全部专家仍要放在显存/内存里；
- **12B**：7.65GB + 0.28GB ≈ 7.9GB，是这代最适合单卡多模态的档位；
- **E4B / E2B**：2.3GB / 0.8GB 是“量化权重”，不含 PLE；端侧真实占用要高不少。

Table 3 只给内存，没有给量化后的精度。QAT 的核心问题是“掉多少点”，论文一个都没给；它只说“minimal impact on quality”。这是量化部署时最需要自己补的评测。

## 08 | MTP drafter：投机解码的小引擎

Gemma 4 给每个模型配了一个自回归的 MTP（multi-token prediction）drafter，用于投机解码：

- 输入是主模型上一层的激活 + token embedding；
- 结构是独立的 embedder + 4 层 Transformer block，cross-attend 到主模型的 KV；
- 不需要 MTP prefill，支持任意 draft 长度；
- d_model 是 256（E2B/E4B）或 1,024（26B-A4B/31B），3 层局部 + 1 层全局注意力。

drafter 的参数量是 76M / 77M / 400M / 430M / 500M，对应五个型号。12B 的 drafter 有 400M，占模型总参数约 3.3%，不算小。

E2B/E4B 还有一个“省解码开销”的技巧：把 drafter 对全词表的投影换成对 token cluster 的 top-k 操作，最终矩阵乘法从 \(d \times 262,000\) 降到 \(d \times 4,096\)，论文说接受率相近。这个技巧的本质是**用聚类把 262k 词表压成 4k 候选**，只在候选里做 draft；对端侧解码延迟很关键。

但论文没有给任何加速比、接受率、draft 长度的实测数据。**MTP 是这代“计算效率”叙事里证据最少的一块**：架构讲了，收益没量化。

## 09 | 后训练与思考模式：格式、开关、缺口

Gemma 4 的后训练“similar post-training approach as in Gemma 3”，最大的新增是 **thinking mode**：模型可以先输出一段 reasoning trace，再给答案。论文说这能提升数学、代码等推理密集任务，但没有给具体配方。

数据过滤方面，论文列了几类：

- 过滤包含个人信息、不安全/有毒输出、错误自我识别、重复样本的示例；
- 加入鼓励 in-context attribution、hedging、refusal 的数据子集，用来降低幻觉；
- 论文声称这能提升事实性指标，同时不损害其他指标。

格式方面，PT 与 IT 共用同一个 tokenizer，但控制 token 不同：

- PT 模型在生成末尾输出 `<eos>`；
- IT 模型在生成末尾输出 `<turn|>`（§3 的写法）；
- 微调任何一种模型，都要加对应的结束 token。

Table 11 给了完整的对话格式：

| 内容 | 格式 |
|---|---|
| thinking 开关 | `<\|think>` |
| 函数声明 | `<\|tool>declaration:...<\|tool>` |
| 函数调用 | `<\|tool_call>call:...<\|tool_call>` |
| thinking trace | `<\|channel>thought ...<\|channel>` |
| system turn | `<\|turn>system` |
| user turn | `<\|turn>user` |
| model turn | `<\|turn>model` |
| end of turn | `<\|turn>` |

*Table 11：IT 模型的格式。论文说在 leading system turn 里加 `<|think>` 可以开启 thinking；`[BOS]` 要在 tokenization 之后加，或设置 add_bos=True，不要把字符串 `[BOS]` 当成 token 切。*

这里有一个明显的内部不一致：§3 写 IT 模型以 `<turn|>` 结束，Table 11 写 end of turn 是 `<|turn>`。两者不是同一个 token 顺序。**实际接入时以 Table 11 的格式为准，并且要去官方文档核对**；论文自己没有统一。

thinking mode 的缺口更大：

- 没有说 reasoning trace 是 SFT 学出来的，还是 RL 训出来的；
- 没有说用了什么奖励、什么数据、多长的 trace；
- 没有 thinking on/off 的对照实验；
- Table 5 全部是 thinking，Table 9 全部是 without thinking；两张表之间还混了任务和模态，不能直接相减来估计 thinking 的贡献。

所以“thinking 提升了多少”这个问题，论文实际上没有回答。你只能看到“Gemma 4 thinking 比 Gemma 3 non-thinking 高很多”，但这里面混了模型规模、数据、后训练和 thinking 四个变量。

## 10 | 评测 I：Arena 与文本成绩单

先看人类偏好。Table 4 是 2026 年 6 月 19 日的 Arena Text：

| 排名 | 模型 | Elo | 95% CI | 类型 | 参数 |
|---|---|---|---|---|---|
| 1 | Claude Fable 5 | 1508 | ±9 | 闭源 | - |
| 15 | GLM 5.1 | 1475 | ±6 | MoE | 744B/40B |
| 25 | GLM 5.2 (Max) | 1471 | ±10 | MoE | 744B/40B |
| 29 | MiMo V2.5 Pro | 1466 | ±5 | MoE | 1T/42B |
| 34 | Kimi K2.6 | 1460 | ±5 | MoE | 1T/32B |
| 36 | DeepSeek V4 Pro Thinking | 1458 | ±5 | MoE | 1.6T/49B |
| 37 | GLM 5 | 1457 | ±5 | MoE | 744B/40B |
| 38 | DeepSeek V4 Pro | 1456 | ±5 | MoE | 1.6T/49B |
| 43 | Gemma 4 31B | 1451 | ±8 | Dense | 31B |
| 44 | Kimi K2.5 Thinking | 1450 | ±4 | MoE | 1T/32B |
| 57 | Qwen 3.5 397B-A17B | 1444 | ±4 | MoE | 397B/17B |
| 61 | Gemma 4 26B-A4B | 1438 | ±8 | MoE | 26B/4B |
| 63 | DeepSeek V4 Flash Thinking | 1436 | ±5 | MoE | 284B/13B |
| 157 | Gemma 3 27B | 1366 | ±4 | Dense | 27B |

*Table 4：Arena Text，人类盲评 Elo。Gemma 4 31B 是榜单上最强的 dense open model；26B-A4B 是第二强的 Gemma 4，但排名 61。*

这张表要分两层读。第一层，**31B 的 1451 确实很强**：它比 Gemma 3 27B 高 85 分，比 Qwen 3.5 397B-A17B 高 7 分，离 DeepSeek V4 Pro 只差 7 分。第二层，**排在它前面的 open 模型几乎都是 MoE**，总参数 744B–1.6T，31B 是这张表里唯一进入前 50 的 dense open model。论文说“leading dense open model”，这个限定是准确的；如果说“最强 open model”，就错了。

![Gemma 4 的 Arena 位置与 31B 成绩单](images/fig04-scorecard.png)

*图 4：Arena Text 上 31B 是 1451 分、26B-A4B 是 1438 分，Gemma 3 27B 是 1366 分；右侧是 31B 相对 Gemma 3 27B 的五项基准。注意 Gemma 3 那一列是 non-thinking，31B 是 thinking。*

再看静态基准。Table 5 全部是 thinking mode，基线 Gemma 3 27B 是 non-thinking：

| 基准 | 31B | 26B-A4B | 12B | E4B | E2B | G3 27B |
|---|---|---|---|---|---|---|
| MMLU Pro | 85.2 | 82.6 | 77.2 | 69.4 | 60.0 | 67.6 |
| AIME 2026 no tools | 89.2 | 88.3 | 77.5 | 42.5 | 37.5 | 20.8 |
| LCB v6 | 80.0 | 77.1 | 72.0 | 52.0 | 44.0 | 29.1 |
| Codeforces Elo | 2150 | 1718 | 1659 | 940 | 633 | 110 |
| SciCode | 43.0 | 40.0 | 38.0 | 24.0 | 21.0 | 21.0 |
| GPQA Diamond | 84.3 | 82.3 | 78.8 | 58.6 | 43.4 | 42.4 |
| Big Bench Extra Hard | 74.4 | 64.8 | 53.0 | 33.1 | 21.9 | 19.3 |
| HLE | 19.5 | 8.7 | 5.2 | - | - | - |
| HLE with search | 26.5 | 17.2 | - | - | - | - |
| IFBench | 76.0 | 72.0 | 74.0 | 44.0 | 38.0 | 32.0 |
| IFEval | 98.9 | 98.5 | 97.2 | 96.7 | 94.6 | 90.4 |
| MMMLU | 88.4 | 86.3 | 83.4 | 76.6 | 67.4 | 70.7 |
| MRCR v2 8-needle 128k | 66.4 | 44.1 | 43.4 | 25.4 | 19.1 | 13.5 |
| Terminal Bench Hard | 36.0 | 14.0 | 18.0 | 8.0 | 3.0 | 4.0 |
| Tau2 airline | 75.0 | 76.0 | 75.0 | 52.0 | 31.0 | 39.0 |
| Tau2 retail | 86.4 | 85.5 | 77.6 | 67.1 | 34.6 | 6.6 |
| Tau2 telecom | 69.3 | 43.0 | 54.4 | 18.4 | 19.7 | 3.1 |

*Table 5：Gemma 4 全部 thinking；G3 = Gemma 3 27B，non-thinking；LCB = LiveCodeBench。这个对比不是控制变量实验，后面的差值不能全部归因于模型规模。*

31B 相对 Gemma 3 27B 的差值非常夸张：

- MMLU Pro +17.6；
- AIME 2026 +68.4；
- LiveCodeBench +50.9；
- Codeforces Elo +2,040；
- GPQA Diamond +41.9；
- Big Bench Extra Hard +55.1；
- MRCR 128k +52.9；
- Terminal Bench Hard +32.0；
- Tau2 retail +79.8；
- Tau2 telecom +66.2。

这些数字里，**至少有一部分来自 thinking mode**。Gemma 3 那一列是 non-thinking，Gemma 4 是 thinking；AIME、Codeforces、GPQA 这类推理基准对 thinking 特别敏感。论文没有给 Gemma 4 non-thinking 的同表数字，所以“31B 比 27B 强多少”无法拆成“规模贡献”和“thinking 贡献”。

E2B 的“10 倍小参数， roughly matches Gemma 3 27B”也要拆开看。E2B 在 AIME（37.5 vs 20.8）、LiveCodeBench（44.0 vs 29.1）、Codeforces（633 vs 110）、Tau2 retail（34.6 vs 6.6）上赢；在 MMLU Pro（60.0 vs 67.6）、MMMLU（67.4 vs 70.7）、Tau2 airline（31.0 vs 39.0）、Terminal Bench（3.0 vs 4.0）上输。**“roughly matches”是选择性的：推理/代码/零售 agent 任务能打，知识和多语言仍明显弱。**

E4B 则全面超过 Gemma 3 27B：Table 5 的每一行都更高（MMLU Pro +1.8、AIME +21.7、LiveCodeBench +22.9、GPQA +16.2、MMMLU +5.9、MRCR +11.9）。这是这代产品线里最“甜”的档位：8B 总参数、4.5B effective，文本能力已经越过上一代 27B。

Agentic 任务的分化也值得注意。31B 在 Tau2 retail 86.4、airline 75.0、telecom 69.3；26B-A4B 在 airline 76.0 反而略高，但 telecom 只有 43.0；12B 在 telecom 54.4，反而高于 26B-A4B。**这不是“参数越大越均匀”的曲线**，不同 agent 环境对模型的要求差异很大。Terminal Bench Hard 的绝对值只有 36.0（31B），说明命令行 agent 仍然是短板。

## 11 | 评测 II：视觉、音频、长上下文

### 11.1 视觉：1120 tokens 与 280 tokens 是两张成绩单

Table 6 用最大支持分辨率（1120 vision tokens），全部 thinking；Gemma 3 27B 是 non-thinking + Pan & Scan：

| 基准 | 31B | 26B-A4B | 12B | E4B | E2B | G3 27B |
|---|---|---|---|---|---|---|
| MMMU Pro | 76.9 | 73.8 | 69.1 | 52.6 | 44.2 | 49.7 |
| MATH-Vision | 85.6 | 82.4 | 79.7 | 59.5 | 52.4 | 46.0 |
| MedXpertQA MM | 61.3 | 58.1 | 48.7 | 28.7 | 23.5 | - |
| InfoVQA | 92.0 | 89.3 | 88.4 | 70.0 | 63.9 | 70.6 |
| OmniDoc 1.5 ↓ | 0.131 | 0.149 | 0.164 | 0.181 | 0.290 | 0.365 |

*Table 6：最大分辨率 1120 vision tokens；InfoVQA = InfographicVQA，OmniDoc = OmniDocBench 1.5（越低越好），G3 = Gemma 3 27B。Gemma 3 27B 用 Pan & Scan，且是 non-thinking。*

Table 12 把 token 预算压到 280：

| 基准 | 31B | 26B-A4B | 12B | E4B | E2B |
|---|---|---|---|---|---|
| MMMU Pro | 75.8 | 73.2 | 67.7 | 51.4 | 43.2 |
| MATH-Vision | 83.4 | 80.3 | 76.7 | 59.2 | 53.0 |
| MedXpertQA MM | 60.7 | 55.7 | 47.4 | 28.7 | 22.5 |
| InfoVQA | 82.8 | 77.8 | 58.7 | 54.8 | 44.6 |
| OmniDoc 1.5 ↓ | 0.201 | 0.269 | 0.408 | 0.307 | 0.496 |

*Table 12：280 vision tokens，全部 thinking；InfoVQA 与 OmniDoc 的缩写同 Table 6。和 Table 6 相减，可以看出不同任务对分辨率的敏感度。*

两张表放在一起，结论很清楚：

- **MMMU Pro / MATH-Vision 相对抗跌**：31B 从 76.9 掉到 75.8，MATH-Vision 从 85.6 掉到 83.4；这类任务靠语义理解，不靠逐字识别；
- **InfographicVQA / OmniDocBench 对分辨率极敏感**：31B 的 InfographicVQA 从 92.0 掉到 82.8，12B 从 88.4 掉到 58.7；OmniDocBench 12B 从 0.164 掉到 0.408。**文档/信息图任务必须给够 token，280 不够**；
- **12B 最敏感**：它的 encoder-free 架构没有层级特征，低 token 预算下掉得最狠；1120 tokens 时它又能到 88.4，说明“无编码器”不是不能用，而是更吃 token；
- **E4B 在 280 tokens 下的 OmniDocBench 是 0.307，反而好于 12B 的 0.408**；到 1120 tokens，12B 的 0.164 又反超 E4B 的 0.181。这是“编码器 vs 无编码器”的典型 trade-off：低预算靠编码器，高预算靠 LLM 容量。

论文说“E4B equaling or outperforming Gemma 3 27B on all evals”。按 Table 6，InfographicVQA 是 70.0 vs 70.6，E4B 低 0.6；MedXpertQA 没有 Gemma 3 数字；所以“all evals”至少有一个反例。这个差距很小，可能是四舍五入或评测集版本差异，但**“all”这个词不成立**。

### 11.2 音频：平均更好，但阿拉伯语退步

CoVoST 语音翻译（XX→EN，CorpusBLEU ↑）和 FLEURS ASR（WER ↓）是两张主表。把 Table 7 转置后更易读：

| 语言方向 | Gemma 4 E2B | Gemma 4 E4B | Gemma 3n E2B | Gemma 3n E4B |
|---|---|---|---|---|
| ja → en | 21.4 | 25.5 | 17.7 | 22.3 |
| de → en | 39.2 | 42.0 | 36.5 | 39.1 |
| fr → en | 39.2 | 41.0 | 35.7 | 38.4 |
| es → en | 43.2 | 44.8 | 39.9 | 41.8 |
| it → en | 40.8 | 43.0 | 38.5 | 40.4 |
| ru → en | 46.4 | 49.4 | 39.2 | 43.7 |
| zh → en | 17.9 | 21.9 | 13.9 | 17.4 |
| AVG | 35.4 | 38.2 | 31.6 | 34.7 |

*Table 7 上半部分：CoVoST S2TT，prompt 是“transcribe then translate”。相对 Gemma 3n 同尺寸，E2B 提升 12%，E4B 提升 10%。*

| 语言 | Gemma 4 E2B | Gemma 4 E4B | Gemma 3n E2B | Gemma 3n E4B |
|---|---|---|---|---|
| en | 0.080 | 0.065 | 0.076 | 0.066 |
| ko* | 0.066 | 0.053 | 0.101 | 0.073 |
| ja* | 0.107 | 0.078 | 0.163 | 0.111 |
| de | 0.076 | 0.061 | 0.079 | 0.065 |
| fr | 0.101 | 0.080 | 0.130 | 0.098 |
| hi | 0.101 | 0.086 | 0.106 | 0.089 |
| es | 0.042 | 0.035 | 0.051 | 0.041 |
| it | 0.041 | 0.032 | 0.044 | 0.034 |
| pt-br | 0.056 | 0.046 | 0.067 | 0.053 |
| ru | 0.084 | 0.068 | 0.112 | 0.087 |
| ar | 0.143 | 0.162 | 0.131 | 0.101 |
| zh* | 0.187 | 0.136 | 0.235 | 0.203 |
| AVG | 0.090 | 0.075 | 0.108 | 0.085 |

*Table 7 下半部分：FLEURS ASR，WER 越低越好，带 * 的是 CER。相对 Gemma 3n 同尺寸，E2B 转写提升 17%，E4B 提升 12%。*

平均确实更好，但不是每一项都更好。**阿拉伯语退步明显**：E2B 从 0.131 升到 0.143，E4B 从 0.101 升到 0.162。CJK 则进步很大：E2B 的日语 CER 0.163→0.107、中文 0.235→0.187、韩语 0.101→0.066；E4B 的日语 0.111→0.078、中文 0.203→0.136、韩语 0.073→0.053。论文只报了 AVG 的相对提升，没有解释阿拉伯语为什么退步。

12B 的音频成绩（Table 8）值得单独看，因为它没有编码器：

| 语言 | WER | 语言 | WER |
|---|---|---|---|
| en | 0.063 | es | 0.038 |
| ko* | 0.057 | it | 0.030 |
| ja* | 0.080 | pt-br | 0.047 |
| de | 0.053 | ru | 0.068 |
| fr | 0.081 | ar | 0.070 |

*Table 8 上半部分：12B 的 FLEURS ASR；带 * 的是 CER。*

| 方向 | ja | de | fr | es | it | ru |
|---|---|---|---|---|---|---|
| CoVoST BLEU | 26.4 | 41.9 | 42.5 | 44.6 | 43.3 | 50.5 |

*Table 8 下半部分：12B 的 CoVoST XX→EN。12B 在阿拉伯语上明显好于 E4B（0.070 vs 0.162），其他语言与 E4B 接近或略好。*

12B 的“无编码器”音频在支持语言上做到了“competitive”，这是这份报告里最硬的一个架构证据：**至少音频侧，去掉 305M 编码器没有造成明显损失。** 但它只覆盖 10 种 ASR 语言和 6 种翻译方向，不能外推到所有语言；论文也没有给“12B encoder-free vs 12B encoder-based”的对照。

### 11.3 长上下文：128K 很稳，256K 开始分化

Table 9 是 without thinking 的长上下文成绩。为了在手机上可读，把模型放到行、基准放到列：

| 模型 | RULER 32k | RULER 128k | LOFT 128k | Graph | MTOB E→K 128k | MTOB K→E 128k |
|---|---|---|---|---|---|---|
| 31B | 96.8 | 96.4 | 79.5 | 82.3 | 52.9 | 48.6 |
| 26B-A4B | 97.3 | 89.8 | 66.3 | 72.6 | 50.0 | 45.0 |
| 12B | 96.4 | 91.2 | 66.4 | 71.0 | 45.1 | 37.3 |
| E4B | 95.2 | 86.6 | 58.5 | 50.9 | 37.8 | 34.6 |
| E2B | 83.0 | 70.4 | 50.5 | 4.1 | 15.4 | 28.2 |
| Gemma 3 27B | 91.1 | 66.0 | 8.6 | 32.8 | 41.0 | 31.2 |

*Table 9：without thinking。RULER 是准确率，LOFT 是 Recall@k，Graph 是 GraphWalks F1，MTOB 是 chrF；E→K = eng→kgv，K→E = kgv→eng；全部越高越好。*

RULER 的 32k→128k 衰减很能说明问题：

- 31B：96.8 → 96.4，几乎不掉；
- 26B-A4B：97.3 → 89.8；
- 12B：96.4 → 91.2；
- E4B：95.2 → 86.6；
- E2B：83.0 → 70.4；
- Gemma 3 27B：91.1 → 66.0。

31B 的长上下文是这代最扎实的进步：128K 下只掉 0.4 分，而 Gemma 3 27B 掉了 25.1 分。E4B 也明显好于 Gemma 3 27B（86.6 vs 66.0），但 E2B 的绝对值和衰减都弱，**长上下文不是“全系都强”**。

MTOB 的 ~256K Full book 更能看出边界：

| 模型 | E→K 128k | E→K 256k | K→E 128k | K→E 256k |
|---|---|---|---|---|
| 31B | 52.9 | 54.3 | 48.6 | 46.2 |
| 26B-A4B | 50.0 | 48.9 | 45.0 | 42.7 |
| 12B | 45.1 | 41.9 | 37.3 | 32.9 |

*Table 9 的 MTOB 部分：E→K = eng→kgv，K→E = kgv→eng；只有 31B 在 E→K 上从 128K 到 256K 还略有提升，其余型号、其余方向都在退化。*

所以，“支持 256K”和“256K 上同样好”仍然是两件事。论文没有在正文写一个统一的最大上下文数字，只在 MTOB 里出现 ~256K；**不要把它概括成“全系 256K 无损”**。如果应用依赖长文档检索，31B 是唯一在 128K 还接近满分的档位；E2B 的 GraphWalks 只有 4.1，基本不适合图结构长上下文。

## 12 | 安全与责任：只有定性结论

Gemma 4 的安全章节和 Gemma 3 结构相似，但更短：

- **治理**：与内部安全和 Responsible AI 团队合作；发布前评估 LLM 持续演变的风险；遵守 Frontier Safety Framework；
- **政策**：CSAM 与剥削、危险内容（自杀、现实伤害指导）、露骨性内容、仇恨言论、骚扰；
- **训练时缓解**：输入数据预处理与清洗；训练数据过滤个人信息和敏感数据；后训练评测 + 训练时缓解；
- **评测**：自动 + 人工；所有测试**不加安全过滤器**，以评估模型固有行为；论文声称文本到文本、图像到文本、所有尺寸都“minimal policy violations”，且相对 Gemma 3/3n 在每个内容安全类别都有“major improvements”，同时不公正拒绝率低；
- **伦理**：偏见与公平、错误信息与滥用、隐私；建议开发者做持续监控、去偏、遵守本地隐私法规。

问题在于：**这一章没有一个数字。** 没有红队通过率、没有 CBRN 评测、没有 unjustified refusal 的具体比例、没有分语言的偏见评测。Gemma 3 至少给了 CBRN 的定性结论和 ShieldGemma 2；Gemma 4 连这些都没有。对部署者来说，这一章只能当“政策声明”，不能当“安全证据”。

## 13 | 这份报告没回答的问题

把缺口集中列出来，方便你判断这篇论文的可信边界：

1. **预训练 token 数**：五个尺寸一个都没给。无法判断 31B 是“训练更久”还是“数据更好”，也无法复现 scaling；
2. **数据配比与质量过滤细节**：只说“web docs、code、images、audio”，没有比例、没有来源、没有质量重加权；
3. **总训练算力**：没有 GPU/TPU 小时，也没有每尺寸的 compute；
4. **架构细节**：没有层数、d_model、头数、FFN 维度、GQA 分组；没有局部窗口大小；
5. **“Einsums”列的定义**：Table 1 用了一个没有解释的列名；参数账只能靠加总反推；
6. **thinking mode 的配方**：SFT 还是 RL？奖励是什么？trace 多长？没有说；
7. **thinking on/off 对照**：Table 5 全 thinking、Table 9 全 non-thinking，没有同任务同模型的对照；
8. **后训练 RL 细节**：只说“similar to Gemma 3”，没有 DPO/RLHF/RLVR 的具体配置；
9. **MTP 加速比**：没有接受率、没有 draft 长度、没有端到端延迟；只有“similar acceptance rate”一句；
10. **量化精度**：Table 3 只有内存，没有 QAT 后的 benchmark 掉点；
11. **安全数字**：没有红队、CBRN、偏见、拒绝率的具体数据；
12. **最大上下文**：正文没有统一口径，只在 MTOB 出现 ~256K；
13. **12B encoder-free 的对照**：没有同尺寸 encoder-based 12B，无法隔离架构贡献；
14. **PLA 的存储**：per-layer embeddings 的精度、是否常驻、量化格式都没说；
15. **局部窗口**：Gemma 3 是 1,024，Gemma 4 没给；不能直接沿用。

还有几处内部不一致或表述过宽：

- §3 写 IT 以 `<turn|>` 结束，Table 11 写 `<|turn>`；
- 摘要说“improved vision and audio encoders for all model sizes”，但 26B-A4B/31B 没有音频，12B 没有编码器；
- 4.5B effective 按 Table 1 加总是 4.61B；3.8B active 按 2,800M + 740M 是 3.54B；
- “E4B equaling or outperforming Gemma 3 27B on all evals”与 InfographicVQA 70.0 vs 70.6 矛盾；
- “E2B roughly matches Gemma 3 27B”是选择性的：知识、多语言、airline agent 仍输；
- 12B 是唯一用 TPUv4 的型号，芯片数还最多，论文没有解释；
- 数据截止 2025-01，发布 2026-06，知识截止比发布早约 17 个月。

这些不一定是错误，很多只是“技术报告不展开”。但读的时候要知道：**这篇报告的强度在“产品线 + 成绩单”，不在“可复现的配方”。**

## 14 | 结论：三笔账与三个赌注

Gemma 4 值得记住的是三笔账。

**第一笔是参数账。** E2B/E4B 用 per-layer embeddings 把 effective 参数压到 2.3B/4.5B，总参数仍有 5B/8B；26B-A4B 用 MoE 把 active 参数压到 3.8B，总参数 26B；12B/31B 是 dense。名字口径直接决定内存：E2B 的 4.6GB bf16 按 2 字节反推只对应 effective，PLE 还没算；26B-A4B 的 2.8GB 只是 active，全部专家仍要 16.2GB。**不看口径谈“小模型”，很容易把部署算错。**

**第二笔是内存账。** QAT 把 31B 从 64.0GB 压到 19.2GB，12B 从 24.0GB 压到 7.65GB，E4B 从 9.0GB 压到 2.3GB；int8 KV 再加 0.05–1.10GB。31B 加 KV 约 20.3GB，理论上能进 24GB 卡；12B 约 7.9GB，是单卡多模态的甜点。代价是论文没有给量化后的精度，QAT 的“minimal impact”需要自己验证。

**第三笔是计算账。** 4:1/5:1 局部/全局、p-RoPE、global 层 K=V、KV 共享，合计把 global KV 最多降 37.5%；MTP drafter 用 4 层 Transformer + cluster top-k 做投机解码，把 draft 的最终矩阵乘法从 \(d \times 262,000\) 降到 \(d \times 4,096\)。但 MTP 的加速比没有实测，计算账只算了一半。

三个赌注也很清楚。

**赌注一：12B 的 encoder-free。** 这是这代最大胆的架构选择：视觉不要 550M ViT，音频不要 305M USM，原始 patch 和 40ms 波形直接进 LLM。音频侧的证据很硬：12B 在支持语言上做到了与编码器模型竞争；视觉侧则明显更吃 token 预算，280 tokens 下文档任务掉得很厉害。**它不是“编码器无用”，而是“把编码器的活交给 LLM，前提是给够 token”。**

**赌注二：thinking mode。** Gemma 4 把 reasoning trace 做成了产品能力，AIME、Codeforces、GPQA 的数字因此非常漂亮；但论文没有给 thinking 的配方，也没有 on/off 对照。**你看到的是“thinking 后的 Gemma 4”，不是“Gemma 4 本身”。** 如果应用不能接受长 trace 的延迟和成本，这些数字不能直接搬。

**赌注三：dense + MoE 的双产品线。** 31B 是 dense 旗舰，26B-A4B 是高吞吐 MoE；31B 在 Arena 上只比 26B-A4B 高 13 分，但 dense 的部署更简单、延迟更可预测。论文没有给两者的吞吐/延迟对比，选型只能靠自己的硬件和 batch 实测。

放回 2026 年的开放模型格局：31B 是 Arena 上最强的 dense open model，1451 分，离 DeepSeek V4 Pro 只差 7 分；26B-A4B 1438 分，用 3.8B active 参数挤进前 65；Gemma 3 27B 已经掉到 157 名。**Gemma 4 的真正意义不是“又一个小模型”，而是把多模态、thinking、量化、投机解码打包进一条从 0.8GB 到 19.2GB 的产品线，并且换成 Apache 2.0。** 对端侧开发者，这是目前最容易落地的一代；对研究者，这份 17 页的报告留下的问题，比它回答的还多。

## 参考文献

1. Gemma Team. Gemma 4 Technical Report. arXiv:2607.02770v2, 2026.
2. Gemma Team. Gemma: Open Models Based on Gemini Research and Technology. arXiv:2403.08295, 2024a.
3. Gemma Team. Gemma 2: Improving Open Language Models at a Practical Size. arXiv:2408.00118, 2024b.
4. Gemma Team. Gemma 3 Technical Report. arXiv:2503.19786, 2025a.
5. Gemma Team. Gemma 3n. Google DeepMind, 2025b.
6. Gemini Team. Gemini 2.5: Pushing the Frontier with Advanced Reasoning, Multimodality, Long Context, and Next Generation Agentic Capabilities. arXiv:2507.06261, 2025.
7. Vaswani et al. Attention Is All You Need. NeurIPS, 2017.
8. Zhang and Sennrich. Root Mean Square Layer Normalization. NeurIPS, 2019.
9. Henry et al. Query-Key Normalization for Transformers. Findings of EMNLP, 2020.
10. Barbero et al. Round and Round We Go! What Makes Rotary Positional Encodings Useful? ICLR, 2025.
11. Shazeer. Fast Transformer Decoding: One Write-Head Is All You Need. arXiv:1911.02150, 2019.
12. Kayyam, Gopal, and Lewis. Do Transformers Need Three Projections? Systematic Study of QKV Variants. arXiv:2606.04032, 2026.
13. Dosovitskiy et al. An Image Is Worth 16x16 Words: Transformers for Image Recognition at Scale. ICLR, 2021.
14. Heo et al. Rotary Position Embedding for Vision Transformer. ECCV, 2024.
15. Ba, Kiros, and Hinton. Layer Normalization. arXiv:1607.06450, 2016.
16. Kudo and Richardson. SentencePiece: A Simple and Language Independent Subword Tokenizer and Detokenizer for Neural Text Processing. EMNLP, 2018.
17. Jacob et al. Quantization and Training of Neural Networks for Efficient Integer-Arithmetic-Only Inference. CVPR, 2018.
18. Jacobs et al. Adaptive Mixtures of Local Experts. Neural Computation, 1991.
19. Ren et al. Zero-Offload: Democratizing Billion-Scale Model Training. USENIX ATC, 2021.
20. Barham et al. Pathways: Asynchronous Distributed Dataflow for ML. MLSys, 2022.
21. Roberts et al. Scaling Up Models and Data with t5x and seqio. JMLR, 2023.
22. Xu et al. GSPMD: General and Scalable Parallelization for ML Computation Graphs. arXiv:2105.04663, 2021.
23. XLA. XLA: Optimizing Compiler for TensorFlow. 2019.
24. Leviathan, Kalman, and Matias. Fast Inference from Transformers via Speculative Decoding. ICML, 2023.
25. Li et al. EAGLE: Speculative Sampling Requires Rethinking Feature Uncertainty. ICML, 2024.
26. Gulati et al. Conformer: Convolution-augmented Transformer for Speech Recognition. arXiv:2005.08100, 2020.
27. Zhang et al. Google USM: Scaling Automatic Speech Recognition Beyond 100 Languages. arXiv:2303.01037, 2023.
28. Conneau et al. FLEURS: Few-shot Learning Evaluation of Universal Representations of Speech. SLT, 2023.
29. Wang et al. CoVoST: A Diverse Multilingual Speech-to-Text Translation Corpus. LREC, 2020.
30. Chiang et al. Chatbot Arena: An Open Platform for Evaluating LLMs by Human Preference. 2024.
31. Jain et al. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. ICLR, 2025.
32. Tian et al. SciCode: A Research Coding Benchmark Curated by Scientists. NeurIPS, 2024.
33. Rein et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
34. Kazemi et al. Big-Bench Extra Hard. arXiv:2502.19187, 2025.
35. Phan et al. Humanity's Last Exam. arXiv:2501.14249, 2025.
36. Pyatkin et al. Generalizing Verifiable Instruction Following. NeurIPS, 2026.
37. Wang et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. NeurIPS, 2024b.
38. Hsieh et al. RULER: What's the Real Context Size of Your Long-Context Language Models? arXiv:2404.06654, 2024.
39. Lee et al. Can Long-Context Language Models Subsume Retrieval, RAG, SQL, and More? arXiv:2406.13121, 2024.
40. OpenAI. GraphWalks Dataset. 2025.
41. Tanzer et al. A Benchmark for Learning to Translate a New Language from One Grammar Book. ICLR, 2024.
42. Vodrahalli et al. Michelangelo: Long Context Evaluations Beyond Haystacks via Latent Structure Queries. arXiv:2409.12640, 2024.
43. Mathew et al. InfographicVQA. WACV, 2022.
44. Wang et al. MathVista: Evaluating Mathematical Reasoning of Foundation Models in Visual Contexts. NeurIPS, 2024a.
45. Xue et al. MMMU-Pro: A More Robust Multi-Discipline Multimodal Understanding Benchmark. arXiv:2409.02813, 2024.
46. Zuo et al. MedXpertQA: Benchmarking Expert-Level Medical Reasoning and Understanding. arXiv:2501.18362, 2025.
47. Ouyang et al. OmniDocBench: Benchmarking Diverse PDF Document Parsing with Comprehensive Annotations. CVPR, 2025.
48. Merrill et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
49. Barres et al. τ²-Bench: Evaluating Conversational Agents in a Dual-Control Environment. 2025.
50. Weidinger et al. Ethical and Social Risks of Harm from Language Models. arXiv:2112.04359, 2021.
51. Google DeepMind. Introducing the Frontier Safety Framework. 2024.
52. OpenAI. OpenAI o1 System Card. arXiv:2412.16720, 2024.
53. Team et al. Kimi k2.5: Visual Agentic Intelligence. arXiv:2602.02276, 2026.
54. Qwen Team. Qwen3.5-Omni Technical Report. arXiv:2604.15804, 2026.
55. Zeng et al. GLM-5: From Vibe Coding to Agentic Engineering. arXiv:2602.15763, 2026.
56. Xiao et al. MiMo-V2-Flash Technical Report. arXiv:2601.02780, 2026.
57. Xu et al. DeepSeek-V4: Towards Highly Efficient Million-Token Context Intelligence. arXiv:2606.19348, 2026.
58. Zhou et al. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
