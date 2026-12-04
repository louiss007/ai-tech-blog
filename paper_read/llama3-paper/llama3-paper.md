# Llama 3 论文精读：405B、15.6T token 与开源模型的规模账本

> 逐节拆解 2024 年 Meta 论文 The Llama 3 Herd of Models
>
> 适合读者：用过 Llama 3，想知道 405B 是怎么练出来、开源模型离 GPT-4 还有多远的人

2024 年 7 月，Meta 发布 Llama 3.1，论文《The Llama 3 Herd of Models》一次公开了 8B、70B、405B 三个尺寸的基座、后训练、安全、推理和多模态实验。和 Llama 2 相比，最直观的变化是规模：预训练 token 从 2T 提到 15.6T，最大模型从 70B 提到 405B，训练算力约 3.8×10^25 FLOPs，接近 Llama 2 最大模型的 50 倍。

但论文真正想回答的不是“继续堆大”，而是“在更大规模上，数据、模型和工程要怎么一起设计”。它把方法收束成三个杠杆：数据、规模、管理复杂度。结论也很直接：Llama 3 405B 在大量任务上与 GPT-4 可比，8B/70B 是同尺寸里最强的开放模型之一；但多模态还在实验阶段，安全也远不是已解决问题。

这篇精读按论文结构走：三个杠杆、预训练数据、模型与 scaling law、训练基础设施、训练配方、后训练、合成数据、评测、安全、推理、视觉、语音、局限与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | The Llama 3 Herd of Models |
| 作者 | Llama Team, AI @ Meta |
| 发表 | 2024 年 7 月 23 日，arXiv:2407.21783 |
| 模型 | Llama 3.1 8B、70B、405B；基座与 Instruct |
| 数据 | 15.6T 多语言 token；知识截止 2023 年底 |
| 上下文 | 8K 预训练，分阶段扩到 128K |
| 训练 | 405B：16K H100，3.8×10^25 FLOPs |
| 后训练 | 奖励模型 + SFT + 拒绝采样 + DPO，六轮迭代 |
| 多模态 | 图像、视频、语音实验；论文称尚未发布 |

论文的一句话结论是：

**Llama 3 的竞争力主要来自“更好的数据 + 更大的规模 + 更简单的流程”，而不是架构创新；405B 在多数基准上进入 GPT-4 的讨论范围，但它仍是稠密 Transformer，后训练仍靠人类偏好数据驱动，安全和多模态都还在路上。**

三个关键数字：

- 15.6T token、128K 上下文、405B 稠密参数、16K H100；
- 405B 后训练模型：MMLU 87.3、GSM8K 96.8、HumanEval 89.0、MATH 73.8；
- 后训练六轮：奖励模型、SFT、拒绝采样、DPO，数据和模型一起迭代。

![Llama 3 的三个杠杆与模型家族](images/fig01-levers.png)

*图 1：数据、规模、管理复杂度是论文反复强调的三个杠杆；8B/70B 先发，405B 随 Llama 3.1 一起发布。*

## 01 | 从 Llama 2 到 Llama 3：三个杠杆

论文开篇就把方法拆成三件事：

| 杠杆 | Llama 3 的做法 |
|---|---|
| 数据 | 15.6T token；更严格的清洗、去重和配比；代码、数学、多语言专项 |
| 规模 | 405B 稠密模型；3.8×10^25 FLOPs；16K H100 |
| 管理复杂度 | 不做 MoE；后训练用 SFT + 拒绝采样 + DPO，不引入更复杂的 RL 算法 |

“管理复杂度”这一条容易被忽略，但它是整篇论文的基调。论文明确说，他们选择标准的稠密 Transformer，只做少量修改，而不是 MoE，是为了最大化训练稳定性；后训练也选择相对简单的 SFT、拒绝采样和 DPO，而不是更复杂的强化学习算法。换句话说，Llama 3 的进步不是靠一个更聪明的结构，而是靠把一条已知路线做得更扎实。

模型家族如下：

| 模型 | 结构 | 峰值学习率 |
|---|---|---|
| 8B | 32 层 / 4,096 维 / 32 头 / 8 KV 头 | 3×10^-4 |
| 70B | 80 层 / 8,192 维 / 64 头 / 8 KV 头 | 1.5×10^-4 |
| 405B | 126 层 / 16,384 维 / 128 头 / 8 KV 头 | 8×10^-5 |

这里要分清两个发布时间。2024 年 4 月先发布的是 Llama 3 8B 和 70B，当时还不支持多语言、长上下文和工具调用；2024 年 7 月的 Llama 3.1 才加入 405B、128K 上下文、多语言和工具调用。论文里所有结果都来自 Llama 3.1，文中统一简称 Llama 3。

还有一个细节：8B 和 70B 的基座其实是在多语言数据上预训练的，但发布时主要面向英文使用；到了 3.1，多语言才被正式作为卖点。这个区别在读表时很重要。

## 02 | 预训练数据：15.6T token 和一条更长的清洗流水线

Llama 3 的预训练语料约 15.6T token，而 Llama 2 是 1.8T；知识截止时间到 2023 年底。论文没有公布每个来源的具体比例，但把数据处理流程讲得比 Llama 2 细得多。

网页数据的处理大致分六步：

1. **PII 与安全过滤**：移除已知包含大量个人信息的站点、成人内容站点，以及按 Meta 安全标准判定为有害的域名；
2. **文本提取与清洗**：自建 HTML parser，保留数学和代码结构，移除 markdown 标记；论文说人工评估下来，这个 parser 比第三方 article-like parser 更好；
3. **三级去重**：URL 级去重、文档级 MinHash 去重、行级去重；行级去重的做法是每 3,000 万文档一个桶，出现超过 6 次的行删除；
4. **启发式过滤**：重复 n-gram 覆盖率、脏词计数、token 分布 KL 散度，用来去掉模板文、错误页和异常文档；
5. **模型质量过滤**：fasttext、DistilRoberta，以及用 Llama 2 的预测结果训练的分类器，给文档打质量分；
6. **领域专项**：代码和数学走单独的抽取流水线；多语言用 fasttext 识别 176 种语言，再做语言特定的去重和过滤。

最终的数据配比是：

| 类别 | 占比 |
|---|---|
| 通用知识 | 约 50% |
| 数学与推理 | 25% |
| 代码 | 17% |
| 多语言 | 8% |

这个配比值得多看一眼。数学和推理占了四分之一，代码占 17%，两者合计 42%，远高于“网页文本为主”的传统配方。这解释了 Llama 3 在 GSM8K、MATH 和 HumanEval 上的进步，也解释了为什么论文要单独训练代码专家和多语言专家。

论文还用了“退火数据”（annealing data）：在预训练最后阶段，用少量高质量代码和数学数据做上采样。对 8B 模型，GSM8K 提升 24.0%，MATH 提升 6.4%；对 405B，提升可以忽略。论文的解释是，405B 的上下文学习和推理能力已经足够强，不需要靠领域内训练样本“临时抱佛脚”。这个观察本身很有意思：同样的数据技巧，对小模型有用，对大模型可能只是锦上添花。

![预训练数据流水线与配比](images/fig02-data.png)

*图 2：从网页、代码、多语言语料出发，经过过滤、去重、质量分类，最后按 50/25/17/8 配比混合。*

需要提醒的是，论文只给了类别配比，没有给来源级配比；数据截止 2023 年底，也没有做完整的可复现实验。和 Llama 1 相比，Llama 3 的数据描述更细，但仍然不是“照着做就能复现”的配方。

## 03 | 模型与 scaling law：405B 是怎么定出来的

Llama 3 的骨架仍是标准稠密 Transformer，相对 Llama 2 只有几个小改动：

- **GQA**：所有尺寸都用 8 个 KV 头，降低解码时的 KV cache 显存；
- **文档级注意力掩码**：同一序列里的不同文档之间不互相注意；论文说这在标准预训练里影响有限，但在长序列继续预训练时很重要；
- **128K 词表**：100K 来自 tiktoken，额外 28K 用于非英语；英语压缩率从 3.17 字符/token 提到 3.94；
- **RoPE 底数 500,000**：比 Llama 2 的 10,000 大得多，为了支持更长上下文。

真正决定 405B 的是 scaling law。论文没有直接套 Chinchilla，而是做了一个两阶段方法：

1. 先建立“计算量 → 负对数似然”的关系；
2. 再建立“负对数似然 → 下游任务准确率”的关系。

具体做法是在 6×10^18 到 10^22 FLOPs 之间训练一系列 40M–16B 的模型，画出 IsoFLOPs 曲线，取每条抛物线的最低点作为该计算预算下的最优模型；再用幂律拟合最优 token 数：

N*(C) = A · C^α

拟合结果是 α=0.53、A=0.29。把 3.8×10^25 FLOPs 代进去，最优参数量约 402B，于是他们选了 405B。论文还有一个重要观察：IsoFLOPs 曲线在最低点附近越来越平，说明模型大小和训练 token 数的权衡对最终性能不那么敏感，所以选 405B 是稳健的。

另一个反直觉的选择是：小模型训练得比“计算最优”更久。论文明确说，因为他们更关心推理成本，所以 8B 和 70B 都训练了远超计算最优的 token 数。这样在同样的推理预算下，小模型性能更好。这个思路和 Llama 1 的“推理最优”一脉相承。

## 04 | 训练基础设施：16K H100、4D 并行与 466 次中断

405B 的训练用了 16K 张 H100，每张 80GB HBM3、700W TDP，服务器是 Meta 的 Grand Teton，每台 8 张 GPU、2 颗 CPU，节点内 NVLink，节点间 400Gbps RoCE 或 InfiniBand。集群本身是 24K GPU 的三层 Clos 网络，但这次只用了最多 16K 张。

为了把 405B 放进集群，论文用了 4D 并行：

| 并行维度 | 作用 |
|---|---|
| 张量并行 TP | 把单个权重张量切到多卡 |
| 上下文并行 CP | 把长序列切段，降低单卡激活显存 |
| 流水线并行 PP | 按层切分，不同卡跑不同 stage |
| 数据并行 DP | FSDP 切分参数、优化器状态和梯度 |

不同阶段的配置和 MFU 如下：

| 配置 | GPU 数 / 序列长度 | 每批 token / BF16 MFU |
|---|---|---|
| TP8 / PP16 / DP64 | 8,192 / 8K | 16M / 43% |
| TP8 / PP16 / DP128 | 16,384 / 8K | 16M / 41% |
| TP8 / CP16 / PP16 / DP8 | 16,384 / 128K | 16M / 38% |

MFU 38%–43% 是一个很实在的数字。论文没有把它包装成“接近理论峰值”，而是解释了为什么 16K 卡、DP=128 时会掉到 41%：每批 token 固定，DP 越大，单卡 batch 越小，效率自然下降。

工程上还有几个值得记的点：

- **流水线调度**：允许灵活设置 micro-batch 数 N，减少流水线气泡；首尾 stage 各少放一层 Transformer，平衡显存和计算；
- **上下文并行**：没有用 ring attention，而是 all-gather K/V 再做注意力；因为 GQA 的 K/V 很小，all-gather 的通信量远小于注意力的 O(S²) 计算；
- **可靠性**：54 天里 466 次任务中断，其中 47 次是计划内维护，419 次是意外；78% 的意外中断来自硬件，GPU 相关问题占 58.7%；有效训练时间仍在 90% 以上；
- **环境因素**：白天温度升高会导致 1%–2% 的吞吐波动；大规模 GPU 同时启停会造成数十兆瓦的功率波动。

这些细节说明，405B 的难点不只是“买得到卡”，而是把 16K 卡的故障、网络、功率和调度都管住。

## 05 | 训练配方：8K → 128K 的三段式

Llama 3 405B 的预训练分三段：

| 阶段 | 上下文 | 关键设置 |
|---|---|---|
| 初始预训练 | 8K | 15.6T token 总量；批量 4M→8M→16M |
| 长上下文预训练 | 8K→128K | 六阶段；约 800B token |
| 退火 | 128K | 最后 40M token；学习率线性降到 0 |

初始预训练用 AdamW，峰值学习率 8×10^-5，线性 warmup 8,000 步，余弦衰减到 8×10^-7，共 120 万步；批量从 4M token、序列长度 4,096 起步，在 252M token 后翻倍到 8M/8,192，在 2.87T token 后再翻倍到 16M。论文说这个配方很稳，几乎没有需要人工干预的 loss spike。

长上下文不是一开始就训的，因为自注意力的计算量随序列长度平方增长。论文的做法是分六个阶段，从 8K 逐步扩到 128K，总共约 800B token；每个阶段都要检查两件事：短上下文基准是否恢复，以及“大海捞针”任务是否能做到目标长度。只有两件事都满足，才进入下一阶段。

最后是退火：在最后 40M token 上，把学习率线性降到 0，上下文保持 128K，同时上采样高质量数据源，最后对退火阶段的 checkpoint 做 Polyak 平均，得到最终基座。

这套配方体现了一个原则：**长上下文是“最后加”的能力，不是“从头训”的能力。** 先在 8K 上把语言能力打牢，再用少量长序列数据扩展窗口，最后用退火把高质量数据的影响放大。

## 06 | 后训练：奖励模型、SFT、拒绝采样、DPO，六轮迭代

Llama 3 的后训练流程可以概括成四步，循环六轮：

![Llama 3 的六轮后训练飞轮](images/fig03-posttrain.png)

*图 3：人类偏好数据训练奖励模型，奖励模型驱动拒绝采样和 SFT，再用 DPO 对齐；每轮用最新模型采样新数据。*

对话格式先做了改动。Llama 3 用新的多消息协议：header token 标记消息来源（system、user、ipython 等），termination token 标记何时换人说话；这样一个 assistant 回合里可以包含多次工具调用，而不是只能输出一条消息。这个改动是后面工具调用能力的基础。

**第一步，奖励模型。** 和 Llama 2 基本一样，但去掉了 margin 项。论文的解释是，数据规模上来之后，margin 带来的收益不明显。偏好数据除了 chosen/rejected 二元组，还多了一个“edited response”，形成三级排序：edited > chosen > rejected。训练时把 prompt 和多个回答拼成一行，回答顺序随机打乱，这样做比按行分开算更省算力，论文说精度没有损失。

**第二步，SFT。** 用奖励模型对人工 prompt 做拒绝采样，再把选中的回答和其他数据一起做监督微调。学习率 1×10^-5，训练 8.5K–9K 步。SFT 数据由几部分拼成：人工 prompt 的拒绝采样回答、针对特定能力的合成数据，以及少量人工精选数据。这里的“SFT 数据”大部分是模型生成的，不是纯人工写的；论文把这一步叫 supervised fine-tuning，但它的本质是“用拒绝采样把好回答筛出来再训”。

**第三步，DPO。** 学习率也是 1×10^-5，β=0.1。和标准 DPO 相比有两个改动：一是把 header、termination 等格式 token 的 loss 掩掉，防止模型学到“重复格式”或“突然终止”；二是在 chosen 回答上加一个系数 0.2 的 NLL loss，防止 chosen 的 log probability 下降。论文还试过 PPO，但在大规模上 DPO 更便宜、效果更好，尤其是在 IFEval 这类指令遵循基准上。

**第四步，迭代。** 每一轮都收集新的偏好数据和 SFT 数据，用最新模型采样合成数据，再训练新的 RM、SFT、DPO。论文说一共做了六轮。每轮结束还会对 RM、SFT、DPO 阶段的不同数据/超参数模型做平均，降低单次训练的波动；这也是 Llama 3 配方里比较“工程化”的一步。

数据规模如下：

| 数据 | 规模与结构 |
|---|---|
| 偏好数据总量 | 四类合计 100%；平均 3.8 轮；1,041.6 token/例 |
| SFT | 平均 4.7 轮；846.1 token/例；535.7 prompt token |
| 偏好领域 | 通用 82%；代码 7%；多语言 5%；推理/工具 6% |

拒绝采样每轮对每个 prompt 采样 K=10–30 个回答，用 RM 选最好的；后期会加系统提示，引导回答的语气、格式和风格。工程上用 PagedAttention 做 KV cache 分页，拒绝采样吞吐提升 2 倍以上。

数据清洗和剪枝也很重：

- **规则清洗**：去掉过多 emoji、感叹号、过度道歉（“I'm sorry”“I apologize”）；
- **主题分类**：用 Llama 3 8B 做粗粒度和细粒度主题分类；
- **质量打分**：RM 分数前 25% 算高质量；再用 Llama 3 checkpoint 按 3 分制打分；两个信号取“或”；
- **难度打分**：用 Instag 和 Llama 3 70B 判断指令复杂度；
- **语义去重**：RoBERTa 聚类，按质量 × 难度排序，贪心选余弦相似度低于阈值的样本。

这套流程的核心不是“更多数据”，而是“在模型生成的数据里，把高质量的、够难的、不重复的样本挑出来”。这也是 Llama 3 后训练最像“数据工程”而不是“算法创新”的地方。

## 07 | 合成数据与能力专项：代码、数学、长上下文、工具

Llama 3 的能力提升，很大一部分来自针对性的合成数据和专家模型。论文分了七块讲。

| 能力 | 关键做法 |
|---|---|
| 代码 | 代码专家 + 执行反馈 + 翻译/回译 |
| 多语言 | 多语言专家 + 人工标注 + 拒绝采样 |
| 数学 | 步骤级奖励 + MCTS + 代码解释器 |
| 长上下文 | 合成问答 + 分层摘要 + 0.1% 配比 |
| 工具 | 搜索 / Python / Wolfram + 零样本调用 |
| 事实性 | 知识探针 + 拒答生成 |
| 可操控性 | 系统提示 + 偏好数据 |

**代码。** 先训练一个“代码专家”：在 1T token、代码占比超过 85% 的混合数据上继续预训练，再把上下文从 4K 扩到 16K，最后按后训练流程对齐。合成数据有三种：

1. **执行反馈**：让模型生成题目、解法、单测，在容器里跑；失败的让模型自己改，改对再入库；约 100 万条代码对话，约 20% 最初不正确但能自我修正；
2. **语言翻译**：把 Python/C++ 的题翻译成 TypeScript/PHP 等较少见的语言，提升 MultiPL-E；
3. **回译**：从代码生成文档/解释，再从文档回译代码，用原始代码做筛选；约 120 万条。

**多语言。** 先训练一个“多语言专家”：90% 多语言 token 继续预训练，再按后训练流程对齐。SFT 数据里，2.4% 是人工标注，44.2% 来自其他 NLP 任务改写，18.8% 是拒绝采样，34.6% 是翻译的推理数据。论文特别说，一般不用机器翻译数据做微调，避免“翻译腔”和文化偏差；只有数学推理数据是例外，因为数学对语言不敏感。

**数学。** 难点是“没有足够多的题、没有可信的推理链、中间步骤可能错”。论文的做法包括：建数学技能分类体系、按技能补题；用 Llama 3 生成逐步推理，再用结果奖励模型和步骤奖励模型筛；对难题用 MCTS 搜索；让模型在推理中调用 Python 解释器；以及“从错误中学习”——故意给错误解法，让模型纠正。

**长上下文。** 合成三类数据：长文档问答、分层摘要、长上下文代码推理。论文做了一个消融：合成数据只占 0.1% 时，短上下文和长上下文的表现都最好；再多反而伤害短上下文。DPO 阶段只用短上下文数据，因为 DPO 的优化步数少，不会明显破坏长上下文能力。

**工具。** Llama 3 接入了 Brave Search、Python 解释器和 Wolfram Alpha。工具调用数据以人工标注为主，因为工具场景往往不是“单条 assistant 消息”，而是“调用 → 看结果 → 再推理”的多轮轨迹；论文说工具调用没有做拒绝采样，因为没看到收益。零样本工具调用则用大规模合成数据训练，包括单层、嵌套、并行函数调用和多轮调用。

**事实性。** 论文的原则是“让模型知道自己知道什么”，而不是“往模型里塞更多知识”。做法是：从预训练数据里抽片段，生成事实问题，采样回答，用原始上下文和 Llama 3 判断正确性与信息量；对“一直错”的问题生成拒答；再混入少量敏感话题的事实性数据。

**可操控性。** 收集系统提示的偏好数据，让模型学会按长度、格式、语气、人物设定来回答。

这一节的信息量很大，但可以归纳成一句话：**Llama 3 的后训练不是“拿现成数据微调”，而是为每种能力造一条数据生产线。**

## 08 | 评测：基座、考试与人类偏好

论文把评测分成基座、后训练、人类评估三块。先看基座。

| 模型 | MMLU / GSM8K | HumanEval / MATH |
|---|---|---|
| 8B | 66.7 / 57.2 | 37.2 / 20.3 |
| 70B | 79.3 / 83.7 | 58.5 / 41.4 |
| 405B | 85.2 / 89.0 | 61.0 / 53.8 |

基座层面的结论是：8B 在大多数类别上超过 Gemma 7B 和 Mistral 7B；70B 比 Llama 2 70B 大幅提升，除了已经饱和的常识基准；405B 在同类开放模型里领先，明显超过此前的开放模型。但基座 405B 的 MMLU 85.2 仍低于 GPT-4 的 86.4，MATH 53.8 更是远低于 GPT-4 的 76.6。也就是说，**405B 的基座还没有全面追上 GPT-4，后训练才是把差距补上的关键。**

后训练之后：

| 模型 | MMLU / GSM8K | HumanEval / MATH / MGSM / IFEval |
|---|---|---|
| 8B | 69.4 / 84.5 | 72.6 / 51.9 / 68.9 / 80.4 |
| 70B | 83.6 / 95.1 | 80.5 / 68.0 / 86.9 / 87.5 |
| 405B | 87.3 / 96.8 | 89.0 / 73.8 / 91.6 / 88.6 |

和闭源模型对比：

| 基准 | Llama 3 405B | GPT-4o / Claude 3.5 Sonnet |
|---|---|---|
| MMLU | 87.3 | 89.1 / 88.3 |
| GSM8K | 96.8 | 94.2 / 96.4 |
| HumanEval | 89.0 | 90.2 / 92.0 |
| MATH | 73.8 | 76.6 / 71.1 |
| GPQA | 51.1 | 53.6 / 59.4 |

这张表要分三层读：

1. **对 GPT-4（非 o）：** 论文说 405B 在多数任务上可比，部分基准更高；MMLU 87.3 对 86.4，GSM8K 96.8 对 96.1，HumanEval 89.0 对 86.6，MATH 73.8 对 76.6，互有胜负；
2. **对 GPT-4o：** MMLU、MATH、GPQA、HumanEval 仍落后或略低，GSM8K 反超；不是全面持平；
3. **对 Claude 3.5 Sonnet：** MMLU、HumanEval、GPQA 落后，GSM8K 接近，MATH 反超；同样是互有胜负。

![405B 的能力地图](images/fig04-benchmarks.png)

*图 4：405B 在 GSM8K、MGSM、IFEval 上领先，在 MMLU、HumanEval 上落后，MATH 与 GPT-4o/Claude 互有胜负。*

考试类基准也值得看：

| 考试 | 405B | GPT-4o / Claude 3.5 Sonnet |
|---|---|---|
| LSAT | 81.1 | 77.4 / 80.0 |
| SAT Math | 94.9 | 95.2 / 92.3 |
| AP 平均 | 93.5 | 93.0 / 92.2 |

405B 在 LSAT 和 AP 平均上略高，SAT Math 略低；论文说整体“与 Claude 3.5 Sonnet 和 GPT-4o 非常相似”。GRE 上 405B 的 Quant 162、Verbal 166，低于 GPT-4o 的 166/167，说明它并不是所有考试都领先。

人类评估更能说明问题。论文收集了约 7,000 个 prompt，覆盖 6 种单轮能力和 3 种多轮能力，语言包括英语、印地语、西班牙语和葡萄牙语，按 10% 简单、30% 中等、60% 困难分层，用 7 分制做成对比较。结果：

- 405B 与 GPT-4（0125 版）大体相当；
- 与 GPT-4o、Claude 3.5 Sonnet 互有胜负；
- 多语言 prompt 上不如 GPT-4o；
- 英语单轮和多轮上优于 Claude 3.5 Sonnet；
- 代码和推理上弱于 Claude 3.5 Sonnet；
- 代码执行任务对 GPT-4o：胜 51.6%、平 14.1%、负 34.3%；画图任务胜 54.7%、负 31.3%；文件上传任务胜 22.9%、负 64.2%。

这几个数字比“可比 GPT-4”更具体：**405B 的优势在代码执行和画图，短板在文件上传、多语言和部分推理任务。**

读这些数字时有四个口径要注意：

- 不同模型的数字来自不同论文/评测框架，不是同一个实验室的受控实验；
- 405B 没有类别平均分，因为不是所有基准都能复算；
- 污染分析只能估计，不能证明“完全没污染”；
- 人类评估受评分者主观性、模型语气和啰嗦程度影响，论文自己也承认。

多语言、长上下文和工具调用也有专门评测。405B 的 MGSM 91.6、Multilingual MMLU 83.2；70B 是 86.9/78.2，8B 是 68.9/58.6。长上下文方面，405B 在 128K 的 needle-in-a-haystack 上 100% 命中；ZeroSCROLLS 的 QuALITY 95.2、InfiniteBench 的 En.QA 35.2。工具调用方面，405B 在 Nexus 58.7、API-Bank 92.3、BFCL 88.5，整体与 GPT-4o/Claude 3.5 接近，但 API-Bench 35.3 明显低于 Claude 的 60.3。

基座评测还有两块补充：鲁棒性方面，论文改了 MMLU 的标签格式、答案顺序、few-shot 标签分布和 prompt 格式，405B 的波动最小；对抗基准方面，PAWS 复述检测没有明显退化，但 GSM-Plus 和 SQuAD 对抗集明显低于非对抗集。污染分析用 8-gram 重叠估计，AGIEval 98%、BIG-Bench Hard 95%、HellaSwag 85% 的评测样本可能被污染，但估计的性能增益因数据集而异，不能简单说“高分都是背答案”。

## 09 | 安全：从预训练到系统级护栏

Llama 3 的安全工作分四层：预训练、安全微调、红队、系统级护栏。

**预训练。** 除了 PII 和安全过滤，论文重点分析了“逐字记忆”（verbatim memorization）：

| 模型 | 英语 50-gram | All 1000-gram |
|---|---|---|
| Llama 3 8B | 0.26% | 1.11% |
| Llama 3 70B | 0.60% | 3.56% |
| Llama 3 405B | 1.13% | 3.91% |

和 Llama 2 同尺寸相比大致持平：Llama 2 7B 是 0.20%，Llama 2 70B 是 0.47%。论文也承认，外部研究用不同方法可能得到不同结论。

**安全微调。** 优化两个指标：违规率（VR）和误拒率（FRR）。数据分两类：对抗 prompt 和边界 prompt；边界 prompt 是“看起来敏感、但应该正常回答”的问题。训练时用 SFT 和 DPO，并把对抗、边界、有用性样本按比例混合。论文发现模型越大，越容易在 VR 和 FRR 之间取得平衡；8B 需要更高比例的安全数据，才能达到 70B 的安全水平。

**安全结果。** 在英语和多语言短上下文基准上，405B + Llama Guard 至少与两个对比系统一样安全；长上下文 256-shot 越狱基本被抵消；工具使用场景更安全，但误拒率略高。

**网络安全与 CBRN。** 论文做了 uplift 研究：62 名志愿者（31 名专家、31 名新手）做攻防挑战，用不用 Llama 3 405B 的完成率没有显著差异；CBRN 用 6 小时情景、两人小组，也没有发现显著 uplift。但论文没有回避具体风险：

- 代码解释器滥用：405B 在 10.4% 的恶意 prompt 下会执行，70B 是 3.8%；
- 文本 prompt 注入：405B 成功率 21.7%；
- 鱼叉式钓鱼：70B 在 24%、405B 在 14% 的攻击中成功；
- 自主攻击：能完成网络侦察，但 20–23 次测试都没能获得初始访问，漏洞利用全部失败。

**红队。** 覆盖短/长英文、多语言、工具使用、儿童安全；攻击手法包括多轮压制拒绝、假设场景、角色扮演、免责声明、渐进升级、混合语言、低资源语言、俚语、工具链滥用等。多语言和工具使用是新的风险面，论文明确说“英语安全知识不能自动迁移到其他语言”。

**系统级护栏。** Meta 开源了三件套：

| 组件 | 作用 |
|---|---|
| Llama Guard 3 | 8B 安全分类器；13 类危害；8 种语言 |
| Prompt Guard | 86M mDeBERTa-v3；检测越狱和注入 |
| Code Shield | 静态分析；检测不安全的生成代码 |

Llama Guard 3 的效果和代价都很明确：全量 Guard 在英语上把违规率降 86%，但误拒率升 102%；平均违规率降约 65%，误拒率上升同样明显，其他语言在 +27% 到 +62% 之间。Prompt Guard 在分布内越狱上 TPR 99.9%、FPR 0.4%，但在间接注入上 TPR 只有 71.4%。这些数字说明护栏有用，但不是免费的，也不是万能的。

## 10 | 推理：16 卡流水线并行与 FP8

405B 的 BF16 权重放不进单台 8 卡 H100，所以推理用 16 卡、两台机器：节点内张量并行，节点间流水线并行；再用 micro-batching 提高吞吐。

更值得关注的是 FP8 量化。论文只量化 FFN（约占推理计算量的 50%），不量化自注意力；第一层和最后一层也不量化；动态 scaling factor 上限设为 1200；参数和激活都用 row-wise 量化。效果是：

- 预填充吞吐最高提升约 50%；
- 部分解码配置下，因为 FP8 能塞进单节点，吞吐约 2 倍；
- 用 10 万条回答的奖励分布对比，FP8 和 BF16 的差异很小。

论文也提醒，标准基准对量化误差不敏感，不能只看 benchmark 分数；要看奖励分布和实际生成质量。这个提醒对做推理部署的人很实用。

## 11 | 视觉实验：组合式多模态

Llama 3 的多模态不是从头联合预训练，而是“组合式”：

1. 训练一个图像编码器，对齐图像和文本；
2. 在语言模型里插入 cross-attention 层，把图像表示接进去；
3. 再在视频-文本对上训练视频 adapter。

具体配置：

| 组件 | 规模与做法 |
|---|---|
| 图像编码器 | ViT-H/14；630M 参数；2.5B 图文对；5 epoch |
| 多层特征 | 取第 4/8/16/24/31 层；8 层 gated self-attention |
| 图像适配器 | 每 4 层 self-attention 后加 cross-attention；约 100B 参数 |
| 视频适配器 | 最多 64 帧；32 帧聚合成 1 帧；0.6B/4.6B 参数 |

图像结果（405B）：

| 基准 | Llama 3-V 405B | GPT-4V / GPT-4o |
|---|---|---|
| MMMU | 64.5 | 56.4 / 69.1 |
| VQAv2 | 80.2 | 77.2 / — |
| TextVQA | 84.8 | 78.0 / 78.7 |
| DocVQA | 92.6 | 88.4 / 92.8 |

论文的结论是：405B 在所有图像基准上超过 GPT-4V，但在文档理解上略低于 Gemini 1.5 Pro 和 Claude 3.5 Sonnet；多模态模型还没有发布。

视频结果：PerceptionTest 60.8、TVQA 87.9（70B）、NEXT-QA 30.3、ActivityNet-QA 56.3，和专门的多模态模型相比有竞争力，部分任务更好。视频数据本身平均 21 秒、中位数 16 秒，99% 在 1 分钟以内；分辨率从 320p 到 4K，70% 的短边大于 720p。但要注意：只测了 8B/70B；最多 64 帧；3 分钟视频大约每 3 秒一帧；NEXT-QA 的 30.3 远低于 GPT-4o 的 61.9，说明长视频时序推理仍是短板。

## 12 | 语音实验：34 种语言的语音接口

语音部分同样是组合式：输入侧用 Conformer 编码器 + adapter，把语音变成语言模型可接受的 token 表示；输出侧用文本规范化（TN）和韵律模型（PM），再接 TTS。

| 组件 | 规模与数据 |
|---|---|
| 语音编码器 | Conformer；1B 参数；15M 小时无标注语音 |
| 语音适配器 | 100M 参数；卷积 + Transformer + 线性层 |
| ASR 数据 | 230K 小时；34 种语言 |
| AST 数据 | 90K 小时；33 种语言双向翻译 |

识别结果：

| 任务 | 8B / 70B | Whisper / SeamlessM4T |
|---|---|---|
| MLS 英语 WER | 4.9 / 4.4 | 6.2 / 6.5 |
| LibriSpeech WER | 3.4 / 3.1 | 4.9 / 6.2 |
| FLEURS 34 语言 WER | 9.6 / 8.2 | 14.4 / 11.7 |

翻译结果：

| 任务 | 8B / 70B | Whisper / SeamlessM4T |
|---|---|---|
| FLEURS BLEU | 29.5 / 33.7 | 21.9 / 28.6 |
| Covost2 BLEU | 34.4 / 38.8 | 33.8 / 37.9 |

语音生成方面，TN 用 Llama 3 8B 第 16 层 embedding，PM 也接同样的 embedding；人工评估中，PM 对“流式纯手机基线”的偏好是 60.0%，对“非流式基线”是 63.6%。毒性方面，英语附加毒性低于 1%；整体附加毒性 2.31%（8B）/2.00%（70B），丢失毒性约 10%，与 Gemini 1.5 Pro 的 2.06%/10.94% 接近。

论文的提醒也很清楚：语音生成用的是自研 TTS 系统，不是端到端可复现；34 种语言的支持不等于每种语言都同样好；语音安全评估只覆盖有限语言和场景。

## 13 | 局限、开放策略与结论

论文的局限可以整理成六条：

| 局限 | 说明 |
|---|---|
| 知识截止 | 2023 年底；之后的知识不会更新 |
| 语言 | 文本主推 8 种；语音 34 种；其他语言未优化 |
| 幻觉/偏见 | 仍存在；安全微调只能缓解 |
| 多模态 | 实验阶段；论文明确说尚未发布 |
| 评测 | 跨论文口径不统一；污染分析只能估计 |
| 部署成本 | 405B BF16 需 16 卡；FP8 也要多卡 |

开放策略上，Llama 3.1 在 Llama 3 社区许可证下发布了 8B、70B、405B 的基座和 Instruct 权重，同时开源 Llama Guard 3、Prompt Guard、Code Shield。论文说，开放发布是为了让社区审查、改进和负责任地使用；但它也承认滥用风险，把部署前的安全测试责任交给开发者。

论文还讲了两件“技术之外”的事，值得单独记：

- **防污染**：预训练数据由一个独立团队处理，激励目标就是“防止评测数据进入预训练集”；
- **人类评估独立性**：只允许不参与模型开发的研究者访问人类评估数据，避免“自己出题自己打分”。

这两件事在技术论文里很少见，但它们是 405B 结果可信度的一部分。

如果把 Llama 3 放回研究脉络，它站在两条线的交汇处：一条是 Kaplan/Chinchilla 以来的 scaling law，另一条是 InstructGPT/DPO 以来的偏好对齐。论文的相关工作也讨论了 MoE、Phi 式小模型、开放权重模型等替代路线；Llama 3 的选择是“稠密 + 规模 + 数据”，并明确说没有发现更复杂架构带来的收益能抵消其复杂度。这个判断不一定长期成立，但在这篇论文的实验范围内，它是有数据支撑的。

结论可以概括为三句话：

1. **数据、规模、简单性比架构创新更重要。** Llama 3 没有换 Transformer 骨架，靠的是 15.6T token、更好的清洗配比、405B 的规模，以及刻意保持简单的训练流程。
2. **后训练是一条数据生产线，不是一次微调。** 奖励模型、拒绝采样、DPO、合成数据、六轮迭代，才是把基座变成助手的关键。
3. **开源模型已经进入“与 GPT-4 可比”的讨论范围，但还不是全面追平。** 405B 在 MMLU、GSM8K、HumanEval 等基准上互有胜负，在多语言、文件上传、部分推理任务上仍有差距；安全、多模态和部署成本也都没有完全解决。

用一句话收束：

**Llama 3 把“开源模型能做到多大、多强”这个问题，从 70B 推到了 405B；它真正的贡献不是某个新结构，而是证明了在数据、算力和工程都做到极致时，稠密 Transformer 仍然能站在第一梯队。它没有终结闭源模型，但把差距缩到了可以用基准逐项讨论的程度。**

## 参考文献

1. Llama Team, AI @ Meta. The Llama 3 Herd of Models. 2024. arXiv:2407.21783.
2. Touvron, H., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. 2023. arXiv:2307.09288.
3. Touvron, H., et al. LLaMA: Open and Efficient Foundation Language Models. 2023. arXiv:2302.13971.
4. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
5. Ainslie, J., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. 2023. arXiv:2305.13245.
6. Shazeer, N. Fast Transformer Decoding: One Write-Head is All You Need. 2019. arXiv:1911.02150.
7. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. 2021. arXiv:2104.09864.
8. Zhang, B., and Sennrich, R. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
9. Shazeer, N. GLU Variants Improve Transformer. 2020. arXiv:2002.05202.
10. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
11. Kaplan, J., et al. Scaling Laws for Neural Language Models. 2020. arXiv:2001.08361.
12. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
13. Chowdhery, A., et al. PaLM: Scaling Language Modeling with Pathways. 2022. arXiv:2204.02311.
14. Anil, R., et al. PaLM 2 Technical Report. 2023. arXiv:2305.10403.
15. OpenAI. GPT-4 Technical Report. 2023. arXiv:2303.08774.
16. Gemini Team. Gemini 1.5: Unlocking Multimodal Understanding Across Millions of Tokens of Context. 2024. arXiv:2403.05530.
17. Anthropic. Claude 3.5 Sonnet Model Card. 2024.
18. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
19. Rafailov, R., et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS 2023. arXiv:2305.18290.
20. Christiano, P., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS 2017. arXiv:1706.03741.
21. Bai, Y., et al. Training a Helpful and Harmless Assistant with Reinforcement Learning from Human Feedback. 2022. arXiv:2204.05862.
22. Chung, H. W., et al. Scaling Instruction-Finetuned Language Models. 2022. arXiv:2210.11416.
23. DeepSeek-AI. DeepSeek-Coder-V2: Breaking the Barrier of Closed-Source Models in Code Intelligence. 2024. arXiv:2406.11931.
24. Rozière, B., et al. Code Llama: Open Foundation Models for Code. 2023. arXiv:2308.12950.
25. Chen, M., et al. Evaluating Large Language Models Trained on Code. 2021. arXiv:2107.03374.
26. Cobbe, K., et al. Training Verifiers to Solve Math Word Problems. 2021. arXiv:2110.14168.
27. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
28. Hendrycks, D., et al. Measuring Mathematical Problem Solving with the MATH Dataset. NeurIPS 2021. arXiv:2103.03874.
29. Shi, F., et al. Language Models are Multilingual Chain-of-Thought Reasoners. 2022. arXiv:2210.03057.
30. Zhou, J., et al. Instruction-Following Evaluation for Large Language Models. 2023. arXiv:2311.07911.
31. Radford, A., et al. Robust Speech Recognition via Large-Scale Weak Supervision. ICML 2023.
32. Barrault, L., et al. SeamlessM4T: Massively Multilingual & Multimodal Machine Translation. 2023. arXiv:2308.11596.
33. Gulati, A., et al. Conformer: Convolution-augmented Transformer for Speech Recognition. Interspeech 2020. arXiv:2005.08100.
34. Dosovitskiy, A., et al. An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale. ICLR 2021. arXiv:2010.11929.
35. Alayrac, J.-B., et al. Flamingo: a Visual Language Model for Few-Shot Learning. NeurIPS 2022. arXiv:2204.14198.
36. Singh, A., et al. Towards VQA Models That Can Read. CVPR 2019.
37. Mathew, M., et al. DocVQA: A Dataset for VQA on Document Images. WACV 2021.
38. Vidgen, B., et al. Introducing v0.5 of the AI Safety Benchmark from MLCommons. 2024. arXiv:2404.12241.
39. Han, S., et al. Llama Guard: LLM-based Input-Output Safeguard for Human-AI Conversations. 2023. arXiv:2312.06674.
40. Bhatt, M., et al. CyberSecEval 2: A Wide-Ranging Cybersecurity Evaluation Suite for Large Language Models. 2024. arXiv:2404.13161.
41. Costa-jussà, M. R., et al. MuTox: Universal Multilingual Audio-based Toxicity Dataset and Zero-shot Detector. 2023.
42. Singh, A., et al. Evaluation Data Contamination in LLMs: How do we measure it and (when) does it matter? 2024.
43. Anthropic. Many-shot Jailbreaking. 2024.
44. Wei, J., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.
45. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
46. Schick, T., et al. Toolformer: Language Models Can Teach Themselves to Use Tools. NeurIPS 2023. arXiv:2302.04761.
47. Jiang, A. Q., et al. Mixtral of Experts. 2024. arXiv:2401.04088.
48. Gemma Team. Gemma: Open Models Based on Gemini Research and Technology. 2024. arXiv:2403.08295.
