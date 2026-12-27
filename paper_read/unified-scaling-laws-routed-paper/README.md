# Unified Scaling Laws for Routed Language Models 论文精读 — 公众号单篇

`unified-scaling-laws-routed-paper.md` / `unified-scaling-laws-routed-paper.html` 是对论文《Unified Scaling Laws for Routed Language Models》的精读文章，单篇完整版，约 6,667 汉字。

文章的主线不是“MoE 又赢了稠密模型”，而是：怎样把路由模型的 loss 写成 L(N, E)，再通过 (F, B) 统一不同 K/R，最后折叠成一个有效参数 N̄；以及这些公式在什么范围内可信、哪些地方只是外推。

文章也拆了几个容易被转述带偏的点：

- **N 不是总参数。** N 是每个 token 实际交互的稠密模型规模（类似激活参数），P 才是总参数；路由模型 P ≈ N·E，F ≈ 2N 是每 token 前向计算。
- **168 个模型对应 6 个规模，但 Table 4 列了 7 个。** 3×6×9+6 = 168，Fig. 2 也是 6 个；Table 4 多出的 870M 主要出现在 K/R 补充实验和 Fig. 19。
- **“converged”是宽松说法。** 所有模型固定训练 130B token；附录 F 承认连 15M 都远未收敛，15M 再训 4×（500B token）loss 仍降 0.05，512E 降 0.07。
- **路由收益递减，不是无限增益。** c > 0 使 b(N) = b + c log N 随 N 变大而靠近 0；Table 6 中 S-BASE 的 b 从 15M 的 -0.035 变到 1.3B 的 -0.019。
- **N_cutoff 是高度敏感的外推。** S-BASE 937B / RL-R 85B / HASH 83B 来自 N ≤ 1.3B 的拟合；论文自己说 b 只差 0.01 就会让 N_cutoff 移动几个数量级；7B RL-R 补充实验设置不同、只作方向性证据。
- **937B 是基础模型规模 N，不是总参数 P。** 带专家后总参数会大得多；不要把 937B 读成“总参数 937B 的 MoE”。
- **S-BASE 只在三种技术内部最好。** 主扫描没有把 vanilla Switch / GShard 单独列入拟合法；S-BASE 仍使用平衡损失和容量 C=2 的 token 丢弃，开销相对 Switch 为 1%–3%。
- **稠密等价的记号细节。** 未饱和 Eq.(7) 在 E=1 回到稠密幂律；饱和 Eq.(1) 满足 Ê(E_min)=E_start（S-BASE 为 1.847）而非 1，严格说 Eq.(1) 不在 E=1 自动等于稠密 law，论文验证稠密等价用的是 Eq.(7)。
- **Eq.(2) 共享拟合只在 S-BASE 的 K/R 变体上验证。** R=0.25 也略偏离；F=2N 忽略注意力、路由器开销与层间差异；B=P/F 是简化。
- **下游任务不是验证 loss 的影子。** Appendix E 五个零样本任务系数差异很大；同一 N=110M、E=32 模型，验证集 EPC 370M、LAMBADA 284M、The Pile 535M。
- **实践建议有时代与预算边界。** N≤1.3B、E∈{64,128}、K=1、R 0.5–1 都绑定 130B token、2022 年的三种路由；不能直接套到 Mixtral（top-2）、DeepSeekMoE/V3 或不同 token 预算的新模型上。

## 文件说明

| 文件 | 说明 |
|---|---|
| `unified-scaling-laws-routed-paper.md` | 公众号正文源稿，唯一事实来源 |
| `unified-scaling-laws-routed-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-two-axes.svg` | N/E 两条轴；稠密 vs 路由；168 个模型的扫描设计 |
| `images/fig02-three-techniques.svg` | S-BASE / RL-R / HASH 三种路由机制对照 |
| `images/fig03-bilinear-saturation.svg` | loss–E 曲线、RMSLE 对比、Table 3 系数 |
| `images/fig04-fb-generalization.svg` | (N,E) vs (F,B) 等损失线；K/R 权衡与实验网格 |
| `images/fig05-epc-cutoff.svg` | N̄_max(N) 与 N_cutoff；任务相关 EPC 示例 |
| `images/fig06-boundaries.svg` | 论文边界与后续谱系（Mixtral / 细粒度 / DeepSeek / OLMoE） |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2202.01169v2 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、五个口径 |
| 01 | 稠密 scaling law；路由层定义；N/E/P/F/B/K/R 记号表 |
| 02 | S-BASE（SMOE + Sinkhorn）；RL-R（REINFORCE + 基线）；HASH（token ID mod E） |
| 03 | Table 4 七个规模；训练配置；168 个模型计数；固定 130B token；seed 检查 |
| 04 | 可分离 Eq.(5) 失败；双线性 Eq.(7)；饱和 Eq.(1)；Table 1/3/6/8；稠密等价 |
| 05 | (F,B) 换变量 Eq.(2)；K∈{1,2,4}、R∈{0.25,0.5,1.0}；K=1 帕累托；R 频率；鲁棒性 |
| 06 | EPC 公式；N_cutoff = 10^{-b/c}；N̄_max；937B/85B/83B；附录 G 敏感性与 7B 实验 |
| 07 | Appendix E 五个零样本任务；任务相关系数与 EPC；Table 9 示例 |
| 08 | 18 条边界：未收敛、固定 token、下游、误差棒、外推、六/七规模、记号细节等 |
| 09 | MoE 缩放共同语言；后续谱系表；三条实用建议 |
| 10 | 三句话结论 |
| 参考文献 | 24 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 168 | §4 | 3 技术 × 6 规模 × 9 专家数 + 6 稠密基线 |
| 130B | §2 | 所有模型固定序列 2048、batch 256、250k 步 |
| 0.078 / 3.568e13 | Table 2 | 本文稠密 α_N / N_c |
| 0.076 / 8.8e13 | Table 2 | Kaplan 等 2020 的 α_N / N_c |
| -0.082 / -0.108 / 0.009 / 1.104 | Table 3 | S-BASE 的 a / b / c / d（Eq.1） |
| 1.847 / 314.5 | Table 3 | S-BASE 的 E_start / E_max |
| 1.880 / 470.0 | Table 3 | RL-R 的 E_start / E_max |
| 4.175 / 477.7 | Table 3 | HASH 的 E_start / E_max |
| 80 / 60 / 58 | Table 1 | S-BASE 的 RMSLE×10⁻⁴：Eq.(5) / Eq.(7) / Eq.(1) |
| -0.035 → -0.019 | Table 6 | S-BASE b(N)：15M → 1.3B（N 越大收益越小） |
| 约 200B | §1 | 最大模型总参数量级（论文说法） |
| 15M–1.3B | Table 4 | 主扫描 N；Table 4 另列 870M |
| 2–512 | §4 | 主扫描 E 的 9 个取值 |
| 1%–3% | §B.2.1 | S-BASE 相对 Switch 的端到端开销 |
| 937B / 85B / 83B | §5.2 | S-BASE / RL-R / HASH 的 N_cutoff（外推） |
| 370M / 284M / 535M | §E | N=110M,E=32 的验证集 / LAMBADA / The Pile EPC |
| 4× / 500B | §F.1 | 15M 再训 4 倍 token 仍降 0.05（512E 降 0.07） |
| 0.01 | §F.1, §A | 3 seed 在 130M/100k 步的差异上界；Kaplan 约 0.02 |
| 1.7–2.2× | 细粒度 MoE 论文 | G=1 相对最优粒度的 FLOPs 代价（外部对照） |

口径提醒：

- N 是稠密/激活规模，P 是总参数，F ≈ 2N 是每 token 前向计算；不要把 N 与 P 混用；
- 168 = 3×6×9+6 对应 6 个主扫描规模；Table 4 列 7 个，多的 870M 用于补充实验；
- 937B / 85B / 83B 是 N_cutoff 外推，对 b 极敏感；937B 是基础模型规模不是总参数；
- 只有 130B token、验证 loss、5 个零样本任务；模型未收敛，b 依赖 token 数与学习率调度；
- Table 9 的系数是忽略饱和项的 Eq.(7) 拟合，用于任务间比较，不是主文的 Eq.(1) 系数；
- 图 1–6 按论文文字与表格重绘；等损失线、N̄_max 曲线与部分 loss 曲线是示意图，不是原始数据点。

## 构建命令

```bash
cd paper_read/unified-scaling-laws-routed-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 7 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 7 个，最大显示宽度 44；
- 文末 `## 参考文献` 共 24 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,667 汉字 / 7 表 / 7 代码块 / 6 图 / 24 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1240；fig02 1500×1240；fig03 1500×1240
fig04 1500×1240；fig05 1500×1240；fig06 1500×1240
```

## 发布方式

1. 用浏览器打开 `unified-scaling-laws-routed-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Unified Scaling Laws for Routed Language Models，DeepMind，ICML 2022，arXiv:2202.01169v2，2022 年 2 月 9 日
- 文章：2026-12-18
