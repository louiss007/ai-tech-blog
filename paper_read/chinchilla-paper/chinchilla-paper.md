# Chinchilla 论文精读：同样的算力，70B 打赢 280B

> 逐节拆解 DeepMind 2022 年论文 Training Compute-Optimal Large Language Models
>
> 适合读者：想弄清“模型该多大、数据该多少”的人

2022 年 3 月 29 日，DeepMind 在 arXiv 发布了一篇 70 多页的论文。它没有提出新的注意力机制，也没有刷某个单点榜单，而是训练了 400 多个语言模型，只回答一个问题：给定固定的训练算力，模型参数和训练 token 应该怎么分？

论文的结论很直接：当时的大模型普遍“训练不足”。GPT-3 175B 只训了 300B token，Gopher 280B 也只训了 300B token，MT-NLG 530B 更少，只有 270B。作为对照，论文训练了一个 70B 的模型 Chinchilla，喂了 1.4T token，用的总算力与 Gopher 相同，但在绝大多数下游任务上超过了 280B 的 Gopher，也超过了 GPT-3、Jurassic-1 和 MT-NLG 530B。

这篇论文后来成了“Chinchilla scaling law”的代名词。它最重要的遗产不是 Chinchilla 这个模型，而是一条可以拿来做预算的经验规律：在训练算力增加时，模型大小和训练 token 数应该大致按相同比例增长；10 倍算力，大约各配 3.16 倍。

这篇精读按论文结构走一遍：先看问题与口径，再拆三种拟合方法，然后解释它为什么和 Kaplan 2020 的结论不同，最后看 Chinchilla 本身的配置、成绩、边界，以及它对后来模型配比的影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Training Compute-Optimal Large Language Models |
| 作者 | Jordan Hoffmann、Sebastian Borgeaud、Arthur Mensch、Laurent Sifre 等 22 人 |
| 机构 | DeepMind |
| 发表 | arXiv:2203.15556，2022 年 3 月 29 日 |
| 实验规模 | 400 多个模型，70M–16B 参数，5B–500B token |
| 验证模型 | Chinchilla，70B 参数，1.4T token |
| 主指标 | 预训练交叉熵损失，辅以下游任务准确率 |
| 一句话结论 | 固定训练算力下，模型和数据应等比例增长；当时的大模型普遍训练不足 |

论文的六个主要发现，可以先放在一张表里：

| 发现 | 一句话 |
|---|---|
| 现状是“模型大、数据少” | 主流大模型停在约 300B token，参数却从 175B 涨到 530B |
| 三种方法给出同一方向 | 训练曲线包络、IsoFLOP 剖面、参数化拟合都得到 a≈b≈0.5 |
| 10 倍算力怎么分 | 模型约 3.16 倍，数据约 3.16 倍；不是 5.4 倍模型、1.9 倍数据 |
| 70B 足以验证 | 同样算力下，70B/1.4T 超过 280B/300B |
| 下游成绩全面提升 | MMLU +7.6、BIG-bench +10.7，但不是每个任务都赢 |
| 训练最优 ≠ 部署最优 | 推理和微调成本会改变“最优”的定义 |

论文的结构地图：

| 章节 | 回答的问题 |
|---|---|
| §1 引言 | 固定算力下，N 和 D 怎么分 |
| §2 相关工作 | 与 Kaplan 2020、MoE、检索模型的关系 |
| §3 三种方法 | 训练曲线、IsoFLOP、参数化损失 |
| §4 Chinchilla | 模型配置、数据配比、下游评测 |
| §5 讨论 | 数据质量、偏差、毒性、局限 |
| 附录 A–J | 数据表、拟合细节、FLOPs 计算、逐任务结果 |

关键数字先放在这里，后文逐个解释口径：

| 量 | 数值 | 说明 |
|---|---|---|
| 训练算力 | 5.76×10^23 FLOPs | Gopher 与 Chinchilla 的共同预算 |
| 模型规模 | 70B vs 280B | Chinchilla 比 Gopher 小 4 倍 |
| 训练 token | 1.4T vs 300B | Chinchilla 约多 4.7 倍 |
| 最优配比 | N∝C^0.5，D∝C^0.5 | 三条路线的指数都接近 0.5 |
| 经验比例 | ≈20 token/参数 | Approach 1 表格 20–22 的取整值 |
| 参数化拟合 | α=0.34，β=0.28 | L=E+A/N^α+B/D^β |
| 不可约损失 | E=1.69 nats/token | 拟合值，依赖 tokenizer 与数据 |
| MMLU | 67.6% vs 60.0% | 5-shot 平均，表 6 |

## 01 | 问题的起点：模型大了 3 倍，token 还是 300B

论文开场给了一张很能说明问题的表。把当时最大的几个稠密模型放在一起，会发现一个奇怪的规律：参数在涨，训练 token 几乎不动。

| 模型 | 参数 | 训练 token | token/参数 |
|---|---|---|---|
| LaMDA | 137B | 168B | 1.23 |
| GPT-3 | 175B | 300B | 1.71 |
| Jurassic-1 | 178B | 300B | 1.69 |
| Gopher | 280B | 300B | 1.07 |
| MT-NLG | 530B | 270B | 0.51 |
| Chinchilla | 70B | 1.4T | 20.0 |

从 GPT-3 到 MT-NLG，参数涨了约 3 倍，token 数反而略有下降。大多数模型停在 1 token/参数附近，MT-NLG 甚至只有 0.51。论文的判断是：这不是“模型太大”，而是“数据太少”。在固定算力下，把预算几乎全押在参数上，训练会提前进入容量受限区，损失降不下去。

![过去两年模型大了 3 倍，token 数几乎没动](images/fig01-model-vs-tokens.png)

这里要先定义“算力最优”。论文的目标不是让某个下游任务分数最高，而是：

`给定训练算力 C，选择 N 和 D，使最终预训练损失 L(N,D) 最小。`

其中 C 用 FLOPs 计，N 是模型参数量，D 是训练 token 数。论文假设 C 与 N、D 的关系可以近似写成：

`C ≈ 6ND`

这个式子来自“前向约 2N FLOPs/token、反向约 4N FLOPs/token”的粗算。它忽略了上下文长度、embedding、attention 等细节，但在大模型上是一个够用的起点；后面会讲它与详细计算的偏差。

举个具体例子。GPT-3 是 175B 参数、300B token，按 6ND 粗算，训练算力约 3.15×10^23 FLOPs。如果按 Chinchilla 的 20 token/参数，同样 175B 要 3.5T token，算力约 3.7×10^24，是 GPT-3 实际算力的约 12 倍。反过来，如果算力固定在 3.15×10^23，Chinchilla 前沿只支持约 50B 模型，而不是 175B。同一笔预算，两种花法，损失差得很远。

关键问题是：当 C 固定，N 和 D 此消彼长。模型越大，每个 token 的训练成本越高，能喂的 token 就越少；模型越小，能喂的 token 越多，但容量可能不够。论文要做的，就是在这条约束线上找损失最低的点。

## 02 | 先把五个口径讲清楚

这篇论文的数字很多，跨论文比较时最容易踩坑。先把五个口径讲清楚，后面的结论才不会读歪。

| 口径 | 论文的做法 | 容易误读的地方 |
|---|---|---|
| 算力 C | 用详细 FLOPs 计算，也用 6ND 近似 | 6ND 与详细计算差约 1%–10% |
| 参数 N | 包含 embedding 矩阵 | Kaplan 2020 的 N 不含 embedding |
| 数据 D | SentencePiece token 数 | 换 tokenizer，绝对 token 数不可直接比 |
| 损失 L | 平滑后的训练损失 | 在少于 1 epoch 的数据制度下，可近似测试损失 |
| 最优 | 固定训练算力下的最低损失 | 不含推理、微调、延迟、显存成本 |

第一，C 是训练算力，不是总成本。论文的所有“最优”都只对预训练 FLOPs 负责。推理成本与 N 近似成正比，微调成本也与 N 相关；一个 70B 模型即使训练损失略高，部署时也可能比 280B 更划算。Chinchilla 的卖点之一正是“小 4 倍，推理也便宜约 4 倍”。

第二，N 的口径和 Kaplan 2020 不同。Kaplan 明确排除了 embedding 参数，Chinchilla 在附录 F 中则说明：FLOPs 和参数计数都包含 embedding 矩阵。对大模型，embedding 占比很小；对小模型，可能差出几个百分点。跨论文画在同一张图上时，先确认 N 是否含 embedding。

第三，D 是 token 数，不是词数。Chinchilla 用 32k 词表的 SentencePiece tokenizer，且不做 NFKC 归一化；同样一段文本，换一个 tokenizer，token 数会变。所以“20 token/参数”是一个带 tokenizer 语境的 rough rule，不是物理常数。

第四，L 用的是平滑后的训练损失。论文在脚注里解释：因为训练 token 数少于整个语料，处于“无限数据”制度，训练损失可以看作测试损失的无偏估计。这让论文可以直接用训练曲线做拟合，不必为每个模型单独留验证集。但如果你的训练数据被重复多个 epoch，这个假设就不再成立。

第五，E=1.69 nats/token 是拟合出的不可约损失，不是“自然语言的熵”。它依赖 tokenizer、数据分布和模型族；换一套设置，绝对值会变。论文自己也说，这个值“应该对应自然文本的熵”，但并没有把它当成一个可移植的物理常数。

关于 C 的误差，论文在附录 F 里给了逐项 FLOPs 计算：embedding、attention 的 Q/K/V 投影、softmax、FFN、最后的 logits 都算进去，再假设反向是前向的 2 倍。与 6ND 相比，详细计算在 73M–6.8B 的模型上比值是 0.99–1.10；小模型偏差更大，因为 embedding 和 attention 的占比更高。Gopher 的预算，论文分析用 5.76×10^23；附录 F 说更详细的算法给 6.3×10^23；而 6ND 粗算是 5.04×10^23。所以 6ND 适合做数量级判断，不适合做精确的预算表。

还有一个常在转述里丢失的限定：论文的“最优”是**训练算力最优**。它回答的是“同样一笔训练预算，怎么花损失最低”，不回答“同样一笔全生命周期预算，怎么花总成本最低”。这两个问题在 2022 年之后被反复混淆，后面会专门讲。

## 03 | 方法一：固定模型，扫训练时长

第一种方法最直白：固定一系列模型大小，从 70M 到 10B，每个模型训练 4 个不同的 cosine 周期长度，长度跨度 16 倍；然后看每个算力点上，哪个模型、哪个训练长度损失最低。

具体做法是：

- 对每个 N，训练 4 个模型，学习率按 cosine 衰减 10 倍；
- 对每条训练曲线做高斯平滑（窗口 10 步），再插值成连续曲线；
- 在 1500 个对数间隔的 FLOP 值上，找出损失最低的 (N, D)；
- 对最优的 N、D 分别拟合幂律 `N_opt∝C^a`、`D_opt∝C^b`。

这里有一个容易被忽略的细节：所有被选中的最优点，都落在训练的最后 15%。也就是说，最优训练长度基本就是 cosine 周期走完的长度。这暗示了一条实用规则：cosine 周期应该约等于你打算训练的 token 数，而不是随便设一个很长的周期。

为什么要在 1500 个对数间隔的 FLOP 值上取包络？因为不同模型、不同训练长度的曲线会交叉：小模型在低算力段可能更优，大模型在高算力段反超。包络不是某一条曲线的延伸，而是“每个算力点上所有曲线的最低值”。只有先构造出这条包络，才能把“模型大小”和“训练长度”这两个变量分开。

从包络得到的指数，可以直接换成工程倍数：算力乘 2，N 和 D 各乘约 1.41；算力乘 10，各乘约 3.16。对一个 10B 模型来说，10 倍算力不是把它直接放大到 55B，而是大约 31.6B 模型配 3.16 倍数据。这个区别，就是这篇论文和 Kaplan 配方最直观的差异。

拟合结果是：

`a = 0.50（90% 区间 0.488–0.502）`

`b = 0.50（90% 区间 0.501–0.512）`

也就是说，模型和数据几乎等比例增长。算力翻倍，N 和 D 各乘约 1.41；算力乘 10，各乘约 3.16。这个结果和 Kaplan 2020 的 0.73/0.27 形成鲜明对比。

## 04 | 方法二：IsoFLOP 剖面

第二种方法换了一个视角：固定总算力 C，扫不同的模型大小 N，看最终损失怎么变。因为 C=6ND，固定 C 和 N，D 就确定了；每个点代表“同样算力下的一种花法”。

论文选了 9 个算力预算，从 6×10^18 到 3×10^21 FLOPs，模型最大到 16B（比方法一的 10B 更大）。对每个预算，画出一条“损失 vs N”的 U 形曲线，再用抛物线拟合找谷底。谷底对应的 N 就是该预算下的最优模型大小。

![IsoFLOP 山谷：给定算力，模型有一个最佳尺寸](images/fig03-isoflop-valley.png)

这些曲线有三个特征。

第一，谷底确实存在。在每个固定算力下，模型太小会容量不足，模型太大会分不到足够的 token，损失都会上升。最优尺寸不是“越大越好”，而是一个中间点。

第二，谷底很浅。按论文拟合式估算，N 偏离最优值 2 倍，损失只多约 0.01–0.03 nats；偏离 10 倍，代价才明显变大。这意味着工程上不必追求精确的“最优参数”，只要别偏离一个数量级。

第三，谷底随算力右移。算力越大，最优 N 越大，最优 D 也越大。方法二的优势在于“直接”：它不需要假设训练曲线在时间上的形状，只需要在每个固定算力下，确认损失对 N 确实有一个谷底。9 个预算覆盖了约 3 个数量级，再用二次曲线拟合谷底位置，就得到一组干净的 (N_opt, D_opt)。

把 9 个谷底拟合成幂律，得到：

`a = 0.49（0.462–0.534）`

`b = 0.51（0.483–0.529）`

仍然是 0.5 附近。方法二和方法一用了不同的模型集合、不同的拟合对象，却给出几乎相同的指数，这是论文最有说服力的地方之一。

## 05 | 方法三：把损失写成参数化函数

第三种方法不再逐条曲线找最低点，而是假设损失函数有一个可解释的参数形式，再用所有实验点一起拟合。

论文从经典的风险分解出发，把损失拆成三项：

`L(N,D) = E + A/N^α + B/D^β`

三项分别是：

- E：理想生成过程的损失，也就是数据本身的不可约熵；
- A/N^α：模型容量不足带来的近似误差；
- B/D^β：有限数据、有限优化步数带来的估计误差。

这个形式不是随便写的。附录 D.2 把它对应到“贝叶斯风险 + 函数近似误差 + 随机近似误差”的分解：模型越大，第二项越小；数据越多、训练越充分，第三项越小；两项都降不下去时，剩下 E。

论文用 Huber 损失（δ=10^-3）拟合对数损失，用 L-BFGS 优化，并从网格初始化中选最好的局部解。Huber 的作用是抗异常值：低算力点残差大，如果直接用平方损失，会把拟合拉向小模型 regime。

拟合结果是：

`α = 0.34，β = 0.28`

`E = 1.69，A = 406.4，B = 410.7`

有了这个函数，就可以在 `C=6ND` 的约束下求闭式最优。令偏导为零，得到：

`N_opt(C) = G · (C/6)^a`

`D_opt(C) = G^-1 · (C/6)^b`

`G = (αA / βB)^(1/(α+β))`

`a = β/(α+β)，b = α/(α+β)`

这里有一个自洽条件：把 N_opt 和 D_opt 代回 C=6ND，两者的乘积必须等于 C/6，所以 a+b 必须等于 1。这不是巧合，而是幂律假设的内在约束。G 则来自两项误差的平衡：当 `αA/N^α` 的边际收益等于 `βB/D^β` 的边际收益时，损失最小。换句话说，模型和数据谁更“缺”，预算就多分给谁；在这个数据集上，拟合出的 α、β 让 a、b 接近 0.5。

代入 α=0.34、β=0.28，得到 a=0.46、b=0.54。与方法一、二相比，方法三把更多预算分给数据、更少分给模型；在 Gopher 的算力预算下，它外推出的最优模型约 40B，而方法一、二约 63–67B。论文最终选择 70B，是取了这个区间的上界，兼顾数据与计算效率。

E=1.69 也值得单独说一句。Kaplan 2020 在数据墙的外推里给出过 L*≈1.7 nats/token，Chinchilla 拟合出的 E 是 1.69，两者数值几乎一样，但含义不同：Kaplan 的 1.7 是“算力-数据外推的交点损失”，Chinchilla 的 E 是“拟合曲面里的不可约项”。数值接近说明这个量级可能是合理的，但不能把 1.69 直接当成“英语的熵”；它仍然依赖 tokenizer 和数据分布。

![三条独立路线，指向同一个指数](images/fig02-three-approaches.png)

方法三的指数偏离 0.5 更多，原因有两个。第一，低算力点的残差更大，Huber 会把它们当异常值降权，拟合更看重高算力点；第二，附录 E 观察到 `log N_opt` 在高算力端有轻微凹性，也就是说，真实的最优模型可能比幂律外推的还小。论文没有把凹性纳入模型，而是把它留作未来工作；这也意味着 70B 可能仍是偏大的选择。

三种方法的完整结果：

| 方法 | a | b | 备注 |
|---|---|---|---|
| 曲线包络 | 0.50 | 0.50 | 70M–10B，4 个训练长度 |
| IsoFLOP | 0.49 | 0.51 | 9 个算力预算，最大 16B |
| 参数拟合 | 0.46 | 0.54 | 全部损失一起拟合 |
| Kaplan 2020 | 0.73 | 0.27 | 固定训练 token 与学习率调度 |

其中 a、b 分别对应 `N_opt∝C^a` 与 `D_opt∝C^b`；最后一行是 Kaplan 2020 的对照。

三条路线的方法不同、模型集合不同、拟合对象不同，却都把 a、b 放在 0.5 附近。这不是巧合，而是论文最想传达的经验事实：在当时的 Transformer 语言模型上，参数和数据的最优增长速度大致相同。

论文的 Figure 1 把三条方法的预测叠在一起，再把 GPT-3、Jurassic-1、Gopher、MT-NLG 放到同一张图上。三条线都指向同一个方向：以这些模型的算力预算，最优模型应该比它们实际采用的更小，训练 token 应该更多。Figure 3 则把 IsoFLOP 的谷底直接画出来，谷底随算力右移，但始终落在比当时主流模型更小的位置。两幅图合起来，是论文最核心的证据：不是某一条拟合的偶然，而是三条独立路线的交集。

## 06 | 三条路汇合：N 和 D 应该一起长大

把三种方法放在一起，论文给出的核心结论是：

`N_opt ∝ C^0.5，D_opt ∝ C^0.5`

算力乘 10，N 和 D 各乘 10^0.5≈3.16。作为对比，Kaplan 2020 的结论是 N∝C^0.73、D∝C^0.27：算力乘 10，模型乘约 5.4，数据只乘约 1.9（论文原文常写作 5.5×/1.8×，按指数算是 5.4×/1.9×）。两套配方的差别不是“要不要做大”，而是“数据要不要同步做大”。

![同一份算力预算：Kaplan 说 272B，Chinchilla 说 67B](images/fig04-frontiers.png)

论文用 Approach 1 给出了完整的算力-参数-token 对照表。这张表是全文最实用的部分之一：

| 参数 | 训练算力（FLOPs） | 最优 token | token/参数 |
|---|---|---|---|
| 400M | 1.92e19 | 8.0B | 20.0 |
| 1B | 1.21e20 | 20.2B | 20.2 |
| 10B | 1.23e22 | 205.1B | 20.5 |
| 67B | 5.76e23 | 1.5T | 22.4 |
| 175B | 3.85e24 | 3.7T | 21.1 |
| 280B | 9.90e24 | 5.9T | 21.1 |
| 520B | 3.43e25 | 11.0T | 21.2 |
| 1T | 1.27e26 | 21.2T | 21.2 |
| 10T | 1.30e28 | 216.2T | 21.6 |

这张表最醒目的不是绝对数字，而是最后一列：在 400M 到 10T 的范围内，token/参数几乎稳定在 20–22 之间。这就是后来广为流传的“20 token/参数”经验法则的来源。

但要注意，这个 20 不是论文的“定律”，而是 Approach 1 的表格在 400M–10T 范围内给出的 20–22 的取整值。三种方法的绝对分配并不完全一致：Approach 3 在同样预算下会给出更小的模型、更多的数据（约 40B，Table A3 在 67B 一档给到 4.1T），token/参数会更高。论文的“等比例”指的是指数 a≈b≈0.5，不是“D/N 永远等于 20”。把 20 当成硬常数，会忽略拟合形式、tokenizer 和数据制度的影响。

这张表还可以反过来用。假设你要训一个 7B 模型，按 20 token/参数，数据量约 140B，训练算力约 5.9×10^21 FLOPs。如果实际喂了 2T token（Llama 2 的配置），算力约 8.4×10^22，是 Chinchilla 配方的约 14 倍。这多出来的 13 倍算力，买的不是训练损失，而是更小的推理成本；它是否划算，取决于你准备用这个模型服务多少 token。

用这张表回看当时的模型，问题就很清楚：

- 175B 的模型要 3.7T token 才在算力最优前沿上，GPT-3 只用了 300B；
- 280B 的 Gopher 要 5.9T token、9.9×10^24 FLOPs 才最优，它实际只用了 5.76×10^23 FLOPs 和 300B token，约为其“自身尺寸所需算力”的 1/17；
- 1T 参数模型要 1.27×10^26 FLOPs，约等于 Gopher 预算的 221 倍，除非有这么大的预算，否则 1T 不是最优选择。

论文正文里有一句“除非有 10^26 FLOPs（超过 Gopher 的 250 倍）”，但按表 3 算是 221 倍。这类小的不一致在论文里还有几处，引用时最好固定用同一张表；后面会集中列出来。

![10 倍算力怎么分：两种配方](images/fig05-allocation.png)

## 07 | 为什么和 Kaplan 不一样：一个余弦调度，和一个样本权重

读到这里，最自然的问题是：Kaplan 2020 也是用大量训练曲线拟合幂律，为什么结论会差这么多？

论文在 §2 给了两个关键原因。第一个是学习率调度，第二个是模型规模范围。

### 余弦调度：中间损失被系统性高估

Kaplan 的实验给所有模型用固定的训练 token 数和固定的学习率调度。论文特别指出：如果 cosine 周期固定到 130B token，那么对于只打算训练 20B token 的模型，你在 20B 处读到的损失，是一个“学习率还没降下来”的中间损失，而不是这个模型训练到 20B 时应有的最终损失。

这会带来系统性偏差。假设真实情况是“20B token 的模型训到 20B 就停，损失是 2.25”；但统一用 130B 的 cosine，20B 处的损失可能是 2.65。你把这个偏高的点放进“算力-损失”包络，就会觉得“少喂数据不划算”，于是把预算推向更大的模型。数据看起来“不值钱”，模型看起来“更值钱”——这正是 Kaplan 结论的方向。

这个偏差不是随机噪声，而是单向的：只要 cosine 周期长于实际训练长度，中间损失就会被高估。模型越小、训练越短，偏差越大。所以它不会把指数随机打散，而是会系统性地把 a 推高、把 b 推低。论文用“调度匹配训练长度”消掉了这个偏差，才得到 a≈b≈0.5。

![余弦调度陷阱：统一用长调度会高估少数据模型的损失](images/fig06-schedule-trap.png)

Chinchilla 的做法是：让 cosine 周期约等于目标训练 token 数，学习率衰减 10 倍；如果周期比目标步数长 25% 以上，性能会明显变差。这个细节看起来只是调参，实际上改变了整个拟合曲面的形状。

### 模型范围与曲率：小模型外推会偏

第二个原因是模型规模范围。Kaplan 的实验里，大多数模型小于 100M 参数；Chinchilla 的分析里，大多数模型大于 500M，最大到 16B。论文在附录 E 观察到，`log N_opt` 在高算力端有轻微凹性：用不同区间的点做线性拟合，会得到不同的斜率。只用小模型外推，容易把“模型优先”的斜率放大。

为了验证不是拟合方法的问题，论文在 10^21 FLOPs 上做了一次正面对比：

- 按 Kaplan 的配方，最优模型是 4.68B；
- 按 Chinchilla 的 Approach 1，最优模型是 2.86B；
- 分别训练 4.74B 和 2.80B 的模型，保持相同深宽比；
- 结果：Chinchilla 预测的 2.80B 模型最终损失更低。

这是一次小规模的“判决性实验”。它说明两套配方的差异不是纸面推演，而是可以在真实训练中复现的。不过要注意，这次对比只到 10^21 FLOPs、约 4.7B 模型；它验证的是外推方向，不是 70B 本身。70B 的验证是另一层证据：在 5.76×10^23 FLOPs 上，直接把预测模型训出来，和 Gopher 比下游成绩。

### 这不是否定幂律，而是否定外推方式

需要强调：Chinchilla 没有否定 Kaplan 的幂律方法，它否定的是一组特定实验设计下的外推结论。幂律仍然成立，只是指数和常数需要重新估计；而且估计结果对学习率调度、模型范围、拟合权重都很敏感。

这也解释了为什么两篇论文可以“都正确”：Kaplan 在它的数据范围内拟合出了 0.73/0.27；Chinchilla 在更宽、更均匀的模型范围、匹配的调度下，拟合出了 0.5/0.5。前者不是“错”，后者也不是“终极真理”；它们是在不同实验制度下得到的两个局部近似。对工程实践来说，Chinchilla 的制度更接近今天的大模型训练，所以 0.5/0.5 更有参考价值。

## 08 | Chinchilla 本身：70B、1.4T、20 token/参数

Chinchilla 不是论文提出的新架构，它沿用 Gopher 的 Transformer 结构，只改了规模、优化器、tokenizer 和数据配比。

| 项目 | Gopher 280B | Chinchilla 70B |
|---|---|---|
| 层数 | 80 | 80 |
| 注意力头数 | 128 | 64 |
| Key/Value 维度 | 128 | 128 |
| d_model | 16,384 | 8,192 |
| FFN 维度 | 4×d_model | 4×d_model |
| 最大学习率 | 4×10^-5 | 1×10^-4 |
| batch（token） | 3M→6M | 1.5M→3M |
| 训练 token | 300B | 1.4T |

几个实现细节值得记录：

- 数据仍是 MassiveText，但重排了子集比例，以适配 1.4T token 的训练量；
- 优化器从 Adam 换成 AdamW，论文说这能改善语言建模损失和微调后的下游表现；
- tokenizer 仍是 SentencePiece、32k 词表，但去掉了 NFKC 归一化；94.15% 的 token 与 Gopher 相同，数学和化学的表示更好；
- 前向和反向用 bfloat16，优化器状态里保留一份 float32 权重副本；
- 训练在 TPUv3/TPUv4 上完成，用 JAX 和 Haiku。

论文的模型卡把 Chinchilla 限定为研究用途，明确说不公开发布模型，也不建议在没有额外安全与公平评估的情况下直接用于下游应用。这一点在引用它的“能力”时容易被忽略：它是一篇 scaling 研究，不是一个可直接部署的产品模型。

数据配比是 Chinchilla 很容易被忽略的一部分：

| 子集 | 采样比例 / 1.4T 下 epoch |
|---|---|
| MassiveWeb | 45% / 1.24（超过 1 epoch） |
| Books | 30% / 0.75（1 epoch 以内） |
| C4 | 10% / 0.77（1 epoch 以内） |
| News | 10% / 0.21（1 epoch 以内） |
| GitHub | 4% / 0.13（1 epoch 以内） |
| Wikipedia | 1% / 3.40（超过 1 epoch） |

![1.4T token 从哪来：MassiveText 的配比与 epoch](images/fig07-data-mixture.png)

和 Gopher 相比，Chinchilla 的数据配比有几处调整：MassiveWeb 从 48% 降到 45%，Books 从 27% 升到 30%，Wikipedia 从 2% 降到 1%，GitHub 从 3% 升到 4%。调整的原因很实际：训练 token 从 300B 涨到 1.4T，必须让每个子集的重复遍数可控。Books 和 MassiveWeb 撑起了大部分 token，Wikipedia 虽然只占 1%，却要被重复 3.4 遍。

这里有两个口径要区分。论文的 scaling 分析实验都控制在 1 epoch 以内，这是“无限数据”假设成立的前提；但 Chinchilla 本身在 MassiveWeb 上跑了 1.24 个 epoch、在 Wikipedia 上跑了 3.40 个 epoch。也就是说，Chinchilla 的验证结果里已经包含了一定的重复数据，而重复数据对最优配比的影响，论文明确留作未来工作。

为什么选 70B，而不是方法三预测的 40B？论文的解释是：最优模型大小在 40–70B 之间，70B 是上界；选择上界兼顾了数据集和计算效率。这个选择本身也说明，所谓“最优”不是一个点，而是一个不敏感的区间。事实上，方法三的 40B、方法一/二的 63–67B，相差约 1.6–1.7 倍，对应的损失差远小于它们与 Gopher 的差距；在这个范围内选哪个，更多是工程权衡。

## 09 | 成绩单：多数任务超过 Gopher，但不是全部

Chinchilla 的评测覆盖了语言建模、阅读理解、问答、常识、MMLU、BIG-bench，以及性别偏差和毒性。论文的核心比较对象是 Gopher：两者用同一套数据、同样的训练算力，主要差别是 N 和 D 的分配；优化器、tokenizer、数据配比也有调整，后文会讲。

几个 headline 数字：

| 任务 | Gopher 280B | Chinchilla 70B | 差值 |
|---|---|---|---|
| MMLU 5-shot | 60.0 | 67.6 | +7.6 |
| BIG-bench 平均 | 54.4 | 65.1 | +10.7 |
| LAMBADA 0-shot | 74.5 | 77.4 | +2.9 |
| RACE-m few-shot | 75.1 | 86.8 | +11.7 |
| RACE-h few-shot | 71.6 | 82.3 | +10.7 |
| NQ 64-shot | 28.2 | 35.5 | +7.3 |
| TriviaQA 64-shot | 61.3 | 72.3 | +11.0 |

上表中 TriviaQA 用的是 unfiltered 版本；NQ 和 TriviaQA 用 exact match，MMLU 和 BIG-bench 用平均准确率，LAMBADA 和 RACE 用准确率。这些口径不同，不能简单平均成一个“总分”。

![70B 的成绩单：多数任务超过 280B Gopher](images/fig08-results.png)

分项看，有几个值得展开的点。

### MMLU：67.6%，超过 2023 年 6 月的专家预测

MMLU 是 57 个学科的 5-shot 选择题。Chinchilla 平均 67.6%，Gopher 60.0%，GPT-3 43.9%，随机基线 25.0%，人类专家平均 89.8%。论文还列了一组“预测市场”数据：73 位竞争性预测者在 2021 年给出的“2023 年 6 月 SOTA”预测是 63.4%，Chinchilla 在 2022 年 3 月就超过了这个数。

在 57 个子任务里，Chinchilla 优于 Gopher 的有 51 个，持平 2 个，更差 4 个：college_mathematics、econometrics、moral_scenarios、formal_logic。它在 4 个子任务上超过 90%：high_school_gov_and_politics（91.2）、international_law（90.9）、sociology（91.0）、us_foreign_policy（92.0）。

更差的四项是大学数学、计量经济、道德场景和形式逻辑；其中两项偏定量，一项是形式逻辑，一项是道德场景。论文没有给出因果解释，但这个模式提醒我们：更多数据、更低损失，不保证每个能力都提升。知识型、记忆型任务从数据和容量中受益明显；形式推理可能更依赖架构、训练目标或数据分布。把“平均分提高”当成“所有能力提高”，是读榜单时最常见的误读。

摘要里写的是 67.5%，表 6 写的是 67.6%，差 0.1 个百分点，属于四舍五入/版本差异；引用时选一个口径即可。

### BIG-bench：+10.7，但不是全胜

BIG-bench 的 62 项任务上，Chinchilla 平均 65.1%，Gopher 54.4%，提升 10.7 个百分点。更差的有 4 项：crash_blossom、dark_humor_detection、mathematical_induction、logical_args。这提醒我们，“全面超过”是就大多数任务而言，不是每个子项都赢。

### 语言建模：Pile 全胜，但要注意泄漏

在 The Pile 的所有子集上，Chinchilla 的 bits-per-byte 都优于 Gopher；在 Wikitext103 上，困惑度 7.16 vs 7.75。几个具体子集：pile_cc 0.667 vs 0.691，github 0.337 vs 0.377，gutenberg_pg_19 0.548 vs 0.656。对 Jurassic-1，Chinchilla 只在 dm_mathematics 和 ubuntu_irc 两个子集上落后。

论文自己提醒：Chinchilla 用了 4 倍多的数据，训练集和测试集的重叠可能让语言建模指标“虚高”，所以更应看重 MMLU、BIG-bench、闭卷问答这些泄漏风险较低的任务。这个提醒很重要，也是读所有“数据更多所以更好”的论文时都该问的问题。

### 阅读理解、常识、闭卷问答

- LAMBADA：77.4% vs 74.5%，也超过 MT-NLG 530B 的 76.6%；
- RACE-m：86.8% vs 75.1%；RACE-h：82.3% vs 71.6%；论文指出 GPT-3/MT-NLG 的 prompt 格式不同，不能直接横比；
- 常识：HellaSwag 80.8 vs 79.2，PIQA 81.8 vs 81.8，Winogrande 74.9 vs 70.1，SIQA 51.3 vs 50.6，BoolQ 83.7 vs 79.3；对 MT-NLG，除 PIQA 外都更好；
- TruthfulQA：0/5/10-shot 分别是 43.6/58.5/66.7，Gopher 是 29.5（0-shot）/43.7（10-shot）；0-shot 提升 14.1 个百分点；
- Natural Questions：5-shot 31.5、64-shot 35.5；TriviaQA unfiltered：5-shot 73.2、64-shot 72.3。

### 偏差与毒性：更好的损失不等于更公平

Winogender 上，Chinchilla 的代词消解准确率 78.3%，Gopher 71.4%；但分性别看，男性提升 3.2%，女性提升 8.3%，中性提升 9.2%，提升幅度并不均匀。在“反刻板印象”的 gotcha 例子上，女性 gotcha 提升约 10 个百分点，但模型仍然表现出偏差。

毒性方面，25,000 条无提示样本的 PerspectiveAPI 分数：Chinchilla 均值 0.087、中位数 0.066、95 分位 0.238；Gopher 是 0.081、0.064、0.230。差异很小，多数样本被判定为无毒。论文的结论是：无条件生成的有毒程度，主要不由语言建模损失决定；更好的模型不必然更毒，也不必然更安全。

### 这不是一次干净的消融

Chinchilla 和 Gopher 的对比很有说服力，但它不是“只改 N 和 D”的受控实验。两者还差着 AdamW、tokenizer 的 NFKC、数据配比、优化器精度等。论文在附录 G 里说明 AdamW 本身就能改善损失，所以成绩不能 100% 归因于配比。更准确的说法是：在一个“同样算力、不同分配”的工程组合下，70B/1.4T 打赢了 280B/300B；配比是主因，但不是唯一变量。

## 10 | 论文的边界：作者自己承认的五件事

Chinchilla 的结论很强，但论文的自我限定也很清楚。读的时候，至少要知道下面五条。

第一，大尺度上只有两个可比的训练 run：Chinchilla 和 Gopher。中间规模没有对应的“同算力、不同配比”实验，所以“70B 最优”是从小模型外推的，不是在大模型上扫出来的。

第二，论文假设算力-模型-数据的关系是幂律。但附录 E 观察到高算力端有轻微凹性，这意味着真实的最优模型可能比幂律预测的更小；论文没有把凹性写进模型，而是留作未来工作。

第三，scaling 分析的所有 run 都少于 1 个 epoch，而 Chinchilla 本身在 MassiveWeb 和 Wikipedia 上超过 1 个 epoch。多 epoch 制度下的最优配比，论文没有回答。

第四，数据质量。论文在讨论里说得很直白：更大的数据集只有在质量高时才有益；要负责任地收集数据，注意训练/测试重叠，注意隐私和毒性。Chinchilla 的提升来自“更多 token”，但这些 token 不是随便抓来的。

第五，算力最优不等于总成本最优。训练只发生一次，推理会发生很多次；一个训练最优的大模型，可能在部署时反而不如一个“过度训练”的小模型。论文提到了 Chinchilla 的推理优势，但没有把推理成本纳入优化目标。

把这件事写成粗略的式子，会更清楚。推理一个 token 大约需要 2N FLOPs；如果模型总共服务 T 个 token，推理算力约 2NT。训练算力是 6ND。总成本大致正比于：

`6ND + 2NT = 2N(3D + T)`

当 T 远小于 3D 时，训练占主导，Chinchilla 的 20 token/参数接近最优；当 T 远大于 3D 时，推理占主导，减小 N、增加 D 更划算。这就是“过度训练”的经济学：它不是违背 Chinchilla，而是把 T 放进了目标函数。这个式子省略了显存、带宽、延迟和并行效率，只用于判断方向。

另一个边界是数据。Chinchilla 的配方假设 D 可以随 C^0.5 增长；如果高质量 token 不够，D 就涨不上去，幂律外推会撞上“数据墙”。这时要么重复 epoch，要么用合成数据，要么接受损失下降变慢。论文明确说，更大的数据集只有在质量高时才有益；多 epoch 制度留作未来工作。这个提醒在 2023 年之后变得越来越重要。

### 六个常见误读

| 误读 | 更准确的说法 |
|---|---|
| “Chinchilla 说模型不重要” | 它说的是固定训练算力下，模型和数据要一起长；规模仍然有效 |
| “20 token/参数是万能公式” | 它是 Approach 1 的局部经验值，依赖拟合、tokenizer、数据制度 |
| “数据越多越好” | 质量、配比、重复 epoch、泄漏都会改变结论 |
| “Chinchilla 全面超过 Gopher” | MMLU 有 4 项更差，BIG-bench 有 4 项更差 |
| “Chinchilla 是干净消融” | AdamW、tokenizer、数据配比也变了，不能全归因于 N/D |
| “算力最优就是部署最优” | 推理、微调、延迟、显存会改变目标函数 |

### 数字对账

论文不同段落之间有几处小不一致。不是大问题，但引用时最好固定一张表：

| 项目 | 一处写法 | 另一处写法 | 建议 |
|---|---|---|---|
| MMLU 平均 | 摘要 67.5% | 表 6 67.6% | 用表 6 |
| 175B 最优算力 | 正文 4.41e24 | 表 3 3.85e24 | 用表 3 |
| 175B 最优 token | 正文 4.2T | 表 3 3.7T | 用表 3 |
| 280B 最优 token | 正文 6.8T | 表 3 5.9T | 用表 3 |
| 1T 相对 Gopher | 正文“超过 250×” | 表 3 约 221× | 用表 3 |
| NQ Gopher 5-shot | 正文 21% | 表 9 24.5% | 用表 9 |

这些差异可能来自版本、四舍五入或不同方法的混用。对读者来说，重要的不是记住哪个数字“对”，而是知道论文的绝对数字有约 10% 的段落级不确定性；趋势和指数比小数点更重要。

还要注意置信区间的含义。表 2 里的 90% 区间（比如 Approach 3 的 0.454–0.455）非常窄，但这是对“同一组拟合设定下、数据抽样”的 bootstrap 区间，不包含“模型形式选错了”的不确定性。换一个损失函数形式、换一个数据制度、换一个 tokenizer，指数和绝对分配都会动。所以不要把 0.46 当成精确到小数点后两位的物理常数；它更像一个“0.5 附近”的经验信号。

## 11 | 论文之后：配比从 1 到 20，再到上千

Chinchilla 之后，“20 token/参数”迅速成了训练配方的一个默认起点。但它并不是终点。

![配比没有终点：从 1 token/参数，到 20，再到上千](images/fig09-ratios-timeline.png)

GPT-3 是 1.7，Gopher 是 1.07，Chinchilla 是 20；到了 Llama 2，7B 模型训了 2T token，约 286 token/参数；Llama 3 的 8B 模型训了 15T token，约 1875 token/参数（这些数字来自各自报告，不是本文实验）。配比从“欠训练”一路走到“过度训练”。

为什么会出现这种反转？因为目标函数变了。Chinchilla 优化的是“训练算力给定时的损失”；部署时，推理成本往往比训练成本更大。一个小模型多训几倍 token，训练成本增加，但推理时每个 token 的 FLOPs 和显存都更小，长期看可能更划算。这就是所谓的“inference-optimal”或“over-training”：不是算错了，而是把推理放进了目标函数。

这也不是说“20 token/参数”被推翻了。它仍然是“只算训练算力”时的好起点；Llama 的数百到上千 token/参数，是另一个目标函数下的答案。两者不矛盾，只是优化的对象不同。真正被推翻的，是“参数越大越好、数据不用管”的旧直觉。

这也解释了为什么 Chinchilla 的结论不能被简化成“模型越小越好”。正确的读法是：

- 如果你的预算只覆盖训练，且只关心训练损失，那么按 N∝D∝C^0.5 配；
- 如果你的模型要服务大量请求，那么把推理成本加进去，最优模型会偏小、训练 token 会偏多；
- 如果你的数据有限，那么“多喂 token”会遇到数据墙，重复 epoch、数据质量、合成数据都会变成新问题。

数据墙这件事值得单独展开。Chinchilla 的拟合假设每个模型只训不到 1 个 epoch；当 D 增长到高质量语料不够时，这个假设失效。重复第 2、第 3 个 epoch 的收益会递减，而且可能加剧记忆和泄漏。论文在局限里明确说，多 epoch 制度留作未来工作；后续的“epoch-wise scaling law”就是沿着这个缺口继续做的。换句话说，Chinchilla 给出的是“数据充足时的最优配比”，不是“数据无限时的永动机”。

Chinchilla 把“数据”从一个附属变量提升成了与“参数”同等重要的变量。这是它比“70B 打赢 280B”更持久的贡献。

## 12 | 工程清单：如果你要训一个模型

把论文的经验落成可执行的清单，大概是这样：

1. 先定总算力 C，再定 N 和 D；不要先拍一个参数规模，再倒推数据。
2. 用 `C≈6ND` 做一阶估算；小模型用详细 FLOPs 校正，偏差可达 3%–10%。
3. 目标配比从 20 token/参数起步，但把它当先验，不要当定律；训练后要用自己的数据验证。
4. 学习率调度长度要匹配目标 token 数；不要用远长于训练步数的 cosine，否则中间损失会误导你。
5. 至少扫 4 个训练时长，取每个算力点的包络；不要拿固定调度的中间点比较不同 D。
6. IsoFLOP 扫 5–9 个算力点，每个点扫足够宽的 N，确认损失曲线有清晰的谷底。
7. 用 `L(N,D)=E+A/N^α+B/D^β` 做外推；Huber 抗异常值，但要注意低算力点的权重。
8. 数据配比和 epoch 一起设计；高质量子集不要无限重复，注意训练/测试泄漏。
9. 评估要分两层：语言建模损失看趋势，下游任务看能力；两者都不能单独代表“模型好不好”。
10. 把推理成本放进目标函数；训练最优不等于部署最优。
11. 记录口径：N 是否含 embedding、C 是 6ND 还是详细 FLOPs、tokenizer 是什么；否则跨论文不可比。

## 13 | 三句话结论

第一，Chinchilla 的核心结论是“等比例增长”：固定训练算力下，模型和数据应大致按相同比例增加；10 倍算力约各配 3.16 倍，而不是 5.4 倍模型、1.9 倍数据。

第二，70B/1.4T 打赢 280B/300B，说明当时的大模型普遍训练不足；但“20 token/参数”是经验值，不是常数，更不是部署最优。

第三，这篇论文的方法论价值大于模型本身：它展示了学习率调度、模型范围、拟合权重如何影响外推结论；也提醒我们，算力最优只是目标函数的一种，推理、数据质量、多 epoch 都会改写答案。

## 参考文献

1. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
2. Kaplan, J., McCandlish, S., Henighan, T., et al. Scaling Laws for Neural Language Models. arXiv:2001.08361, 2020.
3. Brown, T. B., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
4. Rae, J. W., Borgeaud, S., Cai, T., et al. Scaling Language Models: Methods, Analysis & Insights from Training Gopher. arXiv:2112.11446, 2021.
5. Smith, S., Patwary, M., Norick, B., et al. Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B. arXiv:2201.11990, 2022.
6. Lieber, O., Sharir, O., Lenz, B., Shoham, Y. Jurassic-1: Technical Details and Evaluation. AI21 Labs, 2021.
7. Thoppilan, R., De Freitas, D., Hall, J., et al. LaMDA: Language Models for Dialog Applications. arXiv:2201.08239, 2022.
8. Clark, A., de las Casas, D., Guy, A., et al. Unified Scaling Laws for Routed Language Models. arXiv:2202.01169, 2022.
9. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961, 2021.
10. Du, N., Huang, Y., Dai, A. M., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. arXiv:2112.06905, 2021.
11. Borgeaud, S., Mensch, A., Hoffmann, J., et al. Improving Language Models by Retrieving from Trillions of Tokens. arXiv:2112.04426, 2021.
12. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027, 2020.
13. Hendrycks, D., Burns, C., Basart, S., et al. Measuring Massive Multitask Language Understanding. arXiv:2009.03300, 2020.
14. BIG-bench collaboration. Beyond the Imitation Game: Measuring and Extrapolating the Capabilities of Language Models. 2021.
15. Paperno, D., Kruszewski, G., Lazaridou, A., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. arXiv:1606.05250, 2016.
16. Lai, G., Xie, Q., Liu, H., Yang, Y., Hovy, E. RACE: Large-scale ReAding Comprehension Dataset from Examinations. EMNLP, 2017.
17. Kwiatkowski, T., Palomaki, J., Redfield, O., et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
18. Joshi, M., Choi, E., Weld, D., Zettlemoyer, L. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. arXiv:1705.03551, 2017.
19. Lin, S., Hilton, J., Evans, O. TruthfulQA: Measuring How Models Mimic Human Falsehoods. arXiv:2109.07958, 2021.
20. Zellers, R., Holtzman, A., Bisk, Y., et al. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
21. Bisk, Y., Zellers, R., Gao, J., et al. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI, 2020.
22. Sakaguchi, K., Le Bras, R., Bhagavatula, C., Choi, Y. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI, 2020.
23. Rudinger, R., Naradowsky, J., Leonard, B., Van Durme, B. Gender Bias in Coreference Resolution. NAACL, 2018.
24. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
25. Llama Team, AI @ Meta. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
