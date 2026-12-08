#!/usr/bin/env python3
"""Generate the nine WeChat diagrams for the RAG parsing series.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
from pathlib import Path

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE / "images"
FONT = "'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"

INK = "#0f172a"
MUTED = "#64748b"
BODY = "#334155"
LINE = "#94a3b8"

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=10):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, dashed=False, marker="arrow"):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="2"{dash}{mark}/>'
    )


def header(width, height, title, subtitle):
    markers = ""
    for name, color in (
        ("arrow", LINE),
        ("arrow-blue", BLUE[0]),
        ("arrow-teal", TEAL[0]),
        ("arrow-orange", ORANGE[0]),
        ("arrow-purple", PURPLE[0]),
        ("arrow-red", RED[0]),
    ):
        markers += (
            f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="750" height="{height}" viewBox="0 0 750 {height}">
  <rect width="750" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(375, 44, title, 25, INK, 700, "middle")}
    {text(375, 72, subtitle, 14, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 13, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=16, body_size=12):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 16, y + 34, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 16, y + 62 + i * 22, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


def num(x, y, n, color):
    return (
        f'<circle cx="{x}" cy="{y}" r="10" fill="{color[0]}" '
        f'stroke="#ffffff" stroke-width="3"/>'
        + text(x, y + 4, str(n), 11, "#ffffff", 700, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "解析位于 RAG 的最前端", "解析决定后面所有环节的质量上限")]

    stages = [
        ("文档", 40, BLUE),
        ("解析", 150, ORANGE),
        ("清洗", 260, BLUE),
        ("分块", 370, BLUE),
        ("嵌入", 480, BLUE),
        ("索引", 590, BLUE),
    ]
    for name, x, color in stages:
        p.append(pill(x, 105, 100, 44, name, color, 14))
        if x < 590:
            p.append(line(x + 102, 127, x + 108, 127, LINE, 2, marker="arrow"))

    for name, x in [("查询", 75), ("检索", 225), ("重排", 375), ("生成", 525)]:
        p.append(pill(x, 195, 120, 40, name, GRAY, 13))
        if x < 525:
            p.append(line(x + 122, 215, x + 148, 215, LINE, 2, marker="arrow"))

    p.append(text(35, 178, "离线", 11, MUTED, 600))
    p.append(text(35, 265, "在线", 11, MUTED, 600))

    cards = [
        ("探测", "文本层、版面、扫描", 35, BLUE),
        ("解析", "文本 + 结构 + 坐标", 205, TEAL),
        ("归一化", "统一 element schema", 375, PURPLE),
        ("门禁", "低质量就降级", 545, ORANGE),
    ]
    for title, desc, x, color in cards:
        p.append(rect(x, 300, 160, 80, color[1], color[2], 12))
        p.append(rect(x, 300, 160, 4, color[0], None, 2))
        p.append(text(x + 14, 328, title, 14, color[3], 700))
        p.append(text(x + 14, 355, desc, 11, BODY, 400))

    p.append(text(375, 288, "解析拆成四步", 12, MUTED, 600, "middle"))
    p.append(footer("解析错了，后面的清洗、分块、检索都只能补救", 415))
    return "".join(p)


def fig02():
    w, h = 750, 420
    p = [header(w, h, "三种输入，三套方法", "输入类型决定解析路径，不能用一套算法打天下")]

    cards = [
        ("结构化文本", BLUE, "L1–L2", [
            "DOCX / HTML / Markdown",
            "遍历结构 + 去模板",
            "结构可靠，速度快",
        ]),
        ("固定版式", TEAL, "L2–L3", [
            "PDF / OFD",
            "坐标 + 版面 + 顺序",
            "没有段落和表格对象",
        ]),
        ("像素", ORANGE, "L4–L5", [
            "扫描 PDF / 图片",
            "OCR + 版面 + VLM",
            "只有像素，先识别",
        ]),
    ]
    for i, (title, color, tag, lines) in enumerate(cards):
        x = 30 + i * 235
        p.append(card(x, 95, 220, 240, title, lines, color, 17, 12))
        p.append(pill(x + 18, 285, 92, 32, tag, color, 11))

    p.append(footer("三类输入，三套算法；一个解析器打不了天下", 385))
    return "".join(p)


def fig03():
    w, h = 750, 400
    p = [header(w, h, "双栏页面的阅读顺序", "按内容流读会交错，按栏读才连续")]

    # left: wrong order
    p.append(rect(30, 95, 330, 235, RED[1], RED[2], 14))
    p.append(text(50, 123, "按内容流：交错", 15, RED[3], 700))
    for i in range(4):
        y = 155 + i * 38
        p.append(rect(55, y, 100, 14, "#ffffff", RED[2], 4))
        p.append(rect(205, y, 100, 14, "#ffffff", RED[2], 4))
    coords = [(105, 162), (255, 162), (105, 200), (255, 200)]
    for i, (x, y) in enumerate(coords):
        p.append(num(x - 38, y, i + 1, RED))
    p.append(polyline("67,162 205,162 67,200 205,200", RED[0], marker="arrow-red"))
    p.append(text(195, 300, "段落被拆散", 11, RED[3], 600, "middle"))

    # right: correct order
    p.append(rect(390, 95, 330, 235, BLUE[1], BLUE[2], 14))
    p.append(text(410, 123, "按栏：连续", 15, BLUE[3], 700))
    for i in range(4):
        y = 155 + i * 38
        p.append(rect(415, y, 100, 14, "#ffffff", BLUE[2], 4))
        p.append(rect(565, y, 100, 14, "#ffffff", BLUE[2], 4))
    left_pts = [(465, 162), (465, 200), (465, 238), (465, 276)]
    right_pts = [(615, 162), (615, 200), (615, 238), (615, 276)]
    for i, (x, y) in enumerate(left_pts + right_pts):
        p.append(num(x - 38, y, i + 1, BLUE))
    p.append(line(427, 172, 427, 266, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(615, 172, 615, 266, BLUE[0], 2, marker="arrow-blue"))
    p.append(polyline(
        "427,286 427,305 700,305 700,162 628,162",
        BLUE[0], dashed=True, marker="arrow-blue",
    ))
    p.append(text(555, 322, "读完左栏，跳到右栏", 11, BLUE[3], 600, "middle"))

    p.append(footer("PDF 不存阅读顺序；双栏必须按栏重建", 365))
    return "".join(p)


def fig04():
    w, h = 750, 470
    p = [header(w, h, "同一张表，五种输出形状", "工具差异不只是准确率，更是输出形状")]

    # source table
    p.append(rect(275, 88, 200, 98, GRAY[1], GRAY[2], 12))
    p.append(text(385, 112, "表 3：主要财务指标", 12, INK, 700, "middle"))
    p.append(line(295, 122, 455, 122, GRAY[2], 1))
    for i, row in enumerate([
        "指标      2023     2024",
        "营业收入  12,400   18,900",
        "毛利率    31.2%    34.8%",
    ]):
        p.append(text(293, 143 + i * 17, row, 11, BODY, 400))

    # connector bus
    p.append(line(375, 186, 375, 210, LINE, 2))
    p.append(line(95, 210, 655, 210, LINE, 2))
    for x in (95, 235, 375, 515, 655):
        p.append(line(x, 210, x, 238, LINE, 2, marker="arrow"))

    cards = [
        ("纯文本", "列关系丢失", ["指标 2023 2024", "营业收入 12,400"], GRAY),
        ("二维列表", "行列结构", ["[[指标, 2023]", " [营业收入, ...]"], BLUE),
        ("Markdown", "LLM 友好", ["| 指标 | 2023 |", "|---|---|"], TEAL),
        ("HTML / JSON", "合并单元格", ["<td rowspan=3>", "cell + bbox"], PURPLE),
        ("VLM JSON", "带坐标", ['"bbox": [0.12,', "0.25, 0.88]"], ORANGE),
    ]
    for i, (title, tag, lines, color) in enumerate(cards):
        x = 30 + i * 140
        p.append(rect(x, 240, 130, 150, color[1], color[2], 12))
        p.append(rect(x, 240, 130, 5, color[0], None, 2))
        p.append(text(x + 12, 266, title, 13, color[3], 700))
        p.append(text(x + 12, 288, tag, 11, MUTED, 400))
        for j, item in enumerate(lines):
            p.append(text(x + 12, 316 + j * 18, item, 11, BODY, 400))

    p.append(footer("先定输出形状，再选工具；没有一种输出能通吃", 435))
    return "".join(p)


def fig05():
    w, h = 750, 480
    p = [header(w, h, "解析工具分四层", "一站式跑通，底层和专项工具补洞")]

    bands = [
        ("一站式", "Docling / MinerU / Unstructured / marker", 90, BLUE),
        ("底层库", "PyMuPDF / pdfplumber / pdfminer / pypdf", 180, TEAL),
        ("专项", "Camelot / TableFormer / PaddleOCR / Tesseract / GROBID", 270, ORANGE),
        ("商业 API", "Azure DI / Textract / Document AI / LlamaParse", 360, PURPLE),
    ]
    for label, desc, y, color in bands:
        p.append(rect(20, y, 710, 72, color[1], color[2], 12))
        p.append(rect(20, y, 6, 72, color[0], None, 3))
        p.append(text(38, y + 42, label, 15, color[3], 700))

        items = desc.split(" / ")
        n = len(items)
        if n == 5:
            width, gap, start = 105, 10, 145
        else:
            width, gap, start = 138, 8, 145
        for i, item in enumerate(items):
            x = start + i * (width + gap)
            p.append(pill(x, y + 19, width, 34, item, color, 11))

    p.append(footer("先用一站式工具跑通，再用底层库和专项工具补洞", 465))
    return "".join(p)


def fig06():
    w, h = 750, 420
    p = [header(w, h, "先探测，再路由", "同一份文件也可以逐页选不同解析器")]

    p.append(rect(285, 95, 180, 48, GRAY[1], GRAY[2], 12))
    p.append(text(375, 125, "有文本层吗？", 15, INK, 700, "middle"))

    p.append(rect(50, 180, 300, 180, ORANGE[1], ORANGE[2], 14))
    p.append(text(70, 210, "没有：扫描件 / 图片", 15, ORANGE[3], 700))
    for i, item in enumerate([
        "版式规整 → OCR",
        "版式复杂 → VLM",
        "字段固定 → 商业 API",
    ]):
        p.append(text(85, 242 + i * 28, "· " + item, 12, BODY, 500))

    p.append(rect(400, 180, 300, 180, BLUE[1], BLUE[2], 14))
    p.append(text(420, 210, "有：先看格式", 15, BLUE[3], 700))
    for i, item in enumerate([
        "DOCX / HTML → 文本流",
        "PDF 单栏 → PyMuPDF",
        "PDF 多栏/表格 → Docling/MinerU",
    ]):
        p.append(text(435, 242 + i * 28, "· " + item, 12, BODY, 500))

    p.append(line(330, 143, 200, 176, LINE, 2, marker="arrow"))
    p.append(line(420, 143, 550, 176, LINE, 2, marker="arrow"))
    p.append(footer("先探测，再路由；难页再降级到 OCR 或 VLM", 395))
    return "".join(p)


def fig07():
    w, h = 750, 500
    p = [header(w, h, "九类文档，九条路径", "同一知识库可以混合路由，不必一套解析器打天下")]

    rows = [
        ("单栏 PDF", "PyMuPDF + 规则", "文本层", BLUE),
        ("双栏论文", "MinerU + GROBID", "版面 + 公式", TEAL),
        ("扫描发票", "PaddleOCR + 字段", "OCR", ORANGE),
        ("表格密集", "Camelot + TableFormer", "结构", PURPLE),
        ("合同", "Docling + 条款正则", "条款树", RED),
        ("DOCX / PPT", "python-docx / pptx", "样式", GRAY),
        ("网页", "trafilatura", "正文", BLUE),
        ("截图", "VLM + schema", "视觉", TEAL),
        ("公式", "pix2tex + Nougat", "LaTeX", ORANGE),
    ]
    for i, (doc, tool, tag, color) in enumerate(rows):
        row, col = i // 3, i % 3
        x = 30 + col * 235
        y = 95 + row * 115
        p.append(rect(x, y, 220, 95, color[1], color[2], 12))
        p.append(rect(x, y, 220, 5, color[0], None, 2))
        p.append(text(x + 14, y + 29, doc, 14, color[3], 700))
        p.append(text(x + 14, y + 53, tool, 11, BODY, 500))
        p.append(pill(x + 14, y + 65, 92, 22, tag, color, 11))

    p.append(footer("九类文档，九条路径；按页路由，不要整份套一个解析器", 475))
    return "".join(p)


def fig08():
    w, h = 750, 430
    p = [header(w, h, "从 element JSON 到 chunk", "按元素边界切，页码和 bbox 一路保留")]

    p.append(rect(30, 95, 290, 255, BLUE[1], BLUE[2], 14))
    p.append(text(50, 125, "element JSON", 16, BLUE[3], 700))
    for i, (kind, page) in enumerate([
        ("heading", "p1"),
        ("paragraph", "p1"),
        ("table", "p2"),
    ]):
        y = 150 + i * 55
        p.append(rect(50, y, 250, 40, "#ffffff", BLUE[2], 8))
        p.append(text(64, y + 17, kind, 12, BLUE[3], 700))
        p.append(text(64, y + 33, f"{page} · bbox · parent", 11, MUTED, 400))

    p.append(line(322, 222, 425, 222, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(330, 210, "按元素边界切", 11, ORANGE[3], 600))

    p.append(rect(430, 95, 290, 255, ORANGE[1], ORANGE[2], 14))
    p.append(text(450, 125, "chunks", 16, ORANGE[3], 700))
    p.append(rect(450, 148, 250, 72, "#ffffff", ORANGE[2], 8))
    p.append(text(464, 170, "chunk 1：heading + paragraph", 11, BODY, 600))
    p.append(text(464, 190, "section_path · page · bbox", 11, MUTED, 400))
    p.append(rect(450, 232, 250, 72, "#ffffff", ORANGE[2], 8))
    p.append(text(464, 254, "chunk 2：table（原子块）", 11, BODY, 600))
    p.append(text(464, 274, "page · bbox", 11, MUTED, 400))

    p.append(footer("结构、页码、bbox 一路带到索引；引用和高亮都靠它", 400))
    return "".join(p)


def fig09():
    w, h = 750, 430
    p = [header(w, h, "解析质量闭环", "门禁决定降级，golden set 决定门禁阈值")]

    top = [
        ("页级探测", 30, BLUE),
        ("路由", 200, TEAL),
        ("解析", 370, PURPLE),
        ("归一化", 540, GRAY),
    ]
    for name, x, color in top:
        p.append(rect(x, 90, 150, 58, color[1], color[2], 12))
        p.append(text(x + 75, 125, name, 14, color[3], 700, "middle"))
        if x < 540:
            p.append(line(x + 152, 119, x + 166, 119, LINE, 2, marker="arrow"))

    p.append(polyline("615,148 615,178 375,178 375,205", LINE, marker="arrow"))
    p.append(text(490, 172, "每页", 11, MUTED, 400))

    p.append(rect(60, 210, 180, 60, ORANGE[1], ORANGE[2], 12))
    p.append(text(150, 246, "降级：OCR / VLM", 13, ORANGE[3], 700, "middle"))

    p.append(rect(300, 210, 150, 60, RED[1], RED[2], 12))
    p.append(text(375, 246, "质量门禁", 14, RED[3], 700, "middle"))

    p.append(rect(520, 210, 180, 60, TEAL[1], TEAL[2], 12))
    p.append(text(610, 246, "通过 → 分块 / 索引", 13, TEAL[3], 700, "middle"))

    p.append(line(300, 240, 245, 240, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(250, 230, "低质量", 11, ORANGE[3], 400))
    p.append(line(450, 240, 515, 240, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(458, 230, "通过", 11, TEAL[3], 400))

    p.append(rect(300, 330, 150, 58, BLUE[1], BLUE[2], 12))
    p.append(text(375, 365, "golden set 评估", 13, BLUE[3], 700, "middle"))
    p.append(line(375, 330, 375, 275, BLUE[0], 2, dashed=True, marker="arrow-blue"))
    p.append(text(390, 305, "回归", 11, BLUE[3], 400))

    p.append(footer("解析不是一次性的；门禁、降级和评估让它可持续", 415))
    return "".join(p)


FIGURES = {
    "fig01-parsing-pipeline": fig01,
    "fig02-three-inputs": fig02,
    "fig03-reading-order": fig03,
    "fig04-output-shapes": fig04,
    "fig05-tool-map": fig05,
    "fig06-selection-tree": fig06,
    "fig07-doc-routing": fig07,
    "fig08-schema-chunk": fig08,
    "fig09-quality-loop": fig09,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
