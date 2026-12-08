# GPT-2 论文精读：零样本多任务，语言模型能走多远

> 逐节拆解 2019 年 OpenAI 论文 Language Models are Unsupervised Multitask Learners
>
> 适合读者：用过 GPT 系列，但想弄清“零样本”到底能做到什么的人

2019 年 2 月，OpenAI 发布 GPT-2。大多数人先记住的是“AI 写假新闻”和分阶段发布，而不是论文本身。

论文的标题是 Language Models are Unsupervised Multitask Learners。它问的是：如果语言模型足够大、训练文本足够多样，它能不能在没有任何监督的情况下，学会问答、翻译、阅读理解、摘要？

答案是“部分能”：7/8 个语言建模数据集零样本 SOTA；CoQA 55 F1，不用 12.7 万条训练数据就能打平 3/4 个基线；但翻译、摘要、开放域 QA 仍然离 SOTA 很远。

这篇精读按论文结构走：数据、模型、方法、任务光谱、容量、记忆、边界。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Language Models are Unsupervised Multitask Learners |
| 作者 | Alec Radford, Jeffrey Wu, Rewon Child, David Luan, Dario Amodei, Ilya Sutskever |
| 机构 | OpenAI |
| 发表 | 2019 年 2 月（预印本） |
| 模型 | 117M / 345M / 762M / 1542M；最大 48 层，d_model 1600 |
| 数据 | WebText：8M 文档，40GB 文本 |
| 任务 | 零样本语言建模、阅读理解、翻译、摘要、QA、Winograd |

论文的一句话结论是：

**在 WebText 上训练一个 1.5B 的 decoder-only 语言模型，不做任何微调，就在 7/8 个语言建模数据集上零样本 SOTA；任务行为可以用自然语言上下文来指定，但下游任务的表现差异很大。**

三个关键数字：

- 7/8 个语言建模数据集零样本 SOTA，1BW 是例外；
- CoQA 55 F1，不用 127,000+ 条训练数据；
- 1.5B 参数，48 层，1024 上下文，40GB WebText。

## 01 | 问题：从“预训练 + 微调”到“零样本多任务”

GPT-1 和 BERT 的范式是：先在大规模文本上预训练，再在具体任务上微调。这个范式有效，但每个任务都需要标注数据和一次微调。

GPT-2 想再往前走一步：能不能不做微调，只靠输入里的任务描述，就让模型完成不同的任务？

用概率写，传统监督学习学的是：

```text
p(output | input)
```

而一个通用系统应该学：

```text
p(output | input, task)
```

GPT-2 的做法是把 task 也写成自然语言，和 input 拼在一起，让语言模型继续预测 output。例如翻译可以写成“translate to french, english text, french text”，阅读理解可以写成“answer the question, document, question, answer”。

论文的假设是：为了把文本预测得更好，模型会被迫从自然文本里学会这些任务。因为互联网上本来就充满了翻译、问答、摘要的演示；如果模型能利用这些演示，它就在做“无监督多任务学习”。

这里有一个重要区别：零样本不等于没有任务信息。GPT-2 仍然需要 prompt/context 来指定任务，只是不更新参数、不加任务头。任务格式设计得好不好，会直接影响结果。

## 02 | 数据：WebText 怎么造

GPT-2 没有用 Common Crawl 全量，而是自己造了一个数据集 WebText。

动机很直接：Common Crawl 很大，但质量参差不齐。Trinh & Le 之前用 Common Crawl 做 Winograd 时，只保留了和目标数据集最相似的文档；GPT-2 不想事先假设任务，所以需要一个更通用、更干净的网络文本集。

WebText 的构造过程：

- 从 Reddit 抓所有外链，只保留至少 3 karma 的链接；
- 时间截止到 2017 年 12 月；
- 用 Dragnet 和 Newspaper 提取正文；
- 去掉 Wikipedia，做去重和启发式清洗；
- 最终得到约 8M 文档、40GB 文本。

“至少 3 karma”是一个人类筛选的代理指标：被其他用户顶过的链接，更可能是有趣、有信息量的内容。这不是完美的质量信号，但比全量网页干净得多。

![WebText 的构造流程](images/fig01-webtext.png)

*图 1：从 Reddit 外链到 8M 文档 / 40GB 文本；再用 byte-level BPE 编码。*

这个数据集也带来了偏差：Reddit 用户偏英文、偏技术/新闻/娱乐，不能代表整个互联网。论文没有声称 WebText 是无偏样本，它只是“质量更高、更多样”的训练语料。

论文的 Table 1 列了 WebText 里自然出现的英法翻译例子：有人写“Je ne suis pas un imbecile [I'm not a fool]”，也有人写“Lie lie and something will always remain”。这些就是模型可以学习的“任务演示”；GPT-2 假设，模型为了预测这些文本，会顺便学会翻译。

## 03 | 模型：1.5B、48 层、byte-level BPE

GPT-2 有四个尺寸：

| 参数 | 层数 | d_model |
|---|---|---|
| 117M | 12 | 768 |
| 345M | 24 | 1024 |
| 762M | 36 | 1280 |
| 1542M | 48 | 1600 |

最大的 1.5B 模型是 48 层、1600 维，比 GPT-1 大一个数量级以上。四个模型用同一套数据和训练方式，只改大小，方便看 scaling。

和 GPT-1 相比，架构有几处改动：

| 项目 | GPT-1 | GPT-2 1.5B |
|---|---|---|
| 层数 | 12 | 48 |
| d_model | 768 | 1600 |
| 上下文 | 512 | 1024 |
| 词表 | 40K BPE | 50,257 byte-level BPE |
| LayerNorm | Post-LN | Pre-LN + final LN |
| batch | 64 | 512 |

几个关键点：

- LayerNorm 移到每个子块的输入（pre-LN），并在最后加一个 LayerNorm；
- 残差路径的初始化按 1/√N 缩放，N 是残差层数；
- 词表扩到 50,257，用 byte-level BPE；
- 上下文从 512 扩到 1024，batch 从 64 扩到 512。

byte-level BPE 的好处是：基础词表只有 256 个字节，任何 Unicode 字符串都能编码，不需要 UNK。评测时不用担心中文、表情、拼写错误；代价是序列会变长，模型要花更多容量在字节级细节上。

论文还提到两个实现细节：BPE 不允许跨字符类别合并，避免把 dog、dog!、dog? 拆成不同的词；空格作为例外处理，提高压缩效率。

训练方面，论文没有给出硬件和优化器的完整细节，只说每个模型的学习率是在 5% 的 WebText 留出集上手动调的。所有模型都还在欠拟合 WebText：训练集和测试集的困惑度都随模型变大而下降，说明继续加数据、加训练时间还会有收益。

## 04 | 方法：语言模型即多任务学习

语言模型的目标是最大化序列概率：

```text
p(x) = ∏ p(s_n | s_1, ..., s_{n-1})
```

这个目标看起来只学“下一个 token”，但它有一个很强的性质：任何监督任务都可以写成序列到序列的形式，监督目标是无监督目标的一个子集。也就是说，如果语言模型真的把 p(x) 优化好了，它理论上也能做这些任务，只是没有显式告诉它哪些 token 是输出。

GPT-2 的做法是：把任务、输入、输出都写成一条序列，让模型在上下文里“看到”任务格式，然后继续生成。比如：

```text
translate to french, english text, french text
answer the question, document, question, answer
```

这些格式不是模型学出来的，而是人手写的。论文为每个任务设计了 prompt；这也是“零样本”里最容易被忽略的人工成分。

这条思路和 decaNLP/MQAN 很像：后者也把各种任务写成问答格式，用多任务训练。GPT-2 的区别是，它不做多任务训练，只做语言模型预训练；任务格式只是推理时的上下文。

## 05 | 语言建模：7/8 个数据集 SOTA

论文先在语言建模数据集上做零样本评测，结果如下（PPL/BPC 越低越好，ACC 越高越好）：

| 指标 | GPT-2 1.5B | 此前 SOTA |
|---|---|---|
| LAMBADA PPL | 8.63 | 99.8 |
| LAMBADA ACC | 63.24 | 59.23 |
| CBT-CN | 93.30 | 85.7 |
| CBT-NE | 89.05 | 82.3 |
| WikiText-2 PPL | 18.34 | 39.14 |
| PTB PPL | 35.76 | 46.54 |
| enwik8 BPC | 0.93 | 0.99 |
| text8 BPC | 0.98 | 1.08 |
| WikiText-103 PPL | 17.48 | 18.3 |
| 1BW PPL | 42.16 | 21.8 |

7/8 个数据集超过此前 SOTA，1BW 是例外：42.16 对 21.8，明显更差。

1BW 差的原因有几个：它是最大的数据集；它的文本被按句子打乱，破坏了长距离结构；它和自身训练集的重叠也最高（13.2%）。GPT-2 的优势在长距离上下文，遇到这种预处理反而吃亏。

这里还有两个容易被忽略的口径：

- LAMBADA 的 63.24% 是加了 stop-word filter 之后的；原始准确率是 52.66%；
- 部分数据集用了可逆 de-tokenizer，论文自己称为“简单的 domain adaptation”。所以这不是 100% 裸零样本。

即便如此，LAMBADA 的困惑度从 99.8 降到 8.63，CBT-CN 从 85.7 到 93.30，提升仍然很大。

![模型大小与零样本表现](images/fig02-scaling.png)

*图 2：四个模型只改大小；越大越好，WikiText-2 困惑度从 29.41 降到 18.34。*

## 06 | 下游任务：阅读理解接近，翻译/摘要/QA 仍远

语言建模之外，论文还测了阅读理解、翻译、摘要、开放域 QA 和 Winograd：

| 任务 | GPT-2 | 参照 |
|---|---|---|
| CoQA F1 | 55 | BERT 监督 SOTA 89 |
| WMT-14 EN-FR BLEU | 5.0 | 33.5 |
| WMT-14 FR-EN BLEU | 11.5 | — |
| CNN/DM R-AVG | 21.40 | Bottom-Up 32.75 |
| Natural Questions EM | 4.1% | 30–50% |
| Winograd ACC | 70.70% | 约 63.7 |

CoQA 是最亮眼的下游结果：55 F1，不用 127,000+ 条训练数据，就能打平 3/4 个基线。但 BERT 监督 SOTA 是 89 F1，差距仍然很大。

翻译是 5.0 BLEU（EN-FR）和 11.5 BLEU（FR-EN）。对无监督翻译来说不算差，但离 33.5 BLEU 的 SOTA 很远。

摘要是 21.40 R-AVG，对比 Bottom-Up Sum 的 32.75；去掉“TL;DR:”提示后掉到 15.03。定性看，GPT-2 的摘要像模像样；定量看，ROUGE 仍然明显落后。论文的解释是：GPT-2 做的是抽象摘要，而当前的 SOTA 是指针生成式的抽取摘要，指标本身对两种方法不完全公平。

开放域 QA 只有 4.1% 的 exact match。它比“回答最高频答案”的基线好 5.3 倍，在最有信心的 1% 问题上能到 63.1%，但整体离 30–50% 的开放域系统还很远。

Winograd 是少数超过 SOTA 的下游任务：70.70%，比此前最好高约 7 个点。

![零样本任务光谱](images/fig03-task-spectrum.png)

*图 3：语言建模很强；阅读理解有竞争力；翻译、摘要、开放域 QA 仍然很远。*

论文自己的结论很克制：零样本在阅读理解上“有竞争力”，但在摘要、翻译、QA 上“离可用还很远”。这句话很重要，它没有把 7/8 说成“通用 NLP 已经解决”。

CoQA 的 55 F1 是 development set、greedy decoding 的结果，而且没有用 CoQA 的训练数据；这既显示了 zero-shot 的潜力，也说明它离监督系统还有很大距离。

## 07 | 容量与 scaling：越大越好，但还在欠拟合

论文最重要的观察之一是：零样本表现随模型大小提升，而且大致是 log-linear 的。

- LAMBADA 准确率：45.99 → 55.48 → 60.12 → 63.24；
- CBT-CN：87.65 → 92.35 → 93.45 → 93.30；
- WikiText-2 困惑度：29.41 → 22.76 → 19.93 → 18.34。

这不是某一个任务的偶然：阅读理解、翻译、摘要、QA 的曲线也都在涨。论文的 Figure 1 把这几条曲线放在一起，斜率不同，但方向一致。论文的结论是：容量是零样本迁移的关键；更大的模型能更好地利用 WebText 里的隐含任务。

但所有模型都还在欠拟合 WebText：训练集和测试集的困惑度都随模型变大而下降，说明模型还没有把数据“学完”。这直接指向了 GPT-3 的方向：继续放大模型和数据。

要注意，“log-linear”是论文的观察，不是严格的 scaling law。它没有拟合指数，也没有给出计算最优分配；这些是后来的工作补上的。

## 08 | 泛化还是记忆：8-gram 重叠检查

GPT-2 表现这么好，一个自然的怀疑是：它是不是记住了测试集？

论文用 Bloom filter 做了 8-gram 重叠分析。结果如下：

| 数据集 | 与自身训练集 | 与 WebText |
|---|---|---|
| PTB | 2.67% | 0.88% |
| WikiText-2 | 0.66% | 1.63% |
| enwik8 | 7.50% | 6.31% |
| text8 | 2.34% | 3.94% |
| WikiText-103 | 9.09% | 2.42% |
| 1BW | 13.19% | 3.75% |

测试集和 WebText 的重叠平均约 3.2%，和这些数据集自身训练集的重叠平均约 5.9%。也就是说，WebText 的污染并没有比常规训练集更严重；1BW 与自身训练集的重叠反而高达 13.2%。

论文还做了针对性检查：

- CoQA 约 15% 的文档在 WebText 里，去掉重叠后 F1 只下降约 0.5–1.0；
- LAMBADA 的平均重叠 1.2%，去掉重叠后困惑度从 8.6 到 8.7，准确率从 63.2% 到 62.9%。

更重要的是，GPT-2 在 WebText 训练集和测试集上的表现接近，而且都随模型变大而提升。这更像是欠拟合，而不是纯记忆。

不过，记忆确实存在：给定《葛底斯堡演说》的开头，模型能背出后续内容；一些名言、歌词也能被复现。论文的样本分析显示，模型通常能连贯 100–200 个 token，之后开始漂移。这说明它既学到了模式，也记住了一部分训练文本。

![8-gram 重叠分析](images/fig04-overlap.png)

*图 4：测试集与自身训练集、WebText 的 8-gram 重叠；1BW 与自身训练集重叠最高。*

对今天的读者，这一节的方法论意义可能比结论更大：在报告 zero-shot 分数之前，先做 n-gram 重叠检查，已经成了标准动作。论文建议把 n-gram 去重作为新数据集的 sanity check；这个建议在今天的预训练数据治理里仍然适用。

## 09 | 边界与影响：GPT-2 的能与不能

GPT-2 确立了几件事：

- 语言模型可以在零样本设置下做多种任务；
- 容量是零样本迁移的关键，scaling 有明确收益；
- 数据质量（WebText）和编码方式（byte-level BPE）和模型同样重要；
- pre-LN、1024 上下文、大 batch 成为后续 GPT 系列的默认配置。

但它也有明显的边界：

1. 零样本不等于没有 prompt；任务格式是手写的，GPT-2 不是指令跟随模型；
2. 下游任务差异很大：翻译、摘要、开放域 QA 离 SOTA 很远；
3. 模型还在欠拟合 WebText，说明继续 scaling 还有空间；
4. 论文没有做微调实验；后来的工作表明，微调仍然能显著提升下游性能；
5. 论文没有报告硬件、优化器等完整训练细节，复现性有限；
6. 数据有 Reddit/英文偏差，也有记忆和污染问题；论文做了重叠分析，但没有解决偏见和安全问题。

它的影响是路线性的：

- GPT-2 的零样本 + scaling，直接指向 GPT-3 的 few-shot / in-context learning：GPT-3 在 prompt 里加示例，把“任务指定”从零样本推到 few-shot；
- WebText、byte-level BPE、pre-LN 等工程选择，被后续模型广泛沿用；
- “语言模型是无监督多任务学习器”这个假设，成为 scaling 路线的重要叙事；
- 数据污染分析、prompt 设计、zero-shot 评测，逐渐成为标准研究问题。

今天读 GPT-2，重点不是“1.5B”这个数字，而是它把范式从“预训练 + 微调”推到了“预训练 + 零样本任务指定”。它证明了方向，也暴露了差距。

## 10 | 结论：GPT-2 真正贡献了什么

如果只记三句话：

1. **任务可以写进上下文**：不更新参数，只靠 prompt/context，语言模型就能做多种任务。
2. **容量是硬道理**：零样本表现随模型变大而提升，而且所有模型都还在欠拟合 WebText。
3. **能力是不均匀的**：语言建模 7/8 SOTA，阅读理解有竞争力，但翻译、摘要、开放域 QA 仍远。

用一句话收束：

**GPT-2 的贡献不是“1.5B 参数”，而是把“预训练 + 微调”推到了“预训练 + 零样本任务指定”。它证明了 scaling 和 zero-shot 的方向，也诚实地暴露了下游能力的差距；GPT-3 的 few-shot，就是沿着这条差距继续往前走。**

## 参考文献

1. Radford, A., et al. Language Models are Unsupervised Multitask Learners. OpenAI, 2019.
2. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
3. Radford, A., et al. Improving Language Understanding by Generative Pre-Training. OpenAI, 2018.
4. Devlin, J., et al. BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding. NAACL 2019. arXiv:1810.04805.
5. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
6. McCann, B., et al. The Natural Language Decathlon: Multitask Learning as Question Answering. arXiv:1806.08730, 2018.
7. Sennrich, R., et al. Neural Machine Translation of Rare Words with Subword Units. ACL 2016. arXiv:1508.07909.
8. Reddy, S., et al. CoQA: A Conversational Question Answering Challenge. TACL 2019. arXiv:1808.07042.
9. Paperno, D., et al. The LAMBADA Dataset: Word Prediction Requiring a Broad Discourse Context. ACL 2016. arXiv:1606.03126.
10. Hill, F., et al. The Goldilocks Principle: Reading Children's Books with Explicit Memory Representations. ICLR 2016. arXiv:1511.02301.
11. Levesque, H. J., et al. The Winograd Schema Challenge. KR 2012.
12. Kwiatkowski, T., et al. Natural Questions: A Benchmark for Question Answering Research. TACL 2019.
13. See, A., et al. Get To The Point: Summarization with Pointer-Generator Networks. ACL 2017. arXiv:1704.04368.
14. Artetxe, M., et al. An Effective Approach to Unsupervised Machine Translation. ACL 2019. arXiv:1902.01313.
