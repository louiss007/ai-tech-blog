# RAG 文档解析 — 公众号连载版

本目录是《RAG 文档解析技术详解：方法、工具与文档类型实战》的公众号适配版，共三篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../RAG-文档解析技术详解.md`，约 1.35 万汉字；公众号版压缩改写为约 7300 汉字，拆成三篇。

设计目标是手机阅读：

- 表格统一 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式；
- 代码块使用 `<section>` + `background-color`，避免微信剥离黑底。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 四个翻车场景、六类信号、三种输入、阅读顺序、表格公式、六类方法 | 2600 字，7 表，10 代码块，3 图，6 文献 |
| `part2.md` / `part2.html` | 五种输出形状、一站式工具、底层库、专项工具、许可证、商业 API、选型 | 2100 字，9 表，15 代码块，3 图，7 文献 |
| `part3.md` / `part3.html` | 九类文档的具体解析、输出 schema、页级路由、质量门禁、评估、安全 | 2640 字，3 表，22 代码块，3 图，8 文献 |
| `images/fig01–09.svg/png` | 9 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 9 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

三篇合计约 7340 汉字、19 张表、47 段代码/公式块、9 张配图，文献 6 / 7 / 8。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-parsing-pipeline.png` | 第一篇 §01 RAG 流水线 |
| 图 2 | `images/fig02-three-inputs.png` | 第一篇 §03 三种输入 |
| 图 3 | `images/fig03-reading-order.png` | 第一篇 §04 阅读顺序 |
| 图 4 | `images/fig04-output-shapes.png` | 第二篇开篇 五种输出 |
| 图 5 | `images/fig05-tool-map.png` | 第二篇 §04 工具分层 |
| 图 6 | `images/fig06-selection-tree.png` | 第二篇 §07 选型决策树 |
| 图 7 | `images/fig07-doc-routing.png` | 第三篇开篇 九类文档 |
| 图 8 | `images/fig08-schema-chunk.png` | 第三篇 §10 输出 Schema |
| 图 9 | `images/fig09-quality-loop.png` | 第三篇 §12 质量闭环 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 建议发布顺序

1. **第一篇**：RAG 文档解析（一）：解析错了，后面全错
2. **第二篇**：RAG 文档解析（二）：工具这么多，到底怎么选？
3. **第三篇**：RAG 文档解析（三）：九类文档怎么解析，工程上怎么落地？

封面文案可以参考：

- 第一篇：解析错了，后面全错
- 第二篇：先定输出形状，再选工具
- 第三篇：九类文档，九种坑

## 系列结构

- **第一篇**：从扫描件、双栏论文、参数表、页眉页脚四个翻车场景讲起，说明解析为什么是 RAG 的质量上限；讲清六类信号、三种输入、五级难度、阅读顺序、表格公式和六类解析方法。
- **第二篇**：同一张表在 PyMuPDF、pdfplumber、Camelot、Docling、VLM 下的五种输出；对比 Docling、MinerU、Unstructured、marker、MarkItDown、PyMuPDF、pdfplumber、Camelot、PaddleOCR、GROBID、Nougat 等工具；讲许可证、版本和选型。
- **第三篇**：单栏 PDF、双栏论文、扫描发票、表格密集文档、合同、DOCX/PPT、网页、截图、公式九类文档的输入输出示例；讲统一 schema、分块衔接、页级路由、质量门禁、评估和安全。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下对应的 PNG；
5. 手机预览，确认没有横向滚动。

代码块已改为 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景。

如果粘贴后背景仍然丢失，请确认复制的是浏览器渲染后的页面，而不是 Markdown 源码或 HTML 源码。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。表格和代码块可能需要手动调整样式。

## 排版约束

- **表格最多 3 列**：构建器对 4 列以上会等分，手机上会挤。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2 到 5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**只用于“下一篇”和“系列完”，构建器会渲染成居中小字。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **代码块不要用 `<pre>` / `<code>`**：微信会剥离背景；构建器已改用 `<section>`。
- **标题保持单行**：不要在标题里加 `<br>`。
- **图内最小字号 11px**：画布固定 750px 宽，PNG 是 2x；手机上可点开看细节。
- **图片单独一行**，下一行空行，再写纯斜体图注。

## 重新构建

```bash
cd rag/parsing/wechat-series

# 1. 生成 9 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# 2. SVG → 2x PNG
python3 render_diagrams.py

# 3. Markdown → HTML
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

注意：`make_diagrams.py` 会重新生成全部 9 张 SVG；如果手改了某张 SVG，先备份，或只运行 `render_diagrams.py`。

## 发布前检查

- 每篇 1 个一级标题，章节用 `## 01 | …` 编号；
- 每篇 3 张图，`naturalWidth=1500`，无缺图；
- 表格不超过 3 列，430px 宽度下无溢出；
- 代码块单行不超过 50 个 ASCII 字符；
- 标题单行，无 `<br>`；
- HTML 中 `links = 0`、`classes = 0`、`pre = 0`、`code = 0`；
- 深色代码块数量与 Markdown 代码块数量一致；
- 图注在图片下方单独成段，使用纯斜体。

当前 430px 检查基线：

```text
part1: images=3, tableOverflow=0, bodyScroll=430, h1=1,
       darkBlocks=10, links=0, classes=0, pre=0, code=0
part2: images=3, tableOverflow=0, bodyScroll=430, h1=1,
       darkBlocks=15, links=0, classes=0, pre=0, code=0
part3: images=3, tableOverflow=0, bodyScroll=430, h1=1,
       darkBlocks=22, links=0, classes=0, pre=0, code=0
```
