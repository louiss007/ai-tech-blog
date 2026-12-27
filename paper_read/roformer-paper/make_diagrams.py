#!/usr/bin/env python3
"""Generate the five diagrams for the RoFormer paper read.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import cmath
import html
import math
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


def polar(cx, cy, r, deg):
    rad = math.radians(deg)
    return cx + r * math.cos(rad), cy - r * math.sin(rad)


def arc(cx, cy, r, a1, a2, color, width=2):
    x1, y1 = polar(cx, cy, r, a1)
    x2, y2 = polar(cx, cy, r, a2)
    large = 1 if abs(a2 - a1) > 180 else 0
    return path(
        f"M{x1:.1f},{y1:.1f} A{r},{r} 0 {large},0 {x2:.1f},{y2:.1f}",
        color,
        width,
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "位置信息怎么进模型", "前两种是加法；RoPE 是乘法：旋转 q、k")]

    # panel dividers
    p.append(line(260, 100, 260, 382, GRID, 1.2))
    p.append(line(490, 100, 490, 382, GRID, 1.2))

    # ---------- panel A: absolute additive
    p.append(text(145, 108, "绝对位置：加法", 13, BLUE[3], 700, "middle"))
    p.append(rect(95, 128, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(145, 147, "x_i", 13, BODY, 600, "middle"))
    p.append(circle(145, 178, 12, "#ffffff", BLUE[0], 1.8))
    p.append(text(145, 183, "+", 14, BLUE[3], 700, "middle"))
    p.append(rect(95, 198, 100, 28, BLUE[1], BLUE[2], 6))
    p.append(text(145, 217, "p_i", 13, BLUE[3], 600, "middle"))
    p.append(rect(95, 240, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(145, 259, "W_q / W_k", 12, BODY, 600, "middle"))
    p.append(rect(95, 282, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(145, 301, "q / k", 13, BODY, 600, "middle"))
    p.append(line(145, 156, 145, 165, LINE, 1.6, marker="arrow"))
    p.append(line(145, 198, 145, 191, LINE, 1.6, marker="arrow"))
    p.append(line(145, 190, 145, 239, LINE, 1.6, marker="arrow"))
    p.append(line(145, 268, 145, 281, LINE, 1.6, marker="arrow"))
    p.append(text(145, 342, "学习式位置表长度 = L", 10.5, MUTED, 400, "middle"))
    p.append(text(145, 362, "序列变长要处理新位置", 10.5, MUTED, 400, "middle"))

    # ---------- panel B: relative additive
    p.append(text(375, 108, "相对位置：加法", 13, ORANGE[3], 700, "middle"))
    p.append(rect(325, 128, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(375, 147, "x_n", 13, BODY, 600, "middle"))
    p.append(rect(325, 170, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(375, 189, "W_k", 13, BODY, 600, "middle"))
    p.append(circle(375, 220, 12, "#ffffff", ORANGE[0], 1.8))
    p.append(text(375, 225, "+", 14, ORANGE[3], 700, "middle"))
    p.append(rect(325, 242, 100, 28, ORANGE[1], ORANGE[2], 6))
    p.append(text(375, 261, "a_(m-n)", 12, ORANGE[3], 600, "middle"))
    p.append(rect(325, 284, 100, 28, GRAY[1], GRAY[2], 6))
    p.append(text(375, 303, "score", 12, BODY, 600, "middle"))
    p.append(line(375, 156, 375, 169, LINE, 1.6, marker="arrow"))
    p.append(line(375, 198, 375, 207, LINE, 1.6, marker="arrow"))
    p.append(line(375, 242, 375, 233, LINE, 1.6, marker="arrow"))
    p.append(line(375, 232, 375, 283, LINE, 1.6, marker="arrow"))
    p.append(text(375, 342, "成对项 b_(m-n)", 10.5, MUTED, 400, "middle"))
    p.append(text(375, 362, "线性注意力无法分解", 10.5, MUTED, 400, "middle"))

    # ---------- panel C: RoPE
    p.append(text(600, 108, "RoPE：乘法", 13, TEAL[3], 700, "middle"))
    # q chain
    p.append(rect(512, 122, 82, 26, GRAY[1], GRAY[2], 6))
    p.append(text(553, 140, "x_m", 12, BODY, 600, "middle"))
    p.append(rect(512, 158, 82, 26, GRAY[1], GRAY[2], 6))
    p.append(text(553, 176, "W_q", 12, BODY, 600, "middle"))
    p.append(rect(512, 194, 82, 26, TEAL[1], TEAL[2], 6))
    p.append(text(553, 212, "R_m", 12, TEAL[3], 600, "middle"))
    p.append(line(553, 148, 553, 157, LINE, 1.5, marker="arrow"))
    p.append(line(553, 184, 553, 193, LINE, 1.5, marker="arrow"))
    # k chain
    p.append(rect(612, 122, 82, 26, GRAY[1], GRAY[2], 6))
    p.append(text(653, 140, "x_n", 12, BODY, 600, "middle"))
    p.append(rect(612, 158, 82, 26, GRAY[1], GRAY[2], 6))
    p.append(text(653, 176, "W_k", 12, BODY, 600, "middle"))
    p.append(rect(612, 194, 82, 26, TEAL[1], TEAL[2], 6))
    p.append(text(653, 212, "R_n", 12, TEAL[3], 600, "middle"))
    p.append(line(653, 148, 653, 157, LINE, 1.5, marker="arrow"))
    p.append(line(653, 184, 653, 193, LINE, 1.5, marker="arrow"))
    # formula
    p.append(rect(505, 242, 196, 56, TEAL[1], TEAL[2], 8))
    p.append(text(603, 264, "q_m^T k_n =", 12, TEAL[3], 700, "middle"))
    p.append(text(603, 285, "f(x_m, x_n, n - m)", 11, TEAL[3], 600, "middle"))
    p.append(line(553, 220, 553, 241, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(line(653, 220, 653, 241, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(text(600, 342, "绝对旋转，相对内积", 10.5, MUTED, 400, "middle"))
    p.append(text(600, 362, "无参数，保范数", 10.5, MUTED, 400, "middle"))

    p.append(footer("RoPE 不改输入，也不加 bias；位置通过每层 q、k 的旋转进入注意力", 414))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "二维：旋转就是位置编码", "q 转 mθ，k 转 nθ；内积看到夹角差")]

    cx, cy, r = 230, 250, 125
    p.append(circle(cx, cy, r, "#ffffff", GRID, 2))
    p.append(line(cx - r - 20, cy, cx + r + 20, cy, GRID, 1.2))
    p.append(line(cx, cy - r - 20, cx, cy + r + 20, GRID, 1.2))
    p.append(text(cx + r + 24, cy + 4, "实轴", 10, MUTED))
    p.append(text(cx + 4, cy - r - 24, "虚轴", 10, MUTED))

    aq, aqm = 145, 185
    ak, akn = 25, 85
    qx, qy = polar(cx, cy, 80, aq)
    qmx, qmy = polar(cx, cy, r, aqm)
    kx, ky = polar(cx, cy, 80, ak)
    knx, kny = polar(cx, cy, r, akn)

    p.append(line(cx, cy, qx, qy, BLUE[0], 2, dashed=True, marker="arrow-blue"))
    p.append(line(cx, cy, qmx, qmy, BLUE[0], 2.4, marker="arrow-blue"))
    p.append(line(cx, cy, kx, ky, ORANGE[0], 2, dashed=True, marker="arrow-orange"))
    p.append(line(cx, cy, knx, kny, ORANGE[0], 2.4, marker="arrow-orange"))

    p.append(arc(cx, cy, 52, aq, aqm, BLUE[0], 1.8))
    p.append(text(162, 236, "mθ", 11, BLUE[3], 700, "middle"))
    p.append(arc(cx, cy, 70, ak, akn, ORANGE[0], 1.8))
    p.append(text(280, 182, "nθ", 11, ORANGE[3], 700, "middle"))
    p.append(arc(cx, cy, 96, akn, aqm, TEAL[0], 1.8))
    p.append(text(149, 173, "相对角", 10, TEAL[3], 700, "middle"))

    p.append(text(qx - 14, qy - 6, "q", 12, BLUE[3], 700))
    p.append(text(qmx - 30, qmy + 18, "q_m", 12, BLUE[3], 700))
    p.append(text(kx + 8, ky + 4, "k", 12, ORANGE[3], 700))
    p.append(text(knx + 8, kny - 6, "k_n", 12, ORANGE[3], 700))

    # right side
    p.append(rect(430, 118, 280, 104, GRAY[1], GRAY[2], 8))
    p.append(text(570, 142, "R_(Θ,m) W_q x_m", 12, INK, 700, "middle"))
    p.append(text(570, 166, "[cos mθ  -sin mθ] [x1]", 12, BODY, 600, "middle"))
    p.append(text(570, 188, "[sin mθ   cos mθ] [x2]", 12, BODY, 600, "middle"))
    p.append(text(570, 210, "先投影，再旋转", 10, MUTED, 400, "middle"))

    p.append(rect(430, 250, 280, 74, TEAL[1], TEAL[2], 8))
    p.append(text(570, 276, "q_m · k_n = |q||k| cos(Δθ + (n-m)θ)", 11.5, TEAL[3], 700, "middle"))
    p.append(text(570, 300, "内容夹角固定；位置只留 (n-m)θ", 10.5, TEAL[3], 400, "middle"))

    p.append(text(570, 360, "旋转不改变长度，只改变方向", 10.5, MUTED, 400, "middle"))
    p.append(text(570, 380, "正交矩阵保证数值稳定", 10.5, MUTED, 400, "middle"))

    p.append(footer("二维是复数乘法；d 维就是 d/2 个二维旋转的块对角拼接", 414))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "d 维：d/2 个频率，几何递减", "以 d = 128 为例；高频管邻近，低频管长程")]

    x0, y0, pw, ph = 70, 125, 340, 220
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))

    def yy(v):
        return y0 + ph - (math.log10(v) + 4) / 4 * ph

    for tick in (1, 1e-1, 1e-2, 1e-3, 1e-4):
        y = yy(tick)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        label = "1" if tick == 1 else f"1e{int(round(math.log10(tick)))}"
        p.append(text(x0 - 8, y + 4, label, 10, MUTED, 400, "end"))

    pts = []
    for i in range(1, 65):
        theta = 10000 ** (-2 * (i - 1) / 128)
        x = x0 + (i - 1) / 63 * pw
        pts.append((x, yy(theta)))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    p.append(path(d, BLUE[0], 2.2))
    p.append(circle(pts[0][0], pts[0][1], 3.2, BLUE[0]))
    p.append(circle(pts[-1][0], pts[-1][1], 3.2, BLUE[0]))

    for i in (1, 16, 32, 48, 64):
        x = x0 + (i - 1) / 63 * pw
        p.append(text(x, y0 + ph + 18, str(i), 10, BODY, 600, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 38, "维度对编号 i", 10, MUTED, 400, "middle"))
    p.append(text(x0 - 42, y0 - 12, "θ_i（对数轴）", 10, MUTED, 400))
    p.append(text(pts[0][0] + 8, pts[0][1] + 16, "θ1 = 1", 10, BLUE[3], 700))
    p.append(text(pts[-1][0] - 70, pts[-1][1] - 10, "θ64 ≈ 1.1e-4", 10, BLUE[3], 700))

    # right: pairing schematic
    p.append(text(590, 116, "每一对维度独立旋转", 12, INK, 700, "middle"))
    rows = [
        ("(x1, x2)", "θ1", 140),
        ("(x3, x4)", "θ2", 188),
        ("...", "...", 236),
        ("(x_(d-1), x_d)", "θ_(d/2)", 292),
    ]
    for left, right, y in rows:
        p.append(rect(470, y, 112, 28, GRAY[1], GRAY[2], 6))
        p.append(text(526, y + 19, left, 10.5, BODY, 600, "middle"))
        p.append(line(582, y + 14, 612, y + 14, TEAL[0], 1.5, marker="arrow-teal"))
        p.append(rect(612, y, 72, 28, TEAL[1], TEAL[2], 6))
        p.append(text(648, y + 19, right, 10.5, TEAL[3], 700, "middle"))

    p.append(text(590, 350, "块对角矩阵：不同频率互不干扰", 10.5, MUTED, 400, "middle"))
    p.append(text(590, 370, "低频转得慢，相位差保留得更久", 10.5, MUTED, 400, "middle"))
    p.append(footer("频率表与正弦位置编码同源；RoPE 把它从加法移到乘法", 414))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "长期衰减：上界随距离下降", "d = 128；纵轴是平均 |S_j|，不是单对分数")]

    x0, y0, pw, ph = 70, 125, 610, 230
    ymax = 35.0

    def xx(delta):
        return x0 + delta / 512 * pw

    def yy(v):
        return y0 + ph - v / ymax * ph

    for tick in (0, 10, 20, 30):
        y = yy(tick)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(tick), 10, MUTED, 400, "end"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))

    for tick in (0, 128, 256, 384, 512):
        p.append(text(xx(tick), y0 + ph + 18, str(tick), 10, BODY, 600, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 38, "相对距离 |m - n|", 10, MUTED, 400, "middle"))
    p.append(text(x0 - 46, y0 - 12, "平均 |S_j|", 10, MUTED, 400))

    half = 64
    theta = [10000 ** (-2 * i / 128) for i in range(half)]
    pts = []
    for delta in range(0, 513, 8):
        total = 0.0
        s = 0j
        for j in range(1, half + 1):
            s += cmath.exp(1j * delta * theta[j - 1])
            total += abs(s)
        pts.append((xx(delta), yy(total / half)))
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    p.append(path(d, BLUE[0], 2.2))
    for i in range(0, len(pts), 8):
        p.append(circle(pts[i][0], pts[i][1], 2.6, BLUE[0]))

    p.append(text(190, 168, "整体趋势向下", 10.5, BLUE[3], 700))
    p.append(text(500, 238, "但曲线会振荡", 10.5, ORANGE[3], 700))
    p.append(text(600, 150, "上界不是逐对单调", 10.5, MUTED, 400, "middle"))
    p.append(text(600, 168, "softmax 后仍可能关注远处", 10.5, MUTED, 400, "middle"))
    p.append(footer("复现论文 Figure 2 的量：平均 |S_j| 随相对距离增大而下降", 414))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(w, h, "三组实验：亮点与口径", "WMT、GLUE、CAIL2019-SCM")]

    # ---------- WMT
    p.append(text(170, 108, "WMT14 英德 BLEU", 12, INK, 700, "middle"))
    ymin, ymax = 26.5, 28.0
    y0, ph = 120, 78

    def wy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    p.append(line(80, y0 + ph, 260, y0 + ph, LINE, 1.2))
    for label, v, x in (("Transformer", 27.3, 120), ("RoFormer", 27.5, 210)):
        y = wy(v)
        fill, stroke = (GRAY[2], GRAY[0]) if label == "Transformer" else (BLUE[2], BLUE[0])
        p.append(rect(x - 30, y, 60, y0 + ph - y, fill, stroke, 3))
        p.append(text(x, y - 6, f"{v}", 10.5, stroke, 700, "middle"))
        p.append(text(x, y0 + ph + 18, label, 9.5, BODY, 600, "middle"))
    p.append(text(170, 236, "只涨 0.2；单次运行", 10, MUTED, 400, "middle"))

    # ---------- CAIL
    p.append(text(530, 108, "CAIL2019-SCM test acc", 12, INK, 700, "middle"))
    cmin, cmax = 66.0, 70.5
    c0, cph = 120, 78

    def cy(v):
        return c0 + cph - (v - cmin) / (cmax - cmin) * cph

    p.append(line(340, c0 + cph, 710, c0 + cph, LINE, 1.2))
    cvals = [
        ("BERT-512", 67.77, 370, GRAY),
        ("WoBERT-512", 68.10, 460, GRAY),
        ("RoF-512", 68.29, 550, BLUE),
        ("RoF-1024", 69.79, 640, TEAL),
    ]
    for label, v, x, palette in cvals:
        y = cy(v)
        p.append(rect(x - 34, y, 68, c0 + cph - y, palette[2], palette[0], 3))
        p.append(text(x, y - 6, f"{v:.2f}", 9.5, palette[3], 700, "middle"))
        p.append(text(x, c0 + cph + 18, label, 9, BODY, 600, "middle"))
    p.append(text(530, 236, "+1.50 是 512→1024 的内部增量", 10, MUTED, 400, "middle"))

    # ---------- GLUE deltas
    p.append(line(45, 252, 710, 252, GRID, 1))
    p.append(text(45, 272, "GLUE：相对 BERT 的差值", 12, INK, 700))
    zero = 300
    scale = 12
    p.append(line(zero, 280, zero, 378, LINE, 1.2))
    for tick in (-5, 0, 5, 10, 15):
        x = zero + tick * scale
        p.append(text(x, 396, str(tick), 9.5, MUTED, 400, "middle"))

    rows = [
        ("MRPC", 0.6),
        ("SST-2", -2.8),
        ("QNLI", -2.5),
        ("STS-B", 1.2),
        ("QQP", 15.2),
        ("MNLI", -4.4),
    ]
    for i, (label, delta) in enumerate(rows):
        y = 282 + i * 16
        p.append(text(60, y + 8, label, 10, BODY, 600))
        x2 = zero + delta * scale
        color = BLUE[0] if delta >= 0 else RED[0]
        fill = BLUE[2] if delta >= 0 else RED[2]
        if delta >= 0:
            p.append(rect(zero, y, x2 - zero, 11, fill, color, 2))
        else:
            p.append(rect(x2, y, zero - x2, 11, fill, color, 2))
        anchor = "start" if delta >= 0 else "end"
        tx = x2 + (4 if delta >= 0 else -4)
        p.append(text(tx, y + 10, f"{delta:+.1f}", 9.5, color, 700, anchor))

    p.append(text(500, 288, "QQP 的 +15.2 口径存疑", 9.5, ORANGE[3], 700))
    p.append(text(500, 304, "71.2 像 F1，86.4 像 accuracy", 9, MUTED, 400))
    p.append(text(500, 320, "BERT 一列或为原论文数字", 9, MUTED, 400))

    p.append(footer("三组证据都支持“可用”，不支撑“全面更好”；引用时要带口径", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-position-injection": fig01,
        "fig02-rope-2d": fig02,
        "fig03-frequency-schedule": fig03,
        "fig04-long-term-decay": fig04,
        "fig05-evidence": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
