# Gemma 4 论文精读 — 公众号单篇

`gemma4-paper.md` / `gemma4-paper.html` 是对论文《Gemma 4 Technical Report》的精读文章，单篇完整版，约 6,700 汉字。

文章的主线不是“谷歌又发了一个开源模型”，而是“**Gemma 4 把一条产品线拆成五档，并在参数、内存、计算三件事上分别做了一笔效率账**”。最激进的赌注是 12B：它把 550M 视觉编码器和 305M 音频编码器整个拆掉，让 48×48×3 的图像 patch 和 40ms（640 维）的原始音频块直接进语言模型。另一个主线是“反向阅读”：论文只有 17 页、2 张图、12 张表，预训练 token、数据配比、thinking 的 RL 配方、MTP 加速比、量化后的精度损失全都没有；这些缺口和论文写出来的数字同样重要。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gemma4-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gemma4-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 五个尺寸、参数账与定位 |
| `images/fig02-attention.svg` | 4:1 / 5:1、p-RoPE、K=V 与 KV 共享 |
| `images/fig03-encoder-free.svg` | 12B 的 encoder-free 架构与 Algorithm 1 |
| `images/fig04-scorecard.svg` | Arena 位置与 31B 的五项成绩 |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个关键数字、五档产品线 |
| 01 | E2B/E4B/12B/26B-A4B/31B、effective/active、Table 1 参数账、PLE 内存坑、Apache 2.0 |
| 02 | 4:1 / 5:1、p-RoPE p=0.25、global 层 K=V、KV 共享 20/35 与 18/42、37.5% 的合计口径 |
| 03 | 150M/550M ViT、可变分辨率 Algorithm 1、Nmax 70–1120、W8A8 |
| 04 | 305M USM、40ms/640 维、12B 无编码器、音频 QAT 390→87MB |
| 05 | 12B 统一架构：35M matmul、48×48×3、640 维原始音频、低 token 预算的代价 |
| 06 | 数据截止 2025-01、262k 词表、TPUv4/v6e、ZeRO-3/Pathways/GSPMD |
| 07 | mobile quantization 与 Q4_0、Table 3 内存账、26B-A4B 的“总/active”两个数 |
| 08 | MTP drafter：4 层 Transformer、cluster top-k、d×262k → d×4096 |
| 09 | 后训练数据过滤、PT/IT 结束 token、thinking 开关、Table 11 格式与 `<turn|>` 不一致 |
| 10 | Arena 1451/1438/1366、Table 5 全文、E2B/E4B 的选择性对标、thinking 混杂变量 |
| 11 | Table 6/12 视觉分辨率、Table 7/8 音频、Table 9 长上下文与 MTOB 256K |
| 12 | 安全政策、训练时缓解、评测口径、没有数字的缺口 |
| 13 | 15 条没回答的问题 + 7 条内部不一致 |
| 14 | 三笔账、三个赌注、2026 年开放模型格局 |
| 参考文献 | 58 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 5 / 2.3B–31B | §1 | E2B、E4B、12B、26B-A4B、31B |
| 2.3B / 5B、4.5B / 8B | §2 | E2B/E4B 的 effective / total；PLE 不计入 effective |
| 3.8B / 26B | §2 | 26B-A4B 的 active / total |
| 4:1 / 5:1 | §2 | E2B / 其余型号的局部:全局 |
| 37.5% | §1 | p-RoPE + KV 共享 + global K=V 的合计降幅，不是 p-RoPE 单项 |
| 35M vs 550M | §2.3 | 12B 的单个 matmul 替代视觉编码器 |
| 305M / 680M | §2.2 | 音频编码器从 Gemma 3n 的 680M 降到 305M（-55%） |
| 640 | §2.3 | 40ms × 16kHz 的原始音频块维度 |
| 262k | §2.4 | 词表 |
| 1451 / 1438 / 1366 | Table 4 | 31B / 26B-A4B / Gemma 3 27B 的 Arena Elo |
| 64.0 → 19.2GB | Table 3 | 31B bf16 → Q4_0 权重（32K 文本） |
| 52.0/7.6 → 16.2/2.8GB | Table 3 | 26B-A4B 总/active 权重 |
| 390 → 87MB | §2.5 | 音频编码器 on-disk footprint（-78%） |
| 400 → 200MB | §2.5 | 150M 图像编码器 W8A8 前向内存（2×） |

八条口径提醒：

- **effective ≠ total**：E2B 是 2.3B effective / 5B total，E4B 是 4.5B / 8B；PLE 不计入 effective，但会占内存；
- **Table 3 的 bf16 只按 effective 算**：E2B 4.6GB ≈ 2.3B×2，E4B 9.0GB ≈ 4.5B×2；如果 PLE 以 bf16 常驻，E2B 还要加约 4.7GB，E4B 加约 5.6GB；
- **26B-A4B 的两个数**：52.0/7.6GB 是总/active 权重；MoE 省计算，不省全部专家的显存；
- **37.5% 是三项合计**：p-RoPE、KV 共享、global K=V 一起算；不要记到 p-RoPE 一项上；
- **“支持 256K”没有正文口径**：只在 MTOB Full book 出现 ~256K；Table 9 的主对比是 128K；
- **Gemma 3 基线是 non-thinking**：Table 5 全部 thinking、Table 9 全部 without thinking；跨表不能直接相减；
- **E2B “roughly matches 27B” 是选择性的**：MMLU Pro 60.0 vs 67.6、MMMLU 67.4 vs 70.7、Tau2 airline 31.0 vs 39.0 仍输；
- **E4B “all evals” 不成立**：InfographicVQA 70.0 vs 70.6，低 0.6；MedXpertQA 没有 Gemma 3 数字。

几处论文内部不一致：

- §3 写 IT 以 `<turn|>` 结束，Table 11 写 `<|turn>`；
- 摘要说“improved vision and audio encoders for all model sizes”，但 26B-A4B/31B 没有音频，12B 没有编码器；
- 4.5B effective 按 Table 1 加总是 4.61B；3.8B active 按 2,800M + 740M 是 3.54B；
- “E4B equaling or outperforming Gemma 3 27B on all evals”与 InfographicVQA 70.0 vs 70.6 矛盾；
- “E2B roughly matches Gemma 3 27B with 10x less parameters”是选择性的；
- 12B 是唯一用 TPUv4 的型号，芯片数还最多（12,288），论文没有解释；
- 数据截止 2025-01，发布 2026-06，知识截止比发布早约 17 个月。

## 构建命令

```bash
cd paper_read/gemma4-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Gemma 4：五档模型，三笔效率账` 在 375px 下两行、430px 下单行；未使用强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 19 张表全部无横向溢出，`badCells=0`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 58 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,700 汉字 / 19 表 / 4 图 / 58 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gemma4-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Gemma 4 Technical Report，Gemma Team, Google DeepMind，2026-06-19 定稿；arXiv:2607.02770v1，2026-07-02；v2，2026-07-24；本文以 v2 为准。
- 文章：2026-12-04。
