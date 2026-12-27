# DeepSeekMath 论文精读 — 公众号单篇

`deepseek-math-paper.md` / `deepseek-math-paper.html` 是对论文《DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models》的精读文章，单篇完整版，约 7,900 汉字，33 张表、7 张图、36 条文献。

文章的主线不是“7B 超过了 GPT-4”，而是论文给出的组合：**用一条可复用的网页数据选择管线，把 Common Crawl 变成 120B 数学 token；再用代码基座、数学继续预训练、776K 指令微调和 GRPO，把 7B 稠密模型的 MATH Top1 推到 51.7%。GRPO 的核心不是新的策略梯度，而是用组内奖励归一化替代 PPO 的 value model。**

文章同时拆了几个容易被转述带偏的点：

- **51.7% 有三个限定：7B、不用外部工具、不投票。** 允许工具集成推理时 MATH 是 58.8%；64 次采样自洽是 60.9%。三个数字不能混着用。
- **“接近 GPT-4”只对 MATH 单项成立。** MATH 51.7 vs 52.9，差 1.2 个点；GSM8K 88.2 vs 92.0，MATH（TIR）58.8 vs 69.7，差距仍然明显。
- **表 1 的语料对照混了质量、规模和重复三个因素。** 四个语料都训练 150B token，MathPile 相当于 16.9 个 epoch，DeepSeekMath 约 1.25 个 epoch；这不是纯“质量”对照。
- **表 4 的起点是 Coder-Base-v1.5†，不是最终版。** 相对 †，MMLU +12.0、BBH +16.6、HumanEval +0.7、MBPP 0.0；相对完成学习率衰减的最终版，代码指标更低，但这个对比混入了学习率衰减因素。
- **表 5 是跨论文汇总，不是控制实验。** 部分基线是 32 候选多数投票（原表灰色数字），DeepSeekMath 行是 Top1。
- **GRPO 主实验每个探索阶段只更新一次策略。** clip 和 multi-epoch 复用基本不参与，收益更多来自组内基线和在线采样；论文没有给显存/GPU 小时的量化。
- **RL 提升 Maj@K，不提升 Pass@K。** 这是全文最重要的边界：RL 让模型更稳定地选出它本来就会做的题，而不是无中生有地创造新能力。
- **arXiv-only 数学预训练没有帮助。** 但论文只验证了 arXiv 单独训练、本文基准和 1.3B/7B 规模，不能推广成“arXiv 对所有数学能力都无用”。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-math-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-math-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 三段式：代码基座、数学继续预训练、SFT、GRPO |
| `images/fig02-data-pipeline.svg` | 120B 数学 token 的迭代挖掘管线 |
| `images/fig03-corpus-bars.svg` | 1.3B 上的语料对照（GSM8K / MATH） |
| `images/fig04-grpo.svg` | PPO 与 GRPO 的结构对比 |
| `images/fig05-rl-gains.svg` | Instruct → RL 的四个基准提升 |
| `images/fig06-unified.svg` | 数据源 × 梯度系数的统一范式 |
| `images/fig07-pass-maj.svg` | Maj@K 与 Pass@K |
| `images/*.png` | 7 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 7 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、五个关键数字、三个评测口径 |
| 01 | 开源模型的差距；DeepSeekMath 的三段式；51.7% 的三个限定 |
| 02 | 数据管线：OpenWebMath 种子、fastText、域名回填、四轮迭代、10-gram 去污染 |
| 03 | 1.3B 语料对照：Table 1、Figure 3、质量/规模/重复三个因素 |
| 04 | Base 7B：500B token 配方、Table 2/3/4、Minerva 对比、代码能力与起点 |
| 05 | SFT：776K 数据、三种格式、Table 5 Instruct、基线口径 |
| 06 | GRPO：PPO 回顾、组内归一化、OS/PS、迭代 RL、超参数、显存粗算 |
| 07 | RL 结果：CoT 与 TIR、四个基准的提升、与 GPT-4 的距离 |
| 08 | 统一范式：SFT/RFT/DPO/PPO/GRPO 的梯度系数、在线/离线、迭代 RL |
| 09 | 为什么 RL 有效：Maj@K 涨、Pass@K 不涨；激发 vs 创造；论文给的三个改进方向 |
| 10 | 预训练经验：代码有用；arXiv-only 没用；1.3B 容量限制 |
| 11 | 边界：几何、few-shot、污染、基线、RL 细节、GRPO 显存、规模 |
| 12 | 影响：GRPO → DeepSeek-R1、Qwen2.5；数据管线与统一范式 |
| 13 | 三句话结论 |
| 参考文献 | 36 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 51.7 | Table 5 | DeepSeekMath-RL 7B 的 MATH Top1；不用工具、不投票 |
| 60.9 | Abstract | 64 次采样自洽；不是 Top1 |
| 88.2 / 79.6 / 88.8 | Table 5 | RL 的 GSM8K / MGSM-zh / CMATH（CoT） |
| 58.8 | Table 5 | RL 的 MATH（TIR）；TIR 的 GSM8K 是 86.7 |
| 46.8 → 51.7 | Table 5 | Instruct → RL 的 MATH；GSM8K 82.9 → 88.2 |
| 36.2 | Table 2 | DeepSeekMath-Base 7B 的 MATH；GSM8K 64.2 |
| 120.2B / 35.5M | §2.1 / Table 1 | 语料 token 数 / 网页数；四轮迭代 |
| 776K / 144K | §3.1 / §4.2 | SFT 数据量 / RL 问题量 |
| 500B / 56% | §2.3 | Base 继续训练 token 数；数学语料占比（约 2.3 epoch） |
| 64 / 0.04 / 1e-6 | §4.2 | RL 的 G / KL 系数 / policy 学习率 |
| 1024 / 1024 | §4.2 | 最大长度 / batch size |
| 42.9 → 54.9 | Table 4 | 相对 Coder-Base-v1.5† 的 MMLU |
| 42.9 → 59.5 | Table 4 | 相对 Coder-Base-v1.5† 的 BBH |

口径提醒：

- **表 1 是 1.3B 模型、每个语料 150B token。** 小语料被重复多轮，结论是“固定训练 token 数下的综合收益”，不是纯质量。
- **表 2 的 Minerva 对比不是控制实验。** 基座、数据、评测细节不同；“7B 超过 540B”是论文在各自公开设置下的对比。
- **表 4 的起点是 Coder-Base-v1.5†。** 它是学习率衰减前的检查点；不要拿最终版 Coder 直接比较，除非说明混入了学习率衰减因素。
- **表 5 是跨论文汇总。** 部分基线是 32 候选多数投票；DeepSeekMath 行是 Top1。
- **Figure 5 是 1.3B Instruct，不是 7B。** 它比较 RFT、Online RFT、GRPO+OS、GRPO+PS；DPO 只在统一范式里出现，没有进这张图。
- **Figure 6 的起止点按图读取，是约数。** 不是论文表格里的精确值。
- **Figure 7 的曲线按图读取，是近似值。** RL 提升 Maj@K，但 Pass@K 基本不变；GSM8K 高 K 时 RL 的 Pass@K 甚至略低。
- **GRPO 的显存节省没有量化。** 文章里的 112GB 是 7B × 16 字节/参数的粗算，不是论文数字，也不是实际显存下降。

## 构建命令

```bash
cd paper_read/deepseek-math-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `DeepSeekMath 论文精读：120B 网页数学语料与 GRPO，把 7B 开源模型推到 MATH 51.7%` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 33 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 7 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 36 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,900 汉字 / 33 表 / 7 图 / 36 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：7 张，宽 1500（高度 880 ～ 1120）
```

## 发布方式

1. 用浏览器打开 `deepseek-math-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 7 张 PNG；
4. 手机预览，确认表格和 7 张图没有横向滚动。

## 版本

- 论文：DeepSeekMath: Pushing the Limits of Mathematical Reasoning in Open Language Models，DeepSeek-AI，arXiv:2402.03300v3，2024 年 4 月。
- 文章：2026-12-12。
