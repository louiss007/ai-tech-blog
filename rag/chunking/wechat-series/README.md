# RAG 分块 — 公众号连载版

本目录是《RAG Chunking 技术详解：分块方法、文档类型适配与工程实践》的公众号适配版，共三篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../RAG-Chunking技术详解.md`，约 1.65 万汉字；公众号版压缩并改写为约 8600 汉字，拆成三篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 为什么“按 512 Token 切”经常是错的：两个翻车案例、两个身份、大小块权衡、评估集 | 约 2800 字，5 表，3 图，5 文献 |
| `part2.md` / `part2.html` | 十余类分块方法：规则、结构、语义、LLM、父子块、上下文增强、树/图、选型 | 约 3000 字，6 表，3 图，8 文献 |
| `part3.md` / `part3.html` | 六类文档的具体切法：Markdown、PDF、合同、财报、代码、FAQ，附 metadata 与评估闭环 | 约 2700 字，3 表，3 图，6 文献 |
| `images/fig01–09.svg/png` | 9 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 9 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |
| `../RAG-Chunking技术详解-公众号版.md` | 单篇压缩版（可选，非连载） | 约 4400 字 |

三篇正文合计约 8600 汉字、14 张表、9 张配图、22 段代码/公式块，文献 5 / 8 / 6。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig03-rag-pipeline.png` | 第一篇 §02 分块的位置 |
| 图 2 | `images/fig01-chunk-dual-role.png` | 第一篇 §03 两个身份 |
| 图 3 | `images/fig02-chunk-tradeoff.png` | 第一篇 §04 大小块权衡 |
| 图 4 | `images/fig04-method-spectrum.png` | 第二篇 §01 方法全景 |
| 图 5 | `images/fig05-parent-child.png` | 第二篇 §06 父子块 |
| 图 6 | `images/fig06-context-enhance.png` | 第二篇 §07 上下文增强 |
| 图 7 | `images/fig07-doc-routing.png` | 第三篇 §01 文档路由 |
| 图 8 | `images/fig08-eval-loop.png` | 第三篇 §09 评估闭环 |
| 图 9 | `images/fig09-default-pipeline.png` | 第三篇 §09 默认流水线 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 建议发布顺序

1. **第一篇**：RAG 分块（一）：为什么“按 512 Token 切”经常是错的？
2. **第二篇**：RAG 分块（二）：十余类分块方法，到底怎么选？
3. **第三篇**：RAG 分块（三）：六类文档怎么切，工程上怎么落地？

封面文案可以参考：

- 第一篇：切得不对，检索再准也白搭
- 第二篇：先结构，后语义，最后模型
- 第三篇：解析修好，分块效果上一个台阶

## 系列结构

- **第一篇**：从表格、合同、FAQ 三个翻车案例讲起，说明 chunking 为什么同时决定检索和上下文；讲清小块/大块失败模式、五个变量和 golden set。
- **第二篇**：拆固定长度、递归字符、结构感知、句子/段落/命题、语义分块、LLM 分块、父子块/窗口、多向量、Contextual Retrieval、Late Chunking、RAPTOR/GraphRAG，附决策树和参数起点。
- **第三篇**：落到 Markdown、PDF、合同、财报、代码、FAQ/邮件六类文档，附 PPT/会议/书籍/病历对照表；讲 metadata、质量检查、增量更新、评估闭环和默认流水线。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下的 PNG；
5. 手机预览，确认没有横向滚动。

代码块已改为 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景。如果粘贴后背景仍然丢失，请确认复制的是浏览器渲染后的页面，而不是 Markdown 源码或 HTML 源码。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。表格和代码块可能需要手动调整样式。

## 排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2 到 5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **代码块不要用 `<pre>` / `<code>`**：微信编辑器会剥离黑色背景；构建器已改为 `<section>` + `background-color` + `<br>`。
- **标题保持单行**：不要在标题里加 `<br>`，让公众号编辑器按宽度自动换行。

配图使用本地相对路径：Markdown 中写 `images/figNN-xxx.png`；粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。

## 重新构建

修改 `partX.md` 或配图后运行：

```bash
cd wechat-series

# 1. 生成 9 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# 2. SVG → 2x PNG
python3 render_diagrams.py

# 3. Markdown → HTML
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

构建器只支持有限 Markdown：标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线。不支持嵌套列表和原始 HTML。

## 发布前检查

- 每篇 1 个一级标题，章节用 `## 01 | …` 编号；
- 表格不超过 3 列，手机 430px 宽度下无溢出；
- 代码块单行不超过 50 个 ASCII 字符；
- 标题单行，无 `<br>`；
- 每篇 3 张配图，图注在图片下方单独成段；
- 图片为 750px 画布 2x PNG，无横向文字溢出；
- 文末有“下一篇”或收束语；
- 每篇都有独立的“参考文献”小节；
- 全文无外链、无营销表述。

当前基线：

```text
part1.md: 2834 汉字 / 5 表 / 4 代码块 / 3 图 / 5 文献
part2.md: 3043 汉字 / 6 表 / 8 代码块 / 3 图 / 8 文献
part3.md: 2749 汉字 / 3 表 / 10 代码块 / 3 图 / 6 文献
合计：8626 汉字 / 14 表 / 22 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，图片 naturalWidth=1500
```
