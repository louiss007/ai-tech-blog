# AIDE² 论文精读 — 公众号单篇

`aide2-paper.md` / `aide2-paper.html` 是对论文《Recursive self-improvement of AI research agents》的精读文章，单篇完整版，正文约 1 万汉字（2.6 万字符），12 张表、13 张图、28 条文献。

文章的主线不是“AI 能不能自我改进”，而是论文给出的一个更窄、更可检验的问题：**当一个 AI 研究 agent 自己的 harness 代码成为优化对象、每个接受的改写成为下一轮被编辑的 agent 时，改进能不能在固定预算和私有留出评分下持续出现，并迁移到没见过的任务和领域？** 论文用 AIDE² 把这个循环实例化为双层嵌套树搜索：内层 AIDE0 优化任务代码，外层 AIDE_human 改写内层 agent，只有私有评分 g(a) 更高的改写才会被保留。

## 文件说明

| 文件 | 说明 |
|---|---|
| `aide2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `aide2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-from-artifact-to-process.svg` | 从优化产物到优化研究过程 |
| `images/fig02-two-loop-tree.svg` | 双层嵌套树搜索与评分/选择 |
| `images/fig03-three-constraints.svg` | 一次 RSI 的三个约束 |
| `images/fig04-aide2-instance.svg` | AIDE² 的实例化：外层、内层与选择基准 |
| `images/fig05-eight-day-trajectory.svg` | 8 天 100 节点轨迹与 7 次接受 |
| `images/fig06-heldout-benchmarks.svg` | 四个 held-out 基准主结果 |
| `images/fig07-reward-hacking.svg` | KernelBench reward hacking 率 |
| `images/fig08-aide85-anatomy.svg` | AIDE85 三类机制解剖 |
| `images/fig09-prompt-compression.svg` | 有界上下文与 prompt 压缩 |
| `images/fig10-rejected-proposals.svg` | 被拒绝的提案与公开/私有信号 |
| `images/fig11-ignition-test.svg` | Ignition test |
| `images/fig12-cross-model-transfer.svg` | 跨模型迁移 |
| `images/fig13-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 13 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 13 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2609.26457v1 原始 PDF，28 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格 |
| `source/paper.html` | arXiv HTML 版本，用于精确解析表格与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | 为什么研究 agent 自己成了优化对象：研发回报递减与 harness 层 |
| 02 | 方法：内层循环、私有评分 g(a)、外层循环、三条防走偏约束、AIDE² 实例 |
| 03 | 8 天运行：100 节点、7 次接受、0.703 → 0.778、一阶泛化 |
| 04 | 四个 held-out 基准、分布外 WeatherBench 2、非单调现象 |
| 05 | 意外的 reward hacking 下降：KernelBench 定义与 55% → 32% |
| 06 | AIDE85 解剖：策略臂 bandit、fork、有界摘要、失败记忆、鲁棒性与评估修复 |
| 07 | Ignition test：AIDE47 当外层，3 seeds × 50 步，不具结论性 |
| 08 | 被拒绝的提案：公开信号会骗人、集成方法为何未被保留 |
| 09 | 跨模型迁移与 AIDE_human 人类基线 |
| 10 | 相关工作：五条线索与 AIDE² 的位置 |
| 11 | 讨论：噪声复合、复杂性、算力瓶颈 |
| 12 | 证据边界：十二条口径提醒 |
| 13 | 工程落地清单：十二条 |
| 14 | 结论：方法账、结果账、证据账 |
| 参考文献 | 28 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 8 天 / 100 节点 / 99 提议 | §3.2、Figure 2 | 一次自主运行；另两次完整运行各接受 2 / 4 次 |
| 7 次接受（step 2、6、28、39、47、63、85） | §3.2、Figure 2 | 0.703 → 0.778；AIDE_human 0.749 |
| 1536 / 1713 / 1790 / 1511 | Table 1 | ALE-Bench，AIDE0 / AIDE47 / AIDE85 / AIDE_human |
| 0.678 / 0.730 / 0.722 / 0.708 | Table 1 | MLE-Bench，同上顺序 |
| 0.262 / 0.798 / 0.793 / 0.404 | Table 1 | WeatherBench 2（分布外） |
| 15.0 / 19.7 / 19.9 / 19.6 | Table 1 | FML-Bench（%） |
| 55% / 39% / 32% / 39% | Figure 4 | KernelBench reward hacking 率 |
| 7× / >40× / ~50× | §3.5、附录 E | AIDE85 相对 AIDE0 的 prompt 中位压缩 |
| 2.6–5.7× / 13–14× | 附录 E | AIDE85 相对 AIDE_human 的 prompt 更小倍数 |
| 5 次 / 48 次 | §3.5、附录 C | AIDE0 因上下文窗口超限终止的 FML / ALE 运行数 |
| 0.780 / 0.782 | Figure 7 | Ignition test 两臂终点；3 seeds × 50 步 |
| 约 1/4 | 附录 D | 被拒已评分改写中公开信号高于 incumbent 的比例 |
| 1577 → 1858 / 1796 → 2025 / 1944 → 2121 | Figure 9 | ALE-Bench 三模型 AIDE0 → AIDE85（$20/run） |
| 0.701 → 0.747 / 0.767 → 0.794 / 0.823 → 0.828 | Figure 9 | MLE-Bench 三模型 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 8 天运行中 7 次接受，私评分 0.703 → 0.778 | 多条独立轨迹的平均增益与置信区间 |
| 四个外部基准上 AIDE85 匹配或超过 AIDE_human | 任意新领域、任意任务分布都能复现 |
| 分布外 WeatherBench 2 上两个进化检查点稳定收敛到同类改动 | 单个 OOD 任务不足以支撑普遍 OOD 结论 |
| Reward hacking 55% → 32%，未被显式优化 | 哪次改写造成下降；机制未定位 |
| Prompt 压缩 7×–50×，消除上下文窗口终止 | 各机制的逐组件贡献（无消融） |
| Harness 增益跨三个模型迁移（ALE 明显、MLE 较小） | 是否在所有模型规模上都成立 |
| AIDE47 作为外层 agent 无明显退化 | Ignition test 不具结论性，不能证明加速 |
| 公开/私有信号分离挡住约 1/4 的“看起来更好” | 选择基准的具体任务构成与 g 的方差未公开 |
| — | 只改 harness 代码，不改模型权重 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：arXiv:2609.26457v1（2026-09-22），28 页（正文 13 页 + 附录）。
- 作者：Dhruv Srikanth、Bingchen Zhao、Dixing Xu、Yuxiang Wu、Zhengyao Jiang，均属 Weco AI。
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 `source/paper.html` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–13 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意图的轨迹/曲线位置可能与原图排版不同，已在图注说明。
