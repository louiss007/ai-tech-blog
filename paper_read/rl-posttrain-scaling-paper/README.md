# RL 后训练 scaling 论文精读 — 公众号单篇

`rl-posttrain-scaling-paper.md` / `rl-posttrain-scaling-paper.html` 是对论文《Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning》的精读文章，单篇完整版，正文约 9,800 汉字，14 张表、9 张图、30 条文献。

文章的主线不是“又一个 RL 配方”，而是论文给出的测量框架：**把 RL 后训练的 test loss 拟合成一条 log-log 直线，用斜率 k(N) 表示学习效率，用截距 E(N) 表示曲线高度，再用 k(N) = K_max / (1 + N_0/N) 描述效率随模型规模的饱和。** 论文以 Qwen2.5 0.5B–72B 为主线，用 5 万多道数学题验证这套拟合；再用 Llama 3 1B–70B 做跨架构检查，总计 63 次 RL 微调。

四条核心结论：

- **更大的模型在 RL 阶段更省算力，也更省数据。**
- **性能与资源量在观测范围内呈 log-log 线性，可跨模型、跨时间外推。**
- **学习效率 k(N) 随模型规模上升，但边际增益在 32B 之后明显变小，逼近 K_max。**
- **数据受限时，总量比唯一性更重要；τ≤25 基本无损，τ=100 才明显过拟合。**

文章同时拆了几个容易被转述带偏的点：

- **test loss 不是交叉熵，也不是通用能力。** 它是 1 − PassRate，在 500 道同分布数学题上评估；500 题本身的二项标准误约 2.2 个百分点。
- **63 是训练次数，不是 63 个尺寸。** Qwen2.5 主实验是 7 个尺寸 × 2 个版本 × 3 次重复 = 42 次；其余是 Llama 3 和补充消融。
- **效率饱和是斜率的上限，不是性能的上限。** K_max 是拟合出的渐近参数；loss 仍然可以继续下降。
- **“大模型更高效”只指 RL 阶段。** 不含预训练成本和推理成本；不能直接翻译成“从零训大模型更划算”。
- **32B 早期赢 72B 的说法，在主图上并不明显。** 论文正文有定性描述，但 Base 主图的 72B 外推线在整个重叠区间都低于 32B。
- **OOD 迁移是有限/方向性证据，不是“完全不迁移”。** 数学内部迁移清晰；代码/STEM 提升有限；逻辑任务在较大模型上出现负迁移。
- **72B-Instruct 的两张表数字不一致。** 原始数据表的 test loss 0.4320（约 56.8% 通过）和 SOTA 表的 Pass@1 0.617，口径没有在正文完全对齐。
- **τ≤25 是局部结论。** 它依赖数学任务、7B 模型、GRPO、课程顺序和这套数据；25 不是普适常数。
- **Llama 与 Qwen 的形状相同、常数不同。** Llama 的 K_max 约 0.09，Qwen 约 0.13–0.16；函数形式能迁移，绝对效率不能。

## 文件说明

| 文件 | 说明 |
|---|---|
| `rl-posttrain-scaling-paper.md` | 公众号正文源稿，唯一事实来源 |
| `rl-posttrain-scaling-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-three-regimes.svg` | 三种资源约束：算力、数据、复用 |
| `images/fig02-loglinear-law.svg` | log-log 直线与 k(N)、E(N) 的含义 |
| `images/fig03-two-protocols.svg` | 跨模型外推与跨时间预测 |
| `images/fig04-efficiency-saturation.svg` | k(N) 饱和曲线与 K_max 对照 |
| `images/fig05-data-reuse.svg` | 数据复用实验构造与 τ 阶梯 |
| `images/fig06-three-concepts.svg` | 水平、斜率、斜率饱和三个概念 |
| `images/fig07-generalization-map.svg` | 数学内/外迁移地图 |
| `images/fig08-loss-decomposition.svg` | 损失分解模型 |
| `images/fig09-checklist.svg` | 工程检查流 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.html` | arXiv HTML v1 原始文件；不是发布物 |
| `source/paper.txt` | 由 v1 HTML 转出的纯文本；v4 数字以 LaTeX 为准；不是发布物 |
| `source/latex/` | arXiv LaTeX 源码（v4），用于核对表格与文献；不是发布物 |
| `source/figs/` | 由论文 PDF 转出的关键图 PNG，用于核对曲线；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、四句话、章节地图、关键数字 |
| 01 | 为什么 RL 需要自己的 scaling 语言；预训练 vs RL 对照 |
| 02 | 实验设计：模型、数据、GRPO、6NT、两种预测协议 |
| 03 | 主公式、k(N) 饱和、C = N·D·φ 一致性、拟合参数 |
| 04 | 算力受限：大模型更省算力、效率饱和、32B/72B 的读法 |
| 05 | 数据受限：换一条横轴，规律还在 |
| 06 | 数据复用：τ≤25 基本无损，τ=100 过拟合 |
| 07 | 跨架构：Llama 3 形状相同、常数不同 |
| 08 | 泛化：数学内部迁移，数学外部很难 |
| 09 | 与 Qwen3、GPT-OSS 的 SOTA 对照及口径提醒 |
| 10 | 附录的损失分解模型：L∞、G(N)、λ(N)、P(N,D) |
| 11 | GRPO rollout 消融：G 与数据/算力预算 |
| 12 | 十二条边界与易误读点、论文没有回答的问题 |
| 13 | 十二条工程清单、三条流程建议 |
| 14 | 结论：能力账、效率账、数据账 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 63 | §1 | 论文口径的 RL 微调总次数，不是 63 个不同尺寸 |
| 0.5B–72B | §2 | Qwen2.5 七个尺寸；同一架构，规模是唯一变量 |
| 50k+ | §1 | 数学训练题数量；guru-RL-92k 数学子集 |
| 500 | §2 | 同分布留出评估集 |
| 3 次 | §3 | 每个 Qwen 配置重复三次 |
| R² > 0.99 | §3.1–§3.3 | 主拟合决定系数；附表最低 0.994 |
| K_max ≈ 0.13–0.16 | 表 4 | Qwen2.5 效率上限；Base/Instruct、Intra/Inter 略有差异 |
| N_0 ≈ 11–28B | 表 4 | Qwen2.5 效率半程规模 |
| τ ≤ 25 | §3.4 | 数据复用基本无损的区间 |
| 6NT | 附录 C.1 | FLOPs 估算：前向 2NT，反向 4NT |
| 0.114 / 0.047 | 按表 4 重算 | 72B / 7B 的 Base k(N)（自然对数） |
| 0.4320 / 0.617 | 表 5 / 表 6 | 72B-Instruct 两张表的 test loss 与 Pass@1，口径不同 |

口径提醒：

- **test loss 是 1 − PassRate。** 不是交叉熵，不是通用能力，也不是标准 benchmark 分数。
- **63 是训练次数。** 主实验 Qwen2.5 部分为 42 次；其余是 Llama 3 与补充消融。
- **K_max 是拟合出的渐近参数。** 数据只到 72B；超过 72B 的行为没有被验证。
- **“更高效”是 RL 阶段的账。** 不含预训练、推理和部署成本。
- **τ≤25 是局部结论。** 换任务、模型、数据分布，阈值可能移动。
- **Llama 与 Qwen 不能直接比绝对参数。** 形状相同，常数不同。
- **32B 早期赢 72B 是定性表述。** Base 主图没有画出明确的交叉。
- **OOD 迁移是方向性证据。** 不要写成“完全不迁移”。
- **72B-Instruct 两张表的数字不要混算。** 保留出处。

## 构建命令

```bash
cd paper_read/rl-posttrain-scaling-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `RL 后训练的 scaling law：63 次实验、0.5B 到 72B 读出的四条规律` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 14 张表全部无横向溢出，最宽的表为 5 列；
- HTML 中 `links=0`、`classes=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,800 汉字 / 14 表 / 9 图 / 30 文献
HTML：375px 与 430px 无溢出，links=0，classes=0
图片：9 张，1500×1140 ～ 1500×1280
```

## 发布方式

1. 用浏览器打开 `rl-posttrain-scaling-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Scaling Behaviors of LLM Reinforcement Learning Post-Training: An Empirical Study in Mathematical Reasoning，Zelin Tan、Hejia Geng、Xiaohang Yu、Mulei Zhang、Guancheng Wan、Yifan Zhou、Qiang He、Xiangyuan Xue、Heng Zhou、Yutao Fan、Zhongzhi Li、Zaibin Zhang、Guibin Zhang、Chen Zhang、Zhenfei Yin、Philip Torr、Lei Bai，arXiv:2509.25300（v1 2025-09-29；v4 2026-04-17），ACL 2026；本文以 arXiv v4 LaTeX 源码与 HTML 核对数字。v1 摘要写 54 次实验，v4 写 63 次；本文以 v4 为准。
- 文章：2026-12-06。
