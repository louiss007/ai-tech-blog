# Qwen 论文精读：3T token、152K 词表与中文开源大模型的起点

> 逐节拆解 2023 年的《Qwen Technical Report》
>
> 适合读者：用过 Qwen，想知道初代 Qwen 的数据、分词器、架构、RLHF、工具调用和代码 / 数学模型分别是怎么做的读者

2023 年 9 月 28 日，阿里 Qwen 团队发布《Qwen Technical Report》，公开了第一代 Qwen 的完整技术路线。论文里的模型家族包括 1.8B、7B、14B 三个尺寸的基座，SFT 与 RLHF 后的 Qwen-Chat，继续预训练的 Code-Qwen 与 Code-Qwen-Chat，以及只做数学 SFT 的 Math-Qwen-Chat；同年 8 月，团队还单独发布了 Qwen-VL 和 Qwen-VL-Chat。

这篇报告最容易被记住的数字是“3T token”。但在 2023 年的中文开源模型里，它更重要的地方是**把一条完整流水线写清楚了**：多语言数据怎么洗、词表怎么从 cl100k 扩到 152K、LLaMA 骨架上改了哪几处、长上下文怎么在推理时外推、SFT 用什么格式、奖励模型怎么从偏好数据训、PPO 的四个模型怎么摆、工具调用和代码解释器怎么评、代码和数学专才怎么从通用基座继续训练。

这篇精读按论文结构走：模型谱系、预训练数据、分词器、架构、训练、长上下文、基座评测、SFT、RLHF、对齐评测、工具与 Agent、Code-Qwen、Math-Qwen、相关工作、讨论与结论。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | Qwen Technical Report |
| 作者 | Qwen Team, Alibaba Group（Jinze Bai 等，按姓氏字母排序） |
| 发表 | 2023 年 9 月 28 日，arXiv:2309.16609 |
| 基座 | Qwen-1.8B、Qwen-7B、Qwen-14B |
| 对话 | Qwen-Chat；含 SFT 版与 RLHF 版 |
| 专才 | Code-Qwen / Code-Qwen-Chat（7B、14B）；Math-Qwen-Chat（7B、14B） |
| 多模态 | Qwen-VL / Qwen-VL-Chat（同年 8 月单独发布，论文只作引用） |
| 数据 | 最多 3T token；公开网页、百科、书籍、代码；英文与中文为主 |
| 词表 | BPE，基于 tiktoken cl100k_base 扩充，约 152K |
| 上下文 | 预训练 2,048；推理时用 NTK-aware 等方法外推到 8K 以上 |
| 对齐 | SFT（ChatML）→ PMP 奖励模型 → PPO |
| 开放 | 论文发布时开放 7B / 14B 基座与 Chat 权重；1.8B 只出现在评测表 |

论文的一句话结论是：

**Qwen-1 不是靠单点创新取胜，而是把“中文友好的分词器 + 3T 多语言预训练 + 完整 RLHF + 工具调用 + 代码 / 数学专才”打包成一条可复用的开源模型生产线；14B 基座在同尺寸里越级，Chat 模型在中文人工评测里明显优于 SFT，但整体仍落后 GPT-4。**

三个关键数字：

- 3T 预训练 token，1.8B / 7B / 14B 分别训练 2.2T / 2.4T / 3.0T；
- 词表约 152K，比 LLaMA 的 32K 大得多，目标是提高中文和多语言压缩率；
- Qwen-14B 基座：MMLU 66.3、C-Eval 72.1、GSM8K 61.3、MATH 24.8、HumanEval 32.3、BBH 53.4。

![Qwen-1 的模型谱系](images/fig01-lineage.png)

*图 1：一条 Qwen 基座分出 Chat、Code、Math、VL 四条产品线；论文发布时实际开放的是 7B / 14B 的基座与 Chat 权重。*

## 01 | 模型谱系：一次发布，五条产品线

Qwen 这个名字来自“千问”（Qianwen）的音译。论文给的解释是“thousands of prompts”，意思是能接住各种各样的提问。这个命名也暗示了产品定位：不是只做一个通用基座，而是围绕基座做一整套可落地的模型。

论文列出的模型可以分成五条线：

| 产品线 | 组成 | 训练方式 |
|---|---|---|
| 基座 | Qwen-1.8B / 7B / 14B | 3T token 自回归预训练 |
| 对话 | Qwen-Chat | SFT，另有 RLHF 版本 |
| 代码 | Code-Qwen / Code-Qwen-Chat | 在 Qwen 上继续预训练 90B token，再多阶段 SFT |
| 数学 | Math-Qwen-Chat | 在 Qwen 上直接做数学指令 SFT |
| 多模态 | Qwen-VL / Qwen-VL-Chat | 同年 8 月单独发布，论文只引用 |

这里有一个容易被忽略的取舍：**论文训练了 1.8B，但正式开放的是 7B 和 14B**。1.8B 出现在基座表、Chat 表、工具调用表和代码解释器表里，用来证明“小模型也能打”，但论文原文明确写的是“officially open-source the 14B-parameter and 7B-parameter base pretrained models Qwen and aligned chat models Qwen-Chat”。1.8B 的权重是后来才补上的，读这篇报告时不要把“论文里有”当成“发布时已开放”。

另一个取舍是 Qwen-VL 的位置。Qwen-VL 和 Qwen-VL-Chat 在 2023 年 8 月单独发布，论文只在模型谱系图和相关工作里提到，没有展开训练细节。所以这篇报告的主体是语言模型，多模态只是“同一批基座的下游”。

从产品线设计看，Qwen-1 的思路和 LLaMA 2 不同。LLaMA 2 先做基座，再做 Chat，代码能力主要靠 Code Llama 单独发；Qwen-1 是在同一份报告里把通用、对话、代码、数学、多模态全部摆出来，强调“一个基座，多种专才”。这既是工程能力的展示，也方便开发者按场景选型。

## 02 | 预训练数据：3T token 怎么洗

Qwen 的预训练语料包括公开网页、百科、书籍、代码等，明确是多语言，其中英文和中文占主要部分。论文没有公布各来源的比例，只给了清洗流程。

数据清洗分四步：

| 步骤 | 做法 | 目的 |
|---|---|---|
| 抽取 | 从 HTML 抽正文，用语言识别工具判断语种 | 把网页变成可训练文本 |
| 去重 | 归一化后的精确去重；MinHash + LSH 做模糊去重 | 降低重复，提升多样性 |
| 过滤 | 规则 + 模型打分：语言模型、文本质量模型、冒犯 / 不当内容识别 | 去掉低质与高风险内容 |
| 配比 | 对高质量来源上采样；人工抽样复核 | 让模型多学高质量内容 |

这套流程本身不新鲜，GPT-3、LLaMA 都做过类似的事。Qwen 的特点有两个。

第一，**把高质量指令数据混进预训练**。论文引用 FLAN、T0、ExT5 等工作的结论：多任务指令预训练能提升零样本和少样本表现。Qwen 在预训练阶段就加入高质量指令数据，而不是等到 SFT 才第一次见指令。这样做的好处是模型更早学会“按指令组织回答”，坏处是如果指令数据里混进评测集，分数会虚高。

第二，**用 13-gram 重叠做去污染**。论文沿用了 GPT-3 的做法，把与评测集有 13-gram 重叠的指令样本剔除。但论文也承认，下游任务太多，不可能对每个任务都重复这套过滤；他们只保证了“报告里用到的任务”的指令数据经过了过滤。这句话很关键：**报告的分数在已声明任务上是做过去污染的，但没声明的任务不保证**。

最终语料规模是 3T token。这个数字在 2023 年是什么水平？LLaMA 1 是 1T 到 1.4T，Llama 2 是 2T，Qwen-14B 的 3T 比 Llama 2 多 50%。但要注意，Qwen 的 3T 是“最多 3T”，1.8B 只用了 2.2T，7B 用了 2.4T，14B 才是 3.0T。不是所有尺寸都吃满。

论文没有给数据配比、来源清单、合成数据比例，也没有给 tokenizer 在 3T 上的具体切分统计。这意味着外部只能复现流程，不能复现配方。

## 03 | 分词器：从 cl100k 到 152K

Qwen 用的是 BPE，起点是 OpenAI 的 tiktoken，词表选 cl100k_base，也就是 GPT-3.5 / GPT-4 同源的那一套。然后做三处改动：

1. **补充常用中文汉字和词**，以及一些其他语言的字符和词；
2. **把数字拆成单个数字**，沿用 LLaMA 的做法；
3. 最终词表扩到约 152K。

为什么要扩词表？论文的解释是提升多语言下游表现，尤其是中文。词表越大，常见中文词越可能被整体编码成一个 token，同样一段文本的 token 数更少，训练和推理都更省。论文用“压缩率”来衡量这件事：随机选每种语言 100 万文档，以支持 100 种语言的 XLM-R 作为基准 1，比较 Qwen、LLaMA、Baichuan、InternLM 的编码压缩率。

结论是 Qwen 在大多数语言上压缩率更高，包括泰语、希伯来语、阿拉伯语、韩语、越南语、日语、土耳其语、印尼语、波兰语、俄语、荷兰语、葡萄牙语、意大利语、德语、西班牙语、法语等。压缩率高意味着同样信息量下 token 更少，服务成本更低。

论文还做了一个初步实验：扩大词表不会损害预训练模型的下游性能。这个结论很重要，因为扩词表通常会让 embedding 和输出层变大，训练更慢；如果扩了还不掉点，那就是纯赚。但论文只给了结论，没有给不同词表大小的消融曲线。

一个口径提醒：论文只说“约 152K”，没有给精确值。不同 Qwen-1 模型的实际 vocab_size 可能略有差异，引用时写“约 152K”比写一个精确数字更安全。

## 04 | 架构：LLaMA 骨架上的五个改动

Qwen 的架构是修改版 Transformer，明确说采用了 LLaMA 的开源路线。相对标准 LLaMA，论文列了五处改动：

| 改动 | 做法 | 理由 |
|---|---|---|
| Untied embedding | 输入 embedding 与输出投影不共享权重 | 初步实验显示效果更好，代价是显存 |
| RoPE | 旋转位置编码；逆频率矩阵用 FP32 | 提高位置编码精度 |
| Bias | 大多数层去掉 bias；注意力 QKV 加 bias | QKV bias 增强长度外推 |
| Pre-Norm + RMSNorm | 预归一化；用 RMSNorm 替代 LayerNorm | 训练稳定、效率更高 |
| SwiGLU | FFN 用 SwiGLU；维度取 8/3 × hidden | GLU 类激活通常优于 GeLU |

这五处里，最值得展开的是 QKV bias 和 RoPE 的 FP32。

RoPE 的逆频率矩阵决定了不同维度上的旋转频率。用 BF16 / FP16 存这个矩阵，长序列上的位置分辨率会丢；用 FP32 存，精度更高，代价很小。论文明确说这是为了“prioritize model performance and achieve higher accuracy”。

QKV bias 则是为了长度外推。大多数层去 bias 是跟 PaLM 的做法，减少参数；但注意力里的 Q、K、V 投影保留 bias，论文引用苏剑林的结论：RoPE + Bias 能让长度外推更好。这个设计和后面的 NTK-aware 外推是配套的——架构上先给外推留个口子，推理时再用插值把窗口拉长。

模型规格如下：

| 模型 | 层数 / hidden / heads | 训练 token |
|---|---|---|
| Qwen-1.8B | 24 / 2,048 / 16 | 2.2T |
| Qwen-7B | 32 / 4,096 / 32 | 2.4T |
| Qwen-14B | 40 / 5,120 / 40 | 3.0T |

三个尺寸的学习率都是 3.0 × 10⁻⁴，batch size 都是 4M token。这个配置在 2023 年比较激进：14B 用 4M token 的 batch，需要相当规模的并行训练。论文没有给 GPU 型号、卡数、训练时长，也没有给并行策略（张量并行 / 流水并行 / 数据并行怎么切），所以无法估算成本。

## 05 | 训练：2K 上下文与 4M token batch

预训练目标是标准的自回归下一 token 预测。序列长度 2,048，文档先打乱、拼接，再截断到 2,048。注意力用 FlashAttention 降显存、提速度。优化器是 AdamW，β₁ = 0.9、β₂ = 0.95、ε = 10⁻⁸，学习率 cosine 衰减到峰值的 10%，全程 BF16 混合精度。

这些配置和 LLaMA 系列很接近，差异主要在数据规模和 batch。论文没有提 warmup 步数、权重衰减、梯度裁剪，也没有提训练稳定性问题。对一个 14B、3T token 的训练来说，这些细节的缺失让复现难度变高。

2,048 的上下文在 2023 年属于“够用但不够长”。Qwen 的解法不是继续预训练长上下文，而是**在推理时做外推**，下一节展开。

## 06 | 长上下文：不训练，只改推理

Qwen 的长上下文能力是“training-free”的：预训练仍是 2,048，推理时用几种技巧把窗口拉长。论文用了三件套，外加一个层级窗口策略。

| 技术 | 做什么 | 解决什么问题 |
|---|---|---|
| NTK-aware interpolation | 调 RoPE 的 base，而不是等比例缩放每一维 | 避免高频信息丢失 |
| Dynamic NTK | 按 chunk 动态调整缩放 | 避免固定缩放导致的性能骤降 |
| LogN-Scaling | 按“当前长度 / 训练长度”的比例缩放 Q·K 点积 | 让注意力熵在长序列上保持稳定 |
| Window attention | 限制注意力窗口 | 防止模型关注过远的 token |
| 层级窗口 | 低层用短窗，高层用长窗 | 低层对长度更敏感，高层负责全局 |

论文有一个观察：长上下文建模能力在不同层之间不一样，低层对长度扩展更敏感，高层更稳。所以窗口大小按层分配，低层短、高层长。这个做法和 Longformer 的全局 + 局部注意力思路相近，但 Qwen 是按层手工分配，不是学习出来的。

效果看 Table 3 的 arXiv 困惑度（PPL）：

| 设置 | 4,096 | 8,192 | 16,384 |
|---|---|---|---|
| Qwen-7B 原始 | 39.35 | 469.81 | 2,645.09 |
| + dynamic NTK | 3.59 | 3.66 | 5.71 |
| + dynamic NTK + LogN | 3.58 | 3.56 | 4.62 |
| + 全部三项 | 3.58 | 3.49 | 4.32 |
| Qwen-14B 原始 | 22.79 | 334.65 | 3,168.35 |
| Qwen-14B + 全部三项 | 3.29 | 3.18 | 3.42 |

这张表最能说明问题：不做外推，7B 在 16K 上的 PPL 是 2,645，基本不可用；加上三项技术后降到 4.32。14B 从 3,168 降到 3.42。论文的结论是“在超过 8,192 token 的上下文里保持性能”。

但要注意三点。第一，这是 arXiv 上的 PPL，不是下游任务准确率；PPL 低不等于长文问答、长文摘要一定好。第二，论文只测到 16K，没有测 32K，也没有测“大海捞针”这类检索任务。第三，这些技术是推理时用的，模型权重本身没有见过长序列，所以外推能力有上限。

![Qwen 的预训练四层处理](images/fig02-pretrain.png)

*图 2：数据清洗、152K 词表、LLaMA 式架构和 2K 上下文训练，构成 Qwen-1 的预训练底座；长上下文靠推理时外推，不靠继续训练。*

## 07 | 基座评测：14B 的越级与口径

基座评测用 7 个基准：MMLU（5-shot）、C-Eval（5-shot）、GSM8K（8-shot）、MATH（4-shot）、HumanEval（0-shot）、MBPP（3-shot）、BBH（3-shot）。对照模型包括 LLaMA 1/2、MPT、Falcon、Baichuan2、ChatGLM2、InternLM、XVERSE、StableBeluga2。

先看 Qwen-14B 和几个强基线：

| 基准 | Qwen-14B | Llama 2-70B |
|---|---|---|
| MMLU | 66.3 | 69.8 |
| C-Eval | 72.1 | 50.1 |
| GSM8K | 61.3 | 63.3 |
| MATH | 24.8 | 13.5 |
| HumanEval | 32.3 | 29.9 |
| MBPP | 40.8 | 45.0 |
| BBH | 53.4 | 64.9 |

论文说 Qwen-14B 在 3 个任务上超过 Llama 2-70B。对照表看，是 C-Eval（72.1 vs 50.1）、MATH（24.8 vs 13.5）、HumanEval（32.3 vs 29.9）。MMLU、GSM8K、MBPP、BBH 仍落后。所以“越级”要加定语：**在中文知识、数学和代码生成上越级，在通用知识、数学应用题、代码补全和复杂推理上还没有**。

Qwen-7B 和 1.8B 的数字：

| 基准 | Qwen-7B | Qwen-1.8B |
|---|---|---|
| MMLU | 58.2 | 44.6 |
| C-Eval | 63.5 | 54.7 |
| GSM8K | 51.7 | 21.2 |
| MATH | 11.6 | 5.6 |
| HumanEval | 29.9 | 17.1 |
| MBPP | 31.6 | 14.8 |
| BBH | 45.0 | 28.2 |

Qwen-7B 超过 Llama 2-13B，和 Baichuan2-13B 接近；Qwen-1.8B 在 C-Eval 上甚至高过 Llama 2-70B 的 50.1，但这更多说明 C-Eval 对中文原生模型友好，不能直接推成“1.8B 全面强于 70B”。

这一节有三个口径要注意。

第一，**对照分数不是同一套评测跑出来的**。论文说基线的分数来自官方报告和 OpenCompass，取“报告值与本榜值的较高者”。这意味着 Qwen 的分数是自己跑的，基线是别人跑的，prompt、few-shot、后处理都可能不同。跨论文比较只能看趋势，不能看小数点。

第二，**MBPP 的 shot 数在正文和表头不一致**。正文写 MBPP 0-shot，Table 2 的表头写 3-shot。这是一个明确的文档瑕疵，引用时最好写“论文表头为 3-shot”。

第三，**基座分数不能和 Chat 分数混用**。Qwen-14B 基座的 HumanEval 是 32.3，Qwen-14B-Chat 是 43.9；这两个数字来自不同模型、不同训练阶段，放在一起比会得出错误结论。

### 7.1 附录里的补充评测

主表只有 7 个基准，附录又补了考试、知识理解、自然语言推理三组。挑 Qwen-14B 和 Llama 2-70B 对照：

| 基准 | Qwen-14B | Llama 2-70B |
|---|---|---|
| CMMLU / AGIEval / Gaokao | 71.0 / 52.3 / 61.9 | 53.6 / 40.2 / 23.3 |
| ARC-e / ARC-c | 90.3 / 84.4 | 85.9 / 78.3 |
| BoolQ / CommonsenseQA | 86.2 / 70.3 | 87.7 / 78.5 |
| NaturalQuestions / LAMBADA | 23.9 / 71.1 | 34.2 / 78.9 |
| HellaSwag / PIQA / SIQA | 80.2 / 79.9 / 77.9 | 85.3 / 82.8 / 64.8 |
| OCNLI | 57.9 | 46.5 |

这张表把 Qwen-14B 的强项和短板分得更清楚：**中文考试（CMMLU、AGIEval、Gaokao）、中文自然语言推理（OCNLI）、ARC 科学题领先；英文常识（CommonsenseQA）、英文阅读理解（NaturalQuestions、LAMBADA）、英文推理（HellaSwag）仍落后 Llama 2-70B。** 这和第 7 节主表的结论一致：中文和部分推理任务越级，英文通用能力没有。

## 08 | SFT：ChatML 与 4,000 步

对齐的第一步是 SFT，用对话数据微调基座。Qwen 的 SFT 数据有三个特点。

第一，**标注人写风格的多轮对话**，而不是只收“问题 + 指令 + 答案”的模板数据。论文明确说，为了提升 helpfulness，他们标注了更自然的人类对话；同时刻意排除了可能限制模型泛化的 prompt 模板数据。

第二，**单独标注安全数据**，覆盖暴力、偏见、色情等风险。论文没有给安全数据的规模、标注规范、红队方法，也没有给安全评测结果，这一块在报告里是比较薄的。

第三，**用 ChatML 格式**。ChatML 用特殊 token `<|im_start|>` 和 `<|im_end|>` 包住每一轮，并在 token 里写明角色（system / user / assistant）。相比 Anthropic 早期的“\n\nHuman:”“\n\nAssistant:”格式，ChatML 的特殊 token 不会在预训练文本里出现，模型更容易区分“这是角色标记”还是“这是正文”。

附录给了一个 ChatML 例子：

```text
<|im_start|>system
You are a helpful assistant.<|im_end|>
<|im_start|>user
Hello!<|im_end|>
<|im_start|>assistant
Hello! How can I assist you today?<|im_end|>
```

训练目标是下一 token 预测，但对 system 和 user 的 token 做 loss mask，只对 assistant 的回答算损失。这个做法现在是标配，在 2023 年还是很重要的工程细节：如果不 mask，模型会花大量容量去预测用户输入，既浪费又可能学到“复读用户问题”。

SFT 超参：

| 项目 | 值 |
|---|---|
| 优化器 | AdamW，β₁ = 0.9，β₂ = 0.95，ε = 10⁻⁸ |
| 序列长度 / batch | 2,048 / 128 |
| 训练步数 | 4,000 |
| 学习率 | 前 1,430 步 warmup，峰值 2 × 10⁻⁶ |
| 正则 | weight decay 0.1，dropout 0.1，grad clip 1.0 |

4,000 步、batch 128，大约是 50 万条对话量级（按每条 2K token 粗算）。这个规模在今天看不大，但在 2023 年的开源模型里属于“认真做对齐”的水平。

## 09 | RLHF：PMP、奖励模型与 PPO

SFT 之后是 RLHF。论文的流程分三段：偏好模型预训练（PMP）→ 奖励模型（RM）→ PPO。

### 9.1 偏好模型预训练

PMP 的思路来自 Anthropic：先在大规模比较数据上预训练一个偏好模型，再用高质量标注数据微调。比较数据的每条样本是一个 query、两个回答、一个偏好标签。

Qwen 的 PMP 数据有两个工程细节：

- 建了一个约 **6,600 个标签**的分类体系，给 prompt 打领域、任务、难度等标签；
- 用**平衡采样**选标注样本，同时考虑多样性和复杂度，避免模型只见过简单题或只见过某一类任务。

回答来自不同尺寸的 Qwen 模型和不同采样策略。论文的解释是：多样化的回答能降低标注难度，也能让奖励模型学到更宽的偏好分布。这句话背后是一个现实问题：如果只用最强模型的两个回答做比较，偏好信号会很接近，奖励模型学不到区分度。

### 9.2 奖励模型

奖励模型用同尺寸的 Qwen 初始化，在模型上加一个 pooling 层，用句末 token 的表示取奖励。训练配置：

| 项目 | 值 |
|---|---|
| 学习率 | 3 × 10⁻⁶（恒定） |
| batch / 序列长度 | 64 / 2,048 |
| 训练轮数 | 1 epoch |
| 评估 | 测试集 pairwise accuracy |

Table 4 给了 PMP 和 RM 在多个偏好数据集上的 pairwise 准确率：

| 数据集 | PMP | RM |
|---|---|---|
| Qwen Helpful-base | 62.68 | 74.78 |
| Qwen Helpful-online | 61.62 | 69.71 |
| Anthropic Helpful-base | 76.52 | 73.98 |
| Anthropic Helpful-online | 65.43 | 64.57 |
| OpenAI Summ. | 69.60 | 69.99 |
| Stanford SHP | 60.05 | 60.10 |
| OpenAI PRM800K | 70.59 | 70.52 |

这张表的信息量很大。PMP 在 Anthropic Helpful-base 上有 76.52，说明它从大规模比较数据里学到了不错的通用偏好；但在 Qwen 自己的数据上只有 62 左右。微调成 RM 后，Qwen 数据涨到 74.78 / 69.71，Anthropic 数据却掉到 73.98 / 64.57。论文的解读是：PMP 泛化好，RM 在自家数据上提升明显。换句话说，**领域内拟合和跨域泛化是有取舍的**，奖励模型越贴近自己的标注分布，越可能在别人的偏好集上掉点。

### 9.3 PPO

PPO 阶段有四个模型：policy（策略）、value（价值）、reference（参考）、reward（奖励）。流程里有两个不常见的细节：

1. **先只训 value 模型 50 步**，冻结 policy。论文说这样能让 value 模型先适应不同的奖励模型；
2. **每个 query 同时采样两个回答**。论文说内部评测显示这比采一个更有效。

关键超参：

| 项目 | 值 |
|---|---|
| KL 系数 | 0.04 |
| 奖励归一化 | 按 running mean |
| policy / value 学习率 | 1 × 10⁻⁶ / 5 × 10⁻⁶ |
| value loss clip | 0.15 |
| 推理 top-p | 0.9 |

论文还提了一个缓解 alignment tax 的办法：**在 PPO 里加入预训练梯度**。直觉是，RLHF 会把模型往“人类偏好”推，可能损伤预训练学到的知识；把预训练数据的梯度混进来，可以拉住在通用任务上的表现。论文的经验是：

- 对常识、阅读理解这类非代码 / 数学任务，KL 惩罚已经足够抵消 alignment tax；
- 预训练数据的量要显著大于 PPO 数据，否则没效果；
- 系数太大，会阻碍模型对齐奖励；系数太小，只能边际地降低 alignment tax。

这段经验很实在，但论文没有给系数的具体值和消融曲线，也没有给“alignment tax 到底有多大”的量化。

![Qwen 的 SFT 与 RLHF 流水线](images/fig03-alignment.png)

*图 3：ChatML SFT 打底，PMP 和奖励模型学人类偏好，PPO 用四个模型做策略优化；预训练梯度和奖励归一化是两个容易被忽略的稳定化设计。*

## 10 | 对齐评测：自动分数与 300 条中文题

对齐后的模型先在 5 个基准上做自动评测，同时报 0-shot 和 few-shot。Qwen-14B-Chat 的关键数字：

| 基准 | Qwen-14B-Chat | Qwen-7B-Chat |
|---|---|---|
| MMLU（5-shot） | 66.5 | 57.0 |
| C-Eval（5-shot） | 71.7 | 59.3 |
| GSM8K（8-shot） | 59.3 | 54.1 |
| HumanEval（0-shot） | 43.9 | 37.2 |
| BBH（3-shot） | 58.7 | 46.7 |

0-shot 下，Qwen-14B-Chat 的 MMLU 是 64.6、C-Eval 69.8、GSM8K 60.1、BBH 46.9；Qwen-7B-Chat 分别是 55.8、59.7、50.3、39.6；Qwen-1.8B-Chat 是 42.4、50.7、27.8、27.1。论文说 Qwen-14B-Chat 除了 ChatGPT 和 Llama 2-Chat-70B 之外，在所有数据集上都超过其他模型。

但论文自己也不完全信自动榜单。原文说，传统基准很难准确衡量对齐后的聊天模型，所以他们另做了一套人工评测。

人工评测的设计：

- **300 条中文指令**，覆盖知识、语言理解、创意写作、代码、数学；
- 对比 Qwen-Chat-7B（SFT）、Qwen-Chat-14B（SFT）、Qwen-Chat-14B（RLHF）、GPT-3.5、GPT-4；
- 每条指令由 **3 位标注员**按 helpfulness、informativeness、validity 等维度排序；
- 用 win / tie / loss 对 GPT-3.5 统计胜率。

结论是：RLHF 模型明显优于 SFT 模型，整体仍落后 GPT-4。这个结论和 Figure 4 一致。附录给了几个具体案例和 Elo 分，比如：

- “北京大学的前身”：Qwen-14B-Chat（RLHF）Elo 1,090，GPT-4 955；
- “吃葡萄不吐葡萄皮”的拼音：Qwen-14B-Chat（RLHF）1,068，GPT-4 1,040；
- 超市水果笑话：GPT-4 1,144，Qwen-14B-Chat（RLHF）986；
- 正方形分成五个长方形：Qwen-14B-Chat（RLHF）1,139，GPT-4 1,010。

这些案例说明 Qwen 在中文知识、拼音、部分数学题上有人工偏好优势，但在创意写作上仍有差距。但要注意，**附录是挑选过的案例，不是 300 条的平均**；Elo 也只覆盖被展示的题目。300 条、3 个标注员的规模，在统计上不足以支撑“全面超过某模型”的结论，只能说明“在这个小样本上更有偏好”。

## 11 | 工具、代码解释器与 Agent

Qwen-1 在 2023 年比较超前的一点，是把工具调用和 Agent 能力放进了技术报告。论文探索了三个方向：

1. 用 ReAct prompting 调用未见过的工具；
2. 用 Python 代码解释器做数学推理和数据分析；
3. 作为 Hugging Face Agent 调用多模态工具。

训练方法是用 self-instruct：让 Qwen 自己生成 query 和符合 ReAct 格式的输出，再用规则 + 人工过滤噪声，迭代多轮，最终收集约 **2,000 条高质量样本**。这些样本不是单独开一个训练阶段，而是混进通用 SFT 数据里，避免模型为了学 Agent 丢掉通用能力。

### 11.1 ReAct 工具调用

论文建了一个中文的 ReAct 工具调用 benchmark：从最多 5 个候选工具里选正确的，评估工具选择准确率、参数 Rouge-L、误触发率（不需要工具却调用了工具）。训练集里出现过的工具被排除在评测集外，保证是“未见过的工具”。

| 模型 | 工具选择 / 参数 Rouge-L | 误触发 |
|---|---|---|
| GPT-4 | 95 / 90 | 15.0% |
| GPT-3.5 | 85 / 88 | 75.0% |
| Qwen-1.8B-Chat | 92 / 89 | 19.3% |
| Qwen-7B-Chat | 98 / 91 | 7.3% |
| Qwen-14B-Chat | 98 / 93 | 2.4% |

Qwen-14B-Chat 在工具选择和参数上接近或超过 GPT-4，误触发率 2.4% 远低于 GPT-4 的 15.0%。论文自己也说，这个 benchmark 可能偏简单，模型大到一定程度后提升不明显。GPT-3.5 的误触发率 75% 很反常，论文归因于 benchmark 主要是中文，GPT-3.5 在中文工具调用上偏弱，而且它倾向于“无论如何都调一个工具”。

### 11.2 代码解释器

代码解释器 benchmark 分三类：数学题、数据可视化、通用任务。可视化又分 easy（单段代码）和 hard（多段代码，后一段依赖前一段输出）。评估两个指标：生成的代码能不能执行，以及最终答案对不对。数学题看最终数值是否同时出现在执行结果和回答里；可视化用 Qwen-VL 判断生成的图是否满足要求。

可执行率：

| 模型 | 数学 / 可视化 | 通用 / 全部 |
|---|---|---|
| GPT-4 | 91.9 / 85.9 | 82.8 / 86.8 |
| GPT-3.5 | 89.2 / 65.0 | 74.1 / 72.9 |
| Qwen-14B-Chat | 89.2 / 84.1 | 65.5 / 81.7 |
| Qwen-7B-Chat | 82.4 / 64.4 | 67.2 / 70.2 |
| Qwen-1.8B-Chat | 33.8 / 30.1 | 8.6 / 26.8 |

最终正确率：

| 模型 | 数学 / 可视化-难 | 可视化-易 / 全部 |
|---|---|---|
| GPT-4 | 82.8 / 66.7 | 60.8 / 63.8 |
| GPT-3.5 | 47.3 / 33.3 | 55.7 / 44.2 |
| Qwen-14B-Chat | 58.4 / 53.6 | 59.5 / 56.4 |
| Qwen-7B-Chat | 41.9 / 40.5 | 54.4 / 47.2 |
| Qwen-1.8B-Chat | 14.7 / 3.6 | 20.3 / 11.7 |

Qwen-14B-Chat 的可执行率 81.7% 接近 GPT-4 的 86.8%，但最终正确率 56.4% 落后 GPT-4 的 63.8%。这说明“能跑”和“跑对”是两件事。论文还观察到，专门做代码的 Code LLaMA 在这个 benchmark 上不一定比通用模型好，因为任务不只是写代码，还要把数学题抽象成方程、理解自然语言约束、按 ReAct 格式输出。

### 11.3 Hugging Face Agent

Hugging Face Agent 提供一套多模态工具（语音识别、图像生成等），模型要理解自然语言命令、选工具、填参数、执行。论文用了 Hugging Face 的评测集，分 Run Mode 和 Chat Mode：

| 模式 / 模型 | 工具选择 / 工具使用 | 代码正确性 |
|---|---|---|
| Run / GPT-4 | 100 / 100 | 97.4 |
| Run / Qwen-14B-Chat | 93.5 / 94.4 | 87.0 |
| Chat / GPT-4 | 97.9 / 97.9 | 98.5 |
| Chat / Qwen-14B-Chat | 97.9 / 97.9 | 95.5 |

Chat 模式下 Qwen-14B-Chat 已经追平 GPT-4 的工具选择和工具使用，代码正确性 95.5 对 98.5，差距不大。Run 模式下差距更明显一些。

这一节的口径要特别注意：ReAct 和代码解释器都是**自家建的中文 benchmark**，不是社区公认的评测；代码解释器的可视化判定又用 Qwen-VL 当裁判，存在“自己人评自己人”的偏差。这些数字能说明方向，不能当成绝对排名。

## 12 | Code-Qwen：90B token 继续预训练

Code-Qwen 的做法不是从零训练代码模型，而是在 Qwen 基座上继续预训练。论文的理由是：只用代码数据训练会丢掉通用助手能力，所以先有文本 + 代码混训的 Qwen，再用代码数据继续训。

继续预训练配置：

| 项目 | 值 |
|---|---|
| 数据量 | 约 90B token |
| 上下文 | 8,192 |
| 优化器 | AdamW，β₁ = 0.9，β₂ = 0.95，ε = 10⁻⁸ |
| 学习率 | 14B：6 × 10⁻⁵；7B：3 × 10⁻⁵ |
| 调度 | 3% warmup，之后不衰减 |

上下文拉到 8,192 是为了覆盖工具使用、代码解释这类长上下文场景。之后做多阶段 SFT：Code-Qwen-14B-Chat 的学习率 2 × 10⁻⁶，7B 是 1 × 10⁻⁵，cosine 到峰值后保持恒定。

结果：

| 模型 | HumanEval | MBPP |
|---|---|---|
| Code-Qwen-14B | 45.1 | 51.4 |
| Code-Qwen-14B-Chat | 66.4 | 52.4 |
| Code-Qwen-7B | 40.2 | 41.8 |
| Code-Qwen-7B-Chat | 43.3 | 44.2 |
| Qwen-14B-Chat | 43.9 | 46.4 |
| Code LLaMA-34B | 48.8 | 55.0 |
| WizardCoder-Python-34B | 73.2 | 61.2 |
| GPT-4 | 86.6 | - |

Code-Qwen-14B-Chat 的 HumanEval 66.4 是一个亮点：比 Code LLaMA-34B 的 48.8 高，接近 WizardCoder-Python-13B 的 64.0，但仍低于 WizardCoder-34B 的 73.2 和 GPT-4 的 86.6。MBPP 52.4 则不算突出，低于 Code LLaMA-34B 的 55.0 和 WizardCoder-34B 的 61.2。

多语言代码生成用 HumanEvalPack（synthesize）评：

| 模型 | Python / JavaScript / Java | Go / C++ / Rust / 平均 |
|---|---|---|
| Code-Qwen-Chat-14B | 66.4 / 58.5 / 56.1 | 47.6 / 54.2 / 28.7 / 51.9 |
| Code-Qwen-Chat-7B | 43.3 / 41.5 / 49.4 | 29.3 / 32.9 / 20.1 / 36.1 |
| GPT-4 | 86.6 / 82.9 / 81.7 | 72.6 / 78.7 / 67.1 / 78.3 |

14B 在 Python 上不错，但 Rust 只有 28.7，说明多语言代码能力不均衡。论文的结论是：Code-Qwen 明显超过同尺寸的 OctoGeeX、InstructCodeT5+、CodeGeeX2，能和更大的 StarCoder 打，但整体仍落后 GPT-4。

## 13 | Math-Qwen：只做 SFT 的数学专才

Math-Qwen-Chat 的路线比 Code-Qwen 简单：不做继续预训练，直接在 Qwen 基座上做数学指令 SFT。论文的理由是数学 SFT 数据平均长度较短，用 1,024 序列长度就够，训练更快。

训练细节：

| 项目 | 值 |
|---|---|
| 序列长度 | 1,024 |
| 优化器 | AdamW，与通用 SFT 相同 |
| 峰值学习率 | 2 × 10⁻⁵ |
| 训练步数 | 50,000 |
| Loss mask | mask 掉 system 和 user 输入 |

mask 输入的理由很直接：数学题的用户输入大多是题目，模型很容易预测输入格式，而且题目里的条件和数字是随机的，预测它们没有意义。论文说 mask 之后收敛更快。

结果：

| 模型 | GSM8K / MATH | Math401 / Math23K |
|---|---|---|
| Math-Qwen-Chat-14B | 69.8 / 24.2 | 85.0 / 78.4 |
| Math-Qwen-Chat-7B | 62.5 / 17.2 | 80.8 / 75.4 |
| Qwen-14B-Chat | 60.1 / 18.4 | 70.1 / 67.0 |
| GPT-4 | 92.0 / 42.5 | 83.5 / 74.0 |
| GPT-3.5 | 80.8 / 34.1 | 75.1 / 60.0 |
| Minerva-62B | 52.4 / 27.6 | - / - |

几个观察：

- Math-Qwen-Chat-14B 在 GSM8K 上 69.8，比 Qwen-14B-Chat 的 60.1 高近 10 分，说明数学 SFT 有效；
- MATH 只有 24.2，远低于 GPT-4 的 42.5，也低于 Minerva-62B 的 27.6；
- Math401（算术）85.0 超过 GPT-4 的 83.5；
- Math23K（中文小学数学）78.4 超过 GPT-4 的 74.0。

所以 Math-Qwen 的强项是中文数学和算术，弱项是竞赛级 MATH。论文说 Math-Qwen-7B 在 MATH 上超过 Minerva-8B，14B 在 GSM8K 和 MATH 上追赶 Minerva-62B 和 GPT-3.5；这个表述是准确的，但要注意它没有说“超过 GPT-3.5”。

另外，Math-Qwen 只做了 SFT，没有 RL，也没有代码解释器或工具调用。它的上限受 SFT 数据质量和规模限制，和后来用 RL 训数学的路线不是一回事。

![Qwen-1 的能力地图](images/fig04-capability.png)

*图 4：基座越级、Chat 对齐、代码专才、数学专才、工具与 Agent，五条线各有自己的评测口径；格内数字不能跨表直接比较。*

## 14 | 相关工作：Qwen 站在哪些肩膀上

论文用一节回顾了五条线。把它压缩成一张表，能看出 Qwen 的技术选择并不是孤立发明的，而是对当时开源与闭源路线的一次“取长补短”：

| 方向 | 论文引用的代表工作 | Qwen 的选择 |
|---|---|---|
| 大模型 | Transformer、GPT-3、LLaMA、Llama 2 | LLaMA 骨架 + 3T 多语言预训练 |
| 对齐 | InstructGPT、HH-RLHF、DPO、RRHF | SFT + PMP + RM + PPO |
| 工具 / Agent | Toolformer、ReAct、LangChain、HuggingGPT | self-instruct 造 ReAct 数据，混入 SFT |
| 代码 | Codex、StarCoder、CodeGeeX、Code LLaMA | 继续预训练 90B token + 多阶段 SFT |
| 数学 | CoT、self-consistency、Minerva、WizardMath | 数学指令 SFT，不做继续预训练 |

几个细节值得注意。

**对齐这条线**，论文提到了 DPO、RRHF、PRO 等“绕过复杂 RL”的替代方案，但 Qwen-1 仍然选了 PPO。原因论文没明说，从流程看，PPO 能同时用上奖励模型和 KL 约束，更适合在“有用”和“不跑偏”之间做连续调节；代价是四个模型、训练不稳定、调参成本高。后来的 Qwen 版本才逐步引入 DPO 类方法。

**代码这条线**，论文对比了“从零预训练代码模型”和“在通用模型上继续预训练”两条路，明确选后者，理由是保留通用助手能力。这个选择和 Code Llama 的思路一致，但 Qwen 的继续预训练只有 90B token，规模比 StarCoder 的 1T 小得多，靠的是基座已经有 3T 文本 + 代码混训的底子。

**数学这条线**，论文把“数学预训练”和“数学指令微调”分开讨论，认为后者更便宜；Minerva 证明了数学语料预训练有效，WizardMath、GAIRMath-Abel 证明了指令微调有效。Qwen 选了后者，所以 Math-Qwen 只做 SFT，没有继续预训练。这也是它在 MATH 上只有 24.2、落后 GPT-4 的原因之一。

**工具这条线**，论文引用了 Toolformer、ReAct、LangChain、HuggingGPT 等工作，但 Qwen 没有做工具调用的强化学习，也没有做工具检索，只是用 self-instruct 造了约 2,000 条 ReAct 格式数据混进 SFT。这是一个“够用就好”的选择：先让模型会按格式调工具，再靠评测暴露问题。

把这些放在一起看，Qwen-1 的定位很清楚：**它不追求在每个方向上都提出新方法，而是把当时已经被验证的路线组合成一条完整、可交付的流水线。** 这也是为什么这篇报告的价值更多在“工程完整度”，而不是“单点创新”。

## 15 | 讨论：这篇论文的边界与遗留问题

把论文从头到尾读一遍，会发现它是一份“工程报告”，不是“消融论文”。它把每个环节的做法写出来了，但很多关键选择没有给对照实验。下面是我认为读这篇报告时最需要记住的边界。

### 14.1 论文没给的数字

- **数据配比**：3T token 里网页、百科、书籍、代码各占多少，英文中文比例多少，指令数据占多少，都没给；
- **算力**：GPU 型号、卡数、训练时长、并行策略，都没给；
- **训练稳定性**：14B、3T token 的训练有没有 loss spike、怎么恢复，没给；
- **词表精确值**：只说约 152K；
- **安全评测**：只说了标注安全数据，没有给安全 benchmark 或红队结果；
- **许可协议**：论文只说 open-source，没有讨论具体 license。论文之外的公开信息显示，Qwen-1 权重采用的是通义千问许可协议，不是 Apache 2.0；Apache 2.0 是后续版本的选择。

这些缺失不影响论文的核心结论，但会影响复现和成本评估。

### 14.2 评测口径的六个坑

1. **基座和 Chat 不能混**：Qwen-14B 基座 HumanEval 32.3，Chat 43.9，是两个模型；
2. **shot 数要写清**：MBPP 正文写 0-shot，表头写 3-shot；
3. **对照分数来源不同**：基线取官方报告和 OpenCompass 的较高值，不是同一 harness；
4. **中文 benchmark 有主场优势**：C-Eval、CMMLU、AGIEval、Gaokao 对中文原生模型更友好；
5. **人工评测样本小**：300 条中文指令、3 位标注员，只能看方向；
6. **自建 benchmark 有偏差**：ReAct 和代码解释器是自家中文集，代码解释器的可视化判定还用 Qwen-VL 当裁判。

### 14.3 和后来版本的关系

Qwen-1 是起点，不是终点。后面几条线可以对照看：

- Qwen-1.5 把尺寸扩到 0.5B–110B，加入 MoE，开放许可更宽松；
- Qwen-2 把词表扩到 151K、上下文拉到 128K，增加 GQA；
- Qwen2.5 把预训练 token 提到 18T，数学和代码专才（Math / Coder）独立成系列；
- Qwen3 把 token 提到 36T，做“思考 / 非思考”双模式，用强到弱蒸馏训小模型。

这些后续版本解决了不少 Qwen-1 时代的问题：上下文太短、专才模型和通用模型割裂、RLHF 之后的通用能力回退、评测口径不统一。但 Qwen-1 定下的几个方向——中文友好的分词器、多语言预训练、完整 RLHF、工具调用、专才模型——一直延续下来了。

### 14.4 这篇报告真正的贡献

如果只记一件事，我会记这个：**Qwen-1 证明了中文团队可以在 7B / 14B 这个“开发者友好”的尺寸上，把数据、分词器、对齐、工具、专才整条链路做完整，并且用开放权重交付。** 在 2023 年，很多中文模型只发 Chat 权重、不发基座，或者只发评测、不发训练细节；Qwen-1 把基座、Chat、Code、Math 和训练配方一起摆出来，这对后来的中文开源生态影响很大。

它的局限也同样明显：预训练上下文只有 2K、没有 MoE、没有多模态训练细节、评测以中文自建集为主、RLHF 的量化分析不足。读它的时候，既要看到“全”，也要看到“浅”。

## 16 | 结论：Qwen-1 留下了什么

论文的结论写得很克制：Qwen 系列在 14B / 7B / 1.8B 三个尺寸上预训练了数万亿 token，用 SFT 和 RLHF 对齐，在综合基准和人工评测上与开源模型有竞争力，部分指标接近闭源模型；代码和数学专才在各自领域明显优于同尺寸开源模型，但仍落后于专有模型。

把这篇报告放回 2023 年的时间线，它留下了四样东西：

1. **一个中文友好的 152K 词表**：不是简单沿用 LLaMA 的 32K，而是从 cl100k 扩中文、拆数字，把多语言压缩率做上去；
2. **一条完整的对齐流水线**：ChatML SFT → PMP → RM → PPO，连奖励模型的跨域掉点都写出来了；
3. **一套工具与 Agent 的评测**：ReAct、代码解释器、Hugging Face Agent，虽然都是自建集，但把“模型会不会用工具”变成了可量化的表；
4. **一个“基座 + 专才”的产品结构**：Code-Qwen 继续预训练 90B token，Math-Qwen 只做 SFT，两条路线后来分别演化成 Qwen-Coder 和 Qwen-Math 系列。

如果要用一句话总结 Qwen-1：**它不是最强的开源模型，但它是第一份把“中文开源大模型怎么做”讲完整的说明书。** 后面的 Qwen-1.5、Qwen2、Qwen2.5、Qwen3 都在补它的短板；而它定下的“基座 + 对齐 + 专才 + 工具”的框架，一直是 Qwen 系列的主线。

## 参考文献

1. Qwen Team, Alibaba Group. Qwen Technical Report. arXiv:2309.16609, 2023.
2. Hoffmann, J., Borgeaud, S., Mensch, A., et al. Training Compute-Optimal Large Language Models. arXiv:2203.15556, 2022.
3. Touvron, H., Lavril, T., Izacard, G., et al. LLaMA: Open and Efficient Foundation Language Models. arXiv:2302.13971, 2023.
4. Touvron, H., Martin, L., Stone, K., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
5. Brown, T., Mann, B., Ryder, N., et al. Language Models are Few-Shot Learners. NeurIPS, 2020.
6. Ouyang, L., Wu, J., Jiang, X., et al. Training Language Models to Follow Instructions with Human Feedback. NeurIPS, 2022.
7. Christiano, P., Leike, J., Brown, T., et al. Deep Reinforcement Learning from Human Preferences. NeurIPS, 2017.
8. Schulman, J., Wolski, F., Dhariwal, P., et al. Proximal Policy Optimization Algorithms. arXiv:1707.06347, 2017.
9. Bai, Y., Jones, A., Ndousse, K., et al. Training a Helpful and Harmless Assistant with Reinforcement Learning from Human Feedback. arXiv:2204.05862, 2022.
10. Su, J., Lu, Y., Pan, S., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. arXiv:2104.09864, 2021.
11. Su, J. The Magical Effect of the Bias Term: RoPE + Bias = Better Length Extrapolation. 2023.
12. Dao, T., Fu, D. Y., Ermon, S., et al. FlashAttention: Fast and Memory-Efficient Exact Attention with IO-Awareness. NeurIPS, 2022.
13. Shazeer, N. GLU Variants Improve Transformer. arXiv:2002.05202, 2020.
14. Jiang, Z., Gu, J., Zhu, H., et al. Pre-RMSNorm and Pre-CRMSNorm Transformers. arXiv:2305.14858, 2023.
15. bloc97. NTK-Aware Scaled RoPE Allows LLaMA Models to Have Extended Context Size. 2023.
16. Chiang, D., Cholak, P. Overcoming a Theoretical Limitation of Self-Attention. ACL, 2022.
17. Beltagy, I., Peters, M. E., Cohan, A. Longformer: The Long-Document Transformer. arXiv:2004.05150, 2020.
18. Wei, J., Bosma, M., Zhao, V., et al. Finetuned Language Models Are Zero-Shot Learners. ICLR, 2022.
19. Sanh, V., Webson, A., Raffel, C., et al. Multitask Prompted Training Enables Zero-Shot Task Generalization. arXiv:2110.08207, 2021.
20. Wang, Y., Kordi, Y., Mishra, S., et al. Self-Instruct: Aligning Language Models with Self-Generated Instructions. ACL, 2023.
21. Yao, S., Zhao, J., Yu, D., et al. ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629, 2022.
22. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
23. Austin, J., Odena, A., Nye, M., et al. Program Synthesis with Large Language Models. arXiv:2108.07732, 2021.
24. Muennighoff, N., Liu, Q., Zebaze, A., et al. OctoPack: Instruction Tuning Code Large Language Models. arXiv:2308.07124, 2023.
25. Rozière, B., Gehring, J., Gloeckle, F., et al. Code Llama: Open Foundation Models for Code. arXiv:2308.12950, 2023.
26. Cobbe, K., Kosaraju, V., Bavarian, M., et al. Training Verifiers to Solve Math Word Problems. arXiv:2110.14168, 2021.
27. Hendrycks, D., Burns, C., Kadavath, S., et al. Measuring Mathematical Problem Solving with the MATH Dataset. arXiv:2103.03874, 2021.
28. Lewkowycz, A., Andreassen, A., Dohan, D., et al. Solving Quantitative Reasoning Problems with Language Models. 2022.
29. Huang, Y., Bai, Y., Zhu, Z., et al. C-Eval: A Multi-Level Multi-Discipline Chinese Evaluation Suite for Foundation Models. arXiv:2305.08322, 2023.
30. Hendrycks, D., Burns, C., Basart, S., et al. Measuring Massive Multitask Language Understanding. arXiv:2009.03300, 2020.
31. Suzgun, M., Scales, N., Schärli, N., et al. Challenging BIG-Bench Tasks and Whether Chain-of-Thought Can Solve Them. arXiv:2210.09261, 2022.
32. Bai, J., Bai, S., Yang, S., et al. Qwen-VL: A Versatile Vision-Language Model for Understanding, Localization, Text Reading, and Beyond. arXiv:2308.12966, 2023.
