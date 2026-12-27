# APRIL 论文精读 — 公众号单篇

`april-paper.md` / `april-paper.html` 是对论文《APRIL: Active Preference-learning based Reinforcement Learning》的精读文章，单篇完整版，约 8,800 汉字，12 张表、10 个代码块、9 张图、24 条文献。

文章的主线不是“15 次比较就能学会一切”，而是论文真正做的那个窄问题：**当奖励函数写不出来、专家也演示不了目标行为时，能不能让专家只回答“这次比上次好吗”，并用版本空间上的主动排序决定下一轮该给他看哪个策略？** APRIL 的答案是有条件地可以：在癌症治疗和山地车两个低维基准上，平均第 15 次排序追平需要完整专家轨迹的 IRL。

文章同时拆了几个容易被转述带偏的点：

- **APRIL 不是 DRLHP，也不是 RLHF。** 它没有深度网络、没有像素输入、没有 Bradley–Terry 奖励模型；它学的是轨迹级线性效用，用 RankSVM，策略是 37 / 397 维的小网络。
- **15 是排序次数 / 比特数，不是样本数。** 每轮演示一条轨迹，专家回答一个一比特问题；IRL 的起点是一条完整专家轨迹，信息量远大于一个比特。
- **“追平”是均值追平，不是超过。** 两个基准上 APRIL 到第 15 次接近 IRL 的均值，误差棒不小，论文没有做显著性检验。
- **专家是脚本 oracle，不是人。** 论文明确说偏好是为了可复现性模拟出来的；没有人类实验，也没有测试排序噪声。
- **没有 PPL 的端到端对比。** 论文的贡献是用 AEUS 替换 PPL 的自训练启发式，但 RL 实验只对比了 IRL 和 CMA-ES；AEUS 作为主动排序准则的有效性是在人工排序基准上单独验证的。
- **行为表示是“一袋 SMS”。** 轨迹的时间占比直方图丢掉了轨迹内部的顺序；论文在展望里提出用多示例排序补这个洞。
- **线性效用 + 版本空间非空是强假设。** 真实偏好可能非线性、前后矛盾；论文把排序噪声和收敛性分析留给了未来工作。
- **CMA-ES 对比不是信息对等的。** 论文没有说明 CMA-ES 的适应度来源；它只能当作黑盒策略搜索的 sanity check，不能证明“偏好方法优于非偏好方法”。
- **“state of the art”是窄口径。** 论文讨论部分的说法应理解为“在两个基准上追平 IRL”，不是广泛基准套件上的 SOTA。

## 文件说明

| 文件 | 说明 |
|---|---|
| `april-paper.md` | 公众号正文源稿，唯一事实来源 |
| `april-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-problem-space.svg` | 三条常规路线与 APRIL 的位置 |
| `images/fig02-ppl-loop.svg` | PPL 三步循环，APRIL 只改自训练 |
| `images/fig03-two-spaces.svg` | 参数空间 vs 行为空间 |
| `images/fig04-behavioral-features.svg` | 轨迹 → SMS → 时间占比向量 |
| `images/fig05-eus.svg` | 版本空间切分与 EUS |
| `images/fig06-aeus.svg` | SVM 质心 + 1/F 权重 |
| `images/fig07-benchmark.svg` | 人工排序基准的四维面板 |
| `images/fig08-experiments.svg` | 癌症治疗与山地车结果趋势 |
| `images/fig09-lineage.svg` | PPL → APRIL → DRLHP → RLHF |
| `images/*.png` | 9 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:1208.0984v1 原始 PDF，16 页 |
| `source/paper.txt` | `pdftotext` 抽取的纯文本，用于核对数字；不是发布物 |
| `source/paper_layout.txt` | 保留版式的抽取文本，用于核对图表与公式 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、四个关键数字 |
| 01 | 群体机器人、无奖励无演示、四个条件 |
| 02 | PPL 三步循环、与 IRL / 偏好值学习的对比 |
| 03 | 参数空间、行为空间、ε-means、直方图的边界 |
| 04 | RankSVM、问题 (P)、最大间隔解的盲点、版本空间 |
| 05 | EUS、W+ / W-、两个近似、AEUS、计算成本 |
| 06 | 算法伪代码、实现细节的空白 |
| 07 | 人工排序基准：AEUS vs eEUS / Random / Max-Coord |
| 08 | 癌症治疗：转移方程、噪声、IRL 2 次、APRIL 15 次 |
| 09 | 山地车：IRL 7 次、APRIL 15 次、CMA-ES 未追上 |
| 10 | “15 次”的五种口径 |
| 11 | 边界：没有 PPL 对比、脚本专家、线性效用、规模 |
| 12 | 谱系：PPL → APRIL → PbF → DRLHP → RLHF / DPO |
| 13 | 三句话结论 |
| 参考文献 | 24 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 15 | §4.2、图 2/3 | APRIL 追平 IRL 的平均排序次数，两个基准相同 |
| 1 | §4.2 | 每轮一个比特：新演示是否优于当前最好 |
| 37 / 397 | §4.2 | 山地车 / 癌症治疗的策略参数维度 |
| 9 / 99 | §4.2 | 山地车 / 癌症治疗的隐层单元数 |
| 2 | §4.2 | 癌症治疗中 IRL 找到最优策略的迭代数 |
| 7 | §4.2 | 山地车中 IRL 找到最优策略的平均迭代数 |
| 12 | §4.2 | 癌症治疗的时间跨度（月） |
| 1000 | §4.2 | 山地车轨迹的最大步数 |
| 0 / 0.05 / 0.1 / 0.2 | §4.2 | 癌症治疗的噪声 σ 档位 |
| 100 | §4.2 | RankSVM 的 C |
| 101 | 图 1 / 图 2 / 图 3 | 每个实验的重复次数 |
| 1,000 / 10,000 | §4.1 | 人工基准的候选点数 / eEUS 的采样点数 |
| 16 | §4.1 | 人工基准的成对比较轮数 |
| 10 / 20 / 50 / 100 | §4.1 | 人工基准的维度 |

口径提醒：

- **15 不是 15 个标签样本。** 每轮只有一个比特；15 次排序 = 15 条演示轨迹 + 15 个回答。
- **IRL 的 2 / 7 不是比特数。** IRL 第一轮就拿到一条完整专家轨迹；把 15 和 2 / 7 直接比不公平。
- **“追平”是均值。** 论文只给平均曲线和误差棒，没有显著性检验。
- **专家不是人。** 两个 RL 基准的偏好都由脚本 oracle 生成；没有人类实验。
- **人工基准的排序无噪声。** 它测试的是 AEUS 近似 EUS 的质量，不是噪声鲁棒性。
- **行为特征维度 D 未报告。** 复现时无法确定聚类规模对结果的影响。
- **候选策略的生成方式未说明。** 这直接影响 AEUS 的查询质量和计算成本。

## 构建命令

```bash
cd paper_read/april-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `一次比较一个比特：APRIL 主动偏好强化学习论文精读` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 12 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块最大显示宽度 46，未超过 60；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 24 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,800 汉字 / 12 表 / 10 代码块 / 9 图 / 24 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，宽 1500（高度 940 ～ 1160）
```

## 发布方式

1. 用浏览器打开 `april-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：APRIL: Active Preference-learning based Reinforcement Learning，arXiv:1208.0984v1，ECML PKDD 2012，LNCS 7524, 116–131
- 文章：2026-12-13
