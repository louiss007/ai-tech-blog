# PaLM 论文精读 — 公众号单篇

`palm-paper.md` / `palm-paper.html` 是对论文《PaLM: Scaling Language Modeling with Pathways》的精读文章，单篇完整版，约 1.1 万汉字，16 张表、8 张图、20 条文献。

文章的主线不是“Google 又训了一个更大的模型”，而是论文自己的三层叙事：

1. **系统层**：Pathways 让 540B 稠密模型在 6144 块 TPU v4、两个 Pod、无流水线并行的条件下训完，MFU 46.2%，跨 Pod 弱扩展 97%。
2. **能力层**：规模收益没有见顶，多数任务对数线性提升，部分任务出现不连续跃迁；规模 + 思维链 + 计算器把 GSM8K 从 17% 推到 58%。
3. **风险层**：规模没有消除记忆、数据污染、偏见和毒性；论文用大量篇幅记录这些边界。

文章同时拆了几个容易被转述带偏的点：

- **28/29 是 few-shot，不是 1-shot。** 1-shot 是 24/29；而且“SOTA”是每个任务各自的最好此前结果，来自不同模型、不同数据、不同评测设置，不是控制变量实验。
- **58% 含外部计算器。** 540B + 8-shot CoT 是 54%，不用 CoT 是 17%；此前 55% 的 SOTA 用了微调 + 计算器 + 验证器，两者不是同一套设置。
- **“超过平均人类”不是“超过人类”。** BIG-bench 上 PaLM 540B 5-shot 的聚合分超过人类平均，但人类平均仍在 35% 的任务上更高；BIG-bench Lite 24 个任务里只超过最好人类 3 个。
- **“不连续跃迁”是外推残差。** 定义是 62B→540B 的实际提升减去 8B→62B 的线性外推；150 个任务里 25% 超过 +10 点、15% 超过 +20 点。
- **62B 实际训了 795B token。** 论文承认这是 checkpoint 选择的一个 oversight；8B 和 540B 是 780B。
- **MFU 46.2% 不含重计算。** 含重计算的硬件 FLOPs 利用率是 57.8%；两者都不是“芯片使用率”。
- **2.4% 是 50-token 逐字续写。** 它是在随机抽样的训练片段上、用 greedy decoding 测的，不等于“2.4% 的训练数据被泄露”。
- **10/29 有部分污染。** 论文用干净子集做了对比，正负 delta 大致相当，没有发现主结果被显著抬高；但这不是“所有任务都干净”的证明。
- **PaLM 是 base model。** 没有 RLHF、没有指令微调；主结果是 few-shot 提示，不是 ChatGPT 式助手。

## 文件说明

| 文件 | 说明 |
|---|---|
| `palm-paper.md` | 公众号正文源稿，唯一事实来源 |
| `palm-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（arXiv:2204.02311，2022 年 10 月版，87 页） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper_plain.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-overview.svg` | PaLM 一页纸：四个数字、三层叙事 |
| `images/fig02-pathways.svg` | 两个 Pod 的无流水线训练与梯度交换 |
| `images/fig03-architecture.svg` | 串行块 vs 并行块，以及六个结构改动 |
| `images/fig04-data.svg` | 780B token 的来源与语言分布 |
| `images/fig05-scaling.svg` | 8B / 62B / 540B 的平均 NLG/NLU 与 MMLU |
| `images/fig06-cot.svg` | GSM8K：规模 × 思维链的乘法效应 |
| `images/fig07-bigbench.svg` | logical sequence 的不连续跃迁 |
| `images/fig08-limits.svg` | 规模买到了什么、没买到什么 |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、六个关键数字 |
| 01 | 背景：GPT-3 之后的四条规模轴，PaLM 为什么选稠密路线 |
| 02 | Pathways：两个 Pod、12 路模型并行 + 256 路 FSDP、81 Tbps 梯度 burst、MFU vs HFU |
| 03 | 模型：SwiGLU、并行层、MQA、RoPE、共享嵌入、无 bias、256k 词表 |
| 04 | 数据：780B token 的六类来源、代码处理、语言分布、三个边界 |
| 05 | 训练：Adafactor、batch 调度、2.56×10²⁴ FLOPs、271.43 tCO2e、20 次 loss spike |
| 06 | 评测：29 个英文基准、MMLU、SuperGLUE、SOTA 口径 |
| 07 | 主结果：规模收益没有停，但分布不均；62B 超过 GPT-3 175B |
| 08 | 推理：思维链把 GSM8K 从 17% 推到 58%、解释笑话与逻辑推断，以及四个口径提醒 |
| 09 | BIG-bench：44/58、平均人类 vs 最好人类、不连续跃迁 |
| 10 | 多语言与代码：翻译、摘要、TyDiQA、HumanEval、PaLM-Coder |
| 11 | 记忆与污染：2.4% 记忆率、10/29 部分污染、干净子集分析 |
| 12 | 偏见、毒性与安全：Winogender、共现、Perspective API、伦理 |
| 13 | 局限与开放问题：规模 vs token 数、无架构消融、数据上限、无 RLHF |
| 14 | 结论：系统、经验证据、边界三层贡献 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 540.35B | Table 1 | PaLM 540B 参数量 |
| 780B | §3 | 预训练 token 数；62B 实际为 795B |
| 6144 | §4 | 两个 TPU v4 Pod，每个 3072 芯片 |
| 46.2% | Table 3 | 模型 FLOPs 利用率（MFU），不含重计算 |
| 57.8% | §4.1 | 硬件 FLOPs 利用率（HFU），含重计算 |
| 2.56×10²⁴ | Table 22 | 540B 训练 FLOPs |
| 1200 + 336 h | Appendix B | 6144 卡主训练 + 3072 卡额外时间 |
| 271.43 tCO2e | Appendix B | 540B 训练净排放 |
| 28 / 29 | Table 4 | few-shot 超过此前 SOTA 的英文基准数 |
| 24 / 29 | §6.1 | 1-shot 超过此前 SOTA 的英文基准数 |
| 63.9 / 74.7 | Table 5 | 1-shot 平均 NLG / NLU |
| 69.3 | Table 6 | MMLU 5-shot，Chinchilla 67.5 |
| 17 / 33 / 54 / 58 | Table 10 | 540B 无 CoT / 62B + CoT / 540B + CoT / 再加计算器 |
| 44 / 58 | §6.2 | BIG-bench 共同任务中超过此前 SOTA 的数量 |
| 25% / 15% | §6.2 | 不连续 > +10 / > +20 点的任务比例 |
| 35% | §6.2 | 人类平均仍高于 PaLM 540B 的任务比例 |
| 3 / 24 | §6.2 | BIG-bench Lite 中超过最好人类的任务数 |
| 1.6% / 2.4% | §7 | 8B / 540B 的 50-token 逐字记忆率 |
| 10 / 29 | §8 | 有部分数据污染的英文基准数 |
| 79.4% / 95.9% | §10.1 | Winogender 1-shot 多选题 / 人类 |

口径提醒：

- **28/29 是 few-shot。** 1-shot 是 24/29；主表只比较单 checkpoint 预训练模型，不含微调或多任务适配。
- **58% 含计算器。** 540B + CoT 是 54%，不用 CoT 是 17%；此前 55% 是另一套设置。
- **BIG-bench 的“人类”是平均人类。** 不是最好人类；35% 的任务人类平均仍更高。
- **不连续跃迁是外推残差。** 换基线会改变比例，不是“能力从 0 到 1”的严格证明。
- **62B 是 795B token。** 论文承认是 checkpoint 选择的 oversight；8B/540B 是 780B。
- **MFU 不含重计算。** 46.2% 与 57.8% 是两个口径，不能混用。
- **2.4% 是特定记忆测试。** 50-token 逐字续写，不等于“2.4% 数据泄露”。
- **PaLM 是 base model。** 没有 RLHF / 指令微调；主结果是 few-shot，不是产品助手。
