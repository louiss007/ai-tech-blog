# DeepSeek-R1 论文精读 — 公众号单篇

`deepseek-r1-paper.md` / `deepseek-r1-paper.html` 是对论文《DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning》的精读文章，单篇完整版，约 10,000 汉字。

文章的主线不是“RL 取代 SFT”，而是“在强基座上，用可验证奖励把长 CoT 激励出来，再用冷启动和拒绝采样把它做成可用模型，最后用蒸馏分发”。R1-Zero 负责证明第一句：不给 SFT，只给规则奖励，模型能自己长出长 CoT、反思和验证；R1 负责证明第二句：几千条冷启动数据、两段 RL、一次 80 万条的拒绝采样 SFT，能把这种能力做成可读、可用、与 o1-1217 同档的模型；蒸馏负责证明第三句：同一批 80 万条数据，能把推理能力压进 1.5B 到 70B 的稠密模型。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-r1-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-r1-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 三级火箭：R1-Zero、R1、蒸馏 |
| `images/fig02-r1zero.svg` | R1-Zero 的模板、规则奖励与 AIME 曲线 |
| `images/fig03-pipeline.svg` | R1 的四段式流水线 |
| `images/fig04-distill.svg` | 蒸馏 vs RL：32B 对照与 1.5B–70B |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三个产物、四个关键数字与口径 |
| 01 | R1-Zero / R1 / 蒸馏是三件事；R1 不是 R1-Zero 加润色 |
| 02 | V3-Base 与 GRPO：去掉 critic、组内 baseline、clip 与 KL |
| 03 | R1-Zero：极简模板、准确率 + 格式奖励、不用神经奖励 |
| 04 | R1-Zero 结果：AIME 15.6 → 71.0；数学强、代码竞赛弱 |
| 05 | 自我进化：response length 变长、反思、替代解法 |
| 06 | Aha moment：Table 3 的“等等，让我重来”；三种读法 |
| 07 | R1-Zero 的两个毛病：可读性差、语言混杂 |
| 08 | R1 四段式流水线：两次 SFT + 两次 RL；第三段重训 V3-Base |
| 09 | 冷启动：几千条长 CoT 的四种来源与可读格式 |
| 10 | 推理 RL：语言一致性奖励的取舍 |
| 11 | 拒绝采样与 SFT：600k 推理 + 200k 非推理 = 800k，2 epochs |
| 12 | 全场景 RL：helpfulness 只看 summary，harmlessness 看全程 |
| 13 | 蒸馏：六个稠密模型；1.5B 到 70B 的强项与弱项 |
| 14 | 蒸馏 vs RL：32B 上 72.6 vs 47.0；两个结论与边界 |
| 15 | 评测：Table 4 的六个模型、五组读法、口径提醒 |
| 16 | 失败的尝试：PRM 与 MCTS 为什么没走通 |
| 17 | 局限与没回答的问题；关键数字口径速查表 |
| 18 | 后视镜与结论：三级火箭、四张账 |
| 参考文献 | 50 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 15.6 → 71.0 | §2.2.4 / Figure 2 | R1-Zero AIME 2024 pass@1；Figure 2 用 16 个响应估计 |
| 86.7 | Table 2 | R1-Zero AIME cons@64；多数投票 |
| 79.8 / 97.3 | Table 4 | R1 AIME 2024 / MATH-500 pass@1，64 个响应估计 |
| 2,029 / 96.3% | Table 4 | R1 Codeforces rating / percentile |
| 71.5 / 90.8 / 49.2 | Table 4 | R1 GPQA Diamond / MMLU / SWE-bench Verified |
| 600k + 200k = 800k | §2.3.3 | R1 的 SFT 数据；V3-Base 上训练 2 epochs |
| 72.6 vs 47.0 | Table 6 | 32B 蒸馏 vs 32B 纯 RL 的 AIME 2024 |
| 1.5B 28.9 / 83.9 | Table 5 | 最小蒸馏模型的 AIME / MATH-500 |
| 32,768 / 0.6 / 0.95 / 64 | §3 | 最大生成长度 / 温度 / top-p / 每个查询采样数 |
| 50 | 本文 | 参考文献条数 |

十条口径提醒：

- 15.6 → 71.0 是 R1-Zero 的成绩，不是 R1 的最终成绩；R1 是 79.8，两者训练阶段不同；
- 79.8 / 97.3 是 64 个响应估计的 pass@1，不是单次贪心解码；部署时的单次表现可能不同；
- “与 o1-1217 同档”要加限定：数学和代码竞赛同档；GPQA、MMLU、SimpleQA、Aider 仍有差距；
- 800k = 60 万推理 + 20 万非推理；这批数据既用于 R1 的第三段 SFT，也用于六个蒸馏模型；
- 32B 蒸馏 72.6 仍然低于教师 R1 的 79.8；在代码上差距更大（57.2 vs 65.9，1,691 vs 2,029）；
- 论文说 7B“全面超过 GPT-4o”，但表 5 里 GPQA 是 49.1 对 49.9，低 0.8；其余指标领先；
- 32B/70B 在多数基准超过 o1-mini，但 Codeforces 都低于 o1-mini 的 1,820（1,691 / 1,633）；
- C-SimpleQA 63.7 低于 V3 的 68.0，是安全 RL 的拒绝行为导致的；论文说没有安全 RL 可以超过 70%；
- RL 的 GPU 小时、G、ε、β、学习率、batch、精确步数都没有给；复现只能靠配方，不能靠超参表；
- “aha moment”是一个中间 checkpoint 的例子，不是统计指标；不能代表平均行为或最终 R1。

两个容易误读的数字：

- **1.5B 的 28.9**：这是 AIME 2024，不是通用能力。1.5B 的 GPQA 33.8、LiveCodeBench 16.9、Codeforces 954，说明它主要继承了数学推理，不是“全面超过 GPT-4o”；
- **64 个响应**：pass@1 是 64 次采样的平均，不是 64 次都答对；它降低了评测方差，也让计算成本变高。

## 构建命令

```bash
cd paper_read/deepseek-r1-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `DeepSeek-R1：纯 RL 推理` 在 375px 与 430px 下均为单行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 23 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 50 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 10,000 汉字 / 23 表 / 4 图 / 50 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `deepseek-r1-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：DeepSeek-R1: Incentivizing Reasoning Capability in LLMs via Reinforcement Learning，DeepSeek-AI，2025 年 1 月，arXiv:2501.12948；本文以 arXiv 版为准。
- 文章：2026-12-03。
