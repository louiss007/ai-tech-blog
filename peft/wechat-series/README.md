# PEFT 微调 — 公众号连载版

本目录是《LoRA 与 PEFT 技术详解：从低秩适配到 QLoRA 与参数高效微调全景》的公众号适配版，共六篇连载，附可直接粘贴的 HTML。

原始技术长文见 `../LoRA与PEFT技术详解.md`，约 1.26 万汉字；公众号版压缩改写为约 7800 汉字，拆成六篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
|---|---|---|
| `part1.md` / `part1.html` | 全量微调的显存账本、存储成本、PEFT 分类、参数不等于显存 | 1300 字，3 表，3 图，5 文献 |
| `part2.md` / `part2.html` | LoRA 低秩假设、B×A 分解、参数量、反向、合并、秩/alpha/模块 | 1300 字，5 表，3 图，6 文献 |
| `part3.md` / `part3.html` | 最小 LoRA 层、PEFT 配置、训练参数、保存合并、多适配器、数据策略 | 1200 字，3 表，2 图，5 文献 |
| `part4.md` / `part4.html` | QLoRA 三件套、NF4、双重量化、分页优化器、显存账本、部署 | 1300 字，3 表，3 图，4 文献 |
| `part5.md` / `part5.html` | Adapter、Prefix、Prompt、IA3、BitFit、DoRA、对比与选型 | 1400 字，2 表，3 图，8 文献 |
| `part6.md` / `part6.html` | 7B 实战配置、评估六层、排错、五个误区、趋势与总结 | 1400 字，3 表，2 图，8 文献 |
| `images/fig01–16.svg/png` | 16 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 16 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

六篇正文合计约 7800 汉字、19 张表、27 段代码/公式、16 张配图，文献 5 / 6 / 5 / 4 / 8 / 8。

## 配图清单

| 图 | 文件 | 放置位置 |
|---|---|---|
| 图 1 | `images/fig01-training-memory.png` | 第一篇 §01 显存账本 |
| 图 2 | `images/fig03-base-vs-adapters.png` | 第一篇 §02 存储对比 |
| 图 3 | `images/fig02-peft-spectrum.png` | 第一篇 §03 方法光谱 |
| 图 4 | `images/fig04-lora-decomposition.png` | 第二篇 §01 低秩分解 |
| 图 5 | `images/fig05-lora-params.png` | 第二篇 §03 参数量 |
| 图 6 | `images/fig06-lora-merge.png` | 第二篇 §05 合并 |
| 图 7 | `images/fig07-engineering-pipeline.png` | 第三篇 §01 工程流水线 |
| 图 8 | `images/fig08-deployment.png` | 第三篇 §05 部署形态 |
| 图 9 | `images/fig09-qlora-stack.png` | 第四篇 §01 三件套 |
| 图 10 | `images/fig10-nf4-vs-int4.png` | 第四篇 §02 NF4 |
| 图 11 | `images/fig11-qlora-memory.png` | 第四篇 §05 显存账本 |
| 图 12 | `images/fig12-other-methods.png` | 第五篇 §01 方法全景 |
| 图 13 | `images/fig13-decision-tree.png` | 第五篇 §04 选型决策 |
| 图 14 | `images/fig14-cost-model.png` | 第五篇 §05 成本三本账 |
| 图 15 | `images/fig15-practical-loop.png` | 第六篇 §01 实战流程 |
| 图 16 | `images/fig16-evaluation.png` | 第六篇 §02 评估六层 |

PNG 是 750px 画布的 2x 渲染产物，宽 1500px。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 建议发布顺序

1. **第一篇**：PEFT 微调（一）：全量微调为什么越来越贵？
2. **第二篇**：PEFT 微调（二）：LoRA 的低秩魔法
3. **第三篇**：PEFT 微调（三）：LoRA 工程落地与数据策略
4. **第四篇**：PEFT 微调（四）：QLoRA 如何把 65B 塞进 48GB
5. **第五篇**：PEFT 微调（五）：Adapter、Prefix、DoRA 怎么选？
6. **第六篇**：PEFT 微调（六）：7B 模型实战、评估与避坑

封面文案可以参考：

- 第一篇：不是多几张卡，是每个任务复制一份模型
- 第二篇：两个小矩阵，为什么能顶大半次微调
- 第三篇：配置只是开始，数据和合并才是坑
- 第四篇：4-bit 基座，省下的不只是显存
- 第五篇：没有全能方法，只有交换
- 第六篇：先跑通，再放大，最后看评估

## 系列结构

- **第一篇**：从一张 16 字节/参数的账本讲起，说明全量微调的训练、存储、运维成本；给出 PEFT 的四类方法和五个评价维度；强调“参数少不等于显存少”。
- **第二篇**：拆开 LoRA：低秩假设、B×A 分解、零初始化、参数量、反向、合并；讲清秩、alpha、target modules 怎么选，以及 LoRA 与全量微调的差距。
- **第三篇**：落到工程：最小 LoRA 层、PEFT 配置、训练参数、保存/加载/合并、多适配器、部署形态、数据与训练策略。
- **第四篇**：QLoRA 三件套：NF4 分位量化、双重量化、分页优化器；给显存账本、配置、部署路径和局限。
- **第五篇**：Adapter、Prefix、Prompt、IA³、BitFit、DoRA 的原理与交换；横向对比、选型决策树、成本三本账。
- **第六篇**：7B 实战：数据格式、LoRA/QLoRA 配置、训练参数、评估六层、排错表、五个误区和趋势。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下的 PNG；
5. 手机预览，确认没有横向滚动。

代码块已改为 `<section>` + `background-color` + `<br>`，避免微信编辑器剥离 `<pre>` / `<code>` 的黑色背景。如果粘贴后背景仍然丢失，请确认复制的是浏览器渲染后的页面，而不是 Markdown 源码或 HTML 源码。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。表格和代码块可能需要手动调整样式。

## 排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2 到 5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **代码块不要用 `<pre>` / `<code>`**：微信编辑器会剥离黑色背景；构建器已改为 `<section>` + `background-color` + `<br>`。
- **标题保持单行**：不要在标题里加 `<br>`，让公众号编辑器按宽度自动换行。
- **每篇独立参考文献**：标题必须恰好是 `## 参考文献`，构建器才会切换文献样式。

配图使用本地相对路径：Markdown 中写 `images/figNN-xxx.png`；粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。

## 重新构建

修改 `partX.md` 或配图后运行：

```bash
cd peft/wechat-series

# 1. 生成 16 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# 2. SVG → 2x PNG
python3 render_diagrams.py

# 3. Markdown → HTML
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

构建器只支持有限 Markdown：标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线。不支持嵌套列表和原始 HTML。

## 发布前检查

- 每篇 1 个一级标题，章节用 `## 01 | …` 编号；
- 表格不超过 3 列，手机 430px 宽度下无溢出；
- 代码块单行不超过 50 个 ASCII 字符；
- 标题单行，无 `<br>`；
- 每篇 2–3 张配图，图注在图片下方单独成段；
- 图片为 750px 画布 2x PNG，无横向文字溢出；
- 文末有“下一篇”或收束语；
- 每篇都有独立的“参考文献”小节；
- 全文无外链、无营销表述。

当前基线：

```text
part1.md: 1273 汉字 / 3 表 / 3 代码块 / 3 图 / 5 文献
part2.md: 1276 汉字 / 5 表 / 6 代码块 / 3 图 / 6 文献
part3.md: 1240 汉字 / 3 表 / 9 代码块 / 2 图 / 5 文献
part4.md: 1264 汉字 / 3 表 / 3 代码块 / 3 图 / 4 文献
part5.md: 1368 汉字 / 2 表 / 2 代码块 / 3 图 / 8 文献
part6.md: 1397 汉字 / 3 表 / 4 代码块 / 2 图 / 8 文献
合计：7818 汉字 / 19 表 / 27 代码块 / 16 图 / 36 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：16 张，1500x860，naturalWidth=1500
```
