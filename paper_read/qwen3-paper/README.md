# Qwen3 论文精读 — 公众号单篇

`qwen3-paper.md` / `qwen3-paper.html` 是对论文《Qwen3 Technical Report》的精读文章，单篇完整版，约 6,900 汉字。

文章按论文结构回答四个问题：36T token 和 119 种语言是怎么来的、三阶段预训练怎么排、四阶段后训练怎么把“思考 / 非思考”合进一个模型、强到弱蒸馏为什么能让小模型越级。

## 文件说明

| 文件 | 说明 |
|---|---|
| `qwen3-paper.md` | 公众号正文源稿，唯一事实来源 |
| `qwen3-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、模型家族、三句话结论 |
| 01 | 6 稠密 + 2 MoE；QK-Norm；去共享专家；151,669 词表 |
| 02 | 36T token、119 种语言、PDF 抽取 + 合成数据、实例级配比 |
| 03 | 30T 通用 → 5T 推理 → 数千亿长上下文；ABF / YARN / DCA |
| 04 | 235B / 32B / 8B 基座评测；MoE 的 1/5、1/2、1/10 效率账 |
| 05 | 后训练两个目标、四个阶段、小模型蒸馏分支 |
| 06 | 长 CoT 冷启动：query / response 两道过滤、六条规则、少样本少步数 |
| 07 | 推理 RL：3,995 对验证题、GRPO、AIME 70.1 → 85.1 |
| 08 | 模式融合：`/think`、`/no_think`、空 think 块、思考预算 |
| 09 | 通用 RL：20+ 任务、三类奖励、Agent 多轮交互 |
| 10 | 强到弱蒸馏：off-policy + on-policy、1/10 GPU 小时 |
| 11 | 235B / 32B / 8B / 14B / 30B-A3B 后训练评测与六个口径 |
| 12 | 三个讨论：预算 scaling、蒸馏 vs RL、融合与通用 RL 的代价 |
| 13 | RULER、多语言覆盖、六条局限、开放策略与结论 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 36T | §3.1 | 预训练 token 总量；Qwen2.5 约 18T |
| 119 | §3.1 | 支持的语言和方言；系统评测只覆盖几十种 |
| 151,669 | §2 | BBPE 词表大小 |
| 30T+ / 5T / 数千亿 | §3.2 | 三阶段 token 量 |
| 3,995 | §4.2 | 推理 RL 的 query-verifier 对 |
| 70.1 → 85.1 | §4.2 | 235B 的 AIME’24 在 170 步 RL 内的变化 |
| 85.7 / 81.5 | Table 11 | 235B 思考模式 AIME’24 / AIME’25 |
| 70.7 / 2056 | Table 11 | 235B 思考模式 LiveCodeBench / CodeForces |
| 70.8 | Table 11 | 235B 思考模式 BFCL v3 |
| 71.1 / 78.7 / 84.3 | Table 11 | 235B 思考模式 GPQA / INCLUDE / MMMLU |
| 96.1 / 89.2 / 62.5 | Table 12 | 235B 非思考 Arena-Hard / MMLU-Redux / LiveBench |
| 81.4 / 72.9 | Table 13 | 32B 思考模式 AIME’24 / AIME’25 |
| 76.0 / 67.3 | Table 17 | 8B 思考模式 AIME’24 / AIME’25 |
| 74.4 / 65.5 | Table 21 | 8B on-policy 蒸馏 AIME’24 / AIME’25 |
| 1,800 / 17,920 | Table 21 | 蒸馏 vs RL 的 GPU 小时 |
| 93.3 / 86.7 | Table 21 | 蒸馏后 AIME’24 / AIME’25 的 Pass@64 |
| 88.7 → 98.9 | Table 22 | ThinkFollow：阶段 3 → 阶段 4 |
| 95.0 / 90.6 | Table 23 | 235B 非思考 RULER 平均 / 128K |
| 92.2 / 86.0 | Table 23 | 235B 思考 RULER 平均 / 128K |

八个口径提醒：

- 基座分数和后训练分数不能混用；AIME’24 85.7 是后训练思考模式，基座 MATH 是 71.84；
- 思考 / 非思考是同一模型两种模式，AIME’24 85.7 对 40.1，不是两个模型；
- 235B 是总参数，22B 是每 token 激活参数；比较时要说清；
- AIME 每题采样 64 次取平均，不是单次 pass@1；最大输出 32,768，AIME 放宽到 38,912；
- 跨论文的闭源数字来自不同评测框架，不是受控实验；
- “119 种语言”是支持，不是每种都系统评测；Belebele 只测 80 种，排除 42 种未优化语言；
- 思考模式在长上下文检索（RULER）上反而比非思考模式低，论文归因于思考内容干扰检索；
- 报告没有安全章节，也没有 GPU 数、总算力、训练时长；安全测试和成本评估要自己做。

一个容易误读的数字：235B 非思考模式的 Arena-Hard 96.1 是表里最高，但 IFEval 83.2 是表里最低；这只能说明“会聊天”和“严格听指令”不是一回事，不能推出“偏好对齐全面领先”。

## 构建命令

```bash
cd paper_read/qwen3-paper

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
- 文末 `## 参考文献` 共 74 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 6,900 汉字 / 25 表 / 4 图 / 74 文献
HTML：430px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `qwen3-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：Qwen3 Technical Report，Qwen Team，2025 年 5 月 14 日，arXiv:2505.09388
- 文章：2026-12-03
