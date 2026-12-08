# 混合精度训练论文精读 — 公众号单篇

`mixed-precision-paper.md` / `mixed-precision-paper.html` 是对论文《Mixed Precision Training》的精读文章，单篇完整版，约 8,900 汉字。

文章的主线不是“FP16 又快又省，直接换就行”，而是把混合精度拆成三个数值故障与三个补丁：小更新被大权重吃掉，用 FP32 主权重解决；小梯度下溢，用 loss scaling 解决；长归约累积舍入误差，用 FP32 累加解决。论文在六类任务、十五个以上模型上做到与 FP32 同等精度，最大模型 215M 参数；但“2–8 倍”是算术吞吐，“2–6 倍”是 DeepBench 算子，论文没有给端到端加速数字。

文章同时拆了几个容易被转述带偏的点：FP16 的主要风险是动态范围，不是尾数少几位；loss scaling 只平移指数，不增加有效位数；SSD 不缩放会发散，分类网络却不需要缩放；论文的显存账本是 SGD 口径，Adam 下参数相关显存并不会减半；“不改超参”不等于没有新超参，loss scale 本身就是新超参；论文的实验是 2017 年的 CNN/RNN/GAN，没有 Transformer。

## 文件说明

| 文件 | 说明 |
|---|---|
| `mixed-precision-paper.md` | 公众号正文源稿，唯一事实来源 |
| `mixed-precision-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-training-loop.svg` | 一次混合精度训练迭代与三个补丁的位置 |
| `images/fig02-formats.svg` | FP16 / FP32 / BF16 的位布局与范围、精度 |
| `images/fig03-master-weights.svg` | 小更新消失的两种机制与普通话语音实验 |
| `images/fig04-loss-scaling.svg` | 梯度直方图、缩放/反缩放与溢出保护 |
| `images/fig05-arithmetic.svg` | 点积、归约、逐元素的精度策略 |
| `images/fig06-results.svg` | 六类任务的精度成绩单 |
| `images/fig07-speed-memory.svg` | 速度口径逐层打折与每参数显存账 |
| `images/fig08-lineage.svg` | FP16 → AMP → BF16 → FP8 的演进 |
| `images/fig09-checklist.svg` | 工程排查流程 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.txt` | 由 arXiv HTML 转出的纯文本，用于核对数字；不是发布物 |
| `source/paper.html` | ar5iv 原文快照；不是发布物 |
| `source/paper.pdf` | arXiv PDF 快照，用于核对页码与图表；不是发布物 |
| `source/abs.html` | arXiv 摘要页快照；不是发布物 |
| `source/fig1-paper.png` | 论文 Figure 1 的截图，用于核对训练循环；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字 |
| 01 | 三堵墙；与二值化、量化、定点数训练的区别 |
| 02 | FP16 的位布局、2^-24、65504、范围与精度 |
| 03 | 主权重；更新太小的两种机制；2048 比例；显存账 |
| 04 | loss scaling；SSD 直方图；缩放/反缩放；溢出与动态缩放 |
| 05 | 点积、归约、逐元素；Tensor Core 的 FP32 累加 |
| 06 | 一次完整迭代；每个张量的精度归属；顺序问题 |
| 07 | ILSVRC、检测、语音、翻译、语言模型、DCGAN |
| 08 | 2–8× / 2–6× 的口径；Amdahl；SGD 与 Adam 的显存账 |
| 09 | 十条转述边界 + 论文局限 + 时代/优化器/分布式/推理边界 |
| 10 | AMP、BF16、FP8；格式对比与不变的三件事 |
| 11 | 十二条工程清单 + 症状排查表 + 最小配方 |
| 12 | 三句话结论 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2^-24 | §3.1 | FP16 最小次正规数；小于它的值变成 0 |
| 65504 | §3.2 | FP16 最大有限值；再大变成 inf |
| 11 位 | §3.1 | FP16 的 10 位尾数 + 1 位隐含位 |
| 2048 | §3.1 | 权重/更新比；超过它更新可能被右移出尾数 |
| 约 5% | §3.1 | 权重梯度中指数小于 -24 的比例 |
| 80% | §3.1 | 直接更新 FP16 权重的普通话语音相对精度损失 |
| 8 | §3.2 | SSD 的 loss scale；不缩放会发散 |
| 128 | §4.5 | bigLSTM 的 loss scale；不缩放 300K 迭代后发散 |
| 8–32K | §3.2 | 论文试过的常数 loss scale 范围；很多网络不用 |
| 67% | §3.2 | SSD 激活梯度中为 0 的比例 |
| 2–8 倍 | §1 | 近期 GPU 上 FP16 的算术吞吐 |
| 2–6 倍 | §5 | Volta 上 DeepBench 受带宽限制算子的加速 |
| 115M / 215M | §4.3 | 英文 / 普通话 DeepSpeech 2 参数量 |
| 15+ | §4 | 论文覆盖的模型数量（按正文统计） |
| 30 条 | 文末 | 参考文献数量 |

十二条口径提醒：

- **2–8 倍是算术吞吐**：不是端到端训练加速；论文明确说完整网络的加速取决于库和框架，留作未来工作。
- **2–6 倍是 DeepBench 算子**：受内存或算术带宽限制时成立；延迟受限时更低。
- **“显存减半”没算优化器状态**：SGD 下主权重 + FP16 副本 + 梯度仍是 8 字节/参数；减半的是激活。
- **Adam 下参数相关显存不降**：主权重 4 + 副本 2 + 梯度 2 + m/v 8 = 16 字节/参数，与 FP32 Adam 相同。
- **80% 是相对精度损失**：普通话语音模型直接更新 FP16 权重的结果；不是准确率掉 80 个百分点。
- **2048 是更新被吃掉的边界**：权重/更新 ≥ 2048 时，更新可能被右移出 10 位尾数；2048 倍时还可能靠舍入救回。
- **loss scaling 不增加精度**：它只平移指数，让小数落进 FP16 区间；落进去后仍然只有 11 位有效数字。
- **loss scaling 不是总需要**：ILSVRC 分类网络、DCGAN 不需要；SSD 用 8，bigLSTM 用 128。
- **SSD 不缩放会发散**：这是论文里最硬的失败证据；缩放后 mAP 76.9 → 77.1。
- **分类精度差值是运行噪声**：六个 CNN 的差值在 ±0.3 个百分点内，方向不一致；论文说的是“匹配”，不是“更好”。
- **不能直接推广到 Transformer/LLM**：论文实验是 CNN、LSTM、DeepSpeech 2、DCGAN，发表于 2017 年 10 月。
- **“不改超参”不等于没有新超参**：loss scale 就是新超参；论文用常数 8–32K，今天用动态缩放。

## 构建命令

```bash
cd paper_read/mixed-precision-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `混合精度训练精读：用 FP16 训练，为什么精度没有掉` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 23 张表全部 ≤ 6 列，无横向溢出；6 列表已压缩字号与列宽；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,900 汉字 / 23 表 / 9 图 / 30 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1200 ～ 1500×1300
```

## 发布方式

1. 用浏览器打开 `mixed-precision-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Mixed Precision Training，Paulius Micikevicius、Sharan Narang 等 11 人，arXiv:1710.03740v1（2017-10-10），ICLR 2018；本文以 ar5iv HTML 转文本为准。
- 文章：2026-12-05。
