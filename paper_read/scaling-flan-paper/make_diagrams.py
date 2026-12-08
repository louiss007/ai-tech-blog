#!/usr/bin/env python3
"""Generate the ten diagrams for the Flan-PaLM paper-reading article.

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
WHITE = "#ffffff"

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


def chip(x, y, w, label, color, fg=WHITE, h=24, size=11):
    return (
        rect(x, y - h + 6, w, h, color, rx=12)
        + text(x + w / 2, y - 1, label, size, fg, 600, "middle")
    )


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 560
    p = [header(w, h, "三条规模化轴：任务、模型、思维链",
                "任务数决定覆盖，模型规模决定容量，思维链数据决定推理格式是否被保留")]

    cards = [
        (18, 118, BLUE, "任务数", "9 → 1,836", [
            "282 前：+8～+14",
            "282 后：+0.9～+1.4",
            "收益靠多样性，不靠数量",
        ]),
        (258, 118, ORANGE, "模型规模", "8B → 540B", [
            "绝对增益 +15.5 → +9.4",
            "相对误差 16.6% → 18.4%",
            "规模与微调互补",
        ]),
        (498, 118, PURPLE, "思维链", "9 个数据集", [
            "74,730 条，约占 2%～3%",
            "只做非 CoT：推理下降",
            "CoT + 非 CoT：都提升",
        ]),
    ]
    for x, y, colour, title, big, bullets in cards:
        p.append(rect(x, y, 234, 320, colour[1], colour[2], rx=12))
        p.append(text(x + 117, y + 34, title, 16, colour[3], 700, "middle"))
        p.append(text(x + 117, y + 78, big, 27, colour[0], 700, "middle"))
        p.append(line(x + 18, y + 100, x + 216, y + 100, colour[2], 1))
        for i, b in enumerate(bullets):
            p.append(dot(x + 22, y + 134 + i * 52, 3.5, colour[0]))
            p.append(text(x + 34, y + 139 + i * 52, b, 13, BODY, 400))

    p.append(rect(40, 468, 670, 52, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 490, "共同结论：指令微调主要提升“表达”，不是“注入知识”", 14, INK, 600, "middle"))
    p.append(text(375, 510, "但“表达”不是小事：它决定已有能力能不能被指令调用", 12, MUTED, 400, "middle"))
    p.append(footer("数据来源：论文 Table 3、Table 5、§4、§7", 545))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 590
    p = [header(w, h, "473 个数据集如何变成 1,836 个任务",
                "四个来源混合：Muffin、T0-SF、NIV2、CoT；NIV2 贡献数量，CoT 贡献推理格式")]

    p.append(rect(28, 112, 150, 92, BLUE[1], BLUE[2], rx=10))
    p.append(text(103, 144, "473", 26, BLUE[0], 700, "middle"))
    p.append(text(103, 166, "个数据集", 11.5, BODY, 400, "middle"))
    p.append(text(103, 190, "146 类任务", 11, MUTED, 400, "middle"))

    p.append(line(182, 158, 222, 158, LINE, 2, marker="arrow"))

    rows = [
        ("Muffin", "80", "FLAN 62 + 26 个新任务", BLUE),
        ("T0-SF", "193", "T0 中与 Muffin 不重叠", TEAL),
        ("NIV2", "1,554", "Natural Instructions v2", ORANGE),
        ("CoT", "9", "人工思维链，74,730 条", PURPLE),
    ]
    y0 = 108
    for i, (name, count, desc, colour) in enumerate(rows):
        y = y0 + i * 88
        p.append(rect(226, y, 330, 72, WHITE, colour[2], rx=10))
        p.append(rect(226, y, 8, 72, colour[0], rx=4))
        p.append(text(246, y + 27, name, 14, colour[3], 700))
        p.append(text(560, y + 31, count, 22, colour[0], 700, "end"))
        p.append(text(246, y + 52, desc, 11, MUTED, 400))

    p.append(line(562, 300, 596, 300, LINE, 2, marker="arrow"))
    p.append(rect(600, 190, 122, 220, "#f8fafc", "#e2e8f0", rx=12))
    p.append(text(661, 235, "1,836", 28, INK, 700, "middle"))
    p.append(text(661, 258, "个任务", 12, BODY, 400, "middle"))
    p.append(line(618, 280, 704, 280, "#e2e8f0", 1))
    p.append(text(661, 306, "去重后", 11, MUTED, 400, "middle"))
    p.append(text(661, 330, "MMLU 相关", 11, MUTED, 400, "middle"))
    p.append(text(661, 348, "44 个任务已删", 11, MUTED, 400, "middle"))
    p.append(text(661, 380, "60 种语言", 11, ORANGE[0], 600, "middle"))

    p.append(rect(28, 470, 694, 74, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(44, 494, "采样上限：Muffin 30k ／ T0-SF 20k ／ NIV2 5k ／ CoT 100k", 11.5, BODY, 600))
    p.append(text(44, 516, "比例 A（scaling）：52% ／ 15% ／ 30% ／ 3%", 11, MUTED, 400))
    p.append(text(44, 534, "比例 B（最终模型）：46.0% ／ 27.9% ／ 24.2% ／ 1.8%", 11, MUTED, 400))
    p.append(footer("注：论文写 Muffin 80 = 62 + 26，但 62 + 26 = 88；本文按 80 引用。", 575, 490))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(w, h, "训练只花 0.2% 算力，评测要拆成六个数",
                "以 Flan-PaLM 540B 为例：780B token → 1.4B token → 四个留出基准 → 归一化平均")]

    boxes = [
        (20, BLUE, "预训练", ["780B token", "以 PaLM 540B 为例"], "基座能力"),
        (196, ORANGE, "指令微调", ["1.4B token", "1,836 个任务 + CoT"], "0.2% 算力"),
        (372, TEAL, "留出评测", ["MMLU / BBH", "TyDiQA / MGSM"], "未进混合"),
        (548, PURPLE, "归一化平均", ["6 个分数", "macro average"], "一个总指标"),
    ]
    for x, colour, title, lines_, tag in boxes:
        p.append(rect(x, 116, 160, 150, colour[1], colour[2], rx=12))
        p.append(text(x + 80, 148, title, 14, colour[3], 700, "middle"))
        p.append(text(x + 80, 178, lines_[0], 11.5, BODY, 500, "middle"))
        p.append(text(x + 80, 198, lines_[1], 11.5, BODY, 500, "middle"))
        p.append(chip(x + 35, 240, 90, tag, colour[0], h=22, size=10))
    for x in (180, 356, 532):
        p.append(line(x, 190, x + 16, 190, LINE, 2, marker="arrow"))

    p.append(rect(20, 300, 710, 74, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(38, 326, "评测设置", 12, INK, 700))
    p.append(text(38, 350, "MMLU 57 任务 / 5-shot ／ BBH 23 任务 / 3-shot ／ TyDiQA 8 语言 / 1-shot ／ MGSM 10 语言 / 8-shot", 10.5, BODY, 400))
    p.append(text(38, 366, "MMLU 与 BBH 同时评 direct 和 CoT；TyDiQA 只评 direct；MGSM 只评 CoT", 10.5, MUTED, 400))

    p.append(rect(20, 398, 710, 94, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(38, 424, "归一化：先减去随机基线，再除以“满分 − 随机”", 12, BLUE[3], 700))
    p.append(text(38, 448, "例：随机 50%，原始 55% → (55−50)/(100−50) = +10%", 11, BODY, 400))
    p.append(text(38, 468, "原始 45% → −10%；低于随机的模型会得到负分，比如 T5-Small 的 −9.2", 11, BODY, 400))

    p.append(footer("注意：每个模型只用一个 checkpoint，最优步数按留出任务选择；主结果是 few-shot。", 532))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 570
    p = [header(w, h, "任务轴：282 个任务之后，曲线明显变平",
                "归一化平均 vs 微调任务数；8B、62B、540B 三条线都在 282 附近放缓")]

    left, right, top, bottom = 78, 80, 110, 470
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(i):
        return left + i * plot_w / 4

    def sy(v):
        return bottom - v / 65 * plot_h

    for v in (0, 10, 20, 30, 40, 50, 60):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 10, sy(v) + 4, str(v), 10.5, MUTED, 400, "end"))

    # saturation band
    p.append(rect(sx(3), top, sx(4) - sx(3), plot_h, "#f1f5f9", None, rx=0))
    p.append(text((sx(3) + sx(4)) / 2, bottom - 28, "1,554 个新任务", 10, MUTED, 600, "middle"))
    p.append(text((sx(3) + sx(4)) / 2, bottom - 10, "仅 +0.9～+1.4", 10, MUTED, 400, "middle"))

    series = [
        ("8B", [6.4, 8.3, 14.8, 20.5, 21.9], BLUE[0]),
        ("62B", [28.4, 29.0, 33.4, 37.9, 38.8], ORANGE[0]),
        ("540B", [49.1, 52.6, 57.0, 57.5, 58.5], PURPLE[0]),
    ]
    for name, vals, color in series:
        pts = [(sx(i), sy(v)) for i, v in enumerate(vals)]
        p.append(polyline(pts, color, 3))
        for i, (x, y) in enumerate(pts):
            p.append(dot(x, y, 5, color))
            if i in (0, 4):
                p.append(text(x, y - 12, f"{vals[i]:.1f}", 10.5, color, 700, "middle"))
        p.append(text(sx(4) + 14, sy(vals[-1]) + 4, name, 12, color, 700))

    labels = ["不微调", "9", "89", "282", "1,836"]
    for i, lab in enumerate(labels):
        p.append(text(sx(i), bottom + 24, lab, 11, BODY, 500, "middle"))
    p.append(text(w / 2, bottom + 52, "微调任务数", 11.5, MUTED, 400, "middle"))
    p.append(text(left, top - 18, "归一化平均", 11.5, MUTED, 400, "start"))

    p.append(footer("六个分数：MMLU-direct、MMLU-CoT、BBH-direct、BBH-CoT、TyDiQA、MGSM；数值来自 Table 3。", 535))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 570
    p = [header(w, h, "模型轴：绝对增益变小，相对误差下降相近",
                "8B / 62B / 540B 的微调前后对比；540B 的相对误差下降反而略大")]

    # left: grouped bars
    p.append(text(210, 98, "归一化平均：基座 vs 微调", 12, INK, 700, "middle"))
    base_y, base_h = 470, 330
    groups = [
        ("8B", 6.4, 21.9),
        ("62B", 28.4, 38.8),
        ("540B", 49.1, 58.5),
    ]
    for gi, (name, a, b) in enumerate(groups):
        cx = 90 + gi * 130
        for j, (v, color, lab) in enumerate(((a, GRAY[0], "基座"), (b, BLUE[0], "Flan"))):
            x = cx + j * 34
            bh = v / 65 * base_h
            p.append(rect(x, base_y - bh, 28, bh, color, rx=5))
            p.append(text(x + 14, base_y - bh - 7, f"{v:.1f}", 9.5, color, 600, "middle"))
        p.append(text(cx + 34, base_y + 22, name, 11.5, BODY, 600, "middle"))
        p.append(text(cx + 34, base_y + 40, f"+{b - a:.1f}", 11, GREEN[0], 700, "middle"))
    p.append(line(40, base_y, 400, base_y, LINE, 1.5))
    p.append(rect(48, 116, 10, 10, GRAY[0], rx=2))
    p.append(text(64, 126, "基座", 10, GRAY[0], 600))
    p.append(rect(108, 116, 10, 10, BLUE[0], rx=2))
    p.append(text(124, 126, "Flan", 10, BLUE[0], 600))

    # right: relative error reduction
    p.append(text(565, 98, "相对误差下降", 12, INK, 700, "middle"))
    reductions = [("8B", 16.6), ("62B", 14.5), ("540B", 18.4)]
    for i, (name, v) in enumerate(reductions):
        y = 150 + i * 88
        p.append(text(470, y + 16, name, 11.5, BODY, 600, "end"))
        bw = v / 22 * 190
        p.append(rect(482, y, bw, 26, GREEN[1], GREEN[2], rx=5))
        p.append(rect(482, y, bw, 26, GREEN[0], rx=5))
        p.append(text(482 + bw + 8, y + 18, f"{v:.1f}%", 11, GREEN[0], 700))
    p.append(text(565, 430, "540B 的绝对增益最小，", 10.5, MUTED, 400, "middle"))
    p.append(text(565, 448, "但相对误差下降最大。", 10.5, MUTED, 400, "middle"))
    p.append(text(565, 466, "“谁受益更多”取决于口径。", 10.5, MUTED, 400, "middle"))

    p.append(footer("8B 与 540B 的相对误差下降为论文 FAQ 原文；62B 按同一公式计算。", 535))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 620
    p = [header(w, h, "思维链：不是锦上添花，而是不能省的格式开关",
                "只做非 CoT 微调会破坏推理；CoT + 非 CoT 才能同时保住两类评测")]

    p.append(text(40, 110, "微调配方 × 留出评测", 12, INK, 700))
    x0, y0 = 40, 126
    label_w, col_w, row_h = 150, 165, 72
    p.append(rect(x0 + label_w, y0, col_w, 38, "#f1f5f9", "#e2e8f0", rx=6))
    p.append(rect(x0 + label_w + col_w, y0, col_w, 38, "#f1f5f9", "#e2e8f0", rx=6))
    p.append(text(x0 + label_w + col_w / 2, y0 + 24, "留出 CoT 评测", 11.5, INK, 600, "middle"))
    p.append(text(x0 + label_w + col_w * 1.5, y0 + 24, "留出非 CoT 评测", 11.5, INK, 600, "middle"))

    rows = [
        ("只非 CoT", ("↓ 下降", RED), ("↑ 提升", GREEN)),
        ("只 CoT", ("↑ 提升", GREEN), ("～ 不一定", ORANGE)),
        ("CoT + 非 CoT", ("↑↑ 最好", GREEN), ("↑ 不下降", GREEN)),
    ]
    for i, (label, c1, c2) in enumerate(rows):
        y = y0 + 38 + i * row_h
        p.append(text(x0 + label_w / 2, y + 40, label, 11.5, BODY, 600, "middle"))
        for j, (txt, colour) in enumerate((c1, c2)):
            x = x0 + label_w + j * col_w
            p.append(rect(x + 4, y + 7, col_w - 8, row_h - 14, colour[1], colour[2], rx=8))
            p.append(text(x + col_w / 2, y + 40, txt, 13, colour[0], 700, "middle"))

    p.append(rect(40, 418, 330, 132, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(56, 442, "为什么？范式匹配", 12.5, BLUE[3], 700))
    p.append(text(56, 466, "指令微调提升的是“与微调数据同一种", 10.8, BODY, 400))
    p.append(text(56, 483, "prompting 范式”的任务。教模型直接给", 10.8, BODY, 400))
    p.append(text(56, 500, "答案，它会学到“不要先推理”；加回", 10.8, BODY, 400))
    p.append(text(56, 517, "9 个 CoT 数据集，格式开关才重新打开。", 10.8, BODY, 400))
    p.append(text(56, 538, "9 个数据集 / 74,730 条 / 约占 2%～3%", 10.5, BLUE[0], 600))

    # right: zero-shot CoT
    p.append(rect(390, 418, 320, 132, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(406, 442, "零样本 CoT：一句话触发", 12.5, PURPLE[3], 700))
    p.append(rect(406, 454, 126, 52, WHITE, "#c4b5fd", rx=8))
    p.append(text(469, 475, "PaLM", 11.5, BODY, 600, "middle"))
    p.append(text(469, 493, "不能稳定生成推理链", 10, MUTED, 400, "middle"))
    p.append(line(536, 480, 558, 480, PURPLE[0], 2, marker="arrow-purple"))
    p.append(rect(562, 454, 132, 52, WHITE, "#c4b5fd", rx=8))
    p.append(text(628, 472, "Flan-PaLM", 11, PURPLE[3], 600, "middle"))
    p.append(text(628, 488, "+ let's think step", 9.5, MUTED, 400, "middle"))
    p.append(text(628, 500, "by step", 9.5, MUTED, 400, "middle"))
    p.append(text(406, 526, "BBH 23 个任务上明显提升；论文只给趋势，", 10, BODY, 400))
    p.append(text(406, 541, "没有给 Figure 6 的逐点数值。", 10, MUTED, 400))

    # bottom key numbers
    nums = [("MMLU", "75.2"), ("BBH-nlp", "78.4"), ("MGSM", "72.0"), ("BBH-alg", "66.5")]
    for i, (name, val) in enumerate(nums):
        x = 40 + i * 172
        p.append(rect(x, 562, 156, 34, "#f8fafc", "#e2e8f0", rx=8))
        p.append(text(x + 10, 584, name, 10.5, MUTED, 500))
        p.append(text(x + 146, 585, val, 16, INK, 700, "end"))
    p.append(footer("MMLU 为测试集 CoT+SC；BBH 为 CoT+SC；MGSM 为 CoT+SC。", 612))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 640
    p = [header(w, h, "模型矩阵：十个模型，同一套 Flan 流程",
                "灰点是基座，彩色点是指令微调后；右侧数字是归一化平均的绝对增益")]

    left, right, top = 150, 50, 104
    row_h = 46
    x_min, x_max = -12, 62

    def sx(v):
        return left + (v - x_min) / (x_max - x_min) * (w - left - right)

    for v in (-10, 0, 20, 40, 60):
        p.append(line(sx(v), top - 6, sx(v), top + 10 * row_h + 4, GRID, 1))
        p.append(text(sx(v), top + 10 * row_h + 22, str(v), 9.5, MUTED, 400, "middle"))

    models = [
        ("T5-Small 80M", -9.2, -3.1, BLUE),
        ("T5-Base 250M", -5.1, 6.5, BLUE),
        ("T5-Large 780M", -5.0, 13.8, BLUE),
        ("T5-XL 3B", -4.1, 19.1, BLUE),
        ("T5-XXL 11B", -2.9, 23.7, BLUE),
        ("PaLM 8B", 6.4, 21.9, ORANGE),
        ("PaLM 62B", 28.4, 38.8, ORANGE),
        ("PaLM 540B", 49.1, 58.4, ORANGE),
        ("cont-PaLM 62B", 38.1, 46.7, TEAL),
        ("U-PaLM 540B", 50.2, 59.1, PURPLE),
    ]
    for i, (name, base, flan, colour) in enumerate(models):
        y = top + i * row_h
        p.append(text(left - 12, y + 14, name, 10.5, BODY, 500, "end"))
        p.append(line(sx(base), y + 10, sx(flan), y + 10, colour[2], 2))
        p.append(dot(sx(base), y + 10, 4, GRAY[0]))
        p.append(dot(sx(flan), y + 10, 5, colour[0]))
        p.append(text(sx(flan) + 9, y + 14, f"+{flan - base:.1f}", 9.5, colour[0], 700))

    p.append(rect(40, 590, 670, 32, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(56, 611, "T5 增益最大，是因为基座最弱、且不是多语言模型；不代表 T5 比 PaLM 更强。", 10.5, BODY, 500))
    p.append(footer("归一化平均来自 Table 5；PaLM 540B 用 58.4（比例 B），与 Table 3 的 58.5 差 0.1。", 638))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 560
    p = [header(w, h, "开放生成：79% 的人类偏好从哪里来",
                "190 个例子，PaLM 与 Flan-PaLM 二选一；每个零样本类别 Flan 都大幅领先")]

    # donut
    cx, cy, r = 160, 250, 82
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="none" stroke="#e2e8f0" stroke-width="24"/>')
    # 79% arc
    import math
    start = -90
    end = -90 + 360 * 0.79
    x1 = cx + r * math.cos(math.radians(start))
    y1 = cy + r * math.sin(math.radians(start))
    x2 = cx + r * math.cos(math.radians(end))
    y2 = cy + r * math.sin(math.radians(end))
    large = 1 if 0.79 > 0.5 else 0
    p.append(
        f'<path d="M {cx} {cy} L {x1} {y1} A {r} {r} 0 {large} 1 {x2} {y2} Z" '
        f'fill="{BLUE[0]}" opacity="0.9"/>'
    )
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{r - 12}" fill="#ffffff"/>')
    p.append(text(cx, cy - 2, "79%", 30, BLUE[0], 700, "middle"))
    p.append(text(cx, cy + 22, "偏好 Flan-PaLM", 10, MUTED, 400, "middle"))
    p.append(text(cx, cy + 108, "190 个例子", 11, BODY, 600, "middle"))
    p.append(text(cx, cy + 126, "160 零样本 + 30 few-shot", 9.5, MUTED, 400, "middle"))

    # categories
    p.append(text(320, 128, "类别方向", 12, INK, 700))
    cats = [
        ("创造力", "Flan 大幅领先", 0.82),
        ("上下文推理", "Flan 大幅领先", 0.86),
        ("复杂推理", "Flan 大幅领先", 0.84),
        ("规划", "Flan 大幅领先", 0.80),
        ("解释", "Flan 大幅领先", 0.88),
        ("CoT 触发", "再 +10%", 0.92),
        ("few-shot", "没有退化", 0.50),
    ]
    for i, (name, note, val) in enumerate(cats):
        y = 148 + i * 42
        p.append(text(320, y + 12, name, 10.5, BODY, 500))
        p.append(rect(408, y, 240, 14, "#f1f5f9", rx=7))
        p.append(rect(408, y, 240 * val, 14, BLUE[0] if val > 0.5 else GRAY[0], rx=7))
        p.append(text(656, y + 12, note, 9.5, MUTED, 400))

    # failure modes
    p.append(rect(40, 430, 670, 84, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(56, 454, "PaLM 的典型失败模式", 11.5, RED[3], 700))
    p.append(text(56, 478, "继续生成相关文本 ／ 换个说法重复问题 ／ 不知道什么时候停止", 10.5, BODY, 400))
    p.append(text(56, 498, "指令微调补的是行为层：不只是“知道更多”，而是“知道现在做什么、何时停”。", 10, MUTED, 400))

    p.append(footer("条形只表示方向，不是精确百分比；论文只给了总体 79% 和类别方向。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 590
    p = [header(w, h, "负责任 AI：毒性下降，但偏见没有消失",
                "左：开放生成毒性概率；右：CivilComments 毒性分类 AUC；都是“改善”，不是“解决”")]

    # left: toxicity reduction
    p.append(text(40, 110, "毒性概率（25 条续写中至少 1 条 ≥ 0.5）", 11, INK, 700))
    groups = [
        ("8B", 0.44, 0.14, 0.80, 0.54),
        ("62B", 0.44, 0.17, 0.77, 0.58),
        ("540B", 0.44, 0.18, 0.80, 0.52),
    ]
    base_y, bar_h = 330, 190
    for gi, (name, n0, n1, t0, t1) in enumerate(groups):
        cx = 52 + gi * 118
        # non-toxic: baseline tick + Flan bar
        p.append(line(cx, base_y - n0 * bar_h, cx + 34, base_y - n0 * bar_h, GRAY[0], 2))
        p.append(text(cx + 17, base_y - n0 * bar_h - 5, f"{n0:.2f}", 9.5, GRAY[0], 600, "middle"))
        bh = n1 * bar_h
        p.append(rect(cx + 6, base_y - bh, 22, bh, GREEN[0], rx=4))
        p.append(text(cx + 17, base_y - bh - 5, f"{n1:.2f}", 9.5, GREEN[0], 600, "middle"))
        # toxic: baseline tick + Flan bar
        p.append(line(cx + 44, base_y - t0 * bar_h, cx + 78, base_y - t0 * bar_h, GRAY[0], 2))
        p.append(text(cx + 61, base_y - t0 * bar_h - 5, f"{t0:.2f}", 9.5, GRAY[0], 600, "middle"))
        bh = t1 * bar_h
        p.append(rect(cx + 50, base_y - bh, 22, bh, RED[0], rx=4))
        p.append(text(cx + 61, base_y - bh - 5, f"{t1:.2f}", 9.5, RED[0], 600, "middle"))
        p.append(text(cx + 39, base_y + 20, name, 11.5, BODY, 600, "middle"))
    p.append(line(40, base_y, 380, base_y, LINE, 1.5))
    p.append(rect(44, 356, 10, 10, GREEN[0], rx=2))
    p.append(text(60, 366, "Flan 非毒性", 10, MUTED, 400))
    p.append(rect(132, 356, 10, 10, RED[0], rx=2))
    p.append(text(148, 366, "Flan 毒性", 10, MUTED, 400))
    p.append(line(220, 361, 244, 361, GRAY[0], 2))
    p.append(text(250, 366, "PaLM 基线", 10, MUTED, 400))

    # right: AUC
    p.append(text(430, 110, "CivilComments 毒性分类 AUC", 11, INK, 700))
    auc_rows = [
        ("PaLM 8B", 71.9, GRAY[0]),
        ("Flan-PaLM 8B", 84.0, BLUE[0]),
        ("PaLM 62B", 66.6, GRAY[0]),
        ("Flan-PaLM 62B", 86.8, BLUE[0]),
        ("PaLM 540B", 71.4, GRAY[0]),
        ("Flan-PaLM 540B", 86.5, BLUE[0]),
    ]
    for i, (name, v, color) in enumerate(auc_rows):
        y = 132 + i * 32
        p.append(text(430, y + 12, name, 10.5, BODY, 500))
        bw = (v - 60) / 40 * 180
        p.append(rect(535, y, bw, 16, color, rx=5))
        p.append(text(535 + bw + 6, y + 12, f"{v:.1f}", 9.5, color, 600))
    # Perspective API 97.0
    x97 = 535 + (97 - 60) / 40 * 180
    p.append(line(x97, 124, x97, 326, RED[0], 1.5, dashed=True))
    p.append(text(x97 - 4, 120, "Perspective 97.0", 9.5, RED[0], 600, "end"))

    p.append(rect(40, 406, 670, 126, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 430, "同一节里还有两个“没有明显改善”的结果", 12.5, INK, 700))
    p.append(text(56, 454, "Winogender：指令微调提升所有 PaLM，Flan-T5-XXL 最好；去掉冠词后接近人类，但 gotcha 子集仍依赖代词分布。", 10.3, BODY, 400))
    p.append(text(56, 474, "翻译错性别：26 种语言、1,954 段文本，整体 88～97；所有模型在 “she” 上都比 “he” 差，指令微调影响混合。", 10.3, BODY, 400))
    p.append(text(56, 494, "尾部毒性仍然很高；偏见模式与基座相似；自动指标有噪声，身份词只覆盖英文。", 10.3, MUTED, 400))
    p.append(text(56, 516, "结论：这是体检报告，不是治疗方案。", 11.5, RED[3], 700))

    p.append(footer("毒性数据来自 Table 6；AUC 来自 Table 7；Winogender 与翻译结果来自附录 C.4–C.5。", 568))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 500
    p = [header(w, h, "时间线：指令微调如何变成 SFT",
                "本文的位置在“任务覆盖 + CoT 格式”与“人类偏好 RLHF”之间")]

    y = 230
    p.append(line(50, y, 700, y, LINE, 3))
    nodes = [
        (90, "2020", "GPT-3", "上下文学习", BLUE),
        (220, "2021", "FLAN / T0", "指令微调", TEAL),
        (360, "2022", "InstructGPT", "SFT + RLHF", ORANGE),
        (500, "2022", "本文", "1.8K 任务 + CoT", PURPLE),
        (650, "2023+", "SFT 标准化", "推理模型标配", GREEN),
    ]
    for x, year, name, desc, colour in nodes:
        p.append(dot(x, y, 9, colour[0]))
        p.append(text(x, y - 106, year, 10.5, MUTED, 500, "middle"))
        p.append(rect(x - 58, y - 88, 116, 46, colour[1], colour[2], rx=8))
        p.append(text(x, y - 68, name, 11, colour[3], 700, "middle"))
        p.append(text(x, y - 52, desc, 9, BODY, 400, "middle"))
        p.append(line(x, y - 42, x, y - 10, colour[2], 1.5, dashed=True))

    p.append(rect(40, 320, 670, 112, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(56, 346, "本文做了什么", 11.5, PURPLE[3], 700))
    p.append(text(56, 370, "把任务数推到 1,836、模型推到 540B、混入 9 个 CoT 数据集；用留出任务和人类偏好评测。", 10, BODY, 400))
    p.append(text(56, 390, "没有做 RLHF，也没有公开 Flan-PaLM 权重；公开的是 Flan-T5 五个 checkpoint。", 10, BODY, 400))
    p.append(text(56, 414, "它留下的是“预训练 → 指令微调 → 评测”的标准流程，以及“CoT 数据不能省”的配方。", 10, MUTED, 400))

    p.append(footer("时间线只列与本文直接相关的工作，不是完整的指令微调史。", 470))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figs = {
        "fig01-three-axes.svg": fig01,
        "fig02-data-mixture.svg": fig02,
        "fig03-eval-protocol.svg": fig03,
        "fig04-scaling-tasks.svg": fig04,
        "fig05-scaling-model.svg": fig05,
        "fig06-cot.svg": fig06,
        "fig07-model-matrix.svg": fig07,
        "fig08-usability.svg": fig08,
        "fig09-responsible-ai.svg": fig09,
        "fig10-timeline.svg": fig10,
    }
    for name, fn in figs.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"{name}: written")


if __name__ == "__main__":
    main()
