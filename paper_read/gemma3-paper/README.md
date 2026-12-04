# Gemma 3 论文精读 — 公众号单篇

`gemma3-paper.md` / `gemma3-paper.html` 是对论文《Gemma 3 Technical Report》的精读文章，单篇完整版，约 8,700 汉字。

文章的主线不是“谷歌又发了一个开源小模型”，而是“**多模态、128K 上下文、量化部署这三件事，Gemma 3 分别算了一笔账**”。1B 是纯文本、32K；4B/12B/27B 带视觉、128K；全系知识蒸馏；QAT 提供 int4 / per-block int4 / SFP8 checkpoint。架构上把局部/全局注意力从 Gemma 2 的 1:1 改成 **5:1**，局部窗口从 4,096 缩到 **1,024**，用 QK-norm 替代 soft-capping；视觉用 400M SigLIP、896×896、每张图压成 **256 个 soft token**，再用 Pan & Scan 在推理时补分辨率。关键口径是：**名字更接近总参数；1B/4B/12B/27B 的总参数是 1.000B/4.301B/12.188B/27.433B，非嵌入是 0.698B/3.209B/10.759B/25.600B。**

## 文件说明

| 文件 | 说明 |
| `gemma3-paper.md` | 公众号正文源稿，唯一事实来源 |
| `gemma3-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 四个尺寸、参数账、预训练 token 与定位 |
| `images/fig02-architecture.svg` | 5:1 局部/全局、1,024 窗口、KV cache 与 128K 粗算 |
| `images/fig03-vision-qat.svg` | SigLIP + 256 tokens + P&S；27B 的 QAT 内存账 |
| `images/fig04-scorecard.svg` | 27B 的 MATH/HumanEval/MMLU-Pro/SimpleQA；Arena 位置 |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
| 00 | 论文速览、六个关键数字、四个尺寸与口径 |
| 01 | 1B/4B/12B/27B、base/IT/QAT、参数账、命名坑、嵌入占比 |
| 02 | 5:1 局部/全局、1,024 窗口、QK-norm、RoPE 10k/1M、KV cache 与 128K 粗算 |
| 03 | 400M SigLIP、256 tokens/图、Pan & Scan、分辨率消融、PaliGemma 2 对比、视频 |
| 04 | 2T/4T/12T/14T、262k 词表、数据过滤、256 logits 蒸馏、训练设施、能力探针 |
| 05 | QAT 5,000 步、int4/int4-block/SFP8、内存账、128K 部署粗算 |
| 06 | 大 IT 教师蒸馏 + BOND/WARM/WARP + 代码/数学奖励；PT vs IT；4B/27B 的选择性对标 |
| 07 | Arena 1338；Table 6 拆成三张表：Gemini 对照、Gemma 2 三代、Gemma 3 四代 |
| 08 | PT 成绩单、IT 成绩单、RULER/MRCR、Table 11/16/13/14/17、评测口径 |
| 09 | 记忆与隐私：50 token 测试、精确/近似、SDP、数字缺口 |
| 10 | 安全政策、训练时缓解、基线评测、CBRN、ShieldGemma 2、缺口 |
| 11 | 局限与没回答的问题；论文内部口径不一致的 11 条提醒 |
| 12 | 2025 年 3 月的开放模型格局；dense vs MoE；Gemma 3 的位置 |
| 13 | 三本账、给开发者的五件事、适合谁读 |
| 参考文献 | 78 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
| 1B / 4B / 12B / 27B | Table 1 | 名字更接近总参数；总参数 1.000B / 4.301B / 12.188B / 27.433B |
| 0.698B / 3.209B / 10.759B / 25.600B | Table 1 | 非嵌入参数 |
| 302M / 675M / 1.012B / 1.416B | Table 1 | 嵌入参数 |
| 0 / 417M / 417M / 417M | Table 1 | 视觉编码器；1B 纯文本 |
| 2T / 4T / 12T / 14T | §2.2 | 预训练 token |
| 32K / 128K | §2 | 1B / 其余尺寸的上下文 |
| 5:1 | §2 | 5 层局部 + 1 层全局 |
| 1,024 | §2 | 局部滑窗 |
| 10k / 1M | §2 | 局部 / 全局 RoPE base |
| 400M / 896×896 / 256 | §2.1 | SigLIP 编码器 / 输入 / 每图 soft token |
| 262k | §2.2 | 词表；Table 1 题注写 256k |
| 256 | §2.2 | 每 token 采样的 logits 数 |
| 512 / 2,048 / 6,144 / 6,144 | Table 2 | TPUv5e / v5e / v4 / v5p |
| 5,000 | §2.3 | QAT 微调步数（typically） |
| 14.1GB / 32.8GB | Table 3 | 27B int4 权重 / 加 32K KV |
| 1338 | Table 5 | 27B IT 的 Arena Elo，rank 9，2025-03-08 初步 |
| 67.5 / 89.0 / 87.8 / 64.9 | Table 6/18/16 | 27B IT 的 MMLU-Pro / MATH / HumanEval / MMMU |
| 91.1 → 66.0 | Table 15 | 27B IT 的 RULER 32K → 128K |
| 60.3 vs 56.0 | Table 6 / Table 18 | 27B IT 的 HiddenMath 两个口径 |

十二条口径提醒：

- 名字更接近总参数；1B/4B/12B/27B 加总是 1.000/4.301/12.188/27.433B，非嵌入是 0.698/3.209/10.759/25.600B。Gemma 2 的名字是非嵌入参数，跨代别直接比；
- Gemma 3 27B 的总参数比 Gemma 2 27B 多 0.205B，但非嵌入少 0.447B；多出来的是 417M 视觉编码器和更大的嵌入；
- 1B 纯文本、32K；4B/12B/27B 多模态、128K；不要概括成“全系多模态”；
- 全系蒸馏，但教师未点名；预训练教师和后训练“large IT teacher”都没有尺寸；
- 蒸馏是每 token 采样 256 个 logits，不是全词表 KL；没采到的 logits 置零后重新归一化；
- “支持 128K”不等于“128K 同样好”：27B IT RULER 91.1→66.0，12B IT 80.3→57.1；
- 5:1 和 1,024 是 2B 纯文本消融选出来的，不是最终 4B/12B/27B 的完整评测；
- 27B int4 权重 14.1GB 能进 24GB 卡，但 32K KV 后 32.8GB 放不下；128K 粗算约 89GB（上限，局部层饱和后实际更低）；
- QAT 表题写“quantized in 8 bits”，但权重列是 int4/int4-block/SFP8；四种格式的 +KV 增量完全相同，最合理的读法是 KV 统一按 8 bit；
- “4B 对标 Gemma 2 27B”是选择性的：数学/代码/推理赢，知识/多语言/SimpleQA 输；
- “27B 对标 Gemini 1.5 Pro”也是选择性的：MATH/HiddenMath 赢，MMLU-Pro/GPQA/SimpleQA/FACTS 输；
- 论文内部不一致：词表 262k vs 256k；HiddenMath 60.3 vs 56.0；P&S 表题 pre-trained vs 正文 27B IT；32K×8=256K vs 128K；Arena 正文 405B 1257 vs Table 5 1269；§3 “see Table 6” 指错。

两个容易误读的数字：

- **27.433B**：这是 27B 的总参数（25.600B 非嵌入 + 1.416B 嵌入 + 417M 视觉）；论文的名字更接近这个数，不是 25.600B；
- **1338**：这是 27B IT 在 2025-03-08 的 Arena 初步 Elo，不是永久排名；Elo 不计视觉能力，且排名 9 有并列。

## 构建命令

```bash
cd paper_read/gemma3-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `Gemma 3：多模态三本账` 在 375px 与 430px 下均为单行（h1 高 34.8px）；未使用强制 `<br>`；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 31 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 78 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,700 汉字 / 31 表 / 4 图 / 78 文献
HTML：375px 与 430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `gemma3-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Gemma 3 Technical Report，Gemma Team, Google DeepMind，2025-03-12 发布；arXiv:2503.19786v1，2025-03-25；本文以 v1 为准。
- 文章：2026-12-03。
