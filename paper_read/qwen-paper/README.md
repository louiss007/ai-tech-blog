# Qwen 论文精读 — 公众号单篇

`qwen-paper.md` / `qwen-paper.html` 是对论文《Qwen Technical Report》的精读文章，单篇完整版，约 8,000 汉字。

文章按论文结构回答四个问题：3T token 的中英文语料怎么洗、152K 词表为什么从 cl100k 扩、LLaMA 骨架上改了哪五处、SFT → PMP → RM → PPO 这条对齐流水线怎么落地；后半程再拆 Code-Qwen、Math-Qwen 和工具 / Agent 的评测。

## 文件说明

| 文件 | 说明 |
|---|---|
| `qwen-paper.md` | 公众号正文源稿，唯一事实来源 |
| `qwen-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型家族、三句话结论 |
| 01 | 五条产品线；1.8B 未开放；Qwen-VL 只引用 |
| 02 | 3T token、四步清洗、指令数据混入预训练、13-gram 去污染 |
| 03 | tiktoken cl100k → 补中文 → 数字拆单字 → 约 152K |
| 04 | untied embedding、RoPE FP32、QKV bias、Pre-RMSNorm、SwiGLU |
| 05 | 2,048 上下文、4M batch、AdamW、cosine、BF16 |
| 06 | NTK-aware、dynamic NTK、LogN-Scaling、window attention |
| 07 | 7 个基座基准；14B 在 3 个任务上超过 Llama 2-70B；附录补充评测 |
| 08 | 人写多轮对话、安全标注、ChatML、loss mask、4,000 步 |
| 09 | PMP、6,600 标签、奖励模型、PPO 四模型、预训练梯度 |
| 10 | 自动榜单与 300 条中文人工评测；Elo 案例 |
| 11 | ReAct、代码解释器、Hugging Face Agent 三套自建评测 |
| 12 | Code-Qwen：90B token 继续预训练 + 多阶段 SFT |
| 13 | Math-Qwen：只做 SFT，中文数学与算术是强项 |
| 14 | 相关工作：五条线的位置与 Qwen 的取舍 |
| 15 | 论文没给的数字、六个评测口径、与后续版本的关系 |
| 16 | 四条遗产与一句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 3T | §2.1 / Table 1 | 最多 3T token；1.8B / 7B / 14B 分别 2.2T / 2.4T / 3.0T |
| 约 152K | §2.2 | 论文只给约数，没有精确 vocab_size |
| 2,048 | §2.4 | 预训练上下文；长上下文靠推理时外推 |
| 16,384 | Table 3 | 长上下文 PPL 只测到 16K，没有 32K |
| 66.3 / 72.1 / 61.3 | Table 2 | Qwen-14B 基座 MMLU / C-Eval / GSM8K |
| 24.8 / 32.3 / 53.4 | Table 2 | Qwen-14B 基座 MATH / HumanEval / BBH |
| 66.5 / 71.7 / 59.3 | Table 5 | Qwen-14B-Chat 5-shot MMLU / C-Eval / GSM8K |
| 43.9 / 58.7 | Table 5 | Qwen-14B-Chat HumanEval 0-shot / BBH 3-shot |
| 74.78 / 73.98 | Table 4 | RM 在 Qwen Helpful-base / Anthropic Helpful-base |
| 300 / 3 | §3.3 | 人工评测 300 条中文指令、3 位标注员 |
| 2,000 | §3.4 | self-instruct 收集的高质量 Agent 样本 |
| 98 / 93 / 2.4% | Table 6 | Qwen-14B-Chat 工具选择 / 参数 Rouge-L / 误触发 |
| 81.7 / 56.4 | Table 7 / 8 | Qwen-14B-Chat 代码解释器可执行率 / 正确率 |
| 90B | §4.1 | Code-Qwen 继续预训练 token 量 |
| 66.4 / 52.4 | Table 10 | Code-Qwen-Chat-14B HumanEval / MBPP |
| 69.8 / 24.2 | Table 12 | Math-Qwen-Chat-14B GSM8K / MATH |
| 85.0 / 78.4 | Table 12 | Math-Qwen-Chat-14B Math401 / Math23K |

八个口径提醒：

- 基座分数和 Chat 分数不能混用：Qwen-14B 基座 HumanEval 32.3，Chat 43.9；
- MBPP 正文写 0-shot，Table 2 表头写 3-shot，引用时以表头为准并注明；
- 对照模型分数来自官方报告和 OpenCompass 的较高值，不是同一套 harness；
- C-Eval / CMMLU / AGIEval / Gaokao 对中文原生模型有主场优势；
- 人工评测只有 300 条中文指令、3 位标注员，附录 Elo 是挑选过的案例；
- ReAct 和代码解释器是自家中文 benchmark，代码解释器的可视化判定用 Qwen-VL 当裁判；
- 长上下文只报了 arXiv PPL，没有下游长文任务，也没有 32K；
- 论文没给数据配比、GPU 数、训练时长、精确词表大小和安全评测。

一个容易误读的数字：Qwen-1.8B 在 C-Eval 上 54.7，高于 Llama 2-70B 的 50.1；这不代表 1.8B 全面强于 70B，只说明 C-Eval 更偏中文原生模型，而 1.8B 在 MMLU、GSM8K、BBH 上仍明显落后。

## 构建命令

```bash
cd paper_read/qwen-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 25 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 32 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,000 汉字 / 25 表 / 4 图 / 32 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `qwen-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Qwen Technical Report，Qwen Team，2023 年 9 月 28 日，arXiv:2309.16609
- 文章：2026-12-03
