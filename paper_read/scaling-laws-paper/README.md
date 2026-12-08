# Scaling Laws 论文精读 — 公众号单篇

`scaling-laws-paper.md` / `scaling-laws-paper.html` 是对论文《Scaling Laws for Neural Language Models》的精读文章，单篇完整版，约 9,100 汉字。

文章的主线不是“大模型又赢了”，而是三条可以分别观察、又能联立起来的幂律：参数量 N（指数 0.076）、数据量 D（0.095）、算力 Cmin（0.050）。论文真正的贡献，是把这三个单变量规律合成一个 L(N,D) 曲面，再用它推导“固定算力下怎么分配预算”。结论也很具体：10 倍算力大约配 5 倍模型、2 倍数据、1.1 倍步数；算力最优训练应该在收敛损失上方约 10% 就停。

文章同时拆了几个常见误读：N 不包括 embedding；L(C) 的 0.057 和 L(Cmin) 的 0.050 不能混用；“8 倍模型配 5 倍数据”是不过拟合下限，不是算力最优配比；1.7 nats/token 是外推交点，不是实测语言熵。

## 文件说明

| 文件 | 说明 |
|---|---|
| `scaling-laws-paper.md` | 公众号正文源稿，唯一事实来源 |
| `scaling-laws-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-three-axes.svg` | 三条轴：N、D、C 与三个指数 |
| `images/fig02-three-laws.svg` | 三条幂律的 log-log 直线（归一化示意） |
| `images/fig03-shape-independence.svg` | 固定 N 换形状，损失只动几个百分点 |
| `images/fig04-overfitting.svg` | 过拟合由 N^0.74/D 决定 |
| `images/fig05-training-curve.svg` | L(N,S) 的容量地板与优化项 |
| `images/fig06-critical-batch.svg` | Bcrit 只由损失决定 |
| `images/fig07-compute-allocation.svg` | 10 倍算力怎么分 |
| `images/fig08-data-wall.svg` | 数据墙：D∝C^0.54 与 D∝C^0.27 的交点 |
| `images/fig09-timeline.svg` | Kaplan → GPT-3 → Chinchilla → Llama 2/3 |
| `images/*.png` | 9 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 9 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.html` | ar5iv 抓取的论文 HTML，用于核对数字；不是发布物 |
| `source/paper.txt` | 由 HTML 转出的纯文本，便于检索；不是发布物 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、六个发现、结构地图、关键数字、三条轴 |
| 01 | 为什么用交叉熵；N、D、C、PF-day 的口径；N 为什么排除 embedding |
| 02 | WebText2、模型族、训练设置、学习率经验公式 |
| 03 | L(N)、L(D)、L(Cmin) 三条幂律；翻倍/十倍/减半的代价 |
| 04 | 形状为什么只影响几个百分点；LSTM/UT 对比；迁移；上下文位置 |
| 05 | L(N,D) 方程与三条原则；N^0.74/D；8 倍模型 → 5 倍数据 |
| 06 | L(N,S)；临界 batch；Smin/Cmin 校正；早停下界 |
| 07 | 算力最优分配；10% 早停；2.7 倍参数、7.7 倍少步、65% 少算力 |
| 08 | 数据墙；D∝C^0.54 vs D∝C^0.27；C*、N*、D*、L* 的 conjecture |
| 09 | 六条 caveat；八条常见误读；学术位置；Hestness/EfficientNet 对比；理想气体类比；模型并行 |
| 10 | GPT-3、Chinchilla、Llama 2/3 的配比修正；数据受限与多模态 |
| 11 | 十项工程清单 |
| 12 | 三句话结论 |
| 参考文献 | 25 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| αN = 0.076 | §1.2、Appendix A | L(N) 指数；Nc = 8.8×10^13 |
| αD = 0.095 | §1.2、Appendix A | L(D) 指数；Dc = 5.4×10^13 |
| αCmin = 0.050 | §1.2、Appendix A | L(Cmin) 指数；Ccmin = 3.1×10^8 PF-days |
| αC = 0.057 | Appendix A | 固定 batch 的 naive L(C)；不要和 0.050 混用 |
| αN = 0.103（二维） | Table 2 | L(N,D) 联合拟合的 αD，不是单变量 0.095 |
| Nc = 6.4×10^13 | Table 2 | L(N,D) 拟合的 Nc，与单变量 8.8×10^13 不同 |
| αS = 0.76 | Table 3 | L(N,S) 的学习曲线指数；Sc = 2.1×10^3 |
| B* = 2.1×10^8 | §5.1、Appendix A | Bcrit 的拟合常数，不是推荐 batch |
| αB = 0.21 | §5.1 | Bcrit 随损失变化的指数 |
| 8 倍 → 5 倍 | §4.2、Eq. (4.4) | 不过拟合下限 D ≳ 5×10^3·N^0.74 |
| N ∝ C^0.73 | §6.1、Figure 14 | 10 倍算力约 5 倍模型 |
| D ∝ C^0.27 | Appendix A | 10 倍算力约 2 倍数据 |
| 10% 早停 | Appendix B.2 | f = αN/αS ≈ 10% |
| 2.7× / 7.7× / 65% | Appendix B.3 | 同损失下对比训练到 2% 收敛 |
| C* ≈ 10^4 PF-days | §6.3、Eq. (6.8) | 外推交点；不确定度约一个数量级 |
| N* ≈ 10^12 / D* ≈ 10^12 | §6.3 | 同上 |
| L* ≈ 1.7 nats/token | §6.3 | 外推交点，不是实测语言熵 |
| 175B / 300B | GPT-3 | 约 1.7 token/参数 |
| 70B / 1.4T | Chinchilla | 约 20 token/参数 |
| 7B / 2T；8B / 15T | Llama 2 / 3 | 约 286 / 1875 token/参数 |

十二条口径提醒：

- **N 不包括 embedding**：用总参数画图会让深度看起来很重要，Figure 6 专门对比了这一点；
- **Nc 有三个版本**：8.8×10^13（L(N)）、6.4×10^13（L(N,D)）、6.5×10^13（L(N,S)），来自不同拟合，不是矛盾；
- **αD 有两个版本**：0.095（单变量 L(D)）和 0.103（二维 L(N,D)），引用时要带上下文；
- **αC 有两个版本**：0.057（固定 batch 的 naive L(C)）和 0.050（Cmin），外推要用后者；
- **αCmin 有三个数字**：0.050（拟合）、0.052（Appendix B.7）、0.054（§6.2 公式预测）；
- **“8 倍模型 → 5 倍数据”是不过拟合下限**，不是算力最优配比；算力最优的数据指数是 0.27；
- **B* = 2.1×10^8 是拟合常数**，不是“应该用 2 亿 token 的 batch”；实际 Bcrit 在收敛附近约 1–2M token；
- **C ≈ 6NBS 忽略了上下文项**；n_ctx ≳ 12·d_model 时会失真；
- **1.7 nats/token 是外推 conjecture**，论文说数值可能差一个数量级；
- **“形状不重要”有范围**：固定 N、同数据、同训练、合理深宽比；架构家族和硬件效率仍然重要；
- **损失不是能力**：论文自己说“more is different”，平滑的损失下降可能掩盖定性变化；
- **算力最优 ≠ 总成本最优**：Chinchilla 修正了配比，Llama 2/3 又因为推理成本选择“过度训练”。

## 构建命令

```bash
cd paper_read/scaling-laws-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Scaling Laws 论文精读：三条幂律，预测大模型的损失` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 12 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 9 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 25 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,100 汉字 / 12 表 / 9 图 / 25 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：9 张，1500×1120 ～ 1500×1180
```

## 发布方式

1. 用浏览器打开 `scaling-laws-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 9 张 PNG；
4. 手机预览，确认表格和 9 张图没有横向滚动。

## 版本

- 论文：Scaling Laws for Neural Language Models，Kaplan、McCandlish、Henighan 等，arXiv:2001.08361v1（2020-01-23）；本文以 arXiv v1 与 ar5iv 转换文本为准。
- 文章：2026-12-04。
