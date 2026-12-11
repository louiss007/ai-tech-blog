#!/usr/bin/env python3
"""Generate the six diagrams for the Switch Transformer article.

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
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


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
    {text(width / 2, 38, title, 23, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def panel(x, y, w, h, title, color, fill="#f8fafc"):
    return (
        rect(x, y, w, h, fill, GRID[2], 10)
        + text(x + w / 2, y + 26, title, 10.5, color[3], 700, "middle")
    )


def unique_colors(n=16):
    return [f"hsl({(i * 23) % 360},68%,88%)" for i in range(n)]


def grid4(x, y, colors, cell=13, gap=2):
    out = []
    for r in range(4):
        for c in range(4):
            out.append(
                rect(x + c * (cell + gap), y + r * (cell + gap),
                     cell, cell, colors[r * 4 + c], "#ffffff", 2)
            )
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01_switch_routing():
    """Standard block vs Switch block with top-1 routing."""
    w, h = 750, 560
    p = [header(w, h, "Switch 层：每个 token 只选一个专家",
                "标准 Transformer 块 vs Switch 块；top-1 路由，输出乘门控值")]

    # left panel
    p.append(panel(24, 92, 330, 420, "标准 Transformer 块", GRAY))
    cx = 189
    p.append(rect(62, 140, 254, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 161, "输入 x", 9, BLUE[3], 600, "middle"))
    p.append(rect(62, 196, 254, 46, TEAL[1], TEAL[2], 7))
    p.append(text(cx, 224, "Multi-Head Attention", 9, TEAL[3], 700, "middle"))
    p.append(text(72, 188, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(62, 276, 254, 52, PURPLE[1], PURPLE[2], 7))
    p.append(text(cx, 298, "Feed Forward", 9, PURPLE[3], 700, "middle"))
    p.append(text(cx, 314, "（稠密，所有 token 共用）", 7, MUTED, 400, "middle"))
    p.append(text(72, 268, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(62, 364, 254, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 385, "输出 y", 9, BLUE[3], 600, "middle"))
    for y1, y2 in ((172, 194), (242, 274), (328, 362)):
        p.append(line(cx, y1, cx, y2, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(48, 304, "N×", 9, GRAY[3], 700, "middle"))
    p.append(text(cx, 430, "每层 FFN 只有一套参数", 7.5, MUTED, 500, "middle"))
    p.append(text(cx, 448, "参数与每 token FLOPs 绑定", 7.5, RED[3], 500, "middle"))

    # right panel
    p.append(panel(396, 92, 330, 420, "Switch 块（top-1）", ORANGE))
    cx2 = 561
    p.append(rect(426, 140, 270, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 161, "输入 x1, x2", 9, BLUE[3], 600, "middle"))
    p.append(rect(426, 196, 270, 40, TEAL[1], TEAL[2], 7))
    p.append(text(cx2, 221, "Multi-Head Attention", 9, TEAL[3], 700, "middle"))
    p.append(rect(426, 250, 270, 34, GREEN[1], GREEN[2], 7))
    p.append(text(cx2, 271, "Router: softmax(W_r · x) → top-1", 8.5, GREEN[3], 700, "middle"))

    expert_x = [429, 497, 565, 633]
    sublabels = {1: "x1 · p=0.65", 2: "x2 · p=0.80"}
    for i, x in enumerate(expert_x):
        p.append(rect(x, 306, 60, 54, ORANGE[1], ORANGE[0], 7))
        p.append(text(x + 30, 328, f"E{i + 1}", 9, ORANGE[3], 700, "middle"))
        p.append(text(x + 30, 344, sublabels.get(i, "专家"),
                      6.4 if i in sublabels else 7,
                      ORANGE[3] if i in sublabels else MUTED,
                      600 if i in sublabels else 400, "middle"))
    # router to experts: two active solid, two dashed
    for i, x in enumerate(expert_x):
        active = i in (1, 2)
        p.append(line(x + 30, 284, x + 30, 304,
                      ORANGE[0] if active else GRAY[2], 2.2 if active else 1.2,
                      dashed=not active,
                      marker="arrow-orange" if active else None))

    p.append(rect(426, 386, 270, 30, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 406, "y = p_i · E_i(x)", 8.5, BLUE[3], 700, "middle"))
    for i, x in enumerate(expert_x):
        active = i in (1, 2)
        p.append(line(x + 30, 360, x + 30, 384,
                      ORANGE[0] if active else GRAY[2], 1.8 if active else 1.1,
                      dashed=not active,
                      marker="arrow-orange" if active else None))
    p.append(text(cx2, 430, "每个 token 只激活 1 个专家", 7.5, MUTED, 500, "middle"))
    p.append(text(cx2, 448, "其余专家这次前向不计算", 7.5, ORANGE[3], 500, "middle"))

    p.append(footer("top-1 把路由计算、专家容量和跨设备通信都砍半；代价是负载均衡要靠容量因子和辅助损失", 536))
    return "".join(p)


def fig02_capacity():
    """Router scores, capacity factor, overflow, residual."""
    w, h = 750, 580
    p = [header(w, h, "容量因子与 token 溢出",
                "专家容量 = (每批 token 数 / 专家数) × 容量因子；溢出 token 走残差")]

    # left: router table
    p.append(panel(24, 92, 350, 400, "路由器打分（6 个 token，3 个专家）", TEAL))
    cols = [40, 110, 200, 290]
    heads = ["token", "E1", "E2", "E3"]
    for x, label in zip(cols, heads):
        p.append(text(x + 24, 142, label, 8, TEAL[3], 700, "middle"))
    rows = [
        ("t1", 0.65, 0.20, 0.15),
        ("t2", 0.10, 0.75, 0.15),
        ("t3", 0.30, 0.55, 0.15),
        ("t4", 0.20, 0.15, 0.65),
        ("t5", 0.80, 0.10, 0.10),
        ("t6", 0.15, 0.70, 0.15),
    ]
    for r, (name, a, b, c) in enumerate(rows):
        y = 162 + r * 40
        p.append(rect(40, y, 308, 32, "#ffffff", GRID[2], 5))
        p.append(text(64, y + 21, name, 8, BODY, 600, "middle"))
        vals = [a, b, c]
        top = max(range(3), key=lambda i: vals[i])
        for i, v in enumerate(vals):
            cx = cols[i + 1] + 24
            if i == top:
                p.append(rect(cols[i + 1] + 4, y + 5, 40, 22, ORANGE[1], ORANGE[0], 4))
                p.append(text(cx, y + 21, f"{v:.2f}", 8.5, ORANGE[3], 700, "middle"))
            else:
                p.append(text(cx, y + 21, f"{v:.2f}", 8, MUTED, 400, "middle"))
    p.append(text(199, 424, "高亮 = top-1；E1 收到 2 个，E2 收到 3 个，E3 收到 1 个", 7.2, BODY, 500, "middle"))
    p.append(text(199, 442, "cf=1.0 时每个专家容量 2；E2 的 t6 溢出", 7.2, RED[3], 600, "middle"))

    # right: capacity factor comparison
    p.append(panel(390, 92, 336, 400, "容量因子 1.0 vs 1.5", ORANGE))
    p.append(text(558, 144, "cf = 1.0：C = 2", 9, BLUE[3], 700, "middle"))
    p.append(text(558, 160, "省显存，负载不均时丢 token", 6.8, MUTED, 400, "middle"))

    # cf=1.0 expert slots
    def expert_slots(x0, y0, cap, labels, color):
        out = []
        for e in range(3):
            x = x0 + e * 46
            out.append(rect(x, y0, 38, 18 * cap + 8, "#ffffff", GRAY[2], 5))
            out.append(text(x + 19, y0 - 6, f"E{e + 1}", 7, color[3], 700, "middle"))
            for s in range(cap):
                yy = y0 + 4 + s * 18
                if s < len(labels[e]):
                    out.append(rect(x + 4, yy, 30, 14, color[1], color[0], 3))
                    out.append(text(x + 19, yy + 11, labels[e][s], 6.5, color[3], 600, "middle"))
                else:
                    out.append(rect(x + 4, yy, 30, 14, "#f1f5f9", GRAY[2], 3))
                    out.append(text(x + 19, yy + 11, "空", 6.2, MUTED, 400, "middle"))
        return "".join(out)

    p.append(expert_slots(420, 190, 2, [["t1", "t5"], ["t2", "t3"], ["t4"]], BLUE))
    # overflow arrow
    p.append(text(510, 252, "t6 溢出", 6.8, RED[3], 700, "middle"))
    p.append(line(536, 248, 560, 270, RED[0], 1.6, dashed=True, marker="arrow-red"))
    p.append(rect(564, 262, 80, 24, "#ffffff", RED[0], 5))
    p.append(text(604, 278, "残差 → 下一层", 6.4, RED[3], 600, "middle"))
    p.append(text(558, 310, "t6 不经过 Switch 层", 6.8, MUTED, 500, "middle"))

    p.append(text(558, 342, "cf = 1.5：C = 3", 9, GREEN[3], 700, "middle"))
    p.append(text(558, 358, "多留缓冲，padding 和通信更贵", 6.8, MUTED, 400, "middle"))
    p.append(expert_slots(420, 392, 3, [["t1", "t5"], ["t2", "t3", "t6"], ["t4"]], GREEN))
    p.append(text(558, 472, "所有 token 都被处理；空槽是浪费", 6.8, GREEN[3], 600, "middle"))

    # bottom takeaway
    p.append(rect(40, 506, 670, 44, "#ffffff", GRID[2], 8))
    p.append(text(56, 524, "辅助损失：α · N · Σ f_i · P_i，α = 10⁻²；f_i 不可微，P_i 可微，用 P_i 把梯度传回路由器。", 7.5, BODY, 600))
    p.append(text(56, 540, "容量是硬约束，辅助损失是软约束；两者一起用，才能把丢弃率压到 1% 以下。", 7.5, MUTED, 400))

    p.append(footer("容量因子越大，溢出越少，但计算和通信越浪费；容量因子越小，越省显存，但越容易丢 token", 568))
    return "".join(p)


def fig03_scaling():
    """Experts vs test loss, and sample efficiency."""
    w, h = 750, 570
    p = [header(w, h, "同样的每 token FLOPs，更多专家",
                "参数 223M → 14.7B；测试损失 6.0 → 4.8；64 专家在 60k 步追平 T5-Base 的 450k 步")]

    # left: params vs loss
    p.append(panel(24, 92, 350, 400, "参数 vs 测试损失（固定 FLOPs/token）", BLUE))
    x0, x1 = 78, 344
    y0, y1 = 400, 150

    def sx(pv):
        return x0 + (math.log10(pv) - math.log10(2.2e8)) / (math.log10(1.5e10) - math.log10(2.2e8)) * (x1 - x0)

    def sy(v):
        return y0 - (v - 4.7) / 1.4 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (4.8, 5.0, 5.2, 5.4, 5.6, 5.8, 6.0):
        p.append(text(x0 - 8, sy(v) + 3, f"{v:.1f}", 6.8, MUTED, 400, "end"))
    for pv, label in ((2.23e8, "0.2B"), (1e9, "1B"), (1e10, "10B")):
        p.append(text(sx(pv), y0 + 16, label, 6.8, MUTED, 400, "middle"))
    p.append(text(210, 428, "总参数（对数刻度）", 7, MUTED, 400, "middle"))

    points = [
        (2.23e8, 6.00, "T5-Base"),
        (4.5e8, 5.92, "2e"),
        (9.0e8, 5.82, "4e"),
        (1.8e9, 5.68, "8e"),
        (3.7e9, 5.48, "16e"),
        (7.4e9, 5.22, "32e"),
        (1.47e10, 4.98, "256e"),
    ]
    pts = " ".join(f"{sx(pv):.1f},{sy(v):.1f}" for pv, v, _ in points)
    p.append(polyline(pts, BLUE[0], 2.4))
    for pv, v, label in points:
        p.append(circle(sx(pv), sy(v), 4.2, BLUE[0]))
        if label in ("T5-Base", "8e", "16e"):
            p.append(text(sx(pv), sy(v) - 10, label, 6.8, BLUE[3], 600, "middle"))
        elif label == "256e":
            p.append(text(sx(pv), sy(v) + 16, label, 6.8, BLUE[3], 600, "middle"))
    p.append(text(210, 460, "参数 223M → 14.7B；测试损失 6.0 → 4.8", 7.2, BLUE[3], 600, "middle"))

    # right: sample efficiency
    p.append(panel(390, 92, 336, 400, "负对数困惑度 vs 训练步数", ORANGE))
    rx0, rx1 = 430, 700
    ry0, ry1 = 400, 160

    def rx(step):
        return rx0 + step / 4.5e5 * (rx1 - rx0)

    def ry(v):
        return ry0 - (v - 1.2) / 0.8 * (ry0 - ry1)

    p.append(line(rx0, ry0, rx1, ry0, GRAY[0], 1.2))
    p.append(line(rx0, ry0, rx0, ry1, GRAY[0], 1.2))
    for v in (1.2, 1.4, 1.6, 1.8, 2.0):
        p.append(text(rx0 - 8, ry(v) + 3, f"{v:.1f}", 6.8, MUTED, 400, "end"))
    for s, label in ((0, "0"), (1e5, "1e5"), (2e5, "2e5"), (3e5, "3e5"), (4.5e5, "4.5e5")):
        p.append(text(rx(s), ry0 + 16, label, 6.8, MUTED, 400, "middle"))
    p.append(text(565, 428, "训练步数", 7, MUTED, 400, "middle"))

    curves = [
        ("T5-Base", GRAY[0], [(0, 2.00), (1e5, 1.90), (2e5, 1.80), (3e5, 1.72), (4e5, 1.67), (4.5e5, 1.65)]),
        ("16e", TEAL[0], [(0, 2.00), (1e5, 1.82), (2e5, 1.70), (3e5, 1.62), (4e5, 1.56), (4.5e5, 1.54)]),
        ("32e", BLUE[0], [(0, 1.99), (1e5, 1.76), (2e5, 1.64), (3e5, 1.56), (4e5, 1.51), (4.5e5, 1.49)]),
        ("64e", ORANGE[0], [(0, 1.98), (3e4, 1.78), (6e4, 1.65), (1e5, 1.58), (2e5, 1.50), (3e5, 1.46), (4e5, 1.43), (4.5e5, 1.41)]),
        ("128e", RED[0], [(0, 1.97), (3e4, 1.74), (6e4, 1.62), (1e5, 1.55), (2e5, 1.47), (3e5, 1.43), (4e5, 1.40), (4.5e5, 1.38)]),
    ]
    for name, color, pts in curves:
        p.append(polyline(" ".join(f"{rx(s):.1f},{ry(v):.1f}" for s, v in pts), color, 2.0))
    # legend
    for i, (name, color, _) in enumerate(curves):
        lx = 442 + i * 48
        p.append(line(lx, 444, lx + 14, 444, color, 2.2))
        p.append(text(lx + 18, 447, name, 6.2, MUTED, 500))
    # 7.5x annotation
    p.append(line(rx(6e4), ry(1.65), rx(4.5e5), ry(1.65), RED[0], 1.4, dashed=True))
    p.append(text(rx(6e4), ry(1.65) - 14, "64e：60k 步", 6.6, RED[3], 700))
    p.append(text(rx(4.5e5), ry(1.65) - 14, "T5-Base：450k 步", 6.6, GRAY[3], 700, "end"))
    p.append(text(565, 468, "同一质量，步数 7.5×", 7.2, RED[3], 700, "middle"))

    p.append(rect(40, 510, 670, 34, "#ffffff", GRID[2], 8))
    p.append(text(56, 532, "专家数是扩展效率最高的维度：每 token 仍只算 1 个专家，路由器多出来的成本是 O(d_model × 专家数)。", 7.2, BODY, 600))

    p.append(footer("固定每 token FLOPs 时，参数本身就是一个独立的扩展轴；但专家数收益会递减", 558))
    return "".join(p)


def fig04_speedup():
    """Wall-clock speedup vs T5-Base and T5-Large."""
    w, h = 750, 520
    p = [header(w, h, "墙钟时间：7× 与 2.5×",
                "固定计算预算和训练时间；64 专家 Switch-Base 约 1/7 时间追平 T5-Base")]

    x0, x1 = 90, 690
    y0, y1 = 410, 150

    def sx(t):
        return x0 + t / 350 * (x1 - x0)

    def sy(v):
        return y0 - (v - 1.2) / 0.8 * (y0 - y1)

    p.append(rect(24, 92, 702, 380, "#f8fafc", GRID[2], 10))
    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (1.2, 1.4, 1.6, 1.8, 2.0):
        p.append(text(x0 - 10, sy(v) + 3, f"{v:.1f}", 7, MUTED, 400, "end"))
    for t in (50, 100, 150, 200, 250, 300, 350):
        p.append(text(sx(t), y0 + 18, str(t), 7, MUTED, 400, "middle"))
    p.append(text(390, 440, "训练时间（相对单位）", 7.5, MUTED, 400, "middle"))
    p.append(
        f'<text x="30" y="280" font-size="7.5" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 30 280)">负对数困惑度</text>'
    )

    curves = [
        ("T5-Base", GRAY[0], [(0, 2.00), (50, 1.93), (100, 1.86), (150, 1.79), (200, 1.73), (250, 1.68), (300, 1.64), (350, 1.61)]),
        ("T5-Large", PURPLE[0], [(0, 2.00), (50, 1.84), (100, 1.71), (150, 1.62), (200, 1.55), (250, 1.50), (300, 1.46), (350, 1.43)]),
        ("Switch-Base 64e", ORANGE[0], [(0, 1.98), (25, 1.75), (50, 1.62), (75, 1.55), (100, 1.50), (150, 1.44), (200, 1.40), (250, 1.37), (300, 1.35), (350, 1.33)]),
    ]
    for name, color, pts in curves:
        p.append(polyline(" ".join(f"{sx(t):.1f},{sy(v):.1f}" for t, v in pts), color, 2.6))
    # legend
    for i, (name, color, _) in enumerate(curves):
        lx = 180 + i * 180
        p.append(line(lx, 130, lx + 20, 130, color, 2.6))
        p.append(text(lx + 26, 133, name, 7, MUTED, 600))
    # 7x annotation: T5-Base at 350 vs Switch at 50
    p.append(line(sx(50), sy(1.61), sx(350), sy(1.61), RED[0], 1.4, dashed=True))
    p.append(text(sx(50) + 4, sy(1.61) - 8, "同一质量", 6.8, RED[3], 700))
    p.append(text(sx(220), sy(1.61) - 14, "7×：350 → 50", 7.2, RED[3], 700, "middle"))
    # 2.5x vs Large
    p.append(line(sx(100), sy(1.50), sx(250), sy(1.50), GREEN[0], 1.4, dashed=True))
    p.append(text(sx(175), sy(1.50) - 8, "2.5×：250 → 100", 7.2, GREEN[3], 700, "middle"))
    p.append(text(390, 470, "T5-Large 每 token 多用 3.5× FLOPs，Switch-Base 仍然更快", 7.2, BODY, 600, "middle"))

    p.append(footer("7× 是这套实现、64 专家、32 张 TPUv3 下的预训练墙钟结果；不是所有设置都 7×", 504))
    return "".join(p)


def fig05_parallelism():
    """Five partitioning strategies on a 4x4 core grid."""
    w, h = 750, 590
    p = [header(w, h, "五种并行切法：数据、模型、专家",
                "16 个核心；上排权重怎么分，下排数据怎么分；同色表示复制或相同分片")]

    unique = unique_colors(16)
    replicated = [GRAY[2]] * 16
    block = []
    for r in range(4):
        for c in range(4):
            block.append(unique[((r // 2) * 2 + (c // 2))])
    # 4 colors for 2x2 blocks
    block = [unique[0] if (r < 2 and c < 2) else
             unique[1] if (r < 2 and c >= 2) else
             unique[2] if (r >= 2 and c < 2) else unique[3]
             for r in range(4) for c in range(4)]

    strategies = [
        ("数据并行", replicated, unique, "无通信", "梯度 AllReduce", BLUE),
        ("模型并行", unique, replicated, "每层 AllReduce", "权重切开", PURPLE),
        ("模型+数据", block, block, "AllReduce", "2×2 切块", TEAL),
        ("专家+数据", unique, unique, "AllToAll", "专家=核心", ORANGE),
        ("专家+模型+数据", unique, block, "AllToAll", "+ AllReduce", RED),
    ]

    pw = 134
    gap = 8
    x_start = 20
    for i, (name, wcolors, dcolors, comm, sub, color) in enumerate(strategies):
        x = x_start + i * (pw + gap)
        p.append(rect(x, 92, pw, 430, "#f8fafc", GRID[2], 9))
        # title split into two lines if long
        if len(name) > 5:
            p.append(text(x + pw / 2, 116, name[:3], 9, color[3], 700, "middle"))
            p.append(text(x + pw / 2, 132, name[3:], 9, color[3], 700, "middle"))
        else:
            p.append(text(x + pw / 2, 120, name, 9, color[3], 700, "middle"))

        gx = x + (pw - 58) / 2
        p.append(text(x + pw / 2, 166, "权重", 7.5, MUTED, 600, "middle"))
        p.append(grid4(gx, 176, wcolors, cell=13, gap=2))
        p.append(text(x + pw / 2, 252, "数据", 7.5, MUTED, 600, "middle"))
        p.append(grid4(gx, 262, dcolors, cell=13, gap=2))

        p.append(text(x + pw / 2, 356, comm, 7.5, color[3], 700, "middle"))
        p.append(text(x + pw / 2, 374, sub, 6.6, MUTED, 400, "middle"))
        nval = [16, 1, 4, 16, 4][i]
        mval = [1, 16, 4, 1, 4][i]
        p.append(text(x + pw / 2, 400, f"n={nval}", 6.5, MUTED, 400, "middle"))
        p.append(text(x + pw / 2, 416, f"m={mval}", 6.5, MUTED, 400, "middle"))

    # bottom note
    p.append(rect(40, 536, 670, 36, "#ffffff", GRID[2], 8))
    p.append(text(56, 558, "专家并行把 E 个专家放到 n 个核心：总参数随设备数增长，每张卡的权重和激活保持固定；代价是每层两次 AllToAll。", 7.2, BODY, 600))

    p.append(footer("数据并行只在 step 末通信；模型并行每层 AllReduce；专家并行每层 AllToAll；三者可以叠加", 580))
    return "".join(p)


def fig06_lineage():
    """GShard -> Switch -> GLaM / ST-MoE / DeepSeek."""
    w, h = 750, 550
    p = [header(w, h, "从 GShard 到 Switch 及后续",
                "路由从 top-2 简化成 top-1；后续沿专家粒度、负载均衡、精度继续演化")]

    # row 1: routing / scale
    p.append(text(40, 100, "路由与规模", 10, BLUE[3], 700))
    row1 = [
        (40, "GShard 2020", ["top-2 路由", "600B 总参数"], BLUE),
        (220, "Switch 2021", ["top-1 路由", "1.6T 总参数"], ORANGE),
        (400, "GLaM 2022", ["top-2 路由", "1.2T / 97B 激活"], TEAL),
        (580, "DeepSeek-V3 2024", ["top-k + 共享专家", "671B / 37B 激活"], PURPLE),
    ]
    for x, title, lines, color in row1:
        p.append(rect(x, 116, 150, 66, color[1], color[2], 8))
        p.append(text(x + 75, 140, title, 8.2, color[3], 700, "middle"))
        p.append(text(x + 75, 156, lines[0], 7, MUTED, 400, "middle"))
        p.append(text(x + 75, 171, lines[1], 7, MUTED, 400, "middle"))
    for x in (190, 370, 550):
        p.append(line(x, 149, x + 28, 149, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(text(205, 200, "简化路由", 6.8, ORANGE[3], 600, "middle"))
    p.append(text(385, 200, "回到 top-k，但用更多专家", 6.8, TEAL[3], 600, "middle"))
    p.append(text(565, 200, "细粒度 + 共享", 6.8, PURPLE[3], 600, "middle"))

    # row 2: load balancing / expert granularity
    p.append(text(40, 250, "负载均衡与专家粒度", 10, GREEN[3], 700))
    row2 = [
        (40, "aux loss", ["Switch 2021", "可微 P_i 软均衡"], GREEN),
        (220, "router z-loss", ["ST-MoE 2022", "269B，稳定路由"], TEAL),
        (400, "细粒度 + 共享", ["DeepSeekMoE 2024", "16B / 145B"], ORANGE),
        (580, "aux-loss-free", ["DeepSeek-V3 2024", "偏置调整，不放进损失"], PURPLE),
    ]
    for x, title, lines, color in row2:
        p.append(rect(x, 266, 150, 66, color[1], color[2], 8))
        p.append(text(x + 75, 290, title, 8.2, color[3], 700, "middle"))
        p.append(text(x + 75, 306, lines[0], 7, MUTED, 400, "middle"))
        p.append(text(x + 75, 321, lines[1], 7, MUTED, 400, "middle"))
    for x in (190, 370, 550):
        p.append(line(x, 299, x + 28, 299, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(text(115, 350, "从“软约束”开始", 6.8, GREEN[3], 600, "middle"))
    p.append(text(295, 350, "加正则稳定路由", 6.8, TEAL[3], 600, "middle"))
    p.append(text(475, 350, "专家更细，激活更高", 6.8, ORANGE[3], 600, "middle"))
    p.append(text(655, 350, "均衡从损失里拿出来", 6.8, PURPLE[3], 600, "middle"))

    # connecting arrows between rows
    p.append(line(295, 216, 295, 262, ORANGE[0], 1.4, dashed=True, marker="arrow-orange"))
    p.append(line(475, 216, 475, 262, TEAL[0], 1.4, dashed=True, marker="arrow-teal"))

    # bottom takeaway
    p.append(rect(40, 392, 670, 78, "#ffffff", GRID[2], 8))
    p.append(text(56, 414, "Switch 的贡献不是“发明 MoE”，而是把路由简化到足够便宜：top-1 让路由计算、专家容量和通信同时减半。", 7.6, BODY, 600))
    p.append(text(56, 434, "后续路线不是简单回到 top-2，而是用更细的专家、更大的 k 和更稳的均衡，把“激活参数”做上去。", 7.4, MUTED, 400))
    p.append(text(56, 454, "不变的是那条主线：总参数与每 token 计算解耦，用通信换容量。", 7.4, ORANGE[3], 600))

    p.append(footer("top-1 是起点，不是终点；今天的大 MoE 仍然沿用 Switch 的容量、辅助损失和专家并行骨架", 528))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-switch-routing": fig01_switch_routing,
        "fig02-capacity": fig02_capacity,
        "fig03-scaling": fig03_scaling,
        "fig04-speedup": fig04_speedup,
        "fig05-parallelism": fig05_parallelism,
        "fig06-lineage": fig06_lineage,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
