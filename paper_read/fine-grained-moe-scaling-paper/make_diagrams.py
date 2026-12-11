#!/usr/bin/env python3
"""Generate the seven diagrams for the fine-grained MoE scaling-law article.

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
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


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


def path(d, color=LINE, width=2, marker=None, dashed=False, fill="none"):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def circle(x, y, r, fill, stroke="#ffffff", width=1.2):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{width}"/>'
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
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def squares(x, y, n, size, gap, active, fill, stroke, active_fill, active_stroke,
            cols=None, rx=2):
    out = []
    cols = cols or n
    for i in range(n):
        cx = x + (i % cols) * (size + gap)
        cy = y + (i // cols) * (size + gap)
        is_active = i in active
        out.append(rect(
            cx, cy, size, size,
            active_fill if is_active else fill,
            active_stroke if is_active else stroke,
            rx,
        ))
    return "".join(out)


def fig01():
    w, h = 750, 430
    p = [header(w, h, "两个默认假设，一次重新比较",
                "Clark 等人固定 D 与专家大小；本文让 D、G 随算力预算一起变")]

    # left card
    p.append(rect(20, 92, 340, 190, "#ffffff", GRAY[2], 10))
    p.append(rect(20, 92, 340, 6, GRAY[0], None, 3))
    p.append(text(34, 120, "Clark et al. 2022", 13, INK, 700))
    left_rows = [
        ("训练 token D", "固定 130B"),
        ("专家大小", "固定 = FFN（G=1）"),
        ("N 增大时", "两边都欠训练"),
        ("结论", "MoE 优势在大模型上消失"),
    ]
    for i, (k, v) in enumerate(left_rows):
        y = 148 + i * 31
        p.append(text(34, y, k, 9.6, MUTED, 500))
        p.append(text(130, y, v, 10.4, BODY, 600 if i == 3 else 400))

    # right card
    p.append(rect(390, 92, 340, 190, "#ffffff", BLUE[2], 10))
    p.append(rect(390, 92, 340, 6, BLUE[0], None, 3))
    p.append(text(404, 120, "本文 2024", 13, INK, 700))
    right_rows = [
        ("训练 token D", "随算力预算优化"),
        ("专家大小", "可变粒度 G"),
        ("比较方式", "同 FLOPs，各自取最优"),
        ("结论", "MoE 始终更省，差距扩大"),
    ]
    for i, (k, v) in enumerate(right_rows):
        y = 148 + i * 31
        p.append(text(404, y, k, 9.6, MUTED, 500))
        p.append(text(500, y, v, 10.4, BLUE[3] if i == 3 else BODY,
                      600 if i == 3 else 400))

    # bottom stats
    stats = [
        (20, "20×", "10²⁰ FLOPs 时的算力节省", BLUE),
        (255, "40×+", "10²⁵ FLOPs 之后的算力节省", TEAL),
        (490, "≈2×", "G=1 相对最优 G 的 FLOPs 代价", ORANGE),
    ]
    for x, big, note, color in stats:
        p.append(rect(x, 306, 220, 70, color[1], color[2], 9))
        p.append(text(x + 12, 336, big, 18, color[3], 700))
        p.append(text(x + 12, 357, note, 8.6, BODY, 400))

    p.append(text(375, 400, "关键不是「MoE 好不好」，而是「在什么约束下、和谁比」", 10.4, INK, 600, "middle"))
    p.append(footer("本文的 always 有四个限定：同 FLOPs、双方最优、拟合范围内、以损失为目标", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "粒度 G：切细专家，激活数同步变大",
                "E=64 固定；总专家参数 64×FFN、激活 1×FFN 不变")]

    rows = [
        (100, "G=1", "64 个 1.0 专家 · top-1", 16, 16, 3, {0}, 16),
        (195, "G=8", "512 个 0.125 专家 · top-8", 32, 7, 2,
         {1, 5, 9, 13, 17, 21, 25, 29}, 32),
        (290, "G=16", "1024 个 0.0625 专家 · top-16", 64, 4, 1,
         {1, 6, 11, 16, 21, 26, 31, 36, 41, 46, 51, 56, 2, 7, 12, 17}, 64),
    ]
    for y, label, note, n, size, gap, active, cols in rows:
        p.append(text(20, y + 18, label, 12, INK, 700))
        p.append(text(20, y + 36, note, 8.4, MUTED, 400))
        color = BLUE if label != "G=8" else TEAL
        p.append(squares(200, y, n, size, gap, active,
                         GRAY[1], GRAY[2], color[1], color[0], cols=cols))
        p.append(text(200 + cols * (size + gap) + 8, y + 14,
                      "示意", 7.6, MUTED, 400))

    # right formula panel
    p.append(rect(570, 92, 160, 222, GRAY[1], GRAY[2], 10))
    p.append(text(582, 116, "记账", 10.5, INK, 700))
    p.append(text(582, 140, "G = d_ff / d_expert", 9.2, BODY, 600))
    p.append(text(582, 160, "N_expert = G · E", 9.2, BODY, 600))
    p.append(text(582, 180, "E = 64", 9.2, BODY, 400))
    p.append(text(582, 200, "激活专家 = 1 FFN", 9.2, BODY, 400))
    p.append(text(582, 220, "总专家 = 64 FFN", 9.2, BODY, 400))
    p.append(text(582, 246, "路由开销 ∝ G", 9.2, RED[3], 700))
    p.append(text(582, 264, "粒度收益 ∝ G^-0.58", 9.2, TEAL[3], 700))
    p.append(text(582, 290, "两者相抵，", 8.6, MUTED, 400))
    p.append(text(582, 305, "存在最优 G", 8.6, MUTED, 600))

    p.append(text(20, 356, "同一个 token 仍然只花 1 个 FFN 的激活算力；变的是这 1 个 FFN 由 1 个、8 个还是 16 个专家拼出来。", 9.6, BODY, 400))
    p.append(text(20, 374, "总专家参数始终是 64 个 FFN；这就是「不增加预算，只改变分配方式」。", 9.6, INK, 600))
    p.append(footer("G 在本论文里同时是切分倍数和每 token 激活的专家数；不要和 DeepSeekMoE 的 m、K 直接换算", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "三条经验规律，拼出一个联合公式",
                "固定 N、D 看 G；固定 G 看 N、D；再看 D 与 G 有没有交互")]

    panels = [(20, "(a) 损失 vs 粒度"), (265, "(b) 损失 vs 参数"), (510, "(c) 数据收益 vs 粒度")]

    # panel a: log-log straight line
    x0, y0, pw, ph = 55, 112, 165, 220
    p.append(text(panels[0][0], 102, panels[0][1], 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i, g in enumerate([1, 2, 4, 8, 16]):
        x = x0 + i / 4 * pw
        p.append(text(x, y0 + ph + 16, str(g), 8.0, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "G（log）", 8.2, MUTED, 400, "middle"))
    p.append(text(x0 - 8, y0 + 10, "L−c", 8.2, MUTED, 400, "end"))
    pts = [(0, 0.92), (1, 0.72), (2, 0.52), (3, 0.34), (4, 0.18)]
    for i in range(4):
        xa = x0 + pts[i][0] / 4 * pw
        ya = y0 + (1 - pts[i][1]) * ph
        xb = x0 + pts[i + 1][0] / 4 * pw
        yb = y0 + (1 - pts[i + 1][1]) * ph
        p.append(line(xa, ya, xb, yb, BLUE[0], 2.2))
    for gx, gy in pts:
        p.append(circle(x0 + gx / 4 * pw, y0 + (1 - gy) * ph, 3.2, BLUE[0]))
    p.append(text(x0 + 8, y0 + 20, "斜率 ≈ −γ", 8.2, BLUE[3], 600))
    p.append(text(x0 + 8, y0 + 36, "γ ≈ 0.58", 8.2, BLUE[3], 600))

    # panel b: loss vs N, three D curves
    x0, y0, pw, ph = 300, 112, 165, 220
    p.append(text(panels[1][0], 102, panels[1][1], 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i, label in enumerate(["10⁷", "10⁸", "10⁹"]):
        x = x0 + i / 2 * pw
        p.append(text(x, y0 + ph + 16, label, 8.0, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "总参数 N（log）", 8.2, MUTED, 400, "middle"))
    p.append(text(x0 - 8, y0 + 10, "Loss", 8.2, MUTED, 400, "end"))
    curves = [
        ("16B", 3.65, TEAL[0]),
        ("33B", 3.45, ORANGE[0]),
        ("66B", 3.25, PURPLE[0]),
    ]
    for j, (label, start, color) in enumerate(curves):
        pts = []
        for i in range(5):
            x = x0 + i / 4 * pw
            y = y0 + ph - (start - 2.90) / 0.90 * ph + i * 5
            pts.append((x, y))
        p.append(path("M " + " L ".join(f"{x},{y}" for x, y in pts), color, 2.0))
        xe, ye = pts[-1]
        p.append(text(xe - 4, ye - 6, label, 8.0, color, 600, "end"))
    p.append(text(x0 + 8, y0 + 20, "每个 G 都", 8.2, MUTED, 400))
    p.append(text(x0 + 8, y0 + 34, "服从幂律", 8.2, MUTED, 400))

    # panel c: data gain flat across G
    x0, y0, pw, ph = 545, 112, 165, 220
    p.append(text(panels[2][0], 102, panels[2][1], 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i, g in enumerate([1, 2, 4, 8, 16]):
        x = x0 + i / 4 * pw
        p.append(text(x, y0 + ph + 16, str(g), 8.0, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "G", 8.2, MUTED, 400, "middle"))
    p.append(text(x0 - 8, y0 + 10, "ΔLoss", 8.2, MUTED, 400, "end"))
    vals = [0.19, 0.20, 0.205, 0.21, 0.20]
    pts = []
    for i, v in enumerate(vals):
        x = x0 + i / 4 * pw
        y = y0 + ph - v / 0.5 * ph
        pts.append((x, y))
    p.append(path("M " + " L ".join(f"{x},{y}" for x, y in pts), TEAL[0], 2.2))
    for x, y in pts:
        p.append(circle(x, y, 3.0, TEAL[0]))
    p.append(text(x0 + 8, y0 + 24, "16B → 66B", 8.2, TEAL[3], 600))
    p.append(text(x0 + 8, y0 + 38, "收益几乎不变", 8.2, TEAL[3], 600))

    # bottom formula
    p.append(rect(20, 372, 710, 34, BLUE[1], BLUE[2], 8))
    p.append(text(30, 393, "L(N, D, G) = c + (a + g / G^γ) / N^α + b / D^β", 11.2, BLUE[3], 700))
    p.append(text(470, 393, "γ≈0.58  α≈0.115  β≈0.147", 9.0, BODY, 400))

    p.append(footer("三条规律分别给出：粒度项、参数/数据项、以及「可以分开」的许可", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "联合公式的拟合（示意）",
                "三组训练 token、五个模型大小、G=1–16；论文 RMSE=0.015")]

    panels = [
        (20, 100, "16B token"),
        (265, 100, "33B token"),
        (510, 100, "66B token"),
    ]
    colors = [BLUE[0], TEAL[0], ORANGE[0], PURPLE[0], RED[0]]
    labels = ["64×3M", "64×7M", "64×13M", "64×25M", "64×49M"]
    for pi, (px, py, title) in enumerate(panels):
        x0, y0, pw, ph = px + 35, 130, 180, 210
        p.append(text(px, py - 8, title, 10.0, INK, 700))
        p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
        p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
        for i, g in enumerate([1, 2, 4, 8, 16]):
            x = x0 + i / 4 * pw
            p.append(text(x, y0 + ph + 15, str(g), 7.6, MUTED, 400, "middle"))
        p.append(text(x0 + pw / 2, y0 + ph + 30, "G", 7.8, MUTED, 400, "middle"))
        p.append(text(x0 - 6, y0 + 9, "Loss", 7.8, MUTED, 400, "end"))
        for ci, (color, label) in enumerate(zip(colors, labels)):
            base = 3.78 - pi * 0.12 - ci * 0.10
            pts = []
            for i in range(5):
                x = x0 + i / 4 * pw
                loss = base - 0.05 * i
                y = y0 + ph - (loss - 2.70) / 1.40 * ph
                pts.append((x, y))
            p.append(path("M " + " L ".join(f"{x},{y}" for x, y in pts), color, 1.8))
            # points slightly off the line to suggest fit
            for i, (x, y) in enumerate(pts):
                p.append(circle(x + (1.2 if i % 2 else -1.2),
                                y - (1.0 if i % 3 else 0.5),
                                2.2, color, "#ffffff", 0.8))
        p.append(text(x0 + 6, y0 + 16, "实线=拟合", 7.2, MUTED, 400))

    # legend
    p.append(rect(20, 370, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(32, 392, "模型大小：", 8.6, MUTED, 600))
    for i, (color, label) in enumerate(zip(colors, labels)):
        cx = 110 + i * 95
        p.append(circle(cx, 387, 3.2, color))
        p.append(text(cx + 7, 392, label, 8.2, BODY, 400))

    p.append(footer("示意重绘：曲线形状与相对位置按论文 Figure 4；具体数值请查原文", 420))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(w, h, "FLOPs 最优 ≠ 墙钟最优",
                "N=64×7M、D=66B：G=8 的墙钟最好；G=16 的路由开销吃掉了收益")]

    # left: loss vs gpu hours
    x0, y0, pw, ph = 65, 120, 330, 210
    p.append(text(20, 105, "训练损失 vs GPU-hours", 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i in range(0, 101, 20):
        x = x0 + i / 100 * pw
        p.append(text(x, y0 + ph + 16, str(i), 7.8, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "GPU-hours", 8.2, MUTED, 400, "middle"))
    p.append(text(x0 - 8, y0 + 10, "Loss", 8.2, MUTED, 400, "end"))
    curves = [
        ("G=1", 3.95, 3.52, GRAY[0]),
        ("G=2", 3.90, 3.45, PURPLE[0]),
        ("G=4", 3.85, 3.38, ORANGE[0]),
        ("G=8", 3.80, 3.30, TEAL[0]),
        ("G=16", 3.82, 3.33, RED[0]),
    ]
    for idx, (label, start, floor, color) in enumerate(curves):
        pts = []
        for i in range(21):
            t = i / 20
            loss = floor + (start - floor) * math.exp(-2.6 * t)
            x = x0 + t * pw
            y = y0 + ph - (loss - 3.15) / 0.90 * ph
            pts.append((x, y))
        p.append(path("M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts), color, 1.8))
        p.append(text(x0 + pw + 8, y0 + 16 + idx * 15, label, 7.8, color, 600))
    p.append(text(x0 + 8, y0 + 20, "G=8 最低", 8.4, TEAL[3], 700))
    p.append(text(x0 + 8, y0 + 35, "G=16 反而回升", 8.4, RED[3], 600))
    p.append(text(x0 + pw - 6, y0 + ph - 8, "示意重绘", 7.4, MUTED, 400, "end"))

    # right: routing share bars
    x0, y0, pw, ph = 505, 130, 220, 190
    p.append(text(470, 105, "路由项占每 token FLOPs 的比例", 10.2, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    groups = [
        ("d=384", [("G=8", 20.6, TEAL), ("G=16", 34.1, RED)]),
        ("d=4096", [("G=8", 2.37, TEAL), ("G=16", 4.64, RED)]),
    ]
    for gi, (gname, bars) in enumerate(groups):
        gx = x0 + 45 + gi * 105
        p.append(text(gx + 20, y0 + ph + 18, gname, 8.2, MUTED, 600, "middle"))
        for bi, (label, pct, color) in enumerate(bars):
            bh = pct / 40 * ph
            bx = gx + bi * 35
            p.append(rect(bx, y0 + ph - bh, 24, bh, color[1], color[0], 3))
            p.append(text(bx + 12, y0 + ph - bh - 5, f"{pct:.1f}%", 7.4, color[3], 700, "middle"))
            p.append(text(bx + 12, y0 + ph + 34, label, 7.2, BODY, 400, "middle"))
    for tick in [0, 10, 20, 30, 40]:
        y = y0 + ph - tick / 40 * ph
        p.append(line(x0 - 3, y, x0, y, LINE, 1.0))
        p.append(text(x0 - 6, y + 3, f"{tick}%", 7.0, MUTED, 400, "end"))
    p.append(text(470, 365, "d_model 越小、G 越大，路由越贵。", 8.8, BODY, 400))
    p.append(text(470, 381, "大模型能摊薄路由，小模型不能。", 8.8, BODY, 600))

    p.append(footer("FLOPs 模型只算路由计算，不含 all-to-all、显存带宽和 kernel 效率；系统最优通常更低", 420))
    return "".join(p)


def fig06():
    w, h = 750, 430
    p = [header(w, h, "预算越大，最优 G 越细",
                "按论文 Table 2 的 64×N_act 记法；总参数 ≈ 43× 激活参数")]

    xs = [100e6, 1e9, 3e9, 7e9, 70e9, 300e9, 1e12]
    labels = ["100M", "1B", "3B", "7B", "70B", "300B", "1T"]
    gs = [8, 16, 16, 32, 32, 64, 64]
    dn = [43.7, 28.9, 24.3, 19.7, 13.4, 9.87, 7.94]

    # panel a: G step
    x0, y0, pw, ph = 70, 125, 300, 205
    p.append(text(20, 105, "(a) 最优粒度 G", 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i, label in enumerate(labels):
        x = x0 + (i + 0.5) / len(labels) * pw
        p.append(text(x, y0 + ph + 16, label, 7.6, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "激活参数 N_act（按规模排序）", 8.0, MUTED, 400, "middle"))
    for tick in [0, 16, 32, 48, 64]:
        y = y0 + ph - tick / 70 * ph
        p.append(line(x0 - 3, y, x0, y, LINE, 1.0))
        p.append(text(x0 - 6, y + 3, str(tick), 7.2, MUTED, 400, "end"))
    pts = []
    for i, g in enumerate(gs):
        x = x0 + (i + 0.5) / len(labels) * pw
        y = y0 + ph - g / 70 * ph
        pts.append((x, y))
    for i in range(len(pts) - 1):
        xa, ya = pts[i]
        xb, yb = pts[i + 1]
        p.append(line(xa, ya, xb, ya, BLUE[0], 2.0))
        p.append(line(xb, ya, xb, yb, BLUE[0], 2.0))
    for x, y in pts:
        p.append(circle(x, y, 3.4, BLUE[0]))
    p.append(text(x0 + 8, y0 + 18, "8 → 16 → 32 → 64", 8.2, BLUE[3], 600))

    # panel b: D/Nact
    x0, y0, pw, ph = 445, 125, 280, 205
    p.append(text(395, 105, "(b) 每个激活参数配多少 token", 10.6, INK, 700))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for i, label in enumerate(labels):
        x = x0 + (i + 0.5) / len(labels) * pw
        p.append(text(x, y0 + ph + 16, label, 7.4, MUTED, 400, "middle"))
    for tick in [0, 20, 40]:
        y = y0 + ph - tick / 50 * ph
        p.append(line(x0 - 3, y, x0, y, LINE, 1.0))
        p.append(text(x0 - 6, y + 3, str(tick), 7.2, MUTED, 400, "end"))
    y20 = y0 + ph - 20 / 50 * ph
    p.append(line(x0, y20, x0 + pw, y20, GRAY[0], 1.4, dashed=True))
    p.append(text(x0 + pw - 4, y20 - 6, "Chinchilla 20", 7.6, GRAY[3], 600, "end"))
    pts = []
    for i, v in enumerate(dn):
        x = x0 + (i + 0.5) / len(labels) * pw
        y = y0 + ph - v / 50 * ph
        pts.append((x, y))
    p.append(path("M " + " L ".join(f"{x:.1f},{y:.1f}" for x, y in pts), TEAL[0], 2.2))
    for x, y in pts:
        p.append(circle(x, y, 3.2, TEAL[0]))
    p.append(text(x0 + pw - 8, y0 + 18, "越大的模型，", 8.0, TEAL[3], 600, "end"))
    p.append(text(x0 + pw - 8, y0 + 32, "每个激活参数配的数据越少", 8.0, TEAL[3], 600, "end"))

    p.append(rect(20, 366, 710, 40, ORANGE[1], ORANGE[2], 8))
    p.append(text(32, 384, "E=64 时，总非嵌入参数 ≈ 43×激活参数；64×1T 是 1T 激活、约 43T 总参数", 9.4, ORANGE[3], 700))
    p.append(text(32, 399, "所以这张表是 FLOPs 最优，不是显存可行；E 本身要按目标显存选", 8.6, BODY, 400))

    p.append(footer("100M 激活点对应约 4.3B 总参数，已略高于实验最大的 3.7B；再往右都是外推", 420))
    return "".join(p)


def fig07():
    w, h = 750, 430
    p = [header(w, h, "算力最优前沿：MoE 始终在稠密下方",
                "实线为 MoE，虚线为稠密；颜色表示该预算下的最优 G")]

    x0, y0, pw, ph = 70, 115, 620, 230
    # axes
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for e in range(18, 27, 2):
        x = x0 + (e - 18) / 8 * pw
        p.append(line(x, y0 + ph, x, y0 + ph + 4, LINE, 1.0))
        p.append(text(x, y0 + ph + 18, f"10^{e}", 8.0, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 35, "FLOPs", 8.4, MUTED, 400, "middle"))
    for loss in [1.5, 1.8, 2.2, 2.7, 3.3, 4.1]:
        y = y0 + ph - (loss - 1.3) / 2.9 * ph
        p.append(line(x0 - 4, y, x0, y, LINE, 1.0))
        p.append(text(x0 - 8, y + 3, f"{loss:.1f}", 7.6, MUTED, 400, "end"))
    p.append(text(x0 - 34, y0 - 12, "Loss", 8.4, MUTED, 400))

    def tx(e):
        return x0 + (e - 18) / 8 * pw

    def ty(loss):
        return y0 + ph - (loss - 1.3) / 2.9 * ph

    # dense dashed
    dense = [(18, 3.95), (19, 3.55), (20, 3.28), (21, 2.98), (22, 2.66),
             (23, 2.35), (24, 2.06), (25, 1.80), (26, 1.58)]
    p.append(path("M " + " L ".join(f"{tx(e):.1f},{ty(v):.1f}" for e, v in dense),
                  GRAY[0], 2.0, dashed=True))

    # MoE points from Table 2
    points = [
        (18.47, 3.133, 8), (20.29, 2.491, 16), (21.15, 2.245, 16),
        (21.81, 2.076, 32), (23.62, 1.694, 32), (24.76, 1.503, 64),
        (25.70, 1.367, 64),
    ]
    gcolors = {8: BLUE[0], 16: ORANGE[0], 32: GREEN[0], 64: RED[0]}
    for i in range(len(points) - 1):
        e1, l1, g1 = points[i]
        e2, l2, g2 = points[i + 1]
        p.append(line(tx(e1), ty(l1), tx(e2), ty(l2), gcolors.get(g1, BLUE[0]), 2.6))
    for e, l, g in points:
        p.append(circle(tx(e), ty(l), 4.0, gcolors.get(g, BLUE[0])))
        p.append(text(tx(e), ty(l) - 9, f"G={g}", 7.4, gcolors.get(g, BLUE[0]), 700, "middle"))

    # annotations
    p.append(rect(tx(20) - 30, ty(3.28) - 44, 128, 28, BLUE[1], BLUE[2], 6))
    p.append(text(tx(20) - 22, ty(3.28) - 25, "10²⁰：稠密多花 20×", 7.8, BLUE[3], 700))
    p.append(rect(tx(25) - 92, 150, 150, 28, TEAL[1], TEAL[2], 6))
    p.append(text(tx(25) - 84, 169, "10²⁵ 之后：>40×", 7.8, TEAL[3], 700))

    # legend
    p.append(text(90, 395, "MoE 最优点", 8.6, INK, 600))
    for i, g in enumerate([8, 16, 32, 64]):
        cx = 175 + i * 70
        p.append(circle(cx, 392, 3.4, gcolors[g]))
        p.append(text(cx + 7, 395, f"G={g}", 8.0, BODY, 400))
    p.append(line(450, 392, 480, 392, GRAY[0], 2.0, dashed=True))
    p.append(text(486, 395, "稠密", 8.0, BODY, 400))

    p.append(footer("按论文 Figure 1 重绘；点是 Table 2 的算力最优点。10²⁰ 之后的部分全是 scaling law 外推", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-problem": fig01,
        "fig02-granularity": fig02,
        "fig03-laws": fig03,
        "fig04-fit": fig04,
        "fig05-wallclock": fig05,
        "fig06-budget": fig06,
        "fig07-frontier": fig07,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
