# Gemma 论文精读 — 公众号单篇

`gemma-paper.md` / `gemma-paper.html` 是对论文《Gemma: Open Models Based on Gemini Research and Technology》的精读文章，单篇完整版，约 8,500 汉字。

文章的主线不是“又一个 7B 模型”，而是“把 Gemini 的配方压成两个尺寸，用一套参数、数据、后训练和安全报告，交给开源社区”。2B 用 MQA（1 个 KV 头）面向 CPU 和端侧，7B 用 MHA（16 个 KV 头）面向 GPU/TPU；两者共用 256k 词表、8K 上下文、RoPE、GeGLU、RMSNorm 和共享嵌入；后训练是 SFT + RLHF，配一套带 control token 的格式化模板。关键的口径是：**名字里的 2B/7B 指非嵌入参数，算上 256k 词表的嵌入后，总参数是 2.51B 和 8.54B。**

## 文件说明

| 文件 | 说明 |
|---|---|
| `gemma-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gemma-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 两个尺寸与三条线：2B、7B、Gemini recipe |
| `images/fig02-architecture.svg` | 2B MQA vs 7B MHA；参数账 |
| `images/fig03-pipeline.svg` | 预训练 → SFT → RLHF → IT |
| `images/fig04-benchmarks.svg` | Gemma 7B 的成绩单 |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、两个尺寸、四个关键数字与口径 |
| 01 | 两个尺寸、两种 checkpoint、两个版本；Gemma 不是 Gemini 蒸馏 |
| 02 | 参数账：2B/7B 是非嵌入参数；总参数 2.51B/8.54B；FFN/注意力分解 |
| 03 | 架构：2B MQA、7B MHA；头维 256、宽注意力、GeGLU、RMSNorm、8K |
| 04 | 训练设施：512/4,096 TPUv5e；16×16 torus；ZeRO-3 类似；131 tCO2eq |
| 05 | 预训练数据：3T/6T、英文 web/math/code、256k 词表、过滤、分阶段 |
| 06 | 后训练：SFT + RLHF；LM-as-judge 选配比；Bradley-Terry；未命名 RL |
| 07 | 格式化：user/model/<start_of_turn>/<end_of_turn>；不用 formatter 会 OOD |
| 08 | 评测：Table 6 的 18 个基准、12-5-1 vs Mistral、2B 能力画像、H6 |
| 09 | 对比 Mistral：三把尺子；1.1 vs 1.0；2B 指令跟随 45% |
| 10 | 数学与代码：GSM8K 46.4、MATH 24.3、HumanEval 32.3、MBPP 44.4 |
| 11 | 记忆与隐私：exact / approximate / personal；PaLM 对比 |
| 12 | 安全评测：十个基准与“6 个”口径；方向不一致 |
| 13 | 负责任发布：开放权重的收益、风险、缓解与“可忽略”判断 |
| 14 | 局限与没回答的问题；关键数字口径速查表 |
| 15 | 后视镜：Gemma 在 Llama 2 / Mistral 谱系里的位置 |
| 16 | 结论：参数账、训练账、效果账；给开发者的五件事 |
| 参考文献 | 54 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2B / 7B | Table 1/2 | 非嵌入参数；总参数 2.51B / 8.54B |
| 3T / 6T | §Pretraining | 预训练 token；主要英文 web、数学、代码 |
| 256,128 | Table 1 | 词表；Gemini SentencePiece 子集 |
| 8,192 | §Architecture | 上下文；不是 32K/128K |
| 64.3 / 46.4 / 32.3 | Table 6 | 7B 的 MMLU / GSM8K / HumanEval |
| 56.9 / 54.5 | Table 6 | 18 基准平均；Gemma 7B vs Mistral 7B |
| 61.2% / 63.5% | Table 5 | 1.1 IT 7B 指令跟随 / 安全胜率；2B 45.0%/60.1% |
| 512 / 4,096 | §Infrastructure | TPUv5e 数量；2B / 7B |
| 131 tCO2eq | §Carbon | 预训练碳足迹；两个模型合计 |
| 54 | 本文 | 参考文献条数 |

十条口径提醒：

- 2B/7B 是非嵌入参数；总参数要加 256k 词表的嵌入（2.51B/8.54B）。跨模型比较别拿总参数直接比；
- 18 基准平均是简单平均，不是能力总分；不同基准的难度和随机基线不同；
- 论文摘要说“11/18”；按表 6 对 Mistral 7B 直接数，是 12 胜 5 负 1 平（BoolQ 打平）；两个口径不要混；
- Llama 2 的数字来自原报告，Gemma 团队因许可限制没有重跑；Mistral 的部分基准复现了 Mistral 的方法；
- 人类偏好只对比 Mistral 7B v0.2，约 1,000 条指令 prompt、400 条安全 prompt；2B 的指令跟随胜率 45.0%，低于 50%；
- 正文核心结果是 Gemma 1.1 IT；附录保留 1.0 IT；1.1 的指令跟随/安全胜率明显更高；
- Table 8 的十个安全基准方向不一；论文说“6 个标准安全基准”，但没有列出是哪 6 个；
- 记忆评测是“发现式记忆”，是上限估计；“no sensitive data”是在他们的分类器/采样/阈值下没有发现，不等于绝对安全；
- 论文没有给 RL 算法名、奖励模型大小、偏好数据量、KL 系数，也没有给 chip-hours/FLOPs；
- Gemma 是英文为主、非多模态、8K 上下文；“open”指开放权重 + 推理代码 + 责任报告，不等于训练数据/代码全部开放。

两个容易误读的数字：

- **2.51B / 8.54B**：这是总参数；2B/7B 是非嵌入参数。Gemma 7B 的总参数比 Mistral 7B 的约 7.2B 更大，但非嵌入参数 7.75B 才和它同档；
- **61.2%**：这是对 Mistral 7B v0.2 的指令跟随胜率，平局平均分配；不是“61.2% 的 prompt 绝对更好”，也不是对 Llama 2 或其他 7B 的胜率。

## 构建命令

```bash
cd paper_read/gemma-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Gemma：2B/7B 的账本` 在 375px 与 430px 下均为单行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 23 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 54 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,500 汉字 / 23 表 / 4 图 / 54 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gemma-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Gemma: Open Models Based on Gemini Research and Technology，Gemma Team, Google DeepMind，2024 年 2 月 21 日首次发布；arXiv:2403.08295；本文以 v4（2024-04-16）为准。
- 文章：2026-12-03。
