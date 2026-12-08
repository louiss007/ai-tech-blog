# Llama 2 论文精读 — 公众号单篇

`llama2-paper.md` / `llama2-paper.html` 是对论文《Llama 2: Open Foundation and Fine-Tuned Chat Models》的精读文章，单篇完整版，约 6700 汉字。

文章按论文结构回答四个问题：Llama 2 的基座比 Llama 1 强在哪、Llama 2-Chat 的 SFT + RM + RLHF 流水线怎么搭、安全微调和红队做了什么、70B 的能力边界和局限在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `llama2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `llama2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型家族、三句话结论 |
| 01 | Llama 1 → 2 的三个预训练改动、数据透明度取舍 |
| 02 | 2T token、4k 上下文、GQA、3.3M GPU 小时与碳足迹 |
| 03 | 4k 上下文消融、GQA/MQA/MHA 对比、tokenizer |
| 04 | 基座评测：MPT/Falcon、Llama 1、GPT-3.5/PaLM/GPT-4、污染分析 |
| 05 | SFT：27,540 条、质量优先、只算答案 loss |
| 06 | 偏好数据、Helpfulness/Safety 两个奖励模型、margin loss |
| 07 | 拒绝采样 + PPO、V1–V5 迭代、温度重标定 |
| 08 | Ghost Attention 的多轮一致性 |
| 09 | 人类评估、GPT-4 裁判、RLHF 迭代曲线 |
| 10 | 预训练安全、安全微调、安全数据 scaling、红队、评估 |
| 11 | 安全与有用性的张力：误拒、上下文蒸馏、过度谨慎 |
| 12 | 温度重标定、时间感知、工具使用涌现 |
| 13 | 六条局限、开放策略、三条结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2T | §2.1 | 四个模型都训练 2T token |
| 4k | Table 1 | 上下文从 2k 扩到 4k |
| 3.3M / 539 t | Table 2 | 合计 3,311,616 GPU 小时；539 吨 CO2 |
| 27,540 | §3.1 | 停止 SFT 标注时的样本数 |
| 1,418,091 | Table 6 | Meta 自建偏好比较数；总计 2,919,326 |
| 70.6 / 64.3 | Table 7 | Helpfulness RM / Safety RM 平均分 |
| 68.9 / 56.8 / 29.9 | Table 4 | 70B 的 MMLU / GSM8K / HumanEval |
| 85.0 / 33.0 / 51.2 | Table 4 | 70B 的 TriviaQA / NQ / BBH |
| 36% + 31.5% | §3.4.2 | 70B 对 ChatGPT 的胜率 + 平局率 |
| 64.14 / 0.01 | Table 14 | Chat 70B 的 TruthfulQA / ToxiGen |
| 0.05% | §4.2.3 | 有用性测试集上的误拒率 |

七个口径提醒：

- Llama 2 只公布了“2T token、公开来源、新混合”，没有给数据配比，复现透明度低于 Llama 1；
- 34B 训练并报告，但没有发布；论文给的理由是红队时间不足；
- 表 4 的闭源对比来自不同论文和评测框架，不是受控实验；GPT-3.5/GPT-4 数字来自 OpenAI，PaLM/PaLM-2-L 来自各自报告；
- 污染分析只发现 HellaSwag 和 MMLU-Humanities 明显受益，70B 比 7B 更明显；
- 人类评估约 4,000 个 prompt，不含代码/推理任务，多轮只评最后一轮；有用性 IRR 只有 0.37–0.55；
- 安全评估受 prompt 集、评审标准和评分者影响，内容标准可能偏向 Llama 2-Chat，不是安全证书；
- “100% 抵消”是 Meta 的可持续发展项目，不等于训练没有排放。

还有两个容易误读的数字：34B Chat 的 TruthfulQA 是 67.20，反而高于 70B 的 64.14；论文正文有一句“Llama 2 7B and 30B”对比 MPT，表里对应的是 34B，读表时以 34B 为准。

## 构建命令

```bash
cd paper_read/llama2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 14 张表全部 ≤ 3 列，`tableWidth = wrapperWidth`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 28 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6700 汉字 / 14 表 / 4 图 / 28 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `llama2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Llama 2: Open Foundation and Fine-Tuned Chat Models，Meta GenAI，2023 年 7 月，arXiv:2307.09288
- 文章：2026-12-03
