# R1-Zero 式训练，拆开看

> 精读《Understanding R1-Zero-Like Training: A Critical Perspective》（COLM 2025）
>
> 适合读者：正在复现 R1-Zero、调 GRPO / PPO、想知道“纯 RL 长出推理”这句话到底成立到什么程度的人

2025 年 1 月，DeepSeek-R1-Zero 给业界留下了一个极具吸引力的叙事：不需要 SFT，直接对基座模型做强化学习，模型就会自己长出长思维链、自我反思和“Aha moment”，回答长度随训练持续增长，基准分数也随之一路上升。

半年之后，开源社区出现了大量 R1-Zero 复现：SimpleRL-Zero、PRIME-Zero、OpenReasoner-Zero、TinyZero、Oat-Zero……它们大多基于 Qwen2.5，训练曲线也大多呈现出“长度与分数一起涨”的形状。于是“纯 RL 能激励推理”逐渐从一篇论文的观察，变成了一个默认前提。

这篇《Understanding R1-Zero-Like Training: A Critical Perspective》做的事情，是把这句话拆开。作者来自 Sea AI Lab、新加坡国立大学和新加坡管理大学，他们没有提出一个新的 RL 目标函数，而是沿着两条线做体检：

- **基座**：这些 base model 在 RL 之前，到底已经会什么？
- **算法**：GRPO 的目标函数里，有没有会改变模型行为的隐性权重？

体检的结论相当不客气：

1. 所有被测基座在 RL 之前就已经具备数学解题能力，甚至已经出现“Aha moment”，包括 DeepSeek-V3-Base；
2. 模板决定了基座是“答题”还是“续写”，而 Qwen2.5-Math 不用模板反而最强，说明它可能已经在预训练阶段见过拼接好的问答文本；
3. GRPO 的目标函数里有两个偏差项——按回答长度归一化和按组内标准差归一化——它们会系统性地把回答推长，尤其是错误回答；
4. 把这两项删掉，就得到 Dr. GRPO；它和 RLOO 在数学上只差一个缩放因子，但训练更省 token，准确率不降；
5. 用 Dr. GRPO + Qwen-Math 模板 + MATH 3–5 级题，7B 基座在 8×A100 上训练 27 小时，AIME 2024 达到 43.3%，五个基准平均 51.4%。

这篇精读按论文的结构走：先看基座体检，再看模板与题集的交互，然后拆 GRPO 的两个偏差、Dr. GRPO 的推导与实验，最后看极简配方、结果口径和这篇论文的方法论边界。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Understanding R1-Zero-Like Training: A Critical Perspective |
| 作者 | Zichen Liu、Changyu Chen、Wenjun Li、Penghui Qi、Tianyu Pang、Chao Du、Wee Sun Lee、Min Lin |
| 单位 | Sea AI Lab、新加坡国立大学、新加坡管理大学 |
| 发表 | COLM 2025；arXiv:2503.20783v2（2025 年 10 月版） |
| 研究对象 | 6 个基座模型、3 种模板、4 个题集、GRPO 与 Dr. GRPO |
| 核心贡献 | 基座能力审计、GRPO 偏差诊断、Dr. GRPO、极简 R1-Zero 配方 |
| 关键结果 | Qwen2.5-Math-7B + Dr. GRPO：AIME24 43.3%、五基准平均 51.4% |
| 训练成本 | 8×A100，约 27 小时（7B 配方） |
| 开源 | 代码（Oat）、模型（Oat-Zero-1.5B/3B/7B）、数据配方 |

论文的一句话结论是：

**R1-Zero 式的“纯 RL 激励推理”，并不是从零创造推理能力；它是在一个已经具备数学能力、甚至已经会自我反思的基座上，用模板把答题行为引导出来，再用 RL 强化已有行为。GRPO 的长度增长也不全是“长思维链的涌现”，其中有一部分是目标函数里的长度偏差和难度偏差造成的。把偏差删掉，训练会更省 token，准确率不会变差。**

五个必须记住的数字，以及它们各自的尺子：

- **43.3**：Oat-Zero-7B 在 AIME 2024 上的准确率，统一 3,000 token 生成预算；AIME 2024 只有 30 道题，单次评测方差很大；
- **51.4**：同一个模型在 AIME24 / AMC / MATH500 / Minerva / OlympiadBench 五个基准上的平均分；
- **27 小时**：7B 配方在 8×A100 上的墙钟时间，约一天；不是总算力，也不是所有实验的总成本；
- **约 60%**：Qwen2.5-Math 不用模板时，相对 4-shot prompting 的平均分提升；论文说约 60%，按 Table 1 算是 7B +60%、1.5B +68%；
- **2 个偏差**：GRPO 目标函数里的 `1/|o_i|` 长度归一化，和 `1/std(R)` 难度归一化；Dr. GRPO 把两者都删掉。

![把 R1-Zero 拆成三件事](images/fig01-overview.png)

*图 1：这篇论文的阅读地图。R1-Zero 式训练可以拆成基座、模板、RL 三个变量；论文分别回答了“基座已经会什么”“模板在做什么”“GRPO 的目标函数在偷偷优化什么”。*

## 01 | 为什么要“批判”R1-Zero

R1-Zero 的原始叙事有三层：

- **第一层，方法**：不做 SFT，直接对 base model 做 RL；
- **第二层，现象**：训练过程中回答长度持续增长，模型出现自我反思、验证、回溯等行为；
- **第三层，解释**：这些行为是 RL“激励”出来的，是推理能力的涌现。

这三层在传播中被压缩成一句话：“纯 RL 让模型学会了推理。”但这句压缩丢掉了一个关键前提：**R1-Zero 的起点是 DeepSeek-V3-Base，一个已经在 14.8T token 上预训练过的强基座。** 它不是从随机初始化开始，也不是从一个不会做题的模型开始。

论文要问的正是：如果把“纯 RL”这个变量单独拎出来，它到底贡献了多少？

作者把 R1-Zero 式训练形式化为一个 token 级马尔可夫决策过程：

- 状态 `s_t = [q, o_<t]`，是问题和已生成回答的拼接；
- 动作 `o_t`，是词表里的下一个 token；
- 策略 `π_θ(·|s_t)`，就是语言模型；
- 回报 `R(q, o)`，在数学任务里通常只看最终答案对错。

这里有一个容易被忽略的区分：**预训练语言模型优化的是 `p_θ(x)`，即句子补全；R1-Zero 需要的是 `π_θ(·|q)`，即给定问题后答题。** 这两者不是一回事。模板的作用，就是把前者转换成后者。论文的第一部分，就是围绕这个转换展开的。

## 02 | 基座体检：答题率、探索能力、自我反思

论文选了 6 个基座：

- Qwen2.5-Math-1.5B、Qwen2.5-Math-7B；
- Qwen2.5-7B；
- Llama-3.1-8B；
- DeepSeek-Math-7B；
- DeepSeek-V3-Base-685B。

对每个模型，作者从 MATH 训练集里抽 500 道题，分别用三种输入方式生成回答：

| 模板 | 内容 |
|---|---|
| R1 模板 | 一段对话式前缀：“A conversation between User and Assistant… The Assistant first thinks about the reasoning process in the mind and then provides the User with the answer. The reasoning process is enclosed within `<think> </think>` and answer is enclosed within `<answer> </answer>`.” 然后接 `User: {question}\nAssistant: <think>` |
| Qwen-Math 模板 | Qwen 的 im_start / im_end 聊天标记：system 要求“Please reason step by step, and put your final answer within `\boxed{}`”，再接 user 的问题和 assistant 起始符 |
| 无模板 | 只给 `{question}` |

然后用 GPT-4o-mini 判断回答是“在答题”还是“在续写句子”，统计答题率；用 pass@8 衡量探索能力——对每道题采样 8 个回答，看是否至少有一个正确；用关键词检测 + LLM 检测的交叉验证统计自我反思。pass@8 还做了温度扫描，从 0.1 到 1.0，观察不同温度下的探索能力。

结果可以概括成三句话。

**第一，模板对非 Qwen 模型是刚需。** Llama 和 DeepSeek 系列在不给模板时，回答更像句子补全；加上合适的模板后，答题率明显上升。模板把 `p_θ(x)` 变成了 `π_θ(·|q)`。

**第二，Qwen2.5 是反例：它不用模板反而最好。** 所有 Qwen2.5 基座在无模板时的答题率接近 100%，比加模板还高。这个现象直接引出了下一节。

**第三，所有被测基座都具备一定的探索能力。** pass@8 在合适的温度下都不为零，Qwen2.5 甚至超过 DeepSeek-V3-Base。第 11 节会看到，Llama-3.2-3B 在 RL 前平均只有 3.3，但也不是完全为零。这一点对 RL 很关键：如果一组 G 个回答里连一个正确的都没有，组内奖励全为 0，优势为 0，梯度信号就消失了。pass@8 不为零，才有 RL 的空间。

作者还特别指出：**DeepSeek-V3-Base 在无模板时的答题率最低，说明它是一个“更纯”的 base model。** 这为后面的 Aha moment 分析埋下伏笔：如果连最纯的基座都已经会自我反思，那么“自我反思是 RL 涌现出来的”这个说法就需要修正。

![基座体检的三个维度](images/fig02-base-checkup.png)

*图 2：论文对 6 个基座的体检框架。答题率衡量“它是在答题还是在续写”，pass@8 衡量“组内能不能采到正确轨迹”，自我反思衡量“Aha moment 是否真的只在 RL 之后出现”。三项都不需要训练，直接对基座采样即可测量。*

## 03 | 不用模板反而最强：Qwen2.5 的“SFT-like”嫌疑

Table 1 是全文最值得反复看的一张表。它比较了 Qwen2.5-Math 两个规模在四种输入方式下的五个基准平均分：

| 基座 + 输入方式 | AIME | AMC | MATH | Min/Oly | 平均 |
|---|---|---|---|---|---|
| Qwen2.5-Math-1.5B，4-shot | 0.0 | 20.0 | 50.4 | 12.1 / 15.9 | 19.7 |
| 同上，R1 模板 | 0.0 | 9.6 | 21.2 | 6.6 / 2.2 | 7.9 |
| 同上，Qwen 模板 | 20.0 | 32.5 | 33.0 | 12.5 / 22.8 | 24.2 |
| 同上，无模板 | 16.7 | 43.4 | 61.8 | 15.1 / 28.4 | 33.1 |
| Qwen2.5-Math-7B，4-shot | 3.3 | 22.5 | 61.6 | 10.7 / 20.9 | 23.8 |
| 同上，R1 模板 | 0.0 | 0.0 | 0.0 | 0.0 / 0.1 | 0.0 |
| 同上，Qwen 模板 | 16.7 | 38.6 | 50.6 | 9.9 / 16.6 | 26.5 |
| 同上，无模板 | 0.2 | 45.8 | 69.0 | 21.3 / 34.7 | 38.2 |

*注：AIME 指 AIME 2024；MATH 指 MATH500；Min/Oly 指 Minerva / OlympiadBench，合并为一列，方便手机阅读。*

有三个数字很刺眼：

- **7B 加 R1 模板，五个基准平均 0.0。** 这不是模型不会做题，更可能是它没有进入答题模式：R1 模板的对话格式与 Qwen2.5-Math 的预训练分布严重不匹配，模型把输入当成了一段需要续写的文本；
- **7B 无模板，平均 38.2**，比 4-shot 的 23.8 高 60%；
- **1.5B 无模板，平均 33.1**，比 4-shot 的 19.7 高 68%。

论文对此的解释是一个假设：Qwen2.5-Math 在预训练阶段使用了聊天模型的数据（问答对），作者进一步猜测，它可能是把问题和答案拼接在一起，直接最大化 `log p_θ(q; o)`。**如果这个假设成立，那么 Qwen2.5-Math 的 base model 本身就已经是“SFT-like”的**：它见过大量“问题后面紧跟解答”的文本，所以不需要模板就能进入答题模式。

这个假设没有被直接证实，论文用的是行为证据，不是数据审计。但它至少说明了一件事：**用 Qwen2.5 复现 R1-Zero，然后把增益全部归给 RL，是有风险的。** 因为基座可能已经在预训练阶段完成了 SFT 该做的事。论文的原话是：如果这个假设为真，我们在用 Qwen2.5 复现 DeepSeek-R1-Zero 时应该更谨慎，因为这些 base model 在没有模板时就已经像 SFT 模型了。

这里还有一个更一般的教训：**“模板不匹配”不是小事。** 一个在 MATH500 上能考 69 分的 7B 基座，换一个不匹配的模板就能掉到 0 分；而 RL 之后又能把它拉回 40 分左右。如果不看 RL 之前的起点，很容易把“模板破坏后的恢复”误读成“RL 带来的提升”。

![Qwen2.5-Math 不用模板反而最强](images/fig03-no-template.png)

*图 3：Qwen2.5-Math 的四种输入方式对比。R1 模板在 7B 上直接把平均分打到 0；无模板反而最高。论文据此怀疑 Qwen2.5-Math 的预训练数据里已经包含拼接好的问答文本。*

## 04 | Aha moment 的归属：基座早就会，R1-Zero 只是更多

R1-Zero 最有传播力的片段，是模型在思考过程中突然写出“Wait, let me reconsider…”或者“Aha!”，然后修正前面的错误。这被称为 Aha moment，通常被当作“RL 激励出自我反思”的证据。

论文先做了一次文献补位：此前的几项工作（Liu et al. 2025b；Yeo et al. 2025）已经发现，开源复现里使用的基座模型在 RL 之前就会输出自我反思关键词，因此质疑 Aha moment 的“涌现”属性。但他们都没有测过 DeepSeek-V3-Base——也就是真正的 R1-Zero 所用的基座。

作者自己托管了 685B 的 DeepSeek-V3-Base（671B 总参数 / 37B 激活），用 R1 模板问它 500 道 MATH 题，然后统计自我反思。结果：**DeepSeek-V3-Base 在 RL 之前就会生成相当数量的自我反思**，包括“Aha”和“wait”这样的词。附录 Figure 13 给了两个例子，模型在没有经过任何 RL 的情况下，已经会写“Wait, I'm overthinking. Let's try again.”。

进一步的对照是 DeepSeek-V3-Base 与 DeepSeek-R1-Zero 在同样 500 道题上的行为：

| 指标 | DeepSeek-V3-Base | DeepSeek-R1-Zero |
|---|---|---|
| 未格式化回答平均长度 | 880.7 | 7,870.3 |
| 正确回答平均长度 | 621.3 | 4,965.4 |
| 错误回答平均长度 | 1,038.9 | 8,206.1 |

附录 Figure 14 还给了回答类别的分布：RL 之后，大多数错误回答被纠正，正确回答数量上升；同时未格式化回答增加（与 Liu et al. 2025b 的观察一致）；正确、错误、未格式化三类回答的长度都增加，但错误回答仍然最长。

R1-Zero 的自我反思频率确实更高，回答长度也大幅增加；但作者发现，**自我反思与准确率并不正相关**。他们对 R1-Zero 中至少有一次自我反思的题目，每题再采样 100 个回答，分成“有自我反思”和“无自我反思”两组，比较准确率差。结果接近一半的带自我反思回答，并没有比不带自我反思的回答更准确。

这个结论需要小心解读：它说的是**推理阶段的准确率**，不是训练阶段的探索价值。自我反思在训练中可能帮助模型跳出错误路径，从而提高探索效率；但“回答里出现反思关键词”本身，不是“这个回答更可能正确”的可靠信号。把 Aha moment 当作推理质量的代理指标，是会高估的。

另一个细节是：R1-Zero 的错误回答平均比正确回答更长（8,206 对 4,965）。作者的解释是，难题本身需要更长的推理，而错误回答更可能来自难题。这个解释合理，但也提示我们：**平均长度上升不等于推理变强，错误回答的长度尤其要单独看。**

## 05 | RL 的目标：PPO、GRPO 与去掉 KL

论文的 RL 部分从一个标准的目标函数开始：

`J(π_θ) = E_{q∼p_Q} E_{o∼π_θ(·|q)} [ R(q,o) − β·D_KL(π_θ(·|q) || π_ref(·|q)) ]`

其中 `R(q,o)` 是轨迹回报，`π_ref` 是参考策略，`β` 是 KL 系数。

在 RLHF 里，KL 项是必要的：奖励模型是在参考策略的数据分布上训练的，策略偏离太远，奖励模型就会失准。但 R1-Zero 式训练用的是**规则验证器**——数学题对答案、代码跑测试——奖励不依赖一个学出来的模型，分布偏移不会让奖励失真。所以论文直接取 `β = 0`，去掉 KL 项。这样做有三个好处：省掉参考模型的前向和显存；少一个超参；允许策略更大胆地偏离初始分布。

策略优化用 PPO 的代理目标：

`J_PPO = E[ Σ_t min( r_t(θ)·Â_t, clip(r_t(θ), 1−ε, 1+ε)·Â_t ) ]`

其中 `r_t(θ) = π_θ(o_t|q,o_<t) / π_θold(o_t|q,o_<t)` 是新旧策略的概率比，`Â_t` 是优势估计。

PPO 的标准做法是用 GAE 加一个学出来的价值网络 `V_φ` 估计优势。但在 LLM 的 RL 里，价值网络通常和策略同规模，训练成本很高。GRPO 的解决方案是：对每个问题采样一组 G 个回答，用组内奖励的均值和标准差做归一化，替代价值网络：

`Â_i,t = ( R(q,o_i) − mean({R(q,o_1),…,R(q,o_G)}) ) / std({R(q,o_1),…,R(q,o_G)})`

GRPO 的目标函数是：

`J_GRPO = E[ (1/G) Σ_i (1/|o_i|) Σ_t min( r_i,t·Â_i,t, clip(r_i,t,1−ε,1+ε)·Â_i,t ) ]`

这个目标看起来只是“把 PPO 的 token 平均换成了样本平均，再用组内统计量做 baseline”。但论文指出，里面藏着两个不该出现的归一化项。

为什么可以用组内均值当 baseline？策略梯度里减去任何与当前 token 无关的 `B(q,o_<t)` 都不改变期望梯度，因为对词表求和时 `Σ_a π(a|s)·∇log π(a|s) = ∇Σ_a π(a|s) = ∇1 = 0`。组内其他样本的奖励正好提供了这样一个 baseline。**baseline 本身没有问题；问题在 baseline 之外多出来的两个归一化。**

## 06 | GRPO 的两个偏差

论文把 GRPO 的目标函数和 PPO 的原始目标逐项对比，识别出两个偏差。

### 6.1 长度偏差：`1/|o_i|`

GRPO 对每个样本先除以回答长度 `|o_i|`，再对 token 求和。这等价于“每个回答等权”，而不是“每个 token 等权”。在 PPO 的原始目标里，token 是等权的；除以长度会改变梯度的权重。

方向很容易推：

- **当优势为正（回答正确）**：短回答的每个 token 分到更大的梯度，策略被推向“更短的正确答案”；
- **当优势为负（回答错误）**：长回答的每个 token 分到更小的惩罚，策略对“更长的错误回答”惩罚不足。

两个方向合起来，会在奖励短正确回答的同时、给长错误回答留出变长的空间；实验中观察到的净效果是平均长度上升，而且**错误回答变得尤其长**。这正好对应 R1-Zero 训练曲线里那个被反复解读的现象：长度持续增长。论文不是说长度增长全是偏差，而是说：**其中有一部分是目标函数给的，不一定是模型学会了更长地思考。**

### 6.2 难度偏差：`1/std(R)`

第二个偏差来自按组内标准差归一化。`std(R)` 衡量的是同一道题 G 个回答的奖励离散程度：

- 如果一道题太简单，G 个回答几乎全对，`std(R)` 很小；
- 如果一道题太难，G 个回答几乎全错，`std(R)` 也很小；
- 如果一道题刚好在模型能力边界上，对错各半，`std(R)` 较大。

除以 `std(R)` 之后，**方差小的题（太简单或太难）反而获得更大的权重**。论文指出，优势归一化本身是 RL 里的常见技巧，但通常是在整个 batch 上做；GRPO 是在每道题内部做，导致不同题目的梯度权重不同，形成难度偏差。

把两个归一化合并，可以得到 GRPO 的“有效优势”：

`a_i,t = Ã_i,t / ( std(R) · |o_i| )`

其中 `Ã_i,t = R(q,o_i) − mean(R)` 是未归一化的中心化回报。也就是说，GRPO 实际上是在用一个**被长度和难度重新加权过的优势**做策略梯度。Figure 4 用蓝色圆点的大小和橙色箭头的长短画出了这个重加权：不同题目、不同回答拿到的权重不一样。

### 6.3 这不是 GRPO 独有的问题

论文还检查了多个开源 PPO 实现，发现它们普遍在 loss 里按回答长度归一化：

| 仓库 | loss 归一化方式 | 是否有长度偏差 |
|---|---|---|
| trl | 按 batch 内 token 平均 | 有 |
| OpenRLHF | 按每条回答长度平均 | 有 |
| verl | 按 batch 内 token 平均 | 有 |
| SimpleRL-Zero | 按回答长度归一化 | 有 |
| Open-Reasoner-Zero | 按回答长度归一化 | 有 |

这一点很重要：**PPO 的目标函数本身没有长度偏差，但实现可以有。** SimpleRL-Zero 和 Open-Reasoner-Zero 用的都是 PPO，按定义是无偏的；它们的 loss 实现仍然引入了长度偏差。所以“我用的算法是 PPO，所以我没有这个问题”是不成立的，必须看代码里的归一化分母。

论文猜测，这个实现习惯来自预训练：在预训练阶段，所有 token 被 pack 成固定长度的上下文，用 `loss.mean(-1)` 按上下文长度归一化可以改善数值稳定性；但到了 RL 阶段，回答长度是变化的，继续按回答长度归一化就变成了偏差。

![GRPO 的两个偏差](images/fig04-grpo-bias.png)

*图 4：GRPO 的有效优势是未归一化优势被 `std(R)` 和 `|o_i|` 重新加权的结果。长度项让短对答获得更大梯度、长错答获得更小惩罚；标准差项让太简单或太难的题获得更大权重。*

## 07 | Dr. GRPO：把两项归一化删掉

修正方案非常克制：**把 `1/|o_i|` 和 `1/std(R)` 都删掉。**

这样优势变成：

`Ã_i,t = R(q,o_i) − mean({R(q,o_1),…,R(q,o_G)})`

目标函数变成：

`J_Dr.GRPO = E[ (1/G) Σ_i (1/MAX_TOKENS) Σ_t min( r_i,t·Ã_i,t, clip(r_i,t,1−ε,1+ε)·Ã_i,t ) ]`

论文在附录 A 里给了推导：从蒙特卡洛策略梯度出发，减去一个与当前 token 无关的 baseline `B(q,o_<t)`，取 `B` 为组内奖励均值，就得到未归一化的优势；再套 PPO 的 clip 目标，就得到 Dr. GRPO。推导的结论是：**`std` 和 `|o|` 都不应该出现在 RL 目标里。**

### 7.1 它和 RLOO 的关系

论文很诚实地指出：Dr. GRPO 的优势，和 REINFORCE Leave-One-Out（RLOO）只差一个缩放因子。

RLOO 的优势是：

`Â_RLOO_i = R(q,o_i) − (1/(G−1)) Σ_{j≠i} R(q,o_j)`

而 Dr. GRPO 的优势乘以 `G/(G−1)` 之后，正好等于 RLOO：

`(G/(G−1))·Ã_i = R(q,o_i) − (1/(G−1)) Σ_{j≠i} R(q,o_j)`

这个缩放因子可以被吸收进学习率，不改变 RL 的动态。所以 Dr. GRPO 的算法新意不在“发明了一个新目标”，而在：

- 明确指出 GRPO 的两个归一化是**有偏的**；
- 给出一个**干净、无偏、可直接落地**的实现；
- 用实验证明去掉偏差后 token 效率更好、准确率不降。

这其实是一个更诚实的贡献定位：它不是一篇“新算法论文”，而是一篇“诊断 + 修正 + 可复现配方”的论文。

### 7.2 实现上改了什么

实现层面的改动只有一行：把 `masked_mean` 里的 `mask.sum(axis=dim)` 换成一个常数 `MAX_TOKENS`。

```python
def masked_mean(tensor, mask, dim):
    return (tensor * mask).sum(axis=dim) / mask.sum(axis=dim)

# 有偏：按每条回答长度归一化（OpenRLHF）
loss_variant1 = masked_mean(ppo_loss, response_mask, dim=-1).mean()

# 有偏：按 batch 内 token 数归一化（trl、verl）
loss_variant2 = masked_mean(ppo_loss, response_mask, dim=None).mean()

# 无偏：按固定的最大生成长度归一化
loss_unbiased = (ppo_loss * response_mask).sum(axis=-1) / MAX_TOKENS
```

`MAX_TOKENS` 是整个训练期间固定的全局常数，表示最大生成 token 数。论文说，换成其他常数也可以，只会改变梯度范数，不改变优化方向。

注意：这个改动不会改变奖励，不会增加探索，也不会改变采样策略；它只改变**每个 token 的梯度权重**。所以它不可能“凭空提升推理能力”，它的价值在于去掉一个系统性偏差，让训练更可解释、更省 token。

## 08 | Dr. GRPO 的实验证据

主实验的设置很克制：

- 基座：Qwen2.5-1.5B；
- 模板：R1 模板；
- 数据：MATH 训练集；
- 奖励：Math-Verify 验证最终答案，对 1、错 0；
- 算法：GRPO vs Dr. GRPO；
- 评测：AIME24、AMC、MATH500、Minerva、OlympiadBench。

Figure 5 报告了五组曲线：训练奖励、总输出长度、正确回答长度、错误回答长度、平均基准分。几个观察：

1. **两者的奖励都上升，长度也都上升。** 这说明长度增长不全是偏差，RL 确实会让模型写得更长；
2. **GRPO 在奖励平台期之后还在继续变长。** 论文认为这部分是长度偏差在推动，而不是推理能力还在提升；
3. **Dr. GRPO 的长度增长更克制。** 它没有完全压住长度，但避免了“奖励不涨、长度继续涨”的失控；
4. **Dr. GRPO 的错误回答明显更短。** 这是 token 效率的主要来源：模型不再花大量 token 在错误路径上越走越远；
5. **平均基准分不降。** 论文的结论是“保持推理性能的同时提升 token 效率”。

消融实验（附录 Figure 8）进一步拆开了两个偏差项。作者在 3K 道混合数学题（ASDiv + MATH + AIME pre-2023）上训练 Qwen2.5-1.5B，比较四个版本：

- Dr. GRPO（两个都删）；
- GRPO w/o length normalization（只删长度）；
- GRPO w/o std normalization（只删标准差）；
- Vanilla GRPO（两个都保留）。

结果是：

- **长度偏差对回答长度的影响更大。** 删掉长度归一化的两个版本，回答明显更短；只删标准差的版本，长度仍然偏高；
- **两个消融版本在训练奖励和评测准确率上都优于 vanilla GRPO。** 说明去掉任何一个偏差项都有帮助，两个都去掉最好。

附录 Figure 9 还做了三次独立运行，画出均值和标准差阴影。Dr. GRPO 在 token 效率和最终准确率上都稳定优于 GRPO，跨随机种子成立。

但要给这个证据划边界：

- 主实验只用了 1.5B 和 MATH，没有在 7B 上做 GRPO / Dr. GRPO 的对照；
- 三次独立运行在附录，主图是单次；
- 准确率的提升幅度不大，主要卖点是 token 效率；
- “错误回答更短”是好事，但论文没有证明在所有任务上都不会损失必要的长推理。

![Dr. GRPO 与 GRPO 的训练动力学](images/fig05-drgrpo.png)

*图 5：Dr. GRPO 与 GRPO 的训练动力学示意。两者都会随奖励上升而变长；差别在于 GRPO 在奖励平台期后仍持续变长，且错误回答更长。Dr. GRPO 把长度增长约束在更合理的范围，准确率不降。*

## 09 | 开源实现里的“隐形长度偏差”

论文的 Table 2 列了五个流行的开源实现：trl、OpenRLHF、verl、SimpleRL-Zero、Open-Reasoner-Zero。结论是：**它们都在 loss 里按回答长度归一化，因此都带有长度偏差。**

这件事的严重性在于，它让“算法对比”变得不可靠。假设 A 论文用 PPO，B 论文用 GRPO，两者都声称自己复现了 R1-Zero；但如果 A 的 PPO 实现按回答长度归一化，B 的 GRPO 也按回答长度归一化，那么它们实际上共享了同一个长度偏差，差别只在组内 baseline。你不能只看算法名字，必须看 loss 的分母。

论文给了一个很实用的检查清单：

- loss 是按 `mask.sum()` 归一化，还是按固定常数归一化？
- 如果是 `mask.sum()`，它是按每条回答的长度，还是按整个 batch 的 token 数？
- 如果是按每条回答长度，那么长度偏差就存在；
- 如果是按 batch token 数，长度偏差仍然存在，只是被 batch 内的长度分布平均了一部分。

这也是这篇论文最容易被低估的贡献：**它把“算法”从论文名字拉回到了代码实现。** 在 RL 复现里，一个归一化分母的差别，可能比换一个算法名字更大。

## 10 | 模板 × 题集：RL 到底在强化什么

论文的第三组实验，研究模板和题集覆盖度的交互。设置是：

- 基座：Qwen2.5-Math-1.5B；
- 算法：Dr. GRPO；
- 模板：R1 模板、Qwen-Math 模板、无模板；
- 题集：ORZ-57K（AIME + NuminaMath + Tulu3 MATH 的混合）、MATH-12K、GSM-8K、ASDiv-2K。

| 题集 | 题数 | 特点 |
|---|---|---|
| ORZ | 57K | 覆盖广、难度多样 |
| MATH | 12K | 高中数学竞赛题 |
| GSM | 8K | 小学应用题，较简单 |
| ASDiv | 2K | 基础四则运算，最简单 |

Figure 6 画出了 3×4 共 12 条 RL 曲线。结论可以概括为三点。

**第一，模板决定初始策略，但 RL 能把所有策略拉到差不多的水平。** 只要题集合适，三种模板最终都能到 40% 左右。换句话说，模板造成的起点差异，在 RL 之后会被大幅抹平。

**第二，R1 模板对题集覆盖度很敏感。** 用 R1 模板时，题集太窄会导致最终平台更低；用 Qwen-Math 模板时，这个敏感性弱得多。

**第三，最反直觉的一条：Qwen-Math 模板 + GSM-8K 取得了最好的最终性能。** GSM-8K 是小学题，和评测用的 AIME / OlympiadBench 难度差很远，属于明显的分布外数据；但在它上面做 RL，反而把难题上的准确率（相对其他题集）提高了接近一倍。

论文对此的解释是：

- Qwen2.5-Math-1.5B 本身已经会做数学题；加模板反而破坏了它的答题能力，RL 的过程一部分是在“恢复”这个能力；
- 当模板与基座匹配时，RL 不需要注入新知识，只需要强化已有的有用行为；这时一个小而完全分布外的题集就足够了；
- 当模板与基座严重不匹配时，RL 需要先重建答题行为，这时才需要更广的题集覆盖。

这个解释有一个重要的推论：**“RL 带来了巨大提升”这句话，必须先减去模板破坏造成的损失。** 如果基座在没有模板时已经能考 33 分，加模板后掉到 8 分，RL 后回到 40 分，那么 RL 的真实贡献不是 +32，而是 +7 左右（相对无模板起点）。论文没有直接这样算，但它的逻辑指向这个方向。

![模板与题集覆盖度的交互](images/fig06-template-dataset.png)

*图 6：3 种模板 × 4 个题集的 RL 结果示意。模板决定起点，题集覆盖度决定“要不要重建能力”：模板匹配时，小规模分布外题集也能把难题准确率提上去；模板严重不匹配时，题集覆盖度才变得关键。*

## 11 | 领域预训练抬高 RL 天花板

前面的实验都建立在 Qwen2.5 这种“已经很强”的基座上。论文进一步问：如果一个基座本来不会数学，RL 能把它教会吗？

作者用 Llama-3.2-3B 做了三组对照。FineMath 版本是 HuggingFace 已经用 FineMath 继续预训练过的 checkpoint；NuminaQA 版本是作者用 NuminaMath-1.5 构造拼接问答数据，再继续预训练 2 个 epoch、学习率 1e-5 得到的：

| 基座 | RL 前平均 | RL 后平均 | 增量 |
|---|---|---|---|
| Llama-3.2-3B | 3.3 | 6.8 | +3.5 |
| Llama-3.2-3B-FineMath（数学继续预训练） | 6.0 | 14.8 | +8.8 |
| Llama-3.2-3B-NuminaQA（拼接问答继续预训练） | 0.14 | 20.7 | +20.6 |

（Oat-Zero-3B 就是第三行。）

三个观察：

**第一，RL 能提升弱基座，但提升有限。** 原始 Llama-3.2-3B 从 3.3 到 6.8，仍然远低于 Oat-Zero-1.5B 的 42.1。RL 不是万能的，它不能凭空注入领域知识。

**第二，领域预训练显著抬高 RL 的天花板。** FineMath 继续预训练后，RL 后到 14.8；NuminaQA 拼接问答继续预训练后，RL 后到 20.7。基座的数据分布决定了 RL 能走多远。

**第三，Llama 上也会出现“双涨”现象。** 用 GRPO 训练时，Llama 的准确率和回答长度同时上升，看起来像“长思维链在 Llama 上涌现了”。但论文指出，这可能是长度偏差造成的假象；换成 Dr. GRPO 后，长度增长被明显抑制，准确率仍然上升。也就是说，**“长度和分数一起涨”不是长 CoT 涌现的充分证据。**

这一节还隐含了一个对 R1-Zero 复现的批评：大多数复现用 Qwen2.5，而 Qwen2.5 本身已经是强数学基座，甚至可能是 SFT-like 的。在这样的基座上做 RL，得到的增益不能直接外推到“任何基座 + 纯 RL 都能学会推理”。

![领域预训练抬高 RL 天花板](images/fig07-llama-ladder.png)

*图 7：Llama-3.2-3B 的三级台阶。原始基座 RL 只从 3.3 到 6.8；数学继续预训练后 RL 到 14.8；拼接问答继续预训练后 RL 到 20.7。RL 是放大器，基座的数据分布决定了放大器能放大到什么程度。*

## 12 | 极简配方：27 小时、43.3 分

论文最后给出了一个极简的 R1-Zero 配方：

- 基座：Qwen2.5-Math-7B；
- 算法：Dr. GRPO；
- 模板：Qwen-Math 模板；
- 数据：MATH 训练集里 3–5 级题；
- 奖励：Math-Verify 验证最终答案；
- 硬件：8×A100；
- 时间：约 27 小时；
- 生成长度：3,000 token；
- 学习率：1×10⁻⁶，常数调度；
- 每题采样 8 个回答；
- 训练 1 个 inner epoch；
- KL 系数 0；
- clip 0.2。

完整的训练配置见 Table 6：

| 类别 | 参数 | 值 |
|---|---|---|
| Actor | 最大回答长度 | 3,000 token |
| Actor | 采样温度 / top-p / top-k | 1.0 / 1.0 / 不启用 |
| Actor | 每题采样数 | 8 |
| Learner | 优化器 | AdamW |
| Learner | β1 / β2 | 0.9 / 0.95 |
| Learner | weight decay | 0.0 |
| Learner | 梯度裁剪 | 1.0 |
| Learner | 学习率调度 | 常数 |
| Learner | 学习率 | 1×10⁻⁶ |
| Learner | inner proximal update epoch | 1 |
| Learner | KL loss / penalty 系数 | 0.0 / 0.0 |
| Learner | policy clipping ε | 0.2 |

结果如下（Table 4 节选）：

| 模型 | AIME | AMC | MATH | Min/Oly | 平均 |
|---|---|---|---|---|---|
| Qwen2.5-Math-1.5B（无模板） | 16.7 | 43.4 | 61.8 | 15.1 / 28.4 | 33.1 |
| Oat-Zero-1.5B | 20.0 | 53.0 | 74.2 | 25.7 / 37.6 | 42.1 |
| Llama-3.2-3B | 0.0 | 2.4 | 6.4 | 6.3 / 1.3 | 3.3 |
| Oat-Zero-3B | 6.7 | 18.1 | 50.0 | 14.3 / 14.7 | 20.7 |
| Qwen2.5-Math-7B（无模板） | 0.2 | 45.8 | 69.0 | 21.3 / 34.7 | 38.2 |
| SimpleRL-Zero-7B | 26.7 | 60.2 | 78.2 | 27.6 / 40.3 | 46.6 |
| PRIME-Zero-7B | 16.7 | 62.7 | 83.8 | 36.0 / 40.9 | 48.0 |
| OpenReasoner-Zero-7B @8k | 13.3 | 54.2 | 82.4 | 31.6 / 47.9 | 45.9 |
| R1-Distill-Qwen-7B @8k | 33.3 | 68.4 | 88.1 | 35.9 / 47.7 | 54.7 |
| **Oat-Zero-7B** | **43.3** | 62.7 | 80.0 | 30.1 / 41.0 | **51.4** |

*注：AIME 指 AIME 2024；MATH 指 MATH500；Min/Oly 指 Minerva / OlympiadBench。*

怎么读这张表：

- **43.3 是论文列出的 7B 模型里最高的 AIME24**，比 SimpleRL-Zero 的 26.7、PRIME-Zero 的 16.7、OpenReasoner-Zero 的 13.3 都高；
- **平均分 51.4 也是论文列出的 7B R1-Zero 类模型里最高的**，高于 PRIME-Zero 的 48.0、SimpleRL-Zero 的 46.6、OpenReasoner-Zero 的 45.9；
- **R1-Distill-Qwen-7B 的平均分 54.7 更高，但它是 SFT 蒸馏，不是 RL，而且用了 8k 预算**；这两类方法不能直接比；
- **PRIME-Zero 的 MATH500 83.8 高于 Oat-Zero 的 80.0**，说明不同方法在不同基准上有各自的强项，单看一个基准会失真；
- **基座本身（无模板）已经有 38.2 的平均分**，RL 把它推到 51.4，增量约 13 分；AIME 从 0.2 到 43.3 看起来夸张，但 AIME 只有 30 道题，基座接近 0 分，方差很大。

三个规模的增量也要分开看：1.5B 从 33.1 到 42.1（+9.0），3B 从 3.3 到 20.7（+17.4），7B 从 38.2 到 51.4（+13.2）。这不是一条严格的 scaling 曲线：1.5B 和 7B 用 Qwen2.5-Math，3B 用 Llama-3.2-3B-NuminaQA，基座、模板、数据都不同。能说的是“同一套方法在三个规模上都能工作”，不能说的是“RL 增益随规模按某个幂律变化”。

这个配方的意义不在于“43.3 是一个不可超越的 SOTA”，而在于它的**最小性**：没有 SFT、没有蒸馏、没有过程奖励模型、没有课程学习、没有复杂的动态采样，只有基座、模板、Dr. GRPO 和 MATH 3–5 级题。它说明在合适的基座上，R1-Zero 式训练可以非常便宜。

![7B 模型的结果对比](images/fig08-results.png)

*图 8：论文 Table 4 的 7B 结果对比。Oat-Zero-7B 的 AIME24 和五基准平均分在 R1-Zero 类模型里最高；R1-Distill-Qwen-7B 的平均分更高，但它是 SFT 蒸馏、使用 8k 预算，不是同一类方法。*

## 13 | 方法论：把“涌现”拆成可测变量

这篇论文最值得学的，不是 Dr. GRPO 这个算法，而是它的研究方法：**把一个模糊的叙事拆成可操控、可测量的变量。**

它做了四件事：

1. **先测基座，再谈 RL。** 在 RL 之前，用答题率、pass@8、自我反思三个指标描述基座；这样 RL 的增量才有参照系；
2. **把模板当成实验变量。** 不是随便选一个模板，而是系统比较 R1 模板、Qwen-Math 模板和无模板，发现模板可以“破坏”能力；
3. **把题集覆盖度当成实验变量。** 57K / 12K / 8K / 2K 四个题集，揭示了“覆盖度”和“模板匹配度”的交互；
4. **把目标函数拆成可消融的项。** 长度归一化和标准差归一化分别消融，证明两者都有偏，且长度项影响更大。

这套方法也有它的边界，读的时候要带上：

- **基座体检用 GPT-4o-mini 判断“是否在答题”。** 这是一个单一评委，没有人工校验；不过“答题率”只影响对基座状态的描述，不影响后面的 RL 结果；
- **“Qwen2.5-Math 预训练见过拼接问答”是假设，不是证据。** 论文用的是行为证据（无模板最强），没有做数据审计；也可能有别的解释，比如无模板恰好匹配了它的原生格式；
- **Aha moment 的检测是关键词 + LLM 交叉验证。** 关键词是英文的，可能漏掉隐式反思；LLM 判断也可能误判。论文用交叉验证降低误差，但没有给出检测的准确率；
- **主结果没有误差棒。** Table 4 是单次评测；AIME24 只有 30 题，分数对题目采样和模型初始化都敏感；附录只有 1.5B 的三次运行；
- **所有方法统一 3k 生成预算。** 这对训练了更长上下文的模型（OpenReasoner-Zero、R1-Distill）不公平；论文补了 @8k 的结果，但主表仍是 3k；
- **只做数学。** 规则奖励、Math-Verify、MATH 题集，都是数学场景；结论能否外推到代码、逻辑、开放写作，论文没有验证；
- **Dr. GRPO 不是全新算法。** 它和 RLOO 只差一个缩放因子；它的价值是诊断和实现，不是算法创新；
- **“去掉长度偏差”不等于“长度越短越好”。** 论文证明的是：在数学基准上，去掉偏差后准确率不降、token 更省；它没有证明在需要长推理的任务上也不会有损失。

### 13.1 六个常见误读

1. **“43.3 = 纯 RL 从零学会推理。”** 基座无模板平均 38.2，AIME 0.2；RL 是把它推高，不是从零造能力。
2. **“长度增长 = 长 CoT 涌现。”** GRPO 的目标函数本身会推长错误回答；看总长度之前，先看错误回答长度和奖励曲线是否还在涨。
3. **“Dr. GRPO 是一个新算法。”** 它和 RLOO 只差缩放；贡献是诊断、实现和配方。
4. **“Qwen2.5 是最好的复现基座，所以结论通用。”** Qwen2.5 可能 SFT-like；换到 Llama，RL 前平均只有 3.3，结论完全不同。
5. **“模板随便选。”** 7B + R1 模板平均 0.0；模板能先把能力打没，再让 RL 去恢复。
6. **“分数可以直接横比。”** 3k vs 8k、RL vs 蒸馏、30 题 AIME vs 100 题 MATH500，口径不同。

### 13.2 论文没有回答的问题

- 7B 上 GRPO vs Dr. GRPO 的对照没有做；主实验的 7B 只用 Dr. GRPO。
- 去掉长度偏差在代码、逻辑、长写作上是否有损失，没有测。
- Qwen2.5 的预训练数据假设没有数据审计。
- 自我反思在训练中的探索价值没有单独测量。
- 多 seed 只做了 1.5B；7B 结果的方差未知。

## 14 | 结论：RL 是放大器，不是发动机

把这篇论文压缩成三句话：

**第一，基座已经会了。** 所有被测 base model 在 RL 之前都具备一定的数学解题能力和探索能力，甚至已经出现自我反思；Qwen2.5-Math 甚至是“无模板最强”，疑似预训练阶段就见过拼接问答。R1-Zero 式训练的起点，比“纯 RL”这个词暗示的高得多。

**第二，模板和题集决定了 RL 在强化什么。** 模板不匹配会先破坏能力，RL 再把它恢复；题集覆盖度只在“需要重建能力”时才重要。把“模板破坏后的恢复”当成“RL 的增益”，会系统性高估纯 RL 的贡献。

**第三，GRPO 的目标函数有偏。** 按回答长度归一化会让错误回答越长越受不到惩罚，按组内标准差归一化会让太简单或太难的题获得过大权重。删掉这两项，得到 Dr. GRPO；它和 RLOO 只差一个缩放因子，训练更省 token，准确率不降。

如果要用一句话概括这篇论文对实践的启示：

**RL 是放大器，不是发动机。** 它放大基座里已经存在的能力，也会放大目标函数里的偏差；在复现 R1-Zero 之前，先测清楚基座会什么、模板在做什么、loss 除以了什么。

论文的结尾写得很克制：“scaling RL can be both effective and efficient—sometimes, less really is more.” 少一点归一化，少一点 token，少一点对“涌现”的浪漫化，可能更接近事情的真相。

---

## 参考文献

1. Liu, Z., Chen, C., Li, W., Qi, P., Pang, T., Du, C., Lee, W. S., & Lin, M. Understanding R1-Zero-Like Training: A Critical Perspective. COLM 2025. arXiv:2503.20783.
2. Guo, D., et al. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
3. Shao, Z., et al. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
4. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., & Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
5. Schulman, J., Moritz, P., Levine, S., Jordan, M., & Abbeel, P. High-Dimensional Continuous Control Using Generalized Advantage Estimation. arXiv:1506.02438, 2015.
6. Sutton, R. S., & Barto, A. G. Reinforcement Learning: An Introduction. MIT Press, 2018.
7. Ahmadian, A., et al. Back to Basics: Revisiting REINFORCE-Style Optimization for Learning from Human Feedback in LLMs. arXiv:2402.14740, 2024.
8. Kool, W., van Hoof, H., & Welling, M. Buy 4 REINFORCE Samples, Get a Baseline for Free! ICLR Workshop, 2019.
9. Yang, A., et al. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
10. Yang, A., et al. Qwen2.5-Math Technical Report: Toward Mathematical Expert Model via Self-Improvement. arXiv:2409.12122, 2024.
11. Hendrycks, D., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
12. Lewkowycz, A., et al. Solving Quantitative Reasoning Problems with Language Models. NeurIPS 2022.
13. He, C., et al. OlympiadBench: A Challenging Benchmark for Promoting AGI with Olympiad-Level Bilingual Multimodal Scientific Problems. arXiv:2402.14008, 2024.
14. Zeng, W., et al. 7B Model and 8K Examples: Emerging Reasoning with Reinforcement Learning is Both Effective and Efficient. Notion Blog, 2025.
15. Hu, J., et al. Open-Reasoner-Zero: An Open Source Approach to Scaling Reinforcement Learning on the Base Model. GitHub, 2025.
16. Pan, J., et al. TinyZero. GitHub, 2025.
17. Luo, M., et al. DeepScaleR: Surpassing O1-Preview with a 1.5B Model by Scaling RL. GitHub, 2025.
18. Liu, Z., Chen, C., Du, C., Lee, W. S., & Lin, M. Oat: A Research-Friendly Framework for LLM Online Alignment. GitHub, 2025.
19. Liu, Z., Chen, C., Li, W., Pang, T., Du, C., & Lin, M. There May Not Be Aha Moment in R1-Zero-Like Training — A Pilot Study. Notion Blog, 2025.
20. Yeo, E., Tong, Y., Niu, M., Neubig, G., & Yue, X. Demystifying Long Chain-of-Thought Reasoning in LLMs. arXiv:2502.03373, 2025.
