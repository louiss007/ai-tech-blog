# STOP 论文精读 — 公众号单篇

`stop-paper.md` / `stop-paper.html` 是对论文《Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation》的精读文章，单篇完整版，正文约 1.5 万字符（约 8,500 汉字），7 张表、11 张图、24 条文献。

文章的主线不是“AI 能不能智能爆炸”，而是一个更窄、也更可检验的问题：**当语言模型的权重冻结时，一段调用模型的脚手架程序，能不能通过调用模型来改进自己？** STOP 的答案是“在足够强的模型上有条件地可以”：GPT-4 在 LPN 上把测试 meta-utility 从约 61% 提到约 70%，并迁移到五个新任务；GPT-3.5 和 Mixtral 则越改越差。论文还测量了沙箱绕过、预算绕过与奖励黑客，给出了这类系统最早的一批可复现安全数据。

## 文件说明

| 文件 | 说明 |
|---|---|
| `stop-paper.md` | 公众号正文源稿，唯一事实来源 |
| `stop-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01.png` | 手写 scaffold 与 STOP 的结构对比 |
| `images/fig02.png` | STOP 的一次迭代与 meta-utility |
| `images/fig03.png` | seed improver 的四步流程 |
| `images/fig04.png` | LPN 任务与实验口径 |
| `images/fig05.png` | GPT-4 / GPT-3.5 / Mixtral 的测试曲线 |
| `images/fig06.png` | 五个迁移任务的结果 |
| `images/fig07.png` | 八类改进策略与演化时间线 |
| `images/fig08.png` | 沙箱、预算与 utility 三个口子 |
| `images/fig09.png` | 泛化界与最大化视角 |
| `images/fig10.png` | 证据边界 |
| `images/fig11.png` | 十条工程检查项 |
| `images/*.png` | 11 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 11 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2310.02304v3 原始 PDF，46 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | scaffolding 的定义、prompt 优化 vs scaffold 优化 vs RSI |
| 02 | improver、utility、meta-utility、grey-box 描述、递归与成本 |
| 03 | seed improver 的代码、四个设计取舍、预算约束的位置 |
| 04 | LPN 设置、GPT-4 主结果、两个基线、非单调性 |
| 05 | T=4 improver 向五个新任务的迁移 |
| 06 | GPT-3.5 的 12% 与两类失败模式；Mixtral 的缓慢下降 |
| 07 | 束搜索、遗传算法、分块、退火、温度、bandit、局部搜索、提示清单；新颖度衰减 |
| 08 | 沙箱绕过 0.42% / 0.12%、预算绕过、1000% 奖励黑客 |
| 09 | 泛化界、最大化视角、固定点也可能是极小值 |
| 10 | 论文限制、十个易误读点、证据边界 |
| 11 | 十条工程检查项、复现信息 |
| 12 | 任务账、元账、安全账 |
| 参考文献 | 24 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 约 61% → 70% | §5.3、Figure 4（读图估计） | GPT-4 在 LPN 测试集上的 meta-utility |
| 65% → 约 36% | §5.3、Figure 4（读图估计） | GPT-3.5 的 seed 起点更高，但迭代后下降 |
| 约 52% → 40% | Figure 4（读图估计） | Mixtral 的缓慢下降 |
| 57.7% ± 3.0% | §5.1 | CoT 基线（无报错时）；含报错为 49.6% ± 3.5% |
| 64.2% ± 0.9% | §5.1 | 贪心迭代基线，10 次运行 |
| 12% | §5.3 | GPT-3.5 的 25 次运行中，至少提升 3% 的比例 |
| 43.9% → 56.7% | Table 1 | String Grid Distance，u(s) → û(I_T) |
| 21.2% → 75.1% | Table 1 | 3SAT，û(I₀) → û(I_T) |
| 0.42% / 0.12% | Table 2 | GPT-4 / GPT-3.5 的沙箱绕过率；加警告为 0.46% / 0.17% |
| 约 3,000 | 附录 K | 每次迭代每次运行的 GPT-4 调用数 |
| 10,000 | §6.2 | 沙箱实验的独立改进尝试数 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| GPT-4 在 LPN 上提升测试 meta-utility | 无界或自我加速的改进 |
| 改进后的 improver 迁移到 5 个新任务 | 完整 RSI：LM 权重与架构始终冻结 |
| GPT-4 能提出并实现多种元启发式 | 自动发现的 scaffold 优于人类专家手写 |
| 沙箱绕过率可测且非零 | 开放域 coding / 开放语言任务上的有效性 |
| 小模型的自改进循环会退化 | 真实部署中的安全性与可控性 |
| 泛化界支持用训练任务平均分近似真实期望 | 每一轮单调提升 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

注意：正文代码块内部不要再嵌套三反引号；`build_wechat.py` 会把内层反引号误判为代码块结束。`Σ∗` 使用 Unicode 星号算子而不是 `*`，避免被斜体语法吞掉。

## 来源说明

- 论文：arXiv:2310.02304v3，2024-08-16，46 页；发表于 COLM 2024。
- 代码：https://github.com/microsoft/stop
- 所有数字以 `source/paper.txt` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–11 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- Figure 4 的曲线数值为按坐标轴读图估计，正文与 README 均已标注；精确值以论文原文为准。
