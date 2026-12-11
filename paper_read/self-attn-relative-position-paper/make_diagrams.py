#!/usr/bin/env python3
"""Generate the four diagrams for the relative-position paper read.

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


def path(d, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="none" stroke="{color}" '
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
    p = [header(w, h, "绝对位置与相对位置", "绝对位置加在输入上；相对位置给每对 (i, j) 一条带距离标签的边")]

    xs = [95, 240, 385, 530, 675]

    # top: absolute
    p.append(text(45, 106, "绝对位置：把位置向量加到输入 embedding 上", 12, BLUE[3], 700))
    for i, x in enumerate(xs):
        p.append(rect(x - 22, 118, 44, 22, BLUE[1], BLUE[2], 6))
        p.append(text(x, 133, f"p{i + 1}", 11, BLUE[3], 600, "middle"))
        p.append(line(x, 140, x, 156, BLUE[0], 1.6, marker="arrow-blue"))
        p.append(rect(x - 38, 158, 76, 30, GRAY[1], GRAY[2], 6))
        p.append(text(x, 178, f"x{i + 1}", 12, BODY, 600, "middle"))
    p.append(text(45, 210, "每个位置一个固定向量，和绝对下标绑定；序列变长就要处理没见过的位置", 11, MUTED))

    p.append(line(45, 228, 705, 228, GRID, 1.2))

    # bottom: relative
    p.append(text(45, 256, "相对位置：每对 (i, j) 一条有向边，标签是 j - i", 12, ORANGE[3], 700))
    for i, x in enumerate(xs):
        p.append(rect(x - 38, 312, 76, 30, GRAY[1], GRAY[2], 6))
        p.append(text(x, 332, f"x{i + 1}", 12, BODY, 600, "middle"))

    arcs = [
        (0, 1, 30, "+1"),
        (0, 2, 48, "+2"),
        (1, 3, 48, "+2"),
        (3, 4, 30, "+1"),
    ]
    for i, j, lift, label in arcs:
        x1, x2 = xs[i], xs[j]
        cx = (x1 + x2) / 2
        top = 312 - lift
        p.append(path(f"M{x1},312 Q{cx},{top} {x2},312", ORANGE[0], 1.6, marker="arrow-orange"))
        p.append(text(cx, top - 6, label, 11, ORANGE[3], 700, "middle"))

    # backward edge below the tokens
    p.append(path("M675,342 Q522,378 385,342", TEAL[0], 1.6, marker="arrow-teal"))
    p.append(text(522, 394, "-2", 11, TEAL[3], 700, "middle"))

    p.append(footer("边标签 j - i 可正可负；距离超过 ±k 时压到边界，只保留 2k+1 个标签", 418))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "相对位置加在哪里", "Key 侧改变匹配分数；Value 侧改变内容贡献")]

    # ---------- top: key side
    p.append(text(45, 108, "Key 侧：式 (4)", 12, BLUE[3], 700))
    p.append(rect(45, 130, 70, 30, GRAY[1], GRAY[2], 6))
    p.append(text(80, 150, "x_j", 12, BODY, 600, "middle"))
    p.append(line(115, 145, 153, 145, LINE, 1.8, marker="arrow"))
    p.append(rect(153, 130, 70, 30, GRAY[1], GRAY[2], 6))
    p.append(text(188, 150, "W^K", 12, BODY, 600, "middle"))
    p.append(line(223, 145, 252, 145, LINE, 1.8, marker="arrow"))
    p.append(circle(266, 145, 14, "#ffffff", ORANGE[0], 2))
    p.append(text(266, 150, "+", 14, ORANGE[3], 700, "middle"))
    p.append(line(320, 145, 283, 145, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(rect(320, 130, 82, 30, ORANGE[1], ORANGE[2], 6))
    p.append(text(361, 150, "a_ij^K", 12, ORANGE[3], 700, "middle"))
    p.append(text(361, 176, "相对位置", 10, ORANGE[3], 400, "middle"))
    p.append(line(402, 145, 432, 145, LINE, 1.8, marker="arrow"))
    p.append(rect(432, 130, 150, 30, BLUE[1], BLUE[2], 6))
    p.append(text(507, 150, "q_i·(k_j + a_ij^K)^T / √d_z", 10.5, BLUE[3], 600, "middle"))
    p.append(line(582, 145, 606, 145, LINE, 1.8, marker="arrow"))
    p.append(rect(606, 130, 62, 30, GRAY[1], GRAY[2], 6))
    p.append(text(637, 150, "softmax", 10.5, BODY, 600, "middle"))
    p.append(line(668, 145, 690, 145, LINE, 1.8, marker="arrow"))
    p.append(rect(690, 130, 46, 30, GRAY[1], GRAY[2], 6))
    p.append(text(713, 150, "α_ij", 11, BODY, 700, "middle"))

    # q_i above the dot box
    p.append(rect(466, 86, 82, 24, GRAY[1], GRAY[2], 6))
    p.append(text(507, 102, "q_i = x_i W^Q", 10, BODY, 600, "middle"))
    p.append(line(507, 110, 507, 128, LINE, 1.6, marker="arrow"))

    # ---------- bottom: value side
    p.append(line(45, 218, 705, 218, GRID, 1.2))
    p.append(text(45, 246, "Value 侧：式 (3)", 12, ORANGE[3], 700))
    p.append(rect(45, 268, 70, 30, GRAY[1], GRAY[2], 6))
    p.append(text(80, 288, "x_j", 12, BODY, 600, "middle"))
    p.append(line(115, 283, 153, 283, LINE, 1.8, marker="arrow"))
    p.append(rect(153, 268, 70, 30, GRAY[1], GRAY[2], 6))
    p.append(text(188, 288, "W^V", 12, BODY, 600, "middle"))
    p.append(line(223, 283, 252, 283, LINE, 1.8, marker="arrow"))
    p.append(circle(266, 283, 14, "#ffffff", ORANGE[0], 2))
    p.append(text(266, 288, "+", 14, ORANGE[3], 700, "middle"))
    p.append(line(320, 283, 283, 283, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(rect(320, 268, 82, 30, ORANGE[1], ORANGE[2], 6))
    p.append(text(361, 288, "a_ij^V", 12, ORANGE[3], 700, "middle"))
    p.append(line(402, 283, 432, 283, LINE, 1.8, marker="arrow"))
    p.append(rect(432, 268, 170, 30, ORANGE[1], ORANGE[2], 6))
    p.append(text(517, 288, "z_i = Σ_j α_ij (v_j + a_ij^V)", 10.5, ORANGE[3], 600, "middle"))
    p.append(line(602, 283, 632, 283, LINE, 1.8, marker="arrow"))
    p.append(rect(632, 268, 56, 30, GRAY[1], GRAY[2], 6))
    p.append(text(660, 288, "z_i", 12, BODY, 700, "middle"))

    # alpha from top to the weighted sum
    p.append(path("M713,160 Q700,230 610,266", GRAY[0], 1.4, dashed=True, marker="arrow"))
    p.append(text(700, 222, "α_ij", 10, MUTED, 600))

    p.append(footer("a 与对应投影同维，直接相加；式 (5) 把相对项拆出来，保住批量矩阵乘", 418))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "相对位置在两个任务上都更好", "WMT 2014 newstest2014；相对位置只替代绝对位置，不做叠加")]

    def panel(x0, y0, pw, ph, ymin, ymax, ticks, title, groups):
        px = []
        px.append(text(x0 + pw / 2, 104, title, 12, INK, 700, "middle"))
        for t in ticks:
            y = y0 + ph - (t - ymin) / (ymax - ymin) * ph
            px.append(line(x0, y, x0 + pw, y, GRID, 1))
            px.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
        px.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
        for cx, label, abs_v, rel_v in groups:
            ya = y0 + ph - (abs_v - ymin) / (ymax - ymin) * ph
            yr = y0 + ph - (rel_v - ymin) / (ymax - ymin) * ph
            px.append(rect(cx - 34, ya, 28, y0 + ph - ya, GRAY[2], GRAY[0], 3))
            px.append(rect(cx + 6, yr, 28, y0 + ph - yr, BLUE[2], BLUE[0], 3))
            px.append(text(cx - 20, ya - 6, f"{abs_v:.1f}", 9.5, GRAY[3], 600, "middle"))
            px.append(text(cx + 20, yr - 6, f"{rel_v:.1f}", 9.5, BLUE[3], 600, "middle"))
            px.append(text(cx, y0 + ph + 20, label, 10.5, BODY, 600, "middle"))
            px.append(text(cx, y0 + ph + 38, f"+{rel_v - abs_v:.1f}", 10, ORANGE[3], 700, "middle"))
        return px

    p += panel(70, 120, 260, 210, 26.0, 29.5, [26, 27, 28, 29], "英德 EN-DE", [
        (140, "base", 26.5, 26.8),
        (270, "big", 27.9, 29.2),
    ])
    p += panel(420, 120, 260, 210, 37.5, 42.0, [38, 39, 40, 41, 42], "英法 EN-FR", [
        (490, "base", 38.2, 38.7),
        (620, "big", 41.2, 41.5),
    ])

    # legend
    p.append(rect(270, 382, 16, 12, GRAY[2], GRAY[0], 3))
    p.append(text(292, 392, "绝对位置", 10.5, BODY, 600))
    p.append(rect(370, 382, 16, 12, BLUE[2], BLUE[0], 3))
    p.append(text(392, 392, "相对位置", 10.5, BODY, 600))

    p.append(footer("摘要的 1.3 / 0.3 是 big 模型；base 的增量为 +0.3 / +0.5，增益并不均匀", 418))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "消融：窗口不用大，Value 侧可以省", "base、无绝对位置、英德 dev newstest2013")]

    # ---------- left: clipping distance
    x0, y0, pw, ph = 60, 125, 300, 210
    ymin, ymax = 10, 27
    p.append(text(x0 + pw / 2, 108, "裁剪距离 k", 12, INK, 700, "middle"))

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [10, 15, 20, 25]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))

    ks = ["0", "1", "2", "4", "16", "64", "256"]
    vals = [12.5, 25.5, 25.8, 25.9, 25.8, 25.9, 25.8]
    pts = []
    for i, (k, v) in enumerate(zip(ks, vals)):
        x = x0 + (i + 0.5) / len(ks) * pw
        y = yy(v)
        pts.append((x, y))
        p.append(text(x, y0 + ph + 18, k, 10, BODY, 600, "middle"))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    p.append(path(d, BLUE[0], 2))
    for x, y in pts:
        p.append(circle(x, y, 3.2, BLUE[0]))
    p.append(text(x0 + pw / 2, y0 + ph + 38, "k = 0 时 BLEU 12.5；k ≥ 2 后进入 25.8–25.9 平台", 10, MUTED, 400, "middle"))

    # ---------- right: ablation of a^V / a^K
    x1, pw1 = 430, 260
    p.append(text(x1 + pw1 / 2, 108, "边向量消融", 12, INK, 700, "middle"))
    for t in [10, 15, 20, 25]:
        y = yy(t)
        p.append(line(x1, y, x1 + pw1, y, GRID, 1))
        p.append(text(x1 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
    p.append(line(x1, y0 + ph, x1 + pw1, y0 + ph, LINE, 1.2))

    combos = [
        ("V,V K", 25.8, BLUE[2], BLUE[0]),
        ("-V,K", 25.8, BLUE[2], BLUE[0]),
        ("V,-K", 25.3, ORANGE[2], ORANGE[0]),
        ("-V,-K", 12.5, RED[2], RED[0]),
    ]
    bw = 42
    for i, (label, v, fill, stroke) in enumerate(combos):
        cx = x1 + (i + 0.5) / len(combos) * pw1
        y = yy(v)
        p.append(rect(cx - bw / 2, y, bw, y0 + ph - y, fill, stroke, 3))
        p.append(text(cx, y - 6, f"{v:.1f}", 10, stroke, 700, "middle"))
        p.append(text(cx, y0 + ph + 18, label, 10, BODY, 600, "middle"))
    p.append(text(x1 + pw1 / 2, y0 + ph + 38, "保留 Key 侧即可；去掉 Value 侧不掉点", 10, MUTED, 400, "middle"))

    p.append(footer("V = a_ij^V，K = a_ij^K；有/无组合见正文 Table 3；两个消融都只跑 base", 418))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-absolute-vs-relative": fig01,
        "fig02-relation-aware-attention": fig02,
        "fig03-bleu-results": fig03,
        "fig04-ablations": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
