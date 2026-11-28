# CLAUDE.md — 模型推理与推理加速技术博客

本文件是后续 Claude Code 会话的工作指南；人类可读的项目交接见 `HANDOFF.md`。开始修改前先读第 4 节「唯一事实来源」。

## 1. 项目是什么

一个中文技术博客项目，主题是 **《模型推理与推理加速技术详解：从 Transformer 解码到高性能大模型服务》**。面向有深度学习、大语言模型、后端服务、GPU 计算或系统优化基础的技术读者，要求技术细节充分、有工程视角、避免营销式表达。

项目的核心论点：

- 推理成本是“请求量 × 上下文长度 × Agent 调用次数”的乘积，不是线性增长；
- Prefill 是计算密集的，Decode 是显存带宽密集的，两者优化手段完全不同；
- KV Cache 决定最大并发、长上下文能力和单位成本，是 LLM 推理的核心约束；
- 量化、FlashAttention、PagedAttention、Continuous Batching、Speculative Decoding 分别解决带宽、注意力 IO、显存碎片、调度利用率、串行步数问题，不能互相替代；
- 生产优化目标是“在给定 SLO 下满足体验的每 Token 成本”，必须基于真实流量分布，而不是单一 benchmark。

项目有三条交付线：

| 版本 | 文件 | 规模 | 用途 |
| --- | --- | --- | --- |
| 技术长文 | `模型推理与推理加速技术详解.md` | 1896 行 / 23115 汉字 / 23 表 / 26 代码块 / 22 文献 | 原始深度版，结构最完整 |
| 公众号连载 | `wechat-series/part1–10.md/html` | 16426 汉字 / 23 表 / 19 图 / 69 文献 | 移动端发布版，七篇原理 + 三篇实战 |
| 实战对比 | `大模型推理框架实战对比.md` + `framework-benchmark/` | 738 行 / 6682 汉字 / 11 节 / 5 图 / 18 代码块 | vLLM/SGLang/TensorRT-LLM/llama.cpp/原生 PyTorch 实测 |

## 2. 当前状态

**内容已完成，处于「待终审 / 待封面 / 待真实公众号粘贴测试 / 待提交」阶段。**

- 长文：19 章，覆盖引言、基本概念、推理流程、Prefill/Decode、KV Cache、瓶颈、技术全景、量化、FlashAttention、Continuous Batching、投机解码、并行、架构、监控、方法论、伪代码、误区、趋势、总结。
- 公众号：10 篇连载（7 篇原理 + 3 篇实战），原理篇每篇 2 图，实战篇 1–2 图，文末有独立参考文献；已做移动端排版，HTML 为内联样式。
- 配图：14 张 SVG 源文件 + 19 张 1500px 宽 PNG（fig15–19 由 `make_bench_charts.py` 生成），已逐张检查。
- 参考文献：长文 22 条；公众号 5 / 7 / 7 / 6 / 9 / 10 / 12 / 4 / 4 / 5，共 69 条。
- 发布：尚未在真实公众号编辑器粘贴测试，未做封面图。
- 实战篇：新增 `大模型推理框架实战对比.md`，在 2×RTX 4090 上用 Qwen2.5-14B 对比 vLLM 0.19.1 / SGLang 0.5.23 / TensorRT-LLM 1.2.1 / llama.cpp b9299 / 原生 PyTorch；压测脚本、原始 JSON 和图表在 `framework-benchmark/`。
- Git：当前分支 `dev_blog_20261128`；实战篇初版 `e47ead8`、llama.cpp / 原生 PyTorch 扩展 `13caddc`；公众号 part8–10 与相关文档尚未提交。

## 3. 文件地图

```text
llm_inference/
├── 模型推理与推理加速技术详解.md          # 技术长文（唯一长文源稿）
├── 大模型推理框架实战对比.md              # 实战对比文章（唯一实战正文）
├── HANDOFF.md                            # 人类可读的项目交接
├── CLAUDE.md                             # 本文件
├── framework-benchmark/                  # 实战篇压测代码、结果与图表
│   ├── bench.py / native_bench.py        # 统一压测客户端 / 原生 PyTorch 基线
│   ├── consistency.py / analyze.py       # 贪心输出对比 / 汇总表
│   ├── collect.py                        # 图表生成
│   ├── run_vllm.sh / run_sglang.sh       # 两个引擎的启动脚本
│   ├── run_trtllm.sh / run_llamacpp.sh   # TRT-LLM / llama.cpp 启动
│   ├── run_bench.sh                      # 跑完整套件
│   ├── results/                          # 原始 JSON、summary.md
│   └── figures/                          # fig_ttft/throughput/long/prefix/stacks.svg/.png
└── wechat-series/
    ├── README.md                         # 公众号发布说明、配图与文献清单
    ├── part1.md / part1.html             # 第一篇：为什么又贵又慢
    ├── part2.md / part2.html             # 第二篇：一次推理的流程
    ├── part3.md / part3.html             # 第三篇：KV Cache
    ├── part4.md / part4.html             # 第四篇：五层瓶颈
    ├── part5.md / part5.html             # 第五篇：量化与 FlashAttention
    ├── part6.md / part6.html             # 第六篇：调度与投机解码
    ├── part7.md / part7.html             # 第七篇：架构、监控与落地
    ├── part8.md / part8.html             # 第八篇：五个推理栈，同一张卷子
    ├── part9.md / part9.html             # 第九篇：并发、长上下文与前缀
    ├── part10.md / part10.html           # 第十篇：llama.cpp、原生 PyTorch 与选型
    ├── build_wechat.py                   # Markdown → 内联样式 HTML
    ├── make_diagrams.py                  # 生成 14 张 SVG 配图
    ├── make_bench_charts.py              # 生成 fig15–19 实战对比图
    ├── render_diagrams.py                # SVG → 2x PNG（Playwright）
    └── images/
        ├── fig01-cost-amplifiers.svg/.png
        ├── fig02-latency-perception.svg/.png
        ├── fig03-inference-pipeline.svg/.png
        ├── fig04-prefill-decode.svg/.png
        ├── fig05-kv-growth.svg/.png
        ├── fig06-kv-optimizations.svg/.png
        ├── fig07-latency-breakdown.svg/.png
        ├── fig08-five-bottlenecks.svg/.png
        ├── fig09-precision-spectrum.svg/.png
        ├── fig10-flashattention.svg/.png
        ├── fig11-continuous-batching.svg/.png
        ├── fig12-paged-attention.svg/.png
        ├── fig13-serving-architecture.svg/.png
        ├── fig14-optimization-loop.svg/.png
        ├── fig15-five-stacks.png
        ├── fig16-throughput.png
        ├── fig17-ttft.png
        ├── fig18-long-context.png
        └── fig19-prefix-cache.png
```

**生成文件（不要直接编辑）**：

- `wechat-series/part1–10.html`
- `wechat-series/images/fig01–14.png`

下次运行构建 / 渲染脚本会被覆盖。

## 4. 唯一事实来源

- **长文**：`模型推理与推理加速技术详解.md`。所有长文内容修改只发生在这里。
- **实战篇正文**：`大模型推理框架实战对比.md`。所有实战篇内容修改只发生在这里；引用数据时以 `framework-benchmark/results/*.json` 为准。
- **压测代码与结果**：`framework-benchmark/bench.py` 是统一客户端；`results/*.json` 是原始数据；`figures/` 由 `collect.py` 生成，不要手改图表。
- **公众号正文**：`wechat-series/part1.md`–`part10.md`。前七篇是原理版，后三篇是实战版；都是独立改写，不是从长文自动拆分。
- **配图生成器**：`wechat-series/make_diagrams.py` 生成 fig01–14；`make_bench_charts.py` 生成 fig15–19。fig15–19 是 PNG，没有 SVG 源文件。
- **配图源文件**：`wechat-series/images/fig01–14.svg`。PNG 由 `render_diagrams.py` 生成；fig15–19 直接由 `make_bench_charts.py` 生成 PNG。
- **图片引用**：公众号 Markdown 使用相对路径 `images/figNN-xxx.png`；HTML 与 `images/` 同目录，路径不需要加前缀。
- **图注格式**：图片下一行是纯斜体段落，例如 `*图 1：请求量、上下文长度和调用次数是相乘关系，不是相加。*`，渲染器会输出居中 14px 灰色注释。
- **参考文献**：每篇文末 `## 参考文献`，编号列表；标题必须**恰好**是 `参考文献`，构建器才会把该节的有序列表切换成 14px 文献样式。
- **公众号标题**：`# 模型推理与推理加速（一）…` 到 `# 模型推理与推理加速（十）…`，章节用 `## 01 | …` 编号。
- **长文标题**：一级标题为 `# 一、…` 到 `# 十九、…`；子节为 `## x.y`。
- **发布元数据**：`wechat-series/README.md` 维护发布顺序、封面文案、配图清单和排版约束。

## 5. 常用命令

```bash
cd wechat-series

# Markdown → HTML
python3 build_wechat.py

# 生成 fig15–19（实战篇，数据来自 ../framework-benchmark/results）
python3 make_bench_charts.py

# 生成 14 张 SVG（会覆盖 images/*.svg）
python3 make_diagrams.py

# SVG → 2x PNG
python3 render_diagrams.py
```

依赖：`pygments`、`playwright`（Chromium）、`matplotlib`。

### 5.1 快速统计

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
part1.md: 1822 汉字 / 2 图 / 5 文献
part2.md: 1862 汉字 / 2 图 / 7 文献
part3.md: 1471 汉字 / 2 图 / 7 文献
part4.md: 1590 汉字 / 2 图 / 6 文献
part5.md: 1686 汉字 / 2 图 / 9 文献
part6.md: 1738 汉字 / 2 图 / 10 文献
part7.md: 1892 汉字 / 2 图 / 12 文献
part8.md: 1426 汉字 / 1 图 / 4 文献
part9.md: 1488 汉字 / 2 图 / 4 文献
part10.md: 1451 汉字 / 2 图 / 5 文献
```

### 5.2 430px 手机宽度检查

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

### 5.3 实战篇压测

```bash
cd framework-benchmark

# 一次只启动一个引擎（两个 4090 会被 TP=2 占满）
bash run_vllm.sh      # 端口 30000
# 另开终端
bash run_bench.sh vllm 30000 qwen2.5-14b

# 换引擎前先停掉上一个
bash run_sglang.sh    # 端口 30001
bash run_bench.sh sglang 30001 qwen2.5-14b

bash run_trtllm.sh    # 端口 30002
bash run_bench.sh trtllm 30002 Qwen2.5-14B-Instruct

# llama.cpp（先转 BF16 GGUF）
bash run_llamacpp.sh  # 端口 30003，聊天套件 CTX=32768 SLOTS=32
POINTS=chat_c1,chat_c2,chat_c4,chat_c8,chat_c16,chat_c32 \
  bash run_bench.sh llamacpp 30003 qwen2.5-14b
CTX=17408 SLOTS=4 bash run_llamacpp.sh
POINTS=long_c1,long_c4,prefix_c1,prefix_c4 \
  bash run_bench.sh llamacpp 30003 qwen2.5-14b

# 原生 PyTorch（只测 c1）
python native_bench.py --model ... --tokenizer ... --corpus ... --out results/native.json

# 汇总
python analyze.py
python collect.py     # 图表 -> figures/
```

注意：TensorRT-LLM 必须用 `mpirun -np 2 trtllm-llmapi-launch` 启动，直接 `trtllm-serve --tp_size 2` 在本机 OpenMPI 4.1.2 上会卡在 MPI 初始化；llama.cpp 用 `--split-mode layer`，`row` 在本机更慢。

## 6. 修改指南

### 6.1 改长文

1. 只改 `模型推理与推理加速技术详解.md`；
2. 保持 19 章结构和术语一致；
3. 改完检查表格、代码围栏、章节编号没有坏；
4. 如果改动涉及核心观点或数字，同步检查公众号十篇是否需要更新；
5. 长文中的性能数字必须保留“假设 / 估算”口径，不要把数量级估算写成实测结论。

### 6.2 改公众号正文

1. 改 `wechat-series/partX.md`，不要改 `partX.html`；
2. 在 `wechat-series/` 下运行 `python3 build_wechat.py`；
3. 用 430px 视口检查表格、代码块、图片和参考文献；
4. 如果新增图片，先改 `make_diagrams.py` 并渲染 PNG，再在 Markdown 中引用；
5. 如果改动字数、文献数量或配图数量，同步更新 `wechat-series/README.md`、`HANDOFF.md` 和本文件的基线数字。

### 6.3 改配图

1. 优先改 `make_diagrams.py`，重新生成 SVG；不要直接改 PNG；
2. 在 `wechat-series/` 下运行 `python3 render_diagrams.py`；
3. 逐张查看 PNG，检查文字重叠、文本溢出、箭头压框；
4. 运行 `python3 build_wechat.py` 重新生成 HTML；
5. 同步更新 `README.md`、`HANDOFF.md` 的配图清单和尺寸。

**注意**：

- `make_diagrams.py` 会重新生成全部 14 张 SVG；如果手改了某张 SVG，跳过它。
- `make_bench_charts.py` 会重新生成 fig15–19，数据来自 `framework-benchmark/results/`。
- 图片命名 `figNN-slug.svg`，与正文出现顺序一致。
- 图内最小字号目前是 11px；不要再往图里塞长句，优先减少文字。
- 画布固定 750px 宽，PNG 是 1500px 宽（2x），手机显示约 390px。

### 6.4 改参考文献

1. 改对应 `partX.md` 末尾的 `## 参考文献` 列表；
2. 只写真实文献，保留作者、标题、会议 / 期刊或 arXiv 编号；
3. 公众号版不写外链；
4. 新增后运行 `build_wechat.py`；
5. 更新 `README.md`、`HANDOFF.md` 和本文件的文献数量；
6. 不确定的条目先用 arXiv、ACL Anthology、DBLP 核对，不要凭记忆补引用。

当前数量：5 / 7 / 7 / 6 / 9 / 10 / 12 / 4 / 4 / 5，共 69；长文 22。

### 6.5 改标题与封面文案

- 公众号标题格式：`模型推理与推理加速（一）：…`；
- 标题保持单行，**不要在 H1 里加 `<br>`**，让公众号编辑器按宽度自动换行；
- 封面文案在 `wechat-series/README.md` 的「建议发布顺序」一节，改标题时同步改封面文案；
- 封面图尚未制作，建议 2.35:1，沿用蓝、橙、紫、红四色体系。

## 7. 排版与构建器约束

- **表格最多 3 列**：4 列在手机上会挤；构建器对 2 列用 32/68，对 3 列按内容分配，对 4 列以上等分，效果不可控。
- **代码行宽 ≤ 50 个 ASCII 字符**：中文行控制在 30 字以内。
- **段落 2–5 行**：避免手机上的文字墙。
- **不要加外链**：公众号会限制或剥离。
- **不要用原始 HTML、嵌套列表、脚注**：构建器不支持。
- **HTML 必须内联样式**：构建器不生成 `<style>` 或 class。
- **纯斜体段落**会被渲染成居中小字注释，只用于图注、“下一篇”和文末收束。
- **图片行必须是单独一行**：`![alt](images/figNN-xxx.png)`，下一行空行，再写图注。
- **参考文献标题必须恰好是 `## 参考文献`**：多一个编号或冒号，构建器就不会切换文献样式。
- **`build_wechat.py` 的 `PARTS` 固定为 `part1`–`part10`**：增删篇目时要同步改 `PARTS`、README 和 HANDOFF。

## 8. 验证清单与基线

发布或提交前至少跑一遍：

- [ ] `python3 build_wechat.py` 无报错，十个 HTML 全部重写；
- [ ] 原理篇每篇 2 图，part8 为 1 图、part9/part10 为 2 图；`naturalWidth` 均为 1500；
- [ ] 每篇有 `## 参考文献`，编号从 1 连续；
- [ ] 430px 视口下无横向滚动，表格和代码块无溢出；
- [ ] HTML 中 `links = 0`、`classes = 0`；
- [ ] 标题无 `<br>`；
- [ ] 术语一致：TTFT、TPOT、ITL、Prefill、Decode、KV Cache、Continuous Batching、PagedAttention、Speculative Decoding；
- [ ] 数字口径一致：70B / 80 层 / 8 KV 头 / FP16 / 8K 2.6GB / 32 并发 84GB；
- [ ] 图注编号与 `README.md` 配图清单一致。
- [ ] 实战篇表格数字与 `framework-benchmark/results/*.json` 一致，图表由 `collect.py` 重新生成后检查无文字重叠。

当前基线：

```text
长文：1896 行 / 23115 汉字 / 23 表 / 26 代码块 / 22 文献
公众号：16426 汉字 / 23 表 / 18 代码或公式块 / 19 图 / 69 文献
HTML：part1–10 无溢出，links=0，classes=0；part8 1 图，其余 2 图
实战篇：738 行 / 6682 汉字 / 11 节 / 5 图 / 18 代码块；5 个栈 × 10 个测试点
```

## 9. 已知问题与注意事项

1. **未做真实公众号粘贴测试**：`<section>`、表格宽度、图片上传都可能被微信编辑器改写，第一次发布前必须实测。
2. **图片可能需要手动上传**：粘贴 HTML 后，如果图片没有自动带入，手动上传 `images/` 下的 PNG。
3. **没有封面图**：十篇都缺封面，发布前需要补。
4. **长文与公众号独立**：公众号是压缩改写，长文改动不会自动同步。
5. **第三、四篇偏短**：1471 / 1590 汉字，如果要求原理篇长度一致，可以各补一小节。
6. **技术数字待终审**：70B KV 算例、H100 规格、3.2 秒拆解、110 倍成本示例都是带假设的估算。
7. **配图密度**：图 3、图 8、图 11、图 13 信息量较大，手机端可能需要点击放大；fig15 是三联图，手机端高度较大。
8. **Git 状态**：当前分支 `dev_blog_20261128`，实战篇与 llama.cpp/原生 PyTorch 扩展已提交；公众号 part8–10、fig15–19 和文档更新尚未提交。
9. **根 README 未索引**：`ai-tech-blog/README.md` 目前没有 `llm_inference` 条目，可选补上。
10. **`.DS_Store`**：`llm_inference/.DS_Store` 出现在 git status 中，可删除或加入 `.gitignore`。
11. **TensorRT-LLM 多卡启动坑**：本机 OpenMPI 4.1.2 上 `MPI_Comm_spawn` 会卡住；必须用 `mpirun -np 2 trtllm-llmapi-launch trtllm-serve ...`，脚本已按此写法。
12. **实战篇是单机 2×4090 结论**：没有 NVLink、BF16、dense 14B，不能直接外推到 H100/B200、量化或 MoE。
13. **llama.cpp 只测 BF16 GGUF + layer split**：没有测 Q4_K_M/Q8_0 和 row/tensor split；它的量化形态会改变吞吐和显存结论。
14. **原生 PyTorch 只测 c1**：`device_map="auto"` 没有 continuous batching，进程内计时也不包含 HTTP/detokenization，不能和引擎逐毫秒对齐。

## 10. 决策记录

- **为什么拆 7 篇而不是 4 篇**：主题覆盖原理、流程、KV、瓶颈、量化/FA、调度/投机、架构/监控，4 篇会让单篇超过 3000 字，手机阅读压力大；7 篇每篇 1470–1890 字，更适合连载。
- **为什么每篇 2 张图**：一篇 1500–1900 字配 2 张图，图文比约 1:900，既不至于文字墙，也不会让图片喧宾夺主；实战篇数据密度高，允许 1–2 张。
- **为什么参考文献每篇独立**：公众号单篇会被单独转发，读者不一定看得到其他篇；每篇自带文献更完整，少量重复可接受。
- **为什么删掉宽幅 ASCII 架构图**：手机上必然横向滚动；改为“九个模块”分点描述，阅读体验更稳。
- **为什么伪代码压缩到 30 行**：完整调度器在手机上不可读；保留“准入、Prefill、Decode、清理”骨架即可传达思想。
- **为什么长文和公众号不自动同步**：两者受众和篇幅不同，自动拆分会产生大量半成品段落；独立改写质量更高，但需要人工维护一致性。
- **为什么标题不加 `<br>`**：让公众号编辑器按屏幕宽度自动换行，避免固定断行在窄屏上出现孤字。

## 11. 下一步

按优先级：

1. **终审数字与公式**：重点核对第 4、5、8、11 章，以及公众号第三、五、六篇的算例。
2. **十篇连读**：检查术语、承接、图注编号、参考文献编号。
3. **补封面图**：每篇一张 2.35:1，文案用 README 中的七条。
4. **真实粘贴测试**：用 `part1.html` 在公众号编辑器走完整流程。
5. **手机预览**：表格、代码块、图片逐项检查。
6. **提交 Git**：先提交 `wechat-series/`、`HANDOFF.md`、`CLAUDE.md`，再提交封面和修订。
7. **更新根 README**（可选）：把 `llm_inference` 加入项目索引。
8. **收集反馈**：如果图 3/8/11/13 阅读困难，优先减少图内文字；如果第三、四篇偏短，各补一小节。
9. **实战篇终审**：核对 5.1–5.9 的表格与 `framework-benchmark/results/*.json`；确认 TensorRT-LLM c32 的 1 次 502、llama.cpp BF16 GGUF、原生 PyTorch 只测 c1 都已在文中说明。
10. **补实战实验**：FP8/AWQ 量化、Qwen3-30B-A3B MoE、2×/4×H100、PD 分离；按 `大模型推理框架实战对比.md` 第 8 节执行。
