# Meta-Harness 论文精读 — 公众号单篇

`meta-harness-paper.md` / `meta-harness-paper.html` 是对论文《Meta-Harness: End-to-End Optimization of Model Harnesses》的精读文章，单篇完整版，正文约 1.16 万汉字（3.1 万字符），18 张表、12 张图、24 条文献。

文章的主线不是“让 agent 自己改代码”，而是论文给出的一个更具体的判断：**harness 工程之所以还是手工活，是因为现有文本优化器把反馈压缩得太厉害；把候选的完整代码、分数、执行轨迹放进文件系统，让 coding-agent proposer 自己 grep / cat / diff，才能支持长程、可归因的 harness 搜索。**

## 文件说明

| 文件 | 说明 |
|---|---|
| `meta-harness-paper.md` | 公众号正文源稿，唯一事实来源 |
| `meta-harness-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-harness-definition.svg` | Agent = Model + Harness |
| `images/fig02-feedback-bandwidth.svg` | 反馈带宽：0.002–10 MTok |
| `images/fig03-search-loop.svg` | 文件系统反馈通道与搜索循环 |
| `images/fig04-code-space-diagnosis.svg` | 代码空间与因果诊断 |
| `images/fig05-text-classification.svg` | 在线文本分类主结果 |
| `images/fig06-pareto-frontier.svg` | 精度—上下文 Pareto |
| `images/fig07-ablation-and-optimizers.svg` | 接口消融与文本优化器对比 |
| `images/fig08-math-harness.svg` | 四路由数学检索 harness 与结果 |
| `images/fig09-terminalbench.svg` | TerminalBench-2 结果 |
| `images/fig10-proposer-trajectory.svg` | proposer 的六次回退与第 7 轮转向 |
| `images/fig11-generalization.svg` | OOD 与跨模型迁移 |
| `images/fig12-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2603.28052v1 原始 PDF，26 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格 |
| `source/paper.html` | arXiv HTML 版本，用于精确解析表格 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | harness 为什么是一等公民；手工工程循环；文本优化器的三类错配 |
| 02 | 反馈带宽：表 1 的 0.002–10 MTok；选择性访问而非超长 prompt |
| 03 | 形式化目标、搜索循环、算法 1、四个设计选择、实现细节 |
| 04 | 为什么在代码空间搜索；执行轨迹支持因果诊断；正则化偏置 |
| 05 | 在线文本分类：表 2、Pareto、表 4、表 3 消融、两种搜出的 harness |
| 06 | 检索增强数学：语料、200 题评测、表 6、四路由 harness |
| 07 | TerminalBench-2：表 7、discovery problem、80 行环境快照 |
| 08 | 定性分析：前六轮回退、第 3 轮识别混杂、第 7 轮加性修改、第 10 轮跨 run 迁移 |
| 09 | OOD 文本分类、跨模型数学迁移、成本与可检查性 |
| 10 | 与文本优化、代码搜索、agent 设计、记忆系统、prompt 框架的关系 |
| 11 | 证据边界：已支持 / 尚未建立；十五条读法提醒 |
| 12 | 工程落地清单：附录 D 的六条经验 + 两条实现细节 |
| 13 | 结论：任务账、反馈账、证据账 |
| 参考文献 | 24 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 6× | 引言 | 同一基准上换 harness 可造成的性能差 |
| 0.002–0.026 MTok | 表 1 | 已有文本优化器每次评估的反馈上下文 |
| 10.0 MTok | 表 1 | Meta-Harness 每次评估的日志上下文 |
| 48.6 / 11.4K | 表 2 | 文本分类选定 harness 的平均准确率 / 上下文 token |
| 40.9 / 50.8K | 表 2 | ACE 的平均准确率 / 上下文 token |
| +7.7 / 4× | 表 2 | 相对 ACE 的平均提升 / 上下文 token 倍数 |
| 50.0 / 56.7 | 表 3 | 完整接口的准确率中位数 / 最好值 |
| 34.6 / 41.3 | 表 3 | 只给分数与代码的消融 |
| 34.9 / 38.7 | 表 3 | 分数 + LLM 摘要、不给轨迹的消融 |
| 4 次 | 论文图 1、图 4 | 追平最强文本优化器最终精度所需评估次数 |
| 38.8 / 37.5 | 表 6 | 数学五模型平均：Meta-Harness / BM25 |
| +4.7 | 表 6 | 数学相对无检索基线的五模型平均提升 |
| 73.1 / 70.2 | 表 5 | OOD 文本分类平均：Meta-Harness / ACE |
| 76.4 / 74.7 | 表 7 | TerminalBench-2，Opus 4.6：Meta-Harness / Terminus-KIRA |
| 37.6 / 35.5 | 表 7 | TerminalBench-2，Haiku 4.5：Meta-Harness / Goose |
| 82（69–99） | 表 8 | proposer 每轮读取文件数的中位数与范围 |
| 41% / 40% | 表 8 | 读取内容中源代码 / 执行轨迹占比 |
| 80 行 | 附录 B.3 | TB2 获胜 harness 在 Terminus-KIRA 上新增的代码量 |
| 535,356 | 表 10 | 数学检索语料问题总数 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 三个差异任务上，自动搜索 harness 超过手工 / 已有优化器基线 | 任意新领域都能复现；领域适配仍需 skill、search set、评估 |
| 给完整执行轨迹比给分数 / 摘要显著更好（文本分类消融） | 轨迹是唯一关键变量；proposer 能力、skill、文件系统结构也在起作用 |
| 一个数学 harness 跨五个模型，平均 +4.7 | 任意模型家族 / 任意数学分布都能迁移 |
| OOD 文本分类平均 73.1，6/9 最好 | 9/9 都最好；FiNER、Bank77、FPB 仍低于 ACE |
| TB2 上 Opus #2、Haiku #1 | 在未见任务上的泛化；搜索与评估同基准，是 discovery problem |
| proposer 能从完整轨迹里做因果诊断（定性） | 这种诊断在所有 run 中稳定出现；只复盘了一个详细案例 |
| 代码空间过拟合可人工 / 正则检查 | 检查一定抓得住；不是形式化保证 |
| 文本分类 4 次评估追平最强文本优化器 | 所有场景都更省算力；搜索本身仍消耗大量 token |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2603.28052v1，2026-03-30，26 页。
- 项目页：https://yoonholee.com/meta-harness/
- 代码：https://github.com/stanford-iris-lab/meta-harness-tbench2-artifact
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 `source/paper.html` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 论文表格中的 “Meta-Harness” 指搜索到的最优 harness；正文中的 “Meta-Harness 流程” 指整个搜索系统。文章中已尽量区分。
