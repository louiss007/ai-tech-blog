# DeepSeekMoE 论文精读 — 公众号单篇

`deepseek-moe-paper.md` / `deepseek-moe-paper.html` 是对论文《DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models》的精读文章，单篇完整版，约 8,300 汉字。

文章的主线不是“16B 追平 7B”，而是“MoE 多出来的参数为什么没有被用好”。前半程先算 MoE 的参数/算力账，再拆两种病症（知识混合、知识冗余）、两个动作（细粒度切分、共享专家隔离）和两个负载均衡损失；后半程依次拆 2B 验证、与 GShard×1.5 / Dense×16 的上界对比、消融、三个专业化探针、16B、SFT 对齐、145B，最后讨论局限与 V2/V3/R1 的后视镜。

## 文件说明

| 文件 | 说明 |
|---|---|
| `deepseek-moe-paper.md` | 公众号正文源稿，唯一事实来源 |
| `deepseek-moe-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-04.svg` | 4 张配图的矢量源文件 |
| `images/fig01-04.png` | 4 张 2x PNG，1500×860 |
| `make_diagrams.py` | 生成 4 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、2B/16B/145B、三句话结论、三个关键数字 |
| 01 | 通用 MoE 公式；2.0B/0.3B/6.7×；省算力不省显存和通信 |
| 02 | 知识混合与知识冗余；为什么 8/16 个专家不够用 |
| 03 | 细粒度切分：mN 个专家激活 mK；120 → 44 亿种组合 |
| 04 | 共享专家隔离：K_s 个常亮；原型来自 DeepSpeed-MoE |
| 05 | 专家级/设备级均衡损失；α₁=0.01/0.001/0.003，α₂=0.05 |
| 06 | 2B 设置：9 层、d 1280、100B token、8K 词表 |
| 07 | Table 1：同参数同算力 11 项全胜 GShard |
| 08 | Table 2/8/9/10：追平 GShard×1.5、贴住 Dense×16 |
| 09 | 消融：共享专家、细粒度、共享比例 1:7/1:3/1:1 |
| 10 | 三个探针：屏蔽 top 专家、拿掉共享专家、少激活 |
| 11 | 16B 配置；40.5% 算力；单卡 40GB；2.5× 推理 |
| 12 | Table 3+4：知识题强、多选题弱的结构性原因 |
| 13 | SFT：140 万条、8 epoch；Table 5 |
| 14 | 145B：28.5% / 18.2%；Table 6 的 245B token 口径 |
| 15 | 局限：验证规模、探针、路由统计、训练稳定性、语料混淆 |
| 16 | V2/V3/R1：哪些继承、哪些改掉 |
| 17 | 结论：固定预算下的参数再分配 |
| 参考文献 | 60 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 2B / 0.3B | Table 1 / §4.1.3 | 验证模型的总参数 / 激活参数；16 个 FFN 当量 / 2 个 |
| 64 / 8 | §4.2 | 2B 专家数（1 共享 + 63 路由）/ 激活数（含共享） |
| 2.0B vs 2.9B | Abstract | DeepSeekMoE 2B 打平 GShard 2.9B（1.5× 专家参数与算力） |
| 1.808 / 1.806 | Table 2 | Pile 损失：DeepSeekMoE vs Dense×16 上界 |
| 4.3T / 24.6T | Table 2 | 每 2K token FLOPs；上界是 5.7 倍算力 |
| 1.808 → 2.414 | §4.5 | 拿掉共享专家后的 Pile 损失 |
| 8 / 100B | §4.1 | 2B 的词表 / 训练 token |
| 16.4B / 2.8B | Table 3 | 16B 的总参数 / 激活参数 |
| 74.4T / 183.5T | Table 3 | 16B vs DeepSeek 7B 的每 4K token FLOPs |
| 40.5% / 39.6% | Table 3/4 caption | 对 DeepSeek 7B / LLaMA2 7B 的算力比 |
| 0.74 / 0.75 / 0.76 | Table 3/4 | Pile BPB：16B / DeepSeek 7B / LLaMA2 7B |
| 45.0 / 48.2 / 45.8 | Table 3/4 | MMLU：16B / DeepSeek 7B / LLaMA2 7B |
| 26.8 / 14.6 | Table 4 | HumanEval：16B vs LLaMA2 7B |
| 1.4M / 8 | §6.1 | SFT 数据量 / epoch |
| 144.6B / 22.2B | Table 6 | 145B 的总参数 / 激活参数 |
| 585.6T / 2057.5T | Table 6 | 145B vs 67B 的每 4K token FLOPs；28.5% |
| 374.6T | Table 6 | 半激活 142B 的 FLOPs；对 67B 是 18.2% |
| 245B | Table 6 | 145B 与三个对照模型的训练 token 都写 245B |
| 1:3 | §4.4 | 放大时采用的共享 : 激活路由比例 |

八条口径提醒：

- 2B 验证用 100B token、8K 词表、9 层；16B 用 2T token、100K 词表、28 层。两者不能直接外推，论文的架构排序只在 2B 规模做；
- “40% 算力”是 FLOPs 比（6 × 激活参数 × token），不是显存比；16.4B 参数仍要全部放下，只是能塞进 40GB；
- 16B 的注意力参数只有约 0.5B，DeepSeek 7B 有 2.5B；MMLU/CEval/CMMLU 落后被论文归因于此，这是解释而不是消融证明；
- “贴住上界”只在 2B–13B、100B token 验证；论文原话是 “at least at the scale of about 2B parameters and 100B training tokens”；
- Dense×16 是用 16 个共享专家刻意构造的上界（同总 FFN 参数），不是常规 1:2 注意力/FFN 比例的稠密模型；
- 共享/路由比例 1:7、1:3、1:1 的 Pile 是 1.808/1.806/1.811，差异很小；1:3 是“边际更好”，不是显著最优；2B 主模型实际用 1:7；
- Table 6 的四个模型训练 token 都标 245B，表里的 67B 不是最终 2T 版本：其 MMLU 45.1 / HumanEval 23.8 远低于 DeepSeek LLM 报告的 71.3 / 42.7。“28.5% 追平 67B”是等 token 预算的结论；
- 与 LLaMA2 7B 的数学/代码/中文优势有语料因素，论文自己承认；CHID 89.4 对 37.9 主要因为 LLaMA2 几乎没训中文。

两个容易误读的数字：

- 2B 的“2B”是总参数，激活只有 0.3B；引用时要写清是哪一个；
- 图 3（论文 Figure 3）的消融只有归一化柱状图，没有逐项数字，不能精确引用单项增益。

## 构建命令

```bash
cd paper_read/deepseek-moe-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题无 `<br>`，由 430px 宽度自然换行；
- 430px 视口下 `bodyScroll=430`；375px 下 `bodyScroll=375`，均无横向溢出；
- 16 张表全部无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 4 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 60 条；
- 无外链、无营销式表达。

当前基线：

```text
正文：约 8,300 汉字 / 16 表 / 4 图 / 60 文献
HTML：430px 与 375px 无溢出，links=0，classes=0，pre=0，code=0
图片：4 张，1500×860
```

## 发布方式

1. 用浏览器打开 `deepseek-moe-paper.html`；
2. 全选复制，粘贴到公众号编辑器；
3. 如果图片没有自动带入，手动上传 `images/` 下的 4 张 PNG；
4. 手机预览，确认表格和 4 张图没有横向滚动。

## 版本

- 论文：DeepSeekMoE: Towards Ultimate Expert Specialization in Mixture-of-Experts Language Models，DeepSeek-AI，2024 年 1 月 11 日，arXiv:2401.06066v1
- 文章：2026-12-03
