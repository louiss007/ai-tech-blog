# P-Tuning 论文精读 — 公众号单篇

`p-tuning-paper.md` / `p-tuning-paper.html` 是对论文《GPT Understands, Too》的精读文章，单篇完整版，约 5,590 汉字。

文章的主线不是「连续 prompt 打平微调」，而是「离散 prompt 为什么不稳定，连续 prompt 补了什么，以及它在哪些设置下并不便宜」。论文用 LAMA 做冻结模型的知识探测、SuperGLUE 做全监督与 few-shot；文章保留了三组容易被忽略的口径：LAMA 上的 +20 是对手工 prompt 说的、SuperGLUE 上语言模型是一起微调的、few-shot 的 +1.07 平均分主要由 CB 驱动。

## 文件说明

| 文件 | 说明 |
|---|---|
| `p-tuning-paper.md` | 公众号正文源稿，唯一事实来源 |
| `p-tuning-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-discrete-instability.svg` | 离散 prompt 的四种问法与 P-Tuning 后的差距 |
| `images/fig02-ptuning-architecture.svg` | 离散 + 连续模板、prompt encoder 与输入层 |
| `images/fig03-lama-main.svg` | LAMA-34k / 29k 的离散搜索与 P-Tuning |
| `images/fig04-lama-scaling.svg` | 七个模型上的手工 prompt 与 P-Tuning |
| `images/fig05-superglue-full.svg` | 全监督 SuperGLUE 的平均分 |
| `images/fig06-fewshot.svg` | few-shot 平均分与分项差值 |
| `images/fig07-stability.svg` | BoolQ 与 LAMA 上跨 pattern 的标准差 |
| `images/fig08-ablations.svg` | encoder、位置与连续 token 数量的消融 |
| `images/*.png` | 8 张 2x PNG，1500×940 ～ 1500×1240 |
| `make_diagrams.py` | 生成 8 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper_ar5iv.html` | arXiv ar5iv HTML，用于核对数字；不是发布物 |
| `source/paper_clean.txt` | 从 ar5iv HTML 抽出的纯文本，便于检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、三个关键数字、与 Prefix-Tuning / Prompt Tuning / P-Tuning v2 的位置 |
| 01 | 离散 prompt 的三个不稳定：措辞敏感、微调后仍不稳、离散搜索不改本质 |
| 02 | 混合模板、embedding 映射、prompt encoder（LSTM/MLP/EMB）与输入层定位 |
| 03 | LAMA / 全监督 SuperGLUE / few-shot 的设置、超参与评测流程 |
| 04 | LAMA-34k 与 29k；AutoPrompt 对比；64.2 的 11B 口径 |
| 05 | 四个模型的全监督平均分；对 PET 的净增益只有 0.2–1.5 |
| 06 | few-shot 平均 +1.07；CB-F1 +21.68；RTE -9.56 |
| 07 | 跨 pattern 稳定性：BoolQ 5.68→3.52；LAMA 10.1→0.46 |
| 08 | encoder 对比；位置与数量消融；与 LM-BFF 的结合 |
| 09 | 十二条边界与口径；两个小口径 |
| 10 | 三句话结论；方法路线图；与 P-Tuning v2 / LoRA 的关系 |
| 参考文献 | 20 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 43.3 → 50.6 | Table 3 | LAMA-34k；50.6 是 BERT-large |
| 31.7 → 52.3（+20.6） | Table 3 | LAMA-29k；BERT-base 对人工 prompt |
| 23.1 → 64.2 | Table 3 | 64.2 是 11B MegatronLM，不是同尺寸对比 |
| 52.3 vs 45.2（+7.1） | Table 3 | 同 BERT-base 对 AutoPrompt |
| 49.3 vs 40.0（+9.3） | Table 3 | 同 RoBERTa-base 对 AutoPrompt |
| 66.2 / 67.1 / 68.4 | Table 4 | BERT-base 全监督：CLS-FT / PET-FT / P-Tuning |
| 63.1 / 74.9 / 75.6 | Table 4 | GPT2-medium 全监督 |
| 58.56 / 70.74 / 71.81 | Table 5 | few-shot：Prompt Tuning / PET-FT / P-Tuning |
| +1.07 / +13.25 | Table 5 | P-Tuning 相对 PET / Prompt Tuning 的平均增益 |
| 62.56 → 84.24 | Table 5 | CB-F1 的分项提升（+21.68） |
| 72.83 → 63.27 | Table 5 | RTE 的分项回退（-9.56） |
| 5.68 → 3.52 | Table 6 | BoolQ 六个 pattern 的标准差 |
| 10.1 → 0.46 | Table 6 | LAMA P17 六个手工 prompt 的标准差 |
| 82.33 → 86.76 → 78.40 | Table 7 | CB：切句 1 个 / 不切 4 个 / 不切 8 个 |
| 67.27 vs 84.24 | Table 8 | EMB 与 MLP 在 CB-F1 上的差距（-16.97） |
| 92.89 vs 92.78 | Table 9 | SST-2 上 LM-BFF 与 P-Tuning |
| 57.53 vs 58.70 | Table 9 | MNLI |
| 68.26 vs 69.49 | Table 9 | MRPC |

十二条口径提醒：

- **LAMA 冻结，SuperGLUE 微调**；论文的卖点是「两种状态都有效」，不是 0.1% 参数；
- **SuperGLUE 上不是 PEFT**；全监督与 few-shot 都联合优化 LM 参数与 prompt；
- **LAMA-34k 与 29k 不可混用**；词表和测试集不同；
- **43.3→50.6 是同模型；45.2→64.2 不是**；后者跨越了 BERT-base 与 11B Megatron；
- **对 AutoPrompt 的增益小于对人工 prompt 的增益**；+7.1 / +9.3 才是同尺寸证据；
- **全监督对 PET 的净增益只有 0.2–1.5**；GPT2 上的大幅提升主要是相对 CLS-FT；
- **few-shot 的 +1.07 由 CB 驱动**；RTE 掉 9.56 分；
- **Prompt Tuning 的 13 分差距有模型规模前提**；ALBERT-xxLarge 不是 Prompt Tuning 的甜点区；
- **prompt encoder 没有唯一解**；MLP 在 CB 最好，LSTM 在 WiC 最好，EMB 不稳；
- **连续 token 不是越多越好**；CB 上 8 个比 4 个低 8.36；
- **稳定性只验证了六组 prompt**；跨 pattern 的标准差，不是跨随机种子；
- **这是 P-Tuning v1，且只做 NLU**；生成与跨规模通用性是 P-Tuning v2 的故事。

## 构建命令

```bash
cd paper_read/p-tuning-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `P-Tuning 论文精读：连续 prompt 的表达力、稳定性与边界` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 15 张表全部无横向溢出，最宽的表为 5 列；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 8 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5,590 汉字 / 15 表 / 8 图 / 20 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：8 张，1500×940 ～ 1500×1240
```

## 发布方式

1. 用浏览器打开 `p-tuning-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 8 张 PNG；
4. 手机预览，确认表格和 8 张图没有横向滚动。

## 版本

- 论文：GPT Understands, Too，Xiao Liu、Yanan Zheng、Zhengxiao Du、Ming Ding、Yujie Qian、Zhilin Yang、Jie Tang，清华大学 / 麻省理工学院，arXiv:2103.10385v2（首版 2021-03，v2 2023-10）；本文以 ar5iv 版本为准。
- 文章：2026-12-08。
