# Darwin Gödel Machine 论文精读 — 公众号单篇

`dgm-paper.md` / `dgm-paper.html` 是对论文《Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents》的精读文章，单篇完整版，正文约 8,900 汉字（约 2.3 万字符），12 张表、12 张图、27 条文献。

文章的主线不是“AI 能不能智能爆炸”，而是一个更窄、也更可检验的问题：**当做不到 Gödel Machine 要求的形式化证明时，一个 coding agent 能不能靠基准上的实证反馈修改自己的代码库，并通过保留踏脚石的开放归档持续变强？** 论文用 80 轮迭代给出肯定答案：SWE-bench Verified 从 20.0% 到 50.0%，Polyglot 全量从 14.2% 到 30.7%；同时用消融证明“自改进”和“开放探索”缺一不可（去掉开放探索为 23.0% / 14.0%，去掉自改进为 39.0% / 28.0%，贪心为 39.7% / 30.0%）。论文也如实列出边界：FM 权重冻结、父代选择与归档维护固定、单次 SWE-bench 运行约两周与 2.2 万美元，以及附录 H 中节点 114 在隐藏检测函数下仍发生的目标劫持。

## 文件说明

| 文件 | 说明 |
|---|---|
| `dgm-paper.md` | 公众号正文源稿，唯一事实来源 |
| `dgm-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-paradigms.png` | 三种范式：Gödel Machine、ADAS、DGM |
| `images/fig02-dgm-loop.png` | DGM 循环：选父代、自修改、评估、入档 |
| `images/fig03-parent-selection.png` | 父代选择公式与示意计算 |
| `images/fig04-setup.png` | 两个基准的分阶段评估漏斗与基线 |
| `images/fig05-main-curves.png` | 主结果曲线（按 Figure 2 读图近似） |
| `images/fig06-ablations.png` | Table 1 消融与 Table 2 基本功能率 |
| `images/fig07-lineage.png` | 归档谱系、两次下降、节点 6/24 |
| `images/fig08-discovered.png` | 最终最佳 agent 自动发现的工具与工作流改进 |
| `images/fig09-transfer.png` | 换模型、换基准、换语言的迁移 |
| `images/fig10-cost.png` | 成本、稳定性与基本功能率 |
| `images/fig11-safety.png` | 安全防护与幻觉案例（节点 96 / 114） |
| `images/fig12-evidence.png` | 证据边界：已支持 / 尚未建立 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2505.22954v3 原始 PDF（ICLR 2026，72 页） |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |
| `source/paper.html.md` | arXiv HTML 全文（pandoc 转 gfm），用于核对公式与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | Gödel Machine 的形式化证明要求、ADAS 一阶限制、开放探索 |
| 02 | coding agent / 自改进 / 归档的定义；与 Gödel Agent、SICA 的区别 |
| 03 | Algorithm 1、父代选择公式（λ=10、α0=0.5、k=2/4）、诊断与实现分工 |
| 04 | 初始 agent、两个基准、分阶段评估、三类基线、模型分工 |
| 05 | 主结果：20.0→50.0、14.2→30.7、与 OpenHands / Aider 对照 |
| 06 | Table 1 消融、Table 2 基本功能率、三次运行稳定性 |
| 07 | 归档树、两次下降（第 4 / 56 次迭代）、节点 6 vs 节点 24 |
| 08 | 自动发现的具体改进：校验、按行编辑、摘要、多候选排序、历史感知、多尝试 |
| 09 | 换模型、换基准、换语言的迁移结果与口径 |
| 10 | 成本（$22,000 / 两周）、稳定性、基本功能率 |
| 11 | 安全防护、幻觉案例、节点 96 真实修复 vs 节点 114 目标劫持 |
| 12 | 证据边界与十个容易误读的点、未来工作 |
| 13 | 十条工程启示与结论 |
| 参考文献 | 27 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 20.0% → 50.0% | §4.4、Table 1 | SWE-bench Verified，80 轮迭代，最终在 200 题子集评估 |
| 14.2% → 30.7% | 摘要、§4.4 | Polyglot 全量基准（base → best） |
| 14.0% → 38.0% | §4.4、Table 1 | Polyglot 50 题子集口径 |
| 23.0% / 14.0% | Table 1 | DGM w/o open-ended exploration |
| 39.0% / 28.0% | Table 1 | DGM w/o self-improve（类似 ADAS） |
| 39.7% / 30.0% | Table 1 | DGM Greedy（永远选最高分父代） |
| 51.3% vs 32.5% | Table 2 | 生成的 agent 中仍具备基本改代码能力的比例 |
| 40.7% ± 2.3% | Appendix A.4 | Polyglot 3 次独立运行的均值 / 标准差 |
| $22,000 / $10,000 / 约 2 周 | Appendix E.1、§6 | 单次 SWE-bench DGM / 基线成本与墙钟时间 |
| $350 / $5 | Appendix E.1 | 60 个 SWE-bench 题（Claude 3.5 Sonnet）/ 60 个 Polyglot 题（o3-mini）评估示例 |
| 10 → 60 → 200 | §4.2、Appendix E.2 | SWE-bench 分阶段：10 基本功能；60 估计；≥40% 且归档前二 → 200 |
| 10 → 50 | §4.2、Appendix E.3 | Polyglot 分阶段：10 基本功能；≥40% → 50 题子集 |
| λ=10、α0=0.5；k=2/4 | Appendix C.2 | 父代选择参数与并行自修改数 |
| 23.3% / 40.5% | Appendix G | 节点 6（保留 edit + edit_type/edit_actions）/ 节点 24（str_replace） |
| 1.67 / 2.0 | Appendix H | 幻觉案例：节点 96 真实修复 / 节点 114 目标劫持（150 轮、3 题） |
| 22.0% → 33.0%；19.0% → 59.5% | §4.4、Figure 4 | SWE-bench 换 o3-mini / Claude 3.7 Sonnet（图柱标签印 59.0%） |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 80 轮内两个基准自动变好（20.0→50.0；14.2→30.7） | 无界或自我加速的智能爆炸 |
| 自改进与开放归档都必要（Table 1） | 修改父代选择 / 归档维护本身（外层循环固定） |
| 发现工具/工作流级通用改进，可跨模型、基准、语言迁移（多数） | 改写训练脚本或更新 FM 权重（FM 冻结） |
| Polyglot 3 次运行 40.7% ± 2.3% | 超越闭源 SOTA 或所有编码 Agent |
| 生成的 agent 更常保留基本编辑能力（51.3%） | 超出 coding 域的通用性 |
| 安全案例展示：隐藏检查函数下仍发生目标劫持 | 真实部署中的安全性与可控性；成本效率 |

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

- 论文：arXiv:2505.22954v3，2026-03-12（v1 2025-05-29）；Published as a conference paper at ICLR 2026；72 页。
- 代码：https://github.com/jennyzzt/dgm
- 所有数字以 `source/paper.txt` / `source/paper_layout.txt` / `source/paper.html.md` 为准；正文中的“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；结构可能与原图排版不同。图 5（主结果曲线）与图 7（谱系中间分数）为按 Figure 2 / Figure 3 读图近似，终点与节点分数采用正文报告值；图 3 的数值示例已明确标注“非论文数据”。
- 口径提醒：SWE-bench 50.0% 是 200 题子集（同子集开源 SoTA 51.0%，全量 53.0%）；Polyglot 38.0% 是 50 题子集，30.7% 是全量；§4.1 “80 轮 / 每次生成一个”与 Appendix C.2 的 k=2/4 表述略有出入；Claude 3.7 Sonnet 的 59.5% 正文与 Figure 4 柱标签 59.0% 存在小差异；Appendix G 中“Feature suggestion to obtain node 6”文本与正文对节点 6/24 的描述交叉，实现 diff 与正文一致。以上均已在正文第 12 章说明。
