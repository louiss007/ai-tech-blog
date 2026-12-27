# Flex-RSI 论文精读 — 公众号单篇

`flex-rsi-paper.md` / `flex-rsi-paper.html` 是对论文《Flex-RSI: Benchmarking Recursive Self-Improvement of Frontier Agents》的精读文章，单篇完整版，正文约 10,400 汉字（约 3.2 万字符），13 张表、12 张图、36 条文献。

文章的主线不是“AI 能不能智能爆炸”，而是一个更窄、也更可检验的问题：**在固定预算下，一个前沿 agent 能不能同时改进任务解法和自己的 harness（提示、工具、记忆、控制循环），并且把 harness 修改的贡献单独量化？** 论文用 24 个任务（6 个领域）、18 个模型（11 闭源 + 7 开源权重）、177 次运行回答：自改进让 85% 的运行在验证集上升分，中位 +10.4 分；配对运行显示允许 improver 修改 harness 的 7 对中有 6 对测试分更高（+2.0 至 +40.0）。论文也如实列出边界：模型权重冻结，测的是 harness 级而非参数级自改进；每模型每任务单次运行；强模型的最终 harness 只在 4 个任务中的 2 个帮到弱模型。

## 文件说明

| 文件 | 说明 |
|---|---|
| `flex-rsi-paper.md` | 公众号正文源稿，唯一事实来源 |
| `flex-rsi-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.png` | Flex-RSI 一览：两个角色、三类数据、24 任务 / 18 模型 |
| `images/fig02-loop.png` | 一轮的五个步骤与三段公式 |
| `images/fig03-harness.png` | Harness 的可改表面与硬约束 |
| `images/fig04-tasks.png` | 24 个任务与六个领域，单答案 / 造解法分组 |
| `images/fig05-leaderboard.png` | 综合排行榜与按领域平均名次 |
| `images/fig06-improvement.png` | 各任务 starter 验证分与最大提升（Table 7） |
| `images/fig07-model-gain.png` | 自改进幅度：闭源 vs 开源，按任务 |
| `images/fig08-rounds-cost.png` | 达到 90% 增益的轮数与 token 成本 |
| `images/fig09-findings.png` | 三条发现的证据 |
| `images/fig10-paired-harness.png` | 配对运行与强模型 harness 迁移 |
| `images/fig11-qualitative.png` | 定性例子：机器人、ARC、图像编辑、3D 重建 |
| `images/fig12-evidence.png` | 证据边界：已支持 / 尚未建立 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2611.08946v1 原始 PDF |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |
| `source/paper.html.md` | arXiv HTML 全文（pandoc 转 gfm），用于核对公式与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | 固定 harness 的评测、RSI 版图与 Flex-RSI 的三个问题 |
| 02 | H=(E,I)、开发/验证/测试三划分、24 个任务与六领域 |
| 03 | 一轮五步、公式（1）–（3）、可改范围、400 行限制、预算与隔离 |
| 04 | 18 个模型、排名份额口径、20 + 4 任务报告方式 |
| 05 | 主结果：综合榜、六个领域、4 个双模型任务 |
| 06 | 自改进贡献：150/177、+10.4、闭源 vs 开源、任务差异 |
| 07 | 第几轮达到 90% 增益、token 用量与秩相关 −0.05 |
| 08 | 三条发现：造解法、反馈粒度、严格检查 |
| 09 | 配对运行 Table 8（6/7）与跨模型迁移 Table 9（2/4） |
| 10 | 定性例子：机器人、Active Search、ARC、图像编辑、3D 重建 |
| 11 | 证据边界与十个容易误读的点 |
| 12 | 十条工程启示与结论 |
| 参考文献 | 36 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 24 / 6 / 18（11 闭源 + 7 开源） | §2.3、§4.1、Table 1 | 任务数、领域数、模型数与构成 |
| 150 / 177（85%），+10.4 | §4.3 | 验证集提升的运行比例与中位提升点数 |
| 94% / 85 次，+14.9；76% / 92 次，+8.5 | §4.3 | 闭源 / 开源运行的提升比例与中位提升 |
| 91.6 / 89.0 / 77.0 / 65.5 / 49.1 | §4.2、Figure 2 | 综合分前五：Opus 5.5、Gemini 4 Argon、GPT-6.1 Sol、GPT-6 Astra、Qwen3.8-Flash-Next |
| 1.6 / 2.0 / 2.8 / 3.8 / 5.0 … | Table 11 | 按领域平均名次（越低越好） |
| 27.5 → 25.0；0.9 → 38.8；2.5 → 37.2 | §5.1、Table 7 | 单答案 / 造解法标量 / 造解法二值的模型间验证分差距 |
| 78.2 / 19.4 | §5.1、Table 7 | starter 验证分中位数：单答案 7 题 / 造解法标量 9 题 |
| 9.9 vs 28.4；1.6 vs 16.9 | §5.2 | 开源 / 闭源中位验证增益：标量评分 / 成败二值 |
| 3D Tracking 39.8 vs 42.8；Active Search 29.3 vs 28.4 | §5.2 | 二值任务中开源接近闭源的两个例外 |
| 50.0 / 49.2 / 43.3 / 40.3 / 37.3 / 36.4 / 26.5 | §5.3 | 最佳闭源与最佳开源的验证分差距（严格检查任务） |
| 0.1–4.2 | §5.3 | 差距最小的任务：Video Quality、Mass、Multi-turn、Video Gen、Image Editing |
| 6/7；+2.0 至 +40.0 | Table 8、§5.4 | 配对运行中 improver 提升测试分的对数与幅度 |
| 2/4；+20.0 / +1.4 | Table 9、§5.4 | 强模型最终 harness 帮到弱模型的任务数与提升 |
| 3 / 3 / 4 / 6 / 8 | §4.4 | 达到 90% 增益的中位轮数：Perception / Reasoning / Creation / Action / Reconstruction |
| 49.7M；8.6–93.4M | §4.5 | 单任务 token 中位数与中间 80% |
| −0.05 | §4.5 | 相对 token 用量与综合分的秩相关 |
| 400 行 | Appendix B.3 | 单次 improver 阶段最多修改的 harness 行数 |
| δ = 2σ | §3.2、Appendix B.4 | 起始接受门槛；improver 可修订 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 24 任务 / 6 领域 / 18 模型 / 177 次运行；85% 运行验证分提升 | 权重级 / 参数级自改进（模型权重冻结） |
| 造解法任务让模型差距 0.9 → 38.8；单答案任务 27.5 → 25.0 | 视觉与机器人下游任务之外的通用性 |
| 标量反馈开源 +9.9 vs 闭源 +28.4；二值 1.6 vs 16.9 | harness 可普遍迁移到不同模型（只在 2/4 有效） |
| 严格检查的差距最大（RoboCasa 50.0；Scene from Video 开源 Physics 0.0） | 多次运行方差与误差棒（每任务单次运行） |
| 配对运行 6/7 提升（+2.0 至 +40.0） | 绝对能力分（综合分是相对排名） |
| 强模型 harness 帮到弱模型 2/4（+20.0、+1.4） | 低起点无反馈路径任务的提升（ARC-AGI-3、Scene from Video） |
| 改进收益集中在第 3–8 轮；token 与分数秩相关 −0.05 | 自改进过程的安全与奖励投机分析 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

注意：正文代码块内部不要再嵌套三反引号；`build_wechat.py` 会把内层反引号误判为代码块结束。表格里的 `×` 使用乘号而不是星号，避免被斜体语法吞掉。

## 来源说明

- 论文：arXiv:2611.08946v1，2026-11-06；cs.AI / cs.CV / cs.RO。项目页 https://flex-rsi.github.io ，代码 https://github.com/flex-rsi/rsi-bench 。
- 所有数字以 `source/paper.txt` / `source/paper_layout.txt` / `source/paper.html.md` 为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；结构可能与原图排版不同。图 6 使用 Table 7 的 Starter solution 与 Largest gain（任意一次运行的最大提升），不是 Figure 3(a) 的中位最好验证分；图 7 的按模型平均提升只画出论文正文给出的三个数值（Opus +26.7、Argon +25.7、Gemma +6.8），其余以文字说明。
- 口径提醒：综合分是五领域分的均值、每题是击败其他模型的比例，属于相对排名；主结果覆盖 20 个至少 6 个模型的任务，4 个只有 2 个模型的任务单列（Table 12）；每模型每任务单次运行、重复取最新；验证集用于决定候选去留，测试集只在最后评一次；Table 8 脚注记录 Opus 5.5 在 Turn On Sink Faucet 上按相同设置再跑一次自改进测试分为 40.0（表内 80.0）；预算存在逐模型例外（见 §3.3 / Table 10）。以上均已在正文第 11 章说明。
