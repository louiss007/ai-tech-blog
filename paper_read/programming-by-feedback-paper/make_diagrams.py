#!/usr/bin/env python3
"""Generate the ten diagrams for the Programming by Feedback article.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#14532d")


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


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


def circle(cx, cy, r, fill, stroke=None, width=2, dashed=False):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}{dash}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def path(d, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" '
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
        ("arrow-gray", GRAY[0]),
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
    {text(width / 2, 69, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=9):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10):
    return circle(x, y - 4, 2.4, color) + text(x + 9, y, value, size, BODY)


def box(x, y, w, h, title, sub, color, title_size=13, sub_size=9.5):
    return (
        rect(x, y, w, h, "#ffffff", color[2], 10)
        + rect(x, y, 5, h, color[0], None, 2)
        + text(x + 18, y + 31, title, title_size, color[3], 700)
        + text(x + 18, y + 54, sub, sub_size, BODY)
    )


def frame(x, y, w, h, xmax, ymax, xticks, yticks, xlabel, ylabel, ymin=0):
    p = [rect(x, y, w, h, "#ffffff", GRID, 4)]
    for yt in yticks:
        yy = y + h - (yt - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 7, yy + 3.5, str(yt), 8.5, MUTED, 400, "end"))
    for xt in xticks:
        xx = x + xt / xmax * w
        p.append(line(xx, y, xx, y + h, GRID, 1))
        p.append(text(xx, y + h + 15, str(xt), 8.5, MUTED, 400, "middle"))
    p.append(line(x, y, x, y + h, LINE, 1.4))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    p.append(text(x + w / 2, y + h + 34, xlabel, 9.5, MUTED, 500, "middle"))
    p.append(
        f'<text x="{x - 34}" y="{y + h / 2}" font-size="9.5" fill="{MUTED}" '
        f'font-weight="500" text-anchor="middle" transform="rotate(-90 {x - 34} {y + h / 2})">{esc(ylabel)}</text>'
    )
    return "".join(p)


def signed_frame(x, y, w, h, xmin, xmax, ymin, ymax, xticks, yticks, xlabel, ylabel):
    """Frame for plots whose x-axis runs from xmin to xmax (which may be negative)."""
    p = [rect(x, y, w, h, "#ffffff", GRID, 4)]
    for yt in yticks:
        yy = y + h - (yt - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 7, yy + 3.5, f"{yt:g}", 8.5, MUTED, 400, "end"))
    for xt in xticks:
        xx = x + (xt - xmin) / (xmax - xmin) * w
        p.append(line(xx, y, xx, y + h, GRID, 1))
        p.append(text(xx, y + h + 15, f"{xt:g}", 8.5, MUTED, 400, "middle"))
    p.append(line(x, y, x, y + h, LINE, 1.4))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    p.append(text(x + w / 2, y + h + 34, xlabel, 9.5, MUTED, 500, "middle"))
    p.append(
        f'<text x="{x - 34}" y="{y + h / 2}" font-size="9.5" fill="{MUTED}" '
        f'font-weight="500" text-anchor="middle" transform="rotate(-90 {x - 34} {y + h / 2})">{esc(ylabel)}</text>'
    )
    return "".join(p)


def curve(pts, x, y, w, h, xmax, ymax, color, width=2.4, dashed=False, ymin=0):
    mapped = " ".join(
        f"{x + dx / xmax * w:.1f},{y + h - (dy - ymin) / (ymax - ymin) * h:.1f}"
        for dx, dy in pts
    )
    return polyline(mapped, color, width, dashed)


# ---------------------------------------------------------------- figures
def fig01_ilo_gap():
    w, h = 750, 470
    p = [header(
        w, h,
        "交互式优化的两头都难",
        "起点：建议都很差；终点：差异太小；用户在两段都容易失去一致性",
    )]
    # top loop
    stages = [
        (70, "主动计算机", "提出候选 x", BLUE),
        (235, "演示", "y = Φ(x)", TEAL),
        (400, "用户", "比较两个 y", ORANGE),
        (565, "更新", "学效用 / 选下一个", PURPLE),
    ]
    for x, title, sub, color in stages:
        p.append(rect(x, 105, 120, 70, color[1], color[2], 10))
        p.append(text(x + 60, 133, title, 11.5, color[3], 700, "middle"))
        p.append(text(x + 60, 155, sub, 8.3, BODY, 400, "middle"))
    for x in (190, 355, 520):
        p.append(line(x, 140, x + 42, 140, LINE, 2, marker="arrow"))
    p.append(line(625, 175, 625, 205, LINE, 2))
    p.append(line(625, 205, 130, 205, LINE, 2))
    p.append(line(130, 205, 130, 178, LINE, 2, marker="arrow"))

    # two failure phases
    p.append(rect(55, 235, 310, 150, RED[1], RED[2], 12))
    p.append(text(210, 263, "起点：bootstrapping", 12.5, RED[3], 700, "middle"))
    p.append(text(210, 289, "候选都很差，用户觉得“都一样”", 9.5, BODY, 400, "middle"))
    p.append(text(210, 311, "排序没有信息量；用户容易放弃", 9.5, BODY, 400, "middle"))
    p.append(text(210, 339, "主动计算机如果此时悲观，", 9.5, BODY, 400, "middle"))
    p.append(text(210, 359, "会继续问出没区分度的问题", 9.5, RED[3], 600, "middle"))

    p.append(rect(385, 235, 310, 150, ORANGE[1], ORANGE[2], 12))
    p.append(text(540, 263, "终点：ending", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(540, 289, "候选都很接近，差异很小", 9.5, BODY, 400, "middle"))
    p.append(text(540, 311, "误判概率随 margin 变小而上升", 9.5, BODY, 400, "middle"))
    p.append(text(540, 339, "这不是用户“不会”，", 9.5, BODY, 400, "middle"))
    p.append(text(540, 359, "而是问题本身越来越难分辨", 9.5, ORANGE[3], 600, "middle"))

    # bottom
    p.append(rect(55, 405, 640, 42, BLUE[1], BLUE[2], 10))
    p.append(text(375, 431, "PF 的答案：把用户能力写成噪声 δ，边学效用边估计噪声；用期望效用选下一次演示", 10.5, BLUE[3], 600, "middle"))
    p.append(footer("关键不是“用户会给偏好”，而是“用户会在哪些比较上出错”", 466))
    return "".join(p)


def fig02_two_spaces():
    w, h = 750, 500
    p = [header(
        w, h,
        "两个空间：程序与演示",
        "用户永远看不到 x，只看到 Φ(x)；偏好只定义在演示空间 Y 上",
    )]
    # left solution space
    p.append(rect(55, 115, 270, 230, BLUE[1], BLUE[2], 14))
    p.append(text(190, 145, "解空间 X", 15, BLUE[3], 700, "middle"))
    p.append(text(190, 168, "程序 / 策略参数", 9.5, MUTED, 500, "middle"))
    p.append(text(190, 205, "x = θ ∈ R^D", 14, BODY, 600, "middle"))
    p.append(text(190, 232, "Gridworld：每个状态的动作", 8.5, BODY, 400, "middle"))
    p.append(text(190, 252, "Cartpole：控制器参数", 8.5, BODY, 400, "middle"))
    p.append(text(190, 272, "Bicycle：210 维网络权重", 8.5, BODY, 400, "middle"))
    p.append(text(190, 306, "候选由优化器生成", 8.5, BLUE[3], 600, "middle"))
    p.append(text(190, 328, "不是源代码，是参数向量", 8.2, MUTED, 400, "middle"))

    # arrow phi
    p.append(line(325, 230, 425, 230, BLUE[0], 3, marker="arrow-blue"))
    p.append(text(375, 215, "Φ：执行 / 仿真", 9.5, BLUE[3], 700, "middle"))
    p.append(text(375, 252, "不保证连续", 8.5, RED[3], 600, "middle"))

    # right demonstration space
    p.append(rect(425, 115, 270, 230, TEAL[1], TEAL[2], 14))
    p.append(text(560, 145, "演示空间 Y", 15, TEAL[3], 700, "middle"))
    p.append(text(560, 168, "行为 / 轨迹 / 可观察结果", 9.5, MUTED, 500, "middle"))
    p.append(text(560, 205, "y = Φ(x)", 14, BODY, 600, "middle"))
    p.append(text(560, 232, "Gridworld：状态停留时间", 8.5, BODY, 400, "middle"))
    p.append(text(560, 252, "Cartpole：9 个高斯占用", 8.5, BODY, 400, "middle"))
    p.append(text(560, 272, "Bicycle：轨迹（论文未展开）", 8.5, BODY, 400, "middle"))
    p.append(text(560, 306, "用户能看懂的东西", 8.5, TEAL[3], 600, "middle"))
    p.append(text(560, 328, "偏好只在 Y 上定义", 8.2, MUTED, 400, "middle"))

    # discontinuity illustration
    p.append(circle(120, 390, 5, BLUE[0]))
    p.append(circle(135, 390, 5, BLUE[0]))
    p.append(text(105, 412, "x 与 x' 很近", 8.5, BODY, 400))
    p.append(line(145, 390, 300, 390, LINE, 1.6, marker="arrow"))
    p.append(circle(310, 372, 5, TEAL[0]))
    p.append(circle(325, 408, 5, TEAL[0]))
    p.append(text(345, 394, "行为可能差很远", 8.5, RED[3], 600))

    # user
    p.append(circle(560, 400, 16, ORANGE[1], ORANGE[2], 2))
    p.append(text(560, 405, "用户", 8.5, ORANGE[3], 700, "middle"))
    p.append(line(544, 400, 505, 400, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(480, 372, "只看偏好", 8.5, ORANGE[3], 600, "middle"))
    p.append(text(480, 390, "不看参数", 8.5, ORANGE[3], 600, "middle"))

    p.append(rect(55, 440, 640, 34, GRAY[1], GRAY[2], 8))
    p.append(text(375, 462, "为什么不在 X 上学偏好：参数空间的欧氏距离，和行为好坏几乎没有关系", 10, BODY, 500, "middle"))
    p.append(footer("Φ 可以是随机的：同一个 x 每次执行，y 也可能不同", 490))
    return "".join(p)


def fig03_pf_loop():
    w, h = 750, 520
    p = [header(
        w, h,
        "PF 的五步循环",
        "优化 → 演示 → 比较 → 更新存档 → 学后验；每一步都围绕“下一问什么”",
    )]
    cx, cy = 375, 285
    nodes = [
        (375, 125, "1. 优化", "从 θ_t 生成 x_{t+1}", BLUE),
        (570, 235, "2. 演示", "y_{t+1} = Φ(x_{t+1})", TEAL),
        (495, 415, "3. 比较", "用户：y_{t+1} vs y*_t", ORANGE),
        (255, 415, "4. 存档", "U ← U ∪ {比较结果}", PURPLE),
        (180, 235, "5. 学后验", "θ_{t+1} ∝ P(U | w)", RED),
    ]
    for x, y, title, sub, color in nodes:
        p.append(rect(x - 78, y - 34, 156, 68, color[1], color[2], 12))
        p.append(text(x, y - 8, title, 11.5, color[3], 700, "middle"))
        p.append(text(x, y + 13, sub, 8.4, BODY, 400, "middle"))
    # arrows clockwise
    p.append(path("M 430 145 Q 520 165 548 200", BLUE[0], 2.4, marker="arrow-blue"))
    p.append(path("M 590 270 Q 585 350 530 382", TEAL[0], 2.4, marker="arrow-teal"))
    p.append(path("M 420 430 Q 375 445 330 430", ORANGE[0], 2.4, marker="arrow-orange"))
    p.append(path("M 220 382 Q 170 350 168 272", PURPLE[0], 2.4, marker="arrow-purple"))
    p.append(path("M 205 200 Q 245 158 300 135", RED[0], 2.4, marker="arrow-red"))

    # center
    p.append(circle(cx, cy, 58, "#ffffff", GRID, 2))
    p.append(text(cx, cy - 6, "active", 10.5, INK, 700, "middle"))
    p.append(text(cx, cy + 12, "computer", 10.5, INK, 700, "middle"))
    p.append(text(cx, cy + 32, "两个组件", 7.8, MUTED, 400, "middle"))

    # side notes
    p.append(rect(55, 455, 300, 42, GRAY[1], GRAY[2], 8))
    p.append(text(205, 473, "non-oblivious：每次只看一个新演示", 8.8, BODY, 600, "middle"))
    p.append(text(205, 489, "和记忆里的最好演示比较", 8.2, MUTED, 400, "middle"))
    p.append(rect(395, 455, 300, 42, GRAY[1], GRAY[2], 8))
    p.append(text(545, 473, "与 PPL 的区别：贝叶斯后验 + EUS 选查询", 8.8, BODY, 600, "middle"))
    p.append(text(545, 489, "不是 RankSVM + 自训练", 8.2, MUTED, 400, "middle"))
    p.append(footer("停止条件由用户决定；论文的实验跑到目标效用为止", 512))
    return "".join(p)


def fig04_ridge_noise():
    w, h = 750, 490
    p = [header(
        w, h,
        "把“用户会犯错”写进似然",
        "ridge 噪声：margin 超过 M 就不犯错；margin 越小，越可能答反",
    )]
    # left plot: likelihood
    x, y, ww, hh = 75, 120, 270, 230
    p.append(signed_frame(x, y, ww, hh, -1, 1, 0, 1,
                          [-1, -0.5, 0, 0.5, 1], [0, 0.25, 0.5, 0.75, 1],
                          "margin z / M", "P(y ≻ y')"))
    # map z in [-1,1] to x; y 0..1
    def mx(z):
        return x + (z + 1) / 2 * ww
    def my(v):
        return y + hh - v * hh
    p.append(polyline(
        f"{mx(-1)},{my(0)} {mx(-1)},{my(0)} {mx(0)},{my(0.5)} {mx(1)},{my(1)} {mx(1)},{my(1)}",
        BLUE[0], 2.8,
    ))
    p.append(line(mx(-1), my(0), mx(-1), my(0.5), RED[0], 1.4, dashed=True))
    p.append(line(mx(1), my(1), mx(1), my(0.5), RED[0], 1.4, dashed=True))
    p.append(text(210, 132, "噪声带 |z| < M", 8.5, ORANGE[3], 600, "middle"))

    # right plot: posterior factor
    x2, y2, w2, h2 = 430, 120, 270, 230
    p.append(signed_frame(x2, y2, w2, h2, -1, 1, 0, 1,
                          [-1, -0.5, 0, 0.5, 1], [0, 0.25, 0.5, 0.75, 1],
                          "margin z / M", "后验因子"))
    def mx2(z):
        return x2 + (z + 1) / 2 * w2
    def my2(v):
        return y2 + h2 - v * h2
    import math
    pts = []
    for i in range(101):
        z = -1 + 2 * i / 100
        zz = abs(z)
        if zz < 1e-9:
            f = 0.5
        else:
            f = 0.5 + z / 2 * (1 + math.log(1 / zz))
        pts.append(f"{mx2(z):.1f},{my2(f):.1f}")
    p.append(polyline(" ".join(pts), PURPLE[0], 2.8))

    # bottom formulas
    p.append(rect(55, 410, 640, 58, GRAY[1], GRAY[2], 10))
    p.append(text(375, 432, "P(y ≻ y' | w*, δ) = 0 / 1 / (δ+z)/(2δ)，按 z < -δ、z > δ、其余三段", 9.5, BODY, 600, "middle"))
    p.append(text(375, 452, "δ ~ Uniform[0,M] 积分掉；M 是效用单位，不是百分比；M 越大，模型越不信任用户", 8.5, MUTED, 400, "middle"))
    p.append(footer("后验是每次比较的因子连乘：margin 大贡献接近 1，margin 小贡献接近 1/2", 486))
    return "".join(p)


def fig05_eus_epu():
    w, h = 750, 520
    p = [header(
        w, h,
        "EUS 与 EPU：问哪一对，怎么算",
        "EUS 便宜且有界；EPU 更理想，但每对候选都要解两个优化问题",
    )]
    # top candidate
    p.append(rect(270, 100, 210, 40, GRAY[1], GRAY[2], 8))
    p.append(text(375, 125, "候选对 (y, y')", 11, INK, 700, "middle"))
    # branches
    p.append(line(375, 140, 200, 185, LINE, 2, marker="arrow"))
    p.append(line(375, 140, 550, 185, LINE, 2, marker="arrow"))
    p.append(text(255, 170, "用户说 y 更好", 8.8, BLUE[3], 600, "middle"))
    p.append(text(500, 170, "用户说 y' 更好", 8.8, TEAL[3], 600, "middle"))

    p.append(rect(70, 190, 260, 150, BLUE[1], BLUE[2], 12))
    p.append(text(200, 216, "EUS", 13, BLUE[3], 700, "middle"))
    p.append(text(200, 242, "P(+) · U(θ+, y)", 10, BODY, 600, "middle"))
    p.append(text(200, 264, "+ P(-) · U(θ-, y')", 10, BODY, 600, "middle"))
    p.append(text(200, 294, "只看“这次收到的那一个”", 8.5, MUTED, 400, "middle"))
    p.append(text(200, 314, "两次后验更新，无内层优化", 8.5, BLUE[3], 600, "middle"))

    p.append(rect(420, 190, 260, 150, ORANGE[1], ORANGE[2], 12))
    p.append(text(550, 216, "EPU", 13, ORANGE[3], 700, "middle"))
    p.append(text(550, 242, "P(+) · max_y U(θ+, y)", 9.5, BODY, 600, "middle"))
    p.append(text(550, 264, "+ P(-) · max_y U(θ-, y)", 9.5, BODY, 600, "middle"))
    p.append(text(550, 294, "考虑“反馈后最好的行为”", 8.5, MUTED, 400, "middle"))
    p.append(text(550, 314, "每对候选多解两个优化问题", 8.5, ORANGE[3], 600, "middle"))

    # relation
    p.append(rect(70, 365, 610, 52, GRAY[1], GRAY[2], 8))
    p.append(text(375, 387, "EUS ≤ EPU ≤ EUS(y*, y'*)", 11, INK, 700, "middle"))
    p.append(text(375, 406, "EUS 是 EPU 的廉价替代；论文用 EUS 的实际优化，而不是 EPU", 8.5, MUTED, 400, "middle"))

    # bound
    p.append(rect(70, 432, 610, 48, PURPLE[1], PURPLE[2], 8))
    p.append(text(375, 453, "Proposition 1：EPU*_N 与 EUS*_NL 的差有界", 9.5, PURPLE[3], 700, "middle"))
    p.append(text(375, 471, "L = M/(2λ) · (1 - (1+ln λ)/λ)，λ = exp(-1/2 - W_{-1}(-1/2 e^{-1/2})) ≈ M/19.6433", 8.3, BODY, 500, "middle"))
    p.append(footer("上界是 worst-case，随 M 增长；它不保证最终策略效用，只约束选择准则", 512))
    return "".join(p)


def fig06_inner_loop():
    w, h = 750, 540
    p = [header(
        w, h,
        "在解空间里做黑盒优化",
        "先对 Φ 取期望，再用平均演示 ȳ 得到下界；然后沿下界做贪心序列",
    )]
    # top
    p.append(rect(150, 100, 450, 44, BLUE[1], BLUE[2], 8))
    p.append(text(375, 127, "F_t(x) = E_Φ[ EUS_NL( Φ(x), y*_t ) ]", 11.5, BLUE[3], 700, "middle"))
    p.append(line(375, 144, 375, 170, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(500, 163, "Jensen 下界", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(150, 175, 450, 38, TEAL[1], TEAL[2], 8))
    p.append(text(375, 199, "≥ EUS_NL( ȳ, y*_t )，ȳ = E_Φ[Φ(x)]", 10.5, TEAL[3], 700, "middle"))
    p.append(line(375, 213, 375, 238, TEAL[0], 2, marker="arrow-teal"))

    # inner sequence boxes
    boxes = [
        (55, "w0 ~ θ_t", "采样一个效用"),
        (205, "x1 = argmax <w0, ȳ>", "解一次优化"),
        (390, "ȳ1 = Φ(x1)", "执行 / 求平均"),
        (555, "θ1 = 后验(U ∪ {ȳ1 ≻ y*})", "更新后验"),
    ]
    for x, title, sub in boxes:
        p.append(rect(x, 245, 150, 62, "#ffffff", GRAY[2], 9))
        p.append(text(x + 75, 268, title, 8.6, INK, 700, "middle"))
        p.append(text(x + 75, 290, sub, 7.8, MUTED, 400, "middle"))
    for x in (205, 355, 505):
        p.append(line(x, 276, x + 35, 276, LINE, 2, marker="arrow"))
    # loop back
    p.append(path("M 630 307 Q 630 340 560 340 L 130 340 Q 70 340 70 310 L 70 307", PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(375, 362, "x_{i+1} = argmax <E_{θ_i}[w], ȳ_i>；重复到局部最优", 8.8, PURPLE[3], 600, "middle"))

    # proposition
    p.append(rect(55, 382, 640, 52, GREEN[1], GREEN[2], 8))
    p.append(text(375, 404, "Proposition 2：EUS(ȳ_i, y*) ≤ EUS(ȳ_{i+1}, y*)", 10.5, GREEN[3], 700, "middle"))
    p.append(text(375, 423, "这是内层序列的单调性，不是到全局最优的收敛；序列停在局部最优", 8.5, MUTED, 400, "middle"))

    # optimizers
    p.append(text(375, 465, "三个实例：同一个框架，换优化器", 9.5, MUTED, 600, "middle"))
    p.append(pill(90, 478, 170, 26, "Gridworld：策略迭代", BLUE, 8.5))
    p.append(pill(290, 478, 150, 26, "Cartpole：LSPI", TEAL, 8.5))
    p.append(pill(470, 478, 170, 26, "Bicycle：CMA-ES", ORANGE, 8.5))
    p.append(footer("10 次重启、内层不到 10 次迭代；平均演示 ȳ 丢掉了 Φ 的方差", 532))
    return "".join(p)


def fig07_gridworld():
    w, h = 750, 540
    p = [header(
        w, h,
        "Gridworld：30 次交互与“教育过程”",
        "25 个状态、5 个动作；演示是每个状态的停留时间，丢掉了邻接结构",
    )]
    # left grid
    gx, gy, cell = 70, 115, 34
    values = [
        [0.02, 0.03, 0.05, 0.08, 0.12],
        [0.03, 0.05, 0.08, 0.12, 0.18],
        [0.05, 0.08, 0.12, 0.20, 0.30],
        [0.08, 0.12, 0.20, 0.35, 0.50],
        [0.12, 0.18, 0.30, 0.50, 1.00],
    ]
    for r in range(5):
        for c in range(5):
            v = values[r][c]
            shade = int(245 - 105 * (v ** 0.5))
            color = f"rgb({shade},{min(255, shade + 12)},{min(255, shade + 26)})"
            p.append(rect(gx + c * cell, gy + r * cell, cell, cell, color, "#ffffff", 2))
            p.append(text(gx + c * cell + cell / 2, gy + r * cell + cell / 2 + 3, f"{v:.2f}", 7.2, INK, 500, "middle"))
    p.append(text(gx + 2.5 * cell, gy + 5 * cell + 20, "w* 示意：越靠右下越高", 8.5, MUTED, 400, "middle"))
    p.append(text(gx + 2.5 * cell, gy + 5 * cell + 38, "演示 y = 各状态停留时间", 8.5, BLUE[3], 600, "middle"))

    # right curve
    rx, ry, rw, rh = 330, 125, 350, 190
    p.append(frame(rx, ry, rw, rh, 40, 1, [0, 10, 20, 30, 40], [0, 0.25, 0.5, 0.75, 1],
                   "交互次数", "真实效用", ymin=0))
    import math
    def util(n, level):
        return level * (1 - math.exp(-n / 9.0))
    p.append(curve([(i, util(i, 0.95)) for i in range(0, 41, 2)], rx, ry, rw, rh, 40, 1, BLUE[0], 2.4))
    p.append(curve([(i, util(i, 0.82)) for i in range(0, 41, 2)], rx, ry, rw, rh, 40, 1, TEAL[0], 2.2, dashed=True))
    p.append(curve([(i, util(i, 0.68)) for i in range(0, 41, 2)], rx, ry, rw, rh, 40, 1, ORANGE[0], 2.2, dashed=True))
    p.append(line(rx + 30 / 40 * rw, ry, rx + 30 / 40 * rw, ry + rh, RED[0], 1.4, dashed=True))
    p.append(text(rx + 30 / 40 * rw - 6, ry + 12, "30 次", 8, RED[3], 600, "end"))
    p.append(text(rx + rw - 8, ry + 26, "高能力", 8, BLUE[3], 600, "end"))
    p.append(text(rx + rw - 8, ry + 44, "中等", 8, TEAL[3], 600, "end"))
    p.append(text(rx + rw - 8, ry + 62, "低能力", 8, ORANGE[3], 600, "end"))
    p.append(text(rx + rw / 2, ry + rh + 54, "曲线为趋势示意，不是逐点数据", 7.8, MUTED, 400, "middle"))

    # callout
    p.append(rect(55, 385, 640, 66, GRAY[1], GRAY[2], 8))
    p.append(text(375, 408, "论文的观察：用户错误率随主动计算机“低估用户能力”而上升", 10, BODY, 700, "middle"))
    p.append(text(375, 428, "解释是“教育过程”：更好的估计 → 更有区分度的查询 → 更少的错误 → 更好的后验", 8.6, MUTED, 500, "middle"))

    # bottom warning
    p.append(rect(55, 468, 640, 46, ORANGE[1], ORANGE[2], 8))
    p.append(text(375, 488, "但实验里的用户是 oracle：错误概率本来就随 margin 变小而上升", 9.2, ORANGE[3], 700, "middle"))
    p.append(text(375, 505, "所以这个回路有多少是人的心理，有多少是噪声模型的内生性质，论文没有分开", 8.2, BODY, 400, "middle"))
    p.append(footer("30 次是论文报告值；慢的原因被归到“停留时间”表示太弱", 534))
    return "".join(p)


def fig08_competence_loop():
    w, h = 750, 500
    p = [header(
        w, h,
        "能力估计的反馈回路",
        "同一个 δ：悲观估计会制造更多错误，匹配估计会带来更干净的反馈",
    )]
    # left vicious
    p.append(rect(45, 105, 320, 300, RED[1], RED[2], 14))
    p.append(text(205, 135, "恶性循环：高 M_A", 12.5, RED[3], 700, "middle"))
    steps = [
        (205, 178, "低估用户能力", "后验更平"),
        (205, 242, "查询区分度低", "margin 变小"),
        (205, 306, "用户更容易犯错", "反馈更脏"),
        (205, 370, "后验更差", "回到起点"),
    ]
    for x, y, t, s in steps:
        p.append(rect(x - 92, y - 22, 184, 44, "#ffffff", RED[2], 8))
        p.append(text(x, y - 3, t, 9.2, INK, 700, "middle"))
        p.append(text(x, y + 14, s, 7.6, MUTED, 400, "middle"))
    for y in (200, 264, 328):
        p.append(line(205, y, 205, y + 18, RED[0], 2, marker="arrow-red"))
    p.append(path("M 297 370 Q 330 330 297 178", RED[0], 2, dashed=True, marker="arrow-red"))

    # right virtuous
    p.append(rect(385, 105, 320, 300, GREEN[1], GREEN[2], 14))
    p.append(text(545, 135, "良性循环：低 M_A", 12.5, GREEN[3], 700, "middle"))
    steps = [
        (545, 178, "匹配用户能力", "后验更尖"),
        (545, 242, "查询区分度高", "margin 变大"),
        (545, 306, "用户错误更少", "反馈更干净"),
        (545, 370, "后验更好", "回到起点"),
    ]
    for x, y, t, s in steps:
        p.append(rect(x - 92, y - 22, 184, 44, "#ffffff", GREEN[2], 8))
        p.append(text(x, y - 3, t, 9.2, INK, 700, "middle"))
        p.append(text(x, y + 14, s, 7.6, MUTED, 400, "middle"))
    for y in (200, 264, 328):
        p.append(line(545, y, 545, y + 18, GREEN[0], 2, marker="arrow-green"))
    p.append(path("M 453 370 Q 420 330 453 178", GREEN[0], 2, dashed=True, marker="arrow-green"))

    p.append(rect(55, 425, 640, 38, GRAY[1], GRAY[2], 8))
    p.append(text(375, 448, "论文把它称为 educational process：好的开始会累积优势，坏的开始会累积劣势", 9.2, BODY, 600, "middle"))
    p.append(footer("读的时候要分开：这是“模型的行为”，不是“人的心理学”", 490))
    return "".join(p)


def fig09_four_tasks():
    w, h = 750, 540
    p = [header(
        w, h,
        "四个任务，四种成本结构",
        "交互次数少，不等于用户成本低：演示长度从 10 步到 30,000 步",
    )]
    # left bar: interactions
    lx, ly, lw, lh = 65, 120, 300, 220
    p.append(frame(lx, ly, lw, lh, 40, 4, [0, 10, 20, 30, 40], [],
                   "交互次数（越少越好）", "", ymin=0))
    items = [
        ("Gridworld", 30, BLUE, 0.3),
        ("Nao", 10, TEAL, 0.55),
        ("Nao 20 状态", 24, TEAL, 0.15),
        ("Cartpole", 2, ORANGE, 0.72),
        ("Bicycle", 15, PURPLE, 0.4),
    ]
    for i, (name, val, color, _) in enumerate(items):
        yy = ly + 22 + i * 36
        bw = val / 40 * (lw - 90)
        p.append(rect(lx + 70, yy, max(bw, 3), 18, color[0], None, 4))
        p.append(text(lx + 66, yy + 13, name, 7.5, BODY, 500, "end"))
        p.append(text(lx + 76 + bw, yy + 13, str(val), 8, color[3], 700))

    # right bar: demo length (log-ish)
    rx, ry, rw2, rh2 = 415, 120, 280, 220
    p.append(frame(rx, ry, rw2, rh2, 5, 5, [0, 1, 2, 3, 4, 5], [],
                   "演示长度（log10 步数）", "", ymin=0))
    lengths = [
        ("Gridworld", 300, BLUE),
        ("Nao", 10, TEAL),
        ("Cartpole", 3000, ORANGE),
        ("Bicycle", 30000, PURPLE),
    ]
    for i, (name, val, color) in enumerate(lengths):
        yy = ry + 26 + i * 42
        bw = math.log10(val) / 5 * (rw2 - 90)
        p.append(rect(rx + 70, yy, max(bw, 3), 18, color[0], None, 4))
        p.append(text(rx + 66, yy + 13, name, 7.5, BODY, 500, "end"))
        p.append(text(rx + 76 + bw, yy + 13, f"{val:,}", 7.5, color[3], 700))

    # callout
    p.append(rect(55, 395, 640, 78, GRAY[1], GRAY[2], 8))
    p.append(text(375, 420, "Cartpole：2 次交互，但每次要看 3,000 步；Bicycle：15 次，每次最多 30,000 步", 9.8, BODY, 700, "middle"))
    p.append(text(375, 442, "Gridworld：30 次，每次 300 步；Nao：10/24 次，每次只有 10 步", 8.8, MUTED, 500, "middle"))
    p.append(text(375, 462, "“handful of interactions” 数的是查询，不是用户花的时间", 8.8, RED[3], 600, "middle"))
    p.append(footer("四个任务都是小规模概念验证；Bicycle 的演示表示论文没有展开", 525))
    return "".join(p)


def fig10_lineage():
    w, h = 750, 520
    p = [header(
        w, h,
        "从 PPL 到 RLHF：偏好反馈的一条支线",
        "反馈单位越来越小，学习对象越来越大；PF 在中间补了一块“用户模型”",
    )]
    p.append(line(55, 235, 695, 235, LINE, 2))
    nodes = [
        (92, "2011", "PPL", "排序 + 回报估计", BLUE, 150),
        (190, "2012", "APRIL", "一比特 + 版本空间", TEAL, 150),
        (288, "2014", "PF", "噪声用户 + EUS", PURPLE, 150),
        (386, "2017", "DRLHP", "片段比较 + 深度奖励", ORANGE, 150),
        (484, "2019", "Ziegler", "偏好微调语言模型", RED, 315),
        (582, "2022", "InstructGPT", "RLHF 三步", GREEN, 315),
        (680, "2023", "DPO", "分类损失替代 RL", BLUE, 315),
    ]
    for x, year, name, note, color, ny in nodes:
        p.append(circle(x, 235, 6, "#ffffff", color[0], 2.5))
        p.append(text(x, 217, year, 8.5, MUTED, 600, "middle"))
        p.append(rect(x - 42, ny, 84, 44, color[1], color[2], 7))
        p.append(text(x, ny + 18, name, 9.5, color[3], 700, "middle"))
        p.append(text(x, ny + 33, note, 6.4, BODY, 400, "middle"))
        if ny > 235:
            p.append(line(x, 241, x, ny - 2, color[0], 1.4, dashed=True))
    p.append(text(337, 225, "转向深度", 7.5, ORANGE[3], 500, "middle"))

    # PF contributions
    p.append(rect(45, 380, 660, 66, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 403, "PF 加进来的三件事", 9.5, PURPLE[3], 700, "middle"))
    p.append(text(375, 421, "① 用户会犯错，写成噪声 δ   ② 用 EUS 选下一次比较   ③ 把“编程”抬成两个空间的框架", 8.6, BODY, 500, "middle"))
    p.append(text(375, 438, "这三个想法比它的具体技术更长寿", 8.2, MUTED, 400, "middle"))

    p.append(rect(45, 458, 660, 36, GRAY[1], GRAY[2], 8))
    p.append(text(375, 480, "没有留下的：线性效用、手工特征、闭式后验、LSPI / CMA-ES 的小规模实现", 8.5, MUTED, 500, "middle"))
    p.append(footer("PF 不是 RLHF 的直接祖先，而是“偏好作为监督”这条线上的一个概念节点", 512))
    return "".join(p)


FIGURES = {
    "fig01-ilo-gap.svg": fig01_ilo_gap,
    "fig02-two-spaces.svg": fig02_two_spaces,
    "fig03-pf-loop.svg": fig03_pf_loop,
    "fig04-ridge-noise.svg": fig04_ridge_noise,
    "fig05-eus-epu.svg": fig05_eus_epu,
    "fig06-inner-loop.svg": fig06_inner_loop,
    "fig07-gridworld.svg": fig07_gridworld,
    "fig08-competence-loop.svg": fig08_competence_loop,
    "fig09-four-tasks.svg": fig09_four_tasks,
    "fig10-lineage.svg": fig10_lineage,
}


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGURES.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
