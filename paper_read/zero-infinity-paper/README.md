# ZeRO-Infinity 论文精读 — 公众号单篇

`zero-infinity-paper.md` / `zero-infinity-paper.html` 是对论文《ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning》（arXiv:2104.07857；SC 2021）的精读文章，单篇完整版，约 8700 汉字。

文章按论文结构回答四个问题：20 字节/参数的模型状态为什么会在 100B 就撞墙、参数/梯度/优化器/激活三类状态各需要多少带宽、ZeRO-Infinity 如何用 GPU/CPU/NVMe 三级内存和 allgather 聚合带宽把规模推到 1T/32T、以及 25 PFLOPS、超线性和 700x 的边界在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `zero-infinity-paper.md` | 公众号正文源稿，唯一事实来源 |
| `zero-infinity-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、DP/MP/PP 与 ZeRO 背景、20M 模型状态、1T/32T、25 PFLOPS |
| 01 | 1000x 模型 vs 5x 显存、20 字节/参数、100B–100T 的容量账、MSWM/AWM |
| 02 | 效率公式、AIT 推导、70GB/s / 1.5TB/s / 1–4GB/s 三条带宽线、PCIe 12GB/s |
| 03 | 五个设计、Table 2 设备放置、ZeRO-Offload 与 ZeRO-3 的边界、单节点 1T 的资源表 |
| 04 | 模型状态/激活/工作集三件套、memory-centric tiling、8K→64K |
| 05 | bandwidth-centric partitioning：broadcast 12GB/s vs allgather 48/25GB/s |
| 06 | overlap-centric design：NC/CG/GG、预取 i+3/i+2/i+1、反向 reduce-scatter |
| 07 | infinity offload engine：DeepNVMe、pinned memory、NVMe 分块优化器 |
| 08 | 易用性：hooks、external parameter、初始化切分、500B 的 1TB/8TB 对比 |
| 09 | 评测：32T 容量、20T 吞吐、25 PFLOPS、超线性、单节点 1T、消融 |
| 10 | 21 条边界与常见误读 |
| 11 | ZeRO 家族谱系、与 Offload/3D/ZeRO++/FSDP 的关系、未来硬件带宽表 |
| 12 | 三条贡献、三句话总结、延伸阅读 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 20 字节/参数 | §3 / Eq. 2 | p16 2 + g16 2 + p32 4 + g32 4 + m32 4 + v32 4 |
| 240 × n_l × h_d² | Eq. 2 | 20 字节口径的模型状态字节数 |
| 100B / 1T / 10T / 100T | §3 / Fig. 2a | 2TB / 20TB / 200TB / 2PB |
| 32T / 640TB | Abstract / Fig. 1 | 32 节点、512 卡、896TB NVMe 容量 |
| 70GB/s / 1.5TB/s / 1–4GB/s | §4.2 / Fig. 3 | 参数梯度 / 优化器状态 / 激活 checkpoint |
| 12GB/s | Fig. 2b / §5.2.1 | 单条 PCIe Gen3 到单 GPU 的可达带宽 |
| 48 / 25GB/s | §6.1 | DGX-2 单节点 allgather 聚合 CPU / NVMe 带宽 |
| 3.0 / 1.6GB/s | §6.1 | 每 GPU 的 CPU / NVMe allgather 带宽 |
| 64 / 512 GPU | §3 | 100B / 1T 模型状态刚好装下的 GPU 数 |
| 96 节点 / 1536 GPU | §5.1.1 | 100T 模型状态可放入的 NVMe 集群 |
| 0.76TB / 3.08TB | Fig. 2a | 10T / 100T 每节点激活 checkpoint |
| 9.77 / 64 / 400GB | Fig. 2a | 1T / 10T / 100T 的 MSWM |
| 3.56 / 8 / 18GB | Fig. 2a | 1T / 10T / 100T 的 AWM |
| 8K → 64K | §8.5 / Fig. 6b | 2GB 碎片下，tiling factor 16 的最大 hidden |
| 32T / 650B / 50x | Abstract / §8.2 | 集群级容量对比，3D 上限约 650B |
| 20T / 500B / 40x | Fig. 5a | 实测吞吐规模对比；3D 在 500B 还能跑 |
| 1T / 20B / 50x | §5.1 / Fig. 5c | 单节点容量对比；3D 在 >20B OOM |
| 1T / 1.4B / 700x | §8.5 / Fig. 6a | 相对纯数据并行的单节点规模 |
| 25 PFLOPS / 40% | Abstract / §8 | 512 卡聚合吞吐；约峰值 40% |
| 49 / 43 / 34 TFLOPS | Fig. 5a | 5T / 10T / 20T 的每 GPU 吞吐 |
| 48 / 44 / 33 TFLOPS | Fig. 5c | 单节点 10B / 100B / 1T |
| 2.8 PFLOPS / 44 TFLOPS | §8.3 | 4 节点（64 卡）的成绩 |
| 接近 2x | Fig. 6c | 8B、64 卡，梯度 offload vs ZeRO-Offload |
| 最多 1.2x 下降 | Fig. 6e | 小 hidden 下激活 checkpoint offload 的吞吐代价 |
| 3 / 30 / 300 GB/s | Table 3 | 未来 10x/100x 算力下每设备慢内存带宽需求 |
| 1.5 / 15 / 150 TB/s | Table 3 | 未来 10x/100x 算力下慢内存聚合带宽 |
| 70 / 700 / 7000 GB/s | Table 3 | 未来 10x/100x 算力下 GPU-GPU 带宽 |

二十一条口径提醒：

- 20 字节/参数是本文口径，含 FP32 梯度 g32；ZeRO/ZeRO-Offload 的 16 字节不含 g32，差 25%，不能直接相减；
- 32T 是容量上限，不是吞吐成绩；论文实测吞吐到 20T，32T 是 32 节点 NVMe 装得下的结果；
- 50x 有三个分母：32T/650B（集群容量）、1T/20B（单节点容量）、20T/500B=40x（实测吞吐）；1T/1.4B=700x（vs DP）；
- 25 PFLOPS 是 512 卡聚合吞吐，约峰值 40%；单卡最高 49 TFLOPS（5T），20T 时降到 34；
- 20T 的吞吐下降不是 NVMe 带宽，而是每卡 batch 1.25 和 CPU 激活内存不足；
- 超线性是弱扩展（每节点 batch 不变、总 batch 增长），不是固定总 batch 的强扩展；
- “单节点 1T”是 16 卡 + 28TB NVMe + 1.5TB CPU，不是单卡；1T 的模型状态是 20TB；
- “无模型并行”仍然有 16 路数据并行和 ZeRO-3 分片，不是单 GPU；
- 100T 是容量可行性分析（96 节点、2.7PB NVMe），没有 100T 的吞吐或收敛实验；
- GPU 显存不是零：当前 tile 的参数/梯度、AWM、临时缓冲仍在 GPU；tiling 只是把工作集除以 k；
- NVMe 25GB/s 是单节点聚合，每 GPU 约 1.6GB/s；TB/s 级带宽要靠多节点聚合；
- allgather 收益要求每个 rank 的分片在本地 CPU/NVMe；共享存储不会线性扩展；
- GPU-only 时 broadcast 与 allgather 字节数相同，差别只在慢内存搬运；
- 优化器状态要 1.5TB/s，是最难的一块；NVMe 优化器更新受 NVMe↔CPU 带宽限制；
- 重叠不减少字节数，只隐藏延迟；带宽不够或算子太小时仍会慢；
- 激活 checkpoint offload 小 hidden 下最多慢 1.2x，32K/64K 影响小；
- 8K→64K 是在人为 2GB 连续碎片下测的，tiling factor 16 有额外开销；
- external parameter 自动探测覆盖 GPT weight tying、Megatron bias 等场景，更奇特的共享可能要手动注册；
- 论文没有收敛/精度实验；1T“可微调”是容量和吞吐结论，不是“效果一致”；
- 配置是 GPT 风格、序列 1024；长上下文会改变激活/AWM，不能直接外推；
- Table 1 的 1T 行写 GPU 存放，但 512 卡 GPU 总容量 16TB < 20TB 模型状态；读表以正文/图为准；
- 故障恢复、NVMe 寿命、多租户隔离没有展开，生产部署要另算。

## 构建命令

```bash
cd paper_read/zero-infinity-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`，页面无横向溢出；
- 23 张表全部 ≤ 3 列，`tableWidth = wrapperWidth = 390`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 36 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8700 汉字 / 23 表 / 6 个 text 代码块 / 5 图 / 36 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `zero-infinity-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格、公式块和 5 张图没有横向滚动。

## 版本

- 论文：ZeRO-Infinity: Breaking the GPU Memory Wall for Extreme Scale Deep Learning，SC 2021；arXiv:2104.07857v1（2021-04-16）
- 文章：2026-12-04
