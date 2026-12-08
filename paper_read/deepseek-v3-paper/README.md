# DeepSeek-V3 论文精读 — 公众号单篇

`deepseek-v3-paper.md` / `deepseek-v3-paper.html` 是对论文《DeepSeek-V3 Technical Report》的精读文章，单篇完整版，约 11,000 汉字。

文章的主线不是“671B 有多大”，而是“671B 怎么才训得起”。V3 沿用 V2 的 MLA + DeepSeekMoE 骨架，真正的改动集中在三处：目标函数（aux-loss-free 负载均衡 + 多 token 预测）、训练工程（DualPipe + FP8）、规模与数据（61 层 / 7,168 维、1 共享 + 256 路由、14.8T token）。前半程拆参数账、缓存账、aux-loss-free 的 bias、MTP 的第二个 token；后半程拆 DualPipe、FP8、部署和硬件建议，再看预训练、长上下文、基座评测、2.788M GPU 小时的账、SFT、RL、Chat 评测、局限与后视镜。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-v3-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-v3-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 三本账：容量、训练、效果 |
| `images/fig02-moe.svg` | 671B 的预算表：98% 在专家里 |
| `images/fig03-pipeline.svg` | DualPipe 与 FP8：把通信和精度藏进计算 |
| `images/fig04-ledger.svg` | 2.788M GPU 小时买到了什么 |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、671B/37B、四个关键数字的口径 |
| 01 | V3 改了什么、没改什么；V2 → V3 配置对照 |
| 02 | 参数账：专家 656.5B（98%）、MLA 11.4B、激活 37B、18.1× |
| 03 | MLA 复习：576 / 层 / token、61 层 35,136、MHA 的 1.76% |
| 04 | aux-loss-free：bias 只用于路由、γ 调度、batch-wise 与 sequence-wise 的区别、消融 |
| 05 | MTP：D = 1、共享嵌入/输出头、λ 调度、投机解码 85%–90%、1.8× TPS、消融 |
| 06 | DualPipe：16 PP / 64 EP / ZeRO-1 / 无 TP、双向流水、气泡公式、20 个 SM、M = 4 |
| 07 | FP8：GEMM 走 FP8、1×128 / 128×128 量化、Nc = 128 的 FP32 累加、E4M3、<0.25% |
| 08 | 部署：预填充 32 卡、解码 320 卡、冗余专家、共享专家当路由、IBGDA |
| 09 | 硬件建议：通信从 SM offload、更高 FP8 累加精度、原生细粒度量化、在线量化、转置 GEMM |
| 10 | 预训练：14.8T、FIM 0.1、128K BBPE、超参表、训练稳定性 |
| 11 | 长上下文：4K → 32K → 128K、YaRN、NIAH、DROP / LongBench v2 / FRAMES |
| 12 | 基座评测：V2 / Qwen2.5 72B / LLaMA-3.1 405B / V3 四组读法 |
| 13 | 成本账：2.664M + 119K + 5K = 2.788M；180K/T；557.6 万美元的口径 |
| 14 | SFT：150 万条、R1 蒸馏、专家模型、拒绝采样、长度代价 |
| 15 | RL：规则奖励 + 模型奖励、GRPO、self-rewarding / constitutional AI |
| 16 | Chat 评测：知识、事实、长上下文、代码、数学、中文六组读法 |
| 17 | 开放对话：Arena-Hard 85.5、AlpacaEval 70.0；RewardBench 87.0 / maj@6 89.6 |
| 18 | 十二条局限：成本口径、稳定性、消融规模、FP8 硬件依赖、部署单元等 |
| 19 | 后视镜与结论：V3 留下的配方；四张账 |
| 参考文献 | 68 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 671B / 37B | Abstract / §2.1 / §4.2 | 总参数 / 每 token 激活；比值约 18.1× |
| 61 层 / d 7,168 | §4.2 | 前 3 层稠密，其余 58 层 MoE |
| 128 头 × 128 维 | §2.1.1 / §4.2 | MLA；d_c = 512、d_c' = 1,536、d_h^R = 64 |
| 1 共享 + 256 路由 / top-8 | §2.1.2 / §4.2 | 专家中间维 2,048；每 token 9 个专家（含共享） |
| 14.8T token | Abstract / §4.1 | 预训练语料；FIM 比例 0.1 |
| 2.788M GPU 小时 | Table 1 | 预训练 2.664M + 上下文 119K + 后训练 5K |
| 557.6 万美元 | Table 1 | 按 2 美元/H800 GPU 小时；只算官方训练 |
| 180K GPU 小时 / 1T token | §1 / §4.4.2 | 2,048 张 H800 上约 3.7 天 |
| 576 / 35,136 | §2.1.1 | MLA 每 token 每层 / 61 层缓存元素；MHA 是 1,998,848 |
| 1.76% | 本文计算 | 576 / 32,768；结构口径，不是部署口径 |
| 88.5 / 90.2 / 39.2 / 51.6 | Table 6 | Chat MMLU / MATH-500 / AIME / Codeforces |
| 42.0 / 50.8 | Table 6 | SWE Verified：V3 / Claude-3.5-Sonnet |
| 85.5 / 70.0 | Table 7 | Arena-Hard / AlpacaEval 2.0（length-controlled） |
| 87.0 / 89.6 | Table 8 | RewardBench 平均 / maj@6 |

八条口径提醒：

- 37B 是每 token 激活，不是显存；671B 参数仍要全部放下，FP8 下约 671GB；
- 2.788M 是官方训练 GPU 小时，不含此前研究、消融、数据管线、人工标注、集群空闲和故障；
- 557.6 万美元按 2 美元/GPU 小时折算，是“训练算力的租用等价”，不是“做出 V3 的全部成本”；
- 180K/T 和 V2 的 172.8K/T 不是同一模型的对照：V3 的总参数是 V2 的 2.84 倍、激活 1.76 倍、token 1.83 倍，不能直接读成“V3 每 token 更贵 4%”；
- 576 与 1.76% 是结构口径；部署时还有 FP8 权重、KV 量化、冗余专家等，不能和“部署省 93.3%”那类数字混用；
- MMLU 88.5 与 LLaMA-3.1 405B 的 88.6 同档（差 0.1），不是第一；MMLU-Redux 89.1 才是第一；
- SWE 42.0、Aider-Edit 79.7 落后 Claude-3.5-Sonnet；SimpleQA 24.9 落后 GPT-4o 38.2 和 Claude 28.4；GPQA 59.1 落后 Claude 65.0；
- aux-free 和 MTP 的消融分别在 15.7B/1.33T、228.7B/578B（MTP 是 540B）上做，没有在 671B 终态上做对照；结论是趋势，不是终态证明。

两个容易误读的数字：

- “128K 上下文”有 NIAH 全绿、DROP 91.6、LongBench v2 48.7、FRAMES 73.3 支撑；但没有 RULER / Lost in the Middle 这类系统压力测试，不能读成“128K 上各项能力都好”；
- “第一个超过 85% 的开源模型”是论文对 Arena-Hard 的说法，评委是 GPT-4-Turbo-1106，胜率不等于绝对质量。

## 构建命令

```bash
cd paper_read/deepseek-v3-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 15 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 68 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 11,000 汉字 / 15 表 / 4 图 / 68 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `deepseek-v3-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：DeepSeek-V3 Technical Report，DeepSeek-AI，2024 年 12 月 27 日首次挂出，2025 年 2 月更新到 v2，arXiv:2412.19437
- 文章：2026-12-03
