# FLAN 论文精读 — 公众号单篇

`flan-paper.md` / `flan-paper.html` 是对论文《Finetuned Language Models Are Zero-Shot Learners》的精读文章，单篇完整版，约 9,500 汉字。

文章的主线不是“137B 打败 175B”，而是“把任务写成指令，能不能变成可迁移的能力”。论文用 62 个数据集、12 个任务簇、最多 10 个模板做指令微调，再按任务簇留出评测；主结果里，零样本 FLAN 在 25 个可对比数据集中的 20 个上超过零样本 GPT-3 175B。文章同时拆开了三个前提：模型要够大、任务要够多样、评测要按任务簇留出；也保留了论文的负结果、数据污染分析和模板口径。

## 文件说明

| 文件 | 说明 |
|---|---|
| `flan-paper.md` | 公众号正文源稿，唯一事实来源 |
| `flan-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-paradigms.svg` | 三种范式：pretrain–finetune、prompting、instruction tuning |
| `images/fig02-pipeline.svg` | 指令微调流水线：62 数据集 → 12 簇 → 10 模板 → 混合 → 训练 |
| `images/fig03-holdout.svg` | 任务簇留出协议与“每簇一个 checkpoint” |
| `images/fig04-main-results.svg` | 三个任务大类的零样本对比（NLI / 阅读理解 / 闭卷问答） |
| `images/fig05-ablations.svg` | 三个消融：任务簇数量、指令作用、规模趋势 |
| `images/fig01-paradigms.png` 等 5 张 | 2x PNG，1500×1120 / 1040 / 1180 / 980 / 1400 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、五个概念、论文结构与本文对应 |
| 01 | 背景：GPT-3 的零样本短板、rank classification 与 OPTIONS |
| 02 | 方法：62 个数据集、12 个簇、10 个模板、训练配方 |
| 03 | 评测：任务簇留出、每簇一个 checkpoint、25 个可对比数据集 |
| 04 | 主结果：NLI、阅读理解、闭卷问答、翻译、情感/释义/结构化转文本、负结果 |
| 05 | 消融一：任务簇 1→7，49.9→63.5 |
| 06 | 消融二：≤8B 指令微调反而变差，68B/137B 才受益 |
| 07 | 消融三：去掉指令 55.2→37.3，数据集名 46.6/47.0 |
| 08 | 数据配方：数据集数量比模板数量重要 |
| 09 | Few-shot FLAN：互补而非替代；与 Figure 1 的口径差异 |
| 10 | 指令微调让 prompt tuning 更好：32 条样本 63.8→79.1 |
| 11 | 数据污染：n-gram、clean subset、DROP/SQuADv2/ANLI/ReCoRD/PIQA |
| 12 | 定性能力与失败案例：跨语言、时态、被动、造词、第二个词 |
| 13 | 为什么有效：元技能、任务多样性、格式对齐、容量余量 |
| 14 | 局限：簇的主观性、单句指令、单一基座、每簇一个 checkpoint |
| 15 | 后视镜：T0、InstructGPT、FLAN-T5/Flan-PaLM、今天的 SFT |
| 16 | 工程清单：适用场景、数据配方、样本格式、评测与部署 |
| 17 | 关键数字与口径速查；十条口径提醒；四个易误读数字 |
| 18 | 结论：能力账、泛化账、评测账 |
| 参考文献 | 70 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 137B / 2.49T / 32k | §2.4 | LaMDA-PT 参数量 / 预训练 token / 词表 |
| 62 / 12 / 10 | §2.1 | 数据集 / 任务簇 / 每数据集模板 |
| 30k / 8,192 / 3e-5 | §2.4 | 训练步数 / batch token / 学习率 |
| 60 小时 / TPUv3-128 | §2.4 | 指令微调计算量；额外步数 < 预训练 2% |
| 20 / 25 | §1、§3 | 零样本 FLAN 超过零样本 GPT-3 的数据集数（best-dev 模板） |
| 10 | §3 | 零样本 FLAN 超过 few-shot GPT-3 的数据集数 |
| 13 / 19、11 / 19 | §3 | 超过零样本 / one-shot GLaM 的数据集数 |
| 42.9 / 53.2 / 56.2 | Figure 1 | NLI：GPT-3 zero / GPT-3 few / FLAN zero |
| 63.7 / 72.6 / 77.4 | Figure 1 | 阅读理解：同上 |
| 49.8 / 55.7 / 56.6 | Figure 1 | 闭卷问答：同上 |
| 49.9 → 63.5 | Figure 6 | 1→7 个指令微调簇，三个留出簇平均分 |
| 55.2 vs 37.3 | Figure 8 | 有指令 vs 无指令，四簇平均 |
| 46.6 / 47.0 | Figure 8 | 只用数据集名的两种评测方式 |
| 63.8 → 79.1 | Figure 10 | 32 条样本的 prompt tuning，LaMDA-PT → FLAN |
| 78.1 → 87.4 | Figure 10 | 全量样本的 prompt tuning，LaMDA-PT → FLAN |

十条口径提醒：

- 20/25 用的是 best-dev 模板；平均模板通常更低；
- 137B vs 175B 不是受控参数对比；干净的对比是 FLAN vs LaMDA-PT；
- 主结果的 FLAN 是一组 checkpoint，每个留出簇一个，不是一个模型；
- “zero-shot”指没见过该任务簇，不是“没见过的任何任务”；
- 25 个数据集只是有 GPT-3 结果的那部分，不是 62 个；
- 62 个数据集里，摘要簇没有评测，因为 1024 token 放不下；
- 额外训练步数不到预训练的 2%，但 137B 的推理成本是另一笔账；
- ≤8B 指令微调变差是这套设置下的观察，不是普适定律；
- 负结果要一起看：HellaSwag、Winogrande、WSC273 没有提升；
- 模板间标准差可以很大（CB ±14.7、WNLI ±10.6），单点数字别当稳定估计。

四个容易误读的数字：

- **NQ 的 18.6**：FLAN 零样本低于 few-shot GPT-3 的 29.9，这是闭卷问答的真实短板；
- **CB 的 64.1 vs 83.9**：平均模板和 best-dev 模板差 19.8 个点，说明该数据集对措辞极敏感；
- **SQuADv1 的 79.5**：GPT-3 的 22.7 是另一套 prompt 下的零样本结果，不能直接说“强 57 个点”；
- **Figure 1 的 56.2**：这是 FLAN 在五个 NLI 数据集上的平均；72.6 是 GPT-3 few-shot 在阅读理解上的平均，别对错行。

## 构建命令

```bash
cd paper_read/flan-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `FLAN：指令微调如何让 137B 在零样本上赢过 175B` 在 430px 与 375px 下均为 2 行，自动换行，无强制 `<br>`；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 27 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 70 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,500 汉字 / 27 表 / 5 图 / 70 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×1120 / 1040 / 1180 / 980 / 1400
```

## 发布方式

1. 用浏览器打开 `flan-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和 5 张图没有横向滚动。

## 版本

- 论文：Finetuned Language Models Are Zero-Shot Learners，Wei 等，ICLR 2022，arXiv:2109.01652v5（2022-02-08）；本文以 v5 为准。
- 文章：2026-12-04。
