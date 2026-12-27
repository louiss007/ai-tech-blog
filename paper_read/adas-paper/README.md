# Automated Design of Agentic Systems 论文精读 — 公众号单篇

`adas-paper.md` / `adas-paper.html` 是对论文《Automated Design of Agentic Systems》的精读文章，单篇完整版，正文约 9,800 汉字（约 2.7 万字符），12 张表、12 张图、34 条文献。

文章的主线是“让 meta agent 在代码空间里搜索 agentic system”，而不是“AI 已经能自己造 AGI”。论文把 ADAS 形式化为搜索空间、搜索算法、评估函数三个组件，选择完整 Python 代码作为搜索空间，提出 Meta Agent Search：meta agent 读归档、写 thought/name/code、做两轮自反思，在验证集上评估，报错最多修 5 次，再把 agent 与分数加入归档。核心证据：ARC 上 GPT-3.5 从最强人工基线 8.0% 提升到 13.7%（迁到 Claude 3.5 Sonnet 达 48.3%）；DROP 79.4 vs 65.8、MGSM 53.4 vs 39.0、MMLU 69.6 vs 65.9、GPQA 34.6 vs 31.6；MGSM 搜出的 agent 迁到 GSM8K 达 69.5%（+25.9）。边界也写得很清楚：FM 权重冻结、meta agent 固定、仅单步问答、被评估 agent 是 GPT-3.5、每个设置只做一次搜索、只优化性能一个目标、没有系统性安全评测，且迁移并非逐格全胜。

## 文件说明

| 文件 | 说明 |
|---|---|
| `adas-paper.md` | 公众号正文源稿，唯一事实来源 |
| `adas-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-paradigms.png` | Agent 设计的四代做法：从手工到代码空间 |
| `images/fig02-three-components.png` | ADAS 三组件：搜索空间 / 搜索算法 / 评估函数 |
| `images/fig03-meta-loop.png` | Meta Agent Search 循环：读归档、写代码、自反思、评估、入档 |
| `images/fig04-framework.png` | 不到 100 行的框架：Info / FM_Module / forward() |
| `images/fig05-arc-search.png` | ARC 搜索轨迹（按 Figure 3a 读图近似） |
| `images/fig06-arc-agent.png` | ARC 最佳发现 agent：Structured Feedback and Ensemble Agent |
| `images/fig07-results.png` | 四个域主结果：最强人工 / OPRO / Meta Agent Search |
| `images/fig08-transfer.png` | 跨数学域、跨非数学域、跨模型迁移 |
| `images/fig09-discovered.png` | 三个发现 agent：同行评审、分而治之、先验证表示 |
| `images/fig10-init.png` | 初始化消融：空归档 vs 基线种子 |
| `images/fig11-cost-safety.png` | 成本、安全讨论与九条未来方向 |
| `images/fig12-evidence.png` | 证据边界：已支持 / 尚未建立 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2408.08435v2 原始 PDF（ICLR 2025，34 页） |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | 手工 Agent 的历史类比、AI-GAs / AutoML、ADAS 定义与三组件 |
| 02 | Agent 定义、ADAS 范围、与提示词/工作流/工具优化的区别 |
| 03 | 为什么选代码空间：图灵完备、可解释、复用、编码先验；以及现实折扣 |
| 04 | Algorithm 1、提示词结构、两轮自反思、错误重试 5 次、不到 100 行框架 |
| 05 | ARC 与四域设置、基线实现、模型分工与评估协议 |
| 06 | ARC 13.7% vs 8.0%、踏脚石、最佳发现 agent 的代码流程 |
| 07 | Table 1 四域结果、OPRO 对照、知识瓶颈假说 |
| 08 | MGSM 跨数学/非数学迁移、ARC 跨模型迁移与例外 |
| 09 | 三个发现 agent 的结构、名字与实现的落差、附录 G 笔误 |
| 10 | Table 6 初始化消融：空初始化在四域均超过人工基线、数学上反超 |
| 11 | $500 / $300 成本、安全措施与立场、九条未来方向 |
| 12 | 证据边界表、十个容易误读的点、实验缺口 |
| 13 | 十条工程启示、能力账 / 方法账 / 边界账 |
| 参考文献 | 34 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 13.7% vs 8.0% | Figure 3a、Table 3 | ARC，GPT-3.5 评估；最强人工基线 COT-SC 8.0% |
| 48.3% | Table 3 | ARC 最佳发现 agent 迁到 Claude 3.5 Sonnet；论文称近 50% |
| 79.4 vs 65.8 | Table 1 | DROP F1，+13.6 点；最强人工为 Role Assignment |
| 53.4 vs 39.0 | Table 1 | MGSM 准确率，+14.4 点；最强人工为 LLM Debate |
| 69.6 vs 65.9 | Table 1 | MMLU 准确率，+3.7 点；最强人工为 COT-SC |
| 34.6 vs 31.6 | Table 1 | GPQA 准确率，+3.0 点；最强人工为 Self-Refine |
| 69.1 / 30.6 / 67.6 / 32.9 | Table 1 | OPRO 提示词优化在四域的成绩；Meta Agent Search 全胜 |
| 69.5 vs 43.6；31.2 vs 18.0 | Table 2、Table 4 | MGSM → GSM8K / GSM-Hard；+25.9 / +13.2 |
| 82.6 vs 78.5；91.8 vs 89.2 | Table 4 | MGSM → SVAMP / ASDiv；+4.1 / +2.6 |
| 70.4–71.9 vs 65.8 | Table 5 | MGSM → DROP；MMLU 仅 1 个超过 65.9；GPQA 均未超过 31.6 |
| 5.0 < 6.3；38.7 < 39.3 | Table 3 | 跨模型迁移的例外：Structured Feedback 在 Haiku / Sonnet 低于最强基线 |
| 67.5 vs 53.4 | Table 6 | MGSM 上空初始化反超带种子；空初始化四域均超全部人工基线 |
| 25 / 30 轮 | §4.1、§4.2 | ARC 搜索 25 次迭代；四域各 30 次 |
| 2 轮 / 5 次 | §3、Appendix H | 设计后 2 轮自反思；运行报错最多修 5 次 |
| <100 行 | §3 | 提供 meta agent 的框架代码（不含注释） |
| $500 / $300 | Appendix J | ARC 单次搜索+评估 / 推理域单次运行；主要花在评估 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 代码空间 + Meta Agent Search 在 ARC 与四域超过选定人工基线与 OPRO | 更新 FM 权重；所有 agent 仍是冻结模型上的代码 |
| 发现 agent 可迁移到多数学/非数学域与四种模型（多数组合） | meta agent 自己进化（高阶 ADAS） |
| 空归档初始化在四域仍超过全部人工基线 | 多步交互、真实环境与工具使用 |
| 早期组合成为后期踏脚石 | 多目标优化；系统性安全/鲁棒性评测 |
| 单次运行 $300–$500（2024 年 API 价） | 多次搜索种子、自反思轮数、归档机制消融 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

注意：正文代码块内部不要再嵌套三反引号；`build_wechat.py` 会把内层反引号误判为代码块结束。表格里的 `×` 使用乘号而不是星号，避免被斜体语法吞掉；长行内代码需要靠 `S_CODE` 的 `word-break` 防止 375px 溢出。

## 来源说明

- 论文：arXiv:2408.08435v2，2025-03-02（v1 2024-08-15）；Published as a conference paper at ICLR 2025；34 页（含附录）。
- 代码：https://github.com/ShengranHu/ADAS
- 所有数字以 `source/paper_layout.txt` / `source/paper.txt` 为准；“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图 5（ARC 搜索轨迹）按 Figure 3a 读图近似，关键迭代编号与终值采用正文 / Table 3 报告值；图 6 流程按 Appendix D Code 3 整理。
- 口径提醒：正文称 meta agent 为 GPT-4，附录写明为 gpt-4o-2024-05-13；被评估 agent 与基线为 gpt-3.5-turbo-0125。Table 3 的 GPT-4 指 gpt-4o-2024-05-13，Claude-Haiku 指 claude-3-haiku-20240307，Claude-Sonnet 指 claude-3-5-sonnet-20240620。ARC 仅取 grid ≤ 5×5 的 Easy 子集，验证 20 / 测试 60，各评 5 次；四域验证 128 / 测试 800，GPQA 为 32 / 166 且评 5 次。每个设置只报告一次搜索，bootstrap CI 不包含搜索种子方差。Appendix G 将 GPQA 误写为 Reading Comprehension；Verified Multimodal Agent 实际是纯文本流程。以上均已在正文第 12 章说明。
