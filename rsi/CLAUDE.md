# CLAUDE.md — Recursive Self-Improvement 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《Recursive Self-Improvement 技术详解：AI 如何通过递归反馈实现自我改进》**。面向有 LLM、Agent、机器学习、强化学习或 AI 系统工程基础的技术读者，要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- RSI 不是一个单独算法，而是一类由反馈、评估、优化和再部署组成的闭环系统；
- 当前可落地的主要是弱 RSI：Prompt、RAG、Workflow、工具策略、记忆；
- 真正的难点是可靠评估、风险控制、权限隔离和回滚，不是“生成改进方案”；
- 参数级 RSI 影响面更大，企业应先做非参数层面；
- 评估器、版本、审计、门禁和人工审批是 RSI 成立的前提。

项目有两条交付线：

| 版本 | 文件 | 规模 | 用途 |
| --- | --- | --- | --- |
| 技术长文 | `Recursive-Self-Improvement技术详解.md` | 1872 行 / 26706 汉字 / 36 表 / 12 代码块 / 37 文献 | 原始深度版，结构最完整 |
| 公众号连载 | `wechat-series/part1–7.md/html` | 约 14264 汉字 / 27 表 / 18 代码块 / 14 图 / 73 文献 | 移动端发布版，可直接粘贴 |

## 2. 当前状态

**内容已完成，处于「待终审 / 待封面 / 待真实公众号粘贴测试」阶段。**

- 长文：15 章，覆盖引言、定义、概念区别、基本闭环、落地路径、工程架构、伪代码、指标、风险、治理、Agent、模型训练、场景、趋势、总结。
- 公众号：4 篇正篇 + 3 篇番外，每篇 2 张配图，文末有参考文献；已做移动端排版，HTML 为内联样式。
- 配图：14 张 SVG 源文件 + 14 张 1500px 宽 2x PNG，已逐张检查。
- 参考文献：长文 37 条；公众号 12 / 11 / 8 / 10 / 14 / 8 / 10 条，共 73 条（各篇独立，少量重复）。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：`rsi/` 整个目录尚未提交，处于 untracked 状态；当前分支 `dev_blog_20261116`，主分支 `master`。

## 3. 文件地图

```text
rsi/
├── Recursive-Self-Improvement技术详解.md   # 技术长文（唯一长文源稿）
├── HANDOFF.md                              # 人类可读的项目交接
├── CLAUDE.md                               # 本文件
├── .DS_Store                               # macOS 元数据，不应提交
├── rsi-demo/                               # 番外 II/III 的可运行示例
│   ├── rsi_demo/                           # loop / sandbox / gate / registry
│   ├── workspace/                          # 代码 Agent 的实验台
│   ├── hidden_tests/                       # 不可变隐藏测试
│   └── tests/                              # 门禁与沙箱测试
└── wechat-series/
    ├── README.md                           # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html               # 上篇：为什么、定义、区别、闭环
    ├── part2.md / part2.html               # 中篇：六条路径、九模块架构
    ├── part3.md / part3.html               # 下篇：伪代码、指标、十类风险
    ├── part4.md / part4.html               # 终篇：治理、场景、落地路线
    ├── part5.md / part5.html               # 番外篇 I：RSI 开源生态全景
    ├── part6.md / part6.html               # 番外 II：Prompt 级受控 Loop
    ├── part7.md / part7.html               # 番外 III：代码 Agent 自修改
    ├── build_wechat.py                     # Markdown → 内联样式 HTML
    ├── make_diagrams.py                    # 生成 14 张 SVG 配图
    ├── render_diagrams.py                  # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-rsi-spectrum.svg/.png     # 上篇：四个层级
        ├── fig02-rsi-loop.svg/.png         # 上篇：七步闭环
        ├── fig03-six-paths.svg/.png        # 中篇：六条路径
        ├── fig04-nine-modules.svg/.png     # 中篇：九模块架构
        ├── fig05-controlled-loop.svg/.png  # 下篇：四道闸门
        ├── fig06-metrics-layers.svg/.png   # 下篇：指标分层
        ├── fig07-governance.svg/.png       # 终篇：三道防线
        ├── fig08-roadmap.svg/.png          # 终篇：三阶段路线
        ├── fig09-project-map.svg/.png      # 番外 I：五类项目地图
        ├── fig10-selection-path.svg/.png   # 番外 I：选型路径
        ├── fig11-extraction-loop.svg/.png  # 番外 II：数据与门禁
        ├── fig12-version-trace.svg/.png    # 番外 II：决策轨迹
        ├── fig13-code-sandbox.svg/.png     # 番外 III：沙箱边界
        └── fig14-code-trace.svg/.png       # 番外 III：决策轨迹
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–7.html`
- `wechat-series/images/fig01–14.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`Recursive-Self-Improvement技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part7.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **代码示例**：`rsi-demo/rsi_demo/` 是番外 II/III 的唯一代码源；文章引用的是其中关键片段，不是完整拷贝。
- **配图源文件**：`images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`make_diagrams.py` 会重新生成 14 张 SVG。如果手改了 SVG，不要再运行它，否则会被覆盖。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：从任务内反思到递归改进，越往下改动越持久。*`，渲染器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；渲染器会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# Recursive Self-Improvement（一）…` 到 `# Recursive Self-Improvement（四）…`，番外为 `# Recursive Self-Improvement 番外篇 I/II/III：…`；章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十五、…`；子节为 `## x.y`。

## 5. 常用命令

```bash
cd rsi/wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 14 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py

# 本地预览
open part1.html
open part2.html
open part3.html
open part4.html
open part5.html
open part6.html
open part7.html
```

### 5.1 快速统计

```bash
cd rsi/wechat-series
python3 - <<'PY'
import re
from pathlib import Path

for p in sorted(Path(".").glob("part*.md")):
    s = p.read_text(encoding="utf-8")
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", s)
    missing = [x for x in imgs if not (p.parent / x).exists()]
    refs = len(re.findall(r"^\d+\.\s+", s.split("## 参考文献", 1)[1], re.M))
    print(p.name, "汉字", len(re.findall(r"[一-鿿]", s)),
          "图", len(imgs), "缺图", missing or "无", "文献", refs)
PY
```

当前基线：

```text
part1.md: 2139 汉字 / 2 图 / 12 文献
part2.md: 2563 汉字 / 2 图 / 11 文献
part3.md: 2214 汉字 / 2 图 / 8 文献
part4.md: 2184 汉字 / 2 图 / 10 文献
part5.md: 2072 汉字 / 2 图 / 14 文献
part6.md: 1620 汉字 / 2 图 / 8 文献
part7.md: 1472 汉字 / 2 图 / 10 文献
```

### 5.2 430px 手机宽度检查

```bash
cd rsi/wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 430, "height": 900})
    for f in sorted(Path(".").glob("part*.html")):
        page.goto(f.resolve().as_uri())
        page.wait_for_timeout(100)
        info = page.evaluate("""() => ({
          images: [...document.querySelectorAll('img')].map(i => i.naturalWidth),
          tableOverflow: [...document.querySelectorAll('table')]
            .filter(t => t.scrollWidth > t.clientWidth + 1).length,
          preOverflow: [...document.querySelectorAll('pre')]
            .filter(t => t.scrollWidth > t.clientWidth + 1).length,
          links: document.querySelectorAll('a').length,
          classes: document.querySelectorAll('[class]').length,
          bodyScroll: document.body.scrollWidth
        })""")
        print(f.name, info)
    b.close()
PY
```

期望值：每篇 2 张图、`naturalWidth` 为 1500、表格和代码块无溢出、`links` 与 `classes` 均为 0、`bodyScroll` 为 430。

### 5.3 运行代码示例

```bash
cd rsi/rsi-demo
python3 -m rsi_demo.data
python3 -m rsi_demo.loop --provider mock --iters 3
python3 -m rsi_demo.code_loop
python3 -m pytest -q
```

默认 mock，不需要 API Key；`--provider anthropic` 需要安装 `anthropic` 并配置凭证。`registry/`、`registry-code/` 是运行产物，可以删除重建。

## 6. 修改指南

### 6.1 改长文

1. 只改 `Recursive-Self-Improvement技术详解.md`；
2. 保持 15 章结构和术语一致；
3. 改完运行第 5.1 节统计，确认表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点，同步检查公众号七篇是否需要更新。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 SVG 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数或文献数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `images/*.svg`，不要改 PNG；
2. 运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 SVG；如果手改了某张 SVG，跳过它。
- 图 4 是 9 模块竖排，手机上文字偏小；如果反馈阅读困难，可拆成“数据面/控制面”两张图。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：12 / 11 / 8 / 10 / 14 / 8 / 10，共 73。

### 6.5 改样式

样式常量在 `build_wechat.py` 顶部：

- `S_WRAP` / `S_H1` / `S_H2` / `S_H3`
- `S_P` / `S_NOTE` / `S_BQ`
- `S_TABLE` / `S_TH` / `S_TD`
- `S_PRE` / `S_CODE`
- `S_REF_LI`

改完重新构建，并用 430px 视口预览。所有样式必须内联，不要加 `<style>` 或 class。

### 6.6 新增或拆分公众号篇目

- 新增篇目时，复制现有 `partX.md` 的标题、导语、承接语风格；
- 在 `build_wechat.py` 的 `PARTS` 列表中加入新文件名；
- 如果拆分，七篇的承接语、图号、文献编号要同步调整；
- 更新 `README.md`、`HANDOFF.md` 的篇章表与基线数字；
- 不要让单篇超过约 3000 汉字，否则手机完读率会下降。

## 7. 公众号排版约束

这些是已经踩过的坑，新增内容时继续遵守：

- **表格最多 3 列**：4 列在手机上会挤；单元格文字尽量 ≤12 字。
- **代码行宽 ≤50 个 ASCII 字符**：中文行控制在 30 字以内；伪代码变量名尽量短，避免续行顶格。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束；不要用它做正文强调。
- **不要加 `<style>` 或 class**：公众号编辑器只稳定保留内联样式。
- **图片是本地相对路径**：粘贴 HTML 后如果没自动带入，需要手动上传 PNG。
- **HTML 注释不会显示**：源稿里的发布备注转换后不可见。
- **参考文献用小字号**：`## 参考文献` 下的有序列表会自动用 14px。
- **构建器只支持有限 Markdown**：标题、段落、加粗、斜体、行内代码、无序 / 有序列表、表格、代码块、引用、图片、分隔线；不支持嵌套列表和原始 HTML。
- **英文术语在窄列中容易断行**：例如 `Few-shot` 会在连字符处断开，优先用“示例”等短中文词，或把术语放到正文解释。

## 8. 写作规范

### 8.1 风格

- 中文技术博客，先给结论，再讲机制，再给工程做法和失败模式；
- 每个核心概念尽量覆盖：职责、常见实现、工程挑战、与其他模块的关系；
- 允许明确说“这是工程经验”或“这是示意值”，不要伪装成实测结论；
- 不用“赋能、颠覆、革命性、最强”等营销词；
- 长段落拆短，表格用于对比，代码块用于可执行逻辑；
- 公众号版要比长文更短、更直接，保留结论和关键机制，删掉重复铺陈。

### 8.2 术语

保持全文一致：

| 术语 | 用法 |
| --- | --- |
| RSI / Recursive Self-Improvement | 首次出现写全，后文可用 RSI |
| LLM / 大模型 | 首次出现可用“大语言模型（LLM）”，后文统一 |
| Prompt | 不翻译；可括注“提示词” |
| Agent | 不翻译；“智能体”只在必要处括注 |
| Trace | 不翻译；指执行轨迹 |
| Workflow | 不翻译；可括注“工作流” |
| RAG | 不翻译 |
| LLM Judge / LLM-as-a-Judge | 首次出现写全，后文可用 Judge |
| 评估器 | 不写“评测器”混用 |
| 门禁 | 不写“卡点”“准入门槛”混用 |
| 回滚 | 不写“回退”混用，除非指代码回退 |
| 拒答 | 不写“拒绝回答”混用 |
| 弱 / 中 / 强 RSI | 保持三档说法，不要临时改成“初级/高级” |

### 8.3 事实与假设

- 数字一律标“示意”或“量级”，不写成 benchmark；
- 公开论文只讲方法和结论，不引用具体排名；
- 框架 / 产品 API 不绑定版本；
- 涉及安全能力时，明确边界，不承诺“绝对防护”；
- 引用外部事实时给来源；没有来源的推断要写明是推断；
- 参考文献只写真实存在的论文、标准或报告。

### 8.4 代码

- 长文伪代码保持 Python 风格，突出控制流，不追求可直接运行；
- 公众号伪代码行宽 ≤50 个 ASCII 字符，必要时缩短变量名或手动断行；
- 不要把长文的大段代码直接粘到公众号版，先压缩到 30–50 行；
- 代码块使用 `python` / `json` / `text` 标注语言，Pygments 会高亮。

## 9. 配图规范

### 9.1 画布与输出

- 画布宽固定 **750px**，高度按内容定；
- 通过 `render_diagrams.py` 输出 **2x PNG**（1500px 宽）；
- 背景纯白 `#ffffff`；
- 字体统一：`'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif`；
- SVG 根元素必须写成 `<svg ... width="750" height="H" viewBox="0 0 750 H">`，渲染脚本靠这个读尺寸。

### 9.2 字号与层级

| 层级 | 字号 | 颜色 |
| --- | --- | --- |
| 主标题 | 26–30，bold | `#0f172a` |
| 副标题 | 15–16 | `#64748b` |
| 模块标题 | 18–22，bold | `#0f172a` / `#1e3a8a` |
| 正文标签 | 14–17 | `#334155` / `#475569` |
| 注释 / 次要说明 | 13–15 | `#64748b` / `#94a3b8` |

注意：750px 画布在手机上会缩到约 390px，20px 文字只剩约 10px。关键信息不要小于 14px，主标签尽量 18px 以上。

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

一屏内不要超过 3 种强调色，否则层级会乱。

### 9.4 连线与形状

- 主流程：实线，`stroke-width` 2–2.4，灰色箭头；
- 反馈 / 回流：虚线 `stroke-dasharray="5 4"`，橙色或红色箭头；
- 箭头 marker 尺寸 6–8，`refX` 设为 7–8，避免箭头压住框线；
- 圆角：小卡片 9–10，大卡片 12–16，胶囊 16–17；
- 文本放在框内时，baseline 要比框中心高约 5–7px，避免视觉偏下。

### 9.5 图注与命名

- 文件名 `figNN-slug.svg`，与正文出现顺序一致；
- 图注格式固定为 `*图 N：一句话说明。*`；
- 图注放在图片下一行，前后各空一行；
- 图注不重复正文原句，只补充“这张图在说什么”；
- 图内标题可以保留，但不要和图注完全重复。

## 10. 验证清单

每次改完内容或图，至少检查：

1. `python3 build_wechat.py` 无报错，七篇 HTML 都生成；
2. `python3 make_diagrams.py` / `render_diagrams.py` 无报错，14 张 PNG 均为 1500px 宽；
3. 每篇 2 张图，`naturalWidth` 均为 1500，无破图；
4. 表格最多 3 列，430px 下无横向溢出；
5. 代码块无横向溢出，单行 ≤50 个 ASCII 字符；
6. HTML 中没有 `href`、没有 `class`、没有 `<style>`；
7. 参考文献数量为 12 / 11 / 8 / 10 / 14 / 8 / 10；
8. 七篇承接语与发布顺序一致；
9. 图片引用路径与文件名大小写一致；
10. 改动字数或文献数量后，`README.md`、`HANDOFF.md` 和本文件的基线数字同步更新；
11. 长文仍为 15 章，章节编号连续；
12. 新增内容没有破坏公众号版的“短段落、少表格列、无外链”约束；
13. `.DS_Store` 没有被加入 git 索引。

## 11. 待办

完整清单见 `HANDOFF.md` 第 9 节，摘要：

**P0**

- 终审七篇：承接语、图注、文献格式、数字口径；
- 准备封面图（建议 2.35:1）和系列头图；
- 在真实公众号编辑器粘贴一次，确认表格、代码块、图片和参考文献样式；
- 图片未自动带入时手动上传 14 张 PNG；
- 提交 `rsi/` 目录到 git，确认 `.DS_Store` 未被加入。

**P1**

- 可选：增加一个“一次发完”的完整版 HTML；
- 可选：给长文补目录或系列导航；
- 可选：根 `README.md` 增加文章索引；
- 可选：补 `.gitignore`，忽略 `.DS_Store`；
- 可选：如果图 4 在手机上文字偏小，拆成“数据面/控制面”两张图。

**P2**

- 增加公众号内链和系列跳转；
- 准备英文摘要或社交平台短版；
- 补系列封面或七张分篇封面；
- 把公众号版和长文的检查脚本统一。

## 12. 已知限制

- **数字是示意值**：准确率、延迟、成本、样本量均为量级示意，不是实测或 benchmark。
- **参考文献不是逐条引用**：正文没有 `[1]` 标注，文献作为来源和延伸阅读。
- **公众号编辑器未实测**：HTML 是本地浏览器验证，公众号可能改写部分样式。
- **图片是本地相对路径**：粘贴到公众号后可能需要手动上传。
- **图片文字偏小**：1500px 图在手机上显示约 390px，关键文字约 9–12px；可点击放大。
- **公众号版是压缩改写**：与长文不完全逐段对应，改内容时注意同步两边。
- **构建器只支持有限 Markdown**：不要用嵌套列表、复杂表格、原始 HTML。
- **表格最多 3 列**：4 列会在手机上挤。
- **`make_diagrams.py` 会覆盖 SVG**：手改 SVG 后不要再运行它。
- **七篇文献有重复**：为了单篇独立阅读，部分文献在各篇重复出现。
- **`rsi-demo/` 不是生产沙箱**：只有临时目录、路径白名单和超时，没有容器、网络隔离和凭证隔离。
- **番外 II/III 的数字是 mock 示意**：由脚本化的模型能力和预置补丁产生，不是真实模型 benchmark。
- **没有自动发布链路**：本地生成 HTML + 手动粘贴。

## 13. 与其他项目的关系

- `../llm_eval/`：同仓库的评估长文与四篇公众号连载，有 `build_wechat.py`、8 张配图、完整的发布说明和验证清单，可作为公众号构建链路参考。
- `../deep_research/`：同仓库的 Deep Research 公众号连载，有 `build_wechat_series.py`、内联样式 HTML 和三篇连载，可作为“单篇长版 + 多篇连载”的参考。
- `../llm_agent/`：同仓库的 Agent 长文，有 7 张配图和完整交接文档，可作为 SVG→PNG、图注、验证清单的格式参考。
- 三个项目的写作风格一致：中文、工程视角、先结论后机制、拒绝营销表达。
- **不要复用 `deep_research` 的切分脚本**：它的切分点是为那篇文章硬编码的；RSI 的正篇四篇与三篇番外是独立源稿，不自动拆分。
- **不要复用 `llm_eval` 的 `PARTS` 之外的硬编码**：如果改篇目，先检查 `build_wechat.py` 的 `PARTS` 和样式常量。
