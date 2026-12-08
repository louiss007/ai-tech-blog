#!/usr/bin/env python3
"""Generate the diagrams for the RL post-training scaling article.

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
YELLOW = ("#a16207", "#fefce8", "#fef08a", "#713f12")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}{op}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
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
        ("arrow-gray", GRAY[0]),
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


def tag(x, y, label, color, w=None):
    width = w if w else max(46, len(label) * 11 + 16)
    return (
        rect(x, y, width, 24, color[1], color[2], rx=12)
        + text(x + width / 2, y + 16, label, 10.5, color[3], 600, "middle")
    )


def card(p, x, y, w, h, color, title, lines, title_size=13):
    p.append(rect(x, y, w, h, color[1], color[2], rx=10))
    p.append(rect(x, y, 6, h, color[0], None, rx=3))
    p.append(text(x + 18, y + 28, title, title_size, color[3], 700))
    yy = y + 50
    for item in lines:
        p.append(text(x + 18, yy, item, 10.5, BODY, 500))
        yy += 19


def axis_box(x, y, w, h):
    return (
        rect(x, y, w, h, "#fbfdff", "#e2e8f0", rx=6)
        + line(x, y + h, x + w, y + h, LINE, 1.2)
        + line(x, y, x, y + h, LINE, 1.2)
    )


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(
        w, h,
        "RL 后训练的三种资源约束",
        "同一目标：在约束下最小化 test loss；区别只在被固定的是哪一项",
    )]

    cards = [
        (BLUE, "① 算力受限", [
            "固定 C，选 N 与 D",
            "同样的 FLOPs，哪个模型",
            "把 loss 压得最低？",
        ]),
        (TEAL, "② 数据受限", [
            "固定 D，选 N 与 C",
            "同样的唯一数据，哪个",
            "模型学到的最多？",
        ]),
        (ORANGE, "③ 数据复用", [
            "固定 D_total，选 τ",
            "同一批数据重复多少遍，",
            "仍然不伤泛化？",
        ]),
    ]
    for i, (color, title, lines) in enumerate(cards):
        card(p, 40 + i * 230, 104, 210, 132, color, title, lines)

    p.append(rect(40, 268, 670, 78, BLUE[1], BLUE[2], rx=10))
    p.append(text(60, 298, "统一写法", 12.5, BLUE[3], 700))
    p.append(text(60, 322, "min L(N, X) = 1 − PassRate", 15, BLUE[3], 700))
    p.append(text(320, 298, "X 可以是累计算力 C，也可以是唯一数据量 D；", 11.5, BODY, 500))
    p.append(text(320, 320, "在 RL 里，最大化奖励等价于最小化这个 L。", 11.5, BODY, 500))

    stats = [
        ("0.5B – 72B", "Qwen2.5 七个尺寸", BLUE),
        ("63 次", "RL 微调（含重复与补充实验）", TEAL),
        ("50k+", "数学训练题；另有 Llama 3 1B–70B", PURPLE),
    ]
    for i, (big, small, color) in enumerate(stats):
        x = 40 + i * 230
        p.append(rect(x, 376, 210, 82, color[1], color[2], rx=10))
        p.append(text(x + 105, 410, big, 20, color[3], 700, "middle"))
        p.append(text(x + 105, 436, small, 10.5, BODY, 500, "middle"))

    p.append(rect(40, 486, 670, 58, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 511, "三类问题共用一套 log-log 拟合；读论文时先确认横轴是什么。", 11.5, INK, 700, "middle"))
    p.append(text(375, 531, "算力、数据、复用不是三个故事，而是同一条曲线的三个切面。", 10.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §1、§3–§5；示意图，不按比例。", 584))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 620
    p = [header(
        w, h,
        "一条 log-log 直线，两个参数",
        "test loss 随资源量按幂律下降；斜率是学习效率，截距是曲线的高度",
    )]

    left, right, top, bottom = 66, 430, 118, 424

    def sx(exp):
        return left + (exp - 16) / 5 * (right - left)

    def sy(v):
        return bottom - (v - 0.4) / 0.6 * (bottom - top)

    p.append(axis_box(left, top, right - left, bottom - top))
    for i in range(6):
        e = 16 + i
        x = sx(e)
        p.append(line(x, top, x, bottom, GRID, 1))
        p.append(text(x, bottom + 18, f"1e{e}", 9, MUTED, 400, "middle"))
    for i in range(4):
        v = 0.4 + i * 0.2
        y = sy(v)
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 8, y + 4, f"{v:.1f}", 9, MUTED, 400, "end"))
    p.append(text(left - 8, top - 10, "test loss", 10, MUTED, 400, "end"))
    p.append(text((left + right) / 2, bottom + 38, "累计资源量 X（log）", 10, MUTED, 400, "middle"))

    lines = [
        ("0.5B", 1e16, 0.985, 1e18, 0.945, BLUE[0], 2.4),
        ("1.5B", 1e16, 0.975, 1e19, 0.855, TEAL[0], 2.4),
        ("3B", 1e16, 0.955, 1e19, 0.745, GREEN[0], 2.4),
        ("7B", 1e17, 0.875, 2e19, 0.600, ORANGE[0], 2.4),
        ("14B", 1e17, 0.825, 5e19, 0.505, PURPLE[0], 2.4),
        ("32B", 1e17, 0.790, 1e20, 0.455, RED[0], 2.4),
        ("72B", 3e18, 0.530, 2e20, 0.430, GRAY[0], 2.4),
    ]
    for name, x1, y1, x2, y2, color, width in lines:
        dashed = name == "72B"
        p.append(line(sx(math.log10(x1)), sy(y1), sx(math.log10(x2)), sy(y2), color, width, dashed=dashed))
        dy = 12 if name == "72B" else 4
        p.append(text(sx(math.log10(x2)) + 4, sy(y2) + dy, name, 9.5, color, 700))

    # slope annotation on 7B line
    xa, ya = sx(17.2), sy(0.855)
    xb, yb = sx(18.2), sy(0.745)
    p.append(line(xa, ya, xb, ya, GRAY[0], 1, dashed=True))
    p.append(line(xb, ya, xb, yb, GRAY[0], 1, dashed=True))
    p.append(text((xa + xb) / 2, ya - 7, "Δlog X", 8.5, MUTED, 400, "middle"))
    p.append(text(xb + 6, (ya + yb) / 2 + 4, "−k(N)", 9.5, GRAY[3], 700))

    # formula card
    p.append(rect(452, 112, 260, 150, BLUE[1], BLUE[2], rx=10))
    p.append(text(470, 140, "主公式", 12, BLUE[3], 700))
    p.append(text(470, 166, "log L(N,X)", 14, INK, 700))
    p.append(text(470, 188, "= −k(N) · log X + E(N)", 14, INK, 700))
    p.append(text(470, 216, "k(N) = Kmax / (1 + N0/N)", 12.5, BLUE[3], 700))
    p.append(text(470, 242, "X = C（算力）或 D（数据）", 10.5, BODY, 500))

    p.append(rect(452, 278, 260, 148, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(470, 304, "怎么读", 12, INK, 700))
    notes = [
        ("k(N)", "斜率：每单位 log 资源，loss 降多少"),
        ("E(N)", "截距：曲线整体的高低（外推量）"),
        ("Kmax", "斜率的理论上限"),
        ("N0", "效率走到半程时的模型规模"),
    ]
    yy = 328
    for key, value in notes:
        p.append(text(470, yy, key, 10.5, BLUE[3], 700))
        p.append(text(512, yy, value, 9.8, BODY, 500))
        yy += 23

    p.append(rect(40, 470, 670, 96, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 498, "同一模型，换一条横轴，斜率不变", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 523, "在 C = N·D·φ 的近似下，k_C(N) = k_D(N) = k(N)", 11, BODY, 500, "middle"))
    p.append(text(375, 545, "两个截距相差 k(N)·log(Nφ)；这是论文附录 C.2 的一致性检验。", 10.2, MUTED, 400, "middle"))

    p.append(footer("示意图：曲线形态依据论文图 1、图 3 重绘；纵轴为 test loss（1 − 通过率）。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 610
    p = [header(
        w, h,
        "两种预测协议：跨模型，跨时间",
        "论文用同一套公式做两次考试：预测更大的模型，和预测更晚的训练",
    )]

    # left panel
    lx, ly, lw, lh = 52, 112, 310, 290

    def lsx(exp):
        return lx + (exp - 16) / 5 * lw

    def lsy(v):
        return ly + lh - (v - 0.4) / 0.6 * lh

    p.append(text(lx + lw / 2, 100, "A. 跨模型外推（Inter-model）", 12, BLUE[3], 700, "middle"))
    p.append(axis_box(lx, ly, lw, lh))
    for i in range(4):
        v = 0.4 + i * 0.2
        p.append(line(lx, lsy(v), lx + lw, lsy(v), GRID, 1))
        p.append(text(lx - 6, lsy(v) + 4, f"{v:.1f}", 8.5, MUTED, 400, "end"))
    p.append(text(lx + lw / 2, ly + lh + 22, "log 算力", 9.5, MUTED, 400, "middle"))

    series = [
        (1e16, 0.975, 1e18, 0.940, BLUE[0], "0.5B"),
        (1e16, 0.955, 1e19, 0.845, TEAL[0], "1.5B"),
        (1e16, 0.930, 1e19, 0.735, GREEN[0], "3B"),
        (1e17, 0.855, 2e19, 0.610, ORANGE[0], "7B"),
        (1e17, 0.805, 5e19, 0.505, PURPLE[0], "14B"),
        (1e17, 0.775, 1e20, 0.455, RED[0], "32B"),
    ]
    for x1, y1, x2, y2, color, name in series:
        p.append(line(lsx(math.log10(x1)), lsy(y1), lsx(math.log10(x2)), lsy(y2), color, 2.2))
    # 72B prediction
    p.append(line(lsx(18.48), lsy(0.520), lsx(20.30), lsy(0.430), GRAY[0], 2.6, dashed=True))
    p.append(text(lsx(20.30) - 6, lsy(0.430) - 8, "72B（预测）", 9.5, GRAY[3], 700, "end"))
    p.append(line(lsx(18.0), ly + 8, lsx(18.0), ly + lh, RED[0], 1.2, dashed=True))
    p.append(text(lsx(18.0) + 5, ly + 20, "拟合截止 32B", 9, RED[3], 700))

    p.append(rect(52, 430, 310, 76, BLUE[1], BLUE[2], rx=8))
    p.append(text(210, 454, "用 0.5B–32B 的曲线拟合参数", 10.5, BLUE[3], 700, "middle"))
    p.append(text(210, 475, "再预测没参与拟合的 72B", 10, BODY, 500, "middle"))
    p.append(text(210, 495, "检验的是：规律能不能跨规模", 9.8, MUTED, 400, "middle"))

    # right panel
    rx, ry, rw, rh = 408, 112, 300, 290

    def rsx(t):
        return rx + t * rw

    def rsy(v):
        return ry + rh - (v - 0.4) / 0.6 * rh

    p.append(text(rx + rw / 2, 100, "B. 跨时间外推（Intra-model）", 12, TEAL[3], 700, "middle"))
    p.append(axis_box(rx, ry, rw, rh))
    for i in range(4):
        v = 0.4 + i * 0.2
        p.append(line(rx, rsy(v), rx + rw, rsy(v), GRID, 1))
        p.append(text(rx - 6, rsy(v) + 4, f"{v:.1f}", 8.5, MUTED, 400, "end"))
    p.append(text(rx + rw / 2, ry + rh + 22, "训练进度（步数）", 9.5, MUTED, 400, "middle"))

    def curve(t):
        return 0.86 - 0.40 / (1 + math.exp(-(t - 0.45) * 9))

    early = [(rsx(i / 100), rsy(curve(i / 100))) for i in range(0, 41)]
    late = [(rsx(i / 100), rsy(curve(i / 100))) for i in range(40, 101)]
    p.append(polyline(early, TEAL[0], 3))
    p.append(polyline(late, GRAY[0], 2.8, dashed=True))
    p.append(line(rsx(0.40), ry, rsx(0.40), ry + rh, ORANGE[0], 1.4, dashed=True))
    p.append(text(rsx(0.40) + 6, ry + 18, "只用前 40% 拟合", 9, ORANGE[3], 700))
    p.append(dot(rsx(0.40), rsy(curve(0.40)), 4, TEAL[0]))
    p.append(text(rsx(0.62), rsy(0.49), "预测后 60%", 10, TEAL[3], 700))
    p.append(text(rsx(0.80), rsy(0.445), "真实轨迹", 9, GRAY[3], 600))

    p.append(rect(408, 430, 300, 76, TEAL[1], TEAL[2], rx=8))
    p.append(text(558, 454, "用一条曲线的前半段拟合", 10.5, TEAL[3], 700, "middle"))
    p.append(text(558, 475, "预测后半段会不会继续下降", 10, BODY, 500, "middle"))
    p.append(text(558, 495, "检验的是：规律能不能跨时间", 9.8, MUTED, 400, "middle"))

    p.append(rect(40, 526, 670, 52, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 549, "两种协议都报告 R² > 0.99；一个测“规模外推”，一个测“训练外推”。", 11, INK, 700, "middle"))
    p.append(text(375, 568, "它们共同说明：RL 曲线在观测范围内是可拟合、可外推的。", 10.2, MUTED, 400, "middle"))

    p.append(footer("示意图：依据论文图 1 与 §3.1–§3.2 重绘；曲线形态为示意。", 594))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 640
    p = [header(
        w, h,
        "效率确实在涨，但边际增益在缩小",
        "k(N) 随模型规模上升，并逐渐逼近拟合出的上限 Kmax",
    )]

    left, right, top, bottom = 66, 438, 118, 420

    def sx(n):
        return left + (math.log10(n) + 0.301) / 3.301 * (right - left)

    def sy(k):
        return bottom - k / 0.145 * (bottom - top)

    p.append(axis_box(left, top, right - left, bottom - top))
    for n in (0.5, 1, 3, 7, 14, 32, 72, 300, 1000):
        x = sx(n)
        p.append(line(x, top, x, bottom, GRID, 1))
        label = f"{n:g}B"
        p.append(text(x, bottom + 17, label, 8.5, MUTED, 400, "middle"))
    for i in range(5):
        k = i * 0.03
        y = sy(k)
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 7, y + 4, f"{k:.2f}", 8.5, MUTED, 400, "end"))
    p.append(text(left - 7, top - 10, "k(N)", 10, MUTED, 400, "end"))
    p.append(text((left + right) / 2, bottom + 36, "模型规模 N（log）", 10, MUTED, 400, "middle"))

    fits = [
        ("Base · 算力", 0.135, 13.1, BLUE[0]),
        ("Base · 数据", 0.135, 11.5, TEAL[0]),
        ("Instruct · 算力", 0.128, 17.3, ORANGE[0]),
        ("Instruct · 数据", 0.133, 17.1, PURPLE[0]),
    ]
    for label, kmax, n0, color in fits:
        pts = []
        n = 0.5
        while n <= 1000:
            k = kmax / (1 + n0 / n)
            pts.append((sx(n), sy(k)))
            n *= 1.06
        p.append(polyline(pts, color, 2.4))
        p.append(line(left, sy(kmax), right, sy(kmax), color, 1, dashed=True))

    for n in (32, 72):
        p.append(line(sx(n), top, sx(n), bottom, GRAY[0], 1, dashed=True))
    p.append(text(sx(32) + 4, top + 16, "32B", 9, GRAY[3], 700))
    p.append(text(sx(72) + 4, top + 32, "72B", 9, GRAY[3], 700))

    # legend inside the plot
    legend = [
        ("Base · 算力", BLUE[0]),
        ("Base · 数据", TEAL[0]),
        ("Instruct · 算力", ORANGE[0]),
        ("Instruct · 数据", PURPLE[0]),
    ]
    for j, (label, color) in enumerate(legend):
        yy = 210 + j * 18
        p.append(line(78, yy, 98, yy, color, 2.4))
        p.append(text(104, yy + 4, label, 8.5, BODY, 500))

    # right: Kmax bars
    p.append(text(560, 116, "拟合出的 Kmax", 12, INK, 700, "middle"))
    bars = [
        ("Qwen Base · C", 0.135, BLUE),
        ("Qwen Base · D", 0.135, TEAL),
        ("Qwen Instr · C", 0.128, ORANGE),
        ("Qwen Instr · D", 0.133, PURPLE),
        ("Llama Instr · C", 0.089, GREEN),
        ("Llama Instr · D", 0.091, YELLOW),
    ]
    x0, y0, bw = 468, 140, 165
    for i, (label, value, color) in enumerate(bars):
        y = y0 + i * 42
        p.append(text(x0, y + 12, label, 9.5, BODY, 500))
        p.append(rect(x0 + 92, y, bw * value / 0.15, 16, color[1], color[2], rx=4))
        p.append(rect(x0 + 92, y, max(2, bw * value / 0.15), 16, color[0], None, rx=4, opacity=0.85))
        p.append(text(x0 + 98 + bw * value / 0.15, y + 12, f"{value:.3f}", 9, color[3], 700))

    p.append(rect(452, 402, 260, 76, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(470, 426, "同一个规律，不同的常数", 10.5, INK, 700))
    p.append(text(470, 447, "Qwen 的 Kmax 约 0.13；Llama 约 0.09。", 9.5, BODY, 500))
    p.append(text(470, 466, "函数形式能迁移，绝对效率不能。", 9.5, MUTED, 400))

    p.append(rect(40, 496, 670, 96, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 524, "“饱和”说的是斜率的天花板，不是性能的天花板", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 549, "k 从 0.5B 到 32B 增长最快；32B 到 72B，Base 只从 0.096 升到 0.114。", 10.5, BODY, 500, "middle"))
    p.append(text(375, 570, "但 loss 仍在下降，只是每翻一倍模型规模，多换来的效率越来越少。", 10.2, MUTED, 400, "middle"))

    p.append(footer("数据：论文表 4 的拟合参数；曲线按 k(N)=Kmax/(1+N0/N) 重算，为示意。", 618))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 620
    p = [header(
        w, h,
        "数据复用：总量比“唯一性”更重要",
        "固定总训练量，改变重复次数 τ；τ≤25 时最终损失几乎不动",
    )]

    p.append(text(52, 108, "A. 实验怎么构造", 12, ORANGE[3], 700))
    rows = [
        ("τ = 1", 1, "每道题只出现 1 次"),
        ("τ = 5", 5, "子集缩小到 1/5，重复 5 遍"),
        ("τ = 25", 25, "子集缩小到 1/25，重复 25 遍"),
        ("τ = 100", 100, "子集缩小到 1/100，重复 100 遍"),
    ]
    x0, y0, total_w = 52, 128, 300
    for i, (label, tau, desc) in enumerate(rows):
        y = y0 + i * 64
        p.append(text(x0, y + 14, label, 11, INK, 700))
        # draw segments
        if tau <= 25:
            seg = total_w / tau
            for j in range(min(tau, 25)):
                p.append(rect(x0, y + 22 + 0, seg - 1.2 if tau > 1 else seg, 18, ORANGE[1], ORANGE[2], rx=2))
                if tau > 1:
                    p.append(rect(x0 + j * seg, y + 22, max(1.2, seg - 1.2), 18, ORANGE[0], None, rx=1, opacity=0.75))
        else:
            p.append(rect(x0, y + 22, total_w, 18, ORANGE[1], ORANGE[2], rx=3))
            p.append(rect(x0, y + 22, total_w, 18, ORANGE[0], None, rx=3, opacity=0.35))
        p.append(text(x0, y + 54, desc, 9.2, MUTED, 400))

    p.append(rect(52, 394, 300, 60, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(202, 418, "所有 run 的 D_total 相同", 10.5, INK, 700, "middle"))
    p.append(text(202, 439, "课程顺序也保持一致；差异只来自 unique 子集大小", 8.8, MUTED, 400, "middle"))

    # right plot
    rx, ry, rw, rh = 420, 128, 290, 270

    def sx(t):
        return rx + (math.log10(t) / 2) * rw

    def sy(v):
        return ry + rh - (v - 0.66) / 0.06 * rh

    p.append(text(rx + rw / 2, 108, "B. 最终 test loss vs τ", 12, ORANGE[3], 700, "middle"))
    p.append(axis_box(rx, ry, rw, rh))
    for t in (1, 5, 25, 50, 100):
        x = sx(t)
        p.append(line(x, ry, x, ry + rh, GRID, 1))
        p.append(text(x, ry + rh + 17, f"{t}", 8.5, MUTED, 400, "middle"))
    for i in range(4):
        v = 0.66 + i * 0.02
        y = sy(v)
        p.append(line(rx, y, rx + rw, y, GRID, 1))
        p.append(text(rx - 6, y + 4, f"{v:.2f}", 8.5, MUTED, 400, "end"))
    p.append(text(rx + rw / 2, ry + rh + 36, "重复次数 τ（log）", 9.5, MUTED, 400, "middle"))

    # green safe band
    p.append(rect(sx(1), ry + 8, sx(25) - sx(1), rh - 16, GREEN[1], GREEN[2], rx=4, opacity=0.55))
    p.append(text((sx(1) + sx(25)) / 2, ry + 26, "无显著退化", 9.5, GREEN[3], 700, "middle"))

    vals = [(1, 0.700), (3, 0.699), (5, 0.701), (10, 0.700), (20, 0.702), (25, 0.703), (50, 0.706), (100, 0.716)]
    pts = [(sx(t), sy(v)) for t, v in vals]
    p.append(polyline(pts[:6], GREEN[0], 3))
    p.append(polyline(pts[5:], RED[0], 3))
    for x, y in pts:
        p.append(dot(x, y, 4, INK if y < sy(0.71) else RED[0]))
    p.append(text(sx(100) - 4, sy(0.716) - 10, "τ=100 过拟合", 9, RED[3], 700, "end"))

    p.append(rect(40, 462, 670, 104, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 490, "结论：数据受限时，重复训练是小成本、高回报的策略", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 515, "决定最终性能的主要是“总优化步数/总数据量”，而不是“每道题是否只见过一次”。", 10.5, BODY, 500, "middle"))
    p.append(text(375, 537, "但 25 不是普适常数；τ=100 已经出现明确的泛化损伤。", 10.2, MUTED, 400, "middle"))
    p.append(text(375, 556, "换任务、换模型、换数据难度分布，阈值都可能移动。", 9.8, MUTED, 400, "middle"))

    p.append(footer("示意图：依据论文 §3.4 与附录 A.4 重绘；曲线数值为定性示意。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 570
    p = [header(
        w, h,
        "别把三件事混为一谈",
        "水平、斜率、斜率的饱和：读 RL scaling 时最容易混淆的三个词",
    )]

    panels = [
        (44, "① 水平", "同样的斜率，不同的截距", "大模型在每一个预算点都更低"),
        (272, "② 效率", "同样的起点，不同的斜率", "斜率越大，同样增量降得越快"),
        (500, "③ 饱和", "斜率趋近上限", "k(N) 逼近 Kmax，但 loss 仍可下降"),
    ]
    for x0, title, sub, note in panels:
        p.append(rect(x0, 100, 206, 330, "#fbfdff", "#e2e8f0", rx=10))
        p.append(text(x0 + 103, 126, title, 13, INK, 700, "middle"))
        p.append(text(x0 + 103, 147, sub, 9.2, MUTED, 400, "middle"))

    # panel 1: parallel lines
    x0 = 60
    p.append(axis_box(x0, 170, 174, 170))
    for offset, color, name in ((0.00, BLUE[0], "大模型"), (0.08, GRAY[0], "小模型")):
        p.append(line(x0 + 14, 318 - offset * 500, x0 + 160, 220 - offset * 500, color, 2.5))
        p.append(text(x0 + 120, 318 - offset * 500 - 6, name, 8.5, color, 600, "end"))
    p.append(text(x0 + 87, 360, "log 资源", 8, MUTED, 400, "middle"))
    p.append(text(x0 + 87, 392, "平行 = 效率相同；高度 = 水平不同", 8.2, BODY, 500, "middle"))

    # panel 2: different slopes, same start
    x0 = 288
    p.append(axis_box(x0, 170, 174, 170))
    p.append(line(x0 + 14, 318, x0 + 160, 218, BLUE[0], 2.5))
    p.append(line(x0 + 14, 318, x0 + 160, 262, GRAY[0], 2.5))
    p.append(text(x0 + 130, 214, "高 k", 8.5, BLUE[3], 700))
    p.append(text(x0 + 130, 258, "低 k", 8.5, GRAY[3], 700))
    p.append(text(x0 + 87, 360, "log 资源", 8, MUTED, 400, "middle"))
    p.append(text(x0 + 87, 392, "同起点、不同斜率 = 效率不同", 8.2, BODY, 500, "middle"))

    # panel 3: k(N) saturation
    x0 = 516
    p.append(axis_box(x0, 170, 174, 170))

    def p3x(t):
        return x0 + 14 + t * 146

    def p3y(k):
        return 330 - k * 900

    pts = [(p3x(i / 60), p3y(0.135 / (1 + 13 / (0.5 * 145 ** (i / 60))))) for i in range(61)]
    p.append(polyline(pts, PURPLE[0], 2.5))
    p.append(line(x0 + 14, p3y(0.135), x0 + 160, p3y(0.135), RED[0], 1, dashed=True))
    p.append(text(x0 + 156, p3y(0.135) - 7, "Kmax", 8.5, RED[3], 700, "end"))
    p.append(text(x0 + 87, 360, "模型规模 N", 8, MUTED, 400, "middle"))
    p.append(text(x0 + 87, 392, "斜率有上限，但 loss 仍能继续降", 8.2, BODY, 500, "middle"))

    p.append(rect(40, 452, 670, 78, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 478, "论文的核心结论要分开读：", 11, INK, 700, "middle"))
    p.append(text(375, 500, "“大模型更高效”说的是斜率；“效率饱和”说的是斜率的天花板；“性能饱和”是另一件事。", 10.2, BODY, 500, "middle"))
    p.append(text(375, 520, "在 0.5B–72B 内，前两件事有数据；第三件事没有被证明。", 9.8, MUTED, 400, "middle"))

    p.append(footer("示意图：三个概念对应论文 §3.1、§5 的不同表述。", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 590
    p = [header(
        w, h,
        "泛化地图：数学内部会迁移，数学外部很难",
        "同一批 RL 模型，在不同基准上的方向并不一致",
    )]

    rows = [
        (BLUE, "同分布数学", "Holdout（500 题）", "↑", "稳定下降", "训练分布的留出集，是论文的主指标"),
        (GREEN, "其他数学", "GSM8K · MATH-500 · AMC2023 · AIME2024", "↑", "同域迁移", "不同难度上都变好，但幅度随基准变化"),
        (ORANGE, "代码 / STEM", "HumanEval · SuperGPQA", "→", "有限或持平", "论文的判断：数学 RL 没有带来明显的跨域增益"),
        (RED, "逻辑", "Zebra Puzzle", "↓", "出现负迁移", "14B 等较大模型在训练后反而变差"),
    ]

    for i, (color, title, benchmarks, arrow, verdict, note) in enumerate(rows):
        y = 102 + i * 102
        p.append(rect(40, y, 670, 86, color[1], color[2], rx=10))
        p.append(rect(40, y, 6, 86, color[0], None, rx=3))
        p.append(text(62, y + 28, title, 13, color[3], 700))
        p.append(text(62, y + 50, benchmarks, 9.8, BODY, 500))
        p.append(text(62, y + 70, note, 9.2, MUTED, 400))
        p.append(text(590, y + 52, arrow, 30, color[0], 700, "middle"))
        p.append(text(668, y + 34, verdict, 11, color[3], 700, "end"))

    p.append(rect(40, 516, 670, 48, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 538, "结论：数学 RL 是“专科训练”，不是“通用推理开关”。", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 556, "如果目标是多域能力，需要在数据里显式加入多域任务，而不能指望数学题自动带出来。", 9.6, MUTED, 400, "middle"))

    p.append(footer("依据：论文 §3.5 与附录 B.1；箭头表示论文报告的总体方向。", 574))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 620
    p = [header(
        w, h,
        "附录里的第二套模型：把损失拆开",
        "L∞ + G(N) + λ(N)·P(N,D)：地板、容量差距、可学习容量",
    )]

    # left: two bars
    p.append(text(176, 108, "同一模型，不同数据量", 11.5, INK, 700, "middle"))
    bars = [
        (70, 0.62, "数据少"),
        (150, 0.40, "数据多"),
    ]
    base_y = 400
    for x, learn, label in bars:
        total_h = 230
        # L_inf floor 60
        floor_h = 60
        gap_h = 50
        learn_h = learn * 220
        p.append(rect(x, base_y - floor_h, 86, floor_h, GRAY[1], GRAY[2], rx=3))
        p.append(rect(x, base_y - floor_h - gap_h, 86, gap_h, ORANGE[1], ORANGE[2], rx=3))
        p.append(rect(x, base_y - floor_h - gap_h - learn_h, 86, learn_h, BLUE[1], BLUE[2], rx=3))
        p.append(text(x + 43, base_y - floor_h / 2 + 4, "L∞", 9, GRAY[3], 700, "middle"))
        p.append(text(x + 43, base_y - floor_h - gap_h / 2 + 4, "G(N)", 9, ORANGE[3], 700, "middle"))
        if learn_h > 22:
            p.append(text(x + 43, base_y - floor_h - gap_h - learn_h / 2 + 4, "λ(N)·P", 9, BLUE[3], 700, "middle"))
        p.append(text(x + 43, base_y + 20, label, 10, MUTED, 500, "middle"))

    p.append(text(153, 455, "数据增多，压缩的是可学习部分；", 9.6, BODY, 500, "middle"))
    p.append(text(153, 473, "地板和容量差距不会消失。", 9.6, BODY, 500, "middle"))

    # right: equations
    p.append(rect(300, 104, 410, 210, BLUE[1], BLUE[2], rx=10))
    p.append(text(320, 132, "分解式", 12, BLUE[3], 700))
    p.append(text(320, 160, "L(N,D) = L∞ + (N0/N)^α", 13, INK, 700))
    p.append(text(320, 186, "        + λ(N) / (1 + (D/D0(N))^β)", 13, INK, 700))
    p.append(text(320, 216, "L∞：不可约损失（任务噪声）", 9.8, BODY, 500))
    p.append(text(320, 236, "G(N)：有限容量造成的地板", 9.8, BODY, 500))
    p.append(text(320, 256, "λ(N)：后训练可学习的最大空间", 9.8, BODY, 500))
    p.append(text(320, 276, "P(N,D)：数据 D 下实现了多少", 9.8, BODY, 500))
    p.append(text(320, 298, "0 ≤ P ≤ 1；拟合常用 logistic", 9.2, MUTED, 400))

    p.append(rect(300, 332, 410, 120, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(320, 358, "和主公式怎么接上？", 11, INK, 700))
    p.append(text(320, 382, "有效斜率 k(N,D) = −∂log L / ∂log D", 10.5, BODY, 500))
    p.append(text(320, 404, "k_max(N) = Kmax / (1 + S(N))", 10.5, PURPLE[3], 700))
    p.append(text(320, 426, "Kmax = β/2；S(N) 由 L∞、G(N)、λ(N) 共同决定", 9.4, MUTED, 400))
    p.append(text(320, 444, "主文的 k(N) 是这个有效斜率的一阶近似。", 9.4, BODY, 500))

    p.append(rect(40, 490, 670, 74, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 516, "为什么放在附录：λ(N)、D0(N) 与预训练错配还没有被完整建模", 11, ORANGE[3], 700, "middle"))
    p.append(text(375, 538, "它拟合前 30% 步数时 R²≈0.995；但它更像一张“下一步研究的地图”，不是主结论。", 10, BODY, 500, "middle"))
    p.append(text(375, 556, "读法：主公式负责可预测性，分解模型负责解释性。", 9.8, MUTED, 400, "middle"))

    p.append(footer("依据：论文附录 D；柱状图为示意，不按真实比例。", 602))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 640
    p = [header(
        w, h,
        "把论文变成一张工程检查表",
        "按箭头顺序：先固定口径，再谈外推；先看曲线，再看单点",
    )]

    # Snake order: 01→02→03→04→05→06→07→08
    steps = [
        ("01", "固定模型、数据、奖励", "换一个变量，其他保持不动", BLUE, 0, 0),
        ("02", "定义 holdout 与 L", "L = 1 − PassRate；500 题同分布留出", TEAL, 1, 0),
        ("03", "记录真实 token", "FLOPs = 6NT；把生成长度算进去", GREEN, 1, 1),
        ("04", "画 log-log 曲线", "先看是不是直线，再拟合", ORANGE, 0, 1),
        ("05", "检查 k(N) 饱和", "看 32B 之后边际增益", PURPLE, 0, 2),
        ("06", "选资源轴", "C、D、τ，一次只动一个", RED, 1, 2),
        ("07", "做数据复用阶梯", "τ = 1, 5, 25, 50, 100", BLUE, 1, 3),
        ("08", "做外推与 OOD 验证", "留最大模型/后段训练做检验", TEAL, 0, 3),
    ]

    coords = {}
    for num, title, note, color, col, row in steps:
        x = 40 + col * 340
        y = 104 + row * 118
        coords[num] = (x, y)
        p.append(rect(x, y, 320, 96, color[1], color[2], rx=10))
        p.append(rect(x, y, 6, 96, color[0], None, rx=3))
        p.append(text(x + 22, y + 30, num, 18, color[3], 700))
        p.append(text(x + 58, y + 27, title, 12, INK, 700))
        p.append(text(x + 58, y + 48, note, 9.2, BODY, 500))
        if num == "08":
            p.append(text(x + 22, y + 76, "✓", 12, color[0], 700))

    # arrows between consecutive steps
    order = [s[0] for s in steps]
    for a, b in zip(order, order[1:]):
        xa, ya = coords[a]
        xb, yb = coords[b]
        if ya == yb:
            if xb > xa:  # left → right
                p.append(line(xa + 326, ya + 48, xb - 4, yb + 48, GRAY[0], 1.8, marker="arrow"))
            else:  # right → left
                p.append(line(xa - 6, ya + 48, xb + 324, yb + 48, GRAY[0], 1.8, marker="arrow"))
        else:  # top → bottom
            p.append(line(xa + 160, ya + 100, xb + 160, yb - 4, GRAY[0], 1.8, marker="arrow"))

    p.append(rect(40, 584, 670, 36, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 607, "最后一问：你比较的是某个预算点的分数，还是整条曲线的形状？", 10.5, INK, 700, "middle"))

    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figs = {
        "fig01-three-regimes": fig01,
        "fig02-loglinear-law": fig02,
        "fig03-two-protocols": fig03,
        "fig04-efficiency-saturation": fig04,
        "fig05-data-reuse": fig05,
        "fig06-three-concepts": fig06,
        "fig07-generalization-map": fig07,
        "fig08-loss-decomposition": fig08,
        "fig09-checklist": fig09,
    }
    for name, fn in figs.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
