# Adapter 论文精读：3% 的参数，如何逼近全量微调

> 逐节拆解 ICML 2019 论文 Parameter-Efficient Transfer Learning for NLP
>
> 适合读者：用过 LoRA/PEFT，但想弄清 Adapter 原始设计的人

在 LoRA 出现之前，Adapter 是参数高效微调最主流的答案。

2019 年，Houlsby 等人在 BERT 上问了一个很实际的问题：如果云服务要按客户顺序接几十个分类任务，难道每个任务都要复制一份 330M 的 BERT？

他们的答案很朴素：冻结整个预训练模型，在每层插入一个很小的 bottleneck 模块，每个任务只训练 3.6% 的参数。GLUE 上做到 80.0 分，全量微调是 80.4 分；9 个任务的总参数是 1.3 倍，而全量微调是 9 倍。

这篇论文奠定了“冻结基座 + 小模块”的范式，也留下了串行结构带来的推理延迟。后者直接催生了 LoRA。

这篇精读按论文结构走一遍：问题、方法、实验、分析、边界。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Parameter-Efficient Transfer Learning for NLP |
| 作者 | Neil Houlsby, Andrei Giurgiu, Stanisław Jastrzębski, Bruna Morrone, Quentin de Laroussilhe, Andrea Gesmundo, Mona Attariyan, Sylvain Gelly |
| 机构 | Google Research；Jagiellonian University |
| 发表 | ICML 2019（PMLR 97） |
| 实验 | BERT-Large（24 层，330M）、BERT-Base（12 层） |
| 任务 | GLUE、17 个文本分类任务、SQuAD v1.1 |
| 代码 | google-research/adapter-bert |

论文的一句话结论是：

**冻结预训练 BERT，在每层插入一个 bottleneck adapter，每个任务只训练 3.6% 的参数；GLUE 80.0 对全量微调 80.4，9 个任务的总参数 1.3 倍对 9 倍。**

三个关键数字：

- GLUE：80.0 对 80.4，平均差 0.4 分；
- 每任务可训练参数：3.6%，全量微调是 100%；
- 9 个评估列的总参数：1.3×，全量微调是 9.0×。

注意，3.6% 不只是 adapter 本身，还包括每任务的 LayerNorm 参数和最后的分类层。

这篇论文发表于 BERT 刚发布的 2019 年。它和后来的 LoRA 解决的是同一个问题：模型越来越大，任务越来越多，全量微调的成本不可持续。区别在于，Adapter 选择在层内加串行模块，LoRA 选择加并行低秩分支。理解这个分叉，比记住某个模块结构更重要。

## 01 | 问题：任务一个个来，为什么不能每个都复制 BERT

论文考虑的是 online setting：任务按顺序到达，像云服务客户一个个提交需求。

全量微调的做法是给每个任务复制一份完整模型。N 个任务就是 N 份 BERT，330M × N。问题不只是训练贵，而是存储、部署、运维都随任务数线性增长。

已有的两条路线，各有各的限制。

**Feature-based transfer** 冻结预训练模型，只训练下游任务头。参数少，但表达能力受限于预训练特征；任务和预训练分布差得远时，效果上不去。

**Fine-tuning** 调整全部权重。效果好，但每个任务都要一份完整模型，任务之间没法共享。

多任务学习可以共享底层，但它要求同时访问所有任务的数据。持续学习想按顺序学，又绕不开灾难性遗忘。

Adapter 想同时拿到三件事：

- 效果接近全量微调；
- 任务可以按顺序训练，不需要同时拿到所有数据；
- 每个任务只增加少量参数。

论文还强调了一个“完美记忆”的性质：任务之间不交互，共享参数冻结，所以新增一个任务的 adapter 不会改变旧任务的结果。这是它相对持续学习的优势。

当然，总模型仍然随任务数增长，只是斜率很小：9 个任务 1.3×，17 个任务 1.19×。

## 02 | 三种迁移方式：到底训练什么

用函数写，三种方式的区别很清楚。

Feature-based：

```text
χ_v(φ_w(x))
```

φ_w 是冻结的预训练模型，χ_v 是任务头，只训练 v。

Fine-tuning：

```text
φ_w'(x)
```

每个任务都把 w 调成 w'，所以每个任务一份完整参数。

Adapter：

```text
ψ_{w,v}(x)
```

w 从预训练复制并冻结，只训练 v；v 的初始值 v0 让 ψ 近似等于 φ。也就是说，adapter 一开始“什么都不做”，训练中再逐渐改变特征分布。

| 方法 | 训练什么 | 主要问题 |
|---|---|---|
| Feature-based | 任务头/embedding | 表达受限于特征 |
| Fine-tuning | 全部权重 | 每任务一份完整模型 |
| Adapter | 每层小模块 + LayerNorm + 分类头 | 串行模块，推理多算一步 |

Adapter 的关键不是“加模块”，而是“加一个初始化时近似恒等的模块”。这样基座行为不变，训练只学增量。

![三种迁移方式](images/fig02-transfer-paradigms.png)

*图 1：Feature-based 只训任务头，Fine-tuning 训全部，Adapter 只训每层小模块。*

## 03 | 方法：adapter 插在哪里

Transformer 的每一层有两个子层：attention 和 feed-forward。每个子层后面都有一个投影、一个残差连接和一个 LayerNorm。

论文在每个子层之后、残差相加之前插入一个 adapter；adapter 的输出直接进入后面的 LayerNorm。每个 Transformer 层插两个 adapter，一处在 attention 后，一处在 FFN 后。

adapter 内部是一个 bottleneck：

```text
d → m → d
```

先降维到 m，过一个非线性，再升维回 d。模块内部还有一条 skip connection；如果投影层初始化接近 0，整个模块就近似恒等。

每层新增的参数是：

```text
2md + d + m
```

其中 m 远小于 d。论文说实际使用原模型 0.5% 到 8% 的参数；在效果与已发表结果差 1% 以内的配置里，这个比例是 0.5% 到 5%。

除了 adapter，论文还为每个任务训练新的 LayerNorm 参数（每层 2d 个），以及最后的分类层。

![Adapter 模块结构](images/fig01-adapter-module.png)

*图 2：adapter 先降维再升维；插入位置在子层之后、残差相加之前。*

为什么用 bottleneck？因为 m 是一个很直接的旋钮：m 越小，参数越少，容量也越小。论文后面用实验证明，这个旋钮在很宽的范围内都不会让效果崩掉。

还要注意，adapter 不是外挂一整个新网络，而是嵌在每一层里的小模块。基座权重全部冻结，任务之间共享的是同一个基座。

## 04 | 初始化与训练：先让它“什么都不做”

adapter 能稳定训练，靠的是 near-identity 初始化。

具体做法是：投影层初始化到接近 0；因为模块内部有 skip connection，所以训练开始时 adapter 的输出约等于输入，整个模型的行为和原 BERT 一致。

论文主实验用的是零均值高斯，标准差 1e-2，截断到两个标准差。初始化标准差在 1e-2 以下时表现稳定；如果初始化太大，效果会下降，CoLA 上更明显。

LayerNorm 单独训练是不够的。BERT-Base 的所有 LayerNorm 只有 40k 参数，但只调它们会让 CoLA 掉约 3.5 个点、MNLI 掉约 4 个点。所以 adapter 和 LayerNorm 要一起用。

训练设置：

- 优化器 Adam，学习率前 10% 线性 warmup，然后线性衰减到 0；
- 4 块 Google Cloud TPU，batch size 32；
- GLUE 用 BERT-Large（24 层，330M）；17 个额外任务和 SQuAD 用 BERT-Base（12 层）。

GLUE 上的超参搜索：学习率 {3e-5, 3e-4, 3e-3}，epoch {3, 20}，adapter size {8, 64, 256}；每个配置跑 5 个随机种子，按验证集选最好。adapter size 是唯一需要为 adapter 单独调的超参。

17 个额外任务上，adapter size 扩大到 {2, 4, 8, 16, 32, 64}；学习率 {1e-5, 3e-5, 1e-4, 3e-3}；epoch 从 {20, 50, 100} 里选。SQuAD 也做了类似的 size、学习率、epoch 搜索。

## 05 | GLUE：80.0 对 80.4，总参数 1.3× 对 9×

GLUE 上报告 9 个评估列：MNLI 的 matched/mismatched 分开，WNLI 按 BERT 的惯例省略。

| 方法 | 总参数 | GLUE 平均 |
|---|---|---|
| 全量微调 | 9.0× | 80.4 |
| Adapter（8–256） | 1.3× | 80.0 |
| Adapter（64） | 1.2× | 79.6 |

全量微调每个任务训练 100% 的参数；两种 adapter 分别是 3.6% 和 2.1%。9 个任务加起来，全量微调要 9 份 BERT，adapter 只要 1.3 份。

最优 adapter size 随任务变化：MNLI 选 256，最小的 RTE 选 8。如果固定用 64，平均分从 80.0 掉到 79.6，差距不大，但不是最优。

逐任务看，adapter 并不是全面落后：

| 任务 | 全量微调 | Adapter |
|---|---|---|
| RTE | 70.1 | 71.5 |
| MRPC | 89.3 | 89.5 |
| CoLA | 60.5 | 59.5 |
| MNLI-m | 86.7 | 84.9 |

所以“平均差 0.4 分”是一个总体结论，具体任务互有胜负。

![GLUE 结果](images/fig03-glue-results.png)

*图 3：GLUE 平均分只差 0.4，但总参数从 9.0× 降到 1.3×。*

## 06 | 更多任务：17 个分类任务与 SQuAD

为了证明不是只在 GLUE 上有效，论文又测了 17 个公开文本分类任务。任务很杂：训练样本从 900 到 330k，类别数从 2 到 157，平均文本长度从 57 到 1.9k 字符。

| 方法 | 总参数 | 平均准确率 |
|---|---|---|
| 全量微调 | 17× | 73.7 |
| Variable FT | 9.9× | 74.0 |
| Adapter | 1.19× | 73.3 |

Variable FT 是“只调顶部 n 层”的基线。它平均只训练 52.9% 的网络，却比全量微调略高 0.3 分。论文的解释是：有些小数据集从更少的可训练参数中受益，全量微调反而容易过拟合。

Adapter 平均 73.3，比全量微调低 0.4 分；但 17 个任务的总参数是 1.19×，全量微调是 17×。

逐任务看，差异比平均值更大。Crowdflower airline 上 adapter 84.5，全量微调 83.6；SMS spam 上 adapter 95.1，全量微调 99.3，掉了 4.2 分。平均 73.3 会掩盖这种任务间的波动，选型时不能只看平均分。

SQuAD v1.1 上也能看到同样的趋势：

- adapter size 64（约 2% 参数）F1 90.4；
- 全量微调 F1 90.7；
- adapter size 2（0.1% 参数）F1 89.9。

也就是说，adapter 不只适用于分类，也能做抽取式问答；但论文没有测生成任务。

## 07 | 参数/性能权衡：同样预算，adapter 更稳

Adapter 的核心卖点是“用更少的参数换接近的效果”。论文把这个权衡拆得很细。

对比对象有两个：只调顶部 k 层的 fine-tuning，以及只调 LayerNorm。以 BERT-Base 的 MNLI 为例：

| 方法 | 可训练参数 | MNLI_m |
|---|---|---|
| 全量微调 | 约 110M | 84.4 |
| Adapter 64 | 约 2M | 83.7 |
| 只调顶层 | 约 9M | 77.8 |
| 只调 LayerNorm | 40k | 约 80.4 |

最值得注意的是第二行和第三行：adapter 只用 2M 参数，做到 83.7；只调顶层用了 9M 参数，只有 77.8。参数更多，效果反而更差。

原因不神秘：只调顶层把容量都压在最后几层，前面学到的特征没法调整；adapter 在每一层都有一个小改写入入口，能重新配置整个网络的特征处理。

LayerNorm 更便宜，但只调它不够：CoLA 掉 3.5 个点，MNLI 掉 4 个点。

论文的 Figure 3 和 Figure 4 还显示：adapter 在 10^5 到 10^7 参数区间内表现稳定；fine-tuning 顶部若干层在参数少的时候会明显塌陷。这就是摘要里“两个数量级更少参数”的来源。

## 08 | 消融：adapter 到底学到了什么

论文做了一个很直接的消融：训练好之后，把某些 adapter 移除，不重新训练，直接在验证集上评估。

结论有三层：

1. 移除任意单层的 adapter，影响都很小，最大掉 2 分；
2. 移除全部 adapter，模型直接退化：MNLI 37%，CoLA 69%，基本是多数类基线；
3. 低层 adapter 的影响小于高层；在 MNLI 上移除第 0 到 4 层，几乎没影响。

这说明 adapter 不是均匀地被使用。模型会自动把更多任务相关的调整放在高层；低层提取的是跨任务共享的低级特征，改动它们收益不大。

这个观察和 fine-tuning 的实践一致：很多任务上，只调顶部几层就能接近全量微调。Adapter 相当于把这个“高层优先”的偏好学了出来。

还要注意，这个消融是“移除后不重新训练”。它测的是训练好的模型对 adapter 的依赖程度，不是“没有 adapter 能不能重新训好”。所以 37%/69% 应该读成“这个模型离了 adapter 会崩”，而不是“adapter 是唯一可行的结构”。

![移除 Adapter 的影响](images/fig04-ablation.png)

*图 4：单层移除最多掉 2 分；全部移除后退化为多数类。*

## 09 | 鲁棒性与设计选择

论文还做了两组鲁棒性实验，以及一组“我们试过但没采用”的设计。

初始化尺度：标准差在 1e-2 以下都稳定；超过之后效果下降，CoLA 更敏感。这解释了为什么 near-identity 初始化是必要的。

Adapter size：在 8、64、256 三个尺寸上，八个分类任务的平均验证准确率分别是 86.2%、85.8%、85.7%。尺寸从 8 变到 256，只差 0.5 个点；固定一个尺寸跨任务使用，损失也很小。

附录 B 还测了学习率鲁棒性：adapter 在 2e-5 到 1e-3 的范围内表现稳定；fine-tuning 顶部若干层在高学习率下会明显下降。这个差异对工程选型有实际意义：adapter 的调参窗口更宽。

论文还试了这些扩展：

- 在 adapter 里加 batch/layer normalization；
- 增加每个 adapter 的层数；
- 换激活函数，比如 tanh；
- 只在 attention 层插 adapter；
- 把 adapter 并行放在主层旁边，甚至做乘法交互。

这些都没有显著超过最简单的 bottleneck。论文的结论是：结构不用复杂，简单版本效果已经够好。

| 设计选择 | 结果 |
|---|---|
| 初始化尺度 <1e-2 | 稳定 |
| 固定 adapter size | 略降但可接受 |
| 更复杂结构 | 没有显著提升 |

对工程实践来说，这一节很有价值：先调 adapter size 和初始化，不要一上来就设计复杂模块。

## 10 | 边界与影响：Adapter 解决了什么，又留下了什么

Adapter 解决的是“参数效率”和“任务增量”的问题，但它没有解决推理效率。

第一条边界是推理延迟。adapter 是串行插在子层后面的，前向必须多算一次。这篇论文没有系统测量延迟；后来 LoRA 论文补上了这一刀：在 batch=1、seq=128 的在线场景，Houlsby adapter 的延迟增加 20.7% 到 30.3%。这是 adapter 最大的实际代价。

第二条边界是不能合并。adapter 的参数不在原权重里，部署时要么带着额外分支算，要么在任务切换时换模块。多任务服务需要路由，不能像 LoRA 那样把增量合并回 W0。

第三条是容量差距。GLUE 平均低 0.4 分，17 个任务低 0.4 分，SQuAD 低 0.3 分。adapter size 是一个需要调的超参；太小会欠拟合，太大又失去参数优势。

第四条是结构绑定。两个 adapter 插在什么位置、要不要加 LayerNorm、分类头怎么接，都和模型结构有关。论文只测了 BERT 时代的分类和抽取式问答，没有测生成，也没有测今天的大语言模型。

第五条是总参数仍然随任务数增长。9 个任务 1.3×，17 个任务 1.19×；“紧凑”不等于“常数”。

但它的影响很大。它把“每个任务复制一份模型”变成了“共享基座 + 每任务一个小模块”，这是后来所有 PEFT 方法的共同框架。LoRA 论文里直接把 Houlsby adapter 和 Lin et al. 的 adapter 作为对照组；LoRA 的关键改进，就是用并行低秩分支替代串行 adapter，从而可以合并、没有额外推理延迟。

后来的 AdapterDrop、AdapterFusion、Compacter、Pfeiffer adapter，也都是在它的基础上做效率和组合的改进。

论文第 4 节的相关工作也值得一看。它把 adapter 和三条线区分开：ELMo 只从内层读特征，adapter 往内层写；视觉 adapter 用 1×1 卷积，模型增大 11%，bottleneck adapter 更小；PALs 是 concurrent work，结构不同且做多任务训练。这个定位说明 adapter 不是孤立的技巧，而是“模块化迁移”这条线的一环。

和 LoRA 放在一起看，差异更清楚：

| 维度 | Adapter | LoRA |
|---|---|---|
| 结构 | 串行插入子层后 | 并行低秩分支 |
| 推理 | 多算一步 | 可合并，零额外延迟 |
| 每层参数 | 2md + d + m | r(d+k) |
| 任务切换 | 换模块/路由 | 换 BA，或合并 |

Adapter 仍然适合这些场景：多任务服务需要模块化路由；任务之间需要组合，比如 AdapterFusion；延迟不敏感，或者可以批处理；研究模块化和持续学习。反过来说，如果目标是单任务在线推理、要求零额外延迟，LoRA 及其变体通常更合适。

今天再看这篇论文，要注意三个口径：

- 3.6% 是 BERT-Large 在 GLUE 上的数字，不是所有模型和任务的通用值；
- 0.4 分是平均差距，逐任务互有胜负；
- “两个数量级”是相对 fine-tuning 顶部若干层说的，不是相对所有基线。

## 11 | 结论：Adapter 是 PEFT 的起点

如果只记三句话：

1. **训练对象变了**：不是每个任务复制一份模型，而是冻结基座，只训练每层的小模块、LayerNorm 和分类头。
2. **参数效率成立**：GLUE 只差 0.4 分，每任务 3.6% 参数，9 个任务总参数 1.3× 对 9×。
3. **代价在推理**：串行 adapter 多算一步、不能合并；这是 LoRA 后来用并行低秩分支解决的核心问题。

用一句话收束：

**Adapter 证明了“冻结基座 + 小增量”可以逼近全量微调；它没有解决“增量能不能合并”。前者让它成为 PEFT 的起点，后者让 LoRA 成为更常用的终点。**

这也是今天读 adapter 论文最值得保留的判断：先看任务是不是需要模块化和增量训练，再看能不能接受串行延迟；如果两者都成立，adapter 仍然是一个很干净的设计。

## 参考文献

1. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
2. Rebuffi, S.-A., et al. Learning Multiple Visual Domains with Residual Adapters. NeurIPS 2017. arXiv:1705.08045.
3. Rebuffi, S.-A., et al. Efficient Parametrization of Multi-Domain Deep Neural Networks. CVPR 2018.
4. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
5. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
6. Howard, J., & Ruder, S. Universal Language Model Fine-tuning for Text Classification. ACL 2018. arXiv:1801.06146.
7. Peters, M. E., et al. Deep Contextualized Word Representations. NAACL 2018. arXiv:1802.05365.
8. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
9. Rajpurkar, P., et al. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
10. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
11. Lin, Z., et al. Exploring Versatile Generative Language Model via Parameter-Efficient Transfer Learning. Findings of EMNLP 2020.
12. Rückle, A., et al. AdapterDrop: On the Efficiency of Adapters in Transformers. EMNLP 2021. arXiv:2010.11918.
13. Pfeiffer, J., et al. AdapterFusion: Non-Destructive Task Composition for Transfer Learning. EACL 2021. arXiv:2005.00247.
14. Mahabadi, R. K., et al. COMPACTER: Efficient Low-Rank Hypercomplex Adapter Layers. NeurIPS 2021. arXiv:2106.04647.
