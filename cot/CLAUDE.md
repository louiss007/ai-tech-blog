# CLAUDE.md — 思维链训练与推理技术博客

本文件是后续 Claude Code 会话的工作指南。人类可读的项目交接见 `HANDOFF.md`。开始修改前，先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《思维链训练与推理详解：大语言模型如何学会分步思考》**。面向有 LLM、机器学习、Prompt Engineering、模型训练或推理系统基础的工程师，要求技术细节充分、有工程视角、避免营销式表达。

文章的核心论点：

- CoT 不是万能解法，而是用 token、延迟和工程复杂度换准确率；
- CoT 同时是 Prompt 方法、训练数据格式和推理时计算策略；
- 高质量推理数据和可靠验证器，比方法名字更重要；
- 生产系统要区分内部 reasoning trace 和用户可见解释；
- 企业落地要同时看准确率、成本、延迟、安全和可审计性。

项目有两条内容线：

1. **主稿**：一篇 2.4 万汉字的技术长文，15 章，适合博客/专栏/内部培训；
2. **公众号连载**：4 篇，每篇约 2000 汉字，适合手机阅读和公众号发布。

两条线是“同源但独立”的关系：公众号版是主稿的压缩重写，不是机械拆分。改主稿不会自动同步到公众号，反之亦然。

## 2. 当前状态

**主稿与公众号版均已完成，处于「待终审 / 待提交 / 待发布」阶段。**

- 主稿：1657 行，24515 汉字，17 个表格，10 个代码块，31 条参考文献，15 章。
- 主稿状态：已提交在 `e7decfd 思维链初版完成`。
- 公众号：4 篇，合计 8029 汉字，14 个表格，30 条参考文献，4 张配图，4 个 HTML。
- 公众号状态：文件在 `wechat-series/`，尚未提交。
- 验证：表格列数、代码围栏、390px 移动端溢出、HTML 内联样式、配图渲染均已检查；未在公众号编辑器实测。
- Git：当前分支 `dev_blog_20261116`；`cot/wechat-series/` 和 `cot/.DS_Store` 未跟踪。

## 3. 文件地图

```text
cot/
├── 思维链训练与推理详解.md          # 主稿，唯一正文源稿
├── HANDOFF.md                      # 人类可读交接
├── CLAUDE.md                       # 本文件
├── .DS_Store                       # 不要提交
└── wechat-series/
    ├── README.md                   # 公众号发布说明
    ├── part1.md / part1.html       # 上篇
    ├── part2.md / part2.html       # 中篇
    ├── part3.md / part3.html       # 下篇
    ├── part4.md / part4.html       # 终篇
    ├── build_wechat.py             # Markdown → 内联样式 HTML
    ├── render_diagrams.py          # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-direct-vs-cot.svg / .png
        ├── fig02-training-signals.svg / .png
        ├── fig03-inference-strategies.svg / .png
        └── fig04-production-layers.svg / .png
```

## 4. 唯一事实来源

- **主稿正文**：`思维链训练与推理详解.md`。所有长文内容修改只发生在这里。
- **公众号源文件**：`wechat-series/part1.md`–`part4.md`。HTML 是生成物，不要手改。
- **公众号发布说明**：`wechat-series/README.md`。发布顺序、配图清单、粘贴方法以它为准。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成，不要手改 PNG。
- **项目交接**：`HANDOFF.md`。结构或状态有大变化时同步更新。
- **本文件**：工作指南。流程或约束有大变化时同步更新。

重要边界：

- 主稿和公众号版是两条独立内容线。修改共享事实、数字、参考文献时，两边都要手动检查。
- 公众号 HTML 只由 `build_wechat.py` 生成，不要直接编辑 HTML。
- 不要修改 `../llm_agent/`、`../llm_eval/`、`../deep_research/` 下的任何文件；它们是同仓库的其他文章。
- `.DS_Store` 不提交。

## 5. 常用命令

### 5.1 主稿统计

```bash
cd cot
python3 - <<'PY'
import re
from pathlib import Path
p = Path("思维链训练与推理详解.md")
s = p.read_text(encoding="utf-8")
print("行数:", len(s.splitlines()))
print("汉字:", len(re.findall(r"[一-鿿]", s)))
print("表格:", len(re.findall(r"^\| ---", s, re.M)))
print("代码块:", s.count("`" * 3) // 2)
print("参考文献:", len(re.findall(r"^\d+\. ", s.split("# 参考文献")[-1], re.M)))
PY
```

当前基线：1657 行、24515 汉字、17 表格、10 代码块、31 文献。内容大改后数字会变，脚本用于发现异常，不是硬性门槛。

### 5.2 公众号构建

```bash
cd cot/wechat-series
python3 build_wechat.py
python3 render_diagrams.py
```

依赖：

- Python 3
- `pygments`（HTML 代码高亮）
- `playwright` + Chromium（PNG 渲染）

### 5.3 表格列数与代码宽度检查

```bash
cd cot/wechat-series
python3 - <<'PY'
import unicodedata
from pathlib import Path

for md in sorted(Path(".").glob("part*.md")):
    s = md.read_text(encoding="utf-8")
    lines = s.splitlines()
    infence, block, tables = False, [], []
    for line in lines:
        if line.startswith("`" * 3):
            infence = not infence
            continue
        if infence:
            continue
        if line.startswith("|"):
            block.append(line)
        elif block:
            tables.append(block)
            block = []
    if block:
        tables.append(block)
    max_cols = max((max(l.count("|") - 1 for l in t) for t in tables), default=0)

    infence, code, over = False, [], []
    for line in lines:
        if line.startswith("`" * 3):
            if infence:
                for cl in code:
                    w = sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in cl)
                    if w > 42:
                        over.append((w, cl))
                code = []
            infence = not infence
            continue
        if infence:
            code.append(line)
    print(md.name, "表格:", len(tables), "最大列:", max_cols, "超宽代码:", len(over))
PY
```

基线：4 / 3 / 2 / 5 个表格，最大列数均为 3，超宽代码行均为 0。

### 5.4 移动端溢出检查

```bash
cd cot/wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

base = Path(".").resolve()
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 900})
    for name in ["part1", "part2", "part3", "part4"]:
        page.goto((base / f"{name}.html").as_uri(), wait_until="load")
        res = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('pre, table').forEach((el, i) => {
            if (el.scrollWidth > el.clientWidth + 1) {
              out.push([el.tagName, i, el.scrollWidth, el.clientWidth]);
            }
          });
          return out;
        }""")
        print(name, "overflow:", res or "none")
    browser.close()
PY
```

基线：四篇均为 `none`。

## 6. 修改指南

### 6.1 改主稿

1. 只改 `思维链训练与推理详解.md`；
2. 保持 15 章结构与中文编号；新增章用 `# 十六、……`，并检查第十五章总结是否仍能覆盖全文；
3. 保持术语一致（见第 7 节）；
4. 改完运行 5.1 的统计脚本，确认章节、表格、代码围栏和参考文献没有坏；
5. 如果改动涉及数字或结论，检查公众号版是否有同样的表述需要同步；
6. 如果新增参考文献，只写真实存在的论文/文档，保留作者、标题、会议或 arXiv 编号。

### 6.2 改公众号 Markdown

1. 只改 `wechat-series/part*.md`，不要改 HTML；
2. 表格最多 3 列；超过 3 列就拆表或改成列表；
3. 代码行宽控制在 42 个显示宽度以内（中文按 2 宽计算，390px 下更安全）；
4. 段落 2–5 行，避免手机上的文字墙；
5. 不加外链；参考文献只写作者、标题、会议/arXiv；
6. 纯斜体段落只用于图注和文末 CTA；
7. 图片用相对路径 `images/figNN-xxx.png`，图注格式 `*图 N：一句话说明。*`；
8. 保持 `## 0X |` 的节编号和每篇的开头/结尾承接语；
9. 改完运行 5.2 构建、5.3 检查、5.4 溢出检查。

### 6.3 重新生成 HTML

```bash
cd cot/wechat-series
python3 build_wechat.py
```

脚本只读取 `part1.md`–`part4.md`，生成同名 HTML。要改样式，改脚本里的 `S_*` 常量，然后重新构建；这会同时影响四篇。

`build_wechat.py` 只支持一个很小的 Markdown 子集：

- 支持：H1–H4、段落、引用块、无序/有序列表、1–3 列表格、围栏代码、图片、水平线、加粗、斜体、行内代码；
- 不支持：4 列及以上表格、嵌套列表、脚注、HTML 块、链接、任务列表、复杂表格合并。

新增内容不要使用不支持的特性，否则会退化成普通段落或丢样式。

### 6.4 改配图

1. 只改 `wechat-series/images/*.svg`，不要改 PNG；
2. SVG 根元素必须是 `<svg ... width="750" height="H" viewBox="0 0 750 H">`，`render_diagrams.py` 靠这个读尺寸；
3. 运行 `python3 render_diagrams.py`，确认输出 `1500×2H`；
4. 用 Read 工具查看 PNG，检查文字重叠、文本溢出、箭头压字；
5. 如果新增/替换图片，更新正文图片引用、图注编号、`wechat-series/README.md` 的配图清单和 `HANDOFF.md` 的配图表；
6. 主稿目前没有配图；如果要把公众号图回填到主稿，需要新增图号并检查正文引用。

### 6.5 新增章节或连载

- **主稿新增章节**：用中文编号 `# 十六、……`；更新第十五章总结、参考文献、`HANDOFF.md` 的章节表。
- **公众号新增一篇**：新建 `part5.md`，在 `build_wechat.py` 的 `PARTS` 列表中加入 `"part5"`，更新 `wechat-series/README.md` 的发布顺序、配图清单、文献数量，更新 `HANDOFF.md` 的交付物和待办。
- **公众号拆分为更多篇**：不要只改文件数量；同步检查每篇的开头承接语、结尾过渡语、参考文献分布和系列标题。
- **合并为单篇**：保留主稿作为完整版；单篇版另建文件，不要覆盖四篇连载。

### 6.6 参考文献

- 只写真实存在的论文、文档或标准；保留作者、标题、会议/期刊或 arXiv 编号。
- 公众号版不写外链；主稿也不依赖链接，arXiv 编号足够定位。
- 新增前先核实作者、标题、年份和编号；不确定就不要写。
- 当前主稿 31 条，公众号 7 / 8 / 7 / 8 条。改动后同步更新 `HANDOFF.md` 和 `README.md` 的计数。
- 注意：部分文献是延伸阅读，正文没有逐条内联引用；不要把“参考文献里有”说成“正文严格引用了”。

## 7. 写作规范

### 7.1 风格

- 中文技术博客，先给结论，再讲机制，再给工程做法和失败模式；
- 每个核心概念尽量覆盖：职责、常见实现、工程挑战、与其他概念的关系；
- 允许明确说“这是工程经验”或“这是示意值”，不要伪装成实测结论；
- 不用“赋能、颠覆、革命性、最强、万能”等营销词；
- 长段落拆短；主稿可以用较长段落，公众号必须短；
- 技术判断要有边界，避免把有条件的结论写成绝对结论。

### 7.2 术语

保持全文一致：

| 术语 | 用法 |
|---|---|
| CoT / 思维链 | 首次出现写“思维链（Chain-of-Thought，CoT）”，后文用 CoT |
| Reasoning Trace | 保留英文 Trace，不翻译成“追踪” |
| Rationale | 保留英文，或写“推理依据” |
| Verifier | 验证器，首次可括注英文 |
| RLVR | 保留缩写，首次写“可验证奖励强化学习（RLVR）” |
| PRM | 过程奖励模型，首次括注 |
| SFT | 监督微调，首次括注 |
| RFT | 拒绝采样微调，首次括注 |
| Hidden CoT | 内部推理 / 隐式 CoT，按上下文选择 |
| Agent | 不翻译；“智能体”只在必要处括注 |

### 7.3 事实与假设

- 数字一律标“示意”或“量级”，不写成 benchmark；引用论文数字时标“论文报告值”。
- 产品相关表述（OpenAI o1、Anthropic extended thinking 等）会过时，发布前以官方文档为准。
- 安全能力不承诺“绝对防护”；Prompt Injection 没有完美解，文中给的是分层防御和权限兜底。
- 没有来源的推断要写明是推断；不要把工程经验写成论文结论。
- 对 CoT 忠实性、可解释性、RLVR 能力边界等开放问题，保留“仍有争议/仍是开放问题”的表述。

### 7.4 代码

- 主稿伪代码保持 Python 风格，突出控制流，不追求可直接运行。
- 公众号代码块要压缩到 42 个显示宽度以内，保留缩进；必要时用 2 空格缩进。
- 如果新增真实可运行代码，单独标注依赖与版本，并说明与伪代码的区别。
- 代码里的中文注释要短，避免撑宽代码块。

## 8. 公众号排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **代码行宽 ≤42 个显示宽度**：中文按 2 宽计算；不要依赖 50 的上限。
- **段落 2–5 行**：避免文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注和文末 CTA。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **图片用本地相对路径**：粘贴到公众号后通常需要手动上传。
- **标题层级**：每篇一个 H1，节标题用 `## 0X | ……`；不要用 H4 以下层级。
- **系列感**：每篇开头有一句话承接上一篇，结尾有一句话引出下一篇。

## 9. 配图规范

### 9.1 画布与输出

- 画布宽固定 **750px**，高度按内容定；
- 通过 `render_diagrams.py` 输出 **2x PNG**，宽 1500px；
- 背景纯白 `#ffffff`；
- 字体统一：`PingFang SC, Hiragino Sans GB, Microsoft YaHei, sans-serif`；
- 可在根节点用一个 `<g font-family="...">` 包住所有文本。

### 9.2 字号与层级

| 层级 | 字号 | 颜色 |
|---|---|---|
| 主标题 | 24，bold | `#0f172a` |
| 副标题 | 13 | `#64748b` |
| 卡片标题 | 15–18，bold | `#0f172a` / 主题色 |
| 正文标签 | 12–13 | `#334155` / `#475569` |
| 注释 / 次要说明 | 11–12 | `#64748b` |

### 9.3 配色

| 用途 | 色值 |
|---|---|
| 深色主块 / 标题 | `#0f172a` |
| 主流程蓝 | `#2563eb`，浅底 `#eff6ff`，边框 `#bfdbfe` |
| 能力 / 结果青 | `#0f766e`，浅底 `#f0fdfa`，边框 `#99f6e4` |
| 反馈 / 警示橙 | `#d97706`，浅底 `#fffbeb`，边框 `#fcd34d` |
| 协作紫 | `#7c3aed`，浅底 `#f5f3ff`，边框 `#c4b5fd` |
| 风险红 | `#dc2626`，浅底 `#fef2f2`，边框 `#fca5a5` |
| 中性灰 | 文字 `#64748b`，底 `#f8fafc`，边框 `#e2e8f0` |

### 9.4 连线与形状

- 主流程：实线，`stroke-width` 1.6–2，灰色或主题色箭头；
- 箭头 marker 尺寸 8，`refX` 6，避免压住框线；
- 圆角：小卡片 7–10，大卡片 12–14，胶囊 15–24；
- 一屏内不要超过 3 种强调色；
- 文本位置是绝对坐标，改布局时所有相关 `y` 值要一起改。

### 9.5 图注与命名

- 文件名 `figNN-slug.svg`，与正文顺序一致；
- 图注格式固定为 `*图 N：一句话说明。*`；
- 图注放在图片下一行，前后各空一行；
- 图注不重复正文原句，只补充“这张图在说什么”。

## 10. 验证清单

每次改完内容或图，至少检查：

1. 5.1 主稿统计：15 章、17 表格、10 代码块、31 文献，汉字数仍 ≥24000；
2. 主稿表格列数一致性通过，代码围栏为偶数；
3. 5.3 公众号检查：表格 ≤3 列，代码行 ≤42 显示宽度；
4. 5.4 移动端检查：四篇 `overflow` 均为 `none`；
5. 5.2 构建无报错，4 个 HTML 都生成；
6. HTML 无 `<style>`、无外链、表格数量与 Markdown 一致；
7. 4 张 PNG 存在且宽度 1500px；逐张查看无文字重叠/溢出；
8. 公众号文内没有外链，参考文献数量为 7 / 8 / 7 / 8；
9. 主稿和公众号的共享事实、数字、结论没有互相矛盾；
10. 没有把“示意值”写成实测 benchmark，没有把“可能”写成“必然”；
11. 结构或状态变化后，`HANDOFF.md` 和 `wechat-series/README.md` 的计数同步更新。

## 11. 待办与下一步

完整清单见 `HANDOFF.md` 第 7 节。摘要：

**P0**

- 终审主稿第一、四、五、八、九章（技术风险最高）；
- 终审公众号四篇，重点检查压缩后是否丢失限定条件；
- 决定发布形态：四篇连载或单篇精简版；
- 公众号后台实际粘贴、手机预览、手动上传图片；
- 确认后提交 `wechat-series/`，不要提交 `.DS_Store`；
- 封面图/头图。

**P1**

- 把 4 张配图回填到主稿，或为主稿单独做架构图；
- 增加可运行代码示例、数据 schema 模板、评估集模板；
- 主稿加目录/导航；公众号加“上一篇/下一篇”；
- 根 `README.md` 增加文章索引；
- 核对参考文献与正文对应关系；
- 检查产品相关表述是否过时。

**P2**

- `.gitignore` 忽略 `.DS_Store`；
- 增加构建检查，避免坏表格、缺图、代码超宽；
- 维护一份“事实与数字清单”，减少主稿和公众号不同步；
- 评估是否需要英文摘要或英文版。

## 12. 已知限制

- **数字为示意值**，不是实测 benchmark；不要在后文中当基准引用。
- **参考文献是延伸阅读**，不是逐条内联引用；部分文献只出现在文末。
- **公众号版是压缩重写**，不是主稿的机械拆分；完整推导以主稿为准。
- **图片是 750px 设计稿**，手机上关键文字约 9–12px；更小屏幕需要重排。
- **HTML 只支持 Markdown 子集**；4 列表格、嵌套列表、脚注、链接都会退化。
- **未在公众号编辑器实测**；只做了浏览器 390px 预览。
- **产品表述可能过时**；发布前查官方文档。
- **主稿没有配图**；4 张图只在公众号版中使用。
- **脚本来自 `llm_eval/wechat-series`**；修改时注意不要破坏其他项目。

## 13. 与其他项目的关系

- `../llm_agent/`：Agent 技术长文，有自己的 CLAUDE.md/HANDOFF.md。
- `../llm_eval/`：评估体系长文，有 4 篇公众号连载；本项目的 `build_wechat.py` 和 `render_diagrams.py` 复用了它的脚本。
- `../deep_research/`：研究型 Agent 长文，有自己的公众号构建链路。
- 三个项目写作风格一致：中文、工程视角、先结论后机制、拒绝营销表达。
- 不要修改其他项目目录；如果要统一入口，只在根 `README.md` 增加索引。

## 14. 交接

- 接手第一步：读 `HANDOFF.md` 第 1–5 节，再读本文件第 4 节。
- 结构性修改后：同步更新 `HANDOFF.md` 的交付物、章节表、配图表和待办。
- 发布相关修改后：同步更新 `wechat-series/README.md` 的发布顺序、配图清单和检查清单。
- 不要在未确认的情况下 commit 或 push；当前分支是 `dev_blog_20261116`，主分支是 `master`。
