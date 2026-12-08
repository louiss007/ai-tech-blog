# DeepSeek-V2 论文精读 — 公众号单篇

`deepseek-v2-paper.md` / `deepseek-v2-paper.html` 是对论文《DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model》的精读文章，单篇完整版，约 9,000 汉字。

文章的主线不是“236B 追平 70B”，而是“两笔成本分开处理”：训练成本由每 token 激活算力决定，MLA 和 DeepSeekMoE 把它压到 21B 激活；推理成本由 KV cache 和显存带宽决定，MLA 把 K/V 联合压成潜向量。前半程拆 MLA 的低秩压缩、解耦 RoPE、矩阵吸收和消融证据；后半程拆 DeepSeekMoE 的预算表、设备受限路由、三个均衡损失，再看预训练、长上下文、基座评测、三笔成本账、SFT、GRPO、Chat 评测、讨论、Lite 和局限。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-v2-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-v2-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-overview.svg` | 两个战场：训练成本与推理缓存 |
| `images/fig02-mla.svg` | MLA 的 576 元素缓存账 |
| `images/fig03-moe.svg` | 236B/21B 的专家预算表 |
| `images/fig04-ledger.svg` | 42.5% / 93.3% / 5.76× 与 MMLU 成绩单 |
| `images/fig01-overview.png` 等 4 张 | 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、236B/21B、三句话结论、三个关键数字的口径 |
| 01 | V2 的两处改动；参数分布粗算：专家 95%、MLA 约 9B |
| 02 | KV cache 为什么是瓶颈；MHA 每 token 1.97M 元素；MQA/GQA/MHA 消融 |
| 03 | MLA 低秩 KV 联合压缩；Query 压缩；矩阵吸收；解耦 RoPE；576 元素缓存 |
| 04 | MLA 与 GQA 的区别；16B/250B 两组 MLA vs MHA 消融 |
| 05 | DeepSeekMoE 公式与配置；2 共享 + 160 路由、top-6；236B/21B 预算表 |
| 06 | 设备受限路由 M=3、D=8；三个均衡损失；训练丢 token |
| 07 | 数据 8.1T、中文比英文多 12%；模型/训练超参；HAI-LLM 与 H800 |
| 08 | YaRN 4K→128K；只作用在解耦键；NIAH 结果与边界 |
| 09 | Table 2 基座评测：对 67B/Qwen/Mixtral/LLaMA3 的四组读法 |
| 10 | 42.5% / 93.3% / 5.76× 分别怎么算；三把尺子不能互换 |
| 11 | SFT 150 万条、2 epoch；Chat 标准基准全表 |
| 12 | GRPO；两阶段 RL；多奖励；在线 RL 与工程优化 |
| 13 | MT-Bench / AlpacaEval / AlignBench；开放对话强、IFEval 弱、对齐税 |
| 14 | SFT 数据量、对齐税、在线 RL 三个讨论 |
| 15 | V2-Lite 15.7B/2.4B；5.7T token 的口径提醒 |
| 16 | 十条局限：成本数字、稳定性、消融、长上下文、评测、英文、RL 复现等 |
| 17 | 后视镜：MLA、DeepSeekMoE、GRPO 在 V3/R1 的继承 |
| 18 | 结论：三张账（参数、缓存、训练） |
| 参考文献 | 60 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 236B / 21B | Abstract / §3.1.2 | 总参数 / 每 token 激活参数；比值约 11.2× |
| 60 层 / d 5120 | §3.1.2 | 第 1 层稠密，其余 59 层 MoE |
| 128 头 × 128 维 | §3.1.2 | MLA；d_c = 512、d_c' = 1536、d_h^R = 64 |
| 2 共享 + 160 路由 / top-6 | §3.1.2 | 专家中间维 1536 |
| 8.1T token | Abstract / §3.1.1 | 中文 token 比英文多约 12% |
| 4K → 128K | §3.1.4 | YaRN；s=40、α=1、β=32、目标 160K |
| 300.6K / 172.8K | §3.2.3 | 每 1T token 的 GPU 小时；省 42.5% |
| 32,768 → 576 | §2.1 / Table 1 | 每 token 每层的 KV 元素；MHA → MLA |
| 93.3% | Abstract | 部署口径 KV cache 缩减；含 6-bit KV 量化 |
| 5.76× | Abstract / §3.2.3 | 8×H800 单节点最大生成吞吐；>50K token/s |
| 78.5 / 48.8 / 43.6 | Table 2 | 基座 MMLU / HumanEval / MATH |
| 8.97 / 38.9 | Table 4 | Chat RL 的 MT-Bench / AlpacaEval 2.0 |
| 7.91 | Table 5 | Chat RL 的 AlignBench 总分；中文语言 8.36、中文推理 7.45 |
| 15.7B / 2.4B | Appendix B | V2-Lite 总参数 / 激活参数；5.7T token |

八条口径提醒：

- 21B 是激活参数，不是显存；236B 参数仍要全部放下，FP8 下约 236GB；
- 42.5% 是每 T token 的训练 GPU 小时（300.6K → 172.8K），不是美元成本，也不含数据管线和集群利用率；
- 93.3% 是部署口径，包含 MLA 压缩和 6-bit KV 量化；结构上 MLA 相对同配置 MHA 是 1.76% 的缓存（98.2% 缩减），两个数不能混用；
- 5.76× 是 8×H800 单节点的最大生成吞吐，不是平均请求延迟，也不是单卡数字；
- MHA/GQA/MQA 消融只在 7B、1.33T token、GQA 8 组上做；MLA vs MHA 只在 16B/1.33T 和 250B/420B 上做，不能直接外推到 236B/8.1T 终态；
- Table 2 的 V2 在英文常识上落后 LLaMA3 70B（HellaSwag 84.2 对 87.9 等），在中文选择题上不如 Qwen1.5 72B（C-Eval 81.7 对 83.7），不是全面第一；
- SFT 表的 IFEval 64.1/63.8 远低于 LLaMA3 的 79.7；RL 提升开放对话，但 BBH 从 81.3 回落到 79.7，是明确的 alignment tax；
- V2-Lite 训练 5.7T token，两个对照只训练 2T；“Lite 更强”不是纯架构对比。

两个容易误读的数字：

- “128K 上下文”只证明了 NIAH 检索；没有 LongBench/RULER/Lost in the Middle，不能读成“128K 上各项能力都好”；
- “最强开源 MoE”是 2024 年 5 月的定位；LLaMA3 70B 是稠密模型，在英文常识上仍领先，Qwen 在中文选择题上仍领先。

## 构建命令

```bash
cd paper_read/deepseek-v2-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 12 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 9,000 汉字 / 12 表 / 4 图 / 60 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `deepseek-v2-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：DeepSeek-V2: A Strong, Economical, and Efficient Mixture-of-Experts Language Model，DeepSeek-AI，2024 年 5 月 7 日首次挂出，6 月更新到 v5，arXiv:2405.04434
- 文章：2026-12-03
