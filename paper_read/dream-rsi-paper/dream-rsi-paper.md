# Dream-RSI 精读：把探索历史变成一台可以重放的世界

递归自改进（Recursive Self-Improvement，RSI）最常见的画面，是一个 agent 不断提出候选、拿到评分、把反馈折进下一次尝试。这个循环在算法设计、数学优化、系统调优和 agent 自改进里都出现过，而且随着目标变难，循环会越拉越长：不是几十次尝试，而是成千上万次「提出—评估」。

到了这个尺度，真正稀缺的东西不再是「想出一个候选」，而是「把下一次算力花在哪」。探索策略决定先开哪条分支、同时跑几个尝试、什么时候停止、什么时候回头。策略好，同样的 agent 调用能换来更高的发现质量；策略差，算力会在已经饱和的方向上反复打转。

Dream-RSI 盯住的正是这一层。它不改进基座 agent，也不改进评估器，而是把「探索策略」本身做成一段可执行的代码，然后让这段代码在历史发现树里反复「做梦」：读已经记录下来的结果，快速评估许多替代策略，再把最好的那个放回线上。论文在 9 个任务、4 个领域上做了验证，发现质量有竞争力，若干设置下明显减少了发现 agent 的调用次数。

这篇文章按论文结构完整拆一遍：先看它要解决的两难，再看「历史即模拟器」这个核心洞察，然后是三层循环、形式化、回放目标、策略改写和四组实验；最后把消融、相关工作、证据边界和工程落地分开讲清楚。

![Dream-RSI 的核心循环](images/fig01-loop.png)

*图 1：Dream-RSI 的三层循环。线上探索产生发现树，发现树沉淀为回放世界，策略在回放世界里做梦改进，再回到线上。全程只改探索策略的代码，基座 agent、评估器和执行接口不动。*

## 00 | 论文速览：它改的不是模型，是「怎么找」

| 项目 | 内容 |
|---|---|
| 题目 | Dream-RSI: Recursive Self-Improvement through Evolving Worlds |
| 作者 | Tong Zheng、Xidong Wu、Zheng Zhang、Zhankui He、Chaoyi Zhang、Benjamin Coleman、Ruoqiao Wei、Di Bai、Haolin Liu、Rui Liu、Xue Wang、Yue Zhuan、Wang-Cheng Kang、Renkai Xiang、Heng Huang、Xinwu Cheng、Yunsong Guo |
| 机构 | Google；Google DeepMind；University of Maryland, College Park；University of Virginia |
| 版本 | arXiv:2609.14858v2，2026-10-06，cs.CL；正文 11 页，全文 25 页 |
| 代码 | github.com/zhengkid/Dream-RSI；dream-rsi.com |
| 发现模型 | Gemini-3.1-Pro（主）；Gemini-3.7-Flash（Lasso 对照）；Claude Opus 4.8 + Claude Code（harness） |
| 评测 | Lasso 正则化路径、4 个 KernelBench 任务、3 个数学优化任务、Terminal-Bench 2.1 |
| 核心主张 | 把累积的发现历史当作回放模拟器，在元层闭环地改进探索策略 |

如果只记三句话：

- **RSI 的瓶颈正在从「提出候选」转向「分配探索算力」。** 固定策略不会随搜索空间变大而调整；在线优化元策略又面临反馈延迟、单次评估昂贵、元策略空间巨大的问题。
- **一次完整探索留下的发现树，本身就是一台接地气的模拟器。** 候选策略在树里走不同的路径、换不同的顺序、改并行度、提前停止，评分只需要读已经记录的结果，不需要重跑 agent 和评估器。
- **Dream-RSI 只改探索策略的代码。** 基座 agent、评估器、执行接口全部冻结；它不让模型变聪明，而是让模型把同样的调用花在更值得的枝上。

关键数字先放在这里，后文逐个解释口径：

| 数字 | 论文出处 | 说明 |
|---|---|---|
| 9 / 4 | 摘要、§4 | 9 个任务、4 个领域 |
| 2.43× / 1.79× | 图 3 | VGG16 / LayerNorm 达到可比性能所需代数更少 |
| 2.09× / 1.44× | 图 3 | ConvDiv / ConvMax 在相近预算下分数更高 |
| 3,587.1 → 2,931.0 ms | 图 4 | Lasso 六个留出集平均运行时间（Gemini-3.1-Pro） |
| 550 → 317 | 图 4 | 同一设置的发现 agent 调用次数 |
| 0.7247 → 0.8090 | 图 5 | Terminal-Bench 2.1 全套分数 |
| 1.90 / 1.59 | 表 2 | ConvDiv：全历史 / 只用当前轮历史 |
| 162× / 27× | §4.3 | 相对 SimpleTES 51,200 次调用的倍数（不同基座） |
| M = 4 | 表 3 | 每次离线阶段评估的候选策略数，含当前策略 |

术语口径先对齐：

- **世界（world）** 在论文里就是回放模拟器（replay simulator），也就是一棵已经完成的发现树。它不是生成式的世界模型，不会凭空生成新节点。
- **做梦（dreaming）** 指在历史树里重放候选策略，不是让 LLM 自由联想，也不是让模型在潜空间里想象新候选。
- **元层 RSI** 指改进「探索策略」这一层，不是改进模型权重或 harness。对象层的候选生成仍然由固定的基座 agent 完成。
- **agent call** 是本文的成本单位：一次生成加一次评估的请求。它不等于 wall-clock，也不等于美元。

## 01 | 问题的形状：探索策略的两难

论文把现有做法分成两类。

**第一类是固定探索策略。** AlphaEvolve、OpenEvolve、CodeEvolve、ShinkaEvolve、PACEvolve 这些系统，探索逻辑是人事先写好的：怎么分叉、怎么并行、什么时候停，整个发现过程都不变。它们的优点是稳定、可解释、不需要额外的元层反馈；缺点是学不到经验。搜索空间一大，固定策略可能反复把算力投到没有产出的方向，或者在该并行的时候串行、该停的时候继续。

**第二类是在线优化探索策略。** EvoX 这类工作把搜索策略本身当成优化对象，在线上根据发现结果调整。问题有两个。

第一，**元层反馈延迟且昂贵。** 评估一个候选，只要跑一次代码、拿一个分数；评估一个探索策略，要看它在很多轮「提出—评估」里如何改变发现轨迹。一个策略要跑完一段很长的 rollout，才能看出好坏。这让元层的试错成本远高于对象层。

第二，**元策略空间很大。** 分支怎么开、批次怎么组、什么时候停、失败分支要不要救，组合起来是一个巨大的离散空间。要找到好策略，得试很多个；每个又都要长 rollout，成本就更加不可接受。

![探索策略的两难](images/fig02-dilemma.png)

*图 2：左边是固定策略：便宜、稳定，但不会从历史里学习；右边是在线优化：能学，但每次评估都要长 rollout，反馈延迟且昂贵。Dream-RSI 想在这两者之间插入一个廉价的离线评估层。*

这两难可以压成一句话：**对象层的评估是「跑一次」，元层的评估是「跑很多次」，而元层偏偏最需要反复试错。** 如果不能把元层评估变便宜，RSI 在探索这一层就闭不上环。

Dream-RSI 的切入点是：我们其实已经有一份廉价的评估材料，只是过去没有把它当成模拟器来用。

## 02 | 核心洞察：历史不是上下文，是一台模拟器

想象一个人第一次走进陌生城市。他绕了路、撞了死胡同、又折返，但在这个过程中画出了一张地图。下一次再走，他不需要把每条路重新走一遍：看地图就能比较路线、跳过已知的死路、回到之前的路口换一个方向。

Dream-RSI 对发现历史的看法，和这张地图很像。

一次完整的发现过程，会留下一棵结构化的树：每个节点是一次尝试，带着它的父节点、工作区快照、完整的生成历史和评估分数。过去的系统通常把这棵树当成三种东西之一：

- **上下文**：把历史摘要塞进 prompt，让 agent 下次参考；
- **记忆**：把成功经验存进向量库或技能库，需要时检索；
- **训练数据**：拿历史轨迹去微调模型或策略。

Dream-RSI 提出第四种用法：**把这棵树当成一台回放模拟器。** 一个不同的探索策略，本质上是在同一棵记录树上走一条不同的路径：选不同的分支、用不同的顺序、组不同的并行批次、在不同的深度停止。因为每个节点的结果都已经存在，给这条路径打分只需要读取已记录的结果，不需要重跑 coding agent，也不需要重跑评估器。

![发现历史作为回放模拟器](images/fig03-replay-world.png)

*图 3：左边是一次线上探索留下的发现树；右边是候选策略在树里的不同走法。策略 A 先深挖一条分支，策略 B 先广开多个根，策略 C 提前停止。三者的评分都只读已记录的节点结果。*

这和 model-based RL、World Models、Dreamer 家族的关系很明显：先有一个对环境的世界模型，再在模型里「想象」轨迹来改进策略。区别在于，Dreamer 的世界模型是从经验里学出来的，可以生成没见过的 latent 轨迹；Dream-RSI 的「世界」是记录本身，它不能生成新节点，只能重放已经发生的节点。

这个区别既是优点也是上限。

**优点是接地气。** 回放里的每个分数都是真实执行过的，不是模型猜的。策略不会因为世界模型的误差而被带偏。

**上限是覆盖范围。** 回放只能评估「已经记录过的搜索空间」。如果某个候选策略会打开一条历史上从未走过的分支，模拟器无法告诉它那条分支好不好。它只能在已知的树里学「怎么分配算力」，学不到「去哪里找全新的东西」。

论文自己也没有回避这一点：它把回放世界定义为「已经见到的发现空间的经验模型」（a grounded model of the part of the discovery space already seen）。这句话很关键，后文讨论证据边界时会反复用到。

## 03 | 系统总览：三层循环，只改一段策略代码

Dream-RSI 的系统可以拆成三层。

**第一层，线上探索（Online Exploration）。** 当前策略 π_t 驱动一个固定的发现 agent，在真实环境里展开一棵发现树。每个节点是一次尝试，由固定的评估器打分。探索结束后，整棵树 T_t 被记录下来，追加进历史 H_t。

**第二层，回放世界构建（Replay Simulator Construction）。** 记录下来的发现树被整理成可复用的模拟器池。历史越多，池子越大。后续的策略评估可以在这棵树上进行，也可以在所有历史树上进行。

**第三层，基于做梦的策略改进（Dreaming-based Policy Improvement）。** 同一个基座 agent 在离线阶段生成多个候选策略版本，每个版本都在模拟器池里重放，得到快速、廉价的反馈。评分最高的版本被部署到下一轮线上探索。

![三层循环](images/fig04-three-layers.png)

*图 4：线上探索、回放世界构建、做梦改进三层循环。只有探索策略的代码在变；模型、评估器、执行接口保持固定。*

这里有一个容易被误读的点：论文说「同一个基座 agent 做梦」，并不是让基座 agent 在 latent space 里生成新候选，而是让它**改写探索策略的代码**，再用回放来评估这段代码。真正被改进的对象是策略程序，不是模型的内部状态。

所以 Dream-RSI 的「自改进」是有限定的：

- 它改进的是**元层**：探索策略如何分配调用、如何并行、何时停止；
- 它不改进**对象层**：候选解由固定的发现 agent 生成，评估器也固定；
- 它不改进**模型权重**：没有梯度更新，没有 RL 训练；
- 它不直接改 **harness**：在一般设置里，执行接口、工具、环境都不变；在 harness 优化任务里，harness 是被发现的对象，由固定的发现 agent 改写，Dream-RSI 只改探索策略。

这也解释了为什么论文把它称为「元层 RSI 闭环」：闭环发生在探索策略这一层，而不是整个 agent 的所有组件。

## 04 | 形式化：一棵树、一个批量动作、两种状态转移

论文的形式化很干净，值得完整过一遍，因为后面所有实验都建立在这套接口上。

**发现树。** 树根 r 是初始工作区状态。每个非根节点 v 有且只有一个主父节点；v 的尝试从父节点保存的工作区继续，并继承父节点累积的观察作为上下文。节点 v 保存自己的完整生成历史、文件系统快照和评估分数 s_v。分数由固定协议产生，越大越好；根分数 s_r = 0。

**可选节点。** 在当前树 T 上，可选的节点集合是

A(T) = {r} ∪ {v ∈ T : v 是叶子}

也就是根加上所有叶子。根始终可选，用来开新分支；每个叶子可选，用来继续深挖当前分支。

**批量动作。** 系统有 W ≥ 1 个并行 worker，每个 worker 一次跑一个「生成—评估」请求。策略的动作是一个批次 C ⊆ A(T)，且 |C| ≤ W。批次同时决定两件事：往哪里继续探索，以及同时跑多少个尝试。

**线上转移是随机的。** 在第 k 轮，策略选出 C，把每个节点分配给一个 worker；worker 恢复该节点的工作区，生成一个候选并评估，给选中的父节点挂一个子节点。因为 agent 从同一个工作区可能生成不同结果，T_k → T_{k+1} 是随机转移。线上最多跑 K1 轮，或者批次为空时停止。

**离线转移是确定的。** 回放时，策略仍然从 T_i 的根开始，只观察已经揭示的子树。它选出批次 C 后，模拟器不会生成新候选，而是返回这些节点在 T_i 里已经记录的子节点：对非根节点，返回它唯一的记录子节点；对根，返回根的最早创建、尚未揭示的子节点，从而打开一条之前没看过的新分支。如果没有未观察的延续，返回空。离线最多跑 K2 轮，或者批次为空、达到轮数上限、整棵树都被揭示时停止。

两种阶段用同一个决策接口，唯一区别是状态转移：一个真的执行，一个重放。

![决策接口](images/fig05-interface.png)

*图 5：策略看到一棵树，可选动作是根和叶子；动作是一个不超过 W 的批次。线上执行会生成新节点，离线回放只揭示已记录的子节点。*

这套接口的关键约束是：**策略只能看已经揭示的前缀。** 它不能偷看未揭示的分数，不能用真实最优解，不能硬编码某个获胜节点的 id。这条约束在附录的 prompt 里写得很明确，也是回放评估有意义的前提——否则策略会学会「作弊」，而不是学会探索。

用一张表把符号固定下来：

| 符号 | 含义 |
|---|---|
| T | 当前发现树 |
| A(T) | 可选节点：根 + 所有叶子 |
| C | 一个批次，C ⊆ A(T)，大小不超过 W |
| W | 并行 worker 数 |
| K1 | 线上探索最多轮数 |
| K2 | 离线回放最多轮数 |
| H_t | 到第 t 轮为止累积的历史树集合 |
| ρ | 预算偏好，取值 {0, 0.25, 0.5, 0.75, 1} |
| M | 每次离线阶段评估的候选策略数，含当前策略 |

## 05 | 在线与离线：一条完整轨迹

把一次外层迭代 t 拆开，流程是这样的。

**第一步，线上 rollout。** 系统带着历史 H_{t-1}，用当前策略 π_t 驱动发现 agent。agent 可以看到历史，但历史与正在构建的树是分开的。它跑最多 K1 轮，得到一个最终的树 T_t，然后把 T_t 追加进历史：H_t = H_{t-1} ∪ {T_t}。

**第二步，离线构建候选。** 在 H_t 固定的情况下，系统构造 M 个策略版本 π_t^0, …, π_t^{M-1}，其中 π_t^0 = π_t 是当前策略。每个版本都要在每一棵历史树 T_i（i = 1, …, t）上评估，并且对每个预算偏好 ρ 各跑一次回放。于是每个 (m, i, ρ) 组合都会产生一条质量—成本曲线。

**第三步，回放打分。** 每条曲线给出「用了多少次调用、达到了多高的质量」。系统把被支配的点去掉，只保留非支配的 Pareto 点，然后计算归一化超体积，再减去并行惩罚，得到回放分数 V_i^m。对所有历史树取平均，得到策略版本 m 的总分 V^m。

**第四步，策略改写。** 一个策略开发 agent 读取当前版本的 replay 轨迹、分数，以及之前版本的反馈，识别哪些决策有效、哪些失败反复出现，然后把策略代码改写成下一个版本 π_t^{m+1}。新版本仍然在同样的 t 棵历史树上评估。

**第五步，选择与部署。** 下一轮线上策略是得分最高的候选：π_{t+1} = π_t^{m*}，其中 m* = argmax_m V^m。因为当前策略 π_t 本身也在候选集合里，所以 V^{m*} ≥ V^0。论文据此说：π_{t+1} 在 H_t 上的平均回放分数不会比 π_t 差。

![在线与离线](images/fig06-online-offline.png)

*图 6：一次外层迭代。线上 rollout 产生新树并追加进历史；离线阶段在全部历史树上评估 M 个策略版本；最好的版本进入下一轮线上。*

这里必须划一条清晰的线：**单调性保证的是「回放分数」，不是「线上任务分数」。** 选择规则保证新策略在旧历史上不更差，但下一轮线上 rollout 是随机的，真实任务表现完全可能下降。论文没有声称线上单调改进，实验里也没有给出逐轮的线上方差。这一点在后文「证据边界」里会展开。

## 06 | 回放目标：质量—成本 Pareto 前沿，加上并行惩罚

回放要回答一个问题：这个策略在「用多少调用」和「达到多高质量」之间的取舍，到底好不好？

论文把它写成一个带并行惩罚的归一化超体积。

先看单棵历史树 T_i。定义：

- B_i = |T_i| − 1，树里被评估过的非根节点总数；
- S_i = max_{v ∈ T_i，v ≠ r} s_v，这棵树里记录到的最好分数。

对每个预算偏好 ρ，回放会得到一个调用次数 n_{i,ρ} 和一个揭示到的最好分数 s_{i,ρ}。把质量归一化：

a_{i,ρ} = clip(s_{i,ρ} / S_i, 0, 1)

于是每个 ρ 给出一个质量—成本点 (n_{i,ρ}, a_{i,ρ})。把所有 ρ 的点画出来，去掉被支配的点，得到一条 Pareto 前沿；带上划线的量（n̄、ā）表示前沿上的非支配点。前沿下方的归一化面积，就是「超体积」项：它奖励「用更少的调用达到更高的质量」。

第二项是并行惩罚：对每个 ρ，算「完成的顺序轮数 / 调用次数」，再对所有 ρ 取平均。一个完全串行的策略，这个比值接近 1；一个每次都把 W 个 worker 填满的策略，比值接近 1/W。所以这一项奖励并行，惩罚「一次只跑一个」的串行行为。

完整的回放分数是：

V_i^m = (1 / B_i) × Σ_j (ā_{i,j} − ā_{i,j−1}) × (B_i − n̄_{i,j}) − λ × (1/|R|) × Σ_ρ (k_{i,ρ} / n_{i,ρ})

用大白话读：

- 第一项：质量—成本前沿下的面积，按树的大小归一化；
- 第二项：并行惩罚，λ 控制强度；
- 两项相减，得到这个策略在这棵历史树上的分数。

![回放目标](images/fig07-objective.png)

*图 7：左：不同预算偏好 ρ 给出的质量—成本点，非支配点连成 Pareto 前沿，前沿下方面积就是超体积项。右：并行惩罚。串行策略的「轮数/调用」接近 1，满批策略接近 1/W。*

这个目标函数有三个值得注意的设计。

**第一，质量是相对历史最好分数归一化的。** 策略不能因为「发现了比历史更好的解」而得到额外奖励，因为回放里根本没有这样的解。它只能学「用更少的调用，达到历史已经达到的质量」。这再次说明：它学的是分配效率，不是发现能力。

**第二，预算偏好 ρ 是一个扫描维度，不是策略自己选的。** 评估时对 ρ 做网格扫描，看策略在不同预算下是否暴露出真实的质量—成本权衡。策略代码里有一个 beta 旋钮，但 beta 在一次回放内固定，只在跨轮次时根据线上证据调整。这个设计把「策略行为」和「评估预算」解耦了。

**第三，并行惩罚是必要的。** 如果只奖励「少调用、高质量」，策略可能学会「一次只跑一个最有希望的节点」，因为这样每次调用都花在刀刃上。但从 wall-clock 角度看，这会让长尾任务变得极慢。并行惩罚把「同时利用多个 worker」写进了目标，避免策略退化成串行。

## 07 | 策略如何被改写：代码即策略

Dream-RSI 里被改进的对象，是一段可执行的 Python 代码。论文附录给出了接口：

```python
class OptimalPolicy(LLMDesignedMethod):
    def solve(self, question, budget=None):
        question.reset()
        res, closed = SimResult(), set()
        while not _budget_done(question, budget):
            prefix = question.observed()
            update_closed(closed, prefix, question)
            batch = select_batch(prefix, question, closed)
            if not batch:
                break
            question.probe_batch(batch, on_reveal=...)
        return finalize_result(question, res)
```

策略开发 agent 要改的，就是 `select_batch` 以及它依赖的辅助函数。它可以读 `question.observed()`（已揭示的前缀）、`question.legal_actions()`（合法动作）、`question.meta(cell_id)`（分支、尝试、父节点等结构信息），但不能读未揭示的分数、真实最优解、硬编码的获胜节点 id，也不能用绝对分数阈值。

这个设计有几个好处。

**可检查。** 策略是一段代码，可以 diff、可以 review、可以单元测试。相比「让模型在脑子里形成一个策略」，代码策略的改动是显式的。

**可复现。** 给定历史树和策略代码，回放是确定的。同一组候选可以在完全相同的历史上比较，减少了评估噪声。

**可部署。** 改进后的策略直接替换线上策略文件，不需要重新训练模型，也不需要改执行环境。

**可组合。** 策略可以调用辅助信号，比如「这个分支是否有希望」「这个失败是否可修复」「这个尝试是否比父节点好」。论文附录的 prompt 里列出了这些 helper，说明策略开发 agent 的工作方式更接近「写一个启发式调度器」，而不是「调一个黑箱」。

![代码即策略](images/fig08-policy-code.png)

*图 8：策略是一段 prefix-only 的代码；策略开发 agent 读取回放轨迹和分数，改写代码；新版本在同样的历史树上重放；最好的版本被部署。*

论文的 prompt 里还有几个细节值得注意。

- **先读完整历史，再做决定。** 线上探索的 prompt 要求 agent 在提出新方案前，读完所有历史 proposal 和对应的 score/error，不能只看最近几轮或当前分支。
- **区分「核心 idea 错」和「实现有 bug」。** 前者不要重复，后者值得在定位到具体 bug 后重试一次。
- **不要收敛到局部最优。** 如果大多数尝试都是某个机制的微小变体、收益在变平，就要刻意换一个结构不同的机制，或者尝试没组合过的部件。
- **批量要动态组合。** 回放策略的 prompt 要求每个批次包含「利用、探索、至多一个修复」三类角色，根据前缀证据调整配额，而不是固定「先广后深」的波次。

策略代码里还有一个 beta 旋钮。beta 在一次回放内固定，离线评估时对 beta 网格做扫描，跨轮次时再根据最近 2–3 轮线上证据调整：高 beta 更宽、更有耐心、剪枝更弱；低 beta 更少试探、更早停止、剪枝更强。这个设计把「一次回放内的行为」和「跨轮次的预算偏好」分开了。

这些 prompt 细节说明：Dream-RSI 的「策略」不是几个超参数，而是一段带有探索哲学的调度程序。它把人类做实验时的很多直觉写成了可执行的规则，然后让回放来检验这些规则。

## 08 | 实验设置：9 个任务、4 个领域、一个受控基线

论文的实验覆盖四个领域。

| 领域 | 任务 | 模型 | T / W / B |
|---|---|---|---|---|
| 算法工程 | Lasso | Gemini-3.1-Pro | 5 / 10 / 110 |
| 算法工程 | Lasso | Gemini-3.7-Flash | 5 / 32 / 640 |
| GPU kernel | VGG16 | Gemini-3.1-Pro | 9 / 10 / 110 |
| GPU kernel | LayerNorm | Gemini-3.1-Pro | 9 / 10 / 110 |
| GPU kernel | ConvDiv | Gemini-3.1-Pro | 9 / 10 / 110 |
| GPU kernel | ConvMax | Gemini-3.1-Pro | 9 / 10 / 110 |
| 数学优化 | Sum–Difference | Gemini-3.1-Pro | 10 / 10 / 110 |
| 数学优化 | Autocorrelation | Gemini-3.1-Pro | 10 / 10 / 110 |
| 数学优化 | Circle Packing | Gemini-3.1-Pro | 10 / 10 / 110 |
| Harness | Terminal-Bench 2.1 | Claude Opus 4.8 | 9 / 4 / 16 |

T 是线上发现轮数，W 是最大并行 worker 数，B 是每轮最大发现 agent 调用数。Lasso 的 110 是 10 个分支 × 11 次尝试，640 是 32 × 20；harness 的 16 是 4 × 4。M 固定为 4，含当前策略。

论文口径是「9 个任务、4 个领域」；表 3 有 10 行，因为 Lasso 用了两个基座，其余任务各一个基座。所以更精确的说法是：9 个任务、10 组任务—基座配置。

主实验用 Gemini-3.1-Pro；Lasso 额外用 Gemini-3.7-Flash 检验跨基座适用性；harness 用 Claude Opus 4.8 + Claude Code，发现 agent、策略开发 agent 和评估器都是同一个模型。

**最重要的基线是 Recursive Fixed Exploration。** 它和 Dream-RSI 共享完全相同的发现 agent、评估器、初始化、每轮预算和手工设计的起始策略。第一轮两者行为相同；从第二轮开始，固定基线保持策略不变，Dream-RSI 用回放来更新策略。这个对照隔离出来的，正是「策略更新」本身的效果，而不是「多轮递归」的效果。

成本用累积发现 agent 调用数衡量。这个口径很干净，但也有边界：它不包含策略开发 agent 的调用，也不包含回放的 CPU 时间，更不等于美元成本。

![任务地图](images/fig09-tasks.png)

*图 9：四个领域、九个任务。左边是受控对照 Recursive Fixed Exploration，右边是 Dream-RSI；两者共享起点，只在「是否更新探索策略」上分叉。*

## 09 | 结果一：GPU kernel，效率与效果同时改善

KernelBench 的四个任务——VGG16、LayerNorm、ConvDiv、ConvMax——要求发现高性能 kernel，同时保持数值正确。分数是逆运行时间（1/ms），越高越好；不正确的结果直接零分。

结果分两类。

**第一类，达到可比性能，但用的代数更少。** VGG16 用 2.43× 更少的代数达到可比性能；LayerNorm 用 1.79× 更少。注意这里的重点是效率，不是最终分数更高。

**第二类，在相近预算下分数更高。** ConvDiv 高 2.09×，ConvMax 高 1.44×。这里的重点是效果，不是调用更少。

论文还和 PACEvolve 做了比较，并给 PACEvolve 每个任务最多 48 小时的 wall-clock 预算。Dream-RSI 在 kernel 性能上超过了 PACEvolve。

![KernelBench 结果](images/fig10-kernel.png)

*图 10：四个 KernelBench 任务的发现曲线。VGG16 / LayerNorm 是「同样性能、更少代数」；ConvDiv / ConvMax 是「相近预算、更高分数」。*

论文没有停在分数上，还给了一个具体的发现：ConvDiv 的 kernel 不是孤立地优化卷积，而是围绕下游的池化和归约重新组织算子链。

- 相邻卷积输出立刻做 max pooling；
- width pooling 和后续归约直接在寄存器里的值上做；
- 避免把卷积输出和池化特征图 materialize 到全局内存；
- 缩放、平均、偏置累加这些线性操作推迟到最后的轻量归约。

这是一个典型的「算子融合 + 访存优化」思路。关键点是：**这个思路不是探索策略直接想出来的，而是策略把调用分配到了正确的分支，让发现 agent 有机会找到它。** Dream-RSI 的贡献是「让搜索更容易走到这里」，不是「直接给出了这个 kernel」。

这也是理解全文最重要的区分：元层的改进，最终要通过对象层的发现来体现。策略本身不产生候选，它只决定候选在哪里被产生、被评估多少次。

## 10 | 结果二：数学优化，一胜一平一负

三个数学任务：Sum–Difference（离散组合优化，越高越好）、Autocorrelation（函数不等式，越低越好）、Circle Packing（几何优化，越高越好）。

论文表 1 的结果：

| 方法 | Sum Diff ↑ | Auto Corr ↓ | Circle Packing ↑ |
|---|---|---|---|
| AlphaEvolve | – | 1.455700 | 2.635862 |
| AlphaEvolveV2 | 1.121936 | – | 2.635983 |
| OpenEvolve | – | 1.460000 | – |
| CodeEvolve | – | – | 2.635980 |
| ShinkaEvolve | – | 1.457800 | 2.635982 |
| TTS-Discovery | – | – | 2.635983 |
| ThetaEvolve | – | 1.493000 | 2.635983 |
| EvoX | – | 1.458900 | 2.635900 |
| SimpleTES | 1.143975 | **1.453675** | 2.635983 |
| Recursive Fixed | 1.144047 | 1.456001 | 2.635983 |
| Dream-RSI | **1.145427** | 1.456375 | 2.635983 |

模型列省略：AlphaEvolve / AlphaEvolveV2 用 Gemini-2.0 Pro + Flash，SimpleTES 用 GPT-OSS-120B，Dream-RSI 与固定基线用 Gemini-3.1-Pro；其余见论文表 1。

逐个看：

**Sum–Difference：Dream-RSI 赢。** 1.145427，高于 SimpleTES 的 1.143975 和固定基线的 1.144047。但优势很小，比固定基线只高 0.00138 左右。

**Circle Packing：平。** 2.635983，和 SimpleTES、TTS-Discovery、ThetaEvolve、固定基线并列最强。这个任务可能已经接近已知最优，大家都能到同一水平。

**Autocorrelation：负。** Dream-RSI 是 1.456375，SimpleTES 是 1.453675，固定基线是 1.456001。这个指标越低越好，所以 Dream-RSI 不如 SimpleTES，也不如固定基线。

论文摘要的措辞是「在三个任务中的两个上，匹配或超过所比较基线的最好结果」——这正好对应「Sum Diff 超过、Circle 匹配、Autocorrelation 没超过」。这个表述是准确的，但容易被读成「数学优化全面领先」。实际证据是「一胜一平一负」，而且胜的幅度很小。

![数学优化结果](images/fig11-math.png)

*图 11：三个数学任务的结果。Sum–Difference 小幅领先；Circle Packing 并列；Autocorrelation 低于 SimpleTES 和固定基线。*

这组结果说明什么？

数学优化任务的分数往往非常接近已知最优，搜索空间的结构也和 kernel 不同：候选的评估很快，分支的深度收益不明显，策略能腾挪的空间有限。Dream-RSI 在这里没有明显优势，是合理的。它更适合「分支多、每次评估贵、停早停晚差别大」的搜索，而不是「分数已经饱和、大家都能到顶」的搜索。

## 11 | 结果三：算法工程，Lasso 的平均数陷阱

Lasso 正则化路径是高维统计里的基础计算原语，广泛用于模型选择和交叉验证。任务要求发现完整路径的高效实现，同时保持数值正确。

实验用 17 个合成实例做发现，再在 6 个留出数据集上评估泛化：Gisette、RCV1、DNA、Leukemia、Colon、Duke Breast。指标是运行时间（ms），越低越好。正确性检查很严格：候选求解器必须在每个 λ_k 上满足 F_k(w) ≤ F_k(w_sklearn) + 10^-6，否则搜索分数直接为零；通过检查后，分数是各计时实例运行时间的几何平均的倒数。

主结果：

| 方法 | 模型 | 计算量 | 六个留出集平均 (ms) |
|---|---|---|---|
| sklearn | – | – | 44,180.3 |
| glmnet | – | – | 13,767.5 |
| SimpleTES | gpt-oss-120b | 51,200 | 3,804.8 |
| Recursive Fixed Exploration | Gemini-3.1-Pro | 550 | 3,587.1 |
| Recursive Fixed Exploration | Gemini-3.7-Flash | 3,200 | 2,516.7 |
| Dream-RSI | Gemini-3.1-Pro | 317 | 2,931.0 |
| Dream-RSI | Gemini-3.7-Flash | 1,879 | 2,350.6 |

两个基座都显示：Dream-RSI 用更少的调用，得到更低的平均运行时间。

- Gemini-3.1-Pro：3,587.1 → 2,931.0 ms，调用 550 → 317；
- Gemini-3.7-Flash：2,516.7 → 2,350.6 ms，调用 3,200 → 1,879。

相对 SimpleTES 报告的 51,200 次调用，Pro 和 Flash 分别少约 162× 和 27×，平均运行时间也更低。但论文明确提醒：**这些比较使用了不同的模型基座**，不是 compute-matched 的对照。

更重要的是一个容易被平均数掩盖的细节。论文自己写了：对 Gemini-3.1-Pro，平均改进主要由 RCV1 驱动；在另外五个数据集上，Dream-RSI 实际上更慢。Flash 则在六个数据集中的五个上变快。

![Lasso 结果](images/fig12-lasso.png)

*图 12：左：六个留出集的平均运行时间；右：逐数据集看，Pro 的平均改进主要来自 RCV1，另外五个数据集反而更慢。平均数是一个真实但脆弱的结论。*

这个细节很重要，因为它揭示了策略在学什么。回放目标是「用更少调用达到更高质量」，而质量是在历史树里归一化的。策略完全可能学会：把调用集中到那些「多花一点算力就能大幅提升」的分支，放弃那些「再花也算力收益很小」的分支。在 Lasso 这个任务上，RCV1 就是前者，其他数据集是后者。平均运行时间因此下降，但代价是某些数据集变慢。

这不是 bug，而是目标函数的自然结果。它提醒我们：**「平均更好」和「每个实例都更好」是两件事。** 如果你的业务场景要求最坏情况不退化，单看平均数是不够的。

论文还给了一个具体的发现：Dream-RSI 找到的 Lasso 求解器，不像 SimpleTES 那样按问题维度在 LARS 和坐标下降之间切换，而是让 active-set 优化本身自适应。它把 strong-rule screening 和 Cauchy–Schwarz KKT pruning 结合起来，只在必要时计算精确梯度，并在 pruning 失效时回退到完整 refresh。

这个发现同样是对象层的：策略没有直接写出这个算法，它只是把调用分配到了能让发现 agent 迭代出这个算法的分支。

## 12 | 结果四：harness 优化，+8.4 分，但少了受控对照

Harness 优化的目标是改进「模型周围的程序」：信息怎么存、怎么取、怎么在 agent 执行时呈现。论文沿用 Meta-Harness 的设置，从 Terminus-Kira 作为种子 harness 开始，在 Terminal-Bench 2.1 的 89 个任务上评估，每个任务独立跑两次。

结果：

| 方法 | TB2.1 分数 |
|---|---|
| 种子 Terminus-Kira | 0.7247 |
| Claude Code | 0.75 |
| Meta-Harness | 0.79 |
| Dream-RSI | 0.8090 |

从 0.7247 到 0.8090，提升 0.0843，约 8.4 个百分点。它也超过了 Claude Code 的 0.75 和 Meta-Harness 的 0.79。

![Harness 结果](images/fig13-harness.png)

*图 13：左：发现过程中 best-so-far 分数从 0.7247 升到 0.8090；右：与 Claude Code、Terminus-Kira、Meta-Harness 的全套对比。*

这个结果是全文最直观的端到端证据：一个固定的 Claude Opus 4.8，在 harness 被递归改进后，整套 Terminal-Bench 分数提高了 8 分多。

但论文也明确说明：**harness 优化没有做固定策略对照。** 原因是成本——额外跑一次完整搜索估计超过 10 万美元。这意味着我们无法从这个结果里分离出「策略更新」的贡献和「多轮递归搜索」本身的贡献。我们只知道「Dream-RSI 这套流程」比种子好，不能严格说「是回放改进策略带来的」。

另外，和 Meta-Harness 的比较也不是搜索预算对齐的。Meta-Harness 用 Opus 4.8 复现，Dream-RSI 也用 Opus 4.8，但两者的搜索协议、调用预算、候选评估方式不同。0.8090 对 0.79 是一个有意义的信号，但不是严格的受控结论。

## 13 | 消融与分析：历史越多越好，但「指导」不如「重放」

论文做了三组分析，都在 ConvDiv 上。

**第一组，历史积累的作用。** 表 2 比较「用全部历史」和「只用当前轮历史」：

| 方法 | 性能 ↑ | 计算量 ↓ |
|---|---|---|
| Dream-RSI（全部历史） | 1.90 | 786 |
| 只用当前轮历史 | 1.59 | 430 |

全部历史更好（1.90 对 1.59），但用的调用也更多（786 对 430）。论文的解释是：积累多个回放世界，有助于学出更通用的探索策略，避免过度拟合单一世界而变得过于保守。

这个解释合理，但也留下一个问题：性能提升有多少来自「更多历史」，有多少来自「更多调用」？论文没有做 compute-matched 的对照。所以更稳妥的读法是：**多世界回放是一个有希望的方向，但它和「多花算力」的贡献还没有完全分开。**

**第二组，语义指导 vs 回放。** 一个自然的替代方案是：把历史轨迹抽象成高层方向性洞察，直接注入 prompt，作为下一轮的语义指导。论文把这个方案同时加到固定基线和 Dream-RSI 上，结果在 ConvDiv 上，两边的最终性能都下降了。

![消融](images/fig14-ablation.png)

*图 14：左：全历史 vs 只用当前轮历史；右：加入语义指导后，固定基线和 Dream-RSI 的最终性能都下降。*

这个结果有点反直觉：更多的信息反而更差。论文的解释是，显式的方向性指导可能约束探索。我的理解是：高层洞察往往是「事后归纳」，它把已经成功的路径总结成规则，但这些规则会缩小策略的搜索范围；而回放保留了完整的树结构，让策略可以在「跟随洞察」和「重新探索」之间做权衡。**指导是压缩过的历史，回放是未压缩的历史。** 在探索任务里，未压缩的历史保留了更多可选性。

**第三组，探索行为的演化。** 图 7 展示了 ConvDiv 上 9 轮递归执行的行为：

| 轮次 | 轮内最好分数 | 评估尝试数 |
|---|---|---|
| E0 | 0.427 | 110 |
| E1 | 0.625 | 110 |
| E2 | 0.855 | 87 |
| E3 | 1.403 | 80 |
| E4 | 1.488 | 50 |
| E5 | 1.499 | 92 |
| E6 | 1.770 | 80 |
| E7 | 1.880 | 91 |
| E8 | 1.898 | 86 |

策略表现出一种自适应模式：当性能在快速提升时，它先节省发现算力，把评估尝试数从 110 降到 50；当进步停滞时，它又把探索力度加回来，尝试数回到 90 左右，并伴随新一轮性能提升。

![探索行为演化](images/fig15-behavior.png)

*图 15：ConvDiv 上九轮递归执行的轮内最好分数与评估尝试数。策略先收敛算力，遇到平台期再重新扩张。*

这正是「学出来的调度」和「人写死的调度」的区别。固定策略不会知道什么时候该省、什么时候该花；Dream-RSI 通过回放在历史树里比较不同预算偏好下的收益，学到了一种「先省后扩」的节奏。

不过要提醒：这三组分析都只在 ConvDiv 一个任务上做，没有多 seed、没有误差棒。它们支持「机制在起作用」的定性判断，但不足以支撑精细的定量外推。

## 14 | 与相关工作的关系：历史作为模拟器，不是上下文

Dream-RSI 站在三条研究线的交汇处。

**第一条，AI 驱动的科学与算法发现。** AlphaEvolve、OpenEvolve、CodeEvolve、ShinkaEvolve、PACEvolve、DeltaEvolve、MLEvolve 都是「生成—评估—改进」的进化式系统。近期的 SkyDiscover 做自适应发现基础设施，SwarmResearch 动态编排多个搜索分支，EvoX 明确把搜索策略本身当成优化对象。这条线的共同趋势是：探索本身正在变成一个元层优化问题。Dream-RSI 的贡献是给这个元层优化提供了一个廉价的评估器。

**第二条，自进化 agent。** 有的改权重（R-Zero、G-Zero、MM-Zero 一类），有的改 harness（Meta-Harness），有的改上下文（ACE）、技能（SkillOS）、测试时学习、评分标准（rubrics）、环境（EnvHarness）。大多数工作在对象层改进「任务执行或推理用到的组件」；近期开始有工作优化元层机制，比如搜索策略和自改进流程。Dream-RSI 属于后者，但它的元层对象很窄：只改探索策略。

**第三条，记忆、历史与经验复用。** DeltaEvolve 用语义 delta 组织进化历史；SwarmResearch 和 MLEvolve 用跨分支或回溯信息指导搜索；其他工作把经验存成上下文、harness 状态、库或技能。Dream-RSI 的区别是：它不把历史当成「下一次决策的上下文」，而是当成「许多替代控制器可以廉价评估的回放模拟器」。这把历史从「只读的记忆」变成了「可执行的评估环境」。

![相关工作版图](images/fig16-landscape.png)

*图 16：三条线的交汇。横轴是改进对象（对象层 → 元层），纵轴是历史用法（上下文/记忆 → 可执行模拟器）。Dream-RSI 在右上角：元层探索策略 + 可执行回放。*

和世界模型的关系也值得单独说。Dreamer 家族从经验里学一个紧凑的 dynamics model，然后在 latent space 里想象轨迹来改策略。Dream-RSI 的「世界」不是学出来的，而是记录本身。这带来两个差异：

- **没有模型误差，但有覆盖偏差。** 回放里的分数是真的，但只覆盖已经走过的分支。
- **不能生成新轨迹，只能重排旧轨迹。** 它学的是「怎么在已知空间里分配算力」，不是「怎么预测未知动作的后果」。

所以更准确的类比不是「Dreamer for discovery」，而是「replay buffer as a simulator」。它更像 model-based RL 里的 replay-based planning，而不是 learned world model。

## 15 | 证据边界：哪些是论文支持的，哪些还没有

这是全文最需要冷静的一节。把论文的结论分成三档。

**第一档，已由论文支持。**

- 在 8 个科学发现任务、9 组任务—基座配置（Lasso × 2 基座、4 个 kernel、3 个数学）上，Dream-RSI 在回放分数上不低于固定基线；这是选择规则保证的，不是实验偶然。
- 在 kernel 和 harness 上，线上结果明显改善：kernel 有 2.43× / 1.79× 的代数节省和 2.09× / 1.44× 的分数提升；harness 从 0.7247 到 0.8090。
- 在 ConvDiv 上，全历史回放优于只用当前轮历史（1.90 对 1.59）。
- 在 ConvDiv 上，回放优于把历史抽象成语义指导。
- 策略确实学到了自适应的探索节奏：先省算力，平台期再扩张。

**第二档，部分支持。**

- **「提升发现效率」是有条件的。** kernel 和 Lasso 平均、harness 支持；数学任务是「一胜一平一负」；Lasso 的 Pro 结果在 5/6 个数据集上反而更慢。不能概括成「所有任务都更高效」。
- **跨领域 generality 有限。** 9 个任务听起来不少，但主实验集中在一个模型家族（Gemini-3.1-Pro），harness 用 Claude，没有做跨模型的系统性消融。
- **「第一个元层 RSI 闭环」是一个新颖性主张，不是实验结论。** 论文的「to our knowledge」是诚实的，但它不能被实验验证。
- **「scalable」还没有 scaling 曲线。** 预算只有每轮 110 次调用、5–10 轮；没有展示 W、B、T 增大时性能如何变化。

**第三档，尚未建立。**

- **线上单调性。** 选择规则保证的是「在旧历史上的平均回放分数不更差」，不是「下一轮线上任务分数不更差」。线上 rollout 是随机的，真实表现可能下降；论文没有给逐轮线上方差。
- **超出已实现搜索空间的泛化。** 回放只能评估已经记录的分支。策略学不到「打开一条历史上从未走过的全新分支」的后果。它能在已知树里优化分配，但不能发现新的搜索方向。
- **wall-clock 和美元节省。** 成本单位是 agent call，不含策略开发 agent 的调用、回放的 CPU 时间、快照存储。所以「162× fewer calls」不等于「162× 更便宜」。
- **方差与多 seed。** 没有误差棒；harness 每个任务跑两次，但没有报告方差。单次运行的结论需要谨慎。
- **harness 的受控对照。** 论文明确省略了固定策略基线，因为成本超过 10 万美元。所以「+8.4 分」不能严格归因于「策略更新」。
- **与 SimpleTES 的直接比较。** 用了不同的模型基座，162× / 27× 不是 compute-matched 的结论。
- **对象层能力提升。** 基座 agent 和评估器固定，Dream-RSI 不让模型本身变强；它让搜索变聪明。把它说成「模型自改进」会过度延伸。
- **长期复利。** 只跑了 5–10 轮外层迭代；没有证据表明这个循环能长期持续地指数改进。

![证据边界](images/fig17-boundary.png)

*图 17：三档证据。绿色是已支持，黄色是部分支持，红色是尚未建立。最关键的边界是：回放分数单调 ≠ 线上分数单调；已实现搜索空间 ≠ 全部搜索空间。*

还有几个口径提醒，读论文时容易踩：

- **「2.43× fewer generations」是效率，不是质量。** 它的意思是「达到可比性能所需的代数更少」，不是「最终性能高 2.43 倍」。
- **「2.09× higher score」是相近预算下的效果，不是同等调用数下的效果。** 两者不能混着说。
- **「162× fewer calls」跨了模型基座。** 它是一个有意义的量级信号，但不是严格的算力对齐比较。
- **「0.8090 vs 0.79」是 +1.9 个百分点，不是 +8 分。** +8.4 分是相对种子 0.7247 说的。
- **Autocorrelation 越低越好。** Dream-RSI 的 1.456375 比 SimpleTES 的 1.453675 差，不要因为数字大就以为更好。
- **Lasso 的平均数由 RCV1 驱动。** 逐数据集看，Pro 的结果是混合的。

## 16 | 工程启示：什么时候值得把历史变成世界

如果你想把 Dream-RSI 的思路搬进自己的项目，先问十个问题。

1. **环境是不是树状的、可快照的？** 每个节点能不能保存工作区、父节点和完整观察？如果不能，回放就无从谈起。
2. **评估是不是确定性的、可重放的？** 同一个工作区重跑，分数是否稳定？如果评估本身噪声很大，回放会放大噪声。
3. **成本是不是主要由 agent call 构成？** 如果瓶颈在 GPU 训练或人工标注，回放省下的调用可能不是主要成本。
4. **策略是不是真的有决策空间？** 分支、批次、停止、修复——如果探索流程是固定的流水线，策略没有多少可学的。
5. **有没有可靠的 verifier？** 回放依赖已记录的分数；如果分数本身不可信，策略会学到错误的东西。
6. **策略能不能写成 prefix-only 的代码？** 如果策略必须偷看未来信息才能工作，回放评估会失去意义。
7. **有没有多个世界？** 只用当前轮历史容易过拟合；积累多轮历史更稳，但成本更高。
8. **你期待的是「分配效率」还是「发现能力」？** Dream-RSI 擅长前者，不擅长后者。如果你需要模型想出全新的方向，它不是答案。
9. **你能不能承担策略开发 agent 的成本？** 主成本口径没有算这部分；实际落地时要把它算进去。
10. **你有没有固定策略基线？** 没有它，你无法判断提升来自「策略更新」还是「多轮搜索」。

一个最小的复现骨架，大概是这样：

```text
H = []
pi = seed_policy

for t in range(T):
    T_t = online_rollout(pi, agent, evaluator, H)
    H.append(T_t)

    candidates = [pi]
    for m in range(M - 1):
        feedback = replay(candidates[-1], H)
        candidates.append(rewrite_policy(candidates[-1], feedback))

    pi = max(candidates, key=lambda p: mean(replay_score(p, H)))
```

这段伪代码刻意省略了很多细节——预算扫描、并行惩罚、prefix-only 约束、候选选择——但主干就是「线上跑一轮、历史进池、离线改策略、选最好的部署」。

**什么时候不该用？**

- 环境不可重放：有隐藏状态、外部副作用、随机性无法固定；
- 快照太贵：每次尝试都要保存 GB 级工作区；
- 策略需要发明历史之外的新动作：回放无法评估；
- 探索不是瓶颈：任务的主要困难在单次生成质量，而不是调用分配；
- 你只需要一次性的答案：没有多轮复利，回放的价值有限。

## 17 | 结论：三本账

**能力账。** Dream-RSI 不让基座模型变聪明。它让同样的模型、同样的评估器、同样的执行接口，把发现调用花在更值得的分支上。kernel 和 harness 的结果说明这种「分配能力」可以转化为实实在在的分数；数学和 Lasso 的结果说明它并非万能。

**机制账。** 「历史即回放模拟器」是一个干净、接地气的想法。它把元层评估从「长 rollout」变成「读记录」，把探索策略从「人写的固定流程」变成「可执行、可 diff、可回放的代码」。回放目标把质量、成本、并行三者写进同一个分数，避免了「只追求质量」和「只追求省调用」两个极端。

**证据账。** 论文在 9 个任务上给出了有竞争力的结果，kernel 和 harness 最强，数学和 Lasso 混合；它诚实地标注了 harness 缺少固定对照、Lasso 跨基座比较、回放只覆盖已实现空间等边界。最准确的总结不是「Dream-RSI 实现了通用 RSI」，而是：**它给出了一个在树状、可重放、verifier-rich 的发现任务上，可以闭环改进探索策略的实用框架。**

如果只用一句话收尾：

> Dream-RSI 把「复盘」做成了一台可执行的模拟器。它不让模型变聪明，而是让模型把同样的算力，花在更值得的枝上。

---

## 参考文献

1. Zheng, T., Wu, X., Zhang, Z., et al. Dream-RSI: Recursive Self-Improvement through Evolving Worlds. arXiv:2609.14858v2, 2026.
2. Liu, S., Lin, Z., Zhang, Y., et al. The Path to Recursive Self-Improving Agents: Foundation, Framework, and Future Directions. Preprints, 2026.
3. Novikov, A., Vu, N., Eisenberger, M., et al. AlphaEvolve: A Coding Agent for Scientific and Algorithmic Discovery. arXiv:2506.13131, 2025.
4. Romera-Paredes, B., Barekatain, M., Novikov, A., et al. Mathematical Discoveries from Program Search with Large Language Models. Nature, 625:468–475, 2024.
5. Georgiev, B., Gómez-Serrano, J., Tao, T., Wagner, A. Z. Mathematical Exploration and Discovery at Scale. arXiv:2511.02864, 2025.
6. Ye, H., Lin, H., Tang, J., et al. Evaluation-Driven Scaling for Scientific Discovery. arXiv:2604.19341, 2026.
7. Liu, S., Agarwal, S., Maheswaran, M., et al. EvoX: Meta-Evolution for Automated Discovery. arXiv:2602.23413, 2026.
8. Yan, M., Peng, B., Coleman, B., et al. PACEvolve: Enabling Long-Horizon Progress-Aware Consistent Evolution. arXiv:2601.10657, 2026.
9. Jiang, J., Ding, T., Zhu, Z. DeltaEvolve: Accelerating Scientific Discovery through Momentum-Driven Evolution. arXiv:2602.02919, 2026.
10. Du, S., Yan, X., Shi, J., et al. MLEvolve: A Self-Evolving Framework for Automated Machine Learning Algorithm Discovery. arXiv:2606.06473, 2026.
11. Liu, S., Cemri, M., Agarwal, S., et al. SkyDiscover: A Flexible, Adaptive Framework for AI-Driven Scientific and Algorithmic Discovery. CAIS '26, 2026.
12. Virk, Y., Edds, Z., Xia, C. S., Zhang, L. SwarmResearch: Orchestrating Coding Agents for Open-Ended Discovery. arXiv:2607.02807, 2026.
13. Lee, Y., Nair, R., Zhang, Q., et al. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
14. Zhang, J., Hu, S., Lu, C., Lange, R., Clune, J. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. ICLR 2026.
15. Zhang, J., Zhao, B., Yang, W., et al. Hyperagents. arXiv:2603.19461, 2026.
16. Ha, D., Schmidhuber, J. World Models. arXiv:1803.10122, 2018.
17. Hafner, D., Lillicrap, T., Ba, J., Norouzi, M. Dream to Control: Learning Behaviors by Latent Imagination. arXiv:1912.01603, 2019.
18. Hafner, D., Pasukonis, J., Ba, J., Lillicrap, T. Mastering Diverse Domains through World Models. arXiv:2301.04104, 2023.
19. Sutton, R. S. Integrated Architectures for Learning, Planning, and Reacting Based on Approximating Dynamic Programming. Machine Learning Proceedings 1990.
20. Gupta, S., Davidson, J., Levine, S., Sukthankar, R., Malik, J. Cognitive Mapping and Planning for Visual Navigation. CVPR 2017.
21. Ouyang, A., Guo, S., Arora, S., et al. KernelBench: Can LLMs Write Efficient GPU Kernels? arXiv:2502.10517, 2025.
22. Merrill, M., Shaw, A., Carlini, N., et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. ICLR 2026.
23. Pedregosa, F., Varoquaux, G., Gramfort, A., et al. Scikit-learn: Machine Learning in Python. JMLR, 12:2825–2830, 2011.
24. Friedman, J. H., Hastie, T., Tibshirani, R. Regularization Paths for Generalized Linear Models via Coordinate Descent. Journal of Statistical Software, 33:1–22, 2010.
25. Sharma, A. OpenEvolve: An Open-Source Evolutionary Coding Agent. GitHub, 2025.
26. Assumpção, H., Ferreira, D., Campos, L., Murai, F. CodeEvolve: An Open-Source Evolutionary Coding Agent for Algorithmic Discovery and Optimization. arXiv:2510.14150, 2025.
27. Lange, R., Imajuku, Y., Cetin, E. ShinkaEvolve: Towards Open-Ended and Sample-Efficient Program Evolution. ICLR 2026.
