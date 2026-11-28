# CLAUDE.md — RLVR 技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《RLVR 技术详解：用可验证奖励提升大语言模型推理能力》**。面向有 LLM、强化学习、监督微调或模型训练基础的技术读者，要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- RLVR 不是某一个算法，而是一类“奖励来自可自动验证信号”的强化学习后训练方法；
- 它适合数学、代码、形式化证明、结构化输出和工具调用，不适合开放式写作和主观偏好；
- 验证器决定奖励质量，奖励设计决定训练方向，二者比 PPO 还是 GRPO 更值得优先投入；
- 可验证奖励降低奖励噪声，支撑“多探索 + 可靠筛选”的推理能力提升循环；
- 工程落地的瓶颈通常是验证器、沙箱、评估体系和实验管理，而不是训练算法本身。

项目有两条交付线：

| 版本 | 文件 | 规模 | 用途 |
| --- | --- | --- | --- |
| 技术长文 | `RLVR技术详解.md` | 1641 行 / 25798 汉字 / 18 表 / 27 代码块 / 30 文献 | 原始深度版，结构最完整 |
| 公众号连载 | `wechat-series/part1–4.md/html` | 8008 汉字 / 12 表 / 10 代码块 / 8 图 / 32 文献 | 移动端发布版，可直接粘贴 |

## 2. 当前状态

**内容已完成，处于「待终审 / 待封面 / 待真实公众号粘贴测试」阶段。**

- 长文：16 章，覆盖引言、定义、方法对比、训练流程、Verifier、奖励设计、数学、代码、结构化与工具、工程架构、伪代码、指标、优势局限、误区、趋势、总结。
- 公众号：4 篇连载，每篇 2 张配图，文末有 8 条参考文献；已做移动端排版，HTML 为内联样式。
- 配图：8 张 SVG 源文件 + 8 张 1500px 宽 2x PNG，已逐张检查。
- 参考文献：长文 30 条；公众号 8 / 8 / 8 / 8 条，共 32 条（各篇独立，少量重复）。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- Git：分支 `dev_blog_20261116`，交接时最新提交 `86dabb7 RLVR技术详解初版`；本次新增 `HANDOFF.md`、`CLAUDE.md`，并修改 `wechat-series/README.md`，尚未提交。

## 3. 文件地图

```text
rlvr/
├── RLVR技术详解.md                       # 技术长文（唯一长文源稿）
├── HANDOFF.md                            # 人类可读的项目交接
├── CLAUDE.md                             # 本文件
└── wechat-series/
    ├── README.md                         # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html             # 上篇：SFT/RLHF 局限、定义、对比
    ├── part2.md / part2.html             # 中篇：训练流程、Verifier、奖励
    ├── part3.md / part3.html             # 下篇：数学、代码、工具、架构、伪代码
    ├── part4.md / part4.html             # 终篇：评估、误区、趋势、落地建议
    ├── build_wechat.py                   # Markdown → 内联样式 HTML
    ├── make_diagrams.py                  # 生成 8 张 SVG 配图
    ├── render_diagrams.py                # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-reward-spectrum.svg/.png    # 上篇：奖励信号演进
        ├── fig02-rlvr-loop.svg/.png          # 上篇：最小闭环
        ├── fig03-training-flow.svg/.png      # 中篇：七步流程
        ├── fig04-verifier-funnel.svg/.png    # 中篇：Verifier 分层
        ├── fig05-task-matrix.svg/.png        # 下篇：任务验证矩阵
        ├── fig06-architecture.svg/.png       # 下篇：系统架构
        ├── fig07-eval-layers.svg/.png        # 终篇：评估四层
        └── fig08-roadmap.svg/.png            # 终篇：落地三阶段
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–4.html`
- `wechat-series/images/fig01–08.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`RLVR技术详解.md`。所有长文内容修改只发生在这里。
- **公众号正文**：`wechat-series/part1.md`–`part4.md`。公众号版是独立压缩改写，不是从长文自动拆分。
- **配图源文件**：`wechat-series/images/*.svg`。PNG 由 `render_diagrams.py` 生成。
- **配图生成器**：`make_diagrams.py` 会重新生成 8 张 SVG。如果手改了 SVG，不要再运行它，否则会被覆盖。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：从示范似然到可验证判据，奖励信号越来越接近任务本身。*`，渲染器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；渲染器会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# RLVR 技术详解（一）…` 到 `# RLVR 技术详解（四）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十六、…`；子节为 `## x.y`。

## 5. 常用命令

```bash
cd wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 8 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）。

### 5.1 快速统计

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

### 5.2 430px 手机宽度检查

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

期望值：每篇 2 张图、`naturalWidth` 为 1500、表格和代码块无溢出、`links` 与 `classes` 均为 0、`bodyScroll` 为 430。

## 6. 修改指南

### 6.1 改长文

1. 只改 `RLVR技术详解.md`；
2. 保持 16 章结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点，同步检查公众号四篇是否需要更新。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 在 `wechat-series/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 SVG 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `images/*.svg`，不要改 PNG；
2. 在 `wechat-series/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 在 `wechat-series/` 下运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 SVG；如果手改了某张 SVG，跳过它。
- 图 3 是 7 行竖排，手机上文字偏小；如果反馈阅读困难，可拆成“数据/训练”和“验证/评估”两张图。
- 图 5 是 6×4 矩阵，手机上偏密；如果反馈阅读困难，可删减行或改成两个 3×4 小图。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：8 / 8 / 8 / 8，共 32；长文 30。

### 6.5 改标题与封面文案

1. 公众号标题在每篇 `# ` 一级标题；
2. 封面短句在 `wechat-series/README.md` 的「封面文案可以参考」；
3. 改标题后同步更新 `README.md` 的「建议发布顺序」和 `HANDOFF.md` 的篇目表。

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
- **英文术语在窄列中容易断行**：例如 `Few-shot` 会在连字符处断开，优先用短中文词，或把术语放到正文解释。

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
| RLVR | 首次出现写全 “Reinforcement Learning with Verifiable Rewards”，后文用 RLVR |
| LLM / 大模型 | 首次出现可用“大语言模型（LLM）”，后文统一 |
| SFT / RLHF / RLAIF | 不翻译；首次出现可括注中文 |
| Verifier | 首次出现可写 Verifier，正文统一写“验证器”；不写“校验器”“判定器” |
| Reward | 一般写“奖励”；`Reward Hacking` 保留英文，不写“回报” |
| Rollout | 不翻译；指采样轨迹的过程 |
| Policy | 首次出现可写 Policy（策略），正文用“策略”；不写“策略网络” |
| GRPO / PPO / DPO | 不翻译；首次出现可括注全称 |
| KL | 不翻译；写“KL 惩罚”“KL 控制” |
| Reward Hacking | 不翻译；首次出现可括注“奖励作弊” |
| Sandbox | 一般写“沙箱”；专有名词可保留 Sandbox |
| Held-out | 不翻译；写“held-out 测试集” |
| pass@k | 小写，保留 @；不写成 Pass@K |

### 8.3 事实与假设

- 数字一律标“示意”或“量级”，不写成 benchmark；
- 公开论文只讲方法和结论，不引用具体排名；
- 框架 / 产品 API 不绑定版本；
- 涉及安全能力时，明确边界，不承诺“绝对防护”；
- 引用外部事实时给来源；没有来源的推断要写明是推断；
- 参考文献只写真实存在的论文、标准或报告；
- 关于 pass@k 覆盖、spurious rewards 等研究争议，必须标注“预印本 / 仍有争议”，不要写成定论；
- LLM Judge 一律归为“弱验证”，不当作客观验证器。

### 8.4 代码

- 长文伪代码保持 Python 风格，突出控制流，不追求可直接运行；
- 公众号伪代码行宽 ≤50 个 ASCII 字符，必要时缩短变量名或手动断行；
- 不要把长文的大段代码直接粘到公众号版，先压缩到 30–50 行；
- 代码块使用 `python` / `json` / `text` 标注语言，Pygments 会高亮；
- 示例中避免 `eval` 不可信输入；数学验证示例要注明“真实系统应使用符号计算”。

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
| 主标题 | 28，bold | `#0f172a` |
| 副标题 | 15 | `#64748b` |
| 卡片 / 模块标题 | 19–24，bold | `#0f172a` / `#1e3a8a` |
| 正文标签 | 14–16 | `#334155` / `#475569` |
| 注释 / 次要说明 | 13–14 | `#64748b` / `#94a3b8` |

注意：750px 画布在手机上会缩到约 390px，14px 文字只剩约 7px。关键信息不要小于 14px，主标签尽量 19px 以上；如果图内文字过多，优先删文字，不要继续缩字号。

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

## 10. 发布检查清单

- [ ] 四篇标题、导语、连载承接语通读一遍；
- [ ] 每篇一级标题 1 个，章节编号 `## 01 | …` 连续；
- [ ] 表格不超过 3 列，430px 下无横向滚动；
- [ ] 代码块行宽 ≤50 ASCII，无溢出；
- [ ] 每篇 2 张图，PNG `naturalWidth` 为 1500；
- [ ] 图片已上传到公众号素材库，正文引用正常；
- [ ] 无外链、无 `<style>`、无 class；
- [ ] 参考文献编号连续，条目真实；
- [ ] 手机预览完整读完，确认段落节奏；
- [ ] 封面、摘要、作者署名、原创声明已配置。

## 11. 后续待办

### P0

- 真实公众号粘贴测试四篇 HTML；
- 手动上传 8 张 PNG；
- 终审长文与公众号，核对事实、术语和参考文献。

### P1

- 设计 4 张封面图；
- 确定发布节奏和朋友圈 / 社群文案；
- 检查公众号编辑器的表格、代码块和图片渲染。

### P2

- 决定是否把 8 张图回填到长文；
- 如果有内部实验数据，另写“实测版”，不要改现有定性结论；
- 补充真实 SQL 权限、工具 mock 一致性、Agent 长程任务案例。

## 12. 相关文档

- `HANDOFF.md`：项目交接、交付物清单、Git 状态、已知限制、编辑决策记录。
- `wechat-series/README.md`：公众号发布顺序、封面文案、配图清单、构建与粘贴方法。
- 本文档：后续 Claude Code 会话的工作指南与唯一事实来源。
