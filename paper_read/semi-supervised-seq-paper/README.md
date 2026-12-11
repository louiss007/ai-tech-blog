# Semi-supervised Sequence Learning 论文精读 — 公众号单篇

`semi-supervised-seq-paper.md` / `semi-supervised-seq-paper.html` 是对论文《Semi-supervised Sequence Learning》的精读文章，单篇完整版，约 11,600 汉字。

文章的主线不是“这是一篇被 ULMFiT 引用的老论文”，而是把它拆成一个有范围的方法主张：用**同域**无标签文本，以“预测下一个词”（LM-LSTM）或“读入整篇再重建整篇”（SA-LSTM）为目标预训练 LSTM，再把词嵌入和循环权重一起放到有标签分类任务上全量微调；预训练显著稳定了长文档上的 LSTM 训练，并在四个文本数据集上追平或超过此前最好结果。但“追平或超过”是按每个数据集的最佳配置算的，不是同一个方法。

文章也拆了几个容易被转述带偏的点：

- **Table 1 的“SA-LSTM”不是同一种配置。** IMDB 的 7.24% 是普通 SA-LSTM；Rotten Tomatoes 的 16.7% 额外用了 790 万条 Amazon 影评；DBpedia 的 1.19% 是三层 SA-LSTM 加 linear label gain。
- **普通 SA-LSTM 在两个数据集上并不如此前最好。** RT 上普通 SA 是 20.3%，输给 CNN-non-static 的 18.5%；DBpedia 上普通 SA 是 2.34%，输给 Large ConvNet 的 1.73%。
- **LM-LSTM 的数字前后矛盾。** 正文说 8.98%，Table 2 写 7.64%；引用时以表格为准，但要标注矛盾。
- **linear label gain 极不稳定。** DBpedia 上把普通 LSTM 从 13.64% 降到 1.32%；20 Newsgroups 上把 18.0% 变成 71.6%；IMDB 上也让 SA-LSTM 从 7.24% 变成 9.17%。
- **所有结果都是单次运行。** 论文没有报告多次运行的均值或方差；IMDB 的 0.18 个百分点约等于 45 篇文档，RT 的 1.8 个百分点约等于 19 篇文档，都可能是噪声。
- **同域预训练，不是通用预训练。** 基础结果都用目标数据集自己的无标签文本；这和 ULMFiT 的“通用语料预训练 + 目标域微调”是不同设定。
- **“五个 benchmark 全部超过此前最好”是过度概括。** CIFAR-10 上 18.0% 只超过 Conv DBN 的 21.1%，远不及 SOTA 卷积网络；DBpedia 上普通 SA 也没有超过 Large ConvNet。
- **截断 BPTT 只有 400 步。** 前向完整读入、不截断，但反向只回传序列末尾 400 步；长文档的“重建整篇”要打折扣。

## 文件说明

| 文件 | 说明 |
|---|---|
| `semi-supervised-seq-paper.md` | 公众号正文源稿，唯一事实来源 |
| `semi-supervised-seq-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-pipeline.svg` | 整体流程：预训练 → 微调 → 评测 |
| `images/fig02-lm-vs-sa.svg` | LM-LSTM 与 SA-LSTM 的结构对比 |
| `images/fig03-linear-label-gain.svg` | linear label gain 的权重爬升 |
| `images/fig04-main-results.svg` | 四个文本数据集的主结果 |
| `images/fig05-stability.svg` | 普通 LSTM 与预训练 LSTM 的稳定性示意 |
| `images/fig06-rt-unlabeled.svg` | RT 的无标签数据阶梯 |
| `images/fig07-dbpedia-variants.svg` | DBpedia 各变体与 headline 的关系 |
| `images/fig08-boundaries.svg` | CIFAR-10 跨模态与 linear gain 的不稳定 |
| `images/fig09-lineage.svg` | 从 word2vec 到 GPT/BERT 的演化 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽出纯文本，供核对数字 |
| `source/paper_ar5iv.html` | ar5iv HTML 快照；不是发布物 |
| `source/paper_clean.txt` | 由 ar5iv 抽出的纯文本，用于核对数字；不是发布物 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、十个概念、结构地图、关键数字 |
| 01 | 2015 年 LSTM 为什么还不好用；词向量、Paragraph Vectors、Skip-Thought |
| 02 | 方法一：循环语言模型 LM-LSTM |
| 03 | 方法二：序列自编码器 SA-LSTM；权重共享；400 步截断 BPTT |
| 04 | 三个辅助技巧：linear label gain、joint training、输出位置 |
| 05 | 五个数据集、预处理、预训练配方、逐数据集 dropout |
| 06 | Table 1 主结果；相对/绝对降幅；“最佳配置”口径 |
| 07 | IMDB：稳定性证据、LM-LSTM 数字矛盾、0.18 个点的噪声 |
| 08 | Rotten Tomatoes：无标签数据阶梯、外部 Amazon 数据、与 Socher 的对比 |
| 09 | 20 Newsgroups：长文本、LM 略好于 SA、linear gain 翻车 |
| 10 | DBpedia：字符级、headline 不是 vanilla SA、三层 + linear gain |
| 11 | CIFAR-10：LM 跨模态、SA 无增益、远不及 SOTA 卷积 |
| 12 | 十六条批判性阅读口径；Table 1、方差、截断 BPTT、同域预训练 |
| 13 | 历史位置：seq2seq → 本文 → ULMFiT/GPT/BERT；留下了什么、没解决什么 |
| 14 | 十条工程判断 + 一条“没有同域数据怎么办” |
| 15 | 关键数字速查 + 三句话结论 |
| 参考文献 | 35 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 25,000 / 50,000 / 25,000 | §4.1 | IMDB 有标签训练 / 无标签训练 / 测试 |
| 10,662 | §4.2 | Rotten Tomatoes 文档数，80/10/10 切分 |
| 11,293 / 7,528 | §4.3 | 20 Newsgroups 训练 / 测试 |
| 560,000 / 70,000 | §4.4 | DBpedia 训练 / 测试 |
| 60,000 / 10 | §4.5 | CIFAR-10 图像数 / 类别数 |
| 约 500K / 128 | §4 | 预训练步数 / batch size |
| 400 | §4 | 截断 BPTT 的步数窗口 |
| 1,024 / 512 / 512 | §4.1 | IMDB 记忆单元 / 输入嵌入 / 分类隐藏层 |
| 512 / 128 | §4.4 | DBpedia 两层 LSTM 隐藏 / 字符嵌入 |
| 80% / 95% / 70% | §4.1–4.3 | IMDB / RT / 20NG 输入维度 dropout |
| 50% / 75% | §4.2–4.3 | RT / 20NG 词 dropout |
| 7.24% / 7.42% | Table 1、2 | IMDB SA-LSTM / Paragraph Vectors |
| 16.7% / 18.5% | Table 1、4 | RT SA-LSTM（加 Amazon）/ CNN-non-static |
| 15.6% / 15.3% | Table 1、6 | 20NG SA-LSTM / LM-LSTM |
| 1.19% / 2.34% / 1.74% | Table 1、7 | DBpedia 三层 SA + linear gain / 普通 SA / Large ConvNet |
| 20.3% / 18.6% / 16.7% | Table 4 | RT 普通 SA / 加 IMDB / 加 Amazon |
| 13.50% / 7.64% / 8.98% | Table 2、§4.1 | IMDB 普通 LSTM / LM-LSTM 表格 / LM-LSTM 正文 |
| 71.6% | Table 6 | 20NG 普通 LSTM + linear gain |
| 14.70% | Table 2 | IMDB SA-LSTM + joint training |
| 18.0% / 21.1% | Table 8 | CIFAR-10 两层 LM-LSTM / Conv DBN |
| 790 万 / 215,154 | §4.2 | Amazon 影评数 / Socher 等额外标注短语数 |

口径提醒：

- **Table 1 是“每个数据集最佳配置”的汇总。** IMDB 是普通 SA-LSTM；RT 加了 790 万条 Amazon 影评；DBpedia 是三层 + linear gain。
- **普通 SA-LSTM 在 RT 和 DBpedia 上都不如此前最好。** RT 20.3% 对 18.5%；DBpedia 2.34% 对 1.73%。
- **LM-LSTM 的 8.98% 与 7.64% 是论文内部矛盾。** 引用以表格为准，但要标注正文不一致。
- **linear label gain 不是通用技巧。** DBpedia 上极有效，20NG 上灾难性失效，IMDB 上也变差。
- **joint training 在 IMDB 上明显更差。** 7.24% 变成 14.70%。
- **单次运行、无方差。** IMDB 的 0.18 个点约 45 篇文档；RT 的 1.8 个点约 19 篇文档。
- **同域预训练，不是通用预训练。** 基础结果都用目标数据集自己的无标签文本。
- **截断 BPTT 400 步。** 前向完整读入，反向只优化尾部 400 步。
- **“五个 benchmark 全部超过”过宽。** CIFAR-10 远不及 SOTA 卷积；DBpedia 普通 SA 也输。
- **计算成本未报告。** 约 50 万步 × 128，无法做同算力比较。
- **“记住输入 / 梯度捷径”是假设。** §2 明确写 hypothesis，没有探测实验支持。
- **DBpedia 此前最好 1.74% 与 Table 7 的 1.73% 有小口径不一致。** 差 0.01，不影响结论。

## 构建命令

```bash
cd paper_read/semi-supervised-seq-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`playwright`（Chromium）。`build_wechat.py` 还依赖 `pygments`；`extract_paper.py` 依赖 `bs4` 和 `lxml`。

## 发布检查

- 标题 `Semi-supervised Sequence Learning 精读：预训练 + 微调的史前史` 在 375px / 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 17 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 35 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,600 汉字 / 17 表 / 9 图 / 35 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×850 ～ 1500×950
```

## 发布方式

1. 用浏览器打开 `semi-supervised-seq-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Semi-supervised Sequence Learning，Andrew M. Dai、Quoc V. Le，Google Inc.；arXiv:1511.01432（2015-11-04 首次提交）；NIPS 2015。
- 文章：2026-12-08。
