#!/usr/bin/env python3
"""Generate the eight diagrams for the Prompt Tuning paper-reading article.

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
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=10, opacity=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    op = f' fill-opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{op}/>'
    )


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'
    )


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


def marker(x, y, shape, color, size=6):
    if shape == "o":
        return circle(x, y, size - 1, color, "#ffffff", 1.5)
    if shape == "s":
        return (
            f'<rect x="{x - size}" y="{y - size}" width="{size * 2}" '
            f'height="{size * 2}" fill="{color}" stroke="#ffffff" '
            f'stroke-width="1.2"/>'
        )
    if shape == "x":
        return (
            f'<path d="M{x - size} {y - size}L{x + size} {y + size}'
            f'M{x - size} {y + size}L{x + size} {y - size}" '
            f'stroke="{color}" stroke-width="2.6" fill="none"/>'
        )
    if shape == "D":
        return (
            f'<path d="M{x} {y - size}L{x + size} {y}L{x} {y + size}'
            f'L{x - size} {y}Z" fill="{color}" stroke="#ffffff" '
            f'stroke-width="1.2"/>'
        )
    if shape == "+":
        return (
            f'<path d="M{x - size} {y}H{x + size}M{x} {y - size}V{y + size}" '
            f'stroke="{color}" stroke-width="2.6" fill="none"/>'
        )
    return circle(x, y, size - 1, color, "#ffffff", 1.5)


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


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def legend(p, entries, y, x=100, gap=180, shape="line"):
    for label, color, mark in entries:
        if shape == "line":
            p.append(line(x, y - 4, x + 24, y - 4, color, 2.6))
        p.append(marker(x + 12, y - 4, mark, color, 5))
        p.append(text(x + 32, y, label, 11, BODY, 600))
        x += gap


def line_chart(
    p,
    x0,
    y0,
    w,
    h,
    xmin,
    xmax,
    ymin,
    ymax,
    xticks,
    yticks,
    series,
    xlabels=None,
    y_fmt="{:.0f}",
    label_points=None,
    xlabel="",
    ylabel="",
):
    """Line chart; x values are already in the plotted coordinate (e.g. log10)."""
    def sx(v):
        return x0 + (v - xmin) / (xmax - xmin) * w

    def sy(v):
        return y0 + h - (v - ymin) / (ymax - ymin) * h

    for t in yticks:
        y = sy(t)
        p.append(line(x0, y, x0 + w, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, y_fmt.format(t), 9, MUTED, 400, "end"))

    for t in xticks:
        x = sx(t)
        p.append(line(x, y0, x, y0 + h, GRID, 1))
        label = str(t) if xlabels is None else xlabels.get(t, str(t))
        p.append(text(x, y0 + h + 18, label, 9, MUTED, 400, "middle"))

    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + h, LINE, 1.2))
    if xlabel:
        p.append(text(x0 + w / 2, y0 + h + 38, xlabel, 11, BODY, 600, "middle"))
    if ylabel:
        p.append(
            f'<text x="{x0 - 44}" y="{y0 + h / 2}" font-size="11" fill="{BODY}" '
            f'font-weight="600" text-anchor="middle" '
            f'transform="rotate(-90 {x0 - 44} {y0 + h / 2})">{esc(ylabel)}</text>'
        )

    for label, color, points, shape in series:
        pts = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in points)
        p.append(polyline(pts, color, 2.4))
        for x, y in points:
            p.append(marker(sx(x), sy(y), shape, color, 5))

    if label_points:
        for x, y, label, color, anchor in label_points:
            p.append(text(sx(x), sy(y) - 10, label, 9, color, 700, anchor))


def hbar_delta(p, x0, y0, w, row_h, rows, scale, center=None):
    """rows: (label, value). Draw zero-centred horizontal bars."""
    if center is None:
        center = x0 + w * 0.62
    for i, (label, value) in enumerate(rows):
        y = y0 + i * row_h
        p.append(text(x0, y + 4, label, 9.5, BODY, 600))
        bw = abs(value) * scale
        if value >= 0:
            p.append(rect(center, y - 7, bw, 14, GREEN[1], GREEN[2], 3))
            p.append(text(center + bw + 4, y + 3, f"+{value:.1f}", 8.5, GREEN[3], 700))
        else:
            p.append(rect(center - bw, y - 7, bw, 14, RED[1], RED[2], 3))
            p.append(text(center - bw - 4, y + 3, f"{value:.1f}", 8.5, RED[3], 700, "end"))
    p.append(line(center, y0 - 12, center, y0 + len(rows) * row_h - 4, LINE, 1.2))


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 540
    p = [header(w, h, "规模把差距抹平", "SuperGLUE dev 平均分；T5.1.1 五个尺寸与 GPT-3 few-shot（图 1 读数，约 ±0.1）")]

    series = [
        ("Model Tuning", RED[0], [
            (7.778, 62.8), (8.342, 73.7), (8.886, 81.3), (9.477, 83.1), (10.041, 89.9)
        ], "o"),
        ("Model Tuning (Multi-task)", ORANGE[0], [
            (7.778, 63.4), (8.342, 77.3), (8.886, 85.4), (9.477, 88.0), (10.041, 90.1)
        ], "o"),
        ("Prompt Tuning", GREEN[0], [
            (7.778, 58.5), (8.342, 63.7), (8.886, 75.8), (9.477, 80.3), (10.041, 90.0)
        ], "x"),
        ("Prompt Design (GPT-3)", BLUE[0], [
            (8.097, 50.2), (8.544, 56.2), (8.881, 56.8), (9.176, 60.0),
            (9.431, 64.3), (9.826, 63.6), (10.114, 66.9), (11.243, 73.2)
        ], "s"),
    ]
    labels = [
        (10.041, 90.0, "90.0", GREEN[3], "start"),
        (8.342, 73.7, "73.7", RED[3], "start"),
        (8.342, 63.7, "63.7", GREEN[3], "end"),
        (11.243, 73.2, "73.2", BLUE[3], "end"),
    ]
    line_chart(p, 55, 110, 450, 300, 7.6, 11.45, 45, 95,
               [8, 9, 10, 11], [50, 60, 70, 80, 90], series,
               xlabels={8: "10⁸", 9: "10⁹", 10: "10¹⁰", 11: "10¹¹"},
               label_points=labels, xlabel="模型参数量", ylabel="SuperGLUE dev")

    # right: gap bars
    p.append(rect(530, 106, 196, 308, "#f8fafc", GRID, 12))
    p.append(text(628, 132, "与单任务模型微调的差距", 11, INK, 700, "middle"))
    gaps = [("Small", 4.3), ("Base", 10.0), ("Large", 5.5), ("XL", 2.8), ("XXL", -0.1)]
    base_y = 180
    for i, (name, gap) in enumerate(gaps):
        y = base_y + i * 44
        p.append(text(548, y + 4, name, 9, BODY, 600))
        bw = abs(gap) * 11
        if gap >= 0:
            p.append(rect(585, y - 7, bw, 14, RED[1], RED[2], 3))
            p.append(text(585 + bw + 4, y + 3, f"{gap:+.1f}", 8.5, RED[3], 700))
        else:
            p.append(rect(585, y - 7, 4, 14, GREEN[1], GREEN[2], 3))
            p.append(text(591, y + 3, f"{gap:+.1f}", 8.5, GREEN[3], 700))
    p.append(text(628, 388, "Base 差 10 分；XXL 追平", 9.5, MUTED, 600, "middle"))
    p.append(text(628, 406, "XXL：90.0 / 90.1 / 89.9 三线重合", 8.5, MUTED, 600, "middle"))
    legend(p, [(series[0][0], series[0][1], series[0][3]),
               (series[1][0], series[1][1], series[1][3])], 466, x=70, gap=300)
    legend(p, [(series[2][0], series[2][1], series[2][3]),
               (series[3][0], series[3][1], series[3][3])], 490, x=70, gap=300)
    p.append(footer("图 1 是 dev；引言里的 71.8 与 89.3 是 test，两个口径不能混用", 525))
    return "".join(p)


def fig02():
    w, h = 750, 620
    p = [header(w, h, "任务定义放在权重里，还是放在输入前", "Model Tuning 为每个任务复制一份模型；Prompt Tuning 只换一小段软提示（示意）")]

    # Panel A
    p.append(rect(28, 96, 694, 210, "#f8fafc", GRID, 12))
    p.append(text(48, 122, "A. Model Tuning：每个任务一份完整模型", 14, INK, 700))
    for i, (name, color) in enumerate(
        [("Task A", BLUE), ("Task B", ORANGE), ("Task C", GREEN)]
    ):
        x = 58 + i * 218
        p.append(rect(x, 146, 190, 72, color[1], color[2], 8))
        p.append(text(x + 95, 172, f"{name} 的 T5-XXL", 11, color[3], 700, "middle"))
        p.append(text(x + 95, 194, "11B 参数全量更新", 9.5, BODY, 600, "middle"))
        p.append(text(x + 95, 210, "存储约 42 GiB / 份", 9, MUTED, 400, "middle"))
    p.append(text(375, 250, "任务 A/B/C 之间不共享权重；推理要分 batch", 10, MUTED, 400, "middle"))
    p.append(text(375, 274, "优点：每个任务都有完整容量；缺点：存储与 serve 成本随任务数线性增长", 10, RED[3], 600, "middle"))

    # Panel B
    p.append(rect(28, 326, 694, 238, "#f0fdf4", GREEN[2], 12))
    p.append(text(48, 352, "B. Prompt Tuning：一份冻结模型，每个任务一段 soft prompt", 14, GREEN[3], 700))

    prompts = [
        ("Task A prompt", 372, GREEN, "green"),
        ("Task B prompt", 426, ORANGE, "orange"),
        ("Task C prompt", 480, PURPLE, "purple"),
    ]
    for name, y, color, arrow in prompts:
        p.append(rect(50, y, 170, 40, color[1], color[2], 8))
        p.append(text(135, y + 17, name, 10, color[3], 700, "middle"))
        p.append(text(135, y + 32, "100 × 4096 个参数", 8.5, BODY, 600, "middle"))
        p.append(line(222, y + 20, 424, y + 20, color[0], 2, marker=f"arrow-{arrow}"))

    p.append(rect(430, 370, 250, 150, BLUE[1], BLUE[2], 10))
    p.append(text(555, 398, "T5-XXL（冻结）", 13, BLUE[3], 700, "middle"))
    p.append(text(555, 424, "11.1B 参数，所有任务共享", 10, BODY, 600, "middle"))
    p.append(text(555, 450, "[P; X] → 冻结 T5 → Y", 10, BODY, 600, "middle"))
    p.append(text(555, 476, "只做一次 LM adaptation", 9, MUTED, 400, "middle"))
    p.append(text(555, 500, "只更新 prompt 参数 θ_P", 9, GREEN[3], 700, "middle"))

    p.append(text(375, 540, "XXL 上 100 个 token = 409,600 参数 = 0.00368%；5 个 token 时是 20,480", 9.3, MUTED, 600, "middle"))
    p.append(footer("没有 per-layer prefix，没有 task-specific head，也没有重参数化网络", 600))
    return "".join(p)


def fig03():
    w, h = 750, 500
    p = [header(w, h, "prompt 长度：小模型靠它，大模型不太靠", "SuperGLUE dev；T5.1.1 五个尺寸，默认 100 个 token（图 3a 读数）")]
    xpos = [120, 230, 340, 450, 560]
    series = [
        ("1", GRAY[0], [(xpos[0], 46.6), (xpos[1], 48.0), (xpos[2], 46.1), (xpos[3], 61.7), (xpos[4], 82.5)], "s"),
        ("5", PURPLE[0], [(xpos[0], 50.7), (xpos[1], 54.9), (xpos[2], 60.8), (xpos[3], 76.6), (xpos[4], 89.0)], "+"),
        ("20", ORANGE[0], [(xpos[0], 57.1), (xpos[1], 61.4), (xpos[2], 72.3), (xpos[3], 83.6), (xpos[4], 89.1)], "o"),
        ("100", GREEN[0], [(xpos[0], 58.5), (xpos[1], 63.7), (xpos[2], 75.8), (xpos[3], 80.3), (xpos[4], 89.8)], "x"),
        ("150", RED[0], [(xpos[0], 58.8), (xpos[1], 64.5), (xpos[2], 73.9), (xpos[3], 77.0), (xpos[4], 85.8)], "D"),
    ]
    line_chart(p, 75, 120, 600, 270, 90, 590, 45, 95,
               xpos, [50, 60, 70, 80, 90], series,
               xlabels={p: n for p, n in zip(xpos, ["Small", "Base", "Large", "XL", "XXL"])},
               ylabel="SuperGLUE dev")
    p.append(text(375, 436, "20 以后边际收益很小；超过 100 对较大模型反而略降", 10, MUTED, 600, "middle"))
    legend(p, [(s[0] + (" token" if s[0] == "1" else " tokens"), s[1], s[3]) for s in series], 466, x=95, gap=118)
    p.append(footer("XXL 用 1 个 token 也有 82.5；小模型从 1 到 100 能涨 12 分", 486))
    return "".join(p)


def fig04():
    w, h = 750, 500
    p = [header(w, h, "预训练目标决定软提示能不能工作", "SuperGLUE dev；T5.1.1 五个尺寸（图 3c 读数）")]
    xpos = [120, 230, 340, 450, 560]
    series = [
        ("Span Corruption", GRAY[0], [(xpos[0], 51.4), (xpos[1], 0), (xpos[2], 0), (xpos[3], 0), (xpos[4], 82.7)], "s"),
        ("+ Sentinel", ORANGE[0], [(xpos[0], 48.7), (xpos[1], 0), (xpos[2], 37.2), (xpos[3], 16.5), (xpos[4], 75.7)], "o"),
        ("LM Adaptation (100K)", GREEN[0], [(xpos[0], 58.5), (xpos[1], 63.7), (xpos[2], 75.8), (xpos[3], 80.3), (xpos[4], 89.7)], "x"),
    ]
    line_chart(p, 75, 120, 600, 270, 90, 590, 0, 100,
               xpos, [0, 20, 40, 60, 80, 100], series,
               xlabels={p: n for p, n in zip(xpos, ["Small", "Base", "Large", "XL", "XXL"])},
               ylabel="SuperGLUE dev")
    p.append(text(375, 432, "Base/Large/XL 的 Span Corruption 直接 0%：模型从不输出合法标签", 10, RED[3], 700, "middle"))
    legend(p, [(s[0], s[1], s[3]) for s in series], 462, x=115, gap=205)
    p.append(footer("冻结模型不是随便哪个 T5 都行；预训练目标要能读写自然文本", 486))
    return "".join(p)


def fig05():
    w, h = 750, 500
    p = [header(w, h, "LM adaptation 的步数：一次投入，所有任务共享", "SuperGLUE dev；同一冻结模型上只做一次 adaptation（图 3d 读数）")]
    xpos = [120, 230, 340, 450, 560]
    series = [
        ("0K", GRAY[0], [(xpos[0], 51.4), (xpos[1], 0), (xpos[2], 0), (xpos[3], 0), (xpos[4], 82.7)], "s"),
        ("10K", ORANGE[0], [(xpos[0], 52.8), (xpos[1], 58.1), (xpos[2], 42.0), (xpos[3], 55.4), (xpos[4], 82.1)], "o"),
        ("50K", RED[0], [(xpos[0], 57.3), (xpos[1], 60.5), (xpos[2], 74.4), (xpos[3], 73.1), (xpos[4], 86.4)], "D"),
        ("100K", GREEN[0], [(xpos[0], 58.5), (xpos[1], 63.7), (xpos[2], 75.8), (xpos[3], 80.3), (xpos[4], 89.8)], "x"),
    ]
    line_chart(p, 75, 120, 600, 270, 90, 590, 0, 100,
               xpos, [0, 20, 40, 60, 80, 100], series,
               xlabels={p: n for p, n in zip(xpos, ["Small", "Base", "Large", "XL", "XXL"])},
               ylabel="SuperGLUE dev")
    p.append(text(375, 436, "100K 步 ≈ 原 T5 预训练的 10%；只做一次，所有下游任务复用", 10, MUTED, 600, "middle"))
    legend(p, [(s[0] + " steps", s[1], s[3]) for s in series], 466, x=135, gap=142)
    p.append(footer("XXL 对短 adaptation 也稳；中小模型对目标切换更敏感", 486))
    return "".join(p)


def fig06():
    w, h = 750, 530
    p = [header(w, h, "域迁移：冻结模型不一定更差", "SQuAD 训练，MRQA 与 GLUE 的零样本迁移；F1 / Accuracy 差值")]
    p.append(rect(24, 96, 420, 344, "#f8fafc", GRID, 12))
    p.append(text(234, 122, "SQuAD → MRQA：Prompt − Model（F1）", 11.5, INK, 700, "middle"))
    rows = [
        ("TextbookQA（Book）", 12.5), ("BioASQ（Bio）", 1.2), ("RACE（Exam）", 0.9),
        ("RE（Wiki）", 0.4), ("SQuAD（Wiki）", -0.1), ("DuoRC（Movie）", -1.2), ("DROP（Wiki）", -1.8),
    ]
    hbar_delta(p, 48, 158, 380, 36, rows, 12, center=250)
    p.append(text(234, 420, "7 个迁移里 4 升 2 降 1 平；TextbookQA 最大 +12.5", 9.5, MUTED, 600, "middle"))

    p.append(rect(458, 96, 268, 344, "#f8fafc", GRID, 12))
    p.append(text(592, 122, "QQP → MRPC 双向迁移", 11.5, INK, 700, "middle"))
    pairs = [
        ("QQP→MRPC Acc", 3.2), ("QQP→MRPC F1", 3.1),
        ("MRPC→QQP Acc", 0.5), ("MRPC→QQP F1", -1.2),
    ]
    hbar_delta(p, 470, 180, 240, 48, pairs, 18, center=610)
    p.append(text(592, 400, "正向迁移显著；反向基本持平", 9.5, MUTED, 600, "middle"))
    p.append(footer("冻结防止模型记住训练集的词面线索；但收益是多数，不是全部", 505))
    return "".join(p)


def fig07():
    w, h = 750, 510
    p = [header(w, h, "prompt ensemble：5 个软提示的多数投票", "单个冻结 T5-XXL；5 个 prompt；SuperGLUE dev（表 3）")]

    # left: average / best / ensemble
    p.append(rect(24, 96, 230, 310, "#f8fafc", GRID, 12))
    p.append(text(139, 122, "SuperGLUE 平均分", 11.5, INK, 700, "middle"))
    bars = [("5 个平均", 90.5, GRAY), ("最好一个", 91.0, BLUE), ("Ensemble", 91.3, GREEN)]
    for i, (label, value, color) in enumerate(bars):
        x = 48 + i * 70
        top = 340 - (value - 88) / 4 * 170
        p.append(rect(x, top, 48, 340 - top, color[1], color[2], 4))
        p.append(text(x + 24, top - 6, f"{value:.1f}", 9, color[3], 700, "middle"))
        p.append(text(x + 24, 360, label, 8, MUTED, 600, "middle"))
    p.append(line(40, 340, 238, 340, LINE, 1.2))
    for t in [88, 89, 90, 91, 92]:
        y = 340 - (t - 88) / 4 * 170
        p.append(text(36, y + 4, str(t), 8.5, MUTED, 400, "end"))

    # right: per-task deltas
    p.append(rect(280, 96, 446, 310, "#f8fafc", GRID, 12))
    p.append(text(503, 122, "Ensemble − 5 个平均", 11.5, INK, 700, "middle"))
    rows = [
        ("BoolQ", 0.6), ("CB", 0.7), ("COPA", 1.2), ("MultiRC-EM", 1.4),
        ("ReCoRD-EM", 0.5), ("RTE", 0.9), ("WiC", 1.2), ("WSC", 0.4),
    ]
    hbar_delta(p, 300, 156, 400, 29, rows, 52, center=470)
    p.append(text(503, 396, "每个任务都 ≥ 5 个 prompt 的平均", 9.5, MUTED, 600, "middle"))
    p.append(footer("存储 5 × 409,600 个参数，而不是 5 × 42 GiB；推理可在一批里换 prompt", 470))
    return "".join(p)


def fig08():
    w, h = 750, 520
    p = [header(w, h, "参数效率：0.01% 的前提是模型够大", "T5-XXL 11.1B；prompt length 100（表 4）")]

    # left: log-scale parameter counts
    p.append(rect(24, 96, 380, 330, "#f8fafc", GRID, 12))
    p.append(text(214, 122, "任务特定参数量（log 刻度）", 11.5, INK, 700, "middle"))
    rows = [
        ("Model Tuning", 10.05, "11.1B", RED),
        ("Prefix Tuning", 7.0, "0.1%–1%", ORANGE),
        ("WARP", 6.6, "<0.1%", PURPLE),
        ("Prompt Tuning", 5.61, "409,600", GREEN),
        ("Prompt Design", 3.3, "500–2000 IDs", BLUE),
    ]
    x0 = 54
    scale = 24
    for i, (label, logv, note, color) in enumerate(rows):
        y = 164 + i * 48
        p.append(text(x0, y + 4, label, 9, BODY, 600))
        bw = (logv - 2) * scale
        p.append(rect(x0 + 120, y - 9, bw, 18, color[1], color[2], 3))
        p.append(text(x0 + 120 + bw + 5, y + 4, note, 8.5, color[3], 700))
    p.append(text(214, 410, "Prompt Tuning 比全量微调少约 27,000 倍", 9.5, GREEN[3], 700, "middle"))

    # right: percent trainable by size
    p.append(rect(422, 96, 304, 330, "#f8fafc", GRID, 12))
    p.append(text(574, 122, "可训练参数占比（length 100）", 11, INK, 700, "middle"))
    sizes = [("Small", 0.0665), ("Base", 0.0310), ("Large", 0.0131), ("XL", 0.00718), ("XXL", 0.00368)]
    for i, (name, pct) in enumerate(sizes):
        y = 168 + i * 42
        p.append(text(444, y + 4, name, 9, BODY, 600))
        bw = pct / 0.07 * 170
        color = GREEN if pct < 0.01 else ORANGE
        p.append(rect(500, y - 8, bw, 16, color[1], color[2], 3))
        p.append(text(500 + bw + 4, y + 4, f"{pct:.5f}%", 8, color[3], 700))
    p.append(line(500 + 170 * (0.01 / 0.07), 150, 500 + 170 * (0.01 / 0.07), 388, RED[0], 1.2, True))
    p.append(text(500 + 170 * (0.01 / 0.07) + 4, 404, "0.01%", 8.5, RED[3], 700))
    p.append(footer("length 5 时 XXL 是 20,480（0.00018%，约 5 个数量级）；length 100 时是 409,600（0.00368%）", 505))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-gap-closing": fig01,
        "fig02-architecture": fig02,
        "fig03-prompt-length": fig03,
        "fig04-pretraining": fig04,
        "fig05-lm-adaptation": fig05,
        "fig06-domain-shift": fig06,
        "fig07-ensemble": fig07,
        "fig08-param-efficiency": fig08,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
