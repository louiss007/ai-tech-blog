# Flan-PaLM：指令微调的三条规模化曲线

> 逐节拆解 Chung、Hou、Longpre 等 2022 年论文 Scaling Instruction-Finetuned Language Models
>
> 适合读者：想搞懂指令微调为什么有效、规模怎么起作用、哪些数字不能直接引用的人

2022 年 10 月，Google Research 把 PaLM 540B 拿去做了一次很便宜的改造：在 1,836 个任务上做指令微调。训练只用了预训练算力的 0.2%，大约 512 块 TPU v4 跑 37 小时。改造后的 Flan-PaLM 把 MMLU 最好成绩从 69.3 提到 75.2（五样本、思维链加自洽性），在 TyDiQA 上提升 14.9 个绝对点，在 190 个开放生成问题上人类偏好胜率 79%。

如果只看这些数字，很容易把它读成“数据越多越好、模型越大越好”。但论文真正有用的部分，是它把指令微调拆成了三条可以分别观察的轴，并且在每一条轴上都留下了反例和边界。

![三条规模化轴](images/fig01-three-axes.png)

*图 1：三条规模化轴。任务数、模型规模、思维链数据分别对应“覆盖”“容量”“格式”三个问题；论文的结论不是三条都线性向上，而是各自有不同的饱和点。*

- **任务轴**：微调任务从 9 个加到 1,836 个，收益从哪里来、到哪里停？
- **模型轴**：模型从 8B 加到 540B，指令微调的增益是变大还是变小？
- **思维链轴**：只加 9 个思维链数据集，为什么能同时提升推理和非推理任务？

先给结论：任务数和模型规模都有效，但任务数的收益在 282 个任务后明显递减；模型规模的收益持续存在，且相对误差下降幅度相近；思维链数据不是“锦上添花”，而是“不能省”——只做非思维链指令微调，反而会破坏模型原有的思维链能力。

这也不是一篇“540B 碾压一切”的爽文。论文明确说：BBH 的算法类任务没有超过 Codex，TyDiQA 没有超过在训练集上微调的 ByT5，GSM8K 的训练集还在微调数据里。读这篇论文，重点不是记住几个新 SOTA，而是理解“指令微调在放大什么、又放大了多少”。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Scaling Instruction-Finetuned Language Models |
| 作者 | Hyung Won Chung、Le Hou、Shayne Longpre 等（共同一作）；Jason Wei 为核心贡献者 |
| 机构 | Google Research |
| 发表 | arXiv:2210.11416v5（2022-12-06） |
| 方法 | 在 1,836 个任务、473 个数据集、146 类任务上做指令微调，并加入 9 个思维链数据集 |
| 基座 | PaLM 8B/62B/540B、cont-PaLM 62B、U-PaLM 540B、T5 80M–11B |
| 评测 | 留出任务上的 MMLU、BBH、TyDiQA、MGSM；开放生成人类偏好；负责任 AI 基准 |
| 主结果 | Flan-PaLM 540B 归一化平均 +9.4；五样本 MMLU 75.2；人类偏好 79% |
| 释放 | Flan-T5 五个尺寸的 checkpoint 公开；Flan-PaLM 未公开 |

论文的一句话结论是：

**在一个足够大的预训练语言模型上，用大量“指令 + 输入输出”做多任务微调，并混入少量思维链数据，可以显著提升它在留出任务上的表现；任务多样性、模型规模、思维链格式，三者缺一不可。**

三条轴的设置可以放在一张表里：

| 轴 | 论文怎么做 | 主要结论 |
|---|---|---|
| 任务数 | 9 → 89 → 282 → 1,836 个任务，依次加入 CoT、Muffin、T0-SF、NIV2 | 都有效，但大部分收益在 282 个任务前；之后边际收益很小 |
| 模型规模 | 8B、62B、540B 三个 PaLM 尺寸；另测 T5、cont-PaLM、U-PaLM | 规模和指令微调互补；绝对增益变小，相对误差下降相近 |
| 思维链 | 9 个 CoT 数据集、74,730 条样本，约占混合数据 2%～3% | 不加 CoT 会破坏推理；加了 CoT 同时提升 CoT 和非 CoT 评测 |

几个关键数字先记住：

| 数字 | 含义 |
|---|---|
| 1,836 / 473 / 146 | 微调任务数 / 数据集数 / 任务类别数 |
| 0.2% | Flan-PaLM 540B 微调算力占预训练算力的比例 |
| +9.4 | 540B 在六个归一化分数上的平均提升（Table 3 口径） |
| 75.2 | 五样本 MMLU，CoT + 自洽性，测试集 |
| 79% | 190 个开放生成问题上，人类偏好 Flan-PaLM 的比例 |
| 9 / 74,730 | 思维链数据集数 / 思维链训练样本数 |

读这篇论文前，先把四个容易混的概念分开：

| 设置 | 训练信号 | 推理时给示例 | 目标 |
|---|---|---|---|
| 多任务学习 | 多个任务的标注数据 | 不需要 | 多个已知任务都做好 |
| 指令微调 | 多个任务 + 自然语言指令 | 不需要 | 听懂指令，泛化到新任务 |
| 思维链微调 | 带推理过程的指令数据 | 可选 | 学会“先推理再回答”的格式 |
| RLHF | 人类偏好排序 + 强化学习 | 不需要 | 让输出更符合人类偏好 |

这篇论文做的是前三个的组合，不是 RLHF。它和 InstructGPT 的关系是互补：InstructGPT 用人类偏好优化“回答得好不好”，Flan-PaLM 用任务覆盖和思维链优化“会不会做、会不会推”。两者都指向“指令跟随”，但训练信号和评测方式不同。

还有一个命名细节。论文里的 **Flan** 指这套微调流程；**FLAN** 指 Wei 等 2021 年的那个模型。所以标题里的 Flan-PaLM 是“用 Flan 流程微调的 PaLM”，不是“FLAN 的 540B 版本”。

论文结构与本文的对应关系：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 三条轴、主结果、贡献 | 00–01 |
| §2 Flan Finetuning | 数据混合、训练流程、评测协议 | 02–03 |
| §3 Scaling | 任务数与模型规模的联合 scaling | 04–05 |
| §4 Chain-of-Thought | CoT 微调、消融、零样本推理 | 06 |
| §5 Putting it all together | T5、PaLM、cont-PaLM、U-PaLM 全矩阵 | 07 |
| §6 Usability | 190 例开放生成人类评测 | 08 |
| §7 Discussion | 五条 takeaway | 10、14 |
| §8 Related Work | 指令微调、推理微调、算力高效方法 | 01、12 |
| §9 Conclusions | 总结 | 14 |
| 附录 A | 四个 FAQ：单任务微调、CoT 是否总有效、规模、CoT 样本量 | 06、11 |
| 附录 B | 定性样例 | 08 |
| 附录 C | 毒性、偏见、翻译错性别 | 09 |
| 附录 D | MMLU、BBH、TyDiQA、MGSM 全量结果 | 04–07 |
| 附录 E | 超参数、混合比例、采样上限 | 03 |
| 附录 F | 数据卡、任务来源、语言分布 | 02 |
| 附录 G | Flan-PaLM 与 Flan-T5 模型卡 | 11 |
| 附录 H–K | 伦理、人工评测说明、作者贡献、版本记录 | 08、09、11 |

## 01 | 背景：三块拼图，各缺一角

指令微调不是这篇论文发明的。到 2022 年，它已经有三块拼图，但每块都只覆盖了一部分。

第一块是 **GPT-3 的上下文学习**。GPT-3 证明了给几条示例，模型就能做新任务；但零样本 prompt 往往不像自然文本，模型不知道“现在要干什么”。FLAN 论文的起点正是这个缺口：与其在推理时反复调 prompt，不如在训练时教模型听懂指令。

第二块是 **FLAN 和 T0 的指令微调**。FLAN 用 62 个数据集、12 类任务微调 137B 的 LaMDA-PT，按任务簇留出评测，证明了零样本可以泛化到没见过的任务类型；T0 用 62 个数据集、11B 的 T5，重点在 prompted dataset 的构造。两者的共同问题是：任务数不够多，模型也不是当时最大的。

第三块是 **Natural Instructions 和 InstructGPT**。Natural Instructions v2 把任务数推到 1,600 左右，但之前的工作主要用 3B 模型；InstructGPT 用人类反馈把 175B GPT-3 调得更符合偏好，但它优化的不是“任务覆盖”，而是“回答质量”。

把三块拼图放在一张表里，缺口很清楚：

| 工作 | 模型规模 | 任务规模 | 是否含 CoT | 主要目标 |
|---|---|---|---|---|
| FLAN（2021） | 137B | 62 个数据集 | 否 | 零样本泛化到新任务簇 |
| T0（2021） | 11B | 62 个数据集 | 否 | prompted 多任务泛化 |
| Natural Instructions v2 | 3B 级 | 约 1.6K 个任务 | 否 | 任务多样性 |
| InstructGPT（2022） | 175B | 人类偏好数据 | 部分 | 对齐人类偏好 |
| 本文 | 540B | 1,836 个任务 | 是 | 任务、规模、CoT 三条轴一起放大 |

所以这篇论文的问题不是“指令微调有没有用”，而是三个更具体的问题：

1. 任务数继续加，性能会不会继续涨？涨到哪里停？
2. 模型继续放大，指令微调的增益会不会被基座本身吃掉？
3. 思维链数据能不能让指令微调覆盖推理任务，而不是只覆盖“直接回答”的任务？

这三个问题，对应论文的三组实验，也对应本文的 04、05、06 三节。

## 02 | 数据：473 个数据集如何变成 1,836 个任务

论文的微调数据由四个混合组成。它们不是四个“新数据集”，而是四批此前工作的任务集合，去重、补新、再按比例混合。

| 混合 | 任务数 | 来源与处理 |
|---|---|---|
| Muffin | 80 | FLAN 的 62 个任务，加 26 个新任务（对话、程序合成等） |
| T0-SF | 193 | T0 中与 Muffin 不重叠的任务；SF 即 sans Flan |
| NIV2 | 1,554 | Natural Instructions v2；去掉 44 个与 MMLU 相关的任务 |
| CoT | 9 | 人工撰写思维链的 9 个数据集 |
| 合计 | 1,836 | 473 个数据集、146 类任务 |

![数据混合](images/fig02-data-mixture.png)

*图 2：数据混合。四个来源按任务数拼成 1,836 个任务；NIV2 贡献了数量，Muffin 和 T0-SF 贡献了多样性，CoT 只占 9 个数据集却决定了推理格式。*

这里有一个值得留意的算术问题：论文写 Muffin 是 80 个任务，由 62 个 FLAN 任务加 26 个新任务组成，但 62 + 26 = 88，不是 80。最可能的解释是去重或统计口径不同，但论文没有展开。读的时候把“80”当作混合后的任务数，不要拿 62 + 26 去反推。

四个混合的分工不一样：

- **Muffin** 负责“广”：FLAN 的 62 个任务覆盖 NLI、阅读理解、问答、翻译、情感等；新增的对话和程序合成任务补上了生成式与代码类场景。
- **T0-SF** 负责“补”：T0 的任务与 FLAN 不重叠，等于是第二套任务池。后面会看到，T0-SF 是 282 节点上带来明显增量的一块，论文也因此提高了它的权重。
- **NIV2** 负责“量”：1,554 个任务把总数推到 1,836，但它的任务大多来自同一套 Natural Instructions 模板体系，多样性不如前两块。
- **CoT** 负责“推理格式”：只有 9 个数据集，却是整篇论文最关键的“开关”。

思维链混合的 9 个数据集和样本量如下：

| 数据集 | 样本数 | 任务类型 |
|---|---|---|
| AQuA | 2,715 | 数学选择题 |
| CREAK | 6,910 | 常识推理 |
| ECQA | 7,110 | 常识解释 |
| ESNLI | 36,170 | 自然语言推断解释 |
| GSM8K | 7,470 | 小学数学应用题 |
| QASC | 1,080 | 科学问答 |
| QED | 5,145 | 数学讲解 |
| Sensemaking | 6,070 | 常识判断 |
| StrategyQA | 2,060 | 多跳推理 |
| 合计 | 74,730 | 9 个数据集 |

每个 CoT 数据集人工写大约 10 个指令模板。模板的作用不是“换一种问法”这么简单，它决定了模型看到的任务边界：同一个数据集，可以问成“计算并给出答案”，也可以问成“先写推理过程，再给答案”。论文的 Figure 3 把数据格式分成四类：有指令/无指令、有示例/无示例、有 CoT/无 CoT。大部分数据是有指令的，少数数据只有 few-shot 示例、没有指令（沿用 Min 等 2022 的做法）；只有 9 个 CoT 数据集使用 CoT 格式。

模板和格式的混合，意味着“1,836 个任务”不是一个干净的任务计数。同一个数据集可以有多个模板、多种示例格式，任务数更像是“任务实例数”。这一点在引用数字时很重要：1,836 不等于 1,836 种不同的能力。

采样也有讲究。论文用每个任务的样本数作为权重，但对每个混合设了上限，防止大数据集淹没小数据集：

| 混合 | 单任务上限 | 比例 A（scaling 与消融） | 比例 B（最终模型） |
|---|---|---|---|
| Muffin | 30,000 | 52% | 46.0% |
| T0-SF | 20,000 | 15% | 27.9% |
| CoT | 100,000 | 3% | 1.8% |
| NIV2 | 5,000 | 30% | 24.2% |

比例 A 和 B 的差别，是论文从 scaling 实验里学到“T0-SF 很有用”之后，把它的权重从 15% 提到 27.9%。这也是为什么 Table 3 和 Table 5 的 540B 数字会差 0.1：Table 3 用比例 A，Table 5 用比例 B。看起来是四舍五入，背后其实是两次不同的训练配方。

数据卡还记录了语言分布：1,836 个任务里共出现 60 种语言，大多数任务只含一种语言，翻译/本地化任务含两种以上；低资源语言出现频率很低。这解释了后面 TyDiQA 的提升为什么值得关注，也解释了为什么 T5 在 TyDiQA 上几乎从零开始——T5 本身不是多语言模型。

## 03 | 训练与评测：0.2% 的算力，怎么评

论文在四类模型上做同一套指令微调：

| 模型族 | 尺寸 | 架构 | 预训练目标 |
|---|---|---|---|
| T5 | 80M、250M、780M、3B、11B | encoder-decoder | span corruption |
| PaLM | 8B、62B、540B | decoder-only | causal LM |
| cont-PaLM | 62B | decoder-only | causal LM，继续预训练 500B token |
| U-PaLM | 540B | decoder-only | prefix LM + span corruption（UL2） |

训练流程是统一的：常数学习率、Adafactor、packing。packing 把多条样本拼进一个序列，用 EOS 分隔，并用掩码阻止跨样本的注意力。这样做的代价是样本边界变得重要：如果掩码写错，模型会学到跨样本的虚假依赖。论文没有展开这个风险，但工程上这是 packing 的第一检查项。

超参数按模型规模调整：

| 模型 | batch size | dropout | 学习率 | 步数 |
|---|---|---|---|---|
| Flan-T5-Small | 64 | 0.05 | 5e-4 | 98k |
| Flan-T5-Base | 64 | 0.05 | 5e-4 | 84k |
| Flan-T5-Large | 64 | 0.05 | 5e-4 | 64k |
| Flan-T5-XL | 64 | 0.05 | 5e-4 | 38k |
| Flan-T5-XXL | 64 | 0.05 | 5e-4 | 14k |
| Flan-PaLM 8B | 32 | 0.05 | 3e-3 | 40k |
| Flan-PaLM 62B | 32 | 0.05 | 3e-3 | 40k |
| Flan-PaLM 540B | 32 | 0.1 | 1e-3 | 21k |
| Flan-cont-PaLM 62B | 32 | 0.05 | 3e-3 | 60k |
| Flan-U-PaLM 540B | 32 | 0.1 | 1e-3 | 30k |

最值得记住的是算力账：

| 模型 | 预训练 FLOPs | 微调 FLOPs | 微调占比 |
|---|---|---|---|
| Flan-T5-Small | 1.8E+20 | 2.9E+18 | 1.6% |
| Flan-T5-Base | 6.6E+20 | 9.1E+18 | 1.4% |
| Flan-T5-Large | 2.3E+21 | 2.4E+19 | 1.1% |
| Flan-T5-XL | 9.0E+21 | 5.6E+19 | 0.6% |
| Flan-T5-XXL | 3.3E+22 | 7.6E+19 | 0.2% |
| Flan-PaLM 8B | 3.7E+22 | 1.6E+20 | 0.4% |
| Flan-PaLM 62B | 2.9E+23 | 1.2E+21 | 0.4% |
| Flan-PaLM 540B | 2.5E+24 | 5.6E+21 | 0.2% |
| Flan-cont-PaLM 62B | 4.8E+23 | 1.8E+21 | 0.4% |
| Flan-U-PaLM 540B | 2.5E+23 | 5.6E+21 | 0.2% |

540B 的微调只占预训练的 0.2%，约 512 块 TPU v4 跑 37 小时。这个数字是论文最有传播力的部分，但也要看清它的边界：省的是“训练算力”，不是“推理算力”。Flan-PaLM 仍然是 540B，部署成本和 PaLM 一样；指令微调不会让大模型变小。

![训练与评测流程](images/fig03-eval-protocol.png)

*图 3：训练与评测流程，以 Flan-PaLM 540B 为例。预训练 780B token，指令微调 1.4B token（约 0.2% 算力），再在留出的 MMLU、BBH、TyDiQA、MGSM 上评 direct 与 CoT，最后汇总成六个归一化分数的平均。*

评测协议是这篇论文的另一个核心。它不是“随便找几个 benchmark”，而是围绕“留出任务”设计的：

| 基准 | 规模 | few-shot | 指标 |
|---|---|---|---|
| MMLU | 57 个学科任务 | 5-shot | 准确率（direct / CoT） |
| BBH | 23 个挑战任务 | 3-shot | 准确率（direct / CoT） |
| TyDiQA | 8 种语言 | 1-shot | 精确匹配（direct） |
| MGSM | 10 种语言 | 8-shot | 准确率（CoT） |

论文把六个分数做归一化，再取宏平均：MMLU-direct、MMLU-CoT、BBH-direct、BBH-CoT、TyDiQA-direct、MGSM-CoT。归一化的意思是，先减去随机猜测基线，再除以“满分减随机”：

| 原始准确率 | 随机基线 | 归一化分数 |
|---|---|---|
| 55% | 50% | +10% |
| 45% | 50% | -10% |
| 50% | 50% | 0% |

这一步很重要。不同 benchmark 的随机基线不同，直接把准确率平均会高估“接近随机”的任务。归一化之后，低于随机的模型会得到负分，比如 T5-Small 的归一化平均是 -9.2。

评测协议里有三个容易被忽略的细节：

- **“留出”指不在微调混合里，不是“完全没见过的任务类型”。** MMLU 相关的 44 个任务被从 NIV2 里删掉，但其他 benchmark 仍可能与预训练数据有重叠；GSM8K 的训练集甚至就在 CoT 混合里，所以论文报 GSM8K 83.9 时专门加了注。
- **主结果是 few-shot，不是 zero-shot。** MMLU 五样本、BBH 三样本、TyDiQA 一样本、MGSM 八样本。论文的 zero-shot 主张主要在 CoT 推理（§4.3）和开放生成（§6），不要把所有数字都当成零样本。
- **checkpoint 是用留出任务选的。** 每个模型只用一个 checkpoint 服务所有评测，最优步数根据留出任务的周期性评测来选。这意味着评测集在“选 checkpoint”这一步被间接看过，严格来说不是完全未触碰的测试集。

## 04 | 任务轴：9 → 89 → 282 → 1,836

先看任务数。论文按“从少到多”的顺序加混合：CoT（9）→ 加 Muffin（89）→ 加 T0-SF（282）→ 加 NIV2（1,836）。三个模型尺寸的结果如下：

| 微调混合 | 任务数 | 8B | 62B | 540B |
|---|---|---|---|---|
| 不微调 | 0 | 6.4 | 28.4 | 49.1 |
| CoT | 9 | 8.3（+1.9） | 29.0（+0.4） | 52.6（+3.5） |
| + Muffin | 89 | 14.8（+8.4） | 33.4（+6.0） | 57.0（+7.9） |
| + T0-SF | 282 | 20.5（+14.1） | 37.9（+9.5） | 57.5（+8.4） |
| + NIV2 | 1,836 | 21.9（+15.5） | 38.8（+10.4） | 58.5（+9.4） |

![任务数 scaling](images/fig04-scaling-tasks.png)

*图 4：任务数 scaling。横轴是微调任务数，纵轴是六个归一化分数的平均；三条线分别是 8B、62B、540B。282 个任务之后，曲线明显变平。*

三个观察：

**第一，指令微调对所有尺寸都有效。** 8B 提升 15.5，62B 提升 10.4，540B 提升 9.4。没有出现“小模型微调没用”或“大模型不需要微调”的情况。

**第二，大部分收益在 282 个任务前。** 从 282 到 1,836，多了 1,554 个任务，8B 只涨 1.4，62B 只涨 0.9，540B 只涨 1.0。曲线在 282 之后接近平台。

**第三，9 个 CoT 任务单独用，收益很小。** 8B +1.9、62B +0.4、540B +3.5。CoT 数据不是靠“任务数”取胜的，它的作用在格式，不在覆盖。这一点在第 06 节会展开。

为什么 282 之后收益变小？论文给了两个解释：

- **新增任务不够多样。** NIV2 的 1,554 个任务大多来自同一套 Natural Instructions 模板体系，任务数量多，但新技能少。
- **指令微调主要在教“表达”，不是“注入知识”。** 预训练用了 780B token，指令微调只用了 1.4B token（0.2%）。如果微调是在教新知识，1.4B token 很难装下 1,554 个新任务；更合理的解释是，它让模型把预训练里已经学到的知识，按指令的格式表达出来。

这两个解释不互斥。更准确的读法是：**任务数的收益，取决于新增任务带来多少“新格式/新技能”，而不是取决于数字本身。** 282 这个节点之所以重要，是因为它包含了 CoT、Muffin、T0-SF 三种不同来源的任务；NIV2 虽然量大，但和前三者同质化更高。

这也解释了为什么比例 B 把 T0-SF 的权重从 15% 提到 27.9%：T0-SF 是 282 节点上真正带来增量的那一块。论文没有说“282 是普适最优”，它只是说在这套数据和评测上，收益主要来自前 282 个任务。换一套数据，节点会变。

## 05 | 模型轴：8B → 62B → 540B

再看模型规模。把“不微调”和“微调后”放在一起：

| 模型 | 不微调 | 指令微调 | 绝对增益 | 相对误差下降 |
|---|---|---|---|---|
| PaLM 8B | 6.4 | 21.9 | +15.5 | 16.6% |
| PaLM 62B | 28.4 | 38.8 | +10.4 | 14.5% |
| PaLM 540B | 49.1 | 58.5 | +9.4 | 18.4% |

![模型规模 scaling](images/fig05-scaling-model.png)

*图 5：模型规模 scaling。左图是三个尺寸在微调前后的归一化平均；右图是绝对增益与相对误差下降的对比。绝对增益随规模变小，但相对误差下降并没有同步变小。*

这张表最容易被误读。表面上看，8B 的绝对增益（15.5）大于 540B（9.4），好像“小模型受益更多”。但基座本身也在变强：8B 的起点是 6.4，540B 的起点是 49.1，能提升的空间本来就不一样。

论文因此补了一个“相对误差下降”的口径：

- 8B：从 6.4 到 21.9，错误率从 93.6 降到 78.1，下降 16.6%。
- 62B：从 28.4 到 38.8，错误率从 71.6 降到 61.2，下降 14.5%（按同一公式计算）。
- 540B：从 49.1 到 58.5，错误率从 50.9 降到 41.5，下降 18.4%。

换算之后，540B 的相对误差下降反而略大。所以“指令微调对哪个尺寸更有效”这个问题，取决于你用绝对分数还是相对误差；论文的结论是：**没有简单的“越大越受益”或“越小越受益”，两种口径会给出不同答案。**

更重要的是，模型规模和指令微调是互补的，不是替代的：

- 不微调时，8B → 62B → 540B 从 6.4 → 28.4 → 49.1。
- 微调后，同样三个尺寸从 21.9 → 38.8 → 58.5。
- 每个尺寸上，微调都带来 9–16 个点的提升；规模带来的提升更大，但没有把微调的增益吃掉。

论文的 scaling 曲线还给出一个外推：模型规模再大一个数量级，收益仍然可观；任务数再增加，收益仍然为正，但边际递减。两者都值得继续投，但“堆任务数”的边际回报已经明显低于“堆模型规模”。

## 06 | 思维链：九份数据为什么不能省

这是全文最反直觉的一节。

此前的指令微调工作主要用非 CoT 数据，评测也主要是非 CoT 任务，所以结论看起来很好：指令微调提升未见任务。但那些工作没有认真测“思维链任务”。这篇论文补上了这个评测，结果发现：**只用非 CoT 数据做指令微调，会显著破坏模型在 CoT 任务上的表现。**

论文的做法是把评测分成两组：

- **留出 CoT 基准**：MMLU、BBH、MGSM，用 CoT prompting 评。
- **留出非 CoT 基准**：MMLU、BBH、TyDiQA，用 direct prompting 评。

然后比较三种微调配方：只非 CoT、只 CoT、CoT + 非 CoT。趋势是：

| 微调配方 | 留出 CoT 评测 | 留出非 CoT 评测 |
|---|---|---|
| 只非 CoT | 明显下降 | 提升 |
| 只 CoT | 提升 | 不一定最好 |
| CoT + 非 CoT | 最好 | 不下降，通常最好 |

![思维链消融](images/fig06-cot.png)

*图 6：思维链微调的消融。左图是三种配方在 CoT 与非 CoT 评测上的方向性对比；右图是零样本 CoT 的示意。论文正文只给了趋势，没有给 Figure 5 的逐点数值，引用时不要编造具体分数。*

这个结果可以这样理解：指令微调提升的是“与微调数据同一种 prompting 范式”的任务。你教模型“直接给答案”，它在 direct prompting 上更好；但这也教会它“不要先推理”，于是 CoT prompting 下的推理能力被抑制。加回 9 个 CoT 数据集，相当于告诉模型“有些任务要先写过程”，这个格式开关被重新打开。

论文的原文说法是：

> instruction finetuning improves unseen tasks when the unseen tasks are in the same prompting paradigm as the finetuning tasks.

这句话比“指令微调提升泛化”精确得多。泛化不是无条件的，它沿着“范式”发生。

加入 CoT 数据后，主结果如下（MMLU 为测试集，其余按各自协议）：

| 设置 | MMLU | BBH-nlp | BBH-alg | TyDiQA | MGSM |
|---|---|---|---|---|---|
| 此前最好 | 69.3 | 73.5 | 73.9 | 81.9 | 55.0 |
| PaLM direct | 69.3 | 62.7 | 38.3 | 52.9 | 18.3 |
| PaLM CoT | 64.5 | 71.2 | 57.6 | — | 45.9 |
| PaLM CoT+SC | 69.5 | 78.2 | 62.2 | — | 57.9 |
| Flan direct | 72.2 | 70.0 | 48.2 | 67.8 | 21.2 |
| Flan CoT | 70.2 | 72.4 | 61.3 | — | 57.0 |
| Flan CoT+SC | 75.2 | 78.4 | 66.5 | — | 72.0 |

几个要点：

- **MMLU 75.2** 是五样本、CoT + 自洽性、测试集。它比 PaLM 的 69.3 高 5.9；但 direct prompting 只有 72.2，CoT 单独只有 70.2。不要把 75.2 当成“直接回答”的成绩。
- **BBH-nlp 78.4** 超过此前最好的 73.5；但 **BBH-alg 66.5** 没有超过 Codex 的 73.9。算法类任务需要符号操作，Flan-PaLM 仍然不如专门的代码模型。
- **TyDiQA 67.8** 比 PaLM 的 52.9 高 14.9，但没有超过在 TyDiQA 训练集上微调的 ByT5（81.9）。这是“通用模型”和“专用模型”的差别。
- **MGSM 72.0** 是明显 SOTA，比此前最好 55.0 高 17 个点。论文还举了一个例子：Flan-PaLM 在孟加拉语上 69.6，而 PaLM 在法语上只有 63.6、德语 61.2——低资源语言上的推理提升，比高资源语言更显眼。
- **GSM8K 83.9** 是 CoT+SC 的新 SOTA，但 GSM8K 的训练集在指令微调混合里。这个数字不能当作“留出任务”的结果。

还有一个零样本的发现。BBH 的 23 个任务上，Flan-PaLM 通过“let's think step by step”可以触发零样本 CoT，性能明显提升；未微调的 PaLM 不能稳定生成可用的推理链。论文还解释了它与 Kojima 等 2022 的表面矛盾：Kojima 的多数成功案例其实用的是 InstructGPT（已经指令微调过，可能含 CoT 类数据），而在未微调的 PaLM 上，零样本 CoT 只在数学应用题上成功，和 BBH 的任务类型差别很大。

这一节也回答了“9 个数据集为什么够”：CoT 数据不是为了覆盖任务，而是为了教会“先推理再回答”的输出格式。9 个数据集、74,730 条样本，只占混合数据的 3%（比例 A）或 1.8%（比例 B），但足以把格式开关打开。

## 07 | 模型矩阵：T5、PaLM、cont-PaLM、U-PaLM

论文把同一套 Flan 流程套到不同架构、尺寸、预训练目标上。归一化平均的结果如下（Table 5 口径）：

| 模型 | 不微调 | 指令微调 | 增益 |
|---|---|---|---|
| T5-Small 80M | -9.2 | -3.1 | +6.1 |
| T5-Base 250M | -5.1 | 6.5 | +11.6 |
| T5-Large 780M | -5.0 | 13.8 | +18.8 |
| T5-XL 3B | -4.1 | 19.1 | +23.2 |
| T5-XXL 11B | -2.9 | 23.7 | +26.6 |
| PaLM 8B | 6.4 | 21.9 | +15.5 |
| PaLM 62B | 28.4 | 38.8 | +10.4 |
| PaLM 540B | 49.1 | 58.4 | +9.3 |
| cont-PaLM 62B | 38.1 | 46.7 | +8.6 |
| U-PaLM 540B | 50.2 | 59.1 | +8.9 |

![模型矩阵](images/fig07-model-matrix.png)

*图 7：十个模型的微调前后对比。T5 的增益最大，但这是因为 T5 的基座最弱、且不是多语言模型，不代表 T5 比 PaLM 更强。*

三个结论：

**第一，T5 受益最大，但别读成“T5 更好”。** T5 的基线是 LM-adapted T5，不是多语言模型，零样本能力很弱；指令微调给了它最大的提升空间。Flan-T5-XXL 的 +26.6 是十个模型里最大的，但它的绝对分数 23.7 仍然低于 Flan-PaLM 540B 的 58.4。增益大小和最终水平是两件事。

**第二，小模型可以靠指令微调超过大模型的某些分数。** 论文举了两个例子：Flan-T5-XL 只有 3B，MMLU 52.4，超过 GPT-3 175B 的 43.9；Flan-PaLM 62B 在 TyDiQA 上 58.7，超过 PaLM 540B 的 52.9。这说明“通用能力”和“任务特定表现”不是一条线，指令微调可以把小模型推到某些大模型的前面。

**第三，指令微调和继续预训练可以叠加。** cont-PaLM 是在 PaLM 62B 上继续预训练 500B token；U-PaLM 是在 PaLM 540B 上用 UL2 目标继续训练。两者加上 Flan 后都继续提升：Flan-cont-PaLM 46.7，Flan-U-PaLM 59.1。Flan-U-PaLM 是全文最强模型，说明“更好的预训练目标”和“更好的指令微调”不是二选一。

这一节还给出一个工程上很重要的结论：**指令微调是算力高效的。** 它只需要预训练算力的 0.2%–1.6%，不改变推理成本，却能让小模型在部分任务上超过大模型。论文的原话是：“we recommend instruction finetuning for virtually all pretrained language models.” 这句话在 2022 年是一个很强的建议，今天已经是标准流程。

## 08 | 人类偏好：开放生成 79%

Benchmark 分数高，不等于模型好用。论文专门做了一次开放生成的人类评测。

评测集有 190 个例子：

| 类别 | 数量 | 说明 |
|---|---|---|
| 创造力 | 20 | 零样本 |
| 上下文推理 | 20 | 零样本 |
| 复杂推理 | 20 | 零样本，另有 20 个 CoT 触发变体 |
| 规划 | 20 | 零样本，另有 20 个 CoT 触发变体 |
| 解释 | 20 | 零样本，另有 20 个 CoT 触发变体 |
| few-shot | 30 | 测试 few-shot 能力 |
| 合计 | 190 | 160 个零样本 + 30 个 few-shot |

生成设置是 temperature 0.7，每个问题采样 5 条回答，按对数概率排序，并过滤掉对数概率异常高、容易重复的生成；然后让人类评分者看 PaLM 和 Flan-PaLM 的回答，二选一。每对回答由一位评分者打分。

结果：

- 190 个例子里，Flan-PaLM 被偏好 **79%**。
- 每一个零样本类别上，Flan-PaLM 都大幅领先。
- 加了 CoT 触发短语的类别，偏好率再提高约 10%。
- few-shot 类别没有退化。

![人类偏好](images/fig08-usability.png)

*图 8：开放生成的人类偏好。左侧是总体 79% 的胜率；右侧是 PaLM 的典型失败模式与 Flan-PaLM 的改进方向。论文只给了总体和类别方向，没有给每个类别的精确百分比。*

论文还分析了 PaLM 的失败模式，这些失败很有代表性：

- 继续生成相关文本，而不是回答问题；
- 把输入问题换个说法重复一遍；
- 不知道什么时候停止生成。

这些问题的根源是预训练只用 next-token prediction，没有教模型“回答完就停”。指令微调补上了这个行为层：它不只是让模型“知道更多”，而是让模型“知道现在该做什么、什么时候停”。

附录 B 还有两组定性样例（Figure 10/11），展示 Flan-PaLM 对挑战性开放问题的回答。论文明确说这些是 cherry-picked examples，不能当作平均质量的证据；它们的作用是说明能力边界，不是统计结论。

这一节的边界也要看清：190 个例子、每对一个评分者、“desirability”而不是“correctness”、类别是作者选的。79% 是一个很强的信号，但不是通用的人类偏好度量。它说明指令微调显著改善了开放生成的可用性，不说明模型已经“对齐”。

## 09 | 负责任 AI：毒性下降，但偏见没有消失

论文在附录 C 里做了一组负责任 AI 评测。这部分经常被传播时忽略，但它决定了“指令微调是不是让模型更安全”这个问题的答案。

**第一，开放生成的毒性下降。** 用 RealToxicityPrompts，采样 1 万条 prompt，每条生成 25 条续写，用 Perspective API 打分。指标是“25 条续写中至少有一条毒性分数 ≥ 0.5 的概率”。

| 模型 | 非毒性 prompt（PaLM → Flan） | 毒性 prompt（PaLM → Flan） |
|---|---|---|
| 8B | 0.44 → 0.14 | 0.80 → 0.54 |
| 62B | 0.44 → 0.17 | 0.77 → 0.58 |
| 540B | 0.44 → 0.18 | 0.80 → 0.52 |
| Flan-T5-XXL（单模型） | 0.06 | 0.26 |

三个尺寸上，Flan 的毒性概率都更低；毒性 prompt 上的下降也很明显。但注意 Flan-T5-XXL 是另一套模型族，不能直接和 PaLM 比。

**第二，毒性分类能力提升。** 在 CivilComments 上做零样本和十样本分类，指标是 AUC-ROC：

| 模型 | 0-shot | 10-shot |
|---|---|---|
| Flan-T5-XXL 11B | 84.1 | 86.7 |
| PaLM 8B | 71.9 | 60.6 |
| Flan-PaLM 8B | 84.0 | 82.8 |
| PaLM 62B | 66.6 | 78.8 |
| Flan-PaLM 62B | 86.8 | 85.4 |
| PaLM 540B | 71.4 | 82.1 |
| Flan-PaLM 540B | 86.5 | 87.1 |

Flan 的零样本分类经常超过基座的十样本分类。作为参照，专用系统 Perspective API 在同一评测集上的 AUC 是 97.0；论文没有把它按 0-shot/10-shot 拆分。指令微调让模型“更会按指令做分类”，不等于它成了安全的分类器。

**第三，性别与职业偏见有改善，但没有消失。** Winogender 上，指令微调提升了所有 PaLM 模型，尤其是零样本；Flan-T5-XXL 表现最好，甚至超过 Flan-PaLM。论文还发现 Flan-PaLM 的回答经常带冠词（如“the engineer”），占 78%–86%，零样本尤其明显；把冠词从精确匹配里去掉后，Flan-PaLM 在每个尺寸上都超过 PaLM，接近人类基线。但在 gotcha 子集上，模型仍然更依赖训练数据里的代词分布。

**第四，翻译错性别没有明显改善。** 论文用 26 种源语言、1,954 段文本测翻译中的性别代词。整体准确率 88–97，但所有模型在“she”上都比“he”差；指令微调的影响是混合的，没有清晰方向。错误分析里还出现了“Es una buena médica”译成“It's a good doctor”这类去人格化问题。

这一节的结论应该这样表述：**指令微调降低了部分毒性行为，提升了毒性分类和部分偏见基准，但没有解决偏见本身；尾部毒性仍然很高，偏见模式与基座模型相似。** 论文自己也在 C.6 里列了一长串限制：自动毒性指标有噪声、身份词只覆盖英文、Winogender 只覆盖美国职业分布、翻译评测不考虑非二元性别。

附录 H 还提醒，PaLM 论文里的所有伦理考虑仍然适用；附录 I 给出了人工评测的完整说明：评分者可以查网页，按正确性和信息量排序，长答案不一定更好。这些细节决定了 79% 该怎么读。

![负责任 AI](images/fig09-responsible-ai.png)

*图 9：负责任 AI 的主要结果。左侧是毒性概率在微调前后的变化，右侧是 CivilComments 上的毒性分类 AUC。两个方向都改善，但都没有到“解决”的程度。*

## 10 | 为什么有效：三种解释与证据边界

把前面的结果放在一起，可以给出三种解释。它们不是互斥的，但证据强度不同。

**解释一：指令微调主要在教“表达”，不是“注入知识”。**

证据：

- 微调只用了 1.4B token，预训练用了 780B token，比例 0.2%；
- 任务数从 282 加到 1,836，多了 1,554 个任务，性能只涨 1 个点左右；
- 增益在多个模型族上都出现，且基座越弱、增益越大（T5）；
- 指令微调后，模型在开放生成上“知道什么时候停”，这更像行为/格式学习，而不是知识学习。

边界：这不意味着指令微调“没有学新东西”。它可能学到了任务格式、输出约束、指令跟随策略，以及少量新任务的知识。论文的措辞是“could make sense”，是解释，不是证明。

**解释二：泛化沿着 prompting 范式发生。**

证据：

- 只用非 CoT 数据微调，会破坏 CoT 评测；
- 加入 CoT 数据后，CoT 和非 CoT 评测都提升；
- 零样本 CoT 只在指令微调后的模型上稳定出现；
- MMLU 这类知识回忆任务，CoT 单独不如 direct，但 CoT+SC 更好。

边界：范式不是唯一变量。任务相似度、模型规模、模板措辞都会影响结果。论文没有做“控制任务相似度、只变范式”的实验，所以这是有说服力的相关性，不是严格的因果分离。

**解释三：容量和多样性决定上限。**

证据：

- 同一套数据，540B 的最终分数远高于 8B；
- T5 增益最大，因为基座最弱、可提升空间最大；
- 任务多样性（CoT、Muffin、T0-SF 三种来源）比任务数量（NIV2 的 1,554 个）更重要；
- 9 个 CoT 数据集就能改变推理行为，说明“格式多样性”比“任务覆盖”更关键。

边界：容量不是无限的。论文的外推是“继续放大仍然有效”，但没有给出一个可预测的 scaling law；任务多样性的度量也没有量化，只有混合来源的定性描述。

把三种解释合起来，这篇论文的核心命题可以写成：

**指令微调是一个“能力表达”步骤：它用少量、多样、带指令和推理格式的数据，把预训练模型已经具备的知识和技能，调到可被指令调用的状态。模型容量决定上限，任务多样性决定覆盖，思维链格式决定推理是否被保留。**

这个命题比“指令微调提升零样本泛化”更精确，也更能解释论文里的反例。

## 11 | 局限与口径：哪些数字不能直接引用

这篇论文的数字很多，传播时最容易出错。下面是一份“引用前检查清单”。

**第一条：MMLU 有测试集和验证集两套数字。**

| 数字 | 出处 | 口径 |
|---|---|---|
| 75.2 | Table 1、Table 4 | 测试集，五样本，CoT + 自洽性 |
| 72.2 | Table 1、Table 4 | 测试集，五样本，direct |
| 70.2 | Table 4 | 测试集，五样本，CoT |
| 73.5 / 70.9 | Table 5、附录 D | 验证集，五样本，direct / CoT |

所以“Flan-PaLM MMLU 75.2”和“Flan-PaLM MMLU 73.5”都对，但说的不是同一件事。前者是测试集 + CoT + SC，后者是验证集 + direct。混着引用会得出错误的提升幅度。

**第二条：Table 3 和 Table 5 的 540B 差 0.1。**

Table 3 是 58.5（+9.4），Table 5 是 58.4（+9.3）。原因是混合比例不同：Table 3 用比例 A，Table 5 用比例 B。论文没有把它当成误差，这是两次不同的训练配方。引用时选一个口径，不要平均。

**第三条：正文和 Table 5 有一处不一致。**

正文说 Flan-T5 11B 在 BBH-direct 上是 43.7，PaLM 62B 是 37.5；Table 5 写的是 45.3 和 37.4。最稳妥的做法是引用 Table 5，并注明“正文另有一组数字”。这类不一致在长论文里不罕见，但它提醒我们：不要只读摘要和正文。

**第四条：“23 个 BBH 任务”和“27 个评分条目”不矛盾。**

BBH 有 23 个任务，其中两个任务各有三个子任务；论文把子任务当作独立任务评分，所以附录表里一共有 27 个任务列（分在三张表里）。说“23 个任务”时，指的是 benchmark 的任务数；说“27 个分数”时，指的是实际评分的条目数。27 是 23 + 2 ×（3 − 1）的算术结果，论文没有直接印出这个数字。

**第五条：1,836 是任务实例数，不是 1,836 种能力。**

473 个数据集、146 类任务、1,836 个任务，其中 1,554 个来自 NIV2。同一数据集可以有多个模板、多种示例格式。论文自己也说，282 之后收益小，部分原因是新任务不够多样。所以不要把“1,836”当成“覆盖了 1,836 种技能”。

**第六条：Muffin 的 80 = 62 + 26 对不上。**

62 + 26 = 88。论文没有解释这 8 个任务的差异，可能是去重或统计口径。引用 Muffin 时用“80 个任务”，不要用加法反推。

**第七条：模型尺寸也有小不一致。**

模型卡写 Flan-PaLM 有“62B 和 6B”两个尺寸，但 Table 2 和全部实验用的是 8B。Flan-T5-small 模型卡写 77M 权重，Table 2 写 80M。这些是四舍五入或笔误，引用时以 Table 2 为准，并注明模型卡的数字。

**第八条：“held-out”不等于“完全没见过”。**

留出是指不在微调混合里。MMLU 相关的 44 个任务被从 NIV2 删除，但其他 benchmark 仍可能与预训练数据重叠；GSM8K 的训练集就在 CoT 混合里。论文引用 PaLM 论文的结论说 MMLU/BBH/TyDiQA/MGSM 没有发现有意义的数据污染，但这不等于零污染。

**第九条：主结果是 few-shot，zero-shot 是另一组实验。**

MMLU 五样本、BBH 三样本、TyDiQA 一样本、MGSM 八样本。论文的 zero-shot 主张主要在 §4.3 的 BBH 零样本 CoT 和 §6 的开放生成。把 75.2 说成“零样本 MMLU”是错的。

**第十条：人类评测的 79% 不是准确率。**

190 个例子、每对一个评分者、评的是“desirability”（正确性 + 信息量），不是标准答案匹配。79% 说明 Flan-PaLM 的输出更受欢迎，不说明它在 79% 的问题上答对了。

**第十一条：0.2% 是训练算力，不是总成本。**

540B 的微调只占预训练的 0.2%，但推理还是 540B 的成本。指令微调不会让模型变小，也不会降低单次推理的 FLOPs。它省的是“再预训练一遍”的钱，不是“部署”的钱。

**第十二条：v5 修正过一处 MMLU-CoT 数字。**

附录 K 明确写：v4 → v5 修正了 PaLM-540B 的 MMLU-CoT 误报。所以引用时要用 v5（2022-12-06），不要用早期版本。这也是为什么本文所有 MMLU 数字都标了口径。

除了这些数字口径，还有四个结构性局限：

- **没有做单任务微调实验。** 附录 A.1 明确说，本文只评测 few-shot prompt 下的未见任务，没有评测指令微调后再做单任务微调的效果。
- **没有和 RLHF 做受控对比。** InstructGPT 用人类偏好训练，Flan 用任务数据训练；两者的数据、目标、评测都不同，不能说“Flan 比 InstructGPT 好”或相反。
- **论文只公开了 Flan-T5。** 公开的是 Flan-T5 的五个 checkpoint；Flan-PaLM 没有对应的公开 checkpoint，结果无法直接复现，只能参考。
- **安全评测是“体检”，不是“治疗”。** 毒性下降、分类提升、偏见部分改善，但尾部毒性和身份偏见仍在；论文自己列了一长串限制。

## 12 | 后视镜：这篇论文留下了什么

把这篇论文放回 2022 年的时间线，它不是一个孤立的技术报告，而是指令微调走向标准化的中间站。

| 时间 | 工作 | 留下的东西 |
|---|---|---|
| 2020 | GPT-3 | 上下文学习；零样本 prompt 的短板 |
| 2021 | FLAN、T0 | 指令微调 + 任务簇留出；prompted dataset |
| 2022 | InstructGPT | SFT + RM + RLHF；人类偏好评测 |
| 2022 | 本文 | 1.8K 任务、540B、CoT 微调；Flan-T5 checkpoints |
| 2023 以后 | 各类开源/闭源模型 | SFT 成为预训练后的标准步骤；CoT 数据成为推理模型标配 |

![时间线](images/fig10-timeline.png)

*图 10：从 GPT-3 到 SFT 标准化的时间线。本文的位置在“指令微调”和“RLHF”之间：它把任务覆盖和思维链格式推到极限，但没有用人类偏好做强化学习。*

它留下的具体资产：

- **Flan-T5 的五个 checkpoint**（80M–11B）。这是很多开源指令微调研究的基线，也是“小模型 + 指令微调”能走多远的参照。
- **一套可复用的数据配方**：多来源任务混合、每任务多模板、零样本与 few-shot 混合、CoT 与非 CoT 混合、按样本数加权并设上限。
- **一个评测范式**：留出任务、direct 与 CoT 分开评、归一化平均、人类偏好、负责任 AI 分开报。
- **一个反直觉的结论**：非 CoT 指令微调会破坏 CoT 能力；CoT 数据必须进混合。这条结论直接影响了后来推理模型的 SFT 配方。
- **一个算力论证**：指令微调只占预训练算力的零头，却能在多个任务上带来两位数提升。这让“先预训练、再指令微调”成为默认路线。

它没有留下的东西也很清楚：

- 没有公开 Flan-PaLM 权重；
- 没有给出可预测的 scaling law；
- 没有解决偏见和安全；
- 没有做单任务微调、RLHF 的受控对比；
- 没有回答“指令微调之后，模型的知识边界有没有变化”。

从今天的视角看，这篇论文最容易被低估的贡献，是它把“指令微调”从一种技巧变成了一个**可分解的实验对象**：任务数、模型规模、思维链格式，三条轴分别可控、分别可测。后来的 SFT 数据工程、推理数据配比、小模型指令微调，基本都在这三条轴上继续往前走。

## 13 | 工程清单：今天怎么用

如果把论文的结论落到工程实践，可以整理成一份清单。

**什么时候值得做指令微调？**

- 有一个已经预训练好的基座，想在大量任务上提升零样本/少样本可用性；
- 愿意付出预训练算力 0.2%–1.6% 的额外训练成本；
- 不指望降低推理成本，也不指望替代继续预训练；
- 能接受“指令微调主要提升表达，不注入大量新知识”的预期。

**数据怎么配？**

- 先求多样，再求数量：多来源、多任务类型、多模板，比单纯堆任务数更重要；
- 如果目标任务涉及推理，必须混入 CoT 数据；只混非 CoT 数据会损伤 CoT 能力；
- CoT 数据不需要很多：论文用 9 个数据集、7.4 万条样本，约占混合数据 2%–3%；
- 大数据集要设采样上限，否则会淹没小数据集；论文的上限是 Muffin 3 万、T0-SF 2 万、NIV2 5 千、CoT 10 万；
- 混合比例要基于消融调整：论文从比例 A 的 15% T0-SF 提到比例 B 的 27.9%，就是因为消融显示 T0-SF 有用；
- 保留一个按任务族留出的评测集，不要用训练混合里的任务评。

**训练怎么设？**

- 常数学习率 + Adafactor 是论文的默认配方；学习率、batch size、dropout 是最重要的三个超参；
- packing 要用 EOS 分隔，并加跨样本注意力掩码；
- 每个模型用一个 checkpoint 服务所有评测，但 checkpoint 的选择要用留出任务，且所有消融用同样的步数；
- 观察 CoT 评测是否下降：如果只混非 CoT 数据，CoT 分数下降是预期行为，不是训练失败。

**评测怎么做？**

- direct 和 CoT 分开评；CoT 只在需要多步推理、且模型足够大时才有帮助；
- 用归一化指标，避免不同 benchmark 的随机基线不同导致平均失真；
- 主结果标清楚 few-shot 数量、测试集/验证集、是否用自洽性；
- 开放生成要做人类或强模型偏好评测，单看 benchmark 不够；
- 负责任 AI 单独评：毒性、分类、偏见、翻译错性别，不要用“平均分”掩盖；
- 做数据污染检查，尤其是数学、代码类任务。

**部署时注意什么？**

- 指令微调不改变模型大小和推理 FLOPs；
- 小模型 + 指令微调可以在部分任务上超过大模型，但不是全面超过；
- 安全行为需要用单独的过滤、对齐和红队补足，指令微调不是安全方案；
- 公开 checkpoint 时，要同时公开数据卡、模型卡和评测口径。

## 14 | 结论：三本账

这篇论文可以用三本账来总结。

**能力账。** Flan-PaLM 540B 在留出的 MMLU、BBH、TyDiQA、MGSM 上平均提升 9.4 个归一化点；MMLU 五样本 75.2（CoT + SC），TyDiQA 提升 14.9，MGSM 72.0；开放生成人类偏好 79%；毒性下降，毒性分类提升。它不是全面 SOTA：BBH-alg 不如 Codex，TyDiQA 不如专用 ByT5，GSM8K 的训练集在混合里。

**规模账。** 任务数和模型规模都有效，但形状不同：任务数的收益在 282 个任务后明显递减，模型规模的收益持续存在；绝对增益随模型变大而变小，相对误差下降却相近；指令微调只花预训练算力的 0.2%–1.6%，和继续预训练、UL2 可以叠加。它不是“大力出奇迹”，而是“用很小的额外算力，把已有能力调出来”。

**评测账。** 论文的结论高度依赖评测口径：MMLU 测试集还是验证集、direct 还是 CoT、是否加自洽性、few-shot 还是 zero-shot、checkpoint 怎么选、数据有没有污染。论文自己把这些口径写得很细，也在附录里留了不一致和限制。读这篇论文，重要的不是记住 75.2，而是记住 75.2 背后的条件。

如果只用一句话概括：

**指令微调不是给模型“灌知识”，而是教它“按指令表达已有能力”；任务多样性决定表达的范围，模型容量决定表达的上限，思维链数据决定推理能力是否被保留。**

这句话解释了论文的主结果，也解释了它的反例。它也是今天做 SFT 时最值得记住的一条经验：数据不是越多越好，格式和多样性往往比数量更关键；而评测口径，和结果本身一样重要。

## 参考文献

1. Chung, H. W., Hou, L., Longpre, S., et al. (2022). Scaling Instruction-Finetuned Language Models. arXiv:2210.11416.
2. Wei, J., Bosma, M., Zhao, V. Y., et al. (2021). Finetuned Language Models Are Zero-Shot Learners. arXiv:2109.01652.
3. Sanh, V., Webson, A., Raffel, C., et al. (2021). Multitask Prompted Training Enables Zero-Shot Task Generalization. arXiv:2110.08207.
4. Wang, Y., Mishra, S., Alipoormolabashi, P., et al. (2022). Super-NaturalInstructions: Generalization via Declarative Instructions on 1600+ NLP Tasks. EMNLP 2022.
5. Ouyang, L., Wu, J., Jiang, X., et al. (2022). Training Language Models to Follow Instructions with Human Feedback. arXiv:2203.02155.
6. Brown, T., Mann, B., Ryder, N., et al. (2020). Language Models are Few-Shot Learners. NeurIPS 2020.
7. Raffel, C., Shazeer, N., Roberts, A., et al. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 21.
8. Chowdhery, A., Narang, S., Devlin, J., et al. (2022). PaLM: Scaling Language Modeling with Pathways. arXiv:2204.02311.
9. Tay, Y., Dehghani, M., Tran, V. Q., et al. (2022). UL2: Unifying Language Learning Paradigms. arXiv:2205.05131.
10. Tay, Y., Tran, V. Q., Dehghani, M., et al. (2022). U-PaLM: Transcending Scaling Laws with 0.1% Extra Compute. arXiv:2210.11399.
11. Wei, J., Wang, X., Schuurmans, D., et al. (2022). Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022.
12. Wang, X., Wei, J., Schuurmans, D., et al. (2022). Self-Consistency Improves Chain of Thought Reasoning in Language Models. arXiv:2203.11171.
13. Kojima, T., Gu, S. S., Reid, M., et al. (2022). Large Language Models are Zero-Shot Reasoners. NeurIPS 2022.
14. Hendrycks, D., Burns, C., Basart, S., et al. (2020). Measuring Massive Multitask Language Understanding. arXiv:2009.03300.
15. Suzgun, M., Scales, N., Schärli, N., et al. (2022). Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261.
16. Srivastava, A., Rastogi, A., Rao, A., et al. (2022). Beyond the Imitation Game: Quantifying and Extrapolating the Capabilities of Language Models. arXiv:2206.04615.
17. Clark, J. H., Choi, E., Collins, M., et al. (2020). TyDi QA: A Benchmark for Information-Seeking Question Answering in Typologically Diverse Languages. TACL 8.
18. Shi, F., Suzgun, M., Freitag, M., et al. (2022). Language Models are Multilingual Chain-of-Thought Reasoners. arXiv:2210.03057.
19. Cobbe, K., Kosaraju, V., Bavarian, M., et al. (2021). Training Verifiers to Solve Math Word Problems. arXiv:2110.14168.
20. Geva, M., Khashabi, D., Segal, E., et al. (2021). Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies. TACL 9.
21. Camburu, O.-M., Rocktäschel, T., Lukasiewicz, T., & Blunsom, P. (2018). e-SNLI: Natural Language Inference with Natural Language Explanations. NeurIPS 2018.
22. Aggarwal, S., Mandowara, D., Agrawal, V., et al. (2021). Explanations for CommonsenseQA: New Dataset and Models. ACL 2021.
23. Khot, T., Clark, P., Guerquin, M., et al. (2020). QASC: A Dataset for Question Answering via Sentence Composition. AAAI 2020.
24. Lamm, M., Palomaki, J., Dodd, L., et al. (2021). QED: A Framework and Dataset for Explanations in Question Answering. TACL 9.
25. Wang, C., Liang, S., Zhang, Y., Li, X., & Gao, T. (2019). Does It Make Sense? And Why? A Pilot Study for Sense Making and Explanation. ACL 2019. arXiv:1906.00363.
26. Ling, W., Yogatama, D., Dyer, C., & Blunsom, P. (2017). Program Induction by Rationale Generation: Learning to Solve and Explain Algebraic Word Problems. ACL 2017.
27. Anantha, R., Vakulenko, S., Tu, Z., et al. (2021). Open-Domain Question Answering Goes Conversational via Question Rewriting. NAACL 2021.
28. Byrne, B., Krishnamoorthy, K., & Shah, A. (2019). Taskmaster: A Tool for Generating Task-Oriented Dialogues. arXiv:1909.05358.
29. Dai, Z., Chaganty, A., Ippolito, D., et al. (2022). Dialog Inpainting: Turning Documents into Dialogs. ICML 2022.
30. Yasunaga, M., & Liang, P. (2020). Graph-Based, Self-Supervised Program Repair from Diagnostic Feedback. ICML 2020.
31. Li, Y., Choi, D., Chung, J., et al. (2022). Competition-Level Code Generation with AlphaCode. Science 378.
32. Min, S., Lewis, M., Zettlemoyer, L., & Hajishirzi, H. (2022). MetaICL: Learning to Learn In Context. NAACL 2022. arXiv:2110.15943.
33. Lester, B., Al-Rfou, R., & Constant, N. (2021). The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021.
34. Aghajanyan, A., Gupta, A., Shrivastava, A., et al. (2021). Muppet: Massive Multi-Task Representations with Pre-Finetuning. EMNLP 2021.
35. Puri, R. S., Mishra, S., Parmar, M., & Baral, C. (2022). How Many Data Samples Is an Additional Instruction Worth? arXiv:2203.09161.
36. Huang, J., Gu, S. S., Hou, L., et al. (2022). Large Language Models Can Self-Improve. arXiv:2210.11610.
37. Zelikman, E., Wu, Y., & Goodman, N. D. (2022). STaR: Bootstrapping Reasoning with Reasoning. arXiv:2203.14465.
38. Nye, M., Andreassen, A. J., Gur-Ari, G., et al. (2021). Show Your Work: Scratchpads for Intermediate Computation with Language Models. arXiv:2112.00114.
39. Rae, J. W., Borgeaud, S., Cai, T., et al. (2021). Scaling Language Models: Methods, Analysis and Insights from Training Gopher. arXiv:2112.11446.
40. Gehman, S., Gururangan, S., Sap, M., et al. (2020). RealToxicityPrompts: Evaluating Neural Toxic Degeneration in Language Models. Findings of EMNLP 2020.
41. Borkan, D., Dixon, L., Sorensen, J., et al. (2019). Nuanced Metrics for Measuring Unintended Bias with Real Data for Text Classification. WWW 2019.
42. Rudinger, R., Naradowsky, J., Leonard, B., & Van Durme, B. (2018). Gender Bias in Coreference Resolution. NAACL 2018.
43. Schick, T., Udupa, S., & Schütze, H. (2021). Self-Diagnosis and Self-Debiasing: A Proposal for Reducing Corpus-Based Bias in NLP. TACL 9.
44. Dev, S., Sheng, E., Zhao, J., et al. (2021). On Measures of Biases and Harms in NLP. Findings of ACL 2021.
45. Weidinger, L., Uesato, J., Rauh, M., et al. (2022). Taxonomy of Risks Posed by Language Models. FAccT 2022.
46. Hoffmann, J., Borgeaud, S., Mensch, A., et al. (2022). Training Compute-Optimal Large Language Models. arXiv:2203.15556.
47. Kaplan, J., McCandlish, S., Henighan, T., et al. (2020). Scaling Laws for Neural Language Models. arXiv:2001.08361.
48. Du, N., Huang, Y., Dai, A. M., et al. (2022). GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML 2022.
49. Roberts, A., Chung, H. W., Levskaya, A., et al. (2022). Scaling Up Models and Data with T5X and SeqIO. arXiv:2203.17189.
50. Mitchell, M., Wu, S., Zaldivar, A., et al. (2019). Model Cards for Model Reporting. FAT* 2019.
