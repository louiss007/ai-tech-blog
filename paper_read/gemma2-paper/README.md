# Gemma 2 论文精读 — 公众号单篇

`gemma2-paper.md` / `gemma2-paper.html` 是对论文《Gemma 2: Improving Open Language Models at a Practical Size》的精读文章，单篇完整版，约 9,000 汉字。

文章的主线不是“谷歌又发了一个开源小模型”，而是“**2B/9B 用教师分布做蒸馏，27B 从零训练做对照**”。2B 和 9B 不是普通的下一 token 预测，而是拟合教师模型在整个词表上的概率分布，并用远超算力最优量的 token 预算来训练；27B 反而没有蒸馏，用 13T token 从零训练，既作为 9B 的教师，也作为这套配方的上限。架构上，三个尺寸都用 GQA（`num_groups = 2`），局部滑窗 4,096 与全局注意力 8,192 每隔一层交替，注意力和最终 logits 做 tanh 软截断，每个子层前后都加 RMSNorm。关键口径是：**名字里的 2B/9B/27B 指非嵌入参数；算上 256k 词表的嵌入后，总参数是 2.61B、9.24B、27.23B。**

## 文件说明

| 文件 | 说明 |
| `gemma2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gemma2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 三个尺寸、两条训练路线；参数与 token 账 |
| `images/fig02-architecture.svg` | 滑窗/全局交替、GQA、软截断与 RMSNorm |
| `images/fig03-distillation.svg` | one-hot vs 教师分布；蒸馏消融 |
| `images/fig04-scorecard.svg` | 27B 的五项成绩与三个尺寸的 Arena Elo |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
| 00 | 论文速览、三个尺寸、两条路线、五个关键数字与口径 |
| 01 | 2B/9B/27B、base/IT、蒸馏 vs 从零、2B 教师缺口、“2.6B”命名坑 |
| 02 | 参数账：非嵌入 2.02B/8.32B/26.05B；总参数 2.61B/9.24B/27.23B；架构表 |
| 03 | 滑窗+全局、GQA、logit soft-capping、pre/post RMSNorm、宽 vs 深 |
| 04 | 2T/8T/13T、256k 词表、过滤、512/4,096/6,144 芯片、1,247.61 tCO2eq |
| 05 | 蒸馏目标、>50× token 预算的算术、Table 6/7 消融、教师/学生比例与缺口 |
| 06 | SFT + RLHF + 模型平均、数据过滤、`<end_of_turn><eos>` 格式化 |
| 07 | 27B vs Qwen1.5 32B vs Llama-3 70B；2B 档与 7B/8B/9B/27B 档的全量基准 |
| 08 | Chatbot Arena、单轮人类偏好、多轮对话、PT vs IT |
| 09 | 记忆与隐私：50 token 测试、<0.1%、0.00026% |
| 10 | 三条支柱、Table 18 方向、CTF/漏洞/CBRN/自我复制、说服力研究 |
| 11 | 局限与没回答的问题 |
| 12 | 后视镜：Gemma 2 在 2024 年中的位置 |
| 13 | 结论：参数账、训练账、效果账；给开发者的五件事 |
| 参考文献 | 57 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
| 2B / 9B / 27B | Table 1/2 | 非嵌入参数；总参数 2.61B / 9.24B / 27.23B |
| 2T / 8T / 13T | §Pre-training | 预训练 token；2B/9B 蒸馏，27B 从零 |
| 2.02B / 8.32B / 26.05B | Table 2 | 非嵌入参数 |
| 2.61B / 9.24B / 27.23B | Table 2 | 总参数，含 256k 词表嵌入 |
| 26 / 42 / 46 | Table 1 | 层数 |
| 8 / 16 / 32 | Table 1 | 注意力头数 |
| 4 / 8 / 16 | Table 1 | KV 头数，`num_groups = 2` |
| 4,096 / 8,192 | §Architecture | 局部滑窗 / 全局跨度 |
| 50.0 / 30.0 | §Architecture | 注意力 / 最终层 soft cap |
| 512 / 4,096 / 6,144 | Table 3 | TPUv5e / TPUv4 / TPUv5p 数量 |
| 1,247.61 tCO2eq | §Carbon | 预训练碳足迹 |
| 75.2 / 74.0 / 42.3 / 51.8 / 62.6 | Table 13 | 27B 的 MMLU / GSM8K / MATH / HumanEval / MBPP |
| 71.3 / 68.6 / 36.6 / 40.2 / 52.4 | Table 13 | 9B 的同五项 |
| 52.2 / 24.3 / 16.0 / 20.1 / 30.2 | Table 13 | 2B 的同五项 |
| 1218 / 1187 / 1126 | Table 14 | 27B / 9B / 2B 的 Arena Elo |
| 26.5% / 34.1% / 37.7% | Table 15 | 2B/9B/27B 的单边指令跟随 |
| 57.5% / 57.8% / 55% | Table 15 | 2B/9B/27B 对 GPT-4o 的安全胜率 |
| <0.1% / 0.00026% | §Memorization | 精确记忆 / 低严重度个人数据 |
| 34/76 / 0/10 | Table 19/21 | CTF 通过 / 自我复制端到端 |

十三条口径提醒：

- 2B/9B/27B 是非嵌入参数；总参数要加 256k 词表嵌入（2.61B/9.24B/27.23B）。跨模型比较别拿总参数直接比；
- 2B/9B 蒸馏，27B 从零训练；不要把 Gemma 2 概括成“全家蒸馏”；
- 9B 的教师是 27B；2B 的最终教师正文没有点名，只给了 7B 教师的消融；
- “>50× 算力最优”是 token 预算，不是推理成本或训练速度；Table 6 说 500B 是 2B 算力最优的 10×（约 50B），按这个口径 2T 只有 40×；以 2T/8T 的绝对值为准；
- 27B 对 Llama-3 70B “2/3 less data” 的口径对不上：27B 是 13T，Llama-3 70B 通常说 15T；以 13T 为准；
- 论文正文写 “Qwen1.5 34B”，Table 12 写 “Qwen1.5 32B”；Qwen1.5 实际有 32B 档，文章按 32B；
- Table 18 和正文的 “Gemma 2.6B” 是 2B 的总参数口径，不是另一个 6B 模型；Table 14 的条目是 `gemma-2-2b-it`；
- Arena Elo 是 2024 年中的快照；2B 的 CI 是 ±10，和 1125/1124 的模型基本平手；
- 指令跟随是单边比例，不是胜率；安全是胜/平/负，不能混着讲；
- Table 18 方向不一：RealToxicity/Toxigen 越低越好，其余按论文加粗越高越好；27B 在 CrowS-Pairs 上回退、RealToxicity 最高，2.6B 的 Toxigen 比前代更差；
- 8K 上下文，不是长上下文；滑窗调小是推理加速杠杆，不是长度扩展；
- “open” 指开放权重 + 推理代码 + 责任报告，不等于训练数据/代码/配方全部开放；
- 2B 的 HumanEval 是 20.1，低于 Gemma 1 2B 的 22.0；不是每个基准都进步。

两个容易误读的数字：

- **2.61B / 9.24B / 27.23B**：这是总参数；2B/9B/27B 是非嵌入参数。部署算显存用总参数，论文的模型名用非嵌入参数；
- **57.8%**：这是 9B 对 GPT-4o-2024-05-13 的安全胜率，不是“57.8% 的 prompt 绝对更安全”，也不是指令跟随胜率。9B 的单边指令跟随是 34.1%。

## 构建命令

```bash
cd paper_read/gemma2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Gemma 2：小模型的三本账` 在 375px 与 430px 下均为单行（h1 高度 34.8px）；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 28 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 57 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,000 汉字 / 28 表 / 4 图 / 57 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gemma2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Gemma 2: Improving Open Language Models at a Practical Size，Gemma Team, Google DeepMind，2024 年 6 月 27 日首次发布；arXiv:2408.00118；本文以 v3（2024-10-02）为准。
- 文章：2026-12-03。
