#!/usr/bin/env python3
"""Generate the six diagrams for the Sparse Upcycling article.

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


def axisframe(x0, y0, x1, y1):
    return (
        line(x0, y0, x1, y0, GRAY[0], 1.2)
        + line(x0, y0, x0, y1, GRAY[0], 1.2)
    )


def ylabels(x0, sy, values, fmt="{:.0f}"):
    out = []
    for v in values:
        out.append(text(x0 - 8, sy(v) + 3, fmt.format(v), 6.8, MUTED, 400, "end"))
    return "".join(out)


def xlabels(x0, sx, values, labels, y):
    out = []
    for v, lab in zip(values, labels):
        out.append(text(sx(v), y, lab, 6.8, MUTED, 400, "middle"))
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01_upcycling_surgery():
    """Dense block vs upcycled MoE block."""
    w, h = 750, 590
    p = [header(w, h, "upcycling 的模型手术",
                "复制稠密检查点；把部分 MLP 展开成 E 个复制专家；路由器随机初始化")]

    # left: dense block
    p.append(panel(24, 92, 330, 410, "原始稠密块", GRAY))
    cx = 189
    p.append(rect(62, 138, 254, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 159, "输入 x", 9, BLUE[3], 600, "middle"))
    p.append(rect(62, 192, 254, 44, TEAL[1], TEAL[2], 7))
    p.append(text(cx, 219, "Multi-Head Attention", 9, TEAL[3], 700, "middle"))
    p.append(text(72, 184, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(62, 270, 254, 70, PURPLE[1], PURPLE[2], 7))
    p.append(text(cx, 298, "MLP", 10, PURPLE[3], 700, "middle"))
    p.append(text(cx, 316, "一套参数，所有 token 共用", 7.5, MUTED, 400, "middle"))
    p.append(text(72, 262, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(62, 378, 254, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 399, "输出 y", 9, BLUE[3], 600, "middle"))
    for y1, y2 in ((170, 190), (236, 268), (340, 376)):
        p.append(line(cx, y1, cx, y2, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(cx, 442, "参数与每 token 计算绑定", 7.5, RED[3], 600, "middle"))
    p.append(text(cx, 460, "想加容量，就得加每 token 算力", 7.2, MUTED, 400, "middle"))

    # right: upcycled MoE block
    p.append(panel(396, 92, 330, 410, "upcycled MoE 块", ORANGE))
    cx2 = 561
    p.append(rect(424, 138, 274, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 159, "输入 x", 9, BLUE[3], 600, "middle"))
    p.append(rect(424, 192, 274, 40, TEAL[1], TEAL[2], 7))
    p.append(text(cx2, 217, "Multi-Head Attention（复制）", 8.5, TEAL[3], 700, "middle"))
    p.append(rect(424, 246, 274, 32, GREEN[1], GREEN[2], 7))
    p.append(text(cx2, 267, "Router（随机初始化）", 8.5, GREEN[3], 700, "middle"))

    expert_x = [430, 498, 566, 634]
    for i, x in enumerate(expert_x):
        p.append(rect(x, 300, 58, 56, ORANGE[1], ORANGE[0], 7))
        p.append(text(x + 29, 322, f"E{i + 1}", 9, ORANGE[3], 700, "middle"))
        p.append(text(x + 29, 338, "MLP 拷贝", 6.4, MUTED, 400, "middle"))
        p.append(text(x + 29, 350, "同权重", 6.2, ORANGE[3], 600, "middle"))
    for i, x in enumerate(expert_x):
        p.append(line(x + 29, 280, x + 29, 298, ORANGE[0], 1.6,
                      dashed=True, marker="arrow-orange"))
    p.append(rect(424, 372, 274, 28, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 391, "加权求和 y = Σ p_i · E_i(x)", 8.5, BLUE[3], 700, "middle"))
    for i, x in enumerate(expert_x):
        p.append(line(x + 29, 358, x + 29, 370, ORANGE[0], 1.4,
                      dashed=True, marker="arrow-orange"))
    p.append(rect(424, 418, 274, 30, "#ffffff", GRID[2], 7))
    p.append(text(cx2, 438, "注意力 / LayerNorm / embedding 原样复制", 6.8, TEAL[3], 600, "middle"))

    # bottom takeaway
    p.append(rect(40, 514, 670, 40, "#ffffff", GRID[2], 8))
    p.append(text(56, 532, "只有被选中的 MLP 层被展开；其余参数全部复制。总参数随专家数增长，每 token 计算由容量因子控制。", 7.4, BODY, 600))
    p.append(text(56, 547, "初始掉点主要来自路由：没被任何专家选中的 token，以及 combine 权重未归一化的 token。", 7.4, MUTED, 400))

    p.append(footer("每个专家都是原 MLP 的一份拷贝；路由器没有现成权重，只能从零学", 572))
    return "".join(p)


def fig02_expert_choice():
    """Top-K (row-wise) vs Expert Choice (column-wise) on a toy matrix."""
    w, h = 750, 590
    p = [header(w, h, "Top-K 与 Expert Choice：谁选谁",
                "同一个路由矩阵；Top-K 每行选专家，Expert Choice 每列选 token")]

    rows = ["t1", "t2", "t3", "t4", "t5", "t6"]
    cols = ["e1", "e2", "e3", "e4"]
    vals = [
        [0.60, 0.20, 0.10, 0.10],
        [0.10, 0.55, 0.25, 0.10],
        [0.20, 0.15, 0.50, 0.15],
        [0.15, 0.10, 0.15, 0.60],
        [0.10, 0.60, 0.20, 0.10],
        [0.25, 0.10, 0.15, 0.50],
    ]

    cell_w, cell_h, gap = 44, 30, 3
    grid_w = 4 * cell_w + 3 * gap
    grid_h = 6 * cell_h + 5 * gap

    def draw_matrix(x0, y0, highlights, color):
        out = []
        for j, name in enumerate(cols):
            out.append(text(x0 + j * (cell_w + gap) + cell_w / 2, y0 - 8,
                            name, 7.5, color[3], 700, "middle"))
        for i, name in enumerate(rows):
            yy = y0 + i * (cell_h + gap)
            out.append(text(x0 - 12, yy + cell_h / 2 + 2, name, 7, MUTED, 500, "end"))
            for j in range(4):
                xx = x0 + j * (cell_w + gap)
                on = (i, j) in highlights
                fill = color[1] if on else "#ffffff"
                stroke = color[0] if on else GRID[2]
                out.append(rect(xx, yy, cell_w, cell_h, fill, stroke, 4))
                out.append(text(xx + cell_w / 2, yy + cell_h / 2 + 3,
                                f"{vals[i][j]:.2f}", 7.2,
                                color[3] if on else MUTED, 700 if on else 400, "middle"))
        return "".join(out)

    # left: Top-K K=1
    p.append(panel(24, 92, 340, 420, "Top-K：每个 token 选 1 个专家", ORANGE))
    lx = 24 + (340 - grid_w) / 2 + 10
    ly = 160
    row_top = {(i, max(range(4), key=lambda j: vals[i][j])) for i in range(6)}
    p.append(draw_matrix(lx, ly, row_top, ORANGE))
    p.append(text(194, 392, "每行高亮最大的 1 个", 7.2, ORANGE[3], 600, "middle"))
    p.append(text(194, 410, "6 个 token，共 6 次分配", 7.2, MUTED, 400, "middle"))
    p.append(text(194, 428, "负载不均时只能丢 token 或加辅助损失", 7, RED[3], 600, "middle"))

    # right: Expert Choice C=1 (T=2 in this toy example)
    p.append(panel(386, 92, 340, 420, "Expert Choice：每个专家选 2 个 token", TEAL))
    rx = 386 + (340 - grid_w) / 2 + 10
    ry = 160
    col_top = set()
    for j in range(4):
        order = sorted(range(6), key=lambda i: vals[i][j], reverse=True)
        for i in order[:2]:
            col_top.add((i, j))
    p.append(draw_matrix(rx, ry, col_top, TEAL))
    p.append(text(556, 392, "每列高亮最大的 2 个（T ≈ n/E）", 7.2, TEAL[3], 600, "middle"))
    p.append(text(556, 410, "每个专家恰好 2 个 token", 7.2, MUTED, 400, "middle"))
    p.append(text(556, 428, "t2 被 2 个专家选中；没有 token 被落下", 6.8, TEAL[3], 600, "middle"))

    # bottom takeaway
    p.append(rect(40, 502, 670, 52, "#ffffff", GRID[2], 8))
    p.append(text(56, 520, "Top-K 保证每个 token 恰好 k 个专家；Expert Choice 保证每个专家恰好 T 个 token。", 7.4, BODY, 600))
    p.append(text(56, 536, "代价是 EC 的 token 可能被 0 个或多个专家选中；容量因子 C 和归一化用来控制这种不均衡。", 7.4, MUTED, 400))

    p.append(footer("示例取整：n=6、E=4、C=1 时 T=1.5，这里按 2 处理；真实训练中 T 由 C·(n/E) 决定", 574))
    return "".join(p)


def fig03_quality_cost():
    """Quality vs extra pretraining time, vision and language."""
    w, h = 750, 570
    p = [header(w, h, "同样的额外预算，upcycling 斜率更陡",
                "质量 vs 额外预训练时间；横轴是相对原始稠密训练成本的百分比")]

    # left: vision
    p.append(panel(24, 92, 340, 400, "视觉：JFT Precision@1", ORANGE))
    x0, x1 = 80, 344
    y0, y1 = 434, 160

    def sx(v):
        return x0 + v / 100 * (x1 - x0)

    def sy(v):
        return y0 - (v - 44) / 12 * (y0 - y1)

    p.append(axisframe(x0, y0, x1, y1))
    p.append(ylabels(x0, sy, [44, 46, 48, 50, 52, 54, 56]))
    p.append(xlabels(x0, sx, [0, 25, 50, 75, 100], ["0", "25", "50", "75", "100"], y0 + 17))
    p.append(text(212, 458, "额外预训练时间（%）", 7, MUTED, 400, "middle"))

    dense = [(0, 46.67), (20, 47.15), (40, 47.65), (58, 48.12), (80, 48.55), (100, 48.95)]
    up = [(0, 46.67), (13, 47.81), (30, 49.6), (60, 51.2), (95, 52.59), (100, 52.8)]
    p.append(line(x0, sy(46.67), x1, sy(46.67), GRAY[0], 1.2, dashed=True))
    p.append(text(x0 + 3, sy(46.67) - 5, "原检查点", 6.4, GRAY[3], 600))
    p.append(polyline(" ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in dense), GRAY[0], 2.4))
    p.append(polyline(" ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in up), ORANGE[0], 2.6))
    for a, b in dense:
        p.append(circle(sx(a), sy(b), 3, GRAY[0]))
    for a, b in up:
        p.append(circle(sx(a), sy(b), 3, ORANGE[0]))

    # +1 point: dense 58%, upcycling 13%
    p.append(line(sx(13), sy(47.81), sx(58), sy(47.81), RED[0], 1.3, dashed=True))
    p.append(text(sx(13) + 3, sy(47.81) - 7, "upcycling +13%", 6.4, ORANGE[3], 700))
    p.append(text(sx(58), sy(47.81) + 12, "稠密 +58%", 6.4, GRAY[3], 700, "middle"))
    p.append(text(sx(50), sy(47.81) - 8, "同样 +1 点", 6.4, RED[3], 700, "middle"))

    # legend
    p.append(line(96, 404, 112, 404, GRAY[0], 2.4))
    p.append(text(116, 407, "稠密继续训练", 6.4, MUTED, 600))
    p.append(line(196, 404, 212, 404, ORANGE[0], 2.6))
    p.append(text(216, 407, "upcycling", 6.4, MUTED, 600))

    # right: language
    p.append(panel(386, 92, 340, 400, "语言：C4 准确率", TEAL))
    rx0, rx1 = 442, 706
    ry0, ry1 = 434, 160

    def rsx(v):
        return rx0 + v / 120 * (rx1 - rx0)

    def rsy(v):
        return ry0 - (v - 67) / 9 * (ry0 - ry1)

    p.append(axisframe(rx0, ry0, rx1, ry1))
    p.append(ylabels(rx0, rsy, [67, 68, 69, 70, 71, 72, 73, 74, 75]))
    p.append(xlabels(rx0, rsx, [0, 30, 60, 90, 120], ["0", "30", "60", "90", "120"], ry0 + 17))
    p.append(text(574, 458, "额外预训练时间（%）", 7, MUTED, 400, "middle"))

    ldense = [(0, 67.97), (20, 68.1), (40, 68.2), (60, 68.33), (80, 68.45), (100, 68.53), (120, 68.6)]
    lup = [(0, 67.97), (20, 69.0), (40, 69.5), (61, 69.78), (91, 70.22), (120, 70.6)]
    p.append(polyline(" ".join(f"{rsx(a):.1f},{rsy(b):.1f}" for a, b in ldense), GRAY[0], 2.4))
    p.append(polyline(" ".join(f"{rsx(a):.1f},{rsy(b):.1f}" for a, b in lup), TEAL[0], 2.6))
    for a, b in ldense:
        p.append(circle(rsx(a), rsy(b), 3, GRAY[0]))
    for a, b in lup:
        p.append(circle(rsx(a), rsy(b), 3, TEAL[0]))
    p.append(line(rsx(50), ry1, rsx(50), ry0, RED[0], 1.2, dashed=True))
    p.append(text(rsx(50) + 4, ry1 + 14, "约 50% 沉没成本", 6.4, RED[3], 700))

    # bottom takeaway
    p.append(rect(40, 508, 670, 44, "#ffffff", GRID[2], 8))
    p.append(text(56, 526, "upcycling 的曲线在相同额外时间下更高：复用稠密权重，让追加的算力更快变成质量。", 7.4, BODY, 600))
    p.append(text(56, 542, "锚点来自 Table 4 / Table 5；曲线形状是示意，不是逐点训练日志。", 7.2, MUTED, 400))

    p.append(footer("不是“总算力减半”：原始稠密预训练的成本已经沉没，横轴只计追加的那一段", 566))
    return "".join(p)


def fig04_vs_scratch():
    """Upcycling vs MoE from scratch vs dense upcycling."""
    w, h = 750, 540
    p = [header(w, h, "upcycling、从零训练与 dense upcycling",
                "语言 C4 准确率 vs 额外预训练时间；从零训练的 MoE 要约 120% 才追平")]

    x0, x1 = 92, 692
    y0, y1 = 448, 150

    def sx(v):
        return x0 + v / 120 * (x1 - x0)

    def sy(v):
        return y0 - (v - 66.5) / 4.5 * (y0 - y1)

    p.append(rect(24, 92, 702, 400, "#f8fafc", GRID[2], 10))
    p.append(axisframe(x0, y0, x1, y1))
    p.append(ylabels(x0, sy, [67, 68, 69, 70, 71], "{:.0f}"))
    p.append(xlabels(x0, sx, [0, 30, 60, 90, 120], ["0", "30", "60", "90", "120"], y0 + 18))
    p.append(text(392, 482, "额外预训练时间（相对原始稠密成本）", 7.5, MUTED, 400, "middle"))

    curves = [
        ("稠密继续训练", GRAY[0], [(0, 67.97), (40, 68.2), (60, 68.33), (100, 68.53), (120, 68.6)]),
        ("从零训练 MoE", GREEN[0], [(0, 66.8), (20, 67.6), (61, 69.52), (91, 70.12), (120, 70.55)]),
        ("dense upcycling", PURPLE[0], [(0, 67.97), (20, 68.3), (40, 68.6), (60, 68.85), (100, 69.05)]),
        ("sparse upcycling", ORANGE[0], [(0, 67.97), (20, 69.0), (61, 69.78), (91, 70.22), (120, 70.55)]),
    ]
    for name, color, pts in curves:
        p.append(polyline(" ".join(f"{sx(a):.1f},{sy(b):.1f}" for a, b in pts), color, 2.6))
        for a, b in pts:
            p.append(circle(sx(a), sy(b), 3.2, color))

    # legend
    for i, (name, color, _) in enumerate(curves):
        lx = 96 + i * 160
        p.append(line(lx, 126, lx + 20, 126, color, 2.6))
        p.append(text(lx + 25, 129, name, 7, MUTED, 600))

    # crossover annotation
    p.append(line(sx(120), y1, sx(120), y0, RED[0], 1.2, dashed=True))
    p.append(text(sx(120) - 6, sy(70.9), "约 120% 追平", 6.8, RED[3], 700, "end"))
    p.append(text(sx(60), sy(67.2), "dense upcycling 始终低于 sparse", 6.8, PURPLE[3], 600, "middle"))

    p.append(rect(40, 508, 670, 30, "#ffffff", GRID[2], 8))
    p.append(text(56, 528, "预算 > 100% 时从零训练可能更划算；预算 < 100% 时 upcycling 更有效。", 7.4, BODY, 600))

    p.append(footer("曲线为示意，锚点来自论文 Figure 4、Figure 5 与 Table 5 的文字描述", 550))
    return "".join(p)


def fig05_ablations():
    """Three design knobs: capacity factor, experts, MoE layers."""
    w, h = 750, 540
    p = [header(w, h, "三个旋钮：容量因子、专家数、MoE 层数",
                "消融趋势；每条曲线都是“质量 vs 计算”的折中，具体数值见附录 B")]

    # panel 1: capacity factor
    p.append(panel(24, 92, 226, 380, "容量因子 C", TEAL))
    x0, x1, y0, y1 = 72, 238, 410, 170

    def c_sx(v):
        return x0 + (v - 1) / 4 * (x1 - x0)

    def c_sy(v):
        return y0 - (v - 0.975) / 0.035 * (y0 - y1)

    p.append(axisframe(x0, y0, x1, y1))
    p.append(ylabels(x0, c_sy, [0.98, 0.99, 1.00], "{:.2f}"))
    p.append(xlabels(x0, c_sx, [1, 2, 3, 4, 5], ["1", "2", "3", "4", "5"], y0 + 16))
    p.append(text(155, 438, "容量因子", 7, MUTED, 400, "middle"))
    cpts = [(1, 0.986), (2, 1.000), (3, 0.997), (4, 0.991), (5, 0.984)]
    p.append(polyline(" ".join(f"{c_sx(a):.1f},{c_sy(b):.1f}" for a, b in cpts), TEAL[0], 2.4))
    for a, b in cpts:
        p.append(circle(c_sx(a), c_sy(b), 3.2, TEAL[0]))
    p.append(circle(c_sx(2), c_sy(1.0), 5.2, "#ffffff", TEAL[0], 2))
    p.append(text(c_sx(2), c_sy(1.0) - 10, "C=2", 6.6, TEAL[3], 700, "middle"))
    p.append(text(137, 458, "按训练时间，C=2 是甜点", 6.6, TEAL[3], 600, "middle"))

    # panel 2: number of experts
    p.append(panel(262, 92, 226, 380, "专家数", ORANGE))
    ex0, ex1, ey0, ey1 = 310, 474, 410, 170
    experts = [2, 4, 8, 16, 32, 64, 128]
    e_vals = [48.6, 49.3, 50.1, 50.8, 51.5, 52.0, 52.4]

    def e_sx(i):
        return ex0 + i / 6 * (ex1 - ex0)

    def e_sy(v):
        return ey0 - (v - 48) / 5 * (ey0 - ey1)

    p.append(axisframe(ex0, ey0, ex1, ey1))
    p.append(ylabels(ex0, e_sy, [48, 50, 52], "{:.0f}"))
    for i, lab in enumerate(["2", "8", "32", "128"]):
        idx = [0, 2, 4, 6][i]
        p.append(text(e_sx(idx), ey0 + 16, lab, 6.6, MUTED, 400, "middle"))
    p.append(text(392, 438, "专家数（对数刻度）", 7, MUTED, 400, "middle"))
    p.append(polyline(" ".join(f"{e_sx(i):.1f},{e_sy(v):.1f}" for i, v in enumerate(e_vals)),
                      ORANGE[0], 2.4))
    for i, v in enumerate(e_vals):
        p.append(circle(e_sx(i), e_sy(v), 3.2, ORANGE[0]))
    p.append(text(392, 458, "上游稳步上升，下游递减", 6.6, ORANGE[3], 600, "middle"))

    # panel 3: number of MoE layers
    p.append(panel(500, 92, 226, 380, "MoE 层数（Last-N）", PURPLE))
    lx0, lx1, ly0, ly1 = 548, 712, 410, 170
    layer_vals = [73.4, 73.9, 74.4, 74.9, 75.3, 75.5, 75.4, 75.2, 74.9, 74.5, 74.0]

    def l_sx(i):
        return lx0 + i / 10 * (lx1 - lx0)

    def l_sy(v):
        return ly0 - (v - 73) / 3 * (ly0 - ly1)

    p.append(axisframe(lx0, ly0, lx1, ly1))
    p.append(ylabels(lx0, l_sy, [73, 74, 75], "{:.0f}"))
    for i, lab in enumerate(["1", "3", "6", "9", "11"]):
        idx = [0, 2, 5, 8, 10][i]
        p.append(text(l_sx(idx), ly0 + 16, lab, 6.6, MUTED, 400, "middle"))
    p.append(text(630, 438, "最后 N 层做 MoE", 7, MUTED, 400, "middle"))
    p.append(polyline(" ".join(f"{l_sx(i):.1f},{l_sy(v):.1f}" for i, v in enumerate(layer_vals)),
                      PURPLE[0], 2.4))
    for i, v in enumerate(layer_vals):
        p.append(circle(l_sx(i), l_sy(v), 3.2, PURPLE[0]))
    p.append(circle(l_sx(5), l_sy(75.5), 5.2, "#ffffff", PURPLE[0], 2))
    p.append(text(l_sx(5), l_sy(75.5) - 10, "40–50%", 6.6, PURPLE[3], 700, "middle"))
    p.append(text(630, 458, "太多层变慢，初始掉点更大", 6.6, PURPLE[3], 600, "middle"))

    p.append(rect(40, 494, 670, 30, "#ffffff", GRID[2], 8))
    p.append(text(56, 514, "三个旋钮都在“容量”与“计算/稳定性”之间权衡；没有一组设置对所有预算最优。", 7.4, BODY, 600))

    p.append(footer("曲线为示意；趋势来自论文附录 B.2、B.3、B.4 的文字与坐标", 532))
    return "".join(p)


def fig06_lineage():
    """Dense checkpoint -> upcycling -> follow-ups, plus MoE lineage."""
    w, h = 750, 580
    p = [header(w, h, "upcycling 在 MoE 谱系里的位置",
                "从稠密检查点出发，向上承接稀疏路由，向后延伸到复用检查点的后续工作")]

    # top flow
    top = [
        (40, "稠密检查点", ["T5 / ViT", "已训练好"], BLUE),
        (218, "模型手术", ["复制非 MLP 参数", "展开 MLP + 路由"], TEAL),
        (396, "稀疏 MoE", ["E 个复制专家", "参数随 E 增长"], ORANGE),
        (574, "继续训练", ["原 batch / LR", "每 token 计算受控"], GREEN),
    ]
    for x, title, lines, color in top:
        p.append(rect(x, 100, 152, 74, color[1], color[2], 8))
        p.append(text(x + 76, 124, title, 9.2, color[3], 700, "middle"))
        p.append(text(x + 76, 142, lines[0], 6.9, MUTED, 400, "middle"))
        p.append(text(x + 76, 157, lines[1], 6.9, MUTED, 400, "middle"))
    for x in (192, 370, 548):
        p.append(line(x, 137, x + 24, 137, GRAY[0], 1.6, marker="arrow-gray"))

    # middle: MoE lineage
    p.append(text(40, 222, "稀疏路由的演化", 10, BLUE[3], 700))
    chain = [
        (32, "Sparsely-gated MoE", "2017 · top-k", GRAY),
        (170, "GShard", "2020 · top-2 + 容量", BLUE),
        (308, "Switch", "2021 · top-1", TEAL),
        (446, "Expert Choice", "2022 · 专家选 token", ORANGE),
        (584, "Sparse Upcycling", "2023 · 稠密 → 稀疏", PURPLE),
    ]
    for x, title, sub, color in chain:
        p.append(rect(x, 238, 132, 62, color[1], color[2], 8))
        p.append(text(x + 66, 262, title, 7.4, color[3], 700, "middle"))
        p.append(text(x + 66, 280, sub, 6.6, MUTED, 400, "middle"))
    for x in (164, 302, 440, 578):
        p.append(line(x, 269, x + 6, 269, GRAY[0], 1.4, marker="arrow-gray"))

    # bottom: follow-ups
    p.append(text(40, 340, "复用检查点的后续", 10, GREEN[3], 700))
    follow = [
        (64, "CLIP-UP", "2025 · 把 upcycling 用到 CLIP", TEAL),
        (284, "MoLEx", "2025 · 层专家 + upcycling", ORANGE),
        (504, "STAPLE", "2026 · 静态稀疏 upcycling", PURPLE),
    ]
    for x, title, sub, color in follow:
        p.append(rect(x, 356, 182, 62, color[1], color[2], 8))
        p.append(text(x + 91, 380, title, 8.4, color[3], 700, "middle"))
        p.append(text(x + 91, 398, sub, 6.6, MUTED, 400, "middle"))

    # takeaway
    p.append(rect(40, 452, 670, 66, "#ffffff", GRID[2], 8))
    p.append(text(56, 474, "upcycling 的贡献不是新路由，而是一条可复制的路径：把已经花掉的稠密算力变成可继续增长的稀疏容量。", 7.6, BODY, 600))
    p.append(text(56, 492, "它把 MoE 的“从零训练”前提换成“从稠密检查点出发”，让有限预算的团队也能用上稀疏容量。", 7.4, MUTED, 400))
    p.append(text(56, 510, "后续工作沿着“复用什么、怎么长、长成什么”继续分化。", 7.4, GREEN[3], 600))

    p.append(footer("时间线按论文与公开资料整理；CLIP-UP / MoLEx / STAPLE 是后续工作的例子，不是论文本身的实验", 562))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-upcycling-surgery": fig01_upcycling_surgery,
        "fig02-expert-choice": fig02_expert_choice,
        "fig03-quality-cost": fig03_quality_cost,
        "fig04-vs-scratch": fig04_vs_scratch,
        "fig05-ablations": fig05_ablations,
        "fig06-lineage": fig06_lineage,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
