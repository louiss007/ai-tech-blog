# Chinchilla 论文精读 — 公众号单篇

`chinchilla-paper.md` / `chinchilla-paper.html` 是对论文《Training Compute-Optimal Large Language Models》的精读文章，单篇完整版，约 8,900 汉字。

文章的主线不是“70B 打败 280B”这个结果，而是结果背后的配比修正：在固定训练算力下，模型参数 N 和训练 token D 应该大致等比例增长。论文用 400 多个模型、三种独立方法（训练曲线包络、IsoFLOP 剖面、参数化损失拟合）得到 a≈b≈0.5；10 倍算力约各配 3.16 倍，而不是 Kaplan 2020 的 5.4 倍模型、1.9 倍数据。

文章同时拆了几个容易被转述带偏的点：20 token/参数是 Approach 1 表格 20–22 的取整值，不是定律；Chinchilla 不是干净消融，AdamW、tokenizer、数据配比也变了；算力最优不等于部署最优；Kaplan 的 0.73/0.27 主要受固定 cosine 调度和小模型范围影响。

## 文件说明

| 文件 | 说明 |
|---|---|
| `chinchilla-paper.md` | 公众号正文源稿，唯一事实来源 |
| `chinchilla-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-model-vs-tokens.svg` | 现有大模型的参数/token 分布；Chinchilla 在 20× 线上 |
| `images/fig02-three-approaches.svg` | 三种拟合方法的示意与 Table 2 结果 |
| `images/fig03-isoflop-valley.svg` | IsoFLOP 山谷；按 Table A3 谷底校准 |
| `images/fig04-frontiers.svg` | Kaplan 与 Chinchilla 的 N_opt/D_opt 前沿对比 |
| `images/fig05-allocation.svg` | 10 倍算力的两种分配 |
| `images/fig06-schedule-trap.svg` | 固定 130B cosine 如何高估少数据模型的损失 |
| `images/fig07-data-mixture.svg` | MassiveText 子集比例与 1.4T 下的 epoch |
| `images/fig08-results.svg` | Chinchilla vs Gopher 的七项 headline 指标 |
| `images/fig09-ratios-timeline.svg` | 从 1 到 20，再到数百/上千 token/参数 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.html` | ar5iv 抓取的论文 HTML，用于核对数字；不是发布物 |
| `source/paper.txt` | 由 HTML 转出的纯文本，便于检索；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | 300B token 的平台期；C≈6ND；175B 的算力账 |
| 02 | 五个口径：C、N、D、L、最优；6ND 误差；E=1.69 |
| 03 | 方法一：固定 N 扫时长；4 个 cosine、1500 个 FLOP 点、a=b=0.50 |
| 04 | 方法二：IsoFLOP；9 个预算、抛物线谷底、a=0.49/b=0.51 |
| 05 | 方法三：L=E+A/N^α+B/D^β；α=0.34、β=0.28；a=0.46/b=0.54 |
| 06 | 三条路汇合；Table 3；10 倍算力；20–22 token/参数；Gopher 1/17 |
| 07 | 为什么和 Kaplan 不同：cosine 调度陷阱、模型范围、10^21 判决实验 |
| 08 | Chinchilla 配置；AdamW、tokenizer、bf16/fp32、数据配比与 epoch；70B 选择 |
| 09 | MMLU、BIG-bench、Pile、RACE、常识、TruthfulQA、NQ/TriviaQA、偏差/毒性 |
| 10 | 五条边界；推理成本公式；数据墙；六个常见误读；数字对账 |
| 11 | 论文之后：Llama 2/3 的过度训练；inference-optimal；多 epoch |
| 12 | 十一条工程清单 |
| 13 | 三句话结论 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 400+ / 70M–16B / 5B–500B | Abstract | 模型数、参数范围、token 范围 |
| 5.76×10^23 FLOPs | §4、Table 3 | Gopher 与 Chinchilla 的共同预算 |
| 70B / 1.4T | Table 1 | Chinchilla；约 20 token/参数 |
| 280B / 300B | Table 1 | Gopher；约 1.07 token/参数 |
| a=0.50，b=0.50 | Table 2，Approach 1 | 区间 0.488–0.502 / 0.501–0.512 |
| a=0.49，b=0.51 | Table 2，Approach 2 | 区间 0.462–0.534 / 0.483–0.529 |
| a=0.46，b=0.54 | Table 2，Approach 3 | 区间 0.454–0.455 / 0.542–0.543 |
| a=0.73，b=0.27 | Kaplan 2020 | 对照 |
| 10 倍 → 3.16 倍 | 10^0.5 | N 和 D 各乘 3.16 |
| 20–22 token/参数 | Table 3 | Approach 1 在 400M–10T 的比值 |
| α=0.34，β=0.28 | Eq. (10) | 参数化拟合指数 |
| E=1.69，A=406.4，B=410.7 | Eq. (10) | 不可约项与系数 |
| MMLU 67.6 vs 60.0 | Table 6 | 5-shot；摘要写 67.5 |
| BIG-bench 65.1 vs 54.4 | §4.2.4 | 62 项平均 |
| Wikitext103 7.16 vs 7.75 | §4.2.1 | 困惑度 |
| LAMBADA 77.4 vs 74.5 | Table 7 | 0-shot 准确率 |
| RACE-m 86.8 vs 75.1 | Table 7 | few-shot；RACE-h 82.3 vs 71.6 |
| 51/57、2/57、4/57 | §4.2.2 | MMLU 更好/持平/更差 |
| 4 项 >90% | §4.2.2 | gov、international_law、sociology、foreign_policy |
| Gopher 1/17 | Table 3 | 280B 自身尺寸所需算力 vs 实际训练算力 |
| 1T ≈221× Gopher | Table 3 | 1.27×10^26 / 5.76×10^23 |
| 1.24 / 3.40 epoch | Table A1 | MassiveWeb / Wikipedia |
| 94.15% token 重合 | §4.1 | 与 Gopher tokenizer 的重合率 |

十二条口径提醒：

- **6ND 是近似**：与详细 FLOPs 差约 1%–10%；Gopher 分析用 5.76×10^23，附录 F 的详细算法给 6.3×10^23，6ND 粗算 5.04×10^23；
- **N 含 embedding**：Chinchilla 的参数与 FLOPs 都含 embedding；Kaplan 的 N 不含，跨论文比较要先对齐；
- **D 是 token 数**：32k SentencePiece、无 NFKC；换 tokenizer，绝对 token 数不可直接比；
- **20 是取整值**：Approach 1 表格是 20–22；Approach 3 在同样预算下更偏小模型、更多数据；
- **Approach 3 的 40B**：是 Gopher 预算下的外推；Approach 1/2 约 63–67B；论文选 70B 是取上界；
- **a+b=1**：幂律 + C=6ND 的自洽条件；不是额外假设；
- **E=1.69 不是语言熵**：它是拟合的不可约项，依赖 tokenizer 与数据；与 Kaplan 的 1.7 数值接近但含义不同；
- **MMLU 67.5 vs 67.6**：摘要与表 6 差 0.1 个百分点；本文用表 6；
- **正文与表 3 有几处不一致**：175B 算力 4.41e24 vs 3.85e24；175B token 4.2T vs 3.7T；280B token 6.8T vs 5.9T；1T 相对 Gopher “>250×” vs 221×；NQ Gopher 5-shot 21% vs 24.5%；
- **Chinchilla 不是干净消融**：AdamW、tokenizer、数据配比、优化器精度也变了；配比是主因，不是唯一变量；
- **算力最优 ≠ 部署最优**：推理成本约为 2N/token；服务 token 越多，最优模型越偏小；
- **数据制度有边界**：scaling 分析都 <1 epoch；Chinchilla 本身在 MassiveWeb/Wikipedia 超过 1 epoch；多 epoch 留着未来工作。

## 构建命令

```bash
cd paper_read/chinchilla-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Chinchilla 论文精读：同样的算力，70B 打赢 280B` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 13 张表全部 ≤ 4 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 25 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,900 汉字 / 13 表 / 9 图 / 25 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1120 ～ 1500×1240
```

## 发布方式

1. 用浏览器打开 `chinchilla-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Training Compute-Optimal Large Language Models，Hoffmann、Borgeaud、Mensch、Sifre 等，arXiv:2203.15556（2022-03-29）；本文以 ar5iv 转换文本为准。
- 文章：2026-12-04。
