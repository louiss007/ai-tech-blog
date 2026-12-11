# Training Verifiers to Solve Math Word Problems 论文精读 — 公众号单篇

`gsm8k-paper.md` / `gsm8k-paper.html` 是对论文《Training Verifiers to Solve Math Word Problems》的精读文章，单篇完整版，约 10,192 汉字。

文章的主线不是“6B 验证器全面打败 175B”，而是把它拆成一个有条件的结果：在 GSM8K 这种答案可自动判、生成器固定、用 best-of-N 选择的场景里，6B 验证器约 38.8%，略高于 175B 微调的约 34.4%，论文把这件事说成“大约相当于 30× 模型规模”。但 38.8% 是 100 个解的选择准确率，不是 pass@1；验证器只按最终答案打标，不是过程监督；30× 是参数量之比，不是算力之比。

文章也拆了几个容易被转述带偏的点：6B 微调的 20.6% 是正文数字，其余三个主结果是从 Figure 5 坐标读出的近似值；175B 验证器只有一次运行、没有误差棒；验证器在低数据量下反而不如微调；搜索到 400 个解后性能下降，说明验证器会被对抗样本骗；验证器可能只依赖粗粒度启发式；生成器固定、不做 RL；计算器有 bug，报告成绩轻微低估。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gsm8k-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gsm8k-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-error-propagation.svg` | 多步推理的误差传播 |
| `images/fig02-dataset-anatomy.svg` | GSM8K 的构成与四个设计原则 |
| `images/fig03-finetuning-curves.svg` | test@1 / test@100 与全量数据对照 |
| `images/fig04-calculator.svg` | 计算器注解的训练与测试流程 |
| `images/fig05-verifier-pipeline.svg` | 生成器、验证器、打标与排序 |
| `images/fig06-main-results.svg` | 6B/175B × 微调/验证器的四个读数 |
| `images/fig07-ablations.svg` | token-level、联合目标、大小配比 |
| `images/fig08-test-time-compute.svg` | 400 个解的拐点与 top-k 投票 |
| `images/fig09-dropout.svg` | 三种设置下的 dropout 消融 |
| `images/fig10-lineage.svg` | 从 GSM8K 到 PRM、RLVR、测试时计算 |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |
| `source/paper.txt` | 由 PDF 抽出的纯文本，用于核对数字；不是发布物 |
| `source/paper.md` | ar5iv HTML 抽出的 Markdown，便于检索；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个概念、结构地图、关键数字 |
| 01 | 多步推理的误差传播；生成与验证的分工 |
| 02 | GSM8K 的 8.5K 题、四个设计原则、采集流程与同类数据集对比 |
| 03 | 微调基线、test@1/test@100、20.6% vs 5.2%、10^16 外推 |
| 04 | 计算器注解、Python eval、已知 bug 与 1% 影响 |
| 05 | 验证器三步训练、关键超参数、联合目标、token-level 标量头、75 万候选解 |
| 06 | 主结果四个读数、30× 口径、低数据失效、算力账 |
| 07 | 三个消融：token-level、联合目标、生成器/验证器大小 |
| 08 | 测试时计算：400 拐点、top 3–5 / top 30 投票 |
| 09 | dropout：20% residual、额外预训练、batch ×4 |
| 10 | 十二条批判性阅读口径 |
| 11 | 从 GSM8K 到 PRM、测试时计算、RLVR 的时间线 |
| 12 | 八条工程判断 |
| 13 | 关键数字速查 + 三句话结论 |
| 参考文献 | 27 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 8.5K / 7.5K / 1K | §2 | 总题数 / 训练 / 测试 |
| 2–8 步 | §2 | 每题解题步数范围 |
| 1.7% | Appendix A | 第二轮一致性检查仍不一致的比例 |
| 20.6% | §4.1 | 6B 微调，全量数据，单次采样 |
| 5.2% | §4.1 | 6B 直接给答案，不写中间步骤 |
| 约 38.8% | Figure 5 读数 | 6B 验证器，100 个解/题 |
| 约 34.4% | Figure 5 读数 | 175B 微调，单次采样 |
| 约 55.9% | Figure 5 读数 | 175B 验证器，100 个解/题 |
| 30× | §1、§6 | 175B / 6B ≈ 29.2，论文取整 |
| 100 | §4.2 | 默认每题训练/测试解数 |
| 2 / 1 | §4.2 | 生成器 / 验证器训练 epoch |
| 400 | §5.1 | 6B 验证器搜索的性能拐点 |
| 3–5 / 30 | §5.1 | 100 个解 / 3200 个解时的最优投票数 |
| 20% | §5.2 | residual dropout 比例 |
| 75 万 | 计算 | 7.5K × 100 个候选解 |

口径提醒：

- **38.8% 是 100 个解的选择准确率**，不是 pass@1，也不是“6B 模型会做 38.8% 的题”。
- **主结果四个数里，只有 20.6% 是正文明确给出的**；38.8 / 34.4 / 55.9 是从 Figure 5 坐标读出的近似值。
- **175B 验证器只有一次运行**，没有误差棒；6B 结果是 3 次运行的均值与标准差。
- **30× 是参数量之比**（175B / 6B ≈ 29.2），不是算力；6B 验证器要生成 100 个解并打分 100 次，推理成本更高。
- **验证器只按最终答案打标**，答案对、过程错的解会被标成正样本；这是结构性的 false positive。
- **验证器不是过程监督**；它没有步级标签，不能证明它理解了每一步推理。
- **验证器可能依赖粗粒度启发式**（论文自己的推测）；搜索到 400 个解后性能下降，说明它会被对抗样本骗。
- **低数据量下验证器不如微调**；论文的收益依赖足够的数据规模。
- **计算器有 bug**：报告成绩轻微低估，修好后全量数据上的验证约 +1%。
- **生成器固定、不做 RL**；这不是端到端系统，也不是 RLVR。

## 构建命令

```bash
cd paper_read/gsm8k-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`playwright`（Chromium）。`build_wechat.py` 还依赖 `pygments`。

## 发布检查

- 标题 `GSM8K 精读：训练验证器做数学题，和一次约 30× 模型规模的提升` 在 375px 下为 3 行、430px 下为 2 行，自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 13 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 27 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 10,192 汉字 / 13 表 / 10 图 / 27 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×900 ～ 1500×950
```

## 发布方式

1. 用浏览器打开 `gsm8k-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：Training Verifiers to Solve Math Word Problems，Karl Cobbe、Vineet Kosaraju、Mohammad Bavarian、Mark Chen、Heewoo Jun、Łukasz Kaiser、Matthias Plappert、Jerry Tworek、Jacob Hilton、Reiichiro Nakano、Christopher Hesse、John Schulman，OpenAI；arXiv:2110.14168（2021-10-27 首次提交，2021-11-18 修订）。
- 文章：2026-12-08。
