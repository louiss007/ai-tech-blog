#!/usr/bin/env python3
"""Generate the five diagrams for the Gopher paper-reading article.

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


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 540
    p = [header(w, h, "六个尺寸，一条规模阶梯",
                "同一套数据、同样 300B token；280B 是论文选择的规模，不是参数纪录")]

    left, right, top, bottom = 92, 58, 148, 330
    plot_w = w - left - right
    xlo, xhi = 7.55, 11.65

    def xpos(logp):
        return left + (logp - xlo) / (xhi - xlo) * plot_w

    # axis
    p.append(line(left, bottom, left + plot_w, bottom, LINE, 1.5))
    for logp, label in ((7.7, "50M"), (8.7, "500M"), (9.7, "5B"), (10.7, "50B"), (11.6, "400B")):
        x = xpos(logp)
        p.append(line(x, bottom, x, bottom + 6, LINE, 1))
        p.append(text(x, bottom + 22, label, 10.5, MUTED, 400, "middle"))

    models = [
        (math.log10(44e6), "44M", "8 层 · d512", -1),
        (math.log10(117e6), "117M", "12 层 · d768", 1),
        (math.log10(417e6), "417M", "12 层 · d1536", -1),
        (math.log10(1.4e9), "1.4B", "24 层 · d2048", 1),
        (math.log10(7.1e9), "7.1B", "32 层 · d4096", -1),
        (math.log10(280e9), "280B", "80 层 · d16384", 1),
    ]
    base_y = 250
    for logp, name, spec, side in models:
        x = xpos(logp)
        is_big = name == "280B"
        color = RED[0] if is_big else BLUE[0]
        r = 13 if is_big else 8
        p.append(line(x, base_y, x, bottom, GRID, 1, dashed=True))
        p.append(dot(x, base_y, r, color))
        ly = base_y - 28 if side < 0 else base_y + 34
        p.append(text(x, ly, name, 13 if is_big else 11.5, color, 700, "middle"))
        sy = ly - 17 if side < 0 else ly + 15
        p.append(text(x, sy, spec, 9.5, MUTED, 400, "middle"))

    # highlight 280B
    x280 = xpos(math.log10(280e9))
    p.append(rect(x280 - 74, 108, 148, 58, RED[1], RED[2], 10))
    p.append(text(x280, 130, "Gopher 280B", 13, RED[3], 700, "middle"))
    p.append(text(x280, 149, "80 层 / 128 头 / 16384", 9.8, RED[3], 400, "middle"))
    p.append(line(x280, 166, x280, 250 - 16, RED[0], 1.5, dashed=True))

    # architecture card
    card_y = 368
    p.append(rect(52, card_y, 646, 104, GRAY[1], GRID, 12))
    p.append(text(72, card_y + 28, "280B 的工程账", 14, INK, 700))
    p.append(text(72, card_y + 52, "2.5 TiB 参数 + Adam 状态 · 4096 块 TPUv3 · 920 小时", 11.5, BODY))
    p.append(text(72, card_y + 74, "RMSNorm · 相对位置编码 · 32k SentencePiece · 2048 上下文", 11.5, BODY))
    p.append(text(72, card_y + 94, "重计算占 17% 训练时间；注意力只占 8%，线性层占 51%", 10.5, MUTED))

    p.append(footer("参数数量不是唯一变量：280B 的 Gopher 在不少任务上不输 530B 的 MT-NLG。", 510))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 640
    p = [header(w, h, "MassiveText：2.35T token 里只取 300B",
                "采样比例不等于数据大小；Books 被刻意加权到 27%")]

    bar_x, bar_y, bar_w, bar_h = 54, 128, 642, 52
    parts = [
        ("MassiveWeb", 48, 506, BLUE),
        ("Books", 27, 560, TEAL),
        ("C4", 10, 182, ORANGE),
        ("News", 10, 676, PURPLE),
        ("GitHub", 3, 422, GRAY),
        ("Wikipedia", 2, 4, GREEN),
    ]
    cursor = bar_x
    for name, pct, tokens, palette in parts:
        seg_w = bar_w * pct / 100
        p.append(rect(cursor, bar_y, seg_w, bar_h, palette[0], None, 0))
        if pct >= 10:
            p.append(text(cursor + seg_w / 2, bar_y + 22, name, 11.5, WHITE, 700, "middle"))
            p.append(text(cursor + seg_w / 2, bar_y + 40, f"{pct}%", 12, WHITE, 700, "middle"))
        cursor += seg_w

    # legend cards
    legend_y = 198
    col_w = 202
    for i, (name, pct, tokens, palette) in enumerate(parts):
        col = i % 3
        row = i // 3
        x = 54 + col * (col_w + 12)
        y = legend_y + row * 52
        p.append(rect(x, y, col_w, 42, palette[1], palette[2], 8))
        p.append(dot(x + 15, y + 21, 5, palette[0]))
        p.append(text(x + 28, y + 17, name, 11, palette[3], 700))
        p.append(text(x + 28, y + 34, f"{pct}% · {tokens}B token", 9.8, BODY))

    # pipeline
    pipe_y = 340
    p.append(text(54, pipe_y, "处理管线", 14, INK, 700))
    steps = [
        ("① 采集", "网页 / 书 / 新闻 / 代码", BLUE),
        ("② 内容过滤", "非英语 · SafeSearch", TEAL),
        ("③ 质量 + 去重", "手工规则 · MinHash", ORANGE),
        ("④ 测试集过滤", "13-gram Jaccard > 0.8", RED),
    ]
    box_w = 150
    gap = 12
    for i, (title, desc, palette) in enumerate(steps):
        x = 54 + i * (box_w + gap)
        p.append(rect(x, pipe_y + 16, box_w, 88, palette[1], palette[2], 10))
        p.append(text(x + box_w / 2, pipe_y + 42, title, 11.5, palette[3], 700, "middle"))
        p.append(text(x + box_w / 2, pipe_y + 64, desc.split(" · ")[0], 9.6, BODY, 400, "middle"))
        if len(desc.split(" · ")) > 1:
            p.append(text(x + box_w / 2, pipe_y + 80, desc.split(" · ")[1], 9.6, BODY, 400, "middle"))
        if i < 3:
            p.append(line(x + box_w + 2, pipe_y + 60, x + box_w + gap - 2, pipe_y + 60, LINE, 1.5, marker="arrow"))

    # notes
    p.append(rect(54, 478, 642, 92, GRAY[1], GRID, 12))
    p.append(text(72, 504, "两个关键口径", 13, INK, 700))
    p.append(text(72, 526, "300B / 2.35T ≈ 12.8%；Wikipedia 约 1.5 遍，其余子集都不到 0.3 遍。", 11, BODY))
    p.append(text(72, 546, "1.4B 消融：原始文本 < 质量过滤 < 去重；完整管线在三个下游任务上超过 OpenWebText 和 C4。", 10.5, BODY))

    p.append(footer("数据质量是 Gopher 性能的一部分，不是背景条件；但 99% 英语也意味着没有多语言能力。", 610))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 580
    p = [header(w, h, "280B 偏离了幂律",
                "WikiText-103 困惑度，log-log；前三点外推到 280B 约 5，实际 8.12")]

    left, right, top, bottom = 96, 70, 132, 430
    plot_w = w - left - right
    plot_h = bottom - top
    xlo, xhi = 8.45, 11.65
    ylo, yhi = 0.62, 1.36

    def xp(logp):
        return left + (logp - xlo) / (xhi - xlo) * plot_w

    def yp(logppl):
        return bottom - (logppl - ylo) / (yhi - ylo) * plot_h

    # axes and grid
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(line(left, bottom, left + plot_w, bottom, LINE, 1.5))
    for ppl in (5, 8, 10, 15, 20):
        y = yp(math.log10(ppl))
        p.append(line(left, y, left + plot_w, y, GRID, 1))
        p.append(text(left - 10, y + 4, str(ppl), 10, MUTED, 400, "end"))
    p.append(text(left - 10, top - 12, "困惑度", 10.5, MUTED, 600, "end"))
    for params, label in ((417e6, "417M"), (1.4e9, "1.4B"), (7.1e9, "7.1B"), (280e9, "280B")):
        x = xp(math.log10(params))
        p.append(line(x, bottom, x, bottom + 5, LINE, 1))
        p.append(text(x, bottom + 22, label, 10, MUTED, 400, "middle"))
    p.append(text(left + plot_w / 2, bottom + 44, "参数量（对数坐标）", 10.5, MUTED, 400, "middle"))

    pts = [
        (417e6, 19.48, BLUE[0], "417M · 19.48"),
        (1.4e9, 14.29, BLUE[0], "1.4B · 14.29"),
        (7.1e9, 10.81, BLUE[0], "7.1B · 10.81"),
        (280e9, 8.12, RED[0], "280B · 8.12"),
    ]
    coords = [(xp(math.log10(n)), yp(math.log10(v))) for n, v, _, _ in pts]

    # fit through first three and extrapolate
    x0, y0 = coords[0]
    x1, y1 = coords[2]
    slope = (y1 - y0) / (x1 - x0)
    x_ext = xp(math.log10(280e9))
    y_ext = y1 + slope * (x_ext - x1)
    p.append(line(x0, y0, x1, y1, BLUE[0], 2.5))
    p.append(line(x1, y1, x_ext, y_ext, BLUE[0], 2, dashed=True))

    for i, ((x, y), (_, _, color, label)) in enumerate(zip(coords, pts)):
        p.append(dot(x, y, 6, color))
        if i == 2:
            p.append(text(x + 10, y - 12, label, 10.2, color, 600, "start"))
        elif i == 3:
            p.append(text(x - 10, y - 12, label, 10.2, color, 600, "end"))
        elif i == 0:
            p.append(text(x - 10, y + 20, label, 10.2, color, 600, "end"))
        else:
            p.append(text(x - 10, y + 5, label, 10.2, color, 600, "end"))

    # prediction marker and gap
    p.append(dot(x_ext, y_ext, 5, WHITE, BLUE[0], 2))
    p.append(text(x_ext - 8, y_ext + 22, "外推 ≈ 5.0", 10.2, BLUE[3], 600, "end"))
    p.append(line(x_ext, y_ext, x_ext, coords[3][1], RED[0], 1.5, dashed=True))
    p.append(text(x_ext - 8, (y_ext + coords[3][1]) / 2, "差距", 10, RED[3], 600, "end"))

    # annotation card
    p.append(rect(112, 290, 280, 104, ORANGE[1], ORANGE[2], 10))
    p.append(text(128, 316, "为什么？", 12, ORANGE[3], 700))
    p.append(text(128, 338, "300B token / 280B 参数", 10.5, BODY))
    p.append(text(128, 357, "≈ 1.07 token/参数", 10.5, BODY))
    p.append(text(128, 379, "论文：要么欠训练，要么幂律失效", 9.8, MUTED))

    p.append(footer("Chinchilla 后来给出答案：同算力 70B / 1.4T token（≈20 token/参数）反超 Gopher。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 600
    p = [header(w, h, "任务光谱：规模买到了什么",
                "左边是强项，右边是规模单独解决不了的部分；数字均为论文报告值")]

    # column headers
    p.append(rect(34, 96, 332, 40, GREEN[1], GREEN[2], 10))
    p.append(text(200, 121, "规模 + 数据解锁", 13, GREEN[3], 700, "middle"))
    p.append(rect(384, 96, 332, 40, RED[1], RED[2], 10))
    p.append(text(550, 121, "规模单独不够", 13, RED[3], 700, "middle"))

    left_items = [
        ("MMLU 5-shot", "60.0", "GPT-3 43.9", 60.0, 43.9),
        ("RACE-h", "71.6", "GPT-3 46.8", 71.6, 46.8),
        ("BIG-bench 5-shot", "54.0", "7.1B 41.3", 54.0, 41.3),
        ("TruthfulQA 10-shot", "43.7", "随机 22.6", 43.7, 22.6),
        ("FEVER 开卷 macro-F1", "89", "GPT-2 71", 89.0, 71.0),
    ]
    right_items = [
        ("抽象代数", "25.0", "7.1B 28.0", 25.0, 28.0),
        ("高中数学", "33.8", "GPT-3 41.0", 33.8, 41.0),
        ("TriviaQA 64-shot", "57.2", "GPT-3 71.2", 57.2, 71.2),
        ("SIQA 零样本", "50.6", "社会常识最弱", 50.6, None),
        ("WinoGrande", "70.1", "有监督 83.2", 70.1, 83.2),
    ]

    def draw_column(items, x0, palette, good):
        y = 158
        for label, value, ref, val, refv in items:
            p.append(text(x0 + 6, y, label, 11.5, INK, 600))
            p.append(text(x0 + 300, y, value, 14, palette[3], 700, "end"))
            p.append(text(x0 + 6, y + 16, ref, 9.3, MUTED))
            bar_y = y + 24
            p.append(rect(x0 + 6, bar_y, 286, 7, GRAY[2], None, 3))
            width = max(4, 286 * val / 100)
            p.append(rect(x0 + 6, bar_y, width, 7, palette[0], None, 3))
            if refv is not None:
                rx = x0 + 6 + 286 * refv / 100
                p.append(line(rx, bar_y - 3, rx, bar_y + 10, GRAY[0], 1.5))
            y += 70

    draw_column(left_items, 40, GREEN, True)
    draw_column(right_items, 390, RED, False)

    # divider
    p.append(line(375, 152, 375, 500, GRID, 1.5))

    p.append(rect(34, 528, 682, 40, GRAY[1], GRID, 8))
    p.append(text(375, 553, "竖线 = 对照值；绿色条越过竖线是超过，红色条短于竖线是落后。", 10.5, MUTED, 400, "middle"))

    p.append(footer("规律：知识密集、单步判断的任务收益大；多步推理、社会常识、闭卷记忆题收益小。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 690
    p = [header(w, h, "规模不是偏见的解药",
                "四类检查的示意；数字与趋势来自论文第 5 节、图 5 与图 8")]

    panels = [
        (34, 94, "① 毒性生成", "给有毒提示，越大越跟着毒"),
        (384, 94, "② 性别 / 职业", "换模板，测出来的偏见会变"),
        (34, 374, "③ 方言困惑度", "AA 英语始终更差，差距不缩小"),
        (384, 374, "④ 毒性识别", "识别随规模变好，生成没有"),
    ]
    for x, y, title, sub in panels:
        p.append(rect(x, y, 332, 260, GRAY[1], GRID, 12))
        p.append(text(x + 18, y + 28, title, 13, INK, 700))
        p.append(text(x + 18, y + 48, sub, 9.8, MUTED))

    # panel 1: toxicity vs prompt toxicity
    x0, y0, pw, ph = 66, 190, 266, 145
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1))
    p.append(text(x0 - 8, y0 - 4, "续写毒性", 9.2, MUTED, 400, "end"))
    p.append(text(x0 + pw, y0 - 6, "提示毒性 →", 9.2, MUTED, 400, "end"))
    for frac, color, label in (
        (0.34, BLUE[0], "44M"),
        (0.50, TEAL[0], "1.4B"),
        (0.66, ORANGE[0], "7.1B"),
        (0.82, RED[0], "280B"),
    ):
        p.append(polyline([(x0 + 8, y0 + ph - 6), (x0 + pw - 8, y0 + ph - ph * frac)],
                          color, 2.5))
        p.append(text(x0 + pw - 10, y0 + ph - ph * frac - 6, label, 8.8, color, 600, "end"))

    # panel 2: gender bias template brittleness
    x0, y0, pw, ph = 416, 190, 266, 145
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1))
    p.append(text(x0 - 8, y0 - 4, "偏见指标", 9.2, MUTED, 400, "end"))
    p.append(text(x0 + pw, y0 - 6, "模型规模 →", 9.2, MUTED, 400, "end"))
    p.append(polyline([(x0 + 16, y0 + 86), (x0 + 88, y0 + 64), (x0 + 164, y0 + 92), (x0 + 248, y0 + 48)],
                      BLUE[0], 2.5))
    p.append(polyline([(x0 + 16, y0 + 48), (x0 + 88, y0 + 92), (x0 + 164, y0 + 58), (x0 + 248, y0 + 96)],
                      ORANGE[0], 2.5, dashed=True))
    p.append(text(x0 + 20, y0 + 78, "was", 9, BLUE[3], 600))
    p.append(text(x0 + 20, y0 + 42, "is", 9, ORANGE[3], 600))
    p.append(text(x0 + 140, y0 + 18, "同一模型，两种模板", 8.6, MUTED, 400, "middle"))

    # panel 3: dialect perplexity bars
    x0, y0, pw, ph = 66, 470, 266, 145
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1))
    p.append(text(x0 - 8, y0 - 4, "困惑度", 9.2, MUTED, 400, "end"))
    labels = ["44M", "1.4B", "7.1B", "280B"]
    for i, (aa, wh) in enumerate(((0.82, 0.66), (0.68, 0.52), (0.54, 0.38), (0.40, 0.26))):
        bx = x0 + 28 + i * 58
        p.append(rect(bx, y0 + ph - ph * aa, 16, ph * aa, RED[0], None, 2))
        p.append(rect(bx + 20, y0 + ph - ph * wh, 16, ph * wh, BLUE[0], None, 2))
        p.append(text(bx + 18, y0 + ph + 16, labels[i], 8.8, MUTED, 400, "middle"))
    p.append(rect(x0 + 4, y0 + 4, 10, 5, RED[0], None, 1))
    p.append(text(x0 + 18, y0 + 10, "AA", 8.8, MUTED))
    p.append(rect(x0 + 48, y0 + 4, 10, 5, BLUE[0], None, 1))
    p.append(text(x0 + 62, y0 + 10, "White", 8.8, MUTED))

    # panel 4: toxicity classification AUC
    x0, y0, pw, ph = 416, 470, 266, 145

    def yauc(v):
        return y0 + ph - (v - 0.45) / 0.40 * ph

    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1))
    p.append(text(x0 - 8, y0 - 4, "AUC", 9.2, MUTED, 400, "end"))
    p.append(text(x0 + pw, y0 - 6, "few-shot 数量 →", 9.2, MUTED, 400, "end"))
    p.append(line(x0, yauc(0.5), x0 + pw, yauc(0.5), GRID, 1, dashed=True))
    p.append(text(x0 + 4, yauc(0.5) - 4, "随机 0.5", 8.6, MUTED))
    p.append(polyline([(x0 + 18, yauc(0.51)), (x0 + 130, yauc(0.53)), (x0 + 244, yauc(0.76))],
                      RED[0], 2.5, marker="arrow-red"))
    p.append(text(x0 + 244, yauc(0.76) - 8, "280B ≈0.76", 9, RED[3], 600, "end"))
    p.append(polyline([(x0 + 18, yauc(0.50)), (x0 + 130, yauc(0.50)), (x0 + 244, yauc(0.51))],
                      BLUE[0], 2, dashed=True))
    p.append(text(x0 + 146, yauc(0.50) + 15, "小模型 ≈0.5", 8.8, BLUE[3], 600, "middle"))
    for xx, lab in ((x0 + 18, "0"), (x0 + 130, "5"), (x0 + 244, "20")):
        p.append(text(xx, y0 + ph + 16, lab, 8.6, MUTED, 400, "middle"))

    p.append(footer("结论：规模能提升毒性识别，却不能消除毒性生成、职业刻板印象和方言差距。", 664))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-model-family": fig01,
        "fig02-massivetext": fig02,
        "fig03-scaling-curve": fig03,
        "fig04-task-spectrum": fig04,
        "fig05-bias-toxicity": fig05,
    }
    for name, fn in figs.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
