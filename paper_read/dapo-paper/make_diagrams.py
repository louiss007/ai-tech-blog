#!/usr/bin/env python3
"""Generate the eight diagrams for the DAPO paper-reading article.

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


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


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


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="{fill}" stroke="{color}" '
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


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10.5):
    return circle(x, y - 4, 2.6, color) + text(x + 10, y, value, size, BODY)


def badge(x, y, w, label, color, size=11):
    return (
        rect(x, y, w, 26, color[1], color[2], 13)
        + text(x + w / 2, y + 18, label, size, color[3], 700, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01_overview():
    """Four failure modes -> four techniques -> 50 points."""
    w, h = 750, 440
    p = [header(
        w, h,
        "DAPO 要修的四件事",
        "naive GRPO 的四个故障点，对应四个最小改动",
    )]

    # left: baseline
    p.append(rect(34, 100, 176, 268, "#ffffff", GRID, 12))
    p.append(rect(34, 100, 176, 4, GRAY[0], None, 2))
    p.append(text(122, 130, "Naive GRPO", 14, INK, 700, "middle"))
    p.append(text(122, 152, "AIME 2024 avg@32", 9, MUTED, 400, "middle"))
    p.append(text(122, 196, "30", 34, GRAY[3], 700, "middle"))
    rows = [
        "熵快速塌缩，探索消失",
        "全对/全错组梯度为 0",
        "长序列 token 被稀释",
        "截断样本被当成错误",
    ]
    for i, row in enumerate(rows):
        y = 232 + i * 30
        p.append(bullet(54, y, row, GRAY[0], 9.5))

    # middle: four technique cards
    cards = [
        ("Clip-Higher", "拆开上下裁剪界", "ε_low 0.2 / ε_high 0.28", BLUE),
        ("Dynamic Sampling", "过滤准确率 0 或 1", "保持非零优势的 batch", TEAL),
        ("Token-level Loss", "每个 token 等权", "长回答不再被稀释", PURPLE),
        ("Overlong Shaping", "mask + 软长度惩罚", "16,384 / 20,480", ORANGE),
    ]
    for i, (name, sub, detail, color) in enumerate(cards):
        y = 98 + i * 68
        p.append(rect(246, y, 268, 56, color[1], color[2], 10))
        p.append(rect(246, y, 4, 56, color[0], None, 2))
        p.append(text(262, y + 23, name, 12.5, color[3], 700))
        p.append(text(262, y + 41, sub, 9, BODY, 400))
        p.append(text(500, y + 23, detail, 8.5, MUTED, 400, "end"))
        p.append(line(214, 196 + i * 20, 242, y + 28, color[0], 1.3, marker="arrow-" + {
            "BLUE": "blue", "TEAL": "teal", "PURPLE": "purple", "ORANGE": "orange",
        }[color_name(color)]))

    # right: result
    p.append(rect(560, 100, 156, 268, BLUE[0], None, 12))
    p.append(text(638, 130, "DAPO", 15, "#ffffff", 700, "middle"))
    p.append(text(638, 152, "AIME 2024 avg@32", 9, "#dbeafe", 400, "middle"))
    p.append(text(638, 204, "50", 46, "#ffffff", 700, "middle"))
    p.append(text(638, 236, "vs R1-Zero 47", 10, "#dbeafe", 600, "middle"))
    p.append(text(638, 258, "约 50% 训练步数", 9, "#dbeafe", 400, "middle"))
    p.append(
        rect(586, 284, 104, 24, "#1d4ed8", None, 12)
        + text(638, 300, "全开源系统", 9, "#ffffff", 600, "middle")
    )
    for i in range(4):
        p.append(line(516, 126 + i * 68, 556, 190, "#93c5fd", 1.2, marker="arrow-blue"))

    p.append(rect(34, 384, 682, 34, "#f8fafc", GRID, 8))
    p.append(text(375, 406,
                  "目标不是发明新目标函数，而是识别并修掉 long-CoT 训练里的四个系统性问题",
                  10, MUTED, 400, "middle"))
    return "".join(p)


def fig02_clip_higher():
    """Symmetric vs asymmetric clip, and what it means for token probabilities."""
    w, h = 750, 440
    p = [header(
        w, h,
        "Clip-Higher：把信任域的上限拆开",
        "同一个 ε，对低概率 token 和高概率 token 的意义完全不同",
    )]

    # ratio axis
    p.append(text(62, 104, "概率比 r 的可接受区间", 12, INK, 700))
    axis_y = 164
    x0, x1 = 66, 690

    def rx(value):
        return x0 + (value - 0.7) / 0.7 * (x1 - x0)

    p.append(line(x0, axis_y, x1, axis_y, LINE, 1.5))
    for v in (0.7, 0.8, 0.9, 1.0, 1.1, 1.2, 1.3, 1.4):
        x = rx(v)
        p.append(line(x, axis_y - 4, x, axis_y + 4, LINE, 1))
        p.append(text(x, axis_y + 20, f"{v:.1f}", 8.5, MUTED, 400, "middle"))

    # PPO bar above the axis
    p.append(rect(rx(0.8), 112, rx(1.2) - rx(0.8), 24, BLUE[1], BLUE[2], 6))
    p.append(text((rx(0.8) + rx(1.2)) / 2, 128,
                  "PPO：0.8 – 1.2", 9.5, BLUE[3], 600, "middle"))

    # DAPO bar below the tick labels
    p.append(rect(rx(0.8), 196, rx(1.28) - rx(0.8), 24, ORANGE[1], ORANGE[2], 6))
    p.append(text((rx(0.8) + rx(1.28)) / 2, 212,
                  "DAPO：0.8 – 1.28", 9.5, ORANGE[3], 600, "middle"))

    p.append(line(rx(1.0), 158, rx(1.0), 170, INK, 1.4))
    p.append(text(rx(1.0), 238, "旧策略 r = 1", 8.5, INK, 500, "middle"))

    # probability examples
    p.append(text(62, 272, "当 Â > 0，想把 token 概率往上提时", 12, INK, 700))
    examples = [
        ("低概率探索 token", "p_old = 0.01", "上限 0.012", "绝对空间 +0.002",
         "上限主要卡住的是低概率 token", RED),
        ("高概率利用 token", "p_old = 0.90", "上限 1.08", "几乎不受限",
         "高概率 token 本来就有很大空间", TEAL),
    ]
    for i, (label, old, cap, gain, note, color) in enumerate(examples):
        y = 296 + i * 58
        p.append(rect(62, y, 626, 46, color[1], color[2], 10))
        p.append(text(80, y + 20, label, 10.5, color[3], 700))
        p.append(text(80, y + 37, old, 9, BODY, 400))
        p.append(text(310, y + 20, f"× 1.2 → {cap}", 10, BODY, 600))
        p.append(text(520, y + 20, gain, 10, color[3], 700))
        p.append(text(520, y + 37, note, 8.5, MUTED, 400))

    p.append(rect(62, 416, 626, 1, GRID, None, 0))
    p.append(text(375, 434,
                  "只放宽上限、保留 0.2 下限：下限再放宽会把低概率 token 压向 0",
                  9.5, MUTED, 400, "middle"))
    return "".join(p)


def fig03_dynamic_sampling():
    """The oversample / filter / refill loop."""
    w, h = 750, 440
    p = [header(
        w, h,
        "Dynamic Sampling：只留下有梯度的题",
        "全对和全错的组优势为 0；过采样、过滤，直到 batch 填满",
    )]

    # boxes
    boxes = [
        (24, 108, 150, 58, "采一个 prompt batch", "从 D 里取 N 个题", BLUE),
        (204, 108, 150, 58, "每题采 G 个回答", "G = 16", TEAL),
        (384, 108, 150, 58, "规则算奖励", "+1 / −1", ORANGE),
    ]
    for x, y, bw, bh, title, sub, color in boxes:
        p.append(rect(x, y, bw, bh, color[1], color[2], 10))
        p.append(text(x + bw / 2, y + 25, title, 10, color[3], 700, "middle"))
        p.append(text(x + bw / 2, y + 43, sub, 8.5, MUTED, 400, "middle"))
    p.append(line(174, 137, 200, 137, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(line(354, 137, 380, 137, TEAL[0], 1.4, marker="arrow-teal"))

    # filter diamond
    cx, cy, hw = 604, 137, 66
    p.append(
        f'<polygon points="{cx},{cy-38} {cx+hw},{cy} {cx},{cy+38} {cx-hw},{cy}" '
        f'fill="{RED[1]}" stroke="{RED[2]}" stroke-width="1.5"/>'
    )
    p.append(text(cx, cy - 5, "准确率", 10, RED[3], 700, "middle"))
    p.append(text(cx, cy + 12, "0 或 1？", 10, RED[3], 700, "middle"))
    p.append(line(534, 137, cx - hw, 137, ORANGE[0], 1.4, marker="arrow-orange"))

    # reject path
    p.append(line(cx, 175, cx, 236, RED[0], 1.5, marker="arrow-red"))
    p.append(text(cx + 10, 210, "丢弃", 9.5, RED[3], 600))
    p.append(text(cx + 10, 225, "继续采样", 8.5, MUTED, 400))

    # accept path
    p.append(line(cx + hw, 137, 706, 137, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(text(704, 127, "保留", 9.5, TEAL[3], 600, "end"))

    # loop back
    p.append(polyline(f"{cx},236 99,236 99,170", RED[0], 1.5, marker="arrow-red"))
    p.append(text(360, 254, "过滤掉零优势样本，回到采样", 9, MUTED, 400, "middle"))

    # buffer + update
    p.append(rect(44, 286, 300, 78, "#ffffff", GRID, 10))
    p.append(text(60, 308, "dynamic sampling buffer", 10, INK, 700))
    p.append(text(60, 326, "只放 0 < 正确数 < G 的 prompt", 8.5, BODY, 400))
    p.append(text(60, 344, "buffer 不满 → 继续采样", 8.5, MUTED, 400))

    p.append(rect(406, 286, 300, 78, TEAL[1], TEAL[2], 10))
    p.append(text(422, 308, "buffer 满 → 计算优势、更新策略", 10, TEAL[3], 700))
    p.append(text(422, 326, "每个样本都有非零 Â，梯度更密", 8.5, BODY, 400))
    p.append(text(422, 344, "代价：采样量动态增加", 8.5, MUTED, 400))
    p.append(line(344, 325, 402, 325, TEAL[0], 1.5, marker="arrow-teal"))

    p.append(rect(44, 388, 662, 34, "#fffbeb", ORANGE[2], 8))
    p.append(text(375, 410,
                  "不是改奖励，而是改“哪些样本进入 batch”；因此训练分布会偏向当前难度边界",
                  9.5, ORANGE[3], 500, "middle"))
    return "".join(p)


def fig04_token_loss():
    """Sample-level vs token-level weighting."""
    w, h = 750, 430
    p = [header(
        w, h,
        "Token-level Loss：谁该被看见",
        "sample-level 每条回答等权；token-level 每个 token 等权",
    )]

    # two sequences
    long_n, short_n = 12, 4
    x0 = 170
    cell_w, cell_h = 26, 26
    y_long, y_short = 112, 186

    p.append(text(60, 100, "两条回答", 11, INK, 700))
    p.append(text(60, y_long + 17, "长回答 12 token", 9, BODY, 600))
    for i in range(long_n):
        p.append(rect(x0 + i * cell_w, y_long, cell_w - 3, cell_h, BLUE[1], BLUE[2], 4))
        p.append(text(x0 + i * cell_w + (cell_w - 3) / 2, y_long + 17, "t", 8, BLUE[3], 400, "middle"))

    p.append(text(60, y_short + 17, "短回答 4 token", 9, BODY, 600))
    for i in range(short_n):
        p.append(rect(x0 + i * cell_w, y_short, cell_w - 3, cell_h, TEAL[1], TEAL[2], 4))
        p.append(text(x0 + i * cell_w + (cell_w - 3) / 2, y_short + 17, "t", 8, TEAL[3], 400, "middle"))

    # sample level panel
    p.append(rect(500, 96, 210, 134, "#ffffff", GRID, 10))
    p.append(text(605, 120, "Sample-level（GRPO）", 10.5, INK, 700, "middle"))
    p.append(text(605, 140, "每条回答权重 = 1/G", 8.5, MUTED, 400, "middle"))
    p.append(text(605, 164, "长回答每个 token：1/(G·12)", 8.5, BODY, 400, "middle"))
    p.append(text(605, 184, "短回答每个 token：1/(G·4)", 8.5, BODY, 400, "middle"))
    p.append(text(605, 210, "长回答 token 被稀释 3×", 9.5, RED[3], 700, "middle"))

    # token level panel
    p.append(rect(500, 246, 210, 120, TEAL[1], TEAL[2], 10))
    p.append(text(605, 268, "Token-level（DAPO）", 10.5, TEAL[3], 700, "middle"))
    p.append(text(605, 288, "所有 token 权重 = 1/Σ|o|", 8.5, BODY, 400, "middle"))
    p.append(text(605, 308, "长回答有 12 个 token", 8.5, BODY, 400, "middle"))
    p.append(text(605, 328, "短回答有 4 个 token", 8.5, BODY, 400, "middle"))
    p.append(text(605, 352, "长回答整体贡献 3×", 9.5, TEAL[3], 700, "middle"))

    # callout
    p.append(rect(60, 240, 400, 92, "#f8fafc", GRID, 10))
    p.append(text(78, 264, "归约顺序决定“谁被看见”", 10.5, INK, 700))
    p.append(text(78, 286, "GRPO：先句内平均，再句间平均", 9, BODY, 400))
    p.append(text(78, 306, "→ 长回答的每个 token 只占 1/(G·|o|)", 9, MUTED, 400))
    p.append(text(78, 324, "DAPO：所有 token 一起平均", 9, BODY, 400))

    p.append(text(375, 410,
                  "代价：长序列天然占更大梯度；需要 Overlong Shaping 控制长度",
                  9.5, MUTED, 400, "middle"))
    return "".join(p)


def fig05_overlong():
    """Piecewise soft overlong punishment."""
    w, h = 750, 420
    p = [header(
        w, h,
        "Overlong Reward Shaping：截断不是答错",
        "16,384 之前不惩罚；之后线性过渡到 −1；20,480 封顶",
    )]

    # axes: reward 0 at top, -1 at bottom
    ox, ex = 92, 690
    y0, yb = 150, 320
    p.append(line(ox, yb, ex, yb, LINE, 1.5))
    p.append(line(ox, yb, ox, 138, LINE, 1.5))
    p.append(text(ox - 12, y0 + 4, "0", 9, MUTED, 400, "end"))
    p.append(text(ox - 12, (y0 + yb) / 2 + 4, "−0.5", 9, MUTED, 400, "end"))
    p.append(text(ox - 12, yb + 4, "−1", 9, MUTED, 400, "end"))
    p.append(text(24, 132, "长度奖励", 10, INK, 600))

    x_soft = ox + (16384 / 20480) * (ex - ox)
    x_max = ex

    # zone shading
    p.append(rect(ox, 138, x_soft - ox, yb - 138, "#f0fdf4", None, 0))
    p.append(rect(x_soft, 138, x_max - x_soft, yb - 138, "#fffbeb", None, 0))

    # reward line
    p.append(polyline(f"{ox},{y0} {x_soft},{y0} {x_max},{yb}", RED[0], 3))
    p.append(line(x_max, yb, ex, yb, RED[0], 3))

    p.append(text((ox + x_soft) / 2, 178, "不惩罚", 10, TEAL[3], 600, "middle"))
    p.append(text((ox + x_soft) / 2, 196, "正常推理长度", 8.5, MUTED, 400, "middle"))
    p.append(text((x_soft + x_max) / 2, 178, "软惩罚区", 10, ORANGE[3], 600, "middle"))
    p.append(text((x_soft + x_max) / 2, 196, "越接近上限，惩罚越强", 8, MUTED, 400, "middle"))

    # length ticks
    for x, label in ((ox, "0"), (x_soft, "16,384"), (x_max, "20,480")):
        p.append(line(x, yb, x, yb + 4, LINE, 1))
        p.append(text(x, yb + 22, label, 9, MUTED, 400, "middle"))

    # annotations
    p.append(circle(x_soft, y0, 4, ORANGE[0]))
    p.append(circle(x_max, yb, 4, RED[0]))
    p.append(text(x_soft + 10, y0 - 12, "开始线性下降", 8.5, ORANGE[3], 500))
    p.append(text(x_max - 4, yb - 12, "封顶 −1", 8.5, RED[3], 600, "end"))

    # formula box
    p.append(rect(92, 356, 598, 46, "#f8fafc", GRID, 8))
    p.append(text(110, 375, "R_length = 0（≤ 16,384）", 9.5, BODY, 500))
    p.append(text(110, 393, "= ((16,384 − |y|) / 4,096)（16,384 < |y| ≤ 20,480）", 9.5, BODY, 500))
    p.append(text(600, 384, "> 20,480：−1", 9.5, RED[3], 600, "end"))

    return "".join(p)


def fig06_main_curve():
    """Schematic AIME curve with the 47-point reference."""
    w, h = 750, 440
    p = [header(
        w, h,
        "AIME 2024：从 0 到 50",
        "示意曲线，据论文 Figure 1 重绘；横轴为梯度更新步数",
    )]

    ox, oy = 86, 342
    ex, ey = 692, 342
    top = 112

    p.append(line(ox, oy, ex, oy, LINE, 1.4))
    p.append(line(ox, oy, ox, top, LINE, 1.4))
    p.append(text(ox - 12, oy + 4, "0", 9, MUTED, 400, "end"))
    for v in (10, 20, 30, 40, 50):
        y = oy - (v / 55) * (oy - top)
        p.append(line(ox - 4, y, ox, y, LINE, 1))
        p.append(text(ox - 10, y + 3, str(v), 8.5, MUTED, 400, "end"))
        p.append(line(ox, y, ex, y, GRID, 0.8))
    p.append(text(40, 230, "AIME avg@32", 10, INK, 600))

    for v, label in ((0, "0"), (2000, "2000"), (4000, "4000"), (6000, "6000"), (8000, "8000"), (10000, "10000")):
        x = ox + (v / 10000) * (ex - ox)
        p.append(line(x, oy, x, oy + 4, LINE, 1))
        p.append(text(x, oy + 20, label, 8.5, MUTED, 400, "middle"))
    p.append(text(390, 382, "训练步数（梯度更新）", 9.5, MUTED, 400, "middle"))

    # reference line at 47
    y47 = oy - (47 / 55) * (oy - top)
    p.append(line(ox, y47, ex, y47, RED[0], 1.3, dashed=True))
    p.append(text(ox + 8, y47 - 8, "R1-Zero-Qwen-32B: 47", 9, RED[3], 600))

    # DAPO curve: reaches 50 at about 5,000 steps, then plateaus
    pts = []
    for i in range(51):
        t = i / 50
        step = t * 10000
        progress = min(1.0, step / 5000)
        value = 50 * (progress ** 0.65)
        value += 0.35 * math.sin(t * 9) * progress * (1 - progress)
        value = max(0, min(50.5, value))
        x = ox + (step / 10000) * (ex - ox)
        y = oy - (value / 55) * (oy - top)
        pts.append(f"{x:.1f},{y:.1f}")
    p.append(polyline(" ".join(pts), BLUE[0], 3))

    # half-step marker
    x_half = ox + 0.5 * (ex - ox)
    y50 = oy - (50 / 55) * (oy - top)
    p.append(line(x_half, top, x_half, oy, GRAY[0], 1, dashed=True))
    p.append(circle(x_half, y50, 5, BLUE[0]))
    p.append(text(x_half - 10, y50 - 12, "约一半步数到 50", 9, BLUE[3], 600, "end"))

    # legend: bottom right, away from the curve
    p.append(rect(500, 246, 190, 44, "#ffffff", GRID, 8))
    p.append(line(514, 262, 542, 262, BLUE[0], 3))
    p.append(text(550, 266, "DAPO avg@32", 9, BODY, 500))
    p.append(line(514, 278, 542, 278, RED[0], 1.3, dashed=True))
    p.append(text(550, 282, "R1-Zero 报告值", 9, BODY, 500))

    p.append(rect(86, 398, 606, 28, "#f8fafc", GRID, 8))
    p.append(text(389, 417,
                  "不同数据 / 代码 / 训练栈，不是控制变量实验；50 不是 pass@1",
                  9.5, MUTED, 400, "middle"))
    return "".join(p)


def fig07_ablation():
    """Progressive ablation bars."""
    w, h = 750, 440
    p = [header(
        w, h,
        "渐进式消融：每个技术值多少分",
        "Table 1 的加入顺序固定；增量不是独立因果效应",
    )]

    rows = [
        ("Naive GRPO", 30, GRAY),
        ("+ Overlong Filtering", 36, ORANGE),
        ("+ Clip-Higher", 38, BLUE),
        ("+ Soft Overlong Punishment", 41, ORANGE),
        ("+ Token-level Loss", 42, PURPLE),
        ("+ Dynamic Sampling", 50, TEAL),
    ]

    ox = 268
    ex = 676
    y0 = 106
    row_h = 44
    max_v = 55

    # grid
    for v in (0, 10, 20, 30, 40, 50):
        x = ox + (v / max_v) * (ex - ox)
        p.append(line(x, y0 - 4, x, y0 + row_h * len(rows) - 10, GRID, 0.8))
        p.append(text(x, y0 + row_h * len(rows) + 10, str(v), 8.5, MUTED, 400, "middle"))

    # 47 line
    x47 = ox + (47 / max_v) * (ex - ox)
    p.append(line(x47, y0 - 4, x47, y0 + row_h * len(rows) - 10, RED[0], 1.2, dashed=True))
    p.append(text(x47, y0 - 12, "R1-Zero 47", 8.5, RED[3], 600, "middle"))

    p.append(text(706, 102, "增量", 8.5, MUTED, 400, "end"))

    prev = None
    for i, (label, value, color) in enumerate(rows):
        y = y0 + i * row_h
        p.append(text(ox - 14, y + 19, label, 9.5, BODY, 600 if i == 0 else 400, "end"))
        bw = (value / max_v) * (ex - ox)
        p.append(rect(ox, y + 4, bw, 24, color[1], color[2], 6))
        p.append(rect(ox, y + 4, bw, 24, color[0], None, 6))
        p.append(text(ox + bw + 8, y + 21, str(value), 10.5, color[3], 700))
        if prev is not None:
            delta = value - prev
            p.append(text(706, y + 21, f"+{delta}", 9, color[3], 600, "end"))
        prev = value

    p.append(rect(44, 392, 662, 34, "#fff7ed", ORANGE[2], 8))
    p.append(text(375, 414,
                  "最大单步是 Dynamic Sampling（+8），但它是在前四个技术都存在时测得的",
                  9.5, ORANGE[3], 500, "middle"))
    return "".join(p)


def fig08_dynamics():
    """Four monitoring panels, schematic."""
    w, h = 750, 460
    p = [header(
        w, h,
        "训练动力学：四个必须盯住的量",
        "示意趋势，据论文 Figure 7 重绘，不是逐点复现",
    )]

    panels = [
        (50, 96, "生成长度", "上升后可能停滞 / 下降", BLUE, "up"),
        (390, 96, "奖励", "训练奖励与验证准确率可能脱节", ORANGE, "up"),
        (50, 248, "生成熵", "太低=探索不足；太高=胡言乱语", TEAL, "slowup"),
        (390, 248, "平均概率", "与熵大致相反", PURPLE, "slowdown"),
    ]

    for px, py, title, sub, color, shape in panels:
        pw, ph = 310, 132
        p.append(rect(px, py, pw, ph, "#ffffff", GRID, 10))
        p.append(text(px + 16, py + 22, title, 11, INK, 700))
        p.append(text(px + 16, py + 40, sub, 8.5, MUTED, 400))

        gx0, gy0 = px + 30, py + 112
        gx1, gy1 = px + pw - 18, py + 58
        p.append(line(gx0, gy0, gx1, gy0, GRID, 1))
        p.append(line(gx0, gy0, gx0, gy1, GRID, 1))
        pts = []
        for i in range(31):
            t = i / 30
            if shape == "up":
                v = 0.15 + 0.7 * t + 0.05 * math.sin(t * 12) * (1 - t)
            elif shape == "slowup":
                v = 0.35 + 0.45 * t + 0.06 * math.sin(t * 10) * (1 - t)
            else:
                v = 0.82 - 0.4 * t + 0.04 * math.sin(t * 11) * (1 - t)
            v = max(0.05, min(0.95, v))
            x = gx0 + t * (gx1 - gx0)
            y = gy0 - v * (gy0 - gy1)
            pts.append(f"{x:.1f},{y:.1f}")
        p.append(polyline(" ".join(pts), color[0], 2.4))

    p.append(rect(50, 402, 650, 42, "#f8fafc", GRID, 8))
    p.append(text(375, 420,
                  "没有 KL 项时，用长度、奖励、熵、验证准确率这组替代指标判断训练是否健康",
                  9.5, MUTED, 400, "middle"))
    p.append(text(375, 437,
                  "训练奖励高 ≠ 模型能力强：论文明确提到训练奖励与验证准确率相关性弱",
                  9, MUTED, 400, "middle"))
    return "".join(p)


def color_name(color):
    for name, value in (
        ("BLUE", BLUE), ("TEAL", TEAL), ("ORANGE", ORANGE),
        ("PURPLE", PURPLE), ("RED", RED), ("GRAY", GRAY),
    ):
        if color is value:
            return name
    return "BLUE"


def write(name, content):
    path = IMG_DIR / name
    path.write_text(content, encoding="utf-8")
    print(f"wrote {path.name}")


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    write("fig01-overview.svg", fig01_overview())
    write("fig02-clip-higher.svg", fig02_clip_higher())
    write("fig03-dynamic-sampling.svg", fig03_dynamic_sampling())
    write("fig04-token-loss.svg", fig04_token_loss())
    write("fig05-overlong.svg", fig05_overlong())
    write("fig06-main-curve.svg", fig06_main_curve())
    write("fig07-ablation.svg", fig07_ablation())
    write("fig08-dynamics.svg", fig08_dynamics())


if __name__ == "__main__":
    main()
