# Prompt Tuning 论文精读：软提示、规模与消失的差距

> 逐节拆解《The Power of Scale for Parameter-Efficient Prompt Tuning》：冻结 11B 模型、只训 0.00368% 参数，为什么能在 SuperGLUE 上追平全量微调，以及这个结论的边界
>
> 适合读者：用过 prompt，或读过 Prefix-Tuning / P-Tuning，但分不清「prompt design」「prompt tuning」「prefix tuning」的人

Prompt Tuning 经常被压缩成一句话：**只训 0.01% 的参数，就能打平全量微调。**

这句话不能算错，但省略了两个关键前提。第一，0.01% 是模型超过 10 亿参数之后才成立；在 T5-Small 上，默认配置的可训练参数占比是 0.0665%。第二，打平发生在 11B 的 T5-XXL 上；在 220M 的 T5-Base 上，它比单任务全量微调低 10 分。

论文真正想回答的问题不是「小参数能不能万能」，而是：**当模型足够大时，任务定义能不能从权重里搬出来，只放在输入前的一小段连续向量里？** 这篇精读按论文结构走：问题、方法、实验、消融、参数效率、域迁移、prompt ensemble、可解释性、边界。重点不是记住「0.00368%」，而是弄清这个数字在什么模型、什么 prompt 长度、什么基线之下成立。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | The Power of Scale for Parameter-Efficient Prompt Tuning |
| 作者 | Brian Lester、Rami Al-Rfou、Noah Constant |
| 机构 | Google Research |
| 发表 | EMNLP 2021；arXiv:2104.08691 |
| 模型 | T5.1.1 Small / Base / Large / XL / XXL（约 77M / 248M / 783M / 2.85B / 11.14B） |
| 任务 | SuperGLUE 8 个 NLU 任务；MRQA 域迁移；GLUE 转述检测 |
| 对照 | Model Tuning（单任务 / 多任务）、GPT-3 few-shot prompt design、Prefix Tuning、WARP、P-Tuning、Adapters |

论文的一句话结论是：

**冻结整个预训练模型，只在输入前拼接 k 个可训练的连续 token；在 T5-XXL（11B）上，prompt tuning 的 SuperGLUE 分数追平全量模型微调，而每个任务只多出 409,600 个参数（0.00368%）。模型越大，软提示越接近全量微调；小模型上则明显不如。**

三个关键数字：

- **90.0 对 90.1**：T5-XXL 上，prompt tuning 与多任务全量微调的 SuperGLUE dev 平均分只差 0.1；对单任务全量微调是 90.0 对 89.9。
- **409,600 / 11,135,741,952 = 0.00368%**：默认 prompt 长度 100、XXL 的可训练参数占比；换算下来任务参数少约 27,000 倍。
- **+12.5 F1**：SQuAD 训练、TextbookQA 零样本评测时，prompt tuning 相对全量微调的提升。

这三个数字都有口径：90.0 是 dev 分数，不是 test；0.00368% 对应长度 100，不是论文开头举例的 5 个 token；+12.5 是 7 个域迁移数据集里最大的一个，不是平均值。后面会逐条拆开。

把这篇论文放回路线图里，它的位置很清楚：

| 路线 | 任务定义放在哪 | 训练谁 | 每任务参数 |
|---|---|---|---|
| Prompt design（GPT-3） | 离散文本 prompt | 不训练 | 500–2000 个 token ID |
| Prefix-Tuning | 每一层的前缀激活 | 只训前缀 | 推理 0.1%–1% |
| P-Tuning | 输入层离散 + 连续模板 | 常联合微调模型 | 取决于模板 |
| Prompt Tuning（本文） | 输入前的纯连续 soft prompt | 只训 prompt | 长度 100 时 0.00368%（XXL） |
| P-Tuning v2 | 每一层的 deep prompt | 只训 prompt | 0.1%–3% |
| LoRA | 权重上的低秩增量 | 只训低秩矩阵 | 通常 0.01%–1% |

Prompt Tuning 的特别之处不是「参数最少」——prompt design 一个可训练参数都没有；也不是「效果最好」——它只在足够大的模型上追平微调。它的贡献是：**把「只训输入层 soft prompt 就够了」这件事，放到了 scaling 的坐标里，证明模型规模是这类方法成立的关键变量。**

## 01 | 问题：全量微调太贵，离散 prompt 太脆

适应预训练模型有两条老路。

第一条是 **model tuning（全量微调）**：每个下游任务复制一份完整模型，更新全部参数。它效果强，但成本随任务数线性增长。论文给了一个具体数字：T5-XXL 的一份模型副本约 42 GiB；如果有 N 个任务，就要存 N 份。推理时也要按任务分 batch，不能把不同任务的请求混在一起。

第二条是 **prompt design（离散提示）**：冻结模型，在输入前拼一段自然语言任务描述或几个示例。GPT-3 让这条路流行起来，但它的上限很明显。论文的对比是：GPT-3 175B 在 SuperGLUE 上的 few-shot 分数是 71.8，比全量微调的 T5-XXL 的 89.3 低 17.5 分；而 GPT-3 的参数量还比 T5-XXL 大 16 倍。

离散 prompt 还有三个结构性问题：

- **措辞敏感**：换一个词、换一个问法，分数可能大幅波动；
- **受输入长度限制**：能塞进上下文的描述和示例有限；
- **搜索仍在离散空间**：AutoPrompt、LPAQA 这类方法能找到更好的词，但词表组合爆炸没有变，梯度也不能完全利用。

Prefix-Tuning 和 WARP 往前走了半步：它们把 prompt 变成连续参数，用反向传播训练。但 Prefix-Tuning 在每一层都写入前缀激活，推理时仍有 0.1%–1% 的任务参数；WARP 只改输入和输出层，依赖 `[MASK]` 和额外的分类头，主要面向分类。论文想再简化一步：**只在输入层加一段 soft prompt，不碰中间层，不加任务头，也不做重参数化。**

这个问题的形式很干净：如果冻结模型已经具备语言能力，那么「任务是什么」能不能只通过输入前的一小段连续向量来表达？如果能，模型就可以被所有任务共享；任务切换只需要换 prompt。

## 02 | 方法：只训练输入前的一段连续向量

先把 T5 的接口写清楚。T5 把所有任务都转成 text-to-text：输入是 token 序列 X，输出是 token 序列 Y，模型参数为 θ，目标是最大化 `Pr_θ(Y | X)`。

离散 prompt 的做法，是在 X 前拼接一段 token P：

```text
Pr_θ(Y | [P; X])
```

P 来自模型固定的词嵌入表，θ 不动。GPT-3 的 prompt design 就是在这个约束下选 P。

Prompt Tuning 去掉「P 必须来自词表」这个限制。它给 prompt 单独一组参数 θ_P，目标变成：

```text
Pr_{θ; θ_P}(Y | [P; X])
```

训练时只更新 θ_P，θ 保持冻结。具体实现很轻：输入 token 先过嵌入层，得到矩阵 `X_e ∈ R^{n×e}`；soft prompt 是一个可训练矩阵 `P_e ∈ R^{p×e}`；两者按序列维拼接：

```text
[P_e; X_e] ∈ R^{(p+n)×e}
```

然后这个矩阵照常进入 T5 的 encoder-decoder。梯度从损失一路回传到 `P_e`，但不会更新 T5 的任何权重。

这里有几个容易混淆的点，需要一次说清：

- **它不是 prompt design。** prompt design 选的是词表里的离散 token；prompt tuning 学的是连续向量，不要求对应真实单词。
- **它不是 Prefix-Tuning。** Prefix-Tuning 在每一层都学习前缀激活；prompt tuning 只改输入层，中间层由冻结的 Transformer 自己计算。
- **它不是 P-Tuning。** P-Tuning 把离散模板和连续 token 混排，并且在 SuperGLUE 上常联合微调语言模型；prompt tuning 是纯连续、纯前置、模型全冻结。
- **它没有 task-specific head。** 分类被转成文本生成，输出仍然是 T5 的词表分布；不需要额外的分类层。
- **它没有重参数化网络。** Prefix-Tuning 用一个 MLP 或 LSTM 重新参数化前缀来稳定训练；prompt tuning 直接优化 `P_e`，论文说这在 SuperGLUE 的各任务和模型尺寸上都足够稳。

![任务定义放在权重里，还是放在输入前](images/fig02-architecture.png)

*图 2：Model Tuning 为每个任务复制一份完整 T5-XXL；Prompt Tuning 只换输入前的一段 soft prompt，冻结模型由所有任务共享。*

方法的设计空间主要有两个旋钮。

**prompt 长度 p。** 参数量是 `E × p`，E 是嵌入维度。p 越小，任务参数越少；但 p 太短，条件信号不够。论文的默认值是 100，比 Prefix-Tuning 常用的 10 个 token 长；不过因为只训输入层，总任务参数仍然更少。

**prompt 初始化。** 论文比较了三种：

- 随机均匀初始化，范围 `[-0.5, 0.5]`；
- 从 T5 词表里采样常见 token 的 embedding，取最常见的 5,000 个；
- 用类别标签的 embedding 初始化，多 token 标签取平均；如果标签不够填满 prompt，就用采样词表补齐。

类别标签初始化最符合直觉：既然希望模型输出这些标签，就把标签的 embedding 放进 prompt 里，让模型更容易把输出限制在合法类别上。论文的消融显示它通常最好，但在 XXL 上三种初始化差别会消失——这又是「规模买鲁棒性」的一个例子。

### 2.1 一个容易被忽略的前置条件：LM adaptation

T5 的预训练目标是 span corruption：把输入里的若干 span 挖掉，用 sentinel token 标记，让模型重建这些 span。这个目标有一个副作用：**模型在预训练中见到的输入总是带 sentinel，输出也总是以 sentinel 开头。**

全量微调很容易覆盖这个习惯；但 prompt tuning 只改输入前的 soft prompt，解码器的先验完全冻结。如果模型坚持输出 sentinel，prompt 很难把它掰回来。

论文因此比较了三种冻结方式：

1. **Span Corruption**：直接用原始 T5.1.1，冻结；
2. **Span Corruption + Sentinel**：给下游目标也加 sentinel，让格式更接近预训练；
3. **LM Adaptation**：用语言建模目标继续训练 T5 10 万步，让它学会「读自然文本、写自然文本」，然后再冻结。

第三种是论文的默认配置。这个 adaptation 只做一次，得到一个共享的冻结模型；所有下游任务都复用它。10 万步大约是原始 T5 预训练的 10%，不是零成本，但也不是每个任务都要付一次。

这一步很关键。没有 LM adaptation，T5 的 span corruption 先验会让 prompt tuning 在中型模型上直接失效：论文观察到 Base、Large、XL 在多个任务上「从不输出合法类别标签」，分数是 0%。这不是随机波动，三次运行的方差很低，而是模型根本没有学会在冻结状态下完成「读自然文本、写类别词」这件事。

所以，Prompt Tuning 的完整配方不是「拿一个现成 T5 直接加 soft prompt」，而是「**一个经过 LM adaptation 的冻结 T5 + 每个任务一段 soft prompt**」。论文后来 release 了 LM-adapted 的 T5.1.1 checkpoints，就是为了让这个前置条件可复现。

## 03 | 实验设置：五个尺寸、一个基准、两种基线

论文的主实验建立在 T5.1.1 的五个尺寸上：

| 尺寸 | 参数量（约） | 角色 |
|---|---|---|
| Small | 77M | 观察小模型的下限 |
| Base | 248M | 观察「规模不够」的典型区间 |
| Large | 783M | 接近十亿 |
| XL | 2.85B | 超过十亿，进入甜点区 |
| XXL | 11.14B | 论文的核心证据 |

评测集是 SuperGLUE 的 8 个任务：BoolQ、CB、COPA、MultiRC、ReCoRD、RTE、WiC、WSC。论文把每个任务转成 text-to-text 格式，但去掉了 T5 原本会加在输入前的任务名前缀。每个 prompt 只在一个任务上训练，没有多任务混合。

训练细节：

- 30,000 步；
- 常量学习率 0.3；
- batch size 32；
- Adafactor 优化器，weight decay 1e-5，β2 decay 0.8，关闭 parameter scaling；
- JAX / Flax 实现；
- 每个配置跑 3 次，报告均值和标准差；
- 在 dev 上早停，选默认指标；多指标任务取平均。

基线有两个：

- **Model Tuning（单任务）**：每个任务单独微调一份 T5.1.1，batch 设为 2^16 个 token；
- **Model Tuning（多任务）**：一个模型在所有任务上联合微调，输入前加任务名前缀，batch 2^20 个 token，并混入 DPR 数据；这是更强的基线。

另外，论文把 GPT-3 的 few-shot SuperGLUE 分数作为 prompt design 的参照。这里有一个口径要记住：**GPT-3 的 71.8 和 T5-XXL 的 89.3 来自论文引言，通常是 test 口径；图 1 画的是 dev 分数，所以图里 GPT-3 175B 约 73.2，T5-XXL 约 90.0。** 两组数字不能混着引用。

## 04 | 主结果：差距随规模缩小，直到消失

图 1 是整篇论文最重要的一张图。横轴是模型参数量（对数），纵轴是 SuperGLUE dev 平均分；四条线分别是单任务全量微调、多任务全量微调、prompt tuning、GPT-3 few-shot prompt design。

![规模把差距抹平](images/fig01-gap-closing.png)

*图 1：Prompt Tuning 在 Small 上只有 58.5，在 XXL 上到 90.0；与单任务全量微调的差距从 Base 的 10.0 分，收敛到 XXL 的 -0.1 分。*

把关键点读成表（数值从图 1 的 SVG 坐标读出，约 ±0.1）。五个尺寸依次约为 77M / 248M / 783M / 2.85B / 11.14B：

| T5 尺寸 | Prompt Tuning | Model Tuning（单任务） | Model Tuning（多任务） | 差距（单任务 − prompt） |
|---|---|---|---|---|
| Small | 58.5 | 62.8 | 63.4 | +4.3 |
| Base | 63.7 | 73.7 | 77.3 | +10.0 |
| Large | 75.8 | 81.3 | 85.4 | +5.5 |
| XL | 80.3 | 83.1 | 88.0 | +2.8 |
| XXL | 90.0 | 89.9 | 90.1 | -0.1 |

这张表有三个读法。

**第一，差距不是单调缩小。** Small 的差距是 4.3，Base 反而扩大到 10.0，Large 回到 5.5，XL 2.8，XXL 才追平。Base 是最难看的区间：模型已经有了一些语言能力，但还不够用 soft prompt 来「重新定向」；全量微调可以调整全部权重，prompt tuning 只能动输入前的一小段，差距因此最大。到 XL 之后，冻结模型的容量足够大，soft prompt 才开始接近全量微调。

**第二，追平的是「单任务」和「多任务」两个基线。** 在 XXL 上，prompt tuning 90.0，单任务 89.9，多任务 90.1。论文的措辞是「matches even the stronger multi-task baseline」；从数字看，它确实同时追平了两个基线，差别在 0.1 分以内。但这句话的主语是 11B 的 T5-XXL，不是任意尺寸。

**第三，prompt tuning 对 GPT-3 prompt design 是降维打击。** 图里 GPT-3 175B 的 dev 分数约 73.2；prompt-tuned T5-Large（783M）是 75.8，参数量小约 220 倍；prompt-tuned T5-Small（77M）是 58.5，已经接近 GPT-3 XL（1.5B）的 60.0，后者大约大 20 倍。论文的原话是「T5-Small matching GPT-3 XL (over 16 times larger), T5-Large beating GPT-3 175B (over 220 times larger)」。这里的「matching」和「beating」都是 SuperGLUE 平均分意义上的，不是每个任务都赢。

为什么规模会带来这种变化？论文没有给理论证明，但消融提供了三条经验线索：

- 大模型对 prompt 长度更不敏感：XXL 用 1 个 token 也能到 82.5；
- 大模型对初始化更不敏感：XXL 上随机、采样词表、类别标签三种初始化都在 90 附近；
- 大模型对预训练目标更宽容：即使不做 LM adaptation，XXL 也能到 82.7，而 Base/Large/XL 会直接 0%。

换句话说，**规模不只是把分数整体抬高，它还把方法从「需要精心调参」变成「怎么设都还行」。** 这对工程实践很重要：小模型上做 prompt tuning，调参成本可能比省下来的存储还高；大模型上，它才真正变成一个「便宜且稳」的选项。

## 05 | 消融：长度、初始化、预训练目标、adaptation 步数

论文第 3.2 节做了四组消融。它们共同回答一个问题：prompt tuning 的「超参数敏感性」有多强，以及规模如何改变这种敏感性。

### 5.1 prompt 长度：20 以后边际收益很小

论文在 `{1, 5, 20, 100, 150}` 五个长度上训练，其他设置固定为默认。论文图 3a 的读数如下：

| T5 尺寸 | 1 token | 20 tokens | 100 tokens | 150 tokens |
|---|---|---|---|---|
| Small | 46.6 | 57.1 | 58.5 | 58.8 |
| Base | 48.0 | 61.4 | 63.7 | 64.5 |
| Large | 46.1 | 72.3 | 75.8 | 73.9 |
| XL | 61.7 | 83.6 | 80.3 | 77.0 |
| XXL | 82.5 | 89.1 | 89.8 | 85.8 |

![prompt 长度：小模型靠它，大模型不太靠](images/fig03-prompt-length.png)

*图 3：XXL 用 1 个 token 也有 82.5；20 以后边际收益很小；150 在 XXL 上回落到 85.8。图 3a 与图 1 是同一默认配置，XXL 的 100-token 点两处分别读作 89.8 和 90.0，差 0.2，属于 SVG 读数误差。*

三条结论：

- **小模型必须靠长度补信号。** Small 从 1 个 token 的 46.6 涨到 100 个 token 的 58.5，提升 11.9 分；Base 从 48.0 到 63.7，提升 15.7 分。长度不够，prompt 表达不了任务。
- **20 以后收益递减，但不是每个尺寸都单调。** Small/Base/Large/XXL 从 20 到 100 只涨 0.7–3.5 分；XL 反而从 83.6 降到 80.3。论文说「increasing beyond 20 tokens only yields marginal gains」。
- **不是越长越好。** 150 个 token 在 XL 和 XXL 上反而下降（XL 77.0 对 80.3，XXL 85.8 对 89.8）。论文的脚注说，超过 100 对较大模型「mildly detrimental」。默认 100 是一个折中，不是普适最优。

这与 Prefix-Tuning 的观察一致：前缀长度超过某个点后，收益会饱和甚至转负。原因可能是长 prompt 增加了优化难度，也可能是冻结模型对过长条件的利用效率下降；论文没有展开。

### 5.2 初始化：小模型差距大，XXL 上消失

三种初始化在四个尺寸上的读数：

| T5 尺寸 | Random Uniform | Sampled Vocab | Class Label |
|---|---|---|---|
| Small | 56.2 | 59.3 | 58.5 |
| Base | 47.1 | 64.2 | 63.7 |
| Large | 67.1 | 74.1 | 75.8 |
| XXL | 89.8 | 87.5 | 89.5 |

在 Small/Base/Large 上，随机初始化明显落后；Base 上随机 47.1，比采样词表低 17.1 分。到了 XXL，三种初始化都在 87.5–89.8 之间，差距基本消失。论文的结论是「class-based initialization performs best」，但同时强调「once the model is scaled to XXL, those differences disappear」。

这条消融对实践的含义是：**如果你在小模型上做 prompt tuning，初始化不是可选项，而是必须调的超参；如果你在十亿参数以上的模型上做，初始化可以退化成「有个合理的起点就行」。**

还有一个有趣的观察：用类别标签初始化后，标签的 embedding 在训练后往往仍然留在 prompt token 的最近邻里。这说明模型确实把「可能的输出类别」存进了 prompt，作为生成时的参考。这个现象在可解释性一节还会出现。

### 5.3 预训练目标：span corruption 会让中型模型直接失效

这是最容易被忽略、但对复现最重要的一组消融。

| T5 尺寸 | Span Corruption | + Sentinel | LM Adaptation（100K） |
|---|---|---|---|
| Small | 51.4 | 48.7 | 58.5 |
| Base | 0.0 | 0.0 | 63.7 |
| Large | 0.0 | 37.2 | 75.8 |
| XL | 0.0 | 16.5 | 80.3 |
| XXL | 82.7 | 75.7 | 89.7 |

![预训练目标决定软提示能不能工作](images/fig04-pretraining.png)

*图 4：Base/Large/XL 的 Span Corruption 直接 0%：模型从不输出合法标签；LM adaptation 让五个尺寸都可用。*

这张表的信息量很大：

- **原始 T5 的 span corruption 目标不适合做冻结 prompt tuning。** Base、Large、XL 都是 0%；Small 反而有 51.4，XXL 有 82.7。论文检查后发现，中型模型在多个任务上「从不输出合法类别标签」，最常见的错误是复制输入片段或输出空字符串。三次运行的方差很低，说明不是随机失败。
- **给目标加 sentinel 只能救一部分。** Large 从 0 到 37.2，XL 从 0 到 16.5，但仍然远低于 LM adaptation；Base 还是 0。
- **LM adaptation 是真正的修复。** 五个尺寸全部可用，且随规模上升：58.5、63.7、75.8、80.3、89.7。

所以，Prompt Tuning 不是「对任何冻结模型都成立」的通用方法。它要求冻结模型已经具备「读自然文本、写自然文本」的行为；T5 的 span corruption 预训练恰好不提供这个行为。论文用 10 万步 LM adaptation 把 T5「转」成更接近 GPT-3 的接口，然后再冻结。这个 adaptation 是一次性的、所有任务共享的，但它确实是配方的一部分。

### 5.4 adaptation 步数：100K 最好，但不是每个尺寸都敏感

| T5 尺寸 | 0K | 10K | 50K | 100K |
|---|---|---|---|---|
| Small | 51.4 | 52.8 | 57.3 | 58.5 |
| Base | 0.0 | 58.1 | 60.5 | 63.7 |
| Large | 0.0 | 42.0 | 74.4 | 75.8 |
| XL | 0.0 | 55.4 | 73.1 | 80.3 |
| XXL | 82.7 | 82.1 | 86.4 | 89.8 |

![LM adaptation 的步数：一次投入，所有任务共享](images/fig05-lm-adaptation.png)

*图 5：100K 步在五个尺寸上都最好；Base/Large/XL 在 0K 时是 0%，10K 只救回一部分。*

几个读法：

- **0K 不是「稍微差一点」，而是「中型模型直接不能用」。** Base/Large/XL 都是 0；只有 Small（51.4）和 XXL（82.7）能工作。
- **10K 不够。** Base 回到 58.1，但 Large 只有 42.0，XL 55.4；模型刚开始从 span corruption 转向语言建模，行为还不稳定。
- **50K 已经接近可用。** Large 74.4、XL 73.1，和 100K 的差距在 1.2–7.2 分。
- **100K 最稳。** 五个尺寸都最高；XXL 从 82.7 到 89.8，提升 7.1 分。

论文说 100K 步大约是原始 T5 预训练的 10%，并指出「the transition from span corruption to a language modeling objective is not a trivial change」。这句话值得记住：**软提示的「便宜」是推理和存储层面的；在训练之前，你可能还需要一次性付出一笔 adaptation 成本。**

## 06 | 参数效率：0.01% 的前提是模型够大

Prompt Tuning 最常被引用的数字是「少于 0.01% 的任务参数」。这个说法来自论文的 Figure 4 和表 4，但需要把「模型尺寸」和「prompt 长度」一起说。

先看 T5-XXL、prompt 长度 100 的账：

| 项目 | 数值 |
|---|---|
| 可训练参数 | 409,600 |
| 冻结模型参数 | 11,135,741,952 |
| 可训练占比 | 0.00368% |
| 相对全量微调 | 约 27,000 倍更少 |
| 每份全量模型存储 | 约 42 GiB |
| 每份 prompt 存储 | 约 1.6 MB（fp32） |

如果按论文开头举例的 5 个 token 算，可训练参数是 20,480，占比 0.00018%，相对 11.14B 少约 543,000 倍，也就是「超过五个数量级」。论文的「20,480」和「five orders of magnitude」都对应这个长度 5 的例子；默认配置是长度 100，数字是 409,600 和约 27,000 倍。两个数都对，但不能混着说。

不同尺寸的占比也不一样。表 4 的 length 100 行：

| T5 尺寸 | 可训练参数 | 总参数（约） | 占比 |
|---|---|---|---|
| Small | 51,200 | 77.0M | 0.06648% |
| Base | 76,800 | 247.7M | 0.03101% |
| Large | 102,400 | 783.3M | 0.01307% |
| XL | 204,800 | 2.85B | 0.00718% |
| XXL | 409,600 | 11.14B | 0.00368% |

![参数效率：0.01% 的前提是模型够大](images/fig08-param-efficiency.png)

*图 6：length 100 时，只有 XL 和 XXL 低于 0.01%；Small 是 0.0665%。*

「少于 0.01%」在 length 100 下只对 XL（0.00718%）和 XXL（0.00368%）成立；Small 是 0.0665%，Base 是 0.0310%，Large 是 0.0131%。如果换成更短的 prompt，占比会下降，但小模型上的效果也会下降。这就是参数效率与效果之间的交换。

这里有一个小勘误：论文 Table 4 在 Large、length 100 这一格写的是 0.01907%，但按 102,400 / 783,252,480 计算是 0.01307%；同表 Large、length 150 的 0.01961% 才是对的。本文按定义计算，用 0.01307%。

把相邻方法放在同一张表里：

| 方法 | 任务特定参数 | 训练时额外成本 | 备注 |
|---|---|---|---|
| Model Tuning | 100%（11.1B） | 无 | 每任务一份完整模型 |
| Prefix-Tuning | 推理 0.1%–1% | 重参数化网络，训练参数更多 | 每层前缀，服务生成 |
| WARP | <0.1% | 输入 + 输出层 | 依赖 `[MASK]`，主要做分类 |
| Prompt Tuning | <0.01%（>1B，length 100） | 无 | 只训输入 soft prompt |
| Prompt Design | 0 个可训练参数 | 无 | 500–2000 个 token ID，质量最低 |
| Adapters | 2%–4%（BERT-Large） | 每层插入瓶颈层 | 改的是层内函数 |

这张表说明：**prompt tuning 不是「参数最省」的终点，而是「在效果可接受的前提下，参数最省」的一个点。** Prompt design 更省，但效果差；Prefix-Tuning 效果强，但推理参数更多；Adapters 效果接近全量微调，但参数占比高一个量级。Prompt Tuning 的位置是：只改输入，不改函数，靠规模把效果拉回来。

与 P-Tuning 的差别也值得单独说。P-Tuning 把离散模板和连续 token 混排，并且在 SuperGLUE 上需要联合微调语言模型才能拿到强结果；它还会在输入里加 anchor token（比如 RTE 的 hypothesis 后加问号）。Prompt Tuning 不做这些：纯前置、纯连续、模型全冻结、输入不动。两者都叫「continuous prompt」，但一个在「怎么把模板做得更强」，一个在「能不能只靠输入前的向量」。

## 07 | 域迁移：冻结模型不一定更差

论文第 5 节换了一个角度：如果冻结模型不能改自己的语言理解，它是不是更不容易过拟合训练集的词面线索？在域迁移上，这可能变成优势。

第一组实验是 MRQA 2019：在 SQuAD 上训练，零样本评测 7 个数据集。指标是 F1：

| 数据集 | 领域 | Model Tuning | Prompt Tuning | Δ |
|---|---|---|---|---|
| SQuAD（同域参考） | Wiki | 94.9 | 94.8 | -0.1 |
| TextbookQA | Book | 54.3 | 66.8 | +12.5 |
| BioASQ | Bio | 77.9 | 79.1 | +1.2 |
| RACE | Exam | 59.8 | 60.7 | +0.9 |
| RE | Wiki | 88.4 | 88.8 | +0.4 |
| DuoRC | Movie | 68.9 | 67.7 | -1.2 |
| DROP | Wiki | 68.9 | 67.1 | -1.8 |

![域迁移：冻结模型不一定更差](images/fig06-domain-shift.png)

*图 7：7 个迁移里 4 升 2 降 1 平；TextbookQA 的 +12.5 是最大单点，DROP 的 -1.8 是最差。*

读法：

- **多数场景更好，但不是全部。** 4 个提升、2 个下降、1 个基本持平。论文说「outperforms model tuning on the majority of out-of-domain datasets」，关键词是 majority。
- **域差越大，收益越大。** TextbookQA 是教科书领域，和 SQuAD 的 Wikipedia 差得最远，+12.5；BioASQ 是生物医学，+1.2；RACE 是考试题，+0.9。反过来，DROP 也是 Wikipedia，域差最小，prompt tuning 反而低 1.8。
- **同域参考几乎持平。** SQuAD 上 94.8 对 94.9，说明 prompt tuning 不是靠「普遍降分」换来的鲁棒性。

第二组是 GLUE 的两个转述检测任务：QQP（Quora 问题对）和 MRPC（新闻句子对），双向迁移：

| 训练 → 评测 | 方法 | Accuracy | F1 |
|---|---|---|---|
| QQP → MRPC | Model | 73.1 | 81.2 |
| QQP → MRPC | Prompt | 76.3 | 84.3 |
| MRPC → QQP | Model | 74.9 | 70.9 |
| MRPC → QQP | Prompt | 75.4 | 69.7 |

QQP→MRPC 的方向，prompt tuning 高 3.2 Accuracy、3.1 F1；反方向基本持平（+0.5 Accuracy，-1.2 F1）。论文的解释是：全量微调可能过参数化，容易记住训练任务里的词面线索；冻结模型把这个通道关掉了，prompt 只能通过输入表示去调制行为，因此更不容易过拟合。

这个解释是合理的，但证据边界要清楚：只有 QA 和转述两类任务，7 + 2 个数据集，不能外推成「prompt tuning 在所有域迁移上都更好」。更准确的说法是：**在论文选的这几个迁移方向上，冻结带来的正则化收益，有时能超过全量微调的容量优势。**

## 08 | prompt ensemble：5 个软提示的多数投票

全量模型的 ensemble 很贵：N 个模型要存 N 份 42 GiB，推理也要跑 N 次。Prompt Tuning 提供了一种便宜的 ensemble：同一个冻结模型，训练 N 个不同的 soft prompt，推理时把它们当作 N 个「模型」。

论文用 T5-XXL 训练了 5 个 prompt，每个任务一组，然后用多数投票合并。结果：

| 指标 | 5 个 prompt 平均 | 最好的单个 | Ensemble |
|---|---|---|---|
| SuperGLUE dev | 90.5 | 91.0 | 91.3 |

![prompt ensemble：5 个软提示的多数投票](images/fig07-ensemble.png)

*图 8：5 个 prompt 的平均是 90.5，最好的单个是 91.0，ensemble 是 91.3；每个任务都不低于平均。*

分任务看，ensemble 相对 5 个平均的增量：

- BoolQ +0.6；
- CB +0.7（Acc）/ +1.0（F1）；
- COPA +1.2；
- MultiRC +1.4（EM）/ +0.7（F1a）；
- ReCoRD +0.5（EM）/ +0.5（F1）；
- RTE +0.9；
- WiC +1.2；
- WSC +0.4。

增量不大，但成本极低：存储从 `5 × 42 GiB` 降到 `5 × 409,600` 个参数；推理时可以把同一个样本复制 5 份、配不同 prompt，放在一个 batch 里做一次前向，而不是跑 5 个模型。论文把这种效率称为「prompt ensembling」的主要卖点。

边界也要说清楚：这是 5 个 prompt、一个模型、SuperGLUE dev 的结果；ensemble 的增益（+0.8）本身很小，不能把它当成稳定的「免费提升」。它更像是一个「在冻结模型上做轻量集成」的可行性证明。

## 09 | 可解释性：像词，但不像指令

Soft prompt 是一串连续向量，不是自然语言。论文用「最近邻」来检查它学到了什么：对每个 prompt token，在冻结模型的词表 embedding 里找余弦距离最近的 5 个词。

观察结果：

- **最近邻形成紧密的语义簇。** 比如 `{Technology, technology, Technologies, technological, technologies}`，或者 `{entirely, completely, totally, altogether, 100%}`。随机从 embedding 空间采样的向量不会出现这种聚类，说明 prompt 确实学到了「像词」的表示。
- **类别标签会保留。** 用 class-label 初始化时，训练后的 prompt token 的最近邻里经常还能找到对应的标签；用随机或采样词表初始化时，标签也会出现在最近邻里，但会分散到多个 token 上。论文的解释是：模型把「可能的输出类别」存进 prompt 作为参考，用标签初始化让这件事更容易、更集中。
- **长 prompt 有冗余。** 长度 100 时，多个 prompt token 经常共享同一组最近邻；论文猜测要么是 prompt 容量过剩，要么是 prompt 没有顺序结构，模型很难把信息定位到特定位置。
- **序列整体不可读。** 单个 token 像词，但把整个 prompt 连起来看，读不出一个清晰的任务指令。论文明确说「we did not find our learned prompts to be interpretable」。
- **可能有领域 priming。** 在 BoolQ 上训练的 prompt，最近邻里高频出现 `science`、`technology`、`engineering`；BoolQ 里约 20% 的问题是「Nature/Science」类别。论文谨慎地说，这可能意味着 prompt 的一个作用是把输入解释到某个领域语境里，但还需要更多研究。

这一节的价值在于它同时给出了「是」和「不是」：**soft prompt 学到的不是一段人类可读的指令，而是一组词-like 的连续表示；它能承载类别信息和领域偏置，但不提供可解释的推理链路。** 把 prompt tuning 说成「自动学会一段 prompt」是不准确的；它学会的是一段对模型有效的条件向量。

## 10 | 边界与口径：十二条容易读错的结论

1. **「追平全量微调」只在 11B 上成立。** Base 上差 10.0 分，Large 差 5.5，XL 差 2.8；XXL 才到 -0.1。不要把 XXL 的结论外推到所有尺寸。
2. **默认 prompt 长度是 100，不是 5。** 论文开头的 20,480 参数 / 五个数量级是 length 5 的例子；默认配置是 409,600 参数 / 0.00368% / 约 27,000 倍。
3. **0.01% 不是所有尺寸都成立。** length 100 下，只有 XL 和 XXL 低于 0.01%；Small 是 0.0665%，Base 是 0.0310%，Large 是 0.0131%。
4. **LM adaptation 是配方的一部分。** 原始 T5 的 span corruption 会让 Base/Large/XL 直接 0%；100K 步 adaptation 大约等于原预训练的 10%，只做一次，所有任务共享。
5. **图 1 是 dev，引言里的 71.8 / 89.3 是 test。** 图里 GPT-3 175B 约 73.2，T5-XXL 约 90.0；两组数字不能混用。
6. **图 1 的具体数值是从 SVG 坐标读出的近似值。** 论文没有给逐点表格；本文表格标了「约 ±0.1」，用于看趋势，不应当成精确复现实验。
7. **prompt tuning 不是「任何冻结模型都能用」。** 预训练目标要能读写自然文本；span corruption 的中型模型会失败，WARP 式的 `[MASK]` 接口也不是同一个设定。
8. **它不是 P-Tuning。** P-Tuning 混合离散 + 连续模板，SuperGLUE 上常联合微调模型，还需要 anchor token；prompt tuning 是纯前置、纯连续、全冻结。
9. **它不是 Prefix-Tuning。** Prefix-Tuning 每层都写前缀，推理参数 0.1%–1%，训练时还有重参数化；prompt tuning 只改输入层，没有重参数化。
10. **域迁移是「多数更好」，不是「全面更好」。** 7 个 MRQA 迁移里 4 升 2 降 1 平；QQP→MRPC 显著更好，反方向 F1 还低 1.2。
11. **ensemble 增益很小。** 5 个 prompt 的平均 90.5，最好的单个 91.0，ensemble 91.3；+0.8 的平均增益，不能当成稳定的大幅提升。
12. **主实验只覆盖 SuperGLUE 和 T5。** 没有生成任务、没有 decoder prompt、没有多任务 prompt tuning 的主结果；这些是后续工作（P-Tuning v2、Prefix-Tuning、LoRA 等）的不同位置。

还有三个小口径：

- 论文正文说 prompt tuning 在 XXL 上「matches even the stronger multi-task baseline」，这里「match」是 90.0 对 90.1，差 0.1；单任务基线是 89.9，prompt tuning 还高 0.1。说「追平两个基线」比「超过所有基线」更准确。
- 「prompt-tuned T5-Small matching GPT-3 XL」是平均分意义上的接近（58.5 对 60.0），不是每个任务都打平；「T5-Large beating GPT-3 175B」是 75.8 对 73.2，高 2.6。
- 表 3 的 SuperGLUE 行是 dev 平均，90.5/91.0/91.3；它和单 prompt 的 90.0 不是同一组实验（ensemble 用了 5 个 prompt），不能直接相减当成 ensemble 的净增益。

## 11 | 结论：Prompt Tuning 真正贡献了什么

如果只记三句话：

1. **方法上，它把「任务定义」从权重里搬到了输入前的一小段连续向量。** 冻结整个模型，只训练 `P_e ∈ R^{p×e}`；没有 per-layer prefix，没有 task head，没有重参数化。这是对 Prefix-Tuning 和 P-Tuning 的进一步简化。
2. **证据上，它的效果随规模上升，直到追平全量微调。** T5-XXL 上 90.0 对 90.1（多任务）/ 89.9（单任务）；Base 上还差 10 分。规模不是背景变量，而是方法成立的核心条件。
3. **它的附加收益是存储、serving、域迁移和 ensemble。** 一份冻结模型服务所有任务；每任务只存 409,600 个参数；冻结带来一定的域迁移正则化；5 个 prompt 的 ensemble 只增加极少存储。

用一句话收束：

**Prompt Tuning 的胜利不是「小参数」的胜利，而是「规模」的胜利；0.00368% 只有在 11B 上才等于 90 分。**

把这条路线串起来看：

```text
离散 prompt 设计（GPT-3 / AutoPrompt / LPAQA）
        ↓ 仍在词表里搜索
Prefix-Tuning：每层前缀激活，服务生成
        ↓ 简化到输入层
Prompt Tuning：输入前 soft prompt，模型全冻结，靠规模追平微调
        ↓ 再把 prompt 推到每一层
P-Tuning v2：deep prompt，0.1%–3%，跨规模跨任务
```

旁边还有两条分支：P-Tuning 在输入层做「离散 + 连续」混合模板，常联合微调模型；LoRA 从权重空间做低秩更新。它们回答的是同一个问题的不同侧面——**任务特定的信息应该放在哪：输入前、每一层、还是权重里？**

今天回看，Prompt Tuning 的价值有两层。第一层是工程：它证明了「一份冻结大模型 + 每任务一个小 prompt」在 11B 规模上是可行的，为多任务 serving 和轻量适配提供了一个极简基线。第二层是科学：它把「模型规模」变成了 prompt 方法的核心变量，后面的 P-Tuning v2、Prefix-Tuning 变体、乃至 LoRA 的 scale 讨论，都在不同位置继续回答「规模、位置、参数预算」这三件事。

读这篇论文时，最该记住的不是 0.00368%，而是图 1 里那条从 58.5 爬到 90.0 的绿线。它说明：**软提示不是天然就能替代微调；是规模让它变得够用。**

## 参考文献

1. Lester, B., Al-Rfou, R., & Constant, N. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
2. Li, X. L., & Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
3. Liu, X., Zheng, Y., Du, Z., Ding, M., Qian, Y., Yang, Z., & Tang, J. GPT Understands, Too. arXiv:2103.10385, 2021.
4. Liu, X., Zheng, Y., Du, Z., Ding, M., Qian, Y., Yang, Z., & Tang, J. P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks. arXiv:2110.07602, 2021.
5. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
6. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
7. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
8. Hambardzumyan, K., Khachatrian, H., & May, J. WARP: Word-level Adversarial ReProgramming. ACL 2021. arXiv:2101.00121.
9. Schick, T., & Schütze, H. Exploiting Cloze Questions for Few Shot Text Classification and Natural Language Inference. EACL 2021. arXiv:2001.07676.
10. Shin, T., et al. AutoPrompt: Eliciting Knowledge from Language Models with Automatically Generated Prompts. EMNLP 2020. arXiv:2010.15980.
11. Jiang, Z., Xu, F. F., Araki, J., & Neubig, G. How Can We Know What Language Models Know? (LPAQA). TACL 2020.
12. Wang, A., et al. SuperGLUE: A Stickier Benchmark for General-Purpose Natural Language Understanding Systems. NeurIPS 2019. arXiv:1905.00537.
13. Fisch, A., Talmor, A., Jia, R., Seo, M., Choi, E., & Chen, D. MRQA 2019 Shared Task: Evaluating Generalization in Reading Comprehension. EMNLP Workshop 2019.
14. Rajpurkar, P., Zhang, J., Lopyrev, K., & Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
15. Kembhavi, A., et al. Are You Smarter Than a Sixth Grader? Textbook Question Answering for Multimodal Machine Comprehension. CVPR 2017.
16. Dua, D., et al. DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL 2019. arXiv:1903.00161.
17. Dolan, W. B., & Brockett, C. Automatically Constructing a Corpus of Sentential Paraphrases. IWP 2005.
18. Iyer, S., Dandekar, N., & Csernai, K. First Quora Dataset Release: Question Pairs. 2017.
19. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
20. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
