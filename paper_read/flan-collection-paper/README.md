# Flan Collection 论文精读 — 公众号单篇

`flan-collection-paper.md` / `flan-collection-paper.html` 是对论文《The Flan Collection: Designing Data and Methods for Effective Instruction Tuning》的精读文章，单篇完整版，约 10,190 汉字。

文章的主线不是“3B 打败 175B”，而是“同一个 3B 基座下，数据配方能把公开集合的差距拉到多大”。论文用 T5-XL 3B、同一套评测，逐个拆开 Flan 2022 的四个设计决定：混合 zero-shot/few-shot/CoT prompt、任务规模化、输入反转、数据源配平；再用 10 个 zero-shot/few-shot 指标对比 Flan 2021、P3++、Super-Natural Instructions，并在 12 个单任务微调任务上比较 Flan-T5 与 T5 的起点。文章保留了论文的负结果（zero-shot BBH −1.9）、内部不一致（1,873 vs 1,836）、启发式比例（30% 输入反转）和“3B 胜 175B”的跨模型口径。

## 文件说明

| 文件 | 说明 |
|---|---|
| `flan-collection-paper.md` | 公众号正文源稿，唯一事实来源 |
| `flan-collection-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-collections-timeline.svg` | 公开指令微调集合的三波浪潮 |
| `images/fig02-four-methods.svg` | 四个设计决定：混合 prompt、任务规模化、输入反转、数据源配平 |
| `images/fig03-eval-setup.svg` | Held-In / CoT / Held-Out 三组评测与 Table 1 读法 |
| `images/fig04-mixed-prompts.svg` | 混合 prompt 的示意曲线：5% / 10% / 10–90% |
| `images/fig05-task-scaling.svg` | 任务规模化：Held-In 约 200 见顶，Held-Out 到 1,836 仍涨 |
| `images/fig06-input-inversion.svg` | 输入反转的三种例子与去掉后的指标下降 |
| `images/fig07-source-balance.svg` | 数据源配平的留一法结果与等权/加权取舍 |
| `images/fig08-single-task.svg` | 单任务微调的 12 个任务提升与收敛示意 |
| `images/*.png` | 8 张 2x PNG，1500×1080 ～ 1500×1240 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper_v2.pdf` | arXiv v2 PDF，用于核对数字；不是发布物 |
| `source/paper_v2_clean.txt` | 从 arXiv HTML 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、七个概念、论文结构与本文对应 |
| 01 | 公开集合的三波浪潮：第一波、第二波、合成数据/人类反馈 |
| 02 | 实验设置：T5-XL 3B、Held-In 8、CoT 5、Held-Out 57+23 |
| 03 | 总账：Table 1 的方法消融、集合对比、3B 对 30B/175B |
| 04 | 方法一：混合 prompt 设置，5% / 10% / 10–90% |
| 05 | 方法二：任务规模化，Held-In 见顶 vs Held-Out 继续涨 |
| 06 | 方法三：输入反转，30% 混入，买迁移不买保持 |
| 07 | 方法四：数据源配平，留一法、等权 vs 加权、与 OPT-IML 的 94% 重叠 |
| 08 | 起点账：单任务微调的 Pareto 改善、收敛加速、绿色 AI |
| 09 | 为什么有效：六条解释与证据强度 |
| 10 | 局限与口径：14 件事 |
| 11 | 后视镜：checkpoint、数据配方、评测意识 |
| 12 | 工程清单：何时用、数据怎么配、训练怎么设、评测怎么做 |
| 13 | 关键数字与口径速查；12 条口径提醒；5 个易误读数字；三个账本 |
| 参考文献 | 60 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 3B | §3 | T5-XL；所有消融的固定基座 |
| 1,836 / 15M | Figure 2 | Flan 2022 任务数 / 样本数；正文另有一处 1,873 |
| 8 / 5 / 57 / 23 | §3、A.3 | Held-In / CoT / MMLU / BBH 的任务数 |
| 73.8 / 74.8 | Table 1 | Flan 2022 Held-In，zero-shot / few-shot |
| 35.8 / 34.1 | Table 1 | Flan 2022 CoT，zero-shot / few-shot |
| 50.3 / 52.4 | Table 1 | Flan 2022 MMLU，zero-shot / few-shot |
| 26.2 / 39.3 | Table 1 | Flan 2022 BBH，zero-shot / few-shot |
| 33.9 / 35.2 | Table 1 | Flan 2022 BBH-CoT，zero-shot / few-shot |
| +3.3 / +12.0 | Table 1 | Held-In 对次优 3B 的 zero/few 提升 |
| +10.2 / +8.5 | Table 1 | CoT 对次优 3B 的 zero/few 提升 |
| +4.2 / +17.6 | Table 1 | MMLU 对次优 3B 的 zero/few 提升 |
| −1.9 / +8.5 | Table 1 | BBH 对次优 3B 的 zero/few 提升（zero 为负） |
| +7.9 / +8.3 | Table 1 | BBH-CoT 对次优 3B 的 zero/few 提升 |
| 50.3 / 52.4 vs 49.1 / 47.1 | Table 1 | 3B Flan 2022 vs 175B OPT-IML 的 MMLU |
| 39.3 vs 35.7 | Table 1 | 3B Flan 2022 vs 175B OPT-IML 的 BBH few-shot |
| 64.9 / 41.4 / 47.3 | Table 2 | 等权混合的 Held-In / CoT / MMLU |
| 66.4 / 40.1 / 48.1 | Table 2 | 加权混合的 Held-In / CoT / MMLU |
| 30% | §3.4、B | 输入反转的混入比例（每 10 条常规配 3 条反转） |
| 94% / 2,067 / 2,207 | §3.6 | 与 OPT-IML 的任务重叠（按 OPT-IML 定义，不去重） |
| 46% / 28% / 25% | §3.6 | Flan 2022 的 Flan 2021 / P3 / SNI 权重；46% 实际是 Muffin |
| +16.7 / +8.7 / +7.8 | Figure 5 | 单任务 FT 提升：AI2 Science / ARC / RTE |
| +2.6 / +0.0 / +0.1 | Figure 5 | 单任务 FT 提升：CondaQA / CxC / MedNLI |
| 100k / 0.001 / 128×512 | A.2 | 单任务 FT 步数 / 学习率 / batch |

十二条口径提醒：

- **Table 1 的斜杠是 zero-shot / few-shot**，不是两个模型，也不是两个数据集；
- **“3–17%”是跨指标范围**，zero-shot BBH 是 −1.9，+17.6 是 few-shot MMLU；
- **“次优 3B”只含 T5-XL 集合**，不含 OPT-IML 30B/175B；
- **3B 胜 175B 是跨模型比较**，不是受控的参数量实验；
- **Held-Out 只是“不在指令微调集合里”**，不是“预训练没见过”；
- **Held-In 是保持，不是泛化**；它高不代表新任务强；
- **任务数 1,873 与 1,836 不一致**；引用用 1,836，并注明另一处；
- **输入反转 30% 是启发式**，不是最优比例；
- **数据源权重靠直觉**，留一法只缩小搜索空间；
- **主表没有误差棒**，+0.1/+0.0 不要过度解读；
- **单任务 FT 超参数固定**，基线调参后提升可能缩小；
- **Pareto 只在 12 个任务上**，不是所有 NLP 任务。

五个容易误读的数字：

- **+17.6**：这是 few-shot MMLU 对次优 3B（Flan 2021 的 34.8）的提升，不是对 175B 的提升；
- **−1.9**：这是 zero-shot BBH，Flan 2022 的 26.2 低于 Flan 2021 的 28.1；论文唯一输的单元格；
- **50.3 vs 49.1**：3B Flan 2022 与 175B OPT-IML 的 MMLU zero-shot 只差 1.2；真正拉开差距的是 few-shot（52.4 vs 47.1）；
- **1,836 / 1,873**：同一篇论文的两个任务数；Figure 2 和摘要用 1,836，§3.3 开头用 1,873；
- **+16.7**：这是单任务微调里 AI2 Science 的提升，不是 BoolQ，也不是零样本提升。

## 构建命令

```bash
cd paper_read/flan-collection-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Flan Collection：指令微调的四个设计决定` 在 375px 与 430px 下均为 2 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 19 张表全部无横向溢出，最宽的表为 6 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 10,190 汉字 / 19 表 / 8 图 / 60 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×1080 ～ 1500×1240
```

## 发布方式

1. 用浏览器打开 `flan-collection-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：The Flan Collection: Designing Data and Methods for Effective Instruction Tuning，Longpre、Hou、Vu 等，Google Research，ICML 2023，arXiv:2301.13688v2（2023-02-14）；本文以 v2 为准。
- 文章：2026-12-08。
