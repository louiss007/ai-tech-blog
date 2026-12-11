#!/usr/bin/env python3
"""Generate the six diagrams for the ST-MoE article.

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


def note_box(x, y, w, lines, color=BODY, fill="#ffffff"):
    out = [rect(x, y, w, 24 + 18 * len(lines), fill, GRID[2], 8)]
    for i, (value, style) in enumerate(lines):
        out.append(text(x + 14, y + 21 + 18 * i, value, style[0],
                        style[1], style[2]))
    return "".join(out)


def log_scale(value, lo, hi, y0, y1):
    return y0 - (math.log10(value) - math.log10(lo)) / (
        math.log10(hi) - math.log10(lo)
    ) * (y0 - y1)


def lin_scale(value, lo, hi, x0, x1):
    return x0 + (value - lo) / (hi - lo) * (x1 - x0)


# ---------------------------------------------------------------- figures
def fig01_compute_balance():
    """Total parameters vs FLOPs per sequence for dense and sparse models."""
    w, h = 750, 610
    p = [header(w, h, "两笔账：参数不是越大越好",
                "总参数（对数）vs 每序列 FLOPs（对数）；ST-MoE-32B 用更少参数换更多每 token 计算")]

    p.append(rect(24, 92, 702, 412, "#f8fafc", GRID[2], 10))
    x0, x1 = 104, 688
    y0, y1 = 456, 146

    def sx(v):
        return log_scale(v, 5e8, 2.2e12, x0, x1)

    def sy(v):
        return log_scale(v, 5e11, 3.2e13, y0, y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v, label in ((1e9, "1B"), (1e10, "10B"), (1e11, "100B"), (1e12, "1T")):
        p.append(text(sx(v), y0 + 17, label, 7, MUTED, 400, "middle"))
    for v, label in ((1e12, "1T"), (1e13, "10T")):
        p.append(text(x0 - 9, sy(v) + 3, label, 7, MUTED, 400, "end"))
    p.append(text(396, 486, "总参数（对数刻度）", 7.5, MUTED, 400, "middle"))
    p.append(
        f'<text x="34" y="300" font-size="7.5" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 34 300)">每序列 FLOPs（对数刻度）</text>'
    )

    # same-compute guides
    p.append(line(x0, sy(6.3e12), x1, sy(6.3e12), GRAY[0], 1.1, dashed=True))
    p.append(text(x0 + 8, sy(6.3e12) - 14, "6.3T 同档", 6.8, GRAY[3], 600))
    p.append(line(x0, sy(645e9), x1, sy(645e9), GRAY[0], 1.1, dashed=True))
    p.append(text(x0 + 8, sy(645e9) - 14, "645B 同档", 6.8, GRAY[3], 600))

    points = [
        ("Dense-L", 0.8e9, 645e9, GRAY[0], "0.8B / 645B", "right", -10, 18),
        ("T5-XXL", 11.1e9, 6.3e12, PURPLE[0], "11B / 6.3T", "middle", 0, -12),
        ("Switch-XXL", 395e9, 6.3e12, ORANGE[0], "395B / 6.3T", "middle", 0, 20),
        ("Switch-C", 1571e9, 890e9, RED[0], "1.57T / 890B", "middle", 0, 22),
        ("ST-MoE-L", 4.1e9, 645e9, TEAL[0], "4.1B / 645B", "middle", 0, -12),
        ("ST-MoE-32B", 269e9, 20.2e12, GREEN[0], "269B / 20.2T", "middle", 0, -13),
    ]
    for name, pv, fv, color, label, anchor, dx, dy in points:
        p.append(circle(sx(pv), sy(fv), 5.4, color, "#ffffff", 1.5))
        p.append(text(sx(pv) + dx, sy(fv) + dy, label, 7.4, color, 700, anchor))

    # comparison note in the empty upper-left area
    p.append(text(132, 198, "ST-MoE-32B vs Switch-XXL", 7.2, GREEN[3], 700))
    p.append(text(132, 214, "参数 −32%，FLOPs +3.2×", 7.2, GREEN[3], 700))
    p.append(text(132, 230, "少存参数，多花每 token 计算", 6.4, MUTED, 400))

    p.append(note_box(44, 514, 662, [
        ("ST-MoE-32B 的总参数约为 Switch-C 的 1/6，但每序列 FLOPs 约为其 23 倍；", (7.3, BODY, 600)),
        ("它不再追求“参数最大”，而是把参数与每 token 计算调到一个更适合训练的平衡点。", (7.3, MUTED, 400)),
    ]))
    p.append(footer("数据来自论文 Table 11；每序列 FLOPs 是前向口径，不是训练总成本，也不含通信与显存", 592))
    return "".join(p)


def fig02_stability_tradeoff():
    """Quality vs fraction of stable runs for stability techniques."""
    w, h = 750, 620
    p = [header(w, h, "稳定性的质量账：只有 z-loss 不付学费",
                "T5-XL FLOP-matched，mC4，32 专家；baseline 6 seeds，其余 3 seeds，20k 步")]

    p.append(rect(24, 92, 702, 420, "#f8fafc", GRID[2], 10))
    x0, x1 = 110, 684
    y0, y1 = 462, 150

    def sx(v):
        return lin_scale(v, -2.10, -1.70, x0, x1)

    def sy(v):
        return y0 - v * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v, label in ((-2.1, "−2.10"), (-2.0, "−2.00"), (-1.9, "−1.90"),
                     (-1.8, "−1.80"), (-1.7, "−1.70")):
        p.append(text(sx(v), y0 + 17, label, 7, MUTED, 400, "middle"))
    for v, label in ((0, "0/3"), (1 / 3, "1/3"), (2 / 3, "2/3"), (1, "3/3")):
        p.append(text(x0 - 9, sy(v) + 3, label, 7, MUTED, 400, "end"))
    p.append(text(397, 492, "质量：负对数困惑度（越高越好）→", 7.5, MUTED, 400, "middle"))
    p.append(
        f'<text x="40" y="306" font-size="7.5" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 40 306)">稳定运行比例</text>'
    )

    methods = [
        ("baseline 4/6", -1.755, 4 / 6, GRAY[0], "middle", 0, 22),
        ("去掉 GEGLU 3/3", -1.849, 1, BLUE[0], "middle", 0, 22),
        ("去掉 RMS scale 3/3", -2.020, 1, PURPLE[0], "middle", 0, -14),
        ("input jitter 3/3", -1.777, 1, ORANGE[0], "middle", 0, 22),
        ("dropout 0.1 3/3", -1.822, 1, TEAL[0], "middle", 0, -14),
        ("router z-loss 3/3", -1.741, 1, GREEN[0], "middle", 0, -14),
    ]
    for name, q, stable, color, anchor, dx, dy in methods:
        p.append(circle(sx(q), sy(stable), 5.6, color, "#ffffff", 1.5))
        p.append(text(sx(q) + dx, sy(stable) + dy, name, 7.2, color, 700, anchor))

    # trade-off arrow
    p.append(line(sx(-1.79), sy(0.74), sx(-1.99), sy(0.74), RED[0], 1.4,
                  dashed=True, marker="arrow-red"))
    p.append(text(sx(-1.89), sy(0.79), "大多数方法：稳住 → 质量变差", 6.9,
                  RED[3], 700, "middle"))

    p.append(note_box(44, 522, 662, [
        ("update clipping 0.1 也能 3/3 稳定，但质量掉到 −4.206，已出图；这不是“稳”，是把模型压坏了。", (7.2, RED[3], 600)),
        ("去掉 GEGLU/RMS scale、加噪声、收紧更新，都是“用质量换稳定”；router z-loss 是唯一“稳住且略好”的。", (7.2, BODY, 400)),
    ]))
    p.append(footer("3/3 只是三次都稳，不是统计保证；小尺度结论在大尺度可能反转，作者也反复提醒这一点", 602))
    return "".join(p)


def fig03_zloss_precision():
    """bfloat16 roundoff errors and the softmax example."""
    w, h = 750, 630
    p = [header(w, h, "router z-loss：把 logits 压到舍入误差更小的地方",
                "bfloat16 只有 7 位尾数，fp32 有 23 位；同一区间误差相差 65,536 倍")]

    # left: roundoff bars
    p.append(panel(24, 92, 346, 430, "bfloat16 的最大舍入误差", BLUE))
    x0, x1 = 72, 342
    y0, y1 = 438, 154

    def sy(v):
        return log_scale(v, 1e-7, 1e8, y0, y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.1))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.1))
    for v, label in ((1e-6, "1e−6"), (1e-3, "1e−3"), (1, "1"), (1e3, "1e3"),
                     (1e6, "1e6")):
        p.append(text(x0 - 7, sy(v) + 3, label, 6.4, MUTED, 400, "end"))
    p.append(
        f'<text x="38" y="300" font-size="6.8" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 38 300)">最大舍入误差（对数）</text>'
    )

    labels = ["[2,4)", "[32,64)", "[1k,2k)", "[2²⁰,2²¹)", "[2³⁰,2³¹)"]
    bf16 = [0.01563, 0.25, 8.0, 8192.0, 8288608.0]
    fp32 = [2.34e-7, 3.81e-6, 1.2e-4, 0.125, 128.0]
    xs = [96, 148, 200, 252, 304]
    for i, (label, bv, fv) in enumerate(zip(labels, bf16, fp32)):
        x = xs[i]
        p.append(rect(x - 13, sy(bv), 26, y0 - sy(bv), BLUE[1], BLUE[0], 3))
        p.append(circle(x, sy(fv), 3.0, ORANGE[0]))
        p.append(text(x, y0 + 30, label, 5.4, MUTED, 500, "middle"))
    p.append(text(286, 132, "65,536×", 15, RED[3], 700, "middle"))
    p.append(text(286, 148, "bf16 尾数少 16 位", 6.3, MUTED, 400, "middle"))
    p.append(text(183, 482, "蓝柱：bf16 误差；橙点：fp32 误差", 6.6, BODY, 600, "middle"))

    # right: softmax example
    p.append(panel(384, 92, 342, 430, "一个 softmax 的例子", RED))
    p.append(text(405, 136, "11 个 logits：10 个是 128，1 个是 128.5", 7.2, BODY, 600))
    p.append(mono(405, 160, "原始： 128 128 128 ... 128 128.5", 7.2, BODY, 500))
    p.append(mono(405, 180, "bf16： 128 128 128 ... 128 128", 7.2, RED[3], 700))
    p.append(text(405, 202, "128.5 被舍入成 128；最大 logit 在 softmax 里被减掉，", 6.6, MUTED, 400))
    p.append(text(405, 218, "所有 logits 变成相等。", 6.6, MUTED, 400))

    # bars
    p.append(text(420, 254, "未舍入", 6.8, MUTED, 600))
    p.append(rect(420, 262, 230 * (0.142 / 0.16), 18, BLUE[1], BLUE[0], 4))
    p.append(text(420 + 230 * (0.142 / 0.16) + 6, 276, "0.142", 7, BLUE[3], 700))
    p.append(text(420, 308, "bf16 舍入", 6.8, MUTED, 600))
    p.append(rect(420, 316, 230 * (0.091 / 0.16), 18, RED[1], RED[0], 4))
    p.append(text(420 + 230 * (0.091 / 0.16) + 6, 330, "0.091", 7, RED[3], 700))
    p.append(text(690, 300, "−36%", 10, RED[3], 700, "end"))
    p.append(text(690, 316, "概率变了", 6.3, MUTED, 500, "end"))

    p.append(rect(404, 360, 302, 60, "#ffffff", GRID[2], 7))
    p.append(mono(416, 382, "L_z = (1/B) Σ_i ( log Σ_j exp(x_j^(i)) )²", 7.4, GREEN[3], 700))
    p.append(text(416, 402, "惩罚 router logits 的绝对幅度；c_z = 0.001", 6.5, BODY, 500))
    p.append(text(416, 416, "所有进入指数函数的张量再转 float32", 6.3, MUTED, 400))

    p.append(note_box(44, 540, 662, [
        ("clipping 发生在舍入之后，会制造新的不连续；z-loss 在 exp 之前，让 logits 本身更小、更可表示。", (7.2, BODY, 600)),
        ("它不改变路由的相对排序，也不替代负载均衡损失；它只是把“数值噪声”从路由决策里挤出去。", (7.2, MUTED, 400)),
    ]))
    p.append(footer("误差数据来自论文 Figure 2；softmax 例子来自脚注 7；这是示意，不是实际训练曲线", 612))
    return "".join(p)


def fig04_overfit():
    """Sparse vs dense train/validation curves on small and large tasks."""
    w, h = 750, 630
    p = [header(w, h, "稀疏模型更容易过拟合",
                "同一套 500B token 预训练；CB 只有 250 条训练样本，ReCoRD 有 13.8 万条")]

    def draw_panel(px, title, ylo, yhi, curves, note):
        out = [panel(px, 92, 336, 390, title, ORANGE)]
        ax0, ax1 = px + 54, px + 316
        ay0, ay1 = 448, 154

        def ax(step):
            return lin_scale(step, 0, 100, ax0, ax1)

        def ay(v):
            return lin_scale(v, ylo, yhi, ay0, ay1)

        out.append(line(ax0, ay0, ax1, ay0, GRAY[0], 1.1))
        out.append(line(ax0, ay0, ax0, ay1, GRAY[0], 1.1))
        for v in (ylo, (ylo + yhi) / 2, yhi):
            out.append(text(ax0 - 6, ay(v) + 3, f"{v:.0f}", 6.4, MUTED, 400, "end"))
        for s in (0, 50, 100):
            out.append(text(ax(s), ay0 + 15, str(s), 6.3, MUTED, 400, "middle"))
        out.append(text(px + 185, 470, "相对训练步数", 6.5, MUTED, 400, "middle"))

        for name, color, dashed, pts in curves:
            out.append(polyline(
                " ".join(f"{ax(s):.1f},{ay(v):.1f}" for s, v in pts),
                color, 2.0, dashed=dashed,
            ))
        out.append(text(px + 168, 496, note, 6.8, BODY, 600, "middle"))
        return out

    left_curves = [
        ("dense train", BLUE[0], False, [(0, 82), (20, 92), (40, 97), (60, 99.5), (80, 100), (100, 100)]),
        ("sparse train", ORANGE[0], False, [(0, 84), (10, 95), (20, 99), (30, 100), (100, 100)]),
        ("dense val", BLUE[0], True, [(0, 82), (20, 91), (40, 96), (60, 98), (80, 97.5), (100, 97.2)]),
        ("sparse val", ORANGE[0], True, [(0, 84), (10, 93), (20, 96), (30, 95.5), (50, 95), (100, 94.6)]),
    ]
    right_curves = [
        ("dense train", BLUE[0], False, [(0, 86), (20, 94), (40, 97.5), (60, 98.5), (80, 99), (100, 99)]),
        ("sparse train", ORANGE[0], False, [(0, 87), (10, 96), (20, 99), (30, 100), (100, 100)]),
        ("dense val", BLUE[0], True, [(0, 86), (20, 92), (40, 94), (60, 95), (80, 95.3), (100, 95.2)]),
        ("sparse val", ORANGE[0], True, [(0, 87), (10, 94), (20, 96), (30, 96.5), (60, 96.3), (100, 96.1)]),
    ]
    p += draw_panel(24, "SuperGLUE CB（250 条）", 80, 100, left_curves,
                    "稀疏验证集在 95% 附近见顶，稠密继续到 98%")
    p += draw_panel(390, "SuperGLUE ReCoRD（13.8 万条）", 86, 100, right_curves,
                    "稀疏验证集领先稠密约 1 个百分点")

    # legend
    for i, (name, color, dashed) in enumerate((
        ("稀疏 train", ORANGE[0], False),
        ("稀疏 val", ORANGE[0], True),
        ("稠密 train", BLUE[0], False),
        ("稠密 val", BLUE[0], True),
    )):
        lx = 140 + i * 120
        p.append(line(lx, 514, lx + 18, 514, color, 2.0, dashed=dashed))
        p.append(text(lx + 24, 517, name, 6.5, MUTED, 500))

    p.append(note_box(44, 532, 662, [
        ("稀疏模型在训练集上学得更快；任务越小，验证集越容易被过拟合吃掉。", (7.2, BODY, 600)),
        ("ST-MoE-L 在 19 个任务里，只有 CB（250 条）和 WSC（259 条）两个最小任务没有提升。", (7.2, RED[3], 600)),
    ]))
    p.append(footer("示意图：按论文 Figure 3 的趋势重绘，不是原始曲线；纵轴是准确率", 610))
    return "".join(p)


def fig05_finetune_protocol():
    """Batch size and learning-rate sensitivity, sparse vs dense."""
    w, h = 750, 610
    p = [header(w, h, "微调超参：稠密的配方会掩盖稀疏的增益",
                "SuperGLUE；Table 20 的六次运行平均；纵轴是平均分，不是最佳单点")]

    def draw_panel(px, title, cats, sparse, dense, xlabel, annotation):
        out = [panel(px, 92, 336, 390, title, BLUE)]
        ax0, ax1 = px + 56, px + 316
        ay0, ay1 = 430, 160

        def ay(v):
            return lin_scale(v, 83, 87, ay0, ay1)

        out.append(line(ax0, ay0, ax1, ay0, GRAY[0], 1.1))
        out.append(line(ax0, ay0, ax0, ay1, GRAY[0], 1.1))
        for v in (83, 84, 85, 86, 87):
            out.append(text(ax0 - 7, ay(v) + 3, str(v), 6.4, MUTED, 400, "end"))

        group_w = (ax1 - ax0) / len(cats)
        for i, cat in enumerate(cats):
            cx = ax0 + group_w * (i + 0.5)
            for j, (vals, color, label) in enumerate((
                (sparse, ORANGE, "稀疏"),
                (dense, BLUE, "稠密"),
            )):
                bw = 18
                bx = cx - 20 + j * 22
                out.append(rect(bx, ay(vals[i]), bw, ay0 - ay(vals[i]),
                                color[1], color[0], 3))
                out.append(text(bx + bw / 2, ay(vals[i]) - 5, f"{vals[i]:.2f}",
                                5.8, color[3], 700, "middle"))
            out.append(text(cx, ay0 + 16, cat, 7, MUTED, 600, "middle"))
        out.append(text(px + 186, 456, xlabel, 6.8, MUTED, 400, "middle"))
        out.append(text(px + 168, 482, annotation, 6.8, BODY, 600, "middle"))
        return out

    p += draw_panel(
        24, "batch size", ["65k", "262k", "1M"],
        [85.50, 85.38, 85.17], [84.03, 84.60, 84.48],
        "微调 batch size",
        "稀疏：batch 越小越好；稠密：几乎相反",
    )
    p += draw_panel(
        390, "learning rate", ["1e−4", "5e−4", "1e−3"],
        [84.88, 85.25, 85.92], [84.73, 84.40, 83.98],
        "微调学习率",
        "稀疏：LR 越高越好；稠密：越高越差",
    )

    # legend
    for i, (name, color) in enumerate((("稀疏", ORANGE[0]), ("稠密", BLUE[0]))):
        lx = 300 + i * 90
        p.append(rect(lx, 506, 12, 12, color, color, 2))
        p.append(text(lx + 18, 516, name, 6.8, MUTED, 600))

    p.append(note_box(44, 530, 662, [
        ("最佳单点：稀疏 1e−3 + 1M = 86.9；稠密 1e−4 + 262k = 85.1。", (7.2, BODY, 600)),
        ("重置优化器槽变量会掉点（稀疏 5e−4 + 1M：86.1 → 83.5）；换模型类别时，batch 和 LR 要重新扫。", (7.2, RED[3], 600)),
    ]))
    p.append(footer("平均值按 Table 20 对 3 个 batch × 3 个 LR × 是否重置优化器进行汇总；仅用于看趋势", 600))
    return "".join(p)


def fig06_routing():
    """Encoder specialization vs decoder uniformity."""
    w, h = 750, 640
    p = [header(w, h, "token 在专家间怎么走",
                "同一个 ST-MoE-L：encoder 专家有分工，decoder 专家接近均匀路由")]

    # left: entropy by layer
    p.append(panel(24, 92, 346, 402, "sentinel token 的路由熵", TEAL))
    ax0, ax1 = 78, 342
    ay0, ay1 = 438, 160

    def ay(v):
        return lin_scale(v, 0, 4, ay0, ay1)

    p.append(line(ax0, ay0, ax1, ay0, GRAY[0], 1.1))
    p.append(line(ax0, ay0, ax0, ay1, GRAY[0], 1.1))
    for v in (0, 1, 2, 3, 4):
        p.append(text(ax0 - 7, ay(v) + 3, str(v), 6.4, MUTED, 400, "end"))
    p.append(line(ax0, ay(3.5), ax1, ay(3.5), RED[0], 1.2, dashed=True))
    p.append(text(ax1 - 2, ay(3.5) - 6, "均匀 = 3.5", 6.3, RED[3], 600, "end"))

    enc = [2.2, 1.8, 1.6, 1.7, 1.7, 1.2]
    dec = [3.4, 3.4, 3.4, 3.4, 3.4, 3.4]
    group_w = (ax1 - ax0) / 6
    for i in range(6):
        cx = ax0 + group_w * (i + 0.5)
        p.append(rect(cx - 15, ay(enc[i]), 13, ay0 - ay(enc[i]), TEAL[1], TEAL[0], 2))
        p.append(rect(cx + 2, ay(dec[i]), 13, ay0 - ay(dec[i]), GRAY[2], GRAY[0], 2))
        p.append(text(cx, ay0 + 15, f"L{i + 1}", 6.4, MUTED, 500, "middle"))
    p.append(text(184, 466, "encoder：熵 1.2–2.2", 6.8, TEAL[3], 700, "middle"))
    p.append(text(184, 482, "decoder：熵 3.4", 6.8, GRAY[3], 700, "middle"))

    # right: specialization examples
    p.append(panel(384, 92, 342, 402, "专家在学什么", ORANGE))
    p.append(text(402, 146, "Encoder：有可读的分工", 8.2, TEAL[3], 700))
    rows = [
        ("哨兵 token", "<extra id 0> <extra id 4> ...", TEAL),
        ("标点", ", , , . : & ?", BLUE),
        ("连词 / 冠词", "the the a and or", PURPLE),
        ("动词", "died fell closed read", ORANGE),
        ("专名", "Mart Kent Colin Sam", GREEN),
        ("数字 / 计数", "37 19. 6. Seven 25", RED),
    ]
    for i, (name, tokens, color) in enumerate(rows):
        y = 162 + i * 32
        p.append(rect(400, y, 78, 24, color[1], color[2], 5))
        p.append(text(439, y + 16, name, 6.2, color[3], 700, "middle"))
        p.append(text(486, y + 16, tokens, 6.0, BODY, 500))

    p.append(text(402, 366, "Decoder：没有明显分工", 8.2, GRAY[3], 700))
    p.append(text(402, 384, "sentinel 近似均匀地落在各专家；", 6.4, MUTED, 400))
    p.append(text(402, 400, "语义 / 句法分工也不明显。", 6.4, MUTED, 400))
    for i in range(8):
        x = 404 + i * 39
        p.append(rect(x, 424, 32, 26, GRAY[1], GRAY[2], 4))
        p.append(text(x + 16, 441, f"E{i + 1}", 5.8, GRAY[3], 600, "middle"))
        p.append(circle(x + 16, 414, 3.2, ORANGE[0]))

    p.append(note_box(44, 512, 662, [
        ("为什么 decoder 不分工？encoder 组大小 2048，decoder 只有 456；decoder 的哨兵比例更高、", (7.1, BODY, 600)),
        ("每组覆盖的语义空间更小。多语言模型也不按语言分工：一组只有 2–4 条序列，负载均衡逼着每个专家处理所有语言。", (7.1, MUTED, 400)),
    ]))
    p.append(footer("定性观察：例子是从大量路由结果中挑出来的；论文没有做因果干预，随机 / 哈希路由也能工作", 620))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-compute-balance": fig01_compute_balance,
        "fig02-stability-tradeoff": fig02_stability_tradeoff,
        "fig03-zloss-precision": fig03_zloss_precision,
        "fig04-overfit": fig04_overfit,
        "fig05-finetune-protocol": fig05_finetune_protocol,
        "fig06-routing": fig06_routing,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
