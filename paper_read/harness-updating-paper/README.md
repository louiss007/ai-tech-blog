# Harness Updating 论文精读 — 公众号单篇

`harness-updating-paper.md` / `harness-updating-paper.html` 是对论文《Harness Updating Is Not Harness Benefit: Disentangling Evolution Capabilities in Self-Evolving LLM Agents》的精读文章，单篇完整版，正文约 9.7 千汉字（2.8 万字符），16 张表、12 张图、30 条文献。

文章的主线不是“又一个新的自进化算法”，而是论文给出的一个更窄、也更可检验的判断：**harness 自进化包含两种能力——evolver 产出有用更新的能力（harness-updating）和 task-solving agent 从更新中受益的能力（harness-benefit）。前者与基座能力脱钩，后者随基座能力非单调。** 弱模型的低收益不是因为没空间，而是因为“不加载”和“加载了不执行”；因此能力预算应投给解题 agent，训练应针对 harness invocation 与 long-horizon instruction following。

## 文件说明

| 文件 | 说明 |
|---|---|
| `harness-updating-paper.md` | 公众号正文源稿，唯一事实来源 |
| `harness-updating-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-capabilities.svg` | 一个循环、两种能力 |
| `images/fig02-metrics.svg` | 四个量：base / pairwise / updating / benefit |
| `images/fig03-experimental-grid.svg` | 三个基准、七个模型、in-situ 协议 |
| `images/fig04-updating-flat.svg` | 七个 evolver 的 Δ_update |
| `images/fig05-flink-case.svg` | flink-query：9B 与 Opus 的程序同构技能 |
| `images/fig06-agent-gap.svg` | 同 agent 跨 evolver 波动 vs 不同 agent 基座差距 |
| `images/fig07-benefit-nonmonotonic.svg` | Δ_benefit 的倒 U 形曲线 |
| `images/fig08-two-failure-modes.svg` | 激活失败 vs 遵守失败 |
| `images/fig09-activation-adherence.svg` | SLR × HFR 散点，气泡为 LPR |
| `images/fig10-phase-drift.svg` | 三个阶段的遵守度漂移 |
| `images/fig11-design-implications.svg` | 三条设计启示 |
| `images/fig12-evidence-boundary.svg` | 已支持 vs 尚未建立 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2605.30621v1 原始 PDF，12 页 |
| `source/paper.txt` | pdftotext -layout 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 同上，布局版纯文本 |

图号与文件名按正文阅读顺序一一对应；正文中的“图 5”就是 `fig05-flink-case.png`，不再跳号。

## 文章结构

| 章节 | 回答的问题 |
|---|---|
| 00 | 论文速览：两笔账、三句话、关键数字 |
| 01 | 端到端分数为什么藏住了两件事 |
| 02 | 形式化：四个量、两种能力、in-situ 评分 |
| 03 | 三个基准、七个模型、固定控制变量 |
| 04 | 发现一：harness-updating 与基座能力脱钩 |
| 05 | 发现二：更新后分数由 agent 基座能力决定 |
| 06 | 发现三：harness-benefit 非单调 |
| 07 | 两个失败模式：激活失败、遵守失败、长程漂移 |
| 08 | 机制解释：写复盘 vs 打比赛 |
| 09 | 三条设计启示与工程补充 |
| 10 | 与 harness engineering / self-evolution 的关系 |
| 11 | 证据边界：12 条口径提醒 |
| 12 | 工程落地清单：10 条 |
| 13 | 结论：能力账、机制账、设计账 |

## 关键数字

| 数字 | 出处 | 说明 |
|---|---|---|
| ≤3.1 pp | 摘要、§4.2 | 任意基准上最好与最差 evolver 的 Δ_update 差距 |
| 7.4 / 6.8 | 表 5 | Opus 4.6 与 Qwen3.5-9B 在 SWE 上的 Δ_update |
| 2.3 / 3.8 | 表 5 | 两者在 SkillsBench 上的 Δ_update |
| 19.3 / 4.4 / 2.6 | 表 1 | SWE 上 Qwen3-235B、Qwen3-32B、Opus 4.6 的 Δ_benefit |
| 36.0 pp | §4.2 | MCP 上 Opus 与 Qwen3-235B 的基座通过率差距 |
| 5.1 pp | §4.2 | MCP 上同一 agent 跨七个 evolver 的最大波动 |
| 0.251 / 0.957 | 表 2 | Qwen3-32B 与 Opus 4.6 的 SLR |
| 0.350 / 0.757 | 表 2 | Qwen3-235B 与 Opus 4.6 的 HFR |
| 0.022 / 0.177 | 表 2 | 两者“加载后通过率”LPR |
| 0.52→0.13 | 表 3 | Qwen3-32B 从加载到最终轮的遵守度漂移 |
| −0.39 / −0.09 | 表 3 | 弱模型与强模型的漂移，约 4.3 倍 |
| 18.6–35.2 pp | 表 6 | 极端配对下强 agent 仍然领先的幅度 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 7 个模型 × 3 个基准：updating 无单调规模效应 | 任意模型家族、规模、训练配方都成立 |
| 最好与最差 evolver 的 Δ_update ≤3.1 pp | evolver 的选择完全不重要；相对差距在某些基准上仍不小 |
| benefit 在 SWE / MCP 上非单调 | 所有基准都非单调；SkillsBench 低基座区间明显更嘈杂 |
| 弱端低收益可归因于激活失败与遵守失败 | 这两个模式是唯一原因；任务难度、领域知识也在起作用 |
| 弱模型遵守度在轨迹中漂移更快 | 漂移一定由长程指令遵循导致；也可能是上下文管理等其他因素 |
| 能力预算应优先给 task-solving agent | 任意预算、任意分布下都成立；evolver 仍有二阶影响 |
| in-situ 评分避免自身证据泄漏 | 跨分布泛化；论文没有独立 held-out 测试集 |
| 三个指标能把“没加载 / 加载了没遵守 / 遵守了没通过”分开 | HFR/LPR/phase 分数没有 judge–人类一致性报告 |
| 9B evolver 在 flink-query 上写出程序同构技能 | 9B 在所有任务上都能写出同等质量更新；MCP 上 1.0 对 Opus 3.6 是反例 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2605.30621v1，2026-05-28，12 页。
- 代码：https://github.com/A-EVO-Lab/a-evolve/tree/release/harness-evolution
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 PDF 原文为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 论文表 1、表 5、表 6 的数字在正文中按手机阅读拆表或重排；引用时以论文原表为准。
- 论文正文说 evolver 差距“≤3.1 pp”；表 5 逐项最好−最差为 SWE 2.3、MCP 3.0、SkillsBench 3.1。文章按“≤3.1 pp”引用，并注明逐项值。
