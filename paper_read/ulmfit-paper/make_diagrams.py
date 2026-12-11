#!/usr/bin/env python3
"""Generate the ten diagrams for the ULMFiT article.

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
MONO = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"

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


def mono(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}" '
        f'font-family="{MONO}">{esc(value)}</text>'
    )


def lines(x, y, values, size=14, color=BODY, weight=400, lh=22, anchor="start"):
    return "".join(
        text(x, y + i * lh, v, size, color, weight, anchor)
        for i, v in enumerate(values)
    )


def rect(x, y, w, h, fill, stroke=None, rx=10, dashed=False, width=1.5):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=3, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linejoin="round" '
        f'stroke-linecap="round"{dash}{mark}/>'
    )


def path(d, color=LINE, width=3, fill="none", dashed=False, marker=None):
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width}" '
        f'stroke-linejoin="round" stroke-linecap="round"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke="#ffffff", sw=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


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
        ("arrow-ink", INK),
    ):
        markers += (
            f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width // 2}" height="{height // 2}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(width / 2, 48, title, 25, INK, 700, "middle")}
    {text(width / 2, 78, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y, x=None, width=1500):
    return f"""    {text(x if x is not None else width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, label, fill, stroke, label_color, values, size=15, label_size=17):
    out = rect(x, y, w, h, fill, stroke, rx=12)
    out += text(x + 18, y + 32, label, label_size, label_color, 700)
    out += lines(x + 18, y + 62, values, size, BODY, 400, 24)
    return out


def chip(x, y, w, h, label, value, fill, stroke, color, size=13):
    out = rect(x, y, w, h, fill, stroke, rx=8)
    out += text(x + 12, y + h / 2 + 5, label, size, color, 700)
    out += text(x + w - 12, y + h / 2 + 5, value, size, color, 700, "end")
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""

    # chart panel
    body += rect(70, 120, 820, 700, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "验证错误率随训练 epoch 的变化（示意）", 18, INK, 700)

    x0, y0, x1, y1 = 150, 740, 840, 220
    body += line(x0, y1, x0, y0, LINE, 2)
    body += line(x0, y0, x1, y0, LINE, 2)
    for i in range(6):
        xx = x0 + (x1 - x0) * i / 5
        body += line(xx, y0, xx, y0 + 8, LINE, 2)
        body += text(xx, y0 + 28, str(i), 12, MUTED, 400, "middle")
    for i, val in enumerate([5.0, 6.0, 7.0, 8.0]):
        yy = y0 - (y0 - y1) * (val - 4.5) / 4.0
        body += line(x0 - 8, yy, x0, yy, LINE, 2)
        body += text(x0 - 16, yy + 5, f"{val:.1f}", 12, MUTED, 400, "end")
    body += text((x0 + x1) / 2, y0 + 58, "epoch", 13, MUTED, 400, "middle")
    body += text(x0 - 44, (y0 + y1) / 2, "错误率", 12, MUTED, 400, "middle")

    def cy(v):
        return y0 - (y0 - y1) * (v - 4.5) / 4.0

    # full fine-tuning: early min then rise
    full_pts = [(0, 7.6), (0.5, 6.5), (1.0, 5.9), (1.5, 5.8), (2.5, 6.3), (3.5, 6.8), (5, 7.3)]
    ulm_pts = [(0, 7.6), (0.5, 6.4), (1.0, 5.7), (2.0, 5.2), (3.0, 5.05), (4.0, 5.0), (5, 5.0)]
    full_xy = [(x0 + (x1 - x0) * t / 5, cy(v)) for t, v in full_pts]
    ulm_xy = [(x0 + (x1 - x0) * t / 5, cy(v)) for t, v in ulm_pts]
    body += polyline(full_xy, RED[0], 3)
    body += polyline(ulm_xy, BLUE[0], 3)
    body += dot(full_xy[3][0], full_xy[3][1], 7, RED[0])
    body += line(full_xy[3][0], full_xy[3][1], full_xy[3][0], y0, RED[0], 1.5, True)
    body += text(610, cy(6.9), "Full：早期最低，随后遗忘/过拟合", 12, RED[3], 700, "end")
    body += text(610, cy(5.15), "ULMFiT：稳定，后期不回升", 12, BLUE[3], 700, "end")

    # legend
    body += line(110, 812, 150, 812, RED[0], 3)
    body += text(160, 817, "全模型微调（Full）", 12, BODY)
    body += line(360, 812, 400, 812, BLUE[0], 3)
    body += text(410, 817, "ULMFiT 分类器微调", 12, BODY)

    # right cards
    cards = [
        ("太激进 → 灾难性遗忘", RED, [
            "全层用同一个学习率，底层也被大幅更新",
            "预训练学到的通用语言知识被冲掉",
            "小数据上尤其明显；TREC-6 上 Full 反而比不微调差",
        ], 120),
        ("太保守 → 收敛慢 / 过拟合", ORANGE, [
            "只微调最后一层（Last）会严重欠拟合",
            "训练误差都降不到 0；TREC-6 上错误率 16.09%",
            "冻结太多层，等于浪费了预训练的主体",
        ], 340),
        ("ULMFiT 的三个闸门", GREEN, [
            "判别式学习率：底层小、顶层大",
            "STLR：短上升、长下降，后期精修",
            "逐步解冻：先动任务层，再动通用层",
        ], 560),
    ]
    for label, color, vals, cy0 in cards:
        body += card(930, cy0, 500, 190, label, color[1], color[2], color[3], vals, 13, 17)

    note = "注：曲线为论文 Figure 4 趋势的示意，不是逐点读数；纵轴为验证错误率。"
    return w, h, "fig01-catastrophic-forgetting", header(
        w, h,
        "朴素微调的两个失败模式",
        "太激进会遗忘，太保守会欠拟合；ULMFiT 用三个闸门夹住中间",
    ) + body + footer(note, h - 24)


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 920
    body = ""

    panels = [
        {
            "x": 70, "color": BLUE, "tag": "a",
            "title": "通用域 LM 预训练",
            "kicker": "只做一次",
            "items": ["WikiText-103", "28,595 篇文章", "约 1.03 亿词", "目标：学语言"],
            "bottom": "输出：一个会英文的通用 LM",
        },
        {
            "x": 545, "color": TEAL, "tag": "b",
            "title": "目标域 LM 微调",
            "kicker": "每个任务一次",
            "items": ["目标任务文本", "可有标签，也可无标签", "判别式微调 + STLR", "目标：适配分布"],
            "bottom": "输出：一个懂目标领域的 LM",
        },
        {
            "x": 1020, "color": ORANGE, "tag": "c",
            "title": "分类器微调",
            "kicker": "每个任务一次",
            "items": ["加两层线性分类头", "逐步解冻 + concat pooling", "BPT3C + 双向集成", "目标：完成分类"],
            "bottom": "输出：一个任务分类器",
        },
    ]

    for panel in panels:
        x = panel["x"]
        color = panel["color"]
        body += rect(x, 120, 410, 590, color[1], color[2], rx=16)
        body += rect(x + 24, 142, 46, 34, color[0], None, rx=8)
        body += text(x + 47, 165, panel["tag"], 17, "#ffffff", 700, "middle")
        body += text(x + 86, 164, panel["title"], 20, INK, 700)
        body += text(x + 24, 202, panel["kicker"], 13, color[3], 700)
        for i, item in enumerate(panel["items"]):
            yy = 252 + i * 58
            body += dot(x + 36, yy - 5, 5, color[0])
            body += text(x + 52, yy, item, 15, BODY)
        body += line(x + 24, 500, x + 386, 500, color[2], 1.5)
        body += text(x + 24, 536, panel["bottom"], 13, color[3], 700)

    # arrows
    body += line(486, 410, 534, 410, INK, 3, False, "arrow-ink")
    body += line(961, 410, 1009, 410, INK, 3, False, "arrow-ink")

    # bottom band
    body += rect(70, 748, 1360, 110, "#f8fafc", "#e2e8f0", rx=14)
    body += text(96, 782, "同一套架构，三段数据流", 16, INK, 700)
    body += text(96, 814, "3 层 AWD-LSTM / 400 维嵌入 / 1150 隐藏单元；预训练只做一次，后两段每个任务做一次。", 13, BODY)
    body += text(96, 840, "双向版本：前向 + 后向两个 LM，各自微调分类器，最后平均预测（错误率再降 0.5–0.7）。", 13, BODY)

    note = "注：三段式的划分来自论文 Figure 1；图中“可有标签，也可无标签”指 LM 微调阶段，分类器阶段仍然使用有标签数据。"
    return w, h, "fig02-three-stages", header(
        w, h,
        "ULMFiT 的三段式",
        "通用域预训练 → 目标域 LM 微调 → 分类器微调",
    ) + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 900
    body = ""

    # left layer stack
    body += rect(70, 120, 640, 680, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "按层分配学习率", 18, INK, 700)

    layers = [
        ("分类头（从零训练）", "η_L = 0.01", ORANGE, "任务特定"),
        ("LSTM 第 3 层", "η / 2.6 = 0.00385", ORANGE, "偏任务"),
        ("LSTM 第 2 层", "η / 2.6² = 0.00148", BLUE, "中间"),
        ("LSTM 第 1 层", "η / 2.6³ = 0.00057", BLUE, "偏通用"),
        ("词嵌入", "η / 2.6⁴ = 0.00022", BLUE, "通用"),
    ]
    for i, (name, lr, color, tag) in enumerate(layers):
        y = 190 + i * 104
        body += rect(110, y, 560, 82, color[1], color[2], rx=10)
        body += text(132, y + 33, name, 17, INK, 700)
        body += text(132, y + 61, tag, 12, MUTED, 400)
        body += mono(640, y + 46, lr, 14, color[3], 700, "end")
        if i < len(layers) - 1:
            body += text(410, y + 96, "÷ 2.6", 12, color[3], 700, "middle")

    # right explanation
    body += rect(750, 120, 680, 680, "#ffffff", "#cbd5e1", rx=16)
    body += text(776, 158, "为什么不给所有层同一个学习率", 18, INK, 700)
    body += lines(776, 196, [
        "CV 的经验：底层学到通用特征，顶层学到任务特征。",
        "NLP 也类似：底层保留语言知识，顶层适配分类任务。",
        "如果所有层用同一个大学习率，底层会被冲掉；",
        "如果都用小学习率，顶层又学得太慢。",
    ], 14, BODY, 400, 26)

    body += rect(776, 310, 628, 104, "#f8fafc", "#e2e8f0", rx=10)
    body += text(796, 342, "标准 SGD", 13, MUTED, 700)
    body += mono(796, 374, "θ_t = θ_{t-1} - η · ∇J(θ)", 16, INK, 700)

    body += rect(776, 434, 628, 104, BLUE[1], BLUE[2], rx=10)
    body += text(796, 466, "判别式微调", 13, BLUE[3], 700)
    body += mono(796, 498, "θ_t^l = θ_{t-1}^l - η^l · ∇J(θ)", 16, INK, 700)

    body += rect(776, 558, 628, 100, "#fffbeb", "#fcd34d", rx=10)
    body += text(796, 590, "经验规则", 13, ORANGE[3], 700)
    body += text(796, 620, "先只微调最后一层，确定 η^L；再令 η^{l-1} = η^l / 2.6。", 14, BODY)

    body += text(776, 704, "2.6 是论文试出来的经验常数，没有敏感性分析。", 13, MUTED, 400)
    body += text(776, 732, "图中的 η_L = 0.01 是分类器示意；LM 的基础学习率是 0.004。", 13, MUTED, 400)

    # bottom band
    body += rect(70, 820, 1360, 40, "#f8fafc", "#e2e8f0", rx=8)
    body += text(96, 846, "一句话：越靠近输入的层越“通用”，越靠近输出的层越“任务特定”；学习率应该跟这个梯度走。", 13, BODY)

    note = "注：学习率数值为按 η_L=0.01 逐层除以 2.6 的示意；论文没有报告每层的绝对学习率。"
    return w, h, "fig03-discriminative-ft", header(
        w, h,
        "判别式微调：不同层，不同学习率",
        "最后一层学习率最大，每往下一层除以 2.6",
    ) + body + footer(note, h - 12)


# ---------------------------------------------------------------- fig 4
def fig04():
    w, h = 1500, 900
    body = ""

    # chart
    body += rect(70, 120, 830, 700, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "STLR：短上升 + 长下降", 18, INK, 700)

    x0, y0, x1, y1 = 150, 740, 850, 220
    body += line(x0, y1, x0, y0, LINE, 2)
    body += line(x0, y0, x1, y0, LINE, 2)
    body += text((x0 + x1) / 2, y0 + 58, "训练迭代 t", 13, MUTED, 400, "middle")
    body += text(x0 - 42, (y0 + y1) / 2, "学习率", 12, MUTED, 400, "middle")

    max_y = y1 + 40
    min_y = y0 - 40
    cut_x = x0 + (x1 - x0) * 0.1
    body += line(x0, min_y, x1, min_y, GREEN[0], 1.5, True)
    body += text(x1, min_y - 10, "η_max", 12, GREEN[3], 700, "end")
    body += line(x0, y0 - 12, x1, y0 - 12, GRAY[0], 1.2, True)
    body += text(x1, y0 - 22, "η_max / 32", 12, GRAY[3], 700, "end")
    body += line(cut_x, y0, cut_x, y1, ORANGE[0], 2, True)
    body += text(cut_x + 10, y1 + 18, "cut = 0.1T", 12, ORANGE[3], 700)

    # rise + decay
    body += polyline([(x0, y0 - 12), (cut_x, max_y)], BLUE[0], 4)
    body += polyline([(cut_x, max_y), (x1, y0 - 12)], BLUE[0], 4)
    body += dot(cut_x, max_y, 7, BLUE[0])

    # legend in the empty top-right area
    body += line(560, 216, 600, 216, BLUE[0], 3)
    body += text(612, 221, "上升段：0 – 0.1T（10%）", 12, BLUE[3], 700)
    body += line(560, 244, 600, 244, BLUE[0], 3)
    body += text(612, 249, "下降段：0.1T – T（90%）", 12, BLUE[3], 700)

    for frac, label in [(0, "0"), (0.1, "0.1T"), (0.5, "0.5T"), (1.0, "T")]:
        xx = x0 + (x1 - x0) * frac
        body += line(xx, y0, xx, y0 + 8, LINE, 2)
        body += text(xx, y0 + 28, label, 12, MUTED, 400, "middle")

    # right cards
    body += rect(930, 120, 500, 200, TEAL[1], TEAL[2], rx=14)
    body += text(956, 156, "超参数", 18, TEAL[3], 700)
    body += chip(956, 178, 448, 36, "cut_frac", "0.1", "#ffffff", TEAL[2], TEAL[3])
    body += chip(956, 222, 448, 36, "ratio", "32", "#ffffff", TEAL[2], TEAL[3])
    body += chip(956, 266, 448, 36, "η_max", "0.01", "#ffffff", TEAL[2], TEAL[3])

    body += rect(930, 344, 500, 230, "#f8fafc", "#e2e8f0", rx=14)
    body += text(956, 380, "形状的意义", 17, INK, 700)
    body += lines(956, 414, [
        "短上升：快速进入参数空间的合适区域。",
        "长下降：后期小步精修，避免冲掉预训练知识。",
        "最低学习率是最高值的 1/32，不是降到 0。",
    ], 13, BODY, 400, 26)

    body += rect(930, 598, 500, 222, "#fffbeb", "#fcd34d", rx=14)
    body += text(956, 634, "和 cosine 比", 17, ORANGE[3], 700)
    body += lines(956, 668, [
        "大数据（AG）：cosine 有竞争力，甚至略好。",
        "小数据（TREC-6）：cosine 明显落后。",
        "STLR 的优势主要来自“短上升 + 长下降”的形状。",
    ], 13, BODY, 400, 26)

    # bottom band
    body += rect(70, 842, 1360, 40, "#f8fafc", "#e2e8f0", rx=8)
    body += text(96, 868, "一句话：先用较大的学习率找到区域，再用较小的学习率精修；不要把“三角形”当成目的，形状才是。", 13, BODY)

    note = "注：曲线为 STLR 公式的示意；T 为总迭代数，cut_frac=0.1，ratio=32。"
    return w, h, "fig04-stlr", header(
        w, h,
        "STLR：先快速进入，再慢慢精修",
        "前 10% 迭代线性上升，后 90% 线性下降",
    ) + body + footer(note, h - 16)


# ---------------------------------------------------------------- fig 5
def fig05():
    w, h = 1500, 950
    body = ""

    body += text(70, 130, "逐步解冻：从最后一层开始，一层一层往上开", 18, INK, 700)

    stages = [
        ("第 1 个 epoch", ["分类头"], "只解冻分类头；其余冻结"),
        ("第 2 个 epoch", ["分类头", "LSTM 3"], "解冻 LSTM 3；已解冻层一起训"),
        ("第 3 个 epoch", ["分类头", "LSTM 3", "LSTM 2"], "解冻 LSTM 2；继续往上"),
        ("最后", ["分类头", "LSTM 3", "LSTM 2", "LSTM 1", "嵌入"], "全部解冻，训到收敛"),
    ]
    layer_names = ["分类头", "LSTM 3", "LSTM 2", "LSTM 1", "嵌入"]

    for i, (title, unfrozen, desc) in enumerate(stages):
        x = 70 + i * 350
        body += rect(x, 160, 320, 500, "#f8fafc", "#e2e8f0", rx=14)
        body += text(x + 20, 196, title, 17, INK, 700)
        body += text(x + 20, 224, desc, 12, MUTED, 400)
        for j, name in enumerate(layer_names):
            yy = 260 + j * 68
            active = name in unfrozen
            fill = ORANGE[1] if active else "#f1f5f9"
            stroke = ORANGE[0] if active else "#cbd5e1"
            body += rect(x + 24, yy, 272, 52, fill, stroke, rx=8)
            body += text(x + 40, yy + 32, name, 14, INK if active else MUTED, 700 if active else 400)
            body += text(x + 278, yy + 32, "解冻" if active else "冻结", 12, ORANGE[3] if active else MUTED, 700, "end")
        if i < 3:
            body += line(x + 326, 410, x + 344, 410, INK, 3, False, "arrow-ink")

    # bottom comparison band
    body += rect(70, 690, 1360, 170, "#ffffff", "#cbd5e1", rx=14)
    body += text(96, 726, "四种策略在三个数据集上的验证错误率（IMDb / TREC-6 / AG）", 15, INK, 700)
    rows = [
        ("Full：一次性全解冻", "6.87 / 6.86 / 5.81", GRAY),
        ("Last：只训最后一层", "6.49 / 16.09 / 8.38", RED),
        ("Chain-thaw：一次只训一层", "5.39 / 6.71 / 5.90", PURPLE),
        ("Freez + 判别式 + STLR：完整组合", "5.00 / 5.69 / 5.38", GREEN),
    ]
    for i, (label, val, color) in enumerate(rows):
        yy = 756 + i * 24
        body += text(96, yy, label, 12, color[3], 700)
        body += mono(900, yy, val, 12, BODY, 400, "end")
    body += text(96, 852, "逐步解冻单独用约等于 Full；它的价值主要来自和判别式、STLR 的组合。", 12, MUTED, 400)

    note = "注：数字来自论文 Table 7；Last 在 TREC-6 上严重欠拟合，16.09% 比从零训练还差。"
    return w, h, "fig05-gradual-unfreezing", header(
        w, h,
        "逐步解冻：先动任务层，再动通用层",
        "每解冻一层训练一个 epoch；最后所有层一起训到收敛",
    ) + body + footer(note, h - 20)


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 980
    body = ""

    # left pipeline
    body += rect(70, 120, 760, 770, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "分类头与 BPT3C", 18, INK, 700)

    # document
    body += rect(100, 190, 700, 90, BLUE[1], BLUE[2], rx=10)
    body += text(120, 222, "长文档", 15, BLUE[3], 700)
    body += text(120, 252, "切成固定长度的 batch：b1 → b2 → b3 → b4", 13, BODY)

    # chunks
    for i in range(4):
        x = 100 + i * 178
        body += rect(x, 306, 158, 58, "#ffffff", BLUE[2], rx=8)
        body += text(x + 79, 332, f"b{i + 1}", 14, BLUE[3], 700, "middle")
        body += text(x + 79, 352, "LSTM", 11, MUTED, 400, "middle")
        if i < 3:
            body += line(x + 158, 335, x + 174, 335, BLUE[0], 2, False, "arrow-blue")

    body += text(100, 396, "每个 batch 用上一个 batch 的最终状态初始化；只回传贡献预测的块。", 12, MUTED, 400)

    # pooling
    body += rect(100, 426, 700, 92, TEAL[1], TEAL[2], rx=10)
    body += text(120, 458, "Concat pooling", 15, TEAL[3], 700)
    body += text(120, 486, "h_c = [ h_T , maxpool(H) , meanpool(H) ]", 14, BODY)
    body += text(120, 508, "最后一个隐状态 + 最大池化 + 平均池化", 11, MUTED, 400)

    # classifier
    body += rect(100, 548, 700, 120, ORANGE[1], ORANGE[2], rx=10)
    body += text(120, 580, "两层线性分类头", 15, ORANGE[3], 700)
    body += text(120, 610, "Linear → BatchNorm → ReLU → Dropout → Linear → Softmax", 13, BODY)
    body += text(120, 640, "这两层是唯一从零训练的参数", 11, MUTED, 400)

    body += text(100, 706, "双向 LM：前向 LM + 后向 LM 各训一个分类器，预测平均。", 13, BODY)
    body += text(100, 736, "IMDb 单模型 5.30% → 双向 4.58%；收益约 0.5–0.7 个点。", 13, BODY)

    # right side: bidirectional diagram
    body += rect(860, 120, 570, 770, "#ffffff", "#cbd5e1", rx=16)
    body += text(886, 158, "双向集成", 18, INK, 700)

    # forward
    body += rect(890, 196, 240, 110, BLUE[1], BLUE[2], rx=10)
    body += text(1010, 232, "前向 LM", 16, BLUE[3], 700, "middle")
    body += text(1010, 262, "从左到右", 12, MUTED, 400, "middle")
    body += text(1010, 286, "分类器 A", 12, BLUE[3], 700, "middle")

    # backward
    body += rect(1160, 196, 240, 110, PURPLE[1], PURPLE[2], rx=10)
    body += text(1280, 232, "后向 LM", 16, PURPLE[3], 700, "middle")
    body += text(1280, 262, "从右到左", 12, MUTED, 400, "middle")
    body += text(1280, 286, "分类器 B", 12, PURPLE[3], 700, "middle")

    body += line(1010, 306, 1010, 390, BLUE[0], 2, False, "arrow-blue")
    body += line(1280, 306, 1280, 390, PURPLE[0], 2, False, "arrow-purple")

    body += rect(960, 390, 360, 80, "#f8fafc", "#cbd5e1", rx=10)
    body += text(1140, 422, "预测平均", 16, INK, 700, "middle")
    body += text(1140, 448, "(p_forward + p_backward) / 2", 12, MUTED, 400, "middle")

    body += line(1140, 470, 1140, 530, INK, 2, False, "arrow-ink")
    body += rect(1010, 530, 260, 64, GREEN[0], None, rx=10)
    body += text(1140, 570, "最终分类", 16, "#ffffff", 700, "middle")

    body += rect(890, 630, 510, 180, "#fffbeb", "#fcd34d", rx=10)
    body += text(914, 666, "代价与收益", 15, ORANGE[3], 700)
    body += lines(914, 698, [
        "收益：错误率降 0.5–0.7 个点；IMDb 5.30 → 4.58。",
        "代价：两个 LM、两个分类器；训练和推理都翻倍。",
        "它不是单模型双向编码，而是两个单向模型的集成。",
    ], 12, BODY, 400, 24)

    note = "注：BPT3C = BPTT for Text Classification；池化符号 H 表示文档所有时间步的隐状态。"
    return w, h, "fig06-classifier-head", header(
        w, h,
        "分类器微调：池化、切块与双向集成",
        "concat pooling 抓住关键信号，BPT3C 让长文档可训练",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 950
    body = ""

    data = [
        ("IMDb", 5.9, 4.6, "22.0%"),
        ("TREC-6", 3.9, 3.6, "7.7%"),
        ("AG", 6.57, 5.01, "23.7%"),
        ("DBpedia", 0.84, 0.80, "4.8%"),
        ("Yelp-bi", 2.64, 2.16, "18.2%"),
        ("Yelp-full", 30.58, 29.98, "2.0%"),
    ]

    # left chart
    body += rect(70, 120, 820, 760, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "测试错误率：最好基线 vs ULMFiT", 18, INK, 700)
    body += text(96, 184, "越低越好；每组的左柱是基线，右柱是 ULMFiT", 12, MUTED, 400)

    x0, y0, x1, y1 = 170, 800, 830, 230
    body += line(x0, y1, x0, y0, LINE, 2)
    body += line(x0, y0, x1, y0, LINE, 2)

    # scale to 35
    maxv = 35
    def bx(v):
        return x0 + (x1 - x0) * v / maxv

    for tick in [0, 10, 20, 30]:
        xx = bx(tick)
        body += line(xx, y0, xx, y0 + 8, LINE, 2)
        body += text(xx, y0 + 28, str(tick), 12, MUTED, 400, "middle")
    body += text((x0 + x1) / 2, y0 + 56, "错误率 (%)", 12, MUTED, 400, "middle")

    group_h = 96
    for i, (name, base, ours, rel) in enumerate(data):
        gy = 210 + i * group_h
        body += text(96, gy + 28, name, 14, INK, 700)
        body += rect(x0, gy + 6, bx(base) - x0, 26, "#cbd5e1", None, rx=4)
        body += text(bx(base) + 8, gy + 25, f"{base:.2f}", 11, GRAY[3], 700)
        body += rect(x0, gy + 40, bx(ours) - x0, 26, BLUE[0], None, rx=4)
        body += text(bx(ours) + 8, gy + 59, f"{ours:.2f}", 11, BLUE[3], 700)

    # right cards: relative reduction
    body += rect(920, 120, 510, 760, "#ffffff", "#cbd5e1", rx=16)
    body += text(946, 158, "相对错误率降幅", 18, INK, 700)
    body += text(946, 184, "同时标注相对降幅与绝对降幅", 12, MUTED, 400)

    reductions = [
        ("IMDb", 22.0, 1.30),
        ("AG", 23.7, 1.56),
        ("Yelp-bi", 18.2, 0.48),
        ("TREC-6", 7.7, 0.30),
        ("DBpedia", 4.8, 0.04),
        ("Yelp-full", 2.0, 0.60),
    ]
    maxr = 25
    for i, (name, rel, absolute) in enumerate(reductions):
        yy = 212 + i * 88
        body += text(946, yy + 18, name, 13, BODY, 700)
        body += rect(946, yy + 28, 380, 20, "#f1f5f9", None, rx=4)
        bw = 380 * rel / maxr
        color = BLUE[0] if rel >= 18 else (ORANGE[0] if rel >= 7 else GRAY[0])
        body += rect(946, yy + 28, max(4, bw), 20, color, None, rx=4)
        body += text(946, yy + 68, f"相对 {rel:.1f}%", 12, color, 700)
        body += text(1330, yy + 68, f"绝对 {absolute:.2f} 点", 11, MUTED, 400, "end")

    body += rect(946, 760, 458, 92, "#fffbeb", "#fcd34d", rx=10)
    body += text(966, 792, "18–24% 只覆盖 3/6 个数据集", 14, ORANGE[3], 700)
    body += text(966, 820, "DBpedia 和 Yelp-full 接近天花板，", 11, BODY)
    body += text(966, 840, "相对降幅小，绝对降幅也只有 0.04 / 0.60 个点。", 11, BODY)

    note = "注：基线取论文 Table 2/3 中各数据集的最好基线；TREC-6 的 7.7% 提升不显著（测试集只有 500 个样本）。"
    return w, h, "fig07-main-results", header(
        w, h,
        "六个数据集的主结果",
        "IMDb、AG、Yelp-bi 的相对降幅在 18–24%；另外三个小得多",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 950
    body = ""

    # left chart
    body += rect(70, 120, 760, 760, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 158, "标签效率：100 个标签能顶多少数据（示意）", 17, INK, 700)

    x0, y0, x1, y1 = 150, 760, 810, 240
    body += line(x0, y1, x0, y0, LINE, 2)
    body += line(x0, y0, x1, y0, LINE, 2)
    body += text((x0 + x1) / 2, y0 + 58, "有标签样本数（对数刻度，示意）", 12, MUTED, 400, "middle")
    body += text(x0 - 40, (y0 + y1) / 2, "错误率（越低越好）", 12, MUTED, 400, "middle")

    # y ticks: 5–8% error
    for err in (5, 6, 7, 8):
        yy = y0 - (y0 - y1) * (err - 5.0) / 3.0
        body += line(x0 - 8, yy, x0, yy, LINE, 2)
        body += text(x0 - 16, yy + 5, str(err), 12, MUTED, 400, "end")

    # schematic curves: error goes down as labels grow
    from_scratch = [(0.05, 7.6), (0.30, 7.0), (0.60, 6.2), (0.95, 5.7)]
    supervised = [(0.05, 7.0), (0.30, 6.4), (0.60, 5.8), (0.95, 5.4)]
    semi = [(0.05, 6.7), (0.30, 6.0), (0.60, 5.5), (0.95, 5.2)]

    def pt(p):
        return (
            x0 + (x1 - x0) * p[0],
            y0 - (y0 - y1) * (p[1] - 5.0) / 3.0,
        )

    body += polyline([pt(p) for p in from_scratch], GRAY[0], 3, True)
    body += polyline([pt(p) for p in supervised], BLUE[0], 3)
    body += polyline([pt(p) for p in semi], TEAL[0], 3)

    body += line(x0 + (x1 - x0) * 0.05, y0, x0 + (x1 - x0) * 0.05, y1, ORANGE[0], 2, True)
    body += text(x0 + (x1 - x0) * 0.05 + 8, y1 + 18, "100 标签", 12, ORANGE[3], 700)

    for pts, color, label, dy in (
        (from_scratch, GRAY, "从零训练", -14),
        (supervised, BLUE, "监督 ULMFiT", 26),
        (semi, TEAL, "半监督 ULMFiT", 26),
    ):
        ex, ey = pt(pts[-1])
        body += dot(ex, ey, 6, color[0])
        body += text(x1 - 10, ey + dy, label, 12, color[3], 700, "end")

    body += text(96, 846, "曲线只表示趋势，不是精确读数；纵轴越低越好。", 11, MUTED, 400)

    # right cards
    cards = [
        ("IMDb · 监督", "10×", "100 标签 → 匹配 1,000 标签", BLUE),
        ("AG · 监督", "20×", "100 标签 → 匹配 2,000 标签", BLUE),
        ("IMDb · 半监督", "100×", "100 标签 + 50k 无标签 → 匹配 10,000 标签", TEAL),
        ("AG · 半监督", "50×", "100 标签 + 100k 无标签 → 匹配 5,000 标签", TEAL),
    ]
    for i, (label, mult, desc, color) in enumerate(cards):
        cx = 860 + (i % 2) * 300
        cy = 140 + (i // 2) * 250
        body += rect(cx, cy, 280, 220, color[1], color[2], rx=14)
        body += text(cx + 20, cy + 34, label, 14, color[3], 700)
        body += text(cx + 20, cy + 92, mult, 40, color[3], 700)
        body += text(cx + 20, cy + 132, "匹敌的从零训练数据", 11, MUTED, 400)
        body += text(cx + 20, cy + 164, desc, 11, BODY)

    body += rect(860, 650, 580, 200, "#fffbeb", "#fcd34d", rx=12)
    body += text(884, 686, "三个口径提醒", 15, ORANGE[3], 700)
    body += lines(884, 718, [
        "曲线是验证集误差，不是测试集。",
        "100× 是 IMDb 半监督的最佳案例，不是平均值。",
        "标签效率 ≠ 算力效率：预训练成本没有算进去。",
    ], 12, BODY, 400, 26)

    note = "注：倍数来自论文 §5 的文字总结；100 个标签匹配的是从零训练所需的有标签样本数。"
    return w, h, "fig08-low-shot", header(
        w, h,
        "低资源学习：100 个标签能顶多少数据",
        "监督设置 10×/20×；半监督设置 50×/100×",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 980
    body = ""

    panels = [
        {
            "x": 70, "y": 120, "w": 660, "h": 350,
            "title": "预训练有没有用", "color": BLUE,
            "sub": "验证错误率（越低越好）",
            "rows": [
                ("IMDb", "5.63", "5.00"),
                ("TREC-6", "10.67", "5.69"),
                ("AG", "5.52", "5.38"),
            ],
            "head": ("不预训练", "预训练"),
        },
        {
            "x": 770, "y": 120, "w": 660, "h": 350,
            "title": "LM 质量重不重要", "color": TEAL,
            "sub": "普通 LM vs AWD-LSTM",
            "rows": [
                ("IMDb", "5.98", "5.00"),
                ("TREC-6", "7.41", "5.69"),
                ("AG", "5.76", "5.38"),
            ],
            "head": ("普通 LM", "AWD-LSTM"),
        },
        {
            "x": 70, "y": 500, "w": 660, "h": 420,
            "title": "LM 微调怎么做", "color": ORANGE,
            "sub": "IMDb / TREC-6 / AG",
            "rows": [
                ("不做 LM 微调", "6.99", "6.38", "6.09"),
                ("Full", "5.86", "6.54", "5.61"),
                ("Full + 判别式", "5.55", "6.36", "5.47"),
                ("Full + 判别式 + STLR", "5.00", "5.69", "5.38"),
            ],
            "head": ("IMDb", "TREC-6", "AG"),
        },
        {
            "x": 770, "y": 500, "w": 660, "h": 420,
            "title": "分类器怎么微调", "color": PURPLE,
            "sub": "IMDb / TREC-6 / AG",
            "rows": [
                ("从零训练", "9.93", "13.36", "6.81"),
                ("Last", "6.49", "16.09", "8.38"),
                ("Chain-thaw", "5.39", "6.71", "5.90"),
                ("Freez + 判别式 + STLR", "5.00", "5.69", "5.38"),
            ],
            "head": ("IMDb", "TREC-6", "AG"),
        },
    ]

    for panel in panels:
        x, y, pw, ph = panel["x"], panel["y"], panel["w"], panel["h"]
        color = panel["color"]
        body += rect(x, y, pw, ph, "#f8fafc", "#e2e8f0", rx=14)
        body += text(x + 22, y + 36, panel["title"], 17, INK, 700)
        body += text(x + 22, y + 60, panel["sub"], 11, MUTED, 400)
        head = panel["head"]
        if len(head) == 2:
            body += text(x + 230, y + 92, head[0], 11, MUTED, 700)
            body += text(x + 420, y + 92, head[1], 11, color[3], 700)
            for i, (label, a, b) in enumerate(panel["rows"]):
                yy = y + 128 + i * 58
                body += text(x + 22, yy, label, 13, BODY, 700)
                body += rect(x + 210, yy - 18, 120, 30, "#e2e8f0", None, rx=6)
                body += text(x + 270, yy + 3, a, 12, GRAY[3], 700, "middle")
                body += rect(x + 400, yy - 18, 120, 30, color[1], color[2], rx=6)
                body += text(x + 460, yy + 3, b, 12, color[3], 700, "middle")
        else:
            body += text(x + 250, y + 92, head[0], 10, MUTED, 700)
            body += text(x + 365, y + 92, head[1], 10, MUTED, 700)
            body += text(x + 480, y + 92, head[2], 10, MUTED, 700)
            for i, (label, a, b, c) in enumerate(panel["rows"]):
                yy = y + 132 + i * 62
                body += text(x + 22, yy, label, 12, BODY, 700)
                for j, (val, xx) in enumerate([(a, 250), (b, 365), (c, 480)]):
                    # highlight best (lowest) in each row? keep simple: last row highlighted
                    fill = color[1] if i == len(panel["rows"]) - 1 else "#ffffff"
                    stroke = color[2] if i == len(panel["rows"]) - 1 else "#e2e8f0"
                    body += rect(x + xx - 45, yy - 19, 90, 32, fill, stroke, rx=6)
                    body += text(x + xx, yy + 2, val, 12, color[3] if i == len(panel["rows"]) - 1 else BODY, 700, "middle")

    # bottom band
    body += rect(70, 928, 1360, 28, "#fffbeb", "#fcd34d", rx=6)
    body += text(96, 947, "读法：没有单项技术在所有数据集上最优；预训练对小数据帮助最大，STLR/判别式在小数据上是让 LM 微调“从有害变有益”的关键。", 11, ORANGE[3], 700)

    note = "注：数字来自论文 Table 4–7，均为验证错误率；表内加粗行是完整组合。"
    return w, h, "fig09-ablations", header(
        w, h,
        "四组消融：每个技巧贡献了什么",
        "预训练、LM 质量、LM 微调、分类器微调",
    ) + body + footer(note, h - 8)


# ---------------------------------------------------------------- fig 10
def fig10():
    w, h = 1500, 900
    body = ""

    ty = 440
    body += line(70, ty, 1430, ty, LINE, 3, False, "arrow-ink")

    nodes = [
        ("2015", "Dai & Le", ["LM 预训练 + 微调", "需要百万域内文档"], GRAY, False),
        ("2017", "CoVe", ["机器翻译编码器", "上下文词向量"], BLUE, True),
        ("2017", "AWD-LSTM", ["ULMFiT 的基座", "调好的 dropout"], GRAY, False),
        ("2018-01", "ULMFiT", ["三段式 + 三个技巧", "文本分类 SOTA"], ORANGE, True),
        ("2018-06", "GPT-1", ["Transformer 解码器", "生成式预训练"], TEAL, False),
        ("2018-10", "BERT", ["Transformer 编码器", "掩码 LM + 全层微调"], GREEN, True),
        ("2019", "GPT-2", ["更大规模", "零样本多任务"], PURPLE, False),
        ("2020", "GPT-3", ["上下文学习", "少样本替代部分微调"], BLUE, True),
    ]

    for i, (year, title, subs, color, above) in enumerate(nodes):
        x = 120 + i * 180
        body += dot(x, ty, 9, color[0])
        bw, bh = 172, 112
        if above:
            by = ty - 180
            body += line(x, ty - 12, x, by + bh, color[0], 2)
        else:
            by = ty + 66
            body += line(x, ty + 12, x, by, color[0], 2)
        body += rect(x - bw / 2, by, bw, bh, color[1], color[2], rx=10)
        body += text(x, by + 28, year, 12, color[3], 700, "middle")
        body += text(x, by + 54, title, 14, INK, 700, "middle")
        body += text(x, by + 78, subs[0], 10.5, BODY, 400, "middle")
        body += text(x, by + 98, subs[1], 10.5, BODY, 400, "middle")

    # bottom band
    body += rect(70, 690, 1360, 160, "#f8fafc", "#e2e8f0", rx=14)
    body += text(96, 726, "ULMFiT 留下什么，失去什么", 16, INK, 700)
    body += text(96, 758, "留下：预训练 + 微调范式 / 分层学习率 / STLR / 逐步解冻 / concat pooling / 工程可复现性。", 13, BODY)
    body += text(96, 786, "被替代：LSTM 基座 → Transformer；双向集成 → 单模型双向编码；任务头从零训练 → 轻量头/提示。", 13, BODY)
    body += text(96, 814, "一句话：具体配方过时了，但“先学语言，再学任务”的方法论留下来了。", 13, GREEN[3], 700)

    note = "注：时间线为简化示意；ELMo（2018-02）与 ULMFiT 同期，图中未单列。"
    return w, h, "fig10-lineage", header(
        w, h,
        "从 ULMFiT 到 GPT/BERT",
        "预训练 + 微调的范式被继承，LSTM 配方被 Transformer 取代",
    ) + body + footer(note, h - 20)


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figs = [
        fig01, fig02, fig03, fig04, fig05,
        fig06, fig07, fig08, fig09, fig10,
    ]
    for fn in figs:
        w, h, name, svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name} ({w}x{h})")


if __name__ == "__main__":
    main()
