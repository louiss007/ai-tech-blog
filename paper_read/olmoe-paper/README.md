# OLMoE 论文精读 — 公众号单篇

`olmoe-paper.md` / `olmoe-paper.html` 是对论文《OLMoE: Open Mixture-of-Experts Language Models》的精读文章，单篇完整版，约 7,400 汉字。

文章的主线不是“又一个开源 MoE”，而是“把一个 1B 级 MoE 的设计选择逐项摊开”。OLMoE 的贡献不是新路由，而是受控实验 + 完全开放：6.9B 总参数、1.3B 激活、64 个专家每 token 选 8 个、dropless token-choice、5.1T token；权重、数据、代码、日志和 244 个检查点一起发布。

文章按三本账展开：

- **参数账**：6.9B 总参数里 93% 在专家，1.3B 激活里 63% 在专家；MoE 省计算，不省显存；
- **计算账**：约 3× 的 token / FLOP 节省，为什么落到 128 张 H100 的墙钟只剩约 2×（23,600 vs 37,500 token/s/GPU）；
- **证据账**：粒度、共享专家、路由、上采样、LBL、z-loss、初始化、RMSNorm、QK-Norm、AdamW eps 分别买到了什么，证据强度到哪里。

文章也拆了几个容易被转述带偏的点：

- **“1B-7B”是标签，不是精确值。** 激活 1.3B，总参数 6.9B；前向计算接近 1B 稠密，显存接近 7B；
- **“3×”和“2×”不是同一个东西。** 前者是 token / FLOP 账，后者是墙钟账；
- **“超过 Llama2-13B-Chat”是适配后、选定基准的说法。** 正文表 5 能核到 DeepSeek-3B-16B 的 57.0 vs 57.7，Llama2-13B-Chat 不在表里；
- **共享专家在这个设定下没有增益。** 31 路由 + 1 共享把组合数从 35,960 降到 4,495（约 -90%），性能略差；
- **上采样在长训练预算下不划算。** 从 OLMo-1B 2T 检查点上采样再训 610B，从头训约 500B 追上、600B 反超，相当于原稠密预算的 25%，不是 120%；
- **token-choice 赢在 dropless + LBL 的基线。** EC 吞吐高约 20%，但下游更差；这和 Expert Choice 论文的基线不同；
- **LBL 是稳定器，也是约束。** 没有它第一层会塌到 1–2 个专家；有它又压制“常开专家”的自由分工；
- **路由分析是相关性，不是因果。** 领域/词表专业化不等于删掉专家就掉点，论文没有做删专家消融；
- **论文内部有几处口径不一致。** 5T / 5.1T / 5.133T；适配时用不用 LBL（§4.3 vs 附录 B）；峰值学习率（表 10 vs 附录正文）；4.06T × 1.3 与 5.033T 对不上。

## 文件说明

| 文件 | 说明 |
|---|---|
| `olmoe-paper.md` | 公众号正文源稿，唯一事实来源 |
| `olmoe-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-parameter-ledger.svg` | 稠密 FFN vs 64 专家；总参数 / 激活参数构成 |
| `images/fig02-data-mix.svg` | OLMoE-Mix：DCLM 95.1%；4.06T 唯一 token → 5.133T |
| `images/fig03-three-vs-two.svg` | loss vs token（3×）与 loss vs 墙钟（2×） |
| `images/fig04-decision-map.svg` | 粒度、共享专家、路由、上采样四张证据卡 |
| `images/fig05-mmlu-active.svg` | MMLU vs 激活参数；OLMoE 在 ≤2B 区间最高 |
| `images/fig06-routing-analysis.svg` | 路由饱和、领域专业化、词表专业化 |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML；4–6 列表格按内容分配列宽 |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2409.02060v2 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、四个口径 |
| 01 | MoE 的总参数 / 激活参数账；开放程度五项；受控实验方法与其边界 |
| 02 | 架构配置；参数手算；dropless；LBL / z-loss；OLMoE-Mix；SFT + DPO；开放物 |
| 03 | 1.3B 稠密 vs 1.3B 激活对照；3× token / FLOP；2× 墙钟；显存、AllToAll、GEMM 形状 |
| 04 | 8 / 32 / 64 专家粒度；组合数与边际递减；共享专家为什么没有收益 |
| 05 | EC vs TC；TC 赢的原因；LBL 防塌缩；z-loss 换稳定；三者互相牵制 |
| 06 | 稀疏上采样的账；120% vs 25%；500B 追上、600B 反超；四个混杂因素 |
| 07 | 截断正态、RMSNorm、weight decay、QK-Norm、AdamW eps、数据混合；证据边界 |
| 08 | 预训练后 MMLU / HS / ARC-C / WG；OLMES 平均分；SFT / DPO；0125 版本 |
| 09 | 路由饱和；专家共激活；领域专业化；词表专业化；证明与未证明 |
| 10 | 作者列出的四条局限；证据边界；论文内部口径不一致；影响与后续 |
| 11 | 三句话结论 |
| 参考文献 | 26 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 6.9B / 1.3B | §1、Table 10 | 总参数 / 每 token 激活参数；名字写作 1B-7B |
| 64 / 8 | §2、Table 1 | 每层 64 个专家，每 token 激活 8 个；FFN 1,024 |
| 5.133T | §2、Table 10 | 5,033B 预训练 + 100B 退火；摘要四舍五入为 5T |
| 4.06T | Table 2 | 唯一 token；DCLM 3,860B，占 95.1% |
| 3× / 2× | §4.1.1、Figure 4 | 3× 是 token / FLOP；2× 是 128 张 H100 的墙钟 |
| 23,600 / 37,500 | §4.1.1 | MoE / 稠密每卡每秒 token 数；比值 63% |
| 54.1 / 80.0 / 62.1 / 70.2 | Table 4 | OLMoE 的 MMLU / HellaSwag / ARC-C / WinoGrande，5-shot |
| 71.1 | Table 12 | OLMoE OLMES 11 任务平均；OLMo-7B 75.6，Qwen1.5-3B-14B 78.6 |
| 57.7 | Table 5 | SFT + DPO 后平均；Qwen1.5-3B-14B Chat 57.3，DeepSeek-3B-16B Chat 57.0 |
| 35,960 / 4,495 | §4.1.3 | 32 路由 vs 31 路由 + 1 共享的组合数；少约 90% |
| 29,400 / 24,400 | §4.1.4 | EC / TC 每设备每秒 token；EC 快约 20% |
| 500B / 600B | §4.1.5、Figure 8 | 从头训练追上 / 反超上采样模型的 token 数 |
| 25% / 120% | §4.1.5 | OLMoE 的追上预算 / Komatsuzaki 的优势窗口 |
| 60% / 80% | §5.1、Figure 20 | 1% / 40% 预训练时 top-8 路由饱和率 |
| 244 | Figure 1 | 每 5,000 步一个检查点 |
| 72.7 / 56.3 | 附录 I | 0125 版的 OLMES 平均 / MMLU，对比 71.1 / 54.1 |

口径提醒：

- 3× 是算法账，2× 是系统账；换集群、互联、batch，2× 会变；
- 6.9B 总参数要存进显存；“1B 激活”只省计算，不省权重；
- 54.1 是 5-shot OLMES，不是排行榜上的其他口径；
- 57.7 混合了不同的适配数据和评测子集，不能当成严格同条件对比；
- “超过 Llama2-13B-Chat”只在摘要/结论，正文表 5 没有对应行；
- 图 1–6 按论文表格和文字重绘，曲线与分布是示意图，不是原始训练日志。

## 构建命令

```bash
cd paper_read/olmoe-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 12 张表无横向溢出；5–6 列表格自动降字号并按内容分配列宽；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 9 个，显示宽度 ≤ 40；
- 文末 `## 参考文献` 共 26 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,400 汉字 / 12 表 / 9 代码块 / 6 图 / 26 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1240；fig02 1500×1200；fig03 1500×1280
fig04 1500×1300；fig05 1500×1240；fig06 1500×1400
```

## 发布方式

1. 用浏览器打开 `olmoe-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：OLMoE: Open Mixture-of-Experts Language Models，ICLR 2025，arXiv:2409.02060v2
- 文章：2026-12-10
