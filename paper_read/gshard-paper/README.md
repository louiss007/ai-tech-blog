# GShard 论文精读 — 公众号单篇

`gshard-paper.md` / `gshard-paper.html` 是对论文《GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding》的精读文章，单篇完整版，约 7,200 汉字。

文章的主线不是“600B 有多大”，而是“五本账怎么同时算得过来”：**容量、每 token 计算、每设备显存、跨设备通信、可编程性**。前半程拆条件计算：Transformer 每隔一层 FFN 换成 top-2 MoE；门控用专家容量、分组派发、辅助损失、随机路由；证据是 100 语言→英语，600B / 2048 TPU / 4 天 / 22.4 core-years，平均 BLEU 44.3（+13.5）。后半程拆自动分片：注解 API（replicate / split / shard）+ XLA SPMD 分区器，一个程序跑所有设备，编译时间与设备数无关；AllReduce / AllToAll / AllGather / CollectivePermute 把分片接起来。

文章也拆了几个容易被转述带偏的点：

- **600B 是总参数，不是每 token 计算。** 每个 token 只激活 top-2 专家；单 token 计算大致不随专家数增长。
- **“4 天”是墙钟。** 2048 张 TPU v3，成本 22.4 core-years；不是“一台机器 4 天”。
- **和 100 个双语模型比是“1 个模型 vs 100 个模型”。** 22.4 vs 29 core-years；基线每个约 0.4B。
- **和稠密模型比的是 T(96L)。** 2.3B、235.5 core-years、BLEU 36.9；600B 约省 10.5×，BLEU 高 7.4。
- **顶端收益递减。** 150B→600B 只 +0.6 BLEU，成本 +45%，参数 4 倍。
- **容量瓶颈在 128–512 专家之间。** 12L 上 128→512 +3.3，512→2048 +1.3；36L 上是 +4.7 / +0.6。
- **1T 模型结果没进论文。** bfloat16 数值稳定性问题，正式结论上限 600B。
- **加专家偏帮高资源，加深度偏帮低资源。** 参数多不等于所有语言都更好。
- **负载均衡是硬容量 + 软损失。** 溢出 token 走残差；aux loss 的 k 要手调。
- **推理没有单独优化。** 解码每层每 token 都要 dispatch / combine 跨设备通信；论文用与训练相同的集群。
- **只做翻译。** 没有下游 NLU；数据内部、不可复现；评估排除哈萨克语和拉丁语→英语。
- **O(1) 显存是“随专家数”。** 随层数仍线性；rematerialization 用计算换显存。
- **通信是主要成本。** 2048 专家时 AllToAll 占 MoE + Transformer 的 36%，仍是 O(√D)。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gshard-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gshard-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-moe-transformer.svg` | 标准编码器 → MoE 编码器 → MoE 层分片 |
| `images/fig02-top2-gating.svg` | top-2 门控五个部件与容量/分组/辅助损失/随机路由 |
| `images/fig03-spmd-vs-mpmd.svg` | MPMD 与 SPMD，编译时间随设备数增长 vs 常数 |
| `images/fig04-einsum-partition.svg` | Einsum 三种通信：AllToAll / AllReduce / CollectivePermute |
| `images/fig05-scaling-axes.svg` | 深度与专家两条轴，容量瓶颈 128–512 |
| `images/fig06-quality-cost.svg` | 16× 参数 3.6× 成本；600B vs 100 双语 vs T(96L) |
| `images/fig07-efficiency.svg` | O(1) 显存、1.7× 步时、roofline 70%→48%、√D 通信 |
| `images/fig08-lineage.svg` | GShard 的两条线：GSPMD / JAX sharding 与 Switch / GLaM / DeepSeek |
| `images/*.png` | 8 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2006.16668 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | 四个工程挑战；三条设计原则；五本账 |
| 02 | MoE Transformer 公式；每隔一层 FFN；专家分片、其余复制 |
| 03 | top-2；专家容量；分组派发；辅助损失；随机路由；与 2017 版对比 |
| 04 | replicate / split / shard；Algorithm 2 的 einsum 表达；分片推断；复杂度 |
| 05 | MPMD vs SPMD；四个通信原语；Einsum 三种通信；不整除切分；halo 交换 |
| 06 | 100 语言、25B 句对、13B 英语目标；双语与 T(96L) 基线；模型家族；1T 未纳入 |
| 07 | 深度轴 +2.3 到 +3.7；专家轴 +3.3/+1.3 与 +4.7/+0.6；容量瓶颈；高/低资源；Table 2 |
| 08 | 600B 4 天；22.4 vs 29 vs 235.5 core-years；44.3/+13.5；顶端递减 |
| 09 | O(1) 显存；rematerialization；1.7× 步时；roofline；AllToAll √D；Table 4 |
| 10 | 16 条边界：总参数、1T、成本口径、基线、递减、容量、迁移、稳定性、推理、复现 |
| 11 | 影响：GSPMD / JAX sharding；Switch / GLaM / ST-MoE / DeepSeekMoE / V3 |
| 12 | 三句话结论 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 600B / 2 | Table 1 / §2.2 | 最大总参数 / 每 token 激活专家数 |
| 22.4 / 4 天 | Table 3 | 600B 的成本（core-years）/ 墙钟；2048 TPU v3 |
| 16× → 3.6× | Figure 1 | 37B→600B 参数 / 6.1→22.4 成本 |
| 44.3 / +13.5 | Figure 6 | 100 语言→英语平均 BLEU / 相对双语基线 |
| 30.8 | Figure 6 | 100 个双语基线平均 BLEU |
| 235.5 / 36.9 | Table 3 | 稠密 T(96L) 成本 / 平均 BLEU |
| +3.3 / +1.3 | §4.4 | 12L 上 128→512 / 512→2048 的 BLEU |
| +4.7 / +0.6 | Figure 6 | 36L 上 128→512 / 512→2048 的 BLEU |
| 66B / 82B | Table 2 | 到 loss 0.7 的 token 数：150B / 600B |
| 1.7× | §5.2 | 16× 规模（128→2048 专家）的步时 |
| 70% / 48% | §5.2 | roofline 利用率：128 / 2048 专家 |
| 9× | §5.3 | AllToAll：16→2048 分区（128×） |
| 36% | §5.2 | 2048 专家时 dispatch / combine 占比 |

口径提醒：

- 600B 是总参数，不是每 token 计算；每个 token 只走 top-2 专家；
- “4 天”是 2048 张 TPU v3 的墙钟，成本 22.4 core-years；
- 44.3 / +13.5 的基线是 100 个双语模型（每个约 0.4B），不是单个稠密模型；
- 稠密对照是 T(96L)：2.3B / 235.5 core-years / 36.9；
- 150B→600B 只 +0.6 BLEU，成本 +45%，参数 4 倍；
- 1T（2048E, 60L）结果未纳入，正式上限 600B；
- 容量瓶颈 128–512 是该设置下的实验观察，不是定理；
- O(1) 显存是“随专家数”；随层数仍线性；
- 图 1–8 按论文表格和文字重绘，部分是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/gshard-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 8 张图 `naturalWidth=1500`；
- 6 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50（当前最大 50）；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,200 汉字 / 6 表 / 5 代码块 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，宽 1500
fig01 1500×1120；fig02 1500×1120；fig03 1500×1000；fig04 1500×1080
fig05 1500×1120；fig06 1500×1120；fig07 1500×1080；fig08 1500×960
```

## 发布方式

1. 用浏览器打开 `gshard-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：GShard: Scaling Giant Models with Conditional Computation and Automatic Sharding，arXiv:2006.16668，2020
- 文章：2026-12-10
