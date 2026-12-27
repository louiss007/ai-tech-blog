# DPO 论文精读：语言模型本身就是奖励模型

> 逐节拆解 2023 年 Stanford 论文 Direct Preference Optimization
>
> 适合读者：做过 RLHF、用过 PPO，想知道 DPO 到底省掉了什么、又保留了什么的人

2023 年 5 月，Stanford 的 Rafael Rafailov、Archit Sharma、Eric Mitchell、Stefano Ermon、Christopher Manning、Chelsea Finn 提交了 DPO。论文标题的后半句很抓人：**Your Language Model is Secretly a Reward Model**。它要回答的不是“人类偏好数据有没有用”，而是另一个更工程化的问题：既然偏好学习的终点是一个策略，为什么一定要先训一个奖励模型，再跑一遍强化学习？

当时主流的 RLHF 流水线有三步：先做监督微调（SFT），再用人类偏好训练奖励模型（RM），最后用 PPO 之类的算法让策略去最大化奖励，同时用 KL 惩罚把它拴在 SFT 模型附近。这条流水线有效，但很重：要同时维护多个模型，要在训练循环里不断从语言模型采样，还要调 PPO 的裁剪系数、KL 系数、价值网络、GAE 等一大堆东西。

DPO 的切入点是论文里最漂亮的一步：在“奖励最大化 + KL 约束”这个目标下，最优策略和奖励函数之间存在闭式关系。把这个关系反过来写，奖励就可以表示成“策略相对参考模型的对数概率比”。再把它代进 Bradley-Terry 偏好模型，配分函数会在两个回答相减时消掉，最后剩下的只是一个以策略为参数的二分类损失。

于是 DPO 把“训练奖励模型 + 用 RL 优化策略”两件事，压缩成“对策略做一次分类式的最大似然”。它不需要单独的奖励模型，不需要在微调过程中采样，也不需要 PPO。但要注意：**它并没有把奖励模型扔掉，而是把奖励模型藏进了策略里**；它也没有凭空绕开 KL 约束，而是把约束写进了损失函数的形式。

这篇精读按论文结构走：问题、RLHF 背景、完整推导、梯度解释、理论保证、四组实验、实现细节、边界和影响。重点会放在几个容易被转述带偏的地方：DPO 和 PPO 优化的到底是不是同一个目标、它为什么不需要 RL、它的“无奖励模型”是什么意思、以及论文的证据边界在哪里。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Direct Preference Optimization: Your Language Model is Secretly a Reward Model |
| 作者 | Rafael Rafailov、Archit Sharma、Eric Mitchell、Stefano Ermon、Christopher D. Manning、Chelsea Finn |
| 机构 | Stanford University；CZ Biohub |
| 发表 | 2023 年 5 月 arXiv:2305.18290；NeurIPS 2023；v3 于 2024 年 7 月更新 |
| 方法 | 用策略相对参考模型的对数比重参数化奖励，把 Bradley-Terry 偏好似然变成对策略的分类损失 |
| 实验 | IMDb 情感控制、Reddit TL;DR 摘要、Anthropic HH 单轮对话、CNN/DM 分布外测试 |
| 基线 | SFT、Preferred-FT、Unlikelihood、PPO、PPO-GT、Best of N |
| 关键数字 | TL;DR 胜率约 61%、PPO 57%；人类对比 58%；分布外 0.36 对 0.26；默认 β = 0.1 |

论文的一句话结论是：

**DPO 利用 KL 约束奖励最大化问题中“最优策略与奖励”的闭式关系，把奖励重参数化为策略相对参考模型的对数比，使 Bradley-Terry 偏好似然直接变成对策略的二分类损失；它在与 PPO 类 RLHF 相同的目标下，用离线偏好数据直接优化策略，在情感控制、摘要和单轮对话上达到或超过 PPO 类方法，同时去掉了显式奖励模型和训练循环中的采样。**

三个关键数字：

- 在 TL;DR 摘要上，DPO 在温度 0.0 时的 GPT-4 胜率约 61%，PPO 在其最佳温度 0.0 时约 57%；人类评估中，DPO 温度 0.25 的样本以 58% 的比例胜过 PPO 温度 0 的样本。
- 在分布外的 CNN/DM 新闻摘要上，DPO 对参考摘要的 GPT-4 胜率是 0.36（温度 0）和 0.31（温度 0.25），PPO 是 0.26 和 0.23。
- 默认超参数是 β = 0.1、batch size 64、RMSprop、学习率 1e-6；TL;DR 摘要任务改用 β = 0.5。模型规模最大到 6B。

## 01 | 问题：RLHF 的三步为什么又重又难稳

论文在第 3 节把 RLHF 拆成三个阶段：

| 阶段 | 做什么 | 产出 |
|---|---|---|
| SFT | 用高质量示范数据监督微调预训练模型 | π_SFT |
| 奖励建模 | 对同一个 prompt 采样两个回答，让人标注哪个更好；用 Bradley-Terry 模型拟合奖励 | r_φ |
| RL 微调 | 让策略最大化奖励，同时用 KL 惩罚限制它偏离 π_SFT | π_θ |

这套流程的工程成本很高。奖励建模阶段要训练一个和语言模型差不多大的奖励模型；RL 阶段要在训练循环里不断从当前策略采样，再用 PPO 更新。一个典型的 PPO-RLHF 系统里，至少同时存在四个模型：策略、参考策略、奖励模型、价值网络。显存、通信和调参复杂度都上去了。

更难的是稳定性。PPO 需要优势估计，需要价值网络，需要控制策略更新幅度；奖励模型又只是一个近似，策略优化得越久，越容易钻奖励模型的空子。论文在引言里说得很直接：RLHF 比监督学习复杂得多，涉及训练多个语言模型，并在训练循环中从语言模型采样，计算成本显著。

DPO 想做的事可以概括成一句话：**能不能不显式训奖励模型、不跑 RL，直接用一个监督式的损失，优化出和 RLHF 相同的目标解？**

![RLHF 的两段式与 DPO 的一步式](images/fig01-pipeline.png)

*图 1：RLHF 要先训奖励模型、再跑 PPO；DPO 用离线偏好数据直接对策略做分类。被省掉的是显式奖励模型和训练中的采样，不是参考模型。*

这个问题在论文之前并不是没人碰过。Christiano 等（2017）、Ziegler 等（2019）、Stiennon 等（2020）都已经用人类偏好训练奖励模型，再用 RL 微调语言模型。DPO 的新意不在于“用偏好数据”，而在于它给出了一个**闭式的策略目标**：偏好学习不再需要“先拟合奖励、再优化策略”的两段式，而可以一步到位。

论文在相关工作里把这条线拆得更细。一条是上下文 dueling bandit：用偏好或排序而不是绝对奖励来学习，但偏好标签通常是在线给出的；另一条是 preference-based RL：从二元偏好里学习，通常要先显式估计一个潜在打分函数，也就是奖励模型，再优化策略。DPO 的位置是：用固定的离线偏好数据，跳过显式奖励估计，单阶段直接优化策略。

## 02 | 背景：Bradley-Terry 与带 KL 约束的 RLHF 目标

先看偏好模型。假设存在一个我们看不到的潜在奖励函数 r\*(x, y)，Bradley-Terry 模型把“在 prompt x 下，回答 y1 比 y2 更好”的概率写成：

```text
p*(y1 ≻ y2 | x) =
  exp(r*(x, y1))
  ─────────────────────────────
  exp(r*(x, y1)) + exp(r*(x, y2))
```

等价地，它就是 sigmoid 作用在奖励差上：

```text
p*(y1 ≻ y2 | x) =
  σ(r*(x, y1) − r*(x, y2))
```

给定一个静态的偏好数据集 D = {(x, y_w, y_l)}，其中 y_w 是人类更喜欢的回答，y_l 是较差的回答，奖励模型 r_φ 用负对数似然训练：

```text
L_R(r_φ, D) =
  −E_(x,y_w,y_l)~D [
    log σ(r_φ(x,y_w) − r_φ(x,y_l))
  ]
```

这就是一个二分类：让好回答的奖励比差回答高。语言模型场景里，r_φ 通常从 SFT 模型初始化，在最后一层 transformer 上接一个线性头，输出一个标量。

然后是 RL 阶段。策略 π_θ 要最大化奖励，同时不能离参考策略 π_ref 太远：

```text
max_πθ E_(x~D, y~πθ(y|x)) [
  r_φ(x, y) − β·D_KL(
    πθ(y|x) || π_ref(y|x) )
]
```

其中 π_ref 通常就是 SFT 模型 π_SFT，β 控制偏离程度。这个 KL 项有三个作用：把策略限制在奖励模型仍然准确的分布内；维持生成多样性；防止策略 collapse 到少数高奖励回答上。

由于语言生成是离散的，这个目标对 θ 不可导，通常要用强化学习。标准做法是把奖励改写成：

```text
r(x, y) = r_φ(x, y)
  − β·( log πθ(y|x)
        − log π_ref(y|x) )
```

然后用 PPO 最大化。注意这一步：PPO 实际优化的“奖励”里，已经包含了一个逐 token 的 KL 惩罚。也就是说，PPO-RLHF 并不是在裸优化奖励模型，它一直在用一个参考模型把策略往回拉。

DPO 的推导就从这里开始。它不急着采样、不急着估优势，而是先问：这个 KL 约束奖励最大化问题的最优解，长什么样？

## 03 | 核心推导：从闭式最优策略到分类损失

这一节是论文的方法核心，附录 A.1 到 A.3 给了完整推导。我们把它拆成四步。

### 第一步：写出最优策略的闭式解

对任意奖励函数 r(x, y)，考虑：

```text
max_π E_(x~D, y~π) [
  r(x, y) − β·D_KL(
    π(y|x) || π_ref(y|x) )
]
```

把 KL 展开，经过整理，可以把目标写成：

```text
min_π E_(x~D) E_(y~π) [
  log( π(y|x) / π*(y|x) ) − log Z(x)
]
```

其中

```text
π*(y|x) =
  (1/Z(x))·π_ref(y|x)
  ·exp(r(x,y)/β)
Z(x) =
  Σ_y π_ref(y|x)·exp(r(x,y)/β)
```

Z(x) 只跟 x、π_ref 和奖励 r 有关，不依赖待优化的 π。于是最小化上面那个期望，等价于最小化 π 与 π\* 的 KL；由 Gibbs 不等式，KL 在两者相等时取 0。所以最优策略就是：

```text
π_r(y|x) =
  (1/Z(x))·π_ref(y|x)
  ·exp(r(x,y)/β)
```

这个式子的直觉很清楚：**最优策略是参考策略按 exp(r/β) 重新加权后的分布**。奖励高的回答权重更大，β 越小，奖励的影响越强，策略偏离参考策略越远。

### 第二步：把奖励反解出来

对上面的式子取对数，整理得到：

```text
r(x,y) = β·log( π_r(y|x) / π_ref(y|x) )
         + β·log Z(x)
```

这一步很关键。它说明：**给定一个最优策略，奖励函数可以被它相对参考模型的对数比表示出来，只差一个只跟 x 有关的项 β·log Z(x)**。

也就是说，奖励和策略不是两个独立的东西；在 KL 约束奖励最大化的框架下，它们在奖励等价类的意义下是一一对应的。这正是标题“语言模型本身就是奖励模型”的数学来源。

### 第三步：代进 Bradley-Terry，配分函数消掉

Bradley-Terry 只关心两个回答的奖励差：

```text
p*(y1 ≻ y2 | x) = σ(r*(x,y1) − r*(x,y2))
```

把第二步的表达式代进去。两个 β·log Z(x) 相减，正好抵消：

```text
p*(y1 ≻ y2 | x) =
  σ( β·log π*(y1|x)/π_ref(y1|x)
     − β·log π*(y2|x)/π_ref(y2|x) )
```

这是整个推导最漂亮的地方。配分函数 Z(x) 原本是 DPO 想绕开的东西——它要对所有可能的回答求和，在语言模型上根本算不起。但因为 Bradley-Terry 只看奖励差，而 Z(x) 只跟 x 有关，它在成对比较里自动消失了。

于是，人类偏好概率被写成了**只涉及策略和参考策略**的形式，不再出现奖励模型，也不再出现配分函数。

### 第四步：最大似然，得到 DPO 损失

既然偏好概率可以用策略表示，那就可以直接对策略做最大似然。把上面的 π\* 换成待优化的 π_θ，取负对数，得到 DPO 的目标：

```text
L_DPO(πθ; π_ref) =
  −E_(x,y_w,y_l)~D [
    log σ(
      β·log πθ(y_w|x)/π_ref(y_w|x)
      − β·log πθ(y_l|x)/π_ref(y_l|x)
    )
  ]
```

这就是论文的式 (7)。它看起来像一个二分类的 logistic loss，只不过分类器的“logit”是策略和参考策略在两个回答上的对数概率比之差。

把括号里的东西定义成隐式奖励：

```text
r̂θ(x,y) = β·log( πθ(y|x) / π_ref(y|x) )
```

损失就可以写成更紧凑的形式：

```text
L_DPO = −E[ log σ(
  r̂θ(x,y_w) − r̂θ(x,y_l) ) ]
```

这和奖励建模阶段的 Bradley-Terry 损失在形式上几乎一样。区别只在于：奖励不再是一个独立的网络 r_φ，而是由策略 π_θ 和参考策略 π_ref 共同定义的 r̂θ。

论文在附录 A.3 还把推导推广到了 Plackett-Luce 模型，也就是每个 prompt 有 K 个回答、人类给出完整排序的情况。此时损失变成一个排序式的最大似然，K = 2 时退化为 Bradley-Terry。主实验用的是成对比较，但框架不限于成对。

![推导链：从 KL 目标到分类损失](images/fig02-derivation.png)

*图 2：前四步是精确的变量替换；真正让 DPO 可训练的是“配分函数只依赖 x，在成对相减时消掉”。*

## 04 | DPO 目标与梯度：它在做什么

### 损失函数

把 DPO 损失展开，可以看得更清楚：

```text
L_DPO = −E[
  log σ(
    β·( log πθ(y_w|x)
         − log π_ref(y_w|x) )
    − β·( log πθ(y_l|x)
         − log π_ref(y_l|x) )
  )
]
```

括号里是“策略把好回答相对参考模型提升了多少”减去“策略把差回答相对参考模型提升了多少”。DPO 想让这个差值越大越好。

### 梯度

论文给出了对 θ 的梯度（附录 A.4）：

```text
∇θ L_DPO =
  −β·E[
    σ( r̂θ(x,y_l) − r̂θ(x,y_w) )
    ·( ∇θ log πθ(y_w|x)
        − ∇θ log πθ(y_l|x) )
  ]
```

这个梯度有三层含义：

**第一，方向。** 它提高好回答 y_w 的对数概率，降低差回答 y_l 的对数概率。这一点和直觉一致。

**第二，权重。** 前面的系数 σ(r̂θ(y_l) − r̂θ(y_w)) 是“隐式奖励模型把差回答排得比好回答高”的概率。如果模型已经认为 y_w 更好，这个权重就小；如果模型排反了，权重就大。也就是说，**DPO 会把更多更新预算花在模型当前判断错误的样本上**。

**第三，β 的双重角色。** β 既出现在隐式奖励的定义里，又乘在梯度外面。它既控制“奖励的尺度”，也控制“允许策略偏离参考模型的程度”。β 越小，隐式奖励越平，策略越敢动；β 越大，策略越保守。

论文特别强调了这个权重的重要性：一个不带权重的朴素版本会让语言模型退化。正文把证据指向附录 Table 3，而 Table 3 展示的是 unlikelihood 基线的输出——模型在 TL;DR 上反复生成 “when when when…”。严格说，Table 3 不是 DPO 去掉权重的消融实验，而是“只推高好回答、压低差回答”这类朴素目标的失败案例；论文用它来说明，为什么 DPO 需要这个动态权重，而不是简单地做概率比。

### DPO 的完整流程

论文给出的流程是：

1. 对每个 prompt x，从参考策略 π_ref 采样两个回答 y1、y2，让人标注偏好，构造离线数据集 D；
2. 用 D 和给定的 π_ref、β，最小化 L_DPO，优化 π_θ。

实际使用中，通常不会自己采样标注，而是复用公开的偏好数据集。如果数据集是用某个 SFT 模型采样得到的，就把 π_ref 初始化为那个 SFT 模型。如果拿不到 SFT 模型，论文建议用“在偏好回答 y_w 上做最大似然”来初始化 π_ref：

```text
π_ref = arg max_π
  E_(x,y_w)~D [ log π(y_w|x) ]
```

这样做是为了缓解“真实参考分布不可得”带来的分布偏移。

![DPO 的梯度在做什么](images/fig03-gradient.png)

*图 3：梯度方向是“推高 y_w、压低 y_l”；前面的 sigmoid 权重让模型把更多更新花在“排错了”的偏好对上。*

这里要澄清一个常见误解：**DPO 不是“没有奖励模型”，而是“没有单独的、显式的奖励模型”**。r̂θ = β log(πθ/π_ref) 就是一个奖励函数，只不过它的参数和策略共享。训练时不需要额外训一个 r_φ，但推理时仍然可以拿 r̂θ 给回答打分。

另一个误解是“DPO 不需要参考模型”。DPO 的损失里明确有 π_ref，训练时每个 batch 都要对策略和参考模型各做一次前向。显存上，它通常需要同时放下两个模型（或用 LoRA 等方式省显存）；计算上，它比 SFT 多一次参考模型前向。它省掉的是采样、奖励模型训练和 PPO 的迭代循环，不是参考模型。

## 05 | 理论：为什么换参数化不丢一般性

第 5 节回答一个自然的问题：把奖励限制成 r(x,y) = β log(π(y|x)/π_ref(y|x))，会不会损失奖励模型的表达能力？

论文先定义奖励函数的等价关系：

**定义 1**：两个奖励函数 r 和 r' 等价，当且仅当存在某个只依赖 x 的函数 f，使得 r(x,y) − r'(x,y) = f(x)。

在这个定义下，论文给出两个引理：

| 引理 | 内容 | 直觉 |
|---|---|---|
| Lemma 1 | 同一等价类里的奖励函数，诱导相同的偏好分布 | Bradley-Terry 只看奖励差，f(x) 在相减时消掉 |
| Lemma 2 | 同一等价类里的奖励函数，诱导相同的最优策略 | 最优策略里的 exp(f(x)/β) 会被配分函数归一化掉 |

然后是最关键的一个定理：

**Theorem 1**：在温和假设下，所有与 Plackett-Luce（特别是 Bradley-Terry）一致的奖励等价类，都可以用 r(x,y) = β log(π(y|x)/π_ref(y|x)) 的形式表示，其中 π 是某个模型。

证明思路是构造一个投影算子：

```text
f(r; π_ref, β)(x,y) =
  r(x,y) − β·log [
    Σ_y π_ref(y|x)·exp(r(x,y)/β)
  ]
```

这个算子减掉的正好是 β log Z(x)，只依赖 x，所以投影后的奖励和原奖励在同一等价类里；而投影后的形式恰好就是 β log(π_r/π_ref)。因此，重参数化没有丢掉任何等价类。

论文还给了 **Proposition 1**：每个奖励等价类里，满足上述重参数化形式的奖励函数是唯一的。也就是说，DPO 不是随便挑了一个代表，而是挑了一个规范代表——它对应的配分函数为 1，π(y|x) 是一个合法的概率分布。

这套理论说明了两件事：

1. **DPO 的隐式奖励没有损失 generality。** 它覆盖了所有 Bradley-Terry / Plackett-Luce 能表示的奖励类，只是把同一个等价类里的不同代表统一成了一个。
2. **绝对奖励不可识别，只有奖励差有意义。** 这是偏好学习的固有限制，不是 DPO 的缺陷。DPO 恢复的是等价类里的规范代表，不是“真实奖励”的绝对值。

第 5.2 节还从“控制即推断”的角度讨论了 actor-critic 的不稳定性。把 PPO 类目标里的归一化项看成参考策略的软价值函数：

```text
f(r_φ, π_ref, β)(x,y) =
  β·log Σ_y π_ref(y|x)·exp(r_φ(x,y)/β)
```

这一项不影响最优解，但没有它，策略梯度的方差会很高，训练不稳定。PPO 的做法是学一个价值网络来估计它，或者用人类回答的基线做单样本蒙特卡洛估计；价值网络本身又难训。DPO 的重参数化则让奖励函数不再需要这个基线——这是它在理论上更“干净”的地方。

不过要把话说完整：这是对目标函数结构的分析，不是“DPO 在实践中永远比 PPO 稳”的证明。DPO 仍有自己的不稳定来源：β 选得不对、偏好数据分布偏移、log 概率数值精度、参考模型和策略初始化不一致等。

## 06 | 实验设置：三个任务与两类评测

论文在三个开放式文本生成任务上做了实验，覆盖不同的模型规模和数据条件。

| 任务 | 数据与模型 | 评测方式 |
|---|---|---|
| IMDb 情感控制 | GPT-2-large；IMDb 影评前缀；用情感分类器造偏好对 | 真实奖励（分类器）与 KL 的前沿 |
| Reddit TL;DR 摘要 | GPT-J 6B SFT；Stiennon 等收集的人类偏好 | GPT-4 胜率，对照参考摘要 |
| Anthropic HH 单轮对话 | Pythia-2.8B；170k 人类对话；用 Preferred-FT 造参考模型 | GPT-4 胜率，对照被选回答 |

几个实现细节值得记下来：

- **IMDb 情感控制**：prompt 是 2–8 个 token 的影评前缀；用预训练情感分类器 siebert/sentiment-roberta-large-english 作为真实奖励；先在 IMDb 训练集的一个子集上 SFT 1 个 epoch，再对 25,000 个前缀各采样 4 个回答，用分类器构造 6 个偏好对。
- **TL;DR 摘要**：SFT 模型用 TRLX 框架训练；人类偏好数据来自 Stiennon 等，但请注意，这些偏好是在“另一个结构相似、训练方式相似的 SFT 模型”的样本上收集的，不是当前 SFT 模型自己的样本。
- **Anthropic HH 对话**：没有现成的 SFT 模型，所以先用 Preferred-FT 在被选回答上微调 Pythia-2.8B，把它作为参考模型，再用 DPO 训练。

基线包括：

| 基线 | 说明 |
|---|---|
| SFT | 只做监督微调 |
| Preferred-FT | 只在被选回答 y_w 上做监督微调 |
| Unlikelihood | 推高 y_w、压低 y_l，带一个系数 α |
| PPO | 用偏好数据训奖励模型，再跑 PPO |
| PPO-GT | 直接用真实奖励（仅情感任务有）跑 PPO，是 oracle |
| Best of N | 从 SFT 采样 N 个回答，用奖励模型挑最好的 |

评测分两类：情感任务有真实奖励，所以能画“奖励–KL 前沿”；摘要和对话没有真实奖励，所以用 GPT-4 做胜率评审，并在第 6.4 节用人类研究验证 GPT-4 的判断。

## 07 | 实验一：情感控制与 reward–KL 前沿

第一组实验是最干净的：奖励函数是已知的情感分类器，所以可以直接衡量每个算法在“奖励”和“KL”之间的取舍。

论文对每个算法扫了不同的保守程度：

| 算法 | 扫描的超参数 |
|---|---|
| DPO | β ∈ {0.05, 0.1, 1, 5} |
| PPO | 目标 KL ∈ {3, 6, 9, 12} |
| Unlikelihood | α ∈ {0.05, 0.1, 0.5, 1} |
| Preferred-FT | 不同随机种子 |

一共 22 次运行。每 100 步在测试 prompt 上评估一次，计算真实奖励和序列级 KL。

论文的结论是：**DPO 给出了效率最高的前沿**——在相同的 KL 下，DPO 的奖励最高；或者说，在相同的奖励下，DPO 的 KL 最低。它不仅优于 PPO，甚至优于能直接访问真实奖励的 PPO-GT。

这个结果有两层意义：

**第一，它验证了“同一个目标，不同的优化路径”。** DPO 和 PPO 优化的都是带 KL 约束的奖励最大化，但 DPO 用闭式解把策略直接参数化，PPO 用策略梯度去逼近。前沿更好，说明 DPO 的优化效率更高，至少在这个受控任务上如此。

**第二，PPO-GT 是 oracle，DPO 超过它，说明差距不只是“奖励模型不够好”。** 即使把真实奖励交给 PPO，PPO 的优化过程仍然不如 DPO 高效。一个自然的解释是：DPO 的目标形式更直接，不需要价值网络和优势估计；论文第 5.2 节对 actor-critic 不稳定性的分析支持这一点。

但要克制地读这张图：

- 这里的“奖励”是一个情感分类器，不是人类对“有用、无害、诚实”的综合判断。它衡量的是“能不能把情感往正面推”，不是“回答质量好不好”。
- 奖励–KL 前沿是受控实验，任务是单维的。它不能直接外推到摘要和对话。
- DPO 的 β 扫描和 PPO 的 KL 扫描不是同一个超参数空间，不能简单说“DPO 用更少的调参就赢了”；论文的卖点之一是 DPO 对 β 不敏感，但这仍是经验观察。

![reward–KL 前沿：越靠左上越好](images/fig04-frontier.png)

*图 4：据论文 Figure 2 重绘的示意图，不是逐点复现。DPO 在整个 KL 区间取得最高奖励；PPO-GT 是能访问真实奖励的 oracle。*

## 08 | 实验二：TL;DR 摘要

第二组实验换到真实的 Reddit TL;DR 摘要，用 Stiennon 等收集的人类偏好。DPO、PPO 和 Preferred-FT 都从同一个 GPT-J SFT 模型出发，用 GPT-4 计算“相对测试集参考摘要”的胜率，采样温度从 0.0 扫到 1.0。

核心数字：

| 方法 | 最佳温度 | GPT-4 胜率 |
|---|---|---|
| DPO | 0.0 | 约 61% |
| PPO | 0.0 | 约 57% |
| Preferred-FT | — | 相比 SFT 提升不明显 |
| Best of N | — | DPO 的最高胜率高于它 |

论文的表述是：DPO 在温度 0.0 时约 61%，超过 PPO 在其最佳温度 0.0 时的 57%；DPO 的最高胜率也高于 Best of N 基线。并且，论文说他们没有认真调 DPO 的 β，所以这个结果可能低估了 DPO 的潜力。

另一个值得注意的现象是温度鲁棒性。DPO 在不同采样温度下表现相对稳定；PPO 在高温度下会退化，甚至掉到基础 GPT-J 的水平。论文用 Figure 2 右侧的曲线展示了这一点。

为什么温度鲁棒性重要？因为部署时的采样温度往往不是训练时固定的那个值。一个方法如果只在某个窄温度区间里好，工程上就得多一层调参。DPO 在这组实验里表现得“更平”，这是它的实用优势之一。

但也要把口径说清楚：

- **61% 和 57% 都是 GPT-4 判的胜率，不是人类胜率。** 人类研究（第 6.4 节）给出的是另一组数字：DPO 温度 0.25 的样本以 58% 的比例胜过 PPO 温度 0 的样本。这两个 58% 和 61% 不能混为一谈。
- **胜率是相对参考摘要的，不是绝对质量。** 61% 的意思是“GPT-4 认为 DPO 的摘要比数据集参考摘要更好”，不是说 61% 的摘要都完美。
- **偏好数据和当前 SFT 模型不完全匹配。** 偏好对来自另一个相似但不同的 SFT 模型；DPO 的 π_ref 是当前的 TRLX SFT 模型。论文用这个设置来模拟“复用公开偏好数据”的真实场景，但它也引入了分布偏移。
- **长度是一个混淆因素。** GPT-4 的简单提示（S）偏好更长、更啰嗦的摘要；论文因此在主结果里用了简洁提示（C），并在人类研究中对比了两个提示。这说明评审提示会显著影响胜率。

## 09 | 实验三：Anthropic HH 单轮对话

第三组实验是 Anthropic Helpful and Harmless 数据集上的单轮对话。这个任务没有标准 SFT 模型，论文的做法是：

1. 从预训练 Pythia-2.8B 出发；
2. 用 Preferred-FT 在被选回答上微调，得到参考模型；
3. 用 DPO 在这个参考模型上继续训练；
4. 用 GPT-4 比较各方法与测试集“被选回答”的胜率。

结果的关键句是：**DPO 是唯一一个在这组数据上超过“被选回答”的计算高效方法**。Best of 128 也能达到类似或更好的水平，但它需要在测试时为每个 query 采样 128 个回答，计算上不实用。

论文还提到，他们试了一个公开的、在 Anthropic HH 上训过的 PPO 模型，但找不到一个 prompt 或采样温度能让它超过基础 Pythia-2.8B。基于这个观察，加上 TL;DR 上两种方法优化同一个奖励函数，论文把 Best of 128 当作 PPO 级性能的粗略代理。

这里必须提醒：**对话任务里的 PPO 对比是弱的。** 论文没有自己训一个强 PPO 基线，而是引用了一个外部模型，并且这个模型没有跑赢基础模型。所以“DPO 在对话上达到或超过 PPO”这个结论，在对话任务上主要是靠 Best of N 代理和 TL;DR 的迁移，而不是一场干净的 PPO 对 DPO 头对头。

DPO 在对话上的另一个观察是收敛快。Figure 3 右侧显示，DPO 在训练早期就达到较好的胜率，之后在不同温度下保持相对稳定；训练后期有轻微下降。论文在局限里追问，这是否是“奖励过度优化”的一种表现，但没有展开研究。

## 10 | 实验四：分布外泛化

第四组实验测试分布外泛化。论文把在 Reddit TL;DR 上训练的 DPO 和 PPO 策略，直接拿到 CNN/DailyMail 新闻摘要上评测，不做任何新闻领域的微调。GPT-4 的提示词只把 “forum post” 换成 “news article”。

| 方法 | 温度 0 | 温度 0.25 |
|---|---|---|
| DPO | 0.36 | 0.31 |
| PPO | 0.26 | 0.23 |

DPO 在两个温度下都明显高于 PPO。论文的解读是：这提供了初步证据，说明 DPO 策略的泛化能力至少不弱于 PPO；而且 DPO 没有使用 PPO 所用的额外未标注 Reddit prompt。

这个实验的价值在于它回应了一个合理的质疑：DPO 是离线算法，只在固定偏好数据上训练，会不会更容易过拟合数据分布？至少在这个 OOD 设置里，答案是否定的。

但证据强度有限：

- 只有一个 OOD 数据集（CNN/DM），一个方向（Reddit → 新闻）。
- 胜率是 GPT-4 判的，绝对数值不高（0.23–0.36），说明两个方法在 OOD 上都不算强。
- 没有做多 seed、多领域的系统实验，不能据此说“DPO 的泛化普遍更好”。

![三组关键数字，三种评测口径](images/fig05-benchmarks.png)

*图 5：TL;DR、CNN/DM 分布外、人类头对头是三种不同口径；61%、0.36、58% 不能放在同一个尺度上比较。*

## 11 | 评测可信度：GPT-4 与人类判断

摘要和对话的主结果都依赖 GPT-4 评审，所以论文专门做了一项人类研究来验证。研究用的是 TL;DR 摘要，比较三个方法与“PPO 温度 0”的胜率：

| 方法 | 人类胜率 | GPT-4 简洁提示胜率 |
|---|---|---|
| DPO | 58% | 54% |
| SFT | 43% | 32% |
| PPO-1 | 17% | 12% |

三个对比的人类评审人数分别是 272、122、199；GPT-4 简单提示的胜率分别是 47%、27%、13%。一致率如下：

| 对比 | GPT-4 简单提示 | GPT-4 简洁提示 |
|---|---|---|
| DPO 与人类 | 70% | 67% |
| SFT 与人类 | 77% | 79% |
| PPO-1 与人类 | 86% | 85% |

人类与人类的一致率：DPO 是 65%，PPO-1 是 87%，SFT 没有收集多个人类判断。论文的结论是：GPT-4 与人类的一致率，通常和人类评审员之间的一致率相当；简洁提示（C）给出的胜率更接近人类，所以主结果用 C 提示。

这张表有几个读法：

**第一，GPT-4 的绝对胜率会随提示变化。** 同一个 DPO 样本，简单提示给 47%，简洁提示给 54%，人类给 58%。三种口径的排序一致，但数值差异不小。这也是为什么论文主结果用 C 提示，并且在附录里公开了完整提示词。

**第二，一致率不是“准确率”。** 70%–87% 的一致率说明 GPT-4 的判断和人类有较强相关性，但不代表它在每个样本上都对。论文的用法是“用 GPT-4 做大规模相对比较”，不是“用 GPT-4 替代人类做绝对质量判定”。

**第三，人类研究本身也有边界。** 只有三个对比，每个对比的评审人数不同，SFT 没有收集多个人类判断（所以它的人类–人类一致率空缺）；评审界面、评审员招募和提示词都在附录里，但样本量仍然有限。

![人类研究与 GPT-4 评审的一致性](images/fig06-human-study.png)

*图 6：人类胜率、两种 GPT-4 提示的胜率，以及三者之间的一致率。GPT-4 与人类的一致率接近人类评审员之间的一致率。*

## 12 | 实现：一段损失函数与四个超参数

DPO 的实现确实简单。论文附录 B 给了 PyTorch 版本的核心损失，下面略作简化：

```python
import torch.nn.functional as F

def dpo_loss(pi_logps, ref_logps,
             yw_idxs, yl_idxs, beta):
    pi_yw = pi_logps[yw_idxs]
    pi_yl = pi_logps[yl_idxs]
    ref_yw = ref_logps[yw_idxs]
    ref_yl = ref_logps[yl_idxs]

    pi_logratios = pi_yw - pi_yl
    ref_logratios = ref_yw - ref_yl

    diff = pi_logratios - ref_logratios
    losses = -F.logsigmoid(beta * diff)

    rewards = beta * (
        pi_logps - ref_logps
    ).detach()
    return losses, rewards
```

这段代码里，`pi_logps` 和 `ref_logps` 是每个回答的序列级对数概率（通常是回答 token 的 logprob 之和），`yw_idxs` 和 `yl_idxs` 是偏好对在 batch 里的索引。损失就是 `-logsigmoid(β·(策略对数比之差 − 参考对数比之差))`。

超参数如下：

| 超参数 | 默认值 | 备注 |
|---|---|---|
| β | 0.1 | TL;DR 摘要用 0.5 |
| batch size | 64 | — |
| 优化器 | RMSprop | 学习率 1e-6 |
| 学习率 warmup | 150 步 | 从 0 线性升到 1e-6 |

几个工程上容易踩坑的点：

- **对数概率的计算口径要一致。** 策略和参考模型必须用同样的 tokenization、同样的回答边界、同样的求和方式；prompt 部分要 mask 掉，只对回答 token 求和。
- **参考模型的对数概率可以预计算。** 如果偏好数据固定、π_ref 不变，ref_logps 可以在训练前算好存下来，省掉一半前向。
- **显存。** 最直接的做法是同时加载策略和参考模型；显存紧张时可以用 LoRA、量化或把参考模型放 CPU，但这些都会改变数值行为，需要重新验证。
- **β 不是“越小越好”。** β 太小，策略偏离参考模型太远，容易过优化；β 太大，策略几乎不动，学不到偏好。论文在 TL;DR 上用 0.5，比默认的 0.1 大，说明它确实需要按任务调。

论文说 DPO “几乎不需要调超参数”，这句话要相对地理解：相比 PPO 的一整套裁剪、KL、价值网络、GAE 配置，DPO 的调参面小很多；但 β、学习率、batch、warmup 仍然存在，而且 β 对任务敏感。

## 13 | 边界与局限

论文自己承认或暴露出来的边界，可以整理成一张表：

| 局限 | 说明 |
|---|---|
| 规模 | 实验最大到 6B；没有更大规模的证据 |
| 离线数据 | 只用固定偏好数据集；不做在线探索，分布偏移会影响效果 |
| 理论假设 | 依赖 Bradley-Terry / Plackett-Luce、π_ref 处处为正、β > 0 和精确优化 |
| 奖励过度优化 | Figure 3 右侧有轻微下降；论文只列为未来工作，没有系统研究 |
| 超参数 | β 按任务变（0.1 对 0.5）；“几乎不调参”是相对 PPO 而言 |
| 评测 | 主结果依赖 GPT-4；胜率对提示敏感；对话任务缺少强 PPO 基线 |
| 计算 | 训练时要同时前向策略和参考模型；省掉的是采样和 RL 循环，不是参考模型 |
| 数据质量 | 偏好数据的覆盖、标注者一致性、长度偏差都会进入最终策略 |

还有几个容易被忽略的点：

**第一，DPO 的“无奖励模型”是“无单独奖励模型”。** 隐式奖励 r̂θ 仍然存在，只是和策略共享参数。你不能拿 DPO 说“奖励建模不重要了”；论文说的恰恰是“奖励可以用策略表示”。

**第二，DPO 的 KL 约束是目标形式上的约束，不是运行时保证。** 损失来自带 KL 的奖励最大化问题，但在有限数据、有限参数化和有限步数下，策略的 KL 可能超出预期。工程上仍然要监控 KL、早停或调 β。

**第三，DPO 仍然会 reward hacking，只是 hacking 的对象变成了偏好数据。** 偏好数据只覆盖有限的行为维度；策略可能在这些维度上刷高隐式奖励，却在其他维度退化。论文在对话任务里观察到的后期轻微下降，就是一个信号。

**第四，DPO 的泛化证据是初步的。** OOD 实验只有一个数据集、一个方向，不能支撑“DPO 泛化普遍更好”的强结论。

下面这张表把几个常见说法和更准确的表述放在一起：

| 常见说法 | 更准确的说法 |
|---|---|
| DPO 不需要奖励模型 | 不需要单独的显式奖励模型；策略本身就是隐式奖励模型 |
| DPO 完全不用 RL | 目标仍来自 KL 约束奖励最大化；只是用闭式解和分类损失替代了 RL 循环 |
| DPO 一定比 PPO 好 | 在论文的三个任务和 6B 规模上达到或超过；不代表所有任务和规模 |
| DPO 没有超参数 | β、学习率、batch、warmup 都要调；β 对任务敏感 |
| DPO 有 KL 硬约束 | 只有目标形式上的约束；有限优化下不保证 KL 不越界 |
| DPO 可以无限优化 | 仍会过度优化；论文自己观察到了后期轻微下降 |
| DPO 是离线算法，所以更简单 | 训练循环更简单，但数据收集、参考模型和 logprob 管线仍然要搭 |

## 14 | 影响：从 Zephyr 到 Llama 3

DPO 之后，偏好优化迅速分成两条路：一条继续改进 DPO 本身，另一条把 DPO 当成工业流水线里的标准组件。

**工业采用**：

- Zephyr-7B（2023）用 DPO 做对齐，是早期有影响力的开源 DPO 模型之一；
- Tulu 2（2023）把 DPO 放进开源指令微调配方；
- Llama 3（2024）在 SFT 和拒绝采样之后，主要用 DPO 做偏好优化；
- Qwen2（2024）、Qwen2.5（2024）的技术报告里，DPO 也是后训练的一部分，Qwen2.5 还结合了 GRPO。

**方法变体**：

| 方法 | 主要改动 |
|---|---|
| IPO | 把 DPO 的 sigmoid 损失换成回归式目标，缓解对偏好数据的过拟合 |
| KTO | 不要求成对比较，只用“好/坏”二元反馈 |
| ORPO | 把偏好优化和 SFT 合并，去掉参考模型 |
| SimPO | 去掉参考模型，用长度归一化的平均对数概率做隐式奖励 |
| CPO | 把 SFT 项并入偏好目标，并用均匀参考模型替代 π_ref |

**后续路线**：

- **在线 / 迭代 DPO**：不再只用固定离线数据，而是用当前策略采样新回答、重新标注或自我标注，缓解分布偏移；
- **自博弈 / 合成偏好**：用模型自己生成偏好数据，降低人工标注成本；
- **GRPO / RLVR**：在推理任务上，在线 RL 又回来了。GRPO 去掉了 PPO 的价值网络，用组内相对优势；RLVR 用可验证奖励做强化学习。它们和 DPO 不是替代关系，而是不同数据条件下的不同工具。

DPO 的历史位置可以这样概括：它把“偏好优化”从“必须搭一套 RLHF 系统”变成了“一个损失函数 + 一份偏好数据”。这大幅降低了复现门槛，也让偏好数据成为模型后训练的核心资产。但它没有消灭 RL：当任务需要在线探索、需要可验证奖励、需要模型自己生成数据时，RL 仍然是更强的工具。DPO 的流行，更多是因为它把“离线偏好学习”这一块做到了足够简单、足够稳。

![DPO 的位置：从 RLHF 到偏好优化工具箱](images/fig07-lineage.png)

*图 7：DPO 是离线偏好优化的分水岭；此后的变体在去参考模型、支持二元反馈、抗过拟合上继续改进，工业界则把它当成后训练的标准组件。*

## 15 | 结论：三句话

1. **DPO 的核心是一个变量替换。** 在 KL 约束奖励最大化问题里，最优策略和奖励有闭式关系；把奖励写成策略相对参考模型的对数比，Bradley-Terry 偏好似然就变成了对策略的分类损失，配分函数在成对相减时自动消掉。
2. **它去掉的是“显式奖励模型 + RL 循环”，不是“奖励”和“KL 约束”。** 隐式奖励 r̂θ = β log(πθ/π_ref) 仍然存在；参考模型仍然要前向；KL 约束仍然通过 β 和损失形式起作用。
3. **它的证据是经验性的，但在论文范围内足够有说服力。** 情感控制的 reward–KL 前沿、TL;DR 的 61% 对 57%、人类评估的 58%、分布外的 0.36 对 0.26，说明“离线偏好数据 + 分类损失”可以逼近甚至超过 PPO 类 RLHF；边界是规模、离线分布、过度优化和评测口径。

用一句话收束：

**DPO 的贡献不是证明了“RL 没有必要”，而是发现了一个被忽视的恒等式：在 KL 约束奖励最大化的框架里，策略和奖励本来就是同一枚硬币的两面；把奖励翻过来写成策略，偏好学习就从“训练两个模型、跑一个 RL 循环”变成了“对一个模型做一次分类”。**

## 参考文献

1. Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., Finn, C. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS 2023. arXiv:2305.18290.
2. Christiano, P. F., Leike, J., Brown, T., Martic, M., Legg, S., Amodei, D. Deep Reinforcement Learning from Human Preferences. NeurIPS 2017. arXiv:1706.03741.
3. Ziegler, D. M., Stiennon, N., Wu, J., Brown, T. B., Radford, A., Amodei, D., Christiano, P., Irving, G. Fine-Tuning Language Models from Human Preferences. arXiv:1909.08593, 2019.
4. Stiennon, N., Ouyang, L., Wu, J., Ziegler, D. M., Lowe, R., Voss, C., Radford, A., Amodei, D., Christiano, P. Learning to Summarize from Human Feedback. NeurIPS 2020. arXiv:2009.01325.
5. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C., Mishkin, P., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
6. Bai, Y., Jones, A., Ndousse, K., Askell, A., Chen, A., DasSarma, N., et al. Training a Helpful and Harmless Assistant with Reinforcement Learning from Human Feedback. arXiv:2204.05862, 2022.
7. Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J., Jones, A., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
8. Bradley, R. A., Terry, M. E. Rank Analysis of Incomplete Block Designs: I. The Method of Paired Comparisons. Biometrika, 39(3/4):324–345, 1952.
9. Plackett, R. L. The Analysis of Permutations. Journal of the Royal Statistical Society: Series C, 24(2):193–202, 1975.
10. Luce, R. D. Individual Choice Behavior: A Theoretical Analysis. Wiley, 1959.
11. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
12. Schulman, J., Levine, S., Abbeel, P., Jordan, M., Moritz, P. Trust Region Policy Optimization. ICML 2015. arXiv:1502.05477.
13. Bong, H., Rinaldo, A. Generalized Results for the Existence and Consistency of the MLE in the Bradley-Terry-Luce Model. ICML 2022. arXiv:2110.11487.
14. Azar, M. G., Rowland, M., Piot, B., Guo, D., Calandriello, D., Valko, M., Munos, R. A General Theoretical Paradigm to Understand Learning from Human Preferences (IPO). AISTATS 2024. arXiv:2310.12036.
15. Ethayarajh, K., Xu, W., Muennighoff, N., Jurafsky, D., Kiela, D. KTO: Model Alignment as Prospect Theoretic Optimization. ICML 2024. arXiv:2402.01306.
16. Hong, J., Lee, N., Thorne, J. ORPO: Monolithic Preference Optimization without Reference Model. EMNLP 2024. arXiv:2403.07691.
17. Meng, Y., Xia, M., Chen, D. SimPO: Simple Preference Optimization with a Reference-Free Reward. NeurIPS 2024. arXiv:2405.14734.
18. Xu, H., Sharaf, A., Chen, Y., et al. Contrastive Preference Optimization: Pushing the Boundaries of LLM Performance in Machine Translation (CPO). ACL 2024. arXiv:2401.08417.
19. Tunstall, L., Beeching, E., Lambert, N., et al. Zephyr: Direct Distillation of LM Alignment. arXiv:2310.16944, 2023.
20. Ivison, H., Wang, Y., Pyatkin, V., et al. Camels in a Changing Climate: Enhancing LM Adaptation with Tulu 2. arXiv:2311.10702, 2023.
21. Dubey, A., Jauhri, A., Pandey, A., et al. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
22. Qwen Team. Qwen2 Technical Report. arXiv:2407.10671, 2024.
23. Qwen Team. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
24. Shao, Z., Wang, P., Zhu, Q., et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models (GRPO). arXiv:2402.03300, 2024.
25. Gao, L., Schulman, J., Hilton, J. Scaling Laws for Reward Model Overoptimization. ICML 2023. arXiv:2210.10760.
26. Zheng, L., Chiang, W.-L., Sheng, Y., et al. Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena. NeurIPS 2023. arXiv:2306.05685.
27. Maas, A. L., Daly, R. E., Pham, P. T., Huang, D., Ng, A. Y., Potts, C. Learning Word Vectors for Sentiment Analysis. ACL 2011.
28. Völske, M., Potthast, M., Syed, S., Stein, B. TL;DR: Mining Reddit to Learn Automatic Summarization. New Frontiers in Summarization Workshop (EMNLP), 2017.
29. Rafailov, R., et al. Scaling Laws for Reward Model Overoptimization in Direct Alignment Algorithms. arXiv:2406.02900, 2024.
30. Sharma, A., et al. A Critical Evaluation of AI Feedback for Aligning Large Language Models. arXiv:2402.12366, 2024.
