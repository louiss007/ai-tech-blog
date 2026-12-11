# Switch Transformer 论文精读 — 公众号单篇

`switch-transformers-paper.md` / `switch-transformers-paper.html` 是对论文《Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity》的精读文章，单篇完整版，约 7,700 汉字。

文章的主线不是“1.6 万亿有多大”，而是“把稀疏路由的复杂度压到最低之后，参数与计算如何解耦，代价又落在哪里”。前半程拆结构：把 Transformer 每隔一层的 FFN 换成 top-1 Switch 层，每个 token 只走一个专家；用容量因子、token dropping 和辅助负载均衡损失处理溢出。中间拆训练：选择性精度、0.1× 初始化、专家 dropout，三个补丁把 bfloat16 下的稳定性补齐。后半程拆扩展、下游、并行和万亿模型：同样每 token FLOPs 下最高 7× 预训练加速；101 种语言全部超过 mT5-Base；数据、模型、专家三种并行拼出 1.571T 的 Switch-C，相对 T5-XXL 约 4×。

文章也拆了几个容易被转述带偏的点：

- **7× 是“相同每 token FLOPs 下的预训练加速”，不是“少 7 倍计算”。** Switch 的参数更多，只是每个 token 仍只算一个专家。
- **1.6T 是总参数，不是激活参数。** 每个 token 只激活 1/2048 的专家；Switch-C 的每序列 FLOPs 只有 890B，低于 T5-XXL 的 6.3T。
- **4× 对 T5-XXL 是 Switch-C 的结果。** 它在相同总计算预算下达到固定困惑度；不是所有 Switch 模型、所有下游任务都 4×。
- **30% 是“蒸馏保留教师质量增益的比例”。** 不是“学生达到教师 30% 的绝对质量”；压缩 99% 时保留 28%。
- **下游增益不均匀。** ARC 是明确反例；大模型在 SQuAD / SuperGLUE 上还没有追平 SOTA。
- **最大模型有未解异常。** Switch-C 的 SQuAD 87.7 低于更小的 Switch-XXL 89.6；上游困惑度不是下游能力的充分统计量。
- **top-1 不是普适定理。** 它在 T5、C4、这套容量和辅助损失下工作；后续 GLaM、DeepSeek 等又回到 top-k。
- **稀疏不是免费。** 总参数、总显存、AllToAll 通信都随专家数增长；Switch 省的是每 token 计算。
- **稳定性依赖一整套配方。** 纯 bfloat16 会发散；Switch-XXL 仍有时不稳；Switch-C 反而没有观察到不稳定。
- **No-Token-Left-Behind 没有经验收益。** 重路由溢出 token 在论文里是负结果。
- **推理没有单独优化。** 解码每个 token、每个 Switch 层都要 dispatch / combine；部署主要靠蒸馏。

## 文件说明

| 文件 | 说明 |
|---|---|
| `switch-transformers-paper.md` | 公众号正文源稿，唯一事实来源 |
| `switch-transformers-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-switch-routing.svg` | 标准 Transformer 块 vs Switch 块；top-1 路由 |
| `images/fig02-capacity.svg` | 路由器打分、容量因子 1.0 / 1.5、token 溢出与残差 |
| `images/fig03-scaling.svg` | 参数 vs 测试损失；负对数困惑度 vs 训练步数（7.5×） |
| `images/fig04-speedup.svg` | 墙钟时间：7× 对 T5-Base、2.5× 对 T5-Large |
| `images/fig05-parallelism.svg` | 数据 / 模型 / 模型+数据 / 专家+数据 / 专家+模型+数据 |
| `images/fig06-lineage.svg` | GShard → Switch → GLaM / ST-MoE / DeepSeekMoE / V3 |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2101.03961 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | MoE 的三道坎；四条扩展轴；四本账；为什么 top-1 反直觉 |
| 02 | MoE / Switch 公式；每隔一层 FFN；容量因子；token dropping；辅助损失；Table 1 |
| 03 | 选择性精度；0.1× 初始化；专家 dropout；路由探索；Switch attention 附录 |
| 04 | C4；专家轴；步数 7.5×；墙钟 7×；对 T5-Large 2.5×；2 个专家也有效 |
| 05 | 微调 11 个任务；ARC 例外；蒸馏 30% 增益；101 语言 / 91% 4× |
| 06 | FFN 回顾；B/N/n/m/E/C；五种并行；einsum dispatch；AllToAll |
| 07 | Switch-XXL 395B；Switch-C 1571B；4×；稳定性；下游异常 |
| 08 | 16 条边界：口径、异常、通信、推理、可解释性、模态 |
| 09 | 影响：GLaM、ST-MoE、DeepSeekMoE、DeepSeek-V3 |
| 10 | 三句话结论 |
| 参考文献 | 18 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 7× / 7.5× | Figure 5 / §3.1 | 64 专家 Switch-Base 对 T5-Base：墙钟 / 步数 |
| 2.5× | §3.3 | Switch-Base 对 T5-Large，后者每 token 多用 3.5× FLOPs |
| 1.571T | Table 9 | Switch-C 总参数；2048 专家，15 层 |
| 890B | Table 9 | Switch-C 每序列 FLOPs；T5-XXL 是 6.3T |
| 4× | Abstract / Table 9 | Switch-C 对 T5-XXL 的预训练加速 |
| 101 / 91% | Figure 7 / 8 | mSwitch-Base 超过 mT5-Base 的语言数 / 至少 4× 加速的比例 |
| 30% | Table 6 | 蒸馏保留教师质量增益；压缩 99% 时 28% |
| 576B | §4.1 | 预训练 550k 步 × 2²⁰ token |
| 10⁻² | §2.2 | 辅助损失 α；从 10⁻¹ 扫到 10⁻⁵ |
| <1% | §2.2 | 典型 token 丢弃率 |
| 0.061 / 0.087 | Table 9 | Switch-XXL 对 T5-XXL 在 250k / 500k 步的质量差 |
| 87.7 / 89.6 | §5.6 | Switch-C / Switch-XXL 的 SQuAD，异常点 |

口径提醒：

- 7× 是相同每 token FLOPs 下的预训练加速，不是少 7 倍算力；
- 1.6T 是总参数，每 token 只激活 1/2048 的专家；
- 4× 是 Switch-C 对 T5-XXL，且是预训练到固定困惑度；
- 30% 是教师增益的保留比例，不是绝对质量；
- 101 种语言衡量的是预训练困惑度，不是 101 个下游任务；
- Switch-C 的 SQuAD 异常说明上游困惑度不是下游能力的充分统计量；
- 图 1–6 按论文表格和文字重绘，曲线是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/switch-transformers-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 13 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 5 个，行宽 ≤ 50；
- 文末 `## 参考文献` 共 18 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,765 汉字 / 13 表 / 5 代码块 / 6 图 / 18 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1120；fig02 1500×1160；fig03 1500×1140
fig04 1500×1040；fig05 1500×1180；fig06 1500×1100
```

## 发布方式

1. 用浏览器打开 `switch-transformers-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Switch Transformers: Scaling to Trillion Parameter Models with Simple and Efficient Sparsity，JMLR 23 (2022) 1–40，arXiv:2101.03961
- 文章：2026-12-10
