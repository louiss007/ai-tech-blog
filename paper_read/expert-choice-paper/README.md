# Expert Choice 论文精读 — 公众号单篇

`expert-choice-paper.md` / `expert-choice-paper.html` 是对论文《Mixture-of-Experts with Expert Choice Routing》的精读文章，单篇完整版，约 8,400 汉字。

文章的主线不是“又一个 MoE 变体”，而是“把路由矩阵转置之后，哪本账变好了，哪本账变差了”。前半程拆问题：token-choice 让每个 token 独立选 top-k，负载是涌现出来的，只能靠辅助损失“劝”、靠专家容量“卡”；over-capacity ratio 可达 20%–40%，溢出 token 被丢，step 被最忙的专家拖慢。中间拆方法：每个专家对全 batch token 取 top-k，k = n·c/e，每个专家恰好 k 个 token，负载均衡由构造保证，token 拿到可变数量的专家，不需要辅助损失。后半程拆证据：8B/64E 的 EC-CF2 到 GShard top-2 同等困惑度的步数不到一半，每步还快 20%；11 个 GLUE / SuperGLUE 任务平均 92.6，对 GShard top-2 +2.3、对 Switch top-1 +3.7、对稠密 8B +3.4。

文章也拆了几个容易被转述带偏的点：

- **2× 是“8B/64E、c=2、对比 GShard top-2 的步数加速”。** 墙钟没有单独画图；按 20% 步时差推算的 >2.4× 是推导，不是论文直接报告的数字。
- **“完美负载均衡”是专家级，不是 token 级。** 每个专家恰好 k 个 token；token 可以 0 个，也可以很多个。论文没有报告 0 专家 token 的比例和质量影响。
- **8B/64E 不是 8B 激活。** 总参数 143B，每 token 激活 9.8B；稠密对照是 8.7B，多约 13%，所以对稠密 8B 的“同等激活计算”是近似。
- **变量专家的增益有限。** 压到 2 个专家掉 0.8 分，压到 3 个基本不掉；只有约 3% 的 token 拿 4 个以上。主要增益来自“均衡 + 学到的亲和度”，不是“每个 token 拿不同数量的专家”。
- **Hash Layers 是重要反例。** 它也完美均衡，但 11 任务平均 81.3，比 expert choice 的 84.0 低 2.7 分；均衡本身不够，必须学亲和度。
- **100M/32E 是 EC 和 GS 的最佳规模。** 32E 的总容量比 64E/128E 小，但下游平均分更高；上游困惑度不总是预测下游。
- **7/11 对 T5 11B 是摘要/贡献段的说法。** 正文的稠密对照是 Dense 8B（+3.4），没有 T5 11B 的逐任务表。
- **主结果是单次微调、dev split、无误差棒。** 只有 100M/64E 的消融做了 3 次并报告标准差。
- **自回归生成不直接适用。** 全局 top-k 用了未来 token，破坏因果性；小 batch 服务也没有评估。
- **显存和静态功耗没有解决。** 稀疏激活省动态功耗，不省预留功耗；8B/64E 总参数 143B，论文用 512 张 TPU v4 训练。
- **没有和 Base Layers 做实证对比。** 相关工作里引用了线性分配，但实验里只有 capped EC 的熵正则化 LP。

## 文件说明

| 文件 | 说明 |
|---|---|
| `expert-choice-paper.md` | 公众号正文源稿，唯一事实来源 |
| `expert-choice-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-token-vs-expert-choice.svg` | token-choice vs expert-choice；8 token、4 专家、16 次分配 |
| `images/fig02-routing-matrix.svg` | S → S^T → top-k；P 的 gather / scatter；einsum |
| `images/fig03-routing-distribution.svg` | 专家桶容量 vs token 专家数分布；23% 为 3–4 个 |
| `images/fig04-convergence.svg` | EC-CF2 vs GShard top-2 收敛；专家数 16→128 |
| `images/fig05-downstream.svg` | 四个规模的平均分；8B/64E 对稠密 8B 的逐任务差值 |
| `images/fig06-lineage.svg` | token-choice 与 expert-choice 两条路线；DeepSeek-V3 的 aux-loss-free |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2202.09368 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、三个口径 |
| 01 | token-choice 流程；负载不均、欠专业化、每 token 固定计算；Base Layers / Hash Layers / Hard MoE |
| 02 | S、S^T、k = n·c/e；I / G / P；einsum；8 token 例子；capped EC；架构细节 |
| 03 | 三本账：构造均衡、学到的亲和度、按 token 分配计算；Hash Layers 反例；0 专家盲点 |
| 04 | GLaM 1.6T、Adafactor、无 aux loss；2× 的步数与墙钟；专家数扩展；容量因子 2/1/0.5；稠密对比 |
| 05 | 11 个任务；四个规模平均分；8B/64E 对稠密 8B；100M/32E 异常；7/11 对 T5 11B；微调配方差异 |
| 06 | 路由分布；capped EC（CAP2 / CAP3）；Hash Layers；变量专家的增益量化；0 专家盲点 |
| 07 | einsum、GSPMD 2D sharding、512 TPU v4；显存 / 静态功耗；自回归与小 batch 限制 |
| 08 | 18 条边界：口径、异常、因果性、稳定性、证据强度、部署 |
| 09 | 两条路线；Base Layers / Hash Layers / Switch / DeepSeek-V3；为什么 decoder 仍是 token-choice |
| 10 | 三句话结论 |
| 参考文献 | 18 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2× | Fig. 2 / §4.2 | 8B/64E 的 EC-CF2 到 GShard top-2 同等困惑度的步数不到一半 |
| 20% | §4.2 | GShard top-2 每步比 expert choice 慢 20%（负载不均） |
| >2.4× | 本文推导 | 按“步数不到一半 + 每步快 20%”推算的墙钟加速；论文只声称 >2× |
| 92.6 / 90.3 / 88.9 | Table 2 | 8B/64E 的 EC / GS top-2 / ST top-1，11 任务平均 |
| +3.4 | Table 3 | EC 8B/64E 对稠密 8B（89.2 → 92.6） |
| 143B / 9.8B | Table 1 | 8B/64E 总参数 / 每 token 激活参数 |
| 8.7B | Table 1 | 稠密 8B 的激活参数；EC 比它多约 13% |
| 23% / 3% | Fig. 3 | 100M/64E：3–4 个专家 / 4 个以上专家的 token 比例 |
| 84.0 / 83.2 / 84.0 | 附录 B | EC-CF2 / EC-CAP2 / EC-CAP3，100M/64E，3 次微调 |
| 81.3 | 附录 B | Hash Layers 的 11 任务平均；完美均衡但质量差 |
| 83.0 → 84.0 | 附录 B | GShard top-2 → EC-CF2，100M/64E |
| 16 → 128 | Fig. 2(b) | 固定专家大小，专家数扩展 |
| c = 2 / 1 / 0.5 | Fig. 4(a) | 容量因子；0.5 仍优于 top-1，但平均每 token 只有半个专家 |
| 512 | §4.1 | 8B/64E 训练用的 TPU v4 数量 |
| 1.6T | §4.1 | GLaM 高质量预训练 token 数 |

口径提醒：

- 2× 是步数加速，不是墙钟；墙钟 >2.4× 是按 20% 步时差推算的，论文没有单独画；
- “完美均衡”是专家级；token 可以 0 个，也可以很多个；
- 8B/64E 的激活参数是 9.8B，不是 8B；对稠密 8B 的比较不是精确等计算；
- 92.6 / 90.3 / 88.9 是 11 任务平均，dev split，单次微调；
- +3.4 对稠密 8B 混合了路由和微调配方差异；
- 7/11 对 T5 11B 只在摘要/贡献段，正文没有逐任务表；
- 图 1–6 按论文表格和文字重绘，曲线和分布是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/expert-choice-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 8 张表（1 张 4 列紧凑表），无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 9 个，行宽 ≤ 40（渲染后不换行）；
- 文末 `## 参考文献` 共 18 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,430 汉字 / 8 表 / 9 代码块 / 6 图 / 18 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1240；fig02 1500×1300；fig03 1500×1200
fig04 1500×1200；fig05 1500×1280；fig06 1500×1200
```

## 发布方式

1. 用浏览器打开 `expert-choice-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Mixture-of-Experts with Expert Choice Routing，NeurIPS 2022，arXiv:2202.09368v2
- 文章：2026-12-10
