# AgentOps 技术博客 — 项目交接

> **交接日期**：2026-11-22
> **当前状态**：技术长文、公众号四篇连载、8 张配图、四篇内联样式 HTML 均已完成；待终审、封面设计、真实公众号粘贴测试和首次提交
> **适用对象**：内容维护者、公众号运营、接手的工程师

## 1. 项目一句话

一个面向有一定 LLM、AI Agent、后端开发、MLOps、DevOps 或平台工程基础的技术读者的中文技术博客，主题是 **《AgentOps 技术详解：大语言模型 Agent 的可观测、评估、治理与生产化实践》**。

核心观点：

- Agent 从 Demo 到生产的难点，主要不是模型能力，而是可观测、可评估、可治理、可回滚；
- AgentOps 不是一块监控大屏，而是覆盖 Trace、评估、权限、成本、版本和 CI/CD 门禁的工程体系；
- Agent 的路径由模型动态决定，传统日志和接口监控不足以还原“为什么这么做、哪一步错了”；
- 生产级 Agent 必须先“看见”，再“评价”，最后才“放开”权限；
- Prompt Injection 没有完美解，安全要靠分层防御、最小权限、人工审批和审计兜底；
- 工具、框架、协议和云服务只作技术路径示例；数字为量级示意，不是实测基准。

项目有两条交付线：

1. **技术长文**：16 章，约 3.04 万汉字，结构完整，适合博客站、知识库、内部培训；
2. **公众号连载**：4 篇，约 9200 汉字，移动端排版，带 8 张配图和独立参考文献。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `AgentOps技术详解.md` | 技术长文，16 章 + 参考文献 | 2136 行 / 30366 汉字 / 30 表 / 7 代码块 / 14 文献 / 0 图 | 完成 |
| `wechat-series/part1.md` | 公众号上篇源稿 | 1926 汉字 / 5 表 / 0 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part2.md` | 公众号中篇源稿 | 2187 汉字 / 4 表 / 1 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part3.md` | 公众号下篇源稿 | 2736 汉字 / 4 表 / 2 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part4.md` | 公众号终篇源稿 | 2392 汉字 / 4 表 / 1 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part1–4.html` | 内联样式 HTML，可直接粘贴 | 29.8 / 38.5 / 38.3 / 39.5 KB | 完成 |
| `wechat-series/images/fig01–08.svg` | 8 张配图矢量源文件 | 3.4–6.5 KB / 张 | 完成 |
| `wechat-series/images/fig01–08.png` | 8 张配图 2x PNG | 1500px 宽，84–140 KB | 完成 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | 12.3 KB | 可用 |
| `wechat-series/make_diagrams.py` | 生成 8 张 SVG 配图 | 14.3 KB | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | 1.7 KB | 可用 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、构建方法 | 6.6 KB | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |

公众号四篇合计约 **9241 汉字**、**17 张表**、**4 个代码块**、**8 张图**、**32 条文献**（各篇独立列出，存在少量重复）。

## 3. 内容结构

### 3.1 技术长文

`AgentOps技术详解.md` 是项目的原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | Demo 与生产的鸿沟、普通 LLM/RAG/Workflow/Agent 的区别、六个运维难点、竞品分析 Agent 案例 |
| 二、定义 | AgentOps 定义、与 DevOps/MLOps/LLMOps 的关系、四者对比表、适用判断 |
| 三、核心问题 | 可观测、可复现、评估、安全、成本延迟、版本治理，每个都拆产生原因、典型表现、生产影响、解决思路 |
| 四、能力地图 | 15 项能力：Trace、Session、Prompt、Tool、Workflow、Memory、评估、Judge、人工评审、安全、成本、失败回流、实验、CI/CD、看板 |
| 五、可观测性 | 普通日志的局限、Trace/Span/Event 模型、完整字段表、事件模型、可视化、采样与隐私 |
| 六、评估体系 | 与普通 LLM 评估的区别、六种离线方法、在线评估、14 个指标、LLM-as-a-Judge 的偏差与控制 |
| 七、调试排障 | 14 类故障、Trace 回放、step diff、Prompt diff、Mock 消融、失败聚类、失败样本回流 |
| 八、安全治理 | 工具权限分级、Prompt Injection 分层防御、数据安全、Human-in-the-loop、审计字段 |
| 九、成本性能 | 成本来源、成本指标、13 种优化策略、延迟指标、截止时间传播与 SLO |
| 十、平台架构 | 12 个模块、文字版架构图、数据流、模块边界、部署注意事项、自建与采购 |
| 十一、CI/CD | 变更类型与评估触发、八段流水线、上线门禁指标、灰度与回滚 |
| 十二、伪代码 | Python 风格 AgentOps 埋点、预算检查、工具调用、评估、失败回流、Trace 落库 |
| 十三、指标体系 | 任务、过程、稳定、安全、成本性能、运维六类指标及计算方式 |
| 十四、常见误区 | 14 个误区：只记最终答案、只看满意度、当普通 API 运维、无版本管理、无评估集、无权限、无回流、过早 Multi-Agent 等 |
| 十五、未来趋势 | 完整 Trace、持续在线评估、Multi-Agent 观测、完整版本治理、自动根因、智能成本、策略引擎、企业集成、合规 Agent 等 |
| 十六、总结 | 5 点结论 + 15 条工程落地建议 |
| 参考文献 | 14 条真实论文、标准与规范 |

长文适合作为完整参考，不参与公众号构建。长文目前没有配图，架构与流程以文字和表格表达。

### 3.2 公众号四篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 上篇 | AgentOps 技术详解（一）：Agent 上生产，为什么比做 Demo 难十倍？ | Demo 与生产五个差距、四种系统形态、六个难点、竞品分析失败轨迹、定义与四体系对比、六个核心问题 | 图 1–2 | 8 |
| 中篇 | AgentOps 技术详解（二）：把 Agent 的每一次决策变成证据 | 日志与 Trace 的区别、Trace/Span/Event、字段与事件模型、五类可视化、采样隐私、故障排查、失败样本回流 | 图 3–4 | 8 |
| 下篇 | AgentOps 技术详解（三）：评估、安全与成本，三座绕不过去的山 | 评估四层、六种离线方法、在线指标、Judge 偏差、工具权限分级、注入防御、数据安全、审批、审计、成本优化 | 图 5–6 | 8 |
| 终篇 | AgentOps 技术详解（四）：平台、门禁与落地路线 | 平台架构与数据流、CI/CD 触发、上线门禁、版本治理与回滚、六类指标、十二个误区、未来趋势、三阶段路线 | 图 7–8 | 8 |

公众号版是对长文的压缩改写，不是逐段搬运。四篇各自独立成文，结尾有连载承接。

## 4. 公众号适配方式

原长文约 3.04 万汉字，单篇公众号会过长，因此拆成 4 篇，每篇约 1900–2700 汉字。

已做的移动端适配：

- 表格最多 3 列，单元格文字尽量短；
- 代码行宽控制在 50 个 ASCII 字符以内，当前最大 45；
- 段落控制在 2–5 行，避免文字墙；
- 每篇 2 张配图，共 8 张；
- 无外链、无 `<style>`、无 class；
- HTML 全部内联样式，可直接粘贴；
- 430px 手机视口下，表格、代码块、图片均无横向溢出；
- 图片 `naturalWidth` 均为 1500，显示宽度约 390px。

**标题规则**：公众号标题保持单行，不要写 `<br>` 或 `{{br}}`。让微信宽度自然换行；构建后检查 375/430px 预览，如果第三行只剩 1–2 个字，优先缩短副标题或调整标题措辞。

## 5. 配图清单

| 图 | 文件 | 位置 | 内容 | PNG 尺寸 |
| --- | --- | --- | --- | --- |
| 图 1 | `images/fig01-demo-vs-prod.png` | 上篇 §01 末尾 | Demo 与生产的五个差距 | 1500×700 |
| 图 2 | `images/fig02-agent-loop.png` | 上篇 §02 末尾 | 目标、计划、工具、观察、反思、交付的执行闭环 | 1500×660 |
| 图 3 | `images/fig03-trace-tree.png` | 中篇 §02 末尾 | Trace、Span、Event 的树形结构 | 1500×1100 |
| 图 4 | `images/fig04-debug-tree.png` | 中篇 §06 末尾 | 故障排查决策树 | 1500×1040 |
| 图 5 | `images/fig05-eval-layers.png` | 下篇 §02 末尾 | 结果、轨迹、步骤、约束四层评估 | 1500×860 |
| 图 6 | `images/fig06-security-layers.png` | 下篇 §05 中 | 输入隔离到审计止损的分层防御 | 1500×970 |
| 图 7 | `images/fig07-platform.png` | 终篇 §01 开头 | AgentOps 平台模块与数据流 | 1500×1240 |
| 图 8 | `images/fig08-roadmap.png` | 终篇 §08 末尾 | 看见、评价、放开三阶段路线 | 1500×700 |

PNG 是 750px 画布的 2x 渲染产物，手机上显示约 390px。正文图注使用纯斜体段落，构建后渲染成居中小字。

**已知取舍**：图内正文在 390px 宽度下仍偏小，适合配合正文阅读或点击放大。如果后续要提升手机端可读性，应减少图内文字、继续增大字号，而不是继续加内容。

## 6. 参考文献

- 长文：14 条，位于文末 `# 参考文献与延伸阅读`。
- 公众号：每篇 8 条，共 32 条，各篇独立，少量重复。
- 只写真实存在的论文、标准或报告；预印本保留 arXiv 编号。
- 公众号版不加外链，只保留作者、标题、会议/期刊或 arXiv 编号。
- 涉及标准与法规（NIST AI RMF、ISO/IEC 42001、EU AI Act）时，只作工程治理背景，不构成法律意见；发布前建议再核对一次版本与适用范围。

## 7. 构建与验证

### 7.1 重新生成公众号 HTML

```bash
cd wechat-series
python3 build_wechat.py
```

依赖：`pygments`。构建器只支持有限 Markdown：标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线；不支持嵌套列表和原始 HTML。

### 7.2 重新生成配图

```bash
cd wechat-series

# 生成 8 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`playwright`（Chromium）。如果只手动改某一两张 SVG，不要运行 `make_diagrams.py`，否则会被覆盖。

### 7.3 内容统计

```bash
cd agentops
python3 - <<'PY'
import re
from pathlib import Path

for f in ["AgentOps技术详解.md"] + [f"wechat-series/part{i}.md" for i in range(1, 5)]:
    s = Path(f).read_text(encoding="utf-8")
    print(f, "| 汉字", len(re.findall(r"[一-鿿]", s)),
          "| 表", sum(1 for l in s.splitlines() if l.startswith("| ---")),
          "| 代码块", s.count(chr(96) * 3) // 2,
          "| 图", sum(1 for l in s.splitlines() if l.startswith("![")))
PY
```

当前基线：

- 长文：2136 行 / 30366 汉字 / 30 表 / 7 代码块 / 0 图 / 14 文献；
- 公众号：9241 汉字 / 17 表 / 4 代码块 / 8 图 / 32 文献。

### 7.4 430px 手机检查

```bash
cd wechat-series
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

## 8. 当前状态与待办

### P0

1. **终审长文**：检查 16 章结构、30 张表、伪代码、14 条文献；重点核对安全与合规表述的边界。
2. **终审公众号四篇**：检查标题、连载承接、图注编号、表格列数、代码行宽、参考文献。
3. **真实公众号粘贴测试**：用 `partX.html` 全选复制到公众号编辑器，检查图片是否自动带入、表格是否横向滚动、代码块是否换行。
4. **制作封面图**：README 已给四篇封面短句，可做 2.35:1 或 1:1 封面。
5. **清理 `.DS_Store` 并首次提交**：`agentops/` 目前完全未跟踪；提交前建议删除 `.DS_Store`，或在根 `.gitignore` 增加 `**/.DS_Store`。

### P1

6. **给长文补 2–3 张架构图**：长文目前无图，可复用公众号的 `fig03`、`fig07`，或单独画更完整的平台架构图。
7. **根 `README.md` 增加文章索引**：仓库根目前只有项目名，可补 AgentOps 条目。
8. **核对参考文献**：重点是 NIST AI RMF、ISO/IEC 42001、EU AI Act 的版本与表述；公众号不放链接。
9. **评估是否拆分终篇**：终篇 2392 汉字、4 张表、1 段代码，长度可控；如果发布平台限制字数，可在 `## 06` 或 `## 07` 附近拆分。

### P2

10. **提升配图手机可读性**：当前图内关键标题 14–18px、辅助文字 11–14px；390px 显示下辅助文字仍偏小，可减少图内文字或进一步增大字号。
11. **增加自动化检查脚本**：把 430px 检查、表格列数、代码行宽、缺失图片检查固化成 `check_wechat.py`。
12. **补 `HANDOFF.md` / `CLAUDE.md` 之外的发布记录**：记录每篇发布时间、封面、阅读数据与反馈。

## 9. 已知限制与风险

- **数字为示意**：成功率、成本、延迟、样本量等均为量级说明，不是任何产品或团队的实测基准。
- **工具与框架仅示例**：LangSmith、Langfuse、Arize Phoenix、OpenTelemetry、OPA、Cedar、MCP 等只作能力示例，不构成选型推荐；接口和版本会变化。
- **安全没有绝对防护**：Prompt Injection 目前没有完美解，文中给的是分层防御与权限兜底，不要改写成“可完全防护”。
- **合规不是法律意见**：NIST AI RMF、ISO/IEC 42001、EU AI Act 只作工程治理背景，具体适用义务需法务与安全团队确认。
- **公众号未做真实粘贴测试**：430px 本地预览通过，但公众号编辑器可能改变表格、代码块和图片行为。
- **配图文字偏小**：图是 750px 画布，手机上约 390px；关键标题可读，辅助文字需要点击放大。
- **长文与公众号会分叉**：公众号是独立压缩改写；如果长文核心观点变化，需要手动同步四篇，不能自动拆分。
- **HTML 与 PNG 是生成物**：不要直接编辑 `partX.html` 和 `images/*.png`；改 `partX.md`、`images/*.svg` 或 `make_diagrams.py` 后重新构建。
- **尚未提交**：`agentops/` 在 `dev_blog_20261116` 分支上未跟踪；提交前确认不把 `.DS_Store` 带进去。

## 10. 发布清单

- [ ] 长文终审：章节编号、表格、伪代码、参考文献
- [ ] 四篇公众号终审：标题、正文、图注、文献、连载承接
- [ ] 封面图完成，标题与封面文案对齐
- [ ] 打开 `part1.html`，全选复制到公众号编辑器
- [ ] 手动上传 `images/fig01–02.png`（如未自动带入）
- [ ] 手机预览：无横向滚动、代码不溢出、图注居中
- [ ] 检查文末“下一篇”链接文案
- [ ] 按上篇 → 中篇 → 下篇 → 终篇顺序发布
- [ ] 收集反馈，记录需要修订的段落
- [ ] 清理 `.DS_Store`，提交长文、公众号、配图、脚本与两份文档

## 11. 与其他项目的关系

- 同仓库还有 `cot/`、`rlvr/`、`rsi/`、`deep_research/`、`llm_agent/` 等技术博客项目，写作风格一致：中文、工程视角、先结论后机制、拒绝营销表达。
- 公众号构建链路借鉴 `rlvr/wechat-series/`：Markdown 源稿 → `build_wechat.py` 生成内联样式 HTML；SVG → 2x PNG 用 Playwright。
- 不要修改其他项目目录；`build_wechat.py` 是复制件，后续各项目独立演进。
- 根 `README.md` 目前尚未做文章索引，可在 P1 中统一补充。

## 12. 快速接手

1. 先读本文件第 1–4 节，理解两条交付线和公众号拆分方式。
2. 读 `CLAUDE.md` 第 4 节「唯一事实来源」，确认改哪个文件。
3. 打开 `wechat-series/part1.html` 和 `part1.md` 对照，理解 Markdown → HTML 的映射。
4. 跑一次 `python3 build_wechat.py` 和 430px 检查，确认本地基线。
5. 从 P0 的“终审 + 真实粘贴测试”开始，不要先改结构或加新内容。
