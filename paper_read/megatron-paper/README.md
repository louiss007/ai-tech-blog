# Megatron-LM 论文精读 — 公众号单篇

`megatron-paper.md` / `megatron-paper.html` 是对论文《Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism》的精读文章，单篇完整版，约 6400 汉字。

文章按论文结构回答四个问题：单张 V100 为什么装不下 8.3B、列并行 + 行并行如何把同步点挪到末尾、8.3B 如何扩展到 512 张卡并保持 76% 的扩展效率、BERT 为什么必须先改 LayerNorm 位置才能继续 scale。

## 文件说明

| 文件 | 说明 |
|---|---|
| `megatron-paper.md` | 公众号正文源稿，唯一事实来源 |
| `megatron-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-05.svg` | 5 张配图的矢量源文件 |
| `images/fig01-05.png` | 5 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三种并行、三句话结论 |
| 01 | 16 字节/参数的显存账、数据/流水/层内并行、NVSwitch 带宽 |
| 02 | 列并行 + 行并行、GeLU 前的同步点、f/g 共轭算子 |
| 03 | MLP 块、通信量 b×s×H、dropout 与残差复制 |
| 04 | 自注意力按头切、每层前向 2 次 + 反向 2 次 all-reduce |
| 05 | Embedding 按词表切、输出层与交叉熵融合、词表 padding |
| 06 | 复制 vs 切分、随机数生成、8 路模型并行 × 64 路数据并行 |
| 07 | 174GB 语料、LSH 去重、1/√(2N) 初始化、GPT-2/BERT 超参 |
| 08 | 弱扩展 77%/74%、76% 的算法、强扩展、注意力头数的影响 |
| 09 | GPT-2 355M/2.5B/8.3B、WikiText103/LAMBADA、评测口径 |
| 10 | BERT post-LN vs pre-LN、336M/1.3B/3.9B、下游结果 |
| 11 | 16B 上限、流水并行缺席、优化器显存、评测范围 |
| 12 | 三样贡献、3D 并行、三句话总结 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 8.3B / 512 卡 / 8 路 | Abstract、Table 1–2 | 512 = 8 路模型并行 × 64 路数据并行 |
| 15.1 PFLOPS | Abstract、§5.1 | 整个应用维持的持续算力 |
| 39 TFLOPS | §5.1 | 1.2B 单卡基线，DGX-2H 单卡峰值的 30% |
| 76% | Abstract | 15.1 / (39×512) ≈ 75.6%，四舍五入 |
| 77% / 74% | §5.1 | 8 路模型并行 / 512 卡模型+数据 |
| 4 次 all-reduce | §3、Figure 4 | 每层前向 2 次、反向 2 次 |
| 10.81 / 66.51% | Table 3 | 8.3B 的 WikiText103 ppl / LAMBADA acc |
| 15.79 / 63.24% | Table 3 | 此前 SOTA：kNN-LM / GPT-2 |
| 1.58 / 1.30 / 1.16 | §5.3 | 336M/1.3B/3.9B 的 3% 留出集 ppl |
| 89.5 / 90.9 | Table 5 | 3.9B 单模型 / 5 路集成的 RACE |
| 174 GB | §4.1 | LSH 去重后的语料 |
| 300 / 100 GB/s | §5 | 单机 NVSwitch / 服务器间互联 |

九个口径提醒：

- 76%、77%、74% 不是同一件事：77% 是 8 卡模型并行的弱扩展，74% 是 512 卡模型+数据的弱扩展，76% 是整个应用相对单卡基线的比例；
- 2.5B 的 LAMBADA 是 61.73%，低于此前 SOTA 63.24%；真正超过 SOTA 的是 8.3B；
- 3.9B 在论文发表时只训了 1.5M 迭代，仍在继续训练，下游结果不是最终收敛值；
- 8.3B GPT-2 用 24 个注意力头，扩展性实验用的是 32 头；Table 7 显示 24 头的扩展效率更高（80% vs 77%）；
- 论文说 8.3B 是“最大的从左到右 Transformer 语言模型”，不是所有 Transformer 中最大；
- WikiText103 测试集 8-gram 与训练集最多 10.8% 重叠，LAMBADA 1.4%；WikiText103 测试集与自身训练集已有 9.09% 重叠；
- 16 字节/参数、132.8GB、8.3B/8≈1.04B/卡、约 157B token 都是按论文配置推算，不是论文直接给出的数字；
- Table 6 的超参表把 3.9B 写成 3.8B，正文和 Table 4/5 都是 3.9B；
- 论文只实现了层内并行 + 数据并行，没有实现流水并行；“正交”是设计主张，不是端到端对比结论。

## 构建命令

```bash
cd paper_read/megatron-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`，页面无横向溢出；
- 17 张表全部 ≤ 3 列，`tableWidth = wrapperWidth = 390`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 29 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6400 汉字 / 17 表 / 1 个 Python 代码块 + 7 个 text 块 / 5 图 / 29 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，1500×860
```

## 发布方式

1. 用浏览器打开 `megatron-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格、公式块和 5 张图没有横向滚动。

## 版本

- 论文：Megatron-LM: Training Multi-Billion Parameter Language Models Using Model Parallelism，NVIDIA，2019 年 9 月首次公开，arXiv:1909.08053v4（2020-03-13）
- 文章：2026-12-04
