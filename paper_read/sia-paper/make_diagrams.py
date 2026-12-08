#!/usr/bin/env python3
"""Generate the fourteen diagrams for the SIA article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import re
import unicodedata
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
NAVY = ("#1e3a8a", "#eef2ff", "#c7d2fe", "#172554")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None, sw=1):
    stroke_attr = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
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
        ("arrow-navy", NAVY[0]),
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


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2, step=17):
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


def pill(p, x, y, w, h, label, color, size=9.4, bold=600):
    p.append(rect(x, y, w, h, color[1], color[2], rx=h / 2))
    p.append(text(x + w / 2, y + h / 2 + 3.5, label, size, color[3], bold, "middle"))
    return ""


def display_width(value: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in value)


def wrap_text(value: str, max_width: int = 52) -> list[str]:
    """Wrap mixed Chinese/English text without breaking English words."""
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9%./+\-]*|.", value)
    lines: list[str] = []
    cur = ""
    cur_width = 0
    for token in tokens:
        tw = display_width(token)
        if token.isspace():
            if cur:
                cur += token
                cur_width += tw
            continue
        if cur_width + tw > max_width and cur.strip():
            lines.append(cur.rstrip())
            cur = token
            cur_width = tw
        else:
            cur += token
            cur_width += tw
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def para(p, x, y, value, width=46, size=10.2, color=BODY, step=16):
    for i, ln in enumerate(wrap_text(value, width)):
        p.append(text(x, y + i * step, ln, size, color, 500))


def chart_frame(p, x, y, w, h, ymin, ymax, ticks=4, fmt="{:.2f}"):
    p.append(rect(x, y, w, h, "#ffffff", "#e2e8f0", rx=4))
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 6, yy + 3, fmt.format(v), 8.2, MUTED, 400, "end"))
    p.append(line(x, y, x, y + h, LINE, 1.2))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.2))


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


def bar(p, x, ybase, w, h, color, rx=2):
    p.append(rect(x, ybase - h, w, h, color, None, rx=rx))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 560
    p = [header(
        w, h,
        "SIA 在三个异质任务上的主结果",
        "三个任务、五个操作点；虚线是前 SOTA；SIA-W+H 在三个任务上都越过虚线",
    )]

    panels = [
        ("LawBench", "中文法律 · Top-1 准确率", [13.5, 19.3, 17.3, 50.0, 70.1], 80.0, 45.0, "{:.1f}"),
        ("TriMul CUDA", "GPU kernel · 相对 baseline 加速", [1.00, 1.10, 1.50, 1.14, 14.02], 16.0, 12.28, "{:.2f}×"),
        ("Denoising", "scRNA-seq · MSE norm（越高越好）", [0.048, 0.218, 0.232, 0.241, 0.289], 0.32, 0.240, "{:.3f}"),
    ]
    colors = [GRAY, GRAY, ORANGE, BLUE, NAVY]
    labels = ["Base", "Codex", "Claude", "SIA-H", "W+H"]

    for pi, (title, sub, vals, ymax, prev, fmt) in enumerate(panels):
        px = 30 + pi * 240
        py = 120
        pw = 210
        ph = 250
        p.append(text(px + pw / 2, py - 22, title, 13, INK, 700, "middle"))
        p.append(text(px + pw / 2, py - 7, sub, 8.6, MUTED, 400, "middle"))
        # frame
        p.append(line(px + 24, py, px + 24, py + ph, LINE, 1.2))
        p.append(line(px + 24, py + ph, px + pw - 4, py + ph, LINE, 1.2))
        # grid
        for gi in range(5):
            gv = ymax * gi / 4
            gy = ypos(py, ph, 0, ymax, gv)
            p.append(line(px + 24, gy, px + pw - 4, gy, GRID, 1))
            p.append(text(px + 18, gy + 3, fmt.format(gv), 7.4, MUTED, 400, "end"))
        # bars
        n = len(vals)
        bw = 26
        gap = 8
        total = n * bw + (n - 1) * gap
        start = px + 28 + (pw - 32 - total) / 2
        for vi, v in enumerate(vals):
            bx = start + vi * (bw + gap)
            bh = max(2, v / ymax * ph)
            bar(p, bx, py + ph, bw, bh, colors[vi][0])
            p.append(text(bx + bw / 2, py + ph - bh - 6, fmt.format(v), 8.2, INK, 700, "middle"))
        # prev sota line
        py_prev = ypos(py, ph, 0, ymax, prev)
        p.append(line(px + 24, py_prev, px + pw - 4, py_prev, RED[0], 1.3, dashed=True))
        p.append(text(px + 28, py_prev - 5, "Prev. SOTA", 7.4, RED[3], 600))
        # x labels
        for vi, lab in enumerate(labels):
            bx = start + vi * (bw + gap) + bw / 2
            p.append(text(bx, py + ph + 14, lab, 7.4, MUTED, 500, "middle"))

    # legend
    ly = 432
    for i, (lab, col) in enumerate(zip(labels, colors)):
        lx = 42 + i * 124
        p.append(rect(lx, ly, 14, 10, col[0], None, rx=2))
        p.append(text(lx + 20, ly + 9, lab, 8.8, BODY, 500))
    p.append(line(660, ly + 5, 690, ly + 5, RED[0], 1.3, dashed=True))
    p.append(text(696, ly + 9, "前 SOTA", 8.8, BODY, 500))

    return "".join(p) + footer(
        "Baseline = Meta-Agent 初始 scaffold A1 下的 gpt-oss-120b；SIA-H = 只更新 harness；SIA-W+H = harness + 权重。",
        510,
    )


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 560
    p = [header(
        w, h,
        "两个孤岛，一个闭环",
        "Harness 学派冻结权重；test-time training 学派冻结 harness；SIA 把两个动作接进同一个 Feedback-Agent",
    )]

    # left
    p.append(rect(40, 100, 300, 260, TEAL[1], TEAL[2], rx=12))
    p.append(text(60, 128, "Harness / scaffold 学派", 14, TEAL[3], 700))
    p.append(text(60, 148, "改提示词、工具、重试、解析、搜索流程", 9.4, MUTED, 500))
    for i, item in enumerate(["Darwin Gödel Machine", "Meta-Harness", "Hyperagents", "ADAS / AutoResearcher"]):
        p.append(rect(60, 168 + i * 36, 260, 28, WHITE, TEAL[2], rx=6))
        p.append(text(74, 186 + i * 36, item, 10, BODY, 600))
    p.append(pill(p, 60, 320, 120, 24, "模型权重冻结", ORANGE, 9))
    p.append(pill(p, 190, 320, 120, 24, "harness 可变", TEAL, 9))

    # right
    p.append(rect(410, 100, 300, 260, ORANGE[1], ORANGE[2], rx=12))
    p.append(text(430, 128, "Test-time training 学派", 14, ORANGE[3], 700))
    p.append(text(430, 148, "在任务反馈上更新权重，harness 固定", 9.4, MUTED, 500))
    for i, item in enumerate(["TTRL", "Discover-TTT", "TTT（Akyürek 等）", "STaR / Self-play FT"]):
        p.append(rect(430, 168 + i * 36, 260, 28, WHITE, ORANGE[2], rx=6))
        p.append(text(444, 186 + i * 36, item, 10, BODY, 600))
    p.append(pill(p, 430, 320, 120, 24, "harness 冻结", TEAL, 9))
    p.append(pill(p, 560, 320, 120, 24, "模型权重可变", ORANGE, 9))

    # gap
    p.append(line(370, 120, 370, 340, LINE, 1.4, dashed=True))
    p.append(text(375, 232, "两个孤岛", 10, MUTED, 600))

    # SIA bridge
    p.append(rect(120, 410, 510, 92, BLUE[1], BLUE[2], rx=12))
    p.append(text(140, 438, "SIA：一个 Feedback-Agent 同时转动两个旋钮", 13.5, BLUE[3], 700))
    p.append(text(140, 458, "按任务类型与奖励形状选择下一个动作；不是固定阶段，而是闭环里的可切换动作", 9.2, BODY, 500))
    p.append(pill(p, 140, 472, 150, 22, "Harness 更新（θ 冻结）", TEAL, 8.6))
    p.append(pill(p, 302, 472, 150, 22, "权重更新（A_g 冻结）", ORANGE, 8.6))
    p.append(pill(p, 464, 472, 148, 22, "Feedback 读完整轨迹", PURPLE, 8.6))

    # arrows
    p.append(line(190, 360, 190, 408, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(560, 360, 560, 408, ORANGE[0], 2, marker="arrow-orange"))

    return "".join(p) + footer(
        "两个学派不是互斥方法，而是两个不同的搜索空间：离散代码搜索 vs 连续参数搜索。",
        540,
    )


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 600
    p = [header(
        w, h,
        "SIA 的系统架构",
        "Meta-Agent 初始化；Task-Specific Agent 执行；Feedback-Agent 读轨迹并选择下一个动作",
    )]

    # inputs
    p.append(rect(28, 110, 150, 62, GRAY[1], GRAY[2], rx=8))
    p.append(text(103, 134, "任务规格 U", 11.5, INK, 700, "middle"))
    p.append(text(103, 152, "benchmark 描述 + 样本", 8.4, MUTED, 500, "middle"))
    p.append(rect(28, 188, 150, 62, GRAY[1], GRAY[2], rx=8))
    p.append(text(103, 212, "验证器 V", 11.5, INK, 700, "middle"))
    p.append(text(103, 230, "确定性 grader / timing", 8.4, MUTED, 500, "middle"))

    # meta agent
    p.append(rect(220, 126, 150, 88, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(295, 152, "Meta-Agent M", 12.5, PURPLE[3], 700, "middle"))
    p.append(text(295, 172, "Claude Sonnet 4.6", 8.8, BODY, 500, "middle"))
    p.append(text(295, 190, "A1 = M(U, R)", 9.4, BODY, 600, "middle"))

    # task agent
    p.append(rect(400, 140, 190, 110, BLUE[1], BLUE[2], rx=10))
    p.append(text(495, 166, "Task-Specific Agent", 12.5, BLUE[3], 700, "middle"))
    p.append(text(495, 186, "scaffold A_g", 9.6, BODY, 600, "middle"))
    p.append(text(495, 204, "system prompt · tools · parsing", 8.4, MUTED, 500, "middle"))
    p.append(text(495, 224, "model π_θ（gpt-oss-120b）", 8.8, BODY, 500, "middle"))
    p.append(text(495, 240, "LoRA θ 在权重步更新", 8.2, MUTED, 500, "middle"))

    # environment
    p.append(rect(400, 310, 190, 82, TEAL[1], TEAL[2], rx=10))
    p.append(text(495, 336, "Environment（沙箱）", 12, TEAL[3], 700, "middle"))
    p.append(text(495, 356, "数据集只读 · 工作目录可写", 8.4, BODY, 500, "middle"))
    p.append(text(495, 374, "执行轨迹 τ_g + 指标 E_g", 8.8, BODY, 600, "middle"))

    # feedback
    p.append(rect(610, 170, 120, 150, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(670, 196, "Feedback-Agent F", 11, ORANGE[3], 700, "middle"))
    p.append(text(670, 216, "Claude Sonnet 4.6", 8.2, BODY, 500, "middle"))
    p.append(text(670, 240, "读：源码 + τ + E", 8.4, BODY, 500, "middle"))
    p.append(text(670, 258, "输出：报告 + A_{g+1}", 8.4, BODY, 500, "middle"))
    p.append(text(670, 282, "动作：H 或 W", 9.2, ORANGE[3], 700, "middle"))

    # arrows
    p.append(line(178, 141, 218, 152, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(line(178, 219, 218, 196, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(line(370, 170, 398, 180, PURPLE[0], 1.8, marker="arrow-purple"))
    p.append(line(495, 250, 495, 308, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(590, 350, 640, 322, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(608, 230, 592, 230, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(text(600, 216, "H / W", 8.2, ORANGE[3], 700, "middle"))
    # grader: verifier scores the environment, reward goes to Feedback-Agent
    p.append(rect(440, 418, 120, 42, RED[1], RED[2], rx=8))
    p.append(text(500, 438, "Grader V", 10.5, RED[3], 700, "middle"))
    p.append(text(500, 454, "reward / E_g", 8.2, BODY, 500, "middle"))
    p.append(line(495, 392, 495, 416, RED[0], 1.6, dashed=True, marker="arrow-red"))
    p.append(line(560, 438, 660, 326, RED[0], 1.6, dashed=True, marker="arrow-red"))
    p.append(text(600, 392, "reward", 8.2, RED[3], 600))

    # note
    p.append(rect(40, 470, 670, 70, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(58, 494, "关键设计：F 看到的是完整轨迹，不是聚合分数。", 10.6, INK, 700))
    p.append(text(58, 514, "每一次 prompt、模型回复、工具调用、工具结果、抽取答案都在上下文里；这让 F 能诊断具体失败模式。", 9.2, BODY, 500))
    p.append(text(58, 531, "代价：上下文很长，诊断质量依赖 F 的能力；论文没有公开 improvement report，诊断过程不可审计。", 9.2, MUTED, 500))

    return "".join(p) + footer(
        "实现：Meta / Feedback 用 Claude Sonnet 4.6；任务 agent 用 gpt-oss-120b；权重步在 H100 上跑 LoRA（rank 32，lr 4e-5）。",
        580,
    )


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 600
    p = [header(
        w, h,
        "两个杠杆与交错执行",
        "Harness 更新改外部代码；权重更新改内部参数；论文说两者是软标签，不是刚性阶段",
    )]

    # harness card
    p.append(rect(34, 100, 320, 210, TEAL[1], TEAL[2], rx=10))
    p.append(text(54, 128, "Harness 更新（H）", 13.5, TEAL[3], 700))
    p.append(text(54, 148, "scaffold A_g 演化，权重 θ 冻结", 9.2, MUTED, 500))
    for i, item in enumerate(["system prompt 结构", "tool dispatch / 新工具", "retry 策略 / 错误恢复", "answer parsing / re-ranker", "search procedure / 计时"]):
        p.append(rect(54, 164 + i * 24, 280, 20, WHITE, TEAL[2], rx=5))
        p.append(text(66, 178 + i * 24, item, 8.8, BODY, 500))
    p.append(text(54, 300, "递推：A_{g+1} = F(A_g, τ_g(π_θ), E_g, U)", 9.2, TEAL[3], 600))

    # weight card
    p.append(rect(396, 100, 320, 210, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(416, 128, "权重更新（W）", 13.5, ORANGE[3], 700))
    p.append(text(416, 148, "LoRA θ 更新，scaffold A_g 冻结", 9.2, MUTED, 500))
    for i, item in enumerate(["PPO + GAE", "GRPO", "entropic advantage weighting", "REINFORCE + KL-to-base", "Best-of-N BC / DPO"]):
        p.append(rect(416, 164 + i * 24, 280, 20, WHITE, ORANGE[2], rx=5))
        p.append(text(428, 178 + i * 24, item, 8.8, BODY, 500))
    p.append(text(416, 300, "算法按奖励形状选择，不是固定流程", 9.2, ORANGE[3], 600))

    # decision node
    p.append(rect(290, 330, 170, 46, PURPLE[1], PURPLE[2], rx=8))
    p.append(text(375, 350, "Feedback-Agent 决策", 10.6, PURPLE[3], 700, "middle"))
    p.append(text(375, 366, "读轨迹 + 指标", 8.6, BODY, 500, "middle"))
    p.append(line(375, 310, 375, 328, LINE, 1.6))

    # sequence
    p.append(text(375, 408, "论文实际执行：先 H，停滞后再 W（§6.2）", 11, INK, 700, "middle"))
    seq = [("A1", "H", TEAL), ("A2", "H", TEAL), ("A3", "H", TEAL), ("θ1", "W", ORANGE), ("A4", "H", TEAL), ("θ2", "W", ORANGE), ("θ3", "W", ORANGE)]
    sx = 60
    for i, (lab, act, col) in enumerate(seq):
        bx = sx + i * 94
        p.append(rect(bx, 430, 74, 44, col[1], col[2], rx=7))
        p.append(text(bx + 37, 450, lab, 10.5, col[3], 700, "middle"))
        p.append(text(bx + 37, 466, act, 8.6, MUTED, 600, "middle"))
        if i < len(seq) - 1:
            p.append(line(bx + 74, 452, bx + 92, 452, LINE, 1.4, marker="arrow"))
    # metric curve
    p.append(line(60, 560, 690, 560, LINE, 1.2))
    p.append(line(60, 486, 60, 560, LINE, 1.2))
    pts = [(80, 552), (150, 547), (220, 542), (290, 536), (360, 528), (430, 520), (500, 512), (570, 504), (640, 498)]
    p.append(polyline(pts, NAVY[0], 2.2))
    for px, py in pts:
        p.append(dot(px, py, 2.4, NAVY[0]))
    p.append(text(66, 492, "metric", 8.2, MUTED, 500))
    p.append(text(375, 578, "示意：H 段和 W 段都可能带来增益；实际轨迹不是图 2(b) 那种自由交错", 8.6, MUTED, 400, "middle"))

    return "".join(p) + footer(
        "读法：框架允许动态选择，但论文描述的实际行为是 stall-triggered：harness 不涨了就切权重。",
        596,
    )


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 560
    p = [header(
        w, h,
        "LawBench：harness 先到 50%，权重再到 70.1%",
        "191 类中文罪名；前 SOTA 45.0%；harness +36.5 pp，weights +20.1 pp",
    )]
    x, y, cw, ch = 90, 130, 590, 300
    ymax = 80.0
    vals = [13.5, 19.3, 17.3, 50.0, 70.1]
    labels = ["Baseline", "Codex", "Claude Code", "SIA-H", "SIA-W+H"]
    colors = [GRAY, GRAY, ORANGE, BLUE, NAVY]
    p.append(rect(x, y, cw, ch, "#ffffff", "#e2e8f0", rx=4))
    for gi in range(5):
        gv = ymax * gi / 4
        gy = ypos(y, ch, 0, ymax, gv)
        p.append(line(x, gy, x + cw, gy, GRID, 1))
        p.append(text(x - 8, gy + 4, f"{gv:.0f}%", 8.6, MUTED, 400, "end"))
    bw = 82
    gap = 28
    start = x + 40
    for i, v in enumerate(vals):
        bx = start + i * (bw + gap)
        bh = v / ymax * ch
        bar(p, bx, y + ch, bw, bh, colors[i][0], rx=3)
        p.append(text(bx + bw / 2, y + ch - bh - 8, f"{v:.1f}%", 10.5, INK, 700, "middle"))
        p.append(text(bx + bw / 2, y + ch + 18, labels[i], 9.2, MUTED, 500, "middle"))
    # prev sota
    py = ypos(y, ch, 0, ymax, 45.0)
    p.append(line(x, py, x + cw, py, RED[0], 1.5, dashed=True))
    p.append(text(x + 10, py - 7, "前 SOTA 45.0%", 9, RED[3], 700))

    # bottom note table
    p.append(rect(90, 470, 590, 52, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(108, 492, "口径提醒：论文摘要的 “25.1% over prior SOTA” 是 25.1 个百分点；", 9.4, INK, 600))
    p.append(text(108, 510, "按相对提升算是 (70.1-45.0)/45.0 = 55.8%。两个数字都对，但含义不同。", 9.4, MUTED, 500))

    return "".join(p) + footer(
        "Codex = Codex 5.5，Claude Code = Opus 4.7；正文没有描述这两个 baseline 的 prompt / 工具 / 预算，比较需谨慎。",
        548,
    )


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 570
    p = [header(
        w, h,
        "TriMul：从 1.14× 到 14.02×，权重杠杆的主场",
        "H100 CUDA；score=1500/runtime；前 SOTA 1,161 µs；SIA-H 12,483 → SIA-W+H 1,017 µs（−91.9%）",
    )]
    x, y, cw, ch = 90, 130, 590, 300
    ymax = 16.0
    vals = [1.00, 1.10, 1.50, 1.14, 14.02]
    rts = ["14,254", "12,921", "9,481", "12,483", "1,017"]
    labels = ["Baseline", "Codex", "Claude Code", "SIA-H", "SIA-W+H"]
    colors = [GRAY, GRAY, ORANGE, BLUE, NAVY]
    p.append(rect(x, y, cw, ch, "#ffffff", "#e2e8f0", rx=4))
    for gi in range(5):
        gv = ymax * gi / 4
        gy = ypos(y, ch, 0, ymax, gv)
        p.append(line(x, gy, x + cw, gy, GRID, 1))
        p.append(text(x - 8, gy + 4, f"{gv:.1f}×", 8.6, MUTED, 400, "end"))
    bw = 82
    gap = 28
    start = x + 40
    for i, v in enumerate(vals):
        bx = start + i * (bw + gap)
        bh = v / ymax * ch
        bar(p, bx, y + ch, bw, bh, colors[i][0], rx=3)
        p.append(text(bx + bw / 2, y + ch - bh - 20, f"{v:.2f}×", 10.5, INK, 700, "middle"))
        p.append(text(bx + bw / 2, y + ch - bh - 6, f"{rts[i]} µs", 7.8, MUTED, 500, "middle"))
        p.append(text(bx + bw / 2, y + ch + 18, labels[i], 9.2, MUTED, 500, "middle"))
    py = ypos(y, ch, 0, ymax, 12.28)
    p.append(line(x, py, x + cw, py, RED[0], 1.5, dashed=True))
    p.append(text(x + 10, py - 7, "前 SOTA 1,161 µs（12.28×）", 9, RED[3], 700))

    p.append(rect(90, 478, 590, 52, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(108, 500, "最强证据：SIA-H 的 1.14× 低于 Claude Code 的 1.50×；权重杠杆把 runtime 降了一个数量级。", 9.4, INK, 600))
    p.append(text(108, 518, "复现隐患：§1.3 写 “Triton kernel”，§6.3.2 与图 6 写 “CUDA kernel”；任务定义不一致。", 9.4, MUTED, 500))

    return "".join(p) + footer(
        "计时为论文报告值；论文未给方差、重复次数或 GPU 状态控制，1,017 vs 1,161 的 12.4% 领先需谨慎解读。",
        558,
    )


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 560
    p = [header(
        w, h,
        "MAGIC：两行后处理，权重找到 harness 没找到的不变量",
        "scRNA-seq 去噪；前 SOTA 0.240；SIA-H 0.241 → SIA-W+H 0.289（+20.4%）",
    )]
    x, y, cw, ch = 90, 130, 590, 300
    ymax = 0.32
    vals = [0.048, 0.218, 0.232, 0.241, 0.289]
    labels = ["Baseline", "Codex", "Claude Code", "SIA-H", "SIA-W+H"]
    colors = [GRAY, GRAY, ORANGE, BLUE, NAVY]
    p.append(rect(x, y, cw, ch, "#ffffff", "#e2e8f0", rx=4))
    for gi in range(5):
        gv = ymax * gi / 4
        gy = ypos(y, ch, 0, ymax, gv)
        p.append(line(x, gy, x + cw, gy, GRID, 1))
        p.append(text(x - 8, gy + 4, f"{gv:.3f}", 8.6, MUTED, 400, "end"))
    bw = 82
    gap = 28
    start = x + 40
    for i, v in enumerate(vals):
        bx = start + i * (bw + gap)
        bh = v / ymax * ch
        bar(p, bx, y + ch, bw, bh, colors[i][0], rx=3)
        p.append(text(bx + bw / 2, y + ch - bh - 8, f"{v:.3f}", 10.5, INK, 700, "middle"))
        p.append(text(bx + bw / 2, y + ch + 18, labels[i], 9.2, MUTED, 500, "middle"))
    py = ypos(y, ch, 0, ymax, 0.240)
    p.append(line(x, py, x + cw, py, RED[0], 1.5, dashed=True))
    p.append(text(x + 10, py - 7, "前 SOTA 0.240", 9, RED[3], 700))

    p.append(rect(90, 478, 590, 52, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(108, 500, "关键读法：0.241 vs 0.240 是打平，不是领先；真正的增量来自权重更新的 0.048。", 9.4, INK, 600))
    p.append(text(108, 518, "np.clip + np.rint 说明“权重先找到”，不能证明“只有权重能找到”；没有更多 harness 预算的对照。", 9.4, MUTED, 500))

    return "".join(p) + footer(
        "MAGIC 调 k、t、α 与预处理；论文未给 mse norm 的方差或多 seed，0.289 vs 0.240 的 20.4% 需谨慎。",
        548,
    )


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 600
    p = [header(
        w, h,
        "消融与贡献分解：harness 负责到基线，权重负责过线",
        "三个任务从 Initial 到 SIA-H 是 harness 增益，从 SIA-H 到 SIA-W+H 是权重增益",
    )]

    tracks = [
        ("LawBench", "top-1（越高越好）", 13.5, 50.0, 70.1, 0, 80, " pp", "{:.1f}", False),
        ("TriMul", "runtime µs（越低越好，向右为改善）", 14254, 12483, 1017, 0, 15000, " µs", "{:,.0f}", True),
        ("Denoising", "mse norm（越高越好）", 0.048, 0.241, 0.289, 0, 0.32, "", "{:.3f}", False),
    ]
    for ti, (name, metric, a, b, c, lo, hi, unit, fmt, lower) in enumerate(tracks):
        ty = 130 + ti * 140
        p.append(text(34, ty + 6, name, 11.5, INK, 700))
        p.append(text(34, ty + 22, metric, 8.2, MUTED, 500))
        tx, tw = 180, 500
        # scale
        p.append(line(tx, ty + 25, tx + tw, ty + 25, GRID, 1.2))

        def sx(v, lo=lo, hi=hi, lower=lower):
            if lower:
                return tx + (hi - v) / (hi - lo) * tw
            return tx + (v - lo) / (hi - lo) * tw

        # harness segment
        p.append(rect(sx(a), ty, max(2, sx(b) - sx(a)), 22, TEAL[2], TEAL[0], rx=4, sw=1))
        # weight segment
        p.append(rect(sx(b), ty, max(2, sx(c) - sx(b)), 22, ORANGE[2], ORANGE[0], rx=4, sw=1))
        for v, lab, col in ((a, "Initial", GRAY), (b, "SIA-H", TEAL), (c, "SIA-W+H", NAVY)):
            p.append(dot(sx(v), ty + 11, 4, col[0], WHITE, 1.2))
            p.append(text(sx(v), ty - 8, fmt.format(v), 8.4, col[3], 700, "middle"))
        # delta labels
        if lower:
            hgain, wgain, hsign, wsign = a - b, b - c, "−", "−"
        else:
            hgain, wgain, hsign, wsign = b - a, c - b, "+", "+"
        p.append(text((sx(a) + sx(b)) / 2, ty + 40, f"harness {hsign}{fmt.format(hgain)}{unit}", 8.6, TEAL[3], 700, "middle"))
        p.append(text((sx(b) + sx(c)) / 2, ty + 40, f"weights {wsign}{fmt.format(wgain)}{unit}", 8.6, ORANGE[3], 700, "middle"))

    # missing control callout
    p.append(rect(34, 520, 682, 48, RED[1], RED[2], rx=8, dashed=True))
    p.append(text(52, 542, "缺失的对照：SIA-W-only。论文只比较 H vs W+H，没有比较 W vs W+H。", 10, RED[3], 700))
    p.append(text(52, 559, "没有它，就无法判断 harness 是权重更新的必要条件，还是仅仅提供了 rollout 基础设施。", 9.2, BODY, 500))

    return "".join(p) + footer(
        "TriMul 用 runtime 而不是 reward，是为了让“越低越好”的方向与另外两个任务的“越高越好”在视觉上区分开；数字均可换算。",
        588,
    )


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 560
    p = [header(
        w, h,
        "三个任务的 harness 改动清单",
        "RQ2a：harness 迭代产生的是外部化、软件工程类的变化；模型 checkpoint 全程不变",
    )]

    cols = [
        ("LawBench", TEAL, [
            "结构化答案抽取层",
            "在模型 top candidates 上",
            "加 SVC re-ranker",
            "调 character n-gram 范围",
            "调正则化系数 C",
        ]),
        ("TriMul", BLUE, [
            "编译错误解析器",
            "把 CUDA 诊断作为",
            "结构化上下文喂回模型",
            "计时 harness 返回",
            "median runtime",
        ]),
        ("MAGIC", ORANGE, [
            "批量配置驱动器",
            "结果解析工具",
            "把 (参数集, 分数) 对",
            "组织给模型推理",
            "扫 k / t / α 空间",
        ]),
    ]
    for ci, (name, col, items) in enumerate(cols):
        cx = 30 + ci * 240
        p.append(rect(cx, 100, 220, 320, col[1], col[2], rx=10))
        p.append(text(cx + 18, 128, name, 13.5, col[3], 700))
        p.append(text(cx + 18, 148, "harness 改动", 8.8, MUTED, 500))
        for ii, item in enumerate(items):
            p.append(rect(cx + 16, 166 + ii * 42, 188, 32, WHITE, col[2], rx=6))
            p.append(text(cx + 28, 186 + ii * 42, item, 8.6, BODY, 500))
        p.append(pill(p, cx + 16, 386, 188, 22, "软件工程改进", col, 8.6))

    p.append(rect(30, 444, 690, 72, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(48, 468, "论文的总结：新工具、更紧的输出解析器、更聪明的重试逻辑；模型 checkpoint 全程不变。", 10, INK, 700))
    p.append(text(48, 488, "这和论文第 1 章对 harness 学派的批评一致：scaffold 编辑集中在软件工程卫生，很少带来领域推理。", 9.2, BODY, 500))
    p.append(text(48, 506, "所以 harness 杠杆的价值是“把模型放到可被奖励的位置”，而不是“让模型知道领域模式”。", 9.2, MUTED, 500))

    return "".join(p) + footer(
        "读法：harness 是权重更新的前提（提供 rollout、工具、计时、解析），但它的边际收益会很快触顶。",
        540,
    )


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 570
    p = [header(
        w, h,
        "奖励形状到算法的路由",
        "六个分支并列，按奖励形状择一；这是经验总结，不是受控比较",
    )]

    cards_data = [
        ("PPO + GAE", "密集 + 稳定是瓶颈；多步工具 / 长代码", "value head + clipped surrogate", TEAL),
        ("GRPO", "rollout 便宜；verifier 在 episode 末", "组内归一化 advantage，无 value net", BLUE),
        ("Entropic weighting", "稀疏 + 右偏；正确解稀少但信号强", "softmax w_i ∝ exp(r_i/β)", ORANGE),
        ("REINFORCE + KL", "密集 + 怕能力回退；基座已接近可用", "MC return + KL 锚", PURPLE),
        ("Best-of-N BC", "E[r] ≈ 0；策略梯度数值为零", "top-k rollout 蒸馏做冷启动", GREEN),
        ("DPO", "能排序不能绝对打分；序数信号可靠", "winning / losing 对，无需 RM", RED),
    ]
    for i, (name, when, mech, col) in enumerate(cards_data):
        row = i // 3
        col_i = i % 3
        cx = 24 + col_i * 238
        cy = 100 + row * 190
        p.append(rect(cx, cy, 220, 160, col[1], col[2], rx=10))
        p.append(text(cx + 16, cy + 26, name, 11.6, col[3], 700))
        p.append(line(cx + 16, cy + 36, cx + 204, cy + 36, col[2], 1))
        p.append(text(cx + 16, cy + 58, "何时", 8.4, MUTED, 600))
        for li, ln in enumerate(wrap_text(when, 24)):
            p.append(text(cx + 16, cy + 74 + li * 14, ln, 8.2, BODY, 500))
        p.append(text(cx + 16, cy + 112, "机制", 8.4, MUTED, 600))
        for li, ln in enumerate(wrap_text(mech, 24)):
            p.append(text(cx + 16, cy + 128 + li * 14, ln, 8.2, BODY, 500))
    p.append(rect(24, 490, 702, 40, "#f8fafc", "#e2e8f0", rx=6))
    p.append(text(40, 510, "三个报告任务：LawBench → PPO+GAE；TriMul → entropic；Denoising → GRPO。", 8.6, BODY, 500))
    p.append(text(40, 524, "其余三种来自更广实验，未在本文任务上对照。", 8.6, MUTED, 500))

    return "".join(p) + footer(
        "读法：这张表是“奖励形状 → 算法”的工程启发式，不是“哪个算法更好”的定量结论。",
        558,
    )


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 600
    p = [header(
        w, h,
        "两个杠杆的互补与缺失对照",
        "论文只做了 H vs W+H；左上角的 W-only 是缺失的第四格",
    )]

    # axes
    x0, y0 = 150, 480
    cw, ch = 260, 160
    p.append(line(x0, y0, x0 + 2 * cw, y0, INK, 1.6, marker="arrow"))
    p.append(line(x0, y0, x0, y0 - 2 * ch, INK, 1.6, marker="arrow"))
    p.append(text(x0 + 2 * cw, y0 + 22, "Harness 更新 →", 10, INK, 700, "end"))
    p.append(text(x0 - 12, y0 - 2 * ch - 8, "权重更新 ↑", 10, INK, 700, "end"))

    # cell labels
    p.append(text(x0 + cw / 2, y0 + 22, "冻结", 9, MUTED, 500, "middle"))
    p.append(text(x0 + cw + cw / 2, y0 + 22, "更新", 9, MUTED, 500, "middle"))
    p.append(text(x0 - 14, y0 - ch / 2 + 4, "冻结", 9, MUTED, 500, "end"))
    p.append(text(x0 - 14, y0 - ch - ch / 2 + 4, "更新", 9, MUTED, 500, "end"))

    # bottom-left baseline
    p.append(rect(x0 + 10, y0 - ch + 10, cw - 20, ch - 20, GRAY[1], GRAY[2], rx=8))
    p.append(text(x0 + cw / 2, y0 - ch / 2 - 10, "Baseline", 12.5, INK, 700, "middle"))
    p.append(text(x0 + cw / 2, y0 - ch / 2 + 10, "H 冻结 · W 冻结", 8.8, MUTED, 500, "middle"))
    p.append(text(x0 + cw / 2, y0 - ch / 2 + 28, "初始 scaffold A1", 8.4, BODY, 500, "middle"))

    # bottom-right SIA-H
    p.append(rect(x0 + cw + 10, y0 - ch + 10, cw - 20, ch - 20, TEAL[1], TEAL[2], rx=8))
    p.append(text(x0 + cw + cw / 2, y0 - ch / 2 - 10, "SIA-H", 12.5, TEAL[3], 700, "middle"))
    p.append(text(x0 + cw + cw / 2, y0 - ch / 2 + 10, "H 更新 · W 冻结", 8.8, MUTED, 500, "middle"))
    p.append(text(x0 + cw + cw / 2, y0 - ch / 2 + 28, "harness 上界", 8.4, BODY, 500, "middle"))

    # top-left W-only missing
    p.append(rect(x0 + 10, y0 - 2 * ch + 10, cw - 20, ch - 20, RED[1], RED[2], rx=8, dashed=True, sw=1.6))
    p.append(text(x0 + cw / 2, y0 - 2 * ch + ch / 2 - 10, "W-only", 12.5, RED[3], 700, "middle"))
    p.append(text(x0 + cw / 2, y0 - 2 * ch + ch / 2 + 10, "H 冻结 · W 更新", 8.8, MUTED, 500, "middle"))
    p.append(text(x0 + cw / 2, y0 - 2 * ch + ch / 2 + 28, "论文未做", 9.2, RED[3], 700, "middle"))

    # top-right SIA-W+H
    p.append(rect(x0 + cw + 10, y0 - 2 * ch + 10, cw - 20, ch - 20, NAVY[1], NAVY[2], rx=8))
    p.append(text(x0 + cw + cw / 2, y0 - 2 * ch + ch / 2 - 10, "SIA-W+H", 12.5, NAVY[3], 700, "middle"))
    p.append(text(x0 + cw + cw / 2, y0 - 2 * ch + ch / 2 + 10, "H 更新 · W 更新", 8.8, MUTED, 500, "middle"))
    p.append(text(x0 + cw + cw / 2, y0 - 2 * ch + ch / 2 + 28, "论文的主结果", 8.4, BODY, 500, "middle"))

    p.append(rect(30, 510, 690, 52, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(48, 532, "为什么缺这一格：没有 W-only，就不能说“两个杠杆互补，缺一不可”；", 9.4, INK, 600))
    p.append(text(48, 550, "只能说明“在 harness 之上加权重有用”。前者是机制主张，后者是工程结论。", 9.4, MUTED, 500))

    return "".join(p) + footer(
        "读法：SIA 的 2×2 缺了左上角；这是整篇论文最值得补的一个实验。",
        588,
    )


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 620
    p = [header(
        w, h,
        "自改进系统的版图",
        "横轴 = 编辑 harness 的深度；纵轴 = 编辑权重的深度；坐标是粗粒度示意，不是定量评分",
    )]
    x0, y0 = 110, 500
    tw, th = 560, 380
    p.append(rect(x0, y0 - th, tw, th, "#ffffff", "#e2e8f0", rx=4))
    # quadrant shading
    p.append(rect(x0 + tw / 2, y0 - th, tw / 2, th / 2, BLUE[1], None, rx=0, opacity=0.6))
    p.append(rect(x0, y0 - th, tw / 2, th / 2, ORANGE[1], None, rx=0, opacity=0.5))
    p.append(rect(x0, y0 - th / 2, tw / 2, th / 2, GRAY[1], None, rx=0, opacity=0.6))
    p.append(rect(x0 + tw / 2, y0 - th / 2, tw / 2, th / 2, TEAL[1], None, rx=0, opacity=0.6))
    # axes
    p.append(line(x0, y0, x0 + tw, y0, INK, 1.6, marker="arrow"))
    p.append(line(x0, y0, x0, y0 - th, INK, 1.6, marker="arrow"))
    p.append(line(x0 + tw / 2, y0, x0 + tw / 2, y0 - th, GRID, 1.2, dashed=True))
    p.append(line(x0, y0 - th / 2, x0 + tw, y0 - th / 2, GRID, 1.2, dashed=True))
    p.append(text(x0 + tw, y0 + 22, "编辑 harness →", 10, INK, 700, "end"))
    p.append(text(x0 - 12, y0 - th - 8, "编辑权重 ↑", 10, INK, 700, "end"))
    p.append(text(x0 + tw / 4, y0 - th + 22, "只改权重", 10, MUTED, 700, "middle"))
    p.append(text(x0 + 3 * tw / 4, y0 - th + 22, "两个都改", 10, BLUE[3], 700, "middle"))
    p.append(text(x0 + tw / 4, y0 - th / 2 + 22, "两个都不改", 10, MUTED, 700, "middle"))
    p.append(text(x0 + 3 * tw / 4, y0 - th / 2 + 22, "只改 harness", 10, TEAL[3], 700, "middle"))

    def pt(hx, wy):
        # hx, wy in [0,3]
        return x0 + hx / 3 * tw, y0 - wy / 3 * th

    systems = [
        ("ReAct", 0.25, 0.35, GRAY),
        ("AutoResearcher", 0.3, 0.12, GRAY),
        ("Voyager", 1.5, 0.6, TEAL),
        ("Self-Refine / Reflexion", 1.3, 0.22, TEAL),
        ("FunSearch", 0.85, 0.78, TEAL),
        ("DGM", 2.15, 0.35, TEAL),
        ("Meta-Harness", 2.7, 0.58, TEAL),
        ("Hyperagents", 2.9, 0.82, TEAL),
        ("STaR", 0.35, 1.9, ORANGE),
        ("TTRL", 0.3, 2.45, ORANGE),
        ("Discover-TTT", 0.3, 2.7, ORANGE),
        ("EUREKA", 1.25, 1.85, PURPLE),
        ("SIA", 2.6, 2.55, NAVY),
    ]
    for name, hx, wy, col in systems:
        px, py = pt(hx, wy)
        r = 7 if name == "SIA" else 5
        p.append(dot(px, py, r, col[0], WHITE, 1.5))
        anchor = "start"
        dx = 10
        if hx > 2.2:
            anchor = "end"
            dx = -10
        p.append(text(px + dx, py + 4, name, 8.6, col[3], 700 if name == "SIA" else 500, anchor))

    p.append(rect(30, 540, 690, 48, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(48, 562, "这张图不排名：Hyperagents 在 harness 轴更深，Discover-TTT 在权重轴更深，SIA 的位置是“两个都做，但每个都不是最深”。", 9, INK, 600))
    p.append(text(48, 579, "SIA 的贡献是把两个轴接进一个闭环，而不是在每个轴上都做到极致。", 9, MUTED, 500))

    return "".join(p) + footer(
        "坐标是示意：0 = 不编辑，3 = 深度编辑；同一系统内部的编辑深度也有差异，图中只取一个代表点。",
        608,
    )


# ------------------------------------------------------------------ fig13
def fig13():
    w, h = 750, 600
    p = [header(
        w, h,
        "证据边界：哪些结论成立，哪些还没有",
        "把论文的主张分成三档：已支持 / 部分支持 / 未建立",
    )]

    cols = [
        ("已支持", GREEN, [
            "三个任务上 W+H 严格优于 H",
            "三个任务上 W+H 超过前 SOTA",
            "harness 改动是软件工程类",
            "权重改动是领域模式类",
            "六种算法可按奖励形状路由",
        ]),
        ("部分支持", ORANGE, [
            "“两个杠杆互补，谁也不饱和谁”",
            "“Feedback-Agent 动态选择动作”",
            "“Task-agnostic”",
            "“权重发现了 harness 发现不了的模式”",
        ]),
        ("未建立", RED, [
            "W-only 对照",
            "compute-matched 对照",
            "方差 / 多 seed",
            "监督学习 baseline",
            "选择策略消融",
            "跨任务迁移",
            "改进机制的自我改进",
            "耦合 Goodhart 的实证",
        ]),
    ]
    for ci, (name, col, items) in enumerate(cols):
        cx = 24 + ci * 238
        p.append(rect(cx, 100, 220, 330, col[1], col[2], rx=10))
        p.append(text(cx + 16, 128, name, 13.5, col[3], 700))
        for ii, item in enumerate(items):
            p.append(dot(cx + 20, 152 + ii * 34, 3, col[0], WHITE, 1))
            for li, ln in enumerate(wrap_text(item, 22)):
                p.append(text(cx + 30, 156 + ii * 34 + li * 13, ln, 8.6, BODY, 500))

    p.append(rect(24, 452, 702, 76, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(42, 476, "最硬的证据：在三个 verifier-rich 任务上，harness 循环之后加权重更新有显著帮助。", 10, INK, 700))
    p.append(text(42, 496, "最软的证据：两个杠杆互补、动态选择、task-agnostic。这些是有道理的假设，不是被证明的结论。", 9.2, BODY, 500))
    p.append(text(42, 514, "论文的诚实之处：明确写了耦合 Goodhart。疏漏之处：没有提 W-only、compute、方差这三个更基本的方法论缺口。", 9.2, MUTED, 500))

    return "".join(p) + footer(
        "读法：把论文的主张和证据分开；不要用“超过前 SOTA”去支撑“通用自改进 AI”的结论。",
        576,
    )


# ------------------------------------------------------------------ fig14
def fig14():
    w, h = 750, 600
    p = [header(
        w, h,
        "把 SIA 搬进自己项目：最小闭环",
        "六步循环 + 十条检查；先审计 verifier，再谈两个杠杆",
    )]

    # steps: one row of six cards
    steps = [
        ("1", "定义 U + V", "任务规格 + 确定性验证器", GRAY),
        ("2", "Meta 初始化", "生成 scaffold A1", PURPLE),
        ("3", "沙箱执行", "记录完整轨迹 τ_g", TEAL),
        ("4", "Feedback 分析", "源码 + 轨迹 + 指标", ORANGE),
        ("5", "选择动作", "H 或 W", BLUE),
        ("6", "预算控制", "保留 scaffold / 轨迹 / 成本", NAVY),
    ]
    for i, (num, title, sub, col) in enumerate(steps):
        cx = 18 + i * 120
        cy = 100
        p.append(rect(cx, cy, 112, 150, col[1], col[2], rx=9))
        p.append(dot(cx + 20, cy + 24, 11, col[0], WHITE, 1.4))
        p.append(text(cx + 20, cy + 28, num, 9.2, WHITE, 700, "middle"))
        p.append(text(cx + 36, cy + 28, title, 9.4, col[3], 700))
        for li, ln in enumerate(wrap_text(sub, 13)):
            p.append(text(cx + 12, cy + 58 + li * 14, ln, 7.8, BODY, 500))
        if i < 5:
            p.append(line(cx + 112, cy + 75, cx + 120, cy + 75, LINE, 1.4, marker="arrow"))

    # checklist
    p.append(rect(18, 282, 714, 202, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(36, 308, "十条检查", 12, INK, 700))
    checks = [
        "先审计 verifier：两个杠杆优化同一个 V",
        "记录完整轨迹，不只记分数",
        "先跑 H-only，建立 harness 上界",
        "再跑 W-only，补上论文缺的对照",
        "做 compute-matched 对照",
        "先测奖励形状，再选 RL 算法",
        "保留 KL 锚，防止能力回退",
        "留出 OOD 任务 / scaffold，测耦合 Goodhart",
        "限制 Meta-Agent 的权力：沙箱、只读、预算",
        "报告每点成本：GPU 小时 / 美元",
    ]
    for i, item in enumerate(checks):
        col = i % 2
        row = i // 2
        cx = 36 + col * 350
        cy = 336 + row * 28
        p.append(dot(cx, cy - 3, 2.6, GREEN[0], WHITE, 1))
        p.append(text(cx + 10, cy, item, 8.8, BODY, 500))

    p.append(rect(18, 506, 714, 34, BLUE[1], BLUE[2], rx=6))
    p.append(text(36, 527, "顺序建议：H-only 三轮 → 看边际收益 → 上最便宜的 W（GRPO / Best-of-N 冷启动）→ 再考虑 PPO / entropic。", 8.6, BLUE[3], 600))

    return "".join(p) + footer(
        "最重要的工程判断：如果你的任务没有确定性、便宜、faithful 的 verifier，SIA 的两个杠杆都不适用。",
        572,
    )


def main():
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in (
        ("fig01-overview", fig01),
        ("fig02-two-silos", fig02),
        ("fig03-architecture", fig03),
        ("fig04-two-levers", fig04),
        ("fig05-lawbench", fig05),
        ("fig06-trimul", fig06),
        ("fig07-denoising", fig07),
        ("fig08-ablation-delta", fig08),
        ("fig09-harness-changes", fig09),
        ("fig10-reward-routing", fig10),
        ("fig11-complementarity", fig11),
        ("fig12-landscape", fig12),
        ("fig13-evidence-boundary", fig13),
        ("fig14-blueprint", fig14),
    ):
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
