# DPO 论文精读 — 公众号单篇

`dpo-paper.md` / `dpo-paper.html` 是对论文《Direct Preference Optimization: Your Language Model is Secretly a Reward Model》的精读文章，单篇完整版，约 8800 汉字，14 张表、7 张图、30 条文献。

文章的主线不是“DPO 比 PPO 更强”，而是论文给出的那个恒等式：**在带 KL 约束的奖励最大化问题里，最优策略和奖励存在闭式关系；把奖励写成策略相对参考模型的对数比，Bradley-Terry 偏好似然就变成对策略的二分类损失，配分函数在成对相减时自动消掉。** 因此 DPO 去掉了显式奖励模型和 RL 循环，但没有去掉隐式奖励、参考模型和 KL 约束。

文章同时拆了几个容易被转述带偏的点：

- **“DPO 不需要奖励模型”不等于“没有奖励”。** 隐式奖励 r̂θ = β log(πθ/π_ref) 仍然存在，只是和策略共享参数；DPO 是“没有单独的、显式的奖励模型”。
- **“DPO 不用 RL”不等于“目标里没有 RL”。** 它优化的仍然是 KL 约束的奖励最大化目标，只是用闭式解和分类损失替代了 RL 循环；参考模型 π_ref 仍然要在每个 batch 上前向。
- **61% 对 57% 是 GPT-4 判的胜率，不是人类胜率。** 人类研究给的是另一组数字：DPO 温度 0.25 的样本以 58% 的比例胜过 PPO 温度 0 的样本。
- **对话任务里的 PPO 对比是弱的。** 论文引用的外部 PPO-HH 模型没有跑赢基础 Pythia-2.8B，所以“对话上达到或超过 PPO”主要靠 Best of 128 代理和 TL;DR 的迁移，不是干净的头对头。
- **分布外泛化只有一个数据集。** CNN/DM 上 DPO 0.36/0.31 对 PPO 0.26/0.23，是初步证据，不是“DPO 泛化普遍更好”的强结论。
- **理论有前提。** 依赖 Bradley-Terry / Plackett-Luce、π_ref 处处为正、β > 0 和精确优化；有限数据、有限参数化下只是近似。
- **β 按任务变。** 默认 β = 0.1，TL;DR 摘要用 β = 0.5；“几乎不调参”是相对 PPO 的一整套配置而言。
- **Table 3 不是 DPO 去掉权重的消融。** 它展示的是 unlikelihood 基线的退化样本（反复生成 “when”）；论文用它说明朴素概率比目标的问题，不能当成 DPO 自身的消融结果。

## 文件说明

| 文件 | 说明 |
|---|---|
| `dpo-paper.md` | 公众号正文源稿，唯一事实来源 |
| `dpo-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（arXiv:2305.18290v3） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper_plain.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-pipeline.svg` | RLHF 两段式与 DPO 一步式 |
| `images/fig02-derivation.svg` | 从 KL 目标到分类损失的推导链 |
| `images/fig03-gradient.svg` | DPO 梯度的方向、权重与 β |
| `images/fig04-frontier.svg` | reward–KL 前沿示意图 |
| `images/fig05-benchmarks.svg` | TL;DR、OOD、人类三组数字 |
| `images/fig06-human-study.svg` | 人类与两种 GPT-4 提示的胜率 |
| `images/fig07-lineage.svg` | 从 RLHF 到 DPO 变体与工业采用 |
| `images/*.png` | 7 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 7 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、关键数字 |
| 01 | RLHF 三步的复杂度与 DPO 的问题 |
| 02 | Bradley-Terry、奖励模型损失、KL 约束的 RL 目标 |
| 03 | 闭式最优策略、反解奖励、配分函数消掉、DPO 损失 |
| 04 | 损失与梯度、动态权重、DPO 流程、隐式奖励 |
| 05 | 奖励等价类、Lemma 1/2、Theorem 1、唯一性 |
| 06 | 三个任务、模型与数据、评测与基线 |
| 07 | IMDb 情感控制与 22 次运行的 reward–KL 前沿 |
| 08 | TL;DR 摘要：61% 对 57%、温度鲁棒性、人类 58% |
| 09 | Anthropic HH 单轮对话与 Best of 128 代理 |
| 10 | CNN/DM 分布外泛化 |
| 11 | GPT-4 评审与人类研究的一致性 |
| 12 | DPO 损失代码与四个超参数 |
| 13 | 边界、常见误解与“更准确的说法” |
| 14 | Zephyr、Tulu 2、Llama 3、Qwen2 与 IPO/KTO/ORPO/SimPO |
| 15 | 三句话结论 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 61% / 57% | §6.2 | TL;DR GPT-4 胜率，DPO / PPO，均为最佳温度 0.0 |
| 58% | §6.2 | 人类评估：DPO 温度 0.25 胜过 PPO 温度 0 的比例 |
| 0.36 / 0.31 | Table 1 | CNN/DM OOD，DPO 温度 0 / 0.25 |
| 0.26 / 0.23 | Table 1 | CNN/DM OOD，PPO 温度 0 / 0.25 |
| 58 / 43 / 17 | Table 2 | 人类胜率：DPO / SFT / PPO-1 |
| 54 / 32 / 12 | Table 2 | GPT-4 简洁提示胜率：DPO / SFT / PPO-1 |
| 22 | §6.1 | 情感控制的 22 次运行 |
| 0.1 / 0.5 | 附录 B | 默认 β / TL;DR 的 β |
| 64 / 1e-6 / 150 | 附录 B | batch size / RMSprop 学习率 / warmup 步数 |
| 6B | 实验 | 最大模型规模（GPT-J） |
| 170k | §6 | Anthropic HH 对话数 |

口径提醒：

- **61% 和 58% 不是同一个比较。** 61% 是 GPT-4 对“DPO vs 参考摘要”的胜率；58% 是人类对“DPO 温度 0.25 vs PPO 温度 0”的头对头偏好。
- **TL;DR 的 61% 是相对参考摘要，不是绝对质量。** 不能和 OOD 的 0.36 直接比较，两者数据集和基线都不同。
- **OOD 只有 CNN/DM 一个方向。** 不能据此下“泛化普遍更好”的结论。
- **对话任务的 PPO 基线弱。** 论文引用的外部 PPO-HH 模型没有跑赢基础 Pythia-2.8B；Best of 128 只是代理。
- **reward–KL 前沿是示意图。** 图 4 据论文 Figure 2 重绘，曲线不按逐点数据精确复现；引用具体排序时应回到论文原图。
- **Table 3 是 unlikelihood 样本。** 不是 DPO 去掉权重的消融；论文正文用它说明朴素目标会退化。
- **“无奖励模型”是“无单独奖励模型”。** 隐式奖励 r̂θ 仍存在；参考模型仍要前向。

## 构建命令

```bash
cd paper_read/dpo-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）、`pdftotext`（仅重新提取论文时需要）。

## 发布检查

- 标题 `DPO 论文精读：语言模型本身就是奖励模型` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 14 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 7 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8800 汉字 / 14 表 / 21 代码块 / 7 图 / 30 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：7 张，宽 1500（高度 880 ～ 1240）
```

## 发布方式

1. 用浏览器打开 `dpo-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 7 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Direct Preference Optimization: Your Language Model is Secretly a Reward Model，arXiv:2305.18290v3，2024 年 7 月
- 文章：2026-12-12
