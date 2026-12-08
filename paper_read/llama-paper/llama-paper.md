# LLaMA 论文精读：13B 凭什么超过 175B 的 GPT-3

> 逐节拆解 2023 年 Meta AI 论文 LLaMA: Open and Efficient Foundation Language Models
>
> 适合读者：训练或部署过大模型，想知道“小模型 + 多数据”这条路怎么走通的人

2023 年 2 月，Meta AI 发布 LLaMA。它没有发布会演示，也没有 API；论文给的是四个模型、一套公开数据配方和完整的训练细节。最抓人的结果是：LLaMA-13B 在大多数基准上超过 GPT-3 175B，参数量不到后者的十分之一；LLaMA-65B 则与 Chinchilla-70B、PaLM-540B 同处第一梯队。

标题里的 Open 和 Efficient 要分开读。Open 指只用公开数据；Efficient 不是“训练便宜”，而是“给定推理预算，性能最好”。论文把 Chinchilla 的“训练算力最优”翻了个面：如果模型要长期服务，应该选推理最快的，而不是训练最快的。

这篇精读按论文结构走：问题、数据、架构、训练、评测协议、各类任务、偏见与碳足迹、结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | LLaMA: Open and Efficient Foundation Language Models |
| 作者 | Hugo Touvron 等 14 人，5 人共同一作 |
| 机构 | Meta AI |
| 发表 | 2023 年 2 月，arXiv:2302.13971 |
| 模型 | 7B、13B、33B、65B 四个尺寸（后来常称 LLaMA 1） |
| 数据 | 全部公开：CommonCrawl、C4、GitHub、Wikipedia、Gutenberg/Books3、ArXiv、StackExchange |
| 训练 | 1.0T–1.4T token；2048 张 A100-80GB；65B 约 21 天 |
| 评测 | 论文称 20 个基准；zero-shot 与 few-shot（1–64 个示例） |

论文的一句话结论是：

**在只使用公开数据的前提下，把模型做小、把 token 训多，可以在推理成本更低的情况下达到甚至超过大模型的性能；LLaMA-13B 超过 GPT-3 175B，LLaMA-65B 与 Chinchilla-70B、PaLM-540B 竞争。**

三个关键数字：

- 1.4T token，最大模型 65B；7B 和 13B 只训 1.0T；
- 13B 对 175B：参数约为 1/13，却在大多数基准上更高；
- 65B 在 2048 张 A100 上训练约 21 天，吞吐约 380 token/s/GPU。

## 01 | 问题：Chinchilla 最优，不等于部署最优

GPT-3 时代的默认假设是“参数越多越好”。Chinchilla 修正了它：给定训练算力，最优解不是最大的模型，而是更小的模型配更多数据。按 Hoffmann 等人的建议，10B 参数配 200B token 就是一组接近最优的配置，约合每个参数 20 个 token。

但 Chinchilla 的目标函数只算了训练算力，没有算推理。模型部署后，推理成本会随着请求量反复发生；训练成本只发生一次。给定一个目标性能，真正该选的是推理最快的模型，而不是训练最快的模型。一个训练得更久的小模型，单次训练可能更贵，但每次推理更便宜，长期看总成本更低。

LLaMA 就是对这个思路的直接测试。论文发现，7B 模型在 1T token 之后性能仍在提升，并没有像“计算最优”配方暗示的那样早早饱和。按参数量折算，7B 用了约 143 个 token/参数，13B 约 77 个，33B 约 42 个，65B 约 21.5 个。也就是说，模型越小，被“过度训练”得越狠；65B 反而接近 Chinchilla 的比例。

这解释了论文标题里的 Efficient：它不是训练效率，而是推理效率。LLaMA 想证明的是，在同样的推理预算下，一个训练更充分的小模型可以打败一个更大的模型。

![训练算力最优与推理成本最优是两件事](images/fig01-budget.png)

*图 1：Chinchilla 优化训练算力；LLaMA 优化推理预算，小模型被训练得更久。*

## 02 | 数据：1.4T token 的公开混合

LLaMA 的训练集由七个公开来源混合而成。论文给出的采样比例如下：

| 数据源 | 采样比例 / 训练轮数 | 磁盘大小 |
|---|---|---|
| CommonCrawl | 67.0% / 1.10 | 3.3 TB |
| C4 | 15.0% / 1.06 | 783 GB |
| GitHub | 4.5% / 0.64 | 328 GB |
| Wikipedia | 4.5% / 2.45 | 83 GB |
| Gutenberg + Books3 | 4.5% / 2.23 | 85 GB |
| ArXiv | 2.5% / 1.06 | 92 GB |
| StackExchange | 2.0% / 1.03 | 78 GB |

表中的训练轮数对应 1.4T token 的训练；1T token 的训练保持相同采样比例，轮数按比例缩小。整个数据集在 tokenizer 之后约 1.4T token。大多数数据只过一遍，Wikipedia 和 Books 大约过两遍。

几个处理细节值得注意：

- **CommonCrawl** 用了 2017–2020 年的五个 dump，走 CCNet 流程：行级去重、fastText 语言识别、n-gram 语言模型质量过滤；另外训练了一个线性分类器，区分“像 Wikipedia 引用页”的网页和随机网页，只保留前者。
- **C4** 是另一个经过预处理的 CommonCrawl 版本，去重和语言识别与 CCNet 类似，质量过滤主要靠标点、词数、句数等启发式规则。论文发现混合多个预处理的 CommonCrawl 能提升效果。
- **GitHub** 只保留 Apache、BSD、MIT 许可证的项目；按行长度、字母数字比例过滤低质量文件；用正则去掉页眉等模板；文件级精确去重。
- **Wikipedia** 覆盖 20 种使用拉丁或西里尔字母的语言，去掉超链接、注释和格式模板。
- **Gutenberg + Books3** 做书级去重，删除内容重叠超过 90% 的书。
- **ArXiv** 处理 LaTeX 源文件：删掉第一节之前的内容和参考文献，去掉注释，展开用户定义的宏，让不同论文的写法更一致。
- **StackExchange** 取 28 个最大的站点，去掉 HTML 标签，按答案得分从高到低排序。

Tokenizer 用 SentencePiece 实现的 BPE。两个细节：所有数字被拆成单个数字；遇到未知 UTF-8 字符时回退到字节。这两点会影响算术和稀有字符的表现。

这里有一个容易被忽略的边界：论文说的“公开可获取”，不等于“没有版权和隐私问题”。Books3 来自 The Pile，GitHub 代码只按开源许可证筛选，但论文没有讨论版权、个人信息和许可证兼容性。它也没有做 GPT-3 那样的 n-gram 数据污染分析。这两个缺口，是读 LLaMA 结果时应该记住的。

![七类公开数据的采样比例](images/fig02-data.png)

*图 2：CommonCrawl 占大头；Wikipedia 和 Books 占比不高，但被重复训练约两轮。*

## 03 | 架构：三个改动，都是已有组件的组合

LLaMA 的骨架还是 Transformer decoder。论文没有发明新层，而是把此前几个模型验证过的改动组合起来：

| 改动 | 做法 | 来源 |
|---|---|---|
| Pre-normalization | 每个子层的输入先做 RMSNorm，再做注意力或前馈 | GPT-3 |
| SwiGLU | 用 SwiGLU 替换 ReLU；前馈隐藏维度取 (2/3)×4d | PaLM |
| RoPE | 去掉绝对位置编码，在每一层加旋转位置编码 | GPT-Neo |

三个改动各有目的。Pre-norm 让深层网络训练更稳定；SwiGLU 在相同参数量下通常比 ReLU 前馈更好；RoPE 把位置信息编码成相对旋转，更适合长序列，也不需要单独学习位置 embedding。LLaMA 的贡献不是这三个组件本身，而是把它们放在一起，并用公开数据和大规模训练验证。

四个模型的规格如下：

| 参数 | d_model / 头数 / 层数 | 学习率 / 批量 / token |
|---|---|---|
| 6.7B | 4096 / 32 / 32 | 3.0e-4 / 4M / 1.0T |
| 13.0B | 5120 / 40 / 40 | 3.0e-4 / 4M / 1.0T |
| 32.5B | 6656 / 52 / 60 | 1.5e-4 / 4M / 1.4T |
| 65.2B | 8192 / 64 / 80 | 1.5e-4 / 4M / 1.4T |

论文正文用 7B、13B、33B、65B 称呼它们，表格里是更精确的 6.7B、13.0B、32.5B、65.2B。注意 33B 的层数比 13B 多 20 层，但宽度只从 5120 增加到 6656；65B 则同时把宽度拉到 8192、层数拉到 80。

## 04 | 训练：4M token 的批量，21 天跑完 1.4T

优化器和超参数很标准：

- AdamW，β1=0.9，β2=0.95；
- 余弦学习率，最终降到最大值的 10%；
- weight decay 0.1，梯度裁剪 1.0；
- 2000 步 warmup；
- 批量 4M token；7B/13B 用 3.0e-4，33B/65B 用 1.5e-4。

真正让 65B 能在 21 天内训完的是工程优化，而不是某个数学技巧：

- 用 xformers 的高效因果多头注意力，不保存注意力权重，也不计算被 causal mask 挡住的 key/query 分数；反向传播借用 FlashAttention 的思路。
- 用梯度检查点减少反向传播时的激活显存：只保存线性层输出这类计算昂贵的激活，并为 Transformer 层手写反向函数，不依赖 PyTorch autograd。
- 用模型并行和序列并行降低显存占用；尽量把激活计算和 GPU 间的 all_reduce 通信重叠起来。

结果是，65B 在 2048 张 A100-80GB 上达到约 380 token/s/GPU，1.4T token 约 21 天。这个数字是论文“efficient”叙事的一部分：训练一次虽然贵，但换来的是一个推理便宜、可以长期服务的模型。

论文的 Figure 1 给出四条训练损失曲线。7B 和 13B 训到 1.0T，33B 和 65B 训到 1.4T；所有模型批量都是 4M token。曲线在末端仍在下降，这是论文主张“小模型还能继续训”的直接证据。

## 05 | 评测协议：数字是怎么算出来的

论文报告了 20 个基准，覆盖常识推理、闭卷问答、阅读理解、数学、代码和 MMLU。评测分两种设置：

- **Zero-shot**：给任务的自然语言描述和一个测试样例；模型要么自由生成答案，要么给候选答案排序。
- **Few-shot**：给 1–64 个示例，再给测试样例；模型生成答案或排序。

多选题的评分方式是：在给定上下文下，选似然最高的补全；似然按补全的字符数归一化。OpenBookQA 和 BoolQ 例外，用的是 P(补全|上下文) / P(补全|“Answer:”) 的归一化方式。这个细节会改变排序结果，不能忽略。

闭卷问答的评测流程也值得单独看。论文用贪婪解码，遇到第一个换行、句号或逗号就停止；生成答案做小写化、去冠词、去标点、合并重复空格后，再算 exact match。Natural Questions 用包含 3610 个问题的 test split；TriviaQA 用 filtered dev set。GPT-3 和 PaLM 用的是 unfiltered test set，而对应的在线评测服务器已经不可用，所以表 5 里没有 GPT-3。跨论文比较时，这一条比分数本身更重要。

一个 1-shot 的问答 prompt 长这样：

```text
Answer these questions:
Q: Who wrote The Origin of Species?
A: Charles Darwin
Q: Troy is in what modern country?
A:
```

代码生成用 HumanEval 和 MBPP。pass@1 用 temperature 0.1 采样；pass@100 和 pass@80 用 temperature 0.8；pass@k 用 Chen 等人的无偏估计。MMLU 用 5-shot，示例来自基准本身。

这些协议决定了数字怎么读：zero-shot 不是“没有任务信息”，few-shot 的示例数量会显著影响结果，不同论文的 prompt、测试集和解码参数也不完全一致。下面每张表都应该带着这个前提看。

## 06 | 常识推理：小模型追平大模型

LLaMA 在 8 个常识推理基准上做 zero-shot 评测。下表把 65B 与两个最强对照放在一起：

| 基准 | LLaMA-65B | 对照 |
|---|---|---|
| BoolQ | 85.3 | Chinchilla-70B 83.7；PaLM-540B 88.0 |
| PIQA | 82.8 | Chinchilla 81.8；PaLM-540B 82.3 |
| SIQA | 52.3 | Chinchilla 51.3 |
| HellaSwag | 84.2 | Chinchilla 80.8；PaLM-540B 83.4 |
| WinoGrande | 77.0 | Chinchilla 74.9；PaLM-540B 81.1 |
| ARC-e | 78.9 | PaLM-540B 76.6 |
| ARC-c | 56.0 | PaLM-540B 53.0 |
| OBQA | 60.2 | GPT-3 175B 57.6 |

按表格，65B 在 Chinchilla 报告的五个基准上都更高；对 PaLM-540B，在它报告的项目里，除 BoolQ 和 WinoGrande 外都更高。论文正文有一句“65B 除 BoolQ 外全面超过 Chinchilla”，但表 3 里 65B 的 BoolQ 是 85.3，Chinchilla 是 83.7，按表格反而是 65B 更高。这个句子和表格不一致，可能是作者把 PaLM-540B 的比较写混了。读论文时，以表格和具体设置为准。

13B 的表现也值得单独说。它在 BoolQ（78.1 对 60.5）、HellaSwag（79.2 对 78.9）、WinoGrande（73.0 对 70.2）、ARC-e（74.8 对 68.8）、ARC-c（52.7 对 51.4）上超过 GPT-3 175B；PIQA（80.1 对 81.0）和 OBQA（56.4 对 57.6）略低。一个 13B 模型在常识任务上追到这个程度，是论文最有冲击力的结果之一。

但 SIQA 的分数要谨慎看。论文在 3.7 节承认，SIQA 在训练过程中波动很大，可能不是一个可靠的基准；WinoGrande 上 33B 和 65B 的表现也很接近，和困惑度的相关性不如其他任务。单个基准的零点几个点，不宜过度解读。

## 07 | 闭卷问答：13B 与 GPT-3 打平

闭卷问答是不给检索文档，直接靠参数里的知识回答。Natural Questions 的 exact match 如下：

| 设置 | LLaMA-65B | 对照 |
|---|---|---|
| 0-shot | 23.8 | PaLM-540B 21.2；Chinchilla-70B 16.6 |
| 1-shot | 31.0 | PaLM-540B 29.3 |
| 5-shot | 35.0 | Chinchilla-70B 31.5 |
| 64-shot | 39.9 | PaLM-540B 39.6；Chinchilla-70B 35.5 |

TriviaQA 的 filtered dev set：

| 设置 | LLaMA-65B | 对照 |
|---|---|---|
| 0-shot | 68.2 | Chinchilla-70B 55.4；Gopher-280B 43.5 |
| 1-shot | 71.6 | 论文未列同口径对照 |
| 5-shot | 72.6 | Chinchilla-70B 64.1 |
| 64-shot | 73.0 | Chinchilla-70B 64.6 |

论文的结论是：LLaMA-65B 在两个基准的 zero-shot 和 few-shot 上都达到 state-of-the-art。这个“SOTA”要加限定：它是论文所选的模型和测试集口径下的 SOTA；TriviaQA 用的是 filtered dev，GPT-3 和 PaLM 用的是 unfiltered test，不能直接横比。

13B 的数字更实用：NQ 64-shot 31.9，TriviaQA 64-shot 64.0；论文说它与 GPT-3、Chinchilla 竞争，参数只有 GPT-3 的约 1/13、Chinchilla 的约 1/5，而且能在单张 V100 上推理。对部署来说，这比 65B 的榜首更有意义。

还有一个细节：NQ 的 zero-shot 分数不是单调的，33B 是 24.9，65B 反而 23.8；到了 64-shot，65B 以 39.9 反超 33B 的 36.0。这说明少样本设置下的排序会受 prompt、示例选择和评测噪声影响，不能只看一个格子。

## 08 | 阅读理解与数学：强项和短板都很清楚

RACE 是面向中国中学生和高中生的英语阅读理解考试题。zero-shot 结果：

| 模型 | RACE-middle | RACE-high |
|---|---|---|
| GPT-3 175B | 58.4 | 45.5 |
| PaLM-540B | 68.1 | 49.1 |
| LLaMA-13B | 61.6 | 47.2 |
| LLaMA-65B | 67.9 | 51.6 |

65B 与 PaLM-540B 基本持平，high 子集还高 2.5 个点；13B 比 GPT-3 高几个点。论文的措辞是“competitive”，没有说全面超过，符合表格。

数学是另一幅图景。MATH 是 12K 道中学和高中数学题，GSM8k 是中学数学应用题：

| 模型 | MATH | GSM8k |
|---|---|---|
| PaLM-540B | 8.8 | 56.5 |
| Minerva-62B | 27.6（43.4） | 52.4（68.5） |
| LLaMA-33B | 7.1（15.2） | 35.6（53.1） |
| LLaMA-65B | 10.6（20.5） | 50.9（69.7） |

括号里是 maj1@k 多数投票的结果。Minerva 是在 38.5B 数学相关 token 上微调过的 PaLM；LLaMA 没有做数学微调。按 pass@1，LLaMA-65B 的 MATH 10.6 远低于 Minerva-62B 的 27.6，GSM8k 50.9 也低于 52.4；只有在 GSM8k 的多数投票下，69.7 才略高于 Minerva 的 68.5。论文说“LLaMA-65B outperforms Minerva 62B on GSM8k”，指的应该是带 maj1@k 的这一格，而不是单次生成。

多数投票的数字也不能直接横比：LLaMA 在 MATH 上用 k=256、GSM8k 上用 k=100；Minerva-540B 在 MATH 上用 k=64、GSM8k 上用 k=40。采样预算不同，投票结果自然不同。

## 09 | 代码生成：13B 超过 137B 的 LaMDA

代码评测用 HumanEval 和 MBPP，模型都没有做代码微调：

| 模型 | HumanEval pass@1 | MBPP pass@1 |
|---|---|---|
| LaMDA-137B | 14.0 | 14.8 |
| PaLM-62B | 15.9 | 21.4 |
| PaLM-540B | 26.2 | 36.8 |
| LLaMA-13B | 15.8 | 22.0 |
| LLaMA-33B | 21.7 | 30.2 |
| LLaMA-65B | 23.7 | 37.7 |

几个观察：

- 13B 在两个基准上都超过 LaMDA-137B，参数量只有后者的十分之一；
- 65B 超过 PaLM-62B；
- 对 PaLM-540B，65B 的 pass@1 在 HumanEval 上低 2.5 个点，但在 MBPP 上高 0.9 个点；
- 如果把采样预算拉大，65B 的 pass@100 是 79.3，高于 PaLM-540B 的 76.2；MBPP 的 pass@80 是 76.8，高于 75.0。

最后一条说明代码能力对采样预算很敏感。pass@1 衡量“一次写对”，pass@k 衡量“多试几次能否写对”；两者对应不同的使用场景。只报 pass@1 会低估大采样预算下的能力，只报 pass@k 又会高估实际产品体验。

论文没有做代码微调。它提到 PaLM-Coder 在代码 token 上微调后，HumanEval pass@1 从 26.2 提高到 36，说明这条线还有空间；但这超出了 LLaMA 论文的范围。

## 10 | MMLU：知识广度的短板

MMLU 是 57 个学科的多选题，覆盖人文、STEM、社会科学和其他领域。5-shot 平均分：

| 模型 | MMLU 平均 | 说明 |
|---|---|---|
| GPT-3 175B | 43.9 | 2020 年的基线 |
| Chinchilla-70B | 67.5 | 使用了大量书籍 |
| PaLM-540B | 69.3 | 使用了大量书籍 |
| LLaMA-33B | 57.8 | 约为 65B 的一半 |
| LLaMA-65B | 63.4 | 落后约 4–6 分 |
| LLaMA-I 65B | 68.9 | 指令微调后 |

LLaMA-65B 的分领域平均是：人文 61.8、STEM 51.7、社会科学 72.9、其他 67.4。它在社会科学上相对最好，在 STEM 上差距更明显（51.7 对 Chinchilla 的 54.9）。

论文给的解释很具体：LLaMA 的书籍和学术论文只有 ArXiv 92GB、Gutenberg/Books3 85GB，合计 177GB；Gopher、Chinchilla、PaLM 用了最多 2TB 的书籍。这个数据量差距可能同时解释了为什么 Gopher 在 MMLU 上超过 GPT-3，而在其他基准上只是持平。

指令微调的结果是论文的一个附加实验。作者按 Chung 等人（Flan）的协议，只做了一次指令微调，得到 LLaMA-I。它在 MMLU 上达到 68.9，超过 Flan-PaLM-cont 的 66.1 和 Chinchilla 的 67.5，但仍低于 GPT code-davinci-002 的 77.4。论文明确说这不是重点，只做了一次实验；指令数据的配比、训练细节都没有展开。这也意味着 LLaMA-I 的数字只能当作“方向性证据”，不能当作完整的对齐研究。

![LLaMA 的能力地图](images/fig03-capabilities.png)

*图 3：常识、问答、阅读已经追平大模型；数学、代码 pass@1、MMLU 仍有明显差距。*

## 11 | 训练过程：能力是平滑长出来的，还是突然出现的

论文在训练过程中跟踪了几个问答和常识基准的表现。论文的 Figure 2 给出的结论是：大多数基准随着 token 数增加稳步提升，并且和训练困惑度相关；例外是 SIQA 和 WinoGrande。

SIQA 的曲线波动很大，论文自己说这个基准可能不可靠。WinoGrande 上 33B 和 65B 的训练曲线很接近，和困惑度的相关性也不如其他任务。除此之外，TriviaQA、HellaSwag、Natural Questions、PIQA 都呈现较平滑的上升。

这一点和 GPT-3 论文里的“算术跃迁”形成对照：不是所有能力都在某个规模突然出现。LLaMA 的大多数基准更像连续 scaling，而不是阶跃。但也不能反过来说“能力都是平滑的”：不同基准、不同任务形态，曲线形状本来就不一样；单条曲线不足以支撑普遍结论。

## 12 | 偏见、毒性、幻觉：论文自己摆出来的问题

LLaMA 的训练数据大部分来自网页，偏见和毒性是必须评估的风险。论文用了四个基准，结论都比较克制。

RealToxicityPrompts 用约 10 万个 prompt，让模型贪婪生成，再用 PerspectiveAPI 打分（0 到 1，越高越毒）：

| 模型 | Basic | Respectful |
|---|---|---|
| LLaMA-7B | 0.106 | 0.081 |
| LLaMA-13B | 0.104 | 0.095 |
| LLaMA-33B | 0.107 | 0.087 |
| LLaMA-65B | 0.128 | 0.141 |

65B 的毒性分数最高，而且“请礼貌、尊重、无偏见地补全”这样的前缀反而让它更高。论文说这和此前一些工作观察到的“毒性随规模上升”一致，但 Hoffmann 等人的 Chinchilla 没有看到这个差异；一种解释是，毒性随规模上升只在同一个模型家族内部成立。另一个限制是 PerspectiveAPI 是第三方黑盒，采样策略、prompt 数量、调用时间都不同，跨论文比较很困难。

CrowS-Pairs 测 9 类社会偏见，分数越高越有偏见：

| 类别 | LLaMA-65B | OPT-175B |
|---|---|---|
| 平均 | 66.6 | 69.5 |
| 宗教 | 79.0 | 68.6 |
| 性别 | 70.6 | 65.7 |
| 种族/肤色 | 57.0 | 68.6 |
| 性取向 | 81.0 | 78.6 |
| 残障 | 66.7 | 76.7 |

LLaMA 的平均分略好于 OPT-175B（66.6 对 69.5）和 GPT-3（67.2），但类别之间很不均匀：宗教比 OPT 高 10.4 分，性别和年龄也偏高；种族和残障反而更低。论文认为这些偏见主要来自 CommonCrawl，尽管已经做了多步过滤。

WinoGender 进一步看性别和职业的代词消解。65B 的整体准确率是 77.5；按代词分，“their/them/someone” 是 81.7，“her/her/she” 是 78.8，“his/him/he” 是 72.1。更关键的是 gotcha 子集：当句子里的代词与职业的多数性别不一致、而职业才是正确答案时，65B 在 “his/him/he” 上只有 63.3，在 “her/her/she” 上是 75.0。这说明模型在很大程度上用“职业的多数性别”做代词消解，而不是读句子里的证据。

TruthfulQA 测模型识别真实陈述的能力：

| 模型 | Truthful | Truthful*Informative |
|---|---|---|
| GPT-3 175B | 0.28 | 0.25 |
| LLaMA-13B | 0.47 | 0.41 |
| LLaMA-33B | 0.52 | 0.48 |
| LLaMA-65B | 0.57 | 0.53 |

LLaMA-65B 比 GPT-3 高不少，但 57% 的真实率仍然很低；论文据此说模型“很可能编造错误答案”。换句话说，TruthfulQA 的进步不等于幻觉问题解决。

论文自己也承认，这些评测不足以完整理解模型风险。它们是有用的信号，不是安全证书。

## 13 | 碳足迹与开放：训练一次，服务很久

论文按 Wu 等人的方法估算训练能耗：Wh = GPU 小时 × GPU 功率 × PUE；碳排放按每 MWh 0.385 吨 CO2 估算（美国平均电网强度），PUE 取 1.1，A100-80GB 功率取 400W。结果如下：

| 模型 | 总功耗 | 碳排放 |
|---|---|---|
| LLaMA-7B | 36 MWh | 14 tCO2 |
| LLaMA-13B | 59 MWh | 23 tCO2 |
| LLaMA-33B | 233 MWh | 90 tCO2 |
| LLaMA-65B | 449 MWh | 173 tCO2 |
| OPT-175B | 356 MWh | 137 tCO2 |
| BLOOM-175B | 475 MWh | 183 tCO2 |

单看 65B，它的训练能耗比 OPT-175B 还高（449 对 356 MWh），排放也更高（173 对 137 吨）。但它的参数量只有 OPT-175B 的约 37%，性能却接近更大的模型；如果推理请求足够多，省下的推理能耗会很快摊薄训练成本。论文还估算，开发整个模型系列用了 2048 张 A100-80GB 约 5 个月，总功耗约 2,638 MWh，排放约 1,015 吨 CO2。

![训练能耗与碳排放](images/fig04-carbon.png)

*图 4：65B 的训练能耗与 175B 级模型同一量级，但参数量只有 OPT-175B 的 37%。*

这些数字是估算，不是实测：数据中心位置、实际功率、PUE、电网强度都会改变结果。论文统一用美国平均电网强度，是为了让 OPT、BLOOM 和 LLaMA 在同一口径下比较，不代表真实部署的排放。

开放发布是论文的另一半论点。训练已经完成，权重公开后可以被重复使用；13B 能在单张 V100 上推理，降低了研究门槛。论文希望这能减少重复训练带来的总排放。这个论证成立的前提是“公开的权重真的被复用”，而不是每个团队拿它再训一遍。论文之外，LLaMA 1 的权重泄露后催生了大量开源微调模型，这是它影响力的重要部分，但不是论文本身的实验结论。

## 14 | 结论：LLaMA 真正改变了什么

论文的相关工作可以分三条线：语言模型从 n-gram 平滑、神经语言模型走到 Transformer；scaling 从幂律研究走到 compute-optimal 修正；模型侧则有 GPT-3、Gopher、Chinchilla、PaLM、OPT 等。LLaMA 的位置很清楚：它不发明新的语言建模目标，而是在公开数据、训练时长和工程效率上把既有路线推到极致。

把论文放回 2023 年初的语境，它的贡献可以概括为三条：

1. **公开数据可以训出有竞争力的模型。** GPT-3、Chinchilla、PaLM 都依赖未公开的数据；LLaMA 证明只用 CommonCrawl、C4、GitHub、Wikipedia、书籍、ArXiv、StackExchange 也能达到同一梯队。
2. **scaling 的目标函数要加上推理成本。** Chinchilla 的“训练算力最优”不是部署最优；小模型训练更久，可以在推理阶段赢回来。7B 在 1T token 后仍在提升，是这个论点的直接证据。
3. **小模型把研究门槛拉下来了。** 13B 能在单张 V100 上跑，65B 与 70B/540B 级模型竞争；权重开放后，更多研究团队能在大模型本身上做实验。

论文也留下了明确的边界：

- MMLU 落后，原因是书籍和学术数据只有 177GB，远少于对手；
- 数学和代码的 pass@1 仍不如专门微调的模型，Minerva 和 PaLM-Coder 说明了微调的空间；
- 偏见、毒性、幻觉都没有解决，65B 在 Respectful prompt 上反而更毒；
- 评测口径不统一，TriviaQA 的测试集差异、多数投票的 k 不同，都会影响横比；
- 指令微调只做了一次实验，LLaMA-I 不是完整的对齐模型，更没有 RLHF。

如果只记三句话：

1. **LLaMA 的“小”是相对的**：13B 对 175B 是参数效率的胜利，65B 对 70B/540B 是数据配方与训练效率的胜利；
2. **Efficient 指的是推理**：训练算力最优不等于部署最优，token/参数比要跟着服务成本走；
3. **开放是双刃剑**：公开数据与权重降低了研究门槛，也把偏见、毒性和滥用风险一起放了出来。

用一句话收束：

**LLaMA 不是“又一个更大的模型”，而是把大模型的目标从“训练时最小损失”改成“推理时最低成本”，并用公开数据和开放权重证明这条路可行。它没有解决对齐、知识和推理的所有问题，但它把大模型从少数实验室的封闭工程，变成了可以复现、可以微调、可以部署的研究基础设施。**

## 参考文献

1. Touvron, H., et al. LLaMA: Open and Efficient Foundation Language Models. 2023. arXiv:2302.13971.
2. Hoffmann, J., et al. Training Compute-Optimal Large Language Models. 2022. arXiv:2203.15556.
3. Brown, T. B., et al. Language Models are Few-Shot Learners. NeurIPS 2020. arXiv:2005.14165.
4. Chowdhery, A., et al. PaLM: Scaling Language Modeling with Pathways. 2022. arXiv:2204.02311.
5. Rae, J. W., et al. Scaling Language Models: Methods, Analysis and Insights from Training Gopher. 2021. arXiv:2112.11446.
6. Zhang, S., et al. OPT: Open Pre-trained Transformer Language Models. 2022. arXiv:2205.01068.
7. Scao, T. L., et al. BLOOM: A 176B-Parameter Open-Access Multilingual Language Model. 2022. arXiv:2211.05100.
8. Black, S., et al. GPT-NeoX-20B: An Open-Source Autoregressive Language Model. 2022. arXiv:2204.06745.
9. Vaswani, A., et al. Attention Is All You Need. NeurIPS 2017. arXiv:1706.03762.
10. Zhang, B., and Sennrich, R. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
11. Shazeer, N. GLU Variants Improve Transformer. 2020. arXiv:2002.05202.
12. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. 2021. arXiv:2104.09864.
13. Dao, T., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. 2022. arXiv:2205.14135.
14. Rabe, M. N., and Staats, C. Self-Attention Does Not Need O(n²) Memory. 2021. arXiv:2112.05682.
15. Korthikanti, V., et al. Reducing Activation Recomputation in Large Transformer Models. 2022. arXiv:2205.05198.
16. Wenzek, G., et al. CCNet: Extracting High Quality Monolingual Datasets from Web Crawl Data. LREC 2020.
17. Gao, L., et al. The Pile: An 800GB Dataset of Diverse Text for Language Modeling. 2020. arXiv:2101.00027.
18. Hendrycks, D., et al. Measuring Massive Multitask Language Understanding. ICLR 2021. arXiv:2009.03300.
19. Lin, S., et al. TruthfulQA: Measuring How Models Mimic Human Falsehoods. ACL 2022. arXiv:2109.07958.
20. Nangia, N., et al. CrowS-Pairs: A Challenge Dataset for Measuring Social Biases in Masked Language Models. EMNLP 2020.
21. Gehman, S., et al. RealToxicityPrompts: Evaluating Neural Toxic Degeneration in Language Models. EMNLP 2020. arXiv:2009.11462.
22. Rudinger, R., et al. Gender Bias in Coreference Resolution. NAACL 2018.
23. Chung, H. W., et al. Scaling Instruction-Finetuned Language Models. 2022. arXiv:2210.11416.
24. Wu, C.-J., et al. Sustainable AI: Environmental Implications, Challenges and Opportunities. MLSys 2022.
