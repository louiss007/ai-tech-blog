# Agentic Harness Engineering 论文精读 — 公众号单篇

`ahe-paper.md` / `ahe-paper.html` 是对论文《Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses》的精读文章，单篇完整版，正文约 1.33 万汉字（3.51 万字符），16 个正文小节、12 张表、12 张图、31 条文献。

文章的主线不是“让 agent 自己改代码”，而是论文给出的一个更窄、也更可检验的判断：**自动 harness 工程的瓶颈是可观察性，不是进化 agent 的能力。** AHE 把工程循环拆成组件编辑、轨迹检查、决策三个阶段，分别用组件可观察性、经验可观察性、决策可观察性三根支柱支撑；每次编辑都带一个可证伪的预测，下一轮用任务级 delta 验证，不成立就在文件粒度回滚。

## 文件说明

| 文件 | 说明 |
|---|---|
| `ahe-paper.md` | 公众号正文源稿，唯一事实来源 |
| `ahe-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-ahe-overview.svg` | 三层可观察性与闭环总览 |
| `images/fig02-three-bottlenecks.svg` | 动作空间、轨迹、归因三个障碍 |
| `images/fig03-component-observability.svg` | 七类组件、文件级动作空间与只读边界 |
| `images/fig04-experience-observability.svg` | 分层证据语料与渐进披露 |
| `images/fig05-decision-observability.svg` | change manifest 与下一轮归因 |
| `images/fig06-algorithm-loop.svg` | AHE 外层循环六个阶段 |
| `images/fig07-main-results.svg` | Terminal-Bench 2 主结果 |
| `images/fig08-generalization.svg` | SWE-bench 与跨模型迁移 |
| `images/fig09-component-ablation.svg` | 组件级消融 |
| `images/fig10-self-attribution.svg` | 修复/回归预测的 precision 与 recall |
| `images/fig11-case-studies.svg` | 四个案例与十轮曲线 |
| `images/fig12-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2604.25850v1 原始 PDF |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格与附录 |
| `source/paper.html` | arXiv HTML 版本，用于精确解析表格与图注 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | 为什么 harness 工程还是手工活：三个结构性障碍 |
| 02 | 核心判断：瓶颈是可观察性，不是 agent 能力 |
| 03 | 组件可观察性：七类组件、七个文件、最小 seed |
| 04 | 经验可观察性：约 10M token → 约 10K token 的分层证据 |
| 05 | 决策可观察性：change manifest、预测、归因、回滚 |
| 06 | 实验设置：89 题、k=2、十轮约 32 小时 |
| 07 | 主结果：69.7 → 77.0，Hard 档略低于 Codex |
| 08 | 泛化：SWE-bench 聚合最高、token 更少；五个迁移配置全为正 |
| 09 | 组件消融：记忆、工具、middleware 为正，系统提示为负 |
| 10 | 自我归因：修复预测约 5 倍随机，回归预测只有约 2 倍 |
| 11 | 四个案例：db-wal、path-tracing、mcmc-stan、git-webserver |
| 12 | 证据边界：in-domain 结果、非同模型对照、无置信区间、回归盲区 |
| 13 | 与 ACE、TF-GRPO、Meta-Harness、RRSI、Harness²、SoL-Pi 的关系 |
| 14 | 工程落地清单：把 AHE 搬到自己项目的十条 |
| 15 | 结论：组件账、经验账、决策账 |

## 关键数字

| 数字 | 出处 | 说明 |
|---|---|---|
| 7 类 | 论文 §3.1 | 系统提示、工具描述、工具实现、middleware、skill、sub-agent、长期记忆 |
| 10 轮 / 约 32 小时 | 论文 §4.2 | 一次 AHE campaign，89 题，每题 k=2 |
| 69.7 → 77.0 | 表 1 | Terminal-Bench 2 pass@1，+7.3 pp |
| 71.9 / 72.3 / 68.9 | 表 1 | Codex / TF-GRPO / ACE |
| 75.6% / 461k | 表 2 | SWE-bench-verified 聚合成功率 / 每 trial token |
| +10.1 / +6.3 / +5.1 | §4.3 | deepseek / qwen / gemini 的跨家族增益 |
| +5.6 / +3.3 / +2.2 / −2.3 | 表 3 | memory / tool / middleware / system prompt 单独换入 |
| 33.7% / 51.4% | §4.4.2 | fix precision / recall；随机 6.5% / 10.6% |
| 11.8% / 11.1% | §4.4.2 | regression precision / recall；随机 5.6% / 5.4% |
| 43 / 5 / 40 | 附录 D | 9 轮 43 个回归预测只中 5 个；40 个真实回归未被预见 |
| 68 行 | 附录 C.2.1 | 第一轮获胜改动对系统提示的追加量 |
| 1364 行 | §4.4.1 | AHE 演化出的 shell 工具规模 |
| 79 行 | §4.4.1 | AHE 系统提示中的通用纪律 |
| 12 条 | §4.4.1 | 长期记忆中的边界案例教训 |
| 约 10M → 约 10K | 图 2、§3.2 | 原始轨迹 → 证据语料的 token 量级 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| Terminal-Bench 2 上 69.7 → 77.0，聚合超过 Codex / ACE / TF-GRPO | 在任意 coding 环境、语言、部署设置上都泛化 |
| 冻结 harness 在 SWE-bench 聚合最高，token 比 seed 少 12% | SWE-bench 上大幅更准；实际只高 0.4 个百分点，约 2 题 |
| 五个迁移配置全为正增益，跨家族 +5.1 到 +10.1 | 任意模型家族都稳定；同家族 medium/xhigh 只有 +2.3 |
| 工具、middleware、长期记忆各自承载增益 | 系统提示也承载增益；单独换系统提示是 −2.3 |
| 修复预测约为随机的 5 倍 | 回归预测可靠；它只有约 2 倍，多数回退看不见 |
| 组件级消融定位了增益来源 | 组件可以线性叠加；单项相加 +11.1，全量只有 +7.3 |
| 十轮循环可以无人值守运行 | 成本很低；十轮约 32 小时，每轮都要跑 benchmark、分析轨迹、管理工作区 |
| 有可控性、归因、回滚等治理机制 | 已有完整 guardrail；长程清理和更强滥用防护仍不完整 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2604.25850v1，2026-04-28，正文 10 页，另有附录与 NeurIPS 检查表。
- 代码：https://github.com/china-qijizhifeng/agentic-harness-engineering
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 `source/paper.html` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 第 13 章提到 RRSI 对 AHE 的后续评测，来自 RRSI 论文（arXiv:2609.24972）的自有设置，不是 AHE 原论文的实验；文中已注明“基准、初始 harness、预算都不同”。
- 第 11 章的十轮曲线为示意，标注点（69.7、75.8、73.0、76.97、77.0）是论文明确给出的数值；未标注的中间点为示意，不作为精确读数。
