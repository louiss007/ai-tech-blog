#!/usr/bin/env python3
"""Generate the eight diagrams for the P-Tuning paper-reading article.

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
    w, h = 750, 480
    p = [header(w, h, "离散 prompt 的不稳定", "LAMA-TREx P17，BERT-base-cased，Precision@1")]

    methods = [("无 P-Tuning", GRAY), ("有 P-Tuning", ORANGE)]
    groups = [
        (160, [31.3, 57.8]),
        (300, [19.8, 57.8]),
        (440, [31.4, 58.1]),
        (580, [51.1, 58.1]),
    ]
    vbar_panel(p, 95, 120, 580, 240, groups, methods, 0, 70,
               [0, 20, 40, 60], ["原始", "换问法 A", "换问法 B", "换介词"],
               bar_w=38, gap=8, label_size=11, value_size=9)
    p.append(text(375, 402, "同一关系、同一个模型：最高 51.1，最低 19.8", 12, RED[3], 700, "middle"))
    p.append(text(375, 424, "接上连续 prompt 后，四个模板落在 57.8–58.1，差距压到 0.3", 11, ORANGE[3], 600, "middle"))
    legend_bar(p, methods, 448, x=250, gap=180)
    p.append(footer("差距不是模型知识变了，而是措辞把同一份知识问出了不同结果", 472))
    return "".join(p)


def fig02():
    w, h = 750, 620
    p = [header(w, h, "P-Tuning 改的是输入层", "离散 prompt 保留，插入若干段可训练的连续 embedding（示意）")]

    # Panel A: discrete
    p.append(rect(28, 96, 694, 108, "#f8fafc", GRID, 12))
    p.append(text(48, 122, "A. 离散 prompt", 14, INK, 700))
    boxes = [
        (48, 138, 130, "The capital of", GRAY),
        (188, 138, 105, "Britain", ("#0f172a", "#ffffff", GRID, INK)),
        (303, 138, 60, "is", GRAY),
        (373, 138, 105, "[MASK]", BLUE),
    ]
    for x, y, bw, label, color in boxes:
        p.append(rect(x, y, bw, 40, color[1], color[2], 8))
        p.append(text(x + bw / 2, y + 26, label, 12, color[3], 600, "middle"))
    p.append(text(620, 162, "离散词 → embedding", 11, MUTED, 400, "middle"))

    # Panel B: P-Tuning
    p.append(rect(28, 220, 694, 126, "#fffdf5", ORANGE[2], 12))
    p.append(text(48, 246, "B. P-Tuning：离散 + 连续", 14, ORANGE[3], 700))
    p.append(text(700, 246, "橙色 = 连续 token", 10, ORANGE[3], 700, "end"))
    seq = [
        (48, 266, 74, "[P]×3", ORANGE),
        (132, 266, 105, "Britain", ("#0f172a", "#ffffff", GRID, INK)),
        (247, 266, 130, "The capital of", GRAY),
        (387, 266, 74, "[P]×3", ORANGE),
        (471, 266, 95, "[MASK]", BLUE),
        (576, 266, 74, "[P]×3", ORANGE),
    ]
    for x, y, bw, label, color in seq:
        p.append(rect(x, y, bw, 40, color[1], color[2], 8))
        p.append(text(x + bw / 2, y + 26, label, 12, color[3], 700, "middle"))
    p.append(text(375, 330, "连续部分可训练；离散部分保留可读性。论文的默认模板（双向）：主语前 3 个、宾语前 3 个、宾语后 3 个连续 token", 10, MUTED, 400, "middle"))

    # Panel C: encoder + model
    p.append(rect(48, 374, 290, 96, PURPLE[1], PURPLE[2], 10))
    p.append(text(193, 402, "prompt encoder", 14, PURPLE[3], 700, "middle"))
    p.append(text(193, 426, "LSTM / MLP / 恒等映射 EMB", 11, BODY, 600, "middle"))
    p.append(text(193, 448, "f: [P_i] → h_i，建模连续 token 之间的依赖", 10, MUTED, 400, "middle"))

    p.append(line(342, 422, 384, 422, PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(363, 410, "h", 11, PURPLE[3], 700, "middle"))

    p.append(rect(390, 374, 332, 96, BLUE[1], BLUE[2], 10))
    p.append(text(556, 402, "Transformer", 14, BLUE[3], 700, "middle"))
    p.append(text(556, 426, "冻结（LAMA）或联合微调（SuperGLUE）", 11, BODY, 600, "middle"))
    p.append(text(556, 448, "只改输入层，不写入每一层的激活", 10, MUTED, 400, "middle"))

    p.append(line(193, 366, 193, 372, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(205, 366, "连续 token 的映射", 10, ORANGE[3], 600))

    p.append(rect(48, 494, 674, 66, "#f8fafc", GRID, 10))
    p.append(text(66, 518, "和相邻方法的差别", 12, INK, 700))
    p.append(text(66, 540, "Prefix-Tuning：每一层的前缀激活，服务生成  ·  Prompt Tuning：纯连续 + 冻结，靠大模型规模  ·  P-Tuning：输入层混合模板，NLU", 9.5, BODY, 500))
    p.append(footer("P-Tuning 不是 Prefix-Tuning 的简化版；它只改输入序列的一部分", 590))
    return "".join(p)


def fig03():
    w, h = 750, 480
    p = [header(w, h, "LAMA：连续 prompt 在冻结模型上的增益", "Precision@1；左为 LAMA-34k，右为 LAMA-29k")]

    # left panel
    p.append(rect(30, 96, 340, 330, "#f8fafc", GRID, 12))
    p.append(text(200, 122, "LAMA-34k", 14, INK, 700, "middle"))
    left = [
        ("手工 MP（BERT-base）", 31.1, GRAY),
        ("LPAQA（BERT-base）", 34.1, GRAY),
        ("AutoPrompt（BERT-base）", 43.3, GRAY),
        ("P-Tuning（BERT-base）", 48.3, ORANGE),
        ("P-Tuning（BERT-large）", 50.6, ORANGE),
    ]
    y = 158
    for label, value, color in left:
        p.append(text(50, y + 4, label, 9.5, BODY, 600))
        p.append(rect(50, y + 12, 250, 10, "#ffffff", GRID, 3))
        p.append(rect(50, y + 12, 250 * value / 60, 10, color[1], color[2], 3))
        p.append(text(50 + 250 * value / 60 + 6, y + 21, f"{value:.1f}", 10, color[3], 700))
        y += 54
    p.append(text(200, 410, "同 BERT-base：43.3 → 48.3（+5.0）", 10.5, ORANGE[3], 700, "middle"))

    # right panel
    p.append(rect(390, 96, 330, 330, "#f8fafc", GRID, 12))
    p.append(text(555, 122, "LAMA-29k", 14, INK, 700, "middle"))
    right = [
        ("AutoPrompt（BERT-base）", 45.2, GRAY),
        ("P-Tuning（BERT-base）", 52.3, ORANGE),
        ("P-Tuning（Megatron 11B）", 64.2, PURPLE),
    ]
    y = 158
    for label, value, color in right:
        p.append(text(410, y + 4, label, 9.5, BODY, 600))
        p.append(rect(410, y + 12, 240, 10, "#ffffff", GRID, 3))
        p.append(rect(410, y + 12, 240 * value / 70, 10, color[1], color[2], 3))
        p.append(text(410 + 240 * value / 70 + 6, y + 21, f"{value:.1f}", 10, color[3], 700))
        y += 58
    p.append(text(555, 382, "同模型：45.2 → 52.3（+7.1）", 11, ORANGE[3], 700, "middle"))
    p.append(text(555, 404, "64.2 来自 11B Megatron，不可与 BERT 横比", 9.5, RED[3], 600, "middle"))

    p.append(footer("对人工 prompt 的增益最大；对离散搜索的增益更小，但同模型下仍然为正", 462))
    return "".join(p)


def fig04():
    w, h = 750, 470
    p = [header(w, h, "LAMA-29k：七个模型上的手工 prompt 与 P-Tuning", "Precision@1；同一模型内比较，跨模型只作趋势参考")]

    methods = [("手工 prompt", GRAY), ("P-Tuning", ORANGE)]
    labels = ["BERT-b", "BERT-l", "RoBERTa-b", "RoBERTa-l", "GPT2-m", "GPT2-xl", "Megatron"]
    values = [
        (123, [31.7, 52.3]),
        (210, [33.5, 54.6]),
        (297, [18.4, 49.3]),
        (384, [22.1, 53.5]),
        (471, [20.3, 46.5]),
        (558, [22.8, 54.4]),
        (645, [23.1, 64.2]),
    ]
    vbar_panel(p, 85, 120, 600, 250, values, methods, 0, 70,
               [0, 20, 40, 60], labels, bar_w=27, gap=5, label_size=10, value_size=8)
    p.append(text(123, 405, "+20.6", 10, ORANGE[3], 700, "middle"))
    p.append(text(210, 405, "+21.1", 10, ORANGE[3], 700, "middle"))
    p.append(text(297, 405, "+30.9", 10, ORANGE[3], 700, "middle"))
    p.append(text(384, 405, "+31.4", 10, ORANGE[3], 700, "middle"))
    p.append(text(471, 405, "+26.2", 10, ORANGE[3], 700, "middle"))
    p.append(text(558, 405, "+31.6", 10, ORANGE[3], 700, "middle"))
    p.append(text(645, 405, "+41.1", 10, ORANGE[3], 700, "middle"))
    legend_bar(p, methods, 435, x=240, gap=180)
    p.append(footer("增益随模型规模上升，但模型、分词器与训练数据都不同；这不是严格的 scaling law 实验", 458))
    return "".join(p)


def fig05():
    w, h = 750, 490
    p = [header(w, h, "全监督 SuperGLUE：平均分与净增益", "7 个任务的平均分；CLS-FT / PET-FT / P-Tuning")]

    methods = [("CLS-FT", GRAY), ("PET-FT", BLUE), ("P-Tuning", ORANGE)]
    groups = [
        (150, [66.2, 67.1, 68.4]),
        (300, [72.5, 73.1, 74.6]),
        (450, [63.0, 70.2, 70.4]),
        (600, [63.1, 74.9, 75.6]),
    ]
    vbar_panel(p, 75, 120, 600, 240, groups, methods, 55, 80,
               [55, 60, 65, 70, 75, 80],
               ["BERT-base", "BERT-large", "GPT2-base", "GPT2-medium"],
               bar_w=34, gap=6, label_size=10, value_size=8)
    p.append(text(150, 402, "对 PET：+1.3", 10, ORANGE[3], 700, "middle"))
    p.append(text(300, 402, "+1.5", 10, ORANGE[3], 700, "middle"))
    p.append(text(450, 402, "+0.2", 10, ORANGE[3], 700, "middle"))
    p.append(text(600, 402, "+0.7", 10, ORANGE[3], 700, "middle"))
    p.append(text(375, 428, "GPT2 上相对 CLS-FT 的大幅提升，主要来自「prompt 化」，不是 P-Tuning 独有", 10, MUTED, 400, "middle"))
    legend_bar(p, methods, 456, x=215, gap=140)
    p.append(footer("相对同样使用离散 prompt 的 PET，净增益只有 0.2–1.5 分", 480))
    return "".join(p)


def fig06():
    w, h = 750, 500
    p = [header(w, h, "few-shot：平均 +1.07，但分项有涨有跌", "ALBERT-xxLarge，FewGLUE；4 个数据划分平均")]

    # left: average
    p.append(rect(28, 96, 300, 310, "#f8fafc", GRID, 12))
    p.append(text(178, 122, "平均分", 14, INK, 700, "middle"))
    methods = [("Prompt Tuning", GRAY), ("PET-FT", BLUE), ("P-Tuning", ORANGE)]
    vals = [58.56, 70.74, 71.81]
    for i, (v, (label, color)) in enumerate(zip(vals, methods)):
        bx = 62 + i * 84
        top = 330 - (v - 50) / 25 * 180
        p.append(rect(bx, top, 52, 330 - top, color[1], color[2], 5))
        p.append(text(bx + 26, top - 6, f"{v:.2f}", 9, color[3], 700, "middle"))
    p.append(line(48, 330, 310, 330, LINE, 1.2))
    for t in [50, 60, 70]:
        y = 330 - (t - 50) / 25 * 180
        p.append(text(44, y + 4, str(t), 9, MUTED, 400, "end"))
    p.append(text(62 + 26, 352, "Prompt", 9, GRAY[3], 700, "middle"))
    p.append(text(62 + 26, 366, "Tuning", 9, GRAY[3], 700, "middle"))
    p.append(text(146 + 26, 352, "PET-FT", 9, BLUE[3], 700, "middle"))
    p.append(text(230 + 26, 352, "P-Tuning", 9, ORANGE[3], 700, "middle"))
    p.append(text(178, 390, "+1.07 vs PET  ·  +13.25 vs Prompt Tuning", 9.5, MUTED, 600, "middle"))

    # right: per-task deltas
    p.append(rect(350, 96, 372, 310, "#f8fafc", GRID, 12))
    p.append(text(536, 122, "P-Tuning − PET：分项差值", 13, INK, 700, "middle"))
    rows = [
        ("CB-F1", 21.68),
        ("CB-Acc", 4.01),
        ("COPA", 3.50),
        ("WiC", 1.62),
        ("MultiRC-EM", 1.55),
        ("BoolQ", -0.15),
        ("MultiRC-F1a", -0.60),
        ("WSC", -1.20),
        ("RTE", -9.56),
    ]
    cx = 560
    scale = 4.2  # px per point
    for i, (label, v) in enumerate(rows):
        y = 150 + i * 27
        p.append(text(365, y, label, 9.5, BODY, 600))
        if v >= 0:
            p.append(rect(cx, y - 8, v * scale, 14, GREEN[1], GREEN[2], 3))
            p.append(text(cx + v * scale + 4, y + 3, f"+{v:.2f}", 8.5, GREEN[3], 700))
        else:
            p.append(rect(cx + v * scale, y - 8, -v * scale, 14, RED[1], RED[2], 3))
            p.append(text(cx + v * scale - 4, y + 3, f"{v:.2f}", 8.5, RED[3], 700, "end"))
    p.append(line(cx, 138, cx, 396, LINE, 1.2))
    p.append(text(536, 394, "CB-F1 +21.68 拉高平均；RTE −9.56", 9.5, RED[3], 700, "middle"))
    p.append(footer("平均值掩盖任务差异：不是每个任务都更好，读「+1」时要看分项", 470))
    return "".join(p)


def fig07():
    w, h = 750, 500
    p = [header(w, h, "稳定性：把最差的 pattern 拉起来", "同一组离散 prompt，分别接与不接连续 prompt")]

    # left: BoolQ
    p.append(rect(28, 96, 330, 320, "#f8fafc", GRID, 12))
    p.append(text(193, 122, "few-shot BoolQ（6 个 pattern）", 12.5, INK, 700, "middle"))
    x0, y0, pw, ph = 68, 150, 255, 210
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for t in [60, 65, 70, 75, 80]:
        y = y0 + ph - (t - 55) / 25 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 6, y + 4, str(t), 9, MUTED, 400, "end"))
    pet = [77.10, 67.96, 74.14, 72.48, 71.77, 60.86]
    pt = [75.41, 75.11, 73.43, 71.35, 71.31, 65.86]
    xs = [x0 + i / 5 * pw for i in range(6)]

    def yy(v, lo=55, hi=80):
        return y0 + ph - (v - lo) / (hi - lo) * ph

    p.append(polyline(" ".join(f"{x:.1f},{yy(v):.1f}" for x, v in zip(xs, pet)), GRAY[0], 2.2, dashed=True))
    p.append(polyline(" ".join(f"{x:.1f},{yy(v):.1f}" for x, v in zip(xs, pt)), ORANGE[0], 2.4))
    for x, v in zip(xs, pet):
        p.append(circle(x, yy(v), 3, "#ffffff", GRAY[0], 1.5))
    for x, v in zip(xs, pt):
        p.append(circle(x, yy(v), 3, "#ffffff", ORANGE[0], 1.5))
    for i, x in enumerate(xs):
        p.append(text(x, y0 + ph + 16, f"P#{i}", 9, MUTED, 400, "middle"))
    p.append(text(193, 394, "STD：5.68 → 3.52", 12, ORANGE[3], 700, "middle"))
    p.append(text(193, 412, "最差 pattern：60.86 → 65.86", 9.5, MUTED, 600, "middle"))

    # right: LAMA
    p.append(rect(392, 96, 330, 320, "#f8fafc", GRID, 12))
    p.append(text(557, 122, "LAMA P17（6 个手工 prompt）", 12.5, INK, 700, "middle"))
    x0, y0, pw, ph = 432, 150, 255, 210
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    for t in [20, 30, 40, 50, 60]:
        y = y0 + ph - (t - 15) / 50 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 6, y + 4, str(t), 9, MUTED, 400, "end"))
    mp = [31.3, 19.8, 31.4, 51.1, 34.0, 32.7]
    pt2 = [57.8, 57.8, 58.1, 58.1, 58.9, 58.7]
    xs = [x0 + i / 5 * pw for i in range(6)]

    def yy2(v, lo=15, hi=65):
        return y0 + ph - (v - lo) / (hi - lo) * ph

    p.append(polyline(" ".join(f"{x:.1f},{yy2(v):.1f}" for x, v in zip(xs, mp)), GRAY[0], 2.2, dashed=True))
    p.append(polyline(" ".join(f"{x:.1f},{yy2(v):.1f}" for x, v in zip(xs, pt2)), ORANGE[0], 2.4))
    for x, v in zip(xs, mp):
        p.append(circle(x, yy2(v), 3, "#ffffff", GRAY[0], 1.5))
    for x, v in zip(xs, pt2):
        p.append(circle(x, yy2(v), 3, "#ffffff", ORANGE[0], 1.5))
    for i, x in enumerate(xs):
        p.append(text(x, y0 + ph + 16, f"P#{i}", 9, MUTED, 400, "middle"))
    p.append(text(557, 394, "STD：10.1 → 0.46", 12, ORANGE[3], 700, "middle"))
    p.append(text(557, 412, "六点全部落在 57.8–58.9", 9.5, MUTED, 600, "middle"))

    legend_bar(p, [("不接连续 prompt", GRAY), ("接连续 prompt", ORANGE)], 446, x=225, gap=200)
    p.append(footer("跨 pattern 的标准差，不是跨随机种子；每组只有六个 prompt，是概念验证", 480))
    return "".join(p)


def fig08():
    w, h = 750, 500
    p = [header(w, h, "消融：位置、数量与 prompt encoder", "CB 任务，ALBERT few-shot；Avg 为 Acc 与 F1 的平均")]

    # left: token number / position
    p.append(rect(28, 96, 360, 330, "#f8fafc", GRID, 12))
    p.append(text(208, 122, "连续 token 的位置与数量", 13, INK, 700, "middle"))
    rows = [
        ("切句 · 1 个", 82.33, RED),
        ("不切 · 1 个", 84.58, ORANGE),
        ("不切 · 2 个", 86.57, ORANGE),
        ("不切 · 4 个", 86.76, ORANGE),
        ("不切 · 8 个", 78.40, GRAY),
    ]
    y = 158
    for label, v, color in rows:
        p.append(text(48, y + 4, label, 9.5, BODY, 600))
        p.append(rect(48, y + 12, 270, 10, "#ffffff", GRID, 3))
        p.append(rect(48, y + 12, 270 * (v - 75) / 15, 10, color[1], color[2], 3))
        p.append(text(48 + 270 * (v - 75) / 15 + 5, y + 21, f"{v:.2f}", 9, color[3], 700))
        y += 46
    p.append(text(208, 396, "切句 -2.25；8 个 token 比 4 个低 8.36", 9.5, RED[3], 600, "middle"))

    # right: encoder
    p.append(rect(402, 96, 320, 330, "#f8fafc", GRID, 12))
    p.append(text(562, 122, "prompt encoder 对比", 13, INK, 700, "middle"))
    methods = [("LSTM", BLUE), ("MLP", ORANGE), ("EMB", GRAY)]
    groups = [
        (505, [77.41, 84.24, 67.27]),
        (660, [56.27, 55.25, 53.96]),
    ]
    vbar_panel(p, 430, 150, 270, 200, groups, methods, 50, 90,
               [50, 60, 70, 80, 90], ["CB-F1", "WiC-Acc"],
               bar_w=30, gap=6, label_size=10, value_size=8)
    p.append(text(562, 396, "EMB 在 CB-F1 上比 MLP 低 16.97", 9.5, RED[3], 600, "middle"))
    legend_bar(p, methods, 446, x=470, gap=80)
    p.append(footer("没有唯一最好的 encoder；LSTM 与 MLP 通常可用，EMB 在部分任务上不稳", 480))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-discrete-instability": fig01,
        "fig02-ptuning-architecture": fig02,
        "fig03-lama-main": fig03,
        "fig04-lama-scaling": fig04,
        "fig05-superglue-full": fig05,
        "fig06-fewshot": fig06,
        "fig07-stability": fig07,
        "fig08-ablations": fig08,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
