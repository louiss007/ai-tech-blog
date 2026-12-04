# InstructGPT 论文精读 — 公众号单篇

`instructgpt-paper.md` / `instructgpt-paper.html` 是对论文《Training language models to follow instructions with human feedback》的精读文章，单篇完整版，约 7800 汉字。

文章按论文结构回答四个问题：为什么更大的模型不一定更听话、SFT / RM / PPO 三步各自做了什么、1.3B 为什么能在偏好上赢过 175B、对齐的代价和偏差在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `instructgpt-paper.md` | 公众号正文源稿，唯一事实来源 |
| `instructgpt-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、关键数字、对齐成本 |
| 01 | next-token 目标与 helpful / truthful / harmless 的错位 |
| 02 | SFT → RM → PPO 三步流水线、PPO-ptx |
| 03 | 1.3 万 / 3.3 万 / 3.1 万 prompt、40 名标注员、数据筛选 |
| 04 | SFT 的 16 个 epoch、验证损失与人类偏好的分离 |
| 05 | 6B RM、K=4–9 排序、成对 ranking loss、RM 泛化 |
| 06 | PPO 目标、KL 约束、256k episodes、PPO-ptx 的 γ=27.8 |
| 07 | 胜率 / Likert / 元数据、公开基准、毒性与偏见口径 |
| 08 | 85% 胜率、1.3B vs 175B、FLAN / T0 对比 |
| 09 | TruthfulQA、幻觉率、毒性三种 prompt、偏见未改善 |
| 10 | 对齐税：DROP / SQuADv2 / HellaSwag / 翻译 |
| 11 | 非英语与代码泛化、假前提 / 过度 hedging / 多约束失败 |
| 12 | 相关工作：RLHF、指令微调、危害评估 |
| 13 | 对齐的是谁：标注员、研究者、客户、更广泛人群 |
| 14 | 局限、开放问题、更广泛影响 |
| 15 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 12,725 / 33,207 / 31,144 | Table 6 | SFT / RM / PPO 训练集 prompt 数 |
| 85% ± 3% | §4.1 | 175B InstructGPT 对 175B GPT-3 的直接胜率 |
| 71% ± 4% | §4.1 | 对 few-shot GPT-3 的直接胜率 |
| 78% / 79% ± 4% | §4.1 | 对 FLAN / T0 的胜率 |
| 25.1% → 68.9% | Table 14 | TruthfulQA true+info，QA prompt |
| 41% → 21% | Abstract | 闭域任务幻觉率 |
| 约 25% | Abstract | respectful prompt 下毒性相对下降 |
| 72.4% / 69.6% | §4.1 | RM 训练组 / 留出组偏好预测准确率 |
| 4.9 / 60 / 3,640 | §5.1 | 175B SFT / 175B PPO-ptx / GPT-3 预训练，petaflops/s-days |
| β=0.02 / γ=27.8 | §3.5 | KL 系数 / 预训练损失系数 |

六个口径提醒：

- 论文默认的 “InstructGPT” 指 PPO-ptx；普通 PPO 是不混预训练梯度的消融版本；
- “1.3B 赢过 175B GPT-3” 是在以 175B SFT 为共同基线时的间接比较，不是 1.3B 与 175B GPT-3 的头对头评测；
- 85% 是直接头对头，但仍然是特定 API prompt 分布、特定标注员偏好下的胜率；
- 毒性约 25% 的下降只在 respectful prompt 下成立；去掉指令优势消失，显式要求偏见时 InstructGPT 反而更毒；
- 偏见没有显著改善；Winogender / CrowS-Pairs 的熵指标解释有歧义；
- 对齐税数字用 175B 零样本；PPO-ptx 补回大部分，但 DROP、SQuADv2、翻译仍未完全恢复。

## 构建命令

```bash
cd paper_read/instructgpt-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`，页面无横向溢出；
- 11 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7800 汉字 / 11 表 / 1 代码块 / 4 图 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `instructgpt-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Training language models to follow instructions with human feedback，OpenAI，2022 年 3 月 arXiv:2203.02155；NeurIPS 2022
- 文章：2026-12-03
