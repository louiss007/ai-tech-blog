# ZeRO-Offload 论文精读 — 公众号单篇

`zero-offload-paper.md` / `zero-offload-paper.html` 是对论文《ZeRO-Offload: Democratizing Billion-Scale Model Training》（arXiv:2101.06840；USENIX ATC 2021）的精读文章，单篇完整版，约 7500 汉字。

文章按论文结构回答四个问题：混合精度 Adam 的 16 字节/参数为什么会在 32GB 卡上撞墙、数据流图上为什么“梯度 + 优化器状态 + 优化器计算”下 CPU 是唯一最优解、4M 通信和 8x 显存节省怎么在调度里落地、单卡 13B / 单节点 70B / 128 卡近线性的边界在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `zero-offload-paper.md` | 公众号正文源稿，唯一事实来源 |
| `zero-offload-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、16 字节/参数、三类显存路线、只 offload 模型状态的边界 |
| 01 | 16M 显存账、1.4B/10B/13B 与 32GB 墙、scale-out/scale-up、L2L 的 28M |
| 02 | 数据流图、三个约束、4M 下界、Table 1、8x 节省、唯一最优的假设 |
| 03 | 单卡调度、2M 梯度下传 + 2M 参数回传、随算随传、分块回传、10B 的 4M 量级 |
| 04 | CPU-Adam、SIMD/循环展开/OpenMP、Table 4、内存带宽视角、为什么不让 GPU 做 |
| 05 | DPU、1 步延迟、1.12–1.59x、GPT-2/BERT 收敛、为什么只延迟一步 |
| 06 | 多卡、与 ZeRO-2 共生、单卡 4M/P 与聚合 4M、all-gather、MP 组合 70B |
| 07 | 评测平台、模型配置、模型规模、吞吐、扩展性、40 vs 30 的口径 |
| 08 | 20 条边界与常见误读 |
| 09 | ZeRO 家族谱系、设备层级、什么时候值得用/不值得用 |
| 10 | 三条贡献、三句话总结、延伸阅读 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 16M / 2M / 14M | §3.1 | 模型状态 16 字节/参数；GPU 只留 p16 2M；CPU 承担 14M |
| 4M | §3.4 / §4.1 | 2M 梯度下传 + 2M p16 回传；每迭代 |
| 8x | Table 1 / §3.5 | GPU 模型状态 16M → 2M |
| 13B / 1.4B | Abstract / §6.2.1 | 单卡上限；引言另写 1.2B，10x 是取整 |
| 40 / 30 TFLOPS | Abstract / §1 | 10B offload vs 1.2B/1.4B 不 offload |
| 70B | §6.2.1 | 单 DGX-2、16 卡、MP=8 |
| 50x / 4.5x / 7.8x / 4.2x | §6.2.1 | 分母分别是 PyTorch 1.4B / Megatron 15B / ZeRO-2 ~8–9B / L2L 17B |
| 128 GPU | Abstract / Figure 11 | 10B 近线性聚合吞吐，>30 TFLOPS/GPU |
| 1.12–1.59x | §6.2.4 | DPU，micro batch 8 |
| 92.8 | §6.2.4 | BERT-Large SQuAD F1 |
| 0.22–2.57s | Table 4 | CPU-Adam 延迟（1B–10B） |
| 1.39–14.76s | Table 4 | PyTorch CPU Adam 延迟 |
| 0.10–1.00s | Table 4 | PyTorch GPU Adam 延迟 |
| 28M | §6.2.2 | L2L 的 GPU↔CPU 通信量 |
| 1.5TB / 32GB/s | Table 2 | DGX-2 CPU 内存 / PCIe |

十五条口径提醒：

- “10x”是相对 PyTorch 单卡上限：13B/1.4B ≈ 9.3x，13B/1.2B ≈ 10.8x；论文两个基线并存，摘要取整；
- 40 vs 30 TFLOPS 不是同模型对比：40 是 10B、每卡 batch 10；30 是 1.2B/1.4B、每卡 batch 32；
- 13B 单卡需要约 182GB CPU 内存（14 字节/参数）；10B 需要 140GB；普通工作站跑不了；
- 13B 的 p16 占 26GB，32GB 卡只剩约 6GB 给激活/临时/context；论文配每卡 batch 4；
- 只 offload 模型状态，不 offload 激活；激活问题要靠 checkpointing 或别的办法；
- 8x 是 GPU 模型状态的节省，不是总内存；总量仍是 16M，CPU 内存成为新约束；
- 4M 是通信体积，不是墙钟时间；梯度下传与反向、参数回传与 Adam 都有重叠；
- 4M 是“全量模型状态 offload、只考虑 GPU↔CPU、不 offload 激活”下的下界；部分 offload 可更低，ZeRO-Infinity 的 NVMe 层级会改变最优解；
- 7x 是相对 L2L 的通信量（4M vs 28M），不是端到端 7x；
- DPU 改变训练语义：参数陈旧一步，先正常训练约 40 步再打开；只在 GPT-2/BERT 上验证收敛；
- CPU-Adam 的 6.4x 是相对 PyTorch CPU；相对 GPU Adam，10B 时仍慢约 2.6 倍；
- “128 卡近线性”是聚合吞吐；64/128 卡时 ZeRO-2 反超，因为 offload 仍有 CPU↔GPU 开销；
- 70B 不是单卡：16 卡 + MP=8；单卡上限仍是 13B；
- L2L 单卡能训 17B，比 ZeRO-Offload 的 13B 更大；Offload 赢在吞吐、扩展和 4M 通信；
- Table 1 最后一行写 4M 但节省 8x，按 16M/2M 应为 2M；论文表格更像笔误，正文 8x 为准。

## 构建命令

```bash
cd paper_read/zero-offload-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`，页面无横向溢出；
- 15 张表全部 ≤ 3 列，`tableWidth = wrapperWidth = 390`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 35 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7500 汉字 / 15 表 / 5 个 text 代码块 / 5 图 / 35 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `zero-offload-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格、公式块和 5 张图没有横向滚动。

## 版本

- 论文：ZeRO-Offload: Democratizing Billion-Scale Model Training，USENIX ATC 2021；arXiv:2101.06840v1（2021-01-18）
- 文章：2026-12-04
