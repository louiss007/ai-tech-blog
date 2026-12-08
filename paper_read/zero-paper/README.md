# ZeRO 论文精读 — 公众号单篇

`zero-paper.md` / `zero-paper.html` 是对论文《ZeRO: Memory Optimizations Toward Training Trillion Parameter Models》的精读文章，单篇完整版，约 7800 汉字。

文章按论文结构回答四个问题：1.5B 模型的 3GB 权重为什么会在 32GB V100 上训不起来、三级切分如何把每卡模型状态降到 4Ψ/2Ψ/16Ψ/Nd、ZeRO-100B 如何在 400 张 V100 上做到 170B 和 15 PFLOPS、1T 参数是实测还是可行性分析。

## 文件说明

| 文件 | 说明 |
|---|---|
| `zero-paper.md` | 公众号正文源稿，唯一事实来源 |
| `zero-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三种并行、三句话结论 |
| 01 | 16 字节/参数的显存账、激活 60GB、临时缓冲与碎片 |
| 02 | 三个洞察：DP 效率、MP 省内存、状态有时效 |
| 03 | Pos：切优化器状态，4x，通信 2Ψ |
| 04 | Pg：再切梯度，8x，通信 2Ψ |
| 05 | Pp：再切参数，Nd 倍，通信 3Ψ |
| 06 | Table 1 与 Table 2：7.5B/128B/1T 的完整账本 |
| 07 | ZeRO-R：Pa、CB、MD 三块残差内存 |
| 08 | 通信分析：2Ψ、2Ψ、3Ψ，1.5x 是字节数 |
| 09 | ZeRO-100B 的实现范围、C1–C5 与模型配置 |
| 10 | 170B、15 PFLOPS、13B 无 MP、17B Turing-NLG |
| 11 | 1T：16TB 显存账与 140 天/一年的算力缺口 |
| 12 | 十五条边界与常见误读 |
| 13 | 三条贡献、三句话总结 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 16Ψ | §3.1 | 2Ψ 权重 + 2Ψ 梯度 + 12Ψ 优化器状态 |
| 24GB / 60GB | §3.1 / §3.2 | 1.5B 的模型状态 / batch 32、seq 1K 的激活 |
| 8GB | §3.2 | activation checkpointing 后的激活，约 33% 重算 |
| 4x / 8x / Nd | §5 | Pos / Pos+g / Pos+g+p 的内存节省 |
| 2Ψ / 2Ψ / 3Ψ | §7 | Pos / Pos+g / Pos+g+p 的通信量 |
| 7.5B：120→31.4→16.6→1.88GB | Table 1 | Nd=64 的四个阶段 |
| 128B：2048→536→284→32GB | Table 1 | Nd=64 的四个阶段 |
| 1T：16000→4011→2013→15.6GB | Table 1 | Nd=1024 的四个阶段 |
| 170B / 400 GPU | §10.2 | ZeRO-100B + MP=16 |
| 15 PFLOPS | Abstract / §10.2 | 8B–100B 的平均聚合吞吐，>30% 峰值 |
| 38 TFLOPS/GPU | §1 / §10.2 | 100B 模型的每 GPU 吞吐 |
| 10x | Abstract | 相对当时 SOTA 的最高加速 |
| 13B / 128 GPU | §10.4 | 不用 MP，每 GPU 平均 >40 TFLOPS |
| 17B / 10.21 | §10.6 | Turing-NLG，Webtext-103 ppl，41.4 TFLOPS/GPU |
| 1T / 1024 GPU / 16GB | §1 / §9 | 16TB 模型状态的可行性分析 |
| 140 天 / 一年 | §9 | 1T 的训练时间估算，需要 exaflop 系统 |

十三条口径提醒：

- “8 倍模型规模”的基线有歧义：170B / 20B ≈ 8.5 倍，170B / 40B ≈ 4.25 倍；论文两处都用了，比较对象不同；
- “10 倍加速”是相对当时 SOTA、相同模型规模，且 ZeRO 的 per-GPU batch 通常更大，不是通用加速比；
- 超线性是吞吐的超线性：60B 实验里全局 batch 从 64 涨到 1600，不是固定工作量下的加速；
- ZeRO-100B 只实现 Pos+g，没有实现 Pp；1T 是分析，不是实测；
- Table 1 只算模型状态，不含激活、临时缓冲和碎片；128B 的 32GB 是“模型状态刚好”，加激活仍会 OOM；
- Pos/Pg 的“通信量与 DP 相同”依赖 reduce-scatter + all-gather 的实现；如果做完整 all-reduce 再 all-gather，账会变；
- 1.5x 通信量是字节数，不是端到端时间；分析假设带宽 bound，忽略延迟和重叠；
- Pa 主要针对 MP；纯 DP 的激活不复制，Pa 的收益场景不同；Pa+cpu 还会增加 CPU-GPU 搬运；
- Table 2 的“实测与理论吻合”要打折：64 GPU 理论 Pos 7.6B，实测 6.2B；
- 基线是 2019 年 9 月的 Megatron-LM；更晚的 Megatron/FSDP 会更强；
- 13B 的“民主化”是相对 MP/PP 的使用门槛，不是单卡能训 13B；128 张卡仍是资源；
- Turing-NLG 的“最大”是 2020 年 5 月 12 日的状态，有时效；
- Table 4 与 Table 5 在 40B/60B 的 hidden size 上不一致（4096 vs 6144）；正文按 Table 5 的 Figure 2 配置取 6144。

## 构建命令

```bash
cd paper_read/zero-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`，页面无横向溢出；
- 12 张表全部 ≤ 3 列，`tableWidth = wrapperWidth = 390`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7800 汉字 / 12 表 / 8 个 text 代码块 / 5 图 / 30 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `zero-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格、公式块和 5 张图没有横向滚动。

## 版本

- 论文：ZeRO: Memory Optimizations Toward Training Trillion Parameter Models，Microsoft，arXiv:1910.02054v3（2020-05-13），SC 2020
- 文章：2026-12-04
