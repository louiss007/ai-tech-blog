# Recursive Self-Improvement 技术博客 — 项目交接

> **交接日期**：2026-11-23  
> **当前状态**：技术长文、公众号七篇连载、14 张配图、七篇 HTML、可运行代码示例均已完成；待终审、封面和真实公众号粘贴测试  
> **适用对象**：内容维护者、发布运营、接手的工程师

## 1. 项目一句话

一个面向有 LLM、Agent、机器学习或强化学习基础的技术读者的中文技术博客，主题是 **《Recursive Self-Improvement 技术详解：AI 如何通过递归反馈实现自我改进》**。

核心观点：

- RSI 不是一个单独算法，而是一类由反馈、评估、优化和再部署组成的闭环系统；
- 当前可落地的主要是弱 RSI：Prompt、RAG、Workflow、工具策略和记忆；
- 真正的难点不是“生成改进方案”，而是可靠评估、风险控制、权限隔离和回滚；
- 模型参数级 RSI 的影响面更大，企业应先从非参数层面做起；
- 评估器、版本、审计、门禁和人工审批是 RSI 成立的前提。

项目有两条交付线：

1. **技术长文**：15 章，约 2.7 万汉字，结构完整，适合博客站、知识库；
2. **公众号连载**：7 篇，约 14300 汉字（番外 II/III 另有代码），移动端排版，带 14 张配图和独立参考文献。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `Recursive-Self-Improvement技术详解.md` | 技术长文，15 章 | 1872 行 / 26706 汉字 / 36 表 / 12 代码块 / 37 文献 | 完成 |
| `wechat-series/part1.md` | 公众号上篇源稿 | 2139 汉字 / 5 表 / 2 图 / 12 文献 | 完成 |
| `wechat-series/part2.md` | 公众号中篇源稿 | 2563 汉字 / 5 表 / 2 图 / 11 文献 | 完成 |
| `wechat-series/part3.md` | 公众号下篇源稿 | 2214 汉字 / 4 表 / 1 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part4.md` | 公众号终篇源稿 | 2184 汉字 / 6 表 / 2 图 / 10 文献 | 完成 |
| `wechat-series/part5.md` | 公众号番外篇 I 源稿 | 2072 汉字 / 2 表 / 2 图 / 14 文献 | 完成 |
| `wechat-series/part6.md` | 公众号番外篇 II 源稿 | 1620 汉字 / 3 表 / 8 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part7.md` | 公众号番外篇 III 源稿 | 1472 汉字 / 2 表 / 9 代码块 / 2 图 / 10 文献 | 完成 |
| `wechat-series/part1–7.html` | 内联样式 HTML，可直接粘贴 | 30–39 KB / 篇 | 完成 |
| `wechat-series/images/fig01–14.svg` | 14 张配图矢量源文件 | 2.8–7.1 KB / 张 | 完成 |
| `wechat-series/images/fig01–14.png` | 14 张配图 2x PNG | 1500px 宽，88–171 KB | 完成 |
| `rsi-demo/` | 番外 II/III 的可运行示例 | mock 模式 + 7 个测试 | 完成 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | 12 KB | 可用 |
| `wechat-series/make_diagrams.py` | 生成 14 张 SVG 配图 | 20 KB | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | 1.7 KB | 可用 |
| `wechat-series/README.md` | 公众号发布说明与配图清单 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |

公众号七篇合计约 **14264 汉字**、**27 张表**、**18 个代码块**、**14 张图**、**73 条文献**（各篇独立列出，存在少量重复）。

## 3. 内容结构

### 3.1 技术长文

`Recursive-Self-Improvement技术详解.md` 是项目的原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | 为什么 RSI 重新受关注、Agent 闭环、自动化研发、核心问题 |
| 二、定义 | Self-Improvement、Recursive、改进对象、反馈源、弱/中/强 RSI |
| 三、概念区别 | 与 Fine-tuning、RL、AutoML、Self-Training、Reflection、Agent Learning 对比 |
| 四、基本闭环 | 任务执行、Trace、评估、归因、提案、验证、部署 |
| 五、落地路径 | Prompt、RAG、Workflow、代码 Agent、数据闭环、AutoML |
| 六、工程架构 | 九模块、数据流、控制面/数据面、版本与审计 |
| 七、伪代码 | 可控 RSI Loop、函数职责、防护点 |
| 八、评估指标 | 性能、效率、稳定、安全、可解释性 |
| 九、关键风险 | 10 类风险：来源、场景、后果、缓解 |
| 十、安全治理 | 12 条治理原则、分级授权、成熟度 |
| 十一、Agent 关系 | 执行闭环、Trace、Reflection、Tool Learning、Multi-Agent、约束 |
| 十二、模型训练 | 非参数/参数级 RSI、SFT/DPO/RLHF/RLAIF/RLVR、风险与顺序 |
| 十三、现实场景 | 10 个场景：输入、改进对象、反馈、验证、风控 |
| 十四、未来趋势 | 9 个方向 |
| 十五、总结 | 5 条判断 + 15 条落地建议 |

长文适合作为完整参考，不参与公众号构建。

### 3.2 公众号七篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 上篇 | Recursive Self-Improvement（一）：AI 真的能改进自己吗？ | 为什么受关注、定义、弱/中/强、概念区别、七步闭环 | 图 1–2 | 12 |
| 中篇 | Recursive Self-Improvement（二）：六条可落地的自我改进路径 | Prompt、RAG、Workflow、代码、数据闭环、AutoML、九模块架构 | 图 3–4 | 11 |
| 下篇 | Recursive Self-Improvement（三）：伪代码、指标与十类风险 | 受控 Loop、评估指标、10 类风险、上线检查清单 | 图 5–6 | 8 |
| 终篇 | Recursive Self-Improvement（四）：安全治理与落地路线 | 12 条治理原则、分级授权、Agent/训练、10 个场景、三阶段路线 | 图 7–8 | 10 |
| 番外篇 I | Recursive Self-Improvement 番外篇 I：RSI 开源生态全景 | 五类开源项目、选型表、阅读清单、最小上手路径 | 图 9–10 | 14 |
| 番外篇 II | Recursive Self-Improvement 番外篇 II：从零写一个受控 RSI Loop | 数据切分、冻结评估、提案白名单、门禁、版本与回滚 | 图 11–12 | 8 |
| 番外篇 III | Recursive Self-Improvement 番外篇 III：代码 Agent 的自修改 | 沙箱、隐藏测试、路径白名单、补丁门禁、版本快照 | 图 13–14 | 10 |

公众号版是对长文的压缩改写，不是逐段搬运。七篇各自独立成文，结尾有连载承接。

## 4. 公众号适配方式

原长文约 2.7 万汉字，单篇公众号会过长，因此拆成 4 篇正篇 + 3 篇番外。正篇每篇约 2100–2600 汉字；番外约 1600–2100 汉字，番外 II/III 另有代码。

已做的移动端适配：

- 表格最多 3 列，单元格文字尽量短；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落控制在 2–5 行；
- 文内无外链；
- HTML 全部内联样式，无 `<style>`、无 class；
- 参考文献 14px 小字号，正文列表 16px；
- 配图 1500px 宽 2x PNG，手机上显示约 390px；
- 每篇 2 张图，放在概念转折处，图注为居中灰色小字。

已在 430px 视口验证：表格和代码块无横向溢出，图片正常加载，页面无横向滚动。

## 5. 配图清单

| 图 | 文件 | 放置位置 | 内容 | 2x 尺寸 |
| --- | --- | --- | --- | --- |
| 图 1 | `images/fig01-rsi-spectrum.png` | 上篇 §04 | 从反思到 RSI 的四个层级 | 1500×1120 |
| 图 2 | `images/fig02-rsi-loop.png` | 上篇 §06 | RSI 的七步闭环与回流 | 1500×1040 |
| 图 3 | `images/fig03-six-paths.png` | 中篇开头 | 六条可落地的改进路径 | 1500×1040 |
| 图 4 | `images/fig04-nine-modules.png` | 中篇 §07 | 九模块架构与版本库 | 1500×1400 |
| 图 5 | `images/fig05-controlled-loop.png` | 下篇 §01 | 受控 RSI Loop 的四道闸门 | 1500×1000 |
| 图 6 | `images/fig06-metrics-layers.png` | 下篇 §02 | 主指标、护栏指标、诊断指标 | 1500×960 |
| 图 7 | `images/fig07-governance.png` | 终篇 §01 | 安全治理的三道防线 | 1500×1060 |
| 图 8 | `images/fig08-roadmap.png` | 终篇 §05 | RSI 落地三阶段 | 1500×1060 |
| 图 9 | `images/fig09-project-map.png` | 番外篇 §01 | 五类 RSI 开源项目地图 | 1500×1160 |
| 图 10 | `images/fig10-selection-path.png` | 番外篇 §07 | 从目标到项目的选型路径 | 1500×1120 |
| 图 11 | `images/fig11-extraction-loop.png` | 番外篇 II §02 | 抽取 Loop 的数据与门禁 | 1500×1200 |
| 图 12 | `images/fig12-version-trace.png` | 番外篇 II §09 | 三个版本的决策轨迹 | 1500×1040 |
| 图 13 | `images/fig13-code-sandbox.png` | 番外篇 III §03 | 代码 Agent 的沙箱边界 | 1500×1120 |
| 图 14 | `images/fig14-code-trace.png` | 番外篇 III §09 | 代码候选的决策轨迹 | 1500×1140 |

**注意**：PNG 是渲染产物，不要手改。所有图的修改都落在 SVG，再运行 `render_diagrams.py`。

如果只想手改某张图：

1. 直接改 `images/*.svg`；
2. 运行 `python3 render_diagrams.py`；
3. 不要运行 `make_diagrams.py`，否则会覆盖手改。

## 6. 参考文献

七篇文末共 73 条，各篇独立列出：

| 篇 | 数量 | 主要来源 |
| --- | --- | --- |
| 上篇 | 12 | Good、Schmidhuber、STaR、Self-Refine、Reflexion、ReAct、self-correction 综述、STOP、DGM、FunSearch、AlphaEvolve |
| 中篇 | 11 | OPRO、Promptbreeder、ADAS、Voyager、SWE-bench、self-repair、HumanEval、模型坍塌、递归训练、FunSearch、AlphaEvolve |
| 下篇 | 8 | MT-Bench/Judge、self-preference、AI Safety、Goodhart、reward hacking、mesa-optimization、NIST AI RMF、模型坍塌 |
| 终篇 | 10 | Constitutional AI、Self-Rewarding、SPIN、DeepSeek-R1、SEAL、Absolute Zero、AI Scientist、NIST AI RMF、RSP、Preparedness Framework |
| 番外篇 I | 14 | DGM、HyperAgents、RSI 综述、RRSI、SoL-Pi、Frontis-MA1、RSI-Anything、Dream-RSI、SEAL、ADAS、Gödel Agent、ShinkaEvolve、FunSearch、AlphaEvolve |
| 番外篇 II | 8 | OPRO、Promptbreeder、ADAS、模型坍塌、NIST AI RMF、DGM、RRSI、RSI 综述 |
| 番外篇 III | 10 | DGM、HyperAgents、SWE-bench、self-repair、HumanEval、模型坍塌、NIST AI RMF、RRSI、RSI 综述、AlphaEvolve |

维护约定：

- 只写真实存在的论文、标准或报告；
- 保留作者、标题、会议 / 期刊或 arXiv 编号；
- 公众号版**不写外链**；
- 文献是方法与观点来源和延伸阅读，正文没有逐条标注引用；
- 新增文献前先用 arXiv、ACL Anthology、DBLP 核对，不凭记忆补引用。

## 7. 构建与验证

### 7.1 生成 HTML

```bash
cd rsi/wechat-series
python3 build_wechat.py
```

脚本读取 `part1.md`–`part7.md`，生成同名 HTML。

### 7.2 生成配图

```bash
cd rsi/wechat-series
python3 make_diagrams.py
python3 render_diagrams.py
```

`make_diagrams.py` 生成 14 张 SVG；`render_diagrams.py` 渲染成 2x PNG。

修改顺序：

```text
改 Markdown → build_wechat.py → 浏览器预览
改 SVG → render_diagrams.py → 检查 PNG → build_wechat.py
```

### 7.3 快速统计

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

### 7.4 430px 手机宽度检查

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

### 7.5 运行代码示例

```bash
cd rsi/rsi-demo
python3 -m rsi_demo.data
python3 -m rsi_demo.loop --provider mock --iters 3
python3 -m rsi_demo.code_loop
python3 -m pytest -q
```

默认 mock，不需要 API Key；`--provider anthropic` 需要安装 `anthropic` 并配置凭证。`registry/`、`registry-code/` 是运行产物，可以删除重建。

## 8. Git 状态

当前分支：`dev_blog_20261116`；主分支：`master`。

当前工作区：

- `rsi/` 整个目录尚未提交，处于 untracked 状态；
- `rsi/.DS_Store`、根目录 `.DS_Store` 为 macOS 元数据，未跟踪；
- 原技术长文、公众号七篇和 `rsi-demo/` 均未提交到 git。

建议下次提交时：

```bash
git add rsi/
git commit -m "新增 Recursive Self-Improvement 技术长文与公众号连载版"
```

提交前先确认 `.DS_Store` 没有被加入索引。

## 9. 待办

### P0：发布前

- [ ] 通读七篇，检查连载之间的“下一篇”衔接；
- [ ] 核对七篇数字口径，确认“示意值”说明仍然成立；
- [ ] 准备封面图（建议 2.35:1）和系列头图；
- [ ] 在真实公众号编辑器粘贴一次，确认表格、代码块、图片和参考文献样式；
- [ ] 如果图片没有自动带入，手动上传 14 张 PNG；
- [ ] 决定发布顺序：上篇 → 中篇 → 下篇 → 终篇 → 番外 I → 番外 II → 番外 III；
- [ ] 提交 `rsi/` 目录到 git。

### P1：可选优化

- [ ] 增加一个“一次发完”的完整版 HTML（类似 deep_research 的单篇长版）；
- [ ] 给长文补一个目录或系列导航；
- [ ] 在根 `README.md` 增加三篇技术博客的索引；
- [ ] 补 `.gitignore`，忽略 `.DS_Store`；
- [ ] 如果手机端觉得图 4 文字偏小，可拆成“数据面/控制面”两张图。

### P2：长期

- [ ] 把公众号版和长文的内容同步纳入一个检查脚本；
- [ ] 增加文章内的系列跳转链接（公众号内链）；
- [ ] 准备英文摘要或 Twitter/LinkedIn 短版；
- [ ] 补一张系列封面或七张分篇封面。

## 10. 已知限制

- **数字是示意值**：准确率、延迟、成本、样本量均为量级示意，不是实测基准。
- **产品/模型名仅作示例**：不构成推荐；能力和价格会变化。
- **参考文献不是逐条引用**：正文没有 `[1]` 标注，文献作为来源和延伸阅读。
- **公众号编辑器未实测**：HTML 是本地浏览器验证，公众号可能改写部分样式。
- **图片是本地相对路径**：粘贴到公众号后可能需要手动上传 PNG。
- **图片文字偏小**：1500px 图在手机上显示约 390px，关键文字约 9–12px；可点击放大。
- **公众号版是压缩改写**：与长文不完全逐段对应；改内容时注意同步两边。
- **`make_diagrams.py` 会覆盖 SVG**：手改 SVG 后不要再运行它。
- **构建器只支持有限 Markdown**：标题、段落、加粗、斜体、行内代码、列表、表格、代码块、引用、图片、分隔线；不支持嵌套列表和原始 HTML。
- **`rsi-demo/` 不是生产沙箱**：只有临时目录、路径白名单和超时，没有容器、网络隔离和凭证隔离；生产环境需另行加固。
- **番外 II/III 的数字是 mock 示意**：由脚本化的模型能力和预置补丁产生，不是真实模型 benchmark。
- **七篇文献有重复**：为了单篇独立阅读，部分文献在各篇重复出现。

## 11. 编辑决策记录

- **为什么拆 4 篇正篇 + 3 篇番外**：长文 2.7 万汉字，单篇公众号过长；正篇每篇 2100–2600 汉字，番外 1600–2100 汉字 + 代码，适合手机完读。
- **为什么以弱 RSI 为主**：非参数改动反馈快、可回滚、可解释，适合企业起步；参数级 RSI 放在风险和训练章节讨论。
- **为什么伪代码冻结评估器**：评估器是目标函数，允许系统改评估器会直接导致目标漂移。
- **为什么表格只保留 3 列**：4 列在 430px 手机上会挤，第一列容易被压成竖排。
- **为什么每篇 2 张图**：一张概念图 + 一张结构图，兼顾理解成本和阅读节奏；番外同样保持 2 张。
- **为什么没有外链**：公众号会限制或剥离外链；文献只保留 arXiv 编号和会议信息。
- **为什么保留长文**：公众号版是压缩改写，长文作为完整参考和后续扩写素材。

## 12. 发布检查清单

- [ ] 七篇标题、副标题、开篇承接、文末预告一致；
- [ ] 每篇 2 张图，图片路径正确，图注在图片下方；
- [ ] 表格最多 3 列，手机预览无横向溢出；
- [ ] 代码块无横向溢出，单行不超过 50 个 ASCII 字符；
- [ ] HTML 中没有 `href`、没有 `class`、没有 `<style>`；
- [ ] 参考文献数量为 12 / 11 / 8 / 10 / 14 / 8 / 10；
- [ ] 数字均标注为示意值；
- [ ] 封面图和头图已准备；
- [ ] 真实公众号编辑器粘贴测试通过；
- [ ] `rsi/` 已提交到 git，`.DS_Store` 未被加入索引。
