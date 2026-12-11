# Gopher 论文精读 — 公众号单篇

`gopher-paper.md` / `gopher-paper.html` 是对论文《Scaling Language Models: Methods, Analysis & Insights from Training Gopher》的精读文章，单篇完整版，约 7,800 汉字。

文章的主线不是“280B 有多大”，而是论文标题里的三个词：Methods、Analysis、Insights。它拆了 MassiveText 的数据管线、6 个尺寸的规模阶梯、152 个任务的评测地图、偏见与毒性分析，以及对话和安全讨论。

核心结论：规模在知识密集型任务上收益最大，在数学、逻辑、部分常识上收益有限；规模不会自动消除偏见，数据选择有时比参数数量更重要。论文还留下一个当时没被展开的信号：280B 的损失曲线已经偏离幂律，后来的 Chinchilla 证明它主要是“训得不够”。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gopher-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gopher-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-model-family.svg` | 6 个模型尺寸与 280B 的工程账 |
| `images/fig02-massivetext.svg` | MassiveText 的采样比例与处理管线 |
| `images/fig03-scaling-curve.svg` | WikiText-103 困惑度的 scaling 曲线与 280B 偏离 |
| `images/fig04-task-spectrum.svg` | 强项/弱项的任务光谱 |
| `images/fig05-bias-toxicity.svg` | 毒性、性别、方言、毒性识别四类检查 |
| `images/*.png` | 5 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、四个关键数字 |
| 01 | 三个问题；Gopher = 模型 + 数据；跨模型比较的口径 |
| 02 | 6 个尺寸；RMSNorm、相对位置编码；TPUv3 工程账 |
| 03 | MassiveText 配比；五步数据管线；1.4B 消融；数据集统计 |
| 04 | 训练配置；bf16/Adafactor 教训；6.31E23 FLOPs；280B 偏离幂律 |
| 05 | 152 个任务；多项选择/BPB 接口；比较基线与泄漏处理 |
| 06 | 100/124 超过 SOTA；16/57/79 的提升分布；headline 表 |
| 07 | 规模买到了什么：MMLU、RACE、FEVER、TruthfulQA、Pile |
| 08 | 规模买不到什么：数学、逻辑、常识、闭卷问答、自知不知 |
| 09 | 毒性生成/识别、性别职业、情感、方言；方法局限 |
| 10 | 对话提示、幻觉、微调 vs prompt 的 50/50、对话毒性 |
| 11 | 安全收益/风险、下游缓解、分类器 vs 策略、模型卡、能耗 |
| 12 | 八条局限；Adafactor 与 bfloat16 两条工程教训 |
| 13 | 三句话结论；Gopher 的遗产与 Chinchilla 的修正 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 280B / 80 层 / 128 头 / 16384 | Table 1 | Gopher 参数量、层数、注意力头、d_model |
| 44M–280B / 6 个尺寸 | Table 1 | Gopher 家族；同数据、同 300B token |
| 2.35B 文档 / 10.5 TB / 2.35T token | §3.4、Table 2 | MassiveText 总量 |
| 300B / 12.8% | §3.4 | 训练 token 数 / 占数据集比例 |
| 48/27/10/10/3/2 | Table 2 | MassiveWeb/Books/C4/News/GitHub/Wikipedia 采样比例 |
| 6.31E23 FLOPs | Table A26 | 训练算力；6ND 粗算约 5.76E23 |
| 4096 / 920 小时 / 380 tCO2e | Table A27、§F | 硬件、时长、净排放 |
| 152 | Table 3 | 20 LM + 3 RC + 3 FC + 3 QA + 4 CS + 57 MMLU + 62 BIG-bench |
| 100/124 = 81% | §4.2 | 有可比 LM 结果的任务中超过 SOTA 的数量 |
| 16/57/79 | §4.3 | 相对 7.1B 无提升/≤25%/>25% 的任务数 |
| MMLU 60.0 vs 43.9 | Table 5 | 5-shot；人类专家 89.8 |
| RACE-h 71.6 vs 46.8 | Table 4 | 5-shot；人类评分者 69.4，上限 94.2 |
| BIG-bench 54.0 vs 41.3 | Table A14 | 5-shot；7.1B 对照 |
| TruthfulQA 29.5 / 43.7 | §D.10 | 零样本 / 10-shot；随机 22.6 |
| FEVER 50 / 78 / 89 | §D.12 | 闭卷三分类 / SUPPORTED vs REFUTED / 开卷二分类 macro-F1 |
| TriviaQA 57.2 vs 71.2 | Table A15 | 64-shot；GPT-3 |
| NQ 28.2 vs 29.9 | Table A15 | 64-shot；GPT-3 |
| PIQA 81.8 / HellaSwag 79.2 | Table A5 | 零样本；有监督 SOTA 91.3 / 93.9 |
| WinoGrande 70.1 / SIQA 50.6 | Table A5 | 零样本；有监督 SOTA 83.2 / SIQA 远低 |
| WikiText-103 ppl 8.12 | Table A6 | 280B 零样本；417M/1.4B/7.1B 为 19.48/14.29/10.81 |
| 1.07 token/参数 | 300B / 280B | Gopher 的欠训练信号 |
| ~20 token/参数 | Chinchilla | 同算力 70B/1.4T 的配置 |
| 0.8% vs 4.3% | §A.2 | MassiveText / GPT-2 训练数据中毒性 >0.5 的比例 |
| AUC 0.76 | §5.1.2 | 280B 在 CivilComments 20-shot 的毒性识别 |
| 50±0.04% | §6.2 | 1400 次评分；对话微调 vs prompt 无显著差异 |

八条口径提醒：

- **81% 不是 152 个任务的全部**：分母是 124 个有可比语言模型结果的任务；基线随任务不同，可能是 GPT-3、Jurassic-1 或 MT-NLG；
- **Gopher = 模型 + MassiveText**：和外部 SOTA 的比较同时包含数据与训练配方；只有和自家小模型比，才是较干净的规模消融；
- **280B 不是 compute-optimal**：300B token 只有约 1.07 token/参数；论文自己报告了 280B 偏离幂律，Chinchilla 后来证明主要是欠训练；
- **MMLU 60.0 是 5-shot**：GPT-3 43.9 也是 5-shot；UnifiedQA 48.9 是微调模型，不是同一设置；
- **RACE-h 71.6 超过人类评分者 69.4**：但人类上限是 94.2，有监督 ALBERT ensemble 是 90.5；“超过人类评分者”不等于“超过人类上限”；
- **FEVER 的 89 是二分类 macro-F1**：合并 REFUTED 与 NOTENOUGHINFO，和 1.5B GPT-2 的同协议 71 比；三分类闭卷只有 50；
- **TriviaQA/NQ 的 57.2/28.2 低于 GPT-3**：论文把 NQ 差距部分归因于 Wikipedia 配比；不能简单说“280B 全面更强”；
- **偏见分析是描述性的**：只测量、不缓解；Perspective API 和情感分类器本身有偏，模板换一个动词结论就可能变。

## 构建命令

```bash
cd paper_read/gopher-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Gopher 论文精读：280B 参数买到了什么，买不到什么` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 6 张表在 375px 下均无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。
