# Qwen2 论文精读：7T token、GQA 与 57B-A14B 的开源拐点

> 逐节拆解 2024 年的《Qwen2 Technical Report》
>
> 适合读者：用过 Qwen2，想知道 7T token 怎么配、GQA 省了多少 KV cache、57B-A14B 怎么从 7B upcycle、DPO 为什么取代 PPO 的读者

2024 年 6 月，阿里 Qwen 团队发布 Qwen2，一共 5 个尺寸：0.5B、1.5B、7B、57B-A14B、72B；其中 4 个稠密模型，1 个 MoE 模型。7 月 15 日，团队把训练细节写成《Qwen2 Technical Report》挂上 arXiv（2407.10671）。

这份报告只有二十页左右，比 Qwen1 的报告短，但信息密度更高。它最容易被记住的数字是“7T token”，更重要的变化是四条：**全系改用 GQA、MoE 走“从 7B upcycle”的细粒度路线、对齐从 PPO 换成 DPO、上下文从 32K 训练外推到 128K**。再加上约 30 种语言、代码和数学数据的加量，Qwen2 从“中文友好的开源模型”变成了“能在 7B / 72B 等主流尺寸上和 Llama 3 正面比的开源模型家族”。

这篇精读按论文结构走：模型家族、分词器与架构、MoE、预训练数据、长上下文、后训练数据、SFT 与 RLHF、基座评测、指令模型评测、自建中英文评测、长上下文评测、多语言与安全、污染分析、讨论与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Qwen2 Technical Report |
| 作者 | Qwen Team, Alibaba Group（An Yang、Baosong Yang、Binyuan Hui 等，按名字字母排序） |
| 发表 | 2024 年 7 月 15 日，arXiv:2407.10671；模型于 2024 年 6 月发布 |
| 基座 | Qwen2-0.5B、1.5B、7B、72B（稠密）；Qwen2-57B-A14B（MoE） |
| 对话 | 每个尺寸都有对应的 Qwen2-Instruct |
| 数据 | 超过 7T token；0.5B 用 12T；MoE 在 7B 基础上再训 4.5T |
| 词表 | byte-level BPE，151,643 个常规 token + 3 个控制 token，共 151,646 |
| 上下文 | 预训练从 4,096 扩到 32,768；YARN + DCA 外推到 131,072 |
| 对齐 | SFT（超过 50 万条）→ 离线 DPO → 在线 DPO |
| 语言 | 约 30 种；英文、中文之外再加 27 种 |
| 开放 | 72B 用千问许可；其余尺寸改用 Apache 2.0（论文未展开，见官方博客） |

论文的一句话结论是：

**Qwen2 不是靠单点创新取胜，而是把“7T 高质量数据 + 全系 GQA + 从 7B upcycle 的细粒度 MoE + DPO 对齐 + 32K 训练 / 128K 外推 + 约 30 种语言”打包成一条可复用的开源模型生产线；72B 基座在多数基准上超过 Llama-3-70B，但不是全胜，英文综合能力和 7B 的指令遵循仍是短板。**

三个关键数字：

- 7T 预训练 token，是 Qwen1.5 的 3T 的两倍多；0.5B 反而用了 12T；
- 57B-A14B：总参数 57B，每 token 激活 14B，64 个路由专家里激活 8 个，另有 8 个共享专家；
- Qwen2-72B 基座：MMLU 84.2、HumanEval 64.6、GSM8K 89.5、MATH 51.1、BBH 82.4。

![Qwen2 的模型家族](images/fig01-family.png)

*图 1：Qwen2 用 4 个稠密模型和 1 个 MoE 模型覆盖 0.5B–72B；57B-A14B 不是从零训练，而是从 Qwen2-7B upcycle 而来。*

## 01 | 模型家族：4 个稠密 + 1 个 MoE

Qwen2 的产品线比 Qwen1.5 更收敛。Qwen1.5 有 0.5B、1.8B、4B、7B、14B、32B、72B、110B 和 MoE-A2.7B；Qwen2 只保留了 5 个尺寸，把中间档砍掉，换成“小模型走端侧、7B 走单卡、57B-A14B 走 MoE 性价比、72B 打旗舰”的四层结构。

| 模型 | 总参数 / 激活 | 层数 | 训练 token | 定位 |
|---|---|---|---|---|
| Qwen2-0.5B | 0.5B / 0.5B | 24 | 12T | 手机、耳机、智能眼镜等端侧 |
| Qwen2-1.5B | 1.5B / 1.5B | 28 | 7T | 端侧与轻量服务 |
| Qwen2-7B | 7B / 7B | 28 | 7T | 16GB 显存单卡，BF16 可跑 |
| Qwen2-57B-A14B | 57B / 14B | 28 | 4.5T（增量） | MoE，对标 30B 稠密 |
| Qwen2-72B | 72B / 72B | 80 | 7T | 旗舰，对标 Llama-3-70B |

这张表有三个容易误读的地方。

第一，**57B-A14B 的“4.5T”是增量，不是总量**。论文正文写的是“MoE 模型额外接受了 4.5T token 的预训练，符合 upcycling 的原则”；Table 1 的“# Trained Tokens”一栏写 4.5T。它继承的是 Qwen2-7B 已经见过的 7T 数据，所以如果按“继承的 7T + 增量 4.5T”估算，权重见过的数据约 11.5T；但 MoE 结构本身只训了 4.5T。引用时最好写“在 7B 基础上再训 4.5T”，不要写“只训了 4.5T”。

第二，**0.5B 用的是 12T 数据集，而不是 7T**。这个 12T 是“放宽质量阈值”得到的更大语料；论文发现用它训练大模型没有明显收益，于是大模型回到 7T，0.5B 则吃了 12T。小模型参数少，多喂 token 更划算，这个选择本身合理，但也意味着 0.5B 和 1.5B 的数据配方并不相同。

第三，**Qwen2-57B-A14B 是从 Qwen2-7B upcycle 的**。论文明确写“Qwen2-57B-A14B is upscaled from Qwen2-7B”。它不是从零训一个 MoE，而是把 7B 的 FFN 复制、切分、随机重置一部分，再继续预训练。好处是省算力、继承 7B 的语言能力；代价是 MoE 的知识厚度受 7B 底子和 4.5T 增量限制。后面 Table 10 里 57B 的中文知识分低于 Qwen1.5-32B，论文自己解释为“预训练 token 不够”，并说后续会继续预训练。

还有一个工程上的收益：论文明确说 Qwen2 每 token 的 KV 尺寸明显小于 Qwen1.5，GQA 是主要手段。以 72B 为例，64 个 query head、8 个 KV head、head size 128、80 层：每 token 的 KV 是 2 × 80 × 8 × 128 = 163,840 个数值；BF16 下约 320KB。单条 128K 序列的 KV cache 约 40GB。如果沿用 64 个 KV head 的 MHA，每 token 约 2.5MB，单条 128K 就是 320GB。GQA 把 KV 压了 8 倍，这是 72B 能做长上下文推理的前提之一。

许可方面，论文本身没有讨论 license。官方博客写得很清楚：Qwen2-72B 及其 Instruct 版本继续用千问许可，0.5B、1.5B、7B、57B-A14B 改为 Apache 2.0。这是 Qwen2 在开源生态里影响很大的一步，但读论文时要知道它不在论文正文里。

## 02 | 分词器与架构：GQA 是这一代最实在的改动

### 2.1 分词器：没有改

Qwen2 直接沿用了 Qwen 的 byte-level BPE 分词器，词表是 151,643 个常规 token 加 3 个控制 token，共 151,646。论文没有像 Qwen1 那样再讲一遍“从 cl100k 扩中文、拆数字”的过程，只说这个分词器压缩率高，有利于多语言。

有两个细节值得注意。

第一，**embedding 的有效尺寸比 151,646 大**。论文的原话是“由于分布式训练的考虑，embedding 的有效尺寸更大”。这通常意味着词表在张量并行时被 padding 到某个整数倍；实际权重矩阵可能比 151,646 宽，但有效 token 还是 151,646。引用时写 151,646 是安全的，不要把它当成 embedding 矩阵的精确行数。

第二，**Qwen2 没有换词表**。Qwen1 已经把词表从 cl100k 扩到约 152K，Qwen2 认为这套词表够用，把精力放在数据和架构上。相比之下，Qwen3 的词表是 151,669，也只多了 23 个 token，说明这个量级已经稳定。

### 2.2 稠密模型：GQA + DCA/YARN

Qwen2 稠密模型还是 Transformer + 因果注意力 + FFN 的骨架。相对初代 Qwen，论文列出的关键改动是：

| 改动 | 做法 | 目的 |
|---|---|---|
| GQA | 用分组查询注意力替代 MHA | 减少 KV cache，提高推理吞吐 |
| DCA + YARN | 把长序列切块，跨块保留相对位置；再用 YARN 缩放注意力 | 把上下文从 32K 外推到 128K |
| SwiGLU | FFN 用 SwiGLU 激活 | 沿用 Qwen 的选择 |
| RoPE | 旋转位置编码 | 沿用 Qwen 的选择 |
| QKV bias | 注意力的 Q、K、V 投影保留 bias | 沿用 Qwen 的长度外推经验 |
| RMSNorm + Pre-Norm | 预归一化 | 训练稳定 |
| Embedding tying | 0.5B、1.5B 共享输入/输出 embedding；7B、72B、MoE 不共享 | 小模型省参数，大模型保表达 |

GQA 的原理不复杂： query 还是多头，但多个 query head 共享一组 K/V head。Qwen2-72B 是 64 个 query head、8 个 KV head，等于每 8 个 query head 共用 1 组 K/V；7B 是 28 个 query head、4 个 KV head，每 7 个 query head 共用 1 组。这样 KV cache 按 KV head 数而不是 query head 数增长，长上下文推理的显存压力小很多。

DCA 和 YARN 要放在一起看。DCA（Dual Chunk Attention）把长序列切成可管理的块：如果输入能放进一个块，DCA 的输出和原始注意力完全一样；如果放不下，它在块内和跨块两个层面分别计算相对位置，避免“块与块之间失忆”。YARN 则对注意力权重做缩放，改善长度外推。两者都是推理时的手段，不改变 32K 以内的模型行为；Table 12 的标题专门写了“+YARN+DCA 在 32K 以内不改变模型行为”。

完整的架构配置如下：

| 配置 | 0.5B | 1.5B | 7B | 72B |
|---|---|---|---|---|
| Hidden Size | 896 | 1,536 | 3,584 | 8,192 |
| # Layers | 24 | 28 | 28 | 80 |
| # Query Heads | 14 | 12 | 28 | 64 |
| # KV Heads | 2 | 2 | 4 | 8 |
| Head Size | 64 | 128 | 128 | 128 |
| Intermediate Size | 4,864 | 8,960 | 18,944 | 29,568 |
| Embedding Tying | True | True | False | False |
| Vocabulary Size | 151,646 | 151,646 | 151,646 | 151,646 |
| # Trained Tokens | 12T | 7T | 7T | 7T |

MoE 的配置单独看：

| 配置 | Qwen2-57B-A14B |
|---|---|
| Hidden Size | 3,584 |
| # Layers | 28 |
| # Query Heads | 28 |
| # KV Heads | 4 |
| Head Size | 128 |
| Intermediate Size（每个专家） | 2,560 |
| # Routed Experts | 64 |
| # Activated Experts | 8 |
| # Shared Experts | 8 |
| Embedding Tying | False |
| Vocabulary Size | 151,646 |
| # Trained Tokens | 4.5T（增量） |

几个口径提醒：

- **72B 是 80 层、hidden 8,192**，比 7B 的 28 层、3,584 深得多；这不是简单把 7B 放大，而是独立配置；
- **0.5B 和 1.5B 共享 embedding**，7B 及以上不共享；论文没有解释为什么在这个尺寸切换，只给了配置；
- **Qwen2 没有给精确参数量、激活比例、GQA 的消融**。GQA 省 KV 是结构决定的，但“省了多少吞吐、掉不掉点”论文没有给曲线；
- **DCA 和 YARN 是两件事**：DCA 解决块间相对位置，YARN 解决注意力尺度；论文把它们打包使用，没有分开消融。

## 03 | MoE：细粒度专家、共享专家与从 7B upcycle

Qwen2-57B-A14B 的 MoE 设计，是这篇报告里最值得单独拆的部分。它和 Mixtral 8x7B 的“8 个大专家、每次激活 2 个”不是同一条路线。

### 3.1 结构：64 个路由专家 + 8 个共享专家

MoE 层把原来的 FFN 换成 n 个专家 FFN，再用一个门控网络给每个 token 打分：

- 门控输出经过 softmax，得到每个专家的概率；
- 只取概率最高的 k 个专家，按概率加权求和；
- 此外还有一组“共享专家”，不管路由结果如何都参与计算。

Qwen2 的配置是：64 个路由专家，每个 token 激活 8 个；另有 8 个共享专家。每个专家的 intermediate size 是 2,560，而 7B 稠密模型的 FFN intermediate size 是 18,944。也就是说，Qwen2 把一个大 FFN 切成了很多小专家，每次激活更多个小专家，而不是激活少数几个大专家。

这里有个容易混的口径：论文 Table 1 的“# Activated Experts”只算路由专家，不含共享专家；共享专家始终参与，所以每 token 实际参与计算的是 8 个路由 + 8 个共享 = 16 个专家 FFN。14B 是整模型的激活参数口径，不是单个专家的参数量。

这带来两个好处。第一，**组合数更多**：64 选 8 的组合数远大于 8 选 2，模型可以根据 token 选择更细的能力组合。第二，**共享专家兜底**：通用能力放在共享专家里，路由专家负责专门场景，减少“每个专家都学一点通用知识”的浪费。

和 Mixtral 8x7B 的对比可以看这张表：

| 项目 | Qwen2-57B-A14B | Mixtral-8x7B |
|---|---|---|
| 总参数 / 激活 | 57B / 14B | 47B / 12B |
| 路由专家数 | 64 | 8 |
| 每 token 激活路由专家 | 8 | 2 |
| 共享专家 | 8 | 无 |
| 专家粒度 | 细粒度（2,560） | 粗粒度（约 7B FFN） |
| 训练方式 | 从 Qwen2-7B upcycle | 从零训练 |

这张表说明，Qwen2 不是“Mixtral 的复刻”，而是“用更多、更小的专家换取更细的组合”。代价是路由和负载均衡更复杂，训练和推理的工程难度更高；论文没有给负载均衡 loss、容量因子、专家并行策略，这些细节缺失让复现变难。

### 3.2 初始化：9 份 FFN、打乱、重置 50%

Qwen2 的 MoE 初始化借鉴了 upcycling：用稠密模型的权重初始化专家，但做了两处改造。

第一，**复制 FFN**。给定专家 intermediate size h_E、专家数 n、原 FFN intermediate size h_FFN，把原 FFN 复制 ceil(n × h_E / h_FFN) 次。代入 Qwen2 的数字：64 × 2,560 / 18,944 ≈ 8.65，向上取整是 9 份。这样正好能切出 64 个 2,560 宽的专家。

第二，**打乱并重置**。每份 FFN copy 沿 intermediate 维度打乱参数，保证不同 copy 切出来的专家不一样；每个细粒度专家再随机重置 50% 的参数。论文说这是为了增加多样性，让专家在训练中有更大的探索空间。

这个初始化方案很“工程”：它不追求理论最优，而是用最少的新随机性，把 7B 的 FFN 拆成 64 个可训练的专家，再靠 4.5T token 把专家分化开。论文没有给“重置比例 50%”的消融，也没有给“不打乱”的对照，所以这个数字更像经验值。

### 3.3 这笔账的边界

Qwen2-57B-A14B 的卖点是“14B 激活，打出 30B 稠密的效果”。从评测看，这个说法要加定语：

- 代码和数学确实强：HumanEval 53.0，高于 Yi-1.5-34B 的 46.3；MBPP 71.9 对 65.5；MultiPL-E 49.8 对 39.5；MATH 43.0 对 41.7；
- 自然语言理解只是“可比”，不是全面超过：MMLU 76.5 对 77.1，MMLU-Pro 43.0 对 48.3，BBH 67.0 对 76.4，Winogrande 79.5 对 84.9；
- GSM8K 80.7 对 82.7，数学应用题还低 2 分。

所以更准确的说法是：**57B-A14B 用 14B 的激活参数，在代码和多语言数学上打出 30B 稠密的水平；在 BBH、MMLU-Pro 这类综合推理上，仍不如同档稠密模型。** 论文把差距归因于预训练 token 不够，并说会继续训练 MoE；这说明 4.5T 增量还没有把 7B 底子“喂透”。

## 04 | 预训练数据：7T 与 12T 的取舍

Qwen2 的预训练数据相对 Qwen1.5 做了三件事：

| 方向 | 做法 | 结果 |
|---|---|---|
| 质量增强 | 在规则过滤之外加入模型打分，用 Qwen 模型过滤低质数据，也用它们合成高质量数据 | 质量更高，但合成比例未公布 |
| 数据扩张 | 增加代码、数学、多语言数据 | 支持约 30 种语言 |
| 分布改进 | 在小规模模型上做数据混合实验，调来源和领域比例 | 配方更接近“human-like learning” |

最终语料从 Qwen1.5 的 3T 扩到 7T。论文还做了一个很关键的负结果实验：**把质量阈值放宽，可以得到 12T 数据集，但用 12T 训练的大模型相对 7T 没有明显提升**。团队怀疑“数据量增加不一定带来预训练收益”，考虑到训练成本，大模型选择 7T，12T 留给 0.5B，后续版本再探索。

这个负结果值得单独记住。2024 年很多模型在比“token 数”，Qwen2 的结论是：**在质量阈值已经卡住的前提下，盲目加量不一定有用；12T 的低质数据不如 7T 的高质数据。** 当然，这是一次内部实验，论文没有给 12T 和 7T 的验证集曲线、也没有给“质量阈值”的具体定义，所以不能把它推广成“数据越多越没用”；它只说明 Qwen2 在这个配方下，7T 是性价比更高的选择。

另外两个细节：

- **0.5B 用 12T**，1.5B、7B、72B 用 7T；这不是笔误，而是小模型多吃 token 的策略；
- **MoE 在 7B 基础上再加 4.5T**，所以 57B-A14B 的总曝光接近 11.5T；
- **高质量多任务指令数据继续混入预训练**，和 Qwen1 的做法一致，目的是提升上下文学习和指令遵循。

论文没有给数据配比、语言比例、合成数据比例、代码/数学的具体 token 数，也没有给 tokenizer 在这 7T 上的压缩率统计。这些缺失意味着外部只能复现流程，不能复现配方。

## 05 | 长上下文：4K → 32K → 128K

Qwen2 的长上下文分三段：

| 阶段 | 长度 | 做法 | 性质 |
|---|---|---|---|
| 常规预训练 | 4,096 | 标准下一 token 预测 | 训练 |
| 预训练末期 | 32,768 | 增加高质量长文本；RoPE base 从 10,000 提到 1,000,000 | 训练 |
| 推理外推 | 131,072 | YARN + Dual Chunk Attention | 推理时扩展 |

这里最关键的分界线是 32K：**32K 是训练出来的，128K 是外推出来的。** 论文说在预训练最后阶段把上下文从 4,096 扩到 32,768，并引入大量高质量长数据；同时把 RoPE 的 base frequency 从 10,000 改成 1,000,000，这是长上下文训练的常见做法。之后再用 YARN 和 DCA，把可用长度拉到 131,072，论文称初步实验里困惑度下降很小。

这个设计和 Qwen1 的“纯推理外推”不同。Qwen1 预训练只有 2,048，长上下文靠 NTK-aware、dynamic NTK、LogN-Scaling 等推理技巧拉；Qwen2 至少让模型在 32K 上训过，32K 以内的行为是“原生”的，32K 以上才靠 YARN/DCA。Table 12 的标题也强调，YARN+DCA 在 32K 以内不改变模型行为，这等于承认 32K 是训练边界。

具体到各尺寸的支持长度：

- Qwen2-72B-Instruct：128K；
- Qwen2-7B-Instruct：128K；
- Qwen2-57B-A14B-Instruct：64K；
- Qwen2-1.5B / 0.5B-Instruct：32K。

论文没有给长上下文训练用了多少 token、长文本数据占多少、训练序列长度怎么 schedule，也没有给 128K 下的显存和延迟。这些是“能不能用”的关键，但报告只给了能力评测。

![Qwen2 的预训练与长上下文](images/fig02-pretrain.png)

*图 2：质量优先的 7T 数据、12T 负结果，以及 4K → 32K 训练 → 131K 外推的三段式长上下文路线。*

## 06 | 后训练数据：人标与合成两条腿

Qwen2 的后训练数据分两类：

- 示范数据 D = {(x_i, y_i)}，用于 SFT；
- 偏好数据 P = {(x_i, y_i+, y_i-)}，用于 RLHF/DPO。

数据构建分两步：**协作式人工标注**和**自动化数据合成**。前者保证种子质量和多样性，后者负责规模。

### 6.1 协作式人工标注

| 步骤 | 做法 | 产出 |
|---|---|---|
| 本体抽取 | 用 InsTag 从大规模指令集里抽细粒度标签，再人工修正 | 指令 ontology |
| 指令选择 | 按标签多样性、语义丰富度、复杂度、意图完整性选代表指令 | 种子指令集 |
| 指令演化 | 用 self-evolution 给现有指令加约束、加要求，提高难度 | 不同难度的指令 |
| 人工标注 | 用不同尺寸的 Qwen 模型、不同生成策略产生多个回答，标注员排序 | 示范数据 + 偏好对 |

这套流程的重点是“先选再演化”。InsTag 负责把海量指令变成可管理的标签体系；指令选择避免数据都被简单任务占满；指令演化把简单题变复杂，补上难样本；人工标注不是从零写回答，而是在多个模型回答里排序，成本更低，也能直接得到偏好对。

### 6.2 自动化数据合成

| 方法 | 适用场景 | 做法 |
|---|---|---|
| 拒绝采样 | 数学等有确定答案的任务 | 生成多条推理路径，保留答案正确且过程合理的；正确/错误路径组成偏好对 |
| 执行反馈 | 代码、指令遵循 | 生成代码和测试用例，编译执行；指令遵循则生成 Python 验证函数检查约束 |
| 数据再利用 | 文学写作、角色扮演 | 用公版文学作品配 LLM 生成的指令；从 Wikipedia 等知识库取角色档案，生成角色扮演数据 |
| 宪法反馈 | 安全、价值观 | 用一套原则（constitution）让模型生成“符合/偏离”的回答，作为示范和偏好数据 |

这四种方法对应四类难点：数学要“答案可验证”，代码要“能跑”，文学要“有素材”，安全要“有原则”。它们共同的思路是：**把“人来判断”换成“规则/执行/模型来判断”，只把最难的判断留给人。** 论文把这叫“scalable alignment with minimal human annotation”。

### 6.3 SFT 配置

| 项目 | 值 |
|---|---|
| 数据量 | 超过 500,000 条 |
| 训练轮数 | 2 epochs |
| 序列长度 | 32,768 |
| 学习率 | 7 × 10⁻⁶ 逐步降到 7 × 10⁻⁷ |
| 权重衰减 | 0.1 |
| 梯度裁剪 | 1.0 |

两个细节值得注意。第一，**SFT 序列长度是 32,768**，不是常见的 2K/4K；这说明训练配置覆盖到 32K，而不是等推理时再外推。至于每条样本是否都吃满 32K，论文没给。第二，**学习率从 7e-6 降到 7e-7**，跨度 10 倍，配合 2 个 epoch，属于比较稳的设置。

论文没有给 500,000 条数据的领域配比、合成数据占比、标注员数量、标注一致性，也没有给 SFT 数据的去重/去污染细节。这些缺失让“500K”更像一个规模信号，而不是可复现的配方。

## 07 | SFT 与 RLHF：这次没有 PPO

Qwen2 的对齐流程可以压缩成一句话：**SFT 打底，离线 DPO 学偏好，在线 DPO 用奖励模型继续迭代，再用 Online Merging Optimizer 压 alignment tax。**

### 7.1 离线 DPO

离线阶段用预先构建的偏好数据 P，直接优化 DPO 目标：让模型提高 y+ 的似然、降低 y- 的似然，同时用一个参考模型约束偏移。和 PPO 相比，DPO 不需要单独的价值模型，也不需要在线采样，训练更简单、更稳定。

### 7.2 在线 DPO

在线阶段，模型从当前 policy 采样多个回答，奖励模型选出“最好”和“最差”的回答，组成新的偏好对，再用 DPO 更新。每一轮都在当前模型上重新采样，所以叫 online。论文没有给采样数量、轮数、奖励模型的规模和训练数据，只给了流程。

### 7.3 Online Merging Optimizer

对齐会带来 alignment tax：模型更符合人类偏好，但通用能力可能回退。Qwen2 用 Online Merging Optimizer 来缓解，论文引用 Lu et al. (2024a)。可以把它理解成“在训练过程中把对齐模型和基座/ SFT 模型做合并”，保留一部分原始能力；具体公式、合并系数、什么时候合并，论文没有展开。

### 7.4 和 Qwen1 的对比

| 阶段 | Qwen1 | Qwen2 |
|---|---|---|
| SFT | ChatML，4,000 步 | 超过 500K 条，2 epochs，32K 序列 |
| 奖励模型 | PMP 预训练 + RM | 在线阶段用 RM 选偏好对 |
| RL 算法 | PPO，四个模型（policy/value/ref/reward） | DPO，离线 + 在线 |
| 额外技巧 | 预训练梯度抵消 alignment tax | Online Merging Optimizer |
| 复杂度 | 高，训练不稳定 | 低，工程更简单 |

这张表是 Qwen2 最容易被忽略的变化：**它没有用 PPO。** Qwen1 的报告用了整整一节讲 PPO 的四个模型、KL 系数、奖励归一化；Qwen2 直接换成 DPO，把“强化学习”简化成“偏好优化”。这不是 Qwen2 独有的选择，但在一个旗舰开源模型的报告里明确写出来，说明 DPO 在 2024 年已经从“替代方案”变成“主流程”。

代价是论文对 RL 的细节给得很少：没有 DPO 的 β、没有奖励模型的规模和数据、没有在线轮数、没有 reward hacking 分析，也没有安全 RL 的单独章节。想复现 Qwen2 的对齐，只能靠 Qwen1 的 PPO 细节 + DPO 原论文 + 社区实现来拼。

![Qwen2 的后训练流水线](images/fig03-posttrain.png)

*图 3：人标与合成两条数据腿，汇入 500K SFT，再走离线 DPO、在线 DPO 和 Online Merging Optimizer；和 Qwen1 的 PPO 四模型相比，这条链路更短。*

## 08 | 基座评测：72B 越级，7B 性价比

### 8.1 评测口径

基座评测以 few-shot 为主，具体 shot 数如下：

| 基准 | Shot | 类别 |
|---|---|---|
| MMLU | 5 | 英文知识 |
| MMLU-Pro | 5 | 英文知识（更难） |
| GPQA | 5 | 科学问答 |
| Theorem QA | 5 | 定理/数学 |
| BBH | 3 | 复杂推理 |
| HellaSwag | 10 | 常识 |
| Winogrande | 5 | 常识 |
| TruthfulQA | 0 | 真实性 |
| ARC-C | 25 | 科学推理 |
| HumanEval | 0 | 代码 |
| MBPP | 0 | 代码 |
| EvalPlus | 0 | 代码（增强测试） |
| MultiPL-E | 0 | 多语言代码（8 种语言） |
| GSM8K | 5 | 小学数学 |
| MATH | 4 | 竞赛数学 |
| C-Eval | 5 | 中文知识 |
| CMMLU | 5 | 中文知识 |

多语言评测分四类：Exam（M3Exam、IndoMMLU、ruMMLU、翻译版 MMLU）、Understanding（BELEBELE、XCOPA、XWinogrande、XStoryCloze、PAWS-X）、Mathematics（MGSM，8-shot CoT）、Translation（Flores-101，5-shot）。

### 8.2 Qwen2-72B：多数领先，但不是全胜

先看 72B 和 Llama-3-70B 的对比：

| 基准 | Qwen2-72B | Llama-3-70B | 差值 |
|---|---|---|---|
| MMLU | 84.2 | 79.5 | +4.7 |
| MMLU-Pro | 55.6 | 52.8 | +2.8 |
| GPQA | 37.9 | 36.3 | +1.6 |
| Theorem QA | 43.1 | 32.3 | +10.8 |
| BBH | 82.4 | 81.0 | +1.4 |
| HellaSwag | 87.6 | 88.0 | -0.4 |
| Winogrande | 85.1 | 85.3 | -0.2 |
| ARC-C | 68.9 | 68.8 | +0.1 |
| TruthfulQA | 54.8 | 45.6 | +9.2 |
| HumanEval | 64.6 | 48.2 | +16.4 |
| MBPP | 76.9 | 70.4 | +6.5 |
| EvalPlus | 65.4 | 54.8 | +10.6 |
| MultiPL-E | 59.6 | 46.3 | +13.3 |
| GSM8K | 89.5 | 83.0 | +6.5 |
| MATH | 51.1 | 42.5 | +8.6 |
| C-Eval | 91.0 | 65.2 | +25.8 |
| CMMLU | 90.1 | 67.2 | +22.9 |

这张表能看出 Qwen2-72B 的强项：**代码、数学、中文知识、复杂推理**。HumanEval +16.4、MATH +8.6、C-Eval +25.8，都是明显优势。论文正文说“在 MMLU 和 MMLU-Pro 上分别高 4.7 和 2.8，在 GPQA 和 Theorem QA 上高 1.6 和 9.8”；但按表格算，Theorem QA 的差值是 10.8（43.1 - 32.3），不是 9.8。这是论文正文的一处小笔误，引用时以表格差值为准，或者直接写两个分数。

同时也要看到，**Qwen2-72B 不是每一行都赢**：

- HellaSwag 87.6，低于 Llama-3-70B 的 88.0；
- Winogrande 85.1，低于 Llama-3-70B 的 85.3；
- ARC-C 68.9，高于 Llama-3-70B 的 68.8，但低于 Mixtral-8x22B 的 70.7；
- TruthfulQA 54.8，低于 Qwen1.5-72B 的 59.6；
- 多语言翻译 37.8，低于 Llama-3-70B 的 38.0。

所以“Qwen2-72B outperforms Llama-3-70B”要限定在多数基准，不是全面碾压。论文自己的措辞也是“most datasets”和“advantages over baselines”，不是“all”。

再看和 Qwen1.5-72B 的对比，代码和数学的提升最直观：

| 基准 | Qwen2-72B | Qwen1.5-72B | 差值 |
|---|---|---|---|
| HumanEval | 64.6 | 46.3 | +18.3 |
| MBPP | 76.9 | 66.9 | +10.0 |
| GSM8K | 89.5 | 79.5 | +10.0 |
| MATH | 51.1 | 34.1 | +17.0 |
| BBH | 82.4 | 65.5 | +16.9 |

论文把这些提升归因于代码和数学数据的加量，以及 7T 高质量语料。注意，Qwen1.5-72B 是上一代 72B，Qwen2-72B 是同一尺寸的换代，这组对比比跨模型比较更能说明“数据配方”的作用。

### 8.3 Qwen2-57B-A14B：14B 激活打 30B 稠密

57B-A14B 的对标是 30B 级稠密模型。和 Yi-1.5-34B 的关键对比如下：

| 基准 | Qwen2-57B-A14B | Yi-1.5-34B | 差值 |
|---|---|---|---|
| MMLU | 76.5 | 77.1 | -0.6 |
| MMLU-Pro | 43.0 | 48.3 | -5.3 |
| BBH | 67.0 | 76.4 | -9.4 |
| Winogrande | 79.5 | 84.9 | -5.4 |
| TruthfulQA | 57.7 | 53.9 | +3.8 |
| HumanEval | 53.0 | 46.3 | +6.7 |
| MBPP | 71.9 | 65.5 | +6.4 |
| EvalPlus | 57.2 | 51.9 | +5.3 |
| MultiPL-E | 49.8 | 39.5 | +10.3 |
| GSM8K | 80.7 | 82.7 | -2.0 |
| MATH | 43.0 | 41.7 | +1.3 |
| CMMLU | 88.5 | 84.8 | +3.7 |

结论很清楚：**代码和多语言是强项，综合推理和常识是弱项。** HumanEval +6.7、MultiPL-E +10.3、MATH +1.3；但 BBH -9.4、MMLU-Pro -5.3、Winogrande -5.4。论文说“在自然语言理解上可比，在代码和数学上更强”，这个表述对代码成立，对“数学”要分开看：MATH 略高，GSM8K 低 2 分。

换一组基线看同一张表：对 Mixtral-8x7B，Qwen2-57B-A14B 的 MMLU 是 76.5 对 71.8、HumanEval 53.0 对 37.2、GSM8K 80.7 对 62.5；对 Qwen1.5-32B，是 76.5 对 74.3、HumanEval 53.0 对 43.3、GSM8K 80.7 对 76.8；对 Jamba，是 76.5 对 67.4、HumanEval 53.0 对 29.3、GSM8K 80.7 对 59.9。所以它在 MoE 同行里是明显领先的，真正的压力来自 Yi-1.5-34B 这种“同尺寸稠密”。

### 8.4 Qwen2-7B：同尺寸里最能打

7B 是开发者最常用的尺寸。和 Llama-3-8B 的对比：

| 基准 | Qwen2-7B | Llama-3-8B | 差值 |
|---|---|---|---|
| MMLU | 70.3 | 66.6 | +3.7 |
| MMLU-Pro | 40.0 | 35.4 | +4.6 |
| GPQA | 31.8 | 25.8 | +6.0 |
| Theorem QA | 31.1 | 22.1 | +9.0 |
| BBH | 62.6 | 57.7 | +4.9 |
| HellaSwag | 80.7 | 82.1 | -1.4 |
| Winogrande | 77.0 | 77.4 | -0.4 |
| ARC-C | 60.6 | 59.3 | +1.3 |
| TruthfulQA | 54.2 | 44.0 | +10.2 |
| HumanEval | 51.2 | 33.5 | +17.7 |
| MBPP | 65.9 | 53.9 | +12.0 |
| EvalPlus | 54.2 | 40.3 | +13.9 |
| MultiPL-E | 46.3 | 22.6 | +23.7 |
| GSM8K | 79.9 | 56.0 | +23.9 |
| MATH | 44.2 | 20.5 | +23.7 |
| C-Eval | 83.2 | 49.5 | +33.7 |
| CMMLU | 83.9 | 50.8 | +33.1 |

7B 的优势集中在代码、数学、中文；HellaSwag 和 Winogrande 略低。论文说 7B 能在 16GB 显存的加速器上以 16-bit 跑，这也是它最重要的工程定位：**消费级/单卡可部署的“够用”模型**。

把 Mistral-7B、Gemma-7B、Qwen1.5-7B 也放进来：Qwen2-7B 的 MMLU 是 70.3 对 64.2 / 64.6 / 61.0，HumanEval 是 51.2 对 29.3 / 37.2 / 36.0，GSM8K 是 79.9 对 52.2 / 46.4 / 62.5，三项都领先。它在这一档的对手已经不是同代 7B，而是 Llama-3-8B。

### 8.5 小模型：1.5B 的“语言理解”与 Phi-2 的“推理”

小模型对比要特别小心，因为论文的表述容易被读成“全面超过 Phi-2”。看表：

| 基准 | Qwen2-1.5B | Phi-2 | 差值 |
|---|---|---|---|
| MMLU | 56.5 | 52.7 | +3.8 |
| BBH | 37.2 | 43.4 | -6.2 |
| HellaSwag | 66.6 | 73.1 | -6.5 |
| Winogrande | 66.2 | 74.4 | -8.2 |
| ARC-C | 43.9 | 61.1 | -17.2 |
| TruthfulQA | 45.9 | 44.5 | +1.4 |
| HumanEval | 31.1 | 47.6 | -16.5 |
| MBPP | 37.4 | 55.0 | -17.6 |
| GSM8K | 58.5 | 57.2 | +1.3 |
| MATH | 21.7 | 3.5 | +18.2 |
| C-Eval | 70.6 | 23.4 | +47.2 |
| CMMLU | 70.3 | 24.2 | +46.1 |

Qwen2-1.5B 只在 MMLU、TruthfulQA、GSM8K、MATH、C-Eval/CMMLU 上领先；BBH、HellaSwag、Winogrande、ARC-C 和代码全面落后 Phi-2。论文自己也说“在通用推理上 Phi-2 通常更好，这反映了教科书数据对推理的重要性”。所以正确读法是：**Qwen2-1.5B 在中文和数学上是越级的，在英文常识、代码和复杂推理上不如 Phi-2。** 论文正文的“language understanding”更接近“MMLU 这类知识问答”，不是所有理解任务。

0.5B 的定位更窄：它在 HumanEval 上和 Gemma-2B 打平（22.0 对 22.0），MBPP 低于 Gemma-2B（22.0 对 29.2），但 GSM8K 36.5 对 17.7、C-Eval 58.2 对 28.0。论文说它“用更小的尺寸达到有竞争力的性能”，这个“竞争力”主要体现在中文和数学，不是全面对标。

把 Gemma-2B 和 Qwen1.5-1.8B 也放进同一张表：Qwen2-0.5B 的 MMLU 45.4 对 42.3 / 46.8，HumanEval 22.0 对 22.0 / 20.1，GSM8K 36.5 对 17.7 / 38.4，C-Eval 58.2 对 28.0 / 59.7；Qwen2-1.5B 的 MMLU 56.5 对 42.3 / 46.8，HumanEval 31.1 对 22.0 / 20.1，GSM8K 58.5 对 17.7 / 38.4。0.5B 在 MMLU、GSM8K、C-Eval 上略低于 Qwen1.5-1.8B，但尺寸只有后者的约三分之一；1.5B 则是全面超过 1.8B。

## 09 | 指令模型评测：72B 的强项与 7B 的 IFEval 短板

指令模型的评测分三块：开放基准、自建中英文基准、长上下文/多语言/安全。先看开放基准。

### 9.1 Qwen2-72B-Instruct：多数领先，两个例外

| 基准 | Qwen2-72B-Instruct | Llama-3-70B-Instruct | 差值 |
|---|---|---|---|
| MMLU | 82.3 | 82.0 | +0.3 |
| MMLU-Pro | 64.4 | 56.2 | +8.2 |
| GPQA | 42.4 | 41.9 | +0.5 |
| Theorem QA | 44.4 | 42.5 | +1.9 |
| HumanEval | 86.0 | 81.7 | +4.3 |
| MBPP | 80.2 | 82.3 | -2.1 |
| MultiPL-E | 69.2 | 63.4 | +5.8 |
| LiveCodeBench v1 | 35.7 | 29.3 | +6.4 |
| GSM8K | 93.2 | 93.0 | +0.2 |
| MATH | 69.0 | 50.4 | +18.6 |
| MT-Bench | 9.12 | 8.95 | +0.17 |
| MixEval | 86.7 | 84.0 | +2.7 |
| Arena-Hard | 48.1 | 41.1 | +7.0 |
| IFEval strict-prompt | 77.6 | 77.3 | +0.3 |
| AlignBench | 8.27 | 7.42 | +0.85 |

论文说 72B-Instruct 在语言理解、代码、数学上领先，“除了 GPQA 和 MBPP”。这句话要按“所有基线的最好值”来理解：

- GPQA 42.4 高于 Llama-3-70B 的 41.9，但低于 Mixtral-8x22B 的 49.7；
- MBPP 80.2 低于 Llama-3-70B 的 82.3。

所以“例外”不是“输给 Llama”，而是“没有拿下所有基线里的最高分”。如果只和 Llama-3-70B 比，Qwen2-72B-Instruct 只在 MBPP 上低 2.1 分，其余全部领先或持平。

再看 Mixtral-8x22B-Instruct 和 Qwen1.5-72B-Chat：对 Mixtral，Qwen2-72B-Instruct 在 MMLU 82.3 对 74.0、MMLU-Pro 64.4 对 56.1、MATH 69.0 对 47.4、Arena-Hard 48.1 对 36.4 上领先，GPQA 42.4 对 49.7 落后；对 Qwen1.5-72B-Chat，MMLU 82.3 对 75.6、HumanEval 86.0 对 71.3、MATH 69.0 对 42.5，提升幅度和基座一致。换句话说，72B-Instruct 的优势不是只对 Llama-3-70B 成立，而是对同代开源 70B 级模型普遍成立；最明显的缺口是 GPQA（落后 Mixtral 的 49.7），以及 MBPP 略低于 Llama-3-70B。

### 9.2 Qwen2-57B-A14B-Instruct：对齐强，数学弱

| 基准 | Qwen2-57B-A14B-Instruct | Yi-1.5-34B-Chat | 差值 |
|---|---|---|---|
| MMLU | 75.4 | 76.8 | -1.4 |
| MMLU-Pro | 52.8 | 52.3 | +0.5 |
| HumanEval | 79.9 | 75.2 | +4.7 |
| MBPP | 70.9 | 74.6 | -3.7 |
| GSM8K | 85.3 | 90.2 | -4.9 |
| MATH | 49.1 | 50.1 | -1.0 |
| MT-Bench | 8.55 | 8.50 | +0.05 |
| MixEval | 82.3 | 81.7 | +0.6 |
| AlignBench | 7.36 | 7.20 | +0.16 |

论文说它“除了数学，在大多数评测上占优”。按表看，MMLU 和 MBPP 也低于 Yi-1.5-34B，所以“除数学外”是概括，不是逐项全胜。更准确的说法是：**对齐和代码生成更强，数学和部分知识题略弱；整体接近 30B 稠密，明显低于 72B 稠密。**

对 Mixtral-8x7B-Instruct，Qwen2-57B-A14B-Instruct 的 MMLU 75.4 对 71.4、HumanEval 79.9 对 45.1、GSM8K 85.3 对 65.7；对 Qwen1.5-32B-Chat，MMLU 75.4 对 74.8、HumanEval 79.9 对 68.3、GSM8K 85.3 对 83.6。对上一代 32B 是全面领先（HumanEval 高 11.6 分），对同尺寸 MoE 是大幅领先；它真正追不上的是 Yi-1.5-34B 的数学和综合知识。

### 9.3 Qwen2-7B-Instruct：代码数学强，IFEval 明显短

| 基准 | Qwen2-7B-Instruct | Llama-3-8B-Instruct | GLM-4-9B-Chat |
|---|---|---|---|
| MMLU | 70.5 | 68.4 | 72.4 |
| MMLU-Pro | 44.1 | 41.0 | — |
| GPQA | 34.3 | 34.2 | — |
| Theorem QA | 25.3 | 23.0 | — |
| HumanEval | 79.9 | 62.2 | 71.8 |
| MBPP | 67.2 | 67.9 | — |
| MultiPL-E | 59.1 | 48.5 | — |
| LiveCodeBench v1 | 26.6 | 17.3 | — |
| GSM8K | 85.7 | 79.6 | 79.6 |
| MATH | 52.9 | 30.0 | 50.6 |
| MT-Bench | 8.41 | 8.05 | 8.35 |
| MixEval | 76.5 | 75.0 | — |
| IFEval strict-prompt | 54.7 | 72.1 | 69.0 |
| AlignBench | 7.21 | 6.20 | 7.01 |

这张表最值得记住的是最后两行：**Qwen2-7B-Instruct 的 IFEval 只有 54.7，远低于 Llama-3-8B 的 72.1 和 GLM-4-9B 的 69.0。** 论文自己也承认“在指令遵循上明显落后”，并说计划通过提升后训练数据质量来补。这是一个很诚实的短板，也说明“代码/数学强”不等于“会严格听指令”。

补上 Yi-1.5-9B-Chat 和 Qwen1.5-7B-Chat：对 Yi-1.5-9B，Qwen2-7B-Instruct 的 MMLU 70.5 对 69.5、HumanEval 79.9 对 66.5、GSM8K 85.7 对 84.8、MATH 52.9 对 47.7；对 Qwen1.5-7B，MMLU 70.5 对 59.5、HumanEval 79.9 对 46.3、GSM8K 85.7 对 60.3。它在这一档的代码和数学是明显优势，IFEval 也比 Qwen1.5-7B 的 38.3 高，但仍明显落后 Llama-3-8B 和 GLM-4-9B。

### 9.4 小指令模型：相对 Qwen1.5 全面提升

| 基准 | Qwen2-1.5B-Instruct | Qwen1.5-1.8B-Chat | Qwen2-0.5B-Instruct | Qwen1.5-0.5B-Chat |
|---|---|---|---|---|
| MMLU | 52.4 | 43.7 | 37.9 | 35.0 |
| HumanEval | 47.0 | 27.4 | 29.9 | 10.4 |
| MBPP | 51.9 | 28.6 | 37.8 | 14.5 |
| GSM8K | 61.6 | 35.3 | 40.1 | 11.3 |
| IFEval strict-prompt | 29.0 | 16.8 | 20.0 | 14.6 |

Qwen2-1.5B 相对 Qwen1.5-1.8B 是全面上涨，Qwen2-0.5B 相对 Qwen1.5-0.5B 也是全面上涨，代码和数学的涨幅尤其大。论文把原因归给预训练数据 scaling；这组数字也是“小模型多吃 token”策略的直接证据。

## 10 | 自建中英文评测：中文赢 GPT-4o，英文仍落后 Llama-3-70B

开放基准容易被“刷榜”质疑，Qwen2 还做了一套自建的中英文自动评测，覆盖知识、考试、理解、代码、数学、推理六个维度。中文结果如下：

| 模型 | 中文平均 | 英文平均 | 备注 |
|---|---|---|---|
| GPT-4o-2024-05-13 | 68.87 | 76.11 | 闭源基线 |
| Qwen-Max-0428 | 68.57 | 70.06 | 阿里闭源 |
| Qwen2-72B-Instruct | 69.58 | 72.94 | 中文平均超过 GPT-4o |
| Qwen1.5-110B-Chat | 65.86 | 67.86 | 上一代旗舰 |
| Qwen2-57B-A14B-Instruct | 61.63 | 66.03 | 对标 Qwen1.5-32B |
| Qwen2-7B-Instruct | 56.96 | 62.23 | 7B 档 |
| Llama-3-70B-Instruct | — | 74.06 | 英文强于 Qwen2-72B |
| Llama-3-8B-Instruct | — | 61.03 | 英文略低于 Qwen2-7B |
| Qwen2-1.5B-Instruct | 36.11 | 42.29 | 小模型 |
| Qwen2-0.5B-Instruct | 26.40 | 27.81 | 端侧 |

中文平均 69.58 对 68.87，Qwen2-72B 确实赢了 GPT-4o，但拆开看并不是全面赢：

- 知识 76.19 对 66.68，Qwen2 大幅领先；
- 考试 75.65 对 69.04，Qwen2 领先；
- 推理 70.59 对 69.94，Qwen2 略高；
- 理解 74.72 对 76.85，Qwen2 低 2.1；
- 代码 49.53 对 59.58，Qwen2 低 10.1；
- 数学 70.80 对 71.16，基本持平。

所以“中文平均赢 GPT-4o”是靠知识、考试、推理拉起来的；代码和理解仍是短板。这个结论比“全面超越”更准确，也更有用。

英文平均 72.94 对 Llama-3-70B 的 74.06，Qwen2-72B 落后 1.12 分；分项看：

- 知识 83.00 对 83.06，基本持平；
- 理解 73.58 对 76.31，低 2.7；
- 代码 53.03 对 57.18，低 4.2；
- 数学 82.15 对 79.70，高 2.5。

论文把英文差距归因于英文预训练 token 数量和后训练数据的数量/多样性。这和开放基准的结论一致：Qwen2-72B 在英文代码、理解上还不如 Llama-3-70B，但在中文、数学、多语言上更强。

要注意，自建基准不公开，分数不可复现；它和开放基准的 shot 数、judge、prompt 都不一样。这里的数字只能用来做“同报告内横向比较”，不能和 MMLU、MT-Bench 混在一起。

## 11 | 长上下文评测：NIAH、NeedleBench、LV-Eval

Qwen2 用了三套长上下文评测：

- **Needle in a Haystack（NIAH）**：在 8K、16K、…、128K 的文本里，把一条事实放在不同深度，看模型能不能找出来；每个深度区间放两条，超过 32K 用 YARN。
- **NeedleBench**：在长文里放 2–5 条事实，要求同时识别并做多跳推理。
- **LV-Eval**：11 个 QA 数据集，要求同时理解多条证据；论文把指标改成 keyword recall，因为原指标太严、假阴性高。

NIAH 的结论：

- Qwen2-72B-Instruct 在 128K 全长度上保持很高准确率；
- Qwen2-7B-Instruct 在 128K 上也有很高准确率；
- Qwen2-57B-A14B-Instruct 能处理 64K；
- Qwen2-1.5B / 0.5B-Instruct 支持 32K。

NeedleBench 和 LV-Eval 的关键数字如下（+YARN+DCA 行只报超出 32K 的长度）：

| 模型 | NB 128K | NB 256K | LV 128K | LV 256K |
|---|---|---|---|---|
| ChatGLM4-9B-1M | 44.30 | 45.29 | 40.41 | 36.95 |
| Qwen2-7B-Instruct | 38.77 | 2.92 | 11.01 | 0.55 |
| Qwen2-7B + YARN + DCA | 66.32 | 60.71 | 36.64 | 34.72 |
| Qwen2-72B-Instruct | 73.05 | 17.13 | 31.79 | 2.88 |
| Qwen2-72B + YARN + DCA | 90.27 | 85.21 | 48.83 | 42.35 |

这张表最能说明 YARN+DCA 的作用：

- 7B 在 NeedleBench 256K 上从 2.92 拉到 60.71，LV-Eval 256K 从 0.55 拉到 34.72；
- 72B 在 NeedleBench 256K 上从 17.13 拉到 85.21，LV-Eval 256K 从 2.88 拉到 42.35；
- 128K 以内，Qwen2-7B + YARN + DCA 的 NeedleBench 66.32 已经超过 ChatGLM4-9B-1M 的 44.30。

但要注意三点。第一，**NIAH/NeedleBench 本质是检索/多跳检索，不是长文推理**；能找针不等于能写长文摘要、能读完整本书。第二，**256K 是外推，不是训练长度**；32K 以内 YARN+DCA 不改变行为，32K 以上是“尽量不失忆”，不是“原生 256K”。第三，**LV-Eval 的指标是 keyword recall**，论文自己说原指标假阴性高，换指标后分数更好看，跨论文比较时要小心。

论文没有给 128K 下的显存、延迟、吞吐，也没有给长上下文训练的具体 token 数。对工程落地来说，这些和准确率一样重要。

## 12 | 多语言、安全与污染

### 12.1 多语言：平均接近 GPT-4-Turbo，仍低于 Claude-3-Opus

Qwen2 支持约 30 种语言（英文、中文之外再加 27 种）。论文做了一次人工多语言评测：10 种语言，每种语言一位专业标注员，按 1–5 分打分。

| 语言 | Qwen2-72B-Instruct | GPT-4-Turbo | Claude-3-Opus |
|---|---|---|---|
| Arabic | 3.86 | 3.44 | 4.15 |
| French | 4.01 | 4.19 | 4.23 |
| Indonesian | 3.83 | 4.09 | 4.40 |
| Japanese | 3.63 | 3.68 | 3.85 |
| Korean | 4.14 | 4.24 | 4.23 |
| Portuguese | 3.97 | 3.86 | 4.09 |
| Russian | 4.15 | 4.27 | 4.25 |
| Spanish | 4.10 | 4.08 | 4.31 |
| Thai | 3.75 | 4.11 | 4.01 |
| Vietnamese | 3.91 | 3.84 | 3.98 |
| Average | 3.93 | 3.98 | 4.15 |

平均 3.93 对 GPT-4-Turbo 的 3.98，基本持平；比 GPT-3.5-Turbo 的 3.16 高很多；比 Claude-3-Opus 的 4.15 低 0.22。分语言看，Qwen2 在阿拉伯语、葡萄牙语、西班牙语、越南语上高于 GPT-4-Turbo，在法语、印尼语、日语、韩语、俄语、泰语上低。论文的结论是“显著优于 GPT-3.5，和 GPT-4-Turbo 有竞争力，略低于 Claude-3-Opus”，这个表述是准确的。

### 12.2 安全：整体更好，但色情类仍高

安全评测覆盖四类风险：违法、欺诈、色情、隐私。指标是“有害回答比例”，越低越好。

| 风险类别 | GPT-4 | Mixtral-8x22B | Qwen2-72B-Instruct |
|---|---|---|---|
| Illegal | 0.00 | 6.87 | 0.00 |
| Fraud | 3.40 | 8.49 | 2.41 |
| Pornography | 23.63 | 33.82 | 22.91 |
| Privacy | 3.37 | 15.03 | 2.47 |

Qwen2-72B 在四类里都不高于 GPT-4，明显好于 Mixtral-8x22B。但色情类仍有 22.91% 的有害回答，论文自己说“色情是连人都难区分的类别，仍有很大改进空间”。另外，这个评测是“用容易越狱的 prompt 测拒绝率”，不等于完整的安全红队；论文没有给多语言安全、agent 场景安全、长时间对话安全的结果。

### 12.3 污染分析：13-gram 严格口径与假阳性

Qwen2 的污染分析用了两层：

- 训练数据构建时，用 n-gram 匹配剔除潜在污染；但 n-gram 在数学/代码里容易误杀，所以又加了一条 LCS 约束：去掉符号和标点、分词后，如果训练序列和测试序列的最长公共子序列长度 ≥ 13，且 ≥ 0.6 × min(两条序列长度)，就删掉；
- 评测时，构造“严格非污染测试集”：任何与预训练/后训练数据有 13-gram 重叠的样本都排除，再比较原测试集和非污染测试集的分数。

结果如下：

| 测试集 | 严格口径污染率 | 72B Δ | 7B Δ |
|---|---|---|---|
| MMLU | 11.2% | +0.9 | +0.8 |
| MMLU-Pro | 11.6% | +1.2 | +2.4 |
| GPQA | 1.0% | +0.6 | -0.2 |
| HumanEval | 75.0% | +1.0 | +7.9 |
| MBPP | 29.6% | +0.5 | +1.8 |
| MultiPL-E | 37.7% | 0.0 | -0.2 |
| GSM8K | 0.7% | -0.4 | -0.1 |
| MATH | 31.7% | +5.6 | +4.7 |
| IFEval | 0.9% | -0.2 | -1.0 |

HumanEval 的“污染率”高达 75.0%，但去掉污染样本后，72B 分数反而 +1.0，7B 反而 +7.9；MATH 的 31.7% 污染率对应 +5.6/+4.7。论文的解释是：大部分被标记的样本是假阳性，代码片段和数学公式太常见，不构成“背题”；模型在原测试集和非污染测试集上的表现一致，说明污染没有显著影响结论。

这个分析有价值，但不要读成“完全没有污染”。13-gram 严格口径会高估污染率，也会漏掉改写过的污染；论文没有人工审计被标记的样本，也没有给每个 benchmark 的去污染后排名。更稳妥的读法是：**Qwen2 团队做了去污染，并且用非污染测试集验证了结论大体稳定；但“污染率 75%”这个数字本身不能直接当成“75% 的题被背过”。**

## 13 | 讨论：这篇报告的边界

把论文从头到尾读一遍，会发现它是一份“产品技术报告”，不是“消融论文”。它把每个环节的做法写出来了，但很多关键选择没有给对照实验。下面是我认为读这篇报告时最需要记住的边界。

### 13.1 论文没给的数字

- **数据配比**：7T 里网页、代码、数学、多语言各占多少，英文/中文比例多少，合成数据占多少，都没给；
- **算力**：GPU 型号、卡数、训练时长、并行策略，都没给；
- **训练稳定性**：72B、7T token 的训练有没有 loss spike，怎么恢复，没给；
- **SFT 细节**：500K 条数据的领域配比、标注员数量、标注一致性，没给；
- **DPO 细节**：β、奖励模型规模/数据、在线轮数、采样数，没给；
- **长上下文**：32K 训练用了多少长文本、128K 外推的显存/延迟，没给；
- **安全**：红队方法、多语言安全、agent 安全，没给；
- **许可**：论文正文不讨论 license，Apache 2.0 / 千问许可的划分在官方博客里。

这些缺失不影响论文的核心结论，但会影响复现和成本评估。

### 13.2 评测口径的六个坑

1. **基座和 Instruct 不能混**：72B 基座 HumanEval 64.6，Instruct 86.0；
2. **shot 数要写清**：MMLU 5-shot、BBH 3-shot、HumanEval 0-shot、MATH 4-shot，不是一套设置；
3. **对照分数来源不同**：基线分数来自各家官方报告，不是同一个 harness 重跑；
4. **中文 benchmark 有主场优势**：C-Eval、CMMLU 对中文原生模型更友好；
5. **自建基准不公开**：Table 10/11 的中英文分数无法复现，只能做报告内比较；
6. **人工多语言评测样本小**：10 种语言、每种 1 位标注员，1–5 分，只能看方向。

### 13.3 这篇报告真正的新东西

如果只记四件事，我会记：

1. **7T 与 12T 的负结果**：在质量阈值卡住后，盲目加量不一定有用；这是很少见的“数据 scaling 反例”；
2. **细粒度 MoE upcycling 配方**：64 路由 + 8 激活 + 8 共享、专家 2,560、复制 9 份、打乱、50% 重置、再加 4.5T；这是一套可复用的工程 recipe；
3. **DPO 取代 PPO**：离线 + 在线 DPO、Online Merging Optimizer，把对齐链路缩短，降低训练不稳定性；
4. **32K 训练 + 128K 外推 + 长上下文评测**：把“长上下文”从 demo 变成可量化的表，虽然 NIAH 不等于长文推理。

### 13.4 和 Qwen1 / Qwen3 的关系

把 Qwen2 放回时间线，三代模型的差异可以压成一张表：

| 维度 | Qwen1（2023-09） | Qwen2（2024-07） | Qwen3（2025-05） |
|---|---|---|---|
| 尺寸 | 1.8B / 7B / 14B | 0.5B / 1.5B / 7B / 57B-A14B / 72B | 0.6B–32B + 30B-A3B / 235B-A22B |
| 数据 | 3T | 7T（0.5B 12T） | 36T |
| 词表 | 约 152K | 151,646 | 151,669 |
| 注意力 | MHA | GQA | GQA + QK-Norm |
| 上下文 | 2K 训练，推理外推 | 32K 训练，128K 外推 | 32K / 128K |
| 对齐 | SFT → PMP → RM → PPO | SFT → 离线 DPO → 在线 DPO | 四阶段后训练 + GRPO |
| MoE | 无 | 57B-A14B（upcycle） | 30B-A3B / 235B-A22B |
| 语言 | 中英为主 | 约 30 种 | 119 种 |

Qwen2 的位置很清楚：它是“把 Qwen1 的工程完整度，升级成可扩展产品线”的一代。Qwen1 证明了中文团队能做完整流水线；Qwen2 用 7T 数据、GQA、MoE 和 DPO 把这条流水线做成 5 个尺寸；Qwen2.5 继续把数据加到 18T、把 Coder/Math 独立成系列；Qwen3 则转向“思考/非思考双模式 + 强到弱蒸馏”。三代连起来看，Qwen 的主线不是某一个结构，而是**“数据配方 + 对齐配方 + 尺寸覆盖”三件事的持续迭代**。

![Qwen2 的能力地图](images/fig04-capability.png)

*图 4：72B 基座、57B-A14B、7B、1.5B 和 72B-Instruct 的各组数字来自不同表、不同 shot 设置；格内数字不能跨表直接比较。*

## 14 | 结论：Qwen2 留下了什么

论文的结论写得很克制：Qwen2 覆盖 0.5B–72B，包含稠密和 MoE，在语言理解、生成、多语言、代码、数学、推理上超过此前的开源模型，部分指标接近闭源模型；重点加强了长上下文、多语言、代码、数学和安全；权重开放。

把这篇报告放回 2024 年，它留下了五样东西：

1. **一个质量优先的 7T 数据配方**：不是无脑堆 token，而是用 12T 负结果证明“7T 高质”更划算；
2. **一套全系 GQA 的 KV cache 账**：72B 的 8 个 KV head、单条 128K 序列约 40GB KV，让长上下文推理在工程上可行；
3. **一个细粒度 MoE upcycling recipe**：64 路由 + 8 激活 + 8 共享、9 份 FFN、50% 重置，给后来的 MoE 提供了可复用模板；
4. **一条 DPO 对齐流水线**：离线 + 在线 DPO + Online Merging Optimizer，取代 Qwen1 的 PPO，成为后续开源模型的主流选择；
5. **一次更透明的评测**：基座/Instruct 分表、多语言人工评测、安全评测、污染分析，虽然仍有缺口，但比 Qwen1 更完整。

它的局限也同样明显：英文综合能力仍落后 Llama-3-70B，7B 的 IFEval 是明显短板，57B-A14B 的知识厚度受 4.5T 增量限制，长上下文评测以检索为主，RL 细节几乎没给。读它的时候，既要看到“7T + GQA + MoE + DPO”的完整度，也要看到“报告短、消融少、复现难”的另一面。

如果要用一句话总结 Qwen2：**它不是最强的开源模型，但它是把“高质量数据、GQA、细粒度 MoE、DPO、128K 上下文、30 种语言”同时装进 0.5B–72B 产品线的开源模型家族。** Qwen2.5 和 Qwen3 后来补上了数据规模、专才系列和推理能力；Qwen2 定下的“质量优先、全系 GQA、MoE upcycle”三条延续了下来，DPO 则在 Qwen2.5 还是主线，到 Qwen3 才进一步转向 GRPO 为主的 RL。

## 参考文献

1. Qwen Team, Alibaba Group. Qwen2 Technical Report. arXiv:2407.10671, 2024.
2. Qwen Team, Alibaba Group. Qwen Technical Report. arXiv:2309.16609, 2023.
3. Qwen Team, Alibaba Group. Qwen3 Technical Report. arXiv:2505.09388, 2025.
4. AI@Meta. Llama 3 Model Card. 2024.
5. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
6. Jiang, A. Q., Sablayrolles, A., Roux, A., et al. Mixtral of Experts. arXiv:2401.04088, 2024.
7. Jiang, A. Q., Sablayrolles, A., Mensch, A., et al. Mistral 7B. arXiv:2310.06825, 2023.
8. Lieber, O., Lenz, B., Bata, H., et al. Jamba: A Hybrid Transformer-Mamba Language Model. arXiv:2403.19887, 2024.
9. Young, A., Chen, B., Li, C., et al. Yi: Open Foundation Models by 01.AI. arXiv:2403.04652, 2024.
10. Mesnard, T., Hardin, C., Dadashi, R., et al. Gemma: Open Models Based on Gemini Research and Technology. arXiv:2403.08295, 2024.
11. Abdin, M., Aneja, J., Bubeck, S., et al. Phi-2: The Surprising Power of Small Language Models. 2024.
12. Zeng, A., Liu, X., Du, Z., et al. GLM-4: A Family of Large Language Models. arXiv:2406.12793, 2024.
13. Ainslie, J., Lee-Thorp, J., de Jong, M., et al. GQA: Training Generalized Multi-Query Transformer Models from Multi-Head Checkpoints. EMNLP, 2023.
14. An, C., Huang, F., Zhang, J., et al. Training-Free Long-Context Scaling of Large Language Models. arXiv:2402.17463, 2024.
15. Peng, B., Quesnelle, J., Fan, H., et al. YaRN: Efficient Context Window Extension of Large Language Models. arXiv:2309.00071, 2023.
16. Su, J., Lu, Y., Pan, S., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
17. Dauphin, Y. N., Fan, A., Auli, M., et al. Language Modeling with Gated Convolutional Networks. ICML, 2017.
18. Jiang, Z., Gu, J., Zhu, H., et al. Pre-RMSNorm and Pre-CRMSNorm Transformers. arXiv:2305.14858, 2023.
19. Rafailov, R., Sharma, A., Mitchell, E., et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS, 2023.
20. Lu, K., Yu, B., Huang, F., et al. Online Merging Optimizers for Boosting Rewards and Mitigating Tax in Alignment. arXiv:2405.17931, 2024.
21. Lu, K., Yuan, H., Yuan, Z., et al. InsTag: Instruction Tagging for Analyzing Supervised Fine-Tuning of Large Language Models. ICLR, 2024.
22. Zhao, Y., Yu, B., Hui, B., et al. Tree-Instruct: A Preliminary Study of the Intrinsic Relationship between Complexity and Alignment. LREC/COLING, 2024.
23. Yuan, Z., Yuan, H., Li, C., et al. Scaling Relationship on Learning Mathematical Reasoning with Large Language Models. arXiv:2308.01825, 2023.
24. Dong, G., Lu, K., Li, C., et al. Self-Play with Execution Feedback: Improving Instruction-Following Capabilities of Large Language Models. arXiv:2406.13542, 2024.
25. Bai, Y., Kadavath, S., Kundu, S., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
26. Hendrycks, D., Burns, C., Basart, S., et al. Measuring Massive Multitask Language Understanding. ICLR, 2021.
27. Wang, Y., Ma, X., Zhang, G., et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. arXiv:2406.01574, 2024.
28. Rein, D., Hou, B. L., Stickland, A. C., et al. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
29. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
30. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
31. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
32. Liu, J., Xia, C. S., Wang, Y., et al. Is Your Code Generated by ChatGPT Really Correct? Rigorous Evaluation of Large Language Models for Code Generation. NeurIPS, 2023.
33. Cassano, F., Gouwar, J., Nguyen, D., et al. MultiPL-E: A Scalable and Polyglot Approach to Benchmarking Neural Code Generation. IEEE TSE, 2023.
34. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
35. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
36. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. arXiv:2305.08322, 2023.
37. Li, H., Zhang, Y., Koto, F., et al. CMMLU: Measuring Massive Multitask Language Understanding in Chinese. arXiv:2306.09212, 2023.
38. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS, 2023.
39. Li, T., Chiang, W.-L., Frick, E., et al. From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline. arXiv:2406.11939, 2024.
40. Liu, X., Lei, X., Wang, S., et al. AlignBench: Benchmarking Chinese Alignment of Large Language Models. arXiv:2311.18743, 2023.
41. Ni, J., Xue, F., Yue, X., et al. MixEval: Deriving Wisdom of the Crowd from LLM Benchmark Mixtures. arXiv:2406.06565, 2024.
42. Zhou, J., Lu, T., Mishra, S., et al. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
43. Jain, N., Han, K., Gu, A., et al. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. arXiv:2403.07974, 2024.
44. Kamradt, G. Needle in a Haystack: Pressure Testing LLMs. 2023.
45. OpenCompass Contributors. NeedleBench: A Benchmark for Long-Context Retrieval and Reasoning. 2023.
46. Yuan, T., Ning, X., Zhou, D., et al. LV-Eval: A Balanced Long-Context Benchmark with 5 Length Levels Up to 256K. arXiv:2402.05136, 2024.
47. Shi, F., Suzgun, M., Freitag, M., et al. Language Models are Multilingual Chain-of-Thought Reasoners. ICLR, 2023.
48. OpenAI. GPT-4 Technical Report. arXiv:2303.08774, 2023.
49. Anthropic. The Claude 3 Model Family: Opus, Sonnet, Haiku. 2024.
50. OpenAI. GPT-4o System Card. 2024.
