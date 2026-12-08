# LoRA 论文精读 — 公众号单篇

`lora-paper.md` / `lora-paper.html` 是对论文《LoRA: Low-Rank Adaptation of Large Language Models》的精读文章，单篇完整版，约 4300 汉字。

文章不是方法介绍，而是按论文结构回答三个问题：为什么能省、为什么有效、什么时候不够用。

## 文件说明

| 文件 | 说明 |
|---|---|
| `lora-paper.md` | 公众号正文源稿，唯一事实来源 |
| `lora-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、实验规模、三个关键数字 |
| 01 | 全量微调的存储/部署成本，Adapter 延迟，Prefix 占序列 |
| 02 | 低秩假设、B·A 分解、参数量表、两个极限 |
| 03 | 零初始化、α/r 缩放、合并、零延迟的含义 |
| 04 | 加在注意力权重上；GPT-3 显存/吞吐/部署账 |
| 05 | RoBERTa、DeBERTa、GPT-2、GPT-3 的实验与公平性控制 |
| 06 | 18M 预算下选哪些矩阵；r=1/2 的子空间证据 |
| 07 | ΔW 与 W 的投影关系；21.5 倍放大 |
| 08 | 低资源实验；与 PrefixEmbed 的组合 |
| 09 | 五条边界、四个未来方向、与 COMPACTER 的定位 |
| 10 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 10,000× / 3× | 摘要 | 参数与显存；4.7M 配置实际约 37,000× |
| 1.2TB → 350GB | §4.2 | GPT-3 175B，r=4，只调 Wq/Wv |
| 350GB → 35MB | §4.2 | LoRA 增量 checkpoint，不是整个模型 |
| 4.7M vs 175B | Table 4 | 约 0.0027% |
| 32.5 → 43.1 tok/s | 脚注 5 | 正文称 25%，吞吐比约 33% |
| r=1/2 足够 | §7.2 | 仅限论文的任务适配场景 |

正文对 25% 与 33%、10,000× 与 37,000× 的口径差异做了显式说明，没有把论文的概述数字当成精确值。

## 构建命令

```bash
cd paper_read/lora-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 10 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 14 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 4300 汉字 / 10 表 / 5 代码块 / 4 图 / 14 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `lora-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：arXiv:2106.09685v2，2021-10-16；ICLR 2022
- 文章：2026-12-03
