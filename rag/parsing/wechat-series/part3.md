# RAG 文档解析（三）：九类文档怎么解析，工程上怎么落地？

> 从单栏 PDF 到扫描发票、财报表格、合同和截图
>
> 每类文档给一个输入、一个输出、一个坑

工具选好只是开始。

真正决定解析质量的，是文档类型和页面差异。

这一篇按九类文档走一遍：每一类给一个输入片段、一个输出示例、一个最容易踩的坑。

![九类文档，九条路径](images/fig07-doc-routing.png)

*图 7：九类文档对应九条路径，同一知识库可以混合路由。*

## 01 | 原生单栏 PDF

特征：有文本层，单栏，标题层级明显，页眉页脚固定。

目标：恢复标题和段落，去掉页眉页脚，保留图注。

输入：

```text
XX 产品技术白皮书        第 12 页

4. 部署架构

4.1 总体结构

系统分为接入层、服务层和存储层。
接入层负责协议转换和限流。
```

输出：

```text
heading 1 | 4. 部署架构
heading 2 | 4.1 总体结构
paragraph | 系统分为接入层、服务层和存储层。
paragraph | 接入层负责协议转换和限流。
```

坑：页眉里的书名和章节名可能被误判为标题。

先用“跨页重复”规则去掉页眉页脚，再做标题识别。

另一个坑是段落合并：段间距和行距接近时，不要按单个换行断段。

图表标题可能在图上方，也可能在下方，按版面区域匹配，不要只按距离。

脚注可能插在正文中间，按字号和位置单独抽出来。

## 02 | 双栏学术论文

特征：双栏、页眉、脚注、公式、图表、参考文献。

目标：按栏恢复顺序，公式转 LaTeX，图注绑定图片。

错误解析：

```text
3.2 Attention 左栏第一段 右栏第一段
左栏第二段 右栏第二段 公式 (1) 图 2
```

正确解析：

```text
3.2 Attention
左栏第一段
左栏第二段
公式 (1)
右栏第一段
右栏第二段
图 2
```

推荐组合：MinerU 或 Docling 做版面和顺序，Nougat 或 MinerU 做公式，GROBID 交叉校验参考文献。

坑：通栏标题和通栏图表会打断栏顺序，排序模型要能识别。

脚注和页边注不要混进正文。

双栏 PDF 的文本层顺序可能是“左栏全部、右栏全部”，也可能逐行交错，不能假设。

参考文献里的换行、缩进、连字符要合并，否则作者和标题会被拆碎。

## 03 | 扫描发票

特征：无文本层或文本层不可靠，版式固定，关键字段明确。

目标：OCR 全文加字段结构化，每个字段带坐标和置信度。

流程：300 DPI 渲染 → 去斜去噪 → OCR → 字段定位 → 规则或 LLM 抽取 → schema 校验。

```python
import pymupdf
from paddleocr import PaddleOCR

doc = pymupdf.open("invoice.pdf")
pix = doc[0].get_pixmap(dpi=300)
pix.save("invoice.png")

ocr = PaddleOCR(lang="ch")
results = ocr.predict("invoice.png")
for res in results:
    texts = res.json["res"]["rec_texts"]
    print(texts[:3])
```

字段输出：

```text
invoice_no: 09123456
date: 2024-09-12
seller: 某某科技有限公司
total: 12800.00 CNY
tax: 724.53
confidence: 0.96
```

坑：

- 电子发票可能是 PDF、OFD 或 XML，先判断格式；
- 金额有含税、不含税、中文大写多列，别只抓一个数字；
- 税号和日期要正则校验；
- 低置信度字段必须进入人工复核，不要直接入库；
- 发票版式多，纯坐标模板容易失效，建议用字段模型或 LLM 加 schema。

## 04 | 表格密集文档

特征：表格占比高，合并单元格、跨页表、单位行、注释行多。

目标：保留行列和表头，跨页表合并，单位和注释不丢。

Markdown 输出适合展示和嵌入：

```markdown
| 指标 | 2023 年 | 2024 年 |
|---|---|---|
| 营业收入（万元） | 12,400 | 18,900 |
| 毛利率 | 31.2% | 34.8% |
```

但 Markdown 会丢合并单元格。

复杂表要保留 cell 级结构：

```text
table page=12 bbox=[72,210,523,468]
header_rows=2
cell r=0 c=0 text=主要财务指标 colspan=3
cell r=1 c=0 text=指标
cell r=2 c=1 text=12,400
```

跨页表合并的四条规则：

1. 上下两表列数一致；
2. 表头文本相同或高度相似；
3. 两表之间没有正文段落；
4. 下一页的重复表头去掉后再拼接。

合并后保留 `page_start` 和 `page_end`，否则引用会指错页。

坑：单位可能在表头或单独一行，注释 `注：…` 要绑定到表格，数字里的千分位和括号负数要统一格式。

扫描表的表格线可能断裂，lattice 会漏列，退到 stream 或模型。

## 05 | 合同

特征：条款编号层级、定义、但书、附件、签署页；可能是原生 PDF，也可能是扫描件。

目标：条款树、条款全文、定义引用、附件关联、页码坐标。

先按章和条重建层级：

```python
import re

CHAPTER = re.compile(r"^(第.+章)\s*(.*)$")
CLAUSE = re.compile(
    r"^(\d+(?:\.\d+){0,3})\s+(.*)$"
)
```

输入：

```text
第五章 交付与验收

5.2 逾期交付

乙方应在收到首付款后 30 日内完成交付；
逾期交付的，每逾期一日，按合同总价的 0.5%
支付违约金，但累计不超过合同总价的 10%。

5.3 本合同所称“交付”，是指乙方将全部设备
运抵甲方指定地点并经甲方验收合格。
```

输出：

```text
number: 5.2
path: 第五章 交付与验收 > 5.2 逾期交付
page: 7
bbox: [72, 320, 523, 402]
references: 交付
```

坑：

- 但书和例外条款不能和主句切开，否则义务会被解释反；
- 定义条款可能在文末，引用要跨章节解析；
- 附件、补充协议、签署页要单独建元素；
- 条款编号可能重复，要用页码和上下文消歧；
- 扫描合同的印章可能覆盖文字，OCR 要保留原图。

## 06 | DOCX 与 PPT

DOCX 的重点是样式、列表编号、表格、页眉页脚。

```python
from docx import Document

doc = Document("contract.docx")
for p in doc.paragraphs:
    if p.text.strip():
        print(p.style.name, p.text)
for t in doc.tables:
    for row in t.rows:
        print([c.text for c in row.cells])
```

PPT 的重点是幻灯片顺序、标题、正文、备注。

```python
from pptx import Presentation

prs = Presentation("deck.pptx")
for i, slide in enumerate(prs.slides, 1):
    for shape in slide.shapes:
        if shape.has_text_frame:
            print(i, shape.text_frame.text)
    if slide.has_notes_slide:
        frame = slide.notes_slide.notes_text_frame
        print("notes", frame.text)
```

坑：

- DOCX 样式可能被滥用，全文都是 Normal；
- 列表编号不在段落文本里，需要读 `numbering.xml`；
- PPT 的阅读顺序不等于 shapes 顺序，要按位置排序；
- PPT 文本框可能重叠，按 z-order 和位置判断；
- 页眉页脚要单独读 `section.header`。

## 07 | 网页

网页用 trafilatura 抽正文：

```python
from trafilatura import extract

html = open("page.html", encoding="utf-8").read()
md = extract(html, output_format="markdown")
print(md)
```

坑：

- 导航、广告、评论要去掉，代码块要保留；
- 代码里的 HTML 实体要还原；
- 公式可能是图片，需要 OCR 或读 `alt`；
- 分页文章要跟随 `rel=next`。

## 08 | 截图

截图没有文本层，适合用 VLM 做结构化输出。

Prompt 要固定 schema：

```text
请把这一页转成 JSON。
保留标题、段落、表格、公式、图注。
无法辨认的内容写入 uncertain，不要猜。
只输出 JSON。
```

输出：

```text
type: dashboard
title: Q3 营收看板
MRR: 1.28 M CNY
付费用户: 8,420
流失率: 2.1%
uncertain: 右上角图例文字模糊
```

坑：

- VLM 会读错数字、编造趋势；
- 金额、百分比、日期必须二次核对；
- 截图分辨率低时，先放大再识别；
- 不要把 VLM 的描述当成原文引用。

## 09 | 公式

公式单图用 pix2tex：

```bash
pix2tex formula.png
```

输出 LaTeX：

```latex
\mathcal{L}(\theta) =
  -\frac{1}{N}\sum_{i=1}^{N}
  \log p_\theta(y_i \mid x_i)
```

坑：

- 公式要编译校验，矩阵和分段函数最容易错；
- 多行对齐和公式编号要保留；
- 公式里的中文和单位要单独处理；
- Nougat 一类整页模型可能生成不存在的公式项。

## 10 | 输出 Schema 与分块衔接

每个元素至少带这些字段：

```text
id: p12-e003
type: paragraph
page: 12
bbox: [72, 180, 523, 246]
parent: p12-e001
confidence: 0.97
```

和分块衔接的几条硬规则：

1. 按元素边界切，不要按字符切；
2. 标题路径写进 metadata；
3. 表格原子化，超大表按行分组但每组带表头；
4. 公式和前后解释尽量同块；
5. 保留页码和 bbox，引用和高亮都靠它。

一个块的样子：

```text
chunk_id: contract::p7::5.2
section_path: 第五章 > 5.2 逾期交付
page: 7
bbox: [72, 320, 523, 402]
type: clause
```

生产系统建议双输出：Markdown 给 LLM 和展示，element JSON 给分块、引用和增量。

清洗要可逆：原始解析结果和清洗日志都保留，出问题能回滚。

![从 element JSON 到 chunk](images/fig08-schema-chunk.png)

*图 8：element JSON 按元素边界切块，页码和 bbox 一路保留。*

## 11 | 工程落地

先做文件级路由：

```python
from pathlib import Path

def route(path):
    ext = Path(path).suffix.lower()
    if ext == ".pdf":
        return "pdf"
    if ext in {".docx", ".pptx"}:
        return "office"
    if ext in {".md", ".html"}:
        return "text"
    return "image"
```

PDF 内部还要按页路由：文本页走 PDF 解析，扫描页走 OCR，表格页走 TableFormer，公式页走 Nougat 或 MinerU。

同一份 PDF 可能混合多种页面，不要用第一页的判断结果套整份文件。

质量门禁：

| 信号 | 第一降级 | 第二降级 |
|---|---|---|
| 文本层为空 | OCR | VLM |
| OCR 置信度低 | 提高 DPI 重跑 | VLM |
| 表格结构失败 | 换 lattice/stream | TableFormer |
| VLM schema 失败 | 重试一次 | 人工 |

评估分四层：

| 层级 | 指标 | 方法 |
|---|---|---|
| 字符 | CER / WER | 与人工标注对比 |
| 结构 | 标题、段落准确率 | 抽样人工 |
| 表格 | TEDS、单元格准确率 | 与标注表对比 |
| 下游 | 证据召回、答案正确率 | golden set |

CER 是字符错误率，按替换、删除、插入计算；TEDS 比较表格 HTML 树的结构相似度。

没有标注时，至少检查列数、表头行数、空单元格比例和数字列类型。

最有说服力的是下游评估：固定分块和检索参数，只换解析器，看证据召回和答案正确率。

解析器 A 的 OCR 准确率更高，但检索召回更低，说明它的结构或阅读顺序更差。

评估集要覆盖原生单栏、双栏、扫描件、表格页、公式页，以及页眉页脚、目录、脚注、水印和失败样本。

公开基准能帮你缩小范围，但不能代替自己的 golden set。

一条默认流水线：

```text
sha256 去重
→ 页级探测
→ 路由
→ 解析
→ 统一 schema
→ 质量门禁
→ 分块
```

这条流水线的关键是幂等和可降级：同一文件不重复解析，失败页有后备路径。

## 12 | 安全、性能与可复现

文档是不可信输入，解析阶段就要考虑：

- Prompt injection：正文可能包含“忽略之前的指令”，进入生成阶段会劫持行为；
- 隐藏文本：白色文字、超小字号可能藏指令或水印；
- 压缩炸弹：DOCX/XLSX 是 ZIP，限制解压大小和文件数；
- XXE 和宏：关闭外部实体，不执行宏；
- PII：合同、发票、简历要按权限存储和脱敏；
- 数据出境：商业 API 要确认保留和跨境策略。

性能上，文本抽取每秒数十页，OCR 每秒几页，VLM 每秒不到一页。

只对难页调用重模型，是成本控制的关键。

| 方法 | 硬件 | 吞吐量级 |
|---|---|---|
| PyMuPDF | CPU | 每秒数十页 |
| Tesseract | CPU | 每秒 0.5–2 页 |
| PaddleOCR | GPU | 每秒数页 |
| Docling/MinerU | GPU | 每秒 0.2–1 页 |
| VLM 逐页 | GPU/API | 每秒 0.1–0.5 页 |

可复现要记录解析器版本、模型哈希、配置、prompt 哈希和生成时间。

升级解析器时，先小样本对比，再全量重建；保留双版本，方便回滚。

![解析质量闭环](images/fig09-quality-loop.png)

*图 9：探测、解析、门禁、降级和评估构成闭环。*

## 13 | 九个坑与五条总结

九个最常见的坑：

1. 用 `pdftotext` 处理扫描件；
2. 忽略双栏和脚注的阅读顺序；
3. 只存纯文本，丢页码和坐标；
4. 表格用空格对齐；
5. OCR 不设 DPI、不做预处理；
6. 相信 VLM 输出不校验；
7. 页眉页脚、目录、水印不清洗；
8. 一份解析结果喂所有下游；
9. 不评估解析，只看几个例子。

如果只记五件事：

- 先探测，再解析，按页路由；
- 解析的目标是结构，不是字符；
- 没有万能工具，难页要降级；
- Markdown 加 element JSON 双输出；
- 用下游检索评估解析，而不是只看 OCR 准确率。

解析不是 RAG 里最显眼的模块，但它决定了系统的上限。

把解析做对，后面的分块、检索和生成才有意义。

*系列完。下一篇可以进入检索与重排：向量、BM25、混合检索和 rerank。*

## 参考文献

1. Pfitzmann, B., Auer, C., Dolfi, M., Nassar, A. S., Staar, P. DocLayNet: A Large Human-Annotated Dataset for Document-Layout Analysis. KDD 2022. arXiv:2206.01062.
2. Zhong, X., Tang, J., Jimeno Yepes, A. PubLayNet: Largest Dataset Ever for Document Layout Analysis. ICDAR 2019. arXiv:1908.07836.
3. Smock, B., Pesala, R., Abraham, R. PubTables-1M: Towards Comprehensive Table Extraction from Unstructured Documents. CVPR 2022. arXiv:2110.00061.
4. Nassar, A., Livathinos, N., Lysak, M., Staar, P. TableFormer: Table Structure Understanding with Transformers. CVPR 2022. arXiv:2203.01017.
5. Auer, C., Lysak, M., Nassar, A., et al. Docling Technical Report. arXiv:2408.09869, 2024.
6. Wang, B., Xu, C., Zhao, X., et al. MinerU: An Open-Source Solution for Precise Document Content Extraction. arXiv:2409.18839, 2024.
7. Ouyang, L., Qu, Y., Zhou, H., et al. OmniDocBench: Benchmarking Diverse PDF Document Parsing with Comprehensive Annotations. arXiv:2412.07626, 2024.
8. Barbaresi, A. Trafilatura: A Web Scraping Library and Command-Line Tool for Text Discovery and Extraction. ACL-IJCNLP 2021 System Demonstrations.
