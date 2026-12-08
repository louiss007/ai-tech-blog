# Zero-shot-CoT 论文精读 — 公众号单篇

`zero-shot-cot-paper.md` / `zero-shot-cot-paper.html` 是对论文《Large Language Models are Zero-Shot Reasoners》的精读文章，单篇完整版，约 9,100 汉字。

文章的主线不是“一句咒语”，而是“把示例和推理拆开”：如果一句任务无关的触发语就能让模型展开推理，那么推理能力更可能来自预训练，而不是上下文里的几条演示。论文用 12 个数据集、17 个模型、0.3B–540B 的规模跨度来验证这一点；同时暴露了三个边界：模型要够大、措辞要够准、答案抽取方式会显著改变结论。

## 文件说明

| 文件 | 说明 |
|---|---|
| `zero-shot-cot-paper.md` | 公众号正文源稿，唯一事实来源 |
| `zero-shot-cot-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-four-prompts.svg` | 四种提示方式：Few-shot / Few-shot-CoT / Zero-shot / Zero-shot-CoT |
| `images/fig02-pipeline.svg` | 两阶段流水线：推理抽取 + 答案抽取 |
| `images/fig03-dumbbell.svg` | 12 个数据集的 Zero-shot 与 Zero-shot-CoT 对比 |
| `images/fig04-scaling.svg` | 规模效应：InstructGPT 档位与 PaLM 8B/62B/540B |
| `images/fig05-templates.svg` | 16 个模板的准确率与零样本基线 |
| `images/fig01-four-prompts.png` 等 5 张 | 2x PNG，1500×1040 / 900 / 1120 / 940 / 1160 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、四个概念、论文结构与本文对应 |
| 01 | 背景：CoT 的成功被归因于 few-shot，零样本基线缺席 |
| 02 | 方法：两阶段提示、触发句、答案抽取与 answer cleansing |
| 03 | 实验设计：12 个数据集、17 个模型、贪心解码 |
| 04 | 主结果：哪些任务涨、哪些不涨；Table 1 两列口径 |
| 05 | 与基线对比：赢过标准 few-shot，输给 few-shot CoT |
| 06 | 规模效应：小模型不动，XL 档与 540B 才跃迁 |
| 07 | 模板消融：16 个模板，45.7–78.7 |
| 08 | 错误分析：答案对了，推理不一定对 |
| 09 | 示例的脆弱性：格式比任务更重要 |
| 10 | 跨模型复现：PaLM 540B 与 self-consistency |
| 11 | 为什么有效：三种读法、怀疑读法与证据强度 |
| 12 | 局限：闭源数据、英文、计算量、答案抽取、无误差棒 |
| 13 | 后视镜：从提示到训练，o1 与 R1 |
| 14 | 工程清单：适用/不适用场景、prompt 设计、评测与成本 |
| 15 | 关键数字与口径速查；十条口径提醒 |
| 16 | 结论：能力、措辞、评测三笔账 |
| 参考文献 | 51 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 17.7 → 78.7 | Table 1 | MultiArith，text-davinci-002，左列，贪心 |
| 10.4 → 40.7 | Table 1 | GSM8K，text-davinci-002，左列，贪心 |
| 0.2 → 57.6 | Table 1 | Last Letter，作者合成的 500 题 |
| 12.8 → 91.4 | Table 1 | Coin Flip 左列；零样本基线低于随机，增益被放大 |
| 53.8 → 87.8 | Table 1 | Coin Flip 右列；“The answer is” 口径 |
| 68.8 → 64.6 | Table 1 | CommonsenseQA，下降 |
| 72.2 → 69.6 | Table 1 | AddSub，下降 |
| 74.6 → 78.0 | Table 1 | SingleEq，基本持平 |
| 78.7 / 93.0 / 33.8 | Table 2 | MultiArith：Zero-shot-CoT / 8-shot CoT / 8-shot 标准 |
| 40.7 / 48.7 / 33 / 55 | Table 2 | GSM8K：Zero-shot-CoT / 8-shot CoT / 微调 / 微调+验证器 |
| 66.1 / 43.0 | Table 2 | PaLM 540B：MultiArith / GSM8K |
| 89.0 / 70.1 | Table 2 | PaLM 540B + self-consistency（40 条路径） |
| 45.7 – 78.7 | Table 4 | instructive 模板的准确率区间 |
| 9.3 – 18.8 | Table 4 | misleading 模板的准确率区间 |
| 12 / 17 / 0.3B–540B | §4 | 数据集数 / 模型数 / 规模跨度 |
| 2 次 / 128 token / 贪心 | §3、A.4 | 调用次数 / max_tokens（PaLM 256）/ 解码 |

十条口径提醒：

- 17.7 → 78.7 和 10.4 → 40.7 是 text-davinci-002 的成绩，不是 PaLM 的；PaLM 是 25.5 → 66.1 和 12.5 → 43.0；
- 这两个数字是左列（格式特定答案提示）的结果；右列分别是 22.7 → 79.3 和 12.5 → 40.5，数值题两列一致；
- Coin Flip 的 12.8 → 91.4 要谨慎引用：左列零样本低于随机，右列基线是 53.8，增益是 34.0 而不是 78.6；
- StrategyQA 的左列 +42.1 与右列 -2.0 并存，结论依赖答案抽取方式；
- “Zero-shot-CoT 超过微调 GPT-3”仅指 GSM8K 上 40.7 对 33；微调加验证器是 55，仍然更高；
- Zero-shot-CoT 仍然低于 Few-shot-CoT：MultiArith 78.7 对 93.0，GSM8K 40.7 对 48.7；
- Zero-shot-CoT + self-consistency 不是 Zero-shot-CoT 本身；它改变了采样策略和计算预算；
- InstructGPT 的 S/M/L/XL 是 API 档位，不是公开参数量；论文 Figure 3（本文图 4）的横轴不是严格的参数规模；
- 16 个模板的准确率跨度是 45.7–78.7，单一模板的结果不能代表方法的稳健性；
- 论文没有给 12 个数据集的平均分；任何“平均提升”都需要说明任务构成和权重。

两个容易误读的数字：

- **0.2 → 57.6（Last Letter）**：这是符号任务，不是通用推理；它的规则简单、答案自由格式，不能外推到开放域推理；
- **91.4（Coin Flip）**：这是四步翻硬币的合成任务，答案空间只有 Yes/No；高准确率不代表模型会做复杂的因果推理。

## 构建命令

```bash
cd paper_read/zero-shot-cot-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Zero-shot-CoT：一句「Let's think step by step」的完整账本` 在 430px 下 2 行、375px 下 3 行，均为自动换行，无强制 `<br>`；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 18 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 51 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,100 汉字 / 18 表 / 5 图 / 51 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×1040 / 900 / 1120 / 940 / 1160
```

## 发布方式

1. 用浏览器打开 `zero-shot-cot-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和 5 张图没有横向滚动。

## 版本

- 论文：Large Language Models are Zero-Shot Reasoners，Kojima 等，NeurIPS 2022，arXiv:2205.11916v4（2023-01-29）；本文以 v4 为准。
- 文章：2026-12-04。
