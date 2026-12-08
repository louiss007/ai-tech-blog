#!/usr/bin/env python3
"""Generate the eleven diagrams for the Harness^2 article.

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
    p.append(text(x + w / 2, y + h / 2 - 4, label, label_size, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, MUTED, 400, "middle"))


def bullet(p, x, y, value, width=330, size=10.5, color=BODY, step=19):
    p.append(text(x, y, "• " + value, size, color, 500))
    return y + step


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 560
    p = [header(
        w, h,
        "Harness²：两层递归，一个任务流",
        "任务层改当前执行 harness；改进层把改进过程变成下一次的起点",
    )]

    p.append(rect(30, 88, 690, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 114, "开放世界任务流 q1 → q2 → … → qN：无标准答案、任务不复用、每个任务可重跑但预算有界", 10.6, INK, 600, "middle"))

    # left panel
    p.append(rect(30, 146, 420, 320, "#fbfdff", "#dbeafe", rx=10))
    p.append(text(240, 172, "任务层递归（每个任务内）", 13, BLUE[3], 700, "middle"))

    arrow_box(p, 48, 192, 150, 58, "当前执行 harness H", "8 个可编辑文件", BLUE)
    arrow_box(p, 222, 192, 190, 58, "参考执行 e0", "轨迹 τ + 交付物 y", GRAY)
    p.append(line(198, 221, 220, 221, BLUE[0], 1.8, marker="arrow-blue"))

    arrow_box(p, 48, 274, 170, 58, "INV 候选", "规划 / 工具 / 上下文 / 委派", TEAL)
    arrow_box(p, 242, 274, 170, 58, "DOM 候选", "领域知识 / 流程 / 约束", ORANGE)
    p.append(line(223, 250, 140, 272, LINE, 1.5, marker="arrow"))
    p.append(line(300, 250, 330, 272, LINE, 1.5, marker="arrow"))

    arrow_box(p, 48, 356, 170, 52, "Probe", "同任务、同模型、同环境", PURPLE)
    arrow_box(p, 242, 356, 170, 52, "行为对比", "缓解 / 不变 / 回退", PURPLE)
    p.append(line(133, 332, 133, 354, LINE, 1.5, marker="arrow-purple"))
    p.append(line(327, 332, 327, 354, LINE, 1.5, marker="arrow-purple"))
    p.append(line(218, 382, 240, 382, LINE, 1.5, marker="arrow-purple"))

    arrow_box(p, 48, 430, 364, 22, "Compose：合并 / 修正 / 采纳 / KEEP_BASE → 执行后继 H′ → 交付物", "", BLUE, label_size=10.4)
    p.append(text(240, 470, "R_t 在整个任务层递归中固定", 9.6, MUTED, 500, "middle"))

    # right panel
    p.append(rect(466, 146, 254, 320, "#fffdfb", "#f3e2d2", rx=10))
    p.append(text(593, 172, "改进层递归（跨任务）", 13, ORANGE[3], 700, "middle"))
    arrow_box(p, 482, 190, 222, 54, "完整记录 D_t", "参考 / 候选 / 探测 / 决定 / 选中", ORANGE)
    arrow_box(p, 482, 258, 222, 50, "Reflect", "哪些改动有效、在什么条件下", ORANGE)
    p.append(line(593, 244, 593, 256, LINE, 1.6, marker="arrow-orange"))
    arrow_box(p, 482, 322, 222, 58, "Harness Improvement Library", "可执行 harness + EXPERIENCE.md", TEAL)
    p.append(line(593, 308, 593, 320, LINE, 1.6, marker="arrow-teal"))
    arrow_box(p, 482, 394, 222, 46, "R_{t+1} = Update(R_t, H_t*, D_t)", "只有库演化，算法固定", PURPLE, label_size=10.2)
    p.append(line(593, 380, 593, 392, LINE, 1.6, marker="arrow-purple"))
    p.append(text(593, 456, "→ 指导下一次 Propose", 9.8, PURPLE[3], 600, "middle"))

    p.append(rect(30, 488, 690, 44, "#f0fdf4", "#bbf7d0", rx=9))
    p.append(text(375, 516, "中心问题：递归自我改进，能否同时改进当前 harness 与未来改进 harness 的方式？", 11.2, GREEN[3], 700, "middle"))

    p.append(footer("来源：论文 §2、图 3；R_t 为改进 harness，H 为执行 harness。", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 540
    p = [header(
        w, h,
        "一个 harness，八个可编辑文件",
        "每个组件都是文件，所以一次 harness 修改就是一次 diff",
    )]

    card(p, 30, 100, 330, 176, "上下文构造：什么进入上下文，何时进入", [
        "C1 系统提示  systemprompt.md —— 每次调用",
        "C2 护栏      guardrails.md —— 每次调用",
        "C3 记忆      LongTermMEMORY.md —— 每次调用",
        "C6 技能      skills/<n>/SKILL.md —— 按需",
        "C1–C3 成本最高：每个 token 都和执行预算竞争",
    ], BLUE, title_size=12, body_size=9.8, step=20)

    card(p, 390, 100, 330, 176, "工具接口：模型能调用什么，怎么调用", [
        "C4 工具说明  tool_guidance.md —— 每次调用",
        "C7 脚本      scripts/<n>.py —— 经 bash 按需",
        "",
        "工具说明每次都在上下文里；脚本只执行，",
        "不必逐 token 推理。",
    ], TEAL, title_size=12, body_size=9.8, step=20)

    card(p, 30, 296, 330, 150, "编排：有多少个模型上下文", [
        "C5 子智能体  sub_agents/<n>/AGENT.md",
        "",
        "独立上下文，只返回结果。",
        "适合「输入大、答案小」的有界子任务。",
    ], PURPLE, title_size=12, body_size=9.8, step=20)

    card(p, 390, 296, 330, 150, "中间件控制：工具循环里的代码", [
        "C8 插件      plugin/<n>.ts",
        "",
        "在工具调用前后执行，不受模型是否愿意遵守影响。",
        "唯一能「强制执行」而非「提醒」的组件。",
    ], ORANGE, title_size=12, body_size=9.8, step=20)

    p.append(rect(30, 466, 690, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 488, "成本与杠杆的顺序：按需技能/脚本 < 插件 < 子智能体 < always-on 文本", 10.8, INK, 700, "middle"))
    p.append(text(375, 505, "论文提示词：always-on prose 是最贵的形式；加 prose 会提高「推理到预算耗尽、什么都没产出」的风险", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §2.1、表 5、图 2；C8 在工具循环内，C5 是唯一新增推理上下文的组件。", 530))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 520
    p = [header(
        w, h,
        "没有标准答案，怎么判断一次修改值不值",
        "Propose–Probe–Compose：用行为对比，而不是分数，来指导编辑",
    )]

    cols = [
        (30, BLUE, "1  Propose", [
            "参考执行 e0 揭示 harness 如何行为，",
            "不揭示交付物是否正确。",
            "",
            "INV 候选：agent 怎么工作",
            "规划 / 工具 / 上下文 / 委派",
            "",
            "DOM 候选：从业者知道什么",
            "领域知识 / 流程 / 约束",
            "",
            "库组件可复用，但工作区事实",
            "必须回到当前任务证据重新核对。",
        ]),
        (270, TEAL, "2  Probe", [
            "候选 harness 在同一任务、",
            "同一模型、同一环境下执行。",
            "",
            "与参考执行比较轨迹与交付物：",
            "• 是否缓解了被针对的缺陷",
            "• 相关行为是否不变",
            "• 是否引入回退",
            "",
            "这是行为对比，不是正确性验证：",
            "执行有随机性，模型有共享偏差。",
        ]),
        (510, ORANGE, "3  Compose", [
            "读参考执行、候选 harness、",
            "它们相对当前 harness 的 diff，",
            "以及所有任务内证据。",
            "",
            "• 合并有证据支持的修改",
            "• 修正相互冲突的编辑",
            "• 采纳一个候选",
            "• 保留当前 harness（KEEP_BASE）",
            "",
            "每个决定绑定一个具体观察；",
            "组合后必须再执行一次。",
        ]),
    ]

    for x, color, title, body in cols:
        p.append(rect(x, 98, 210, 330, color[1], color[2], rx=10))
        p.append(rect(x, 98, 210, 42, color[0], None, rx=10))
        p.append(text(x + 105, 125, title, 13, WHITE, 700, "middle"))
        yy = 164
        for row in body:
            p.append(text(x + 16, yy, row, 9.6, BODY, 500))
            yy += 17

    p.append(line(240, 260, 268, 260, LINE, 1.8, marker="arrow"))
    p.append(line(480, 260, 508, 260, LINE, 1.8, marker="arrow"))

    p.append(rect(30, 446, 690, 50, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(375, 468, "关键限定：行为对比只回答「修改有没有按预期改变行为」，不回答「交付物对不对」。", 10.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 486, "选择器看不到 harness，也看不到分数；被采用的 H* 只代表 adopted，不代表 verified optimal。", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文 §2.2.1、§2.2.2；提示词见附录 H。", 510))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 500
    p = [header(
        w, h,
        "并行与串行：宽度与深度",
        "k 控制探索预算；k=1 时两种形式都退化为一次对比步",
    )]

    # parallel
    p.append(rect(28, 96, 340, 336, "#fbfdff", "#dbeafe", rx=10))
    p.append(text(198, 120, "(a) 并行递归：宽度", 12.5, BLUE[3], 700, "middle"))
    arrow_box(p, 44, 138, 138, 50, "k 次参考执行 B", "当前 harness", GRAY)
    arrow_box(p, 198, 138, 154, 50, "k 组 INV + k 组 DOM", "候选 + 各自执行", TEAL)
    p.append(line(182, 163, 196, 163, LINE, 1.5, marker="arrow"))
    arrow_box(p, 44, 214, 138, 50, "候选池 P", "harness + 执行记录", ORANGE)
    arrow_box(p, 198, 214, 154, 50, "k 个 Compose", "每个都看完整池", BLUE)
    p.append(line(182, 239, 196, 239, LINE, 1.5, marker="arrow"))
    arrow_box(p, 44, 290, 138, 50, "k 份后继 H_j′", "各自执行", TEAL)
    arrow_box(p, 198, 290, 154, 50, "盲选", "匿名交付物", PURPLE)
    p.append(line(182, 315, 196, 315, LINE, 1.5, marker="arrow"))
    p.append(text(198, 376, "一次 population update；k 控制宽度，不控制深度", 9.4, MUTED, 500, "middle"))

    # sequential
    p.append(rect(382, 96, 340, 336, "#fffdfb", "#f3e2d2", rx=10))
    p.append(text(552, 120, "(b) 串行递归：深度", 12.5, ORANGE[3], 700, "middle"))
    arrow_box(p, 398, 138, 100, 50, "H(0)=H0", "起点", GRAY)
    arrow_box(p, 520, 138, 100, 50, "第 1 步", "INV/DOM + 对比", ORANGE)
    arrow_box(p, 642, 138, 64, 50, "H(1)", "checkpoint", BLUE)
    p.append(line(498, 163, 518, 163, LINE, 1.5, marker="arrow"))
    p.append(line(620, 163, 640, 163, LINE, 1.5, marker="arrow"))
    arrow_box(p, 398, 220, 222, 50, "第 2 步：带累积历史 E(1)", "可保留 / 修正 / 推翻前一步", ORANGE)
    arrow_box(p, 642, 220, 64, 50, "H(2)", "…", BLUE)
    p.append(line(620, 245, 640, 245, LINE, 1.5, marker="arrow"))
    arrow_box(p, 398, 302, 222, 50, "第 k 步：带 E(k−1)", "最终组合", ORANGE)
    arrow_box(p, 642, 302, 64, 50, "H(k)", "终点", BLUE)
    p.append(line(620, 327, 640, 327, LINE, 1.5, marker="arrow"))
    p.append(text(552, 376, "后续步骤能用当前与之前证据修正前面的改动", 9.4, MUTED, 500, "middle"))

    p.append(rect(28, 448, 694, 36, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 471, "两种形式共享同一个对比步 Φ；最终选择只选交付物，不重写 harness。", 10.4, BODY, 600, "middle"))

    p.append(footer("来源：论文 §2.2.2、图 4；并行实现只做一次 population update。", 495))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 510
    p = [header(
        w, h,
        "改进层递归：留下可执行 harness 与可迁移经验",
        "R_{t+1} = Update(R_t, H_t*, D_t)；模型权重、阶段指令、决策规则不变",
    )]

    arrow_box(p, 30, 100, 150, 66, "D_t", "参考 / 候选 / 探测 / 决定 / 选中", GRAY)
    arrow_box(p, 210, 100, 150, 66, "Reflect", "哪些改动有效、在什么条件下", ORANGE)
    arrow_box(p, 390, 100, 170, 66, "Library entry", "adopted harness + EXPERIENCE.md", TEAL)
    arrow_box(p, 590, 100, 130, 66, "Index → 下一次", "按需检索相关条目", PURPLE)
    for x1, x2 in ((180, 208), (360, 388), (560, 588)):
        p.append(line(x1, 133, x2, 133, LINE, 1.8, marker="arrow"))

    # entry structure
    p.append(rect(30, 196, 350, 220, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(205, 222, "一个库条目里有什么", 12.5, TEAL[3], 700, "middle"))
    rows = [
        ("可执行 harness", "完整组件树，不是 prose 摘要"),
        ("EXPERIENCE.md", "cue：适用情境的形状"),
        ("", "lesson：对 harness 执行的操作"),
        ("", "evidence：支撑它的执行对比"),
        ("", "confidence：high / medium / low"),
        ("index", "后续 session 按需查看"),
    ]
    yy = 252
    for a, b in rows:
        if a:
            p.append(text(50, yy, a, 10.2, TEAL[3], 700))
        p.append(text(178 if a else 178, yy, b, 9.8, BODY, 500))
        yy += 25

    # reuse contrast
    p.append(rect(400, 196, 320, 100, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(560, 220, "不要直接继承上一次执行 harness", 11.5, RED[3], 700, "middle"))
    p.append(text(560, 244, "任务分布漂移时，高度定制的 harness", 9.8, BODY, 500, "middle"))
    p.append(text(560, 262, "会给递归改进带来噪声。", 9.8, BODY, 500, "middle"))
    p.append(text(560, 282, "每次仍从公共 H0 出发。", 9.6, MUTED, 500, "middle"))

    p.append(rect(400, 316, 320, 100, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(560, 340, "要复用组件 + 经验", 11.5, GREEN[3], 700, "middle"))
    p.append(text(560, 364, "Propose 选择性地复用或改编组件；", 9.8, BODY, 500, "middle"))
    p.append(text(560, 382, "积累的经验影响 Probe 与 Compose。", 9.8, BODY, 500, "middle"))
    p.append(text(560, 402, "产物会过时，知识可以迁移。", 9.6, GREEN[3], 600, "middle"))

    p.append(rect(30, 440, 690, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 462, "证据不足时，Reflect 不写新经验条目：一个 confounded 的记录，比一个编出来的归因更有用。", 10.2, INK, 600, "middle"))
    p.append(text(375, 478, "被选中 ≠ 编辑有效；Reflector 要逐条 diff 候选，并优先标记 confounded。", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §2.3、附录 D.2、提示词 6。", 502))
    return "".join(p)


# ------------------------------------------------------------------ charts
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


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 570
    p = [header(
        w, h,
        "主结果：单步提升，递归继续加码",
        "三个基准、四种配置；Base → Harness² 单步 → 并行递归 k=5",
    )]

    panels = [
        (25, "WorkBuddy-Bench Avg", 55, 85,
         [[72.4, 77.5, 80.8], [74.5, 77.5, 80.4], [64.2, 75.7, 79.6], [64.4, 75.3, 78.3]]),
        (260, "JobBench Score", 15, 45,
         [[31.5, 36.0, 39.0], [33.9, 35.3, 39.5], [20.6, 24.2, 28.4], [23.6, 24.8, 27.9]]),
        (495, "LAB Partial", 50, 90,
         [[79.9, 81.9, 84.5], [71.6, 75.6, 78.5], [59.6, 71.4, 78.1], [58.1, 65.9, 70.7]]),
    ]
    labels = ["Gemini\nOpenCode", "Gemini\nCodex", "GLM-5\nOpenCode", "GLM-5\nCodex"]
    colors = [GRAY[0], BLUE[0], TEAL[0]]

    for x, title, ymin, ymax, data in panels:
        p.append(text(x + 110, 100, title, 12.5, INK, 700, "middle"))
        chart_frame(p, x + 34, 116, 186, 330, ymin, ymax)
        group_w = 186 / len(data)
        for gi, vals in enumerate(data):
            gx = x + 34 + gi * group_w
            bw = 14
            start = gx + (group_w - 3 * bw - 2 * 3) / 2
            for bi, v in enumerate(vals):
                bx = start + bi * (bw + 3)
                bh = (v - ymin) / (ymax - ymin) * 330
                bar(p, bx, 446, bw, bh, colors[bi])
            p.append(text(gx + group_w / 2, 468, labels[gi].split("\n")[0], 7.2, MUTED, 500, "middle"))
            p.append(text(gx + group_w / 2, 480, labels[gi].split("\n")[1], 7.2, MUTED, 500, "middle"))

    # annotations
    p.append(text(135, 510, "GLM-5 + OpenCode 单步 +11.5", 8.6, TEAL[3], 600, "middle"))
    p.append(text(370, 510, "Gemini + OpenCode 单步 +4.5", 8.6, BLUE[3], 600, "middle"))
    p.append(text(605, 510, "GLM-5 + OpenCode 单步 +11.8", 8.6, ORANGE[3], 600, "middle"))

    # legend
    lx = 190
    for label, color in zip(["Base harness", "Harness² k=1", "Harness² k=5"], colors):
        p.append(rect(lx, 533, 14, 12, color, None, rx=2))
        p.append(text(lx + 20, 543, label, 9.4, BODY, 500))
        lx += 130

    p.append(footer("来源：论文表 1、表 2；数值为三次运行均值，这里省略标准差。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 540
    p = [header(
        w, h,
        "把预算 k 花在递归改进上",
        "k 从 1 增到 5，递归形式单调上升；基线更小或不稳定",
    )]

    def panel(x, title, series, ymin, ymax):
        p.append(text(x + 160, 100, title, 12.5, INK, 700, "middle"))
        chart_frame(p, x + 36, 116, 284, 300, ymin, ymax)
        for name, vals, color, dash in series:
            pts = []
            for i, v in enumerate(vals):
                xx = x + 36 + i * (284 / 4)
                yy = ypos(116, 300, ymin, ymax, v)
                pts.append((xx, yy))
            p.append(polyline(pts, color, 2.2, dashed=dash))
            for xx, yy in pts:
                p.append(dot(xx, yy, 2.8, color))
        # x labels
        for i in range(1, 6):
            xx = x + 36 + (i - 1) * (284 / 4)
            p.append(text(xx, 432, str(i), 8.6, MUTED, 500, "middle"))
        p.append(text(x + 178, 448, "scaling budget k", 8.8, MUTED, 500, "middle"))

    panel(25, "WB-code", [
        ("Parallel", [76.5, 77.6, 78.7, 79.8, 80.8], TEAL[0], False),
        ("Sequential", [76.5, 78.1, 79.0, 79.5, 79.8], TEAL[0], True),
        ("Best-of-k base", [73.4, 74.0, 74.2, 74.3, 74.3], GRAY[0], True),
        ("ReasoningBank", [73.4, 73.8, 73.5, 73.9, 74.0], ORANGE[0], True),
        ("Harness Scaling", [75.3, 76.0, 74.8, 75.2, 75.8], PURPLE[0], True),
    ], 72, 82)

    panel(390, "WB-office", [
        ("Parallel", [79.5, 80.6, 81.7, 82.6, 83.4], TEAL[0], False),
        ("Sequential", [79.5, 80.4, 81.2, 81.8, 82.2], TEAL[0], True),
        ("Best-of-k base", [74.0, 74.2, 74.1, 74.3, 74.3], GRAY[0], True),
        ("ReasoningBank", [76.8, 77.0, 76.6, 76.9, 77.0], ORANGE[0], True),
        ("Harness Scaling", [77.9, 78.4, 77.0, 77.4, 78.0], PURPLE[0], True),
    ], 73, 85)

    # legend
    lx = 70
    for label, color, dash in [
        ("Ours (parallel)", TEAL[0], False),
        ("Ours (sequential)", TEAL[0], True),
        ("Best-of-k base", GRAY[0], True),
        ("ReasoningBank", ORANGE[0], True),
        ("Harness Scaling", PURPLE[0], True),
    ]:
        p.append(line(lx, 478, lx + 18, 478, color, 2.2, dashed=dash))
        p.append(text(lx + 24, 482, label, 8.6, BODY, 500))
        lx += 132

    p.append(text(375, 505, "端点为论文图 5 与正文给出的数值；中间曲线为趋势示意，不用于精确读数。", 9.2, MUTED, 500, "middle"))
    p.append(footer("来源：论文 §4、图 5；并行与串行在 k=1–5 内均单调上升。", 532))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 550
    p = [header(
        w, h,
        "消融与经验复用：三笔贡献账",
        "库、scope 分工、组合都影响单步；k=5 的库能在不额外探测时继续带来增益",
    )]

    # left: ablation deltas
    p.append(rect(25, 96, 330, 350, "#fbfdff", "#dbeafe", rx=10))
    p.append(text(190, 120, "消融：相对完整 Harness² 的损失", 11.5, BLUE[3], 700, "middle"))
    p.append(text(190, 140, "WorkBuddy（蓝）/ JobBench（橙），k=1", 8.8, MUTED, 500, "middle"))
    # axis at x=185
    axis = 185
    p.append(line(axis, 160, axis, 400, LINE, 1.2))
    for i in range(0, 5):
        xx = axis - i * 26
        p.append(text(xx, 414, "0" if i == 0 else f"-{i}", 8, MUTED, 400, "middle"))
    cats = [
        ("w/o library", 3.1, 1.8),
        ("w/o scoping", 2.9, 3.7),
        ("w/o composition", 1.6, 1.9),
    ]
    for i, (name, wb, jb) in enumerate(cats):
        yy = 178 + i * 70
        p.append(text(axis + 12, yy + 5, name, 9.4, INK, 600))
        # wb bar
        p.append(rect(axis - wb * 26, yy - 12, wb * 26, 16, BLUE[0], None, rx=2))
        p.append(text(axis - wb * 26 - 4, yy, f"-{wb}", 8.4, BLUE[3], 600, "end"))
        # jb bar
        p.append(rect(axis - jb * 26, yy + 6, jb * 26, 16, ORANGE[0], None, rx=2))
        p.append(text(axis - jb * 26 - 4, yy + 18, f"-{jb}", 8.4, ORANGE[3], 600, "end"))

    # left bottom callout
    p.append(rect(45, 430, 290, 54, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(190, 452, "直接改、不用执行对比：", 9.6, RED[3], 700, "middle"))
    p.append(text(190, 470, "Code 73.4→63.2（-10.2）；Web 69.9→65.0（-4.9）", 8.8, BODY, 500, "middle"))

    # right: k=5 library gains
    p.append(rect(380, 96, 340, 210, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(550, 120, "k=5 库的额外增益（不再探测）", 11.5, TEAL[3], 700, "middle"))
    gains = [("Code", 0.9), ("Web", 4.4), ("Office", 5.1)]
    base_y = 260
    for i, (name, g) in enumerate(gains):
        bx = 440 + i * 85
        bh = g * 22
        p.append(rect(bx, base_y - bh, 40, bh, TEAL[0], None, rx=3))
        p.append(text(bx + 20, base_y - bh - 8, f"+{g}", 9.4, TEAL[3], 700, "middle"))
        p.append(text(bx + 20, base_y + 18, name, 9.2, BODY, 600, "middle"))
    p.append(line(420, base_y, 690, base_y, LINE, 1.2))

    # right lower: transfer + LOO
    p.append(rect(380, 326, 340, 158, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(550, 350, "迁移与离线复用", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(400, 376, "JobBench → WorkBuddy（单步）：", 9.2, INK, 600))
    p.append(text(610, 376, "+0.6 / +0.5 / +2.9", 9.2, ORANGE[3], 700))
    p.append(text(400, 400, "留一法复跑（离线分析）：", 9.2, INK, 600))
    p.append(text(610, 400, "+1.9 / +1.7", 9.2, ORANGE[3], 700))
    p.append(text(400, 424, "WB / JB；允许读取前后任务条目，", 8.6, MUTED, 500))
    p.append(text(400, 442, "不是在线增益估计。", 8.6, MUTED, 500))
    p.append(text(400, 466, "库溯源：22%（LAB/WB-office）/ 47%（JB）", 8.6, MUTED, 500))

    p.append(footer("来源：论文表 3、表 6、§4、图 7、图 11；组件消融显示 skills 与 scripts 贡献最大。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 570
    p = [header(
        w, h,
        "一个案例：43.1 → 77.8，改的是流程不是知识",
        "JobBench 制片任务：基线没有跨文件对账，也没有在写完后重新打开产物",
    )]

    # left
    p.append(rect(28, 96, 214, 380, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(135, 122, "Base harness", 12.5, RED[3], 700, "middle"))
    p.append(text(135, 152, "43.1", 26, RED[3], 700, "middle"))
    p.append(text(47, 190, "失败模式 1", 9.8, RED[3], 700))
    p.append(text(47, 210, "数字从未跨文件对账", 9.2, BODY, 500))
    p.append(text(47, 228, "各文件里的同一数字", 8.8, MUTED, 500))
    p.append(text(47, 246, "没有互相核对。", 8.8, MUTED, 500))
    p.append(text(47, 278, "失败模式 2", 9.8, RED[3], 700))
    p.append(text(47, 298, "产物写完后从未", 9.2, BODY, 500))
    p.append(text(47, 316, "重新打开验证", 9.2, BODY, 500))
    p.append(text(47, 334, "“确认存在”≠“确认正确”", 8.8, MUTED, 500))
    p.append(rect(47, 360, 176, 94, "#ffffff", "#fca5a5", rx=8))
    p.append(text(135, 384, "轨迹里的问题", 9.6, INK, 700, "middle"))
    p.append(text(135, 404, "不是“不懂业务”，", 8.8, BODY, 500, "middle"))
    p.append(text(135, 422, "而是流程没有闭环。", 8.8, BODY, 500, "middle"))
    p.append(text(135, 442, "这决定了该改哪些组件。", 8.4, MUTED, 500, "middle"))

    # middle
    p.append(rect(258, 96, 274, 380, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(395, 122, "Composed harness：四条编辑", 12, BLUE[3], 700, "middle"))
    edits = [
        ("C2 护栏 · 1,464 B", "盘点全部输入；每个数字追溯来源；结束前重新打开每个产物。"),
        ("C6 技能 · 4,942 B", "档期/场地/人力/预算的对账机制；来源层级；承诺支出 vs 条件支出；工时上限。"),
        ("C4 工具说明 · 645 B", "处理 $50、1,200 等格式；websearch 只重试一次；不搜工作区已有事实。"),
        ("C7 脚本 · 3,881 B", "inspect_inputs.py 一次 dump 输入；verify_outputs.py 检查写出值 vs 读者看到值。"),
    ]
    yy = 150
    for title, body in edits:
        p.append(rect(272, yy, 246, 72, "#ffffff", "#bfdbfe", rx=7))
        p.append(text(284, yy + 20, title, 9.6, BLUE[3], 700))
        # naive wrap: split body into two lines at ~26 chars
        if len(body) > 30:
            cut = body.rfind("；", 0, 34)
            if cut == -1:
                cut = 28
            line1, line2 = body[:cut + 1], body[cut + 1:]
        else:
            line1, line2 = body, ""
        p.append(text(284, yy + 40, line1, 8.4, BODY, 500))
        if line2:
            p.append(text(284, yy + 56, line2, 8.4, BODY, 500))
        yy += 80

    # right
    p.append(rect(548, 96, 174, 380, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(635, 122, "重跑", 12.5, GREEN[3], 700, "middle"))
    p.append(text(635, 158, "77.8", 28, GREEN[3], 700, "middle"))
    p.append(text(635, 180, "+34.7", 11, GREEN[3], 700, "middle"))
    p.append(text(566, 216, "✓ 跨文件数字对上了", 9, BODY, 500))
    p.append(text(566, 238, "✓ memo 缺失章节补回", 9, BODY, 500))
    p.append(text(566, 260, "✓ 产物被重新打开检查", 9, BODY, 500))
    p.append(text(566, 298, "两条干预：", 9.4, INK, 700))
    p.append(text(566, 318, "INV 过程护栏", 8.8, BLUE[3], 600))
    p.append(text(566, 336, "+ DOM 领域技能", 8.8, ORANGE[3], 600))
    p.append(text(566, 366, "Composer 保留", 8.8, MUTED, 500))
    p.append(text(566, 384, "全部四条编辑", 8.8, MUTED, 500))
    p.append(text(566, 414, "adopted ≠ 每条", 8.4, MUTED, 500))
    p.append(text(566, 432, "编辑都有效", 8.4, MUTED, 500))

    p.append(rect(28, 490, 694, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 512, "案例的共同规律：改的是“怎么做”的可执行流程，不是往 always-on 文本里再加一段“要仔细”。", 10.2, INK, 600, "middle"))
    p.append(text(375, 528, "技能、脚本、护栏、插件各自负责一种成本更低的执行形式。", 9.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文图 9、附录 E.7；分数为 JobBench rubric 评分。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 570
    p = [header(
        w, h,
        "递归也会把错误放大：三类回退",
        "论文图 14 的九个案例；分数是回溯评估，pipeline 当时看不到",
    )]

    cols = [
        (25, RED, "1  选择器选错", [
            ("WB-code  96→55  (−41)", "候选 95/85/85/80/55，选了 55：", "“完整、最朴素”。"),
            ("WB-web  100→70", "四个候选 100，选了第五个；", "只满足一条静态检查。"),
            ("LAB  54→26", "更窄的覆盖被选中；", "77 条里 57 条失败。"),
            ("教训", "选择器要平衡覆盖与精确，", "不能只奖励“看起来完整”。"),
        ]),
        (265, ORANGE, "2  错误前提被复制", [
            ("WB-code  50→42  (−8)", "编辑规定 key=name 存储；", "参考实现转小写，6/12 检查失败。"),
            ("LAB  75→64  (−11)", "id() 缓存“够了”；", "4/11 测试需要等价 dict。"),
            ("LAB  83→81  (−2)", "技能预先决定立场；", "评分标准奖励相反结论。"),
            ("教训", "编辑器写的 checker 抓不到", "编辑器自己的假设。"),
        ]),
        (505, PURPLE, "3  执行与评测噪声", [
            ("WB-web  31→24  (−7)", "双峰的全有或全无表；", "两次 stock run 也失败同一项。"),
            ("JobBench  44→10  (−34)", "3 个 judge session 无判定；", "未解析被记为失败。"),
            ("JobBench  16→8  (−8)", "PDF 技能验证 33/33 个值；", "评分标准根本不读 PDF。"),
            ("教训", "重复执行，记录 evaluator 异常，", "把编辑效果与波动分开。"),
        ]),
    ]

    for x, color, title, rows in cols:
        p.append(rect(x, 96, 220, 404, color[1], color[2], rx=10))
        p.append(rect(x, 96, 220, 40, color[0], None, rx=10))
        p.append(text(x + 110, 122, title, 11.8, WHITE, 700, "middle"))
        yy = 158
        for head, l1, l2 in rows:
            if head == "教训":
                p.append(rect(x + 12, yy - 12, 196, 64, "#ffffff", color[2], rx=6))
                p.append(text(x + 22, yy + 6, "教训", 9.4, color[3], 700))
                p.append(text(x + 22, yy + 24, l1, 8.6, BODY, 500))
                p.append(text(x + 22, yy + 40, l2, 8.6, BODY, 500))
                yy += 82
            else:
                p.append(text(x + 16, yy, head, 9.2, color[3], 700))
                p.append(text(x + 16, yy + 17, l1, 8.4, BODY, 500))
                p.append(text(x + 16, yy + 32, l2, 8.4, BODY, 500))
                yy += 58

    p.append(rect(25, 514, 700, 34, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 536, "论文没有给出总体回退率；九个案例用于说明三类风险，而不是风险大小的估计。", 10.2, INK, 600, "middle"))

    p.append(footer("来源：论文附录 E.6、图 14。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 530
    p = [header(
        w, h,
        "证据边界：哪些是结论，哪些是承诺",
        "把“提升”与“证明正确”分开；把“库级学习”与“完全 RSI”分开",
    )]

    p.append(rect(28, 96, 340, 330, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(198, 122, "已由实验支持", 14, GREEN[3], 700, "middle"))
    supported = [
        "单步改进在 3 个基准 × 4 个配置上都有提升",
        "并行/串行递归在 k=1–5 内单调上升",
        "去掉库、scope 分工、组合都会掉分",
        "k=5 库能在不额外探测时带来增益",
        "JobBench 库可迁移到 WorkBuddy",
        "同一模型做执行器与编辑器也能提升",
        "adopted harness 可跨模型迁移（WB Code/Office）",
        "工具错误率下降；生产 harness 对比有增益",
        "改进过程可沉淀为可执行 harness + 经验",
    ]
    yy = 154
    for row in supported:
        p.append(text(48, yy, "✓", 10.5, GREEN[0], 700))
        p.append(text(66, yy, row, 9.4, BODY, 500))
        yy += 28

    p.append(rect(384, 96, 340, 330, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(554, 122, "尚未建立", 14, RED[3], 700, "middle"))
    nots = [
        "交付物的正确性；行为对比不是验证",
        "k 更大时仍单调，或存在普适最优预算",
        "每个组件的效果可加",
        "任意领域、任意分布之间的迁移",
        "同模型在所有预算下与强编辑器持平",
        "任意模型、任意基准的迁移",
        "同等算力/成本下的严格优势",
        "完全自修改：权重、阶段指令、决策规则固定",
        "真实开放世界、安全与对抗输入",
    ]
    yy = 154
    for row in nots:
        p.append(text(404, yy, "✗", 10.5, RED[0], 700))
        p.append(text(422, yy, row, 9.4, BODY, 500))
        yy += 28

    p.append(rect(28, 444, 696, 48, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(375, 466, "“无标签”不等于“无判断”：编辑器、选择器、benchmark judge 都在做模型判断。", 10.2, ORANGE[3], 700, "middle"))
    p.append(text(375, 483, "“最多 +11.5”是配置间最大值；三次运行、无显著性检验，小差距要谨慎。", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 §4、§5、附录 F；完整口径见正文第 12 节。", 520))
    return "".join(p)


FIGS = [
    ("fig01-two-levels.svg", fig01),
    ("fig02-eight-components.svg", fig02),
    ("fig03-contrastive-step.svg", fig03),
    ("fig04-parallel-sequential.svg", fig04),
    ("fig05-improvement-library.svg", fig05),
    ("fig06-main-results.svg", fig06),
    ("fig07-scaling-budget.svg", fig07),
    ("fig08-ablation-transfer.svg", fig08),
    ("fig09-case-study.svg", fig09),
    ("fig10-failure-modes.svg", fig10),
    ("fig11-evidence-boundary.svg", fig11),
]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in FIGS:
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
