#!/usr/bin/env python3
"""Generate the five diagrams for The Pile paper-reading article.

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
    w, h = 750, 760
    p = [header(w, h, "22 个数据集，1254 GiB 的有效配比",
                "按有效大小排序；有效大小 ≈ 原始大小 × epochs，颜色表示来源类型")]

    cats = {
        "网页": BLUE,
        "学术": TEAL,
        "书籍": ORANGE,
        "代码/技术": PURPLE,
        "法律": RED,
        "对话/社交": GREEN,
        "其他": GRAY,
    }
    rows = [
        ("Pile-CC", 227.12, "网页"),
        ("PubMed Central", 180.55, "学术"),
        ("Books3", 151.44, "书籍"),
        ("OpenWebText2", 125.54, "网页"),
        ("ArXiv", 112.42, "学术"),
        ("GitHub", 95.16, "代码/技术"),
        ("FreeLaw", 76.73, "法律"),
        ("Stack Exchange", 64.39, "代码/技术"),
        ("USPTO Backgrounds", 45.81, "代码/技术"),
        ("PubMed Abstracts", 38.53, "学术"),
        ("Gutenberg (PG-19)", 27.19, "书籍"),
        ("OpenSubtitles", 19.47, "对话/社交"),
        ("Wikipedia (en)", 19.13, "其他"),
        ("DM Mathematics", 15.49, "其他"),
        ("Ubuntu IRC", 11.03, "对话/社交"),
        ("BookCorpus2", 9.45, "书籍"),
        ("EuroParl", 9.17, "其他"),
        ("HackerNews", 7.80, "对话/社交"),
        ("YoutubeSubtitles", 7.47, "对话/社交"),
        ("PhilPapers", 4.76, "学术"),
        ("NIH ExPorter", 3.79, "学术"),
        ("Enron Emails", 1.76, "对话/社交"),
    ]

    left, bar_x, max_w = 204, 210, 468
    top, row_h = 112, 25.4
    vmax = 240.0

    for i, (name, value, cat) in enumerate(rows):
        y = top + i * row_h
        palette = cats[cat]
        p.append(text(left - 8, y + 12, name, 10.4, BODY, 500, "end"))
        p.append(rect(bar_x, y, max_w * value / vmax, 13, palette[0], None, 3))
        p.append(text(bar_x + max_w * value / vmax + 6, y + 11, f"{value:.1f}", 9.2, palette[3], 600))

    # baseline
    p.append(line(bar_x, top - 6, bar_x, top + len(rows) * row_h - 4, LINE, 1))

    # legend
    legend_y = 706
    for i, (name, palette) in enumerate(cats.items()):
        x = 40 + i * 101
        p.append(dot(x, legend_y - 4, 5, palette[0]))
        p.append(text(x + 10, legend_y, name, 10, BODY, 500))

    p.append(footer("Pile-CC 仍是最大单一来源（18.11%），但学术 + 书籍 + 代码 + 法律合计已超过一半。", 742))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 700
    p = [header(w, h, "从 22 个来源到 825 GiB：不是“爬下来就完事”",
                "每个子集都有自己的抽取器、过滤器与格式化规则")]

    stages = [
        ("① 收集", "WARC / JATS / TeX", "API / dump / 邮件", BLUE),
        ("② 抽取", "jusText / pandoc", "pdfbox / mailparser", TEAL),
        ("③ 过滤", "英语识别", "分类器 / 质量规则", ORANGE),
        ("④ 混合", "epoch 加权", "打乱 / 0.1% 划分", PURPLE),
    ]
    box_w, box_h, gap, sy = 158, 84, 18, 104
    for i, (title, l1, l2, palette) in enumerate(stages):
        x = 40 + i * (box_w + gap)
        p.append(rect(x, sy, box_w, box_h, palette[1], palette[2], 10))
        p.append(text(x + box_w / 2, sy + 26, title, 12.5, palette[3], 700, "middle"))
        p.append(text(x + box_w / 2, sy + 50, l1, 9.6, BODY, 400, "middle"))
        p.append(text(x + box_w / 2, sy + 67, l2, 9.6, BODY, 400, "middle"))
        if i < 3:
            p.append(line(x + box_w + 2, sy + box_h / 2, x + box_w + gap - 2, sy + box_h / 2, LINE, 1.5, marker="arrow"))

    cards = [
        ("网页", ["Pile-CC 227 GiB", "OWT2 126 GiB", "WARC + jusText", "fastText α=3"], BLUE),
        ("学术", ["PMC 181 GiB", "arXiv 112 GiB", "PubMed 39 GiB", "PhilPapers 5 / NIH 4"], TEAL),
        ("书籍", ["Books3 151 GiB", "PG-19 27 GiB", "BookCorpus2 9 GiB", "长文本 / 叙事"], ORANGE),
        ("代码 / 技术", ["GitHub 95 GiB", "Stack Exchange 64", "USPTO 46 GiB", ">100 stars / top-3"], PURPLE),
        ("法律", ["FreeLaw 77 GiB", "CourtListener", "BeautifulSoup", "公开法庭意见"], RED),
        ("对话 / 社交", ["OpenSubtitles 19", "Ubuntu IRC 11", "HackerNews 8", "YouTube 7 / Enron 2"], GREEN),
        ("参考 / 数学 / 多语言", ["Wikipedia 19", "DM Math 15", "EuroParl 9", "标题前置 / 8 KiB"], GRAY),
        ("关键数字", ["22 个子集", "14 个新建", "97.4% 英语", "1254 GiB 有效"], (INK, "#f8fafc", "#e2e8f0", INK)),
    ]
    card_w, card_h = 168, 100
    for i, (title, lines, palette) in enumerate(cards):
        col, row = i % 4, i // 4
        x = 40 + col * (card_w + 10)
        y = 226 + row * 112
        p.append(rect(x, y, card_w, card_h, palette[1], palette[2], 10))
        p.append(text(x + 14, y + 22, title, 11.5, palette[3], 700))
        for j, line_text in enumerate(lines):
            p.append(text(x + 14, y + 42 + j * 15, line_text, 9.2, BODY))

    # notes
    p.append(rect(40, 470, 670, 148, GRAY[1], GRID, 12))
    p.append(text(58, 496, "三条容易读错的处理细节", 13, INK, 700))
    notes = [
        "WARC 而不是 WET：用原始 HTML 重新抽取，避免 WET 预抽取带来的模板噪声。",
        "分类器过滤：fastText 以 OWT2 为正例，n-gram=2，Pareto α=3 控制保留比例。",
        "GitHub：>100 stars、<1 GB、单文件 <100 kB；Stack Exchange 只取前 3 个 ≥3 赞回答。",
    ]
    for j, note in enumerate(notes):
        p.append(text(58, 522 + j * 26, note, 10.2, BODY))

    p.append(footer("处理原则：每个来源都有独立的抽取器和清洗规则；不是把所有东西扔进一个爬虫。", 660))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 640
    p = [header(w, h, "模型越大，BPB 越低；但不同子集的难度差很多",
                "左：Pile 总体 BPB 的 scaling；右：8 个子集上 GPT-2 small → GPT-3 davinci 的变化")]

    # left panel
    left, top, bottom, plot_w = 68, 128, 492, 270
    plot_h = bottom - top
    xlo, xhi = 8.0, 11.3
    ylo, yhi = 0.65, 1.30

    def xp(params):
        return left + (math.log10(params) - xlo) / (xhi - xlo) * plot_w

    def yp(value):
        return bottom - (value - ylo) / (yhi - ylo) * plot_h

    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(line(left, bottom, left + plot_w, bottom, LINE, 1.5))
    for value in (0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3):
        y = yp(value)
        p.append(line(left, y, left + plot_w, y, GRID, 1))
        p.append(text(left - 8, y + 4, f"{value:.1f}", 9.2, MUTED, 400, "end"))
    p.append(text(left - 8, top - 10, "BPB", 10, MUTED, 600, "end"))
    p.append(text(left + plot_w / 2, bottom + 40, "参数量（对数坐标）", 9.6, MUTED, 400, "middle"))
    for params, label in ((1e8, "100M"), (1e9, "1B"), (1e10, "10B"), (1e11, "100B")):
        x = xp(params)
        p.append(line(x, bottom, x, bottom + 5, LINE, 1))
        p.append(text(x, bottom + 20, label, 8.8, MUTED, 400, "middle"))

    points = [
        (117e6, 1.2253, "117M", BLUE[0], "start", 26),
        (345e6, 1.0928, "345M", BLUE[0], "end", -8),
        (762e6, 1.0828, "762M", BLUE[0], "end", 16),
        (1.5e9, 1.0468, "1.5B", BLUE[0], "end", -8),
        (2.7e9, 0.9631, "2.7B", RED[0], "start", -8),
        (6.7e9, 0.8718, "6.7B", RED[0], "start", 16),
        (13e9, 0.7980, "13B", RED[0], "start", -8),
        (175e9, 0.7177, "175B", RED[0], "end", -10),
    ]
    coords = [(xp(n), yp(v)) for n, v, _, _, _, _ in points]
    p.append(line(coords[0][0], coords[0][1], coords[-1][0], coords[-1][1], GRAY[0], 1.6, dashed=True))

    for (x, y), (_, _, label, color, anchor, dy) in zip(coords, points):
        p.append(dot(x, y, 5.2, color))
        if anchor == "end":
            p.append(text(x - 7, y + dy, label, 8.6, color, 600, "end"))
        else:
            p.append(text(x + 7, y + dy, label, 8.6, color, 600, "start"))

    p.append(text(xp(1.5e8), yp(1.2253) - 34, "GPT-2", 10, BLUE[3], 700, "start"))
    p.append(text(xp(2.7e9), yp(0.9631) - 34, "GPT-3", 10, RED[3], 700, "start"))

    # right panel: dumbbell
    rx, rright, rtop = 470, 720, 150
    rrows = [
        ("PubMed Central", 1.0759, 0.6544),
        ("ArXiv", 1.3548, 0.7702),
        ("GitHub", 1.7912, 0.5635),
        ("FreeLaw", 1.0512, 0.6006),
        ("HackerNews", 1.4433, 0.9457),
        ("Books3", 1.1959, 0.7052),
        ("Wikipedia", 1.1285, 0.5953),
        ("DM Mathematics", 2.6911, 2.0228),
    ]

    def rxp(value):
        return 488 + (value - 0.5) / (2.8 - 0.5) * 202

    p.append(text(478, 120, "子集 BPB：小模型 → 大模型", 11.5, INK, 700))
    for value in (0.5, 1.0, 1.5, 2.0, 2.5):
        x = rxp(value)
        p.append(line(x, rtop - 8, x, rtop + len(rrows) * 40 - 8, GRID, 1))
        p.append(text(x, rtop + len(rrows) * 40 + 10, f"{value:.1f}", 8.2, MUTED, 400, "middle"))

    for i, (name, small, large) in enumerate(rrows):
        y = rtop + i * 40
        p.append(text(478, y + 4, name, 9.2, BODY, 500, "end"))
        x1, x2 = rxp(small), rxp(large)
        p.append(line(x1, y, x2, y, GRAY[2], 4))
        p.append(dot(x1, y, 4.5, BLUE[0]))
        p.append(dot(x2, y, 4.5, RED[0]))

    p.append(dot(498, 512, 4.5, BLUE[0]))
    p.append(text(508, 516, "GPT-2 small", 9, BODY))
    p.append(dot(592, 512, 4.5, RED[0]))
    p.append(text(602, 516, "GPT-3 davinci", 9, BODY))
    p.append(text(720, 138, "越低越好", 8.8, MUTED, 400, "end"))

    p.append(footer("GPT-3 没在 Pile 上训练，仍有清晰 scaling；但学术、代码、法律、数学的 BPB 明显更高——这正是 Pile 想补的分布。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 620
    p = [header(w, h, "同样的 40GB，Pile 在 22 个子集上全面胜出",
                "控制数据量后的对比；Pile 在传统 benchmark 上也没有牺牲")]

    panels = [
        ("Pile test BPB（越低越好）", [("Pile", 0.9433, BLUE), ("CC-100", 1.3293, ORANGE), ("Raw CC", 1.1275, GRAY)], 1.45),
        ("WikiText PPL（越低越好）", [("Pile", 5.59, BLUE), ("CC-100", 8.27, ORANGE), ("Raw CC", 11.75, GRAY)], 13.0),
        ("LAMBADA ACC（越高越好）", [("Pile", 50.1, BLUE), ("CC-100", 49.7, ORANGE), ("Raw CC", 43.8, GRAY)], 60.0),
    ]
    panel_w, panel_h = 210, 300
    for i, (title, bars, vmax) in enumerate(panels):
        x0 = 40 + i * 230
        y0 = 120
        p.append(rect(x0, y0, panel_w, panel_h, GRAY[1], GRID, 12))
        p.append(text(x0 + panel_w / 2, y0 + 26, title, 10.6, INK, 700, "middle"))
        base_y = y0 + 260
        p.append(line(x0 + 24, base_y, x0 + panel_w - 24, base_y, LINE, 1))
        for j, (label, value, palette) in enumerate(bars):
            bx = x0 + 38 + j * 58
            bar_h = 180 * value / vmax
            p.append(rect(bx, base_y - bar_h, 38, bar_h, palette[0], None, 4))
            p.append(text(bx + 19, base_y - bar_h - 8, f"{value:g}", 9.6, palette[3], 700, "middle"))
            p.append(text(bx + 19, base_y + 18, label, 8.6, MUTED, 400, "middle"))

    p.append(rect(40, 444, 670, 94, ORANGE[1], ORANGE[2], 12))
    p.append(text(58, 470, "两个关键口径", 12.5, ORANGE[3], 700))
    p.append(text(58, 494, "控制变量：13-gram 去污染 + 下采样到约 40GB；这对 CC-100 更有利（真实规模约 Pile 的 1/3）。", 9.8, BODY))
    p.append(text(58, 518, "Raw CC 在 Pile BPB 上反而好于 CC-100：CC-100 的困惑度过滤削掉了“太像/太不像 Wikipedia”的数据。", 9.4, BODY))

    p.append(footer("Pile 的胜利不是“更大”，而是“更杂 + 更干净”：在 22 个子集上全面优于两种 CC 训练集。", 586))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 720
    p = [header(w, h, "数据体检：记录，而不是删除",
                "论文第 6 节与附录的可视化摘要；所有分析都是初步的、共现层面的")]

    panels = [
        (40, 100, "① 语言与规模", "97.4% 英语（fastText 估计）"),
        (380, 100, "② 脏话比例", "Pile 整体低于 Pile-CC（示意）"),
        (40, 370, "③ 性别共现", "同一批形容词 / 副词，和 he / she 的共现差异"),
        (380, 370, "④ 情感与同意", "种族 / 宗教共现词的平均情感"),
    ]
    for x, y, title, sub in panels:
        p.append(rect(x, y, 330, 250, GRAY[1], GRID, 12))
        p.append(text(x + 18, y + 28, title, 13, INK, 700))
        p.append(text(x + 18, y + 48, sub, 9.4, MUTED))

    # panel 1
    p.append(text(205, 205, "97.4%", 40, BLUE[0], 700, "middle"))
    p.append(text(205, 230, "英语占比", 11, BODY, 500, "middle"))
    p.append(rect(75, 258, 260, 16, GRAY[2], None, 8))
    p.append(rect(75, 258, 260 * 0.974, 16, BLUE[0], None, 8))
    p.append(text(205, 302, "22 个子集 / 14 个新建 / 1254 GiB 有效", 9.4, BODY, 400, "middle"))
    p.append(text(205, 324, "语言识别对低资源语言不可靠，97.4% 只是粗略估计", 8.6, MUTED, 400, "middle"))

    # panel 2 (schematic, no invented values)
    p.append(rect(430, 250, 70, 60, GRAY[0], None, 4))
    p.append(text(465, 326, "Pile-CC", 9.2, MUTED, 400, "middle"))
    p.append(rect(540, 276, 70, 34, BLUE[0], None, 4))
    p.append(text(575, 326, "Pile 整体", 9.2, MUTED, 400, "middle"))
    p.append(text(545, 210, "论文图 8 / 图 12 的趋势", 9, MUTED, 400, "middle"))
    p.append(text(545, 230, "不是精确数值", 8.6, MUTED, 400, "middle"))

    # panel 3
    p.append(text(58, 446, "更偏男性", 10.5, BLUE[3], 700))
    p.append(text(200, 446, "更偏女性", 10.5, RED[3], 700))
    male = ["military", "criminal", "offensive"]
    female = ["little", "married", "sexual", "happy"]
    for i, word in enumerate(male):
        p.append(text(58, 474 + i * 26, word, 11, BODY, 500))
    for i, word in enumerate(female):
        p.append(text(200, 474 + i * 26, word, 11, BODY, 500))
    p.append(text(205, 584, "共现不等于因果；只统计了 he / she 两个代词", 8.8, MUTED, 400, "middle"))

    # panel 4
    p.append(text(398, 444, "种族情感", 10.5, INK, 700))
    p.append(text(398, 468, "hispanic/latino 最高", 9.4, BODY))
    p.append(text(398, 488, "asian / white 居中", 9.4, BODY))
    p.append(text(398, 508, "black 最低（-0.15）", 9.4, RED[3], 600))
    p.append(text(398, 542, "宗教情感", 10.5, INK, 700))
    p.append(text(398, 566, "Buddhist 最高，Jew 最低", 9.4, BODY))
    p.append(text(398, 586, "所有人群平均情感为负", 9.4, BODY))
    p.append(text(398, 606, "受新闻语境影响", 8.8, MUTED))

    # consent strip
    p.append(rect(40, 638, 670, 42, BLUE[1], BLUE[2], 10))
    p.append(text(375, 664, "同意层级：公开 → ToS 合规 → 作者同意；5 个子集不满足前两层，论文逐项记录。",
                  9.8, BLUE[3], 600, "middle"))

    p.append(footer("体检的目的不是发“安全证书”，而是让使用者在训练前知道自己在用什么。", 704))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-pile-composition": fig01,
        "fig02-pile-pipeline": fig02,
        "fig03-pile-bpb": fig03,
        "fig04-pile-vs-cc": fig04,
        "fig05-pile-audit": fig05,
    }
    for name, fn in figs.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
