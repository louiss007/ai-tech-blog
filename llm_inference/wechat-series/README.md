# 模型推理与推理加速 — 公众号连载版

本目录是《模型推理与推理加速技术详解：从 Transformer 解码到高性能大模型服务》的公众号适配版，共十篇连载（七篇原理 + 三篇实战），附可直接粘贴的 HTML。

原始技术长文见 `../模型推理与推理加速技术详解.md`，约 2.3 万汉字；原理篇压缩为约 1.2 万汉字，实战篇约 0.44 万汉字，合计约 1.64 万。实战篇基于 `../大模型推理框架实战对比.md` 和 `../framework-benchmark/` 的实测数据改写。

设计目标是手机阅读：

- 表格不超过 3 列；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落短，避免文字墙；
- 不放外链；
- HTML 全部使用内联样式；
- 不使用宽幅 ASCII 架构图，改用分点描述。

## 文件说明

| 文件 | 内容 | 正文约 |
| --- | --- | --- |
| `part1.md` / `part1.html` | 为什么推理又贵又慢：成本、体验、四组矛盾 | 约 1800 字，3 表，2 图 |
| `part2.md` / `part2.html` | 一次推理的完整流程：Token 到采样，Prefill 与 Decode | 约 1800 字，2 表，2 图 |
| `part3.md` / `part3.html` | KV Cache：公式、70B 算例、四个瓶颈、六类优化 | 约 1500 字，1 表，2 图 |
| `part4.md` / `part4.html` | 五层瓶颈与端到端延迟拆解、症状对照表 | 约 1600 字，1 表，2 图 |
| `part5.md` / `part5.html` | 加速技术全景、量化、FlashAttention | 约 1700 字，4 表，2 图 |
| `part6.md` / `part6.html` | 连续批处理、分页 KV、投机解码、并行与伪代码 | 约 1800 字，2 表，2 图 |
| `part7.md` / `part7.html` | 服务架构、监控、优化方法论、误区与落地建议 | 约 1900 字，2 表，2 图 |
| `part8.md` / `part8.html` | 实战：五个推理栈、实验口径、单请求对比 | 约 1400 字，2 表，1 图 |
| `part9.md` / `part9.html` | 实战：并发、SLO、长上下文、前缀复用、输出一致性 | 约 1500 字，5 表，2 图 |
| `part10.md` / `part10.html` | 实战：llama.cpp、原生 PyTorch、部署成本与选型 | 约 1450 字，2 表，2 图 |
| `images/fig01–14.svg` + `images/fig01–19.png` | 14 张 SVG 源文件 + 19 张 2x PNG | — |
| `make_diagrams.py` | 生成 14 张 SVG 配图 | — |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） | — |
| `build_wechat.py` | Markdown → 内联样式 HTML | — |
| `make_bench_charts.py` | 生成 fig15–19 实战对比图 | — |

十篇正文合计约 1.64 万汉字、23 张表、19 张配图、18 段代码/公式块。

## 配图清单

| 图 | 文件 | 放置位置 |
| --- | --- | --- |
| 图 1 | `images/fig01-cost-amplifiers.png` | 第一篇 §01 成本放大器 |
| 图 2 | `images/fig02-latency-perception.png` | 第一篇 §02 三段延迟 |
| 图 3 | `images/fig03-inference-pipeline.png` | 第二篇 §03 Transformer Block 后 |
| 图 4 | `images/fig04-prefill-decode.png` | 第二篇 §06 Prefill 与 Decode |
| 图 5 | `images/fig05-kv-growth.png` | 第三篇 §03 70B 算例 |
| 图 6 | `images/fig06-kv-optimizations.png` | 第三篇 §05 优化手段 |
| 图 7 | `images/fig07-latency-breakdown.png` | 第四篇 §06 延迟拆解 |
| 图 8 | `images/fig08-five-bottlenecks.png` | 第四篇 §07 症状对照表后 |
| 图 9 | `images/fig09-precision-spectrum.png` | 第五篇 §04 精度格式 |
| 图 10 | `images/fig10-flashattention.png` | 第五篇 §09 FlashAttention |
| 图 11 | `images/fig11-continuous-batching.png` | 第六篇 §03 连续批处理 |
| 图 12 | `images/fig12-paged-attention.png` | 第六篇 §05 PagedAttention |
| 图 13 | `images/fig13-serving-architecture.png` | 第七篇 §01 九个模块 |
| 图 14 | `images/fig14-optimization-loop.png` | 第七篇 §04 优化闭环 |
| 图 15 | `images/fig15-five-stacks.png` | 第八篇 §02 单请求对比 |
| 图 16 | `images/fig16-throughput.png` | 第九篇 §01 并发吞吐 |
| 图 17 | `images/fig17-ttft.png` | 第九篇 §02 交互式 SLO |
| 图 18 | `images/fig18-long-context.png` | 第十篇 §01 长上下文 |
| 图 19 | `images/fig19-prefix-cache.png` | 第十篇 §01 前缀复用 |

fig01–14 的 PNG 是 750px 画布的 2x 渲染产物；fig15–19 由 `make_bench_charts.py` 直接生成 1500px 宽 PNG。正文中的图注使用纯斜体段落，构建后会渲染成居中小字。

## 建议发布顺序

1. **第一篇**：模型推理与推理加速（一）：为什么大模型推理又贵又慢？
2. **第二篇**：模型推理与推理加速（二）：一次大模型推理，到底发生了什么？
3. **第三篇**：模型推理与推理加速（三）：KV Cache，大模型推理的显存黑洞
4. **第四篇**：模型推理与推理加速（四）：推理慢在哪？五层瓶颈与一张排查表
5. **第五篇**：模型推理与推理加速（五）：加速技术全景，从量化到 FlashAttention
6. **第六篇**：模型推理与推理加速（六）：高吞吐服务，连续批处理、分页 KV 与投机解码
7. **第七篇**：模型推理与推理加速（七）：服务架构、监控与落地建议
8. **第八篇**：模型推理与推理加速（八）：五个推理栈，同一张卷子
9. **第九篇**：模型推理与推理加速（九）：并发、长上下文与前缀，差距在哪
10. **第十篇**：模型推理与推理加速（十）：llama.cpp、原生 PyTorch 与选型

封面文案可以参考：

- 第一篇：Demo 很便宜，上线为什么烧钱
- 第二篇：100 个 Token，为什么要算 100 次
- 第三篇：权重装得下，服务不一定跑得起来
- 第四篇：不要问为什么慢，要问慢在哪一段
- 第五篇：量化省带宽，FlashAttention 省 IO
- 第六篇：模型不变，吞吐为什么差几倍
- 第七篇：先建基准，再谈优化
- 第八篇：单请求打平，32 并发才见真章
- 第九篇：900 tok/s 的峰值，为什么不能用在 1 秒首字
- 第十篇：不用框架也能跑，但代价在并发

## 系列结构

- **第一篇**：从企业知识库案例讲推理成本和延迟，给出五目标、四矛盾和训练/推理对比。
- **第二篇**：拆 Tokenization、Embedding、Block、Logits、采样和自回归，讲清 Prefill/Decode 与五个延迟指标。
- **第三篇**：KV Cache 的存在理由、容量公式、70B 算例、并发上限、四个瓶颈和六类优化。
- **第四篇**：计算、显存容量、显存带宽、调度、服务五层瓶颈，附端到端拆解和症状对照表。
- **第五篇**：技术全景表、量化对象与精度、PTQ/QAT、常见方法、评估清单、FlashAttention 原理与边界。
- **第六篇**：静态/动态/连续批处理、分块 Prefill、PagedAttention、投机解码、并行策略和调度伪代码。
- **第七篇**：九模块架构、请求路径、监控指标、五步优化法、六个误区、趋势和十二条落地建议。
- **第八篇**：五个栈（vLLM/SGLang/TensorRT-LLM/llama.cpp/原生 PyTorch）的实验口径和单请求结果。
- **第九篇**：并发吞吐、交互式 SLO、长上下文、前缀复用和输出一致性。
- **第十篇**：llama.cpp 与原生 PyTorch 的代价、部署成本、选型顺序和总结。

## 排版约束

- **表格最多 3 列**：4 列在手机上会挤。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2 到 5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **HTML 必须内联样式**：不要加 `<style>` 或 class。
- **系列标题保持单行**：不要在标题里加 `<br>`，让公众号编辑器按宽度自动换行。

配图使用本地相对路径：Markdown 中写 `images/figNN-xxx.png`；粘贴到公众号后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。

fig01–14 是 750px 画布的 2x PNG；fig15–19 是 1500px 宽的对比图。正文中的关键文字不小于 11px，手机上显示约 390px。

## 如何粘贴到公众号

**方法 A（推荐）**

1. 用浏览器打开 `partX.html`；
2. `Cmd+A` / `Ctrl+A` 全选，复制；
3. 粘贴到公众号编辑器；
4. 如果图片没有自动带入，手动上传 `images/` 下的 PNG；
5. 检查标题层级、表格、代码块和图片；
6. 手机预览，确认没有横向滚动。

**方法 B**

直接把 `partX.md` 的内容粘贴到支持 Markdown 的编辑器，再导出 HTML。表格和代码块可能需要手动调整样式。

## 重新构建

修改 `partX.md` 后运行：

```bash
cd wechat-series

# 1. 生成 fig15–19（实战篇，数据来自 ../framework-benchmark/results）
python3 make_bench_charts.py

# 2. 生成 14 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# 3. SVG → 2x PNG
python3 render_diagrams.py

# 4. Markdown → HTML
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）、`matplotlib`。

构建器只支持有限 Markdown：标题、段落、加粗、斜体、行内代码、无序/有序列表、表格、代码块、引用、图片、分隔线。不支持嵌套列表和原始 HTML。

## 发布前检查

- 每篇 1 个一级标题，章节用 `## 01 | …` 编号；
- 表格不超过 3 列，手机 430px 宽度下无溢出；
- 代码块单行不超过 50 个 ASCII 字符；
- 标题单行，无 `<br>`；
- 每篇 2 张配图，图注在图片下方单独成段；
- 图片为 750px 画布 2x PNG，无横向文字溢出；
- 文末有“下一篇”或收束语；
- 每篇都有独立的“参考文献”小节；
- 全文无外链、无营销表述。
