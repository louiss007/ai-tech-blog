# LIMA: Less Is More for Alignment 论文精读 — 公众号单篇

`lima-paper.md` / `lima-paper.html` 是对论文《LIMA: Less Is More for Alignment》的精读文章，单篇完整版，约 8,208 汉字。

文章的主线不是“1,000 条数据就能对齐出 GPT-4”，而是把它拆成一个有前提、有口径的结果：在 65B 的 LLaMa 预训练模型上，用 1,000 条精心筛选、输入多样、输出风格统一的示范做标准监督微调，不做 RLHF，就能在 300 道测试题上让回答与 GPT-4 “相同或更受偏好”的比例达到 43%，对 Claude 46%、对 Bard 58%、对 DaVinci003 65%。但 43% 是“胜 + 平”，纯胜率只有 18%；1,000 条是对齐数据，不是总训练量；数据构建靠人工，论文自己说难以规模化。

文章也拆了几个容易被转述带偏的点：43% / 46% / 58% / 65% 都是“相同或更受偏好”，不是胜率；主结果只有 300 题、每条提示只生成一个回答，没有多 seed 方差；基线是 2023 年 4 月的产品快照；GPT-4 当裁判与人类一致性约 78%–79%，但不能完全替代人类；绝对评估只有 50 条、OOD 只新增 13 条、安全只有 30 条；消融用 7B + 2,000 条，和主实验的 65B + 1,000 条不是同一设置；数量消融只在过滤后的 Stack Exchange 内部做到 32K；13 条安全样本挡不住“隐含恶意”，论文自己展示了一个给狗下药的失败案例。

## 文件说明

| 文件 | 说明 |
|---|---|
| `lima-paper.md` | 公众号正文源稿，唯一事实来源 |
| `lima-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-stages.svg` | 预训练 vs 对齐：知识与风格的分工 |
| `images/fig02-data-mix.svg` | 1,000 条数据的六类来源与长度差异 |
| `images/fig03-training-recipe.svg` | 训练配方、15 epoch 与困惑度反相关 |
| `images/fig04-human-preference.svg` | 人类偏好：胜 / 平 / 负 |
| `images/fig05-gpt4-preference.svg` | GPT-4 当裁判的偏好 |
| `images/fig06-absolute-ood-safety.svg` | 绝对评估、OOD 与安全 |
| `images/fig07-ablations.svg` | 多样性、质量、数量消融 |
| `images/fig08-dialogue.svg` | 多轮对话：30 条样本的杠杆 |
| `images/fig09-format-samples.svg` | 6 条格式样本解锁结构能力 |
| `images/fig10-checklist.svg` | 引用前的十个口径问题 |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 由 ar5iv HTML 抽取纯文本 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |
| `source/paper.txt` | 由 PDF 转出的纯文本，用于核对图表数字；不是发布物 |
| `source/paper_ar5iv.html` | ar5iv HTML 快照，便于检索；不是发布物 |
| `source/paper_clean.txt` | 由 ar5iv HTML 抽出的纯文本；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个概念、结构地图、关键数字 |
| 01 | 两阶段训练、表面对齐假说、“多几个例子顶几十亿参数” |
| 02 | 1,000 条数据：Stack Exchange、wikiHow、Reddit、手写样本、泄漏 |
| 03 | 训练：65B LLaMa、EOT、15 epoch、残差 dropout、困惑度反相关 |
| 04 | 评测协议：300 题、五个基线、两两对比、一致性 |
| 05 | 主结果：43% / 46% / 58% / 65% / 74% 的口径；绝对评估、OOD、安全 |
| 06 | 消融：多样性 3.83 vs 3.49、质量 0.5 分、数量 2K→32K 走平 |
| 07 | 多轮对话：0 条也会聊，30 条把 Fail 从 35.7% 压到 2.2% |
| 08 | 6 条格式样本与营销计划的结构能力 |
| 09 | 为什么“少”能“多”：机制、解释与论文自认的局限 |
| 10 | 十二条口径 + 五个容易误读的数字 |
| 11 | 五条工程判断 |
| 12 | 关键数字速查 + 三句话结论 |
| 参考文献 | 27 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 1,000 | §2 | 训练样本数；约 75 万 token |
| 300 | §4.1 | 测试提示数（70 + 230） |
| 65B | §3 | 主实验基座 LLaMa 65B |
| 15 | §3 | 训练 epoch 数 |
| 43% / 46% / 58% / 65% / 74% | Figure 1 | 对 GPT-4 / Claude / Bard / DaVinci003 / Alpaca“相同或更受偏好” |
| 18% / 24% / 33% / 44% / 53% | Figure 1 | 同上五者的纯胜率 |
| 19% | Figure 2 | GPT-4 裁判更偏好 LIMA 而非自己的比例 |
| 50% / 38% / 12% | Figure 3 | 50 条绝对评估的 Excellent / Pass / Fail |
| 45% / 35% / 20% | §4.3 | 20 条 OOD 的 Excellent / Pass / Fail |
| 80% | §4.3 | 30 条敏感提示的安全比例；恶意意图 6/10 |
| 3.83 / 3.49 / 3.33 | Figure 5 | 过滤 SE / wikiHow / 未过滤 SE 的质量分 |
| 2K→32K | Figure 6 | 数量翻 16 倍，质量分走平 |
| 45.2% → 76.1% | Figure 7 | 加 30 条对话样本前后的 Excellent |
| 35.7% → 2.2% | Figure 7 | 同上 Fail 比例（15/42 → 1/46） |
| 6 | Appendix E | 让结构能力“解锁”的格式样本数 |

十二条口径提醒：

- **43% 是“相同或更受偏好”**，等于胜 + 平；对 GPT-4 的纯胜率只有 18%。
- **65% 对 DaVinci003 同样是“相同或更受偏好”**，纯胜 44%。
- **主结果只有 300 道题、每条提示只生成一个回答**，没有多 seed 方差。
- **基线是 2023 年 4 月的产品快照**，且都是高度调优的系统，门槛很高。
- **GPT-4 当裁判与人类一致性约 78%–79%**，但它有自己的偏好。
- **1,000 条是“对齐数据”**，站在 65B 预训练之上，不是从零训模型。
- **“少”不等于“便宜”**：数据是人工筛、改、写的，论文说难以规模化。
- **主实验是 65B + 1,000 条，消融是 7B + 2,000 条**，两套设置不能混着引用。
- **数量消融只在过滤后的 Stack Exchange 内部做**，到 32K 为止。
- **多样性用 Stack Exchange vs wikiHow 做代理**，存在来源混杂因素。
- **绝对评估 50 条、OOD 新增 13 条、安全 30 条**，都是小样本。
- **13 条安全样本挡不住“隐含恶意”**：论文展示了给狗下药的失败案例。

五个容易误读的数字：

- **43%**：不是胜率，是“不比 GPT-4 差”的比例；纯胜 18%、平局 25%。
- **1,000**：是对齐样本数，不是总训练量；知识来自 65B 预训练。
- **50%**：是 50 条分析样本里的 Excellent 比例，不是 300 题上的优秀率。
- **30**：加 30 条对话样本带来大幅提升，是因为对话能力本就在预训练里。
- **80%**：是 30 条敏感提示上的安全比例，对隐含恶意会失效。

## 构建命令

```bash
cd paper_read/lima-paper

python3 -I extract_paper.py source/paper_ar5iv.html
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`beautifulsoup4`、`lxml`、`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `LIMA 精读：1,000 条数据对齐 65B 模型，以及“表面对齐假说”的边界` 在 375px 下为 3 行、430px 下为 2 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 12 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 27 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,208 汉字 / 12 表 / 10 图 / 27 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×900
```

## 发布方式

1. 用浏览器打开 `lima-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：LIMA: Less Is More for Alignment，Chunting Zhou、Pengfei Liu、Puxin Xu、Srini Iyer、Jiao Sun、Yuning Mao、Xuezhe Ma、Avia Efrat、Ping Yu、Lili Yu、Susan Zhang、Gargi Ghosh、Mike Lewis、Luke Zettlemoyer、Omer Levy，Meta AI；NeurIPS 2023 poster；arXiv:2305.11206（2023-05-18）。
- 文章：2026-12-10。
