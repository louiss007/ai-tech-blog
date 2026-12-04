# ZeRO++ 论文精读 — 公众号单篇

`zeropp-paper.md` / `zeropp-paper.html` 是对论文《ZeRO++: Extremely Efficient Collective Communication for Large Model Training》（ICLR 2024）的精读文章，单篇完整版，约 8600 汉字。

文章按论文结构回答四个问题：ZeRO-3 的 3M 通信量是怎么来的、三次集合通信分别怎么压、0.75M 的账为什么不是 4 倍加速、384 张 V100 上的 2.16x/3.3x 各自对应什么配置。

## 文件说明

| 文件 | 说明 |
|---|---|
| `zeropp-paper.md` | 公众号正文源稿，唯一事实来源 |
| `zeropp-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、3M 通信账、低带宽/小 batch 两个场景、为什么现有压缩方法不适用 |
| 01 | 三次通信与 qwZ/hpZ/qgZ 的对应关系、3M→0.75M |
| 02 | qwZ：分块量化、8/6/4/2-bit、精度证据、附带收益与代价 |
| 03 | hpZ：primary/secondary 两级分片、训练迭代时序、显存公式、N 旋钮、MiCS 对比 |
| 04 | qgZ：ring 逐跳量化、1-hop/2-hop all-to-all、梯度错位与切片重排、精度设计、重叠与 kernel |
| 05 | 通信账：0.75M 是跨节点体积、已低于 DP 的 2M、4x 不是端到端时间 |
| 06 | 实现：权重/梯度通信重叠、kernel 消融 15→36.16 TFLOPs/GPU |
| 07 | 评测：384 卡扩展性、18B–138B、A100、10GbE、RLHF、降带宽门槛 |
| 08 | 收敛：13B 预训练、30B 微调、0.27%–0.41% 与 2-bit 掉点 |
| 09 | 十六条边界与常见误读 |
| 10 | 与 ZeRO、FSDP/HSDP/MiCS、1-bit 方法、量化、集合通信的关系 |
| 11 | 三条贡献、三句话总结、什么时候值得用 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 3M / 0.75M | §3.4 / Table 4 | 2 次 all-gather + 1 次 reduce-scatter；跨节点体积降 4x |
| 0.5M / 0 / 0.25M | Table 4 | 前向 qwZ / 反向 hpZ / 梯度 qgZ |
| 2.16x | Abstract / Table 1 | 384 V100、18B、1 IB、1K token；14.15→30.57 |
| 2.4x | Intro / Figure 6 | 64 V100、18B、1 IB、1K token；15→36 |
| 3.3x | Abstract / Figure 8 | RLHF、Llama-2-70B、64 GPU；Figure 8 为 3.28x |
| 4x | Table 8 | 10GbE、18B、512 token；2.51→10.03 |
| 8.9x / 114x | Appendix B.2 | hpZ 相对 ZeRO-3 / 相对标准 DP；100B、P=1024、N=16 |
| 1.56GB / 14.06GB | Figure 12 | 100B 每卡模型状态：ZeRO-3 vs hpZ |
| 15 / 19.73 / 21.6 / 31.40 / 36.16 | Table 3 | 18B、64 V100 的 kernel 消融，TFLOPs/GPU |
| 13B / 30B | Abstract | 预训练收敛上限 / 微调收敛上限 |
| 0.27%–0.41% | §4.3 | 4-bit 困惑度偏差；只覆盖 OPT-13B 与 LLaMA-30B |
| +1.4% / +23% | Table 2 | OPT-1.3B 的 4-bit / 2-bit 困惑度偏差 |
| 24 / 384 / 16 | §4.1 | 24 台 DGX-2、384 张 V100、每台 16 张 |
| 120 TFLOPs | §4.1 | V100 FP16 峰值，用于峰值利用率 |
| 32 A100 / 64 V100 10GbE | Table 1(b) / Table 8 | 额外平台 |

十五条口径提醒：

- “4x”是跨节点通信字节数，不是端到端加速比；0.75M 不含节点内通信，qgZ 的两级 all-to-all 总流量其实增加了；
- “2.16x”是 384 卡、18B、1 IB、1K token；论文摘要的 “2.16x at 384 GPU scale” 对应这一条；
- “2.4x”是 64 卡、18B、1 IB、1K token（15→36）；论文正文把它写到了 384 卡，但 Figure 6 的 384 卡柱读数是 14→31，约 2.2x；
- “3.3x”是 RLHF、Llama-2-70B、64 卡、8 IB；不是预训练加速比；128 卡时降到 2.03x；
- “4x”是 10GbE、18B、512 token；V100 8 IB 上只有 1.1–1.3x，不要拿 4x 当通用加速比；
- hpZ 的 “0” 只是跨节点 all-gather 为 0；节点内还要 all-gather，primary 副本和优化器状态仍按全局分片更新；
- hpZ 的 8.9x 是 100B/1024/16 的具体结果；P 或 N 变了，比例会变；模型要能放进一个节点；
- qgZ 依赖 all-to-all 友好的胖树/全双工拓扑；oversubscribed、环状或跨域链路上，all-to-all 可能比 ring 更差；
- 8-bit 分块是安全区；8-bit 非分块会发散；6-bit 在 13B 预训练上接近基线；4-bit 在微调上可用但要看模型；2-bit 小模型会明显掉点；
- “4-bit 偏差 0.27%–0.41%”只覆盖 OPT-13B（+0.4%）和 LLaMA-30B（+0.3%）；OPT-1.3B 的 4-bit 是 +1.4%，2-bit 是 +23%；
- Table 1 的 Speedup 列写“90%”“94%”，含义是“吞吐提高 90%/94%”，即 1.90x/1.94x，不是 0.90x；
- 引言说 “10–138B”，主表从 18B 开始；10B 的结果没有在主表出现；
- 384 卡是最大评测规模；论文的 trillion-level 是愿景，没有 1T 实验；
- ZeRO++ 不省激活和优化器状态，也不替代 TP/PP；它是与 3D 并行正交的通信层；
- “训练完即可量化推理”只适用于 qwZ 的权重；论文没有给低比特推理的延迟/吞吐评测，也没有下游任务/RLHF 质量评测。

## 构建命令

```bash
cd paper_read/zeropp-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`，页面无横向溢出；
- 20 张表全部 ≤ 3 列，`tableWidth = wrapperWidth = 390`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 36 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8600 汉字 / 20 表 / 12 个 text 代码块 / 5 图 / 36 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `zeropp-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格、公式块和 5 张图没有横向滚动。

## 版本

- 论文：ZeRO++: Extremely Efficient Collective Communication for Large Model Training，ICLR 2024；arXiv:2306.10209（2023-06-16，初版标题为 “Giant Model Training”）
- 文章：2026-12-04
