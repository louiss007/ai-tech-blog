# HANDOFF — Agentic RAG 技术博客

## 1. 项目是什么

这是 RAG 技术博客系列的第四部，前三部分别是 `rag/chunking/`（分块）、`rag/retrieval/`（检索）和 `rag/generate/`（生成与评估）。主题是 **《Agentic RAG 技术详解：多轮检索、工具调用、计划执行与记忆》**。

核心论点：

- Agentic RAG 不是“更复杂的 RAG”，而是用控制循环处理一次性检索解决不了的问题；
- 判断要不要上 Agent 的核心标准是“下一步是否依赖观察”，而不是“问题看起来复杂”；
- 控制循环的每个环节——路由、计划、执行、观察、反思、停止——都有自己的失败模式；
- 工具是能力边界，工具设计决定 Agent 的稳定性；
- 记忆和评估是两座桥：记忆让 Agent 跨步骤保持状态，评估让轨迹可解释、可回归；
- 成本、延迟、安全是硬约束，必须设预算、权限和审计。

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：16 章 + 20 条参考文献，约 6700 汉字、30 表、28 代码块。
- 公众号：3 篇连载，每篇 3 张配图，文末独立参考文献。
- 配图：9 张 SVG 源文件 + 9 张 1500px 宽 2x PNG，已逐张人工检查并修复箭头/DAG/图例问题。
- HTML：已用 `build_wechat.py` 生成，430px 视口检查通过。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：`rag/agentic_rag/` 是新目录，尚未提交；不要混入无关改动。

## 3. 文件地图

```text
rag/agentic_rag/
├── RAG-Agentic技术详解.md              # 技术长文（唯一长文源稿）
├── HANDOFF.md                           # 本文件
├── CLAUDE.md                            # Claude Code 会话指南
└── wechat-series/
    ├── README.md                        # 发布说明、配图与文献清单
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

- **长文**：`RAG-Agentic技术详解.md`。
- **公众号正文**：`wechat-series/part1.md`–`part3.md`。公众号是独立压缩改写，不是从长文自动拆分。
- **配图源**：`wechat-series/images/*.svg`；PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat-series/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：流水线是固定的，循环由观察驱动。*`。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`。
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
    print(path.name, "汉字", len(re.findall(r"[一-鿿]", s)),
          "表格", tables, "代码块", code, "图", len(imgs),
          "缺图", missing or "无")

for p in sorted(Path("wechat-series").glob("part*.md")):
    stat(p)
PY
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

## 6. 当前基线

```text
长文：1210 行 / 6748 汉字 / 30 表 / 28 代码块 / 20 文献
连载：7192 汉字 / 26 表 / 24 代码块 / 9 图 / 19 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```

分篇：

```text
part1.md: 2395 汉字 / 9 表 / 7 代码块 / 3 图 / 5 文献
part2.md: 2402 汉字 / 10 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 2395 汉字 / 7 表 / 7 代码块 / 3 图 / 6 文献
```

## 7. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写。
2. **代码块背景仍有不确定性**：如果微信过滤 `<section>` 背景，最后的兜底是把代码块渲染成图片。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `images/` 下的 PNG。
4. **没有封面图**：三篇都缺封面，建议 2.35:1，沿用蓝、橙、紫、红四色体系。
5. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
6. **成本数字是示例**：文中“5–10 倍成本”“P95 3s”等是工程估算或示例，不要写成实测结论。
7. **根目录文档可能过期**：`rag/CLAUDE.md` 和 `rag/HANDOFF.md` 仍按旧路径描述 chunking 项目（文件已移到 `rag/chunking/`），需要时可一并更新。
8. **Git 未提交**：`rag/agentic_rag/` 整个目录尚未入库。

## 8. 下一步

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补三张封面**：2.35:1，文案用 README 中的三条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对 ReAct、Toolformer、Reflexion、Self-RAG、AgentBench 的表述和引用。
5. **提交 Git**：先提交 `rag/agentic_rag/` 正文与脚本，再提交 HTML、PNG 和项目文档。
6. **可选第五篇**：第三篇结尾埋了“Agent 记忆与多轮会话”的钩子；下一篇可以讲跨会话记忆、用户偏好、遗忘策略和隐私。
7. **整理根目录索引**：把 `chunking`、`retrieval`、`generate`、`agentic_rag` 四个子项目加入根目录索引。
