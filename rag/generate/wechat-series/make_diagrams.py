#!/usr/bin/env python3
"""Generate the nine WeChat diagrams for the RAG generation series.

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
    {text(375, 44, title, 26, INK, 700, "middle")}
    {text(375, 72, subtitle, 14, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 13, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=17, body_size=13):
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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "生成链路的五个环节", "检索之后、生成之前，还有一层上下文组装")]

    stages = [
        ("查询", GRAY), ("检索", BLUE), ("重排", BLUE),
        ("组装", ORANGE), ("生成", TEAL), ("校验", RED),
    ]
    for i, (name, color) in enumerate(stages):
        x = 25 + i * 110
        p.append(pill(x, 105, 100, 44, name, color, 13))
        if i < len(stages) - 1:
            p.append(line(x + 102, 127, x + 116, 127, LINE, 2, marker="arrow"))

    p.append(card(40, 205, 210, 140, "上下文没组织好", [
        "证据在，但排在中间",
        "重复块挤占预算",
        "表格缺表头",
    ], ORANGE, 15, 11))
    p.append(card(270, 205, 210, 140, "引用没校验", [
        "编号编造",
        "引用错配",
        "证据不支撑",
    ], RED, 15, 11))
    p.append(card(500, 205, 210, 140, "证据不足没约束", [
        "模型用参数知识",
        "编造条款号",
        "该拒答却回答",
    ], PURPLE, 15, 11))

    p.append(footer("检索对只是起点；组装、引用、拒答决定答案可不可信", 405))
    return "".join(p)


def fig02():
    w, h = 750, 465
    p = [header(w, h, "上下文组装的五步", "过滤、去重、扩展、排序、预算")]

    cards = [
        (40, 105, "1 过滤", ["分数阈值", "metadata / 权限"], BLUE),
        (270, 105, "2 去重", ["精确 / 近似", "父块只留一个"], TEAL),
        (500, 105, "3 扩展", ["父块 / 邻接", "表头 / 标题"], PURPLE),
        (40, 255, "4 排序", ["相关性 / 首尾", "文档顺序"], ORANGE),
        (270, 255, "5 预算", ["窗口 - 输出预留", "留 5%–10% 余量"], RED),
    ]
    for x, y, title, lines, color in cards:
        p.append(card(x, y, 210, 105, title, lines, color, 15, 11))

    p.append(line(252, 157, 268, 157, LINE, 2, marker="arrow"))
    p.append(line(482, 157, 498, 157, LINE, 2, marker="arrow"))
    p.append(polyline("605,212 605,235 145,235 145,253", LINE, marker="arrow"))
    p.append(line(252, 307, 268, 307, LINE, 2, marker="arrow"))

    p.append(rect(500, 255, 210, 105, GRAY[1], GRAY[2], 14))
    p.append(text(516, 285, "输出", 15, GRAY[3], 700))
    p.append(text(516, 311, "编号 + 来源 + 分隔", 11, BODY, 400))
    p.append(text(516, 333, "让模型能引用", 11, BODY, 400))
    p.append(line(482, 307, 498, 307, LINE, 2, marker="arrow"))

    p.append(footer("每一步都会改变模型看到的内容；跳过任何一步都可能丢证据", 442))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "lost in the middle", "开头和结尾更容易被利用，中间容易被忽略")]

    p.append(line(90, 340, 700, 340, LINE, 2, marker="arrow"))
    p.append(line(90, 340, 90, 115, LINE, 2, marker="arrow"))
    p.append(text(100, 125, "利用率", 11, MUTED, 600))
    p.append(text(100, 130, "", 11, MUTED, 400))

    for y in (170, 240, 310):
        p.append(line(95, y, 690, y, GRAY[2], 1, dashed=True))

    p.append(
        '<path d="M110,180 C200,290 300,325 395,325 '
        'C490,325 590,290 680,180" fill="none" '
        f'stroke="{TEAL[0]}" stroke-width="3"/>'
    )
    for cx, cy in ((110, 180), (250, 290), (395, 325), (540, 290), (680, 180)):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="5" fill="{TEAL[0]}"/>')

    p.append(text(110, 365, "开头", 11, MUTED, 600, "middle"))
    p.append(text(395, 365, "中间", 11, MUTED, 600, "middle"))
    p.append(text(680, 365, "结尾", 11, MUTED, 600, "middle"))

    p.append(rect(270, 110, 210, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(375, 132, "最强证据放两端", 12, ORANGE[3], 600, "middle"))

    p.append(footer("能 5 条说清楚，就不要放 20 条", 408))
    return "".join(p)


def fig04():
    w, h = 750, 425
    p = [header(w, h, "引用的四个粒度", "从文档级到断言级，越细越可追溯")]

    rows = [
        ("文档级", "[doc-123]", BLUE),
        ("块级", "[doc-123#chunk-4]", TEAL),
        ("句子级", "[doc-123#chunk-4#s2]", ORANGE),
        ("断言级", "claim → evidence span", RED),
    ]
    for i, (label, example, color) in enumerate(rows):
        y = 100 + i * 72
        p.append(rect(60, y, 630, 58, color[1], color[2], 10))
        p.append(text(80, y + 25, label, 14, color[3], 700))
        p.append(text(80, y + 46, example, 11, BODY, 400))
        p.append(text(660, y + 36, f"{i + 1}", 14, color[3], 700, "end"))

    p.append(footer("粒度越细，校验成本越高；生产常用块级引用 + 句子高亮", 405))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(w, h, "引用校验的三层", "存在性 → 归属性 → 支撑性，依次收紧")]

    gates = [
        (40, "存在性", ["evidence id", "在上下文里吗"], BLUE),
        (275, "归属性", ["实体 / 数字", "指向这条断言吗"], ORANGE),
        (510, "支撑性", ["NLI / LLM judge", "能推出断言吗"], RED),
    ]
    for x, title, lines, color in gates:
        p.append(card(x, 115, 200, 130, title, lines, color, 16, 11))

    p.append(line(242, 180, 273, 180, LINE, 2, marker="arrow"))
    p.append(line(477, 180, 508, 180, LINE, 2, marker="arrow"))

    p.append(rect(145, 290, 215, 52, TEAL[1], TEAL[2], 10))
    p.append(text(252, 322, "通过 → 输出", 14, TEAL[3], 700, "middle"))
    p.append(rect(390, 290, 215, 52, RED[1], RED[2], 10))
    p.append(text(497, 322, "失败 → 修订 / 拒答", 13, RED[3], 700, "middle"))

    p.append(footer("编造编号最容易拦；语义支撑最难判", 410))
    return "".join(p)


def fig06():
    w, h = 750, 430
    p = [header(w, h, "忠实度与正确性的 2x2", "忠实相对于上下文，正确相对于事实")]

    p.append(text(300, 98, "正确", 13, MUTED, 600, "middle"))
    p.append(text(540, 98, "错误", 13, MUTED, 600, "middle"))
    p.append(text(95, 175, "忠实", 13, MUTED, 600, "middle"))
    p.append(text(95, 295, "不忠实", 13, MUTED, 600, "middle"))

    cells = [
        (180, 110, "理想", "答案有据且正确", TEAL),
        (420, 110, "上下文错了", "忠实复述错误证据", ORANGE),
        (180, 230, "侥幸 / 参数知识", "答对但不可追溯", BLUE),
        (420, 230, "幻觉", "无支撑且错误", RED),
    ]
    for x, y, title, desc, color in cells:
        p.append(rect(x, y, 240, 105, color[1], color[2], 12))
        p.append(text(x + 16, y + 34, title, 15, color[3], 700))
        p.append(text(x + 16, y + 60, desc, 11, BODY, 400))

    p.append(footer("RAG 先保证忠实，再追求正确；忠实可以验证，正确需要外部事实", 410))
    return "".join(p)


def fig07():
    w, h = 750, 435
    p = [header(w, h, "四层评估指标", "检索、生成、引用、工程，各看各的")]

    cards = [
        (40, 105, "检索层", ["Recall@k", "Context Precision"], BLUE),
        (400, 105, "生成层", ["Faithfulness", "Answer Correctness"], TEAL),
        (40, 245, "引用层", ["Citation Precision", "Citation Recall"], ORANGE),
        (400, 245, "工程层", ["P95 延迟 / 成本", "拒答率 / 空结果率"], RED),
    ]
    for x, y, title, lines, color in cards:
        p.append(card(x, y, 310, 125, title, lines, color, 16, 12))

    p.append(footer("四层分开看；检索 0.9、生成 0.6，问题就在生成", 415))
    return "".join(p)


def fig08():
    w, h = 750, 445
    p = [header(w, h, "评估闭环", "线上失败回流到 golden set，再回到离线评估")]

    p.append(card(285, 100, 180, 72, "Golden set", ["分层 + 证据标注"], BLUE, 15, 11))
    p.append(card(530, 190, 180, 72, "离线评估", ["四层指标"], TEAL, 15, 11))
    p.append(card(285, 300, 180, 72, "回归门禁", ["关键指标不退化"], PURPLE, 15, 11))
    p.append(card(40, 190, 180, 72, "线上监控", ["引用点击 / 追问率"], ORANGE, 15, 11))

    p.append(polyline("465,136 530,136 530,188", LINE, marker="arrow"))
    p.append(polyline("620,262 620,300 467,300", LINE, marker="arrow"))
    p.append(polyline("285,336 220,336 220,264", LINE, marker="arrow"))
    p.append(polyline("130,190 130,136 283,136", LINE, marker="arrow"))

    p.append(text(375, 240, "失败归因到层", 12, INK, 600, "middle"))
    p.append(footer("失败案例要能回流到评估集，否则每次都在修个案", 425))
    return "".join(p)


def fig09():
    w, h = 750, 470
    p = [header(w, h, "一套可执行的默认生成架构", "组装、生成、校验、拒答、日志")]

    stages = [
        ("检索结果", "证据 + 分数", BLUE),
        ("上下文组装", "去重 / 排序 / 预算", ORANGE),
        ("带引用生成", "编号证据 + 约束", TEAL),
        ("引用校验", "存在 / 归属 / 支撑", PURPLE),
        ("修订 / 拒答", "删改或说明缺什么", RED),
        ("输出 + 日志", "引用高亮 + 可观测", GRAY),
    ]
    for i, (title, desc, color) in enumerate(stages):
        row, col = i // 3, i % 3
        x = 40 + col * 235
        y = 105 + row * 125
        p.append(rect(x, y, 210, 82, color[1], color[2], 12))
        p.append(rect(x, y, 210, 5, color[0], None, 2))
        p.append(text(x + 14, y + 30, title, 14, color[3], 700))
        p.append(text(x + 14, y + 54, desc, 11, BODY, 400))
        if col < 2:
            p.append(line(x + 212, y + 41, x + 230, y + 41, LINE, 2, marker="arrow"))
        if col == 2 and row == 0:
            p.append(polyline(f"{x + 105},{y + 84} {x + 105},{y + 100} 145,{y + 100} 145,{y + 118}", LINE, marker="arrow"))

    p.append(rect(40, 365, 680, 58, BLUE[1], BLUE[2], 10))
    p.append(text(60, 390, "离线支撑", 13, BLUE[3], 700))
    p.append(text(60, 411, "证据库 + golden set + 回归门禁", 11, BODY, 400))
    p.append(footer("先让答案有据，再让引用可信，最后用闭环证明它变好了", 450))
    return "".join(p)


FIGURES = {
    "fig01-generation-pipeline": fig01,
    "fig02-context-assembly": fig02,
    "fig03-lost-in-middle": fig03,
    "fig04-citation-levels": fig04,
    "fig05-citation-verification": fig05,
    "fig06-faithfulness-matrix": fig06,
    "fig07-four-layer-metrics": fig07,
    "fig08-eval-loop": fig08,
    "fig09-default-generation-pipeline": fig09,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
