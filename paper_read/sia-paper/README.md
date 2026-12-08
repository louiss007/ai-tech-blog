# SIA 论文精读 — 公众号单篇

`sia-paper.md` / `sia-paper.html` 是对论文《SIA: Self Improving AI with Harness & Weight Updates》的精读文章，单篇完整版，正文约 1.27 万汉字（3.72 万字符），18 张表、14 张图、29 条文献。

文章的主线不是"又一个自改进 agent"，而是论文标题里那个容易被忽略的 **&**：SIA 把两条长期分开的研究路线接进同一个闭环。harness 学派让 meta-agent 改写 scaffold、冻结权重；test-time training 学派用人工 RL 流水线更新权重、冻结 harness。SIA 让一个 Feedback-Agent 同时掌握两个动作，并在 LawBench、TriMul、MAGIC 去噪三个异质任务上证明：双杠杆在每个任务上都严格优于只动 harness 的单杠杆。

但文章也把论文的证据边界写清楚了：三个任务里，有两个任务"越过前 SOTA"几乎完全由权重杠杆完成；论文缺一个 **W-only** 对照，因而无法证明"两个杠杆互补、缺一不可"；没有 compute-matched、没有方差、没有监督 baseline；Feedback-Agent 是冻结的 Claude Sonnet 4.6，改进机制本身没有自我改进。SIA 支持的是"在 verifier-rich 任务上，harness 循环之后加权重更新有显著帮助"，不是"通用自改进 AI"。

## 文件说明

| 文件 | 说明 |
|---|---|
| `sia-paper.md` | 公众号正文源稿，唯一事实来源 |
| `sia-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 三个任务的主结果 |
| `images/fig02-two-silos.svg` | 两个孤岛与 SIA 的桥 |
| `images/fig03-architecture.svg` | Meta / Task / Feedback 三个 agent |
| `images/fig04-two-levers.svg` | 两个杠杆与交错执行 |
| `images/fig05-lawbench.svg` | LawBench 结果 |
| `images/fig06-trimul.svg` | TriMul 结果 |
| `images/fig07-denoising.svg` | MAGIC 去噪结果 |
| `images/fig08-ablation-delta.svg` | 消融与贡献分解 |
| `images/fig09-harness-changes.svg` | 三个任务的 harness 改动清单 |
| `images/fig10-reward-routing.svg` | 奖励形状到算法的路由 |
| `images/fig11-complementarity.svg` | 两个杠杆的 2×2 |
| `images/fig12-landscape.svg` | 自改进系统的版图 |
| `images/fig13-evidence-boundary.svg` | 证据边界 |
| `images/fig14-blueprint.svg` | 最小闭环与十条检查 |
| `images/*.png` | 14 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 14 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/sia.pdf` | arXiv:2605.27276v2 原始 PDF，15 页 |
| `source/sia.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/sia-html.html` | arXiv HTML 版本，用于核对图表 |
| `source/figures/` | 论文原始图 1 的四个 PNG，用于核对 Codex / Claude Code baseline |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | 两个孤岛：harness 学派与 test-time training 学派；表 1 的二元边界 |
| 02 | 三个 agent、两个动作、一条完整轨迹；沙箱与三步协议 |
| 03 | harness 更新与权重更新的递推、成本与边界；"软标签"与实际的 stall-triggered |
| 04 | LawBench：TF-IDF + LinearSVC 到 50.0%，PPO 到 70.1% |
| 05 | TriMul：1.14× 到 14.02×，entropic weighting 与 91.9% runtime 降低 |
| 06 | MAGIC：GRPO、np.clip + np.rint，0.241 到 0.289 |
| 07 | 消融：W+H > H，但缺 W-only；两个任务靠权重过线 |
| 08 | harness 改了什么：解析器、重排器、错误反馈、计时、配置驱动 |
| 09 | 权重改了什么：领域直觉与六种 RL 算法的路由 |
| 10 | 关键区分：harness 让模型会搜索，权重让模型知道；互补与缺失对照 |
| 11 | 与 DGM、Meta-Harness、Hyperagents、TTRL、EUREKA 的关系 |
| 12 | 证据边界：已支持 / 部分支持 / 未建立；六个口径问题 |
| 13 | 最小闭环与十条落地检查 |
| 14 | 结论：能力账、机制账、证据账 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 70.1% / 45.0% | 表 3、图 5 | LawBench top-1，SIA-W+H / 前 SOTA；差 25.1 个百分点 |
| 50.0% | 表 3、图 5 | LawBench SIA-H；比初始 13.5% 高 36.5 个百分点 |
| 13.5% | 表 3 | LawBench Initial，A1 + gpt-oss-120b |
| 19.3% / 17.3% | 图 1、图 5 | LawBench Codex 5.5 / Claude Code Opus 4.7 |
| 1,017 / 1,161 µs | 表 2、图 6 | TriMul runtime，SIA-W+H / 前 SOTA；快 12.4% |
| 14.02× | 表 3、图 6 | TriMul 相对 baseline 加速；SIA-H 只有 1.14× |
| 12,483 µs | 表 3、图 6 | TriMul SIA-H；相对 baseline 1.14× |
| 12,921 / 9,481 µs | 图 1、图 6 | TriMul Codex 5.5 / Claude Code Opus 4.7 |
| 0.289 / 0.240 | 表 3、图 7 | Denoising mse norm，SIA-W+H / 前 SOTA；高 20.4% |
| 0.241 | 表 3、图 7 | Denoising SIA-H；仅比前 SOTA 高 0.001 |
| 0.218 / 0.232 | 图 1、图 7 | Denoising Codex 5.5 / Claude Code Opus 4.7 |
| 5,332 / 913 | 表 2 | LawBench 训练 / 测试样本 |
| r=32，4×10⁻⁵ | §6.1 | LoRA rank 与学习率 |
| 3 / 6 | §7.3 | 报告任务数 / 描述的 RL 算法数 |
| 15 页 | arXiv | v2，2026-05-28，cs.AI / cs.CL |

## 论文边界

| 已由论文支持 | 尚未建立 |
|---|---|
| 三个任务上 SIA-W+H 严格优于 SIA-H | W-only 对照；没有它无法证明两个杠杆互补 |
| 三个任务上 SIA-W+H 超过论文报告的前 SOTA | compute-matched 对照；没有 GPU 小时 / 美元成本 |
| harness 改动是软件工程类：工具、解析、重试、计时 | 方差 / 多 seed；没有误差棒 |
| 权重改动是领域模式类：罪名区分、H100 kernel、非负整数 | LawBench 的监督学习 baseline |
| 六种 RL 算法可按奖励形状路由 | Feedback-Agent 选择策略的日志与消融 |
| Feedback-Agent 读完整轨迹而非聚合分数 | 跨任务迁移；三个任务各自独立跑 |
| 耦合 Goodhart 被明确写入 limitations | 改进机制的自我改进；Feedback-Agent 是冻结的 |
| | 耦合 Goodhart 的实证 / OOD 测试 |

## 口径提醒

- 论文摘要的 "25.1% over prior SOTA" 是 **25.1 个百分点**（70.1 − 45.0），不是相对提升；相对提升是 55.8%。
- "12.4% faster" 和 "20.4% over prior SOTA" 是 **相对提升**，不是百分点。
- 图 1 的 "Baseline (no SIA)" 不是裸的 gpt-oss-120b，而是 **Meta-Agent 初始 scaffold A1 下的 gpt-oss-120b**；A1 本身已经是 SIA 的一部分。
- 图 1 的 Codex / Claude Code 没有在正文描述 prompt、工具、预算，比较需谨慎。
- §1.3 写 "Triton kernel"，§6.3.2 与图 6 写 "CUDA kernel"；任务定义不一致。
- §7.3 写 "deferred to v2"，但这篇论文本身就是 v2；这句话是 v1 遗留。

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2605.27276v2，2026-05-28，cs.AI / cs.CL，15 页，25 条参考文献。
- 作者：Prannay Hebbar、Yogendra Manawat、Samuel Verboomen、Alesia Ivanova、Selvam Palanimalai、Kunal Bhatia、Vignesh Baskaran；Hexo Labs 与 University of Oxford。
- 所有数字以 `source/sia.txt`、`source/sia-html.txt` 和原始 PDF 为准；正文中的"大意""论文原话"均指英文原文的转述，不是逐字翻译。
- 图 1–14 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 图 1 的 Codex / Claude Code 数值来自论文 Figure 1 的原始 PNG（`source/figures/fig1_chart.png`），正文没有给出这些 baseline 的设置。
- Codex 版本按图例为 Codex 5.5，Claude Code 版本按图例为 Opus 4.7。
- TriMul 的 runtime 与 reward 可互换：score = 1500/runtime；正文在图 8 用 runtime 是为了让"越低越好"的方向在视觉上区分开。
- LawBench 的 "25.1%" 口径、TriMul 的 Triton/CUDA 不一致、v2 里的 "deferred to v2" 均已在正文第 12 章标注。
