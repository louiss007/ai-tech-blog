# CLAUDE.md — RAG Chunking 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《RAG Chunking 技术详解：分块方法、文档类型适配与工程实践》**。面向有 RAG、知识库问答、文档检索或 Agent 记忆系统基础的技术读者，要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- chunk 同时是**检索单元**和**上下文单元**，成熟系统会把两者解耦；
- 不存在通用最优块大小，只有在给定文档、查询和预算下的最佳权衡；
- 结构可靠时优先结构感知，结构不可靠时再用语义或 LLM；
- 父子块、句子窗口、Contextual Retrieval、Late Chunking 都在补“块内上下文不完整”；
- 任何参数都应该由 golden set 评估决定，而不是凭直觉。

项目有三条交付线：

| 版本 | 文件 | 规模 | 用途 |
|---|---|---|---|
| 技术长文 | `RAG-Chunking技术详解.md` | 1865 行 / 16456 汉字 / 18 表 / 54 代码块 / 14 文献 | 原始深度版，结构最完整 |
| 公众号三篇连载 | `wechat-series/part1–3.md/html` | 8626 汉字 / 14 表 / 22 代码块 / 9 图 / 19 文献 | 移动端发布版，可直接粘贴 |
| 单篇公众号版 | `RAG-Chunking技术详解-公众号版.md/html` | 4397 汉字 / 10 表 / 20 代码块 / 10 文献 | 一次性长文替代版 |

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：9 章 + 参考文献，覆盖引言、基本概念、方法全景、方法对比、文档类型实战、工程实现、误区、趋势、总结。
- 公众号：3 篇连载，每篇 3 张配图，文末有独立参考文献；已做移动端排版，HTML 为内联样式。
- 单篇版：保留为替代版，已用新的代码块样式重建。
- 配图：9 张 SVG 源文件 + 9 张 1500px 宽 2x PNG，已逐张人工检查。
- 参考文献：长文 14 条；单篇 10 条；连载 5 / 8 / 6，共 19 条。
- 代码块：已从 `<pre>` / `<code>` 改为 `<section>` + `background-color` + `<br>`，修复微信粘贴丢黑底的问题；真实粘贴测试仍待完成。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：当前分支 `dev_blog_20261128`；`rag/` 整个目录尚未提交；`llm_inference/.DS_Store` 和 `llm_inference/.idea/` 是无关改动，不要混入本次提交。

## 3. 文件地图

```text
rag/
├── RAG-Chunking技术详解.md              # 技术长文（唯一长文源稿）
├── RAG-Chunking技术详解-公众号版.md      # 单篇公众号压缩版（可选替代）
├── RAG-Chunking技术详解-公众号版.html    # 单篇 HTML（生成物）
├── HANDOFF.md                           # 人类可读的项目交接
├── CLAUDE.md                            # 本文件
└── wechat-series/
    ├── README.md                        # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html            # 第一篇：为什么“按 512 Token 切”经常是错的
    ├── part2.md / part2.html            # 第二篇：十余类分块方法，到底怎么选
    ├── part3.md / part3.html            # 第三篇：六类文档怎么切，工程上怎么落地
    ├── build_wechat.py                  # Markdown → 内联样式 HTML
    ├── make_diagrams.py                 # 生成 9 张 SVG 配图
    ├── render_diagrams.py               # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-chunk-dual-role.svg/.png      # 第一篇：两个身份
        ├── fig02-chunk-tradeoff.svg/.png       # 第一篇：大小块权衡
        ├── fig03-rag-pipeline.svg/.png         # 第一篇：分块位置
        ├── fig04-method-spectrum.svg/.png      # 第二篇：方法光谱
        ├── fig05-parent-child.svg/.png         # 第二篇：父子块
        ├── fig06-context-enhance.svg/.png      # 第二篇：上下文增强
        ├── fig07-doc-routing.svg/.png          # 第三篇：文档路由
        ├── fig08-eval-loop.svg/.png            # 第三篇：评估闭环
        └── fig09-default-pipeline.svg/.png     # 第三篇：默认流水线
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–3.html`
- `wechat-series/images/fig01–09.png`
- `RAG-Chunking技术详解-公众号版.html`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`RAG-Chunking技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part3.md`。公众号版是独立压缩改写，不是从长文自动拆分的。
- **单篇公众号正文**：`RAG-Chunking技术详解-公众号版.md`。单篇版和三篇连载内容同源但独立维护。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat-series/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：分块位于解析与嵌入之间，切错后很难补救。*`，构建器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`，构建器才会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# RAG 分块（一）…` 到 `# RAG 分块（三）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 九、…`；子节为 `## x.y`。
- **发布元数据**：`wechat-series/README.md` 维护发布顺序、封面文案、配图清单和排版约束。

## 5. 常用命令

```bash
cd rag/wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 9 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

### 5.1 重新生成单篇 HTML

```bash
cd rag/wechat-series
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

### 5.2 快速统计

```bash
cd rag
python3 - <<'PY'
import re
from pathlib import Path

def stat(path):
    s = path.read_text(encoding="utf-8")
    lines = s.splitlines()
    inf = False
    block = []
    tables = 0
    code = 0
    for line in lines:
        if line.strip().startswith("```"):
            if inf:
                code += 1
            inf = not inf
            continue
        if inf:
            continue
        if line.startswith("|"):
            block.append(line)
        elif block:
            tables += 1
            block = []
    if block:
        tables += 1
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", s)
    missing = [x for x in imgs if not (path.parent / x).exists()]
    refs = 0
    if "## 参考文献" in s:
        tail = s.split("## 参考文献", 1)[1]
        refs = len(re.findall(r"^\d+\.\s+", tail, re.M))
    print(path.name, "汉字", len(re.findall(r"[一-鿿]", s)),
          "表格", tables, "代码块", code, "图", len(imgs),
          "缺图", missing or "无", "文献", refs)

for p in sorted(Path("wechat-series").glob("part*.md")):
    stat(p)
PY
```

当前基线：

```text
part1.md: 2834 汉字 / 5 表 / 4 代码块 / 3 图 / 5 文献
part2.md: 3043 汉字 / 6 表 / 8 代码块 / 3 图 / 8 文献
part3.md: 2749 汉字 / 3 表 / 10 代码块 / 3 图 / 6 文献
合计：8626 汉字 / 14 表 / 22 代码块 / 9 图 / 19 文献
```

### 5.3 430px 手机宽度检查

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

## 6. 修改指南

### 6.1 改长文

1. 只改 `RAG-Chunking技术详解.md`；
2. 保持九章结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点或数字，同步检查公众号三篇和单篇版是否需要更新；
5. 长文中的性能/实验数字必须保留“来源 / 口径 / 局限”，不要把工程博客的估算写成实测结论。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 在 `wechat-series/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 `make_diagrams.py` 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `make_diagrams.py`，重新生成 SVG；不要直接改 PNG；
2. 在 `wechat-series/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 9 张 SVG；如果手改了某张 SVG，跳过它。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。
- 图内最小字号目前是 11px；不要再往图里塞长句，优先减少文字。
- 画布固定 750px 宽，PNG 是 1500px 宽（2x），手机显示约 390px。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：5 / 8 / 6，共 19；长文 14；单篇版 10。

### 6.5 改标题与封面文案

- 公众号标题格式：`RAG 分块（一）：…`、`RAG 分块（二）：…`、`RAG 分块（三）：…`；
- 标题保持单行，**不要在 H1 里加 `<br>`**，让公众号编辑器按宽度自动换行；
- 封面文案在 `wechat-series/README.md` 的「建议发布顺序」一节，改标题时同步改封面文案；
- 封面图尚未制作，建议 2.35:1，沿用蓝、橙、紫、红四色体系。

### 6.6 改代码块样式

- 代码块统一由 `build_wechat.py` 的 `render_code()` 生成；
- 当前输出是单个 `<section>` + `background-color:#272822` + `color:#f8f8f2` + `white-space:pre-wrap` + `<br>`；
- **不要改回 `<pre>` / `<code>`**：微信编辑器会剥离它们的背景，导致代码块变白底；
- 行内代码使用 `<span style="...">`，不要用 `<code>`；
- 改完一定用 430px 检查 `pre=0`、`code=0`，并确认深色 section 的背景计算值为 `rgb(39, 40, 34)`。

## 7. 排版与构建器约束

- **表格最多 3 列**：4 列在手机上会挤；构建器对 2 列用 32/68，对 3 列按内容分配，对 4 列以上等分，效果不可控。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **不要用原始 HTML、嵌套列表、脚注**：构建器不支持。
- **HTML 必须内联样式**：构建器不生成 `<style>` 或 class。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **图片行必须是单独一行**：`![alt](images/figNN-xxx.png)`，下一行空行，再写图注。
- **参考文献标题必须恰好是 `## 参考文献`**：多一个编号或冒号，构建器就不会切换文献样式。
- **`build_wechat.py` 的 `PARTS` 固定为 `part1`–`part3`**：增删篇目时要同步改 `PARTS`、README 和 HANDOFF。
- **代码块不要用 `<pre>` / `<code>`**：微信会丢黑底；用 `<section>` + `background-color` + `<br>`。

## 8. 验证清单与基线

发布或提交前至少跑一遍：

- [ ] `python3 build_wechat.py` 无报错，三个 HTML 全部重写；
- [ ] 每篇 3 张图，`naturalWidth` 均为 1500；
- [ ] 每篇有 `## 参考文献`，编号从 1 连续；
- [ ] 430px 视口下无横向滚动，表格和代码块无溢出；
- [ ] HTML 中 `links = 0`、`classes = 0`；
- [ ] HTML 中 `pre = 0`、`code = 0`，深色代码块数量为 4 / 8 / 10；
- [ ] 标题无 `<br>`；
- [ ] 术语一致：chunk、检索单元、上下文单元、父子块、Contextual Retrieval、Late Chunking、RAPTOR、GraphRAG；
- [ ] 数字口径一致：Chroma 88.1% / 87.3%；Anthropic 5.7% / 3.7% / 2.9% / 1.9%；Late Chunking 3.63% / 1.9；LumberChunker 7.37% / 334 Token；
- [ ] 图注编号与 `README.md` 配图清单一致；
- [ ] 截图检查每张 PNG，无文字重叠、文本溢出、箭头压框。

当前基线：

```text
长文：1865 行 / 16456 汉字 / 18 表 / 54 代码块 / 14 文献
单篇公众号：671 行 / 4397 汉字 / 10 表 / 20 代码块 / 10 文献
连载：8626 汉字 / 14 表 / 22 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```

## 9. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **代码块背景仍有不确定性**：如果微信连 `<section>` 的 `background-color` 也过滤，最后的兜底是把代码块渲染成图片，或改用公众号原生代码块。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `images/` 下的 PNG。
4. **没有封面图**：三篇都缺封面，发布前需要补。
5. **单篇版与三篇连载并存**：单篇版是可选替代，不是主线；如果不想维护两份，可以只保留三篇连载。
6. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
7. **统计数字待维护**：改正文后要同步更新 README、HANDOFF、CLAUDE 的字数、表数、图数和文献数。
8. **部分数字来自工程博客或论文**：Anthropic、Chroma、Late Chunking 的数字都已标注来源和局限；发布前再抽查一次。
9. **`.DS_Store`**：`rag/` 和 `rag/wechat-series/` 下都有，可删除或加入 `.gitignore`。
10. **根 README 未索引**：`ai-tech-blog/README.md` 目前只有一句话，可选择性补上 `rag` 条目。
11. **Git 未提交**：`rag/` 整个目录尚未入库；不要混入 `llm_inference` 的无关改动。

## 10. 决策记录

- **为什么拆三篇而不是一篇**：长文 1.65 万汉字，单篇公众号阅读压力大；三篇每篇约 2700–3000 汉字，适合手机连载。
- **为什么每篇 3 张图**：一篇约 2800–3000 字配 3 张图，图文比约 1:900–1:1000；图太多会打断阅读，太少会变成文字墙。
- **为什么代码块用 `<section>` 而不是 `<pre>`**：微信编辑器会剥离 `<pre>` / `<code>` 的背景，导致黑底丢失；`<section>` + `background-color` + `<br>` 是目前更稳的兼容方案。
- **为什么行内代码用 `<span>`**：和代码块同理，避免 `<code>` 标签被编辑器改写。
- **为什么保留单篇版**：单篇版适合一次性发布或合集，三篇连载适合分次发布；两者内容同源，但独立维护。
- **为什么公众号和长文不自动同步**：受众和篇幅不同，自动拆分会产生大量半成品段落；独立改写质量更高，但需要人工维护一致性。
- **为什么图片用 SVG + 2x PNG**：SVG 便于修改，PNG 在公众号中兼容性更好；750px 画布 2x 渲染后为 1500px，手机显示约 390px。

## 11. 下一步

按优先级：

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补三张封面**：2.35:1，文案用 README 中的三条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 Late Chunking、Contextual Retrieval、Chroma、RAPTOR、LumberChunker 的数字和引用。
5. **决定单篇版去留**：如果三篇连载是主线，单篇版可以保留为“合集版”或删除。
6. **提交 Git**：先提交 `rag/` 正文与脚本，再提交 HTML、PNG 和项目文档；排除无关的 `.DS_Store` / `.idea`。
7. **可选第四篇**：第三篇结尾已经埋了“检索与重排”的钩子；下一篇可以讲向量检索、BM25、混合检索、rerank 和上下文组装。
8. **可选根 README**：把 `rag` 加入 `ai-tech-blog/README.md` 的项目索引。
