#!/usr/bin/env python3
"""Generate the ten diagrams for the AWD-LSTM article.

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


def dot(x, y, r, fill, stroke="#ffffff", sw=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


def badge(x, y, n, color):
    return dot(x, y, 13, color, "#ffffff", 2) + text(x, y + 5, str(n), 12, "#ffffff", 700, "middle")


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


def card(x, y, w, h, label, fill, stroke, label_color, values, size=14, label_size=17, lh=24):
    out = rect(x, y, w, h, fill, stroke, rx=12)
    out += text(x + 18, y + 32, label, label_size, label_color, 700)
    out += lines(x + 18, y + 64, values, size, BODY, 400, lh)
    return out


def cell(x, y, w, h, label, fill, stroke, color, size=14):
    out = rect(x, y, w, h, fill, stroke, rx=6)
    out += text(x + w / 2, y + h / 2 + 5, label, size, color, 700, "middle")
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""

    panels = [
        {
            "x": 60, "color": RED, "tag": "a",
            "title": "朴素 dropout",
            "kicker": "每个时间步重新采样 mask",
            "masks": [0, 1, 2],
            "note": "记忆通路被反复打断",
            "detail": ["h_t 的某些维度在每一步随机消失", "LSTM 难以保留长期依赖", "Zaremba 等 2014 已指出这点"],
        },
        {
            "x": 540, "color": GREEN, "tag": "b",
            "title": "variational dropout",
            "kicker": "同一份 mask 跨时间步复用",
            "masks": [0, 0, 0],
            "note": "记忆连续，但仍作用在 h 上",
            "detail": ["mask 在整次前向/反向传播中锁定", "每个样本一份独立 mask", "本文用于非循环 dropout"],
        },
        {
            "x": 1020, "color": BLUE, "tag": "c",
            "title": "weight-dropped LSTM",
            "kicker": "mask 加在循环权重 U 上",
            "masks": [-1, -1, -1],
            "note": "不碰 LSTM 计算图",
            "detail": ["四个门的 U 各采样一份 mask", "同一权重在整个 pass 里保持丢弃", "可直接调用 cuDNN"],
        },
    ]

    # different dropped-unit patterns for panel a
    patterns = [
        [0, 2, 5],
        [1, 3, 4],
        [0, 4, 5],
    ]

    for pi, panel in enumerate(panels):
        x = panel["x"]
        color = panel["color"]
        body += rect(x, 112, 420, 590, "#f8fafc", "#e2e8f0", rx=16)
        body += rect(x + 22, 132, 34, 28, color[0], None, rx=7)
        body += text(x + 39, 152, panel["tag"], 15, "#ffffff", 700, "middle")
        body += text(x + 68, 151, panel["title"], 19, INK, 700)
        body += text(x + 22, 186, panel["kicker"], 12, MUTED, 400)

        # three hidden-state cells
        xs = [x + 30, x + 160, x + 290]
        for i, xx in enumerate(xs):
            body += rect(xx, 225, 100, 78, "#ffffff", color[2], rx=8)
            body += text(xx + 50, 258, f"h_{i}", 15, INK, 700, "middle")
            # six unit dots
            for j in range(6):
                cx = xx + 14 + (j % 3) * 26
                cy = 276 + (j // 3) * 18
                dropped = False
                if panel["masks"][i] >= 0:
                    dropped = j in patterns[panel["masks"][i]]
                body += dot(cx, cy, 4.5, "#cbd5e1" if dropped else color[0], "#ffffff", 1)
            if i < 2:
                body += line(xx + 104, 264, xx + 156, 264, color[0], 2, False, "arrow-" + {RED[0]: "red", GREEN[0]: "green", BLUE[0]: "blue"}[color[0]])

        # recurrent weight status
        if panel["masks"][0] == -1:
            body += rect(x + 60, 340, 300, 78, BLUE[1], BLUE[2], rx=8)
            body += text(x + 78, 370, "U ← U ⊙ M", 15, INK, 700)
            body += text(x + 78, 398, "mask 在整个 pass 内固定", 12, BLUE[3], 700)
            body += line(x + 210, 340, x + 210, 306, BLUE[0], 2, False, "arrow-blue")
        else:
            body += rect(x + 60, 340, 300, 52, color[1], color[2], rx=8)
            body += text(x + 78, 372, "mask 状态：" + ("每步不同" if panel["masks"][0] >= 0 and len(set(panel["masks"])) > 1 else "全程相同"), 13, color[3], 700)

        body += line(x + 22, 440, x + 398, 440, GRID, 1.5)
        body += text(x + 22, 474, panel["note"], 14, color[3], 700)
        body += lines(x + 22, 508, panel["detail"], 12, BODY, 400, 24)

    body += rect(60, 740, 1380, 96, "#fffbeb", "#fcd34d", rx=12)
    body += text(84, 774, "论文的设计约束：正则化要有效，同时不能修改 LSTM 内部实现。", 15, ORANGE[3], 700)
    body += text(84, 806, "只有这样才能直接调用 cuDNN 这类黑盒 LSTM；否则训练 750 个 epoch 的代价会高很多。", 13, BODY)

    note = "注：图中的小黑点表示隐藏单元或连接，灰色表示被丢弃；三个面板是概念示意，不是论文原图。"
    return w, h, "fig01-regularization-problem", header(
        w, h,
        "RNN 正则化的三条路线",
        "朴素 dropout 打断记忆，variational dropout 锁定 mask，weight drop 改在权重上",
    ) + body + footer(note, h - 14)


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 940
    body = ""

    # left stack
    body += rect(60, 112, 660, 730, "#f8fafc", "#e2e8f0", rx=16)
    body += text(88, 150, "AWD-LSTM 的层与正则化位置", 18, INK, 700)

    layers = [
        ("softmax", 170, ORANGE),
        ("LSTM 第 3 层", 285, BLUE),
        ("LSTM 第 2 层", 400, BLUE),
        ("LSTM 第 1 层", 515, BLUE),
        ("embedding", 630, TEAL),
    ]
    for name, y, color in layers:
        body += rect(150, y, 400, 82, color[1], color[2], rx=10)
        body += text(172, y + 34, name, 17, INK, 700)
        body += text(172, y + 60, "400 维" if name == "embedding" else ("30k / 10k 词表" if name == "softmax" else "1150 维"), 12, MUTED, 400)

    for y in (252, 367, 482, 597):
        body += line(350, y, 350, y + 33, INK, 2, False, "arrow-ink")

    # right cards
    cards = [
        ("1  嵌入侧", TEAL, [
            "词向量 dropout 0.4",
            "embedding dropout 0.1（整词消失）",
            "WT2 输入 dropout 调到 0.65",
        ], 112),
        ("2  循环侧", BLUE, [
            "四个门的 U 各做 DropConnect",
            "weight drop 概率 0.5",
            "mask 在整个 pass 内固定",
        ], 300),
        ("3  层间", PURPLE, [
            "层与层之间 dropout 0.3",
            "使用 variational dropout",
            "每个样本一份独立 mask",
        ], 488),
        ("4  输出侧", ORANGE, [
            "最终 LSTM 层输出 dropout 0.4",
            "只作用于最后一层输出",
            "不改变 LSTM 内部计算",
        ], 676),
    ]
    for label, color, vals, y in cards:
        body += card(780, y, 320, 165, label, color[1], color[2], color[3], vals, 12, 16, 24)

    cards2 = [
        ("5  损失侧", GREEN, [
            "AR = α · L2(m ⊙ h_t)，α = 2",
            "TAR = β · L2(h_t - h_{t+1})，β = 1",
            "只加在最后一层输出上",
        ], 112),
        ("6  参数侧", GRAY, [
            "嵌入与 softmax 权重共享",
            "嵌入 400 维，隐藏 1150 维",
            "PTB 24M / WT2 33M 参数",
        ], 300),
    ]
    for label, color, vals, y in cards2:
        body += card(1140, y, 300, 165, label, color[1], color[2], color[3], vals, 12, 16, 24)

    body += badge(700, 190, 5, GREEN[0])
    body += badge(700, 300, 4, ORANGE[0])
    body += badge(700, 410, 3, PURPLE[0])
    body += badge(700, 555, 2, BLUE[0])
    body += badge(700, 671, 1, TEAL[0])
    body += badge(700, 745, 6, GRAY[0])

    body += rect(1140, 500, 300, 150, "#f8fafc", "#e2e8f0", rx=12)
    body += text(1160, 534, "为什么能配 cuDNN", 15, INK, 700)
    body += lines(1160, 564, [
        "mask 在调用 LSTM 之前乘到 U 上",
        "前向/反向仍是标准 LSTM",
        "不需要自定义 cell 或改内核",
    ], 12, BODY, 400, 24)

    body += rect(60, 866, 1380, 46, "#eff6ff", "#bfdbfe", rx=8)
    body += text(84, 895, "一句话：正则化分布在嵌入、层间、循环权重、输出和损失上；每一处都在 LSTM 外面完成。", 13, BLUE[3], 700)

    note = "注：编号与右侧说明一一对应；dropout 数值来自论文 §5，示意图不表示张量形状。"
    return w, h, "fig02-regularization-stack", header(
        w, h,
        "AWD-LSTM 的正则化栈",
        "不是单点技巧，而是六层结构共同作用",
    ) + body + footer(note, h - 6)


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 900
    body = ""

    body += rect(60, 112, 760, 700, "#f8fafc", "#e2e8f0", rx=16)
    body += text(88, 150, "四个门的 U 矩阵，各有一份 DropConnect mask", 18, INK, 700)

    gates = [("U_i", 110, 210), ("U_f", 450, 210), ("U_o", 110, 470), ("U_c", 450, 470)]
    # deterministic mask positions
    dropped = {
        "U_i": {(0, 1), (1, 3), (2, 0), (3, 4), (4, 2)},
        "U_f": {(0, 2), (1, 0), (2, 4), (3, 1), (4, 3)},
        "U_o": {(0, 0), (1, 2), (2, 3), (3, 1), (4, 4)},
        "U_c": {(0, 3), (1, 1), (2, 2), (3, 4), (4, 0)},
    }
    for name, x, y in gates:
        body += text(x, y - 14, name, 16, INK, 700)
        for r in range(4):
            for c in range(5):
                cx = x + c * 52
                cy = y + r * 52
                is_drop = (r, c) in dropped[name]
                body += rect(cx, cy, 46, 46, RED[1] if is_drop else "#ffffff", RED[2] if is_drop else "#cbd5e1", rx=5)
                if is_drop:
                    body += line(cx + 12, cy + 12, cx + 34, cy + 34, RED[0], 2)
                    body += line(cx + 34, cy + 12, cx + 12, cy + 34, RED[0], 2)

    body += text(110, 690, "红叉 = 本次 pass 被丢弃的连接；同一份 mask 在反向传播中保持不变。", 12, MUTED, 400)

    # right panel
    body += rect(860, 112, 580, 700, "#ffffff", "#cbd5e1", rx=16)
    body += text(888, 150, "时间维度：mask 不重采样", 18, INK, 700)

    xs = [900, 1040, 1180, 1320]
    for i, x in enumerate(xs):
        body += rect(x, 205, 80, 64, BLUE[1], BLUE[2], rx=8)
        body += text(x + 40, 244, f"h_{i}", 14, INK, 700, "middle")
        if i < 3:
            body += line(x + 84, 237, x + 136, 237, BLUE[0], 2, False, "arrow-blue")
        # same mask indicator
        body += rect(x, 286, 80, 20, GREEN[1], GREEN[2], rx=4)
        body += text(x + 40, 301, "mask M", 10, GREEN[3], 700, "middle")

    body += text(900, 348, "同一份 M 覆盖 h_0 … h_3 的所有循环连接。", 12, BODY)

    body += line(888, 380, 1412, 380, GRID, 1.5)
    body += text(888, 414, "和 variational dropout 的区别", 15, INK, 700)
    body += lines(888, 448, [
        "variational dropout：丢弃 h_{t-1} 的维度",
        "weight drop：丢弃 U 的权重连接",
        "两者都锁定 mask，但作用对象不同",
        "weight drop 不需要改 LSTM 内部实现",
    ], 12, BODY, 400, 26)

    body += rect(888, 570, 512, 110, BLUE[1], BLUE[2], rx=10)
    body += text(908, 602, "为什么有效", 13, BLUE[3], 700)
    body += text(908, 632, "U 在多个时间步被重复使用；固定 mask 让", 12, BODY)
    body += text(908, 656, "被丢弃的连接在整个 pass 里始终不参与。", 12, BODY)

    body += rect(888, 700, 512, 84, "#fffbeb", "#fcd34d", rx=10)
    body += text(908, 732, "论文设置：weight drop 概率 0.5。", 13, ORANGE[3], 700)
    body += text(908, 760, "DropConnect 也可以用在 W 上，但本文只对 U 做。", 11, BODY)

    body += rect(60, 840, 1380, 40, "#f8fafc", "#e2e8f0", rx=8)
    body += text(84, 866, "一句话：把正则化从“随机丢激活”换成“随机丢循环权重”，就能在不改 LSTM 的前提下抑制过拟合。", 13, BODY)

    note = "注：矩阵中的红叉位置为示意；论文没有公布具体的 mask 图案。"
    return w, h, "fig03-weight-drop", header(
        w, h,
        "Weight-dropped LSTM",
        "在四个门的 U 上做 DropConnect，mask 跨时间步固定",
    ) + body + footer(note, h - 6)


# ---------------------------------------------------------------- fig 4
def fig04():
    w, h = 1500, 900
    body = ""

    # chart
    body += rect(60, 112, 820, 700, "#f8fafc", "#e2e8f0", rx=16)
    body += text(88, 150, "验证指标不再刷新最好值时，触发平均", 18, INK, 700)

    x0, y0, x1, y1 = 150, 720, 820, 220
    body += line(x0, y1, x0, y0, LINE, 2)
    body += line(x0, y0, x1, y0, LINE, 2)
    body += text((x0 + x1) / 2, y0 + 56, "训练迭代（按 epoch 计）", 12, MUTED, 400, "middle")
    body += text(x0 - 46, (y0 + y1) / 2, "验证困惑度", 12, MUTED, 400, "middle")

    def cy(v):
        return y0 - (y0 - y1) * (v - 60) / 40

    trigger_x = x0 + (x1 - x0) * 0.62
    body += rect(trigger_x, y1, x1 - trigger_x, y0 - y1, "#f0fdf4", None, rx=0)

    pts = [(0, 96), (0.08, 88), (0.16, 82), (0.25, 78), (0.35, 75), (0.45, 72.5), (0.55, 70.8), (0.65, 69.6), (0.75, 69.0), (0.85, 68.7), (1.0, 68.6)]
    xy = [(x0 + (x1 - x0) * t, cy(v)) for t, v in pts]
    body += polyline(xy, BLUE[0], 3)
    body += line(trigger_x, y1, trigger_x, y0, GREEN[0], 2, True)
    body += text(trigger_x + 12, y1 + 20, "T：连续 5 个周期未改善", 12, GREEN[3], 700)
    body += text((trigger_x + x1) / 2, y0 - 18, "平均区间", 12, GREEN[3], 700, "middle")

    # plateau markers
    for i, t in enumerate([0.62, 0.72, 0.82, 0.92]):
        xx = x0 + (x1 - x0) * t
        body += dot(xx, cy(69.0), 4, GREEN[0])
        body += text(xx, y0 + 24, f"t{i + 1}", 10, MUTED, 400, "middle")

    body += text(x0 + 8, y0 + 24, "t0", 10, MUTED, 400, "middle")

    # algorithm cards
    steps = [
        ("每次 L 步看验证集", "L = 一个 epoch 的迭代数"),
        ("连续 n 个周期不改善", "n = 5；不是一恶化就触发"),
        ("把当前步设为平均起点 T", "触发不可逆，所以准则保守"),
        ("返回 T 到当前步的参数平均", "训练继续，学习率恒定"),
    ]
    for i, (head, sub) in enumerate(steps):
        y = 150 + i * 130
        body += rect(920, y, 520, 100, "#ffffff", "#cbd5e1", rx=10)
        body += badge(950, y + 34, i + 1, GREEN[0])
        body += text(978, y + 40, head, 14, INK, 700)
        body += text(978, y + 70, sub, 12, MUTED, 400)

    body += rect(920, 690, 520, 110, "#f8fafc", "#e2e8f0", rx=10)
    body += text(940, 722, "训练结束后再做一次 fine-tuning", 13, INK, 700)
    body += text(940, 752, "ASGD，T = 0，以终点热启动；重复多次收益很小。", 11, BODY)
    body += text(940, 778, "消融里它只值 0.2–1.5 个点。", 11, MUTED, 400)

    body += rect(60, 840, 1380, 40, "#f8fafc", "#e2e8f0", rx=8)
    body += text(84, 866, "一句话：NT-ASGD 把“平均从哪开始”从人工调参变成一个保守的在线判断。", 13, BODY)

    note = "注：曲线为论文 §3 与表 4 的文字描述示意，不是逐点读数；触发位置做了夸大以便观察。"
    return w, h, "fig04-nt-asgd", header(
        w, h,
        "NT-ASGD：什么时候开始平均",
        "验证指标连续 n 个周期不改善，才把当前步设为平均起点",
    ) + body + footer(note, h - 6)


# ---------------------------------------------------------------- fig 5
def fig05():
    w, h = 1500, 900
    body = ""

    def draw_grid(x, y, rows, starts, lengths, title, subtitle):
        out = ""
        out += text(x, y - 42, title, 18, INK, 700)
        out += text(x, y - 16, subtitle, 12, MUTED, 400)
        cw, ch = 52, 34
        for r in range(rows):
            for c in range(10):
                cx = x + c * cw
                cy = y + r * ch
                covered = starts[r] <= c < starts[r] + lengths[r]
                out += rect(cx, cy, cw - 4, ch - 4, BLUE[1] if covered else "#f8fafc", BLUE[2] if covered else "#e2e8f0", rx=4)
        # overlay window brackets
        for r in range(rows):
            sx = x + starts[r] * cw
            sw = lengths[r] * cw - 4
            out += rect(sx, y + r * ch, sw, ch - 4, "none", ORANGE[0], rx=4, width=2)
        return out

    # fixed windows: each row is one chunk of 10, coverage ramp
    out = ""
    out += text(88, 150, "固定长度 10：每个块单独反传", 18, INK, 700)
    out += text(88, 176, "位置越靠近块尾，能收到的未来窗口越完整", 12, MUTED, 400)
    cw, ch = 52, 40
    for r in range(4):
        for c in range(10):
            cx = 100 + c * cw
            cy = 220 + r * ch
            # position 9 gets full, 0 gets none
            alpha = c / 9
            color = f"rgba(37,99,235,{0.10 + 0.75 * alpha:.2f})"
            out += rect(cx, cy, cw - 4, ch - 4, color, "#bfdbfe", rx=4)
        out += text(88, 220 + r * ch + 26, f"块 {r + 1}", 11, MUTED, 400, "end")
    out += text(100, 220 + 4 * ch + 34, "深色 = 窗口更完整；浅色 = 只能收到部分反传", 12, MUTED, 400)

    # variable windows
    starts = [0, 3, 1, 4]
    lengths = [10, 7, 9, 6]
    out += text(800, 150, "变长 BPTT：窗口错开，覆盖更均匀", 18, INK, 700)
    out += text(800, 176, "基准 70 或 35，再按 N(seq, 5) 抖动", 12, MUTED, 400)
    for r in range(4):
        for c in range(10):
            cx = 810 + c * cw
            cy = 220 + r * ch
            covered = starts[r] <= c < starts[r] + lengths[r]
            out += rect(cx, cy, cw - 4, ch - 4, BLUE[1] if covered else "#f8fafc", BLUE[2] if covered else "#e2e8f0", rx=4)
        sx = 810 + starts[r] * cw
        sw = lengths[r] * cw - 4
        out += rect(sx, 220 + r * ch, sw, ch - 4, "none", ORANGE[0], rx=4, width=2)

    out += text(810, 220 + 4 * ch + 34, "不同起点 + 不同长度，避免总在固定边界截断", 12, MUTED, 400)

    # bottom bands
    out += rect(60, 520, 1380, 90, "#f8fafc", "#e2e8f0", rx=10)
    out += text(84, 552, "采样规则", 13, INK, 700)
    out += text(84, 582, "以 0.95 概率取 N(70, 5)，以 0.05 概率取 N(35, 5)；平均长度仍在基准附近，计算成本可控。", 12, BODY)

    out += rect(60, 630, 1380, 90, "#fffbeb", "#fcd34d", rx=10)
    out += text(84, 662, "别忘了缩放学习率", 13, ORANGE[3], 700)
    out += text(84, 692, "按“实际长度 / 基准长度”线性缩放；否则固定学习率会偏袒短序列，长序列更新不足。", 12, BODY)

    out += rect(60, 740, 1380, 46, "#eff6ff", "#bfdbfe", rx=8)
    out += text(84, 770, "消融代价：PTB 验证困惑度只差 1.3，WT2 只差 0.7——收益不大，但几乎不增加成本。", 13, BLUE[3], 700)

    note = "注：网格为 40 个位置的示意，不代表真实序列长度；深色仅表示窗口完整度。"
    return w, h, "fig05-variable-bptt", header(
        w, h,
        "变长 BPTT：让每个 token 都有机会被反传",
        "固定切块会浪费边界位置；随机长度把窗口错开",
    ) + out + footer(note, h - 14)


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 900
    body = ""

    cols = [
        ("模型", TEAL, [
            "3 层 LSTM",
            "1150 个隐藏单元",
            "400 维嵌入",
            "PTB 24M / WT2 33M",
            "嵌入与 softmax 权重共享",
        ]),
        ("优化", ORANGE, [
            "NT-ASGD",
            "750 个 epoch",
            "学习率恒定为 30",
            "batch 40（PTB）/ 80（WT2）",
            "梯度裁剪最大范数 0.25",
        ]),
        ("正则化", BLUE, [
            "词向量 dropout 0.4",
            "层间 dropout 0.3",
            "最终层 dropout 0.4",
            "嵌入 dropout 0.1",
            "weight drop 0.5",
            "WT2 输入 dropout 0.65",
        ]),
    ]

    for i, (title, color, items) in enumerate(cols):
        x = 60 + i * 480
        body += rect(x, 112, 440, 590, color[1], color[2], rx=16)
        body += text(x + 24, 154, title, 21, color[3], 700)
        for j, item in enumerate(items):
            yy = 210 + j * 62
            body += dot(x + 32, yy - 5, 5, color[0])
            body += text(x + 50, yy, item, 14, BODY)

    body += rect(60, 730, 900, 120, "#f8fafc", "#e2e8f0", rx=12)
    body += text(84, 764, "BPTT 采样", 15, INK, 700)
    body += text(84, 796, "N(70, 5) 概率 0.95；N(35, 5) 概率 0.05", 13, BODY)
    body += text(84, 824, "按实际长度 / 基准长度缩放学习率", 12, MUTED, 400)

    body += rect(980, 730, 460, 120, "#fffbeb", "#fcd34d", rx=12)
    body += text(1004, 764, "超参数的来历", 15, ORANGE[3], 700)
    body += text(1004, 796, "trial and error，不是系统搜索；", 12, BODY)
    body += text(1004, 824, "论文预期细粒度搜索还能再涨。", 12, BODY)

    note = "注：配方来自论文 §5；PTB 与 WT2 共享几乎全部超参数，只有 batch size、输入 dropout 等少数项不同。"
    return w, h, "fig06-training-recipe", header(
        w, h,
        "AWD-LSTM 的训练配方",
        "模型、优化器、正则化三块共同决定最终困惑度",
    ) + body + footer(note, h - 14)


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 940
    body = ""

    def panel(x, title, subtitle, rows, maxv):
        out = ""
        out += rect(x, 112, 680, 720, "#f8fafc", "#e2e8f0", rx=16)
        out += text(x + 26, 152, title, 19, INK, 700)
        out += text(x + 26, 178, subtitle, 12, MUTED, 400)
        bx, bw = x + 250, 380
        top = 220
        rh = 68
        for i, (label, value, color, strong) in enumerate(rows):
            yy = top + i * rh
            bar_w = bw * value / maxv
            out += text(bx - 14, yy + 24, label, 12, INK if strong else BODY, 700 if strong else 400, "end")
            out += rect(bx, yy + 6, bar_w, 28, color[0], None, rx=5)
            out += text(bx + bar_w + 10, yy + 26, f"{value:.1f}", 12, color[3], 700)
        out += text(bx - 14, top + len(rows) * rh + 24, "困惑度（越低越好）", 11, MUTED, 400, "end")
        return out

    ptb_rows = [
        ("Zaremba (66M)", 78.4, GRAY, False),
        ("Gal (66M)", 75.2, GRAY, False),
        ("RHN (23M)", 65.4, GRAY, False),
        ("NAS (54M)", 62.4, GRAY, False),
        ("Melis (24M)", 58.3, GRAY, False),
        ("AWD-LSTM (24M)", 57.3, BLUE, True),
        ("+ cache", 52.8, TEAL, True),
    ]
    wt2_rows = [
        ("Inan (28M)", 87.7, GRAY, False),
        ("Grave + cache", 68.9, GRAY, False),
        ("Melis 1 层 (24M)", 65.9, GRAY, False),
        ("AWD-LSTM (33M)", 65.8, BLUE, True),
        ("+ cache", 52.0, TEAL, True),
    ]
    body += panel(60, "Penn Treebank", "AWD-LSTM 领先前作 1.0 个点；加缓存再降 4.5", ptb_rows, 90)
    body += panel(760, "WikiText-2", "AWD-LSTM 只领先 0.1 个点；加缓存降 13.8", wt2_rows, 100)

    body += rect(60, 860, 1380, 46, "#fffbeb", "#fcd34d", rx=8)
    body += text(84, 889, "注意：52.8 / 52.0 带“+ cache”，不是 AWD-LSTM 单模型；WT2 的 0.1 优势没有误差棒。", 13, ORANGE[3], 700)

    note = "注：数值来自论文表 1、表 2；只选关键对比行，不是完整榜单。"
    return w, h, "fig07-main-results", header(
        w, h,
        "主结果：57.3 与 65.8",
        "PTB 的 1.0 个点相对清楚；WT2 的 0.1 个点非常薄",
    ) + body + footer(note, h - 8)


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 900
    body = ""
    import math

    # left flow
    body += rect(60, 112, 880, 700, "#f8fafc", "#e2e8f0", rx=16)
    body += text(88, 152, "缓存怎么和语言模型混合", 19, INK, 700)

    body += rect(100, 210, 260, 100, BLUE[1], BLUE[2], rx=10)
    body += text(120, 246, "语言模型", 16, BLUE[3], 700)
    body += text(120, 276, "p_lm(next | context)", 12, BODY)

    body += rect(100, 400, 260, 100, ORANGE[1], ORANGE[2], rx=10)
    body += text(120, 436, "神经缓存", 16, ORANGE[3], 700)
    body += text(120, 466, "p_cache(next | recent)", 12, BODY)

    body += rect(460, 300, 220, 110, PURPLE[1], PURPLE[2], rx=10)
    body += text(480, 338, "凸组合", 16, PURPLE[3], 700)
    body += text(480, 370, "λ · cache + (1-λ) · lm", 12, BODY)

    body += rect(760, 300, 150, 110, TEAL[1], TEAL[2], rx=10)
    body += text(780, 338, "p_final", 16, TEAL[3], 700)
    body += text(780, 370, "下一词", 12, BODY)

    body += line(364, 260, 456, 330, PURPLE[0], 2, False, "arrow-purple")
    body += line(364, 450, 456, 390, PURPLE[0], 2, False, "arrow-purple")
    body += line(684, 355, 754, 355, TEAL[0], 2, False, "arrow-teal")

    body += text(100, 556, "缓存不训练；三个超参数在验证集上调一次：", 13, INK, 700)
    body += text(100, 586, "窗口大小、组合系数 λ、缓存分布平坦度。", 12, BODY)
    body += text(100, 620, "PTB：(2000, 0.1, 1.0)    WT2：(3785, 0.1279, 0.662)", 12, MUTED, 400)

    body += rect(100, 670, 810, 100, "#ffffff", "#cbd5e1", rx=10)
    body += text(120, 702, "为什么收益比 Grave 等 2016 小？", 13, INK, 700)
    body += text(120, 732, "本文用了 weight tying，输入/输出已经共享词信息；缓存能补的部分变少了。", 12, BODY)

    # right panel: word deltas
    body += rect(980, 112, 460, 700, "#ffffff", "#cbd5e1", rx=16)
    body += text(1008, 152, "逐词损失差（累计）", 18, INK, 700)
    body += text(1008, 178, "正值 = 缓存有帮助；负值 = 缓存帮倒忙", 11, MUTED, 400)

    rows = [
        ("<unk>", 5047.34, 11540),
        ("Meridian", 1057.78, 161),
        ("Churchill", 849.43, 137),
        ("the", -209.97, 12481),
        (",", -687.49, 9857),
        (".", -696.45, 7632),
    ]
    bx = 1100
    max_w = 250
    top = 220
    for i, (word, val, cnt) in enumerate(rows):
        yy = top + i * 70
        body += text(1008, yy + 22, word, 12, INK, 700)
        body += text(1008, yy + 42, f"{cnt} 次", 10, MUTED, 400)
        length = max_w * math.sqrt(abs(val) / 5200)
        if val >= 0:
            body += rect(bx, yy + 8, length, 24, GREEN[0], None, rx=4)
            body += text(bx + length + 8, yy + 26, f"+{val:.0f}", 11, GREEN[3], 700)
        else:
            body += rect(bx + max_w - length, yy + 8, length, 24, RED[0], None, rx=4)
            body += text(bx + max_w - length - 8, yy + 26, f"{val:.0f}", 11, RED[3], 700, "end")

    body += text(1008, 660, "条形长度按 √|Δ| 压缩；", 10, MUTED, 400)
    body += text(1008, 680, "标注数值是论文表 3 的累计 Δ loss。", 10, MUTED, 400)
    body += text(1008, 714, "缓存对 <unk> 和稀有实体词帮助大，", 11, BODY)
    body += text(1008, 736, "对高频虚词和标点是负贡献。", 11, BODY)

    body += rect(60, 840, 1380, 40, "#f8fafc", "#e2e8f0", rx=8)
    body += text(84, 866, "一句话：缓存补的是“最近见过的具体词”，不是通用语言能力；它的收益有明确的语言学结构。", 13, BODY)

    note = "注：逐词数据来自论文表 3；论文用的是损失差求和，不是平均，因此低频词的累计值不能直接和高频词比较。"
    return w, h, "fig08-neural-cache", header(
        w, h,
        "神经缓存：52.8 和 52.0 的来源",
        "免训练、只调三个超参数；对 <unk> 和稀有词帮助最大",
    ) + body + footer(note, h - 6)


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 900
    body = ""

    rows = [
        ("weight-dropping", 11.1, 9.8),
        ("full sized embedding", 8.0, 5.1),
        ("NT-ASGD", 6.3, 4.7),
        ("embedding dropout", 5.1, 2.5),
        ("weight decay", 3.7, 3.3),
        ("AR/TAR", 2.7, 4.6),
        ("variable sequence lengths", 1.3, 0.7),
        ("fine-tuning", 0.7, 0.5),
    ]

    body += text(60, 150, "去掉一个组件后，验证困惑度涨多少", 18, INK, 700)
    body += line(300, 180, 1400, 180, GRID, 1.5)

    # legend
    body += rect(300, 198, 14, 14, BLUE[0], None, rx=3)
    body += text(322, 210, "PTB 验证", 12, BODY)
    body += rect(430, 198, 14, 14, TEAL[0], None, rx=3)
    body += text(452, 210, "WT2 验证", 12, BODY)

    y0 = 250
    rh = 66
    scale = 980 / 12.0
    for i, (label, ptb, wt2) in enumerate(rows):
        yy = y0 + i * rh
        body += text(280, yy + 18, label, 12, INK, 600, "end")
        body += rect(300, yy - 4, ptb * scale, 22, BLUE[0], None, rx=4)
        body += text(300 + ptb * scale + 8, yy + 13, f"+{ptb:.1f}", 11, BLUE[3], 700)
        body += rect(300, yy + 24, wt2 * scale, 22, TEAL[0], None, rx=4)
        body += text(300 + wt2 * scale + 8, yy + 41, f"+{wt2:.1f}", 11, TEAL[3], 700)

    # axis ticks
    for v in (0, 3, 6, 9, 12):
        xx = 300 + v * scale
        body += line(xx, 180, xx, y0 + len(rows) * rh - 10, GRID, 1)
        body += text(xx, y0 + len(rows) * rh + 16, str(v), 10, MUTED, 400, "middle")

    body += rect(60, 820, 1380, 46, "#fffbeb", "#fcd34d", rx=8)
    body += text(84, 849, "注意：每次只去掉一个组件；组件之间可能有替代关系，涨幅不能直接相加。", 12, ORANGE[3], 700)

    note = "注：数值由论文表 4 的“去掉该组件”结果减去完整模型结果得到，单位是验证困惑度。"
    return w, h, "fig09-ablations", header(
        w, h,
        "消融：每个组件的边际贡献",
        "weight drop 是绝对主角；变长 BPTT 和 fine-tuning 最小",
    ) + body + footer(note, h - 8)


# ---------------------------------------------------------------- fig 10
def fig10():
    w, h = 1500, 840
    body = ""

    body += line(100, 430, 1400, 430, "#cbd5e1", 3)

    nodes = [
        (150, "2014", "Zaremba 等", "RNN 正则化"),
        (380, "2016", "Gal & Ghahramani", "variational dropout"),
        (610, "2016", "Grave 等 / Inan 等", "cache / weight tying"),
        (840, "2017", "Merity 等 / Melis 等", "AR-TAR / 调参研究"),
        (1070, "2017", "AWD-LSTM", "PTB 57.3 / WT2 65.8"),
        (1300, "2018–19", "ULMFiT → Transformer-XL", "微调 → 接管 SOTA"),
    ]

    for i, (x, year, name, sub) in enumerate(nodes):
        body += line(x, 430, x, 400, "#94a3b8", 2)
        body += dot(x, 430, 9, BLUE[0] if name != "AWD-LSTM" else ORANGE[0])
        body += text(x, 380, year, 12, MUTED, 700, "middle")
        up = i % 2 == 0
        by = 250 if up else 500
        bw = 210
        fill = "#fffbeb" if name == "AWD-LSTM" else "#ffffff"
        stroke = ORANGE[2] if name == "AWD-LSTM" else "#cbd5e1"
        body += rect(x - bw / 2, by, bw, 110, fill, stroke, rx=10)
        body += text(x, by + 30, name, 13, INK, 700, "middle")
        body += text(x, by + 56, sub, 11, BODY, 400, "middle")
        if up:
            body += line(x, by + 110, x, 418, "#cbd5e1", 1.5, True)
        else:
            body += line(x, by, x, 442, "#cbd5e1", 1.5, True)

    # influence arrows
    body += line(1175, 555, 1193, 555, ORANGE[0], 2, False, "arrow-orange")
    body += text(1184, 535, "基座", 10, ORANGE[3], 700, "middle")

    body += rect(60, 690, 1380, 100, "#f8fafc", "#e2e8f0", rx=12)
    body += text(84, 724, "留下来的不是某个数字，而是一套正则化清单：", 14, INK, 700)
    body += text(84, 754, "weight drop、锁定 dropout、embedded dropout、weight tying、AR/TAR、变长 BPTT，以及“先调好手头模型”的方法论。", 12, BODY)

    note = "注：时间线按论文参考文献与后续工作整理，箭头表示思想或模型上的影响，不是引用关系图。"
    return w, h, "fig10-lineage", header(
        w, h,
        "AWD-LSTM 的历史位置",
        "站在 RNN 正则化研究的交汇处，向下影响 ULMFiT，向上被 Transformer 接管",
    ) + body + footer(note, h - 12)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = [
        fig01, fig02, fig03, fig04, fig05,
        fig06, fig07, fig08, fig09, fig10,
    ]
    for build in figures:
        width, height, name, svg = build()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"{path.name}: {width}x{height}")


if __name__ == "__main__":
    main()
