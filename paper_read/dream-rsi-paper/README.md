# Dream-RSI 论文精读 — 公众号单篇

`dream-rsi-paper.md` / `dream-rsi-paper.html` 是对论文《Dream-RSI: Recursive Self-Improvement through Evolving Worlds》的精读文章，单篇完整版，正文约 1.1 万汉字（2.7 万字符），9 张表、17 张图、27 条文献。

文章的主线不是"又一个自改进 agent"，而是论文标题里那个容易被忽略的层级：**Dream-RSI 改进的不是模型，也不是 harness，而是"探索策略"本身。** 它把一次完整发现留下的树当成回放模拟器，让候选策略在树里"做梦"——读已记录的结果、走不同的路径、换不同的并行批次、提前停止——从而把元层评估从"长 rollout"变成"读记录"。在 9 个任务、4 个领域上，发现质量有竞争力，若干设置下明显减少了发现 agent 的调用。

但文章也把证据边界写清楚了：kernel 和 harness 的结果最强；数学优化是一胜一平一负，而且胜的幅度很小；Lasso 的平均改进主要由 RCV1 一个数据集驱动，Pro 在另外五个数据集上反而更慢。回放只覆盖"已实现的搜索空间"，学的是分配效率，不是发现能力；选择规则保证的是"回放分数不更差"，不是"线上任务分数不更差"；harness 没有固定策略对照，因为额外跑一次完整搜索估计超过 10 万美元。Dream-RSI 支持的是"在树状、可重放、verifier-rich 的发现任务上，可以闭环改进探索策略"，不是"通用 RSI"。

## 文件说明

| 文件 | 说明 |
|---|---|
| `dream-rsi-paper.md` | 公众号正文源稿，唯一事实来源 |
| `dream-rsi-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-loop.svg` | 三层循环总览 |
| `images/fig02-dilemma.svg` | 固定策略 vs 在线元优化的两难 |
| `images/fig03-replay-world.svg` | 发现树作为回放模拟器 |
| `images/fig04-three-layers.svg` | 线上 / 回放 / 做梦三层结构 |
| `images/fig05-interface.svg` | 根 + 叶子、批量动作与 worker |
| `images/fig06-online-offline.svg` | 一次外层迭代的完整流程 |
| `images/fig07-objective.svg` | 质量—成本 Pareto + 并行惩罚 |
| `images/fig08-policy-code.svg` | 代码即策略与 prefix-only 约束 |
| `images/fig09-tasks.svg` | 9 个任务、4 个领域、受控基线 |
| `images/fig10-kernel.svg` | KernelBench 四个任务 |
| `images/fig11-math.svg` | 数学优化一胜一平一负 |
| `images/fig12-lasso.svg` | Lasso 平均数与逐数据集差异 |
| `images/fig13-harness.svg` | Terminal-Bench 2.1 结果 |
| `images/fig14-ablation.svg` | 历史积累与语义指导消融 |
| `images/fig15-behavior.svg` | 探索行为的九轮演化 |
| `images/fig16-landscape.svg` | 相关工作版图 |
| `images/fig17-boundary.svg` | 三档证据边界 |
| `images/*.png` | 17 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 17 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/dream-rsi.pdf` | arXiv:2609.14858v2 原始 PDF，25 页 |
| `source/dream-rsi.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/dream-rsi-html.html` | arXiv HTML 版本，用于核对图表 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、关键数字、术语口径 |
| 01 | 探索策略的两难：固定策略 vs 在线元优化 |
| 02 | 核心洞察：历史不是上下文，是一台可重放的模拟器 |
| 03 | 三层循环：线上探索、回放世界、做梦改进 |
| 04 | 形式化：发现树、A(T)、批量动作、线上/离线转移 |
| 05 | 一条完整轨迹：rollout、候选、评分、改写、部署 |
| 06 | 回放目标：质量—成本 Pareto 前沿 + 并行惩罚 |
| 07 | 策略如何被改写：代码即策略、prefix-only、beta 旋钮 |
| 08 | 实验设置：9 个任务、4 个领域、Recursive Fixed 基线 |
| 09 | GPU kernel：同性能更少代数、相近预算更高分数 |
| 10 | 数学优化：Sum Diff 胜、Circle 平、Autocorr 负 |
| 11 | Lasso：平均数陷阱与 RCV1 驱动 |
| 12 | Harness：0.7247 → 0.8090，但缺固定策略对照 |
| 13 | 消融：全历史 > 当前轮；回放 > 语义指导；先省后扩 |
| 14 | 与相关工作、世界模型、记忆复用的关系 |
| 15 | 证据边界：已支持 / 部分支持 / 尚未建立 |
| 16 | 工程启示：十个问题、最小骨架、什么时候不该用 |
| 17 | 结论：能力账、机制账、证据账 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 9 / 4 | 摘要、§4 | 9 个任务、4 个领域；10 组任务—基座配置 |
| 2.43× / 1.79× | 图 3 | VGG16 / LayerNorm 达到可比性能所需代数更少 |
| 2.09× / 1.44× | 图 3 | ConvDiv / ConvMax 在相近预算下分数更高 |
| 3,587.1 → 2,931.0 ms | 图 4 | Lasso 六留出集平均运行时间（Gemini-3.1-Pro） |
| 550 → 317 | 图 4 | 同一设置的发现 agent 调用次数 |
| 2,516.7 → 2,350.6 ms | 图 4 | Lasso 六留出集平均运行时间（Gemini-3.7-Flash） |
| 3,200 → 1,879 | 图 4 | 同一设置的发现 agent 调用次数 |
| 1.145427 / 1.143975 | 表 1 | Sum–Difference，Dream-RSI / SimpleTES |
| 1.456375 / 1.453675 | 表 1 | Autocorrelation，Dream-RSI / SimpleTES（越低越好） |
| 2.635983 | 表 1 | Circle Packing，Dream-RSI 与最强结果并列 |
| 0.7247 → 0.8090 | 图 5 | Terminal-Bench 2.1 全套分数 |
| 0.75 / 0.79 | 图 5 | Claude Code / Meta-Harness 对照 |
| 1.90 / 1.59 | 表 2 | ConvDiv：全历史 / 只用当前轮历史 |
| 786 / 430 | 表 2 | 两种历史的发现 agent 调用次数 |
| 110 → 50 → ~90 | 图 7 | ConvDiv 九轮中的评估尝试数 |
| 162× / 27× | §4.3 | 相对 SimpleTES 51,200 次调用的倍数（不同基座） |
| M = 4 | 表 3 | 每次离线阶段评估的候选策略数，含当前策略 |

## 论文边界

| 已由论文支持 | 尚未建立 |
|---|---|
| 8 个科学发现任务、9 组配置上，回放分数不低于固定基线 | 线上任务分数的单调性；选择只保证回放分数 |
| kernel：2.43× / 1.79× 更少代数；2.09× / 1.44× 更高分数 | 超出已实现搜索空间的泛化；回放不能评估未记录分支 |
| harness：0.7247 → 0.8090，超过 CC 0.75 / MH 0.79 | harness 的固定策略对照（成本 > 10 万美元） |
| ConvDiv：全历史 1.90 > 当前轮 1.59 | 多世界收益与多算力收益的完全解耦 |
| ConvDiv：回放优于语义指导 | 语义指导下降的具体数值 |
| 策略学到「先省后扩」的探索节奏 | 多 seed、误差棒、逐轮方差 |
| 数学优化：一胜一平一负（摘要口径准确） | 所有任务都更高效；数学并非全面领先 |
| Lasso：Pro / Flash 平均运行时间都下降 | Pro 在 5/6 数据集上更慢；平均由 RCV1 驱动 |
|  | 与 SimpleTES 的 compute-matched 比较 |
|  | wall-clock / 美元节省；策略开发 agent 成本未计入 |
|  | 对象层能力提升；基座模型并未变强 |
|  | 长期复利；只跑了 5–10 轮外层迭代 |

## 口径提醒

- 论文摘要是「9 个任务、4 个领域」；表 3 有 10 行，因为 Lasso 用了两个基座。更精确的说法是 9 个任务、10 组任务—基座配置。
- 「2.43× fewer generations」是效率，不是质量；不是「最终性能高 2.43 倍」。
- 「2.09× higher score」是相近预算下的效果，不是同等调用数下的效果。
- 「162× fewer calls」跨了模型基座（Gemini vs gpt-oss-120b），不是 compute-matched。
- 「0.8090 vs 0.79」是 +1.9 个百分点；「+8.4 分」是相对种子 0.7247 说的。
- Autocorrelation 越低越好；Dream-RSI 的 1.456375 比 SimpleTES 的 1.453675 差。
- Lasso 的平均数由 RCV1 驱动；Pro 逐数据集是 5 慢 1 快，Flash 是 5 快 1 慢。
- 回放分数是相对每棵树的历史最好分数归一化的，策略不能因为「发现更好的解」而得分；它学的是分配效率。

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2609.14858v2，2026-10-06，cs.CL；正文 11 页，全文 25 页，27 条参考文献。
- 作者：Tong Zheng、Xidong Wu、Zheng Zhang、Zhankui He、Chaoyi Zhang、Benjamin Coleman、Ruoqiao Wei、Di Bai、Haolin Liu、Rui Liu、Xue Wang、Yue Zhuan、Wang-Cheng Kang、Renkai Xiang、Heng Huang、Xinwu Cheng、Yunsong Guo（17 人）。
- 机构：Google；Google DeepMind；University of Maryland, College Park；University of Virginia。
- 代码：github.com/zhengkid/Dream-RSI；项目页：dream-rsi.com。
- 所有数字以 `source/dream-rsi.txt`、`source/dream-rsi-html.html` 和原始 PDF 为准；正文中的「大意」「论文原话」均指英文原文的转述，不是逐字翻译。
- 图 1–17 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 图 10 的曲线为示意，终值与倍数来自论文图 3；图 12 的逐数据集差值由论文图 4 计算；图 14 右图只画方向，不画具体数值。
