# DeepSeekMath 论文精读：120B 网页数学语料与 GRPO，把 7B 开源模型推到 MATH 51.7%

> 逐节拆解 2024 年 DeepSeek-AI 的 DeepSeekMath 论文
>
> 适合读者：想理解“数学能力从哪来”、GRPO 到底改了什么、以及 RL 为什么只提升 Maj@K 的人

2024 年 2 月，DeepSeek-AI 发布了 DeepSeekMath 7B。它在竞赛级 MATH 基准上拿到 51.7% 的 Top1 准确率，不使用外部工具，也不做多数投票；同一模型采样 64 次做自洽（self-consistency），可以到 60.9%。作为参照，论文表格里 Gemini Ultra 是 53.2%，GPT-4 是 52.9%。论文称，这是开源社区第一次在 MATH 上越过 50%。

这个结果由两条线共同支撑。第一条是数据：从 Common Crawl 里迭代式地挖出 120B 数学相关 token，构建 DeepSeekMath Corpus；第二条是算法：提出 Group Relative Policy Optimization（GRPO），去掉 PPO 的 value model，用同一问题下多个采样输出的组内均值作 baseline。

但这篇论文的价值不只在“51.7%”这个数字。它还给了几个容易被忽略、甚至与直觉相反的结果：代码预训练对数学有帮助；只用 arXiv 论文做数学预训练，几乎没有帮助；RL 提升的是 Maj@K，不是 Pass@K；模型在几何和定理证明上明显偏弱。这些结论和边界，和主结果同样重要。

这篇精读按论文结构走：数据管线、语料验证、7B 基座、SFT、GRPO、RL 结果、统一范式、RL 为什么有效、预训练经验、边界与影响。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models |
| 作者 | Zhihong Shao、Peiyi Wang、Qihao Zhu、Runxin Xu、Junxiao Song、Xiao Bi、Haowei Zhang、Mingchuan Zhang、Y.K. Li、Y. Wu、Daya Guo |
| 机构 | DeepSeek-AI、清华大学、北京大学 |
| 发布 | 2024 年 2 月 arXiv:2402.03300；2024 年 4 月更新 v3 |
| 基座 | DeepSeek-Coder-Base-v1.5 7B |
| 预训练 | 继续训练 500B token；其中 120B 来自 DeepSeekMath Corpus |
| 指令微调 | 776K 条数学指令数据；CoT、PoT、TIR 三种格式 |
| 强化学习 | GRPO；144K 道 GSM8K / MATH 的 CoT 问题 |
| 评测 | GSM8K、MATH、MGSM-zh、CMATH、SAT、OCW、MMLU-STEM、miniF2F 等 |
| 关键数字 | MATH 51.7%；GSM8K 88.2%；64 次自洽 60.9%；语料 120B token |

论文的一句话结论是：

**DeepSeekMath 用一条可复用的网页数据选择管线，把 Common Crawl 变成 120B 数学 token；再用代码基座、数学继续预训练、776K 指令微调和 GRPO，把 7B 开源模型的 MATH Top1 推到 51.7%。GRPO 的核心不是新的策略梯度，而是用组内奖励归一化替代 PPO 的 value model，在降低显存的同时保留在线 RL 的探索能力。**

五个关键数字：

- **51.7%**：DeepSeekMath-RL 7B 在 MATH 上的 Top1；不用工具、不投票。
- **60.9%**：同一模型采样 64 次做自洽的结果；说明它的输出分布里已经包含正确答案。
- **120B**：DeepSeekMath Corpus 的 token 数；约为 Minerva 所用数学网页的 7 倍、OpenWebMath 的 9 倍。
- **82.9% → 88.2%**：GSM8K 上 Instruct 到 RL 的提升；MATH 是 46.8% → 51.7%。
- **776K / 144K**：SFT 数据量 / RL 问题量；RL 只用了 GSM8K 和 MATH 的 CoT 数据。

三个评测口径要先分清：

| 口径 | 含义 | 本文用法 |
|---|---|---|
| Top1 | 单次输出，不投票 | 主结果 51.7% |
| Maj@K | 采样 K 个输出，多数投票 | 64 次自洽 60.9% |
| Pass@K | K 个输出里至少一个正确 | 分析 RL 是否提升覆盖率 |

## 01 | 问题：开源模型差在哪

2023 年到 2024 年初，数学推理的头部模型基本是闭源的：GPT-4、Gemini Ultra，以及基于 PaLM 继续训练的 Minerva 540B。开源侧有 Llemma 34B、MAmmoTH 70B、WizardMath 70B、MetaMath 70B、ToRA 34B 等，但在竞赛级 MATH 上，7B 到 70B 的开源模型普遍还在 20% 到 40% 区间。

差距来自哪里？论文没有把答案押在“更大的模型”上。它选择了一个 7B 稠密模型，把重点放在三件事：

1. **数据**：公开网页里到底有多少可用的数学内容？能不能用一套可复用的管线把它挖出来？
2. **基座**：从代码模型继续训练，是否比从通用模型继续训练更适合数学？
3. **算法**：SFT 之后，能不能用在线 RL 进一步提升，同时不付出 PPO 那样的显存代价？

对应的就是论文的三段式：DeepSeekMath-Base 7B、DeepSeekMath-Instruct 7B、DeepSeekMath-RL 7B。三者不是三个独立模型，而是同一条训练链上的三个检查点。

![DeepSeekMath 的三段式](images/fig01-overview.png)

*图 1：代码基座 → 500B token 数学继续预训练 → 776K 指令微调 → GRPO。MATH Top1 从 36.2 到 46.8，再到 51.7。*

这里要先明确口径。论文的主结果“51.7%”有三个限定：**7B 模型、不用外部工具、不做投票**。如果允许工具集成推理（TIR），DeepSeekMath-RL 的 MATH 是 58.8%；如果允许 64 次采样自洽，是 60.9%。这三个数字不能混着用。

另外，DeepSeekMath 不是 MoE，也没有新架构。它的“新”在数据管线和 GRPO，不在 Transformer 结构。

## 02 | 数据：从 Common Crawl 里挖出 120B 数学 token

论文的第一个贡献是 DeepSeekMath Corpus。它的起点不是“把 Common Crawl 全喂进去”，而是一个**种子语料 + 分类器 + 领域回填**的迭代管线。

![120B 数学 token 的挖掘管线](images/fig02-data-pipeline.png)

*图 2：以 OpenWebMath 为种子训练 fastText，从 Common Crawl 召回数学网页；再用域名级统计和人工标注扩充种子，迭代四轮。*

### 2.1 第一轮：用 OpenWebMath 训练 fastText

论文选 OpenWebMath 作为初始种子语料。它是一个高质量数学网页集合，规模不大，但足够“干净”。用这个种子，论文训练了一个 fastText 分类器：

| 步骤 | 做法 | 关键数字 |
|---|---|---|
| 构造训练集 | 从种子语料随机取正例；从 Common Crawl 随机取负例 | 500K 正例 / 500K 负例 |
| 训练分类器 | fastText；向量维度 256；学习率 0.1；词 n-gram 最大 3；最小词频 3；3 个 epoch | 轻量、可快速迭代 |
| 预处理 CC | URL 去重 + 近去重 | 40B HTML 网页 |
| 召回与排序 | 用分类器给网页打分，按分数排序，只保留 top 部分 | 第一轮保留 top 40B token |

这里的 fastText 不是“质量裁判”，而是一个**高召回、低成本的过滤器**。它的作用是先把明显是数学的网页捞出来，再用排序把低质量内容压下去。论文用 top 40B、80B、120B、160B token 做了预训练试验，第一轮选择保留 top 40B token。

### 2.2 后面三轮：用域名统计回填种子

第一轮之后，很多数学网页仍然没被召回。原因很直接：种子语料的多样性不够，fastText 只认识“像 OpenWebMath 的网页”。

论文的做法是把 Common Crawl 按域名切开，统计每个域名下有多大比例的网页在第一轮被召回：

- 如果某个域名下超过 10% 的网页被召回，就把它判为“数学相关域名”，例如 mathoverflow.net；
- 然后人工标注这个域名下与数学内容相关的 URL 模式，例如 mathoverflow.net/questions；
- 这些 URL 下尚未被召回的网页，补充进种子语料；
- 用扩充后的种子重新训练 fastText，进入下一轮召回。

这个“域名级统计 + 人工标注 URL 模式”的设计很关键。它把人工成本集中在少量域名上，而不是逐页标注；同时又能把同一站点里未被召回的数学页面成批捞回来。

四轮之后，论文得到 35.5M 个数学网页，合计 120B token。第四轮时，约 98% 的数据已经在第三轮出现过，于是停止收集。

### 2.3 去污染：10-gram 精确匹配

为了避免 benchmark 污染，论文对数学训练语料做了过滤：

- 如果一段文本包含与 GSM8K、MATH、CMATH、AGIEval 等评测基准的任意子串完全匹配的 10-gram，就删除；
- 对于长度不足 10-gram、但至少有 3-gram 的基准文本，做精确匹配过滤。

这是一种偏保守的**字面匹配**去污染，不是语义去重。它能挡住原题和原答案的直接泄漏，但挡不住改述、翻译或换数字的变体。论文没有进一步讨论这一点。

### 2.4 这套管线真正可复用的地方

论文明确说，这套方法也适用于其他领域，比如代码。它的抽象结构是：

```text
种子语料
  → 训练轻量分类器
  → 从大语料召回
  → 域名/来源级统计
  → 人工标注少量模式
  → 扩充种子
  → 再训练分类器
```

真正贵的不是 fastText，而是“怎么定义种子”和“怎么在域名级做人工回填”。DeepSeekMath 的 120B 不是从天上掉下来的，它是四轮迭代、35.5M 网页、逐层过滤的结果。

## 03 | 验证：1.3B 上的语料对照实验

光说“语料大”没有意义，论文做了一个对照实验：用同一个 1.3B 模型（DeepSeek-LLM 1.3B），分别在四个数学语料上训练 150B token，再在 8 个基准上评测。

四个语料是：

- **MathPile**：8.9B token，多来源聚合，超过 85% 来自 arXiv；
- **OpenWebMath**：13.6B token，从 Common Crawl 过滤出的数学网页；
- **Proof-Pile-2**：51.9B token，包含 OpenWebMath、AlgebraicStack 和 arXiv；实验按 arXiv:Web:Code = 2:4:1 配比；
- **DeepSeekMath Corpus**：120.2B token，本文管线产出。

### 3.1 英文基准

| 语料（规模） | GSM8K | MATH |
|---|---|---|
| 不做数学训练 | 2.9% | 3.0% |
| MathPile（8.9B） | 2.7% | 3.3% |
| OpenWebMath（13.6B） | 11.5% | 8.9% |
| Proof-Pile-2（51.9B） | 14.3% | 11.2% |
| DeepSeekMath（120.2B） | 23.8% | 13.6% |

### 3.2 中文基准

| 语料（规模） | CMATH | Gaokao-MathQA |
|---|---|---|
| 不做数学训练 | 12.3% | 17.9% |
| MathPile（8.9B） | 1.2% | 2.8% |
| OpenWebMath（13.6B） | 16.8% | 14.2% |
| Proof-Pile-2（51.9B） | 19.9% | 11.7% |
| DeepSeekMath（120.2B） | 41.5% | 23.6% |

![1.3B 上的语料对照](images/fig03-corpus-bars.png)

*图 3：同一 1.3B 模型、每个语料 150B token。DeepSeekMath 在 GSM8K、MATH 和中文基准上都领先。*

论文的结论是三点：高质量、多语言、大规模。

- **高质量**：在 50B token 时，DeepSeekMath 已经优于 Proof-Pile-2 跑完一个 epoch 的结果；论文据此认为其平均质量更高。
- **多语言**：既有数学语料大多以英文为主，在中文基准上提升有限，甚至下降；DeepSeekMath 同时提升英文和中文。
- **大规模**：基线语料小，训练 150B token 时已经被重复多轮，曲线很快平台化；DeepSeekMath 的曲线更陡、持续时间更长。

### 3.3 这张表该怎么读

这张表很有说服力，但不是“纯质量”对照。它至少混了三个因素：

1. **质量**：网页筛选、去重、去污染带来的数据质量差异；
2. **规模**：DeepSeekMath 是 120B，MathPile 只有 8.9B；
3. **重复**：所有语料都训练 150B token，小语料因此被重复很多轮。MathPile 相当于 16.9 个 epoch，OpenWebMath 约 11 个 epoch，Proof-Pile-2 约 2.9 个 epoch，DeepSeekMath 约 1.25 个 epoch。

所以更准确的说法是：**在“固定训练 token 数”的实际条件下，DeepSeekMath 语料的综合收益最高**。这不能直接推出“网页数据质量一定高于 arXiv”或“120B 一定优于 50B”；要拆开这些因素，需要控制规模、重复次数和配比，论文没有做到那么细。

另外，这是 1.3B 模型上的结论。7B 模型上的数据配比是另一套实验，见下一节。

## 04 | 基座：7B 模型与 500B token 配方

DeepSeekMath-Base 7B 的初始化不是通用 LLM，而是 DeepSeek-Coder-Base-v1.5 7B。论文给的理由是：从代码训练模型出发，比从通用 LLM 出发更好。

这个选择本身就是一个结论：**代码预训练对数学有帮助**。第 10 节会用对照实验展开。

### 4.1 训练配方

DeepSeekMath-Base 继续训练 500B token，数据配比如下：

| 数据源 | 占比 | 说明 |
|---|---|---|
| 数学语料 | 56% | 120B 语料，约 2.3 epoch |
| GitHub 代码 | 20% | 保持代码能力 |
| 自然语言 | 10% | Common Crawl 英文 + 中文 |
| arXiv | 10% | 数学论文 |
| 代数代码 | 4% | AlgebraicStack |

训练设置基本沿用 1.3B 对照实验：AdamW，β1 = 0.9，β2 = 0.95，weight decay = 0.1；4K 上下文；峰值学习率 4.2e-4；batch size 10M token。

按 500B × 56% 折算，数学语料被采样约 280B token；语料本身是 120B，相当于约 2.3 个 epoch。论文没有明说 epoch 数，这是按占比的折算。

注意，arXiv 在 7B 配方里仍占 10%。论文后面的结论是“arXiv 单独训练没帮助”，但在混合配方里保留了一部分。这两件事不矛盾：**单独用 arXiv 训练无效，不等于混合配方里不能有 arXiv**。

### 4.2 数学基准

| 模型（规模） | GSM8K | MATH |
|---|---|---|
| Minerva 7B | 16.2% | 14.1% |
| Minerva 62B | 52.4% | 27.6% |
| Minerva 540B | 58.8% | 33.6% |
| Mistral 7B | 40.3% | 14.3% |
| Llemma 7B | 37.4% | 18.1% |
| Llemma 34B | 54.0% | 25.3% |
| DeepSeekMath-Base 7B | 64.2% | 36.2% |

DeepSeekMath-Base 7B 在 GSM8K 和 MATH 上都超过了 Minerva 540B，而后者是 77 倍大的闭源模型。论文用这个结果说明：**参数量不是数学推理的唯一关键因素，高质量数据可以让小模型追上大模型**。

这个比较需要加限定：Minerva 和 DeepSeekMath 的基座、数据、评测细节都不同，不是控制变量实验；“超过”是论文在各自公开设置下的对比，不是“7B 一定强于 540B”的普遍结论。

### 4.3 中文基准

| 模型（规模） | CMATH | Gaokao-MathQA |
|---|---|---|
| Mistral 7B | 44.9% | 23.4% |
| Llemma 34B | 56.1% | 26.2% |
| DeepSeekMath-Base 7B | 71.7% | 35.3% |

Gaokao-MathCloze 单列：Mistral 7B 5.1%，Llemma 34B 11.9%，DeepSeekMath-Base 7B 20.3%。

中文上的领先幅度比英文更大。论文把它归因于语料的多语言性：此前的工作大多只收集英文数学网页，DeepSeekMath 则包含高质量中文内容。

### 4.4 工具使用与形式化数学

| 模型（规模） | GSM+Py | MATH+Py |
|---|---|---|
| Mistral 7B | 48.5% | 18.2% |
| CodeLlama 34B | 52.7% | 23.5% |
| Llemma 34B | 64.6% | 26.3% |
| DeepSeekMath-Base 7B | 66.9% | 31.4% |

| 模型（规模） | miniF2F-valid | miniF2F-test |
|---|---|---|
| Mistral 7B | 18.9% | 18.0% |
| CodeLlama 34B | 18.5% | 18.0% |
| Llemma 34B | 21.0% | 21.3% |
| DeepSeekMath-Base 7B | 25.8% | 24.6% |

工具使用上，DeepSeekMath-Base 超过 Llemma 34B：GSM8K+Python 高 2.3 个点，MATH+Python 高 5.1 个点。形式化数学上，miniF2F-valid 是 25.8%，test 是 24.6%。

miniF2F 的评测方式要说明：模型生成证明草图，再由 Isabelle 的自动证明器 Sledgehammer 补全细节。它不是端到端的定理证明，而是“非形式化到形式化”的草图生成 + 自动补全。这个数字不能直接和端到端证明系统比。

### 4.5 通用能力：起点不同，结论不同

| 模型（规模） | MMLU | BBH |
|---|---|---|
| Mistral 7B | 62.4% | 55.7% |
| Coder-Base-v1.5†（起点） | 42.9% | 42.9% |
| Coder-Base-v1.5（最终） | 49.1% | 55.2% |
| DeepSeekMath-Base 7B | 54.9% | 59.5% |

| 模型（规模） | HumanEval | MBPP |
|---|---|---|
| Mistral 7B | 28.0% | 41.4% |
| Coder-Base-v1.5†（起点） | 40.2% | 52.6% |
| Coder-Base-v1.5（最终） | 43.2% | 60.4% |
| DeepSeekMath-Base 7B | 40.9% | 52.6% |

这张表有一个容易误读的地方。DeepSeekMath-Base 的初始化检查点是 **Coder-Base-v1.5†**，也就是学习率衰减之前的检查点；它的 MMLU / BBH 是 42.9 / 42.9，HumanEval / MBPP 是 40.2 / 52.6。相对这个真正的起点，数学训练带来的是：

- MMLU：42.9 → 54.9，+12.0；
- BBH：42.9 → 59.5，+16.6；
- HumanEval：40.2 → 40.9，+0.7；
- MBPP：52.6 → 52.6，0.0。

所以论文说“数学训练提升了语言理解与推理，同时保持了代码能力”，是相对这个起点说的。但如果拿它和**完成学习率衰减后的 Coder-Base-v1.5 最终版**比，代码指标是下降的：HumanEval 43.2 → 40.9，MBPP 60.4 → 52.6。这个对比同时混入了学习率衰减和数学继续训练两个因素，不能全部归因于数学训练；引用时要把“起点”说清楚。

## 05 | SFT：776K 数据与 Instruct 7B

DeepSeekMath-Base 之后，论文做了数学指令微调，得到 DeepSeekMath-Instruct 7B。

### 5.1 数据构成

SFT 数据总计 776K 条，覆盖英文和中文、不同数学领域和不同难度：

| 数据 | 内容 | 格式 |
|---|---|---|
| 英文 | GSM8K、MATH 的工具集成解答；MathInstruct 子集；Lila-OOD 训练集 | CoT / PoT / TIR |
| 中文 | K-12 数学题，覆盖 76 个子主题 | CoT / TIR |

三种格式分别是：

- **CoT**：自然语言逐步推理；
- **PoT**：把计算交给 Python 程序；
- **TIR**：自然语言推理与程序调用交替进行。

训练设置很轻：最大上下文 4K；训练 500 步；batch size 256；恒定学习率 5e-5。

### 5.2 Instruct 结果

| 模型（规模） | GSM8K | MATH |
|---|---|---|
| Gemini Ultra | 94.4% | 53.2% |
| GPT-4 | 92.0% | 52.9% |
| GLM-4 | 87.6% | 47.9% |
| Baichuan-3 | 88.2% | 49.2% |
| Qwen 72B | 78.9% | 35.2% |
| DeepSeek-LLM-Chat 67B | 84.1% | 32.6% |
| DeepSeekMath-Instruct 7B | 82.9% | 46.8% |

| 模型（规模） | MGSM-zh | CMATH |
|---|---|---|
| GPT-4 | - | 86.0% |
| DeepSeek-LLM-Chat 67B | 74.0% | 80.3% |
| DeepSeekMath-Instruct 7B | 73.2% | 84.6% |

原表中部分基线（灰色数字）是 32 候选多数投票，DeepSeekMath 行是 Top1；这里直接列数，跨行比较时要注意口径。

在不使用工具的情况下，Instruct 7B 的 MATH 是 46.8%，超过所有开源模型，也超过 Gemini Pro、Inflection-2 等部分闭源模型；但低于 GPT-4 的 52.9% 和 Gemini Ultra 的 53.2%。论文的说法是“rivals GLM-4 和 Baichuan-3”，不是“超过 GPT-4”。

工具集成推理下，Instruct 7B 的 MATH 是 57.4%，GSM8K 是 83.7%，MGSM-zh 是 72.0%，CMATH 是 84.3%。这个成绩超过所有开源模型，但距离 GPT-4 Code Interpreter 的 69.7% 仍有明显差距。

### 5.3 SFT 的边界

- **数据量不大**：776K 条，训练 500 步；这说明基座和预训练数据贡献了大部分能力，SFT 更像“格式对齐 + 任务激活”。
- **配比未披露**：论文给了来源和总量，但没有给英文/中文、CoT/PoT/TIR 各占多少的精确比例；复现时只能按来源重建。
- **基线不可控**：表里的闭源和开源分数来自不同论文、不同评测设置；有些是 Top1，有些是 32 候选多数投票（表中灰色数字）。直接排名要谨慎。
- **CoT 与 TIR 要分开看**：46.8% 和 57.4% 是两个设置，不是同一个模型的两种说法。

## 06 | GRPO：把 value model 换成组内基线

RL 部分是这篇论文最重要的算法贡献。要理解 GRPO，先要理解 PPO 在 LLM 上的痛点。

### 6.1 PPO 的回顾

PPO 的替代目标是：

```text
J_PPO(θ) = E[ (1/|o|) Σ_t
  min( ρ_t(θ)·A_t,
       clip(ρ_t(θ), 1-ε, 1+ε)·A_t ) ]
ρ_t(θ) = π_θ(o_t|q,o_<t) / π_old(o_t|q,o_<t)
```

其中 `A_t` 由 GAE 估计，依赖一个学习到的 value function `V_ψ`。在 RLHF 里，通常还要在 reward 上减掉一项逐 token 的 KL 惩罚：

```text
r_t = r_φ(q,o_≤t)
      - β·log( π_θ(o_t|q,o_<t)
               / π_ref(o_t|q,o_<t) )
```

问题在于：value function 通常是和 policy 同规模的另一个模型。它带来额外的显存和计算；而且 LLM 的 reward 往往只在最后一个 token 给出，要求 value function 对每个 token 都估得准，本身就很困难。

### 6.2 GRPO 的改法

GRPO 不再训练 value model。对每个问题 `q`，它从旧策略采样一组输出 `{o_1, ..., o_G}`，用组内奖励的均值和标准差做归一化，得到每个输出的相对优势：

```text
Â_i,t = (r_i - mean(r)) / std(r)
```

在结果监督（outcome supervision）下，同一个输出里的所有 token 共享这个优势。目标函数是：

```text
J_GRPO(θ) = E[ (1/G) Σ_i (1/|o_i|) Σ_t
  min( ρ_i,t(θ)·Â_i,t,
       clip(ρ_i,t(θ), 1-ε, 1+ε)·Â_i,t )
  - β·D_KL[π_θ || π_ref] ]
```

和 PPO 的区别有三点：

1. **baseline 来自组内均值**，不是学习到的 value function；
2. **KL 直接加在 loss 里**，不是加在 reward 里；这样 advantage 的计算不需要把 KL 卷进去；
3. **KL 用无偏估计器**：

```text
D_KL[π_θ||π_ref] =
  π_ref(o_i,t|q,o_i,<t) / π_θ(o_i,t|q,o_i,<t)
  - log( π_ref(...) / π_θ(...) ) - 1
```

这个估计器保证非负。

### 6.3 结果监督与过程监督

GRPO 支持两种监督粒度：

| 监督方式 | 奖励位置 | 优势计算 |
|---|---|---|
| 结果监督（OS） | 每个输出末尾一个奖励 | 组内归一化后，所有 token 共享 |
| 过程监督（PS） | 每个推理步骤末尾一个奖励 | 对步骤奖励做组内归一化，再对后续步骤求和 |

过程监督的直觉是：复杂数学题里，最终答案对不代表中间步骤对；步骤级奖励能提供更细的梯度。论文的 1.3B 对照实验里，GRPO+PS 优于 GRPO+OS。

### 6.4 迭代 RL

论文还给了迭代版 GRPO（Algorithm 1）：

- 每一轮迭代开始时，把当前 policy 设为 reference model；
- 用当前 policy 采样，训练 reward model；
- reward model 用 replay 机制继续训练，保留 10% 历史数据；
- 再用新的 reward model 训练 policy。

这解决的是“旧 reward model 跟不上新 policy”的问题。论文做了两轮迭代，第一轮提升最大，第二轮继续提升但幅度变小。

### 6.5 主实验的超参数

| 超参数 | 值 |
|---|---|
| RL 问题数 | 约 144K（GSM8K / MATH 的 CoT 问题） |
| reward model 初始化 | DeepSeekMath-Base 7B |
| reward model 学习率 | 2e-5 |
| policy 学习率 | 1e-6 |
| KL 系数 β | 0.04 |
| 每个问题采样数 G | 64 |
| 最大长度 | 1024 |
| batch size | 1024 |
| 每个探索阶段的策略更新次数 | 1 |

![PPO 与 GRPO 的结构对比](images/fig04-grpo.png)

*图 4：PPO 需要 policy、value、reward、reference 四个模型；GRPO 去掉 value model，用组内 mean/std 计算优势。*

### 6.6 三个容易被忽略的点

**第一，主实验里策略每个探索阶段只更新一次。** 这意味着 PPO 的 clip 和 multi-epoch 复用基本不参与；GRPO 在这个设置下更接近“带组内基线的在线策略梯度”。论文仍然把它放在 PPO 家族里，但读者不要把“GRPO 的收益”全部归给 clip。

**第二，去掉 value model 不等于没有额外模型。** reward model 和 reference model 仍然存在；reward model 在迭代 RL 里还会继续训练。GRPO 省下的是“与 policy 同规模的 value model + GAE”，不是“所有辅助模型”。

**第三，组内归一化有零方差问题。** 如果一个组里所有输出全对或全错，`std(r) = 0`，归一化需要额外保护。论文没有展开这个实现细节；后来的 GRPO 实现通常会在这类组上把优势置零或跳过。

论文声称 GRPO “显著降低训练资源”，但没有给出显存或 GPU 小时的数字。能确认的是结构上少了一个 value model；具体省多少，取决于实现、并行方式和 reward model 的开销。

### 6.7 省下的显存，粗算一下

论文只说 value model “通常与 policy 同规模”，没有给显存曲线。我们可以做一个很粗的账本，但要说清楚这是推算，不是论文数字：

- 7B 参数按混合精度 + Adam 训练，常用估算是 16 字节/参数：fp16 权重 2 + 梯度 2 + fp32 master 权重 4 + Adam 一阶/二阶矩 8；
- 7B × 16 字节 ≈ 112GB；
- 如果 value model 与 policy 同规模，去掉它大约省下 112GB 的训练状态。

这个数字不能直接等同于“显存下降 112GB”。实际训练会用 ZeRO/FSDP 切分、offload、梯度累积；value model 可能更小，也可能共享部分参数；reward model 和 reference model 仍然占显存。准确的说法是：**GRPO 在结构上省掉了一份与 policy 同规模的可训练模型，以及 GAE 的前向/反向开销；具体节省取决于实现。**

## 07 | RL 结果：88.2 与 51.7

DeepSeekMath-RL 7B 从 Instruct 7B 出发，只用 GSM8K 和 MATH 的 CoT 问题做 RL。结果如下。

### 7.1 Chain-of-Thought

| 模型（规模） | GSM8K | MATH |
|---|---|---|
| GPT-4 | 92.0% | 52.9% |
| Gemini Ultra | 94.4% | 53.2% |
| DeepSeekMath-Instruct 7B | 82.9% | 46.8% |
| DeepSeekMath-RL 7B | 88.2% | 51.7% |

| 模型（规模） | MGSM-zh | CMATH |
|---|---|---|
| GPT-4 | - | 86.0% |
| DeepSeekMath-Instruct 7B | 73.2% | 84.6% |
| DeepSeekMath-RL 7B | 79.6% | 88.8% |

### 7.2 Tool-Integrated Reasoning

| 模型（规模） | GSM8K | MATH |
|---|---|---|
| GPT-4 Code Interpreter | 97.0% | 69.7% |
| DeepSeekMath-Instruct 7B | 83.7% | 57.4% |
| DeepSeekMath-RL 7B | 86.7% | 58.8% |

| 模型（规模） | MGSM-zh | CMATH |
|---|---|---|
| DeepSeekMath-Instruct 7B | 72.0% | 84.3% |
| DeepSeekMath-RL 7B | 78.4% | 87.6% |

![RL 之后的四个基准](images/fig05-rl-gains.png)

*图 5：CoT 与 TIR 两种设置下，Instruct 到 RL 的全部提升。CoT 的 MATH 提升 +4.9，TIR 的 MATH 只提升 +1.4。*

### 7.3 提升幅度

| 基准 | Instruct | RL（提升） |
|---|---|---|
| GSM8K（CoT） | 82.9% | 88.2%（+5.3） |
| MATH（CoT） | 46.8% | 51.7%（+4.9） |
| MGSM-zh（CoT） | 73.2% | 79.6%（+6.4） |
| CMATH（CoT） | 84.6% | 88.8%（+4.2） |
| GSM8K（TIR） | 83.7% | 86.7%（+3.0） |
| MATH（TIR） | 57.4% | 58.8%（+1.4） |
| MGSM-zh（TIR） | 72.0% | 78.4%（+6.4） |
| CMATH（TIR） | 84.3% | 87.6%（+3.3） |

三个观察：

1. **域内提升大**：GSM8K +5.3、MATH +4.9；这两个是 RL 训练数据覆盖的基准。
2. **域外也有提升**：MGSM-zh +6.4、CMATH +4.2。训练数据只有英文 GSM8K/MATH 的 CoT 问题，中文基准的进步说明 RL 至少改善了一些可迁移的推理行为或输出分布。
3. **TIR 的 MATH 提升很小**：+1.4。因为 RL 只用 CoT 格式数据，没有用 TIR 数据；工具集成推理的收益没有被 RL 直接强化。

### 7.4 和 GPT-4 的距离

“approaching GPT-4”要按基准拆开：

- MATH（CoT）：51.7 vs 52.9，差 1.2 个点；
- GSM8K（CoT）：88.2 vs 92.0，差 3.8 个点；
- MATH（TIR）：58.8 vs 69.7，差 10.9 个点；
- GSM8K（TIR）：86.7 vs 97.0，差 10.3 个点。

所以更准确的说法是：**在无工具的 MATH 上接近 GPT-4，在 GSM8K 和工具集成推理上仍有明显差距**。论文的摘要说“approaching the performance level of Gemini-Ultra and GPT-4”，指的是 MATH 这个单项，不是全面追平。

另外，论文 Table 5 里部分基线分数是 32 候选多数投票（灰色数字），DeepSeekMath 的数字是 Top1；跨行比较时要注意口径。

## 08 | 统一范式：SFT、RFT、DPO、PPO、GRPO 是同一个梯度

论文的第二个重要贡献，是给这些方法一个统一的梯度视角；附录 A.1 给了每种方法的完整推导，这里只保留结论。任何训练方法的梯度都可以写成：

```text
∇J_A(θ) = E[(q,o)~D]
  (1/|o|) Σ_t GC_A(q,o,t,π_rf)
  · ∇_θ log π_θ(o_t|q,o_<t)
```

它把方法拆成三个组件：

1. **数据源 D**：训练数据从哪来；
2. **奖励函数 π_rf**：奖励信号从哪来；
3. **算法 A**：把数据和奖励加工成梯度系数 GC，决定每个 token 被强化或惩罚的力度。

在这个视角下：

| 方法 | 数据源 | 梯度系数 |
|---|---|---|
| SFT | SFT 数据 | 1 |
| RFT | SFT 模型采样 | 答案对为 1，错为 0 |
| DPO | SFT 模型采样 | 成对偏好的 sigmoid 权重 |
| Online RFT | 实时策略采样 | 答案对为 1，错为 0 |
| PPO | 实时策略采样 | GAE 优势 |
| GRPO | 实时策略采样 | 组内归一化优势 + KL 项 |

![统一范式：数据源 × 梯度系数](images/fig06-unified.png)

*图 6：横轴是离线/在线采样，纵轴是均匀/分级梯度系数。RFT 与 Online RFT 只差数据源；GRPO 与 Online RFT 只差梯度系数。*

### 8.1 数据源：在线优于离线

论文在 1.3B 的 DeepSeekMath-Instruct 上比较了 RFT 和 Online RFT：

- RFT 的数据来自初始 SFT 模型的采样，离线；
- Online RFT 的数据来自实时策略的采样，在线。

结果（论文 Figure 5）：两者在早期接近，后期 Online RFT 明显领先。论文的解释是：训练初期 actor 和 SFT 模型很像，采样差异小；训练后期 actor 偏离 SFT，实时采样才能提供更有用的探索数据。

### 8.2 梯度系数：带符号、分级优于 0/1

RFT 和 Online RFT 的梯度系数只有 0 和 1：答对给 1，答错给 0。它们不会惩罚错误答案，也不会区分“答得有多好”。

GRPO 的梯度系数是组内归一化后的优势：答对的输出得到正权重，答错的输出得到负权重，而且权重随相对奖励大小变化。论文的 1.3B 对照显示：

```text
GRPO+PS > GRPO+OS > Online RFT > RFT
```

也就是说，**在线采样**和**带符号、分级的梯度系数**各自带来增益；过程监督（PS）又比结果监督（OS）更好。

### 8.3 迭代 RL：第一轮收益最大

论文 Figure 6 是 7B 模型上的迭代 RL。下表的起止点按图读取，是约数，不是论文表格里的精确值：

| 迭代 | GSM8K 起点 → 终点 | MATH 起点 → 终点 |
|---|---|---|
| Iteration-0 | 83.0% → 86.0% | 46.8% → 49.5% |
| Iteration-1 | 86.5% → 88.0% | 49.3% → 51.5% |
| Iteration-2 | 87.5% → 89.0% | 50.0% → 51.7% |

第一轮提升最大，第二轮继续提升但幅度变小。论文的解释是：新一轮 reward model 能更好地匹配当前 policy；但收益会递减。

### 8.4 这个范式的边界

统一范式是一个**描述框架**，不是等价性证明。它把方法写成同一个梯度的不同参数化，但：

- DPO 的梯度系数来自偏好模型的闭式重参数化，和 PPO/GRPO 的在线优势不是同一个东西；
- PPO 的 GAE 依赖 value function，GRPO 的组内优势依赖采样组大小 G；
- RFT/Online RFT 的 0/1 权重和 GRPO 的连续权重，在优化动力学上不同；
- 论文 Figure 5 的对照是 1.3B 模型，不是 7B；不能把 1.3B 的排序直接外推到所有规模。

但作为“该调哪个旋钮”的检查表，它非常有用：数据源、奖励函数、梯度系数，三件事分开看，比笼统地说“RL 比 SFT 强”要清楚得多。

## 09 | 为什么 RL 有效：Maj@K 涨，Pass@K 不涨

这是论文最容易被忽略、也最值得反复读的一节。

论文比较了 Instruct 和 RL 模型在 GSM8K、MATH 上的 Maj@K 与 Pass@K。Maj@K 是采样 K 个输出后多数投票的准确率；Pass@K 是 K 个输出里至少有一个正确的概率。

![Maj@K 与 Pass@K](images/fig07-pass-maj.png)

*图 7：RL 提升 Maj@K，但基本不改变 Pass@K；GSM8K 高 K 时 RL 的 Pass@K 甚至略低。曲线按论文 Figure 7 读取，是近似值。*

从图上读出的近似端点：

| 指标 | GSM8K Instruct | GSM8K RL |
|---|---|---|
| Maj@1 | 81.5% | 88.0% |
| Maj@64 | 89.3% | 90.9% |
| Pass@1 | 81.5% | 88.3% |
| Pass@64 | 99.0% | 97.2% |

| 指标 | MATH Instruct | MATH RL |
|---|---|---|
| Maj@1 | 45.0% | 51.0% |
| Maj@64 | 60.0% | 61.0% |
| Pass@1 | 45.0% | 51.0% |
| Pass@64 | 87.5% | 86.0% |

论文的结论是：**RL 增强了 Maj@K，但没有增强 Pass@K**。换句话说，RL 没有让模型“会做更多题”，而是让模型“更稳定地选出它本来就会做的题”。

这个解释很重要：

- 如果 Pass@K 已经很高，说明正确答案已经在模型的输出分布里，RL 可以做“分布锐化”，提高多数投票命中率；
- 如果 Pass@K 很低，说明模型根本采不到正确答案，RL 只靠奖励很难无中生有；
- 这也解释了为什么 RL 在 GSM8K/MATH 这类有标准答案、且模型已有一定覆盖率的任务上有效，但在更开放的推理任务上不一定。

论文的原话是：RL 的提升“attributed to boosting the correct response from TopK rather than the enhancement of fundamental capabilities”。这句话在 2024 年看是谨慎的；放到后来的 RLVR 讨论里，它其实是一个核心争议：RL 到底是在“激发”已有能力，还是在“创造”新能力？DeepSeekMath 的证据倾向于前者。

边界也要说清楚：这是 7B 模型、两个数学基准、温度 0.7、K 最大 64 的结果；不能直接推广到所有任务和所有规模。

### 9.1 论文给出的三个改进方向

论文第 5.2.3 节把“更有效的 RL”拆成三个组件，每个组件都留了问题：

- **数据源**：本文只用了 SFT 问题的在线采样和朴素 nucleus sampling；未来可以试 OOD 问题、树搜索等更强的解码策略，以及更高效的推理/采样。
- **算法**：所有方法都“信任”奖励信号，但奖励不可能永远可靠；需要能抗噪的 RL，以及 weak-to-strong 对齐。
- **奖励函数**：奖励模型要能泛化到 OOD 问题和高级解码输出；要能表达不确定性；要能高效构建高质量的过程奖励模型。

这三条和前面的统一范式是对应的：数据源、算法、奖励函数，正好是三个旋钮。论文没有解决它们，只是把问题摆清楚了。

## 10 | 预训练经验：代码有用，arXiv 没用

论文第 5 节的两个预训练结论，比主结果更“反直觉”。

### 10.1 代码训练提升数学推理

论文用 DeepSeek-LLM 1.3B 做了两组对照：

- **两阶段**：先 400B 通用 token 或 400B 代码 token，再 150B 数学 token；
- **一阶段**：只训 150B 数学 token，或 400B 代码 + 150B 数学混合训练。

数学推理结果（部分）：

| 训练设置 | GSM8K | MATH |
|---|---|---|
| 无继续训练 | 2.9% | 3.0% |
| 通用 400B → 数学 150B | 19.1% | 14.4% |
| 代码 400B → 数学 150B | 21.9% | 15.3% |
| 只训数学 150B | 20.5% | 13.1% |
| 代码 400B + 数学 150B 混合 | 17.6% | 12.1% |

| 训练设置 | GSM+Py | MATH+Py |
|---|---|---|
| 无继续训练 | 2.7% | 2.3% |
| 通用 400B → 数学 150B | 14.3% | 6.7% |
| 代码 400B → 数学 150B | 17.4% | 9.4% |
| 只训数学 150B | 11.4% | 6.5% |
| 代码 400B + 数学 150B 混合 | 19.7% | 13.5% |

结论分两层：

- **两阶段**：代码预训练后再做数学训练，在无工具和有工具的设置下都优于“通用预训练 → 数学训练”。代码先验对数学有帮助。
- **一阶段**：代码 + 数学混合训练，工具使用（GSM8K+Python、MATH+Python）最好，但无工具的数学推理反而下降（GSM8K 17.6 vs 21.9）。论文猜测是 1.3B 容量有限，同时吸收代码和数学数据会互相挤占。

通用与代码能力的结果（部分）：

| 训练设置 | MMLU | BBH |
|---|---|---|
| 无继续训练 | 24.5% | 28.1% |
| 代码 400B → 数学 150B | 36.2% | 35.3% |
| 只训数学 150B | 32.3% | 32.5% |
| 代码 400B + 数学 150B 混合 | 33.5% | 35.6% |

| 训练设置 | HumanEval | MBPP |
|---|---|---|
| 无继续训练 | 12.2% | 13.0% |
| 代码 400B → 数学 150B | 12.2% | 17.0% |
| 只训数学 150B | 11.6% | 13.2% |
| 代码 400B + 数学 150B 混合 | 29.3% | 39.4% |

两阶段训练会“遗忘”代码：代码 400B 时 HumanEval 25.0%、MBPP 40.0%，再训 150B 数学后掉到 12.2%、17.0%。一阶段混合训练能缓解遗忘，代码指标回到 29.3%、39.4%。

这组实验回答了一个长期争论：**代码训练是否提升推理？** 论文的答案是：至少对数学推理，是；但混合训练在 1.3B 上会牺牲无工具数学，容量是限制因素。

### 10.2 arXiv 论文几乎没有帮助

论文又用两个 arXiv 语料做对照：

- **MathPile**：8.9B token，85% 以上是 arXiv；
- **ArXiv-RedPajama**：28.0B token，arXiv LaTeX 全文。

在 1.3B 和 7B 两个模型上，只用 arXiv 语料做数学训练，结果是没有明显提升，甚至下降：

| 模型 / 语料 | GSM8K | MATH |
|---|---|---|
| 1.3B / 无数学训练 | 2.9% | 3.0% |
| 1.3B / MathPile | 2.7% | 3.3% |
| 1.3B / ArXiv-RedPajama | 3.3% | 3.4% |
| 7B / 无数学训练 | 29.0% | 12.5% |
| 7B / MathPile | 23.6% | 11.5% |
| 7B / ArXiv-RedPajama | 28.1% | 11.1% |

形式化数学上也一样：

| 语料 | miniF2F-valid | miniF2F-test |
|---|---|---|
| 无数学训练 | 20.1% | 21.7% |
| MathPile | 16.8% | 16.4% |
| ArXiv-RedPajama | 14.8% | 11.9% |

论文的结论是“arXiv papers seem ineffective in improving mathematical reasoning”。这个结论需要加三个限定，论文自己也列了：

- 只研究了 arXiv 单独训练，没有研究它和其他数据混合的效果；
- 只看了本文的基准，没有看定理非形式化等任务；
- 只在 1.3B 和 7B 上做，没有验证更大规模。

所以更准确的说法是：**在这套评测和这个规模上，arXiv-only 数学预训练没有带来收益；不能据此说 arXiv 对所有数学能力都无用**。

## 11 | 边界：论文没回答的问题

这篇论文的实验很扎实，但边界也很清楚。下面这些点，引用时最好一起说。

| 维度 | 论文证据 | 边界 |
|---|---|---|
| 几何与定理证明 | 作者自述 dry run 中三角形、椭圆相关问题做不好 | 数据选择偏差；形式化数学靠 Sledgehammer 补全 |
| Few-shot | DeepSeekMath 零样本与少样本表现接近 | GPT-4 能通过 few-shot 继续提升；7B 规模限制 |
| 数据污染 | 10-gram 精确匹配去污染 | 挡不住改述、翻译、换数字的变体 |
| 基线可比性 | 论文 Table 5 汇总多家模型 | 不同论文、不同评测设置；部分基线是 32 候选多数投票 |
| RL 计算成本 | 未给 GPU 小时、显存、完整超参表 | 只能复现配方，不能复现账单 |
| GRPO 显存 | 结构上少一个 value model | 没有量化；reward model 和 reference model 仍在 |
| RL 数据范围 | 144K GSM8K/MATH CoT 问题 | 域外提升有限；TIR 的 MATH 只 +1.4 |
| RL 监督粒度 | 论文同时给了 OS 与 PS | 7B 主实验用哪种、reward model 怎么构造，正文没有细到可复现 |
| 模型规模 | 1.3B 与 7B 对照 | 不能直接外推到 70B/更大模型 |
| 代码能力 | 相对初始化检查点保持 | 相对 Coder 最终版更低，但混入了学习率衰减因素 |
| “接近 GPT-4” | MATH 51.7 vs 52.9 | GSM8K、TIR 仍有明显差距 |

几个值得展开的点：

**第一，几何和定理证明是明显短板。** 论文在结论里承认，模型在三角形、椭圆等问题上表现不好，可能是预训练和微调数据的 selection bias。这说明“MATH 高分”不等于“几何能力全面”。

**第二，few-shot 没有带来增益。** 论文说 DeepSeekMath 在零样本和少样本下表现相似，而 GPT-4 能利用 few-shot 示例继续提升。这是 7B 规模的一个限制，也提醒读者：不要把“数学专精”理解成“通用推理全面”。

**第三，RL 的收益是“分布锐化”，不是“能力创造”。** 第 9 节的 Maj@K / Pass@K 是全文最重要的边界之一。它意味着：如果基座的 Pass@K 不够高，单靠 RL 很难把能力“变出来”；这时更需要更好的预训练数据、更强的基座，或者测试时搜索/验证。

**第四，GRPO 的“省显存”没有被量化。** 论文说它显著降低训练资源，结构上也确实少了一个 value model；但没有给显存曲线、吞吐或 GPU 小时。引用时最好说“结构上省掉 value model”，而不是“省了一半显存”。

**第五，论文 Table 5 的跨模型比较不是控制实验。** 不同模型的分数来自不同论文，评测框架、prompt、是否投票都可能不同；表中灰色数字还是 32 候选多数投票。把 51.7% 和 52.9% 直接排成“谁更强”，需要谨慎。

## 12 | 影响：GRPO 之后

DeepSeekMath 发表于 2024 年 2 月。它留下的东西，比 51.7% 这个数字更持久。

**第一，GRPO 成了 LLM 推理 RL 的常用算法。** 后续 DeepSeek-R1 的 R1-Zero 训练使用了 GRPO；Qwen2.5 等技术报告也采用了 GRPO 或类似的无 critic 方案。GRPO 的“组内基线 + 无 value model”结构，后来被大量开源实现复用。

**第二，数据管线的思路有复用价值。** “种子语料 → 轻量分类器 → 大语料召回 → 来源级统计 → 人工回填”这套流程不依赖数学，原则上也可以迁移到代码、法律、医学等领域。它的价值在于把“人工标注”集中在少量高价值来源上。

**第三，统一范式影响了后来对 RLHF/RLVR 的讨论。** 把 SFT、RFT、DPO、PPO、GRPO 写成同一个梯度的不同梯度系数，让“数据源、奖励函数、算法”成为三个可独立分析的旋钮。这个视角在后续的 RLVR、拒绝采样、偏好优化工作中反复出现。

**第四，“RL 只提升 Maj@K”这个观察，提前埋下了后来的争议。** 2025 年以来，关于 RLVR 是“激发”还是“创造”能力的讨论越来越多；DeepSeekMath 的 Maj@K/Pass@K 实验，是这场讨论里较早、较干净的证据之一。

## 13 | 结论

三句话总结这篇论文：

**第一，DeepSeekMath 的主要贡献是“数据 + 算法”的组合，而不是新架构。** 120B 网页数学语料、代码基座、776K 指令数据、GRPO，四件事叠在一起，把 7B 开源模型的 MATH Top1 推到 51.7%。

**第二，GRPO 的价值在于用组内奖励归一化替代 value model。** 它保留了在线 RL 的探索能力，去掉了与 policy 同规模的 critic；但主实验每个探索阶段只更新一次，clip 基本不参与，收益更多来自组内基线和在线采样。

**第三，这篇论文最重要的边界是“RL 提升 Maj@K，不提升 Pass@K”。** RL 让模型更稳定地选出它本来就会做的题，而不是无中生有地创造新能力；这也解释了为什么基座、数据和覆盖率仍然是数学推理的天花板。

## 参考文献

1. Shao, Z., Wang, P., Zhu, Q., Xu, R., Song, J., Bi, X., Zhang, H., Zhang, M., Li, Y. K., Wu, Y., Guo, D. DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models. arXiv:2402.03300, 2024.
2. Hendrycks, D., Burns, C., Kadavath, S., Arora, A., Basart, S., Tang, E., Song, D., Steinhardt, J. Measuring Mathematical Problem Solving With the MATH Dataset. arXiv:2103.03874, 2021.
3. Cobbe, K., Kosaraju, V., Bavarian, M., Chen, M., Jun, H., Kaiser, L., Plappert, M., Tworek, J., Hilton, J., Nakano, R., Hesse, C., Schulman, J. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
4. Lewkowycz, A., Andreassen, A., Dohan, D., Dyer, E., Michalewski, H., Ramasesh, V., Slone, A., Anil, C., Schlag, I., Gutman-Solo, T., Wu, Y., Neyshabur, B., Gur-Ari, G., Misra, V. Solving Quantitative Reasoning Problems with Language Models. NeurIPS 2022.
5. Paster, K., Santos, M. D., Azerbayev, Z., Ba, J. OpenWebMath: An Open Dataset of High-Quality Mathematical Web Text. arXiv:2310.06786, 2023.
6. Azerbayev, Z., Schoelkopf, H., Paster, K., Santos, M. D., McAleer, S., Jiang, A. Q., Deng, J., Biderman, S., Welleck, S. Llemma: An Open Language Model for Mathematics. arXiv:2310.10631, 2023.
7. Wang, Z., Xia, R., Liu, P. Generative AI for Math: Part I - MathPile: A Billion-Token-Scale Pretraining Corpus for Math. arXiv:2312.17120, 2023.
8. Guo, D., Zhu, Q., Yang, D., Xie, Z., Dong, K., Zhang, W., Chen, G., Bi, X., Wu, Y., Li, Y. K., Luo, F., Xiong, Y., Liang, W. DeepSeek-Coder: When the Large Language Model Meets Programming - The Rise of Code Intelligence. arXiv:2401.14196, 2024.
9. DeepSeek-AI. DeepSeek LLM: Scaling Open-Source Language Models with Longtermism. arXiv:2401.02954, 2024.
10. Joulin, A., Grave, E., Bojanowski, P., Douze, M., Jégou, H., Mikolov, T. fastText.zip: Compressing Text Classification Models. arXiv:1612.03651, 2016.
11. Wei, J., Wang, X., Schuurmans, D., Bosma, M., Ichter, B., Xia, F., Chi, E. H., Le, Q. V., Zhou, D. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022.
12. Chen, W., Ma, X., Wang, X., Cohen, W. W. Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks. arXiv:2211.12588, 2022.
13. Gao, L., Madaan, A., Zhou, S., Alon, U., Liu, P., Yang, Y., Callan, J., Neubig, G. PAL: Program-Aided Language Models. ICML 2023.
14. Gou, Z., Shao, Z., Gong, Y., Shen, Y., Yang, Y., Huang, M., Duan, N., Chen, W. ToRA: A Tool-Integrated Reasoning Agent for Mathematical Problem Solving. arXiv:2309.17452, 2023.
15. Yue, X., Qu, X., Zhang, G., Fu, Y., Huang, W., Sun, H., Su, Y., Chen, W. MAmmoTH: Building Math Generalist Models through Hybrid Instruction Tuning. arXiv:2309.05653, 2023.
16. Mishra, S., Finlayson, M., Lu, P., Tang, L., Welleck, S., Baral, C., Rajpurohit, T., Tafjord, O., Sabharwal, A., Clark, P., Kalyan, A. LILA: A Unified Benchmark for Mathematical Reasoning. EMNLP 2022.
17. Zhong, W., Cui, R., Guo, Y., Liang, Y., Lu, S., Wang, Y., Saied, A., Chen, W., Duan, N. AGIEval: A Human-Centric Benchmark for Evaluating Foundation Models. arXiv:2304.06364, 2023.
18. Wei, T., Luan, J., Liu, W., Dong, S., Wang, B. CMATH: Can Your Language Model Pass Chinese Elementary School Math Test? arXiv:2306.16636, 2023.
19. Shi, F., Suzgun, M., Freitag, M., Wang, X., Srivats, S., Vosoughi, S., Chung, H. W., Tay, Y., Ruder, S., Zhou, D., Das, D., Wei, J. Language Models are Multilingual Chain-of-Thought Reasoners. ICLR 2023.
20. Jiang, A. Q., Welleck, S., Zhou, J. P., Li, W., Liu, J., Jamnik, M., Lacroix, T., Wu, Y., Lample, G. Draft, Sketch, and Prove: Guiding Formal Theorem Provers with Informal Proofs. arXiv:2210.12283, 2022.
21. Zheng, K., Han, J. M., Polu, S. miniF2F: A Cross-System Benchmark for Formal Olympiad-Level Mathematics. arXiv:2109.00110, 2021.
22. Wenzel, M., Paulson, L. C., Nipkow, T. The Isabelle Framework. TPHOLs 2008.
23. Paulson, L. C. Three Years of Experience with Sledgehammer, a Practical Link Between Automatic and Interactive Theorem Provers. PAAR 2010.
24. Schulman, J., Wolski, F., Dhariwal, P., Radford, A., Klimov, O. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
25. Schulman, J., Moritz, P., Levine, S., Jordan, M., Abbeel, P. High-Dimensional Continuous Control Using Generalized Advantage Estimation. arXiv:1506.02438, 2015.
26. Schulman, J. Approximating KL Divergence. 2020.
27. Ouyang, L., Wu, J., Jiang, X., Almeida, D., Wainwright, C., Mishkin, P., Zhang, C., Agarwal, S., Slama, K., Ray, A., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS 2022.
28. Rafailov, R., Sharma, A., Mitchell, E., Ermon, S., Manning, C. D., Finn, C. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. arXiv:2305.18290, 2023.
29. Yuan, Z., Yuan, H., Li, C., Dong, G., Tan, C., Zhou, C. Scaling Relationship on Learning Mathematical Reasoning with Large Language Models. arXiv:2308.01825, 2023.
30. Wang, P., Li, L., Shao, Z., Xu, R., Dai, D., Li, Y., Chen, D., Wu, Y., Sui, Z. Math-Shepherd: Verify and Reinforce LLMs Step-by-Step without Human Annotations. arXiv:2312.08935, 2023.
31. Lightman, H., Kosaraju, V., Burda, Y., Edwards, H., Baker, B., Lee, T., Leike, J., Schulman, J., Sutskever, I., Cobbe, K. Let's Verify Step by Step. arXiv:2305.20050, 2023.
32. Burns, C., Izmailov, P., Kirchner, J. H., Baker, B., Gao, L., Aschenbrenner, L., Chen, Y., Ecoffet, A., Joglekar, M., Leike, J., et al. Weak-to-Strong Generalization: Eliciting Strong Capabilities with Weak Supervision. arXiv:2312.09390, 2023.
33. DeepSeek-AI. DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning. arXiv:2501.12948, 2025.
34. Qwen Team. Qwen2.5 Technical Report. arXiv:2412.15115, 2024.
35. Trinh, T. H., Wu, Y., Le, Q. V., He, H., Luong, T. Solving Olympiad Geometry without Human Demonstrations. Nature, 625:476-482, 2024.
36. Jiang, A. Q., Sablayrolles, A., Mensch, A., Bamford, C., Chaplot, D. S., Casas, D. d. l., Bressand, F., Lengyel, G., Lample, G., Saulnier, L., et al. Mistral 7B. arXiv:2310.06825, 2023.
