# decaNLP 论文精读 — 公众号单篇

`decanlp-paper.md` / `decanlp-paper.html` 是对论文《The Natural Language Decathlon: Multitask Learning as Question Answering》的精读文章，单篇完整版，约 11,800 汉字。

文章的主线不是“一个模型打败十个模型”，而是“把任务写成自然语言问题”这条统一路线能走多远。论文用十个公开数据集、约 188 万条训练样本，把所有任务改写成 (context, question, answer) 三元组，训练一个没有任务专用模块的 MQAN；再用 decaScore 把十个指标相加，比较单任务与多任务、完全联合与课程/反课程、领域适应与零样本。文章保留了论文的负结果（WikiSQL −13.9、IWSLT −11.8）、口径限制（验证集与测试集混用、单任务 decaScore 未定义、MWSC 只有 100 条测试样本）和证据边界（“零样本”其实是新领域、新标签、新关系三种不同的事）。

## 文件说明

| 文件 | 说明 |
|---|---|
| `decanlp-paper.md` | 公众号正文源稿，唯一事实来源 |
| `decanlp-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-ten-tasks-one-format.svg` | 十个任务与统一的问答格式 |
| `images/fig02-data-scale.svg` | 十个数据集训练样本数的对数刻度 |
| `images/fig03-mqan-architecture.svg` | MQAN 编码器与解码器 |
| `images/fig04-single-vs-multitask.svg` | 单任务与多任务逐任务对比 |
| `images/fig05-pointer-switch.svg` | 三种输出来源与任务偏好 |
| `images/fig06-curriculum.svg` | 五种训练策略的 decaScore |
| `images/fig07-transfer-zeroshot.svg` | 迁移与三类零样本证据 |
| `images/fig08-timeline.svg` | decaNLP 在统一 NLP 时间线上的位置 |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:1806.08730v1 PDF，用于核对数字；不是发布物 |
| `source/paper.txt` | 从 PDF 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个概念、论文结构与本文对应 |
| 01 | 2018 年任务专用模型的困境；迁移学习与多任务两条旧路；问答统一的赌注 |
| 02 | 十个任务、十个数据集、十个指标；decaScore 的等权相加与数据不平衡 |
| 03 | (context, question, answer) 三元组；问题作为任务说明；统一了什么、没统一什么 |
| 04 | MQAN：双 coattention 编码器、多指针生成器解码器、问题指针消融 |
| 05 | 训练配方：GloVe + 字符 n-gram、d=200、任务轮转、贪心解码 |
| 06 | 主结果：decaScore 571.7；十个单任务相加 586.1；逐任务三赢六输 |
| 07 | 多指针生成器学到了什么：上下文/问题/词表三种来源与任务偏好 |
| 08 | 课程与反课程：SQuAD 先行 571.7；先易后难 499.6；加更多热身任务无效 |
| 09 | 迁移与零样本：英到捷克/NER、SNLI、Amazon/Yelp、标签改名 |
| 10 | WikiSQL 单任务 SOTA；SQuAD 75.5 的口径；翻译/摘要仍是基线级 |
| 11 | 相关工作：迁移、多任务、灾难性遗忘、元学习；论文“第一”的限定 |
| 12 | 四种解释与证据强度：问题即任务、参数共享、指针偏置、任务覆盖 |
| 13 | 局限与口径：十八件事 |
| 14 | 后视镜：decaNLP 与 BERT、T5、UnifiedQA、FLAN/T0 的关系 |
| 15 | 工程清单：如果今天要复现或借鉴 |
| 16 | 关键数字与口径速查；十二条提醒；五个易误读数字；三个账本 |
| 参考文献 | 50 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 10 | 摘要 | 任务数；每个任务一个数据集 |
| 1,876,717 | 表 1 相加 | 十个训练集总样本数，约 188 万 |
| 0–1000 | §2 | decaScore 范围，十个 0–100 指标相加 |
| 571.7 | 表 2 | 最佳多任务 decaScore，SQuAD 先行 |
| 562.7 | 表 2 | 完全联合的 decaScore |
| 499.6 | 表 3 | 先易后难课程的 decaScore |
| 586.1 | 本文相加 | 十个单任务 +QPtr 之和，非论文数字 |
| 75.5 / 74.3 | 表 2 | SQuAD 单任务 / 多任务 nF1，验证集 |
| 25.5 / 13.7 | 表 2 | IWSLT 单任务 / 多任务 BLEU |
| 72.6 / 58.7 | 表 2 | WikiSQL 单任务 / 多任务 lfEM，验证集 |
| 72.4 / 80.4 | §4.1 | WikiSQL 测试集 lfEM / 执行准确率 |
| 71.7 / 78.5 | §4.1 | 此前 WikiSQL SOTA |
| 15.6 / 34.7 | 表 2 | QA-ZRE 单任务 / 多任务 cF1 |
| 87 / 62 | §4.3 | SNLI 微调 / 零样本 EM |
| 82.1 / 80.8 | §4.3 | Amazon / Yelp 零样本 EM |
| 50,000 | 附录 B | 生成词表大小 |
| 400 | 附录 B | 输入维度：GloVe 300 + 字符 100 |
| 200 / 150 / 3 | 附录 B | 内部维度 / FFN 隐层 / 注意力头数 |
| 400 | 附录 B | SQuAD 与 CNN/DM 的上下文截断 |
| 10,000 | 附录 B | batch token 预算 |
| 2.5e-3 | 附录 B | 峰值学习率，800 步 warmup |

十二条口径提醒：

- **571.7 是验证集 decaScore**：不是测试集；WikiSQL 的 72.4 才是测试集。
- **586.1 是本文相加**：论文没有单任务 decaScore；不要把它当成官方对照。
- **72.4 与 72.6 不是同一个数**：72.4 是 WikiSQL 测试集 lfEM，72.6 是表 2 验证集。
- **87% 不是零样本**：SNLI 微调后 87%，零样本是 62%。
- **34.7 不是“零样本关系抽取 SOTA”**：它是 +ACurr 的验证集 cF1，QA-ZRE 的零样本来自数据集构造。
- **“+11 F1”对不上表 2**：最高单任务 20.0，多任务 +QPtr 28.0，差 8.0；正文口径不明。
- **十个任务不等于十种能力**：每个任务一个数据集，数据集边界就是任务边界。
- **decaScore 等权**：MWSC 只有 100 条测试样本，也在总分里占 100 分。
- **任务级轮转不等于样本级等权**：80 条的 MWSC 与 84 万的 QA-ZRE 出 batch 频率相同。
- **“无任务专用模块”不等于无任务工程**：预处理仍是任务特定的。
- **没有方差**：每个单元格一个数，1–2 点差异可能是噪声。
- **贪心解码**：没有 beam search，生成任务分数可能偏低。

五个容易误读的数字：

- **571.7**：是 decaScore 总分，不是某个任务的分数，也不是百分比。
- **10,500×**：是 QA-ZRE 与 MWSC 的训练样本比，不是模型参数量比。
- **+19.1**：是 QA-ZRE 上多任务 +ACurr 相对单任务 +QPtr 的提升，不是相对 GPT-3 或 SOTA。
- **62%**：是 SNLI 零样本 EM，不是微调后的 87%，也不是三分类的“准确率上限”。
- **72.4**：是 WikiSQL 测试集 lfEM，不是执行准确率；执行准确率是 80.4。

## 构建命令

```bash
cd paper_read/decanlp-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `decaNLP：在 BERT 之前，把十个任务写成同一个问题` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 24 张表全部无横向溢出；最宽的表为 4 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 50 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,800 汉字 / 24 表 / 8 图 / 50 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，宽 1500
```

## 发布方式

1. 用浏览器打开 `decanlp-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：The Natural Language Decathlon: Multitask Learning as Question Answering，McCann、Keskar、Xiong、Socher，Salesforce Research，arXiv:1806.08730v1（2018-06-20）；首页标注 Preprint. Work in progress.
- 文章：2026-12-10。
