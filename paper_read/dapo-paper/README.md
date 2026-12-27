# DAPO 论文精读 — 公众号单篇

`dapo-paper.md` / `dapo-paper.html` 是对论文《DAPO: An Open-Source LLM Reinforcement Learning System at Scale》的精读文章，单篇完整版，约 9000 汉字，9 张表、8 张图、20 条文献。

文章的主线不是“DAPO 又刷了一个 SOTA”，而是论文给出的那个诊断：**naive GRPO 在 long-CoT 场景下会同时遇到四个系统性故障点——熵塌缩、零优势样本、长序列被低估、截断奖励噪声；DAPO 的四个技术分别修这四个点，并把算法、代码和数据一起开源。** 因此它更像一篇“系统论文”，而不是“新目标函数论文”。

文章同时拆了几个容易被转述带偏的点：

- **50 对 47 不是控制变量实验。** DAPO 用自己的数据（DAPO-Math-17K）、代码（verl）和训练栈；47 是 DeepSeek 报告里的 R1-Zero-Qwen-32B 数字，论文没有在自己的设置下重跑 R1-Zero。“50% 训练步数”是梯度更新步数，不是 GPU 小时。
- **50 是 AIME 2024 avg@32，不是 pass@1。** AIME 2024 只有 30 道题；论文重复评测 32 次取平均，Figure 1 还画了 pass@32 和 cons@32，三种口径不能混着比。
- **四个技术不是独立可加的。** Table 1 是渐进式消融，每行都在前一行基础上加一个技术；+8、+1 依赖加入顺序，没有独立消融、没有多 seed、没有误差棒。
- **Dynamic Sampling 不是免费的。** 它增加采样量、改变训练分布，让 batch 组成依赖当前策略；论文说它不显著拖慢墙钟时间、收敛更快，但没给采样成本的具体数字。
- **Token-level Loss 只带来 +1。** 论文明确说它的主要价值是训练稳定性和健康的长度增长，不是直接刷分；它天然偏向长序列，需要 Overlong Shaping 配合。
- **去掉 KL 是场景选择。** long-CoT 推理需要模型大幅偏离初始策略，规则奖励又提供了强约束；RLHF / 安全对齐场景仍然需要 KL 式约束，不能直接照搬。
- **规则奖励不是“没有奖励 hacking”。** 它只适用于答案可验证的任务；DAPO-Math-17K 还把答案统一改写成整数，改写由 LLM 完成，论文没有系统报告改写错误率。
- **“开源 = 容易复现”要打折扣。** 算法、代码、数据都放出来了，但仍然需要 verl 栈、32B 训练资源、正确的评测口径和论文没写全的工程细节。

## 文件说明

| 文件 | 说明 |
|---|---|
| `dapo-paper.md` | 公众号正文源稿，唯一事实来源 |
| `dapo-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（arXiv:2503.14476v2） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper_plain.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-overview.svg` | naive GRPO 的四个故障点与 DAPO 的四个技术 |
| `images/fig02-clip-higher.svg` | 对称 / 非对称裁剪与 token 概率上界 |
| `images/fig03-dynamic-sampling.svg` | 过采样、过滤、回填 batch 的循环 |
| `images/fig04-token-loss.svg` | sample-level 与 token-level 的权重差异 |
| `images/fig05-overlong.svg` | 16,384 / 20,480 的分段长度惩罚 |
| `images/fig06-main-curve.svg` | AIME 2024 训练曲线示意与 47 分参考线 |
| `images/fig07-ablation.svg` | Table 1 的渐进式消融 |
| `images/fig08-dynamics.svg` | 长度、奖励、熵、平均概率四类监控指标 |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个关键数字 |
| 01 | 复现 R1 的困境：30 对 47，熵塌缩 / 奖励噪声 / 不稳定 |
| 02 | PPO、GRPO 的公式与两个前提选择：去掉 KL、规则奖励 |
| 03 | 四个失败模式与四个技术的对应关系；DAPO 完整目标 |
| 04 | Clip-Higher：对称裁剪为什么卡住低概率探索 token |
| 05 | Dynamic Sampling：全对 / 全错组的零优势问题与过滤循环 |
| 06 | Token-level Loss：sample-level 如何稀释长回答 |
| 07 | Overlong Reward Shaping：Overlong Filtering + 软长度惩罚 |
| 08 | DAPO-Math-17K：把答案转成整数的动机与代价 |
| 09 | 训练配置、主结果与“50 对 47”的正确读法 |
| 10 | 渐进式消融：每个技术的增量与五个读表注意事项 |
| 11 | 训练动力学：长度、奖励、熵、平均概率 |
| 12 | 案例：反思 / 回溯行为如何出现，以及证据边界 |
| 13 | 规模、方法、评测边界与六个常见误读 |
| 14 | 影响与三句话结论 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 50 | 摘要 / Figure 1 | DAPO 在 AIME 2024 上的 avg@32 |
| 47 | 摘要 / Figure 1 | DeepSeek-R1-Zero-Qwen-32B 报告值 |
| 50% | 摘要 / Figure 1 | DAPO 达到 50 分所用的梯度更新步数比例 |
| 30 | Table 1 | DAPO 自己复现的 naive GRPO |
| 36 / 38 / 41 / 42 / 50 | Table 1 | 逐项加入五个改动后的 AIME24 avg@32 |
| +6 / +2 / +3 / +1 / +8 | Table 1 | 相邻两行的增量，依赖加入顺序 |
| 0.2 / 0.28 | §4.1 | ε_low / ε_high |
| 512 / 16 / 512 | §4.1 | prompt batch / 每题采样数 / mini-batch |
| 16 | §4.1 | 每个 rollout 的梯度更新次数 |
| 16,384 / 4,096 / 20,480 | §4.1、Eq. 13 | 期望最大长度 / 软惩罚缓存 / 实际最大生成长度 |
| 17K | §3.5 | DAPO-Math-17K 的 prompt 数 |
| 32 | §4.1 | AIME 评测重复次数（avg@32） |
| 1.0 / 0.7 | §4.1 | 评测 temperature / top-p |
| 1×10⁻⁶ / 20 | §4.1 | 学习率 / warmup rollout steps |

口径提醒：

- **50 与 47 不是同一套数据、代码、训练栈下的头对头。** 47 来自 DeepSeek 的技术报告；DAPO 没有复现 R1-Zero。
- **50% 是梯度更新步数，不是总算力。** 采样成本、并行效率、模型规模都会影响墙钟时间。
- **Table 1 的增量不是因果分解。** 它是固定顺序的渐进式消融；换一个加入顺序，增量分配可能不同。
- **avg@32 不是 pass@1。** 它降低评测方差，但不等于单次 greedy 准确率，也不等于 pass@32。
- **“DAPO 去掉 KL”不等于“所有 RL 都不需要 KL”。** 这是 long-CoT + 规则奖励场景下的选择。
- **“DAPO-Math-17K”不是原始数学题子集。** 答案经过 LLM 改写并整数化，任务分布已经改变。
