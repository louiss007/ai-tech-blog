# 注意力机制详解 — 公众号连载版

本目录是《注意力机制详解：从 Seq2Seq Attention 到 Transformer 与大模型高效注意力》的公众号适配版，共六篇连载，附可直接粘贴的内联样式 HTML 和 12 张配图。

原始技术长文见 `../注意力机制详解.md`，约 2.7 万汉字；公众号版压缩改写为约 7600 汉字，拆成六篇。

设计目标是手机阅读：

- 表格不超过 3 列；
- 公式用等宽文本块，不依赖 LaTeX 渲染；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式。

## 文件说明

| 文件 | 内容 | 正文约 |
|---|---|---|
| `part1.md` / `part1.html` | RNN 的局限、Seq2Seq 信息瓶颈、注意力直觉、Q/K/V 与三 token 例子 | 1230 字，1 表，2 图，7 文献 |
| `part2.md` / `part2.html` | 四种注意力、Scaled Dot-Product、sqrt(d_k)、Padding/Causal Mask | 1130 字，2 表，2 图，8 文献 |
| `part3.md` / `part3.html` | 多头注意力、位置编码（RoPE/ALiBi 等）、Encoder/Decoder/Cross/Prefix-LM | 1360 字，2 表，2 图，8 文献 |
| `part4.md` / `part4.html` | 平方复杂度、Prefill/Decode、KV Cache 显存公式、MHA/MQA/GQA | 1130 字，2 表，3 图，7 文献 |
| `part5.md` / `part5.html` | 标准 Attention 的 IO 瓶颈、FlashAttention、稀疏/滑动窗口/线性注意力、长上下文工具箱 | 1420 字，1 表，2 图，11 文献 |
| `part6.md` / `part6.html` | 最小 PyTorch 代码、12 个工程坑、7 个误区、未来趋势与总结 | 1390 字，1 表，1 图，8 文献 |
| `images/fig01–12.svg/png` | 12 张配图的矢量源文件与 2x PNG | — |
| `make_diagrams.py` | 生成 12 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |

六篇正文合计约 7600 汉字、9 张表、36 段公式/代码、12 张配图、49 条参考文献（各篇独立列出，便于单篇发布）。

## 建议发布顺序

1. **第一篇**：注意力机制详解（一）：RNN 的瓶颈，和“查字典”式的 QKV
2. **第二篇**：注意力机制详解（二）：从 Seq2Seq Attention 到 Self-Attention
3. **第三篇**：注意力机制详解（三）：多头、位置编码与 Transformer 的三种注意力
4. **第四篇**：注意力机制详解（四）：长上下文为什么贵，KV Cache 怎么省
5. **第五篇**：注意力机制详解（五）：FlashAttention、稀疏注意力与长上下文工具箱
6. **第六篇**：注意力机制详解（六）：代码、工程避坑、误区与未来

封面文案可以参考：

- 第一篇：不是模型记不住，是它只能看一个向量
- 第二篇：QK^T 到底在算什么
- 第三篇：一个头不够，但没有位置它连语序都分不清
- 第四篇：长度翻 32 倍，注意力矩阵翻 1024 倍
- 第五篇：不改变公式，也能让长序列快很多
- 第六篇：能跑不等于算对

## 系列结构

- **第一篇**：从 RNN 的串行计算和 Seq2Seq 的固定向量瓶颈讲起，用“查字典”解释 Q/K/V，并给出三 token 的 softmax 小例子。
- **第二篇**：对比 Seq2Seq Attention、Self-Attention、Cross-Attention、Causal Self-Attention；拆解 Scaled Dot-Product Attention 的形状，推导 sqrt(d_k) 的方差原因，讲清 Padding Mask 和 Causal Mask。
- **第三篇**：多头注意力的动机、公式与形状变化；Sinusoidal、Learned Absolute、Relative Bias、RoPE、ALiBi 对比；Encoder、Decoder、Cross-Attention 和 Prefix-LM 的可见性差异。
- **第四篇**：O(L² d) 的时间/空间复杂度、Prefill 与 Decode 的瓶颈差异、KV Cache 的形状与显存公式、MHA/MQA/GQA 对比及 KV Cache 优化清单。
- **第五篇**：FlashAttention 的分块、online softmax 和重计算；滑动窗口、稀疏、线性注意力；RoPE scaling、Sliding Window、Attention Sink、RAG、Context Compression、Prefix Cache 的长上下文组合。
- **第六篇**：核心注意力与多头形状变换的最小代码、12 个高频工程坑、7 个常见误区、未来趋势与全系列总结。

## 配图清单

| 图 | 文件 | 放置位置 | 内容 |
|---|---|---|---|
| 图 1 | `images/fig01.png` | 第一篇 §02 | Seq2Seq 固定向量瓶颈 |
| 图 2 | `images/fig02.png` | 第一篇 §04 | Query/Key/Value 的检索流程 |
| 图 3 | `images/fig03.png` | 第二篇 §01 | 四种注意力模式 |
| 图 4 | `images/fig04.png` | 第二篇 §04 | Causal Mask 下三角与 Mask 实现顺序 |
| 图 5 | `images/fig05.png` | 第三篇 §01 | 多头注意力流程 |
| 图 6 | `images/fig06.png` | 第三篇 §04 | RoPE 旋转与相对位置 |
| 图 7 | `images/fig07.png` | 第四篇 §01 | 长度与注意力矩阵的平方增长 |
| 图 8 | `images/fig08.png` | 第四篇 §03 | KV Cache 的 Prefill/Decode |
| 图 9 | `images/fig09.png` | 第四篇 §05 | MHA/MQA/GQA 的 KV 头共享 |
| 图 10 | `images/fig10.png` | 第五篇 §02 | FlashAttention 分块与 online softmax |
| 图 11 | `images/fig11.png` | 第五篇 §05 | 长上下文注意力工具箱 |
| 图 12 | `images/fig12.png` | 第六篇 §04 | 注意力机制演进路线 |

PNG 是 2x 渲染产物，宽 1500px，手机上显示约 390px。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **公式用 text 代码块**：避免 LaTeX 在公众号编辑器中丢失或变形。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **配图使用本地相对路径**：Markdown 中写 `images/figNN.png`；粘贴到公众号后，如果图片没有自动带入，需要手动上传 PNG。
- **标题保持单行**：`#` 标题写成一个逻辑行，不加 `<br>` 或 `{{br}}`，让公众号按宽度自动换行。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下对应的 PNG；
5. 检查标题层级、表格、代码块和图片；
6. 手机预览，确认没有横向滚动。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。公式块和代码块可能需要手动调整样式。

## 重新构建

修改 `partX.md` 后运行：

```bash
cd wechat-series

# 1. 生成 12 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# 2. SVG → 2x PNG
python3 render_diagrams.py

# 3. Markdown → HTML
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

构建器只支持有限 Markdown：标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线。不支持嵌套列表、LaTeX 和原始 HTML。

## 发布前检查

- 每篇 1 个一级标题，章节用 `## 01 | …` 编号；
- 表格不超过 3 列，手机 430px 宽度下无溢出；
- 每篇 1–3 张图，PNG 的 `naturalWidth` 为 1500；
- 公式/代码块行宽 ≤ 50 个 ASCII 字符；
- 无外链、无 LaTeX 公式、无 `<style>`、无 class；
- 参考文献编号连续，条目真实，各篇独立列出；
- 标题单行，无 `<br>`；
- 手机预览完整读完，确认段落节奏。
