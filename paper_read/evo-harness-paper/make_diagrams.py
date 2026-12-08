#!/usr/bin/env python3
"""Generate the twelve diagrams for the Evo-Harness article.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")
CYAN = ("#0891b2", "#ecfeff", "#a5f3fc", "#155e75")
SALMON = ("#ea580c", "#fff7ed", "#fed7aa", "#9a3412")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def text_width(value: str, size: float) -> float:
    total = 0.0
    for ch in value:
        total += size if ord(ch) > 127 else size * 0.56
    return total


def _tokens(value: str) -> list[str]:
    tokens: list[str] = []
    buf = ""
    for ch in value:
        if ord(ch) > 127:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
        elif ch == " ":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(" ")
        else:
            buf += ch
    if buf:
        tokens.append(buf)
    return tokens


def wrap_text(value: str, max_width: float, size: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for tok in _tokens(value):
        candidate = cur + tok
        if cur and text_width(candidate, size) > max_width:
            if tok == " ":
                lines.append(cur)
                cur = ""
            elif text_width(tok, size) > max_width:
                lines.append(cur)
                cur = ""
                for ch in tok:
                    if cur and text_width(cur + ch, size) > max_width:
                        lines.append(cur)
                        cur = ch
                    else:
                        cur += ch
            else:
                lines.append(cur)
                cur = tok
        else:
            cur = candidate
    if cur:
        lines.append(cur)
    return lines


def text_block(p, x, y, value, max_width, size=10, color=BODY,
               weight=400, anchor="start", step=None):
    step = step or size * 1.5
    for i, line in enumerate(wrap_text(value, max_width, size)):
        p.append(text(x, y + i * step, line, size, color, weight, anchor))
    return y + len(wrap_text(value, max_width, size)) * step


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
        ("arrow-cyan", CYAN[0]),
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
    p.append(text(x + w / 2, y + (h / 2 - 2 if sub else h / 2 + 4), label, label_size, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, BODY, 500, "middle"))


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


def legend_item(p, x, y, color, label, size=9.2):
    p.append(rect(x, y - 8, 11, 11, color, None, rx=2))
    p.append(text(x + 16, y + 1, label, size, BODY, 500))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 470
    p = [header(
        w, h,
        "两种使用经验的方式",
        "经验复用召回案例；技能编译产出指导",
    )]

    # Panel A
    p.append(rect(24, 92, 338, 258, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(44, 118, "A. 经验复用", 13, BLUE[3], 700))
    boxes = [
        (44, 138, "过去的执行", "多次 rollout", "案例库", "存轨迹 / 案例", 160),
        (44, 220, "过滤 / 检索", "找相似任务", "套用案例", "照搬上次做法", 160),
    ]
    # top row
    arrow_box(p, 44, 138, 88, 62, "过去的执行", "多次 rollout", BLUE, 10.2, 8.4)
    arrow_box(p, 154, 138, 88, 62, "案例库", "存轨迹/案例", TEAL, 10.2, 8.4)
    arrow_box(p, 264, 138, 82, 62, "检索", "找相似任务", ORANGE, 10.2, 8.4)
    p.append(line(132, 169, 152, 169, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(242, 169, 262, 169, TEAL[0], 1.8, marker="arrow-teal"))
    # bottom row (snake: top left→right, down, bottom right→left)
    arrow_box(p, 264, 220, 82, 62, "过滤", "去掉噪声", GRAY, 10.2, 8.4)
    arrow_box(p, 154, 220, 88, 62, "套用", "照搬做法", ORANGE, 10.2, 8.4)
    arrow_box(p, 44, 220, 88, 62, "结果", "可能错配", RED, 10.2, 8.4)
    p.append(line(264, 251, 244, 251, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(line(154, 251, 134, 251, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(305, 200, 305, 218, TEAL[0], 1.6, marker="arrow-teal"))
    text_block(p, 44, 306, "回答：上次遇到类似任务时，发生了什么？", 288, 9.6, MUTED, 500)

    # Panel B
    p.append(rect(388, 92, 338, 258, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(408, 118, "B. 技能编译", 13, BLUE[3], 700))
    arrow_box(p, 408, 138, 88, 62, "过去的执行", "一次失败", BLUE, 10.2, 8.4)
    arrow_box(p, 518, 138, 88, 62, "编译", "提炼规则", TEAL, 10.2, 8.4)
    arrow_box(p, 628, 138, 88, 62, "技能库", "结构化条目", PURPLE, 10.2, 8.4)
    p.append(line(496, 169, 516, 169, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(606, 169, 626, 169, TEAL[0], 1.8, marker="arrow-teal"))
    arrow_box(p, 408, 220, 88, 62, "选择", "按任务召回", GRAY, 10.2, 8.4)
    arrow_box(p, 518, 220, 88, 62, "注入", "进上下文", ORANGE, 10.2, 8.4)
    arrow_box(p, 628, 220, 88, 62, "指导", "下一次行动", GREEN, 10.2, 8.4)
    p.append(line(496, 251, 516, 251, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(line(606, 251, 626, 251, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(672, 200, 672, 218, PURPLE[0], 1.6, marker="arrow-purple"))
    text_block(p, 408, 306, "回答：下次遇到这类任务，应该怎么做？", 288, 9.6, MUTED, 500)

    p.append(rect(24, 372, 702, 52, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 393, "复用是检索问题，编译是产品问题", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 411, "Evo-Harness 不保存整条轨迹，而是把失败压成可检索、可编辑、有作用域的技能", 9.4, BODY, 500, "middle"))
    p.append(footer("来源：论文 Figure 1、Figure 2；图为本文重绘。", 452))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 520
    p = [header(
        w, h,
        "离线学习、在线任务流与 Evo-Harness",
        "真实部署不是先收集再挖掘，而是边做边编译",
    )]

    # Panel A
    p.append(rect(24, 92, 224, 330, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(40, 118, "(a) 离线经验学习", 11.5, BLUE[3], 700))
    for i, (label, sub) in enumerate([
        ("收集大量执行", "trajectory pool"),
        ("离线挖掘模式", "反思 / 聚类 / 规则"),
        ("迭代技能库", "反复评估"),
        ("部署到新任务", "一次性迁移"),
    ]):
        y = 136 + i * 68
        arrow_box(p, 44, y, 184, 52, label, sub, BLUE if i < 3 else GREEN, 10.2, 8.2)
        if i < 3:
            p.append(line(136, y + 52, 136, y + 66, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(text(44, 408, "先攒经验，再学习", 9.4, MUTED, 500))

    # Panel B
    p.append(rect(262, 92, 224, 330, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(278, 118, "(b) 真实在线任务流", 11.5, ORANGE[3], 700))
    for i in range(4):
        y = 136 + i * 68
        p.append(rect(282, y, 184, 52, WHITE, "#e2e8f0", rx=8))
        p.append(text(298, y + 21, f"Task {i + 1}", 10.2, INK, 700))
        p.append(text(298, y + 38, "一次执行 · 结果与反馈", 8.4, MUTED, 500))
        if i < 3:
            p.append(line(374, y + 52, 374, y + 66, ORANGE[0], 1.6, marker="arrow-orange"))
    p.append(text(282, 408, "每个任务只给一次机会", 9.4, MUTED, 500))

    # Panel C
    p.append(rect(500, 92, 226, 330, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(516, 118, "(c) Evo-Harness", 11.5, BLUE[3], 700))
    for i in range(4):
        y = 136 + i * 68
        label = f"Task {i + 1}"
        sub = "用 H" + str(i + 1) + " 执行" if i < 3 else "继续流"
        arrow_box(p, 520, y, 186, 52, label, sub, BLUE if i % 2 == 0 else TEAL, 10.2, 8.2)
        if i < 3:
            p.append(line(613, y + 52, 613, y + 66, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(text(520, 408, "执行后立刻编译，下一题就用", 9.4, MUTED, 500))

    p.append(rect(24, 438, 702, 48, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 458, "离线：先攒经验再学；在线：学到的立刻用于下一个任务", 11, GREEN[3], 700, "middle"))
    p.append(text(375, 475, "Evo-Harness 的“online”是批级在线：每 16 个任务更新一次，不是逐题更新", 9.2, BODY, 500, "middle"))
    p.append(footer("来源：论文 Figure 2、§3.1、附录 F。", 505))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 620
    p = [header(
        w, h,
        "Evo-Harness 的在线循环",
        "任务批次 → 选择/注入 → 冻结求解器 → 反思 → 进化器 → 下一版 harness",
    )]

    arrow_box(p, 30, 108, 145, 62, "任务批次 B_i", "m_i 个任务", BLUE, 11, 8.6)
    arrow_box(p, 210, 108, 120, 62, "选择器", "Select top-b", TEAL, 11, 8.6)
    arrow_box(p, 365, 108, 105, 62, "注入", "Inject", ORANGE, 11, 8.6)
    arrow_box(p, 505, 108, 205, 62, "冻结求解器 A", "参数不动", PURPLE, 11, 8.6)
    p.append(line(175, 139, 208, 139, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(330, 139, 363, 139, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(470, 139, 503, 139, ORANGE[0], 1.8, marker="arrow-orange"))

    p.append(rect(505, 210, 205, 78, "#f5f3ff", "#c4b5fd", rx=8))
    p.append(text(607, 234, "执行上下文 c_ij", 10.6, PURPLE[3], 700, "middle"))
    p.append(text(607, 254, "x, τ, y, f", 10.2, BODY, 500, "middle"))
    p.append(text(607, 272, "指令 / 轨迹 / 结果 / 反馈", 8.4, MUTED, 500, "middle"))
    p.append(line(607, 170, 607, 208, PURPLE[0], 1.6, marker="arrow-purple"))

    arrow_box(p, 350, 222, 125, 58, "执行反思", "仅失败/负反馈", RED, 10.6, 8.4)
    p.append(line(503, 248, 477, 248, RED[0], 1.8, marker="arrow-red"))

    arrow_box(p, 180, 222, 145, 58, "候选记忆 R_i", "四元组", ORANGE, 10.6, 8.4)
    p.append(line(348, 251, 327, 251, ORANGE[0], 1.8, marker="arrow-orange"))

    p.append(rect(150, 330, 220, 100, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(260, 354, "进化器 Evolver", 11.2, BLUE[3], 700, "middle"))
    p.append(text(260, 374, "CompileTaskType", 9.6, BODY, 500, "middle"))
    p.append(text(260, 392, "+ CompileCrossTask", 9.6, BODY, 500, "middle"))
    p.append(text(260, 412, "过滤 · 合并 · 改写 · 提升", 8.6, MUTED, 500, "middle"))
    p.append(line(252, 280, 252, 328, ORANGE[0], 1.8, marker="arrow-orange"))

    arrow_box(p, 400, 335, 155, 84, "编辑 O_i", "ADD / MERGE / REVISE / SKIP", TEAL, 10.6, 8.2)
    p.append(line(370, 380, 398, 380, BLUE[0], 1.8, marker="arrow-blue"))

    arrow_box(p, 585, 345, 125, 64, "H_{i+1}", "ApplyEdits", GREEN, 11, 8.6)
    p.append(line(555, 380, 583, 380, TEAL[0], 1.8, marker="arrow-teal"))

    # loop back to selector
    p.append(rect(30, 330, 90, 60, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(75, 354, "当前 H_i", 10.4, INK, 700, "middle"))
    p.append(text(75, 372, "技能条目", 8.4, MUTED, 500, "middle"))
    p.append(polyline([(585, 409), (585, 440), (75, 440), (75, 392)], GREEN[0], 1.8, marker="arrow-green"))
    p.append(text(330, 435, "下一批使用更新后的 harness", 8.8, MUTED, 500, "middle"))
    p.append(polyline([(120, 360), (120, 185), (208, 150)], BLUE[0], 1.6, dashed=True, marker="arrow-blue"))

    p.append(rect(24, 470, 702, 92, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 492, "批大小 16：让进化器能跨任务比较，提炼通用模式", 10.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 512, "库容量：通用技能 ≤ 5，每个主题 ≤ 5；选择器统一用 Claude Sonnet 4.5", 9.2, BODY, 500, "middle"))
    p.append(text(375, 532, "同一形式在 |B_i| = 1 时退化为逐题的主题级更新", 9.2, MUTED, 500, "middle"))
    p.append(footer("来源：论文 Figure 3、Algorithm 1、附录 F。", 590))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 500
    p = [header(
        w, h,
        "一次编译的解剖",
        "候选记忆四元组 → 四种编辑 → 两层技能",
    )]

    # left: candidate memory
    p.append(rect(24, 96, 214, 286, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(42, 122, "候选记忆 r", 12.5, INK, 700))
    rows = [
        ("lesson", "这次失败教会什么", BLUE),
        ("trigger", "什么情况下召回", TEAL),
        ("evidence", "来自哪次执行 / 哪个信号", ORANGE),
        ("scope_hint", "通用还是主题", PURPLE),
    ]
    for i, (k, v, c) in enumerate(rows):
        y = 142 + i * 56
        p.append(rect(38, y, 186, 46, c[1], c[2], rx=7))
        p.append(text(48, y + 18, k, 9.8, c[3], 700))
        p.append(text(48, y + 35, v, 8.8, BODY, 500))

    # middle: edits
    p.append(rect(256, 96, 196, 286, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(274, 122, "四种编辑", 12.5, INK, 700))
    edits = [
        ("ADD", "新增一条技能", GREEN),
        ("MERGE", "合并重复/互补", TEAL),
        ("REVISE", "修正错误、收窄范围", ORANGE),
        ("SKIP", "丢弃噪声与过度具体", RED),
    ]
    for i, (k, v, c) in enumerate(edits):
        y = 140 + i * 58
        p.append(rect(270, y, 168, 48, c[1], c[2], rx=7))
        p.append(text(282, y + 19, k, 10.2, c[3], 700))
        p.append(text(282, y + 36, v, 8.6, BODY, 500))

    # right: two-level harness
    p.append(rect(470, 96, 256, 286, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(488, 122, "两层 harness", 12.5, BLUE[3], 700))
    p.append(rect(486, 138, 224, 66, WHITE, "#bfdbfe", rx=7))
    p.append(text(498, 158, "通用技能（≤5）", 10, BLUE[3], 700))
    p.append(text(498, 176, "跨任务的规划 / 验证 / 恢复纪律", 8.4, BODY, 500))
    p.append(text(498, 192, "例：先读完整失败断言", 8.0, MUTED, 500))
    for i, label in enumerate(["主题 A（≤5）", "主题 B（≤5）"]):
        y = 218 + i * 72
        p.append(rect(486, y, 224, 60, WHITE, "#bfdbfe", rx=7))
        p.append(text(498, y + 19, label, 9.8, BLUE[3], 700))
        p.append(text(498, y + 36, "局部操作知识 / 接口 / 格式", 8.2, BODY, 500))
        example = "例：创建与禁用是两个操作" if i == 0 else "例：先读完整失败断言"
        p.append(text(498, y + 50, example, 7.8, MUTED, 500))

    p.append(rect(24, 400, 702, 52, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 421, "编译不是追加：过滤、合并、改写、提升", 11.2, GREEN[3], 700, "middle"))
    p.append(text(375, 439, "产出的是可检索、可编辑、有作用域的指导，而不是一条条原始轨迹", 9.2, BODY, 500, "middle"))
    p.append(footer("来源：论文 §3.2、§3.3、Appendix E、Appendix F。", 485))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 520
    p = [header(
        w, h,
        "五个基准上的主结果",
        "Evo-Harness 全部第一；TerminalBench-2 的领先最大",
    )]

    x0, y0, cw, ch = 80, 112, 630, 300
    ymin, ymax = 0, 100
    chart_frame(p, x0, y0, cw, ch, ymin, ymax, 5)

    groups = ["CL-Bench", "TerminalBench-2", "SWE-bench Lite", "τ-bench", "WebArena-Inf."]
    series = [
        ("No-Evolve", [29.54, 62.92, 63.67, 72.73, 72.50], "#94a3b8"),
        ("XSkill", [31.44, 66.29, 64.67, 73.94, 73.75], "#93c5fd"),
        ("Evo-Harness", [34.02, 73.03, 67.00, 76.97, 76.25], BLUE[0]),
    ]
    group_w = cw / len(groups)
    bar_w = 26
    gap = 3
    start = group_w / 2 - (len(series) * bar_w + (len(series) - 1) * gap) / 2

    for gi, label in enumerate(groups):
        gx = x0 + gi * group_w
        for si, (name, values, color) in enumerate(series):
            v = values[gi]
            bx = gx + start + si * (bar_w + gap)
            bh = v / ymax * ch
            bar(p, bx, y0 + ch, bar_w, bh, color)
            p.append(text(bx + bar_w / 2, y0 + ch - bh - 5, f"{v:.2f}", 7.6, INK if name == "Evo-Harness" else MUTED, 700 if name == "Evo-Harness" else 500, "middle"))
        p.append(text(gx + group_w / 2, y0 + ch + 20, label, 8.8, BODY, 500, "middle"))

    # delta annotations
    p.append(text(x0 + group_w * 1.5, y0 + 18, "+10.11", 10, RED[0], 700, "middle"))
    p.append(line(x0 + group_w * 1.5, y0 + 24, x0 + group_w * 1.5, y0 + ch - 235, RED[0], 1.2, dashed=True))

    legend_y = 444
    for i, (name, _, color) in enumerate(series):
        legend_item(p, 150 + i * 170, legend_y, color, name, 9.4)
    p.append(footer("纵轴为成功率（%），0–100；数值取论文表 1，三次运行平均。", 492))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 530
    p = [header(
        w, h,
        "模型泛化：强模型受益更大",
        "CL-Bench 总分与类别增量；PTE 最稳，EDS 最不稳",
    )]

    # Left: overall delta by model
    p.append(rect(24, 92, 344, 330, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(42, 118, "CL-Bench 总分提升", 12.2, INK, 700))
    models = [
        ("Opus 4.7", 3.7), ("Opus 4.6", 4.5), ("Opus 4.5", 3.8),
        ("Kimi-K2.5", 1.1), ("GPT-OSS", 0.8),
    ]
    bx0, bx1 = 150, 340
    for i, (name, v) in enumerate(models):
        y = 146 + i * 52
        p.append(text(138, y + 12, name, 9.6, BODY, 500, "end"))
        bw = v / 5 * (bx1 - bx0)
        p.append(rect(bx0, y, bw, 22, BLUE[0] if name.startswith("Opus") else "#93c5fd", None, rx=3))
        p.append(text(bx0 + bw + 8, y + 15, f"+{v:.1f}", 9.2, INK, 700))
    p.append(line(bx0, 410, bx1, 410, LINE, 1.2))
    p.append(text(245, 426, "总分为 5 个模型各自的 All 指标增量", 8.4, MUTED, 500, "middle"))

    # Right: category delta for Opus 4.6
    p.append(rect(382, 92, 344, 330, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(400, 118, "Opus 4.6 类别增量", 12.2, INK, 700))
    cats = [("DKR", 4.2), ("EDS", -2.5), ("PTE", 9.8), ("RSA", 3.5), ("All", 4.5)]
    zero_x = 560
    scale = 13.0  # px per point
    for i, (name, v) in enumerate(cats):
        y = 146 + i * 52
        p.append(text(505, y + 12, name, 9.6, BODY, 500, "end"))
        bw = abs(v) * scale
        if v >= 0:
            p.append(rect(zero_x, y, bw, 22, GREEN[0], None, rx=3))
            p.append(text(zero_x + bw + 6, y + 15, f"+{v:.1f}", 9.2, GREEN[3], 700))
        else:
            p.append(rect(zero_x - bw, y, bw, 22, RED[0], None, rx=3))
            p.append(text(zero_x - bw / 2, y + 15, f"{v:.1f}", 8.4, WHITE, 700, "middle"))
    p.append(line(zero_x, 138, zero_x, 410, INK, 1.2))
    p.append(text(560, 426, "零点为 No-Evolve；PTE +9.8，EDS -2.5", 8.4, MUTED, 500, "middle"))

    p.append(rect(24, 440, 702, 48, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 460, "PTE 五个模型全部提升；EDS 对过于具体的指导更敏感", 10.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 477, "强 Claude 模型 +3.7 到 +4.5；Kimi-K2.5 与 GPT-OSS 只有 +1.1 / +0.8", 9.2, BODY, 500, "middle"))
    p.append(footer("来源：论文表 2、§4.3。", 508))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 520
    p = [header(
        w, h,
        "Harness 学到了什么",
        "环境决定技能形态：WebArena 学工作流，Terminal 学恢复，τ-bench 学工具操作",
    )]

    categories = [
        ("工作流 / 程序", "#2563eb"),
        ("工具 / API", "#0891b2"),
        ("验证 / 恢复", "#0f766e"),
        ("领域 / 数据推理", "#dc2626"),
        ("输出 / 约束", "#fb923c"),
    ]
    rows = [
        ("CL-Bench", [("工作流 / 程序", 5), ("工具 / API", 1), ("验证 / 恢复", 9), ("领域 / 数据推理", 38), ("输出 / 约束", 47)]),
        ("SWE-bench Lite", [("工作流 / 程序", 91), ("工具 / API", 0), ("验证 / 恢复", 4), ("领域 / 数据推理", 0), ("输出 / 约束", 5)]),
        ("TerminalBench-2", [("工作流 / 程序", 20), ("工具 / API", 0), ("验证 / 恢复", 80), ("领域 / 数据推理", 0), ("输出 / 约束", 0)]),
        ("τ-bench", [("工作流 / 程序", 0), ("工具 / API", 60), ("验证 / 恢复", 0), ("领域 / 数据推理", 40), ("输出 / 约束", 0)]),
        ("WebArena-Inf.", [("工作流 / 程序", 100), ("工具 / API", 0), ("验证 / 恢复", 0), ("领域 / 数据推理", 0), ("输出 / 约束", 0)]),
    ]

    x0, x1 = 185, 710
    for ri, (label, segs) in enumerate(rows):
        y = 110 + ri * 58
        p.append(text(172, y + 22, label, 9.8, INK, 700, "end"))
        p.append(rect(x0, y, x1 - x0, 34, "#f8fafc", "#e2e8f0", rx=3))
        cx = x0
        for name, pct in segs:
            if pct <= 0:
                continue
            bw = (x1 - x0) * pct / 100
            color = dict(categories)[name]
            p.append(rect(cx, y, bw, 34, color, None, rx=0))
            if pct >= 8:
                p.append(text(cx + bw / 2, y + 22, f"{pct}%", 8.6, WHITE, 700, "middle"))
            cx += bw
        p.append(rect(x0, y, x1 - x0, 34, "none", "#e2e8f0", rx=3))

    # legend
    for i, (name, color) in enumerate(categories):
        x = 40 + (i % 3) * 235
        y = 442 + (i // 3) * 24
        legend_item(p, x, y, color, name, 9.0)

    p.append(rect(24, 390, 702, 30, "#f0f7ff", "#bfdbfe", rx=6))
    p.append(text(375, 410, "技能分布是按基准分别统计的；harness 在适配各自环境的操作结构", 9.4, BLUE[3], 600, "middle"))
    p.append(footer("来源：论文 Figure 4；占比为本文按图估算，四舍五入到整数。", 505))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 660
    p = [header(
        w, h,
        "Harness 学到的五条操作纪律",
        "不是“要更仔细”，而是“下一步具体做什么”",
    )]

    headers = [("任务", 30, 130), ("基线失败信号", 170, 225), ("进化后学到的技能", 410, 310)]
    for label, x, width in headers:
        p.append(text(x, 100, label, 9.8, MUTED, 700))

    rows = [
        ("WebArena\nh10", "轨迹声称两个子目标都完成，验证器发现 “Support Ticket” 仍启用", "创建与禁用是两个独立操作；关闭已有标签用切换，不要删除；分别验证"),
        ("WebArena\nh65", "收件人名字对，但域名错（acme.com 而非 acmecorp.com）", "从权威角色来源取联系人，保留精确邮箱地址，不推断或规范化域名"),
        ("Terminal\nadaptive-rejection-sampler", "反复重跑同一条 R 测试命令，正式测试失败", "反复相似失败后停下来，缩小案例，构造最小复现，再逐步加回复杂度"),
        ("SWE-bench\ndjango-11133", "源码搜索后超时，测试尝试失败", "先读完整失败断言，匹配精确期望行为，提交前跑针对性测试"),
        ("TAU-Bench\nretail_task_5", "数据库验证失败，疑似部分执行或工具选错", "枚举每一个请求操作，按订单状态选工具，确认响应覆盖完整列表"),
    ]
    for i, (task, failure, skill) in enumerate(rows):
        y = 112 + i * 98
        fill = "#ffffff" if i % 2 == 0 else "#f8fafc"
        p.append(rect(24, y, 702, 88, fill, "#e2e8f0", rx=8))
        # task cell
        p.append(rect(34, y + 10, 126, 68, "#eff6ff", "#bfdbfe", rx=6))
        ty = y + 30
        for line in task.split("\n"):
            p.append(text(97, ty, line, 9.0 if len(line) < 20 else 7.6, BLUE[3], 700, "middle"))
            ty += 16
        # failure
        text_block(p, 176, y + 26, failure, 220, 8.8, BODY, 500, "start", 15)
        # skill
        text_block(p, 416, y + 26, skill, 300, 8.8, GREEN[3], 600, "start", 15)

    p.append(rect(24, 606, 702, 24, "#f0fdf4", "#bbf7d0", rx=6))
    p.append(text(375, 623, "这些技能都可以从一次失败里提炼，又能在后续任务里复用", 9.2, GREEN[3], 600, "middle"))
    p.append(footer("来源：论文 Appendix B、Appendix D；每条技能为论文示例的转述。", 650))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 520
    p = [header(
        w, h,
        "消融：General 与 Topic 的分工",
        "两层组合最好；任务越异质，Topic 越重要；任务越偏仓库级，General 越重要",
    )]

    def panel(x, title, values, subtitle):
        p.append(rect(x, 92, 330, 330, "#f8fafc", "#e2e8f0", rx=10))
        p.append(text(x + 18, 118, title, 12.2, INK, 700))
        p.append(text(x + 18, 136, subtitle, 8.4, MUTED, 500))
        cx, cy, cw, ch = x + 34, 154, 262, 220
        ymin, ymax = 0, 5
        chart_frame(p, cx, cy, cw, ch, ymin, ymax, 5)
        labels = ["No", "NoPro", "Gen", "Topic", "Full"]
        colors = ["#94a3b8", "#93c5fd", "#60a5fa", BLUE[0], GREEN[0]]
        bw = 34
        gap = (cw - 5 * bw) / 6
        for i, (label, v) in enumerate(zip(labels, values)):
            bx = cx + gap + i * (bw + gap)
            bh = v / ymax * ch
            bar(p, bx, cy + ch, bw, bh, colors[i])
            p.append(text(bx + bw / 2, cy + ch - bh - 5, f"+{v:.2f}", 7.4, INK, 700, "middle"))
            p.append(text(bx + bw / 2, cy + ch + 16, label, 8.0, BODY, 500, "middle"))
        p.append(text(x + 165, 404, "相对 No-Evolve 的增益（百分点）", 8.0, MUTED, 500, "middle"))

    panel(24, "CL-Bench", [0, 3.74, 0.74, 4.16, 4.48], "No-Evolve 29.54；Topic Only 33.70 接近 Full 34.02")
    panel(384, "SWE-bench Lite", [0, 1.66, 3.00, 0.66, 3.33], "No-Evolve 63.67；General Only 66.67 接近 Full 67.00")

    p.append(text(375, 428, "No = No-Evolve；NoPro = No Propose；Gen = General Only；Topic = Topic Only；Full = Evo-Harness", 7.4, MUTED, 500, "middle"))
    p.append(rect(24, 438, 702, 48, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 458, "CL-Bench 偏 Topic，SWE-bench Lite 偏 General", 10.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 475, "完整方法在两个基准上都最好：两层不是二选一，而是组合", 9.2, BODY, 500, "middle"))
    p.append(footer("来源：论文表 3、§4.4。", 508))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 540
    p = [header(
        w, h,
        "迁移与配对：技能能被谁用上",
        "在线更新最好；强 solver 受益，弱 solver 可能被拖累",
    )]

    # Left: transfer
    p.append(rect(24, 92, 330, 350, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(42, 118, "SWE-bench Lite 迁移", 12.2, INK, 700))
    p.append(text(42, 136, "训练分流技能 vs 测试流在线更新", 8.4, MUTED, 500))
    cx, cy, cw, ch = 58, 156, 270, 230
    ymin, ymax = 64, 76
    chart_frame(p, cx, cy, cw, ch, ymin, ymax, 6)
    labels = ["No-Evolve", "Train-Split", "Online"]
    vals = [68.8, 73.4, 75.0]
    colors = ["#94a3b8", "#93c5fd", BLUE[0]]
    bw = 48
    gap = (cw - 3 * bw) / 4
    for i, (label, v, color) in enumerate(zip(labels, vals, colors)):
        bx = cx + gap + i * (bw + gap)
        bh = (v - ymin) / (ymax - ymin) * ch
        bar(p, bx, cy + ch, bw, bh, color)
        p.append(text(bx + bw / 2, cy + ch - bh - 5, f"{v:.1f}", 8.0, INK, 700, "middle"))
        p.append(text(bx + bw / 2, cy + ch + 16, label, 7.8, BODY, 500, "middle"))
    p.append(text(193, 418, "+1.6：在线更新比训练分流迁移再高一点", 8.4, GREEN[3], 600, "middle"))

    # Right: pairing
    p.append(rect(384, 92, 342, 350, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(402, 118, "求解器—进化器配对", 12.2, INK, 700))
    p.append(text(402, 136, "SWE-bench Lite；Same vs Cross", 8.4, MUTED, 500))
    cx, cy, cw, ch = 420, 156, 280, 230
    ymin, ymax = 50, 80
    chart_frame(p, cx, cy, cw, ch, ymin, ymax, 6)
    groups = [
        ("Opus 4.7", [70.7, 75.3, 76.0]),
        ("Sonnet 4.5", [58.0, 55.3, 55.7]),
    ]
    series = ["No-Evolve", "Same", "Cross"]
    colors = ["#94a3b8", "#93c5fd", BLUE[0]]
    group_w = cw / 2
    bw = 24
    gap = 4
    for gi, (gname, vals) in enumerate(groups):
        gx = cx + gi * group_w
        start = group_w / 2 - (3 * bw + 2 * gap) / 2
        for si, (v, color) in enumerate(zip(vals, colors)):
            bx = gx + start + si * (bw + gap)
            bh = (v - ymin) / (ymax - ymin) * ch
            bar(p, bx, cy + ch, bw, bh, color)
            p.append(text(bx + bw / 2, cy + ch - bh - 5, f"{v:.1f}", 7.2, INK, 700, "middle"))
        p.append(text(gx + group_w / 2, cy + ch + 16, gname, 8.2, BODY, 600, "middle"))
    for i, (name, color) in enumerate(zip(series, colors)):
        legend_item(p, 430 + i * 90, 424, color, name, 7.8)

    p.append(rect(24, 456, 702, 52, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 477, "Opus 上 Cross 76.0 > Same 75.3；Sonnet 上两者都低于 No-Evolve 58.0", 9.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 495, "技能工件相同，求解器能力决定它能不能被用上", 9.0, BODY, 500, "middle"))
    p.append(footer("来源：论文 Figure 5、Figure 6、§4.5；左图纵轴 64–76，右图 50–80。", 528))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 480
    p = [header(
        w, h,
        "反馈 grounding：环境信号比自我判断可靠",
        "Self-Generated 在两个基准上都低于 No-Evolve",
    )]

    def panel(x, title, values, absolute):
        p.append(rect(x, 92, 330, 300, "#f8fafc", "#e2e8f0", rx=10))
        p.append(text(x + 18, 118, title, 12.2, INK, 700))
        cx, cy, cw, ch = x + 38, 140, 254, 210
        ymin, ymax = -3, 5
        chart_frame(p, cx, cy, cw, ch, ymin, ymax, 4)
        zero_y = ypos(cy, ch, ymin, ymax, 0)
        p.append(line(cx, zero_y, cx + cw, zero_y, INK, 1.0))
        labels = ["Self", "Minimal", "Standard"]
        colors = [RED[0], "#93c5fd", GREEN[0]]
        bw = 42
        gap = (cw - 3 * bw) / 4
        for i, (label, v, color) in enumerate(zip(labels, values, colors)):
            bx = cx + gap + i * (bw + gap)
            bh = abs(v) / (ymax - ymin) * ch
            if v >= 0:
                p.append(rect(bx, zero_y - bh, bw, bh, color, None, rx=3))
                p.append(text(bx + bw / 2, zero_y - bh - 5, f"+{v:.2f}", 8.0, INK, 700, "middle"))
            else:
                p.append(rect(bx, zero_y, bw, bh, color, None, rx=3))
                p.append(text(bx + bw / 2, zero_y + bh + 12, f"{v:.2f}", 8.0, RED[3], 700, "middle"))
            p.append(text(bx + bw / 2, cy + ch + 16, label, 8.2, BODY, 500, "middle"))
            p.append(text(bx + bw / 2, cy + ch + 28, f"({absolute[i]})", 7.2, MUTED, 500, "middle"))
        p.append(text(x + 165, 404, "相对 No-Evolve 的增益（百分点）；括号内为绝对分", 7.8, MUTED, 500, "middle"))

    panel(24, "CL-Bench", [-1.58, 0.32, 4.48], ["27.96", "29.86", "34.02"])
    panel(384, "SWE-bench Lite", [-2.00, 3.66, 3.33], ["61.67", "67.33", "67.00"])

    p.append(rect(24, 420, 702, 34, "#fef2f2", "#fca5a5", rx=6))
    p.append(text(375, 442, "没有外部裁判时，自我判断会把噪声写进技能库；有 pass/fail 也比自判可靠", 9.4, RED[3], 600, "middle"))
    p.append(footer("来源：论文表 4、§4.6；Self = Self-Generated，Minimal = 环境 pass/fail，Standard = 诊断反馈。", 468))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 580
    p = [header(
        w, h,
        "证据边界：哪些结论成立，哪些还没有",
        "最稳的读法：可靠反馈 + 可复用结构 + 有能力 solver，三个条件同时满足",
    )]

    supported = [
        "五个真实基准全部高于 No-Evolve 与七个经验/记忆/技能基线",
        "TerminalBench-2 +10.11；程序性任务最受益",
        "两层技能组合最好；CL 偏 Topic，SWE 偏 General",
        "grounded 反馈优于自我判断；Self-Generated 为负",
        "训练分流技能可跨模型迁移；在线更新再 +1.6",
        "强 solver 更能用上技能；弱 solver 可能被拖累",
    ]
    missing = [
        "任意新领域、任意任务分布都能复现同样增益",
        "所有任务类型都受益；EDS 在 Opus 4.6 上 -2.5",
        "两层边界可形式化；每个组件的贡献可加",
        "没有验证器时怎么做；自判能否被校准",
        "任意模型对、任意基准之间都能迁移",
        "如何预先判断一个弱 solver 能不能用上技能",
    ]

    p.append(rect(24, 92, 342, 392, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(42, 120, "论文已支持", 13, GREEN[3], 700))
    for i, s in enumerate(supported):
        y = 148 + i * 54
        p.append(dot(50, y - 3, 2.6, GREEN[0], WHITE, 1))
        text_block(p, 62, y, s, 288, 9.2, BODY, 500, "start", 14)

    p.append(rect(384, 92, 342, 392, "#fff7ed", "#fed7aa", rx=10))
    p.append(text(402, 120, "尚未建立", 13, ORANGE[3], 700))
    for i, s in enumerate(missing):
        y = 148 + i * 54
        p.append(dot(410, y - 3, 2.6, ORANGE[0], WHITE, 1))
        text_block(p, 422, y, s, 288, 9.2, BODY, 500, "start", 14)

    p.append(rect(24, 500, 702, 46, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 520, "把它读成“在合适条件下，在线技能编译能稳定带来增益”是准确的", 9.8, BLUE[3], 700, "middle"))
    p.append(text(375, 537, "读成“任何 agent 都能靠自我反思变强”会过度", 9.0, BODY, 500, "middle"))
    p.append(footer("来源：论文 §4–§5、Limitations；图为本文总结。", 566))
    return "".join(p)


FIGS = {
    "fig01-compile-vs-retrieve": fig01,
    "fig02-offline-vs-online": fig02,
    "fig03-evo-loop": fig03,
    "fig04-compilation-anatomy": fig04,
    "fig05-main-results": fig05,
    "fig06-model-generality": fig06,
    "fig07-skill-taxonomy": fig07,
    "fig08-cases": fig08,
    "fig09-ablation": fig09,
    "fig10-transfer-pairing": fig10,
    "fig11-feedback": fig11,
    "fig12-evidence-boundary": fig12,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGS.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
