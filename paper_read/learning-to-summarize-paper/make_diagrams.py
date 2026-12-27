#!/usr/bin/env python3
"""Generate the seven diagrams for the Learning-to-Summarize article.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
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


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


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
    {text(width / 2, 69, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def yscale(v, y0, h, vmin, vmax):
    return y0 + h - (v - vmin) / (vmax - vmin) * h


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 440
    p = [header(w, h, "三步流水线：比较 → 奖励模型 → PPO",
                "1.3B / 6.7B GPT-3 风格模型；批量收集、累计标签")]

    cards = [
        (25, "Step 1  采比较", "64,832", "成对比较", GRAY, [
            "策略 / 参考摘要 / 基线",
            "标注员选更好的一个",
            "先写朴素理解再看原帖",
            "9 点置信度，非简单二选一",
        ]),
        (275, "Step 2  奖励模型", "1.3B / 6.7B", "与策略同尺寸", ORANGE, [
            "监督模型 + 随机线性头",
            "σ(r_w − r_l) 成对损失",
            "参考摘要平均奖励归零",
            "预测标注员的偏好",
        ]),
        (525, "Step 3  PPO", "100 万", "episodes", BLUE, [
            "奖励 r − β·KL(π, π_SFT)",
            "β = 0.05",
            "价值网络分开、从 RM 初始化",
            "6.7B RL 约 320 GPU-days",
        ]),
    ]
    for x, step, big, unit, color, lines in cards:
        p.append(rect(x, 100, 200, 240, color[1], color[2], 12))
        p.append(rect(x, 100, 200, 6, color[0], None, 3))
        p.append(text(x + 14, 129, step, 11.5, color[3], 700))
        p.append(text(x + 14, 166, big, 19, color[3], 700))
        p.append(text(x + 14, 185, unit, 9.5, MUTED, 400))
        for i, note in enumerate(lines):
            p.append(text(x + 14, 214 + i * 26, note, 10, BODY, 400))

    p.append(line(225, 220, 271, 220, LINE, 2, marker="arrow"))
    p.append(line(475, 220, 521, 220, LINE, 2, marker="arrow"))

    p.append(rect(25, 358, 700, 44, TEAL[1], TEAL[2], 8))
    p.append(text(40, 376, "KL 有两个作用：熵奖励；把策略留在奖励模型有效的分布内", 10.5, TEAL[3], 700))
    p.append(text(40, 392, "策略跑太远，奖励模型没见过这些样本，奖励就会失真", 9.5, MUTED, 400))

    p.append(footer("三步可迭代：更多比较 → 更好的 RM → 更好的策略；本文主要在批量设置下累计标签", 430))
    return "".join(p)


def fig02():
    w, h = 750, 440
    p = [header(w, h, "TL;DR 主结果：人类反馈模型随规模上升",
                "对参考摘要的偏好率；虚线 50% = 参考摘要")]

    x0, x1 = 90, 700
    y0, ph = 105, 250
    vmin, vmax = 20, 80

    for t in [20, 30, 40, 50, 60, 70, 80]:
        y = yscale(t, y0, ph, vmin, vmax)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 10, y + 4, f"{t}%", 9.5, MUTED, 400, "end"))

    p.append(line(x0, yscale(50, y0, ph, vmin, vmax), x1,
                  yscale(50, y0, ph, vmin, vmax), RED[0], 1.4, True))
    p.append(text(x1 - 6, yscale(50, y0, ph, vmin, vmax) - 7,
                  "参考摘要 50%", 9.5, RED[3], 600, "end"))

    xs = [x0 + i * (x1 - x0) / 3 for i in range(4)]
    labels = ["1.3B", "2.7B", "6.7B", "12.9B"]
    for x, label in zip(xs, labels):
        p.append(text(x, y0 + ph + 22, label, 10.5, MUTED, 600, "middle"))

    series = [
        ("人类反馈", [61, None, 71, None], ORANGE),
        ("监督学习", [39, 40, 42, 43], GREEN),
        ("仅预训练", [23, 31, 29, 36], TEAL),
    ]
    for name, values, color in series:
        pts = [(x, yscale(v, y0, ph, vmin, vmax))
               for x, v in zip(xs, values) if v is not None]
        p.append(polyline(" ".join(f"{x},{y}" for x, y in pts), color[0], 2.6))
        for (x, y), v in zip(pts, [v for v in values if v is not None]):
            p.append(circle(x, y, 5, color[0]))
            p.append(text(x, y - 11, f"{v}%", 9.5, color[3], 700, "middle"))

    p.append(text(xs[0] + 8, yscale(61, y0, ph, vmin, vmax) + 20,
                  "人类反馈", 11, ORANGE[3], 700))
    p.append(text(xs[0] + 8, yscale(39, y0, ph, vmin, vmax) + 20,
                  "监督学习", 11, GREEN[3], 700))
    p.append(text(xs[0] + 8, yscale(23, y0, ph, vmin, vmax) + 20,
                  "仅预训练", 11, TEAL[3], 700))

    p.append(rect(40, 380, 670, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(55, 401, "1.3B 人类反馈 61% vs 13B 监督 43%；6.7B 人类反馈 71%，控制长度后约 65%", 10, ORANGE[3], 700))
    p.append(footer("参考摘要是原帖作者写的一条 TL;DR，不是人类摘要能力的天花板", 431))
    return "".join(p)


def fig03():
    w, h = 750, 440
    p = [header(w, h, "迁移到 CNN/DM：没学过新闻，也能写摘要",
                "7 点整体质量；人类反馈模型平均只写参考摘要一半长")]

    x0, x1 = 230, 640
    top, bar_h, gap = 96, 30, 11
    vmin, vmax = 4.0, 6.5

    rows = [
        ("lead-3", 6.23, GRAY, "475 字符"),
        ("T5（CNN/DM 微调）", 5.92, PURPLE, "316 字符"),
        ("参考摘要", 5.54, RED, "314 字符"),
        ("6.7B 监督（CNN/DM）", 5.40, GRAY, "300 字符"),
        ("6.7B 人类反馈迁移", 5.25, ORANGE, "175 字符"),
        ("6.7B 仅预训练", 4.60, TEAL, "142 字符"),
        ("6.7B 监督迁移", 4.41, GREEN, "127 字符"),
    ]
    for i, (label, value, color, length) in enumerate(rows):
        y = top + i * (bar_h + gap)
        width = (value - vmin) / (vmax - vmin) * (x1 - x0)
        p.append(text(x0 - 12, y + bar_h / 2 + 4, label, 9.5, BODY, 600, "end"))
        p.append(rect(x0, y, x1 - x0, bar_h, "#f8fafc", None, 5))
        p.append(rect(x0, y, width, bar_h, color[1], None, 5))
        p.append(rect(x0, y, 4, bar_h, color[0], None, 2))
        p.append(text(x0 + width + 8, y + bar_h / 2 + 4, f"{value:.2f}", 9.5, color[3], 700))
        p.append(text(x1 + 6, y + bar_h / 2 + 4, length, 8.5, MUTED, 400))

    for t in [4.0, 4.5, 5.0, 5.5, 6.0, 6.5]:
        x = x0 + (t - vmin) / (vmax - vmin) * (x1 - x0)
        p.append(text(x, top + 7 * (bar_h + gap) + 6, f"{t:.1f}", 8.5, MUTED, 400, "middle"))

    p.append(text(x1 + 6, top - 8, "平均长度", 8.5, MUTED, 600))

    p.append(rect(40, 382, 670, 32, ORANGE[1], ORANGE[2], 8))
    p.append(text(55, 402, "相同长度下，6.7B 人类反馈迁移模型几乎追平 T5；参考摘要本身也有瑕疵", 10, ORANGE[3], 700))
    p.append(footer("CNN/DM 的参考摘要来自网站 highlights，常常漏关键点或引入原文没有的信息", 430))
    return "".join(p)


def fig04():
    w, h = 750, 440
    p = [header(w, h, "奖励模型的规模规律",
                "验证集准确率；数据 8k→64k，模型 160M→13B")]

    x0, y0, pw, ph = 85, 100, 390, 230
    vmin, vmax = 0.60, 0.86

    def yy(v):
        return y0 + ph - (v - vmin) / (vmax - vmin) * ph

    for t in [0.60, 0.65, 0.70, 0.75, 0.80, 0.85]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:.2f}", 8.5, MUTED, 400, "end"))

    xs = [x0 + i * pw / 6 for i in range(7)]
    labels = ["160M", "400M", "1.3B", "2.7B", "6.7B", "13B"]
    # Seven points but six labels; use evenly spaced x for 160M..13B.
    series = [
        ("8k", [0.615, 0.635, 0.655, 0.670, 0.690, 0.700], "#c7d2fe"),
        ("16k", [0.625, 0.650, 0.675, 0.692, 0.712, 0.720], "#a5b4fc"),
        ("32k", [0.640, 0.665, 0.692, 0.710, 0.732, 0.741], "#818cf8"),
        ("64k", [0.655, 0.682, 0.710, 0.730, 0.750, 0.760], BLUE[0]),
    ]
    for name, values, color in series:
        pts = [(xs[i], yy(v)) for i, v in enumerate(values)]
        p.append(polyline(" ".join(f"{x},{y}" for x, y in pts), color, 2.2))
        p.append(text(pts[-1][0] + 6, pts[-1][1] + 3, name, 8.5, MUTED, 600))

    p.append(line(x0, yy(0.77), x0 + pw + 36, yy(0.77), GRAY[0], 1.2, True))
    p.append(text(x0 + pw - 60, yy(0.77) - 7, "单个标注员 0.77", 8.5, GRAY[3], 600))
    p.append(line(x0, yy(0.84), x0 + pw + 36, yy(0.84), PURPLE[0], 1.2, True))
    p.append(text(x0 + pw - 60, yy(0.84) - 7, "标注员集成 0.84", 8.5, PURPLE[3], 600))

    for i, label in enumerate(labels):
        p.append(text(xs[i], y0 + ph + 20, label, 8.5, MUTED, 400, "middle"))
    p.append(text(x0 + pw / 2, y0 + ph + 38, "模型规模", 9.5, MUTED, 600, "middle"))

    cards = [
        (500, 100, "+1.1%", "数据翻倍", BLUE),
        (500, 175, "+1.8%", "模型翻倍", ORANGE),
        (500, 250, "0.75", "6.7B 全量 ≈ 单个标注员", TEAL),
    ]
    for x, y, big, note, color in cards:
        p.append(rect(x, y, 210, 58, color[1], color[2], 8))
        p.append(text(x + 14, y + 24, big, 18, color[3], 700))
        p.append(text(x + 14, y + 44, note, 9, MUTED, 400))

    p.append(footer("奖励模型的天花板是标注员一致率，不是“客观真理”", 430))
    return "".join(p)


def fig05():
    w, h = 750, 440
    p = [header(w, h, "过度优化：真实偏好先升后降",
                "横轴 KL 系数（对数刻度）；纵轴对参考摘要的偏好率")]

    x0, x1 = 85, 680
    y0, ph = 95, 250
    vmin, vmax = 0.0, 1.05

    for t in [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]:
        y = yscale(t, y0, ph, vmin, vmax)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:.1f}", 8.5, MUTED, 400, "end"))

    kls = [0, 2, 5, 10, 25, 75, 250]
    denom = math.log2(251)
    xs = [x0 + math.log2(k + 1) / denom * (x1 - x0) for k in kls]
    for x, k in zip(xs, kls):
        p.append(text(x, y0 + ph + 20, str(k), 9, MUTED, 400, "middle"))
    p.append(text((x0 + x1) / 2, y0 + ph + 38,
                  "KL 系数（对数刻度，越大表示优化越强）", 9.5, MUTED, 600, "middle"))

    pred = [0.36, 0.42, 0.50, 0.68, 0.84, 0.99, 1.00]
    actual = [0.22, 0.30, 0.38, 0.44, 0.49, 0.44, 0.13]

    # Shade first so the curves and points stay visible on top.
    p.append(rect(xs[4], y0, x1 - xs[4] + 4, ph, "#fef2f2", None, 0))
    p.append(text((xs[4] + x1) / 2, y0 + ph - 14, "过度优化区", 10, RED[3], 700, "middle"))

    pp = [(x, yscale(v, y0, ph, vmin, vmax)) for x, v in zip(xs, pred)]
    pa = [(x, yscale(v, y0, ph, vmin, vmax)) for x, v in zip(xs, actual)]
    p.append(polyline(" ".join(f"{x},{y}" for x, y in pp), ORANGE[0], 2.4, True))
    p.append(polyline(" ".join(f"{x},{y}" for x, y in pa), BLUE[0], 2.8))
    for x, y in pp:
        p.append(circle(x, y, 4, ORANGE[0]))
    for x, y in pa:
        p.append(circle(x, y, 4, BLUE[0]))

    p.append(text(xs[4] + 7, yscale(0.49, y0, ph, vmin, vmax) - 9,
                  "峰值 0.49", 9, BLUE[3], 700))
    p.append(text(xs[-1] - 10, yscale(0.13, y0, ph, vmin, vmax) + 20,
                  "0.13", 9, BLUE[3], 700, "end"))
    p.append(text(xs[-1] - 6, yscale(1.0, y0, ph, vmin, vmax) + 17,
                  "RM 预测 1.0", 9, ORANGE[3], 700, "end"))

    p.append(text(xs[0] + 6, yscale(0.36, y0, ph, vmin, vmax) - 8,
                  "RM 预测", 9.5, ORANGE[3], 700))
    p.append(text(xs[0] + 6, yscale(0.22, y0, ph, vmin, vmax) + 16,
                  "真实偏好", 9.5, BLUE[3], 700))

    p.append(footer("奖励模型继续上升，人类偏好已经反相关；KL 只能延缓，不能消除", 430))
    return "".join(p)


def fig06():
    w, h = 750, 440
    p = [header(w, h, "优化 ROUGE 更早见顶、峰值更低",
                "best-of-N 拒绝采样；N 从 1 到 2048（横轴 log2 N）")]

    x0, x1 = 85, 700
    y0, ph = 90, 225
    vmin, vmax = 0.15, 0.70

    for t in [0.15, 0.25, 0.35, 0.45, 0.55, 0.65]:
        y = yscale(t, y0, ph, vmin, vmax)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:.2f}", 8.5, MUTED, 400, "end"))

    xs = [x0 + i * (x1 - x0) / 11 for i in range(12)]
    for i in range(0, 12, 2):
        p.append(text(xs[i], y0 + ph + 20, str(i), 9, MUTED, 400, "middle"))
    p.append(text((x0 + x1) / 2, y0 + ph + 38, "log2 N", 9.5, MUTED, 600, "middle"))

    series = [
        ("ROUGE", [0.20, 0.20, 0.22, 0.29, 0.34, 0.30, 0.31, 0.33, 0.29, 0.29, 0.29, 0.30], RED, 2.8),
        ("RM3", [0.20, 0.24, 0.31, 0.40, 0.46, 0.50, 0.50, 0.48, 0.49, 0.50, 0.50, 0.51], GRAY, 2.0),
        ("RM4", [0.21, 0.25, 0.33, 0.42, 0.49, 0.54, 0.55, 0.52, 0.56, 0.55, 0.56, 0.56], TEAL, 2.0),
        ("RM4_6B", [0.21, 0.26, 0.34, 0.44, 0.51, 0.55, 0.57, 0.59, 0.60, 0.62, 0.63, 0.64], BLUE, 3.0),
    ]
    for name, values, color, width in series:
        pts = [(x, yscale(v, y0, ph, vmin, vmax)) for x, v in zip(xs, values)]
        p.append(polyline(" ".join(f"{x},{y}" for x, y in pts), color[0], width))
        p.append(text(pts[-1][0] + 6, pts[-1][1] + 3, name, 8.5, color[3], 600))

    p.append(text(xs[4], yscale(0.34, y0, ph, vmin, vmax) - 10,
                  "ROUGE 峰值 0.34", 9, RED[3], 700, "middle"))
    p.append(text(xs[-1] - 6, yscale(0.64, y0, ph, vmin, vmax) - 8,
                  "0.64", 9, BLUE[3], 700, "end"))

    p.append(rect(40, 380, 670, 32, RED[1], RED[2], 8))
    p.append(text(55, 400, "ROUGE 在 N≈8–16 就见顶，之后退化；奖励模型到 N=2048 仍在上升", 10, RED[3], 700))
    p.append(footer("优化越强不等于质量越高；这就是奖励模型和自动指标共同的缝", 430))
    return "".join(p)


def fig07():
    w, h = 750, 440
    p = [header(w, h, "从摘要 RLHF 到 InstructGPT 与 DPO",
                "方法骨架的延续与替换")]

    nodes = [
        ("2017", "Christiano 等", ["成对偏好", "→ 奖励模型", "→ RL（控制任务）"], GRAY, False),
        ("2019", "Ziegler 等", ["四选一偏好", "→ RM → PPO + KL", "GPT-2 774M"], TEAL, False),
        ("2020", "本文", ["64,832 次比较", "→ RM → PPO + KL", "1.3B / 6.7B 摘要"], ORANGE, True),
        ("2022", "InstructGPT", ["SFT → RM → PPO", "+ KL + 预训练混合", "1.3B–175B 通用助手"], BLUE, False),
        ("2023", "DPO", ["偏好对直接优化", "策略，去掉显式", "RM 与 RL 循环"], PURPLE, False),
    ]
    x0, gap, cw, ch, cy = 22, 16, 132, 145, 105

    for i, (year, name, lines, color, highlight) in enumerate(nodes):
        x = x0 + i * (cw + gap)
        fill = color[1] if not highlight else color[1]
        stroke = color[0] if highlight else color[2]
        p.append(rect(x, cy, cw, ch, fill, stroke, 10))
        p.append(rect(x, cy, cw, 5, color[0], None, 2))
        p.append(text(x + 12, cy + 25, year, 10, MUTED, 700))
        p.append(text(x + 12, cy + 45, name, 12, color[3], 700))
        for j, note in enumerate(lines):
            p.append(text(x + 12, cy + 70 + j * 21, note, 9, BODY, 400))
        if highlight:
            p.append(text(x + cw - 12, cy + 25, "本篇", 8.5, ORANGE[3], 700, "end"))
        if i < len(nodes) - 1:
            p.append(line(x + cw + 2, cy + ch / 2, x + cw + gap - 4, cy + ch / 2,
                          LINE, 1.6, marker="arrow"))

    p.append(rect(22, 285, 706, 78, "#f8fafc", GRID, 8))
    p.append(text(40, 309, "变的是规模、任务和数据", 10.5, INK, 700))
    p.append(text(40, 329, "2019：GPT-2 774M、四选一、风格 + 摘要；2020：1.3B/6.7B、成对比较、摘要；", 9.5, BODY, 400))
    p.append(text(40, 347, "2022：通用指令、1.3B–175B、安全数据；2023：去掉显式奖励模型和 RL 循环。", 9.5, BODY, 400))

    p.append(footer("不变的是成对偏好、奖励模型作为代理、KL 约束，以及“人评是最终裁判”", 430))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-pipeline": fig01,
        "fig02-main": fig02,
        "fig03-transfer": fig03,
        "fig04-reward-scaling": fig04,
        "fig05-overopt": fig05,
        "fig06-bon": fig06,
        "fig07-lineage": fig07,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
