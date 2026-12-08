# Qwen2 论文精读 — 公众号单篇

`qwen2-paper.md` / `qwen2-paper.html` 是对论文《Qwen2 Technical Report》的精读文章，单篇完整版，约 8,800 汉字。

文章按论文结构回答四个问题：7T token 和 12T 的取舍、GQA 与细粒度 MoE 怎么省算力、DPO 怎么取代 PPO、72B / 57B-A14B / 7B 的评测到底赢在哪；后半程再拆长上下文、多语言、安全和污染分析。

## 文件说明

| 文件 | 说明 |
|---|---|
| `qwen2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `qwen2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、5 个尺寸、三句话结论 |
| 01 | 4 稠密 + 1 MoE；57B-A14B 从 7B upcycle；0.5B 用 12T；许可变化 |
| 02 | 151,646 词表；GQA；DCA + YARN；SwiGLU / RoPE / QKV bias |
| 03 | 64 路由 + 8 激活 + 8 共享；专家 2,560；9 份 FFN；50% 重置 |
| 04 | 3T → 7T；12T 负结果；0.5B 12T；MoE 再训 4.5T |
| 05 | 4K → 32K 训练 → 131K 外推；RoPE base 10,000 → 1,000,000 |
| 06 | 人标（InsTag / 选择 / 演化 / 排序）+ 合成（拒绝采样 / 执行反馈 / 再利用 / 宪法） |
| 07 | 500K SFT；离线 DPO + 在线 DPO；Online Merging Optimizer；没有 PPO |
| 08 | 基座评测：72B / 57B-A14B / 7B / 1.5B，对照 Llama-3、Yi、Phi-2 |
| 09 | Instruct 评测：72B / 57B-A14B / 7B / 小模型；7B 的 IFEval 短板 |
| 10 | 自建中英文：中文 69.58 对 GPT-4o 68.87；英文 72.94 对 Llama-3-70B 74.06 |
| 11 | NIAH / NeedleBench / LV-Eval；YARN + DCA 在 256K 的作用 |
| 12 | 10 语种人工评测；4 类安全；13-gram + LCS 污染分析 |
| 13 | 没给的数字、六个评测口径坑、四件新东西、与 Qwen1 / Qwen3 的关系 |
| 14 | 五样遗产、四条局限与一句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 7T | §3.1 | 大模型预训练 token；Qwen1.5 是 3T |
| 12T | §3.1 | 放宽质量阈值的数据集；0.5B 使用 |
| 151,646 | §2.1 | 151,643 常规 token + 3 控制 token |
| 57B / 14B | §2.2 | 57B-A14B 总参数 / 每 token 激活 |
| 64 / 8 / 8 | Table 1 | 路由专家 / 激活路由专家 / 共享专家 |
| 2,560 | Table 1 | 每个专家的 intermediate size |
| 4.5T | §3.1 / Table 1 | MoE 增量 token；不是 MoE 从零训练的总量 |
| 32,768 / 131,072 | §3.2 | 训练上下文 / YARN+DCA 外推上下文 |
| 500K+ | §4.2 | SFT 样本数下限 |
| 84.2 / 64.6 / 89.5 | Table 2 | 72B 基座 MMLU / HumanEval / GSM8K |
| 51.1 / 82.4 / 37.9 | Table 2 | 72B 基座 MATH / BBH / GPQA |
| 76.5 / 53.0 / 80.7 | Table 3 | 57B-A14B 基座 MMLU / HumanEval / GSM8K |
| 70.3 / 51.2 / 79.9 | Table 4 | 7B 基座 MMLU / HumanEval / GSM8K |
| 56.5 / 31.1 / 58.5 | Table 5 | 1.5B 基座 MMLU / HumanEval / GSM8K |
| 9.12 / 48.1 / 35.7 | Table 6 | 72B-Instruct MT-Bench / Arena-Hard / LiveCodeBench |
| 77.6 | Table 6 | 72B-Instruct IFEval strict-prompt |
| 54.7 | Table 8 | 7B-Instruct IFEval，明显低于 Llama-3-8B 的 72.1 |
| 69.58 | Table 10 | 72B-Instruct 自建中文平均；GPT-4o 是 68.87 |
| 72.94 | Table 11 | 72B-Instruct 自建英文平均；Llama-3-70B 是 74.06 |
| 3.93 | Table 13 | 多语言人工评测平均；GPT-4-Turbo 3.98 |
| 22.91% | Table 14 | 色情类有害回答比例；越低越好 |
| 75.0% | Table 15 | HumanEval 严格口径污染率；不代表 75% 背题 |

八条口径提醒：

- 基座和 Instruct 不能混：72B 基座 HumanEval 64.6，Instruct 86.0；
- shot 数要写清：MMLU 5-shot、BBH 3-shot、HumanEval 0-shot、MATH 4-shot；
- 对照分数来自各家官方报告，不是同一套 harness 重跑；
- 中文 benchmark 有主场优势，C-Eval / CMMLU 对中文原生模型更友好；
- 自建中英文基准不公开，只能做报告内横向比较；
- NIAH / NeedleBench 是检索，不是长文推理；LV-Eval 用的是 keyword recall；
- 13-gram 严格口径会高估污染率，HumanEval 的 75% 是假阳性偏多的数字；
- 57B-A14B 的 4.5T 是增量；算上继承 7B 的 7T，权重见过的数据约 11.5T。

两个容易误读的数字：

- Qwen2-72B 不是全胜：HellaSwag 低于 Llama-3-70B，Winogrande 低于 Llama-3-70B，TruthfulQA 低于 Qwen1.5-72B；
- 论文正文说 Theorem QA 比 Llama-3-70B 高 9.8，但表格差值是 10.8（43.1 - 32.3），引用时以表格为准。

## 构建命令

```bash
cd paper_read/qwen2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 28 张表全部无横向溢出，含 4 列 / 5 列数值表；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 50 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,800 汉字 / 28 表 / 4 图 / 50 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `qwen2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Qwen2 Technical Report，Qwen Team，2024 年 7 月 15 日，arXiv:2407.10671
- 文章：2026-12-03
