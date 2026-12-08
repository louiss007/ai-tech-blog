# HyperAgents 论文精读 — 公众号单篇

`hyperagents-paper.md` / `hyperagents-paper.html` 是对论文《HyperAgents》的精读文章，单篇完整版，正文约 1 万汉字，13 张表、11 张图、25 条文献。

文章的主线不是“AI 能不能智能爆炸”，而是论文给出的一个更窄、也更可检验的问题：**当任务能力与自修改能力不再对齐时，一个自我改进系统还能不能继续变强？** DGM 在 coding 里能“越改越会改”，靠的是“评估是写代码、改进也是写代码”这个巧合；HyperAgents 把 task agent 与 meta agent 合并成一个可编辑程序，让 meta 层也进入搜索空间，从而把这个巧合换成一种更一般的结构。

## 文件说明

| 文件 | 说明 |
|---|---|
| `hyperagents-paper.md` | 公众号正文源稿，唯一事实来源 |
| `hyperagents-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-dgm-vs-hyperagent.svg` | DGM 与 DGM-H 的结构对比 |
| `images/fig02-alignment.svg` | coding / 非 coding 的对齐假设 |
| `images/fig03-anatomy.svg` | hyperagent 的可编辑边界 |
| `images/fig04-loop.svg` | DGM-H 的循环与伪代码 |
| `images/fig05-parent-selection.svg` | 父代选择权重与归档树 |
| `images/fig06-domains.svg` | 四个域、五种对照 |
| `images/fig07-main-results.svg` | 主结果与消融 |
| `images/fig08-imp50.svg` | imp@50 跨域迁移 |
| `images/fig09-compounding.svg` | 跨域复利与 BetterGrader |
| `images/fig10-meta-capabilities.svg` | 六种自动出现的元认知设施 |
| `images/fig11-evidence.svg` | 证据边界 |
| `images/*.png` | 11 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 11 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2603.19461v2 原始 PDF，63 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | DGM 的固定指令生成器、对齐假设、无限上升问题 |
| 02 | agent / task agent / meta agent / hyperagent 的定义；与 DGM、ADAS、DGM-custom 的区别 |
| 03 | DGM-H 的四步循环、父代选择公式、可编辑/固定边界、多域同跑 |
| 04 | 四个域、五种对照、FM、成本、分阶段评测；三种验证逻辑 |
| 05 | 任务结果：coding 追平、审稿 0.710、机器人 0.372、消融 |
| 06 | imp@k 与跨域迁移：meta-only 0.620 vs task-only 0.100 |
| 07 | 200 次迭代的复利、ProofAutoGrader 0.670→0.700、BetterGrader 混淆矩阵 |
| 08 | 六种元认知设施：评估分析、追踪、记忆、偏见检测、算力感知、模板 |
| 09 | 父代选择可修改实验：0.428 / 0.491 / 0.532，重发明 UCB |
| 10 | 安全：沙箱、监督、偏见放大、评测 gaming |
| 11 | 证据边界、统计口径、十个易误读点 |
| 12 | 工程落地十条检查项 + 复现建议 |
| 13 | 结论：任务账、元账、证据账 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 0.140 → 0.340 | §5.1 | Polyglot 50 题训练子集，初始 agent → DGM-H |
| 0.084 → 0.267 | §5.1 | Polyglot 165 题全量，初始 agent → DGM-H |
| 0.142 → 0.307 | §5.1 | 原版 DGM 在 Polyglot 全量上的对照 |
| 0.0 → 0.710 | §5.1 | 论文审稿测试集，初始 agent → DGM-H |
| 0.060 → 0.372 | §5.1 | 机器人奖励设计测试集，初始 agent → DGM-H |
| 0.0 / 0.213 | §5.1 | 去掉元认知自修改后的审稿 / 机器人 |
| 0.0 / 0.116 | §5.1 | 去掉开放搜索后的审稿 / 机器人 |
| 0.630 | §5.2 | 跨域迁移后的 imp@50 |
| 0.620 | §5.2 | 只迁 meta agent 的 imp@50 |
| 0.100 | §5.2 | 只迁 task agent 的 imp@50 |
| 0.610 → 0.640 | §5.3 | 数学评分，从头 vs 带迁移；不显著 |
| 0.670 → 0.700 | §5.3 | ProofAutoGrader vs 在其上继续改进 |
| 0.561 → 0.601 | §5.3 | 全量 IMO-GradingBench 准确率 |
| 0.178 → 0.175 | §5.3 | 全量 IMO-GradingBench MAE |
| +4.06 pp | §E.4 | BetterGrader 整体准确率提升 |
| 83.6M | 附录 D.2 | 100 次迭代的总 token 估算 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 任务能力在 held-out 测试集上提升 | 无界或自我加速的改进 |
| 元层面改进可跨域迁移 | 外层循环的完全自修改 |
| 迁移收益主要来自 meta agent | 匹配算力下的公平比较 |
| 自改进可跨运行累积（不显著） | 真实部署中的安全与可控 |
| 自动出现记忆、追踪、偏见检测等设施 | 审稿质量本身，而非历史决定一致率 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2603.19461v2，2026-11-01，63 页；PDF 标题为 HyperAgents，arXiv 标题为 Hyperagents。
- 代码：https://github.com/facebookresearch/Hyperagents
- 所有数字以 `source/paper.txt` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–11 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
