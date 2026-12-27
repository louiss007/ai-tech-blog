# RoFormer 论文精读 — 公众号单篇

`roformer-paper.md` / `roformer-paper.html` 是对 Su 等 2021 年论文《RoFormer: Enhanced Transformer with Rotary Position Embedding》的精读文章，单篇完整版，约 5,400 汉字。

文章的主线不是“RoPE 全面优于加法位置编码”，而是把它拆成一个范围明确的方法主张：把 q、k 乘上一个由绝对位置决定的旋转矩阵，使内积只依赖相对位置；不新增参数、保持范数，并且能接进线性注意力。论文的实验规模不大：WMT 英德只涨 0.2 BLEU，GLUE 三胜三负，中文长文本的 +1.5 是 512 到 1024 的内部增量。RoPE 的影响力主要来自方法本身，而不是这篇论文的实验证据。

文章也拆了几个容易被转述带偏的点：

- **WMT 的 27.3 → 27.5 只涨 0.2。** 单次运行、没有方差，也没有 big 模型。
- **GLUE 是 3 胜 3 负，不是全面领先。** SST-2 −2.8、QNLI −2.5、MNLI −4.4/−3.6。
- **QQP 的 +15.2 口径存疑。** BERT 的 71.2 是原论文 F1，RoFormer 的 86.4 更像 accuracy。
- **BERT 一列与 BERT 原论文逐项相同。** RoFormer 却是 100k 步自建预训练，两边不是同一预算。
- **中文 +1.5 是内部增量。** 69.79 − 68.29 = 1.50；对 WoBERT 是 +1.69，不是论文写的 1.5。
- **长期衰减是平均上界。** 不是每一对 token 的分数单调下降，曲线会振荡。
- **长度灵活不等于零样本外推。** 论文的 Table 4 是在 512 / 1536 之间换长度训练，不是 train short, test long。
- **BERT 的 “sinusoidal” 是论文笔误。** BERT-base 实际用可学习位置表。

## 文件说明

| 文件 | 说明 |
|---|---|
| `roformer-paper.md` | 公众号正文源稿，唯一事实来源 |
| `roformer-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-position-injection.svg` | 绝对位置、相对位置、RoPE 三种注入方式 |
| `images/fig02-rope-2d.svg` | 二维旋转与相对角度 |
| `images/fig03-frequency-schedule.svg` | d/2 个频率的几何递减与维度配对 |
| `images/fig04-long-term-decay.svg` | 平均 \|S_j\| 随相对距离的衰减 |
| `images/fig05-evidence.svg` | WMT / GLUE / CAIL 三组实验 |
| `images/*.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽出纯文本，供核对数字 |
| `source/paper_ar5iv.html` | ar5iv HTML 快照；不是发布物 |
| `source/paper_clean.txt` | 由 ar5iv 抽出的纯文本；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个关键数字 |
| 01 | 位置编码三条路线；绝对位置、Shaw、Transformer-XL、T5、DeBERTa |
| 02 | 内积约束：f_q、f_k 可含绝对位置，内积只含 n − m |
| 03 | 二维复数推导；径向不变、角度等差；旋转矩阵 |
| 04 | d/2 个二维子空间；θ_i 频率表；式 (16) 与块对角矩阵 |
| 05 | 逐元素实现；相邻配对 vs 前后半拆；只作用于 q、k |
| 06 | 性质一：内积只依赖相对位置；长度灵活≠零样本外推 |
| 07 | 性质二：长期衰减；Abel 变换与平均上界 |
| 08 | 性质三：线性注意力兼容；分母不旋转、权重不严格归一 |
| 09 | WMT14 英德；27.3 vs 27.5 |
| 10 | BERT 预训练与 GLUE；3 胜 3 负；QQP 与 BERT 列的口径 |
| 11 | Performer + RoPE；有位置 vs 无位置 |
| 12 | 中文 34GB 分阶段预训练；CAIL2019-SCM |
| 13 | 八条边界 |
| 14 | 影响：主流模型采用、长度扩展研究线、三个误读 |
| 15 | 三句话结论 |
| 参考文献 | 28 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 27.3 / 27.5 | Table 1 | WMT14 英德，Transformer-base / RoFormer |
| +0.2 | §4.1.3 | WMT 增量；单次运行、无方差 |
| 100k | §4.2.2 | BERT 预训练步数 |
| 88.9 / 89.5 | Table 2 | MRPC，BERT / RoFormer |
| 93.5 / 90.7 | Table 2 | SST-2，BERT / RoFormer |
| 90.5 / 88.0 | Table 2 | QNLI，BERT / RoFormer |
| 85.8 / 87.0 | Table 2 | STS-B，BERT / RoFormer |
| 71.2 / 86.4 | Table 2 | QQP，BERT / RoFormer；口径存疑 |
| 84.6/83.4 / 80.2/79.8 | Table 2 | MNLI m/mm，BERT / RoFormer |
| 34GB | §4.5.2 | 中文预训练语料 |
| 8,964 | §4.5.3 | CAIL2019-SCM 三元组数 |
| 67.77 / 68.10 / 68.29 / 69.79 | Table 5 | BERT-512 / WoBERT-512 / RoFormer-512 / RoFormer-1024 测试集 |
| 1.50 / 1.69 | Table 5 | RoFormer 512→1024 增量 / 对 WoBERT 的差值 |
| 1 / 1.15×10^-4 | §3.2.2 | d=128 时 θ_1 / θ_64 |
| 10000 | §3.2.2 | 频率表的 base |
| 37k | §4.1.2 | 英德联合 BPE 词表 |
| 4.5M | §4.1.1 | 英德句对 |
| 8×V100 | §4 | 两台云服务器，各 4 张 |
| 12 / 768 / 12 | §4.4.1 | Performer 层数 / 维度 / 头数 |
| 512 / 1536 | Table 4 | 中文预训练的两个主要最大长度 |

口径提醒：

- **27.5 − 27.3 才是同一口径。** 单次运行，0.2 BLEU 可能落在噪声里。
- **GLUE 不是同预算对比。** BERT 一列与 BERT 原论文逐项相同，RoFormer 是 100k 步自建预训练。
- **QQP 的 +15.2 可能是 F1 vs accuracy。** 引用前先确认指标。
- **CAIL 的 1.5 是 RoFormer 512→1024 的增量。** 对 WoBERT 是 1.69；论文的措辞不严谨。
- **Table 4 不是受控消融。** 各阶段步数、batch、顺序都不同，长度与准确率不能直接因果化。
- **长期衰减是平均上界。** 不是逐对单调，softmax 后仍可能关注远处。
- **Performer 基线没有位置编码。** 这组是“有位置 vs 无位置”，不是“RoPE vs 其他位置编码”。

## 构建命令

```bash
cd paper_read/roformer-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`playwright`（Chromium）。`build_wechat.py` 还依赖 `pygments`；`extract_paper.py` 依赖 `bs4` 和 `lxml`。

## 发布检查

- 标题单行，没有 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 7 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 代码块最长行不超过 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 28 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5,400 汉字 / 7 表 / 30 代码块 / 5 图 / 28 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `roformer-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和 5 张图没有横向滚动。

## 版本

- 论文：RoFormer: Enhanced Transformer with Rotary Position Embedding，Jianlin Su、Yu Lu、Shengfeng Pan、Ahmed Murtadha、Bo Wen、Yunfeng Liu，追一科技（深圳）；arXiv:2104.09864，2021-04-20 首次提交，2023-11-08 更新。
- 文章：2026-12-12。
