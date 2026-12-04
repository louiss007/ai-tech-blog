# CLAUDE.md — Agentic RAG 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《Agentic RAG 技术详解：多轮检索、工具调用、计划执行与记忆》**。它是 `rag/chunking/`、`rag/retrieval/`、`rag/generate/` 系列的续作。

项目的核心论点：

- Agentic RAG 不是“更复杂的 RAG”，而是用控制循环处理一次性检索解决不了的问题；
- 判断要不要上 Agent 的核心标准是“下一步是否依赖观察”；
- 路由、计划、执行、观察、反思、停止，每个环节都有自己的失败模式；
- 工具是能力边界，工具设计决定 Agent 的稳定性；
- 记忆让 Agent 跨步骤保持状态，评估让轨迹可解释、可回归；
- 成本、延迟、安全是硬约束，必须设预算、权限和审计。

项目有三条交付线：

| 版本 | 文件 | 规模 | 用途 |
|---|---|---|---|
| 技术长文 | `RAG-Agentic技术详解.md` | 1210 行 / 6748 汉字 / 30 表 / 28 代码块 / 20 文献 | 原始深度版，结构最完整 |
| 公众号三篇连载 | `wechat-series/part1–3.md/html` | 7192 汉字 / 26 表 / 24 代码块 / 9 图 / 19 文献 | 移动端发布版，可直接粘贴 |
| 配图 | `wechat-series/images/fig01–09` | 9 张 SVG + 9 张 1500px 2x PNG | 每篇 3 张 |

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：16 章 + 参考文献，覆盖引言、基本概念、适用场景、控制循环、ReAct、计划、多轮检索、反思、记忆、多 Agent、评估、成本、安全、工程实现、误区、趋势、总结。
- 公众号：3 篇连载，每篇 3 张配图，文末有独立参考文献；已做移动端排版，HTML 为内联样式。
- 配图：9 张 SVG 源文件 + 9 张 1500px 宽 2x PNG，已逐张人工检查并修复箭头/DAG/图例问题。
- 代码块：使用 `<section>` + `background-color` + `<br>`，避免微信粘贴丢黑底；真实粘贴测试仍待完成。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：`rag/agentic_rag/` 是新目录，尚未提交；不要混入无关改动。

## 3. 文件地图

```text
rag/agentic_rag/
├── RAG-Agentic技术详解.md              # 技术长文（唯一长文源稿）
├── HANDOFF.md                           # 人类可读的项目交接
├── CLAUDE.md                            # 本文件
└── wechat-series/
    ├── README.md                        # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html            # 第一篇：什么时候该上 Agent
    ├── part2.md / part2.html            # 第二篇：工具、计划、反思、记忆
    ├── part3.md / part3.html            # 第三篇：评估、成本、安全
    ├── build_wechat.py                  # Markdown → 内联样式 HTML
    ├── make_diagrams.py                 # 生成 9 张 SVG 配图
    ├── render_diagrams.py               # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-one-shot-vs-agentic.svg/.png
        ├── fig02-router.svg/.png
        ├── fig03-agent-loop.svg/.png
        ├── fig04-tool-calling.svg/.png
        ├── fig05-plan-execute.svg/.png
        ├── fig06-reflection.svg/.png
        ├── fig07-eval-trajectory.svg/.png
        ├── fig08-cost-budget.svg/.png
        └── fig09-default-agentic-architecture.svg/.png
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–3.html`
- `wechat-series/images/fig01–09.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`RAG-Agentic技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part3.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat-series/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：流水线是固定的，循环由观察驱动。*`，构建器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`，构建器才会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# Agentic RAG（一）…` 到 `# Agentic RAG（三）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十六、…`；子节为 `## x.y`。
- **发布元数据**：`wechat-series/README.md` 维护发布顺序、封面文案、配图清单和排版约束。

## 5. 常用命令

```bash
cd rag/agentic_rag/wechat-series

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
cd rag/agentic_rag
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
part1.md: 2395 汉字 / 9 表 / 7 代码块 / 3 图 / 5 文献
part2.md: 2402 汉字 / 10 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 2395 汉字 / 7 表 / 7 代码块 / 3 图 / 6 文献
合计：7192 汉字 / 26 表 / 24 代码块 / 9 图 / 19 文献
```

### 5.2 430px 手机宽度检查

```bash
cd rag/agentic_rag/wechat-series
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

期望值：每篇 3 张图，`naturalWidth=1500`；表格无溢出；`links=0`、`classes=0`；`bodyScroll=430`；`h1=1`；`pre=0`、`code=0`；深色代码块数量为 7 / 10 / 7。

## 6. 修改指南

### 6.1 改长文

1. 只改 `RAG-Agentic技术详解.md`；
2. 保持十六章结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点或数字，同步检查公众号三篇是否需要更新；
5. 成本、延迟和基准数字必须保留“示例/估算”口径，不要写成实测结论。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 在 `wechat-series/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 `make_diagrams.py` 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `make_diagrams.py`，重新生成 SVG；不要直接改 PNG；
2. 在 `wechat-series/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框、DAG 箭头是否悬空；
4. 运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 9 张 SVG；如果手改了某张 SVG，跳过它。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。
- 图内最小字号目前是 11px；不要再往图里塞长句，优先减少文字。
- 画布固定 750px 宽，PNG 是 1500px 宽（2x），手机显示约 390px。
- 箭头不要穿过文本框；需要跨行时用折线，端点落在目标框边缘或中心。
- DAG 图的分支箭头要从父节点边缘出发，不要画成悬空竖线。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：5 / 8 / 6，共 19；长文 20。

### 6.5 改标题与封面文案

- 公众号标题格式：`Agentic RAG（一）：…`、`Agentic RAG（二）：…`、`Agentic RAG（三）：…`；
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
- [ ] HTML 中 `pre = 0`、`code = 0`，深色代码块数量为 7 / 10 / 7；
- [ ] 标题无 `<br>`；
- [ ] 术语一致：Agent、工具、轨迹、路由、计划、反思、停止条件、工作记忆、情景记忆、语义记忆、ReAct；
- [ ] 数字口径一致：最大步数、最大工具调用、预算等是示例，不要写成硬性结论；
- [ ] 图注编号与 `README.md` 配图清单一致；
- [ ] 截图检查每张 PNG，无文字重叠、文本溢出、箭头压框、DAG 悬空箭头。

当前基线：

```text
长文：1210 行 / 6748 汉字 / 30 表 / 28 代码块 / 20 文献
连载：7192 汉字 / 26 表 / 24 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```

## 9. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **代码块背景仍有不确定性**：如果微信连 `<section>` 的 `background-color` 也过滤，最后的兜底是把代码块渲染成图片，或改用公众号原生代码块。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `images/` 下的 PNG。
4. **没有封面图**：三篇都缺封面，发布前需要补。
5. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
6. **统计数字待维护**：改正文后要同步更新 README、HANDOFF、CLAUDE 的字数、表数、图数和文献数。
7. **成本与延迟是示例**：5–10 倍成本、P95 3s 等是工程估算，不要写成实测结论。
8. **根目录 `rag/CLAUDE.md` 和 `rag/HANDOFF.md` 可能过期**：它们仍按旧路径描述 chunking 项目，而文件已经移到 `rag/chunking/`；需要时可一并更新。
9. **Git 未提交**：`rag/agentic_rag/` 整个目录尚未入库；不要混入无关改动。

## 10. 决策记录

- **为什么拆三篇而不是一篇**：长文约 6700 汉字，单篇公众号阅读压力大；三篇每篇约 2400 汉字，适合手机连载。
- **为什么每篇 3 张图**：一篇约 2400 字配 3 张图，图文比约 1:800；图太多会打断阅读，太少会变成文字墙。
- **为什么代码块用 `<section>` 而不是 `<pre>`**：微信编辑器会剥离 `<pre>` / `<code>` 的背景，导致黑底丢失；`<section>` + `background-color` + `<br>` 是目前更稳的兼容方案。
- **为什么行内代码用 `<span>`**：和代码块同理，避免 `<code>` 标签被编辑器改写。
- **为什么公众号和长文不自动同步**：受众和篇幅不同，自动拆分会产生大量半成品段落；独立改写质量更高，但需要人工维护一致性。
- **为什么图片用 SVG + 2x PNG**：SVG 便于修改，PNG 在公众号中兼容性更好；750px 画布 2x 渲染后为 1500px，手机显示约 390px。
- **为什么先讲“什么时候不该用 Agent”**：Agent 的失败大多来自场景选错；先讲边界，再讲实现，能减少“把所有问题都上 Agent”的冲动。

## 11. 下一步

按优先级：

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补三张封面**：2.35:1，文案用 README 中的三条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 ReAct、Toolformer、Reflexion、Self-RAG、AgentBench 的表述和引用。
5. **提交 Git**：先提交 `rag/agentic_rag/` 正文与脚本，再提交 HTML、PNG 和项目文档。
6. **可选第五篇**：第三篇结尾埋了“Agent 记忆与多轮会话”的钩子；下一篇可以讲跨会话记忆、用户偏好、遗忘策略和隐私。
7. **整理根目录索引**：把 `chunking`、`retrieval`、`generate`、`agentic_rag` 四个子项目加入根目录索引。
