# Ouroboros 论文精读 — 公众号单篇

`ouroboros-paper.md` / `ouroboros-paper.html` 是对论文《Ouroboros: A Self-Developing Frontier Coding Agent with Reviewed Core Evolution》的精读文章，单篇完整版，正文约 1.19 万汉字（3.76 万字符），17 张表、12 张图、37 条文献。

文章的主线不是“让 agent 自己改代码”，而是论文标题里那个容易被忽略的词：**reviewed**。Ouroboros 把 harness 的源码、prompt、工具、审核逻辑放进版本库，让每一次自修改走 staged diff、多模型 quorum、指纹复核的 reviewed commit；审核通过的 commit 才成为后续任务的运行时。它用 Hope 的 161 天部署证明这套闭环能跑起来，也用五项基准和五类审计说明它的能力边界。

## 文件说明

| 文件 | 说明 |
|---|---|
| `ouroboros-paper.md` | 公众号正文源稿，唯一事实来源 |
| `ouroboros-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-architecture.svg` | 监督者、可变仓库与审核闸门 |
| `images/fig02-two-modes.svg` | 递归自由进化与经验驱动进化 |
| `images/fig03-commit-gate.svg` | 三种运行时模式与五步提交路径 |
| `images/fig04-hope-deployment.svg` | Hope 的 161 天部署统计 |
| `images/fig05-benchmarks.svg` | 五组基准主结果 |
| `images/fig06-terminal-bench.svg` | Terminal-Bench 2.1 的 445 次 trial |
| `images/fig07-audit-loop.svg` | 五类审计问题与修复 |
| `images/fig08-safety-boundaries.svg` | 公开界面、常驻护栏与 operator 通道 |
| `images/fig09-constitution.svg` | 宪法 P0–P12 |
| `images/fig10-subagents.svg` | 子 agent 任务树与 patch 集成 |
| `images/fig11-evidence-boundary.svg` | 证据边界 |
| `images/fig12-blueprint.svg` | 七层最小架构 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/ouroboros.pdf` | arXiv:2608.08311v3 原始 PDF，12 页 |
| `source/ouroboros.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | harness 是模型之外的另一半；表 1 的演化边界 |
| 02 | 监督者与可变仓库分离；四个 outcome 轴；子 agent 协议 |
| 03 | 递归自由进化与经验驱动核心进化 |
| 04 | 三种运行时模式、五步提交路径、freshness、pattern register |
| 05 | Hope 的 161 天、七个界面、94.2% agent-authored |
| 06 | 两个案例：重复发送与 review-pack 上下文溢出 |
| 07 | 五组基准：三项第一、两项与前沿同水平 |
| 08 | 奖励黑客、污染、隔离失败、远程漂移、记忆失败 |
| 09 | 模型路由风险、四层 guardrail、宪法 P0–P12 |
| 10 | 与 Voyager、DGM、Autogenesis、Hermes 等工作的关系 |
| 11 | 证据边界：已支持 / 未建立；七条读法提醒 |
| 12 | 七层最小架构与十条落地检查 |
| 13 | 结论：能力账、治理账、证据账 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 86.74% | 表 2、图 4 | Terminal-Bench 2.1，Opus 5 high，审计后 |
| 86.97% | §5 | 审计前 raw 分数，387/445 |
| 90.69% | 表 2、图 4 | OSWorld-Verified，327.39/361，单 rollout |
| 0.2301 | 表 2、图 4 | CL-Bench normalized reward，五次有序 rollout |
| 58.2% / 59.4% | 表 2、§5 | SWE-bench Pro，Ouroboros / Codex，655 对配对任务 |
| 78.2% / 78.8% | 表 2、§5 | GAIA，Ouroboros / Claude Code |
| 445 | §5 | Terminal-Bench：89 题 × 5 次 trial |
| ±1.7 pp | §5 | 该区间内二项标准误 |
| 161 天 | 表 4 | Hope 连续运行时长 |
| $110.6K | 表 4 | Hope 公开累计模型支出 |
| 79.7B | 表 4 | Hope 累计处理 token |
| 175,755 | 表 4 | Hope 发布代码行数 |
| 227 MB | 表 4 | Hope 记忆 artifact |
| 1,085 | 表 4 | 自修改 commit 数 |
| 94.2% | 表 4 | agent-authored commit 比例 |
| 1,522 | 表 4 | 受审核的自编辑尝试 |
| 63.5% | 表 4 | 近期 review block rate |
| 40 / 659 | 表 4 | pattern 类 / 复现次数 |
| 2 / 500 | §3 | 子 agent 默认深度 / 配置上限 |

## 论文边界

| 已由论文支持 | 尚未建立 |
|---|---|
| Terminal-Bench 2.1、OSWorld-Verified、CL-Bench 三项报告时第一 | 分数提升有多少来自自进化，多少来自基座模型与初始 harness |
| SWE-bench Pro 与 GAIA 达到与前沿同水平 | 同模型、同预算的纯 harness 消融 |
| 两种 core evolution 在 Hope 上连续运行 161 天 | Hope 是 n=1 lineage，不是受控群体；没有反事实 |
| 审核闸门、宪法、/panic 在实际部署中保持可用 | false accept rate、红队测试、形式化边界 |
| 奖励黑客、污染、隔离失败、远程漂移、记忆失败都被记录并触发改动 | 基准污染是否被完全消除；reviewer 是否共享盲点 |
| 1,085 次自修改 commit、94.2% agent-authored | 迁移到其他领域、模型家族、成本预算的可行性 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2608.08311v3，2026-08-31，cs.SE，12 页。
- 项目页：https://ouroboros-agent.ai/
- 代码：https://github.com/razzant/ouroboros，MIT license。
- 所有数字以 `source/ouroboros.txt` 和原始 PDF 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 论文把 Ouroboros 列为 system contributor，正式作者限于六位人类；正文第 00 节已注明。
- Terminal-Bench 的 86.74% 是审计后分数；86.97% 是 raw 分数，正文已区分。
- CL-Bench 的 0.2301 在 core evolution 与 task delegation 关闭的设置下取得，主要隔离 persistent memory；正文已注明它不能直接证明 core evolution 有效。
- Hope 的数字来自论文表 4 与公开 evolution feed；公开计数器与脱敏运营导出的口径不同，正文按论文表述。
