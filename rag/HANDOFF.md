# RAG Chunking — 项目交接

> **交接日期**：2026-12-01
> **当前状态**：技术长文、单篇公众号版、三篇公众号连载、9 张配图和全部 HTML 均已完成；代码块已改为微信兼容的 `<section>` 背景；待真实公众号粘贴测试、封面设计和 Git 提交
> **适用对象**：内容维护者、发布运营、接手的工程师

## 1. 项目一句话

一个面向 RAG、知识库问答、文档检索和 Agent 记忆系统工程师的中文技术博客，主题是 **《RAG Chunking 技术详解：分块方法、文档类型适配与工程实践》**。

核心观点：

- chunk 同时是**检索单元**和**上下文单元**，成熟系统会把两者解耦；
- 不存在通用最优块大小，只有在给定文档、查询和预算下的最佳权衡；
- 结构可靠时优先结构感知，结构不可靠时再用语义或 LLM；
- 父子块、句子窗口、Contextual Retrieval、Late Chunking 都在补“块内上下文不完整”；
- 任何参数都应该由 golden set 评估决定，而不是凭直觉。

项目有三条交付线：

1. **技术长文**：约 1.65 万汉字，结构完整，适合博客站、知识库、内部培训；
2. **公众号三篇连载**：约 8600 汉字，移动端排版，每篇 3 张配图、独立参考文献；
3. **单篇公众号压缩版**：约 4400 汉字，作为非连载替代版保留。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `RAG-Chunking技术详解.md` | 技术长文，九章 + 参考文献 | 1865 行 / 16456 汉字 / 18 表 / 54 代码块 / 14 文献 | 完成，未提交 |
| `RAG-Chunking技术详解-公众号版.md` | 单篇公众号压缩版 | 671 行 / 4397 汉字 / 10 表 / 20 代码块 / 10 文献 | 完成，未提交 |
| `RAG-Chunking技术详解-公众号版.html` | 单篇 HTML，内联样式 | 76 KB | 完成，已用新代码块样式重建 |
| `wechat-series/part1.md` | 第一篇：为什么“按 512 Token 切”经常是错的 | 2834 汉字 / 5 表 / 4 代码块 / 3 图 / 5 文献 | 完成 |
| `wechat-series/part2.md` | 第二篇：十余类分块方法，到底怎么选 | 3043 汉字 / 6 表 / 8 代码块 / 3 图 / 8 文献 | 完成 |
| `wechat-series/part3.md` | 第三篇：六类文档怎么切，工程上怎么落地 | 2749 汉字 / 3 表 / 10 代码块 / 3 图 / 6 文献 | 完成 |
| `wechat-series/part1–3.html` | 三篇内联样式 HTML | 34 / 47 / 43 KB | 完成，生成物 |
| `wechat-series/images/fig01–09.svg` | 9 张配图矢量源文件 | 每张约 4–6 KB | 完成 |
| `wechat-series/images/fig01–09.png` | 9 张配图 2x PNG | 1500px 宽 | 完成，生成物 |
| `wechat-series/make_diagrams.py` | 生成 9 张 SVG 配图 | — | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | — | 可用 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | — | 可用，已修代码块背景 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、构建方法 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |

公众号三篇合计约 **8626 汉字**、**14 张表**、**22 段代码/公式块**、**9 张图**、**19 条文献**（各篇独立列出，存在少量重复）。

## 3. 内容结构

### 3.1 技术长文

`RAG-Chunking技术详解.md` 是原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | 两个失败案例、三个常见误解、chunking 目标函数 |
| 二、基本概念 | 检索单元 vs 上下文单元、四个参数、粒度谱系、精度与完整性矛盾、评估指标 |
| 三、方法全景 | 固定长度、递归字符、结构感知、句子/段落/命题、语义、LLM/Agentic、父子层级、句子窗口、多向量、Contextual Retrieval、Late Chunking、RAPTOR/GraphRAG、特殊模态 |
| 四、方法对比与选型 | 横向对比表、决策树、参数起点、默认生产方案 |
| 五、文档类型实战 | Markdown、PDF 论文、合同、财报表格、源代码、HTML、FAQ、邮件、PPT/会议、书籍 |
| 六、工程实现 | 流水线、metadata schema、代码示例、增量更新、质量检查、评估 harness |
| 七、常见误区 | 14 个误区 |
| 八、趋势 | 结构解析、上下文增强、多粒度、动态分块、Agentic、多模态、评估标准化 |
| 九、总结 | 10 条默认方案 |

长文适合作为完整参考，不参与公众号构建。

### 3.2 公众号三篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 第一篇 | RAG 分块（一）：为什么“按 512 Token 切”经常是错的？ | 表格/合同/FAQ 三个翻车案例、分块位置、两个身份、大小块失败模式、五个变量、golden set | 图 1–3 | 5 |
| 第二篇 | RAG 分块（二）：十余类分块方法，到底怎么选？ | 规则类、结构类、语义类、LLM 类、父子/窗口、多向量、Contextual Retrieval、Late Chunking、RAPTOR/GraphRAG、决策树、参数起点 | 图 4–6 | 8 |
| 第三篇 | RAG 分块（三）：六类文档怎么切，工程上怎么落地？ | Markdown、PDF、合同、财报、代码、FAQ/邮件、其他类型、metadata、质量检查、增量更新、评估闭环、默认流水线 | 图 7–9 | 6 |

公众号版是独立压缩改写，不是从长文自动拆分；每篇独立成文，结尾有承接。

### 3.3 单篇公众号压缩版

`RAG-Chunking技术详解-公众号版.md` 约 4400 汉字，覆盖相同的核心方法与文档示例，适合作为一次性长文发布。三篇连载在深度和示例上更完整，单篇版作为替代保留。

## 4. 公众号适配方式

长文约 1.65 万汉字，单篇公众号会过长，因此拆成 3 篇，每篇约 2700–3000 汉字。

已做的移动端适配：

- 表格最多 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落控制在 2–5 行；
- 每篇 3 张配图，共 9 张；
- 无外链、无 `<style>`、无 class；
- HTML 全部内联样式；
- 代码块改为 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景；
- 行内代码改为 `<span>`，同样避免被剥离背景；
- 430px 手机视口下，表格、代码块、图片均无横向溢出。

**代码块兼容说明**：公众号编辑器会剥离 `<pre>` / `<code>` 的背景样式，导致代码块粘贴后变白底。`build_wechat.py` 的 `render_code()` 现在输出单个 `<section>`，把 `background-color:#272822`、`color:#f8f8f2`、`white-space:pre-wrap` 和字体样式都放在同一个 section 上，并用 `<br>` 显式保留换行。不要改回 `<pre>`。

## 5. 配图清单

| 图 | 文件 | 放置位置 | 内容 | PNG 尺寸 |
| --- | --- | --- | --- | --- |
| 图 1 | `images/fig03-rag-pipeline.png` | 第一篇 §02 | 分块在 RAG 流水线中的位置 | 1500×660 |
| 图 2 | `images/fig01-chunk-dual-role.png` | 第一篇 §03 | 检索单元 vs 上下文单元 | 1500×860 |
| 图 3 | `images/fig02-chunk-tradeoff.png` | 第一篇 §04 | 小块和大块的失败模式 | 1500×860 |
| 图 4 | `images/fig04-method-spectrum.png` | 第二篇 §01 | 分块方法光谱 | 1500×920 |
| 图 5 | `images/fig05-parent-child.png` | 第二篇 §06 | 父子块检索流程 | 1500×860 |
| 图 6 | `images/fig06-context-enhance.png` | 第二篇 §07 | Contextual Retrieval vs Late Chunking | 1500×920 |
| 图 7 | `images/fig07-doc-routing.png` | 第三篇 §01 | 不同文档的切分路径 | 1500×920 |
| 图 8 | `images/fig08-eval-loop.png` | 第三篇 §09 | 分块评估闭环 | 1500×860 |
| 图 9 | `images/fig09-default-pipeline.png` | 第三篇 §09 | 默认生产流水线 | 1500×860 |

PNG 是 750px 画布的 2x 渲染产物，手机上显示约 390px。正文图注使用纯斜体段落，构建后渲染成居中小字。

## 6. 参考文献

- 长文：14 条，位于文末。
- 单篇公众号版：10 条。
- 三篇连载：5 / 8 / 6，共 19 条，各篇独立，少量重复。
- 只写真实存在的论文、会议或预印本；预印本保留 arXiv 编号。
- 公众号版不加外链，只保留作者、标题、会议/期刊或 arXiv 编号。
- 发布前建议抽查 arXiv 编号和会议年份，重点核对 Late Chunking、RAPTOR、GraphRAG、LumberChunker、Dense X Retrieval。

## 7. 构建与验证

### 7.1 重新生成公众号 HTML

```bash
cd rag/wechat-series
python3 build_wechat.py
```

依赖：`pygments`。

### 7.2 重新生成配图

```bash
cd rag/wechat-series

# 生成 9 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`playwright`（Chromium）。

### 7.3 重新生成单篇 HTML

单篇 HTML 由同一个 `build_wechat.py` 的 `md_to_html()` / `html_document()` 生成。修改单篇 Markdown 后，可在 `rag/wechat-series/` 下执行：

```bash
python3 - <<'PY'
import sys
from pathlib import Path
sys.path.insert(0, ".")
import build_wechat as bw

src = Path("../RAG-Chunking技术详解-公众号版.md")
md = src.read_text(encoding="utf-8")
title = next(line[2:].strip() for line in md.splitlines() if line.startswith("# "))
src.with_suffix(".html").write_text(
    bw.html_document(title, bw.md_to_html(md)), encoding="utf-8"
)
PY
```

### 7.4 430px 手机宽度检查

```bash
cd rag/wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 430, "height": 900})
    for f in sorted(Path(".").glob("part*.html")):
        page.goto(f.resolve().as_uri())
        page.wait_for_timeout(250)
        info = page.evaluate("""() => {
          const dark=[...document.querySelectorAll('section')]
            .filter(s=>getComputedStyle(s).backgroundColor==='rgb(39, 40, 34)');
          return {
            images: [...document.querySelectorAll('img')].map(i=>i.naturalWidth),
            tableOverflow: [...document.querySelectorAll('table')]
              .filter(t=>t.scrollWidth>t.clientWidth+1).length,
            links: document.querySelectorAll('a').length,
            classes: document.querySelectorAll('[class]').length,
            bodyScroll: document.body.scrollWidth,
            h1: document.querySelectorAll('h1').length,
            darkBlocks: dark.length,
            pre: document.querySelectorAll('pre').length,
            code: document.querySelectorAll('code').length
          };
        }""")
        print(f.name, info)
    b.close()
PY
```

期望值：每篇 3 张图，`naturalWidth=1500`；表格无溢出；`links=0`、`classes=0`；`bodyScroll=430`；`h1=1`；`pre=0`、`code=0`；深色代码块数量为 4 / 8 / 10。

当前基线：

```text
part1.md: 2834 汉字 / 5 表 / 4 代码块 / 3 图 / 5 文献
part2.md: 3043 汉字 / 6 表 / 8 代码块 / 3 图 / 8 文献
part3.md: 2749 汉字 / 3 表 / 10 代码块 / 3 图 / 6 文献
合计：8626 汉字 / 14 表 / 22 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，图片 naturalWidth=1500，pre=0，code=0
```

## 8. 当前状态与已知问题

### 8.1 已完成

- 技术长文、单篇公众号版、三篇连载正文；
- 9 张 SVG + 9 张 1500px PNG，已逐张检查；
- 三篇 HTML 全部内联样式；
- 代码块改为 `<section>` 背景，修复微信粘贴丢黑底的问题；
- 430px 视口检查通过；
- 单篇 HTML 也已用新代码块样式重建；
- README、HANDOFF、CLAUDE 三份项目文档。

### 8.2 待办 / 风险

1. **真实公众号粘贴测试尚未完成。** 重点验证代码块黑色背景、表格宽度、图片上传和 `<section>` 样式是否被编辑器改写。建议先粘贴第一篇。
2. **代码块背景仍有不确定性。** 如果当前公众号编辑器连 `<section>` 的 `background-color` 也过滤，下一步可把代码块渲染成图片，或改用公众号原生代码块；这是最后的兜底。
3. **图片可能需要手动上传。** 粘贴 HTML 后如果图片没有自动带入，需要手动上传 `wechat-series/images/` 下的 PNG。
4. **没有封面图。** 三篇都缺封面，建议 2.35:1，文案见 README。
5. **单篇版和三篇连载并存。** 单篇版是可选替代，不是主线；如果不想维护两份，可以只保留三篇连载。
6. **长文与公众号独立。** 公众号是压缩改写，不是自动拆分；长文修改不会自动同步到三篇，需要手动检查。
7. **统计数字需要手动维护。** 修改正文后要同步更新 `wechat-series/README.md`、`HANDOFF.md`、`CLAUDE.md` 的字数、表数、图数和文献数。
8. **部分数字来自工程博客或论文，口径不同。** Anthropic Contextual Retrieval、Chroma 评测、Late Chunking 的数字都已在文中标注来源和局限；发布前建议再核对一次。
9. **`.DS_Store` 出现在 `rag/` 和 `rag/wechat-series/`。** 可删除或加入 `.gitignore`。
10. **根 README 未索引 `rag`。** `ai-tech-blog/README.md` 目前只有一句话，可选择性补项目索引。

### 8.3 Git 状态

- 当前分支：`dev_blog_20261128`；
- `rag/` 整个目录尚未提交；
- `llm_inference/.DS_Store` 和 `llm_inference/.idea/` 是无关改动，不要混入本次提交；
- 建议提交顺序：先提交 `rag/` 正文与脚本，再提交生成的 HTML、PNG 和项目文档。

## 9. 下一步建议

按优先级：

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补三张封面**：2.35:1，文案用 README 中的三条；封面不要写太多字。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 Late Chunking、Contextual Retrieval、Chroma、RAPTOR、LumberChunker 的数字和引用。
5. **决定单篇版去留**：如果三篇连载是主线，单篇版可以保留为“合集版”或删除，避免维护两份。
6. **提交 Git**：把 `rag/` 加入版本库，排除无关的 `.DS_Store` / `.idea`。
7. **可选第四篇**：第三篇结尾已经埋了“检索与重排”的钩子；如果继续连载，下一篇可以讲向量检索、BM25、混合检索、rerank 和上下文组装。
8. **可选根 README**：把 `rag` 加入 `ai-tech-blog/README.md` 的项目索引。

## 10. 关键决策记录

- **为什么拆三篇而不是一篇**：长文 1.65 万汉字，单篇公众号阅读压力大；三篇每篇约 2700–3000 汉字，适合手机连载。
- **为什么每篇 3 张图**：一篇约 2800–3000 字配 3 张图，图文比约 1:900–1:1000；图太多会打断阅读，太少会变成文字墙。
- **为什么代码块用 `<section>` 而不是 `<pre>`**：微信编辑器会剥离 `<pre>` / `<code>` 的背景，导致黑底丢失；`<section>` + `background-color` + `<br>` 是目前更稳的兼容方案。
- **为什么行内代码用 `<span>`**：和代码块同理，避免 `<code>` 标签被编辑器改写。
- **为什么保留单篇版**：单篇版适合一次性发布或合集，三篇连载适合分次发布；两者内容同源，但独立维护。
- **为什么公众号和长文不自动同步**：受众和篇幅不同，自动拆分会产生大量半成品段落；独立改写质量更高，但需要人工维护一致性。
- **为什么图片用 SVG + 2x PNG**：SVG 便于修改，PNG 在公众号中兼容性更好；750px 画布 2x 渲染后为 1500px，手机显示约 390px。
