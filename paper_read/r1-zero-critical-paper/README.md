# R1-Zero 式训练，拆开看 — 公众号单篇

`r1-zero-critical-paper.md` / `r1-zero-critical-paper.html` 是对论文《Understanding R1-Zero-Like Training: A Critical Perspective》（COLM 2025，arXiv:2503.20783）的精读文章，单篇完整版，约 8,500 汉字，9 张表、8 张图、20 条文献。

文章的主线不是“又一篇 R1-Zero 复现”，而是论文给出的那个拆解：**R1-Zero 式训练可以分成基座、模板、RL 三个变量。基座在 RL 之前已经会数学、会探索、甚至会出现 Aha moment；模板可以把答题能力引导出来，也可以先把它破坏；GRPO 的目标函数里有两个偏差项，会把回答推长，尤其是错误回答。把两项删掉得到 Dr. GRPO，训练更省 token，准确率不降。**

文章同时拆了几个容易被转述带偏的点：

- **“纯 RL 从零学会推理”不成立。** R1-Zero 的起点是 DeepSeek-V3-Base，一个 14.8T token 预训练过的强基座；论文测的 6 个基座在 RL 前都具备数学能力。
- **Qwen2.5-Math 可能是 SFT-like 基座。** 不用模板反而比 4-shot 高约 60%，论文怀疑它预训练时见过拼接问答文本；这是行为证据，不是数据审计。
- **模板不匹配会先把能力打没。** Qwen2.5-Math-7B 加 R1 模板，五个基准平均 0.0；RL 之后又拉回 40% 左右。这段“恢复”不能全算成 RL 的净增益。
- **长度增长不全是长 CoT 涌现。** GRPO 的 `1/|o_i|` 让错误回答越长惩罚越小；Dr. GRPO 去掉这一项后，错误回答明显变短，准确率不降。
- **难度偏差来自 `1/std(R)`。** 太简单或太难的题组内方差小，反而获得更大权重；GRPO 是题目级归一化，不是 batch 级。
- **Dr. GRPO 不是全新算法。** 它和 RLOO 只差 `G/(G−1)` 的缩放；贡献是诊断、无偏实现和可复现配方。
- **开源 PPO 实现普遍有长度偏差。** trl、OpenRLHF、verl、SimpleRL-Zero、OpenReasoner-Zero 的 loss 都按回答长度归一化；“算法叫 PPO”不等于“目标无偏”。
- **43.3 的口径要看清。** AIME 2024 只有 30 题、统一 3k 预算、单次评测；R1-Distill-Qwen-7B 平均分更高，但它是 SFT 蒸馏 + 8k 预算，不是同一类方法。

## 文件说明

| 文件 | 说明 |
|---|---|
| `r1-zero-critical-paper.md` | 公众号正文源稿，唯一事实来源 |
| `r1-zero-critical-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（arXiv:2503.20783v2，COLM 2025） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper_plain.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-overview.svg` | 基座、模板、RL 三个变量与极简配方 |
| `images/fig02-base-checkup.svg` | 答题率 / pass@8 / 自我反思三项体检 |
| `images/fig03-no-template.svg` | Qwen2.5-Math 四种输入方式的平均分 |
| `images/fig04-grpo-bias.svg` | 长度偏差与难度偏差 |
| `images/fig05-drgrpo.svg` | Dr. GRPO 的修改与训练动力学示意 |
| `images/fig06-template-dataset.svg` | 3 种模板 × 4 个题集的结果矩阵 |
| `images/fig07-llama-ladder.svg` | Llama-3.2-3B 的三级台阶 |
| `images/fig08-results.svg` | 7B 模型的 AIME 与平均分对比 |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、五个关键数字 |
| 01 | R1-Zero 的三层叙事与“纯 RL”前提 |
| 02 | 6 个基座的答题率、pass@8、自我反思 |
| 03 | Qwen2.5-Math 无模板最强：SFT-like 假设与 +60% |
| 04 | Aha moment 已在基座里；R1-Zero 更多但与准确率不必然相关 |
| 05 | PPO、GRPO、去掉 KL 的理由；baseline 不变性 |
| 06 | GRPO 的长度偏差与难度偏差；有效优势公式 |
| 07 | Dr. GRPO 推导、与 RLOO 的关系、实现改一行 |
| 08 | Dr. GRPO 的训练动力学、消融、三次独立运行 |
| 09 | 五个开源实现的隐形长度偏差 |
| 10 | 模板 × 题集：RL 在强化已有行为还是重建能力 |
| 11 | Llama-3.2-3B 的三级台阶：领域预训练抬高天花板 |
| 12 | 极简配方、Table 6 超参、7B/3B/1.5B 结果与口径 |
| 13 | 方法论、八个边界、六个常见误读、五个未答问题 |
| 14 | 三句话结论：RL 是放大器，不是发动机 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 43.3 | 摘要 / Table 4 | Oat-Zero-7B 的 AIME 2024 准确率 |
| 51.4 | Table 4 | 同一模型五基准平均分 |
| 27 小时 | 摘要 / 附录 G | 7B 配方在 8×A100 上的墙钟时间 |
| 38.2 | Table 1 | Qwen2.5-Math-7B 无模板的平均分 |
| 0.0 | Table 1 | Qwen2.5-Math-7B 加 R1 模板的平均分 |
| 约 60% | 摘要 / §2.2 | 无模板相对 4-shot 的平均分提升 |
| 3,000 | Table 6 | 最大回答长度 / 统一生成预算 |
| 8 | Table 6 | 每题采样回答数 |
| 1×10⁻⁶ | Table 6 | 常数学习率 |
| 0.2 | Table 6 | PPO clipping ε |
| 3.3 → 6.8 | Table 4 | Llama-3.2-3B 原始基座 RL 前后 |
| 6.0 → 14.8 | Table 4 | FineMath 继续预训练后 RL 前后 |
| 0.14 → 20.7 | Table 4 | NuminaQA 继续预训练后 RL 前后 |

口径提醒：

- **43.3 不是“所有 7B 方法里的最高分”。** 它是论文列出的 7B R1-Zero 类模型里最高；R1-Distill-Qwen-7B 平均分 54.7 更高，但那是 SFT 蒸馏 + 8k 预算。
- **AIME 2024 只有 30 题。** 单次评测方差大；论文没有给 Table 4 的误差棒。
- **基座评测是 greedy、3k 预算；RL 结果统一 3k 预算。** 训练了更长上下文的模型另有 @8k 结果，主表仍是 3k。
- **27 小时不是总算力。** 它是 7B 配方的墙钟时间；1.5B/3B 实验、消融、三次独立运行不计入。
- **Qwen2.5 的 SFT-like 结论是假设。** 论文没有做数据审计；无模板最强也可能有格式匹配等替代解释。
- **Dr. GRPO 的准确率收益不大。** 主要卖点是 token 效率；1.5B 主实验，7B 没有 GRPO 对照。

## 复现

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```
