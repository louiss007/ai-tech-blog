# Adapter 论文精读 — 公众号单篇

`adapter-paper.md` / `adapter-paper.html` 是对论文《Parameter-Efficient Transfer Learning for NLP》的精读文章，单篇完整版，约 3800 汉字。

文章按论文结构回答三个问题：Adapter 为什么能省参数、为什么有效、它的代价是什么。

## 文件说明

| 文件 | 说明 |
|---|---|
| `adapter-paper.md` | 公众号正文源稿，唯一事实来源 |
| `adapter-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、实验规模、关键数字 |
| 01 | 在线多任务场景、全量微调成本、多任务与持续学习 |
| 02 | Feature-based / Fine-tuning / Adapter 的数学形式 |
| 03 | 插入位置、bottleneck 结构、参数量公式 |
| 04 | near-identity 初始化、LayerNorm、训练设置 |
| 05 | GLUE 结果：80.0 对 80.4，1.3× 对 9× |
| 06 | 17 个分类任务与 SQuAD |
| 07 | 参数/性能权衡：adapter vs 只调顶层 |
| 08 | 消融：单层移除、全部移除、高层优先 |
| 09 | 初始化尺度、adapter size、负结果 |
| 10 | 边界与影响：延迟、合并、与 LoRA 的分叉 |
| 11 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 80.0 vs 80.4 | Table 1 | GLUE 平均差 0.4 分 |
| 3.6% / 1.3× | Table 1 | 每任务参数 / 9 任务总参数 |
| 17× vs 1.19× | Table 2 | 17 任务的总参数 |
| 90.4 vs 90.7 | §3.5 | SQuAD F1，adapter 64 vs 全量 |
| 37% / 69% | §3.6 | 移除全部 adapter 后的 MNLI / CoLA |
| 20.7%–30.3% | LoRA 论文 | 后续工作测得的 adapter 推理延迟 |

最后一行来自 LoRA 论文，不是本文的实验；正文已注明是“后来补的一刀”。

## 构建命令

```bash
cd paper_read/adapter-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 8 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 14 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 3800 汉字 / 8 表 / 5 代码块 / 4 图 / 14 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `adapter-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：arXiv:1902.00751v2，2019-06-13；ICML 2019（PMLR 97）
- 文章：2026-12-03
