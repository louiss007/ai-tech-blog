# RLVR 技术博客 — 项目交接

> **交接日期**：2026-11-20  
> **当前状态**：技术长文、公众号四篇连载、8 张配图、四篇 HTML 均已完成；待终审、封面设计和真实公众号粘贴测试  
> **适用对象**：内容维护者、发布运营、接手的工程师

## 1. 项目一句话

一个面向有 LLM、强化学习、监督微调或模型训练基础的技术读者的中文技术博客，主题是 **《RLVR 技术详解：用可验证奖励提升大语言模型推理能力》**。

核心观点：

- RLVR 不是某一个算法，而是一类“奖励来自可自动验证信号”的强化学习后训练方法；
- 它擅长数学、代码、形式化证明、结构化输出和工具调用，不擅长开放式写作和主观偏好；
- 验证器决定奖励质量，奖励设计决定训练方向，二者比 PPO 还是 GRPO 更值得优先投入；
- 可验证奖励降低了奖励噪声，支撑“多探索 + 可靠筛选”的推理能力提升循环；
- 工程落地的瓶颈通常是验证器、沙箱、评估体系和实验管理，而不是训练算法本身。

项目有两条交付线：

1. **技术长文**：16 章，约 2.58 万汉字，结构完整，适合博客站、知识库；
2. **公众号连载**：4 篇，约 8000 汉字，移动端排版，带 8 张配图和独立参考文献。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `RLVR技术详解.md` | 技术长文，16 章 | 1641 行 / 25798 汉字 / 18 表 / 27 代码块 / 30 文献 | 完成 |
| `wechat-series/part1.md` | 公众号上篇源稿 | 1985 汉字 / 1 表 / 3 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part2.md` | 公众号中篇源稿 | 2178 汉字 / 4 表 / 4 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part3.md` | 公众号下篇源稿 | 1835 汉字 / 4 表 / 3 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part4.md` | 公众号终篇源稿 | 2010 汉字 / 3 表 / 0 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part1–4.html` | 内联样式 HTML，可直接粘贴 | 22.6 / 32.4 / 33.8 / 28.3 KB | 完成 |
| `wechat-series/images/fig01–08.svg` | 8 张配图矢量源文件 | 3.9–5.8 KB / 张 | 完成 |
| `wechat-series/images/fig01–08.png` | 8 张配图 2x PNG | 1500px 宽，94–147 KB | 完成 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | 12 KB | 可用 |
| `wechat-series/make_diagrams.py` | 生成 8 张 SVG 配图 | 约 12 KB | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | 1.7 KB | 可用 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、构建方法 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |

公众号四篇合计约 **8008 汉字**、**12 张表**、**10 个代码块**、**8 张图**、**32 条文献**（各篇独立列出，存在少量重复）。

## 3. 内容结构

### 3.1 技术长文

`RLVR技术详解.md` 是项目的原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | SFT 的局限、RLHF/RLAIF 的奖励代理问题、可验证奖励的价值、四个核心问题 |
| 二、定义 | RL 要素映射、Verifiable Rewards、LLM 的角色、RLVR 作为方法家族 |
| 三、方法对比 | SFT / RLHF / RLAIF / RLVR 的信号、成本、任务、优缺点 |
| 四、训练流程 | 数据准备、Rollout、Verifier、Reward、PPO/GRPO/REINFORCE/DPO、评估 |
| 五、Verifier | 规则型、答案型、执行型、符号型、模型辅助型；质量要求与常见问题 |
| 六、奖励设计 | 二值、分级、过程、结果、KL 惩罚、Reward Hacking |
| 七、数学 | 数据设计、答案归一化、等价性验证、奖励、常见问题 |
| 八、代码 | 样本格式、测试分层、沙箱、奖励、常见问题 |
| 九、结构化与工具 | JSON、SQL、Tool Calling、Agent 任务的验证维度 |
| 十、工程架构 | 八模块、数据流、模块契约、工程要点 |
| 十一、伪代码 | 简化 RLVR 训练循环与关键逻辑解释 |
| 十二、评估指标 | 任务、推理、稳定性、安全、工程效率五组指标 |
| 十三、优势与局限 | 6 条优势、8 条局限，每条附技术解释和工程建议 |
| 十四、常见误区 | 10 个误区、危险原因、正确做法 |
| 十五、未来趋势 | 过程奖励、形式化、Agent、多验证器、长程任务等 |
| 十六、总结 | 6 点结论 + 15 条工程落地建议 |

长文适合作为完整参考，不参与公众号构建。

### 3.2 公众号四篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 上篇 | RLVR 技术详解（一）：为什么“答案对不对”比“回答像不像”更重要？ | SFT 天花板、RLHF/RLAIF 局限、可验证奖励、最小例子、定义、方法对比 | 图 1–2 | 8 |
| 中篇 | RLVR 技术详解（二）：训练流程、验证器与奖励设计 | 数据、Rollout、五类 Verifier、质量要求、奖励、过程奖励、Reward Hacking | 图 3–4 | 8 |
| 下篇 | RLVR 技术详解（三）：数学、代码、工具调用怎么构建奖励 | 数学归一化、代码测试与沙箱、JSON/SQL/工具/Agent、八模块架构、伪代码 | 图 5–6 | 8 |
| 终篇 | RLVR 技术详解（四）：评估、误区与落地建议 | 评估指标、优势局限、十个误区、未来趋势、15 条落地建议 | 图 7–8 | 8 |

公众号版是对长文的压缩改写，不是逐段搬运。四篇各自独立成文，结尾有连载承接。

## 4. 公众号适配方式

原长文约 2.58 万汉字，单篇公众号会过长，因此拆成 4 篇，每篇约 1800–2200 汉字。

已做的移动端适配：

- 表格最多 3 列，单元格文字尽量短；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落控制在 2–5 行，避免文字墙；
- 每篇 2 张配图，共 8 张；
- 无外链、无 `<style>`、无 class；
- HTML 全部内联样式，可直接粘贴；
- 430px 手机视口下，表格、代码块、图片均无横向溢出。

## 5. 配图清单

| 图 | 文件 | 放置位置 | 内容 | PNG 尺寸 |
| --- | --- | --- | --- | --- |
| 图 1 | `images/fig01-reward-spectrum.png` | 上篇 §02 末尾 | 从 SFT 到 RLVR 的奖励信号演进 | 1500×860 |
| 图 2 | `images/fig02-rlvr-loop.png` | 上篇 §05 末尾 | RLVR 的最小闭环 | 1500×820 |
| 图 3 | `images/fig03-training-flow.png` | 中篇开头 | RLVR 的七步训练流程 | 1500×1140 |
| 图 4 | `images/fig04-verifier-funnel.png` | 中篇 §03 末尾 | Verifier 的四层漏斗 | 1500×940 |
| 图 5 | `images/fig05-task-matrix.png` | 下篇 §03 末尾 | 不同任务的验证方式 | 1500×1120 |
| 图 6 | `images/fig06-architecture.png` | 下篇 §04 末尾 | RLVR 系统架构 | 1500×1000 |
| 图 7 | `images/fig07-eval-layers.png` | 终篇 §01 末尾 | 评估要看四层 | 1500×960 |
| 图 8 | `images/fig08-roadmap.png` | 终篇 §05 开头 | RLVR 落地三阶段 | 1500×800 |

PNG 是 750px 画布的 2x 渲染产物，手机上显示约 390px。正文图注使用纯斜体段落，构建后渲染成居中小字。

**已知取舍**：图内正文在 390px 宽度下偏小，适合配合正文阅读或点击放大；如果后续要提升手机端可读性，应减少图内文字、增大字号，而不是继续加内容。

## 6. 参考文献

- 长文：30 条，位于文末 `## 参考文献`。
- 公众号：每篇 8 条，共 32 条，各篇独立，少量重复。
- 只写真实存在的论文、标准或报告；预印本保留 arXiv 编号。
- 少量预印本（如 Spurious Rewards）只列标题和 arXiv 编号，未列作者；投稿前建议再核对一次。
- 公众号版不加外链，只保留作者、标题、会议/期刊或 arXiv 编号。

## 7. 构建与验证

### 7.1 重新生成公众号 HTML

```bash
cd wechat-series
python3 build_wechat.py
```

依赖：`pygments`。

### 7.2 重新生成配图

```bash
cd wechat-series

# 生成 8 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`playwright`（Chromium）。如果只手动改某一两张 SVG，不要运行 `make_diagrams.py`，否则会被覆盖。

### 7.3 430px 手机检查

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
        page.wait_for_timeout(150)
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

当前基线：

```text
part1.html: images [1500, 1500], overflow 0, links 0, classes 0, bodyScroll 430
part2.html: images [1500, 1500], overflow 0, links 0, classes 0, bodyScroll 430
part3.html: images [1500, 1500], overflow 0, links 0, classes 0, bodyScroll 430
part4.html: images [1500, 1500], overflow 0, links 0, classes 0, bodyScroll 430
```

### 7.4 快速统计

```bash
cd wechat-series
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
part1.md: 1985 汉字 / 2 图 / 8 文献
part2.md: 2178 汉字 / 2 图 / 8 文献
part3.md: 1835 汉字 / 2 图 / 8 文献
part4.md: 2010 汉字 / 2 图 / 8 文献
```

## 8. Git 状态

- 当前分支：`dev_blog_20261116`；主分支：`master`。
- RLVR 目录已提交，交接时最新提交：`86dabb7 RLVR技术详解初版`（2026-11-20）。
- `rlvr/` 工作区当前有 3 处未提交改动：新增 `HANDOFF.md`、`CLAUDE.md`，以及 `wechat-series/README.md` 增加项目级文档链接。
- 工作区其他目录（`cot/`、`rsi/` 等）有未跟踪文件，不属于本项目范围。
- 不要自动提交或推送；需要时先确认提交范围和提交信息。

### 8.1 最近变更

- 2026-11-20：完成技术长文 16 章，提交 `86dabb7 RLVR技术详解初版`。
- 2026-11-20：完成公众号四篇连载、8 张配图、四篇内联样式 HTML。
- 2026-11-20：新增 `HANDOFF.md`、`CLAUDE.md`，并在 `wechat-series/README.md` 增加项目级文档链接。

## 9. 待办

### P0：发布前必须完成

1. **真实公众号粘贴测试**：把 `part1–4.html` 分别粘贴到公众号编辑器，检查标题、表格、代码块、图片和图注。
2. **手动上传配图**：如果粘贴时图片没有自动带入，按 `README.md` 的配图清单上传 `images/` 下的 PNG。
3. **终审长文与四篇公众号**：检查事实、术语、参考文献编号、错别字和段落节奏。
4. **确认连载标题与封面文案**：README 已给出四篇标题和封面短句，可按发布节奏微调。

### P1：发布体验

5. **设计 4 张封面图**：当前没有封面；建议统一视觉风格，突出“可验证奖励”“验证器”“代码测试”“评估闭环”。
6. **确定发布节奏**：四篇可一次性发布，也可按每周一篇连载；每篇结尾已有承接语。
7. **准备朋友圈/社群文案**：可从每篇的“一句话结论”提炼。

### P2：内容增强

8. **长文是否加配图**：当前 8 张图只用于公众号；如果博客站也需要，可复用 `images/`，在长文对应章节插入。
9. **补充真实实验数据**：当前所有数字都是量级示意；如果团队有内部实验结果，可另写一篇“实测版”，不要直接改这篇的定性结论。
10. **补充更多任务案例**：如真实 SQL 权限模型、工具调用 mock 与真实环境一致性、Agent 长程任务。

## 10. 已知限制

- **图内文字偏小**：750px 画布在手机上显示约 390px，图内 14–15px 文字约 7–8px；适合配合正文阅读或点击放大。后续优化应减少图内文字、增大字号。
- **没有封面图**：四篇均无封面，需要单独设计。
- **未做真实公众号粘贴测试**：HTML 已做 430px 浏览器检查，但公众号编辑器可能对表格、代码块和图片有额外处理。
- **数字均为示意**：文中准确率、延迟、成本、样本量不是任何模型或产品的实测基准。
- **研究结论有争议**：15.12 节关于 pass@k 覆盖和“随机奖励也能提升”的讨论来自预印本，文中已标注不确定性，不要外推为定论。
- **LLM Judge 被归为弱验证**：文中明确不把 Judge 当客观验证器；如果后续要写“Judge 校准”专篇，需要补充校准方法和数据。
- **参考文献少量未列作者**：个别预印本只列标题和 arXiv 编号，投稿前建议核对。
- **长文无图**：长文只有文字流程图和表格；公众号的 8 张图尚未回填长文。

## 11. 编辑决策记录

1. **为什么拆四篇**：长文 2.58 万汉字，单篇公众号完读率低；四篇每篇 1800–2200 汉字，适合手机阅读和连载。
2. **为什么每篇 2 张图**：一张机制图 + 一张结构/流程/评估图，既能图文结合，又不至于让配图淹没正文。
3. **为什么表格最多 3 列**：4 列在 430px 手机上会挤，3 列是可读性上限。
4. **为什么代码行宽 ≤50 ASCII**：公众号正文宽度有限，超过 50 字符会换行或横向滚动。
5. **为什么无外链**：公众号会限制或剥离外链；参考文献只保留可检索信息。
6. **为什么强调验证器优先**：RLVR 的奖励来自验证器，验证器的假阳性会被策略放大；这是项目最核心的工程判断。
7. **为什么把 LLM Judge 归为弱验证**：Judge 有位置、长度、自我偏好和提示注入风险，不能当作客观正确性判据。
8. **为什么数字都标“示意”**：没有做统一 benchmark，避免把工程经验伪装成实测结论。
9. **为什么保留研究争议**：pass@k 覆盖和 spurious rewards 的讨论能提醒读者不要只看训练奖励，但必须标注“预印本、仍有争议”。

## 12. 发布检查清单

- [ ] 四篇标题、导语、连载承接语通读一遍；
- [ ] 每篇一级标题 1 个，章节编号 `## 01 | …` 连续；
- [ ] 表格不超过 3 列，手机 430px 下无横向滚动；
- [ ] 代码块行宽 ≤50 ASCII，无溢出；
- [ ] 每篇 2 张图，图片清晰，图注在图片下方；
- [ ] 图片已上传到公众号素材库，正文引用正常；
- [ ] 无外链、无 `<style>`、无 class；
- [ ] 参考文献编号连续，条目真实；
- [ ] 手机预览完整读完，确认段落节奏；
- [ ] 封面、摘要、作者署名、原创声明已配置；
- [ ] 发布前备份 `part1–4.html` 和 `images/`。
