# Agentic RAG — 公众号连载版

本目录是《Agentic RAG 技术详解：多轮检索、工具调用、计划执行与记忆》的公众号适配版，共三篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../RAG-Agentic技术详解.md`，约 6700 汉字；公众号版改写为约 7200 汉字，拆成三篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 四个“一次检索解决不了”的现场、流水线 vs 控制循环、路由、ReAct、适用边界 | 约 2400 字，9 表，3 图，5 文献 |
| `part2.md` / `part2.html` | 工具设计、计划与任务分解、多轮检索、反思与停止、记忆 | 约 2400 字，10 表，3 图，8 文献 |
| `part3.md` / `part3.html` | 四层评估、轨迹指标、成本与延迟、安全防护、默认架构与降级 | 约 2400 字，7 表，3 图，6 文献 |
| `images/fig01–09.svg/png` | 9 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 9 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

三篇正文合计约 7190 汉字、26 张表、9 张配图、24 段代码/公式块，文献 5 / 8 / 6，共 19 条。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-one-shot-vs-agentic.png` | 第一篇 §02 流水线 vs 循环 |
| 图 2 | `images/fig02-router.png` | 第一篇 §03 路由 |
| 图 3 | `images/fig03-agent-loop.png` | 第一篇 §04 控制循环 |
| 图 4 | `images/fig04-tool-calling.png` | 第二篇 §01 工具调用 |
| 图 5 | `images/fig05-plan-execute.png` | 第二篇 §02 计划与执行 |
| 图 6 | `images/fig06-reflection.png` | 第二篇 §04 反思与停止 |
| 图 7 | `images/fig07-eval-trajectory.png` | 第三篇 §02 轨迹评估 |
| 图 8 | `images/fig08-cost-budget.png` | 第三篇 §03 成本与预算 |
| 图 9 | `images/fig09-default-agentic-architecture.png` | 第三篇 §05 默认架构 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后渲染成居中小字。

## 建议发布顺序

1. **第一篇**：Agentic RAG（一）：一次检索不够时，怎么让系统自己决定下一步
2. **第二篇**：Agentic RAG（二）：工具、计划、反思与记忆，怎么把循环跑稳
3. **第三篇**：Agentic RAG（三）：评估、成本与安全，怎么证明 Agent 真的更好

封面文案可以参考：

- 第一篇：下一步，由观察决定
- 第二篇：把循环跑稳，而不是跑飞
- 第三篇：更慢更贵，不一定更好

## 系列结构

- **第一篇**：从多跳、模糊、动态、复杂四个现场讲起，说明一次性 RAG 的四个假设为什么失效；讲流水线与控制循环的区别、路由、ReAct、以及什么时候不该用 Agent。
- **第二篇**：讲工具 schema 与粒度、计划的依赖与并行、多轮检索的查询演化、反思的三类信号与停止条件、工作/情景/语义记忆。
- **第三篇**：讲任务/轨迹/工具/答案四层评估、成本与延迟预算、Prompt injection 与权限、默认架构与降级。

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
cd rag/agentic_rag/wechat-series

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
part1.md: 2395 汉字 / 9 表 / 7 代码块 / 3 图 / 5 文献
part2.md: 2402 汉字 / 10 表 / 10 代码块 / 3 图 / 8 文献
part3.md: 2395 汉字 / 7 表 / 7 代码块 / 3 图 / 6 文献
合计：7192 汉字 / 26 表 / 24 代码块 / 9 图 / 19 文献

长文：1210 行 / 6748 汉字 / 30 表 / 28 代码块 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0，图片 naturalWidth=1500
```
