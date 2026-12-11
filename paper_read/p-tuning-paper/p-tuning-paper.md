# P-Tuning 论文精读：连续 prompt 的表达力、稳定性与边界

> 逐节拆解《GPT Understands, Too》，回答三个问题：离散 prompt 为什么不稳定、连续 prompt 补了什么、它在哪些设置下并不便宜
>
> 适合读者：用过 prompt 或 prefix-tuning，但分不清 P-Tuning、Prompt Tuning、Prefix-Tuning 的人

P-Tuning 经常被记成两个标签：一是《GPT Understands, Too》这篇论文，二是「continuous prompt 的开端之一」。这两个标签都对，但都不够。

它真正想解决的问题不是「怎么少训练参数」，而是「离散 prompt 太不稳」。同一个关系，换一种问法，LAMA 上的 Precision@1 能从 51.1 掉到 19.8；只加一个 In，也能从 31.4 跳到 51.1。P-Tuning 的做法是在离散 prompt 里插入一段可训练的连续 embedding，再用一个 LSTM 或 MLP 把这些 embedding 串起来。它不要求这些向量对应真实单词，因此可以在连续空间里学到离散词表达不了的东西。

这篇精读按论文结构走：问题、方法、LAMA、SuperGLUE、few-shot、稳定性、消融、边界。重点不是记住「+20 分」，而是弄清这 20 分是在什么设置下、和谁比、代价是什么。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | GPT Understands, Too |
| 作者 | Xiao Liu, Yanan Zheng, Zhengxiao Du, Ming Ding, Yujie Qian, Zhilin Yang, Jie Tang |
| 机构 | 清华大学、麻省理工学院 |
| 发表 | arXiv:2103.10385；首版 2021 年 3 月，v2 于 2023 年 10 月修订 |
| 模型 | BERT-base / large、RoBERTa-base / large、GPT-2 medium / xl、MegatronLM 11B、ALBERT-xxLarge |
| 任务 | LAMA 知识探测、SuperGLUE 全监督、FewGLUE few-shot |

论文的一句话结论是：

**在离散 prompt 中插入可训练的连续 prompt embedding，并用 LSTM 或 MLP 建模它们之间的依赖；在 LAMA 上冻结语言模型、在 SuperGLUE 上联合微调语言模型，P-Tuning 都能提升效果，并把不同离散 prompt 之间的性能差距显著压小。**

三个关键数字：

- LAMA-34k：P-Tuning 把最好成绩从离散搜索的 43.3 提到 50.6（BERT-large）；
- LAMA-29k：BERT-base 从手工 prompt 的 31.7 提到 52.3，提升 20.6；
- few-shot SuperGLUE：平均分从 PET 的 70.74 提到 71.81，同时 BoolQ 六个 pattern 的标准差从 5.68 降到 3.52。

这三个数字都有口径。50.6 是 BERT-large 的结果，不是所有模型；后面还会出现的 64.2 是 11B 的 MegatronLM，不是同尺寸对比；+1.07 的平均分主要由 CB 一个任务驱动；稳定性是在六组 prompt 上量的。后面会逐条拆开。

论文发表于 2021 年初，卡在三条路线的交汇处。离散 prompt 搜索（AutoPrompt、LPAQA、LM-BFF）在找更好的词，但没有改变离散空间本身；Prefix-Tuning 在生成任务上把连续前缀写进每一层；Prompt Tuning 后来把纯连续 prompt 推到大规模模型上。P-Tuning 选的位置是：**保留离散 prompt，叠加一段连续 prompt，只改输入层，不碰模型结构。**

| 路线 | 任务 | 连续 prompt 放在哪 | 语言模型 |
|---|---|---|---|
| Prefix-Tuning | 生成 | 每一层的前缀激活 | 冻结 |
| Prompt Tuning | NLU / 生成 | 输入层 | 冻结 |
| P-Tuning（本文） | NLU | 输入层，和离散 prompt 混排 | 冻结或微调 |
| P-Tuning v2 | NLU | 每一层的 deep prompt | 冻结 |

这张表很重要。P-Tuning 不是 Prefix-Tuning 的简化版，也不是 Prompt Tuning 的同义词；它们解决的是不同位置、不同任务、不同训练状态的问题。

## 01 | 问题：离散 prompt 的三个不稳定

Prompting 的做法，是把下游任务改写成「填空」：给模型一段自然语言模板，让它预测 `[MASK]` 位置的词。LAMA 的知识探测就是一个典型例子：给「[X] is located in [Y]」，把 `[X]` 换成国家或地区，看模型能不能填出对应的地点。

问题是，模板怎么写，影响很大。论文在 LAMA-TREx P17 上做了初步实验，用 BERT-base-cased，只改 prompt 的措辞：

| Prompt | P@1 无 P-Tuning | P@1 有 P-Tuning |
|---|---|---|
| [X] is located in [Y].（原始） | 31.3 | 57.8 |
| [X] is located in which country or state? [Y]. | 19.8 | 57.8 |
| [X] is located in which country? [Y]. | 31.4 | 58.1 |
| [X] is located in which country? In [Y]. | 51.1 | 58.1 |

最后两行只差一个 In，Precision@1 从 31.4 跳到 51.1（约 20 分）；第二行换了一种问法，又掉到 19.8。最高和最低之间差了 31.3 个点。这不是模型知识变了，而是 prompt 的措辞把同一份知识「问」出了不同的结果。

![离散 prompt 的不稳定性](images/fig01-discrete-instability.png)

*图 1：同一个关系、同一个模型，四种问法的 Precision@1 从 19.8 到 51.1；接上连续 prompt 后差距压到 0.3。*

这是第一个不稳定：**措辞敏感**。

第二个不稳定出现在语言模型被微调之后。论文指出，微调会缓解这个问题，但不会消除；在 few-shot 设置下，不同 prompt 之间的差距仍然很大。也就是说，即使模型有时间适应任务，模板的选择仍然是一个不可忽略的变量。

第三个不稳定来自搜索方法本身。AutoPrompt 用梯度引导搜索离散 token，LPAQA 从语料里挖掘模板，LM-BFF 用生成模型找 prompt。它们能找到比手工模板更好的词，但搜出来的仍然是离散 token；离散空间的组合爆炸没有变，搜索过程也不能完全利用反向传播的梯度。论文的原话是：这些方法「没有改变离散 prompt 不稳定的本质」。

P-Tuning 的假设很直接：如果 prompt 里有一部分是可训练的连续向量，模型就可以学到一个「缓冲」，去抵消离散部分措辞变化带来的影响。连续部分不要求对应真实单词，因此它的表达空间比离散词更大；同时离散 prompt 仍然保留，提供了可读的先验。这个「混合」设计是整篇论文的方法核心。

## 02 | 方法：连续 prompt 与 prompt encoder

先把问题写清楚。设语言模型为 M，隐藏维度为 h，词表为 V；下游数据是 (x, y)，x 是输入 token 序列，y 是标签。离散 prompt 的模板可以写成：

```text
T = {[D_0:i], x, [D_(i+1):j], y, [D_(j+1):k]}
```

其中 `[D]` 是离散 prompt token。以「国家—首都」为例，模板是「The capital of [INPUT] is [LABEL]」；把 (Britain, London) 填进去，就得到「The capital of Britain is [MASK]」，让模型预测 `[MASK]` 是 London。

离散 token 经过预训练 embedding 层，变成一组向量：

```text
{e(D_0), ..., e(D_i), e(x_0), ..., e(x_n), ..., e(D_k)}
```

在形式化定义里，P-Tuning 把模板里的离散 prompt token 换成连续 prompt token `[P]`：

```text
T = {[P_0:i], x, [P_(i+1):j], y, [P_(j+1):k]}
```

再用一个映射函数 f，把每个 `[P_i]` 映射成模型输入 h_i：

```text
f: [P_i] -> h_i
```

最终的输入序列是：

```text
{h_0, ..., h_i, e(x), h_(i+1), ..., h_j, e(y), h_(j+1), ..., h_k}
```

训练时只更新 `{P_i}`（在 LAMA 上）或联合更新 `{P_i}` 与语言模型参数（在 SuperGLUE 上），目标仍然是任务损失。

这里有一个容易被忽略的细节：论文并没有用连续 prompt 完全替代离散 prompt，而是**把两者拼在一起**。论文明确说，离散 prompt 与连续 prompt 拼接的效果更好，并且全文实验都采用这个做法。所以 P-Tuning 的模板不是「一串看不懂的向量」，而是「可读的离散模板 + 若干段连续向量」。

为什么需要 prompt encoder？如果每个 `[P_i]` 都是独立可训练的参数，它们之间没有依赖关系，优化时容易各学各的。论文用一个轻量网络 f 来建模这些连续 token 之间的关系，候选实现有三种：

- LSTM：把连续 prompt 当作序列，建模前后依赖；
- MLP：把每个位置独立映射，结构更简单；
- 恒等映射（论文里叫 EMB）：直接优化词嵌入，不加额外参数。

论文的消融显示，LSTM 和 MLP 通常都能工作，EMB 在部分任务上明显不稳。这个结论后面会展开。

![离散 prompt 与 P-Tuning 的模板对比](images/fig02-ptuning-architecture.png)

*图 2：P-Tuning 在离散模板中插入若干段连续 prompt token，再由 prompt encoder 映射成输入向量；语言模型可以冻结，也可以联合微调。*

把 P-Tuning 和相邻方法放在一起看，差别会更清楚：

- **和 Prefix-Tuning 比**：Prefix-Tuning 优化的是每一层、每个前缀位置的激活，主要用于生成任务；P-Tuning 只改输入层的 embedding，主要用于 NLU。前者动的是「每层的左上下文」，后者动的是「输入序列的一部分」。
- **和 Prompt Tuning 比**：Prompt Tuning 用纯连续 prompt，冻结语言模型，靠大模型规模取胜；P-Tuning 保留离散 prompt，并且允许微调语言模型。两者在「连续 prompt 放哪」上相近，在「训练谁」和「是否混合」上不同。
- **和 AutoPrompt 比**：AutoPrompt 在离散词表里搜索，P-Tuning 在连续空间里用梯度优化；前者受词表约束，后者不受。

还有一点必须说清楚：**P-Tuning 在这篇论文里不是「只训 0.1% 参数」的方法。** LAMA 上语言模型是冻结的，只训练 prompt；但 SuperGLUE 的全监督和 few-shot 设置里，语言模型参数和连续 prompt 是一起优化的。论文的卖点是「冻结和微调两种状态都有效」，不是「参数效率」。把它当成 PEFT 方法来引用，会读错这篇论文的贡献。

## 03 | 实验设置：两种模型状态、两种监督强度

论文选了两个 NLU 基准，覆盖不同的模型状态和监督强度：

| 设置 | 数据集 | 语言模型 | 训练对象 | 论文声称 |
|---|---|---|---|---|
| LAMA | 知识探测 | 冻结 | 只更新 prompt | 提升 + 稳定 |
| 全监督 SuperGLUE | 7 个 NLU 任务 | 微调 | LM + prompt 联合 | 提升，不稳定问题不明显 |
| few-shot SuperGLUE | FewGLUE | 微调 | LM + prompt 联合 | 提升 + 稳定 |

LAMA 的细节值得记一下。论文先用 LAMA-TREx 全量版，41 个 Wikidata 关系、34,039 条测试三元组，覆盖 BERT 全部词表，简称 LAMA-34k。为了和 GPT 系列对比，又取了一个 GPT 与 BERT 词表的交集子集，简称 LAMA-29k。所有答案都要求是单 token。

模板方面，双向模型用 `(3, sub, org_prompt, 3, obj, 3)`，单向模型用 `(3, sub, org_prompt, 3, obj)`；数字表示连续 prompt token 的数量。也就是说，在主语前、宾语前、宾语后各插 3 个连续 token。学习率 1e-5，Adam 优化器。

SuperGLUE 用了 8 个任务中的 7 个，排除了 ReCoRD，因为它不使用离散 prompt，P-Tuning 无法直接套用。7 个任务是 BoolQ、CB、WiC、RTE、MultiRC、WSC、COPA。模型有四个：BERT-base（109M）、BERT-large（335M）、GPT2-base（117M）、GPT2-medium（345M）。基线有三个：标准分类微调 CLS-FT、基于手工离散 prompt 的 PET-FT、以及 P-Tuning。

全监督的超参搜索空间是：AdamW，学习率 {1e-5, 2e-5, 3e-5}，batch size {16, 32}，warm-up 比例 {0, 0.05, 0.1}。小数据集（COPA、WSC、CB、RTE）训 20 个 epoch，大数据集（WiC、BoolQ、MultiRC）训 10 个 epoch，早停。

few-shot 用 ALBERT-xxLarge（约 235M 参数），数据是 FewGLUE，评测流程遵循 FewNLU。对比对象是 PET-FT 和 Prompt Tuning；每个结果在 4 个不同数据划分上取平均。共享超参用同一套搜索空间：学习率 {1e-5, 2e-5}，最大训练步数 {250, 500}，评测频率 {0.02, 0.04}。

这套设置的设计意图很清楚：LAMA 冻结模型，用来隔离「prompt 本身好不好」；SuperGLUE 微调模型，用来回答「模型能适应时，连续 prompt 还有没有用」；few-shot 则把数据量压到很小，看方法在低资源下是否仍然成立。

## 04 | LAMA：连续 prompt 在冻结模型上赢多少

先看 LAMA-34k 的主结果。这张表把「手工 prompt」「离散搜索」「P-Tuning」放在一起：

| Prompt 类型 | 模型 | P@1 |
|---|---|---|
| 原始手工 prompt | BERT-base | 31.1 |
| 原始手工 prompt | BERT-large | 32.3 |
| E-BERT | BERT-base | 36.2 |
| LPAQA | BERT-base | 34.1 |
| LPAQA | BERT-large | 39.4 |
| AutoPrompt | BERT-base | 43.3 |
| P-Tuning | BERT-base | 48.3 |
| P-Tuning | BERT-large | 50.6 |

离散搜索的最好成绩是 AutoPrompt 的 43.3；P-Tuning 的 BERT-base 到 48.3，BERT-large 到 50.6。也就是说，在同一个 BERT-base 上，P-Tuning 比 AutoPrompt 高 5.0；换到 BERT-large，又把上限推到 50.6。论文的表述是「把知识探测的最好成绩从 43.3 提到 50.6」。

LAMA-29k 的结果覆盖了更多模型，也更能看出趋势：

| 模型 | 手工 prompt（MP） | P-Tuning | 提升 |
|---|---|---|---|
| BERT-base（109M） | 31.7 | 52.3 | +20.6 |
| BERT-large（335M） | 33.5 | 54.6 | +21.1 |
| RoBERTa-base（125M） | 18.4 | 49.3 | +30.9 |
| RoBERTa-large（355M） | 22.1 | 53.5 | +31.4 |
| GPT2-medium（345M） | 20.3 | 46.5 | +26.2 |
| GPT2-xl（1.5B） | 22.8 | 54.4 | +31.6 |
| MegatronLM（11B） | 23.1 | 64.2 | +41.1 |

这张表里有两个对比要分开看。

第一，**和手工 prompt 比**，提升是 20.6 到 41.1 分，幅度很大。手工 prompt 在 LAMA 上本来就很脆弱，换一个词就掉 20 分；连续 prompt 把这块短板补上了。

第二，**和离散搜索比**，提升要小一些，但仍然存在。论文在 BERT-base 上给了 AutoPrompt 的 45.2，P-Tuning 是 52.3，高 7.1；在 RoBERTa-base 上，AutoPrompt 是 40.0，P-Tuning 是 49.3，高 9.3。这个对比更公平，也更能说明「连续空间本身有增益」，而不是「P-Tuning 只是比手工模板好」。

第三个要注意的是 **64.2 这个数字**。它来自 11B 的 MegatronLM，不是 BERT-base；论文说「从 45.2 到 64.2」时，起点是 AutoPrompt 的 BERT-base，终点是 MegatronLM 的 P-Tuning，模型规模也变了。同尺寸的证据是 +7 到 +9 的 AutoPrompt 对比，以及 +20 左右的手工 prompt 对比。引用 64.2 时，最好把「11B」一起说出来。

![LAMA 主结果：从离散搜索到连续 prompt](images/fig03-lama-main.png)

*图 3：左为 LAMA-34k，右为 LAMA-29k；P-Tuning 在 BERT-base 上超过 AutoPrompt，64.2 来自 11B MegatronLM，不能与 BERT 直接横比。*

为什么连续 prompt 在冻结模型上有效？一个直观解释是：离散 prompt 受词表约束，能表达的关系模式有限；连续 prompt 不受这个约束，可以针对每个关系学出一组专门的向量。语言模型的参数没有动，预训练学到的知识被完整保留；P-Tuning 做的只是「换一种问法」，而且这种问法可以在连续空间里被优化。

![LAMA-29k 上的模型规模趋势](images/fig04-lama-scaling.png)

*图 4：七个模型上，P-Tuning 都高于手工 prompt；增益从 +20.6 到 +41.1，但模型、分词器和训练数据并不完全相同。*

## 05 | 全监督 SuperGLUE：提升真实，但增益不大

SuperGLUE 的结论没有 LAMA 那么夸张。先看四个模型在 7 个任务上的平均分：

| 模型 | CLS-FT | PET-FT | P-Tuning |
|---|---|---|---|
| BERT-base（109M） | 66.2 | 67.1 | 68.4 |
| BERT-large（335M） | 72.5 | 73.1 | 74.6 |
| GPT2-base（117M） | 63.0 | 70.2 | 70.4 |
| GPT2-medium（345M） | 63.1 | 74.9 | 75.6 |

P-Tuning 在四个模型上都是最高，但「最高」的幅度要分基线看。

对 CLS-FT，提升是 +2.2、+2.1、+7.4、+12.5。GPT2 上的差距很大，因为 GPT2 本身不是为分类任务预训练的，直接用 CLS 微调效果偏弱；PET 和 P-Tuning 都通过 prompt 把任务改写成「填空」，所以把分数拉高了很多。这部分提升主要来自「用 prompt 做 NLU」这件事，不是 P-Tuning 独有的。

对 PET-FT，提升是 +1.3、+1.5、+0.2、+0.7。这才是 P-Tuning 相对「同样使用离散 prompt 的微调方法」的净增益，幅度不大。论文的结论是 P-Tuning 在 BERT-base 上 7 个任务里 5 个最好，BERT-large 上 4 个最好；例外是 WiC 和 MultiRC，这两个任务的训练集相对较大。论文的解释是：高资源任务上，P-Tuning 相对 CLS-FT 的增益不明显；低资源任务上收益更大。

GPT2-medium 的分项结果更能说明问题：

| 任务 | PET-FT | P-Tuning | 差值 |
|---|---|---|---|
| BoolQ（Acc） | 78.3 | 78.9 | +0.6 |
| CB（Acc） | 96.4 | 98.2 | +1.8 |
| CB（F1） | 97.4 | 98.7 | +1.3 |
| WiC（Acc） | 70.4 | 69.4 | -1.0 |
| RTE（Acc） | 72.6 | 75.5 | +2.9 |
| MultiRC（EM） | 32.1 | 29.3 | -2.8 |
| MultiRC（F1a） | 74.4 | 74.2 | -0.2 |
| WSC（Acc） | 73.0 | 74.0 | +1.0 |
| COPA（Acc） | 80.0 | 81.0 | +1.0 |

平均分从 74.9 到 75.6，但 WiC 掉 1.0、MultiRC 的 EM 掉 2.8。论文在正文里说 P-Tuning 在 GPT2 上「所有任务都最好」，这句话按分项指标看并不严格成立；更准确的说法是「平均分最好，且多数任务更好」。读论文时，这类措辞和表格之间的缝隙值得留意。

![全监督 SuperGLUE 的平均分](images/fig05-superglue-full.png)

*图 5：四个模型上，P-Tuning 的平均分都最高；相对 PET 的净增益只有 0.2 到 1.5 分，相对 CLS-FT 的增益在 GPT2 上更大。*

这张图也解释了为什么 P-Tuning 常被引用成「prompt 比微调好」：在 GPT2 上，75.6 对 63.1，差距确实很大。但那主要是 PET 和 P-Tuning 共同带来的「prompt 化」收益；P-Tuning 相对 PET 的增量，只有 0.7。

## 06 | few-shot：平均 +1.07，但不是每个任务都赢

few-shot 是论文最看重的设置之一。GPT-3 展示了 in-context learning 的潜力，但在自然语言推理等任务上仍然吃力；论文想验证，连续 prompt 能不能在少量样本下把模型推得更远。

主结果用 ALBERT-xxLarge，在 FewGLUE 的 7 个任务上平均：

| 方法 | 平均分 | 相对 PET | 相对 Prompt Tuning |
|---|---|---|---|
| Prompt Tuning | 58.56 | -12.18 | — |
| PET-FT | 70.74 | — | +12.18 |
| P-Tuning | 71.81 | +1.07 | +13.25 |

P-Tuning 比 PET 高 1.07 分，比 Prompt Tuning 高 13.25 分。论文的措辞是「平均提升超过 1 分」和「超过 13 分」，这两个数字都对，但背后的结构不一样。

先看「超过 13 分」。Prompt Tuning 在这个设置下只有 58.56，远低于 PET 和 P-Tuning。这不代表 Prompt Tuning 方法本身弱，而是它的强项在更大的模型上：Prompt Tuning 的论文主要在 T5 系列的大模型上验证，模型越大，纯连续 prompt 越能逼近全量微调；ALBERT-xxLarge 只有约 235M，不在它的甜点区。把「+13」读成「P-Tuning 全面优于 Prompt Tuning」会过度外推。

再看「+1.07」。这个平均增益不是每个任务都为正：

| 任务 | PET-FT | P-Tuning | 差值 |
|---|---|---|---|
| CB（Acc） | 84.38 | 88.39 | +4.01 |
| CB（F1） | 62.56 | 84.24 | +21.68 |
| COPA（Acc） | 81.75 | 85.25 | +3.50 |
| WiC（Acc） | 53.87 | 55.49 | +1.62 |
| MultiRC（EM） | 36.46 | 38.01 | +1.55 |
| BoolQ（Acc） | 76.70 | 76.55 | -0.15 |
| MultiRC（F1a） | 76.51 | 75.91 | -0.60 |
| WSC（Acc） | 80.05 | 78.85 | -1.20 |
| RTE（Acc） | 72.83 | 63.27 | -9.56 |

CB 的 F1 从 62.56 跳到 84.24，单项 +21.68，是平均分转正的主要来源。如果没有 CB，P-Tuning 的平均增益会小很多，甚至可能被 RTE 的 -9.56 抵消。这是一个典型的「平均值掩盖任务差异」的案例。

论文说 P-Tuning「consistently improves average few-shot performance」，关键词是 average：在 4 个数据划分上取平均，平均分确实更高；但它没有说每个任务都更高。RTE 的退步接近 10 分，不能忽略。

![few-shot：平均增益与分项差异](images/fig06-fewshot.png)

*图 6：左为平均分，右为 P-Tuning 相对 PET 的分项差值；CB 的 F1 提升最大，RTE 退步最明显。*

这张图是整篇论文最值得保留的图之一。它提醒我们：**连续 prompt 不是「全面提升」，而是「在某些任务上升得多，在某些任务上可能退」。** 平均分 +1.07 是一个真实的数字，但它不是一个均匀的增益。

## 07 | 稳定性：连续 prompt 到底稳住了什么

如果只记一个结论，我建议记这个：P-Tuning 最重要的贡献不是平均分，而是把不同 prompt 之间的差距压小。

论文用两组实验量这件事。第一组是 few-shot BoolQ，固定六个不同的离散 pattern，比较 PET 和 P-Tuning：

| Pattern | PET-FT | P-Tuning |
|---|---|---|
| P#0 | 77.10 | 75.41 |
| P#1 | 67.96 | 75.11 |
| P#2 | 74.14 | 73.43 |
| P#3 | 72.48 | 71.35 |
| P#4 | 71.77 | 71.31 |
| P#5 | 60.86 | 65.86 |
| 标准差 | 5.68 | 3.52 |

PET 的最高分是 77.10，最低分是 60.86，相差 16.24；P-Tuning 的最高分是 75.41，最低分是 65.86，相差 9.55。P-Tuning 没有把最高分推得更高，反而略低；但它把最差的 pattern 从 60.86 拉到 65.86。标准差从 5.68 降到 3.52。

第二组是 LAMA P17，固定六个手工 prompt，比较 MP 和 P-Tuning：

| Prompt | MP | P-Tuning |
|---|---|---|
| P#0 | 31.3 | 57.8 |
| P#1 | 19.8 | 57.8 |
| P#2 | 31.4 | 58.1 |
| P#3 | 51.1 | 58.1 |
| P#4 | 34.0 | 58.9 |
| P#5 | 32.7 | 58.7 |
| 标准差 | 10.1 | 0.46 |

这组数据更极端。手工 prompt 最好 51.1、最差 19.8，标准差 10.1；加上连续 prompt 后，六个 pattern 全部落在 57.8 到 58.9 之间，标准差 0.46。最差的 prompt 提升了 38 分，最好的 prompt 只提升了 7.8 分。连续 prompt 像一个「兜底」：它不保证每个模板都变得更好，但它把下限抬了起来，让结果不再强烈依赖模板措辞。

![稳定性：最差 pattern 被拉起来](images/fig07-stability.png)

*图 7：左为 few-shot BoolQ 的六个 pattern，右为 LAMA P17 的六个手工 prompt；P-Tuning 的标准差都明显更小。*

这个结果也解释了方法为什么有效。离散 prompt 的措辞变化，本质上是在输入分布上加了一个扰动；连续 prompt 是可训练的，它可以在训练中学会抵消这类扰动，把不同措辞映射到相近的表示上。论文没有给出理论证明，只给了这个经验观察；但观察本身足够清楚。

需要保留的口径是：这里的「稳定」是跨 pattern 的标准差，不是跨随机种子的方差；每组只有六个 pattern，LAMA 的六个 prompt 就是论文稳定性表里的那六个（表 1 展示了其中四种）。它是一个概念验证，不是「任何 prompt 集合都能稳定」的保证。

## 08 | 消融：encoder、位置、数量

论文第 3.3.3 节做了三组消融，回答的是「连续 prompt 本身怎么设计」；第 3.3.4 节又把它和离散搜索结合起来。

**prompt encoder 选什么。** 论文比较了 LSTM、MLP 和恒等映射 EMB：

| 任务 | LSTM | MLP | EMB |
|---|---|---|---|
| WiC（Acc） | 56.27 | 55.25 | 53.96 |
| CB（Acc） | 81.70 | 88.39 | 82.59 |
| CB（F1） | 77.41 | 84.24 | 67.27 |
| BoolQ（Acc） | 75.41 | 76.46 | 76.87 |

没有哪个 encoder 在所有任务上都最好。MLP 在 CB 上明显更好，LSTM 在 WiC 上略好，EMB 在 BoolQ 上最高，但在 CB-F1 上只有 67.27，比 MLP 低 16.97。论文的结论是：LSTM 和 MLP 通常都能工作，EMB（直接优化词嵌入）不稳定，在部分任务上会明显掉队；新任务上建议把 LSTM 和 MLP 都试一遍。

**连续 token 放在哪。** 论文在 CB 上构造了八种模板，比较「是否切断句子」和「放在边缘还是中间」：

| 配置 | 切断句子 | 位置 | 连续 token 数 | CB 平均分 |
|---|---|---|---|---|
| #1 | 是 | 中间 | 1 | 82.33 |
| #2 | 是 | 中间 | 1 | 83.48 |
| #3 | 否 | 中间 | 1 | 84.58 |
| #4 | 否 | 中间 | 1 | 85.94 |
| #5 | 否 | 边缘 | 1 | 85.45 |
| #6 | 否 | 中间 | 2 | 86.57 |
| #7 | 否 | 中间 | 4 | 86.76 |
| #8 | 否 | 中间 | 8 | 78.40 |

第一条结论是：**不要把连续 token 插进一个完整句子的中间。** #1 把 `[P]` 放在 `[Hypothesis]?` 里面，切断了句子，只有 82.33；#3 把它放在句子之间，得到 84.58。相差 2.25 分。

第二条结论是：**边缘和中间没有明显偏好。** #4 放在中间是 85.94，#5 放在边缘是 85.45，差距很小。论文的建议是写多个候选模板，然后在验证集上搜。

第三条结论是：**数量不是越多越好。** #3、#6、#7 分别是 1、2、4 个连续 token，分数从 84.58 升到 86.57、86.76；但 #8 加到 8 个，掉到 78.40，比 4 个低了 8.36。论文的猜测是：few-shot 数据有限，连续 token 太多，参数难学。实际使用时应该把数量也当作超参搜索。

**和离散搜索结合。** 论文还在 GLUE 的三个任务上，把 P-Tuning 叠加到 LM-BFF 搜出来的离散 prompt 上：

| 任务 | LM-BFF（Auto） | P-Tuning | 差值 |
|---|---|---|---|
| SST-2 | 92.89 | 92.78 | -0.11 |
| MNLI | 57.53 | 58.70 | +1.17 |
| MRPC | 68.26 | 69.49 | +1.23 |

三个任务里两个提升、一个基本持平。论文的结论是：连续 prompt 和离散 prompt 搜索是互补的，可以在已有离散模板上继续加连续 token。这个结果也支持了方法的设计直觉：P-Tuning 不是要取代离散 prompt，而是给它加一个可训练的缓冲层。

![消融：位置、数量与 prompt encoder](images/fig08-ablations.png)

*图 8：左为 CB 上不同位置和数量的平均分，右为三种 prompt encoder 在 CB-F1 与 WiC 上的对比。*

## 09 | 边界与口径：十二条容易读错的结论

1. **LAMA 冻结，SuperGLUE 微调。** 论文的卖点是「两种状态都有效」，不是「只训很少参数」。
2. **SuperGLUE 上不是 PEFT。** 全监督和 few-shot 都联合优化语言模型参数与 prompt；省参数不是这篇的主结论。
3. **LAMA-34k 与 LAMA-29k 不可混用。** 前者覆盖 BERT 词表，后者取 GPT 与 BERT 的交集，测试集和词表都不同。
4. **43.3→50.6 都在 BERT 家族内；45.2→64.2 跨到了 11B。** 前者是 AutoPrompt 的 BERT-base 到 P-Tuning 的 BERT-large；后者是 AutoPrompt 的 BERT-base 到 MegatronLM 11B。
5. **对 AutoPrompt 的增益小于对人工 prompt 的增益。** BERT-base 是 52.3 对 45.2（+7.1），RoBERTa-base 是 49.3 对 40.0（+9.3）；「+20」是对手工 prompt 说的。
6. **全监督的平均增益不大。** 相对 PET 只有 +0.2 到 +1.5；GPT2 上的大幅提升主要是相对 CLS-FT，不是相对 PET。
7. **few-shot 的 +1.07 由 CB 驱动。** RTE 掉了 9.56 分；不要把它读成「每个任务都更好」。
8. **Prompt Tuning 的 13 分差距有模型规模前提。** Prompt Tuning 的强项在更大模型；ALBERT-xxLarge 上的对比不能外推成「P-Tuning 全面更好」。
9. **prompt encoder 没有唯一解。** MLP 在 CB 最好，LSTM 在 WiC 最好，EMB 在 CB-F1 上明显不稳；论文建议 LSTM 与 MLP 都试。
10. **连续 token 不是越多越好。** CB 上 1→2→4 提升，8 反而掉 8.36；数量和位置都要搜索。
11. **稳定性只验证了六组 prompt。** 标准差是跨 pattern 的，不是跨随机种子；它是概念验证，不是普遍保证。
12. **这是最初的 P-Tuning（后来常被称为 v1），且只做 NLU。** 生成任务、跨规模通用性是 P-Tuning v2 的故事；不要把 v1 的结论套到所有任务。

还有两个小口径值得记：

- 论文的全监督表里，CB 和 MultiRC 各有两个指标（Acc/F1、EM/F1a），平均分的口径要把两个指标都算进去；
- 论文正文说 P-Tuning 在 GPT2 上「所有任务都最好」，但分项表里 WiC 和 MultiRC 的 EM 仍有回退；更准确的说法是「平均分最好」；
- BERT-large 的 CLS-FT 行来自 SuperGLUE 官方结果，不是论文重跑；P-Tuning 行才是这篇论文的训练结果。

## 10 | 结论：P-Tuning 真正贡献了什么

如果只记三句话：

1. **方法上，它把 prompt 从离散词扩展成「离散 + 连续」的混合模板。** 连续部分可训练，用 LSTM 或 MLP 建模依赖；离散部分保留可读性和先验。它只改输入层，不改变模型结构。
2. **证据上，它在 LAMA（冻结）和 SuperGLUE（微调）上都有效，全监督和 few-shot 都覆盖。** 但增益大小取决于基线：对人工 prompt 很大，对 AutoPrompt 中等，对 PET 的全监督平均只有 0.2 到 1.5 分。
3. **它最持久的贡献是稳定性。** 连续 prompt 把不同离散 prompt 之间的差距压小：LAMA 的标准差从 10.1 降到 0.46，BoolQ 从 5.68 降到 3.52。这比「+20 分」更接近方法的本意。

用一句话收束：

**P-Tuning 不是「用连续向量替代 prompt」，而是「在离散 prompt 里加一段可训练的缓冲」；它最擅长的不是把平均分推高，而是把最差的那个 prompt 拉起来。**

把这条路线串起来看：

```text
离散 prompt 搜索（AutoPrompt / LPAQA / LM-BFF）
        ↓ 仍在离散空间
P-Tuning：离散 + 连续 + prompt encoder（输入层）
        ↓ 把连续 prompt 推到每一层
P-Tuning v2：deep prompt，0.1%–3% 参数，跨规模跨任务
```

旁边还有两条分支：Prefix-Tuning 把连续前缀写进每一层，服务生成任务；Prompt Tuning 用纯连续 prompt 加冻结模型，服务大规模场景；LoRA 则从权重空间做低秩更新。它们回答的是同一个问题的不同侧面——**连续 prompt 应该放在哪、放多少、训练谁。**

今天回看，P-Tuning 的价值有两层。第一层是方法：它证明了「离散 + 连续」的混合模板可以在不改变模型结构的情况下稳定提升 NLU。第二层是路线：它把「prompt 可以是连续参数」这件事推到了台前，后面的 Prompt Tuning、P-Tuning v2 以及并行的 Prefix-Tuning 都在不同位置继续回答这个问题。

读这篇论文时，最该记住的不是 50.6 或 64.2，而是那个 0.46 的标准差。它说明：**当 prompt 的措辞不再决定结果，连续 prompt 才真正开始工作。**

## 参考文献

1. Liu, X., Zheng, Y., Du, Z., Ding, M., Qian, Y., Yang, Z., & Tang, J. GPT Understands, Too. arXiv:2103.10385, 2021.
2. Liu, X., Zheng, Y., Du, Z., Ding, M., Qian, Y., Yang, Z., & Tang, J. P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks. arXiv:2110.07602, 2021.
3. Li, X. L., & Liang, P. Prefix-Tuning: Optimizing Continuous Prompts for Generation. ACL 2021. arXiv:2101.00190.
4. Lester, B., Al-Rfou, R., & Constant, N. The Power of Scale for Parameter-Efficient Prompt Tuning. EMNLP 2021. arXiv:2104.08691.
5. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
6. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
7. Liu, Y., et al. RoBERTa: A Robustly Optimized BERT Pretraining Approach. arXiv:1907.11692, 2019.
8. Radford, A., et al. Language Models are Unsupervised Multitask Learners. 2019.
9. Raffel, C., et al. Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer. JMLR 2020. arXiv:1910.10683.
10. Petroni, F., et al. Language Models as Knowledge Bases? EMNLP 2019. arXiv:1909.01066.
11. Wang, A., et al. SuperGLUE: A Stickier Benchmark for General-Purpose Language Understanding Systems. NeurIPS 2019. arXiv:1905.00537.
12. Schick, T., & Schütze, H. Exploiting Cloze Questions for Few Shot Text Classification and Natural Language Inference. EACL 2021. arXiv:2001.07676.
13. Gao, T., Fisch, A., & Chen, D. Making Pre-trained Language Models Better Few-shot Learners (LM-BFF). ACL 2021. arXiv:2012.15723.
14. Shin, T., et al. AutoPrompt: Eliciting Knowledge from Language Models with Automatically Generated Prompts. EMNLP 2020. arXiv:2010.15980.
15. Jiang, Z., Xu, F. F., Araki, J., & Neubig, G. How Can We Know What Language Models Know? (LPAQA). TACL 2020.
16. Zheng, Y., et al. FewNLU: Benchmarking State-of-the-Art Methods for Few-Shot Natural Language Understanding. ACL 2021. arXiv:2109.12742.
17. Lan, Z., et al. ALBERT: A Lite BERT for Self-supervised Learning of Language Representations. ICLR 2020. arXiv:1909.11942.
18. Shoeybi, M., et al. Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism. arXiv:1909.08053, 2019.
19. Hu, E. J., et al. LoRA: Low-Rank Adaptation of Large Language Models. ICLR 2022. arXiv:2106.09685.
20. Houlsby, N., et al. Parameter-Efficient Transfer Learning for NLP. ICML 2019. arXiv:1902.00751.
