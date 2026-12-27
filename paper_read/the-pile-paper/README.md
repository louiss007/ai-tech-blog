# The Pile 论文精读 — 公众号单篇

`the-pile-paper.md` / `the-pile-paper.html` 是对论文《The Pile: An 800GB Dataset of Diverse Text for Language Modeling》的精读文章，单篇完整版，约 8,200 汉字。

文章的主线不是“825GiB 有多大”，而是论文标题里的三个关键词：Diverse Text、Language Modeling、Dataset。它拆了 22 个子集的来源与处理管线、按质量加权的配比、逐子集 BPB 评测、1.3B 模型的训练对比，以及论文最特别的部分：脏话、性别、宗教、种族、同意、版权与更广影响。

核心结论：Pile 的贡献不是“更大的爬虫”，而是“多来源 + 高质量 + 可复现 + 可审计”。它证明了多样性对跨域泛化的价值，也暴露了去重、语言覆盖、同意与版权这些没有终点的难题。论文的立场是“记录，而不是删除”。

## 文件说明

| 文件 | 说明 |
|---|---|
| `the-pile-paper.md` | 公众号正文源稿，唯一事实来源 |
| `the-pile-paper.html` | 内联样式 HTML，可直接粘贴到公众号 |
| `images/fig01-pile-composition.svg` | 22 个子集的有效大小与来源类型 |
| `images/fig02-pile-pipeline.svg` | 从 22 个来源到 825 GiB 的四段式管线 |
| `images/fig03-pile-bpb.svg` | Pile 总体 BPB scaling 与 8 个子集差异 |
| `images/fig04-pile-vs-cc.svg` | Pile vs CC-100 vs raw CC 的三组对比 |
| `images/fig05-pile-audit.svg` | 语言、脏话、性别、情感与同意的数据体检 |
| `images/*.png` | 5 张 2x PNG，1500 宽 |
| `make_diagrams.py` | 生成 5 张 SVG |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |
| `build_wechat.py` | Markdown → 内联样式 HTML |
| `verify_layout.py` | 375px / 430px 溢出与图片加载检查 |
| `source/` | 论文 PDF 与抽取文本（paper_layout.txt、paper_plain.txt） |

## 内容结构

| 小节 | 内容 |
|---|---|
| 00 | 论文速览、一句话结论、四个关键数字、800GB 与 825.18 GiB 的口径 |
| 01 | 三个问题；四个贡献；为什么“数据文档”也算贡献 |
| 02 | 22 个子集总表；原始大小、权重、epochs、有效大小；8 类来源 |
| 03 | Pile-CC 的 WARC/jusText 管线；OWT2、GitHub、Stack Exchange、ArXiv、PMC 等 |
| 04 | 质量加权；Wikipedia 3 遍、PG-19 2.5 遍；97.4% 英语；文档长度与划分 |
| 05 | BPB 公式；逐文档评测；GPT-2/GPT-3 零样本 scaling；子集差异 |
| 06 | 1.3B 模型、40GB 控制变量；Pile vs CC-100 vs raw CC；过度过滤的反例 |
| 07 | LDA 主题；脏话；性别、宗教、种族共现与情感；方法局限 |
| 08 | 同意的三个层级；5 个子集；美国 fair use 论证；分发也可能侵权 |
| 09 | AI 时间线；负面 LM 输出；“理解但不采纳”；排除的三个数据集 |
| 10 | 十条局限：去重、语言、泄漏、偏见、同意、质量、评测、基准漂移等 |
| 11 | 遗产：开源模型、跨域评测、数据文档、后续数据工作 |
| 12 | 三句话结论 |
| 参考文献 | 30 条 |

## 关键数字与口径

| 数字 | 出处 | 说明 |
|---|---|---|
| 825.18 GiB / 1254.20 GiB | Table 1 | 原始大小 / 按 epoch 加权后的有效大小 |
| 22 / 14 | §1、Table 1 | 22 个子集；14 个新构建的数据集 |
| 97.4% | §5.2 | fastText 估计的英语占比，低资源语言不可靠 |
| 0.29335 | §3.1 | Pile 上 GPT-2 tokens / UTF-8 byte |
| 1.2253 → 0.7177 | Table 2 | GPT-2 small → GPT-3 davinci 的 Pile 总体 BPB |
| 0.9433 / 1.3293 / 1.1275 | Table 3 | Pile / CC-100 / raw CC 的 Pile 测试 BPB |
| 5.59 / 8.27 / 11.75 | Table 3 | WikiText PPL |
| 12.78 / 11.78 / 19.84 | Table 3 | LAMBADA PPL；Pile 略差于 CC-100 |
| 50.1 / 49.7 / 43.8 | Table 3 | LAMBADA ACC；Pile 与 CC-100 基本持平 |
| 28% / 26% | §D.2 | OpenWebText2 / Common Crawl 的重复率 |
| 3.0 / 2.5 | Table 1 | Wikipedia / PG-19 的 epochs |
| 5 | §6.5 | 既非 ToS 合规、也无作者同意的子集数 |

口径提醒：

- **标题的 800GB 与正文的 825.18 GiB 不是同一个单位**：825.18 GiB 约等于 886 GB；
- **1254.20 GiB 是“训练时看到的字节数”**，不是磁盘占用；它包含高质量子集被重复采样的部分；
- **97.4% 英语是 fastText 估计**：论文自己说，对低资源语言没有可靠结论；
- **GPT-3 尺寸是假设**：ada/babbage/curie/davinci 对应 2.7B/6.7B/13B/175B 并非 OpenAI 公开信息；
- **GPT-3 的 BPB 只用了十分之一测试集**，Ubuntu IRC、BookCorpus2、PhilPapers 除外；
- **Pile vs CC-100/raw CC 是 40GB 控制变量**：论文说这对 CC-100 更有利，因为它的真实规模只有 Pile 的约 1/3；
- **BPB 是逐文档计算**，不是把所有文档拼成一条长序列；越低越好；
- **LAMBADA 不是 Pile 的强项**：PPL 12.78 对 CC-100 的 11.78 略差，ACC 50.1 对 49.7 略好，论文的措辞是 negligible changes；
- **1.3B 训练对比是单次结果**：没有方差估计；BPB 也不等于生成质量、对话能力或多步推理；
- **没有全 Pile 去重**：只在 OWT2 和 Pile-CC 内部去重；训练/验证/测试之间仍可能有重复；
- **偏见分析是初步的**：共现、模板、情感分类器都有局限；只统计 he/she；没有交叉性分析；不是因果结论；
- **同意与版权讨论只针对美国**，且论文明确声明不是法律建议；5 个子集不满足 ToS + 作者同意；
- **正文表格把 GiB 四舍五入到 0.1**，精确值见论文 Table 1；图 1 使用精确到 0.01 的有效大小；
- **所有图都是按论文数字重绘的示意图**，不是论文原图。

## 构建命令

```bash
cd paper_read/the-pile-paper

python3 make_diagrams.py
python3 render_diagrams.py
python3 build_wechat.py
python3 verify_layout.py
```

依赖：`pygments`、`playwright`（Chromium）。

## 发布检查

- 标题 `The Pile 论文精读：825GiB，22 个来源` 在 375px 与 430px 下自动换行，无强制 `<br>`；
- 375px 与 430px 下 `bodyScroll` 分别等于 375 / 430，无横向溢出；
- 6 张表在 375px 下均无横向溢出；
- HTML 中 `links=0`、`classes=0`、`pre=0`、`code=0`；
- 5 张图全部加载，`naturalWidth=1500`；
- 文末 `## 参考文献` 共 30 条；
- 无外链、无营销式表达；
- 正文约 8,200 汉字，14 个 H2。
