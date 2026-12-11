# P-Tuning v2 论文精读 — 公众号单篇

`p-tuning-v2-paper.md` / `p-tuning-v2-paper.html` 是对论文《P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks》的精读文章，单篇完整版，约 5,600 汉字。

文章的主线不是「0.1% 参数追平微调」这一句口号，而是「单层 prompt tuning 为什么不够、deep prompt 补了什么、追平的口径是什么」。论文用 SuperGLUE 验证跨规模通用性，用 NER / QA / SRL 验证跨任务通用性；文章保留了三组容易被忽略的口径：全部是全监督实验、非微调方法一律冻结骨干、baseline 的 PT 是统一设置下的冻结单层结果。

## 文件说明

| 文件 | 说明 |
|---|---|
| `p-tuning-v2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `p-tuning-v2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-universality-gap.svg` | 单层 PT 的两处不通用：跨规模与跨任务 |
| `images/fig02-deep-prompt-architecture.svg` | 单层 prompt tuning 与每一层加 prefix 的结构对比 |
| `images/fig03-superglue-bert.svg` | BERT-large 的 8 个 SuperGLUE 任务 |
| `images/fig04-scale-average-gap.svg` | 四个模型上 8 项平均差 |
| `images/fig05-sequence-labeling.svg` | SQuAD 1.1 与 CoNLL03 上的塌缩与恢复 |
| `images/fig06-prompt-depth.svg` | prompt depth：升序 vs 降序 |
| `images/fig07-length-reparam.svg` | prompt 长度示意与 MLP / embedding 的任务依赖 |
| `images/fig08-classification-head.svg` | CLS 线性头 vs verbalizer + LM head |
| `images/*.png` | 8 张 2x PNG，1500×860 ～ 1500×1280 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽取纯文本 |
| `inspect_tables.py` | 从 ar5iv HTML 打印表格，核对数字 |
| `source/paper_ar5iv.html` | arXiv ar5iv HTML，用于核对数字；不是发布物 |
| `source/paper_clean.txt` | 从 ar5iv HTML 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三个关键数字、四条路线的位置 |
| 01 | 两处不通用：跨规模（<10B 差距大）与跨任务（序列标注） |
| 02 | deep prompt 的结构、形式化与「每层 prefix」 |
| 03 | 四个实现细节：重参数化、prompt 长度、多任务、分类头 |
| 04 | 实验设置：全监督、冻结骨干、模型与任务、dev / test 口径 |
| 05 | 跨规模：BERT-large / RoBERTa-large 的 8 项结果与四项平均 |
| 06 | 跨任务：SQuAD 的塌缩与恢复、NER / SRL、多任务 |
| 07 | 消融：深度、长度、重参数化、分类头 |
| 08 | 十二条边界与口径；论文没有回答的四个问题 |
| 09 | 三句话结论；路线图；与 Prompt Tuning / Prefix-Tuning / LoRA 的关系 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 0.1%–3% | Abstract / §3.2 | 任务特定参数占比；下界是短 prompt 的简单分类，上界是长 prompt 的序列标注 |
| 0.01% → 0.1%–3% | §3.2 | 单层 / 短 prompt 到每层 prefix 的任务参数变化 |
| 335M–10B | Abstract / §4 | 模型规模范围 |
| BERT-large RTE 70.4 / 53.5 / 78.3 | Table 2 | 微调 / 单层 PT / v2 |
| BERT-large CB 94.6 / 80.4 / 94.6 | Table 2 | v2 与微调持平 |
| BERT-large BoolQ 77.7 / 67.2 / 75.8 | Table 2 | v2 仍低 1.9 |
| RoBERTa-large CB 98.2 / 71.4 / 100 | Table 2 | v2 高 1.8 |
| 8 项平均差 +1.56 / -0.44 | Table 2 | BERT-large / RoBERTa-large；本文按 8 项平均计算 |
| 单层 PT 8 项平均差 -13.59 / -24.56 / -7.60 / -2.14 | Table 2 | BERT-l / RoBERTa-l / GLM-2B / GLM-10B |
| v2 8 项平均差 +1.56 / -0.44 / -0.99 / -0.96 | Table 2 | 四个规模；本文计算 |
| SQuAD1.1 BERT-large 84.2/91.1 / 1.0/8.5 / 77.8/86.0 | Table 3 | 微调 / 单层 PT / v2（EM/F1） |
| SQuAD2.0 BERT-large 78.7/81.9 / 50.2/50.2 / 69.7/73.5 | Table 3 | 单层 PT 塌缩到常数预测 |
| CoNLL03 BERT-large 92.8 / 81.9 / 90.2 | Table 3 | 微调 / 单层 PT / v2 |
| CoNLL04 DeBERTa 89.1 / 82.4 / 86.5 | Table 3 | v2 仍差 2.6 |
| CoNLL12 BERT-large 84.9 / 83.2 | Table 3 | 微调 / v2 |
| CLS 96.3 / 88.4 / 84.8 / 96.4 | Table 4 | SST-2 / RTE / BoolQ / CB |
| verbalizer 95.8 / 86.6 / 84.6 / 94.6 | Table 4 | 四项均略低于 CLS |

十二条口径提醒：

- **全部是全监督实验**；没有 few-shot，「追平微调」不等于「few-shot 也追平」；
- **所有非微调方法都冻结骨干**；v2 是 PEFT，和 v1 在 SuperGLUE 上联合微调 LM 的口径不同；
- **「comparable」不是「全面超过」**；SuperGLUE 分项有涨有跌，平均差在 ±1.6 分内；
- **0.1%–3% 是范围**；简单任务靠近 0.1%，长 prompt 的序列标注接近 3%；
- **论文自认方法「技术新颖性有限」**；它是 Deep Prompt Tuning 在 NLU 上的优化与适配；
- **深度消融有任务范围**；「越深越好」来自 BERT-large 上 RTE / BoolQ 的实验；
- **prompt 长度依赖任务**；简单分类 < 20，序列标注约 100 或更长；
- **重参数化不是默认必选**；RTE / CoNLL04 偏 MLP，CoNLL12 偏 embedding；
- **分类头不是小事**；verbalizer 不是必需，线性头是 v2 处理序列标注的前提之一；
- **多任务是可选增强**；NER / SRL 普遍有增益，QA 不一致；
- **评测集口径要分开**；SuperGLUE / SQuAD 报 dev，NER / SRL 按标准 split（通常 test）；
- **baseline 的 PT 是冻结骨干下的统一设置结果**；不是 v1 原论文的联合微调结果。

## 构建命令

```bash
cd paper_read/p-tuning-v2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）、`beautifulsoup4`、`lxml`。

## 发布检查

- 标题在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 16 张表全部无横向溢出，最宽的表为 6 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5,600 汉字 / 16 表 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×860 ～ 1500×1280
```

## 发布方式

1. 用浏览器打开 `p-tuning-v2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：P-Tuning v2: Prompt Tuning Can Be Comparable to Fine-tuning Universally Across Scales and Tasks，Xiao Liu、Kaixuan Ji、Yicheng Fu、Weng Lam Tam、Zhengxiao Du、Zhilin Yang、Jie Tang，清华大学 KEG / 北京智源人工智能研究院（BAAI）/ 上海期智研究院，arXiv:2110.07602（2021-10）；ACL 2022。本文以 ar5iv 版本为准。
- 文章：2026-12-08。
