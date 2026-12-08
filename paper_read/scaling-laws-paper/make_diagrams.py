#!/usr/bin/env python3
"""Generate the nine diagrams for the Scaling Laws paper-reading article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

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
WHITE = "#ffffff"

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke=WHITE, sw=1.5):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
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
        ("arrow-green", GREEN[0]),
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, label, color, fg=WHITE, h=24, size=11):
    return (
        rect(x, y - h + 6, w, h, color, rx=12)
        + text(x + w / 2, y - 1, label, size, fg, 600, "middle")
    )


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 560
    p = [header(w, h, "三条轴：模型 N、数据 D、算力 C",
                "损失对三者分别呈幂律；架构形状在合理范围内只影响几个百分点")]

    cards = [
        (18, BLUE, "模型规模 N", "0.076", "L(N) = (Nc / N)^0.076", [
            "非 embedding 参数",
            "768 → 1.5B",
            "约 6 个数量级",
        ]),
        (258, ORANGE, "数据规模 D", "0.095", "L(D) = (Dc / D)^0.095", [
            "WebText2 token",
            "22M → 23B",
            "2 个以上数量级",
        ]),
        (498, PURPLE, "训练算力 C", "0.050", "L(Cmin) = (Cc / Cmin)^0.050", [
            "C ≈ 6NBS",
            "按临界 batch 校正",
            "约 8 个数量级",
        ]),
    ]
    for x, colour, title, big, formula, bullets in cards:
        p.append(rect(x, 118, 234, 322, colour[1], colour[2], rx=12))
        p.append(text(x + 117, 152, title, 16, colour[3], 700, "middle"))
        p.append(text(x + 117, 208, big, 34, colour[0], 700, "middle"))
        p.append(text(x + 117, 232, "幂律指数", 10.5, MUTED, 400, "middle"))
        p.append(text(x + 117, 262, formula, 10.5, BODY, 500, "middle"))
        p.append(line(x + 18, 282, x + 216, 282, colour[2], 1))
        for i, b in enumerate(bullets):
            p.append(dot(x + 23, 316 + i * 40, 3.5, colour[0]))
            p.append(text(x + 35, 321 + i * 40, b, 12, BODY, 400))

    p.append(rect(40, 466, 670, 58, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 489, "指数很小，但跨 6～8 个数量级仍然笔直：这就是“可预测”的来源", 14, INK, 600, "middle"))
    p.append(text(375, 511, "真正决定性能的是规模，以及 N 与 D 的配比；不是深度、宽度或头数", 12, MUTED, 400, "middle"))
    p.append(footer("数据来源：论文 §1.2、§3、Appendix A；指数为 WebText2 + 该 Transformer 设置下的拟合值。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 590
    p = [header(w, h, "三条幂律：log-log 坐标上的直线",
                "纵轴是相对损失，横轴是相对规模；斜率就是负指数（归一化示意图）")]

    left, right, top, bottom = 82, 122, 118, 474
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(logx):
        return left + logx / 3 * plot_w

    def sy(v):
        return bottom - (v - 0.50) / 0.55 * plot_h

    for v in (0.5, 0.6, 0.7, 0.8, 0.9, 1.0):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 10, sy(v) + 4, f"{v:.1f}", 10.5, MUTED, 400, "end"))
    for lx, lab in ((0, "1x"), (1, "10x"), (2, "100x"), (3, "1000x")):
        p.append(line(sx(lx), top, sx(lx), bottom, GRID, 1))
        p.append(text(sx(lx), bottom + 24, lab, 11, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 8, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "损失（相对值）", 11, MUTED, 400, "start"))

    series = [
        ("N", 0.076, BLUE[0], "L ∝ N^-0.076"),
        ("D", 0.095, ORANGE[0], "L ∝ D^-0.095"),
        ("C", 0.050, PURPLE[0], "L ∝ C^-0.050"),
    ]
    for name, alpha, color, label in series:
        pts = [(sx(lx / 10), sy(10 ** (-alpha * lx / 10))) for lx in range(0, 31)]
        p.append(polyline(pts, color, 3))
        end_y = sy(10 ** (-alpha * 3))
        p.append(dot(sx(3), end_y, 5, color))
        p.append(text(sx(3) + 12, end_y + 4, label, 11, color, 700))

    p.append(rect(40, 514, 670, 52, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 536, "单次翻倍只降 5%～6%；10 倍规模则变成 0.80～0.89 倍", 13, BLUE[3], 600, "middle"))
    p.append(text(375, 555, "三条线都必须在“另外两个因素不是瓶颈”时测量；混在一起会得到不同的斜率", 10.5, MUTED, 400, "middle"))
    p.append(footer("示意：三条线归一化到同一起点；实际拟合范围与常数见论文 Figure 1、Appendix A。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(w, h, "固定 N 换形状：损失只动几个百分点",
                "深度、宽度、头数、FFN 维度的变化，远小于规模带来的变化")]

    left, right, top, bottom = 82, 250, 118, 446
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(logr):
        return left + logr / math.log10(60) * plot_w

    def sy(delta):
        return top + (0.04 - delta) / 0.08 * plot_h

    for d in (-0.04, -0.02, 0.0, 0.02, 0.04):
        color = LINE if d == 0 else GRID
        p.append(line(left, sy(d), w - right, sy(d), color, 1.2 if d == 0 else 1))
        p.append(text(left - 10, sy(d) + 4, f"{d * 100:+.0f}%", 10.5, MUTED, 400, "end"))
    for r, lab in ((1, "1×"), (10, "10×"), (60, "40×")):
        p.append(line(sx(math.log10(r)), top, sx(math.log10(r)), bottom, GRID, 1))
        p.append(text(sx(math.log10(r)), bottom + 24, lab, 11, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "相对基线损失", 11, MUTED, 400, "start"))

    p.append(rect(left, sy(0.02), w - right - left, sy(-0.02) - sy(0.02), "#f0fdf4", "#bbf7d0", rx=6))
    p.append(text(left + 14, sy(0.02) + 18, "±2% 带", 10.5, GREEN[0], 600))

    shapes = [
        (1.6, 0.007, BLUE[0], "(6, 4288)"),
        (2.4, -0.006, BLUE[0], ""),
        (3.6, 0.012, BLUE[0], ""),
        (5.0, -0.011, TEAL[0], "(12, 2048)"),
        (8.0, 0.004, TEAL[0], ""),
        (13.0, -0.015, ORANGE[0], "(48, 1024)"),
        (22.0, 0.010, ORANGE[0], ""),
        (40.0, -0.005, PURPLE[0], "(207, 768)"),
    ]
    for r, d, color, label in shapes:
        x, y = sx(math.log10(r)), sy(d)
        p.append(dot(x, y, 6, color))
        if label:
            p.append(text(x, y - 14, label, 10, color, 600, "middle"))

    p.append(rect(516, 118, 216, 348, "#fffbeb", "#fcd34d", rx=12))
    p.append(text(534, 150, "但注意", 14, ORANGE[3], 700))
    notes = [
        ("形状不敏感 ≠ 架构不重要", "注意力 vs LSTM 仍有明显差距"),
        ("论文比较的是", "同参数量、同数据、同训练设置"),
        ("极端值会偏离", "<2 层或极端深宽比不再适用"),
        ("工程上还要看", "并行度、显存、推理成本"),
    ]
    for i, (head, sub) in enumerate(notes):
        y = 190 + i * 66
        p.append(dot(534, y - 4, 3.5, ORANGE[0]))
        p.append(text(546, y, head, 11.5, BODY, 600))
        p.append(text(546, y + 18, sub, 10.5, MUTED, 400))

    p.append(rect(40, 486, 670, 46, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 507, "Figure 5 的口径：固定非 embedding 参数 N，损失变化只有几个百分点", 12.5, INK, 600, "middle"))
    p.append(text(375, 524, "深度从 6 到 207、宽度从 4288 到 768，都还能落在同一条趋势附近", 10.5, MUTED, 400, "middle"))
    p.append(footer("示意图：点的位置用于表达量级，不是论文原始数据。", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 580
    p = [header(w, h, "过拟合由 N^0.74 / D 决定",
                "模型大 8 倍，数据大约要跟着大 5 倍，才能把过拟合压回同一水平")]

    left, right, top, bottom = 92, 84, 122, 450
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(logn):
        return left + (logn - 8) / 3 * plot_w

    def sy(logd):
        return bottom - (logd - 9) / 5 * plot_h

    for ld in (9, 10, 11, 12, 13, 14):
        p.append(line(left, sy(ld), w - right, sy(ld), GRID, 1))
        p.append(text(left - 10, sy(ld) + 4, f"10^{ld}", 10.5, MUTED, 400, "end"))
    for ln, lab in ((8, "10^8"), (9, "10^9"), (10, "10^10"), (11, "10^11")):
        p.append(line(sx(ln), top, sx(ln), bottom, GRID, 1))
        p.append(text(sx(ln), bottom + 24, lab, 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text((left + w - right) / 2, bottom + 48, "非 embedding 参数量 N", 11, MUTED, 400, "middle"))
    p.append(text(left - 10, top - 12, "不过拟合所需数据 D（token）", 11, MUTED, 400, "start"))

    pts = []
    for i in range(0, 101):
        ln = 8 + i * 3 / 100
        ld = math.log10(5e3) + 0.74 * ln
        pts.append((sx(ln), sy(ld)))
    p.append(polyline(pts, BLUE[0], 3))

    for ln, label in ((8, "1 亿"), (9, "10 亿"), (10, "100 亿"), (11, "1000 亿")):
        ld = math.log10(5e3) + 0.74 * ln
        x, y = sx(ln), sy(ld)
        anchor = "start" if ln == 8 else ("end" if ln == 11 else "middle")
        p.append(dot(x, y, 6, BLUE[0]))
        p.append(text(x, y - 14, label, 10.5, BLUE[3], 600, anchor))

    p.append(rect(430, 138, 230, 92, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(446, 162, "D ≳ 5 × 10^3 · N^0.74", 13, BLUE[3], 700))
    p.append(text(446, 185, "8^0.74 ≈ 4.6", 12, INK, 600))
    p.append(text(446, 205, "所以“大 8 倍模型 → 大 5 倍数据”", 10.5, MUTED, 400))

    p.append(rect(40, 476, 670, 74, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 500, "怎么读这条线", 12, INK, 700))
    p.append(text(56, 522, "线上方：过拟合可控；线下方：模型容量相对数据太大，测试损失会变差", 11, BODY, 400))
    p.append(text(56, 540, "但这是“不过拟合”的下限，不是“算力最优”的配比；两者相差一个指数", 11, ORANGE[3], 600))
    p.append(footer("数据来源：论文 §4、Figure 9、Equation (4.4)；D 的常数依赖 tokenization。", 572))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 570
    p = [header(w, h, "训练曲线：一个容量地板 + 一个优化项",
                "L(N,S) = (Nc/N)^αN + (Sc/Smin)^αS；大模型地板更低，也更快")]

    left, right, top, bottom = 86, 96, 124, 430
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(logn):
        return left + logn / 3 * plot_w

    def sy(loss):
        return bottom - (loss - 1.8) / 2.0 * plot_h

    for lv in (2.0, 2.4, 2.8, 3.2, 3.6):
        p.append(line(left, sy(lv), w - right, sy(lv), GRID, 1))
        p.append(text(left - 10, sy(lv) + 4, f"{lv:.1f}", 10.5, MUTED, 400, "end"))
    for lx, lab in ((0, "1"), (1, "10"), (2, "100"), (3, "1000")):
        p.append(line(sx(lx), top, sx(lx), bottom, GRID, 1))
        p.append(text(sx(lx), bottom + 24, lab, 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "测试损失（nats/token）", 11, MUTED, 400, "start"))

    def curve(floor, amp, color, label, label_y):
        pts = []
        for i in range(0, 121):
            lx = i * 3 / 120
            s = 10 ** lx
            loss = floor + amp / (s ** 0.76)
            pts.append((sx(lx), sy(loss)))
        p.append(polyline(pts, color, 3))
        p.append(line(left, sy(floor), w - right, sy(floor), color, 1.2, dashed=True))
        p.append(text(w - right + 8, label_y, label, 10.5, color, 600))

    curve(2.15, 1.55, ORANGE[0], "小模型", sy(2.15) + 4)
    curve(2.55, 1.15, BLUE[0], "大模型", sy(2.55) + 4)

    p.append(text(sx(2.2), sy(2.15) - 10, "容量地板 (Nc/N)^αN", 10.5, ORANGE[3], 600))
    p.append(text(sx(2.2), sy(2.55) - 10, "容量地板", 10.5, BLUE[3], 600))

    p.append(rect(40, 476, 670, 64, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(56, 499, "第一项：数据无限、步数无限也降不下去的容量地板", 11.5, BLUE[3], 600))
    p.append(text(56, 520, "第二项：优化还没走完的部分，αS ≈ 0.76；用前段曲线可以粗略外推后段", 11, BODY, 400))
    p.append(text(56, 536, "更大的模型同时拥有更低的地板与更快的下降，所以“大模型更省样本”", 10.5, MUTED, 400))
    p.append(footer("示意：曲线形状按论文 αN≈0.077、αS≈0.76 绘制，纵轴做了平移；不是原始训练日志。", 560))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 580
    p = [header(w, h, "临界 batch：只由损失决定，不由模型大小决定",
                "Bcrit(L) = B* / L^(1/αB)，B* ≈ 2.1×10^8 token，αB ≈ 0.21")]

    left, right, top, bottom = 88, 106, 124, 424
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(loss):
        return left + (loss - 1.6) / 1.6 * plot_w

    def sy(logb):
        return bottom - (logb - 5.6) / 2.4 * plot_h

    for lb in (6, 6.5, 7, 7.5, 8):
        p.append(line(left, sy(lb), w - right, sy(lb), GRID, 1))
        p.append(text(left - 10, sy(lb) + 4, f"10^{lb:g}", 10.5, MUTED, 400, "end"))
    for lv in (1.6, 2.0, 2.4, 2.8, 3.2):
        p.append(line(sx(lv), top, sx(lv), bottom, GRID, 1))
        p.append(text(sx(lv), bottom + 24, f"{lv:.1f}", 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "临界 batch（token）", 11, MUTED, 400, "start"))

    pts = []
    for i in range(0, 101):
        loss = 1.6 + i * 1.6 / 100
        logb = math.log10(2.1e8) - math.log10(loss) / 0.21
        pts.append((sx(loss), sy(logb)))
    p.append(polyline(pts, PURPLE[0], 3))

    for loss, color, label in ((2.0, BLUE[0], "小模型"), (2.8, ORANGE[0], "大模型")):
        logb = math.log10(2.1e8) - math.log10(loss) / 0.21
        x, y = sx(loss), sy(logb)
        p.append(dot(x, y, 7, color))
        p.append(text(x + 12, y - 10, label, 10.5, color, 600))

    p.append(rect(448, 140, 224, 88, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(462, 164, "损失每降 13%", 11.5, PURPLE[3], 700))
    p.append(text(462, 186, "Bcrit 约翻倍", 13, PURPLE[0], 700))
    p.append(text(462, 208, "最大模型收敛时 1～2M token", 10, MUTED, 400))

    chips = [
        (48, "B ≪ Bcrit", "省算力", BLUE),
        (232, "B ≈ Bcrit", "时间/算力折中", TEAL),
        (440, "B ≫ Bcrit", "省步数", ORANGE),
    ]
    for x, label, desc, colour in chips:
        p.append(rect(x, 462, 168, 58, colour[1], colour[2], rx=10))
        p.append(text(x + 84, 484, label, 12, colour[3], 700, "middle"))
        p.append(text(x + 84, 505, desc, 11, MUTED, 400, "middle"))

    p.append(footer("B* 是拟合常数，不是推荐 batch；Bcrit 随目标损失变化，训练中是一个移动目标。", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 570
    p = [header(w, h, "10 倍算力，怎么分？",
                "N ∝ C^0.73，D ∝ C^0.27，B ∝ C^0.24，S ∝ C^0.03：大部分增量给模型")]

    rows = [
        ("模型 N", "×5.4", 5.4, BLUE, "C^0.73"),
        ("数据 D", "×1.9", 1.9, ORANGE, "C^0.27"),
        ("batch B", "×1.7", 1.7, TEAL, "C^0.24"),
        ("步数 S", "×1.1", 1.1, PURPLE, "C^0.03"),
    ]
    x0, x1 = 148, 604
    for i, (name, label, mult, colour, law) in enumerate(rows):
        y = 126 + i * 78
        p.append(text(44, y + 22, name, 13, colour[3], 700))
        p.append(text(44, y + 40, law, 10.5, MUTED, 400))
        p.append(rect(x0, y, x1 - x0, 44, "#f8fafc", "#e2e8f0", rx=8))
        p.append(rect(x0, y, (x1 - x0) * mult / 5.4, 44, colour[0], rx=8))
        p.append(text(x0 + 14, y + 28, label, 14, WHITE, 700))

    p.append(rect(40, 452, 670, 50, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 474, "10× 算力 → 模型约 5×，数据约 2×，步数几乎不变", 13, BLUE[3], 700, "middle"))
    p.append(text(375, 493, "“大模型比大数据更重要”是就训练算力最优而言，不是说数据不重要", 10.5, MUTED, 400, "middle"))

    p.append(footer("数据来源：论文 §6、Appendix A；指数为拟合值，不同设置会变，不能当作固定配方。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 590
    p = [header(w, h, "论文自己指出的矛盾：数据墙",
                "避免过拟合需要 D ∝ C^0.54；算力最优训练只用 D ∝ C^0.27")]

    left, right, top, bottom = 96, 92, 124, 430
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(logc):
        return left + (logc + 2) / 4 * plot_w

    def sy(logd):
        return bottom - (logd + 1) / 4 * plot_h

    for ld in (-1, 0, 1, 2, 3):
        p.append(line(left, sy(ld), w - right, sy(ld), GRID, 1))
        p.append(text(left - 10, sy(ld) + 4, f"10^{ld}", 10.5, MUTED, 400, "end"))
    for lc, lab in ((-2, "0.01×"), (-1, "0.1×"), (0, "1×"), (1, "10×"), (2, "100×")):
        p.append(line(sx(lc), top, sx(lc), bottom, GRID, 1))
        p.append(text(sx(lc), bottom + 24, lab, 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text((left + w - right) / 2, bottom + 48, "算力 C（相对交点 C*）", 11, MUTED, 400, "middle"))
    p.append(text(left - 10, top - 12, "数据 D（相对交点 D*）", 11, MUTED, 400, "start"))

    # shade right side
    p.append(rect(sx(0), top, w - right - sx(0), plot_h, "#fef2f2", None, rx=0))
    p.append(text(sx(0) + 10, top + 22, "外推区：算力最优所需数据 < 不过拟合下限", 10, RED[3], 600))

    for exponent, color in ((0.54, RED[0]), (0.27, BLUE[0])):
        pts = [(sx(-2 + i * 4 / 100), sy(-2 * exponent + i * 4 * exponent / 100)) for i in range(101)]
        p.append(polyline(pts, color, 3))

    p.append(rect(110, 136, 246, 62, "#f8fafc", "#e2e8f0", rx=8))
    p.append(line(124, 158, 152, 158, RED[0], 3))
    p.append(text(162, 162, "不过拟合下限 D ∝ C^0.54", 10.5, RED[3], 600))
    p.append(line(124, 182, 152, 182, BLUE[0], 3))
    p.append(text(162, 186, "算力最优 D ∝ C^0.27", 10.5, BLUE[3], 600))

    p.append(dot(sx(0), sy(0), 7, INK))
    p.append(text(sx(0) - 12, sy(0) - 12, "交点", 11, INK, 700, "end"))
    p.append(text(sx(0) + 12, sy(0) + 20, "C* ≈ 10^4 PF-days", 10.5, INK, 600))
    p.append(text(sx(0) + 12, sy(0) + 38, "N* ≈ 10^12 参数", 10.5, INK, 600))
    p.append(text(sx(0) + 12, sy(0) + 56, "D* ≈ 10^12 token", 10.5, INK, 600))
    p.append(text(sx(0) + 12, sy(0) + 74, "L* ≈ 1.7 nats/token", 10.5, MUTED, 600))

    p.append(rect(40, 486, 670, 74, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(56, 510, "这不是观测，是外推：论文明确说数值可能差一个数量级", 11.5, ORANGE[3], 700))
    p.append(text(56, 532, "两种解释：① 幂律在交点前失效；② 交点接近自然语言的熵，可提取的信息见底", 11, BODY, 400))
    p.append(text(56, 550, "第二种是论文提出的 conjecture，不是结论；数值也可能差一个数量级", 10.5, MUTED, 400))
    p.append(footer("数据来源：论文 §6.3、Equation (6.6)–(6.8)、Figure 15。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 590
    p = [header(w, h, "后视镜：幂律留下了，配比被修正",
                "Kaplan 2020 → GPT-3 → Chinchilla 2022 → 部署时代的“过度训练”")]

    x0, x1 = 58, 692
    yline = 210
    p.append(line(x0, yline, x0 + 558, yline, LINE, 3))
    nodes = [
        (x0, "2020.01", "Kaplan et al.", "1.5B 参数", "N ∝ C^0.73", BLUE),
        (x0 + 186, "2020.05", "GPT-3", "175B / 300B", "≈ 1.7 token/参数", TEAL),
        (x0 + 372, "2022.03", "Chinchilla", "70B / 1.4T", "≈ 20 token/参数", ORANGE),
        (x0 + 558, "2023–24", "Llama 2 / 3", "7B / 2T，8B / 15T", "数百～数千 token/参数", PURPLE),
    ]
    for x, date, name, size, ratio, colour in nodes:
        p.append(dot(x, yline, 9, colour[0]))
        p.append(text(x, yline - 42, date, 11, MUTED, 600, "middle"))
        p.append(text(x, yline - 22, name, 13, colour[3], 700, "middle"))
        p.append(text(x, yline + 36, size, 11, BODY, 600, "middle"))
        p.append(text(x, yline + 56, ratio, 10.5, colour[0], 600, "middle"))

    p.append(rect(40, 302, 670, 116, "#eff6ff", "#bfdbfe", rx=12))
    p.append(text(58, 328, "Chinchilla 修正了什么", 12.5, BLUE[3], 700))
    p.append(text(58, 352, "在更充分的超参调优下，给定训练算力，模型与数据应大致同比增长；", 11, BODY, 400))
    p.append(text(58, 372, "Kaplan 的 N ∝ C^0.73 把过多预算给了模型，数据相对不足。", 11, BODY, 400))
    p.append(text(58, 394, "核心方法论没有变：仍然是对数坐标上的幂律拟合，只是指数和常数被重估。", 10.5, MUTED, 400))

    p.append(rect(40, 438, 670, 96, "#f0fdf4", "#bbf7d0", rx=12))
    p.append(text(58, 464, "部署时代为什么又“过度训练”", 12.5, GREEN[3], 700))
    p.append(text(58, 488, "训练算力最优 ≠ 总成本最优。推理量很大时，用小模型多训练更划算；", 11, BODY, 400))
    p.append(text(58, 508, "于是 7B/8B 模型被喂了 2T～15T token，远超 Chinchilla 的 20 token/参数。", 11, BODY, 400))
    p.append(text(58, 526, "“最优配比”取决于你把训练、推理、延迟、显存哪一项放在目标函数里。", 10.5, MUTED, 400))

    p.append(footer("数据来源：Kaplan et al. 2020；Brown et al. 2020；Hoffmann et al. 2022；Touvron et al. 2023；Llama 3 2024。", 572))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = [
        ("fig01-three-axes", fig01),
        ("fig02-three-laws", fig02),
        ("fig03-shape-independence", fig03),
        ("fig04-overfitting", fig04),
        ("fig05-training-curve", fig05),
        ("fig06-critical-batch", fig06),
        ("fig07-compute-allocation", fig07),
        ("fig08-data-wall", fig08),
        ("fig09-timeline", fig09),
    ]
    for name, fn in figures:
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
