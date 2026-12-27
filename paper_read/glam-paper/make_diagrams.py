#!/usr/bin/env python3
"""Generate the eight diagrams for the GLaM article.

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
MONO = "'SFMono-Regular',Consolas,Menlo,monospace"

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start",
         family=FONT):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-family="{family}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{esc(value)}</text>'
    )


def mono(x, y, value, size=9.5, color=BODY, weight=400, anchor="start"):
    return text(x, y, value, size, color, weight, anchor, MONO)


def rect(x, y, w, h, fill, stroke=None, rx=8, width=1.2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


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
        ("arrow-gray", GRAY[0]),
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
    {text(width / 2, 38, title, 23, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, label, color, size=9, h=22):
    return (
        rect(x, y, w, h, color[1], color[2], 5)
        + text(x + w / 2, y + h / 2 + size * 0.35, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01_dense_vs_sparse():
    w, h = 750, 540
    p = [header(w, h, "同一笔预算，两种花法",
                "稠密模型把所有参数都算一遍；GLaM 只把 top-2 专家算一遍")]

    # dense panel
    p.append(rect(20, 92, 340, 370, "#f8fafc", GRAY[2], 12))
    p.append(text(190, 118, "稠密模型（GPT-3）", 11, GRAY[3], 700, "middle"))
    p.append(text(190, 166, "175B", 30, BLUE[0], 700, "middle"))
    p.append(text(190, 190, "所有参数都参与计算", 9.5, MUTED, 400, "middle"))
    p.append(text(190, 212, "350 GFLOPs / token", 9.5, BLUE[3], 600, "middle"))
    for row in range(6):
        for col in range(6):
            x = 98 + col * 32
            y = 248 + row * 26
            p.append(rect(x, y, 24, 20, BLUE[2], BLUE[0], 4, 1))
    p.append(text(190, 432, "总参数 = 每 token 激活参数", 10, BLUE[3], 600, "middle"))

    # sparse panel
    p.append(rect(390, 92, 340, 370, "#fffdf5", ORANGE[2], 12))
    p.append(text(560, 118, "GLaM 64B/64E", 11, ORANGE[3], 700, "middle"))
    p.append(text(560, 166, "1.2T", 30, ORANGE[0], 700, "middle"))
    p.append(text(560, 190, "总参数 ≈ 7× GPT-3", 9.5, MUTED, 400, "middle"))
    p.append(text(560, 212, "96.6B 激活 / 180 GFLOPs", 9.5, ORANGE[3], 600, "middle"))
    active = {17, 46}
    idx = 0
    for row in range(8):
        for col in range(8):
            x = 471 + col * 23
            y = 246 + row * 19
            fill = ORANGE[0] if idx in active else "#ffffff"
            stroke = ORANGE[0] if idx in active else GRAY[2]
            p.append(rect(x, y, 18, 16, fill, stroke, 3, 1))
            idx += 1
    p.append(text(560, 432, "64 个专家里只算 2 个", 10, ORANGE[3], 600, "middle"))

    # bottom strip
    p.append(rect(20, 478, 710, 30, BLUE[1], BLUE[2], 8))
    p.append(text(375, 498, "总参数 175B → 1.2T；每 token 激活 175B → 96.6B；推理 350G → 180G FLOPs",
                  10, BLUE[3], 600, "middle"))
    p.append(footer("容量涨了约 7 倍，每 token 计算反而约减半；代价是显存和通信仍按 1.2T 走", 528))
    return "".join(p)


def fig02_architecture():
    w, h = 750, 640
    p = [header(w, h, "GLaM：每隔一层，把 FFN 换成 64 个专家",
                "decoder-only 堆叠；每个 token 在每个 MoE 层只走 top-2")]

    # left stack
    p.append(rect(20, 92, 300, 490, "#f8fafc", GRAY[2], 12))
    p.append(text(170, 118, "64 层 decoder 堆叠", 11, GRAY[3], 700, "middle"))
    boxes = [
        (140, 34, "输出 / Softmax", BLUE),
        (195, 46, "Transformer 层", TEAL),
        (262, 62, "MoE 层", ORANGE),
        (345, 46, "Transformer 层", TEAL),
        (412, 62, "MoE 层", ORANGE),
        (495, 34, "Embedding", BLUE),
    ]
    for y, hh, label, color in boxes:
        p.append(rect(60, y, 220, hh, color[1], color[2], 8))
        main_y = y + 24 if hh == 62 else y + hh / 2 + 4
        p.append(text(170, main_y, label, 10, color[3], 700, "middle"))
    # sub labels
    p.append(text(170, 235, "Attention + FFN（GLU + GELU）", 7.5, MUTED, 400, "middle"))
    p.append(text(170, 307, "Attention + Gate + 64 专家（top-2）", 7.5, MUTED, 400, "middle"))
    p.append(text(170, 457, "Attention + Gate + 64 专家（top-2）", 7.5, MUTED, 400, "middle"))
    # arrows upward
    for y1, y2 in ((174, 193), (241, 260), (324, 343), (391, 410), (474, 493)):
        p.append(line(170, y1, 170, y2, GRAY[0], 1.5, marker="arrow-gray"))
    # bracket
    p.append(line(40, 195, 40, 474, ORANGE[0], 1.6))
    p.append(line(40, 195, 55, 195, ORANGE[0], 1.6))
    p.append(line(40, 474, 55, 474, ORANGE[0], 1.6))
    p.append(text(34, 330, "×32", 11, ORANGE[3], 700, "middle"))
    p.append(text(34, 348, "交替", 8, MUTED, 400, "middle"))
    p.append(text(170, 558, "非 MoE 层用 GLU + GELU；位置编码用逐层相对偏置", 8, MUTED, 400, "middle"))

    # right zoom
    p.append(rect(340, 92, 390, 490, "#fffdf5", ORANGE[2], 12))
    p.append(text(535, 118, "一个 MoE 层的内部", 11, ORANGE[3], 700, "middle"))
    p.append(rect(380, 140, 110, 34, BLUE[1], BLUE[2], 7))
    p.append(text(435, 162, "token x", 9, BLUE[3], 700, "middle"))
    p.append(line(435, 174, 435, 196, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(rect(365, 198, 140, 38, TEAL[1], TEAL[2], 7))
    p.append(text(435, 214, "门控 Softmax(xWg)", 8.5, TEAL[3], 700, "middle"))
    p.append(text(435, 228, "64 个权重", 7.5, MUTED, 400, "middle"))
    p.append(line(435, 236, 435, 256, GRAY[0], 1.4, marker="arrow-gray"))

    # expert grid 8x8
    p.append(text(535, 250, "64 个专家：只点亮 top-2", 8.5, ORANGE[3], 600, "middle"))
    active = {17, 46}
    idx = 0
    for row in range(8):
        for col in range(8):
            x = 470 + col * 23
            y = 262 + row * 19
            fill = ORANGE[0] if idx in active else "#ffffff"
            stroke = ORANGE[0] if idx in active else GRAY[2]
            p.append(rect(x, y, 18, 16, fill, stroke, 3, 1))
            idx += 1
    p.append(line(470 + 1 * 23 + 9, 262 + 2 * 19 + 16, 440, 430, ORANGE[0], 1.3,
                  dashed=True, marker="arrow-orange"))
    p.append(line(470 + 6 * 23 + 9, 262 + 5 * 19 + 16, 500, 430, ORANGE[0], 1.3,
                  dashed=True, marker="arrow-orange"))
    p.append(rect(365, 436, 140, 38, BLUE[1], BLUE[2], 7))
    p.append(text(435, 452, "y = Σ g_i · Expert_i(x)", 8.5, BLUE[3], 700, "middle"))
    p.append(text(435, 466, "按 top-2 权重加权求和", 7.5, MUTED, 400, "middle"))
    p.append(line(435, 474, 435, 494, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(rect(380, 496, 110, 30, BLUE[1], BLUE[2], 7))
    p.append(text(435, 516, "进入下一层", 8.5, BLUE[3], 700, "middle"))
    p.append(text(535, 552, "实现上通常对 top-2 权重再归一化", 8, MUTED, 400, "middle"))

    p.append(footer("总参数随专家数涨，每 token 计算只随 k=2 涨；32 个 MoE 层 × top-2 = 每个 token 经过 64 个专家 FFN", 626))
    return "".join(p)


def fig03_model_family():
    w, h = 750, 580
    p = [header(w, h, "GLaM 模型家族：总参数与激活参数被拆开",
                "横轴是每 token 激活参数，纵轴是总参数；MoE 把点推离对角线")]

    # axes
    x0, x1, y0, y1 = 90, 710, 480, 120
    p.append(line(x0, y0, x1, y0, LINE, 1.5, marker="arrow-gray"))
    p.append(line(x0, y0, x0, y1, LINE, 1.5, marker="arrow-gray"))
    p.append(text((x0 + x1) / 2, 512, "每 token 激活参数（log）", 10, MUTED, 400, "middle"))
    p.append(text(38, 300, "总参数", 10, MUTED, 400, "middle"))
    p.append(text(38, 318, "（log）", 10, MUTED, 400, "middle"))

    def px(logv):
        return x0 + (logv - 8.0) / 3.2 * (x1 - x0)

    def py(logv):
        return y0 - (logv - 8.0) / 4.2 * (y0 - y1)

    # diagonal
    p.append(line(x0, y0, px(11.2), py(11.2), GRAY[2], 1.4, dashed=True))
    p.append(text(px(10.7) - 8, py(10.7) - 10, "稠密：总参数 = 激活参数", 8, MUTED, 400, "end"))

    # grid ticks
    x_ticks = [(8.0, "0.1B"), (9.0, "1B"), (10.0, "10B"), (11.0, "100B")]
    for lv, label in x_ticks:
        p.append(line(px(lv), y0, px(lv), y0 + 5, LINE, 1))
        p.append(text(px(lv), y0 + 18, label, 8, MUTED, 400, "middle"))
    y_ticks = [(8.0, "0.1B"), (9.0, "1B"), (10.0, "10B"), (11.0, "100B"), (12.0, "1T")]
    for lv, label in y_ticks:
        p.append(line(x0 - 5, py(lv), x0, py(lv), LINE, 1))
        p.append(text(x0 - 9, py(lv) + 3, label, 8, MUTED, 400, "end"))

    dense = [
        (math.log10(130e6), math.log10(130e6), "0.1B", 8, 12),
        (math.log10(1.7e9), math.log10(1.7e9), "1.7B", 8, 12),
        (math.log10(8.7e9), math.log10(8.7e9), "8B", -8, -12),
        (math.log10(137e9), math.log10(137e9), "137B", -10, -12),
    ]
    moe = [
        (math.log10(145e6), math.log10(1.9e9), "0.1B/64E", 10, 4),
        (math.log10(1.879e9), math.log10(27e9), "1.7B/64E", 10, -8),
        (math.log10(9.8e9), math.log10(143e9), "8B/64E", 10, 16),
        (math.log10(96.6e9), math.log10(1.2e12), "64B/64E", -12, -10),
    ]
    for lx, ly, label, dx, dy in dense:
        p.append(circle(px(lx), py(ly), 5, GRAY[0], "#ffffff", 2))
        p.append(text(px(lx) + dx, py(ly) + dy, label, 8, GRAY[3], 600,
                      "end" if dx < 0 else "start"))
    pts = []
    for lx, ly, label, dx, dy in moe:
        pts.append(f"{px(lx)},{py(ly)}")
        p.append(circle(px(lx), py(ly), 6, ORANGE[0], "#ffffff", 2))
        anchor = "end" if dx < 0 else "start"
        p.append(text(px(lx) + dx, py(ly) + dy, label, 8.5, ORANGE[3], 700, anchor))
    p.append(polyline(" ".join(pts), ORANGE[0], 1.5, dashed=True))

    # highlight 64B/64E
    p.append(circle(px(math.log10(96.6e9)), py(math.log10(1.2e12)), 13, "none", ORANGE[0], 1.5))
    p.append(text(px(math.log10(96.6e9)) - 26, py(math.log10(1.2e12)) - 22,
                  "1.2T 总参数 / 96.6B 激活", 8, ORANGE[3], 600, "end"))

    # legend
    p.append(circle(470, 535, 5, GRAY[0], "#ffffff", 2))
    p.append(text(482, 539, "稠密模型", 9, GRAY[3], 500))
    p.append(circle(560, 535, 5, ORANGE[0], "#ffffff", 2))
    p.append(text(572, 539, "GLaM MoE", 9, ORANGE[3], 500))
    p.append(footer("64B/64E 的 64B 是稠密底座大小，不是总参数；8B/64E 也有 143B 总参数", 568))
    return "".join(p)


def fig04_data_mixture():
    w, h = 750, 560
    p = [header(w, h, "数据：先过滤，再按权重混合",
                "143B 过滤网页来自约 7T 原始网页；混合权重不是 token 占比")]

    # left: source bars
    p.append(rect(20, 92, 370, 400, "#f8fafc", GRAY[2], 12))
    p.append(text(205, 118, "六个数据源：池子大小与采样权重", 10.5, GRAY[3], 700, "middle"))
    p.append(text(30, 142, "来源", 7.5, MUTED, 500))
    p.append(text(276, 142, "token", 7.5, MUTED, 500))
    p.append(text(338, 142, "权重", 7.5, MUTED, 500))
    rows = [
        ("新闻", 650, 140, "0.02", GRAY),
        ("书籍", 390, 84, "0.20", GRAY),
        ("论坛", 247, 53, "0.02", GRAY),
        ("对话", 174, 37, "0.28", GRAY),
        ("过滤网页", 143, 31, "0.42", ORANGE),
        ("维基百科", 3, 4, "0.06", TEAL),
    ]
    for i, (label, tokens, width, weight, color) in enumerate(rows):
        y = 158 + i * 52
        p.append(text(30, y + 15, label, 9, BODY, 500))
        p.append(rect(115, y, width, 22, color[1], color[2], 4))
        p.append(rect(115, y, width, 22, "none", color[0], 4, 1))
        p.append(text(270, y + 15, f"{tokens}B", 8.5, BODY, 500))
        p.append(text(338, y + 15, weight, 8.5, color[3], 700))
    p.append(text(205, 470, "权重之和 = 1.00；小的高质量源被更高频采样", 8, MUTED, 400, "middle"))

    # right: pipeline
    p.append(rect(410, 92, 320, 400, "#f0f7ff", BLUE[2], 12))
    p.append(text(570, 118, "从原始网页到训练采样", 10.5, BLUE[3], 700, "middle"))
    stages = [
        (140, "原始网页 ≈ 7T token", GRAY),
        (195, "质量分类器 + Pareto 采样", TEAL),
        (250, "过滤网页 143B token", ORANGE),
        (305, "按权重混合 6 个来源", BLUE),
        (360, "1.6T token 语料池", BLUE),
        (415, "训练采样（约 600B token 的账）", PURPLE),
    ]
    for y, label, color in stages:
        p.append(rect(440, y, 260, 38, color[1], color[2], 7))
        p.append(text(570, y + 23, label, 8.5, color[3], 600, "middle"))
    for y in (178, 233, 288, 343, 398):
        p.append(line(570, y, 570, y + 15, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(footer("表里的 token 是可用池子；权重决定采样概率，不能直接把两个数相乘当最终占比", 528))
    return "".join(p)


def fig05_benchmarks():
    w, h = 750, 560
    p = [header(w, h, "29 个任务：平均分更高，但不是每个都赢",
                "8 个 NLG + 21 个 NLU；zero / one / few-shot 三档平均分")]

    # left bar chart
    p.append(rect(20, 92, 360, 400, "#f8fafc", GRAY[2], 12))
    p.append(text(200, 118, "29 任务平均分", 11, GRAY[3], 700, "middle"))
    p.append(line(55, 430, 350, 430, LINE, 1.2))
    # y grid
    for val in (40, 50, 60, 70):
        y = 430 - (val - 40) / 35 * 300
        p.append(line(55, y, 350, y, GRID, 1))
        p.append(text(48, y + 3, str(val), 7.5, MUTED, 400, "end"))
    groups = [
        (70, 56.9, 62.7, "zero"),
        (180, 61.6, 65.5, "one"),
        (290, 65.2, 68.1, "few"),
    ]
    for x, gpt, glam, label in groups:
        h1 = (gpt - 40) / 35 * 300
        h2 = (glam - 40) / 35 * 300
        p.append(rect(x, 430 - h1, 34, h1, GRAY[1], GRAY[2], 3))
        p.append(rect(x + 40, 430 - h2, 34, h2, BLUE[1], BLUE[2], 3))
        p.append(text(x + 17, 430 - h1 - 5, f"{gpt}", 7.5, GRAY[3], 600, "middle"))
        p.append(text(x + 57, 430 - h2 - 5, f"{glam}", 7.5, BLUE[3], 600, "middle"))
        p.append(text(x + 37, 450, label, 9, BODY, 500, "middle"))
    p.append(rect(100, 468, 12, 12, GRAY[1], GRAY[2], 2))
    p.append(text(118, 478, "GPT-3 175B", 8, GRAY[3], 500))
    p.append(rect(205, 468, 12, 12, BLUE[1], BLUE[2], 2))
    p.append(text(223, 478, "GLaM 64B/64E", 8, BLUE[3], 500))

    # right win/loss
    p.append(rect(400, 92, 330, 400, "#fffdf5", ORANGE[2], 12))
    p.append(text(565, 118, "具体任务：谁更好？", 11, ORANGE[3], 700, "middle"))
    p.append(text(420, 150, "GLaM 更好（知识型）", 9, GREEN[3], 700))
    wins = ["TriviaQA", "NQs", "DROP", "SQuADv2", "BoolQ", "WSC"]
    for i, item in enumerate(wins):
        y = 176 + i * 26
        p.append(text(420, y, "·", 12, GREEN[0], 700))
        p.append(text(434, y, item, 8.5, BODY, 500))
    p.append(line(420, 342, 710, 342, GRID, 1))
    p.append(text(420, 366, "GPT-3 更好（语言建模类）", 9, RED[3], 700))
    loses = ["LAMBADA", "HellaSwag", "CoQA"]
    for i, item in enumerate(loses):
        y = 392 + i * 24
        p.append(text(420, y, "·", 12, RED[0], 700))
        p.append(text(434, y, item, 8.5, BODY, 500))
    p.append(text(565, 474, "MoE 的容量主要买到了知识，不是所有能力", 8, MUTED, 400, "middle"))

    p.append(footer("平均分来自 Table 1；具体任务来自 Table 11；不同任务的 shot 数不同，不能逐个横比", 528))
    return "".join(p)


def fig06_scaling():
    w, h = 750, 560
    p = [header(w, h, "缩放：同算力下 MoE 更强，专家收益递减",
                "左图是趋势示意；右图固定 1.7B 底座，把每层专家数从 1 加到 256")]

    # left curves
    p.append(rect(20, 92, 360, 400, "#f8fafc", GRAY[2], 12))
    p.append(text(200, 118, "同算力：MoE vs 稠密", 11, GRAY[3], 700, "middle"))
    p.append(line(55, 430, 350, 430, LINE, 1.2, marker="arrow-gray"))
    p.append(line(55, 430, 55, 130, LINE, 1.2, marker="arrow-gray"))
    p.append(text(205, 455, "每 token 有效 FLOPs（log）", 8, MUTED, 400, "middle"))
    p.append(text(28, 280, "平均分", 8, MUTED, 400, "middle"))
    dense_pts = "55,390 110,352 170,315 235,280 300,250 340,232"
    moe_pts = "55,390 110,350 170,300 235,245 300,200 340,175"
    p.append(polyline(dense_pts, GRAY[0], 2.2))
    p.append(polyline(moe_pts, ORANGE[0], 2.2))
    p.append(text(342, 232, "稠密", 8.5, GRAY[3], 600, "end"))
    p.append(text(342, 170, "MoE", 8.5, ORANGE[3], 600, "end"))
    p.append(text(200, 478, "小规模接近；大规模 MoE 拉开差距", 8, MUTED, 400, "middle"))

    # right expert bars
    p.append(rect(400, 92, 330, 400, "#fffdf5", ORANGE[2], 12))
    p.append(text(565, 118, "专家数：1 → 256", 11, ORANGE[3], 700, "middle"))
    p.append(line(425, 420, 710, 420, LINE, 1.2))
    heights = [110, 140, 170, 195, 212]
    labels = ["1E", "4E", "16E", "64E", "256E"]
    for i, (hh, label) in enumerate(zip(heights, labels)):
        x = 440 + i * 52
        p.append(rect(x, 420 - hh, 32, hh, ORANGE[1], ORANGE[2], 3))
        p.append(rect(x, 420 - hh, 32, hh, "none", ORANGE[0], 3, 1))
        p.append(text(x + 16, 438, label, 8, BODY, 500, "middle"))
    p.append(text(565, 470, "总参数 1.7B → 105B；激活 1.7B → 1.886B", 8, MUTED, 400, "middle"))
    p.append(text(565, 486, "更多专家更好，但斜率递减", 8, ORANGE[3], 600, "middle"))

    p.append(footer("示意图，按论文 Figure 3 与 Figure 6 的趋势重绘，不是原始训练日志", 530))
    return "".join(p)


def fig07_efficiency():
    w, h = 750, 560
    p = [header(w, h, "能效：两笔账要分开",
                "600B token 是 1/3；280B token 追平 GPT-3 是 1/6；推理 FLOPs 约减半")]

    # training energy
    p.append(rect(20, 92, 360, 400, "#f8fafc", GRAY[2], 12))
    p.append(text(200, 118, "训练能耗（MWh）", 11, GRAY[3], 700, "middle"))
    p.append(line(55, 430, 350, 430, LINE, 1.2))
    bars = [
        (75, 1287, 275, "GPT-3 175B", GRAY),
        (180, 456, 98, "GLaM 600B", ORANGE),
        (285, 213, 46, "GLaM 280B", GREEN),
    ]
    for x, val, hh, label, color in bars:
        p.append(rect(x, 430 - hh, 52, hh, color[1], color[2], 3))
        p.append(rect(x, 430 - hh, 52, hh, "none", color[0], 3, 1))
        p.append(text(x + 26, 430 - hh - 6, str(val), 8, color[3], 700, "middle"))
        p.append(text(x + 26, 450, label, 7.5, BODY, 500, "middle"))
    p.append(text(200, 478, "GLaM 280B 已追平 GPT-3 的平均分", 8, MUTED, 400, "middle"))

    # inference flops
    p.append(rect(400, 92, 330, 400, "#f0f7ff", BLUE[2], 12))
    p.append(text(565, 118, "推理 FLOPs / token（G）", 11, BLUE[3], 700, "middle"))
    p.append(line(425, 330, 710, 330, LINE, 1.2))
    for x, val, hh, label, color in [
        (470, 350, 160, "GPT-3", GRAY),
        (585, 180, 82, "GLaM", BLUE),
    ]:
        p.append(rect(x, 330 - hh, 60, hh, color[1], color[2], 3))
        p.append(rect(x, 330 - hh, 60, hh, "none", color[0], 3, 1))
        p.append(text(x + 30, 330 - hh - 6, str(val), 8.5, color[3], 700, "middle"))
        p.append(text(x + 30, 348, label, 8, BODY, 500, "middle"))
    p.append(text(565, 382, "CO2（280B token）：552 t → 18.7 t", 8, MUTED, 400, "middle"))
    p.append(text(565, 402, "1,024 TPU-v4 × 574 小时", 8, MUTED, 400, "middle"))
    p.append(text(565, 422, "PUE 1.11；326W / TPU-v4", 8, MUTED, 400, "middle"))
    p.append(text(565, 462, "FLOPs ≠ 延迟；MoE 还有 AllToAll 通信", 8, ORANGE[3], 600, "middle"))

    p.append(footer("只算训练；不含推理、硬件制造、数据中心建设；能耗是论文模型估算，不是第三方审计", 530))
    return "".join(p)


def fig08_lineage():
    w, h = 750, 560
    p = [header(w, h, "MoE 谱系：GLaM 的位置",
                "把稀疏 MoE 从翻译/微调，带到 decoder-only 的 few-shot in-context learning")]

    # timeline
    p.append(line(50, 300, 710, 300, LINE, 2, marker="arrow-gray"))
    nodes = [
        (90, "2017", "Shazeer", "稀疏门控 MoE", "top-4 · 137B · LSTM", GRAY, 1),
        (205, "2020", "GShard", "top-2 · 600B", "GSPMD 自动分片", TEAL, -1),
        (320, "2021", "Switch", "top-1 · 1.6T", "encoder-decoder", PURPLE, 1),
        (435, "2021", "GLaM", "top-2 · 64 专家 · 1.2T", "decoder-only · few-shot", BLUE, -1),
        (550, "2022", "ST-MoE", "router z-loss", "稀疏专家稳定性", ORANGE, 1),
        (665, "2024", "DeepSeekMoE", "细粒度 + 共享专家", "开源 MoE", GREEN, -1),
    ]
    for x, year, name, line1, line2, color, side in nodes:
        p.append(circle(x, 300, 7, color[0], "#ffffff", 2))
        p.append(text(x + 10, 286, year, 7.5, MUTED, 500, "start"))
        if side > 0:
            card_y = 130
            p.append(line(x, 300, x, card_y + 100, color[0], 1.3, marker="arrow-gray"))
        else:
            card_y = 360
            p.append(line(x, 300, x, card_y, color[0], 1.3, marker="arrow-gray"))
        p.append(rect(x - 55, card_y, 110, 100, color[1], color[2], 8))
        p.append(text(x, card_y + 18, name, 8.5, color[3], 700, "middle"))
        p.append(text(x, card_y + 40, line1, 7.2, color[3], 600, "middle"))
        p.append(text(x, card_y + 60, line2, 7.0, MUTED, 400, "middle"))
        if name == "GLaM":
            p.append(text(x, card_y + 82, "★ 本文", 7.5, BLUE[0], 700, "middle"))

    p.append(footer("GLaM 不是 MoE 的起点，也不是终点；它的作用是把这个架构带进 decoder-only 大模型的 few-shot 评测", 520))
    return "".join(p)


FIGURES = {
    "fig01-dense-vs-sparse": fig01_dense_vs_sparse,
    "fig02-architecture": fig02_architecture,
    "fig03-model-family": fig03_model_family,
    "fig04-data-mixture": fig04_data_mixture,
    "fig05-benchmarks": fig05_benchmarks,
    "fig06-scaling": fig06_scaling,
    "fig07-efficiency": fig07_efficiency,
    "fig08-lineage": fig08_lineage,
}


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
