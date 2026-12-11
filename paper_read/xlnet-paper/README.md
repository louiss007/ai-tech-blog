# XLNet 论文精读 — 公众号单篇

`xlnet-paper.md` / `xlnet-paper.html` 是对论文《XLNet: Generalized Autoregressive Pretraining for Language Understanding》的精读文章，单篇完整版，约 6,700 汉字。

文章的主线不是“又一个更大的 BERT”，而是三个相互咬合的设计：**排列语言模型**把固定的从左到右分解换成在所有分解顺序上取期望，从而在不引入 `[MASK]` 的前提下学到双向上下文；**双流自注意力**把 content 与 query 分开，解决“预测目标位置时不能偷看目标内容”的矛盾；**Transformer-XL 集成**用段级 memory 和相对位置编码把长上下文能力带进预训练。

文章也拆了几个容易被转述带偏的点：

- **排列的是分解顺序，不是输入序列。** 输入 token 的物理顺序和位置编码都不变，靠注意力掩码实现不同的分解顺序。
- **“20 项任务”是合计口径。** 按结果表数，大致是 SQuAD 两项、RACE、7 个文本分类、GLUE 9 项和 ClueWeb；WNLI 只在多任务 ensemble 一栏有数。
- **公平对比用的是 13GB 的 wikibooks 版本。** 不是 32.89B 子词的全量模型；这张表回答的是“同数据同超参下目标函数值多少”。
- **3.3B 词和 32.89B 子词不能直接相除。** BERT 的单位是 word，XLNet 的单位是 SentencePiece 子词，只能说量级差异明确。
- **XLNet 也做部分预测。** 它和 BERT 的差别不是“是否部分预测”，而是“目标之间是否独立”；K=6 时约 1/6 的 token 被预测。
- **NSP 在 XLNet 里被去掉了。** 消融中加回 NSP 后 RACE 略升 0.10，但 SQuAD2.0 F1 掉 1.15，没有稳定收益。
- **RTE 和 MRPC 单模型略低于 RoBERTa。** 论文的措辞是 “generally outperforms”，不是每个单元格都赢。
- **SQuAD1.1 测试成绩来自旧版本。** 论文说明最新模型提交一个多月后仍未拿到官方测试结果。

## 文件说明

| 文件 | 说明 |
|---|---|
| `xlnet-paper.md` | 公众号正文源稿，唯一事实来源 |
| `xlnet-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-objectives.svg` | 三种预训练目标的属性对照 |
| `images/fig02-permutation.svg` | 排列顺序与注意力掩码 |
| `images/fig03-two-stream.svg` | content / query 双流更新 |
| `images/fig04-partial-prediction.svg` | 部分预测与更密的依赖信号 |
| `images/fig05-transformer-xl.svg` | 段级 memory 与相对位置/段编码 |
| `images/fig06-results.svg` | 公平对比哑铃图与全量数据柱状图 |
| `images/*.png` | 6 张 2x PNG，宽 1500（双流图为 1500×1160） |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个关键数字、三个口径 |
| 01 | AR 与 AE 的取舍：独立性假设、输入噪声、双向上下文 |
| 02 | 排列语言模型：目标函数、只换分解顺序、与 orderless NADE 的区别 |
| 03 | 双流自注意力：目标感知分布、两套表示、初始化与更新、微调时丢弃 query |
| 04 | 部分预测：切点 c、K=6、span-based、`[New, York]` 例子 |
| 05 | Transformer-XL：相对位置、段级 memory、多段输入、相对段编码、去掉 NSP |
| 06 | 数据与算力：32.89B 子词、512 张 TPU v3、5.5 天、双向数据管道 |
| 07 | 公平对比：同数据同超参下 11 项全赢 BERT |
| 08 | 放大结果：SQuAD、RACE、ClueWeb、文本分类、GLUE；两条观察与口径 |
| 09 | 消融：排列目标与 Transformer-XL 各值多少；memory、span、双向数据、NSP |
| 10 | 依赖覆盖的形式化分析：J_BERT 与 J_XLNet、Thom Yorke 例子 |
| 11 | 注意力模式：4 种共有 + 3 种独有；定性分析的边界 |
| 12 | 九条边界：采样近似、部分预测、复杂度、算力、512、英文、定位、评测、后续模型 |
| 13 | 影响：目标设计空间、双流注意力、工程组件扩散 |
| 14 | 三句话结论 |
| 参考文献 | 22 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 20 | 摘要 | 超过 BERT 的任务数；按结果表合计 |
| 32.89B | 3.1 节 | 五部分语料的子词总数 |
| 512 / 5.5 天 | 3.1 节 | TPU v3 芯片数 / 训练时长；500K 步、batch 8192 |
| 11 / 11 | 表 1 | 公平对比中 XLNet 领先的数据集数 |
| +7.2 | 表 1 | RTE 绝对提升，最大的一项 |
| 90.689 | 表 3 | SQuAD2.0 测试 F1；RoBERTa 89.795，BERT 83.061 |
| 95.080 | 表 3 | SQuAD1.1 测试 F1（旧版本） |
| 85.4 | 表 2 | RACE 总准确率；RoBERTa 83.2，BERT 72.0 |
| 66.66 / 64.3 | 表 6 | 消融 RACE：XLNet-Base K=6 / BERT-Base |
| 80.98 / 76.30 | 表 6 | 消融 SQuAD2.0 F1：XLNet-Base K=6 / BERT-Base |

口径提醒：

- 公平对比的 BERT 是三种变体里最好的：原始 BERT、whole word masking、去掉 NSP；
- 表 1 的 SQuAD 列是 EM/F1，其余是准确率；MNLI 只报单值，未分 m/mm；
- 全量数据对比排除了 ALBERT，因为 hidden size 从 1024 加到 2048/4096，算力不可比；
- GLUE 多任务 ensemble 只在 MNLI、SST-2、QNLI、QQP 上联合训练，QNLI 的 99.0 是单任务结果；
- K=6 与 K=7 各有胜负：K=6 的 RACE 更好，K=7 的 SQuAD2.0 F1 更好，论文最终选 K=6。

## 构建命令

```bash
cd paper_read/xlnet-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 11 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 22 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,700 汉字 / 11 表 / 14 代码块 / 6 图 / 22 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500（双流图为 1500×1160）
```

## 发布方式

1. 用浏览器打开 `xlnet-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：XLNet: Generalized Autoregressive Pretraining for Language Understanding，NeurIPS 2019，arXiv:1906.08237
- 文章：2026-12-10
