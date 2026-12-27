# DeepSeekMoE 论文精读：细粒度专家、共享专家与 40% 算力的 MoE

> 逐节拆解 2024 年 1 月的《DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models》
>
> 适合读者：想搞清 MoE 的参数量与算力账、想知道“专家为什么不专业化”、想理解 V2/V3 的 MoE 从哪里来的读者

2024 年 1 月 11 日，DeepSeek-AI 与北京大学、清华大学、南京大学的研究者把《DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models》挂上 arXiv（2401.06066）。距离 DeepSeek LLM 的 67B 报告只过去六天。那篇报告在结尾把 MoE 列为下一步；这一篇就是那一步的答案。

论文的主线不是“又一个 MoE 模型”，而是一个诊断加两个动作。诊断是：传统 MoE 的专家并不专业化，存在知识混合（knowledge hybridity）和知识冗余（knowledge redundancy），所以 MoE 拿不到它本该拿到的上界。两个动作是：把专家切细（fine-grained expert segmentation），再把公共知识交给一组永远在线的共享专家（shared expert isolation）。两个动作都不增加总参数，也不增加每 token 的算力，它们做的是重新分配。

结论按规模分三档。2B 的验证模型追平了专家参数和算力都是自己 1.5 倍的 GShard 2.9B，并且几乎贴住同总参数稠密模型这个 MoE 的理论上界；16B 模型在 2T token 上训练，用约 40% 的算力追平 DeepSeek 7B 和 LLaMA2 7B；145B 的初步模型只训了 245B token，就用 28.5% 的算力追平 DeepSeek 67B，半激活版本更是压到 18.2%。16B 的 checkpoint 开源，单张 40GB 显卡可以部署。

这篇精读按论文结构走：先算 MoE 的账，再拆两种病症、两个动作和两个负载均衡损失，然后依次看 2B 验证、上界对比、消融、专业化探针、16B、SFT 对齐、145B，最后讨论局限和后视镜。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models |
| 作者 | Damai Dai、Chengqi Deng、Chenggang Zhao 等，DeepSeek-AI 与北大/清华/南大 |
| 发表 | 2024 年 1 月 11 日，arXiv:2401.06066v1 |
| 验证模型 | DeepSeekMoE 2B：9 层、d 1280、1 共享 + 63 路由专家、7 个路由激活 |
| 主模型 | DeepSeekMoE 16B：28 层、d 2048、2 共享 + 64 路由专家、6 个路由激活 |
| 初步大模型 | DeepSeekMoE 145B：62 层、d 4096、4 共享 + 128 路由专家、12 个路由激活 |
| 数据 | 2B 用 100B token、8K 词表；16B 用 2T token、100K 词表；145B 只训 245B token |
| 训练框架 | HAI-LLM；张量并行、ZeRO、PipeDream 流水并行、专家并行；CUDA/Triton 自定义 kernel |
| 关键结论 | 16B 用约 40% 算力追平 7B 稠密模型；145B 用 28.5%（或 18.2%）算力追平 67B |

论文的一句话结论是：

**MoE 的问题不是“参数不够多”，而是“多出来的参数没有被专业化地使用”；把专家切细、把公共知识隔离到共享专家，能在总参数和每 token 算力都不变的前提下，让 MoE 逼近同总参数稠密模型这个理论上界，并把这种优势从 2B 一路带到 145B。**

三个关键数字：

- 40.5%：DeepSeekMoE 16B 每 4K token 74.4T FLOPs，DeepSeek 7B 是 183.5T；对 LLaMA2 7B 是 39.6%；
- 1.808 对 1.806：2B 的 DeepSeekMoE 在 Pile 损失上几乎追平 Dense×16 上界，而后者每 2K token 要花 24.6T FLOPs，DeepSeekMoE 只要 4.3T；
- 18.2%：145B 的半激活版本 142B，只用 DeepSeek 67B 18.2% 的算力，就在论文的评测集上打平。

![DeepSeekMoE 的位置](images/fig01-problem.png)

*图 1：传统 MoE 的两个结构性问题是知识混合与知识冗余；它们让 MoE 拿不到“同总参数稠密模型”这个理论上界。DeepSeekMoE 的两个动作，都是针对这两处浪费。*

## 01 | 先算账：MoE 到底省了什么

标准 Transformer 的每一层是“自注意力 + FFN”。MoE 的做法是把指定层里的 FFN 换成一排专家，每个专家结构上还是一个 FFN，再由路由器给每个 token 挑几个专家。论文第 2 节给的通用形式是：

- 第 l 层先做自注意力：u_t = SelfAtt(上一层输出) + 上一层输出；
- 再把 FFN 换成专家求和：h_t = Σ_i g_i,t · FFN_i(u_t) + u_t；
- 门控 g_i,t 只在 top-K 里非零，s_i,t = softmax_i(u_tᵀ e_i)。

这里 N 是专家总数，K 是每个 token 激活的专家数。关键在最后一句：g 是稀疏的，所以每个 token 只在 K 个专家里计算。总参数按 N 算，算力按 K 算。MoE 的整个承诺，就是把这个比值做大。

| 架构 | 路由方式 | 总参数 | 激活参数 | 每 2K token FLOPs |
|---|---|---|---|---|
| Dense | 无 | 0.2B | 0.2B | 2.9T |
| Hash Layer | top-1 固定哈希 | 2.0B | 0.2B | 2.9T |
| Switch Transformer | top-1 可学习 | 2.0B | 0.2B | 2.9T |
| GShard | top-2 可学习 | 2.0B | 0.3B | 4.3T |
| DeepSeekMoE | top-8（细粒度）+ 共享 | 2.0B | 0.3B | 4.3T |

这张表是论文 2B 验证实验的起点。Hash 和 Switch 用 top-1，所以激活参数和稠密基线一样是 0.2B；GShard 用 top-2，激活参数变成 0.3B，算力也跟着从 2.9T 涨到 4.3T。DeepSeekMoE 的激活参数和算力与 GShard 完全相同，这是后面所有对比的前提：**它赢 GShard 不是靠多花算力，而是靠同样算力下的参数组织方式。**

三个尺寸把这个比值稳定在 6 倍左右：2B 是 2.0B / 0.3B ≈ 6.7 倍，16B 是 16.4B / 2.8B ≈ 5.9 倍，145B 是 144.6B / 22.2B ≈ 6.5 倍。半激活的 142B 把这个比值拉到 11.7 倍，这是它能把算力压到 18.2% 的原因。

这里要区分两种成本。MoE 省的是**每 token 的算力**：激活参数少，前向和反向的矩阵乘就少，延迟和吞吐受益。它不省**显存**：16.4B 参数仍然要全部放下，只是不参与当前 token 计算的专家可以放到别的设备上，或者靠更紧的切分塞进 40GB。它也不省**通信**：token 要被路由到不同设备上的专家，all-to-all 的开销随专家并行度上升。所以“40% 算力”从来不等于“40% 成本”，后者还要算显存、带宽和调度。

但账算得漂亮，不等于模型就一定强。MoE 论文反复出现的一个现象是：同样总参数的 MoE，往往打不过稠密模型。论文把原因归结为专家的“专业化程度不够”。

## 02 | 两种病症：知识混合与知识冗余

论文第 1 节把问题拆成两个。

**知识混合（knowledge hybridity）**：传统 MoE 的专家数通常只有 8 或 16 个。每个 token 被分到某个专家后，这个专家要处理的 token 覆盖的知识类型非常杂。一个专家被迫在同样的参数里同时装下“法律条文”“Python 代码”“日常对话”，这些知识很难被同时用好。专家名义上存在，实际上是一个小号的稠密 FFN。

**知识冗余（knowledge redundancy）**：不同专家处理的 token 仍然需要一些共同的基础知识。结果多个专家各自在自己的参数里学了一遍同样的东西。参数总量上去了，有效容量没有上去。

这两个问题合起来，就是论文标题里的“expert specialization”反面：专家没有变成专家，只是把一个大 FFN 切成了几份，每份都在做类似的事。

举个具体的例子。假设语料里同时有 Python 函数、合同条款和客服对话，而 MoE 只有 8 个专家。一个 token 被路由到 3 号专家后，3 号专家要在同一组权重里同时处理缩进、法条编号和口语语气。这不是它不想专精，而是它接到的 token 不允许它专精。反过来，如果每个专家只负责很窄的一块，多个专家又可能都在学“英语语法”这种所有 token 都需要的东西，于是同一份知识在几十个专家里各存一遍。

需要说明的是，这两条是论文提出的假设，不是已经被普遍证实的定律。论文后面的证据是间接的：先证明新架构在同参数同算力下更强，再用三个探针说明“专家确实更不可替代”。这个证据链的说服力，取决于你是否接受“更不可替代 = 更专业化”这个映射。第 10 节会仔细拆这三个探针。

## 03 | 动作一：细粒度专家切分

第一个动作是**在总参数和总算力都不变的前提下，把每个专家切小，同时激活更多个**。

具体做法：把每个专家 FFN 的中间隐藏维降到原来的 1/m，于是专家数从 N 变成 mN；为了保持算力不变，激活数从 K 变成 mK。公式上就是把 top-K 换成 top-mK：

- h_t = Σ g_i,t · FFN_i(u_t) + u_t，求和范围 i = 1…mN；
- g_i,t 在 top-mK 的集合里取 s_i,t，其余为 0。

论文用 N=16 举例。传统 top-2 只能产生 C(16,2)=120 种激活组合；把每个专家切成 4 份后，64 个专家里激活 8 个，组合数是 C(64,8)=4,426,165,368，约为原来的 3,700 万倍。组合空间变大，意味着路由器可以用更精确的组合去匹配 token 的知识需求。

| 配置 | 专家数 | 激活数 | 单个专家大小 | 总专家参数 | 激活专家参数 |
|---|---|---|---|---|---|
| 传统 top-2 | 16 | 2 | 1.0 × FFN | 16 × FFN | 2 × FFN |
| 细粒度 top-8 | 64 | 8 | 0.25 × FFN | 16 × FFN | 2 × FFN |

这张表是理解 DeepSeekMoE 的关键：**切分不改变任何总量，只改变颗粒度。** 16 个 1.0 的专家变成 64 个 0.25 的专家，总参数还是 16 个 FFN，激活参数还是 2 个 FFN。变的是“这 2 个 FFN 的算力由几个专家、以什么组合来花”。

直觉上，这像把一整块积木换成乐高。原来只能从 16 块大积木里挑 2 块，现在可以从 64 块小积木里挑 8 块，拼出更贴合的形状。代价是路由和通信更碎：专家越多，all-to-all 的调度越复杂，单个专家的矩阵乘越小、GPU 利用率越低。论文在 16B 时停在 0.25，理由就是“过度细小的专家会降低计算效率”；到 145B 才把粒度降到 0.125，因为大模型承受得起。

路由器的决策也变了。原来是在 16 个候选里选 2 个，现在是在 64 个候选里选 8 个；候选更多、单个专家更窄，单次路由错误的代价理论上更小（选错一个只损失 0.25 个 FFN 的容量），但组合空间和负载均衡的难度都上去了。这解释了为什么细粒度切分必须和均衡损失一起用：切得越细，越容易出现少数专家吃掉大部分 token 的坍缩。

## 04 | 动作二：共享专家隔离

第二个动作是**留出 K_s 个专家，不管路由结果如何，每个 token 都必然经过它们**。

在细粒度切分的基础上，把前 K_s 个专家设为共享专家，路由只在剩下的 mN − K_s 个里做，激活数从 mK 降到 mK − K_s，总算力仍然不变：

- h_t = Σ FFN_i(u_t) + Σ g_i,t · FFN_i(u_t) + u_t，前者是共享专家（i = 1…K_s），后者是路由专家（i = K_s+1…mN）；
- 路由集合是 {K_s+1, …, mN} 里的 top-(mK − K_s)。

这样，公共知识有了专门的存放位置，路由专家不必再各自学一遍。共享专家永远在线，相当于一个“底座 FFN”；路由专家只负责差异化的部分。论文的说法是：压缩公共知识、缓解路由专家之间的冗余、提高参数效率。

共享专家的原型可以追溯到 DeepSpeed-MoE（Rajbhandari 等，2022）。论文自己明确承认了这一点，区别在于 DeepSpeed-MoE 是从工程角度引入，DeepSeekMoE 是从算法角度设计。这句话既是学术礼貌，也是定位：DeepSeekMoE 的价值不在于“第一个想到共享专家”，而在于把它和细粒度切分组合成一套可扩展的默认配置。

三个尺寸的共享/路由配比：

| 模型 | 共享专家 | 路由专家 | 激活路由 | 共享 : 激活路由 |
|---|---|---|---|---|
| 2B | 1 | 63 | 7 | 1 : 7 |
| 16B | 2 | 64 | 6 | 1 : 3 |
| 145B | 4 | 128 | 12 | 1 : 3 |

这里有一个容易被忽略的细节：2B 主模型用的是 1:7，而 16B 和 145B 用的是 1:3。1:3 来自 2B 上的消融（第 9 节），论文发现 1:7、1:3、1:1 的 Pile 损失分别是 1.808、1.806、1.811，差异很小，1:3 只是“边际更好”，于是放大时沿用。也就是说，**共享专家的数量不是一个敏感超参数**；真正重要的是“有”共享专家，而不是“有几个”。

共享专家还有一层优化上的好处。一个合理的解释是：它是一条永远在线的梯度通路。路由专家的梯度只来自被分到的那部分 token，共享专家的梯度来自所有 token，公共特征因此能被更稳定地学到。论文没有从优化角度展开这个论证，但“拿掉共享专家、损失从 1.808 涨到 2.414”这个结果，和“共享专家承担了稳定的基础表示”是一致的。

![DeepSeekMoE 的两个动作](images/fig02-architecture.png)

*图 2：三行是同一笔预算的三种花法。传统 top-2 在 16 个 1.0 专家里选 2 个；细粒度切分在 64 个 0.25 专家里选 8 个；共享专家隔离再把其中一个变成永远在线、其余 7 个由路由选择。总专家参数始终是 16 个 FFN，激活始终是 2 个 FFN。*

## 05 | 负载均衡：两个损失，两种目的

路由是学出来的，学出来的路由会偷懒：模型可能一直只选少数几个专家，其余专家得不到训练，这叫路由坍缩（routing collapse）。如果专家分布在不同设备上，负载不均还会直接变成计算瓶颈。论文用两个损失分别处理这两件事。

**专家级均衡损失**，目的是防止坍缩：

- L_ExpBal = α₁ · Σ_i f_i · P_i；
- f_i = N′ / (K′T) · Σ_t 1(token t 选中专家 i)；
- P_i = (1/T) · Σ_t s_i,t。

其中 N′ = mN − K_s，K′ = mK − K_s。f_i 是专家 i 实际分到的 token 比例，P_i 是它的平均门控分数，两者相乘再求和，越不均衡值越大。

**设备级均衡损失**，目的是让每张卡算得一样多：

- L_DevBal = α₂ · Σ_i f′_i · P′_i；
- f′_i 是第 i 组设备的平均 f，P′_i 是该组设备的 P 之和。

论文的调参哲学很明确：**α₁ 要小，α₂ 可以大**。专家级约束太强会伤害模型性能，所以只用来防坍缩；设备级约束不影响路由的语义，只影响算力分布，所以可以放心加大。

| 模型 | 专家级 α₁ | 设备级 α₂ | 是否丢 token | 并行方式 |
|---|---|---|---|---|
| 2B | 0.01 | 不使用 | 不丢 | 单卡，全部专家在一张卡上 |
| 16B | 0.001 | 不使用 | 不丢 | 流水并行，每层专家在同一设备 |
| 145B | 0.003 | 0.05 | 不丢 | 流水 + 专家并行，路由专家分到 4 个设备 |

16B 的 α₁ 只有 0.001，论文给的理由很实在：在他们的并行策略下，提高专家级均衡因子并不能提升计算效率，反而会损害模型性能。这句话对做 MoE 工程的人很有用——均衡损失不是越大越好，它和并行方式绑在一起。

还有一个工程细节：16B 和 145B 都只把除第一层以外的 FFN 换成 MoE。原因是第一层的负载均衡收敛特别慢，留在稠密层更稳。V3 后来把这个经验扩展成“前三层保持稠密”。

## 06 | 2B 验证：怎么用最小的代价排架构

在放大之前，论文先用一个便宜的模型把架构排序。设置如下：

| 项目 | 设置 |
|---|---|
| 层数 / 隐藏维 | 9 层 / 1,280 |
| 注意力 | 10 个头，每头 128 维 |
| 词表 | 8K BPE |
| 训练 token | 100B |
| 序列长度 / batch | 2K / 2K 条序列，每步 4M token |
| 训练步数 | 25,000 |
| 学习率 | 1.08e-3，warmup + 阶梯衰减 |
| 专家预算 | 总专家参数 = 16 × 标准 FFN；激活专家参数 = 2 × 标准 FFN |
| 总参数 / 激活参数 | 约 2.0B / 约 0.3B |

所有 FFN 都换成 MoE 层；所有可学习参数用 0.006 标准差初始化；AdamW，β₁=0.9、β₂=0.95、weight decay 0.1；梯度裁剪 1.0；不用 dropout；不丢 token。

这个规模的选择很务实：2B 总参数、0.3B 激活，单卡能放下，100B token 几天能跑完，足够把 Dense、Hash、Switch、GShard、DeepSeekMoE 放在同一张表里比较。代价是绝对分数很低，HumanEval 只有个位数，这些数字只用来排序，不用来判断能力。

## 07 | 2B 结果：同参数同算力下的碾压

下表是论文 Table 1 的完整结果（NQ 指 NaturalQuestions）：

| 指标 | Dense | Hash | Switch | GShard | DeepSeekMoE |
|---|---|---|---|---|---|
| Pile 损失 | 2.060 | 1.932 | 1.881 | 1.867 | **1.808** |
| HellaSwag（0-shot） | 38.8 | 46.2 | 49.1 | 50.5 | **54.8** |
| PIQA（0-shot） | 66.8 | 68.4 | 70.5 | 70.6 | **72.3** |
| ARC-easy（0-shot） | 41.0 | 45.3 | 45.9 | 43.9 | **49.4** |
| ARC-challenge（0-shot） | 26.0 | 28.2 | 30.2 | 31.6 | **34.3** |
| RACE-middle（5-shot） | 38.8 | 38.8 | 43.6 | 42.1 | **44.0** |
| RACE-high（5-shot） | 29.0 | 30.0 | 30.9 | 30.4 | **31.7** |
| HumanEval（0-shot） | 0.0 | 1.2 | 2.4 | 3.7 | **4.9** |
| MBPP（3-shot） | 0.2 | 0.6 | 0.4 | 0.2 | **2.2** |
| TriviaQA（5-shot） | 4.9 | 6.5 | 8.9 | 10.2 | **16.6** |
| NQ（5-shot） | 1.4 | 1.4 | 2.5 | 3.2 | **5.7** |

三组观察：

第一，稀疏架构明显强于同激活参数的稠密基线。Dense 的 Pile 损失 2.060，Hash 和 Switch 都在 1.9 以下。这说明“多出来的参数”本身是有用的，即使路由很粗糙。

第二，GShard 比 top-1 的 Switch 略强，因为它多激活了一个专家，算力从 2.9T 涨到 4.3T。这是用算力换性能，符合预期。

第三，DeepSeekMoE 在总参数、激活参数、算力都与 GShard 相同的情况下，11 项指标全胜。差距最大的是知识密集型任务：TriviaQA 16.6 对 10.2，高了 63%；NaturalQuestions（NQ）5.7 对 3.2，高了 78%；HellaSwag 54.8 对 50.5。Pile 损失低 0.059。

这组结果的说服力在于控制变量干净：同一个语料、同一套超参、同样的总参数和算力。它证明的不是“MoE 好”，而是“在 MoE 内部，专家的组织方式很值钱”。

读这张表还要记住两点。第一，绝对分数很低，2B 模型在 HumanEval 上只有 4.9，任何单项的 1–2 分差距都可能受评测噪声影响；有意义的是方向的一致性，不是单点。第二，11 项全胜里，知识题（TriviaQA、NaturalQuestions、HellaSwag）的差距最大，这和“专家参数主要加在 FFN、FFN 负责知识记忆”的解释一致，也预告了 16B 的偏科。

## 08 | 上界：2B 模型离“理论最好”有多远

MoE 有一个天然的上界：如果所有专家都被激活，它就退化成一个大稠密模型。所以“同总参数的稠密模型”就是 MoE 参数容量的天花板。论文做了两组对比。

### 8.1 对比更大的 GShard

| 指标 | GShard×1.5 | Dense×16 | DeepSeekMoE |
|---|---|---|---|
| 专家大小 | 1.5 × FFN | 1.0 × FFN | 0.25 × FFN |
| 专家数（共享 + 路由） | 0 + 16 | 16 + 0 | 1 + 63 |
| 激活专家（共享 + 路由） | 0 + 2 | 16 + 0 | 1 + 7 |
| 总专家参数 | 2.83B | 1.89B | 1.89B |
| 激活专家参数 | 0.35B | 1.89B | 0.24B |
| 每 2K token FLOPs | 5.8T | 24.6T | 4.3T |
| Pile 损失 | 1.808 | 1.806 | 1.808 |
| HellaSwag | 54.4 | 55.1 | 54.8 |
| PIQA | 71.1 | 71.9 | 72.3 |
| ARC-easy | 47.3 | 51.9 | 49.4 |
| ARC-challenge | 34.1 | 33.8 | 34.3 |
| RACE-middle | 46.4 | 46.3 | 44.0 |
| RACE-high | 32.4 | 33.0 | 31.7 |
| HumanEval | 3.0 | 4.3 | 4.9 |
| MBPP | 2.6 | 2.2 | 2.2 |
| TriviaQA | 15.7 | 16.5 | 16.6 |
| NQ | 4.7 | 6.3 | 5.7 |

对 GShard×1.5，DeepSeekMoE 的 Pile 损失完全打平（1.808），单项互有胜负：PIQA、ARC-challenge、HumanEval、TriviaQA 略高，RACE 和 NQ 略低。但成本差得很远：激活专家参数 0.24B 对 0.35B，算力 4.3T 对 5.8T。也就是说，**DeepSeekMoE 用约 74% 的算力，买到了 GShard 1.5 倍专家规模的效果。**

对 Dense×16，DeepSeekMoE 的 Pile 损失只差 0.002（1.808 对 1.806），大部分单项在 1 分以内。这个 Dense×16 不是普通的稠密模型，它是用 16 个共享专家刻意构造出来的“同总 FFN 参数”上界，算力是 DeepSeekMoE 的 5.7 倍（24.6T 对 4.3T）。论文的结论是：在 2B 参数、100B token 这个规模上，DeepSeekMoE 已经贴着 MoE 的理论上界。

### 8.2 更大的对照组

附录 B 还有两组对比。GShard×1.2 的总专家参数 2.3B，Pile 1.824；DeepSeekMoE 用 1.9B 总专家参数做到 1.808。Dense×4 的总专家参数 0.47B，Pile 1.908；DeepSeekMoE 明显更好。

| 指标 | GShard×1.2 | GShard×1.5 | DeepSeekMoE |
|---|---|---|---|
| 总专家参数 | 2.3B | 2.8B | 1.9B |
| 激活专家参数 | 0.28B | 0.35B | 0.24B |
| Pile 损失 | 1.824 | 1.808 | 1.808 |
| HellaSwag | 53.7 | 54.4 | 54.8 |
| ARC-easy | 46.8 | 47.3 | 49.4 |
| HumanEval | 3.7 | 3.0 | 4.9 |
| TriviaQA | 15.2 | 15.7 | 16.6 |

到 13B 总参数、同样是 100B token 时，优势更明显：

| 指标 | GShard×1.2 | GShard×1.5 | DeepSeekMoE 13B |
|---|---|---|---|
| 总专家参数 | 15.9B | 19.8B | 13.3B |
| 激活专家参数 | 2.37B | 2.82B | 2.05B |
| HellaSwag | 66.6 | 67.7 | 69.1 |
| ARC-easy | 56.8 | 56.8 | 58.8 |
| HumanEval | 6.1 | 6.1 | 9.8 |
| TriviaQA | 36.5 | 36.7 | 38.2 |

13B 的 DeepSeekMoE 比 GShard×1.5 少了 33% 的总专家参数、27% 的激活专家参数，却在多数指标上领先，HumanEval 9.8 对 6.1。论文的说法是“even outperform GShard×1.5 distinctly”。这条曲线说明，架构优势没有随规模消失，反而在变大。

需要克制的一点：这些“上界”结论都建立在 2B–13B、100B token 的验证实验上。论文自己在 4.3 节写的是“at least at the scale of about 2B parameters and 100B training tokens”。16B 和 145B 没有再和 Dense×16 对比，所以“贴近上界”不能直接外推到 145B。

![2B 实验账本](images/fig03-ledger.png)

*图 3：2B 验证的损失与算力。DeepSeekMoE 用 4.3T FLOPs 追平了 5.8T 的 GShard×1.5 和 24.6T 的 Dense×16；Dense×16 的激活专家参数是它的 7.9 倍。*

## 09 | 消融：两个动作各值多少

第 4.4 节用 Figure 3 做消融，所有对比模型的总参数和激活参数都相同。三组结论：

**共享专家隔离**：在 GShard 的基础上隔离一个共享专家，多数指标提升。注意这里不是和 DeepSeekMoE 比，而是和 GShard 比，所以它单独验证了“共享”这一步。

**细粒度切分**：把每个专家切成 2 份或 4 份，得到 32 个（1 共享 + 31 路由）或 64 个（1 共享 + 63 路由）专家。粒度越细，整体性能持续提升。

**共享/路由比例**：在 64 专家、激活数不变的条件下，隔离 1、2、4 个共享专家，Pile 损失分别是 1.808、1.806、1.811。差异在千分位，说明比例不敏感；论文因为 1:3 边际最好，放大时采用 2 共享 + 6 激活路由。

论文 Figure 3 只给了归一化后的柱状图，没有给逐项数字。这是论文的一个小遗憾：能看出趋势，不能精确引用每一项的增益。

## 10 | 专业化证据：三个探针

“专家更专业”是一个很难直接测量的命题。论文没有去可视化专家学到了什么，而是设计了三个行为探针。

### 10.1 探针一：屏蔽最强的路由专家

做法：对每个 token，屏蔽掉路由概率最高的一定比例的专家，再从剩下的里选 top-K，看 Pile 损失怎么变。对照组是 GShard×1.5，因为它在不屏蔽时和 DeepSeekMoE 的 Pile 损失相同（都是 1.808），比较是公平的。

结果：DeepSeekMoE 对屏蔽更敏感，损失上升更快。论文的解读是：如果专家之间冗余，屏蔽一个，别的专家能补上；DeepSeekMoE 补不上，说明每个路由专家都不可替代，冗余更低。

这个推理有一个替代解释：敏感也可能是脆弱。一个专家被屏蔽就崩，可能是因为它承载了过多关键知识，而不是因为它专业。论文没有排除这种解释，但它和后面的探针组合起来，至少说明 DeepSeekMoE 的专家分工比 GShard 更“硬”。

### 10.2 探针二：拿掉共享专家

做法：禁用共享专家，同时多激活一个路由专家，保持算力不变。

结果：Pile 损失从 1.808 涨到 2.414，涨幅 33.5%。这是全文最干净的一个因果证据：共享专家承载的是路由专家补不上的基础知识。如果共享专家只是冗余，拿掉它、换一个路由专家，损失不应该涨这么多。

### 10.3 探针三：少激活几个专家

做法：把激活的路由专家数从 7 往下调，看 Pile 损失。

结果：只激活 4 个路由专家时，DeepSeekMoE 的 Pile 损失已经和 GShard 相当。注意算一下：1 个共享 + 4 个路由，每个 0.25 FFN，总激活 1.25 个 FFN；GShard 激活 2 个 FFN。也就是说，DeepSeekMoE 用 62.5% 的激活专家参数，打平了 GShard。

更进一步，论文从头训了一个 1 共享 + 63 路由、只激活 3 个路由的模型：总专家参数相同，激活专家参数只有 GShard 的一半（1 个 FFN 对 2 个 FFN），仍然超过 GShard。论文的结论是：DeepSeekMoE 激活参数里“有效参数”的占比更高。

这三个探针的共同逻辑是：**在同样总参数下，DeepSeekMoE 的每个被激活参数更值钱。** 这比“专家看起来像专家”更可测，也更接近工程关心的东西。

## 11 | 放大到 16B：配置与成本

| 项目 | DeepSeekMoE 16B |
|---|---|
| 层数 / 隐藏维 | 28 / 2,048 |
| 注意力 | 16 个头，每头 128 维 |
| 专家 | 2 共享 + 64 路由，每 token 激活 6 个路由 |
| 单个专家大小 | 0.25 × 标准 FFN |
| 词表 | 100K BPE |
| 序列长度 / batch | 4K / 4.5K 条序列，每步 18M token |
| 训练 token / 步数 | 2T / 106,449 |
| 学习率 | 4.2e-4，warmup + 阶梯衰减 |
| 总参数 / 激活参数 | 16.4B / 2.8B |
| 专家级均衡因子 | 0.001 |

几个设计选择值得说：

- **只把第一层以外的 FFN 换成 MoE**。第一层负载均衡收敛慢，留稠密更稳。
- **粒度停在 0.25**。再细会降低计算效率；到 145B 才用 0.125。
- **不丢 token、不用设备级均衡**。因为流水并行下，每层的所有专家在同一设备上，不存在跨设备的负载不均。
- **专家级均衡因子压到 0.001**。论文发现调大它不会提升效率，只会伤性能。

参数量可以自己核一遍。d=2048 时，标准 FFN 的中间维是 8/3 × 2048 ≈ 5,461，单 FFN 参数约 3 × 2048 × 5,461 ≈ 33.5M。每层 66 个专家 × 0.25 = 16.5 个 FFN 当量，约 553M；27 个 MoE 层约 14.9B；加上第一层稠密 FFN、约 0.47B 注意力和约 0.2B 词嵌入，总数在 15.6B 上下。论文报 16.4B，差额来自对齐和未列出的细节。这个估算说明：**16.4B 里约九成是专家参数，注意力只有约 0.5B。**

成本账：

| 对比 | 每 4K token FLOPs | 比值 |
|---|---|---|
| DeepSeek 7B（稠密） | 183.5T | 100% |
| LLaMA2 7B（稠密） | 187.9T | 100% |
| DeepSeekMoE 16B | 74.4T | 40.5% / 39.6% |

这里的 FLOPs 是“6 × 激活参数 × token 数”的口径，和训练 FLOPs 同一套算法，所以可以直接比。40% 是算力比，不是显存比：16.4B 参数仍然要占更多显存，只是优化后能塞进单张 40GB 显卡。论文说在合适的算子优化下，推理速度约为 7B 稠密模型的 2.5 倍。

40% 这个数不是巧合。16B 的激活参数 2.8B 约为 DeepSeek 7B 的 6.9B 的 40.6%，两者又都是 LLaMA 式结构、每参数 FLOPs 接近，所以“激活参数比”几乎直接翻译成“算力比”。这也说明 MoE 的成本优势有一个上限：激活参数占比降不下去，算力就降不下去；16B 已经把激活参数压到总参数的 17%，再往下压，模型容量会先撑不住。

## 12 | 16B 结果：赢在哪，输在哪

把论文表 3（对 DeepSeek 7B）和表 4（对 LLaMA2 7B）合在一起看（下表中 NQ 指 NaturalQuestions）：

| 指标 | DeepSeek 7B | LLaMA2 7B | DeepSeekMoE 16B |
|---|---|---|---|
| 总参数 / 激活参数 | 6.9B / 6.9B | 6.7B / 6.7B | 16.4B / 2.8B |
| 每 4K token FLOPs | 183.5T | 187.9T | 74.4T |
| Pile（BPB） | 0.75 | 0.76 | **0.74** |
| HellaSwag | 75.4 | 75.6 | **77.1** |
| PIQA | 79.2 | 78.0 | **80.2** |
| ARC-easy | 67.9 | **69.1** | 68.1 |
| ARC-challenge | 48.1 | 49.0 | **49.8** |
| RACE-middle | **63.2** | 60.7 | 61.9 |
| RACE-high | **46.5** | 45.8 | 46.4 |
| DROP | **34.9** | 34.0 | 32.9 |
| GSM8K | 17.4 | 15.5 | **18.8** |
| MATH | 3.3 | 2.6 | **4.3** |
| HumanEval | 26.2 | 14.6 | **26.8** |
| MBPP | 39.0 | 21.8 | **39.2** |
| TriviaQA | 59.7 | 63.8 | **64.8** |
| NQ | 22.2 | 25.5 | **25.5** |
| MMLU | **48.2** | 45.8 | 45.0 |
| WinoGrande | **70.5** | 69.6 | 70.2 |
| CLUEWSC | **73.1** | 64.0 | 72.1 |
| CEval | **45.0** | 33.9 | 40.6 |
| CMMLU | **47.2** | 32.6 | 42.5 |
| CHID | 89.3 | 37.9 | **89.4** |

**强项**是语言建模和知识密集型任务：Pile、HellaSwag、TriviaQA、NaturalQuestions、PIQA 都领先或持平于两个稠密模型。论文的解释是：MoE 的参数绝大部分在 FFN，而 FFN 负责知识记忆；同样的总参数，DeepSeekMoE 把更多容量放在了知识存储上。

**弱项**是多选题：MMLU 45.0，低于 DeepSeek 7B 的 48.2 和 LLaMA2 的 45.8；CEval 40.6 对 45.0；CMMLU 42.5 对 47.2。论文把原因归到注意力容量：16B 只有约 0.5B 注意力参数，DeepSeek 7B 有 2.5B，而他们此前在 DeepSeek 7B 上观察到注意力容量和 MMLU 类任务正相关——MQA 版本的 DeepSeek 7B 同样在 MMLU 上挣扎。

这个解释有内部证据，但也暴露了 MoE 的结构性偏科：参数堆在 FFN 上，知识题强，需要全局比较和多步消歧的选择题弱。到 SFT 之后这个差距会缩小，但没有消失（第 13 节）。

把强项和弱项放在一起，能看到一个很清晰的结构：DeepSeekMoE 16B 的 16.4B 参数里约九成是专家（FFN），注意力只有约 0.5B；DeepSeek 7B 的 6.9B 里注意力有 2.5B。前者像一个“知识库很大、工作记忆很小”的模型，后者更均衡。Pile、TriviaQA 这类靠记忆的任务，前者占优；MMLU、CEval 这类需要在选项之间做精细比较的任务，后者占优。这不是训练不充分，而是参数分配的直接后果。

**代码和数学**对 LLaMA2 优势很大：HumanEval 26.8 对 14.6，MBPP 39.2 对 21.8，GSM8K 18.8 对 15.5，MATH 4.3 对 2.6。论文明确说这至少部分来自语料——DeepSeek 的预训练语料里数学和代码更多。所以这组数字不能全部记在架构账上。

**中文**优势同样有语料因素：CEval 40.6 对 33.9，CMMLU 42.5 对 32.6，CHID 89.4 对 37.9。CHID 差 51.5 分，主要因为 LLaMA2 几乎没训中文，不能读成架构优势。

在 Open LLM Leaderboard 上（论文 Figure 1），16B 稳定高于同激活参数规模的模型，和激活参数约为自己 2.5 倍的 LLaMA2 7B 相当。附录 C 还给了 16B 和 DeepSeek 7B 的训练曲线（论文 Figure 7），可以看到 16B 在中后段持续领先。

## 13 | 对齐：MoE 能不能吃 SFT

此前的文献里有一个印象：MoE 模型从微调里获得的收益不大（Fedus 等，2021；Artetxe 等，2022）。但也有相反的证据（Shen 等，2023 的 Flan-MoE）。论文用同一套 SFT 数据把 LLaMA2 7B、DeepSeek 7B、DeepSeekMoE 16B 各微调一遍，直接对比。

SFT 设置：140 万条中英指令，覆盖数学、代码、写作、问答、推理、摘要等；batch 1,024 条，训 8 个 epoch；序列长度 4K，样本尽量打包；AdamW，常数学习率 1e-5，不做调度；不用 dropout。评测时去掉 Pile 和 CHID（后者结果不稳定），加入 BBH。

| 指标 | LLaMA2 SFT 7B | DeepSeek Chat 7B | DeepSeekMoE Chat 16B |
|---|---|---|---|
| HellaSwag | 67.9 | 71.0 | **72.2** |
| PIQA | 76.9 | 78.4 | **79.7** |
| ARC-easy | **69.7** | 70.2 | 69.9 |
| ARC-challenge | **50.8** | 50.2 | 50.0 |
| BBH | 39.3 | **43.1** | 42.2 |
| RACE-middle | 63.9 | **66.1** | 64.8 |
| RACE-high | 49.6 | **50.8** | 50.6 |
| DROP | 40.0 | **41.7** | 33.8 |
| GSM8K | **63.4** | 62.6 | 62.2 |
| MATH | 13.5 | 14.7 | **15.2** |
| HumanEval | 35.4 | 45.1 | **45.7** |
| MBPP | 27.8 | 39.0 | **46.2** |
| TriviaQA | 60.1 | 59.5 | **63.3** |
| NQ | **35.2** | 32.7 | 35.1 |
| MMLU | **50.0** | 49.7 | 47.2 |
| WinoGrande | 65.1 | 68.4 | **69.0** |
| CLUEWSC | 48.4 | 66.2 | **68.2** |
| CEval | 35.1 | **44.7** | 40.0 |
| CMMLU | 36.9 | **51.2** | 49.3 |

四点观察：

第一，MoE 确实能从 SFT 里获益。16B Chat 在多数指标上和两个 7B 稠密 Chat 相当或更好，算力仍只有约 40%。这直接反驳了“MoE 不适合微调”的旧印象。

第二，代码是最大亮点：HumanEval 45.7 对 45.1，MBPP 46.2 对 39.0，超过 DeepSeek Chat 7B，远高于 LLaMA2 SFT 7B。

第三，多选题仍然落后：MMLU 47.2 对 49.7，CEval 40.0 对 44.7，CMMLU 49.3 对 51.2。但差距比基座阶段小了（MMLU 基座差 3.2，Chat 差 2.5），SFT 补回了一部分注意力容量的短板。

第四，DROP 是明显的异常项：16B Chat 33.8，比基座的 32.9 只涨了一点，而两个稠密 Chat 是 40.0 和 41.7。DROP 需要离散推理和数字定位，这个短板值得单独研究，论文没有展开。

不过 SFT 也带来一个新的不确定项：140 万条数据训 8 个 epoch，重复率不低，而论文没有给 epoch 数的消融。MoE 在 SFT 阶段是否比稠密模型更容易过拟合，这张表回答不了。

## 14 | 145B：初探与 18.2%

145B 是“ongoing”的初步结果，只训了 245B token，不是最终版本。

| 项目 | DeepSeekMoE 145B |
|---|---|
| 层数 / 隐藏维 | 62 / 4,096 |
| 注意力 | 32 个头，每头 128 维 |
| 专家 | 4 共享 + 128 路由，每 token 激活 12 个路由 |
| 单个专家大小 | 0.125 × 标准 FFN |
| 训练 token / 步数 | 245B / 13,000 |
| 学习率 | 3.0e-4，warmup + 常数 |
| 总参数 / 激活参数 | 144.6B / 22.2B |
| 均衡因子 | 专家级 0.003，设备级 0.05 |

对比表里还有三个模型：DeepSeek 67B 稠密、GShard 137B、以及“半激活”的 DeepSeekMoE 142B（表中简写为 MoE）（2 共享 + 128 路由，只激活 6 个路由，总参数 142.3B、激活 12.2B）。

| 指标 | DeepSeek 67B | GShard 137B | MoE 145B | MoE 142B |
|---|---|---|---|---|
| 总参数 / 激活参数 | 67.4B / 67.4B | 136.5B / 21.6B | 144.6B / 22.2B | 142.3B / 12.2B |
| 每 4K token FLOPs | 2,057.5T | 572.7T | 585.6T | 374.6T |
| Pile 损失 | 1.905 | 1.961 | **1.876** | 1.888 |
| HellaSwag | 74.8 | 72.0 | **75.8** | 74.9 |
| PIQA | 79.8 | 77.6 | **80.7** | 80.2 |
| ARC-easy | 69.0 | 64.0 | **69.7** | 67.9 |
| ARC-challenge | **50.4** | 45.8 | 48.8 | 49.0 |
| RACE-middle | **63.2** | 59.2 | 62.1 | 59.5 |
| DROP | 27.5 | 21.6 | **27.8** | 28.9 |
| GSM8K | 11.8 | 6.4 | 12.2 | **13.8** |
| MATH | 2.1 | 1.6 | **3.1** | 2.8 |
| HumanEval | 23.8 | 17.7 | 19.5 | **23.2** |
| MBPP | **33.6** | 27.6 | 33.2 | 32.0 |
| TriviaQA | 57.2 | 52.5 | **61.1** | 59.8 |
| MMLU | **45.1** | 26.3 | 39.4 | 37.5 |
| CEval | **40.3** | 26.2 | 37.1 | 32.8 |
| CMMLU | **40.6** | 25.4 | 35.9 | 31.9 |
| CHID | 88.5 | 86.9 | **90.3** | 88.3 |

三组结论：

第一，同样的总参数和算力，145B 大幅超过 GShard 137B。Pile 1.876 对 1.961，TriviaQA 61.1 对 52.5，MMLU 39.4 对 26.3。架构优势在大规模上复现了。

第二，145B 用 28.5% 的算力追平 DeepSeek 67B。Pile 更低、知识题更强，MMLU 和 CEval 仍然落后，延续了 16B 的偏科模式。值得注意的是，MMLU 的差距没有随规模缩小：16B 比 DeepSeek 7B 低 3.2 分，145B 比 67B 低 5.7 分。这说明“注意力参数少 → 多选题弱”不是小模型的特例，而是这套参数分配方式的结构性后果。

第三，半激活的 142B 只用 18.2% 的算力，就和 67B 相当，并且超过 GShard 137B。这说明“少激活、多总参”这条路在 145B 规模仍然成立。

**一个必须说明的口径**：表 6 里四个模型的“# Training Tokens”一列都写着 245B。这意味着表里的 DeepSeek 67B 不是最终 2T token 的版本，而是同等 245B token 预算下的状态。用 DeepSeek LLM 报告的数字对照可以验证：2T 的 67B 是 MMLU 71.3、HumanEval 42.7；这里 245B 的 67B 是 45.1 和 23.8。两套数字的落差符合“只训了 12% 的数据”。所以“145B 用 28.5% 算力追平 67B”是一个**等 token 预算**的结论，不能读成“145B 追平了最终版 67B”。

![三个规模的配置](images/fig04-scale.png)

*图 4：2B、16B、145B 三次放大共用一套预算：总专家参数约 16.5 个标准 FFN，激活专家参数约 2 个标准 FFN。变的是粒度、专家数和训练 token；算力优势从 40% 一路扩大到 28.5% 和 18.2%。*

## 15 | 局限与没回答的问题

这篇论文的工程完成度很高，但仍有几处需要读者自己补。

**验证规模有限。** 架构排序只在 2B / 100B token 上做，8K 词表、9 层模型。16B 和 145B 直接沿用结论，没有在更大规模重做 Dense×16 对比。论文自己的措辞是“at least at the scale of about 2B parameters and 100B training tokens”。

**专业化的证据是行为学的，不是语义学的。** 三个探针能说明“专家更不可替代”，但不能说明每个专家到底学了什么。没有专家路由分布、没有专家-领域相关性、没有可视化。对想复现“专家专业化”机制的人，这部分信息不够。

**多选题的短板只解释、没解决。** 注意力参数只有 0.5B 是一个结构性选择，论文没有做“加注意力、减专家”的消融来验证这个归因。V2 用 MLA 提升注意力效率，V3 把层数和宽度都拉大，可以看作对这个问题的后续回应，但那是另一条线。

**消融只有图，没有表。** 论文 Figure 3 是归一化柱状图，无法精确引用每一项的增益。

**没有路由统计。** 专家利用率、路由熵、每个专家分到的 token 分布、专家与领域的相关性，全都没有。想判断“专业化”是否真的发生，这些是最直接的证据，论文用行为探针替代了它们。

**没有训练稳定性数据。** MoE 训练常见的 loss spike、路由坍缩、专家重启，论文只字未提。2T token 的训练能顺利跑完本身就是信息，但读者无法判断这套配置对稳定性有多敏感。

**语料混淆。** 和 LLaMA2 的对比里，数学、代码、中文的优势有相当一部分来自 DeepSeek 自己的中英语料。论文在 5.2.2 节明确承认了这一点，但读者仍容易把语料优势误读成架构优势。

**145B 未收敛。** 245B token 对 145B 参数来说远远不够，学习率还是 warmup + 常数，没有退火。这个结果只能说明“趋势成立”，不能说明“最终能力”。

**工程细节缺失。** 路由的 all-to-all 通信开销、专家并行的扩展效率、Triton kernel 的具体实现、推理 2.5 倍速的测量条件，论文都没有给。这些恰恰是复现 MoE 时最贵的部分。

**没有和 Mixtral 对比。** Mixtral 8×7B 在 2023 年 12 月发布，和这篇论文几乎同期。论文的对比对象是 GShard、Switch、Hash、Dense，没有纳入 Mixtral 这类“少专家、大专家”的路线。这是一个时代局限，不是错误。

## 16 | 后视镜：V2、V3、R1 继承了什么

论文结尾说会把 145B 的最终版本公开。后来的故事没有完全按这个剧本走，但 DeepSeekMoE 的两个动作被完整继承了。

**DeepSeek-V2（2024 年 5 月）**：236B 总参数、21B 激活，8.1T token，上下文 128K。架构是 MLA + DeepSeekMoE：每层 2 个共享专家 + 160 个路由专家，激活 6 个路由，第一层保持稠密。相比 DeepSeek 67B，训练成本省 42.5%，KV cache 减少 93.3%，最大生成吞吐提升到 5.76 倍。共享专家和细粒度切分原样保留，注意力换成了 MLA——可以看作对 16B“注意力只有 0.5B”那个短板的回应。MLA 把 KV cache 压成潜向量，解决的是长上下文推理的显存和带宽，和 MoE 省算力正好互补。

**DeepSeek-V3（2024 年 12 月）**：671B 总参数、37B 激活，14.8T token。MoE 结构是 1 个共享专家 + 256 个路由专家，激活 8 个，前三层保持稠密。路由从 softmax 改成 sigmoid，负载均衡从辅助损失改成 aux-loss-free 策略，加上节点受限路由和多 token 预测。论文里 α₁ 调大伤性能的问题，在 V3 里被 aux-loss-free 策略基本绕开了。

**DeepSeek-R1（2025 年 1 月）**：以 V3-Base 为底座做强化学习推理。R1 本身不是 MoE 架构论文，但它能成立的前提，是 V3 这套 MoE 把“大容量、低激活”的成本结构做出来了。

回头看，这篇 2024 年 1 月的论文留下了三样东西：一个可复用的结构（细粒度 + 共享专家），一套可复用的证据方法（同参数同算力对比 + 行为探针），以及一个被后续三代模型验证过的判断——MoE 的瓶颈在参数怎么组织，不在参数有多少。

## 17 | 结论

DeepSeekMoE 的贡献可以用一句话概括：**它把 MoE 从“稀疏地放大参数”改造成“在固定预算下重新分配参数”。**

具体来说：

- 细粒度切分在总参数和算力不变的前提下，把「16 选 2」的大专家组合，换成「64 选 8」的小专家组合，组合空间从 120 种变成 44 亿种；
- 共享专家把公共知识从路由专家里抽出来，让路由专家只学差异化的部分，拿掉共享专家会让 Pile 损失从 1.808 涨到 2.414；
- 两个动作合起来，让 2B 模型贴住 Dense×16 上界，让 16B 用 40% 算力追平 7B，让 145B 用 28.5%（甚至 18.2%）算力追平 67B。

它的局限同样清楚：验证规模有限，专业化证据是间接的，多选题短板没有解决，145B 还没训完。但这些局限没有推翻主结论，反而指出了后续工作的方向——V2 用 MLA 补注意力，V3 用 aux-loss-free 补路由，都是在同一张蓝图上继续施工。

对做模型的人来说，这篇论文最实用的部分不是 16B 的成绩，而是那张“总专家参数 16 个 FFN、激活 2 个 FFN”的预算表，和“第一层留稠密、专家级均衡因子要小”这些工程经验。它们比任何单点分数都更容易迁移到自己的训练里。

## 参考文献

1. DeepSeek-AI. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. arXiv:2401.06066, 2024.
2. Jacobs, R. A., Jordan, M. I., Nowlan, S. J., Hinton, G. E. Adaptive Mixtures of Local Experts. Neural Computation, 1991.
3. Jordan, M. I., Jacobs, R. A. Hierarchical Mixtures of Experts and the EM Algorithm. Neural Computation, 1994.
4. Shazeer, N., Mirhoseini, A., Maziarz, K., Davis, A., Le, Q. V., Hinton, G. E., Dean, J. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR, 2017.
5. Lepikhin, D., Lee, H., Xu, Y., Chen, D., Firat, O., Huang, Y., Krikun, M., Shazeer, N., Chen, Z. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR, 2021.
6. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. arXiv:2101.03961, 2021.
7. Du, N., Huang, Y., Dai, A. M., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML, 2022.
8. Zoph, B. Designing Effective Sparse Expert Models. IPDPS Workshops, 2022.
9. Roller, S., Sukhbaatar, S., Szlam, A., Weston, J. Hash Layers for Large Sparse Models. arXiv:2106.04426, 2021.
10. Dai, D., Dong, L., Ma, S., Zheng, B., Sui, Z., Chang, B., Wei, F. StableMoE: Stable Routing Strategy for Mixture of Experts. ACL, 2022.
11. Zhou, Y., Lei, T., Liu, H., Du, N., Huang, Y., Zhao, V., Dai, A. M., Chen, Z., Le, Q. V., Laudon, J. Mixture-of-Experts with Expert Choice Routing. NeurIPS, 2022.
12. Rajbhandari, S., Li, C., Yao, Z., Zhang, M., Aminabadi, R. Y., Awan, A. A., Rasley, J., He, Y. DeepSpeed-MoE: Advancing Mixture-of-Experts Inference and Training to Power Next-Generation AI Scale. ICML, 2022.
13. Shen, S., Hou, L., Zhou, Y., et al. Flan-MoE: Scaling Instruction-Finetuned Language Models with Sparse Mixture of Experts. arXiv:2305.14705, 2023.
14. Artetxe, M., Bhosale, S., Goyal, N., et al. Efficient Large Scale Language Modeling with Mixtures of Experts. EMNLP, 2022.
15. Vaswani, A., Shazeer, N., Parmar, N., Uszkoreit, J., Jones, L., Gomez, A. N., Kaiser, L., Polosukhin, I. Attention Is All You Need. NeurIPS, 2017.
16. Brown, T. B., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
17. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
18. OpenAI. GPT-4 Technical Report. arXiv:2303.08774, 2023.
19. Touvron, H., Lavril, T., Izacard, G., et al. LLaMA: Open and Efficient Foundation Language Models. arXiv:2302.13971, 2023.
20. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
21. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
22. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
23. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
24. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
25. Gao, L., Biderman, S., Black, S., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. arXiv:2101.00027, 2020.
26. Zellers, R., Holtzman, A., Bisk, Y., Farhadi, A., Choi, Y. HellaSwag: Can a Machine Really Finish Your Sentence? ACL, 2019.
27. Bisk, Y., Zellers, R., Le Bras, R., Gao, J., Choi, Y. PIQA: Reasoning about Physical Commonsense in Natural Language. AAAI, 2020.
28. Clark, P., Cowhey, I., Etzioni, O., Khot, T., Sabharwal, A., Schoenick, C., Tafjord, O. Think You Have Solved Question Answering? Try ARC, the AI2 Reasoning Challenge. arXiv:1803.05457, 2018.
29. Lai, G., Xie, Q., Liu, H., Yang, Y., Hovy, E. H. RACE: Large-Scale Reading Comprehension Dataset from Examinations. EMNLP, 2017.
30. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
31. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
32. Joshi, M., Choi, E., Weld, D., Zettlemoyer, L. TriviaQA: A Large Scale Distantly Supervised Challenge Dataset for Reading Comprehension. arXiv:1705.03551, 2017.
33. Kwiatkowski, T., Palomaki, J., Redfield, O., et al. Natural Questions: A Benchmark for Question Answering Research. TACL, 2019.
34. Dua, D., Wang, Y., Dasigi, P., Stanovsky, G., Singh, S., Gardner, M. DROP: A Reading Comprehension Benchmark Requiring Discrete Reasoning over Paragraphs. NAACL, 2019.
35. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
36. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
37. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., Steinhardt, J. Measuring Massive Multitask Language Understanding. ICLR, 2021.
38. Sakaguchi, K., Le Bras, R., Bhagavatula, C., Choi, Y. WinoGrande: An Adversarial Winograd Schema Challenge at Scale. AAAI, 2020.
39. Xu, L., Hu, H., Zhang, X., et al. CLUE: A Chinese Language Understanding Evaluation Benchmark. COLING, 2020.
40. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. NeurIPS, 2023.
41. Li, H., Zhang, Y., Koto, F., et al. CMMLU: Measuring Massive Multitask Language Understanding in Chinese. arXiv:2306.09212, 2023.
42. Zheng, C., Huang, M., Sun, A. CHID: A Large-Scale Chinese Idiom Dataset for Cloze Test. ACL, 2019.
43. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
44. Lin, S., Hilton, J., Evans, O. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL, 2022.
45. Sennrich, R., Haddow, B., Birch, A. Neural Machine Translation of Rare Words with Subword Units. ACL, 2016.
46. High-Flyer. HAI-LLM: An Efficient and Lightweight Tool for Training Large Models. 2023.
47. Shoeybi, M., Patwary, M., Puri, R., LeGresley, P., Casper, J., Catanzaro, B. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. arXiv:1909.08053, 2019.
48. Narayanan, D., Shoeybi, M., Casper, J., et al. Efficient Large-Scale Language Model Training on GPU Clusters Using Megatron-LM. SC, 2021.
49. Korthikanti, V. A., Casper, J., Lym, S., McAfee, L., Andersch, M., Shoeybi, M., Catanzaro, B. Reducing Activation Recomputation in Large Transformer Models. MLSys, 2023.
50. Rajbhandari, S., Rasley, J., Ruwase, O., He, Y. ZeRO: Memory Optimizations Toward Training Trillion Parameter Models. SC, 2020.
51. Harlap, A., Narayanan, D., Phanishayee, A., Seshadri, V., Devanur, N. R., Ganger, G. R., Gibbons, P. B. PipeDream: Fast and Efficient Pipeline Parallel DNN Training. arXiv:1806.03377, 2018.
52. Tillet, P., Kung, H. T., Cox, D. Triton: An Intermediate Language and Compiler for Tiled Neural Network Computations. MAPL, 2019.
53. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR, 2019.
54. Dai, D., Dong, L., Hao, Y., Sui, Z., Chang, B., Wei, F. Knowledge Neurons in Pretrained Transformers. ACL, 2022.
55. Shazeer, N. Fast Transformer Decoding: One Write-Head Is All You Need. arXiv:1911.02150, 2019.
56. Almazrouei, E., Alobeidli, A., Alshamsi, A., et al. Falcon-40B: An Open Large Language Model with State-of-the-Art Performance. 2023.
57. Wang, B., Komatsuzaki, A. GPT-J-6B: A 6 Billion Parameter Autoregressive Language Model. 2021.
58. Together-AI. RedPajama-Data: An Open Source Recipe to Reproduce LLaMA Training Dataset. 2023.
59. Geng, X., Liu, H. OpenLLaMA: An Open Reproduction of LLaMA. 2023.
60. Zhang, S., Roller, S., Goyal, N., et al. OPT: Open Pre-Trained Transformer Language Models. arXiv:2205.01068, 2022.
61. Biderman, S., Schoelkopf, H., Anthony, Q. G., et al. Pythia: A Suite for Analyzing Large Language Models Across Training and Scaling. ICML, 2023.
