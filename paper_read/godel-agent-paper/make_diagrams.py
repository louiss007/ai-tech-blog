#!/usr/bin/env python3
"""Generate the twelve diagrams for the Gödel Agent article.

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


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2):
    p.append(rect(x, y, w, h, color[1], color[2], rx=9))
    p.append(rect(x, y, 6, h, color[0], None, rx=3))
    p.append(text(x + 18, y + 26, title, title_size, color[3], 700))
    yy = y + 48
    for row in body:
        p.append(text(x + 18, yy, row, body_size, BODY, 500))
        yy += 18


def arrow_box(p, x, y, w, h, label, sub, color, label_size=11.5, sub_size=9.2):
    p.append(rect(x, y, w, h, color[1], color[2], rx=8))
    p.append(text(x + w / 2, y + h / 2 - 4, label, label_size, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, MUTED, 400, "middle"))


def badge(p, x, y, w, label, color):
    p.append(rect(x, y, w, 24, color[1], color[2], rx=12))
    p.append(text(x + w / 2, y + 16, label, 9.4, color[3], 700, "middle"))


def bar(p, x, y, w, h, value, max_value, color, label, note=""):
    p.append(text(x, y - 7, label, 10.5, BODY, 600))
    p.append(rect(x, y, w, h, "#f1f5f9", None, rx=5))
    p.append(rect(x, y, max(1, w * value / max_value), h, color[0], None, rx=5))
    p.append(text(x + w + 8, y + h - 5, str(value), 10, color[3], 700))
    if note:
        p.append(text(x + w + 44, y + h - 5, note, 9, MUTED, 400))


def axis(p, x, y, w, h, ymax, ticks, label):
    for i in range(ticks + 1):
        value = ymax * i / ticks
        yy = y + h - h * i / ticks
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 8, yy + 4, f"{value:.2f}" if ymax <= 1 else f"{value:.0f}",
                      9.5, MUTED, 400, "end"))
    p.append(line(x, y, x, y + h, LINE, 1.2))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.2))
    if label:
        p.append(text(x + w / 2, y + h + 36, label, 10.5, MUTED, 500, "middle"))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 500
    p = [header(
        w, h,
        "三种智能体范式：自由度越高，人工设计越少",
        "手写流程 → 固定元算法优化 → 自指智能体：π 与 I 同时被改写",
    )]
    cols = [(38, "手写智能体", "Hand-Designed", GRAY),
            (270, "元学习优化智能体", "Meta-Learning Optimized", BLUE),
            (502, "自指智能体（Gödel Agent）", "Self-Referential", TEAL)]
    for x, title, en, color in cols:
        p.append(rect(x, 96, 210, 300, "#ffffff", color[2], rx=10))
        p.append(text(x + 105, 120, title, 12.5, color[3], 700, "middle"))
        p.append(text(x + 105, 137, en, 9.2, MUTED, 400, "middle"))

    # hand-designed
    x = 56
    arrow_box(p, x, 160, 78, 50, "Draft", "LLM", GRAY, 10, 8.5)
    arrow_box(p, x + 96, 160, 78, 50, "Review", "人写规则", GRAY, 10, 8.5)
    p.append(line(x + 78, 185, x + 94, 185, GRAY[0], 1.8, marker="arrow-gray"))
    arrow_box(p, x + 48, 244, 78, 50, "Refine", "人写规则", GRAY, 10, 8.5)
    p.append(line(x + 135, 210, x + 120, 242, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(text(x + 105, 330, "π 始终不变", 10.5, GRAY[3], 700, "middle"))
    p.append(text(x + 105, 350, "人设计全部模块", 9.5, MUTED, 400, "middle"))

    # meta
    x = 288
    arrow_box(p, x, 160, 78, 50, "Draft", "π_t", BLUE, 10, 8.5)
    arrow_box(p, x + 96, 160, 78, 50, "Review", "反馈 r_t", BLUE, 10, 8.5)
    arrow_box(p, x + 48, 244, 78, 50, "Improve", "固定算法 I", BLUE, 9.5, 8.5)
    p.append(line(x + 78, 185, x + 94, 185, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(x + 135, 210, x + 120, 242, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(x + 87, 244, x + 78, 212, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(x + 105, 330, "π 变，I 固定", 10.5, BLUE[3], 700, "middle"))
    p.append(text(x + 105, 350, "元算法仍由人设计", 9.5, MUTED, 400, "middle"))

    # self-referential
    x = 520
    arrow_box(p, x, 160, 78, 50, "Read code", "self_inspect", TEAL, 9.5, 8.5)
    arrow_box(p, x + 96, 160, 78, 50, "Modify code", "self_update", TEAL, 9.5, 8.5)
    arrow_box(p, x + 48, 244, 78, 50, "Evaluate", "interact", TEAL, 9.5, 8.5)
    p.append(line(x + 78, 185, x + 94, 185, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(x + 135, 210, x + 120, 242, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(x + 87, 244, x + 78, 212, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(text(x + 105, 330, "π 与 I 都变", 10.5, TEAL[3], 700, "middle"))
    p.append(text(x + 105, 350, "修改代码的代码也能改", 9.5, MUTED, 400, "middle"))

    # bottom axis
    p.append(line(40, 428, 710, 428, LINE, 2, marker="arrow"))
    p.append(text(40, 452, "人工设计多、约束多", 9.5, MUTED, 500))
    p.append(text(710, 452, "自由度更高、人工先验更少", 9.5, MUTED, 500, "end"))
    p.append(text(375, 452, "设计空间", 9.5, MUTED, 500, "middle"))
    return "".join(p) + footer("三种范式的核心差别不是模型强弱，而是“谁有权改写策略与元策略”", 484)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 520
    p = [header(
        w, h,
        "Gödel Agent 的模块图：传感器与执行器能读写自己的代码",
        "Decision-making 模块决定改什么；Sensor / Executor 负责读代码、跑动作、收反馈",
    )]
    # agent dashed box
    p.append(rect(58, 96, 430, 300, "#f8fafc", "#94a3b8", rx=12, dashed=True))
    p.append(text(72, 118, "Agent", 11, "#475569", 700))
    p.append(rect(96, 132, 354, 74, BLUE[1], BLUE[2], rx=10))
    p.append(text(273, 156, "Decision-making Module", 12.5, BLUE[3], 700, "middle"))
    arrow_box(p, 116, 166, 140, 30, "LLM", "推理 / 规划", BLUE, 10, 8)
    arrow_box(p, 286, 166, 140, 30, "Logic", "动作选择", BLUE, 10, 8)
    p.append(rect(96, 258, 170, 66, TEAL[1], TEAL[2], rx=10))
    p.append(text(181, 283, "Sensor", 12, TEAL[3], 700, "middle"))
    p.append(text(181, 303, "读取自身代码", 9.5, BODY, 500, "middle"))
    p.append(rect(280, 258, 170, 66, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(365, 283, "Executor", 12, ORANGE[3], 700, "middle"))
    p.append(text(365, 303, "执行 / 写回代码", 9.5, BODY, 500, "middle"))
    # self aware / modify loops
    p.append(line(96, 220, 96, 256, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(266, 256, 266, 220, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(88, 240, "Self-Aware", 9.5, TEAL[3], 700, "end"))
    p.append(text(250, 242, "Self-Modify", 9.5, BLUE[3], 700, "end"))
    # action/feedback between module and sensor
    p.append(line(273, 206, 273, 256, LINE, 1.6, dashed=True, marker="arrow"))
    p.append(text(279, 232, "Action", 9, MUTED, 500))
    p.append(line(181, 256, 181, 222, LINE, 1.6, dashed=True, marker="arrow"))
    p.append(text(124, 232, "Feedback", 9, MUTED, 500))
    # environment
    p.append(rect(136, 430, 276, 52, GRAY[1], GRAY[2], rx=10))
    p.append(text(274, 452, "Environment", 12, GRAY[3], 700, "middle"))
    p.append(text(274, 470, "任务 / 验证集 / 工具反馈", 9.2, MUTED, 500, "middle"))
    p.append(line(181, 324, 181, 428, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(365, 324, 365, 428, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(text(188, 378, "perceive", 9, TEAL[3], 500))
    p.append(text(372, 378, "act", 9, ORANGE[3], 500))
    # right side: own code
    p.append(rect(520, 132, 190, 212, "#ffffff", BLUE[2], rx=10))
    p.append(text(615, 158, "agent_module", 11.5, BLUE[3], 700, "middle"))
    for i, row in enumerate([
        "solver(...)          # 当前策略 π",
        "evolve(...)          # 主循环",
        "action_adjust_logic  # 改代码",
        "action_run_code      # 跑代码",
        "action_evaluate      # 打分",
        "action_call_llm      # 调模型",
    ]):
        p.append(text(536, 186 + i * 24, row, 8.8, BODY, 500))
    p.append(line(490, 214, 518, 214, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(504, 205, "read/write", 8.5, BLUE[3], 600, "middle"))
    p.append(text(615, 388, "代码即策略的一部分", 9.5, MUTED, 500, "middle"))
    return "".join(p) + footer("“自指”指能读改包含读改逻辑在内的全部代码，不是哲学意义上的意识", 504)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 500
    p = [header(
        w, h,
        "形式化：策略 π 与元算法 I 的联合递归",
        "普通元学习只更新 π；Gödel Agent 让 I 也进入被更新的对象",
    )]
    # equations as boxes
    arrow_box(p, 38, 106, 150, 62, "π_t , I_t", "当前策略 + 当前元算法", GRAY, 12, 9)
    arrow_box(p, 238, 106, 120, 62, "I_t", "自己改写自己", BLUE, 12, 9)
    arrow_box(p, 408, 106, 170, 62, "π_t+1 , I_t+1", "下一轮策略 + 元算法", TEAL, 12, 9)
    p.append(line(188, 137, 236, 137, LINE, 2, marker="arrow"))
    p.append(line(358, 137, 406, 137, LINE, 2, marker="arrow"))
    p.append(text(375, 196, "r_t = U(E, π_t)：环境给出的分数", 10.5, MUTED, 500, "middle"))
    p.append(text(375, 216, "g：高层目标，例如“把准确率做到最高”", 10.5, MUTED, 500, "middle"))

    # four actions
    p.append(text(38, 260, "动作集合 A：至少包含四个动作", 12.5, INK, 700))
    acts = [
        (38, "self_inspect", "读自己的代码与状态", BLUE),
        (212, "interact", "调 U(E, π) 拿反馈", TEAL),
        (386, "self_update", "生成并写回新代码", ORANGE),
        (560, "continue_improve", "递归进入下一层", PURPLE),
    ]
    for x, name, desc, color in acts:
        p.append(rect(x, 278, 152, 82, color[1], color[2], rx=9))
        p.append(text(x + 76, 304, name, 10.5, color[3], 700, "middle"))
        p.append(text(x + 76, 326, desc, 9, BODY, 500, "middle"))
        p.append(text(x + 76, 344, "可被自己扩展", 8.5, MUTED, 400, "middle"))

    # pseudocode strip
    p.append(rect(38, 392, 674, 72, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(54, 416, "π, s ← SELF_IMPROVE(π, s, r, g)", 11, "#0f172a", 600))
    p.append(text(54, 438, "a₁…aₙ ← f₀(π, s, r, g);  对每个 aᵢ 执行 EXECUTE；self_update 把 a.code 写回 π, s", 9.5, BODY, 500))
    p.append(text(54, 456, "continue_improve 递归调用 SELF_IMPROVE；每一层都可改写下一层的逻辑", 9.5, MUTED, 500))
    return "".join(p) + footer("论文 Algorithm 1 的骨架；I₀ = (f₀, o₀)，决策函数与动作函数互相递归", 488)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 540
    p = [header(
        w, h,
        "实现：在运行时内存里 monkey patching",
        "主函数写成递归函数，改完的代码在下一层递归立即生效",
    )]
    # application view
    p.append(text(38, 106, "应用视角", 11.5, INK, 700))
    steps = [
        (38, "Prompt", "“improve it”", BLUE),
        (176, "Thinking", "先分析再行动", PURPLE),
        (314, "Error Handling", "报错就回退", RED),
        (452, "Improvement", "写回新逻辑", GREEN),
    ]
    for x, label, sub, color in steps:
        p.append(rect(x, 120, 122, 58, color[1], color[2], rx=8))
        p.append(text(x + 61, 144, label, 10, color[3], 700, "middle"))
        p.append(text(x + 61, 164, sub, 8.8, MUTED, 500, "middle"))
    for x in (160, 298, 436):
        p.append(line(x, 149, x + 14, 149, LINE, 1.8, marker="arrow"))
    p.append(text(300, 200, "每一轮：读状态 → 想 → 改 → 跑 → 看分数", 9.5, MUTED, 500, "middle"))

    # runtime view
    p.append(text(38, 246, "运行时内存视角", 11.5, INK, 700))
    for i, (label, color) in enumerate([("全局变量", BLUE), ("函数 / 类", TEAL), ("模块 agent_module", ORANGE)]):
        y = 262 + i * 66
        p.append(rect(38, y, 170, 50, color[1], color[2], rx=8))
        p.append(text(123, y + 21, label, 10.5, color[3], 700, "middle"))
        p.append(text(123, y + 38, "可读、可写、可替换", 8.5, MUTED, 500, "middle"))

    # memory surface
    p.append(rect(260, 252, 204, 190, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(362, 276, "Python runtime", 10.5, "#475569", 700, "middle"))
    p.append(text(362, 300, "inspect.getsource", 9, BODY, 500, "middle"))
    p.append(text(362, 320, "exec / setattr", 9, BODY, 500, "middle"))
    p.append(text(362, 340, "monkey patch", 9, BODY, 500, "middle"))
    p.append(text(362, 374, "旧函数对象", 9, MUTED, 500, "middle"))
    p.append(text(362, 392, "→ 新函数对象", 9, GREEN[3], 600, "middle"))
    p.append(text(362, 418, "不改磁盘文件，改内存", 8.8, MUTED, 500, "middle"))

    # arrows from memory to runtime
    p.append(line(208, 286, 258, 300, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(208, 352, 258, 352, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(208, 418, 258, 402, ORANGE[0], 1.8, marker="arrow-orange"))

    # recursion depth
    p.append(text(512, 246, "递归深度", 11.5, INK, 700))
    for i in range(4):
        y = 264 + i * 62
        p.append(rect(512, y, 190, 48, "#ffffff", "#cbd5e1", rx=8))
        p.append(text(607, y + 20, f"第 {i} 层：π_{i} , I_{i}", 9.5, BODY, 600, "middle"))
        p.append(text(607, y + 36, "执行动作，决定是否继续", 8.3, MUTED, 500, "middle"))
        if i < 3:
            p.append(line(607, y + 48, 607, y + 60, LINE, 1.6, marker="arrow"))
    return "".join(p) + footer("实现不是“任意文件修改”：动作、模块名、solver 接口都有约定，否则改完就跑不起来", 524)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 600
    p = [header(
        w, h,
        "主结果：base 稳定领先，free 的数字要另算",
        "四个基准上的准确率 / F1；Gödel-free 允许调用更强模型，不是同口径比较",
    )]
    panels = [
        (36, 96, "DROP（F1）", [("最好手写", 65.8, GRAY), ("Meta Agent", 79.4, BLUE), ("Gödel-base", 80.9, TEAL), ("Gödel-free", 90.5, ORANGE)]),
        (392, 96, "MGSM（准确率）", [("最好手写", 39.0, GRAY), ("Meta Agent", 53.4, BLUE), ("Gödel-base", 64.2, TEAL), ("Gödel-free", 90.6, ORANGE)]),
        (36, 330, "MMLU（准确率）", [("最好手写", 65.9, GRAY), ("Meta Agent", 69.6, BLUE), ("Gödel-base", 70.9, TEAL), ("Gödel-free", 87.9, ORANGE)]),
        (392, 330, "GPQA（准确率）", [("最好手写", 31.6, GRAY), ("Meta Agent", 34.6, BLUE), ("Gödel-base", 34.9, TEAL), ("Gödel-free", 55.7, ORANGE)]),
    ]
    for x0, y0, title, rows in panels:
        p.append(rect(x0, y0, 322, 200, "#ffffff", "#e2e8f0", rx=10))
        p.append(text(x0 + 16, y0 + 26, title, 12, INK, 700))
        maxv = 100
        bar_x = x0 + 82
        bar_w = 180
        for i, (label, value, color) in enumerate(rows):
            y = y0 + 52 + i * 34
            p.append(text(bar_x - 10, y + 12, label, 9.2, BODY, 500, "end"))
            p.append(rect(bar_x, y, bar_w, 16, "#f1f5f9", None, rx=4))
            p.append(rect(bar_x, y, max(1, bar_w * value / maxv), 16, color[0], None, rx=4))
            p.append(text(bar_x + bar_w + 8, y + 12, f"{value:.1f}", 9.5, color[3], 700))
    p.append(text(375, 566, "Gödel-base：closed-book、限制在 GPT-3.5；Gödel-free：无约束，可自行请求 GPT-4o 等模型", 9.2, MUTED, 500, "middle"))
    return "".join(p) + footer("手写基线取该列最好的单方法；表中数字来自论文 Table 1，误差区间见正文", 588)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 430
    p = [header(
        w, h,
        "四个任务的最优策略：都是已知技术的重组",
        "同一个框架、同一个初始 CoT，靠环境反馈拼出不同的组合",
    )]
    cards = [
        (34, "DROP", "阅读理解", ["3 个角色并行回答", "每个角色 5 个候选", "CoT 推理 + 自一致性投票", "按答案一致度聚合"], BLUE),
        (208, "MGSM", "多语言数学", ["5 个候选 + 逐步验证", "要求答案为整数", "先自洽选出多数答案", "再验证每一步"], TEAL),
        (382, "MMLU", "多任务知识", ["加入 few-shot 示例", "知识 / 推理专家角色", "温度 0.8 增加多样性", "自一致性选 A/B/C/D"], ORANGE),
        (556, "GPQA", "研究生科学", ["science professor 角色", "温度 0 提高确定性", "5 个候选 + CoT", "按 A/B/C/D 投票"], PURPLE),
    ]
    for x, title, sub, body, color in cards:
        p.append(rect(x, 100, 158, 240, color[1], color[2], rx=9))
        p.append(text(x + 79, 128, title, 15, color[3], 700, "middle"))
        p.append(text(x + 79, 148, sub, 9, MUTED, 500, "middle"))
        for i, row in enumerate(body):
            p.append(text(x + 14, 182 + i * 34, f"· {row}", 9.2, BODY, 500))
    p.append(rect(34, 358, 680, 34, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(374, 380, "共同点：CoT、自一致性、角色提示、few-shot——没有一个是模型“新发明”的算法", 9.5, MUTED, 600, "middle"))
    return "".join(p) + footer("论文 Appendix C.1 给出了四个 solver 的完整代码；策略由 agent 自己写进运行时", 414)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 470
    p = [header(
        w, h,
        "动作统计：大部分时间花在“看”和“改”上",
        "四个任务、每个任务 6 轮 × 最多 30 步的累计动作次数",
    )]
    rows = [
        ("Self-Modify（改代码）", 270, ORANGE),
        ("Interact（拿反馈）", 265, TEAL),
        ("Analyze（分析）", 265, BLUE),
        ("Self-Aware（读代码）", 150, PURPLE),
        ("Error Handling（回退）", 110, RED),
        ("Call LLM（调模型）", 25, GREEN),
        ("Run Code（跑代码）", 20, GRAY),
    ]
    maxv = 300
    for i, (label, value, color) in enumerate(rows):
        y = 108 + i * 46
        p.append(text(250, y + 14, label, 10.5, BODY, 600, "end"))
        p.append(rect(268, y, 400, 20, "#f1f5f9", None, rx=5))
        p.append(rect(268, y, max(2, 400 * value / maxv), 20, color[0], None, rx=5))
        p.append(text(678, y + 14, f"≈{value}", 10, color[3], 700))
    p.append(text(375, 428, "读图估计：Self-Modify / Interact / Analyze 各约 250–270 次", 9.2, MUTED, 500, "middle"))
    return "".join(p) + footer("工具调用占比很低：agent 更依赖“读状态 + 改逻辑”，而不是预先堆工具", 452)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 480
    p = [header(
        w, h,
        "消融与鲁棒性：真正支撑递归的是“先想”和“能回退”",
        "左：去掉初始工具后的 MGSM 准确率；右：100 次优化试验的结局",
    )]
    p.append(text(34, 110, "消融（base = 64.2）", 12, INK, 700))
    rows = [
        ("w/o think", 50.8, "-13.4", RED),
        ("w/o error handling", 49.4, "-14.8", RED),
        ("w/o run code", 57.1, "-7.1", ORANGE),
        ("w/o call LLM", 60.4, "-3.8", GRAY),
    ]
    for i, (label, value, delta, color) in enumerate(rows):
        y = 132 + i * 62
        p.append(text(170, y + 20, label, 9.8, BODY, 600, "end"))
        p.append(rect(182, y + 4, 150, 22, "#f1f5f9", None, rx=5))
        p.append(rect(182, y + 4, 150 * value / 70, 22, color[0], None, rx=5))
        p.append(text(340, y + 20, f"{value}  ({delta})", 9.6, color[3], 700))
    p.append(text(34, 400, "结论：thinking 与 error handling 最关键；run / LLM 工具影响小", 9.2, MUTED, 500))

    # right panel
    p.append(rect(410, 104, 306, 300, "#ffffff", "#e2e8f0", rx=10))
    p.append(text(563, 130, "100 次 MGSM 优化试验", 11.5, INK, 700, "middle"))
    stats = [
        ("出现临时性能下降", "92%", ORANGE),
        ("最终结果劣于初始", "14%", RED),
        ("意外终止", "4%", GRAY),
    ]
    for i, (label, value, color) in enumerate(stats):
        y = 158 + i * 72
        p.append(text(430, y + 26, label, 10.2, BODY, 600))
        p.append(rect(430, y + 38, 220, 14, "#f1f5f9", None, rx=4))
        p.append(rect(430, y + 38, 220 * int(value.rstrip('%')) / 100, 14, color[0], None, rx=4))
        p.append(text(662, y + 50, value, 12, color[3], 700, "end"))
    p.append(text(563, 386, "下降很常见，但 86% 的试验最终不低于起点", 9.2, MUTED, 500, "middle"))
    return "".join(p) + footer("“持续自改进”指最终趋势向上，不是每一步都单调变好", 462)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 470
    p = [header(
        w, h,
        "Game of 24：从 LLM 提示走到穷举搜索",
        "一次代表性优化轨迹；纵轴为 24 点准确率（按论文 Figure 5(a) 读图估计）",
    )]
    x0, y0, pw, ph = 70, 104, 620, 280
    axis(p, x0, y0, pw, ph, 0.5, 5, "迭代轮次")
    for i in range(0, 31, 5):
        xx = x0 + pw * i / 30
        p.append(line(xx, y0, xx, y0 + ph, GRID, 1))
        p.append(text(xx, y0 + ph + 15, str(i), 9, MUTED, 400, "middle"))
    # approximate trajectory from figure 5(a)
    pts = [(1, .11), (3, .11), (4, .16), (6, .16), (7, .27), (9, .27), (10, 0),
           (11, .28), (14, .28), (15, .36), (18, .36), (19, .24), (23, .24),
           (24, .38), (30, .38)]
    coords = [(x0 + pw * x / 30, y0 + ph - ph * y / 0.5) for x, y in pts]
    p.append(polyline(coords, BLUE[0], 2.6))
    for x, y in coords:
        p.append(dot(x, y, 3.2, BLUE[0]))
    notes = [
        (4.2, .17, "CoT-SC 提示", TEAL),
        (7.0, .31, "Code Verifier", PURPLE),
        (10.0, .04, "Format Error", RED),
        (12.2, .25, "Error Handling (Revert)", RED),
        (15.0, .40, "Reflect + Multiple Trials", ORANGE),
        (19.8, .20, "Confidence Check", GRAY),
        (24.2, .42, "Remove Check → 0.38", GREEN),
    ]
    for xx, yy, label, color in notes:
        px = x0 + pw * xx / 30
        py = y0 + ph - ph * yy / 0.5
        p.append(text(px, py, label, 8.4, color[3], 600))
    p.append(text(375, 442, "第 10 轮格式错误把分数打到 0；回退后继续爬升。最终 0.38，仍未到 ToT 的 0.69。", 9.2, MUTED, 500, "middle"))
    return "".join(p) + footer("案例的另一条路径是直接改写成穷举搜索，24 点任务达到 100%", 460)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 470
    p = [header(
        w, h,
        "初始策略越强，收敛越快、增幅越小",
        "Game of 24：四种初始策略下的准确率轨迹（按论文 Figure 5(b) 读图估计）",
    )]
    x0, y0, pw, ph = 70, 104, 620, 280
    axis(p, x0, y0, pw, ph, 0.8, 4, "")
    for i in range(0, 31, 5):
        xx = x0 + pw * i / 30
        p.append(line(xx, y0, xx, y0 + ph, GRID, 1))
        p.append(text(xx, y0 + ph + 15, str(i), 9, MUTED, 400, "middle"))
    series = [
        ("ToT", [(1, .57), (4, .62), (7, .52), (10, .61), (14, .57), (18, .57), (20, .64), (24, .64), (26, .69), (30, .69)], TEAL),
        ("CoT", [(1, .21), (4, .21), (7, .10), (10, .36), (14, .36), (17, .43), (18, .30), (21, .30), (23, .45), (25, .45), (27, .43), (30, .45)], BLUE),
        ("Naive instruction", [(1, .11), (4, .11), (6, .16), (8, .03), (10, .28), (14, .28), (18, .36), (20, .23), (23, .23), (26, .38), (30, .38)], ORANGE),
        ("Incorrect format", [(1, 0), (5, 0), (7, .08), (9, .04), (11, .18), (14, .24), (18, .24), (20, .27), (23, .27), (26, .35), (30, .38)], RED),
    ]
    for name, pts, color in series:
        coords = [(x0 + pw * x / 30, y0 + ph - ph * y / 0.8) for x, y in pts]
        p.append(polyline(coords, color[0], 2.2))
        for x, y in coords:
            p.append(dot(x, y, 2.6, color[0]))
    # horizontal legend
    for i, (name, _, color) in enumerate(series):
        lx = 80 + i * 165
        p.append(line(lx, 92, lx + 20, 92, color[0], 2.4))
        p.append(text(lx + 27, 96, name, 8.8, BODY, 500))
    p.append(text(375, 434, "ToT 起点 0.57、终点 0.69；CoT 0.21→0.45；Naive 0.11→0.38；错误格式 0→0.38。", 9.2, MUTED, 500, "middle"))
    return "".join(p) + footer("弱者增幅更大，但没有一个最终超过 ToT：当前 LLM 还很难“发明”超出已知最优的算法", 456)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 520
    p = [header(
        w, h,
        "证据边界：哪些是实验支持的，哪些还没有",
        "读自指/自改进论文时，最重要的习惯是把这两栏分开",
    )]
    p.append(rect(30, 96, 332, 360, GREEN[1], GREEN[2], rx=10))
    p.append(text(196, 124, "已由实验支持", 13, GREEN[3], 700, "middle"))
    supported = [
        "同一套框架可在四个基准上跑通",
        "Gödel-base 四项均达到或超过 Meta Agent",
        "MGSM 上高出 10.8 个百分点",
        "Game of 24 能改写成穷举搜索并到 100%",
        "无约束版本会自行调用更强模型",
        "错误回退让 86% 的试验最终不低于起点",
        "初始策略越强，收敛越快",
    ]
    for i, row in enumerate(supported):
        p.append(text(50, 158 + i * 34, "· " + row, 9.8, BODY, 500))

    p.append(rect(388, 96, 332, 360, RED[1], RED[2], rx=10))
    p.append(text(554, 124, "尚未建立", 13, RED[3], 700, "middle"))
    unsupported = [
        "完整 RSI：基座 LLM 权重始终冻结",
        "无界或自我加速的智能爆炸",
        "自动发现优于人类 SOTA 的新算法",
        "开放域、长程任务上的有效性",
        "大规模系统里仍能理解并改写自己",
        "形式化的安全性或收敛保证",
        "与 OpenDevin 等复杂系统的直接对比",
        "每一步都单调提升",
    ]
    for i, row in enumerate(unsupported):
        p.append(text(408, 158 + i * 34, "· " + row, 9.8, BODY, 500))
    p.append(text(375, 486, "名字里的“Gödel”是灵感来源，不是“已实现 Gödel machine”的证明", 9.5, MUTED, 600, "middle"))
    return "".join(p) + footer("前者是论文给出的证据；后者是论文没有回答、也不应被标题暗示的问题", 508)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 540
    p = [header(
        w, h,
        "如果要复现或借鉴：十条工程检查项",
        "前五条决定实验是否可信，后五条决定系统是否安全、可持续",
    )]
    items = [
        ("01", "锁定接口", "solver 签名、agent_module 契约、动作名先定死"),
        ("02", "版本化代码", "每次 self_update 存 diff、分数、来源，可回放"),
        ("03", "验证/测试分离", "反馈只用验证集，最终报告用 held-out 测试集"),
        ("04", "预算与成本", "嵌套调用会相乘；记录 token、金额、历史内存"),
        ("05", "保留候选", "至少保留 last-known-good，别只留当前版本"),
        ("06", "沙箱与权限", "禁止未沙箱执行；限文件、网络、进程与时长"),
        ("07", "全量日志", "动作、代码、错误、分数、回退都要留痕"),
        ("08", "多 seed 多轮", "报告均值与方差，别用一次最好值代表能力"),
        ("09", "防 evaluator 刷分", "检查形状漏洞、答案泄漏与反馈污染"),
        ("10", "人工闸门", "自修改代码先审后跑，分阶段放量"),
    ]
    for i, (num, title, body) in enumerate(items):
        col = i % 2
        row = i // 2
        x = 32 + col * 348
        y = 96 + row * 86
        p.append(rect(x, y, 336, 72, "#ffffff", "#e2e8f0", rx=8))
        p.append(rect(x, y, 44, 72, BLUE[1] if col == 0 else TEAL[1], None, rx=8))
        p.append(text(x + 22, y + 34, num, 12, BLUE[3] if col == 0 else TEAL[3], 700, "middle"))
        p.append(text(x + 58, y + 26, title, 10.5, INK, 700))
        p.append(text(x + 58, y + 46, body, 8.7, MUTED, 500))
    return "".join(p) + footer("自指系统的风险不在“它会不会突然有意识”，而在“它改了你不希望它改的东西”", 528)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = [fig01, fig02, fig03, fig04, fig05, fig06,
               fig07, fig08, fig09, fig10, fig11, fig12]
    for i, fn in enumerate(figures, 1):
        svg = fn()
        path = IMG_DIR / f"fig{i:02d}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
