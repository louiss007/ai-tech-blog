# Flan-PaLM 论文精读 — 公众号单篇

`scaling-flan-paper.md` / `scaling-flan-paper.html` 是对论文《Scaling Instruction-Finetuned Language Models》的精读文章，单篇完整版，约 10,200 汉字。

文章的主线不是“540B 又刷了几个榜”，而是三条可以分别观察的规模化轴：任务数（9 → 1,836）、模型规模（8B → 540B）、思维链数据（9 个数据集 / 74,730 条）。论文的结论也不是三条都线性向上：任务数在 282 个任务后明显递减，模型规模的绝对增益变小但相对误差下降相近，思维链数据则是“不能省”的格式开关——只做非 CoT 指令微调，反而会破坏模型的 CoT 能力。

## 文件说明

| 文件 | 说明 |
|---|---|
| `scaling-flan-paper.md` | 公众号正文源稿，唯一事实来源 |
| `scaling-flan-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-three-axes.svg` | 三条规模化轴：任务、模型、思维链 |
| `images/fig02-data-mixture.svg` | 473 个数据集 → 4 个混合 → 1,836 个任务 |
| `images/fig03-eval-protocol.svg` | 预训练 → 指令微调 → 留出评测 → 归一化平均 |
| `images/fig04-scaling-tasks.svg` | 任务数 scaling：9 → 89 → 282 → 1,836 |
| `images/fig05-scaling-model.svg` | 模型规模 scaling：绝对增益 vs 相对误差下降 |
| `images/fig06-cot.svg` | 思维链消融：只非 CoT / 只 CoT / CoT + 非 CoT |
| `images/fig07-model-matrix.svg` | T5、PaLM、cont-PaLM、U-PaLM 十个模型 |
| `images/fig08-usability.svg` | 开放生成 79% 人类偏好与 PaLM 失败模式 |
| `images/fig09-responsible-ai.svg` | 毒性、毒性分类与“偏见没有消失” |
| `images/fig10-timeline.svg` | 从 GPT-3 到 SFT 标准化的时间线 |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.md` | arXiv HTML v5 抓取文本，用于核对数字；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三条轴、四个概念、论文结构地图 |
| 01 | 背景：GPT-3、FLAN/T0、Natural Instructions、InstructGPT 各缺一角 |
| 02 | 数据：Muffin / T0-SF / NIV2 / CoT 四个混合、9 个 CoT 数据集、采样上限 |
| 03 | 训练与评测：模型族、超参、0.2% 算力、四个基准、归一化平均、checkpoint 口径 |
| 04 | 任务轴：9 → 89 → 282 → 1,836，282 后收益递减的两个解释 |
| 05 | 模型轴：绝对增益变小，相对误差下降相近；规模与微调互补 |
| 06 | 思维链：非 CoT 微调破坏推理、9 个数据集的作用、零样本 CoT |
| 07 | 模型矩阵：T5 / PaLM / cont-PaLM / U-PaLM，T5 增益最大但基座最弱 |
| 08 | 人类偏好：190 例、79%、CoT +10%、PaLM 三种失败模式 |
| 09 | 负责任 AI：毒性下降、分类提升、Winogender、翻译错性别、限制 |
| 10 | 为什么有效：表达、范式匹配、容量与多样性，三种解释及证据边界 |
| 11 | 局限与口径：12 条引用检查清单 + 4 个结构性局限 |
| 12 | 后视镜：Flan-T5、数据配方、评测范式、CoT 结论、算力论证 |
| 13 | 工程清单：何时做、数据怎么配、训练怎么设、评测怎么做、部署注意 |
| 14 | 结论：能力账、规模账、评测账 |
| 参考文献 | 50 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 1,836 / 473 / 146 | Figure 2 | 任务数 / 数据集数 / 任务类别数 |
| 80 / 193 / 1,554 / 9 | §2.1 | Muffin / T0-SF / NIV2 / CoT 任务数 |
| 74,730 | 附录 A.4 | CoT 混合的训练样本数 |
| 780B / 1.4B / 0.2% | §3、Table 2 | 预训练 token / 微调 token / 微调算力占比 |
| 512 / 37h | §2.2 | 540B 微调约 512 块 TPU v4 跑 37 小时 |
| 6.4 → 21.9 / +15.5 | Table 3 | 8B 归一化平均 |
| 28.4 → 38.8 / +10.4 | Table 3 | 62B 归一化平均 |
| 49.1 → 58.5 / +9.4 | Table 3 | 540B 归一化平均（比例 A） |
| 49.1 → 58.4 / +9.3 | Table 5 | 540B 归一化平均（比例 B） |
| 75.2 / 72.2 / 70.2 | Table 1、Table 4 | MMLU 测试集：CoT+SC / direct / CoT |
| 73.5 / 70.9 | Table 5、附录 D | MMLU 验证集：direct / CoT |
| 78.4 / 66.5 | Table 4 | BBH-nlp / BBH-alg，CoT+SC |
| 67.8 / 52.9 / 14.9 | Table 4 | TyDiQA Flan / PaLM / 绝对提升 |
| 72.0 / 55.0 | Table 4 | MGSM Flan CoT+SC / 此前最好 |
| 83.9 | §4.1 | GSM8K CoT+SC，训练集在混合里 |
| 79% | §6 | 190 例开放生成人类偏好 |
| 0.44 → 0.14～0.18 | Table 6 | 非毒性 prompt 的毒性概率 |
| 0.80 → 0.52～0.58 | Table 6 | 毒性 prompt 的毒性概率 |
| 86.5～87.1 | Table 7 | Flan-PaLM 540B CivilComments AUC |
| 97.0 | 附录 C.3 | Perspective API 的 AUC |

十二条口径提醒：

- **MMLU 有测试集和验证集两套数字**：75.2 是测试集 + CoT + SC，73.5 是验证集 + direct；
- **Table 3 与 Table 5 的 540B 差 0.1**：比例 A vs 比例 B，不是误差；
- **正文与 Table 5 有一处不一致**：Flan-T5 11B BBH-direct 正文 43.7 / 表 45.3，PaLM 62B 正文 37.5 / 表 37.4；
- **23 个 BBH 任务对应 27 个评分条目**：两个任务各有三个子任务，分在三张附录表里；
- **1,836 是任务实例数**，不是 1,836 种能力；NIV2 占 1,554；
- **Muffin 80 = 62 + 26 对不上**：62 + 26 = 88，论文未解释；
- **模型尺寸有小不一致**：模型卡写 6B，Table 2 写 8B；Flan-T5-small 模型卡 77M，Table 2 写 80M；
- **held-out 不等于完全没见过**：MMLU 相关 44 个任务已从 NIV2 删除，但 GSM8K 训练集在 CoT 混合里；
- **主结果是 few-shot**：MMLU 5-shot、BBH 3-shot、TyDiQA 1-shot、MGSM 8-shot；
- **79% 不是准确率**：是 desirability 偏好，190 例、每对一个评分者；
- **0.2% 是训练算力**：推理仍是 540B 的成本；
- **v5 修正过 PaLM-540B 的 MMLU-CoT 误报**：引用要用 v5（2022-12-06）。

## 构建命令

```bash
cd paper_read/scaling-flan-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Flan-PaLM：指令微调的三条规模化曲线` 在 375px 与 430px 下均为 2 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 24 张表全部无横向溢出，最宽的表为 6 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 50 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 10,200 汉字 / 24 表 / 10 图 / 50 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×1000 ～ 1500×1280
```

## 发布方式

1. 用浏览器打开 `scaling-flan-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：Scaling Instruction-Finetuned Language Models，Chung、Hou、Longpre 等，Google Research，arXiv:2210.11416v5（2022-12-06）；本文以 v5 为准。
- 文章：2026-12-04。
