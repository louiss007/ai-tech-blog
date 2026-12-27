# DAPO 论文精读：把大规模 LLM 强化学习拆成四个可复现的工程决定

> 逐节拆解 2025 年字节 Seed、清华 AIR、港大与 SIA-Lab 的论文 DAPO: An Open-Source LLM Reinforcement Learning System at Scale
>
> 适合读者：跑过 GRPO / PPO，想知道“复现 R1”到底卡在哪、DAPO 的四个技巧分别在修什么的人

2025 年初，OpenAI o1 和 DeepSeek R1 把“测试时扩展”推到了台前。大家很快形成一个共识：**让模型学会长链思维（long-CoT）的核心技术，是大规模强化学习。** 但共识之下有一个尴尬的事实：真正能跑出效果的关键细节，大多没有写在技术报告里。社区拿着同样的 Qwen2.5-32B 基座、同样的 GRPO 思路去复现，AIME 只能到 30 分上下，而 DeepSeek 报告里 R1-Zero-Qwen-32B 是 47 分。

DAPO 这篇论文就是来填这个 gap 的。它没有提出一个全新的 RL 目标，而是在 GRPO 的骨架上，针对 long-CoT 场景的四个系统性故障点各做一个最小改动，再把算法、代码（基于 verl）和数据全部开源。最终，Qwen2.5-32B 基座在 AIME 2024 上从接近 0 分训到 **50 分（avg@32）**，超过 R1-Zero-Qwen-32B 的 47 分，并且论文声称只用了后者 50% 的训练步数。

这篇精读按论文结构走：先看复现 gap 和 GRPO 背景，再逐个拆四个技术，接着读数据、实验、消融、训练动力学和案例，最后集中处理容易被转述带偏的地方。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DAPO: An Open-Source LLM Reinforcement Learning System at Scale |
| 作者 | Qiying Yu 等，完整作者列表见论文 Contributions |
| 机构 | ByteDance Seed、清华大学 AIR、香港大学、SIA-Lab |
| 发表 | 2025 年 3 月 17 日 arXiv:2503.14476；v2 于 2025 年 5 月 20 日更新 |
| 基础模型 | Qwen2.5-32B base |
| 算法 | DAPO（GRPO + 四个技术，去掉 KL 项） |
| 数据 | DAPO-Math-17K，17K 道数学题，答案统一转成整数 |
| 训练框架 | verl |
| 代码 / 项目页 | GitHub: volcengine/verl；项目页: dapo-sia.github.io |
| 主结果 | AIME 2024 avg@32 = 50；R1-Zero-Qwen-32B 为 47；论文称只用 50% 训练步数 |
| 关键超参 | ε_low = 0.2，ε_high = 0.28；每题采样 16 个回答；最大生成长度 20,480 |

论文的一句话结论是：

**DAPO 不是靠某个单点技巧把分数堆上去，而是把 long-CoT 强化学习里四个相互独立的失败模式——熵塌缩、零梯度样本、长序列被低估、截断奖励噪声——分别用 Clip-Higher、Dynamic Sampling、Token-level Loss 和 Overlong Reward Shaping 修掉，并用一套完全开源的系统把这些选择固化下来。**

三个最该记住的数字：

- **30 → 50。** 同样的 Qwen2.5-32B 基座，naive GRPO 在 AIME 2024 上只有 30 分，完整 DAPO 到 50 分。
- **50 对 47。** DAPO 的 50 分对比 DeepSeek-R1-Zero-Qwen-32B 的 47 分；论文同时声称只用了 50% 的训练步数。
- **+8 和 +1。** 在论文的渐进式消融里，Dynamic Sampling 是最后一步、带来 +8；Token-level Loss 只带来 +1，但论文说它主要改善训练稳定性，而不是直接刷分。

先给一个总览图，后面每一节都会回到它。

![DAPO 的问题、四个技术与结果](images/fig01-overview.png)

*图 1：naive GRPO 的四个故障点，对应 DAPO 的四个技术；最终把 AIME 2024 avg@32 从 30 推到 50。*

## 01 | 背景：为什么“复现 R1”这么难

要理解 DAPO 在做什么，先要理解它面对的是一个什么样的复现困境。

R1-Zero 的配方在论文里看起来并不复杂：从一个 base model 出发，不经过 SFT，直接用规则奖励做 GRPO。奖励只看最终答案对不对，模型自己学会生成长链思维、自我检查、回头修改。这个“极简配方”让很多人以为，只要把 GRPO 跑起来，剩下的就是算力问题。

但社区的实际经验不是这样。DAPO 作者在论文开头写得很直白：他们最初用 naive GRPO 跑 Qwen2.5-32B，AIME 只有 30 分，明显低于 DeepSeek 的 47 分。进一步分析发现，naive GRPO 在这个场景下会遇到几类问题：

- **熵塌缩（entropy collapse）。** 策略的生成熵快速下降，同一组采样出来的回答越来越像，探索能力丧失，训练提前进入“确定性策略”。
- **奖励噪声（reward noise）。** 尤其是长回答被截断时，一个本来合理的推理过程可能仅仅因为太长就被判成错误，奖励信号和推理质量脱节。
- **训练不稳定。** 各组件的改动会在多轮 RL 中相互放大，初始条件和超参数的微小差异可能导致完全不同的结果。

论文还引了一串同期工作，说明这不是他们一家遇到的问题：Open-Reasoner-Zero、Reinforce++、VinePPO 等都在尝试复现或改进 R1 式训练。大家的共同判断是：**R1 论文里可能省略了一些对工业级、可复现系统至关重要的训练细节。**

DAPO 的回应方式不是写一篇“我们发现了某个秘密技巧”的论文，而是把系统拆开：算法、代码、数据全部放出，并把四个关键改动讲清楚。这也是标题里 “Open-Source” 和 “System” 两个词的重量所在。

## 02 | 预备：PPO、GRPO 与 DAPO 的出发点

### 2.1 PPO：裁剪的重要性采样比

DAPO 的出发点仍然是 PPO 类的策略优化。设 π_θ 是当前策略，π_θold 是采样时的旧策略，r_t(θ) 是重要性采样比：

```text
r_t(θ) = π_θ(o_t | q, o_<t)
         / π_θold(o_t | q, o_<t)
```

PPO 的目标是：

```text
J_PPO(θ) = E[
  min(
    r_t(θ)·Â_t,
    clip(r_t(θ), 1−ε, 1+ε)·Â_t
  )
]
```

其中 Â_t 是优势估计。PPO 通常用一个 value network V 和 GAE 来算优势：

```text
Â_t = Σ_l (γλ)^l · δ_(t+l)
δ_l = R_l + γ·V(s_(l+1)) − V(s_l)
```

这个目标的作用是：当优势为正时，不让策略把 token 概率提得太猛；当优势为负时，也不让它压得太狠。上下界对称，都是 ε。

### 2.2 GRPO：去掉价值网络，用组内相对优势

GRPO 的核心改动是去掉 value network。对每个问题 q，用旧策略采样 G 个回答 {o_i}，分别算奖励 R_i，然后用组内均值和标准差归一化：

```text
Â_(i,t) = (R_i − mean({R_i}))
          / std({R_i})
```

同一个回答里的所有 token 共享这个优势。GRPO 的目标是：

```text
J_GRPO(θ) = E[
  (1/G) Σ_i (1/|o_i|) Σ_t
  min(
    r_(i,t)(θ)·Â_(i,t),
    clip(r_(i,t)(θ), 1−ε, 1+ε)·Â_(i,t)
  )
  − β·D_KL(π_θ || π_ref)
]
```

这里有两个细节，后面都会变成 DAPO 的修改点：

1. **损失是 sample-level 的。** 先在每条回答内部对 token 求平均，再对不同回答求平均。也就是说，每条回答在最终损失里的权重相同，不管它是 100 个 token 还是 16,000 个 token。
2. **有一个 KL 惩罚项。** 它把在线策略拉向冻结的参考策略 π_ref，防止模型跑得太远。这在 RLHF 里很常见，因为对齐目标不希望模型偏离初始行为太多。

### 2.3 DAPO 的两个前提性选择

在四个技术之前，DAPO 先做了两个更底层、也更容易被忽略的选择。

**第一，去掉 KL 项。** 论文的理由是：在 long-CoT 推理模型的训练里，模型分布本来就需要显著偏离初始模型；如果一直用 KL 把策略拉回去，反而限制了推理能力的生长。因此 DAPO 的目标里不再有 β·D_KL 这一项。

这个选择要放在具体场景里理解。RLHF 里的 KL 是为了“别把模型训坏、别偏离人类偏好太远”；而 DAPO 的任务是“让 base model 学会解数学题”，它希望模型大胆探索新的推理模式。**去掉 KL 不是因为 KL 没用，而是因为这个任务不需要那层约束。** 换到开放域对齐、安全敏感场景，这个选择不能直接照搬。

**第二，用规则奖励，不用奖励模型。** 对每道题，最终答案对就 +1，错就 −1：

```text
R(ŷ, y) = +1,  如果 is_equivalent(ŷ, y)
          −1,  否则
```

论文明确说，奖励模型容易 reward hacking；而在数学这种有可验证答案的任务上，直接用最终正确性作为结果奖励更干净。这也解释了后面“数据集把答案转成整数”的做法：不是为了改题，而是为了让规则判定足够可靠。

## 03 | 诊断：四个失败模式，四个技术

把论文的四个技术放在一张表里，关系会清楚很多。

| 失败模式与观察 | 对应技术 | 主要作用 |
|---|---|---|
| **熵塌缩**：生成熵快速下降，组内回答趋同 | Clip-Higher | 给低概率“探索 token”更大的上调空间 |
| **零梯度样本**：全对或全错的组优势为 0，有效 batch 越来越小 | Dynamic Sampling | 过滤掉准确率为 0 或 1 的 prompt，保持梯度信号 |
| **长序列被低估**：sample-level 损失让长回答的每个 token 权重过低 | Token-level Loss | 让每个 token 对损失的贡献相同 |
| **截断奖励噪声**：长推理被截断后直接判错，奖励与质量脱节 | Overlong Reward Shaping | 先 mask 截断样本，再用长度惩罚做软整形 |

这四个技术不是并列的“四个 trick”。它们分别作用在**策略更新、数据分布、损失归约、奖励信号**四个层面，合起来才构成 DAPO。论文的渐进式消融也说明，它们的收益不是简单相加，顺序和交互会影响每一项的边际贡献。

把四个技术合起来，DAPO 的完整目标可以写成：

```text
J_DAPO(θ) = E[
  (1 / Σ_i |o_i|) Σ_i Σ_t
  min(
    r_(i,t)(θ)·Â_(i,t),
    clip(r_(i,t)(θ), 1−ε_low, 1+ε_high)·Â_(i,t)
  )
]
约束：0 < |{o_i | 答案正确}| < G
```

它仍然是 GRPO 式的组相对优势，没有 value network，也没有 KL 项；区别在于裁剪边界非对称、损失按 token 归一化、batch 只保留有非零优势的 prompt，奖励里加入了长度整形。四个技术分别改的是这个目标的四个不同位置。

## 04 | Clip-Higher：把信任域的上限拆开

### 问题：对称裁剪限制了探索

PPO 的 clip 是上下对称的：`[1−ε, 1+ε]`。DAPO 作者指出，这个对称性在 long-CoT 场景里有一个不对称的后果。

考虑优势为正（Â > 0）、系统想提高某个 token 概率的情况。旧概率为 p_old，新概率的上界是：

```text
p_new ≤ p_old · (1 + ε)
```

当 ε = 0.2 时：

| 旧概率 p_old | 新概率上界 p_old·1.2 | 绝对提升空间 |
|---|---|---|
| 0.01（低概率探索 token） | 0.012 | +0.002 |
| 0.90（高概率利用 token） | 1.08（实际受概率和约束） | 几乎不受限 |

这就是问题所在：**对高概率的“利用 token”，上限几乎不构成约束；对低概率的“探索 token”，上限却把概率提升卡得很死。** 模型很容易把已经会的东西变得更确定，但很难把一个偶尔出现、可能有用的新 token 提上来。长期训练的结果，就是熵塌缩、组内回答趋同。

论文还给了一个经验证据：在训练中，被上游 clip 截住的 token，其平均概率低于 0.2（Figure 3a）。这支持了“上限确实在限制低概率 token”的判断。

### 方法：ε_low 与 ε_high 解耦

DAPO 把上下界拆成两个超参数：

```text
clip(r_(i,t)(θ), 1−ε_low, 1+ε_high)
```

实验设置是：

```text
ε_low  = 0.20
ε_high = 0.28
```

只提高上限，不提高下限。论文的解释是：提高下限会让低概率 token 被更狠地压向 0，反而导致采样空间塌缩；所以下限保持 0.2，只给上限更多空间。

![Clip-Higher 的非对称信任域](images/fig02-clip-higher.png)

*图 2：对称 clip 下，低概率 token 的绝对提升空间很小；把上限从 0.2 放宽到 0.28，相当于给“探索 token”多留了一点余地。*

### 效果与边界

论文的 Figure 2 对比了有无 Clip-Higher 的两条曲线：没有它时，生成熵快速下降；加上它后，熵能维持在一个更健康的水平，AIME 准确率也更高。论文在训练动力学部分进一步说，**熵保持缓慢上升**是有利于性能提升的。

但这里要克制地读：

- **ε_high = 0.28 是一个实验选择，不是普适常数。** 论文没有给出不同模型、不同任务上的扫描。上限放得太大，会削弱 PPO 的信任域约束，增加方差；放得太小，又回到原来的问题。
- **Clip-Higher 只改上限，不改下限，是有意的。** 它不是“把 ε 调大”，而是“非对称地放宽”。这两件事在机制上不同。
- **它解决的是探索不足，不是所有熵问题。** 熵太低可能是数据太难、奖励太稀疏、学习率太大；Clip-Higher 只针对“上限压住了低概率 token”这一条。

## 05 | Dynamic Sampling：只留下有梯度的题

### 问题：全对和全错的组，优势都是 0

GRPO 的组内归一化有一个直接后果：如果某个 prompt 的 G 个回答全对，奖励全相同，`R_i − mean(R)` 全是 0，优势为 0；全错也一样。优势为 0，策略梯度就是 0。

少量零梯度样本本来不是大问题。但在 long-CoT 训练里，随着模型变强，**全对的 prompt 会越来越多**（论文 Figure 3b 展示了这个趋势）。这意味着每个 batch 里真正提供梯度的 prompt 越来越少，有效 batch size 不断缩水，梯度方差变大，训练信号被稀释。

论文把这个现象称为“梯度递减问题”（gradient-decreasing problem）。它和“模型不够强”不是一回事：模型越训越强，反而有更多题变成“太简单、没梯度”。

### 方法：过采样，过滤，再填满 batch

DAPO 的做法很直接：对一个 batch，持续采样，直到凑满足够多的、准确率既不是 0 也不是 1 的 prompt。用论文的约束写就是：

```text
0 < |{o_i | is_equivalent(a, o_i)}| < G
```

也就是：一组 G 个回答里，至少有一个对、至少有一个错。全对和全错的组都被过滤掉，不进入梯度计算。

Algorithm 1 的流程可以简化为：

```text
for step in 1..M:
    从数据里采一个 batch D_b
    π_old ← π
    对每个 q ∈ D_b，采 G 个回答
    用规则算奖励
    过滤掉全对 / 全错的回答，放进 dynamic sampling buffer
    if buffer 里的样本数 < N:
        continue          # 继续采样，直到填满
    对 buffer 里的样本算优势
    做 µ 轮梯度更新
```

注意几个工程细节：

- **过滤发生在 rollout 之后、梯度更新之前。** 它不是改奖励，而是改“哪些样本进入 batch”。
- **batch 的采样成本是动态的。** 模型越强，全对的题越多，需要采样的次数越多。
- **论文说这不一定拖慢训练。** 因为在同步、非流水线的 RL 系统里，生成时间通常由长尾样本主导；多采一些短样本，未必显著增加墙钟时间。论文 Figure 6 还显示，加上 Dynamic Sampling 后，达到同样性能所需的训练步数更少，整体收敛时间反而下降。

![Dynamic Sampling 的过滤循环](images/fig03-dynamic-sampling.png)

*图 3：持续采样，丢弃全对和全错的组，直到 batch 里全是有非零优势的 prompt。代价是采样量变大，收益是梯度信号更密。*

### 边界：它改变了训练分布

Dynamic Sampling 最容易被忽略的一点是：**它不是无偏的。** 过滤掉全对和全错，等价于把训练分布重新加权到“当前模型能力边界附近”的题上。

这有两个后果：

1. **它可能丢掉全错题里的学习信号。** 一道题当前全错，可能恰恰是模型最需要学的；但 GRPO 的组内优势在这种题上是 0，留着也不产生梯度。DAPO 的选择是直接过滤，而不是设计一个新的优势估计去利用它。
2. **它让 batch 的组成依赖当前策略。** 随着策略变化，同一个数据集的样本进入 batch 的频率也在变。这会让训练动态更难分析，也让“固定数据集上的 epoch 数”失去通常的意义。

论文没有单独消融“只过滤全对”和“只过滤全错”，也没有报告过滤比例随训练的变化。它报告的是最终 +8 的收益和更快的收敛。读的时候要记住：这是一个**经验上有效、但会改变数据分布**的设计。

## 06 | Token-Level Loss：让长回答的每个 token 都算数

### 问题：sample-level 平均让长回答“每个 token 更轻”

GRPO 的损失是：

```text
(1/G) Σ_i (1/|o_i|) Σ_t [...]
```

先在每条回答内部对 token 平均，再在回答之间平均。结果是：**每条回答的权重相同。** 一条 1,000 token 的回答和一条 16,000 token 的回答，在最终损失里各占 1/G。

这会带来两个问题：

- 对高质量的长回答，它包含更多推理步骤，但每个 token 的权重被长度稀释，模型学不到其中的推理模式。
- 对低质量的长回答（胡言乱语、重复），sample-level 损失也无法有效惩罚里面的坏模式，因为整条回答的权重和短回答一样，长度带来的额外 token 没有获得相应的惩罚。

论文观察到，这种归约方式会导致熵和回答长度“不健康地上升”（Figure 4）：模型倾向于生成更长的内容，但长出来的部分不一定是有效推理。

### 方法：按 token 归一化

DAPO 把损失改成 token-level：

```text
J(θ) = E[
  (1 / Σ_i |o_i|) Σ_i Σ_t
  min(
    r_(i,t)(θ)·Â_(i,t),
    clip(r_(i,t)(θ), 1−ε_low, 1+ε_high)·Â_(i,t)
  )
]
```

区别只在归一化分母：从“先每条回答平均，再跨回答平均”变成“所有 token 一起平均”。效果是：

- 长回答里的每个 token 和短回答里的每个 token 权重相同。
- 长回答整体对梯度的贡献更大，因为它的 token 更多。
- 如果某个生成模式会导致奖励上升或下降，它会被同等地促进或抑制，不管它出现在多长的回答里。

论文的表述是：这样做既能让模型学到高质量长样本里的推理模式，也能惩罚长样本里的胡言乱语和重复；训练更稳定，长度增长更健康。

顺便说一个命名细节：论文把“mask 截断样本”和“软长度惩罚”都归在 Overlong Reward Shaping 之下，但 Table 1 把它们拆成两行分别报告（先 +Overlong Filtering，后 +Soft Overlong Punishment）。所以“四个技术”是一个高层分类，消融表里会看到五个增量行。

![Sample-level 与 token-level 的权重差异](images/fig04-token-loss.png)

*图 4：sample-level 下每条回答等权，长回答的 token 被稀释；token-level 下每个 token 等权，长回答整体权重更高。*

### 边界：它不是“越长越好”

Token-level loss 有一个明显的副作用：**它天然偏向长序列。** 长回答的 token 多，对梯度的总贡献大。如果奖励信号本身有长度偏差，或者长回答里混杂了低质量内容，这个偏向会被放大。

论文在 Table 1 里只给 Token-level Loss 记了 +1（41 → 42），并明确说它的主要价值是训练稳定性和健康的长度增长，而不是直接刷分。这个细节很重要：**它不是靠“让模型写更长”来涨分的。** 论文同时用 Overlong Reward Shaping 控制长度，两者是一套组合。

另外，token-level 归一化会让不同长度样本的梯度方差更大。实际训练中，学习率、batch 组成、最大长度都会影响它的表现，不能假设它在所有任务上都比 sample-level 好。

## 07 | Overlong Reward Shaping：截断不等于答错

### 问题：被截断的好推理，被当成错误惩罚

RL 训练通常会设一个最大生成长度，超过就截断。默认做法是给截断样本一个惩罚奖励（论文说通常是负奖励），因为答案不完整、无法判定正确。

但在 long-CoT 里，这个默认做法会制造奖励噪声：**一个推理过程可能完全正确，只是因为它太长、被截断了，就被判成错误。** 模型收到的是“你的推理是错的”，而实际上它只是“没写完”。这会混淆模型对推理有效性的判断。

### 第一步：Overlong Filtering，先 mask 掉

论文先试了一个最简单的修法：对被截断的样本，不计算损失（mask 掉），而不是给它一个错误奖励。这就是 Overlong Filtering。

效果在 Figure 5 和 Table 1 里都很明显：在 naive GRPO 上加上它，AIME 从 30 提到 36，是单项里比较大的一个提升；训练也更稳定。

这个做法的直觉是：**既然截断样本的奖励不可信，那就不要用它来更新策略。** 它不试图判断“截断的推理好不好”，而是直接放弃这部分信号。

### 第二步：Soft Overlong Punishment，给长度一个软惩罚

只 mask 也有问题：模型可能学会“写长就能逃避惩罚”，长度会失控。所以论文又加了一个长度感知的软惩罚（Equation 13）：

```text
R_length(y) =
  0,                                  |y| ≤ L_max − L_cache
  ((L_max − L_cache) − |y|) / L_cache,  L_max − L_cache < |y| ≤ L_max
  −1,                                 |y| > L_max
```

实验设置是：

```text
L_max − L_cache = 16,384   # 期望的最大长度
L_cache         = 4,096    # 软惩罚缓存区
L_max           = 20,480   # 实际最大生成长度
```

也就是说：

- 长度不超过 16,384：不惩罚。
- 16,384 到 20,480 之间：越接近上限，惩罚越接近 −1，线性增加。
- 超过 20,480：直接 −1。

这个惩罚会加到原来的正确性奖励上。最终奖励仍然以“答案对不对”为主，但长度进入了一个平滑的惩罚区间，而不是一个突然的断崖。

![Overlong Reward Shaping 的分段惩罚](images/fig05-overlong.png)

*图 5：16,384 之前不惩罚；16,384 到 20,480 线性过渡到 −1；超过 20,480 固定 −1。它把“截断”从一个二元错误变成一个有梯度的长度信号。*

### 边界：长度目标依赖任务

这套设计有几个明显的前提：

- **16,384 / 4,096 / 20,480 是数学推理任务上的选择。** 换到代码、写作、多轮对话，合适的长度区间完全不同。
- **它仍然假设“超过最大长度就是不好的”。** 如果某个任务确实需要更长的输出，这个惩罚会压制它。
- **Overlong Filtering 会丢掉一部分难样本。** 被截断的样本往往是最难的、最长的；mask 掉它们，等于让训练分布偏向“能在预算内做完的题”。论文没有量化这部分分布偏移。

## 08 | 数据集：DAPO-Math-17K 与“把答案变成整数”

DAPO 的数据来自网络和官方竞赛主页，结合爬取和人工标注。数学题的答案格式非常杂：表达式、公式、数字都有，单靠规则解析很容易出错。为了让规则奖励可靠，论文做了一个很实际的处理：**把答案统一转成整数。**

具体做法是：用 LLM 改写题目，让期望答案变成一个整数。论文给了一个例子：

```text
原题答案：11 − 2√6
改写后：题目问“答案形如 k − m√n，求 k + m + n”
新答案：11 + 2 + 6 = 19
```

论文说，改写时用了 CoT 和四个明确步骤：提取答案格式、重写题目、求解改写后的问题、给出整数答案；每一步都给了 few-shot 或详细指南，目的是让 LLM 在改写时充分推理、减少幻觉。

最终得到 **DAPO-Math-17K**：17K 个 prompt，每个都配一个整数答案。

这个设计的优点是显而易见的：

- 规则判定简单、确定，不需要复杂的公式等价性判断。
- 避免了公式解析器带来的系统性误差。
- 奖励信号和“最终答案”强绑定，减少了奖励模型的空间。

但它也改变了任务本身：

- **它把“求表达式”变成了“求整数”。** 模型需要多理解一层“答案格式”，这既是能力，也是额外的分布。
- **改写由 LLM 完成。** 论文说“大多数情况下”改写质量令人满意，但没有报告系统的错误率或人工审计比例。改写错误会直接变成错误的训练信号。
- **整数答案限制了题型。** 证明题、开放题、需要多步数值比较的题，不容易用这种方式表示。

所以，DAPO-Math-17K 不是“原始数学题的一个子集”，而是“经过 LLM 改写、答案整数化之后的新数据集”。读结果时要把这层转换算进去。

## 09 | 训练配置与主结果

论文的实验设置如下：

| 项目 | 设置 |
|---|---|
| 基座 | Qwen2.5-32B base |
| 框架 | verl |
| 基线 | naive GRPO |
| 优化器 | AdamW |
| 学习率 | 1×10⁻⁶，常数 |
| warmup | 20 个 rollout step 线性 warmup |
| prompt batch size | 512 |
| 每题采样数 G | 16 |
| mini-batch size | 512 |
| 每个 rollout 的梯度更新 | 16 次 |
| 最大生成长度 | 20,480 |
| ε_low / ε_high | 0.2 / 0.28 |
| 评测 | AIME 2024，重复 32 次，报告 avg@32 |
| 评测采样 | temperature 1.0，top-p 0.7 |

这里有几个值得注意的工程选择：

- **prompt batch 512、每题 16 个回答，意味着一次 rollout 采 8,192 条回答。** 这是很大的采样量；DAPO 的 Dynamic Sampling 还会在此基础上继续过采样。
- **mini-batch 512、每个 rollout 做 16 次梯度更新。** 这对应 PPO 式的“同一批数据多轮更新”，但 DAPO 用的是 GRPO 的组相对优势。
- **评测用 avg@32，不是 pass@1。** AIME 2024 只有 30 道题，单次评测方差很大；重复 32 次取平均，是为了让曲线更稳。这一点后面还会展开。

主结果就是 Figure 1：AIME 2024 准确率从接近 0 一路升到 50，曲线同时给出 avg@32、pass@32 和 cons@32 三条线。这里三个口径的含义不同：avg@32 是 32 次独立评测的平均准确率；pass@32 是 32 次里至少有一次答对；cons@32 是 32 次采样后做多数投票的准确率。论文主表用的是 avg@32，不是 pass@1。论文的对比对象是 DeepSeek-R1-Zero-Qwen-32B 的 47 分，并声称只用了 50% 的训练步数。

![DAPO 在 AIME 2024 上的训练曲线](images/fig06-main-curve.png)

*图 6：据论文 Figure 1 重绘的示意图，不是逐点复现。DAPO 的 avg@32 在约一半训练步数内超过 R1-Zero-Qwen-32B 的 47 分，最终到 50 分。*

### 这个对比该怎么读

“50 对 47、一半步数”是论文最抓眼球的数字，但它不是一场严格控制变量的头对头：

- **数据不同。** DAPO 用自己构造的 DAPO-Math-17K；DeepSeek 的 R1-Zero 用的是另一套数据。
- **代码和系统不同。** DAPO 基于 verl，DeepSeek 有自己的训练栈。即便算法思想相同，工程实现也会影响结果。
- **47 是 DeepSeek 报告里的数字，不是 DAPO 复现出来的。** 论文没有在自己的代码、数据、评测口径下重跑 R1-Zero。
- **“50% 训练步数”是 Figure 1 的横轴（梯度更新步数）对比。** 它不等于“50% 的 GPU 小时”，也不等于“50% 的总算力”；采样成本、模型规模、并行效率都会影响墙钟时间。

所以更准确的说法是：**在 DAPO 自己的系统、数据和学习率配置下，Qwen2.5-32B 基座能达到 50 分，超过了 R1-Zero-Qwen-32B 报告出来的 47 分，并且达到 50 分所需的梯度步数大约是后者的一半。** 这是一个很强的工程结果，但不是“DAPO 算法本身比 R1-Zero 算法好 3 分”的干净结论。

## 10 | 消融：每个技术值多少分

论文的 Table 1 是一个渐进式消融：从 naive GRPO 出发，每次加一个技术，看 AIME 2024 avg@32 的变化。

| 模型 / 配置 | AIME24 avg@32 |
|---|---|
| DeepSeek-R1-Zero-Qwen-32B | 47 |
| Naive GRPO | 30 |
| + Overlong Filtering | 36 |
| + Clip-Higher | 38 |
| + Soft Overlong Punishment | 41 |
| + Token-level Loss | 42 |
| + Dynamic Sampling（完整 DAPO） | 50 |

把增量单独列出来：

| 步骤 | 增量 |
|---|---|
| Naive GRPO → +Overlong Filtering | +6 |
| +Overlong Filtering → +Clip-Higher | +2 |
| +Clip-Higher → +Soft Overlong Punishment | +3 |
| +Soft Overlong Punishment → +Token-level Loss | +1 |
| +Token-level Loss → +Dynamic Sampling | +8 |

这张表信息量很大，但也很容易被误读。

**第一，增量不是独立效果。** 每一行都是“在前一行基础上再加一个技术”，所以 +8 不是“Dynamic Sampling 单独值 8 分”，而是“在前面四个技术都存在时，再加 Dynamic Sampling 值 8 分”。技术之间有交互：比如 Dynamic Sampling 会改变 batch 里题目的难度分布，而 Clip-Higher 会改变策略的探索行为，两者叠加的效果未必等于各自单独效果之和。

**第二，顺序是论文选的，不是唯一的。** 先加 Overlong Filtering，还是先加 Clip-Higher，可能会得到不同的增量分配。论文没有报告所有排列，也没有做“每次只加一个技术”的独立消融。

**第三，只有一个模型、一个基准、没有随机种子。** 表里是单点数字，没有均值±方差，也没有多 seed。AIME 2024 只有 30 题，avg@32 能降低评测方差，但不能消除训练随机性。+1 这样的差异（Token-level Loss）很可能落在噪声范围内；论文自己也没有把它说成“显著提升”，而是强调稳定性。

**第四，最大的单步是 Dynamic Sampling（+8），但它的代价没有写在表里。** 采样成本、数据分布偏移、对当前策略的依赖，都是这张表看不到的。论文在正文里说“整体训练时间没有显著受影响、收敛更快”，但这不是“免费”的同义词。

**第五，30 分是 DAPO 自己的 naive GRPO 复现，不是 GRPO 的理论上限。** 换一套数据、超参、代码，naive GRPO 可能高于或低于 30。把 30 当成“GRPO 的基线”去和别人的 GRPO 结果比较，是不严谨的。

![渐进式消融的分数变化](images/fig07-ablation.png)

*图 7：Table 1 的渐进式消融。柱状高度是 AIME 2024 avg@32；增量依赖于加入顺序，不能当作各技术的独立贡献。*

## 11 | 训练动力学：RL 不只是算法，还是系统监控

论文第 4.3 节有一个很值得读的判断：**LLM 强化学习不仅是研究问题，还是复杂的系统工程问题。** 各子系统相互依赖，任何单点修改都可能在多轮迭代中放大，导致与预期完全不同的结果。因此，训练过程中对关键中间指标的监控，是快速定位问题的必要条件。

论文重点监控四个量：

| 指标 | 观察 | 怎么用 |
|---|---|---|
| 生成长度 | 总体上升，但会停滞甚至下降 | 长度上升给探索空间；要和验证准确率一起看，不能只看长度 |
| 奖励 | 多数实验稳定上升，不因设置调整大幅波动 | 奖励可靠时，模型能稳健拟合训练分布；但训练奖励和验证准确率相关性弱，可能是过拟合 |
| 生成熵 | 太低=探索不足，太高=胡言乱语/重复 | 保持在一个合适区间；Clip-Higher 后可以缓慢上升 |
| 平均概率 | 与熵大致相反 | 结合熵一起判断策略分布是否过尖或过平 |

论文特别提醒了两个反直觉的点：

**第一，长度不是越高越好。** 长度上升说明模型有更多探索空间，可能采样到更复杂的推理行为；但长度也可能在相当长的时间里停滞或下降（R1 论文也观察到类似现象）。所以长度要和验证准确率联合判断：如果长度涨、验证准确率不涨，可能是模型在学会“写更长”而不是“想更清楚”。

**第二，训练奖励和验证准确率可能脱节。** 论文说，最终训练集奖励往往和验证集准确率相关性很弱，这说明模型在过拟合训练集。这不是 DAPO 独有的问题，而是 RL 训练的一般风险；它提醒我们，不能拿训练奖励当作模型能力的唯一指标。

![四个训练动力学指标](images/fig08-dynamics.png)

*图 8：长度、奖励、熵、平均概率四类监控指标的示意趋势；据论文 Figure 7 重绘，不是逐点复现。*

因为没有 KL 项，DAPO 不能用“KL 距离”来监控策略偏离。它用熵、长度、奖励、验证准确率这组替代指标来判断训练是否健康。这也是“去掉 KL”之后必须补上的工程配套。

## 12 | 案例：反思行为是“长出来”的

论文第 4.4 节讲了一个有意思的现象：训练过程中，actor 的推理模式会动态演化。它不仅会强化已有的、有助于解题的模式，还会逐渐出现训练早期完全不存在的新模式。

论文给的例子是“检查和反思”：

- 训练早期，模型几乎不会回头检查之前的推理步骤。
- 训练后期，模型开始出现明显的反思和回溯行为，比如“等等，让我重新想想这个二面角”。

Table 2 展示了一个四面体几何题的输出片段：模型在设坐标、用距离公式之后，停下来重新审视二面角的处理方式，换了一个更几何的视角。论文把这种“wait a moment, let's rethink”视为反思行为涌现的证据。

附录 B 还有一个 Aimeville 居民计数的例子：模型先用容斥原理算出一个非整数，然后意识到不对，换了一种组合计数的方式重新表述。

这些案例的价值在于：**它们说明 RL 不只是把 base model 已有的能力“调出来”，还可能生成新的推理行为。** 这对理解“推理能力从哪来”很重要。

但证据强度要标清楚：

- **这是定性案例，不是频率统计。** 论文没有报告反思行为在多少比例的样本中出现，也没有做“有反思 vs 无反思”的准确率对比。
- **案例是挑选过的。** 论文展示的是“出现了反思”的正面例子，没有展示“反思了但仍然错”或“反思变成重复循环”的负面例子。
- **不能据此说“RL 创造了新能力”。** 更保守的说法是：RL 在奖励正确的最终答案时，间接强化了某些有助于解题的推理模式；这些模式在 base model 里可能已经以很低概率存在，只是被采样和强化了。

## 13 | 边界、局限与常见误读

DAPO 的结果很强，但它是一篇有明确适用范围的系统论文。下面这些点，是转述时最容易丢掉的。

### 13.1 规模与评测范围

| 边界 | 说明 |
|---|---|
| 单一基座 | 只用了 Qwen2.5-32B base；没有 7B、72B 或其它模型族的证据 |
| 单一任务 | 只做数学推理，主指标是 AIME 2024；没有代码、定理证明、通用推理的系统实验 |
| 单一基准 | AIME 2024 只有 30 道题；avg@32 降低评测方差，但不能代替多基准 |
| 无随机种子 | Table 1 是单点结果，没有均值±方差；小增量（如 +1）可能落在噪声里 |
| 无安全性评测 | 论文不涉及对齐、有害输出、越狱等风险；它训练的是解题能力，不是通用助手 |

### 13.2 方法层面的边界

| 设计 | 边界 |
|---|---|
| 去掉 KL | 适合“允许模型大幅偏离初始分布”的 long-CoT 推理；不适合需要保持行为约束的对齐场景 |
| 规则奖励 | 只适用于答案可验证的任务；开放域任务仍需要奖励模型，也就仍然面临 reward hacking |
| 整数答案 | 改变了题目分布；改写由 LLM 完成，错误率未系统报告 |
| Dynamic Sampling | 改变训练分布，偏向“难度适中”的题；采样成本动态增加 |
| Token-level Loss | 天然偏向长序列；需要长度控制配合；论文只给 +1 |
| Clip-Higher | ε_high=0.28 是实验选择；放宽上限会削弱信任域约束 |
| Overlong Shaping | 长度阈值依赖任务；会丢弃被截断的难样本 |

### 13.3 六个常见误读

**误读一：“DAPO 证明它比 R1-Zero 强。”**
论文的 50 对 47 不是控制变量实验：数据、代码、训练栈、评测细节都不同，47 还是 DeepSeek 报告里的数字。更准确的说法是：DAPO 在自己的开源系统里达到了 50 分，超过了 R1-Zero 报告的结果，并用更少的梯度步数。

**误读二：“50 分是 pass@1。”**
主表写的是 AIME24 avg@32。Figure 1 同时画了 avg@32、pass@32、cons@32 三条线。50 是 avg@32，不是单次 greedy 的准确率，也不是 pass@32。不同口径不能混着比。

**误读三：“四个技术是独立的，各值多少分可以相加。”**
Table 1 是渐进式消融，增量依赖加入顺序，技术之间有交互；没有独立消融、没有多 seed。+8、+1 这些数字只能当作“在这个顺序下的边际变化”，不能当作因果分解。

**误读四：“去掉 KL 是通用最佳实践。”**
DAPO 去掉 KL，是因为 long-CoT 推理需要大幅偏离初始策略，而且它用规则奖励提供了强约束。RLHF 里的 KL 仍然有它的作用：防止模型为了奖励而偏离人类可接受的行为。把 DAPO 的“无 KL”直接搬到对齐任务，是危险的。

**误读五：“Dynamic Sampling 是免费的。”**
它确实可能不显著拖慢墙钟时间（因为生成由长尾主导、收敛更快），但它增加了采样量、改变了数据分布、让 batch 组成依赖当前策略。论文没有报告采样成本的具体数字，也没有分析“过滤全错题”对学习难度的长期影响。

**误读六：“开源 = 容易复现。”**
DAPO 开源了算法、代码和数据，这是巨大的进步；但复现仍然需要 verl 栈、32B 模型的训练资源、正确的评测口径、以及论文没写全的工程细节。开源降低的是“不知道配方”的门槛，不是“没有算力也能跑”的门槛。

## 14 | 影响与结论

从论文发布后的开源 RL 实践看，“Clip-Higher + Dynamic Sampling + Token-level Loss + Overlong Shaping”这套组合被不少 GRPO 实现复用或改写。这不是论文本身的实验结论，但能说明它的影响。具体可以分三个层面：

**第一，它把“复现 R1”从玄学变成了可讨论的工程问题。** 在 DAPO 之前，社区知道 naive GRPO 效果不好，但很难说清差在哪；DAPO 把差距拆成四个具体的失败模式，并给每个模式一个可实现的修法。这比“我们训出了 50 分”更有价值。

**第二，它把系统开源当成了论文的一部分。** 算法、verl 代码、DAPO-Math-17K 数据一起放出，让后来者可以在同一个基座上做消融，而不是各自猜配方。这种“系统论文”的写法，对 RL 这种工程性极强的方向尤其重要。

**第三，它留下了一组可检验的设计选择。** Clip-Higher 的非对称 clip、Dynamic Sampling 的难度过滤、Token-level 的归约方式、Overlong 的分段惩罚，每一个都可以被后续工作单独研究、替换或反驳。它们不是不可质疑的教条，而是明确了假设和边界的工程决定。

回到标题里的三个词：

- **Decoupled Clip**：把信任域的上下限拆开，给探索 token 更多空间。
- **Dynamic sAmpling**：只让有非零优势的 prompt 进入 batch，保持梯度信号。
- **Policy Optimization**：仍然是在 GRPO 的框架里做策略优化，不是另起炉灶。

所以，DAPO 最准确的定位不是“一个全新的 RL 算法”，而是 **“一套针对 long-CoT 场景、把 GRPO 修到可复现、可扩展、可开源的系统方案”**。它的四个技术各自都不复杂，难的是识别出这四个问题、把它们组合起来，并用工程细节保证它们真的能在大规模训练里生效。

三句话总结：

1. **DAPO 的价值在诊断，不在发明。** 它把 naive GRPO 在 long-CoT 下的四个失败模式拆开，每个用一个最小改动修掉。
2. **50 分是系统结果，不是单点算法的胜利。** 数据、代码、超参、监控、评测口径共同贡献了这 20 分的提升；消融表只能看趋势，不能当因果分解。
3. **它的边界和它的方法一样重要。** 去掉 KL、规则奖励、整数答案、单一数学基准，都是特定场景的选择；搬到别的任务之前，要重新验证每一条假设。

## 参考文献

1. Qiying Yu, Zheng Zhang, Ruofei Zhu, et al. DAPO: An Open-Source LLM Reinforcement Learning System at Scale. arXiv:2503.14476, 2025.
2. John Schulman, Filip Wolski, Prafulla Dhariwal, Alec Radford, Oleg Klimov. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
3. John Schulman, Philipp Moritz, Sergey Levine, Michael Jordan, Pieter Abbeel. High-Dimensional Continuous Control Using Generalized Advantage Estimation. arXiv:1506.02438, 2015.
4. Zhihong Shao, Peiyi Wang, Qihao Zhu, et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
5. Daya Guo, Dejian Yang, Haowei Zhang, et al. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
6. Guangming Sheng, Chi Zhang, Zilingfeng Ye, et al. HybridFlow: A Flexible and Efficient RLHF Framework. arXiv:2409.19256, 2024.
7. An Yang, Baosong Yang, Beichen Zhang, et al. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
8. Long Ouyang, Jeffrey Wu, Xu Jiang, et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
9. Ilya Loshchilov, Frank Hutter. Decoupled Weight Decay Regularization. ICLR, 2019.
10. OpenAI. Learning to Reason with LLMs, 2024.
11. Kimi Team, Angang Du, Bofei Gao, et al. Kimi k1.5: Scaling Reinforcement Learning with LLMs. arXiv:2501.12599, 2025.
12. Qwen. QwQ-32B: Embracing the Power of Reinforcement Learning, 2024.
13. Jingcheng Hu, Yinmin Zhang, Qi Han, et al. Open-Reasoner-Zero: An Open Source Approach to Scaling Reinforcement Learning on the Base Model, 2025.
14. Jian Hu. Reinforce++: A Simple and Efficient Approach for Aligning Large Language Models. arXiv:2501.03262, 2025.
15. Amirhossein Kazemnejad, Milad Aghajohari, Eva Portelance, et al. VinePPO: Unlocking RL Potential for LLM Reasoning through Refined Credit Assignment. arXiv:2410.01679, 2024.
16. Zhipeng Chen, Yingqian Min, Beichen Zhang, et al. An Empirical Study on Eliciting and Improving R1-like Reasoning Models. arXiv:2503.04548, 2025.
17. Yufeng Yuan, Yu Yue, Ruofei Zhu, Tiantian Fan, Lin Yan. What's Behind PPO's Collapse in Long-CoT? Value Optimization Holds the Secret. arXiv:2503.01491, 2025.
18. Leo Gao, John Schulman, Jacob Hilton. Scaling Laws for Reward Model Overoptimization. arXiv:2210.10760, 2022.
19. Dario Amodei, Chris Olah, Jacob Steinhardt, et al. Concrete Problems in AI Safety. arXiv:1606.06565, 2016.
20. Victoria Krakovna, Jonathan Uesato, Vladimir Mikulik, et al. Specification Gaming: The Flip Side of AI Ingenuity, 2020.
