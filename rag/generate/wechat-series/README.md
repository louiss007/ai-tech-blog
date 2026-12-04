# RAG 生成 — 公众号连载版

本目录是《RAG 生成与评估技术详解：上下文组装、引用校验、忠实度与幻觉控制》的公众号适配版，共三篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../RAG-生成与评估技术详解.md`，约 8300 汉字；公众号版压缩并改写为约 7400 汉字，拆成三篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 三个“检索对了但答错”的现场、上下文组装五步、lost in the middle、组装模板 | 约 2500 字，4 表，3 图，5 文献 |
| `part2.md` / `part2.html` | 引用粒度、引用校验三层、忠实度与正确性、幻觉分类与控制、拒答 | 约 2500 字，7 表，3 图，8 文献 |
| `part3.md` / `part3.html` | 四层指标、golden set、离线回归门禁、在线监控、默认生成架构 | 约 2400 字，5 表，3 图，6 文献 |
| `images/fig01–09.svg/png` | 9 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 9 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

三篇正文合计约 7380 汉字、16 张表、9 张配图、23 段代码/公式块，文献 5 / 8 / 6，共 19 条。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-generation-pipeline.png` | 第一篇 §02 生成链路 |
| 图 2 | `images/fig02-context-assembly.png` | 第一篇 §03 组装五步 |
| 图 3 | `images/fig03-lost-in-middle.png` | 第一篇 §04 位置效应 |
| 图 4 | `images/fig04-citation-levels.png` | 第二篇 §02 引用粒度 |
| 图 5 | `images/fig05-citation-verification.png` | 第二篇 §03 引用校验 |
| 图 6 | `images/fig06-faithfulness-matrix.png` | 第二篇 §04 忠实度 2x2 |
| 图 7 | `images/fig07-four-layer-metrics.png` | 第三篇 §02 四层指标 |
| 图 8 | `images/fig08-eval-loop.png` | 第三篇 §04 评估闭环 |
| 图 9 | `images/fig09-default-generation-pipeline.png` | 第三篇 §06 默认架构 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后渲染成居中小字。

## 建议发布顺序

1. **第一篇**：RAG 生成（一）：检索对了，为什么答案还是错？
2. **第二篇**：RAG 生成（二）：引用、忠实度与幻觉，怎么让答案有据可查
3. **第三篇**：RAG 生成（三）：评估闭环，怎么证明 RAG 真的变好了

封面文案可以参考：

- 第一篇：证据进来了，为什么模型还是没用上
- 第二篇：有引用，不等于可信
- 第三篇：指标好看，不等于系统变好

## 系列结构

- **第一篇**：从“证据在上下文里但模型没用”“答案对但引用错”“证据不足仍编造”三个现场讲起；讲上下文组装的过滤、去重、扩展、排序、预算、格式化；讲 lost in the middle 和组装模板。
- **第二篇**：讲引用的四个粒度、引用校验的存在性/归属性/支撑性、引用指标、忠实度与正确性的 2x2、幻觉分类与四层控制、拒答策略。
- **第三篇**：讲检索/生成/引用/工程四层指标、golden set 构建、离线回归门禁、在线监控与失败归因、默认生成架构和工程陷阱。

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
cd rag/generate/wechat-series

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
part1.md: 2475 汉字 / 4 表 / 5 代码块 / 3 图 / 5 文献
part2.md: 2468 汉字 / 7 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 2438 汉字 / 5 表 / 8 代码块 / 3 图 / 6 文献
合计：7381 汉字 / 16 表 / 23 代码块 / 9 图 / 19 文献

长文：1255 行 / 8296 汉字 / 26 表 / 31 代码块 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```
