#!/usr/bin/env python3
"""Generate the nine diagrams for the APRIL paper-reading article.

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


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def ellipse(cx, cy, rx, ry, fill, stroke=None, width=2, dashed=False):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    return (
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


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


def dashed_polyline(points, color=LINE, width=2, dash="6 5"):
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-dasharray="{dash}"/>'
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


def pill(x, y, w, h, label, color, size=9):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10):
    return circle(x, y - 4, 2.4, color) + text(x + 9, y, value, size, BODY)


# ---------------------------------------------------------------- figures
def fig01_problem_space():
    """Three routes and the gap APRIL fills."""
    w, h = 750, 480
    p = [header(
        w, h,
        "奖励写不出，演示也给不出",
        "三条常规路线都缺一块，APRIL 用排序反馈补上",
    )]

    cards = [
        (130, "标准 RL", "要奖励函数", ORANGE, [
            "每步都有数值奖励",
            "奖励写错 → 代理目标",
            "群体任务难定义个体奖励",
        ]),
        (375, "逆强化学习 IRL", "要专家演示", RED, [
            "从轨迹反推奖励",
            "专家得先会做",
            "高维行为难演示",
        ]),
        (620, "APRIL：偏好排序", "只要哪个更好", BLUE, [
            "专家看轨迹排序",
            "每轮一个比特",
            "直接搜索策略",
        ]),
    ]

    for cx, name, tag, color, rows in cards:
        p.append(rect(cx - 105, 100, 210, 200, "#ffffff", GRID, 12))
        p.append(rect(cx - 105, 100, 210, 4, color[0], None, 2))
        p.append(text(cx, 128, name, 13, color[3], 700, "middle"))
        p.append(text(cx, 148, tag, 9.5, MUTED, 600, "middle"))
        p.append(line(cx - 88, 162, cx + 88, 162, GRID, 1))
        for i, row in enumerate(rows):
            p.append(bullet(cx - 84, 188 + i * 32, row, color[0], 9))

    p.append(rect(55, 322, 640, 120, GRAY[1], GRAY[2], 12))
    p.append(text(375, 346, "APRIL 的假设", 10, MUTED, 600, "middle"))
    p.append(text(375, 368, "专家说不出奖励，也做不出演示", 11, INK, 600, "middle"))
    p.append(text(375, 390, "但能判断两段行为谁更好", 11, BLUE[3], 700, "middle"))
    labels = ["无奖励函数", "无专家演示", "反馈少", "能搜高维策略"]
    for i, label in enumerate(labels):
        p.append(pill(65 + i * 154, 404, 144, 24, label, BLUE, 9))

    p.append(footer("问题不是“怎么优化”，而是“优化什么”从哪里来", 462))
    return "".join(p)


def fig02_ppl_loop():
    """PPL three-step loop and where APRIL changes it."""
    w, h = 750, 490
    p = [header(
        w, h,
        "PPL 的三步循环，APRIL 只改第三步",
        "演示 → 排序 → 自训练；区别在候选策略怎么选",
    )]

    boxes = [
        (45, 112, 195, 92, "1  演示", "πₜ 跑一条轨迹 uₜ", BLUE),
        (278, 112, 195, 92, "2  排序", "专家比较 uₜ 与 u*", TEAL),
        (511, 112, 195, 92, "3  自训练", "更新偏好，选 πₜ₊₁", ORANGE),
    ]
    for x, y, bw, bh, title, sub, color in boxes:
        p.append(rect(x, y, bw, bh, "#ffffff", color[2], 10))
        p.append(rect(x, y, 5, bh, color[0], None, 2))
        p.append(text(x + 18, y + 34, title, 13, color[3], 700))
        p.append(text(x + 18, y + 62, sub, 9.5, BODY, 400))

    p.append(line(240, 158, 270, 158, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(473, 158, 503, 158, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(text(256, 148, "轨迹", 8.5, BLUE[3], 600, "middle"))
    p.append(text(489, 148, "1 比特", 8.5, TEAL[3], 600, "middle"))

    # loop back
    p.append(polyline(
        "608,204 608,262 137,262 137,212",
        ORANGE[0], 2.2, marker="arrow-orange",
    ))
    p.append(text(375, 252, "下一轮：新策略替换旧策略", 9, ORANGE[3], 600, "middle"))

    p.append(rect(45, 300, 310, 120, "#ffffff", GRID, 10))
    p.append(text(200, 326, "PPL 的自训练", 11, INK, 700, "middle"))
    p.append(text(200, 352, "J_t(π) + 相对存档的多样性", 10, BODY, 400, "middle"))
    p.append(text(200, 378, "启发式加权，不直接衡量", 9, MUTED, 400, "middle"))
    p.append(text(200, 396, "“这个候选值不值得问”", 9, MUTED, 400, "middle"))

    p.append(rect(395, 300, 310, 120, BLUE[1], BLUE[2], 10))
    p.append(text(550, 326, "APRIL 的自训练", 11, BLUE[3], 700, "middle"))
    p.append(text(550, 352, "版本空间上的 AEUS", 10, BLUE[3], 600, "middle"))
    p.append(text(550, 378, "主动选“最值得问”的候选", 9, BODY, 400, "middle"))
    p.append(text(550, 396, "论文：唯一区别就在这里", 9, MUTED, 400, "middle"))

    p.append(footer("每轮只问一个一比特问题：这次比上次好吗？", 462))
    return "".join(p)


def fig03_two_spaces():
    """Parametric vs behavioral spaces."""
    w, h = 750, 500
    p = [header(
        w, h,
        "两个空间：能表达策略的，和能学偏好的",
        "参数空间高维但行为不光滑；行为空间低维但会丢信息",
    )]

    # left card
    p.append(rect(45, 100, 300, 240, "#ffffff", ORANGE[2], 12))
    p.append(rect(45, 100, 300, 4, ORANGE[0], None, 2))
    p.append(text(195, 130, "参数空间 X ⊂ Rᵈ", 13, ORANGE[3], 700, "middle"))
    p.append(text(195, 150, "策略真正被表示和运行的地方", 9, MUTED, 400, "middle"))
    p.append(line(65, 164, 325, 164, GRID, 1))
    left_rows = [
        "神经网络权重 / CPG 参数",
        "实验里 d = 37 / 397",
        "小改动可能翻转行为",
        "适合生成策略",
        "不适合直接学效用",
    ]
    for i, row in enumerate(left_rows):
        p.append(bullet(70, 190 + i * 28, row, ORANGE[0], 9))

    # right card
    p.append(rect(405, 100, 300, 240, "#ffffff", BLUE[2], 12))
    p.append(rect(405, 100, 300, 4, BLUE[0], None, 2))
    p.append(text(555, 130, "行为空间 Φ(X)", 13, BLUE[3], 700, "middle"))
    p.append(text(555, 150, "专家能判断的轨迹描述", 9, MUTED, 400, "middle"))
    p.append(line(425, 164, 685, 164, GRID, 1))
    right_rows = [
        "轨迹在每个 SMS 的时间占比",
        "D 维向量，L1 范数为 1",
        "在线 ε-means 聚类得到",
        "适合学线性效用",
        "表达力有限，丢了顺序",
    ]
    for i, row in enumerate(right_rows):
        p.append(bullet(430, 190 + i * 28, row, BLUE[0], 9))

    # mapping arrows
    p.append(line(345, 200, 395, 200, GRAY[0], 2, marker="arrow-gray"))
    p.append(text(370, 190, "Φ", 11, GRAY[3], 700, "middle"))
    p.append(text(370, 226, "非光滑", 8, MUTED, 400, "middle"))
    p.append(line(395, 256, 345, 256, GRAY[0], 1.6, dashed=True, marker="arrow-gray"))
    p.append(text(370, 278, "Φ⁻¹ 很难", 8, MUTED, 400, "middle"))

    p.append(rect(55, 365, 640, 82, GRAY[1], GRAY[2], 10))
    p.append(text(375, 390, "APRIL 不直接求逆", 10, MUTED, 600, "middle"))
    p.append(text(375, 414, "在参数空间采样候选 → 用轨迹估计行为 → 用 AEUS 选下一个", 10, INK, 600, "middle"))
    p.append(text(375, 436, "回到参数空间执行得分最高的策略", 9, BODY, 400, "middle"))

    p.append(footer("核心张力：expressiveness 与 tractability 不能同时最大化", 478))
    return "".join(p)


def fig04_behavioral_features():
    """Trajectory -> SMS clusters -> time-fraction vector."""
    w, h = 750, 520
    p = [header(
        w, h,
        "行为描述：一条轨迹变成一袋传感器-动作状态",
        "在线 ε-means 聚类 → 每个簇的时间占比 → 单位向量",
    )]

    p.append(text(60, 105, "轨迹 u：传感器与 actuator 数据流", 10, INK, 700))
    p.append(line(60, 145, 690, 145, GRID, 2))
    # colored dots along the trajectory
    seq = [0, 0, 1, 1, 2, 1, 3, 3, 2, 2, 0, 1, 3, 2, 1, 3, 2, 0, 1, 2]
    colors = [BLUE, TEAL, ORANGE, PURPLE]
    for i, c in enumerate(seq):
        x = 70 + i * 32
        y = 145 + 18 * math.sin(i * 0.9)
        p.append(circle(x, y, 4.5, colors[c][1], colors[c][0], 1.6))

    p.append(text(60, 205, "聚类成 SMS：每一类是一种典型的传感器-动作状态", 10, INK, 700))
    labels = ["SMS 1", "SMS 2", "SMS 3", "SMS 4"]
    for k in range(4):
        x = 60 + k * 168
        color = colors[k]
        p.append(rect(x, 220, 150, 76, "#ffffff", color[2], 10))
        p.append(text(x + 75, 242, labels[k], 9.5, color[3], 700, "middle"))
        for j in range(6):
            cx = x + 24 + (j % 3) * 42
            cy = 260 + (j // 3) * 18
            p.append(circle(cx, cy, 4, color[1], color[0], 1.4))

    p.append(text(60, 330, "轨迹向量：每个 SMS 的时间占比", 10, INK, 700))
    fractions = [0.10, 0.50, 0.30, 0.10]
    for k, value in enumerate(fractions):
        x = 80 + k * 120
        bh = value * 160
        color = colors[k]
        p.append(rect(x, 470 - bh, 62, bh, color[1], color[2], 4))
        p.append(rect(x, 470 - bh, 62, bh, color[0], None, 4))
        p.append(text(x + 31, 462 - bh, f"{value:.2f}", 9, color[3], 700, "middle"))
        p.append(text(x + 31, 486, labels[k], 8.5, MUTED, 600, "middle"))

    p.append(rect(565, 350, 130, 80, GRAY[1], GRAY[2], 10))
    p.append(text(630, 374, "单位向量", 9.5, INK, 700, "middle"))
    p.append(text(630, 394, "sum = 1", 9, BODY, 600, "middle"))
    p.append(text(630, 414, "L1 范数 = 1", 9, BODY, 600, "middle"))

    p.append(footer("新 SMS 出现时，旧轨迹在新维度补 0；直方图丢掉了轨迹内部的顺序", 512))
    return "".join(p)


def fig05_eus():
    """Version space split and EUS."""
    w, h = 750, 500
    p = [header(
        w, h,
        "EUS：候选轨迹把版本空间切成两半",
        "W+ 认为候选更好；W- 认为当前最好仍然更好",
    )]

    cx, cy, rx, ry = 215, 270, 145, 115
    p.append(ellipse(cx, cy, rx, ry, GRAY[1], GRAY[0], 2))
    # split line from upper-left to lower-right
    p.append(line(110, 195, 320, 345, INK, 2))
    p.append(text(150, 170, "W+", 18, BLUE[3], 700, "middle"))
    p.append(text(282, 380, "W-", 18, ORANGE[3], 700, "middle"))
    p.append(text(215, 150, "版本空间 Wₜ", 10, MUTED, 600, "middle"))

    # points
    p.append(circle(180, 235, 5, BLUE[0]))
    p.append(text(188, 230, "w+", 9, BLUE[3], 700))
    p.append(circle(250, 315, 5, ORANGE[0]))
    p.append(text(258, 320, "w-", 9, ORANGE[3], 700))
    p.append(circle(205, 280, 4, "#ffffff", INK, 2))
    p.append(text(195, 300, "wₜ", 9, INK, 700, "middle"))

    p.append(text(215, 420, "候选 uₓ 把 Wₜ 切成", 9, MUTED, 400, "middle"))
    p.append(text(215, 438, "“候选更好”与“当前最好更好”", 9, MUTED, 400, "middle"))

    # formula panel
    p.append(rect(400, 105, 310, 235, "#ffffff", GRID, 10))
    p.append(text(555, 132, "Expected Utility of Selection", 10.5, INK, 700, "middle"))
    p.append(text(420, 172, "EUS(uₓ) =", 11, BLUE[3], 700))
    p.append(text(420, 198, "  E_{w∈W+}[<w, uₓ>]", 10.5, BODY, 500))
    p.append(text(420, 224, "  + E_{w∈W-}[<w, uₜ>]", 10.5, BODY, 500))
    p.append(line(420, 246, 690, 246, GRID, 1))
    p.append(text(420, 270, "第一项：候选真的更好时的期望", 9, BODY, 400))
    p.append(text(420, 292, "第二项：候选没赢时保留当前最好", 9, BODY, 400))
    p.append(text(420, 316, "好的查询：切得均衡，两边效用都高", 9, BLUE[3], 600))

    p.append(rect(55, 450, 640, 28, GRAY[1], GRAY[2], 6))
    p.append(text(375, 469, "直觉来自主动学习的 splitting index：一次回答要排除尽量多的假设", 9, BODY, 500, "middle"))

    p.append(footer("EUS 是理想准则；它需要对两个版本空间做积分，直接算不动", 492))
    return "".join(p)


def fig06_aeus():
    """Two approximations that make EUS tractable."""
    w, h = 750, 500
    p = [header(
        w, h,
        "AEUS：两个近似，把积分变成两次 SVM",
        "版本空间中心 → SVM 解；版本空间概率 → 1/F 权重",
    )]

    p.append(rect(45, 100, 320, 155, "#ffffff", BLUE[2], 10))
    p.append(rect(45, 100, 320, 4, BLUE[0], None, 2))
    p.append(text(205, 130, "近似一：中心", 11.5, BLUE[3], 700, "middle"))
    p.append(text(205, 152, "用最大间隔解近似版本空间质心", 9, BODY, 400, "middle"))
    rows1 = [
        "w+：加“uₓ 更好”的约束解 RankSVM",
        "w-：加“uₜ 更好”的约束解 RankSVM",
        "类比 Bayes point machine",
    ]
    for i, row in enumerate(rows1):
        p.append(bullet(60, 182 + i * 24, row, BLUE[0], 8.5))

    p.append(rect(385, 100, 320, 155, "#ffffff", ORANGE[2], 10))
    p.append(rect(385, 100, 320, 4, ORANGE[0], None, 2))
    p.append(text(545, 130, "近似二：权重", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(545, 152, "用 1/F 估计版本空间的大小", 9, BODY, 400, "middle"))
    rows2 = [
        "F 越小 → 间隔越大 → 空间越大",
        "1/F 是启发式权重，不是校准概率",
        "由此失去 EUS 的近似最优保证",
    ]
    for i, row in enumerate(rows2):
        p.append(bullet(400, 182 + i * 24, row, ORANGE[0], 8.5))

    p.append(rect(45, 280, 660, 118, GRAY[1], GRAY[2], 10))
    p.append(text(375, 310, "AEUS(πₓ) = E_{u~πₓ}[ (1/F(w+)) · <w+, u>", 10.5, INK, 700, "middle"))
    p.append(text(375, 338, "+ (1/F(w-)) · <w-, uₜ> ]", 10.5, BLUE[3], 600, "middle"))
    p.append(text(375, 370, "对每个候选、每条轨迹，解两次 RankSVM", 9, MUTED, 400, "middle"))

    p.append(rect(55, 420, 640, 42, RED[1], RED[2], 8))
    p.append(text(375, 446, "代价：计算量随候选数 × 轨迹数 × 2 增长；论文用 Bernstein races 作为未来优化", 9, RED[3], 600, "middle"))

    p.append(footer("AEUS 可算，但没有 EUS 的近似最优保证；原文的“maximized”应为 minimize", 492))
    return "".join(p)


def _mini_panel(x0, y0, w, h, d, curves):
    """One benchmark panel with four curves."""
    p = []
    p.append(rect(x0 - 34, y0 - 22, w + 58, h + 62, "#ffffff", GRID, 8))
    p.append(text(x0 + w / 2, y0 - 4, f"d = {d}", 10, INK, 700, "middle"))

    def px(t):
        return x0 + t / 16 * w

    def py(v):
        return y0 + h - v * h

    for v in (0, 0.5, 1):
        p.append(line(x0, py(v), x0 + w, py(v), GRID, 1))
        p.append(text(x0 - 6, py(v) + 3, f"{v:.1f}", 7, MUTED, 400, "end"))
    for t in (0, 4, 8, 12, 16):
        p.append(text(px(t), y0 + h + 12, str(t), 7, MUTED, 400, "middle"))
    p.append(line(x0, y0, x0, y0 + h, LINE, 1.2))
    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))

    for label, color, dash, a, b, tau in curves:
        pts = []
        for i in range(41):
            t = 16 * i / 40
            v = a + (b - a) * (1 - math.exp(-t / tau))
            pts.append(f"{px(t):.1f},{py(v):.1f}")
        if dash:
            p.append(dashed_polyline(" ".join(pts), color, 1.8, dash))
        else:
            p.append(polyline(" ".join(pts), color, 1.8))
    return p


def fig07_benchmark():
    """Artificial active-ranking benchmark."""
    w, h = 750, 580
    p = [header(
        w, h,
        "人工排序基准：AEUS 紧贴 eEUS，高维收益变薄",
        "1,000 个候选、16 次比较、101 次重复；纵轴是当前最好解的效用",
    )]

    configs = [
        (10, [
            ("eEUS", PURPLE[0], "2 4", 0.15, 0.98, 2.2),
            ("AEUS", BLUE[0], "6 4", 0.12, 0.93, 2.6),
            ("Max-Coord", TEAL[0], "4 3", 0.12, 0.90, 3.0),
            ("Random", RED[0], None, 0.12, 0.62, 4.5),
        ]),
        (20, [
            ("eEUS", PURPLE[0], "2 4", 0.15, 0.92, 2.6),
            ("AEUS", BLUE[0], "6 4", 0.12, 0.87, 3.0),
            ("Max-Coord", TEAL[0], "4 3", 0.12, 0.80, 3.5),
            ("Random", RED[0], None, 0.12, 0.62, 4.5),
        ]),
        (50, [
            ("eEUS", PURPLE[0], "2 4", 0.18, 0.80, 3.5),
            ("AEUS", BLUE[0], "6 4", 0.16, 0.76, 4.0),
            ("Max-Coord", TEAL[0], "4 3", 0.16, 0.66, 4.5),
            ("Random", RED[0], None, 0.16, 0.60, 4.5),
        ]),
        (100, [
            ("eEUS", PURPLE[0], "2 4", 0.20, 0.74, 4.5),
            ("AEUS", BLUE[0], "6 4", 0.18, 0.70, 5.0),
            ("Max-Coord", TEAL[0], "4 3", 0.18, 0.60, 5.5),
            ("Random", RED[0], None, 0.18, 0.58, 4.5),
        ]),
    ]

    positions = [(105, 120), (445, 120), (105, 345), (445, 345)]
    for (x0, y0), (d, curves) in zip(positions, configs):
        p.extend(_mini_panel(x0, y0, 240, 155, d, curves))

    # axis labels
    p.append(text(375, 545, "成对比较次数", 8.5, BODY, 500, "middle"))
    p.append(text(60, 108, "效用", 8, BODY, 500))

    # legend
    legend = [
        ("eEUS", PURPLE[0], "2 4"),
        ("AEUS", BLUE[0], "6 4"),
        ("Max-Coord", TEAL[0], "4 3"),
        ("Random", RED[0], None),
    ]
    for i, (label, color, dash) in enumerate(legend):
        x = 115 + i * 145
        if dash:
            p.append(dashed_polyline(f"{x},{560} {x+34},{560}", color, 2, dash))
        else:
            p.append(line(x, 560, x + 34, 560, color, 2))
        p.append(text(x + 40, 564, label, 8.5, BODY, 500))

    p.append(footer("按论文图 1 的趋势重绘，不是精确数值；AEUS 与 eEUS 的差距随 d 增大而变大", 578))
    return "".join(p)


def _experiment_panel(x0, y0, w, h, y_max, y_ticks, curves, highlight=15):
    p = []
    p.append(rect(x0 - 48, y0 - 26, w + 82, h + 68, "#ffffff", GRID, 8))

    def px(t):
        return x0 + t / 16 * w

    def py(v):
        return y0 + h - v / y_max * h

    for v in y_ticks:
        p.append(line(x0, py(v), x0 + w, py(v), GRID, 1))
        p.append(text(x0 - 6, py(v) + 3, str(v), 7, MUTED, 400, "end"))
    for t in (0, 4, 8, 12, 16):
        p.append(text(px(t), y0 + h + 12, str(t), 7, MUTED, 400, "middle"))
    p.append(line(x0, y0, x0, y0 + h, LINE, 1.2))
    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))

    # 15th ranking marker
    p.append(line(px(highlight), y0, px(highlight), y0 + h, ORANGE[0], 1.2, dashed=True))
    p.append(text(px(highlight), y0 - 8, "第 15 次", 7.5, ORANGE[3], 600, "middle"))

    for label, color, dash, pts in curves:
        coords = " ".join(f"{px(t):.1f},{py(v):.1f}" for t, v in pts)
        if dash:
            p.append(dashed_polyline(coords, color, 2, dash))
        else:
            p.append(polyline(coords, color, 2))
    return p


def fig08_experiments():
    """Cancer treatment and mountain car result trends."""
    w, h = 750, 560
    p = [header(
        w, h,
        "两个基准：APRIL 都在第 15 次排序追平 IRL",
        "101 次重复的平均趋势；误差棒未画出",
    )]

    cancer = [
        ("IRL", TEAL[0], "5 4", [(1, 65), (2, 8), (4, 8), (8, 8), (12, 8), (15, 8)]),
        ("APRIL", RED[0], None, [
            (1, 60), (2, 50), (3, 40), (4, 30), (5, 24), (6, 20),
            (7, 17), (8, 15), (10, 13), (12, 12), (15, 11),
        ]),
        ("CMA-ES", BLUE[0], "2 4", [
            (1, 46), (2, 40), (4, 38), (6, 37), (8, 36), (10, 35),
            (12, 35), (15, 35),
        ]),
    ]
    p.extend(_experiment_panel(105, 125, 240, 155, 70, [0, 20, 40, 60], cancer))
    p.append(text(225, 350, "癌症治疗：肿瘤 + 毒性（越低越好）", 9, INK, 700, "middle"))
    p.append(text(225, 368, "σ_noise = 0；更高噪声时 CMA-ES 更差", 7.5, MUTED, 400, "middle"))

    mountain = [
        ("IRL", TEAL[0], "5 4", [
            (0, 950), (2, 950), (3, 900), (4, 700), (5, 300),
            (6, 180), (7, 150), (10, 145), (15, 140),
        ]),
        ("APRIL", RED[0], None, [
            (0, 950), (2, 920), (4, 880), (6, 800), (8, 650),
            (10, 450), (12, 300), (14, 200), (15, 160),
        ]),
        ("CMA-ES", BLUE[0], "2 4", [
            (0, 950), (2, 930), (4, 900), (6, 850), (8, 750),
            (10, 650), (12, 550), (14, 480), (15, 450),
        ]),
    ]
    p.extend(_experiment_panel(455, 125, 240, 155, 1200, [0, 400, 800, 1200], mountain))
    p.append(text(575, 350, "山地车：到达山顶的步数（越低越好）", 9, INK, 700, "middle"))
    p.append(text(575, 368, "确定性环境；CMA-ES 16 次内未追上", 7.5, MUTED, 400, "middle"))

    p.append(text(375, 408, "横轴：演示给专家的轨迹数（每轮一个排序比特）", 8.5, BODY, 500, "middle"))

    legend = [
        ("APRIL", RED[0], None),
        ("IRL", TEAL[0], "5 4"),
        ("CMA-ES", BLUE[0], "2 4"),
    ]
    for i, (label, color, dash) in enumerate(legend):
        x = 180 + i * 160
        if dash:
            p.append(dashed_polyline(f"{x},{438} {x+34},{438}", color, 2, dash))
        else:
            p.append(line(x, 438, x + 34, 438, color, 2))
        p.append(text(x + 40, 442, label, 8.5, BODY, 500))

    p.append(rect(70, 468, 610, 42, GRAY[1], GRAY[2], 8))
    p.append(text(375, 494, "读法：第 15 次时 APRIL 的均值接近 IRL；不是超过，也没有显著性检验", 9, BODY, 600, "middle"))

    p.append(footer("按论文图 2 / 图 3 的趋势重绘，不是精确数值；癌症图只画了 σ=0 的 CMA-ES", 548))
    return "".join(p)


def fig09_lineage():
    """Timeline from PPL to DPO."""
    w, h = 750, 470
    p = [header(
        w, h,
        "从 PPL 到 RLHF：偏好反馈的一条支线",
        "APRIL 把“主动问”放进偏好强化学习",
    )]

    p.append(line(55, 240, 700, 240, LINE, 2.5))

    nodes = [
        ("2011", "PPL", "偏好排序 + 策略搜索", BLUE),
        ("2012", "APRIL", "版本空间主动排序", ORANGE),
        ("2014", "PbF", "更复杂的策略学习", TEAL),
        ("2017", "DRLHP", "深度奖励模型 + 在线比较", PURPLE),
        ("2019", "Ziegler", "偏好微调语言模型", BLUE),
        ("2022", "InstructGPT", "RLHF 三步流程", TEAL),
        ("2023", "DPO", "绕过显式奖励模型", RED),
    ]
    xs = [75, 175, 275, 375, 475, 575, 675]
    for i, ((year, name, desc, color), x) in enumerate(zip(nodes, xs)):
        above = i % 2 == 0
        p.append(circle(x, 240, 7 if name != "APRIL" else 10,
                        color[1], color[0], 2.5 if name != "APRIL" else 3.5))
        if above:
            p.append(line(x, 230, x, 180, color[0], 1.4))
            p.append(text(x, 168, year, 9, MUTED, 600, "middle"))
            p.append(text(x, 148, name, 10, color[3], 700, "middle"))
            p.append(text(x, 130, desc, 7.5, BODY, 400, "middle"))
        else:
            p.append(line(x, 250, x, 300, color[0], 1.4))
            p.append(text(x, 316, year, 9, MUTED, 600, "middle"))
            p.append(text(x, 336, name, 10, color[3], 700, "middle"))
            p.append(text(x, 354, desc, 7.5, BODY, 400, "middle"))

    p.append(rect(55, 382, 640, 50, GRAY[1], GRAY[2], 8))
    p.append(text(375, 403, "APRIL 的具体技术（线性 RankSVM、手工行为特征）没有成为主流", 9, BODY, 600, "middle"))
    p.append(text(375, 422, "但“用少量比较驱动学习”的问题留了下来", 9, BLUE[3], 600, "middle"))

    p.append(footer("一条线是方法，一条线是问题；APRIL 更多属于后者", 456))
    return "".join(p)


FIGURES = {
    "fig01-problem-space.svg": fig01_problem_space,
    "fig02-ppl-loop.svg": fig02_ppl_loop,
    "fig03-two-spaces.svg": fig03_two_spaces,
    "fig04-behavioral-features.svg": fig04_behavioral_features,
    "fig05-eus.svg": fig05_eus,
    "fig06-aeus.svg": fig06_aeus,
    "fig07-benchmark.svg": fig07_benchmark,
    "fig08-experiments.svg": fig08_experiments,
    "fig09-lineage.svg": fig09_lineage,
}


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, builder in FIGURES.items():
        path = IMG_DIR / name
        path.write_text(builder(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
