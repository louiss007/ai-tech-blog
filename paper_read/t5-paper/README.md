# T5 论文精读 — 公众号单篇

`t5-paper.md` / `t5-paper.html` 是对论文《Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer》的精读文章，单篇完整版，约 7300 汉字。

文章按论文结构回答三个问题：T5 的 text-to-text 框架怎么统一任务、五组消融各自得出什么结论、最终配方与边界在哪里。

## 文件说明

| 文件 | 说明 |
|---|---|
| `t5-paper.md` | 公众号正文源稿，唯一事实来源 |
| `t5-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、作者、模型规模、关键数字 |
| 01 | 方法爆炸但无法比较；T5 选择先做受控调研 |
| 02 | text-to-text 统一框架、任务前缀、STS-B 与 Winograd 的处理 |
| 03 | 编码器-解码器、220M 基线、相对位置、训练配置、词表 |
| 04 | C4 的清洗规则、750GB 语料、langdetect 过滤 |
| 05 | 坐标上升、基线成绩、无预训练对照、方差说明 |
| 06 | 三种架构与掩码；编码器-解码器、共享参数、prefix LM、LM |
| 07 | 预训练目标：BERT-style、MASS、去噪变体、破坏比例、span 长度 |
| 08 | 数据集消融：未过滤 C4、域内数据、重复训练与记忆 |
| 09 | 微调策略：全参、adapter、渐进解冻、多任务混合 |
| 10 | 规模：多 4 倍算力怎么花；模型大小与训练步数互补 |
| 11 | 最终配方：span corruption、1T token、五个尺寸、最终成绩 |
| 12 | 边界：目标效率、翻译、域内数据、评测方差 |
| 13 | 影响：text-to-text、C4、span corruption、方法论 |
| 14 | 三句话结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 11B | Table 14 | 最大模型参数；Small/Base/Large/3B 分别为 60M/220M/770M/2.8B |
| 1T | 3.7 | 最终预训练约 1 万亿 token；基线只有约 34B |
| 90.3 | Table 14 | GLUE 测试集平均 |
| 88.9 / 89.8 | Table 14 / 正文 | SuperGLUE 平均 / 人类成绩 |
| 91.26 | Table 14 | SQuAD 验证集 EM；此前最好 90.1 |
| 18 / 24 | 正文 | 论文口径的 SOTA 任务数 |
| 83.28 | Table 1 | 基线 GLUE（34B token，验证集） |
| 85.97 | Table 15 | T5-Base GLUE（1T token，验证集） |
| 750GB / 745GB | 2.2 / Table 8 | C4 规模：正文写“约 750GB”，表 8 写 745GB |

五个口径提醒：

- **SQuAD 报的是验证集**，不是测试集，因为官方测试服务器算力不足以跑最大模型；
- **最终 GLUE/SuperGLUE 是测试集**，正文前面的消融表大多是验证集，不能混着引用；
- **“18/24”是论文自己的任务分组口径**，Table 14 的指标列数比 24 多；
- **SuperGLUE 的 88.9 接近人类 89.8**，但 MultiRC/ReCoRD 上机器大幅超过人类，论文认为指标可能偏向机器答案；
- **翻译没有 SOTA**：EnDe 32.1 低于此前 33.8，EnRo 28.1 远低于 38.5，原因是英文单语预训练且未用回译。

## 构建命令

```bash
cd paper_read/t5-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 430px 视口下 4 张图 `naturalWidth=1500`；
- 18 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 文末 `## 参考文献` 共 20 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7300 汉字 / 18 表 / 0 代码块 / 4 图 / 20 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `t5-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格没有横向滚动。

## 版本

- 论文：Exploring the Limits of Transfer Learning with a Unified Text-to-Text Transformer，JMLR 21 (2020)，arXiv:1910.10683
- 文章：2026-12-04
