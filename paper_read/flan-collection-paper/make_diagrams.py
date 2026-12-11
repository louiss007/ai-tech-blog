#!/usr/bin/env python3
"""Generate the eight diagrams for the Flan Collection paper-reading article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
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


def dot(x, y, r, fill, stroke="#ffffff", sw=1.5):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
    )


def star(x, y, r, fill, stroke="#ffffff"):
    # simple five-point star
    import math
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{x + rr * math.cos(ang):.2f},{y + rr * math.sin(ang):.2f}")
    return (
        f'<polygon points="{" ".join(pts)}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="1"/>'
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
    {text(width / 2, 44, title, 23, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.2, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, h, title, sub, color, highlight=False):
    fill = color[1]
    stroke = color[0] if highlight else color[2]
    out = [rect(x, y, w, h, fill, stroke, 7)]
    if highlight:
        out.append(rect(x, y, 5, h, color[0], None, 2))
    out.append(text(x + 12, y + 20, title, 10.6, color[3], 700))
    out.append(text(x + 12, y + 37, sub, 8.4, MUTED, 400))
    return "".join(out)


# ------------------------------------------------------------------ fig 1
def fig01():
    w, h = 750, 620
    p = [header(w, h, "公开指令微调集合的三波浪潮",
                "Flan 2022 站在第二波的交汇处：把此前的集合、模板与方法合到一起")]

    lanes = [
        (104, BLUE, "第一波 · 把任务写成指令（2020–2021）", [
            ("UnifiedQA", "2020.05 · 46 任务", False),
            ("Natural Inst.", "2021.04 · 61 任务", False),
            ("Flan 2021", "2021.09 · 62 任务", False),
            ("P3 / T0", "2021.10 · 62 任务", False),
            ("MetaICL", "2021.10 · 100 任务", False),
        ]),
        (262, ORANGE, "第二波 · 做大、多语言、加 CoT（2022）", [
            ("Super-Natural", "2022.04 · 1,556 任务", False),
            ("GLM-130B", "2022.10 · 130B", False),
            ("xP3", "2022.11 · 多语言", False),
            ("OPT-IML", "2022.12 · 2,067 任务", False),
            ("Flan 2022", "2022.10 · 1,836 任务", True),
        ]),
        (420, TEAL, "新方向 · 合成数据与人类反馈（2022–）", [
            ("Unnatural Inst.", "2022.12 · 合成数据", False),
            ("Self-Instruct", "2022.12 · 自生成", False),
            ("InstructGPT", "2022.03 · 人类反馈", False),
        ]),
    ]

    for y, color, label, items in lanes:
        p.append(rect(24, y, 702, 112, "#ffffff", GRAY[2], 10))
        p.append(rect(24, y, 7, 112, color[0], None, 3))
        p.append(text(44, y + 24, label, 11.4, color[3], 700))
        n = len(items)
        cw = 126 if n == 5 else 190
        gap = (702 - 40 - n * cw) / (n - 1)
        for i, (title, sub, hi) in enumerate(items):
            cx = 44 + i * (cw + gap)
            p.append(chip(cx, y + 40, cw, 52, title, sub, color, hi))

    # bracket / summary
    p.append(rect(24, 552, 702, 44, GREEN[1], GREEN[2], 9))
    p.append(text(40, 579, "Flan 2022 = Flan 2021 + P3++ + Super-Natural Instructions + 推理/对话/程序合成；混合 ZS/FS/CoT", 10.2, GREEN[3], 600))
    p.append(footer("任务数按 Figure 2 的标注；不同工作对“任务”的定义不同，数字只能作量级参考。", 612))
    return "".join(p)


# ------------------------------------------------------------------ fig 2
def fig02():
    w, h = 750, 560
    p = [header(w, h, "四个设计决定：各管一段指标",
                "不是四个“越多越好”的开关，而是四种不同的数据组织方式")]

    cards = [
        (24, 100, BLUE, "A · 混合 prompt 设置", [
            "zero-shot + few-shot + CoT",
            "5% few-shot 就抬高 zero-shot",
            "峰值落在 10–90% 的宽区间",
        ], "主收益：few-shot 鲁棒性"),
        (382, 100, ORANGE, "B · 任务规模化", [
            "8 → 1,836 个任务",
            "Held-In 约 200 后回落",
            "Held-Out 到 1,836 仍在涨",
        ], "主收益：新任务迁移"),
        (24, 300, PURPLE, "C · 输入反转", [
            "(x, y) → (y, x)",
            "问答：答案 → 问题",
            "30% 混入；Held-Out 受益",
        ], "主收益：泛化，不是保持"),
        (382, 300, TEAL, "D · 数据源配平", [
            "留一法排序来源",
            "Flan 2021 / T0-SF 最重要",
            "CoT 任务少但不能省",
        ], "主收益：整体指标"),
    ]

    for x, y, color, title, bullets, note in cards:
        p.append(rect(x, y, 344, 176, "#ffffff", color[2], 12))
        p.append(rect(x, y, 344, 7, color[0], None, 3))
        p.append(text(x + 18, y + 32, title, 14, color[3], 700))
        for i, b in enumerate(bullets):
            p.append(text(x + 18, y + 58 + i * 24, "· " + b, 10.4, BODY, 400))
        p.append(rect(x + 14, y + 132, 316, 30, color[1], None, 6))
        p.append(text(x + 26, y + 152, note, 9.8, color[3], 600))

    p.append(rect(24, 500, 702, 34, GRAY[1], GRAY[2], 8))
    p.append(text(38, 522, "四个方法改善不同指标，不能互相替代；Table 1 的消融正是把它们逐个拿掉。", 10.2, BODY, 400))
    p.append(footer("四个方法之外，模板工程（指令位置、分隔符、选项格式）很可能是第五个因素，但论文没有专门消融。", 556))
    return "".join(p)


# ------------------------------------------------------------------ fig 3
def fig03():
    w, h = 750, 540
    p = [header(w, h, "一把尺子：Held-In、CoT 与 Held-Out",
                "同一个 T5-XL 3B 基座；每个指标再分成 zero-shot / few-shot 两个数")]

    # training collection box
    p.append(rect(24, 96, 470, 230, "#ffffff", BLUE[2], 12))
    p.append(text(40, 120, "Flan 2022 指令微调集合（1,836 任务）", 12, BLUE[3], 700))

    p.append(rect(40, 136, 438, 82, BLUE[1], BLUE[2], 9))
    p.append(text(54, 158, "Held-In · 8 个任务", 11.5, BLUE[3], 700))
    p.append(text(54, 178, "BoolQ、ARC-e、ARC-c、AI2 Science", 9.6, BODY, 400))
    p.append(text(54, 196, "ANLI R1/R2/R3、RTE（4 QA + 4 NLI）", 9.6, BODY, 400))
    p.append(text(54, 212, "衡量：对已见任务的“保持”", 9.2, MUTED, 400))

    p.append(rect(40, 228, 438, 82, PURPLE[1], PURPLE[2], 9))
    p.append(text(54, 250, "CoT · 5 个任务", 11.5, PURPLE[3], 700))
    p.append(text(54, 270, "GSM8K、StrategyQA、SVAMP、ASDiv、CommonsenseQA", 9.4, BODY, 400))
    p.append(text(54, 288, "衡量：逐步推理的“格式”", 9.2, MUTED, 400))

    # held-out box
    p.append(rect(516, 96, 210, 230, RED[1], RED[2], 12))
    p.append(text(532, 120, "Held-Out", 12.5, RED[3], 700))
    p.append(text(532, 142, "MMLU · 57 个考试", 10.2, BODY, 500))
    p.append(text(532, 162, "BBH · 23 个任务", 10.2, BODY, 500))
    p.append(text(532, 184, "不在指令微调集合里", 9.4, MUTED, 400))
    p.append(text(532, 204, "衡量：对新任务的“迁移”", 9.2, MUTED, 400))
    p.append(text(532, 236, "注意：不等于", 9.2, RED[3], 600))
    p.append(text(532, 254, "“预训练没见过”", 9.2, RED[3], 600))
    p.append(text(532, 282, "MMLU 已从 SNI 删除；", 8.6, MUTED, 400))
    p.append(text(532, 298, "污染分析未做。", 8.6, MUTED, 400))

    # reading guide
    p.append(rect(24, 348, 702, 130, GRAY[1], GRAY[2], 10))
    p.append(text(40, 372, "Table 1 怎么读", 11.5, INK, 700))
    p.append(text(40, 396, "每个单元格 = zero-shot / few-shot 两个数；斜杠左边是 zero-shot，右边是 few-shot。", 10.0, BODY, 400))
    p.append(text(40, 416, "例：50.3 / 52.4 是同一个模型在两种推理设置下的 MMLU，不是两个模型。", 10.0, BODY, 400))
    p.append(text(40, 436, "不要跨列比较：某列的 zero-shot 不能和另一列的 few-shot 直接比。", 10.0, BODY, 400))
    p.append(text(40, 456, "主表没有误差棒；+0.1、+0.0 这类差异不要当成稳定效应。", 10.0, RED[3], 600))

    p.append(footer("Held-In 是训练集合内任务的验证集；Held-Out 是集合外任务。两者不是“训练 vs 测试”的简单二分。", 516))
    return "".join(p)


# ------------------------------------------------------------------ fig 4
def fig04():
    w, h = 750, 540
    p = [header(w, h, "混合 prompt：少量另一设置，就能抬高两边",
                "横轴是训练时 few-shot 模板的比例；两条线分别是 zero-shot 与 few-shot 评测")]

    xs = [0, 5, 10, 20, 30, 50, 70, 90, 100]
    left_zero = [60, 68, 69.5, 70, 69.8, 69.5, 69.8, 69.5, 63.5]
    left_few = [60, 67, 69, 68.5, 72, 69.5, 69.5, 69.5, 55]
    right_zero = [34, 40, 42, 42.5, 42, 45, 44, 43.5, 41.5]
    right_few = [35, 42, 43, 42.5, 42, 44, 44.5, 44, 42]

    def panel(x0, x1, y0, y1, vmin, vmax, title, zero, few, ylab):
        out = []
        out.append(rect(x0 - 44, y0 - 40, x1 - x0 + 66, y1 - y0 + 92, "#ffffff", GRAY[2], 10))
        out.append(text(x0 - 28, y0 - 18, title, 11.5, INK, 700))
        def yv(v):
            return y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)
        for tick in range(vmin, vmax + 1, 2 if vmax - vmin > 12 else 1):
            out.append(line(x0, yv(tick), x1, yv(tick), GRID, 1))
            out.append(text(x0 - 8, yv(tick) + 3, str(tick), 7.6, MUTED, 400, "end"))
        for i, xv in enumerate(xs):
            xx = x0 + (x1 - x0) * xv / 100
            out.append(text(xx, y1 + 18, str(xv), 7.4, MUTED, 400, "middle"))
        out.append(text((x0 + x1) / 2, y1 + 34, "训练时 few-shot 模板比例（%）", 8.2, MUTED, 400, "middle"))
        out.append(text(x0 - 32, (y0 + y1) / 2, ylab, 8.2, MUTED, 400, "middle").replace(
            f'x="{x0 - 32}"', f'x="{x0 - 32}" transform="rotate(-90 {x0 - 32} {(y0 + y1) / 2})"'))
        # curves
        pz = [(x0 + (x1 - x0) * xv / 100, yv(v)) for xv, v in zip(xs, zero)]
        pf = [(x0 + (x1 - x0) * xv / 100, yv(v)) for xv, v in zip(xs, few)]
        out.append(polyline(pz, RED[0], 2.4))
        out.append(polyline(pf, PURPLE[0], 2.4))
        for xx, yy in pz:
            out.append(dot(xx, yy, 3, RED[0], "#ffffff", 1))
        for xx, yy in pf:
            out.append(dot(xx, yy, 3, PURPLE[0], "#ffffff", 1))
        return "".join(out)

    p.append(panel(92, 350, 150, 360, 54, 76, "Held-In", left_zero, left_few, "Accuracy (%)"))
    p.append(panel(470, 700, 150, 360, 32, 48, "Held-Out MMLU", right_zero, right_few, "Accuracy (%)"))

    # annotations above the panels
    p.append(rect(96, 84, 254, 22, RED[1], RED[2], 6))
    p.append(text(108, 99, "5% few-shot：zero-shot 跳升", 9.0, RED[3], 600))
    p.append(rect(468, 84, 254, 22, PURPLE[1], PURPLE[2], 6))
    p.append(text(480, 99, "10%+ zero-shot：few-shot 改善", 9.0, PURPLE[3], 600))
    p.append(rect(268, 414, 214, 24, "#ffffff", GRAY[2], 6))
    p.append(text(375, 431, "峰值：10–90% 的宽区间", 9.6, INK, 700, "middle"))

    # legend
    p.append(rect(190, 472, 10, 10, RED[0], None, 2))
    p.append(text(206, 481, "Zero-Shot Eval", 8.8, BODY, 400))
    p.append(rect(320, 472, 10, 10, PURPLE[0], None, 2))
    p.append(text(336, 481, "Few-Shot Eval", 8.8, BODY, 400))

    p.append(rect(24, 500, 702, 30, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 520, "示意：按论文 Figure 3 的趋势重绘，不是逐点数据；论文只给趋势与峰值区间。", 9.8, ORANGE[3], 500))
    p.append(footer("机制解释：减少训练/推理的格式错配，让模型同时学会“读指令”和“从示例推断任务”。", 556))
    return "".join(p)


# ------------------------------------------------------------------ fig 5
def fig05():
    w, h = 750, 590
    p = [header(w, h, "任务规模化：Held-In 见顶，Held-Out 继续涨",
                "五个 T5 尺寸 × 8 档任务数；曲线按论文 Figure 4 的趋势重绘")]

    tasks = [8, 25, 50, 100, 200, 400, 800, 1836]
    colors = {
        "Small": ("#94a3b8", [51, 50, 51, 52, 51, 50, 49, 48]),
        "Base": ("#f59e0b", [55, 55, 56, 61, 63, 61, 59, 57]),
        "Large": ("#84cc16", [64, 64, 66, 70, 72, 74, 72, 70]),
        "XL": ("#2563eb", [70, 70, 71, 74, 75, 75, 73, 71]),
        "XXL": ("#15803d", [81, 81, 82, 83, 83, 84, 83, 82]),
    }
    colors_out = {
        "Small": ("#94a3b8", [24, 25, 26, 29, 28, 31, 29, 29]),
        "Base": ("#f59e0b", [24, 27, 29, 33, 36, 38, 40, 41]),
        "Large": ("#84cc16", [26, 28, 31, 38, 41, 42, 41, 42]),
        "XL": ("#2563eb", [26, 28, 31, 39, 44, 45, 47, 48]),
        "XXL": ("#15803d", [45, 47, 51, 52, 53, 54, 54, 55]),
    }

    def panel(x0, x1, y0, y1, vmin, vmax, title, data, ylab, peaks, dys):
        out = []
        out.append(rect(x0 - 46, y0 - 42, x1 - x0 + 70, y1 - y0 + 100, "#ffffff", GRAY[2], 10))
        out.append(text(x0 - 30, y0 - 20, title, 11.5, INK, 700))
        def yv(v):
            return y1 - (y1 - y0) * (v - vmin) / (vmax - vmin)
        def xv(i):
            # log-spaced ordinal positions, uniformly spaced for readability
            return x0 + (x1 - x0) * i / (len(tasks) - 1)
        for tick in range(vmin, vmax + 1, 10 if vmax - vmin > 20 else 5):
            out.append(line(x0, yv(tick), x1, yv(tick), GRID, 1))
            out.append(text(x0 - 8, yv(tick) + 3, str(tick), 7.6, MUTED, 400, "end"))
        for i, t in enumerate(tasks):
            out.append(text(xv(i), y1 + 18, str(t), 7.0, MUTED, 400, "middle"))
        out.append(text((x0 + x1) / 2, y1 + 34, "任务数（8 → 1,836）", 8.2, MUTED, 400, "middle"))
        out.append(text(x0 - 32, (y0 + y1) / 2, ylab, 8.2, MUTED, 400, "middle").replace(
            f'x="{x0 - 32}"', f'x="{x0 - 32}" transform="rotate(-90 {x0 - 32} {(y0 + y1) / 2})"'))
        for name, (color, vals) in data.items():
            pts = [(xv(i), yv(v)) for i, v in enumerate(vals)]
            out.append(polyline(pts, color, 2.1))
            for xx, yy in pts:
                out.append(dot(xx, yy, 2.7, color, "#ffffff", 1))
            pi = peaks[name]
            out.append(star(xv(pi), yv(vals[pi]) - 9, 5.2, "#f59e0b", "#ffffff"))
            out.append(text(xv(pi) + 9, yv(vals[pi]) + dys[name], name, 7.6, color, 700))
        return "".join(out)

    p.append(panel(94, 352, 142, 330, 40, 90, "Held-In Tasks", colors, "Accuracy (%)",
                   {"Small": 3, "Base": 4, "Large": 5, "XL": 5, "XXL": 5},
                   {"Small": -12, "Base": -12, "Large": 18, "XL": -12, "XXL": -12}))
    p.append(panel(472, 706, 142, 330, 20, 60, "Held-Out MMLU", colors_out, "Accuracy (%)",
                   {"Small": 6, "Base": 7, "Large": 7, "XL": 7, "XXL": 7},
                   {"Small": -12, "Base": 18, "Large": -12, "XL": -12, "XXL": -12}))

    p.append(text(94, 404, "Held-In：约 200 后回落", 9.2, RED[3], 700))
    p.append(text(94, 420, "大模型见顶更晚、回落更少", 8.2, MUTED, 400))
    p.append(text(472, 404, "Held-Out：到 1,836 仍在涨", 9.2, GREEN[3], 700))
    p.append(text(472, 420, "只有 Small 提前见顶", 8.2, MUTED, 400))

    # legend
    lx = 110
    for name, (color, _) in colors.items():
        p.append(line(lx, 454, lx + 18, 454, color, 2.4))
        p.append(text(lx + 23, 458, name, 8.2, BODY, 400))
        lx += 92

    p.append(rect(24, 486, 702, 54, GRAY[1], GRAY[2], 9))
    p.append(text(38, 508, "Held-In 衡量“保持”，Held-Out 衡量“迁移”；任务越多，前者可能被稀释，后者仍受益。", 9.8, BODY, 500))
    p.append(text(38, 528, "论文假设所有任务平等计数；来源质量、难度、多样性没有控制。", 9.8, MUTED, 400))
    p.append(footer("示意：按 Figure 4 的趋势重绘，不是逐点数据；正文另有一处任务数写作 1,873。", 570))
    return "".join(p)


# ------------------------------------------------------------------ fig 6
def fig06():
    w, h = 750, 590
    p = [header(w, h, "输入反转：买的是迁移，不是保持",
                "把 (x, y) 反过来变成 (y, x)；论文按 30% 混入，每 10 条常规配 3 条反转")]

    # examples
    cards = [
        (24, "问答", ["问题 x", "答案 y"], "答案 y", "问题 x"),
        (258, "对话", ["历史", "下一轮"], "当前轮", "历史"),
        (492, "CoT", ["query", "answer + explanation"], "任一元素", "其余排列"),
    ]
    for x, title, left, right_a, right_b in cards:
        p.append(rect(x, 96, 234, 150, "#ffffff", PURPLE[2], 10))
        p.append(rect(x, 96, 234, 6, PURPLE[0], None, 3))
        p.append(text(x + 14, 120, title, 11.5, PURPLE[3], 700))
        p.append(text(x + 14, 144, "原方向", 8.4, MUTED, 600))
        p.append(text(x + 14, 162, " → ".join(left), 9.6, BODY, 500))
        p.append(line(x + 14, 178, x + 220, 178, GRAY[2], 1))
        p.append(text(x + 14, 198, "反转方向", 8.4, MUTED, 600))
        p.append(text(x + 14, 216, f"{right_a} → {right_b}", 9.6, PURPLE[3], 600))
        p.append(text(x + 14, 236, "同一批样本，多一个任务", 8.2, MUTED, 400))

    # bar chart of drops
    p.append(text(40, 282, "去掉输入反转后，各指标的下降（zero-shot / few-shot）", 11.5, INK, 700))
    labels = ["Held-In", "CoT", "MMLU", "BBH", "BBH-CoT"]
    zeros = [0.0, 3.6, 8.6, 7.8, 18.2]
    fews = [0.7, 10.6, 11.2, 15.1, 22.2]
    x0, y0 = 190, 306
    bw, gap = 34, 12
    scale = 16.0  # px per point
    for i, lab in enumerate(labels):
        yy = y0 + i * 42
        p.append(text(x0 - 14, yy + 18, lab, 9.4, BODY, 600, "end"))
        p.append(rect(x0, yy, zeros[i] * scale, 14, BLUE[1], BLUE[2], 2))
        p.append(rect(x0, yy + 17, fews[i] * scale, 14, ORANGE[1], ORANGE[2], 2))
        zlabel = "0.0" if zeros[i] == 0 else f"−{zeros[i]:.1f}"
        p.append(text(x0 + zeros[i] * scale + 6, yy + 11, zlabel, 7.8, BLUE[3], 600))
        p.append(text(x0 + fews[i] * scale + 6, yy + 28, f"−{fews[i]:.1f}", 7.8, ORANGE[3], 600))

    p.append(rect(40, 522, 670, 34, RED[1], RED[2], 8))
    p.append(text(54, 544, "Held-In 几乎不变；Held-Out 大幅下降 → 反转增强的是迁移能力，不是已见任务的保持。", 9.8, RED[3], 600))
    p.append(footer("30% 是启发式比例，论文没有扫描 10%/50%/100%；也不是所有任务都可反转。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig 7
def fig07():
    w, h = 750, 580
    p = [header(w, h, "数据源配平：来源的重要性取决于指标",
                "留一法：从等权混合里每次去掉一个来源，看 MMLU、CoT、Held-In 怎么变")]

    rows = [
        ("All（等权）", 47.3, GRAY[0], False),
        ("− Flan 2021", 45.7, RED[0], True),
        ("− T0-SF", 44.7, RED[0], True),
        ("− Super-Natural", 46.8, ORANGE[0], False),
        ("− CoT", 46.8, ORANGE[0], False),
        ("− Program Synth.", 46.8, ORANGE[0], False),
        ("− Dialog", 47.1, GRAY[0], False),
        ("All（加权）", 48.1, GREEN[0], False),
    ]

    x0, x1 = 210, 690
    y = 112
    def xv(v):
        return x0 + (x1 - x0) * (v - 43.5) / 5.2
    for tick in (44, 45, 46, 47, 48):
        p.append(line(xv(tick), 96, xv(tick), 348, GRID, 1))
        p.append(text(xv(tick), 90, str(tick), 8.0, MUTED, 400, "middle"))
    p.append(text((x0 + x1) / 2, 352, "MMLU（%）", 8.6, MUTED, 400, "middle"))
    for i, (label, v, color, hot) in enumerate(rows):
        yy = y + i * 30
        p.append(text(x0 - 14, yy + 5, label, 9.2, RED[3] if hot else BODY, 600 if hot else 400, "end"))
        p.append(rect(x0, yy - 9, xv(v) - x0, 18, color, None, 3))
        p.append(text(xv(v) + 7, yy + 5, f"{v:.1f}", 8.8, color, 700))

    # right callout: CoT metric
    p.append(rect(420, 392, 306, 132, PURPLE[1], PURPLE[2], 10))
    p.append(text(436, 416, "换到 CoT 指标", 11.5, PURPLE[3], 700))
    p.append(text(436, 442, "去掉 CoT 数据：CoT 41.4 → 29.1", 10.2, BODY, 500))
    p.append(text(436, 466, "同一操作：Held-In 64.9 → 65.6", 10.2, BODY, 500))
    p.append(text(436, 490, "MMLU 47.3 → 46.8", 10.2, BODY, 500))
    p.append(text(436, 512, "结论：不能只看一个指标排名来源。", 9.6, PURPLE[3], 600))

    p.append(rect(24, 392, 376, 132, GRAY[1], GRAY[2], 10))
    p.append(text(40, 416, "等权 vs 加权", 11.5, INK, 700))
    p.append(text(40, 442, "等权：64.9 / 41.4 / 47.3", 10.2, BODY, 500))
    p.append(text(40, 466, "加权：66.4 / 40.1 / 48.1", 10.2, BODY, 500))
    p.append(text(40, 490, "Held-In +1.5、MMLU +0.8、CoT −1.3", 9.6, ORANGE[3], 600))
    p.append(text(40, 512, "加权不是全面更好，是一次取舍。", 9.6, MUTED, 400))

    p.append(footer("46% / 28% / 25% 是 Flan 2022 的近似权重；其中 46% 实际是 Muffin（Flan 2021 + 对话/程序合成）。", 556))
    return "".join(p)


# ------------------------------------------------------------------ fig 8
def fig08():
    w, h = 750, 590
    p = [header(w, h, "单任务微调：Flan-T5 是更好的起点",
                "左：12 个任务上 Flan→FT 相对 T5→FT 的提升；右：收敛趋势示意")]

    rows = [
        ("AI2 Science", 16.7, BLUE[0]),
        ("ARC", 8.7, BLUE[0]),
        ("RTE", 7.8, BLUE[0]),
        ("ANLI", 4.0, BLUE[0]),
        ("BoolQ", 2.7, BLUE[0]),
        ("SQuAD v2", 2.4, BLUE[0]),
        ("CosmosQA", 1.0, BLUE[0]),
        ("CondaQA", 2.6, TEAL[0]),
        ("PubmedQA", 2.3, TEAL[0]),
        ("WANLI", 1.6, TEAL[0]),
        ("MedNLI", 0.1, TEAL[0]),
        ("CxC", 0.0, TEAL[0]),
    ]

    x0, x1 = 150, 492
    y = 104
    def xv(v):
        return x0 + (x1 - x0) * v / 18.0
    for tick in (0, 5, 10, 15):
        p.append(line(xv(tick), 92, xv(tick), 442, GRID, 1))
        p.append(text(xv(tick), 86, f"+{tick}", 7.8, MUTED, 400, "middle"))
    for i, (label, v, color) in enumerate(rows):
        yy = y + i * 28
        p.append(text(x0 - 12, yy + 5, label, 8.8, BODY, 500, "end"))
        p.append(rect(x0, yy - 8, max(1.5, xv(v) - x0), 16, color, None, 3))
        p.append(text(xv(v) + 6, yy + 5, f"+{v:.1f}", 8.2, color, 700))

    # legend
    p.append(rect(x0, 458, 10, 10, BLUE[0], None, 2))
    p.append(text(x0 + 15, 467, "Held-In 任务", 8.4, BODY, 400))
    p.append(rect(x0 + 110, 458, 10, 10, TEAL[0], None, 2))
    p.append(text(x0 + 125, 467, "Held-Out 任务", 8.4, BODY, 400))

    # right convergence schematic
    cx0, cx1, cy0, cy1 = 548, 714, 140, 330
    p.append(rect(cx0 - 24, 96, 200, 300, "#ffffff", GRAY[2], 10))
    p.append(text(cx0 - 8, 120, "收敛示意", 11.5, INK, 700))
    p.append(line(cx0, cy1, cx1, cy1, LINE, 1.2))
    p.append(line(cx0, cy1, cx0, cy0, LINE, 1.2))
    p.append(text(cx0 - 8, cy1 + 18, "0", 7.2, MUTED, 400, "middle"))
    p.append(text(cx1, cy1 + 18, "200", 7.2, MUTED, 400, "middle"))
    p.append(text((cx0 + cx1) / 2, cy1 + 32, "微调步数", 8.0, MUTED, 400, "middle"))
    p.append(text(cx0 - 12, (cy0 + cy1) / 2, "Acc", 8.0, MUTED, 400, "middle").replace(
        f'x="{cx0 - 12}"', f'x="{cx0 - 12}" transform="rotate(-90 {cx0 - 12} {(cy0 + cy1) / 2})"'))

    t5 = [(cx0, 300), (cx0 + 40, 286), (cx0 + 90, 270), (cx0 + 140, 258), (cx1, 250)]
    fl = [(cx0, 300), (cx0 + 30, 262), (cx0 + 70, 226), (cx0 + 120, 205), (cx1, 196)]
    p.append(polyline(t5, GRAY[0], 2.2, dashed=True))
    p.append(polyline(fl, BLUE[0], 2.8))
    for xx, yy in t5:
        p.append(dot(xx, yy, 3, GRAY[0], "#ffffff", 1))
    for xx, yy in fl:
        p.append(dot(xx, yy, 3, BLUE[0], "#ffffff", 1))
    p.append(text(cx0 + 8, 194, "Flan-T5 起点", 8.6, BLUE[3], 700))
    p.append(text(cx0 + 8, 236, "T5 起点", 8.6, GRAY[0], 500))
    p.append(text(cx0 + 4, 352, "更少步数 · 更高峰值", 8.8, BLUE[3], 600))

    p.append(rect(24, 478, 702, 46, GREEN[1], GREEN[2], 9))
    p.append(text(38, 500, "12 个任务全部 Pareto 改善；PubmedQA 上 Flan-T5 不再微调（约 53）也超过 T5 微调（约 47）。", 9.6, GREEN[3], 600))
    p.append(text(38, 518, "但 CxC、MedNLI 接近 0，WANLI 只有 +1.6；这不是“所有任务都大涨”。", 9.2, MUTED, 400))
    p.append(footer("左图数字来自 Figure 5 的绿色标注；右图按 Figure 6 的趋势重绘，不是逐点数据。", 566))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-collections-timeline.svg": fig01(),
        "fig02-four-methods.svg": fig02(),
        "fig03-eval-setup.svg": fig03(),
        "fig04-mixed-prompts.svg": fig04(),
        "fig05-task-scaling.svg": fig05(),
        "fig06-input-inversion.svg": fig06(),
        "fig07-source-balance.svg": fig07(),
        "fig08-single-task.svg": fig08(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
