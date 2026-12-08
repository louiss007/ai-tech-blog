# Harness² 论文精读 — 公众号单篇

`harness2-paper.md` / `harness2-paper.html` 是对论文《Harness²: Recursive Agent Harnessing for an Open World》的精读文章，单篇完整版，正文约 1.1 万汉字（3 万字符），12 张表、11 张图、30 条文献。

文章的主线不是“agent 能不能自我进化”，而是论文给出的一个更窄、也更可检验的问题：**在开放世界里，没有标准答案、任务分布不断变化，harness 的改进过程本身能不能被积累和复用？** 论文把 harness 分成 execution harness 与 improvement harness，用任务层的对比式 Propose–Probe–Compose 改当前 harness，再用改进层的库把 adopted harness 与经验留给后续任务。

## 文件说明

| 文件 | 说明 |
|---|---|
| `harness2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `harness2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-levels.svg` | 两层递归总览 |
| `images/fig02-eight-components.svg` | 八个可编辑组件与运行时角色 |
| `images/fig03-contrastive-step.svg` | Propose–Probe–Compose |
| `images/fig04-parallel-sequential.svg` | 并行递归与串行递归 |
| `images/fig05-improvement-library.svg` | 改进库的反思、更新与复用 |
| `images/fig06-main-results.svg` | 三个基准、四种配置的主结果 |
| `images/fig07-scaling-budget.svg` | 预算 k 的扩展趋势 |
| `images/fig08-ablation-transfer.svg` | 消融、直接改的退化、库迁移 |
| `images/fig09-case-study.svg` | JobBench 43.1 → 77.8 案例 |
| `images/fig10-failure-modes.svg` | 三类回退 |
| `images/fig11-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 11 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 11 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2610.14224v1 原始 PDF，37 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格与附录 |
| `source/paper.html` | arXiv HTML 版本，用于精确解析表格 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | Agent = Model + Harness；离线 vs 在线；开放世界的两个难点 |
| 02 | execution harness / improvement harness；八个组件；两层形式化 |
| 03 | 任务层对比步：Propose、Probe、Compose；防评测泄漏的提示词设计 |
| 04 | 并行递归、串行递归、最终盲选；k=1 的退化 |
| 05 | 改进层：Reflect、Update、Reuse；库条目结构；不自动继承 |
| 06 | 三个基准、四种配置、四个基线与公平性口径 |
| 07 | 主结果：12 个组合全部提升；弱执行器受益；递归加码；#Steps |
| 08 | 扩展、算力—性能、消融、组件贡献、库迁移、同模型自改、跨模型迁移、工具可靠性、生产 harness |
| 09 | JobBench 案例与五个附录案例；组件形式的选择 |
| 10 | 三类回退：选择器、错误前提、执行/评测噪声 |
| 11 | 与 DGM、HyperAgents、Meta-Harness、ReasoningBank、TTHE 等的关系 |
| 12 | 证据边界、十条口径提醒 |
| 13 | 十二条工程落地检查项 |
| 14 | 结论：任务账、元账、证据账 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 64.2 → 75.7 | 表 1 | WorkBuddy Avg，GLM-5 + OpenCode，单步 +11.5 |
| 72.4 → 77.5 | 表 1 | WorkBuddy Avg，Gemini 3.5 Flash + OpenCode，单步 +5.1 |
| 64.4 → 75.3 | 表 1 | WorkBuddy Avg，GLM-5 + Codex，单步 +10.9 |
| 74.5 → 77.5 | 表 1 | WorkBuddy Avg，Gemini 3.5 Flash + Codex，单步 +3.0 |
| 31.5 → 36.0 | 表 2 | JobBench，Gemini 3.5 Flash + OpenCode，单步 +4.5 |
| 20.6 → 24.2 | 表 2 | JobBench，GLM-5 + OpenCode，单步 +3.6 |
| 59.6 → 71.4 | 表 2 | LAB Partial，GLM-5 + OpenCode，单步 +11.8 |
| 71.6 → 75.6 | 表 2 | LAB Partial，Gemini 3.5 Flash + Codex，单步 +4.0 |
| +3.9 / +4.2 / +6.7 | 表 1、表 2 | 并行 k=5 相对单步的最大增量 |
| -3.1 / -1.8 | 表 3 | 去掉库，WorkBuddy / JobBench 的损失 |
| -2.9 / -3.7 | 表 3 | 去掉 INV/DOM 分工的损失 |
| -1.6 / -1.9 | 表 3 | 去掉 Compose 的损失 |
| 73.4 → 63.2 | §4 | 直接改、不用执行对比，WorkBuddy Code 退化 |
| 69.9 → 65.0 | §4 | 同上，WorkBuddy Web 退化 |
| 77.5 → 79.4 | §4、图 11 | 留一法复跑，WorkBuddy |
| 36.0 → 37.7 | §4、图 11 | 留一法复跑，JobBench |
| 43.1 → 77.8 | 图 9 | JobBench 制片任务案例 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 单步改进在 3 个基准 × 4 个配置上都有提升 | 交付物正确性；行为对比不是验证 |
| 并行/串行递归在 k=1–5 内单调上升 | k 更大时仍单调，或存在普适最优预算 |
| 去掉库、scope 分工、组合都会掉分 | 每个组件的效果可加 |
| k=5 库能在不额外探测时带来增益 | 任意领域、任意分布之间的迁移 |
| 同一模型做执行器与编辑器也能提升 | 同模型在所有预算下与强编辑器持平 |
| adopted harness 可跨模型迁移（WB Code/Office） | 任意模型、任意基准的迁移 |
| 工具错误率下降；生产 harness 对比有增益 | 同等算力/成本下的严格优势 |
| 改进过程可沉淀为可执行 harness + 经验 | 完全自修改；权重、阶段指令、决策规则固定 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2610.14224v1，2026-10-09，37 页。
- 代码：https://github.com/google-research/harness2
- 项目页：https://harness2.github.io
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 `source/paper.html` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–11 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
