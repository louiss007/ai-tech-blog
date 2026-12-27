# PPL 论文精读 — 公众号单篇

`ppl-paper.md` / `ppl-paper.html` 是对论文《Preference-Based Policy Learning》的精读文章，单篇完整版，约 11,900 汉字，14 张表、15 个代码块、9 张图、30 条文献。

文章的主线不是“PPL 是 DPO 的祖先”，而是论文真正做的那个窄问题：**当仿真器不可靠、奖励函数写不出来、专家也做不出目标行为时，能不能让机器人自己演示，让专家只回答“这个比那个好”，并把排序变成一个可以指导策略搜索的回报估计？** PPL 的答案是有条件地可以：在三个低维任务上，它用比“每轮都问专家”更少的演示次数，学到了可用策略。

文章同时拆了几个容易被转述带偏的点：

- **PPL 学的不是奖励函数。** 它学的是定义在行为直方图上的线性打分 J_t(μ)=<w_t,μ>；w_t 依赖当前存档，可升可降，不是 V*，也不是环境里固定的奖励。
- **“无仿真器”是设计目标，不是实验结论。** 方法不需要前向模型，但三个实验都在 Roborobo 里完成；论文没有物理机器人实验。
- **专家是脚本 oracle，不是人。** 迷宫和双机器人的偏好都由真实目标函数模拟；没有人类实验，也没有排序噪声实验。
- **39 是演示轮数，不是 39 个比特。** 每轮专家要把新策略与存档策略排序；按 t(t−1)/2 的约束计数，39 轮对应约 741 条成对约束，不能直接和 APRIL 的“15 个比特”比较。
- **3 倍和 10 倍是相对 Expert-Only 的演示次数。** 不是相对 IRL 的样本效率；论文没有 IRL 基线。每轮内部还有 n_g×λ 次策略执行，总成本没有报告。
- **收敛证明是玩具模型上的单步保证。** 布尔 BvR、bitflip 变异、足够小的 α_t、存档策略单调链、无噪声偏好；结论是“每步至少 1/(eN) 的概率前进一步”，不是到最优的有限时间界。
- **BvR 是“一袋 SMS”。** 时间占比直方图丢掉了访问顺序；需要顺序的任务可能分不开。线性效用也是一个强假设。
- **熵初始化没有得到实验支持。** 迷宫无显著改进，双机器人后期可能有害。
- **121 维对不上。** 按“9 个输入 × 10 个隐层 + 10 × 2 个输出”算是 110 维；论文写 121，未解释差额。

## 文件说明

| 文件 | 说明 |
|---|---|
| `ppl-paper.md` | 公众号正文源稿，唯一事实来源 |
| `ppl-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（HAL inria-00625001，17 页含封面） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-problem-space.svg` | 三条常规路线与 PPL 的位置 |
| `images/fig02-ppl-loop.svg` | 演示、排序、学习、自训练四步循环 |
| `images/fig03-bvr.svg` | 传感器-动作流 → ε-聚类 → 时间占比直方图 |
| `images/fig04-ranksvm.svg` | 排序约束 → RankSVM → SMS 权重 |
| `images/fig05-selftraining.svg` | (1+λ)-ES、回报估计与多样性项 |
| `images/fig06-riverswim.svg` | RiverSwim 的布尔行为与一步改进下界 |
| `images/fig07-riverswim-results.svg` | 4×4 RiverSwim 的趋势示意 |
| `images/fig08-maze-robots.svg` | 迷宫 3 倍、双机器人 10 倍加速 |
| `images/fig09-lineage.svg` | PPL → APRIL → DRLHP → RLHF/DPO |
| `images/*.png` | 9 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、五个关键数字 |
| 01 | 群体机器人、仿真器两个限制、四个约束 |
| 02 | RL、IRL、直接策略学习三条路线与 PPL 的位置 |
| 03 | 四步循环、两个存档、与 RL / IRL 的区别 |
| 04 | BvR：SMS、ε-聚类、时间占比、维度一致性、四个代价 |
| 05 | RankSVM、J_t、w_t 与 V* 的区别、约束数量 |
| 06 | (1+λ)-ES、F=J+αE、多样性 Δ、α 调整规则、rollout 成本 |
| 07 | 最大熵初始化、最大多样性初始化、两个前提 |
| 08 | RiverSwim 的 Proposition 1 / 2、证明假设、off-by-one |
| 09 | Roborobo、机器人平台、五个算法、41 次重复 |
| 10 | 4×4 RiverSwim：Novelty 先到、PPL 累计更多 |
| 11 | 迷宫：39 对 140、BvR 对参数表示、Novelty 失败 |
| 12 | 双机器人：10 倍、稀疏偏好、熵初始化反效果 |
| 13 | 口径：39 轮、3 倍、10 倍、41 次平均、oracle |
| 14 | 十条边界：无真机、oracle、丢顺序、线性效用、玩具证明等 |
| 15 | 谱系：PPL → APRIL → PbF → DRLHP → RLHF/DPO |
| 16 | 三句话结论 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 39 / 140 | §4.3 | 迷宫演示次数：PPL / Expert-Only，约 3 倍 |
| 10 | §4.4 | 双机器人相对 Expert-Only 的演示次数加速 |
| 6334 | §4.2 | 4×4 RiverSwim 中 BvR 可区分的行为数 |
| 4^16 | §4.2 | 对应的策略总数，约 43 亿 |
| 41 | §4.1 | 每个实验的独立运行次数 |
| 121 | §4.1 | 论文写的策略参数维度 |
| 1/(eN) | §3.6 | 每步生成 μ* 的概率下界 |
| t(t−1)/2 | §3.3 | t 轮后的成对排序约束数 |
| 50 | §4.3 | 迷宫平局的距离 / 时间阈值 |
| 2000 / 16 | §4.3 / §4.2 | 迷宫 / 4×4 的时间跨度 |
| 0.45 / 1000 | §4.1 | BvR 的 ε / SMS 数上限 |
| 7 / 10 / 5 / 20 | §4.1 | λ / 迷宫 n_g / 双机器人 n_g / 初始化 n_g |

口径提醒：

- **39 是演示轮数。** 每轮专家要把新策略与存档策略排序；39 轮对应约 741 条成对约束，不是 39 个比特。
- **3 倍和 10 倍是专家交互的加速。** 不是总 rollout 或 wall-clock 的加速；论文没有报告这些成本。
- **3 倍和 10 倍是相对 Expert-Only。** 不是相对 IRL；论文没有 IRL / RL 基线。
- **4×4 RiverSwim 是人工问题。** 论文摘要说的两个机器人问题是迷宫和双机器人；4×4 用来做可枚举分析。
- **专家是脚本 oracle。** 迷宫用距离和到达时间，双机器人用共同探索的格子数；没有人类实验。
- **收敛是单步保证。** 不是全局收敛率；证明用的 bitflip 变异也不是实验里的 (1+λ)-ES。
- **121 维对不上。** 按 9×10+10×2 算是 110；论文未解释，复现要留意。

## 构建命令

```bash
cd paper_read/ppl-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）、`pdftotext`（仅重新提取论文时需要）。

## 发布检查

- 标题 `让专家只做比较：Preference-Based Policy Learning 论文精读` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 14 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,900 汉字 / 14 表 / 15 代码块 / 9 图 / 30 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，宽 1500（高度 960 ～ 1040）
```

## 发布方式

1. 用浏览器打开 `ppl-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Preference-Based Policy Learning，ECML PKDD 2011，LNCS 6911，pp. 12–27；HAL inria-00625001，2011 年 9 月
- 文章：2026-12-13
