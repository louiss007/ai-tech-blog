# RAG 文档解析技术详解：方法、工具与文档类型实战

> 面向读者：正在构建 RAG、知识库问答、文档检索、合同审查或 Agent 记忆系统的工程师与架构师。
>
> 文章定位：不把文档解析当成“把 PDF 转成文本”的预处理，而是把它作为 RAG 的**结构恢复**问题来讨论：解析要恢复哪些结构、有哪些方法和工具、不同文档类型怎么落地、如何评估解析质量，以及解析结果如何与分块和检索衔接。
>
> 版本：v1.0（2026-12）

---

## 摘要

RAG 的离线流水线通常写成：

```text
解析 → 清洗 → 分块 → 元数据 → 嵌入 → 索引
```

解析排在最前面，却经常得到最少的工程投入。很多团队愿意花几周调 embedding、rerank 和 Prompt，却用一个默认配置的 PDF 库处理全部文档。结果是：扫描件解析出空文本，双栏论文被读成交错的两列，表格被碾成一行行散字，页眉页脚和页码混进正文，公式变成乱码。后面的分块、检索和生成再精致，也只能在错误输入上做局部优化。

本文的核心论点有五条：

1. **解析的目标不是“取出字符”，而是“恢复结构”。** 字符、阅读顺序、标题层级、段落、列表、表格、公式、图注、页码和坐标，都是 RAG 需要的信号。
2. **格式决定下限，方法决定上限。** DOCX/HTML 天然带结构；PDF 只有绘制指令；扫描件只有像素。三类输入需要三套方法。
3. **没有万能解析器，只有按页路由的流水线。** 同一份 PDF 里，正文页、扫描页、表格页、公式页可能混在一起，应该逐页判定、逐页降级。
4. **VLM 改变了难页的上限，但没有消除验证成本。** 端到端视觉模型能处理复杂版式，但会漏字、改写、编造坐标，必须做 schema 校验和抽样评估。
5. **解析质量要用下游检索评估，而不只是看 OCR 准确率。** 字符准确率高，不代表阅读顺序对、表格结构对、检索召回高。

一句话总结：**解析是 RAG 质量的上限；解析做错，后面全是补救。**

---

## 阅读约定

1. 代码以 Python 3.10+ 为例，工具版本以官方文档为准；文中会标注 API 发生过大版本变化的地方。
2. 文中的解析结果均为合成或改写片段，不对应真实合同、发票或财报。
3. 性能数字只表示量级，受硬件、分辨率、文档复杂度和并发影响，不作为 benchmark。
4. 开源许可证会变化，商用前请核对仓库的 LICENSE；文中标注的是写作时的常见情况。
5. 本文不展开音频/视频转写、自然图像理解、知识图谱抽取；这些属于相邻问题，只在路由和输出格式处简单提及。

---

## 目录

1. 引言：解析错了，后面全错
2. 输入格式与解析难度分级
3. 解析的核心任务
4. 解析方法全景
5. 工具全景与对比
6. 不同文档类型的解析实战
7. 解析输出：从文本到可检索结构
8. 工程落地：路由、评估、降级与监控
9. 常见坑与误区
10. 选型与默认方案
11. 参考文献

---

# 一、引言：解析错了，后面全错

## 1.1 四个失败场景

**场景一：扫描件解析出空文本。**

一份 80 页的扫描版产品手册，用 `pdftotext` 提取：

```text
（空）
```

PDF 里只有页面图像，没有文本层。解析器没有报错，索引里却只有空字符串。上线后用户提问，系统回答“文档中未找到相关内容”。

**场景二：双栏论文被读成交错文本。**

原始版面：

```text
左栏：注意力机制的核心是……        右栏：实验在 WMT 2014 上………
左栏：它通过 Query 和 Key 计算……   右栏：BLEU 相比基线提升………
```

按内容流顺序提取，可能得到：

```text
注意力机制的核心是…… 实验在 WMT 2014 上……… 它通过 Query 和 Key 计算……
BLEU 相比基线提升………
```

两栏的文字被逐行交错。分块后每个块都语义破碎，检索几乎不可能命中。

**场景三：表格被碾成散行。**

原始表格：

| 参数 | 开发环境 | 生产环境 |
|---|---|---|
| pool_size | 5 | CPU 核数 × 2–4 |
| pool_timeout | 30s | 10s |

纯文本抽取结果：

```text
参数 开发环境 生产环境
pool_size 5 CPU 核数 × 2–4
pool_timeout 30s 10s
```

人类能猜出列关系，模型却不知道 `30s` 属于 `pool_timeout` 还是生产环境。如果表头还被切到上一页，连“这一列是什么”都丢了。

**场景四：页眉页脚和目录污染正文。**

一份 200 页的规范文档，每页顶部都有：

```text
XX 集团内部技术规范    第 3 版    第 47 页
```

如果不去除，这些文本会进入每个块，抬高相似度、干扰 BM25，还会让模型在引用时把页码当成正文内容。目录页更麻烦：它包含大量章节标题，检索时经常排在真正正文前面。

这四个场景的共同点不是“工具不好”，而是**没有把解析当成一个需要设计和评估的环节**。

## 1.2 解析在 RAG 流水线中的位置

```text
离线：原始文档 → 格式探测 → 解析 → 结构归一化 → 质量门禁
              → 清洗 → 分块 → 元数据 → 嵌入 → 索引
在线：查询 → 检索 → 重排 → 上下文组装 → 生成 → 引用回链
```

解析有三个下游消费者：

- **分块器**需要标题层级、段落边界、列表、表格、代码块，才能按结构切分；
- **检索器**需要干净正文、标题路径、关键词，才能建好 BM25 和向量索引；
- **生成器和引用**需要页码、坐标、元素 ID，才能给出可点击的溯源。

同一份解析结果要同时服务三者，所以不能只输出一段纯文本。纯文本丢掉的页码、坐标和表格结构，后面很难补回来。

## 1.3 解析要产出什么：六类信号

| 信号 | 具体内容 | 用途 | 缺失后果 |
|---|---|---|---|
| 字符 | 正文、标题、列表、脚注、图注 | 嵌入、BM25、生成 | 内容缺失或乱码 |
| 阅读顺序 | 多栏、侧栏、脚注、图文的先后 | 正确拼接段落 | 语义交错、块破碎 |
| 版面与层级 | 标题级别、段落、列表、引用块 | 结构感知分块 | 切点随意、面包屑缺失 |
| 表格 | 行列、合并单元格、表头、单位 | 表格问答、数值检索 | 数值失去列语义 |
| 公式 | inline/display、LaTeX | 技术文档问答 | 公式乱码或丢失 |
| 定位与元数据 | 页码、bbox、元素 ID、来源哈希 | 引用、去重、增量 | 无法溯源、无法增量更新 |

这六类信号里，字符是最容易拿到的，阅读顺序和表格结构是最容易丢的，坐标是最容易被忽略但后期最难补的。

## 1.4 三个常见误解

**误解一：“PDF 能选中文字，就能直接解析。”**

能选中文字只说明有文本层，不说明阅读顺序正确、表格有结构、公式可读。原生 PDF 也可能由排版软件生成，内容流顺序和视觉顺序不一致；也可能是“伪文本层”：扫描件经过 OCR 后塞进去的一层文字，字符错了但看起来能复制。

**误解二：“OCR 准确率 99% 就够用了。”**

字符准确率不等于结构准确率。一个双栏页面，字符准确率 99%，但阅读顺序错了，段落仍然不可读。一张合并单元格的表，字符全对，结构错了，数值仍然会串列。评估解析要看字符、结构、阅读顺序和下游检索四层。

**误解三：“上 VLM 就一劳永逸。”**

VLM 擅长处理复杂版式和扫描件，但它会漏字、改写、把相似字符认错、编造不存在的坐标，输出还受生成长度限制。VLM 更适合作为“难页的兜底”，而不是“全量替换”。全量 VLM 的成本、延迟和可复现性，通常撑不起一个大规模知识库。

---

# 二、输入格式与解析难度分级

## 2.1 三种格式本质

| 类型 | 代表格式 | 内部表示 | 解析难点 |
|---|---|---|---|
| 流式/结构化 | DOCX、HTML、Markdown、EPUB | 段落、样式、层级、表格对象 | 样式滥用、隐藏内容、模板噪声 |
| 固定版式 | PDF、OFD | 页面绘制指令、字体、坐标 | 无阅读顺序、无表格语义、文本层可能缺失 |
| 像素 | 扫描 PDF、PNG、JPG、TIFF | 图像像素 | 需要 OCR、版面分析、图像质量差 |

DOCX 和 HTML 有显式结构，解析主要是“按结构遍历 + 去模板”。PDF 没有段落和表格对象，只有“在某个坐标画某个字形”，解析必须从坐标反推结构。扫描件连字形都没有，先要做 OCR。

OFD 在国内电子发票、公文中常见，生态不如 PDF 成熟：能转 PDF 就转，不能转就用专用库，并保留原始文件，方便核对。

这就是为什么“一个解析器打天下”通常失败：三类输入需要的算法完全不同。

## 2.2 难度分级 L1–L5

| 级别 | 文档特征 | 典型例子 | 推荐方法 |
|---|---|---|---|
| L1 | 结构化文本，单栏 | Markdown、HTML 正文、DOCX | 直接遍历结构 |
| L2 | 原生 PDF，单栏，版式简单 | 报告、说明书、公文 | PDF 对象级 + 规则清洗 |
| L3 | 原生 PDF，多栏/复杂版面 | 学术论文、杂志、年报 | 版面分析 + 阅读顺序 |
| L4 | 扫描件，版式规整 | 发票、合同、表单 | OCR + 版面分析 + 字段抽取 |
| L5 | 复杂表格、公式、手写、图表混排 | 财报、试卷、科研论文 | 专用模型或 VLM 兜底 |

难度不是按文件格式划分的，而是按**页面**划分的。同一份 PDF 可能前 10 页是原生文本，中间 5 页是扫描附件，最后 3 页是横向表格。生产系统应该逐页探测，而不是按整份文件选一个解析器。

## 2.3 先探测，再解析

解析前先回答四个问题：

1. 这一页有没有文本层？
2. 文本层是原生生成的，还是 OCR 塞进去的？
3. 页面是单栏、双栏，还是有表格/公式/图片？
4. 页面方向、分辨率、是否加密？

一个最小探测脚本：

```python
import pymupdf  # PyMuPDF >= 1.24；旧版本可 import fitz

def probe(path):
    doc = pymupdf.open(path)
    rows = []
    for i, page in enumerate(doc, 1):
        text = page.get_text("text").strip()
        images = page.get_images(full=True)
        rows.append({
            "page": i,
            "chars": len(text),
            "images": len(images),
            "width": round(page.rect.width),
            "height": round(page.rect.height),
            "rotation": page.rotation,
        })
    return rows

for row in probe("manual.pdf")[:10]:
    print(row)
```

输出示例：

```text
{'page': 1, 'chars': 1842, 'images': 0, 'width': 595, 'height': 842, 'rotation': 0}
{'page': 2, 'chars': 2011, 'images': 0, 'width': 595, 'height': 842, 'rotation': 0}
{'page': 3, 'chars': 0, 'images': 1, 'width': 595, 'height': 842, 'rotation': 0}
```

第 3 页 `chars=0`、`images=1`，基本可以判定为扫描页。

常用的命令行探测工具：

```bash
pdfinfo manual.pdf        # 页数、页面尺寸、加密、PDF 版本
pdffonts manual.pdf       # 字体是否嵌入；无字体通常意味着扫描件
pdftotext -f 1 -l 3 -layout manual.pdf -   # 看前 3 页的文本和版面
qpdf --check manual.pdf   # 检查 PDF 结构是否损坏
```

几个经验阈值：

- 平均每页字符数少于 50，优先按扫描件处理；
- 每页字符数在 50–200，可能是图文混排或稀疏扫描，逐页判断；
- 有文本层但出现大量 `�`、私用区字符、单字符乱码，检查字体编码和 `ToUnicode` 映射；
- 字体列表为空或只有 Type3 字体，文本层通常不可靠；
- 页面有旋转、尺寸异常（如 1 米宽的工程图），先归一化再解析。

---

# 三、解析的核心任务

## 3.1 文本抽取：从字形到字符

PDF 文本抽取的底层是：读取内容流里的字形绘制指令，把 glyph ID 通过字体的编码表映射成 Unicode，再按坐标和基线组织成行和块。

这一步常见的坑：

- **连字与合字**：`ﬁ`、`ﬂ` 可能被映射成一个字符，检索 `fi` 失败；
- **断词连字符**：行尾 `informa-` + 下行 `tion`，需要合并成 `information`；
- **字间距**：PDF 用空格或位移控制间距，抽取结果可能多空格或少空格；
- **竖排与旋转文本**：水印、页边、表格表头可能旋转 90°；
- **隐藏文本**：白色文字、`render mode 3` 的不可见文字，可能是 OCR 层，也可能是恶意注入；
- **字体编码缺失**：没有 `ToUnicode` 时只能猜，中文尤其容易乱码。

不同库的抽取粒度不同：

| 粒度 | 典型 API | 用途 |
|---|---|---|
| 字符 | `page.get_text("rawdict")` | 精确坐标、调试 |
| 词 | `page.get_text("words")` | 列检测、关键词 |
| 行 | `page.get_text("dict")["blocks"][i]["lines"]` | 阅读顺序、段落合并 |
| 块 | `page.get_text("blocks")` | 快速抽取、粗粒度版面 |
| 页面 | `page.get_text("text")` | 纯文本兜底 |

## 3.2 版面分析

版面分析的目标是给页面上的每个区域打标签：

```text
title / section_heading / paragraph / list / table / figure
figure_caption / table_caption / formula / header / footer
page_number / footnote / reference / sidebar
```

两类做法：

**规则/几何启发式。** 用字体大小判断标题，用行距和缩进判断段落，用横线判断表格，用页面顶部/底部的重复文本判断页眉页脚。优点是快、可解释、无需 GPU；缺点是对复杂版式脆弱。

**深度学习版面模型。** 在 DocLayNet、PubLayNet 等数据集上训练检测器或分割模型，输出区域类别和 bbox。代表模型有 LayoutLMv3、DiT、YOLO 系版面检测器，以及各工具自带的模型。优点是对多栏、图文混排更稳；缺点是需要模型下载/GPU，类别体系与业务不完全对齐。

版面分析的质量直接决定阅读顺序和表格识别的上限。区域框错了，后面的排序和结构识别都会错。

## 3.3 阅读顺序重建

PDF 不存储阅读顺序。内容流的顺序可能是作者编辑顺序，也可能是排版软件的输出顺序，和视觉阅读顺序不一定一致。

阅读顺序的常见方法：

1. **投影/空白检测**：统计横向和纵向的空白带，切出栏和区域，再按“先上后下、先左后右”排序。适合规整的双栏、三栏。
2. **XY-cut**：递归地用水平/垂直切割线把页面切成矩形块，形成阅读树。对表格和复杂版面需要额外规则。
3. **版面模型 + 排序模型**：先检测区域，再用规则或 LayoutReader 一类模型预测阅读顺序。对侧栏、脚注、跨栏标题更稳。
4. **VLM 端到端**：直接把页面图像交给模型，让它按阅读顺序输出 Markdown。省事，但顺序错误不易发现。

一个只适用于规整双栏的简化实现：

```python
def two_column_text(page):
    words = page.get_text("words")
    mid = page.rect.width / 2

    def key(w):
        return (round(w[1], 1), w[0])

    left = [w for w in words if (w[0] + w[2]) / 2 < mid]
    right = [w for w in words if (w[0] + w[2]) / 2 >= mid]
    return (
        " ".join(w[4] for w in sorted(left, key=key)),
        " ".join(w[4] for w in sorted(right, key=key)),
    )
```

这段代码处理不了跨栏标题、通栏图表和脚注。生产系统不要自己写通用阅读顺序，优先用版面模型或成熟工具的输出。

判断阅读顺序是否正确的实用方法：抽 20 个页面，人工看解析出的段落是否连续；或者用“相邻句子的语言模型困惑度”做自动抽检，顺序错了困惑度会明显升高。

## 3.4 表格识别

表格识别通常分四步：

```text
表格检测 → 结构识别 → 单元格文本 → 序列化
```

**表格检测**：在页面上找到表格区域。规则方法找横竖线；模型方法做区域检测。

**结构识别**：确定行数、列数、合并单元格、表头行。这是最难的一步。线框表可以用线检测；无框表要靠文本对齐和模型。合并单元格、跨页表、嵌套表是主要失败点。

**单元格文本**：把 OCR 或文本层的结果分配到单元格。单元格内换行、项目符号、单位都要保留。

**序列化**：输出 HTML、Markdown、CSV 或 JSON。不同格式保留的信息不同：

| 格式 | 保留合并单元格 | 保留表头语义 | 适合下游 |
|---|---|---|---|
| HTML | 是（rowspan/colspan） | 部分 | LLM、浏览器 |
| Markdown | 否 | 部分 | 嵌入、展示 |
| CSV | 否 | 否 | 数据分析 |
| JSON（cell 级） | 是 | 是（可带 bbox） | 结构化检索 |

Markdown 表格最易读，但会丢合并单元格和单元格内多行。对财报、复杂参数表，建议同时保留 HTML 或 cell 级 JSON。

## 3.5 公式识别

公式分 inline 和 display 两类。inline 公式混在段落里，display 公式独立成行，常带编号。

解析目标通常是 LaTeX：

```latex
\mathrm{Attention}(Q,K,V) =
\mathrm{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V
```

公式解析的难点：

- 上下标、分式、根号、矩阵、分段函数；
- 手写公式和印刷公式差异大；
- 公式里的中文、单位、特殊符号；
- 公式编号与正文引用（“由式 (3) 可得”）需要建立关联。

工具上，Nougat、pix2tex、Mathpix、MinerU 都支持公式转 LaTeX。Nougat 面向整页学术 PDF，pix2tex 面向单张公式图片，Mathpix 是商业 API。公式输出一定要做 LaTeX 编译校验，至少检查括号和 `\frac` 参数是否配对。

## 3.6 图片与图注

RAG 里的图片有三种处理方式：

1. **只保留图注**：把 `图 3：不同分块策略的召回率对比` 作为文本，图片本身不入库。成本最低，适合图片信息密度低的场景。
2. **图片 + 图注一起嵌入**：用多模态 embedding 或 VLM 生成图片描述，和图注拼成一个块。适合图表、架构图、流程图。
3. **图片单独索引**：图片存对象存储，元数据里放页码、bbox、图注、描述，检索命中后把图片 URL 交给生成模型。适合需要展示原图的场景。

图注与图片的关联不能只靠“最近的下方文本”。双栏论文里，图注可能在图的另一栏；跨页时图注可能在下一页。用版面模型输出的 caption 区域和 figure 区域做匹配，比纯距离规则可靠。

## 3.7 OCR

OCR 的经典流水线：

```text
图像预处理 → 文本检测 → 文本识别 → 后处理
```

**预处理**：去噪、二值化、去斜、透视校正、去水印、提高 DPI。扫描件建议 300 DPI；低分辨率放大后 OCR 通常比直接识别好，但过度锐化会引入伪影。

**文本检测**：找出文字行/词的框。弯曲文本、竖排、表格线相交处是难点。

**文本识别**：把图像区域转成字符。中文、英文、数字混排要选对应语言包；手写体需要专门模型。

**后处理**：词典纠错、正则约束（日期、金额、编号）、版面约束（同一列字号一致）。

OCR 结果一定要保留置信度。低置信度区域是质量门禁和人工复核的入口。

## 3.8 元数据与坐标

每个解析出的元素至少带这些字段：

```json
{
  "id": "p12-e003",
  "type": "paragraph",
  "page": 12,
  "bbox": [72.0, 180.5, 523.2, 246.8],
  "source": "manual.pdf",
  "parser": "docling@x.y",
  "confidence": 0.97
}
```

`bbox` 用 PDF 坐标系（左下或左上，取决于工具）还是归一化坐标，要在团队内统一。页码从 1 开始还是从 0 开始，也要统一。引用回链依赖于这两件事，一旦混乱，前端高亮就会错位。

---

# 四、解析方法全景

## 4.1 六类方法

| 方法 | 原理 | 优点 | 局限 | 代表工具 |
|---|---|---|---|---|
| 文本流解析 | 直接遍历 DOCX/HTML 的结构 | 快、结构准、无需模型 | 只适用于结构化格式 | python-docx、trafilatura、pandoc |
| PDF 对象级 | 读 PDF 绘制指令和坐标 | 快、坐标全、可定制 | 无版面语义、无阅读顺序 | PyMuPDF、pdfplumber、pdfminer.six |
| 规则/启发式 | 字体、线、空白、重复文本 | 可解释、零 GPU、易调 | 复杂版式脆弱 | 自写脚本、pdfplumber |
| 深度学习 pipeline | 版面检测 + OCR + 表格/公式模型 | 本地、结构化、带 bbox | 模型多、依赖 GPU、版本复杂 | Docling、MinerU、Unstructured、marker |
| 端到端 VLM | 页面图像 → Markdown/JSON | 复杂版式适应性强 | 幻觉、成本、不可复现 | GPT-4o/Claude/Qwen-VL、olmOCR、dots.ocr |
| 商业文档 API | 云端预训练模型 + 字段抽取 | 开箱即用、准确率高 | 按页计费、数据出境、定制受限 | Azure DI、Textract、Document AI、LlamaParse |

这六类不是互斥的。生产系统常见的组合是：结构化格式走文本流，原生 PDF 走对象级或轻量 pipeline，扫描页走 OCR pipeline，难页走 VLM 兜底。

## 4.2 文本流解析：DOCX、HTML、EPUB

**DOCX。** DOCX 本质是 ZIP + XML，段落有样式（Heading 1/2、Normal、List Paragraph），表格是显式对象。解析时优先用样式恢复层级，而不是猜字号。

```python
from docx import Document

doc = Document("spec.docx")
for p in doc.paragraphs:
    if not p.text.strip():
        continue
    style = p.style.name
    level = 0
    if style.startswith("Heading "):
        level = int(style.split()[-1])
    print({"style": style, "level": level, "text": p.text})

for t in doc.tables:
    for row in t.rows:
        print([cell.text for cell in row.cells])
```

DOCX 的坑：

- 样式被滥用：全文都是 `Normal`，标题靠加粗和字号区分；
- 列表编号存在 `numbering.xml` 里，`python-docx` 不直接给出编号文本；
- 修订记录、批注、隐藏文字可能被一起导出；
- 文本框、SmartArt、嵌入式 Excel 表格不在 `paragraphs`/`tables` 里；
- 页眉页脚要单独读 `section.header` / `section.footer`。

需要保真转换时，`pandoc` 往往比手写遍历更省事：

```bash
pandoc spec.docx -t gfm --wrap=none -o spec.md
```

**HTML。** 网页解析的核心是正文抽取，去掉导航、广告、评论、页脚。`trafilatura` 是常用选择：

```python
from trafilatura import fetch_url, extract

html = fetch_url("https://example.com/post")
md = extract(
    html,
    output_format="markdown",
    include_tables=True,
    include_links=False,
    include_formatting=True,
)
print(md)
```

HTML 的坑：

- 正文和模板混在一起，`<article>`、`<main>` 不一定可靠；
- 代码块里的 `<`、`>` 被转义；
- 数学公式可能是 MathML、KaTeX、图片或纯文本；
- 懒加载图片的 `src` 是占位符，真实地址在 `data-src`；
- 分页文章只解析了第一页。

**EPUB。** EPUB 也是 ZIP + XHTML，按 spine 顺序读章节即可；注意脚注、图片和 CSS 隐藏内容。

## 4.3 PDF 对象级解析

这一层不判断版面语义，只把 PDF 里的字符、词、行、块、图片、链接、注释取出来。

**PyMuPDF** 速度快、坐标全，适合做底层抽取和可视化调试：

```python
import pymupdf

doc = pymupdf.open("report.pdf")
page = doc[0]

for block in page.get_text("dict")["blocks"]:
    if block["type"] != 0:      # 0=文本，1=图片
        continue
    for line in block["lines"]:
        text = "".join(span["text"] for span in line["spans"])
        print(round(line["bbox"][0]), round(line["bbox"][1]), text)
```

**pdfplumber** 的强项是字符级坐标和表格：

```python
import pdfplumber

with pdfplumber.open("report.pdf") as pdf:
    page = pdf.pages[0]
    print(page.extract_text())
    for table in page.extract_tables():
        for row in table:
            print(row)
```

**pdfminer.six** 更底层，适合需要自定义布局算法的场景，但 API 繁琐、速度慢。**pypdf** 更偏向页面操作（合并、拆分、加密、元数据），文本抽取质量一般。

这一层的共同局限：它们不知道“这是标题”“这是表格”“这两栏谁先读”。你需要自己写规则，或者把结果交给上层模型。

## 4.4 规则与启发式

在没有 GPU、文档版式稳定的场景，规则方法性价比很高。

**栏检测。** 统计页面横向的字符覆盖，找连续的空白带：

```python
import numpy as np

def column_gaps(words, page_width, min_gap=24):
    cover = np.zeros(int(page_width) + 1)
    for x0, _, x1, *_ in words:
        cover[int(x0):int(x1)] += 1
    gaps, start = [], None
    for x, c in enumerate(cover):
        if c == 0 and start is None:
            start = x
        elif c > 0 and start is not None:
            if x - start >= min_gap:
                gaps.append((start, x))
            start = None
    return gaps
```

**页眉页脚去除。** 同一文本在多数页面的顶部/底部重复出现，就判定为页眉页脚：

```python
from collections import Counter

def repeated_margins(pages, top=0.08, bottom=0.08):
    counter = Counter()
    for page in pages:
        h = page.rect.height
        for x0, y0, x1, y1, text, *_ in page.get_text("blocks"):
            if y1 < h * top or y0 > h * (1 - bottom):
                counter[text.strip()] += 1

    n = len(pages)
    return {t for t, c in counter.items() if c >= max(3, n * 0.5)}
```

**标题识别。** 字号明显大于正文、加粗、单独成行、前后有空白，四个条件同时满足时置信度较高。中文文档还要处理“一、”“1.”“1.1”等编号。

规则方法的优点是可控：每条规则都能解释，误杀可以单独修。缺点是需要针对文档族调参，换一类文档就失效。适合公文、报告、固定模板合同这类版式稳定的语料。

## 4.5 深度学习 pipeline

这类工具把多个模型串起来：

```text
页面图像
  → 版面检测（标题/段落/表格/图片/公式）
  → OCR（扫描区域）
  → 表格结构识别
  → 公式识别
  → 阅读顺序排序
  → Markdown / JSON 输出
```

代表工具：

- **Docling**：IBM 开源，版面模型 + TableFormer，支持 PDF/DOCX/PPTX/XLSX/HTML/图片，输出 Markdown、JSON、DocTags；
- **MinerU**：上海 AI Lab 开源，中文和扫描件表现好，公式、表格、版面模型齐全；
- **Unstructured**：统一的 element 体系，`hi_res` 策略带版面模型和表格结构；
- **marker**：Surya 模型 + Markdown 输出，速度快，可选 LLM 增强；
- **PP-Structure**：PaddleOCR 的版面/表格/文档分析能力。

优点是本地部署、输出带 bbox、可批量处理、结果相对稳定。缺点也明显：模型多、依赖重、GPU 显存要求高、版本升级可能改变输出、复杂表格和公式仍会错。

## 4.6 端到端 VLM

把页面渲染成图片，直接让视觉语言模型输出 Markdown 或 JSON：

```text
你是文档解析器。请把这一页转成结构化 JSON。
要求：
1. 保留标题层级、段落、列表、表格（HTML）、公式（LaTeX）、图注；
2. 每个元素给出 type、text、bbox（归一化到 0-1）；
3. 无法辨认的内容写入 uncertain 数组，不要猜测；
4. 只输出 JSON，不要解释。
```

优点：

- 对复杂版式、扫描件、手写、图表适应性强；
- 不需要单独训练版面/表格/公式模型；
- 输出可以直接是 Markdown，和 LLM 下游衔接好。

缺点：

- **幻觉**：可能补全不存在的词、改写句子、编造表格行；
- **漏字**：长页面、密集小字、页脚容易漏；
- **坐标不可靠**：很多 VLM 的 bbox 是“看起来像”，不是精确检测；
- **不可复现**：温度、模型版本、图像分辨率都会改变输出；
- **成本与延迟**：每页一次多模态推理，大规模语料成本高；
- **上下文长度**：一页可以，整本不行，必须逐页处理。

实践建议：

1. 只对“pipeline 解析失败或低置信度”的页面调用 VLM；
2. 用固定 prompt、`temperature=0`、固定图像 DPI；
3. 输出走 JSON Schema 校验，字段缺失或类型错误直接重试/降级；
4. 抽样人工核对，重点看数字、否定词、条款编号；
5. 不要用 VLM 输出替代原始页面，保留页面图和 bbox 以便复核。

一个 OpenAI 兼容接口的调用示例（vLLM 部署本地 VLM 时也适用）：

```python
import base64
from openai import OpenAI

def image_url(path):
    data = base64.b64encode(open(path, "rb").read()).decode()
    return f"data:image/png;base64,{data}"

client = OpenAI(base_url="http://localhost:8000/v1", api_key="EMPTY")
resp = client.chat.completions.create(
    model="Qwen2.5-VL-7B-Instruct",
    temperature=0,
    messages=[{
        "role": "user",
        "content": [
            {"type": "text", "text": PROMPT},
            {"type": "image_url", "image_url": {"url": image_url("page-12.png")}},
        ],
    }],
)
print(resp.choices[0].message.content)
```

## 4.7 商业文档 API

商业 API 的价值在于“开箱即用 + 预置字段模型 + 运维托管”。

| 产品 | 强项 | 局限 |
|---|---|---|
| Azure AI Document Intelligence | 预置发票/收据/身份证/合同模型，Layout 模型成熟 | 按页计费，数据出境，定制训练有门槛 |
| AWS Textract | 表单、表格、查询（Queries），与 AWS 生态集成 | 复杂版面和阅读顺序一般 |
| Google Document AI | 多语言 OCR、预置处理器、文档拆分 | 同上，成本随功能上升 |
| LlamaParse | 复杂 PDF 转 Markdown，agentic 解析 | 外部依赖，按页计费，结果需复核 |
| Adobe PDF Extract | 原生 PDF 结构还原好 | 扫描件弱，商业授权 |
| Reducto | 高精度结构化输出、表格/图表 | 商业闭源，成本较高 |

商业 API 适合：文档类型固定（发票、表单）、团队不想维护模型、对准确率要求高且预算充足。不适合：数据不能出境、文档量极大、需要深度定制解析逻辑。

## 4.8 方法选择的五个变量

| 变量 | 问题 | 影响 |
|---|---|---|
| 文本层质量 | 原生、OCR 层还是无文本层 | 决定是否需要 OCR |
| 版面复杂度 | 单栏、多栏、表格、公式、手写 | 决定是否需要版面模型/VLM |
| 语言 | 中英混排、小语种、竖排 | 决定 OCR/模型选型 |
| 规模与成本 | 每天多少页、能否用 GPU | 决定本地/云端、全量/抽样 |
| 下游要求 | 是否需要 bbox、表格结构、引用 | 决定输出格式和工具 |

先回答这五个问题，再看工具对比表，比直接问“哪个工具最好”有效得多。

---

# 五、工具全景与对比

## 5.1 工具地图

**一站式解析/转换工具：**

| 工具 | 许可 | 输入 | 输出 | 适合场景 |
|---|---|---|---|---|
| Docling | MIT | PDF、DOCX、PPTX、XLSX、HTML、图片 | Markdown、JSON、DocTags | 通用企业文档、本地部署 |
| MinerU | AGPL-3.0 | PDF、图片 | Markdown、JSON | 中文、扫描件、学术 PDF |
| Unstructured | Apache-2.0 | 20+ 格式 | element 列表、JSON | 多格式统一入库 |
| marker | GPL-3.0 | PDF、图片、DOCX、PPTX | Markdown、JSON、HTML | 快速转 Markdown |
| MarkItDown | MIT | Office、PDF、HTML、音频等 | Markdown | 轻量转换、原型 |
| Apache Tika | Apache-2.0 | 1000+ 格式 | 文本、元数据 | 格式探测、元数据抽取 |

**PDF 底层库：**

| 工具 | 许可 | 强项 | 局限 |
|---|---|---|---|
| PyMuPDF | AGPL-3.0 / 商业 | 快、坐标全、图片/注释/链接 | 无版面语义 |
| pdfplumber | MIT | 字符坐标、表格、可视化调试 | 速度慢、无阅读顺序 |
| pdfminer.six | MIT | 纯 Python、可定制布局分析 | API 低层、慢 |
| pypdf | BSD-3-Clause | 合并、拆分、加密、元数据 | 文本质量一般 |

**专项工具：**

| 工具 | 方向 | 说明 |
|---|---|---|
| Camelot | 表格 | 线框表（lattice）和无框表（stream），依赖 Ghostscript |
| tabula-py | 表格 | Java 后端，简单表格好用 |
| img2table | 表格 | 图片/PDF 表格，输出 DataFrame/HTML |
| TableFormer | 表格结构 | Docling 内置，处理合并单元格 |
| Tesseract | OCR | 成熟、多语言、需预处理 |
| PaddleOCR | OCR/版面 | 中文强，PP-Structure 支持版面/表格 |
| Surya | OCR/版面 | marker 的底层模型，多语言 |
| GROBID | 学术 PDF | 输出 TEI XML，解析标题、作者、参考文献 |
| Nougat | 学术 PDF | 整页转 Markdown + LaTeX，公式强 |
| pix2tex | 公式 | 单张公式图转 LaTeX |
| Mathpix | 公式/文档 | 商业 API，公式和表格精度高 |

**商业 API：**

| 产品 | 典型输出 | 适合 |
|---|---|---|
| Azure AI Document Intelligence | JSON、Markdown、字段 | 发票、表单、合同 |
| AWS Textract | JSON（表格/表单/查询） | AWS 上的票据处理 |
| Google Document AI | JSON、字段 | 多语言文档 |
| LlamaParse | Markdown、JSON | 复杂 PDF 快速入库 |
| Adobe PDF Extract | JSON | 原生 PDF 结构还原 |

## 5.2 一站式开源工具

### Docling

Docling 是当前通用文档解析里比较均衡的选择：MIT 许可、支持格式多、输出 Markdown/JSON/DocTags、内置版面分析和 TableFormer 表格结构。

```python
import json
from docling.document_converter import DocumentConverter

converter = DocumentConverter()
result = converter.convert("annual-report.pdf")

markdown = result.document.export_to_markdown()
data = result.document.export_to_dict()

with open("annual-report.json", "w", encoding="utf-8") as f:
    json.dump(data, f, ensure_ascii=False, indent=2)
```

命令行：

```bash
docling annual-report.pdf --to md --output out/
```

适合：企业报告、产品手册、混合格式知识库。注意：首次运行会下载模型；扫描件需要开启 OCR；复杂表格仍要抽检。

### MinerU

MinerU 对中文、扫描件、公式和表格的支持比较完整，适合学术论文和中文文档。4.x 起 CLI 分成两层：`mineru-kit` 做一次性文件转换，`mineru parse/read` 面向文档库和按页/块读取。

```bash
# MinerU 4.x：单文件转 Markdown
mineru-kit parse paper.pdf -o paper.md --tier standard

# 解析为 JSON；默认只读前 10 页，按返回的 locator 继续读
mineru parse paper.pdf --json
mineru read "doc:ab12cd3/tier:standard/page:12" --json

# 2.x 的旧写法（仍可能见到）
# mineru -p paper.pdf -o out/
# magic-pdf -p paper.pdf -o out/ -m auto
```

输出包含 Markdown/JSON、页面和块级 locator，以及图片资源。注意：AGPL-3.0，商用需评估；GPU 环境更稳；版式极复杂的页面仍可能出错。

### Unstructured

Unstructured 的优势是统一的 element 体系：`Title`、`NarrativeText`、`ListItem`、`Table`、`Image`、`Header`、`Footer`、`PageNumber`。适合把多种格式归一成同一种结构再入库。

```python
from unstructured.partition.pdf import partition_pdf

elements = partition_pdf(
    "manual.pdf",
    strategy="hi_res",          # fast / hi_res / ocr_only
    infer_table_structure=True,
    languages=["chi_sim", "eng"],
)

for el in elements:
    print(el.category, el.metadata.page_number, str(el)[:80])
```

注意：`hi_res` 依赖额外的版面模型和 OCR 依赖；`fast` 只适合有文本层的简单 PDF；表格结构建议开启但要做质量检查。

### marker

marker 的目标是快速转出干净的 Markdown，底层用 Surya 做 OCR/版面，可选 LLM 增强表格和公式。

```bash
marker_single paper.pdf --output_dir out/ --output_format markdown
```

```python
from marker.converters.pdf import PdfConverter
from marker.models import create_model_dict

converter = PdfConverter(artifact_dict=create_model_dict())
rendered = converter("paper.pdf")
print(rendered.markdown)
```

适合：批量 PDF 转 Markdown、论文和技术文档。注意：GPL-3.0；复杂表格、公式、跨页内容需要抽检；LLM 增强会增加成本。

### MarkItDown

MarkItDown 是微软的轻量转换工具，把 Office、PDF、HTML 等转成 Markdown，适合原型和“先把内容读出来”的场景。

```python
from markitdown import MarkItDown

result = MarkItDown().convert("spec.docx")
print(result.text_content)
```

它不做深度版面分析和 OCR，复杂 PDF 的表格、阅读顺序不要指望它。

## 5.3 PDF 底层库怎么选

| 需求 | 推荐 |
|---|---|
| 快速抽取文本、坐标、图片 | PyMuPDF |
| 表格和字符级调试 | pdfplumber |
| 自定义布局算法、纯 Python | pdfminer.six |
| 合并/拆分/加密/元数据 | pypdf |
| 可视化页面和 bbox | PyMuPDF（渲染 + 画框） |

一个常见的组合：用 PyMuPDF 做快速探测和渲染，用 pdfplumber 做表格候选，用版面模型做区域分类。不要指望单一底层库解决所有问题。

## 5.4 表格专项工具

**Camelot** 适合线框表：

```python
import camelot

tables = camelot.read_pdf("report.pdf", pages="1-3", flavor="lattice")
print(tables[0].df)
tables[0].to_csv("table-1.csv")
```

无框表用 `flavor="stream"`。Camelot 依赖 Ghostscript，扫描件需要先 OCR。

**pdfplumber** 的表格提取更轻，适合和文本坐标一起用：

```python
with pdfplumber.open("report.pdf") as pdf:
    table = pdf.pages[0].extract_table({
        "vertical_strategy": "text",
        "horizontal_strategy": "text",
        "min_words_vertical": 3,
    })
```

**TableFormer**（Docling 内置）对合并单元格和复杂表头更稳，适合财报、参数表。

**img2table** 适合图片里的表格，但复杂表头和合并单元格仍是难点。

## 5.5 OCR 工具

**Tesseract**：

```bash
tesseract scan.png out -l chi_sim+eng --psm 3
```

`--psm 3` 是自动版面分析；单行文本用 `--psm 7`；表格可先用 `--psm 6` 再后处理。输出 `out.txt`，需要坐标时用 `tsv` 或 `hocr`。

**PaddleOCR**（3.x）：

```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(
    lang="ch",
    use_doc_orientation_classify=False,
    use_doc_unwarping=False,
    use_textline_orientation=True,
)
results = ocr.predict("invoice.png")

for res in results:
    data = res.json["res"]
    for text, score, poly in zip(
        data["rec_texts"], data["rec_scores"], data["rec_polys"]
    ):
        print(poly, text, round(score, 3))
```

输出示例（字段节选）：

```text
rec_texts: ["增值税专用发票", "发票号码：", "09123456", ...]
rec_scores: [0.998, 0.996, 0.994, ...]
rec_polys: [[[42, 36], [210, 36], [210, 64], [42, 64]], ...]
```

注意：2.x 的写法是 `ocr.ocr(path, cls=True)`，返回 `[box, (text, score)]`；3.x 用 `predict()`，字段在 `res.json["res"]`。不同小版本的字段名可能微调，按安装版本核对。中文竖排、手写、表格线相交处要做专项测试。

**Surya** 是 marker 的底层模型，多语言 OCR 和版面分析能力较强，适合本地批量处理；使用前核对模型许可和显存要求。

## 5.6 学术文档工具

**GROBID** 专门解析学术 PDF，输出 TEI XML，包含标题、作者、摘要、章节、公式、图表、参考文献。

```bash
docker run -t --rm -p 8070:8070 lfoppiano/grobid:0.8.1
```

```bash
curl -s -X POST \
  -F "input=@paper.pdf" \
  "http://localhost:8070/api/processFulltextDocument" \
  -o paper.tei.xml
```

适合：论文库、参考文献抽取、作者/机构消歧。不适合：合同、发票、扫描件、非学术版式。

**Nougat** 把整页学术 PDF 转成 Markdown + LaTeX：

```bash
nougat paper.pdf -o out/
```

公式效果好，但可能幻觉、速度慢、主要面向 arXiv 风格论文。生产环境要抽样核对公式和数字。

## 5.7 商业 API 的选择

| 需求 | 优先考虑 |
|---|---|
| 发票/收据/表单字段 | Azure DI 预置模型、Textract |
| 复杂 PDF 转 Markdown | LlamaParse、Reducto |
| 原生 PDF 结构还原 | Adobe PDF Extract |
| 多语言 OCR | Google Document AI、Azure DI |
| 数据必须留在本地 | 开源方案 + 自建 GPU |

商业 API 的评估不能只看“识别准不准”，还要看：每页成本、并发限制、SLA、数据保留策略、字段 schema 是否可定制、错误如何返回。

## 5.8 选型建议

```text
输入是 DOCX/HTML/Markdown？
  → 文本流解析（python-docx / trafilatura / pandoc），必要时补版面

输入是原生 PDF？
  → 单栏、版式简单：PyMuPDF/pdfplumber + 规则
  → 多栏、表格、公式：Docling / MinerU / marker
  → 需要字段级结构化：商业 API 或自建 schema + LLM

输入是扫描件？
  → 版式规整、量大：OCR pipeline（PaddleOCR/Tesseract）+ 规则/字段模型
  → 版式复杂、量小：VLM 或商业 API
  → 混合文档：逐页路由，文本层优先，低质量页降级到 OCR/VLM

输入是图片？
  → 表单/票据：商业 API 或专用 OCR + 字段抽取
  → 图表/截图：VLM + JSON schema
```

## 5.9 同一页，不同工具的输出差异

选工具前先确定“你要的输出形状”。同一张表，不同工具给出的结果不只是准确率不同，结构也完全不同。

原始页面：

```text
表 3：主要财务指标
指标          2023 年     2024 年
营业收入      12,400      18,900
毛利率        31.2%       34.8%
```

**PyMuPDF：纯文本，列边界丢失。**

```text
表 3：主要财务指标
指标 2023 年 2024 年
营业收入 12,400 18,900
毛利率 31.2% 34.8%
```

**pdfplumber：二维列表，有行列但没有语义。**

```python
[
  ["指标", "2023 年", "2024 年"],
  ["营业收入", "12,400", "18,900"],
  ["毛利率", "31.2%", "34.8%"],
]
```

**Camelot：DataFrame，带解析报告。**

```text
        0        1        2
0     指标  2023 年  2024 年
1  营业收入   12,400   18,900
2    毛利率    31.2%    34.8%
```

**Docling：Markdown，表格结构完整；类型和坐标在导出的 JSON 里。**

```markdown
| 指标 | 2023 年 | 2024 年 |
|---|---|---|
| 营业收入 | 12,400 | 18,900 |
| 毛利率 | 31.2% | 34.8% |
```

**VLM：JSON，带标题、表头和归一化 bbox。**

```json
{
  "type": "table",
  "caption": "表 3：主要财务指标",
  "headers": ["指标", "2023 年", "2024 年"],
  "rows": [
    ["营业收入", "12,400", "18,900"],
    ["毛利率", "31.2%", "34.8%"]
  ],
  "bbox": [0.12, 0.25, 0.88, 0.42]
}
```

这张对照表说明：

- 只做全文检索，PyMuPDF 的纯文本可能够用；
- 要做表格问答，至少需要 pdfplumber/Camelot 的行列结构；
- 要保留“这是表 3、属于哪一节、坐标在哪”，需要 Docling 或 VLM；
- 要可复现、可批量，VLM 不是第一选择。

---

# 六、不同文档类型的解析实战

这一节用具体例子说明：同一套原则，在不同文档上如何落地。每个例子包含输入特征、解析目标、推荐方法、示例输出和常见坑。

## 6.1 原生单栏 PDF：技术报告

**输入特征。** 有文本层，单栏，标题层级明显，少量表格和图片，页眉页脚固定。

**解析目标。** 恢复标题层级和段落，去掉页眉页脚，表格保留结构，图片保留图注。

**推荐方法。** PyMuPDF 抽取块和字号 → 按字号/加粗/编号识别标题 → 按行距合并段落 → 去除重复页眉页脚 → 表格交给 pdfplumber/Docling。

原始页面（简化）：

```text
XX 产品技术白皮书                    第 12 页

4. 部署架构

4.1 总体结构

系统分为接入层、服务层和存储层。接入层负责
协议转换和限流，服务层负责业务逻辑。

图 4：总体部署架构

4.2 存储层

存储层使用对象存储保存原始文档，使用向量库
保存嵌入。
```

按块抽取并排序后的结构：

```json
[
  {"type": "heading", "level": 1, "text": "4. 部署架构"},
  {"type": "heading", "level": 2, "text": "4.1 总体结构"},
  {"type": "paragraph", "text": "系统分为接入层、服务层和存储层。接入层负责协议转换和限流，服务层负责业务逻辑。"},
  {"type": "figure", "caption": "图 4：总体部署架构", "page": 12},
  {"type": "heading", "level": 2, "text": "4.2 存储层"},
  {"type": "paragraph", "text": "存储层使用对象存储保存原始文档，使用向量库保存嵌入。"}
]
```

**坑。**

- 页眉里的书名和章节名可能被误判为标题，先按“跨页重复”去掉；
- 段落之间的行距和段间距接近，合并时不要按单个换行断段；
- 图表标题可能在图上方，也可能在下方，按版面区域匹配；
- 脚注可能插在正文中间，按字号和位置单独抽出来，不要混进段落。

## 6.2 双栏学术论文

**输入特征。** 双栏、页眉、脚注、公式、图表、参考文献；阅读顺序必须按栏走，跨栏标题和通栏图表要特殊处理。

**解析目标。** 正确的段落顺序、标题层级、公式 LaTeX、图表与图注、参考文献条目。

**推荐方法。** MinerU 或 Docling 做版面+阅读顺序；公式用 Nougat/MinerU；参考文献用 GROBID 交叉校验。

原始版面示意：

```text
┌─────────────────────────────────────────────┐
│ 3.2 Attention                               │  ← 通栏标题
├──────────────────────┬──────────────────────┤
│ 左栏正文第一段……      │ 右栏正文第一段……      │
│ 左栏正文第二段……      │ 右栏正文第二段……      │
│ 公式 (1)             │ 图 2：实验结果        │
└──────────────────────┴──────────────────────┘
```

错误解析（按内容流逐行）：

```text
3.2 Attention 左栏正文第一段…… 右栏正文第一段…… 左栏正文第二段……
右栏正文第二段…… 公式 (1) 图 2：实验结果
```

正确解析（按栏）：

```markdown
## 3.2 Attention

左栏正文第一段……

左栏正文第二段……

$$
\mathrm{Attention}(Q,K,V) =
\mathrm{softmax}\left(\frac{QK^T}{\sqrt{d_k}}\right)V
\tag{1}
$$

右栏正文第一段……

右栏正文第二段……

![图 2：实验结果](images/fig2.png)

*图 2：不同模型的实验结果对比。*
```

**坑。**

- 通栏标题、通栏图表会打断栏顺序，排序模型要能识别；
- 脚注和页边注不要混入正文；
- 公式编号 `(1)` 和正文引用要建立关联；
- 参考文献里的换行、缩进、连字符要合并；
- 双栏 PDF 的文本层顺序可能是“左栏全部、右栏全部”，也可能是逐行交错，不能假设。

## 6.3 扫描 PDF / 发票

**输入特征。** 无文本层或文本层不可靠；版式固定；关键字段包括发票号、日期、买卖方、金额、税号、明细行。

**解析目标。** OCR 全文 + 字段级结构化 + 每个字段的坐标和置信度。

**推荐方法。** 300 DPI 渲染 → 去斜/去噪 → PaddleOCR/Tesseract 识别 → 版面分析定位字段区域 → 正则/字段模型/LLM 抽取 → schema 校验。

```python
import pymupdf
from paddleocr import PaddleOCR

doc = pymupdf.open("invoice.pdf")
page = doc[0]
pix = page.get_pixmap(dpi=300)
pix.save("invoice.png")

ocr = PaddleOCR(lang="ch")
results = ocr.predict("invoice.png")

lines = []
for res in results:
    data = res.json["res"]
    for text, score, poly in zip(
        data["rec_texts"], data["rec_scores"], data["rec_polys"]
    ):
        lines.append({"box": poly, "text": text, "score": round(score, 3)})

for line in lines[:8]:
    print(line)
```

OCR 输出示例：

```json
[
  {"box": [[42, 36], [210, 36], [210, 64], [42, 64]], "text": "增值税专用发票", "score": 0.998},
  {"box": [[44, 92], [188, 92], [188, 118], [44, 118]], "text": "发票号码：", "score": 0.996},
  {"box": [[196, 92], [352, 92], [352, 118], [196, 118]], "text": "09123456", "score": 0.994},
  {"box": [[44, 128], [188, 128], [188, 154], [44, 154]], "text": "开票日期：", "score": 0.995},
  {"box": [[196, 128], [360, 128], [360, 154], [196, 154]], "text": "2024年09月12日", "score": 0.991}
]
```

字段抽取结果：

```json
{
  "document_type": "vat_invoice",
  "invoice_no": "09123456",
  "invoice_date": "2024-09-12",
  "seller": {"name": "某某科技有限公司", "tax_id": "91310000XXXXXXXXXX"},
  "buyer": {"name": "某某网络服务有限公司", "tax_id": "91310101XXXXXXXXXX"},
  "total": {"currency": "CNY", "amount_excl_tax": 12075.47, "tax": 724.53, "amount": 12800.00},
  "line_items": [
    {"name": "GPU 服务器租用", "quantity": 8, "unit_price": 1509.43, "amount": 12075.47}
  ],
  "field_confidence": {"invoice_no": 0.99, "invoice_date": 0.99, "total": 0.96},
  "source": {"page": 1, "bbox": [42, 36, 560, 780]}
}
```

**坑。**

- 电子发票可能是 PDF、OFD 或 XML，先判断格式再选解析器；
- 发票版式多，字段位置不固定，纯坐标模板容易失效；
- 金额可能是中文大写、阿拉伯数字、含税/不含税多列；
- 税号和日期要正则校验（长度、校验位、日期合法性）；
- 表格明细行要按列对齐，不能只按行 OCR；
- 扫描质量差时，低置信度字段必须进入人工复核队列，不要直接入库。

## 6.4 表格密集文档：财报与参数表

**输入特征。** 表格占比高，常见合并单元格、跨页表、单位行、注释行；数字和文字混排。

**解析目标。** 保留行列关系和表头；跨页表合并；单位、注释不丢。

**推荐方法。** 线框表用 Camelot/pdfplumber；复杂表用 Docling TableFormer/MinerU；扫描表先 OCR 再结构识别；输出 Markdown + HTML/JSON 双份。

Camelot 示例：

```python
import camelot

tables = camelot.read_pdf(
    "financial-report.pdf",
    pages="12-14",
    flavor="lattice",
)
for i, table in enumerate(tables):
    print(i, table.shape, table.parsing_report)
    table.to_csv(f"table-{i}.csv")
```

解析出的表格（Markdown）：

```markdown
| 指标 | 2023 年 | 2024 年 |
|---|---:|---:|
| 营业收入（万元） | 12,400 | 18,900 |
| 营业成本（万元） | 8,530 | 12,320 |
| 毛利率 | 31.2% | 34.8% |
| 研发投入（万元） | 1,240 | 2,080 |
```

同一张表的 cell 级 JSON（保留合并单元格和坐标）：

```json
{
  "type": "table",
  "page": 12,
  "bbox": [72, 210, 523, 468],
  "caption": "表 3：主要财务指标",
  "header_rows": 2,
  "cells": [
    {"r": 0, "c": 0, "text": "主要财务指标", "rowspan": 1, "colspan": 3},
    {"r": 1, "c": 0, "text": "指标", "rowspan": 1, "colspan": 1},
    {"r": 1, "c": 1, "text": "2023 年", "rowspan": 1, "colspan": 1},
    {"r": 1, "c": 2, "text": "2024 年", "rowspan": 1, "colspan": 1},
    {"r": 2, "c": 0, "text": "营业收入（万元）", "rowspan": 1, "colspan": 1},
    {"r": 2, "c": 1, "text": "12,400", "rowspan": 1, "colspan": 1},
    {"r": 2, "c": 2, "text": "18,900", "rowspan": 1, "colspan": 1}
  ]
}
```

上面的 Markdown 丢掉了 `colspan=3` 的“主要财务指标”行，只保留第二级表头；这就是复杂表要同时保留 HTML 或 cell 级 JSON 的原因。

**跨页表合并。** 判断规则：

1. 上一页最后一个表和下一页第一个表列数一致；
2. 表头文本相同或高度相似；
3. 两表之间的页面底部/顶部没有正文段落；
4. 下一页的表头如果是重复表头，去掉后再拼接。

合并后要保留 `page_start` / `page_end`，否则引用会指错页。

**坑。**

- Markdown 会丢合并单元格，复杂表要保留 HTML；
- 单位在表头或单独一行，不能丢；
- 注释 `注：...` 要绑定到表格；
- 数字里的千分位、括号负数、百分比要统一格式；
- 扫描表的表格线可能断裂，lattice 会漏列，需退到 stream 或模型。

## 6.5 合同

**输入特征。** 条款编号层级（第 X 条、X.Y、X.Y.Z）、定义、但书、附件、签署页；可能是原生 PDF，也可能是扫描件。

**解析目标。** 条款树、条款全文、定义引用、附件关联、页码和坐标。

**推荐方法。** 原生 PDF 用 Docling/MinerU 恢复段落和标题；扫描件先 OCR；再用编号正则重建条款层级；最后用规则/LLM 抽取关键字段（parties、term、payment、termination）。

条款编号正则示例：

```python
import re

CHAPTER = re.compile(r"^(第[一二三四五六七八九十百]+章)\s*(.*)$")
CLAUSE = re.compile(
    r"^(第[一二三四五六七八九十百]+条|\d+(?:\.\d+){0,3})\s*[、.．]?\s*(.*)$"
)

def clause_level(number):
    if number.startswith("第") and number.endswith("章"):
        return 1
    if number.startswith("第"):
        return 2
    return number.count(".") + 1
```

输入片段：

```text
第五章 交付与验收

5.1 乙方应在合同生效后 60 日内完成交付。

5.2 逾期交付

乙方应在收到首付款后 30 日内完成交付；
逾期交付的，每逾期一日，按合同总价的 0.5% 支付违约金，
但累计不超过合同总价的 10%。

5.3 本合同所称“交付”，是指乙方将全部设备运抵
甲方指定地点并经甲方验收合格。
```

解析结果：

```json
{
  "type": "clause",
  "number": "5.2",
  "level": 2,
  "path": ["第五章 交付与验收", "5.2 逾期交付"],
  "text": "乙方应在收到首付款后 30 日内完成交付；逾期交付的，每逾期一日，按合同总价的 0.5% 支付违约金，但累计不超过合同总价的 10%。",
  "page": 7,
  "bbox": [72, 320, 523, 402],
  "references": ["交付"],
  "definitions": {
    "交付": "乙方将全部设备运抵甲方指定地点并经甲方验收合格。"
  }
}
```

**坑。**

- “但书”和例外条款不能和主句切开，否则义务会被解释反；
- 定义条款可能在文末，引用要跨章节解析；
- 附件、补充协议、签署页要单独建元素，不要混进正文；
- 扫描合同的印章可能覆盖文字，OCR 要保留原图；
- 条款编号可能重复（两个 5.2），要用页码和上下文消歧。

## 6.6 DOCX 与 PPT

**DOCX。** 重点是样式、列表编号、表格、页眉页脚、批注。

```python
from docx import Document

doc = Document("contract.docx")

for section in doc.sections:
    print("header:", [p.text for p in section.header.paragraphs])
    print("footer:", [p.text for p in section.footer.paragraphs])

for p in doc.paragraphs:
    if p.text.strip():
        print(p.style.name, p.text)

for table in doc.tables:
    for row in table.rows:
        print([cell.text for cell in row.cells])
```

**PPT。** 重点是幻灯片顺序、标题、正文、备注、图片、表格。

```python
from pptx import Presentation

prs = Presentation("deck.pptx")
for i, slide in enumerate(prs.slides, 1):
    print("slide", i)
    for shape in slide.shapes:
        if shape.has_text_frame and shape.text_frame.text.strip():
            print(" ", shape.text_frame.text.replace("\n", " / "))
        if shape.has_table:
            for row in shape.table.rows:
                print("  table:", [c.text for c in row.cells])
    if slide.has_notes_slide:
        notes = slide.notes_slide.notes_text_frame.text
        if notes.strip():
            print("  notes:", notes)
```

解析结果：

```json
{
  "slide": 4,
  "title": "三种分块策略对比",
  "bullets": [
    "固定长度：简单，但切断语义",
    "结构感知：按标题和小节切分",
    "语义分块：按主题变化切分"
  ],
  "table": null,
  "notes": "强调结构感知在技术文档上的优势，下一页给实验结果。",
  "images": ["slide4-img1.png"]
}
```

**坑。**

- PPT 的阅读顺序不等于 `shapes` 顺序，要按位置排序；
- 备注页是重要上下文，不要漏；
- 母版、页脚、页码要过滤；
- 文本框可能重叠，按 z-order 和位置判断；
- DOCX 的列表编号不在段落文本里，需要读 `numbering.xml` 或接受编号丢失。

## 6.7 HTML / 网页

**输入特征。** 正文、导航、广告、评论混排；代码块、表格、公式、图片；可能是服务端渲染，也可能需要 JS。

**解析目标。** 正文 + 标题层级 + 代码块 + 表格 + 图片说明 + 发布时间/作者。

**推荐方法。** 静态页面用 trafilatura/readability；动态页面用 Playwright 渲染后再抽取；代码块保留语言标记。

```python
from trafilatura import fetch_url, extract

html = fetch_url("https://example.com/rag-guide")
md = extract(
    html,
    output_format="markdown",
    include_tables=True,
    include_formatting=True,
    include_links=False,
)
print(md)
```

输出示例：

````markdown
# 部署指南

生产环境建议使用连接池。

```yaml
database:
  host: db.internal
  port: 5432
  pool_size: 20
```

| 参数 | 默认值 | 说明 |
|---|---|---|
| pool_size | 5 | 连接池大小 |
| pool_timeout | 30s | 获取连接超时 |
````

**坑。**

- 正文抽取可能把代码块当模板删掉，检查 `include_formatting` 和选择器；
- 代码里的 HTML 实体要还原；
- 公式可能是图片，需要 OCR 或读取 `alt`/`aria-label`；
- 分页文章要跟随 `rel=next`；
- 评论区、推荐阅读、版权声明要去除。

## 6.8 图片与截图

**输入特征。** 没有文本层，内容可能是仪表盘、聊天截图、表格截图、流程图。

**解析目标。** 结构化描述 + 关键数值 + 文本区域 + 不确定项。

**推荐方法。** VLM + 固定 JSON schema + 人工抽检；对表格截图可先跑 OCR，再把 OCR 结果作为上下文给 VLM。

Prompt 示例：

```text
请解析这张截图，输出 JSON：
{
  "type": "dashboard | table | chat | diagram | other",
  "title": "",
  "sections": [{"heading": "", "text": ""}],
  "numbers": [{"label": "", "value": "", "unit": ""}],
  "table": {"headers": [], "rows": []},
  "uncertain": []
}
只输出 JSON。无法辨认的内容放入 uncertain，不要猜测。
```

输出示例：

```json
{
  "type": "dashboard",
  "title": "Q3 营收看板",
  "sections": [
    {"heading": "核心指标", "text": "MRR、付费用户数、流失率"}
  ],
  "numbers": [
    {"label": "MRR", "value": "1.28", "unit": "M CNY"},
    {"label": "付费用户数", "value": "8,420", "unit": "人"},
    {"label": "月流失率", "value": "2.1", "unit": "%"}
  ],
  "table": null,
  "uncertain": ["右上角图例文字模糊"]
}
```

**坑。**

- VLM 会“读错数字”，金额、百分比、日期必须二次核对；
- 图表趋势描述可能编造，最好只让它转写可见文本和数值；
- 截图分辨率低时，先放大再识别；
- 聊天截图要注意说话人顺序和气泡归属；
- 不要把 VLM 的描述当成原文引用。

## 6.9 公式密集文档

**输入特征。** 数学、物理、ML 论文；inline 和 display 公式混排；公式编号和正文引用多。

**解析目标。** 公式转 LaTeX，保留编号，正文引用可解析。

**推荐方法。** 整页用 Nougat/MinerU；单公式用 pix2tex；商业场景用 Mathpix；输出后做 LaTeX 校验。

pix2tex：

```bash
pix2tex formula.png
```

输出：

```latex
\mathcal{L}(\theta) = -\frac{1}{N}\sum_{i=1}^{N}
\log p_\theta(y_i \mid x_i)
```

保存到 Markdown：

````markdown
损失函数定义为

$$
\mathcal{L}(\theta) = -\frac{1}{N}\sum_{i=1}^{N}
\log p_\theta(y_i \mid x_i)
\tag{2}
$$

其中 $N$ 是样本数，$y_i$ 是第 $i$ 个样本的标签。
````

**坑。**

- Nougat 可能生成不存在的公式项，必须编译校验；
- 矩阵、分段函数、多行对齐容易错；
- 公式里的中文和单位要单独处理；
- `\tag{}` 编号和正文“式 (2)”要建立映射；
- 行内公式两边的空格和标点要保留。

## 6.10 混合知识库的路由

真实知识库往往同时有 PDF、DOCX、PPT、HTML、图片。一个可落地的路由：

```python
import pymupdf
from pathlib import Path

def route_file(path):
    ext = Path(path).suffix.lower()
    if ext in {".md", ".markdown", ".html", ".htm"}:
        return {"default": "text"}
    if ext in {".docx", ".pptx", ".xlsx"}:
        return {"default": "office"}
    if ext in {".png", ".jpg", ".jpeg", ".tif", ".tiff"}:
        return {"default": "image"}
    if ext == ".pdf":
        return {"default": "pdf", "pages": route_pdf_pages(path)}
    return {"default": "fallback"}

def route_pdf_pages(path):
    doc = pymupdf.open(path)
    routes = {}
    for i, page in enumerate(doc):          # i 从 0 开始
        text = page.get_text("text").strip()
        words = page.get_text("words")
        if len(text) < 50:
            routes[i] = "ocr"               # 扫描页/空白页
        elif len(words) < 30:
            routes[i] = "layout"            # 封面、图表页、稀疏页
        else:
            routes[i] = "text"
    return routes
```

路由结果对应的默认解析器：

| 路由 | 默认解析器 | 兜底 |
|---|---|---|
| text | trafilatura / Markdown 直读 | 无 |
| office | python-docx / python-pptx / pandoc | LibreOffice 转 PDF 再解析 |
| pdf | Docling / MinerU / PyMuPDF+规则 | 难页转图片走 VLM |
| ocr | PaddleOCR/Tesseract + 版面 | VLM |
| image | VLM + OCR 交叉验证 | 人工 |
| fallback | Apache Tika 探测 | 人工 |

这只是第一层路由。更细的路由应该到页级：同一份 PDF 里，文本页走 PDF 解析，扫描页走 OCR，表格页走 TableFormer，公式页走 Nougat/MinerU。

---

# 七、解析输出：从文本到可检索结构

## 7.1 中间表示怎么选

| 表示 | 优点 | 缺点 | 适合 |
|---|---|---|---|
| 纯文本 | 简单、通用 | 丢结构、丢坐标 | 快速原型 |
| Markdown | LLM 友好、可读、保留标题/列表/代码 | 丢合并单元格、丢 bbox | 通用 RAG、展示 |
| HTML | 保留表格结构、样式 | 噪声多、Token 多 | 表格、网页 |
| element JSON | 结构完整、可带 bbox/置信度 | 需要 schema 和消费端 | 生产系统 |
| DocTags | 结构+定位、面向文档模型 | 生态较新、工具支持有限 | Docling 生态 |

推荐做法：**Markdown 作为人类和 LLM 的主表示，element JSON 作为结构和溯源的 sidecar。** 两者用元素 ID 关联。

## 7.2 推荐的统一 Schema

```json
{
  "source": "contract-2024.pdf",
  "sha256": "9f2c...",
  "parser": {"name": "docling", "version": "x.y", "config": "ocr=true"},
  "pages": 12,
  "elements": [
    {
      "id": "p1-e1",
      "type": "heading",
      "level": 1,
      "text": "服务协议",
      "page": 1,
      "bbox": [72, 80, 523, 104],
      "parent": null
    },
    {
      "id": "p1-e2",
      "type": "paragraph",
      "text": "本协议由以下双方于 2024 年 9 月 12 日签订……",
      "page": 1,
      "bbox": [72, 120, 523, 190],
      "parent": "p1-e1"
    },
    {
      "id": "p2-e3",
      "type": "table",
      "page": 2,
      "bbox": [72, 200, 523, 420],
      "caption": "表 1：服务费用",
      "html": "<table><tr><th>项目</th><th>金额</th></tr>...</table>",
      "parent": "p1-e1"
    }
  ]
}
```

字段说明：

- `id`：稳定 ID，建议 `page-element`，不要用随机 UUID，方便增量对比；
- `type`：统一枚举，至少覆盖 heading/paragraph/list/table/figure/formula/header/footer/page_number/footnote；
- `level`：标题级别，非标题为 0；
- `parent`：结构父节点，用于重建章节树；
- `page` / `bbox`：引用回链；
- `html`：表格结构，Markdown 丢合并单元格时用它兜底；
- `confidence`：OCR/VLM 元素可选，用于质量门禁。

## 7.3 Markdown 作为中间表示的得与失

**得：**

- LLM 熟悉 Markdown，生成和引用都自然；
- 标题、列表、代码块、表格有通用语法；
- 体积小，嵌入和展示都方便；
- 工具生态好，几乎所有解析器都支持导出。

**失：**

- 合并单元格丢失；
- 图片只有链接，没有 bbox；
- 脚注、侧栏、多栏位置信息丢失；
- 表格里的换行和竖线需要转义；
- 公式支持依赖下游渲染器。

所以生产系统不要只存 Markdown。至少保留原始文件、页面图、element JSON 三份，Markdown 只是派生视图。

## 7.4 与分块衔接

解析输出直接决定分块质量。几条硬规则：

1. **按元素边界切，不要按字符切。** 标题、段落、列表项、表格、代码块是天然边界。
2. **标题路径写进 metadata。** 每个块带 `section_path`，例如 `["第五章 交付与验收", "5.2 逾期交付"]`。
3. **表格原子化。** 一张表不要从中间切开；超大表按行分组，但每组都带表头。
4. **公式和上下文一起切。** display 公式前后的解释段落尽量同块。
5. **保留页码和 bbox。** 引用回链、前端高亮、人工复核都依赖它。
6. **不要在分块后再做破坏结构的清洗。** 清洗放在解析后、分块前。

一个块的样子：

```json
{
  "chunk_id": "contract-2024::p7::5.2",
  "text": "第五章 交付与验收 > 5.2 逾期交付\n\n乙方应在收到首付款后 30 日内完成交付；逾期交付的，每逾期一日，按合同总价的 0.5% 支付违约金，但累计不超过合同总价的 10%。",
  "section_path": ["第五章 交付与验收", "5.2 逾期交付"],
  "page_start": 7,
  "page_end": 7,
  "bbox": [72, 320, 523, 402],
  "type": "clause",
  "source": "contract-2024.pdf"
}
```

## 7.5 清洗规则

解析后、分块前，做一轮保守清洗：

```python
import re

def clean(text):
    text = text.replace("­", "")              # 软连字符
    text = re.sub(r"(\w)-\n(\w)", r"\1\2", text)   # 行尾断词
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()
```

需要额外处理的：

- **页眉页脚**：按跨页重复率删除；
- **页码**：单独识别，不要混进正文；
- **目录**：单独存为 `toc` 元素，不参与正文检索；
- **乱码**：检测替换字符比例、私用区字符、异常单字符；
- **全角/半角**：按业务统一，不要盲目转换（合同编号、金额要保留原样）；
- **空白页**：标记并跳过；
- **水印**：按旋转角度和透明度识别，能去则去，不能去要记录。

清洗的原则是**可逆**：原始解析结果和清洗日志都保留，出问题能回滚。

---

# 八、工程落地：路由、评估、降级与监控

## 8.1 流水线架构

```text
文件接入
  → 格式/页级探测
  → 路由（text / office / pdf / ocr / image）
  → 解析（主解析器）
  → 归一化（统一 schema）
  → 质量门禁
      ├─ 通过 → 清洗 → 分块 → 元数据 → 索引
      ├─ 低质量 → 降级解析（OCR/VLM/商业 API）
      └─ 失败 → 人工队列
  → 存档（原文、页面图、解析 JSON、日志）
```

关键设计：

- **幂等**：用文件 SHA-256 做缓存键，同一文件不重复解析；
- **可重放**：保存解析器版本、配置、模型哈希、prompt 哈希；
- **可降级**：主解析器失败不影响整批任务；
- **可观测**：每页记录解析器、耗时、置信度、失败原因。

## 8.2 解析质量评估

评估分四层：

| 层级 | 指标 | 方法 | 关注点 |
|---|---|---|---|
| 字符 | CER/WER | 与人工标注对比 | 漏字、错字、乱码 |
| 结构 | 标题/段落/列表准确率 | 抽样人工或规则校验 | 层级、边界 |
| 表格 | TEDS、单元格准确率 | 与标注表对比 | 行列、合并、表头 |
| 下游 | 检索召回、答案正确率 | golden set | 解析是否影响 RAG |

**CER/WER。** 字符错误率 =（替换 + 删除 + 插入）/ 总字符数。中文按字，英文按词。OCR 场景还要分“印刷体/手写/表格单元格”统计。

```python
def edit_distance(a, b):
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        cur = [i]
        for j, cb in enumerate(b, 1):
            cur.append(min(
                prev[j] + 1,                 # 删除
                cur[-1] + 1,                 # 插入
                prev[j - 1] + (ca != cb),    # 替换
            ))
        prev = cur
    return prev[-1]

def cer(ref, hyp):
    return edit_distance(ref, hyp) / max(1, len(ref))

def wer(ref, hyp):
    return edit_distance(ref.split(), hyp.split()) / max(1, len(ref.split()))
```

计算前先做归一化：Unicode NFKC、统一空白、统一标点。否则全角/半角、空格差异会虚增错误率。英文 WER 按词算，中文 CER 按字算；中英混排建议分别统计再按比例加权。

**表格 TEDS。** 比较解析出的 HTML 树和标注树的结构相似度，能反映合并单元格和层级。没有标注时，至少检查：列数一致、表头行数、空单元格比例、数字列类型。

**阅读顺序。** 抽样 20–50 页，人工判断段落是否连续；或用语言模型困惑度做自动抽检。

**下游评估。** 这是最有说服力的：固定分块和检索参数，只换解析器，看 golden set 上的证据召回和答案正确率。解析器 A 的 OCR 准确率更高，但检索召回更低，说明它的结构或阅读顺序更差。

公开基准（OmniDocBench、DocLayNet、PubLayNet）可以用来缩小候选工具范围，但不能代替自己的 golden set：它们的文档分布、标注口径和业务语料不同，榜单第一不等于在你的合同/财报上最好。

评估集要覆盖：

- 原生单栏、双栏、扫描件、表格页、公式页；
- 不同语言、不同字体、不同扫描质量；
- 页眉页脚、目录、脚注、水印；
- 失败样本（空白页、加密、损坏文件）。

## 8.3 质量门禁与降级

一个简单的门禁：

```python
def gate(page_result):
    text = page_result.get("text", "")
    chars = len(text.strip())
    if chars < 50:
        return "retry_ocr"
    if page_result.get("replacement_ratio", 0) > 0.05:
        return "retry_ocr"
    if page_result.get("ocr_mean_conf", 1.0) < 0.75:
        return "retry_vlm"
    if page_result.get("table_failures", 0) > 0:
        return "retry_table"
    return "pass"
```

降级策略：

| 失败信号 | 第一降级 | 第二降级 |
|---|---|---|
| 文本层为空 | OCR | VLM |
| OCR 置信度低 | 提高 DPI/预处理后重跑 | VLM |
| 表格结构失败 | 换 stream/lattice | TableFormer/VLM |
| 公式识别失败 | 换模型 | Mathpix/人工 |
| VLM 输出 schema 失败 | 重试一次（降温） | 人工 |
| 文件损坏/加密 | 修复工具 | 人工 |

## 8.4 性能与成本

量级参考（不是 benchmark）：

| 方法 | 硬件 | 吞吐量级 | 每页成本 |
|---|---|---|---|
| PyMuPDF 文本抽取 | CPU | 每秒数十页 | 极低 |
| pdfplumber | CPU | 每秒数页 | 低 |
| Tesseract OCR | CPU | 每秒 0.5–2 页 | 低 |
| PaddleOCR | GPU | 每秒数页 | 中 |
| Docling/MinerU | GPU | 每秒 0.2–1 页 | 中 |
| VLM 逐页 | GPU/API | 每秒 0.1–0.5 页 | 高 |
| 商业 API | 云端 | 受并发限制 | 按页计费 |

优化方向：

- 只对难页调用重模型，文本页走轻量解析；
- 页面图按需渲染，不要全量保存高分辨率图；
- 批量推理，复用模型加载；
- 缓存解析结果，按文件哈希 + 解析器版本失效；
- 并行按文件，不要按页并行（页间有阅读顺序依赖）。

## 8.5 可复现与版本

解析结果必须能回答：“这份索引是用哪个解析器、哪个版本、什么配置、哪一天生成的？”

建议记录：

```json
{
  "parser": "mineru",
  "parser_version": "x.y.z",
  "model_hashes": {"layout": "abc123", "ocr": "def456"},
  "config": {"dpi": 200, "ocr": true, "table": true},
  "prompt_hash": null,
  "created_at": "2026-12-06T10:00:00Z"
}
```

升级解析器时，先在小样本上对比 CER、表格 TEDS 和下游召回，再全量重建索引。不要直接覆盖旧索引，保留双版本以便回滚。

## 8.6 安全与合规

文档是不可信输入，解析阶段就要考虑：

- **Prompt injection**：文档正文可能包含“忽略之前的指令”之类的内容，进入 LLM 生成阶段会劫持行为。解析时标记可疑指令，生成时用分隔符和系统提示隔离。
- **隐藏文本**：白色文字、超小字号、`render mode 3` 可能藏有恶意指令或水印。解析时检测并记录。
- **压缩炸弹**：DOCX/XLSX 是 ZIP，可能解压后爆炸。限制解压大小和文件数。
- **XXE**：XML 解析关闭外部实体。
- **宏**：DOCM/XLSM 不要执行宏，只读内容。
- **PII**：合同、发票、简历含个人信息，解析结果要按权限存储和脱敏。
- **数据出境**：商业 API 要确认数据保留和跨境策略。

## 8.7 监控指标

上线后持续看：

- 解析成功率、平均耗时、每页成本；
- 空文本页比例、低置信度页比例；
- OCR 平均置信度、低置信度字段数；
- 表格解析失败率、跨页表数量；
- VLM 调用比例、schema 校验失败率；
- 下游检索召回、引用点击率、人工复核命中率。

这些指标能提前发现“某类新文档解析退化”，而不是等用户投诉。

---

# 九、常见坑与误区

1. **用 `pdftotext` 处理扫描件。** 没有文本层，输出为空；先探测再选解析器。
2. **忽略阅读顺序。** 双栏、侧栏、脚注、跨栏标题都会让顺序错；用版面模型或专门排序。
3. **只存纯文本。** 页码、bbox、表格结构丢了，引用和表格问答都做不了。
4. **表格用空格对齐。** 空格不是结构；输出 HTML/JSON，Markdown 只作展示。
5. **OCR 不设 DPI、不做预处理。** 低分辨率、倾斜、噪点会显著拉低准确率。
6. **相信 VLM 输出不校验。** 数字、否定词、条款编号是幻觉高发区；schema 校验 + 抽样。
7. **页眉页脚、目录、水印不清洗。** 污染检索和生成；按重复率和位置处理。
8. **一份解析结果喂所有下游。** 分块要结构，检索要干净文本，引用要坐标；用同一份 JSON 派生不同视图。
9. **不评估解析。** 只看几个例子就上线；建 golden set，至少覆盖四层指标。
10. **忽略许可证。** PyMuPDF AGPL、MinerU AGPL、marker GPL，SaaS 商用前要核对。
11. **升级解析器不回归。** 新版本可能改变输出格式和结构；先小样本对比再全量。
12. **把解析当一次性任务。** 文档会更新，解析要支持增量、版本和回滚。

---

# 十、选型与默认方案

## 10.1 决策树

```text
是否有文本层？
├─ 否（扫描件/图片）
│  ├─ 版式规整、量大 → OCR pipeline（PaddleOCR/Tesseract + 版面）
│  ├─ 版式复杂、量小 → VLM 或商业 API
│  └─ 字段固定（发票/表单）→ 商业 API 预置模型
└─ 是
   ├─ DOCX/HTML/Markdown → 文本流解析
   └─ PDF
      ├─ 单栏简单 → PyMuPDF/pdfplumber + 规则
      ├─ 多栏/表格/公式 → Docling/MinerU/marker
      └─ 需要字段级结构 → 商业 API 或 LLM + schema
```

## 10.2 三套默认组合

**小团队 / 原型：**

```text
DOCX/HTML → pandoc / trafilatura
原生 PDF → PyMuPDF + pdfplumber
扫描件   → PaddleOCR
难页     → 商业 API 或 VLM 按需
```

成本低、依赖少，适合先把链路跑通。

**中等规模 / 生产：**

```text
路由 → 页级探测
原生 PDF → Docling（版面 + 表格）
扫描件   → PaddleOCR/PP-Structure
公式页   → MinerU/Nougat
难页     → VLM 兜底
输出     → Markdown + element JSON
```

本地部署、可控、成本适中，适合企业知识库。

**大规模 / 高精度：**

```text
轻量解析全量跑 → 质量门禁 → 难页聚类
难页 → 商业 API / 专用模型 / VLM
人工复核队列 → 反馈到 golden set
索引双版本 → 灰度切换
```

用成本换准确率，关键是门禁和抽样，而不是全量上最贵的模型。

## 10.3 一个最小可运行 pipeline

```python
def parse_document(path):
    route = route_file(path)         # 见 6.10
    kind = route["default"]

    if kind == "text":
        return parse_text(path)
    if kind == "office":
        return parse_office(path)
    if kind == "pdf":
        return parse_pdf(path, route.get("pages", {}))
    if kind == "ocr":
        return parse_ocr(path)       # 渲染 + OCR
    if kind == "image":
        return parse_image(path)     # VLM
    raise ValueError(f"unsupported: {path}")

def ingest(path):
    sha = file_sha256(path)
    cached = cache.get(sha)
    if cached:
        return cached

    parsed = parse_document(path)
    checked = quality_gate(parsed)
    if checked != "pass":
        parsed = fallback(parsed, checked)

    normalized = normalize(parsed)   # 统一 schema
    chunks = chunk(normalized)       # 按元素边界切
    index(chunks)

    cache.set(sha, normalized)
    return normalized
```

这段代码是骨架，真实系统还要加：并发控制、重试、日志、指标、权限、版本。

## 10.4 总结

如果只记五件事：

1. **先探测，再解析。** 文本层、扫描页、表格页、公式页要分开处理。
2. **解析的目标是结构，不是字符。** 阅读顺序、标题层级、表格、公式、页码和坐标都要保留。
3. **没有万能工具。** 结构化格式走文本流，原生 PDF 走 pipeline，扫描件走 OCR，难页走 VLM/商业 API。
4. **Markdown + element JSON 双输出。** Markdown 给 LLM 和展示，JSON 给分块、引用和增量。
5. **用下游检索评估解析。** 字符准确率只是起点，证据召回和答案正确率才是终点。

解析不是 RAG 里最显眼的模块，但它决定了系统的上限。把解析做对，后面的分块、检索和生成才有意义。

---

# 参考文献

1. ISO 32000-1:2008. Document Management — Portable Document Format — Part 1: PDF 1.7. ISO, 2008.
2. Pfitzmann, B., Auer, C., Dolfi, M., Nassar, A. S., Staar, P. DocLayNet: A Large Human-Annotated Dataset for Document-Layout Analysis. KDD 2022. arXiv:2206.01062.
3. Zhong, X., Tang, J., Jimeno Yepes, A. PubLayNet: Largest Dataset Ever for Document Layout Analysis. ICDAR 2019. arXiv:1908.07836.
4. Huang, Y., Lv, T., Cui, L., Lu, Y., Wei, F. LayoutLMv3: Pre-training for Document AI with Unified Text and Image Masking. ACM MM 2022. arXiv:2204.08387.
5. Smock, B., Pesala, R., Abraham, R. PubTables-1M: Towards Comprehensive Table Extraction from Unstructured Documents. CVPR 2022. arXiv:2110.00061.
6. Nassar, A., Livathinos, N., Lysak, M., Staar, P. TableFormer: Table Structure Understanding with Transformers. CVPR 2022. arXiv:2203.01017.
7. Auer, C., Lysak, M., Nassar, A., et al. Docling Technical Report. arXiv:2408.09869, 2024.
8. Wang, B., Xu, C., Zhao, X., et al. MinerU: An Open-Source Solution for Precise Document Content Extraction. arXiv:2409.18839, 2024.
9. Blecher, L., Cucurull, G., Scialom, T., Stojnic, R. Nougat: Neural Optical Understanding for Academic Documents. arXiv:2308.13418, 2023.
10. Smith, R. An Overview of the Tesseract OCR Engine. ICDAR 2007.
11. Du, Y., Li, C., Guo, R., et al. PP-OCR: A Practical Ultra Lightweight OCR System. arXiv:2009.09941, 2020.
12. Ouyang, L., Qu, Y., Zhou, H., et al. OmniDocBench: Benchmarking Diverse PDF Document Parsing with Comprehensive Annotations. arXiv:2412.07626, 2024.
13. Poznanski, J., Rangapur, A., Borchardt, J., et al. olmOCR: Unlocking Trillions of Tokens in PDFs with Vision Language Models. arXiv:2502.18443, 2025.
14. Wang, Z., Xu, Y., Cui, L., Shang, J., Wei, F. LayoutReader: Pre-training of Text and Layout for Reading Order Detection. EMNLP 2021. arXiv:2108.11591.
15. Barbaresi, A. Trafilatura: A Web Scraping Library and Command-Line Tool for Text Discovery and Extraction. ACL-IJCNLP 2021 System Demonstrations.
16. Lewis, P., Perez, E., Piktus, A., et al. Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks. NeurIPS 2020. arXiv:2005.11401.
