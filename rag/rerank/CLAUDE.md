# CLAUDE.md — RAG 重排工程实践

本文件是后续 Claude Code 会话的工作指南；人类可读交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《RAG 重排工程实践：从 cross-encoder 到 LLM 排序的选型、训练与评估》**。它是 `rag/retrieval/` 系列第九章「重排」的独立深挖版，单篇发布，不做三篇连载。

项目核心论点：

- 重排是排序问题，不是召回问题；它救不回没被召回的文档；
- cross-encoder、late interaction、LLM rerank 是谱系，不是单选；
- 训练重排器，难点在数据、负样本和蒸馏，不在网络结构；
- 分数不可比，阈值必须校准；
- 生产系统通常用级联，把预算花在刀刃上；
- 任何参数都要由 golden set 评估决定。

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：13 章 + 参考文献，覆盖重排定位、三类模型、训练、选型、级联、校准、评估、趋势和默认方案。
- 公众号单篇：6 个章节 + 参考文献，5 张配图，已做移动端排版。
- 配图：5 张 SVG + 5 张 1500px 宽 2x PNG，已逐张检查。
- HTML：内联样式，430px 无溢出，`links=0`、`classes=0`、`pre=0`、`code=0`。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：`rag/rerank/` 是新目录，尚未提交；不要混入无关改动。

## 3. 文件地图

```text
rag/rerank/
├── RAG-重排工程实践.md              # 技术长文（唯一长文源稿）
├── README.md                        # 发布说明、配图与构建命令
├── HANDOFF.md                       # 人类可读的项目交接
├── CLAUDE.md                        # 本文件
└── wechat/
    ├── article.md / article.html    # 公众号单篇正文与生成物
    ├── build_wechat.py              # Markdown → 内联样式 HTML
    ├── make_diagrams.py             # 生成 5 张 SVG 配图
    ├── render_diagrams.py           # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-rerank-position.svg/.png
        ├── fig02-model-spectrum.svg/.png
        ├── fig03-cascade.svg/.png
        ├── fig04-score-calibration.svg/.png
        └── fig05-default-architecture.svg/.png
```

**生成文件（不要直接编辑）**：

- `wechat/article.html`
- `wechat/images/fig01–05.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`RAG-重排工程实践.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat/article.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **配图源文件**：`wechat/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：`wechat/article.md` 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：召回做覆盖，重排做精度。*`，构建器会输出居中 14px 灰色注释。
- **参考文献**：文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`，构建器才会切换文献样式。
- **公众号标题**：`# RAG 重排：从 cross-encoder 到 LLM 排序的工程实践`，保持单行，不要在 H1 里加 `<br>`。
- **公众号章节**：`## 01 | …` 到 `## 06 | …`。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十三、…`；子节为 `## x.y`。

## 5. 常用命令

```bash
cd rag/rerank/wechat

# Markdown → HTML
python3 build_wechat.py

# 生成 5 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

### 5.1 快速统计

```bash
cd rag/rerank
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

stat(Path("RAG-重排工程实践.md"))
stat(Path("wechat/article.md"))
PY
```

当前基线：

```text
RAG-重排工程实践.md: 8412 汉字 / 22 表 / 16 代码块 / 24 文献
wechat/article.md: 3964 汉字 / 14 表 / 6 代码块 / 5 图 / 17 文献
```

### 5.2 430px 手机宽度检查

```bash
cd rag/rerank/wechat
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 430, "height": 900})
    page.goto(Path("article.html").resolve().as_uri())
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
    print(info)
    b.close()
PY
```

期望值：5 张图，`naturalWidth=1500`；表格无溢出；`links=0`、`classes=0`；`bodyScroll=430`；`h1=1`；`pre=0`、`code=0`；深色代码块数量为 6。

## 6. 修改指南

### 6.1 改长文

1. 只改 `RAG-重排工程实践.md`；
2. 保持十三章结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点或数字，同步检查公众号单篇是否需要更新；
5. 性能/延迟数字必须保留“来源 / 口径 / 局限”，不要把工程估算写成实测结论。

### 6.2 改公众号正文

1. 改 `wechat/article.md`，不要改 `wechat/article.html`；
2. 在 `wechat/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 `make_diagrams.py` 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `make_diagrams.py`，重新生成 SVG；不要直接改 PNG；
2. 在 `wechat/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 5 张 SVG；如果手改了某张 SVG，跳过它。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。
- 图内最小字号目前是 11px；不要再往图里塞长句，优先减少文字。
- 画布固定 750px 宽，PNG 是 1500px 宽（2x），手机显示约 390px。
- 箭头不要穿过文本框；需要跨行时用折线，端点落在目标框边缘或中心。

### 6.4 改参考文献

1. 改对应文件末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：长文 24；公众号 17。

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
- **`build_wechat.py` 的 `PARTS` 固定为 `["article"]`**：增删文件时要同步改 `PARTS`。
- **代码块不要用 `<pre>` / `<code>`**：微信会丢黑底；用 `<section>` + `background-color` + `<br>`。

## 8. 验证清单与基线

发布或提交前至少跑一遍：

- [ ] `python3 build_wechat.py` 无报错，`article.html` 重写；
- [ ] 5 张图，`naturalWidth` 均为 1500；
- [ ] `## 参考文献` 存在，编号从 1 连续；
- [ ] 430px 视口下无横向滚动，表格和代码块无溢出；
- [ ] HTML 中 `links = 0`、`classes = 0`；
- [ ] HTML 中 `pre = 0`、`code = 0`，深色代码块数量为 6；
- [ ] 标题无 `<br>`；
- [ ] 术语一致：cross-encoder、late interaction、LLM rerank、级联、校准、golden set、nDCG；
- [ ] 数字口径一致：50–100 候选、100 → 30 → 10、5–8 块、300 ms 超时；
- [ ] 图注编号与 `README.md` 配图清单一致；
- [ ] 截图检查每张 PNG，无文字重叠、文本溢出、箭头压框。

当前基线：

```text
长文：8412 汉字 / 22 表 / 16 代码块 / 24 文献
公众号：3964 汉字 / 14 表 / 6 代码块 / 5 图 / 17 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```

## 9. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **代码块背景仍有不确定性**：如果微信连 `<section>` 的 `background-color` 也过滤，最后的兜底是把代码块渲染成图片，或改用公众号原生代码块。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `wechat/images/` 下的 PNG。
4. **没有封面图**：发布前需要补，建议 2.35:1。
5. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
6. **统计数字待维护**：改正文后要同步更新 README、HANDOFF、CLAUDE 的字数、表数、图数和文献数。
7. **部分数字是工程估算**：延迟、加速比等已在文中标注，发布前再抽查一次。
8. **与检索系列第九章重叠**：本文是深挖版，检索系列仍保留章节级入口；修改时注意不要产生矛盾。
9. **Git 未提交**：`rag/rerank/` 整个目录尚未入库；不要混入无关改动。

## 10. 决策记录

- **为什么单篇而不是三篇连载**：重排的概念面不足以撑三篇，拆分会滑向模型清单和 API 用法；单篇 4000 字左右更适合一次性发布。
- **为什么从检索第九章独立出来**：第九章只有约 120 行，训练、选型、级联、校准都没有展开；独立成篇可以补足工程细节。
- **为什么公众号版约 4000 字**：手机阅读单篇超过 6000 字压力大；4000 字能覆盖主线，又保留长文作为深度参考。
- **为什么代码块用 `<section>` 而不是 `<pre>`**：微信编辑器会剥离 `<pre>` / `<code>` 的背景，导致黑底丢失；`<section>` + `background-color` + `<br>` 是目前更稳的兼容方案。
- **为什么行内代码用 `<span>`**：和代码块同理，避免 `<code>` 标签被编辑器改写。
- **为什么图片用 SVG + 2x PNG**：SVG 便于修改，PNG 在公众号中兼容性更好；750px 画布 2x 渲染后为 1500px，手机显示约 390px。

## 11. 下一步

按优先级：

1. **真实粘贴测试**：用 `wechat/article.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补封面**：2.35:1，文案用 README 中的建议。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 RankGPT、RankZephyr、ColBERTv2、BGE、nDCG 的表述和引用。
5. **提交 Git**：先提交 `rag/rerank/` 正文与脚本，再提交 HTML、PNG 和项目文档。
6. **可选联动**：在检索系列 README 或 `rag/CLAUDE.md` 中加入本文索引。
