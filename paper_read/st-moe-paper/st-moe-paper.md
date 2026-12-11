# ST-MoE 论文精读：让稀疏专家模型既训得稳、又迁得动

> 逐节拆解 Zoph、Bello 等人的 ST-MoE: Designing Stable and Transferable Sparse Expert Models（arXiv:2202.08906，2022）
>
> 适合读者：知道 MoE 有“专家”和“路由”，但想知道稀疏模型为什么训练会发散、微调为什么掉点、269B 模型又凭什么拿到 SOTA 的人

2022 年 2 月，Google Brain 的 Barret Zoph、Irwan Bello、Sameer Kumar、Nan Du、Yanping Huang、Jeff Dean、Noam Shazeer 和 William Fedus 把 ST-MoE 提交到 arXiv，4 月更新了第二版。ST 是 Stable and Transferable：稳定、可迁移。

这篇论文站在 Switch Transformer 的延长线上。Switch 证明了稀疏专家模型可以把总参数推到 1.6 万亿，在相同每 token FLOPs 下拿到最高 7 倍的预训练加速。但它也留下了两个难堪的结果：1.6T 的 Switch-C 在 SuperGLUE 等微调任务上落后于更小的稠密模型；Switch-XXL 参数少一些、计算重得多，质量上去了，训练却会不稳定。更早的 MoE 工作也观察到类似现象：预训练困惑度很好，换到下游任务就掉。

所以 ST-MoE 的主线不是“再大一点”，而是两件更工程化的事：**怎么把稀疏模型稳定地训完，怎么把预训练增益兑现到微调任务上。** 论文最后交出的模型是 269B 的 ST-MoE-32B，作者按 FLOPs 口径把它对标一个 32B 的稠密编码器-解码器，并称它是第一个在广泛迁移任务上拿到 SOTA 的稀疏模型。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | ST-MoE: Designing Stable and Transferable Sparse Expert Models |
| 作者 | Barret Zoph、Irwan Bello、Sameer Kumar、Nan Du、Yanping Huang、Jeff Dean、Noam Shazeer、William Fedus |
| 机构 | Google Brain / Google Research |
| 发表 | arXiv:2202.08906；2022 年 2 月首次提交，4 月更新 v2 |
| 问题 | 稀疏模型训练不稳定；预训练增益在微调时兑现不了 |
| 方法 | router z-loss；微调协议与过拟合分析；容量因子、top-n、BPR、sparse-dense stacking 等设计原则 |
| 实验 | mC4 稳定性研究；C4 预训练；SuperGLUE、SQuAD、ARC、XSum、CNN-DM、闭卷 QA、ANLI、WinoGrande；269B 模型 |
| 关键词 | 混合专家、稀疏激活、router z-loss、负载均衡、微调、专家专业化 |

把论文压成一句话：

**稀疏模型的瓶颈不只是“能不能训大”，而是“训练会不会发散、微调会不会过拟合”；ST-MoE 用 router z-loss 稳住路由的数值，用一套独立的微调协议把预训练增益兑现，最后把 269B 的稀疏模型做到 32B 稠密模型的算力档位，并在多项 NLP 基准上拿到 SOTA。**

三个关键数字：

- **269B / 20.2T**：ST-MoE-32B 的总参数 / 每序列 FLOPs；作者按 FLOPs 口径把它对标 32B 稠密模型；
- **91.2**：SuperGLUE 测试集平均分；验证集 93.2；作者称比估计的人类水平高 1 个百分点以上；
- **3/3 vs 4/6**：router z-loss 三次运行全部稳定，质量 −1.741；baseline 六次里稳定四次，质量 −1.755。

先提醒三个口径：

- **“32B 稠密”是 FLOPs 对标，不是训练了一个 32B 稠密基线。** 论文没有给出同架构 32B 稠密模型的对照结果；20.2T 的每序列 FLOPs 其实是 T5-XXL 的约 3.2 倍，所以它不是“比 T5-XXL 便宜”。它真正的卖点是：用 269B 总参数（约为 Switch-C 的 1/6）达到 32B 稠密模型的算力档位；但相对 32B 稠密模型，它的总参数更多、总显存更大。稀疏化省的是每 token 计算（相对同等参数的稠密模型），不是总存储；
- **SOTA 是 2022 年的快照，而且 dev / test 混用。** 有的任务报 test server，有的报 dev；跨论文比较时要看清 split 和评测时间；
- **稳定性研究是小尺度。** T5-XL FLOP-matched、mC4、20k 步、baseline 6 个种子、其余 3 个种子；“3/3 稳定”只是三次都稳，不是统计保证。

## 01 | 问题：预训练快了，然后呢

过去几年，稠密模型的扩展逻辑很直接：参数、数据、计算一起涨，损失按幂律下降。但参数和每 token 计算绑死，模型大一倍，每个 token 的 FLOPs 也大一倍；数据大一倍，训练步数再翻一倍。稀疏专家模型换了一条路：总参数随专家数增长，每个 token 只激活少数专家，于是每 token 计算近似不变。

这条路已经有过几次漂亮的成绩。Shazeer 等 2017 年把 MoE 放进 LSTM，做到 137B；GShard 用 top-2 路由、容量因子和 SPMD 自动分片，把模型推到 600B；Switch 把 top-2 简化成 top-1，用 1.6T 总参数换来相对 T5-XXL 约 4 倍的预训练加速；GLaM 用 1.2T 总参数、97B 激活参数，用约三分之一的训练能耗接近 GPT-3 的 one-shot 表现。

但论文指出，这些成功大多发生在“数据多、分布稳定”的场景，比如语言建模、span corruption 和机器翻译。一旦进入迁移学习，问题就暴露出来：

- **Switch-C 的预训练很好，微调却落后。** 1.6T 的模型在 SuperGLUE 等基准上没有跑赢更小的模型；Artetxe 等 2021 年也观察到 MoE 语言模型在域外数据上微调时掉点；
- **Switch-XXL 用更少参数换更多计算，质量上去了，训练却会炸。** 它的 FLOPs 大约等于最大的 T5，预训练中出现了小尺度没见过的失稳；类似问题后来在 GLaM 等稀疏模型里也出现过；
- **预训练困惑度和下游质量不是一回事。** 上游更好，不代表微调更好；稀疏模型的泛化、正则和超参敏感性都需要单独研究。

论文把这两件事拆成两条线：**稳定性**（怎么让大稀疏模型在 bfloat16、Adafactor、编码器-解码器这套组合下训完）和**可迁移性**（怎么让预训练增益在微调时不被过拟合和错误超参吃掉）。然后给出六项贡献：

1. 大规模研究稳定性技巧的“质量-稳定”权衡；
2. 提出 router z-loss，解决失稳且略微提升质量；
3. 分析稀疏与稠密模型在微调 batch size、学习率上的不同敏感性；
4. 给出分布式场景下设计 Pareto 高效稀疏模型的架构、路由和容量原则；
5. 定性地追踪 token 在专家层之间的路由；
6. 训练 269B 的 ST-MoE-32B，在多项 NLP 基准上拿到 SOTA。

注意，这不是一篇“新架构”论文。它没有发明新的 MoE 层，而是把 Switch 之后散落的工程经验做成一份设计指南，并用一个足够大的模型证明这套指南能走通。

## 02 | 背景：稀疏层的四本账

MoE 层的基本形式没有变。输入 token 表示 x，路由器用矩阵 W_r 产生 logits，softmax 得到每个专家的门控概率：

```text
h(x) = W_r · x
p_i(x) = exp(h_i) / Σ_j exp(h_j)
y = Σ_{i∈T} p_i(x) · E_i(x)
T = top-k(p(x))
```

top-1 时每个 token 只走一个专家，top-2 时走两个。Switch 选了 top-1，ST-MoE 在更大规模上又回到 top-2；这不是简单的反复，后面会看到，规模和硬件会改变最优路由。

稀疏层要落地，还需要三个工程概念：

- **专家容量（expert capacity）**：每个专家最多处理多少 token。常见做法是 `CF × tokens / experts`，CF 是容量因子。超过容量的 token 不经过专家，直接走残差；
- **组大小（group size）**：全局 batch 被切成若干组，负载均衡在每个组内单独计算。组越大，均衡越全局，但 one-hot dispatch 张量的内存和通信也越大；论文的实现里，这个张量随组内 token 数平方增长；
- **辅助负载均衡损失（aux loss）**：`α · N · Σ f_i · P_i`。f_i 是实际派给专家 i 的 token 比例，P_i 是路由器分给专家 i 的概率质量。f_i 来自 argmax，不可微；P_i 可微，所以梯度通过 P_i 回传。α 在全文取 10⁻²。

术语表可以压成五行：

| 术语 | 含义 |
|---|---|
| Expert | 一套独立权重的子网络，通常是 FFN |
| Router | 给每个 token 算“去哪个专家”的概率 |
| Top-n routing | 每个 token 最多走 n 个专家 |
| Capacity factor | 专家容量的乘子，调节缓冲与浪费 |
| Group size | 负载均衡与派发的局部 batch 大小 |

这里要把四本账分开：

- **参数**：总参数决定模型能存多少知识；稀疏模型的总参数随专家数增长；
- **计算**：每 token FLOPs 决定训练和推理算力；稀疏模型让它近似不变；
- **显存**：参数、优化器状态、激活；总参数涨，显存也涨，稀疏并不省总显存；
- **通信**：专家分在不同设备上，dispatch / combine 要跨设备 AllToAll；专家越多，通信越重。

ST-MoE 的设计目标不是“参数最大”，而是让这四本账在特定硬件上达到 Pareto 效率。这一点会贯穿全文：容量因子、top-n、专家数、每核专家数，都不是抽象的最优，而是硬件、通信、显存和质量的联合折中。

![参数与每序列 FLOPs 的两笔账](images/fig01-compute-balance.png)

*图 1：总参数 vs 每序列 FLOPs。ST-MoE-32B 的参数约为 Switch-C 的 1/6，每序列 FLOPs 约为其 23 倍；和 Switch-XXL 比，则是少 32% 参数、多 3.2 倍每 token 计算。*

## 03 | 稳定性：一张“质量-稳定”对照表

稀疏模型比稠密模型更容易失稳。原因有两类：每一层都有离散的路由决策；路由器里的 softmax 在 bfloat16 下容易放大数值误差。论文设计了一项大规模对照实验：模型 FLOP-matched 到 T5-XL，在 mC4 上预训练 20k 步，32 个专家，每四个 FFN 换一个 MoE 层，训练容量因子 1.25、评估 2.0。baseline 跑 6 个种子，每种稳定性技巧跑 3 个种子，记录“稳定运行的比例”和“英文负对数困惑度”。

结果可以压成一张表：

| 方法 | 稳定运行 | 质量（越高越好） |
|---|---|---|
| baseline | 4/6 | −1.755 ± 0.02 |
| 去掉 GEGLU | 3/3 | −1.849 ± 0.02 |
| 去掉 RMS scale | 3/3 | −2.020 ± 0.06 |
| input jitter 10⁻² | 3/3 | −1.777 ± 0.03 |
| dropout 0.1 | 3/3 | −1.822 ± 0.11 |
| update clipping 0.1 | 3/3 | −4.206 ± 0.17 |
| **router z-loss** | **3/3** | **−1.741 ± 0.02** |

![稳定性的质量-稳定权衡](images/fig02-stability-tradeoff.png)

*图 2：每种稳定性技巧的稳定运行比例与质量。除了 router z-loss，其他方法都把质量往左推；update clipping 0.1 的 −4.206 已出图。*

这张表的信息量比数字本身大：

**第一，大多数稳定性技巧是“用质量换稳定”。** 去掉 GEGLU、去掉 RMS 的 scale 参数、加 input jitter、加 dropout，都能让 3/3 稳定，但质量从 −1.755 掉到 −1.85、−2.02、−1.78、−1.82。GEGLU 和 RMS scale 都是“乘法交互”更多的操作，它们对质量的贡献很大；为了稳定把它们拿掉，是一笔不划算的交易。

**第二，收紧更新裁剪可以稳定，但会压坏模型。** Adafactor 的 update clipping 从默认值收紧到 0.1，确实 3/3 稳定，质量却掉到 −4.206；更松的裁剪又不能可靠稳定。这不是“稳定”，是把优化器的手脚捆住了。

**第三，router z-loss 是唯一“稳住且略好”的。** 它让 3/3 稳定，质量 −1.741，比 baseline 的 −1.755 还略好。论文的结论很直接：如果只能选一个稳定性补丁，选它。

router z-loss 的形式很简单：

```text
L_z(x) = (1/B) Σ_i ( log Σ_j exp(x_j^(i)) )²
L_total = L_CE + c_B · L_B + c_z · L_z
```

B 是 token 数，N 是专家数，x 是进入路由器的 logits。它惩罚 logits 的 log-sum-exp 的平方，也就是惩罚“logits 绝对值太大”。系数 c_z 取 0.001，是扫出来的；附录 B 给了 c_z 从 0 到 10⁻¹ 的曲线，10⁻² 以上 z-loss 会迅速压到接近零。

为什么“把 logits 压小”能稳定训练？关键在数值精度。bfloat16 有 8 位指数、7 位尾数，float32 有 8 位指数、23 位尾数；同样一个数量级区间，bfloat16 的舍入误差最大是 float32 的 65,536 倍，而且数值越大，绝对误差越大。稀疏模型又比稠密模型多了路由器里的指数运算，对舍入误差更敏感。论文举了一个例子：11 个 logits，10 个是 128，1 个是 128.5；在 bfloat16 下 128.5 被舍入成 128，softmax 之后所有 logits 相等，概率从 0.142 变成 0.091，变化 36%。

z-loss 的思路不是“裁掉大 logits”，而是让模型自己学会产生小 logits。裁剪发生在舍入之后，会制造新的不连续；z-loss 发生在 exp 之前，让数值本身更可表示。论文还把所有权重更新保持在 float32，把所有进入指数函数的张量转成 float32；在最大的模型上，bf16 的 allreduce 能提速，但会失稳，所以最终仍然用 float32。

![bfloat16 的舍入误差与 router z-loss](images/fig03-zloss-precision.png)

*图 3：左：同样数量级区间，bfloat16 的最大舍入误差是 float32 的 65,536 倍；右：128 与 128.5 在 bf16 下被舍入成同一个数，softmax 概率变化 36%。z-loss 在 exp 之前把 logits 压小。*

这里有两个容易被忽略的边界：

- **z-loss 不替代选择性精度。** 路由器本来就在 float32 里算 softmax；z-loss 是在这个基础上再加一层数值约束。论文说的是“选择性精度在大尺度还不够”，不是“有了 z-loss 就不需要 float32”；
- **z-loss 不是负载均衡损失。** 它只管数值幅度，不管 token 被分到哪个专家；辅助损失仍然要保留。

论文还观察到两个相关现象：编码器-解码器模型比同 FLOPs 的 decoder-only 模型更不稳，更深的模型比更浅的模型更不稳；作者猜测共同原因是网络里指数函数更多（注意力层更多）。他们也在注意力 logits 上试过 z-loss，同样能稳定且不掉质量，但没有作为主方案。这个观察也给“为什么 decoder-only 可能更好训”提供了一个角度，但论文只给了假设，没有做系统验证。

## 04 | 微调：预训练快，不等于下游好

稳定性解决的是“能不能训完”，微调解决的是“训完有没有用”。论文先提出一个并不意外的假说：**稀疏模型更容易过拟合。** 它的参数比同 FLOPs 的稠密模型多得多，在小任务上更容易记住训练集。

论文用 SuperGLUE 里的两个任务做对照：CB（Commitment Bank）只有 250 条训练样本，ReCoRD 有 13.8 万条。两个模型都是 T5-Large 的 FLOP-matched 版本：Dense-L 约 0.8B 参数，ST-MoE-L 约 4.1B 参数，32 个专家，每四层一个 MoE，预训练 500B token 的 C4。

结果是：

- 两个任务上，稀疏模型在训练集上都收敛得更快，说明它优化得更充分；
- 在 ReCoRD 上，稀疏模型的验证集也领先稠密模型几个百分点；
- 在 CB 上，稀疏模型的验证集反而输给稠密模型；训练集越快接近 100%，验证集越早见顶。

![小任务上的过拟合](images/fig04-overfit.png)

*图 4：同一套预训练，稀疏模型在训练集上学得更快；CB 只有 250 条样本，验证集被稠密模型反超；ReCoRD 有 13.8 万条，稀疏模型验证集领先。*

这和“参数多一定更好”的直觉相反，但和过拟合假说一致：任务越小，参数越多，越容易把训练集背下来。更系统的证据是 ST-MoE-L 在 19 个任务上的微调结果：ARC Easy +19%、ARC Challenge +13%、闭卷 TriviaQA +20%、XSum +10%、Copa +10%、WinoGrande +8%、ANLI +6%；只有两个最小的任务 CB（250 条）和 WSC（259 条）没有提升。

| 任务 | Dense-L | ST-MoE-L |
|---|---|---|
| SuperGLUE 平均 | 85.1 | 87.4 |
| SQuADv2 F1 | 94.0 | 94.5 |
| ARC Easy | 63.5 | 75.4 |
| ARC Challenge | 50.2 | 56.9 |
| XSum ROUGE-2 | 19.9 | 21.8 |
| 闭卷 TriviaQA | 28.1 | 33.8 |

既然问题出在过拟合，论文试了几种“少更新一点”的办法。最有用的是**只微调一部分参数**：

- 只更新非 MoE 参数，效果和全量更新差不多；
- 只更新 FFN 参数，甚至略好；
- 只更新 MoE 参数，效果大幅下降；
- 只更新注意力参数，也在同一档。

这听起来反直觉：MoE 参数占了模型约 80%，为什么只更新它反而最差？论文的解释是，专家层每四层才出现一次，每个 token 每层最多看两个专家；只更新 MoE 参数，实际影响的层数和 FLOPs 远少于更新其他子集。只更新非 MoE 参数则是一个实用的折中：省显存、省计算，质量不降。

论文也试了专家层 dropout 和“整专家随机 mask”：前者在这个尺度只有温和提升，后者没有改善泛化，被列进附录 J 的负结果。这说明“参数多就多正则”不是万能公式，正则的位置和方式同样重要。

第二个发现是**稀疏和稠密需要不同的微调协议**。论文在 SuperGLUE 上扫了 batch size（65k / 262k / 1M）、学习率（10⁻⁴ / 5×10⁻⁴ / 10⁻³）和是否重置优化器槽变量。平均来看：

- 稀疏模型在更小的 batch、更高的学习率一侧更好；
- 稠密模型几乎相反，更大的 batch、更低的学习率更稳；
- 重置优化器槽变量会掉点，稀疏模型尤其明显（5×10⁻⁴ + 1M：86.1 → 83.5）。

最佳单点：稀疏 10⁻³ + 1M = 86.9；稠密 10⁻⁴ + 262k = 85.1。这个结果的含义不是“稀疏模型一定更强”，而是：**如果你直接拿稠密模型调好的微调超参去微调稀疏模型，可能把预训练带来的全部增益掩盖掉。** 论文在讨论里专门提醒，换模型类别时要重新扫关键超参，不要因为一次没调好就放弃整条路线。

![微调 batch size 与学习率敏感性](images/fig05-finetune-protocol.png)

*图 5：SuperGLUE 上稀疏与稠密模型对 batch size、学习率的平均敏感性。稀疏模型偏向更小 batch、更高学习率；稠密模型几乎相反。*

第三个发现是**稀疏模型对 token 丢弃很鲁棒**。微调时把训练容量因子降到 0.75，会丢弃 10.6% 的 token，SuperGLUE 仍有 86.5；关掉辅助损失、丢弃 15.6%，仍有 85.7；而丢弃低于 1% 的配置是 86.7。也就是说，微调阶段丢 10%–15% 的 token，质量几乎不掉。容量因子从 1.25 加到 2.0、4.0 也没有更好。论文猜测 token 丢弃可能起到正则化作用，但没有做深入验证。

| 训练 CF | 丢弃率 | SuperGLUE |
|---|---|---|
| 0.75（有 aux） | 10.6% | 86.5 |
| 1.25（有 aux） | 0.3% | 86.7 |
| 2.0（有 aux） | 0.0% | 85.8 |
| 0.75（无 aux） | 15.6% | 85.7 |
| 1.25（无 aux） | 2.9% | 85.8 |

辅助损失在低容量因子下有用（0.75：86.5 vs 85.7；1.25：86.7 vs 85.8），在高容量因子下差别不大。这和“容量是硬约束、辅助损失是软约束”的直觉一致：容量越紧，均衡越重要。

论文还试了在微调时插入哨兵 token，让微调任务更像预训练的 span corruption。SuperGLUE 没有稳定提升，GEC 有提升（稀疏 22.2 → 22.9），但训练收敛更快。附录 J 还给了一串负结果：把“token 是否被丢弃”的信息加进路由器、给专家加位置嵌入、在预训练时加噪声、在 top-n 的低 n−1 个专家上做负载均衡、在微调时混入预训练数据，都没有带来稳定收益。

这一节的结论可以压成一句：**稀疏模型的微调是一个独立的设计问题，不能把稠密模型的配方照搬过来。** 过拟合、子集更新、batch/LR、token 丢弃、辅助损失，每一项都有自己的最优设置。

## 05 | 设计：Pareto 高效的稀疏模型

稳定性与微调解决之后，论文给出了一套设计原则。它不是“唯一正确”，而是在 TPU + Mesh TensorFlow 这套系统上的 Pareto 建议。

### 专家数：收益递减，硬件决定上限

Switch 在 C4 上把专家数加到 512 仍有收益，Kim 等加到 64，Clark 等加到 512；但超过 256 个专家、或者激活比例低于 1% 之后，增量收益迅速变小。

更重要的约束是硬件。论文用**计算-内存比（operational intensity）**来解释：如果一个操作花在加载张量上的时间远大于计算时间，它就是 memory bound。稀疏模型增加专家数，不增加每 token 的计算，但增加需要从显存加载的专家参数，计算-内存比下降。论文的建议是**每个核心最多放一个专家**；他们的最大模型用数据并行 × 模型并行的二维 mesh，数据并行行上最多一个专家，这样能把更多核心留给模型并行的列，换更多 FLOPs。附录 H 还给了“专家数少于数据并行行数”时的三维 mesh 切法：把数据维拆成 inner × outer，让 inner 等于专家数。

### 容量因子与 top-n：质量、通信、显存的三角

论文把 top-1、top-2、top-3 放在同一张表里比较，结论有三条：

- **提高训练和评估容量因子都能提升质量。** top-1 从 1.0 到 1.25，负对数困惑度改善 +0.011；top-2 从 1.25 到 2.0，改善 +0.009。作为参照，稠密模型从 Dense-L 扩到 Dense-XL 是 +0.090，所以容量因子的收益大约是“稠密模型三倍”的 1/10；
- **top-(n+1) 比 top-n 略有提升。** 在训练 CF 1.25 时，top-2 比 top-1 好 +0.004，约是稠密模型三倍的 1/20。这个结论修正了 Switch 的“top-1 足够”建议；作者认为差异主要来自规模：Switch 是 220M FLOP-matched、50B token，这里是 1B FLOP-matched、100B token，规模大了 8 倍，路由计算的占比变小，多走一个专家的代价就不明显了；
- **容量因子越高，通信和显存越贵。** 提高 CF 会线性增加 einsum、激活内存、AllToAll 和模型并行的 AllReduce 成本。论文在 TPU 上测到：ST-MoE-L 从 1.25 加到 2.0，步时 +7%；ST-MoE-32B 从 1.25 加到 2.0，步时 +14%。对 32B 模型，质量的小幅提升抵不过 14% 的减速，所以最终仍用 1.25。

评估容量因子是一个免费的杠杆：训练时用 0.75 或 1.25，评估时调到 2.0，可以在不重训的情况下换质量。代价是评估更贵。

### 路由算法：top-n 之外，BPR 只在低容量时有用

论文试了多种路由，大多数与 top-n 持平或更差。一个例外是 **Batch Prioritized Routing（BPR）**：它不按从左到右的顺序丢 token，而是看所有要发给某个专家的 token，优先保留路由器概率最高的那些。BPR 在容量因子小于 1.0 时明显更好，CF 到 1.25 之后优势消失，甚至不如 top-2。

BPR 只能用在编码器侧。解码器是自回归的，如果让 BPR 看到“后面哪些 token 会被保留”，模型会利用未来信息作弊。这个限制很实际：它意味着 BPR 不是一个通用的解码器路由方案。

附录 G 还给了 top-n 的相对阈值：top-2 通常把阈值设为 0.2，第二个专家的门控概率如果不到第一个的 1/5，就以一定概率不路由；top-3 因为归一化分母更大，略低的阈值更好。绝对阈值调好也能接近，但相对阈值更常用。附录 I 则提醒，AllReduce 的成本可以用更大的 batch 摊薄，microbatch 可以缓解显存；模型并行的列越多，单卡计算越少，通信占比越高。

### 架构：sparse-dense stacking 与乘法偏置

附录 C 给了两个便宜的质量提升：

- **sparse-dense stacking**：在每个稀疏层的前面或后面再加一个稠密 FFN，保证每个 token 在每两个注意力层之间至少经过一次 FFN。质量 +0.014，是把同样多的 FFN 随机放在网络其他位置的 2 倍（+0.007）；
- **乘法偏置**：在 GEGLU 的第一个矩阵乘之后加一个可学习的逐元素缩放（初始化为 1），参数量和计算几乎为零，质量 +0.008，收敛速度约快 4%。它增加了乘法交互，本来会加剧不稳定，但有了 router z-loss 之后没有观察到失稳。

这两点合起来，是“用很小的架构改动换质量”的例子；它们也说明，稳定性补丁不是只用来救火，它还能让你负担更激进的架构。

论文的建议可以压成一张清单：

| 设计项 | 建议 |
|---|---|
| 专家数 | 超过 256 收益递减；每核最多 1 个专家 |
| 路由 | top-2；CF 1.25；评估时可调高 CF |
| 低容量 | CF < 1 时用 BPR（仅编码器） |
| 架构 | sparse-dense stacking；乘法偏置 |
| 稳定 | router z-loss，c_z = 0.001 |

再次强调，这些是特定硬件与软件栈上的 Pareto 点。如果 AllToAll / AllReduce 更快，更大的 CF 和更大的 n 可能更优；如果互联慢，小 CF 更划算。论文没有给出普适定理，只给了可复现的实验路径。

## 06 | ST-MoE-32B：269B 的成绩单

把上面的原则拼起来，论文训练了两个模型：

| 模型 | 参数 / 每序列 FLOPs | 结构 |
|---|---|---|
| Dense-L | 0.8B / 645B | 稠密，27 层，d_model 1024 |
| T5-XXL | 11.1B / 6.3T | 稠密，24 层，d_model 4096 |
| Switch-XXL | 395B / 6.3T | 64 专家，24 层，每 4 层一个 MoE |
| Switch-C | 1571B / 890B | 2048 专家，15 层，每层一个 MoE |
| ST-MoE-L | 4.1B / 645B | 32 专家，27 层，每 4 层一个 MoE |
| ST-MoE-32B | 269B / 20.2T | 64 专家，27 层，每 4 层一个 MoE，d_model 5120 |

ST-MoE-32B 的关键参数：64 个专家、专家层频率 1/4、27 层、64 个注意力头、d_model 5120、d_ff 20480、d_kv 128，使用 sparse-dense stacking。论文在 §5.2 的建议是 top-2 + CF 1.25；ST-MoE-32B 沿用这套设计（模型表没有单列路由算法）。它的总参数是 269B，约为 Switch-C 的 1/6；每序列 FLOPs 是 20.2T，约为 Switch-C 的 23 倍、T5-XXL 的 3.2 倍。论文按 FLOPs 口径把它对标 32B 稠密模型，但没有训练一个同架构的 32B 稠密基线。注意，269B 总参数是 32B 稠密模型的 8 倍多；它和 32B 稠密模型算力相当，但总显存更大。稀疏化省的是每 token 计算（相对同等参数的稠密模型），不是总存储。

训练数据是 C4 与 GLaM 数据集的混合，共 1.5T token；1M token 的 batch；Adafactor 默认超参；10k 步 warmup，之后 inverse square root 衰减；初始化沿用 Switch 的方案。数据混合里，过滤后的网页、书籍、对话、C4、维基、论坛、新闻按不同权重采样（附录 E）。

成绩单如下（混合了 dev 与 test，引用时要注意）：

| 任务 | 结果 | 对照 / 说明 |
|---|---|---|
| SuperGLUE 平均 | 91.2（test） | 此前最好 90.9；验证集 93.2 |
| XSum ROUGE-2 | 27.1（test） | 此前最好 24.6 |
| CNN-DM ROUGE-2 | 21.7（test） | 此前最好 21.6 |
| ARC Easy | 95.2（test） | 此前最好 92.7 |
| ARC Challenge | 86.5（test） | 此前最好 81.4 |
| ANLI R3 | 74.7（test） | 此前最好 53.4 |
| 闭卷 WebQA | 47.4（test） | 此前最好 42.8 |
| 闭卷 NatQA | 41.9（test） | 此前最好 41.5 |
| SQuADv2 F1 / EM | 96.3 / 90.8（dev） | EM 低于 T5-XXL 的 91.3 |
| 闭卷 TriviaQA | 62.3（dev） | 低于 GPT-3 zero-shot 的 68.0 |

这张表有几个亮点，也有几个必须说的弱点。

亮点是：SuperGLUE 平均分第一次由稀疏模型拿到 SOTA；XSum、CNN-DM 两个摘要任务拿到 SOTA；ARC Easy / Challenge 大幅提升；ANLI R3 从 53.4 跳到 74.7；闭卷 WebQA 从 42.8 到 47.4。作者称 SuperGLUE 的 91.2 比估计的人类水平高 1 个百分点以上。

弱点是：

- **SQuADv2 的 EM 只有 90.8，低于 T5-XXL 的 91.3。** 论文自己承认这是“lackluster”；
- **小任务 CB、WSC 没有提升，甚至略降。** 这和过拟合假说一致；
- **闭卷 TriviaQA 的 62.3 不如 GPT-3 的 zero-shot 68.0，也不如 GLaM。** 论文明确说，在这个任务上没有超过 GPT-3 和 GLaM；
- **SuperGLUE 是聚合 SOTA，不是每个子任务都 SOTA。** 有的子任务仍然落后。

所以“第一个稀疏 SOTA”要加两个限定：一是 2022 年的基准快照；二是聚合指标，不是全面碾压。它证明的是“稀疏模型可以在广泛迁移任务上竞争”，不是“稀疏模型在所有任务上都更好”。

## 07 | 路由追踪：专家学到了什么

论文最后做了一件定性但很有信息量的事：把 token 送进模型，逐层看它们被路由到哪个专家。对象是 ST-MoE-L，编码器和解码器各有 6 个稀疏层、每层 32 个专家，分别在 C4 和 mC4 上预训练。

### 编码器：有可读的分工

在编码器里，至少有一个专家专门处理哨兵 token（span corruption 里的 mask 标记）。除此之外，还能看到一些可读的专业化：

| 专家类型 | 路由到的 token 例子 |
|---|---|
| 哨兵 token | `<extra id 0>`、`<extra id 4>`、`<extra id 7>` |
| 标点 | `, , , . : & ?` |
| 连词 / 冠词 | `the the a and or` |
| 动词 | `died fell closed read` |
| 专名 | `Mart Kent Colin Sam` |
| 数字 / 计数 | `37 19. 6. Seven 25` |

这些例子是从大量路由结果里挑出来的，不是每个专家都这么“干净”；但趋势是清楚的：编码器专家确实在按 token 类型分工。

### 解码器：没有明显分工

解码器的情况完全不同。哨兵 token 在各专家之间近似均匀分布，路由熵是 3.4，而 32 个专家完全均匀的熵是 3.5；编码器的熵在 1.2–2.2 之间。解码器专家也没有明显的语义或句法分工。

论文给的解释是：解码器的组更小（编码器组大小 2048，解码器 456），哨兵 token 比例更高，每组覆盖的语义空间更小；专家在组内竞争，分工的动力不足。换句话说，**专家专业化不只是架构的结果，也是训练目标和组结构的副产品。**

| 层 | 编码器熵 | 解码器熵 |
|---|---|---|
| L1 | 2.2 | 3.4 |
| L2 | 1.8 | 3.4 |
| L3 | 1.6 | 3.4 |
| L4 | 1.7 | 3.4 |
| L5 | 1.7 | 3.4 |
| L6 | 1.2 | 3.4 |

![编码器与解码器的专家分工](images/fig06-routing.png)

*图 6：sentinel token 的路由熵。编码器在 1.2–2.2，解码器接近均匀的 3.5；编码器专家按标点、连词、动词、专名、数字分工，解码器没有明显分工。*

### 多语言：专家分工，但不按语言分

在多语言模型上，编码器专家同样有分工：哨兵、数字、连词/冠词、介词/连词、专名。但**没有语言专业化**：英语、日语、法语、中文的 token 会被路由到同一批专家，专家看起来是多语言的。甚至能看到跨语言的同功能分工，比如英语的 `for` 和法语的 `pour` 落到同一个专家。

原因还是在组：每组通常只有 2–4 条序列，最多涉及 2–8 种语言；负载均衡在每个组内进行，模型没有动力按语言分专家。论文试过全局负载均衡，结果负载更差、模型也更差。这个观察对“多语言 MoE 应该按语言分专家”的直觉是一个反例。

### 这些观察的边界

- 这是定性分析，例子是挑出来的，没有统计每个专家的纯度；
- 论文没有做因果干预，不能证明“专业化导致了更好的质量”；也可能是质量提升之后，专家自然分化；
- Hash layers、随机路由等工作也能工作，说明“学到的路由”不是唯一解；专业化可能是一种结果，而不是必要条件；
- 解码器专家没有分工，引出一个实际的问题：解码器的专家层是否必要？论文把它列为未来工作，也提到已有工作尝试在解码器去掉专家层。

## 08 | 边界：这篇论文没有回答什么

把边界列清楚，比复述成绩更有用。

1. **“32B 稠密”是 FLOPs 对标，不是训练过的基线。** 论文没有给出同架构 32B 稠密模型的对照；20.2T 的每序列 FLOPs 是 T5-XXL 的约 3.2 倍，所以它不是“比 T5-XXL 省算力”；相对 32B 稠密模型，它的总参数更多（269B）、总显存更大。稀疏化省的是每 token 计算（相对同等参数的稠密模型），不是总存储。
2. **269B 是总参数，不是激活参数。** 按论文的 top-2 设计建议，每个 token 只走 2 个专家；激活参数远小于 269B。论文没有在模型表里单列 ST-MoE-32B 的激活参数，引用时不要把总参数当成每 token 计算量。
3. **SOTA 是 2022 年的快照，dev / test 混用。** 有的任务报 test server，有的报 dev；跨论文比较要看清 split、评测时间和是否用了额外数据。
4. **SuperGLUE 的“超过人类”是聚合指标。** 91.2 是平均分，不代表每个子任务都超过人类；论文也承认有些子任务没有提升。
5. **小任务仍然会掉。** CB、WSC 是明确的反例；过拟合假说解释了现象，但没有给出彻底的解决方案。
6. **SQuADv2 的 EM 低于 T5-XXL。** 90.8 对 91.3；F1 略高（96.3 对 96.2），但 exact match 是弱项。
7. **闭卷 TriviaQA 不如 GPT-3 zero-shot 和 GLaM。** 62.3 对 68.0；论文自己承认这一点。
8. **WinoGrande XL 的 96.1 偏高。** Table 12 记的是 96.1，这个数字高于该基准常见区间；引用前建议回官方提交核对。类似地，ARC Easy 正文写 94.8、Table 12 写 95.2，论文内部有小的口径不一致。
9. **稳定性研究是小尺度。** T5-XL、20k 步、3 个种子；“3/3 稳定”不是统计保证；多数配置的标准差在 ±0.02–0.06，dropout 到 ±0.11、update clipping 到 ±0.17，不能过度解读。
10. **z-loss 的系数需要扫。** c_z = 0.001 是这套设置下的最优；换模型、换精度、换优化器可能需要重调。z-loss 也不解决负载均衡，aux loss 仍然要保留。
11. **容量因子的收益与代价都是硬件相关的。** 32B 模型从 1.25 到 2.0 慢 14%；在互联更快的系统上，这个账可能反过来。
12. **token 丢弃在微调时鲁棒，但预训练的影响没有量化。** 论文说通常丢弃率低于 1%，但没有系统研究丢弃对预训练质量的影响；“丢弃是正则化”只是猜测。
13. **解码器专家没有分工。** 这可能是架构与目标的结果，也可能是可以去掉的冗余；论文没有给出定论。
14. **多语言路由不稳定。** 组内语言数少、组间方差大，导致路由混沌；全局负载均衡更差。论文把它列为开放问题。
15. **路由分析是定性的。** 没有因果干预、没有专家纯度统计；随机路由和哈希路由也能工作，说明“学到的专业化”不是唯一路径。
16. **推理与服务没有单独优化。** 269B 总参数的显存开销仍在；论文主要讨论训练和微调，部署要靠蒸馏、专家裁剪、按句子/任务路由等后续工作。
17. **数据和模态有限。** 预训练是英文 C4 + GLaM 混合，任务是 NLU / 生成 / 闭卷 QA；没有图像、语音、多模态。
18. **模型是编码器-解码器。** 现代大模型多为 decoder-only；论文观察到编码器-解码器更不稳（注意力层更多、指数函数更多），这套配方迁移到 decoder-only 时需要重新验证。

## 09 | 影响与位置

ST-MoE 的长期价值，不是“269B”这个数字，而是它把稀疏模型的训练和微调从“玄学”往“工程”推了一步。

它留下的东西大致有四类：

- **router z-loss**：把“路由 logits 不要太大”变成一个可优化的正则项。它针对的是 bfloat16 的舍入误差，而不是负载均衡；这个思路后来成为 MoE 训练里常见的稳定项之一。需要说明的是，后续模型不一定照搬这个形式，但“在路由器上做数值约束”已经成为标准工具箱的一部分；
- **微调是独立问题**：稀疏和稠密需要不同的 batch size、学习率、正则和参数子集；直接用稠密配方会掩盖稀疏增益。这个提醒对今天训练 MoE 大模型仍然成立；
- **Pareto 设计**：专家数、容量因子、top-n、每核专家数、sparse-dense stacking、乘法偏置，都是在“质量-计算-通信-显存”之间取点；没有脱离硬件的“最优 MoE”；
- **路由可解释性**：编码器专家按 token 类型分工、解码器不分工、多语言不按语言分工。这些观察把“专家到底学了什么”变成一个可以实验的问题。

把 ST-MoE 放回 MoE 的路线图里，可以看到它和前后工作的关系：

| 阶段 | 关键变化 |
|---|---|
| Shazeer 2017 | 稀疏门控 MoE，top-k，137B |
| GShard 2020 | top-2 + 容量 + 辅助损失 + SPMD，600B |
| Switch 2021 | top-1，简化路由与通信，1.6T |
| GLaM 2022 | 更少激活、强调能效，1.2T / 97B |
| ST-MoE 2022 | router z-loss、微调协议、269B / 32B 稠密算力档 |
| DeepSeekMoE 2024 | 细粒度专家 + 共享专家 |
| DeepSeek-V3 2024 | aux-loss-free 均衡、FP8、MTP，671B / 37B 激活 |

几条具体的继承与分歧：

- **top-1 vs top-2**：Switch 用 top-1 降成本；ST-MoE 在 8 倍规模上发现 top-2 略好，于是回到 top-2。这说明路由的“最优 n”随规模、硬件和任务变化，不存在一劳永逸的答案；
- **aux loss vs z-loss vs aux-loss-free**：Switch/GShard 用辅助损失做软均衡；ST-MoE 加 z-loss 做数值稳定；DeepSeek-V3 进一步把均衡从损失里拿出来，用偏置调整做 aux-loss-free。三者解决的是不同问题，不能互相替代；
- **总参数 vs 激活参数**：Switch-C 追求总参数；ST-MoE 主动降到 269B，换取更平衡的 FLOPs/参数比；后来的 DeepSeekMoE、DeepSeek-V3 继续沿“更细的专家、更少的激活、更高的总参数”走；
- **编码器-解码器 vs decoder-only**：ST-MoE 的主模型是编码器-解码器，现代大模型多是 decoder-only；ST-MoE 关于“编码器-解码器更不稳”的观察，反而给 decoder-only 的稳定性提供了一个解释角度。

如果只记一件事：**ST-MoE 的贡献不是把 MoE 做大，而是把“稀疏模型为什么训不稳、为什么微调掉点”拆成可实验、可复现的工程问题。** router z-loss、微调协议、Pareto 设计、路由追踪，这四件事合起来，才是它真正的遗产。

## 10 | 三句话结论

1. **稳定**：稀疏模型的失稳很多是数值问题；router z-loss 通过惩罚路由 logits 的幅度，把 bfloat16 的舍入误差压下去，在不掉质量的前提下让 3/3 运行稳定，是整篇论文性价比最高的补丁。
2. **迁移**：预训练快不等于下游好；稀疏模型更容易过拟合，需要独立的微调协议（更小 batch、更高学习率、只更新非 MoE 参数、容忍 token 丢弃），否则稠密模型的超参会掩盖全部增益。
3. **设计**：269B 的 ST-MoE-32B 用 top-2、CF 1.25、每核最多一个专家、sparse-dense stacking 和乘法偏置，在 32B 稠密模型的算力档位拿到多项 SOTA；但它的边界同样清楚——小任务会掉、SQuAD EM 不如 T5-XXL、TriviaQA 不如 GPT-3，32B 稠密只是 FLOPs 对标而不是训练过的基线。

## 参考文献

1. Zoph, B., Bello, I., Kumar, S., Du, N., Huang, Y., Dean, J., Shazeer, N., and Fedus, W. 2022. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906.
2. Fedus, W., Zoph, B., and Shazeer, N. 2022. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 23:1–40. arXiv:2101.03961.
3. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., and Chen, Z. 2020. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. arXiv:2006.16668.
4. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q., Hinton, G., and Dean, J. 2017. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR. arXiv:1701.06538.
5. Shazeer, N., Cheng, Y., Parmar, N., Tran, D., Vaswani, A., Koanantakool, P., Hawkins, P., Lee, H., Hong, M., Young, C., et al. 2018. Mesh-TensorFlow: Deep Learning for Supercomputers. NeurIPS. arXiv:1811.02084.
6. Du, N., Huang, Y., Dai, A. M., Tong, S., Lepikhin, D., Xu, Y., Krikun, M., Zhou, Y., Yu, A. W., Firat, O., et al. 2022. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML. arXiv:2112.06905.
7. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., Zhou, Y., Li, W., and Liu, P. J. 2020. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21:1–67. arXiv:1910.10683.
8. Xue, L., Constant, N., Roberts, A., Kale, M., Al-Rfou, R., Siddhant, A., Barua, A., and Raffel, C. 2021. mT5: A Massively Multilingual Pre-trained Text-to-Text Transformer. NAACL. arXiv:2010.11934.
9. Kaplan, J., McCandlish, S., Henighan, T., Brown, T. B., Chess, B., Child, R., Gray, S., Radford, A., Wu, J., and Amodei, D. 2020. Scaling Laws for Neural Language Models. arXiv:2001.08361.
10. Brown, T. B., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., Neelakantan, A., Shyam, P., Sastry, G., Askell, A., et al. 2020. Language Models are Few-Shot Learners. NeurIPS. arXiv:2005.14165.
11. Jacobs, R. A., Jordan, M. I., Nowlan, S. J., and Hinton, G. E. 1991. Adaptive Mixtures of Local Experts. Neural Computation 3(1):79–87.
12. Jordan, M. I., and Jacobs, R. A. 1994. Hierarchical Mixtures of Experts and the EM Algorithm. Neural Computation 6(2):181–214.
13. Lewis, M., Bhosale, S., Dettmers, T., Goyal, N., and Zettlemoyer, L. 2021. BASE Layers: Simplifying Training of Large, Sparse Models. ICML. arXiv:2103.16716.
14. Roller, S., Sukhbaatar, S., Szlam, A., and Weston, J. 2021. Hash Layers For Large Sparse Models. NeurIPS. arXiv:2106.04426.
15. Riquelme, C., Puigcerver, J., Mustafa, B., Neumann, M., Jenatton, R., Pinto, A. S., Keysers, D., and Houlsby, N. 2021. Scaling Vision with Sparse Mixture of Experts. NeurIPS. arXiv:2106.05974.
16. Clark, A., de las Casas, D., Guy, A., Mensch, A., Paganini, M., Hoffmann, J., Damoc, B., Hechtman, B., Cai, T., Borgeaud, S., et al. 2022. Unified Scaling Laws for Routed Language Models. ICML. arXiv:2202.01169.
17. Shazeer, N. 2020. GLU Variants Improve Transformer. arXiv:2002.05202.
18. Zhang, B., and Sennrich, R. 2019. Root Mean Square Layer Normalization. NeurIPS. arXiv:1910.07467.
19. Dauphin, Y. N., Fan, A., Auli, M., and Grangier, D. 2017. Language Modeling with Gated Convolutional Networks. ICML. arXiv:1612.08083.
20. Micikevicius, P., Narang, S., Alben, J., Diamos, G., Elsen, E., Garcia, D., Ginsburg, B., Houston, M., Kuchaiev, O., Venkatesh, G., and Wu, H. 2018. Mixed Precision Training. ICLR. arXiv:1710.03740.
21. Artetxe, M., Bhosale, S., Goyal, N., Mihaylov, T., Ott, M., Shleifer, S., Lin, X. V., Du, J., Iyer, S., Pasunuru, R., et al. 2021. Efficient Large Scale Language Modeling with Mixtures of Experts. arXiv:2112.10684.
22. Wang, A., Pruksachatkun, Y., Nangia, N., Singh, A., Michael, J., Hill, F., Levy, O., and Bowman, S. R. 2019. SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS. arXiv:1905.00537.
23. Nie, Y., Williams, A., Dinan, E., Bansal, M., Weston, J., and Kiela, D. 2019. Adversarial NLI: A New Benchmark for Natural Language Understanding. arXiv:1910.14599.
24. Roberts, A., Raffel, C., and Shazeer, N. 2020. How Much Knowledge Can You Pack Into the Parameters of a Language Model? EMNLP. arXiv:2002.08910.
25. Karpukhin, V., Oguz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. 2020. Dense Passage Retrieval for Open-Domain Question Answering. EMNLP. arXiv:2004.04906.
