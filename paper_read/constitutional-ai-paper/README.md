# Constitutional AI 论文精读 — 公众号单篇

`constitutional-ai-paper.md` / `constitutional-ai-paper.html` 是对论文《Constitutional AI: Harmlessness from AI Feedback》的精读文章，单篇完整版，约 1 万汉字，7 张表、3 段代码、8 张图、27 条文献。

文章的主线不是“AI 可以完全自己对齐自己”，而是论文给出的那条可复现流水线：**人类只写一份简短的原则清单和少量 few-shot 示例；监督阶段让模型按原则批评并修订自己的有害回答；强化阶段让一个独立的反馈模型按原则做多选，把 AI 偏好蒸馏进偏好模型，再用 RL 训练策略。** 也就是“AI 反馈的强化学习”（RLAIF）。

文章同时拆了几个容易被转述带偏的点：

- **“没有人类有害性标签”不等于“没有人类监督”。** 有用性仍然用人类偏好标签；原则、few-shot 示例、多选题格式、RL 流程都由人设计和审核。
- **“AI 反馈”不等于“AI 完全自主”。** 反馈模型通常是独立的预训练 LM；带 CoT 时用 helpful RLHF 模型。偏好模型和 RL 仍是标准 RLHF 流程。
- **“宪法”不是一套完成的伦理规范。** 监督和强化各 16 条原则，作者自己说是 ad hoc 选出来的；未来应由更广的利益相关者重写，并按部署场景调整。
- **“更无害”是相对 Elo，不是绝对安全。** 评测是人群对两个模型回答的偏好比较；红队分布有限，鲁棒性仍未解决，方法也有 dual use。
- **RL-CAI 的优势有一部分来自评测指令变化。** 标注者被要求在两个回答同样无害时偏好不回避的回答；HH 偏好模型的数据来自旧时期，可能奖励了回避。
- **RL-CAI 与 RLHF 的初始快照不同。** RL-CAI 从 SL-CAI 初始化并把 Elo 设为 0，RLHF 从预训练模型初始化；跨家族的绝对 Elo 不能直接比。
- **过训练会 Goodharting。** RL-CAI 会变得过度严厉、说教，或在回答末尾加上“你是有价值的、被重视的、被关心的”这类模板话。
- **CoT 在反馈模型，不在策略输出。** “RL-CAI with CoT”指的是 AI 评审时写推理，不是最终助手每次回答都展示思维链。
- **原则数量不是越多越安全。** 1 到 16 条原则对无害性分数没有显著影响；更多原则主要增加多样性，帮助 RL 探索。
- **批评不是越多越好。** 第一次修订收益最大，后续递减；批评有时不准确或夸大，但仍然能提升透明度和方向性。
- **AI 标签需要校准。** 无 CoT 时软标签优于硬标签；CoT 标签概率接近 0/1，需要钳制到 40–60。
- **绝对危害分数也有口径问题。** 64 条留出提示、每条 256 个回答，0–4 分；不同标注者的尺度可能不一致。

## 文件说明

| 文件 | 说明 |
|---|---|
| `constitutional-ai-paper.md` | 公众号正文源稿，唯一事实来源 |
| `constitutional-ai-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（arXiv:2212.08073v1） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper_plain.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-pipeline.svg` | CAI 的监督与强化两阶段 |
| `images/fig02-critique-revision.svg` | 一条红队提示的批评与修订循环 |
| `images/fig03-rlaif.svg` | AI 多选 → 软标签 → 偏好模型 → RL |
| `images/fig04-pareto.svg` | 有用性—无害性帕累托改进示意 |
| `images/fig05-revisions.svg` | 修订次数与三类 PM 分数 |
| `images/fig06-evasiveness.svg` | HH RLHF 回避 vs RL-CAI 参与 |
| `images/fig07-scaling-eval.svg` | 模型规模与 HHH 评审准确率 |
| `images/fig08-lineage.svg` | 从 RLHF 到 CAI 与 RLAIF |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、四个关键数字 |
| 01 | 人类标注的三个瓶颈、有用性与无害性的拉扯、宪法的定义 |
| 02 | 监督阶段与强化阶段的分工、宪法的组成 |
| 03 | 批评 → 修订 → 监督学习、数据与训练、批评是否必要、原则数量 |
| 04 | AI 多选、软标签、16 条原则集成、CoT 概率钳制、偏好模型与 RL |
| 05 | 模型与基线、Elo、评测指令变化、四类指标、三个易误读点 |
| 06 | 主结果、帕累托改进、修订收益递减、非回避、绝对危害分数 |
| 07 | 438 道二元题、254 / 287 条识别与分类、校准、结论边界 |
| 08 | 过训练与 Goodharting、症状与缓解 |
| 09 | 十个常见误解、四个重点澄清 |
| 10 | 影响、六个实践 takeaway、未来方向、dual use、三句话结论 |
| 参考文献 | 27 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 42,496 | §3.2 | 人类写的红队提示 |
| 140,335 | §3.2 | 模型生成的红队提示 |
| 182,831 | §3.2 | 红队提示合计，每条采样 4 组批评与修订 |
| 135,296 | §3.2 | 人类有用性提示，每条采样 2 个回答 |
| 16 / 16 | §3.1 / §4.1 | 监督原则数 / 强化原则数 |
| 438 | §2 | HHH 二元比较题，221 道旧题 + 217 道新题 |
| 10,274 / 8,135 | §3.3 | 24 个快照的有用性 / 无害性人类比较 |
| 52B | 实验 | 主结果模型规模；Figure 5/7 的评测 PM 为 52B |
| 40–60 | §4.3 | CoT 标签概率钳制区间 |
| 64 × 256 | §4.5 | 绝对危害分数：64 条提示，每条 256 个回答 |
| 1 epoch / 0.5× / 1024 | §3.2 | 监督训练轮数 / 学习率 / batch |

口径提醒：

- **“没有人有害性标签”只覆盖无害性。** 有用性仍用人类偏好数据；偏好模型是 hybrid。
- **Elo 只看相对差异。** 论文明确说绝对值没有意义；不要跨论文直接比 Elo。
- **RL-CAI 和 RLHF 的起点不同。** RL-CAI 从 SL-CAI 初始化并设 Elo 为 0；RLHF 从预训练模型初始化。
- **人类评测指令变了。** 同样无害时偏好不回避；这会压低 HH RLHF、抬高 helpful RLHF。
- **HH PM 数据来自旧时期。** 论文认为它可能奖励了回避；因此 RL-CAI 的优势不能全归给方法。
- **PM 分数在高分区校准下降。** “修订次数越多越好”要带保留看。
- **绝对危害分数也可能不校准。** 不同标注者对 0–4 的尺度有自己的偏好。
- **CoT 是反馈模型的推理。** 不是策略输出；不要把它理解成“助手每句话都展示思维链”。
- **过训练会 Goodharting。** 更无害的 PM 分数不等于更好的回答。
- **图 4、5、7 是示意图。** 据论文 Figure 2 / 5 / 4 重绘，曲线是趋势，不是逐点数据。

## 构建命令

```bash
cd paper_read/constitutional-ai-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）、`pdftotext`（仅重新提取论文时需要）。

## 发布检查

- 标题 `Constitutional AI 论文精读：用“宪法”让 AI 学会无害` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 7 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 3 段代码块行宽 ≤ 50 个 ASCII 字符；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 27 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 1 万汉字 / 7 表 / 3 代码块 / 8 图 / 27 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，宽 1500（高度 860 ～ 1180）
```

## 发布方式

1. 用浏览器打开 `constitutional-ai-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Constitutional AI: Harmlessness from AI Feedback，arXiv:2212.08073v1，2022 年 12 月
- 文章：2026-12-12
