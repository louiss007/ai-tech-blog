# Mixtral of Experts 论文精读 — 公众号单篇

`mixtral-paper.md` / `mixtral-paper.html` 是对论文《Mixtral of Experts》的精读文章，单篇完整版，约 7,122 汉字。

文章的主线不是“开源模型又赢了 70B”，而是：一个粗粒度、top-2、全层替换 FFN 的稀疏 MoE，怎样把 47B 的容量折算成 13B 的每 token 计算；论文给出的证据有多强，又在哪些地方保持沉默。

文章也拆了几个容易被转述带偏的点：

- **“8×7B”不是 56B。** 每个专家是 FFN 子块，不是完整 7B 模型；每层 8 个专家共享该层注意力，词嵌入全局共享，总参数是 47B。
- **47B 是总参数，13B 是每 token 激活。** 显存按 47B 备，计算按 13B 算；13/47 ≈ 28%，略高于 2/8 = 25%，因为共享部分也被激活。
- **“超过或匹配 Llama 2 70B”不是全胜。** Table 2 的 12 项里 9 胜 3 负；HellaSwag、WinoGrande、TriviaQA 分别低 1.0、3.2、1.5 分。
- **Table 2 与 Table 3 不能混比。** 同一个 Mixtral 的 GSM8K 在 Table 2 是 74.4%（8-shot maj@8），在 Table 3 是 58.4%（5-shot）；HellaSwag、ARC-C 的 shot 数也不同。
- **数学/代码用了 maj@k 自洽性解码。** GSM8K 是 8-shot maj@8，MATH 是 4-shot maj@4；不是单次贪心解码。
- **路由没有按学科专业化。** 各领域专家份额围绕 1/8 波动；相邻 token 重复分配率在层 15/31 明显高于随机（26.4%/22.7% vs 12.5%；63.7%/50.9% vs 46.4%），呈现句法与位置局部性。
- **top-2 没有消融。** 为什么从 Switch 的 top-1 回到 top-2、为何 8 个专家、为何全层替换，论文都没有做对照实验；架构基本继承自 Mistral 7B。
- **训练细节几乎全部留白。** token 数、数据配比、优化器、批大小、算力、负载均衡损失、容量因子、token 丢弃均未披露；开放的是权重与推理代码，不是训练配方。
- **指令版“超过 GPT-3.5 Turbo”依赖 Arena 快照。** MT-Bench 8.30 略低于 GPT-3.5 的 8.32；LMSys Arena Elo 1121 高于 GPT-3.5 最好的 1117（2023-12-22 截图），没有置信区间。
- **偏见结果并非全部同向。** BOLD 的 religious_ideology 平均情绪反而更低（0.144 vs 0.188），political_ideology 标准差略高；Table 5 测的是基座模型，引言却说指令版也减少偏见。

## 文件说明

| 文件 | 说明 |
|---|---|
| `mixtral-paper.md` | 公众号正文源稿，唯一事实来源 |
| `mixtral-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-architecture.svg` | Mistral 稠密块 vs Mixtral MoE 块；共享注意力、8 专家、top-2 |
| `images/fig02-routing.svg` | 8 个 logits → Top-2 → 仅对 2 个 logits 做 softmax → 加权求和 |
| `images/fig03-parameter-ledger.svg` | 47B 总参数 / 13B 激活参数的手算构成 |
| `images/fig04-results.svg` | Table 2：Mixtral vs Llama 2 70B 的 8 个代表基准与差值 |
| `images/fig05-routing-analysis.svg` | Table 5 相邻 token 重复率；语法/位置局部性示意 |
| `images/fig06-lineage.svg` | Adaptive Mixtures → GShard → Switch → GLaM → Mixtral → DeepSeek/OLMoE |
| `images/*.png` | 6 张 2x PNG，宽 1500 |
| `make_diagrams.py` | 生成 6 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/paper.pdf` | arXiv:2401.04088v1 原论文，供核对 |
| `source/paper.txt` | pdftotext 抽取的纯文本，供检索 |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、三个数字、五个口径 |
| 01 | MoE 背景；GShard / Switch / GLaM / ST-MoE 对照；开源生态中的位置 |
| 02 | 架构 Table 1；MoE 与 top-2 公式；softmax 只在 2 个 logits 上；系统与专家并行 |
| 03 | 47B / 13B 手算；8×7B 命名；四本账：容量 / 计算 / 显存 / 通信 |
| 04 | 论文披露的训练事实；未披露的清单；推理定性说法与部署生态 |
| 05 | 评测设置；Table 2 全 12 项；9 胜 3 负；Table 3 与 Table 2 口径差异 |
| 06 | 4 语言 12 格全胜；passkey 100% 与困惑度曲线；BBQ / BOLD 偏见数字 |
| 07 | SFT + DPO；MT-Bench 8.30；LMSys Arena Elo 1121；评测边界 |
| 08 | The Pile 8 个子集；领域专业化很弱；Table 5 重复率；语法与位置局部性 |
| 09 | 18 条边界：口径、训练空白、无消融、评测差异、路由相关性、开源边界 |
| 10 | MoE 谱系与后续：细粒度、共享专家、aux-loss-free、OLMoE 全开放 |
| 11 | 三句话结论 |
| 参考文献 | 22 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 47B / 13B | Abstract, §2.1 | 总参数 / 每 token 激活参数 |
| 8 / 2 | Table 1 | 每层专家数 / 每 token 选中专家数 |
| 32 / 4096 / 14336 | Table 1 | 层数 / 隐藏维 / 专家 FFN 中间维 |
| 32 / 8 / 128 | Table 1 | 查询头 / KV 头（GQA 4:1）/ 每头维度 |
| 32000 / 32768 | Table 1 | 词表大小 / 上下文长度 |
| 256 | 由 8 × 32 推出 | 全模型的 FFN 专家总数 |
| 约 176.2M | 由 3×4096×14336 推出 | 单个专家单层 SwiGLU 参数量（本文手算） |
| 约 45.1B / 1.34B / 0.13B | 本文手算 | 专家 / 注意力 / 词嵌入参数 |
| 约 11.3B / 12.8B | 本文手算 | 每 token 激活专家 / 激活合计（论文记 13B） |
| 13 / 47 ≈ 28% | 本文手算 | 激活参数占比 |
| 约 94GB | 本文估算 | 47B fp16 权重（不含 KV cache 与激活） |
| 5× / 5.4× | Abstract / Table 2 | 相对 Llama 2 70B 的激活参数倍差（13 vs 70） |
| 9 / 3 | Table 2 | 12 项中胜 / 负 Llama 2 70B 的项数 |
| +10.9 / +10.9 / +14.6 / +4.8 | Table 2 | HumanEval / MBPP / MATH / GSM8K 差值 |
| −1.0 / −3.2 / −1.5 | Table 2 | HellaSwag / WinoGrande / TriviaQA 差值 |
| 74.4% / 58.4% | Table 2 / Table 3 | GSM8K：8-shot maj@8 vs 5-shot |
| 12 / 12 | Table 4 | 4 语言 × 3 基准全部超过 Llama 2 70B |
| 100% | Figure 4 | passkey 检索准确率（与长度、位置无关） |
| 56.0% / 51.5% | Table 5 | BBQ 准确率：Mixtral / Llama 2 70B（基座模型） |
| 8.30 / 8.32 / 6.86 | Table 3 | MT-Bench：Mixtral / GPT-3.5 / Llama 2 70B |
| 1121 / 1117 | Figure 6 | Arena Elo：Mixtral / GPT-3.5 最好版本（2023-12-22） |
| 12.5% / 46.4% | Table 5 | 随机重复基线：第一选择 / 第一或第二选择 |
| 14.1% / 26.4% / 22.7% | 由 Table 5 求均值 | 层 0/15/31 第一选择重复率（8 域平均） |
| 48.0% / 63.7% / 50.9% | 由 Table 5 求均值 | 层 0/15/31 第一或第二选择重复率（8 域平均） |
| 1.7–2.2× | 细粒度 MoE 论文 | G=1（Mixtral 式粗粒度）相对最优粒度的 FLOPs 代价 |

口径提醒：

- 47B 是总参数、13B 是每 token 激活；显存按 47B 算，计算按 13B 算；
- 8×7B 不是 56B；专家是 FFN 子块，不是 7B 模型；
- “追平 Llama 2 70B”是 12 项中的 9 项，不是全部；
- Table 2 的 GSM8K 74.4% 是 8-shot maj@8，Table 3 的 58.4% 是 5-shot；
- 45.1B、1.34B、11.3B、12.8B、94GB 是本文按 Table 1 手算/估算，论文只报 47B 与 13B；
- 路由分析是 The Pile 验证集上的推理期相关性观察，层 0/15/31，不是训练负载证据；
- 图 1–6 按论文文字与表格重绘；Figure 7/8 为定性示意，曲线为示意图，不是原始数据点。

## 构建命令

```bash
cd paper_read/mixtral-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题不插入 `<br>`，窄屏由微信自动换行；
- 375px 与 430px 视口下 6 张图 `naturalWidth=1500`；
- 9 张表全部 ≤ 3 列，无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 代码块 4 个，最大显示宽度 46；
- 文末 `## 参考文献` 共 22 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,122 汉字 / 9 表 / 4 代码块 / 6 图 / 22 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：6 张，宽 1500
fig01 1500×1260；fig02 1500×1200；fig03 1500×1240
fig04 1500×1180；fig05 1500×1220；fig06 1500×1160
```

## 发布方式

1. 用浏览器打开 `mixtral-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 6 张 PNG；
4. 手机预览，确认表格和代码块没有横向滚动。

## 版本

- 论文：Mixtral of Experts，Mistral AI，arXiv:2401.04088v1，2024 年 1 月 8 日
- 文章：2026-12-15
