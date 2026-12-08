# Evo-Harness 论文精读 — 公众号单篇

`evo-harness-paper.md` / `evo-harness-paper.html` 是对论文《Evo-Harness: Context-to-Harness Skill Compilation for Self-Evolving Agents》的精读文章，单篇完整版，正文约 1.2 万汉字（3.1 万字符），18 张表、12 张图、29 条文献。

文章的主线不是“agent 能不能自我进化”，而是论文给出的一个更窄、更可检验的问题：**在顺序任务流里，模型冻结、每个任务只有一次执行机会，agent 能不能把这次执行编译成可复用的技能，并在后续任务开始前按需注入？** 论文把这个问题形式化为 online harness learning，用两层技能 harness（通用跨任务模式 + 主题级操作程序）和四种编辑（ADD / MERGE / REVISE / SKIP）来回答。

## 文件说明

| 文件 | 说明 |
|---|---|
| `evo-harness-paper.md` | 公众号正文源稿，唯一事实来源 |
| `evo-harness-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-compile-vs-retrieve.svg` | 经验复用 vs 技能编译 |
| `images/fig02-offline-vs-online.svg` | 离线学习、在线任务流与 Evo-Harness |
| `images/fig03-evo-loop.svg` | 在线循环总览 |
| `images/fig04-compilation-anatomy.svg` | 候选记忆四元组、四种编辑与两层 harness |
| `images/fig05-main-results.svg` | 五个基准主结果 |
| `images/fig06-model-generality.svg` | CL-Bench 模型泛化与类别增量 |
| `images/fig07-skill-taxonomy.svg` | 五类技能在五个基准上的分布 |
| `images/fig08-cases.svg` | 五个代表性案例 |
| `images/fig09-ablation.svg` | No Propose / General Only / Topic Only 消融 |
| `images/fig10-transfer-pairing.svg` | 训练分流迁移与求解器—进化器配对 |
| `images/fig11-feedback.svg` | Self-Generated / Minimal / Standard 反馈 |
| `images/fig12-evidence-boundary.svg` | 证据边界 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2608.15071v2 原始 PDF，16 页 |
| `source/paper.txt` | pdftotext 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对表格 |
| `source/paper.html` | arXiv HTML 版本，用于精确解析表格与附录 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图、关键数字、术语口径 |
| 01 | 为什么“召回过去案例”在在线任务流里不够 |
| 02 | 冻结求解器 + 外部 harness 的形式化 |
| 03 | 一次失败如何被编译成一条技能：反思、四元组、四种编辑、两层技能、提示词 |
| 04 | 五个基准、五种模型、六个基线与实现细节 |
| 05 | 主结果、类别分析、模型泛化 |
| 06 | Harness 实际学到了什么：技能分布、五个案例、改进热点 |
| 07 | General 与 Topic 两层技能的消融 |
| 08 | 训练分流迁移、在线更新、求解器—进化器配对 |
| 09 | 反馈 grounding：自我判断为什么不如环境信号 |
| 10 | 为什么有效：编译而非检索，结构而非堆积；编译器隐喻的边界 |
| 11 | 与 Reflexion、ACE、XSkill、Meta-Harness、Harness² 等工作的关系 |
| 12 | 证据边界：十二条口径提醒 |
| 13 | 工程落地清单：十二条 |
| 14 | 结论：任务账、技能账、证据账 |
| 参考文献 | 29 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 29.54 → 34.02 | 表 1 | CL-Bench，Opus 4.6，+4.48 |
| 62.92 → 73.03 | 表 1 | TerminalBench-2，+10.11 |
| 63.67 → 67.00 | 表 1 | SWE-bench Lite，+3.33 |
| 72.73 → 76.97 | 表 1 | τ-bench，+4.24 |
| 72.50 → 76.25 | 表 1 | WebArena-Infinity，+3.75 |
| 60.27 → 65.45 | 表 1 计算 | 五基准平均，+5.18；相对 XSkill 平均 +3.44 |
| 33.70 / 30.28 | 表 3 | CL-Bench：Topic Only / General Only |
| 66.67 / 64.33 | 表 3 | SWE-bench Lite：General Only / Topic Only |
| 68.8 → 73.4 → 75.0 | 论文 Figure 5 | No-Evolve / 训练分流迁移 / 测试流在线更新 |
| 70.7 / 75.3 / 76.0 | 论文 Figure 6 | Opus 4.7：No-Evolve / Same / Cross |
| 58.0 / 55.3 / 55.7 | 论文 Figure 6 | Sonnet 4.5：No-Evolve / Same / Cross |
| 27.96 / 61.67 | 表 4 | Self-Generated 反馈，低于 No-Evolve |
| 34.02 / 67.00 | 表 4 | Standard 反馈 |
| 16 / 5+5 | 附录 F | 批大小 / 通用技能与每主题技能上限 |
| 约 10 万美元 | 附录 I | 全部实验 API 成本；16 worker，2–8 小时/配置 |

## 论文边界

| 已由实验支持 | 尚未建立 |
|---|---|
| 五个真实基准上，Evo-Harness 都高于 No-Evolve 与六个基线 | 任意新领域、任意任务分布都能复现 |
| TerminalBench-2 提升最大（+10.11），程序性任务最受益 | 所有任务类型都受益；EDS 在 Opus 4.6 上 -2.5 |
| 两层技能组合最好；CL 偏 Topic，SWE 偏 General | 两层边界可形式化；组件贡献可加 |
| grounded 反馈优于自我判断；Self-Generated 低于 No-Evolve | 没有验证器时怎么做；自判能否被校准 |
| 训练分流技能可跨模型迁移；在线更新再 +1.6 | 任意模型对、任意基准之间都能迁移 |
| 强求解器更能用上技能；弱求解器可能被拖累 | 如何预先判断弱求解器能不能用上技能 |

## 重建方式

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

`build_wechat.py` 只支持文章用到的 Markdown 子集：标题、段落、粗体、斜体、行内代码、围栏代码块、表格、引用、有序/无序列表、图片和分隔线。公式一律写成纯文本，避免微信编辑器不渲染 LaTeX。

## 来源说明

- 论文：EMNLP 2026 主会；arXiv:2608.15071v1（2026-08-15），v2（2026-08-30），16 页。
- 代码：https://github.com/A-EVO-Lab/a-evolve/tree/release/evo-harness
- 所有数字以 `source/paper.txt`、`source/paper_layout.txt` 和 `source/paper.html` 为准；正文中的“大意”“论文原话”均指英文原文的转述，不是逐字翻译。
- 图 1–12 为本文根据论文内容重绘的示意图，不是论文原图；图中数字与论文一致，示意结构可能与原图排版不同。
- 图 7 的技能占比为按论文 Figure 4 像素估读后四舍五入的近似值，正文已标注“约”；论文未给出精确百分比。
