# GPT-2 论文精读 — 公众号单篇

`gpt2-paper.md` / `gpt2-paper.html` 是对论文《Language Models are Unsupervised Multitask Learners》的精读文章，单篇完整版，约 3300 汉字。

文章按论文结构回答三个问题：GPT-2 怎么零样本做任务、能力边界在哪、它和 GPT-3 是什么关系。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gpt2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gpt2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | 从“预训练 + 微调”到“零样本任务指定” |
| 02 | WebText：Reddit 外链、45M 链接、8M 文档 / 40GB |
| 03 | 四个模型尺寸、pre-LN、byte-level BPE、1024 上下文 |
| 04 | 语言模型即多任务学习、任务写成自然语言 |
| 05 | 语言建模 7/8 SOTA、LAMBADA/CBT/WikiText |
| 06 | CoQA、翻译、摘要、开放域 QA、Winograd |
| 07 | 容量与 scaling：log-linear 提升、仍欠拟合 |
| 08 | 泛化 vs 记忆：8-gram 重叠分析 |
| 09 | 边界与影响：GPT-3、数据偏差、复现性 |
| 10 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 7/8 | 摘要 | 语言建模数据集零样本 SOTA |
| 8.63 / 63.24 | Table 3 | LAMBADA PPL / ACC |
| 55 | 摘要 | CoQA F1 |
| 21.40 | Table 4 | CNN/DM R-AVG |
| 4.1% | §3.8 | Natural Questions exact match |
| 1.5B / 48 / 1600 | Table 2 | GPT-2 最大模型 |

四个口径提醒：

- LAMBADA 的 63.24% 是加 stop-word filter 后的；原始准确率 52.66%；
- 部分数据集用了可逆 de-tokenizer，论文称为简单的 domain adaptation，不是 100% 裸零样本；
- 7/8 是语言建模数据集，不是所有 NLP 任务；
- 1BW 是例外，部分原因是按句子打乱、破坏长距离结构，以及 13.2% 的自身训练集重叠。

## 构建命令

```bash
cd paper_read/gpt2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 6 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 14 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 3300 汉字 / 6 表 / 4 代码块 / 4 图 / 14 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gpt2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Language Models are Unsupervised Multitask Learners，OpenAI，2019 年 2 月预印本
- 文章：2026-12-03
