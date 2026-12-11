# 稀疏门控 MoE 论文精读：1370 亿参数，每个 token 只算 4 个专家

> 逐节拆解 Shazeer 等 2017 年论文 Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer（ICLR 2017，arXiv:1701.06538）
>
> 适合读者：知道 MoE 有“专家”和“门控”，但想知道“稀疏”到底怎么落地、千亿参数为什么还能训得动的人

2017 年 1 月，Google Brain 的 Noam Shazeer 等七人把一篇 19 页的论文投到 ICLR。标题很直白：Outrageously Large Neural Networks，离谱大的神经网络。它要回答的问题也很直白：如果模型容量受参数数量限制，而计算又受 GPU 限制，能不能让参数量涨三个数量级，而每个样本的计算量几乎不变？

答案是稀疏门控的混合专家层（Sparsely-Gated Mixture-of-Experts Layer，MoE）。做法不复杂：放 n 个专家网络，再放一个门控网络；门控给每个专家打分，只保留分数最高的 k 个，其余置零；输出是这 k 个专家的加权和。因为没被选中的专家不用算，所以参数量可以堆得很大，而每个 token 的计算量只由 k 决定。

论文给出的成绩单很醒目：1B Word 基准上，4096 个专家、43 亿参数，比同算力基线低 24% 困惑度；100B Word 语料上，65536 个专家、688 亿参数，比同算力基线低 39%；WMT'14 En→Fr 上，87 亿参数的 MoE 模型拿到 40.56 BLEU，比 GNMT 高 1.34；训练只用了 85M ops/timestep，约为 GNMT 的 40%。

但这篇论文真正值得读的地方，不是这些数字，而是它把“条件计算”从一句口号变成了一套能在大集群上跑起来的工程：膨胀的 batch、专家并行、网络带宽、负载塌缩，每一个问题都有对应的解法。这篇精读按“结构 → 门控 → 工程 → 均衡 → 实验 → 边界 → 影响”展开，尽量把每个数字的口径也写清楚。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer |
| 作者 | Noam Shazeer、Azalia Mirhoseini、Krzysztof Maziarz、Andy Davis、Quoc Le、Geoffrey Hinton、Jeff Dean |
| 机构 | Google Brain；Jagiellonian University |
| 发表 | ICLR 2017；arXiv:1701.06538 |
| 问题 | 模型容量受参数限制，全模型激活时训练成本随参数和数据近似二次增长 |
| 方法 | n 个前馈专家 + 稀疏门控；每个 token 只算 top-k 个专家 |
| 实验 | 1B Word、100B Word、WMT'14 单语翻译、12 语言对多语翻译 |
| 关键词 | 条件计算、稀疏门控、混合专家、专家并行、负载均衡 |

把论文压成一句话：

**把 MoE 做成一个通用层：n 个专家 + 一个 top-k 门控，每个 token 只算少数专家，于是参数量可以涨到千亿级，而每个 token 的计算量基本不变。**

三个关键数字：

- 137B / 4：最大 MoE 层的总参数约 1370 亿，每个 token 只激活 4 个专家；
- 39%：100B 词上，65536 专家（688 亿参数）比同算力基线低 39% 困惑度；
- 6%：1B 词上，低预算 MoE 只用已发表最佳模型约 6% 的 ops/timestep。

先提醒三个口径：

- 论文说的“1000× 容量”是总参数口径的数量级说法；按 137.7B 对 151M 算约 912×，不是精确的 1000×；
- 稀疏的是“每个 token 激活的专家数”，不是总参数量；显存和专家间通信仍然随专家数增长；
- ops/timestep 只数前向乘加，TFLOPS/GPU 的统计包含反向和 softmax 训练，两者不是同一本账。

## 01 | 问题：容量与算力的二次方账

深度学习过去十年的主线之一，是“更大的模型 + 更多的数据”。在文本、图像、语音上，参数量增加通常带来更好的预测精度。但对全模型激活的网络，参数和数据一起涨，训练成本近似按二次方增长：模型大一倍，每个样本的计算大一倍；数据大一倍，样本数又大一倍。算力和分布式系统的进步，追不上这个需求。

条件计算（conditional computation）提出另一条路：让网络的大部分按样本决定激活或不激活。这样，模型可以有非常大的参数量，但每个样本只走一小部分计算。门控可以是二值的，也可以是稀疏连续的；可以用强化学习训练，也可以用反向传播训练。

想法不新，但此前没有工作真正兑现“容量大涨、计算不大涨”。论文把原因归成五条：

1. GPU 擅长算术，不擅长分支。大部分条件计算方案按整块开关网络，分支开销吃掉收益。
2. 大 batch 对性能很关键，它摊薄参数加载和更新的开销；条件计算会把每个条件块的 batch 变小。
3. 网络带宽可能是瓶颈。GPU 集群的算力可能是设备间带宽的几千倍；算法的计算/通信比必须超过这个比值。
4. 稀疏和负载可能需要额外的损失项。Bengio 等（2015）用了三个这样的损失项，它们会影响质量和负载均衡。
5. 容量只在超大数据集上才最关键。此前的条件计算文献多在 60 万张以下的图像数据集上做实验，标签信号不足以训练百万级甚至十亿级参数。

论文声称第一次同时处理了这五条。这里先把四本账分开，后面会反复用到：

- **容量**：总参数，决定模型能存多少知识；
- **计算**：每个 token 的浮点运算，决定训练和推理的算力；
- **显存**：参数、优化器状态、激活，决定一张卡能放多少；
- **通信**：专家输入输出跨设备传输，决定集群效率。

MoE 省的是第二本账，不是第一、第三、第四本。把“稀疏”理解成“参数少”或“显存省”都是误读。

五条挑战里，前两条是算力利用问题，第三条是分布式问题，第四条是优化问题，第五条是数据问题。它们互相牵制：想做稀疏计算，就会切小 batch；想用大专家提高计算/通信比，就会增加参数和显存；想加负载损失，就会引入新的超参。这篇论文的贡献，很大程度上是把五个约束同时摆到桌面上，给出一个能跑的折中，而不是发明了“专家”这个概念本身。

论文还提到一个很能说明带宽问题的类比：embedding 层其实就是一种条件计算，但 embedding 通常要跨网络传输，所以 (example, parameter) 交互数受网络带宽限制，而不是受算力限制。MoE 如果不把专家固定、不把计算/通信比做大，会掉进同一个坑。

前作里，Jacobs 等（1991）和 Jordan & Jacobs（1994）把 MoE 当作整个模型；Eigen 等（2013）把多个带门控的 MoE 叠进深层网络，并在结论里提到稀疏化的潜力。这篇论文沿着 Eigen 的路线，把 MoE 变成通用组件，并且第一次把稀疏门控真正跑在大规模任务上。

## 02 | 结构：专家 + 稀疏门控

MoE 层由 n 个专家网络 E_1, …, E_n 和一个门控网络 G 组成。G 的输出是一个稀疏的 n 维向量。对输入 x，MoE 的输出是：

```text
y = Σ_i G(x)_i · E_i(x)          (1)
```

只要 G(x)_i = 0，就不需要计算 E_i(x)。论文的实验里专家数可以到几千甚至十几万，但每个样本只算少数几个。这就是“稀疏门控”的全部结构。

本文的专家是结构相同、参数独立的前馈网络：一个 ReLU 隐层，隐层 1024 维，输出 512 维，约 100 万参数。语言模型里，MoE 夹在两层 LSTM 之间；嵌入层、LSTM、MoE 的输入输出维度都是 512。MoE 在每个时间步调用一次，不同位置可以选择不同的专家组合。

以 1B Word 的模型为例，整个网络是 5 层：词嵌入、LSTM、MoE、LSTM、softmax。每个专家是 512→1024→512 的前馈网络；MoE 层有 4/32/256 个 flat 专家，或 256/1024/4096 个层级专家；每个输入激活 4 个专家。MoE 的输出先过 sigmoid，再过 dropout，最后和上一层输出做残差相加。这个残差连接是关键：没有它，MoE 层的梯度很难穿过稀疏门控传回前面的 LSTM。

如果专家数很大，可以用两级层级 MoE（hierarchical MoE）降低分支因子：第一级门控选“组”，每个组本身是一个带自己门控的二级 MoE。设 a 个组、每组 b 个专家，输出是：

```text
y_H = Σ_i Σ_j G_primary(x)_i
      · G_i(x)_j · E_{i,j}(x)    (12)
```

本文的层级 MoE 第一级分支因子取 16，对应集群里的 16 张 GPU；每一级取 k=2，所以每个样本最终还是算 4 个专家。论文说没有发现需要更深层级的场景。

![MoE 层的结构](images/fig01-architecture.png)

*图 1：MoE 夹在两层 LSTM 之间，每个时间步调用一次；门控输出稀疏向量，只有 top-k 专家参与计算，输出按门控权重相加。*

这个结构和此前的条件计算有两条直接的亲缘关系：专家是简单权重矩阵时，它像 Cho & Bengio（2014）的参数化权重矩阵；专家带一个隐层时，它像 Bengio 等（2015）的 block-wise dropout，只不过被 dropout 的块夹在两层全激活层之间。

## 03 | 门控：从 Softmax 到 Noisy Top-K

最简单的门控是软门控：把输入乘一个可训练矩阵 W_g，再过 softmax。

```text
Gσ(x) = Softmax(x · W_g)         (2)
```

这个门控是稠密的：所有 n 个专家都拿到非零权重，所有专家都要算。要省计算，就得让门控稀疏。

论文的做法是加两样东西：噪声和 top-k。先给每个门控 logit 加一个可调的高斯噪声，再只保留最大的 k 个，其余置为负无穷，最后做 softmax。

```text
G(x) = Softmax(KeepTopK(H(x),k))  (3)

H(x)_i = (x·W_g)_i + Noise_i
Noise_i = Normal()·Softplus(
          (x·W_noise)_i)          (4)

KeepTopK(v,k)_i = v_i  若前 k 大
                = -∞   其他       (5)
```

三个组件各有各的作用：

- **top-k**：制造稀疏，省掉未被选中专家的计算；k 是固定的，所以每个 token 恰好算 k 个专家。
- **噪声**：帮助负载均衡。它不是随手加的正则，而是 Appendix A 里负载估计器 P(x,i) 的前提；没有噪声，就无法平滑地估计“这个专家收到多少样本”。
- **Softplus**：把 W_noise 的输出变成非负的噪声标准差，让每个门控分量的噪声强度也能学。

可微性是一个容易被忽略的点。k>1 时，top-k 里的门控值对 W_g 有非零导数，梯度可以反传回门控；未被选中的专家没有门控梯度。论文承认，KeepTopK 在输出上制造了“理论上很吓人”的不连续，但实践中没有观察到问题。它和 Bengio 等（2015）的布尔门控 + REINFORCE 不同：这里是软松弛加直接反传，训练更简单。

还有一个设计后果：因为 k 固定，论文不需要“每个样本稀疏度”的损失项。Bengio 等（2015）的三个损失里，有一个就是控制 per-example sparsity；本文把它换成了固定的 k。

![两种门控](images/fig02-gating.png)

*图 2：左：Softmax 门控是稠密的，8 个专家都有非零权重；右：Noisy Top-K 先加噪声、保留 top-k、再 softmax，只有 2 个专家非零。*

## 04 | 工程挑战一：shrinking batch

MoE 的第一个工程问题是 batch 被切碎。门控为每个样本选 k 个专家；对一个大小为 b 的 batch，每个专家平均只收到约 kb/n 个样本。n 越大，专家看到的 batch 越小，GPU 越难打满。论文把这个现象叫 shrinking batch problem。

解决思路不是“把 batch 调大”这么简单，因为 batch 受激活显存限制。论文的做法是把数据并行和模型并行混起来：

- 标准层和门控按常规数据并行复制到每张卡；
- 每个专家只保留一份，固定放在某张卡上，形成模型并行；
- 不同数据并行的 batch 同步推进，进入 MoE 时合并成一个大 batch；
- 每个专家从所有卡收到相关样本，batch 约为 kbd/n，d 是设备数。

也就是说，同一组设备既当数据并行的副本，又当模型并行的分片。专家 batch 因此放大 d 倍。更关键的是 scaling 的方式：专家数可以随设备数同比增加，每卡的 batch、显存、带宽、step time 都保持不变。论文的目标是“在万亿词上训练万亿参数”，当时没做到，但作者认为加硬件就可以。

把账写出来更清楚：如果专家数 n 和设备数 d 同比例增长，每个专家的 batch ≈ k·b·d/n 保持不变；总 batch d·b 变大；每卡的显存、带宽、step time 不变。这就是“加机器就能加专家”的工程含义，也是这篇论文和“单纯把模型做大”最不一样的地方。

还有两个配套技巧：

- **利用卷积性**：语言模型里同一个 MoE 作用于上一层的每个时间步。等上一层全部算完，把所有时间步合成一个大 batch 再送进 MoE，batch 再乘上 unroll 的步数。
- **循环 MoE 的 batch**：如果把 MoE 放进 RNN 内部，第 t 步的输入依赖第 t−1 步的输出，就不能跨时间步合并。Gruslys 等（2016）的 activation recomputation 可以用重算换显存，从而把 batch 放大。

![shrinking batch](images/fig03-shrinking-batch.png)

*图 3：朴素实现里每个专家只看到 kb/n 个样本；数据并行 + 模型并行把各卡 batch 合并，专家看到 kb·d/n 个样本，放大 d 倍。*

这里要分清训练和推理。论文解决的是训练时的大 batch 问题；推理时 batch 往往很小，专家并行的通信开销会更突出。后来的 MoE 推理系统（专家并行、all-to-all 优化、capacity factor）就是在这条线上继续做。

## 05 | 工程挑战二：网络带宽与专家大小

第二个工程问题是网络带宽。专家固定在某张卡上，门控参数很少，所以大部分通信是专家的输入和输出。要让分布式计算划算，专家的“计算/IO”比必须超过设备的“算力/带宽”比；对 GPU 来说，这个比值可能高达几千比一。

论文的解法很直接：把专家的隐层做大。专家是一个输入层 → 隐层 → 输出层的网络，权重矩阵大小是 input×hidden 和 hidden×output；计算/IO 比大致等于隐层大小。所以隐层越大，计算越“值钱”，通信越不亏。本文的设置是：1B Word 的专家隐层 1024，机器翻译 2048，100B Word 最大模型 8192。

这不是免费的午餐：专家越大，单个专家的参数越多，总参数和显存也越大。MoE 的工程本质上是在“计算/通信比”和“参数/显存”之间找一个平衡点。

## 06 | 负载均衡：importance loss 与 load loss

MoE 最棘手的行为问题，是门控会塌缩。论文观察到：门控倾向于一直给同样的几个专家很大的权重；被选中的专家训练得更快，于是又被选得更多。这是一个自我强化的循环。Eigen 等（2013）也描述了同样的现象，并在训练初期用硬约束避免；Bengio 等（2015）对每个门控的 batch 平均值加软约束。

本文用两个软约束，都是“变异系数的平方”乘一个手调权重。

第一个是重要性损失。对一个 batch X，专家 i 的重要性是它在这个 batch 上所有门控值之和：

```text
Importance(X)_i = Σ_x G(x)_i      (6)

L_importance = w_importance
               · CV(Importance)^2  (7)
```

CV 是标准差除以均值。这个损失让所有专家的门控权重总和接近。

但重要性相等，不代表收到的样本数相等：一个专家可能收到少量大权重的样本，另一个收到大量小权重的样本。后者会影响分布式硬件的显存和性能。所以还有第二个负载损失。

样本数是离散的，不能直接反传；论文用噪声构造了一个平滑估计器 P(x,i)：在重新采样第 i 个分量的噪声、保持其他分量噪声不变时，G(x)_i 非零的概率。它等于“H(x)_i 大于第 k 大的其他分量”的概率，化简后是一个正态 CDF：

```text
P(x,i) = Φ( ((x·W_g)_i
          - kth_excl(H,k,i))
          / Softplus(
            (x·W_noise)_i) )      (9)

Load(X)_i = Σ_x P(x,i)            (10)

L_load = w_load·CV(Load(X))^2     (11)
```

这里能看出噪声的第二个作用：没有噪声，P(x,i) 就是一个 0/1 的硬判断，无法反传；有了噪声，才有了连续的概率和梯度。

初始化也有讲究。为了避免一开始就显存溢出，网络要在“负载大致相等”的状态下起步；论文把 W_g 和 W_noise 都初始化为 0，得到“没有信号、只有噪声”的均匀门控，再让软约束慢慢起作用。

![负载均衡](images/fig04-load-balance.png)

*图 4：没有均衡损失时，一个专家可能承担 17.8 倍的平均负载，且会自我强化；加入 importance 与 load 两个 CV² 损失后，最大/平均负载降到 1.1 左右。*

Appendix A 的 Table 6 给了消融（MoE-256，10 epoch）：

| 权重组合 | 困惑度 | CV（importance）/ 最大平均负载 |
|---|---|---|
| 0 / 0 | 39.8 | 3.04 / 17.80 |
| 0.2 / 0 | 35.6 | 0.06 / 1.47 |
| 0 / 0.2 | 35.7 | 0.22 / 1.15 |
| 0.1 / 0.1 | 35.6 | 0.06 / 1.14 |
| 0.01 / 0.01 | 35.7 | 0.48 / 1.37 |
| 1 / 1 | 35.7 | 0.03 / 1.07 |

两个结论：只要加任意一个损失，困惑度就从 39.8 降到 35.6–35.7，说明负载塌缩不只影响效率，也影响质量；w_load 越大，最大负载越低。本文语言模型取 0.1 / 0.1，机器翻译取 0.01 / 0.01。

要强调的是，这两个都是软约束，不保证均衡。后来的 capacity factor、aux-loss-free 负载均衡、专家并行，都是在这个缺口上继续补。

## 07 | 实验一：1B Word，容量与算力两条曲线

1B Word 基准由 Chelba 等（2013）提出：约 8.29 亿词，词表 793,471。此前最佳结果是 Jozefowicz 等（2016）的 LSTM 系列，参数从 200 万到 1.51 亿，质量随参数增加，计算也随参数增加。

本文的模型是两层 LSTM 夹一个 MoE。为了做“同算力、不同容量”的对照，所有模型控制在约 800 万 ops/timestep（前向、每样本每时间步的乘加，不含 softmax）。flat MoE 用 4、32、256 个专家；层级 MoE 用 256、1024、4096 个专家；每个专家约 100 万参数；所有 MoE 层每输入激活 4 个专家。

对照组不只是 MoE-4。论文还训练了 MoE-1-Wide（一个 4096 隐单元的专家）、MoE-1-Deep（四个 1024 隐层的专家）、4xLSTM-512（把 MoE 换成两层 512 单元 LSTM）和 LSTM-2048-512（Jozefowicz 的已发表模型）。它们的困惑度在 44.7–46.1 之间，说明“同算力下把 MoE 换成别的结构”并不会自动变好；MoE-4 的 45.0 也说明，不稀疏的 MoE 只是普通的多专家集成。真正的收益来自“专家很多 + 每个 token 只算少数”。

![1B Word：容量与算力](images/fig05-1b-results.png)

*图 5：左：固定约 8M ops/timestep，测试困惑度随容量下降；4096 专家比 4 专家低 24%。右：固定高容量（4B 参数），困惑度随算力下降；MoE 曲线在更低算力下低于已发表 LSTM 曲线。*

左图的读法：

- MoE-4（4 个专家全激活，等于不稀疏）困惑度 45.0，和同算力基线差不多；
- MoE-32 降到 39.7，MoE-256 降到 35.7；
- 层级 MoE-256-h 是 36.0，MoE-1024-h 是 34.6，MoE-4096-h 是 34.1；
- 最大模型比 MoE-4 低 24.2%（34.1 / 45.0 ≈ 0.758）。

右图换了一个维度：固定 40 亿参数的高容量，改变算力预算。低、中、高三个预算分别是 8.9M、33.8M、142.7M ops/timestep，困惑度 34.1、31.3、28.0。已发表最佳的 100-epoch 结果是 30.6，高预算 MoE 的 28.0 比它低 8.5%。

Table 1 把两条线放在一起：

| 模型 | 困惑度（10 epoch） | 参数 / 算力（ops/timestep） |
|---|---|---|
| 已发表最佳 | 34.7 | 151M / 151M |
| 低预算 MoE | 34.1 | 4.3B / 8.9M |
| 中预算 MoE | 31.3 | 4.3B / 33.8M |
| 高预算 MoE | 28.0 | 4.4B / 142.7M |

训练配方也值得记一笔：10 个 epoch，约 27,000 步；每个 batch 约 30 万词；Adam，前 1,000 步线性 warmup，之后按步数平方根倒数衰减；softmax 用重要性采样训练；dropout 按 0.1 的粒度做超参搜索；w_importance = w_load = 0.1。这些细节说明，MoE 不是“换个层就能训”，它依赖一整套和 baseline 对齐的训练配方；很多复现失败，问题不在门控公式，而在这些看起来琐碎的地方。

“6% 算力”的口径来自第一行和第三行：8.9M / 151M ≈ 5.9%。论文的原话是：即使最快的模型，在控制训练 epoch 数的情况下也超过了已发表最佳，而只需 6% 的计算。

这里要非常小心：

- 低预算 MoE 的 34.1 只比已发表 10-epoch 的 34.7 好 0.6；真正明显超过 100-epoch 30.6 的是中、高预算模型；
- “6%”是 ops/timestep 口径，不是 wall-clock；低预算模型训练 15 小时 / 16 张 K40，已发表模型 59 小时 / 32 张 K40，硬件和并行度都不同；
- 低预算模型的 TFLOPS/GPU 是 0.74，低于无 MoE 基线的 1.07–1.29；4 专家模型只有 0.52，因为专家计算只落在 16 张卡里的 4 张上。

所以更准确的说法是：MoE 用“更低的每 token 计算”换到了“更高的容量”，并且在控制 epoch 时质量更好；它不是在所有口径下都更便宜。

另一个值得记住的比例：MoE-4096-h 的参数是 43 亿，MoE-4 是 840 万，参数涨了约 512 倍，而 ops/timestep 只从 8.4M 涨到 8.9M，约 1.06 倍。这就是“容量与计算解耦”的具体含义。

## 08 | 实验二：100B Word，65536 个专家

1B Word 上，MoE 参数超过 10 亿后收益开始递减。论文的假设是：训练集更大时，更高容量才会继续有用。于是他们构造了一个约 1000 亿词的 Google News 语料，用同样的 8M ops/timestep 预算，把专家数从 32 一路加到 131072。

![100B Word：专家数与困惑度](images/fig06-100b.png)

*图 6：100B 词上，困惑度随专家数下降，65536 专家（688 亿参数）达到最低点，比同算力基线低 39%；131072 专家反而变差，可能是太稀疏。*

Table 8 的关键行：

| 模型 | 困惑度（100B 词，1 epoch） | 总参数 / TFLOPS |
|---|---|---|
| 4xLSTM-512（基线） | 47.0 | 0.1B / 1.23 |
| MoE-32 | 40.4 | 37.8M / 0.83 |
| MoE-256-h | 35.3 | 0.27B / 1.11 |
| MoE-1024-h | 32.7 | 1.08B / 1.14 |
| MoE-4096-h | 30.9 | 4.30B / 1.07 |
| MoE-16384-h | 29.7 | 17.2B / 0.96 |
| MoE-65536-h | 28.9 | 68.8B / 0.72 |
| MoE-131072-h | 29.2 | 137.7B / 0.30 |

训练设置：batch 约 250 万词；32 张 K40（最后两个模型用 64/128 张）；在 1000 亿词上只过一遍。Kneser-Ney 5-gram 的 45.3 是在 1300 亿词上训练的（论文脚注说 n-gram 分别用了 130 亿和 1300 亿词），比神经模型多见了一些数据，算给了 n-gram 一点优势。

三个观察：

1. **甜点在 65536。** 困惑度从基线的 47.0 降到 28.9，降幅 38.5%，论文写作 39%。此时层稀疏度是 4 / 65536 ≈ 0.0061%，也就是 99.994% 的专家不参与当前 token 的计算。
2. **再往上会变差。** 131072 专家（1377 亿参数）困惑度回升到 29.2。论文猜测是“太稀疏”：每个专家分到的训练信号太少。
3. **效率还在可接受范围。** 65536 专家仍有 0.72 TFLOPS/GPU；131072 掉到 0.30，论文解释是“为了和其他模型可比，没有按 GPU 数同比放大 batch”，不是结构本身的问题。

这两张表合起来，给出一条比“越大越好”更细的规律：容量收益依赖数据量。1B 词在约 10 亿参数后收益递减，100B 词能喂到约 688 亿参数；再大就需要更多数据，或者更好的正则。这个观察在几年后的 Chinchilla 里被系统化成“每参数 20 token”，但 2017 年这篇已经用实验摸到了边。

为了把 1377 亿参数塞进集群，论文还做了几项显存优化：

- 不保存专家隐层的激活，反向传播时重算；
- Adam 不保存一阶矩（β1 = 0），二阶矩用行/列均值的因子化近似，避免每个参数存完整矩阵；
- 最终做到单卡最多 10 亿参数。

这些细节不是论文的主线，但它们是“能训起来”的一部分。读 MoE 论文时，算法和系统从来不是分开的。

## 09 | 实验三：机器翻译

单语翻译的模型基于 GNMT（Wu et al., 2016）。为了降低计算，论文把编码器 LSTM 从 9 层减到 3 层，解码器从 8 层减到 2 层；在编码器第 2–3 层之间、解码器第 1–2 层之间各插一个 MoE。每个 MoE 最多 2048 个专家，每个专家约 200 万参数，总共给模型加了约 80 亿参数。每个 token 仍然只算 4 个专家，ops/timestep 是 85M，约为 GNMT 214M 的 40%。

模型细节：所有层 512 维；LSTM 2048 隐单元、512 输出投影；LSTM 和 MoE 周围都有残差连接；输入输出用 32K 共享 wordpieces；beam search 与 GNMT 相同；dropout 0.4；Adam 前 2,000 步 warmup，再 8,000 步常数，之后按平方根倒数衰减；每个 GPU 的 batch 约 16,000 词。为了速度，注意力函数也改成了可并行的形式（Appendix G），论文说质量差别很小。

| 方向 | 模型 | BLEU |
|---|---|---|
| En→Fr | MoE（3 天） | 40.35 |
| En→Fr | MoE（6 天） | 40.56 |
| En→Fr | GNMT | 39.22 |
| En→Fr | GNMT+RL | 39.92 |
| En→De | MoE（1 天） | 26.03 |
| En→De | GNMT | 24.91 |
| En→De | GNMT+RL | 24.66 |
| En→Fr（生产） | MoE（1 天） | 36.57 |
| En→Fr（生产） | GNMT（6 天） | 35.56 |

读这张表要注意三件事：

- **+1.34 是相对 GNMT 的。** 40.56 − 39.22 = 1.34；相对 GNMT+RL 的 39.92，只高 0.64。论文强调“没有用 RL 精调”，所以拿 GNMT 做主要基线。
- **En→De 的 +1.12 同理。** 26.03 − 24.91 = 1.12；相对 GNMT+RL 的 24.66，高 1.37。
- **生产数据上是 +1.01，训练时间 1/6。** 36.57 − 35.56 = 1.01；MoE 训练 1 天 / 64 张 K40，GNMT 训练 6 天 / 96 张 K80。硬件不同，不能直接换算成加速比。

还有一个结构性差异：MoE 模型把 GNMT 的编码器/解码器层数从 9/8 减到 3/2，再用 MoE 把容量补回来。所以这不是“同一个 GNMT 加一个 MoE”，而是“更浅的 LSTM + 更宽的 MoE”。比较的公平性在于总算力和总参数都列在表里，但读者要知道两边改的不止一处。

多语翻译更夸张。Johnson 等（2016）用一个大 GNMT 模型同时训 12 个语言对，效果略差于 12 个单独模型，因为单模型只有 1/12 的容量和 1/12 的聚合训练量。本文用 MoE 重复这个实验：一个 87 亿参数的模型，训练同样的约 30 亿句对，dev 困惑度 3.35，比多语 GNMT 的 4.14 低 19%。

| 语言对 | GNMT-Multi | MoE-Multi（Δ） |
|---|---|---|
| Fr→En | 34.40 | 37.46（+3.06） |
| De→En | 31.17 | 34.80（+3.63） |
| Ja→En | 21.62 | 25.91（+4.29） |
| Ko→En | 22.87 | 28.71（+5.84） |
| Pt→En | 42.53 | 46.13（+3.60） |
| Es→En | 36.04 | 39.39（+3.35） |
| En→Fr | 34.00 | 36.59（+2.59） |
| En→De | 23.15 | 24.53（+1.38） |
| En→Ja | 21.10 | 22.78（+1.68） |
| En→Ko | 18.41 | 16.62（−1.79） |
| En→Pt | 37.35 | 37.90（+0.55） |
| En→Es | 34.25 | 36.21（+1.96） |

MoE 在多语 GNMT 的基础上赢了 11/12 个语言对，甚至赢了 8/12 个单语 GNMT。唯一的例外是 En→Ko，低了 1.79。论文的解释是严重过训练：稀有语言对的真实样本少，在训练语料里被高度过采样。

这里还有一个工程细节值得记：因为当时基础设施的一个限制，某些翻译实验要求每个专家收到完全相同的 batch size。于是论文用了 Appendix F 的“严格均衡门控”：训练时用 batchwise mask（每个专家在 batch 内保留 top m 个，m = k|X|/n），推理时用可学习的阈值 T 来近似这个 mask，并加一个 L_batchwise 损失让两者一致。这是典型的“训练和推理不一致”问题，后来在 MoE 系统里反复出现。

## 10 | 专家真的 specialization 吗？

论文最有趣的一张表，是 Appendix E 的 Table 9。作者从 WMT'14 En→Fr 编码器的 2048 个专家里挑了几个，按 G(x)_i 从大到小排序训练 batch 里的输入，展示每个专家“最喜欢”的上下文。

![专家专业化](images/fig07-specialization.png)

*图 7：Table 9 的三个专家示例。381 对应“创新/研究”，752 对应“领导/核心/立法”，2004 对应“快速/剧烈变化”；这是按门控值排序的定性证据。*

三个专家的上下文：

- **Expert 381**：with researchers、to innovation、the generation of、technology innovations、support innovation throughout。语义集中在“创新、研究、技术”。
- **Expert 752**：plays a core、plays a critical、provides a legislative、assume a leadership、played a vital。语义集中在“领导、核心、立法、关键”。
- **Expert 2004**：rapidly growing、to swiftly、to drastically、the fastest、quick access。语义集中在“快速、剧烈变化”。

论文还给了一个很具体的例子：当不定冠词“a”在动词短语里引出直接宾语、且这个短语表示重要性或领导力时，某个专家会被使用。这说明路由学到的不是位置或词频的随机哈希，而是语法和语义特征。

但要克制一点：这张表是定性证据。它展示的是“top 上下文长什么样”，没有给出专家使用率、路由熵、跨层一致性、专家之间的重叠度等统计。它足以说明“专家会专业化”，不足以说明“专业化有多充分、是否稳定”。后来的 MoE 论文（尤其是 DeepSeekMoE）才把专业化拆成可量化的探针。

## 11 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **“1000×”是数量级说法。** 137.7B / 151M ≈ 912×，不是精确的 1000×；而且这是总参数，不是每 token 计算。容量涨了约三个数量级，ops/timestep 只从 8.4M 涨到 9.7M，约 1.15 倍。
2. **稀疏不省存储和通信。** 每个专家都要存，专家输入输出要跨设备传；专家数越多，显存和 all-to-all 通信越重。论文用大隐层提高计算/通信比，但没有解决通信本身。
3. **“6%”是 ops/timestep 口径。** 只数前向乘加，不含反向、softmax 训练和通信；而且是与 151M ops 的已发表模型比，不是与所有基线比。
4. **top-k 门控不可微。** 未被选中的专家没有门控梯度；KeepTopK 有不连续；论文靠噪声、负载损失和 k>1 的可微性绕过去，但没有理论保证。
5. **负载均衡是软约束。** CV² 损失降低不均衡，但不保证每个专家都被充分训练；w_importance / w_load 要手调，论文用了 0.1（LM）和 0.01（MT）。
6. **训练稳定性依赖工程细节。** W_g / W_noise 初始化为 0、Softplus 噪声、重要性采样 softmax、激活重算、因子化 Adam；缺一个都可能训不起来或 OOM。
7. **效率不是免费的。** TFLOPS/GPU 在 0.30–1.56 之间，理论峰值 4.29；低预算模型 0.74，4 专家模型 0.52；131072 专家掉到 0.30，原因是 batch 没随 GPU 数放大。
8. **容量收益依赖数据。** 1B 词在约 10 亿参数后递减；100B 词能喂到约 688 亿参数；再大就需要更多数据或更好的正则。
9. **翻译口径复杂。** BLEU 用 multi-bleu.pl 的分词；单语/多语基线、训练时间、硬件（K40 vs K80）都不同；MoE 模型还大幅减少了 LSTM 层数（9→3、8→2），比较的是“更浅 LSTM + MoE”对“更深 GNMT”。
10. **专业化证据是定性的。** Table 9 是按门控值排序的 top contexts，能说明“有专业化”，不能说明“专业化程度”和“是否稳定”。
11. **严格均衡门控是基础设施的补丁。** 某些翻译实验要求每个专家收到完全相同的 batch size，于是用 batchwise mask 训练、用阈值 mask 推理，再加 L_batchwise 拉近两者。这是训练/推理不一致的临时方案，后来被 capacity factor 取代。
12. **注意力函数也改了。** 为了并行，Appendix G 把 GNMT 的 tanh((xiU)+(yjW)) 换成 tanh(xiU)·tanh(yjW) 的外积形式；论文说质量差别小，但这也是一个未在主文强调的改动。

## 12 | 影响：从 MoE 层到今天的稀疏模型

这篇论文留下的，不是一个具体的网络，而是一套可复用的组件和几条工程原则：

- **MoE 是一个通用层**，不是整个模型；可以插在任意两层之间，按位置调用。
- **稀疏门控 = top-k + softmax**，k 固定，每个 token 算固定数量的专家。
- **数据并行 + 模型并行混合**，让专家 batch 不随专家数缩小。
- **负载均衡用辅助损失**，importance 和 load 分开建模。
- **专家要大**，用隐层大小换计算/通信比。

后来的路线基本是在这套组件上做加减：

| 维度 | 2017 这篇 | 今天 |
|---|---|---|
| 门控 | noisy top-k，k=4/2 | top-1 / top-2，sigmoid 或 softmax |
| 均衡 | importance + load 两个 CV² 损失 | capacity factor、aux-loss-free |
| 专家 | 1 层 FFN，约 1M 参数 | 细粒度专家、共享专家、多层 |
| 规模 | 最大 137.7B；甜点 68.8B / 65536 专家 | 671B/37B、1.2T 总参数 |
| 目标 | 容量与算力解耦 | 同样的账，加上通信与稳定性 |

几条具体的继承关系：

- **GShard（2020）** 把 top-2 门控、capacity factor、自动分片推到 600B 参数，是“MoE 上大规模分布式”的关键一步。
- **Switch Transformer（2021）** 把门控简化成 top-1，降低通信和实现复杂度，把 MoE 推到万亿参数。
- **GLaM（2022）** 用 1.2T 总参数、每 token 97B 激活，证明了 MoE 在少样本和能效上的优势。
- **DeepSeekMoE（2024）** 用细粒度专家切分和共享专家隔离，解决“知识混合”和“知识冗余”，把专家专业化往前推了一步。
- **DeepSeek-V3（2024）** 用 671B 总参数 / 37B 激活、aux-loss-free 负载均衡、MTP、FP8，把 MoE 的训练和推理成本压到新的水平。

把这条线和本文对照，会看到两个关键词：capacity factor 和 top-1。capacity factor 是每个专家最多收多少 token 的硬上限，超出就丢弃或绕过，用来兜住软损失兜不住的极端不均衡；top-1 是 Switch 的简化，牺牲一点质量换更低的通信和更简单的实现。本文的 top-k（k=4/2）+ 两个软损失，是这两条路线的共同祖先。

如果只记一件事：今天 MoE 的几乎所有核心部件——专家、top-k 门控、负载均衡、专家并行——都能在这篇 2017 年的论文里找到雏形；后来的人主要是在“更大、更稳、更便宜”三个方向上做工。

## 13 | 三句话结论

1. **结构**：n 个专家 + 一个稀疏门控，y = Σ G(x)_i E_i(x)；每个 token 只算 top-k 个专家，参数量可以和计算量解耦。
2. **工程**：shrinking batch 用数据并行 + 模型并行解决；带宽用大隐层解决；负载塌缩用 importance 和 load 两个 CV² 损失解决。
3. **证据**：1B 词低 24%、100B 词低 39%、翻译 +1.34 / +1.12 BLEU；但容量收益依赖数据规模，稀疏不省存储和通信，门控仍然是一个需要小心调教的软约束。

## 参考文献

1. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
2. Jacobs, R. A., Jordan, M. I., Nowlan, S. J., and Hinton, G. E. 1991. Adaptive Mixtures of Local Experts. Neural Computation 3(1):79–87.
3. Jordan, M. I., and Jacobs, R. A. 1994. Hierarchical Mixtures of Experts and the EM Algorithm. Neural Computation 6(2):181–214.
4. Eigen, D., Ranzato, M., and Sutskever, I. 2013. Learning Factored Representations in a Deep Mixture of Experts. arXiv:1312.4314.
5. Bengio, Y., Léonard, N., and Courville, A. 2013. Estimating or Propagating Gradients Through Stochastic Neurons for Conditional Computation. arXiv:1308.3432.
6. Bengio, E., Bacon, P.-L., Pineau, J., and Precup, D. 2015. Conditional Computation in Neural Networks for Faster Models. arXiv:1511.06297.
7. Cho, K., and Bengio, Y. 2014. Exponentially Increasing the Capacity-to-Computation Ratio for Conditional Computation in Deep Learning. arXiv:1406.5349.
8. Jozefowicz, R., Vinyals, O., Schuster, M., Shazeer, N., and Wu, Y. 2016. Exploring the Limits of Language Modeling. arXiv:1602.02410.
9. Chelba, C., Mikolov, T., Schuster, M., Ge, Q., Brants, T., Koehn, P., and Robinson, T. 2013. One Billion Word Benchmark for Measuring Progress in Statistical Language Modeling. arXiv:1312.3005.
10. Wu, Y., Schuster, M., Chen, Z., Le, Q. V., Norouzi, M., et al. 2016. Google's Neural Machine Translation System: Bridging the Gap between Human and Machine Translation. arXiv:1609.08144.
11. Johnson, M., Schuster, M., Le, Q. V., Krikun, M., Wu, Y., et al. 2016. Google's Multilingual Neural Machine Translation System: Enabling Zero-Shot Translation. arXiv:1611.04558.
12. Gruslys, A., Munos, R., Danihelka, I., Lanctot, M., and Graves, A. 2016. Memory-Efficient Backpropagation Through Time. arXiv:1606.03401.
13. Kingma, D., and Ba, J. 2015. Adam: A Method for Stochastic Optimization. ICLR.
14. He, K., Zhang, X., Ren, S., and Sun, J. 2015. Deep Residual Learning for Image Recognition. CVPR.
15. Kneser, R., and Ney, H. 1995. Improved Backing-Off for M-Gram Language Modeling. ICASSP.
16. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
17. Fedus, W., Zoph, B., and Shazeer, N. 2021. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961.
18. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML.
19. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
20. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
