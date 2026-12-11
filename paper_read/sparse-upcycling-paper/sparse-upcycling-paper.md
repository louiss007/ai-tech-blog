# Sparse Upcycling 论文精读：把稠密检查点"升级回收"成稀疏 MoE

> 逐节拆解 Komatsuzaki、Puigcerver、Lee-Thorp 等《Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints》（ICLR 2023；arXiv:2212.05055）
>
> 适合读者：手上有预训练好的稠密模型，想知道"能不能少花算力就把它变成 MoE"的人；以及听过 upcycling、但不确定它到底复制了什么、路由器怎么初始化、初始掉点怎么补的人

到 2022 年，稀疏 MoE 已经从论文走进工程：GShard 把 600B 模型分片到 TPU，Switch Transformer 用 top-1 把路由成本砍半，GLaM 做到 1.2T 总参数，ST-MoE 把稳定性往前推了一步，Expert Choice 把路由矩阵转置、让专家挑 token。但这些模型有一个共同前提：**从零训练**。MoE 从零训练既贵又挑数据；专家需要足够多的 token 才能分化，batch 不够大时路由噪声很难压住。

另一边，大多数团队手上都有稠密检查点：T5、ViT、BERT、CLIP。它们是已经花掉的算力，也是最容易被复用的资产。Sparse Upcycling 的问题很直接：**能不能不从头训练，而是把一个训练好的稠密模型"升级回收"成一个稀疏 MoE，只花很少的额外算力，就拿到更多容量？**

论文的答案是可以，但有条件。它把这件事拆成三部分：一个模型手术配方（复制什么、展开什么、路由器怎么初始化）、一组设计决策（路由类型、MoE 层数、专家数、容量因子），以及一套消融（哪些决策真的重要、初始掉点从哪里来）。这篇精读的主线不是"MoE 更强"，而是"**当你只有稠密检查点和有限预算时，怎样把沉没成本变成稀疏容量，边界又在哪里**"。按"问题 → 手术 → 旋钮 → 结果 → 消融 → 边界 → 影响"展开。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints |
| 作者 | Aran Komatsuzaki、Joan Puigcerver、James Lee-Thorp、Carlos Riquelme、Basil Mustafa、Joshua Ainslie、Yi Tay、Mostafa Dehghani、Neil Houlsby |
| 机构 | Georgia Institute of Technology、Google Research |
| 发表 | ICLR 2023；arXiv:2212.05055v2，2023 年 2 月 |
| 问题 | 稠密训练成本高、已训练好的稠密检查点是沉没成本；MoE 从零训练又贵又吃数据 |
| 方法 | 从稠密检查点初始化稀疏 MoE：复制非 MLP 参数，把部分 MLP 展开成多个复制专家，路由器随机初始化，再按原超参继续训练 |
| 实验 | ViT B/32、B/16、L/32、L/16（JFT300M）；T5 Base、Large、XL（C4）；SuperGLUE、ImageNet 10-shot 与全量微调 |
| 关键词 | 混合专家、upcycling、专家选择路由、容量因子、模型手术、继续训练 |

把论文压成一句话：

**保留稠密模型的所有非 MLP 参数，每隔一层把 MLP 展开成 E 个完全相同的专家副本，加一个随机初始化的路由器，再沿用原来的学习率、批次和权重衰减继续训练；总参数随专家数增长，每 token 计算由容量因子控制。**

三个关键数字：

- **约 50%**：摘要口径。达到超过稠密对照的质量，只需要约原始稠密预训练沉没成本一半的额外训练算力；
- **+10% 到 +60%**：upcycling 最有效的额外预算区间，按相对原始稠密训练成本计；
- **约 120%**：从零训练的 MoE 语言模型要追平 upcycled 模型，需要约原始稠密检查点 120% 的计算预算。

先提醒三个口径：

- **"约 50%"是额外训练算力相对原始稠密预训练成本的比例，不是总参数或总 FLOPs 减半。** 原始稠密训练的成本已经沉没、不重复计入；upcycling 只是在它之上追加一小段训练；
- **upcycling 的总参数随专家数增长，不是"小模型"。** 例如 T5-Base 从 248M 变成 2.00B，ViT-B/16 从 100M 变成 978M；稀疏省的是每 token 计算，不是显存和总参数；
- **"超过 continued dense"只在特定预算区间成立。** 额外预算很大（超过 100%）时，从零训练的 MoE 会追平；upcycling 是"有限预算下的更优解"，不是无条件更优。

## 01 | 问题：沉没成本、数据饥渴与结构手术

过去十年，扩大规模是提升性能最稳的路径，但成本涨得更快。论文给了一组直观的数字：BERT-Large（345M 参数，2018）大约需要 0.5 ZFLOPS 训练，GPT-3（175B，2020）需要 314 ZFLOPS，PaLM（540B，2022）需要 2527 ZFLOPS。绝大多数 SOTA 模型仍然是从随机初始化开始训练的，结果是：能参与大模型研究的团队越来越少。

MoE 提出另一条路：把总参数和每 token 计算解耦。Transformer 块里的 MLP 换成多个专家，路由器给每个 token 选少数专家；总参数可以随专家数增长，每 token 只算被选中的那部分。这条路已经跑通过：GShard、Switch、GLaM、ST-MoE、Expert Choice 都在语言或视觉上拿到过显著收益。

但 MoE 从零训练有它自己的门槛：**吃数据、吃 batch、吃工程**。专家要看到足够多、足够多样的 token 才会分化；路由是离散选择，训练早期容易不稳定；大 batch 和跨设备 AllToAll 又要求一整套分布式实现。对大多数团队来说，从零训一个 MoE 不现实。

论文抓住的正是这个缝隙：**稠密检查点本身就是一大笔已经花掉的算力。** 公开可用的 T5、ViT、BERT 随处可见，它们编码了海量数据上学到的特征。与其把这些权重丢掉重来，不如把它们"升级"成一个容量更大的稀疏模型。

论文给出两个典型场景：

1. **你有一个预训练好的稠密 Transformer，预算有限，想把它变强。** upcycling 让你在原有检查点上追加一小段训练，而不是从零开始；
2. **你准备训一个大模型，但不确定稠密还是 MoE 更合适。** 可以先训稠密模型，等它饱和后再 upcycle 成 MoE；这样两条路都保留，不必一开始就押注。

这里的关键难点不是"复制权重"本身，而是**改变结构带来的初始性能下降**。把一个训练好的 MLP 换成一堆专家加路由器，网络的前向函数立刻偏离原来的解；路由器是随机初始化的，token 可能被分到不合适的专家，甚至一个专家都没选中。论文的核心贡献之一，就是一套让这个"掉点"可控、可恢复的模型手术配方，以及大量消融。

和已有工作相比，upcycling 的位置很清楚：

| 方向 | 做法 | 与 upcycling 的区别 |
|---|---|---|
| Net2Net | 函数保持初始化，把模型变深或变宽 | 目标是更大的稠密模型，不引入稀疏性 |
| Gopher 的 warm start | 复制层做 depth tiling，热启动更大的稠密模型 | 同样是稠密到稠密；论文里叫"dense upcycling" |
| 渐进式增长 | 分阶段加层、加宽 | 多数是稠密增长，不改变推理计算 |
| 剪枝 | 从大模型删参数 | 方向相反：upcycling 是把稠密模型"长大"成稀疏模型 |
| 从零训练 MoE | 随机初始化专家和路由器 | 不复用沉没成本，需要完整训练预算 |

一句话区分：**upcycling 不是把模型变大，而是把"每 token 计算"按住不变，把"总参数"放大。** 这也是它和 warm start、depth tiling 最本质的不同。

## 02 | 方法：一次模型手术

论文把 upcycling 画成一次"模型手术"（Figure 1）。输入是一个训练好的稠密检查点，输出是一个结构相同、但部分 MLP 被替换成 MoE 的新模型。步骤如下：

1. **保持 Transformer 块的层数和形状不变。** 不加深、不加宽，只改 MLP 的内部结构；
2. **选一部分 MLP 层展开成 MoE 层。** 默认每隔一层替换一次，从第二层开始；Base 模型 12 层里换 6 层，Large / XL 24 层里换 12 层；
3. **复制所有其他参数。** 没有被替换的 MLP、LayerNorm、注意力、embedding、输出层，全部从原检查点搬过来；
4. **每个 MoE 层放固定数量的专家。** 每个专家初始化成原 MLP 的一份完整拷贝，默认 32 个专家；
5. **加一个路由器。** 路由器在原结构里不存在，所以随机初始化；论文用零均值、标准差 0.02 的正态分布；
6. **继续训练。** 沿用原来的 batch size、学习率 schedule 和 weight decay；因为原检查点用的是 inverse square root 学习率，继续训练不会出现学习率断点。

![upcycling 的模型手术](images/fig01-upcycling-surgery.png)

*图 1：左：原始稠密块；右：把 MLP 展开成 E 个专家，每个专家复制原 MLP 权重，路由器从零初始化；注意力、LayerNorm、embedding 保持不变。*

用伪代码表示：

```text
new = copy(dense_checkpoint)
for layer in selected_layers:
    mlp = new[layer].mlp
    new[layer].mlp = MoE(
        experts = [copy(mlp) for _ in range(E)],
        router  = random_init(),
    )
continue_train(new, same_hparams)
```

路由采用 Expert Choice。设一个 MoE 层有 E 个专家、n 个 token，路由器输出矩阵 R：

```text
R ∈ R^(n×E),  r_ij ≥ 0,  Σ_j r_ij = 1
T = C · (n / E)
对每一列 j：选该列分数最高的 T 个 token
```

也就是说，**每个专家独立地从整个 batch 里挑 top-T 个 token**，T 由容量因子 C 控制。C = 1 时每个专家恰好处理 n/E 个 token；某些 token 可能被多个专家选中，也可能一个都没被选中。C > 1 时每个专家处理更多 token，质量通常更高，但每 token 计算也更高。

语言模型的解码器是例外：训练时用完整 batch 的 teacher forcing，推理时是逐 token 自回归解码，两者看到的 token 集合不同。为了避免这个差异，解码器改用 Top-K（K = 2）路由，并加一个缩放系数 0.01 的辅助 MoE 损失，让 token 在专家间分布更均匀。

为什么复制 MLP 而不是随机初始化专家？因为原 MLP 已经编码了有用的特征，复制相当于给每个专家一个"不错的起点"；随机初始化则要重新学一遍。消融里这一点很明显：有限预算下随机初始化的专家追得很慢，预算足够大时才慢慢追平（见第 5 节）。

为什么这个手术的初始掉点可控？直觉是：如果每个专家都是原 MLP 的拷贝，那么一个 token 只要被至少一个专家选中，并且路由权重归一化到和为 1，它的输出就和原来稠密模型的 MLP 输出完全一致。初始掉点主要来自两类 token：一个专家都没选中的，以及被多个专家选中、权重没有归一化的。容量因子越大，没被选中的 token 越少；权重归一化则让被选中的 token 精确复现原函数。论文在附录 B.8 里把这层直觉讲得很清楚。

## 03 | 路由与设计：七个旋钮

upcycling 的效果，很大程度由 MoE 层的配置决定。论文把默认配方和每个旋钮的作用列得很细。先把默认配置放在一张表里：

| 旋钮 | 默认设置 | 作用 |
|---|---|---|
| 路由类型 | 编码器 Expert Choice；语言解码器 Top-2 | EC 按训练时间优于 Top-K 和 Switch；解码器用 Top-K 匹配自回归推理 |
| MoE 层比例 | 每隔一层，约一半 | 太少容量不够，太多变慢且初始掉点更大；40%–50% 是甜点 |
| 专家数 | 32 | 更多专家通常更好，但初始掉点更大；32 是受控预算下的折中 |
| 容量因子 C | 2 | 每步质量随 C 上升，但按训练时间算 C=2 最好 |
| 专家初始化 | 复制原 MLP | 有限预算下远好于随机初始化 |
| 优化器状态 | 仅视觉复用 | 视觉有提升，语言没有观察到提升 |
| 路由权重归一化 | 仅视觉 | 视觉提升，语言反而下降 |

**路由类型。** Expert Choice 和 Top-K 的区别是"谁选谁"：Top-K 是每个 token 选专家，Expert Choice 是每个专家选 token。后者的专家级负载由构造保证均衡，不需要辅助损失；代价是 token 可能被 0 个或多个专家选中。论文在视觉和语言上都比较了两种路由：按步数看，Top-K 配合 Batch Priority Routing（BPR）可以和 Expert Choice 打平；但 Expert Choice 每步略快，按训练时间算更好。在语言解码器里，Top-K 更贴合自回归推理，所以保留。

![Expert Choice 路由](images/fig02-expert-choice.png)

*图 2：左：路由器矩阵 R，每行是一个 token 在 E 个专家上的分布；右：每个专家按列选 top-T 个 token，T = C·(n/E)。与 Top-K 的"每行选专家"相反，Expert Choice 保证每个专家恰好收到 T 个 token，但 token 可能被 0 个或多个专家选中。*

还有一个不显眼但重要的参数：**路由分组大小**。路由器在每个组内做 top-T，论文用最大 4096 个 token 一组。组越小，路由越快，但不同组之间的专家分配方差越大，可能有更多 token 一个专家都没被选中；组越大，越接近全局均衡，但路由开销也更高。论文的消融显示，增大组大小对 Expert Choice 的影响不大，但对 Top-K 的初始表现有改善——这也侧面说明 EC 的负载均衡更不依赖分组。

**MoE 层数。** 更多 MoE 层意味着更大容量，但也更慢；而且改动越多，初始掉点越大。论文默认替换一半的 MLP 层（12 层换 6 层，24 层换 12 层）。消融显示，在 12 层的 B/16 上，最后 5 到 6 层做 MoE（约 40%–50%）是质量与时间的折中；把第一层也换掉往往会出问题。

**专家数。** 每个新专家都带来新参数，但不显著增加每 token 计算，因为每个专家处理的 token 数与专家数成反比。所以在固定容量因子下，加专家主要是加参数。消融显示，B/16 从 2 个专家加到 128 个，上游指标稳步上升，下游在某个点后收益递减；同时专家越多，初始掉点越重。

**容量因子。** C 控制每个 token 平均被多少专家处理。C = 1 时每 token 计算与稠密模型接近，质量增益主要来自参数容量；C = 2 时每 token 计算大约翻倍，质量更高。论文发现，按每步看 C 越大越好，但按训练时间算，C = 2 是语言和视觉共同的甜点。

**专家初始化。** 默认复制原 MLP。论文也试了随机初始化，以及"复制加高斯噪声"来促进专家分化。结论是：有限预算下随机初始化明显更差；噪声加多了变差，加少了几乎没影响。

**优化器状态与权重归一化。** 这两项只在视觉上有效。视觉模型复用原检查点的优化器状态有稳定提升；把路由后的 combine 权重归一化到和为 1，也能降低初始掉点。语言模型两项都没有收益，权重归一化甚至让 SuperGLUE 从 79.3 降到 78.8。论文的猜想是：视觉模型全程用 Expert Choice，语言模型是编码器 Expert Choice、解码器 Top-K，两者对归一化的反应不同。

这张表也说明：**upcycling 不是"复制 + 加专家"这么简单，它有一组互相耦合的超参。** 同一套配方在视觉和语言上并不完全通用，后面第 6 节会把这一点展开。

## 04 | 结果：更少额外算力，更好质量

实验分成视觉和语言两条线：

- **视觉**：ViT B/32、B/16、L/32、L/16，在 JFT300M 上预训练，验证集 894,574 个样本；下游用 ImageNet 10-shot 线性探针（5 个随机种子、固定 L2 = 1024）和全量微调；
- **语言**：T5 Base、Large、XL，在 C4 上用 span corruption 预训练，再在 SuperGLUE 全部任务上按比例混合微调 200K 步；Base 由作者自己预训练 1M 步（batch 512，Adafactor，峰值学习率 0.01），Large / XL 从官方 T5 1.1 检查点出发。

基线有三个：**继续训练稠密模型**（dense continuation）、**从零训练 MoE**、以及 **dense upcycling**（用 depth tiling 热启动一个更大的稠密模型）。

参数规模先把账摆清楚。Table 1 的稠密到稀疏对照如下：

| 模型 | 稠密参数 | 稀疏参数（MoE 层 / 专家） |
|---|---|---|
| ViT B/32 | 101M | 980M（6/12，32） |
| ViT B/16 | 100M | 978M（6/12，32） |
| ViT L/32 | 324M | 3.44B（12/24，32） |
| ViT L/16 | 322M | 3.44B（12/24，32） |
| T5 Base | 248M | 2.00B（6/12，32） |
| T5 Large | 783M | 7.22B（12/24，32） |
| T5 XL | 2.85B | 26.26B（12/24，32） |

稀疏模型的总参数约为稠密的 8 到 11 倍。注意，这不是"训练一个更大的稠密模型"：多出来的参数是专家，每个 token 只走其中一部分，所以每 token FLOPs 仍然可控。代价是显存和总参数随专家数增长，这部分在第 6 节会展开。

训练与并行也值得记一笔。语言 Base 用 Adafactor、inverse square root 学习率、峰值 0.01，预训练 1M 步；upcycling 在 TPU v4 上跑，Base / Large 用 64 个芯片，XL 用 256 个；所有规模都用专家并行，只有 XL 额外用 4 路模型并行。视觉用 JFT300M、batch 4096、峰值学习率 4×10⁻⁴；B/32 和 L/32 训练 14 个 epoch，B/16 和 L/16 训练 28 个 epoch，upcycling 从"训练到一半"的检查点开始。这些细节决定了"同样额外预算"到底怎么算，也说明论文的结论是在一套具体的 TPU 配置下得到的。

先看主结果。论文的 Figure 2（上游）和 Figure 3（微调）都用"质量 vs 额外训练时间（TPU-core-days）"来展示增益；下面的示意图把上游的趋势放在一起看，横轴是相对原始稠密训练成本的百分比：

![质量 vs 额外训练时间](images/fig03-quality-cost.png)

*图 3：左：视觉上游 JFT Precision@1；右：语言上游 C4 准确率。横轴是相对原始稠密检查点的额外预训练时间。稠密继续训练（灰）缓慢上升，upcycling（橙）斜率更陡；水平虚线是原检查点的质量。*

论文最直观的一个例子是 ViT-B/16：**在 ImageNet 10-shot 上提升至少 1 个点，继续训练稠密模型需要额外 58% 的训练时间，而 upcycling 只需要 13%。** 这就是摘要里"用约一半沉没成本"的来源——不是总算力减半，而是达到同样提升所需的追加算力少了一个量级。

视觉的详细数字（JFT 上游与 ImageNet 10-shot 下游）：

| 模型 / 方法（额外预算） | JFT Prec@1 | ImageNet 10-shot |
|---|---|---|
| Dense B/16（0） | 46.67 | 72.19 |
| Upcycling B/16（+13.5%） | 47.81 | 73.19 |
| Dense B/16 继续（+58.3%） | 48.12 | 73.28 |
| Upcycling B/16 大预算（+94.1%） | 52.59 | 76.48 |
| Dense L/16（0） | 53.54 | 78.63 |
| Upcycling L/16（+10.9%） | 53.89 | 78.78 |
| Upcycling L/16 大预算（+75.6%） | 56.71 | 79.70 |
| MoE B/16 从零（+80.6%） | 50.24 | 74.96 |

全量微调的趋势类似：B/16 从稠密的 83.77 到 upcycling 的 84.13（+13.5% 预算），大预算下到 85.67；L/16 从 86.50 到 86.56，大预算下到 87.10。视觉上游的增益基本能干净地传导到下游。

语言的结果更值得细看。下表把 C4 上游准确率和 SuperGLUE 下游分数放在一起，括号里是额外预算：

| 模型 / 方法（额外预算） | C4 准确率 | SuperGLUE |
|---|---|---|
| Dense Base（0） | 67.97 | 77.17 |
| Dense Base（+60%） | 68.33 | 77.05 |
| Upcycling Base（+61%） | 69.78 | 79.23 |
| MoE Base 从零（+61%） | 69.52 | 74.45 |
| Upcycling Base（+91.5%） | 70.22 | 79.72 |
| MoE Base 从零（+91.5%） | 70.12 | 76.82 |
| Dense Large（0） | 71.80 | 85.06 |
| Upcycling Large（+63.9%） | 73.34 | 86.04 |
| Upcycling Large（+93.1%） | 73.68 | 86.74 |
| Upcycling XL（+110.5%） | 75.03 | — |

几个观察：

1. **同样约 60% 的额外预算，upcycling Base 的 SuperGLUE 是 79.23，继续训练稠密只有 77.05，高约 2.2 分。** 论文引言还给了另一组例子：upcycled T5-Large 和 T5-Base 用 46% 和 55% 的额外训练，在 SuperGLUE 上取得 1.5–2 个绝对点的提升；这是引言的概括，下面的表格是逐点数字，两者口径略有差异，但方向一致；
2. **从零训练的 MoE 在同样预算下明显更差。** +61% 预算时，MoE Base 从零只有 74.45，比稠密还低；upcycling 是 79.23。原因是它没有复用稠密检查点，专家和路由器都要从头学；
3. **upcycling 的增益在语言上不总是单调。** 论文 Figure 3 右图显示，微调后的方差比视觉大；但整体趋势仍然偏向 upcycled 模型。

接下来是论文里最容易被忽略、但最重要的两张对比图。

![upcycling 对比从零训练与 dense upcycling](images/fig04-vs-scratch.png)

*图 4：upcycling（橙）、从零训练 MoE（绿）、dense upcycling（紫）、稠密继续训练（灰）的质量-成本曲线。从零训练的 MoE 语言模型要跑到约 120% 的原始稠密预算才追平 upcycling；dense upcycling 很快超过原检查点，但始终低于 sparse upcycling。*

**对比从零训练 MoE。** 从零训练的 MoE 有一个优势：专家从第一天起就独立发展，学习率可以更大，分化更充分。所以它的曲线斜率更陡。但因为它没有复用稠密检查点的算力，起点低，需要约 **120%** 的原始稠密预算才追平 upcycled 模型。论文的判断很直接：**预算大于 100% 时，从零训练 MoE 可能更划算；预算小于 100% 时，upcycling 是更有效的资源利用方式。**

**对比 dense upcycling。** 论文还试了 Gopher 式的 warm start：把稠密的 Base 检查点按 depth tiling 复制层，热启动一个更大的稠密模型。它很快超过原始检查点，但始终低于 sparse upcycling。原因也清楚：dense upcycling 增加的是"每 token 都要算"的稠密参数；sparse upcycling 增加的是"按 token 选择"的专家参数。在同样的追加预算下，后者的容量利用率更高。

## 05 | 消融：初始掉点从哪里来

upcycling 最反直觉的地方，是它明明改了结构，却没有把模型"改坏"。论文用一整节（附录 B）拆这件事。先把结论放前面：**初始掉点主要来自路由，而不是来自复制权重；大部分设计决策是在"降低初始掉点"和"增加容量"之间做权衡。**

### 初始掉点的机制

把一个 MLP 换成 E 个专家后，前向函数是否还等于原 MLP，取决于两件事：

- **token 有没有被至少一个专家选中。** 一个都没选中的 token，这一层只走残差，等于少算了一次 MLP；
- **被多个专家选中时，combine 权重有没有归一化。** 如果权重和不为 1，输出会被放大或缩小。

论文在附录 B.8 给出一个很干净的结论：**当归一化 combine 权重、并且容量足够大时，被至少一个专家选中的 token，其输出与原稠密模型完全一致。** 增大 C 会减少"一个都没选中"的 token；归一化则让"被选中"的 token 精确复现原函数。这就是为什么视觉模型加权重归一化能明显降低初始掉点。

举一个具体例子。一个 token 被三个专家选中，路由权重是 0.3、0.2、0.1，和为 0.6；归一化后变成 0.5、0.333、0.167，输出按这个比例加权。如果只被一个专家选中，归一化后权重是 1.0，输出就等于原 MLP。这个操作在视觉上明显降低初始掉点，在语言上却略微有害；论文的猜想是与解码器使用 Top-K 有关。

位置也有影响。论文比较了 MoE 层放在底部、顶部连续、以及交错三种方式：**放在底部初始掉点最大，放在最后几层连续或交错最小。** 直觉是底层特征更通用，替换底层对前向函数的扰动更大；顶层更接近任务输出，替换的影响更局部。专家数也有影响：专家越多，初始掉点越重，但后续可以恢复，有时还能到更高。

### 设计决策的消融

| 消融 | 关键观察 | 含义 |
|---|---|---|
| 稠密预训练量 | 从不同成熟度的检查点出发，upcycling 的增益基本一致 | 不需要等稠密模型完全收敛 |
| 路由类型 | EC 与 Top-K+BPR 按步数接近；EC 按训练时间更快；两者都优于稠密 | 路由不是越复杂越好，但 EC 更适合这套配方 |
| 容量因子 | 视觉 C=2/3 优于 C=1/5；语言 C=2 最好 | 按训练时间算，C=2 是共同甜点 |
| 专家数 | 2→128，上游稳步上升，下游收益递减 | 加专家主要加参数，不显著加每 token 计算 |
| MoE 层数 | 12 层 B/16 上，Last-5 到 Last-6（40%–50%）最好 | 太多层变慢且初始掉点大；第一层不要换 |
| 专家初始化 | 随机初始化长期落后，预算足够大才追平 | 复制 MLP 是有限预算下的关键捷径 |
| 优化器状态 | 视觉复用有提升，语言无提升 | 配方不是跨模态通用 |
| 权重归一化 | 视觉提升，语言下降 | 同上；与路由组合有关 |

![三个旋钮的消融](images/fig05-ablations.png)

*图 5：三个主要旋钮的消融。左：容量因子（C=1→5）；中：专家数（2→128）；右：MoE 层数（Last-1→Last-11）。C=2、更多专家、40%–50% 的层数通常是质量与计算的折中；曲线是示意图，趋势来自论文附录 B 的文字与坐标。*

几个具体数字值得记住。Table 2 是 L/32 视觉模型、7 个额外 epoch 的对比：

| 配置 | JFT Prec@1 | ImageNet 10-shot |
|---|---|---|
| Dense | 49.60 | 73.59 |
| EC，C=1，从稠密 | 51.91 | 74.04 |
| Top-K，K=1，从稠密 | 51.51 | 74.40 |
| EC，C=2，从稠密 | 52.80 | 74.83 |
| Top-K，K=2，从稠密 | 52.88 | 74.91 |

按步数看，Top-K 和 EC 几乎打平；但 EC 每步略快，按训练时间算更好。两者都明显优于稠密。另一组 Table 3 是"从零训练"的视觉模型，用来单独看权重归一化的影响：C=1 时，不归一化 48.71 / 69.68，归一化 48.23 / 70.19；C=2 时，不归一化 50.02 / 71.26，归一化 49.75 / 71.55。归一化在上游略降、下游略升，整体不伤；而在 upcycling 场景里它是明确有帮助的。

### 没成功的尝试

论文在附录 B.9 列了一串负结果，这些比成功经验更有信息量：

- 给路由器权重、专家权重或两者加高斯噪声，想促进分化：没用；
- 单独调整专家或路由器的学习率：普遍变差，学习率调大还更容易不稳定；
- 给路由器 softmax 加固定温度：没用；
- 换路由器初始化方式、加 router z-loss（ST-MoE 的做法）：都没有显著提升。

这说明 upcycling 的收益主要来自"复用稠密权重 + 合适的容量/路由配置"，而不是靠某个正则化技巧。也提醒我们：**MoE 的很多"技巧"是场景相关的，换一个起点、换一个模态，结论可能反过来。**

## 06 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **"约 50%"是额外算力相对原始稠密预训练成本的比例。** 原始稠密训练的成本已经沉没，不重复计入；它不代表总 FLOPs 或总参数减半。
2. **upcycling 只在 +10% 到 +60% 的额外预算区间最有效。** 预算超过 100% 时，从零训练的 MoE 可能追平；它不是无条件更优。
3. **总参数和推理显存随专家数增长。** T5-Base 从 248M 到 2.00B，ViT-B/16 从 100M 到 978M；稀疏省的是每 token 计算，不是显存。
4. **C = 1 时每 token FLOPs 与稠密接近，质量增益来自容量；C = 2 时每 token 计算大约翻倍。** 公平比较是"质量 vs 计算"，不是"免费变强"。
5. **初始掉点不可避免。** 路由器是随机初始化的，论文证明它可以恢复，但没有给出"任何设置都不掉点"的保证。
6. **路由选择依赖架构。** 编码器用 Expert Choice，语言解码器必须用 Top-K 来匹配自回归推理；换任务、换解码方式，最优路由可能不同。
7. **配方不跨模态通用。** 优化器状态复用和权重归一化对视觉有效，对语言无效甚至有害。
8. **复制专家是有限预算下的捷径，不是永久优势。** 随机初始化的专家在预算足够大时会追平；复制带来的领先会随着训练变长而缩小。
9. **实验范围有限。** 视觉只有 JFT300M 一个预训练集，语言只有 C4 + SuperGLUE；没有多模态、语音、强化学习。
10. **下游评估有限。** 视觉用 ImageNet 10-shot 和全量微调，语言只用 SuperGLUE；其他任务类型没有覆盖。
11. **具体数字依赖起点和预算点。** "13% vs 58%"是 ViT-B/16 的特定例子；"1.5–2 分、46%/55%"是 T5 的引言例子；换模型、换预算，数字会变。
12. **论文没有分析专家 specialization。** 专家是否按语言、句法、语义或图像类别分化，没有探针；我们只知道路由有效，不知道它学到了什么。
13. **Base 与 Large/XL 的起点不完全一致。** Base 是作者自己预训练的，Large/XL 用官方 T5 1.1 检查点；跨规模比较要留意这个差异。
14. **没有推理延迟/吞吐分析。** MoE 推理要做 dispatch / combine，Expert Choice 还会让不同 token 走不同数量的专家；论文没有给部署侧的系统测量。

### 一个简单的判断清单

把论文的结论用于工程时，可以先问四个问题（前三个来自论文，第四个是工程推断，论文没有系统验证）：

1. **你手上有没有一个训练得差不多的稠密检查点？** 没有的话，upcycling 不适用——它的全部收益都建立在复用稠密权重上；
2. **你打算追加的预算是否在原始稠密成本的 10%–60%？** 在这个区间 upcycling 最划算；如果预算超过 100%，从零训练 MoE 可能更合适；
3. **你能不能接受总参数和显存随专家数增长？** upcycling 省的是每 token 计算，不是显存；部署对显存极敏感时，要重新算账；
4. **你的下游任务和原检查点的预训练分布是否接近？** 这是工程推断：upcycling 复用原模型的特征，分布差太远时，专家的起点可能不再"好"，收益会打折。

## 07 | 影响：upcycling 成为 MoE 的起手式

Sparse Upcycling 的长期价值，不是提出一个新路由器，而是把"**稠密预训练 → 稀疏继续训练**"变成一条可复制的工程路径。它和前面几篇 MoE 论文的关系可以这样摆：

| 工作 | 关键点 | 与 upcycling 的关系 |
|---|---|---|
| Sparsely-gated MoE（2017） | top-k 路由 | 稀疏 MoE 的起点 |
| GShard（2020） | top-2 + 容量 + 辅助损失 | 把 MoE 推到 600B |
| Switch（2021） | top-1 路由 | 把路由成本砍半 |
| Expert Choice（2022） | 专家选 token | upcycling 的默认路由 |
| V-MoE（2021） | 视觉 MoE | upcycling 视觉分支的基座 |
| Sparse Upcycling（2022/23） | 稠密检查点 → 稀疏 MoE | 本文 |
| CLIP-UP / MoLEx / STAPLE（2025–26） | 把 upcycling 用到 CLIP、层专家、静态模块 | 后续扩展 |

![upcycling 的谱系](images/fig06-lineage.png)

*图 6：upcycling 在 MoE 谱系里的位置。稠密检查点经"复制 + 展开 MLP + 加路由"变成稀疏 MoE；向上承接 GShard / Switch / Expert Choice，向后延伸到 CLIP-UP、MoLEx、STAPLE 等复用检查点的工作。*

几条具体的继承关系：

- **Expert Choice**：本文把 EC 作为编码器和视觉模型的默认路由，并用消融证明它按训练时间优于 Top-K 和 Switch；这让 EC 从"一个路由变体"变成"upcycling 的默认选项"；
- **模型手术**：复制非 MLP 参数、展开 MLP、随机初始化路由器、沿用原学习率——这套流程后来被很多"把稠密模型改成 MoE"的工作复用；
- **预算视角**：论文把"质量 vs 额外训练时间"作为主坐标，而不是只报最终分数。这个视角让 upcycling 和从零训练、dense upcycling 能在同一张图上比较；
- **后续扩展**：CLIP-UP 把 upcycling 用到 CLIP 的多模态训练；MoLEx 把"层"本身做成专家；STAPLE 用静态 embedding 模块做稀疏 upcycling。它们共享同一个动机：**复用已有检查点，用较小追加预算换更大容量**。

论文在结论里把这件事放得更大：transfer learning 和 prompt tuning 让更多人能复用模型，而"增长现有模型、把子模块隔开或冻结、复制后再解耦、模型手术后平滑恢复训练"会成为模型生态的一部分。作者把这一整类过程叫 upcycling，稀疏 MoE 只是第一个实例。

如果只记一件事：**upcycling 的贡献不是"发明 MoE"，而是把"已经花掉的稠密算力"变成"可继续增长的稀疏容量"的一条低成本路径，并用消融把这条路径的边界画清楚。** 它和 Switch 的 top-1、Expert Choice 的转置路由、ST-MoE 的稳定性一起，构成了理解现代 MoE 的几块拼图。

## 08 | 三句话结论

1. **方法**：从稠密检查点出发，保持层数和形状不变，每隔一层把 MLP 展开成 E 个复制专家，加一个随机初始化的路由器，再按原 batch、学习率和权重衰减继续训练；总参数随专家数增长，每 token 计算由容量因子控制。
2. **结果**：在 +10% 到 +60% 的额外预算区间，upcycled T5 与 ViT 在 SuperGLUE / ImageNet 上超过继续训练的稠密模型；ViT-B/16 提升 1 个点只需 13% 额外训练（稠密需 58%）；从零训练的 MoE 要约 120% 的稠密预算才追平。
3. **边界**：约 50% 是相对沉没成本的追加算力，不是总算力减半；预算很大时从零训练可以追平；视觉与语言的配方不完全通用；upcycling 是把已有算力再利用的工程配方，不是免费午餐。

## 参考文献

1. Komatsuzaki, A., Puigcerver, J., Lee-Thorp, J., Riquelme, C., Mustafa, B., Ainslie, J., Tay, Y., Dehghani, M., and Houlsby, N. 2023. Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints. ICLR. arXiv:2212.05055.
2. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
3. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2021. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR. arXiv:2006.16668.
4. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–39. arXiv:2101.03961.
5. Zhou, Y., Lei, T., Liu, H., Du, N., Huang, Y., Zhao, V., Dai, A., Chen, Z., Le, Q., and Laudon, J. 2022. Mixture-of-Experts with Expert Choice Routing. NeurIPS. arXiv:2202.09368.
6. Riquelme, C., Puigcerver, J., Mustafa, B., Neumann, M., Jenatton, R., Pinto, A. S., Keysers, D., and Houlsby, N. 2021. Scaling Vision with Sparse Mixture of Experts. NeurIPS.
7. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. 2020. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21:1–67. arXiv:1910.10683.
8. Dosovitskiy, A., Beyer, L., Kolesnikov, A., Weissenborn, D., Zhai, X., Unterthiner, T., Dehghani, M., Minderer, M., Heigold, G., Gelly, S., Uszkoreit, J., and Houlsby, N. 2021. An Image is Worth 16x16 Words: Transformers for Image Recognition at Scale. ICLR. arXiv:2010.11929.
9. Rae, J. W., Borgeaud, S., Cai, T., Millican, K., Hoffmann, J., Song, F., Aslanides, J., Henderson, S., Ring, R., Young, S., et al. 2021. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. arXiv:2112.11446.
10. Chen, T., Goodfellow, I., and Shlens, J. 2015. Net2Net: Accelerating Learning via Knowledge Transfer. arXiv:1511.05641.
11. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
12. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. 2020. Language Models are Few-Shot Learners. NeurIPS. arXiv:2005.14165.
13. Chowdhery, A., Narang, S., Devlin, J., Bosma, M., Mishra, G., Roberts, A., Barham, P., Chung, H. W., Sutton, C., Gehrmann, S., et al. 2022. PaLM: Scaling Language Modeling with Pathways. arXiv:2204.02311.
14. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
15. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
16. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
17. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
18. Narang, S., Chung, H. W., Tay, Y., Fedus, L., Fevry, T., Matena, M., Malkan, K., Fiedel, N., Shazeer, N., Lan, Z., et al. 2021. Do Transformer Modifications Transfer Across Implementations and Applications? EMNLP. arXiv:2102.11972.
