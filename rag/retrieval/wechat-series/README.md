# RAG 检索 — 公众号连载版

本目录是《RAG 检索算法技术详解：稀疏、稠密、混合与重排的工程实践》的公众号适配版，共三篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../RAG-检索算法技术详解.md`，约 1 万汉字；公众号版压缩并改写为约 7500 汉字，拆成三篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 三个召回失败现场、检索的位置、BM25 与双塔、两种盲区、最小评估集 | 约 2600 字，6 表，3 图，5 文献 |
| `part2.md` / `part2.html` | 混合检索与 RRF、SPLADE、ColBERT、HNSW/IVF、多路召回 | 约 2400 字，9 表，3 图，8 文献 |
| `part3.md` / `part3.html` | 查询改写、HyDE、查询分解、cross-encoder/LLM 重排、评估、默认架构 | 约 2500 字，6 表，3 图，6 文献 |
| `images/fig01–09.svg/png` | 9 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 9 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

三篇正文合计约 7500 汉字、21 张表、9 张配图、30 段代码/公式块，文献 5 / 8 / 6，共 19 条。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-retrieval-pipeline.png` | 第一篇 §02 检索的位置 |
| 图 2 | `images/fig02-sparse-vs-dense.png` | 第一篇 §04 稀疏与稠密 |
| 图 3 | `images/fig03-failure-modes.png` | 第一篇 §05 两种盲区 |
| 图 4 | `images/fig04-hybrid-fusion.png` | 第二篇 §02 混合检索与 RRF |
| 图 5 | `images/fig05-late-interaction.png` | 第二篇 §04 ColBERT |
| 图 6 | `images/fig06-ann-index.png` | 第二篇 §05 ANN 索引 |
| 图 7 | `images/fig07-query-rewrite.png` | 第三篇 §02 查询改写 |
| 图 8 | `images/fig08-rerank-funnel.png` | 第三篇 §03 召回与重排 |
| 图 9 | `images/fig09-default-architecture.png` | 第三篇 §05 默认架构 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后渲染成居中小字。

## 建议发布顺序

1. **第一篇**：RAG 检索（一）：BM25 和向量检索，到底该用哪个？
2. **第二篇**：RAG 检索（二）：混合检索、学习型稀疏与多向量
3. **第三篇**：RAG 检索（三）：查询改写、重排与评估，怎么把召回做对

封面文案可以参考：

- 第一篇：证据没进来，生成再好也没用
- 第二篇：两路召回，按名次融合
- 第三篇：先定位失败层，再改模块

## 系列结构

- **第一篇**：从错误码、同义改写、多跳三个召回失败现场讲起，说明检索是生成的上限；讲 BM25 的词频饱和与长度归一化、双塔的表示瓶颈与负样本；最后给出最小评估集。
- **第二篇**：讲混合检索的分数不可比问题与 RRF、SPLADE 的倒排语义能力、ColBERT 的 late interaction、HNSW/IVF/PQ 的召回—延迟—内存三角，以及多路召回架构。
- **第三篇**：讲查询改写、多查询、HyDE、查询分解、cross-encoder 与 LLM 重排、证据级 Recall 评估、默认架构和工程陷阱。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下的 PNG；
5. 手机预览，确认没有横向滚动。

代码块使用 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景。如果粘贴后背景仍然丢失，请确认复制的是浏览器渲染后的页面，而不是 Markdown 源码或 HTML 源码。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。表格和代码块可能需要手动调整样式。

## 排版约束

- 表格最多 3 列；
- 代码行宽 ≤ 50 个 ASCII 字符；
- 段落 2–5 行；
- 图片单独一行，下一行空行，再写图注；
- 图注是纯斜体段落；
- 参考文献标题必须恰好是 `## 参考文献`；
- 不要加外链、原始 HTML、嵌套列表或脚注。

## 常用命令

```bash
cd rag/retrieval/wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 9 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 当前基线

```text
part1.md: 348 行 / 2614 汉字 / 6 表 / 9 代码块 / 3 图 / 5 文献
part2.md: 369 行 / 2376 汉字 / 9 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 360 行 / 2507 汉字 / 6 表 / 11 代码块 / 3 图 / 6 文献
合计：7497 汉字 / 21 表 / 30 代码块 / 9 图 / 19 文献

长文：1426 行 / 10014 汉字 / 34 表 / 43 代码块 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```
