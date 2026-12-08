# SoL-Pi 论文精读 — 公众号单篇

`sol-pi-paper.md` / `sol-pi-paper.html` 是对论文《SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness》的精读文章，单篇完整版，正文约 1 万汉字、3 万字符，15 张表、11 张图、25 条文献。

文章的主线不是“又一个省 token 的 prompt 技巧”，而是论文给出的一个更具体的判断：**在 harness 层做递归自我改进，真正的瓶颈是每次尝试都要付 token；SoL-Pi 把 harness 改进本身变成一条可隔离、可并行、可验证的自动研究流水线，四个机制只是这条流水线跑出来的证据。**

## 文件说明

| 文件 | 说明 |
|---|---|
| `sol-pi-paper.md` | 公众号正文源稿，唯一事实来源 |
| `sol-pi-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 研究环境 → 自动研究循环 → 四个机制 → 结果 |
| `images/fig02-problem.svg` | RSI 成本循环、四条降本路线、三条设计原则 |
| `images/fig03-funnel.svg` | 152 个方向、六个家族、独立 lineage、4 个幸存机制 |
| `images/fig04-environments.svg` | 495 仓库任务 + 40 verifier 任务，与 EdgeBench 隔离 |
| `images/fig05-mechanisms.svg` | 四个机制的执行路径与回退边界 |
| `images/fig06-frontier.svg` | 成本—分数平面：Efficiency vs Performance |
| `images/fig07-cross-benchmark.svg` | Terminal-Bench 4、IMO 2026、swarm |
| `images/fig08-ablation.svg` | 单机制成本降幅与分数变化 |
| `images/fig09-activation.svg` | 触发率、触发强度、迁移与合并 |
| `images/fig10-action-fusion.svg` | Action Fusion 的 27 次迭代与反事实投影 |
| `images/fig11-evidence.svg` | 论文支持 / 尚未建立的结论 |
| `images/*.png` | 11 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 11 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2609.20519v1 原始 PDF，15 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格 |
| `source/project.html` | 项目页快照，用于补充工程细节与家族计数 |
| `source/page-*.png` | 论文关键页渲染图，用于核对图 1、图 4、表 1–4、图 6–8 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、三个术语口径 |
| 01 | 为什么 token 效率是 RSI 的一阶问题；harness 层的四条降本路线 |
| 02 | 宽→深漏斗、Oracle 分析、可丢弃 skill 模板、两道验收门 |
| 03 | 535 个搜索环境：495 个 issue–PR 任务 + 40 个 verifier 任务；EdgeBench 隔离 |
| 04 | 四个机制：Action Fusion、Online Context Compact、ObservationPack、EPR |
| 05 | EdgeBench 主结果：Efficiency / Performance 两个工作点；跨模型迁移；成本账 |
| 06 | Terminal-Bench 4、IMO 2026、agent swarm 的边界 |
| 07 | 消融：单机制贡献、激活模式、合并行为、cache 权衡 |
| 08 | 案例：Action Fusion 的 27 次迭代与“触发率”中间指标 |
| 09 | 相关工作：harness 自动化、RSI、上下文压缩 |
| 10 | 证据边界：支持的、未建立的、四个论文没回答的问题 |
| 11 | 工程落地：十步清单、验收伪代码、保守配置、五个“不要照抄” |
| 12 | 更大的图景：pretraining the harness、multi-backend、递归效率改进、人的位置 |
| 13 | 结论：任务账、反馈账、证据账 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 152 / 535 / 4 | 论文第 1、2 节；项目页 | 提案方向 / 搜索环境 / 幸存机制 |
| 3000+ / 60000+ | 论文第 1 节 | 运行次数 / agent–环境交互 |
| 44.7%–49.0% | 摘要、表 1/2 | Efficiency 点相对 Pi 的 token traffic 降幅（Opus / Sol） |
| 33.2% / 33.5% | 表 1/2 | Efficiency 点相对 Pi 的 API 成本降幅 |
| 93.7% / 94.3% | 表 1/2 | Efficiency 点保留的 Pi 平均分比例 |
| +5.3% / +12.8% | 表 1/2 | Performance 点相对 Pi 的平均分提升 |
| 9.8% / 18.2% | 表 1/2 | Performance 点相对 Pi 的 token 效率提升 |
| 50.0% / 54.3% | 论文图 1(b) | 相对 Codex / Claude Code 的 API 成本降幅 |
| $8.75–13.50 / $4.36–5.71 | 摘要 | 每小时估算节省：相对原生 harness / 相对 Pi |
| 15 vs 18 | 表 3 | Terminal-Bench 4 解出题数：SoL-Pi vs Pi/Codex |
| 3 vs 5 | 表 3 | IMO 2026 通过数：SoL-Pi vs Codex |
| 1,127 / 1,366 / 1,333 | 图 5 | swarm cycles：SoL-Pi / Pi / 单 agent |
| $60.11 / $82.12 / $39.20 | 图 5 | swarm 成本：SoL-Pi / Pi / 单 agent |
| 27 / 4 | 图 8 | Action Fusion 迭代数 / 四阶段 |
| 12.3% / 85.1% | 图 8 | 相邻编辑→命令占比 / bash 占下一动作比例 |
| 149 / 3.74M | 图 8 | 全触发反事实节省的 turns / tokens |

## 三个必须区分的口径

1. **Efficiency vs Performance。** Efficiency 是固定四机制全栈，token 最省、分数约 94%；Performance 是每个后端挑平均分最高的单机制，分数更高但 token 节省少得多。
2. **token traffic vs API cost。** 前者是 input + cache read + cache write + output 的记录量；后者按 2026-08-17 的 API 价格折算。压缩会降低 cache read、提高 cache write，所以 49% token 降幅只对应约 33% 成本降幅。
3. **论文 Figure 1(b) vs 本文图 1。** 文章里引用“论文图 1(b)”时指原论文的结果柱状图；本文图 1 是自己的总览示意图。

## 论文边界

- **不是每个任务都更强。** Terminal-Bench 4 少解 3 题，IMO 2026 与 Pi 持平、低于 Codex；Efficiency 点的“comparable”是平均分口径。
- **不是完全自主 RSI。** 人类给先验、筛方向、清理实现；项目页把这称为混合 auto-research loop。
- **不是 scaling law。** 152/535/3000/60000 是搜索规模描述；论文明确说这些计数不建立 scaling law。
- **只有两个后端、一个基座、四个基准。** 跨模型结论是初步证据；短任务上的节省可能不明显。
- **Performance 点的选型用了 EdgeBench 结果。** 它更像部署选型，不是完全独立的 held-out 估计。
- **点估计没有误差棒。** 1–3 分的差异要保留噪声意识。

## 来源说明

- 论文：arXiv:2609.20519v1，2026-09-17，NVIDIA / NTU / MIT；代码 github.com/NVlabs/SoL-Pi，项目页 nvlabs.github.io/SoL-Pi。
- 文章中的论文数字以 `source/paper.txt` / `paper_layout.txt` 与 `source/page-*.png` 核对；项目页细节（家族计数、三种 orchestration 设计、V2 参数、配对 A/B）明确标注为“项目页”。
- 图表为本文重绘，不是论文原图；数字与口径以论文表 1–4、图 1、5–8 为准。
