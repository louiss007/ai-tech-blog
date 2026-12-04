# Qwen3.5 精读 — 公众号单篇

`qwen3.5-paper.md` / `qwen3.5-paper.html` 是对 Qwen3.5 官方一手材料的精读文章，单篇完整版，约 7,500 汉字。

**来源说明**：截至 2026-12-03，Qwen3.5 主模型没有单独发布 arXiv 技术报告。官方在发布博客里说“技术报告即将发布”，但一直没有出现；arXiv 上 Qwen 团队自己发布的、以 Qwen3.5 为标题的正式论文只有《Qwen3.5-Omni Technical Report》。因此本文以发布博客、8 张模型卡、Omni 技术报告和 Qwen3-Next 架构博客为主，并在正文中严格区分“主模型”“Omni”“继承自 Qwen3-Next”三类证据。

## 文件说明

| 文件 | 说明 |
|---|---|
| `qwen3.5-paper.md` | 公众号正文源稿，唯一事实来源 |
| `qwen3.5-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、八个尺寸、五个关键数字、来源说明 |
| 01 | 3 个 MoE + 5 个稠密；激活比例；发布时间线；Apache 2.0 |
| 02 | 3:1 Gated DeltaNet + 门控全注意力；头数；MoE；MTP；词表与视觉 |
| 03 | 预训练 Power / Efficiency / Versatility；数据空白；基座评测 |
| 04 | 异构并行、原生 FP8、异步 RL；3–5 倍加速的口径 |
| 05 | 后训练只给方向；思考模式约束；Omni 三阶段 / 四阶段（明确标注 Omni） |
| 06 | 旗舰语言、Agent、长上下文、代码、视觉评测；偏科地图 |
| 07 | 122B / 35B / 27B 的越级账；视觉代际提升 |
| 08 | 9B / 4B 能打；2B / 0.8B 的边界与思考循环警告 |
| 09 | 262K 原生 vs 1M YaRN；静态 YaRN 的短文本代价 |
| 10 | 唯一正式论文：Qwen3.5-Omni；Thinker–Talker、ARIA、三阶段预训练 |
| 11 | 五个误读 + 口径速查表 + 三个结构性缺口 |
| 12 | 按场景选型号；部署采样参数 |
| 13 | 三层结论：架构、覆盖、能力 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 397B / 17B | 397B 模型卡 | 总参数 / 每 token 激活，激活比例 4.3% |
| 8.6× / 19.0× | 发布博客 Pretraining | 32K / 256K 解码吞吐 vs Qwen3-Max |
| 3.5× / 7.2× | 发布博客 Pretraining | 同口径 vs Qwen3-235B-A22B |
| 512 / 10+1 | 397B 模型卡 | 397B 的专家总数 / 激活专家 |
| 256 / 8+1 | 122B、35B 模型卡 | 中尺寸 MoE 配置 |
| 248,320 | 全部模型卡 | 词表大小（约 25 万） |
| 201 | 发布博客 | 支持的语言和方言 |
| 262,144 / 1,010,000 | 模型卡 | 原生上下文 / YaRN 外推上限 |
| 87.8 / 76.5 | 发布博客评测表 | 397B MMLU-Pro / IFBench |
| 28.7 / 83.6 / 76.4 | 发布博客评测表 | HLE / LiveCodeBench v6 / SWE-bench Verified |
| 88.61 / 76.01 | 发布博客基座表 | 397B-Base MMLU / MMLU-Pro |
| 86.7 / 85.3 / 86.1 | 中尺寸模型卡 | 122B / 35B / 27B 的 MMLU-Pro |
| 82.5 / 79.1 | 9B 模型卡 | 9B / 4B 的 MMLU-Pro |
| 215 | Omni 论文摘要 | 音频 / 音视频子任务数 |
| 10 小时 / 400 秒 | Omni 论文 | 音频 / 720P 视频（1 FPS） |
| 435 / 651 ms | Omni 论文表 1 | Plus 首包延迟（音频 / 视频） |
| 0.92 + 1.99 + 0.95 + 0.14 + 0.29 | Omni 论文 §3 | Omni S2 的文本 / 音频 / 图像 / 视频 / 视频-音频配比（T） |

八个口径提醒：

- 基座分数和后训练分数不能混用：基座 GPQA 54.64，后训练思考模式 88.4；
- 博客评测表没有标注思考 / 非思考；按模型卡默认，Qwen3.5 走思考模式；
- 397B 是总参数，17B 是每 token 激活；显存按 397B，算力大致按 17B；
- 262,144 是原生；1,010,000 是 factor=4 的静态 YaRN，可能伤短文本；
- “201 种语言”是支持范围，不是每种都系统评测；PolyMATH 73.3 仍落后 Gemini-3 Pro 8.3 分；
- BrowseComp 69.0 是简单 context-folding，78.6 是 discard-all，两个策略不能混；
- MathVision 用固定 prompt，BabyVision / V* 开了代码解释器，别家和自己的口径不同；
- Omni 的 4T token 配比、三阶段 / 四阶段后训练是 Omni 的，不是主模型的。

一个容易误读的数字：397B 的 `BrowseComp` 78.6 是 discard-all 策略下的结果，不是默认配置；同一张表里简单 context-folding 只有 69.0。拿 78.6 说“超过 Claude / GPT”之前，要先说清策略。

## 构建命令

```bash
cd paper_read/qwen3.5-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 25 张表全部 ≤ 3 列，`tableWidth = wrapperWidth`；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 44 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,500 汉字 / 25 表 / 4 图 / 44 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `qwen3.5-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 一手材料：Qwen3.5 发布博客（2026-02-15）、8 张模型卡（2026-02 至 2026-03）、Qwen3.5-Omni Technical Report（arXiv:2604.15804，2026-04-21）
- 文章：2026-12-03
