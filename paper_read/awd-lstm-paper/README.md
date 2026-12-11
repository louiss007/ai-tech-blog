# Regularizing and Optimizing LSTM Language Models 论文精读 — 公众号单篇

`awd-lstm-paper.md` / `awd-lstm-paper.html` 是对论文《Regularizing and Optimizing LSTM Language Models》的精读文章，单篇完整版，约 11,200 汉字。

文章的主线不是“一个普通 LSTM 靠正则化就全面打败复杂架构”，而是把它拆成一个有范围的方法主张：在词级语言模型上，用 weight-dropped LSTM、NT-ASGD 和一组扩展正则化技巧，3 层 LSTM 在 PTB 上把测试困惑度做到 57.3、在 WT2 上做到 65.8；PTB 领先前作 1.0 个点，WT2 只领先 0.1 个点。摘要里的 52.8 / 52.0 要额外加一个免训练的神经缓存，不是 AWD-LSTM 单模型的成绩。

文章也拆了几个容易被转述带偏的点：57.3 / 65.8 是单模型，52.8 / 52.0 带缓存；WT2 的 0.1 优势没有误差棒；750 个 epoch 的训练成本论文没有报告；变长 BPTT、variational dropout、embedding dropout、weight tying、AR/TAR 大多不是本文首创，真正新提出的是 weight-dropped LSTM 和 NT-ASGD，其余是组合与调参。消融里 weight drop 是最大单项（PTB 验证 +11.1），但它和 embedding dropout、weight decay 都是正则化，消融没有测交互；“full sized embedding” 同时改变了嵌入维度和参数量，8 个点的退化不能全算在维度上。

文章还标注了几个口径问题：论文正文说神经缓存“最多 6 / 11 个点”，但表 1 / 表 2 直接相减是 PTB 6.1（验证）/ 4.5（测试）、WT2 14.8（验证）/ 13.8（测试），“11” 在表中找不到对应；表 3 的逐词分析用的是损失差求和，不是平均，低频词的累计值不能和高频词直接比较；论文印出的 LSTM 公式有排版错误，c_t 行漏了 `f_t ⊙ c_{t-1}`，权重列表漏了 c 门；“WT2 输入 dropout 0.65” 和前面的四项 dropout 列表没有一一对应。

## 文件说明

| 文件 | 说明 |
|---|---|
| `awd-lstm-paper.md` | 公众号正文源稿，唯一事实来源 |
| `awd-lstm-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-regularization-problem.svg` | 朴素 dropout / variational dropout / weight drop 三条路线 |
| `images/fig02-regularization-stack.svg` | AWD-LSTM 的正则化栈 |
| `images/fig03-weight-drop.svg` | 四个门的 U 矩阵与固定 mask |
| `images/fig04-nt-asgd.svg` | NT-ASGD 的触发时机 |
| `images/fig05-variable-bptt.svg` | 固定长度与变长 BPTT 的覆盖对比 |
| `images/fig06-training-recipe.svg` | 模型 / 优化 / 正则化配方 |
| `images/fig07-main-results.svg` | PTB / WT2 主结果 |
| `images/fig08-neural-cache.svg` | 神经缓存机制与逐词损失差 |
| `images/fig09-ablations.svg` | 八个组件的消融涨幅 |
| `images/fig10-lineage.svg` | 从 RNN 正则化到 AWD-LSTM / ULMFiT / Transformer-XL |
| `images/*.png` | 10 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `extract_paper.py` | 从 ar5iv HTML 抽出纯文本，供核对数字 |
| `source/paper_ar5iv.html` | ar5iv HTML 快照；不是发布物 |
| `source/paper_clean.txt` | 由 ar5iv 抽出的纯文本，用于核对数字；不是发布物 |
| `source/paper.pdf` | arXiv PDF 快照；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、九个概念、结构地图、关键数字、AWD 命名 |
| 01 | 词级 LM、困惑度、LSTM 公式、RNN 正则化为什么难 |
| 02 | weight-dropped LSTM：DropConnect on U、固定 mask、伪代码、与 variational dropout 的区别 |
| 03 | SGD / ASGD、NT-ASGD 算法 1、L 与 n、fine-tuning、平均为什么有效 |
| 04 | 六个扩展技巧：变长 BPTT、variational dropout、embedding dropout、weight tying、独立嵌入维度、AR/TAR |
| 05 | PTB / WT2、3 层 LSTM、完整训练配方、复现注意事项 |
| 06 | 主结果表 1 / 表 2；PTB 1.0 与 WT2 0.1 的口径；实验逻辑总表 |
| 07 | 神经缓存机制、三个超参数、逐词分析、收益为什么变小 |
| 08 | 表 4 完整消融 + 涨幅表 + 五个读表注意事项 |
| 09 | 十二个批判性口径 + 两个补充 + 五个论文没有回答的问题 |
| 10 | 历史位置：Zaremba → Gal → Grave / Inan → Merity / Melis → AWD-LSTM → ULMFiT / Transformer-XL |
| 11 | 十条工程判断 + “今天不必照搬” |
| 12 | 关键数字速查 + 三句话结论 |
| 参考文献 | 24 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 3 / 1150 / 400 | §5 | LSTM 层数 / 隐藏单元 / 嵌入维度 |
| 24M / 33M | 表 1、表 2 | PTB / WT2 参数量 |
| 57.3 / 65.8 | 表 1、表 2 | PTB / WT2 测试困惑度，AWD-LSTM 单模型 |
| 60.0 / 68.6 | 表 1、表 2 | PTB / WT2 验证困惑度 |
| 52.8 / 52.0 | 表 1、表 2 | 加神经缓存后的测试困惑度 |
| 58.3 / 65.9 | 表 1、表 2 | 前作 Melis 等人的 PTB / WT2 最好结果 |
| 0.5 | §5 | 循环权重矩阵的 weight drop 概率 |
| 0.4 / 0.3 / 0.4 / 0.1 | §5 | 词向量 / 层间 / 最终层 / 嵌入 dropout |
| 0.65 | §5 | WT2 的输入 dropout |
| 0.25 / 30 | §5 | 梯度裁剪最大范数 / 初始学习率 |
| 70 / 35 / 5 | §5 | BPTT 基准长度 / 次基准长度 / 标准差 |
| 2 / 1 | §5 | AR 系数 α / TAR 系数 β |
| 750 / 5 | §5、§3 | 训练 epoch 数 / NT-ASGD 非单调间隔 n |
| 11.1 / 9.8 | 表 4 计算 | 去掉 weight drop 后 PTB / WT2 验证困惑度涨幅 |
| 6.1 / 4.5 | 表 1 计算 | PTB 加缓存的验证 / 测试降幅 |
| 14.8 / 13.8 | 表 2 计算 | WT2 加缓存的验证 / 测试降幅 |

口径提醒：

- **57.3 / 65.8 是单模型；52.8 / 52.0 带神经缓存。** 缓存不训练，但要在验证集上调三个超参数，推理时还要维护缓存。
- **WT2 的 SOTA 优势只有 0.1。** 65.8 对 65.9，而且 AWD-LSTM 参数更多（33M 对 24M）；论文没有给多次运行的方差。
- **PTB 的 1.0 更可信，但也没有误差棒。** 前作 58.3 与 AWD-LSTM 57.3 同为 24M 参数，比较相对公平。
- **750 个 epoch 的训练成本没有报告。** 论文没有 GPU 型号、数量、总时长或能耗。
- **大部分组件不是本文首创。** variational dropout、embedding dropout、weight tying、AR/TAR、神经缓存都有前作；新提出的是 weight-dropped LSTM 和 NT-ASGD。
- **消融是单变量的。** 每次只去掉一个组件，组件之间的交互未知；“full sized embedding” 同时改变了参数量。
- **神经缓存的“6 / 11 个点”与表格对不上。** 表 1 / 表 2 直接相减是 PTB 6.1 / 4.5、WT2 14.8 / 13.8（验证 / 测试）。
- **表 3 是损失差求和，不是平均。** `<unk>` 的 +5047 是 11540 次出现的累计值，Meridian 的 +1057 是 161 次的累计值。
- **NT-ASGD 仍然使用验证集。** 触发不可逆；L 取一个 epoch、n=5 是经验设置，论文没有做敏感性分析。
- **“可推广到其他序列任务”是预期，不是已验证结论。** 论文只做了词级语言模型。
- **论文正文没有代码链接。** 复现需要对照后来的开源实现逐项核对。

## 构建命令

```bash
cd paper_read/awd-lstm-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`playwright`（Chromium）。`build_wechat.py` 还依赖 `pygments`。

## 发布检查

- 标题 `AWD-LSTM 精读：一个普通 LSTM，如何靠正则化与优化拿下 PTB 57.3` 在 375px / 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 17 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 10 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 24 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,200 汉字 / 17 表 / 10 图 / 24 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：10 张，1500×840 ～ 1500×940
```

## 发布方式

1. 用浏览器打开 `awd-lstm-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 10 张 PNG；
4. 手机预览，确认表格和 10 张图没有横向滚动。

## 版本

- 论文：Regularizing and Optimizing LSTM Language Models，Stephen Merity、Nitish Shirish Keskar、Richard Socher，Salesforce Research；arXiv:1708.02182（2017-08-07 首次提交）；ICLR 2018。
- 文章：2026-12-08。
