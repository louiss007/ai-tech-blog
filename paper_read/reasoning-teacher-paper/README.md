# Reasoning Teachers 论文精读 — 公众号单篇

`reasoning-teacher-paper.md` / `reasoning-teacher-paper.html` 是对论文《Large Language Models Are Reasoning Teachers》的精读文章，单篇完整版，约 11,000 汉字。

文章的主线不是“小模型打败大模型”，而是“把大模型的推理过程变成可复用数据”。论文提出 Fine-tune-CoT：用 175B 老师生成 Zero-shot-CoT 理由，按最终答案过滤，再微调 0.3B–6.7B 的学生；在此之上，用 diverse reasoning 对同一道题采样多条理由，进一步提升教学效果。

论文用 12 个数据集、四类模型家族、四条 scaling 轴（D、数据量、老师、学生）来验证方法，同时暴露了四个边界：答案过滤不等于推理过滤、难题受老师上限限制、模板划分会显著降低分数、方法明确不是 SOTA。

## 文件说明

| 文件 | 说明 |
|---|---|
| `reasoning-teacher-paper.md` | 公众号正文源稿，唯一事实来源 |
| `reasoning-teacher-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-pipeline.svg` | Fine-tune-CoT 三步流水线 |
| `images/fig02-diverse.svg` | Diverse reasoning：一题多解与 D 的效果 |
| `images/fig03-main-results.svg` | 12 个任务的主结果（Zero-shot-CoT / FT-CoT / +diverse） |
| `images/fig04-scaling.svg` | 四个规模轴：D、数据量、老师、学生 |
| `images/fig05-filter.svg` | 过滤的悖论：Answer / Golden / Answer† |
| `images/fig01-pipeline.png` 等 5 张 | 2x PNG，1500×1000 / 1000 / 1240 / 1220 / 960 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、五个概念、方法定位、论文结构与本文对应 |
| 01 | 背景：CoT 的三笔账，prompt、人工理由与 Fine-tune-CoT 的空位 |
| 02 | 方法：推理生成、答案过滤、重排格式、微调学生 |
| 03 | Diverse reasoning：T=0.7 采样 D 条、过滤、成本，以及 +26/+17 的口径差异 |
| 04 | 实验设计：12 个数据集、四类模型、五个基线、贪心解码与数据划分 |
| 05 | 主结果：12 个任务的胜负、学生规模、哪些任务超过老师 |
| 06 | 四个规模轴：D、数据量、老师质量、学生规模 |
| 07 | 开源模型：T5、Flan-T5、GPT-2 的趋势与反例 |
| 08 | 过滤的悖论：27.6% 的“答案对、推理错”，Answer vs Golden |
| 09 | 两个坑：最大生成长度、模板泄漏 |
| 10 | 成本账：$1,981、$0.67/题、D 的 Pareto 前沿 |
| 11 | 为什么有效：计算/语义/常识错误、对齐失败、涌现讨论 |
| 12 | 与知识蒸馏的关系：没有 logits，学的是推理结构 |
| 13 | 局限：不是 SOTA、难题、理由冗长、老师家族、伦理 |
| 14 | 后视镜：STaR、Orca、Distilling step-by-step、R1 蒸馏 |
| 15 | 工程清单：适用性、配方、超参数、评测 |
| 16 | 关键数字与口径速查；十条口径提醒；四个易误读数字 |
| 17 | 结论：能力账、数据账、评测账 |
| 参考文献 | 54 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 5.00 → 33.33 → 53.33 | Table 1 | 6.7B MultiArith：Zero-shot-CoT / FT-CoT / +diverse |
| 6.11 → 23.89 | Table 1 | 0.3B MultiArith：FT-CoT / +diverse |
| 13.33 → 27.78 | Table 1 | 1.3B MultiArith：FT-CoT / +diverse |
| 12.67 → 30.33 | Table 1 | 6.7B SVAMP：FT-CoT / +diverse |
| 98.67 / 100.00 | Table 1 | 6.7B Coin Flip：FT-CoT / +diverse；老师 92.67 |
| 64.44 / 73.33 | Table 1 | 6.7B Shuffled：FT-CoT / +diverse；老师 50.22 |
| 60.36 / 83.78 | Table 1 | 6.7B Date：FT-CoT / +diverse；老师 73.87 |
| 40.26 | Table 1 | 老师 GSM8K；6.7B 学生 6.75 |
| 27.6% | §4.2 | Date 上答案正确但推理有错的老师样本比例 |
| 170 / 123 / 123 | Table 6 | Answer / Golden / Answer† 样本数 |
| 60.36 / 54.95 / 50.45 | Table 6 | 6.7B Answer / Golden / Answer† |
| 34.44 → 21.39 | Table 8 | 6.7B MultiArith 样本划分 → 模板划分 |
| 28.9→53.3 / $282→$414 | Figure 8 | MultiArith 420 题，D=1→64 |
| 13.3→30.3 / $470→$691 | Figure 8 | SVAMP 700 题，D=1→64 |
| $1,981 | Appendix C | 全部 API 花费（含预实验） |
| 25–2500x | §4 | 学生比老师小的倍数范围 |

十条口径提醒：

- 老师数字在不同表里略有差异：Table 1 的 MultiArith 老师 78.89，Table 9 是 78.79，Table 5 的 128 token 是 76.90、2048 token 是 76.48；GSM8K 从 40.26 到 47.73 都有。
- 0.3B/1.3B/6.7B 是 GPT-3 API 的档位（ada/babbage/curie），参数量来自公开推测；175B 老师是 text-davinci-002。
- Table 1 和 Table 9 的老师数字不同：SingleEq 82.24 vs 81.50，Date 73.87 vs 67.58；学生结果大多一致，但跨表引用要看清。
- D=1 不是贪心 Fine-tune-CoT：D=1 用 T=0.7 采样；正文的 +26 对应 D=1 的温度采样基线，不是 Table 1 的 33.33。
- D=64 只用于 MultiArith/SVAMP；其他数据集用 D=8；GSM8K/AQUA/CSQA 因资源限制没有做 diverse。
- 6.7B 非 diverse 在 Coin Flip、Shuffled 明显超过老师，StrategyQA 只是略高（55.02 vs 53.57）；+diverse 后在 Date、Last、Strategy 上进一步超过。
- “25–100x”是特定任务的参数缩减；整体学生比老师小 25–2500x。
- “不是 SOTA”是论文原话：GSM8K 6.75、AQUA 24.02、SVAMP 12.67。
- 过滤的 5–11 / 5–8 是论文的概括；Table 6 的实际差值是 0–9.9。
- 没有误差棒：贪心解码、单次 few-shot、开源模型固定超参数；小差异不要过度解读。

四个容易误读的数字：

- **Coin Flip 100.00**：二分类合成任务，答案空间只有 Yes/No；不代表通用推理。
- **CommonsenseQA 56.76**：vanilla fine-tune 是 76.17，比 Fine-tune-CoT 高；方法不是所有任务都赢。
- **GSM8K 6.75**：不是“学会了小学数学”，只是比 Zero-shot-CoT 的 2.35 好一点；老师也只有 40.26。
- **0.3B MultiArith 23.89**：这是 +diverse 的结果；非 diverse 是 6.11。

## 构建命令

```bash
cd paper_read/reasoning-teacher-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `大模型是推理老师：把 175B 的思维链教给 0.3B` 在 430px 与 375px 下均为自动换行，无强制 `<br>`；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 24 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 54 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,000 汉字 / 24 表 / 5 图 / 54 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×1000 / 1000 / 1240 / 1220 / 960
```

## 发布方式

1. 用浏览器打开 `reasoning-teacher-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和 5 张图没有横向滚动。

## 版本

- 论文：Large Language Models Are Reasoning Teachers，Ho、Schmid、Yun，ACL 2023（Long Papers），pp. 14852–14882；arXiv:2212.10071v2（2023-06-13）；本文以 v2 与 ACL 版为准。
- 文章：2026-12-04。
