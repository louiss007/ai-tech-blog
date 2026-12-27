# Gödel Agent 论文精读 — 公众号单篇

`godel-agent-paper.md` / `godel-agent-paper.html` 是对论文《Gödel Agent: A Self-Referential Agent Framework for Recursively Self-Improvement》的精读文章，单篇完整版，正文约 2.2 万字符（约 8,400 汉字），6 张表、12 张图、30 条文献。

文章的主线不是“AI 能不能智能爆炸”，而是一个更窄、也更可检验的问题：**当基座 LLM 的权重冻结时，一个 LLM 智能体能不能在运行时读取并改写自己的全部代码，包括“负责改写代码”的那部分？** 论文的实现是运行时内存 + monkey patching + 递归主函数；受限版本 Gödel-base 在 DROP / MGSM / MMLU / GPQA 上达到 80.9 / 64.2 / 70.9 / 34.9，四项都达到或超过 Meta Agent Search，MGSM 高出 10.8 个百分点。无约束版本 Gödel-free 更高（90.5 / 90.6 / 87.9 / 55.7），但论文明确说明这主要来自 agent 自发调用 GPT-4o 等更强模型，不是同口径比较。

## 文件说明

| 文件 | 说明 |
|---|---|
| `godel-agent-paper.md` | 公众号正文源稿，唯一事实来源 |
| `godel-agent-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01.png` | 三种智能体范式与自由度 |
| `images/fig02.png` | Gödel Agent 模块图：读改自身代码 |
| `images/fig03.png` | π 与 I 的联合递归、四个基本动作 |
| `images/fig04.png` | 运行时内存、monkey patching 与递归深度 |
| `images/fig05.png` | 四个基准的主结果对比 |
| `images/fig06.png` | 四个任务的最优策略组合 |
| `images/fig07.png` | 动作计数：读、分析、改占大头 |
| `images/fig08.png` | 消融与 100 次鲁棒性试验 |
| `images/fig09.png` | Game of 24 的代表性优化轨迹 |
| `images/fig10.png` | 四种初始策略的准确率曲线 |
| `images/fig11.png` | 证据边界：已支持 / 尚未建立 |
| `images/fig12.png` | 十条工程检查项 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2410.04444v4 原始 PDF |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |
| `source/paper.html.md` | arXiv HTML 全文抓取，用于核对公式与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | 三种范式：手写、元学习优化、自指；自由度与人工先验 |
| 02 | 形式化：π 与 I 的联合递归、四个动作、Algorithm 1 |
| 03 | 实现：运行时内存检查、monkey patching、递归主函数、goal prompt、辅助工具 |
| 04 | 实验：四个基准、数据划分、6 循环 × 30 步、基线、base 与 free |
| 05 | 主结果：base 的四项对比、free 的模型升级混淆、成本口径 |
| 06 | 四个任务的最终策略、MGSM 代码骨架、动作统计 |
| 07 | 消融：thinking / error handling 最关键；92% 临时下降、14% 最终变差 |
| 08 | Game of 24：切换到穷举搜索、轨迹、初始策略敏感性、能力上限 |
| 09 | 讨论：人机类比、可执行的测试时计算、未来方向、安全与限制 |
| 10 | 边界：十个容易误读的点 |
| 11 | 工程启示：十条检查项 |
| 12 | 结论：能力账、方法账、边界账 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 80.9 / 64.2 / 70.9 / 34.9 | Table 1 | Gödel-base 在 DROP / MGSM / MMLU / GPQA |
| 79.4 / 53.4 / 69.6 / 34.6 | Table 1 | Meta Agent Search 的对应成绩 |
| 90.5 / 90.6 / 87.9 / 55.7 | Table 1 | Gödel-free；允许调用更强模型，非同口径 |
| +1.5 / +10.8 / +1.3 / +0.3 | §5.3、Table 1 | base 相对 Meta Agent Search 的百分点差 |
| 约 15 美元 / 300 美元 | Appendix D | 四个数据集完整进化一次的成本量级 |
| 92% / 4% / 14% | §6.2 | 100 次 MGSM 试验：临时下降 / 意外终止 / 最终变差 |
| 6 × 30 | §5.2 | 每任务 6 个独立循环，每轮最多 30 步 |
| 128 / 800、32 / 166 | Appendix B | 除 GPQA 外验证/测试；GPQA 验证/测试 |
| 50.8 / 49.4 / 57.1 / 60.4 | Table 2 | 去掉 think / err / run / LLM 后的 MGSM |
| 0.57→0.69、0.21→0.45、0.11→0.38、0→0.38 | Figure 5(b)（读图估计） | ToT / CoT / Naive / Incorrect format |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 同一套框架可在四个基准上跑通 | 完整 RSI：基座 LLM 权重始终冻结 |
| base 四项均达到或超过 Meta Agent Search | 无界或自我加速的智能爆炸 |
| MGSM 高出 10.8 个百分点 | 自动发现优于人类 SOTA 的新算法 |
| Game of 24 能改写成穷举搜索并到 100% | 开放域、长程任务上的有效性 |
| 无约束版本会自行调用更强模型 | 大规模系统里仍能理解并改写自己 |
| 86% 的试验最终不低于起点 | 形式化的安全性或收敛保证 |
| 初始策略越强，收敛越快 | 与 OpenDevin 等复杂系统的直接对比 |
| 错误回退能降低意外终止 | 每一步都单调提升 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

注意：正文代码块内部不要再嵌套三反引号；`build_wechat.py` 会把内层反引号误判为代码块结束。`Σ∗` 使用 Unicode 星号算子而不是 `*`，避免被斜体语法吞掉。代码块里的长行会被 `pre-wrap` 折行，写作时尽量控制在 40 字符以内。

## 来源说明

- 论文：arXiv:2410.04444v4，2025-05-31；ACL 2025 主会。
- 代码：https://github.com/Arvid-pku/Godel_Agent
- 所有数字以 `source/paper.txt` / `source/paper.html.md` 为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- Figure 4、5、6 的条形高度/曲线数值为按坐标轴读图估计，正文与 README 均已标注；精确值以论文原文为准。
- Gödel-base 的“closed-book；GPT-3.5”按 Table 1 与 §5.2/Appendix B 的表述转述；Gödel-free 的高分与调用 GPT-4o 的混淆按 §5.3 原文说明。
