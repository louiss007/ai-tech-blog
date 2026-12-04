# Qwen3 论文精读：36T token、双模式推理与 235B-A22B 的开源账本

> 逐节拆解 2025 年阿里 Qwen 团队的《Qwen3 Technical Report》
>
> 适合读者：用过 Qwen3，想知道“思考 / 非思考”怎么合进一个模型、36T token 花在哪、小模型为什么能追上大模型的人

2025 年 5 月 14 日，阿里 Qwen 团队发布《Qwen3 Technical Report》，一次公开了 8 个模型：6 个稠密模型（0.6B、1.7B、4B、8B、14B、32B）和 2 个 MoE 模型（30B-A3B、235B-A22B），全部以 Apache 2.0 开放权重。和 Qwen2.5 相比，最直观的变化是三条：预训练 token 从 18T 提到 36T，语言从 29 种扩到 119 种，旗舰从 72B 稠密换成 235B 总参数、22B 激活的 MoE。

但论文真正想回答的不是“再大一点”，而是两个工程问题。

第一，能不能让同一个模型既会“慢思考”又会“快回答”，不用在聊天模型和推理模型之间切换。Qwen2.5 时代，想要推理就得上 QwQ，想要低延迟就得上 Qwen2.5-Instruct；两个模型、两套部署、两套评测。Qwen3 的答案是思考模式融合：一个 checkpoint，靠 chat template 和 `/think`、`/no_think` 切换，再用 token 预算控制想多久。

第二，既然大模型已经练好了，小模型能不能少花算力、直接继承能力。Qwen3 的答案是强到弱蒸馏：旗舰走完整四阶段后训练，小模型只做两段蒸馏，论文称只需约 1/10 的 GPU 小时。

这篇精读按论文结构走：模型家族与架构、预训练数据、三阶段预训练、基座评测、四阶段后训练、冷启动、推理 RL、模式融合、通用 RL、蒸馏、后训练评测、讨论、长上下文与多语言、局限与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Qwen3 Technical Report |
| 作者 | Qwen Team（An Yang 等） |
| 发表 | 2025 年 5 月 14 日，arXiv:2505.09388 |
| 模型 | 6 稠密 + 2 MoE：0.6B–32B；30B-A3B、235B-A22B |
| 数据 | 36T token；119 种语言和方言 |
| 上下文 | 预训练 32K；推理时可扩到 128K |
| 后训练 | 长 CoT 冷启动 → 推理 RL → 模式融合 → 通用 RL |
| 小模型 | 强到弱蒸馏：off-policy + on-policy |
| 许可 | 全部 Apache 2.0 开放权重 |

论文的一句话结论是：

**Qwen3 的核心不是换架构，而是把“思考”和“不思考”做成同一个模型的两个可切换状态，并用四阶段后训练把推理能力做上去；再用强到弱蒸馏，把旗舰模型的能力以约 1/10 的 GPU 小时复制到小模型。**

三个关键数字：

- 36T 预训练 token、119 种语言、151,669 词表、8 个尺寸；
- 235B-A22B 思考模式：AIME’24 85.7、AIME’25 81.5、LiveCodeBench v5 70.7、CodeForces 2056；
- 小模型蒸馏：8B 上 on-policy 蒸馏比 RL 高 6.8–10.0 分，GPU 小时约为 1/10。

![Qwen3 的模型家族与双模式](images/fig01-family.png)

*图 1：Qwen3 用 6 个稠密模型和 2 个 MoE 模型覆盖 0.6B–235B；思考 / 非思考两种模式由 chat template 和 `/think`、`/no_think` 控制。*

## 01 | 模型家族：6 个稠密 + 2 个 MoE

Qwen3 的稠密模型沿用了 Qwen2.5 的骨架：GQA、SwiGLU、RoPE、RMSNorm 预归一化。这些都是 2024 年以后开放模型的标准配置，论文没有在结构上做大改，而是把注意力放在“训练稳定性”上。相对 Qwen2，有两个明确改动：

- **去掉 QKV-bias**：Qwen2 在 Q、K、V 投影上加 bias，Qwen3 去掉；
- **加入 QK-Norm**：在注意力里对 Q、K 做归一化，论文说这是为了保证训练稳定。

这两个改动是配套的。QK-Norm 把注意力 logits 的尺度压住，去掉 QKV-bias 则减少了需要学习的偏置项；在 235B、94 层这个量级上，稳定性比多一个 bias 更重要。论文没有给消融，但从 Llama、Gemma 等同期模型的选择看，这是大规模训练的常见做法。

稠密模型的规格如下：

| 模型 | 层数 / 头数（Q/KV） | 词嵌入共享 / 上下文 |
|---|---|---|
| 0.6B / 1.7B | 28 / 16、8 | 共享 / 32K |
| 4B | 36 / 32、8 | 共享 / 128K |
| 8B / 14B | 36 / 32、8；40 / 40、8 | 不共享 / 128K |
| 32B | 64 / 64、8 | 不共享 / 128K |

MoE 模型和稠密模型共用同一套基础结构，但做了三处调整：

| 模型 | 层数 / 头数 | 专家（总/激活）/ 上下文 |
|---|---|---|
| 30B-A3B | 48 / 32、4 | 128 / 8；128K |
| 235B-A22B | 94 / 64、4 | 128 / 8；128K |

第一，采用细粒度专家切分，每个 token 激活 8 个专家；第二，和 Qwen2.5-MoE 不同，**去掉了共享专家**；第三，用 global-batch load balancing loss 鼓励专家 specialization。论文没有展开消融，只给结论：这些结构和训练改动带来了“显著的下游提升”。

把这几处改动放在一起看：

| 改动 | 做法 | 目的 |
|---|---|---|
| 去掉 QKV-bias | Q/K/V 投影不再加 bias | 简化参数，配合 QK-Norm |
| 加 QK-Norm | 对 Q、K 归一化 | 压低注意力 logits，稳定训练 |
| MoE 去共享专家 | 128 专家、每 token 激活 8 | 提高专家 specialization |
| 全局负载均衡 | global-batch loss | 避免少数专家吃掉全部 token |

分词器还是 Qwen 自己的 BBPE，词表 151,669。这个数字比 Llama 3 的 128K 略大，目的仍是提高多语言压缩率：词表越大，非英语文本被切碎的概率越低，同样长度能装下更多内容。

这里要先厘清一个容易混的口径：**235B 是总参数，22B 是每 token 激活参数**。显存装的是 235B 权重，算力大致按 22B 走。所以它推理便宜，但不是“22B 模型能塞进单卡”的意思。

## 02 | 预训练数据：36T token、119 种语言、实例级配比

Qwen3 的预训练语料是 36T token，Qwen2.5 大约 18T；语言从 29 种扩到 119 种。论文的说法是“token 翻倍、语言三倍”。

数据扩张有三条来源：

| 来源 | 做法 | 规模 |
|---|---|---|
| PDF 抽取 | Qwen2.5-VL 识别 PDF 文字，Qwen2.5 精炼 | 数万亿 token |
| 合成数据 | Qwen2.5 / Math / Coder 生成教科书、问答、指令、代码 | 数万亿 token |
| 多语言扩充 | 补充更多语种和方言 | 29 → 119 种 |

先看 PDF 抽取。互联网上大量高质量知识仍以 PDF 形式存在，直接做 HTML 清洗会丢掉版式和公式。Qwen3 用 Qwen2.5-VL 做 OCR，再用 Qwen2.5 改写识别结果，把“能读”变成“能训”。这一步的收益是数万亿 token，但代价是引入了模型噪声：识别错、改写偏，都会被学生模型学进去。论文没有给噪声率，只说是“高质量文本”。

合成数据同理。Qwen2.5、Qwen2.5-Math、Qwen2.5-Coder 分别生成通用、数学、代码数据，覆盖教科书、问答、指令、代码片段。合成数据的好处是可控、可扩、能补长尾；风险是同质化和错误累积。Qwen3 的做法是把合成数据和真实数据混在一起，用实例级配比控制比例，而不是整块替换。

比“更多”更值得注意的是配比方法。论文建了一套多语言数据标注系统，对超过 30T token 从教育价值、领域、学科、安全等维度打标。和以往在“数据源 / 领域”层面调混合比例不同，Qwen3 在**实例级**做配比：先用小代理模型做大量消融，再用细粒度标签决定每个样本的权重。

这一步是整篇论文里最不显眼、但对结果影响最大的工程之一。它意味着数据配方不再是“网页 50%、代码 20%”这种粗粒度比例，而是逐条样本的取舍。代价是论文没有公布实例级配方的细节，外部无法复现。

还有一点容易被忽略：119 种语言不是“平均用力”。论文的目标是覆盖，不是每种语言都做到同等质量；后面的评测也证实了这一点——真正系统评测的语言只有几十种。

## 03 | 三阶段预训练：30T 通用 → 5T 推理 → 长上下文

Qwen3 的预训练分三段，所有模型都走同一套流程：

| 阶段 | 数据与序列长度 | 目的 |
|---|---|---|
| S1 通用 | 30T+ token，4,096 | 语言能力与世界知识，覆盖 119 种语言 |
| S2 推理 | 约 5T 高质量 token，4,096 | 提高 STEM、代码、推理、合成数据占比，加速学习率衰减 |
| S3 长上下文 | 数千亿 token，32,768 | 把上下文从 4K 扩到 32K |

这个三段式和 Llama 3 的思路相近，但比例不同：Qwen3 的 S1 更长（30T），S2 更集中（5T），S3 更轻（数千亿）。可以理解为“先把通用能力打厚，再用少量高质量数据把推理拉起来，最后补长上下文”。

长上下文阶段的数据配比是：75% 的文本长度在 16,384–32,768 token，25% 在 4,096–16,384。位置编码沿用 Qwen2.5 的做法，用 ABF 把 RoPE 底数从 10,000 提到 1,000,000；推理时再叠加 YARN 和 Dual Chunk Attention（DCA），把序列长度能力扩到 4 倍，也就是 128K。

| 技术 | 作用 | 参数 |
|---|---|---|
| ABF | 提高 RoPE 底数，改善长序列位置分辨率 | 10,000 → 1,000,000 |
| YARN | 推理时长度外推 | scaling factor = 4 |
| DCA | 分块注意力，降低长序列计算与显存 | 与 YARN 合用，扩到 128K |

论文还提到，他们基于这三个阶段分别做 scaling law，预测最优学习率调度和 batch size，再给每个稠密 / MoE 模型套用。这里没有像 Llama 3 那样公开 IsoFLOPs 曲线和拟合系数，所以只能知道“用了 scaling law”，不能复算 235B 是怎么选出来的。

![Qwen3 的三阶段预训练与数据来源](images/fig02-pretrain.png)

*图 2：30T 通用数据打底，5T 高质量数据补推理，最后用数千亿长文本把窗口从 4K 扩到 32K；PDF 抽取和合成数据是这次扩容的主要来源。*

## 04 | 基座评测：235B 领先，MoE 的效率账

基座模型用 15 个基准评测，覆盖通用、数学与 STEM、代码、多语言四类。先看旗舰 235B-A22B-Base 和几个强基线：

| 基准 | Qwen3-235B-A22B | DeepSeek-V3 / Llama-4-Maverick |
|---|---|---|
| MMLU / MMLU-Pro | 87.81 / 68.18 | 87.19 / 59.84；85.16 / 63.91 |
| SuperGPQA / BBH | 44.06 / 88.87 | 41.53 / 86.22；40.85 / 83.62 |
| GPQA / MATH | 47.47 / 71.84 | 41.92 / 62.62；43.94 / 63.32 |
| EvalPlus / MultiPL-E | 77.60 / 65.94 | 63.75 / 62.26；68.38 / 57.28 |
| MGSM / MMMLU | 83.53 / 86.70 | 82.68 / 85.88；79.69 / 83.09 |
| INCLUDE | 73.46 | 75.17；73.47 |

对照组的规模分别是：DeepSeek-V3 总 671B、激活 37B；Llama-4-Maverick 总 402B、激活 17B；Qwen2.5-Plus 总 271B、激活 37B；Qwen3-235B-A22B 总 235B、激活 22B。论文的结论是：**235B 用更少的总参数和激活参数，在大多数任务上超过了这些开放基座**。表里唯一的例外是 INCLUDE，略低于 DeepSeek-V3。

MoE 的效率账是这一节最值得记的部分。论文给了三个比例：

- 同样的预训练数据，Qwen3 MoE 基座用 **1/5 的激活参数**，达到 Qwen3 稠密基座的相近水平；
- 相比 Qwen2.5 MoE，Qwen3 MoE 用 **不到 1/2 的激活参数**、更少的总参数，取得更好结果；
- 甚至只用 Qwen2.5 稠密基座 **1/10 的激活参数**，Qwen3 MoE 也能达到可比性能。

| 对比对象 | 激活参数 | 结论 |
|---|---|---|
| Qwen3 稠密基座 | 约 1/5 | 性能相近 |
| Qwen2.5 MoE 基座 | 不到 1/2 | 性能更好，总参数更少 |
| Qwen2.5 稠密基座 | 约 1/10 | 性能可比 |

稠密模型这边，Qwen3-32B-Base 和 Qwen3-8B-Base 的数字如下：

| 基准 | Qwen3-32B-Base | Qwen3-8B-Base |
|---|---|---|
| MMLU / MMLU-Pro | 83.61 / 65.54 | 76.89 / 56.73 |
| GPQA / MATH | 49.49 / 61.62 | 44.44 / 60.80 |
| EvalPlus / MultiPL-E | 72.05 / 67.06 | 67.65 / 58.75 |
| MGSM / MMMLU | 83.06 / 83.83 | 76.02 / 75.72 |

32B 的 MMLU-Pro、SuperGPQA、BBH、GPQA、EvalPlus 都超过 Qwen2.5-72B-Base 或与之接近；8B 的 MMLU-Pro 56.73、GPQA 44.44、MATH 60.80、EvalPlus 67.65，在 STEM、代码、推理上已经超过 Qwen2.5-14B-Base。

论文的总结是：Qwen3-1.7B/4B/8B/14B/32B 分别对标 Qwen2.5-3B/7B/14B/32B/72B。换句话说，**同样能力，参数下移一档**。

“同一套评测流程”这句话值得展开。很多模型卡的数字来自不同 harness、不同 prompt、不同 few-shot 设置，横向比较时会把“评测差异”误读成“能力差异”。Qwen3 明确说所有基线都走同一套 pipeline，这在开放模型里是加分项；但它也只能保证“在自己的流程里公平”，不能保证和闭源官方数字完全对齐。

基座评测还有一个细节：235B 唯一没有领先的 INCLUDE 是区域知识基准，覆盖 44 种语言。这说明它的多语言能力更偏“通用知识”，在区域文化、本地常识上仍有缺口。这个短板在后训练后也没有完全补上，第 11 节会再次出现。

读这些表要注意三点：所有模型用同一套评测流程，这是加分项；但跨论文的闭源数字不是受控实验；基座分数不包含后训练，不能和聊天模型混用。

## 05 | 后训练总览：两个目标、四个阶段

Qwen3 的后训练围绕两个目标设计：

1. **思考控制**：把“非思考”和“思考”两种模式合进一个模型，并允许用户用 token 预算控制思考深度；
2. **强到弱蒸馏**：用大模型的知识降低小模型的后训练成本。

旗舰模型走完整的四阶段：

| 阶段 | 做什么 | 关键产出 |
|---|---|---|
| 1 长 CoT 冷启动 | 用高质量长推理数据做 SFT | 学会“先想再答”的格式 |
| 2 推理 RL | GRPO，数学 / 代码为主 | 把推理正确率推上去 |
| 3 模式融合 | 继续 SFT，混入非思考数据 | 一个模型两种模式 |
| 4 通用 RL | 20+ 任务、三类奖励 | 指令、格式、偏好、Agent |

小模型（0.6B–14B 和 30B-A3B）不单独跑完四阶段，而是从教师模型做蒸馏：先 off-policy，再 on-policy。论文说，直接蒸馏教师 logits 的小模型，Pass@1 更高，Pass@64 也更好，而且只需四阶段训练 **1/10 的 GPU 小时**。

为什么是四阶段，而不是像 Llama 3 那样“RM + SFT + 拒绝采样 + DPO”循环？论文没有直接解释，但从流程看，Qwen3 把“能力”和“形态”拆开了：前两阶段只练推理能力，第三阶段才教模型在两种模式间切换，第四阶段补通用性。这样每一阶段的目标单一，数据也更容易配。代价是流程更长、阶段间的相互影响更难调，第 12 节会看到具体代价。

![Qwen3 的四阶段后训练与强到弱蒸馏](images/fig03-posttrain.png)

*图 3：旗舰模型走“冷启动 → 推理 RL → 模式融合 → 通用 RL”；小模型走 off-policy + on-policy 蒸馏，教师是 Qwen3-32B 或 235B-A22B。*

## 06 | 冷启动：用 QwQ-32B 造 long-CoT 数据

第一阶段的目标不是把分数刷高，而是让模型学会长链思考的“写法”。数据覆盖数学、代码、逻辑推理和通用 STEM，每题都配可验证的参考答案或测试用例。

数据构造分两步过滤。

**Query 过滤**用 Qwen2.5-72B-Instruct 做三件事：去掉难以验证的题（多子问题、开放式写作）；去掉不用 CoT 就能答对的题，防止模型靠猜；给每道题打领域标签，保证分布均衡。

**Response 过滤**先用 QwQ-32B 对每题采 N 个候选。QwQ 一直做不对的题，交人工判断。对 Pass@N 为正的题，再按六条规则剔除：

| 过滤规则 | 剔除什么 |
|---|---|
| 答案错误 | 最终答案不对 |
| 大量重复 | 复读、循环、无信息增量 |
| 明显猜测 | 缺少推理链，直接给答案 |
| 思考/总结不一致 | 前后矛盾或结论跳变 |
| 语言混杂 | 不合适的语码转换、风格跳变 |
| 疑似泄漏 | 与验证集过于相似 |

最后只留一小部分做冷启动 SFT，而且刻意**少样本、少步数**。论文的解释是：这一阶段只负责“教会格式”，不负责“教会能力”；如果在这里训得太满，反而会限制后面 RL 的提升空间。

这个取舍很关键。很多团队会把冷启动做成“小号 SFT 刷分”，Qwen3 反过来压住它，把真正的能力增长留给 RL。换句话说，冷启动是“给模型一个可优化的起点”，而不是“给模型一个已经很好的答案”。

## 07 | 推理 RL：3,995 对 query-verifier，GRPO

第二阶段用的 query-verifier 对必须满足四个条件：

- 冷启动阶段没见过；
- 冷启动模型学得会；
- 尽可能难；
- 覆盖足够多的子领域。

最终收集了 **3,995 对**，用 GRPO 更新参数。论文给了几条训练经验：大 batch、每题多次 rollout、用 off-policy 提高样本效率；通过控制熵让探索稳定上升或保持平稳；整个 RL 过程不需要人工调超参，训练奖励和验证性能单调上升。

最直观的数字是：Qwen3-235B-A22B 的 AIME’24 从 **70.1 提到 85.1**，用了 170 步 RL。注意这是推理 RL 阶段结束时的数字；最终模型在 AIME’24 上报 85.7，口径见第 11 节。

这里要注意，3,995 对是一个很小的集合。它说明推理 RL 的瓶颈不在“题多”，而在“题可验证、够难、分布对”。这和 DeepSeek-R1 强调的“RL 数据质量重于数量”是同一个方向。

为什么是 GRPO 而不是 PPO？论文没有展开对比，但 GRPO 用组内相对优势替代 critic，省掉一个和策略同规模的价值网络，在大模型上更省显存、更稳。Qwen3 的贡献不是算法创新，而是把这套方法在 235B 上跑稳：大 batch、多 rollout、熵控制，三条都是工程经验。

## 08 | 思考模式融合：/think、/no_think 与思考预算

第三阶段要解决的是：模型在第二阶段已经会长思考了，怎么让它同时会“不思考”，并且能按用户要求切换。

做法是对推理 RL 后的模型做继续 SFT，数据分两类：

- **思考数据**：用第二阶段模型对第一阶段 query 做拒绝采样，保证加 SFT 后不掉推理能力；
- **非思考数据**：覆盖代码、数学、指令遵循、多语言、创意写作、问答、角色扮演；用自动生成的 checklist 评质量；特意提高翻译任务比例，补低资源语言。

切换靠 chat template 实现：

| 模式 | 用户输入 | 助手输出 |
|---|---|---|
| 思考 | `{query} /think` | `<think>{thinking}</think>{response}` |
| 非思考 | `{query} /no_think` | `<think></think>{response}` |

几个细节值得记：

- **默认是思考模式**，所以训练里有一部分样本不带 `/think`；
- 非思考样本保留一个**空的 think 块**，保持格式一致，也让开发者能在模板里直接拼空块来禁用思考；
- 多轮对话里会随机插入多个 `/think`、`/no_think`，模型以**最后出现的 flag** 为准；
- Hugging Face 的 tokenizer 支持 `enable_thinking=False`，可以直接在推理接口里关掉思考。

思考预算（thinking budget）是融合的副产品。模型学会两种模式后，自然能处理“想了一半”的中间状态。于是可以在思考长度达到用户阈值时，手动截断并插入一句：

> Considering the limited time by the user, I have to give the solution based on the thinking directly now.

然后让模型基于已有推理直接给答案。论文明确说，这个能力**不是显式训练出来的**，是模式融合后自然涌现的。这也是它只能“大致控制”、不能精确保证预算的原因。

从工程角度看，这个设计很划算：不需要为“短思考”单独训一个模型，也不需要改解码器，只要在模板和生成循环里加一个长度判断。代价是预算和性能的关系不是线性的，用户得自己试。

评测时的生成设置也值得记：思考和文本模式的最大输出都设为 32,768 token，AIME’24、AIME’25 例外，放宽到 38,912，给思考留空间；思考模式采样温度 0.6、top-p 0.95、top-k 20，非思考模式温度 0.7、top-p 0.8。这说明论文的“思考”不是无限长，而是在一个明确的预算内做推理时 scaling。也意味着复现时如果改了 max tokens 或采样参数，分数不可直接比较。

## 09 | 通用 RL：20+ 任务、三类奖励

第四阶段的目标从“会推理”扩展到“好用、稳、会调工具”。奖励系统覆盖 20 多个任务，重点抓五类能力：

| 能力 | 训练信号 |
|---|---|
| 指令遵循 | 内容、格式、长度、结构化输出 |
| 格式遵循 | 正确响应 `/think`、`/no_think`，正确使用 think 标签 |
| 偏好对齐 | 有用性、互动性、语气风格 |
| Agent | 通过指定接口调用工具，多轮真实环境反馈 |
| 专项场景 | RAG 等，抑制幻觉 |

奖励分三种：

| 奖励类型 | 适用场景 | 风险 |
|---|---|---|
| 规则奖励 | 指令遵循、格式等可精确判定的任务 | 规则写死会漏判、被钻空子 |
| 模型奖励 + 参考答案 | 格式不固定的任务 | 参考答案质量决定上限 |
| 模型奖励（无参考） | 开放式偏好、互动性 | 奖励模型偏差会被放大 |

规则奖励精度高，能防 reward hacking；带参考答案的模型奖励更灵活，适合格式不固定的任务；无参考答案的奖励模型覆盖最广，但最容易学偏。Qwen3 把三者混用，按任务选奖励，而不是一套奖励打天下。

Agent 能力的关键在 rollout：模型允许和真实环境做完整多轮交互，拿执行反馈，而不是只看单轮文本。这和“在 prompt 里模拟工具调用”是两件事，前者才能训练长程决策的稳定性。论文特别提到，工具调用要同时看意图识别、格式正确、参数正确，三者缺一不可。

## 10 | 强到弱蒸馏：小模型不用自己跑完四阶段

蒸馏覆盖 5 个稠密模型（0.6B、1.7B、4B、8B、14B）和 1 个 MoE（30B-A3B），教师是 Qwen3-32B 或 Qwen3-235B-A22B。

| 项目 | 内容 |
|---|---|
| 稠密学生 | 0.6B / 1.7B / 4B / 8B / 14B |
| MoE 学生 | 30B-A3B |
| 教师 | Qwen3-32B / Qwen3-235B-A22B |
| 流程 | off-policy → on-policy |

分两段：

1. **Off-policy 蒸馏**：把教师用 `/think` 和 `/no_think` 两种模式生成的输出混在一起，先让学生学会基础推理和模式切换；
2. **On-policy 蒸馏**：让学生自己生成序列，再把自己的 logits 对齐教师的 logits，最小化 KL 散度。

论文在 8B 上做了蒸馏 vs RL 的对照，两者都从同一个 off-policy 蒸馏 checkpoint 出发，只做数学和代码：

| 方法 | AIME’24 / AIME’25 | GPU 小时 |
|---|---|---|
| Off-policy 蒸馏起点 | 55.0 / 42.8 | — |
| + 强化学习 | 67.6 / 55.5 | 17,920 |
| + On-policy 蒸馏 | 74.4 / 65.5 | 1,800 |

结论很直接：**蒸馏不仅分数更高，成本还只有 RL 的约 1/10**。更细的一点是 Pass@64：蒸馏把 AIME’24 从 90.0 提到 93.3、AIME’25 从 83.3 提到 86.7，而 RL 的 Pass@64 没有变化。论文的解释是，教师 logits 帮学生扩展了探索空间，RL 只是在已有分布里做利用。

这解释了 Qwen3 小模型为什么强：它们不是“小号四阶段”，而是“站在 235B 肩膀上的蒸馏版”。代价是小模型的能力上限受教师约束，且论文没有公布蒸馏数据规模和温度等细节。

从成本角度看，这个结果对资源有限的团队最有参考价值：如果已经有一个强教师，on-policy 蒸馏的性价比明显高于自己从零跑 RL；如果没有强教师，RL 仍是唯一能把能力推过教师上限的路径。

## 11 | 后训练评测：235B、32B 与小模型

先看旗舰 235B-A22B 的思考模式，对比 o1、DeepSeek-R1、Grok-3-Beta（Think）、Gemini 2.5 Pro：

| 基准 | Qwen3-235B-A22B | o1 / DeepSeek-R1 / Gemini 2.5 Pro |
|---|---|---|
| AIME’24 | 85.7 | 74.3 / 79.8 / 92.0 |
| AIME’25 | 81.5 | 79.2 / 70.0 / 86.7 |
| LiveCodeBench v5 | 70.7 | 63.9 / 64.3 / 70.4 |
| CodeForces | 2056（98.2%） | 1891 / 2029 / 2001 |
| BFCL v3 | 70.8 | 67.8 / 56.9 / 62.9 |
| GPQA-Diamond | 71.1 | 78.0 / 71.5 / 84.0 |
| MMLU-Redux | 92.7 | 92.8 / 92.9 / 93.7 |
| INCLUDE | 78.7 | 84.6 / 82.7 / 85.1 |
| MMMLU | 84.3 | 88.4 / 86.4 / 86.9 |

这张表要分三层读：

1. **数学、代码、Agent 是强项**：AIME’25、LiveCodeBench、CodeForces、BFCL 都领先 o1 和 R1，部分接近或超过 Gemini；
2. **通用知识、科学、多语言是短板**：GPQA 落后 o1 约 7 分、落后 Gemini 约 13 分；INCLUDE、MMMLU 也不如 o1 和 Gemini；
3. **和 Gemini 2.5 Pro 比，整体是互有胜负**：AIME’24、AIME’25、GPQA、INCLUDE 落后，LiveCodeBench、BFCL、部分多语言数学领先。

非思考模式的对比对象换成 GPT-4o、DeepSeek-V3、Qwen2.5-72B、Llama-4-Maverick：

| 基准 | Qwen3-235B-A22B | GPT-4o / DeepSeek-V3 / Llama-4-Maverick |
|---|---|---|
| Arena-Hard | 96.1 | 85.3 / 85.5 / 82.7 |
| MMLU-Redux | 89.2 | 87.0 / 89.1 / 91.8 |
| LiveBench | 62.5 | 52.2 / 60.5 / 59.5 |
| MATH-500 | 91.2 | 77.2 / 90.2 / 90.6 |
| AIME’24 | 40.1 | 11.1 / 39.2 / 38.5 |
| BFCL v3 | 68.0 | 72.5 / 57.6 / 52.9 |

非思考模式的结论是：**偏好类、数学类、多语言数学明显强，通用知识和部分 Agent 任务不是最强**。Arena-Hard 96.1 是表里最高，但 IFEval 83.2 是表里最低，说明“会聊天”和“严格听指令”不是一回事。

32B 和 8B 的思考模式数字如下：

| 基准 | Qwen3-32B | Qwen3-8B |
|---|---|---|
| AIME’24 / AIME’25 | 81.4 / 72.9 | 76.0 / 67.3 |
| MATH-500 / LCB v5 | 97.2 / 65.7 | 97.4 / 57.5 |
| CodeForces | 1977 | 1785 |
| BFCL v3 / GPQA | 70.3 / 68.4 | 68.1 / 62.0 |

32B 的定位很清楚：整体和 o3-mini（medium）可比，且在 Arena-Hard（93.8 对 89.0）、BFCL（70.3 对 64.6）上更高；但 GPQA（68.4 对 76.8）、AIME’25（72.9 对 74.8）落后。非思考模式下，它在多数基准上超过 Qwen2.5-72B-Instruct，但 MMLU-Redux、C-Eval、IFEval 等通用项仍略低。

8B 的成绩更值得注意：AIME’24 76.0、AIME’25 67.3、MATH-500 97.4、LiveCodeBench 57.5、CodeForces 1785、BFCL 68.1。这个成绩已经超过 DeepSeek-R1-Distill-Qwen-32B 在多数基准上的表现，说明蒸馏把“小模型 + 强教师”的效率做到了很高。

中间尺寸的 14B 和 30B-A3B 也能说明问题：

| 基准 | Qwen3-14B | Qwen3-30B-A3B |
|---|---|---|
| AIME’24 / AIME’25 | 79.3 / 70.4 | 80.4 / 70.9 |
| MATH-500 / LCB v5 | 96.8 / 63.5 | 98.0 / 62.6 |
| CodeForces | 1766 | 1974 |
| BFCL v3 / GPQA | 70.4 / 64.0 | 69.1 / 65.8 |

14B 的 AIME’24 已经接近 32B 的 81.4，30B-A3B 用 3B 激活参数拿到 80.4，基本追平 32B 稠密模型。这正是论文“1/5 激活参数达到稠密水平”在聊天模型上的体现：MoE 的收益不只在基座，后训练之后仍然成立。

![235B-A22B 思考模式的能力地图](images/fig04-benchmarks.png)

*图 4：235B-A22B 在 AIME、LiveCodeBench、CodeForces、BFCL 上领先或接近最强基线，在 GPQA、INCLUDE、MMMLU 上仍有明显差距。*

读这些表时有六个口径要注意：

- **基座 vs 后训练**：基座表是预训练后的分数，聊天表是四阶段后的分数，不能混用；
- **思考 vs 非思考**：同一模型两种模式的分数差异很大，AIME’24 85.7 对 40.1 就是例子；
- **总参数 vs 激活参数**：235B 是总量，22B 是每 token 激活，比较时要说清；
- **AIME 口径**：每题采样 64 次取平均，不是单次 pass@1；
- **跨论文对比**：不同实验室的评测框架、prompt、采样参数不同，不是受控实验；
- **多语言覆盖**：119 种是支持，不是每种都系统评测。

## 12 | 讨论：三个反直觉结果

论文第 4.7 节放了三个实验，比主表更有信息量。

**第一，思考预算的 scaling 是平滑的。** 在数学、代码、STEM 四个基准上调预算，性能随预算增加平滑上升；论文说如果继续把输出长度扩到 32K 以上，还有提升空间。这说明“多想一会儿”不是玄学，而是可测量的推理时 scaling。

**第二，蒸馏比 RL 更划算。** 上面已经给过表：8B 上蒸馏 74.4 / 65.5，RL 67.6 / 55.5，GPU 小时 1,800 对 17,920。更关键的是 Pass@64：蒸馏提升探索上限，RL 不提升。这个结果对资源有限的团队很有吸引力——与其自己跑 RL，不如找一个强教师做 on-policy 蒸馏。

**第三，模式融合和通用 RL 有代价。** 论文在 32B 上逐阶段对比：

| 指标 | 阶段 2 推理 RL | 阶段 3 → 阶段 4 |
|---|---|---|
| ThinkFollow | — | 88.7 → 98.9 |
| ToolUse | 63.3 | 70.4 → 85.5 |
| Arena-Hard | 86.8 | 89.4 → 93.8 |
| AIME’24（思考） | 83.8 | 81.9 → 81.4 |
| LiveCodeBench（思考） | 68.4 | 67.2 → 65.7 |

前三行是收益：模式切换、工具调用、偏好对齐都大幅提升。后两行是代价：AIME’24 掉了 2.4 分，LiveCodeBench 掉了 2.7 分。论文的解释是，通用任务训练更广，可能挤占复杂问题的专项能力；他们**选择接受这个 trade-off**，换取整体通用性。

这一点很重要。很多模型卡只报最终分，Qwen3 把“为了通用性牺牲了多少推理”摆到了台面上。对使用者来说，这意味着“最终版”不一定在每个单项上都最强；如果只做数学题，阶段 2 的模型可能更合适。

## 13 | 长上下文、多语言与局限

**长上下文。** 预训练 32K，推理时用 YARN（scaling factor=4）扩到 128K。RULER 上：

| 模型 | 平均 | 128K |
|---|---|---|
| Qwen3-235B-A22B（非思考） | 95.0 | 90.6 |
| Qwen3-235B-A22B（思考） | 92.2 | 86.0 |
| Qwen3-32B（非思考） | 93.7 | 85.6 |
| Qwen2.5-72B-Instruct | 95.1 | 88.4 |

有意思的是，思考模式在检索类任务上反而更差。论文的解释是：这些任务不依赖推理，思考内容可能干扰检索。14B 的 RULER 平均 94.6，甚至高于 32B 的 93.7，说明长上下文能力不是随参数单调增长。

**多语言。** 论文声称 119 种语言，但评测并没有全覆盖：

| 基准 | 语言数 | 结论 |
|---|---|---|
| Belebele | 80 | 与同尺寸 Gemma 可比，明显强于 Qwen2.5 |
| MMMLU | 14 | 84.3，落后 o1 / Gemini |
| INCLUDE | 44 | 78.7，落后 o1 / Gemini |
| Multi-IF | 8 | 71.9，低于 Gemini 的 77.8 |

Belebele 排除了 42 种未优化语言，所以“119 种”是**支持**，不是“每种都一样好”。这个区别在做多语言产品时很实际：低资源语言能通，但不一定能达到英语水平。

局限可以整理成六条：

| 局限 | 说明 |
|---|---|
| 基础设施不透明 | 未公布 GPU 数、总算力、训练时长 |
| 数据不可复现 | 36T 含数万亿合成 token；实例级配比未公开 |
| 安全章节缺失 | 报告没有系统的红队、危害评估与护栏 |
| 评测口径 | 跨论文对比非受控；AIME 采样 64 次取平均 |
| 能力不均衡 | GPQA、INCLUDE、MMMLU 落后 o1 / Gemini |
| 模式代价 | 思考模式长上下文退化；通用 RL 牺牲部分数学 / 代码 |

开放策略上，Qwen3 全部模型以 Apache 2.0 发布，权重在 Hugging Face、ModelScope、GitHub 同步。Apache 2.0 比 Llama 的社区许可证更宽松，这对商用部署是实打实的差别。但“开放权重”不等于“开放训练”：数据、代码、算力都没有公开。

还有一个明显的空白：这篇报告没有安全章节。Llama 3 有专门的预训练记忆、安全微调、红队、Llama Guard，GPT-4o 有系统卡和 Preparedness 记分卡；Qwen3 只给了能力评测，没有给危害评估、越狱测试或护栏方案。这不代表模型不安全，而是说明这篇报告的重点是“能力与效率”，不是“安全与责任”。对部署方来说，安全测试要自己做。

论文的结论部分还给了三个未来方向：继续扩大预训练、用更高质量和更多样的数据；改进架构与训练方法，做有效压缩和超长上下文；增加 RL 算力，尤其是能从环境反馈中学习的 Agent RL。这三条基本对应了 Qwen3 目前的三个短板：数据、长上下文、Agent 长程能力。

如果把 Qwen3 放回研究脉络，它站在三条线的交汇处：一条是 Qwen2.5 的“数据 + 多语言”路线，一条是 QwQ / DeepSeek-R1 的“长 CoT + RL”路线，一条是蒸馏路线的“强教师带小模型”。Qwen3 的贡献不是发明了某个新算子，而是把这三条线**装进同一个模型家族**：旗舰负责探索上限，蒸馏负责把上限下放，双模式负责让一个 checkpoint 覆盖两种推理成本。

结论可以概括为三句话：

1. **双模式是产品层面的关键创新。** 一个模型、一个 checkpoint，靠 chat template 和 `/think`、`/no_think` 切换快答与慢想，再用思考预算调成本。这比维护两个模型更简单。
2. **后训练的重心从“堆数据”转向“造数据 + 控流程”。** 3,995 对 RL 题、六条冷启动过滤规则、四阶段流水线、三类奖励，说明推理能力是靠数据质量和流程设计拧出来的。
3. **蒸馏是缩小模型最划算的手段。** 8B 上蒸馏比 RL 高 6.8–10.0 分，成本约 1/10；这解释了为什么 Qwen3 小模型能越级打。

用一句话收束：

**Qwen3 把“开源模型要不要同时会思考”这个问题，从“再发一个推理模型”变成了“在同一个模型里加一个开关”；它真正的贡献不是 235B，而是让 0.6B 到 235B 共享同一套后训练与蒸馏方法。它没有全面超过闭源旗舰，但把开放模型的能力 / 成本曲线又往下压了一档。**

## 参考文献

1. Qwen Team. Qwen3 Technical Report. 2025. arXiv:2505.09388.
2. Yang, A., et al. Qwen2.5 Technical Report. 2024. arXiv:2412.15115.
3. Bai, J., et al. Qwen Technical Report. 2023. arXiv:2309.16609.
4. Qwen Team. QwQ-32B: Embracing the Power of Reinforcement Learning. 2025.
5. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. 2025. arXiv:2501.12948.
6. DeepSeek-AI. DeepSeek-V3 Technical Report. 2024. arXiv:2412.19437.
7. Shao, Z., et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. 2024. arXiv:2402.03300.
8. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP 2023. arXiv:2305.13245.
9. Dauphin, Y. N., et al. Language Modeling with Gated Convolutional Networks. ICML 2017.
10. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. 2021. arXiv:2104.09864.
11. Jiang, Z., et al. Pre-RMSNorm and Pre-CRMSNorm Transformers. 2023. arXiv:2305.14858.
12. Dehghani, M., et al. Scaling Vision Transformers to 22 Billion Parameters. ICML 2023.
13. Dai, D., et al. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. 2024. arXiv:2401.06066.
14. Qiu, Z., et al. Global-Batch Load Balancing Loss for Mixture-of-Experts. 2025.
15. Xiong, W., et al. Effective Long-Context Scaling of Foundation Models. 2023. arXiv:2309.16039.
16. Peng, B., et al. YaRN: Efficient Context Window Extension of Large Language Models. 2023. arXiv:2309.00071.
17. An, C., et al. Training-Free Long-Context Scaling of Large Language Models. 2024. arXiv:2402.17463.
18. Bai, S., et al. Qwen2.5-VL Technical Report. 2025. arXiv:2502.13923.
19. Yang, A., et al. Qwen2.5-Math Technical Report. 2024.
20. Hui, B., et al. Qwen2.5-Coder Technical Report. 2024. arXiv:2409.12186.
21. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
22. Kaplan, J., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
23. Dubey, A., et al. The Llama 3 Herd of Models. 2024. arXiv:2407.21783.
24. Meta-AI. The Llama 4 Herd. 2025.
25. OpenAI. GPT-4o System Card. 2024.
26. OpenAI. Learning to Reason with LLMs (o1). 2024.
27. OpenAI. OpenAI o3-mini. 2025.
28. Anthropic. Claude 3.7 Sonnet. 2025.
29. Google DeepMind. Gemini 2.5. 2025.
30. xAI. Grok 3. 2025.
31. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
32. Wang, Y., et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. 2024. arXiv:2406.01574.
33. Gema, A. P., et al. Are We Done with MMLU? 2024. arXiv:2406.04127.
34. Suzgun, M., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. 2022. arXiv:2210.09261.
35. Du, X., et al. SuperGPQA: Scaling LLM Evaluation across 285 Graduate Disciplines. 2025. arXiv:2502.14739.
36. Rein, D., et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. 2023. arXiv:2311.12022.
37. Cobbe, K., et al. Training Verifiers to Solve Math Word Problems. 2021. arXiv:2110.14168.
38. Hendrycks, D., et al. Measuring Mathematical Problem Solving with the MATH Dataset. NeurIPS 2021. arXiv:2103.03874.
39. Lightman, H., et al. Let’s Verify Step by Step. 2023. arXiv:2305.20050.
40. Chen, M., et al. Evaluating Large Language Models Trained on Code. 2021. arXiv:2107.03374.
41. Austin, J., et al. Program Synthesis with Large Language Models. 2021. arXiv:2108.07732.
42. Liu, J., et al. Is Your Code Generated by ChatGPT Really Correct? NeurIPS 2023. arXiv:2305.01210.
43. Cassano, F., et al. MultiPL-E: A Scalable and Polyglot Approach to Benchmarking Neural Code Generation. IEEE TSE 2023.
44. Jain, N., et al. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. 2024. arXiv:2403.07974.
45. Gu, A., et al. CRUXEval: A Benchmark for Code Reasoning, Understanding and Execution. 2024. arXiv:2401.03065.
46. Quan, S., et al. CodeElo: Benchmarking Competition-Level Code Generation of LLMs with Human-Competitive Elo Ratings. 2025.
47. Yan, F., et al. Berkeley Function Calling Leaderboard (BFCL). 2024.
48. Zhou, J., et al. Instruction-Following Evaluation for Large Language Models. 2023. arXiv:2311.07911.
49. Li, T., et al. From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline. 2024. arXiv:2406.11939.
50. Liu, X., et al. AlignBench: Benchmarking Chinese Alignment of Large Language Models. 2023. arXiv:2311.18743.
51. Paech, S. Creative Writing V3. 2024.
52. Wu, Y., et al. WritingBench: A Comprehensive Benchmark for Generative Writing. 2025.
53. Lin, B. Y., et al. ZebraLogic: On the Scaling Limits of LLMs for Logical Reasoning. 2025. arXiv:2502.01100.
54. Zhu, K., et al. AutoLogi: Automated Generation of Logic Puzzles for Evaluating Reasoning Abilities of Large Language Models. 2025.
55. Shi, F., et al. Language Models are Multilingual Chain-of-Thought Reasoners. 2022. arXiv:2210.03057.
56. OpenAI. Multilingual MMLU (MMMLU). 2024.
57. Romanou, A., et al. INCLUDE: Evaluating Multilingual Language Understanding with Regional Knowledge. 2024. arXiv:2411.19762.
58. He, Y., et al. Multi-IF: Benchmarking LLMs on Multi-Turn and Multilingual Instructions Following. 2024. arXiv:2410.15553.
59. Son, G., et al. MT-AIME2024: A Multilingual Math Benchmark. 2025.
60. Wang, X., et al. PolyMath: Evaluating Mathematical Reasoning in Multilingual Contexts. 2025.
61. Hsieh, C.-P., et al. RULER: What’s the Real Context Size of Your Long-Context Language Models? 2024. arXiv:2404.06654.
62. Bandarkar, L., et al. The Belebele Benchmark: A Parallel Reading Comprehension Dataset in 122 Language Variants. 2023. arXiv:2308.16884.
63. Lambert, N., et al. Tülu 3: Pushing Frontiers in Open Language Model Post-Training. 2024. arXiv:2411.15124.
64. Rafailov, R., et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS 2023. arXiv:2305.18290.
65. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
66. Christiano, P., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS 2017. arXiv:1706.03741.
67. Hinton, G., et al. Distilling the Knowledge in a Neural Network. 2015. arXiv:1503.02531.
68. Sanh, V., et al. DistilBERT, a Distilled Version of BERT. 2019. arXiv:1910.01108.
69. Abdin, M., et al. Phi-4 Technical Report. 2024. arXiv:2412.08905.
70. Gemma Team. Gemma 3 Technical Report. 2025.
71. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
72. Wei, J., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.
73. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
74. Schick, T., et al. Toolformer: Language Models Can Teach Themselves to Use Tools. NeurIPS 2023. arXiv:2302.04761.
