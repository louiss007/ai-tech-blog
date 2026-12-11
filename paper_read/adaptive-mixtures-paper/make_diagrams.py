#!/usr/bin/env python3
"""Generate the six diagrams for the Adaptive Mixtures article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import math
import random
from pathlib import Path

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE / "images"
FONT = "'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"
MONO = "'SFMono-Regular',Consolas,Menlo,monospace"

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


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start",
         family=FONT):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-family="{family}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{esc(value)}</text>'
    )


def mono(x, y, value, size=9.5, color=BODY, weight=400, anchor="start"):
    return text(x, y, value, size, color, weight, anchor, MONO)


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


def path(d, fill="none", stroke=None, width=2, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{stroke_attr}{dash}/>'


def header(width, height, title, subtitle):
    markers = ""
    for name, color in (
        ("arrow", LINE),
        ("arrow-blue", BLUE[0]),
        ("arrow-teal", TEAL[0]),
        ("arrow-orange", ORANGE[0]),
        ("arrow-purple", PURPLE[0]),
        ("arrow-red", RED[0]),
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
    {text(width / 2, 38, title, 23, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=9.5):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def dot(x, y, color, r=4):
    return circle(x, y, r, color)


# ---------------------------------------------------------------- figures
def fig01_architecture():
    """Expert/gating architecture, redrawn from the paper's Figure 1."""
    w, h = 750, 500
    p = [header(w, h, "混合专家：门控决定谁负责，专家输出完整预测",
                "图 1 的结构；p_j = softmax(r_j)，选择器按 p_j 随机选一个专家")]

    # selector
    p.append(rect(245, 96, 260, 54, BLUE[1], BLUE[2], 10))
    p.append(text(375, 118, "随机 n 选一选择器", 11.5, BLUE[3], 700, "middle"))
    p.append(text(375, 137, "stochastic one-out-of-n", 8.5, MUTED, 400, "middle"))
    p.append(line(375, 96, 375, 78, LINE, 1.6, marker="arrow"))
    p.append(text(390, 86, "输出 o_j", 9, INK, 700))

    # experts
    experts = [(30, 210), (180, 210), (330, 210), (480, 210)]
    for i, (x, y) in enumerate(experts):
        p.append(rect(x, y, 125, 62, "#f8fafc", GRAY[2], 9))
        p.append(text(x + 62.5, y + 25, f"专家 {i + 1}", 10.5, INK, 700, "middle"))
        p.append(text(x + 62.5, y + 45, f"o_{i + 1}", 9, BLUE[3], 600, "middle"))

    # gate
    p.append(rect(630, 210, 100, 62, ORANGE[1], ORANGE[2], 9))
    p.append(text(680, 235, "门控网络", 10.5, ORANGE[3], 700, "middle"))
    p.append(text(680, 255, "p_j = softmax", 8.5, ORANGE[3], 600, "middle"))

    # input bus
    p.append(rect(325, 400, 100, 32, BLUE[1], BLUE[2], 16))
    p.append(text(375, 421, "输入 x", 10, BLUE[3], 700, "middle"))
    p.append(line(375, 400, 375, 360, LINE, 1.6))
    p.append(line(92.5, 360, 680, 360, LINE, 1.6))
    for x in (92.5, 242.5, 392.5, 542.5, 680):
        p.append(line(x, 360, x, 272, LINE, 1.4, marker="arrow"))
    p.append(text(390, 380, "同一输入", 8.5, MUTED, 400))

    # expert outputs to selector
    p.append(line(92.5, 210, 268, 150, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(line(242.5, 210, 330, 150, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(line(392.5, 210, 420, 150, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(line(542.5, 210, 482, 150, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(text(300, 192, "o_i", 8.5, BLUE[3], 600))

    # gate probabilities to selector
    p.append(polyline("680,210 680,123 505,123", ORANGE[0], 1.5, marker="arrow-orange"))
    p.append(text(610, 114, "p_1 … p_n", 8.5, ORANGE[3], 600))

    # notes
    p.append(rect(30, 432, 330, 38, BLUE[1], BLUE[2], 8))
    p.append(text(45, 456, "训练：最小化 1.3 的负对数似然", 9, BLUE[3], 600))
    p.append(rect(390, 432, 330, 38, GRAY[1], GRAY[2], 8))
    p.append(text(405, 456, "每个专家输出完整向量，不是残差", 9, BODY, 600))

    p.append(footer("选择器是生成故事；1991 年的模型训练和测试都要算所有专家", 488))
    return "".join(p)


def fig02_error_functions():
    """Gradient weights: eq 1.4 vs eq 1.5."""
    w, h = 750, 440
    p = [header(w, h, "两种梯度权重：平均用力 vs 赢家先动",
                "相同门控比例 p_i = 0.25，四个专家误差为 1.2、2.0、3.0、4.0")]

    base, top = 300, 150
    scale = (base - top)  # value 1.0

    def sy(value: float) -> float:
        return base - value * scale

    # left panel
    p.append(rect(24, 92, 330, 250, "#f8fafc", GRAY[2], 10))
    p.append(text(40, 116, "1.4：按 p_i 加权", 10.5, BLUE[3], 700))
    p.append(text(40, 134, "每个专家权重相同", 8.5, MUTED, 400))
    for i, x in enumerate((60, 130, 200, 270)):
        p.append(rect(x, sy(0.25), 46, base - sy(0.25), BLUE[0], rx=4))
        p.append(text(x + 23, sy(0.25) - 6, "0.25", 8.5, BLUE[3], 600, "middle"))
        p.append(text(x + 23, base + 16, f"E{i + 1}", 8, MUTED, 600, "middle"))
    p.append(line(48, base, 318, base, GRAY[0], 1.2))
    p.append(text(40, 330, "误差最小的专家，梯度也最小", 8.5, BODY, 600))

    # right panel
    p.append(rect(396, 92, 330, 250, "#f8fafc", GRAY[2], 10))
    p.append(text(412, 116, "1.5：按相对拟合加权", 10.5, ORANGE[3], 700))
    p.append(text(412, 134, "权重是后验责任", 8.5, MUTED, 400))
    weights = [0.77, 0.21, 0.02, 0.00]
    for i, (x, value) in enumerate(zip((432, 502, 572, 642), weights)):
        bar_h = max(2, value * scale)
        p.append(rect(x, base - bar_h, 46, bar_h, ORANGE[0], rx=4))
        label = f"{value:.2f}"
        p.append(text(x + 23, base - bar_h - 6, label, 8.5, ORANGE[3], 600, "middle"))
        p.append(text(x + 23, base + 16, f"E{i + 1}", 8, MUTED, 600, "middle"))
    p.append(line(420, base, 690, base, GRAY[0], 1.2))
    p.append(text(412, 330, "拟合最好的专家先被调整", 8.5, BODY, 600))

    # y axis
    p.append(line(28, base, 28, top, GRAY[0], 1.2))
    for tick in (0.0, 0.5, 1.0):
        y = sy(tick)
        p.append(line(22, y, 28, y, GRAY[0], 1.2))
        p.append(text(18, y + 3, f"{tick:.1f}", 7.5, MUTED, 400, "end"))

    p.append(text(375, 366, "两组柱子共用同一纵轴；1.4 是四条 0.25，1.5 把权重压到少数专家",
                  8.5, BODY, 600, "middle"))
    p.append(footer("1.5 的权重是软竞争，不是硬 winner-take-all；误差差距越大，责任越锐化", 424))
    return "".join(p)


def _gaussian_points(mu, sigma, height, baseline, x0, x1, step=4):
    points = []
    x = x0
    while x <= x1:
        y = baseline - height * math.exp(-((x - mu) ** 2) / (2 * sigma ** 2))
        points.append(f"{x:.1f},{y:.1f}")
        x += step
    return " ".join(points)


def fig03_probabilistic():
    """Static competitive learning -> input-dependent mixture of experts."""
    w, h = 750, 490
    p = [header(w, h, "从竞争学习到混合专家：均值与比例都随输入变化",
                "静态版本：μ_i 是权重，p_i 是常数；混合专家：o_i(x) 与 p_i(x) 都由输入决定")]

    # left: static mixture
    p.append(rect(24, 92, 330, 300, "#f8fafc", GRAY[2], 10))
    p.append(text(40, 118, "静态竞争学习", 11, BLUE[3], 700))
    p.append(text(40, 136, "隐单元权重 = 高斯均值", 8.5, MUTED, 400))

    baseline = 250
    for mu, sigma, height, color, label in (
        (100, 27, 82, BLUE, "μ1"),
        (185, 27, 58, TEAL, "μ2"),
        (270, 27, 40, ORANGE, "μ3"),
    ):
        p.append(polyline(
            _gaussian_points(mu, sigma, height, baseline, 45, 325),
            color[0], 2.2,
        ))
        p.append(line(mu, baseline + 4, mu, baseline + 12, color[0], 1.4))
        p.append(text(mu, baseline + 26, label, 8.5, color[3], 600, "middle"))
    p.append(line(45, baseline, 325, baseline, GRAY[0], 1.4))
    p.append(text(40, 298, "p1 = 0.5, p2 = 0.3, p3 = 0.2", 9, BODY, 600))
    p.append(mono(40, 326, "log P = log Σ_i p_i k exp(-1/2||μ_i-o||²)", 8.5, BLUE[3], 600))
    p.append(text(40, 350, "均值是权重，和输入无关；比例是常数", 8.5, MUTED, 400))

    # right: input-dependent mixture
    p.append(rect(396, 92, 330, 300, "#f8fafc", GRAY[2], 10))
    p.append(text(412, 118, "混合专家", 11, ORANGE[3], 700))
    p.append(text(412, 136, "专家输出均值，门控输出比例", 8.5, MUTED, 400))

    p.append(rect(412, 186, 52, 28, BLUE[1], BLUE[2], 14))
    p.append(text(438, 205, "x", 9.5, BLUE[3], 700, "middle"))
    for i, y in enumerate((156, 196, 236)):
        p.append(rect(500, y, 96, 30, "#ffffff", GRAY[2], 7))
        p.append(text(548, y + 20, f"专家 {i + 1}", 8.5, INK, 600, "middle"))
        p.append(line(464, 200, 500, y + 15, GRAY[0], 1.1, marker="arrow-gray"))
    p.append(rect(500, 286, 96, 30, ORANGE[1], ORANGE[2], 7))
    p.append(text(548, 306, "门控", 8.5, ORANGE[3], 700, "middle"))
    p.append(line(464, 200, 500, 301, ORANGE[0], 1.1, marker="arrow-orange"))

    p.append(rect(628, 186, 76, 58, BLUE[1], BLUE[2], 8))
    p.append(text(666, 208, "Σ p_i o_i", 9, BLUE[3], 700, "middle"))
    p.append(text(666, 226, "混合输出", 8, MUTED, 400, "middle"))
    for y in (171, 211, 251):
        p.append(line(596, y, 628, 211, BLUE[0], 1.1, marker="arrow-blue"))
    p.append(line(596, 301, 640, 244, ORANGE[0], 1.1, marker="arrow-orange"))

    p.append(mono(412, 340, "o_i = Expert_i(x)", 8.5, BLUE[3], 600))
    p.append(mono(412, 358, "p_i = softmax_i(Gate(x))", 8.5, ORANGE[3], 600))
    p.append(text(412, 380, "均值与比例都随输入变化", 8, MUTED, 400))

    p.append(footer("把每个隐单元换成一个专家网络，再把常数比例换成门控，就得到 1.3", 468))
    return "".join(p)


def fig04_vowel_data():
    """Schematic vowel scatter with expert and gate decision lines."""
    w, h = 750, 490
    p = [header(w, h, "四类元音：两对重叠的簇，两种子任务",
                "按论文图 2 的结构重绘；点云为示意，不是原始数据")]

    x0, x1 = 80, 520
    y0, y1 = 380, 100
    f1_max, f2_max = 1.5, 4.0

    def sx(value: float) -> float:
        return x0 + value / f1_max * (x1 - x0)

    def sy(value: float) -> float:
        return y0 - value / f2_max * (y0 - y1)

    # grid and axes
    for tick in (0.0, 0.3, 0.6, 0.9, 1.2, 1.5):
        x = sx(tick)
        p.append(line(x, y0, x, y1, GRID, 1))
        p.append(text(x, y0 + 18, f"{tick:.1f}", 7.5, MUTED, 400, "middle"))
    for tick in (0.0, 0.8, 1.6, 2.4, 3.2, 4.0):
        y = sy(tick)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 10, y + 3, f"{tick:.1f}", 7.5, MUTED, 400, "end"))
    p.append(line(x0, y0, x1, y0, GRAY[0], 1.4))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.4))
    p.append(text(x1 + 8, y0 + 4, "F1", 9, INK, 700))
    p.append(text(x0 - 34, y1 - 4, "F2", 9, INK, 700))

    rng = random.Random(7)

    def scatter(cx, cy, sdx, sdy, n, color, filled=True):
        for _ in range(n):
            x = min(1.45, max(0.05, rng.gauss(cx, sdx)))
            y = min(3.8, max(0.2, rng.gauss(cy, sdy)))
            if filled:
                p.append(circle(sx(x), sy(y), 2.6, color))
            else:
                p.append(circle(sx(x), sy(y), 2.6, "#ffffff", color, 1.4))

    scatter(0.28, 3.00, 0.055, 0.17, 30, BLUE[0], True)
    scatter(0.41, 2.42, 0.060, 0.15, 30, BLUE[0], False)
    scatter(0.72, 1.02, 0.070, 0.12, 30, ORANGE[0], True)
    scatter(0.85, 1.28, 0.070, 0.12, 30, ORANGE[0], False)

    # expert decision lines
    p.append(line(sx(0.15), sy(2.72), sx(0.57), sy(2.60), PURPLE[0], 2.0))
    p.append(text(sx(0.50), sy(2.80), "Net 1", 8.5, PURPLE[3], 700))
    p.append(line(sx(0.52), sy(1.43), sx(0.72), sy(0.92), PURPLE[0], 2.0))
    p.append(text(sx(0.53), sy(1.52), "Net 2", 8.5, PURPLE[3], 700))
    p.append(line(sx(0.74), sy(0.98), sx(0.98), sy(1.46), PURPLE[0], 2.0))
    p.append(text(sx(0.86), sy(0.86), "Net 0", 8.5, PURPLE[3], 700))

    # gate line
    p.append(line(sx(0.72), sy(0.72), sx(0.72), sy(1.68), RED[0], 1.8, True))
    p.append(text(sx(0.73), sy(1.78), "Gate 0:2", 8.5, RED[3], 700))
    p.append(text(sx(0.52), sy(1.64), "p2 > p0", 7.5, RED[3], 600, "middle"))
    p.append(text(sx(0.79), sy(1.64), "p0 > p2", 7.5, RED[3], 600, "middle"))

    # legend
    lx = 558
    p.append(text(lx, 116, "图例", 9.5, INK, 700))
    legend = [
        ("[i]", BLUE[0], True),
        ("[I]", BLUE[0], False),
        ("[a]", ORANGE[0], True),
        ("[ʌ]", ORANGE[0], False),
    ]
    for i, (label, color, filled) in enumerate(legend):
        y = 140 + i * 24
        if filled:
            p.append(circle(lx + 7, y, 4, color))
        else:
            p.append(circle(lx + 7, y, 4, "#ffffff", color, 1.6))
        p.append(text(lx + 18, y + 4, label, 8.5, BODY, 600))
    p.append(line(lx, 240, lx + 22, 240, PURPLE[0], 2.0))
    p.append(text(lx + 30, 244, "专家决策线", 8, BODY, 500))
    p.append(line(lx, 266, lx + 22, 266, RED[0], 1.8, True))
    p.append(text(lx + 30, 270, "门控决策线", 8, BODY, 500))
    p.append(text(lx, 306, "门控决定 [a]/[ʌ]", 8, MUTED, 500))
    p.append(text(lx, 324, "区域交给专家 2", 8, MUTED, 500))
    p.append(text(lx, 342, "还是专家 0", 8, MUTED, 500))

    p.append(text(x0, 426, "Net 1 分开 [i]/[I]；Net 2 与 Net 0 各画一段，拼出 [a]/[ʌ] 的分段线性边界",
                  8.5, BODY, 600))
    p.append(footer("两对簇之间有间隔，簇内有重叠：这正是模块化系统可以分工的结构", 470))
    return "".join(p)


def fig06_trajectories():
    """Schematic decision-line trajectories during training."""
    w, h = 750, 490
    p = [header(w, h, "训练轨迹：从平均解 X 出发，对称破缺后分叉",
                "8 专家模拟中只画 5 条；轨迹是决策线与过原点法线的交点，一个 epoch 一个点")]

    x0, x1 = 80, 520
    y0, y1 = 380, 100
    f1_max, f2_max = 1.5, 4.0

    def sx(value: float) -> float:
        return x0 + value / f1_max * (x1 - x0)

    def sy(value: float) -> float:
        return y0 - value / f2_max * (y0 - y1)

    for tick in (0.0, 0.3, 0.6, 0.9, 1.2, 1.5):
        x = sx(tick)
        p.append(line(x, y0, x, y1, GRID, 1))
        p.append(text(x, y0 + 18, f"{tick:.1f}", 7.5, MUTED, 400, "middle"))
    for tick in (0.0, 0.8, 1.6, 2.4, 3.2, 4.0):
        y = sy(tick)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 10, y + 3, f"{tick:.1f}", 7.5, MUTED, 400, "end"))
    p.append(line(x0, y0, x1, y0, GRAY[0], 1.4))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.4))
    p.append(text(x1 + 8, y0 + 4, "F1", 9, INK, 700))
    p.append(text(x0 - 34, y1 - 4, "F2", 9, INK, 700))

    X = (0.55, 1.80)
    T0 = (0.30, 2.80)
    T1 = (0.80, 1.10)

    def path_points(start, end, bend, n=7):
        pts = []
        for k in range(n):
            t = k / (n - 1)
            x = start[0] + (end[0] - start[0]) * t + bend[0] * math.sin(math.pi * t)
            y = start[1] + (end[1] - start[1]) * t + bend[1] * math.sin(math.pi * t)
            pts.append((sx(x), sy(y)))
        return pts

    def draw_path(pts, color):
        p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), color, 1.8))
        for x, y in pts:
            p.append(circle(x, y, 2.4, color))

    # expert 5: X -> T0
    draw_path(path_points(X, T0, (-0.03, -0.02)), BLUE[0])
    # experts 4 and 6: X -> T1, then split
    p4 = path_points(X, T1, (0.02, 0.03), 6)
    draw_path(p4, ORANGE[0])
    draw_path(p4[:-1] + path_points(T1, (0.70, 0.92), (0.02, -0.02), 3),
              ORANGE[0])
    draw_path(p4[:-1] + path_points(T1, (0.92, 1.32), (0.02, 0.02), 3),
              TEAL[0])
    # two experts that stay near the average solution
    draw_path(path_points(X, (0.47, 1.68), (-0.02, 0.0), 5), GRAY[0])
    draw_path(path_points(X, (0.63, 1.52), (0.02, 0.0), 5), GRAY[0])

    # key points
    for (x, y), label, color in (
        (X, "X：一个专家学全部四类", INK),
        (T0, "T0：[i] vs [I]", BLUE[3]),
        (T1, "T1：[a] vs [ʌ]", ORANGE[3]),
    ):
        p.append(circle(sx(x), sy(y), 5, "#ffffff", color, 2))
    p.append(text(sx(0.63), sy(1.95), "X：一个专家学全部四类", 8.5, INK, 700))
    p.append(text(sx(0.35), sy(2.96), "T0：[i] vs [I]", 8.5, BLUE[3], 700))
    p.append(text(sx(0.83), sy(0.84), "T1：[a] vs [ʌ]", 8.5, ORANGE[3], 700))

    # legend
    lx, ly = 552, 132
    p.append(text(lx, ly, "轨迹", 9.5, INK, 700))
    legend = [
        ("专家 5：去 T0", BLUE[0]),
        ("专家 4：去 T1，再分", ORANGE[0]),
        ("专家 6：去 T1，再分", TEAL[0]),
        ("专家 0 / 2：留在附近", GRAY[0]),
    ]
    for i, (label, color) in enumerate(legend):
        y = ly + 22 + i * 26
        p.append(line(lx, y, lx + 22, y, color, 2.0))
        p.append(circle(lx + 11, y, 2.4, color))
        p.append(text(lx + 30, y + 4, label, 8, BODY, 500))

    p.append(rect(40, 400, 680, 34, "#f8fafc", GRAY[2], 7))
    p.append(text(56, 422, "阶段 1：门控均匀，所有专家朝 X 走；阶段 2：对称破缺，分叉；阶段 3：4 和 6 再分开",
                  8.5, BODY, 600))

    p.append(footer("示意图；论文图 3 的坐标是决策线与法线的交点，不是原始权重", 474))
    return "".join(p)


def fig05_results():
    """Epochs to criterion, from Table 1."""
    w, h = 750, 440
    p = [header(w, h, "收敛速度：混合模型约为 BP 的一半",
                "达到训练集平均平方误差 0.08 所需 epoch；误差棒为 25 次模拟的 SD")]

    x0, x1 = 170, 640
    max_epoch = 2600

    def sx(value: float) -> float:
        return x0 + value / max_epoch * (x1 - x0)

    rows = [
        ("4 专家", 1124, 23, BLUE),
        ("8 专家", 1083, 12, BLUE),
        ("BP 6 隐", 2209, 83, ORANGE),
        ("BP 12 隐", 2435, 124, ORANGE),
    ]

    for tick in (0, 500, 1000, 1500, 2000, 2500):
        x = sx(tick)
        p.append(line(x, 110, x, 320, GRID, 1))
        p.append(text(x, 340, str(tick), 7.5, MUTED, 400, "middle"))

    for i, (label, value, sd, color) in enumerate(rows):
        y = 130 + i * 48
        p.append(text(x0 - 12, y + 16, label, 9.5, BODY, 600, "end"))
        p.append(rect(x0, y, sx(value) - x0, 26, color[0], rx=4))
        p.append(line(sx(value - sd), y + 13, sx(value + sd), y + 13,
                      "#ffffff", 2.0))
        p.append(line(sx(value - sd), y + 6, sx(value - sd), y + 20,
                      "#ffffff", 1.6))
        p.append(line(sx(value + sd), y + 6, sx(value + sd), y + 20,
                      "#ffffff", 1.6))
        p.append(text(sx(value) + 8, y + 17, f"{value} ± {sd}", 8.5, color[3], 700))

    p.append(text(190, 118, "1124 / 2209 ≈ 0.51", 8.5, BLUE[3], 700))
    p.append(text(360, 118, "1083 / 2435 ≈ 0.44", 8.5, BLUE[3], 700))

    p.append(rect(40, 362, 670, 40, "#f8fafc", GRAY[2], 8))
    p.append(text(56, 380, "四种系统训练/测试正确率均为 88% / 90%；差异在收敛速度，不在最终精度",
                  8.5, BODY, 600))
    p.append(text(56, 396, "混合模型每个 epoch 要算所有专家；epoch 数少不等于 wall-clock 少",
                  8, MUTED, 400))

    p.append(footer("表 1 的四种系统：4/8 个线性专家 vs 单隐层 6/12 个隐单元的 BP", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-architecture": fig01_architecture,
        "fig02-error-functions": fig02_error_functions,
        "fig03-probabilistic": fig03_probabilistic,
        "fig04-vowel-data": fig04_vowel_data,
        "fig05-results": fig05_results,
        "fig06-trajectories": fig06_trajectories,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
