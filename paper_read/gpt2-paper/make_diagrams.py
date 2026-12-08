#!/usr/bin/env python3
"""Generate the four diagrams for the GPT-2 paper-reading article.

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
GRID = "#e2e8f0"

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


def rect(x, y, w, h, fill, stroke=None, rx=8):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "WebText：从 Reddit 链接到 40GB 文本", "只保留人筛选过的网页；2017 年 12 月前的链接，去掉 Wikipedia")]

    boxes = [
        ("Reddit 外链", "≥ 3 karma", BLUE),
        ("45M 链接", "2017-12 前", BLUE),
        ("正文提取", "Dragnet", TEAL),
        ("清洗 / 去重", "去 Wikipedia", TEAL),
        ("8M 文档", "40GB 文本", ORANGE),
    ]
    xs = [30, 172, 314, 456, 598]
    for (title, sub, color), x in zip(boxes, xs):
        p.append(rect(x, 165, 125, 64, color[1], color[2], 10))
        p.append(text(x + 62, 190, title, 12, color[3], 700, "middle"))
        p.append(text(x + 62, 212, sub, 10.5, MUTED, 400, "middle"))
    for x in [155, 297, 439, 581]:
        p.append(line(x, 197, x + 15, 197, LINE, 1.8, marker="arrow"))

    p.append(rect(30, 270, 693, 52, GRAY[1], GRAY[2], 10))
    p.append(text(375, 292, "byte-level BPE：256 个基础字节 + 50,257 merges", 12, INK, 700, "middle"))
    p.append(text(375, 312, "任何 Unicode 字符串都能编码；评测不需要 UNK", 10.5, MUTED, 400, "middle"))

    p.append(text(375, 355, "训练 4 个尺寸的 LM：117M / 345M / 762M / 1542M", 12, BODY, 600, "middle"))
    p.append(text(375, 380, "自然文本里包含翻译、问答、摘要等任务的演示；模型从这些演示里学任务", 10.5, MUTED, 400, "middle"))

    p.append(footer("WebText 的筛选是启发式的：Reddit 人气不等于质量，但比全量 Common Crawl 干净", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "容量是零样本迁移的关键", "同一套 WebText 预训练，只改模型大小")]

    # left: accuracy
    x0, y0, pw, ph = 60, 135, 300, 190
    p.append(text(x0 + pw / 2, 112, "LAMBADA / CBT-CN 准确率（越高越好）", 11, INK, 700, "middle"))
    for t in [40, 60, 80, 100]:
        y = y0 + ph - (t - 40) / 60 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
    xs = [x0 + 30, x0 + 110, x0 + 190, x0 + 270]
    labels = ["117M", "345M", "762M", "1542M"]
    for x, label in zip(xs, labels):
        p.append(text(x, y0 + ph + 20, label, 10, MUTED, 400, "middle"))

    series = [
        ("LAMBADA", [45.99, 55.48, 60.12, 63.24], BLUE),
        ("CBT-CN", [87.65, 92.35, 93.45, 93.30], ORANGE),
    ]
    for name, vals, color in series:
        pts = []
        for x, v in zip(xs, vals):
            y = y0 + ph - (v - 40) / 60 * ph
            pts.append((x, y))
        p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), color[0], 2.2))
        for x, y in pts:
            p.append(circle(x, y, 3.2, "#ffffff", color[0], 1.8))
        p.append(text(pts[-1][0] + 5, pts[-1][1] + 4, f"{vals[-1]:.1f}", 10, color[3], 700))

    # right: perplexity
    x0, y0, pw, ph = 410, 135, 300, 190
    p.append(text(x0 + pw / 2, 112, "WikiText-2 困惑度（越低越好）", 11, INK, 700, "middle"))
    for t in [15, 20, 25, 30]:
        y = y0 + ph - (t - 15) / 15 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
    xs = [x0 + 30, x0 + 110, x0 + 190, x0 + 270]
    for x, label in zip(xs, labels):
        p.append(text(x, y0 + ph + 20, label, 10, MUTED, 400, "middle"))
    vals = [29.41, 22.76, 19.93, 18.34]
    pts = []
    for x, v in zip(xs, vals):
        y = y0 + ph - (v - 15) / 15 * ph
        pts.append((x, y))
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), TEAL[0], 2.2))
    for x, y in pts:
        p.append(circle(x, y, 3.2, "#ffffff", TEAL[0], 1.8))
    p.append(text(pts[-1][0] + 5, pts[-1][1] + 4, "18.34", 10, TEAL[3], 700))

    # legend
    p.append(line(90, 368, 114, 368, BLUE[0], 2.2))
    p.append(circle(102, 368, 3, "#ffffff", BLUE[0], 1.6))
    p.append(text(120, 372, "LAMBADA", 10, BODY, 600))
    p.append(line(190, 368, 214, 368, ORANGE[0], 2.2))
    p.append(circle(202, 368, 3, "#ffffff", ORANGE[0], 1.6))
    p.append(text(220, 372, "CBT-CN", 10, BODY, 600))
    p.append(line(290, 368, 314, 368, TEAL[0], 2.2))
    p.append(circle(302, 368, 3, "#ffffff", TEAL[0], 1.6))
    p.append(text(320, 372, "WikiText-2 PPL", 10, BODY, 600))

    p.append(footer("四个模型只改大小；容量越大，零样本表现越好，且都还在欠拟合 WebText", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "零样本任务光谱：有的 SOTA，有的还很远", "7/8 是语言建模数据集；下游任务的表现差异很大")]

    cards = [
        (30, 105, "语言建模", "7 / 8 SOTA", TEAL, [
            "LAMBADA 8.63 PPL",
            "CBT-CN 93.3%",
            "1BW 例外：42.16 vs 21.8",
        ]),
        (385, 105, "阅读理解", "CoQA 55 F1", ORANGE, [
            "BERT 监督 SOTA 89",
            "打平 3/4 个基线",
            "Winograd 70.7%",
        ]),
        (30, 255, "翻译 / 摘要", "5.0 / 21.4", RED, [
            "EN-FR BLEU 5.0 vs 33.5",
            "CNN-DM R-AVG 21.4 vs 32.75",
            "定性像样，定量仍远",
        ]),
        (385, 255, "开放域 QA", "4.1% EM", RED, [
            "5.3× 最高频基线",
            "top 1% 置信 63.1%",
            "离 30–50% 还很远",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 335, 135, color[1], color[2], 12))
        p.append(rect(x, y, 335, 6, color[0], None, 3))
        p.append(text(x + 16, y + 28, title, 13, color[3], 700))
        p.append(text(x + 16, y + 58, big, 21, color[3], 700))
        for i, line in enumerate(lines):
            p.append(text(x + 16, y + 84 + i * 17, line, 10.5, BODY, 400))

    p.append(footer("GPT-2 在语言建模上很强，但在需要精确输出/外部知识的任务上仍远不如监督系统", 422))
    return "".join(p)


OVERLAP = [
    ("PTB", 2.67, 0.88),
    ("WikiText-2", 0.66, 1.63),
    ("enwik8", 7.50, 6.31),
    ("text8", 2.34, 3.94),
    ("WikiText-103", 9.09, 2.42),
    ("1BW", 13.19, 3.75),
]


def fig04():
    w, h = 750, 430
    p = [header(w, h, "泛化还是记忆：8-gram 重叠检查", "测试集里有多少 8-gram 出现在训练集（论文 Table 6）")]

    x0, y0, pw, ph = 70, 130, 640, 200
    ymin, ymax = 0, 15

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [0, 3, 6, 9, 12, 15]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t}%", 10, MUTED, 400, "end"))

    centers = [120, 223, 326, 429, 532, 635]
    bw, gap = 24, 6
    for (label, own, web), cx in zip(OVERLAP, centers):
        total = 2 * bw + gap
        start = cx - total / 2
        for i, (v, color) in enumerate(((own, GRAY), (web, ORANGE))):
            bx = start + i * (bw + gap)
            top = yy(v)
            p.append(rect(bx, top, bw, y0 + ph - top, color[1], color[2], 3))
            p.append(text(bx + bw / 2, top - 6, f"{v:.1f}", 9.5, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 20, label, 10, BODY, 600, "middle"))

    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))

    # legend
    p.append(rect(150, 375, 16, 12, GRAY[1], GRAY[2], 3))
    p.append(text(174, 386, "与自身训练集", 10, BODY, 600))
    p.append(rect(330, 375, 16, 12, ORANGE[1], ORANGE[2], 3))
    p.append(text(354, 386, "与 WebText", 10, BODY, 600))

    p.append(footer("1BW 与自身训练集重叠 13.2%；WebText 训练/测试表现接近，说明模型还在欠拟合", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-webtext": fig01,
        "fig02-scaling": fig02,
        "fig03-task-spectrum": fig03,
        "fig04-overlap": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
