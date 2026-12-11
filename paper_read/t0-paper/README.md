# T0 论文精读 — 公众号单篇

`t0-paper.md` / `t0-paper.html` 是对论文《Multitask Prompted Training Enables Zero-Shot Task Generalization》的精读文章，单篇完整版，约 9,870 汉字。

文章的主线不是“11B 打败 175B”，而是“把多任务学习从隐式改成显式，能不能独立训练出零样本任务泛化”。论文用 T5+LM 11B 基座、P3 提示池和 12 类任务，留出 NLI、指代、句子补全、词义消歧四类任务，在 11 个留出数据集和 14 个 BIG-bench 任务上评测；再用提示数量 p、数据集数量 d 两组消融，拆开“提示多样性”与“数据规模”的贡献。文章保留了论文的负结果（Winogrande、HellaSwag 两个例外）、非单调现象（Logical Deduction 随数据增加下降）、口径限制（GPT-3 单提示、T0++ 部分非零样本）和污染分析（HellaSwag 9.12%、RTE 假设 5.2%）。

## 文件说明

| 文件 | 说明 |
|---|---|
| `t0-paper.md` | 公众号正文源稿，唯一事实来源 |
| `t0-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-implicit-vs-explicit.svg` | 隐式多任务与显式多任务两条路线 |
| `images/fig02-p3-pipeline.svg` | P3 的构建流程：数据集 → 模板 → 提示样本 |
| `images/fig03-task-taxonomy.svg` | 12 类任务、4 类留出、三套模型 |
| `images/fig04-training-eval.svg` | 训练与评测流水线 |
| `images/fig05-heldout-results.svg` | T5+LM 与 T0 在 11 个留出数据集上的中位数 |
| `images/fig06-bigbench.svg` | 14 个 BIG-bench 任务上的 T0/T0+/T0++ |
| `images/fig07-prompt-ablation.svg` | 提示数量 p 消融与 RTE 鲁棒性对照 |
| `images/fig08-flan-compare.svg` | T0 与 FLAN 的路线差异 |
| `images/*.png` | 8 张 2x PNG，1500×1120 ～ 1500×1480 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper_v3.pdf` | arXiv v3 PDF，用于核对数字；不是发布物 |
| `source/paper_v3_clean.txt` | 从 PDF 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个概念、论文结构与本文对应 |
| 01 | 问题：隐式多任务 vs 显式多任务、两个研究问题 |
| 02 | P3：PromptSource、模板、2,073 个提示、12 类任务 |
| 03 | 留出什么：4 类任务、11 个数据集、T0/T0+/T0++ |
| 04 | 训练与评测：T5+LM、超参数、排序分类、中位数 + IQR |
| 05 | 主结果一：同规模 11/11、对 GPT-3 的 9/11 与两个例外 |
| 06 | 主结果二：BIG-bench 的 13/14 与非单调现象 |
| 07 | 消融一：提示数量 p，中位数与 IQR 的计数 |
| 08 | 消融二：数据集数量 d，稳定抬高中位数但不稳定降方差 |
| 09 | 提示鲁棒性：RTE 上 T0 与 GPT-3 的 10 提示对照 |
| 10 | 与 FLAN 的对话：规模、架构、HellaSwag、8B 反例 |
| 11 | 为什么有效：指令语义、格式正则化、归纳偏置、数据覆盖 |
| 12 | 局限与口径：十四件事 |
| 13 | 后视镜：T0 在指令微调史里的位置与发布物 |
| 14 | 工程清单：何时用、数据怎么配、训练怎么设、评测怎么做 |
| 15 | 关键数字与口径速查；12 条口径提醒；5 个易误读数字；三个账本 |
| 参考文献 | 60 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 42 | 作者列表 | 4 位共同一作，BigScience 协作 |
| 11B / 3B | §5 | 主模型 / 规模消融 |
| 1T + 100B | §5 | T5 预训练 C4 token + LM 适应 token |
| 12 / 62 | §3 | 任务类别 / 数据集 |
| 2,073 / 177 / 11.7 | §4 | P3 提示数 / 数据集数 / 平均提示数 |
| 36 / 24 / 8 | §4 | 贡献者 / 机构 / 国家 |
| 39 / 49 / 55 | §6.2 | T0 / T0+ / T0++ 训练数据集数 |
| 11 | §5 | 留出数据集数 |
| 14 | §6.1 | BIG-bench 评测任务数 |
| 9/11 | §6.1 | T0 追平或超过 GPT-3 的数据集数 |
| 13/14 | §6.1 | 至少一个 T0 变体超过所有基线的任务数 |
| 16× / 6× | 摘要 | 相对 175B GPT-3 / 68B BIG-bench 基线 |
| 8.03 / 5.7 / 1 | §6.2 | 主模型 / 全部原始任务 / 单提示的平均提示数 |
| 8/11, 7/11 | §6.2 | p=1→5.7 的中位数提升 / IQR 下降 |
| 9/11, 8/11 | §6.2 | p=5.7→8.03 的中位数提升 / IQR 下降 |
| 52.96 / 1.28 | §6.2 | GPT-3 在 RTE 10 提示上的中位数 / IQR |
| 33.65 → 57.93 | §7 | HellaSwag 去指令后的中位数 |
| 57.69 → 64.42 | Table 6 | WSC 上 T5+LM → T0 的中位数 |
| 78.57 / 81.23 | Table 6 | CB / RTE 上 T0 的中位数 |
| 8.9 tCO2e | 附录 B | 全部实验的估算碳排 |

十二条口径提醒：

- **9/11 不是“全面超过 GPT-3”**：两个例外是 Winogrande 和 HellaSwag；
- **13/14 不是“每个变体都赢”**：是“至少一个变体超过所有基线”；
- **T0 的 11B 是 XXL**：编码器—解码器，和 GPT-3 不同架构；
- **62 个数据集不是 62 个训练集**：T0 只训练 39 个；
- **T0++ 有非零样本单元格**：加入 SuperGLUE 后，部分评测数据集进入训练；
- **留出任务不等于预训练没见过**：污染分析显示 HellaSwag 9.12%、RTE 假设 5.2% 匹配；
- **中位数不是均值**：少数极端提示不会主导结论；
- **IQR 小不等于所有提示都好**：可能只是都差得差不多；
- **p=8.03 包含非原始任务提示**：这些提示不进评测；
- **3B 超过 11B T5+LM 不代表 3B 等于 11B T0**：后者仍明显更强；
- **BIG-bench 基线是初步的**：不是 SOTA 对比；
- **排序分类不长度归一化**：换实现方式分数会变。

五个容易误读的数字：

- **16×**：是 175B / 11B 的参数量比，不是“效果高 16 倍”；
- **9/11**：是数据集计数，不是“90% 的任务”；
- **+45.86**：StoryCloze 上 T0 相对 T5+LM 的中位数提升，不是相对 GPT-3；
- **52.96**：GPT-3 在 RTE 10 个提示上的中位数，接近随机，不是 GPT-3 的 RTE 官方分数；
- **8.9 tCO2e**：全部实验的估算，不是单次 T0 训练（单次约 0.9 tCO2e）。

## 构建命令

```bash
cd paper_read/t0-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `T0：多任务提示训练如何换来零样本泛化` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 25 张表全部无横向溢出，最宽的表为 5 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,870 汉字 / 25 表 / 8 图 / 60 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×1120 ～ 1500×1480
```

## 发布方式

1. 用浏览器打开 `t0-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：Multitask Prompted Training Enables Zero-Shot Task Generalization，Sanh、Webson、Raffel、Bach 等，BigScience / Hugging Face，ICLR 2022，arXiv:2110.08207v3（2022-03-17）；本文以 v3 为准。
- 文章：2026-12-09。
