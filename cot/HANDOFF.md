# 思维链训练与推理 — 项目交接

> **交接日期**：2026-11-18  
> **当前状态**：主稿完成并已提交；公众号四篇连载完成，待终审、提交与发布  
> **适用对象**：内容维护者、公众号运营、接手的工程师

## 1. 项目一句话

一个面向有 LLM、机器学习、Prompt Engineering、模型训练或推理系统基础的技术读者的中文技术博客，主题是 **《思维链训练与推理详解：大语言模型如何学会分步思考》**。

文章的核心论点：

- CoT 不是万能解法，而是用 token、延迟和工程复杂度换准确率；
- CoT 同时是 Prompt 方法、训练数据格式和推理时计算策略；
- 高质量推理数据和可靠验证器，比方法名字更重要；
- 生产系统要区分内部 reasoning trace 和用户可见解释；
- 企业落地要同时看准确率、成本、延迟、安全和可审计性。

目标读者：

- 想理解 Chain-of-Thought、Reasoning Model、SFT、RL、推理时计算和可验证奖励的开发者；
- 正在关注数学推理、代码推理、Agent 推理和复杂问答的工程团队；
- 需要把推理能力接入生产系统的架构师和技术负责人。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
|---|---|---|---|
| `思维链训练与推理详解.md` | 主稿，15 章完整版 | 1657 行 / 24515 汉字 / 17 表格 / 31 文献 | 完成，已提交 |
| `wechat-series/part1.md` / `.html` | 公众号上篇：为什么直接回答容易错、CoT 是什么 | 1955 汉字 / 4 表格 / 7 文献 | 完成，未提交 |
| `wechat-series/part2.md` / `.html` | 公众号中篇：SFT、蒸馏、拒绝采样、RLHF、RLVR、过程监督 | 1929 汉字 / 3 表格 / 8 文献 | 完成，未提交 |
| `wechat-series/part3.md` / `.html` | 公众号下篇：Zero-shot、Few-shot、Self-Consistency、ToT、PoT、工具 | 2067 汉字 / 2 表格 / 7 文献 | 完成，未提交 |
| `wechat-series/part4.md` / `.html` | 公众号终篇：生产安全、评估、架构、误区与建议 | 2078 汉字 / 5 表格 / 8 文献 | 完成，未提交 |
| `wechat-series/images/fig01–04.svg` | 4 张配图的矢量源文件 | 2.8–4.0 KB / 张 | 完成 |
| `wechat-series/images/fig01–04.png` | 4 张配图的 2x 渲染产物 | 1500px 宽，104–151 KB | 完成 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | — | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | — | 可用 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、粘贴方法 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读的项目交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话的工作指南 | — | 完成 |

## 3. 内容进度

### 3.1 主稿章节

| 章节 | 核心内容 | 关键产出 |
|---|---|---|
| 一、引言 | 直接回答的局限、CoT 直觉、能力提升、CoT 不等于理解 | 涨价降价例子、失效模式表 |
| 二、什么是 CoT | 显式/隐式 CoT、Rationale、Trace、Scratchpad、三种视角 | 定义、概率分解、三视角表 |
| 三、与相关概念的区别 | Direct、CoT、Scratchpad、Self-Consistency、ToT、PoT、工具、Hidden | 8 概念对比表 |
| 四、CoT 为什么有效 | 问题分解、中间状态、更长计算、分布匹配、可诊断、搜索采样 | 有效性机制与局限 |
| 五、训练方法 | SFT、蒸馏、拒绝采样、RLHF/RLAIF、RLVR、过程/结果监督 | 训练方法对比表 |
| 六、数据构建 | 来源、字段、质量控制、自动过滤、常见问题、工程建议 | JSON schema、质量检查表 |
| 七、推理阶段 | Zero-shot、Few-shot、Self-Consistency、ToT、PoT、工具、Hidden | 策略对比表、预算路由 |
| 八、显式 CoT 与安全 | 价值、风险、四层分离、工程实践、输出模板 | Trace/Explanation/Audit/Citation 表 |
| 九、评估指标 | 答案、过程、鲁棒性、效率、安全 | 23 项指标表 |
| 十、RAG/Agent/工具 | CoT + RAG、Agent、Tool、Verifier | 组合方式表 |
| 十一、工程架构 | 8 个模块、数据流、文字版架构图 | 离线/在线/反馈闭环 |
| 十二、伪代码 | Self-Consistency + Verifier + 摘要 | Python 风格伪代码与 11 条解释 |
| 十三、常见误区 | 10 个误区及正确做法 | 误区表 |
| 十四、未来趋势 | 隐式推理、过程监督、搜索、工具、RLVR、Agent 等 | 10 个方向 |
| 十五、总结 | 6 点结论 + 15 条落地建议 | 工程团队建议 |

### 3.2 公众号连载

| 篇 | 标题 | 汉字 | 表格 | 文献 | HTML |
|---|---|---|---|---|---|
| 上篇 | 思维链（一）：为什么模型直接回答容易错 | 1955 | 4 | 7 | 27 KB |
| 中篇 | 思维链（二）：模型是怎样学会分步思考的 | 1929 | 3 | 8 | 25 KB |
| 下篇 | 思维链（三）：推理阶段，别只会说“一步一步思考” | 2067 | 2 | 7 | 29 KB |
| 终篇 | 思维链（四）：生产环境里，CoT 不能全给用户看 | 2078 | 5 | 8 | 35 KB |

建议发布顺序就是上表顺序。封面文案和配图放置位置见 `wechat-series/README.md`。

### 3.3 硬性要求落实情况

| 要求 | 落实 |
|---|---|
| 全文中文、Markdown | 是 |
| 至少 4 个表格 | 主稿 17 个；公众号 14 个 |
| 至少 1 段 Python 风格伪代码 | 主稿第十二节；公众号 part3 |
| 至少 1 个系统架构描述 | 主稿第十一节；公众号 part4 |
| 7000 字以上 | 主稿 24515 汉字；公众号合计 8029 汉字 |
| 原理/训练/推理/数据/评估/架构/安全/趋势兼顾 | 是 |
| 对不确定内容说明假设和边界 | 开头有阅读假设；正文多处标注“示意”“论文报告值” |
| 公众号适配 | 表格 ≤3 列、代码行短、段落短、无外链、内联样式 HTML |

## 4. 配图清单

| 图 | 文件 | 放置位置 | 内容 |
|---|---|---|---|
| 图 1 | `wechat-series/images/fig01-direct-vs-cot.png` | 公众号上篇 §02 | 直接回答与思维链的流程对比 |
| 图 2 | `wechat-series/images/fig02-training-signals.png` | 公众号中篇 §01 | SFT、拒绝采样、RLVR、过程监督 |
| 图 3 | `wechat-series/images/fig03-inference-strategies.png` | 公众号下篇 §08 | 推理策略从便宜到昂贵 |
| 图 4 | `wechat-series/images/fig04-production-layers.png` | 公众号终篇 §02 | Trace、Explanation、Audit、Citation 四层分离 |

图片规范：

- SVG 画布宽 750px，白底；
- PNG 由 `render_diagrams.py` 输出 2x，宽 1500px；
- 字体 `PingFang SC / Hiragino Sans GB / Microsoft YaHei`；
- 主稿目前没有配图，4 张图只在公众号版中使用。

## 5. 验证结果

| 检查项 | 结果 |
|---|---|
| 主稿章节数 | 15 章，编号连续 |
| 主稿表格列数一致性 | 通过，无错列 |
| 主稿代码围栏 | 平衡，10 个代码块 |
| 主稿参考文献 | 31 条，均为真实论文/系统卡 |
| 公众号表格列数 | 最大 3 列 |
| 公众号代码块宽度 | 无超过 42 个显示宽度的行 |
| 公众号 390px 移动端溢出 | 无，`pre` 和 `table` 的 `scrollWidth` 均未超过 `clientWidth` |
| 公众号外链 | 无 |
| HTML 内联样式 | 无 `<style>`、无 class |
| 配图 | 4 张 PNG 已逐张查看，无文字重叠或溢出 |
| 构建脚本 | `build_wechat.py` 可生成 4 个 HTML |
| 渲染脚本 | `render_diagrams.py` 可生成 4 个 2x PNG |
| 公众号编辑器实测 | 未做，仅做了浏览器移动端预览 |

## 6. Git 状态

- 当前分支：`dev_blog_20261116`
- 主稿已提交：`e7decfd 思维链初版完成`
- `wechat-series/` 未提交：Markdown、HTML、图片、脚本、README 都是新文件
- `cot/.DS_Store` 未提交，也不应该提交
- 本次交接未做任何 git commit

建议提交信息：

```text
增加思维链公众号连载版
```

提交前先确认是否要连同 `part*.html` 和 `images/*.png` 一起提交。当前仓库的发布习惯是保留生成物，方便直接粘贴和复用。

## 7. 待办

### P0

- **终审主稿**：重点看第一、四、五、八、九章的事实、数字、参考文献和边界表述。
- **终审公众号四篇**：压缩版可能丢失限定条件，重点检查“是否把有条件的结论写成了绝对结论”。
- **决定发布形态**：四篇连载，还是再压成一篇 5000–6000 字的单篇。
- **公众号后台实测**：实际粘贴 `partX.html`，手机预览表格、代码块、图片。
- **手动上传配图**：公众号通常不会自动带入本地图片，需要在对应位置上传 PNG。
- **提交 `wechat-series/`**：确认内容后再 commit；不要提交 `.DS_Store`。
- **封面图/头图**：四篇各一张，或统一系列封面。

### P1

- 把 4 张公众号配图回填到主稿，或为主稿单独制作更完整的架构图。
- 增加 1–2 个可运行的真实代码示例，区分“伪代码”和“可执行代码”。
- 增加 CoT 数据 schema 模板、评估集模板、上线检查清单。
- 给主稿加目录/导航；给公众号加“上一篇/下一篇”和系列说明。
- 在仓库根 `README.md` 增加文章索引。
- 核对每条参考文献与正文的对应关系；目前部分文献是延伸阅读，没有逐条内联引用。
- 检查产品相关表述（OpenAI o1、Anthropic extended thinking 等）是否仍然准确，发布前以官方文档为准。

### P2

- 在根 `.gitignore` 忽略 `.DS_Store`。
- 给 `build_wechat.py` / `render_diagrams.py` 增加简单的构建检查，避免坏表格和缺图。
- 如果要长期维护，考虑把公众号版和主稿的共同事实抽成一份“事实与数字清单”，减少两边不同步。
- 评估是否需要英文摘要或英文版；当前没有。

## 8. 已知限制

- **数字是示意值**：准确率、延迟、成本、样本量除注明“论文报告值”外，都是量级说明，不是实测 benchmark。不要在后文中把它们当成基准引用。
- **参考文献是延伸阅读**：31 条文献都是真实的，但正文没有逐条标注引用；部分文献（DPO、RLAIF、Quiet-STaR 等）只出现在参考文献或趋势讨论中。
- **公众号版是压缩版**：不是主稿的机械拆分，而是重写。主稿的完整推导、指标定义和伪代码细节以主稿为准。
- **图片是 750px 设计稿**：手机上显示约 390px，关键文字约 9–12px；如果要做更小的屏幕适配，需要重新排版。
- **HTML 只支持 Markdown 子集**：`build_wechat.py` 不支持 4 列表格、嵌套列表、脚注、HTML 块和链接。新增内容要遵守这个子集。
- **未在公众号编辑器实测**：只做了浏览器 390px 预览，实际粘贴后的字体、间距、图片上传行为可能不同。
- **产品表述可能过时**：o1、Claude extended thinking 等接口和展示策略会变化，发布前检查官方文档。
- **主稿没有配图**：公众号有 4 张图，主稿目前是纯文字 + 表格 + 代码。
- **脚本来自 `llm_eval/wechat-series`**：`build_wechat.py` 和 `render_diagrams.py` 是复用脚本，不是本项目独立维护的库；修改时注意不要破坏其他项目。

## 9. 常用命令

### 9.1 主稿统计

```bash
cd cot
python3 - <<'PY'
import re
from pathlib import Path
p = Path("思维链训练与推理详解.md")
s = p.read_text(encoding="utf-8")
print("行数:", len(s.splitlines()))
print("汉字:", len(re.findall(r"[一-鿿]", s)))
print("表格:", len(re.findall(r"^\| ---", s, re.M)))
print("代码块:", s.count("```") // 2)
print("参考文献:", len(re.findall(r"^\d+\. ", s.split("# 参考文献")[-1], re.M)))
PY
```

### 9.2 公众号统计与构建

```bash
cd cot/wechat-series
python3 build_wechat.py
python3 render_diagrams.py
```

### 9.3 公众号表格与代码宽度检查

```bash
cd cot/wechat-series
python3 - <<'PY'
import re, unicodedata
from pathlib import Path
for md in sorted(Path(".").glob("part*.md")):
    s = md.read_text(encoding="utf-8")
    lines = s.splitlines()
    infence, block, tables = False, [], []
    for line in lines:
        if line.startswith("```"):
            infence = not infence
            continue
        if infence:
            continue
        if line.startswith("|"):
            block.append(line)
        elif block:
            tables.append(block)
            block = []
    if block:
        tables.append(block)
    max_cols = max((max(l.count("|") - 1 for l in t) for t in tables), default=0)
    print(md.name, "表格:", len(tables), "最大列:", max_cols)
PY
```

### 9.4 公众号移动端溢出检查

```bash
cd cot/wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright
base = Path(".").resolve()
with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page(viewport={"width": 390, "height": 900})
    for name in ["part1", "part2", "part3", "part4"]:
        page.goto((base / f"{name}.html").as_uri(), wait_until="load")
        res = page.evaluate("""() => {
          const out = [];
          document.querySelectorAll('pre, table').forEach((el, i) => {
            if (el.scrollWidth > el.clientWidth + 1) {
              out.push([el.tagName, i, el.scrollWidth, el.clientWidth]);
            }
          });
          return out;
        }""")
        print(name, "overflow:", res or "none")
    browser.close()
PY
```

## 10. 建议接手顺序

1. 读 `HANDOFF.md` 和 `CLAUDE.md`，了解文件边界和唯一事实来源。
2. 跑第 9 节的统计命令，确认基线数字没有变化。
3. 终审主稿的第一、四、五、八、九章，这是技术风险最高的部分。
4. 对照主稿终审公众号四篇，重点看压缩后是否丢了限定条件。
5. 决定发布形态；如果要发四篇，按 `wechat-series/README.md` 的顺序。
6. 在公众号后台实际粘贴一次，手机预览表格、代码和图片。
7. 确认无误后提交 `wechat-series/`；不要提交 `.DS_Store`。
8. 更新仓库根 `README.md` 的文章索引。

## 11. 文件地图

```text
cot/
├── 思维链训练与推理详解.md          # 主稿，唯一正文源稿
├── HANDOFF.md                      # 本文件，人类可读交接
├── CLAUDE.md                       # 后续 Claude Code 工作指南
├── .DS_Store                       # 不要提交
└── wechat-series/
    ├── README.md                   # 公众号发布说明
    ├── part1.md / part1.html       # 上篇
    ├── part2.md / part2.html       # 中篇
    ├── part3.md / part3.html       # 下篇
    ├── part4.md / part4.html       # 终篇
    ├── build_wechat.py             # Markdown → 内联样式 HTML
    ├── render_diagrams.py          # SVG → 2x PNG
    └── images/
        ├── fig01-direct-vs-cot.svg / .png
        ├── fig02-training-signals.svg / .png
        ├── fig03-inference-strategies.svg / .png
        └── fig04-production-layers.svg / .png
```

## 12. 与其他项目的关系

- 同仓库还有 `llm_agent/`、`llm_eval/`、`deep_research/` 三篇长文，各有自己的 `CLAUDE.md` 和 `HANDOFF.md`。
- 本项目只复用了 `llm_eval/wechat-series` 的 `build_wechat.py` 和 `render_diagrams.py` 思路与脚本；内容、切分和配图都是独立的。
- 不要修改其他项目目录；如果要统一仓库入口，只在根 `README.md` 增加索引。
- 写作风格与兄弟项目一致：中文、工程视角、先结论后机制、拒绝营销表达、数字标“示意”、安全不承诺“绝对防护”。
