# Self-Attention with Relative Position Representations 论文精读 — 公众号单篇

`self-attn-relative-position-paper.md` / `self-attn-relative-position-paper.html` 是对 Shaw、Uszkoreit、Vaswani 2018 年 NAACL 论文《Self-Attention with Relative Position Representations》的精读文章，单篇完整版，约 3,800 汉字。

文章的主线不是“相对位置比绝对位置好”，而是把这篇 4 页短文拆成一个范围明确的方法主张：不改 Transformer 的骨架，只把位置信息从“输入上的一次性加法”换成“每层注意力里的成对加法”；在 WMT 2014 英德上 big 模型 +1.3 BLEU、英法 +0.3 BLEU，相对位置可以替代绝对位置，叠加没有额外收益，而且英德上 Value 侧的边向量可以去掉。

文章也拆了几个容易被转述带偏的点：

- **摘要的 1.3 / 0.3 是 big 模型。** base 的增量是英德 +0.3、英法 +0.5；增益并不均匀。
- **基线是重跑的 27.9，不是原论文的 28.4。** 29.2 − 27.9 = +1.3；如果拿 29.2 减 28.4 只有 +0.8，会低估改动。
- **相对位置与绝对位置叠加没有进一步提升。** 论文明确写了没有观察到收益；“两种都加”不是更好的配方。
- **裁剪距离 k ≥ 2 就进入平台。** k=0 是 12.5，k=1 是 25.5，k=2 起在 25.8–25.9；窗口不需要大。
- **英德上去掉 a_ij^V 不掉点。** 25.8 不变；但去掉 a_ij^K 掉到 25.3，两个都去掉掉到 12.5。这是一个单任务结论。
- **base 与 big 的边表示共享方式不同。** base 是“每层每头独立”，big 是“每层独立、头间共享”；O(n²·d_a) 的省法主要对应 big。
- **base 的 FFN 是 1024，不是 2048。** 这是 tensor2tensor 的配置，跨论文比数字时要小心。
- **只在翻译上验证、单次运行、未报方差。** 0.3 这个量级要谨慎看待。

## 文件说明

| 文件 | 说明 |
|---|---|
| `self-attn-relative-position-paper.md` | 公众号正文源稿，唯一事实来源 |
| `self-attn-relative-position-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-absolute-vs-relative.svg` | 绝对位置与相对位置的概念对比 |
| `images/fig02-relation-aware-attention.svg` | a^K / a^V 分别加在 Key / Value 的哪一步 |
| `images/fig03-bleu-results.svg` | 英德、英法上绝对 vs 相对的 BLEU |
| `images/fig04-ablations.svg` | 裁剪距离 k 与边向量消融 |
| `images/*.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽出纯文本，供核对数字 |
| `source/paper_ar5iv.html` | ar5iv HTML 快照；不是发布物 |
| `source/paper_clean.txt` | 由 ar5iv 抽出的纯文本；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个关键数字、基线口径 |
| 01 | Transformer 的置换不变性；绝对位置、RNN、卷积三种处理 |
| 02 | 带标签的有向全连接图；a^V 与 a^K 的分工 |
| 03 | 式 (3) 与式 (4)；加法加在哪一步；逐层注入 |
| 04 | 相对位置裁剪到 [-k, k]；2k+1 个标签；长度不变性 |
| 05 | 式 (5) 的两项拆分；头间/跨序列共享；约 7% 减速 |
| 06 | 数据、batch、优化器；base / big 配置表 |
| 07 | Table 1；+0.3 / +0.5 / +1.3 / +0.3；叠加无增益；基线口径 |
| 08 | 裁剪距离表、边向量消融表；平台与 Value 侧可去 |
| 09 | 六条边界：只翻译、增益不均、加法形式、O(n²) 未解等 |
| 10 | 影响：T5、Transformer-XL、RoPE、ALiBi；两个常见误读 |
| 11 | 三句话结论 |
| 参考文献 | 19 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 26.5 / 26.8 | Table 1 | base 英德，绝对 / 相对 |
| 38.2 / 38.7 | Table 1 | base 英法，绝对 / 相对 |
| 27.9 / 29.2 | Table 1 | big 英德，绝对 / 相对 |
| 41.2 / 41.5 | Table 1 | big 英法，绝对 / 相对 |
| +0.3 / +0.5 | §4.2 | base 英德 / 英法增量 |
| +1.3 / +0.3 | §4.2、摘要 | big 英德 / 英法增量 |
| 12.5 | Table 2、3 | k=0 或去掉两个边向量时的 dev BLEU |
| 25.5 / 25.8 / 25.9 | Table 2 | k=1 / k=2 / k=4 的 dev BLEU |
| 25.8 / 25.3 | Table 3 | 去掉 a^V / 去掉 a^K |
| 2k+1 | §3.2 | 裁剪后的相对位置标签数 |
| 7% | §3.3 | P100 上每秒步数下降 |
| 16 / 8 | §4.1 | base / big 的裁剪距离 k |
| 4.5M / 36M | §4.1 | 英德 / 英法句对 |
| 32,768 | §4.1 | word-piece 词表 |
| 4,000 | §4.1 | warmup 步数 |

口径提醒：

- **29.2 vs 27.9 才是同一口径。** 27.9 是作者重跑的基线；原 Transformer 论文的 28.4 不能直接做分母。
- **摘要的 1.3 / 0.3 只对应 big。** base 是 +0.3 / +0.5。
- **Table 2 / Table 3 是 dev（newstest2013）。** Table 1 是 test（newstest2014），两套数字不能混比。
- **消融只跑 base。** k 和边向量的结论不能直接外推到 big 或其他任务。
- **Value 侧可去是英德结论。** 论文自己注明，是否适用于其他任务需要进一步研究。
- **单次运行、无方差。** 0.3 BLEU 量级的提升要谨慎解读。

## 构建命令

```bash
cd paper_read/self-attn-relative-position-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`playwright`（Chromium）。`build_wechat.py` 还依赖 `pygments`；`extract_paper.py` 依赖 `bs4` 和 `lxml`。

## 发布检查

- 标题单行，没有 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 5 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 代码块最长行 42 个 ASCII 字符（≤ 50）；
- 文末 `## 参考文献` 共 19 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 3,800 汉字 / 5 表 / 6 代码块 / 4 图 / 19 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `self-attn-relative-position-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Self-Attention with Relative Position Representations，Peter Shaw、Jakob Uszkoreit、Ashish Vaswani，Google Research / Google Brain；arXiv:1803.02155v2（2018-04-12 更新）；NAACL 2018。
- 文章：2026-12-10。
