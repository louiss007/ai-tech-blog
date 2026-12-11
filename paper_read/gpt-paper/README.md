# GPT-1 论文精读 — 公众号单篇

`gpt-paper.md` / `gpt-paper.html` 是对论文《Improving Language Understanding by Generative Pre-Training》的精读文章，单篇完整版，约 3400 汉字。

文章按论文结构回答三个问题：GPT-1 怎么训练、为什么有效、它的边界在哪。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gpt-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gpt-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，宽 1500（架构图为 1500×1160） |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | 标注数据少、词向量不够、两个迁移问题 |
| 02 | 生成式预训练 + 判别式微调 + 辅助 LM 目标 |
| 03 | 整体结构图、12 层 decoder-only、训练配置、BooksCorpus |
| 04 | 任务感知的输入变换：分类/蕴含/相似度/问答 |
| 05 | 12 个数据集的 9 胜 3 负、GLUE 口径 |
| 06 | 层数迁移、零样本、消融 |
| 07 | 边界与影响：GPT-2/3、BERT、预训练范式 |
| 08 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 9/12 | 摘要 / Table 4 | 超过此前最好的数据集数 |
| 82.1 / 81.4 | Table 2 | MNLI-m / MNLI-mm |
| 86.5 | Table 3 | Story Cloze |
| 59.0 | Table 3 | RACE overall |
| 72.8 | Table 4 | GLUE |
| 74.7 → 59.9 | Table 5 | 去掉预训练的平均分 |

三个口径提醒：

- 论文引言写 GLUE “5.5%”，但表里是 72.8 对 68.9，差 3.9 个点（约 5.7% 相对提升）；正文已注明；
- 9/12 按数据集计数，MNLI 的 matched/mismatched 两个指标算同一个数据集；
- “LSTM 只在 MRPC 赢”是相对完整模型；去掉辅助 LM 的 Transformer 在 MRPC 上是 84.9，仍然高于 LSTM 的 83.2。

## 构建命令

```bash
cd paper_read/gpt-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 5 张图 `naturalWidth=1500`；
- 5 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 15 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 3400 汉字 / 5 表 / 3 代码块 / 5 图 / 15 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，宽 1500（架构图为 1500×1160）
```

## 发布方式

1. 用浏览器打开 `gpt-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Improving Language Understanding by Generative Pre-Training，OpenAI，2018 年预印本
- 文章：2026-12-03
