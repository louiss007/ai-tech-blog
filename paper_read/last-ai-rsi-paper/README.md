# RSI 论文精读 — 公众号单篇

`last-ai-rsi-paper.md` / `last-ai-rsi-paper.html` 是对论文《The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement》的精读文章，单篇完整版，正文约 1.6 万汉字，18 张表、12 张图、80 条文献。

文章的主线不是“AI 会不会智能爆炸”，而是论文给出的分析框架：**不看模型有多强，而看一个完整的改进闭环里，哪些决定已经交给 AI，哪些仍由人、固定流程或外部评测把守。** 论文把这件事拆成 B0（只改输出）和 L1–L5（五级自主性），再用 393 条模型—基准观测、491 篇论文、72 家公司/团队和 8 个工业案例，说明每一级走到哪里、证据有多强、还缺什么。

## 文件说明

| 文件 | 说明 |
|---|---|
| `last-ai-rsi-paper.md` | 公众号正文源稿，唯一事实来源 |
| `last-ai-rsi-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-three-burdens.svg` | 三笔开发负担：训练、反馈、部署 |
| `images/fig02-hci-2026.svg` | 2026 年十个领域的 HCI 与示意延伸 |
| `images/fig03-improvement-loop.svg` | 改进闭环的九个部件 |
| `images/fig04-five-levels.svg` | B0 与 L1–L5 的自主性阶梯 |
| `images/fig05-l1-pipeline.svg` | L1 的六个流水线层级 |
| `images/fig06-l2-search.svg` | L2 的三类搜索对象 |
| `images/fig07-l3-experience.svg` | L3 的学习者条件化经验获取 |
| `images/fig08-l4-deployment.svg` | L4 的部署适应与三类机制 |
| `images/fig09-l5-meta.svg` | L5 的结构递归与有效递归 |
| `images/fig10-four-domains.svg` | 四个应用场景的反馈制度 |
| `images/fig11-industry-cases.svg` | 工业界八个样本 |
| `images/fig12-evaluation.svg` | 六维指标与三条审计 |
| `images/*.png` | 12 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 12 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.md` | arXiv HTML v3 抓取并清洗后的文本，用于核对数字；不是发布物 |
| `source/paper.html` | arXiv HTML v3 原始文件 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三句话、章节地图 |
| 01 | 三笔开发负担：训练、反馈、部署；RSI 定义与两个案例；三个挑战 |
| 02 | HCI：393 条观测、归一化公式、2026 年十领域、三个观察、示意延伸 |
| 03 | 改进闭环九个部件、RSI 定义、与持续学习/AutoML/Agentic AI 的区别、结构递归 vs 有效递归 |
| 04 | B0：只改输出；Self-Refine/Reflexion/ToT；四个局限 |
| 05 | L1：执行人类定义的流程；六个流水线层级；执行可靠性 + 持久化安全 |
| 06 | L2：选择干预；提示词/Agent/模型三类搜索；基准过拟合与评测器风险 |
| 07 | L3：学习者条件化经验获取；自博弈与环境交互；experience corruption |
| 08 | L4：部署适应；轨迹蒸馏/迭代修订/选择性保留；persistent update failure |
| 09 | L5：元改进；搜索流程/后继评估器/研究政策；结构 vs 有效；六维评测 |
| 10 | 五个台阶的分界线；自主性 ≠ 改进质量；证据分布 |
| 11 | 四个应用场景：科学、具身、软件、医疗；反馈制度决定速度 |
| 12 | 工业界八个样本：Theseus、Lark、小红书、Humanlaya、ModelBest、腾讯混元、Agent-Native、Frontis |
| 13 | 评测：六维指标 + 三条审计；结构递归 vs 有效递归 |
| 14 | 八个开放问题 |
| 15 | 论文的边界：综述而非实验、HCI 口径、示意延伸、L5 证据薄、公司报告 |
| 16 | 给工程团队的落地清单：9 个阶段（0–8）+ 10 条检查项 |
| 17 | 结论：能力账、自主账、证据账 |
| 参考文献 | 80 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 393 / 10 / 2023–2026.9 | §2.1 | 模型—基准观测 / 能力领域 / 时间范围 |
| 17 / 33 | §2.1 | 最新模型审计中能进入轨迹的结果数 / 总结果数 |
| 86.4 / 85.8 / 77.2 | §2.1 | 高等数学 / 研究生科学 / 广博知识的 2026 HCI |
| 52.6 / 56.8 / 39.9 | §2.1 | 软件工程 / 搜索终端 / 工具 agent 的 2026 HCI |
| 91.9 | §2.1 | 网络安全 agent，口径与其余行不完全可比 |
| 0.80→0.86 / 0.87 | §1.2 | A-Evolve-Training 四轮外部分数 / 人类最佳 |
| 20%→50% | §1.3 | DGM 在 SWE-bench 子集上的提升 |
| 14/100 | §1.3 | Gödel Agent MGSM 试验中低于初始策略的次数 |
| 71.7% / 69.9% | §3.6.2 | RQGM / HGM-H 在 held-out Polyglot 上的 pass rate |
| 0.86 / 0.87 | §3.6.3 | A-Evolve-Training 最终分 / 人类最佳 |
| 7 / 100 | §3.6.4 | AIDE2 接受改进数 / 无人干预步数 |
| 491 / 72 / 8 | Fig.18、附录 B、§5 | 论文数 / 公司或团队数 / 工业案例数 |
| 21.7–51.6 pp | §5.1 | Theseus 干净 vs 噪声工作区 |
| 18.65–39.67 pp | §5.1 | Theseus 重建环境 vs 裸工作区 |
| 52%→65% / 47%→56% / 84% | §5.2 | Lark 人工可用性 / 自动可用性 / 自动-人工一致率 |
| 2.211→2.366 / 1.537→1.739 | §5.3 | 小红书 Discovery Feed / in-video score_mean@16 |
| 9.0%→3.7% / 48→27 min | §5.4 | Humanlaya 关键缺陷率 / 人工处理时间 |
| 8 h / 1.5–2.5 天 | §5.5 | ModelBest ForgeTrain 匹配 / 超过 Megatron-LM v0.15 |
| 40.1%→44.1% / 47.0%→50.9% | §5.5 | MiniCPM4-0.5B / 8B 的 MFU |
| 0.9109→0.9015 / 77.5→76.4 s | §5.6 | 腾讯混元 Hyra 的 BPB / nanoGPT Speedrun |
| 93.7% vs 72.4% / 57.4%→64.4% | §5.7 | Agent-Native ARA 问答 / RE-Bench 复现 |
| 5.25→5.87 / 27.8 min / ~20% | §5.8 | Frontis 可比任务分数 / 每轮中位时间 / 跨任务加速 |
| 39.39%→60.61% / 71.21% | §5.8 | Frontis-MA1 MLE-Bench Lite 固定 harness / 加搜索 |

口径提醒：

- **这是综述，不是实验论文。** 它的贡献是框架、分类和证据梳理，不是提出新算法。
- **HCI 是归一化工具，不是绝对能力。** 基准进入年份、第 90 百分位前沿、协议族归并和加权共识都会影响数值；不同领域的 HCI 不能直接当成“能力相等”。
- **2026 年后的 RSI 延伸是示意图。** `R_d = 100 − 0.22 × (100 − T_d)` 以及网络安全 98.2、软件工程 89.6 等数字是假设，不是预测。
- **L5 证据最薄。** STOP、Gödel Agent、DGM、HyperAgents、RQGM、A-Evolve-Training、AIDE2 都有明确限定；结构 L5 不等于有效 L5。
- **工业数字大多是公司报告。** 小红书、Humanlaya、ModelBest、腾讯混元、Agent-Native、Frontis 等结果不是独立复现。
- **论文没有说 RSI 已经实现，也没有给时间表。** 它给的是“哪一段闭环被内化、证据有多强”的尺子。

## 构建命令

```bash
cd paper_read/last-ai-rsi-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `人类造出的最后一个 AI：递归自我改进的五个台阶` 在 375px 与 430px 下均为 2 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 18 张表全部无横向溢出，最宽的表为 5 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 12 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 80 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 1.6 万汉字 / 18 表 / 12 图 / 80 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：12 张，1500×1140 ～ 1500×1440
```

## 发布方式

1. 用浏览器打开 `last-ai-rsi-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 12 张 PNG；
4. 手机预览，确认表格和 12 张图没有横向滚动。

## 版本

- 论文：The Last AI Built by Humans: Toward Genuine Recursive Self-Improvement，Yi Duan、Ying Liu、Zirui Tang 等 35 人，通讯作者 Xuanhe Zhou，arXiv:2609.11873v3（2026-09-22）；本文以 v3 为准。
- 文章：2026-12-04。
