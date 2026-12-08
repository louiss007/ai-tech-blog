#!/usr/bin/env python3
"""Generate the five diagrams for the Reasoning Teachers paper-reading article.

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


def dot(x, y, r, fill, stroke="#ffffff", sw=1.5):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
    )


def diamond(x, y, r, fill, stroke="#ffffff", sw=1.3):
    return (
        f'<polygon points="{x},{y-r} {x+r},{y} {x},{y+r} {x-r},{y}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'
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


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 500
    p = [header(
        w, h,
        "Fine-tune-CoT：三步把老师的推理变成训练数据",
        "老师只负责生成理由，答案正确性负责过滤，学生只学“问题 → 理由 → 答案”的格式",
    )]

    boxes = [(20, BLUE), (267, ORANGE), (514, GREEN)]
    for x, color in boxes:
        p.append(rect(x, 100, 215, 190, "#ffffff", color[2], 10))
        p.append(rect(x, 100, 215, 6, color[0], None, 3))

    # Step 1
    p.append(text(36, 128, "① 推理生成", 13, BLUE[3], 700))
    p.append(text(36, 150, "原题 q_i", 8.5, MUTED, 400))
    p.append(text(36, 166, "A pet store had 56 puppies. In one day", 8.1, BODY))
    p.append(text(36, 178, "they sold 24 ... How many cages?", 8.1, BODY))
    p.append(text(36, 200, "Q: ... A: Let's think step by step.", 8.4, BLUE[3], 700))
    p.append(text(36, 224, "175B 老师（text-davinci-002）", 8.8, INK, 700))
    p.append(text(36, 246, "r̂: 56 - 24 = 32; 32 / 4 = 8", 8.4, TEAL[3]))
    p.append(text(36, 262, "â = 8", 8.4, TEAL[3], 700))
    p.append(text(36, 282, "Zero-shot-CoT 本身就是两次提示", 7.6, MUTED))

    # Step 2
    p.append(text(283, 128, "② 筛选与重排", 13, ORANGE[3], 700))
    p.append(text(283, 152, "â_i == a_i ?", 9.5, ORANGE[3], 700))
    p.append(text(283, 172, "✓ 保留      ✗ 丢弃", 9.2, BODY))
    p.append(text(283, 196, "重排成 prompt-completion", 8.2, MUTED))
    p.append(rect(279, 208, 191, 46, GRAY[1], GRAY[2], 6))
    p.append(text(287, 226, "q_i ###", 8.0, BODY))
    p.append(text(287, 243, "r̂_i --> a_i END", 8.0, BODY))
    p.append(text(283, 274, "27.6% 的答案正确样本", 7.6, RED[0], 700))
    p.append(text(283, 286, "推理过程仍有错", 7.6, RED[0], 700))

    # Step 3
    p.append(text(530, 128, "③ 微调学生", 13, GREEN[3], 700))
    p.append(text(530, 152, "GPT-3  0.3B / 1.3B / 6.7B", 8.4, BODY))
    p.append(text(530, 170, "T5 / Flan-T5  60M–700M", 8.4, BODY))
    p.append(text(530, 188, "GPT-2  124M–774M", 8.4, BODY))
    p.append(text(530, 212, "自回归 LM 目标", 8.6, INK, 700))
    p.append(text(530, 234, "比老师小 25–2500x", 8.4, MUTED))
    p.append(text(530, 260, "部署时只有学生", 9.2, GREEN[3], 700))
    p.append(text(530, 280, "老师只在造数据时出现", 7.6, MUTED))

    p.append(line(235, 195, 262, 195, LINE, 2, marker="arrow-blue"))
    p.append(line(482, 195, 509, 195, LINE, 2, marker="arrow-orange"))

    # Diverse reasoning band
    p.append(rect(20, 320, 710, 105, BLUE[1], BLUE[2], 10))
    p.append(text(36, 344, "可选：Diverse reasoning", 12, BLUE[3], 700))
    p.append(text(36, 366, "同一题用 T=0.7 采样 D 条理由；每条都按答案过滤；保留所有正确样本", 9, BODY))
    p.append(text(36, 386, "D=64（MultiArith / SVAMP）；D=8（其他数据集）；大模型数据集因资源限制省略", 9, BODY))
    p.append(text(36, 408, "效果：6.7B MultiArith 33.33 → 53.33；SVAMP 12.67 → 30.33；0.3B MultiArith 6.11 → 23.89", 9, GREEN[3], 700))

    p.append(footer("老师只在开发期出现；部署时只有学生。论文全部 API 花费 $1,981（含预实验）。", 470))
    return "".join(p)


def fig02():
    w, h = 750, 500
    p = [header(
        w, h,
        "Diverse reasoning：把 1 道题变成 D 条训练样本",
        "复杂任务有多条推理路径；老师用温度采样生成多条，只保留答案正确的样本",
    )]

    # Left panel
    p.append(rect(20, 95, 350, 360, "#ffffff", BLUE[2], 10))
    p.append(text(36, 120, "老师的 D 次采样", 12, BLUE[3], 700))
    p.append(rect(35, 132, 320, 50, BLUE[1], BLUE[2], 6))
    p.append(text(45, 151, "Q: A pet store had 56 puppies. In one day they sold", 8.2, BODY))
    p.append(text(45, 166, "24 and put the rest into cages with 4 in each cage.", 8.2, BODY))
    p.append(text(195, 205, "175B teacher，T = 0.7", 10, INK, 700, "middle"))

    cards = [
        (35, 225, GREEN, "r1: 56-24=32; 32/4=8 → 8", "✓"),
        (195, 225, GREEN, "r2: 56-24=32; 32/4=8 → 8", "✓"),
        (35, 290, GREEN, "r3: 56-24=32; 32/4=8 → 8", "✓"),
        (195, 290, RED, "r4: 56-24=32; 32/4=6 → 6", "✗"),
    ]
    for x, y, color, label, mark in cards:
        p.append(rect(x, y, 150, 55, color[1], color[2], 6))
        p.append(text(x + 10, y + 22, label, 7.9, BODY))
        p.append(text(x + 10, y + 43, f"答案检查：{mark}", 8.4, color[3], 700))

    p.append(line(195, 182, 195, 201, LINE, 1.6, marker="arrow"))
    p.append(text(195, 370, "过滤：3 条保留，1 条丢弃", 10, GREEN[3], 700, "middle"))
    p.append(text(195, 395, "训练集：1 道题 → 3 条样本", 10, BLUE[3], 700, "middle"))

    # Right panel
    p.append(rect(395, 95, 335, 360, "#ffffff", ORANGE[2], 10))
    p.append(text(411, 120, "D 的效果（Table 1 口径）", 12, ORANGE[3], 700))

    pairs = [
        ("0.3B MultiArith", 6.11, 23.89),
        ("1.3B MultiArith", 13.33, 27.78),
        ("6.7B MultiArith", 33.33, 53.33),
        ("6.7B SVAMP", 12.67, 30.33),
    ]
    x0, x1 = 535, 700
    val = lambda v: x0 + (x1 - x0) * v / 60
    for i, (label, base, div) in enumerate(pairs):
        y = 155 + i * 58
        p.append(text(411, y + 6, label, 8.4, BODY, 500))
        p.append(rect(x0, y, val(base) - x0, 11, GRAY[0], None, 2))
        p.append(rect(x0, y + 17, val(div) - x0, 11, ORANGE[0], None, 2))
        p.append(text(val(base) + 5, y + 9, f"{base:.2f}", 8.0, GRAY[0], 700))
        p.append(text(val(div) + 5, y + 26, f"{div:.2f}", 8.0, ORANGE[3], 700))

    p.append(rect(411, 392, 12, 10, GRAY[0], None, 2))
    p.append(text(429, 401, "Fine-tune-CoT", 8.4, MUTED))
    p.append(rect(535, 392, 12, 10, ORANGE[0], None, 2))
    p.append(text(553, 401, "+ diverse reasoning", 8.4, ORANGE[3]))
    p.append(text(411, 425, "论文正文说 6.7B MultiArith +26、SVAMP +17；", 7.8, MUTED))
    p.append(text(411, 439, "Table 1 的贪心基线是 +20.0 / +17.7。", 7.8, MUTED))

    p.append(footer("D 不是越大越好：Figure 8 的曲线有起伏；D=64 只用于 MultiArith / SVAMP，其他任务用 D=8。", 480))
    return "".join(p)


def fig03():
    w, h = 750, 620
    p = [header(
        w, h,
        "12 个任务：Fine-tune-CoT 把“不会”变成“会一点”",
        "GPT-3 6.7B 学生；灰点 Zero-shot-CoT，蓝点 Fine-tune-CoT，橙菱形 +diverse reasoning，右侧为相对零样本 CoT 的变化",
    )]

    # Legend
    p.append(dot(40, 84, 4.5, GRAY[0], "#ffffff", 1))
    p.append(text(50, 88, "Zero-shot-CoT", 9.2, MUTED))
    p.append(dot(160, 84, 4.5, BLUE[0], "#ffffff", 1))
    p.append(text(170, 88, "Fine-tune-CoT", 9.2, BLUE[0]))
    p.append(diamond(290, 84, 5, ORANGE[0]))
    p.append(text(300, 88, "+ diverse", 9.2, ORANGE[3]))
    p.append(line(385, 84, 410, 84, GREEN[0], 2))
    p.append(text(417, 88, "提升", 9.2, GREEN[0]))

    x0, x1 = 210, 590
    val = lambda v: x0 + (x1 - x0) * v / 100
    for tick in (0, 20, 40, 60, 80, 100):
        p.append(line(val(tick), 108, val(tick), 540, GRID, 1))
        p.append(text(val(tick), 102, str(tick), 8.2, MUTED, 400, "middle"))

    rows = [
        ("SingleEq", 1.32, 20.39, 24.34, BLUE[0]),
        ("AddSub", 2.52, 21.01, 31.09, BLUE[0]),
        ("MultiArith", 5.00, 33.33, 53.33, BLUE[0]),
        ("GSM8K", 2.35, 6.75, None, BLUE[0]),
        ("AQUA-RAT", 21.26, 24.02, None, BLUE[0]),
        ("SVAMP", 1.33, 12.67, 30.33, BLUE[0]),
        ("CommonsenseQA", 19.98, 56.76, None, ORANGE[0]),
        ("StrategyQA", 51.09, 55.02, 58.22, ORANGE[0]),
        ("Last Letter", 0.00, 52.67, 62.00, TEAL[0]),
        ("Coin Flip", 46.67, 98.67, 100.00, TEAL[0]),
        ("Date Understanding", 15.32, 60.36, 83.78, PURPLE[0]),
        ("Shuffled Objects", 31.11, 64.44, 73.33, PURPLE[0]),
    ]

    y = 132
    for label, zs, ft, div, color in rows:
        p.append(text(198, y + 4, label, 10.2, color, 500, "end"))
        p.append(line(val(zs), y, val(ft), y, GREEN[0] if ft >= zs else RED[0], 2.2))
        p.append(dot(val(zs), y, 4.0, GRAY[0], "#ffffff", 1.1))
        p.append(dot(val(ft), y, 4.5, BLUE[0], "#ffffff", 1.2))
        if div is not None:
            p.append(diamond(val(div), y, 5.0, ORANGE[0]))
        delta = ft - zs
        p.append(text(735, y + 4, f"{delta:+.1f}", 9.0, GREEN[0], 700, "end"))
        y += 34

    groups = [
        (132 - 11, 132 + 5 * 34 + 11, "算术", BLUE[0], 30),
        (132 + 6 * 34 - 11, 132 + 7 * 34 + 11, "常识", ORANGE[0], 30),
        (132 + 8 * 34 - 11, 132 + 9 * 34 + 11, "符号", TEAL[0], 30),
        (132 + 10 * 34 - 11, 132 + 11 * 34 + 11, "逻辑", PURPLE[0], 30),
    ]
    for gy1, gy2, name, color, gx in groups:
        p.append(line(gx, gy1, gx, gy2, color, 3))
        p.append(text(gx + 7, (gy1 + gy2) / 2 + 3, name, 8.2, color, 700))

    p.append(footer("点越靠右越好；蓝点相对灰点的距离是 Fine-tune-CoT 的增益，橙菱形是 +diverse。GSM8K / AQUA / CSQA 的 diverse 因资源限制未报告。", 585))
    return "".join(p)


def fig04():
    w, h = 750, 610
    p = [header(
        w, h,
        "四个规模轴：D、数据、老师、学生",
        "论文报告的四条 scaling 曲线；横轴不同，纵轴都是准确率（%）",
    )]

    # Panel A: D
    ax0, ax1, ay0, ay1 = 60, 345, 120, 285
    p.append(text(202, 100, "D：更多理由", 12, INK, 700, "middle"))
    for tick in (0, 20, 40, 60):
        yy = ay1 - (ay1 - ay0) * tick / 60
        p.append(line(ax0, yy, ax1, yy, GRID, 1))
        p.append(text(ax0 - 7, yy + 3, str(tick), 7.8, MUTED, 400, "end"))
    ds = [1, 2, 4, 8, 16, 32, 64]
    xs = [ax0 + (ax1 - ax0) * i / 6 for i in range(7)]
    multi = [28.9, 28.3, 34.4, 46.1, 41.7, 55.6, 53.3]
    svamp = [13.3, 15.0, 18.0, 24.0, 29.7, 29.0, 30.3]
    yv = lambda v: ay1 - (ay1 - ay0) * v / 60
    p.append(polyline([(x, yv(v)) for x, v in zip(xs, multi)], BLUE[0], 2.2))
    p.append(polyline([(x, yv(v)) for x, v in zip(xs, svamp)], ORANGE[0], 2.2))
    for x, v in zip(xs, multi):
        p.append(dot(x, yv(v), 3.4, BLUE[0], "#ffffff", 1))
    for x, v in zip(xs, svamp):
        p.append(dot(x, yv(v), 3.4, ORANGE[0], "#ffffff", 1))
    for x, d in zip(xs, ds):
        p.append(text(x, ay1 + 14, str(d), 7.8, MUTED, 400, "middle"))
    p.append(text(202, ay1 + 30, "D（温度采样 T=0.7）", 8.2, MUTED, 400, "middle"))
    p.append(text(xs[-1], yv(53.3) - 8, "53.3", 8.2, BLUE[3], 700, "middle"))
    p.append(text(xs[-1] - 8, yv(30.3) - 8, "30.3", 8.2, ORANGE[3], 700, "end"))
    p.append(text(275, 116, "MultiArith", 8.0, BLUE[0], 700))
    p.append(text(330, 116, "SVAMP", 8.0, ORANGE[0], 700))

    # Panel B: dataset size
    bx0, bx1, by0, by1 = 435, 710, 120, 285
    p.append(text(572, 100, "数据量：更多样本", 12, INK, 700, "middle"))
    for tick in (0, 20, 40, 60):
        yy = by1 - (by1 - by0) * tick / 60
        p.append(line(bx0, yy, bx1, yy, GRID, 1))
        p.append(text(bx0 - 7, yy + 3, str(tick), 7.8, MUTED, 400, "end"))
    bxs = [bx0 + (bx1 - bx0) * i / 3 for i in range(4)]
    bmulti = [7.8, 18.9, 30.6, 53.3]
    bsvamp = [3.3, 9.7, 14.0, 30.3]
    byv = lambda v: by1 - (by1 - by0) * v / 60
    p.append(polyline([(x, byv(v)) for x, v in zip(bxs, bmulti)], BLUE[0], 2.2))
    p.append(polyline([(x, byv(v)) for x, v in zip(bxs, bsvamp)], ORANGE[0], 2.2))
    for x, v in zip(bxs, bmulti):
        p.append(dot(x, byv(v), 3.4, BLUE[0], "#ffffff", 1))
    for x, v in zip(bxs, bsvamp):
        p.append(dot(x, byv(v), 3.4, ORANGE[0], "#ffffff", 1))
    for x, lab in zip(bxs, ["8", "32", "128", "420/700"]):
        p.append(text(x, by1 + 14, lab, 7.8, MUTED, 400, "middle"))
    p.append(text(572, by1 + 30, "训练样本数（MultiArith / SVAMP）", 8.2, MUTED, 400, "middle"))
    p.append(text(bxs[-1], byv(53.3) - 8, "53.3", 8.2, BLUE[3], 700, "middle"))
    p.append(text(bxs[-1] - 8, byv(30.3) - 8, "30.3", 8.2, ORANGE[3], 700, "end"))

    # Panel C: student size
    cx0, cx1, cy0, cy1 = 60, 345, 365, 500
    p.append(text(202, 345, "学生规模：0.3B → 6.7B", 12, INK, 700, "middle"))
    for tick in (0, 20, 40, 60):
        yy = cy1 - (cy1 - cy0) * tick / 60
        p.append(line(cx0, yy, cx1, yy, GRID, 1))
        p.append(text(cx0 - 7, yy + 3, str(tick), 7.8, MUTED, 400, "end"))
    groups_x = [105, 200, 295]
    base_vals = [6.11, 13.33, 33.33]
    div_vals = [23.89, 27.78, 53.33]
    cyv = lambda v: cy1 - (cy1 - cy0) * v / 60
    for x, b, d in zip(groups_x, base_vals, div_vals):
        p.append(rect(x - 24, cyv(b), 20, cy1 - cyv(b), GRAY[0], None, 2))
        p.append(rect(x + 4, cyv(d), 20, cy1 - cyv(d), ORANGE[0], None, 2))
        p.append(text(x - 14, cyv(b) - 4, f"{b:.2f}", 7.6, GRAY[0], 700, "middle"))
        p.append(text(x + 14, cyv(d) - 4, f"{d:.2f}", 7.6, ORANGE[3], 700, "middle"))
    for x, lab in zip(groups_x, ["0.3B", "1.3B", "6.7B"]):
        p.append(text(x, cy1 + 14, lab, 8.0, MUTED, 400, "middle"))
    p.append(text(202, cy1 + 30, "学生参数量（MultiArith）", 8.2, MUTED, 400, "middle"))
    p.append(rect(70, 374, 10, 9, GRAY[0], None, 2))
    p.append(text(84, 382, "FT-CoT", 7.8, MUTED))
    p.append(rect(135, 374, 10, 9, ORANGE[0], None, 2))
    p.append(text(149, 382, "+D", 7.8, ORANGE[3]))

    # Panel D: teacher quality schematic
    dx0, dx1 = 435, 710
    p.append(text(572, 345, "老师质量：更好的老师，更好的学生", 12, INK, 700, "middle"))
    p.append(line(dx0, 405, dx1, 405, LINE, 1.6, marker="arrow"))
    p.append(line(dx0, 465, dx1, 465, LINE, 1.6, marker="arrow"))
    p.append(text(dx0 + 6, 390, "老师变强 →", 8.4, MUTED))
    p.append(text(dx0 + 6, 450, "学生跟着变强 →", 8.4, MUTED))
    p.append(text(420, 409, "老师", 8.6, BLUE[3], 700, "end"))
    p.append(text(420, 469, "学生", 8.6, ORANGE[3], 700, "end"))
    for i, x in enumerate([480, 545, 610, 675]):
        p.append(dot(x, 405, 4 + i * 0.9, BLUE[0], "#ffffff", 1))
        p.append(dot(x, 465, 4 + i * 0.9, ORANGE[0], "#ffffff", 1))
    p.append(text(572, 500, "Date Understanding / Last Letter：学生贴近老师（Figure 5）", 8.4, BODY, 400, "middle"))
    p.append(text(572, 518, "示意，非精确数值", 7.6, MUTED, 400, "middle"))

    p.append(footer("四条轴都是“更多 / 更强 → 更好”；但开源模型上学生规模轴并不总是单调，见 §07。", 585))
    return "".join(p)


def fig05():
    w, h = 750, 480
    p = [header(
        w, h,
        "过滤的悖论：答案对，推理不一定对",
        "Date Understanding 上的答案过滤、人工过滤与同数量对照；GPT-3 6.7B 学生的准确率",
    )]

    # Left stat card
    p.append(rect(20, 100, 290, 310, BLUE[1], BLUE[2], 10))
    p.append(text(36, 124, "Date Understanding", 9.2, MUTED, 400))
    p.append(text(36, 186, "27.6%", 42, RED[0], 700))
    p.append(text(36, 214, "答案正确，推理有错", 12, RED[3], 700))
    p.append(text(36, 244, "论文主文：27.6% 的“答案正确”", 8.8, BODY))
    p.append(text(36, 260, "老师样本，推理过程有错。", 8.8, BODY))
    p.append(text(36, 276, "附录四舍五入为 28%。", 8.8, MUTED))
    p.append(text(36, 300, "随机猜对率 16.09%–17.12%。", 8.8, MUTED))

    # Stacked bar
    p.append(text(36, 330, "答案正确的 170 条老师样本", 8.6, INK, 700))
    p.append(rect(36, 340, 69, 20, RED[0], None, 3))
    p.append(rect(105, 340, 181, 20, GREEN[0], None, 3))
    p.append(text(70, 354, "27.6%", 8.4, "#ffffff", 700, "middle"))
    p.append(text(195, 354, "72.4%", 8.4, "#ffffff", 700, "middle"))
    p.append(text(36, 382, "错推理", 8.2, RED[3], 700))
    p.append(text(126, 382, "推理正确", 8.2, GREEN[3], 700))

    # Right chart
    p.append(text(350, 118, "GPT-3 6.7B 学生：准确率（%）", 11, INK, 700))
    x0, x1 = 485, 690
    val = lambda v: x0 + (x1 - x0) * v / 70
    for tick in (0, 20, 40, 60):
        p.append(line(val(tick), 132, val(tick), 345, GRID, 1))
        p.append(text(val(tick), 126, str(tick), 7.8, MUTED, 400, "middle"))

    bars = [
        ("Random", 16.09, GRAY[0], MUTED),
        ("Zero-shot-CoT", 15.32, GRAY[0], MUTED),
        ("Answer（170 条）", 60.36, BLUE[0], BLUE[3]),
        ("Golden（123 条）", 54.95, GREEN[0], GREEN[3]),
        ("Answer†（123 条）", 50.45, ORANGE[0], ORANGE[3]),
    ]
    for i, (label, v, color, tcolor) in enumerate(bars):
        y = 145 + i * 38
        p.append(text(475, y + 13, label, 8.2, BODY, 500, "end"))
        p.append(rect(x0, y, val(v) - x0, 18, color, None, 2))
        p.append(text(val(v) + 5, y + 13, f"{v:.2f}", 8.4, tcolor, 700))

    # Annotations
    p.append(text(620, 253, "多 47 条，+5.4", 7.8, GREEN[3], 700, "middle"))
    p.append(text(620, 291, "同 123 条，+4.5", 7.8, ORANGE[3], 700, "middle"))

    p.append(footer("论文的读法：答案过滤不是推理过滤；数量与质量有权衡。同数量下 Golden 更好，同初始预算下 Answer 更好。", 440))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-pipeline.svg": fig01(),
        "fig02-diverse.svg": fig02(),
        "fig03-main-results.svg": fig03(),
        "fig04-scaling.svg": fig04(),
        "fig05-filter.svg": fig05(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
