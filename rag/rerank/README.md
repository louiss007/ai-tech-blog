# RAG 重排工程实践

本目录是《RAG 重排工程实践：从 cross-encoder 到 LLM 排序的选型、训练与评估》的单篇深度文章，不是三篇连载。

它扩展自 `../retrieval/RAG-检索算法技术详解.md` 的第九章「重排」，把原来约 120 行的章节级内容展开为一篇可独立发布的工程长文。

## 文件说明

| 文件 | 内容 | 规模 |
| --- | --- | --- |
| `RAG-重排工程实践.md` | 技术长文，唯一正文源稿 | 8412 汉字 / 22 表 / 16 代码块 / 24 文献 |
| `wechat/article.md` | 公众号单篇版正文 | 3964 汉字 / 14 表 / 6 代码块 / 5 图 / 17 文献 |
| `wechat/article.html` | 公众号内联样式 HTML（生成物） | 430px 无溢出 |
| `wechat/build_wechat.py` | Markdown → HTML | — |
| `wechat/make_diagrams.py` | 生成 5 张 SVG 配图 | — |
| `wechat/render_diagrams.py` | SVG → 1500px 2x PNG | — |
| `wechat/images/fig01–05.svg/png` | 5 张配图的矢量源与 2x PNG | — |

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-rerank-position.png` | §01 重排在流水线中的位置 |
| 图 2 | `images/fig02-model-spectrum.png` | §02 三类重排器的取舍 |
| 图 3 | `images/fig03-cascade.png` | §04 级联重排漏斗 |
| 图 4 | `images/fig04-score-calibration.png` | §05 分数校准 |
| 图 5 | `images/fig05-default-architecture.png` | §06 默认重排架构 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文图注使用纯斜体段落，构建后渲染成居中小字。

## 公众号发布

标题建议：

```text
RAG 重排：从 cross-encoder 到 LLM 排序的工程实践
```

封面文案建议：

```text
召回决定证据进不进来，重排决定证据排在第几
```

发布前注意：

- 用 `wechat/article.html` 在真实公众号编辑器做一次粘贴测试；
- 确认代码块黑底、表格宽度、图片、图注和参考文献样式；
- 图片可能需要手动上传 `wechat/images/` 下的 PNG；
- 封面图尚未制作，建议 2.35:1，沿用蓝、橙、紫、红四色体系。

## 构建

```bash
cd wechat

# Markdown → HTML
python3 build_wechat.py

# 生成 5 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 与检索系列的关系

- 检索系列的第九章仍保留，作为「重排」的章节级入口；
- 本文是同一主题的独立深挖版，增加了训练、选型、级联、校准和评估；
- 两篇内容同源但独立维护；修改本文不会自动同步到检索系列，反之亦然。
