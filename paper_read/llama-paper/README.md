# LLaMA 论文精读 — 公众号单篇

`llama-paper.md` / `llama-paper.html` 是对论文《LLaMA: Open and Efficient Foundation Language Models》的精读文章，单篇完整版，约 5000 汉字。

文章按论文结构回答四个问题：只使用公开数据能不能训出有竞争力的模型、为什么小模型要训练更久、LLaMA-13B 如何超过 GPT-3 175B、LLaMA-65B 的能力边界与代价在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `llama-paper.md` | 公众号正文源稿，唯一事实来源 |
| `llama-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型与训练规模、三句话结论 |
| 01 | Chinchilla 的训练算力最优、推理成本、token/参数比 |
| 02 | 七类公开数据、CCNet/C4/GitHub 等清洗流程、tokenizer |
| 03 | Pre-norm + RMSNorm、SwiGLU、RoPE、四个模型规格 |
| 04 | AdamW、4M 批量、xformers、梯度检查点、21 天训练 |
| 05 | 20 个基准、zero/few-shot、多选题归一化、问答与代码协议 |
| 06 | 8 个常识基准；65B 对 Chinchilla/PaLM；13B 对 GPT-3 |
| 07 | Natural Questions、TriviaQA；13B 的单卡部署价值 |
| 08 | RACE、MATH、GSM8k；Minerva 与 maj1@k 的口径 |
| 09 | HumanEval、MBPP；pass@1 与 pass@k 的差别 |
| 10 | MMLU、领域分项、书籍数据 177GB 的短板、LLaMA-I |
| 11 | 训练过程中的平滑 scaling 与 SIQA/WinoGrande 例外 |
| 12 | RealToxicityPrompts、CrowS-Pairs、WinoGender、TruthfulQA |
| 13 | 训练能耗、碳排放、开放权重的摊销论证 |
| 14 | 相关工作、三条贡献、五个边界、三句话总结 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 7B / 13B / 33B / 65B | Table 2 | 7B、13B 训 1.0T；33B、65B 训 1.4T |
| 380 token/s/GPU | §2.4 | 65B 在 2048 张 A100-80GB 上的吞吐 |
| 21 天 | §2.4 | 65B 训练 1.4T token 的时长 |
| 78.1 vs 60.5 | Table 3 | 13B 对 GPT-3 的 BoolQ zero-shot |
| 84.2 vs 80.8 | Table 3 | 65B 对 Chinchilla 的 HellaSwag zero-shot |
| 39.9 vs 39.6 | Table 4 | 65B 对 PaLM-540B 的 NQ 64-shot exact match |
| 73.0 | Table 5 | 65B 的 TriviaQA 64-shot exact match |
| 51.6 vs 49.1 | Table 6 | 65B 对 PaLM-540B 的 RACE-high |
| 50.9 / 69.7 | Table 7 | 65B 的 GSM8k pass@1 / maj1@k |
| 23.7 / 37.7 | Table 8 | 65B 的 HumanEval / MBPP pass@1 |
| 63.4 / 68.9 | Table 9–10 | 65B 的 MMLU / 指令微调后 LLaMA-I |
| 449 MWh / 173 t | Table 15 | 65B 训练功耗与碳排放估算 |

七个口径提醒：

- 13B 是“大多数”基准超过 GPT-3，不是全部；PIQA 和 OBQA 略低；
- TriviaQA 用 filtered dev，GPT-3/PaLM 用 unfiltered test，跨论文不可直接横比；表 5 因此没有 GPT-3；
- 论文正文说 65B“除 BoolQ 外全面超过 Chinchilla”，但表 3 的 BoolQ 是 85.3 对 83.7，按表格反而 65B 更高；文章按表格核对并指出这处不一致；
- GSM8k 的 pass@1 是 50.9，低于 Minerva-62B 的 52.4；只有 maj1@k 的 69.7 才高于 68.5，且两边 k 不同；
- MMLU 落后主要被解释为书籍/学术数据只有 177GB，对手最多用 2TB；
- 碳排放是估算：PUE 1.1、A100 400W、美国平均电网 0.385 kg CO2/kWh，不代表真实数据中心；
- 1.4T 是 tokenizer 之后的 token 数；表 1 的轮数对应 1.4T 训练，1T 训练按比例缩小。

还有两个论文没有展开的边界：没有做 GPT-3 式的 n-gram 污染分析；“公开可获取”也不等于版权、隐私和许可证都没有问题。

## 构建命令

```bash
cd paper_read/llama-paper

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
- 代码块最长行 35 个 ASCII 字符；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 24 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5000 汉字 / 15 表 / 1 代码块 / 4 图 / 24 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `llama-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格、代码块和 4 张图没有横向滚动。

## 版本

- 论文：LLaMA: Open and Efficient Foundation Language Models，Meta AI，2023 年 2 月，arXiv:2302.13971
- 文章：2026-12-03
