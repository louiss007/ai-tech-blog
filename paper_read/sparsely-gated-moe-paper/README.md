# 稀疏门控 MoE 论文精读 — 公众号单篇

`sparsely-gated-moe-paper.md` / `sparsely-gated-moe-paper.html` 是对论文《Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer》的精读文章，单篇完整版，约 7,400 汉字。

文章的主线不是“137B 参数有多大”，而是“容量与计算怎么解耦”。前半程先算四本账（容量、计算、显存、通信），再拆三个设计：**结构**把 MoE 做成通用层，n 个专家 + 一个 top-k 门控，每个 token 只算少数专家；**工程**用数据并行 + 模型并行解决 shrinking batch，用大隐层提高计算/通信比，用 importance 与 load 两个 CV² 损失兜住负载塌缩；**证据**在 1B Word、100B Word、单语与多语翻译上分别给出 24%、39%、+1.34/+1.12 BLEU。

文章也拆了几个容易被转述带偏的点：

- **“1000×”是容量口径的数量级说法。** 按 137.7B 对 151M 算约 912×；而且这是总参数，不是每 token 计算。
- **稀疏不省存储和通信。** 省的是“每个 token 激活的专家数”；总参数仍要存，专家输入输出仍要跨设备传。
- **“6%”是 ops/timestep 口径。** 只数前向乘加，不含反向、softmax 训练和通信；而且是控制 epoch 后与已发表 151M ops 模型比。
- **24% 和 39% 的基线不同。** 24% 是 1B 词 MoE-4096-h 对 MoE-4（34.1 对 45.0）；39% 是 100B 词 MoE-65536 对 4xLSTM-512（28.9 对 47.0）。
- **翻译的 +1.34 是相对 GNMT。** 相对 GNMT+RL（39.92）只高 0.64；En→De 的 +1.12 同理。
- **翻译模型改了结构。** 编码器/解码器 LSTM 从 9/8 减到 3/2，比较的是“更浅 LSTM + MoE”对“更深 GNMT”。
- **top-k 门控不可微。** 未被选中的专家没有门控梯度；噪声、负载损失和 k>1 的可微性都是绕行方案，不是理论保证。
- **负载均衡是软约束。** CV² 损失降低不均衡，但不保证每个专家都被充分训练；w_importance / w_load 要手调。
- **65536 是甜点，131072 反而变差。** 100B 词上，65536 专家（68.8B 参数）困惑度 28.9；131072 专家（137.7B）回升到 29.2，效率掉到 0.30 TFLOPS/GPU。
- **专家专业化是定性证据。** Table 9 是按门控值排序的 top contexts，能说明“有专业化”，不能说明专业化程度或稳定性。

## 文件说明

| 文件 | 说明 |
|---|---|
| `sparsely-gated-moe-paper.md` | 公众号正文源稿，唯一事实来源 |
| `sparsely-gated-moe-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-architecture.svg` | MoE 在 LSTM 之间的位置与层内结构 |
| `images/fig02-gating.svg` | 稠密 Softmax vs 稀疏 Noisy Top-K |
| `images/fig03-shrinking-batch.svg` | 朴素切片 vs 数据+模型并行合并 batch |
| `images/fig04-load-balance.svg` | 负载塌缩与两个 CV² 损失 |
| `images/fig05-1b-results.svg` | 1B Word 的容量/算力两条曲线 |
| `images/fig06-100b.svg` | 100B Word 的专家数-困惑度曲线 |
| `images/fig07-specialization.svg` | Table 9 的三个专家上下文卡片 |
| `images/*.png` | 7 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 7 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | 容量/算力二次方账；五条挑战；四本账；条件计算前作 |
| 02 | MoE 公式；专家结构；层级 MoE；残差连接 |
| 03 | Softmax 门控；Noisy Top-K；噪声/稀疏/Softplus；可微性 |
| 04 | shrinking batch；数据+模型并行；卷积性；循环 MoE |
| 05 | 网络带宽；专家隐层大小；计算/IO 比 |
| 06 | 负载塌缩；importance loss；load loss；初始化；Table 6 |
| 07 | 1B Word：8M ops、4/32/256、256/1024/4096、Table 1、6% 口径 |
| 08 | 100B Word：32→131072、65536 甜点、39%、99.994%、显存优化 |
| 09 | 机器翻译：GNMT 改造、BLEU、多语、严格均衡门控 |
| 10 | 专家专业化：Table 9、定性证据 |
| 11 | 12 条边界：容量口径、存储、6%、可微性、负载、效率、数据、翻译、注意力 |
| 12 | 影响：GShard / Switch / GLaM / DeepSeekMoE / DeepSeek-V3 |
| 13 | 三句话结论 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 137.7B / 4 | Table 8 | 最大总参数 / 每 token 激活专家数 |
| 68.8B / 65536 | Table 8 | 100B 词甜点的总参数 / 专家数 |
| 28.9 vs 47.0 | Table 8 | 100B 词困惑度，降 38.5%（论文写 39%） |
| 34.1 vs 45.0 | Table 7 | 1B 词 MoE-4096-h vs MoE-4，降 24.2% |
| 8.9M / 151M | Table 1 | 低预算 MoE vs 已发表最佳 ops/timestep，5.9% |
| 99.994% | 第 5.2 节 | 65536 专家时的层稀疏度（4 / 65536） |
| 40.56 / 39.22 | Table 2 | En→Fr BLEU，+1.34（相对 GNMT） |
| 26.03 / 24.91 | Table 3 | En→De BLEU，+1.12（相对 GNMT） |
| 3.35 / 4.14 | Table 5 | 多语 dev 困惑度，−19% |
| 17.80 / 1.14 | Table 6 | 无均衡 vs 0.1+0.1 的最大/平均负载 |
| 0.30–1.56 | Table 1/8 | TFLOPS/GPU 范围（理论峰值 4.29） |
| 912× | 137.7B / 151M | “1000×”的实际比例，约三个数量级 |

口径提醒：

- 24% 是 1B 词上 MoE-4096-h 对 MoE-4；39% 是 100B 词上 MoE-65536 对 4xLSTM-512，两者不是同一组基线；
- 6% 是 ops/timestep，只数前向乘加；不是 wall-clock，也不含反向和通信；
- 低预算 MoE 的 34.1 只比已发表 10-epoch 的 34.7 好 0.6；真正明显超过 100-epoch 30.6 的是中、高预算模型；
- BLEU 的 +1.34 / +1.12 是相对 GNMT；相对 GNMT+RL 分别是 +0.64 / +1.37；
- 翻译模型把 LSTM 层数从 9/8 减到 3/2，比较的是“更浅 LSTM + MoE”对“更深 GNMT”；
- 65536 专家是甜点；131072 专家困惑度回升，且效率掉到 0.30 TFLOPS/GPU；
- Table 9 是定性证据，不是定量专业化指标；
- 图 5/6 的曲线按论文表格重绘，坐标是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/sparsely-gated-moe-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 7 张图 `naturalWidth=1500`；
- 7 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符（当前最大 38）；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,400 汉字 / 7 表 / 6 代码块 / 7 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：7 张，宽 1500
fig01 1500×1080；fig02 1500×960；fig03 1500×1000
fig04 1500×960；fig05 1500×1120；fig06 1500×1080；fig07 1500×1080
```

## 发布方式

1. 用浏览器打开 `sparsely-gated-moe-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 7 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Outrageously Large Neural Networks: The Sparsely-Gated Mixture-of-Experts Layer，ICLR 2017，arXiv:1701.06538
- 文章：2026-12-10
