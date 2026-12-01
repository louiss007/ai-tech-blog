# HANDOFF — RAG 检索算法技术博客

## 1. 项目是什么

这是 RAG Chunking 系列的续作，主题是 **《RAG 检索算法技术详解：稀疏、稠密、混合与重排的工程实践》**。

核心论点：

- 稀疏与稠密互补，生产系统默认混合，而不是二选一；
- 召回、排序、组装是三层不同的问题，不能用一个 top-k 同时解决；
- 索引结构（倒排、IVF、PQ、HNSW、DiskANN）决定召回率、延迟、内存的三角取舍；
- 查询改写和重排是“最后一公里”，但重排救不回没被召回的文档；
- 没有 golden set，检索调参只是碰运气。

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：14 章 + 20 条参考文献，约 1 万汉字、34 表、43 代码块。
- 公众号：3 篇连载，每篇 3 张配图，文末独立参考文献。
- 配图：9 张 SVG 源文件 + 9 张 1500px 宽 2x PNG，已逐张人工检查并修复文字重叠/箭头压框。
- HTML：已用 `build_wechat.py` 生成，430px 视口检查通过。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：`rag/retrieval/` 是新目录，尚未提交；不要混入无关改动。

## 3. 文件地图

```text
rag/retrieval/
├── RAG-检索算法技术详解.md              # 技术长文（唯一长文源稿）
├── HANDOFF.md                           # 本文件
├── CLAUDE.md                            # Claude Code 会话指南
└── wechat-series/
    ├── README.md                        # 发布说明、配图与文献清单
    ├── part1.md / part1.html            # 第一篇：BM25 与向量检索
    ├── part2.md / part2.html            # 第二篇：混合、SPLADE、ColBERT、ANN
    ├── part3.md / part3.html            # 第三篇：查询改写、重排、评估
    ├── build_wechat.py                  # Markdown → 内联样式 HTML
    ├── make_diagrams.py                 # 生成 9 张 SVG 配图
    ├── render_diagrams.py               # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-retrieval-pipeline.svg/.png
        ├── fig02-sparse-vs-dense.svg/.png
        ├── fig03-failure-modes.svg/.png
        ├── fig04-hybrid-fusion.svg/.png
        ├── fig05-late-interaction.svg/.png
        ├── fig06-ann-index.svg/.png
        ├── fig07-query-rewrite.svg/.png
        ├── fig08-rerank-funnel.svg/.png
        └── fig09-default-architecture.svg/.png
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–3.html`
- `wechat-series/images/fig01–09.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`RAG-检索算法技术详解.md`。
- **公众号正文**：`wechat-series/part1.md`–`part3.md`。公众号是独立压缩改写，不是从长文自动拆分。
- **配图源**：`wechat-series/images/*.svg`；PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat-series/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：检索位于查询与生成之间。*`。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`。
- **公众号标题**：`# RAG 检索（一）…` 到 `# RAG 检索（三）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十四、…`；子节为 `## x.y`。
- **发布元数据**：`wechat-series/README.md` 维护发布顺序、封面文案、配图清单和排版约束。

## 5. 常用命令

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

### 5.1 快速统计

```bash
cd rag/retrieval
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
    print(path.name, "汉字", len(re.findall(r"[一-鿿]", s)),
          "表格", tables, "代码块", code, "图", len(imgs),
          "缺图", missing or "无")

for p in sorted(Path("wechat-series").glob("part*.md")):
    stat(p)
PY
```

### 5.2 430px 手机宽度检查

```bash
cd rag/retrieval/wechat-series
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

期望值：每篇 3 张图，`naturalWidth=1500`；表格无溢出；`links=0`、`classes=0`；`bodyScroll=430`；`h1=1`；`pre=0`、`code=0`；深色代码块数量为 9 / 10 / 11。

## 6. 当前基线

```text
长文：1426 行 / 10014 汉字 / 34 表 / 43 代码块 / 20 文献
连载：7497 汉字 / 21 表 / 30 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```

分篇：

```text
part1.md: 348 行 / 2614 汉字 / 6 表 / 9 代码块 / 3 图 / 5 文献
part2.md: 369 行 / 2376 汉字 / 9 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 360 行 / 2507 汉字 / 6 表 / 11 代码块 / 3 图 / 6 文献
```

## 7. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写。
2. **代码块背景仍有不确定性**：如果微信过滤 `<section>` 背景，最后的兜底是把代码块渲染成图片。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `images/` 下的 PNG。
4. **没有封面图**：三篇都缺封面，建议 2.35:1，沿用蓝、橙、紫、红四色体系。
5. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
6. **性能数字标注**：部分数字是工程估算，文中已标“工程估算，非实测”；不要写成实测结论。
7. **根目录文档可能过期**：`rag/CLAUDE.md` 仍按旧路径描述 chunking 项目（文件已移到 `rag/chunking/`），需要时可一并更新。
8. **Git 未提交**：`rag/retrieval/` 整个目录尚未入库。

## 8. 下一步

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补三张封面**：2.35:1，文案用 README 中的三条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 BM25、RRF、ColBERT、HNSW、HyDE 的表述和引用。
5. **提交 Git**：先提交 `rag/retrieval/` 正文与脚本，再提交 HTML、PNG 和项目文档。
6. **可选第四篇**：第三篇结尾埋了“生成与引用”的钩子；下一篇可以讲 context assembly、引用校验、答案忠实度和幻觉控制。
