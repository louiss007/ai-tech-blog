# GLaM 论文精读 — 公众号单篇

`glam-paper.md` / `glam-paper.html` 是对论文《GLaM: Efficient Scaling of Language Models with Mixture-of-Experts》的精读文章，单篇完整版，约 6,000 汉字。

文章的主线不是“1.2T 有多大”，而是“三本账怎么分开算”：**总参数、每 token 激活参数、训练与推理成本**。前半程拆架构：decoder-only、64 层、每隔一层把 FFN 换成 64 专家 top-2 MoE，1.2T 总参数 / 96.6B 激活；2D 分片把专家权重 `[E, M, H]` 沿 `E` 和 `H` 切，激活 `[B, S, M]` 沿 `B` 和 `M` 切，同一专家下标跨层放在同一组设备。后半程拆数据、评测、缩放和能效：1.6T token 语料池、质量分类器、143B 过滤网页；29 个任务（8 NLG + 21 NLU）的 zero/one/few-shot 平均分；600B token 训练 456 MWh、280B token 追平 GPT-3 213 MWh；推理 350 → 180 GFLOPs/token。

文章也拆了几个容易被转述带偏的点：

- **1.2T 是总参数，不是每 token 计算。** 每 token 只激活 96.6B（约 8%），但显存和通信仍按 1.2T 走。
- **“约 7 倍于 GPT-3”是总参数口径。** 1.2T / 175B ≈ 6.9；激活参数 96.6B 只有 GPT-3 的 55%。
- **“三分之一能耗”是训练账。** 按 600B token 计是 456 / 1,287 MWh；按 280B token 追平 GPT-3 计是 213 MWh，约 1/6。
- **1.6T 是语料池，不是实际训练量。** 主实验曲线到 631B token，能耗账按 600B token 计。
- **64B/64E 的 64B 是稠密底座大小。** 总参数是 1.2T；8B/64E 也有 143B 总参数、9.8B 激活。
- **每隔一层才用 MoE。** 64 层里 32 个 MoE 层，每层 64 专家，共 2,048 个专家。
- **top-2 不是“算 2 个专家”这么简单。** 每个 token 在 32 个 MoE 层各选 2 个，共经过 64 个专家 FFN。
- **O(E²) 是组合数，不是计算量。** 64 专家时约 4,000 种路由组合，不是说每个 token 要算 4,000 个专家。
- **29 个任务是 GPT-3 评测集的子集。** 去掉了 7 个合成任务和 6 个翻译任务；报的是任务平均分，不是每个都赢。
- **GLaM 在知识型任务上优势最大。** TriviaQA、NQs、DROP、SQuADv2、BoolQ、WSC 领先；LAMBADA、HellaSwag、CoQA 等不一定。
- **TriviaQA 只用 1 个示例。** 75.8（dev）/ 75.0（test），比之前微调 SOTA 高 8.6%，比 GPT-3 64-shot 高 5.3%。
- **FLOPs/token 不是延迟。** MoE 推理还有 AllToAll 通信；1.2T 参数要常驻，低流量下服务成本更高。
- **评测集有 n-gram 污染。** StoryCloze、QuAC、ReCoRD、DROP 的重叠很高，论文说和之前工作大致相当。
- **能耗是模型估算。** PUE 1.11、326W/TPU-v4、0.088 tCO2e/MWh；不含推理、硬件制造和数据中心建设。
- **模型未公开，数据不可复现。** 论文没有公开 checkpoint；1.6T 语料和质量分类器都在 Google 内部。
- **WinoGender 的“差距归零”只在一个基准上。** 共现分析仍显示联想偏见，毒性分析也显示低毒 prompt 仍可能生成有毒续写。

## 文件说明

| 文件 | 说明 |
|---|---|
| `glam-paper.md` | 公众号正文源稿，唯一事实来源 |
| `glam-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-dense-vs-sparse.svg` | 稠密模型与稀疏 MoE 的容量/计算账 |
| `images/fig02-architecture.svg` | decoder 堆叠、MoE 层内部与 top-2 |
| `images/fig03-model-family.svg` | 模型家族：总参数 vs 激活参数 |
| `images/fig04-data-mixture.svg` | 六个数据源与 7T → 143B → 1.6T 管线 |
| `images/fig05-benchmarks.svg` | 29 任务平均分与胜负任务 |
| `images/fig06-scaling.svg` | 同算力 MoE vs 稠密、专家数 1→256 |
| `images/fig07-efficiency.svg` | 训练能耗、推理 FLOPs 与 CO2 |
| `images/fig08-lineage.svg` | Shazeer 2017 → GShard → Switch → GLaM → 后续 |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2112.06905 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | 稠密模型的成本墙；四本账；MoE 谱系 |
| 02 | 64 层 decoder；每隔一层 MoE；top-2；O(E²)；GLU + GELU；2D 分片 |
| 03 | 1.6T 语料池；质量分类器；143B 过滤网页；混合权重；训练配方与稳定性 |
| 04 | 29 任务协议；总账与 NLG/NLU 拆分；逐任务胜负；TriviaQA；WinoGender；毒性；污染；29 项全表 |
| 05 | 同算力缩放；专家数 1→256；数据效率；600B/280B 两笔能耗；推理 FLOPs |
| 06 | 12 条边界：总参数、能耗口径、语料池、FLOPs、评测、污染、复现、语言、top-2、可解释性、偏见、审计 |
| 07 | 从 Shazeer 2017 到 DeepSeekMoE 的谱系；GLaM 的位置 |
| 08 | 三句话结论 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 1.2T / 96.6B | Table 1 / Table 4 | 最大模型总参数 / 每 token 激活参数 |
| 64 / 2 / 32 | §4 / Table 4 | 每层专家数 / top-2 / MoE 层数 |
| 1.6T | §3 | 语料池大小 |
| 600B / 631B | §6.4 / Figure 4 | 能耗账的训练 token 数 / 学习曲线横轴上限 |
| 350 / 180 GFLOPs | Table 1 | GPT-3 / GLaM 推理 FLOPs per token |
| 1,287 / 456 MWh | Table 1 | GPT-3 / GLaM 训练能耗（600B token） |
| 213 MWh | §6.4 | GLaM 280B token 追平 GPT-3 的训练能耗 |
| 1,024 / 574h | §6.4 | TPU-v4 数量 / 280B token 墙钟 |
| 62.7 / 65.5 / 68.1 | Table 1 | GLaM zero / one / few-shot 平均分 |
| 56.9 / 61.6 / 65.2 | Table 1 | GPT-3 zero / one / few-shot 平均分 |
| 75.8 / 75.0 | Table 5 | TriviaQA one-shot dev / test |
| 71.7 / 64.2 | §7.2 | WinoGender GLaM / GPT-3 |
| 0.01 | §5.2 | MoE 辅助损失系数 |
| 256K / 1M | §5.2 | SentencePiece 词表 / 每 batch 最多 token |
| 7T → 143B | §6.2 | 原始网页 → 过滤网页 |
| 18.7 / 40.2 / 552 t | §6.4 / §F | 280B / 600B / GPT-3 的净 CO2e |

口径提醒：

- 1.2T 是总参数，96.6B 是每 token 激活；显存、通信、服务成本仍按 1.2T；
- 1/3 能耗是 600B token 训练账；1/6 是 280B token 追平 GPT-3 的账；都不含推理；
- 1.6T 是语料池；主实验曲线到 631B token，能耗按 600B token；
- 29 个任务是子集，平均分不是每个任务；
- FLOPs/token 不是端到端延迟；
- 64B/64E 的 64B 是稠密底座，不是总参数；
- 评测集存在 n-gram 重叠；StoryCloze、QuAC、ReCoRD、DROP 尤其高；
- 能耗是论文模型估算，不是第三方审计；
- 论文没有公开 checkpoint，数据和训练细节不可复现。

## 构建命令

```bash
cd paper_read/glam-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 8 张图 `naturalWidth=1500`；
- 12 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50（当前最大 38）；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,000 汉字 / 12 表 / 3 代码块 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，宽 1500
fig01 1500×1080；fig02 1500×1280；fig03 1500×1160；fig04 1500×1120
fig05 1500×1120；fig06 1500×1120；fig07 1500×1120；fig08 1500×1120
```

## 发布方式

1. 用浏览器打开 `glam-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：GLaM: Efficient Scaling of Language Models with Mixture-of-Experts，arXiv:2112.06905，ICML 2022
- 文章：2026-12-13
