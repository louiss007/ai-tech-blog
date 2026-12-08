# 大语言猴子论文精读 — 公众号单篇

`large-language-monkeys-paper.md` / `large-language-monkeys-paper.html` 是对论文《Large Language Monkeys: Scaling Inference Compute with Repeated Sampling》的精读文章，单篇完整版，约 9,900 汉字。

文章的主线不是“采样一万次就能让弱模型变强”，而是把推理算力拆成两本账：覆盖率（coverage）和精确率（precision）。论文在五个任务、多个模型家族上观察到：覆盖率随采样数增长，1 到 10,000 次、四个数量级，很多曲线在对数坐标下接近直线，可以用指数化幂律拟合。有自动验证器时（Lean4、单元测试、测试用例），覆盖率可以直接变成成功率：SWE-bench Lite 上 DeepSeek-Coder-V2-Instruct 从 1 次的 15.9% 升到 250 次的 56%，超过 43% 的单次系统 SOTA；5 次 DeepSeek 的总成本约 $10.8，低于 1 次 GPT-4o 的 $39 和 1 次 Claude 3.5 Sonnet 的 $51。

但文章同时拆了几个容易被转述带偏的点：没有自动验证器时，多数投票和奖励模型在约 100 个样本后停滞；MATH 上覆盖率从 82.9% 升到 98.44%，选择后的成功率只从 40.50% 升到 41.41%。56% 是覆盖率，不是一次通过率；它依赖单元测试，而 SWE-bench Lite 有 11.3% 的 flaky tests，CodeContests 有 35/122 道题连官方正确解都会挂测试。等 FLOPs 下，小模型 + 多采样在 MATH 等任务上更划算，但 CodeContests 上 70B 更划算；“小模型 + 多采样总是更便宜”是误读。

## 文件说明

| 文件 | 说明 |
|---|---|
| `large-language-monkeys-paper.md` | 公众号正文源稿，唯一事实来源 |
| `large-language-monkeys-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-pipeline.svg` | 重复采样流水线与两个指标 |
| `images/fig02-coverage-precision.svg` | 覆盖率 × 精确率的漏斗与 2×2 矩阵 |
| `images/fig03-tasks-verifiers.svg` | 五个任务与验证器谱系 |
| `images/fig04-coverage-results.svg` | 覆盖率头条数字与相对增益陷阱 |
| `images/fig05-scaling-law.svg` | 指数化幂律与同族 S 曲线 |
| `images/fig06-cost.svg` | 等 FLOPs 与等美元成本 |
| `images/fig07-precision-gap.svg` | 精确率平台与覆盖率缺口 |
| `images/fig08-verifier-imperfections.svg` | flaky tests、假阴性与 105 条 CoT 人评 |
| `images/fig09-checklist.svg` | 工程决策流 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.txt` | 由 ar5iv HTML 转出的纯文本，用于核对数字；不是发布物 |
| `source/ar5iv.html` | ar5iv 抓取的论文 HTML；不是发布物 |
| `source/abs.html` | arXiv 摘要页快照；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | 为什么只让模型答一次；覆盖率与精确率两本账 |
| 02 | 覆盖率定义、pass@k 无偏估计、验证器谱系、成功率不等式 |
| 03 | 五个任务、Llama/Gemma/Pythia、采样参数、算力规模 |
| 04 | 五个任务的头条数字；SWE-bench 56%；Pythia 零覆盖例外 |
| 05 | 指数化幂律、40 点拟合、同族 S 曲线平移、三个边界 |
| 06 | 推理 FLOPs 公式；8B vs 70B 的任务差异；SWE-bench 美元账；吞吐型负载 |
| 07 | 三种选择方法；约 100 样本平台；MATH 40.50→41.41 |
| 08 | 105 条 GSM8K CoT 人评；>90% 推理正确；GSM8K 1042 错题 |
| 09 | SWE-bench flaky tests 11.3%；CodeContests 假阴性 35/122 |
| 10 | 八条转述边界 + 六条论文局限 + “什么会改变结论” |
| 11 | o1/R1 之后；被验证与发生变化的部分 |
| 12 | 十四条工程清单 + 决策流程图 |
| 13 | 三句话结论 |
| 参考文献 | 29 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 1–10,000 | §1–3 | 采样范围；四个数量级 |
| 128 / 128 | §2 | GSM8K / MATH 测试题数 |
| 130 | §2 | MiniF2F-MATH 题数 |
| 140（122） | §2 / §4.2 | CodeContests 题数；122 题有 Python3 解 |
| 300 / 250 | §2 / 附录 B | SWE-bench Lite 题数；每题最多 250 次尝试 |
| 15.9% → 56% | §1、§2.1 | DeepSeek-Coder-V2-Instruct，1 → 250 次尝试 |
| 43% | §1 | 单次尝试的系统级 SOTA（Aide，GPT-4o + Claude 3.5 Sonnet） |
| 0.02% → 7.1% | §2.2 | Gemma-2B 在 CodeContests；相对提升 300 倍以上 |
| 0.27% → 57% | §2.2 | Pythia-160M 在 MATH；相对提升约 211 倍 |
| 82.9% → 98.44% | §4.1 | Llama-3-8B-Instruct 在 MATH 的覆盖率，100 → 10,000 样本 |
| 40.50% → 41.41% | §4.1 | 多数投票/奖励模型的最好表现，同样样本范围 |
| 约 100 | §4.1 | 三种选择方法的平台期 |
| 34/300 | §4.2.1 | SWE-bench Lite flaky tests，11.3%；30/34 标准解也 flaky |
| 35/122 | §4.2.2 | CodeContests 官方正确解也挂测试的题数，约 28.7% |
| $0.0072 / $0.13 / $0.17 | Table 1 | DeepSeek / GPT-4o / Claude 3.5 Sonnet 单次成本 |
| $10.8 / $39 / $51 | Table 1 | 三种方案总成本；DeepSeek 5 次、另两者 1 次 |
| 105 / 96 | §4.1、Table 2 | 人工评分 CoT 数 / 推理正确数，>90% |

十二条口径提醒：

- **56% 是覆盖率**：依赖单元测试选出正确补丁，不是“一次通过率”；SWE-bench Lite 有 11.3% flaky tests。
- **56% 不是 $10.8 买来的**：$10.8 对应 5 次尝试、29.62%；56% 需要 250 条完整 Agent 轨迹/题。
- **98.44% 是 oracle 覆盖率**：MATH 的最终答案比对；多数投票/奖励模型只有 41.41%。
- **41.41% 是“最好的方法”**：论文原文说的是多数投票或奖励模型中的最大提升，不是每种方法都到 41.41%。
- **约 100 样本是平台**：不是精确阈值；不同方法、不同任务的饱和点可能不同。
- **300 倍是相对增益**：Gemma-2B 从 0.02% 到 7.1%，绝对水平仍低；倍数讲斜率，绝对值讲位置。
- **211 倍同理**：Pythia-160M 从 0.27% 到 57%，绝对水平中等。
- **Pythia 在 CodeContests 上零覆盖**：10,000 次仍为 0；重复采样需要 base 偶尔能采到正确答案。
- **等 FLOPs 不是等美元**：8B 在 MiniF2F/GSM8K/MATH 更划算，70B 在 CodeContests 更划算；FLOPs 公式忽略验证器与系统优化。
- **指数化幂律是描述性拟合**：log(c) ≈ a·k^b；不精确、不普适；MiniF2F-MATH 明显偏离；拟合范围 1–10,000。
- **自动验证器也有噪声**：SWE-bench flaky tests、CodeContests 假阴性；覆盖率可能被高估或低估。
- **单任务、单模型族、pass-fail**：数学、形式证明、竞赛编程、SWE-bench；开放式写作、多轮 Agent、主观任务未验证。

## 构建命令

```bash
cd paper_read/large-language-monkeys-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `大语言猴子精读：同一道题采样一万次，弱模型能打赢 GPT-4o 吗` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 13 张表全部 ≤ 4 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 29 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,900 汉字 / 13 表 / 9 图 / 29 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1200 ～ 1500×1300
```

## 发布方式

1. 用浏览器打开 `large-language-monkeys-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Large Language Monkeys: Scaling Inference Compute with Repeated Sampling，Bradley Brown、Jordan Juravsky、Ryan Ehrlich、Ronald Clark、Quoc V. Le、Christopher Ré、Azalia Mirhoseini，arXiv:2407.21787；v1 2024-07-31，v3 2024-12-30；本文以 ar5iv HTML 转文本为准。
- 文章：2026-12-04。
