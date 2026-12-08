# Qwen2.5 论文精读 — 公众号单篇

`qwen2.5-paper.md` / `qwen2.5-paper.html` 是对论文《Qwen2.5 Technical Report》的精读文章，单篇完整版，约 7,700 汉字。

文章按论文结构回答四个问题：18T 数据是怎么筛出来的、百万级 SFT 怎么造、DPO 与 GRPO 怎么接力、128K / 1M 上下文到底是怎么来的；后半程再拆基座与 Instruct 评测、自建中英文、多语言、奖励模型和长上下文。

## 文件说明

| 文件 | 说明 |
|---|---|
| `qwen2.5-paper.md` | 公众号正文源稿，唯一事实来源 |
| `qwen2.5-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型家族、三句话结论 |
| 01 | 7 个稠密 + 2 个 MoE API；3B/14B/32B 回归；57B-A14B 退出开放权重 |
| 02 | GQA、SwiGLU、RoPE、QKV bias、RMSNorm；151,643 token + 22 控制 token |
| 03 | 7T → 18T 的四条数据改造；过滤、数学/代码、合成数据、配比纠偏 |
| 04 | 超参数 scaling law：44M–14B 稠密、44M–1B 激活 MoE、0.8B–600B token |
| 05 | 4K → 32K 训练；ABF 把 RoPE base 提到 1M；YARN + DCA 4 倍外推；Turbo 1M |
| 06 | 超过 1M SFT；九个补强方向；2 epochs、32K 序列、lr 7e-6→7e-7 |
| 07 | 离线 DPO：约 150K 对、1 epoch、lr 7e-7、Online Merging Optimizer |
| 08 | 在线 GRPO：每 query 8 条、batch 2048、RM 六维；奖励模型评测反思 |
| 09 | 基座评测：72B 逼近 405B；7B / 3B / 0.5B 的分数与倒退项 |
| 10 | Instruct 评测：72B 与 405B 的 7 胜 6 负；Turbo 8/10 与表格对不上 |
| 11 | 自建中英文：中文知识/数学/推理强；英文仍不是第一梯队 |
| 12 | 多语言 9 项 7 第一；RM 四套基准；RULER / LV-Eval 的长上下文收益 |
| 13 | 五个贡献、八个空白、五个“正文 vs 表格”的具体例子 |
| 14 | 选型建议、与 Qwen2/Qwen3 的关系、一句话总结 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 18T | §3.1 | 预训练 token 总量；Qwen2 是 7T，Qwen1.5 是 3T |
| 151,643 + 22 | §2 | 常规 token + 控制 token；Qwen2 只有 3 个控制 token |
| 7 / 2 | §1 | 7 个稠密开放模型 + 2 个 MoE API |
| 32K / 128K / 1M | Table 1 / §3.3 | 0.5B–3B、7B–72B、Turbo 的上下文 |
| 超过 1M | §4.1 | SFT 样本数 |
| 150K | §4.2 | 离线 DPO 偏好对 |
| 8 | §4.3 | GRPO 每个 query 的采样数 |
| 2,048 | §4.3 | 全局 batch；每个 episode 也是 2,048 个样本 |
| 32,768 / 131,072 | §3.3 | 开放模型训练 / 外推上下文 |
| 262,144 / 1M | §3.3 | Turbo 训练 / 外推上下文 |
| 86.1 / 62.1 / 91.5 | Table 2 | 72B 基座 MMLU / MATH / GSM8K |
| 59.1 | Table 2 | 72B 基座 HumanEval；低于 Qwen2-72B 的 64.6 |
| 71.1 / 83.1 / 55.5 | Table 6 | 72B-Instruct MMLU-Pro / MATH / LiveCodeBench |
| 81.2 / 9.35 | Table 6 | 72B-Instruct Arena-Hard / MT-Bench |
| 9 / 13 | Table 6 | Plus 超过 72B-Instruct 的项数 |
| 5.9 | Table 2 | Plus MMLU-Pro 64.0 对 72B 58.1 |
| 7 / 9 | Table 13 | 72B 多语言第一的项数 |
| 95.1 / 88.4 | Table 16 | 72B RULER 平均 / 128K |
| 50.9 / 27.0 | Table 17 | 72B LV-Eval 128K 有/无 DCA + YARN |
| 12.5 / 3.2–4.3 | §5.2.4 | Turbo 1M 注意力计算降低 / TTFT 加速 |

八个口径提醒：

- 18T 是预训练 token 总量，不是唯一 token；报告没有给去重后的数量；
- 128K 是 7B 以上的能力，0.5B/1.5B/3B 仍是 32K；
- 1M 只属于 Turbo（API），不是开放权重能力；
- 72B-Instruct 与 405B 是 7 胜 6 负，不是全面超过；
- 基座 HumanEval 从 Qwen2-72B 的 64.6 掉到 Qwen2.5-72B 的 59.1；
- 正文说 Turbo 在 10 项里 8 项超 14B，Table 7 的 13 项里只赢 6 项；
- 正文说 72B 英文内部基准除 IF 外全部追平/超过 405B，Table 11 里 Knowledge 和 Comprehension 都更低；
- 3B 是 Qwen Research 许可，72B 是 Qwen 许可，不是全系 Apache 2.0。

## 构建命令

```bash
cd paper_read/qwen2.5-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `scrollWidth=430`；375px 下 `scrollWidth=375`，均无横向溢出；
- 27 张表全部无横向溢出，含 5 列 / 6 列 / 7 列数值表；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 7,700 汉字 / 27 表 / 4 图 / 60 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `qwen2.5-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Qwen2.5 Technical Report，Qwen Team，2024 年 12 月 19 日，arXiv:2412.15115；v2 2025 年 1 月 6 日
- 文章：2026-12-03
