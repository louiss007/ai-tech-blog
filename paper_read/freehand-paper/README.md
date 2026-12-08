# Freehand 论文精读 — 公众号单篇

`freehand-paper.md` / `freehand-paper.html` 是对论文《Freehand: The Bitter Lesson Comes to Agent Harnesses》的精读文章，单篇完整版，12 张图、10 张表、27 条文献。

文章的主线不是“又一个新的 agent harness”，而是论文给出的一个更锋利、也更能检验的判断：**主流 harness 在模型看到任务之前就替它做好的决定——提示词里的工作流、专用工具集与固定超时、阈值触发的自动压缩——对弱模型是拐杖，对 frontier 模型是牢笼。** Freehand 把这三类决定连同“做决定的杠杆”一起交还模型：一个可自定超时的 bash、一份原生格式的可编辑 transcript、一行每轮刷新的成本仪表，提示词约 200 词、不规定任何工作流。跨 5 个领域、3 个 frontier 模型家族、11 个设置，它同时更好、更便宜、更快；换到弱模型，顺序反转。真正的工程问题不是“要不要预设”，而是“对当前这代模型，边界画在哪”。

## 文件说明

| 文件 | 说明 |
|---|---|
| `freehand-paper.md` | 公众号正文源稿，唯一事实来源 |
| `freehand-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-bitter-lesson.svg` | 预设：从拐杖到牢笼 |
| `images/fig02-three-decisions.svg` | 每一轮，三个问题（A1/A2/A3） |
| `images/fig03-harness-audit.svg` | 主流 harness 的静态前缀与默认工具数 |
| `images/fig04-freehand-design.svg` | shell + memory + meter |
| `images/fig05-main-results.svg` | 更好、更便宜、更快 |
| `images/fig06-cost-sources.svg` | 成本下降的三条来源 |
| `images/fig07-ablations.svg` | 同一套循环内的因子消融 |
| `images/fig08-crutch-cage.svg` | 能力反转的哑铃图 |
| `images/fig09-behavior-shifts.svg` | 上下文编辑率与 microarch 轨迹 |
| `images/fig10-tool-anchoring.svg` | 专用工具锚定 vs. 自写脚本 |
| `images/fig11-timeout-refusal.svg` | 固定超时 vs. 厚提示词假拒绝 |
| `images/fig12-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2612.02442v1 原始 PDF，31 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 同上，布局版纯文本 |
| `source/paper.html.md` | arXiv HTML 版抓取，用于核对结构 |

图号与文件名按正文阅读顺序一一对应；正文中的“图 N”就是 `figNN-*.png`，不再跳号。

## 文章结构

| 章节 | 回答的问题 |
|---|---|
| 00 | 论文速览：一条规则、三样东西、两笔账 |
| 01 | 论文的判断：预设什么时候从拐杖变成牢笼 |
| 02 | 审计：主流 harness 在循环外面加固了什么 |
| 03 | Freehand：shell + memory + meter 具体怎么做 |
| 04 | 主结果：更好、更便宜、更快 |
| 05 | 增益从哪来：三条成本来源与受控消融 |
| 06 | 从拐杖到牢笼：弱模型与 frontier 的能力反转 |
| 07 | 轨迹层面：模型自己决定时发生了什么 |
| 08 | 三个案例：工具锚定、固定超时、假拒绝 |
| 09 | 与已有工作的关系 |
| 10 | 证据边界：哪些结论成立，哪些还没有 |
| 11 | 工程启示与结论 |

## 关键数字

| 数字 | 出处 | 说明 |
|---|---|---|
| +5.1 pp / −49% | 摘要、§4.2 | 11 个设置上相对 first-party 的平均分增益与成本降幅 |
| 63.2% vs 58.4% | §4.2、图 3 | 10 个 Astra/Opus 设置的平均分 |
| $3.23 vs $6.70 | §4.2、图 3 | 同上，每任务成本 |
| 31.7 vs 33.0 min | §4.2、图 3 | 同上，归一化净时间 |
| 17%–62% | 摘要、附录 H.2 | 受控 5 路并跑中其他 harness 比 Freehand 慢的幅度 |
| 0.35K vs 5.2K–15.1K | 表 1 | Freehand 静态前缀 token vs 主流 harness |
| 85.1% vs 51.5% | §5.3 | ALE 上“多阶段管线/自写脚本”占比 |
| 11.6 vs 0 | §5.3 | Codex 每任务 `write_stdin` 轮询次数 vs Freehand |
| 38–199 | §5.3 | Claude Code 每任务的运行时提醒条数 |
| +13.7 / +11.0 pp | 表 13 | Claude 家族、合并家族的 DiD 反转幅度 |
| −5.1 ~ −6.7 pp | 图 5、表 7 | 弱模型上 first-party harness 的领先幅度 |
| 0.2% → 91.7% | 表 8、图 6 | 上下文编辑率从短任务到 GUI 任务的变化 |
| 48.7K vs 241.6K | §5.3、图 6b | microarch 任务的峰值上下文 |
| $8.60 vs $25.13 | §5.3、图 6b | 同一任务的成本 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 5 基准 × 3 frontier 家族 × 11 设置：全胜（分数与成本同时） | 任意模型家族、任意规模、任意训练配方都成立 |
| 相对 first-party 平均 +5.1 pp、成本 −49%，11/11 显著 | 绝对数字在任何部署、任何定价下都能复现 |
| 相对第三方全胜；对“逐设置最强基线”仍 +2.7 pp、−38.6% | 对未评测的 harness 也成立 |
| 留一基准检验下增益稳定在 +4.80 到 +5.52 pp | 换基准权重、换任务集，结论不变 |
| 能力反转在 TB4 的 63 个共享任务上 DiD 显著（合并 +11.0 pp） | 拐点由模型规模/推理预算/任务跨度的哪个变量决定 |
| 受控消融把分数损失归因于提示词/工具，成本节省归因于执行自由 + 长程记忆整理 | 这些归因没有其他混杂因素 |
| 弱模型上 first-party harness 领先 5.1–6.7 pp | 所有弱模型都如此；领先幅度因模型而异 |
| 单个大基准（N ≥ 105）上逐对分数优势大多显著 | 小基准（N=63/70）上逐对 2–6 pp 各自独立显著 |
| 运行时优势由受控 5 路并跑独立佐证 | 所有硬件/API/时间窗下排序不变 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2612.02442v1，2026-12-01，31 页。
- 代码：https://github.com/microsoft/FreeHand；主页：https://microsoft.github.io/FreeHand/
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 PDF 原文为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 论文表 2 的完整逐设置结果在正文中按手机阅读重排；引用时以论文原表为准。
- “+5.1 pp / −49%”是 11 个设置（含 Gemini）的汇总；“63.2% vs 58.4% / $3.23 vs $6.70”是 10 个 Astra/Opus 设置的汇总。两个口径在正文与图注中分别标注，不混用。
- 基准与模型均为论文 2026 年的快照（GPT-6-astra、Claude Opus 5.5、Gemini 4 Carbon 等）；文章的主张是“方向随能力反转”，不是“这些绝对数字永久成立”。
