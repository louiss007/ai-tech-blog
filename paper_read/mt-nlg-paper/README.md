# MT-NLG 530B 论文精读 — 公众号单篇

`mt-nlg-paper.md` / `mt-nlg-paper.html` 是对论文《Using DeepSpeed and Megatron to Train Megatron-Turing NLG 530B, A Large-Scale Generative Language Model》的精读文章，单篇完整版，约 7,600 汉字。

文章的主线不是“530B 有多大”，而是论文标题里的 DeepSpeed + Megatron：数据、张量、流水三条并行轴怎么拼成 3D 并行，一个 530B 副本怎么占 280 张 A100，339B token 的语料怎么洗成 270B token 的训练集，以及 8 个任务上的收益为什么不均匀。

核心结论：3D 并行是这篇论文最耐用的贡献；规模买得到 few-shot SOTA，但买不到均匀收益、公平和对语言的理解；上下文学习对 shot 的分布、顺序和标签比例都很敏感。

## 文件说明

| 文件 | 说明 |
|---|---|
| `mt-nlg-paper.md` | 公众号正文源稿，唯一事实来源 |
| `mt-nlg-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-model-scale.svg` | 530B 规格、与 GPT-3/Gopher 的规模对比、token 账 |
| `images/fig02-3d-parallel.svg` | 8 路张量 × 35 路流水 = 280 GPU/副本 |
| `images/fig03-memory-throughput.svg` | 10.6 TB 模型状态、16.9 TB 激活、280/350/420 节点吞吐 |
| `images/fig04-data-pipeline.svg` | 15 个数据源、CC 五步清洗、339B→270B |
| `images/fig05-report-card.svg` | 买到了 / 没买到 / 没解决的三栏成绩单 |
| `images/*.png` | 5 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、四个关键数字 |
| 01 | 20 字节/参数、16.9 TB 激活、三种并行的取舍、流水气泡公式 |
| 02 | 3D 并行分工、8×35=280、拓扑感知映射、Selene 硬件、吞吐账 |
| 03 | 15 个数据集与配比、CC 五步清洗、模糊去重、去污染、异构 batch |
| 04 | 105 层/20,480 hidden、学习率与 batch ramp、β2=0.95、损失曲线 |
| 05 | 8 个任务（5 类）/ 9 个数据集、zero/one/few-shot 结果、三个读数 |
| 06 | 性别-职业、形容词共现、族裔、宗教、情感；只测量不缓解 |
| 07 | HANS 的 30 个 subcase、2-shot 拐点、shot 分布与标签比例 |
| 08 | 谜语、Jeopardy、代码、算术操作推断、写摘要 |
| 09 | 单体稠密 vs MoE、没有 fine-tuning、0.51 token/参数、工程遗产 |
| 10 | 三句话结论 |
| 参考文献 | 27 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 530B / 105 层 / 20,480 / 128 头 | §3.2 | 参数量、层数、hidden、注意力头 |
| 2,048 / 1,920 | §3.2 | 上下文长度、全局 batch |
| 20 字节/参数 / 10.6 TB | §2.1.1 | 权重 6 + 梯度 6 + Adam 8 = 20 B/参数 |
| 16.9 TB → 8.8 GB | §2.1.1 | 不累积激活 → 1,920 个 micro-batch 的峰值激活 |
| 8 × 35 = 280 | §2.2 | 每副本 GPU 数；105/35=3 层/stage |
| 81% / 90% | §2.1.2 | MB 为 stage 的 4×/8× 时的流水效率 |
| 560 DGX / 1.4 EFLOPS / 312 TFLOPS | §2.3 | Selene 集群规格与单卡 bf16 峰值 |
| 60.1 / 50.2 / 44.4 秒 | §2.4 | 280/350/420 DGX 节点上的迭代时间 |
| 126 / 121 / 113 TFLOPS | §2.4 | 每 GPU 吞吐；约为峰值的 40%/39%/36% |
| 282 / 339 / 380 PFLOPS | 本文粗算 | 节点数 × 8 × 每 GPU 吞吐 |
| 339B / 270B / 0.51 | §3.2 | 语料 token / 实际训练 token / token 每参数 |
| 15 个数据集 | Table 1 | 11 个 Pile 子集 + 2 个 CC 快照 + RealNews + CC-Stories |
| 25% / 90.3% / α=3 / −80% | §3.1.2 | CC 英语正文比例、分类器准确率、Pareto 参数、过滤比例 |
| 1,048,576 / 20×13 / 0.8 | §3.1.2 | HashingVectorizer 维度、LSH band×hash、Jaccard 阈值 |
| 319,781,622 / 35,988 / 1,109 | §3.1.2 | 去重后文档数、去污染切分/删除文档数 |
| 5.0e-5 / 1B / 340B | §3.2 | 学习率、warmup token、余弦衰减目标 token |
| 32→1,920 / 12B | §3.2 | batch ramp 与 ramp token 数 |
| β2=0.95 / 4.0e-3 | §3.2 | Adam 二阶矩、初始化标准差（约 1/√(3H)） |
| 3.15 / 2.31 / 1.85 | §4 | 1B/12B/270B token 时的验证损失 |
| 8.59E23 FLOPs | 6ND 粗算 | 530B×270B×6；约 GPT-3 的 2.7 倍 |
| LAMBADA 76.56/73.06/87.15 | Table 2 | 零/单/少样本；GPT-3 为 76.20/72.50/86.40 |
| RACE-h 47.94/48.42/47.94 | Table 3 | 零/单/少样本；GPT-3 为 45.50/45.90/46.80 |
| BoolQ 78.20/82.51/84.83 | Table 3 | 零/单/少样本；GPT-3 为 60.50/76.70/77.50 |
| Winogrande 73.01/73.72/78.85 | Table 4 | 零/单/少样本；GPT-3 为 70.20/73.20/77.70 |
| HellaSWAG 80.24/80.20/82.42 | Table 4 | 零/单/少样本；GPT-3 为 78.90/78.10/79.30 |
| PiQA 81.99/80.96/83.19 | Table 4 | 零/单/少样本；GPT-3 为 81.00/80.50/82.30 |
| ANLI 36.60/39.70/39.60 | Table 5 | 零/单/少样本；GPT-3 为 35.40/33.90/34.00 |
| HANS 51.61/60.01/73.16 | Table 5 | 零/单/少样本；GPT-2 为 54.79/49.92/49.79 |
| WiC 48.59/51.25/58.46 | Table 6 | 零/单/少样本；GPT-3 为 0.00/48.60/55.30 |
| 78% / −0.77 | §5.2 | 323 个职业中偏男性的比例 / 平均 bias score |
| 70%→100% / 70.2→73 / 78.6 | §6.3 | 0→2 shot 的答案 token 概率、全负例 2-shot、阈值调整 |
| 0.262–0.993 | Table 12 | 32-shot 下 30 个 HANS subcase 的准确率范围 |

十条口径提醒：

- **530B 是 GPT-3 的 3 倍参数，不是 3 倍算力**：270B token vs GPT-3 的 300B；按 6ND 粗算约 2.7 倍算力。
- **“最大”限定在单体稠密模型**：MoE 可以做到 1.6T、1.75T 甚至 10T 总参数；论文自己说参数效率和泛化是否可比还不清楚。
- **126/121/113 是每 GPU 吞吐，不是聚合**：测试条件是 280/350/420 个 DGX 节点、batch 固定 1,920；节点越多，每卡分到的样本越少，单卡效率下降，但聚合吞吐上升。
- **1.4 EFLOPS 是 560 个节点的峰值**：126 TFLOPS 约为单卡 312 TFLOPS 的 40%；不要把峰值当成实测。
- **270B / 339B ≈ 0.8 epoch**：270B/530B ≈ 0.51 token/参数；按后来 Chinchilla 的 ~20 token/参数口径，这是严重欠训练，论文本身没有用这个框架。
- **8 个任务（5 类）/ 9 个数据集**：论文把阅读理解合并为一类；HANS 主要用于上下文学习分析，所以多出一个数据集。
- **Gopher 的 RACE-h 71.60 不能直接比**：论文脚注说它用了不同的 prompt 格式。
- **GPT-3 的 WiC 零样本 0.00 不宜当真**：这是沿用原论文的数字，很可能是评测格式问题。
- **SOTA 是 2022 年初的 zero/one/few-shot 口径**：不是和有监督 specialist 比；RACE 91.40、BoolQ 91.40、Winogrande 91.28、HellaSWAG 93.90、PiQA 90.10、ANLI 51.40、WiC 77.9 仍明显更高。
- **30–40 天是本文按吞吐反推的量级**：论文没有报告总训练时长；实际集群更大，时间可能更短。

## 复现与构建

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。`verify_layout.py` 在 375px / 430px 下检查表格溢出、页面横向滚动和图片加载。
