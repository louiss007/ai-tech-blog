# RoFormer 精读：把位置编码变成一次旋转

> 逐节拆解 Su 等 2021 年论文（arXiv:2104.09864）
>
> 适合读者：用过 Transformer、知道位置编码，但想弄清 RoPE 到底改了哪一步的人

2017 年的 Transformer 用注意力替换了循环和卷积，代价是模型对顺序置换不变。原论文的解法是把正弦位置编码加到输入上；BERT、GPT 则用一张可学习的位置表。另一条路线是相对位置：Shaw 把相对向量加进 Key / Value，Transformer-XL 把内积拆成四项，T5 在注意力分数上加一个相对距离 bias。这些方法有一个共同点——位置信息以加法进入模型。

2021 年 4 月，追一科技的苏剑林等人提交了 RoFormer。它的做法不是加法，而是乘法：给 query 和 key 各乘一个由绝对位置决定的旋转矩阵。旋转之后，两个向量的内积只和它们的相对位置有关。没有新增参数，不改变向量长度，还能接进线性注意力。

这篇精读按论文结构走：先看位置编码的三条路线，再从二维复数推导到 d 维旋转，然后拆实现、三个性质和四组实验。重点不只是复述公式，而是把每个数字的口径讲清楚：WMT 上只涨 0.2 BLEU；GLUE 是 3 胜 3 负，其中 QQP 的 +15.2 很可能是指标口径问题；中文长文本的 +1.5 是 512 到 1024 的内部增量，对 WoBERT 的差值是 +1.69，不是论文写的 1.5。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | RoFormer: Enhanced Transformer with Rotary Position Embedding |
| 作者 | Jianlin Su、Yu Lu、Shengfeng Pan、Ahmed Murtadha、Bo Wen、Yunfeng Liu |
| 机构 | 追一科技（深圳） |
| 发表 | arXiv:2104.09864，2021-04-20 首次提交；2023-11 更新 |
| 任务 | WMT14 英德翻译、BERT 预训练与 GLUE、Performer 语言建模、中文长文本 |
| 模型 | Transformer、BERT-base、Performer、WoBERT |
| 核心改动 | 对 q、k 按绝对位置做旋转，使内积只依赖相对位置 |
| 主结果 | WMT +0.2 BLEU；MLM 收敛更快；GLUE 3/6 更好；CAIL 1024 长度 69.79% |
| 代码 | ZhuiyiTechnology/roformer；HuggingFace transformers 已集成 |

把论文压成一句话：

**把 q、k 乘上一个由绝对位置决定的旋转矩阵：每个 token 的位置写在角度里，注意力分数只看见角度差 n − m；不新增参数、保持范数、可接线性注意力。**

三个关键数字：

- 27.5 对 27.3：WMT14 英德 BLEU，RoFormer 对 Transformer-base；
- 3/6：GLUE 上优于 BERT 的任务数，同时有 3 项更差；
- 69.79 对 68.29：CAIL2019-SCM 上 RoFormer 从 512 到 1024 的 test 准确率。

先提醒一句：这篇论文的实验规模不大，没有大模型，也没有后面的长上下文评测。它的影响力远远超过论文里的实验证据，原因在方法本身——简单、无参数、和主流实现兼容。读这篇文章时，要把“方法的价值”和“论文证明了什么”分开看。

## 01 | 背景：位置编码的三条路线

先统一符号：

| 符号 | 含义 |
|---|---|
| x_i | 第 i 个 token 的 d 维词向量 |
| q_m、k_n、v_n | 位置 m 的 query、位置 n 的 key / value |
| W_q、W_k、W_v | 投影矩阵 |
| R_{Θ,m} | 位置 m 的旋转矩阵 |
| θ_i | 第 i 对维度的旋转频率 |
| d | 注意力头的维度，通常取偶数 |

标准的 self-attention 是：

```text
q_m = f_q(x_m, m)
k_n = f_k(x_n, n)
v_n = f_v(x_n, n)
a_mn = softmax_n(q_m^T k_n / sqrt(d))
o_m = sum_n a_mn v_n
```

位置编码要回答的，就是 f_q、f_k、f_v 怎么把位置 m、n 放进去。

**第一条路线：绝对位置，加法。** 原论文用正弦函数生成 p_i，BERT、GPT 用可学习的位置表，然后把它加到输入上：

```text
f_t(x_i, i) = W_t (x_i + p_i),  t ∈ {q, k, v}
p_i,2t   = sin(i / 10000^(2t/d))
p_i,2t+1 = cos(i / 10000^(2t/d))
```

这是“第几位”的信息，和绝对下标绑定。可学习位置表的大小等于最大长度 L；正弦编码不需要表，但同样和绝对下标绑定。序列变长，就要处理训练时没见过的位置。

**第二条路线：相对位置，还是加法。** Shaw 等人把相对位置向量加到 Key 和 Value 上：

```text
q_m = W_q x_m
k_n = W_k (x_n + p~_r)
v_n = W_v (x_n + p~_r)
r = clip(m - n, r_min, r_max)
```

Transformer-XL 走得更远，把 q_m^T k_n 拆成四项，把绝对位置 p_n 换成相对位置 p~_{m-n}，并用两个可训练向量 u、v 替换与 query 位置有关的两项：

```text
q_m^T k_n =
  x_m^T W_q^T W_k x_n
+ x_m^T W_q^T W~_k p~_{m-n}
+ u^T W_q^T W_k x_n
+ v^T W_q^T W~_k p~_{m-n}
```

T5 把它简化成一个可训练 bias：

```text
q_m^T k_n = x_m^T W_q^T W_k x_n + b_mn
```

DeBERTa 则保留中间两项，把相对位置同时放进 query 和 key 的交叉项：

```text
q_m^T k_n =
  x_m^T W_q^T W_k x_n
+ x_m^T W_q^T W_k p~_{m-n}
+ p~_{m-n}^T W_q^T W_k x_n
```

这些方法都在改写“加法分解”的某一项。它们有效，但有两个共同限制：位置信息被加进上下文表示；相对项 b_mn 或 p~_{m-n} 是成对的，进入注意力分数后，分数不再能拆成“只关于 m 的向量”和“只关于 n 的向量”的内积。后一点对线性注意力是致命的。

RoPE 的出发点就是绕开这两个限制：不改输入，不加 bias，而是对投影后的 q、k 做旋转。

![三种位置注入方式](images/fig01-position-injection.png)

*图 1：绝对位置和相对位置都是加法；RoPE 把位置变成 q、k 的旋转。*

## 02 | 目标：让内积只含相对位置

论文把问题写成一个约束。希望存在函数 g，使得：

```text
<f_q(x_m, m), f_k(x_n, n)> = g(x_m, x_n, m - n)
```

也就是说，f_q 和 f_k 可以各自知道自己的绝对位置，但它们的**内积**只能通过相对位置 m − n 依赖位置。这个区分很重要：RoPE 不是“把绝对位置扔掉”，而是“绝对位置写在各自的向量里，内积时只剩相对角度”。

论文还加了一个初始条件：位置为 0 时，f 退化成普通的线性投影。

```text
f_q(x, 0) = W_q x
f_k(x, 0) = W_k x
```

接下来要解的，就是满足这两个条件的 f_q、f_k。

## 03 | 二维：复数乘法就是旋转

先从 d = 2 开始。二维向量可以写成复数，长度是模，方向是角。设：

```text
f_q(x_q, m) = R_q(x_q, m) e^(i Θ_q(x_q, m))
f_k(x_k, n) = R_k(x_k, n) e^(i Θ_k(x_k, n))
g(x_q, x_k, n-m) = R_g(...) e^(i Θ_g(...))
```

把它们代入内积约束，实部和虚部分别相等，得到两组关系：

```text
R_q(x_q, m) R_k(x_k, n) = R_g(x_q, x_k, n-m)
Θ_k(x_k, n) - Θ_q(x_q, m) = Θ_g(x_q, x_k, n-m)
```

令 m = n，并利用初始条件，可以得到 R_q(m)R_k(m) = ||q||||k||。论文取一个直接解，让径向部分与位置无关：

```text
R_q(x_q, m) = ||q||
R_k(x_k, n) = ||k||
```

角度部分则满足：

```text
Θ_k(x_k, m) - Θ_q(x_q, m) = θ_k - θ_q
```

这说明角度函数可以写成“位置项 + 内容项”：

```text
Θ_f(x, m) = φ(m) + θ_f
```

再令 n = m + 1，会发现 φ(m+1) − φ(m) 是一个与 m 无关的常数。于是 φ(m) 是等差数列：

```text
φ(m) = m θ + γ
```

取 γ = 0，就得到二维解：

```text
f_q(x_m, m) = (W_q x_m) e^(i m θ)
f_k(x_n, n) = (W_k x_n) e^(i n θ)
```

写成矩阵，就是一次旋转：

```text
[cos mθ  -sin mθ] [W_q^11 W_q^12] [x_m^1]
[sin mθ   cos mθ] [W_q^21 W_q^22] [x_m^2]
```

这个推导的结论很干净：先做线性投影，再按位置旋转。旋转不改变向量长度，只改变方向；两个向量的夹角里，内容夹角是固定的，位置夹角是 (m − n)θ。所以内积只依赖相对位置。

![二维旋转](images/fig02-rope-2d.png)

*图 2：q 和 k 各自旋转 mθ、nθ；内积看到的是夹角差，位置部分只剩 (n − m)θ。*

## 04 | 推广到 d 维：d/2 个二维子空间

d 维向量不能只用一个角度描述所有方向。论文的做法是：把 d 维空间切成 d/2 个二维子空间，每一对维度独立旋转，再拼成一个块对角矩阵。

```text
f_q(x_m, m) = R_{Θ,m}^d W_q x_m
f_k(x_n, n) = R_{Θ,n}^d W_k x_n
```

旋转矩阵 R 是块对角的，每个 2×2 块长这样：

```text
[cos mθ_i  -sin mθ_i]
[sin mθ_i   cos mθ_i]
```

频率按几何级数取：

```text
θ_i = 10000^(-2(i-1)/d),  i = 1, 2, ..., d/2
```

以 d = 128 为例，θ_1 = 1，θ_64 ≈ 1.15×10^-4。高频维度转得快，低频维度转得慢；这和正弦位置编码用的是同一套频率表，只是从“加到输入”变成了“乘到 q、k 上”。论文 §3.3 写的是 10000^(-2i/d)，和式 (15) 只差一个下标平移；频率表本身是同一个几何级数。

直观上，高频维度转得快，邻近位置的相位差明显，负责区分局部顺序；低频维度转得慢，远距离的相位差仍然可辨，负责长程结构。多个频率叠加，相当于给模型一组不同尺度的相对位置标尺。

代入注意力分数：

```text
q_m^T k_n
= (R_{Θ,m} W_q x_m)^T (R_{Θ,n} W_k x_n)
= x_m^T W_q^T R_{Θ,n-m} W_k x_n
```

这里用了 R_m^T R_n = R_{n−m}。R 是正交矩阵，所以旋转保持范数，数值上也稳定。位置信息只剩下 n − m 这一个相对量。

论文式 (16) 在 arXiv 版本里把 W_q 的转置和 x_m 的下标省掉了，按前一步展开应该补上；这不影响结论，但自己推一遍时容易卡住。

还有一个容易忽略的点：RoPE 作用在**投影之后**的 q、k 上，而且每一层都做一次。它不是在最底层加一次位置，然后靠残差往上带。

![频率表](images/fig03-frequency-schedule.png)

*图 3：d/2 个频率按几何级数递减；高频负责邻近位置，低频负责长程关系。*

## 05 | 实现：逐元素乘加，不碰 O(N²)

式 (15) 的矩阵很稀疏，直接做矩阵乘很浪费。论文给出的高效写法是逐对维度乘加：

```text
R_{Θ,m} x =
  (x1, x2, x3, x4, ..., x_d)
    ⊙ (cos mθ1, cos mθ1, cos mθ2, cos mθ2, ...)
+ (-x2, x1, -x4, x3, ..., -x_d, x_{d-1})
    ⊙ (sin mθ1, sin mθ1, sin mθ2, sin mθ2, ...)
```

用伪代码写出来更直观：

```text
# x: (..., d), pos: (..., 1)
# theta: (d/2,), 从 1 到 1e-4 的几何级数
cos = cos(pos * theta)        # (..., d/2)
sin = sin(pos * theta)        # (..., d/2)
x1, x2 = x[..., 0::2], x[..., 1::2]
out1 = x1 * cos - x2 * sin
out2 = x1 * sin + x2 * cos
out = stack(out1, out2, dim=-1)
```

代价是 O(N·d) 的逐元素运算，没有新增参数，也不需要 L×d 的位置表。cos、sin 可以按位置预先算好缓存；注意力本身仍然是 O(N²·d)，RoPE 没有改变复杂度。

工程上有两个细节。

第一，原论文按相邻维度配对：(x1, x2)、(x3, x4)、……。HuggingFace 的 Llama 实现用的是“前后半拆”：

```text
def rotate_half(x):
    x1, x2 = x[..., :d//2], x[..., d//2:]
    return cat(-x2, x1, dim=-1)

q_rot = q * cos + rotate_half(q) * sin
```

两种写法只差一个固定的维度重排。权重按哪种布局训练，就必须按哪种布局推理；混用会让频率对到错误的通道上。

第二，RoPE 只作用于 q、k，不作用于 v。输出仍然是 v_n 的加权和，位置信息通过注意力权重进入，而不是通过 value 的内容。

## 06 | 性质一：内积只依赖相对位置

这是 RoPE 的核心性质，也是它和绝对位置编码的分水岭：

```text
q_m^T k_n = x_m^T W_q^T R_{Θ,n-m} W_k x_n
```

m 和 n 只以 n − m 的形式出现。把整段序列平移一个常数，所有注意力分数不变；序列长度变化，也不需要换一张位置表。

但要注意措辞：RoPE 的 q、k **各自**带着绝对位置旋转，只有内积是相对的。它既不是“纯相对位置编码”，也不是“没有绝对位置”。准确的说法是：绝对位置编码在角度里，相对位置落在内积里。

这个性质带来的是“结构上的长度灵活”：模型里没有和最大长度绑定的参数，预训练时可以换最大长度。它不等于“训练短、测试长”的零样本外推——论文自己没有做零样本外推实验，后面的 Position Interpolation、NTK-aware、YaRN 都是在补这个缺口。

## 07 | 性质二：长期衰减

论文还证明了一个“长期衰减”性质：相对距离越大，内积的上界越小。证明用复数形式和 Abel 变换。

把 q、k 的维度两两分组，内积可以写成：

```text
q_m^T k_n = Re[ sum_i h_i e^(i(m-n)θ_i) ]
h_i = q_[2i:2i+1] · conj(k_[2i:2i+1])
```

记 S_j = sum_{i<j} e^(i(m−n)θ_i)，用 Abel 变换：

```text
sum_i h_i (S_{i+1} - S_i)
= -sum_i S_{i+1} (h_{i+1} - h_i)
```

取绝对值，得到上界：

```text
|sum_i h_i e^(i(m-n)θ_i)|
<= max_i |h_{i+1} - h_i| * sum_i |S_{i+1}|
```

在 θ_i = 10000^(-2i/d) 的频率表下，平均的 |S_i| 会随相对距离增大而下降。直观解释是：频率有高有低，距离一远，不同频率的相位差散开，求和时互相抵消；距离越远，抵消越明显。

![长期衰减](images/fig04-long-term-decay.png)

*图 4：d=128 时平均 |S_j| 随距离的变化；整体趋势向下，但曲线会振荡。*

这里有一个必须说清楚的边界：论文证明的是**平均上界**随距离衰减，不是每一对 token 的分数都单调下降。实际曲线会振荡，h_i 也依赖内容；softmax 之后，模型仍然可能把注意力放到远处。这个性质是“距离远的连接倾向于更弱”，不是“距离远就一定看不见”。

## 08 | 性质三：线性注意力的兼容性

这是论文在方法层面最有分量的性质，也是最容易被忽略的一段。

标准注意力是：

```text
Attention_m =
  sum_n sim(q_m, k_n) v_n / sum_n sim(q_m, k_n)
```

线性注意力把相似度拆成两个特征映射的内积：

```text
sim(q_m, k_n) = φ(q_m)^T φ(k_n)
```

于是分子可以写成 φ(q_m)^T sum_n φ(k_n) v_n，分母写成 φ(q_m)^T sum_n φ(k_n)，复杂度从 O(N²) 降到 O(N)。

问题出在相对位置 bias 上。T5 的 b_mn、Shaw 的 p~_{m−n} 都是成对项，进入分数后，sim(q_m, k_n) 里同时含有 m 和 n，无法拆成“只关于 m”乘“只关于 n”的形式，线性注意力的求和技巧就失效了。

RoPE 的做法是把旋转乘在 φ 的输出上：

```text
num = sum_n (R_m φ(q_m))^T (R_n φ(k_n)) v_n
den = sum_n φ(q_m)^T φ(k_n)
```

R_m φ(q_m) 只关于 m，R_n φ(k_n) 只关于 n，内积仍然可以分解；旋转又恰好把相对位置带了进来。这是 RoPE 能同时拿到“相对位置”和“线性复杂度”的原因。

论文在这里有一个设计选择：分母保持不旋转的 φ(q_m)^T φ(k_n)，避免出现除零；分子旋转后可能含负项，所以归一化后的权重不严格是概率分布。论文承认这一点，但认为它仍然能建模 value 的重要性。

顺便澄清一个常见的过度概括。论文说此前的做法“把位置加到上下文表示，因此不适合线性注意力”，这句话要分情况：绝对位置加到输入上，q_m 和 k_n 仍然各自只依赖 m、n，线性注意力其实可以分解；真正破坏分解的是 Shaw、T5、DeBERTa 这类成对项。RoPE 的贡献不是在“所有加法方法都不行”上，而是在“保持可分形式的同时引入相对位置”。

## 09 | 实验一：WMT 英德翻译

第一组实验是标准的 WMT 2014 英德翻译，约 450 万句对，37k 的联合 BPE 词表，fairseq 实现。

训练配置基本沿用 Transformer-base：

| 项目 | 设置 |
|---|---|
| 优化器 | Adam，β1=0.9，β2=0.98 |
| 学习率 | 1e-7 线性升到 5e-4，再按步数平方根倒数衰减 |
| label smoothing | 0.1 |
| beam search | beam 4，length penalty 0.6 |
| checkpoint | 最后 5 个平均 |
| 硬件 | 两台云服务器，共 8 张 V100 |

结果只有一组对比：

| 模型 | BLEU |
|---|---|
| Transformer-base | 27.3 |
| RoFormer | 27.5 |

+0.2 BLEU。这个增量很小，单次运行、没有方差，也没有 big 模型。论文没有在这一组上做大规模扫描，所以它能支持的结论很有限：RoPE 至少不比绝对位置差，并且能跑通标准翻译流程；它不能证明 RoPE 在翻译上稳定领先。

真正让 RoPE 站住脚的，不是这 0.2，而是后面的预训练收敛、线性注意力兼容和长文本实验。

## 10 | 实验二：BERT 预训练与 GLUE

第二组实验把 BERT-base 的位置编码换成 RoPE，从头预训练，再看 MLM loss 和 GLUE 微调。论文写的是替换 “sinusoidal position encoding”，但 BERT-base 实际用的是可学习的位置表；这处措辞不准确，不影响实验操作。

预训练设置：

- 数据：BookCorpus + Wikipedia，按 8:2 切分训练 / 验证；
- 模型：bert-base-uncased；
- batch 64，最大长度 512，训练 100k 步；
- AdamW，学习率 1e-5。

论文报告 RoFormer 的 MLM loss 收敛更快（Figure 3 左）。图里只有曲线，没有给具体 loss 数值，也没有给达到某个 loss 所需的步数，所以“更快”是定性结论。

GLUE 微调是 3 个 epoch，最大长度 512，batch 32，学习率在 2e-5 到 5e-5 之间扫，取验证集最佳平均。结果如下：

| 任务 | BERT | RoFormer | 差值 |
|---|---|---|---|
| MRPC | 88.9 | 89.5 | +0.6 |
| SST-2 | 93.5 | 90.7 | −2.8 |
| QNLI | 90.5 | 88.0 | −2.5 |
| STS-B | 85.8 | 87.0 | +1.2 |
| QQP | 71.2 | 86.4 | +15.2 |
| MNLI(m) | 84.6 | 80.2 | −4.4 |
| MNLI(mm) | 83.4 | 79.8 | −3.6 |

拆开看：

- 更好：MRPC +0.6、STS-B +1.2、QQP +15.2；
- 更差：SST-2 −2.8、QNLI −2.5、MNLI −4.4/−3.6。

论文的措辞是“在 6 个数据集中的 3 个上显著优于 BERT”。这句话本身没错，但它省略了另外 3 个明显更差的结果。更合理的读法是：在这套 100k 步的预训练配方下，RoPE 是一个可用的替代品，不是全面更好的位置编码。

这张表还有两个口径问题，引用时要特别小心。

第一，QQP 的 +15.2 很可疑。BERT 的 71.2 正是 BERT 原论文的 QQP F1；RoFormer 的 86.4 更像 accuracy。如果两边一个报 F1、一个报 accuracy，这个“巨大提升”就不是方法收益。论文没有解释这个差异。

第二，BERT 一列的六个数字与 BERT 原论文的 base 结果逐项相同。如果 RoFormer 是在 100k 步的自建预训练上微调，那么 BERT 这一列很可能直接引用了原论文的数字，而不是在同一预算下重跑。两边训练步数不同，这张表就不是严格的同条件对比。

所以，GLUE 这组实验能说明的是“RoPE 能正常预训练和微调”，不能说明“RoPE 在 NLU 上全面超过 BERT”。

## 11 | 实验三：Performer + RoPE

第三组实验是论文方法主张的直接验证：把 RoPE 接进线性注意力。

模型是 12 层、768 维、12 个头的字符级 Performer，数据是 enwik8，最大长度 1024，学习率 1e-4，batch 128。论文对比了“Performer + RoPE”和“Performer 不加位置编码”的训练 loss（Figure 3 右）。

结果是：加 RoPE 后收敛更快、loss 更低。同样只有曲线，没有具体数值。但这一组的意义不在数字大小，而在可行性：它证明了 RoPE 可以在不破坏线性注意力分解的前提下，把相对位置带进去。这是前面第 08 节的理论在工程上的落地。

还要注意对比对象：论文的基线是 Performer 不加 RoPE，也没有说明另加了别的位置编码；所以这组更接近“有位置 vs 无位置”，不是“RoPE vs 其他位置编码”。它能证明 RoPE 可插进线性注意力，不能证明 RoPE 比加法式相对位置更适合线性注意力。

边界也很清楚：一个数据集、一个模型、只报告训练曲线，没有下游任务，也没有和加法式相对位置做同条件对比。它能支持“RoPE 和线性注意力兼容”，不能支持“RoPE 在长序列上普遍更好”。

## 12 | 实验四：中文长文本

第四组实验面向中文长文本，分两部分：预训练策略和下游任务。

预训练数据约 34GB，来自中文维基、新闻和论坛。论文采用分阶段训练，每个阶段换最大长度和 batch：

| 阶段 | 最大长度 | batch | 步数 | loss | 准确率 |
|---|---|---|---|---|---|
| 1 | 512 | 256 | 200k | 1.73 | 65.0% |
| 2 | 1536 | 256 | 12.5k | 1.61 | 66.8% |
| 3 | 256 | 256 | 120k | 1.75 | 64.6% |
| 4 | 128 | 512 | 80k | 1.83 | 63.4% |
| 5 | 1536 | 256 | 10k | 1.58 | 67.4% |
| 6 | 512 | 512 | 30k | 1.66 | 66.2% |

论文的解读是：最大长度越大，准确率越高，说明 RoFormer 能处理长文本。这个趋势在表里确实存在——两个 1536 阶段的准确率是 66.8% 和 67.4%，高于 512 阶段的 65.0% 和 66.2%，更高于 128 阶段的 63.4%。

但这不是一个受控实验：每个阶段的步数、batch、数据顺序都不同，阶段 3 和 4 还先把长度降到 256、128，再在阶段 5 升回 1536。准确率的变化不能单独归因于最大长度。更稳妥的说法是：这套分阶段配方能跑通，长长度阶段的表现更好；论文没有做“同一步数、只改长度”的消融。

下游任务是 CAIL2019-SCM，中文法律相似案例匹配，8,964 个三元组，按 6:2:2 切分。任务给三个案件 A、B、C 的事实描述，判断 (A, B) 是否比 (A, C) 更相似。文档大多超过 512 字，正好用来测长文本。

| 模型 | 验证集 | 测试集 |
|---|---|---|
| BERT-512 | 64.13% | 67.77% |
| WoBERT-512 | 64.07% | 68.10% |
| RoFormer-512 | 64.13% | 68.29% |
| RoFormer-1024 | 66.07% | 69.79% |

在 512 长度下，RoFormer 与 WoBERT 基本持平：验证集 64.13 对 64.07，测试集 68.29 对 68.10。把长度放到 1024，RoFormer 的测试集到 69.79，验证集到 66.07。

论文写“比 WoBERT 绝对提升 1.5%”，但 69.79 − 68.10 = 1.69；1.50 对应的是 RoFormer 自己从 512 到 1024 的增量（69.79 − 68.29 = 1.50）。引用时要说清楚是哪一个口径：对 WoBERT 是 +1.69，对自己 512 是 +1.50。

这组实验的边界同样明显：一个中文法律数据集、单次运行、没有方差；+1.5 是长度带来的内部增量，不是对其他模型的全面领先。

![实验证据](images/fig05-evidence.png)

*图 5：WMT 只涨 0.2；GLUE 三胜三负；CAIL 的 +1.5 是 512 到 1024 的内部增量。*

## 13 | 边界：这篇论文没证明什么

把上面的口径收拢，这篇论文有八条边界。

第一，实验规模小。翻译只跑 base，预训练只跑 100k 步，GLUE 只有 6 个任务，中文只有一个数据集；没有 big 模型，没有 scaling 曲线，也没有今天的长上下文评测。

第二，WMT 的 +0.2 很薄。单次运行、没有方差，0.2 BLEU 可能落在噪声里；论文也没有做多种子。

第三，GLUE 是 3 胜 3 负，不是全面领先。QQP 的 +15.2 存在指标口径疑点，BERT 一列又像是直接引用原论文数字；这张表的说服力要打折。

第四，中文长文本的 +1.5 是内部增量。512 长度下 RoFormer 与 WoBERT 几乎持平；1024 长度下的提升没有多种子、没有其他数据集验证。

第五，长期衰减是平均上界，不是逐对单调。实际分数会振荡，softmax 之后仍可能关注远处；这个性质不能被读成“远处一定被忽略”。

第六，“长度灵活”不等于“零样本外推”。论文的灵活性是预训练时可以换最大长度（Table 4 的 512 / 1536），不是训练短、测试长。后来的 PI、NTK-aware、YaRN 都在解决朴素 RoPE 外推变差的问题。

第七，频率表、维度配对、是否只旋转一部分维度，论文都没有做消融。10000 这个 base 是沿用正弦编码的选择，不是这篇论文调出来的最优值。

第八，论文自己承认：为什么收敛更快、为什么长文本更好，都没有完整解释。理论部分证明的是“内积只依赖相对位置”和“长期衰减上界”，不是“所以下游一定更好”。

## 14 | 影响：为什么它成了默认配置

RoPE 后来成了大模型位置编码的默认选项。LLaMA 系列、Qwen、Baichuan、ChatGLM、Mistral、Gemma、DeepSeek 等主流开源模型都采用 RoPE 或其变体；HuggingFace transformers 也内置了 RoFormer。

它流行的原因可以归成四条：

- **无参数**：不需要 L×d 的位置表，模型参数不随最大长度增长；
- **简单**：逐元素乘加，容易写进任何注意力实现；
- **相对**：内积只依赖 n − m，长度变化时行为稳定；
- **兼容线性注意力**：旋转保持可分形式，这是加法式相对位置做不到的。

围绕 RoPE 还长出了一条“长度扩展”的研究线。朴素 RoPE 在训练长度之外直接外推会变差，后面的工作分别从不同角度修补：

- Position Interpolation：把超出训练范围的位置插值回原区间；
- NTK-aware scaling：调大 base，改变高频 / 低频的分布；
- YaRN：对频率做分段缩放，兼顾局部和长程；
- LongRoPE：在更大长度上继续调频率。

工程上还有两个常见变体：只对一部分 head 维度做旋转（GPT-J 的 rotary_dim、GPT-NeoX 的 rotary_pct），以及调大 base（Llama 3 用 500000）。这些都不是原论文的内容，但它们是 RoPE 这个设计的自然延伸。

最后说三个常见误读。

一是把 RoPE 当成“纯相对位置编码”。它给每个 q、k 乘的是绝对位置旋转；只有内积是相对的。这个区别决定了它既能保留绝对位置信息，又能让注意力分数平移不变。

二是把 RoPE 当成“长度外推方案”。原论文只证明了结构上的长度灵活，没有证明零样本外推；外推能力是后来用插值、调频率换来的。

三是把 RoPE 当成“一定比加法好”。论文自己的 WMT 只涨 0.2，GLUE 三胜三负；RoPE 的优势主要在实现简洁、无参数、和线性注意力兼容，而不是在每一个任务上都涨点。

## 15 | 结论：三句话

1. **问题**：绝对位置加到输入，和最大长度绑定；相对位置以成对项进入分数，破坏线性注意力的可分性。
2. **方法**：把 d 维切成 d/2 个二维子空间，对投影后的 q、k 按绝对位置旋转；内积只依赖 n − m，无参数、保范数、可接线性注意力。
3. **证据**：WMT +0.2 BLEU；MLM 收敛更快；GLUE 3/6 更好但口径有疑点；中文长文本 512→1024 内部 +1.5；作者自己承认收敛和长文本优势缺少完整解释。

一句话收束：

**RoPE 的聪明之处不是“更强的位置编码”，而是把位置变成一次旋转：绝对位置写在角度里，相对位置落在内积里，模型参数一个没多。它的实验证据不算强，但方法足够简单、足够通用，最后成了大模型时代的默认配置。**

## 参考文献

1. Su, J., Lu, Y., Pan, S., Murtadha, A., Wen, B., & Liu, Y. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Shaw, P., Uszkoreit, J., & Vaswani, A. Self-Attention with Relative Position Representations. NAACL 2018. arXiv:1803.02155.
4. Dai, Z., et al. Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context. ACL 2019. arXiv:1901.02860.
5. Yang, Z., et al. XLNet: Generalized Autoregressive Pretraining for Language Understanding. NeurIPS 2019. arXiv:1906.08237.
6. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
7. He, P., et al. DeBERTa: Decoding-Enhanced BERT with Disentangled Attention. ICLR 2021. arXiv:2006.03654.
8. Ke, G., He, D., & Liu, T.-Y. Rethinking Positional Encoding in Language Pre-training. ICLR 2021. arXiv:2006.15595.
9. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
10. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. 2018.
11. Radford, A., et al. Language Models are Unsupervised Multitask Learners. 2019.
12. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
13. Clark, K., et al. ELECTRA: Pre-training Text Encoders as Discriminators Rather Than Generators. ICLR 2020. arXiv:2003.10555.
14. Katharopoulos, A., et al. Transformers are RNNs: Fast Autoregressive Transformers with Linear Attention. ICML 2020. arXiv:2006.16236.
15. Choromanski, K., et al. Rethinking Attention with Performers. ICLR 2021. arXiv:2009.14794.
16. Shen, Z., et al. Efficient Attention: Attention with Linear Complexities. WACV 2021.
17. Wang, B., et al. Encoding Word Order in Complex Embeddings. ICLR 2020.
18. Liu, X., et al. Learning to Encode Position for Transformer with Continuous Dynamical Model. ICML 2020.
19. Chen, S., et al. Extending Context Window of Large Language Models via Positional Interpolation. arXiv:2306.15595, 2023.
20. bloc97. NTK-Aware Scaled RoPE allows LLaMA models to have extended context length. 2023.
21. Peng, B., et al. YaRN: Efficient Context Window Extension of Large Language Models. ICLR 2024. arXiv:2309.00071.
22. Ding, Y., et al. LongRoPE: Extending LLM Context Window Beyond 2 Million Tokens. ICML 2024. arXiv:2402.13753.
23. Bojar, O., et al. Findings of the 2014 Workshop on Statistical Machine Translation. WMT 2014.
24. Xiao, C., et al. CAIL2019-SCM: A Dataset of Similar Case Matching in the Legal Domain. 2019.
25. Loshchilov, I., & Hutter, F. Decoupled Weight Decay Regularization. ICLR 2019. arXiv:1711.05101.
26. Sennrich, R., et al. Neural Machine Translation of Rare Words with Subword Units. ACL 2016. arXiv:1508.07909.
27. Ott, M., et al. fairseq: A Fast, Extensible Toolkit for Sequence Modeling. NAACL 2019.
28. Papineni, K., et al. BLEU: a Method for Automatic Evaluation of Machine Translation. ACL 2002.
