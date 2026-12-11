# BERT 论文精读 — 公众号单篇

`bert-paper.md` / `bert-paper.html` 是对论文《BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding》的精读文章，单篇完整版，约 5300 汉字。

文章按论文结构回答三个问题：BERT 怎么预训练、为什么双向有效、它的边界在哪。

## 文件说明

| 文件 | 说明 |
|---|---|
| `bert-paper.md` | 公众号正文源稿，唯一事实来源 |
| `bert-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，宽 1500（架构图为 1500×1160） |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | 单向预训练的限制；feature-based 与 fine-tuning 两条路线 |
| 02 | 预训练 + 微调；统一架构 |
| 03 | 整体结构图、L/H/A、BASE/LARGE、WordPiece、三种 embedding |
| 04 | Masked LM：15%、80/10/10、预训练-微调不一致 |
| 05 | NSP：50/50 句对、[CLS]、后续 RoBERTa 的质疑 |
| 06 | 3.3B 词、128k token/batch、1M 步、TPU 成本 |
| 07 | 四种微调形态、SQuAD start/end、无答案阈值 |
| 08 | GLUE、SQuAD v1.1/v2.0、SWAG 的结果与口径 |
| 09 | 预训练任务、模型尺寸、feature-based、mask 策略消融 |
| 10 | [MASK] 不一致、NSP、512 限制、算力、英文、编码器边界 |
| 11 | 对 NLP 范式、表示学习、BERTology 与后续路线的影响 |
| 12 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 11 | 摘要 | 刷新 SOTA 的任务数：GLUE 8 + SQuAD 1.1 + SQuAD 2.0 + SWAG |
| 80.5 / 72.8 | 摘要 / 官方榜 | GLUE 官方分数，对比 OpenAI GPT，+7.7 |
| 82.1 / 75.1 | Table 1 | 论文内部 Average，对比 GPT，+7.0 |
| 86.7 / 82.1 | Table 1 | MultiNLI，对比 GPT，+4.6 |
| 93.2 / 91.2 | Table 2 | SQuAD v1.1 Test F1：BERT ensemble / 人类 |
| 83.1 / 78.0 | Table 3 | SQuAD v2.0 Test F1：BERT 单模型 / 此前最好 |
| 96.4 / 96.1 | Table 7 | CoNLL NER Dev F1：微调 / 拼接最后四层 |

三个口径提醒：

- GLUE 有两个平均分：论文 Table 1 的 Average 是 82.1，官方榜是 80.5；正文已注明差异；
- SQuAD v1.1 的 93.2 是 7 模型 ensemble，单模型是 91.8；v2.0 的 83.1 是单模型；
- “超过人类”只适用于 SQuAD v1.1 的 F1（93.2 对 91.2）；v2.0 的人类 F1 是 89.5，BERT 仍低 6.4 个点。

## 构建命令

```bash
cd paper_read/bert-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 430px 视口下 5 张图 `naturalWidth=1500`；
- 10 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5300 汉字 / 10 表 / 3 代码块 / 5 图 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，宽 1500（架构图为 1500×1160）
```

## 发布方式

1. 用浏览器打开 `bert-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding，NAACL 2019，arXiv:1810.04805
- 文章：2026-12-04
