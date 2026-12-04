# CLAUDE.md — LoRA 与 PEFT 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《LoRA 与 PEFT 技术详解：从低秩适配到 QLoRA 与参数高效微调全景》**。面向有 Transformer、监督微调和大模型推理基础，正在做领域适配、多任务微调或模型服务化的工程师与算法同学。要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- 全量微调的成本不只是权重，而是权重、梯度、FP32 主权重和 Adam 状态；
- LoRA 用低秩分解把权重更新压成两个小矩阵，合并后推理零额外延迟；
- QLoRA 用 NF4、双重量化和分页优化器，把 65B 微调门槛降到单张 48GB；
- 不同 PEFT 方法交换的是容量、显存、推理开销和工程复杂度；
- 选型看场景和评估，不看参数排行榜。

项目有两条交付线：

| 版本 | 文件 | 规模 | 用途 |
|---|---|---|---|
| 技术长文 | `LoRA与PEFT技术详解.md` | 1455 行 / 12671 汉字 / 26 表 / 40 代码块 / 24 文献 | 原始深度版，结构最完整 |
| 公众号连载 | `wechat-series/part1–6.md/html` | 7818 汉字 / 19 表 / 27 代码块 / 16 图 / 36 文献 | 移动端发布版，六篇 |

## 2. 当前状态

**内容已完成，处于「待真实公众号粘贴测试 / 待封面 / 待提交」阶段。**

- 长文：12 章 + 3 个附录 + 参考文献，覆盖引言、问题定义、LoRA 原理、工程实现、QLoRA、其他 PEFT、对比选型、7B 实战、高级主题、误区、趋势、总结、术语表、配置速查、target_modules 对照。
- 公众号：6 篇连载，每篇 2–3 张配图，文末有独立参考文献；已做移动端排版，HTML 为内联样式。
- 配图：16 张 SVG 源文件 + 16 张 1500×860 PNG，已逐张检查；图内最小字号 11px；NF4 图使用 16 桶。
- 参考文献：长文 24 条；公众号 5 / 6 / 5 / 4 / 8 / 8，共 36 条。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：当前分支 `dev_blog_20261128`；`peft/` 整个目录尚未提交。

## 3. 文件地图

```text
peft/
├── LoRA与PEFT技术详解.md              # 技术长文（唯一长文源稿）
├── HANDOFF.md                         # 人类可读的项目交接
├── CLAUDE.md                          # 本文件
└── wechat-series/
    ├── README.md                      # 公众号发布说明、封面文案、配图清单
    ├── part1.md / part1.html          # 第一篇：全量微调为什么越来越贵
    ├── part2.md / part2.html          # 第二篇：LoRA 的低秩魔法
    ├── part3.md / part3.html          # 第三篇：LoRA 工程落地与数据策略
    ├── part4.md / part4.html          # 第四篇：QLoRA 如何把 65B 塞进 48GB
    ├── part5.md / part5.html          # 第五篇：Adapter、Prefix、DoRA 怎么选
    ├── part6.md / part6.html          # 第六篇：7B 实战、评估与避坑
    ├── build_wechat.py                # Markdown → 内联样式 HTML
    ├── make_diagrams.py               # 生成 16 张 SVG 配图
    ├── render_diagrams.py             # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-training-memory.svg/.png
        ├── fig02-peft-spectrum.svg/.png
        ├── fig03-base-vs-adapters.svg/.png
        ├── fig04-lora-decomposition.svg/.png
        ├── fig05-lora-params.svg/.png
        ├── fig06-lora-merge.svg/.png
        ├── fig07-engineering-pipeline.svg/.png
        ├── fig08-deployment.svg/.png
        ├── fig09-qlora-stack.svg/.png
        ├── fig10-nf4-vs-int4.svg/.png
        ├── fig11-qlora-memory.svg/.png
        ├── fig12-other-methods.svg/.png
        ├── fig13-decision-tree.svg/.png
        ├── fig14-cost-model.svg/.png
        ├── fig15-practical-loop.svg/.png
        └── fig16-evaluation.svg/.png
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–6.html`
- `wechat-series/images/fig01–16.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`LoRA与PEFT技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part6.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`wechat-series/make_diagrams.py`。优先改脚本重新生成 SVG，不要直接改 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：7B 模型仅权重、梯度、优化器就约 110GB。*`，构建器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须恰好是 `参考文献`，构建器才会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# PEFT 微调（一）…` 到 `# PEFT 微调（六）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十二、…`，附录为 `# 附录 A/B/C`；子节为 `## x.y`。
- **发布元数据**：`wechat-series/README.md` 维护发布顺序、封面文案、配图清单和排版约束。

## 5. 常用命令

```bash
cd peft/wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 16 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

### 5.1 快速统计

```bash
cd peft/wechat-series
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
part1.md: 1273 汉字 / 3 表 / 3 代码块 / 3 图 / 5 文献
part2.md: 1276 汉字 / 5 表 / 6 代码块 / 3 图 / 6 文献
part3.md: 1240 汉字 / 3 表 / 9 代码块 / 2 图 / 5 文献
part4.md: 1264 汉字 / 3 表 / 3 代码块 / 3 图 / 4 文献
part5.md: 1368 汉字 / 2 表 / 2 代码块 / 3 图 / 8 文献
part6.md: 1397 汉字 / 3 表 / 4 代码块 / 2 图 / 8 文献
合计：7818 汉字 / 19 表 / 27 代码块 / 16 图 / 36 文献
```

### 5.2 430px 手机宽度检查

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

### 5.3 代码行宽检查

```bash
cd peft/wechat-series
python3 - <<'PY'
import re, unicodedata
from pathlib import Path

def width(s):
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in s)

for p in sorted(Path(".").glob("part*.md")):
    inside = False
    for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
        if line.strip().startswith("```"):
            inside = not inside
            continue
        if inside and width(line) > 50:
            print(p.name, i, width(line), line)
PY
```

期望输出：为空。

## 6. 修改指南

### 6.1 改长文

1. 只改 `LoRA与PEFT技术详解.md`；
2. 保持 12 章 + 3 附录结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点或数字，同步检查公众号六篇是否需要更新；
5. 长文中的性能/显存数字必须保留“假设 / 估算”口径，不要把数量级估算写成实测结论。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 在 `peft/wechat-series/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 `make_diagrams.py` 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `make_diagrams.py`，重新生成 SVG；不要直接改 PNG；
2. 在 `peft/wechat-series/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 运行 `python3 build_wechat.py` 重新生成 HTML（图片路径不变时非必须，但发布前建议跑一遍）；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 16 张 SVG；如果手改了某张 SVG，跳过它。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。
- 图内最小字号 11px；不要再往图里塞长句，优先减少文字。
- 画布固定 750px 宽，PNG 是 1500px 宽（2x），手机显示约 390px。
- 当前所有图高度 430px，PNG 为 1500×860。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议/期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：5 / 6 / 5 / 4 / 8 / 8，共 36；长文 24。

### 6.5 改标题与封面文案

- 公众号标题格式：`PEFT 微调（一）：…` 到 `PEFT 微调（六）：…`；
- 标题保持单行，**不要在 H1 里加 `<br>`**，让公众号编辑器按宽度自动换行；
- 封面文案在 `wechat-series/README.md` 的「建议发布顺序」一节，改标题时同步改封面文案；
- 封面图尚未制作，建议 2.35:1，沿用蓝、橙、紫、红四色体系。

### 6.6 改代码块样式

- 代码块统一由 `build_wechat.py` 的 `render_code()` 生成；
- 当前输出是单个 `<section>` + `background-color:#272822` + `color:#f8f8f2` + `white-space:pre-wrap` + `<br>`；
- **不要改回 `<pre>` / `<code>`**：微信编辑器会剥离它们的背景，导致代码块变白底；
- 行内代码使用 `<span style="...">`，不要用 `<code>`；
- 改完一定用 430px 检查 `pre=0`、`code=0`。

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
- **`build_wechat.py` 的 `PARTS` 固定为 `part1`–`part6`**：增删篇目时要同步改 `PARTS`、README 和 HANDOFF。
- **代码块不要用 `<pre>` / `<code>`**：微信会丢黑底；用 `<section>` + `background-color` + `<br>`。

## 8. 验证清单与基线

发布或提交前至少跑一遍：

- [ ] `python3 build_wechat.py` 无报错，六个 HTML 全部重写；
- [ ] 每篇 2–3 张图，`naturalWidth` 均为 1500；
- [ ] 每篇有 `## 参考文献`，编号从 1 连续；
- [ ] 430px 视口下无横向滚动，表格和代码块无溢出；
- [ ] HTML 中 `links = 0`、`classes = 0`；
- [ ] HTML 中 `pre = 0`、`code = 0`；
- [ ] 标题无 `<br>`；
- [ ] 代码行宽 ≤ 50 个 ASCII 字符；
- [ ] 表格 ≤ 3 列；
- [ ] 术语一致：PEFT、LoRA、QLoRA、NF4、双重量化、分页优化器、adapter、merge、rank、alpha、target modules、DoRA、Adapter、Prefix Tuning、Prompt Tuning、IA³、BitFit；
- [ ] 数字口径一致：16 字节/参数；7B≈110GB；13B≈210GB；70B≈1.1TB；7B BF16 基座 14GB；4-bit 3.5GB；65B 130GB→32.5GB；双重量化省 0.373 bit/参数；65B 单张 48GB；r=16 全线性层≈40M/0.6%；q/v r=8≈4.2M/0.06%；
- [ ] 图注编号与 `README.md` 配图清单一致；
- [ ] 截图检查每张 PNG，无文字重叠、文本溢出、箭头压框。

当前基线：

```text
长文：1455 行 / 12671 汉字 / 26 表 / 40 代码块 / 24 文献
公众号：7818 汉字 / 19 表 / 27 代码块 / 16 图 / 36 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：16 张，1500×860，naturalWidth=1500
```

## 9. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>` 背景、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **没有封面图**：六篇都缺封面，发布前需要补，建议 2.35:1。
3. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
4. **数字多为估算**：显存、参数占比、训练速度都是量级示意，文内已标注假设；发布前抽查关键数字。
5. **图内小字**：手机端部分图需要点击放大；如果反馈阅读困难，优先减少图内文字，不要继续塞长句。
6. **Git 未提交**：当前分支 `dev_blog_20261128`，`peft/` 整个目录尚未入库。
7. **根 README 未索引**：`ai-tech-blog/README.md` 目前只有一句话，可选择性补上 `peft` 条目。
8. **没有单篇合集版**：与 RAG 专题不同，本次只做了六篇连载；如果需要一次性长文，可另做单篇压缩版。
9. **图片是本地相对路径**：粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。
10. **`.DS_Store`**：`peft/` 和 `wechat-series/` 下如出现 `.DS_Store`，可删除或加入 `.gitignore`。

## 10. 决策记录

- **为什么拆 6 篇而不是 3 篇或 8 篇**：长文约 1.27 万汉字，3 篇每篇 4000+ 字，手机阅读压力大；8 篇又太碎。6 篇每篇约 1200–1400 字，适合连载。
- **为什么每篇 2–3 张图**：一篇约 1300 字配 2–3 张图，图文比约 1:500–1:700；图太多会打断阅读，太少会变成文字墙。
- **为什么表格最多 3 列**：4 列在 430px 手机上必然拥挤；构建器的 4 列等分策略不可控。
- **为什么代码块用 `<section>` 而不是 `<pre>`**：微信编辑器会剥离 `<pre>` / `<code>` 的背景，导致黑底丢失；`<section>` + `background-color` + `<br>` 是目前更稳的兼容方案。
- **为什么行内代码用 `<span>`**：和代码块同理，避免 `<code>` 标签被编辑器改写。
- **为什么保留独立参考文献**：公众号单篇会被单独转发，读者不一定看得到其他篇；每篇自带文献更完整，少量重复可接受。
- **为什么长文和公众号不自动同步**：受众和篇幅不同，自动拆分会产生大量半成品段落；独立改写质量更高，但需要人工维护一致性。
- **为什么图片用 SVG + 2x PNG**：SVG 便于修改，PNG 在公众号中兼容性更好；750px 画布 2x 渲染后为 1500px，手机显示约 390px。
- **为什么长文加附录**：术语表、配置速查和 target_modules 对照是高频查询内容，放在文末比正文重复解释更实用。

## 11. 下一步

按优先级：

1. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程，确认代码块黑底、表格、图片、图注和参考文献样式。
2. **补六张封面**：2.35:1，文案用 `wechat-series/README.md` 中的六条。
3. **手机预览**：在真实手机上检查表格、代码块、图片和段落密度。
4. **终审数字与文献**：重点核对显存账本、QLoRA 65B/48GB、NF4 双重量化 0.373 bit/参数，以及 24 条长文文献。
5. **提交 Git**：先提交 `peft/` 正文、脚本和文档，再提交 HTML、PNG；排除无关的 `.DS_Store`。
6. **更新根 README**（可选）：把 `peft` 加入 `ai-tech-blog/README.md` 的项目索引。
7. **单篇合集版**（可选）：如果读者更偏好一次性长文，可从六篇合并一版。
8. **收集反馈**：如果图 1/4/10/13 阅读困难，优先减少图内文字；如果某篇偏短，补一个小节而不是加长段落。
