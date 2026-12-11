# Scaling Laws for Fine-Grained MoE 论文精读 — 公众号单篇

`fine-grained-moe-scaling-paper.md` / `fine-grained-moe-scaling-paper.html` 是对论文《Scaling Laws for Fine-Grained Mixture of Experts》的精读文章，单篇完整版，约 8,000 汉字。

文章的主线不是“MoE 又赢了稠密模型”，而是“MoE 和稠密模型应该怎么比”。2022 年 Clark 等人在固定 130B token、固定专家大小的条件下，得出“MoE 的优势会在更大模型上消失”的结论；本文把训练 token 数和专家大小都放开，新增粒度 G，拟合包含 N、D、G 的 scaling law，再在给定 FLOPs 下求最优配置。结论是：算力最优的 MoE 始终比稠密模型更省，10²⁰ FLOPs 时省 20 倍，10²⁵ 之后超过 40 倍；而常见的 G=1（专家大小等于 FFN）几乎从不是最优，G=1 相对最优 G 大约要多花 1.7–2.2 倍 FLOPs。

文章也拆了几个容易被转述带偏的点：

- **“64 × 1T”不是 1T 总参数。** 论文的记法是 E × N_act，64 是扩展率，1T 是激活参数；E=64 时总非嵌入参数约是激活参数的 43 倍，所以这一行对应约 43T 总参数。
- **20× / 40× 是外推。** 实验只到 3.7B 总参数、130B token、约 2×10¹⁹ FLOPs、G≤16；Table 2 外推到 43T 总参数、7.94T token、4.97×10²⁵ FLOPs、G=64。
- **“always”有四个限定。** 同 FLOPs、双方都取算力最优、在拟合的 scaling law 范围内、以损失为目标；不是同 N、同 D、同显存，也不是任意一个 MoE 都更省。
- **G=1 的代价是约 2 倍，不是 40 倍。** 40 倍是“算力最优 MoE vs 算力最优稠密”的差距；G=1 vs 最优 G 只有约 1.7–2.2 倍（Figure 1(b) 的橙色线）。
- **E=64 是固定的，也是巨大的内存账单。** 总参数/激活参数约 43×；64×7B 对应约 301B 总参数，64×1T 对应约 43T 总参数。算力最优不等于显存可行。
- **本文的 G 不等于 DeepSeekMoE 的 m。** 本文把每个 token 的激活专家参数固定为 1 个 FFN，所以 G 同时是切分倍数和每 token 激活专家数；DeepSeekMoE 的 m 和 K 是分开的，而且有共享专家。
- **只测 C4 训练损失。** 没有 MMLU、HellaSwag、代码或数学评测；损失更低不等于下游更好。
- **路由是 Expert Choice。** 无辅助损失、天然均衡，但依赖 batch；换 token-choice top-k，系数可能变。
- **附录 D 有个标签笔误。** 正文说 E=16，Table 9 也用“16 × …”，但 Table 7 表头仍写“64x…”；按上下文应为“16x…”。

## 文件说明

| 文件 | 说明 |
|---|---|
| `fine-grained-moe-scaling-paper.md` | 公众号正文源稿，唯一事实来源 |
| `fine-grained-moe-scaling-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-problem.svg` | 两个默认假设与一次重新比较 |
| `images/fig02-granularity.svg` | G=1/8/16 的专家切分与激活账 |
| `images/fig03-laws.svg` | 粒度幂律、N/D 幂律、D×G 无交互 |
| `images/fig04-fit.svg` | 联合公式对 16B/33B/66B 的拟合 |
| `images/fig05-wallclock.svg` | FLOPs 最优 vs 墙钟最优、路由项占比 |
| `images/fig06-budget.svg` | 最优 G 与 D/N_act 随预算的变化 |
| `images/fig07-frontier.svg` | MoE vs 稠密的算力最优前沿、20×/40× |
| `images/*.png` | 7 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 7 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `source/paper.pdf` | arXiv:2402.07871 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、12 位作者、100+ 次实验、20×/40×/2×/43× |
| 01 | Clark 等人固定 D 与专家大小；本文放松为同 FLOPs 比较 |
| 02 | E、G、N_act 的定义；E=64 时总参数/激活参数 = 43× |
| 03 | C4、GPT-2 tokenizer、0.5M token batch、EC 路由、G≤16 |
| 04 | 三条经验规律：G 的幂律、N/D 的 Chinchilla 形式、D×G 无交互 |
| 05 | 联合公式 L = c + (a + g/G^γ)/N^α + b/D^β；7 个拟合系数 |
| 06 | FLOPs 公式与 c_f=6、c_r=14；路由占比的手算例子 |
| 07 | Table 2、64×N_act 的记法、43× 总参数换算、bootstrap 区间 |
| 08 | 主结论 20×/40×；“always”的四个限定 |
| 09 | 组合空间、极端 G、LayerNorm、系统成本 |
| 10 | 与 DeepSeekMoE 的坐标差异；生产 MoE 为什么不照抄 G=64 |
| 11 | 十条局限：只测损失、外推范围、E 固定、EC 路由、FLOPs 不等于墙钟等 |
| 12 | 结论：G=1 不是自然常数 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 100+ / 129M–3.7B | §5 | 训练次数 / 总参数范围 |
| 16B–130B / G≤16 | §5, App. A | 训练 token 范围 / 粒度网格 |
| E=64 | §5 | 扩展率固定；每个 token 激活 1 个 FFN 当量 |
| 43× | 由 (8E+4)/12 推出 | 总非嵌入参数 / 激活参数 |
| 18.1 / 0.115 / 30.8 / 0.147 / 2.1 / 0.58 / 0.47 | Table 1 | MoE 拟合系数 a、α、b、β、g、γ、c |
| 16.3 / 0.126 / 26.7 / 0.127 / 0.47 | Table 1 | Dense 拟合系数 |
| 0.015 / 0.019 | §5.4 | 拟合 RMSE / 留出验证 RMSE |
| 2.95e18 / 4.97e25 | Table 2 | 最小 / 最大算力最优点 |
| 8 / 16 / 32 / 64 | Table 2 | 最优 G 随预算上升 |
| 20× / 40×+ | Abstract, §6.3 | 10²⁰ / 10²⁵ 后相对稠密的 FLOPs 节省 |
| 1.7–2.2× | Figure 1(b) | G=1 相对最优 G 的 FLOPs 代价 |
| 4.3B / 43T | 由 43× 推出 | 64×100M / 64×1T 的总参数 |
| 7.94 / 19.7 / 43.7 | 由 Table 2 推出 | 1T / 7B / 100M 的 D/N_act |

## 复现构建

```bash
python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

`build_wechat.py` 只依赖 `pygments`，`render_diagrams.py` 依赖 `playwright`（Chromium）。
