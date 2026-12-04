# LoRA 与 PEFT — 项目交接

> **交接日期**：2026-12-02
> **当前状态**：技术长文、六篇公众号连载、16 张配图和全部 HTML 均已完成；待真实公众号粘贴测试、封面设计和 Git 提交
> **适用对象**：内容维护者、发布运营、接手的工程师

## 1. 项目一句话

一个面向大模型微调、领域适配和多任务服务工程师的中文技术博客，主题是 **《LoRA 与 PEFT 技术详解：从低秩适配到 QLoRA 与参数高效微调全景》**。

核心观点：

- 全量微调的成本不只是权重，而是权重、梯度、FP32 主权重和 Adam 状态；
- LoRA 用低秩分解把权重更新压成两个小矩阵，合并后推理零额外延迟；
- QLoRA 用 NF4、双重量化和分页优化器，把 65B 微调门槛降到单张 48GB；
- 不同 PEFT 方法交换的是容量、显存、推理开销和工程复杂度；
- 选型看场景和评估，不看参数排行榜。

项目有两条交付线：

1. **技术长文**：约 1.27 万汉字，12 章 + 3 个附录，适合博客站、知识库、内部培训；
2. **公众号六篇连载**：约 7800 汉字，移动端排版，每篇 2–3 张配图、独立参考文献。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `LoRA与PEFT技术详解.md` | 技术长文，12 章 + 3 附录 + 参考文献 | 1455 行 / 12671 汉字 / 26 表 / 40 代码块 / 24 文献 | 完成，未提交 |
| `wechat-series/part1.md` | 第一篇：全量微调为什么越来越贵 | 1273 汉字 / 3 表 / 3 代码块 / 3 图 / 5 文献 | 完成 |
| `wechat-series/part2.md` | 第二篇：LoRA 的低秩魔法 | 1276 汉字 / 5 表 / 6 代码块 / 3 图 / 6 文献 | 完成 |
| `wechat-series/part3.md` | 第三篇：LoRA 工程落地与数据策略 | 1240 汉字 / 3 表 / 9 代码块 / 2 图 / 5 文献 | 完成 |
| `wechat-series/part4.md` | 第四篇：QLoRA 如何把 65B 塞进 48GB | 1264 汉字 / 3 表 / 3 代码块 / 3 图 / 4 文献 | 完成 |
| `wechat-series/part5.md` | 第五篇：Adapter、Prefix、DoRA 怎么选 | 1368 汉字 / 2 表 / 2 代码块 / 3 图 / 8 文献 | 完成 |
| `wechat-series/part6.md` | 第六篇：7B 实战、评估与避坑 | 1397 汉字 / 3 表 / 4 代码块 / 2 图 / 8 文献 | 完成 |
| `wechat-series/part1–6.html` | 六篇内联样式 HTML | 20 / 26 / 35 / 21 / 24 / 28 KB | 完成，生成物 |
| `wechat-series/images/fig01–16.svg` | 16 张配图矢量源文件 | 每张约 3–8 KB | 完成 |
| `wechat-series/images/fig01–16.png` | 16 张配图 2x PNG | 1500×860 | 完成，生成物 |
| `wechat-series/make_diagrams.py` | 生成 16 张 SVG 配图 | — | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | — | 可用 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | `PARTS = part1–part6` | 可用 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、构建方法 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |

六篇合计约 **7818 汉字**、**19 张表**、**27 段代码/公式块**、**16 张图**、**36 条文献**（各篇独立列出，存在少量重复）。

## 3. 内容结构

### 3.1 技术长文

`LoRA与PEFT技术详解.md` 是原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | 全量微调显存账本、存储与多任务成本、PEFT 边界 |
| 二、问题定义与分类 | 形式化、四类方法、五个评价维度、参数不等于显存 |
| 三、LoRA 原理 | 低秩假设、B×A、初始化、参数量、反向、合并、秩/alpha/模块、与全量差异 |
| 四、LoRA 工程实现 | 从零实现、PEFT 配置、训练参数、保存合并、多适配器、部署形态、数据策略 |
| 五、QLoRA 原理 | NF4、双重量化、分页优化器、显存账本、配置、部署、局限 |
| 六、其他 PEFT 方法 | Adapter、Prefix、Prompt、IA³、BitFit、DoRA、变体 |
| 七、对比与选型 | 统一对比表、场景选型、成本模型、不该用 PEFT 的场景 |
| 八、7B 实战 | 环境、数据、LoRA/QLoRA 配置、训练、评估、合并部署、排错、实验记录 |
| 九、高级主题 | 多 LoRA 服务、任务算术、自适应秩、量化、DPO、长上下文/MoE、安全 |
| 十、常见误区 | 10 个误区 |
| 十一、未来趋势 | 服务化、自适应秩、量化融合、多模态、标准化 |
| 十二、总结 | 五条核心结论 |
| 附录 A/B/C | 术语表、配置速查、常见模型 target_modules |

长文适合作为完整参考，不参与公众号构建。

### 3.2 公众号六篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 第一篇 | PEFT 微调（一）：全量微调为什么越来越贵？ | 16 字节/参数账本、7B/13B/70B、存储与多任务、PEFT 四类方法、五个维度、参数不等于显存、边界 | 图 1–3 | 5 |
| 第二篇 | PEFT 微调（二）：LoRA 的低秩魔法 | 低秩假设、B×A、零初始化、参数量、反向、合并、秩/alpha/target modules、与全量差异 | 图 4–6 | 6 |
| 第三篇 | PEFT 微调（三）：LoRA 工程落地与数据策略 | 最小 LoRA 层、PEFT 配置、训练参数、保存合并、多适配器、部署形态、数据与训练策略 | 图 7–8 | 5 |
| 第四篇 | PEFT 微调（四）：QLoRA 如何把 65B 塞进 48GB | NF4、双重量化、分页优化器、显存账本、配置、部署路径、局限 | 图 9–11 | 4 |
| 第五篇 | PEFT 微调（五）：Adapter、Prefix、DoRA 怎么选？ | Adapter、Prefix、Prompt、IA³、BitFit、DoRA、变体、横向对比、选型树、成本三本账 | 图 12–14 | 8 |
| 第六篇 | PEFT 微调（六）：7B 模型实战、评估与避坑 | 数据格式、LoRA/QLoRA 配置、训练参数、评估六层、排错、五个误区、趋势与总结 | 图 15–16 | 8 |

公众号版是独立压缩改写，不是从长文自动拆分；每篇独立成文，结尾有承接。

## 4. 公众号适配方式

长文约 1.27 万汉字，拆成 6 篇，每篇约 1200–1400 汉字。

已做的移动端适配：

- 表格最多 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落控制在 2–5 行；
- 每篇 2–3 张配图，共 16 张；
- 无外链、无 `<style>`、无 class；
- HTML 全部内联样式；
- 代码块改为 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景；
- 行内代码改为 `<span>`，同样避免被剥离背景；
- 430px 手机视口下，表格、代码块、图片均无横向溢出。

**代码块兼容说明**：公众号编辑器会剥离 `<pre>` / `<code>` 的背景样式，导致代码块粘贴后变白底。`build_wechat.py` 的 `render_code()` 输出单个 `<section>`，把 `background-color:#272822`、`color:#f8f8f2`、`white-space:pre-wrap` 和字体样式都放在同一个 section 上，并用 `<br>` 显式保留换行。不要改回 `<pre>`。

## 5. 配图清单

| 图 | 文件 | 位置 | 内容 |
| --- | --- | --- | --- |
| 图 1 | `images/fig01-training-memory.png` | 第一篇 §01 | 16 字节/参数账本 |
| 图 2 | `images/fig03-base-vs-adapters.png` | 第一篇 §02 | 全量 vs 基座 + 适配器 |
| 图 3 | `images/fig02-peft-spectrum.png` | 第一篇 §03 | PEFT 方法光谱 |
| 图 4 | `images/fig04-lora-decomposition.png` | 第二篇 §01 | LoRA B×A 分解 |
| 图 5 | `images/fig05-lora-params.png` | 第二篇 §03 | 参数量对比 |
| 图 6 | `images/fig06-lora-merge.png` | 第二篇 §05 | 训练两条路、推理一条路 |
| 图 7 | `images/fig07-engineering-pipeline.png` | 第三篇 §01 | LoRA 工程流水线 |
| 图 8 | `images/fig08-deployment.png` | 第三篇 §05 | 三种部署形态 |
| 图 9 | `images/fig09-qlora-stack.png` | 第四篇 §01 | QLoRA 三件套 |
| 图 10 | `images/fig10-nf4-vs-int4.png` | 第四篇 §02 | NF4 vs INT4 分桶 |
| 图 11 | `images/fig11-qlora-memory.png` | 第四篇 §05 | BF16 vs 4-bit 显存 |
| 图 12 | `images/fig12-other-methods.png` | 第五篇 §01 | 其他 PEFT 方法 |
| 图 13 | `images/fig13-decision-tree.png` | 第五篇 §04 | 选型决策树 |
| 图 14 | `images/fig14-cost-model.png` | 第五篇 §05 | 成本三本账 |
| 图 15 | `images/fig15-practical-loop.png` | 第六篇 §01 | 7B 实战流程 |
| 图 16 | `images/fig16-evaluation.png` | 第六篇 §02 | 评估六层 |

PNG 是 750px 画布的 2x 渲染产物，1500×860。正文图注使用纯斜体段落，构建后渲染成居中小字。图内最小字号 11px。

## 6. 参考文献

- 长文：24 条，位于文末。
- 六篇连载：5 / 6 / 5 / 4 / 8 / 8，共 36 条，各篇独立，少量重复。
- 只写真实存在的论文、会议或预印本；预印本保留 arXiv 编号。
- 公众号版不加外链，只保留作者、标题、会议/期刊或 arXiv 编号。
- 已核对 LoRA、QLoRA、DoRA、LoRA Learns Less and Forgets Less、LEGO 合并等条目；LEGO 论文作者和会议已修正为 Zhao 等，ICLR 2025。

## 7. 构建与验证

### 7.1 重新生成公众号 HTML

```bash
cd peft/wechat-series
python3 build_wechat.py
```

依赖：`pygments`。

### 7.2 重新生成配图

```bash
cd peft/wechat-series

# 生成 16 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`playwright`（Chromium）。

### 7.3 430px 手机宽度检查

```bash
cd peft/wechat-series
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
          images: [...document.querySelectorAll('img')].map(i => i.naturalWidth),
          tableOverflow: [...document.querySelectorAll('table')]
            .filter(t => t.scrollWidth > t.clientWidth + 1).length,
          links: document.querySelectorAll('a').length,
          classes: document.querySelectorAll('[class]').length,
          bodyScroll: document.body.scrollWidth,
          h1: document.querySelectorAll('h1').length,
          pre: document.querySelectorAll('pre').length,
          code: document.querySelectorAll('code').length
        })""")
        print(f.name, info)
    b.close()
PY
```

期望值：每篇 2–3 张图，`naturalWidth=1500`；表格无溢出；`links=0`、`classes=0`；`bodyScroll=430`；`h1=1`；`pre=0`、`code=0`。

## 8. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **没有封面图**：六篇都缺封面，发布前需要补，建议 2.35:1。
3. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
4. **数字多为估算**：显存、参数占比、训练速度都是量级示意，文内已标注假设；发布前抽查关键数字。
5. **图内小字**：手机端部分图需要点击放大；如果反馈阅读困难，优先减少图内文字，不要继续塞长句。
6. **Git 未提交**：当前分支 `dev_blog_20261128`，`peft/` 整个目录尚未入库。
7. **根 README 未索引**：`ai-tech-blog/README.md` 目前只有一句话，可选择性补上 `peft` 条目。
8. **没有单篇合集版**：与 RAG 专题不同，本次只做了六篇连载；如果需要一次性长文，可另做单篇压缩版。
9. **图片是本地相对路径**：粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。

## 9. 下一步

按优先级：

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补六张封面**：2.35:1，文案用 `wechat-series/README.md` 中的六条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对显存账本、QLoRA 65B/48GB、NF4 双重量化 0.373 bit/参数，以及 24 条长文文献。
5. **提交 Git**：先提交 `peft/` 正文、脚本和文档，再提交 HTML、PNG；排除无关的 `.DS_Store`。
6. **更新根 README**（可选）：把 `peft` 加入 `ai-tech-blog/README.md` 的项目索引。
7. **单篇合集版**（可选）：如果读者更偏好一次性长文，可从六篇合并一版。

## 10. 交接建议

- 先读 `CLAUDE.md` 第 4 节「唯一事实来源」，再改内容。
- 改正文只改 `.md`，不要直接改 `.html`；改图优先改 `make_diagrams.py`，不要直接改 PNG。
- 每次改完至少跑一遍 `build_wechat.py` 和 430px 检查。
- 发布前按 `CLAUDE.md` 第 8 节清单逐项确认。
