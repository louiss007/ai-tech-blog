# Switch Transformer 论文精读：把 MoE 简化成 top-1，参数推到 1.6 万亿

> 逐节拆解 Fedus、Zoph、Shazeer 的 Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity（JMLR 23, 2022；arXiv:2101.03961）
>
> 适合读者：知道 MoE 有“专家”和“路由”，但想知道 top-1 为什么能工作、7 倍加速到底怎么算、1.6T 模型又卡在哪里的人

2021 年 1 月，Google 的 William Fedus、Barret Zoph 和 Noam Shazeer 把 Switch Transformer 提交到 arXiv；2022 年 4 月，JMLR 第 23 卷正式发表。它站在三篇前作上：Shazeer 等 2017 年的稀疏门控 MoE、Shazeer 等 2018 年的 Mesh-TensorFlow、Lepikhin 等 2020 年的 GShard。

这三篇已经把“条件计算”从想法推到能跑：MoE 层放很多专家，每个 token 只激活少数几个；GShard 用 top-2 路由、专家容量、辅助损失和 SPMD 自动分片，把模型推到 600B。但 MoE 始终没有成为主流配方，论文把原因归成三条：实现复杂、通信贵、训练不稳定。

Switch Transformer 的切入点很反直觉：把 top-2 改成 top-1。每个 token 只选一个专家。路由计算减半，每个专家的容量至少减半，dispatch 和 combine 的实现与通信也跟着简化。然后用三项训练技巧把稳定性补上：路由器局部用 float32、初始化缩小 10 倍、专家层加大 dropout。结果是在相同每 token FLOPs 下，预训练速度最高提升 7 倍；在 101 种语言上全面超过 mT5-Base；用数据、模型、专家三种并行拼出 1.6 万亿参数的 Switch-C，相对 T5-XXL 约 4 倍加速。

这篇精读的主线不是“1.6T 有多大”，而是“把稀疏路由的复杂度压到最低之后，参数与计算如何解耦，代价又落在哪里”。按“问题 → 结构 → 稳定性 → 扩展 → 下游 → 并行 → 万亿模型 → 边界 → 影响”展开。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity |
| 作者 | William Fedus、Barret Zoph、Noam Shazeer |
| 机构 | Google |
| 发表 | JMLR 23 (2022) 1–40；arXiv:2101.03961；初版 2021 年 1 月 |
| 问题 | MoE 的容量优势被实现复杂度、跨设备通信和训练不稳定拖住 |
| 方法 | top-1 路由的 Switch 层；容量因子与 token 丢弃；辅助负载均衡损失；选择性精度、缩小初始化、专家 dropout |
| 实验 | C4 预训练、GLUE / SuperGLUE / SQuAD / XSum / ANLI / ARC / 闭卷 QA、mC4 101 语言、蒸馏、万亿参数并行 |
| 关键词 | 混合专家、稀疏激活、top-1 路由、专家并行、负载均衡、蒸馏 |

把论文压成一句话：

**把 Transformer 每隔一层的 FFN 换成 top-1 Switch 层；每个 token 只走一个专家，总参数随专家数增长，每 token FLOPs 基本不变；再用容量因子、辅助损失和三项训练技巧把稳定性补齐。**

三个关键数字：

- **7×**：Switch-Base 64 专家对 T5-Base，在相同每 token FLOPs 和相同计算预算下，预训练速度最高提升 7 倍；步数口径 7.5×，墙钟口径 7×；
- **1.6T**：Switch-C 总参数 1571B，2048 个专家，15 层；每序列前向 FLOPs 890B；
- **101 / 91%**：101 种语言全部超过 mT5-Base；91% 的语言至少 4× 加速；平均 5×。

先提醒三个口径：

- **7× 是“相同每 token FLOPs 下的预训练加速”，不是“少 7 倍计算”。** Switch 的参数更多，只是每个 token 仍然只算一个专家；
- **1.6T 是总参数，不是每 token 激活参数。** 每个 token 只激活 1/2048 的专家；Switch-C 的 FLOPs/seq 只有 890B，低于 T5-XXL 的 6.3T；
- **30% 是“蒸馏保留教师质量增益的比例”，不是“保留 30% 的绝对质量”。** 教师比学生高出的那部分，学生只学到约 30%。

## 01 | 问题：MoE 的三道坎与第四条扩展轴

过去十年，扩大模型规模是最稳的提升路径。Kaplan 等 2020 年的 scaling laws 把这件事量化成幂律：模型参数、数据量、计算预算一起涨，损失平滑下降。但稠密 Transformer 的问题是，参数和每 token 计算绑在一起：模型大一倍，每个 token 的 FLOPs 也大一倍；数据大一倍，训练步数再翻一倍。算力和分布式系统的进步，追不上这两条曲线相乘。

条件计算提出另一条路：让网络的大部分按样本决定激活或不激活。MoE 是其中最能落地的一种。它在 Transformer 里放 N 个专家，每个专家是一个 FFN；路由器给每个 token 打分，只把 token 送到分数最高的 k 个专家。这样，总参数可以随专家数线性增长，而每个 token 的计算只由 k 决定。

这条路已经有过成功。Shazeer 等 2017 年把 MoE 放进 LSTM，在语言建模和翻译上拿到 SOTA；2018 年的 Mesh-TensorFlow 把 MoE 放进 Transformer；GShard 用 top-2 路由和自动分片，把 600B 模型跑到 100 种语言。但论文说，MoE 的广泛采用仍被三件事拖住：

1. **实现复杂。** top-2 要维护两个门控值、两个容量计数、两次派发和两次合并；分布式实现里还有分组、掩码、溢出处理；
2. **通信贵。** 专家分在不同设备上，每个 token 都要跨设备 dispatch 和 combine；专家越多，AllToAll 越重；
3. **训练不稳定。** 路由是离散选择，softmax 在 bfloat16 下容易发散；专家层参数多，微调容易过拟合。

Switch 的设计原则是：**用最简单、计算最便宜的方式最大化 Transformer 的参数数量。** 它把 MoE 的 k 从 2 降到 1，把路由从“选两个再加权”变成“选一个再乘门控值”。这不是为了省一点计算，而是为了让整套系统简单到可以稳定地扩大。

论文把它称为“第四条扩展轴”：在模型宽度、深度、数据量之外，**单独扩大参数数量，而保持每 token FLOPs 不变。** 作者的假设是：参数量本身是一个独立的、重要的扩展维度，不应该和计算量绑死。这个假设不是定理，后面所有实验都是在检验它。

这里先把四本账分开，后面会反复用到：

- **容量**：总参数，决定模型能存多少知识；
- **计算**：每个 token 的浮点运算，决定训练和推理的算力；
- **显存**：参数、优化器状态、激活，决定一张卡能放多少；
- **通信**：专家输入输出跨设备传输，决定集群效率。

Switch 省的是第二本账和一部分第四本账，不是第一本和第三本。总参数随专家数增长，总显存也随专家数增长；它只是让每个 token 的计算不跟着涨。把“稀疏”理解成“参数少”或“显存省”都是误读。

论文在讨论里直接回答了“Switch 更好是不是只因为参数多”：是，而且是设计使然。参数本身是一个有效的扩展轴，但前提是每 token 计算不跟着涨；如果不是这样，就退化成普通的稠密扩展。论文的相关工作覆盖模型并行、流水线并行、Product Key 网络、条件计算、MoE 和注意力稀疏；Switch 只取 MoE 这一支，把“每个 token 选哪个专家”做到最简。

还有一个反直觉点：Shazeer 等 2017 年曾猜测，路由到 k > 1 个专家是必要的，因为路由器需要“比较至少两个专家”才能得到非平凡的梯度；Ramachandran 和 Le 2018 年进一步发现，层数多时低层需要更大的 k。Switch 的结论相反：k = 1 不仅保住了质量，还因为路由计算更少、容量更小、实现更简单而表现更好。这个结论是整篇论文的支点。

## 02 | 结构：一个 token，一个专家

MoE 层的输入是一个 token 表示 x，路由器用矩阵 W_r 产生 logits：

```text
h(x) = W_r · x
p_i(x) = exp(h_i) / Σ_j exp(h_j)
y = Σ_{i∈T} p_i(x) · E_i(x),  T = top-k(p(x))
```

Switch 把 k 设为 1：

```text
i = argmax p(x)
y = p_i(x) · E_i(x)
```

也就是说，每个 token 只经过一个专家，输出再乘上这个专家的门控概率。论文在 Transformer 里每隔一层，把 FFN 换成一个 Switch 层：注意力层、LayerNorm、残差都保持不变，只有 FFN 被替换成专家池。专家分片到不同设备，其他层复制到每张设备。这样，总参数随专家数增长，每张卡的显存和计算却基本不变。

![Switch 层与 top-1 路由](images/fig01-switch-routing.png)

*图 1：左：标准 Transformer 块；右：把 FFN 换成 Switch 层，两个 token 分别路由到不同专家，输出乘以门控值。注意力层和残差不变。*

top-1 带来三个直接好处：

1. **路由计算减少。** 每个 token 只算一个专家的门控，而不是两个；
2. **专家容量至少减半。** top-2 时每个 token 要占两个专家的容量，top-1 只占一个；
3. **实现和通信简化。** 只需要一次 dispatch、一次 combine，跨设备张量少了一半。

但 top-1 也有一个硬问题：**负载不可能天然均衡。** 如果路由器总把 token 送给少数专家，这些专家会溢出，其余专家训练不足。Switch 用两个机制处理：硬容量和软损失。

**硬容量（expert capacity）。** 每个专家能处理的 token 数有一个固定上限：

```text
expert_capacity =
    (tokens_per_batch / num_experts)
    × capacity_factor
```

容量因子大于 1.0 时，每个专家多留一些缓冲，减少溢出。如果某个专家收到的 token 超过容量，多出来的 token 不经过这个专家，直接通过残差连接传到下一层。这就是 token dropping。论文说，在辅助损失足够强时，丢弃率通常低于 1%，而且没有观察到丢弃率随专家数增长。容量因子越大，溢出越少，但计算和通信越浪费；容量因子越小，越省显存和带宽，但越容易丢 token。

![容量因子与 token 溢出](images/fig02-capacity.png)

*图 2：左：路由器给每个 token 打分，按 top-1 派发；右：容量因子 1.0 与 1.5 的对比，溢出 token 走残差。容量因子越大，缓冲越多，浪费也越多。*

**软损失（auxiliary load balancing loss）。** 论文沿用 Shazeer 等 2018 年和 GShard 的做法，给每个 Switch 层加一个辅助损失：

```text
loss_aux = α · N · Σ_{i=1}^{N} f_i · P_i
f_i = (1/T) Σ_{x∈B} 1{argmax p(x) = i}
P_i = (1/T) Σ_{x∈B} p_i(x)
```

f_i 是实际派给专家 i 的 token 比例，P_i 是路由器分给专家 i 的概率质量比例。理想情况下两者都等于 1/N。f_i 来自 argmax，不可微；P_i 可微，所以用 P_i 把梯度传回路由器。乘上 N 是为了让损失在不同专家数下保持同一量级：均匀时 Σ f_i·P_i = N · (1/N)² = 1/N，再乘 N 就回到 1。α 在全文取 10⁻²；作者从 10⁻¹ 扫到 10⁻⁵，发现 10⁻² 既能较快均衡，又不会压过主交叉熵。

附录 F 的伪代码把路由拆成一条很短的流水线：router logits 加噪声 → 转 float32 → softmax → top-1 → one-hot mask → 对 token 维 cumsum 得到每个专家内的位置 → 用容量截断 mask → 生成 combine 和 dispatch 张量。combine 张量同时携带门控值和容量位置，dispatch 是它的二值版本；专家计算后，再用 combine 做加权求和。

这里要克制两点。第一，辅助损失只是软约束，不保证真正的均匀；它通过 P_i 影响路由器，但 f_i 本身不可微。第二，容量是硬约束，溢出 token 这一层不经过专家，只靠残差；论文没有量化这种信息丢失对质量的影响，只说丢弃率低。

有了 top-1、容量和辅助损失，Switch 层就可以和 MoE、稠密模型做头对头比较。Table 1 用 128 个专家、每隔一层 FFN，所有模型在同样 32 张 TPUv3 上训练同样的步数：

| 模型（容量因子） | 质量 @100k（负对数困惑度） | 到 −1.50 的时间（小时） |
|---|---|---|
| T5-Base | −1.731 | 未达到 |
| T5-Large | −1.550 | 131.1 |
| MoE-Base（2.0） | −1.547 | 68.7 |
| Switch-Base（2.0） | −1.554 | 72.8 |
| MoE-Base（1.25） | −1.559 | 80.7 |
| Switch-Base（1.25） | −1.553 | 65.0 |
| MoE-Base（1.0） | −1.572 | 80.1 |
| Switch-Base（1.0） | −1.561 | 62.8 |
| Switch-Base+（1.0） | −1.534 | 67.6 |

速度上，T5-Base 是 1600 examples/s，T5-Large 470，MoE-Base 在 2.0 / 1.25 / 1.0 容量因子下分别是 840 / 790 / 860，Switch-Base 是 860 / 910 / 1000，Switch-Base+ 是 780。Switch-Base+ 是把 hidden size 从 768 加到 896，把到阈值的时间拉到和 MoE 相近（67.6 小时），再比质量。

论文从这张表里提了三点：

1. **在速度-质量平面上，Switch 整体优于调好的稠密模型；与 MoE 比，优势集中在低容量因子。** 容量因子 1.0 和 1.25 时，Switch 到阈值更快、质量也略好；2.0 时 MoE 的质量略好（−1.547 对 −1.554）、到阈值略快（68.7 对 72.8 小时），但 Switch 的吞吐更高（860 对 840 examples/s）；
2. **Switch 的计算足迹比 MoE 小。** 如果把 Switch 加宽到与 MoE 同时间（Switch-Base+，hidden 768→896），它的质量更好（−1.534 对 MoE 的 −1.547）；
3. **容量因子越低，Switch 的优势越明显。** 1.0 和 1.25 是显存紧张时更现实的设置，Switch 在这两个点上领先。

这张表里还有一个反例：MoE-Base 从容量因子 2.0 降到 1.25，速度反而从 840 降到 790。论文把它归因于实现细节，而不是算法本身。这提醒我们：MoE 的“速度”不只由 FLOPs 决定，调度、掩码、通信实现都会影响最终数字。

## 03 | 稳定训练：三个不性感的补丁

稀疏专家模型的训练比稠密模型更容易不稳定。原因有两个：每一层都有硬切换（routing）决策；bfloat16 在路由器 softmax 里容易放大数值误差。论文给了三个补丁，单独看都不“性感”，但缺一个可能就训不起来。

**第一，选择性精度（selective precision）。** 路由器函数接收 token，产生 dispatch 和 combine 张量。作者只把路由器内部的输入和 logits 转成 float32，在设备本地算 softmax 和 top-1；产生的 dispatch / combine 张量在函数结束时转回 bfloat16。这样，float32 不会进入 AllToAll 通信，既拿到数值稳定性，又不付 float32 跨设备传输的代价。

| 精度 | 质量（负对数困惑度） | 速度（examples/s） |
|---|---|---|
| float32 | −1.718 | 1160 |
| bfloat16 | −3.780（发散） | 1390 |
| 选择性精度 | −1.716 | 1390 |

Table 2 是 32 专家模型在训练早期的固定步数测量。纯 bfloat16 直接发散到 −3.780；选择性精度的质量和 float32 几乎一样（−1.716 对 −1.718），速度却和 bfloat16 一样（1390）。这是整篇论文里性价比最高的一个补丁。

**第二，缩小初始化。** 作者用截断正态分布初始化权重，均值 0，标准差为 √(s/n)，s 是缩放超参，n 是输入单元数。默认 Transformer 用 s = 1.0；Switch 建议把它缩小 10 倍，即 s = 0.1。Table 3 是 32 专家模型训练 3.5k 步、3 个随机种子的结果：

| 初始化 | 平均质量（负对数困惑度） | 质量标准差 |
|---|---|---|
| 0.1× | −2.72 | 0.01 |
| 1.0× | −3.60 | 0.68 |

平均质量从 −3.60 改善到 −2.72，标准差从 0.68 降到 0.01。更重要的是，这套初始化从 223M 的基线一直用到超过 1T 的模型都有效。作者没有给出理论解释，只说是“经验上非常有效”。

**第三，专家 dropout。** Switch 的参数比同 FLOPs 的稠密模型多得多，在小下游任务上更容易过拟合。T5 微调时每层都用 dropout；Switch 的做法是：非专家层保持较小的 dropout（0.1），只在专家 FFN 内部加大 dropout（0.4）。Table 4 是在 34B token 的 C4 上预训练后微调的结果：

| 配置 | GLUE | SuperGLUE |
|---|---|---|
| T5-Base（d=0.1） | 82.9 | 72.4 |
| Switch-Base（d=0.1） | 84.7 | 73.0 |
| Switch-Base（d=0.2） | 84.4 | 73.2 |
| Switch-Base（d=0.3） | 83.9 | 70.7 |
| Switch-Base（d=0.1, ed=0.4） | 85.2 | 73.0 |

把所有层的 dropout 都加到 0.3，反而变差（83.9 / 70.7）；只在专家层加到 0.4，GLUE 升到 85.2，SuperGLUE 保持 73.0，CNNDM 从 19.1 升到 19.6，SQuAD 保持 83.7。这个结论很具体：**正则化要加在参数最多的专家层，而不是平均撒在所有层。**

附录里还有两个探索性结果。路由探索方面，论文比较了 argmax、从 softmax 采样、输入 dropout、输入 jitter 四种策略，质量分别是 −1.471、−1.570、−1.480、−1.468，input jitter 最好；训练时给 router logits 加一个 1±ε 的均匀噪声，增加路由探索。Switch attention 方面，把产生 Q/K/V 的权重矩阵也换成 Switch 层，在 float32 下有质量提升（100k 步 −1.524 对 −1.548），但 bfloat16 下会发散，所以没有进入最终模型。这两个结果说明：路由的随机性和专家层的放置都还有探索空间，但稳定性是硬约束。

三个补丁合起来，才让“大稀疏模型 + bfloat16 + 微调”这条链路可复现。论文没有把它们包装成算法创新，但它们是 Switch 能规模化的前提。

## 04 | 扩展：同样的 FLOPs，7 倍速度

预训练数据是 C4，超过 180B 个目标 token。预训练目标是 T5 式的掩码语言建模：随机丢弃 15% 的 token，用 sentinel 替换，模型预测被 mask 的部分；评价指标是负对数困惑度（nats）。论文刻意选择一个“既不受计算预算限制、也不受数据限制”的区间，训练到收益递减为止。这样，观察到的差异主要来自架构，而不是数据重复或训练不足。

论文说，**专家数是扩展效率最高的维度。** 增加专家数时，每个 token 仍然只选一个专家，所以每 token FLOPs 近似不变；路由器要在更多专家上算 softmax，成本是 O(d_model × 专家数)，但相对于 FFN 的矩阵乘很小。增加 d_model 或 d_ff 则会同时增加参数和 FLOPs，最终被单卡显存卡住。

![专家数与样本效率](images/fig03-scaling.png)

*图 3：左：固定每 token FLOPs，参数从 223M 的 T5-Base 逐级加倍到 14.7B 的 256 专家，测试损失持续下降；右：负对数困惑度随训练步数下降，专家越多，样本效率越高。*

Figure 4 的左图把专家数从 2 一路加倍到 256，总参数从 223M 到 14.7B，测试损失从 6.0 降到 4.8。所有点都在相同的计算预算下得到。右图是样本效率：Switch-Base 64 专家在 60k 步达到 T5-Base 在 450k 步的质量，按步数算是 7.5× 加速。

但步数加速不等于墙钟加速。Switch 多了跨设备通信和路由计算，所以论文又按时间画了一张图：

![墙钟时间上的加速](images/fig04-speedup.png)

*图 4：固定计算预算和训练时间，Switch-Base 64 专家用约七分之一的时间达到 T5-Base 的困惑度；对 T5-Large 仍有约 2.5× 加速，尽管 T5-Large 每 token 多用 3.5× FLOPs。*

在 32 张 TPUv3 上，Switch-Base 64 专家用约七分之一的时间达到与 T5-Base 相近的困惑度，这就是摘要里的 7×。更有意思的是和更大的稠密模型比：T5-Large 每 token 多用 3.5× FLOPs，Switch-Base 仍然样本效率更高，墙钟约 2.5× 加速。论文随后设计了与 T5-Large FLOP-matched 的 Switch-Large，继续验证这条轴。

这一节还有两个容易被忽略的边界：

- **收益递减。** 专家数不是越多越好。Figure 4 的曲线在专家数很大时逐渐变平；这也引出了第 5 节的“数据、模型、专家”三种并行组合。
- **小规模也有效。** 附录 D 显示，2、4、8 个专家都能超过 T5-Base；论文通常建议“每个核心放一个专家”。没有超级计算机的读者，也可以用 2 个专家起步。

换句话说，7× 不是“任何设置下都 7×”。它是“在固定每 token FLOPs、固定计算预算、64 个专家、这套实现”下的最好结果。专家数、容量因子、互联带宽、实现优化都会改变这个数字。

## 05 | 下游：微调、蒸馏、101 种语言

预训练困惑度只是上游指标。论文用三类下游实验验证这些增益是否能落地。

### 微调：大多数任务有提升，ARC 是例外

微调协议是：预训练 550k 步，每批 2²⁰（1,048,576）个 token，合计 576B token；微调每批 1M token，训练 16k 步；每 200 步在验证集上评估一次，报告峰值。非专家层 dropout 0.1，专家层 0.4。

| 任务 | Base：T5 → Switch | Large：T5 → Switch |
|---|---|---|
| GLUE | 84.3 → 86.7（+2.4） | 87.8 → 88.5（+0.7） |
| SQuAD | 85.5 → 87.2（+1.7） | 88.1 → 88.6（+0.5） |
| SGLUE | 75.1 → 79.5（+4.4） | 82.7 → 84.7（+2.0） |
| WG XL | 66.6 → 73.3（+6.7） | 79.1 → 83.0（+3.9） |
| XSum | 18.7 → 20.3（+1.6） | 20.9 → 22.3（+1.4） |
| ANLI R3 | 51.8 → 54.0（+2.2） | 56.6 → 58.6（+2.0） |
| ARC Easy | 56.7 → 61.3（+4.6） | 68.8 → 66.0（−2.8） |
| ARC-Chal. | 35.5 → 32.8（−2.7） | 35.5 → 35.5（0） |
| 闭卷 WebQA | 26.6 → 27.4（+0.8） | 27.7 → 31.3（+3.6） |
| 闭卷 NQA | 25.8 → 26.8（+1.0） | 27.6 → 29.5（+1.9） |
| 闭卷 TQA | 24.5 → 30.7（+6.2） | 29.5 → 36.9（+7.4） |

*注：SGLUE = SuperGLUE；WG XL = Winogrande XL；NQA / TQA = NaturalQA / TriviaQA；闭卷 = closed-book。*

大多数任务有提升，SuperGLUE、Winogrande、TriviaQA 的增益尤其明显。但 ARC 是例外：Base 上 T5 在 Challenge 集更好（35.5 对 32.8），Large 上 T5 在 Easy 集更好（68.8 对 66.0）。论文没有回避这一点，只说“ARC 是唯一没有观察到增益的任务”。这提醒我们：**稀疏专家的增益不是所有任务都均匀；推理类任务可能更挑剔。**

### 蒸馏：把 30% 的增益塞进 1/20 的参数

万亿参数模型没法直接部署。论文研究把大的稀疏教师蒸馏成小的稠密学生。两个技巧最有效：

1. **用教师的非专家权初始化学生。** 因为 Switch 和 T5 是 FLOP-matched 的，非专家层维度相同，可以直接把训练好的注意力、LayerNorm、embedding 权重搬过去；
2. **混合硬标签和软标签。** 最终损失用 0.25 的教师概率 + 0.75 的 ground truth，比纯软标签或纯硬标签都好。

| 蒸馏技术 | 参数 | 质量（保留教师增益） |
|---|---|---|
| T5-Base（学生基线） | 223M | −1.636 |
| Switch-Base（教师） | 3,800M | −1.444 |
| 普通蒸馏 | 223M | 3%（−1.631） |
| + 非专家权重初始化 | 223M | 20%（−1.598） |
| + 0.75 硬标签 / 0.25 软标签 | 223M | 29%（−1.580） |
| 仅初始化、不蒸馏 | 223M | −1.639 |

这里的“保留教师增益”定义是：学生相对 T5-Base 的提升，占教师相对 T5-Base 的提升的比例。100% 表示学生追平教师。29% 不是“学生有教师 29% 的质量”，而是“教师比学生多出来的那部分质量，学生学到了 29%”。

在压缩率上，论文把 1.1B 到 14.7B 的稀疏教师都蒸到 223M：

| 教师总参数 | 压缩率 | 保留教师增益 |
|---|---|---|
| 1.1B | 82% | 37% |
| 2.0B | 90% | 32% |
| 3.8B | 95% | 30% |
| 7.4B | 97% | 27% |
| 14.7B | 99% | 28% |

压缩 99% 时仍能保留 28% 的教师增益。论文还蒸了一个在 SuperGLUE 上微调过的 7.4B Switch-Base：教师 81.3，学生 T5-Base 74.6，蒸馏后 76.6，保留约 30%，压缩 97%。这说明稀疏模型不仅能预训练，也能作为下游任务的教师。

### 多语言：101 种语言全部提升

最后一个下游实验是 mC4 上的 101 种语言预训练。由于某些语言有多个书写变体，实际混合了 107 个任务。论文训练 1M 步，比较 FLOP-matched 的 mSwitch-Base 和 mT5-Base：

- 101 种语言的最终负对数困惑度全部改善；
- 相对 mT5-Base 的平均步数加速是 5×；
- 91% 的语言至少 4× 加速。

这个结果比单语实验更有说服力：多语言是天然的多任务，一个模型可以共享大部分参数。但要注意，这里衡量的是预训练困惑度，不是每种语言的下游任务；论文没有进一步分析专家是否按语言专业化，也没有给出 101 种语言各自的微调结果。

## 06 | 三种并行：数据、模型、专家

要理解 1.6T 怎么训，先要理解 Switch 如何把三种并行拼在一起。论文用 FFN 作为例子：批大小 B、隐藏维 d_model；输入 x 和输出 y 都是 [B, d_model]，中间 h 是 [B, d_ff]；h = xW_in，y = ReLU(h)W_out；W_in 是 [d_model, d_ff]，W_out 是 [d_ff, d_model]。

符号先列清楚：

| 符号 | 含义 |
|---|---|
| B | 批里的 token 数 |
| N | 总核心数 |
| n | 数据并行的切分数 |
| m | 模型并行的切分数 |
| E | Switch 层的专家数 |
| C | 每个专家的容量（能处理的 token 数） |

总核心数 N = n × m。五种切法：

**1. 数据并行（n = N, m = 1）。** 每张卡拿 B/N 个 token，持有完整权重。前向和反向都不通信，只有在整个 step 结束时对梯度做一次 AllReduce。这是最常见的训练方式。

**2. 模型并行（n = 1, m = N）。** 每张卡拿完整的 B 个 token，持有 d_ff / N 的权重和中间激活。因为 d_ff 被切开，每次前向和反向都要把 [B, d_model] 的张量做 AllReduce，把部分和加起来。通信从“每步一次”变成“每层两次”。

**3. 模型 + 数据并行（N = n × m）。** 每张卡拿 B/n 个 token、d_ff/m 的权重和激活；每次前向反向通信 [B/n, d_model]。T5 和 GPT-3 的大模型都用这种组合。

**4. 专家 + 数据并行。** 所有核心都放在数据维 n 上，n 同时等于专家数。每张卡本地算路由器，得到一个 [n, B/n, E, C] 的二值 dispatch 矩阵；用 einsum 把 token 聚到专家：

```text
expert_inputs = einsum(
    [n, B/n, d_model],
    [n, B/n, E, C],
    dim=[B/n]
) -> [n, E, C, d_model]
```

然后做一次 AllToAll，把“按核心切”变成“按专家切”。每个专家处理 C 个 token，算完再做一次 AllToAll 把输出送回原来的核心，用 combine 张量乘上门控值并求和。通信量是 E × C × d_model 的 bfloat16 张量，前向一次、反向一次。

**5. 专家 + 模型 + 数据并行。** 当 d_ff 继续增大，单卡显存放不下，就必须增加 m；但 N 固定，m 增大意味着 n 减小，批大小也得减小（为了保持每卡 token 数不变）。这时同时有路由的 AllToAll 和模型并行的 AllReduce，FLOPs、通信、显存的平衡只能靠实验找。

![五种并行切法](images/fig05-parallelism.png)

*图 5：16 个核心上的五种切法。上排是权重怎么分，下排是数据怎么分；专家并行把不同专家放到不同核心，代价是每次前向反向的 AllToAll。*

这张图里最关键的一行是“专家 + 数据并行”：总参数随核心数（专家数）增长，但每张卡的权重和激活保持固定。**这就是“用设备数换参数量”的具体机制。** 代价是 AllToAll：专家越多，跨设备交换的 token 越多；如果互联带宽不够，计算会被通信拖住。论文建议“每个核心一个专家”，就是为了让通信模式简单、可预测。

## 07 | 万亿参数：Switch-XXL 与 Switch-C 的两本账

把三种并行拼起来，论文设计了两个大模型：Switch-XXL 和 Switch-C。它们的参数、FLOPs 和结构如下：

| 模型 | 参数 / 每序列 FLOPs | 结构 |
|---|---|---|
| T5-Base | 0.2B / 124B | 稠密，12 层，d_model 768 |
| T5-Large | 0.7B / 425B | 稠密，24 层，d_model 1024 |
| T5-XXL | 11B / 6.3T | 稠密，24 层，d_model 4096 |
| Switch-Base | 7B / 124B | 128 专家，12 层，d_model 768 |
| Switch-Large | 26B / 425B | 128 专家，24 层，d_model 1024 |
| Switch-XXL | 395B / 6.3T | 64 专家，24 层，d_model 4096 |
| Switch-C | 1571B / 890B | 2048 专家，15 层，d_model 2080 |

读这张表要注意两件事。第一，Switch-Base、Switch-Large、Switch-XXL 都是 FLOP-matched：每序列 FLOPs 分别等于 T5-Base、T5-Large、T5-XXL，但参数多约 35 到 37 倍。第二，Switch-C 不是 FLOP-matched：它的每序列 FLOPs 只有 890B，远低于 T5-XXL 的 6.3T，但总参数有 1.571T。它是“用极多专家换容量、用 top-1 把每 token 计算压住”的极端版本。

并行方式也不同：Switch-XXL 与 T5-XXL FLOP-matched，要用模型并行来承载 6.3T FLOPs/seq 的计算；Switch-C 只用专家并行、不用模型并行，所以 d_model、层数、头数都比 T5-XXL 小，靠 2048 个专家把总参数撑到 1.571T。

预训练质量（C4，负对数困惑度，越高越好）：

| 模型 | @250k 步 | @500k 步 |
|---|---|---|
| T5-Base | −1.599 | −1.556 |
| T5-Large | −1.402 | −1.350 |
| T5-XXL | −1.147 | −1.095 |
| Switch-Base | −1.370 | −1.306 |
| Switch-Large | −1.248 | −1.177 |
| Switch-XXL | −1.086 | −1.008 |
| Switch-C | −1.096 | −1.043 |

在 250k 步，Switch-XXL 比 T5-XXL 好 0.061，Switch-C 好约 0.051；到 500k 步，Switch-XXL 领先 0.087。论文用“T5-XXL 多训 250k 步只提升 0.052”来强调这个差距：Switch 在更短的时间里达到了 T5-XXL 需要更长时间才能达到的质量。论文还提醒，T5-XXL 用的 C4 版本更容易（包含重复片段），所以 0.061 是下界，真实差距可能更大。

摘要里的“4× 加速”指的是 Switch-C：在相同计算预算下，它达到固定困惑度的速度约为 T5-XXL 的 4 倍。这个数字要和参数账一起看：Switch-C 的总参数是 T5-XXL 的约 143 倍，但每序列 FLOPs 只有其约 1/7；它不是“用更多计算换质量”，而是“用更多参数、更少每 token 计算换质量”。

但万亿参数不是没有代价。论文明确报告了两个稳定性问题：

- **Switch-C（1.6T、2048 专家）没有观察到训练不稳定；**
- **Switch-XXL（395B、64 专家、每序列 6.3T FLOPs）有时不稳定。** 它在每步质量上更好，但论文没有把它预训练满 1M 步。

这和直觉相反：参数更多的 Switch-C 反而更稳，计算更重的 Switch-XXL 更不稳。论文没有给出完整解释，只把它列为未来工作。这说明“稀疏模型的稳定性”不是随参数量单调变化的，路由层数、专家数、精度、容量因子都可能参与。

下游微调是初步结果。Switch-XXL 只预训练了 503B token，约为 T5-XXL 所用数据的一半，然后做多任务训练：

| 任务 | Switch-XXL | 对照 |
|---|---|---|
| SQuAD | 89.7 | SOTA 91.3 |
| SuperGLUE | 87.5 | T5 89.3；SOTA 90.0 |
| ANLI | 65.7 | 此前 SOTA 49.4 |
| 闭卷 NaturalQA | 34.4 | 此前最好 32.8 |
| 闭卷 WebQA | 41.0 | 此前最好 37.2 |
| 闭卷 TriviaQA | 47.5 | 此前最好 42.9 |

知识类任务（闭卷 QA）的增益很明显，ANLI 也大幅超过此前 SOTA；但 SQuAD 和 SuperGLUE 还没有追上 SOTA。论文的判断是：**上游困惑度的增益，目前更好地传导到知识类任务，而不是推理类任务。**

更值得注意的是一个异常：Switch-C 在 C4 上的困惑度和 Switch-XXL 接近，但 SQuAD 只有 87.7，低于 Switch-XXL 的 89.6。Switch-XXL 每 token 的 FLOPs 远高于 Switch-C（6.3T 对 890B），总参数却只有其约 1/4（395B 对 1.571T）。论文承认，微调质量、每 token FLOPs、参数数量之间的关系还没有被理解。这是整篇论文最重要的“未解问题”之一：**预训练困惑度不是下游能力的充分统计量。**

附录 E 进一步看了上游-下游相关性：SuperGLUE 与 C4 困惑度大致线性相关，但在固定困惑度下，稠密模型在大规模区间往往更好；TriviaQA 上 Switch 可能遵循更好的 scaling 关系。作者说这些观察需要更多统计才能确认。

## 08 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **7× 是预训练加速，不是计算节省。** 它在相同每 token FLOPs 下测得；Switch 的参数更多，总显存和总通信也更大。不要把它读成“少 7 倍算力”。
2. **1.6T 是总参数，不是激活参数。** 每个 token 只走 1/2048 的专家；Switch-C 的每序列 FLOPs 是 890B，低于 T5-XXL 的 6.3T。
3. **4× 对 T5-XXL 是 Switch-C 的结果。** 它用相同总计算预算达到固定困惑度；不是所有 Switch 模型都 4×，也不是下游任务都 4×。
4. **30% 是教师增益的保留比例。** 蒸馏压缩 99% 时保留 28%；这不是“学生达到教师 30% 的质量”。
5. **下游增益不均匀。** ARC 是明确的反例；大模型在 SQuAD / SuperGLUE 上还没有追平 SOTA；推理类任务比知识类任务更难迁移。
6. **最大模型有未解异常。** Switch-C 的 SQuAD 低于更小的 Switch-XXL；上游困惑度和下游质量的关系不是单调的。
7. **top-1 不是普适定理。** 它在 T5、C4、这套容量和辅助损失下工作；换数据、换任务、换专家粒度，可能需要 top-2 或更复杂的路由。
8. **负载均衡是软约束。** 辅助损失通过可微的 P_i 影响路由器，f_i 不可微；α = 10⁻² 是扫出来的，不保证所有设置都最优。
9. **token 丢弃是真实存在的。** 论文说通常低于 1%，但没有量化丢弃对质量的影响；容量因子越小，丢得越多。No-Token-Left-Behind 的重路由方案没有带来经验收益。
10. **稳定性依赖一整套配方。** 选择性精度、0.1× 初始化、专家 dropout 缺一不可；纯 bfloat16 会发散；Switch-XXL 仍有时不稳。
11. **通信是主要成本。** 专家并行的 AllToAll 每次前向反向都要做；专家越多、互联越慢，加速越难兑现。论文建议每个核心一个专家，是为了控制通信模式。
12. **推理没有单独优化。** 解码时每个 token、每个 Switch 层都要 dispatch / combine；论文没有给推理延迟或吞吐的系统分析。部署主要靠蒸馏。
13. **路由的可解释性没有分析。** 专家是否按语言、句法、语义专业化，论文没有探针；我们只知道路由有效，不知道它学到了什么。
14. **数据和模态有限。** 预训练是 C4 和 mC4，任务以英语 NLU / 生成和多语言预训练为主；没有图像、语音、多模态。
15. **“参数是独立扩展轴”是经验假设。** 论文用大量实验支持它，但没有证明它在所有数据规模、所有模型形状下都成立。
16. **评估口径是验证集峰值。** 微调报告的是每 200 步验证集上的峰值，不是测试集；大模型微调还用 1M 的批大小。跨论文比较时要注意这些设置。

## 09 | 影响：从 Switch 到 GLaM、ST-MoE、DeepSeek

Switch 的长期价值，不是“1.6T”这个数字，而是它把 MoE 的工程门槛降了一档。它留下的配方大致是：

- **top-1 / top-k 路由**：每个 token 选一个或少数专家，参数量与每 token 计算解耦；
- **capacity factor**：用固定容量和 token dropping 控制负载，容量因子成为后续 MoE 的标准超参；
- **aux load balancing loss**：用可微的概率质量做软均衡；
- **专家 dropout**：在参数最多的专家层加正则；
- **selective precision**：只在高风险的路由器局部用 float32；
- **蒸馏**：把稀疏教师压成稠密学生，解决部署；
- **专家并行**：用 AllToAll 把专家分到不同设备，总参数随设备数增长。

后续路线大致是：

| 模型 | 关键变化 | 规模 |
|---|---|---|
| GShard（2020） | top-2 + 容量 + 辅助损失 + SPMD | 600B |
| Switch（2021） | 简化成 top-1，降低通信和实现复杂度 | 1.6T |
| GLaM（2022） | 每 token 激活更少，强调能效 | 1.2T 总 / 97B 激活 |
| ST-MoE（2022） | router z-loss，提升稳定性与可迁移性 | 269B |
| DeepSeekMoE（2024） | 细粒度专家 + 共享专家 | 16B / 145B |
| DeepSeek-V3（2024） | aux-loss-free 均衡、FP8、MTP | 671B 总 / 37B 激活 |

![从 GShard 到 Switch 及后续](images/fig06-lineage.png)

*图 6：Switch 把 GShard 的 top-2 简化成 top-1，后续路线沿着“更细的专家、更稳的均衡、更低的精度、更大的总参数”继续演化。*

几条具体的继承关系：

- **top-1 vs top-2**：Switch 证明 k = 1 可以工作，把路由和通信成本砍半；后续 GLaM、DeepSeek 等又回到 top-k，但目的不同：它们用更细的专家和更大的 k 来增加激活参数；
- **aux loss**：Switch 沿用 GShard 的软均衡；ST-MoE 加 router z-loss 稳定路由；DeepSeek-V3 用 aux-loss-free 的偏置调整，把均衡从损失里拿出来；
- **capacity factor**：Switch 把它做成标准乘子；后续系统根据显存和带宽动态调容量，token dropping 仍然是吞吐和质量的折中；
- **selective precision**：Switch 的“路由器局部 float32”成为大模型混合精度的常见做法；后续进一步走到 FP8，但“高风险算子单独提精度”的思路没变；
- **蒸馏**：Switch 证明稀疏教师可以教稠密学生；后续的稀疏模型部署仍然绕不开蒸馏或专家裁剪；
- **专家并行**：Switch 的 AllToAll dispatch / combine 是今天 MoE 训练系统的核心；DeepSeek-V3 的 EP、DP、PP 组合，本质上是在同一张并行图上继续优化。

如果只记一件事：**Switch 的贡献不是发明了 MoE，而是把 MoE 的“路由”简化到足够便宜，让参数量的扩展重新变得划算。** 这条路后来被 GLaM、ST-MoE、DeepSeek 继续推进，但“top-1 + 容量 + 辅助损失 + 稳定性配方”仍然是理解现代 MoE 的起点。

## 10 | 三句话结论

1. **结构**：把 Transformer 每隔一层的 FFN 换成 top-1 Switch 层；每个 token 只走一个专家，专家分片到不同设备，总参数随专家数增长，每 token FLOPs 基本不变。
2. **训练**：容量因子 + 辅助负载均衡损失 + 选择性精度 + 0.1× 初始化 + 专家 dropout，把稀疏路由的稳定性补齐；在相同每 token FLOPs 下，预训练最高 7× 加速；Switch-C 用 1.571T 总参数，在相同总计算预算下相对 T5-XXL 约 4× 加速。
3. **证据与边界**：101 种语言全部超过 mT5-Base，蒸馏可保留约 30% 的教师增益；但下游增益不均匀，最大模型有未解异常，通信和显存随专家数增长。稀疏不是免费，Switch 只是把账算得更清楚。

## 参考文献

1. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–40. arXiv:2101.03961.
2. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
3. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
4. Shazeer, N., Cheng, Y., Parmar, N., Tran, D., Vaswani, A., Koanantakool, P., Hawkins, P., Lee, H., Hong, M., Young, C., et al. 2018. Mesh-TensorFlow: Deep Learning for Supercomputers. NeurIPS. arXiv:1811.02084.
5. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., and Polosukhin, I. 2017. Attention Is All You Need. NeurIPS. arXiv:1706.03762.
6. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. 2020. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21:1–67. arXiv:1910.10683.
7. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
8. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. 2020. Language Models are Few-Shot Learners. NeurIPS. arXiv:2005.14165.
9. Xue, L., Constant, N., Roberts, A., Kale, M., Al-Rfou, R., Siddhant, A., Barua, A., and Raffel, C. 2021. mT5: A Massively Multilingual Pre-trained Text-to-Text Transformer. NAACL. arXiv:2010.11934.
10. Hinton, G., Vinyals, O., and Dean, J. 2015. Distilling the Knowledge in a Neural Network. arXiv:1503.02531.
11. Sanh, V., Debut, L., Chaumond, J., and Wolf, T. 2019. DistilBERT, a Distilled Version of BERT: Smaller, Faster, Cheaper and Lighter. arXiv:1910.01108.
12. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
13. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
14. Dai, D., Deng, C., Zhao, C., Xu, R. X., Gao, H., Chen, D., Li, J., Zeng, W., Yu, X., Wu, Y., et al. 2024. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066.
15. DeepSeek-AI. 2024. DeepSeek-V3 Technical Report. arXiv:2412.19437.
16. Ramachandran, P., and Le, Q. V. 2018. Diversity and Depth in Per-Example Routing Models. arXiv:1811.10741.
17. Micikevicius, P., Narang, S., Alben, J., Diamos, G., Elsen, E., Garcia, D., Ginsburg, B., Houston, M., Kuchaiev, O., Venkatesh, G., and Wu, H. 2018. Mixed Precision Training. ICLR. arXiv:1710.03740.
18. Wang, S., and Kanwar, P. 2019. BFloat16: The Secret to High Performance on Cloud TPUs. Google Cloud Blog.
