# 数据受限的 Scaling Law 论文精读 — 公众号单篇

`data-constrained-paper.md` / `data-constrained-paper.html` 是对论文《Scaling Data-Constrained Language Models》的精读文章，单篇完整版，约 9,300 汉字。

文章的主线不是“重复数据免费”，而是把“重复”和“超额参数”都折成有效量：重复数据的有效量是 `D' = U_D + U_D·R_D*·(1 − e^(−R_D/R_D*))`，超额参数用对称形式。论文在 400+ 次训练、182 个拟合样本上得到 `R_D* ≈ 15.4`、`R_N* ≈ 5.3`。因为参数比重复数据贬值更快，数据受限时的最优前沿会偏向 epoch 一侧；但模型仍然要变大，只是没有 Chinchilla 要求的那么快。

文章同时拆了几个容易被转述带偏的点：4 epoch 的“几乎无损”是 8.7B / 44B 唯一 token 对 178B 的 +0.5%，不是精确相等；16 epoch 是半衰期，不是硬上限；数据受限最优（146M / 59 epoch）仍然远大于单 epoch 最优（约 7M）；“2 倍有效 token”只针对自然语言任务、50% 代码混合；过滤建议依赖数据干净程度。

## 文件说明

| 文件 | 说明 |
|---|---|
| `data-constrained-paper.md` | 公众号正文源稿，唯一事实来源 |
| `data-constrained-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-data-wall.svg` | 数据墙与三条应对路径 |
| `images/fig02-experiments.svg` | 三种实验协议：固定数据、固定算力、参数化拟合 |
| `images/fig03-effective-data.svg` | 有效数据曲线；4 / 16 / 40 epoch 的贬值 |
| `images/fig04-allocation.svg` | 9.3e21 FLOPs 的两种分配；Galactica 案例 |
| `images/fig05-return.svg` | 回报曲线与 4 / 16 / 40 / 44 epoch 的位置 |
| `images/fig06-downstream.svg` | 2.8B / 4.2B / 8.7B 的下游平均分随 epoch 变化 |
| `images/fig07-code.svg` | 代码混合比例与下游平均分 |
| `images/fig08-filtering.svg` | C4 / OSCAR 的过滤策略对比 |
| `images/fig09-decision.svg` | 数据受限时的决策顺序 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.txt` | 由 Zotero PDF 转出的纯文本，用于核对数字；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | 数据墙：530B 需 11T token / 30TB；巴斯克语等 1 亿 token 量级 |
| 02 | 五个口径：U_D、R_D、U_N、R_N、D'；留出损失而非训练损失 |
| 03 | 三种协议：100M/400M/1.5B；3 个 FLOPs × 8 个数据预算；182 个拟合样本 |
| 04 | 在 C4 上重拟合 Chinchilla：1.87 + 521/N^0.353 + 1488/D^0.353 |
| 05 | 核心公式：等比数列、指数近似、两个半衰期、4/16/40/100 epoch 的 D'/D |
| 06 | 分配：100M 固定数据的等损失线；146M/59 epoch；6.34B/242B vs 8.67B/178B |
| 07 | 回报：4 epoch +0.5%；R_D*=15.4；40 epoch 基本无价值；44+ 失败 |
| 08 | 下游：19 任务 / 114 分；4 epoch 内不显著，44 epoch 明显下降 |
| 09 | 代码增广：0–90% 十个比例；50% 以内不掉点；约 2 倍有效 token |
| 10 | 过滤：困惑度、去重、ROOTS；C4 vs OSCAR；干净数据别乱滤 |
| 11 | 边界：作者承认的五条 + 五条补充；七个误读；数字对账 |
| 12 | 论文之后：Llama 2/3、合成数据、数据配比、数据墙的移动 |
| 13 | 工程清单：12 条 + 决策流程图 |
| 14 | 三句话结论 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 400+ / 10M–8.7B / 1500 epoch / 900B token | Abstract、§1 | 总训练 run、参数范围、最大 epoch、最大 token |
| 100M / 400M / 1.5B | §5 | 固定唯一数据预算；分别 93 / 34 / 37 个模型 |
| 3 × 8 | §6 | 3 个 FLOPs 预算，每个 8 个数据预算 |
| 182 | §3.1、Appendix A | 参数拟合样本；7M–9B，1–500 epoch |
| 4 epoch / +0.5% | §6 | 8.7B，44B 唯一 token vs 178B 唯一 token |
| R_D* = 15.387756 | Appendix A | 数据半衰期；约 15 次重复 / 16 epoch |
| R_N* = 5.309743 | Appendix A | 参数半衰期；比数据贬值更快 |
| δ ≈ 6×10^-2（数据）/ 0.19（参数） | Appendix A | 每次重复保留约 94% / 81% |
| 40 epoch | Figure 1 | 论文标注“repeating is worthless” |
| 44 epoch | §6 | 部分模型损失中途上升，公式低估失败模型 |
| 8.67B / 178B / 2.376 | Figure 1 右 | Chinchilla 前沿，7.1 epoch |
| 6.34B / 242B / 2.359 | Figure 1 右 | 数据受限前沿，9.7 epoch；参数少 27% |
| 120B / 450B / 4.25 | Appendix G | Galactica 实际配置，106B 唯一 token |
| 40B / 1.35T / 12.75 | Appendix G | 数据受限公式的反事实估计 |
| 1.87 + 521/N^0.353 + 1488/D^0.353 | Appendix B | C4 参数化拟合；预测 70.0B / 1.37T |
| 50% / 2× | §7 | Python 混合上限；自然语言任务的有效 token 倍率 |
| 19 / 114 / 5 | Appendix K | 19 个任务，0–5 shot 共 114 分，多数 5 个种子 |
| 约 3M GPU 小时 | Appendix S | LUMI，AMD MI250X，最多 2200 节点 |

十二条口径提醒：

- **4 epoch 是总 epoch 数**：对应重复次数 R_D = 3；论文的 R_D 从 0 开始。
- **16 epoch 是半衰期**：R_D* = 15.4，约 15 次重复；不是“过了 16 就突然失效”。
- **+0.5% 是具体配置**：8.7B、44B 唯一 token（4 epoch）vs 178B（1 epoch）；不是所有模型都恰好 0.5%。
- **4 epoch 内“可忽略”**：损失差接近噪声，下游差异不显著；不是数学上的完全相等。
- **数据受限最优不是“小模型”**：100M token 的单 epoch 最优约 7M，数据受限最优约 146M / 59 epoch；相对 Chinchilla 前沿才更小。
- **公式只在 C4 上拟合**：GPT-2 tokenizer、7M–9B、1–500 epoch；Galactica 的 40B/1.35T 是方向性反事实。
- **不建模“变差”**：公式假设超额参数/epoch 只平台；双下降和 44 epoch 失败被从拟合中剔除。
- **2 倍有效 token 有边界**：自然语言任务、C4 + Python、最多 50%；代码任务本身未评测。
- **过滤建议依赖数据**：C4 上去重变差；OSCAR 上困惑度过滤和去重有效；去重可能减少记忆，但本文未评测。
- **400+ 是总 run 数**：参数拟合只用 182 个样本；两个数字不要混用。
- **U_N 的口径**：公式 `U_N = 0.051·U_D`；正文对 100M token 写“约 7M”，两者量级一致，具体以论文表述为准。
- **算力最优 ≠ 部署最优**：小模型推理便宜，但多 epoch 训练更贵；推理成本没有进入目标函数。

## 构建命令

```bash
cd paper_read/data-constrained-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `数据受限的 Scaling Law 精读：当 token 不够时，重复训练值不值` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 17 张表全部 ≤ 4 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 25 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,300 汉字 / 17 表 / 9 图 / 25 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1140 ～ 1500×1280
```

## 发布方式

1. 用浏览器打开 `data-constrained-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Scaling Data-Constrained Language Models，Muennighoff、Rush、Barak、Le Scao、Piktus、Tazi、Pyysalo、Wolf、Raffel，arXiv:2305.16264v3（2023-06-15）；本文以 Zotero 中的 PDF 转文本为准。
- 文章：2026-12-04。
