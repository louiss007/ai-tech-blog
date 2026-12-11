# Prompt Tuning 论文精读 — 公众号单篇

`prompt-tuning-paper.md` / `prompt-tuning-paper.html` 是对论文《The Power of Scale for Parameter-Efficient Prompt Tuning》的精读文章，单篇完整版，约 6,900 汉字。

文章的主线不是「只训 0.01% 参数就能打平微调」，而是「规模让软提示从不够用变成够用」。论文用 T5.1.1 的五个尺寸在 SuperGLUE 上做 scaling 消融：T5-XXL（11B）上 prompt tuning 与全量微调只差 0.1 分，T5-Base（248M）上还差 10 分；默认配置需要一次性的 LM adaptation，原始 T5 的 span corruption 目标会让 Base/Large/XL 直接 0%。文章保留了这些容易被省略的口径。

## 文件说明

| 文件 | 说明 |
|---|---|
| `prompt-tuning-paper.md` | 公众号正文源稿，唯一事实来源 |
| `prompt-tuning-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-gap-closing.svg` | 四个尺寸上的 scaling 曲线与 Base/XXL 差距 |
| `images/fig02-architecture.svg` | Model Tuning 与 Prompt Tuning 的存储/训练对比 |
| `images/fig03-prompt-length.svg` | 五个尺寸上的 prompt 长度消融 |
| `images/fig04-pretraining.svg` | span corruption / +sentinel / LM adaptation |
| `images/fig05-lm-adaptation.svg` | 0K / 10K / 50K / 100K adaptation 步数 |
| `images/fig06-domain-shift.svg` | MRQA 与 QQP/MRPC 域迁移差值 |
| `images/fig07-ensemble.svg` | 5-prompt ensemble 的平均/最好/集成 |
| `images/fig08-param-efficiency.svg` | 参数占比与 log 刻度参数量 |
| `images/*.png` | 8 张 2x PNG，1500×1000 ～ 1500×1240 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽取纯文本 |
| `source/paper_ar5iv.html` | arXiv ar5iv HTML，用于核对数字；不是发布物 |
| `source/paper_clean.txt` | 从 ar5iv HTML 抽出的纯文本，便于检索 |
| `source/figure1.svg` ~ `source/x4.svg` | 论文图 1 / 图 3 的 SVG，用于读数核对 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三个关键数字、与 prompt design / Prefix-Tuning / P-Tuning / LoRA 的位置 |
| 01 | 全量微调的存储成本、GPT-3 prompt design 的 71.8 对 89.3、离散 prompt 的三个问题 |
| 02 | soft prompt 的形式化、只更新 θ_P、五个「不是」、初始化、LM adaptation |
| 03 | T5.1.1 五个尺寸、SuperGLUE 8 任务、30K 步与两种全量微调基线 |
| 04 | Figure 1 的 58.5 → 90.0、Base 的 10 分差距、XXL 追平、GPT-3 对比 |
| 05 | prompt 长度、初始化、预训练目标、adaptation 步数四组消融 |
| 06 | 409,600 / 0.00368%、length 5 的 20,480、与 Prefix/WARP/Adapters/P-Tuning 对比 |
| 07 | MRQA 7 个迁移、4 升 2 降 1 平、QQP↔MRPC 双向迁移 |
| 08 | 5-prompt ensemble 的 90.5 / 91.0 / 91.3 与存储/推理效率 |
| 09 | 最近邻语义簇、类别标签保留、长 prompt 冗余、序列不可读 |
| 10 | 十二条边界与三个小口径 |
| 11 | 三句话结论、路线图、与 P-Tuning v2 / LoRA 的关系 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 58.5 / 63.7 / 75.8 / 80.3 / 90.0 | Figure 1 | Prompt Tuning 在 Small/Base/Large/XL/XXL 上的 dev 分数，SVG 读数约 ±0.1 |
| 62.8 / 73.7 / 81.3 / 83.1 / 89.9 | Figure 1 | 单任务 Model Tuning |
| 63.4 / 77.3 / 85.4 / 88.0 / 90.1 | Figure 1 | 多任务 Model Tuning |
| +4.3 / +10.0 / +5.5 / +2.8 / -0.1 | Figure 1 | 单任务 Model Tuning − Prompt Tuning |
| 75.8 vs 73.2 | Figure 1 | T5-Large vs GPT-3 175B，dev 读数 |
| 71.8 vs 89.3 | 引言 | GPT-3 175B vs T5-XXL，test 口径，不能和图 1 的 dev 混用 |
| 409,600 / 0.00368% | Table 4 | XXL、prompt length 100 |
| 20,480 / 0.00018% | Table 4 | XXL、prompt length 5；约 5 个数量级 |
| 27,000× / 543,000× | 计算 | 11.14B 分别除以 409,600 / 20,480 |
| 51,200 / 76,800 / 102,400 / 204,800 / 409,600 | Table 4 | length 100 在五个尺寸上的可训练参数 |
| 0.0665% / 0.0310% / 0.0131% / 0.00718% / 0.00368% | Table 4 | length 100 的可训练占比；只有 XL/XXL 低于 0.01%；Large 一格的 0.01907% 是论文笔误 |
| 42 GiB | §6 | 一份 T5-XXL 全量模型副本 |
| 100K / 10% | §2.2 / §3.2 | LM adaptation 步数与原 T5 预训练步数比例 |
| 0% | Figure 3c | Base/Large/XL 在 span corruption 下从不输出合法标签 |
| 46.6 → 58.5 / 82.5 | Figure 3a | Small 从 1 到 100 token；XXL 用 1 个 token 仍有 82.5 |
| 89.8 / 87.5 / 89.5 | Figure 3b | XXL 上 Random / Sampled Vocab / Class Label 初始化 |
| 58.5 / 63.7 / 75.8 / 80.3 / 89.7 | Figure 3c | LM adaptation 在五个尺寸上的分数 |
| 82.7 → 89.8 | Figure 3d | XXL 从 0K 到 100K adaptation |
| 54.3 → 66.8（+12.5） | Table 1 | TextbookQA 域迁移 |
| 68.9 → 67.1（-1.8） | Table 1 | DROP 域迁移，最差 |
| 73.1 → 76.3（+3.2 Acc） | Table 2 | QQP → MRPC |
| 81.2 → 84.3（+3.1 F1） | Table 2 | QQP → MRPC |
| 70.9 → 69.7（-1.2 F1） | Table 2 | MRPC → QQP |
| 90.5 / 91.0 / 91.3 | Table 3 | 5-prompt 平均 / 最好单个 / ensemble |
| 91.1 → 91.7（+0.6） | Table 3 | BoolQ ensemble − average |

十二条口径提醒：

- **「追平全量微调」只在 11B 上成立**；Base 上差 10.0 分，Large 差 5.5，XL 差 2.8；
- **默认 prompt 长度是 100**；20,480 / 五个数量级是 length 5 的例子，默认配置是 409,600 / 0.00368%；
- **0.01% 不是所有尺寸都成立**；length 100 下只有 XL/XXL 低于 0.01%，Small 是 0.0665%；
- **LM adaptation 是配方的一部分**；原始 T5 的 span corruption 会让 Base/Large/XL 直接 0%；
- **图 1 是 dev，引言的 71.8 / 89.3 是 test**；图里 GPT-3 175B 约 73.2，T5-XXL 约 90.0；
- **图 1 逐点数值是从 SVG 坐标读出的近似值**；论文没有给逐点表格，误差约 ±0.1；
- **prompt tuning 不是任何冻结模型都能用**；预训练目标要能读写自然文本；
- **它不是 P-Tuning**；P-Tuning 混合离散 + 连续模板，常联合微调模型，还需要 anchor token；
- **它不是 Prefix-Tuning**；Prefix-Tuning 每层写前缀，推理参数 0.1%–1%，训练时有重参数化；
- **域迁移是「多数更好」**；7 个 MRQA 迁移 4 升 2 降 1 平，反向 QQP 的 F1 还低 1.2；
- **ensemble 增益很小**；90.5 → 91.3，平均 +0.8，不能当成稳定大幅提升；
- **主实验只覆盖 SuperGLUE 和 T5**；没有生成任务、decoder prompt、多任务 prompt tuning 的主结果。

## 构建命令

```bash
cd paper_read/prompt-tuning-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）、`beautifulsoup4`、`lxml`。

## 发布检查

- 标题 `Prompt Tuning 论文精读：软提示、规模与消失的差距` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 14 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,900 汉字 / 14 表 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×1000 ～ 1500×1240
```

## 发布方式

1. 用浏览器打开 `prompt-tuning-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：The Power of Scale for Parameter-Efficient Prompt Tuning，Brian Lester、Rami Al-Rfou、Noah Constant，Google Research，EMNLP 2021，arXiv:2104.08691；本文以 ar5iv 版本为准。
- 文章：2026-12-08。
