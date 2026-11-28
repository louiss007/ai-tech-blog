# Recursive Self-Improvement — 公众号连载版

本目录是《Recursive Self-Improvement 技术详解》的公众号适配版，共四篇正篇连载，另加三篇番外，附可直接粘贴的 HTML。

设计目标是手机阅读：表格不超过 3 列，代码行宽控制在 50 个 ASCII 字符以内，段落短，无外链。

项目级文档：

- `../HANDOFF.md`：人类可读的项目交接、待办和发布清单；
- `../CLAUDE.md`：后续 Claude Code 会话的工作指南与唯一事实来源；
- `../rsi-demo/`：番外 II/III 的可运行代码示例，默认 mock 模式，不需要 API Key。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 上篇：为什么 RSI 重新受关注、定义、区别、闭环 | 约 2100 字，12 条文献 |
| `part2.md` / `part2.html` | 中篇：六条落地路径与九模块架构 | 约 2500 字，11 条文献 |
| `part3.md` / `part3.html` | 下篇：伪代码、指标与十类风险 | 约 2200 字，8 条文献 |
| `part4.md` / `part4.html` | 终篇：治理原则、场景与落地路线 | 约 2200 字，10 条文献 |
| `part5.md` / `part5.html` | 番外篇 I：RSI 开源生态全景 | 约 2100 字，14 条文献 |
| `part6.md` / `part6.html` | 番外篇 II：从零写一个受控 RSI Loop | 约 1600 字 + 代码，8 条文献 |
| `part7.md` / `part7.html` | 番外篇 III：代码 Agent 的自修改 | 约 1500 字 + 代码，10 条文献 |
| `images/fig01–14.svg/png` | 14 张配图的矢量源文件与 2x PNG | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |
| `make_diagrams.py` | 生成 14 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `../Recursive-Self-Improvement技术详解.md` | 原始技术长文 | 约 2.7 万汉字 |

七篇正文合计约 14300 汉字（番外 II/III 另有代码）。文献在各篇独立列出，便于单篇发布；总数 12 / 11 / 8 / 10 / 14 / 8 / 10。

## 建议发布顺序

1. **上篇**：Recursive Self-Improvement（一）：AI 真的能改进自己吗？
2. **中篇**：Recursive Self-Improvement（二）：六条可落地的自我改进路径
3. **下篇**：Recursive Self-Improvement（三）：伪代码、指标与十类风险
4. **终篇**：Recursive Self-Improvement（四）：安全治理与落地路线
5. **番外篇 I**：RSI 开源生态全景
6. **番外篇 II**：从零写一个受控 RSI Loop
7. **番外篇 III**：代码 Agent 的自修改

封面文案可以参考：

- 上篇：会反思，不等于会自我改进
- 中篇：先改 Prompt 和 RAG，别急着微调
- 下篇：评估器不能自己改自己
- 终篇：先建门禁，再谈递归
- 番外篇 I：先选改动层，再选项目
- 番外篇 II：先建门禁，再写循环
- 番外篇 III：补丁会写，测试不能改

## 系列结构

- **上篇**：从“会反思”讲到 RSI 的工程定义，区分弱/中/强 RSI，并给出七步闭环。
- **中篇**：拆 Prompt、RAG、Agent Workflow、代码 Agent、数据闭环、AutoML 六条路径，附九模块架构。
- **下篇**：给出一段可控的 RSI Loop 伪代码，讲评估指标、十类风险和上线前检查清单。
- **终篇**：十二条治理原则、分级授权、Agent/模型训练关系、十个现实场景、三阶段落地路线。
- **番外篇 I**：按“改什么”梳理五类 RSI 开源项目，给出选型表、项目阅读清单和最小上手路径。
- **番外篇 II**：从零实现一个 Prompt 级受控 RSI Loop，讲数据切分、冻结评估、提案白名单、门禁和回滚。
- **番外篇 III**：实现一个 DGM-lite 代码 Agent，讲沙箱、隐藏测试、路径白名单、补丁门禁和版本快照。

## 配图清单

| 图 | 文件 | 放置位置 | 内容 |
| --- | --- | --- | --- |
| 图 1 | `images/fig01-rsi-spectrum.png` | 上篇 §04 | 从反思到 RSI 的四个层级 |
| 图 2 | `images/fig02-rsi-loop.png` | 上篇 §06 | RSI 的七步闭环与回流 |
| 图 3 | `images/fig03-six-paths.png` | 中篇开头 | 六条可落地的改进路径 |
| 图 4 | `images/fig04-nine-modules.png` | 中篇 §07 | 九模块架构与版本库 |
| 图 5 | `images/fig05-controlled-loop.png` | 下篇 §01 | 受控 RSI Loop 的四道闸门 |
| 图 6 | `images/fig06-metrics-layers.png` | 下篇 §02 | 主指标、护栏指标、诊断指标 |
| 图 7 | `images/fig07-governance.png` | 终篇 §01 | 安全治理的三道防线 |
| 图 8 | `images/fig08-roadmap.png` | 终篇 §05 | RSI 落地三阶段 |
| 图 9 | `images/fig09-project-map.png` | 番外篇 §01 | 五类 RSI 开源项目地图 |
| 图 10 | `images/fig10-selection-path.png` | 番外篇 §07 | 从目标到项目的选型路径 |
| 图 11 | `images/fig11-extraction-loop.png` | 番外篇 II §02 | 抽取 Loop 的数据与门禁 |
| 图 12 | `images/fig12-version-trace.png` | 番外篇 II §09 | 三个版本的决策轨迹 |
| 图 13 | `images/fig13-code-sandbox.png` | 番外篇 III §03 | 代码 Agent 的沙箱边界 |
| 图 14 | `images/fig14-code-trace.png` | 番外篇 III §09 | 代码候选的决策轨迹 |

PNG 是 1500px 宽的 2x 渲染产物，手机上显示约 390px。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **配图使用本地相对路径**：粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。
- **封面和头图**建议单独设计；正文已有 14 张示意图。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 公众号后台新建图文，标题单独填写；
4. 粘贴到正文，手机预览检查表格和代码块。

**方法 B**

用 mdnice、Md2All 等工具导入 `partX.md`，选择深色代码主题后复制到公众号。

## 重新生成

```bash
cd rsi/wechat-series
python3 build_wechat.py
```

脚本只读取 `part1.md`–`part7.md`，生成同名 HTML。

要改内容，改 Markdown 源文件，不要改 HTML；下次构建会覆盖。

## 重新生成配图

```bash
cd rsi/wechat-series
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

`make_diagrams.py` 会重新生成 14 张 SVG；`render_diagrams.py` 把 SVG 渲染成 2x PNG。

如果只想手改某张图，直接改 `images/*.svg`，然后只跑 `render_diagrams.py`；不要跑 `make_diagrams.py`，否则会覆盖手改。

## 检查记录

已在 430px 视口检查：

- 七篇表格均无横向溢出；
- 代码块无横向溢出，代码单行不超过 50 个 ASCII 字符；
- 14 张配图均能加载，`naturalWidth` 为 1500；
- 无外链、无 `class=`、无 `<style>`；
- 七篇文末均有参考文献，数量为 12 / 11 / 8 / 10 / 14 / 8 / 10。

## 说明

- 文中模型名、论文和框架仅作技术示例，不构成推荐。
- 延迟、成本、准确率、样本量均为量级示意，不是实测基准。
- 参考文献只保留作者、标题、会议或 arXiv 编号，正文未逐条标注引用。
- 安全治理部分给出的是工程控制思路，不承诺“绝对安全”。
- 番外 II/III 的代码示例是教学实现，数字由 mock 模型产生，不是模型实测；沙箱也不是生产级隔离。
