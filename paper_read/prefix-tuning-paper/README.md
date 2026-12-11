# Prefix-Tuning 论文精读 — 公众号单篇

`prefix-tuning-paper.md` / `prefix-tuning-paper.html` 是对论文《Prefix-Tuning: Optimizing Continuous Prompts for Generation》的精读文章，单篇完整版，约 5,370 汉字。

文章的主线不是「0.1% 参数打平微调」，而是「前缀到底训练了什么，以及它在哪种任务上不灵」。论文用 GPT-2 做表格到文本、BART-large 做摘要，逐步拆开方法、重参数化、初始化、低资源与外推；文章保留了三组容易被忽略的负结果与口径：摘要有 1–2 个 ROUGE 点的退步、WebNLG 的提升由 Unseen 驱动、低资源 +2.9 BLEU 只属于 E2E。

## 文件说明

| 文件 | 说明 |
|---|---|
| `prefix-tuning-paper.md` | 公众号正文源稿，唯一事实来源 |
| `prefix-tuning-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-finetune-vs-prefix.svg` | 全量微调与前缀微调的存储/训练对象对比 |
| `images/fig02-prefix-architecture.svg` | 自回归 LM 与 encoder-decoder 的前缀位置 |
| `images/fig03-table-to-text.svg` | E2E / DART 的 BLEU 对比 |
| `images/fig04-summarization.svg` | XSUM 上 ROUGE 的退步 |
| `images/fig05-low-data.svg` | 低资源趋势示意与忠实度例子 |
| `images/fig06-webnlg-seen-unseen.svg` | WebNLG Seen / Unseen / All 的 BLEU |
| `images/fig07-extrapolation.svg` | XSUM 两个外推切分的 ROUGE |
| `images/fig08-intrinsic.svg` | 前缀长度示意与 E2E 变体 BLEU |
| `images/*.png` | 8 张 2x PNG，1500×880 ～ 1500×1140 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper_ar5iv.html` | arXiv ar5iv HTML，用于核对数字；不是发布物 |
| `source/paper_clean.txt` | 从 ar5iv HTML 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三个关键数字、与 adapter / prompting 的位置 |
| 01 | 全量微调的存储成本；adapter 的结构代价；离散 prompt 的边界 |
| 02 | 前缀的公式、自回归与 encoder-decoder 两种放法、所有层激活 |
| 03 | 重参数化 MLP、k=512/800、真实词初始化、逐数据集超参 |
| 04 | E2E / WebNLG / DART / XSUM；GPT-2 与 BART-large；0.1% 对齐 |
| 05 | 表格到文本主结果；与 Adapter 0.1% 的 4.1 BLEU；存储账 |
| 06 | XSUM 的退步；样本量、输入长度、任务复杂度三条解释 |
| 07 | 50–500 条低资源；+2.9 BLEU 的口径；忠实度例子 |
| 08 | WebNLG Seen/Unseen/All；XSUM news-to-sports / within-news |
| 09 | 前缀长度阈值；embedding-only；infix；初始化 |
| 10 | 个性化、跨用户 batching、归纳偏置、内在维度 |
| 11 | 十二条边界与口径；两个小口径 |
| 12 | 三句话结论；与 P-tuning / prompt tuning / LoRA 的关系 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 0.1% / 1000× | 摘要 | 任务特定参数 / 存储；不是训练计算量 |
| 250K / 250K / 500K vs 345M | §6.1 脚注 9 | E2E / WebNLG / DART 的前缀参数 |
| 4.1 BLEU | §6.1 | Prefix 0.1% 对 Adapter 0.1% 的平均提升 |
| 69.7 / 68.2 | Table 1 | E2E：Prefix / 全量微调 |
| 55.1 / 46.5 | Table 1 | WebNLG All：Prefix / 全量微调 |
| 46.4 / 46.2 | Table 1 | DART：Prefix / 全量微调 |
| 45.6 / 27.7 | Table 1 | WebNLG Unseen：Prefix / 全量微调（+17.9） |
| 36.05 / 35.05 / 37.25 | Table 2 | XSUM R-L：Prefix 2% / 0.1% / 全量 |
| 39.23 / 38.15 | Table 3 | news-to-sports R-1：Prefix / 全量 |
| 2.9 BLEU | §6.3 | 低资源 E2E 平均；不是 XSUM |
| 69.7 / 62.2 | Table 4 | E2E BLEU：完整前缀 / embedding-only 长度 10 |
| 10 / 200 | §7.1 | 前缀长度阈值：表格 / 摘要 |
| 0.2 / 0.3 h | §5.3 | 22K 样本每 epoch：Prefix / 全量微调 |

十二条口径提醒：

- **0.1% 是任务特定参数**，冻结基座仍要跑前向/反向；省的是梯度、优化器状态与每任务存储；
- **1000× 是存储口径，且是量级**；250K/345M 约 0.072%，500K/345M 约 0.145%；
- **「comparable」不是「全面更好」**；摘要有 1–2 个 ROUGE 点的退步，DART large 低 0.3；
- **前缀不是 token，也不是输入嵌入**；embedding-only 明显更差；
- **前缀占用上下文**；更长前缀对推理速度影响小，但占序列位置与 KV 缓存；
- **主结果没有误差棒**；0.1–0.5 BLEU 的差异不要过度解读；
- **WebNLG 的提升主要来自 Unseen**；Seen 列 prefix 反而略低；
- **不同任务用不同基座**；GPT-2 与 BART-large 不能直接横比；
- **XSUM 全量微调行来自 Lewis et al. (2020)**，不是论文重跑；
- **低资源 +2.9 BLEU 是 E2E 的**；不是所有任务；
- **外推优势不是 prefix 独有**；adapter 也有，机制未定论；
- **这是 2021 年的栈**；没有 GPT-3 规模化实验。

## 构建命令

```bash
cd paper_read/prefix-tuning-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Prefix-Tuning 论文精读：连续前缀的表达力、证据与边界` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 9 张表全部无横向溢出，最宽的表为 4 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5,370 汉字 / 9 表 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×880 ～ 1500×1140
```

## 发布方式

1. 用浏览器打开 `prefix-tuning-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：Prefix-Tuning: Optimizing Continuous Prompts for Generation，Xiang Lisa Li、Percy Liang，Stanford University，ACL 2021，arXiv:2101.00190v2（2021-01）；本文以 arXiv 版本为准。
- 文章：2026-12-08。
