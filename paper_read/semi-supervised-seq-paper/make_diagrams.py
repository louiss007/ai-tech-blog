#!/usr/bin/env python3
"""Generate the nine diagrams for the Semi-supervised Sequence Learning article.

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


def panel(x, y, w, h, fill="#f8fafc", stroke="#e2e8f0", rx=16):
    return rect(x, y, w, h, fill, stroke, rx=rx)


def bar(x, y, w, h, fill, stroke=None, rx=4):
    return rect(x, y, w, h, fill, stroke, rx=rx, width=1)


def token(x, y, w, h, label, fill, stroke, color, size=15):
    out = rect(x, y, w, h, fill, stroke, rx=8)
    out += text(x + w / 2, y + h / 2 + 6, label, size, color, 700, "middle")
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""

    body += card(
        60, 330, 250, 220, "同域无标签文本", GRAY[1], GRAY[2], GRAY[3],
        ["IMDB 的 50k 无标签", "20NG / DBpedia 训练文本", "RT 另加 IMDB / Amazon"],
        size=14, label_size=18,
    )

    body += card(
        370, 175, 380, 170, "① 循环语言模型 LM-LSTM", BLUE[1], BLUE[2], BLUE[3],
        ["目标：预测下一个词", "结构：去掉自编码器的编码器", "预训练约 50 万步，batch 128"],
        size=14, label_size=18,
    )
    body += card(
        370, 425, 380, 200, "② 序列自编码器 SA-LSTM", TEAL[1], TEAL[2], TEAL[3],
        ["目标：读入整篇 → 重建整篇", "编码器与解码器共享权重", "EOS 后开始重建；反向只回传 400 步"],
        size=14, label_size=18,
    )

    body += card(
        830, 290, 270, 210, "预训练后的 LSTM", PURPLE[1], PURPLE[2], PURPLE[3],
        ["词嵌入 + 循环权重", "作为下游任务的初始化", "不是冻结的特征"],
        size=14, label_size=18,
    )

    body += card(
        1170, 290, 260, 210, "有标签分类任务", ORANGE[1], ORANGE[2], ORANGE[3],
        ["全量微调", "LSTM + 分类头", "早停 + 高 dropout"],
        size=14, label_size=18,
    )

    body += card(
        830, 630, 600, 160, "评测", GRAY[1], GRAY[2], GRAY[3],
        ["IMDB / Rotten Tomatoes / 20 Newsgroups / DBpedia", "CIFAR-10：按行输入像素，测试跨模态"],
        size=14, label_size=18,
    )

    body += line(310, 400, 370, 280, LINE, 2.5, marker="arrow")
    body += line(310, 470, 370, 510, LINE, 2.5, marker="arrow")
    body += line(750, 260, 830, 360, LINE, 2.5, marker="arrow")
    body += line(750, 525, 830, 440, LINE, 2.5, marker="arrow")
    body += line(1100, 395, 1170, 395, LINE, 2.5, marker="arrow")
    body += line(1300, 500, 1170, 630, LINE, 2.5, marker="arrow")

    body += text(750, 145, "无监督预训练", 14, BLUE[0], 700, "middle")
    body += text(1300, 250, "有监督微调", 14, ORANGE[0], 700, "middle")

    return header(w, h, "整体流程：同域无标签预训练 → 有标签微调",
                  "预训练只做一次；每个下游任务再做一次全量微调") + body + footer(
        "注意：这里的预训练语料与目标任务同域；Rotten Tomatoes 的 16.7% 还额外用了 790 万条 Amazon 影评。",
        855,
    )


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 950
    body = ""

    # left panel: LM
    body += panel(50, 120, 690, 780)
    body += text(395, 165, "LM-LSTM：预测下一个词", 20, BLUE[3], 700, "middle")
    body += text(395, 195, "读入前缀，在每个时间步预测下一个 token", 13, MUTED, 400, "middle")

    xs = [110, 270, 430, 590]
    labels = ["w1", "w2", "w3", "w4"]
    for x, lab in zip(xs, labels):
        body += token(x, 235, 70, 50, lab, BLUE[1], BLUE[2], BLUE[3])
    body += rect(110, 340, 550, 90, BLUE[1], BLUE[2], rx=10)
    body += text(385, 385, "LSTM（读入前缀）", 18, BLUE[3], 700, "middle")
    body += text(385, 412, "隐状态 h1 … h4", 12, MUTED, 400, "middle")

    for x in xs:
        body += line(x + 35, 285, x + 35, 340, LINE, 2, marker="arrow")

    preds = ["w2", "w3", "w4", "w5"]
    for x, lab in zip(xs, preds):
        body += token(x, 500, 70, 50, lab, BLUE[1], "#ffffff", BLUE[3])
        body += line(x + 35, 430, x + 35, 500, LINE, 2, marker="arrow-blue")

    body += text(395, 610, "每个隐状态只服务“下一个词”的预测", 14, BODY, 400, "middle")
    body += text(395, 645, "作者的解释：语言模型是短期目标，", 13, MUTED, 400, "middle")
    body += text(395, 670, "隐状态主要捕捉局部下一步的能力", 13, MUTED, 400, "middle")
    body += text(395, 730, "预训练目标：P(w_t | w_<t)", 15, BLUE[3], 700, "middle")
    body += text(395, 790, "在 IMDB 上：LM-LSTM 7.64%（表格）/ 8.98%（正文）", 13, RED[3], 400, "middle")

    # right panel: SA
    body += panel(760, 120, 690, 780)
    body += text(1105, 165, "SA-LSTM：读入整篇 → 重建整篇", 20, TEAL[3], 700, "middle")
    body += text(1105, 195, "编码器与解码器共享权重；整篇压进一个隐状态", 13, MUTED, 400, "middle")

    for i, lab in enumerate(labels):
        x = 850 + i * 130
        body += token(x, 225, 70, 48, lab, TEAL[1], TEAL[2], TEAL[3])

    body += rect(985, 315, 240, 78, TEAL[1], TEAL[2], rx=10)
    body += text(1105, 350, "编码器 LSTM", 16, TEAL[3], 700, "middle")
    body += text(1105, 374, "读完整篇", 12, MUTED, 400, "middle")
    for i in range(4):
        x = 850 + i * 130 + 35
        body += line(x, 273, 1105, 315, LINE, 1.8, marker="arrow")

    body += dot(1105, 440, 26, TEAL[0])
    body += text(1105, 446, "z", 18, "#ffffff", 700, "middle")
    body += line(1105, 393, 1105, 414, LINE, 2, marker="arrow-teal")

    body += rect(985, 500, 240, 78, TEAL[1], TEAL[2], rx=10)
    body += text(1105, 535, "解码器 LSTM", 16, TEAL[3], 700, "middle")
    body += text(1105, 559, "从 z 重建", 12, MUTED, 400, "middle")
    body += line(1105, 466, 1105, 500, LINE, 2, marker="arrow-teal")

    for i, lab in enumerate(labels):
        x = 850 + i * 130
        body += token(x, 620, 70, 48, lab, "#ffffff", TEAL[2], TEAL[3])
        body += line(1105, 578, x + 35, 620, LINE, 1.8, marker="arrow-teal")

    # tied weights dashed double arrow
    body += line(940, 354, 940, 539, PURPLE[0], 2, dashed=True)
    body += text(925, 450, "权重共享", 12, PURPLE[3], 700, "end")

    body += text(1105, 710, "前向：完整读入，不开窗", 13, BODY, 400, "middle")
    body += text(1105, 737, "反向：只回传序列末尾 400 步", 13, RED[3], 400, "middle")
    body += text(1105, 780, "目标：重建输入序列本身", 15, TEAL[3], 700, "middle")

    return header(w, h, "两种预训练目标的结构对比",
                  "左边预测下一个词；右边把整篇读成一个向量再重建") + body + footer(
        "序列自编码器的“重建整篇”要打折扣：前向不截断，但反向只优化最后 400 步。",
        930,
    )


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 850
    body = ""

    body += text(110, 135, "默认：只在最后一步分类", 18, INK, 700)
    xs = [150, 350, 550, 750, 950]
    labs = ["t1", "t2", "t3", "t4", "t5"]
    for x, lab in zip(xs, labs):
        body += token(x, 190, 80, 55, lab, GRAY[1], GRAY[2], GRAY[3])
    body += line(1110, 217, 1180, 217, LINE, 2, marker="arrow")
    body += rect(1180, 185, 190, 65, ORANGE[1], ORANGE[2], rx=8)
    body += text(1275, 213, "分类损失", 14, ORANGE[3], 700, "middle")
    body += text(1275, 238, "只用 h5", 12, MUTED, 400, "middle")
    body += text(750, 300, "梯度只从最后一步往回传，早期时间步容易被稀释", 13, MUTED, 400, "middle")

    body += text(110, 400, "linear label gain：每一步都加损失，权重 0 → 1", 18, INK, 700)
    ws = ["0.2", "0.4", "0.6", "0.8", "1.0"]
    for x, lab, wt in zip(xs, labs, ws):
        body += token(x, 455, 80, 55, lab, BLUE[1], BLUE[2], BLUE[3])
        body += line(x + 40, 510, x + 40, 560, LINE, 2, marker="arrow")
        body += rect(x, 560, 80, 58, ORANGE[1], ORANGE[2], rx=8)
        body += text(x + 40, 585, "损失", 12, ORANGE[3], 700, "middle")
        body += text(x + 40, 607, "× " + wt, 12, ORANGE[3], 700, "middle")

    # weight ramp
    px0, py0, px1, py1 = 1230, 470, 1430, 640
    body += text(1330, 450, "时间步权重", 13, MUTED, 400, "middle")
    body += line(px0, py1, px0, py0, LINE, 2)
    body += line(px0, py1, px1, py1, LINE, 2)
    body += polyline([(px0, py1), (px1, py0)], ORANGE[0], 3)
    body += text(px0 - 8, py0 + 5, "1", 11, MUTED, 400, "end")
    body += text(px0 - 8, py1 + 5, "0", 11, MUTED, 400, "end")
    body += text(px1, py1 + 24, "t", 11, MUTED, 400, "middle")

    body += card(
        120, 680, 1260, 110, "同一个技巧，三种结果", GRAY[1], GRAY[2], GRAY[3],
        ["DBpedia 普通 LSTM：13.64% → 1.32%（大幅改善）",
         "IMDB SA-LSTM：7.24% → 9.17%（变差）    ·    20 Newsgroups 普通 LSTM：18.0% → 71.6%（灾难）"],
        size=14, label_size=17,
    )

    return header(w, h, "linear label gain：把梯度注入更早的时间步",
                  "每个时间步都加分类损失，权重从 0 线性升到 1") + body + footer(
        "linear label gain 不是通用技巧：它在 DBpedia 上极有效，在 20 Newsgroups 上几乎让模型失效。",
        830,
    )


# ---------------------------------------------------------------- fig 5
def fig05_stability():
    w, h = 1500, 900
    body = ""

    def axis(px, py, pw, ph):
        out = ""
        out += line(px, py + ph, px, py, LINE, 2)
        out += line(px, py + ph, px + pw, py + ph, LINE, 2)
        for i in range(6):
            xx = px + pw * i / 5
            out += line(xx, py + ph, xx, py + ph + 8, LINE, 2)
            out += text(xx, py + ph + 28, str(i * 100), 11, MUTED, 400, "middle")
        for i, val in enumerate([10, 8, 6, 4, 2, 0]):
            yy = py + ph * i / 5
            out += line(px - 8, yy, px, yy, LINE, 2)
            out += text(px - 14, yy + 4, str(val), 11, MUTED, 400, "end")
        out += text(px + pw / 2, py + ph + 58, "训练步数", 13, MUTED, 400, "middle")
        out += text(px - 52, py + ph / 2, "损失", 12, MUTED, 400, "middle")
        return out

    def to_xy(px, py, pw, ph, t, v):
        x = px + pw * t / 500
        y = py + ph * (1 - v / 10)
        return (x, y)

    # left: plain LSTM
    body += panel(50, 120, 680, 720)
    body += text(390, 165, "普通 LSTM：对超参很敏感", 20, RED[3], 700, "middle")
    body += text(390, 195, "隐藏单元调大 / 反传步数调多 → 目标函数爆炸", 13, MUTED, 400, "middle")
    px, py, pw, ph = 150, 250, 520, 480
    body += axis(px, py, pw, ph)
    small = [(0, 9.6), (50, 7.0), (100, 5.0), (150, 3.8), (200, 3.2), (300, 2.9), (400, 2.7), (500, 2.6)]
    big = [(0, 9.6), (50, 7.5), (90, 6.2), (120, 7.4), (140, 9.2), (150, 10.0), (160, 10.0)]
    body += polyline([to_xy(px, py, pw, ph, t, v) for t, v in small], GREEN[0], 3)
    body += polyline([to_xy(px, py, pw, ph, t, v) for t, v in big], RED[0], 3)
    body += text(px + pw - 8, py + 30, "小幅调参：能收敛", 12, GREEN[3], 700, "end")
    body += text(px + 190, py + 20, "调大超参：很快发散", 12, RED[3], 700)

    # right: pretrained
    body += panel(760, 120, 690, 720)
    body += text(1105, 165, "预训练后的 LSTM：更稳", 20, GREEN[3], 700, "middle")
    body += text(1105, 195, "改变隐藏单元或反传步数，训练几乎不受影响", 13, MUTED, 400, "middle")
    px2, py2, pw2, ph2 = 860, 250, 520, 480
    body += axis(px2, py2, pw2, ph2)
    s1 = [(0, 9.4), (50, 7.0), (100, 5.2), (150, 4.0), (200, 3.3), (300, 2.9), (400, 2.7), (500, 2.6)]
    s2 = [(0, 9.5), (50, 7.2), (100, 5.4), (150, 4.2), (200, 3.5), (300, 3.0), (400, 2.8), (500, 2.7)]
    body += polyline([to_xy(px2, py2, pw2, ph2, t, v) for t, v in s1], BLUE[0], 3)
    body += polyline([to_xy(px2, py2, pw2, ph2, t, v) for t, v in s2], TEAL[0], 3)
    body += text(px2 + pw2 - 8, py2 + 30, "配置 A", 12, BLUE[3], 700, "end")
    body += text(px2 + pw2 - 8, py2 + 52, "配置 B", 12, TEAL[3], 700, "end")

    body += text(750, 800, "两条曲线几乎重合：预训练把“调参就崩”变成了“怎么调都不太崩”", 14, BODY, 700, "middle")

    return header(w, h, "预训练最扎实的贡献：让长文档上的 LSTM 稳定下来",
                  "示意图，依据论文对 IMDB 稳定性的定性描述；论文没有给出方差") + body + footer(
        "论文原话：普通 LSTM 增大隐藏单元或反传步数会很快崩；用序列自编码器初始化后，这些改变几乎不影响训练。",
        865,
    )


# ---------------------------------------------------------------- fig 4
def fig04_main_results():
    w, h = 1500, 900
    body = ""

    # left panel: IMDB, RT, 20NG
    body += panel(50, 130, 720, 680)
    body += text(410, 175, "三个中等规模数据集", 19, INK, 700, "middle")
    body += text(410, 203, "灰色 = 此前最好；彩色 = 论文最佳配置", 12, MUTED, 400, "middle")

    px, py, pw, ph = 150, 260, 560, 430
    # axis 0..20
    body += line(px, py + ph, px, py, LINE, 2)
    body += line(px, py + ph, px + pw, py + ph, LINE, 2)
    for i in range(5):
        val = i * 5
        yy = py + ph - ph * val / 20
        body += line(px - 8, yy, px, yy, LINE, 2)
        body += text(px - 14, yy + 4, str(val), 11, MUTED, 400, "end")
        body += line(px, yy, px + pw, yy, GRID, 1)
    body += text(px - 52, py + ph / 2, "测试错误率 %", 12, MUTED, 400, "middle")

    groups = [
        ("IMDB", 7.42, 7.24),
        ("RT", 18.5, 16.7),
        ("20NG", 17.1, 15.6),
    ]
    gw = pw / len(groups)
    bw = 52
    for i, (name, prev, best) in enumerate(groups):
        cx = px + gw * i + gw / 2
        x1 = cx - bw - 6
        x2 = cx + 6
        body += bar(x1, py + ph - ph * prev / 20, bw, ph * prev / 20, GRAY[2], GRAY[0])
        body += bar(x2, py + ph - ph * best / 20, bw, ph * best / 20, BLUE[1], BLUE[0])
        body += text(x1 + bw / 2, py + ph - ph * prev / 20 - 8, f"{prev}", 12, GRAY[3], 700, "middle")
        body += text(x2 + bw / 2, py + ph - ph * best / 20 - 8, f"{best}", 12, BLUE[3], 700, "middle")
        body += text(cx, py + ph + 34, name, 14, INK, 700, "middle")

    body += text(410, 760, "IMDB：普通 SA-LSTM    ·    RT：SA + 790 万条 Amazon 影评    ·    20NG：普通 SA-LSTM", 12, MUTED, 400, "middle")

    # right panel: DBpedia
    body += panel(810, 130, 640, 680)
    body += text(1130, 175, "DBpedia（字符级，14 类）", 19, INK, 700, "middle")
    body += text(1130, 203, "灰色 = 此前最好（Large ConvNet）；彩色 = 论文最佳配置", 12, MUTED, 400, "middle")

    px2, py2, pw2, ph2 = 910, 260, 480, 430
    # axis 0..2.0
    body += line(px2, py2 + ph2, px2, py2, LINE, 2)
    body += line(px2, py2 + ph2, px2 + pw2, py2 + ph2, LINE, 2)
    for i in range(5):
        val = i * 0.5
        yy = py2 + ph2 - ph2 * val / 2.0
        body += line(px2 - 8, yy, px2, yy, LINE, 2)
        body += text(px2 - 14, yy + 4, f"{val:.1f}", 11, MUTED, 400, "end")
        body += line(px2, yy, px2 + pw2, yy, GRID, 1)
    body += text(px2 - 52, py2 + ph2 / 2, "测试错误率 %", 12, MUTED, 400, "middle")

    bw2 = 90
    for i, (name, val, fill, stroke) in enumerate([
        ("此前最好", 1.74, GRAY[2], GRAY[0]),
        ("论文最佳", 1.19, BLUE[1], BLUE[0]),
    ]):
        cx = px2 + pw2 / 3 + i * 140
        body += bar(cx - bw2 / 2, py2 + ph2 - ph2 * val / 2.0, bw2, ph2 * val / 2.0, fill, stroke)
        body += text(cx, py2 + ph2 - ph2 * val / 2.0 - 8, f"{val}", 13, stroke, 700, "middle")
        body += text(cx, py2 + ph2 + 34, name, 13, INK, 700, "middle")

    body += text(1130, 760, "论文最佳 = 三层 SA-LSTM + linear label gain；普通 SA-LSTM 是 2.34%，输给 1.74%", 12, RED[3], 400, "middle")

    return header(w, h, "主结果：每个数据集的最佳配置都赢了，但配置不同",
                  "IMDB 与 20NG 是普通 SA-LSTM；RT 用外部数据；DBpedia 用三层 + linear gain") + body + footer(
        "Table 1 的“SA-LSTM”一列不是同一个方法，而是每个数据集挑出来的最佳变体。",
        865,
    )


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 900
    body = ""

    body += panel(60, 130, 1380, 650)
    body += text(750, 172, "Rotten Tomatoes：无标签数据的三个台阶", 20, INK, 700, "middle")
    body += text(750, 200, "测试错误率越低越好；虚线是此前最好 CNN-non-static 的 18.5%", 12, MUTED, 400, "middle")

    px, py, pw, ph = 400, 280, 820, 380
    # axis 15..21
    lo, hi = 15.0, 21.0
    body += line(px, py + ph, px, py, LINE, 2)
    body += line(px, py + ph, px + pw, py + ph, LINE, 2)
    for i in range(7):
        val = lo + i
        xx = px + pw * (val - lo) / (hi - lo)
        body += line(xx, py + ph, xx, py + ph + 8, LINE, 2)
        body += text(xx, py + ph + 28, f"{val:.0f}", 11, MUTED, 400, "middle")
        body += line(xx, py, xx, py + ph, GRID, 1)
    body += text(px + pw / 2, py + ph + 58, "测试错误率 %", 13, MUTED, 400, "middle")

    rows = [
        ("LSTM + word2vec", 20.5, GRAY[2], GRAY[0], GRAY[3]),
        ("SA-LSTM（普通）", 20.3, GRAY[2], GRAY[0], GRAY[3]),
        ("SA + IMDB 无标签", 18.6, TEAL[1], TEAL[0], TEAL[3]),
        ("SA + Amazon 影评", 16.7, BLUE[1], BLUE[0], BLUE[3]),
    ]
    top = py + 30
    gap = 82
    for i, (name, val, fill, stroke, color) in enumerate(rows):
        y = top + i * gap
        body += text(px - 24, y + 22, name, 14, INK, 700, "end")
        x0 = px
        x1 = px + pw * (val - lo) / (hi - lo)
        body += bar(x0, y, x1 - x0, 34, fill, stroke)
        body += text(x1 + 10, y + 23, f"{val}%", 14, color, 700)

    # reference line 18.5
    xr = px + pw * (18.5 - lo) / (hi - lo)
    body += line(xr, py - 10, xr, py + ph, RED[0], 2, dashed=True)
    body += text(xr + 6, py - 18, "CNN-non-static 18.5%", 11, RED[3], 700)

    body += text(750, 760, "20.3% → 18.6%：加 5 万量级的 IMDB 无标签；18.6% → 16.7%：加 790 万条 Amazon 影评", 13, BODY, 400, "middle")

    return header(w, h, "外部无标签数据的价值：RT 的 16.7% 是怎么来的",
                  "普通 SA-LSTM 只有 20.3%，并不如此前最好；两个台阶都靠额外的无标签数据") + body + footer(
        "论文正文用“准确率 79.7% → 83.3%”描述这一步，换算成错误率就是 20.3% → 16.7%。",
        850,
    )


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 900
    body = ""

    body += panel(60, 130, 1380, 660)
    body += text(750, 172, "DBpedia：各变体的测试错误率", 20, INK, 700, "middle")
    body += text(750, 200, "横轴是测试错误率；普通 LSTM 的 13.64% 超出坐标，画在边缘", 12, MUTED, 400, "middle")

    px, py, pw, ph = 470, 270, 760, 400
    lo, hi = 0.0, 3.0
    body += line(px, py + ph, px, py, LINE, 2)
    body += line(px, py + ph, px + pw, py + ph, LINE, 2)
    for i in range(7):
        val = i * 0.5
        xx = px + pw * (val - lo) / (hi - lo)
        body += line(xx, py + ph, xx, py + ph + 8, LINE, 2)
        body += text(xx, py + ph + 28, f"{val:.1f}", 11, MUTED, 400, "middle")
        body += line(xx, py, xx, py + ph, GRID, 1)
    body += text(px + pw / 2, py + ph + 58, "测试错误率 %", 13, MUTED, 400, "middle")

    rows = [
        ("普通 LSTM", 13.64, RED[1], RED[0], RED[3], True),
        ("SA-LSTM（普通）", 2.34, RED[1], RED[0], RED[3], False),
        ("LM-LSTM", 1.50, TEAL[1], TEAL[0], TEAL[3], False),
        ("SA-LSTM（词级）", 1.40, TEAL[1], TEAL[0], TEAL[3], False),
        ("LSTM + linear gain", 1.32, ORANGE[1], ORANGE[0], ORANGE[3], False),
        ("SA + linear gain", 1.23, ORANGE[1], ORANGE[0], ORANGE[3], False),
        ("三层 SA + linear gain", 1.19, BLUE[1], BLUE[0], BLUE[3], False),
    ]
    top = py + 22
    gap = 48
    for i, (name, val, fill, stroke, color, offscale) in enumerate(rows):
        y = top + i * gap
        body += text(px - 24, y + 20, name, 14, INK, 700, "end")
        if offscale:
            body += bar(px, y, pw, 28, fill, stroke)
            body += text(px + 12, y + 19, "13.64（超出坐标 0–3.0）", 12, RED[3], 700)
        else:
            x1 = px + pw * (val - lo) / (hi - lo)
            body += bar(px, y, x1 - px, 28, fill, stroke)
            body += text(x1 + 10, y + 19, f"{val}", 13, color, 700)

    # reference 1.73
    xr = px + pw * (1.73 - lo) / (hi - lo)
    body += line(xr, py - 6, xr, py + ph, PURPLE[0], 2, dashed=True)
    body += text(xr + 6, py - 14, "Large ConvNet 1.73", 11, PURPLE[3], 700)

    body += text(750, 770, "普通 SA-LSTM 2.34% 输给 Large ConvNet 1.73%；1.19% 是三层 + linear gain 的复合配置", 13, RED[3], 700, "middle")

    return header(w, h, "DBpedia：同一张表里的“普通方法”和“headline”",
                  "Table 1 的 1.19% 来自三层 SA-LSTM + linear label gain，不是普通 SA-LSTM") + body + footer(
        "论文 Table 1 把此前最好写成 1.74%，Table 7 的 Large ConvNet 是 1.73%，两处差 0.01，属于小口径不一致。",
        855,
    )


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 950
    body = ""

    # left: CIFAR-10
    body += panel(50, 120, 740, 760)
    body += text(420, 165, "CIFAR-10：LM 能跨模态，SA 不能", 20, INK, 700, "middle")
    body += text(420, 195, "按行输入像素；LM 预测下一行，SA 重建图像行", 12, MUTED, 400, "middle")

    px, py, pw, ph = 140, 260, 580, 430
    # axis 0..30
    body += line(px, py + ph, px, py, LINE, 2)
    body += line(px, py + ph, px + pw, py + ph, LINE, 2)
    for i in range(7):
        val = i * 5
        yy = py + ph - ph * val / 30
        body += line(px - 8, yy, px, yy, LINE, 2)
        body += text(px - 14, yy + 4, str(val), 11, MUTED, 400, "end")
        body += line(px, yy, px + pw, yy, GRID, 1)
    body += text(px - 52, py + ph / 2, "测试错误率 %", 12, MUTED, 400, "middle")

    bars = [
        ("1L LSTM", 25.0, GRAY[2], GRAY[0], GRAY[3]),
        ("1L LM", 23.1, TEAL[1], TEAL[0], TEAL[3]),
        ("1L SA", 25.1, RED[1], RED[0], RED[3]),
        ("2L LSTM", 26.0, GRAY[2], GRAY[0], GRAY[3]),
        ("2L LM", 18.0, BLUE[1], BLUE[0], BLUE[3]),
        ("2L SA", 25.1, RED[1], RED[0], RED[3]),
        ("Conv DBN", 21.1, PURPLE[1], PURPLE[0], PURPLE[3]),
    ]
    gw = pw / len(bars)
    bw = 56
    for i, (name, val, fill, stroke, color) in enumerate(bars):
        cx = px + gw * i + gw / 2
        body += bar(cx - bw / 2, py + ph - ph * val / 30, bw, ph * val / 30, fill, stroke)
        body += text(cx, py + ph - ph * val / 30 - 8, f"{val}", 12, color, 700, "middle")
        body += text(cx, py + ph + 26, name, 11, INK, 700, "middle")

    body += text(420, 790, "2L LM-LSTM 18.0% 超过 Conv DBN 21.1%，但远不及 SOTA 卷积网络；SA-LSTM 无增益", 12, MUTED, 400, "middle")

    # right: linear gain
    body += panel(820, 120, 630, 760)
    body += text(1135, 165, "linear label gain：同技巧，三种命运", 20, INK, 700, "middle")
    body += text(1135, 195, "每个时间步加损失；这里对比加之前与加之后", 12, MUTED, 400, "middle")

    rows = [
        ("IMDB（SA）", "7.24%", "9.17%", "变差", RED[0], RED[3]),
        ("DBpedia（LSTM）", "13.64%", "1.32%", "大幅改善", GREEN[0], GREEN[3]),
        ("20 Newsgroups（LSTM）", "18.0%", "71.6%", "灾难", RED[0], RED[3]),
    ]
    top = 260
    for i, (name, before, after, verdict, arrow_color, verdict_color) in enumerate(rows):
        y = top + i * 190
        body += rect(870, y, 530, 150, "#ffffff", GRID, rx=12)
        body += text(900, y + 38, name, 16, INK, 700)
        body += text(900, y + 78, "之前", 12, MUTED, 400)
        body += text(900, y + 115, before, 20, GRAY[3], 700)
        body += line(1030, y + 100, 1100, y + 100, arrow_color, 3, marker="arrow-red" if arrow_color == RED[0] else "arrow-green")
        body += text(1065, y + 88, verdict, 12, verdict_color, 700, "middle")
        body += text(1140, y + 78, "之后", 12, MUTED, 400)
        body += text(1140, y + 115, after, 20, verdict_color, 700)

    body += text(1135, 845, "DBpedia 是字符级长序列，需要早期梯度；20NG 是词级长文档，同样技巧反而破坏训练", 12, MUTED, 400, "middle")

    return header(w, h, "两个边界：跨模态与技巧稳定性",
                  "左：LM 目标可迁移到图像，SA 目标不行；右：linear gain 高度依赖数据集") + body + footer(
        "CIFAR-10 的结果说明“五个 benchmark 都超过此前最好”是过度概括：18.0% 只超过了 Conv DBN，不是 SOTA。",
        920,
    )


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 900
    body = ""

    # bands
    bands = [
        (60, 240, "词向量", GRAY[1], GRAY[2], GRAY[3]),
        (300, 580, "无监督序列预训练", TEAL[1], TEAL[2], TEAL[3]),
        (880, 370, "通用预训练 + 微调", BLUE[1], BLUE[2], BLUE[3]),
        (1250, 190, "规模化与对齐", PURPLE[1], PURPLE[2], PURPLE[3]),
    ]
    for x, ww, label, fill, stroke, color in bands:
        body += rect(x, 140, ww, 70, fill, stroke, rx=10)
        body += text(x + ww / 2, 184, label, 15, color, 700, "middle")

    axis_y = 470
    body += line(80, axis_y, 1440, axis_y, LINE, 3, marker="arrow")

    nodes = [
        (150, "2013", "word2vec", "只预训练第一层", GRAY, True),
        (330, "2014", "seq2seq", "编码器-解码器结构", TEAL, False),
        (480, "2014", "Paragraph\nVectors", "无监督文档向量", TEAL, False),
        (630, "2015", "Skip-Thought", "不微调", TEAL, False),
        (780, "2015", "本文", "预训练 + 全量微调", ORANGE, True),
        (980, "2018", "ULMFiT", "通用域 + 目标域微调", BLUE, False),
        (1150, "2018", "GPT / BERT", "Transformer + 预训练", BLUE, False),
        (1320, "2020+", "GPT-3 / LLM", "规模化与对齐", PURPLE, False),
    ]
    for i, (x, year, name, note, color, highlight) in enumerate(nodes):
        upper = i % 2 == 0
        if upper:
            box_y = 250
            body += line(x, axis_y, x, box_y + 110, LINE, 2, dashed=not highlight)
        else:
            box_y = 540
            body += line(x, axis_y, x, box_y, LINE, 2, dashed=not highlight)
        fill = color[1] if highlight else "#ffffff"
        stroke = color[0]
        body += rect(x - 92, box_y, 184, 110, fill, stroke, rx=12, width=2.4 if highlight else 1.5)
        body += text(x, box_y + 30, year, 13, color[3] if highlight else MUTED, 700, "middle")
        for j, part in enumerate(name.split("\n")):
            body += text(x, box_y + 58 + j * 22, part, 15, INK, 700, "middle")
        body += text(x, box_y + 100, note, 11, BODY, 400, "middle")
        body += dot(x, axis_y, 8, color[0])

    body += text(750, 760, "本文的位置：把“无监督序列预训练 + 全量微调”这条路走通；", 15, BODY, 700, "middle")
    body += text(750, 792, "通用域预训练（ULMFiT / GPT / BERT）和防遗忘的微调策略，是 2018 年才补齐的。", 15, BODY, 700, "middle")

    return header(w, h, "历史位置：从 word2vec、seq2seq 到 ULMFiT、GPT、BERT",
                  "橙色高亮是本文；前三个 band 是预训练信号的演化") + body + footer(
        "ULMFiT 对本文的批评（“需要数百万篇域内文档”）对 RT 的 Amazon 结果成立，对基础结果不完全成立。",
        855,
    )


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-pipeline": fig01,
        "fig02-lm-vs-sa": fig02,
        "fig03-linear-label-gain": fig03,
        "fig04-main-results": fig04_main_results,
        "fig05-stability": fig05_stability,
        "fig06-rt-unlabeled": fig06,
        "fig07-dbpedia-variants": fig07,
        "fig08-boundaries": fig08,
        "fig09-lineage": fig09,
    }
    for name, fn in figures.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
