#!/usr/bin/env python3
"""Generate the eight diagrams for the P-Tuning v2 paper-reading article.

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


def rect(x, y, w, h, fill, stroke=None, rx=10):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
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


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def legend_bar(p, entries, y, x=95, gap=175):
    """entries: (label, palette)."""
    for label, color in entries:
        p.append(rect(x, y - 11, 16, 12, color[1], color[2], 3))
        p.append(text(x + 24, y, label, 11, BODY, 600))
        x += gap


def vbar_panel(p, x0, y0, w, h, groups, methods, ymin, ymax, ticks,
               group_labels, bar_w=30, gap=5, label_size=10, value_size=8):
    """Vertical grouped bars. groups: list of (center_x, [values])."""
    for t in ticks:
        y = y0 + h - (t - ymin) / (ymax - ymin) * h
        p.append(line(x0, y, x0 + w, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:g}", 9, MUTED, 400, "end"))

    for cx, values in groups:
        total = len(methods) * bar_w + (len(methods) - 1) * gap
        start = cx - total / 2
        for i, (v, (_, color)) in enumerate(zip(values, methods)):
            bx = start + i * (bar_w + gap)
            top = y0 + h - (v - ymin) / (ymax - ymin) * h
            p.append(rect(bx, top, bar_w, y0 + h - top, color[1], color[2], 4))
            p.append(text(bx + bar_w / 2, top - 5, f"{v:.1f}", value_size,
                          color[3], 700, "middle"))

    for cx, label in zip([g[0] for g in groups], group_labels):
        p.append(text(cx, y0 + h + 18, label, label_size, BODY, 600, "middle"))
    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 580
    p = [header(w, h, "单层 prompt tuning 的两处不通用",
                "左：四个模型的 8 项平均差；右：BERT-large 的序列标注")]

    # ---- top: average gap to fine-tuning
    p.append(rect(28, 92, 694, 224, "#f8fafc", GRID, 12))
    p.append(text(46, 116, "A. 跨规模：与微调的平均差（8 项）", 13, INK, 700))
    p.append(text(704, 116, "单位：分", 9, MUTED, 400, "end"))

    x0, zero, scale = 150, 400, 9.0
    rows = [
        ("BERT-large", -13.59, +1.56),
        ("RoBERTa-large", -24.56, -0.44),
        ("GLM-xlarge 2B", -7.60, -0.99),
        ("GLM-xxlarge 10B", -2.14, -0.96),
    ]
    for t in [-25, -20, -15, -10, -5, 0, 5]:
        x = zero + t * scale
        p.append(line(x, 138, x, 286, GRID, 1))
        p.append(text(x, 302, f"{t:+d}" if t else "0", 8.5, MUTED, 400, "middle"))
    p.append(line(zero, 132, zero, 292, LINE, 1.2))

    for i, (label, pt, v2) in enumerate(rows):
        y = 150 + i * 34
        p.append(text(140, y + 4, label, 10, BODY, 600, "end"))
        for j, (v, color) in enumerate(((pt, GRAY), (v2, ORANGE))):
            by = y - 9 + j * 18
            if v >= 0:
                p.append(rect(zero, by, v * scale, 13, color[1], color[2], 3))
                p.append(text(zero + v * scale + 4, by + 10, f"{v:+.1f}", 8.5,
                              color[3], 700))
            else:
                p.append(rect(zero + v * scale, by, -v * scale, 13,
                              color[1], color[2], 3))
                p.append(text(zero + v * scale - 4, by + 10, f"{v:+.1f}", 8.5,
                              color[3], 700, "end"))

    legend_bar(p, [("单层 PT", GRAY), ("P-Tuning v2", ORANGE)], 326, x=235, gap=180)
    p.append(text(375, 344, "单层 PT 的差距随规模缩小；v2 在四个规模上都落在 ±1.6 分内",
                  9.5, MUTED, 600, "middle"))

    # ---- bottom: sequence labeling, BERT-large
    p.append(rect(28, 360, 694, 172, "#fffdf5", ORANGE[2], 12))
    p.append(text(46, 384, "B. 跨任务：BERT-large 的序列标注", 13, INK, 700))
    methods = [("微调", GRAY), ("单层 PT", BLUE), ("v2", ORANGE)]
    groups = [
        (155, [91.1, 8.5, 86.0]),
        (310, [81.9, 50.2, 73.5]),
        (465, [92.8, 81.9, 90.2]),
        (620, [85.6, 73.6, 84.5]),
    ]
    vbar_panel(p, 95, 398, 545, 100, groups, methods, 0, 100,
               [0, 25, 50, 75, 100],
               ["SQuAD1.1 F1", "SQuAD2.0 F1", "CoNLL03", "CoNLL04"],
               bar_w=22, gap=4, label_size=9, value_size=7.5)
    legend_bar(p, methods, 544, x=250, gap=120)
    p.append(footer("SQuAD 1.1 的单层 PT 只有 8.5 F1；SQuAD 2.0 上三个模型都塌缩到 50.2/50.2", 572))
    return "".join(p)


def fig02():
    w, h = 750, 640
    p = [header(w, h, "从输入层到每一层", "橙色 = 可训练；蓝色 = 冻结的预训练语言模型（示意）")]

    # Panel A: single layer
    p.append(rect(28, 92, 694, 210, "#f8fafc", GRID, 12))
    p.append(text(48, 118, "A. 单层 prompt tuning（Lester / P-Tuning v1）", 14, INK, 700))
    p.append(text(700, 118, "任务参数约 0.01% 量级", 10, MUTED, 600, "end"))

    # input sequence
    seq = [
        (48, 140, 86, "[x]", GRAY),
        (142, 140, 100, "h₀ … hᵢ", ORANGE),
        (250, 140, 86, "[MASK]", BLUE),
    ]
    for x, y, bw, label, color in seq:
        p.append(rect(x, y, bw, 32, color[1], color[2], 7))
        p.append(text(x + bw / 2, y + 21, label, 11, color[3], 700, "middle"))
    p.append(line(335, 156, 380, 156, LINE, 1.5, marker="arrow"))

    # frozen stack
    p.append(rect(384, 134, 286, 52, BLUE[1], BLUE[2], 8))
    p.append(text(527, 156, "Transformer 层 1 … L（冻结）", 12, BLUE[3], 700, "middle"))
    p.append(text(527, 174, "连续 prompt 不进入中间层", 9.5, MUTED, 400, "middle"))

    p.append(text(48, 214, "问题：prompt 容量被输入长度限制；对输出的影响要穿过所有层，比较间接。",
                  10, BODY, 500))
    p.append(text(48, 240, "同样的 prefix 只在入口出现一次，中间层没有任务特定的可训练信号。",
                  10, MUTED, 400))

    # Panel B: v2
    p.append(rect(28, 318, 694, 250, "#fffdf5", ORANGE[2], 12))
    p.append(text(48, 344, "B. P-Tuning v2：每一层都加 prefix", 14, ORANGE[3], 700))
    p.append(text(700, 344, "任务参数 0.1%–3%", 10, ORANGE[3], 700, "end"))

    # layers with prefix
    lx, ly, lw, lh, gap = 60, 366, 210, 38, 12
    for i in range(4):
        y = ly + i * (lh + gap)
        p.append(rect(lx, y, 92, lh, ORANGE[1], ORANGE[2], 7))
        p.append(text(lx + 46, y + 24, f"h^{i + 1}", 11, ORANGE[3], 700, "middle"))
        p.append(rect(lx + 100, y, lw - 100, lh, BLUE[1], BLUE[2], 7))
        p.append(text(lx + 100 + (lw - 100) / 2, y + 24, f"Transformer 层 {i + 1}",
                      10.5, BLUE[3], 700, "middle"))
        if i < 3:
            p.append(line(lx + 46, y + lh, lx + 46, y + lh + gap, ORANGE[0], 1.8,
                          marker="arrow-orange"))
            p.append(line(lx + 100 + (lw - 100) / 2, y + lh,
                          lx + 100 + (lw - 100) / 2, y + lh + gap, BLUE[0], 1.8,
                          marker="arrow-blue"))
    p.append(text(165, 584, "每一层都有任务特定的可训练 prefix；越深越接近输出", 9.5, MUTED, 400, "middle"))

    # right side: output + head
    p.append(rect(390, 386, 300, 60, BLUE[1], BLUE[2], 8))
    p.append(text(540, 410, "最后一层表示", 12, BLUE[3], 700, "middle"))
    p.append(text(540, 431, "token 级表示 / [CLS]", 9.5, MUTED, 400, "middle"))
    p.append(line(540, 452, 540, 478, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(rect(390, 482, 300, 56, PURPLE[1], PURPLE[2], 8))
    p.append(text(540, 506, "随机初始化分类头", 12, PURPLE[3], 700, "middle"))
    p.append(text(540, 525, "线性层；不用 verbalizer", 9.5, MUTED, 400, "middle"))
    p.append(line(270, 408, 386, 408, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(328, 400, "前向", 9, MUTED, 400, "middle"))

    p.append(footer("deep prompt 把任务容量从输入层扩散到每一层；分类头让方法适用于 token 级任务", 612))
    return "".join(p)


def fig03():
    w, h = 750, 500
    p = [header(w, h, "BERT-large：8 个 SuperGLUE 任务",
                "微调 / 单层 PT / P-Tuning v2；dev 集")]

    methods = [("微调", GRAY), ("单层 PT", BLUE), ("v2", ORANGE)]
    groups = [
        (110, [77.7, 67.2, 75.8]),
        (190, [94.6, 80.4, 94.6]),
        (270, [69.0, 55.0, 73.0]),
        (350, [70.5, 59.6, 70.6]),
        (430, [70.6, 44.2, 72.8]),
        (510, [70.4, 53.5, 78.3]),
        (590, [74.9, 63.0, 75.1]),
        (670, [68.3, 64.4, 68.3]),
    ]
    vbar_panel(p, 62, 120, 640, 285, groups, methods, 0, 100,
               [0, 20, 40, 60, 80, 100],
               ["BoolQ", "CB", "COPA", "MultiRC", "ReCoRD", "RTE", "WiC", "WSC"],
               bar_w=18, gap=4, label_size=9, value_size=7.5)

    p.append(text(375, 448, "平均差：v2 +1.56  ·  单层 PT -13.59", 12, INK, 700, "middle"))
    p.append(text(375, 470, "RTE 上 v2 高 7.9；BoolQ 低 1.9；CB 与 WSC 持平", 10, MUTED, 600, "middle"))
    legend_bar(p, methods, 492, x=245, gap=110)
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "四个规模上的平均差距",
                "8 个 SuperGLUE 任务的平均分差（相对微调）；数值来自 Table 2")]

    x0, wpanel = 60, 630
    zero = x0 + wpanel * 0.78
    scale = 9.0
    for t in [-25, -20, -15, -10, -5, 0, 5]:
        x = zero + t * scale
        p.append(line(x, 110, x, 320, GRID, 1))
        p.append(text(x, 338, f"{t:+d}" if t else "0", 9, MUTED, 400, "middle"))
    p.append(line(zero, 104, zero, 326, LINE, 1.3))

    rows = [
        ("BERT-large 335M", -13.59, +1.56),
        ("RoBERTa-large 355M", -24.56, -0.44),
        ("GLM-xlarge 2B", -7.60, -0.99),
        ("GLM-xxlarge 10B", -2.14, -0.96),
    ]
    for i, (label, pt, v2) in enumerate(rows):
        y = 136 + i * 46
        p.append(text(150, y + 4, label, 11, BODY, 600, "end"))
        p.append(rect(zero + min(pt * scale, 0), y - 11, abs(pt * scale), 15,
                      GRAY[1], GRAY[2], 3))
        p.append(text(zero + pt * scale - 5, y + 1, f"{pt:+.1f}", 9, GRAY[3], 700, "end"))
        p.append(rect(zero + min(v2 * scale, 0), y + 7, abs(v2 * scale), 15,
                      ORANGE[1], ORANGE[2], 3))
        p.append(text(zero + v2 * scale + (5 if v2 >= 0 else -5), y + 19,
                      f"{v2:+.1f}", 9, ORANGE[3], 700,
                      "start" if v2 >= 0 else "end"))

    legend_bar(p, [("单层 PT", GRAY), ("P-Tuning v2", ORANGE)], 368, x=250, gap=170)
    p.append(footer("单层 PT：随规模从 -24.6 收敛到 -2.1；v2：四个规模都在 -1.0 到 +1.6 之间", 406))
    return "".join(p)


def fig05():
    w, h = 750, 500
    p = [header(w, h, "序列标注：单层 PT 的塌缩与 v2 的恢复",
                "左为 SQuAD 1.1 F1，右为 CoNLL03 F1；dev 集")]

    methods = [("微调", GRAY), ("单层 PT", BLUE), ("v2", ORANGE)]

    # left: SQuAD 1.1
    p.append(rect(28, 92, 344, 300, "#f8fafc", GRID, 12))
    p.append(text(200, 118, "SQuAD 1.1（F1）", 13, INK, 700, "middle"))
    groups = [
        (100, [91.1, 8.5, 86.0]),
        (200, [94.6, 12.0, 94.4]),
        (300, [95.5, 19.0, 95.7]),
    ]
    vbar_panel(p, 58, 140, 290, 200, groups, methods, 0, 100,
               [0, 25, 50, 75, 100], ["BERT-l", "RoBERTa-l", "DeBERTa-x"],
               bar_w=20, gap=5, label_size=9, value_size=7.5)
    p.append(text(200, 380, "单层 PT：8.5 / 12.0 / 19.0", 9.5, RED[3], 700, "middle"))

    # right: CoNLL03
    p.append(rect(392, 92, 330, 300, "#f8fafc", GRID, 12))
    p.append(text(557, 118, "CoNLL03（micro-F1）", 13, INK, 700, "middle"))
    groups = [
        (465, [92.8, 81.9, 90.2]),
        (557, [92.6, 86.1, 92.8]),
        (649, [93.1, 90.2, 93.1]),
    ]
    vbar_panel(p, 420, 140, 280, 200, groups, methods, 0, 100,
               [0, 25, 50, 75, 100], ["BERT-l", "RoBERTa-l", "DeBERTa-x"],
               bar_w=20, gap=5, label_size=9, value_size=7.5)
    p.append(text(557, 380, "NER 上 v2 已接近微调", 9.5, GREEN[3], 700, "middle"))

    legend_bar(p, methods, 426, x=270, gap=110)
    p.append(text(375, 456, "SQuAD 2.0 的单层 PT 在三个模型上都是 50.2/50.2（塌缩），v2 回到 69.7–88.4 EM",
                  9.5, MUTED, 600, "middle"))
    p.append(footer("QA 是最难的任务：v2 解决了「学不会」，但没有保证「和微调一样好」", 486))
    return "".join(p)


def fig06():
    w, h = 750, 600
    p = [header(w, h, "Prompt depth：相同参数量，放得越深越好",
                "固定加 prompt 的层数 k，比较从浅层开始与从深层开始（BERT-large 消融）")]

    # left stack: ascending
    p.append(text(190, 112, "升序：从浅层开始加", 13, INK, 700, "middle"))
    x, y0, bw, bh, gap = 120, 132, 140, 12, 3
    for i in range(24):
        # bottom is layer 1
        y = y0 + (23 - i) * (bh + gap)
        if i < 8:
            color = ORANGE
        else:
            color = GRAY
        p.append(rect(x, y, bw, bh, color[1], color[2], 2))
    p.append(text(190, 124, "输出 ↑", 9, MUTED, 600, "middle"))
    p.append(text(190, 506, "输入 ↓", 9, MUTED, 600, "middle"))
    p.append(text(190, 532, "浅层 1–8 层有 prompt", 10, ORANGE[3], 700, "middle"))
    p.append(text(190, 550, "中间层到输出没有任务信号", 9.5, MUTED, 400, "middle"))

    # right stack: descending
    p.append(text(560, 112, "降序：从深层开始加", 13, INK, 700, "middle"))
    x2 = 490
    for i in range(24):
        y = y0 + (23 - i) * (bh + gap)
        if i >= 16:
            color = ORANGE
        else:
            color = GRAY
        p.append(rect(x2, y, bw, bh, color[1], color[2], 2))
    p.append(text(560, 124, "输出 ↑", 9, MUTED, 600, "middle"))
    p.append(text(560, 506, "输入 ↓", 9, MUTED, 600, "middle"))
    p.append(text(560, 532, "深层 17–24 层有 prompt", 10, ORANGE[3], 700, "middle"))
    p.append(text(560, 550, "相同参数量，效果更好", 9.5, ORANGE[3], 600, "middle"))

    # middle note
    p.append(rect(320, 170, 100, 150, "#ffffff", GRID, 8))
    p.append(text(370, 196, "同 k", 13, INK, 700, "middle"))
    p.append(text(370, 220, "相同", 9.5, MUTED, 400, "middle"))
    p.append(text(370, 236, "参数量", 9.5, MUTED, 400, "middle"))
    p.append(text(370, 268, "降序 ≥", 12, ORANGE[3], 700, "middle"))
    p.append(text(370, 286, "升序", 12, ORANGE[3], 700, "middle"))
    p.append(line(272, 245, 316, 245, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(424, 245, 468, 245, ORANGE[0], 2, marker="arrow-orange"))

    p.append(footer("RTE 上只给 17–24 层加 prompt，就接近「所有层都加」；增益来自位置，不只是容量", 582))
    return "".join(p)


def fig07():
    w, h = 750, 540
    p = [header(w, h, "Prompt length 与重参数化：都没有唯一解",
                "左为长度示意（非精确数值），右为 MLP / embedding 的任务依赖")]

    # left: length curves
    p.append(rect(28, 92, 380, 350, "#f8fafc", GRID, 12))
    p.append(text(218, 118, "Prompt 长度与任务类型（示意）", 13, INK, 700, "middle"))
    x0, y0, pw, ph = 72, 152, 300, 210
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    p.append(text(x0 + pw, y0 + ph + 32, "prompt 长度", 9.5, MUTED, 400, "end"))
    p.append(text(x0 - 30, y0 + ph / 2, "效果", 9.5, MUTED, 400, "middle"))
    for t in [0, 20, 50, 100, 120]:
        x = x0 + t / 120 * pw
        p.append(line(x, y0 + ph, x, y0 + ph + 4, LINE, 1))
        p.append(text(x, y0 + ph + 16, str(t), 8.5, MUTED, 400, "middle"))

    # simple task: peaks early
    simple = []
    for t in range(0, 121, 4):
        v = 0.55 + 0.40 * (1 - ((t - 15) / 70) ** 2)
        v = max(0.08, min(1.0, v))
        simple.append((x0 + t / 120 * pw, y0 + ph - v * ph))
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in simple),
                      BLUE[0], 2.4))

    # sequence task: rises, plateaus near 100
    seq = []
    for t in range(0, 121, 4):
        v = 0.25 + 0.62 * (1 - 2.718 ** (-t / 35))
        seq.append((x0 + t / 120 * pw, y0 + ph - v * ph))
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in seq),
                      ORANGE[0], 2.4, dashed=True))

    p.append(text(218, 422, "长度和重参数化互相影响：MLP 往往更早达到最优", 9, MUTED, 500, "middle"))

    # right: reparam grid
    p.append(rect(422, 92, 300, 350, "#f8fafc", GRID, 12))
    p.append(text(572, 118, "MLP 还是 embedding？", 13, INK, 700, "middle"))
    cells = [
        (438, 146, "RTE", "MLP 更好", ORANGE),
        (578, 146, "CoNLL04", "MLP 更好", ORANGE),
        (438, 246, "BoolQ", "两者接近", GRAY),
        (578, 246, "CoNLL12", "embedding 更好", TEAL),
    ]
    for x, y, name, verdict, color in cells:
        p.append(rect(x, y, 122, 84, color[1], color[2], 8))
        p.append(text(x + 61, y + 32, name, 12, INK, 700, "middle"))
        p.append(text(x + 61, y + 56, verdict, 9.5, color[3], 700, "middle"))
    p.append(text(572, 368, "没有统一最好的 encoder", 10, RED[3], 700, "middle"))
    p.append(text(572, 390, "应把 MLP 与直接优化 embedding 都放进搜索", 9, MUTED, 400, "middle"))

    legend_bar(p, [("简单分类（蓝）", BLUE), ("序列标注（橙）", ORANGE)], 474, x=150, gap=220)
    p.append(footer("简单任务短 prompt 就够；序列标注需要长 prompt；重参数化收益随数据集变化", 526))
    return "".join(p)


def fig08():
    w, h = 750, 470
    p = [header(w, h, "分类头：verbalizer 不是必需",
                "RoBERTa-large；CLS + 线性头 vs verbalizer + LM head")]

    methods = [("CLS + 线性头", ORANGE), ("verbalizer + LM head", GRAY)]
    groups = [
        (170, [96.3, 95.8]),
        (310, [88.4, 86.6]),
        (450, [84.8, 84.6]),
        (590, [96.4, 94.6]),
    ]
    vbar_panel(p, 90, 120, 570, 230, groups, methods, 80, 100,
               [80, 85, 90, 95, 100], ["SST-2", "RTE", "BoolQ", "CB"],
               bar_w=40, gap=8, label_size=11, value_size=9)

    p.append(text(375, 396, "四项差距：+0.5 / +1.8 / +0.2 / +1.8", 11, INK, 700, "middle"))
    p.append(text(375, 418, "论文判断「无显著差异」；方向上是 CLS 略高", 10, MUTED, 600, "middle"))
    legend_bar(p, methods, 452, x=205, gap=220)
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-universality-gap": fig01,
        "fig02-deep-prompt-architecture": fig02,
        "fig03-superglue-bert": fig03,
        "fig04-scale-average-gap": fig04,
        "fig05-sequence-labeling": fig05,
        "fig06-prompt-depth": fig06,
        "fig07-length-reparam": fig07,
        "fig08-classification-head": fig08,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
