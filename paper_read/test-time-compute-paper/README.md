# 测试时计算论文精读 — 公众号单篇

`test-time-compute-paper.md` / `test-time-compute-paper.html` 是对论文《Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters》的精读文章，单篇完整版，约 10,500 汉字。

文章的主线不是“推理时多想一会儿就能替代预训练”，而是把测试时计算拆成两个旋钮：提案分布（proposer）和验证器（verifier）。论文在 MATH 上比较 PRM 搜索与自我修订，发现同一种方法在不同难度的题上效果相反；按题目难度自适应分配算力，可以在特定预算点用 16 次或 64 次生成接近 best-of-N 的 64 次或 256 次，效率提升约 2–4 倍。在等 FLOPs 的比较里，小模型加测试时计算可以在简单和中等题上打赢一个约 14 倍大的模型，但在最难的题上仍然不如预训练。

文章同时拆了几个容易被转述带偏的点：4 倍是相对 best-of-N 的特定预算点，不是对所有预算成立；14 倍是“小模型 + 测试时计算”对“大模型 + 贪心解码”，且要求 base 模型 pass@1 非零；38% 的正确答案会在下一轮修订中被改错；难度估计本身要每题 2048 次采样，成本未计入总算力；PRM 的“最后一步聚合”结论依赖软标签训练，不能直接照搬。

## 文件说明

| 文件 | 说明 |
|---|---|
| `test-time-compute-paper.md` | 公众号正文源稿，唯一事实来源 |
| `test-time-compute-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-axes.svg` | 两条 scaling 轴：预训练算力与测试时算力 |
| `images/fig02-proposer-verifier.svg` | 提案分布 × 验证器的统一视角 |
| `images/fig03-policy.svg` | 按难度分配算力的策略 |
| `images/fig04-difficulty.svg` | 五档难度分箱、oracle 与预测口径 |
| `images/fig05-search.svg` | best-of-N、束搜索、前瞻搜索 |
| `images/fig06-search-results.svg` | 搜索的甜区与陷阱 |
| `images/fig07-revision.svg` | 顺序修订与并行采样的配比 |
| `images/fig08-exchange.svg` | 等 FLOPs 下的交换律胜负地图 |
| `images/fig09-checklist.svg` | 工程决策流 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.txt` | 由 arXiv HTML 转出的纯文本，用于核对数字；不是发布物 |
| `source/paper.html` | arXiv HTML 原文快照；不是发布物 |
| `source/abs.html` | arXiv 摘要页快照；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | 预训练之外的第二本账；Return、Allocation、Exchange |
| 02 | 提案分布与验证器；MCMC 类比；两条独立轴 |
| 03 | 算力最优的定义；五档难度；oracle 与预测难度；两折交叉验证 |
| 04 | MATH 12K/500；PaLM 2-S*；4/16/64/256 预算；搜索成本口径 |
| 05 | PRM 训练（蒙特卡洛软标签）；三种聚合；best-of-N/束搜索/前瞻 |
| 06 | 修订数据构造；38% 改错率；顺序 vs 并行；最优比例 |
| 07 | 4 倍怎么算；摘要与讨论的 2–4 倍口径 |
| 08 | 6ND/2ND 账；14 倍交换公式；R=0.16/0.79/22；难度地图 |
| 09 | 十条转述边界 + 六条论文局限 |
| 10 | o1/R1 之后；被验证与发生变化的部分 |
| 11 | 十二条工程清单 + 决策流程图 |
| 12 | 三句话结论 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 12,000 / 500 | §4 | MATH 训练题 / 测试题，沿用 Lightman 划分 |
| 5 档 | §3.2 | 按 base 模型每题 2048 次采样的 pass@1 分位数 |
| 2048 | §3.2 | 每题采样数；oracle 与 predicted 难度都用这个量 |
| 4 / 16 / 64 / 256 | §5–§6 | 主要生成预算点 |
| 16 vs 64 | Figure 4 | 搜索：算力最优约省 4 倍的具体比较 |
| 64 vs 256 | Figure 8 | 修订：算力最优约省 4 倍的具体比较 |
| 2–4 倍 | §8 Discussion | 论文对整体效率的保守总结；摘要写 more than 4× |
| 14 倍 | §7 | 参数放大倍数；预训练数据量固定 |
| R = 0.16 / 0.79 / 22 | §7 | 推理 token / 预训练 token 的三种负载 |
| 258× / 63× / 16× | 由论文公式计算 | M=14 时可匹配大模型总算力的推理倍率 |
| 38% | §6.1 | 正确答案在下一轮修订中被改错的比例 |
| 16 / 16 | Appendix D | PRM 每题 16 个样本；每步 16 次蒙特卡洛回放 |
| 40 轮 | §5.2 | 束搜索最大扩展轮数 |
| 25 条 | 文末 | 参考文献数量 |

十二条口径提醒：

- **4 倍是特定预算点**：搜索是低预算 16 vs 64，修订是高预算 64 vs 256；不是所有预算都省 4 倍。
- **4 倍是相对 best-of-N**：不是相对贪心解码；基线本身已经用了多次采样和验证器。
- **摘要与讨论口径不同**：摘要写 more than 4×，讨论写 2–4×；引用时带预算点。
- **14 倍是参数倍数**：预训练数据量固定，属于 LLaMA 式 scaling；不是 Chinchilla 等比例放大。
- **14 倍比较的是贪心大模型**：大模型那一侧没有额外测试时计算；不是“双方都加 TTC”。
- **14 倍有前提**：base 模型 pass@1 必须非零；最难题上测试时计算收益很小。
- **38% 是修订模型的改错率**：不是所有模型、所有任务都恰好 38%；它说明修订必须配选择机制。
- **PRM 的最后一步聚合**：在本实验的软标签训练下最好；与 Lightman/Math-Shepherd 的“最小值”结论不同。
- **PRM800k 不可直接复用**：论文发现它与 PaLM 2 分布不匹配，容易被 best-of-N 利用。
- **难度估计很贵**：每题 2048 次采样；成本未计入总算力，部署需要更便宜的预测器。
- **搜索预算按生成样本计**：验证器前向、PRM 训练、难度估计没有完全折入；真实系统里 4 倍会打折。
- **单基准、单模型族**：MATH 数学推理、PaLM 2-S*；开放式任务、Agent、代码未验证。

## 构建命令

```bash
cd paper_read/test-time-compute-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `测试时计算精读：让模型多想一会儿，能顶一个 14 倍大的模型吗` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 14 张表全部 ≤ 4 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 25 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 10,500 汉字 / 14 表 / 9 图 / 25 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1220 ～ 1500×1300
```

## 发布方式

1. 用浏览器打开 `test-time-compute-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Scaling LLM Test-Time Compute Optimally can be More Effective than Scaling Model Parameters，Charlie Snell、Jaehoon Lee、Kelvin Xu、Aviral Kumar，arXiv:2408.03314v1（2024-08-06）；本文以 arXiv HTML 转文本为准。
- 文章：2026-12-04。
