# RL Scaling 论文精读 — 公众号单篇

`rl-scaling-paper.md` / `rl-scaling-paper.html` 是对论文《The Art of Scaling Reinforcement Learning Compute for LLMs》的精读文章，单篇完整版，正文约 1.04 万汉字，13 张表、10 张图、32 条文献。

文章的主线不是“ScaleRL 是一个更好的 RL 配方”，而是论文给出的测量框架：**把 RL 训练曲线拟合成一条有界的 sigmoid，用渐近值 A 判断天花板，用 B 和 C_mid 判断效率，再用早期曲线外推大算力表现。** 论文用累计超过 40 万 GB200 GPU 小时、最大单次 10 万小时的实验，验证了这套外推在受控条件下确实成立。

文章同时拆了几个容易被转述带偏的点：

- **40 万 GPU 小时是整个研究的累计量，不是一次运行。** 单次最大是 8B 的 10 万小时；大量消融是 3.5k–4k 小时，LOO 是每个 16k 小时。
- **A 是同分布验证集上的 mean@16 通过率，不是通用能力。** 下游 AIME-24、LiveCodeBench 只是旁证，论文承认没有完整刻画泛化。
- **ScaleRL 与 MiniMax 的 A 打平（都是 0.610）。** ScaleRL 的优势在 B（1.97 vs 1.77）；说“A 更高”并不准确。
- **前向消融和 LOO 看似矛盾，其实不矛盾。** 前向看单项增量，LOO 看组合中的边际贡献；单个组件在组合里冗余，不代表可以随便删。
- **比较 B 必须固定 A。** 原始拟合里 LOO-prompt-lvl-adv-norm 的 B=2.09 比 ScaleRL 的 1.92 高，但它的 A 只有 0.590；固定 A=0.605 后，ScaleRL 的 B=2.01 最高。
- **Scout 的 C_mid 更高，不是更低。** 4,242 > 2,542；Scout 用更少算力超过 8B，主要因为起点和天花板更高，而不是曲线更陡。

## 文件说明

| 文件 | 说明 |
|---|---|
| `rl-scaling-paper.md` | 公众号正文源稿，唯一事实来源 |
| `rl-scaling-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-rl-compute-gap.svg` | RL 算力投入与方法学缺口 |
| `images/fig02-sigmoid.svg` | sigmoid 三参数与幂律/ sigmoid 外推对比 |
| `images/fig03-three-principles.svg` | 天花板、苦涩教训、常识重估 |
| `images/fig04-scalerl-recipe.svg` | ScaleRL 七件套与流水线 |
| `images/fig05-async-pipeline.svg` | PPO-off-policy 与 PipelineRL 对比 |
| `images/fig06-loo.svg` | LOO 固定 A 后的效率排序 |
| `images/fig07-100k.svg` | 10 万小时外推与跨配方比较 |
| `images/fig08-scaling-axes.svg` | 四条 scaling 轴的 A/B/C_mid |
| `images/fig09-stability.svg` | 截断率、熵与稳定性 |
| `images/fig10-checklist.svg` | 工程决策流 |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.html` | arXiv HTML v1 原始文件；不是发布物 |
| `source/paper.txt` | 由 HTML 转出的纯文本，用于核对数字；不是发布物 |
| `source/latex/` | arXiv LaTeX 源码，用于核对表格与文献；不是发布物 |
| `source/figs/` | 论文关键图的原始 PNG，用于核对曲线；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字 |
| 01 | RL 算力账本、三个问题、sigmoid 框架、三参数、拟合流程、训练设置 |
| 02 | 三条原则：天花板、苦涩教训、常识重估 |
| 03 | ScaleRL 七件套、异步方案、CISPO/GSPO/DAPO 对比 |
| 04 | 留一法：实验阶梯、固定 A 比 B、各组件贡献 |
| 05 | 10 万小时外推、拟合窗口稳健性、跨配方比较、下游旁证 |
| 06 | 四条 scaling 轴、与 ProRL / LitePPO 的区别 |
| 07 | 稳定性：截断率、熵、大模型鲁棒性 |
| 08 | 十条边界与易误读点、六个开放问题 |
| 09 | 十二条工程清单、六项复现要点、决策流 |
| 10 | 结论：能力账、效率账、稳定性账 |
| 参考文献 | 32 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 400,000+ | 摘要 | 整个研究的累计 GPU 小时，不是单次运行 |
| 100,000 / 50,000 | 摘要、Figure 1 | 8B / Scout 的单次最大 RL 训练 GPU 小时 |
| 7,400 / 7,100 | Figure 1 说明 | 8B / Scout 的训练步数，约为 ProRL 的 3.5 倍 |
| 16,000 | §4 | 每个 LOO 实验的 GPU 小时 |
| 8,000 → 16,000 | §4 | 用前 8k 拟合，外推剩余 8k |
| 3.5k–4k | §3 | 前向消融的单次预算 |
| 0.610 | Figure 2 | ScaleRL 默认 8B 设置的渐近通过率 A |
| 0.645 / 0.655 | 附录 A.7 | 10 万小时 8B 的真实饱和区间与不同拟合窗口 |
| 0.710 | Table 1 | Scout MoE 的渐近通过率 A |
| ±0.02 | §4、附录 A.5 | 渐近性能的拟合误差边界 |
| 768 | §2 | 默认批量：48 个提示 × 每个 16 次生成 |
| 2,048 | §5 | 最大批量实验的提示数 |
| 12,288 + 2,048 + 2,048 | §2 | 思考 + 解答 + 输入预算 |
| 1,000 | §2.1 | 留出验证集提示数 |
| 2.01 / 1.92 / 0.610 | Figure 7、Table 1 | ScaleRL 固定 A 后的 B / 原始 B / 原始 A |
| 1.97 / 1.77 | Figure 2 | ScaleRL / MiniMax 的 B（A 都是 0.610） |
| 2.09 → 1.82 | Figure 7 | LOO-prompt-lvl-adv-norm 的原始 B 与固定 A 后的 B |
| 10%–15% | 附录 A.15 | 批量 768 下的截断危险区 |
| 1/6 | §5 | Scout 超过 8B 最终表现所用的 RL 算力比例 |

口径提醒：

- **A 是验证集通过率，不是能力总分。** 它依赖模型、数据、奖励和验证集构造；跨模型、跨数据不可直接横比。
- **B 和 C_mid 是相对量。** 不同 A 的曲线不能直接比 B；论文在 LOO 里固定 A=0.605 再重拟合，才是公平比较。
- **sigmoid 不是绝对正确。** 高算力段它近似幂律；对不稳定、提前饱和的配方，任何拟合都可能失真。
- **40 万小时是累计投入。** 引用时要区分“研究总投入”和“单次运行”。
- **下游只是旁证。** 论文的主指标是同分布留出验证；AIME-24、LiveCodeBench 用于说明趋势，不是泛化保证。
- **限定在单轮、可验证奖励、数学/代码。** 没有 reward model、密集奖励、多轮 agent、人类偏好。

## 构建命令

```bash
cd paper_read/rl-scaling-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `RL 也需要一套 scaling law：40 万 GPU 小时读出的 ScaleRL` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 13 张表全部无横向溢出，最宽的表为 4 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 32 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 1.04 万汉字 / 13 表 / 10 图 / 32 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×1200 ～ 1500×1300
```

## 发布方式

1. 用浏览器打开 `rl-scaling-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：The Art of Scaling Reinforcement Learning Compute for LLMs，Devvrit Khatri、Lovish Madaan、Rishabh Tiwari、Rachit Bansal、Sai Surya Duvvuri、Manzil Zaheer、Inderjit S. Dhillon、David Brandfonbrener、Rishabh Agarwal，arXiv:2510.13786v1（2025-10-15），28 页、20 图；本文以 arXiv HTML v1 与 LaTeX 源码为准。
- 文章：2026-12-06。
