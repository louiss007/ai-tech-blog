# 模型推理与推理加速 — 项目交接

> **交接日期**：2026-11-28
> **当前状态**：技术长文、公众号十篇连载（七篇原理 + 三篇实战）、19 张配图、十篇 HTML 均已完成；待终审、封面设计、真实公众号粘贴测试和 Git 提交
> **适用对象**：内容维护者、发布运营、接手的工程师

## 1. 项目一句话

一个面向有 LLM、后端服务、GPU 计算或系统优化基础的技术读者的中文技术博客，主题是 **《模型推理与推理加速技术详解：从 Transformer 解码到高性能大模型服务》**。

核心观点：

- 推理成本不是线性增长，而是“请求量 × 上下文长度 × Agent 调用次数”的乘积；
- Prefill 是计算密集的，Decode 是显存带宽密集的，两者的优化手段完全不同；
- KV Cache 决定最大并发、长上下文能力和单位成本，是 LLM 推理的核心约束；
- 量化、FlashAttention、PagedAttention、Continuous Batching、Speculative Decoding 分别解决不同层面的问题，不能互相替代；
- 生产环境的优化目标是“在给定 SLO 下满足体验的每 Token 成本”，而不是单一 benchmark 的峰值。

项目有三条交付线：

1. **技术长文**：19 章，约 2.31 万汉字，结构完整，适合博客站、知识库、内部培训；
2. **公众号连载**：10 篇（7 篇原理 + 3 篇实战），约 1.64 万汉字，移动端排版，带 19 张配图和每篇独立的参考文献；
3. **实战对比长文**：`大模型推理框架实战对比.md` + `framework-benchmark/`，5 个栈的实测数据、脚本和图表。

## 2. 交付物清单

| 文件 | 说明 | 规模 | 状态 |
| --- | --- | --- | --- |
| `模型推理与推理加速技术详解.md` | 技术长文，19 章 | 1896 行 / 23115 汉字 / 23 表 / 26 代码块 / 22 文献 | 完成，已提交（82c6d6f） |
| `wechat-series/part1.md` | 第一篇：为什么又贵又慢 | 1822 汉字 / 3 表 / 2 图 / 5 文献 | 完成 |
| `wechat-series/part2.md` | 第二篇：一次推理的流程 | 1862 汉字 / 2 表 / 2 图 / 7 文献 | 完成 |
| `wechat-series/part3.md` | 第三篇：KV Cache | 1471 汉字 / 1 表 / 2 图 / 7 文献 | 完成 |
| `wechat-series/part4.md` | 第四篇：五层瓶颈 | 1590 汉字 / 1 表 / 2 图 / 6 文献 | 完成 |
| `wechat-series/part5.md` | 第五篇：量化与 FlashAttention | 1686 汉字 / 4 表 / 2 图 / 9 文献 | 完成 |
| `wechat-series/part6.md` | 第六篇：调度与投机解码 | 1738 汉字 / 1 表 / 2 图 / 10 文献 | 完成 |
| `wechat-series/part7.md` | 第七篇：架构、监控与落地 | 1892 汉字 / 2 表 / 2 图 / 12 文献 | 完成 |
| `wechat-series/part8.md` | 第八篇：五个推理栈，单请求对比 | 1426 汉字 / 2 表 / 1 图 / 4 文献 | 完成 |
| `wechat-series/part9.md` | 第九篇：并发、长上下文、前缀复用 | 1488 汉字 / 5 表 / 2 图 / 4 文献 | 完成 |
| `wechat-series/part10.md` | 第十篇：llama.cpp、原生 PyTorch 与选型 | 1451 汉字 / 2 表 / 2 图 / 5 文献 | 完成 |
| `wechat-series/part1–10.html` | 内联样式 HTML，可直接粘贴 | 十篇 HTML | 完成，生成物 |
| `wechat-series/images/fig01–14.svg` | 14 张配图矢量源文件 | 每张约 3–8 KB | 完成 |
| `wechat-series/images/fig01–19.png` | 19 张配图 2x PNG | 1500px 宽 | 完成，生成物 |
| `wechat-series/build_wechat.py` | Markdown → 内联样式 HTML | — | 可用 |
| `wechat-series/make_diagrams.py` | 生成 14 张 SVG 配图 | — | 可用 |
| `wechat-series/make_bench_charts.py` | 生成 fig15–19 实战对比图 | — | 可用 |
| `wechat-series/render_diagrams.py` | SVG → 2x PNG（Playwright） | — | 可用 |
| `wechat-series/README.md` | 公众号发布说明、配图清单、构建方法 | — | 完成 |
| `HANDOFF.md` | 本文件，人类可读交接 | — | 完成 |
| `CLAUDE.md` | 后续 Claude Code 会话工作指南 | — | 完成 |
| `大模型推理框架实战对比.md` | 实战篇：5 个栈实测 | 738 行 / 6682 汉字 / 5 图 / 18 代码块 | 完成，未提交 |
| `framework-benchmark/` | 压测脚本、原始 JSON、图表 | 5 个栈 × 10 个测试点 | 完成，未提交 |

公众号十篇合计约 **16426 汉字**、**23 张表**、**18 段代码/公式块**、**19 张图**、**69 条文献**（各篇独立列出，存在少量重复）。

### 2.1 实战篇摘要

- 环境：2 × RTX 4090 24GB（无 NVLink），Qwen2.5-14B-Instruct BF16，TP=2，8K 上下文。
- 栈：vLLM 0.19.1 / SGLang 0.5.23 / TensorRT-LLM 1.2.1（PyTorch 后端）/ llama.cpp b9299（BF16 GGUF）/ 原生 PyTorch + Transformers。
- 关键结果：三引擎单请求约 56 tok/s，llama.cpp 31.9，原生 27.1；32 并发 915 / 906 / 876，llama.cpp 459；前缀命中 48–53ms（llama.cpp 63.5）；4K c4 TTFT 2157 / 2635 / 3495 / 2865ms。
- 工程结论：三个引擎在这套硬件上差距小于 5%；不用框架单请求只慢约 2×，但并发能力差很多；TensorRT-LLM 的主要代价在 MPI 启动链路；同模型不同引擎的贪心输出会分叉。
- 公众号改写：`wechat-series/part8.md`–`part10.md`；配图 `images/fig15–19.png`。
- 原始数据：`framework-benchmark/results/`；图表：`framework-benchmark/figures/`。

## 3. 内容结构

### 3.1 技术长文

`模型推理与推理加速技术详解.md` 是项目的原始深度版，覆盖：

| 章节 | 核心内容 |
| --- | --- |
| 一、引言 | 推理成本、用户体验、五个目标、四组矛盾、企业知识库案例 |
| 二、基本概念 | 推理定义、常见任务、训练与推理对比、在线与离线 |
| 三、推理流程 | Tokenization、Embedding、Transformer Block、Logits、采样、自回归 |
| 四、Prefill 与 Decode | 两阶段特征、性能差异、TTFT/TPOT/ITL/E2E/吞吐/goodput |
| 五、KV Cache | 存在理由、容量公式、70B 算例、四个瓶颈、十类优化 |
| 六、瓶颈分析 | 计算、显存、带宽、调度、服务五层；延迟拆解与排查表 |
| 七、技术全景 | 七类技术的核心思想、目标、阶段、优点、局限 |
| 八、量化 | 对象、精度格式、PTQ/QAT、GPTQ/AWQ/SmoothQuant、评估 |
| 九、FlashAttention | 标准注意力问题、分块与在线 softmax、适用场景与边界 |
| 十、调度与分页 | 静态 batch、Dynamic/Continuous Batching、Chunked Prefill、PagedAttention |
| 十一、投机解码 | 草稿与验证、接受率、加速比、Medusa/EAGLE、局限 |
| 十二、并行策略 | TP/PP/DP/EP/SP、通信成本、在线推理选型 |
| 十三、服务架构 | 九模块、请求生命周期、部署拓扑、多租户隔离 |
| 十四、监控指标 | 用户体验、吞吐、资源、成本、稳定性五组指标 |
| 十五、优化方法论 | 定目标、建基准、拆瓶颈、选策略、回归验证 |
| 十六、伪代码 | 简化 Continuous Batching 调度器与关键逻辑 |
| 十七、常见误区 | 12 个误区：为什么常见、后果、正确做法 |
| 十八、未来趋势 | 注意力、KV、低精度、投机、路由、MoE、Agent 等 12 个方向 |
| 十九、总结 | 6 个结论、15 条工程落地建议、22 条参考文献 |

长文适合作为完整参考，不参与公众号构建。

### 3.2 公众号十篇连载

| 篇目 | 标题 | 覆盖内容 | 配图 | 文献 |
| --- | --- | --- | --- | --- |
| 第一篇 | 模型推理与推理加速（一）：为什么大模型推理又贵又慢？ | 成本放大器、三段延迟、五个目标、四组矛盾、训练与推理对比、在线与离线 | 图 1–2 | 5 |
| 第二篇 | 模型推理与推理加速（二）：一次大模型推理，到底发生了什么？ | Tokenization、Embedding、Block、Logits、采样、自回归、Prefill/Decode、五个指标 | 图 3–4 | 7 |
| 第三篇 | 模型推理与推理加速（三）：KV Cache，大模型推理的显存黑洞 | 存在理由、容量公式、70B 算例、并发上限、四个瓶颈、六类优化、三个误判 | 图 5–6 | 7 |
| 第四篇 | 模型推理与推理加速（四）：推理慢在哪？五层瓶颈与一张排查表 | 计算、容量、带宽、调度、服务五层；延迟拆解；症状对照；排查顺序 | 图 7–8 | 6 |
| 第五篇 | 模型推理与推理加速（五）：加速技术全景，从量化到 FlashAttention | 分类表、量化对象与精度、PTQ/QAT、常见方法、评估、FlashAttention | 图 9–10 | 9 |
| 第六篇 | 模型推理与推理加速（六）：高吞吐服务，连续批处理、分页 KV 与投机解码 | 静态/动态/连续批处理、分块 Prefill、PagedAttention、投机解码、并行、伪代码 | 图 11–12 | 10 |
| 第七篇 | 模型推理与推理加速（七）：服务架构、监控与落地建议 | 九模块架构、请求路径、监控指标、五步优化法、六个误区、趋势、12 条建议 | 图 13–14 | 12 |
| 第八篇 | 模型推理与推理加速（八）：五个推理栈，同一张卷子 | 五个栈、实验口径、单请求对比、指标读法 | 图 15 | 4 |
| 第九篇 | 模型推理与推理加速（九）：并发、长上下文与前缀，差距在哪 | 并发吞吐、交互式 SLO、长上下文、前缀复用、输出一致性 | 图 16–17 | 4 |
| 第十篇 | 模型推理与推理加速（十）：llama.cpp、原生 PyTorch 与选型 | llama.cpp、原生 PyTorch、部署成本、选型顺序与总结 | 图 18–19 | 5 |

公众号版是对长文的压缩改写，不是逐段搬运。前七篇讲原理，后三篇讲实战；每篇独立成文，结尾有连载承接。

## 4. 公众号适配方式

原长文约 2.31 万汉字，单篇公众号会过长，因此原理篇拆成 7 篇，每篇约 1470–1890 汉字；实战篇拆成 3 篇，每篇约 1400–1500 汉字。

已做的移动端适配：

- 表格最多 3 列，单元格文字尽量短；
- 代码行宽控制在 50 个 ASCII 字符以内；
- 段落控制在 2–5 行，避免文字墙；
- 原理篇每篇 2 张配图，共 14 张；实战篇 1–2 张，共 5 张；
- 删除宽幅 ASCII 架构图，改为分点描述；
- 长伪代码压缩到约 30 行；
- 无外链、无 `<style>`、无 class；
- HTML 全部内联样式，可直接粘贴；
- 430px 手机视口下，表格、代码块、图片均无横向溢出。

**取舍说明**：原理篇比长文少了约 1.1 万汉字，主要删去重复解释、完整技术全景表的部分行、并行策略的详细推导和长伪代码；实战篇则把对比文章压缩成三篇，保留关键数字和结论。核心公式、算例、排查表和落地建议全部保留。

## 5. 配图清单

| 图 | 文件 | 放置位置 | 内容 | PNG 尺寸 |
| --- | --- | --- | --- | --- |
| 图 1 | `images/fig01-cost-amplifiers.png` | 第一篇 §01 | 请求量、上下文、Agent 调用相乘 | 1500×820 |
| 图 2 | `images/fig02-latency-perception.png` | 第一篇 §02 | TTFT、TPOT、P99 三段延迟 | 1500×820 |
| 图 3 | `images/fig03-inference-pipeline.png` | 第二篇 §03 | 一次推理的流水线与自回归循环 | 1500×1000 |
| 图 4 | `images/fig04-prefill-decode.png` | 第二篇 §06 | Prefill 并行 vs Decode 串行 | 1500×860 |
| 图 5 | `images/fig05-kv-growth.png` | 第三篇 §03 | KV Cache 随上下文和并发增长 | 1500×880 |
| 图 6 | `images/fig06-kv-optimizations.png` | 第三篇 §05 | KV 优化的四个方向 | 1500×920 |
| 图 7 | `images/fig07-latency-breakdown.png` | 第四篇 §06 | 3.2 秒请求的延迟拆解 | 1500×780 |
| 图 8 | `images/fig08-five-bottlenecks.png` | 第四篇 §07 | 五层瓶颈排查顺序 | 1500×900 |
| 图 9 | `images/fig09-precision-spectrum.png` | 第五篇 §04 | FP32 到 INT4 的精度光谱 | 1500×760 |
| 图 10 | `images/fig10-flashattention.png` | 第五篇 §09 | FlashAttention 分块与在线 softmax | 1500×860 |
| 图 11 | `images/fig11-continuous-batching.png` | 第六篇 §03 | 静态 batch vs 连续批处理 | 1500×1040 |
| 图 12 | `images/fig12-paged-attention.png` | 第六篇 §05 | PagedAttention 块表与共享前缀 | 1500×860 |
| 图 13 | `images/fig13-serving-architecture.png` | 第七篇 §01 | 推理服务九模块架构 | 1500×1000 |
| 图 14 | `images/fig14-optimization-loop.png` | 第七篇 §04 | 优化五步闭环 | 1500×800 |
| 图 15 | `images/fig15-five-stacks.png` | 第八篇 §02 | 五种栈单请求对比 | 1500×1839 |
| 图 16 | `images/fig16-throughput.png` | 第九篇 §01 | 输出吞吐随并发变化 | 1500×1000 |
| 图 17 | `images/fig17-ttft.png` | 第九篇 §02 | TTFT 随并发变化 | 1500×1000 |
| 图 18 | `images/fig18-long-context.png` | 第十篇 §01 | 长上下文 TTFT | 1500×1000 |
| 图 19 | `images/fig19-prefix-cache.png` | 第十篇 §01 | 前缀缓存冷/热 TTFT | 1500×1060 |

fig01–14 的 PNG 是 750px 画布的 2x 渲染产物，手机上显示约 390px；fig15–19 由 `make_bench_charts.py` 直接生成 1500px 宽 PNG。正文图注使用纯斜体段落，构建后渲染成居中小字。

**已知取舍**：图内正文最小 11px，在 390px 宽度下适合配合正文阅读或点击放大；如果后续反馈阅读困难，应减少图内文字、增大字号，而不是继续加内容。

## 6. 参考文献

- 长文：22 条，位于文末。
- 公众号：5 / 7 / 7 / 6 / 9 / 10 / 12 / 4 / 4 / 5，共 69 条，各篇独立，少量重复。
- 只写真实存在的论文、会议或预印本；预印本保留 arXiv 编号。
- 公众号版不加外链，只保留作者、标题、会议/期刊或 arXiv 编号。
- 投稿前建议对 arXiv 编号和会议年份做一次抽查，尤其是 KVQuant、H2O、StreamingLLM、Medusa、EAGLE、Mooncake 等条目。

## 7. 构建与验证

### 7.1 重新生成公众号 HTML

```bash
cd wechat-series
python3 build_wechat.py
```

依赖：`pygments`。

### 7.2 重新生成配图

```bash
cd wechat-series

# 生成 14 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`playwright`（Chromium）。如果只手动改某一两张 SVG，不要运行 `make_diagrams.py`，否则会被覆盖。

### 7.3 430px 手机检查

```bash
cd wechat-series
python3 - <<'PY'
from pathlib import Path
from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    b = p.chromium.launch()
    page = b.new_page(viewport={"width": 430, "height": 900})
    for f in sorted(Path(".").glob("part*.html")):
        page.goto(f.resolve().as_uri())
        page.wait_for_timeout(150)
        info = page.evaluate("""() => ({
          images: [...document.querySelectorAll('img')].map(i => i.naturalWidth),
          tables: document.querySelectorAll('table').length,
          tableOverflow: [...document.querySelectorAll('table')]
            .filter(t => t.scrollWidth > t.clientWidth + 1).length,
          preOverflow: [...document.querySelectorAll('pre')]
            .filter(t => t.scrollWidth > t.clientWidth + 1).length,
          links: document.querySelectorAll('a').length,
          classes: document.querySelectorAll('[class]').length,
          bodyScroll: document.body.scrollWidth
        })""")
        print(f.name, info)
    b.close()
PY
```

期望值：原理篇每篇 2 图，part8 为 1 图、part9/part10 为 2 图；`naturalWidth` 均为 1500，表格和代码块无溢出，`links` 与 `classes` 均为 0，`bodyScroll` 为 430。

当前基线：

```text
part1.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part2.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part3.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part4.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part5.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part6.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part7.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part8.html: images [1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part9.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
part10.html: images [1500, 1500], tableOverflow 0, preOverflow 0, links 0, classes 0, bodyScroll 430
```

### 7.4 快速统计

```bash
cd wechat-series
python3 - <<'PY'
import re
from pathlib import Path

for p in sorted(Path(".").glob("part*.md")):
    s = p.read_text(encoding="utf-8")
    imgs = re.findall(r"!\[[^\]]*\]\(([^)]+)\)", s)
    missing = [x for x in imgs if not (p.parent / x).exists()]
    refs = len(re.findall(r"^\d+\.\s+", s.split("## 参考文献", 1)[1], re.M))
    print(p.name, "汉字", len(re.findall(r"[一-鿿]", s)),
          "图", len(imgs), "缺图", missing or "无", "文献", refs)
PY
```

当前基线：

```text
part1.md 汉字 1822 图 2 文献 5
part2.md 汉字 1862 图 2 文献 7
part3.md 汉字 1471 图 2 文献 7
part4.md 汉字 1590 图 2 文献 6
part5.md 汉字 1686 图 2 文献 9
part6.md 汉字 1738 图 2 文献 10
part7.md 汉字 1892 图 2 文献 12
part8.md 汉字 1426 图 1 文献 4
part9.md 汉字 1488 图 2 文献 4
part10.md 汉字 1451 图 2 文献 5
```

## 8. 当前状态与已知问题

### 已完成

- 技术长文：19 章，包含原理、公式、算例、表格、伪代码、架构描述和参考文献。
- 公众号十篇：正文、配图、图注、参考文献、HTML 全部完成。
- 19 张配图：fig01–14 为 SVG + 2x PNG，fig15–19 为 1500px PNG，已逐张检查布局和文字溢出。
- 移动端适配：430px 视口无横向滚动，表格 ≤ 3 列，代码 ≤ 50 字符。
- 发布说明：`wechat-series/README.md` 包含发布顺序、封面文案、排版约束和粘贴方法。

### 已知问题 / 待办

1. **未做真实公众号粘贴测试**：HTML 在内联样式下正常，但微信编辑器可能对 `<section>`、表格宽度、图片上传有额外处理，需要实际粘贴一次确认。
2. **没有封面图**：十篇都没有 2.35:1 或 900×383 的封面图，需要设计或从配图中裁切。
3. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，需要手动上传 `images/` 下的 PNG。
4. **长文与公众号版独立**：公众号是压缩改写，长文修改后不会自动同步，需要人工判断是否更新对应篇目。
5. **第三、四篇偏短**：1471 / 1590 汉字，比其他原理篇少 200–400 字；如果追求原理篇长度一致，可以各补一小节，但不是必须。
6. **技术数字需要终审**：70B KV 算例、H100 规格、3.2 秒延迟拆解、成本 110 倍示例都是带假设的数量级估算，发布前建议再核对一次口径。
7. **配图密度**：图 3、图 8、图 11、图 13 信息量较大，图 15 是三联图、高度较大，手机端可能需要点击放大；如果收到阅读困难反馈，优先减少文字而不是缩小字号。
8. **Git 状态**：`dev_blog_20261128` 上已有实战篇和 llama.cpp/原生 PyTorch 两次提交；公众号 part8–10、fig15–19 和文档更新尚未提交。仓库根 `README.md` 也没有加入 `llm_inference` 的索引。
9. **`.DS_Store` 未清理**：`llm_inference/.DS_Store` 出现在 git status 中，可删除或加入 `.gitignore`。

## 9. 发布清单

建议按以下顺序推进：

1. **终审长文**：检查章节编号、表格、代码围栏、参考文献编号；重点核对第 4、5、8、11 章的数字和公式。
2. **终审公众号**：十篇连读一遍，检查术语一致（TTFT、TPOT、KV Cache、Prefill、Decode、Continuous Batching 等）、前后承接、图注编号。
3. **事实抽查**：H100 BF16 989 TFLOPS / 3.35TB/s、70B FP16 140GB、8K 单请求 2.6GB、32 并发 84GB、投机解码期望接受数公式。
4. **封面图**：每篇一张，建议沿用蓝、橙、紫、红四色体系；封面文案可用 README 中的十条。
5. **粘贴测试**：先用 `part1.html` 走完整流程，再用 `part8.html` 验证实战篇的 3 列表格、代码块和 1500px 图表。
6. **手机预览**：重点看表格是否挤压、代码是否横向滚动、图片文字是否可读。
7. **提交 Git**：建议先提交 `wechat-series/`、`HANDOFF.md`、`CLAUDE.md`，再单独提交封面或后续修订。
8. **更新根 README**（可选）：把 `llm_inference` 加入项目索引，保持与其他系列一致。

## 10. 口径与假设

文中数字均为公开规格的数量级参考，不是采购或容量规划的最终依据。主要假设：

- **70B 模型**：80 层、64 个注意力头、8 个 KV 头（GQA）、head_dim=128、FP16；
- **KV 算例**：每 Token 每层 4KB，全部层 320KB；8K 单请求约 2.6GB；32 并发约 84GB；
- **硬件**：H100 SXM，BF16 约 989 TFLOPS，HBM 约 3.35TB/s，8 卡总显存 640GB；
- **成本示例**：请求量 ×10、上下文 ×2.2、Agent 调用 ×5，得到约 110 倍；
- **延迟示例**：网关排队 300ms、分词 20ms、调度排队 200ms、Prefill 400ms、Decode 2200ms、后处理 30ms、网络 50ms，合计 3.2 秒；
- **投机解码**：γ=5、α=0.8 时期望接受约 3.7 个 Token，草稿成本按 target 单步的 20% 估算。

如果后续要发布到更正式的渠道，建议把上述假设在文末或图注中再明确一次。
