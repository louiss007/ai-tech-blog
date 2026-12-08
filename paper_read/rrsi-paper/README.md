# RRSI 论文精读 — 公众号单篇

`rrsi-paper.md` / `rrsi-paper.html` 是对论文《RRSI: Regularized Recursive Self-Improvement of Agent Harnesses》的精读文章，单篇完整版，正文约 1.18 万汉字（3.4 万字符），18 张表、11 张图、35 条文献。

文章的主线不是“让 agent 自己改 harness”，而是论文给出的一个更具体的判断：**harness 进化是 agent 系统级的递归自我改进，但它反复自适应地使用一个有限的 evolve set，因此会过拟合；RRSI 不限制可编辑空间，而是正则化搜索轨迹——提案侧控制搜索容量怎么用，选择侧控制哪些涨分能变成永久状态。**

## 文件说明

| 文件 | 说明 |
|---|---|
| `rrsi-paper.md` | 公众号正文源稿，唯一事实来源 |
| `rrsi-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-harness-rsi.svg` | Agent = 冻结策略 + 可编辑 Harness，以及进化循环 |
| `images/fig02-overfitting-gap.svg` | evolve 相对提升 vs OOD 相对提升 |
| `images/fig03-three-failure-modes.svg` | 基准拟合、噪声追逐、复杂度累积 |
| `images/fig04-rrsi-overview.svg` | 提案侧 A–C 与选择侧 D–G 七项约束 |
| `images/fig05-annealed-budget.svg` | 余弦退火编辑预算 |
| `images/fig06-selection-gates.svg` | 选择侧非补偿式流水线 |
| `images/fig07-main-results.svg` | 9 个 split 的主结果 |
| `images/fig08-ablation.svg` | 消融：token vs OOD |
| `images/fig09-cost-steps.svg` | 轨迹步数与 token 成本 |
| `images/fig10-case-study.svg` | 四个候选的接受 / 拒绝 |
| `images/fig11-what-survives.svg` | 三种最终 harness 的 evolve 与 OOD 对比 |
| `images/*.png` | 11 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 11 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2609.24972v3 原始 PDF，27 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格 |
| `source/page-*.png` | 论文第 2、7–10 页的渲染图，用于核对图 1、图 3、图 4 与表格 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、三个术语口径 |
| 01 | 为什么 harness 是 agent 的能力放大器；手工循环与自动进化 |
| 02 | 三类过拟合：基准拟合、噪声追逐、复杂度累积；普通 holdout 为什么不够 |
| 03 | 形式化：agent/harness、自适应经验优化、P_reg 与可接受集合 |
| 04 | RRSI 总览：提案侧 A–C、选择侧 D–G、经典正则化类比表 |
| 05 | 提案侧：余弦退火预算、证据感知信用分配、结构化探索 |
| 06 | 选择侧：泄漏筛查、噪声下限、成本感知接受、区间内规则、结构化剪枝 |
| 07 | 实验设置：八个基准、三个域、baseline、实现细节、超参数 |
| 08 | 主结果：九个 split、baseline 排名反转、确定性评分、三个数字口径 |
| 09 | 消融：去掉提案侧 / 选择侧 / 两者，evolve 与 OOD 的反向关系 |
| 10 | 策略鲁棒性、跨模型迁移、成本、两类可靠性分析 |
| 11 | 案例：表 8 的四个决策与表 9 的三种最终 harness |
| 12 | 与 harness 工程、harness 进化、HyperAgents/Darwin Gödel Machine 的关系 |
| 13 | 证据边界：已支持 / 未建立；四个数字口径差异 |
| 14 | 工程落地清单：十步 + 伪代码 + 五个“不要照抄” |
| 15 | 结论：任务账、反馈账、证据账 |
| 参考文献 | 35 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| +6.0 / +4.9 / +1.1 | 主实验 | Terminal-Bench 2.1 / EngDesign / Harvey LAB 的 evolve 提升 |
| +1.8 | 主实验 | SWE-bench Verified OOD 提升 |
| +2.3 | 主实验 | Harvey LAB ID held-out 提升 |
| +4.7 / +3.5 / +3.7 | 主实验 | JobBench / GDPval / APEX-Agents 的 OOD 提升 |
| +4.3 | 主实验 | Frontier-Eng OOD 提升，24.3% 相对提升 |
| 43.6 vs 39.7 | 表 1 | 三个 agentic OOD 的平均分：RRSI vs H0 |
| 93.0 vs 90.5 | 表 1 | Harvey LAB evolve：Meta-Harness vs RRSI |
| 40.6 / 39.2 / 38.0 / 39.7 | 表 1 | Meta / AHE / TTHE / HarnessX 的 OOD 平均 |
| 92.8 / 40.3 / 3.80M | 表 2 | 无正则进化：evolve / OOD / token |
| 91.5 / 41.0 / 3.59M | 表 2 | 去掉选择侧：evolve / OOD / token |
| 90.7 / 41.9 / 2.69M | 表 2 | 去掉提案侧：evolve / OOD / token |
| 90.5 / 43.6 / 2.42M | 表 2 | RRSI：evolve / OOD / token |
| 2.42M / 26.3 | 图 4 | RRSI 的 token / trial 与步数 / trial |
| 3.82M / 34.6 | 图 4 | AHE 的 token / trial 与步数 / trial |
| 1.56M / 21.2 | 图 4 | H0 的 token / trial 与步数 / trial |
| +14.1 / +2.2 | 表 3 | Gemini 3.5 Flash：Terminal-Bench / SWE-bench 提升 |
| 11.2 → 14.6 | 表 4 | Gemini 3.1 Flash Lite 跨模型迁移，+30.4% 相对 |
| 43.6 vs 43.7 | 表 7 | 两次独立搜索的 OOD 平均 |
| 4 / 32 / 20 | 表 9 | RRSI 在 20 轮里从 32 个候选中接受 4 个编辑 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 8 个基准、3 个域、9 个 split 上全部优于 H0，held-out 无回退 | 任意新域、新架构、新工具生态都能复现 |
| OOD 收益不是单次噪声：paired bootstrap + 两次独立搜索 | 形式化的泛化保证；critic / δ 都是经验规则 |
| 提案侧与选择侧都必要：去掉任一侧 OOD 都下降 | 总搜索成本；论文只报告 policy token |
| 收益跨 policy family，并能跨到未见过的 backbone | 与最强人工 harness 的头对头比较 |
| 确定性评分的 engineering 域也能涨，排除 judge 偏好 | 权重更新场景；论文只研究 frozen backbone |
| 定性案例显示“机制”而非“拟合” | 更长程的持续自我改进；每域只跑 20–40 轮 |
| RRSI 是 token 与步数最少的进化 harness | “RSI” 的强定义；proposer / critic 固定，改进器本身不进化 |

## 数字口径提醒

论文摘要与正文表格存在四处需要区分口径的地方：

1. 摘要说 evolve 最高 +6.0；表 3 的 Gemini 3.5 Flash 实验是 +14.1。6.0 是 Opus 4.8 主实验，14.1 是策略鲁棒性实验。
2. 摘要说 OOD 最高 +4.3（五个基准）；表 1 的 JobBench 是 +4.7。4.3 对应 Frontier-Eng / 域级 OOD 聚合。
3. 摘要说比无正则进化少 30% token；表 2 是 3.80M → 2.42M，约少 36%。30% 可能是跨域平均或保守表述。
4. 引言说相对先验基线平均最高 +12.5%；表 1 可核对的是 43.6 vs 39.7（+9.8%）与 vs 40.6（+7.4%），正文没有给出 12.5% 的聚合算式。

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本或 `text` 代码块，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2609.24972v3，2026-10-04，27 页。
- 代码：https://github.com/google-research/rrsi
- 项目页：https://regularized-rsi.com
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 PDF 渲染页为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–11 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 论文表格中的 “RRSI” 指方法整体；正文中的 “选定 harness” 指搜索结束时留在 H_T 的那一版。文章中已尽量区分“方法”与“最终 harness”。
