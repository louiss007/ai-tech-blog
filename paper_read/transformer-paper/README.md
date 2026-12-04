# Transformer 论文精读 — 公众号单篇

`transformer-paper.md` / `transformer-paper.html` 是对论文《Attention Is All You Need》的精读文章，单篇完整版，约 3400 汉字。

文章按论文结构回答三个问题：Transformer 怎么搭、为什么能并行、它的代价是什么。

## 文件说明

| 文件 | 说明 |
|---|---|
| `transformer-paper.md` | 公众号正文源稿，唯一事实来源 |
| `transformer-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | RNN 的顺序瓶颈、卷积的路径问题、注意力的位置 |
| 02 | Encoder/Decoder 堆叠、子层、mask、残差 + LayerNorm |
| 03 | Q/K/V、scaled dot-product、为什么要除以 √dk |
| 04 | 多头注意力、8 个头、三种注意力用法 |
| 05 | FFN、残差、LayerNorm、共享 embedding、位置编码 |
| 06 | 复杂度、并行度、路径长度；注意力可视化 |
| 07 | 数据、8 张 P100、Adam + warmup、dropout/label smoothing |
| 08 | 28.4 / 41.8 BLEU、训练 FLOPs、BLEU vs 成本 |
| 09 | 消融、宽深、dropout、位置编码、句法分析 |
| 10 | 边界与影响：自回归推理、O(n²)、Post-LN、后续架构 |
| 11 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 28.4 / 41.8 | Table 2 | WMT 2014 英德 / 英法 BLEU |
| 26.36 | Table 2 | 此前最好的英德 ensemble |
| 3.3e18 / 2.3e19 | Table 2 | base / big 的训练 FLOPs |
| 65M / 213M | Table 3 | base / big 参数量 |
| 25.8 → 24.9 | Table 3 | 8 头 → 1 头的 dev BLEU |
| 91.3 / 92.7 | Table 4 | 句法分析 WSJ only / 半监督 F1 |

两个口径提醒：

- 论文 6.1 节正文写英法 41.0，但摘要和 Table 2 都是 41.8；正文以表格和摘要为准，并已注明这个矛盾；
- FLOPs 是论文按“训练时间 × GPU 数 × 硬件持续算力”估算的，不是实测墙钟。

## 构建命令

```bash
cd paper_read/transformer-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 7 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 16 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 3400 汉字 / 7 表 / 7 代码块 / 4 图 / 16 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `transformer-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：arXiv:1706.03762v7，2023-08-02 重排版；NeurIPS 2017
- 文章：2026-12-03
