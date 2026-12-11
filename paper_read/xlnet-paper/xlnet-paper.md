# XLNet 论文精读：排列语言模型如何兼得双向上下文与自回归

> 逐节拆解 Yang、Dai 等 2019 年论文 XLNet: Generalized Autoregressive Pretraining for Language Understanding（arXiv:1906.08237）
>
> 适合读者：读过 BERT，知道 `[MASK]` 和 NSP，但想弄清“排列语言模型”到底在排列什么的人

2019 年 6 月，BERT 已经发布大半年。它用 Masked LM 换来了双向上下文，代价是两件事：输入里出现 `[MASK]`，以及在被遮住的位置上假设彼此独立。前者造成预训练和微调的不一致，后者丢掉了被遮 token 之间的依赖。

XLNet 的出发点是一个反问：能不能既保留自回归的乘积法则，又让每个 token 看到左右两侧？

答案是排列语言模型（permutation language modeling）：不改变输入序列的顺序，而是随机采样一个分解顺序，按这个顺序做自回归；对所有顺序取期望，每个 token 都会在某个顺序里看到所有其他 token。为了让“预测哪个位置”这件事进入表示，论文又设计了双流自注意力；为了处理长文本，它直接接上 Transformer-XL 的段级递归和相对位置编码。

结果写在摘要里：在可比的实验设置下，XLNet 在 20 项任务上超过 BERT，包括问答、自然语言推理、情感分析和文档排序。放大到全量数据后，它在 SQuAD、RACE、GLUE 和多个文本分类数据集上继续总体领先。

这篇精读按论文结构走：先看自回归和自编码各自的缺口，再拆排列目标、双流注意力、部分预测和 Transformer-XL 集成，然后逐张表核对公平对比、放大结果和消融，最后说清楚它的边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | XLNet: Generalized Autoregressive Pretraining for Language Understanding |
| 作者 | Zhilin Yang、Zihang Dai、Yiming Yang、Jaime Carbonell、Ruslan Salakhutdinov、Quoc V. Le |
| 机构 | Carnegie Mellon University、Google AI Brain Team |
| 发表 | NeurIPS 2019；arXiv:1906.08237 |
| 模型（Large） | 24 层、H=1024、16 头、FFN 4096；论文称与 BERT-Large 同量级 |
| 数据 | BooksCorpus + Wikipedia，加 Giga5、ClueWeb 2012-B、Common Crawl；32.89B 子词 |
| 任务 | SQuAD、RACE、GLUE、文本分类、ClueWeb09-B 文档排序，共 20 项 |
| 关键词 | 排列语言模型、双流自注意力、部分预测、Transformer-XL |

把论文压成一句话：

**把“按固定顺序预测下一个词”放松为“在所有分解顺序上最大化期望似然”，XLNet 在不引入 `[MASK]`、不假设目标独立的前提下学到双向上下文，并在 20 项任务上超过 BERT。**

三个关键数字：

- 20：摘要声称超过 BERT 的任务数；
- 32.89B：预训练语料切成的子词总数；
- 512：预训练使用的 TPU v3 芯片数，训练 500K 步，约 5.5 天。

先提醒三个口径：

- 按论文的结果表合计，“20 项”大致是 SQuAD 两项、RACE、7 个文本分类、GLUE 9 项和 ClueWeb；其中 WNLI 只在多任务 ensemble 一栏有数；
- 公平对比用的是 XLNet-Large-wikibooks，训练数据只有 BooksCorpus + Wikipedia（13GB），不是全量数据模型；
- SQuAD v1.1 的测试集成绩来自较旧版本，论文说明了没能拿到最新版本测试结果的原因。

## 01 | 问题：自回归与自编码，各缺一块

语言模型的目标是估计一个 token 序列的联合概率。给定序列 `x = [x_1, ..., x_T]`，自回归（AR）模型按链式法则分解：

```text
p(x) = Π_t p(x_t | x_<t)
```

每一项用神经网络参数化，例如 GPT 用 Transformer 的 hidden state 接 softmax。这个分解是严格的：联合概率等于条件概率的乘积，不需要任何独立性假设。代价是每个位置只能看到左侧，单向。

BERT 走的是另一条路：去噪自编码（AE）。它先选中 15% 的 token，再按 80/10/10 的比例把它们替换成 `[MASK]`、随机词或保持不变，然后让模型从被破坏的输入还原原词：

```text
max  Σ_t m_t log p(x_t | x̂)
```

`m_t` 只在被遮位置取 1，`x̂` 是被破坏后的序列。这个目标让每个位置都能看到左右两侧，但它付出了两个代价，论文在 2.1 节列得很清楚。

**第一，独立性假设。** BERT 的目标里有一个约等号：它把被遮 token 的联合概率近似成各自条件概率的乘积。也就是说，给定未被遮的 token，各个 `[MASK]` 之间被当作独立。自然语言里这通常不成立：被遮的相邻词往往互相依赖。AR 的乘积法则没有这个问题。

**第二，输入噪声。** `[MASK]` 是预训练专用的符号，微调时不会出现。这个不一致是 BERT 的固有问题。论文提到，有人尝试把 `[MASK]` 换回原词，但只能以很小的概率这么做，否则目标会退化成直接抄答案。

此外还有一条是 BERT 的优势，不是缺点：它的表示同时依赖左右上下文。论文把它列为“context dependency”，用来解释为什么 BERT 在需要双向信息的任务上更强。

所以问题可以改写成：**有没有一个目标，既保留 AR 的乘积法则，又能利用双向上下文？** 如果有，它就能同时去掉独立性假设和输入噪声。

![三种预训练目标的对照](images/fig01-objectives.png)

*图 1：AR 单向、AE 靠遮词重建、XLNet 在分解顺序上取期望；三者在独立性假设和输入噪声上的差别一目了然。*

## 02 | 排列语言模型：排列的是分解顺序

XLNet 的答案借自 orderless NADE：既然链式法则对任意顺序都成立，那就不要固定顺序，而是在所有可能的顺序上取期望。

记 `Z_T` 为长度 `T` 的索引序列 `[1, 2, ..., T]` 的所有排列。对某个排列 `z ∈ Z_T`，`z_t` 是第 t 个元素，`z_<t` 是前 t-1 个元素。排列语言模型的目标是：

```text
max  E_{z~Z_T} Σ_{t=1}^{T}
     log pθ(x_{z_t} | x_{z_<t})
```

直观解释：长度为 T 的序列有 T! 种分解顺序。每次采样一个顺序 `z`，按这个顺序做自回归；所有顺序共享同一套参数 θ。训练足够久，每个 token 会在不同顺序里出现在不同位置，它的预测条件可以包含任意其他 token 的子集。在期望意义上，每个位置都能利用左右两侧的上下文。

这里最容易误读的一点是：**排列的是分解顺序，不是输入序列。**

输入 token 的物理顺序没有变，位置编码仍然对应原始位置，模型靠一个合适的注意力掩码来实现“按 z 的顺序看上下文”。论文专门加了一段 Remark 强调这一点，原因是模型在微调时只会遇到自然顺序的文本；如果连输入顺序都打乱，预训练和微调就对不上了。

![排列语言模型](images/fig02-permutation.png)

*图 2：同一个输入序列，采样不同的分解顺序；目标 token 在每种顺序里看到的上下文不同，但原始位置编码不变。*

这个目标为什么能去掉 BERT 的两个代价？

- **没有独立性假设。** 目标始终是联合概率按某个顺序的严格链式分解，乘积法则成立，不需要约等号；
- **没有输入噪声。** 输入就是原始 token，没有 `[MASK]`，也没有随机替换，预训练和微调的输入分布一致。

代价也很直接：T! 个顺序不可能穷举，每步只能采样一个；论文说初步实验里这个目标收敛较慢。前者只能靠采样近似，后者由部分预测缓解；还有一个更隐蔽的问题——标准 softmax 无法区分目标位置——由下一节的双流注意力处理。

还要区分它和已有工作的差别。orderless NADE 也做任意顺序的密度估计，但它把顺序信息隐含在 MLP 的结构里；XLNet 要在 Transformer 上做同样的事，必须显式把“当前预测的是哪个位置”喂进 hidden state。否则，标准 softmax 参数化无法区分不同的目标位置。这就是双流注意力要解决的问题。

## 03 | 双流自注意力：目标位置不能偷看自己

先把失败案例说清楚。假设沿用标准语言模型的参数化：

```text
pθ(X_zt = x | x_z<t)
  = exp(h(x_z<t)·e(x))
    / Σ_x' exp(h(x_z<t)·e(x'))
```

这里 `h(x_z<t)` 只由上下文决定，不包含“要预测的是位置 z_t”这个信息。于是，两个不同的目标位置 i 和 j，只要它们的前缀上下文相同，就会得到完全相同的分布。但 ground truth 显然不同。论文附录 A.1 给了这个反例。

解决办法是让分布显式依赖目标位置：

```text
pθ(X_zt = x | x_z<t)
  = exp(e(x)·g(x_z<t, z_t))
    / Σ_x' exp(e(x')·g(x_z<t, z_t))
```

`g` 同时接收上下文 `x_z<t` 和目标位置 `z_t`。但问题没有结束：`g` 该怎么算？

论文指出，要正确预测，表示必须同时满足两个要求，而这两个要求是矛盾的：

1. 预测 `x_zt` 时，表示只能使用位置 `z_t`，不能使用 `x_zt` 的内容，否则目标就泄漏了；
2. 预测排在 `z_t` 之后的 token 时，表示又必须编码 `x_zt` 的内容，否则上下文不完整。

一套表示无法同时做到。XLNet 的解法是用两套表示，共享同一组参数：

- **content stream `h`**：标准自注意力，KV 包含当前位置，负责编码 token 内容；
- **query stream `g`**：KV 不包含当前位置，只拿上下文和位置，负责预测目标。

第一层的初始化不同：

```text
h_t^(0) = e(x_t)      # 词嵌入
g_t^(0) = w           # 可学习向量，所有位置共用
```

之后每一层按下面的方式更新：

```text
g_zt^(m) ← Attention(
  Q = g_zt^(m-1),
  KV = h_z<t^(m-1))

h_zt^(m) ← Attention(
  Q = h_zt^(m-1),
  KV = h_z≤t^(m-1))
```

差别只在 KV 的范围：query stream 用 `h_z<t`，看不到当前位置；content stream 用 `h_z≤t`，包含当前位置。两套表示共享注意力参数 θ。

![双流自注意力](images/fig03-two-stream.png)

*图 3：以位置 3 为例，content stream 的 KV 是 h1、h2、h3；query stream 的 KV 只有 h1、h2，位置 3 的内容被挡住。*

这里要强调两点，避免把它理解成两个模型。

**第一，query stream 只在预训练时使用。** 预训练时，最后一层的 query 表示 `g^(M)` 被用来计算目标位置的 softmax 分布；微调时直接丢掉 query stream，把 content stream 当作普通 Transformer 编码器用。也就是说，XLNet 在推理阶段没有双流，只有一套标准编码器。双流只是为了在预训练时给目标位置算出一个不泄漏的分布。

这里还有一个容易忽略的不对称：预训练时，content stream 的可见范围由分解顺序决定；微调时排列掩码被去掉，注意力变成双向。也就是说，双向性在预训练阶段来自对顺序的期望，在微调阶段来自完整的注意力掩码。

**第二，两套表示共享参数。** 它们不是两个网络，而是同一组 Transformer 层上的两条计算路径。参数量没有翻倍，增加的是计算路径和实现复杂度。

## 04 | 部分预测：只算排列末尾的一段

完整的排列目标要对所有顺序取期望，而且每个位置都要预测，优化难度大、收敛慢。XLNet 采用部分预测（partial prediction）：把排列切成两段，前一段当条件，后一段当目标。

给定排列 `z`，选一个切点 `c`：

```text
max  E[ log pθ(x_z>c | x_z≤c) ]
  = E[ Σ_{t=c+1}^{|z|}
       log pθ(x_zt | x_z<t) ]
```

为什么选后缀作为目标？因为在顺序 `z` 下，越靠后的 token 拥有的上下文越长。把长上下文的位置作为预测目标，训练信号更有价值。

比例由超参数 `K` 控制：

```text
|z| / (|z| - c) ≈ K
```

也就是大约 `1/K` 的 token 被选为预测目标。实验用 `K = 6`，约 1/6 ≈ 16.7%，和 BERT 的 15% 在同一量级。未被选中的 token 不计算 query 表示，节省算力和显存。

采样方式也不是逐个随机选 token，而是 **span-based prediction**：先采样一个长度 `L ∈ [1, 5]`，再在 `K·L` 个 token 的上下文里随机选连续 `L` 个 token 作为目标。这样更接近下游的 span 抽取任务，消融里也能看到它有用。

![部分预测与更密的训练信号](images/fig04-partial-prediction.png)

*图 4：左：排列末尾的一段作为预测目标；右：同样的目标 token，XLNet 的条件里保留了目标之间的依赖。*

部分预测带来一个容易被忽略的对照：BERT 和 XLNet 都做部分预测。BERT 必须这么做，因为所有 token 都被遮住就无法预测；XLNet 这么做是为了降低优化难度。两者真正的差别不是“是否部分预测”，而是“目标之间是否独立”。

论文 2.6 节用一个小例子把这一点讲得很清楚。句子是 `[New, York, is, a, city]`，目标是 `New` 和 `York`。

BERT 的目标是：

```text
J_BERT = log p(New | is a city)
       + log p(York | is a city)
```

两个条件都只看未被遮的上下文，`New` 和 `York` 之间的依赖被丢掉了。

XLNet 采样顺序 `[is, a, city, New, York]`，目标是：

```text
J_XLNet = log p(New | is a city)
        + log p(York | New, is a city)
```

预测 `York` 时，条件里多了 `New`。这就是“更密的训练信号”：同样两个目标，XLNet 多覆盖了一个依赖对。

## 05 | 接上 Transformer-XL：记忆与相对位置

排列目标本身不限制模型能看多长。XLNet 直接接上 Transformer-XL 的两个技术，把长上下文能力一起带进来。

**第一，相对位置编码。** 位置编码基于原始序列的位置，而不是分解顺序 `z`。这一点和上一节的 Remark 对应：输入顺序不变，位置也就不变。

**第二，段级递归。** 处理长文本时，序列被切成段；上一段算出的 content 表示缓存下来，作为当前段的 memory。第 m 层的注意力更新写成：

```text
h_zt^(m) ← Attention(
  Q = h_zt^(m-1),
  KV = [ h̃^(m-1), h_z≤t^(m-1) ])
```

`h̃^(m-1)` 是上一段的 memory，和当前段的 KV 拼接在一起。这里缓存的是 content stream，不是 query stream；query stream 只在预训练时给目标位置算分布，不需要跨段复用。

这个设计能成立的关键是：位置编码只依赖原始位置，与分解顺序无关。一旦 `h` 算出来，memory 就可以缓存和复用，不需要知道上一段用的是哪个分解顺序。模型在期望意义上学会在所有顺序下使用 memory。

![接入 Transformer-XL](images/fig05-transformer-xl.png)

*图 5：上一段的 content 表示作为 memory 拼进当前段的 KV；相对位置编码保证 memory 跨段复用时不发生位置混淆。*

多段输入沿用 BERT 的格式：`[CLS] A [SEP] B [SEP]`。两段可以来自同一篇文档，也可以来自不同文档；memory 只复用属于同一上下文的部分。和 BERT 不同的是，XLNet-Large 不使用 NSP 目标，消融显示它没有带来稳定提升。

段编码也改成了相对形式。对位置 i 和 j，如果它们在同一段，段编码取 `s_+`，否则取 `s_-`；注意力权重在标准打分上加一项：

```text
a_ij = (q_i + b)^T s_ij
```

`b` 是每个注意力头可学习的偏置。论文给了两个好处：相对段编码的归纳偏置更好，泛化更稳；微调时可以处理两个以上输入段，而 BERT 的绝对段编码只能区分 A/B 两段。

## 06 | 训练配方：32.89B 子词、512 张 TPU v3

XLNet 的预训练语料分五部分。前两部分和 BERT 有重叠，后三部分是新增语料：Giga5 是新闻文本，ClueWeb 和 Common Crawl 是网页文本。

| 语料 | 子词数 |
|---|---|
| BooksCorpus | 2.78B |
| Wikipedia | 1.09B |
| Giga5 | 4.75B |
| ClueWeb 2012-B | 4.30B |
| Common Crawl | 19.97B |
| 合计 | 32.89B |

原始文本方面，BooksCorpus + Wikipedia 合计 13GB；Giga5 16GB；ClueWeb 过滤后 19GB；Common Crawl 过滤后 110GB。ClueWeb 和 Common Crawl 用启发式规则过滤过短或低质量的文章。分词器是 SentencePiece，不是 BERT 的 WordPiece。

这里有一个单位问题：BERT 的 3.3B 是词（word），XLNet 的 32.89B 是子词（subword piece）。两者不能直接相除得出“十倍数据”，但量级差异是明确的。

预训练超参如下：

| 项目 | 设置 |
|---|---|
| 层数 / 隐藏维度 / 头数 | 24 / 1024 / 16 |
| FFN 内层 | 4096 |
| 部分预测 K | 6 |
| 最大序列长度 | 512 |
| Batch size | 8192 |
| 学习率 | 4e-4，线性衰减 |
| Warmup | 40,000 步 |
| 训练步数 | 500K |
| Dropout | hidden 0.1，attention 0.1 |
| 权重衰减 | 0.01 |
| 硬件 | 512 张 TPU v3 |
| 训练时长 | 约 5.5 天 |

论文特别说明，训练结束时模型仍然处于 underfit 状态。这句话很重要：它暗示 XLNet 的收益还没有被数据量吃满，继续加数据或加步数可能还有空间。

微调超参在附录 A.4.2：RACE 学习率 2e-5、12K 步，batch size 32；SQuAD 3e-5、8K 步，batch size 48，层间学习率衰减 0.75；MNLI 2e-5、10K 步，batch size 128；Yelp-5 1e-5、10K 步，batch size 128。序列长度方面，MNLI 用 128，其余用 512。

数据管道是双向的：前向和反向各取一半 batch。这样每个 batch 里既有从左到右的样本，也有从右到左的样本，和排列目标的精神一致。

论文用了三个模型做不同的事：

- **XLNet-Large-wikibooks**：只在 BooksCorpus + Wikipedia 上训练，复用 BERT 的全部超参，用于公平对比；
- **XLNet-Large**：用全部 32.89B 子词训练，用于和 RoBERTa 等模型比较；
- **XLNet-Base-wikibooks**：12 层，与 BERT-Base 同架构，用于消融。

## 07 | 公平对比：同一套数据和超参下赢 BERT

先看最能说明“目标函数本身值多少”的一张表。两边用同样的数据（BooksCorpus + Wikipedia）、同样的超参；BERT 取三种变体里最好的一个：原始 BERT、whole word masking、去掉 NSP。

| 数据集 | BERT-Large | XLNet-Large-wikibooks |
|---|---|---|
| SQuAD1.1（EM/F1） | 86.7 / 92.8 | 88.2 / 94.0 |
| SQuAD2.0（EM/F1） | 82.8 / 85.5 | 85.1 / 87.8 |
| RACE（准确率） | 75.1 | 77.4 |
| MNLI | 87.3 | 88.4 |
| QNLI | 93.0 | 93.9 |
| QQP | 91.4 | 91.8 |
| RTE | 74.0 | 81.2 |
| SST-2 | 94.0 | 94.4 |
| MRPC | 88.7 | 90.0 |
| CoLA | 63.7 | 65.2 |
| STS-B | 90.2 | 91.1 |

11 个数据集全部领先。提升最大的是 RTE，从 74.0 到 81.2，绝对提升 7.2；其次是 SQuAD2.0 的 F1 提升 2.3，RACE 提升 2.3。RTE 和 MRPC 都是小数据集，方差大，单看一个数字要谨慎；但 11 项全赢这个方向是清楚的。

这张表回答的问题是：在数据、模型尺寸、训练步数都对齐的情况下，排列目标和双流注意力带来了多少净收益。答案是：在所有列出的任务上都是正的。

![公平对比与放大结果](images/fig06-results.png)

*图 6：左：11 项公平对比全部为正；右：全量数据下 SQuAD 与 RACE 的测试集分数。*

## 08 | 放大之后：对比 RoBERTa 与多任务 GLUE

公平对比证明目标有效，但今天的读者更关心“全量数据下能不能打”。论文在初版之后补了和 RoBERTa 的对比。ALBERT 被排除，原因是它把 hidden size 从 1024 加到 2048/4096，算力不可比。

先看 SQuAD。开发集：

| 模型 | SQuAD1.1 F1 | SQuAD2.0 F1 |
|---|---|---|
| BERT | 90.9 | 81.77 |
| RoBERTa | 94.6 | 89.4 |
| XLNet | 95.1 | 90.6 |

测试集（截至 2019 年 12 月 14 日）：

| 模型 | SQuAD1.1 F1 | SQuAD2.0 F1 |
|---|---|---|
| BERT | 91.835 | 83.061 |
| RoBERTa | 93.294 | 89.795 |
| XLNet | 95.080 | 90.689 |

SQuAD2.0 测试集 F1 90.689，比 RoBERTa 高 0.9，比 BERT 高 7.6。SQuAD1.1 测试集 F1 95.080，比 RoBERTa 高 1.8。论文注明，SQuAD1.1 的测试成绩来自较旧版本：最新模型提交一个多月后仍没拿到官方测试结果，只能报旧版本。

RACE 是长文本阅读理解，段落平均超过 300 个 token，比 SQuAD 长得多。SQuAD2.0 的微调同时用可回答性分类损失和 span 抽取损失；RACE 的序列长度用 512。

| 模型 | RACE 总准确率 | RACE High |
|---|---|---|
| GPT | 59.0 | 57.4 |
| BERT | 72.0 | 70.1 |
| BERT+DCMN | 74.1 | 71.8 |
| RoBERTa | 83.2 | 81.8 |
| XLNet | 85.4 | 84.0 |

XLNet 比 RoBERTa 高 2.2，比 BERT 高 13.4。论文认为这类长上下文任务的收益可能部分来自 Transformer-XL 骨干。

文档排序用 ClueWeb09-B。这里的 BERT 和 XLNet 都不做微调，只抽取词嵌入，再用 kernel pooling 排序：

| 模型 | NDCG@20 | ERR@20 |
|---|---|---|
| DRMM | 24.3 | 13.8 |
| KNRM | 26.9 | 14.9 |
| Conv-KNRM | 28.7 | 18.1 |
| BERT | 30.53 | 18.67 |
| XLNet | 31.10 | 20.28 |

文本分类看错误率，越低越好：

| 数据集 | BERT | XLNet |
|---|---|---|
| IMDB | 4.51 | 3.20 |
| Yelp-2 | 1.89 | 1.37 |
| Yelp-5 | 29.32 | 27.05 |
| DBpedia | 0.64 | 0.60 |
| Amazon-2 | 2.63 | 2.11 |
| Amazon-5 | 34.17 | 31.67 |

AG 新闻的 BERT 一栏论文没有报数，所以不放在表里。可以看到，即使 Yelp-5 有超过 56 万条训练样本、Amazon-5 有 300 万条，XLNet 仍有可见提升。论文把这一点单独列出来，用来说明收益不只来自“标注少、需要预训练”的场景。

GLUE 开发集单模型对比：

| 任务 | RoBERTa | XLNet |
|---|---|---|
| MNLI（m/mm） | 90.2 / 90.2 | 90.8 / 90.8 |
| QNLI | 94.7 | 94.9 |
| QQP | 92.2 | 92.3 |
| RTE | 86.6 | 85.9 |
| SST-2 | 96.4 | 97.0 |
| MRPC | 90.9 | 90.8 |
| CoLA | 68.0 | 69.0 |
| STS-B | 92.4 | 92.5 |

XLNet 在 6 项上领先，RTE 低 0.7，MRPC 低 0.1。所以论文的措辞是“generally outperforms”，不是每个单元格都赢。多任务 ensemble 的测试集成绩里，XLNet 的 MNLI 是 90.9/90.9，QNLI 99.0，QQP 90.4，RTE 88.5，SST-2 97.1，MRPC 92.9，CoLA 70.2，STS-B 93.0，WNLI 92.5；其中 QNLI 的 99.0 是单任务结果，放在多任务行里用 † 标出。

还有两个口径要记住：

- 多任务 ensemble 只在 MNLI、SST-2、QNLI、QQP 四个大数据集上联合训练，其余任务单任务微调；
- 按结果表合计，摘要的“20 项任务”大致是 SQuAD 两项、RACE、7 个文本分类、GLUE 9 项和 ClueWeb，不是 20 个互相独立的基准。

论文从结果里提炼了两点观察：第一，SQuAD、RACE 这类需要长上下文的显式推理任务，XLNet 的增益通常更大，可能来自 Transformer-XL 骨干；第二，即使标注充足的大数据集，XLNet 仍有提升。

## 09 | 消融：每个组件值多少

消融在 XLNet-Base-wikibooks 上做，12 层，与 BERT-Base 同架构，训练数据是 Wikipedia + BooksCorpus，所有结果取 5 次运行的中位数。

| 设置 | RACE | SQuAD2.0 F1 |
|---|---|---|
| BERT-Base | 64.3 | 76.30 |
| DAE + Transformer-XL | 65.03 | 79.56 |
| XLNet-Base（K=7） | 66.05 | 81.33 |
| XLNet-Base（K=6） | 66.66 | 80.98 |
| 去掉 memory | 65.55 | 80.15 |
| 去掉 span-based | 65.95 | 80.61 |
| 去掉双向数据 | 66.34 | 80.65 |
| 加回 NSP | 66.76 | 79.83 |

逐行读：

**第一，两个组件都有贡献，但排列目标贡献更大。** 只把 BERT 的 DAE 换成 Transformer-XL 骨干，RACE 从 64.3 到 65.03；再加上排列目标，到 66.05（K=7）或 66.66（K=6）。SQuAD2.0 F1 从 76.30 到 79.56，再到 81.33/80.98。

**第二，memory 对长上下文任务最重要。** 去掉 memory，RACE 掉 1.11，是几项消融里最大的；SQuAD2.0 F1 掉 0.83。RACE 是四个任务里上下文最长的，和 Transformer-XL 的动机对得上。

**第三，span-based prediction 和双向数据管道都有用。** 去掉 span-based，RACE 掉 0.71；去掉双向数据，掉 0.32。

**第四，NSP 没有稳定收益。** 加回 NSP，RACE 反而略升 0.10，但 SQuAD2.0 F1 掉 1.15，MNLI 掉 0.31，SST-2 掉 0.46。论文据此在 XLNet-Large 里去掉了 NSP。这个结论和 RoBERTa 一致：NSP 不是双向预训练的必要组件。

**第五，K=6 和 K=7 各有胜负。** K=6 的 RACE 更好（66.66 对 66.05），K=7 的 SQuAD2.0 F1 更好（81.33 对 80.98）。论文最终选 K=6，大约预测 1/6 的 token。

## 10 | 为什么信号更密：依赖覆盖的形式化

论文附录 A.5 给了一个比例子更一般的分析。给定序列 `x`，令 `T` 是目标 token 集合，`N` 是非目标 token 集合。BERT 和 XLNet 都在最大化 `log p(T | N)`，但分解方式不同：

```text
J_BERT  = Σ_{x∈T} log p(x | N)

J_XLNet = Σ_{x∈T} log p(x | N ∪ T_<x)
```

`T_<x` 是在分解顺序里排在 `x` 之前的目标 token。直观地说，BERT 预测每个目标时只看非目标；XLNet 预测某个目标时，还可以看排在它前面的其他目标。

考虑一个依赖对 `(x, U)`，`U` 是 `x` 的上下文。如果 `U ⊆ N`，BERT 和 XLNet 都覆盖；如果 `U ⊆ N ∪ T_<x` 且 `U ∩ T_<x ≠ ∅`，只有 XLNet 覆盖。也就是说，XLNet 在同样的目标集合上覆盖了更多依赖对，因此每个样本提供的有效训练信号更密。

这就是上一节 `[New, York]` 例子的形式化版本。论文还用语言模型做了一个对照：标准 AR 模型只能覆盖 `(x = York, U = {New})`，不能覆盖 `(x = New, U = {York})`。在抽取式问答里，这意味着“Thom Yorke”的表示不依赖“Radiohead”，按“对所有 token 表示做 softmax”的标准做法，它可能不会被选为答案。XLNet 在所有顺序上取期望，两个方向都能覆盖。

论文附录 A.5.3 还把这件事上升到方法论：语言建模长期被质疑“不直接改善下游任务”，而 XLNet 说明，把 LM 的目标设计好，可以直接服务预训练，语言建模研究的进展也就能被预训练复用。

需要说明的是，这个分析证明的是“训练信号覆盖的依赖对更多”，不是“泛化误差一定更低”。从依赖覆盖到最终指标，中间还隔着优化、数据分布和任务形式。把它当作动机，而不是定理。

## 11 | 注意力模式：XLNet 多学到的三种形状

论文附录 A.6 做了一个定性分析：把 BERT 和 XLNet 的注意力矩阵画出来，对比两者的模式。

两者共有的四种模式：

- **content stripes**：某些 query 集中 attend 到固定的 key，像内容条带；
- **local/self focus**：注意力集中在对角线附近，关注局部和自身；
- **two segments**：注意力在 `[SEP]` 两侧形成两个块；
- **content-based symmetry**：内容和对称性相关的模式。

只有 XLNet 出现的三种模式：

- **self exclusion**：attend 到除自己以外的所有 token，可能是一种快速收集全局信息的方式；
- **relative stride**：每隔固定步长 attend 一次，和相对位置有关；
- **one-side masked**：只在三角区域的一侧，像是学到一个单侧掩码。

论文指出，这三种独有模式都和相对位置有关，而不是绝对位置；这正是相对注意力机制带来的。作者猜测它们对性能有贡献，但明确说排列目标主要贡献的是数据效率，这一点不一定能从注意力可视化里看出来。

这段分析的价值在于提供一个观察窗口，不是因果证明。四个共享模式、三个独有模式，都是定性样本；读的时候不要把它当成“XLNet 更强的机制解释”。

## 12 | 边界：XLNet 没有解决什么

XLNet 的改进很实在，但边界同样清楚。

**第一，期望是采样的。** 目标函数对所有排列取期望，实际训练每步只采样一个顺序。T! 个排列不可能穷举，所以“看到所有顺序”是期望意义上的，不是每个样本都做到。

**第二，部分预测仍然必要。** 完整排列目标收敛太慢，XLNet 只预测排列末尾的约 1/6 token。也就是说，它没有完全实现“每个位置都预测”的理想目标，只是在目标和效率之间取了折中。

**第三，双流增加了实现复杂度。** query stream 只在预训练时使用，微调时丢掉；但它要求两套 KV 范围、两套初始化、特殊的注意力掩码。复现和调试成本都比 BERT 高。

**第四，算力和数据门槛更高。** 32.89B 子词、512 张 TPU v3、5.5 天，这不是个人能轻易复现的规模。公平对比的 13GB 版本虽然小很多，但仍需要可观的算力。

**第五，512 token 的上限仍在。** Transformer-XL 的 memory 缓解了长文本问题，但没有取消段长限制；超过 512 的文档仍要切分，memory 也只是有限窗口。

**第六，只覆盖英文。** 预训练语料是英文的 BooksCorpus、Wikipedia、Giga5、ClueWeb 和 Common Crawl，SentencePiece 模型也是在英文语料上训练的。多语言版本是后来工作的事。

**第七，它的定位是理解型预训练模型，不是生成模型。** XLNet 的排列目标虽然形式上是自回归，但论文的用途是预训练一个双向编码器；微调时只保留 content stream，评测也集中在理解、问答和分类任务上，没有做自由生成。生成路线后来由 GPT 系列继续推进。

**第八，评测有时代局限。** 结果是 2019 年的榜单成绩；ALBERT 因为 hidden size 不同被排除；SQuAD1.1 测试集用的是旧版本；论文认为 RACE 的增益可能部分来自长上下文骨干。引用数字时要带上这些条件。

**第九，后续模型改写了排名。** RoBERTa、ALBERT、ELECTRA、DeBERTa 以及更大的语言模型陆续出现，XLNet 不再是 SOTA。它的价值更多在于提出了一个可复用的目标设计，而不是守住某个榜单。

## 13 | 影响：XLNet 留下了什么

XLNet 的影响可以分成三层。

**第一层，目标函数的设计空间。** 在 XLNet 之前，预训练目标基本是“单向 LM”和“遮词重建”二选一。XLNet 证明了还有第三条路：在分解顺序上做文章，把双向上下文塞进自回归框架。此后的 MPNet 把排列和掩码结合起来，BART、T5 用 span denoising，UniLM 用不同的注意力掩码统一理解和生成；这些工作不一定沿用 XLNet 的具体形式，但都把“预训练目标”当成一等的设计对象。

**第二层，双流注意力。** 为了让目标位置不泄漏，XLNet 把表示拆成 content 和 query 两套。这个思路后来在需要“目标感知表示”的场景里被反复借用；即使模型不用排列目标，双流的结构也有参考价值。

**第三层，工程组件的扩散。** 相对位置编码和段级 memory 来自 Transformer-XL，相对段编码是 XLNet 自己的扩展；这些组件通过 XLNet 进入了更多预训练模型。今天回看，XLNet 像是把 Transformer-XL 的长上下文能力和 BERT 的双向目标接在了一起。

也要看到实际采用的分叉。BERT/RoBERTa 因为实现简单、微调稳定，在工业界的使用面更广；XLNet 的训练成本和实现复杂度更高，实际部署不如 BERT 系普遍。但在“预训练目标怎么设计”这个问题上，XLNet 是绕不过去的一篇。

## 14 | 结论：XLNet 真正贡献了什么

如果只记三句话：

1. **目标变了**：不再固定从左到右，也不靠遮词重建，而是在所有分解顺序上最大化期望似然；每个 token 在期望意义上都能利用双向上下文。
2. **代价去掉了**：没有 `[MASK]`，没有目标之间的独立性假设；代价是采样近似、部分预测和双流带来的实现复杂度。
3. **结果验证了**：同样的数据和超参下 11 项全赢 BERT；全量数据下 SQuAD2.0 测试 F1 90.689、RACE 85.4，在 20 项任务上超过 BERT。

用一句话收束：

**XLNet 不是“更大的 BERT”，而是“把自回归的乘积法则和双向上下文放进同一个目标”的一次证明。它用排列分解绕开了 `[MASK]`，用双流注意力绕开了目标泄漏，也用 Transformer-XL 把长上下文一起带了进来；它留下的不是一个不可替代的模型，而是一套关于预训练目标如何设计的方法论。**

## 参考文献

1. Yang, Z., Dai, Z., Yang, Y., Carbonell, J., Salakhutdinov, R., & Le, Q. V. XLNet: Generalized Autoregressive Pretraining for Language Understanding. NeurIPS 2019. arXiv:1906.08237.
2. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
3. Dai, Z., Yang, Z., Yang, Y., Carbonell, J., Le, Q. V., & Salakhutdinov, R. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019. arXiv:1901.02860.
4. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
5. Radford, A., Narasimhan, K., Salimans, T., & Sutskever, I. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
6. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
7. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
8. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. 2019. arXiv:1907.11692.
9. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
10. Clark, K., et al. ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators. ICLR 2020. arXiv:2003.10555.
11. He, P., et al. DeBERTa: Decoding-enhanced BERT with Disentangled Attention. ICLR 2021. arXiv:2006.03654.
12. Song, K., Tan, X., Qin, T., Lu, J., & Liu, T.-Y. MPNet: Masked and Permuted Pre-training for Language Understanding. NeurIPS 2020. arXiv:2004.09297.
13. Lewis, M., et al. BART: Denoising Sequence-to-Sequence Pre-training for Natural Language Generation, Translation, and Comprehension. ACL 2020. arXiv:1910.13461.
14. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
15. Dong, L., et al. Unified Language Model Pre-training for Natural Language Understanding and Generation. NeurIPS 2019. arXiv:1905.03197.
16. Uria, B., Côté, M.-A., Gregor, K., Murray, I., & Larochelle, H. Neural Autoregressive Distribution Estimation. JMLR 2016.
17. Germain, M., Gregor, K., Murray, I., & Larochelle, H. MADE: Masked Autoencoder for Distribution Estimation. ICML 2015.
18. Kudo, T., & Richardson, J. SentencePiece: A simple and language independent subword tokenizer and detokenizer for Neural Text Processing. EMNLP 2018. arXiv:1808.06226.
19. Lai, G., Xie, Q., Liu, H., Yang, Y., & Hovy, E. RACE: Large-scale ReAding Comprehension Dataset From Examinations. EMNLP 2017. arXiv:1704.04683.
20. Rajpurkar, P., Zhang, J., Lopyrev, K., & Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
21. Rajpurkar, P., Jia, R., & Liang, P. Know What You Don't Know: Unanswerable Questions for SQuAD. ACL 2018. arXiv:1806.03822.
22. Wang, A., et al. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
