# Llama 3 论文精读 — 公众号单篇

`llama3-paper.md` / `llama3-paper.html` 是对论文《The Llama 3 Herd of Models》的精读文章，单篇完整版，约 7200 汉字。

文章按论文结构回答四个问题：Llama 3 的 15.6T token 数据和 405B 规模是怎么定的、后训练的 SFT + 拒绝采样 + DPO 六轮飞轮怎么转、安全与多模态实验做到什么程度、405B 离 GPT-4 还有多远。

## 文件说明

| 文件 | 说明 |
|---|---|
| `llama3-paper.md` | 公众号正文源稿，唯一事实来源 |
| `llama3-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型家族、三句话结论 |
| 01 | 数据、规模、管理复杂度三个杠杆；8B/70B/405B 规格 |
| 02 | 15.6T token、六级清洗、50/25/17/8 配比、退火数据 |
| 03 | 稠密 Transformer、GQA、128K 词表、两阶段 scaling law |
| 04 | 16K H100、4D 并行、MFU、466 次中断与可靠性 |
| 05 | 8K→128K 三段式：初始预训练、长上下文、退火 |
| 06 | 奖励模型、SFT、拒绝采样、DPO 六轮迭代 |
| 07 | 代码、多语言、数学、长上下文、工具、事实性、可操控性 |
| 08 | 基座、后训练、考试、人类评估、多语言/长上下文/工具、污染 |
| 09 | 预训练记忆、安全微调、Llama Guard 3、网络与 CBRN、红队 |
| 10 | 16 卡流水线并行、FP8 量化与吞吐 |
| 11 | 组合式视觉：ViT-H/14、图像/视频 adapter、评测 |
| 12 | 组合式语音：Conformer、34 种语言、ASR/AST/TTS |
| 13 | 六条局限、开放策略、相关工作、三条结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 15.6T | §1、§3.4 | 405B 预训练 token 总量 |
| 1.8T | §1 | Llama 2 预训练 token |
| 3.8×10^25 | §1 | 405B 训练算力 FLOPs，约 50× Llama 2 最大模型 |
| 405B / 126 层 / 16,384 维 | Table 3 | 405B 的稠密参数与结构 |
| 50 / 25 / 17 / 8 | §3.1.2 | 通用知识 / 数学推理 / 代码 / 多语言配比 |
| α=0.53, A=0.29 | §3.2.1 | N*(C)=A·C^α 的拟合结果；最优约 402B |
| 43% / 41% / 38% | Table 4 | 三组并行配置的 BF16 MFU |
| 466 / 419 / 78% | §3.3.4 | 54 天内中断 / 意外中断 / 硬件占比 |
| 87.3 / 96.8 / 89.0 / 73.8 | Table 2 | 405B 的 MMLU / GSM8K / HumanEval / MATH |
| 91.6 / 83.2 | Table 2 / 20 | 405B 的 MGSM / Multilingual MMLU |
| 51.6% / 34.3% | Figure 16 | 405B 对 GPT-4o 的代码执行胜率 / 负率 |
| 22.9% / 64.2% | Figure 16 | 405B 对 GPT-4o 的文件上传胜率 / 负率 |
| 1.13% / 3.91% | Table 24 | 405B 的英语 50-gram / All 1000-gram 记忆率 |
| -65% / +102% | Table 25 | Llama Guard 3 平均违规率变化 / 英语误拒率变化 |
| 99.9% / 0.4% | Table 28 | Prompt Guard 分布内越狱 TPR / FPR |
| 60.8 / 30.3 | Table 30 | 视频 PerceptionTest / NEXT-QA |
| 4.9 / 4.4 | Table 31 | 8B / 70B 的 MLS 英语 WER |

九个口径提醒：

- 论文描述的是 Llama 3.1；2024 年 4 月的 Llama 3 8B/70B 还不支持多语言、128K 上下文和工具调用；
- 15.6T 是预训练总量，包含长上下文约 800B token 和退火 40M token，不是“初始阶段单独 15.6T”；
- 数据只公布类别配比，没有来源级配比，不能据此完整复现；
- 跨论文的 benchmark 数字来自不同评测框架，不是受控实验；405B 没有类别平均分；
- “与 GPT-4 可比”是方向性结论；MATH、GPQA、多语言、文件上传仍有明显差距；
- 人类评估约 7,000 个 prompt、4 种语言、10/30/60 难度分层；受语气、啰嗦度和评分者主观性影响；
- 安全基准是 Meta 内部构造，外部不可复现；Llama Guard 降违规的同时会提高误拒率；
- 视觉、视频、语音实验的模型尚未发布；语音生成使用自研 TTS，不是端到端可复现；
- 405B BF16 推理需要 16 卡、两台机器；FP8 也要多卡，吞吐收益依赖具体配置。

两个容易误读的数字：405B 的 MMLU 87.3 是后训练模型、0-shot CoT 口径；基座 405B 的 MMLU 是 85.2，两者不要混用。Llama Guard 3 的“平均违规率 -65%”是全量 Guard 在多语言基准上的平均，不等于每个语言、每个危害类别都降 65%。

## 构建命令

```bash
cd paper_read/llama3-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 21 张表全部 ≤ 3 列，`tableWidth = wrapperWidth`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 48 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7200 汉字 / 21 表 / 4 图 / 48 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `llama3-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：The Llama 3 Herd of Models，Llama Team, AI @ Meta，2024 年 7 月 23 日，arXiv:2407.21783
- 文章：2026-12-03
