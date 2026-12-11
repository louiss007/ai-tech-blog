# OLMoE 论文精读：7B 参数只激活 1.3B，把 MoE 的设计账摊开

> 逐节拆解 Muennighoff、Soldaini、Groeneveld 等《OLMoE: Open Mixture-of-Experts Language Models》（ICLR 2025；arXiv:2409.02060v2）
>
> 适合读者：知道 MoE 的 top-k 路由，但想知道“总参数和激活参数怎么配”“专家该多细”“共享专家要不要”“上采样值不值”“负载均衡损失到底在买什么”的人

2024 年 9 月，AI2 发布 OLMoE。它不是第一个 MoE，也不是第一个开源 MoE；它特别的地方在于：把一个 1B 级 MoE 的设计选择逐项做了对照实验，然后把权重、数据、代码、训练日志和 244 个中间检查点一起开放。

在它之前，“开放”的 MoE 大多只开放权重：Mixtral、DBRX、DeepSeekMoE 都是如此。OpenMoE 开放了数据、代码和 6 个检查点，但没有训练日志，性能也很差，MMLU 只有 27.4。OLMoE 想证明的是：开放和好用可以不冲突。

这篇精读不按“摘要—方法—实验”的顺序走，而是按三本账展开：

- **参数账**：6.9B 总参数、1.3B 激活，钱花在哪些组件上；
- **计算账**：约 3× 的 token / FLOP 节省，为什么落到墙钟只剩约 2×；
- **证据账**：粒度、共享专家、路由、上采样、辅助损失，每一项的证据强度到哪里。

## 00 | 论文速览

| 项目 | 内容 |
|---|---|
| 论文 | OLMoE: Open Mixture-of-Experts Language Models |
| 作者 | Niklas Muennighoff、Luca Soldaini、Dirk Groeneveld、Kyle Lo、Jacob Morrison、Sewon Min、Weijia Shi 等 24 人 |
| 机构 | Allen Institute for AI、Contextual AI、华盛顿大学、普林斯顿大学 |
| 发表 | ICLR 2025；arXiv:2409.02060v2，2025 年 3 月 |
| 问题 | 主流 MoE 只开放权重，训练数据、代码、配方不公开；MoE 的关键设计选择缺少受控的公开证据 |
| 方法 | 6.9B 总参数 / 1.3B 激活；64 个专家、每 token 选 8 个；dropless token-choice；5.1T token；逐项消融 |
| 实验 | MoE vs 稠密、专家粒度、共享专家、EC vs TC、稀疏上采样、负载均衡损失、z-loss、初始化、RMSNorm、QK-Norm、AdamW eps、数据混合 |
| 关键词 | 混合专家、细粒度专家、dropless、负载均衡、稀疏上采样、路由分析 |

把论文压成一句话：

**OLMoE 的贡献不是新路由，而是把 1B 级 MoE 的设计选择逐项做对照，再把权重、数据、代码、日志和 244 个检查点全部开放。**

三个关键数字：

- **6.9B / 1.3B**：总参数 / 每 token 激活参数。前向计算接近 1B 稠密模型，显存占用接近 7B 稠密模型；
- **5.1T**：预训练 token 数；唯一 token 是 4.06T，训练 1.3 个 epoch，最后 100B 做退火，合计 5.133T；
- **64 / 8**：每层 64 个专家，每 token 激活 8 个；每个专家 FFN 只有 1,024 维，组合数是 4.4B 量级。

先提醒四个口径：

- **“1B-7B”是四舍五入的标签，不是精确值。** 激活参数是 1.3B，总参数是 6.9B；名字里的 1B 对齐 OLMo-1B，7B 对齐 OLMo-7B；
- **“3×”是 token / FLOP 账，“2×”是墙钟账。** 两者不是同一个东西，后文会拆开；
- **“超过 Llama2-13B-Chat 和 DeepSeekMoE-16B”是适配后、在选定基准上的说法，不是全面能力结论。** 正文表 5 里，DeepSeek-3B-16B 的适配后平均分是 57.0，OLMoE 是 57.7；Llama2-13B-Chat 不在表 5 里；
- **“完全开放”也有边界。** 数据是 ODC-By 许可，代码是 Apache 2.0，但数据本身仍受原始来源条款约束；“开放”不等于“可任意商用”。

## 01 | 问题：MoE 的账，为什么需要一篇“实验报告”

稠密 Transformer 的 FFN 对每个 token 都激活全部参数。MoE 把 FFN 复制成多个专家，只让路由器选中的少数专家参与计算：

```text
MoE(x) =
  Σ_{i∈Top-k(r(x))}
  softmax(r(x))_i · E_i(x)
```

这里有两套参数：

- **总参数**：所有专家、注意力、词嵌入加起来，决定模型容量和显存；
- **激活参数**：每个 token 实际经过的参数，决定前向 FLOPs 和大部分推理成本。

MoE 的吸引力就在这两套参数的差价：用更大的总参数存知识，用更小的激活参数做计算。但差价不是免费的，它带来一串设计问题：

- 总参数和激活参数怎么配？1B 激活配 7B 总参数，还是配 14B、16B？
- 专家该多细？8 个大专家，还是 64 个小专家？
- 要不要一个永远激活的共享专家？
- 路由用 token 选专家，还是专家选 token？要不要丢 token？
- 从稠密检查点上采样（sparse upcycling），还是从头训练？
- 负载均衡损失、router z-loss 各自买到了什么，代价是什么？

这些问题在闭源 MoE 的报告里大多没有答案。论文 Figure 1 把“开放程度”拆成五项：模型权重、训练数据、代码、日志、中间检查点。Grok、Mixtral、DBRX、DeepSeekV2 等只开放权重；OpenMoE 开放了数据、代码和 6 个检查点，但没有日志，性能也明显落后；OLMoE 五项全开，244 个检查点。

所以这篇论文的定位不是“提出一个新算法”，而是“把 MoE 的设计空间做成一本可复现的实验账本”。它的方法有三个特征：

- **一次只改一个变量**，尽量隔离混杂因素；
- **大多在 130B token 内看信号**，用 MMLU Var 这种更早出信号的评测做早期判断；
- **实验之间不可直接比较**。论文明确写：“Models are not comparable across different experiments, as we vary the base model to incorporate successful findings.” 也就是说，后面的实验用的是吸收了前面成功经验的基座，不是同一张白纸。

这也意味着，读这篇论文时不能把不同小节的数字拼成一张排行榜。它的价值在于“每个选择相对它自己的基线往哪边动”，而不是“所有配置在同一张表上排名”。

## 02 | 模型：6.9B 总参数，1.3B 激活

### 架构配置

模型架构是 decoder-only Transformer，配置如下：

| 组件 | 设置 | 说明 |
|---|---|---|
| 层数 | 16 | 与 OLMo-1B 对齐 |
| 隐藏维 | 2,048 | 与 OLMo-1B 对齐 |
| 注意力头 | 16 | 多头注意力 |
| FFN 维度 | 1,024 / 专家 | 稠密 OLMo-1B 是 8,192 |
| 专家数 | 64 / 层 | 细粒度专家 |
| 激活专家 | 8 / token | top-8 路由 |
| 路由 | dropless token-choice | 不设容量因子，不丢 token |
| 归一化 | RMSNorm | 参数化，参与 weight decay |
| QK-Norm | 有 | 对 query / key 做归一化 |
| 位置编码 | RoPE | θ = 10,000 |
| 词表 | 50,304 | 与 OLMo 一致 |
| 序列长度 | 4,096 | 预训练与 SFT 都按此截断 |
| 总参数 / 激活 | 6.9B / 1.3B | 名字写作 1B-7B |

### 参数账：钱花在哪

按配置可以把手算的账对一遍（四舍五入）：

```text
单个专家 FFN：
  3 × 2048 × 1024 ≈ 6.29M
总参数：64 × 16 × 6.29M ≈ 6.44B
激活：  8 × 16 × 6.29M ≈ 0.805B
注意力 4×2048²×16 ≈ 0.268B
词嵌入 2×50,304×2048 ≈ 0.206B
总参数 ≈ 6.91B；激活 ≈ 1.28B
```

三个结论：

- **总参数的 93% 在专家里**。6.44B / 6.91B，这是 MoE 容量的主要来源；
- **激活参数里专家只占 63%**。0.805B / 1.28B，其余是注意力和词嵌入，这部分每个 token 都要付；
- **路由器本身几乎不占参数**。每层 2,048 × 64 ≈ 131K，16 层约 2.1M，可以忽略。

这也解释了“1B 激活”的能力上限：每 token 只有 1.28B 参数参与计算，和 1B 稠密模型同一量级；它的优势来自“每个 token 走不同的 8 个专家”，而不是“每 token 有 7B 计算”。

![参数账：总参数与激活参数](images/fig01-parameter-ledger.png)

*图 1：左边是一层 FFN 的两种花法：一个大 FFN，或 64 个小专家里每 token 走 8 个；右边是参数构成。总参数 93% 在专家里，但激活参数只有 63% 花在专家上。*

### dropless：不设容量，不丢 token

GShard、Switch 这类 token-choice MoE 通常设一个专家容量：

```text
C = (n / e) × capacity_factor
```

超过容量的 token 会被丢掉，这一层只走残差。OLMoE 采用 dropless 方案：不设容量因子，每个 token 固定选 8 个专家，所有 token 都被处理。负载均衡完全交给辅助损失，而不是靠容量硬卡。

代价是：如果一个 batch 里所有 token 都挤向少数专家，这些专家会变成计算瓶颈，step latency 被最忙的专家拖慢；训练吞吐会波动。论文的负载均衡损失就是为这个代价买的保险。

### 训练目标

最终损失是三项相加：

```text
L = L_CE + α · L_LB + β · L_RZ
α = 0.01（负载均衡损失）
β = 0.001（router z-loss）
```

负载均衡损失沿用 Shazeer 的形式：

```text
L_LB = N_E · Σ_i f_i · P_i
f_i = 派给专家 i 的 token 比例
P_i = 专家的路由概率质量
```

router z-loss 惩罚路由器 logits 过大，目的是数值稳定：

```text
L_RZ = (1/B) ·
  Σ_b ( log Σ_j exp(x_j) )²
```

这两项都不是免费的：负载均衡损失会把 token 往“均匀”推，可能削弱专家专业化；z-loss 会降低约 2% 吞吐。论文分别做了消融，后面第 05、07 节展开。

### 数据：DCLM 占 95%

预训练数据叫 OLMoE-Mix，由 DCLM-Baseline 和 Dolma 1.7 的若干子集混合而成：

| 来源 | 类型 | token（B） | 占比 |
|---|---|---|---|
| DCLM-Baseline | 网页 | 3,860 | 95.1% |
| StarCoder | 代码 | 101 | 2.5% |
| peS2o | STEM 论文 | 57.2 | 1.4% |
| arXiv | STEM 论文 | 21.1 | 0.52% |
| OpenWebMath | 数学网页 | 12.7 | 0.31% |
| Algebraic Stack | 数学证明代码 | 12.6 | 0.31% |
| Wikipedia & Wikibooks | 百科 | 3.69 | 0.09% |
| 合计 | — | 4,060 | 100% |

几个细节：

- 上表是 **GPT-NeoX tokenizer 计数**，唯一 token 约 4.06T；训练 1.3 个 epoch，实际消耗 5.033T，再加 100B 退火，合计 5.133T。摘要里的“5 trillion”是四舍五入；
- 所有来源都过滤“连续重复 n-gram”：只要文档里出现 32 次及以上重复的 1–13 词片段，就整篇删掉；
- StarCoder 额外过滤：GitHub 仓库少于 2 星、最常见词占比超过 30%、前两词占比超过 50% 的文档都删；
- 退火阶段（最后 100B）先重新打乱整个数据集，再把学习率线性降到 0。

两处小对不上，读表时要注意：

- **分项相加约 4,068B，论文合计写 4,060B**。差异来自四舍五入和统计口径，不影响“DCLM 占 95%”的结论；
- **4.06T × 1.3 ≈ 5.28T，但论文计费是 5.033T**。论文的“1.3 epoch”是近似说法，不同来源的采样权重并不完全一致，不能把两个数直接相乘。

![OLMoE-Mix 数据构成](images/fig02-data-mix.png)

*图 2：DCLM-Baseline 一家占 95.1%；代码、论文、数学、百科加起来不到 5%。唯一 token 4.06T，训练 1.3 个 epoch 后消耗 5.033T，再加 100B 退火。*

### 适配：SFT + DPO

指令模型 OLMoE-1B-7B-Instruct 走标准两段式。SFT 数据共 608,012 条，来自 Tulu 2 SFT（326,154）、No Robots（9,500）、CodeFeedback（156,526）、MetaMathQA（98,750）和 Daring Anteater 子集（17,082）。

| 阶段 | 数据 | 规模 | 关键超参 |
|---|---|---|---|
| SFT | Tulu 2 SFT 等 5 个来源 | 60.8 万条 | 2 epoch，LR 2e-5，batch 128 |
| DPO | UltraFeedback 二值化，过滤 TruthfulQA 污染 | 6.08 万条 | 3 epoch，LR 5e-7，β = 0.1 |

SFT 和 DPO 都在 32 张 H100 上完成，分别约 33 小时和 14 小时。预训练则是 256 张 H100 约 10 天。

### 开放了什么

- 权重：Hugging Face 上的 OLMoE-1B-7B-0924 与 Instruct；
- 数据：OLMoE-mix-0924；
- 代码：github.com/allenai/OLMoE；
- 日志：Weights & Biases 报告；
- 检查点：每 5,000 步一个，共 244 个。

这五项合起来，才让第 09 节的路由分析可以被别人复现和质疑。

## 03 | 计算账：3× 的 token 节省，为什么只剩 2× 墙钟

### 受控实验

论文搭了一个尽量干净的对照：

- 稠密模型：1.3B 参数，FFN 8,192；
- MoE：1.3B 激活、6.9B 总参数，64 个专家，FFN 1,024，每 token 选 8 个；
- 两者激活参数相同，训练配置相同，各跑 130B token，128 张 H100。

结果分两层：

- **token / FLOP 账**：MoE 用约 1/3 的 token 达到稠密模型的最终 loss。因为两者激活参数相同，token 数近似等价于 FLOPs，所以也可以说约 3× 的 FLOP 节省；
- **墙钟账**：MoE 每秒每卡处理 23,600 token，稠密模型是 37,500 token；MoE 的吞吐只有稠密的 63%。算上“少用 3× token”，最终训练时间约快 2×，不是 3×。

为什么会有这个差？三个系统原因：

- **显存**：7B 总参数要存下来，优化器状态、梯度、激活都更占显存，能开的 batch 更小；
- **通信**：专家分布在不同设备上，dispatch / combine 要做 AllToAll，跨节点走 InfiniBand；
- **GEMM 形状**：每个专家一次只处理 batch 里的一部分 token，矩阵乘更小、更碎，GPU 利用率不如一个大 FFN。

论文的说法是：由于 MoE 的显存开销，它在墙钟上只快约 2×（原文“only ∼2× faster”），并认为系统优化有可能把墙钟推向 3×，但留给未来工作。

### 这笔账怎么用

- 如果你比较的是**训练成本**，2× 是更诚实的数字；3× 是算法上限，不是当前系统的实际收益；
- 如果你比较的是**推理成本**，看的是激活参数和显存：OLMoE 的前向计算接近 1B 稠密模型，但显存要放下 6.9B 权重；
- 如果换集群、换互联、换 batch 大小，2× 会变。论文只给了它自己 128 张 H100 的结果。

![3× token 账与 2× 墙钟账](images/fig03-three-vs-two.png)

*图 3：左图按 token 看，MoE 约用 1/3 的 token 达到同一 loss；右图按墙钟看，由于吞吐只有稠密的 63%，实际只快约 2×。曲线是按论文数字重绘的示意。*

## 04 | 专家粒度与共享专家：组合数决定上限

### 粒度：从 8 到 32 再到 64

细粒度专家的逻辑很直接：在总参数和激活参数不变的前提下，把每个专家做小、把数量做多，路由器可选的组合就变多。

| 配置 | 激活 / 总数 | 每层组合数 | 相对 8 专家 | 选择 |
|---|---|---|---|---|
| 8 个大专家 | 1 / 8 | 8 | 基线 | — |
| 32 个中专家 | 4 / 32 | 35,960 | HellaSwag / MMLU Var 约 +10% | 中间候选 |
| 64 个小专家 | 8 / 64 | ≈4.43B | 再 +1–2% | 采用 |

论文的观察：

- 8 → 32 的增益最大，约 10%；
- 32 → 64 的增益只有 1–2%，出现明显的边际递减；64 个专家的组合数是 C(64,8) = 4,426,165,368，约 4.43B；
- 按 Krajewski 等人的细粒度 scaling law，在 3×10²² FLOPs 预算下，最优专家数约 256（G = 32）；但那个预测针对 compute-optimal 训练，OLMoE 要训 5T token，远超 1B 模型的常规最优 token 数，所以预测不一定外推得到；
- 综合吞吐、显存和收益，最终选 64。

这里有一个容易被忽略的点：**组合数是上界，不是实际使用数**。4.4B 种组合只是“路由器可以选”，负载均衡损失又会把使用频率往均匀推，实际路由分布是否真的用到了这么多组合，论文没有给出组合利用率。第 09 节的分析只说明专家有专业化，不说明组合被充分利用。

### 共享专家：这次没有买单

DeepSeekMoE 提出共享专家：一个专家永远激活，负责存通用知识；其余路由专家专注细分知识，减少冗余。OLMoE 做了对照：

| 配置 | 激活 / 总数 | 每层组合数 | 结果 |
|---|---|---|---|
| 32 个路由专家 | 4 / 32 | 35,960 | 基线 |
| 31 个路由 + 1 个共享 | 3 路由 + 1 共享 / 32 | 4,495 | 性能相近，略差 |

论文的解释是：共享专家拿掉了一个路由专家，组合数从 35,960 降到 4,495，少了约 90% 的组合；这抵消了“隔离通用知识”的好处。换句话说，在这个规模和数据预算下，**灵活性比“专用一个专家存通用知识”更值钱**。

但论文没有把话说死：

- 它仍然认为“有些专家被更频繁地激活，甚至永远激活”可能有价值；
- 问题在于当前的负载均衡损失强制每个专家使用频率接近，模型没法自己学出“某些专家常开”；
- 未来可以尝试去掉负载均衡损失，让专家使用频率自由分化。

所以这不是对 DeepSeekMoE 的否定，而是“在 1B 激活、5T token、带 LBL 的设定下，共享专家没有带来增益”。换规模、换数据、换均衡策略，结论可能变。

## 05 | 路由与辅助损失：token-choice 赢在哪，代价是什么

### EC vs TC

Expert Choice（EC）让每个专家从整个 batch 里挑固定数量的 token，负载均衡由构造保证；Token Choice（TC）让每个 token 挑固定数量的专家，负载均衡靠辅助损失。

论文的对照设置：

- 每 2 层放一个 8 专家 MoE；
- TC：每 token 选 2 个专家；
- EC：容量因子 2，即每个专家选 2n/e 个 token；
- 两者激活参数相同。

结果：

| 路由 | 每 token 专家数 | 吞吐（token/s/设备） | 下游表现 |
|---|---|---|---|
| TC top-2 + LBL | 2 | 24,400 | 在所有任务上更好 |
| EC 容量因子 2 | 可变，平均 2 | 29,400 | 更差 |

EC 的训练吞吐高约 20%，但下游全面落后。论文给出三个原因：

- **dropless TC 已经不丢 token**。EC 的主要卖点是“构造均衡、避免溢出”，但 OLMoE 的 TC 本来就不设容量、不丢 token，EC 的优势被削掉了一大半；
- **EC 可能丢 token**。专家只挑自己最想要的 k 个，没被任何专家选中的 token 这一层只走残差；文本 token 不像图像 patch 那样可以随便丢；
- **EC 依赖整个 batch**。自回归生成一次只来一个 token，没法做全局 top-k；TC 没有这个问题。

这和 Expert Choice 论文的结论看起来矛盾，其实是基线不同：Expert Choice 对比的是带容量、会丢 token 的 GShard top-2；OLMoE 对比的是 dropless + LBL 的 TC。**同一个算法，在不同基线下会得出不同结论。**

### 负载均衡损失：没有它，第一层会塌

论文做了一个很直观的对照：不用 LBL，只训练 10B token，看第一层 8 个专家各自分到多少 token。

- 训练初期，几乎所有 token 都分给第 6 个专家；
- 之后慢慢有一部分 token 分给第 1 个专家；
- 其余 6 个专家几乎没有 token，成了“dead weights”：占着显存，但不参与计算。

加上 LBL 后，8 个专家的使用率被拉平，训练 loss 和验证 loss 都更好。论文因此沿用 0.01 的权重，没有调。

代价也在：LBL 强制每个专家使用频率接近，这可能压制“某些专家专攻某些领域”的自然分工。论文在分析里确实看到了领域和词表专业化，但也承认 LBL 是一个约束，去掉它是未来方向。

### router z-loss：2% 吞吐换稳定

z-loss 惩罚路由器 logits 过大，防止 softmax 溢出和数值不稳。论文的消融显示：

- 加上 z-loss 后，训练 loss、验证 loss、下游指标都略好，loss spike 更少；
- 代价是约 2% 的训练吞吐；
- 权重 0.001，没有调。

另外，论文试过把 LBL 的计算精度从 BF16 提到 FP32，没有发现明显稳定性收益，所以保持 BF16。

### 这三项一起买到了什么

- **dropless**：不丢 token，但需要 LBL 防止专家塌缩；
- **LBL**：把使用率拉平，但压制自由分工；
- **z-loss**：稳定路由器，但付 2% 吞吐。

三者是一个互相牵制的组合。OLMoE 的选择是“稳定优先”：宁可牺牲一点专业化空间，也要保证训练不塌、不炸。这个选择在 1B 激活、5T token 的规模上成立，不代表在所有规模上都最优。

## 06 | 稀疏上采样：省钱的账，这次为什么不划算

稀疏上采样（sparse upcycling）的做法是：

1. 取一个训练好的稠密模型；
2. 把它的 MLP 复制成多个专家，组成 MoE 层；
3. 新初始化一个路由器；
4. 继续预训练，让克隆出来的专家逐渐分化。

Komatsuzaki 等人的结论是：上采样模型相对从头训练的 MoE，性能优势可以维持到原稠密检查点计算预算的 120%。也就是说，如果你上采样一个在 2T token 上训好的 1.3B 模型，上采样模型只需要再训 400B；而从头训练的 MoE 要到 2.4T token 才追得上。按“项目新增算力”算，上采样相当于省下约 2T token。

OLMoE 复现了这条路径，但结论不同：

| 方案 | 追上时间 | 相对原稠密预算 | 备注 |
|---|---|---|---|
| 上采样 OLMo-1B（2T 检查点） | — | — | 8 专家，2 激活，再训 610B |
| 从头训练 MoE | 约 500B 追上，约 600B 反超 | 约 25% | 相同配置，TC、decoder-only |

论文的结论是：从头训练只需要原稠密模型 25% 的计算预算就能追上，而不是 120%。差异来自四个混杂因素：

- **路由不同**：Komatsuzaki 用 expert choice，OLMoE 用 token choice；
- **模型类型不同**：前者主要是 encoder-decoder，后者是 decoder-only；
- **稠密检查点已经过训练**：OLMo-1B 在 2T token 上训练，对 1B 模型来说已经显著 over-trained，参数处在比较优的区间，上采样后可探索的空间小；
- **上采样继承超参**：OLMo-1B 没有 QK-Norm、没有截断正态初始化，这些在 OLMoE 的实验里都会影响稳定性；上采样没法改原始权重的初始化。

论文还试了给上采样权重加噪声（随机替换 50% 的 MLP 为 N(0, 0.02)），没有变得更好；训练到 700B 时，无噪声版本仍略好。

所以“上采样值不值”取决于你的预算：

- 如果计算预算很小、只想快速得到一个 MoE，上采样仍然有意义；
- 如果你本来就打算长期训练（比如 5T token），从头训练更容易摆脱稠密模型的超参约束，最终也可能更好。

这和 Sparse Upcycling 原论文的“约 50% 沉没成本”不矛盾：那篇算的是“上采样相对从头训练省多少”，这里算的是“从头训练多久追上上采样”，基线和模型类型都不同。

![四个设计选择的证据卡](images/fig04-decision-map.png)

*图 4：粒度、共享专家、路由、上采样四个选择，各自的选择、证据和代价。结论都绑定在 1.3B 激活、5T token、dropless + LBL 这个设定上。*

## 07 | 稳定性：六个细节，各自买了什么

OLMoE 的很多收益不是来自 MoE 结构，而是来自训练稳定性。论文逐项做了对照：

| 选择 | 证据 | 代价 |
|---|---|---|
| 截断正态初始化 | 普通正态在约 450B token 时开始发散；截断正态更稳 | 无 |
| RMSNorm | 比非参数 LayerNorm 更好，梯度尖峰更少 | 吞吐 -15% |
| 所有参数 weight decay | 包括 RMSNorm 和词嵌入，略好 | 无 |
| QK-Norm | 稳定注意力 logits，略好 | 吞吐 -10% |
| AdamW eps = 1e-8 | 比 OLMo 的 1e-5 明显更好，且稳定 | 无 |
| OLMoE-Mix 数据 | 比 Dolma 1.7 全面更好，尤其 MMLU | 无 |

几个值得展开的点：

- **初始化的差异要到 450B token 才显现**。普通正态初始化在前 400B 看起来正常，之后开始发散；这说明预训练消融不能只看前 100B，很多结论需要长跑才能验证；
- **RMSNorm 和 QK-Norm 都是用吞吐换稳定**。RMSNorm 慢 15%，QK-Norm 慢 10%，但对 5T token 的长跑来说，稳定比吞吐更重要；
- **weight decay 的范围**。常见做法是排除 LayerNorm 和 embedding，OLMoE 试了全部 decay，发现略好，于是全用；
- **数据混合**。OLMoE-Mix 比 Dolma 1.7 在训练 loss、HellaSwag、MMLU Var、ARC-Challenge 上都更好，尤其是 MMLU；额外加 Reddit 或 FLAN 没有稳定增益，所以没加。

这一节也暴露了论文的证据边界：

- 论文没有报告**误差棒**；从描述看，每个配置基本只跑一次；
- 一次只改一个变量，但变量之间可能有交互，论文自己说“we cannot guarantee the correctness of each of our hyperparameter choices”；
- 不同实验的基座不同，不能横向拼表；
- 130B token 内看到的差异，不一定在 5T token 后仍然成立。

## 08 | 结果：1B 激活的价位，7B 总参数的显存

### 预训练后

论文用 OLMES 标准做 5-shot 评测。挑几个关键模型：

| 模型 | 激活 | MMLU | HS | ARC | WG |
|---|---|---|---|---|---|
| OLMoE | 1.3B | 54.1 | 80.0 | 62.1 | 70.2 |
| OLMo-7B | 6.9B | 54.9 | 80.5 | 68.0 | 73.2 |
| Llama2-7B | 6.7B | 46.2 | 78.9 | 54.2 | 71.7 |
| Llama3.1-8B | 8.0B | 66.9 | 81.6 | 79.5 | 76.6 |
| Qwen1.5-3B | 2.7B | 62.4 | 80.0 | 77.4 | 72.3 |
| DCLM-1B | 1.4B | 48.5 | 75.1 | 57.6 | 68.1 |
| Llama3.2-1B | 1.2B | 38.2 | 67.3 | 43.5 | 62.5 |

*注：HS = HellaSwag，WG = WinoGrande，ARC = ARC-Challenge；均为 OLMES 5-shot。*

怎么读这张表：

- **在 ≤2B 激活区间，OLMoE 是最好的**。MMLU 54.1，比 DCLM-1B 高 5.6，比 Llama3.2-1B 高 15.9；
- **它大致追平 OLMo-7B，但没全面超过**。MMLU 54.1 vs 54.9，HellaSwag 80.0 vs 80.5，ARC-C 62.1 vs 68.0，WinoGrande 70.2 vs 73.2；论文的说法是“matches or outperforms OLMo-7B at the end of training despite using less than half as many FLOPs”，指的是整体趋势，不是每个任务都赢；
- **它超过 Llama2-7B 的 MMLU 和 ARC-C，但 WinoGrande 略低**；
- **它明显落后 Llama3.1-8B 和 Qwen1.5-3B-14B**。这两个模型的激活参数更多（8.0B、2.7B），训练数据也不同；论文自己把 Qwen1.5-3B-14B 列为“预算更高时更强”的选项。

OLMES 平均分（Table 12）更能说明整体位置：OLMoE 71.1，OLMo-7B 75.6，Llama2-7B 69.0，DCLM-1B 67.8，JetMoE 72.5，DeepSeek-3B-16B 68.8，Qwen1.5-3B-14B 78.6。OLMoE 在 1B 激活档领先，但离 7–9B 稠密模型还有距离。

![MMLU 与激活参数](images/fig05-mmlu-active.png)

*图 5：横轴是激活参数，纵轴是 MMLU 5-shot。OLMoE 在 ≤2B 激活区间最高；它追平 OLMo-7B 的总量级，但落后 Llama3.1-8B 和 Qwen1.5-3B-14B。*

### 适配后

| 阶段 | MMLU | GSM8K | HumanEval | AlpacaEval | 平均 |
|---|---|---|---|---|---|
| 预训练 | 49.8 | 3.0 | 22.4 | — | — |
| + SFT | 51.4 | 40.5 | 51.6 | 69.2 | 54.0 |
| + DPO | 51.9 | 45.5 | 54.8 | 84.0 | 57.7 |

几个口径：

- **GSM8K 从 3.0 跳到 40.5，不是预训练数学能力的体现**。SFT 数据里专门加了 MetaMathQA 和代码数据，论文说这是为了补预训练里数学数据偏少；
- **AlpacaEval 84.0 是 DPO 后的胜率**，不是长度控制版本；论文选它是因为污染概率较低；
- **平均分 57.7 略高于 Qwen1.5-3B-14B Chat 的 57.3 和 DeepSeek-3B-16B Chat 的 57.0**，但三个模型的适配数据、评测子集不同，不能当成严格同条件对比；
- **摘要里的“超过 Llama2-13B-Chat”** 在正文表 5 里没有对应行，属于摘要/引言层面的概括；能核到的是 AlpacaEval 84.0 和 MMLU 51.9 等单点。

### 0125 版本

2025 年 1 月，AI2 发布了 OLMoE-1B-7B-0125：

- 用 Dolmino 高质量混合数据做退火；
- OLMES 平均分从 71.1 提到 72.7，MMLU 从 54.1 提到 56.3；
- 适配改用 Tulu 3 配方（SFT + DPO + RLVR），在 Tulu 评测体系下平均分从 39.8 提到 49.8。

至少 0125 版的提升说明：数据和退火仍然能带来明显增益，MoE 结构不是唯一变量。读 0924 版的数字时，要记住它后来又被 0125 版刷新了。

## 09 | 路由分析：饱和、共激活、领域与词表专业化

OLMoE 开放了 244 个检查点，才能做这一节的分析。论文定义了四个指标。

### 路由饱和

路由饱和衡量的是：中间检查点和最终检查点，对同一个 token 是否选出同一组专家。

```text
Saturation(t) =
  (1/N) · Σ_i
  |E_i(t) ∩ E_i(T)| / k
```

- N 是 token 数，k 是每 token 激活的专家数；
- 100% 表示中间检查点的路由和最终检查点完全一致；
- 随机路由的基线：k=1 时 1/64 = 1.6%，k=8 时 8/64 = 12.5%。

在 C4 验证集的 0.5% 上测：

- 预训练 1%（5,000 步，约 20B token）时，top-8 路由已有约 60% 饱和；
- 40% 时，饱和率约 80%；
- top-1 路由饱和得更慢；
- 后面的层饱和得更早，第 0 层是明显的异常值，饱和得最慢。

这可能解释了 DeepSeekMoE 为什么不在第一层放 MoE：第一层路由变化快，容易导致负载忽高忽低，均衡更难收敛。OLMoE 没有照做，但分析结果支持这个设计。

### 专家共激活

共激活衡量两个专家同时被选中的比例：

```text
Co-activation(E_i, E_j) =
  N_{E_i,E_j} / N_{E_i}
```

- 100% 表示只要 i 被激活，j 一定也被激活；
- 0% 表示从不同时出现。

论文在 C4 上看到：同一层内没有很强的共激活，只有少数 2–3 个专家的小组；第 7、15 层的模式相似。第 48 和第 23 号专家共激活约 60%，它们都偏向连接词（Then、Therefore、So）。

这对系统有直接含义：共激活高的专家可以放在同一张卡上，减少 AllToAll；共激活低说明专家冗余少，不能随便合并。

### 领域专业化

领域专业化衡量某个领域的 token 有多大比例被路由到某个专家：

```text
DomainSpec(E_i, D) = N_{E_i,D} / N_D
```

- arXiv 的分布很特殊：第 0 层第 0 号专家对 arXiv 接近 100% 专业；
- GitHub 和 arXiv 在第 7 层经常激活同一批专家；
- C4 这种混合网页数据则比较均衡，说明负载均衡损失在“通用数据”上按预期工作；
- Mixtral-8x7B 在同样分析下几乎没有领域专业化，各专家都接近均匀基线（2/8 = 25%）。

论文的假设是：Mixtral 从 Mistral 稠密模型上采样而来，所有专家从同一个局部最优出发，限制了分化；这也和第 06 节“从头训练最终反超上采样”的观察一致。

但这是**相关性解释，不是因果实验**。论文没有做“上采样 vs 从头训练”的领域专业化对照，也没有排除数据、路由、训练时长的影响。

### 词表专业化

词表专业化衡量某个 token ID 被路由到某个专家的比例。论文在 k=1 下分析第 7 层，给出了一些很直观的例子：

| 专家 | 主要激活的 token | 解释 |
|---|---|---|
| 27 | 西里尔、天城文等非拉丁字母 | 非英语脚本 |
| 58 | 引号、括号、§、such、which、who | 标点与关系词 |
| 7 | God、Jesus、Quran、Holy、pray | 宗教文本 |
| 37 | Sunday、Tuesday、Christmas、Olympic | 日期与赛事 |
| 43 | Armenian、Iraq、Iran、Saudi、Asia | 地理与地缘 |
| 4 | sq、YR、GHz、mg、pixels | 度量单位与科学记号 |
| 3 | grandmother、brother、daughter、wife | 家庭称谓 |
| 48 / 23 | Then、Therefore、So、But | 连接词 |

两个规律：

- **后面的层词表专业化更高**，而且更偏向“预测的下一个 token”，而不是“输入 token”；这符合直觉：越往后，模型越清楚要生成什么；
- **领域专业化和词表专业化高度相关**。arXiv 专家 4 偏度量单位，书籍专家 3 偏家庭称谓，因为领域本来就由词分布定义。

![路由饱和与专业化](images/fig06-routing-analysis.png)

*图 6：左：top-8 路由在预训练 1% 时已饱和约 60%，40% 时约 80%；top-1 饱和更慢。右：arXiv 在第 0 层有一个接近 100% 的专家，C4 则接近均匀；下方是第 7 层词表专业化的例子。*

### 这节证明了什么，没证明什么

证明了：

- 路由不是随机的，专家确实在不同领域、不同词表上分化；
- 路由在预训练早期就基本定型，后面主要是微调概率；
- 不同层的分工不同，第一层最不稳定。

没证明：

- **专业化不等于功能必要性**。论文没有做“删掉某个专家，看性能掉多少”的因果实验；一个专家对 arXiv 路由接近 100%，不代表删掉它 arXiv 能力就归零，残差和其他专家可能补上；
- **k=1 的分析放大了专业化**。看 top-8 时，每个 token 有 8 个专家，单个专家的占比会被摊薄；附录里 k=8 的图基线更高；
- **共激活低不等于没有冗余**。两个专家可能学相似功能但很少同时被选，合并的影响需要实测；
- **领域标签是粗粒度的**。C4、GitHub、arXiv、Books 只是几个桶，桶内的分布仍然很杂。

## 10 | 边界：这篇论文没有回答什么

### 作者列出的局限

- **激活参数只有 1.3B**。这限制了能力上限；论文自己承认，和 Llama3.1-8B 这种用 7× 以上参数的模型比还有差距；
- **数据只有 5T**。Llama 3 用了 15T；OLMoE 的 token multiplier 约 5,000（5T / 1B），已经算高度 over-trained，但更长的训练是否继续有效，还没有答案；
- **纯文本**。没有图像、音频；
- **以英语为主**。预训练和评测都主要是英文，非英语能力有限。

### 证据边界

- **没有误差棒**。论文没有报告多次运行的标准差；从描述看，每个配置基本只跑一次，不能判断小差异是否显著；
- **一次只改一个变量**。这控制了混杂，但也忽略了交互；论文自己说不能保证每个超参选择都对；
- **实验之间不可比**。基座在迭代，后面的实验吸收了前面的成功经验；
- **130B token 的结论不一定外推到 5T**。初始化的差异到 450B 才显现，就是例子；
- **“3×”和“2×”都有范围**。前者是 token / FLOP，后者是 128 张 H100 的墙钟；换系统会变；
- **适配后的对比混合了配方差异**。OLMoE 用 Tulu 2 数据，Qwen、DeepSeek 用各自的配方；平均分接近不代表模型能力相同。

### 论文内部的口径不一致

精读时值得记下这几处：

- **token 数**：摘要说 5T，引言说 5.1T，第 2 节说 5.133T，表 10 写 5,033B 预训练 + 100B 退火；这些能对上，但读者容易混；
- **适配时用不用 LBL**：第 4.3 节说不用更好（SFT 54.0 vs 52.8，DPO 57.7 vs 57.1），附录 B 却写“SFT 和 DPO 都包含 LBL”；以表 7 和正文结论为准；
- **峰值学习率**：表 10 写 4e-4，附录正文写“从 5e-4 线性降到 0”；变更日志又说修正了最大学习率。这个数字不影响主要结论，但说明论文的细节有噪音；
- **“超过 Llama2-13B-Chat”**：摘要和结论有，正文表 5 没有对应行；能核到的是 AlpacaEval 等单点。

### 影响与后续

OLMoE 的位置可以这样放：

- **它把 DeepSeekMoE 的细粒度专家、ST-MoE 的 dropless、Shazeer 的负载均衡、Zoph 的 z-loss、Komatsuzaki 的上采样放在同一个 1B 级模型上逐项验证**；
- **它确认了细粒度专家的收益，也确认了边际递减**；确认了 dropless + LBL 的可行性，也确认了 LBL 对专业化的压制；
- **它挑战了两个流行做法**：共享专家在这个规模没有增益；上采样在长训练预算下不划算；
- **它提供了一个开放测试床**：244 个检查点让路由饱和、共激活、领域/词表专业化这些分析可以被复现和扩展；
- **它后来被 0125 版刷新**：更好的退火数据把 OLMES 平均分从 71.1 提到 72.7，说明数据仍然是大头。

后续可以沿着论文自己指的方向走：

- 去掉负载均衡损失，让专家使用频率自由分化，看专业化是否更强；
- 让“共享”由模型学出来，而不是硬指定一个共享专家；
- 在更大激活参数、更多数据、多语言、多模态上重做这些对照；
- 把 expert choice 用在多模态上，因为丢图像 patch 可能比丢文本 token 更可接受。

## 11 | 三句话结论

**第一，OLMoE 的主要贡献是证据，不是算法。** 它用受控实验把 MoE 的关键设计选择逐项拆开：64 个细粒度专家、top-8、dropless token-choice、不用共享专家、不做上采样、LBL 0.01、z-loss 0.001。

**第二，它的性价比来自“总参数存容量、激活参数省计算”的差价，但这个差价要用显存和系统效率来换。** 算法账约 3×，墙钟账约 2×；1B 激活的计算、7B 总参数的显存，是它真正的使用边界。

**第三，它的结论有条件，读的时候要带着规模、数据和基线。** 共享专家、上采样、expert choice 的结论都依赖具体设定；论文自己也承认实验间不可比、不能保证每个超参选择都对。开放 244 个检查点，正是为了让这些结论能被别人重做和推翻。

## 参考文献

1. Shazeer, N., et al. Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer. ICLR 2017. arXiv:1701.06538.
2. Lepikhin, D., et al. GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding. ICLR 2021. arXiv:2006.16668.
3. Fedus, W., Zoph, B., Shazeer, N. Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity. JMLR 2022. arXiv:2101.03961.
4. Du, N., et al. GLaM: Efficient Scaling of Language Models with Mixture-of-Experts. ICML 2022. arXiv:2112.06905.
5. Zhou, Y., et al. Mixture-of-Experts with Expert Choice Routing. NeurIPS 2022. arXiv:2202.09368.
6. Zoph, B., et al. ST-MoE: Designing Stable and Transferable Sparse Expert Models. arXiv:2202.08906, 2022.
7. Dai, D., et al. DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models. ACL 2024. arXiv:2401.06066.
8. DeepSeek-AI. DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model. arXiv:2405.04434, 2024.
9. Komatsuzaki, A., et al. Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints. ICLR 2023. arXiv:2212.05055.
10. Krajewski, J., et al. Scaling Laws for Fine-Grained Mixture of Experts. ICML 2024. arXiv:2402.07871.
11. Muennighoff, N., et al. OLMoE: Open Mixture-of-Experts Language Models. ICLR 2025. arXiv:2409.02060.
12. Groeneveld, D., et al. OLMo: Accelerating the Science of Language Models. ACL 2024. arXiv:2402.00838.
13. Li, J., et al. DataComp-LM: In Search of the Next Generation of Training Sets for Language Models. NeurIPS 2024. arXiv:2406.11794.
14. Soldaini, L., et al. Dolma: An Open Corpus of Three Trillion Tokens for Language Model Pretraining Research. arXiv:2402.00159, 2024.
15. Jiang, A. Q., et al. Mixtral of Experts. arXiv:2401.04088, 2024.
16. Dubey, A., et al. The Llama 3 Herd of Models. arXiv:2407.21783, 2024.
17. Touvron, H., et al. Llama 2: Open Foundation and Fine-Tuned Chat Models. arXiv:2307.09288, 2023.
18. Wang, Y., et al. How Far Can Camels Go? Exploring the State of Instruction Tuning on Open Resources. NeurIPS 2023. arXiv:2306.04751.
19. Ivison, H., et al. Camels in a Changing Climate: Enhancing LM Adaptation with Tulu 2. arXiv:2311.10702, 2023.
20. Gu, Y., et al. OLMES: A Standard for Language Model Evaluations. arXiv:2406.08446, 2024.
21. Muennighoff, N., et al. Scaling Data-Constrained Language Models. NeurIPS 2023. arXiv:2305.16264.
22. Loshchilov, I., Hutter, F. Decoupled Weight Decay Regularization. ICLR 2019. arXiv:1711.05101.
23. Zhang, B., Sennrich, R. Root Mean Square Layer Normalization. NeurIPS 2019. arXiv:1910.07467.
24. Henry, A., et al. Query-Key Normalization for Transformers. Findings of EMNLP 2020. arXiv:2010.04245.
25. Su, J., et al. RoFormer: Enhanced Transformer with Rotary Position Embedding. Neurocomputing 2024. arXiv:2104.09864.
26. OLMoE Team. OLMoE-1B-7B-0125: An Improved Open MoE. AI2 Blog, January 2025.
