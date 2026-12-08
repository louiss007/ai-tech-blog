#!/usr/bin/env python3
"""Generate the eleven diagrams for the SoL-Pi article.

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

GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
NVIDIA = "#76b900"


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


def star(x, y, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{x + rr * math.cos(ang):.2f},{y + rr * math.sin(ang):.2f}")
    return (
        f'<polygon points="{" ".join(pts)}" fill="{fill}" '
        f'stroke="{WHITE}" stroke-width="1.5"/>'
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
    {text(width / 2, 40, title, 22, INK, 700, "middle")}
    {text(width / 2, 64, subtitle, 12.2, MUTED, 400, "middle")}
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
    p.append(text(x + w / 2, y + (h / 2 - 2 if sub else h / 2 + 4), label, label_size, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, BODY, 500, "middle"))


def bullet(p, x, y, value, size=10.2, color=BODY, step=19):
    p.append(dot(x, y - 3, 2.3, color, WHITE, 1))
    p.append(text(x + 10, y, value, size, BODY, 500))


def pill(p, x, y, w, h, label, color, size=9.6):
    p.append(rect(x, y, w, h, color[1], color[2], rx=h / 2))
    p.append(text(x + w / 2, y + h / 2 + 3.4, label, size, color[3], 600, "middle"))


def axis(p, x, y, w, h, xmin, xmax, ymin, ymax, xticks, yticks, xlabel, ylabel,
         xfmt=lambda v: f"{v:g}", yfmt=lambda v: f"{v:g}"):
    p.append(line(x, y, x, y + h, LINE, 1.4))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    for i in range(yticks + 1):
        v = ymin + (ymax - ymin) * i / yticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 8, yy + 3, yfmt(v), 8.4, MUTED, 400, "end"))
    for i in range(xticks + 1):
        v = xmin + (xmax - xmin) * i / xticks
        xx = x + (v - xmin) / (xmax - xmin) * w
        p.append(line(xx, y + h, xx, y + h + 4, LINE, 1))
        p.append(text(xx, y + h + 16, xfmt(v), 8.4, MUTED, 400, "middle"))
    p.append(text(x + w / 2, y + h + 34, xlabel, 10, MUTED, 500, "middle"))
    p.append(
        f'<text x="{x - 48}" y="{y + h / 2}" font-size="10" fill="{MUTED}" '
        f'font-weight="500" text-anchor="middle" '
        f'transform="rotate(-90 {x - 48} {y + h / 2})">{esc(ylabel)}</text>'
    )


def xpos(x, w, xmin, xmax, v):
    return x + (v - xmin) / (xmax - xmin) * w


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 630
    p = [header(
        w, h,
        "SoL-Pi：把 harness 改进本身变成可扩展的自动研究",
        "研究环境 → 自动研究循环 → 四个幸存机制 → 合并、冻结、held-out 评估",
    )]

    # left environments
    p.append(rect(28, 88, 190, 212, GRAY[1], GRAY[2], rx=10))
    p.append(text(44, 112, "研究环境", 13, INK, 700))
    for i, (name, sub) in enumerate([
        ("GitHub issue–PR", "495 个仓库任务"),
        ("可执行 verifier", "40 个合成任务"),
        ("公共仓库 / 环境", "真实软件变更"),
    ]):
        y = 128 + i * 48
        p.append(rect(42, y, 162, 38, WHITE, GRAY[2], rx=7))
        p.append(text(54, y + 16, name, 10.4, BODY, 600))
        p.append(text(54, y + 30, sub, 8.8, MUTED, 500))
    pill(p, 52, 278, 142, 20, "535 个可执行环境", GREEN, 9.2)

    # center loop
    p.append(rect(240, 88, 270, 212, GREEN[1], GREEN[2], rx=10))
    p.append(text(375, 112, "Auto-Research Loop", 13, GREEN[3], 700, "middle"))
    steps = [
        (254, 126, "Rollouts", "执行轨迹"),
        (346, 126, "Map–Reduce", "多轨迹分析"),
        (438, 126, "Proposal", "一个机制"),
        (438, 208, "Validation", "训练集筛查"),
        (346, 208, "Review", "独立审查"),
        (254, 208, "Implement", "Ralph Loop"),
    ]
    for x, y, label, sub in steps:
        arrow_box(p, x, y, 84, 58, label, sub, GREEN, 10.2, 8.4)
    p.append(line(338, 155, 344, 155, GREEN[0], 1.6, marker="arrow-green"))
    p.append(line(430, 155, 436, 155, GREEN[0], 1.6, marker="arrow-green"))
    p.append(line(480, 184, 480, 204, GREEN[0], 1.6, marker="arrow-green"))
    p.append(line(522, 237, 438, 237, GREEN[0], 1.6, marker="arrow-green"))
    p.append(line(430, 237, 340, 237, GREEN[0], 1.6, marker="arrow-green"))
    p.append(line(296, 208, 296, 184, GREEN[0], 1.6, marker="arrow-green"))
    p.append(text(375, 286, "独立、可丢弃的 lineage；失败不影响其他候选", 8.8, MUTED, 500, "middle"))

    # right mechanisms
    p.append(rect(532, 88, 190, 212, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(548, 112, "4 个幸存机制", 13, ORANGE[3], 700))
    for i, (name, sub) in enumerate([
        ("Action Fusion", "编辑 + 跟进命令"),
        ("Online Compact", "计划步边界压缩"),
        ("ObservationPack", "大输出句柄"),
        ("Evidence Reducer", "日志 → 验证收据"),
    ]):
        y = 124 + i * 38
        p.append(rect(546, y, 162, 32, WHITE, ORANGE[2], rx=6))
        p.append(text(556, y + 14, name, 9.8, ORANGE[3], 700))
        p.append(text(556, y + 26, sub, 8.2, BODY, 500))
    p.append(line(500, 194, 528, 194, LINE, 1.6, marker="arrow"))
    p.append(text(514, 186, "保留", 8.4, MUTED, 600, "middle"))
    pill(p, 546, 276, 162, 18, "merge + freeze → held-out", GREEN, 8.0)

    # arrows into loop
    p.append(line(221, 194, 236, 194, LINE, 1.6, marker="arrow"))

    # results band
    p.append(rect(28, 322, 694, 206, "#f8fafc", GRID, rx=10))
    p.append(text(44, 348, "EdgeBench 结果（GPT-5.6 Sol，Efficiency 工作点）", 13, INK, 700))
    tiles = [
        (44, "Recorded tokens", "2.15 B → 1.10 B", "−49.0%", GREEN),
        (275, "API cost", "$1,339 → $894", "−33.2%", GREEN),
        (506, "Average score", "44.8 → 42.0", "Pi 的 93.7%", BLUE),
    ]
    for x, label, value, delta, color in tiles:
        p.append(rect(x, 362, 216, 86, WHITE, color[2], rx=8))
        p.append(text(x + 14, 384, label, 9.4, MUTED, 600))
        p.append(text(x + 14, 410, value, 17, color[3], 700))
        p.append(text(x + 14, 434, delta, 10.4, color[0], 600))
    p.append(text(44, 478, "Opus 5 零样本迁移：tokens −44.7%，API cost −33.5%，score 为 Pi 的 94.3%。", 10.4, BODY, 500))
    p.append(text(44, 500, "相对原生 harness：对 Codex 省 50.0% API cost，对 Claude Code 省 54.3%。", 10.4, BODY, 500))
    p.append(text(44, 518, "注意：Efficiency 点用约 6% 的分数换约三分之一成本；Performance 点则用更少 token 换更高分。", 9.2, MUTED, 500))
    p.append(text(375, 566, "贡献不是某个 prompt，而是一条可复现的搜索流程 + 四个可组合的机制。", 10.8, INK, 600, "middle"))

    p.append(footer("示意图；数字来自论文表 1、表 2 与图 1(b)。", 606))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 600
    p = [header(
        w, h,
        "RSI 真正的瓶颈：每次尝试都要付 token",
        "harness 层的递归自我改进，成本会随尝试次数与轨迹长度一起放大",
    )]

    # loop panel
    p.append(rect(28, 88, 448, 236, GRAY[1], GRAY[2], rx=10))
    p.append(text(44, 112, "递归自我改进的执行循环", 13, INK, 700))
    arrow_box(p, 52, 132, 120, 56, "Harness H_t", "冻结模型 + 可编辑层", BLUE, 10.4, 8.2)
    arrow_box(p, 200, 132, 120, 56, "Rollouts", "长轨迹 / 工具调用", TEAL, 10.4, 8.2)
    arrow_box(p, 348, 132, 110, 56, "研究 AI", "读轨迹、提假设", PURPLE, 10.4, 8.2)
    arrow_box(p, 200, 218, 120, 56, "Proposal", "候选 harness", ORANGE, 10.4, 8.2)
    arrow_box(p, 52, 218, 120, 56, "H_{t+1}", "保留 / 修订 / 丢弃", GREEN, 10.4, 8.2)
    p.append(line(172, 160, 196, 160, LINE, 1.6, marker="arrow"))
    p.append(line(320, 160, 344, 160, LINE, 1.6, marker="arrow"))
    p.append(polyline([(403, 188), (403, 246), (324, 246)], LINE, 1.6, marker="arrow"))
    p.append(line(320, 246, 176, 246, LINE, 1.6, marker="arrow"))
    p.append(line(130, 218, 130, 192, LINE, 1.6, marker="arrow"))
    p.append(text(296, 300, "每一轮都要跑大量 agent–环境交互；候选越差，浪费越大", 9.2, MUTED, 500, "middle"))

    # routes panel
    p.append(rect(492, 88, 230, 236, GREEN[1], GREEN[2], rx=10))
    p.append(text(506, 112, "四条降本路线", 13, GREEN[3], 700))
    routes = [
        ("更快 kernel / 服务", "降低每 token 价格", GRAY),
        ("量化 / 压缩", "降低模型成本", GRAY),
        ("更便宜的模型", "路由到小模型", GRAY),
        ("Harness 层（本文）", "减少无效 token", GREEN),
    ]
    for i, (name, sub, color) in enumerate(routes):
        y = 126 + i * 42
        p.append(rect(506, y, 202, 34, WHITE, color[2], rx=6))
        p.append(text(517, y + 14, name, 9.6, color[3], 700))
        p.append(text(517, y + 27, sub, 8.2, BODY, 500))
    p.append(text(506, 312, "不改权重，改模型与环境之间的交互。", 9.2, GREEN[3], 600))

    # three bottom cards
    cards = [
        (28, "陷阱：拟合任务，而不是学到机制", [
            "evolve 分数上涨",
            "held-out 收益很小",
            "甚至低于起点",
            "三种耦合：拟合 / 噪声 / 复杂度",
        ], ORANGE),
        (261, "答案 1：隔离验证", [
            "候选与验收规则先冻结",
            "held-out 结果不回流",
            "失败只拒绝，不修补",
            "11 个验收 / 40 个最终评估",
        ], BLUE),
        (494, "答案 2：广度 + 能力下限", [
            "152 个方向并行探索",
            "便宜不能靠少干活",
            "每个机制都要过能力门",
            "152 → 4，转化率约 2.6%",
        ], GREEN),
    ]
    for x, title, rows, color in cards:
        p.append(rect(x, 350, 228, 160, color[1], color[2], rx=10))
        p.append(rect(x, 350, 228, 5, color[0], None, rx=2))
        p.append(text(x + 16, 380, title, 12.2, color[3], 700))
        yy = 406
        for row in rows:
            bullet(p, x + 16, yy, row, 9.8, color[0])
            yy += 24

    p.append(text(375, 546, "SoL-Pi 的核心不是“让 agent 自己改自己”，而是“让搜索过程在隔离的验证下规模化”。", 11, INK, 600, "middle"))
    p.append(footer("示意图；问题设定与三个设计原则据论文第 1、2 节归纳。", 584))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 660
    p = [header(
        w, h,
        "宽 → 深：152 个方向，最后只有 4 个机制留下",
        "外层扩大假设覆盖，内层把少数候选实现、审查、硬化；失败 lineage 不影响其他 lineage",
    )]

    # idea pool
    p.append(rect(28, 88, 694, 92, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(44, 112, "152 个提案方向 · 6 个家族", 13, PURPLE[3], 700))
    fams = [
        ("Context", "24"),
        ("Progress", "26"),
        ("Tools", "26"),
        ("Delegation", "15"),
        ("Prompt / policy", "15"),
        ("Improvement / eval", "46"),
    ]
    for i, (name, count) in enumerate(fams):
        x = 44 + (i % 3) * 224
        y = 124 + (i // 3) * 26
        p.append(rect(x, y, 208, 22, WHITE, PURPLE[2], rx=5))
        p.append(text(x + 10, y + 15, name, 9.2, BODY, 600))
        p.append(text(x + 194, y + 15, count, 9.6, PURPLE[3], 700, "end"))

    # oracle
    p.append(rect(28, 196, 694, 46, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(44, 220, "Oracle Analysis", 10.6, ORANGE[3], 700))
    p.append(text(142, 220, "先看已有轨迹，估算可避免的工作；没有具体 overhead 的方向不分配 rollout 预算。", 9.6, BODY, 500))

    # lineages
    p.append(text(44, 274, "独立 lineage（每个实验复制一份可丢弃的 skill 模板）", 11.2, INK, 700))
    for i, label in enumerate(["Lineage A", "Lineage B", "Lineage C"]):
        x = 28 + i * 236
        p.append(rect(x, 288, 220, 142, GRAY[1], GRAY[2], rx=9, dashed=True))
        p.append(text(x + 12, 310, label, 10.2, GRAY[3], 700))
        steps = [
            ("Implement", "Ralph Loop，直到完成标准"),
            ("Review", "独立审查，失败则返修"),
            ("Validate", "训练集筛查"),
        ]
        yy = 324
        for name, sub in steps:
            p.append(rect(x + 12, yy, 196, 30, WHITE, GRAY[2], rx=5))
            p.append(text(x + 22, yy + 13, name, 9.2, BODY, 700))
            p.append(text(x + 22, yy + 25, sub, 7.8, MUTED, 500))
            yy += 34
        p.append(line(x + 110, 354, x + 110, 358, LINE, 1.2, marker="arrow"))
        p.append(line(x + 110, 388, x + 110, 392, LINE, 1.2, marker="arrow"))

    # map-reduce callout
    p.append(rect(28, 446, 330, 54, TEAL[1], TEAL[2], rx=8))
    p.append(text(42, 468, "Map–Reduce 分析", 10.2, TEAL[3], 700))
    p.append(text(42, 486, "每条轨迹一个 analyzer；reducer 汇总成候选级证据，喂给下一轮提案。", 8.6, BODY, 500))
    p.append(rect(392, 446, 330, 54, BLUE[1], BLUE[2], rx=8))
    p.append(text(406, 468, "广度 × 深度", 10.2, BLUE[3], 700))
    p.append(text(406, 486, "广度 = 更多隔离 loop；深度 = 同一 loop 反复实现、审查、验证。", 8.6, BODY, 500))

    # survivors
    p.append(text(44, 532, "4 个幸存机制", 11.2, INK, 700))
    survivors = [
        ("Action Fusion", "编辑 + 跟进命令", GREEN),
        ("Online Compact", "计划步边界压缩", GREEN),
        ("ObservationPack", "大输出句柄", GREEN),
        ("Evidence Reducer", "日志 → 验证收据", GREEN),
    ]
    for i, (name, sub, color) in enumerate(survivors):
        x = 28 + i * 178
        p.append(rect(x, 544, 166, 52, color[1], color[2], rx=8))
        p.append(text(x + 10, 566, name, 9.8, color[3], 700))
        p.append(text(x + 10, 583, sub, 8.4, BODY, 500))
    p.append(text(375, 616, "merge + freeze → held-out 评估", 9.0, MUTED, 600, "middle"))

    p.append(text(375, 636, "152 → 4 的转化率约 2.6%；论文明确：这些计数只描述搜索规模，不构成 scaling law。", 9.6, MUTED, 500, "middle"))
    p.append(footer("示意图；家族计数来自项目页，机制筛选流程据论文第 2.2 节。", 652))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 500
    p = [header(
        w, h,
        "535 个搜索环境，与 EdgeBench 严格隔离",
        "搜索环境用于发现机制；EdgeBench 只在候选冻结后使用，结果不回流",
    )]

    # repository family
    p.append(rect(28, 88, 270, 164, BLUE[1], BLUE[2], rx=10))
    p.append(text(44, 112, "仓库派生：495 个", 13, BLUE[3], 700))
    for i, row in enumerate([
        "GitHub issue–PR 对",
        "恢复到修复前 commit",
        "PR 与回归测试隐藏",
        "测试必须 fail → pass",
    ]):
        bullet(p, 44, 138 + i * 25, row, 9.8, BLUE[0])

    # verifier family
    p.append(rect(28, 266, 270, 164, TEAL[1], TEAL[2], rx=10))
    p.append(text(44, 290, "Verifier 驱动：40 个", 13, TEAL[3], 700))
    for i, row in enumerate([
        "先写可执行 verifier",
        "再围绕它构造环境",
        "允许多条正确路径",
        "Terminal-Bench-2 风格接口",
    ]):
        bullet(p, 44, 316 + i * 25, row, 9.8, TEAL[0])

    # center
    p.append(rect(328, 150, 128, 168, GREEN[1], GREEN[2], rx=10))
    p.append(text(392, 178, "535", 26, GREEN[3], 700, "middle"))
    p.append(text(392, 200, "个搜索环境", 10.4, GREEN[3], 600, "middle"))
    p.append(text(392, 226, "Mechanism", 10.4, BODY, 600, "middle"))
    p.append(text(392, 242, "search", 10.4, BODY, 600, "middle"))
    p.append(text(392, 276, "只在开发环境上", 8.4, MUTED, 500, "middle"))
    p.append(text(392, 290, "获得反馈", 8.4, MUTED, 500, "middle"))
    p.append(line(298, 170, 324, 200, LINE, 1.5, marker="arrow"))
    p.append(line(298, 348, 324, 290, LINE, 1.5, marker="arrow"))

    # freeze and held-out
    p.append(line(474, 96, 474, 448, RED[0], 1.6, dashed=True))
    p.append(text(474, 84, "FREEZE", 9.2, RED[3], 700, "middle"))
    p.append(rect(500, 150, 222, 168, GRAY[1], GRAY[2], rx=10))
    p.append(text(516, 176, "EdgeBench 51 个公开任务", 11.4, GRAY[3], 700))
    p.append(text(516, 200, "11 个：单向验收冻结候选", 9.6, BODY, 500))
    p.append(text(516, 220, "40 个：最终泛化评估", 9.6, BODY, 500))
    p.append(text(516, 246, "任务、verifier、反馈", 9.2, MUTED, 500))
    p.append(text(516, 262, "都不参与搜索", 9.2, MUTED, 500))
    p.append(line(456, 234, 496, 234, LINE, 1.5, marker="arrow"))
    p.append(text(476, 226, "冻结后", 8.2, MUTED, 600, "middle"))

    # no feedback
    p.append(polyline([(500, 300), (476, 300), (476, 360), (456, 360)], RED[0], 1.4, dashed=True))
    p.append(line(486, 336, 506, 356, RED[0], 2))
    p.append(line(506, 336, 486, 356, RED[0], 2))
    p.append(text(530, 340, "结果不回流", 8.8, RED[3], 600))
    p.append(text(530, 356, "失败只拒绝", 8.8, RED[3], 600))

    p.append(text(375, 456, "这样 held-out 分数才是真正的迁移证据，而不是“搜索时已经见过的答案”。", 10.6, INK, 600, "middle"))
    p.append(footer("示意图；数字与隔离规则来自论文第 2.3、2.5 节。", 484))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 790
    p = [header(
        w, h,
        "四个机制，分别作用于 agent 循环的四个位置",
        "共同目标：减少重复工作，同时保留后续决策所需的信息与证据",
    )]

    # panel A
    x, y, pw, ph = 28, 88, 340, 328
    p.append(rect(x, y, pw, ph, GREEN[1], GREEN[2], rx=10))
    p.append(text(x + 16, y + 26, "A · Action Fusion", 13, GREEN[3], 700))
    p.append(text(x + 16, y + 46, "编辑与跟进命令合成一次工具调用", 9.4, MUTED, 500))
    p.append(text(x + 16, y + 74, "Baseline：3 次 API 调用", 9.2, BODY, 700))
    base = [
        (x + 16, y + 84, "Edit / Write"),
        (x + 130, y + 84, "Read result"),
        (x + 244, y + 84, "Run cmd"),
    ]
    for bx, by, label in base:
        p.append(rect(bx, by, 82, 34, WHITE, GRAY[2], rx=6))
        p.append(text(bx + 41, by + 21, label, 8.4, BODY, 600, "middle"))
    for bx in (x + 98, x + 212):
        p.append(line(bx, y + 101, bx + 26, y + 101, LINE, 1.3, marker="arrow"))
    p.append(text(x + 16, y + 142, "Fused：2 次 API 调用", 9.2, GREEN[3], 700))
    p.append(rect(x + 16, y + 152, 196, 36, WHITE, GREEN[2], rx=6))
    p.append(text(x + 26, y + 174, "Edit / Write + then_run", 8.8, GREEN[3], 700))
    p.append(rect(x + 228, y + 152, 96, 36, WHITE, GREEN[2], rx=6))
    p.append(text(x + 276, y + 174, "一个 observation", 7.8, BODY, 600, "middle"))
    p.append(line(x + 212, y + 170, x + 224, y + 170, GREEN[0], 1.3, marker="arrow-green"))
    p.append(text(x + 16, y + 210, "省 1 次模型往返；需要检查修改结果的命令仍分开。", 8.6, BODY, 500))
    p.append(rect(x + 16, y + 228, 308, 54, WHITE, GREEN[2], rx=7))
    p.append(text(x + 28, y + 248, "案例：oracle 估计 12.3% 跨轮转换可融合", 8.6, GREEN[3], 600))
    p.append(text(x + 28, y + 264, "全触发反事实：−149 turns / −3.74M tokens", 8.6, BODY, 500))
    p.append(text(x + 28, y + 278, "（投影，不是实测重跑）", 8, MUTED, 500))

    # panel B
    x = 382
    p.append(rect(x, y, pw, ph, BLUE[1], BLUE[2], rx=10))
    p.append(text(x + 16, y + 26, "B · Online Context Compact", 13, BLUE[3], 700))
    p.append(text(x + 16, y + 46, "在计划步完成时，算一笔压缩的经济账", 9.4, MUTED, 500))
    # staircase
    sx, sy, sw, sh = x + 22, y + 70, 290, 120
    p.append(line(sx, sy + sh, sx + sw, sy + sh, LINE, 1.2))
    p.append(line(sx, sy, sx, sy + sh, LINE, 1.2))
    pts = [(sx, sy + sh), (sx, sy + 92), (sx + 62, sy + 92), (sx + 62, sy + 68),
           (sx + 126, sy + 68), (sx + 126, sy + 44), (sx + 190, sy + 44),
           (sx + 190, sy + 22), (sx + 258, sy + 22)]
    p.append(polyline(pts, BLUE[0], 2))
    for xx, yy in [(sx + 62, sy + 92), (sx + 126, sy + 68), (sx + 190, sy + 44)]:
        p.append(dot(xx, yy, 4, BLUE[0]))
    p.append(text(sx + 4, sy - 6, "context", 8, MUTED, 500))
    p.append(text(sx + sw - 6, sy + sh - 8, "时间 →", 8, MUTED, 500, "end"))
    p.append(text(sx + 66, sy + 86, "计划步完成", 7.8, BLUE[3], 600))
    # gate box
    p.append(rect(x + 16, y + 202, 308, 54, WHITE, BLUE[2], rx=7))
    p.append(text(x + 28, y + 222, "成本门：预计输入节省 > 缓存重写成本？", 8.8, BLUE[3], 700))
    p.append(text(x + 28, y + 238, "越往后压缩，未回收的重写成本越高，要求的边际越大。", 8.2, BODY, 500))
    p.append(text(x + 28, y + 250, "接近窗口上限时，即使不划算也要压缩。", 8.2, MUTED, 500))
    p.append(text(x + 16, y + 276, "触发点：update_plan 的完成边界，而不是固定 token 阈值。", 8.6, BODY, 500))
    p.append(text(x + 16, y + 294, "实现按 cache-write/read 价格比估算；默认比例 12.5。", 8.2, MUTED, 500))

    # panel C
    x, y = 28, 434
    p.append(rect(x, y, pw, ph, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(x + 16, y + 26, "C · ObservationPack", 13, ORANGE[3], 700))
    p.append(text(x + 16, y + 46, "大输出不再每次请求都完整重放", 9.4, MUTED, 500))
    p.append(text(x + 16, y + 72, "一次大结果（> 10 KiB）的生命周期", 8.8, BODY, 700))
    # timeline
    p.append(line(x + 22, y + 104, x + 316, y + 104, LINE, 1.4))
    for i, label in enumerate(["第 1 次", "第 2 次", "第 3 次", "之后"]):
        xx = x + 34 + i * 92
        p.append(dot(xx, y + 104, 4, ORANGE[0]))
        p.append(text(xx, y + 122, label, 8, MUTED, 500, "middle"))
    p.append(rect(x + 20, y + 132, 178, 44, WHITE, ORANGE[2], rx=6))
    p.append(text(x + 30, y + 150, "前两次：完整结果", 8.6, ORANGE[3], 700))
    p.append(text(x + 30, y + 165, "保留原文与语义", 8, BODY, 500))
    p.append(rect(x + 208, y + 132, 112, 44, WHITE, ORANGE[2], rx=6))
    p.append(text(x + 218, y + 150, "第三次起：句柄", 8.6, ORANGE[3], 700))
    p.append(text(x + 218, y + 165, "+ 大小 + 头尾摘录", 8, BODY, 500))
    p.append(text(x + 16, y + 200, "句柄可精确召回原始分页；小结果不变。", 8.6, BODY, 500))
    p.append(text(x + 16, y + 218, "实现：头 2,048 B + 尾 1,536 B，两次完整发送；", 8.2, MUTED, 500))
    p.append(text(x + 16, y + 232, "315 行、两个 hook、fail-open。", 8.2, MUTED, 500))
    p.append(rect(x + 16, y + 248, 308, 42, WHITE, ORANGE[2], rx=7))
    p.append(text(x + 28, y + 266, "配对 A/B：账单 −23.58%，单次响应成本 −23.73%", 8.4, ORANGE[3], 600))
    p.append(text(x + 28, y + 280, "响应数仅 +0.20%：省的是“每次更便宜”，不是“少做事”", 8, BODY, 500))

    # panel D
    x = 382
    p.append(rect(x, y, pw, ph, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(x + 16, y + 26, "D · Evidence-Preserving Reducer", 13, PURPLE[3], 700))
    p.append(text(x + 16, y + 46, "把读长日志这件事，交给便宜模型 + 确定性校验", 9.4, MUTED, 500))
    p.append(rect(x + 16, y + 64, 140, 52, WHITE, PURPLE[2], rx=7))
    p.append(text(x + 26, y + 84, "build / test log", 8.8, BODY, 700))
    p.append(text(x + 26, y + 100, "≥ 4 KiB，白名单命令", 7.8, MUTED, 500))
    p.append(rect(x + 176, y + 64, 148, 52, WHITE, PURPLE[2], rx=7))
    p.append(text(x + 186, y + 84, "归档原文", 8.8, BODY, 700))
    p.append(text(x + 186, y + 100, "便宜模型抽证据 → receipt", 7.8, MUTED, 500))
    p.append(line(x + 156, y + 90, x + 172, y + 90, LINE, 1.3, marker="arrow"))
    p.append(rect(x + 16, y + 130, 308, 58, WHITE, PURPLE[2], rx=7))
    p.append(text(x + 28, y + 150, "确定性 verifier", 8.8, PURPLE[3], 700))
    p.append(text(x + 28, y + 166, "schema · source hash · exit status · exact quotes · size", 7.8, BODY, 500))
    p.append(text(x + 28, y + 180, "任何一项失败 → 回退原始日志", 7.8, BODY, 500))
    p.append(line(x + 170, y + 116, x + 170, y + 126, LINE, 1.3, marker="arrow"))
    p.append(rect(x + 16, y + 202, 148, 40, GREEN[1], GREEN[2], rx=6))
    p.append(text(x + 26, y + 220, "Pass → 验证收据", 8.6, GREEN[3], 700))
    p.append(text(x + 26, y + 233, "主 agent 只读收据", 7.8, BODY, 500))
    p.append(rect(x + 176, y + 202, 148, 40, RED[1], RED[2], rx=6))
    p.append(text(x + 186, y + 220, "Fail → 原始结果", 8.6, RED[3], 700))
    p.append(text(x + 186, y + 233, "凭证可疑 / 无压缩也回退", 7.4, BODY, 500))
    p.append(text(x + 16, y + 264, "顺序：Reducer 先处理，ObservationPack 识别收据标记后跳过。", 8.2, BODY, 500))
    p.append(text(x + 16, y + 280, "主 agent 保留诊断与行动选择；便宜模型只做证据提取。", 8.2, MUTED, 500))

    p.append(text(375, 780, "四个机制作用在“编辑 → 输出 → 上下文 → 阅读”四个阶段；组合后互补，而不是互相替代。", 9.6, MUTED, 500, "middle"))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 470
    p = [header(
        w, h,
        "成本—分数平面：两个工作点，两种取舍",
        "EdgeBench 平均分 vs API 等价成本；越靠左上越好",
    )]

    def panel(x, title, pts, pi):
        p.append(rect(x, 88, 340, 320, "#f8fafc", GRID, rx=10))
        p.append(text(x + 170, 112, title, 11.4, INK, 700, "middle"))
        ax, ay, aw, ah = x + 56, 128, 258, 230
        axis(p, ax, ay, aw, ah, 32, 52, 600, 2700, 4, 3,
             "EdgeBench 平均分 ↑", "API cost ($) ↓",
             lambda v: f"{v:g}", lambda v: f"{int(v):,}")
        # reference lines at Pi
        px = xpos(ax, aw, 32, 52, pi[0])
        py = ypos(ay, ah, 600, 2700, pi[1])
        p.append(line(px, ay, px, ay + ah, LINE, 1, dashed=True))
        p.append(line(ax, py, ax + aw, py, LINE, 1, dashed=True))
        for label, score, cost, color, marker, dx, dy in pts:
            xx = xpos(ax, aw, 32, 52, score)
            yy = ypos(ay, ah, 600, 2700, cost)
            if marker == "star":
                p.append(star(xx, yy, 8, color))
            elif marker == "square":
                p.append(rect(xx - 5, yy - 5, 10, 10, color, WHITE, rx=2))
            else:
                p.append(dot(xx, yy, 5.5, color))
            p.append(text(xx + dx, yy + dy, label, 8.8, color if color != GRAY[0] else BODY, 700, "start" if dx > 0 else "end"))
        return ax, ay, aw, ah

    pts_sol = [
        ("Codex", 34.738, 1787, GRAY[0], "dot", 10, -8),
        ("Pi", 44.833, 1339, BLUE[0], "square", -12, -10),
        ("Efficiency", 42.003, 894, GREEN[0], "star", -10, -14),
        ("Performance", 47.208, 1271, ORANGE[0], "star", 10, 4),
    ]
    pts_opus = [
        ("Claude Code", 43.689, 2535, GRAY[0], "dot", 10, -8),
        ("Pi", 44.756, 1741, BLUE[0], "square", -12, -10),
        ("Efficiency", 42.224, 1158, GREEN[0], "star", -10, -14),
        ("Performance", 50.482, 1605, ORANGE[0], "star", -8, -10),
    ]
    ax, ay, aw, ah = panel(28, "GPT-5.6 Sol（搜索后端）", pts_sol, (44.833, 1339))
    # arrows from Pi to efficiency / performance
    p0 = (xpos(ax, aw, 32, 52, 44.833), ypos(ay, ah, 600, 2700, 1339))
    p1 = (xpos(ax, aw, 32, 52, 42.003), ypos(ay, ah, 600, 2700, 894))
    p2 = (xpos(ax, aw, 32, 52, 47.208), ypos(ay, ah, 600, 2700, 1271))
    p.append(line(p0[0], p0[1], p1[0] + 4, p1[1] + 6, GREEN[0], 1.3, dashed=True, marker="arrow-green"))
    p.append(line(p0[0], p0[1], p2[0] - 4, p2[1] + 4, ORANGE[0], 1.3, dashed=True, marker="arrow-orange"))

    ax, ay, aw, ah = panel(382, "Opus 5（held-out 后端）", pts_opus, (44.756, 1741))
    p0 = (xpos(ax, aw, 32, 52, 44.756), ypos(ay, ah, 600, 2700, 1741))
    p1 = (xpos(ax, aw, 32, 52, 42.224), ypos(ay, ah, 600, 2700, 1158))
    p2 = (xpos(ax, aw, 32, 52, 50.482), ypos(ay, ah, 600, 2700, 1605))
    p.append(line(p0[0], p0[1], p1[0] + 4, p1[1] + 6, GREEN[0], 1.3, dashed=True, marker="arrow-green"))
    p.append(line(p0[0], p0[1], p2[0] - 4, p2[1] + 4, ORANGE[0], 1.3, dashed=True, marker="arrow-orange"))

    p.append(text(375, 430, "Efficiency：更便宜，分数约为 Pi 的 94%；Performance：更便宜且更高分，但 token 节省更少。", 10.2, INK, 600, "middle"))
    p.append(footer("数据来自论文表 1、表 2；点估计，论文未报告误差棒。", 456))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 520
    p = [header(
        w, h,
        "跨基准：不是每个任务都更强，但每个场景都更便宜",
        "Terminal-Bench 4、IMO 2026 与 20-worker kernel 搜索",
    )]

    def bars(x, title, rows, maxv, note):
        p.append(rect(x, 88, 220, 340, "#f8fafc", GRID, rx=10))
        p.append(text(x + 110, 112, title, 11, INK, 700, "middle"))
        base_y = 140
        for i, (name, value, cost, color) in enumerate(rows):
            y = base_y + i * 78
            p.append(text(x + 12, y, name, 8.8, BODY, 700))
            bw = (value / maxv) * 170
            p.append(rect(x + 12, y + 10, 170, 16, GRID, None, rx=3))
            p.append(rect(x + 12, y + 10, max(bw, 3), 16, color[0], None, rx=3))
            p.append(text(x + 12 + max(bw, 3) + 6, y + 23, f"{value:g}", 9.4, color[3], 700))
            p.append(text(x + 12, y + 44, cost, 7.8, MUTED, 500))
        p.append(text(x + 110, 402, note, 7.8, MUTED, 500, "middle"))

    bars(28, "Terminal-Bench 4 · 解出 / 63", [
        ("Codex", 18, "$272.35 · $15.13/题", GRAY),
        ("Pi", 18, "$286.45 · $15.91/题", BLUE),
        ("SoL-Pi", 15, "$211.12 · $14.07/题", GREEN),
    ], 20, "成本最低，但少解 3 题")

    bars(265, "IMO 2026 · 通过 / 6", [
        ("Codex", 5, "$114.47 · $22.89/题", GRAY),
        ("Pi", 3, "$75.95 · $25.32/题", BLUE),
        ("SoL-Pi", 3, "$62.69 · $20.90/题", GREEN),
    ], 6, "与 Pi 持平，单题更便宜")

    bars(502, "Swarm · cycles ↓", [
        ("Single Sol", 1333, "$39.20", GRAY),
        ("20 × Pi", 1366, "$82.12", BLUE),
        ("20 × SoL-Pi", 1127, "$60.11", GREEN),
    ], 1500, "比 Pi swarm 少 17.5% cycles")

    p.append(text(375, 458, "诚实的读法：SoL-Pi 在 TB4 上少解 3 题、IMO 与 Pi 持平；它赢的是成本与 token 效率。", 10.2, INK, 600, "middle"))
    p.append(text(375, 478, "单 agent 仍是最便宜的 swarm 配置；SoL-Pi 的价值是让集体搜索在同样预算下走得更远。", 9.4, MUTED, 500, "middle"))
    p.append(footer("数据来自论文表 3 与图 5；cycles 越低越好。", 506))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 540
    p = [header(
        w, h,
        "消融：每个机制都省钱，但分数账并不一样",
        "相对 Pi 的变化；绿色 = GPT-5.6 Sol，青色 = Opus 5",
    )]

    rows = ["Action Fusion", "Online Compact", "Evidence Reducer", "ObservationPack", "Full stack"]
    cost_sol = [7.8, 30.2, 10.4, 5.1, 33.2]
    cost_opus = [7.8, 11.7, 16.4, 32.4, 33.5]
    score_sol = [1.83, -2.84, -0.20, 2.38, -2.83]
    score_opus = [5.73, 4.40, -1.35, 2.29, -2.53]

    def panel(x, title, values_sol, values_opus, xmin, xmax, xlabel, fmt):
        p.append(rect(x, 88, 340, 380, "#f8fafc", GRID, rx=10))
        p.append(text(x + 170, 112, title, 11.4, INK, 700, "middle"))
        ax, ay, aw, ah = x + 52, 132, 262, 268
        # axis
        p.append(line(ax, ay, ax, ay + ah, LINE, 1.4))
        p.append(line(ax, ay + ah, ax + aw, ay + ah, LINE, 1.4))
        for i in range(5):
            v = xmin + (xmax - xmin) * i / 4
            xx = xpos(ax, aw, xmin, xmax, v)
            p.append(line(xx, ay, xx, ay + ah, GRID, 1))
            p.append(text(xx, ay + ah + 16, fmt(v), 8.2, MUTED, 400, "middle"))
        p.append(text(ax + aw / 2, ay + ah + 34, xlabel, 9.4, MUTED, 500, "middle"))
        zero = xpos(ax, aw, xmin, xmax, 0)
        p.append(line(zero, ay, zero, ay + ah, INK, 1.2))
        for i, name in enumerate(rows):
            y = ay + 18 + i * 50
            p.append(text(ax - 8, y + 4, name, 8.4, BODY, 600, "end"))
            for j, (vals, color) in enumerate([(values_sol, GREEN), (values_opus, TEAL)]):
                v = vals[i]
                yy = y + j * 12
                x1 = xpos(ax, aw, xmin, xmax, 0)
                x2 = xpos(ax, aw, xmin, xmax, v)
                p.append(rect(min(x1, x2), yy, max(abs(x2 - x1), 2), 9, color[0], None, rx=2))
                label = fmt(v)
                p.append(text(max(x1, x2) + 5 if v >= 0 else min(x1, x2) - 5, yy + 8, label, 7.6, color[3], 700, "start" if v >= 0 else "end"))

    panel(28, "API cost 下降幅度（%）", cost_sol, cost_opus, 0, 40, "越往右降得越多", lambda v: f"{v:g}")
    panel(382, "平均分相对 Pi 的变化", score_sol, score_opus, -5, 7, "左负右正", lambda v: f"{v:+g}" if v != 0 else "0")

    p.append(text(375, 496, "每个机制在两种后端上都降低总成本；Full stack 成本降幅最大，但分数约低 2.5–2.8 分。", 10, INK, 600, "middle"))
    p.append(footer("数据来自论文表 4；成本变化 = (机制 − Pi) / Pi；分数变化为绝对分差。", 520))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 560
    p = [header(
        w, h,
        "迁移与合并：触发变少，但触发时仍然有效",
        "Opus 5 上的 harness 未经再训练；合并后机制之间出现重叠与互补",
    )]

    names = ["Action\nFusion", "Online\nCompact", "Evidence\nReducer", "Observation\nPack"]
    short = ["AF", "OCC", "EPR", "OP"]
    sol_rate = [78.4, 92.2, 39.2, 80.4]
    opus_rate = [76.5, 33.3, 23.5, 68.6]
    sol_int = [70.58, 2.04, 3.42, 8.59]
    opus_int = [13.54, 1.59, 12.75, 5.40]
    solo_gain = [24.7, 20.9, 20.1, 10.2]
    full_gain = [27.4, 29.0, 29.0, 28.7]

    # left panel
    x, y, pw, ph = 28, 88, 340, 380
    p.append(rect(x, y, pw, ph, "#f8fafc", GRID, rx=10))
    p.append(text(x + 170, 112, "触发率：Sol vs Opus", 11.4, INK, 700, "middle"))
    ax, ay, aw, ah = x + 48, 136, 270, 230
    axis(p, ax, ay, aw, ah, 0, 4, 0, 100, 4, 5, "", "触发任务占比 (%)",
         lambda v: "", lambda v: f"{v:g}")
    for i in range(4):
        cx = ax + 30 + i * 66
        for j, (val, color) in enumerate([(sol_rate[i], GREEN), (opus_rate[i], TEAL)]):
            bh = val / 100 * ah
            p.append(rect(cx + j * 24, ay + ah - bh, 20, bh, color[0], None, rx=2))
            p.append(text(cx + j * 24 + 10, ay + ah - bh - 4, f"{val:g}", 7.4, color[3], 700, "middle"))
        p.append(text(cx + 22, ay + ah + 14, short[i], 8.2, BODY, 600, "middle"))
        p.append(text(cx + 22, ay + ah + 28, f"{sol_int[i]:g} / {opus_int[i]:g}", 6.8, MUTED, 500, "middle"))
    p.append(text(x + 170, ay + ah + 46, "柱下：平均触发强度（Sol / Opus）", 7.6, MUTED, 500, "middle"))
    p.append(text(x + 24, 436, "Online Compact 的迁移落差最大：92.2% → 33.3%。", 7.8, BODY, 500))

    # right panel
    x = 382
    p.append(rect(x, y, pw, ph, "#f8fafc", GRID, rx=10))
    p.append(text(x + 170, 112, "Token 效率增益：单独 vs 全栈", 11.4, INK, 700, "middle"))
    ax, ay, aw, ah = x + 48, 136, 270, 230
    axis(p, ax, ay, aw, ah, 0, 4, 0, 40, 4, 4, "", "触发任务上的增益 (%)",
         lambda v: "", lambda v: f"{v:g}")
    for i in range(4):
        cx = ax + 30 + i * 66
        for j, (val, color) in enumerate([(solo_gain[i], GRAY), (full_gain[i], GREEN)]):
            bh = val / 40 * ah
            p.append(rect(cx + j * 24, ay + ah - bh, 20, bh, color[0], None, rx=2))
            p.append(text(cx + j * 24 + 10, ay + ah - bh - 4, f"{val:.1f}", 7.4, color[3] if j else BODY, 700, "middle"))
        p.append(text(cx + 22, ay + ah + 14, short[i], 8.2, BODY, 600, "middle"))
    p.append(text(x + 170, ay + ah + 40, "灰：单独启用；绿：四机制全开", 7.6, MUTED, 500, "middle"))
    p.append(text(x + 24, 436, "全栈下每个机制的增益都高于单独启用；但各自触发子集不同。", 7.4, BODY, 500))

    p.append(text(375, 500, "ObservationPack 在全栈中更挑剔：触发率 80.4% → 56.9%，强度 8.59 → 1.66，可能与 Reducer 重叠。", 9.4, INK, 600, "middle"))
    p.append(text(375, 518, "论文的措辞很谨慎：这是“与互补性一致的模式”，不是严格的交互效应分解。", 9.0, MUTED, 500, "middle"))
    p.append(footer("数据来自论文图 6、图 7；触发强度为对数轴读数。", 546))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 570
    p = [header(
        w, h,
        "Action Fusion 的 27 次迭代：一个机制如何从观察到保留",
        "Oracle 分析 → 基线构建 → 提示词 / schema 优化 → 独立最终验证",
    )]

    # timeline
    p.append(line(40, 120, 710, 120, LINE, 1.6))
    stages = [
        (40, 120, "01 · Oracle", "0–1 次迭代", "12.3% 相邻动作\nbash 占 85.1%", ORANGE),
        (210, 120, "02 · Baseline", "1–6 次迭代", "87.7% 采用率\n0 次非法调用", BLUE),
        (380, 120, "03 · Prompt 搜索", "7–24 次迭代", "10 个 batch\n触发率最高 100%", PURPLE),
        (550, 120, "04 · Final", "26–27 次迭代", "独立检查\n发布行为确认", GREEN),
    ]
    for i, (x, _, title, rng, result, color) in enumerate(stages):
        p.append(dot(x, 120, 5, color[0]))
        p.append(text(x, 102, title, 9.0, color[3], 700))
        p.append(text(x, 88, rng, 7.6, MUTED, 500))
        p.append(text(x, 142, result.split("\n")[0], 7.6, BODY, 500))
        p.append(text(x, 154, result.split("\n")[1], 7.6, BODY, 500))

    # left chart: trigger rate
    x, y, pw, ph = 28, 190, 340, 260
    p.append(rect(x, y, pw, ph, "#f8fafc", GRID, rx=10))
    p.append(text(x + 170, 214, "10 个搜索 batch 的触发率", 10.6, INK, 700, "middle"))
    ax, ay, aw, ah = x + 48, 232, 270, 150
    axis(p, ax, ay, aw, ah, 0, 10, 0, 100, 5, 4, "search batch", "触发率 (%)",
         lambda v: f"{int(v)}", lambda v: f"{v:g}")
    vals = [76.9, 62.0, 58.5, 50.9, 40.0, 50.9, 60.9, 69.9, 78.9, 100.0]
    pts = []
    for i, v in enumerate(vals):
        xx = xpos(ax, aw, 0, 10, i + 0.5)
        yy = ypos(ay, ah, 0, 100, v)
        pts.append((xx, yy))
        p.append(dot(xx, yy, 3.2, PURPLE[0]))
    p.append(polyline(pts, PURPLE[0], 1.8))
    p.append(text(ax + aw - 6, ay + 12, "batch 10：100% · 87.0 分", 7.6, PURPLE[3], 600, "end"))
    p.append(text(x + 170, 438, "非单调探索；第 10 个 batch 是选中的终点。", 7.4, MUTED, 500, "middle"))

    # right chart: counterfactual
    x = 382
    p.append(rect(x, y, pw, ph, "#f8fafc", GRID, rx=10))
    p.append(text(x + 170, 214, "全触发反事实：149 个候选", 10.6, INK, 700, "middle"))
    # two mini bar pairs
    metrics = [
        ("model turns", 1386, 1237, "−10.8%", 1500),
        ("tokens (M)", 32.38, 28.64, "−11.5%", 35),
    ]
    for k, (name, base, trig, delta, maxv) in enumerate(metrics):
        yy = 246 + k * 86
        p.append(text(x + 22, yy, name, 8.6, BODY, 700))
        for j, (val, label, color) in enumerate([(base, "baseline", GRAY), (trig, "all triggered", GREEN)]):
            bw = val / maxv * 210
            p.append(rect(x + 22, yy + 10 + j * 24, bw, 16, color[0], None, rx=2))
            p.append(text(x + 26 + bw, yy + 22 + j * 24, f"{val:g}  {label}", 7.2, color[3] if j else BODY, 600))
        p.append(text(x + 318, yy + 28, delta, 9.0, GREEN[3], 700, "end"))
    p.append(text(x + 170, 408, "轨迹派生投影，不是实测重跑；用于证明机会存在。", 7.8, MUTED, 500, "middle"))

    p.append(text(375, 506, "最有意思的一点：agent 自己引入了“触发率”作为中间验收指标，而不只看最终任务分。", 9.6, INK, 600, "middle"))
    p.append(text(375, 524, "这说明自动研究不只会改 harness，也会发明用于指导自己的测量。", 9.2, MUTED, 500, "middle"))
    p.append(footer("数据来自论文图 8 与第 3.5 节。", 556))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 620
    p = [header(
        w, h,
        "证据边界：哪些结论成立，哪些还没有",
        "把“论文支持的”与“尚未建立的”分开，才能正确使用这篇工作",
    )]

    # supported
    p.append(rect(28, 88, 340, 420, GREEN[1], GREEN[2], rx=10))
    p.append(text(44, 114, "论文支持的", 13, GREEN[3], 700))
    supported = [
        ("EdgeBench：token −44.7~49.0%", "Efficiency 点，成本约 −1/3"),
        ("相对原生 harness：API cost −50~54%", "对 Codex / Claude Code"),
        ("Performance 点：分数 +5.3~12.8%", "token 效率 +9.8~18.2%"),
        ("跨模型零样本迁移", "Sol 上开发，Opus 上仍省 33.5%"),
        ("机制可组合", "全栈在两个后端都最低 token / 成本"),
        ("Swarm 成本 −26.8%", "相对 20 × Pi worker"),
    ]
    yy = 142
    for title, sub in supported:
        p.append(rect(44, yy, 308, 50, WHITE, GREEN[2], rx=7))
        p.append(text(56, yy + 20, title, 9.2, GREEN[3], 700))
        p.append(text(56, yy + 36, sub, 8.2, BODY, 500))
        yy += 58

    # not established
    p.append(rect(382, 88, 340, 420, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(398, 114, "尚未建立的", 13, ORANGE[3], 700))
    unsupported = [
        ("所有任务上的能力持平", "TB4 少解 3 题；IMO 3 vs Codex 5"),
        ("完全自主的 RSI", "人类给先验、筛方向、清理实现"),
        ("Harness scaling law", "152 / 535 / 3k / 60k 只是规模描述"),
        ("多于两个后端 / 更多基准", "仅 GPT-5.6 Sol 与 Opus 5"),
        ("短任务上的节省", "省 token 需要长轨迹累积"),
        ("递归效率复利", "“recursive efficient improvement”是愿景"),
    ]
    yy = 142
    for title, sub in unsupported:
        p.append(rect(398, yy, 308, 50, WHITE, ORANGE[2], rx=7))
        p.append(text(410, yy + 20, title, 9.2, ORANGE[3], 700))
        p.append(text(410, yy + 36, sub, 8.2, BODY, 500))
        yy += 58

    # three caveats
    p.append(rect(28, 524, 694, 52, GRAY[1], GRAY[2], rx=8))
    p.append(text(44, 546, "读数字的三个口径", 9.4, GRAY[3], 700))
    p.append(text(44, 563, "① token traffic ≠ 账单 token；② 成本按 2026-08-17 的 API 价；③ Efficiency 与 Performance 是两个工作点。", 8.4, BODY, 500))

    p.append(footer("归纳自论文第 3–5 节、作者博客与 GitHub README；边界判断为本文解读。", 604))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = [
        ("fig01-overview", fig01),
        ("fig02-problem", fig02),
        ("fig03-funnel", fig03),
        ("fig04-environments", fig04),
        ("fig05-mechanisms", fig05),
        ("fig06-frontier", fig06),
        ("fig07-cross-benchmark", fig07),
        ("fig08-ablation", fig08),
        ("fig09-activation", fig09),
        ("fig10-action-fusion", fig10),
        ("fig11-evidence", fig11),
    ]
    for name, fn in figures:
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
