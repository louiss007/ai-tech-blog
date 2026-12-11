# Let's Verify Step by Step 论文精读 — 公众号单篇

`lets-verify-paper.md` / `lets-verify-paper.html` 是对论文《Let's Verify Step by Step》的精读文章，单篇完整版，约 9,022 汉字。

文章的主线不是“过程监督全面胜利”，而是把它拆成一个有条件的结果：在 MATH 这种可自动判最终答案、生成器固定、用 best-of-N 搜索的场景里，步级过程监督训练出的 PRM 比只监督最终答案的 ORM 更会挑解——500 题留出子集、best-of-1860 下是 78.2% 对 72.4%，多数投票 69.6%。但 78.2% 是选择准确率，不是 pass@1；大规模 ORM 与 PRM 的训练集并不可比；真正的因果证据来自小规模同数据、只换监督形式的合成监督实验。

文章也拆了几个容易被转述带偏的点：78.2% 只来自 500 题子集且主结果没有多 seed 方差；ORM 的 100 解/题训练集与 PRM800K 数量级不同；自动判分有“答案对、过程错”的假阳性；过程监督只标到第一个错误步，因此 5.8 个点可能是保守估计；小规模实验的监督来自 PRM-large 而非人类；2.6× 是拟合斜率比；OOD 题数正文 224、表内 234；MathMix 表 2 六项相加约 1.785B，正文写 1.5B；生成器不做 RL，78.2% 不是端到端系统成绩。

## 文件说明

| 文件 | 说明 |
|---|---|
| `lets-verify-paper.md` | 公众号正文源稿，唯一事实来源 |
| `lets-verify-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-supervisions.svg` | ORM 的终局标签 vs PRM 的步级标签 |
| `images/fig02-pipeline.svg` | 生成器、ORM/PRM、best-of-N 与自动判分 |
| `images/fig03-prm800k-loop.svg` | PRM800K 的主动学习循环与两阶段 |
| `images/fig04-data-balance.svg` | Phase 1/2 的解正确率与步正确率 |
| `images/fig05-large-scale.svg` | Best-of-N 示意曲线：78.2 / 72.4 / 69.6 |
| `images/fig06-small-scale.svg` | 小规模三种监督的同数据对比 |
| `images/fig07-active-learning.svg` | 80/20 配方与 2.6× 数据效率 |
| `images/fig08-ood.svg` | AP/AMC 四组新考试的 best-of-100 |
| `images/fig09-scoring.svg` | 四种评分策略的 2×2 组合 |
| `images/fig10-checklist.svg` | 引用前的十个口径问题 |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |
| `source/paper.txt` | 由 PDF 转出的纯文本，用于核对数字；不是发布物 |
| `source/ar5iv.html` | ar5iv HTML 快照，便于检索；不是发布物 |
| `source/paper_ar5iv.txt` | 由 ar5iv HTML 抽出的纯文本；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个概念、结构地图、关键数字 |
| 01 | CoT 的误差传播；ORM vs PRM；三个倾向过程监督的理由；Uesato 的负结果 |
| 02 | 研究范围（固定生成器、不做 RL）；两个规模；MathMix；生成器格式微调；ORM/PRM 结构 |
| 03 | PRM800K：三级标签、两阶段、主动学习、500 题测试集、标注质检 |
| 04 | 大规模结果：72.4 / 78.2 / 69.6；best-of-1860；差距随 N 扩大；难度分解 |
| 05 | 小规模受控：两个混杂因素、三种监督、PRM-large oracle、两个结果监督基线 |
| 06 | 主动学习：80/20、2.6× 斜率比、选择池饱和、迭代重训的负结果 |
| 07 | OOD：AP/AMC 表、224 vs 234、聚合 72.9% |
| 08 | 信用分配、对齐影响与负对齐税、测试污染、PRM 的 false positives |
| 09 | 与 Uesato 的表面冲突：监督规模轴上的不同位置 |
| 10 | 四种评分策略、20% 阈值、两套数据规模的账 |
| 11 | 十二条口径 + 五个容易误读的数字 |
| 12 | 五条工程判断：领域、格式、结构、数据、评测 |
| 13 | 关键数字速查 + 三句话结论 |
| 参考文献 | 29 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 78.2% | §3 Figure 3 | PRM，MATH 500 题子集，best-of-1860 |
| 72.4% | §3 Figure 3 | ORM，同一评测 |
| 69.6% | §3 Figure 3 | 多数投票，同一评测 |
| 5.8 / 8.6 | 计算 | PRM 对 ORM / 多数投票的领先 |
| 2.6× | §4.2 | 主动学习的数据效率估计 |
| 86.7% / 80.0% / 86.7% / 53.2% | §5 Table 1 | PRM 在 AP Calc / Chem / Physics / AMC 上 |
| 72.9% | §5 Table 1 | OOD 聚合 PRM |
| 63.8% / 61.3% | §5 Table 1 | OOD 聚合 ORM / 多数投票 |
| 234 / 224 | §5 | 表内题数 / 正文题数 |
| 80 万 / 7.5 万 / 1.2 万 | §2.4 | PRM800K 过滤后标签 / 解 / 题 |
| 1,085,590 / 101,599 | Appendix B | 原始标签 / 解 |
| 500 | Appendix C | 留出评测题数 |
| 1.5B / 1.785B | Appendix A | MathMix 正文 / 表 2 相加 |
| 20% | Appendix H | 合成监督的负标签阈值 |
| 75% | Appendix B | 标注员录用一致率门槛 |

十二条口径提醒：

- **78.2% 是 best-of-1860 的选择准确率**，不是 pass@1，也不是模型独立解题率。
- **评测集只有 500 题**，绝对数字置信区间不窄，主结果没有多 seed 方差。
- **大规模 ORM 与 PRM 训练集不可比**：ORM 每题 100 个均匀解、数量级更大；PRM 主动学习、偏向错答案、数量级更小。
- **自动判分有假阳性**：答案对、过程错的解会被 ORM 标成正样本。
- **过程监督只标到第一个错误步**：标更多的话 PRM 优势可能更大，5.8 个点可能是保守估计。
- **小规模实验的监督来自 PRM-large**：结论继承 oracle 的偏差与 20% 阈值。
- **四种评分策略差异只有 0.8 个点**（77.4–78.2）。
- **乘积评分对长解有轻微不利**：每多一步多乘一个小于 1 的概率。
- **2.6× 是拟合斜率比**，不是严格 A/B；200 样本/题时低于趋势线；迭代重训不稳定是负结果。
- **OOD 正文 224 vs 表 234**；题数只有两百多，best-of-100。
- **MathMix 表 2 六项相加约 1.785B，正文说 1.5B**；去污染只做字符串/ngram 匹配。
- **生成器固定、不做 RL**：78.2 不是端到端 RL 系统，也不证明过程监督在数学之外成立。

五个容易误读的数字：

- **78.2**：500 题子集、best-of-1860 的选择准确率，不是“模型能做对 78.2% 的 MATH”。
- **72.4**：ORM 与 PRM 训练集不可比；受控实验的差距形态不同。
- **2.6×**：主动学习的斜率比估计，仅在 MATH、仅在这个设置。
- **224 / 234**：正文 224，表格相加 234，论文未解释。
- **63.8 / 72.9**：OOD 只有 234 题、best-of-100，绝对差距的误差不小。

## 构建命令

```bash
cd paper_read/lets-verify-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Let's Verify Step by Step 精读：过程监督、PRM800K 与 78.2% 的口径` 在 375px 与 430px 下均为 3 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 13 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 29 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,022 汉字 / 13 表 / 10 图 / 29 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×800 ～ 1500×1050
```

## 发布方式

1. 用浏览器打开 `lets-verify-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：Let's Verify Step by Step，Hunter Lightman、Vineet Kosaraju、Yura Burda、Harri Edwards、Bowen Baker、Teddy Lee、Jan Leike、John Schulman、Ilya Sutskever、Karl Cobbe，OpenAI；ICLR 2024；arXiv:2305.20050（2023-05-31）。
- 文章：2026-12-08。
