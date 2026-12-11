# Sparse Upcycling 论文精读 — 公众号单篇

`sparse-upcycling-paper.md` / `sparse-upcycling-paper.html` 是对论文《Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints》的精读文章，单篇完整版，约 7,400 汉字。

文章的主线不是“MoE 更强”，而是“当你只有稠密检查点和有限预算时，怎样把沉没成本变成稀疏容量，边界又在哪里”。前半程拆手术：复制非 MLP 参数，每隔一层把 MLP 展开成 E 个复制专家，路由器随机初始化，再按原超参继续训练。中间拆旋钮：Expert Choice 路由、MoE 层数、专家数、容量因子，以及视觉与语言不完全通用的两项设置（优化器状态复用、路由权重归一化）。后半程拆证据：视觉和语言的上游/下游曲线、与从零训练 MoE 的对比、与 dense upcycling 的对比，以及一整节消融。

文章也拆了几个容易被转述带偏的点：

- **“约 50%”是额外训练算力相对原始稠密预训练成本的比例，不是总算力减半。** 原始稠密训练的成本已经沉没、不重复计入；
- **upcycling 的总参数随专家数增长，不是“小模型”。** T5-Base 从 248M 到 2.00B，ViT-B/16 从 100M 到 978M，约 8–11 倍；
- **“超过 continued dense”只在 +10% 到 +60% 的额外预算区间最有效。** 预算超过 100% 时，从零训练的 MoE 可能追平；
- **C=1 时每 token FLOPs 与稠密接近，C=2 时大约翻倍。** 公平比较是“质量 vs 计算”，不是“免费变强”；
- **复制专家是有限预算下的捷径，不是永久优势。** 随机初始化的专家在预算足够大时会追平；
- **配方不跨模态通用。** 优化器状态复用和权重归一化对视觉有效，对语言无效甚至有害；
- **初始掉点不可避免。** 路由器随机初始化；论文证明它能恢复，但没有保证所有设置都不掉；
- **实验范围有限。** 视觉只有 JFT300M，语言只有 C4 + SuperGLUE；没有多模态、语音、强化学习；
- **具体数字依赖起点和预算点。** “13% vs 58%”是 ViT-B/16 的例子；“1.5–2 分、46%/55%”是 T5 的引言例子；
- **图 1–6 按论文表格和文字重绘，曲线是示意图，不是原始训练日志。**

## 文件说明

| 文件 | 说明 |
|---|---|
| `sparse-upcycling-paper.md` | 公众号正文源稿，唯一事实来源 |
| `sparse-upcycling-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-upcycling-surgery.svg` | 稠密块 vs upcycled MoE 块；复制专家与随机路由器 |
| `images/fig02-expert-choice.svg` | 同一路由矩阵：Top-K 行选 vs Expert Choice 列选 |
| `images/fig03-quality-cost.svg` | 质量 vs 额外训练时间；13% vs 58% |
| `images/fig04-vs-scratch.svg` | upcycling vs 从零 MoE vs dense upcycling |
| `images/fig05-ablations.svg` | 容量因子、专家数、MoE 层数三个旋钮 |
| `images/fig06-lineage.svg` | upcycling 在 MoE 谱系里的位置 |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2212.05055 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | 稠密训练成本、MoE 数据饥渴、两个场景、与 warm start / 剪枝的区别 |
| 02 | 模型手术步骤；Expert Choice 公式；函数保持直觉；为什么复制 MLP |
| 03 | 七个旋钮；EC vs Top-K；分组大小；视觉/语言差异 |
| 04 | 模型规模表；训练与并行；视觉/语言结果；对比从零训练与 dense upcycling |
| 05 | 初始掉点机制；权重归一化例子；消融表；Table 2/3；负结果 |
| 06 | 14 条边界 + 一个工程判断清单 |
| 07 | MoE 谱系；四条继承关系；CLIP-UP / MoLEx / STAPLE 等后续 |
| 08 | 三句话结论 |
| 参考文献 | 18 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 约 50% | Abstract | 达到超过稠密对照的质量，所需额外算力约为原始稠密预训练成本的一半 |
| +10%–+60% | §1 | upcycling 最有效的额外预算区间 |
| 约 120% | Figure 4 / §4.2.1 | 从零训练的 MoE 语言模型追平 upcycled 所需预算 |
| 13% vs 58% | §1 | ViT-B/16 在 ImageNet 10-shot 提升 1 点：upcycling vs 稠密继续 |
| 1.5–2 分 / 46%,55% | §1 | upcycled T5-Large / Base 在 SuperGLUE 上的引言例子 |
| 248M → 2.00B | Table 1 | T5-Base 稠密 → 稀疏；32 专家，6/12 层 |
| 783M → 7.22B | Table 1 | T5-Large 稠密 → 稀疏；32 专家，12/24 层 |
| 2.85B → 26.26B | Table 1 | T5-XL 稠密 → 稀疏；32 专家，12/24 层 |
| 100M → 978M | Table 1 | ViT-B/16 稠密 → 稀疏 |
| 32 / C=2 | §3.1 | 默认专家数 / 容量因子 |
| 4096 / 0.02 | §A.1.1 | 最大路由分组大小 / 路由器初始化标准差 |
| 79.23 vs 77.05 | Table 5 | +61% 预算下 Upcycling Base vs 稠密 Base 的 SuperGLUE |
| 74.45 vs 79.23 | Table 5 | +61% 预算下从零 MoE vs upcycling 的 SuperGLUE |

口径提醒：

- “约 50%”是追加算力相对原始稠密成本的比例，不是总 FLOPs 或总参数减半；
- 总参数约是稠密的 8–11 倍，显存和总参数随专家数增长；
- C=1 时每 token FLOPs 与稠密接近；C=2 时约翻倍；
- upcycling 在 +10%–+60% 最有效；预算超过 100% 时从零训练可能追平；
- 视觉与语言的配方不完全通用：优化器状态复用、权重归一化只对视觉有效；
- 实验只覆盖 JFT300M、C4、SuperGLUE，以及 ImageNet 的 10-shot / 全量微调；
- 图 1–6 是示意图，曲线按论文表格和文字重绘，不是原始训练日志。

## 构建命令

```bash
cd paper_read/sparse-upcycling-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 9 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 2 个，行宽 ≤ 50；
- 文末 `## 参考文献` 共 18 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,428 汉字 / 9 表 / 2 代码块 / 6 图 / 18 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1180；fig02 1500×1180；fig03 1500×1140
fig04 1500×1080；fig05 1500×1080；fig06 1500×1160
```

## 发布方式

1. 用浏览器打开 `sparse-upcycling-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Sparse Upcycling: Training Mixture-of-Experts from Dense Checkpoints，ICLR 2023，arXiv:2212.05055v2
- 文章：2026-12-10
