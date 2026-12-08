# GPT-4 论文精读 — 公众号单篇

`gpt4-paper.md` / `gpt4-paper.html` 是对论文《GPT-4 Technical Report》的精读文章，单篇完整版，约 7200 汉字。

文章按报告结构回答四个问题：GPT-4 为什么不公布技术细节、可预测 scaling 怎么做、考试与 benchmark 的成绩怎么读、系统卡列了哪些风险与缓解。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gpt4-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gpt4-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、机构署名、模型与披露范围 |
| 01 | 报告为什么“反技术”：公开行为，保留配方 |
| 02 | 可预测 scaling：损失与 HumanEval 的外推、反向 scaling |
| 03 | 人类考试：律师资格、SAT/GRE、AP、Codeforces、污染检查 |
| 04 | 传统 benchmark：MMLU、HellaSwag、ARC、HumanEval、DROP、GSM-8K |
| 05 | 26 种语言 MMLU、3-shot 口径、可操控性 70.2% |
| 06 | 视觉输入：交错图文、考试增益、报告的范围限制 |
| 07 | 五项局限：幻觉、知识截止、推理错误、校准、偏见 |
| 08 | 风险与缓解：专家红队、RBRM、82% 与 29% |
| 09 | 系统卡（上）：十二类风险与具体发现 |
| 10 | 系统卡（下）：模型层、系统层、部署层与四条建议 |
| 11 | 这份报告改变了什么：证据标准、scaling 工程、安全产品化 |
| 12 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 298/400 | Table 1 | 模拟律师资格，约前 10%；GPT-3.5 约后 10% |
| 86.4% | Table 2 | MMLU 5-shot；GPT-3.5 70.0%，此前 SOTA 75.2% |
| 67.0% | Table 2 | HumanEval 0-shot；SOTA 65.8% 本身用了 GPT-3.5 |
| 80.9 | Table 2 | DROP F1；唯一未超过 SOTA 的基准 |
| 92.0% | Table 2 | GSM-8K 5-shot CoT，带星号，预训练混入训练集 |
| 24/26 | Figure 5 | 非英语语言超过 GPT-3.5 英文 70.1% 的数量 |
| 70.2% | §4 | 5,214 条 prompt 上人类更偏好 GPT-4 |
| 19 / 29 pp | §5、系统卡 | 开放域 / 封闭域幻觉下降 |
| 82% / 29% | §6 | 违规请求响应减少 / 敏感请求更合规 |
| 0.73% | §6 | RealToxicityPrompts 有毒生成率；GPT-3.5 为 6.48% |
| 0.007 → 0.074 | Figure 8 | RLHF 前后 ECE，校准显著变差 |

七个口径提醒：

- 报告刻意不披露架构、规模、算力、数据与训练方法；“不可复现”是设计选择，不是遗漏；
- 考试百分位取下界；AP 分数区间很宽，AP Biology 满分 5 在图上只显示 85th，因为 15% 考生也拿 5；
- 图 5 多语言 MMLU 用 3-shot，英文 85.5%；表 2 的 86.4% 是 5-shot，两个数字不能混用；
- HumanEval 有 25% 污染，非污染子集 65.58%；DROP 约 21% 污染；
- GSM-8K 的 92.0% 混入了 MATH/GSM-8K 训练数据，应理解为“介于真正 few-shot 与完整调优之间”；
- base 与 RLHF 的选择题平均分是 73.7% 对 74.0%，考试能力主要来自预训练；
- 系统卡分析的是 GPT-4-early 与 GPT-4-launch，例子是精心挑选的，不是 zero-shot，也不覆盖图像能力。

## 构建命令

```bash
cd paper_read/gpt4-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，430px 下自然换行；
- 430px 视口下 4 张图 `naturalWidth=1500`，页面无横向溢出；
- 6 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7200 汉字 / 6 表 / 1 代码块 / 4 图 / 30 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gpt4-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：GPT-4 Technical Report，OpenAI，2023 年 3 月 14 日；arXiv:2303.08774，v6 2024 年 3 月 4 日
- 文章：2026-12-03
