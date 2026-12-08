# CoVe 论文精读 — 公众号单篇

`cove-paper.md` / `cove-paper.html` 是对论文《Learned in Translation: Contextualized Word Vectors》的精读文章，单篇完整版，约 7,730 汉字。

文章的主线不是“用翻译编码器就能全面刷榜”，而是把它拆成一个有条件的结果：CoVe-L 在 7 项任务的验证集上都优于 GloVe，但测试集只有 SST-5 和 SNLI 达到 SOTA，领先 0.6 和 0.1 个百分点；SQuAD 只报验证集，没有提交测试；全篇没有报告方差或显著性检验。

文章也拆了几个容易被转述带偏的点：CoVe 不是新的词向量表，而是 MT 编码器的 token 级输出；论文始终把 CoVe 与 GloVe 拼接，没有“只用 CoVe”的消融；小翻译模型（CoVe-S）在 IMDb、TREC-6、SNLI 上是负增益；主表缺少 GloVe+Char 完整基线，CoVe 在最强基线之上的增量只有图形证据；SQuAD 的 DCN+Char 基线数值与 DCN 原论文单模型 dev 完全相同，而 DCN 原文只用了 GloVe，这个标签需要打问号。

## 文件说明

| 文件 | 说明 |
|---|---|
| `cove-paper.md` | 公众号正文源稿，唯一事实来源 |
| `cove-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-pipeline.svg` | 两段式流程：翻译预训练 + 下游冻结迁移 |
| `images/fig02-static-contextual.svg` | 静态 GloVe 与上下文 CoVe 的对比 |
| `images/fig03-mt-lstm.svg` | MT-LSTM 的双向结构、注意力解码器与训练细节 |
| `images/fig04-concatenation.svg` | 逐 token 的 300 + 600 = 900 维拼接 |
| `images/fig05-bcn.svg` | BCN 的 biattention、条件化与池化流程 |
| `images/fig06-gains.svg` | 7 项任务的验证集增益与测试集 SOTA 情况 |
| `images/fig07-data.svg` | CoVe-S/M/L 的数据量对照与 skip-thought 对照 |
| `images/fig08-lineage.svg` | CoVe → ELMo → GPT/BERT 的谱系位置 |
| `images/fig09-checklist.svg` | 复现 CoVe 前的五个问题 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |
| `source/paper.txt` | 由 PDF 转出的纯文本，用于核对数字；不是发布物 |
| `source/abs.html` | arXiv 摘要页快照；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | ImageNet-CNN 类比；静态词向量；context2vec / skip-thought / TagLM |
| 02 | MT-LSTM 的结构、注意力解码器、训练细节与三个数据规模 |
| 03 | CoVe 的定义、四个属性、四个易混点与成本 |
| 04 | BCN 的 biattention 与条件化；DCN 只换输入 |
| 05 | 七个数据集、下游超参、验证/测试协议 |
| 06 | 验证集两张表、增量表、测试集 SOTA 表、SQuAD 表 |
| 07 | 翻译数据量、字符 n-gram、skip-thought 三组对照 |
| 08 | 四条机制解释 + 十条证据边界 + 转述偏差表 |
| 09 | CoVe / ELMo / GPT / BERT 的谱系与异同 |
| 10 | 五条工程判断 + 十条复现清单 |
| 11 | 三句话结论 |
| 参考文献 | 33 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 600 | §4 | CoVe 每个 token 的维度，双向 2 × 300 |
| 900 | §4 | 与 300 维 GloVe 拼接后的输入维度 |
| 3 万 / 21 万 / 700 万 | §7 | Multi30k / IWSLT / WMT 2017 句对 |
| 38.5 / 25.54 / 28.96 | §8.1 | 三个 MT-LSTM 的 BLEU，测试集不同 |
| +2.7 | Table 2 | SST-2 验证集相对 GloVe 的增益 |
| +3.5 | Table 2 | SQuAD 验证集 F1 相对 GloVe 的增益 |
| 53.7 vs 53.1 | Table 4 | SST-5 测试集，本文 vs NTI |
| 88.1 vs 88.0 | Table 4 | SNLI 测试集，本文 vs 600D ESIM |
| 71.3 / 79.9 | Table 3 | SQuAD 验证集 EM / F1 |
| 65.4 / 75.6 | Table 3 | DCN+Char 基线，数值等于 DCN 原论文单模型 dev |
| 4800 | Table 5 | skip-thought 句向量维度 |

八条口径提醒：

- **“7 项都涨”是验证集**：测试集只有 SST-5 和 SNLI 达到 SOTA，其余四项都没有夺冠。
- **SOTA 领先很小**：0.6 和 0.1 个百分点；SNLI 测试集 10,000 条，0.1 个点约等于 10 条样本。
- **没有方差**：论文没有 seeds、均值、方差或显著性检验；小差距可能落在运行噪声里。
- **CoVe-S 会伤**：IMDb −0.5、TREC-6 −0.2、SNLI −0.4；小翻译模型不一定帮上忙。
- **没有 GloVe+Char 完整基线**：主表缺这一列，CoVe 在最强基线之上的增量只有 Figure 3b 的图形证据。
- **SQuAD 只报验证集**：论文明确没有提交测试；DCN+Char 的 65.4/75.6 与 DCN 原论文单模型 dev 完全相同，而 DCN 原文只用了 GloVe。
- **CoVe 需要平行语料**：这是它和 ELMo 最大的区别；没有平行语料时，方法前提不成立。
- **SQuAD 是 F1，分类任务是准确率**：两类指标不能混在一起平均；“平均 +1.5”是 7 项任务的简单平均，包含 F1 和准确率。

## 构建命令

```bash
cd paper_read/cove-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `CoVe 精读：在翻译里学到的上下文词向量` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 16 张表全部 ≤ 5 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 33 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,730 汉字 / 16 表 / 9 图 / 33 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1200 ～ 1500×1400
```

## 发布方式

1. 用浏览器打开 `cove-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Learned in Translation: Contextualized Word Vectors，Bryan McCann、James Bradbury、Caiming Xiong、Richard Socher，Salesforce Research；arXiv:1708.00107，v1 2017-08-01，v2 2018-06-20；NIPS 2017。
- 文章：2026-12-05。
