# CLAUDE.md — AgentOps 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《AgentOps 技术详解：大语言模型 Agent 的可观测、评估、治理与生产化实践》**。面向有 LLM、AI Agent、后端开发、MLOps、DevOps 或平台工程基础的技术读者，要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- Agent 从 Demo 到生产，难点主要不是模型能力，而是可观测、可评估、可治理、可回滚；
- AgentOps 是覆盖 Trace、评估、权限、成本、版本和 CI/CD 门禁的工程体系，不是一块监控大屏；
- Agent 的路径由模型动态决定，普通日志和接口监控无法还原“为什么这么做、哪一步错了”；
- 生产落地顺序是：先看见，再评价，最后才放开权限；
- Prompt Injection 没有完美解，安全靠分层防御、最小权限、人工审批和审计兜底；
- 工具、框架、协议和云服务只作技术路径示例；数字为量级示意，不是实测基准。

项目有两条交付线：

| 版本 | 文件 | 规模 | 用途 |
| --- | --- | --- | --- |
| 技术长文 | `AgentOps技术详解.md` | 2136 行 / 30366 汉字 / 30 表 / 7 代码块 / 14 文献 / 0 图 | 原始深度版，结构最完整 |
| 公众号连载 | `wechat-series/part1–4.md/html` | 9241 汉字 / 17 表 / 4 代码块 / 8 图 / 32 文献 | 移动端发布版，可直接粘贴 |

## 2. 当前状态

**内容与构建已完成，处于「待终审 / 待封面 / 待真实公众号粘贴测试 / 待首次提交」阶段。**

- 长文：16 章，覆盖引言、定义、核心问题、能力地图、可观测性、评估、调试、安全、成本、平台架构、CI/CD、伪代码、指标、误区、趋势、总结。
- 公众号：4 篇连载，每篇约 1900–2700 汉字，每篇 2 张配图、8 条文献；HTML 为内联样式。
- 配图：8 张 SVG 源文件 + 8 张 1500px 宽 2x PNG，已逐张检查文字重叠与溢出。
- 验证：430px 视口下无横向溢出；HTML 无外链、无 `<style>`、无 class；图片 `naturalWidth` 均为 1500。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：分支 `dev_blog_20261116`，最新提交 `86dabb7`；`agentops/` 目录整体未跟踪，尚未提交。

## 3. 文件地图

```text
agentops/
├── AgentOps技术详解.md                  # 技术长文（唯一长文源稿）
├── HANDOFF.md                           # 人类可读的项目交接
├── CLAUDE.md                            # 本文件
└── wechat-series/
    ├── README.md                        # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html            # 上篇：Demo 与生产、六个难点、定义
    ├── part2.md / part2.html            # 中篇：Trace、事件、排障、失败回流
    ├── part3.md / part3.html            # 下篇：评估、Judge、安全、成本
    ├── part4.md / part4.html            # 终篇：架构、门禁、版本、误区、路线
    ├── build_wechat.py                  # Markdown → 内联样式 HTML
    ├── make_diagrams.py                 # 生成 8 张 SVG 配图
    ├── render_diagrams.py               # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-demo-vs-prod.svg/.png      # 上篇：Demo 与生产
        ├── fig02-agent-loop.svg/.png        # 上篇：执行闭环
        ├── fig03-trace-tree.svg/.png        # 中篇：Trace 树
        ├── fig04-debug-tree.svg/.png        # 中篇：故障排查树
        ├── fig05-eval-layers.svg/.png       # 下篇：评估四层
        ├── fig06-security-layers.svg/.png   # 下篇：安全分层
        ├── fig07-platform.svg/.png          # 终篇：平台架构
        └── fig08-roadmap.svg/.png           # 终篇：落地路线
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–4.html`
- `wechat-series/images/fig01–08.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`AgentOps技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part4.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`make_diagrams.py` 会重新生成 8 张 SVG。如果手改了某张 SVG，不要再运行它，否则会被覆盖。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：Demo 关心能不能做出来，生产关心失败时会发生什么。*`，渲染器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；渲染器会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# AgentOps 技术详解（一）…` 到 `# AgentOps 技术详解（四）…`，章节用 `## 01 | …` 编号。
- **标题换行**：标题保持单行，不要写 `<br>` 或 `{{br}}`；让微信宽度自然换行。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十六、…`；子节为 `## x.y`。

## 5. 常用命令

```bash
cd agentops/wechat-series

# 修改 partX.md 后重新生成 HTML
python3 build_wechat.py

# 修改 make_diagrams.py 后重新生成 8 张 SVG + PNG
python3 make_diagrams.py
python3 render_diagrams.py

# 只改某张 SVG 时，不要跑 make_diagrams.py；直接渲染全部 PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

统计脚本：

```bash
cd agentops
python3 - <<'PY'
import re
from pathlib import Path

files = ["AgentOps技术详解.md"] + [
    f"wechat-series/part{i}.md" for i in range(1, 5)
]
for f in files:
    s = Path(f).read_text(encoding="utf-8")
    print(f, "| 汉字", len(re.findall(r"[一-鿿]", s)),
          "| 表", sum(1 for l in s.splitlines() if l.startswith("| ---")),
          "| 代码块", s.count(chr(96) * 3) // 2,
          "| 图", sum(1 for l in s.splitlines() if l.startswith("![")))
PY
```

当前基线：

- 长文：2136 行 / 30366 汉字 / 30 表 / 7 代码块 / 0 图 / 14 文献；
- 公众号：9241 汉字 / 17 表 / 4 代码块 / 8 图 / 32 文献；
- 分篇：1926 / 2187 / 2736 / 2392 汉字。

430px 检查：

```bash
cd agentops/wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 430, "height": 900})
    for f in sorted(Path(".").glob("part*.html")):
        page.goto(f.resolve().as_uri())
        page.wait_for_timeout(200)
        info = page.evaluate("""() => ({
          body: document.body.scrollWidth,
          doc: document.documentElement.scrollWidth,
          imgs: [...document.images].map(i => i.naturalWidth),
          links: document.links.length,
          overflow: [...document.querySelectorAll('*')]
            .filter(el => el.getBoundingClientRect().right > 431).length
        })""")
        print(f.name, info)
    b.close()
PY
```

期望：`body` 与 `doc` 均为 430；`imgs` 全为 1500；`links` 为 0；`overflow` 为 0。

## 6. 修改指南

### 6.1 改长文

1. 只改 `AgentOps技术详解.md`；
2. 保持十六章结构与术语一致（见第 7 节）；
3. 改完运行第 5 节统计脚本，确认表格、代码围栏、章节编号没有坏；
4. 如果改动影响公众号核心观点，手动同步 `part1–4.md`，不要从长文自动切分；
5. 如果新增文献，只写真实存在的论文、标准或报告。

### 6.2 改公众号正文

1. 只改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 保持每篇 1 个一级标题、章节 `## 01 | …` 连续；
3. 表格最多 3 列；代码行宽 ≤50 个 ASCII 字符；段落 2–5 行；
4. 标题保持单行，不要写 `<br>` 或 `{{br}}`；
5. 改完运行 `python3 build_wechat.py`；
6. 用 430px 视口检查表格、代码块、图片和参考文献；
7. 如果字数、表数、图数或文献数变化，同步更新 `wechat-series/README.md` 与 `HANDOFF.md` 的基线数字。

### 6.3 改配图

**方式 A：改 `make_diagrams.py`（推荐，批量）**

1. 修改对应 `figNN()` 函数；
2. 运行 `python3 make_diagrams.py` 重新生成全部 SVG；
3. 运行 `python3 render_diagrams.py` 生成 2x PNG；
4. 用 Read 工具查看 PNG，检查文字重叠、文本溢出、箭头压框；
5. 确认无误后运行 `python3 build_wechat.py`。

**方式 B：直接改某张 SVG**

1. 改 `images/figNN-xxx.svg`；
2. **不要运行 `make_diagrams.py`**，它会覆盖手工修改；
3. 运行 `python3 render_diagrams.py`；
4. 查看 PNG；SVG 中文本是绝对坐标，改布局时相关 `x/y` 要一起改。

### 6.4 新增或调整公众号篇目

当前固定四篇，`build_wechat.py` 的 `PARTS = ["part1", "part2", "part3", "part4"]`。

如果确实要拆成五篇或合并：

1. 先决定切分点，写成显式常量，不要让脚本猜；
2. 修改 `PARTS`；
3. 同步 `README.md` 的发布顺序、配图清单、文献数量；
4. 同步 `HANDOFF.md` 的交付物清单与基线；
5. 检查每篇结尾的“下一篇”文案。

### 6.5 新增文献

- 公众号每篇文末 `## 参考文献`，当前每篇 8 条；
- 只写真实存在的论文、标准、报告；预印本保留 arXiv 编号；
- 公众号不要加超链接，只保留作者、标题、会议/期刊或 arXiv 编号；
- 新增后运行构建，确认文献列表仍然是 14px 小字样式；
- 如果不确定条目是否真实，先核实再写，不要编造。

## 7. 写作规范

### 7.1 风格

- 中文技术博客，先给结论，再讲机制，再给工程做法和失败模式；
- 每个核心概念尽量覆盖：职责、常见实现、工程挑战、与其他模块的关系；
- 允许明确说“这是工程经验”或“这是示意值”，不要伪装成实测结论；
- 不用“赋能、颠覆、革命性、最强”等营销词；
- 长段落拆短，表格用于对比，代码块用于可执行逻辑。

### 7.2 术语

保持全文一致：

| 术语 | 用法 |
| --- | --- |
| Agent | 不翻译；“智能体”只在必要处括注 |
| Trace / Span / Event | 不翻译，首字母大写 |
| Observation | 观察结果，不写“观测值” |
| Reflection | 反思 / 反思校验 |
| Policy Engine | 策略引擎，首次出现可括注英文 |
| Human-in-the-loop | 人工审批 / 人类监督，按语境使用 |
| Gate | 门禁，不写“卡点”混用 |
| Judge | LLM-as-a-Judge，首次出现写全，后文可简称 Judge |
| Release Manifest | 发布清单 / 版本清单，首次出现可括注英文 |
| Kill Switch | 不翻译，保持英文 |

### 7.3 事实与假设

- 数字一律标“示意”或“量级”，不写成 benchmark；
- 框架与工具对比只讲能力层面，不绑定版本 API；
- 涉及安全能力时，明确边界，不承诺“绝对防护”；
- 涉及合规时，明确“不构成法律意见”；
- 引用外部事实时给来源；没有来源的推断要写明是推断。

### 7.4 代码

- 长文主稿伪代码保持 Python 风格，突出控制流，不追求可直接运行；
- 公众号代码只保留最关键的控制流，行宽 ≤50 个 ASCII 字符；
- 代码块内不要放超长 URL、密钥、真实内部数据；
- 新增真实代码时，单独标注依赖与版本，并说明与伪代码的区别。

## 8. 公众号排版规范

- **表格最多 3 列**：4 列在手机上会挤；单元格文字尽量 ≤12 字。
- **代码行宽 ≤50 个 ASCII 字符**：中文行控制在 30 字以内；当前最大 45。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离；文献只写标题和 arXiv 编号。
- **标题单行**：不要写 `<br>` 或 `{{br}}`；让微信宽度自然换行。构建后检查 375/430px 预览，如果第三行只剩 1–2 个字，优先缩短副标题或调整措辞。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **配图使用本地相对路径**：Markdown 中写 `images/figNN-xxx.png`；粘贴到公众号后，如果图片没有自动带入，需要手动上传 PNG。
- **构建器限制**：只支持标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线；不支持嵌套列表和原始 HTML。

## 9. 配图规范

### 9.1 画布与输出

- 画布宽固定 **750px**，高度按内容定；
- 通过 `render_diagrams.py` 输出 **2x PNG**，宽度 1500px；
- 背景纯白 `#ffffff`；
- 字体统一：`'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif`；
- 可在根节点用一个 `<g font-family="...">` 包住所有文本。

### 9.2 字号与层级

| 层级 | 字号 | 颜色 |
| --- | --- | --- |
| 主标题 | 26–28，bold | `#0f172a` |
| 副标题 | 14–15 | `#64748b` |
| 模块标题 | 14–18，bold | `#0f172a` / 深色 |
| 正文标签 | 13–15 | `#334155` / `#475569` |
| 注释 / 次要说明 | 12–14 | `#64748b` / `#94a3b8` |

注意：750px 画布在手机上会缩到约 390px，图内辅助文字仍偏小。关键信息不要小于 13px，正文标签尽量 14px 以上；如果继续加内容，优先减少文字而不是缩小字号。

### 9.3 配色

| 用途 | 色值 |
| --- | --- |
| 深色主块 / 标题 | `#0f172a` |
| 主流程蓝 | `#2563eb`，浅底 `#eff6ff`，边框 `#bfdbfe` |
| 能力 / 结果青 | `#0f766e`，浅底 `#f0fdfa`，边框 `#99f6e4` |
| 反馈 / 警示橙 | `#d97706`，浅底 `#fffbeb`，边框 `#fcd34d` |
| 协作紫 | `#7c3aed`，浅底 `#f5f3ff`，边框 `#c4b5fd` |
| 风险红 | `#dc2626`，浅底 `#fef2f2`，边框 `#fca5a5` |
| 中性灰 | 文字 `#64748b`，底 `#f8fafc`，边框 `#e2e8f0` |

### 9.4 图注与命名

- 文件名 `figNN-slug.svg`，与正文顺序一致；
- 图注格式固定为 `*图 N：一句话说明。*`；
- 图注放在图片下一行，前后各空一行；
- 图注不重复正文原句，只补充“这张图在说什么”；
- 一屏内不要超过 3 种强调色，否则层级会乱。

## 10. 验证清单

每次改完内容或图，至少检查：

1. `python3 build_wechat.py` 无报错，四个 HTML 均生成；
2. 统计脚本：长文与四篇公众号的字数、表数、代码块、图片数符合预期；
3. 表格列数 ≤3，代码行宽 ≤50；
4. 图片引用路径与文件名大小写一致，无缺失；
5. `partX.html` 无 `<style>`、无 `class=`、无 `http://` / `https://`；
6. 430px 视口 `bodyScroll` 与 `docScroll` 均为 430，`overflow` 为 0；
7. 8 张 PNG 逐张查看：无文字重叠、无文本溢出框、箭头不压字；
8. 每篇 1 个一级标题，章节 `## 01 | …` 连续；
9. 每篇文末 8 条文献，编号连续；
10. 标题没有强制 `<br>` / `{{br}}`，手机预览不出现第三行只剩 1–2 个字。

## 11. 待办与下一步

完整清单见 `HANDOFF.md` 第 8 节，摘要：

**P0**

- 终审长文与四篇公众号；
- 真实公众号编辑器粘贴测试；
- 制作封面图；
- 清理 `.DS_Store`，首次提交 `agentops/`。

**P1**

- 给长文补 2–3 张架构图（可复用 `fig03`、`fig07` 或新画）；
- 根 `README.md` 增加文章索引；
- 核对 NIST AI RMF、ISO/IEC 42001、EU AI Act 的版本与表述；
- 评估终篇是否需要拆分。

**P2**

- 提升配图手机可读性（减少图内文字或增大字号）；
- 把 430px 检查、表格列数、代码行宽、缺失图片检查固化成 `check_wechat.py`；
- 记录发布时间、封面、阅读数据与反馈。

## 12. 已知限制

- **数字为示意值**，不是实测；不要在后文把它们当基准引用。
- **工具与框架仅示例**，不绑定版本 API；具体写法以官方文档为准。
- **Prompt Injection 无完美解**：文中给的是分层防御与权限兜底，不要改写成“可完全防护”。
- **合规不是法律意见**：NIST AI RMF、ISO/IEC 42001、EU AI Act 只作工程治理背景。
- **公众号未做真实粘贴测试**：430px 本地预览通过，但公众号编辑器可能改变表格、代码块和图片行为。
- **配图文字偏小**：关键标题可读，辅助文字需要点击放大。
- **长文与公众号会分叉**：公众号是独立压缩改写；核心观点变化时需手动同步四篇。
- **HTML 与 PNG 是生成物**：不要直接编辑 `partX.html` 和 `images/*.png`。
- **尚未提交**：`agentops/` 在 `dev_blog_20261116` 分支上未跟踪。

## 13. 与其他项目的关系

- 同仓库还有 `cot/`、`rlvr/`、`rsi/`、`deep_research/`、`llm_agent/` 等技术博客项目，写作风格一致：中文、工程视角、先结论后机制、拒绝营销表达。
- 公众号构建链路借鉴 `rlvr/wechat-series/`：Markdown 源稿 → `build_wechat.py` 生成内联样式 HTML；SVG → 2x PNG 用 Playwright。
- `build_wechat.py` 是复制件，后续各项目独立演进；不要修改其他项目目录。
- 根 `README.md` 目前尚未做文章索引，可在 P1 中统一补充。
