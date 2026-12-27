# Programming by Feedback 论文精读 — 公众号单篇

`programming-by-feedback-paper.md` / `programming-by-feedback-paper.html` 是对论文《Programming by Feedback》的精读文章，单篇完整版，约 12,000 汉字，16 张表、10 张图、32 条文献。

文章的主线不是“PF 是 RLHF 的祖先”，而是论文真正做的那个窄问题：**当用户只会比较、而且会比较错时，机器能不能一边估计用户的效用函数，一边估计用户会犯多少错，再决定下一次演示什么？** PF 的答案是有条件地可以：在四个小规模任务上，这套循环用很少的偏好查询把控制器调了出来。

文章同时拆了几个容易被转述带偏的点：

- **“编程”不是写代码。** x 是策略/控制器参数，Φ 是一次执行或仿真；用户看到的是行为，不是源代码。
- **2 次交互不是 2 个比特。** Cartpole 每次要看 3,000 步，Bicycle 最多 30,000 步；查询数少不等于用户成本低。
- **用户模型是噪声模型，不是认知模型。** 它假设线性效用、ridge 噪声、δ 在 [0,M] 上均匀；不建模系统性偏见、多目标或变化的 w*。
- **“教育过程”有一部分是模型内生的。** oracle 的错误概率本来就随 margin 变小而上升；论文没有把“人的心理”和“噪声模型的性质”分开。
- **线性效用依赖特征工程。** Gridworld 是精确线性；Cartpole 近似线性；Bicycle 的演示特征论文没有展开。
- **EUS 的界是 worst-case。** M/19.6433 约束的是选择准则，不是最终策略效用；Proposition 2 是内层序列的局部单调，不是全局收敛。
- **没有人类实验，也没有受控基线。** Gridworld / Cartpole 明确用 oracle；Bicycle / Nao 的反馈来源未交代；没有 PPL/APRIL/CPL 基线。
- **210 维对不上 205。** 按 4-29-2 加偏置算是 205，论文写 210，差 5 个参数没有解释。

## 文件说明

| 文件 | 说明 |
|---|---|
| `programming-by-feedback-paper.md` | 公众号正文源稿，唯一事实来源 |
| `programming-by-feedback-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `source/paper.pdf` | 论文原 PDF（PMLR v32，9 页） |
| `source/paper_layout.txt` | `pdftotext -layout` 提取的带版式文本 |
| `source/paper.txt` | `pdftotext` 提取的纯文本 |
| `images/fig01-ilo-gap.svg` | 交互式优化的两头都难 |
| `images/fig02-two-spaces.svg` | 解空间 X、演示空间 Y 与映射 Φ |
| `images/fig03-pf-loop.svg` | PF 的五步循环 |
| `images/fig04-ridge-noise.svg` | ridge 噪声似然与后验因子 |
| `images/fig05-eus-epu.svg` | EUS / EPU 与 M/19.64 的界 |
| `images/fig06-inner-loop.svg` | 平均演示下界与内层贪心序列 |
| `images/fig07-gridworld.svg` | 25 状态 Gridworld 与 30 次交互 |
| `images/fig08-competence-loop.svg` | 能力估计的恶性 / 良性循环 |
| `images/fig09-four-tasks.svg` | 四个任务的查询数与演示长度 |
| `images/fig10-lineage.svg` | PPL → APRIL → PF → DRLHP → RLHF |
| `images/*.png` | 10 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 10 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、五个关键数字 |
| 01 | ILO 的起点 / 终点两难、能力与一致性、五条路线的专家负担 |
| 02 | 解空间、演示空间、Φ 的不连续性、四个任务的 x / y |
| 03 | 五步循环、non-oblivious、与 PPL / APRIL 的区别 |
| 04 | 线性效用、ridge 噪声、δ 的均匀先验、Lemma 1 后验 |
| 05 | EUS / EPU、Proposition 1、L ≈ M/19.6433 的读法 |
| 06 | Jensen 下界、内层贪心、Proposition 2、三种优化器 |
| 07 | Gridworld 设置、M_E / M_A、30 次交互、教育过程及其边界 |
| 08 | Nao 的 13/20 状态、10/24 次交互、on-board 的边界 |
| 09 | Cartpole 的 2 次交互、与 Wilson 等人的跨论文对比 |
| 10 | Bicycle 的 210 维、15 次交互、因子 5 与 205 的差额 |
| 11 | 2 / 10 / 15 / 30 的口径、演示长度、oracle、平均与误差 |
| 12 | 十条边界：编程、用户成本、噪声模型、线性效用、基线、复现 |
| 13 | PPL → APRIL → PF → DRLHP → RLHF 的谱系与遗留问题 |
| 14 | 三句话结论 |
| 参考文献 | 32 条 |
