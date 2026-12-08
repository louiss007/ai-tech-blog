# DeepSeek-R1：纯 RL 推理

> 逐节拆解 2025 年 1 月的《DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning》
>
> 适合读者：想搞清 R1-Zero 与 R1 的区别、GRPO 和规则奖励怎么工作、四段式流水线每一步在做什么、蒸馏为什么比小模型 RL 更划算的读者

2025 年 1 月，DeepSeek-AI 发布了 DeepSeek-R1 的技术报告（arXiv:2501.12948）。报告里其实有三个产物：DeepSeek-R1-Zero、DeepSeek-R1，以及从 R1 蒸馏出的六个稠密模型。它们经常被混成一句话——“R1 用纯 RL 学会了推理”——但这句话省略了太多限定。

论文的主线不是“RL 取代 SFT”，而是**“在强基座上，用可验证奖励把长 CoT 激励出来，再用冷启动和拒绝采样把它做成可用模型，最后用蒸馏分发”**。R1-Zero 负责证明第一句：不给 SFT，只给规则奖励，模型能自己长出长 CoT、反思和验证；R1 负责证明第二句：几千条冷启动数据、两段 RL、一次 80 万条的拒绝采样 SFT，能把这种能力做成可读、可用、与 o1-1217 同档的模型；蒸馏负责证明第三句：同一批 80 万条数据，能把推理能力压进 1.5B 到 70B 的稠密模型。

结果按论文的口径是：R1 在 AIME 2024 上 79.8% Pass@1，MATH-500 97.3%，Codeforces 2,029 分（超过 96.3% 的人类选手），GPQA Diamond 71.5%，MMLU 90.8%，SWE-bench Verified 49.2%。它和 o1-1217 在数学、代码竞赛上同档，在 GPQA、MMLU、SimpleQA、Aider 上仍有差距。R1-Zero 则是另一条曲线：AIME 从 15.6% 涨到 71.0%，cons@64 86.7%，但可读性差、语言混杂，Codeforces 只有 1,444 分。

这篇精读按论文结构走：先看三个产物的关系，再拆 GRPO、R1-Zero 的模板与奖励、自我进化与 aha moment、两个毛病；然后拆 R1 的四段式流水线、冷启动、推理 RL、拒绝采样 SFT、全场景 RL；接着拆蒸馏、蒸馏与 RL 的对照、评测、失败的尝试；最后看局限、后视镜与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning |
| 作者 | DeepSeek-AI |
| 发表 | 2025 年 1 月；arXiv:2501.12948；本文以 arXiv 版为准 |
| 基座 | DeepSeek-V3-Base（671B 总参数 / 37B 激活） |
| 两个模型 | DeepSeek-R1-Zero：纯 RL，无 SFT；DeepSeek-R1：冷启动 + 多阶段 |
| 蒸馏模型 | 1.5B、7B、8B、14B、32B、70B，基于 Qwen2.5 与 Llama 3 系列 |
| RL 算法 | GRPO（Group Relative Policy Optimization） |
| 奖励 | 规则奖励：准确率 + 格式；R1 的推理 RL 另加语言一致性奖励 |
| 训练数据 | 冷启动几千条；R1 的 SFT 约 600k 推理 + 200k 非推理 = 800k，2 epochs |
| 评测上限 | 每个基准最多生成 32,768 token；采样温度 0.6、top-p 0.95；64 个响应估计 pass@1 |
| 关键数字 | R1-Zero AIME 15.6 → 71.0；R1 AIME 79.8、MATH-500 97.3、Codeforces 2,029、GPQA 71.5、MMLU 90.8、SWE 49.2 |
| 开源范围 | R1-Zero、R1、六个蒸馏模型 |

论文的一句话结论是：

**DeepSeek-R1 在 V3-Base 上验证了：不依赖 SFT、只用规则奖励和 GRPO 的大规模 RL，可以让模型自发长出长 CoT、反思和验证行为；再用几千条冷启动数据、两段 RL、一次 80 万条的拒绝采样 SFT，把这种能力做成可读、可用、可与 o1-1217 同档的 R1；最后用同一批 80 万条数据蒸馏出 1.5B–70B 的六个稠密模型。**

四个必须记住的数字，以及它们各自的尺子：

- **15.6 → 71.0**：R1-Zero 在 AIME 2024 上的 Pass@1，纯 RL、无 SFT。它的 cons@64 是 86.7；这两个数字不能和 R1 的 79.8 直接混用，因为训练阶段和评测细节不同；
- **79.8 / 97.3 / 2,029**：R1 的 AIME 2024 / MATH-500 / Codeforces Rating。前两个与 o1-1217 的 79.2 / 96.4 同档，第三个略低于 o1-1217 的 2,061；
- **600k + 200k = 800k**：R1 的 SFT 数据，约 60 万条推理数据 + 20 万条非推理数据，在 V3-Base 上训练 2 epochs；这批数据同时也是蒸馏数据；
- **72.6 vs 47.0**：32B 蒸馏模型与 32B 纯 RL 模型在 AIME 2024 上的对照。蒸馏更便宜、更好，但 72.6 仍然低于教师 R1 的 79.8。

![DeepSeek-R1 的三级火箭](images/fig01-overview.png)

*图 1：R1 的三级火箭。R1-Zero 证明纯 RL 可行，R1 把能力做成可用模型，蒸馏把推理能力压进 1.5B–70B；三个产物共用同一个基座和同一套规则奖励思路，但训练阶段不同。*

## 01 | 全貌：R1-Zero、R1、蒸馏是三件事

报告里最容易混淆的，是三个产物的关系。先把它们拆开：

| 产物 | 起点 | 训练 | 数据 | 目标 | 代表结果 |
|---|---|---|---|---|---|
| R1-Zero | V3-Base | 纯 RL，无 SFT | 规则奖励 | 证明纯 RL 能激励推理 | AIME 15.6 → 71.0 |
| R1 | V3-Base | 冷启动 SFT + 推理 RL + 拒绝采样 SFT + 全场景 RL | 几千条冷启动 + 800k SFT | 可读、可用、对齐人类偏好 | AIME 79.8 |
| 蒸馏模型 | Qwen2.5 / Llama 3 | 仅 SFT，无 RL | R1 的 800k | 把推理能力压进小模型 | 32B AIME 72.6 |

三者的关系可以概括成一句话：**R1-Zero 是实验，R1 是产品，蒸馏是分发。**

R1-Zero 是实验。它故意不经过 SFT，直接从 V3-Base 开始 RL，目的是观察模型在没有任何监督示范的情况下会自然长出什么行为。它的价值在于证明“纯 RL 可行”，不在于“好用”：输出可读性差、语言混杂，Codeforces 只有 1,444 分。

R1 是产品。它不是“R1-Zero 再加一点润色”，而是一条独立的多阶段流水线：先用几千条长 CoT 做冷启动 SFT，再做推理 RL；然后用 RL checkpoint 做拒绝采样，生成约 60 万条推理数据，加上 20 万条非推理数据，**重新在 V3-Base 上做 SFT**；最后做一次全场景 RL。两次 SFT + 两次 RL，才是 R1。

蒸馏是分发。它不做 RL，只用 R1 生成的 800k 数据对六个稠密模型做 SFT。论文的动机很直接：强模型的推理模式可以蒸馏进小模型，而且比在小模型上直接做大规模 RL 更便宜、更好。

这里有一个容易被忽略的前提：**R1-Zero 不是从零开始，它的起点是 V3-Base。** V3-Base 是 671B 总参数、37B 激活的强基座，已经在 14.8T token 上预训练过。论文在蒸馏与 RL 的讨论里也明确说，推进智能边界仍然需要更强的基座和更大规模的 RL。所以“纯 RL 就能学会推理”这句话，准确的版本是：**在一个已经很强的基座上，纯 RL 可以把推理能力进一步激励出来。**

## 02 | 起点：V3-Base 与 GRPO

R1 的基座是 DeepSeek-V3-Base。它是 MoE 模型：671B 总参数、37B 激活，61 层，MLA 注意力，1 个共享专家 + 256 个路由专家，每 token 激活 8 个路由专家。V3 报告里的基座已经是当时开源第一梯队；R1 没有换骨架，而是把 RL 加在这套骨架上。

RL 算法用的是 GRPO，来自 DeepSeekMath。它的核心改动是**去掉 critic 模型**。PPO 通常需要一个与策略模型同规模的价值网络来估计 baseline；GRPO 不训 critic，而是对每个问题采样一组输出，用组内奖励的均值和标准差做归一化：

- 对问题 q，从旧策略采样 G 个输出；
- 每个输出得到奖励 r_i；
- 优势 A_i = (r_i - mean(r_1..r_G)) / std(r_1..r_G)；
- 目标函数是 clipped importance ratio 乘 A_i，再减去 β 倍的 KL(π_θ || π_ref)。

把公式拆开看，有三层：importance ratio 衡量新旧策略的偏移；clip 把 ratio 限制在 [1-ε, 1+ε]，防止一次更新走太远；KL 项把策略拉在参考模型附近，防止 reward hacking。GRPO 把 PPO 的 critic 换成组内 baseline，省掉一个与策略同规模的模型，代价是组内奖励必须有方差——如果一组输出全对或全错，优势就是 0，学习信号消失。

| 项目 | PPO | GRPO |
|---|---|---|
| Critic | 需要，通常与策略同规模 | 不需要 |
| Baseline | 价值网络估计 | 组内奖励均值 |
| 优势 | GAE / critic | (r_i - mean) / std |
| 显存 | 高 | 低 |
| 主要代价 | critic 训练不稳定 | 优势依赖组内采样；组内全同分时信号弱 |
| 论文给的超参 | - | G、ε、β、学习率、batch、精确步数、KL 系数未给 |

GRPO 的收益很直接：省掉一个与策略同规模的 critic，训练显存和工程复杂度都降下来。代价是优势估计更依赖组内采样：如果一组 G 个输出的奖励全相同，标准差为 0，优势就没有信号；如果奖励很稀疏，组内大多数输出都是 0 分，学习信号也会变弱。R1 的题目是数学和代码，奖励是 0/1 的准确率，这个问题尤其明显。

论文对 GRPO 的描述只有目标函数和优势公式，没有给 G、ε、β、学习率、batch size、精确训练步数、KL 系数，也没有给 RL 的 GPU 小时；训练步数只有“数千步”和 32B 实验的“超过 10K 步”这种量级。它给的是算法框架和训练配方，不是可复现的超参表。这一点在后面的“局限”里还会展开。

## 03 | R1-Zero：只给奖励，不给示范

R1-Zero 的训练模板非常克制。论文的 Table 1 只规定了三件事：

- 用户提问，助手先“在脑子里想”，再给答案；
- 思考过程放在 `<think>` 和 `</think>` 之间；
- 最终答案放在 `<answer>` 和 `</answer>` 之间。

模板的原话是：模型先思考推理过程，再给用户答案；推理过程和答案分别用 `<think> </think>` 与 `<answer> </answer>` 包起来。除此之外，论文**故意不加任何内容约束**：不要求反思，不要求验证，不要求某种解题策略。原因是，只有把内容先验降到最低，才能观察到模型在 RL 过程中自然长出的行为。

奖励也只有两类：

| 奖励 | 信号 | 例子 | 适用域 | 风险 |
|---|---|---|---|---|
| 准确率奖励 | 最终答案对错 | 数学题 boxed answer；LeetCode 测试用例 | 可验证任务 | 奖励只和验证器一样可靠 |
| 格式奖励 | 标签结构 | 思考过程必须在 think 标签之间 | 所有任务 | 只约束结构，不约束质量 |

论文明确说，R1-Zero **不用**神经的结果奖励模型或过程奖励模型。理由有三条：神经奖励模型在大规模 RL 里容易 reward hacking；重新训练奖励模型需要额外资源；它还会把整个训练流水线复杂化。这个选择很关键：它把 R1-Zero 的奖励信号换成了“可验证的对错”，代价是适用范围被限制在数学、代码、逻辑这类有明确验证器的任务上。

规则奖励的优点是可靠、便宜、不容易 reward hacking；缺点是覆盖范围窄。数学需要 boxed answer，代码需要测试用例，逻辑需要可验证的答案；对于开放写作、事实问答、多轮对话，规则奖励给不出信号。这也是 R1 还要做 20 万条非推理数据和全场景 RL 的原因：R1-Zero 的奖励只够训练“做题”，不够训练“聊天”。

所以“纯 RL”的真实边界是：**没有 SFT，但有模板和规则奖励；不是从零开始，而是在强基座上做策略优化。** 模板规定了输出的结构，奖励规定了什么算对；这两者就是 R1-Zero 的全部先验。

![R1-Zero 的训练配方](images/fig02-r1zero.png)

*图 2：R1-Zero 只给结构和奖励。左边是极简模板，中间是准确率 + 格式两类规则奖励，右边是 AIME 从 15.6 到 71.0 的曲线；底部的 aha moment 是中间 checkpoint 的一个例子。*

## 04 | R1-Zero 的结果：15.6 → 71.0

论文的 Figure 2 给了 R1-Zero 在 AIME 2024 上的训练曲线：随着 RL 推进，平均 pass@1 从 15.6% 稳步涨到 71.0%。每个问题采样 16 个响应来估计，曲线整体上行，论文的描述是 steady and consistent enhancement。

Table 2 把 R1-Zero 和 o1-mini、o1-0912 放在一起：

| 模型 | AIME p@1 | AIME c@64 | MATH-500 | GPQA | LCB | CF rating |
|---|---|---|---|---|---|---|
| o1-mini | 63.6 | 80.0 | 90.0 | 60.0 | 53.8 | 1,820 |
| o1-0912 | 74.4 | 83.3 | 94.8 | 77.3 | 63.4 | 1,843 |
| R1-Zero | 71.0 | 86.7 | 95.9 | 73.3 | 50.0 | 1,444 |

*Figure 2 的 AIME 曲线用 16 个响应估计；Table 2 的评测细节以论文为准。p@1 = Pass@1；c@64 = cons@64；GPQA = GPQA Diamond；LCB = LiveCodeBench；CF = Codeforces。*

这张表要分三组读。

第一组，**AIME 和 MATH-500**。R1-Zero 的 pass@1 是 71.0，低于 o1-0912 的 74.4，高于 o1-mini 的 63.6；cons@64 是 86.7，高于 o1-0912 的 83.3 和 o1-mini 的 80.0。论文在引言里说 R1-Zero“matching the performance of OpenAI-o1-0912”；严格看表，pass@1 还差 3.4 分，多数投票后反超 3.4 分。MATH-500 的 95.9 高于两个 o1 模型，是这张表里最强的格子。

第二组，**GPQA Diamond 和 LiveCodeBench**。GPQA 73.3，高于 o1-mini 的 60.0，低于 o1-0912 的 77.3；LiveCodeBench 50.0，低于 o1-mini 的 53.8 和 o1-0912 的 63.4。也就是说，纯 RL 在研究生级科学题上已经接近 o1-0912，在竞赛代码上还没有。

第三组，**Codeforces**。R1-Zero 只有 1,444 分，远低于 o1-mini 的 1,820 和 o1-0912 的 1,843。这是 R1-Zero 最明显的短板：AIME 的数学推理被激励出来了，但代码竞赛没有同步跟上。

| 能力 | R1-Zero | o1-mini | o1-0912 | 读法 |
|---|---|---|---|---|
| AIME pass@1 | 71.0 | 63.6 | 74.4 | 高于 mini，略低于 0912 |
| AIME cons@64 | 86.7 | 80.0 | 83.3 | 多数投票后超过两者 |
| MATH-500 | 95.9 | 90.0 | 94.8 | 最强格子 |
| GPQA Diamond | 73.3 | 60.0 | 77.3 | 高于 mini，低于 0912 |
| LiveCodeBench | 50.0 | 53.8 | 63.4 | 低于两者 |
| Codeforces rating | 1,444 | 1,820 | 1,843 | 明显短板 |

*这张表说明：纯 RL 的迁移不均匀。数学先被激励出来，代码竞赛没有同步跟上。*

R1 后来把 Codeforces 拉到 2,029 分，比 R1-Zero 高 585 分。这个提升不能全归给“更多 RL”：R1 多了冷启动、拒绝采样 SFT 和全场景 RL，还多了非推理数据。论文没有做逐段消融，所以只能看方向，不能把 585 分拆到具体哪一段。

## 05 | 自我进化：思考时间变长

R1-Zero 训练过程中另一个稳定的现象，是**思考时间变长**。论文的 Figure 3 画了训练集上的平均 response length：随着 RL 推进，模型生成的推理 token 从几百涨到几千。这个变化不是外部调整出来的，而是模型自己在训练中学会的。

论文的观察是：R1-Zero 自然地学会用更多的 test-time compute 来解决越来越复杂的推理任务。计算量从几百个 reasoning token 扩展到几千个，模型可以在更深的层次上探索和精炼思路。

伴随长度增长的，是两种自发行为：

- **反思**：模型会回头看自己前面的步骤，重新评估；
- **探索替代解法**：一条路走不通时，模型会尝试另一种思路。

这些行为不是显式编程的，也不是 prompt 要求的。模板只说了“先想再答”，没有说“要反思”或“要换方法”；它们是模型在与 RL 环境交互中自己长出来的。

| 现象 | 论文证据 | 说明 | 不证明 |
|---|---|---|---|
| 响应变长 | Figure 3：训练集平均长度持续上升 | 模型学会分配更多 test-time compute | 不代表越长越好，也不代表所有题都需要长 CoT |
| 反思 | §2.2.4：revisit and reevaluate previous steps | RL 找到的一种回退策略 | 没有频率、正确率相关性、最终模型保留率的统计 |
| 替代解法 | §2.2.4：exploration of alternative approaches | 搜索行为变丰富 | 没有和准确率做因果归因 |

*“自我进化”是论文的修辞；机制上是策略优化，不是模型在训练之外自我修改。*

这里有一个常见误读：以为格式奖励在鼓励模型写更长。格式奖励只要求 `<think>` 标签，不要求长度；长度增长是准确率奖励下的自发行为。一个合理的解释是：在数学题上，更长的 CoT 平均更容易做对，模型于是学会了多花 token。论文没有把长度作为奖励，也没有给“长度 vs 正确率”的曲线，所以这仍然是相关性观察，不是严格的因果证明。

## 06 | Aha moment：模型自己说“等等，让我重来”

论文最出圈的片段，是 Table 3 里的“aha moment”。在一个中间 checkpoint 上，模型解一道嵌套根号的数学题，先平方、整理、再平方，走到一半突然写道：

> Wait, wait. Wait. That's an aha moment I can flag here. Let's reevaluate this step-by-step...

翻译过来是：“等等，等等。等等。这是一个我可以标记的 aha moment。让我们一步步重新评估……”

论文的点评是：模型学会了用拟人化的语气重新思考；它把更多思考时间分配给这个问题，重新评估最初的做法。这不仅是模型的 aha moment，也是观察它的研究者的 aha moment。

这个片段可以有三层读法：

| 读法 | 主张 | 证据 | 风险 |
|---|---|---|---|
| 浪漫读法 | 模型“顿悟”了，出现了类似人类的元认知 | 一句拟人化的自白 | 把语言现象当成机制 |
| 机制读法 | 模型学会了在不确定时回退、重新分配思考时间 | 行为上确实重新评估了步骤 | 没有频率、正确率、泛化性的统计 |
| 经验读法 | 这是从中间 checkpoint 挑出来的一个例子 | Table 3 的原文 | 不能代表最终 R1，也不能代表平均行为 |

*三种读法可以并存，但不能互相替代。*

它真正说明的是：**只给结构和奖励，不给内容示范，RL 也能发现“回头看”这种行为。** 这比“模型有意识”更可靠，也更有用：它意味着推理策略可以从优化目标里长出来，而不是必须由人写成 prompt。

它不说明的是：模型有意识、有元认知，或者这种行为一定可靠。论文没有给 aha moment 的出现频率、与最终答案正确率的相关性、在最终 R1 中是否保留。它是一个很好的叙事，但不是一个可复现的指标。读这篇论文时，最好把它放在“现象展示”而不是“机制证明”的位置。

## 07 | R1-Zero 的两个毛病：可读性与语言混杂

R1-Zero 的推理能力很强，但它不是一个好用的模型。论文自己列了两个问题：

- **可读性差**：输出可能混合多种语言，缺少 markdown 格式，答案不突出，读起来费劲；
- **语言混杂**：RL prompt 涉及多种语言时，CoT 会在语言之间跳来跳去。

原因不复杂：纯 RL 只优化准确率和格式，没有“人类可读”的激励。模型没有动力写一个干净的总结，也没有动力保持单一语言；它只需要把答案做对，再套上 `<think>` 标签。

| 问题 | 表现 | 原因 | R1 的修法 |
|---|---|---|---|
| 可读性差 | 混合语言、缺 markdown、答案不突出 | 奖励只看对错和标签，不看可读性 | 冷启动数据 + 末尾 summary + 过滤不可读样本 |
| 语言混杂 | CoT 在多语言间跳转 | 多语言 prompt + 没有语言约束 | 语言一致性奖励：目标语言词占比 |
| 不适合直接产品化 | 用户看不懂推理过程 | R1-Zero 是实验产物 | 四段式流水线，最后做全场景 RL |

*这两个毛病直接引出了 R1 的冷启动和语言一致性奖励。*

这也是理解 R1 的关键：R1 不是为了“比 R1-Zero 更纯”，而是为了“把 R1-Zero 的能力做成可用模型”。纯 RL 证明了能力可以被激励；冷启动、拒绝采样和偏好奖励负责把能力包装成产品。

## 08 | R1 的四段式流水线

R1 的训练分四段。论文的贡献里写得很清楚：两个 RL 阶段，两个 SFT 阶段。四段的分工如下：

| 阶段 | 起点 | 数据 | 奖励 / 目标 | 产出 | 作用 |
|---|---|---|---|---|---|
| 1. 冷启动 SFT | V3-Base | 几千条长 CoT | 监督学习 | 初始策略 | 稳定起点、定格式 |
| 2. 推理 RL | 冷启动模型 | 推理 prompt | 规则准确率 + 语言一致性 | 推理检查点 | 数学/代码/科学/逻辑 |
| 3. 拒绝采样 SFT | V3-Base 重训 | 600k + 200k = 800k | 监督学习，2 轮 | 新 SFT 检查点 | 轨迹变监督数据、补通用能力 |
| 4. 全场景 RL | 新 SFT 检查点 | 推理 + 通用 prompt | 规则 + 偏好奖励 | R1 | 有用/无害/推理精修 |

![R1 的四段式流水线](images/fig03-pipeline.png)

*图 3：R1 的四段式流水线。两次 SFT + 两次 RL；第三段从 V3-Base 重新开始，不是接着第二段的 RL checkpoint 往下训。*

这里有一个非常容易被忽略的细节：**第三段不是继续训练第二段的 RL checkpoint，而是用这个 checkpoint 生成 800k 数据，重新 fine-tune V3-Base。** 也就是说，RL checkpoint 在这里的角色是“数据生成器”，不是“初始化”。论文没有解释这个选择的原因；一个合理的解读是：

- 如果接着 RL checkpoint 做 SFT，模型会继承 RL 阶段的分布偏移和格式问题；
- 重新从 V3-Base 开始，等于把 RL 探索出的正确轨迹当成新的监督数据，让模型在干净的基础上重新学一遍；
- 同时，800k 数据里还有 200k 非推理数据，用来补回 V3 的写作、事实 QA、自我认知、翻译等通用能力。

两次 SFT 的分工也不同：第一次只有几千条，教的是格式和可读性；第二次有 80 万条，教的是推理轨迹和通用能力。第一次是“种子”，第二次是“主粮”。

## 09 | 冷启动：几千条长 CoT 买到了什么

冷启动的数据量是“几千条”（thousands），相比后面的 800k 只是零头。它的作用不是教模型推理，而是把 RL 的起点稳住、把输出格式定下来。

论文给了四种数据来源：

| 来源 | 做法 | 作用 | 边界 |
|---|---|---|---|
| Few-shot 长 CoT | 用一条长 CoT 作为示例提示模型 | 快速得到长推理格式 | 依赖示例质量，可能千篇一律 |
| 直接提示生成 | 要求模型给出详细答案，包含反思和验证 | 多样性更好 | 可能生成不可读的内容 |
| 收集 R1-Zero 输出 | 把 R1-Zero 的输出整理成可读格式 | 保留 RL 阶段的行为 | 需要后处理和筛选 |
| 人工后处理 | 标注员精修结果 | 可读性、摘要质量 | 规模小，成本高 |

*冷启动的数据量没有精确数字；论文只说“几千条”。*

冷启动的两个好处，论文写得很明确：

- **可读性**：R1-Zero 的输出经常不适合阅读；冷启动数据设计了一个可读的 pattern，每条回答末尾带一个 summary，并过滤掉不友好的样本。输出格式是：特殊 token、推理过程、特殊 token、summary。推理过程是 CoT，summary 用来概括推理结果；
- **潜力**：用人类先验设计冷启动 pattern，效果比 R1-Zero 更好；论文认为 iterative training 是推理模型更好的路线。

这里的“人类先验”不是教模型怎么解题，而是教它怎么组织输出：先推理，再总结；语言要统一；格式要干净。解题策略仍然留给 RL。这个区分很重要：冷启动不是把人类的推理过程灌进去，而是把“可读的输出结构”灌进去。

冷启动数据的难点不在数量，而在质量：既要长 CoT，又要可读、语言统一、有 summary；论文用人工后处理和过滤来保证。几千条看起来少，但每一条都要符合格式，成本不低。论文没有给冷启动 vs 无冷启动的单变量消融，也没有给几千条的具体数字、筛选标准、人工标注比例。所以“冷启动带来更好的效果”是一个整体观察，不是严格的因果拆解。

## 10 | 推理 RL：语言一致性奖励的取舍

冷启动之后，R1 做和 R1-Zero 一样的大规模 RL，重点放在推理密集型任务：编程、数学、科学、逻辑。这些任务的共同点是问题定义清晰、答案可验证，适合规则奖励。

但 R1 多了一个奖励：**语言一致性奖励**。原因是，RL prompt 涉及多种语言时，CoT 经常出现语言混杂。语言一致性奖励的计算方式是：CoT 中目标语言词所占的比例。论文把这个奖励和准确率奖励**直接相加**，作为最终奖励。

| 奖励 | 信号 | 作用 | 代价 |
|---|---|---|---|
| 准确率 | 答案对错 | 提升推理正确率 | 只适用于可验证任务 |
| 语言一致性 | 目标语言词在 CoT 中的占比 | 减少语言混杂，提升可读性 | 论文说会带来轻微的性能下降 |
| 最终奖励 | 两者直接相加 | 兼顾正确率与可读性 | 权重没有给，掉点没有量化 |

*语言一致性是 R1 里第一次引入“人类偏好”的奖励，但它只管语言，不管内容。*

这是一个典型的工程取舍：用一点准确率换可读性。论文的 ablation 说这种对齐会导致 slight degradation，但没有给具体掉多少分，也没有给分语言的结果。它只告诉我们方向：**可读性不是免费的。**

另一个值得注意的点是“直接相加”。准确率是 0/1，语言一致性是一个比例，两者量纲不同；直接相加意味着语言一致性奖励的权重实际上由它的数值范围决定。论文没有给权重，也没有给敏感性分析。这是复现时的一个空白。

## 11 | 拒绝采样与 SFT：60 万 + 20 万 = 80 万

推理 RL 收敛后，R1 用这个 checkpoint 做拒绝采样，生成下一轮 SFT 数据。这一步是把 RL 的“探索”变成 SFT 的“示范”。

**推理数据（约 600k）：**

- 对每个 prompt 采样多个响应，只保留正确的；
- 过滤掉混合语言、长段落、代码块的 CoT；
- 部分数据用生成式奖励模型判断：把 ground truth 和模型预测一起喂给 DeepSeek-V3，让它判断；
- 最终收集约 60 万条推理相关样本。

**非推理数据（约 200k）：**

- 写作、事实 QA、自我认知、翻译等；
- 沿用 DeepSeek-V3 的 SFT 数据管线，复用部分数据；
- 对某些任务，调用 DeepSeek-V3 生成一个潜在的 CoT，再回答；
- 对“hello”这类简单查询，不加 CoT；
- 最终收集约 20 万条非推理样本。

| 数据类型 | 规模 | 来源 | 过滤 | 目的 |
|---|---|---|---|---|
| 推理数据 | 约 600k | RL checkpoint 拒绝采样；部分用 DeepSeek-V3 判断 | 混合语言、长段落、代码块 | 推理能力 |
| 非推理数据 | 约 200k | V3 SFT 数据；部分用 V3 生成 CoT | 简单查询不加 CoT | 写作、事实 QA、自我认知、翻译 |
| 合计 | 约 800k | 在 V3-Base 上训练 2 epochs | - | R1 的 SFT 种子，也是蒸馏数据 |

*同一批 800k 数据，既用于 R1 的第三段 SFT，也用于六个蒸馏模型。*

这一步的关键是**拒绝采样**：它不是让模型“自我反思”，而是用规则或模型判断哪些轨迹是对的，只把对的留下来。这样，RL 阶段探索出的正确轨迹就被固化成了监督数据；模型不需要在 SFT 阶段重新探索，只需要学会模仿自己（或教师）做对的那条路。

拒绝采样的本质是“用验证器做数据筛选”。它把 RL 阶段的高方差探索，变成 SFT 阶段的低方差示范；代价是需要对每个 prompt 采多条，推理成本高。论文没有给每个 prompt 采样多少条、接受率是多少、生成式奖励模型的判断准确率是多少。这些细节决定了 600k 数据的质量，也是复现时最贵的部分。

另一个关键点是：**这 800k 数据在 V3-Base 上训练 2 epochs。** 不是从 RL checkpoint 继续，而是重新开始。这个选择让 R1 的 SFT 阶段更像“用 RL 生成的数据做一次新的指令微调”，而不是“在 RL 模型上做一次补课”。

## 12 | 全场景 RL：helpfulness 只看 summary，harmlessness 看全程

第三段 SFT 之后，R1 做第二次 RL，目标是提升有用性（helpfulness）和无害性（harmlessness），同时继续精修推理。奖励信号分两类：

- **推理数据**：沿用 R1-Zero 的规则奖励，覆盖数学、代码、逻辑；
- **通用数据**：用奖励模型捕捉人类偏好；沿用 DeepSeek-V3 的 preference pairs 和 prompt 分布。

这里有两个精细的设计：

- **Helpfulness 只看最终 summary**：评估的是回答对用户有没有用、相不相关，尽量不干扰底层的推理过程；
- **Harmlessness 看整个 response**：包括推理过程和 summary，识别并缓解生成过程中可能出现的风险、偏见或有害内容。

| 目标 | 奖励来源 | 评估范围 | 理由 | 代价 |
|---|---|---|---|---|
| 推理 | 规则准确率 | 最终答案 | 数学、代码、逻辑可验证 | 只覆盖可验证域 |
| 有用性 | 偏好奖励模型 | 只看最终 summary | 不干扰推理链 | summary 质量依赖奖励模型 |
| 无害性 | 偏好奖励模型 | 全程（推理 + summary） | 安全覆盖完整输出 | 可能过度拒绝 |

*这是 R1 从“推理引擎”变成“聊天助手”的一步。*

为什么要区分 summary 和全程？因为推理链和最终回答的服务对象不同。推理链的目标是“做对”，不应该被“写得讨喜”扭曲；最终回答的目标是“对用户有用”，可以用偏好奖励优化；安全则必须覆盖整个输出，包括推理过程，因为推理过程也可能生成有害内容。

这一步也带来了对齐税。论文在 C-SimpleQA 上给了一个具体例子：R1 的 63.7 低于 V3 的 68.0，主要原因是安全 RL 之后模型倾向于拒绝回答某些查询；论文说，如果没有安全 RL，R1 在这项上可以超过 70%。这是“有用性/无害性”取舍的一个可量化代价。

## 13 | 蒸馏：小模型也能推理

R1 的最后一块，是蒸馏。论文用 R1 整理的 800k 样本，直接 fine-tune 六个开源稠密模型：

- Qwen2.5-Math-1.5B；
- Qwen2.5-Math-7B；
- Qwen2.5-14B；
- Qwen2.5-32B；
- Llama-3.1-8B；
- Llama-3.3-70B-Instruct。

注意基座的搭配：1.5B 和 7B 用的是 Qwen2.5-Math，14B 和 32B 用的是 Qwen2.5，8B 和 70B 用的是 Llama 3.1/3.3。论文说选 Llama-3.3 而不是 3.1 做 70B，是因为它的推理能力略好。

蒸馏**只做 SFT，不做 RL**。论文说，给蒸馏模型加 RL 还能显著提升，但这一轮的目标是证明蒸馏有效，RL 阶段留给社区探索。

Table 5 是蒸馏模型的主结果：

| 模型 | AIME p@1 | AIME c@64 | MATH-500 | GPQA | LCB | CF rating |
|---|---|---|---|---|---|---|
| GPT-4o | 9.3 | 13.4 | 74.6 | 49.9 | 32.9 | 759 |
| Claude-3.5 | 16.0 | 26.7 | 78.3 | 65.0 | 38.9 | 717 |
| o1-mini | 63.6 | 80.0 | 90.0 | 60.0 | 53.8 | 1,820 |
| QwQ-32B | 50.0 | 60.0 | 90.6 | 54.5 | 41.9 | 1,316 |
| Qwen-1.5B | 28.9 | 52.7 | 83.9 | 33.8 | 16.9 | 954 |
| Qwen-7B | 55.5 | 83.3 | 92.8 | 49.1 | 37.6 | 1,189 |
| Qwen-14B | 69.7 | 80.0 | 93.9 | 59.1 | 53.1 | 1,481 |
| Qwen-32B | 72.6 | 83.3 | 94.3 | 62.1 | 57.2 | 1,691 |
| Llama-8B | 50.4 | 80.0 | 89.1 | 49.0 | 39.6 | 1,205 |
| Llama-70B | 70.0 | 86.7 | 94.5 | 65.2 | 57.5 | 1,633 |

*Table 5；Qwen-1.5B 到 Qwen-32B、Llama-8B 与 Llama-70B 是 R1 蒸馏模型；Claude-3.5 是 Claude-3.5-Sonnet-1022；p@1 = Pass@1；c@64 = cons@64；GPQA = GPQA Diamond；LCB = LiveCodeBench；CF = Codeforces rating。*

这张表的读法，可以按“论文的 claim”和“表格的实际情况”分开看。

论文的 claim 是：

- 1.5B 在数学基准上超过 GPT-4o 和 Claude-3.5-Sonnet；
- 7B 全面超过 GPT-4o；
- 14B 在所有指标上超过 QwQ-32B-Preview；
- 32B 和 70B 在多数基准上显著超过 o1-mini。

表格的实际情况：

- **1.5B**：AIME 28.9 vs GPT-4o 9.3、Claude 16.0；MATH 83.9 vs 74.6、78.3。数学确实超过，但 GPQA 33.8、LiveCodeBench 16.9、Codeforces 954 都弱，不能读成“全面超过”；
- **7B**：AIME 55.5、MATH 92.8、LiveCodeBench 37.6、Codeforces 1,189 都高于 GPT-4o；但 GPQA 49.1 略低于 GPT-4o 的 49.9。所以“全面超过”在 GPQA 上差 0.8 分，严格说不是全面；
- **14B**：AIME 69.7、MATH 93.9、GPQA 59.1、LiveCodeBench 53.1、Codeforces 1,481，确实全面超过 QwQ-32B-Preview 的 50.0 / 90.6 / 54.5 / 41.9 / 1,316；
- **32B**：AIME 72.6、MATH 94.3、GPQA 62.1、LiveCodeBench 57.2 都高于 o1-mini 的 63.6 / 90.0 / 60.0 / 53.8；但 Codeforces 1,691 低于 o1-mini 的 1,820。所以是“多数超过”，不是“全部”；
- **70B**：AIME 70.0、MATH 94.5、GPQA 65.2、LiveCodeBench 57.5 都高于 o1-mini；Codeforces 1,633 低于 1,820。同样是“多数超过”。

还有一个反直觉的格子：**32B Qwen 蒸馏在 AIME 和 Codeforces 上高于 70B Llama 蒸馏**（72.6 vs 70.0；1,691 vs 1,633），但 70B 的 GPQA 更高（65.2 vs 62.1），MATH 基本打平（94.5 vs 94.3）。这说明“更大”不总是更好：基座家族、数据配比、蒸馏数据的匹配度都会影响结果。

蒸馏的强项和弱项也很清楚：

- **强项是数学**：1.5B 就能到 AIME 28.9、MATH 83.9；14B 就能到 69.7 / 93.9；
- **弱项是代码和研究生级科学**：32B 的 LiveCodeBench 57.2、Codeforces 1,691、GPQA 62.1，都明显低于教师 R1 的 65.9 / 2,029 / 71.5；
- **越小越偏科**：1.5B 的数学很强，但 GPQA 33.8、LiveCodeBench 16.9，说明蒸馏主要传递了数学推理的模式，没有传递通用的知识和工程能力。

## 14 | 蒸馏 vs RL：32B 上的对照

蒸馏看起来很强，但有一个关键问题：**如果不蒸馏，直接在小模型上做大规模 RL，能不能达到同样的效果？**

论文在 Qwen-32B-Base 上做了对照：用数学、代码、STEM 数据做大规模 RL，训练超过 10K 步，得到 DeepSeek-R1-Zero-Qwen-32B。然后和 R1-Distill-Qwen-32B 比：

| 模型 | AIME p@1 | AIME c@64 | MATH-500 | GPQA | LCB |
|---|---|---|---|---|---|
| QwQ-32B | 50.0 | 60.0 | 90.6 | 54.5 | 41.9 |
| R1-Zero-Qwen-32B（RL） | 47.0 | 60.0 | 91.6 | 55.0 | 40.2 |
| R1-Distill-Qwen-32B（SFT） | 72.6 | 83.3 | 94.3 | 62.1 | 57.2 |

*Table 6；纯 RL 的起点是 Qwen-32B-Base，训练超过 10K 步；p@1 = Pass@1；c@64 = cons@64；GPQA = GPQA Diamond；LCB = LiveCodeBench。*

蒸馏在五项上全面胜出：

- AIME：72.6 vs 47.0，高 25.6 分；
- MATH-500：94.3 vs 91.6，高 2.7；
- GPQA：62.1 vs 55.0，高 7.1；
- LiveCodeBench：57.2 vs 40.2，高 17.0；
- cons@64：83.3 vs 60.0，高 23.3。

这个对照的结论，论文写得很平衡：

1. **把更强的模型蒸馏到小模型，效果很好**；小模型自己做大规模 RL，需要巨大的算力，而且可能还达不到蒸馏的效果；
2. **蒸馏经济、有效，但要推进智能边界，仍然需要更强的基座和更大规模的 RL。**

换句话说：蒸馏买的是“教师已经探索出的推理模式”，不是“小模型自己 RL 的能力”。它便宜、有效，但天花板是教师。32B 蒸馏的 72.6 仍然低于 R1 的 79.8，差距 7.2 分；在代码上差距更大（57.2 vs 65.9，1,691 vs 2,029）。

这个对照也有边界：它只测了 32B、只用了 Qwen-32B-Base、只用了这一套 RL 配方。它不能证明“蒸馏永远比 RL 好”，只能证明“在这个规模、这套配方下，蒸馏更划算”。论文自己也说，给蒸馏模型加 RL 还能涨，只是这一轮没有报告。

![蒸馏的杠杆](images/fig04-distill.png)

*图 4：左边是 32B 上的蒸馏 vs 纯 RL；右边是六个蒸馏模型的 AIME 成绩。蒸馏在 32B 上全面胜出，但教师 R1 仍然更高；1.5B 的 28.9 已经超过 GPT-4o 的 9.3。*

## 15 | 评测：Table 4 里的六个模型

R1 的主评测在 Table 4，对手是 Claude-3.5-Sonnet-1022、GPT-4o-0513、DeepSeek-V3、o1-mini、o1-1217。评测设置有几个要点：

- 所有模型最大生成 32,768 token；
- 需要采样的基准，温度 0.6、top-p 0.95，每个查询生成 64 个响应来估计 pass@1；
- MMLU、DROP、GPQA、SimpleQA 用 simple-evals 的 prompt；
- MMLU-Redux 用 Zero-Eval 的零样本格式；MMLU-Pro、C-Eval、CLUE-WSC 从 few-shot 改成 zero-shot，因为 few-shot 里的 CoT 可能伤害 R1；
- 开放式评测用 GPT-4-Turbo-1106 当评委，只把最终 summary 喂给评委，避免长度偏置；
- o1-1217 的分数来自官方报告，因为在中国大陆访问 API 困难。

先看知识与语言：

| 基准 | C-3.5 | GPT-4o | V3 | o1-mini | o1-1217 | R1 |
|---|---|---|---|---|---|---|
| MMLU | 88.3 | 87.2 | 88.5 | 85.2 | 91.8 | 90.8 |
| MMLU-Redux | 88.9 | 88.0 | 89.1 | 86.7 | - | 92.9 |
| MMLU-Pro | 78.0 | 72.6 | 75.9 | 80.3 | - | 84.0 |
| DROP | 88.3 | 83.7 | 91.6 | 83.9 | 90.2 | 92.2 |
| IF-Eval | 86.5 | 84.3 | 86.1 | 84.8 | - | 83.3 |
| GPQA Diamond | 65.0 | 49.9 | 59.1 | 60.0 | 75.7 | 71.5 |
| SimpleQA | 28.4 | 38.2 | 24.9 | 7.0 | 47.0 | 30.1 |
| FRAMES | 72.5 | 80.5 | 73.3 | 76.9 | - | 82.5 |
| AlpacaEval 2.0 | 52.0 | 51.1 | 70.0 | 57.8 | - | 87.6 |
| ArenaHard | 85.2 | 80.4 | 85.5 | 92.0 | - | 92.3 |
| CLUEWSC | 85.4 | 87.9 | 90.9 | 89.9 | - | 92.8 |
| C-Eval | 76.7 | 76.0 | 86.5 | 68.9 | - | 91.8 |
| C-SimpleQA | 55.4 | 58.7 | 68.0 | 40.3 | - | 63.7 |

*Table 4 的英语与中文部分；Claude 是 Claude-3.5-Sonnet-1022，GPT-4o 是 0513。*

再看代码：

| 基准 | C-3.5 | GPT-4o | V3 | o1-mini | o1-1217 | R1 |
|---|---|---|---|---|---|---|
| LiveCodeBench | 38.9 | 32.9 | 36.2 | 53.8 | 63.4 | 65.9 |
| Codeforces 百分位 | 20.3 | 23.6 | 58.7 | 93.4 | 96.6 | 96.3 |
| Codeforces Rating | 717 | 759 | 1,134 | 1,820 | 2,061 | 2,029 |
| SWE Verified | 50.8 | 38.8 | 42.0 | 41.6 | 48.9 | 49.2 |
| Aider-Polyglot | 45.3 | 16.0 | 49.6 | 32.9 | 61.7 | 53.3 |

*Table 4 的代码部分；SWE 是 Resolved，Aider 是 Accuracy。*

最后看数学：

| 基准 | C-3.5 | GPT-4o | V3 | o1-mini | o1-1217 | R1 |
|---|---|---|---|---|---|---|
| AIME 2024 | 16.0 | 9.3 | 39.2 | 63.6 | 79.2 | 79.8 |
| MATH-500 | 78.3 | 74.6 | 90.2 | 90.0 | 96.4 | 97.3 |
| CNMO 2024 | 13.1 | 10.8 | 43.2 | 67.6 | - | 78.8 |

*Table 4 的数学部分；CNMO 是中国数学奥林匹克。*

这些表可以按五组读。

**第一组，R1 vs V3。** 数学和代码竞赛的提升最大：AIME 39.2 → 79.8（+40.6），MATH-500 90.2 → 97.3（+7.1），Codeforces 百分位 58.7 → 96.3（+37.6），Rating 1,134 → 2,029（+895），LiveCodeBench 36.2 → 65.9（+29.7），GPQA 59.1 → 71.5（+12.4），MMLU 88.5 → 90.8（+2.3），MMLU-Pro 75.9 → 84.0（+8.1）。通用能力也有提升：DROP 91.6 → 92.2，FRAMES 73.3 → 82.5，AlpacaEval 70.0 → 87.6，ArenaHard 85.5 → 92.3。下降的格子是 IF-Eval 86.1 → 83.3（-2.8）和 C-SimpleQA 68.0 → 63.7（-4.3）；后者是安全 RL 的拒绝行为导致的。

**第二组，R1 vs o1-1217。** 数学同档或略高：AIME 79.8 vs 79.2（+0.6），MATH-500 97.3 vs 96.4（+0.9）。代码竞赛接近：LiveCodeBench 65.9 vs 63.4（+2.5），Codeforces 百分位 96.3 vs 96.6（-0.3），Rating 2,029 vs 2,061（-32）。SWE 49.2 vs 48.9（+0.3），基本打平。差距在知识、事实和工程：GPQA 71.5 vs 75.7（-4.2），MMLU 90.8 vs 91.8（-1.0），SimpleQA 30.1 vs 47.0（-16.9），Aider 53.3 vs 61.7（-8.4）。所以“与 o1-1217 同档”要加限定：**数学和代码竞赛同档，知识和工程仍有差距。**

**第三组，R1 vs Claude/GPT-4o。** 推理上 R1 大幅领先：AIME 79.8 vs 16.0/9.3，MATH 97.3 vs 78.3/74.6，GPQA 71.5 vs 65.0/49.9，LiveCodeBench 65.9 vs 38.9/32.9。但事实知识不如 GPT-4o：SimpleQA 30.1 vs 38.2；IF-Eval 83.3 低于 Claude 的 86.5；SWE 49.2 低于 Claude 的 50.8；Aider 53.3 高于 Claude 的 45.3，但低于 o1 的 61.7。所以 R1 不是“全面超过闭源”，它是“推理强、事实和工程有短板”。

**第四组，中文。** C-Eval 91.8、CLUEWSC 92.8 都是表内最高；C-SimpleQA 63.7 高于 GPT-4o 的 58.7 和 Claude 的 55.4，但低于 V3 的 68.0。论文把后者归因于安全 RL 的拒绝；没有安全 RL 时可以超过 70%。

**第五组，开放式对话。** AlpacaEval 2.0 87.6、ArenaHard 92.3，都是表内最高（o1-1217 未报告这两项）。论文还给了 summary 长度：ArenaHard 平均 689 token，AlpacaEval 平均 2,218 字符；长度并不夸张，说明分数不是靠“写更长”刷出来的。

| 基准 | V3 | R1 | Δ vs V3 | o1-1217 | Δ vs o1 |
|---|---|---|---|---|---|
| AIME 2024 | 39.2 | 79.8 | +40.6 | 79.2 | +0.6 |
| MATH-500 | 90.2 | 97.3 | +7.1 | 96.4 | +0.9 |
| Codeforces 百分位 | 58.7 | 96.3 | +37.6 | 96.6 | -0.3 |
| LiveCodeBench | 36.2 | 65.9 | +29.7 | 63.4 | +2.5 |
| GPQA Diamond | 59.1 | 71.5 | +12.4 | 75.7 | -4.2 |
| MMLU | 88.5 | 90.8 | +2.3 | 91.8 | -1.0 |
| SimpleQA | 24.9 | 30.1 | +5.2 | 47.0 | -16.9 |
| SWE Verified | 42.0 | 49.2 | +7.2 | 48.9 | +0.3 |
| Aider-Polyglot | 49.6 | 53.3 | +3.7 | 61.7 | -8.4 |
| IF-Eval | 86.1 | 83.3 | -2.8 | - | - |
| C-SimpleQA | 68.0 | 63.7 | -4.3 | - | - |

*Δ 是百分点差；Codeforces 百分位、AIME、MATH 等都是百分点。*

评测的边界也要说清楚：

- **o1-1217 的分数来自官方报告，不是同一套评测重跑**；prompt、采样、解析规则都可能不同；
- **64 个响应估计 pass@1**：这是多次采样的平均，不是单次贪心解码；单次部署的表现可能更低，也可能更不稳定；
- **GPT-4-Turbo-1106 当评委**：开放式评测有评委偏好；AlpacaEval 用了 length-controlled，ArenaHard 没有；
- **32,768 token 上限**：长 CoT 可能被截断；论文没有给截断率；
- **prompt 敏感**：论文自己说 few-shot 会掉点，建议 zero-shot；MMLU-Pro、C-Eval、CLUE-WSC 都改成了 zero-shot；
- **基准污染**：LiveCodeBench 是 2024-08 到 2025-01 的新题，污染风险低；MATH-500 更老，论文没有讨论污染。

## 16 | 失败的尝试：PRM 与 MCTS

R1 报告里有一节“Unsuccessful Attempts”，专门讲他们试过但没走通的路。这在这类技术报告里不多见，值得单独拆。

**过程奖励模型（PRM）。** PRM 的想法是给推理的每一步打分，引导模型走向更好的解法。论文说它在实践中有三个限制：

- 在通用推理里，很难明确划分“一个细粒度的步骤”；
- 判断当前中间步骤是对是错很难；模型自动标注效果不理想，人工标注又无法扩展；
- 一旦引入基于模型的 PRM，就不可避免会 reward hacking；重新训练奖励模型需要额外资源，还会让流水线复杂化。

论文的结论是：PRM 在 top-N 重排、引导搜索这类场景还有用，但在大规模 RL 里，它的收益相对于额外计算开销有限。

**蒙特卡洛树搜索（MCTS）。** 受 AlphaGo/AlphaZero 启发，论文试过把答案拆成更小的部分，让模型系统地探索解空间；他们让模型生成对应推理步骤的多个标签，用预训练价值模型引导 MCTS 找答案，再用问答对训练 actor 和价值模型，迭代改进。但放大训练时遇到两个问题：

- 与棋类不同，token 生成的搜索空间指数级更大；给每个节点设最大扩展上限，又容易让模型卡在局部最优；
- 价值模型直接影响生成质量；训练一个细粒度的价值模型本身很难，迭代自我提升更难。

论文的结论是：MCTS 配合预训练价值模型可以在推理时提升性能，但靠自我搜索迭代提升模型能力，仍然是一个大挑战。

| 方法 | 想法 | 失败模式 | 仍可能有用的地方 |
|---|---|---|---|
| PRM | 给推理步骤打分，引导过程 | 步骤难定义；中间步骤对错难判；模型 PRM 易 reward hacking；重训成本高 | top-N 重排、引导搜索 |
| MCTS | 把答案拆成步骤，树搜索 + 价值模型 | token 搜索空间指数大；扩展上限导致局部最优；价值模型难训；自搜索迭代难 | 推理时配合预训练价值模型 |

*“失败”是在这套大规模 RL 流水线里的投入产出判断，不是对这些方法的普遍否定。*

这一节的价值在于，它解释了 R1 为什么选择“规则奖励 + 大规模 RL”而不是“PRM/MCTS + 搜索”：不是那些方法不优雅，而是它们在当前规模下不够划算。PRM 和 MCTS 都需要额外的模型、额外的标注或额外的搜索，而规则奖励只需要一个验证器。这个取舍和 R1 的整体哲学一致：**用最简单的信号，换最大的规模。**

## 17 | 局限与没回答的问题

论文自己列了四条局限：

- **通用能力**：在函数调用、多轮对话、复杂角色扮演、JSON 输出等任务上，R1 还不如 V3；未来要用长 CoT 提升这些能力；
- **语言混杂**：R1 主要针对中英文优化；处理其他语言时，可能用英文推理和回答；
- **Prompt 敏感**：R1 对 prompt 很敏感，few-shot 会持续掉点；建议用户直接描述问题、指定输出格式，用 zero-shot；
- **软件工程**：评测时间太长，影响 RL 效率，所以大规模 RL 没有广泛用于软件工程任务；R1 在 SWE 基准上没有比 V3 提升很多；未来要用拒绝采样或异步评测。

除了这四条，还有不少论文没有回答的问题：

| 局限 | 论文证据 | 缺什么 | 影响 |
|---|---|---|---|
| 通用能力 | 函数调用、多轮、角色扮演、JSON 不如 V3 | 没有分项数字 | R1 是推理专家，不是全能助手 |
| 语言混杂 | 非中英文可能用英文推理 | 没有分语言评测 | 多语言部署要额外处理 |
| Prompt 敏感 | few-shot 掉点；建议 zero-shot | 没有系统的 prompt 消融 | 复现和产品化要注意 |
| 软件工程 | SWE 49.2、Aider 53.3；RL 数据少 | 没有 SWE RL 的消融 | 工程任务不是 R1 的主场 |
| RL 细节 | G、ε、β、学习率、batch、精确步数未给 | 复现困难 | 论文给方向，不给配方 |
| RL 算力 | 没有 GPU 小时、GPU 数量 | 无法算成本账 | 只能做定性比较 |
| 数据细节 | 冷启动几千条；拒绝采样接受率、过滤规则未给 | 数据管线不可复现 | 数据是核心资产 |
| 逐段消融 | 四段流水线没有逐段拆解；R1-Zero vs R1 不是单变量 | 无法归因每一段的贡献 | 结论是整体配方 |
| Aha moment | 一个中间 checkpoint 的例子 | 没有频率、正确率相关性、最终模型保留率 | 叙事强于证据 |
| 基座依赖 | R1-Zero 从 V3-Base 开始 | 没有弱基座的对照 | “纯 RL”依赖强基座 |
| 评测口径 | o1 分数来自官方报告；64 样本 pass@1；GPT-4 评委 | 跨模型比较有口径差 | 单点分数别过度解读 |
| 安全 | C-SimpleQA 因安全 RL 拒绝而下降 | 没有系统安全评测 | 对齐税有具体代价 |
| 蒸馏 | 只做 SFT，没有报告蒸馏 + RL | 不知道上限在哪 | 蒸馏模型还能再涨 |

**关键数字的口径。** 最后把全文反复出现的数字集中列一次，避免混用：

| 数字 | 出处 | 口径 | 提醒 |
|---|---|---|---|
| 15.6 → 71.0 | §2.2.4 / Figure 2 | R1-Zero AIME pass@1，16 样本平均 | 不是 R1 的最终成绩 |
| 86.7 | Table 2 | R1-Zero AIME cons@64 | 多数投票，不是单次 |
| 79.8 / 97.3 | Table 4 | R1 AIME / MATH-500 pass@1，64 样本 | 与 o1-1217 的 79.2 / 96.4 同档 |
| 2,029 / 96.3% | Table 4 | Codeforces rating / percentile | 低于 o1-1217 的 2,061 / 96.6% |
| 71.5 / 90.8 | Table 4 | GPQA / MMLU | 低于 o1-1217 的 75.7 / 91.8 |
| 49.2 / 53.3 | Table 4 | SWE Verified / Aider | SWE 略高 o1，Aider 低 8.4 |
| 600k + 200k | §2.3.3 | R1 SFT 数据 | 2 epochs；也是蒸馏数据 |
| 72.6 vs 47.0 | Table 6 | 32B 蒸馏 vs 32B 纯 RL 的 AIME | 蒸馏更便宜，但天花板是教师 |
| 1.5B 28.9 / 83.9 | Table 5 | 最小蒸馏模型的 AIME / MATH | 数学强，代码/GPQA 弱 |
| 32,768 | §3 | 最大生成 token | 长 CoT 可能被截断 |
| 64 | §3 | 每个查询的采样数 | pass@1 是 64 次平均 |

*这张表是读 R1 数字的速查表；每个数字的“尺子”比数字本身更重要。*

这些局限不推翻主结论，但它们划定了适用范围。R1 的结论更像是一套“配方”的成立条件：强基座、可验证奖励、足够的 RL 规模、冷启动和拒绝采样、以及一套能接受 32K 输出的评测。离开这些条件，结论不一定成立。

## 18 | 后视镜与结论

R1 留给后来的东西，主要不是某个单点技巧，而是一套“把推理能力激励出来”的配方：

- **规则奖励 + 极简模板**：把 RL 的信号从人类偏好换成可验证的对错，降低了奖励模型的复杂度，也把适用域限制在可验证任务；模板只约束结构，不约束内容，让行为可以“长出来”；
- **冷启动 + 拒绝采样 + 多阶段**：先用几千条长 CoT 稳住 RL 起点，再用 RL 探索，再用拒绝采样把正确轨迹变成 80 万条监督数据，最后做全场景 RL；两次 SFT + 两次 RL，缺一不可；
- **蒸馏**：把推理能力压进 1.5B–70B；便宜、有效，但天花板是教师；32B 上蒸馏 72.6 vs 纯 RL 47.0，说明“买教师的模式”比“小模型自己探索”更划算；
- **细粒度的奖励设计**：语言一致性奖励换可读性；helpfulness 只看 summary，harmlessness 看全程；这些取舍让 R1 从推理引擎变成可用的聊天模型。

和 V3 的关系也值得看一眼。V3 是基座，也是通用能力的教师：R1 的非推理数据来自 V3 的 SFT 管线，R1 的基座是 V3-Base。反过来，V3 报告里也提到从 R1 系列蒸馏推理数据，用来提升 V3 的数学和代码能力。两条线是互相喂养的：V3 给 R1 提供基座和通用数据，R1 给 V3 提供推理数据。

如果把 R1 报告压缩成三句话：

- **R1-Zero 证明**：在强基座上，不给 SFT，只给规则奖励和 GRPO，模型能自己长出长 CoT、反思和验证；AIME 从 15.6 到 71.0；
- **R1 证明**：冷启动 + 推理 RL + 拒绝采样 SFT + 全场景 RL，能把这种能力做成可读、可用、与 o1-1217 在数学和代码竞赛上同档的模型；AIME 79.8，MATH 97.3，Codeforces 2,029；
- **蒸馏证明**：同一批 800k 数据能把推理能力压进 1.5B–70B；1.5B 的 AIME 28.9 已经超过 GPT-4o 的 9.3，32B 的 72.6 超过 32B 纯 RL 的 47.0。

四张账可以这样记：

- **能力账**：AIME 79.8、MATH-500 97.3、Codeforces 2,029、GPQA 71.5、MMLU 90.8、SWE 49.2；数学和代码竞赛是强项，事实知识和工程是短板；
- **训练账**：R1-Zero 15.6 → 71.0；R1 四段式；冷启动几千条；SFT 800k、2 epochs；RL 算力未披露；
- **数据账**：600k 推理 + 200k 非推理；拒绝采样、过滤混合语言/长段落/代码块；同一批数据用于蒸馏；
- **蒸馏账**：六个模型，1.5B–70B；32B 蒸馏 72.6 vs 纯 RL 47.0；1.5B 28.9 / 83.9；天花板是教师。

R1 的启示也在这里：**推理能力的提升，不只是“更大的模型”，而是“在强基座上，用可验证的奖励把长 CoT 激励出来，再用冷启动和拒绝采样把它做成可用模型，最后用蒸馏分发”。** 这句话里的每个限定词都重要：强基座、可验证奖励、冷启动、拒绝采样、蒸馏。少一个，结论就可能不成立。

## 参考文献

1. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
2. DeepSeek-AI. DeepSeek-V3 Technical Report. arXiv:2412.19437, 2024.
3. Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., Zhang, M., Li, Y. K., Wu, Y., Guo, D. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
4. OpenAI. Learning to Reason with LLMs. 2024.
5. OpenAI. OpenAI o1 System Card. 2024.
6. Lightman, H., Kosaraju, V., Burda, Y., Edwards, H., Baker, B., Lee, T., Leike, J., Schulman, I., Sutskever, I., Cobbe, K. Let's Verify Step by Step. arXiv:2305.20050, 2023.
7. Uesato, J., Kushman, N., Kumar, R., Song, F., Siegel, N., Wang, L., Creswell, A., Irving, G., Higgins, I. Solving Math Word Problems with Process- and Outcome-Based Feedback. arXiv:2211.14275, 2022.
8. Wang, P., Li, L., Shao, Z., Xu, R., Dai, D., Li, Y., Chen, D., Wu, Y., Sui, Z. Math-Shepherd: A Label-Free Step-by-Step Verifier for LLMs in Mathematical Reasoning. arXiv:2312.08935, 2023.
9. Kumar, A., Zhuang, V., Agarwal, R., Su, Y., Co-Reyes, J. D., Singh, A., Baumli, K., Iqbal, S., Bishop, C., Roelofs, K., et al. Training Language Models to Self-Correct via Reinforcement Learning. arXiv:2409.12917, 2024.
10. Feng, X., Wan, Z., Wen, M., McAleer, S. M., Wen, Y., Zhang, W., Wang, J. AlphaZero-Like Tree-Search Can Guide Large Language Model Decoding and Training. arXiv:2309.17179, 2024.
11. Trinh, T., Wu, Y., Le, Q., He, H., Luong, T. Solving Olympiad Geometry without Human Demonstrations. Nature, 2024.
12. Xin, H., Ren, Z. Z., Song, J., Shao, Z., Zhao, W., Wang, H., Liu, B., Zhang, L., Lu, X., Du, Q., et al. DeepSeek-Prover-V1.5: Harnessing Proof Assistant Feedback for Reinforcement Learning and Monte-Carlo Tree Search. arXiv:2408.08152, 2024.
13. Silver, D., Huang, A., Maddison, C. J., Guez, A., Sifre, L., van den Driessche, G., Schrittwieser, J., Antonoglou, I., Panneershelvam, V., Lanctot, M., et al. Mastering the Game of Go with Deep Neural Networks and Tree Search. Nature, 2016.
14. Silver, D., Schrittwieser, J., Simonyan, K., Antonoglou, I., Huang, A., Guez, A., Hubert, T., Baker, L., Lai, M., Bolton, A., et al. Mastering the Game of Go without Human Knowledge. Nature, 2017.
15. Gao, L., Schulman, J., Hilton, J. Scaling Laws for Reward Model Overoptimization. arXiv:2210.10760, 2022.
16. Snell, C., Lee, J., Xu, K., Kumar, A. Scaling LLM Test-Time Compute Optimally Can Be More Effective Than Scaling Model Parameters. arXiv:2408.03314, 2024.
17. Dubey, A., Jauhri, A., Pandey, A., Kadian, A., Al-Dahle, A., Letman, A., Mathur, A., Schelten, A., Yang, A., Fan, A., et al. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
18. AI@Meta. Llama 3.1 Model Card. 2024.
19. Qwen. Qwen2.5: A Party of Foundation Models. 2024.
20. Qwen. QwQ: Reflect Deeply on the Boundaries of the Unknown. 2024.
21. Hendrycks, D., Burns, C., Basart, S., Zou, A., Mazeika, M., Song, D., Steinhardt, J. Measuring Massive Multitask Language Understanding. ICLR, 2021.
22. Gema, A. P., Leang, J. O. J., Hong, G., Devoto, A., Mancino, A. C. M., Saxena, R., He, X., Zhao, Y., Du, X., Madani, M. R. G., et al. Are We Done with MMLU? arXiv:2406.04127, 2024.
23. Wang, Y., Ma, X., Zhang, G., Ni, Y., Chandra, A., Guo, S., Ren, W., Arulraj, A., He, X., Jiang, Z., et al. MMLU-Pro: A More Robust and Challenging Multi-Task Language Understanding Benchmark. arXiv:2406.01574, 2024.
24. Huang, Y., Bai, Y., Zhu, Z., Zhang, J., Zhang, J., Su, T., Liu, J., Lv, C., Zhang, Y., Lei, Y., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. NeurIPS, 2023.
25. Li, H., Zhang, Y., Koto, F., Yang, Y., Zhao, H., Gong, Y., Duan, N., Baldwin, T. CMMLU: Measuring Massive Multitask Language Understanding in Chinese. arXiv:2306.09212, 2023.
26. Zhou, J., Lu, T., Mishra, S., Brahma, S., Basu, S., Luan, Y., Zhou, D., Hou, L. Instruction-Following Evaluation for Large Language Models. arXiv:2311.07911, 2023.
27. Krishna, S., Krishna, K., Mohananey, A., Schwarcz, S., Stambler, A., Upadhyay, S., Faruqui, M. Fact, Fetch, and Reason: A Unified Evaluation of Retrieval-Augmented Generation. arXiv:2409.12941, 2024.
28. Rein, D., Hou, B. L., Stickland, A. C., Petty, J., Pang, R. Y., Dirani, J., Michael, J., Bowman, S. R. GPQA: A Graduate-Level Google-Proof Q&A Benchmark. arXiv:2311.12022, 2023.
29. OpenAI. Introducing SimpleQA. 2024.
30. He, Y., Li, S., Liu, J., Tan, Y., Wang, W., Huang, H., Bu, X., Guo, H., Hu, C., Zheng, B., et al. Chinese SimpleQA: A Chinese Factuality Evaluation for Large Language Models. arXiv:2411.07140, 2024.
31. OpenAI. Introducing SWE-bench Verified. 2024.
32. Xia, C. S., Deng, Y., Dunn, S., Zhang, L. Agentless: Demystifying LLM-Based Software Engineering Agents. arXiv, 2024.
33. Jain, N., Han, K., Gu, A., Li, W., Yan, F., Zhang, T., Wang, S., Solar-Lezama, A., Sen, K., Stoica, I. LiveCodeBench: Holistic and Contamination Free Evaluation of Large Language Models for Code. arXiv:2403.07974, 2024.
34. Chen, M., Tworek, J., Jun, H., Yuan, Q., Pinto, H. P. d. O., Kaplan, J., Edwards, H., Burda, Y., Joseph, N., Brockman, G., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
35. Hendrycks, D., Burns, C., Kadavath, S., Arora, A., Basart, S., Tang, E., Song, D., Steinhardt, J. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
36. Cobbe, K., Kosaraju, V., Bavarian, M., Chen, M., Jun, H., Kaiser, L., Plappert, M., Tworek, J., Hilton, J., Nakano, R., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
37. MAA. American Invitational Mathematics Examination - AIME 2024. 2024.
38. Dubois, Y., Galambosi, B., Liang, P., Hashimoto, T. B. Length-Controlled AlpacaEval: A Simple Way to Debias Automatic Evaluators. arXiv:2404.04475, 2024.
39. Li, T., Chiang, W.-L., Frick, E., Dunlap, L., Wu, T., Zhu, B., Gonzalez, J. E., Stoica, I. From Crowdsourced Data to High-Quality Benchmarks: Arena-Hard and BenchBuilder Pipeline. arXiv:2406.11939, 2024.
40. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C., Mishkin, P., Zhang, C., Agarwal, S., Slama, K., Ray, A., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
41. Bai, Y., Kadavath, S., Kundu, S., Askell, A., Kernion, J., Jones, A., Chen, A., Goldie, A., Mirhoseini, A., McKinnon, C., et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
42. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
43. Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., Finn, C. Direct Preference Optimization: Your Language Model Is Secretly a Reward Model. NeurIPS, 2023.
44. Anthropic. Claude 3.5 Sonnet. 2024.
45. OpenAI. Hello GPT-4o. 2024.
46. Google. Gemini 1.5. 2024.
47. Lin, B. Y. ZeroEval: A Unified Framework for Evaluating Language Models. 2024.
48. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
49. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
50. Wang, L., Gao, H., Zhao, C., Sun, X., Dai, D. Auxiliary-Loss-Free Load Balancing Strategy for Mixture-of-Experts. arXiv:2408.15664, 2024.
