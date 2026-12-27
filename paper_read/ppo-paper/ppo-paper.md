# PPO 论文精读：用裁剪替代信任域，把策略优化做成一阶算法

> 逐节拆解 2017 年 OpenAI 论文 Proximal Policy Optimization Algorithms
>
> 适合读者：用过 PPO 或 RLHF，想知道 clip 到底在裁什么、它为什么有效、边界在哪的人

2017 年 7 月，OpenAI 的 John Schulman、Filip Wolski、Prafulla Dhariwal、Alec Radford、Oleg Klimov 发布了 PPO。论文总共 12 页，方法部分只有几页，却成了此后几年最常用的策略优化算法之一：从 MuJoCo 连续控制、Atari，到 OpenAI Five，再到 InstructGPT 的 RLHF 第三步，PPO 都是默认算法。

论文想解决的问题很具体：TRPO 用 KL 约束把策略更新限制在信任域内，稳定、样本效率好，但要做共轭梯度、二阶近似，实现复杂，还不兼容 dropout 和策略/价值网络共享参数。能不能只用一阶梯度，就拿到 TRPO 的大部分好处？

PPO 的答案是：不直接约束 KL，而是给概率比 `r_t(θ)` 做裁剪，取裁剪前后目标的较小值，得到一个“悲观”的替代目标；然后对同一批数据做多轮 minibatch 更新。方法上只比普通策略梯度多几行代码，却能在连续控制和 Atari 上同时拿到稳定性和样本效率。

这篇精读按论文结构走：问题、策略梯度与 TRPO 背景、裁剪目标、自适应 KL、完整算法、四组实验、为什么有效、边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Proximal Policy Optimization Algorithms |
| 作者 | John Schulman、Filip Wolski、Prafulla Dhariwal、Alec Radford、Oleg Klimov |
| 机构 | OpenAI |
| 发表 | 2017 年 7 月 arXiv:1707.06347；2017 年 8 月更新 v2 |
| 方法 | PPO-Clip（论文主推）+ PPO-Penalty（自适应 KL） |
| 实验 | 7 个 MuJoCo 任务、3 个 Roboschool 人形任务、49 个 Atari 游戏 |
| 基线 | TRPO、CEM、Vanilla PG、A2C、A2C + Trust Region、ACER |
| 关键数字 | ε = 0.2；归一化分数 0.82；Atari 样本复杂度 30/49 胜 |

论文的一句话结论是：

**PPO 用裁剪的概率比构造一个悲观替代目标，在只看一阶梯度的情况下近似 TRPO 的信任域；它允许同一批 on-policy 数据做多轮 minibatch 更新，在 MuJoCo 和 Atari 上取得比同期在线策略梯度方法更好的样本效率与稳定性，代价是失去 TRPO 式的单调改进保证。**

三个关键数字：

- 连续控制上，裁剪版 PPO 的归一化分数是 0.82，不做裁剪或惩罚是 -0.39；ε 取 0.1、0.2、0.3 时分别是 0.76、0.82、0.70。
- Atari 49 个游戏里，按“全部训练期平均奖励”计，PPO 赢 30 个、ACER 赢 18 个、A2C 赢 1 个；按“最后 100 episode 平均奖励”计，ACER 赢 28 个、PPO 赢 19 个、A2C 赢 1 个、平局 1 个。
- 连续控制对比是 7 个任务 × 3 个随机种子 × 100 万步，共 21 次运行；这个“21”是后面读 Table 1 的分母。

## 01 | 问题：三种主流方法，各有短板

论文开篇把当时的深度强化学习分成三条线：Deep Q-learning、Vanilla Policy Gradient、Trust Region / Natural Policy Gradient。三条线都能用神经网络做函数逼近，但各自都有明显的工程缺口。

| 方法 | 长处 | 短板 |
|---|---|---|
| Deep Q-learning | 离散动作、样本效率高 | 连续控制表现差；函数逼近下的稳定性缺乏理论解释 |
| Vanilla PG | 实现最简单，直接优化策略 | 每个样本只更新一次；步长敏感；同一轨迹多步更新容易崩 |
| TRPO | KL 信任域，稳定、样本效率好 | 共轭梯度 + 二阶近似，实现复杂；不兼容 dropout 和参数共享 |

论文想要的是一个同时满足三点的算法：**可扩展**（能上大模型和并行实现）、**数据效率高**、**鲁棒**（换任务不用大改超参数）。

Q-learning 在连续控制上不行；Vanilla PG 的数据效率和鲁棒性不够；TRPO 稳，但太重。PPO 的位置就在这三者之间：用一阶梯度，尽量拿到 TRPO 的稳定性，同时保留 Vanilla PG 的简单和通用。

![三种方法各有短板，PPO 在中间取平衡](images/fig01-problem-space.png)

*图 1：DQN、Vanilla PG、TRPO 各缺一块；PPO 想在简单、稳定、通用之间取一个工程上更好的平衡。*

这里有一个容易被忽略的细节：论文对 Vanilla PG 的批评不是“梯度估计有偏”，而是“同一批数据做多步更新没有理论依据”。普通策略梯度的目标 `L_PG` 只在当前策略附近有意义；同一个轨迹反复优化，策略会离开采样分布，更新会变得破坏性的大。PPO 后面所有的设计，都是为了解决“怎么安全地多用几遍数据”。

## 02 | 背景：策略梯度与 TRPO

先看策略梯度的基本形式。设 `π_θ(a|s)` 是随机策略，`Â_t` 是优势函数的估计，最常用的梯度估计是：

```text
g = E_t[ ∇_θ log π_θ(a_t|s_t) · Â_t ]
```

对应的目标函数是：

```text
L_PG(θ) = E_t[ log π_θ(a_t|s_t) · Â_t ]
```

自动微分实现里，构造 `L_PG` 再求导，就得到上面的梯度估计。问题在于：如果在同一批轨迹上对 `L_PG` 做多步优化，目标函数的“局部有效性”很快失效。论文在 6.1 节说，这种做法经常导致破坏性的大更新；结果没有单独展示，但和“不做裁剪、不加惩罚”的设置差不多，甚至更差。

TRPO 的做法是加一个信任域约束。它最大化重要性采样比加权的优势，同时约束新旧策略的平均 KL：

```text
maximize
  E_t[ (π_θ(a_t|s_t) / π_old(a_t|s_t)) · Â_t ]
subject to
  E_t[ KL(π_old(·|s_t), π_θ(·|s_t)) ] ≤ δ
```

这个约束问题可以用共轭梯度近似求解：对目标做线性近似，对约束做二次近似。理论上的替代形式其实是惩罚项：

```text
maximize E_t[
  (π_θ/π_old)·Â_t − β·KL(π_old, π_θ)
]
```

但论文指出，TRPO 最终用的是硬约束，而不是惩罚，因为很难选一个在不同问题上都合适的 `β`；甚至同一个问题在训练过程中，合适的 `β` 也会变。更关键的是，**固定 `β` 加 SGD 并不足以复现 TRPO 的单调改进**，还需要额外修改。

这句话是 PPO 的出发点：既然“加惩罚”不够好，“解约束”又太重，那就换一个目标函数，让“偏离旧策略”这件事在目标里自动变得不划算。

## 03 | 核心：裁剪替代目标

定义概率比：

```text
r_t(θ) = π_θ(a_t|s_t) / π_old(a_t|s_t)
```

在 `θ = θ_old` 时，`r_t = 1`。TRPO 的替代目标是 CPI（conservative policy iteration）目标：

```text
L_CPI(θ) = E_t[ r_t(θ) · Â_t ]
```

不加约束地最大化 `L_CPI`，会让策略更新过大。PPO 的目标是：

```text
L_CLIP(θ) = E_t[
  min( r_t(θ)·Â_t,
       clip(r_t(θ), 1−ε, 1+ε)·Â_t )
]
```

其中 `ε` 是超参数，论文实验里取 0.2。这个目标由三部分组成：

- 第一项 `r_t·Â_t` 就是 `L_CPI`；
- 第二项把 `r_t` 裁剪到 `[1−ε, 1+ε]`，再去乘优势；
- 最外层取 `min`，得到的是“裁剪版”和“未裁剪版”中更小的那个。

`min` 的作用是让目标变成未裁剪目标的**悲观下界**：当概率比的变化会让目标变好时，裁剪项忽略这部分好处；当变化会让目标变差时，未裁剪项保留这部分惩罚。用论文的话说：只在“会让目标改进”的时候忽略概率比变化，在“会让目标变差”的时候保留它。

具体到优势的符号，行为是不对称的：

| 优势符号 | 概率比越界方向 | 目标怎么处理 |
|---|---|---|
| `A > 0` | `r > 1+ε` | 裁剪到 `1+ε`，不再奖励继续增大 |
| `A > 0` | `r < 1−ε` | 不裁剪，保留 `r·A`，鼓励回到区间 |
| `A < 0` | `r < 1−ε` | 裁剪到 `1−ε`，不再奖励继续减小 |
| `A < 0` | `r > 1+ε` | 不裁剪，保留 `r·A`，鼓励回到区间 |

这张表是理解 PPO 的关键。对于正优势的动作，PPO 不希望策略“过度自信”地把概率推得比 `1+ε` 还高；对于负优势的动作，PPO 也不希望策略“过度回避”地把概率压得比 `1−ε` 还低。两个方向都只截断“有利方向的越界”，保留“不利方向的惩罚”，所以它像一个软性的信任域。

在 `θ_old` 附近，`L_CLIP` 和 `L_CPI` 是一阶等价的，因为 `r = 1` 时裁剪不生效；只有当策略走远、`r` 离开 `[1−ε, 1+ε]` 之后，两者才开始分叉。论文的 Figure 1 画了单个时间步的 `L_CLIP` 随 `r` 的变化，Figure 2 则沿着 PPO 更新方向做插值，展示 `L_CLIP` 是 `L_CPI` 的下界，并且对过大的策略更新有惩罚。Figure 2 对应 Hopper-v1 的第一次更新，更新后的策略与旧策略的 KL 大约是 0.02，`L_CLIP` 正好在这个点达到最大。

![裁剪目标：正优势截断上界，负优势截断下界](images/fig02-clip-curves.png)

*图 2：`L_CLIP` 随概率比 `r` 的变化；`min` 只忽略有利方向的越界，保留不利方向的惩罚。*

这里必须把“下界”说准确。论文说的是：`L_CLIP` 是**未裁剪替代目标**的下界，不是真实策略性能的下界。TRPO 的单调改进保证依赖“替代目标在 KL 约束下是性能的下界”这一整套理论；PPO 的裁剪目标没有重新证明这套理论。它借用的是 TRPO 的直觉：不要一次走太远。把 `L_CLIP` 当成“有理论保证的信任域”，是过度解读。

也正因如此，PPO 的 clip 不是硬 KL 约束。它作用在每个样本的概率比上，不直接约束整批数据的平均 KL；它没有“每次更新 KL 必须小于 δ”的保证。它只是一个工程上很好用的软约束。

## 04 | 另一条路线：自适应 KL 惩罚

论文没有把裁剪当成唯一解。它还给了另一个版本：直接优化带 KL 惩罚的目标，并让惩罚系数 `β` 自适应。

```text
L_KLPEN(θ) = E_t[
  r_t(θ)·Â_t
  − β·KL(π_old(·|s_t), π_θ(·|s_t))
]
```

每次策略更新时，先用几个 epoch 的 minibatch SGD 优化这个目标，然后计算实际的平均 KL：

```text
d = E_t[ KL(π_old(·|s_t), π_θ(·|s_t)) ]
```

再按下面的规则调整 `β`：

- 如果 `d < d_targ / 1.5`，说明更新太小，`β ← β / 2`；
- 如果 `d > d_targ × 1.5`，说明更新太大，`β ← β × 2`。

论文说，1.5 和 2 这两个系数是启发式的，算法对它们不敏感；`β` 的初始值也不重要，因为几步之内就会自动调整。这个版本在实验里**不如裁剪版**，论文把它作为重要基线保留下来。

今天回看，PPO 其实是一个家族：`PPO-Clip` 和 `PPO-Penalty` 是两种典型实现。论文的主实验用的是裁剪版；后来的 RLHF 系统里，KL 惩罚版也很常见，因为语言模型需要一个明确的“不要离 SFT 太远”的约束。把“PPO”默认理解成 `PPO-Clip`，是后来的社区习惯，不是论文的唯一含义。

## 05 | 完整算法：actor-critic、GAE 与熵

实际实现里，PPO 通常和 actor-critic 一起用：策略网络输出动作分布，价值网络输出状态价值 `V(s)`。如果两个网络共享参数，损失函数要把策略替代目标、价值误差和熵奖励合在一起：

```text
L(θ) = E_t[
  L_CLIP(θ) − c1·L_VF(θ) + c2·S[π_θ](s_t)
]
```

其中 `L_VF = (V_θ(s_t) − V_t^target)^2` 是价值函数的平方误差，`S` 是熵，`c1`、`c2` 是系数。熵奖励的作用是鼓励探索，防止策略过早变得确定。

优势估计用截断的广义优势估计（GAE）。论文先给了有限视野的估计：

```text
Â_t = −V(s_t) + r_t + γ·r_{t+1} + ...
      + γ^(T−t+1)·r_{T−1} + γ^(T−t)·V(s_T)
```

再给出 GAE 的截断版本：

```text
Â_t = δ_t + (γλ)·δ_{t+1} + ...
      + (γλ)^(T−t+1)·δ_{T−1}
δ_t = r_t + γ·V(s_{t+1}) − V(s_t)
```

当 `λ = 1` 时，GAE 退化成上面的有限视野估计；`λ` 越小，方差越低、偏差越大。论文实验里 `γ = 0.99`、`λ = 0.95`。

完整的 PPO actor-critic 流程如下：

```text
for iteration = 1, 2, ...:
  for actor = 1 ... N:
    run pi_old for T steps
    compute A_1 ... A_T (GAE)
  for epoch = 1 ... K:
    for minibatch of size M <= N*T:
      update theta on L_CLIP + VF - entropy
  theta_old <- theta
```

![PPO 的一轮迭代：采样、估计优势、K 个 epoch、同步旧策略](images/fig03-algorithm-loop.png)

*图 3：每轮只采一次数据，`N·T` 条 transition 被复用 `K` 个 epoch；结束后同步 `θ_old` 并重新采样。*

每一步的含义：

- `N` 个 actor 并行采样，每个跑 `T` 步，一共得到 `N·T` 条 transition；
- 用 GAE 估计每条 transition 的优势；
- 在这批 `N·T` 条数据上做 `K` 个 epoch 的 minibatch 更新，minibatch 大小 `M ≤ N·T`；
- 更新结束后把 `θ_old` 同步成 `θ`，丢弃这批数据，重新采样。

`K` 个 epoch 是 PPO 和 Vanilla PG 的关键区别：Vanilla PG 每个样本只用一次，PPO 把同一批数据用 `K` 次。裁剪的目标就是让这 `K` 次复用不至于把策略推得太远。

MuJoCo 实验的超参数如下：

| 超参数 | 值 |
|---|---|
| Horizon `T` | 2048 |
| Adam 学习率 | 3 × 10⁻⁴ |
| epoch 数 `K` | 10 |
| minibatch 大小 | 64 |
| 折扣 `γ` | 0.99 |
| GAE 参数 `λ` | 0.95 |

这组设置里，策略和价值网络不共享参数，所以 `c1` 不起作用；也没有用熵奖励。Atari 的设置不同：`c1 = 1`、`c2 = 0.01`，`T = 128`，`K = 3`，minibatch 是 `32 × 8`，裁剪系数是 `0.1 × α`，`α` 从 1 线性退火到 0。这些差异说明 PPO 的超参数不是“一套打天下”，而是按领域调整的。

## 06 | 实验一：替代目标对比

第一组实验只比较替代目标本身。论文在 7 个 MuJoCo 连续控制任务上训练 100 万步，每个任务跑 3 个随机种子，共 21 次运行。每次运行的分数是最后 100 个 episode 的平均总奖励；然后对每个环境做平移和缩放，让随机策略得 0、当时最好结果得 1，再对 21 次运行取平均。

策略网络是两层 64 单元的 tanh MLP，输出高斯分布的均值，标准差作为独立参数学习；价值网络单独训练，不和策略共享参数。

| 类别 | 设置 | 归一化分数 |
|---|---|---|
| 无约束 | 无裁剪、无惩罚 | -0.39 |
| 裁剪 | ε = 0.1 | 0.76 |
| 裁剪 | ε = 0.2 | 0.82 |
| 裁剪 | ε = 0.3 | 0.70 |
| 自适应 KL | `d_targ = 0.003` | 0.68 |
| 自适应 KL | `d_targ = 0.01` | 0.74 |
| 自适应 KL | `d_targ = 0.03` | 0.71 |
| 固定 KL | `β = 0.3` | 0.62 |
| 固定 KL | `β = 1` | 0.71 |
| 固定 KL | `β = 3` | 0.72 |
| 固定 KL | `β = 10` | 0.69 |

![Table 1：不同替代目标的归一化分数](images/fig04-table1-scores.png)

*图 4：裁剪 ε = 0.2 的归一化分数最高；不裁剪的版本为负分，说明更新已经破坏策略。*

这张表有几个读法：

**第一，裁剪版最好，但优势不是压倒性的。** 0.82 对自适应 KL 最好的 0.74，差 0.08；对固定 KL 最好的 0.72，差 0.10。论文的结论是“裁剪版表现最好”，不是“其他方法完全不行”。

**第二，不裁剪的 -0.39 不是“稍微差一点”。** 论文解释说，这个负分主要来自 HalfCheetah：不做裁剪或惩罚时，策略在那个环境上比随机策略还差。这正是“同一批数据多步更新会破坏策略”的直接证据。

**第三，ε 不敏感。** 0.1、0.2、0.3 分别得到 0.76、0.82、0.70，说明在一个合理区间内，裁剪阈值不是需要精调的关键超参数。论文还试过在对数空间做裁剪，结果没有更好。

**第四，自适应 KL 比固定 KL 稳。** 三个 `d_targ` 得到 0.68–0.74，而固定 `β` 从 0.3 到 10 得到 0.62–0.72。固定 `β` 的问题正是论文在背景里说的：一个系数很难同时适配不同问题和不同训练阶段。

需要提醒的是，Table 1 只给了 21 次运行的平均分，没有给标准差或置信区间。0.08 的差距在 3 个种子的噪声下是否显著，论文没有做统计检验；所以更稳妥的表述是“裁剪版在这组基准上平均最好”，而不是“裁剪版必然更好”。

## 07 | 实验二：连续控制对比

第二组实验把 PPO 和当时的几个强基线放在一起：TRPO、CEM、带自适应步长的 Vanilla PG、A2C、A2C + Trust Region。PPO 用裁剪版，`ε = 0.2`，其他超参数沿用上一节。

论文的结论是：**PPO 在几乎所有的连续控制环境上优于这些方法**。这组对比的证据是 Figure 3 的学习曲线，而不是一张逐环境的最终分数表；论文没有给出类似 Table 1 的汇总数字，所以这里不应该编造具体分数。

几个值得注意的点：

- A2C 是 A3C 的同步版本，论文说它的表现和异步版相同或更好；这也是 PPO 选择 A2C 作为主要对比对象的原因之一。
- TRPO 是 PPO 最直接的对照：两者都想要信任域，但 PPO 只用一阶梯度。PPO 在多数环境上不输 TRPO，实现却简单得多。
- CEM 和 Vanilla PG 是更早的基线；它们在部分任务上能跑，但整体不如 PPO 稳。
- 这组实验的训练长度是 100 万步，7 个环境，每个 3 个种子；曲线看的是学习速度和最终水平，不是单点分数。

这组实验的意义不在于“PPO 每个环境都赢”，而在于：**一个一阶算法，在连续控制上达到了 TRPO 级别的效果**。这是论文标题里“proximal”想要表达的东西：不需要真的解一个信任域问题，也能得到近似信任域的更新行为。

## 08 | 实验三：高维人形控制

第三组实验把 PPO 推到高维连续控制：一个 3D 人形机器人，要跑、要转向、要在地上爬起来，甚至要在被方块砸的情况下完成任务。论文用了三个 Roboschool 任务：

- `RoboschoolHumanoid`：只做向前运动；
- `RoboschoolHumanoidFlagrun`：目标位置每 200 步随机变化，或者到达目标就换；
- `RoboschoolHumanoidFlagrunHarder`：机器人被方块砸，需要爬起来继续跑。

这组实验的超参数和 MuJoCo 不同：

| 超参数 | 值 |
|---|---|
| Horizon `T` | 512 |
| epoch 数 `K` | 15 |
| minibatch 大小 | 4096 |
| 折扣 `γ` | 0.99 |
| GAE 参数 `λ` | 0.95 |
| actor 数 | 32（locomotion）、128（flagrun） |
| 动作分布 log 标准差 | 从 -0.7 线性退火到 -1.6 |
| Adam 学习率 | 按目标 KL 自动调整 |

论文给的是三条学习曲线（Figure 4）和一组策略执行的静帧（Figure 5），没有逐任务的最终分数表。曲线显示 PPO 能在 5000 万到 1 亿步的尺度上把三个任务学起来；Figure 5 展示了机器人在目标位置变化后转身跑向新目标的过程。

这组实验的作用是证明 PPO 不只在小规模、低维的 MuJoCo 任务上有效。高维人形控制的动作空间更大、信用分配更难，PPO 仍然能跑出可用的策略。论文还提到，同期 Heess 等人的工作用了 PPO 的自适应 KL 版本学习 3D 机器人的运动策略，这是一个独立的外部证据。

## 09 | 实验四：Atari

第四组实验换到离散动作的 Atari。论文在 Arcade Learning Environment 的 49 个游戏上比较 PPO、A2C 和 ACER，三个算法用相同的策略网络结构（和 Mnih 等人的 A2C 实现一致）。PPO 的超参数如下：

| 超参数 | 值 |
|---|---|
| Horizon `T` | 128 |
| Adam 学习率 | `2.5 × 10⁻⁴ × α` |
| epoch 数 `K` | 3 |
| minibatch 大小 | `32 × 8` |
| 折扣 `γ` | 0.99 |
| GAE 参数 `λ` | 0.95 |
| actor 数 | 8 |
| 裁剪系数 | `0.1 × α` |
| 价值损失系数 `c1` | 1 |
| 熵系数 `c2` | 0.01 |

其中 `α` 从 1 线性退火到 0。这个设置和 MuJoCo 的差别很大：`T` 更短、`K` 更小、minibatch 更大、用了价值损失和熵奖励。再次说明 PPO 需要按领域调参。

论文用两个指标计分：

- **全部训练期的平均 episode 奖励**：偏向“学得快”，奖励早期就表现好的算法；
- **最后 100 个 episode 的平均奖励**：偏向“最终性能”，奖励训练结束时的水平。

每个游戏用 3 次试验的平均值比较，赢家拿走 1 分。结果如下：

| 指标 | PPO 胜 | 最强对手胜 |
|---|---|---|
| 全部训练期平均奖励 | 30 | ACER 18（A2C 1） |
| 最后 100 episode 平均奖励 | 19 | ACER 28（A2C 1，平局 1） |

![Atari：两种计分口径下的胜场](images/fig05-atari-wins.png)

*图 5：按“学得快”计，PPO 赢 30/49；按“最终性能”计，ACER 赢 28/49，PPO 赢 19/49。*

这张表最容易被转述成“PPO 在 Atari 上全面超过 ACER”，但数据不是这个意思：

- 按样本复杂度（全部训练期平均）看，PPO 确实更强：30 对 18；
- 按最终性能（最后 100 episode）看，ACER 更强：28 对 19；
- PPO 的卖点是“和 ACER 差不多的效果，但实现简单得多”，不是“每个指标都赢”。

具体到游戏，差异也很大。下面挑 10 个游戏看最终分数（40M 帧，约 10M 步）：

| 游戏 | PPO | 最强对手 |
|---|---|---|
| Alien | 1850.3 | ACER 1655.4 |
| BattleZone | 17366.7 | ACER 8983.3 |
| Kangaroo | 9928.7 | ACER 50.0 |
| Zaxxon | 5008.7 | ACER 29.0 |
| Enduro | 758.3 | ACER 0.0 |
| Freeway | 32.5 | ACER 0.0 |
| Breakout | 274.8 | ACER 456.4 |
| DemonAttack | 11378.4 | ACER 38808.3 |
| Gopher | 2932.9 | ACER 37802.3 |
| VideoPinball | 37389.0 | ACER 156225.6 |

PPO 在 Kangaroo、Zaxxon、Enduro、Freeway 这类游戏上优势极大，但在 Breakout、DemonAttack、Gopher、VideoPinball 上明显落后 ACER。这说明“Atari 平均胜场”不能替代逐游戏分析；不同算法的归纳偏置在不同游戏上差异很大。

论文对 Atari 的总结是克制的：PPO 的样本复杂度显著好于 A2C，和 ACER 相近，但实现简单得多。它没有说 PPO 是 Atari 上的最强算法。

## 10 | 为什么有效：四层解释

PPO 的公式很短，但“为什么有效”可以拆成四层。

**第一层：悲观替代目标。** `min` 的作用是去掉“有利方向越界”的奖励，保留“不利方向越界”的惩罚。策略如果想把正优势动作的概率推得过高，超过 `1+ε` 之后目标不再增加；如果想把负优势动作的概率压得过低，低于 `1−ε` 之后目标也不再增加。结果是：策略没有动机离开 `[1−ε, 1+ε]`，但一旦走错方向，目标会把它拉回来。

**第二层：一阶的近似信任域。** 在 `θ_old` 附近，`L_CLIP` 和 `L_CPI` 一阶等价，梯度方向一致；走远之后，裁剪项把目标压平。这样不需要共轭梯度、不需要二阶近似，只用一阶梯度就能得到“不要走太远”的行为。它不是 TRPO 的严格近似，但保留了 TRPO 最重要的工程直觉。

**第三层：样本复用。** Vanilla PG 每个样本只更新一次；PPO 把 `N·T` 条数据复用 `K` 个 epoch。样本效率的提升主要来自这里。裁剪的作用是让复用变得安全：如果没有裁剪，多步更新会像 6.1 节的“无裁剪”设置一样，把策略推到采样分布之外。

**第四层：工程通用性。** PPO 只要求能算 `π_θ(a|s)` 和 `V(s)`，不要求二阶导数；它可以和共享策略/价值网络、dropout、辅助损失、RNN、并行 actor 一起用。论文在结论里说，从 Vanilla PG 改到 PPO 只需要几行代码；这句话对工程落地非常重要。

但也要把“不成立”的部分说清楚：

| 常见说法 | 更准确的说法 |
|---|---|
| PPO 是 TRPO 的严格近似 | 是一阶、裁剪式的近似；没有 TRPO 的单调改进保证 |
| clip 等价于 KL 硬约束 | clip 作用在逐样本概率比上，不是全局 KL 约束 |
| PPO 一定比 TRPO 好 | 论文在特定基准上更好；实现细节和调参影响很大 |
| PPO 没有超参数 | ε、K、M、T、γ、λ、学习率都要按领域调 |

论文自己也没有声称 `L_CLIP` 是真实性能的下界。它说的是未裁剪替代目标的下界；真实性能的下界需要 TRPO 那套 KL 约束下的理论。PPO 把“信任域”从一条硬约束变成了一个软性的目标形状，这是它简单的原因，也是它没有理论保证的原因。

## 11 | 边界与局限

先看论文自己承认或暴露出来的边界：

| 局限 | 说明 |
|---|---|
| 只有经验证据 | 没有单调改进证明；`L_CLIP` 的下界是对替代目标而言 |
| 基准范围有限 | MuJoCo、Roboschool、Atari；没有真实机器人、没有语言任务 |
| 超参数按领域变 | MuJoCo、Roboschool、Atari 的 `T`、`K`、`M`、`c1`、`c2` 都不同 |
| on-policy | 每轮采样后丢弃数据；样本效率仍受限于采样成本 |
| 依赖价值网络 | 需要 `V(s)` 和 GAE；价值网络的误差会进入优势估计 |
| Atari 是胜场统计 | 49 个游戏、3 次试验；没有逐游戏的显著性检验 |
| 没有系统的 wall-time 对比 | 摘要提到 wall-time，但正文主要是学习曲线和分数 |

还有几个容易被忽略的点：

- 论文的“无裁剪”失败案例主要来自 HalfCheetah；它说明破坏性更新会发生，但没有给出一个跨所有环境的失败率。
- Table 1 的 21 次运行是 7 个任务 × 3 个种子；每个设置只跑 3 个种子，方差没有被充分报告。
- Atari 的比较对象是 A2C 和 ACER，不是 DQN；论文在引言里批评了 Q-learning，但实验没有把 DQN 拉进来做同条件对比。
- 论文的 PPO 是 on-policy 的；它没有使用经验回放。后来的 off-policy 方法在样本效率上可能更强，但 PPO 的优势是稳定、简单、容易并行。

论文之后的研究还补充了两类问题：

**实现细节很重要。** Engstrom 等（2020）在“Implementation Matters in Deep Policy Gradients”里发现，PPO 相对 TRPO 的优势，有相当一部分来自代码级优化（奖励缩放、观测归一化、优势归一化、学习率退火、价值损失裁剪等），而不是目标函数本身。Andrychowicz 等（2021）的大规模实证研究也得出类似结论：在线策略 RL 的很多“算法差异”其实是实现差异。Huang 等（2022）把 PPO 的 37 个实现细节逐条列出，说明为什么同一个公式在不同代码库里表现不同。

**裁剪不等于 KL 受控。** 逐样本的概率比裁剪，不能保证整批数据的平均 KL 不超过某个值；在某些状态下，策略仍可能发生较大的分布偏移。后来的工作会用 KL 早停、自适应 KL、价值损失裁剪等手段补这个缺口。把 PPO 当成“有硬信任域保证”的算法，会在工程上踩坑。

## 12 | 影响：从 MuJoCo 到 RLHF

PPO 的影响力远超论文本身的实验范围。它后来成了很多系统的默认策略优化器：

- **OpenAI Five**：Dota 2 的智能体以 PPO 为基础，配合 LSTM、团队奖励和大量工程技巧；
- **RLHF**：InstructGPT 的第三步用 PPO 优化奖励模型给出的偏好奖励；这一步的目标里有一个逐 token 的 KL 惩罚，让策略不要离 SFT 太远。按本文的分类，这更接近 `PPO-Penalty`，而不是论文主推的 `PPO-Clip`；
- **机器人与游戏**：PPO 长期是 MuJoCo、Atari、Isaac Gym 等基准上的强基线；
- **后续算法**：DPO（2023）直接用偏好数据优化策略，去掉了显式奖励模型和 RL 循环；GRPO（2024）用组内相对优势替代价值网络，去掉了 PPO 的 critic。它们都在回应 PPO 的成本和复杂度，但也都把 PPO 当作参照系。

![PPO 的位置：从 TRPO 到 RLHF](images/fig06-lineage.png)

*图 6：PPO 把 TRPO 的信任域直觉做成一阶算法；此后的 RLHF、DPO、GRPO 都在这条线上继续演化。*

PPO 为什么能留下来？三个原因：

1. **简单**：不需要二阶优化，不需要解约束问题，几行代码就能从 Vanilla PG 改过来；
2. **稳**：裁剪目标对步长和超参数不那么敏感，适合大规模并行；
3. **通用**：能和共享网络、RNN、辅助损失、分布式 actor 一起用，适合工程系统。

但它不是免费的。on-policy 采样成本高；价值网络要训练；KL 和裁剪系数要调；奖励模型被“刷爆”时，PPO 会把策略推到奖励模型的漏洞里。RLHF 里的 PPO 之所以看起来复杂，不是因为公式难，而是因为这些工程约束多。

## 13 | 结论：三句话

1. **PPO 的核心不是新的梯度估计，而是新的替代目标。** 它用 `clip` 把概率比限制在 `[1−ε, 1+ε]`，再取 `min`，得到一个悲观的替代目标；这让同一批数据可以安全地做多轮 minibatch 更新。
2. **它用一阶方法换掉了 TRPO 的硬约束。** 在旧策略附近，它和 CPI 目标一阶等价；走远之后，裁剪项把目标压平。它保留了信任域的直觉，但没有 TRPO 的单调改进保证。
3. **它的证据是经验性的，但足够有说服力。** MuJoCo 上 0.82 对 -0.39，Atari 上 30/49 的样本复杂度胜场，说明“简单 + 稳 + 可并行”的组合在工程上非常有效；边界是超参数、实现细节和 on-policy 成本。

用一句话收束：

**PPO 的贡献不是证明了“裁剪一定优于 KL”，而是把“如何安全地多用几遍数据”这个问题，变成了一个几行代码就能实现的目标函数；它让策略优化从“需要信任域求解器”变成“一阶梯度 + 一个 clip”，也让后来的 RLHF 有了一个足够简单、足够稳的起点。**

## 参考文献

1. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
2. Schulman, J., Levine, S., Moritz, P., Jordan, M. I., Abbeel, P. Trust Region Policy Optimization. ICML 2015. arXiv:1502.05477.
3. Schulman, J., Moritz, P., Levine, S., Jordan, M., Abbeel, P. High-Dimensional Continuous Control Using Generalized Advantage Estimation. ICLR 2016. arXiv:1506.02438.
4. Kakade, S., Langford, J. Approximately Optimal Approximate Reinforcement Learning. ICML 2002.
5. Mnih, V., et al. Human-level control through deep reinforcement learning. Nature 518:529–533, 2015.
6. Mnih, V., et al. Asynchronous Methods for Deep Reinforcement Learning. ICML 2016. arXiv:1602.01783.
7. Wang, Z., et al. Sample Efficient Actor-Critic with Experience Replay. ICLR 2017. arXiv:1611.01224.
8. Williams, R. J. Simple Statistical Gradient-Following Algorithms for Connectionist Reinforcement Learning. Machine Learning 8:229–256, 1992.
9. Kingma, D., Ba, J. Adam: A Method for Stochastic Optimization. ICLR 2015. arXiv:1412.6980.
10. Todorov, E., Erez, T., Tassa, Y. MuJoCo: A Physics Engine for Model-Based Control. IROS 2012.
11. Brockman, G., et al. OpenAI Gym. arXiv:1606.01540, 2016.
12. Bellemare, M., Naddaf, Y., Veness, J., Bowling, M. The Arcade Learning Environment: An Evaluation Platform for General Agents. IJCAI 2015.
13. Duan, Y., Chen, X., Houthooft, R., Schulman, J., Abbeel, P. Benchmarking Deep Reinforcement Learning for Continuous Control. arXiv:1604.06778, 2016.
14. Heess, N., et al. Emergence of Locomotion Behaviours in Rich Environments. arXiv:1707.02286, 2017.
15. Szita, I., Lőrincz, A. Learning Tetris Using the Noisy Cross-Entropy Method. Neural Computation 18(12):2936–2941, 2006.
16. Ouyang, L., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
17. Christiano, P., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS 2017. arXiv:1706.03741.
18. Ziegler, D. M., et al. Fine-Tuning Language Models from Human Preferences. arXiv:1909.08593, 2019.
19. Engstrom, L., Ilyas, A., Santurkar, S., Tsipras, D., Janoos, F., Rudolph, O., Madry, A. Implementation Matters in Deep Policy Gradients: A Case Study on PPO and TRPO. ICLR 2020. arXiv:2005.12729.
20. Andrychowicz, M., et al. What Matters in On-Policy Reinforcement Learning? A Large-Scale Empirical Study. ICLR 2021. arXiv:2006.05990.
21. Huang, S., Dossa, R. F. J., Raffin, A., Kanervisto, A., Wang, W. The 37 Implementation Details of Proximal Policy Optimization. ICLR Blog Track 2022.
22. Rafailov, R., et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. NeurIPS 2023. arXiv:2305.18290.
23. Shao, Z., et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
