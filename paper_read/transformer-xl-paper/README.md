# Transformer-XL 论文精读 — 公众号单篇

`transformer-xl-paper.md` / `transformer-xl-paper.html` 是对论文《Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context》的精读文章，单篇完整版，约 5,600 汉字。

文章的主线不是“把上下文做到无限长”，而是把论文拆成两个互补的技术主张：**段级递归**把上一段的 hidden state 缓存为 memory，让信息跨过段边界；**相对位置编码**让被复用的状态仍然能分清彼此隔多远。前者解决依赖长度和上下文碎片化，后者解决状态复用带来的时间混淆；论文明确说，两者缺一不可。

文章也拆了几个容易被转述带偏的点：

- **“1,800+ 倍”是评估加速，不是训练加速。** 训练仍要做段内反向传播；评估时才复用缓存。
- **80% 和 450% 不是同一个模型算出来的。** 80% 对得上 151M 的 900 对 QRNN 的 500；450% 对得上 128M 的 700 对 Transformer 的 128。
- **Penn Treebank 的 54.52 有定语。** 它是不做两步微调里的最好；MoS + Finetune 的 54.44 仍然略低。
- **enwik8 的 0.99 是 24 层对 64 层。** 按同层数比，12 层是 1.06 对 1.11，差 0.05；12 层用 17% 的参数量追平了 64 层。
- **递归不是越多越好。** 消融里 3 段记忆的 26.77 优于 7 段的 29.02，论文没有展开解释。
- **“beyond a fixed-length context”不是“无限上下文”。** memory 仍受显存限制，段内注意力仍是二次的。
- **memory 不等于今天的 KV cache。** 前者跨段缓存 hidden state 做递归，后者在同一条序列的增量解码里缓存 K/V。

## 文件说明

| 文件 | 说明 |
|---|---|
| `transformer-xl-paper.md` | 公众号正文源稿，唯一事实来源 |
| `transformer-xl-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-fixed-context.svg` | 定长上下文的两笔账 |
| `images/fig02-recurrence.svg` | 段级递归与状态复用 |
| `images/fig03-relative-position.svg` | 绝对位置失败与四项重参数化 |
| `images/fig04-main-results.svg` | 五个数据集的相对提升 |
| `images/fig05-evidence.svg` | 消融与 RECL |
| `images/*.png` | 5 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个关键数字、三个口径 |
| 01 | 定长上下文的两笔账：依赖上限、上下文碎片化、评估重算 |
| 02 | 段级递归：缓存 hidden state、stop-gradient、K/V 扩展、O(N×L) |
| 03 | 相对位置：绝对位置为何失效、四项分解、三处重参数化、线性计算 |
| 04 | 五个数据集与模型配置；训练长度 → 评估长度 |
| 05 | 主结果：WikiText-103、enwik8、text8、1BW、PTB |
| 06 | 消融：递归与相对位置都不能少；1BW 控制实验 |
| 07 | RECL 的定义、结果与 80%/450% 的口径；1,874× 评估加速 |
| 08 | 生成文本与注意力可视化 |
| 09 | 六条边界与三条影响；memory 与 KV cache 的区别 |
| 10 | 三句话结论 |
| 参考文献 | 19 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 18.3 / 20.5 | Table 1 | WikiText-103，257M 对 247M |
| 24.0 | Table 1 | WikiText-103 标准版，151M |
| 0.99 / 1.06 | Table 2 | enwik8 24L / 64L；首次低于 1.0 |
| 1.06 / 1.11 | Table 2 | enwik8 12L，同层数对比 |
| 1.08 / 1.13 | Table 3 | text8，24L 对 64L |
| 23.5 / 21.8 | Table 4 | 1BW base / large；此前单模型 23.7 |
| 54.52 / 55.3 | Table 5 | PTB；限定“无两步微调” |
| 26.77 | Table 6 | 128M 消融最好；7 段是 29.02 |
| 23.09 | Table 6 | 151M，评估 attention 640 |
| 900 / 700 | Table 8 | RECL，151M / 128M，r=0.1 |
| 1,874× | Table 9 | 评估加速，不是训练加速 |

三个口径提醒：

- 摘要的“80% / 450%”分别对应 900 对 500 和 700 对 128，不是同一个模型；引用时带上“同参数预算”和具体行；
- 五个数据集的“SOTA”各有定语：PTB 限无两步微调，1BW 是单模型，enwik8 的 0.99 是 24L 对 64L；
- 1,874× 是 One Billion Word 上的每 token 评估时间，不是端到端生成吞吐。

## 构建命令

```bash
cd paper_read/transformer-xl-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题单行，没有 `<br>`；
- 430px 视口下 5 张图 `naturalWidth=1500`；
- 6 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块行宽 ≤ 50 个 ASCII 字符；
- 文末 `## 参考文献` 共 19 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 5,600 汉字 / 6 表 / 5 代码块 / 5 图 / 19 文献
HTML：375px 与 430px 均无溢出，links=0，classes=0，pre=0，code=0
图片：5 张，宽 1500
```

## 发布方式

1. 用浏览器打开 `transformer-xl-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 5 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Transformer-XL: Attentive Language Models Beyond a Fixed-Length Context，CMU / Google Brain，arXiv:1901.02860，ACL 2019
- 文章：2026-12-10
