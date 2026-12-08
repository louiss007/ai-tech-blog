# 大模型是推理老师：把 175B 的思维链教给 0.3B

> 逐节拆解 Ho、Schmid、Yun 2023 年 ACL 论文 Large Language Models Are Reasoning Teachers
>
> 适合读者：想搞懂“推理蒸馏”到底怎么落地、以及论文数字该怎么读的人

2022 年，思维链（Chain of Thought，CoT）给大模型推理指了一条路：在示例里把答案改写成一步步推导，模型就会跟着一步步算。同年，Zero-shot-CoT 又把这个前提砍掉一半：不用示例，只在问题后面加一句 “Let's think step by step.”，大模型也能展开推理。

但这两条路都有一个共同的成本：**推理时得有一个足够大的模型**。Wei 等人的 Few-shot-CoT 在 PaLM 540B 上把 GSM8K 从 17.9% 拉到 58.1%；Kojima 等人的 Zero-shot-CoT 在 540B 上把 GSM8K 拉到 43.0%。数字很好看，部署很昂贵。100B 以上的模型，不是每个团队都养得起，更不是每个场景都适合在线调用。

2023 年的 ACL 论文里，KAIST 的 Namgyu Ho、Laura Schmid、Se-Young Yun 换了一个问法：**能不能让 175B 的大模型当老师，把它“一步步想”的过程写成训练数据，教一个 0.3B–6.7B 的小模型学会推理？**

他们的方法叫 **Fine-tune-CoT**。三步：老师用 Zero-shot-CoT 生成理由，按最终答案过滤，拿剩下的“问题 → 理由 → 答案”微调学生。在此基础上再加一个扩展：同一道题让老师采样多条不同的理由，过滤后全部保留，叫 **diverse reasoning**。

三个数字先记住：

- **5.00 → 33.33 → 53.33**：GPT-3 6.7B 学生在 MultiArith 上的准确率。Zero-shot-CoT 只有 5.00，Fine-tune-CoT 到 33.33，加 diverse reasoning 到 53.33；
- **6.11 → 23.89**：0.3B 学生在 MultiArith 上的 Fine-tune-CoT 与 +diverse。23.89 已经高于 6.7B 学生直接用 Zero-shot-CoT 的 5.00；
- **100.00 vs 92.67**：1.3B 学生在 Coin Flip 上做到 100.00，超过 175B 老师的 92.67。

这不是一篇“小模型全面超过大模型”的论文。它更像一份**数据配方**：老师的能力怎么变成学生的数据、数据要多少条、质量怎么控、什么任务能教会、什么任务教不会。论文自己明确说：方法不是 state-of-the-art，在 GSM8K、AQUA 这些难题上，学生仍然很弱。

但这份配方很重要。它把“推理能力”从“必须有一个大模型在线”变成了“可以在开发期用一次大模型，之后只部署小模型”。今天常见的“用强模型生成推理链，再蒸馏给小模型”的做法，都能在这篇论文里找到早期、干净、可复现的版本。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Large Language Models Are Reasoning Teachers |
| 作者 | Namgyu Ho、Laura Schmid、Se-Young Yun |
| 机构 | KAIST |
| 发表 | ACL 2023（Long Papers），pp. 14852–14882；arXiv:2212.10071v2（2023-06-13） |
| 方法 | Fine-tune-CoT：老师生成零样本 CoT 理由，按答案过滤，微调小模型 |
| 老师 | InstructGPT text-davinci-002（175B）；对比实验还用 davinci、text-davinci-001/003 |
| 学生 | GPT-3 ada/babbage/curie（0.3B/1.3B/6.7B）；T5/Flan-T5（60M/220M/700M）；GPT-2（124M/355M/774M） |
| 数据 | 12 个推理数据集，四类：算术、常识、符号、其他逻辑 |
| 关键结果 | 6.7B MultiArith 5.00→33.33，+diverse 53.33；0.3B +diverse 23.89；1.3B Coin Flip 100.00 |
| 代码 | github.com/itsnamgyu/reasoning-teacher |

论文的一句话结论是：

**一个足够大的老师模型，用任务无关的 Zero-shot-CoT 生成的推理样本，经过答案过滤后，可以微调出会做多步推理的小模型；同一道题生成多条不同理由，还能显著提升教学效果。**

先把五个概念摆清楚。论文 Table 2 用四个维度区分它们：是否更新模型、是否输出 CoT、是否利用训练样本、是否利用老师。

| 设置 | 示例 | 模型更新 | CoT 输出 | 样本利用 | 老师 |
|---|---|---|---|---|---|
| Zero-shot | 无 | 否 | 否 | 否 | 否 |
| Zero-shot-CoT | 无 | 否 | 是 | 否 | 否 |
| Few-shot-CoT | 有，带推理 | 否 | 是 | 少量 | 否 |
| Fine-tune | 无 | 是 | 否 | 是 | 否 |
| Fine-tune-CoT | 无 | 是 | 是 | 是 | 是 |

五个设置里，只有 Fine-tune-CoT 同时做到：**更新学生、输出推理、利用任意数量训练样本、借助老师能力**。它不是“没有老师”：老师仍然在造数据时出现，只是不在推理时出现。

如果按论文结构读，本文的对应关系是：

| 论文部分 | 内容 | 本文对应 |
|---|---|---|
| §1 Introduction | 问题、方法、主结果 | 00–01 |
| §2 Related Work | prompting、CoT、知识蒸馏 | 01、12 |
| §3 Fine-tune-CoT | 三步流程、diverse reasoning | 02–03 |
| §4 Experiments | 12 个任务、四类模型、四条 scaling 轴 | 04–07 |
| §4.2 Analysis | 样本研究、过滤、长度、模板 | 08–09、11 |
| §5 Discussion | 可及性、可行性、权衡、涌现 | 10–12 |
| §6–7 Conclusion / Limitations | 结论、局限 | 13、17 |
| Appendix A–G | 生成、数据、模型、样本、消融、成本、开源 | 02–10 |
| 本文补充 | 后视镜与工程清单 | 14–15 |

## 01 | 背景：CoT 的三笔账

CoT 的成功有一个隐含前提：模型要足够大。Wei 等人的实验里，CoT 在 100B 级别才明显有效；在更小的模型上，写出一步步推理反而可能拖累准确率。Zero-shot-CoT 把“示例”这笔账省掉了，但没有省掉“大模型”这笔账：Kojima 等人的主结果仍然建立在 InstructGPT 和 PaLM 540B 上。

如果想让小模型也会推理，最直接的办法是微调。但标准微调只教“问题 → 答案”，不教“怎么想”。Talmor 等人在 2018 年就发现，小模型在 CommonsenseQA 这类需要推理的任务上，微调的效果有限。另一条路是人工写推理步骤再微调：Nye 等人的 scratchpad、Cobbe 等人的 GSM8K 验证器，都证明了“教中间步骤”有效，但代价是**每个任务都要人工写高质量理由**，成本高、难扩展。

于是出现了一个空位：

| 路线 | 人工写理由 | 推理时用大模型 | 任务定制 | 小模型可用 |
|---|---|---|---|---|
| Few-shot-CoT | 要写示例 | 要 | 要 | 否 |
| Zero-shot-CoT | 不要 | 要 | 少量 | 否 |
| 人工理由微调 | 要写理由 | 不要 | 要 | 是 |
| Fine-tune-CoT | 不要 | 只在造数据时 | 不要 | 是 |

Fine-tune-CoT 想同时拿到后两列的优点：**不需要人工理由，也不需要在线大模型**。它把“老师的推理”当成一种可以离线生产、过滤、复用的数据。

这里有一个容易被忽略的定位问题：它和经典知识蒸馏（Knowledge Distillation，KD）不完全一样。经典 KD 通常让学生拟合老师的 logits 或输出分布；Fine-tune-CoT 学的是老师的**推理文本结构**，损失仍然是标准的自回归下一 token 预测。论文在 §2 和 §7.4 反复强调这一点：老师的角色是“教中间推理”，不是“提供软标签”。

论文自己列了三项贡献：

1. 提出 Fine-tune-CoT，一个任务无关的、用老师生成的 CoT 理由微调小模型的方法；
2. 提出 diverse reasoning，同一道题生成多条不同理由，在不增加人工标注的前提下提升学生；
3. 在 12 个任务、多个模型家族上做系统评估，并分析过滤、长度、模板、成本、涌现等细节。

## 02 | 方法：三步流水线

Fine-tune-CoT 的流程可以压成三步。论文 Figure 2 画得很清楚，本文重画为图 1。

| 步骤 | 输入 | 操作 | 输出 |
|---|---|---|---|
| ① 推理生成 | 问题 q_i + Zero-shot-CoT 提示 | 老师生成理由 r̂_i 和答案 â_i | 一条完整 CoT |
| ② 筛选与重排 | (q_i, r̂_i, â_i, a_i) | 比较 â_i 与 a_i，正确则保留 | prompt “q_i ###” + completion “r̂_i --> a_i END” |
| ③ 微调 | 重排后的样本 | 自回归语言模型目标 | 学生模型 |

![Fine-tune-CoT 三步流水线](images/fig01-pipeline.png)

*图 1：Fine-tune-CoT 的三步。老师只在第 1 步出现；第 2 步按最终答案过滤并重排格式；第 3 步用标准自回归目标微调学生。底部的 diverse reasoning 是可选项，作用在第 1、2 步。*

**第 1 步：推理生成。** 对每个训练样本 S_i = (q_i, a_i)，用 Zero-shot-CoT 提示老师：

```text
Q: <q_i>. A: Let's think step by step.
```

老师接着生成理由 r̂_i，并在 Zero-shot-CoT 的第二段提示下给出最终答案 â_i。完整文本形如：

```text
Q: <q_i>. A: Let's think step by step. <r̂_i> Therefore, the answer is <â_i>
```

注意，Zero-shot-CoT 本身就是两段式：第一段展开推理，第二段抽答案。所以每生成一条理由，老师至少要调用两次。论文默认用贪心解码，保证同样的输入得到同样的输出；只有 diverse reasoning 才改用温度采样。

**第 2 步：筛选与重排。** 把老师的最终答案 â_i 与真实答案 a_i 比较，相等就保留，不等就丢弃。论文明确说，这会损失一部分训练样本。过滤之后，把 (q_i, r̂_i, a_i) 重排成 prompt-completion 对：

| 对象 | Prompt | Completion |
|---|---|---|
| 老师（Zero-shot-CoT） | `Q: <q_i>. A: Let's think step by step.` | `<r̂_i> Therefore, the answer is <â_i>` |
| 学生（Fine-tune-CoT） | `<q_i> ###` | `<r̂_i> --> <a_i> END` |
| 学生（vanilla fine-tune） | `<q_i> ###` | `<a_i> END` |

用 `###`、`-->`、`END` 这些特殊字符，而不是自然语言分隔符，是为了压缩序列长度、降低推理成本。论文做了初步检查，认为这对推理性能没有显著影响。这个细节看似工程化，但它体现了方法的一个目标：**让训练样本尽量短，把预算留给更多样本**。

**第 3 步：微调学生。** 用标准的自回归语言模型目标，也就是下一 token 预测，微调一个小模型。论文的主实验通过 OpenAI 微调 API 完成，默认超参数是 4 个 epoch，batch size 取训练样本数的 0.2% 并上限 256，学习率取预训练学习率的 0.05、0.1 或 0.2 倍（取决于 batch size），prompt 部分的损失权重设为 0.01。论文根据 API 定价推测，OpenAI 可能用了 LoRA 之类的参数高效微调，而不是全参更新。

开源模型则是全参微调：学习率 3e-4，batch size 8，最多 20 个 epoch，取 20 个 epoch 内最好的测试准确率。论文提醒，固定超参数可能让开源模型的结果被低估，因为不同数据集的最优学习率、batch size、epoch 数并不相同。

这里有两个读法上的提醒。

第一，**老师不是基座 GPT-3，而是 InstructGPT text-davinci-002**。论文选它，是因为它在 Zero-shot-CoT 上的推理表现更好。主实验之外，论文还比较了 davinci、text-davinci-001、text-davinci-003 作为老师的效果，见 §06。

第二，**过滤只看答案，不看推理**。这埋下了本文第 08 节要讲的“过滤悖论”：答案对的样本，推理不一定对。论文在 Date Understanding 上统计，27.6% 的“答案正确”老师样本，推理过程有错。

## 03 | Diverse reasoning：一题多解

复杂任务往往不止一条解法。56 减 24 再除以 4，可以先算 56−24=32，再算 32÷4=8；也可以先算 56÷4=14 和 24÷4=6，再算 14−6=8；最后都得到 8。论文的直觉是：如果老师能用不同的路径得到同一个答案，那么这些路径本身就是有价值的监督信号。

具体做法很直接：

1. 对同一道题 q_i，用温度采样（T = 0.7）让老师生成 D 条理由；
2. 每条理由都走 Zero-shot-CoT 的第二段，得到答案 â_ij；
3. 按答案过滤，保留所有 â_ij = a_i 的样本；
4. 把 D 条里正确的那些全部放进训练集。

论文把 D 叫作 **degree of reasoning diversity**。在 MultiArith 和 SVAMP 上，D 最大取 64；其他数据集取 8；GSM8K、AQUA、CommonsenseQA 这些大一些的数据集，因为资源限制没有做 diverse reasoning。

![Diverse reasoning：一题多解](images/fig02-diverse.png)

*图 2：同一道题，老师用 T=0.7 采样 D 条理由；每条都按答案过滤，正确的全部保留。右侧是 Table 1 口径下 D 带来的提升：6.7B MultiArith 33.33→53.33，SVAMP 12.67→30.33。*

为什么有效？论文给的解释是：复杂任务（type-2 任务）本来就可以有多条推理路径；老师的随机采样能覆盖这些路径；学生见到的不是“唯一正确答案”，而是“同一答案的多种走法”。这比只给学生一条理由，更接近“教会方法”，而不是“记住步骤”。

但 diverse reasoning 不是免费的。它的成本与 D、与原数据量都成线性关系：D 越大，老师调用越多；数据越多，总调用越多。论文在 §5.3 和 Appendix F 里把这笔账算得很清楚：它换来的是学生性能，或者说是“用老师推理成本换学生模型规模”。

这里有一个非常重要的口径差异，后面会反复用到：

- 论文正文说，6.7B 学生在 MultiArith 上通过 diverse reasoning 提升约 **26** 个点，在 SVAMP 上约 **17** 个点；
- 按 Table 1 的贪心基线算，6.7B MultiArith 是 33.33→53.33，提升 **20.0**；SVAMP 是 12.67→30.33，提升 **17.7**；
- 按 Figure 8 的 D=1 温度采样基线算，MultiArith 是 28.9→53.3，提升 **24.4**；SVAMP 是 13.3→30.3，提升 **17.0**。

三个数都对，但分母不同。正文的“+26”对应论文 Figure 3 里 D=1 的温度采样基线，不是 Table 1 的贪心基线。引用时最好写清楚是哪个口径，否则读者会以为 Table 1 的 33.33 是 +26 的起点。

## 04 | 实验设计：12 个任务、四类模型

论文在 12 个数据集上评测，覆盖四类推理任务。数据集的大小、答案格式、随机基线差别很大，这直接影响后面数字的读法。

| 类别 | 数据集 | 选项 | 训练/测试 | 划分 |
|---|---|---|---|---|
| 算术 | SingleEq | — | 356/152 | 70:30 |
| 算术 | AddSub | — | 276/119 | 70:30 |
| 算术 | MultiArith | — | 420/180 | 70:30 |
| 算术 | GSM8K | — | 7473/1319 | 原始 |
| 算术 | AQUA-RAT | 5 | 10000/254 | 自定义 |
| 算术 | SVAMP | — | 700/300 | 70:30 |
| 常识 | CommonsenseQA | 5 | 9741/1221 | 原始 |
| 常识 | StrategyQA | 2 | 1603/687 | 70:30 |
| 符号 | Last Letter | — | 350/150 | 70:30 |
| 符号 | Coin Flip | 2 | 350/150 | 70:30 |
| 逻辑 | Date Understanding | 5–6 | 258/111 | 70:30 |
| 逻辑 | Tracking Shuffled Objects | 3 | 525/225 | 70:30 |

几个数据集的细节值得单独说：

- **GSM8K** 用原始训练/测试划分，1319 道测试题；这是论文里最难的算术任务之一。
- **AQUA-RAT** 原始训练集很大，论文随机抽了 10000 条训练；测试集 254 条。
- **CommonsenseQA** 用原始划分，测试 1221 条；答案有 5 个选项。
- **StrategyQA** 是 Yes/No 二分类，但需要隐式多跳推理。
- **Last Letter** 和 **Coin Flip** 是 Kojima 等人提供的合成/半合成任务，答案空间小，规则明确。
- **Date Understanding** 和 **Tracking Shuffled Objects** 来自 BIG-bench，分别是日期推理和物体交换推理。

模型阵容如下：

| 角色 | 家族 | 规模 / API | 说明 |
|---|---|---|---|
| 老师 | InstructGPT | text-davinci-002（175B） | 默认老师；另有 davinci、text-davinci-001/003 |
| 学生 | GPT-3 | ada 0.3B / babbage 1.3B / curie 6.7B | 主实验；通过 API 微调 |
| 学生 | T5 | Small 60M / Base 220M / Large 700M | encoder-decoder |
| 学生 | Flan-T5 | 60M / 220M / 700M | 指令微调版 T5 |
| 学生 | GPT-2 | 124M / 355M / 774M | decoder-only |

基线有五个：Zero-shot、Zero-shot-CoT、Few-shot-CoT、vanilla Fine-tune、Fine-tune-CoT。生成设置是：所有方法默认贪心解码，只有 diverse reasoning 用 T=0.7；老师的最大理由长度 L_r 默认 128，学生的最大生成长度 L_p 默认 1024；答案清洗沿用 Kojima 等人的规则，数值题取第一个数字，多选题取第一个选项字母，Yes/No 取第一个 yes/no。

还有几个实验设计上的坑，论文自己标了出来：

- **没有误差棒。** 贪心解码是确定性的，所以 Zero-shot、Zero-shot-CoT、Fine-tune-CoT 的主结果没有误差棒；few-shot 只跑了一次，固定种子。开源模型的训练有随机性，论文报告的是 20 个 epoch 内最好的测试准确率，不同 epoch 之间波动明显。
- **数据划分可能泄漏模板。** 很多数据集是高度模板化的，按样本随机划分会让同一模板同时出现在训练和测试里，把“学推理”降级成“匹配模板”。论文在 Appendix E.3 做了模板划分的对照，见 §09。
- **开源模型超参数固定。** 所有开源模型用同一套学习率、batch size、epoch，可能不是每个数据集的最优设置；论文明确说，这会让开源模型的结果被低估。
- **老师是黑盒 API。** GPT-3 的微调细节不公开，论文只能根据定价推测使用了参数高效微调；这影响可复现性，但不影响方法本身。

## 05 | 主结果：小模型学会了什么

先看 6.7B 学生的主表。下表把 Zero-shot-CoT、Few-shot-CoT、vanilla fine-tune、Fine-tune-CoT、+diverse 和 175B 老师放在一起。

| 数据集 | Zero-shot-CoT | Few-shot-CoT | Fine-tune | Fine-tune-CoT | +D | 老师 |
|---|---|---|---|---|---|---|
| SingleEq | 1.32 | 22.37 | 24.34 | 20.39 | 24.34 | 82.24 |
| AddSub | 2.52 | 31.93 | 25.21 | 21.01 | 31.09 | 78.99 |
| MultiArith | 5.00 | 10.00 | 15.00 | 33.33 | 53.33 | 78.89 |
| GSM8K | 2.35 | 2.50 | 6.14 | 6.75 | — | 40.26 |
| AQUA-RAT | 21.26 | 15.75 | 15.35 | 24.02 | — | 34.25 |
| SVAMP | 1.33 | 11.33 | 20.67 | 12.67 | 30.33 | 64.67 |
| CSQA | 19.98 | 24.73 | 76.17 | 56.76 | — | 61.75 |
| Strategy | 51.09 | 54.68 | 65.21 | 55.02 | 58.22 | 53.57 |
| Last Letter | 0.00 | 0.67 | 32.67 | 52.67 | 62.00 | 56.00 |
| Coin Flip | 46.67 | 40.00 | 72.00 | 98.67 | 100.00 | 92.67 |
| Date | 15.32 | 12.84 | 14.41 | 60.36 | 83.78 | 73.87 |
| Shuffled | 31.11 | — | 33.78 | 64.44 | 73.33 | 50.22 |

*表中为 GPT-3 6.7B 学生；老师为 InstructGPT text-davinci-002 175B 的 Zero-shot-CoT；— 表示论文未报告（Few-shot-CoT 的 Shuffled 没有 prompt，diverse 的 GSM8K/AQUA/CSQA 因资源限制省略）。CSQA = CommonsenseQA，Strategy = StrategyQA，Date = Date Understanding，Shuffled = Tracking Shuffled Objects，+D = +diverse reasoning。*

![12 个任务的主结果](images/fig03-main-results.png)

*图 3：12 个任务上，Zero-shot-CoT、Fine-tune-CoT 与 +diverse 的位置。灰点到蓝点的距离是 Fine-tune-CoT 的增益，橙菱形是 +diverse；右侧数字是相对 Zero-shot-CoT 的变化。*

这张表要分几层读。

**第一层：Zero-shot-CoT 在小模型上几乎失效。** 6.7B 学生在 MultiArith 上只有 5.00，GSM8K 2.35，SVAMP 1.33，Last Letter 0.00。它在大模型上是“一句触发语”，在小模型上更像“一句废话”：模型会重复问题、生成不连贯的句子，或者干脆不按格式回答。论文的样本研究（Appendix D）把这类失败归为“重复问题、语义不理解、逻辑错误”。

**第二层：Fine-tune-CoT 把“不会”变成“会一点”。** 6.7B 学生在 12 个任务上全部高于 Zero-shot-CoT。提升较大的包括 Last Letter（0.00→52.67）、Date Understanding（15.32→60.36）、Coin Flip（46.67→98.67）、CSQA（19.98→56.76）、Shuffled Objects（31.11→64.44）、MultiArith（5.00→33.33）。这些任务的共同点是：**答案空间不大、数据分布清晰**，其中符号/逻辑任务尤其明显。

**第三层：它不是全面超过所有基线。** 先看 6.7B 与各基线的胜负关系：

| 对比对象（6.7B） | 结论 | 说明 |
|---|---|---|
| Zero-shot-CoT | 12/12 胜 | 小模型上 Zero-shot-CoT 几乎失效 |
| Few-shot-CoT | 9/11 胜 | 输在 SingleEq、AddSub；Shuffled 无 prompt |
| Vanilla fine-tune | 7/12 胜 | 输在 SingleEq、AddSub、SVAMP、CSQA、StrategyQA |
| 175B 老师 | 3 个任务胜/略高（Coin、Shuffled、StrategyQA）；+diverse 5 个 | 参数少 25–100x |

Vanilla fine-tune 在 CommonsenseQA（76.17）和 StrategyQA（65.21）上反而更高。这不难理解：这两个任务更接近“分类/检索”，不需要写出一长串推理；标准微调直接学“问题 → 选项”的映射，可能更有效。Fine-tune-CoT 的优势在**需要多步推理、答案空间不大、模式清晰**的任务上。

**第四层：小模型可以在个别任务上超过老师。** 6.7B 学生在 Coin Flip 上 98.67，老师 92.67；在 Shuffled Objects 上 64.44，老师 50.22。1.3B 学生在 Coin Flip 上做到 100.00，Shuffled Objects 52.44，也超过老师。非 diverse 的 6.7B 在 StrategyQA 上已经是 55.02 vs 老师的 53.57，但差距只有 1.45，论文没有把它当作主要结论。加上 diverse reasoning 后，6.7B 学生在 Date Understanding（83.78 vs 73.87）、Last Letter（62.00 vs 56.00）、StrategyQA（58.22 vs 53.57）上也超过老师。

这听起来很反直觉：0.3B–6.7B 的学生，怎么能超过 175B 的老师？论文的解释是：这些任务的规则明确、模式强，老师虽然“会”，但 Zero-shot-CoT 的提示方式没有把它的能力完全调用出来；学生通过大量同分布样本的微调，反而把任务模式学得更扎实。换句话说，**老师强在泛化，学生强在拟合**。这不代表小模型在开放域推理上超过大模型，只代表在这个任务、这个数据分布上，微调比提示更有效。

**第五层：难题还是难题。** GSM8K 上 6.7B 学生 6.75，老师 40.26；AQUA 上学生 24.02，老师 34.25；SVAMP 上学生 12.67，老师 64.67。论文自己说，GSM8K 和 AQUA 对所有小模型都太难，老师自己也低于 50%，学生学不会并不奇怪。这也解释了为什么论文的结论是“elicits notable reasoning performance”，而不是“solves reasoning”。

再看学生规模。下表选了几个代表性数据集，比较 0.3B/1.3B/6.7B 的 Fine-tune-CoT 与 +diverse。

| 数据集 | FT 0.3B | FT 1.3B | FT 6.7B | +D 0.3B | +D 1.3B | +D 6.7B |
|---|---|---|---|---|---|---|
| SingleEq | 7.24 | 11.18 | 20.39 | 9.21 | 18.42 | 24.34 |
| AddSub | 6.72 | 11.76 | 21.01 | 10.08 | 19.33 | 31.09 |
| MultiArith | 6.11 | 13.33 | 33.33 | 23.89 | 27.78 | 53.33 |
| SVAMP | 5.00 | 8.00 | 12.67 | 14.33 | 16.33 | 30.33 |
| Date | 17.12 | 38.74 | 60.36 | 58.56 | 70.27 | 83.78 |
| Shuffled | 49.33 | 52.44 | 64.44 | 61.78 | 72.00 | 73.33 |
| Last Letter | 50.67 | 50.67 | 52.67 | 59.33 | 60.67 | 62.00 |
| Coin Flip | 99.33 | 100.00 | 98.67 | 99.33 | 100.00 | 100.00 |
| CSQA | 32.68 | 43.08 | 56.76 | — | — | — |
| Strategy | 52.55 | 52.69 | 55.02 | 57.21 | 57.06 | 58.22 |

*FT = Fine-tune-CoT；+D = +diverse reasoning；CSQA = CommonsenseQA，Strategy = StrategyQA，Date = Date Understanding，Shuffled = Tracking Shuffled Objects。*

这张表里最值得注意的是：**0.3B 的 Fine-tune-CoT，在 12 个任务上全部高于 6.7B 的 Zero-shot-CoT**。比如 MultiArith 6.11 vs 5.00，SVAMP 5.00 vs 1.33，Last Letter 50.67 vs 0.00，Coin Flip 99.33 vs 46.67。也就是说，方法本身的收益，已经大到可以抵消约 20 倍的模型规模差距。

但 0.3B 和 6.7B 之间的差距仍然很大：MultiArith 6.11→33.33，Date 17.12→60.36，Shuffled 49.33→64.44。加 diverse reasoning 后，0.3B 的 MultiArith 到 23.89，仍然低于 6.7B +diverse 的 53.33。**规模仍然有用，只是不再是唯一的路。**

## 06 | 四个规模轴：D、数据、老师、学生

论文用四张图说明 Fine-tune-CoT 的 scalability：diverse reasoning 的程度 D、数据集大小、老师性能、学生大小。四条轴都可以概括成“更多/更强 → 更好”，但细节各自不同。

![四个规模轴](images/fig04-scaling.png)

*图 4：论文的四条 scaling 轴。左上：D；右上：数据量；左下：学生规模；右下：老师质量（示意图，非精确数值）。数据来自 Figure 3–6 与 Figure 8，部分口径与 Table 1 略有差异。*

**轴一：D。** 论文 Figure 3 显示，6.7B 学生在 MultiArith 和 SVAMP 上，性能随 D 增加而提升；正文给出的幅度是 MultiArith 约 +26、SVAMP 约 +17。Figure 8 的网格给出的数字是：MultiArith 420 题，D=1 的 28.9 到 D=64 的 53.3；SVAMP 700 题，D=1 的 13.3 到 D=64 的 30.3。曲线不是单调的：D=8 的 46.1 高于 D=16 的 41.7，D=32 的 55.6 又高于 D=64 的 53.3。这说明 D 的收益有噪声，不是“越大越好”，需要按任务和预算调。

**轴二：数据量。** Figure 4 和 Figure 8 都显示，Fine-tune-CoT 的性能随训练样本数增加而提升。以 MultiArith、D=64 为例：8 条 7.8，32 条 18.9，128 条 30.6，420 条 53.3；SVAMP 是 8 条 3.3，32 条 9.7，128 条 14.0，700 条 30.3。论文还发现，vanilla fine-tune 不总是随数据量提升：在 Date Understanding 上，数据变多反而可能伤害性能。Fine-tune-CoT 的 scaling 更稳定。

**轴三：老师。** Figure 5 用 davinci、text-davinci-001/002/003 四个老师，保持学生 6.7B 不变。结论是：**老师越强，学生越强**；在 Date Understanding 和 Last Letter 上，学生的表现与老师非常接近。论文特别指出，这个性质在知识蒸馏里不是必然的：更准的老师不一定教出更好的学生（Menon et al., 2021）。Fine-tune-CoT 出现这种“师生同向”，可能因为学生学的是推理结构，而不是硬拟合老师的输出分布。

**轴四：学生。** Figure 6 显示，Fine-tune-CoT 的性能总体随学生规模（0.3B→1.3B→6.7B）上升；Few-shot-CoT 和 vanilla fine-tune 不总是如此。在 Date Understanding 上，两个基线都没有明显的规模效应。这也说明，Fine-tune-CoT 不是“给小模型打鸡血”，而是真的把规模换成了可学习的信号。

但开源模型上，学生规模的 scaling 并不干净。论文 Appendix G 发现，T5、Flan-T5、GPT-2 上并没有像 GPT-3 那样清晰的“越大越好”。作者推测，这是因为开源模型用了固定超参数，没有按数据集调优；也可能因为不同架构对 CoT 微调的敏感度不同。所以，“学生规模轴”最强的证据仍然来自 GPT-3 API 模型。

## 07 | 开源模型：T5、Flan-T5、GPT-2

为了验证方法不是只对 GPT-3 有效，论文在开源模型上做了同样的实验。下表选了几个代表性结果，格式是“vanilla fine-tune / Fine-tune-CoT / +diverse”。

| 模型 | 规模 | MultiArith | Date Understanding | Shuffled Objects |
|---|---|---|---|---|
| T5-Large | 700M | 13.89 / 10.56 / 17.78 | 79.28 / 80.18 / 81.98 | 33.78 / 46.22 / 81.78 |
| Flan-T5-Large | 700M | 18.89 / 14.44 / 20.00 | 82.88 / 84.68 / 87.39 | 33.78 / 55.11 / 89.33 |
| GPT-2-Large | 774M | 8.33 / 10.56 / 17.22 | 13.51 / 15.32 / 18.02 | 32.44 / 39.11 / 52.44 |
| GPT-3 curie | 6.7B | 15.00 / 33.33 / 53.33 | 14.41 / 60.36 / 83.78 | 33.78 / 64.44 / 73.33 |

*表中每个单元格为“vanilla fine-tune / Fine-tune-CoT / +diverse”；数据来自 Table 9。*

几个观察：

**第一，vanilla fine-tune 在 encoder-decoder 上很强。** T5 和 Flan-T5 在 Date Understanding 上可以到 80% 左右，在 Coin Flip 上可以到 100%，明显高于 GPT-2 和 GPT-3 的 vanilla fine-tune。论文由此提出一个假设：**decoder-only 模型的因果掩码，可能是“没有 CoT 输出时”推理的瓶颈**；CoT 通过在解码上下文里重复关键信息，缓解了这个限制。这个假设没有被机制实验证明，但它能解释为什么 T5 的 vanilla fine-tune 比 GPT-2 好这么多。

**第二，Flan-T5 比 T5 更受益于 Fine-tune-CoT。** Flan-T5-Large 在 Shuffled Objects 上，vanilla fine-tune 33.78，Fine-tune-CoT 55.11，+diverse 89.33；T5-Large 是 33.78 / 46.22 / 81.78。指令微调似乎让学生更容易理解“先推理再回答”的格式。论文在 Appendix G 里也提到，Few-shot-CoT 在 Flan-T5 上有一些异常高的点（比如 83.87 的 CommonsenseQA），暗示指令微调可能激活了小模型里潜在的 CoT 能力。

**第三，Fine-tune-CoT 不是所有任务都赢 vanilla fine-tune。** T5-Large 在 MultiArith 上，Fine-tune-CoT 10.56 低于 vanilla 13.89；Flan-T5-Large 14.44 低于 18.89。加 diverse 后才反超（17.78、20.00）。GPT-2-Large 在 MultiArith 上 Fine-tune-CoT 10.56 高于 vanilla 8.33，+diverse 17.22。可见“要不要用 CoT 微调”取决于任务和架构，不是一刀切。

**第四，T5-Small 不随 D 提升。** 论文 Figure 9 显示，大多数学生模型随 D 提升，但 T5-Small 是例外。小模型容量有限，更多的理由不一定能转化为更好的推理；这也提醒我们，diverse reasoning 的收益有下限，学生不能太小。

最后，论文提醒：开源模型的超参数是固定的，报告的是 20 个 epoch 内最好的测试准确率；如果按数据集调参，结果可能更好。所以这张表更适合看**趋势**，不适合把绝对数字当成方法的上限。

## 08 | 过滤的悖论：答案对，推理不一定对

Fine-tune-CoT 的第 2 步只看最终答案。这个选择很省事，但有一个明显的问题：**答案对，不代表推理对。**

论文在 Date Understanding 上做了人工检查：在老师“答案正确”的样本里，**27.6%** 的推理过程有错。Appendix E.1 把这个数字四舍五入成 28%。多选题尤其容易出问题：即使推理是错的，只要最后蒙对了选项，样本就会被保留。

这听起来像个严重的缺陷。但论文做了一个更细的对照，结果反而有点反直觉。

![过滤的悖论](images/fig05-filter.png)

*图 5：Date Understanding 上，Answer 过滤（170 条）、Golden 人工过滤（123 条）、Answer† 同数量随机抽样（123 条）的对比。6.7B 学生：Answer 60.36，Golden 54.95，Answer† 50.45，Zero-shot-CoT 15.32，Random 16.09。*

| 设置 | 样本数 | 0.3B | 1.3B | 6.7B |
|---|---|---|---|---|
| Zero-shot-CoT | 0 | 10.81 | 14.41 | 15.32 |
| Answer 过滤 | 170 | 17.12 | 38.74 | 60.36 |
| Golden 人工过滤 | 123 | 17.12 | 28.83 | 54.95 |
| Answer† 同数量 | 123 | 17.12 | 18.92 | 50.45 |
| Random | — | 16.09 | 16.09 | 16.09 |

这张表要分两种比较读。

**比较一：同样从原始样本出发，Answer vs Golden。** Answer 保留 170 条，Golden 只保留 123 条。6.7B 学生是 60.36 vs 54.95，Answer 高 5.4；1.3B 是 38.74 vs 28.83，Answer 高 9.9；0.3B 持平。论文说“answer-based filtering outperforms the more stringent human filtering by 5–11%”，指的就是这个比较。原因不是“错误推理更好”，而是 **Answer 多了 47 条样本**；在数据量不足时，多几条样本的收益盖过了“理由更干净”的收益。

**比较二：把样本数对齐，Golden vs Answer†。** 从 Answer 的 170 条里随机抽 123 条，得到 Answer†。这时 6.7B 是 Golden 54.95 vs Answer† 50.45，Golden 高 4.5；1.3B 是 28.83 vs 18.92，Golden 高 9.9；0.3B 持平。论文说“golden samples outperform correct samples by 5–8%”，指的就是这个比较。**同数量下，干净的理由确实更好。**

所以，正确的读法是：

- **数量与质量有权衡。** 答案过滤会保留更多样本，但其中混着错误推理；人工过滤更干净，但样本更少。哪个更好，取决于你缺的是数据还是质量。
- **答案过滤不是推理过滤。** 如果你在意可解释性，或者任务对推理过程很敏感，答案过滤不够；需要人工、验证器、或者一致性检查。
- **错误理由不一定没用。** 论文把它类比成知识蒸馏里的“dark knowledge”：即使老师的输出不完全正确，它的结构、措辞、分解方式仍然可能教给学生一些东西。这解释了为什么 Answer 过滤的样本虽然脏，但学生仍然学得不错。

这里还有一个口径提醒：论文正文说 Answer 比 Golden 高 5–11 个点，Table 6 的实际差值是 0（0.3B）、+9.9（1.3B）、+5.4（6.7B）；说 Golden 比 Answer† 高 5–8 个点，实际是 0（0.3B）、+9.9（1.3B）、+4.5（6.7B）。区间是论文的概括，具体数字要看表。0.3B 在三个设置下都是 17.12，说明小模型对数据质量和数量都不敏感，或者说它的瓶颈不在数据。

对工程实践来说，这一节的结论很直接：**答案过滤是一个很强的基线，但不要把它当成“理由正确”的保证。** 如果你有预算，加一个验证器；如果没有，至少用 diverse reasoning 增加样本多样性，并在评测时看推理过程，不只看最终答案。

## 09 | 长度与模板：两个容易被忽略的坑

论文在 Appendix E 里讨论了两个细节，它们不影响主结论，但会显著影响你复现时的数字。

### 坑一：最大生成长度

Zero-shot-CoT 的原始设置把理由长度限制在 128 token。论文发现，这个长度对很多任务是够的，但对 AQUA、CommonsenseQA、StrategyQA 不够：理由会被截断，答案不完整。

Table 5 比较了学生最大长度 128 和 1024 的效果（6.7B）：

| 数据集 | 128 | 1024 | 读法 |
|---|---|---|---|
| AQUA-RAT | 16.93 | 24.02 | 长输出明显更好 |
| CommonsenseQA | 51.27 | 56.76 | 长输出更好 |
| StrategyQA | 47.16 | 55.02 | 长输出更好 |
| GSM8K | 7.20 | 6.75 | 略降 |
| MultiArith | 34.44 | 33.33 | 略降 |
| SingleEq | 21.05 | 20.39 | 略降 |

*AQUA 的 128 列只有 45.67%–55.91% 的理由在长度内完成（0.3B–6.7B），1024 列接近 100%；CommonsenseQA、StrategyQA 也有类似问题（6.7B 的完成率约 84%–85%）。*

Table 7 又比较了老师理由长度 L_r = 128 和 512 对学生的影响：

| 数据集 | 0.3B | 1.3B | 6.7B |
|---|---|---|---|
| GSM8K | 3.11→3.41 | 4.70→3.79 | 6.75→7.96 |
| AQUA-RAT | 23.62→15.35 | 19.69→18.90 | 24.02→18.90 |
| CommonsenseQA | 32.68→32.10 | 43.08→43.65 | 56.76→58.15 |
| StrategyQA | 52.55→52.98 | 52.69→53.42 | 55.02→54.15 |

结论是：**更长的老师理由不总是更好。** 在 GSM8K 上，6.7B 从 6.75 升到 7.96；在 AQUA 上，6.7B 从 24.02 降到 18.90。论文的样本检查发现，超过 500 token 的理由往往是重复或跑题；最佳长度因任务而异。工程上不要盲目拉长，应该按任务验证。

### 坑二：模板泄漏

很多推理数据集是高度模板化的：同一类问题换个名字、换个数字，结构完全一样。如果按样本随机划分训练/测试，同一模板可能同时出现在两边，模型只要“匹配模板”就能答对，看起来像会推理，实际上没有。

论文在 MultiArith 和 Date Understanding 上做了模板划分的对照（Table 8）：

| 数据集 | 学生 | 样本划分 | 模板划分 | 变化 |
|---|---|---|---|---|
| MultiArith | 0.3B | 5.56 | 5.35 | -0.2 |
| MultiArith | 1.3B | 13.89 | 7.49 | -6.4 |
| MultiArith | 6.7B | 34.44 | 21.39 | -13.1 |
| Date Understanding | 0.3B | 17.12 | 22.22 | +5.1 |
| Date Understanding | 1.3B | 38.74 | 35.19 | -3.6 |
| Date Understanding | 6.7B | 60.36 | 49.07 | -11.3 |

模板划分后，性能通常会下降：6.7B 在 MultiArith 上从 34.44 降到 21.39，在 Date 上从 60.36 降到 49.07。但即使下降，仍然显著高于随机基线和 prompt 基线。论文据此认为，学生不是纯靠模板匹配，确实学到了一些可迁移的推理；但模板泄漏会**高估**方法的收益，这一点在复现和评测时必须处理。

这两个坑的共同教训是：**论文的主表是“理想设置”下的数字。** 真实部署时，长度要按任务调，评测要按模板划分，否则你看到的提升可能有一部分来自数据泄漏或截断偏差。

## 10 | 成本账：$1,981 与 $0.67/题

Fine-tune-CoT 的一个卖点是“把大模型成本移到开发期”。这笔账到底怎么算？

论文 Appendix C 给了总数：全部 API 花费（包括所有预实验）是 **$1,981 USD**，大部分花在老师推理上。这个数字不是“训练一个学生的成本”，而是整篇论文的实验成本，不能直接照搬；但它能说明量级。

Appendix F 的成本分析更细。论文按当时 OpenAI 的定价，估算人工标注成本为 **$0.67/题**（30 题/小时，$20/小时）。Figure 8 给出了不同数据量、不同 D 下的“数据获取成本 vs 学生准确率”。

| 数据集 | 数据量 | D=1 | D=64 | 读法 |
|---|---|---|---|---|
| MultiArith | 420 | 28.9 / $282 | 53.3 / $414 | +24.4，多 $132 |
| SVAMP | 700 | 13.3 / $470 | 30.3 / $691 | +17.0，多 $221 |
| MultiArith | 8 | 0.6 / $5 | 7.8 / $8 | 小数据也有效 |

*格式为“准确率 / 估算成本”；成本包括原始样本的人工标注和 diverse reasoning 的老师推理。D=1 也是 T=0.7 采样，不是贪心。*

以 MultiArith 420 题为例：人工标注成本约 420 × $0.67 ≈ $281；D=1 的总成本 $282，几乎全是标注；D=64 的总成本 $414，老师推理只多了约 $132。用 $132 换 24.4 个点，性价比很高。SVAMP 700 题：标注约 $470，D=64 总成本 $691，多 $221 换 17.0 个点。

论文的结论是：**diverse reasoning 始终在数据获取成本的 Pareto 前沿上。** 也就是说，在“花多少钱买多少准确率”的曲线上，加 D 比单纯加人工标注更划算。当然，这个结论依赖 2022 年的 API 价格和 $0.67/题的人工成本假设；如果老师 API 涨价、或者人工标注更便宜，最优的 D 会变。

还有三个成本细节容易被忽略：

- **老师推理是 2D 次调用，不是 D 次。** Zero-shot-CoT 本身要两段提示；每条理由都要先推理、再抽答案。D 增大时，调用量按 2D 增长。
- **学生推理成本远低于老师。** 部署时只有 0.3B–6.7B 的学生，没有 175B 的老师；这是方法的核心卖点。
- **$1,981 包含预实验。** 它不是“复现一次主表”的最低成本；实际复现可以更省，但要复现全部消融，成本会更高。

## 11 | 为什么有效：能力迁移，还是模式匹配？

Fine-tune-CoT 为什么能让小模型学会推理？论文没有给出机制层面的证明，但通过样本研究和 error analysis 给出了几条行为层面的解释。

先看错误类型。论文在 Appendix D 里逐数据集检查，发现：

| 错误类型 | 典型数据集 | 表现 | 备注 |
|---|---|---|---|
| 计算错误 | SingleEq、AddSub、SVAMP、GSM8K | 中间步骤算错，推理再对也没用 | 小模型算术弱 |
| 语义错误 | MultiArith、SVAMP | 被冗余信息、隐藏变量、多义词卡住 | +diverse 明显缓解 |
| 常识/主观答案 | CommonsenseQA | 推理路径合理，选项本身主观 | 准确率不是唯一指标 |
| 难题 | GSM8K、AQUA | 老师也低于 50%，学生学不会 | 任务超出能力 |
| 对齐失败 | 所有数据集 | 方法失败的地方，其他方法也失败 | 内容偏差、词频偏差 |

几个具体发现：

- **算术任务是计算瓶颈。** 在 SingleEq、AddSub、SVAMP、GSM8K 上，很多错误不是“思路错了”，而是“算错了”。学生即使写出正确的多步推理，中间一步算错，最后答案还是错。老师 175B 的算术更强，所以这些任务上学生很难超过老师。
- **语义错误可以被 diverse reasoning 缓解。** 在 MultiArith 和 SVAMP 上，学生容易被冗余信息、隐藏变量、多义词卡住；多条不同理由让它看到不同的拆解方式，语义理解明显改善。
- **CommonsenseQA 的答案本身有主观性。** 论文发现，学生经常能给出合理的推理，但最终选项和数据集标注不一致；有些题目的“正确答案”并不是唯一合理答案。所以这个数据集的准确率不适合单独作为“推理能力”的证据。
- **失败是对齐的。** 在 Fine-tune-CoT 失败的地方，老师、vanilla fine-tune、Zero-shot-CoT、Few-shot-CoT 往往也失败。论文推测，这和内容偏差、预训练词频偏差有关：模型对某些语境、某些词更敏感，换一种问法就错。这说明失败不全是方法的问题，也有数据和模型先验的问题。

再往上一层，论文讨论了“涌现”（emergence）。Wei 等人把 CoT 视为大模型规模涌现出来的能力；Fine-tune-CoT 却在 0.3B 的小模型上 elicits 出了类似的行为。这是否推翻“涌现”？

论文的回答很谨慎：**不能，因为 Fine-tune-CoT 本身用了微调。** 涌现讨论的是“不微调、只靠规模和提示”时能力何时出现；Fine-tune-CoT 改变了训练过程，所以它不能证伪涌现。但它提供了两个有意思的观察：

1. **更强的监督会减少推理错误。** 从 Zero-shot-CoT 到 Few-shot-CoT 再到 Fine-tune-CoT（+diverse），语义错误和计算错误的频率、严重程度都在下降。这和 Wei 等人“规模越大、推理错误越少”的观察类似，只是这里换成了“监督越强、推理错误越少”。
2. **学生能模仿老师的任务分解。** 学生会识别常见语义、抓住推理线索、把大任务拆成子任务。论文认为，这种“领域内的推理能力”是可以教会的；但它也提醒，这可能只在推理领域有限的任务上成立，需要大量世界知识的任务未必能这样蒸馏。

所以，对“为什么有效”最稳妥的读法是：**Fine-tune-CoT 让学生学到了“任务内的推理模板 + 领域模式”**，其中既有可迁移的推理结构，也有任务特定的拟合。模板划分后性能下降，说明拟合成分不小；但下降后仍高于基线，说明推理结构也真实存在。两者不是非此即彼。

## 12 | 与知识蒸馏的关系

论文在 §2 和 §7.4 里反复把 Fine-tune-CoT 和知识蒸馏（KD）做区分。这个区分对理解方法的边界很重要。

| 维度 | 经典 KD | Fine-tune-CoT |
|---|---|---|
| 监督信号 | 老师的 logits / 输出分布 | 老师的推理文本 + 答案 |
| 损失 | KL、软标签、特征匹配 | 标准自回归下一 token |
| 数据 | 通常一条老师序列 | D 条不同理由 |
| 老师的角色 | 提供输出分布 | 教推理结构 |
| 错误样本 | 软标签含“暗知识” | 错误理由也可能教结构，但需过滤 |
| 师生关系 | 更准的老师不一定教出更好的学生 | 更准的老师通常教出更好的学生 |

几个关键差异：

- **没有 logits。** Fine-tune-CoT 只拿老师的文本，不拿输出分布；学生学的是“怎么写出中间步骤”，不是“老师在每个 token 上的概率”。所以它不是标准 KD，更像“数据蒸馏”或“理由蒸馏”。
- **D 条理由在 KD 里不常见。** 经典序列级 KD 通常只生成一条老师序列；Fine-tune-CoT 用 D 条不同理由，增加了监督的多样性。论文认为这是它和 concurrent work（Huang et al., 2022；Li et al., 2022a；Magister et al., 2022；Fu et al., 2023）的一个重要区别。
- **错误样本的作用不同。** 在 KD 里，软标签包含“暗知识”：即使老师答错，类别之间的相对概率仍然有信息。Fine-tune-CoT 里，错误理由也可能教给学生“怎么组织推理”，但错误的中间步骤会误导学生。所以它需要答案过滤，但又不能过度过滤，否则样本不够。
- **师生同向。** 论文发现，老师越强，学生越强；这在 KD 里不是必然的（Menon et al., 2021）。一个可能的解释是：Fine-tune-CoT 学的是结构，结构的好坏与老师的推理质量直接相关；而 logits 蒸馏学的是分布，分布的好坏还受温度、容量、优化等因素影响。

论文把“把 Fine-tune-CoT 形式化成一种 KD，并设计考虑老师实际输出的蒸馏损失”列为未来工作。这个方向后来确实有人做，但那是另一条研究线了。

## 13 | 局限：论文自己承认的边界

这篇论文的实验很扎实，但它的局限也很明确。论文在 §7 和 §8 里列了不少，我按工程相关性整理如下。

| 局限 | 具体表现 | 影响 |
|---|---|---|
| 不是 SOTA | GSM8K 6.75、AQUA 24.02、SVAMP 12.67 | 不能拿它当“解决推理”的方案 |
| 难题学不会 | GSM8K、AQUA 老师也低于 50% | 学生上限受老师限制 |
| 理由可能重复/跑题 | 学生输出有时冗长、绕圈 | 推理效率和可解释性下降 |
| 老师家族有限 | 主实验只用了 GPT-3 家族 | 没测 ChatGPT、GPT-4、LLaMA |
| 未整合更强 CoT | self-consistency、STaR、self-improve 未用 | 还有提升空间，但会增加成本 |
| 提示选择有限 | 只用 Zero-shot-CoT，没有系统调 prompt | 换成 Few-shot-CoT 可能更好，但贵 8 倍 |
| 数据划分有泄漏风险 | 模板化数据集按样本划分 | 可能高估性能 |
| 超参数固定 | 开源模型统一学习率/batch/epoch | 开源结果可能被低估 |
| 没有误差棒 | 贪心解码、单次 few-shot | 小差异不可靠 |
| 伦理风险 | 老师的偏见/毒性可能传给学生 | 需要过滤和审核 |

其中几条值得展开。

**第一，方法的定位不是“最强”，而是“可及”。** 论文明确说：我们的方法目前不是 state-of-the-art；它的价值在于用公开模型、零样本提示、任务无关的流程，让小模型获得推理能力。它更像一个“基线”或“配方”，不是终点。

**第二，老师的上限就是学生的上限。** 如果老师在某个任务上只有 40%，学生很难超过 40%；如果老师本身不会，diverse reasoning 也变不出新知识。论文在 GSM8K 和 AQUA 上的失败，主要原因是老师也不够强。后来的工作用更强的老师（GPT-4、RL 训练的推理模型）突破了这一点。

**第三，Zero-shot-CoT 不是唯一选择。** 论文选它，是因为它任务无关、上下文短、成本低；Few-shot-CoT 在 MultiArith 上可以把老师从 78.7 拉到 93.0，但 8-shot 的推理上下文大约贵 8 倍。论文把这个权衡留给未来工作：把预算花在 Few-shot-CoT 上，还是花在 diverse reasoning 上？没有统一答案。

**第四，伦理问题不能忽略。** 学生是在老师生成的样本上微调的，老师的偏见、毒性、错误都可能被继承。论文建议在筛选阶段过滤偏见/毒性样本，或者优化 CoT 提示；它也提醒，恶意行为者可能用同样的方法把小模型训练成“会推理的坏模型”，需要 provider 层面的防护。这些提醒在 2026 年看仍然成立。

## 14 | 后视镜：从 Fine-tune-CoT 到今天的推理蒸馏

把这篇论文放回 2023–2026 的时间线，它处在一个很关键的位置：**它是“用强模型的推理链教小模型”这条路的早期、干净、可复现版本。**

后来的发展，大致沿着四个方向：

| 维度 | 2022–2023 论文 | 2023–2026 的常见做法 |
|---|---|---|
| 老师 | GPT-3 175B | GPT-4/Claude、RL 训练的长 CoT 模型 |
| 理由 | Zero-shot-CoT，128 token | 长 CoT，数千 token；RL、拒绝采样 |
| 过滤 | 答案匹配 | 答案 + 验证器 + 去重/一致性 |
| 学生 | 0.3B–6.7B | 1B–70B；LoRA/全参 |
| 目标 | SFT | SFT + DPO/RL + 蒸馏 |
| 评测 | 12 个学术任务 | 数学/代码/agent 基准，模板划分 |

几条具体的线：

- **STaR / self-improvement（2022–2023）**：用模型自己生成的正确理由反复训练自己；和 Fine-tune-CoT 的区别是老师与学生同源，且常用拒绝采样。
- **Orca（2023）**：用 GPT-4 的详细解释轨迹（explanation traces）训练小模型，强调“解释”而不只是“答案”；可以看作 Fine-tune-CoT 的规模化版本。
- **Distilling step-by-step（2023）**：用 LLM 生成理由，同时训练“理由生成”和“答案预测”，在小模型上超过更大的模型；和 Fine-tune-CoT 的思路高度重合。
- **DeepSeek-R1 蒸馏（2025）**：先用 RL 训练出会长 CoT 的教师，再把教师的推理轨迹 SFT 到小模型；这是“推理蒸馏”在 2025 年的代表性做法。它和 Fine-tune-CoT 的共同点是“用教师的推理文本做 SFT”，不同点是教师由 RL 训练、理由更长、数据更多、评测更偏向数学/代码。

这些后续工作并没有让 Fine-tune-CoT 过时，反而让它的几个观察更重要：

- **答案过滤是弱代理。** 今天仍然如此；验证器、一致性、人工抽检仍然是提高数据质量的关键。
- **数量与质量有权衡。** D 条理由、更多数据、更干净的过滤，三者之间的取舍，今天依然存在。
- **模板泄漏是评测的隐形杀手。** 学术基准越模板化，越需要模板划分或去泄漏。
- **老师的上限决定学生的上限。** 想让小模型会推理，先确保老师真的会；否则只是把老师的错误复制给学生。

## 15 | 工程清单：什么时候用、怎么落

如果你想把 Fine-tune-CoT 用到自己的任务上，可以按下面的清单走。

### 适用性判断

| 场景 | 是否适合 | 理由 |
|---|---|---|
| 有强老师 API、标注预算低 | 适合 | 老师生成理由，答案过滤即可 |
| 需要小模型私有化部署 | 适合 | 学生 0.3B–7B，推理便宜 |
| 任务有明确答案 | 适合 | 答案过滤可用 |
| 答案主观/多解 | 谨慎 | 答案过滤不可靠，需人工/验证器 |
| 老师本身低于 50% | 不适合 | 学生上限受限 |
| 强模板/数据泄漏 | 谨慎 | 需模板划分评测 |
| 需要 SOTA 绝对精度 | 不适合 | 论文明确说不是 SOTA |

### 配方

1. **选老师。** 优先选在目标任务上 Zero-shot-CoT 表现最好的模型；老师的推理质量比参数规模更重要。
2. **写提示。** 用任务无关的 Zero-shot-CoT：“Q: … A: Let's think step by step.”；如果任务有特殊格式，在第二段答案提示里指定。
3. **生成 D 条理由。** 先用贪心生成 1 条做基线，再用 T=0.7 采样 D 条；D 从 8 开始，小数据/难题可以到 32–64。
4. **按答案过滤。** 数值题取第一个数字，多选题取第一个选项字母，Yes/No 取第一个 yes/no；过滤后统计保留率。
5. **去重/清洗。** 去掉重复、跑题、超长的理由；如果预算允许，加验证器或人工抽检。
6. **微调学生。** 用标准自回归目标；prompt 部分损失权重可以调低；小模型全参，大模型 LoRA。
7. **评测。** 至少做三件事：按模板划分、看推理过程、和 vanilla fine-tune/Zero-shot-CoT 对比。
8. **迭代。** 先调 D 和数据量，再调长度和过滤；不要一上来就堆模型。

### 超参数速查

| 参数 | 论文设置 | 建议 |
|---|---|---|
| 老师解码 | 贪心（D=1）；T=0.7（diverse） | 先贪心，后采样 |
| D | 64（MultiArith/SVAMP）；8（其他） | 8–64，按任务调 |
| 老师理由长度 L_r | 128 默认；512 对照 | 按任务验证，500+ 常重复 |
| 学生生成长度 L_p | 1024 | 不要用 128，很多任务不够 |
| 学生 epoch | API 4；开源 20 | 早停/验证集 |
| 学习率 | API 默认；开源 3e-4 | 按数据集调 |
| 过滤 | 最终答案匹配 | 加验证器更好 |

### 评测清单

- **模板划分**：同一模板不能同时出现在训练和测试；否则准确率会被高估。
- **随机基线**：多选题的随机猜对率不是 0；Date 是 16%–17%，CSQA 是 20%，Coin Flip 是 50%。
- **答案抽取**：数值题、多选题、Yes/No 的抽取规则要一致；否则方法之间的差异可能来自解析，而不是推理。
- **多次运行**：贪心解码是确定性的，但微调有随机性；至少跑 2–3 个种子，看方差。
- **推理过程**：准确率不是唯一指标；看理由是否连贯、是否真的支持答案。
- **成本**：把老师推理、人工标注、学生训练、学生推理分开算；不要只看 API 账单。

## 16 | 关键数字与口径速查

| 数字 | 出处 | 说明 |
|---|---|---|
| 5.00 → 33.33 → 53.33 | Table 1 | 6.7B MultiArith：Zero-shot-CoT / FT-CoT / +D |
| 6.11 → 23.89 | Table 1 | 0.3B MultiArith：FT-CoT / +D |
| 13.33 → 27.78 | Table 1 | 1.3B MultiArith：FT-CoT / +D |
| 12.67 → 30.33 | Table 1 | 6.7B SVAMP：FT-CoT / +D |
| 98.67 / 100.00 | Table 1 | 6.7B Coin Flip：FT-CoT / +D；老师 92.67 |
| 64.44 / 73.33 | Table 1 | 6.7B Shuffled Objects：FT-CoT / +D；老师 50.22 |
| 60.36 / 83.78 | Table 1 | 6.7B Date Understanding：FT-CoT / +D；老师 73.87 |
| 40.26 | Table 1 | 老师 GSM8K；6.7B 学生 6.75 |
| 27.6% | §4.2 | Date 上答案正确但推理有错的老师样本比例 |
| 170 / 123 | Table 6 | Answer / Golden 样本数 |
| 60.36 / 54.95 / 50.45 | Table 6 | 6.7B Answer / Golden / Answer† |
| 34.44 → 21.39 | Table 8 | 6.7B MultiArith 样本划分→模板划分 |
| 28.9→53.3 / $282→$414 | Figure 8 | MultiArith 420 题，D=1→64 |
| 13.3→30.3 / $470→$691 | Figure 8 | SVAMP 700 题，D=1→64 |
| $1,981 | Appendix C | 全部 API 花费（含预实验） |
| 25–2500x | §4 | 学生比老师小的倍数范围 |

十条口径提醒：

- **老师数字在不同表里略有差异。** Table 1 的 MultiArith 老师是 78.89，Table 9 是 78.79，Table 5 的 128 token 是 76.90、2048 token 是 76.48；GSM8K 从 40.26 到 47.73 都有。引用时写清楚是哪张表、哪个长度。
- **0.3B/1.3B/6.7B 是 GPT-3 API 的档位。** 对应 ada/babbage/curie，参数量来自公开推测；175B 老师是 text-davinci-002。不要把 6.7B 当成精确的模型规模。
- **Table 1 和 Table 9 的老师数字不同。** 例如老师的 SingleEq 是 82.24 vs 81.50，Date 是 73.87 vs 67.58；因为两张表的运行条件/长度设置不同。学生结果大多一致，但跨表引用时要看清楚。
- **D=1 不是贪心 Fine-tune-CoT。** D=1 用 T=0.7 采样，和 Table 1 的贪心基线不是同一个东西；正文的 +26 对应 D=1 的温度采样基线。
- **D=64 只用于 MultiArith/SVAMP。** 其他数据集用 D=8；GSM8K/AQUA/CSQA 因资源限制没有做 diverse。不要以为所有任务都用了 64 条。
- **“超过老师”只在部分任务。** 6.7B 非 diverse 在 Coin Flip、Shuffled Objects 上明显超过老师，StrategyQA 只是略高（55.02 vs 53.57）；+diverse 后在 Date、Last Letter、StrategyQA 上进一步超过。不要概括成“小模型全面超过大模型”。
- **“25–100x”是特定任务的参数缩减。** 论文说的是 Shuffled Objects 和 Coin Flip 上，1.3B/6.7B 学生超过 175B 老师，参数少约 25–100x；整体学生比老师小 25–2500x。
- **“不是 SOTA”是论文原话。** GSM8K 6.75、AQUA 24.02、SVAMP 12.67，离实用还有距离；不要拿它当“推理已解决”的证据。
- **过滤的 5–11 / 5–8 是论文的概括。** Table 6 的实际差值是 0–9.9；具体看表，不要背区间。
- **没有误差棒。** 贪心解码、单次 few-shot、开源模型固定超参数；小差异（1–2 个点）不要过度解读。

四个容易误读的数字：

- **Coin Flip 100.00**：这是二分类合成任务，答案空间只有 Yes/No；老师和学生都容易接近满分，不代表通用推理。
- **CommonsenseQA 56.76**：vanilla fine-tune 是 76.17，比 Fine-tune-CoT 高；这个方法不是所有任务都赢。
- **GSM8K 6.75**：不是“学会了小学数学”，只是比 Zero-shot-CoT 的 2.35 好一点；老师也只有 40.26。
- **0.3B MultiArith 23.89**：这是 +diverse 的结果；非 diverse 是 6.11。引用时要带 D。

## 17 | 结论：三笔账

Fine-tune-CoT 的价值，可以拆成三笔账。

**第一笔是能力账。** 它证明了：大模型的推理能力，至少有一部分可以通过“理由 + 答案”的监督，迁移到 0.3B–6.7B 的小模型上。这个迁移不是万能的：难题仍然难，老师弱学生就弱，开放域推理没有解决。但它把“推理”从“必须有大模型在线”变成了“可以在开发期用一次大模型”。

**第二笔是数据账。** 它把“人工写理由”换成了“老师生成 + 答案过滤”，把“一条理由”扩展成“D 条理由”。这两步都指向同一个问题：**推理监督的数据从哪来、质量怎么控、数量怎么加。** 论文的答案不完美：答案过滤会漏掉错误推理，D 太大会增加成本，模板泄漏会高估收益。但它给出了一个可复现的基线，后来的工作可以在这个基线上加验证器、加 RL、加长 CoT。

**第三笔是评测账。** 它提醒我们：小模型在推理基准上的高分，可能来自模板匹配、答案抽取、数据泄漏，而不是真正的推理。模板划分、随机基线、推理过程检查，这些看起来“麻烦”的步骤，决定了你看到的是能力还是幻觉。

如果用一句话总结这篇论文：

**它不是一个“小模型打败大模型”的故事，而是一个“把大模型的推理过程变成可复用数据”的故事。**

老师会犯错，数据会脏，难题会失败；但只要老师比学生强、过滤比不滤好、多样比单一好，这条链路就能把能力往下传。今天的推理蒸馏，本质上还在做同一件事，只是老师更强、理由更长、数据更多、评测更细。

## 参考文献

1. Ho, N., Schmid, L., & Yun, S.-Y. (2023). Large Language Models Are Reasoning Teachers. In Proceedings of ACL 2023 (Long Papers), pp. 14852–14882. arXiv:2212.10071.
2. Wei, J., Wang, X., Schuurmans, D., Bosma, M., Chi, E., Le, Q., & Zhou, D. (2022). Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.
3. Kojima, T., Gu, S. S., Reid, M., Matsuo, Y., & Iwasawa, Y. (2022). Large Language Models are Zero-Shot Reasoners. NeurIPS 2022. arXiv:2205.11916.
4. Brown, T., Mann, B., Ryder, N., Subbiah, M., Kaplan, J., Dhariwal, P., et al. (2020). Language Models are Few-Shot Learners. NeurIPS 2020.
5. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C., Mishkin, P., et al. (2022). Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022. arXiv:2203.02155.
6. Radford, A., Narasimhan, K., Salimans, T., & Sutskever, I. (2018). Improving Language Understanding by Generative Pre-Training. OpenAI Technical Report.
7. Radford, A., Wu, J., Child, R., Luan, D., Amodei, D., & Sutskever, I. (2019). Language Models are Unsupervised Multitask Learners. OpenAI Technical Report.
8. Raffel, C., Shazeer, N., Roberts, A., Lee, K., Narang, S., Matena, M., et al. (2020). Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR, 21(140), 1–67.
9. Chung, H. W., Hou, L., Longpre, S., Zoph, B., Tay, Y., Fedus, W., et al. (2022). Scaling Instruction-Finetuned Language Models. arXiv:2210.11416.
10. Hinton, G., Vinyals, O., & Dean, J. (2015). Distilling the Knowledge in a Neural Network. arXiv:1503.02531.
11. Sanh, V., Debut, L., Chaumond, J., & Wolf, T. (2019). DistilBERT, a Distilled Version of BERT: Smaller, Faster, Cheaper and Lighter. arXiv:1910.01108.
12. Bucilua, C., Caruana, R., & Niculescu-Mizil, A. (2006). Model Compression. KDD 2006, pp. 535–541.
13. Gou, J., Yu, B., Maybank, S. J., & Tao, D. (2021). Knowledge Distillation: A Survey. International Journal of Computer Vision, 129(6), 1789–1819.
14. Kim, Y., & Rush, A. M. (2016). Sequence-Level Knowledge Distillation. EMNLP 2016. arXiv:1606.07947.
15. Menon, A. K., Rawat, A. S., Reddi, S., Kim, S., & Kumar, S. (2021). A Statistical Perspective on Distillation. ICML 2021, pp. 7632–7642.
16. Müller, R., Kornblith, S., & Hinton, G. (2019). When Does Label Smoothing Help? NeurIPS 2019.
17. Nye, M., Andreassen, A. J., Gur-Ari, G., Michalewski, H., Austin, J., Bieber, D., et al. (2021). Show Your Work: Scratchpads for Intermediate Computation with Language Models. arXiv:2112.00114.
18. Cobbe, K., Kosaraju, V., Bavarian, M., Hilton, J., Nakano, R., Hesse, C., & Schulman, J. (2021). Training Verifiers to Solve Math Word Problems. arXiv:2110.14168.
19. Zelikman, E., Wu, Y., & Goodman, N. D. (2022). STaR: Bootstrapping Reasoning with Reasoning. NeurIPS 2022. arXiv:2203.14465.
20. Huang, J., Gu, S. S., Hou, L., Wu, Y., Wang, X., Yu, H., & Han, J. (2022). Large Language Models Can Self-Improve. arXiv:2210.11610.
21. Li, S., Chen, J., Shen, Y., Chen, Z., Zhang, X., Li, Z., et al. (2022a). Explanations from Large Language Models Make Small Reasoners Better. arXiv:2210.06726.
22. Magister, L. C., Mallinson, J., Adamek, J., Malmi, E., & Severyn, A. (2022). Teaching Small Language Models to Reason. ACL 2023. arXiv:2212.08410.
23. Fu, Y., Peng, H., Ou, L., Sabharwal, A., & Khot, T. (2023). Specializing Smaller Language Models Towards Multi-Step Reasoning. ICML 2023. arXiv:2301.12726.
24. Wang, X., Wei, J., Schuurmans, D., Le, Q., Chi, E., & Zhou, D. (2022). Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR 2023. arXiv:2203.11171.
25. Wei, J., Tay, Y., Bommasani, R., Raffel, C., Zoph, B., Borgeaud, S., et al. (2022a). Emergent Abilities of Large Language Models. TMLR 2022. arXiv:2206.07682.
26. Schaeffer, R., Miranda, B., & Koyejo, S. (2023). Are Emergent Abilities of Large Language Models a Mirage? NeurIPS 2023. arXiv:2304.15004.
27. Hoffmann, J., Borgeaud, S., Mensch, A., Buchatskaya, E., Cai, T., Rutherford, E., et al. (2022). Training Compute-Optimal Large Language Models. arXiv:2203.15556.
28. Chowdhery, A., Narang, S., Devlin, J., Bosma, M., Mishra, G., Roberts, A., et al. (2022). PaLM: Scaling Language Modeling with Pathways. arXiv:2204.02311.
29. Rae, J. W., Borgeaud, S., Cai, T., Millican, K., Hoffmann, J., Song, F., et al. (2021). Scaling Language Models: Methods, Analysis & Insights from Training Gopher. arXiv:2112.11446.
30. Touvron, H., Lavril, T., Izacard, G., Martinet, X., Lachaux, M.-A., Lacroix, T., et al. (2023). LLaMA: Open and Efficient Foundation Language Models. arXiv:2302.13971.
31. Talmor, A., Herzig, J., Lourie, N., & Berant, J. (2018). CommonsenseQA: A Question Answering Challenge Targeting Commonsense Knowledge. arXiv:1811.00937.
32. Geva, M., Khashabi, D., Segal, E., Khot, T., Roth, D., & Berant, J. (2021). Did Aristotle Use a Laptop? A Question Answering Benchmark with Implicit Reasoning Strategies. TACL, 9, 346–361.
33. Koncel-Kedziorski, R., Hajishirzi, H., Sabharwal, A., Etzioni, O., & Ang, S. D. (2015). Parsing Algebraic Word Problems into Equations. TACL, 3, 585–597.
34. Hosseini, M. J., Hajishirzi, H., Etzioni, O., & Kushman, N. (2014). Learning to Solve Arithmetic Word Problems with Verb Categorization. EMNLP 2014.
35. Roy, S., & Roth, D. (2016). Solving General Arithmetic Word Problems. arXiv:1608.01413.
36. Patel, A., Bhattamishra, S., & Goyal, N. (2021). Are NLP Models Really Able to Solve Simple Math Word Problems? NAACL 2021. arXiv:2103.07191.
37. Ling, W., Yogatama, D., Dyer, C., & Blunsom, P. (2017). Program Induction by Rationale Generation: Learning to Solve and Explain Algebraic Word Problems. ACL 2017.
38. Srivastava, A., Rastogi, A., Rao, A., Shoeb, A. A. M., Abid, A., Fisch, A., et al. (2022). Beyond the Imitation Game: Quantifying and Extrapolating the Capabilities of Language Models. arXiv:2206.04615.
39. Dasgupta, I., Lampinen, A. K., Chan, S. C. Y., Creswell, A., Kumaran, D., McClelland, J. L., & Hill, F. (2022). Language Models Show Human-Like Content Effects on Reasoning. arXiv:2207.07051.
40. Zhao, Z., Wallace, E., Feng, S., Klein, D., & Singh, S. (2021). Calibrate Before Use: Improving Few-Shot Performance of Language Models. ICML 2021.
41. Razeghi, Y., Logan, R. L., Gardner, M., & Singh, S. (2022). Impact of Pretraining Term Frequencies on Few-Shot Reasoning. arXiv:2202.07206.
42. Lewkowycz, A., Andreassen, A., Dohan, D., Dyer, E., Michalewski, H., Ramasesh, V., et al. (2022). Solving Quantitative Reasoning Problems with Language Models. NeurIPS 2022. arXiv:2206.14858.
43. Evans, J. St. B. T. (2010). Intuition and Reasoning: A Dual-Process Perspective. Psychological Inquiry, 21(4), 313–326.
44. Yoo, K. M., Park, D., Kang, J., Lee, S.-W., & Park, W. (2021). GPT3Mix: Leveraging Large-Scale Language Models for Text Augmentation. arXiv:2104.08826.
45. Meng, Y., Huang, J., Zhang, Y., & Han, J. (2022). Generating Training Data with Language Models: Towards Zero-Shot Language Understanding. arXiv:2202.04538.
46. Micaelli, P., & Storkey, A. (2019). Zero-Shot Knowledge Transfer via Adversarial Belief Matching. NeurIPS 2019.
47. Nayak, G. K., Mopuri, K. R., Shaj, V., Babu, R. V., & Chakraborty, A. (2019). Zero-Shot Knowledge Distillation in Deep Networks. ICML 2019.
48. Shen, C., Wang, X., Yin, Y., Song, J., Luo, S., & Song, M. (2021). Progressive Network Grafting for Few-Shot Knowledge Distillation. AAAI 2021.
49. Hu, E. J., Shen, Y., Wallis, P., Allen-Zhu, Z., Li, Y., Wang, S., et al. (2022). LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
50. Liu, P., Yuan, W., Fu, J., Jiang, Z., Hayashi, H., & Neubig, G. (2023). Pre-train, Prompt, and Predict: A Systematic Survey of Prompting Methods in Natural Language Processing. ACM Computing Surveys, 55(9), 1–35. arXiv:2107.13586.
51. Hsieh, C.-Y., Li, C.-L., Yeh, C.-K., Nakhost, H., Fujii, Y., Ratner, A., et al. (2023). Distilling Step-by-Step! Outperforming Larger Language Models with Less Training Data and Smaller Model Sizes. Findings of ACL 2023. arXiv:2305.02301.
52. Mukherjee, S., Mitra, A., Jawahar, G., Agarwal, S., Palangi, H., & Awadallah, A. (2023). Orca: Progressive Learning from Complex Explanation Traces of GPT-4. arXiv:2306.02707.
53. Shridhar, K., Stolfo, A., & Sachan, M. (2023). Distilling Reasoning Capabilities into Smaller Language Models. Findings of ACL 2023. arXiv:2212.00193.
54. DeepSeek-AI. (2025). DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948.
