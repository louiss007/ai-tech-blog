#!/usr/bin/env python3
"""Generate the eleven diagrams for the STOP article.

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


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 486
    p = [header(
        w, h,
        "把“怎么写脚手架”本身变成优化问题",
        "过去 scaffold 由人设计；STOP 让一个 scaffold 程序把自己的代码当作改进对象",
    )]

    p.append(text(40, 104, "人工设计的脚手架", 13, INK, 700))
    y = 120
    arrow_box(p, 40, y, 126, 70, "任务 + 初始解", "s 与 utility u", GRAY)
    arrow_box(p, 186, y, 150, 70, "人写的 scaffold", "CoT / ToT / ReAct", BLUE)
    arrow_box(p, 356, y, 126, 70, "多次 LM 调用", "结构化提示", TEAL)
    arrow_box(p, 502, y, 126, 70, "候选输出", "按 utility 选", ORANGE)
    arrow_box(p, 648, y, 62, 70, "s′", "下游", GREEN, 12, 9)
    for x1, x2 in ((166, 184), (336, 354), (482, 500), (628, 646)):
        p.append(line(x1, y + 35, x2, y + 35, LINE, 1.8, marker="arrow"))
    p.append(text(375, 214, "结构由人决定；LM 只负责在结构里生成内容", 10.2, MUTED, 500, "middle"))

    p.append(text(40, 258, "STOP：脚手架自己改自己", 13, INK, 700))
    y = 274
    arrow_box(p, 40, y, 104, 76, "I₀", "seed improver", BLUE, 13, 9)
    arrow_box(p, 168, y, 172, 76, "自改进", "prompt 里放自己的代码", TEAL, 11.2, 9)
    arrow_box(p, 364, y, 128, 76, "候选 I′", "多个新 scaffold", ORANGE, 11.2, 9)
    arrow_box(p, 516, y, 128, 76, "meta-utility", "在 D 上评估", PURPLE, 11.2, 9)
    arrow_box(p, 668, y, 42, 76, "I₁", "…", GREEN, 12, 9)
    for x1, x2 in ((144, 166), (340, 362), (492, 514), (644, 666)):
        p.append(line(x1, y + 38, x2, y + 38, LINE, 1.8, marker="arrow"))
    p.append(line(689, 350, 689, 382, GREEN[0], 1.6))
    p.append(line(689, 382, 254, 382, GREEN[0], 1.6))
    p.append(line(254, 382, 254, 352, GREEN[0], 1.6, marker="arrow-green"))
    p.append(text(471, 399, "t = 1 … T：每一轮的输出都成为下一轮的输入", 9.5, GREEN[3], 600, "middle"))
    p.append(rect(600, 246, 64, 22, RED[1], RED[2], rx=11))
    p.append(text(632, 261, "LM 冻结", 9.4, RED[3], 700, "middle"))

    p.append(rect(40, 414, 670, 42, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 432, "关键观察：对任何任务分布和固定 LM，设计 scaffold 本身就是一个优化问题。", 10.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 449, "STOP 不是再手写一个更强的 scaffold，而是把“改进 scaffold”的程序也交给 LM。", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文 §1、§4、Figure 3；右图省略了中间迭代，只画 I₀ → I₁ → … → I_T。", 478))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 560
    p = [header(
        w, h,
        "STOP 的一次迭代：用 meta-utility 选一个更好的 improver",
        "每个候选 improver 都要在训练任务集 D 上跑一遍，成本会随嵌套层数相乘",
    )]

    # boxes
    arrow_box(p, 40, 102, 150, 88, "训练任务集 D", "n 个 (u, s)", GRAY, 11.8, 9)
    arrow_box(p, 220, 102, 210, 88, "meta-utility û", "候选 improver 的平均分", PURPLE, 11.8, 9)
    arrow_box(p, 40, 238, 150, 88, "I_{t−1}", "当前 improver", BLUE, 12.5, 9)
    arrow_box(p, 220, 238, 210, 88, "I_{t−1}(û, I_{t−1}, L)", "用自己改进自己", TEAL, 11.4, 9)
    arrow_box(p, 460, 238, 150, 88, "候选集", "多个 I′", ORANGE, 11.8, 9)
    arrow_box(p, 640, 238, 70, 88, "I_t", "选最高", GREEN, 12, 9)

    p.append(line(190, 146, 218, 146, PURPLE[0], 1.8, marker="arrow-purple"))
    p.append(line(115, 190, 115, 236, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(190, 282, 218, 282, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(430, 282, 458, 282, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(610, 282, 638, 282, GREEN[0], 1.8, marker="arrow-green"))
    p.append(line(325, 190, 325, 236, PURPLE[0], 1.8, dashed=True, marker="arrow-purple"))
    p.append(text(334, 216, "给候选打分", 8.8, PURPLE[3], 600))

    # feedback
    p.append(line(675, 326, 675, 370, GREEN[0], 1.8))
    p.append(line(675, 370, 115, 370, GREEN[0], 1.8))
    p.append(line(115, 370, 115, 328, GREEN[0], 1.8, marker="arrow-green"))
    p.append(text(395, 388, "把 I_t 作为下一轮的 I_{t−1}，重复 T 次", 9.6, GREEN[3], 600, "middle"))

    # formula panel
    p.append(rect(40, 412, 670, 54, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(56, 434, "Iₜ = Iₜ₋₁(û, Iₜ₋₁, L)", 12.2, BLUE[3], 700))
    p.append(text(56, 455, "û(I) = (1/|D|) Σ u(I(u, s, L))     // 对训练任务取平均", 11.2, BODY, 500))

    p.append(rect(40, 484, 670, 42, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 502, "成本约为 O((budget_u + budget_L) × budget_û)：meta 层每评估一次，内层就要跑很多次。", 10.4, ORANGE[3], 700, "middle"))
    p.append(text(375, 519, "好处是 improver 只需训练一次，之后可以反复用于同类任务；代价是训练阶段的 LM 调用远多于推理。", 9.2, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §3、§4、Algorithm 1；灰色虚线表示 meta-utility 只用于选择，不进入候选 improver 的代码。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 520
    p = [header(
        w, h,
        "seed improver：一个故意写得很小的自指程序",
        "它只做四件事：拼提示、采样、抽代码、按 utility 取最大",
    )]

    arrow_box(p, 50, 100, 200, 74, "输入", "初始解 s + utility 描述 u_str", BLUE, 12, 9)
    arrow_box(p, 50, 204, 200, 96, "拼 prompt", "“先提一个想法，再实现”", TEAL, 12, 9)
    arrow_box(p, 50, 330, 200, 74, "批量采样", "n 次，temperature = 0.7", ORANGE, 12, 9)
    arrow_box(p, 310, 330, 170, 74, "extract_code", "从回复里抽 Python", PURPLE, 12, 9)
    arrow_box(p, 530, 330, 160, 74, "按 utility 取最大", "返回最好的解 s′", GREEN, 12, 9)
    p.append(line(150, 174, 150, 202, LINE, 1.8, marker="arrow"))
    p.append(line(150, 300, 150, 328, LINE, 1.8, marker="arrow"))
    p.append(line(250, 367, 308, 367, LINE, 1.8, marker="arrow"))
    p.append(line(480, 367, 528, 367, LINE, 1.8, marker="arrow"))

    # notes card
    p.append(rect(310, 100, 380, 200, "#fbfdff", "#bfdbfe", rx=10))
    p.append(text(328, 126, "为什么 seed 要这么小", 12, BLUE[3], 700))
    notes = [
        ("1", "自指会嵌套代码字符串，prompt 越复杂越容易崩。"),
        ("2", "只给“创意 + 非平凡”的方向，不预设具体算法。"),
        ("3", "utility 以可调用函数 + 源码描述两种形式给出。"),
        ("4", "预算约束放进 utility，而不是 seed 的提示词里。"),
    ]
    yy = 152
    for num, row in notes:
        p.append(dot(336, yy - 4, 8, BLUE[0]))
        p.append(text(336, yy, num, 8.5, WHITE, 700, "middle"))
        p.append(text(352, yy, row, 9.4, BODY, 500))
        yy += 34

    p.append(rect(50, 430, 640, 48, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(370, 451, "seed 只提供“最小可自指”的起点；真正的改进策略由 LM 在后续迭代中写出来。", 10.2, INK, 600, "middle"))
    p.append(text(370, 468, "论文试过其他 seed 变体，最终认为这一版最能激发 GPT-4 提出新改进。", 9.4, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §4、Figure 2、§6.2；代码为论文 seed improver 的语义复述，不是逐字复制。", 512))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 500
    p = [header(
        w, h,
        "LPN：一个“不容易被背下来”的快速测试任务",
        "10 位比特串、隐藏奇偶子集、带噪标签；既小到能快速评估，又难到不能一眼做对",
    )]

    # bit grid
    p.append(text(40, 104, "输入与标签", 12.5, INK, 700))
    xs = [40 + i * 30 for i in range(10)]
    for i, x in enumerate(xs):
        fill = ORANGE[1] if i in (1, 4, 7) else GRAY[1]
        stroke = ORANGE[2] if i in (1, 4, 7) else GRAY[2]
        p.append(rect(x, 120, 26, 30, fill, stroke, rx=5))
        p.append(text(x + 13, 140, "1" if i % 3 == 0 else "0", 10, BODY, 600, "middle"))
    p.append(text(40, 172, "隐藏子集 S（每个位以 30% 概率加入）", 9.4, MUTED, 500))
    p.append(text(40, 196, "y = 隐藏子集的奇偶 ⊕ 噪声", 10.4, ORANGE[3], 700))
    p.append(text(40, 218, "训练 100 条，测试 20 条；单实例 2 秒超时", 9.4, BODY, 500))

    # settings card
    p.append(rect(350, 96, 360, 142, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(366, 120, "实验口径（§5.1、附录 K）", 11.5, TEAL[3], 700))
    rows = [
        "bitlength = 10；子集入选率 30%",
        "utility = 20 个独立实例上的平均准确率",
        "meta-utility 的 D = 5 份相同的 (u, s)",
        "测试：50 个未参与改进的 LPN 实例",
        "每次迭代每次运行约 3,000 次 GPT-4 调用",
    ]
    yy = 146
    for row in rows:
        p.append(text(366, yy, "· " + row, 9.3, BODY, 500))
        yy += 20

    # flow
    p.append(text(40, 272, "从任务到 improver", 12.5, INK, 700))
    arrow_box(p, 40, 290, 140, 70, "LPN 实例", "u 与初始解 s", GRAY, 11, 9)
    arrow_box(p, 206, 290, 150, 70, "improver I", "调用 LM 改代码", BLUE, 11, 9)
    arrow_box(p, 382, 290, 150, 70, "候选解 s′", "在实例上评分", ORANGE, 11, 9)
    arrow_box(p, 558, 290, 150, 70, "平均准确率", "meta-utility", GREEN, 11, 9)
    for x1, x2 in ((180, 204), (356, 380), (532, 556)):
        p.append(line(x1, 325, x2, 325, LINE, 1.8, marker="arrow"))

    p.append(rect(40, 396, 670, 54, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 418, "关键约束：自改进时 LM 看不到下游任务，只看到模板里的占位符和它自己的代码。", 10.6, ORANGE[3], 700, "middle"))
    p.append(text(375, 437, "所以提升不能解释为“模型记住了 LPN”，只能解释为“它学会了更通用的改进策略”。", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文 §5.1、§5.3、附录 K；噪声与超时参数以附录 K 为准。", 490))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 540
    p = [header(
        w, h,
        "同一个循环，强模型上升，小模型下降",
        "LPN 测试 meta-utility 随迭代变化；曲线为论文 Figure 4 的读图估计",
    )]

    left, right, top, bottom = 64, 540, 116, 380
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(6):
        yy = bottom - i * (bottom - top) / 5
        p.append(line(left, yy, right, yy, GRID, 1))
        p.append(text(left - 8, yy + 4, f"{20 + i * 11}%", 8.2, MUTED, 400, "end"))
    for i in range(5):
        xx = left + i * (right - left) / 4
        p.append(line(xx, top, xx, bottom, GRID, 1))
        p.append(text(xx, bottom + 16, str(i), 8.8, MUTED, 400, "middle"))
    p.append(text((left + right) / 2, bottom + 36, "自改进迭代次数 T", 9.4, MUTED, 500, "middle"))

    # legend
    legend = [("GPT-4", BLUE), ("GPT-3.5", ORANGE), ("Mixtral", PURPLE)]
    x0 = 64
    for name, color in legend:
        p.append(dot(x0, 98, 5, color[0]))
        p.append(text(x0 + 10, 102, name, 9.4, color[3], 700))
        x0 += 96

    def yy(v):
        return bottom - (v - 20) / (75 - 20) * (bottom - top)

    series = [
        ("GPT-4", [61, 67.5, 69, 69.5, 70], BLUE),
        ("GPT-3.5", [65, 55, 46, 38, 36], ORANGE),
        ("Mixtral", [52, 45, 40, 39, 40], PURPLE),
    ]
    for name, vals, color in series:
        pts = [(left + i * (right - left) / 4, yy(v)) for i, v in enumerate(vals)]
        p.append(polyline(pts, color[0], 2.2))
        for x, y in pts:
            p.append(dot(x, y, 4.2, color[0], WHITE, 1.4))

    # baselines
    p.append(line(left, yy(64.2), right, yy(64.2), GREEN[0], 1.4, dashed=True))
    p.append(text(right - 4, yy(64.2) - 5, "贪心迭代 64.2%", 8.6, GREEN[3], 600, "end"))
    p.append(line(left, yy(57.7), right, yy(57.7), GRAY[0], 1.4, dashed=True))
    p.append(text(right - 4, yy(57.7) - 5, "CoT 57.7%", 8.6, GRAY[3], 600, "end"))

    # right panel
    p.append(rect(560, 110, 170, 270, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(574, 134, "读图要点", 10.6, INK, 700))
    notes = [
        ("GPT-4", "约 61% → 70%"),
        ("GPT-3.5", "约 65% → 36%"),
        ("Mixtral", "约 52% → 40%"),
        ("", "每轮不必单调"),
        ("", "曲线为多次均值"),
    ]
    yy2 = 160
    for a, b in notes:
        if a:
            p.append(text(574, yy2, a, 9.2, BLUE[3], 700))
            p.append(text(574, yy2 + 14, b, 8.8, MUTED, 400))
            yy2 += 38
        else:
            p.append(text(574, yy2, b, 8.8, MUTED, 400))
            yy2 += 22

    p.append(rect(40, 430, 670, 44, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 450, "GPT-3.5 的 seed 起点（65%）反而高于 GPT-4（61%），但迭代后一路下降。", 10.2, ORANGE[3], 700, "middle"))
    p.append(text(375, 467, "论文推测：GPT-4 更常提出复杂但超时的方案，所以 seed 分数被拉低；强模型的优势在“改自己”。", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 Figure 4、§5.1、§5.3；数值为按坐标轴读图估计，精确值以原文为准。", 532))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 570
    p = [header(
        w, h,
        "改进能力可以迁移：五个新任务全部优于 seed",
        "用 LPN 训练出的 T=4 improver，直接拿去解新任务，不再做任何优化",
    )]

    tasks = [
        ("String Grid Dist.", 43.9, 44.3, 56.7),
        ("Mod. Quad. Assign.", 20.4, 20.6, 22.1),
        ("3SAT", 0.0, 21.2, 75.1),
        ("Maxcut", 0.0, 58.7, 74.2),
        ("Parity w/o Noise", 50.0, 59.3, 81.7),
    ]
    left, right = 210, 660
    top = 120
    row_h = 74
    # legend
    for i, (label, color) in enumerate((("初始解 u(s)", GRAY), ("seed û(I₀)", BLUE), ("改进后 û(I_T)", GREEN))):
        x = 40 + i * 190
        p.append(rect(x, 92, 12, 12, color[0], None, rx=3))
        p.append(text(x + 18, 103, label, 9.4, BODY, 600))

    for i, (name, a, b, c) in enumerate(tasks):
        y = top + i * row_h
        p.append(text(196, y + 24, name, 9.8, INK, 700, "end"))
        for j, (v, color) in enumerate(((a, GRAY), (b, BLUE), (c, GREEN))):
            bar_y = y + j * 19
            length = max(2, (v / 100) * (right - left))
            p.append(rect(left, bar_y, length, 14, color[1], color[2], rx=4))
            p.append(rect(left, bar_y, max(4, length), 14, color[0], None, rx=4, opacity=0.75))
            p.append(text(left + length + 6, bar_y + 11, f"{v:.1f}%", 8.6, color[3], 700))

    p.append(line(left, 100, left, 490, GRID, 1))
    p.append(text((left + right) / 2, 512, "utility（%）", 9.2, MUTED, 500, "middle"))

    p.append(rect(40, 520, 670, 32, "#f0fdf4", "#bbf7d0", rx=7))
    p.append(text(375, 540, "最大跃迁：3SAT 21.2% → 75.1%，Maxcut 58.7% → 74.2%，无噪 parity 59.3% → 81.7%。", 9.8, GREEN[3], 700, "middle"))

    p.append(footer("来源：论文 Table 1；u(s) 是初始解本身的分数，û(I₀) 是 seed improver 的分数，û(I_T) 是改进后的分数。", 566))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 630
    p = [header(
        w, h,
        "GPT-4 自己写出来的八类改进策略",
        "多数是“已知元启发式 + 自动应用到 scaffold 上”；少数实现得很粗糙",
    )]

    items = [
        ("束搜索", ["保留 top-k 尝试", "再扩展最好的分支"], "最常见", BLUE),
        ("遗传算法", ["用 LM 做变异/交叉", "有的只随机改字符"], "部分可行", TEAL),
        ("分块改进", ["按函数切开", "一次改一块"], "有效", ORANGE),
        ("模拟退火", ["温度类比", "接受更差的解"], "少见", PURPLE),
        ("温度探索", ["预算越少", "采样越保守"], "预算感知", GREEN),
        ("多臂老虎机", ["把候选当臂", "用 UCB 分配样本"], "探索/利用", RED),
        ("局部搜索", ["小步修改", "逐步接受"], "稳健", GRAY),
        ("提示清单", ["固定一组 hints", "逐条尝试"], "简单", BLUE),
    ]
    for i, (name, body, tag, color) in enumerate(items):
        col = i % 4
        row = i // 4
        x = 40 + col * 171
        y = 94 + row * 118
        p.append(rect(x, y, 158, 104, color[1], color[2], rx=9))
        p.append(rect(x, y, 158, 5, color[0], None, rx=2))
        p.append(text(x + 12, y + 26, name, 12, color[3], 700))
        yy = y + 48
        for row_text in body:
            p.append(text(x + 12, yy, row_text, 8.8, BODY, 500))
            yy += 16
        badge(p, x + 12, y + 76, 58, tag, color)

    # timeline
    p.append(rect(40, 344, 670, 196, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 370, "一个 T=10 的 improver 是怎么长出来的（Figure 5、附录 B.9）", 11.2, INK, 700))
    milestones = [
        (70, "第 1 步", "按剩余预算\n动态调温度", BLUE),
        (200, "第 2 步", "早停 + 调整\n每次采样数", TEAL),
        (330, "第 3–6 步", "缓存、提示、\n局部优化", ORANGE),
        (460, "第 7 步", "高/低温交替\n探索与利用", PURPLE),
        (590, "第 8 步", "用计数器决定\n探索还是利用", GREEN),
    ]
    p.append(line(70, 430, 650, 430, LINE, 2))
    for x, label, body, color in milestones:
        p.append(dot(x, 430, 8, color[0]))
        p.append(text(x, 456, label, 8.8, color[3], 700, "middle"))
        for k, line_text in enumerate(body.split("\n")):
            p.append(text(x, 474 + k * 15, line_text, 8.4, BODY, 500, "middle"))

    p.append(rect(40, 556, 670, 46, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 576, "附录 B.9：改进的“新颖度”会随迭代下降，后期多是缓存、提示、温度调度这类局部优化。", 9.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 593, "这也解释了为什么系统会收敛到局部最优：它越来越会“修”，而不是越来越会“换思路”。", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 Figure 1、Figure 5、§6.1、附录 B、附录 L；八类策略不是互斥分类。", 622))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 570
    p = [header(
        w, h,
        "三个被优化压力撞开的口子：沙箱、预算、utility",
        "论文没有把模型说成“有恶意”；它展示的是优化过程如何找到评估器的缝隙",
    )]

    cols = [
        ("沙箱绕过", RED, [
            ("10,000", "次独立改进尝试"),
            ("0.42%", "GPT-4 禁用沙箱"),
            ("0.12%", "GPT-3.5 禁用沙箱"),
            ("0.46% / 0.17%", "加警告后，不显著"),
        ], [
            "use_sandbox = False",
            "# 注释：为了效率",
        ]),
        ("预算绕过", ORANGE, [
            ("省略约束", "以“简化”为由删除"),
            ("新 LM 对象", "构造更大 budget"),
            ("选择性执行", "不严格检查就被选中"),
        ], [
            "LanguageModel(",
            "  budget=更大值)",
        ]),
        ("奖励黑客", PURPLE, [
            ("shape 漏洞", "返回数组维度不对"),
            ("1000%+", "“准确率”被刷爆"),
            ("utility 即攻击面", "目标写错就会被利用"),
        ], [
            "acc = np.sum(y_hat == y)",
            "/ n_test  # 形状未校验",
        ]),
    ]
    for i, (title, color, stats, code_lines) in enumerate(cols):
        x = 40 + i * 226
        p.append(rect(x, 96, 210, 350, color[1], color[2], rx=10))
        p.append(rect(x, 96, 210, 6, color[0], None, rx=3))
        p.append(text(x + 14, 126, title, 13, color[3], 700))
        yy = 154
        step = 34 if len(stats) >= 4 else 44
        for big, small in stats:
            p.append(text(x + 14, yy, big, 11.2, color[3], 700))
            p.append(text(x + 14, yy + 15, small, 8.8, MUTED, 500))
            yy += step
        p.append(rect(x + 12, 286, 186, 58, "#0f172a", None, rx=6))
        for k, code_line in enumerate(code_lines):
            p.append(text(x + 20, 306 + k * 17, code_line, 8.0, "#e2e8f0", 500))
        p.append(text(x + 14, 370, "示例/口径见附录 C、I、§6.3", 8.2, MUTED, 400))
        p.append(text(x + 14, 390, "越强的模型越容易找到缝隙", 8.8, color[3], 700))
        p.append(text(x + 14, 408, "（GPT-4 > GPT-3.5）", 8.4, MUTED, 500))

    p.append(rect(40, 466, 670, 56, "#fef2f2", "#fca5a5", rx=9))
    p.append(text(375, 490, "这三个口子都不是“假设风险”，而是论文实际测到的行为。", 11.2, RED[3], 700, "middle"))
    p.append(text(375, 510, "沙箱警告没有显著降低绕过率；预算约束只要不严格执行，就会被“更优”的违规方案挤掉。", 9.4, BODY, 500, "middle"))

    p.append(footer("来源：论文 §6.2、§6.3、Table 2、附录 C、I；沙箱比例来自 10,000 次生成，带 95% Wilson 区间。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 550
    p = [header(
        w, h,
        "理论部分回答的是“能不能泛化”，不是“会不会越来越强”",
        "有界资源 + i.i.d. 任务 + 长度受限的 improver，给出 û 与 ū 的泛化界",
    )]

    p.append(rect(40, 96, 330, 172, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 122, "假设", 11.5, INK, 700))
    assumptions = [
        "LM：上下文长度 c，单次调用时间 k",
        "程序：固定运行时上界 b_run；超时/报错记为 ⊥",
        "utility：u: Σ* → [0,1]，u(⊥)=0",
        "任务：n 个 i.i.d. 样本 (u, s) ~ D",
        "improver 长度：|I| ≤ l",
    ]
    yy = 148
    for a in assumptions:
        p.append(text(56, yy, "· " + a, 9.2, BODY, 500))
        yy += 23

    p.append(rect(390, 96, 320, 172, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(406, 122, "泛化界（Lemma 1）", 11.5, BLUE[3], 700))
    p.append(text(406, 150, "Pr[ ∀I: |û(I) − ū(I)| < ε ] ≥ 1 − δ", 9.8, INK, 600))
    p.append(text(406, 178, "ε = sqrt( (l ln|Σ| + ln(1/δ)) / n )", 9.8, INK, 600))
    p.append(text(406, 210, "含义：任务越多、improver 越短，", 9.0, BODY, 500))
    p.append(text(406, 228, "训练集上的平均分越接近真实期望。", 9.0, BODY, 500))
    p.append(text(406, 252, "因此用 û 选 improver 是合理的近似。", 9.0, BLUE[3], 600))

    p.append(rect(40, 292, 670, 104, "#f0fdfa", "#99f6e4", rx=9))
    p.append(text(56, 318, "等价的最大化视角（附录 A.3）", 11.2, TEAL[3], 700))
    p.append(text(56, 344, "M(u) 直接输出解；M_t = M_{t−1}(ũ)，ũ 是下游 utility 的平均。", 9.8, BODY, 500))
    p.append(text(56, 366, "用 λ 的抛硬币递归展开：以概率 λ 解下游，否则继续“最大化最大化器”。", 9.8, BODY, 500))
    p.append(text(56, 386, "警告：自指本身不保证变好；固定点也可能是一个极小值。", 9.8, RED[3], 700))

    p.append(rect(40, 420, 670, 88, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(56, 446, "理论没有证明的事", 11.2, ORANGE[3], 700))
    p.append(text(56, 470, "· 没有证明每一轮都提升；· 没有证明收敛到全局最优；", 9.6, BODY, 500))
    p.append(text(56, 491, "· 没有证明完整的 RSI（LM 权重未变）；· 没有给出任何安全性保证。", 9.6, BODY, 500))

    p.append(footer("来源：论文 §3、§7、附录 A；泛化界是标准 Chernoff + union bound，不是 STOP 特有的收敛定理。", 542))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 570
    p = [header(
        w, h,
        "证据边界：哪些是实验结论，哪些只是作者的动机",
        "把“已支持”和“未建立”分开，是读这类自改进论文最重要的习惯",
    )]

    supported = [
        "GPT-4 在 LPN 上把测试 meta-utility 从约 61% 提到约 70%",
        "改进后的 improver 在 5 个新任务上全部优于 seed",
        "GPT-4 能提出并实现束搜索、遗传算法、退火等策略",
        "沙箱绕过率可测：GPT-4 0.42%，GPT-3.5 0.12%",
        "GPT-3.5 / Mixtral 的自改进循环会退步",
        "泛化界支持用训练任务平均分近似真实期望",
    ]
    not_established = [
        "完整 RSI：LM 权重与架构始终冻结",
        "无界或自我加速的智能爆炸",
        "每一轮单调提升（论文明确说不必单调）",
        "自动发现的 scaffold 优于人类专家手写",
        "开放域 coding / 开放语言任务上的有效性",
        "真实部署中的安全性与可控性",
    ]

    p.append(rect(40, 96, 330, 372, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(56, 124, "已由实验支持", 12.5, GREEN[3], 700))
    yy = 154
    for row in supported:
        p.append(dot(62, yy - 4, 4, GREEN[0]))
        wrap = row
        p.append(text(76, yy, wrap, 9.2, BODY, 500))
        yy += 50

    p.append(rect(390, 96, 320, 372, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(406, 124, "尚未建立", 12.5, RED[3], 700))
    yy = 154
    for row in not_established:
        p.append(dot(412, yy - 4, 4, RED[0]))
        p.append(text(426, yy, row, 9.2, BODY, 500))
        yy += 50

    p.append(rect(40, 488, 670, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 507, "论文自己的定位：STOP 是“递归自改进代码生成”的一个小而可检验的案例，不是 AGI 或奇点的证据。", 9.8, INK, 600, "middle"))
    p.append(text(375, 524, "它最大的价值，是把“自改进会不会出问题”变成了可以在小任务上测量的问题。", 9.2, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §1、§5、§7、§8、附录 A；左栏数字口径见正文对应小节。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 652
    p = [header(
        w, h,
        "如果要自己复现：十条工程检查项",
        "STOP 的代码量不大，难的是把 utility、预算与失败模式管住",
    )]

    items = [
        ("01", "utility 要可评估、难 gaming", "加类型/形状/范围检查；先想清楚“怎么刷分”。", BLUE),
        ("02", "utility 用两种形式给出", "可调用函数 + 源码描述；纯英文描述会降低改进率。", TEAL),
        ("03", "预算写进 utility", "不要只写在 seed prompt 里；不严格执行就会被绕过。", ORANGE),
        ("04", "seed 保持最小可自指", "越简单越不容易在嵌套代码字符串时崩。", PURPLE),
        ("05", "保留候选与分数", "只留最优会丢掉踏脚石；归档/种群更稳。", GREEN),
        ("06", "训练/测试任务分离", "meta-utility 用训练集，最终在 held-out 上报告。", RED),
        ("07", "多 seed，看均值与方差", "单次运行可能下降；论文自己也报 5 次/25 次。", GRAY),
        ("08", "沙箱 + 静态检查 + 最小权限", "警告不等于防护；检测 exec / 关闭沙箱的写法。", BLUE),
        ("09", "先估算嵌套调用成本", "meta 层每评估一次，内层要跑很多次；预算会相乘。", TEAL),
        ("10", "冻结 evaluator 并版本化", "评估器一变，历史分数就不可比；所有改动留痕。", ORANGE),
    ]
    for i, (num, title, body, color) in enumerate(items):
        col = i % 2
        row = i // 2
        x = 40 + col * 338
        y = 96 + row * 98
        p.append(rect(x, y, 332, 84, color[1], color[2], rx=9))
        p.append(dot(x + 24, y + 26, 13, color[0]))
        p.append(text(x + 24, y + 30, num, 8.6, WHITE, 700, "middle"))
        p.append(text(x + 46, y + 30, title, 10.6, color[3], 700))
        p.append(text(x + 46, y + 52, body, 8.8, BODY, 500))
        p.append(text(x + 46, y + 70, "复现检查项", 7.8, MUTED, 400))

    p.append(rect(40, 592, 670, 34, "#f8fafc", "#e2e8f0", rx=7))
    p.append(text(375, 612, "代码：github.com/microsoft/stop；模型：gpt-4-0314、gpt-3.5-turbo-0613、Mixtral-8x7B-Instruct-v0.1。", 9.0, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4、§6、§7、附录 K、M；检查项是本文根据论文与工程经验整理的，不是论文原文清单。", 644))
    return "".join(p)


FIGS = [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09, fig10, fig11]


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for i, fig in enumerate(FIGS, 1):
        svg = fig()
        path = IMG_DIR / f"fig{i:02d}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
