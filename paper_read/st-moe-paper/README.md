# ST-MoE 论文精读 — 公众号单篇

`st-moe-paper.md` / `st-moe-paper.html` 是对论文《ST-MoE: Designing Stable and Transferable Sparse Expert Models》的精读文章，单篇完整版，约 8,370 汉字。

文章的主线不是“269B 有多大”，而是“稀疏模型为什么训不稳、为什么微调掉点，以及怎么把这两件事拆成可复现的工程问题”。前半程拆稳定性：在一张 T5-XL FLOP-matched 的对照表里，去掉 GEGLU、去掉 RMS scale、加噪声、收紧 update clipping 都能让模型 3/3 稳定，但质量全部下降；只有 router z-loss 在 3/3 稳定的同时把质量从 −1.755 抬到 −1.741。中间拆微调：稀疏模型更容易过拟合，CB（250 条）验证集输给稠密模型，ReCoRD（13.8 万条）领先；稀疏和稠密需要不同的 batch size、学习率、参数子集和 token 丢弃策略。后半程拆设计：专家数、容量因子、top-n、BPR、sparse-dense stacking、乘法偏置，最后拼出 269B 的 ST-MoE-32B，在多项 NLP 基准上拿到 SOTA，并追踪 token 在编码器/解码器专家间的路由。

文章也拆了几个容易被转述带偏的点：

- **“32B 稠密”是 FLOPs 对标，不是训练过的 32B 稠密基线。** 20.2T 的每序列 FLOPs 是 T5-XXL 的约 3.2 倍；269B 总参数是 32B 稠密模型的 8 倍多，总显存更大。
- **269B 是总参数，不是激活参数。** 按 top-2 设计，每个 token 只走 2 个专家；激活参数远小于 269B。
- **“比 Switch-C 小 1/5”是参数账。** 269B 对 1.571T 约为 1/5.8；但每序列 FLOPs 是 Switch-C 的约 23 倍。
- **router z-loss 不是负载均衡损失。** 它只压 logits 的数值幅度，aux loss 仍然要保留。
- **3/3 稳定不是统计保证。** T5-XL、20k 步、3 个种子；质量差异在 ±0.02–0.06，不能过度解读。
- **SOTA 是 2022 年的快照，且 dev / test 混用。** SuperGLUE 是 test server，SQuAD / TriviaQA 是 dev；跨论文比较要看 split。
- **SuperGLUE 是聚合 SOTA。** RTE、WiC、WSC、ReCoRD、CB 等子任务仍有落后。
- **小任务仍然会掉。** CB、WSC 是明确反例；过拟合假说解释了现象，但没有彻底解决。
- **SQuADv2 的 EM 低于 T5-XXL。** 90.8 对 91.3；F1 略高，但 exact match 是弱项。
- **闭卷 TriviaQA 不如 GPT-3 zero-shot。** 62.3 对 68.0；论文自己承认。
- **WinoGrande XL 的 96.1 偏高。** Table 12 记 96.1，引用前建议回官方提交核对。
- **ARC Easy 有内部口径差。** 正文写 94.8，Table 12 写 95.2。
- **BPR 只能用在编码器。** 解码器用 BPR 会利用未来 token 信息作弊。
- **解码器专家没有明显分工。** 编码器熵 1.2–2.2，解码器 3.4（均匀是 3.5）；多语言专家也不按语言分工。
- **token 丢弃在微调时很鲁棒。** 丢 10%–15% 质量几乎不掉；但预训练阶段的影响没有量化。
- **路由分析是定性的。** 例子是挑出来的，没有因果干预；随机 / 哈希路由也能工作。

## 文件说明

| 文件 | 说明 |
|---|---|
| `st-moe-paper.md` | 公众号正文源稿，唯一事实来源 |
| `st-moe-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-compute-balance.svg` | 总参数 vs 每序列 FLOPs；ST-MoE-32B 的位置 |
| `images/fig02-stability-tradeoff.svg` | 稳定性技巧的质量-稳定权衡 |
| `images/fig03-zloss-precision.svg` | bfloat16 舍入误差；128 / 128.5 的 softmax 例子 |
| `images/fig04-overfit.svg` | CB（250 条）vs ReCoRD（13.8 万条）的训练/验证曲线 |
| `images/fig05-finetune-protocol.svg` | 稀疏 vs 稠密的 batch size / 学习率敏感性 |
| `images/fig06-routing.svg` | 编码器专家分工 vs 解码器均匀路由 |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2202.08906 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | Switch 之后的两条断点；六项贡献；为什么这是设计指南而非新架构 |
| 02 | MoE 公式；容量因子、组大小、aux loss；参数/计算/显存/通信四本账 |
| 03 | 稳定性对照实验；四类技巧；router z-loss；bfloat16 舍入误差；z-loss 的边界 |
| 04 | 过拟合假说；CB vs ReCoRD；子集微调；batch/LR；token 丢弃；哨兵 token；负结果 |
| 05 | 专家数；容量因子与 top-n；BPR；sparse-dense stacking；乘法偏置；设计清单 |
| 06 | ST-MoE-32B 架构；1.5T token；SOTA 成绩单；弱点与口径 |
| 07 | 编码器专家分工；解码器无分工；多语言不按语言分工；定性分析的边界 |
| 08 | 18 条边界：32B 对标、SOTA 口径、小任务、WinoGrande 异常、推理、模态等 |
| 09 | 影响与位置：z-loss、微调协议、Pareto 设计、路由可解释性；MoE 路线图 |
| 10 | 三句话结论 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 269B / 20.2T | Table 11 | ST-MoE-32B 总参数 / 每序列 FLOPs |
| 91.2 / 93.2 | Table 12 / §6.2 | SuperGLUE test / dev 平均分 |
| 74.7 | Table 12 | ANLI R3 test；此前最好 53.4 |
| 95.2 / 86.5 | Table 12 | ARC Easy / Challenge test |
| 47.4 / 41.9 | Table 12 | 闭卷 WebQA / NatQA test |
| 90.8 / 96.3 | Table 12 | SQuADv2 EM / F1；EM 低于 T5-XXL 的 91.3 |
| 62.3 | Table 12 | 闭卷 TriviaQA dev；GPT-3 zero-shot 68.0 |
| 3.2× | 20.2T / 6.3T | ST-MoE-32B 对 T5-XXL 的每序列 FLOPs |
| 1/5.8 | 269B / 1571B | ST-MoE-32B 对 Switch-C 的总参数 |
| 65,536× | Figure 2 | bfloat16 对 float32 的最大舍入误差 |
| −1.741 / −1.755 | Table 4 | router z-loss / baseline 的质量 |
| 0.001 | §3.3 | c_z |
| 1.25 | §5.2 | 推荐的训练容量因子 |
| +7% / +14% | Table 9 | ST-MoE-L / ST-MoE-32B 从 CF 1.25 到 2.0 的步时增幅 |
| 10.6% / 15.6% | Table 5 | 微调时丢弃 token 的比例；SuperGLUE 86.5 / 85.7 |
| 86.9 / 85.1 | Table 20 | 稀疏 / 稠密最佳单点 SuperGLUE |

口径提醒：

- 32B 稠密是 FLOPs 对标，不是训练过的基线；20.2T 是 T5-XXL 的 3.2 倍；
- 269B 是总参数，不是激活参数；总参数是 32B 稠密模型的 8 倍多；
- 1/5 是相对 Switch-C 的参数账，不是相对 32B 稠密；
- router z-loss 只解决数值稳定，不解决负载均衡；
- 3/3 稳定是 3 个种子的结果，不是统计保证；
- SOTA 是 2022 年快照，dev / test 混用，且是聚合指标；
- WinoGrande 96.1 与 ARC Easy 94.8 / 95.2 的口径差，引用前需核对；
- 图 1–6 按论文表格和文字重绘，曲线是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/st-moe-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 11 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 2 个，行宽 ≤ 50；
- 文末 `## 参考文献` 共 25 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,372 汉字 / 11 表 / 2 代码块 / 6 图 / 25 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1220；fig02 1500×1240；fig03 1500×1260
fig04 1500×1260；fig05 1500×1220；fig06 1500×1280
```

## 发布方式

1. 用浏览器打开 `st-moe-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：ST-MoE: Designing Stable and Transferable Sparse Expert Models，arXiv:2202.08906（v2，2022-04-29）
- 文章：2026-12-10
