# AWD-LSTM 精读：一个普通 LSTM，如何靠正则化与优化拿下 PTB 57.3

> 逐节拆解 Merity、Keskar、Socher 2017 年论文 Regularizing and Optimizing LSTM Language Models（arXiv:1708.02182，ICLR 2018）
>
> 适合读者：想搞懂 LSTM 语言模型的正则化细节，以及“不改架构也能涨点”到底靠什么的人

2017 年 8 月，Salesforce Research 的 Stephen Merity、Nitish Shirish Keskar 和 Richard Socher 把这篇论文挂上 arXiv。它研究的任务很窄：词级语言模型。它用的模型也很“老”：一个三层 LSTM，没有注意力，没有门控变体，没有神经架构搜索出来的复杂 cell。但论文给出的结果很扎眼：Penn Treebank 测试集困惑度 57.3，WikiText-2 测试集 65.8，都超过了当时精心设计的 Recurrent Highway Network 和 NAS Cell。

更扎眼的是摘要里的后半句：加上一个神经缓存（neural cache），PTB 可以到 52.8，WikiText-2 可以到 52.0。

这篇论文后来常被概括成一句话：“普通 LSTM 只要正则化做得好，就能打败复杂架构。”这句话大方向没错，但完整地读，会发现至少有三件事需要拆开：

第一，**57.3 和 65.8 是 AWD-LSTM 单模型、不加缓存的结果；52.8 和 52.0 要额外加一个神经缓存。** 缓存不是模型的一部分，不需要训练，只在推理时把最近见过的词重新加权。把两者混在一起，会高估“架构 + 正则化”本身的贡献。

第二，**WT2 上的 SOTA 优势只有 0.1 个点。** 前作 Melis 等人的 2 层 skip-connection LSTM 是 65.9，AWD-LSTM 是 65.8。PTB 上领先 1.0 个点，相对清楚；WT2 上的 0.1，在论文没有报告多次运行方差的情况下，很难说是一个稳健的差距。

第三，**“不改架构”是这篇论文的设计目标，也是一句工程宣言。** 作者刻意把所有正则化都做成“不碰 LSTM 内部实现”的形式，这样就能直接调用 cuDNN 这类高度优化的黑盒 LSTM。方法的价值不仅在涨点，还在于它能在真实训练栈里落地。

这篇文章会沿着论文的结构走：先看问题，再看 weight-dropped LSTM 和 NT-ASGD 两个核心方法，然后是六个扩展正则化技巧、实验设置、主结果、神经缓存、消融，最后做批判性阅读，并把它放回 LSTM 语言模型的历史里。重点不只是复述“57.3 / 65.8”，而是把每个数字的口径、每个技巧的代价、以及论文没有验证的部分讲清楚。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Regularizing and Optimizing LSTM Language Models |
| 作者 | Stephen Merity、Nitish Shirish Keskar、Richard Socher |
| 机构 | Salesforce Research |
| 发表 | arXiv:1708.02182（2017-08-07 首次提交）；ICLR 2018 |
| 定位 | 词级语言模型；不换架构，用正则化与优化把三层 LSTM 推到 PTB / WikiText-2 的 SOTA |
| 模型 | 3 层 LSTM，1150 隐藏单元，400 维嵌入；PTB 约 24M 参数，WT2 约 33M |
| 训练 | NT-ASGD，750 epoch，batch 40 / 80，梯度裁剪 0.25，初始学习率 30 |
| 主结果 | PTB 验证 60.0 / 测试 57.3；WT2 验证 68.6 / 测试 65.8 |
| 加神经缓存 | PTB 验证 53.9 / 测试 52.8；WT2 验证 53.8 / 测试 52.0 |
| 核心组件 | weight-dropped LSTM、NT-ASGD、变长 BPTT、variational dropout、embedding dropout、weight tying、独立嵌入维度、AR / TAR |
| 代码 | 论文正文没有给出代码链接；后来社区有 awd-lstm-lm 的开源实现 |

把论文压成一句话：

**在不修改 LSTM 内部实现的前提下，把 DropConnect 用在隐藏层到隐藏层的循环权重上，再用非单调触发的平均 SGD 训练，配合变长 BPTT、锁定 dropout、嵌入 dropout、权重共享、独立嵌入维度和激活正则化，一个普通三层 LSTM 在 PTB 上把测试困惑度做到 57.3、在 WT2 上做到 65.8；再加上一个免训练的神经缓存，可以进一步降到 52.8 和 52.0。**

名字里的 AWD 是 ASGD Weight-Dropped 的缩写：ASGD 指优化器，Weight-Dropped 指循环权重上的 DropConnect。两个词正好对应论文的两个核心贡献。

论文自己列了四条贡献：

- 提出 weight-dropped LSTM：用 DropConnect 对隐藏层到隐藏层的循环权重做正则化，不改 LSTM 公式，也不妨碍使用 cuDNN。
- 提出 NT-ASGD：平均触发点由非单调准则在线决定，不需要人工调阈值。
- 系统组合已有的正则化技巧，在 PTB 和 WT2 上取得 SOTA。
- 把神经缓存接到 AWD-LSTM 上，进一步降低困惑度。

先把九个容易混的概念摆清楚：

| 概念 | 含义 | 在这篇论文里 |
|---|---|---|
| 词级语言模型 | 以词为单位预测下一个词 | 输入前文词序列，输出下一个词的概率分布 |
| 困惑度（perplexity） | 交叉熵的指数，越低越好 | 所有主结果都用它；可粗理解为“模型在每一步平均犹豫多少个词” |
| Dropout | 训练时随机丢弃激活值 | 本文用它的多个变体，作用在嵌入、层间输出、最终输出上 |
| DropConnect | 随机丢弃权重连接，而不是激活值 | weight-dropped LSTM 的核心；作用在 U 矩阵上 |
| Variational dropout | 同一份 dropout mask 在多个时间步复用 | 本文用于除循环权重外的所有 dropout |
| BPTT | 沿时间反向传播 | 本文把固定窗口改成随机长度 |
| ASGD | 对迭代后期参数做平均的 SGD | 本文的优化器基础；关键是平均从哪一步开始 |
| NT-ASGD | 非单调触发的 ASGD | 用验证集指标连续多个周期不改善来触发平均 |
| 神经缓存 | 用最近出现过的词修正预测 | 加在训练好的 LM 上，不训练，只调三个超参数 |

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 问题、贡献、两个核心方法 | 00–01 |
| §2 Weight-dropped LSTM | DropConnect on U | 02 |
| §3 Optimization | ASGD、NT-ASGD、算法 1 | 03 |
| §4 Extended regularization | 变长 BPTT、dropout 变体、权重共享、AR / TAR | 04 |
| §5 Experiment Details | 数据、模型、超参数 | 05 |
| §6 Experimental Analysis | 主结果 | 06 |
| §7 Pointer models | 神经缓存与逐词分析 | 07 |
| §8 Model Ablation Analysis | 表 4 消融 | 08 |
| §9 Conclusion | 总结与展望 | 10–11 |

关键数字先放在这里：

| 数字 | 出处 | 说明 |
|---|---|---|
| 3 / 1150 / 400 | §5 | LSTM 层数 / 隐藏单元 / 嵌入维度 |
| 24M / 33M | 表 1、表 2 | PTB / WT2 的模型参数量 |
| 57.3 / 65.8 | 表 1、表 2 | PTB / WT2 测试困惑度，AWD-LSTM 单模型 |
| 52.8 / 52.0 | 表 1、表 2 | 加神经缓存后的测试困惑度 |
| 60.0 / 68.6 | 表 1、表 2 | PTB / WT2 验证困惑度 |
| 58.3 / 65.9 | 表 1、表 2 | 前作 Melis 等人的最好结果 |
| 0.5 | §5 | 循环权重矩阵的 DropConnect 概率 |
| 0.4 / 0.3 / 0.4 / 0.1 | §5 | 词向量 / 层间 / 最终层 / 嵌入的 dropout 概率 |
| 0.25 / 30 | §5 | 梯度裁剪最大范数 / 初始学习率 |
| 70 / 35 / 5 | §5 | BPTT 基准长度 70、35 与标准差 5 |
| 2 / 1 | §5 | AR 系数 α / TAR 系数 β |
| 750 / 5 | §5、§3 | 训练 epoch 数 / NT-ASGD 的非单调间隔 n |
| 6.1 / 4.5 | 表 1 计算 | PTB 加缓存的验证 / 测试降幅 |
| 14.8 / 13.8 | 表 2 计算 | WT2 加缓存的验证 / 测试降幅 |

下文用“表 N”指论文原表，用“图 N”指本文配图；两者编号不同，引用时注意区分。

## 01 | 问题：为什么 RNN 的正则化这么难

语言模型要回答的问题很朴素：给定前文的一串词，下一个词是什么。词级模型把词表里的每个词映射成一个嵌入向量，送进 LSTM，再用输出层的 softmax 给出下一个词的概率。训练目标是最小化每个位置的交叉熵，评价指标是困惑度：

```text
perplexity = exp(平均每个 token 的交叉熵)
```

困惑度 57.3 可以粗略理解为：模型在每一步平均在 57 个词之间犹豫。它不是一个直观的“准确率”，但越低代表模型给正确词的概率越高。

LSTM 的公式本身不复杂。论文写的是：

```text
i_t = σ(W_i x_t + U_i h_{t-1})
f_t = σ(W_f x_t + U_f h_{t-1})
o_t = σ(W_o x_t + U_o h_{t-1})
c̃_t = tanh(W_c x_t + U_c h_{t-1})
c_t = i_t ⊙ c̃_t + f_t ⊙ c_{t-1}
h_t = o_t ⊙ tanh(c_t)
```

其中 W 是输入到隐藏层的权重，U 是隐藏层到隐藏层的循环权重，h_t 是暴露给下一层的隐藏状态，c_t 是记忆单元。论文印出来的公式里，c_t 那一行写成了 `f_t ⊙ + c̃_{t-1}`，权重列表也漏了 c 门对应的 W_c、U_c。这是排版错误，不影响方法，但读原文时值得知道。

真正难的是正则化。LSTM 的参数量很大，语言模型的数据又相对有限，过拟合几乎是必然的。直觉上，最直接的办法是像 CNN 一样加 dropout。但把 dropout 直接加在 h_t 上，会破坏 LSTM 保留长期依赖的能力：每个时间步都换一份 mask，记忆通路被反复打断。Zaremba 等人在 2014 年就发现了这个问题。

论文把此前的尝试分成几类：

| 路线 | 代表工作 | 做法 | 论文指出的问题 |
|---|---|---|---|
| 对隐藏状态做 dropout | Zaremba 等 | 在 h_t 上随机丢弃 | 每个时间步换 mask，破坏长期依赖 |
| 锁定 dropout mask | Gal & Ghahramani | 同一份 mask 跨时间步复用 | 有效，但仍然作用于 h_{t-1} |
| 丢弃更新 | Semeniuta 等、zoneout | 丢弃输入门更新或隐藏状态更新 | 需要改 LSTM 内部实现 |
| 约束循环矩阵 | 酉矩阵、元素级交互 | 限制 U 的容量 | 需要改结构或训练过程 |
| 归一化 | recurrent BN、layer norm | 对激活做归一化 | 增加参数，训练更复杂、更敏感 |

这些方法各有道理，但论文在意一个很现实的约束：**能不能不修改 LSTM 的实现？** 如果正则化必须插在 LSTM 内部，就没法直接用 cuDNN 这类高度优化的黑盒实现；而黑盒实现往往比朴素实现快很多倍。对一个要训练 750 个 epoch 的语言模型来说，这个差别不是小事。

所以论文给自己定的目标是：正则化要有效，同时要能“在 LSTM 外面”完成。weight-dropped LSTM 就是在这个约束下想出来的。

![RNN 正则化的三条路线](images/fig01-regularization-problem.png)

*图 1：朴素 dropout 每个时间步换 mask，会打断记忆；variational dropout 锁定 mask；weight drop 则把 mask 加到循环权重 U 上，完全不碰 LSTM 的计算图。*

## 02 | Weight-dropped LSTM：把 DropConnect 加到 U 上

先把整套正则化的位置摆出来，再逐个拆。AWD-LSTM 不是一个单点技巧，而是把正则化分布在嵌入、层间、循环权重、输出和损失上；每一处都尽量在 LSTM 外面完成。

![AWD-LSTM 的正则化栈](images/fig02-regularization-stack.png)

*图 2：AWD-LSTM 的正则化不是单点，而是分布在嵌入、层间、循环权重、输出和损失上的多层结构；这也是它不改变 LSTM 内部实现却能生效的原因。*

DropConnect 是 Wan 等人在 2013 年提出的：与其随机丢弃激活值，不如随机丢弃权重连接。论文把它用在 LSTM 的隐藏层到隐藏层权重上，也就是四个门的 U 矩阵：

```text
U_i, U_f, U_o, U_c
```

具体做法是：在每次前向和反向传播之前，对这四个 U 矩阵各采样一个二值 mask，把 mask 为 0 的权重置零；然后在整次前向和反向传播中，保持这份 mask 不变。因为 U 在多个时间步上被重复使用，所以“同一个权重在整个 pass 里始终被丢弃”，效果上类似于 variational dropout，但作用对象从 h_{t-1} 换成了 U。

这个改动有几个直接后果：

- **不改变 LSTM 的公式。** 训练时只是把 U 换成了 U ⊙ M，前向仍然是标准的 LSTM 前向；反向也只是对 masked 权重求梯度。
- **可以用黑盒实现。** 如果框架允许在调用 LSTM 之前传入权重，就可以先把 mask 应用到 U 上，再调用 cuDNN。论文特意强调这一点。
- **正则化的是循环连接本身。** 之前的方法大多在 h_{t-1} 上做文章；weight drop 直接减少循环权重的共适应。
- **mask 在整个 pass 内固定。** 不是每个时间步重新采样，否则又会退化成破坏记忆的朴素 dropout。

论文也承认，DropConnect 同样可以用在非循环权重 W 上，但他们的重点是把循环连接正则化好，所以实验只对 U 做了 weight drop。

写成伪代码，一次训练 step 大致是这样：

```text
for each minibatch:
    for U in [U_i, U_f, U_o, U_c]:
        M = bernoulli(1 - p)          # p = 0.5
        U_used = U * M
    run standard LSTM forward and backward with U_used
```

注意两个细节：mask 是在每个 minibatch（更准确地说，每次前向/反向传播）重新采样的，但在这一次传播内部的多个时间步之间保持不变；不要把 mask 直接写回参数 U，否则下一次 step 就丢失了原始权重。

这里有一个容易被忽略的细节：weight drop 和 variational dropout 并不是同一个东西。variational dropout 丢弃的是 h_{t-1} 的某些维度，同一个时间步里所有门共享这份“输入缺失”；weight drop 丢弃的是 U 的某些连接，四个门各自有独立的 mask。两者都能减少过拟合，但对梯度的作用方式不同。论文说“结果类似”，是就“同一份 mask 跨时间步复用”这一点而言，不是数学等价。

![Weight-dropped LSTM](images/fig03-weight-drop.png)

*图 3：四个门的 U 矩阵各有一份 mask，mask 在前向和反向传播期间保持不变；因此同一个权重在所有时间步上要么一直参与，要么一直不参与。*

从今天的视角看，weight drop 的价值不只是那 0.5 的 dropout 概率。它示范了一种思路：**如果不想改模型内部，就把正则化做成对权重的变换。** 这个思路后来在很多“黑盒模型 + 外部正则”的场景里都能复用。

## 03 | NT-ASGD：不调触发点的平均 SGD

论文的第二个核心方法是优化器。语言模型训练有一个经验事实：在词级 LM 上，朴素 SGD 往往比 Adam、RMSProp 这类自适应方法表现更好。论文引用了 Wilson 等人 2017 年的观点：自适应梯度方法在某些情况下泛化不如 SGD。既然 SGD 已经很强，论文想在它上面再往前走一步：用平均 SGD（ASGD）。

ASGD 的做法是：前 K 步和 SGD 一样，但从第 T 步开始，不再返回最后一个迭代点，而是返回从 T 到 K 的参数平均：

```text
w_return = (1 / (K - T + 1)) · Σ_{i=T}^{K} w_i
```

平均能降低迭代后期的方差，理论上也有更好的渐近性质。论文引用 Polyak 与 Juditsky 1992 年以及 Mandt 等人 2017 年的工作指出，ASGD 具有二阶收敛等性质；Mandt 等人还把 SGD 看成一类近似贝叶斯推断，认为迭代后期会在最优点附近形成一个稳态分布。对语言模型这种损失面复杂、训练随机性大的任务，取平均比取最后一个点更稳。但 ASGD 有一个很实际的麻烦：T 要人工调。触发太早，平均里混进了还没收敛的参数；触发太晚，又要多跑很多步。论文的 NT-ASGD 就是要把这个 T 自动化。

算法 1 的逻辑可以拆成四步：

```text
输入：初始点 w0，学习率 γ，日志间隔 L，非单调间隔 n
初始化 k=0, t=0, T=0, logs=[]

while 未满足停止条件:
    计算随机梯度，做一步 SGD 更新
    if k mod L == 0 and T == 0:
        计算验证集指标 v
        if t > n and v > min(logs[1..t]):
            T = k
        logs.append(v)
        t = t + 1
    k = k + 1

返回从 T 到当前步的参数平均
```

翻译成白话：每隔 L 步看一次验证集；如果验证指标已经连续 n 个周期没有刷新历史最好值，就把当前步设为平均的起点 T。之后继续训练，但返回的是从 T 开始的参数平均。论文在所有实验里取 L 等于一个 epoch 的迭代数，n = 5。

这个准则的关键词是“非单调”。一般的早停或学习率衰减，是在验证指标一变差时就动作；NT-ASGD 要求“连续多个周期都没有改善”才触发。因为触发平均是不可逆的，保守一点可以避免训练随机性导致的误判。这个设计思想和 Keskar 与 Saon 2015 年的非单调学习率策略一脉相承。

训练流程还分两段：

1. 用 NT-ASGD 训练 750 个 epoch，学习率恒定为 30。
2. 训练结束后，用 ASGD 做一次 fine-tuning：T = 0，以刚才的终点为初始点热启动，仍然用同一套非单调准则决定何时停止。

论文说，这个 fine-tuning 步骤可以重复多次，但重复超过一次收益很小。消融里它带来的提升也确实不大：PTB 验证困惑度从 60.0 退到 60.7，WT2 从 68.6 退到 69.1。

NT-ASGD 的好处是明显的：不需要调 T，也不需要设计学习率衰减 schedule，整个训练用恒定学习率。代价是它仍然要看验证集，而且触发后不可回退。论文的消融还显示，如果把 NT-ASGD 换成“用同样的非单调方式把学习率减半的 SGD”，PTB 验证困惑度会从 60.0 涨到 66.3，WT2 从 68.6 涨到 73.3。这个对比说明平均迭代本身贡献很大，但它只对比了这一种 SGD 变体，不是对所有优化器的完整比较。

![NT-ASGD 的触发时机](images/fig04-nt-asgd.png)

*图 4：验证困惑度不再刷新历史最好值，并连续 n=5 个日志周期没有改善时，触发平均；此后参数继续更新，但返回的是从触发点开始的滑动平均。*

## 04 | 六个扩展正则化技巧

weight drop 和 NT-ASGD 是论文的两个“新东西”。除此之外，论文还用了六个扩展技巧。它们大多不是本文首创，但组合方式和超参数选择是这篇论文工程价值的一部分。

### 4.1 变长 BPTT：让每个 token 都有机会被反传

语言模型的数据通常是一条很长的词序列。为了并行，训练时会把序列切成固定长度的块，每个块做一次截断反向传播（BPTT）。固定长度有一个隐蔽的浪费：如果块长是 10，那么每个元素能收到的反向传播窗口等于它在块内的位置；位置整除 10 的元素永远没有“未来”可以反传，剩下的大部分元素也只能收到部分窗口。

论文用 100 个元素、窗口 10 举例：有 1/10 的元素永远无法通过循环连接改进自己，另有 8/10 的元素只能收到不完整的窗口。这个例子是示意性的，不是对某个数据集的精确统计，但它指出了问题的方向：固定切块会让数据利用不均匀。

解决办法分两步：

1. 先选基准长度：以概率 p 取 seq，以概率 1-p 取 seq/2。p 是一个接近 1 的高值。这样窗口的起点会越过基准长度，覆盖到不同的位置。
2. 再在基准长度上加噪声：从 N(seq, s) 采样，s 是标准差。这样起点不会总是落在能被 seq 或 seq/2 整除的词上。

论文的实际设置是：以 0.95 的概率取 N(70, 5)，以 0.05 的概率取 N(35, 5)。采样到不同长度后，学习率要按“实际长度 / 基准长度”线性缩放。原因是固定学习率会偏袒短序列；线性缩放让长序列和短序列的更新幅度大致可比。这个技巧和 Goyal 等人 2017 年的大 batch 线性缩放、Tallec 与 Ollivier 2017 年的无偏截断 BPTT 是同一类思想。

消融里，变长 BPTT 的收益是最小的之一：PTB 验证困惑度只差 1.3，WT2 只差 0.7。它不是主角，但它几乎不增加计算成本，属于“顺手做了不亏”的改进。

![变长 BPTT](images/fig05-variable-bptt.png)

*图 5：固定长度切块会让边界位置收不到完整的反传窗口；变长 BPTT 通过“基准长度 + 高斯抖动”把窗口错开，并用学习率缩放保持更新幅度可比。*

### 4.2 Variational dropout：锁定 mask

标准的 dropout 每次调用都重新采样 mask。对 LSTM 来说，同一个输入连接在不同时间步会拿到不同的 mask，这会让模型难以保留长期信息。variational dropout 的做法是：第一次采样后把 mask 锁住，在整个前向和反向传播里复用。

论文在除循环权重外的所有 dropout 操作上都用 variational dropout：同一个 LSTM 的输入和输出，在一次 pass 内使用同一份 mask。但每个样本有自己独立的 mask，而不是整个 minibatch 共用一份。这样既保持了时间上的一致性，又保证了样本之间的多样性。

### 4.3 Embedding dropout：整词消失

嵌入 dropout 是在词级别做 dropout：以概率 p_e 把某个词的整个嵌入向量置零，保留下来的词向量按 1/(1-p_e) 缩放。因为 dropout 作用在整张嵌入矩阵上，并且在整个 pass 内保持，所以一个词在这次 pass 里的所有出现都会一起消失。这等价于在“one-hot 到 embedding lookup”这条连接上做 variational dropout。

论文的设置是 p_e = 0.1。消融里去掉它，PTB 验证困惑度涨 5.1，WT2 涨 2.5，属于比较重要的组件。

### 4.4 Weight tying：嵌入与 softmax 共享权重

weight tying 让输入嵌入矩阵和输出 softmax 矩阵共享同一组参数。这样做有两个好处：一是大幅减少参数量；二是避免模型去学“输入词向量”和“输出词向量”之间的一一对应关系。Inan 等人 2016 年和 Press & Wolf 2016 年都讨论过这个技巧，论文直接采用。

对词级 LM 来说，嵌入矩阵的大小是 V × d，softmax 也是 V × d；共享之后，这部分参数直接减半。这也是为什么 AWD-LSTM 在 PTB 上只有 24M 参数，而一些不做 weight tying 的模型要 51M 甚至 66M。

### 4.5 独立嵌入维度：400 对 1150

大多数 LSTM 语言模型会让词向量维度和隐藏层维度相同。论文把两者拆开：嵌入用 400 维，隐藏层用 1150 维。为了让维度对上，第一层 LSTM 的输入和最后一层 LSTM 的输出被改成 400 维。

这样做的主要动机是减少参数。词向量维度从 1150 降到 400，嵌入矩阵和 softmax 矩阵都小了近三倍；对 PTB 这种 1 万词表的数据集，省下来的参数很可观。论文也承认，降低嵌入维度不一定只靠“防过拟合”起作用，减少参数量本身就是目的之一。

消融里有一个反向实验：把嵌入维度改回和隐藏层一样大。结果 PTB 的参数从 24M 涨到 43M，WT2 从 33M 涨到 70M，PTB 验证困惑度从 60.0 退到 68.0，WT2 从 68.6 退到 73.7。论文把这归因于词嵌入过拟合。这个解释合理，但要注意：这个消融同时改变了嵌入维度和总参数量，不能把 8 个点的退化全部算在“嵌入维度”头上。

### 4.6 AR 与 TAR：正则化激活值和它的变化

AR（activation regularization）和 TAR（temporal activation regularization）是 Merity 等人 2017 年在另一篇论文里提出的。AR 对激活值的 L2 范数做惩罚：

```text
AR = α · L2(m ⊙ h_t)
```

其中 m 是 dropout mask，h_t 是 RNN 在时间步 t 的输出，α 是缩放系数。它鼓励激活值不要太大。TAR 则惩罚相邻时间步隐藏状态的变化：

```text
TAR = β · L2(h_t - h_{t+1})
```

它属于“慢变正则化”（slowness regularizer）的一类：鼓励模型不要在每个时间步都剧烈改变隐藏状态。论文只在最后一层 RNN 的输出上应用 AR 和 TAR，不应用到所有层；系数取 α = 2，β = 1。

消融里去掉 AR/TAR，PTB 验证困惑度涨 2.7，WT2 涨 4.6。WT2 上的影响比 PTB 更明显。

把六个技巧放在一起看：

| 技巧 | 作用对象 | 关键超参数 | 去掉后的验证困惑度涨幅（PTB / WT2） |
|---|---|---|---|
| 变长 BPTT | 序列切分 | 70 / 35 / 5，概率 0.95 / 0.05 | +1.3 / +0.7 |
| Variational dropout | 所有非循环 dropout | 与普通 dropout 相同 | 包含在各项 dropout 消融中 |
| Embedding dropout | 词嵌入矩阵 | 0.1 | +5.1 / +2.5 |
| Weight tying | 嵌入与 softmax | 无 | 未单独消融 |
| 独立嵌入维度 | 嵌入层 / 第一、最后一层 LSTM | 400 对 1150 | +8.0 / +5.1（同时改参数量） |
| AR / TAR | 最后一层输出 | α=2，β=1 | +2.7 / +4.6 |

## 05 | 实验设置：一套配方，两个数据集

论文只在两个词级语言模型数据集上做实验：PTB 和 WikiText-2。

| 数据集 | 规模与特点 | 词表 | 预处理 |
|---|---|---|---|
| PTB | 长期作为语言模型基准；约 100 万词 | 10,000 | 全部小写，去掉数字和标点，OOV 很多 |
| WikiText-2 | 约为 PTB 的两倍；来自维基百科 | 30,000+ | Moses tokenizer；保留大小写、标点和数字 |

PTB 的预处理很重：没有大写、没有数字、没有标点，词表被截到 1 万。这带来两个后果：一是很多词变成 `<unk>`，模型在 `<unk>` 上的表现会影响总困惑度；二是不同论文的 PTB 预处理可能不完全一致，跨论文比较 PTB 数字时要小心。WT2 更接近自然文本，词表也大得多，所以两个数据集的结论不能简单互推。

模型是统一的三层 LSTM：

- 隐藏层 1150 个单元，嵌入 400 维。
- 损失在所有样本和时间步上平均。
- 嵌入权重在 [-0.1, 0.1] 上均匀初始化；其他权重在 [-1/√H, 1/√H] 上均匀初始化，H 是隐藏层大小。
- PTB 约 24M 参数，WT2 约 33M；差别主要来自词表大小（30k 对 10k），weight tying 之后嵌入和 softmax 共享，词表越大这部分越大。

训练配方如下：

| 项目 | 设置 |
|---|---|
| 优化器 | NT-ASGD，L 为一个 epoch 的迭代数，n = 5 |
| 训练时长 | 750 epoch |
| Batch size | WT2 80；PTB 40 |
| 梯度裁剪 | 最大范数 0.25 |
| 初始学习率 | 30，全程恒定 |
| BPTT 长度 | N(70, 5) 概率 0.95；N(35, 5) 概率 0.05 |
| 词向量 dropout | 0.4 |
| 层间输出 dropout | 0.3 |
| 最终层输出 dropout | 0.4 |
| 嵌入 dropout | 0.1 |
| 循环权重 weight drop | 0.5 |
| WT2 输入 dropout | 0.65 |
| AR / TAR | 2 / 1 |
| 权重共享 | 嵌入与 softmax 绑定 |

论文明确说，这些超参数是 trial and error 选出来的，不是系统搜索的结果；如果做更细的网格搜索，可能还有提升空间。这一点很重要：它意味着“普通 LSTM + 这套配方”的成绩，既包含正则化思想的贡献，也包含人工调参的贡献。

如果今天要复现这套配方，最容易被低估的是训练基础设施：750 个 epoch、三层 1150 维 LSTM、每个 epoch 都要跑验证集，实际耗时远高于论文表格给人的印象。weight drop 必须作用在每次前向/反向传播之前，且 mask 不能跨 pass 复用；变长 BPTT 要按实际长度缩放学习率；NT-ASGD 要在每个 epoch 末记录验证指标并判断是否触发。这些细节任何一个做错，结果都会偏离论文。论文没有给代码链接，复现时最好对照后来的开源实现逐项核对。

还有一个值得注意的细节：论文说 PTB 和 WT2 共享了几乎所有超参数，包括嵌入维度和隐藏层大小；只有 batch size、输入 dropout 等少数项按数据集调整。这既是优点（配方可迁移），也是限制（没有为每个数据集做最优调参）。对比之下，Melis 等人对每个数据集单独调参，用的模型参数更少，在 WT2 上得到了 65.9，和 AWD-LSTM 的 65.8 几乎打平。

![训练配方](images/fig06-training-recipe.png)

*图 6：AWD-LSTM 的训练配方可以看成一张“处方”：模型尺寸、优化器、BPTT、五类 dropout、AR/TAR 和权重共享共同决定最终结果。*

## 06 | 主结果：57.3 和 65.8 是怎么来的

先看 PTB。论文表 1 的关键行：

| 模型 | 参数 | 验证 | 测试 |
|---|---|---|---|
| Mikolov & Zweig KN-5 | 2M | — | 141.2 |
| Zaremba LSTM (large) | 66M | 82.2 | 78.4 |
| Gal & Ghahramani Variational LSTM (large) | 66M | 77.9 | 75.2 |
| Merity Pointer Sentinel-LSTM | 21M | 72.4 | 70.9 |
| Grave LSTM + continuous cache | — | — | 72.1 |
| Inan Variational LSTM (tied) + augmented loss | 51M | 71.1 | 68.5 |
| Zilly Variational RHN (tied) | 23M | 67.9 | 65.4 |
| Zoph & Le NAS Cell (tied) | 54M | — | 62.4 |
| Melis 4-layer skip LSTM (tied) | 24M | 60.9 | 58.3 |
| AWD-LSTM 3-layer (tied) | 24M | 60.0 | 57.3 |
| AWD-LSTM + continuous cache | 24M | 53.9 | 52.8 |

再看 WT2。论文表 2 的关键行：

| 模型 | 参数 | 验证 | 测试 |
|---|---|---|---|
| Inan Variational LSTM (tied, h=650) | 28M | 92.3 | 87.7 |
| Grave LSTM | — | — | 99.3 |
| Grave LSTM + continuous cache | — | — | 68.9 |
| Melis 1-layer LSTM (tied) | 24M | 69.3 | 65.9 |
| Melis 2-layer skip LSTM (tied) | 24M | 69.1 | 65.9 |
| AWD-LSTM 3-layer (tied) | 33M | 68.6 | 65.8 |
| AWD-LSTM + continuous cache | 33M | 53.8 | 52.0 |

论文的表述是：在 PTB 和 WT2 上都刷新了 SOTA，普通 LSTM 模型在 PTB 上领先约 1 个点，在 WT2 上领先约 0.1 个点。

这句话要拆开读：

- **PTB 的 1.0 个点相对清楚。** 前作最好的是 Melis 的 58.3，AWD-LSTM 是 57.3；参数量同为 24M，比较相对公平。
- **WT2 的 0.1 个点非常薄。** 前作 Melis 的 1 层和 2 层 skip 模型都是 65.9，AWD-LSTM 是 65.8；而且 AWD-LSTM 的参数量是 33M，比 Melis 的 24M 多。论文没有报告 AWD-LSTM 多次运行的均值和方差，所以这 0.1 是否稳定，单凭这张表看不出来。
- **“vanilla LSTM 打败复杂 cell”在 PTB 上成立。** RHN 是 65.4，NAS Cell 是 62.4，AWD-LSTM 是 57.3，差距不小。但在 WT2 上，AWD-LSTM 只是和 Melis 的简单 LSTM 打平；它并没有在 WT2 上明显超过“复杂 cell”的叙事。
- **52.8 / 52.0 不是 AWD-LSTM 单独的成绩。** 这两行都带“+ continuous cache”，缓存是额外的推理组件，下面单独讲。

另外，PTB 的 57.3 和 WT2 的 65.8 都是在“单模型、不做集成”的设置下取得的。论文没有用 ensemble，也没有用多模型投票；这一点让结果比较干净。不过 NT-ASGD 本身会对参数做平均，这不是多模型集成，而是同一次训练内部的平滑。还要注意，“单模型”不等于“单次运行”：论文没有说明是否只跑了一次，也没有给误差棒。

![主结果对比](images/fig07-main-results.png)

*图 7：PTB 和 WT2 上的关键对比。PTB 上 AWD-LSTM 领先前作约 1 个点；WT2 上只领先 0.1 个点；加缓存后的降幅则明显更大。*

把这一节的实验逻辑压缩成一张表：

| 论文想回答的问题 | 论文的答案 | 主要证据 |
|---|---|---|
| 普通 LSTM 能不能超过复杂 cell？ | PTB 上能，WT2 上只是打平 | 表 1、表 2 |
| 哪个正则化组件最关键？ | weight drop，其次是嵌入维度 / 参数量 | 表 4 |
| 优化器有没有贡献？ | 有，平均迭代比“学习率减半的 SGD”好很多 | 表 4 |
| 神经缓存还有没有用？ | 有，但对 weight tying 的模型收益变小 | 表 1、表 2、表 3 |

这张表的读法是：**“能超过”与“超过多少”要分开。** PTB 上的 1.0 个点支持“普通 LSTM 可以很强”；WT2 上的 0.1 个点只能支持“至少不输”。把两句话合并成“普通 LSTM 全面超过复杂架构”，就超出了数据能支撑的范围。

## 07 | 神经缓存：52.8 和 52.0 的来源

神经缓存（neural cache）来自 Grave 等人 2016 年的工作。它不训练，只是在推理时维护一个“最近见过的隐藏状态”的缓存，然后用缓存给出的分布和语言模型给出的分布做凸组合：

```text
p_final = λ · p_cache + (1 - λ) · p_lm
```

这个式子是对“凸组合”的示意，具体混合方式以论文引用的 Grave 等人 2016 年为准。缓存有三个超参数：缓存窗口大小、组合系数 λ、缓存分布的平坦度。论文在训练好的 LM 上，用验证集把这三个参数调一次，之后不再训练。PTB 上调到 (2000, 0.1, 1.0)，WT2 上调到 (3785, 0.1279, 0.662)。

加上缓存后：

| 数据集 | AWD-LSTM | + cache | 测试降幅 | 验证降幅 |
|---|---|---|---|---|
| PTB | 57.3 | 52.8 | 4.5 | 6.1 |
| WT2 | 65.8 | 52.0 | 13.8 | 14.8 |

论文正文说，缓存“最多带来 6 个点（PTB）和 11 个点（WT2）”的提升。但按表 1 和表 2 直接相减，PTB 是 6.1（验证）/ 4.5（测试），WT2 是 14.8（验证）/ 13.8（测试）。“11”这个数字在两张表里找不到直接对应；如果读者要引用，建议以表格数字为准，并说明是验证还是测试。

论文也解释了为什么缓存的收益比 Grave 等人小：Grave 的基线 LSTM 没有 weight tying，而 weight tying 本身已经让模型在输入和输出之间共享了词信息，缓存能补的部分就少了。这个解释是合理的，但也说明缓存和 weight tying 的作用有重叠，不能把两者的收益简单相加。

为了看清缓存到底帮了哪些词，论文做了逐词分析（表 3）。做法是：在 WT2 验证集上，计算“有缓存”和“无缓存”两种模型对每个目标词的 log 损失之差，然后按词累加。注意这里是“求和”，不是“平均”；论文解释，平均会被低频词主导，掩盖高频词的累计贡献。

表 3 的一部分：

| 词 | 次数 | Δ loss | 词 | 次数 | Δ loss |
|---|---|---|---|---|---|
| . | 7632 | -696.45 | `<unk>` | 11540 | +5047.34 |
| , | 9857 | -687.49 | Meridian | 161 | +1057.78 |
| of | 5816 | -365.21 | Churchill | 137 | +849.43 |
| = | 2884 | -342.01 | - | 67 | +682.15 |
| to | 4048 | -283.10 | Blythe | 97 | +554.95 |
| in | 4178 | -222.94 | Sonic | 75 | +543.85 |
| `<eos>` | 3690 | -216.42 | Richmond | 101 | +429.18 |
| and | 5251 | -215.38 | Starr | 74 | +416.52 |
| the | 12481 | -209.97 | Australian | 234 | +366.36 |
| a | 3381 | -149.78 | Pagan | 54 | +365.19 |

左列是缓存“帮倒忙”的词，右列是缓存“帮大忙”的词。可以读出三件事：

- **缓存最大的收益来自 `<unk>`。** 11540 次出现，累计 +5047.34。PTB 和 WT2 都有大量 OOV；缓存能记住最近出现过的罕见词或未知词的模式，所以对 `<unk>` 特别有用。
- **缓存对稀有实体词也有明显帮助。** Meridian 只出现 161 次，累计 +1057.78，约是 `<unk>` 的五分之一；Churchill、Blythe、Sonic 也都是低频词。这说明缓存补的是“最近见过的具体词”，而不是一般性的语言结构。
- **缓存对高频虚词和标点是负贡献。** 句号、逗号、of、the 这些词，语言模型本身已经预测得很好，缓存的混合反而拉低了概率。累计负值说明缓存不是“越多越好”，它需要和 LM 的强项做取舍。

这也解释了论文最后那句话：现有神经语言模型仍然“根本上不足”，没能有效捕捉长期依赖或记住最近见过的词。缓存用极低的成本补上了这块短板，但它的收益是任务特定、数据特定的，不是一个通用的架构改进。

![神经缓存](images/fig08-neural-cache.png)

*图 8：缓存把最近见过的隐藏状态存起来，推理时与 LM 的分布做凸组合；它对 `<unk>` 和稀有实体词帮助最大，对高频虚词反而是负贡献。*

## 08 | 消融：每个组件值多少

论文表 4 从完整模型出发，每次去掉一个组件，观察验证和测试困惑度的变化。完整表如下：

| 模型 | PTB 验证 | PTB 测试 | WT2 验证 | WT2 测试 |
|---|---|---|---|---|
| AWD-LSTM (tied) | 60.0 | 57.3 | 68.6 | 65.8 |
| – fine-tuning | 60.7 | 58.8 | 69.1 | 66.0 |
| – NT-ASGD | 66.3 | 63.7 | 73.3 | 69.7 |
| – variable sequence lengths | 61.3 | 58.9 | 69.3 | 66.2 |
| – embedding dropout | 65.1 | 62.7 | 71.1 | 68.1 |
| – weight decay | 63.7 | 61.0 | 71.9 | 68.7 |
| – AR/TAR | 62.7 | 60.3 | 73.2 | 70.1 |
| – full sized embedding | 68.0 | 65.6 | 73.7 | 70.7 |
| – weight-dropping | 71.1 | 68.9 | 78.4 | 74.9 |

把“去掉后涨了多少”单独算出来，更容易比较：

| 去掉的组件 | PTB 验证 Δ | PTB 测试 Δ | WT2 验证 Δ | WT2 测试 Δ |
|---|---|---|---|---|
| weight-dropping | +11.1 | +11.6 | +9.8 | +9.1 |
| full sized embedding | +8.0 | +8.3 | +5.1 | +4.9 |
| NT-ASGD | +6.3 | +6.4 | +4.7 | +3.9 |
| embedding dropout | +5.1 | +5.4 | +2.5 | +2.3 |
| weight decay | +3.7 | +3.7 | +3.3 | +2.9 |
| AR/TAR | +2.7 | +3.0 | +4.6 | +4.3 |
| variable sequence lengths | +1.3 | +1.6 | +0.7 | +0.4 |
| fine-tuning | +0.7 | +1.5 | +0.5 | +0.2 |

读这张表要注意几点：

- **weight drop 是绝对主角。** 去掉它，PTB 验证困惑度从 60.0 涨到 71.1，涨了 11.1；WT2 从 68.6 涨到 78.4，涨了 9.8。论文说“最多 11 个点”，指的就是 PTB 验证这一项。
- **“full sized embedding” 的 8 个点不能全算在嵌入维度上。** 这个消融同时把参数量从 24M 推到 43M（PTB）、从 33M 推到 70M（WT2）。参数变多、模型更容易过拟合，和“嵌入维度是否应该独立”是两个问题。论文把它归因于词嵌入过拟合，是一个合理解释，但不是唯一的解释。
- **NT-ASGD 的对比对象是一种特定的 SGD。** 消融里的“– NT-ASGD”不是“不用任何优化器”，而是“用同样的非单调方式把学习率减半的 SGD”。所以这 6.3 / 4.7 的差距，衡量的是“平均迭代”相对于“学习率减半”的收益，不是 ASGD 相对于所有优化器的收益。
- **embedding dropout、weight decay、AR/TAR 都在 2–6 个点之间。** 它们不是单点决定性的，但合起来是模型从 66 级别走到 60 级别的关键。
- **变长 BPTT 和 fine-tuning 的收益最小。** 变长 BPTT 只有 0.7–1.3 个点，fine-tuning 只有 0.2–1.5 个点。它们更像是“低成本的顺手改进”，不是必须项。
- **消融是一次只去掉一个组件。** 这能看出每个组件的边际贡献，但看不出组件之间的交互。比如 weight drop 和 embedding dropout 都在正则化嵌入/循环连接，去掉一个时另一个可能补上一部分；表里的数字不能直接相加。

![消融：每个组件的边际贡献](images/fig09-ablations.png)

*图 9：按 WT2 验证困惑度的涨幅排序。weight drop 和 full sized embedding 是最大的两项；变长 BPTT 和 fine-tuning 最小。*

## 09 | 批判性阅读：十二个口径

这篇论文的实验做得比较扎实，但“扎实”不等于“没有可质疑的地方”。下面十二条，是读这篇文章时值得标出来的口径。

**第一，57.3 / 65.8 和 52.8 / 52.0 要分开。** 前者是 AWD-LSTM 单模型；后者是 AWD-LSTM 加神经缓存。缓存不训练，但在推理时要维护缓存、做分布混合，而且三个超参数是在验证集上按数据集调的。把 52.8 说成“AWD-LSTM 的成绩”，会高估模型本身的贡献。

**第二，WT2 的 SOTA 优势只有 0.1。** 65.8 对 65.9，而且 AWD-LSTM 的参数更多（33M 对 24M）。论文没有给 AWD-LSTM 的多次运行方差；在这个量级上，0.1 的差距可能落在运行噪声里。PTB 的 1.0 更可信，但也没有误差棒。

**第三，750 个 epoch 是很贵的。** 论文没有报告训练时长、GPU 型号或总计算量。和训练 100–300 个 epoch 的模型比，AWD-LSTM 的成绩里有一部分来自“训练得更久”。这并不是说结果不公平——语言模型的训练预算本来就应该说明——但跨论文比较时，必须把训练预算放在一起看。

**第四，“普通 LSTM 打败复杂 cell”是一个关于“调参 + 正则化”的结论，不只是关于架构。** Melis 等人在同期独立工作里发现，经过充分调参的 LSTM 可以和复杂架构打平；AWD-LSTM 进一步证明，正则化和优化做得好，普通 LSTM 可以更强。反过来说，这个结论不意味着“复杂 cell 没用”，而是说“在当时的训练配方下，复杂 cell 的收益被正则化的收益盖过了”。

**第五，大部分组件不是本文首创。** variational dropout 来自 Gal & Ghahramani，embedding dropout 也来自他们；weight tying 来自 Inan 和 Press & Wolf；AR/TAR 来自 Merity 等人 2017 年的另一篇论文；变长 BPTT 的思想和无偏截断 BPTT 有关。本文真正新提出的是 weight-dropped LSTM 和 NT-ASGD，以及把这些组件组合成一套可复现的配方。论文对此是诚实的，没有把别人的技巧包装成自己的。

**第六，NT-ASGD 仍然依赖验证集，而且触发不可逆。** 它把“调 T”换成了“调 L 和 n”，虽然论文说 L 取一个 epoch、n=5 在不同模型和数据集上都好用，但这仍然是两个超参数。触发后不能回退，所以准则必须保守；保守的代价是可能错过更优的平均起点。论文没有分析 n 的敏感性，也没有和“固定 T 的 ASGD”做系统对比。

**第七，fine-tuning 的收益很小。** 表 4 里它只值 0.2–1.5 个点。论文说重复多次收益更小，但没有给出重复两次以上的具体数字。读的时候不必把它当成关键组件。

**第八，消融是单变量的，交互未知。** 表 4 每次只去掉一个组件，从完整模型出发。这能回答“这个组件有没有用”，但不能回答“两个组件是不是冗余”。尤其是 weight drop、embedding dropout、weight decay 都在做正则化，它们之间可能有替代关系。

**第九，“full sized embedding” 消融混淆了维度和参数量。** 把嵌入从 400 改回 1150，同时把参数量从 24M 推到 43M（PTB）、33M 推到 70M（WT2）。退化 8 个点，既可能是嵌入维度不合适，也可能是参数太多导致过拟合。论文的解释偏向后者，但没有做“固定参数量、只改维度”的对照。

**第十，PTB 的数字不能跨预处理直接比较。** PTB 被转成小写、去掉数字和标点、词表截到 1 万，`<unk>` 比例很高。不同论文的 PTB 预处理细节可能不同；同样是“PTB 测试困惑度”，未必是同一个数据分布。WT2 的预处理更标准，但也不是完全统一。

**第十一，神经缓存的收益口径要看清。** 论文正文说“最多 6 / 11 个点”，但表 1 和表 2 直接相减得到的是 PTB 4.5（测试）/ 6.1（验证）、WT2 13.8（测试）/ 14.8（验证）。“11”在表中找不到对应。另外，缓存的三个超参数是按数据集在验证集上调的，收益是“调过参”的收益；它不需要训练，但需要额外的验证集调参和推理时的缓存管理。

**第十二，表 3 是“损失差的和”，不是“平均”。** 论文明确说用求和而不是平均，因为平均会过度强调低频词。这个选择是合理的，但读者要意识到：`<unk>` 的 +5047 是 11540 次出现的累计值，Meridian 的 +1057 是 161 次出现的累计值；两者的“每次出现平均收益”差别很大。不能直接拿累计值比较词的重要性。

还有两个小口径，放在这里作为补充：

- **论文印出的 LSTM 公式有排版错误。** c_t 那一行写成了 `f_t ⊙ + c̃_{t-1}`，权重列表也漏了 c 门的 W_c、U_c。按标准 LSTM 理解即可，不影响方法。
- **“WT2 输入 dropout 调到 0.65” 的措辞和前面的四项列表没有一一对应。** 前面的列表是“词向量 0.4、层间 0.3、最终层 0.4、嵌入 0.1”；后面说“input dropout 0.65”。读者可以按“输入侧的 dropout 调到 0.65”理解，但论文没有明确它替换的是哪一项。

### 论文没有回答的问题

把上面的口径收拢，至少有五个问题这篇论文没有回答：

- **多次运行的方差是多少？** 论文没有报告 AWD-LSTM 的均值/标准差，也没有说明每个配置跑了几次。WT2 上 0.1 的优势、消融里 0.5–1.3 的差距，都可能受随机种子影响。
- **训练成本到底是多少？** 没有 GPU 型号、GPU 数量、总时长或能耗。750 个 epoch 的配方在今天看来相当昂贵，缺少成本信息就无法判断“涨点”的性价比。
- **weight drop 和 variational dropout 的理论关系是什么？** 论文说“结果类似”，但没有分析两者的梯度方差、有效容量或适用边界。对不同的 RNN cell，weight drop 是否同样有效，也没有实验。
- **NT-ASGD 对超参数有多敏感？** L 取一个 epoch、n=5 在论文的设置里好用，但论文没有扫 n 的取值，也没有和“固定 T 的 ASGD”做系统对比。触发准则的保守性是一个设计选择，不是理论最优。
- **这些技巧能迁移到别的任务吗？** 论文只在词级语言模型上验证，结论说“预期可推广到其他序列任务”，但没有做序列标注、机器翻译或语音识别的实验。跨任务、跨语言的适用性仍然是开放问题。

这些问题不影响论文的核心结论，但决定了它的适用范围。读的时候把“已验证”和“预期”分开，就不会把一篇扎实的语言模型论文读成万能配方。

## 10 | 历史位置：它留下了什么

AWD-LSTM 不是一个孤立的模型。它站在几条线的交汇处：

| 时间 | 工作 | 与本文的关系 |
|---|---|---|
| 2014 | Zaremba 等人的 LSTM 正则化 | 指出朴素 dropout 在 RNN 上无效 |
| 2016 | Gal & Ghahramani 的 variational dropout | 本文的非循环 dropout 基础 |
| 2016 | Grave 等人的 continuous cache | 本文神经缓存的来源 |
| 2016 | Inan 等人、Press & Wolf 的 weight tying | 本文的权重共享 |
| 2017 | Merity 等人的 AR / TAR | 本文的激活正则化 |
| 2017 | Melis 等人的 LSTM 调参研究 | 同期独立工作，WT2 上 65.9 |
| 2017 | 本文 AWD-LSTM | PTB 57.3 / WT2 65.8；加缓存 52.8 / 52.0 |
| 2018 | ULMFiT | 直接用 3 层 AWD-LSTM 做预训练 + 微调 |
| 2019 | Transformer-XL | 用 Transformer 接管 PTB / WT2 的 SOTA |

AWD-LSTM 最直接的影响是成为 2018 年前后语言模型的“标准强基线”。ULMFiT 用的就是 3 层 AWD-LSTM（400 维嵌入、1150 隐藏单元），先在 WikiText-103 上预训练，再在目标域上微调，并把“预训练 + 微调”推到了文本分类；fastai 的课程和实现也让这套模型被广泛使用。很多后续论文在 PTB / WT2 上对比时，都会列一行 AWD-LSTM。

它留下的方法遗产，比具体数字更持久：

- **正则化循环权重，而不是隐藏状态。** weight drop 的思路在循环模型里延续下来；核心是“在不改计算图的前提下，对权重做随机掩码”。
- **锁定 dropout mask。** 同一份 mask 跨时间步复用，已经成为 RNN 正则化的默认做法之一。
- **weight tying。** 嵌入矩阵和 softmax 共享今天仍然是常见配置；“嵌入维度与隐藏维度解耦”则更多出现在小模型或特定设计中。
- **AR / TAR。** 激活正则化和时间平滑在序列模型里仍有应用，尤其是在小数据和长序列场景。
- **平均迭代的思路。** NT-ASGD 本身在今天不常用（AdamW + cosine 更主流），但“对后期参数做平均”的思想与 EMA、SWA 等技巧相通。
- **“调参 + 正则化可以打败架构复杂度”的方法论。** 这可能是最重要的遗产：在换模型之前，先把正则化、优化器和数据使用方式调好。

当然，LSTM 的时代已经过去。Transformer-XL 之后，PTB / WT2 的 SOTA 被 Transformer 系模型接管；再往后，GPT 系列把语言模型推向了更大的数据和参数规模。今天很少有人从头训练一个 AWD-LSTM 去做产品，但这篇论文里的正则化清单、消融方法和“先把手头的模型调好”的态度，仍然有参考价值。

AWD-LSTM 没有像 Transformer 那样成为一个通用架构，原因不在于它的正则化不够好，而在于 LSTM 的串行计算方式限制了大规模训练的效率。Transformer 用注意力换掉了循环，换来的是更好的并行性和更长的上下文；一旦算力允许，架构的规模优势就盖过了正则化的精细程度。但在小数据、低算力、序列依赖强的场景里，AWD-LSTM 仍然是一个合理的基线，它的正则化技巧也不依赖具体的 cell 类型。

![从 AWD-LSTM 到 Transformer](images/fig10-lineage.png)

*图 10：AWD-LSTM 站在 RNN 正则化研究的交汇处，向下影响了 ULMFiT，向上则被 Transformer-XL 等模型接管了 PTB / WT2 的 SOTA。*

## 11 | 工程判断：今天怎么用这篇论文

如果你今天还要训练一个 LSTM 语言模型，或者在做序列模型的正则化，这篇论文可以落成十条判断：

1. **先加 weight drop。** 如果只能改一个地方，把循环权重 U 的 DropConnect 打开，概率从 0.5 开始试。它是本文消融里最大的单项。
2. **不要在每个时间步重新采样 dropout mask。** 锁定 mask，跨时间步复用；每个样本用自己的 mask，不要整个 batch 共用。
3. **嵌入 dropout 用整词丢弃。** 一个词的所有出现一起消失，保留的词按 1/(1-p) 缩放；0.1 是一个合理的起点。
4. **嵌入和 softmax 共享权重。** 词级 LM 上几乎总是划算；它既省参数，又能避免输入/输出词向量各学一套。
5. **嵌入维度和隐藏维度可以不一样。** 400 对 1150 是论文的配方；如果词表很大，优先压嵌入维度，而不是压隐藏层。
6. **AR / TAR 只加在最后一层。** α=2、β=1 是论文的起点；它们对 WT2 的帮助比对 PTB 更明显。
7. **变长 BPTT 是低成本的顺手改进。** 70 / 35、标准差 5、概率 0.95 / 0.05；记得按实际长度缩放学习率。
8. **如果坚持用 SGD，可以试 NT-ASGD。** 但今天更常见的是 AdamW + cosine 或 linear decay；NT-ASGD 的“平均后期迭代”思想可以用 EMA 替代。
9. **梯度裁剪 0.25、batch 40–80、长训练。** 这些是论文配方的一部分；不要只抄模型结构，不抄训练细节。
10. **神经缓存是部署期的廉价补丁。** 如果模型已经训好，想在推理时再降几个点，缓存值得一试；但它要调三个超参数，而且对高频词可能是负贡献。

最后一条判断是“今天不必照搬”：750 个 epoch、恒定的学习率 30、三层 1150 维 LSTM，这些数字属于 2017 年的算力和数据条件。今天如果要做语言模型，Transformer 是默认选择；这篇论文的价值更多在“正则化清单”和“实验方法”，而不是“照着这套超参数再跑一遍”。

如果今天做的是一个小型序列任务，而不是通用语言模型，这篇论文仍然有直接的借鉴价值：数据少的时候，先把嵌入 dropout、层间 dropout、weight drop 和 weight tying 配齐；训练不稳定的时候，检查梯度裁剪和 dropout mask 是否锁定；如果必须用 SGD，可以试 EMA 或 NT-ASGD 式的后期平均。模型结构可以换，正则化的思路不会过时。

## 12 | 关键数字速查与三句话结论

| 数字 | 含义 |
|---|---|
| 3 / 1150 / 400 | LSTM 层数 / 隐藏单元 / 嵌入维度 |
| 24M / 33M | PTB / WT2 参数量 |
| 57.3 / 65.8 | PTB / WT2 测试困惑度（AWD-LSTM 单模型） |
| 60.0 / 68.6 | PTB / WT2 验证困惑度 |
| 52.8 / 52.0 | 加神经缓存后的测试困惑度 |
| 58.3 / 65.9 | 前作 Melis 等人的 PTB / WT2 最好结果 |
| 0.5 | 循环权重 weight drop 概率 |
| 0.4 / 0.3 / 0.4 / 0.1 | 词向量 / 层间 / 最终层 / 嵌入 dropout |
| 0.65 | WT2 的输入 dropout |
| 2 / 1 | AR / TAR 系数 |
| 70 / 35 / 5 | 变长 BPTT 的基准长度与标准差 |
| 0.25 / 30 | 梯度裁剪 / 初始学习率 |
| 750 / 5 | 训练 epoch 数 / NT-ASGD 非单调间隔 |
| 11.1 / 9.8 | 去掉 weight drop 后 PTB / WT2 验证困惑度涨幅 |

三句话结论：

**第一，AWD-LSTM 证明了：在词级语言模型上，把正则化和优化做扎实，一个普通三层 LSTM 也能超过复杂 cell。** PTB 57.3、WT2 65.8 是这套配方的直接结果，weight drop 是其中最大的单项。

**第二，57.3 / 65.8 和 52.8 / 52.0 要分开看。** 后者要额外加神经缓存；WT2 上对前作的 SOTA 优势只有 0.1，且论文没有报告多次运行的方差。

**第三，真正留下来的不是某个数字，而是一套可复用的正则化清单和实验态度：** weight drop、锁定 dropout、嵌入 dropout、weight tying、AR/TAR、变长 BPTT，以及“先把手头的模型调好，再考虑换架构”。

## 参考文献

1. Merity, S., Keskar, N. S., and Socher, R. Regularizing and Optimizing LSTM Language Models. arXiv:1708.02182, 2017. ICLR 2018.
2. Zaremba, W., Sutskever, I., and Vinyals, O. Recurrent Neural Network Regularization. arXiv:1409.2329, 2014.
3. Gal, Y. and Ghahramani, Z. A Theoretically Grounded Application of Dropout in Recurrent Neural Networks. NIPS, 2016.
4. Semeniuta, S., Severyn, A., and Barth, E. Recurrent Dropout without Memory Loss. COLING, 2016.
5. Krueger, D., Maharaj, T., Kramár, J., Pezeshki, M., Ballas, N., Ke, N., Goyal, A., Bengio, Y., Larochelle, H., Courville, A., et al. Zoneout: Regularizing RNNs by Randomly Preserving Hidden Activations. arXiv:1606.01305, 2016.
6. Wan, L., Zeiler, M., Zhang, S., LeCun, Y., and Fergus, R. Regularization of Neural Networks using DropConnect. ICML, 2013.
7. Polyak, B. and Juditsky, A. Acceleration of Stochastic Approximation by Averaging. SIAM Journal on Control and Optimization, 30(4):838–855, 1992.
8. Mandt, S., Hoffman, M. D., and Blei, D. M. Stochastic Gradient Descent as Approximate Bayesian Inference. arXiv:1704.04289, 2017.
9. Keskar, N. and Saon, G. A Nonmonotone Learning Rate Strategy for SGD Training of Deep Neural Networks. ICASSP, 2015.
10. Goyal, P., Dollár, P., Girshick, R., Noordhuis, P., Wesolowski, L., Kyrola, A., Tulloch, A., Jia, Y., and He, K. Accurate, Large Minibatch SGD: Training ImageNet in 1 Hour. arXiv:1706.02677, 2017.
11. Tallec, C. and Ollivier, Y. Unbiasing Truncated Backpropagation Through Time. arXiv:1705.08209, 2017.
12. Inan, H., Khosravi, K., and Socher, R. Tying Word Vectors and Word Classifiers: A Loss Framework for Language Modeling. arXiv:1611.01462, 2016.
13. Press, O. and Wolf, L. Using the Output Embedding to Improve Language Models. arXiv:1608.05859, 2016.
14. Merity, S., McCann, B., and Socher, R. Revisiting Activation Regularization for Language RNNs. arXiv:1708.01009, 2017.
15. Grave, E., Joulin, A., and Usunier, N. Improving Neural Language Models with a Continuous Cache. arXiv:1612.04426, 2016.
16. Melis, G., Dyer, C., and Blunsom, P. On the State of the Art of Evaluation in Neural Language Models. arXiv:1707.05589, 2017.
17. Zilly, J. G., Srivastava, R. K., Koutník, J., and Schmidhuber, J. Recurrent Highway Networks. arXiv:1607.03474, 2016.
18. Zoph, B. and Le, Q. V. Neural Architecture Search with Reinforcement Learning. arXiv:1611.01578, 2016.
19. Merity, S., Xiong, C., Bradbury, J., and Socher, R. Pointer Sentinel Mixture Models. arXiv:1609.07843, 2016.
20. Mikolov, T., Karafiát, M., Burget, L., Cernocký, J., and Khudanpur, S. Recurrent Neural Network Based Language Model. INTERSPEECH, 2010.
21. Mikolov, T. and Zweig, G. Context Dependent Recurrent Neural Network Language Model. SLT, 2012.
22. Wilson, A. C., Roelofs, R., Stern, M., Srebro, N., and Recht, B. The Marginal Value of Adaptive Gradient Methods in Machine Learning. arXiv:1705.08292, 2017.
23. Howard, J. and Ruder, S. Universal Language Model Fine-tuning for Text Classification. ACL, 2018.
24. Dai, Z., Yang, Z., Yang, Y., Carbonell, J., Le, Q. V., and Salakhutdinov, R. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL, 2019.
