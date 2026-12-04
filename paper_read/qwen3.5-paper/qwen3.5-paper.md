# Qwen3.5 精读：397B-A17B、3:1 混合注意力与原生多模态

> 逐节拆解 Qwen3.5 的官方一手材料：发布博客、8 张模型卡，以及唯一一篇正式论文《Qwen3.5-Omni Technical Report》
>
> 适合读者：用过 Qwen3.5，想知道 397B-A17B 为什么快、3:1 混合注意力怎么排、201 种语言和 1M 上下文有多少水分、以及这代模型到底强在哪的人

2026 年 2 月 15 日，阿里 Qwen 团队发布 Qwen3.5，第一个开放权重是 397B-A17B。2 月 24 日补上 122B-A10B、35B-A3B、27B，3 月 2 日再补 9B、4B、2B、0.8B。八个尺寸全部 Apache 2.0，全部带视觉编码器，原生上下文 262,144；大尺寸可以靠 YaRN 外推到 1,010,000，2B 和 0.8B 只标了原生 262,144。

这代最直观的变化有三条：注意力从 Qwen3 的标准注意力换成 Qwen3-Next 的 3:1 混合注意力——75% 层用 Gated DeltaNet 线性注意力，25% 层保留门控全注意力；MoE 做得更稀疏，397B 总参数只激活 17B；语言从 119 种扩到 201 种，词表从 15 万扩到约 25 万。

但真要“精读论文”，先得说清一件事：截至 2026 年 12 月 3 日，Qwen3.5 没有单独发布 arXiv 技术报告。

官方在发布博客里写的是“更广泛的 scaling 结果会在即将发布的技术报告里详述”，但这份报告一直没有出现。Qwen 团队自己发布的、以 Qwen3.5 为标题的技术报告只有一篇——《Qwen3.5-Omni Technical Report》，2026 年 4 月 21 日提交，讲的是 Omni 全模态版本，不是主模型。一些后续论文在参考文献里写“Qwen3.5 Technical Report”，点进去却是博客或 Hugging Face 模型卡；甚至有一篇 2026 年的论文明确写道：“Qwen3.5 开源模型系列已发布，但没有单独的技术报告。”（XekRung Technical Report, arXiv:2605.00072）

所以这篇精读的做法是：把官方发布博客、8 张模型卡和 Omni 技术报告当作“论文”来读，每个关键数字标注出处；属于 Omni 的结论，明确标成 Omni；属于 Qwen3-Next 继承来的设计，明确标成继承。这样既不把博客当论文，也不把 Omni 当主模型。

## 00 | 速览：一页纸的 Qwen3.5

| 项目 | 内容 |
|---|---|
| 发布节奏 | 2026-02-15 博客；02-16 397B-A17B；02-24 中尺寸；03-02 小尺寸 |
| 模型家族 | 397B-A17B、122B-A10B、35B-A3B、27B、9B、4B、2B、0.8B |
| 架构 | 3:1 Gated DeltaNet + 门控全注意力；稀疏 MoE；多步 MTP |
| 多模态 | 文本 / 图像 / 视频早期融合；全部型号带视觉编码器 |
| 语言与词表 | 201 种语言和方言；词表 248,320（约 25 万） |
| 上下文 | 原生 262,144；YaRN ×4 外推到 1,010,000 |
| 后训练 | 官方只给方向：RL 任务与环境规模化到百万级 agent |
| 许可 | 八个尺寸全部 Apache 2.0 |
| 正式论文 | 主模型没有；Omni 有，arXiv:2604.15804 |

一句话结论：

**Qwen3.5 的核心不是“把参数做得更大”，而是把 Qwen3-Next 的高效架构推成主线：用 3:1 混合注意力把长上下文解码成本压下来，用更稀疏的 MoE 把总参数和激活参数拉开，再用原生多模态和 201 种语言扩大覆盖面。它是一代“系统效率”旗舰，不是一代“全面刷榜”旗舰。**

五个关键数字：

- 397B 总参数、17B 激活，激活比例 4.3%；
- 32K / 256K 上下文下，解码吞吐是 Qwen3-Max 的 8.6 倍 / 19.0 倍；
- 对 Qwen3-235B-A22B，同一口径是 3.5 倍 / 7.2 倍；
- 原生 262,144 上下文，YaRN 因子 4 换到 1,010,000；
- 旗舰在 IFBench 76.5、MultiChallenge 67.6、MathVision 88.6、OCRBench 93.1 上领先；在 HLE 28.7、LiveCodeBench v6 83.6、SWE-bench Verified 76.4 上落后。

![Qwen3.5 的八个尺寸与两条产品线](images/fig01-family.png)

*图 1：Qwen3.5 用 3 个 MoE 和 5 个稠密模型覆盖 0.8B–397B；397B 只激活 17B，35B-A3B 只激活 3B，稀疏度是这代最核心的变量。*

## 01 | 模型家族：3 个 MoE + 5 个稠密

Qwen3.5 不是“一个模型”，而是一个从端侧到云端的完整梯队。八个尺寸可以分成两条线：3 个 MoE 和 5 个稠密。

| 模型 | 总参数 / 激活参数 | 结构（层数 · 专家或 FFN） |
|---|---|---|
| Qwen3.5-397B-A17B | 397B / 17B | 60 层 · 512 专家，10 路由 + 1 共享 |
| Qwen3.5-122B-A10B | 122B / 10B | 48 层 · 256 专家，8 路由 + 1 共享 |
| Qwen3.5-35B-A3B | 35B / 3B | 40 层 · 256 专家，8 路由 + 1 共享 |
| Qwen3.5-27B | 27B 稠密 | 64 层 · FFN 17,408 |
| Qwen3.5-9B | 9B 稠密 | 32 层 · FFN 12,288 |
| Qwen3.5-4B | 4B 稠密 | 32 层 · FFN 9,216，词嵌入绑定 |
| Qwen3.5-2B | 2B 稠密 | 24 层 · FFN 6,144，词嵌入绑定 |
| Qwen3.5-0.8B | 0.8B 稠密 | 24 层 · FFN 3,584，词嵌入绑定 |

发布时间线也值得单独看，因为它决定了“你读到的是哪一代”：

| 日期 | 事件 |
|---|---|
| 2026-02-15 | 发布博客《Qwen3.5: Towards Native Multimodal Agents》 |
| 2026-02-16 | 397B-A17B 开放权重 |
| 2026-02-24 | 122B-A10B、35B-A3B、27B 开放权重 |
| 2026-03-02 | 9B、4B、2B、0.8B 开放权重 |
| 2026-04-21 | 《Qwen3.5-Omni Technical Report》提交 arXiv |
| 2026-08 | Qwen3.6 / Qwen3.8 接棒，Qwen3.8-2.4T-A95B 开放 |

三个 MoE 的激活比例分别是 4.3%、8.2%、8.6%。作为对照，Qwen3-235B-A22B 是 9.4%，Qwen3-Next-80B-A3B 是 3.8%。Qwen3.5 把“总参数”和“每 token 计算量”拉得更开：显存里躺的是 397B 权重，算力和 KV 读写大致按 17B 的稀疏激活走。这不是“17B 模型能塞进单卡”的意思，397B 的权重和专家路由开销仍然真实存在；模型卡给的部署示例是 8 卡张量并行跑 262K 上下文。

稠密模型这边有一个容易看错的点：27B 的层数（64 层）比 35B-A3B（40 层）还多，隐藏维度也更大（5,120 对 2,048）。原因是 MoE 把参数集中在专家里，单层 FFN 很窄；稠密模型只能靠层数和宽度堆容量。所以“35B 比 27B 大”只在总参数上成立，单层结构和推理形态并不一样。

八个尺寸全部 Apache 2.0，全部是“Causal Language Model with Vision Encoder”。注意这个措辞：官方说的是“带视觉编码器的因果语言模型”，不是“无编码器的原生多模态”。博客里的“native multimodal”指的是**训练阶段早期融合文本和视觉 token**，不是把视觉编码器也去掉。这是两个不同的“原生”，读的时候要分开。

发布节奏也值得记一笔。Qwen3.5 先放旗舰，再放中尺寸，最后放端侧；到 2026 年 8 月，Qwen3.6 和 Qwen3.8 已经接上，Qwen3.8-2.4T-A95B 把“Qwen-Max 级”模型也开放了权重。Qwen3.5 更像这条线的“架构奠基版”，而不是最终形态。买模型、做选型时，要把这个迭代速度算进去。

## 02 | 架构：为什么是 3:1，而不是全线性或全注意力

Qwen3.5 的架构不是从零发明的，它直接继承 Qwen3-Next。Qwen3-Next 在 2025 年 9 月发布时就写明：“我们会继续打磨这套架构，用来开发 Qwen3.5。”所以读 Qwen3.5 的架构，必须把 Qwen3-Next 的博客一起读。

Qwen3-Next 给出的动机很直白：

- 纯线性注意力快，但“回忆”能力弱，长上下文里容易丢细节；
- 纯标准注意力贵，解码时 KV cache 随序列线性增长，长上下文 I/O 吃不消；
- 把两者按 3:1 混起来，75% 的层用 Gated DeltaNet，25% 的层保留门控全注意力，实验里比任何单一结构都好。

Qwen3.5 把这套比例原样放大。397B 的层布局是：

`15 × (3 × (Gated DeltaNet → MoE) → 1 × (Gated Attention → MoE))`

也就是 15 个四层块，每块前 3 层是 Gated DeltaNet + MoE，第 4 层是门控全注意力 + MoE；总共 60 层，其中 45 层线性注意力、15 层全注意力。35B-A3B 是 10 个块、40 层，30 层线性 + 10 层全注意力；122B-A10B 是 12 个块、48 层；27B 稠密是 16 个块、64 层，把 MoE 换成 FFN。

| 尺寸 | 层布局 | 线性 / 全注意力层数 |
|---|---|---|
| 397B-A17B | 15 × (3 × GDN → 1 × Gated Attention) | 45 / 15 |
| 122B-A10B | 12 × (3 × GDN → 1 × Gated Attention) | 36 / 12 |
| 35B-A3B | 10 × (3 × GDN → 1 × Gated Attention) | 30 / 10 |
| 27B | 16 × (3 × GDN → 1 × Gated Attention) | 48 / 16 |
| 9B / 4B | 8 × (3 × GDN → 1 × Gated Attention) | 24 / 8 |
| 2B / 0.8B | 6 × (3 × GDN → 1 × Gated Attention) | 18 / 6 |

头数和头维也按尺寸分档：

| 尺寸 | GDN 头（V / QK） | 全注意力头（Q / KV） |
|---|---|---|
| 397B / 122B | 64 / 16 | 32 / 2 |
| 35B | 32 / 16 | 16 / 2 |
| 27B | 48 / 16 | 24 / 4 |
| 9B / 4B | 32 / 16 | 16 / 4 |
| 2B / 0.8B | 16 / 16 | 8 / 2 |

所有尺寸的 GDN 头维都是 128，全注意力头维都是 256。注意全注意力的 KV 头只有 2 或 4 个，而 Q 头有 8–32 个，这是典型的 GQA：KV cache 压得很小，解码时读的 KV 少；头维从 128 提到 256，用更大的单头容量补回表达能力。GDN 这边多数尺寸的 V 头多于 QK 头，也是为了在固定状态里塞下更多通道。

Gated DeltaNet 是什么？可以把它理解成一种带“增量规则”和门控的线性注意力：它不保存随序列增长的 KV cache，而是把历史压进一个固定大小的循环状态；每来一个新 token，用 delta 规则更新状态，再用门控决定写多少、留多少。好处是解码时每 token 的计算和显存开销基本恒定，长上下文不会越跑越慢；代价是状态容量有限，精确回忆不如全注意力。

所以 3:1 不是“线性注意力全面替代全注意力”，而是“用 75% 的层换效率，用 25% 的层保召回”。Qwen3-Next 的 RULER 结果支持这个取舍：80B-A3B 在 256K 内能打过层数更多的 Qwen3-235B-A22B。公开材料里没有重新给 3:1 做消融，这个比例是继承来的；读的时候要知道，这是“Qwen3-Next 的实验结论”，不是“Qwen3.5 重新验证过的结论”。

全注意力层还有几处配套改动，同样来自 Qwen3-Next：

| 改动 | 做法 | 目的 |
|---|---|---|
| 输出门控 | 对注意力输出加 gate | 缓解低秩问题，压住 Attention Sink |
| 加大头维 | 每头从 128 提到 256 | 提高单头表达能力 |
| 部分 RoPE | 只对前 25% 维度加旋转位置编码 | 改善长度外推 |
| Zero-Centered RMSNorm | 归一化零中心化，并对 norm 权重做 weight decay | 防止 norm 权重无界增长 |
| 路由初始化归一化 | MoE 路由参数初始化时归一化 | 训练早期专家选择更均衡 |

MoE 这边，Qwen3.5 比 Qwen3 更稀疏。Qwen3 的 235B 是 128 专家、8 路由；Qwen3.5 的 397B 是 512 专家、10 路由 + 1 共享，35B/122B 是 256 专家、8 路由 + 1 共享。共享专家始终激活，负责兜住通用能力；路由专家按 token 选择，负责 specialization。Qwen3-Next 的结论是：在全局负载均衡下，固定激活专家数、增加总专家数，训练 loss 会稳定下降。Qwen3.5 把这个结论推到了 512 专家。

| 模型 | 专家（总数 / 激活） | 专家中间维 |
|---|---|---|
| 397B-A17B | 512 / 10 路由 + 1 共享 | 1,024 |
| 122B-A10B | 256 / 8 路由 + 1 共享 | 1,024 |
| 35B-A3B | 256 / 8 路由 + 1 共享 | 512 |

专家中间维只有 512–1,024，比稠密模型的 FFN（3,584–17,408）窄得多。这是细粒度专家的典型做法：单个专家小、专家数量多，路由可以组合出更细的能力；代价是路由和通信开销更高，训练时要做负载均衡，推理时要处理专家并行的通信。

MTP 也保留了。八个尺寸的模型卡都写着“MTP: trained with multi-steps”。MTP 不只是训练辅助：它自带一个多 token 预测头，推理时可以当投机解码的 draft 用，而且多步训练让 draft 和主模型的行为更一致，接受率更高。对 397B 这种大模型，投机解码的收益直接体现在吞吐上。

词表和视觉编码器是两个容易被忽略的变量。词表从 Qwen3 的 151,669 扩到 248,320（约 25 万），官方说大多数语言的编码 / 解码效率提升 10–60%。视觉编码器方面，主模型卡只写“Vision Encoder”，没有给型号；Omni 技术报告的表 1 写的是 SigLIP2，并明确说“视觉编码器沿用 Qwen3.5”。所以可以合理推断主模型也是 SigLIP2，但这是从 Omni 论文反推的，不是主模型卡的直接声明。

![Qwen3.5 的 3:1 混合层与 MoE](images/fig02-architecture.png)

*图 2：每 4 层构成一个块，前 3 层是 Gated DeltaNet，第 4 层是门控全注意力；MoE 版本在每层后接 512 或 256 个专家。3:1 的取舍是“75% 层换效率，25% 层保召回”。*

## 03 | 预训练：力量、效率、覆盖三条线

Qwen3.5 的预训练，官方用三个词概括：Power、Efficiency、Versatility。

**Power（力量）**：相比 Qwen3，训练了“显著更大规模”的视觉-文本 token，中文 / 英文、多语言、STEM、推理数据都做了更严格的过滤。官方给的结论是：397B-A17B 的基座可以匹配“超过 1T 参数”的 Qwen3-Max-Base。注意这是基座对基座，不是后训练对后训练；Qwen3-Max-Thinking 是另一个量级的东西，不能混着比。

**Efficiency（效率）**：这是这代最硬的数字。在 32K / 256K 上下文下，397B-A17B 的解码吞吐分别是 Qwen3-Max 的 8.6 倍 / 19.0 倍，官方称“性能可比”；对 Qwen3-235B-A22B，同一口径是 3.5 倍 / 7.2 倍。吞吐优势随上下文变长而扩大，这正是 3:1 混合注意力想要的效果：上下文越长，全注意力的 KV cache I/O 越贵，线性层的固定状态越划算。

**Versatility（覆盖）**：原生多模态，文本和视觉早期融合，视觉 / STEM / 视频数据扩容；语言从 119 种扩到 201 种；词表从 15 万扩到 25 万，大多数语言编码 / 解码效率提升 10–60%。

数据规模是这节最大的空白。官方没有给 Qwen3.5 的预训练 token 总数，也没有给数据来源比例。能查到的只有两处间接信息：

- 博客在 FP8 段落写“稳定扩展到数十万亿 token”（tens of trillions），说明训练量至少是 10T 量级，但不是一个精确数字；
- Omni 技术报告的 S2 阶段给了 4T token 的多模态配比：文本 0.92T、音频 1.99T、图像 0.95T、视频 0.14T、视频-音频 0.29T。这是 Omni 的配比，不是主模型的配比。

所以任何“Qwen3.5 用了多少 T token”的精确说法，目前都只能是猜测。对比 Qwen3 的 36T、Qwen2.5 的 18T，Qwen3.5 只肯说“数十万亿”，这本身就是一个透明度信号。

基座评测倒是给了完整表格。397B-Base 对 Qwen3-235B-A22B、GLM-4.5-355B-A32B、DeepSeek-V3.2-671B-A37B、K2-1T-A32B：

| 基准 | Qwen3.5-397B-Base | 最强对照 |
|---|---|---|
| MMLU / MMLU-Pro | 88.61 / 76.01 | DeepSeek 88.11；Qwen3 67.73 |
| SuperGPQA | 57.96 | K2 44.86；Qwen3 42.84 |
| MMMLU / INCLUDE | 85.82 / 79.27 | DeepSeek 83.20 / 76.52 |
| BBH / GPQA | 90.98 / 54.64 | K2 89.11；Qwen3 47.47 |
| MATH / GSM8K | 74.14 / 93.71 | Qwen3 71.84 / 91.17 |
| EvalPlus / MultiPL-E | 79.32 / 79.39 | Qwen3 77.60 / 65.94 |
| SWE-agentless / CRUX-O | 43.26 / 82.38 | DeepSeek 34.67；Qwen3 78.88 |

这张表的读法是：397B-Base 用 17B 激活，和 671B 总参数 / 37B 激活的 DeepSeek-V3.2、1T 总参数 / 32B 激活的 K2 比，在知识、多语言、数学、代码上大多领先；C-Eval 是 91.82，和 Qwen3-235B 打平，没有拉开。基座分数不含后训练，不能和聊天模型混用；这张表只能说明“预训练打底”的水平。

![Qwen3.5 的预训练三条线与训练基础设施](images/fig03-training.png)

*图 3：预训练同时押注力量、效率、覆盖；基础设施用异构并行 + FP8 + 异步 RL 把多模态训练吞吐拉到接近纯文本基线。*

## 04 | 基础设施：把多模态训练做到“接近纯文本”

这代模型的效率不只来自注意力，还来自训练系统。官方给了三组数字：

| 技术 | 做法 | 收益 |
|---|---|---|
| 异构并行 | 视觉和语言解耦并行策略，利用稀疏激活做跨组件重叠 | 混合文本-图像-视频吞吐接近纯文本基线的 100% |
| 原生 FP8 | 激活、MoE 路由、GEMM 用低精度，敏感层运行时保留 BF16 | 激活显存约降 50%，速度提升 >10% |
| 异步 RL | 训练-推理完全分离，动态负载均衡、细粒度容错 | 端到端 3–5 倍加速 |

异步 RL 框架的细节值得展开，因为它是“百万级 agent 环境”说法的支撑：训练和推理拆成两个集群，rollout 由推理侧生成，训练侧消费；用 FP8 端到端、rollout router replay、投机解码、多轮 rollout 锁来提升吞吐和一致性；系统-算法协同设计来约束梯度陈旧度、缓解数据偏斜。官方说这套框架原生支持 agentic 工作流，能容纳百万级 agent scaffold 和环境，并带来 3–5 倍端到端加速。

但要清楚：这些是“系统吞吐”数字，不是“模型能力”数字。训练吞吐接近纯文本基线，不等于多模态能力接近纯文本；3–5 倍加速，也不等于同样倍数更便宜。官方没有给 GPU 数、总卡时、集群规模，所以无法复算单位 token 成本。这是这篇“论文”另一个明显的空白。

## 05 | 后训练：官方只给了方向，没给流水线

Qwen3 的技术报告把后训练拆成四阶段：长 CoT 冷启动、推理 RL、思考 / 非思考融合、通用 RL，每一步都有数据量、算法和消融。Qwen3.5 没有这份报告，所以后训练部分是整篇精读里信息最少的一块。

官方明确给出的只有三件事：

1. **RL 规模化**：相比 Qwen3，Qwen3.5 的后训练提升主要来自“尽可能扩展所有能想到的 RL 任务和环境”；重点是提高环境的难度和泛化性，而不是针对特定 benchmark 调参。
2. **百万级 agent 环境**：RL 环境规模到百万级 agent scaffold，任务分布逐步变难，用来提升真实场景的适应性。
3. **三种交互模式**：Qwen Chat 提供 Auto、Thinking、Fast 三档；Auto 会自适应思考并调用搜索 / 代码解释器，Thinking 深度思考，Fast 不花 token 思考。

API 侧的开关是 `enable_thinking` 和 `enable_search`。模型卡还给了几条使用约束：

- Qwen3.5 默认走思考模式，输出 `<think>...</think>` 再给答案；只有 0.8B 默认非思考；
- 复杂任务建议把上下文保持在至少 128K，否则思考能力会退化；
- 多轮对话的历史里不要保留思考内容，官方 chat template 已经做了截断；
- 思考模式推荐 `temperature=0.6, top_p=0.95, top_k=20`，非思考推荐 `temperature=0.7, top_p=0.8, top_k=20`。

这些约束说明一件事：Qwen3.5 的“思考”不是一个可选的装饰，而是默认路径。部署时如果直接把上下文压到 32K，或者把历史思考全塞回去，效果会和模型卡上的分数对不上。

那后训练到底怎么做的？主模型没有公开。唯一有细节的是 Omni 论文，但它是 Omni，不是主模型。Omni 的 Thinker 走三阶段：

| 阶段 | 做法 | 目的 |
|---|---|---|
| 1 专家蒸馏 | 从 Qwen3.5 基座微调一批领域教师（文本、视觉、音频） | 把各领域能力蒸馏进一个统一模型 |
| 2 同策略蒸馏 | 对音频 query，用文本条件下的高质量回答当目标 | 把文本能力迁移到音频输入 |
| 3 交互对齐 RL | 多轮轨迹 + 交互质量奖励 | 减少语码切换、人格漂移、长上下文指令退化 |

Talker 走四阶段：2000 万小时多语言语音预训练、64K 长上下文继续预训练、DPO + 规则奖励 + GSPO 的 RL、说话人微调。这里的 GSPO 是 Omni Talker 的算法，不能直接说成“Qwen3.5 主模型用了 GSPO”；主模型的 RL 算法官方没有点名。

所以后训练这节的结论是：**方向清楚，细节缺失。** 知道它在规模化 RL 环境，但不知道冷启动数据多少、奖励怎么设计、有没有蒸馏小模型、思考 / 非思考怎么融合。对做复现的人来说，这比架构缺失更难受。

## 06 | 旗舰评测：不是全面领先，是“偏科很明显”

Qwen3.5-397B-A17B 的评测覆盖知识、指令跟随、长上下文、STEM、推理、Agent、搜索、多语言、代码等类别。先看语言侧的关键项，对照组是 GPT5.2、Claude 4.5 Opus、Gemini-3 Pro、K2.5-1T-A32B。

先做一个口径提醒：发布博客的评测表没有标注“思考 / 非思考”模式。模型卡说 Qwen3.5 默认走思考模式，所以下面按思考模式理解；如果你在部署时关掉 thinking，数字会变，不能直接拿这张表对比。

| 基准 | Qwen3.5-397B | 对照最高 |
|---|---|---|
| MMLU-Pro | 87.8 | Gemini-3 Pro 89.8 |
| SuperGPQA | 70.4 | Gemini-3 Pro 74.0 |
| IFBench | 76.5 | Qwen3.5 自己 |
| MultiChallenge | 67.6 | Qwen3.5 自己 |
| GPQA | 88.4 | GPT5.2 92.4 |
| HLE | 28.7 | Gemini-3 Pro 37.5 |
| LiveCodeBench v6 | 83.6 | Gemini-3 Pro 90.7 |
| AIME26 | 91.3 | GPT5.2 96.7 |

这张表的信号很清楚：**指令跟随和复杂对话是强项，硬核科学推理和竞赛代码是短板。** IFBench 76.5、MultiChallenge 67.6 都是表里最高；但 HLE 28.7 比 Gemini-3 Pro 低 8.8 分，LiveCodeBench v6 83.6 比 Gemini 低 7.1 分，AIME26 91.3 比 GPT5.2 低 5.4 分。这不是“全面超越”，是“在特定任务上很强”。

Agent 侧是另一个故事。Qwen3.5 在规划、工具调用、搜索上有多项领先：

| 基准 | Qwen3.5-397B | 对照最高 |
|---|---|---|
| BFCL-V4 | 72.9 | Claude 4.5 Opus 77.5 |
| TAU2-Bench | 86.7 | Claude 4.5 Opus 91.6 |
| DeepPlanning | 34.3 | GPT5.2 44.6 |
| MCP-Mark | 46.1 | GPT5.2 57.5 |
| BrowseComp | 69.0 / 78.6 | Qwen3.5 自己（78.6） |
| WideSearch | 74.0 | GPT5.2 76.8 |

这里要特别小心两个口径。第一，BrowseComp 的 78.6 用的是“discard-all”策略，和 DeepSeek-V3.2、Kimi K2.5 一样，把早期工具返回全部丢掉；69.0 是简单的 context-folding 策略。两个数字差 9.6 分，不能只拿 78.6 说“超过 Claude / GPT”。第二，TAU2-Bench 的 airline 域用了 Claude Opus 4.5 系统卡里提出的修复，所有模型都按这个修复评；这是为了公平，但也说明评测本身有版本差异。

长上下文和多语言侧，Qwen3.5 不是领先者：

| 基准 | Qwen3.5-397B | 对照最高 |
|---|---|---|
| AA-LCR | 68.7 | Claude 4.5 Opus 74.0 |
| LongBench v2 | 63.2 | Gemini-3 Pro 68.2 |
| MMMLU | 88.5 | Gemini-3 Pro 90.6 |
| PolyMATH | 73.3 | Gemini-3 Pro 81.6 |
| MAXIFE | 88.2 | GPT5.2 88.4 |

AA-LCR 68.7 比 Claude 低 5.3 分，LongBench v2 63.2 比 Gemini 低 5.0 分。这有点反直觉：架构上 3:1 混合注意力是为了长上下文效率，但“效率高”不等于“长上下文理解强”。Qwen3.5 的主模型卡没有报 RULER，Qwen3 当年是报了的；这也是一个信息缺口。

代码 Agent 侧同样偏弱：

| 基准 | Qwen3.5-397B | 对照最高 |
|---|---|---|
| SWE-bench Verified | 76.4 | Claude 4.5 Opus 80.9 |
| SWE-bench Multilingual | 69.3 | Claude 4.5 Opus 77.5 |
| Terminal Bench 2 | 52.5 | Claude 4.5 Opus 59.3 |
| SecCodeBench | 68.3 | GPT5.2 68.7 |

SWE-bench Verified 76.4，比 Claude 低 4.5 分，比 GPT5.2 低 3.6 分；SWE-bench Multilingual 69.3，比 Claude 低 8.2 分。代码 Agent 不是这代的卖点；如果主要做仓库级修 bug，Claude 仍然是更强 baseline。

视觉语言侧则是明显的强项，尤其是视觉数学、OCR、文档和空间理解：

| 基准 | Qwen3.5-397B | 对照最高 |
|---|---|---|
| MMMU / MMMU-Pro | 85.0 / 79.0 | Gemini-3 Pro 87.2 / 81.0 |
| MathVision | 88.6 | Qwen3.5 自己 |
| MathVista | 90.3 | Qwen3.5 自己 |
| OCRBench | 93.1 | Qwen3.5 自己 |
| OmniDocBench 1.5 | 90.8 | Qwen3.5 自己 |
| VideoMME（带字幕） | 87.5 | Gemini-3 Pro 88.4 |
| OSWorld-Verified | 62.2 | Claude 4.5 Opus 66.3 |

MathVision 88.6 比 Gemini 高 2.0 分，MathVista 90.3 最高，OCRBench 93.1 最高，OmniDocBench 90.8 最高。但 MMMU 85.0 比 Gemini 低 2.2 分，视频理解 VideoMME 87.5 略低，GUI Agent OSWorld 62.2 比 Claude 低 4.1 分。视觉是“局部领先”，不是“全面领先”。

这张能力地图可以总结成一句话：**Qwen3.5 强在“说人话、用工具、看图算题”，弱在“硬科学、竞赛代码、仓库级工程、超长上下文”。** 如果你的场景是 Agent 规划、文档 OCR、视觉数学、多语言客服，它很合适；如果是 HLE、GPQA、SWE-bench、长文档检索，它不是第一选择。

![Qwen3.5-397B 的能力地图](images/fig04-benchmarks.png)

*图 4：绿色是领先项，橙色是互有胜负，红色是明显短板。旗舰的优势集中在指令跟随、Agent 规划、视觉数学 / OCR；短板集中在 HLE、竞赛代码、SWE-bench 和长上下文。*

## 07 | 中等尺寸：122B / 35B / 27B 的越级账

Qwen3.5 真正有意思的是中尺寸，因为它们要在“总参数远小于上一代旗舰”的前提下，打出接近甚至超过 Qwen3-235B-A22B 的成绩。官方模型卡给的对照是 GPT-5-mini、GPT-OSS-120B、Qwen3-235B-A22B。

| 基准 | 122B-A10B | 27B |
|---|---|---|
| MMLU-Pro | 86.7 | 86.1 |
| SuperGPQA | 67.1 | 65.6 |
| GPQA Diamond | 86.6 | 85.5 |
| BFCL-V4 | 72.2 | 68.5 |
| TAU2-Bench | 79.5 | 79.0 |
| AA-LCR | 66.9 | 66.1 |

| 基准 | 35B-A3B | Qwen3-235B-A22B |
|---|---|---|
| MMLU-Pro | 85.3 | 84.4 |
| SuperGPQA | 63.4 | 64.9 |
| GPQA Diamond | 84.2 | 81.1 |
| BFCL-V4 | 67.3 | 54.8 |
| TAU2-Bench | 81.2 | 58.5 |
| AA-LCR | 58.5 | 60.0 |

几个值得记的点：

- 122B-A10B 的 MMLU-Pro 86.7、GPQA 86.6、BFCL 72.2，全面超过 Qwen3-235B-A22B 的 84.4 / 81.1 / 54.8；用 10B 激活打 22B 激活，这是 MoE + 架构效率的直接结果。
- 27B 稠密也很强：MMLU-Pro 86.1、GPQA 85.5、TAU2 79.0，和 122B 只差 1 分左右；如果显存有限，27B 是比 35B-A3B 更“稳”的选择。
- 35B-A3B 是最有意思的甜点：只激活 3B，TAU2 81.2 反而比 27B 的 79.0、122B 的 79.5 都高；但 AA-LCR 58.5 明显弱于 27B 的 66.1。这说明 MoE 的稀疏激活在 Agent 任务上很划算，在长上下文检索上会吃亏。
- 35B-A3B 的 SuperGPQA 63.4 略低于 Qwen3-235B 的 64.9，说明“越级”不是全线成立，知识密度仍有差距。

视觉侧，中尺寸也很强：122B 的 MathVision 86.2、27B 的 86.0、35B 的 83.9，而 Qwen3-VL-235B-A22B 是 74.6。这个差距不是“小幅提升”，是“代际提升”。但要注意，Qwen3.5 的视觉评测用了固定 prompt（MathVision 要求把答案放进 `\boxed{}`），其他模型取“带 / 不带 boxed 的较高分”；BabyVision 和 V* 还开了代码解释器。这些口径差异会让分数偏高，不能直接和别家的官方数字对齐。

## 08 | 小尺寸：9B / 4B 能打，2B / 0.8B 要小心

小尺寸的对照是 GPT-OSS-120B、GPT-OSS-20B、Qwen3-Next-80B-A3B-Thinking、Qwen3-30B-A3B-Thinking-2507。

| 基准 | 9B | 4B |
|---|---|---|
| MMLU-Pro | 82.5 | 79.1 |
| GPQA Diamond | 81.7 | 76.2 |
| AA-LCR | 63.0 | 57.0 |
| BFCL-V4 | 66.1 | 50.3 |
| TAU2-Bench | 79.1 | 79.9 |
| LiveCodeBench v6 | 65.6 | 55.8 |

9B 的成绩很扎眼：MMLU-Pro 82.5 接近 Qwen3-Next-80B-A3B 的 82.7，GPQA 81.7 高于 80B 的 77.2，AA-LCR 63.0 远高于 80B 的 51.7，BFCL 66.1 远高于 80B 的 49.7。一个 9B 稠密模型在 Agent 和长上下文上超过 80B-A3B，说明架构和训练配方的收益已经压过了参数规模。

4B 则是“够用”的级别：MMLU-Pro 79.1、GPQA 76.2、TAU2 79.9，但 BFCL 50.3、LiveCodeBench 55.8，复杂 Agent 和代码明显掉档。它适合端侧问答、轻量工具调用，不适合复杂多步任务。

2B / 0.8B 是另一个世界：

| 基准 | 2B（思考） | 0.8B（思考） |
|---|---|---|
| MMLU-Pro | 66.5 | 42.3 |
| GPQA | 51.6 | 11.9 |
| IFEval | 78.6 | 44.0 |
| AA-LCR | 25.6 | 4.7 |
| BFCL-V4 | 43.6 | 25.3 |
| TAU2-Bench | 48.8 | 11.6 |

2B 在思考模式下还能做基础推理和轻量 Agent，0.8B 基本只能做简单问答和分类。模型卡明确写了两条警告：0.8B 默认非思考；0.8B 在思考模式下比其他 Qwen3.5 模型更容易陷入“思考循环”，可能无法正常终止，建议严格用推荐采样参数。这不是“小模型也能平替”，是“小模型有明确的能力边界”。

还有一个部署细节：2B 和 0.8B 的原生上下文是 262,144，但模型卡没有像大模型那样写“可外推到 1,010,000”。端侧场景不要默认 1M 可用，按原生 262K 规划更稳。

## 09 | 长上下文：262K 是原生，1M 是 YaRN 外推

Qwen3.5 所有尺寸的原生上下文都是 262,144。要更长，模型卡给的是 YaRN：

| 参数 | 值 |
|---|---|
| RoPE 类型 | yarn |
| RoPE 底数 | 10,000,000 |
| 缩放因子 | 4.0（官方标称可到 1,010,000） |
| 部分旋转维度比例 | 0.25 |
| M-RoPE 分段 | [11, 11, 10] |
| 原始最大位置 | 262,144 |

模型卡的建议很具体：如果典型上下文是 524,288，就把 factor 设成 2.0；不要无脑用 4.0。原因写在注释里：主流开源框架实现的是**静态 YaRN**，缩放因子固定，不随输入长度变化，**可能损害短文本性能**。换句话说，1M 是一个“可配置的上限”，不是“默认就应该开”的开关。

模型卡还给了两条使用建议：

- 397B 的标准部署示例是 8 卡张量并行、262,144 上下文；要跑 1M，需要显式加 `VLLM_ALLOW_LONG_MAX_MODEL_LEN=1` 或 `SGLANG_ALLOW_OVERWRITE_LONGER_CONTEXT_LEN=1`，并改 `--max-model-len` / `--context-length`；
- 复杂任务建议上下文至少 128K，否则思考能力会退化。这和“1M 上下文”是两回事：前者是“思考需要空间”，后者是“位置编码能外推”。

长上下文评测也说明了问题：AA-LCR 68.7、LongBench v2 63.2，都不是领先水平；主模型卡没有报 RULER。所以“262K 原生 + 1M 外推”是能力上限，不是能力保证。做长文档 RAG、跨文件代码理解时，最好先在自己的语料上测一遍，不要直接信“1M”这个数字。

## 10 | 唯一的正式论文：Qwen3.5-Omni 技术报告

如果一定要找一篇“Qwen3.5 论文”，那就是《Qwen3.5-Omni Technical Report》，arXiv:2604.15804，2026 年 4 月 21 日。它讲的是 Qwen3.5 的全模态版本，不是主模型，但它是目前唯一有完整章节、公式、架构图和评测表的 Qwen3.5 系论文。

核心规格：

| 项目 | 内容 |
|---|---|
| 架构 | Thinker–Talker；Thinker 出文本，Talker 出流式语音 |
| 骨干 | Thinker 和 Talker 都用 Hybrid MoE（Qwen3.5 架构） |
| 上下文 | 256K；10 小时音频；400 秒 720P 视频（1 FPS） |
| 数据 | 1 亿小时以上音视频；AuT 用 4000 万小时音频-文本对训练 |
| 音频 token | AuT 输出 6.25 Hz，每帧约 160 ms |
| 语言 | 语音识别 113 种语言 / 方言；语音生成 36 种 |
| 评测 | 215 个音频 / 音视频子任务，官方称 SOTA |
| 延迟 | Plus 首包 435 ms（音频）/ 651 ms（视频）；Flash 235 / 426 ms |

Omni 的技术点可以挑三个讲。

**第一，Thinker–Talker 的分工。** Thinker 负责理解文本、图像、音频、视频，输出文本；Talker 直接接收 Thinker 的高层表示，自回归预测多码本语音 token，再交给 Code2Wav 合成波形。为了让流式延迟足够低，Talker 用 MTP 一次出多个 residual codebook，Code2Wav 逐帧出波形，不需要等整句生成完。

**第二，ARIA。** 流式语音合成最麻烦的是文本和语音的 token 速率不一致：文本 token 快，语音 token 慢，硬对齐会出现跳词、错读、数字读法歧义。ARIA（Adaptive Rate Interleave Alignment）把原来的双轨生成改成单轨交错：对任意前缀，累计语音 / 文本 token 比例不能超过该样本的全局比例。这样既能跨语言对齐，又能支持“任意文本前缀 + 语音继续”，而且不需要 MFA 强制对齐或固定交错率。

**第三，预训练三阶段。** S1 冻结 LLM，只训视觉和音频编码器；S2 全参数解冻，用约 4T token 的多模态数据训练，序列长度 32,768；S3 把长度拉到 262,144，增加长音频 / 长视频比例。S2 的配比是文本 0.92T、音频 1.99T、图像 0.95T、视频 0.14T、视频-音频 0.29T（分项合计约 4.29T，论文正文写“约 4T”）。这个配比是 Omni 的，不是主模型的；但它能说明 Qwen3.5 系的多模态训练思路：音频占比接近一半，视觉和文本各约四分之一，视频是少量但高价值的补充。

Omni 的后训练也有细节：Thinker 三阶段（专家蒸馏、同策略蒸馏、交互对齐 RL），Talker 四阶段（2000 万小时预训练、64K 长上下文 CPT、DPO + 规则奖励 + GSPO、说话人微调）。这些是主模型没有公开的部分，但它们是 Omni 的，不是主模型的。读的时候要把“Qwen3.5 系”和“Qwen3.5 主模型”分开。

Omni 还报了一个有趣的现象：Audio-Visual Vibe Coding——模型可以直接根据音视频指令生成可执行代码。这是“全模态 Agent”的一个新能力，不是主模型的卖点，但说明 Qwen3.5 的视觉 / 音频表示已经能支撑跨模态的工具使用。

## 11 | 讨论：五个容易被误读的地方

**第一，“397B”不是“397B 的算力”。** 397B 是总参数，17B 是每 token 激活。显存要装 397B，算力大致按 17B 走。说“397B 模型只要 17B 算力”是对的；说“397B 模型能塞进 17B 的卡”是错的。模型卡的部署示例是 8 卡张量并行，不是单卡。

**第二，“匹配 Qwen3-Max-Base”不是“匹配 Qwen3-Max-Thinking”。** 官方说的是基座对基座：397B-A17B 的预训练水平匹配超过 1T 参数的 Qwen3-Max-Base。后训练的 Qwen3-Max-Thinking 是另一个对手，博客的评测表里也把它单列。把“基座匹配”说成“全面匹配 Qwen3-Max”，是偷换口径。

**第三，“201 种语言”是支持，不是每种都系统评测。** 博客列了 201 种语言和方言的清单，但评测只覆盖 MMMLU、MMLU-ProX、NOVA-63、INCLUDE、Global PIQA、PolyMATH、WMT24++、MAXIFE 等有限语种。PolyMATH 73.3 比 Gemini 低 8.3 分，说明低资源语言的数学能力仍有缺口。“支持”只代表 tokenizer 和训练数据覆盖，不代表每种语言都达到英语水平。

**第四，“1M 上下文”是 YaRN 外推，不是原生。** 原生 262,144；1M 需要 factor=4 的静态 YaRN，可能伤短文本。官方自己建议按典型长度调 factor，不要默认拉满。长上下文评测（AA-LCR 68.7、LongBench v2 63.2）也没有显示出“1M 带来的碾压”。

**第五，“原生多模态”是早期融合，不是无编码器。** 模型卡写的是“Causal Language Model with Vision Encoder”；Omni 论文的视觉编码器是 SigLIP2。早期融合指的是训练时文本和视觉 token 一起进模型，不是“视觉编码器被去掉”。这两种“原生”经常被混为一谈。

把最容易混的口径压成一张表：

| 口径 | 正确读法 |
|---|---|
| 基座 vs 后训练 | 基座 GPQA 54.64，后训练思考模式 GPQA 88.4；同一基准差 33.8 分，两者不能混 |
| 思考 vs 非思考 | 博客表默认按思考模式理解；关掉 thinking 后分数会变 |
| 总参数 vs 激活参数 | 397B 是权重总量，17B 是每 token 激活；显存按 397B，算力大致按 17B |
| 原生 262K vs YaRN 1M | 262,144 是原生；1,010,000 是 factor=4 的静态 YaRN，可能伤短文本 |
| 201 语言 vs 系统评测 | 201 是支持范围；评测只覆盖几十种，低资源语言不保证英语水平 |
| BrowseComp 69.0 vs 78.6 | 69.0 是简单 context-folding，78.6 是 discard-all；策略不同，不能混用 |
| MathVision 固定 prompt | Qwen3.5 用固定 prompt，其他模型取带 / 不带 boxed 的较高分 |
| Omni 4T vs 主模型 | 4T 是 Omni S2 的配比；主模型 token 总数官方没给 |

还有三个结构性缺口：

| 缺口 | 影响 |
|---|---|
| 没有主模型技术报告 | 后训练、数据配比、RL 算法、消融都无法复现 |
| 没有 token 总数 / 算力 / GPU 数 | 无法复算训练成本，也无法判断“效率”的相对值 |
| 没有安全章节 | 安全评测、红队、滥用风险要自己做 |

这不是吹毛求疵。Qwen3 的技术报告有完整的三阶段预训练、四阶段后训练、蒸馏和评测口径；Qwen3.5 把这些压缩成了一篇 10 分钟博客和 8 张模型卡。对使用者来说，能跑就行；对研究者来说，信息量差了一个数量级。

## 12 | 怎么用：按场景选型号

把上面的数字翻译成选型建议：

| 场景 | 推荐 | 理由 |
|---|---|---|
| Agent / 工具调用 / 搜索 | 397B-A17B、122B-A10B、35B-A3B | BFCL、TAU2、BrowseComp 强；DeepPlanning 仅次于 GPT5.2；35B-A3B 的 TAU2 81.2 很划算 |
| 视觉数学 / OCR / 文档 | 397B-A17B、122B-A10B、27B | MathVision、MathVista、OCRBench、OmniDocBench 领先 |
| 多语言客服 / 内容 | 397B-A17B、122B-A10B | 201 种语言、MMMLU 88.5、MAXIFE 88.2 |
| 硬科学 / 竞赛数学 | 不是首选 | HLE 28.7、GPQA 88.4 明显落后；AIME26 91.3 低于 GPT5.2 的 96.7，但高于 Gemini-3 Pro 的 90.6 |
| 仓库级代码 / SWE | 不是首选 | SWE-bench 76.4、Multilingual 69.3，落后 Claude 4.5 Opus |
| 超长文档检索 | 先自测 | AA-LCR 68.7、LongBench v2 63.2 不领先；1M 是 YaRN 外推 |
| 端侧 / 离线 | 9B、4B；2B / 0.8B 谨慎 | 9B 越级明显；0.8B 思考易循环，默认非思考 |

部署参数也要按模型卡来：

| 项目 | 建议 |
|---|---|
| 思考模式采样 | temperature=0.6, top_p=0.95, top_k=20 |
| 非思考采样 | temperature=0.7, top_p=0.8, top_k=20 |
| 上下文 | 复杂任务 ≥128K；1M 需显式开 YaRN |
| 历史消息 | 不保留思考内容，用官方 chat template |
| 推理框架 | vLLM / SGLang / KTransformers；397B 示例为 8 卡 TP |

## 13 | 结论：一代“效率旗舰”，不是一代“全能冠军”

Qwen3.5 的贡献可以拆成三层。

**第一层是架构。** 3:1 Gated DeltaNet + 门控全注意力、最多 512 专家的超稀疏 MoE、多步 MTP，这三件事合起来把“长上下文解码成本”和“总参数 / 激活参数比”同时压了下来。397B 只激活 17B，32K / 256K 解码吞吐是 Qwen3-Max 的 8.6 / 19.0 倍。这个架构模板会被 Qwen3.6、Qwen3.8 继续继承，价值大于单代模型的分数。

**第二层是覆盖。** 201 种语言、25 万词表、原生多模态、262K 上下文、8 个尺寸全部 Apache 2.0。它把“开源旗舰”的门槛从“一个 235B”扩展成“从 0.8B 到 397B 的完整梯队”，这是工程和生态上的优势。

**第三层是能力。** 它强在指令跟随、Agent 规划、视觉数学 / OCR、多语言；弱在 HLE、竞赛代码、SWE-bench、超长上下文。它不是“全面超越闭源”，而是“在特定场景用更低成本打到接近”。如果拿它和 GPT5.2 / Claude 4.5 Opus / Gemini-3 Pro 比，正确的期待是“互有胜负”，不是“单方面领先”。

最后回到“论文”这件事。Qwen3.5 没有主模型技术报告，这是这代最大的遗憾。博客给了结论，模型卡给了规格和分数，Omni 论文给了唯一一套完整方法，但三者拼不出 Qwen3.5 的完整训练故事。对读者来说，能做的是：把每个数字的出处记住，把“官方说法”和“可复现证据”分开，把“支持”和“评测”分开。这比记住“397B 很强”更有用。

## 参考文献

1. Qwen Team. Qwen3.5: Towards Native Multimodal Agents. 2026-02-15. https://qwen.ai/blog?id=qwen3.5
2. Qwen Team. Qwen3.5-397B-A17B Model Card. Hugging Face, 2026.
3. Qwen Team. Qwen3.5-122B-A10B Model Card. Hugging Face, 2026.
4. Qwen Team. Qwen3.5-35B-A3B Model Card. Hugging Face, 2026.
5. Qwen Team. Qwen3.5-27B Model Card. Hugging Face, 2026.
6. Qwen Team. Qwen3.5-9B Model Card. Hugging Face, 2026.
7. Qwen Team. Qwen3.5-4B Model Card. Hugging Face, 2026.
8. Qwen Team. Qwen3.5-2B Model Card. Hugging Face, 2026.
9. Qwen Team. Qwen3.5-0.8B Model Card. Hugging Face, 2026.
10. Qwen Team. Qwen3.5-Omni Technical Report. arXiv:2604.15804, 2026.
11. Qwen Team. Qwen3-Next: Towards Extreme Efficiency. 2025-09-11. https://qwen.ai/blog?id=qwen3-next
12. Qwen Team. Qwen3 Technical Report. arXiv:2505.09388, 2025.
13. Qwen Team. Qwen3-VL Technical Report. arXiv:2511.21631, 2025.
14. Qwen Team. GSPO: Towards Scalable Reinforcement Learning for Language Models. https://qwen.ai/blog?id=gspo
15. QwenLM. Qwen3.5 GitHub Repository. https://github.com/QwenLM/Qwen3.5
16. Yang, A., et al. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
17. Yang, A., et al. Qwen2 Technical Report. arXiv:2407.10671, 2024.
18. Bai, J., et al. Qwen Technical Report. arXiv:2309.16609, 2023.
19. DeepSeek-AI. DeepSeek-V3.2. 2026.
20. Moonshot AI. Kimi K2.5. 2026.
21. Zhipu AI. GLM-4.5. 2025.
22. OpenAI. GPT-5.2. 2026.
23. Anthropic. Claude 4.5 Opus. 2026.
24. Google DeepMind. Gemini-3 Pro. 2026.
25. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
26. Wang, Y., et al. MMLU-Pro. 2024. arXiv:2406.01574.
27. Du, X., et al. SuperGPQA. 2025. arXiv:2502.14739.
28. Rein, D., et al. GPQA. 2023. arXiv:2311.12022.
29. Jain, N., et al. LiveCodeBench. 2024. arXiv:2403.07974.
30. Jimenez, C. E., et al. SWE-bench. ICLR 2024. arXiv:2310.06770.
31. Yan, F., et al. Berkeley Function Calling Leaderboard. 2024.
32. Hsieh, C.-P., et al. RULER. 2024. arXiv:2404.06654.
33. Romanou, A., et al. INCLUDE. 2024. arXiv:2411.19762.
34. Wang, X., et al. PolyMath. 2025.
35. Yue, X., et al. MMMU. CVPR 2024.
36. Lu, P., et al. MathVista. ICLR 2024.
37. Liu, Y., et al. OCRBench. 2023.
38. Fu, C., et al. OmniDocBench. 2024.
39. Fu, C., et al. Video-MME. CVPR 2025.
40. Xie, T., et al. OSWorld. NeurIPS 2024.
41. Peng, B., et al. YaRN: Efficient Context Window Extension of Large Language Models. ICLR 2024. arXiv:2309.00071.
42. Yang, S., et al. Gated Delta Networks: Improving Mamba2 with Delta Rule. ICLR 2025.
43. Qwen Team. Qwen3-Coder-Next Technical Report. arXiv:2603.00729, 2026.
44. XekRung Technical Report. arXiv:2605.00072, 2026.
