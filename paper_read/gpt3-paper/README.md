# GPT-3 论文精读 — 公众号单篇

`gpt3-paper.md` / `gpt3-paper.html` 是对论文《Language Models are Few-Shot Learners》的精读文章，单篇完整版，约 5800 汉字。

文章按论文结构回答四个问题：GPT-3 为什么不做微调、zero / one / few-shot 怎么评测、175B 的能力边界在哪、污染与偏见为什么是论文的一部分。

## 文件说明

| 文件 | 说明 |
|---|---|
| `gpt3-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gpt3-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、31 位作者、模型与训练规模 |
| 01 | 微调范式的三重限制、meta-learning 框架、术语澄清 |
| 02 | fine-tuning / zero-shot / one-shot / few-shot 四种设置 |
| 03 | 8 个模型尺寸、175B 架构、scaling 假设 |
| 04 | 300B token 数据配比、Common Crawl 过滤、训练细节、scaling law |
| 05 | 评测协议：示例采样、多选题归一化、beam search |
| 06 | PTB / LAMBADA / StoryCloze / HellaSwag |
| 07 | 闭卷问答：TriviaQA、WebQS、Natural Questions |
| 08 | 6 个翻译方向、Winograd / Winogrande |
| 09 | 常识、阅读理解、SuperGLUE、NLI 的能力分界 |
| 10 | 算术、字谜、SAT 类比、新闻生成、新词与语法 |
| 11 | 13-gram 污染分析、干净子集重评、LAMBADA 口径 |
| 12 | 论文承认的七个局限 |
| 13 | 滥用、性别/种族/宗教偏见、能耗 |
| 14 | 相关工作、三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 175B / 96 / 12288 | Table 2.1 | 最大模型参数量 / 层数 / d_model |
| 300B | Table 2.1 | 所有模型训练 token 数 |
| 3.14E23 / 3640 | Table D.1 | 训练 FLOPs / PF-days |
| 42 | Figure 1.3 | 以 accuracy 计分的基准数 |
| 71.2 | Table 3.3 | TriviaQA few-shot，对比 RAG 68.0 |
| 85.0 | Table 3.7 | CoQA few-shot F1 |
| 86.4 | Table 3.2 | LAMBADA few-shot 准确率 |
| 52% | Table 3.11 | 人类识别 175B 生成新闻的准确率 |

六个口径提醒：

- zero-shot 不是“没有任务信息”；它通常仍有自然语言任务描述，只是没有示例；
- TriviaQA 的 71.2 是 closed-book，RAG 的 68.0 是 open-book 带检索，比较不是同一种设置；
- few-shot 的 prompt 是手写的，论文没有做系统的 prompt 调优；示例从训练集随机抽；
- LAMBADA 的 86.4 用了“填空”格式；one-shot 72.5 反而低于 zero-shot 76.2；
- WikiText-103 等语言建模数据集因为几乎完全在训练集里，论文没有报告；PTB 是受影响较小的替代；
- PIQA 和 Winograd 的成绩带污染星号；LAMBADA 的干净子集与全集差距不到 0.5%。

## 构建命令

```bash
cd paper_read/gpt3-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`，页面无横向溢出；
- 15 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5800 汉字 / 15 表 / 1 代码块 / 4 图 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gpt3-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Language Models are Few-Shot Learners，OpenAI，2020 年 5 月预印本；NeurIPS 2020
- 文章：2026-12-03
