# RAG 文档解析（二）：工具这么多，到底怎么选？

> 同一张表，五种工具给出五种结果
>
> 先确定输出形状，再选工具

先看一张很普通的表：

```text
表 3：主要财务指标
指标        2023 年    2024 年
营业收入    12,400     18,900
毛利率      31.2%      34.8%
```

同一页，不同工具的输出完全不一样。

PyMuPDF 给纯文本：

```text
表 3：主要财务指标
指标 2023 年 2024 年
营业收入 12,400 18,900
毛利率 31.2% 34.8%
```

pdfplumber 给二维列表：

```python
[
  ["指标", "2023 年", "2024 年"],
  ["营业收入", "12,400", "18,900"],
  ["毛利率", "31.2%", "34.8%"],
]
```

Camelot 给 DataFrame：

```text
        0        1        2
0     指标  2023 年  2024 年
1  营业收入   12,400   18,900
2    毛利率    31.2%    34.8%
```

Docling 给 Markdown：

```markdown
| 指标 | 2023 年 | 2024 年 |
|---|---|---|
| 营业收入 | 12,400 | 18,900 |
| 毛利率 | 31.2% | 34.8% |
```

VLM 给 JSON，还带坐标：

```json
{
  "type": "table",
  "headers": ["指标", "2023 年", "2024 年"],
  "rows": [["营业收入", "12,400", "18,900"]],
  "bbox": [0.12, 0.25, 0.88, 0.42]
}
```

五种结果，不只是准确率不同，形状也不同。

只做全文检索，PyMuPDF 可能够用；要做表格问答，至少需要行列结构；要保留页码和坐标，需要 Docling 或 VLM。

所以选工具前，先确定你要的输出形状。

![同一张表的五种输出](images/fig04-output-shapes.png)

*图 4：同一张表的五种输出形状，先定形状再选工具。*

## 01 | 五种输出形状

| 输出 | 保留结构 | 适合 |
|---|---|---|
| 纯文本 | 最少 | 全文检索、原型 |
| 二维列表 | 行列 | 表格抽取 |
| Markdown | 标题、表格 | LLM、展示 |
| HTML | 合并单元格 | 复杂表格 |
| element JSON | 结构、坐标 | 生产系统 |

推荐做法是**双输出**：Markdown 给 LLM 和展示，element JSON 给分块、引用和增量更新。

两者用元素 ID 关联。

只存 Markdown，会丢合并单元格和坐标；只存 JSON，调试和阅读都麻烦。

## 02 | 一站式工具

如果要“一个命令把 PDF 转成 Markdown”，先看这几个：

| 工具 | 强项 | 注意 |
|---|---|---|
| Docling | 格式多、版面+表格、MIT | 首次下载模型 |
| MinerU | 中文、扫描件、公式 | AGPL，GPU 更稳 |
| Unstructured | element 体系统一 | hi_res 较重 |
| marker | 转 Markdown 快 | GPL，复杂表需抽检 |
| MarkItDown | 轻量、易集成 | 不做深度版面 |

Docling 是通用场景里比较均衡的选择：

```python
from docling.document_converter import (
    DocumentConverter,
)

conv = DocumentConverter()
res = conv.convert("report.pdf")
print(res.document.export_to_markdown())
```

它支持 PDF、DOCX、PPTX、XLSX、HTML 和图片，输出 Markdown、JSON 或 DocTags。

怎么选？先看格式覆盖和输出形状。

要 Markdown 且格式多，优先 Docling；中文扫描件多，优先 MinerU；要统一 element 体系，选 Unstructured；只要快，选 marker；只做轻量转换，选 MarkItDown。

Docling 的强项是版面和表格，适合报告和手册；MinerU 的强项是中文和扫描件，适合论文和中文资料；Unstructured 的强项是格式覆盖和 element 体系，适合多格式入库；marker 的强项是速度和 Markdown 干净，适合批量转换。

MinerU 对中文、扫描件、公式和表格支持比较完整。

4.x 的 CLI 分成两层：

```bash
mineru-kit parse paper.pdf \
  -o paper.md --tier standard
mineru parse paper.pdf --json
```

第一行做单文件转换，第二行面向文档库和按页读取。

旧版本 2.x 的写法是 `mineru -p paper.pdf -o out/`，看到时不要混淆。

Unstructured 的价值是统一的 element 类型：

```text
Title / NarrativeText / ListItem / Table
Image / Header / Footer / PageNumber
```

它适合把多种格式归一成同一种结构再入库。

marker 的目标是快速转出干净的 Markdown，底层用 Surya 做 OCR 和版面。

MarkItDown 适合原型和“先把内容读出来”的场景，不要指望它处理复杂版面。

快速试的方法是：抽 20 页，覆盖正文、表格、扫描、公式，比较四件事：文字是否漏、顺序是否对、表格是否串列、坐标是否可用。

## 03 | PDF 底层库

如果需要坐标、表格候选或自定义规则，用底层库：

| 工具 | 强项 | 局限 |
|---|---|---|
| PyMuPDF | 快、坐标全、图片 | 无版面语义 |
| pdfplumber | 字符坐标、表格 | 速度慢 |
| pdfminer.six | 纯 Python、可定制 | API 低层 |
| pypdf | 合并、拆分、加密 | 文本质量一般 |

PyMuPDF 抽取文本块：

```python
import pymupdf

doc = pymupdf.open("report.pdf")
page = doc[0]
blocks = page.get_text("dict")["blocks"]
for b in blocks:
    if b["type"] != 0:
        continue
    for line in b["lines"]:
        spans = line["spans"]
        text = "".join(s["text"] for s in spans)
        print(round(line["bbox"][1]), text)
```

`bbox` 是引用回链和前端高亮的基础，别丢。

pdfplumber 抽取表格：

```python
import pdfplumber

with pdfplumber.open("report.pdf") as pdf:
    page = pdf.pages[0]
    print(page.extract_text())
    for table in page.extract_tables():
        print(table)
```

底层库的共同局限是：它们不知道“这是标题”“这是表格”“这两栏谁先读”。

你需要自己写规则，或者把结果交给上层模型。

底层库不是替代关系。常见组合是 PyMuPDF 做探测和渲染，pdfplumber 做表格候选，版面模型做区域分类。

## 04 | 表格、OCR、学术、公式

表格专项：

| 工具 | 强项 | 注意 |
|---|---|---|
| Camelot | 线框表准 | 依赖 Ghostscript |
| pdfplumber | 轻量、坐标全 | 复杂表头弱 |
| TableFormer | 合并单元格 | 在 Docling 内 |
| img2table | 图片表格 | 复杂表头弱 |

Camelot 用法：

```python
import camelot

tables = camelot.read_pdf(
    "report.pdf", pages="1-3",
    flavor="lattice",
)
print(tables[0].parsing_report)
```

线框表优先 Camelot lattice；无框表用 stream 或 pdfplumber；合并单元格多，用 TableFormer；扫描表先 OCR 再结构识别。

OCR 专项：

| 工具 | 强项 | 注意 |
|---|---|---|
| Tesseract | 成熟、多语言 | 版面弱、需预处理 |
| PaddleOCR | 中文强、版面全 | 3.x API 有变化 |
| Surya | 多语言、版面 | 核对许可和显存 |

Tesseract 命令：

```bash
tesseract scan.png out -l chi_sim+eng --psm 3
```

PaddleOCR 3.x 写法：

```python
from paddleocr import PaddleOCR

ocr = PaddleOCR(lang="ch")
results = ocr.predict("invoice.png")
for res in results:
    texts = res.json["res"]["rec_texts"]
    print(texts[:5])
```

2.x 的写法是 `ocr.ocr(path, cls=True)`，返回 `[box, (text, score)]`。

OCR 之前先做预处理：300 DPI、去噪、去斜、二值化。低分辨率直接识别，错误率会明显上升。

语言包要选对，中英混排用 `chi_sim+eng`；表格线相交处要单独处理。

英文印刷体用 Tesseract 就够；中文和表格混排优先 PaddleOCR；多语言和版面复杂可以用 Surya。

学术 PDF 用 GROBID 或 Nougat。

GROBID 输出 TEI XML，标题、作者、摘要、章节、参考文献都能拆出来，但只适合学术版式。

Nougat 把整页论文转成 Markdown 加 LaTeX，公式强，但主要面向 arXiv 风格论文，可能幻觉。

公式单图用 pix2tex，商业场景用 Mathpix。

公式输出一定要做 LaTeX 编译校验。

一个常见误区：用 OCR 的字符准确率来选解析器。OCR 只解决识别，不解决阅读顺序、表格结构和字段语义。

![解析工具分四层](images/fig05-tool-map.png)

*图 5：工具分四层，一站式跑通，底层和专项工具补洞。*

## 05 | 许可证与版本

商用前先看许可证：

| 工具 | 许可 | 商用注意 |
|---|---|---|
| Docling | MIT | 宽松 |
| Unstructured | Apache-2.0 | 宽松 |
| PyMuPDF | AGPL-3.0 / 商业 | SaaS 需评估 |
| MinerU | AGPL-3.0 | SaaS 需评估 |
| marker | GPL-3.0 | 分发需评估 |

AGPL 和 GPL 不等于不能商用，但如果对外提供 SaaS，或者分发修改后的代码，要核对义务。

另一个风险是版本升级。

解析器的模型、输出格式、默认参数都可能变。

升级前先在小样本上比较 CER、表格结构和下游召回，不要直接全量重建索引。

## 06 | 商业 API

| 产品 | 强项 | 注意 |
|---|---|---|
| Azure DI | 发票、表单、合同 | 按页计费、数据出境 |
| AWS Textract | 表格、表单、查询 | 复杂版面一般 |
| Document AI | 多语言、预置处理器 | 成本随功能上升 |
| LlamaParse | 复杂 PDF 转 Markdown | 外部依赖、需复核 |

商业 API 适合文档类型固定、团队不想维护模型、预算充足的场景。

不适合数据不能出境、文档量极大、需要深度定制解析逻辑的场景。

评估商业 API 不能只看“识别准不准”，还要看每页成本、并发限制、SLA、数据保留策略、字段 schema 是否可定制。

如果数据不能出境，商业 API 直接排除；如果文档量极大，按页计费可能比自建 GPU 更贵。

选商业 API 前问四个问题：数据能否出境？每页成本多少？字段 schema 能否定制？失败时是否返回坐标和置信度？

## 07 | 选型决策树

```text
DOCX/HTML/Markdown
└─ 文本流：python-docx / trafilatura

原生 PDF
├─ 单栏简单 → PyMuPDF + 规则
├─ 多栏/表格 → Docling / MinerU
└─ 字段级 → 商业 API / LLM

扫描件
├─ 量大规整 → OCR pipeline
└─ 复杂少量 → VLM / 商业 API
```

同一份 PDF 里可能混合多种页面：封面、文本页、扫描附件、横向表格。

不要整份文件选一个解析器，按页路由：文本页走 PDF 解析，扫描页走 OCR，表格页走 TableFormer。

三套默认组合：

| 场景 | 组合 | 成本 |
|---|---|---|
| 原型 | PyMuPDF + pdfplumber + PaddleOCR | 低 |
| 生产 | 页级路由 + Docling + OCR | 中 |
| 高精度 | 难页走商业 API/VLM | 高 |

高精度方案的关键不是全量上最贵的模型，而是质量门禁和抽样：轻量解析全量跑，只把难页送去重模型。

决策树不是死的。先用规则跑一遍，统计失败页比例，再决定是否上重模型。

![先探测，再路由](images/fig06-selection-tree.png)

*图 6：先探测再路由，难页再降级。*

## 08 | 工具速查

| 需求 | 首选 | 备选 |
|---|---|---|
| 通用 PDF 转 Markdown | Docling | MinerU |
| 中文扫描件 | MinerU | PaddleOCR |
| 多格式统一入库 | Unstructured | MarkItDown |
| 表格结构 | TableFormer | Camelot |
| OCR | PaddleOCR | Tesseract |
| 学术 PDF | GROBID | Nougat |
| 公式 | pix2tex | Mathpix |
| 快速批量转换 | marker | Docling |

## 09 | 小结

选工具的顺序是：

1. 看输入：文本层、版式、扫描质量；
2. 看输出：要纯文本、Markdown，还是带坐标的 JSON；
3. 看约束：成本、并发、数据合规、许可证；
4. 小样本对比：同一批文档跑两三个候选，比较结构和下游召回。

不要问“哪个工具最好”，要问“在我的文档、输出要求和预算下，哪个最合适”。

公开榜单（OmniDocBench、DocLayNet、PubLayNet）能帮你缩小范围，但不能代替自己的 golden set。文档分布和标注口径不同，榜单第一不等于在你的合同上最好。

一个生产组合：文件哈希去重 → 页级探测 → 文本页 Docling → 扫描页 PaddleOCR → 表格页 TableFormer → 低置信页 VLM → 统一 schema。

下一篇，进入九类文档的具体解析：单栏 PDF、双栏论文、扫描发票、财报表格、合同、DOCX/PPT、网页、截图和公式。

*下一篇：RAG 文档解析（三）：九类文档怎么解析，工程上怎么落地？*

## 参考文献

1. Auer, C., Lysak, M., Nassar, A., et al. Docling Technical Report. arXiv:2408.09869, 2024.
2. Wang, B., Xu, C., Zhao, X., et al. MinerU: An Open-Source Solution for Precise Document Content Extraction. arXiv:2409.18839, 2024.
3. Blecher, L., Cucurull, G., Scialom, T., Stojnic, R. Nougat: Neural Optical Understanding for Academic Documents. arXiv:2308.13418, 2023.
4. Du, Y., Li, C., Guo, R., et al. PP-OCR: A Practical Ultra Lightweight OCR System. arXiv:2009.09941, 2020.
5. Smock, B., Pesala, R., Abraham, R. PubTables-1M: Towards Comprehensive Table Extraction from Unstructured Documents. CVPR 2022. arXiv:2110.00061.
6. Nassar, A., Livathinos, N., Lysak, M., Staar, P. TableFormer: Table Structure Understanding with Transformers. CVPR 2022. arXiv:2203.01017.
7. Smith, R. An Overview of the Tesseract OCR Engine. ICDAR 2007.
