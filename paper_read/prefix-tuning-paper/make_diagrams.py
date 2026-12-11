#!/usr/bin/env python3
"""Generate the eight diagrams for the Prefix-Tuning paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 480
    p = [header(w, h, "全量微调 vs 前缀微调", "全量微调为每个任务存一份模型；前缀微调只存一段前缀")]

    # left: fine-tuning
    p.append(rect(30, 100, 330, 300, "#f8fafc", GRID, 14))
    p.append(text(195, 132, "Fine-tuning", 16, RED[3], 700, "middle"))
    p.append(rect(60, 150, 270, 66, RED[1], RED[2], 10))
    p.append(text(195, 177, "Transformer 全部参数 φ", 14, RED[3], 700, "middle"))
    p.append(text(195, 199, "全部更新（红色）", 11, MUTED, 400, "middle"))
    for i, label in enumerate(("任务 A：完整模型副本", "任务 B：完整模型副本", "任务 C：完整模型副本")):
        y = 238 + i * 40
        p.append(rect(60, y, 270, 30, "#ffffff", GRID, 6))
        p.append(text(195, y + 20, label, 12, BODY, 500, "middle"))
    p.append(text(195, 382, "每任务存储 ≈ 345M 参数", 12, RED[3], 700, "middle"))

    # right: prefix-tuning
    p.append(rect(390, 100, 330, 300, "#f8fafc", GRID, 14))
    p.append(text(555, 132, "Prefix-tuning", 16, ORANGE[3], 700, "middle"))
    p.append(rect(420, 150, 270, 66, BLUE[1], BLUE[2], 10))
    p.append(text(555, 177, "Transformer φ 冻结", 14, BLUE[3], 700, "middle"))
    p.append(text(555, 199, "结构不变", 11, MUTED, 400, "middle"))
    p.append(rect(420, 238, 270, 36, ORANGE[1], ORANGE[2], 8))
    p.append(text(555, 262, "前缀 θ：每层、每个位置的激活", 12, ORANGE[3], 700, "middle"))
    p.append(rect(420, 288, 270, 30, "#ffffff", GRID, 6))
    p.append(text(555, 308, "任务 A / B / C 各一段前缀", 11, BODY, 500, "middle"))
    p.append(text(555, 382, "每任务增量 ≈ 250K 参数", 12, ORANGE[3], 700, "middle"))

    p.append(line(363, 250, 387, 250, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(375, 238, "共享", 11, TEAL[3], 700, "middle"))

    p.append(rect(50, 414, 650, 46, "#f0f7ff", BLUE[2], 10))
    p.append(text(375, 442, "存储：N × 345M  →  345M + N × 250K    论文口径约 1000×", 13, BLUE[3], 700, "middle"))
    p.append(footer("省的是每个任务的增量；基座仍然完整保留", 474))
    return "".join(p)


def fig02():
    w, h = 750, 570
    p = [header(w, h, "前缀放在哪里", "前缀不是 token，而是每一层、每个位置的激活")]

    # autoregressive
    p.append(text(50, 108, "自回归 LM（GPT-2）", 15, INK, 700))
    p.append(rect(50, 122, 130, 46, ORANGE[1], ORANGE[2], 8))
    p.append(text(115, 150, "Prefix", 13, ORANGE[3], 700, "middle"))
    p.append(rect(192, 122, 170, 46, GRAY[1], GRAY[2], 8))
    p.append(text(277, 150, "x（输入）", 13, BODY, 600, "middle"))
    p.append(rect(374, 122, 170, 46, BLUE[1], BLUE[2], 8))
    p.append(text(459, 150, "y（输出）", 13, BLUE[3], 600, "middle"))

    p.append(text(115, 186, "h_i = P_θ[i, :]", 10, ORANGE[3], 600, "middle"))
    p.append(text(277, 186, "由 LM_φ 计算", 10, MUTED, 400, "middle"))
    p.append(text(459, 186, "由 LM_φ 计算", 10, MUTED, 400, "middle"))

    p.append(rect(50, 206, 494, 70, "#f8fafc", GRID, 10))
    p.append(text(297, 235, "Transformer 层 × N（φ 冻结）", 14, BODY, 700, "middle"))
    p.append(text(297, 258, "前缀始终在左上下文里，影响 x 的编码与 y 的生成", 11, MUTED, 400, "middle"))
    p.append(line(65, 170, 65, 204, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(205, 170, 205, 204, LINE, 2, marker="arrow"))
    p.append(line(388, 170, 388, 204, LINE, 2, marker="arrow"))

    # encoder-decoder
    p.append(text(50, 330, "Encoder-Decoder（BART）", 15, INK, 700))
    p.append(rect(50, 346, 110, 42, ORANGE[1], ORANGE[2], 8))
    p.append(text(105, 372, "Prefix", 12, ORANGE[3], 700, "middle"))
    p.append(rect(170, 346, 120, 42, GRAY[1], GRAY[2], 8))
    p.append(text(230, 372, "x", 13, BODY, 600, "middle"))
    p.append(rect(50, 410, 240, 52, BLUE[1], BLUE[2], 8))
    p.append(text(170, 441, "双向编码器（冻结）", 12, BLUE[3], 600, "middle"))
    p.append(line(105, 390, 105, 408, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(230, 390, 230, 408, LINE, 2, marker="arrow"))

    p.append(rect(430, 346, 110, 42, PURPLE[1], PURPLE[2], 8))
    p.append(text(485, 372, "Prefix'", 12, PURPLE[3], 700, "middle"))
    p.append(rect(550, 346, 120, 42, GRAY[1], GRAY[2], 8))
    p.append(text(610, 372, "y", 13, BODY, 600, "middle"))
    p.append(rect(430, 410, 240, 52, TEAL[1], TEAL[2], 8))
    p.append(text(550, 441, "自回归解码器（冻结）", 12, TEAL[3], 600, "middle"))
    p.append(line(485, 390, 485, 408, PURPLE[0], 2, marker="arrow-purple"))
    p.append(line(610, 390, 610, 408, LINE, 2, marker="arrow"))
    p.append(line(292, 436, 426, 436, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(359, 426, "交叉注意力", 10, TEAL[3], 600, "middle"))

    p.append(rect(50, 482, 650, 54, "#f8fafc", GRID, 10))
    p.append(text(70, 506, "优化目标：max_θ  Σ log p_φ(y | x, Prefix; θ)", 13, BODY, 600))
    p.append(text(70, 526, "φ 冻结，只有 θ 更新；训练后可丢掉重参数化 MLP", 11, MUTED, 400))
    p.append(footer("前缀长度 |P_idx| 与每层维度共同决定参数量", 564))
    return "".join(p)


def bar_panel(p, x0, y0, w, h, groups, methods, ymin, ymax, ticks,
              group_labels, show_values=True, bar_w=40, gap=8):
    """groups: list of (center_x, [values]) with values aligned to methods."""
    for t in ticks:
        y = y0 + h - (t - ymin) / (ymax - ymin) * h
        p.append(line(x0, y, x0 + w, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:g}", 10, MUTED, 400, "end"))

    for (cx, values) in groups:
        total = len(methods) * bar_w + (len(methods) - 1) * gap
        start = cx - total / 2
        for i, (v, (_, color)) in enumerate(zip(values, methods)):
            bx = start + i * (bar_w + gap)
            top = y0 + h - (v - ymin) / (ymax - ymin) * h
            p.append(rect(bx, top, bar_w, y0 + h - top, color[1], color[2], 4))
            if show_values:
                p.append(text(bx + bar_w / 2, top - 5, f"{v:.1f}", 9, color[3], 700, "middle"))

    for (cx, label) in zip([g[0] for g in groups], group_labels):
        p.append(text(cx, y0 + h + 22, label, 11, BODY, 600, "middle"))
    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))


def fig03():
    w, h = 750, 440
    p = [header(w, h, "表格到文本：E2E 与 DART", "GPT-2 medium，BLEU；prefix 用 0.1% 参数")]
    methods = [
        ("全量微调", GRAY),
        ("Adapter 3%", BLUE),
        ("Adapter 0.1%", PURPLE),
        ("Prefix 0.1%", ORANGE),
    ]
    bar_panel(
        p, 85, 120, 590, 220,
        [(205, [68.2, 68.9, 66.3, 69.7]), (505, [46.2, 45.2, 42.4, 46.4])],
        methods, 35, 75, [40, 50, 60, 70],
        ["E2E", "DART"], bar_w=46, gap=10,
    )
    p.append(text(205, 380, "Prefix 比全量高 1.5 BLEU", 11, ORANGE[3], 700, "middle"))
    p.append(text(505, 380, "Prefix 比全量高 0.2 BLEU", 11, ORANGE[3], 700, "middle"))
    legend_bar(p, methods, 412, x=95, gap=155)
    p.append(footer("DART 上 prefix 与全量基本打平；同参数预算下明显高于 Adapter 0.1%", 434))
    return "".join(p)


def fig04():
    w, h = 750, 460
    p = [header(w, h, "WebNLG：差距主要来自未见类别", "GPT-2 medium，BLEU；S/U/A 分别是见过、未见、全部")]
    methods = [
        ("全量微调", GRAY),
        ("Adapter 3%", BLUE),
        ("Adapter 0.1%", PURPLE),
        ("Prefix 0.1%", ORANGE),
    ]
    bar_panel(
        p, 75, 120, 610, 230,
        [
            (150, [64.2, 60.4, 54.5, 62.9]),
            (375, [27.7, 48.3, 45.1, 45.6]),
            (600, [46.5, 54.9, 50.2, 55.1]),
        ],
        methods, 20, 70, [20, 30, 40, 50, 60, 70],
        ["Seen（9 类）", "Unseen（5 类）", "All"], bar_w=34, gap=6,
    )
    p.append(text(375, 388, "Unseen：27.7 → 45.6（+17.9）", 12, ORANGE[3], 700, "middle"))
    p.append(text(150, 388, "Seen：Prefix 略低 1.3", 11, MUTED, 600, "middle"))
    legend_bar(p, methods, 422, x=80, gap=155)
    p.append(footer("All 列的提升几乎全部由 Unseen 驱动；不要把它读成「所有类别都更好」", 452))
    return "".join(p)


def fig05():
    w, h = 750, 440
    p = [header(w, h, "XSUM 摘要：前缀略有退步", "BART-large，ROUGE；2% 与 0.1% 两档参数")]
    methods = [
        ("全量微调", GRAY),
        ("Prefix 2%", BLUE),
        ("Prefix 0.1%", ORANGE),
    ]
    bar_panel(
        p, 85, 120, 590, 220,
        [
            (170, [45.14, 43.80, 42.92]),
            (375, [22.27, 20.93, 20.03]),
            (580, [37.25, 36.05, 35.05]),
        ],
        methods, 10, 50, [15, 25, 35, 45],
        ["ROUGE-1", "ROUGE-2", "ROUGE-L"], bar_w=42, gap=10,
    )
    p.append(text(580, 380, "R-L：37.25 → 36.05 → 35.05", 11, ORANGE[3], 700, "middle"))
    legend_bar(p, methods, 412, x=125, gap=185)
    p.append(footer("摘要是论文里唯一明确低于全量微调的主任务；任务越复杂，前缀容量越吃紧", 434))
    return "".join(p)


def fig06():
    w, h = 750, 470
    p = [header(w, h, "低资源：前缀的主场", "数据越少，prefix 相对全量微调的优势越明显")]

    # left: schematic curve
    p.append(rect(30, 100, 330, 315, "#f8fafc", GRID, 14))
    p.append(text(195, 128, "低资源趋势（示意）", 14, INK, 700, "middle"))
    x0, y0, pw, ph = 70, 155, 255, 190
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    xs = ["50", "100", "200", "500", "全量"]
    for i, label in enumerate(xs):
        x = x0 + i / (len(xs) - 1) * pw
        p.append(text(x, y0 + ph + 18, label, 9, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 36, "训练样本数", 10, MUTED, 400, "middle"))

    prefix_pts = [(x0, 200), (x0 + 64, 180), (x0 + 128, 165), (x0 + 191, 155), (x0 + 255, 150)]
    ft_pts = [(x0, 230), (x0 + 64, 205), (x0 + 128, 180), (x0 + 191, 162), (x0 + 255, 152)]
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in prefix_pts), ORANGE[0], 2.6))
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in ft_pts), GRAY[0], 2.6, dashed=True))
    for x, y in prefix_pts:
        p.append(circle(x, y, 3, "#ffffff", ORANGE[0], 1.6))
    for x, y in ft_pts:
        p.append(circle(x, y, 3, "#ffffff", GRAY[0], 1.6))
    p.append(text(335, 142, "Prefix", 10, ORANGE[3], 700, "end"))
    p.append(text(335, 170, "Fine-tune", 10, GRAY[3], 700, "end"))
    p.append(text(195, 292, "+2.9 BLEU（E2E 平均）", 12, ORANGE[3], 700, "middle"))
    p.append(text(195, 314, "差距随数据量增加而收窄", 10, MUTED, 400, "middle"))

    # right: faithfulness example
    p.append(rect(390, 100, 330, 315, "#f8fafc", GRID, 14))
    p.append(text(555, 128, "低数据下的忠实度", 14, INK, 700, "middle"))
    p.append(rect(410, 145, 290, 58, "#ffffff", GRID, 8))
    p.append(text(425, 166, "表格：The Eagle", 11, BODY, 600))
    p.append(text(425, 186, "customer rating : average", 11, MUTED, 400))
    p.append(rect(410, 216, 290, 62, RED[1], RED[2], 8))
    p.append(text(425, 238, "全量微调（100 / 200 条）", 11, RED[3], 700))
    p.append(text(425, 260, "“low customer rating”", 11, RED[3], 600))
    p.append(text(650, 238, "与表格不符", 10, RED[3], 700, "end"))
    p.append(rect(410, 291, 290, 62, GREEN[1], GREEN[2], 8))
    p.append(text(425, 313, "Prefix（100 / 200 条）", 11, GREEN[3], 700))
    p.append(text(425, 335, "“average customer ratings”", 11, GREEN[3], 600))
    p.append(text(650, 313, "与表格一致", 10, GREEN[3], 700, "end"))
    p.append(text(555, 388, "论文 Figure 3 左：低数据下 prefix 更少说错", 10, MUTED, 400, "middle"))
    p.append(footer("左图为方向性示意，非逐点数值；右图来自论文的定性例子", 458))
    return "".join(p)


def fig07():
    w, h = 750, 470
    p = [header(w, h, "前缀长度与变体：表达力来自所有层", "左为示意；右为 E2E 上的 BLEU（GPT-2 medium）")]

    # left: length curve
    p.append(rect(30, 100, 320, 315, "#f8fafc", GRID, 14))
    p.append(text(190, 128, "前缀长度（示意）", 14, INK, 700, "middle"))
    x0, y0, pw, ph = 70, 160, 245, 185
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
    p.append(text(x0 + pw / 2, y0 + ph + 18, "前缀长度", 10, MUTED, 400, "middle"))
    p.append(text(x0 + 2, y0 - 8, "测试性能", 10, MUTED, 400))

    pts = [(x0, 300), (x0 + 40, 250), (x0 + 80, 215), (x0 + 120, 195),
           (x0 + 160, 185), (x0 + 200, 190), (x0 + 245, 205)]
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), ORANGE[0], 2.6))
    for x, y in pts:
        p.append(circle(x, y, 3, "#ffffff", ORANGE[0], 1.6))
    p.append(line(x0 + 80, y0, x0 + 80, y0 + ph, BLUE[0], 1.2, dashed=True))
    p.append(line(x0 + 160, y0, x0 + 160, y0 + ph, PURPLE[0], 1.2, dashed=True))
    p.append(text(x0 + 86, y0 + 18, "表格 ≈10", 9, BLUE[3], 700))
    p.append(text(x0 + 166, y0 + 18, "摘要 ≈200", 9, PURPLE[3], 700))
    p.append(text(190, 388, "过长：训练损失更低，测试更差", 10, RED[3], 600, "middle"))
    p.append(text(190, 406, "论文称这是过拟合", 10, MUTED, 400, "middle"))

    # right: bars
    p.append(rect(370, 100, 350, 315, "#f8fafc", GRID, 14))
    p.append(text(545, 128, "E2E BLEU：完整前缀 vs 变体", 13, INK, 700, "middle"))
    base_y, plot_h = 330, 160
    ymin, ymax = 40, 75

    def yy(v):
        return base_y - (v - ymin) / (ymax - ymin) * plot_h

    for t in [40, 50, 60, 70]:
        y = yy(t)
        p.append(line(390, y, 705, y, GRID, 1))
        p.append(text(384, y + 4, str(t), 9, MUTED, 400, "end"))

    bars = [
        (410, 69.7, "P", ORANGE),
        (470, 48.1, "E1", GRAY),
        (500, 62.2, "E10", GRAY),
        (530, 61.9, "E20", GRAY),
        (590, 67.9, "I1", BLUE),
        (620, 67.2, "I10", BLUE),
        (650, 66.7, "I20", BLUE),
    ]
    for bx, v, label, color in bars:
        top = yy(v)
        p.append(rect(bx, top, 24, base_y - top, color[1], color[2], 4))
        p.append(text(bx + 12, top - 5, f"{v:.1f}", 8, color[3], 700, "middle"))
        p.append(text(bx + 12, base_y + 16, label, 9, BODY, 600, "middle"))
    p.append(line(390, base_y, 705, base_y, LINE, 1.2))
    p.append(text(422, base_y + 38, "Prefix", 10, ORANGE[3], 700, "middle"))
    p.append(text(500, base_y + 38, "Embedding-only", 10, GRAY[3], 700, "middle"))
    p.append(text(620, base_y + 38, "Infix", 10, BLUE[3], 700, "middle"))
    p.append(footer("只调输入嵌入明显不够；中缀只能影响 y 的生成，略低于前缀", 458))
    return "".join(p)


def fig08():
    w, h = 750, 450
    p = [header(w, h, "XSUM 外推：两个切分方向一致", "BART-large，ROUGE；训练与测试覆盖不同主题")]
    methods = [("全量微调", GRAY), ("Prefix", ORANGE)]

    # left panel
    p.append(text(190, 112, "news-to-sports", 14, INK, 700, "middle"))
    bar_panel(
        p, 70, 140, 250, 170,
        [(125, [38.15, 39.23]), (195, [15.51, 16.74]), (265, [30.26, 31.51])],
        methods, 10, 45, [10, 20, 30, 40],
        ["R-1", "R-2", "R-L"], bar_w=26, gap=8,
    )

    # right panel
    p.append(text(560, 112, "within-news", 14, INK, 700, "middle"))
    bar_panel(
        p, 440, 140, 250, 170,
        [(495, [39.20, 39.41]), (565, [16.35, 16.87]), (635, [31.15, 31.47])],
        methods, 10, 45, [10, 20, 30, 40],
        ["R-1", "R-2", "R-L"], bar_w=26, gap=8,
    )

    legend_bar(p, methods, 380, x=250, gap=190)
    p.append(footer("幅度不大，但两个切分、三个指标方向一致；adapter 也有类似外推优势", 430))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-finetune-vs-prefix": fig01,
        "fig02-prefix-architecture": fig02,
        "fig03-table-to-text": fig03,
        "fig04-summarization": fig05,
        "fig05-low-data": fig06,
        "fig06-webnlg-seen-unseen": fig04,
        "fig07-extrapolation": fig08,
        "fig08-intrinsic": fig07,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
