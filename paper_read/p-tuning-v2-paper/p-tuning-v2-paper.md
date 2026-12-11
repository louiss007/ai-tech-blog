# P-Tuning v2 论文精读：把连续 prompt 写进每一层，为什么它能追平微调

> 逐节拆解《P-Tuning v2》，回答三个问题：单层 prompt tuning 为什么不够、deep prompt 补了什么、0.1%–3% 参数追平微调的口径是什么
>
> 适合读者：读过 P-Tuning 或 Prefix-Tuning，想弄清「prompt tuning 到底能不能替代微调」的人

P-Tuning v2 常被记成一句话：「0.1% 的参数，追平全量微调。」这句话本身没错，但它省略了两个定语：**全监督**、**NLU**。论文自己也没有把功劳包装成「新机制」；它在结论里直说，方法的技术新颖性有限（relatively limited technical novelty），真正的贡献是一个经验发现——**把连续 prompt 加到每一层之后，prompt tuning 可以在 335M 到 10B 的模型上、在分类和序列标注任务上，稳定地接近微调。**

这改变了讨论的坐标。P-Tuning v1 回答的是「离散 prompt 为什么不稳」，Prompt Tuning 回答的是「模型足够大时能不能不微调」，P-Tuning v2 回答的是「模型不够大、任务不够简单时，prompt tuning 还有没有救」。它的答案不是「换一种 prompt」，而是「把 prompt 从输入层搬到每一层」。

这篇精读按论文结构走：两处不通用、deep prompt、四个实现细节、跨规模、跨任务、消融、边界。重点不是记住「追平」两个字，而是弄清它在什么条件下追平、哪些任务仍追不平、以及代价是什么。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks |
| 作者 | Xiao Liu, Kaixuan Ji, Yicheng Fu, Weng Lam Tam, Zhengxiao Du, Zhilin Yang, Jie Tang |
| 机构 | 清华大学 KEG、北京智源人工智能研究院（BAAI）、上海期智研究院 |
| 发表 | arXiv:2110.07602（2021 年 10 月）；ACL 2022 |
| 模型 | BERT-large 335M、RoBERTa-large 355M、DeBERTa-xlarge 750M、GLM-xlarge 2B、GLM-xxlarge 10B |
| 任务 | SuperGLUE 8 项；NER（CoNLL03 / OntoNotes 5.0 / CoNLL04）；抽取式 QA（SQuAD 1.1 / 2.0）；SRL（CoNLL12 / CoNLL05 WSJ / CoNLL05 Brown） |
| 设置 | 全监督；除微调外全部冻结骨干；报告 dev 集 |

论文的一句话结论是：

**把可训练的连续 prompt 作为前缀 token 加到每一层，而不是只加在输入层；在冻结语言模型的前提下，P-Tuning v2 在 335M–10B 的模型和从分类到序列标注的 NLU 任务上，都能接近全量微调，任务特定参数只占 0.1%–3%。**

三个关键数字：

- **0.1%–3%**：任务特定参数占比。下界出现在短 prompt 的简单分类任务，上界出现在长 prompt 的序列标注任务；
- **335M–10B**：论文覆盖的模型规模。v2 在每个规模上都与微调接近，而单层 prompt tuning 要到 10B 才追上来；
- **1.0/8.5 → 77.8/86.0**：SQuAD 1.1 上 BERT-large 的 EM/F1。单层 prompt tuning 几乎失效，v2 把 F1 拉回 86.0；SQuAD 2.0 上则是 50.2/50.2 → 69.7/73.5。

这三个数字都有口径。0.1% 不是所有任务的固定成本；10B 上的「追平」不等于 335M 上也追平；SQuAD 2.0 的 50.2/50.2 是模型塌缩到常数预测的结果，不是「接近随机」。后面会逐条拆开。

把四条路线放在一起，位置会更清楚：

| 方法 | 任务 | 重参数化 | Deep PT | 多任务 | 不用 verbalizer |
|---|---|---|---|---|---|
| P-Tuning（v1） | 知识探测 / NLU | LSTM | - | - | - |
| Prompt Tuning（Lester） | NLU | - | - | ✓ | - |
| Prefix-Tuning | NLG | MLP | ✓ | - | - |
| Soft Prompts（Qin & Eisner） | 知识探测 | - | ✓ | - | - |
| P-Tuning v2（本文） | NLU / 序列标注 | 视任务 | ✓ | ✓ | ✓ |

这张表直接来自论文 Table 1。它说明 v2 不是 P-Tuning v1 的简单放大，也不是 Prefix-Tuning 的 NLU 版复刻：v2 同时具备 deep prompt、多任务和「不用 verbalizer」三个特征，而这三个特征分别对应后文的三个实现细节。

## 01 | 问题：prompt tuning 的两处不通用

P-Tuning v2 的起点不是「如何更省参数」，而是「prompt tuning 不通用」。论文把不通用拆成两处。

**第一处是跨规模不通用。** Lester et al. 的结论是：模型超过 10B 时，prompt tuning 可以和微调相比；但在 100M–1B 的中等模型上，差距很大。BERT-large 这一行很直观：

| 任务 | 微调 | 单层 PT | P-Tuning v2 |
|---|---|---|---|
| BoolQ | 77.7 | 67.2 | 75.8 |
| CB | 94.6 | 80.4 | 94.6 |
| COPA | 69.0 | 55.0 | 73.0 |
| ReCoRD（F1） | 70.6 | 44.2 | 72.8 |

同一张表里，GLM-10B 的单层 PT 已经追上来：BoolQ 88.7 / 88.8 / 88.8，CB 98.7 / 98.2 / 96.4，COPA 98.0 / 98.0 / 98.0（微调 / 单层 PT / v2）。所以「prompt tuning 在大模型上可行」是真的；问题是它把可用范围限制在了大模型。

**第二处是跨任务不通用。** 论文把 NLU 分成两类：简单分类（GLUE / SuperGLUE 多数任务）和困难序列标注（NER、抽取式 QA、SRL）。序列标注要为每个 token 预测标签，和 verbalizer 不兼容。单层 PT 在 SQuAD 1.1 上几乎失效：BERT-large 的 EM/F1 只有 1.0/8.5；SQuAD 2.0 上是 50.2/50.2，等于塌缩到一个常数预测。NER 也没好多少：CoNLL03 上 BERT-large 单层 PT 81.9，微调 92.8；CoNLL04 上 73.6 对 85.6。

论文把原因归到输入层 prompt 的两个限制：

- **参数容量受序列长度约束。** prompt 只能占输入序列的一段，不能无限加长；
- **输入 embedding 对最终预测的影响是间接的。** 它要先经过所有层，才能作用到输出。

这两点都不是「训练不够久」能解决的。Deep prompt 的直觉很直接：既然问题出在「只改入口」，那就把可训练的 prefix 加到每一层的入口。

![单层 prompt tuning 的两处不通用](images/fig01-universality-gap.png)

*图 1：左为四个模型上 v2 相对微调的 8 项平均差；右为 BERT-large 的序列标注任务。单层 PT 在 QA 上塌缩，v2 把它拉回可用区间。*

## 02 | 方法：把 prompt 加到每一层

设语言模型为 M，词表为 V，embedding 层为 e，输入为 x。单层 prompt tuning 的输入序列是：

```text
[e(x), h_0, ..., h_i, e("[MASK]")]
```

其中 `h` 是可训练的连续 embedding。它们只出现在输入层，之后和普通 token 一起穿过所有 Transformer 层。

P-Tuning v2 把一组 prefix 加到每一层的输入前面：

```text
第 1 层输入： [h_0^1, ..., h_i^1, e(x)]
第 2 层输入： [h_0^2, ..., h_i^2, output_1]
...
第 L 层输入： [h_0^L, ..., h_i^L, output_(L-1)]
```

这些 `h^l` 是该层专属的可训练参数，作为前缀 token 参与该层的注意力计算，但不对应任何真实单词。语言模型本身的参数冻结，只更新每层的 prefix 和任务头。

论文没有展开注意力内部的拼接细节，只说每层的 prompt 作为 prefix token 加入；实现上对应 deep prompt tuning 的常见做法：把 prefix 放到该层输入的前面，让它们参与该层的注意力，但不改变语言模型参数。对读者来说，重要的是这个位置变化，而不是某个具体的拼接算子。

这样做有两个直接后果：

1. **任务容量变大。** 论文把这一变化写成「从 0.01% 到 0.1%–3%」：单层、短 prompt 的任务参数在万分之一量级；每层都加 prefix 之后，任务参数进入千分之一到百分之几的区间。
2. **对输出的影响更直接。** 越靠近输出的层，prefix 对最终表示的作用越直接；输入层的 prompt 则要先穿过整个网络。

![P-Tuning v2 的 deep prompt 结构](images/fig02-deep-prompt-architecture.png)

*图 2：上为单层 prompt tuning，连续 prompt 只在输入层；下为 P-Tuning v2，每一层都插入可训练的 prefix，语言模型冻结，顶部接分类头。*

这里必须说清楚论文自己的定位：**P-Tuning v2 在概念上并不新。** 论文明确说，它可以被视为 Deep Prompt Tuning（Li & Liang 2021；Qin & Eisner 2021）的一次「优化和适配」，后者原本主要服务生成和知识探测。v2 的贡献不是发明了「每层加 prefix」这个动作，而是证明了**这个动作在 NLU 上、在中等模型上、在序列标注上也能成立**，并给出了让它成立的一组实现细节。

这也解释了论文的标题为什么用 universally：它卖的不是某个单点技巧，而是「通用性」这个结论。

## 03 | 四个实现细节：deep prompt 不是一加就灵

论文第 3.3 节列了四个优化和实现细节。它们看起来零散，但合起来回答了一个问题：为什么同样是把 prompt 加到每一层，v2 能追平微调，而别人没有？

**第一，重参数化（reparameterization）要视任务而定。** 此前的 Prefix-Tuning 和 P-Tuning 常用一个 MLP encoder 把可训练 embedding 变换成输入。v2 发现，这个做法在 NLU 上不是普适的：在 RTE 和 CoNLL04 上，MLP 带来稳定提升；在 BoolQ 上，MLP 和直接优化 embedding 差不多；在 CoNLL12 上，embedding 反而一致更好。附录 B 还观察到，MLP 达到最优 prompt 长度的时间更早。结论是：**不要把 MLP 当成默认配置，它是一个需要搜索的超参。**

**第二，prompt 长度是核心超参。** 不同 NLU 任务的最优长度差别很大：简单分类任务通常偏好短 prompt（少于 20 个 token）；困难序列标注任务偏好长 prompt（约 100 个，甚至更长）。长度还和重参数化互相影响。结论是：**长度不是「越长越好」，而是任务相关的一阶变量。**

**第三，多任务学习是可选项。** 做法是先把同一类任务的训练集合并，共享连续 prompt，但每个数据集保留独立的线性分类器；预训练之后再逐任务微调。论文说它「可选」，但能通过更好的初始化进一步提升效果。Table 3 里，多任务版本（MPT-2）在多数 NER / SRL 任务上都有提升，但在 QA 上并不稳定。

**第四，分类头可以替代 verbalizer。** 此前的 prompt tuning 依赖「verbalizer + LM head」：把标签映射成词，让语言模型预测这个词。v2 认为，在全量数据设置下，训练一个几千参数的线性分类头是负担得起的；而且 verbalizer 和序列标注不兼容。于是 v2 采用 BERT 式的随机初始化分类头。Table 4 的对比说明，两者没有显著差异：

| 任务 | CLS + 线性头 | verbalizer + LM head |
|---|---|---|
| SST-2 | 96.3 | 95.8 |
| RTE | 88.4 | 86.6 |
| BoolQ | 84.8 | 84.6 |
| CB | 96.4 | 94.6 |

这张表是在 RoBERTa-large 上做的。四项里 CLS 都略高，但差距只有 0.2–1.8 分，论文的判断是「没有显著差异」。重要的是方向：**verbalizer 不是 prompt tuning 的必要条件**，去掉它之后，方法反而更容易扩展到 token 级任务。

把这四点合起来看，v2 的方法可以概括成一句话：**deep prompt 提供容量，四个细节把它调到可用。** 少了任何一边，都可能得到「参数变多了，但还是追不平」的结果。

## 04 | 实验设置：全监督、冻结骨干、统一口径

v2 的实验设置有三个容易被忽略的前提。

**第一，全部是全监督实验，不是 few-shot。** 论文明确说，实验在 fully-supervised setting 下进行，没有覆盖 few-shot。这一点很关键：后文所有「追平微调」的结论，都只在全量数据下成立。

**第二，所有非微调方法都冻结语言模型骨干。** 这符合 Lester et al. 的设置，但和 P-Tuning v1 不同：v1 在 SuperGLUE 上会联合微调语言模型。v2 是真正的参数高效方法（PEFT），任务特定参数只包括 prefix 和分类头。

**第三，baseline 里的「PT」是统一设置下的结果。** 论文把 Lester et al. 和 P-Tuning 放在同一个冻结骨干、同一套评测流程下报告，记为 PT。这样对比更公平，但也意味着：**这里的差距是「v2 相对冻结的单层 PT」，不是「v2 相对 v1 原论文的联合微调结果」。** 引用时不要把两个口径混在一起。

具体设置如下：

| 维度 | 内容 |
|---|---|
| 模型 | BERT-large 335M、RoBERTa-large 355M、DeBERTa-xlarge 750M、GLM-xlarge 2B、GLM-xxlarge 10B |
| 分类任务 | SuperGLUE 8 项：BoolQ、CB、COPA、MultiRC、ReCoRD、RTE、WiC、WSC |
| 序列标注 | NER：CoNLL03、OntoNotes 5.0、CoNLL04；QA：SQuAD 1.1、SQuAD 2.0；SRL：CoNLL12、CoNLL05 WSJ、CoNLL05 Brown |
| 指标 | 分类多为 Acc；MultiRC 用 F1a，ReCoRD 用 F1；NER / SRL 用 micro-F1；QA 用 EM / F1 |
| 评测集 | SuperGLUE / SQuAD 报告 dev；NER / SRL 按各自标准 split 评测 |

GLM-xlarge / xxlarge 的作用是补上 2B 和 10B 两个规模点，让「跨规模」不只有 300M 级别的 BERT / RoBERTa。论文脚注给出了代码和数据地址（THUDM/P-tuning-v2），复现时可以从那里开始。

这套设置的设计意图是：用 SuperGLUE 验证「简单分类」上的跨规模通用性，用 NER / QA / SRL 验证「困难序列标注」上的跨任务通用性。两条线合起来，才支撑标题里的 universally。

## 05 | 跨规模：SuperGLUE 上追平微调

先看 BERT-large 的 8 个 SuperGLUE 任务：

| 任务 | 微调 | 单层 PT | P-Tuning v2 | v2 − 微调 |
|---|---|---|---|---|
| BoolQ | 77.7 | 67.2 | 75.8 | -1.9 |
| CB | 94.6 | 80.4 | 94.6 | 0.0 |
| COPA | 69.0 | 55.0 | 73.0 | +4.0 |
| MultiRC（F1a） | 70.5 | 59.6 | 70.6 | +0.1 |
| ReCoRD（F1） | 70.6 | 44.2 | 72.8 | +2.2 |
| RTE | 70.4 | 53.5 | 78.3 | +7.9 |
| WiC | 74.9 | 63.0 | 75.1 | +0.2 |
| WSC | 68.3 | 64.4 | 68.3 | 0.0 |
| 8 项平均差 | — | — | — | **+1.56** |

再看 RoBERTa-large：

| 任务 | 微调 | 单层 PT | P-Tuning v2 | v2 − 微调 |
|---|---|---|---|---|
| BoolQ | 86.9 | 62.3 | 84.8 | -2.1 |
| CB | 98.2 | 71.4 | 100 | +1.8 |
| COPA | 94.0 | 63.0 | 93.0 | -1.0 |
| MultiRC（F1a） | 85.7 | 59.9 | 82.5 | -3.2 |
| ReCoRD（F1） | 89.0 | 46.3 | 89.3 | +0.3 |
| RTE | 86.6 | 58.8 | 89.5 | +2.9 |
| WiC | 75.6 | 56.9 | 73.4 | -2.2 |
| WSC | 63.5 | 64.4 | 63.5 | 0.0 |
| 8 项平均差 | — | — | — | **-0.44** |

两张表放在一起，结论有三层。

**第一层，v2 的平均差距很小。** BERT-large 是 +1.56，RoBERTa-large 是 -0.44；换句话说，v2 在 8 个任务上的平均表现和微调只差一两个点。这个量级支撑得起「comparable」，但支撑不起「全面超过」。

**第二层，单层 PT 的差距随规模变化很大。** BERT-large 上，单层 PT 的 8 项平均差是 -13.59；RoBERTa-large 上是 -24.56；到了 GLM-xlarge 2B，缩小到 -7.60；GLM-xxlarge 10B 只剩 -2.14。这正是 Lester et al. 的规模故事：模型越大，单层 prompt tuning 越接近微调。v2 的作用是把这个「接近」提前到了 335M。

**第三层，v2 不是每个任务都赢。** BERT-large 上 RTE 高 7.9、COPA 高 4.0，但也有 BoolQ 低 1.9；RoBERTa-large 上 MultiRC 低 3.2、WiC 低 2.2、BoolQ 低 2.1。GLM-10B 上同样有回退：CB 96.4 对 98.7（-2.3）、ReCoRD 92.5 对 94.4（-1.9）、WiC 74.0 对 75.7（-1.7）、WSC 93.3 对 95.2（-1.9）。所以「matches fine-tuning」是一个平均意义上的判断，不是逐任务的保证。

论文 Figure 1 用 RTE、BoolQ、CB 三项平均来展示跨规模趋势。按 Table 2 重算，得到：

| 模型 | 三项平均（微调） | 三项平均（单层 PT） | 三项平均（v2） | 8 项平均差（v2 − 微调） |
|---|---|---|---|---|
| BERT-large 335M | 80.9 | 67.0 | 82.9 | +1.56 |
| RoBERTa-large 355M | 90.6 | 64.2 | 91.4 | -0.44 |
| GLM-xlarge 2B | 91.7 | 80.6 | 91.2 | -0.99 |
| GLM-xxlarge 10B | 93.5 | 92.3 | 92.8 | -0.96 |

这张表把论文的核心叙事压缩成了四行：**单层 PT 的曲线随规模上升，v2 的曲线基本是平的。** 在 335M 上，v2 已经站在微调旁边；到 10B，它仍然在旁边。 universality 指的就是这条平线。

![SuperGLUE 上的跨规模对比](images/fig03-superglue-bert.png)

*图 3：BERT-large 的 8 个 SuperGLUE 任务。v2 与微调互有胜负，平均差 +1.56；单层 PT 在多数任务上明显落后。*

![四个模型上的平均差距](images/fig04-scale-average-gap.png)

*图 4：单层 PT 的平均差距随规模缩小，v2 在四个规模上都保持在 ±1.6 分以内。*

## 06 | 跨任务：序列标注才是硬骨头

SuperGLUE 的多数任务还是分类；真正检验「通用」的是 NER、抽取式 QA 和 SRL。论文 Table 3 给出了完整结果，这里按任务类型拆开看。

**QA 是单层 PT 塌得最厉害的地方。** SQuAD 1.1 上，BERT-large 的单层 PT 只有 EM/F1 = 1.0/8.5，几乎等于没有学会抽取；v2 回到 77.8/86.0，但仍低于微调的 84.2/91.1。SQuAD 2.0 上，单层 PT 是 50.2/50.2，这是一个典型的塌缩结果（模型退化成接近常数的预测）；50.2 与 SQuAD 2.0 dev 集中不可回答样本的比例大致相当，可以理解为模型把所有问题都预测成「不可回答」。v2 回到 69.7/73.5，微调是 78.7/81.9。换到 RoBERTa 和 DeBERTa，v2 的恢复更彻底：

| 模型 | SQuAD 1.1 微调（EM/F1） | SQuAD 1.1 单层 PT | SQuAD 1.1 v2 |
|---|---|---|---|
| BERT-large 335M | 84.2 / 91.1 | 1.0 / 8.5 | 77.8 / 86.0 |
| RoBERTa-large 355M | 88.9 / 94.6 | 1.2 / 12.0 | 88.5 / 94.4 |
| DeBERTa-xlarge 750M | 90.1 / 95.5 | 2.4 / 19.0 | 90.4 / 95.7 |

| 模型 | SQuAD 2.0 微调（EM/F1） | SQuAD 2.0 单层 PT | SQuAD 2.0 v2 |
|---|---|---|---|
| BERT-large 335M | 78.7 / 81.9 | 50.2 / 50.2 | 69.7 / 73.5 |
| RoBERTa-large 355M | 86.5 / 89.4 | 50.2 / 50.2 | 82.1 / 85.5 |
| DeBERTa-xlarge 750M | 88.3 / 91.1 | 50.2 / 50.2 | 88.4 / 91.1 |

这两张表值得多看一会儿。SQuAD 2.0 的单层 PT 在三个模型上都是 50.2/50.2，说明它不是「效果差」，而是「优化失败」：模型没有学会区分可回答和不可回答，退化成同一个输出。v2 在 BERT-large 上仍差 9 分 EM，但在 DeBERTa 上已经和微调打平（88.4/91.1 对 88.3/91.1）。这说明 deep prompt 解决的是「能不能学」的问题，不是「一定学得一样好」。

**NER 上 v2 更接近微调。** CoNLL03 上，BERT-large 是 90.2 对 92.8，RoBERTa-large 是 92.8 对 92.6（v2 略高），DeBERTa 是 93.1 对 93.1（持平）。OntoNotes 5.0 上，RoBERTa 和 DeBERTa 都持平在 89.8 / 90.4，BERT-large 是 86.4 对 89.2。CoNLL04 上，BERT-large 是 84.5 对 85.6，RoBERTa 是 88.4 对 88.8，DeBERTa 是 86.5 对 89.1。

| 模型 | CoNLL03（微调 / v2） | OntoNotes 5.0（微调 / v2） | CoNLL04（微调 / v2） |
|---|---|---|---|
| BERT-large 335M | 92.8 / 90.2 | 89.2 / 86.4 | 85.6 / 84.5 |
| RoBERTa-large 355M | 92.6 / 92.8 | 89.8 / 89.8 | 88.8 / 88.4 |
| DeBERTa-xlarge 750M | 93.1 / 93.1 | 90.4 / 90.4 | 89.1 / 86.5 |

单层 PT 在 NER 上也没有 QA 那么惨，但差距仍然明显：CoNLL03 上 BERT-large 81.9、RoBERTa 86.1、DeBERTa 90.2；CoNLL04 上 73.6、76.2、82.4。v2 把大部分差距收了回来，但在 BERT-large 上仍有 1–2.8 分的缺口。

**SRL 上 v2 稳定地差 0.6–2.2 分。** CoNLL12 上，BERT-large 83.2 对 84.9，RoBERTa 84.6 对 86.5，DeBERTa 85.7 对 86.5；CoNLL05 WSJ 上，86.3 / 89.2 / 90.6 对 88.5 / 90.2 / 91.2；CoNLL05 Brown 上，80.7 / 84.3 / 86.3 对 82.7 / 85.6 / 86.9。没有一项追平，但差距都在 2 分左右。

| 模型 | CoNLL12（微调 / v2） | CoNLL05 WSJ（微调 / v2） | CoNLL05 Brown（微调 / v2） |
|---|---|---|---|
| BERT-large 335M | 84.9 / 83.2 | 88.5 / 86.3 | 82.7 / 80.7 |
| RoBERTa-large 355M | 86.5 / 84.6 | 90.2 / 89.2 | 85.6 / 84.3 |
| DeBERTa-xlarge 750M | 86.5 / 85.7 | 91.2 / 90.6 | 86.9 / 86.3 |

**多任务学习在 NER / SRL 上普遍有增益，在 QA 上不一致。** 以 BERT-large 为例：CoNLL04 从 84.5 提到 86.6（+2.1），CoNLL12 从 83.2 提到 85.1（+1.9），CoNLL05 Brown 从 80.7 提到 83.1（+2.4），CoNLL03 从 90.2 提到 91.0（+0.8）。QA 上，BERT-large 的 SQuAD 1.1 F1 从 86.0 提到 89.6（+3.6），但 RoBERTa 和 DeBERTa 反而略有下降（94.4→94.1，95.7→95.4）。所以论文说「多数任务提升，QA 除外」，更准确的理解是：**多任务的收益取决于任务之间的相关性和模型规模，不是一个无条件增益。**

| 任务 / 模型 | v2 | v2 + 多任务 | 变化 |
|---|---|---|---|
| CoNLL04 · BERT-large | 84.5 | 86.6 | +2.1 |
| CoNLL12 · BERT-large | 83.2 | 85.1 | +1.9 |
| CoNLL05 Brown · BERT-large | 80.7 | 83.1 | +2.4 |
| SQuAD 1.1 F1 · BERT-large | 86.0 | 89.6 | +3.6 |
| SQuAD 1.1 F1 · RoBERTa-large | 94.4 | 94.1 | -0.3 |
| SQuAD 1.1 F1 · DeBERTa-xlarge | 95.7 | 95.4 | -0.3 |

附录 A 还交代了序列标注的具体建模方式：NER 按 IOB2 标注，每个 token 用一个线性分类器预测标签；抽取式 QA 被改写成 start / end 的二分类序列标注，取最自信的 start–end 对作为答案；SRL 在句末加入目标动词 token，帮助模型判断当前预测哪个动词的角色。多任务预训练时，同类任务的训练集合并、共享连续 prompt、各自保留分类头；QA 的多任务预训练把 SQuAD 1.1 和 2.0 合并，并假设所有问题都可能不可回答。这些细节不影响主结论，但解释了为什么 QA 的多任务结果对初始化特别敏感。

![序列标注任务上的塌缩与恢复](images/fig05-sequence-labeling.png)

*图 5：左为 SQuAD 1.1，右为 CoNLL03。单层 PT 在 SQuAD 上塌缩到个位数或常数预测，v2 把 F1 拉回可用区间；NER 上 v2 已接近微调。*

## 07 | 消融：深度、长度、重参数化、分类头

论文的消融回答了一个关键问题：v2 的效果到底来自「参数更多」，还是来自「放得更深」？

**Prompt depth：越靠近输出，越有效。** 论文固定要加 prompt 的层数 k，然后分别按升序（从第 1 层开始）和降序（从最后一层开始）选择层，其余层不加。结论很清楚：**相同参数量下，降序总是好于升序。** 在 RTE 上，只给第 17–24 层加 prompt，就能得到非常接近「所有层都加」的效果。这条消融是整篇论文最强的机制证据：它说明增益不是单纯来自参数容量，而是来自 prompt 在深层对表示的直接影响。

| 选择方式 | 含义 | 论文观察 |
|---|---|---|
| 升序（1–k 层） | 从浅层开始加 | 较差 |
| 降序（L−k+1–L 层） | 从深层开始加 | 相同参数量下更好 |
| 仅 17–24 层（RTE） | 只加后半段 | 接近「所有层」 |

**Prompt length：任务相关。** 简单分类任务通常少于 20 个 token 就够；困难序列标注任务通常需要约 100 个，甚至更长。长度和重参数化还有交互：MLP 往往在更短的长度上达到最优，embedding 则需要更长的搜索。这条消融提醒我们，v2 的「0.1%」不是固定值：**prompt 越长，任务参数越多，0.1% 和 3% 的差别主要在这里。**

| 任务类型 | 典型最优长度 | 例子 |
|---|---|---|
| 简单分类 | 少于 20 | RTE、BoolQ、CB |
| 困难序列标注 | 约 100，或更长 | NER、QA、SRL |

**Reparameterization：没有唯一解。** 附录 B 的结论可以压成一张小表：

| 数据集 | MLP vs embedding | 论文观察 |
|---|---|---|
| RTE | MLP 更好 | 几乎所有长度都更好 |
| CoNLL04 | MLP 更好 | 几乎所有长度都更好 |
| BoolQ | 接近 | 两者竞争 |
| CoNLL12 | embedding 更好 | embedding 一致胜出 |

这和 P-Tuning v1 的结论一脉相承：prompt encoder 不是越复杂越好，任务和数据集会改变最优选择。实际使用时，MLP 和直接优化 embedding 都应该进搜索空间。

**Classification head：verbalizer 可以去掉。** Table 4 已经展示过，CLS + 线性头和 verbalizer + LM head 的差距只有 0.2–1.8 分，方向还是 CLS 略好。这个消融的意义不只是「省一个 verbalizer」，更是让 v2 能自然地处理 token 级任务：序列标注没有「把标签映射成一个词」的天然方式，而线性头对每个 token 都适用。

![Prompt 深度与长度的消融](images/fig06-prompt-depth.png)

*图 6：相同参数量下，把 prompt 加到更深的层比加到浅层更有效；RTE 上只加 17–24 层就接近全层。*

![Prompt 长度与重参数化的任务依赖](images/fig07-length-reparam.png)

*图 7：左为长度示意：简单任务短、序列标注长；右为重参数化没有唯一解，RTE / CoNLL04 偏 MLP，CoNLL12 偏 embedding。*

![分类头的两种选择](images/fig08-classification-head.png)

*图 8：RoBERTa-large 上 CLS + 线性头与 verbalizer + LM head 的对比；四项都是 CLS 略高，差距 0.2–1.8 分。*

## 08 | 边界与口径：十二条容易读错的结论

1. **全部是全监督实验。** 论文没有做 few-shot；「追平微调」不等于「few-shot 也追平」。
2. **所有非微调方法都冻结骨干。** v2 是 PEFT；这和 P-Tuning v1 在 SuperGLUE 上联合微调语言模型的口径不同。
3. **「comparable」不是「全面超过」。** SuperGLUE 上多项仍低于微调，分项有涨有跌；平均差在 ±1.6 分内，不是每个任务都在 0 附近。
4. **0.1%–3% 是一个范围。** 简单任务靠近 0.1%，长 prompt 的序列标注接近 3%；不要把它当成所有任务的固定成本。
5. **论文自认方法「技术新颖性有限」。** 它是 Deep Prompt Tuning 在 NLU 上的优化和适配；贡献是经验发现加实现细节，不是新机制。
6. **深度消融的结论有任务范围。** 「越深越好」来自 BERT-large 上 RTE / BoolQ 的实验；它不是「任意层组合都等价」的定理。
7. **Prompt 长度依赖任务。** 简单分类少于 20，序列标注约 100 或更长；长度和重参数化互相影响，应该一起搜。
8. **重参数化不是默认必选。** RTE / CoNLL04 上 MLP 有益，CoNLL12 上 embedding 更好；不存在「统一最好的 encoder」。
9. **分类头不是小事。** verbalizer 不是必需；全量数据下线性头足够，而且它是 v2 能处理序列标注的前提之一。
10. **多任务是可选增强。** 它在 NER / SRL 上普遍有增益，在 QA 上不一致；不要把它算进方法本体。
11. **评测集口径要分开看。** SuperGLUE 与 SQuAD 报 dev；NER / SRL 按各自标准 split 评测（通常是 test）。跨论文比较时要确认 test / dev 口径。
12. **baseline 的 PT 是冻结骨干下的统一设置结果。** 它不是 v1 原论文的联合微调结果；因此差距不能直接解读为「v2 比 v1 原版强这么多」。

还有两个小口径值得记：

- **SQuAD 2.0 的 50.2/50.2 是塌缩，不是「随机水平」。** 它表示模型退化成接近常数的预测，说明单层 prompt tuning 在这个任务上优化失败；
- **多任务的 QA 设置合并了 SQuAD 1.1 和 2.0，并在预训练时假设所有问题都可能不可回答。** 这让 QA 的多任务结果对初始化更敏感，也解释了为什么 BERT-large 提升、RoBERTa / DeBERTa 反而略降。

### 论文没有回答的问题

- **few-shot 是否成立？** 论文只做全监督，没有 few-shot 实验；P-Tuning v1 的 few-shot 结论不能直接搬过来。
- **生成任务是否成立？** v2 的实验全部是 NLU；生成任务由 Prefix-Tuning 覆盖，但 v2 没有在生成上验证。
- **推理成本如何？** 论文强调训练显存和每任务存储，但没有系统报告 prefix 带来的序列变长与推理延迟。
- **和 LoRA / Adapter 比呢？** 论文的 baseline 是微调和单层 PT，没有和权重空间的 PEFT 方法对比；这不影响它的结论，但影响我们把它放进今天的选型表。

## 09 | 结论：P-Tuning v2 真正证明了什么

如果只记三句话：

1. **方法上，v2 把连续 prompt 从输入层搬到每一层。** 每层都有可训练的 prefix，语言模型冻结，顶部接分类头；deep prompt 提供容量，四个实现细节把它调到可用。
2. **证据上，v2 在全监督 NLU 上、335M–10B 的范围内，把与微调的平均差距压到 ±1.6 分内。** 在序列标注上，它把单层 PT 的塌缩（SQuAD 1.1 的 1.0/8.5、SQuAD 2.0 的 50.2/50.2）救了回来。
3. **它真正改变的是 prompt tuning 的适用边界。** 从「大模型 + 简单分类」扩展到「中等模型 + 分类与序列标注」。代价是任务参数从 0.01% 量级升到 0.1%–3%，并且需要更多实现细节。

把这条路线串起来看：

```text
P-Tuning v1：输入层，离散 + 连续，可联合微调 LM
        ↓ 把连续 prompt 从输入层搬到每一层
Prefix-Tuning / Deep Prompt Tuning：每一层，生成 / 知识探测
        ↓ 适配到 NLU + 冻结骨干 + 分类头
P-Tuning v2：每一层，NLU / 序列标注，0.1%–3%
        ↓ 从 prompt 空间转到权重空间
LoRA：低秩更新
```

旁边还有两条分支：Prompt Tuning 用纯连续 prompt 加冻结模型，靠大模型规模取胜；Adapter 在每层插入小模块，走的是另一条参数高效路线。它们和 v2 回答的是同一个问题的不同侧面——**参数高效微调应该把新增容量放在哪。**

今天回看，P-Tuning v2 的价值有两层。第一层是工程：它给出了一套可复现的配方，让 prompt tuning 在中等模型和序列标注上真正可用。第二层是判断：它把「prompt tuning 只适合大模型」这个经验规律，改写成「把 prompt 放得足够深，适用边界可以往下推」。这个判断后来被大量 PEFT 工作继承，也解释了为什么今天的参数高效微调很少再只改输入层。

读这篇论文时，最该记住的不是 0.1%，而是标题里的那个词——**universally**。0.1% 是成本，universally 才是结论：同一个方法，在 335M 和 10B 上、在分类和序列标注上，都能站到微调旁边。至于它在哪些任务上仍差一两个点、在 few-shot 下是否成立，论文没有回答，也不应该由这篇论文来回答。

## 参考文献

1. Liu, X., Ji, K., Fu, Y., Tam, W. L., Du, Z., Yang, Z., & Tang, J. P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks. arXiv:2110.07602, 2021. ACL 2022.
2. Liu, X., Zheng, Y., Du, Z., Ding, M., Qian, Y., Yang, Z., & Tang, J. GPT Understands, Too. arXiv:2103.10385, 2021.
3. Li, X. L., & Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
4. Lester, B., Al-Rfou, R., & Constant, N. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
5. Qin, G., & Eisner, J. Learning How to Ask: Querying Language Models with Mixtures of Soft Prompts. NAACL 2021. arXiv:2104.06599.
6. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
7. Devlin, J., Chang, M.-W., Lee, K., & Toutanova, K. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
8. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. arXiv:1907.11692, 2019.
9. He, P., Liu, X., Gao, J., & Chen, W. DeBERTa: Decoding-enhanced BERT with Disentangled Attention. ICLR 2021. arXiv:2006.03654.
10. Du, Z., Qian, Y., Liu, X., Ding, M., Qiu, J., Yang, Z., & Tang, J. All NLP Tasks Are Generation Tasks: A General Pretraining Framework. arXiv:2103.10360, 2021.
11. Wang, A., Pruksachatkun, Y., Nangia, N., Singh, A., Michael, J., Hill, F., Levy, O., & Bowman, S. R. SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS 2019. arXiv:1905.00537.
12. Wang, A., Singh, A., Michael, J., Hill, F., Levy, O., & Bowman, S. R. GLUE: A Multi-Task Benchmark and Analysis Platform for Natural Language Understanding. ICLR 2019. arXiv:1804.07461.
13. Rajpurkar, P., Zhang, J., Lopyrev, K., & Liang, P. SQuAD: 100,000+ Questions for Machine Comprehension of Text. EMNLP 2016. arXiv:1606.05250.
14. Sang, E. F., & De Meulder, F. Introduction to the CoNLL-2003 Shared Task: Language-Independent Named Entity Recognition. CoNLL 2003. arXiv:cs/0306050.
15. Weischedel, R., et al. OntoNotes Release 5.0. Linguistic Data Consortium, 2013.
16. Carreras, X., & Màrquez, L. Introduction to the CoNLL-2004 Shared Task: Semantic Role Labeling. CoNLL 2004.
17. Carreras, X., & Màrquez, L. Introduction to the CoNLL-2005 Shared Task: Semantic Role Labeling. CoNLL 2005.
18. Pradhan, S., Moschitti, A., Xue, N., Uryupina, O., & Zhang, Y. CoNLL-2012 Shared Task: Modeling Multilingual Unrestricted Coreference in OntoNotes. EMNLP-CoNLL 2012.
19. Schick, T., & Schütze, H. Exploiting Cloze Questions for Few Shot Text Classification and Natural Language Inference. EACL 2021. arXiv:2001.07676.
20. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
