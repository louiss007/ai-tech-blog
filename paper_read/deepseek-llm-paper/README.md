# DeepSeek LLM 论文精读 — 公众号单篇

`deepseek-llm-paper.md` / `deepseek-llm-paper.html` 是对论文《DeepSeek LLM: Scaling Open-Source Language Models with Longtermism》的精读文章，单篇完整版，约 9,300 汉字。

文章的主线不是“67B 有多强”，而是“DeepSeek 怎么用 scaling law 决定算力怎么花”。前半程拆模型、数据、训练配方和三条 scaling law：超参数 scaling、用 M 替代 N 的模型/数据配比、数据质量对配比的影响；后半程拆 1.5M 指令对齐、基座与 Chat 评测、AlignBench / MT-Bench、held-out 与安全，最后讨论局限和从 67B 到 V2/V3/R1 的长期路线。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-llm-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-llm-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、7B/67B、三句话结论、三个关键数字 |
| 01 | 7B 30 层 / 67B 95 层；67B GQA；100,015 词表 vs 102,400 配置 |
| 02 | 跨 91 个 dump 去重 89.8%；语言+语义过滤；重混；100K BBPE |
| 03 | 多步学习率 80/10/10；bf16 + fp32 梯度；HAI-LLM 并行与 checkpoint |
| 04 | 超参数 scaling：B_opt 与 lr_opt 的幂律；1e20 验证 |
| 05 | 用 M 替代 N；6N1/6N2 的误差；IsoFLOP；a=0.5243、b=0.4757 |
| 06 | 数据质量改变 a/b；OpenWebText2 / 当前 / 早期数据的对比 |
| 07 | 1.2M helpful + 300K safety；7B 4 轮 / 67B 2 轮；两阶段 SFT；DPO |
| 08 | 基座英文 19 项、中文 7 项；67B 赢在哪、没赢在哪 |
| 09 | Chat vs Base；SFT 学格式；DPO 的 benchmark 取舍；代码/数学专模对比 |
| 10 | AlignBench 6.69；MT-Bench 8.76；SFT 版 8.35 略低于 GPT-3.5 |
| 11 | LeetCode / 匈牙利 / IFEval；2400 道安全题；Do-Not-Answer 97.8 |
| 12 | 四个反直觉实验：两阶段、20M 多选题、指令进预训练、system prompt |
| 13 | 论文局限、缺失信息、五样遗产、V2/V3/R1 后视镜 |
| 14 | 结论：scaling law 作为工程流程 |
| 参考文献 | 60 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2T | Table 2 / Abstract | 预训练 token；7B 与 67B 都是 2.0T；SFT/DPO 另算 |
| 30 / 95 | Table 2 | 7B / 67B 层数 |
| 32 / 8 | Table 2 | 7B 的 KV 头（MHA）/ 67B 的 KV 头（GQA） |
| 100,015 | §2.1 | 100,000 常规 + 15 特殊；模型配置 102,400 |
| 89.8% | Table 1 | 跨 91 个 Common Crawl dump 的去重率 |
| 1e17–3e20 | §3.2 | IsoFLOP 的 8 个算力预算 |
| a=0.5243 / b=0.4757 | Eq. 4 | 模型 / 数据扩展指数，几乎对半开 |
| 1.5M | §4 | 1.2M helpful + 300K safety |
| 4 / 2 | §4.1 | 7B / 67B 的 SFT epoch |
| 71.3 / 42.7 / 63.4 / 18.7 | Table 5 | 67B 基座 MMLU / HumanEval / GSM8K / MATH |
| 73.8 / 84.1 / 32.6 | Table 6 | 67B Chat HumanEval / GSM8K / MATH |
| 6.69 | Table 7 | 67B Chat-DPO AlignBench 总分 |
| 8.76 | Table 8 | 67B Chat-DPO MT-Bench 均分 |
| 17.5 / 58 / 55.5 | Table 9 | 67B Chat LeetCode / 匈牙利 / IFEval |
| 2,297 / 2,400 | Table 10 | 安全通过 95.7% |
| 97.8 | Table 11 | Do-Not-Answer；越高越安全 |
| -2.4 / -2.5 | Table 17 | DPO 后 MATH / HumanEval 的变化 |
| 60.9 / 71.3 | Table 13 | 加 20M 多选题后的 MMLU / C-Eval |
| 7.11 / 8.58 | Table 14 | 7B / 67B 加 system prompt 后的 MT-Bench |

九条口径提醒：

- 100,015 是分词器大小，102,400 是模型 embedding 配置，不要混；
- 2T 是预训练 token，SFT/DPO 的 1.5M 指令不计入；
- 7B/67B 不是 compute-optimal：按论文公式反推，7B 的 D_opt 约 0.47T、实际 2T，67B 约 1.5T、实际 2T；这是外推，不是论文结论；
- 67B 不是全面碾压 LLaMA-2 70B：英文阅读理解、常识完形、TriviaQA/DROP 有落后项；
- Chat vs Base 不是同条件：基座 few-shot，Chat 在 MMLU/GSM8K/MATH/C-Eval/CMMLU 是 0-shot；
- AlignBench 的“中文基础语言能力”要分维度：中文理解子项 7.47 对 GPT-4-1106 的 7.33，中文语言均分 7.60 对 8.29；
- MT-Bench 的 SFT 版 8.35 略低于 GPT-3.5 的 8.39，DPO 版 8.76 才超过；
- DPO 不是免费：MATH -2.4、HumanEval -2.5、MT-Bench Coding -0.60；
- 安全评测把拒答算安全，分数受拒答策略影响；LeetCode 时间窗口 2023-07–11，论文未给预训练截止时间，不能完全排除污染。

两个容易误读的数字：

- 67B 的“67B”是论文称呼，论文没有给精确参数量；
- 1.5M 指令里数学+代码占 68.8%，这既解释了 Chat 的数学/代码提升，也解释了重复率上升。

## 构建命令

```bash
cd paper_read/deepseek-llm-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 29 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,300 汉字 / 29 表 / 4 图 / 60 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `deepseek-llm-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：DeepSeek LLM: Scaling Open-Source Language Models with Longtermism，DeepSeek-AI，2024 年 1 月 5 日，arXiv:2401.02954
- 文章：2026-12-03
