# PPO 论文精读 — 公众号单篇

`ppo-paper.md` / `ppo-paper.html` 是对论文《Proximal Policy Optimization Algorithms》的精读文章，单篇完整版，约 6300 汉字，11 张表、6 张图、23 条文献。

文章的主线不是“PPO 比 TRPO 更强”，而是论文给出的取舍：**用裁剪的概率比构造一个悲观替代目标，在只看一阶梯度的情况下近似 TRPO 的信任域；同一批 on-policy 数据可以做多轮 minibatch 更新。** 代价是失去 TRPO 式的单调改进保证，换来实现简单、通用、可并行。

文章同时拆了几个容易被转述带偏的点：

- **`L_CLIP` 的下界是对“未裁剪替代目标”而言，不是对真实策略性能而言。** PPO 没有重新证明 TRPO 的单调改进定理；把 clip 当成有理论保证的硬信任域，是过度解读。
- **clip 不等于 KL 硬约束。** 它作用在逐样本概率比上，不直接约束整批数据的平均 KL；论文之后的研究也发现，PPO 仍可能出现较大的 KL 偏移。
- **连续控制对比只有学习曲线，没有逐环境最终分数表。** 论文 6.2 节没有给类似 Table 1 的汇总数字，文章没有编造具体分数。
- **Atari 不是“PPO 全面碾压 ACER”。** 按全部训练期平均奖励，PPO 赢 30/49；按最后 100 episode 平均奖励，ACER 赢 28/49、PPO 赢 19/49。论文的总结是“样本复杂度显著好于 A2C，和 ACER 相近，但简单得多”。
- **Table 1 的分数是归一化分数。** 随机策略 = 0，当时最好结果 = 1；-0.39 的负分主要来自 HalfCheetah，说明无裁剪的多步更新会把策略推到比随机还差。
- **MuJoCo、Roboschool、Atari 用的是三套超参数。** PPO 不是“一套超参数打天下”，`T`、`K`、`M`、`c1`、`c2` 都按领域调整。

## 文件说明

| 文件 | 说明 |
|---|---|
| `ppo-paper.md` | 公众号正文源稿，唯一事实来源 |
| `ppo-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-problem-space.svg` | 三种方法各缺一块，PPO 的目标位置 |
| `images/fig02-clip-curves.svg` | `L_CLIP` 随概率比 `r` 的变化（A>0 / A<0） |
| `images/fig03-algorithm-loop.svg` | PPO 一轮迭代：采样、GAE、K 个 epoch、同步 |
| `images/fig04-table1-scores.svg` | Table 1 的归一化分数 |
| `images/fig05-atari-wins.svg` | Atari 两种计分口径下的胜场 |
| `images/fig06-lineage.svg` | 从 TRPO 到 RLHF、DPO、GRPO 的位置 |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、关键数字 |
| 01 | DQN / Vanilla PG / TRPO 的短板；PPO 要补的缺口 |
| 02 | 策略梯度、TRPO 的 KL 约束与惩罚形式；为什么固定 β 不够 |
| 03 | 概率比、CPI、`L_CLIP`、`min` 的悲观下界、正负优势的不对称 |
| 04 | 自适应 KL 惩罚；PPO-Clip 与 PPO-Penalty 两种变体 |
| 05 | actor-critic 组合损失、GAE、算法伪代码、MuJoCo 超参数 |
| 06 | Table 1：裁剪 / 自适应 KL / 固定 KL 的归一化分数 |
| 07 | 连续控制对比：TRPO、CEM、Vanilla PG、A2C、A2C+TR |
| 08 | 3D 人形：RoboschoolHumanoid、Flagrun、FlagrunHarder |
| 09 | Atari 49 游戏：两种指标、胜场表、逐游戏差异、Atari 超参数 |
| 10 | 为什么有效：悲观目标、一阶信任域、样本复用、工程通用性 |
| 11 | 边界：经验性、基准范围、实现细节、clip 不等于 KL 受控 |
| 12 | 影响：OpenAI Five、RLHF、DPO、GRPO |
| 13 | 三句话结论 |
| 参考文献 | 23 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 0.82 | Table 1 | 裁剪 ε = 0.2 的归一化分数，11 个设置里最高 |
| -0.39 | Table 1 | 无裁剪、无惩罚；主要被 HalfCheetah 的负分拉低 |
| 0.76 / 0.70 | Table 1 | 裁剪 ε = 0.1 / 0.3 |
| 0.74 / 0.72 | Table 1 | 自适应 KL 最好 / 固定 KL 最好 |
| 21 | §6.1 | 7 个 MuJoCo 任务 × 3 个随机种子 |
| 1,000,000 | §6.1 | 每个任务的训练步数 |
| 30 / 18 / 1 | Table 2 | Atari 全部训练期平均奖励胜场：PPO / ACER / A2C |
| 19 / 28 / 1 / 1 | Table 2 | Atari 最后 100 episode 胜场：PPO / ACER / A2C / 平局 |
| 49 | §6.4 | Atari 游戏数 |
| 40M / 10M | Table 6 | 游戏帧数 / 时间步数 |
| 2048 / 10 / 64 | Table 3 | MuJoCo 的 `T` / `K` / minibatch |
| 512 / 15 / 4096 | Table 4 | Roboschool 的 `T` / `K` / minibatch |
| 128 / 3 / 32×8 | Table 5 | Atari 的 `T` / `K` / minibatch |

口径提醒：

- **`L_CLIP` 是替代目标的下界，不是性能下界。** 文章在第 03 节专门区分了这一点；引用时不要把“悲观下界”说成“单调改进保证”。
- **Table 1 是归一化分数。** 不能直接和原始回报比较；-0.39 也不是“平均回报为负”，而是归一化后的平均。
- **连续控制对比没有最终分数表。** 第 07 节只依据论文 Figure 3 的学习曲线，不编造逐环境数字。
- **Atari 是胜场统计，不是分数均值。** 49 个游戏、3 次试验，没有逐游戏显著性检验；逐游戏分数差异很大。
- **Atari 的 40M 是游戏帧，约 10M 时间步。** 引用时区分帧和时间步。
- **PPO 有两个版本。** 论文主推 `PPO-Clip`；RLHF 里常见的是带逐 token KL 惩罚的 `PPO-Penalty` 风格目标。

## 构建命令

```bash
cd paper_read/ppo-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `PPO 论文精读：用裁剪替代信任域，把策略优化做成一阶算法` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 11 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 6 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 23 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6300 汉字 / 11 表 / 13 代码块 / 6 图 / 23 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500（高度 860 ～ 1080）
```

## 发布方式

1. 用浏览器打开 `ppo-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Proximal Policy Optimization Algorithms，arXiv:1707.06347v2，2017 年 8 月
- 文章：2026-12-11
