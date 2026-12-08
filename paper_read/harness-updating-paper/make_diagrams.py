#!/usr/bin/env python3
"""Generate the twelve diagrams for the Harness-Updating article.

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


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}{op}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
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
    {text(width / 2, 42, title, 22, INK, 700, "middle")}
    {text(width / 2, 68, subtitle, 12.2, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2, step=18):
    p.append(rect(x, y, w, h, color[1], color[2], rx=9))
    p.append(rect(x, y, 6, h, color[0], None, rx=3))
    p.append(text(x + 18, y + 26, title, title_size, color[3], 700))
    yy = y + 48
    for row in body:
        p.append(text(x + 18, yy, row, body_size, BODY, 500))
        yy += step


def arrow_box(p, x, y, w, h, label, sub, color, label_size=11.5, sub_size=9.2):
    p.append(rect(x, y, w, h, color[1], color[2], rx=8))
    if sub:
        p.append(text(x + w / 2, y + h / 2 - 2, label, label_size, color[3], 700, "middle"))
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, BODY, 500, "middle"))
    else:
        p.append(text(x + w / 2, y + h / 2 + 4, label, label_size, color[3], 700, "middle"))


def bullet(p, x, y, value, size=10.2, color=BODY, step=19):
    p.append(dot(x, y - 3, 2.3, color, WHITE, 1))
    p.append(text(x + 10, y, value, size, BODY, 500))


def chart_frame(p, x, y, w, h, ymin, ymax, ticks=4):
    p.append(rect(x, y, w, h, "#ffffff", "#e2e8f0", rx=4))
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 6, yy + 3, f"{v:g}", 8.2, MUTED, 400, "end"))
    p.append(line(x, y, x, y + h, LINE, 1.2))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.2))


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


def bar(p, x, ybase, w, h, color, rx=2):
    p.append(rect(x, ybase - h, w, h, color, None, rx=rx))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 530
    p = [header(
        w, h,
        "一个循环，两种能力",
        "evolver 写更新；task-solving agent 用更新。端到端分数把两者混在一起",
    )]

    arrow_box(p, 300, 100, 150, 70, "Harness H_t", "skills / prompts / memory", BLUE, 14, 9)
    arrow_box(p, 60, 100, 190, 70, "Evolver e", "从证据写 ΔH", PURPLE, 13, 9.4)
    arrow_box(p, 500, 100, 190, 70, "Agent f", "冻结权重，执行任务", TEAL, 13, 9.4)
    arrow_box(p, 60, 205, 190, 58, "执行证据 D_t", "轨迹 / 输出 / 分数", GRAY, 12, 9)
    arrow_box(p, 500, 205, 190, 58, "任务流 X_t", "在线尝试、在线评分", GRAY, 12, 9)

    p.append(line(250, 135, 298, 135, PURPLE[0], 1.8, marker="arrow-purple"))
    p.append(line(450, 135, 498, 135, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(155, 205, 155, 172, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(line(595, 205, 595, 172, GRAY[0], 1.8, marker="arrow-gray"))

    card(
        p, 40, 300, 320, 118,
        "harness-updating（更新能力）",
        [
            "evolver 产出的更新，是否让下游变好",
            "测的是“写复盘”的质量",
            "论文发现：与基座能力脱钩，≤3.1 pp",
        ],
        PURPLE, 12.5, 10.0, 22,
    )
    card(
        p, 390, 300, 320, 118,
        "harness-benefit（受益能力）",
        [
            "agent 能否在后续任务里用出更新",
            "测的是“打比赛”的质量",
            "论文发现：非单调，中段最高",
        ],
        TEAL, 12.5, 10.0, 22,
    )

    p.append(rect(40, 448, 670, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 468, "端到端分数 = 基座能力 + 更新质量 + 受益能力", 11.5, INK, 700, "middle"))
    p.append(text(375, 484, "三个来源叠在一起，无法回答“该换 evolver 还是该换 agent”", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §1、§3；图 1 为本文重绘。", 518))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 580
    p = [header(
        w, h,
        "四个量，两种能力",
        "论文用锚点集合把更新能力与受益能力分别估计出来",
    )]

    rows = [
        ("基座能力", "M_base(f)", "初始 harness H0 下的通过率", "模型本来能解多少题", BLUE),
        ("成对增益", "Δ(f, e)", "进化后的通过率 − M_base(f)", "固定 agent 与 evolver，涨了多少", GRAY),
        ("更新能力", "Δ_update(e) = mean_{f∈F*} Δ(f, e)", "锚点 agent 上的平均增益", "一个 evolver 平均有多有用", PURPLE),
        ("受益能力", "Δ_benefit(f) = max_{e∈E*} Δ(f, e)", "锚点 evolver 上的最大增益", "一个 agent 最多能受益多少", TEAL),
    ]
    for i, (label, formula, explain, plain, color) in enumerate(rows):
        y = 96 + i * 104
        p.append(rect(40, y, 670, 88, color[1], color[2], rx=9))
        p.append(rect(40, y, 8, 88, color[0], None, rx=4))
        p.append(text(64, y + 28, label, 14, color[3], 700))
        p.append(text(64, y + 48, formula, 11.2, INK, 600))
        p.append(text(64, y + 70, explain, 9.6, BODY, 500))
        p.append(text(696, y + 34, plain, 9.8, color[3], 700, "end"))

    p.append(rect(40, 522, 670, 38, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 546, "mean 测“平均有用”，max 测“能力上限”；后者不是部署时的期望收益", 10.6, INK, 600, "middle"))
    p.append(footer("来源：论文 §3.3 式 (5)–(8)；F* 与 E* 均为 Opus 4.6、Sonnet 4.6、Qwen3-235B。", 576))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 610
    p = [header(
        w, h,
        "三个基准，七个模型，一个 in-situ 协议",
        "同一基准内，agent 与 evolver 的 prompt、轨迹窗口、H0、任务流、预算都固定",
    )]

    benches = [
        ("SWE-bench Verified", ["500 题 / 12 个仓库", "代码修复", "隐藏测试判分"], BLUE),
        ("MCP-Atlas", ["500 题 / 36 个 server", "多服务器工具调用", "220 个工具，3–6 次调用"], ORANGE),
        ("SkillsBench", ["86 题 / 11 个域", "跨领域技能执行", "确定性 verifier，5 次 trial"], TEAL),
    ]
    for i, (name, lines, color) in enumerate(benches):
        x = 40 + i * 232
        p.append(rect(x, 92, 214, 106, color[1], color[2], rx=9))
        p.append(text(x + 14, 116, name, 12.2, color[3], 700))
        for j, ln in enumerate(lines):
            p.append(text(x + 14, 138 + j * 18, ln, 9.4, BODY, 500))

    models = [
        ("Opus 4.6", TEAL), ("Sonnet 4.6", TEAL), ("Haiku 4.5", TEAL),
        ("Qwen3-235B", PURPLE), ("Qwen3-32B", PURPLE), ("Qwen3.5-9B", PURPLE),
        ("GPT-OSS-120B", GRAY),
    ]
    for i, (name, color) in enumerate(models):
        x = 30 + i * 100
        p.append(rect(x, 224, 92, 50, color[1], color[2], rx=7))
        p.append(text(x + 46, 246, name, 8.4, color[3], 700, "middle"))
        p.append(text(x + 46, 263, "agent" if "9B" not in name else "evolver only", 7.4, MUTED, 500, "middle"))

    steps = [
        ("Solve", "A_{t-1} 在 X_t 上执行", BLUE),
        ("Score", "用 H_{t-1} 评分，锁定", GRAY),
        ("Evidence", "轨迹 + 输出 + 分数", ORANGE),
        ("Evolve", "evolver 产出 H_t", PURPLE),
    ]
    for i, (label, sub, color) in enumerate(steps):
        x = 40 + i * 176
        p.append(rect(x, 318, 152, 66, color[1], color[2], rx=8))
        p.append(text(x + 76, 342, label, 12, color[3], 700, "middle"))
        p.append(text(x + 76, 362, sub, 8.6, BODY, 500, "middle"))
        if i < 3:
            p.append(line(x + 152, 351, x + 174, 351, LINE, 1.7, marker="arrow"))

    p.append(polyline([(628, 384), (628, 412), (116, 412), (116, 386)], PURPLE[0], 1.7, marker="arrow-purple"))
    p.append(text(372, 427, "下一步：用更新后的 harness 继续执行", 9.2, MUTED, 500, "middle"))

    p.append(rect(40, 446, 670, 58, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(60, 468, "锚点集合 F* = {Opus 4.6, Sonnet 4.6, Qwen3-235B}；E* 为同一组", 10.2, INK, 600))
    p.append(text(60, 489, "agent 侧 6 个模型；evolver 侧 7 个模型（多一个 Qwen3.5-9B）", 9.4, BODY, 500))

    p.append(rect(40, 518, 670, 44, BLUE[1], BLUE[2], rx=8))
    p.append(text(375, 538, "in-situ：每题在更新前评分，自己的证据不会回头影响自己的分数", 10.8, BLUE[3], 700, "middle"))
    p.append(text(375, 554, "它避免直接泄漏，但不是跨分布的独立测试集", 9.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4.1、§B；图 3 为本文重绘。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 570
    p = [header(
        w, h,
        "harness-updating：七个 evolver，差距很小",
        "Δ_update 是在三个锚点 agent 上的平均；没有 evolver 在三个基准上都最好",
    )]

    panels = [
        ("SWE-bench", [("Opus", 7.4), ("Sonnet", 7.4), ("Haiku", 8.0), ("Q3-235B", 8.2), ("Q3-32B", 7.8), ("Q3.5-9B", 6.8), ("GPT-OSS", 5.9)], 9.0, BLUE),
        ("MCP-Atlas", [("Opus", 3.6), ("Sonnet", 2.6), ("Haiku", 2.3), ("Q3-235B", 0.6), ("Q3-32B", 2.3), ("Q3.5-9B", 1.0), ("GPT-OSS", 1.9)], 4.2, ORANGE),
        ("SkillsBench", [("Opus", 2.3), ("Sonnet", 1.2), ("Haiku", 2.7), ("Q3-235B", 1.5), ("Q3-32B", 0.7), ("Q3.5-9B", 3.8), ("GPT-OSS", 1.5)], 4.5, TEAL),
    ]
    for pi, (title, rows, vmax, color) in enumerate(panels):
        px = 40 + pi * 240
        py = 96
        pw = 220
        p.append(rect(px, py, pw, 392, "#ffffff", "#e2e8f0", rx=8))
        p.append(text(px + pw / 2, py + 24, title, 12.5, color[3], 700, "middle"))
        x0 = px + 78
        x1 = px + 196
        for i, (name, value) in enumerate(rows):
            yy = py + 48 + i * 45
            p.append(text(px + 68, yy + 17, name, 8.4, BODY, 500, "end"))
            bw = max(2, value / vmax * (x1 - x0))
            best = (pi == 0 and name == "Q3-235B") or (pi == 2 and name == "Q3.5-9B")
            p.append(rect(x0, yy, bw, 22, color[0] if best else "#cbd5e1", None, rx=3, opacity=0.95))
            p.append(text(x0 + bw + 4, yy + 16, f"{value:.1f}", 8.2, INK if best else MUTED, 700 if best else 500))

        spread = max(v for _, v in rows) - min(v for _, v in rows)
        p.append(rect(px + 12, py + 360, pw - 24, 22, color[1], color[2], rx=5))
        p.append(text(px + pw / 2, py + 375, f"最好−最差 = {spread:.1f} pp", 8.8, color[3], 700, "middle"))

    p.append(rect(40, 506, 670, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 526, "论文正文：任意基准上 ≤3.1 pp；表 5 四舍五入值为 2.3 / 3.0 / 3.1", 10.2, INK, 700, "middle"))
    p.append(text(375, 541, "Qwen3-235B：SWE 最高 8.2，MCP 最低 0.6；Qwen3.5-9B：SkillsBench 最高 3.8", 8.8, MUTED, 500, "middle"))
    p.append(footer("来源：论文图 3、表 5；数值为 Δ_update（pp）。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig06_gap():
    w, h = 750, 570
    p = [header(
        w, h,
        "更新之后，分数由 agent 决定",
        "同一 agent 跨 evolver 的波动，远小于不同 agent 之间的基座差距",
    )]

    p.append(text(40, 100, "MCP-Atlas：每个锚点 agent 配七个 evolver", 11.2, INK, 700))
    rows = [
        ("Opus 4.6", 61.0, [64.4, 64.6, 64.4, 61.6, 63.8, 62.6, 62.6], TEAL),
        ("Sonnet 4.6", 54.0, [57.2, 57.0, 58.2, 55.8, 57.4, 55.6, 55.6], TEAL),
        ("Qwen3-235B", 25.0, [29.3, 26.1, 24.2, 24.3, 25.7, 24.9, 27.6], PURPLE),
    ]
    x0, x1 = 120, 380
    vmin, vmax = 20, 70
    for i, (name, base, vals, color) in enumerate(rows):
        y = 145 + i * 72
        p.append(text(108, y + 4, name, 9.6, color[3], 700, "end"))
        p.append(line(x0, y, x1, y, "#e2e8f0", 1))
        for v in range(20, 71, 10):
            xx = x0 + (v - vmin) / (vmax - vmin) * (x1 - x0)
            p.append(text(xx, 128, str(v), 7.4, MUTED, 400, "middle"))
        bx = x0 + (base - vmin) / (vmax - vmin) * (x1 - x0)
        p.append(line(bx, y - 12, bx, y + 12, INK, 2))
        for v in vals:
            xx = x0 + (v - vmin) / (vmax - vmin) * (x1 - x0)
            p.append(dot(xx, y, 3.4, BLUE[0], WHITE, 1.2))
        spread = max(vals) - min(vals)
        p.append(text(x1 + 10, y + 4, f"波动 {spread:.1f} pp", 8.2, BLUE[3], 600))
    p.append(text(x0, 370, "黑线 = 无进化基线；蓝点 = 七个 evolver 的进化后分数", 8.2, MUTED, 500))

    p.append(text(420, 100, "波动 vs 基座差距", 11.2, INK, 700))
    groups = [("SWE", 5.0, 53.5), ("MCP", 5.1, 36.0), ("SB", 9.3, 20.9)]
    gx0, gx1 = 480, 700
    gy0, gy1 = 390, 125
    p.append(line(gx0, gy0, gx1, gy0, LINE, 1.2))
    p.append(line(gx0, gy0, gx0, gy1, LINE, 1.2))
    for i, (name, within, between) in enumerate(groups):
        cx = 500 + i * 72
        bw = 20
        h1 = within / 60 * (gy0 - gy1)
        h2 = between / 60 * (gy0 - gy1)
        p.append(rect(cx - 22, gy0 - h1, bw, h1, BLUE[0], None, rx=2))
        p.append(rect(cx + 2, gy0 - h2, bw, h2, RED[0], None, rx=2))
        p.append(text(cx - 12, gy0 - h1 - 4, f"{within:.1f}", 7.4, BLUE[3], 600, "middle"))
        p.append(text(cx + 12, gy0 - h2 - 4, f"{between:.1f}", 7.4, RED[3], 600, "middle"))
        p.append(text(cx, gy0 + 16, name, 9.0, INK, 600, "middle"))
    p.append(rect(480, 408, 12, 10, BLUE[0], None, rx=2))
    p.append(text(497, 417, "同 agent 跨 evolver", 8.2, BODY, 500))
    p.append(rect(600, 408, 12, 10, RED[0], None, rx=2))
    p.append(text(617, 417, "不同 agent 基座差", 8.2, BODY, 500))

    p.append(rect(40, 440, 670, 52, RED[1], RED[2], rx=8))
    p.append(text(375, 462, "极端配对：弱 anchor + 最好 evolver vs 强 anchor + 最差 evolver", 10.0, RED[3], 700, "middle"))
    p.append(text(375, 480, "强 agent 仍领先 35.2（SWE）/ 32.3（MCP）/ 18.6（SB）pp", 9.6, BODY, 600, "middle"))

    p.append(footer("来源：论文 §4.2、表 5、表 6；MCP 锚点 agent 的逐项分数见论文表 5。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig07_benefit():
    w, h = 750, 570
    p = [header(
        w, h,
        "harness-benefit：一条倒 U 形曲线",
        "中段模型受益最大；强端撞天花板；弱端有空间却用不上",
    )]

    panels = [
        ("SWE-bench", 0, 82, 0, 22, [
            ("Q3-32B", 3.6, 4.4), ("Q3-235B", 20.7, 19.3), ("GPT-OSS", 26.2, 15.8),
            ("Haiku", 66.0, 2.4), ("Sonnet", 73.2, 2.8), ("Opus", 74.2, 2.6),
        ], BLUE),
        ("MCP-Atlas", 0, 66, 0, 8, [
            ("Q3-32B", 3.6, 1.0), ("Q3-235B", 25.0, 4.3), ("GPT-OSS", 28.0, 7.0),
            ("Haiku", 42.4, 3.6), ("Sonnet", 54.0, 3.2), ("Opus", 61.0, 3.6),
        ], ORANGE),
        ("SkillsBench", 0, 30, 0, 17, [
            ("Q3-32B", 0.6, 5.8), ("Q3-235B", 4.7, 1.1), ("GPT-OSS", 1.4, 7.0),
            ("Haiku", 5.8, 15.1), ("Sonnet", 24.4, 3.5), ("Opus", 25.6, 5.8),
        ], TEAL),
    ]
    for pi, (title, xmin, xmax, ymin, ymax, pts, color) in enumerate(panels):
        px = 40 + pi * 238
        py = 96
        pw = 210
        ph = 300
        p.append(text(px + pw / 2, py + 4, title, 11.8, color[3], 700, "middle"))
        chart_frame(p, px + 38, py + 24, pw - 48, ph, ymin, ymax, 4)
        p.append(text(px + pw / 2, py + ph + 50, "base pass rate (%)", 8.0, MUTED, 500, "middle"))
        vy = py + 24 + ph / 2
        p.append(f'<text transform="rotate(-90 {px + 12} {vy})" x="{px + 12}" y="{vy}" font-size="7.4" fill="{MUTED}" text-anchor="middle">Δ_benefit (pp)</text>')

        pts_sorted = sorted(pts, key=lambda t: (t[1], -t[2]))
        coords = []
        for name, xv, yv in pts_sorted:
            xx = px + 38 + (xv - xmin) / (xmax - xmin) * (pw - 48)
            yy = ypos(py + 24, ph, ymin, ymax, yv)
            coords.append((xx, yy))
        p.append(polyline(coords, color[0], 1.2, dashed=False))
        offsets = {
            0: {"Q3-32B": (0, 14, "middle"), "Q3-235B": (0, -10, "middle"), "GPT-OSS": (8, -8, "start"),
                "Haiku": (-4, 14, "end"), "Sonnet": (0, -10, "middle"), "Opus": (6, 14, "start")},
            1: {"Q3-32B": (0, 14, "middle"), "Q3-235B": (0, -10, "middle"), "GPT-OSS": (0, -10, "middle"),
                "Haiku": (-4, 14, "end"), "Sonnet": (-4, 14, "end"), "Opus": (6, 14, "start")},
            2: {"Q3-32B": (-4, 14, "end"), "GPT-OSS": (4, -10, "start"), "Q3-235B": (0, 14, "middle"),
                "Haiku": (0, -10, "middle"), "Sonnet": (-4, 14, "end"), "Opus": (6, 14, "start")},
        }[pi]
        for name, xv, yv in pts:
            xx = px + 38 + (xv - xmin) / (xmax - xmin) * (pw - 48)
            yy = ypos(py + 24, ph, ymin, ymax, yv)
            p.append(dot(xx, yy, 3.6, color[0], WHITE, 1.4))
            dx, dy, anchor = offsets[name]
            p.append(text(xx + dx, yy + dy, name, 6.9, color[3], 600, anchor))

        best = max(pts, key=lambda t: t[2])
        bx = px + 38 + (best[1] - xmin) / (xmax - xmin) * (pw - 48)
        by = ypos(py + 24, ph, ymin, ymax, best[2])
        p.append(text(bx, by - 20, f"峰值 {best[2]:.1f}", 7.8, RED[3], 700, "middle"))

    p.append(rect(40, 470, 670, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 490, "强端：天花板；中段：收益最大；弱端：不是没空间，是用不上", 10.8, INK, 700, "middle"))
    p.append(text(375, 506, "SkillsBench 低基座区间更嘈杂：Haiku 15.1 vs Qwen3-235B 1.1", 8.8, MUTED, 500, "middle"))
    p.append(footer("来源：论文表 1、图 6、图 9；SkillsBench 的 x=0 两点做了轻微横向错开。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig08_failures():
    w, h = 750, 570
    p = [header(
        w, h,
        "弱端的两个失败模式",
        "一个断在“没加载”，一个断在“加载了不执行”",
    )]

    p.append(rect(30, 92, 328, 390, RED[1], RED[2], rx=10))
    p.append(text(194, 118, "激活失败 / Activation failure", 13, RED[3], 700, "middle"))
    p.append(text(194, 136, "模型知道该用哪个技能，但没把它带进上下文", 8.6, BODY, 500, "middle"))

    left = [
        ("任务 + 技能目录", "技能就在 catalog 里", BLUE),
        ("模型识别出相关技能", "它知道 threejs 有用", GRAY),
        ("发出多键 JSON", "analysis + plan + load_skill", ORANGE),
        ("格式门拒绝", "只接受单键动作；技能正文没进来", RED),
        ("无配方硬做 → 失败", "score 0.0", RED),
    ]
    for i, (title, sub, color) in enumerate(left):
        y = 154 + i * 60
        p.append(rect(46, y, 296, 46, color[1], color[2], rx=7))
        p.append(text(60, y + 19, title, 9.8, color[3], 700))
        p.append(text(60, y + 35, sub, 7.8, BODY, 500))
        if i < 4:
            p.append(line(194, y + 46, 194, y + 58, LINE, 1.4, marker="arrow"))

    p.append(text(194, 462, "SLR：Qwen3-32B 0.251 vs Opus 4.6 0.957", 8.8, RED[3], 700, "middle"))
    p.append(text(194, 478, "约 25% vs 96% 的技能加载率", 8.2, MUTED, 500, "middle"))

    p.append(rect(392, 92, 328, 390, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(556, 118, "遵守失败 / Adherence failure", 13, ORANGE[3], 700, "middle"))
    p.append(text(556, 136, "技能加载了，但把条件过程当成字面脚本", 8.6, BODY, 500, "middle"))

    right = [
        ("技能成功加载", "turn 0：load_skill 合法", GREEN),
        ("读成“逐字脚本”", "直接运行 audiobook_script.py", ORANGE),
        ("第一步失败", "FileNotFoundError", RED),
        ("不尝试 fallback", "跳过 kokoro → edge-tts → ...", RED),
        ("静默放弃 → 失败", "task_complete: true，score 0.0", RED),
    ]
    for i, (title, sub, color) in enumerate(right):
        y = 154 + i * 60
        p.append(rect(408, y, 296, 46, color[1], color[2], rx=7))
        p.append(text(422, y + 19, title, 9.8, color[3], 700))
        p.append(text(422, y + 35, sub, 7.8, BODY, 500))
        if i < 4:
            p.append(line(556, y + 46, 556, y + 58, LINE, 1.4, marker="arrow"))

    p.append(text(556, 462, "HFR：Qwen3-235B 0.350 vs Opus 4.6 0.757", 8.8, ORANGE[3], 700, "middle"))
    p.append(text(556, 478, "加载率接近，但遵守率差一个量级", 8.2, MUTED, 500, "middle"))

    p.append(rect(40, 500, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 525, "一个断在动作协议层，一个断在长程执行层；都不是“读不懂”", 10.6, INK, 700, "middle"))
    p.append(footer("来源：论文 §4.3、图 7、附录 D.1；案例为 Qwen3-32B 在 SkillsBench 上的两条轨迹。", 560))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig09_scatter():
    w, h = 750, 560
    p = [header(
        w, h,
        "加载不等于使用",
        "SLR 测“有没有加载”，HFR 测“加载后有没有遵守”；气泡大小是 LPR",
    )]

    x0, y0 = 100, 120
    cw, ch = 570, 310
    chart_frame(p, x0, y0, cw, ch, 0, 1, 4)
    p.append(text(x0 + cw / 2, y0 + ch + 36, "SLR（技能加载率）", 9.4, MUTED, 600, "middle"))
    p.append(text(x0 - 58, y0 + ch / 2, "HFR（遵守率）", 9.4, MUTED, 600, "middle"))

    xmid = x0 + cw / 2
    ymid = ypos(y0, ch, 0, 1, 0.5)
    p.append(line(xmid, y0, xmid, y0 + ch, "#cbd5e1", 1.2, dashed=True))
    p.append(line(x0, ymid, x0 + cw, ymid, "#cbd5e1", 1.2, dashed=True))
    p.append(text(x0 + cw - 10, y0 + 20, "又加载又遵守", 8.6, GREEN[3], 600, "end"))
    p.append(text(x0 + cw - 10, y0 + ch - 12, "加载了但不遵守", 8.6, RED[3], 600, "end"))
    p.append(text(x0 + 10, y0 + ch - 12, "不加载、不遵守", 8.6, ORANGE[3], 600))
    p.append(text(x0 + 10, y0 + 20, "低加载、高遵守", 8.6, MUTED, 600))

    pts = [
        ("Qwen3-32B", 0.251, 0.142, 0.023, ORANGE[0]),
        ("GPT-OSS-120B", 0.446, 0.442, 0.040, GRAY[0]),
        ("Haiku 4.5", 0.794, 0.600, 0.099, TEAL[0]),
        ("Qwen3-235B", 0.961, 0.350, 0.022, RED[0]),
        ("Sonnet 4.6", 0.959, 0.730, 0.145, TEAL[0]),
        ("Opus 4.6", 0.957, 0.757, 0.177, TEAL[0]),
    ]
    for name, slr, hfr, lpr, color in pts:
        xx = x0 + slr * cw
        yy = ypos(y0, ch, 0, 1, hfr)
        r = 5 + lpr * 45
        p.append(dot(xx, yy, r, color, WHITE, 1.5))
        if name == "Opus 4.6":
            ox, oy, anchor = 0, -20, "middle"
        elif name == "Sonnet 4.6":
            ox, oy, anchor = -16, 24, "end"
        elif name == "Haiku 4.5":
            ox, oy, anchor = 0, 20, "middle"
        else:
            ox = -8 if slr > 0.8 else 9
            oy = 18 if hfr < 0.6 else -10
            anchor = "end" if ox < 0 else "start"
        p.append(text(xx + ox, yy + oy, name, 8.0, INK, 700, anchor))

    p.append(rect(100, 484, 570, 40, "#f8fafc", "#e2e8f0", rx=7))
    p.append(text(385, 505, "Qwen3-235B：SLR 0.961 ≈ Opus 0.957，但 HFR 0.350 vs 0.757，LPR 0.022 vs 0.177", 9.8, INK, 700, "middle"))
    p.append(text(385, 520, "气泡越大 = 加载后通过率越高；Qwen3-235B 的气泡明显小于 Opus", 8.4, MUTED, 500, "middle"))
    p.append(footer("来源：论文表 2（SkillsBench）；轨迹由 Claude Sonnet 4.6 作为 judge 评定。", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig10_drift():
    w, h = 750, 510
    p = [header(
        w, h,
        "遵守度在轨迹中漂移",
        "弱模型不是加载时读错，而是越往后越不按技能走",
    )]

    x0, y0 = 110, 120
    cw, ch = 560, 280
    chart_frame(p, x0, y0, cw, ch, 0, 1, 4)
    phases = ["技能加载后", "轨迹中点", "最终轮"]
    for i, name in enumerate(phases):
        xx = x0 + 40 + i * (cw - 80) / 2
        p.append(text(xx, y0 + ch + 34, name, 9.2, MUTED, 600, "middle"))

    series = [
        ("Qwen3-32B", [0.52, 0.22, 0.13], RED, "−0.39"),
        ("GPT-OSS-120B", [0.67, 0.48, 0.43], ORANGE, "−0.24"),
        ("Opus 4.6", [0.89, 0.79, 0.80], TEAL, "−0.09"),
    ]
    for name, vals, color, drift in series:
        coords = []
        for i, v in enumerate(vals):
            xx = x0 + 40 + i * (cw - 80) / 2
            yy = ypos(y0, ch, 0, 1, v)
            coords.append((xx, yy))
        p.append(polyline(coords, color[0], 2.4))
        for i, (xx, yy) in enumerate(coords):
            p.append(dot(xx, yy, 4.2, color[0], WHITE, 1.5))
            p.append(text(xx, yy - 10, f"{vals[i]:.2f}", 7.8, color[3], 700, "middle"))
        p.append(text(coords[-1][0] + 14, coords[-1][1] + 4, f"{name}  {drift}", 8.4, color[3], 700))

    p.append(rect(40, 420, 670, 44, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 440, "弱模型的漂移约是强模型的 4.3 倍（0.39 / 0.09）", 10.4, RED[3], 700, "middle"))
    p.append(text(375, 456, "论文的概括是“超过四倍”；这支持长程指令遵循瓶颈，而不是一次性的加载误读", 8.6, MUTED, 500, "middle"))

    p.append(footer("来源：论文表 3、附录 D.4；分数由独立的 phase-adherence judge 评定。", 500))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig05_flink():
    w, h = 750, 540
    p = [header(
        w, h,
        "flink-query：9B 与 Opus 写出程序同构的技能",
        "同一个 Opus 4.6 agent，三种 evolver 条件",
    )]

    cols = [
        (30, "无 evolver", "无", "从零写配方", ["漏掉 FINISH 过滤", "未完成 job 混入", "只拿到 0.67"], RED),
        (270, "Qwen3.5-9B evolver", "flink-query（9B）", "五步程序", [
            "过滤 SUBMIT", "过滤 FINISH", "每个 SUBMIT 单独计数", "输出 (jobId, count)", "10 分钟 session window",
        ], GREEN),
        (510, "Opus 4.6 evolver", "flink-query（Opus）", "五步程序", [
            "过滤 SUBMIT", "过滤 FINISH", "每个 SUBMIT 单独计数", "输出 (jobId, count)", "10 分钟 session window",
        ], GREEN),
    ]
    for x, title, loaded, sub, steps, color in cols:
        p.append(rect(x, 92, 210, 336, color[1], color[2], rx=10))
        p.append(text(x + 105, 118, title, 10.6, color[3], 700, "middle"))
        p.append(text(x + 105, 138, f"Loaded: {loaded}", 8.0, BODY, 500, "middle"))
        p.append(text(x + 105, 160, sub, 8.8, color[3], 700, "middle"))
        for i, s in enumerate(steps):
            p.append(text(x + 16, 186 + i * 22, f"{i+1}. {s}" if sub == "五步程序" else f"· {s}", 8.0, BODY, 500))

        score = "0.67" if color is RED else "1.0"
        p.append(rect(x + 44, 356, 122, 46, WHITE, color[2], rx=8))
        p.append(text(x + 105, 376, "得分", 7.6, MUTED, 500, "middle"))
        p.append(text(x + 105, 394, score, 15, color[3], 700, "middle"))

    p.append(text(375, 300, "程序同构", 8.0, PURPLE[3], 700, "middle"))
    p.append(line(240, 290, 270, 290, PURPLE[0], 1.2, dashed=True))
    p.append(line(480, 290, 510, 290, PURPLE[0], 1.2, dashed=True))

    p.append(rect(40, 444, 670, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 464, "差别只在实现表面：9B 用手动批式切分（~3,300 字符），Opus 用 KeyedProcessFunction（~3,800 字符）", 8.8, INK, 600, "middle"))
    p.append(text(375, 480, "下游通过率相同：都是 1.0", 9.4, GREEN[3], 700, "middle"))

    p.append(footer("来源：论文 §4.2、图 4、附录 C.2；案例为 SkillsBench 的 flink-query。", 530))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 520
    p = [header(
        w, h,
        "三条设计启示",
        "把能力预算花在“用”的那一侧",
    )]

    cards_data = [
        ("预算给 agent", BLUE, [
            "evolver 侧差距 ≤3.1 pp",
            "agent 基座差距 18.6–35.2 pp",
            "先换 solver，再换 evolver",
            "9B evolver 已能写出",
            "程序同构的技能",
        ]),
        ("训练 invocation", PURPLE, [
            "SLR 25.1% vs 约 96%",
            "多键动作被格式门拒绝",
            "load_skill 当一等动作",
            "严格单动作 schema",
            "训练“格式合法”的调用",
        ]),
        ("强化长程遵守", TEAL, [
            "漂移 −0.39 vs −0.09",
            "Qwen3-32B 0.52→0.13",
            "长轨迹训练",
            "过程奖励 + 中途检查点",
            "条件分支与失败恢复",
        ]),
    ]
    for i, (title, color, body) in enumerate(cards_data):
        x = 30 + i * 238
        p.append(rect(x, 96, 216, 330, color[1], color[2], rx=10))
        p.append(rect(x, 96, 216, 8, color[0], None, rx=4))
        p.append(text(x + 108, 132, title, 14, color[3], 700, "middle"))
        for j, row in enumerate(body):
            p.append(dot(x + 22, 170 + j * 42, 2.8, color[0], WHITE, 1))
            p.append(text(x + 34, 174 + j * 42, row, 9.4, BODY, 500))

    p.append(rect(40, 448, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 473, "写复盘可以便宜，打比赛必须强", 12, INK, 700, "middle"))
    p.append(footer("来源：论文 §4.3、§5；第三条中的训练手段是本文对论文建议的展开。", 510))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 560
    p = [header(
        w, h,
        "证据边界",
        "受控设置下的能力拆分，不是所有模型、所有 artifact 的通用定律",
    )]

    p.append(rect(30, 94, 330, 330, GREEN[1], GREEN[2], rx=10))
    p.append(text(195, 122, "论文已支持", 14, GREEN[3], 700, "middle"))
    supported = [
        "7 个模型 × 3 个基准：updating 无单调规模效应",
        "最好与最差 evolver 的 Δ_update ≤3.1 pp",
        "benefit 在 SWE / MCP 上非单调",
        "弱端低收益 = 激活失败 + 遵守失败",
        "遵守度随轨迹漂移，弱模型更陡",
        "能力预算应优先给 task-solving agent",
    ]
    for i, s in enumerate(supported):
        p.append(dot(50, 158 + i * 40, 2.6, GREEN[0], WHITE, 1))
        p.append(text(62, 162 + i * 40, s, 9.0, BODY, 500))

    p.append(rect(390, 94, 330, 330, RED[1], RED[2], rx=10))
    p.append(text(555, 122, "尚未建立", 14, RED[3], 700, "middle"))
    unsupported = [
        "任意模型家族、规模、训练配方",
        "任意 artifact 类型（工具、代码 harness）",
        "权重更新 / RL / 混合适应",
        "跨分布泛化（in-situ 不是独立测试集）",
        "统计显著性（无置信区间）",
        "换 prompt / 换预算后仍成立",
    ]
    for i, s in enumerate(unsupported):
        p.append(dot(410, 158 + i * 40, 2.6, RED[0], WHITE, 1))
        p.append(text(422, 162 + i * 40, s, 9.0, BODY, 500))

    p.append(rect(40, 446, 670, 58, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 468, "最稳的读法：在冻结权重 + 可编辑 harness 的设定下，", 9.8, INK, 600, "middle"))
    p.append(text(375, 484, "更新能力与受益能力跟随基座能力的方式不同；瓶颈在“用”，不在“写”。", 9.8, INK, 600, "middle"))
    p.append(text(375, 499, "不要把“≤3.1 pp”读成“evolver 不重要”，也不要把“非单调”读成“所有基准都如此”。", 8.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5–§6、表 1–表 6、附录 D；图 12 为本文总结。", 550))
    return "".join(p)


# ------------------------------------------------------------------ main
FIGURES = [
    ("fig01-two-capabilities", fig01),
    ("fig02-metrics", fig02),
    ("fig03-experimental-grid", fig03),
    ("fig04-updating-flat", fig04),
    ("fig05-flink-case", fig05_flink),
    ("fig06-agent-gap", fig06_gap),
    ("fig07-benefit-nonmonotonic", fig07_benefit),
    ("fig08-two-failure-modes", fig08_failures),
    ("fig09-activation-adherence", fig09_scatter),
    ("fig10-phase-drift", fig10_drift),
    ("fig11-design-implications", fig11),
    ("fig12-evidence-boundary", fig12),
]


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGURES:
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
