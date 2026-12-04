# ELMo 论文精读 — 公众号单篇

`elmo-paper.md` / `elmo-paper.html` 是对论文《Deep contextualized word representations》的精读文章，单篇完整版，约 4500 汉字。

文章按论文结构回答三个问题：ELMo 怎么预训练、为什么全层融合有效、它的边界在哪。

## 文件说明

| 文件 | 说明 |
|---|---|
| `elmo-paper.md` | 公众号正文源稿，唯一事实来源 |
| `elmo-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | 静态词向量的多义词 / OOV 问题；context2vec、CoVe、TagLM |
| 02 | 前向 / 后向 LM、共享 token 表示与 Softmax、独立 LSTM |
| 03 | 字符 CNN、2 层 biLSTM、4096 hidden、1B Word Benchmark |
| 04 | 2L+1 个向量、softmax 层权重、γ、任务特定组合 |
| 05 | 冻结 biLM、输入 / 输出拼接、放置位置的影响 |
| 06 | 六项任务结果、基线与 SOTA 对比 |
| 07 | 层权重、WSD / POS 探测、样本效率、微调 biLM |
| 08 | 浅层双向、LSTM、句子级语料、冻结表示等边界 |
| 09 | 对上下文表示、feature-based 路线和 BERT 的影响 |
| 10 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 6 | 摘要 / Table 1 | 刷新 SOTA 的任务数 |
| 81.1 → 85.8 | Table 1 | SQuAD 测试 F1；相对误差降低 24.9% |
| 81.4 → 84.6 | Table 1 | SRL 测试 F1 |
| 67.2 → 70.4 | Table 1 | Coref 平均 F1 |
| 90.15 → 92.22 | Table 1 | CoNLL 2003 NER F1，五次运行平均 |
| 88.0 → 88.7 | Table 1 | SNLI 准确率，五次运行平均 |
| 51.4 → 54.7 | Table 1 | SST-5 准确率 |
| 39.7 / 30.0 | §3.4 | biLM 平均前向/后向困惑度 vs 前向 CNN-BIG-LSTM |

三个口径提醒：

- 六项任务指标不统一：SQuAD / SRL / NER 是 F1，SNLI / SST-5 是准确率，Coref 是平均 F1；
- SQuAD 的 87.4 是 11 模型 ensemble，单模型是 85.8；SNLI 的 89.3 是 5 模型 ensemble；
- 摘要写“relative error reductions ranging from 6–20%”，但 Table 1 的 SQuAD 是 24.9%、NER 是 21%；正文按表格数字写为 5.8%–24.9%。

## 构建命令

```bash
cd paper_read/elmo-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 所有表 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 21 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 4500 汉字 / 6 表 / 4 代码块 / 4 图 / 21 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `elmo-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Deep contextualized word representations，NAACL 2018，arXiv:1802.05365
- 文章：2026-12-04
