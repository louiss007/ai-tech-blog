#!/usr/bin/env python3
"""Generate the eleven diagrams for the HyperAgents article.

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

COLORS = [BLUE, TEAL, ORANGE, PURPLE, GREEN, RED, GRAY]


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


def arrow_box(p, x, y, w, h, label, sub, color):
    p.append(rect(x, y, w, h, color[1], color[2], rx=8))
    p.append(text(x + w / 2, y + h / 2 - 4, label, 11.5, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, 9.2, MUTED, 400, "middle"))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 540
    p = [header(
        w, h,
        "DGM 的暗门，与 HyperAgent 的合并",
        "上：任务与改进共用一个 coding agent；下：任务与改进被合并进同一个可编辑程序",
    )]

    p.append(text(40, 104, "DGM：改进机制是手写的", 13, INK, 700))
    y = 120
    arrow_box(p, 40, y, 92, 64, "归档", "历史 agent", GRAY)
    arrow_box(p, 152, y, 92, 64, "选择", "父代", GRAY)
    arrow_box(p, 264, y, 156, 64, "Coding Agent", "task + meta 同一程序", BLUE)
    arrow_box(p, 440, y, 128, 64, "手写指令", "固定 prompt", RED)
    arrow_box(p, 588, y, 120, 64, "新 Agent", "改代码", BLUE)
    for x1, x2 in ((132, 150), (244, 262), (420, 438), (568, 586)):
        p.append(line(x1, y + 32, x2, y + 32, LINE, 1.8, marker="arrow"))
    p.append(text(375, 208, "评估：coding 任务；改进：改代码。两者都是写代码，所以能力对齐", 10.2, BLUE[3], 600, "middle"))

    p.append(text(40, 258, "DGM-H：改进机制也在搜索空间里", 13, INK, 700))
    y = 274
    arrow_box(p, 40, y, 92, 72, "归档", "hyperagents", GRAY)
    arrow_box(p, 152, y, 92, 72, "选择", "按分数/子代", GRAY)
    arrow_box(p, 264, y, 190, 72, "Hyperagent", "task agent + meta agent", TEAL)
    arrow_box(p, 474, y, 142, 72, "元认知自修改", "meta 可以改自己", ORANGE)
    arrow_box(p, 636, y, 72, 72, "新 Agent", "整包代码", TEAL)
    for x1, x2 in ((132, 150), (244, 262), (454, 472), (616, 634)):
        p.append(line(x1, y + 36, x2, y + 36, LINE, 1.8, marker="arrow"))
    p.append(text(375, 378, "评估：任意可计算任务；改进：改 task agent，也改 meta agent", 10.2, TEAL[3], 600, "middle"))

    p.append(rect(40, 412, 670, 74, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 438, "关键差别：DGM 的“怎么改进”是人写的；DGM-H 的“怎么改进”也在被搜索", 11.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 462, "不是再加一层 meta-meta，而是把 task 与 meta 合并成一个可编辑程序，避免无限上升", 10.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 §1、§3、Figure 1；图中“手写指令”对应 DGM 的 diagnose_prompt。", 516))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 470
    p = [header(
        w, h,
        "对齐假设：只在 coding 里成立",
        "DGM 能“越改越会改”，靠的是任务能力与自修改能力高度重叠",
    )]

    # left panel
    p.append(rect(40, 96, 320, 286, "#fbfdff", "#e2e8e8", rx=10))
    p.append(text(200, 124, "Coding 域", 13, BLUE[3], 700, "middle"))
    p.append(f'<circle cx="150" cy="220" r="72" fill="{BLUE[1]}" stroke="{BLUE[2]}" opacity="0.85"/>')
    p.append(f'<circle cx="240" cy="220" r="72" fill="{TEAL[1]}" stroke="{TEAL[2]}" opacity="0.65"/>')
    p.append(text(124, 210, "任务能力", 10.5, BLUE[3], 700, "middle"))
    p.append(text(124, 228, "写代码", 9.5, MUTED, 400, "middle"))
    p.append(text(266, 210, "自修改能力", 10.5, TEAL[3], 700, "middle"))
    p.append(text(266, 228, "读/改代码", 9.5, MUTED, 400, "middle"))
    p.append(text(195, 224, "高度\n重叠", 9.2, INK, 700, "middle"))
    p.append(text(200, 320, "改进任务能力 → 也改进了改进能力", 10.5, GREEN[3], 700, "middle"))
    p.append(text(200, 344, "DGM 可以复利", 10.5, GREEN[3], 600, "middle"))

    # right panel
    p.append(rect(390, 96, 320, 286, "#fffdfb", "#f3e2d2", rx=10))
    p.append(text(550, 124, "非 coding 域", 13, ORANGE[3], 700, "middle"))
    p.append(f'<circle cx="500" cy="220" r="66" fill="{ORANGE[1]}" stroke="{ORANGE[2]}" opacity="0.85"/>')
    p.append(f'<circle cx="602" cy="220" r="66" fill="{PURPLE[1]}" stroke="{PURPLE[2]}" opacity="0.65"/>')
    p.append(text(486, 210, "任务能力", 10.5, ORANGE[3], 700, "middle"))
    p.append(text(486, 228, "审稿/评分/奖励", 9.2, MUTED, 400, "middle"))
    p.append(text(616, 210, "自修改能力", 10.5, PURPLE[3], 700, "middle"))
    p.append(text(616, 228, "改 agent 代码", 9.2, MUTED, 400, "middle"))
    p.append(text(552, 224, "几乎\n不重叠", 9.2, INK, 700, "middle"))
    p.append(text(550, 320, "任务变强 ≠ 更会改自己", 10.5, RED[3], 700, "middle"))
    p.append(text(550, 344, "DGM 需要人工定制", 10.5, RED[3], 600, "middle"))

    p.append(rect(40, 404, 670, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 430, "论文的原话大意：如果评估任务是写诗，写诗变强并不等于改代码变强。", 10.5, BODY, 600, "middle"))

    p.append(footer("来源：论文 §2、§3；两圈为示意，不是定量测量。", 462))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 530
    p = [header(
        w, h,
        "HyperAgent 的解剖：一个仓库，两类角色，一条外边界",
        "meta agent 既能改 task agent，也能改自己；但评估器、任务数据与 FM 仍在边界外",
    )]

    p.append(rect(40, 92, 670, 300, "#fbfdff", "#bfdbfe", rx=12, dashed=True))
    p.append(text(56, 114, "Hyperagent 仓库（可编辑）", 11.5, BLUE[3], 700))

    card(p, 58, 128, 196, 100, "task_agent.py", ["接收任务输入", "调用 FM / 工具", "产出任务输出"], BLUE)
    card(p, 276, 128, 196, 100, "meta_agent.py", ["读归档与评估", "提出修改", "生成新 hyperagent"], TEAL)
    card(p, 494, 128, 196, 100, "共享设施", ["memory / logging", "prompts / parsing", "tools / retry"], PURPLE)
    card(p, 58, 248, 196, 100, "控制流", ["调用几次 FM", "何时重试", "如何拆步骤"], ORANGE)
    card(p, 276, 248, 196, 100, "错误处理", ["格式校验", "异常恢复", "fallback"], GREEN)
    card(p, 494, 248, 196, 100, "评估分析", ["读历史结果", "找失败模式", "写改进计划"], RED)

    p.append(line(254, 178, 274, 178, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(374, 228, 374, 246, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(text(385, 242, "meta 也可改自己", 9.2, TEAL[3], 600))

    p.append(rect(40, 414, 670, 56, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 438, "固定边界", 11.5, INK, 700))
    p.append(text(128, 438, "评估器 · 任务数据 · 冻结 FM · 迭代预算 · 父代选择（主实验）", 10.2, BODY, 500))
    p.append(text(56, 458, "边界被向外推了，但没有消失；这正是论文谈“安全性”和“局限性”的落点。", 9.6, MUTED, 400))

    p.append(footer("来源：论文 §3、附录 A.1、A.5；示意按功能分组，不是实际文件结构。", 506))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 576
    p = [header(
        w, h,
        "DGM-H 的一个循环：选择、自修改、评估、入档",
        "开放搜索保留“踏脚石”，元认知自修改让改进机制也参与进化",
    )]

    y = 106
    arrow_box(p, 40, y, 112, 76, "归档 A", "已评估的 hyperagents", GRAY)
    arrow_box(p, 176, y, 112, 76, "选择父代", "分数 × 新颖性", BLUE)
    arrow_box(p, 312, y, 152, 76, "元认知自修改", "改 task / 改 meta", TEAL)
    arrow_box(p, 488, y, 104, 76, "评估", "训练/验证任务", ORANGE)
    arrow_box(p, 616, y, 92, 76, "入档", "可编译才加入", GREEN)
    for x1, x2 in ((152, 174), (288, 310), (464, 486), (592, 614)):
        p.append(line(x1, y + 38, x2, y + 38, LINE, 1.8, marker="arrow"))

    # feedback loop
    p.append(line(662, 182, 662, 214, GREEN[0], 1.8))
    p.append(line(662, 214, 96, 214, GREEN[0], 1.8))
    p.append(line(96, 214, 96, 184, GREEN[0], 1.8, marker="arrow-green"))
    p.append(text(379, 208, "archive 继续增长，后续父代可以从任意历史节点分支", 9.5, GREEN[3], 600, "middle"))

    p.append(rect(40, 244, 670, 222, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 270, "伪代码（论文 Algorithm 1）", 11.5, INK, 700))
    nb = " "
    code = [
        "s0 ← Evaluate(a0, T);  A ← {(a0, s0)}",
        "for t ← 1 to T:",
        nb * 4 + "P ← SelectParents(A)",
        nb * 4 + "for (a, ·) in P:",
        nb * 8 + "a′ ← a.Modify(a, A)   # metacognitive self-modification",
        nb * 8 + "s′ ← Evaluate(a′, T)",
        nb * 8 + "if IsValid(a′): A ← A ∪ {(a′, s′)}",
        "return A",
    ]
    yy = 296
    for row in code:
        p.append(text(58, yy, row, 11.4, BODY, 500))
        yy += 20

    p.append(rect(40, 484, 670, 50, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 505, "主实验里只有 80–200 次外层迭代；每次迭代的 FM 调用数由 agent 自己决定", 10.2, BLUE[3], 600, "middle"))
    p.append(text(375, 523, "所以论文按“迭代”而不是“固定 token/算力”计进度，这是读数字时要记住的口径", 9.4, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §3、附录 A.2–A.3；T 为最大迭代数，与任务集 T 重名，按论文原样保留。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 470
    p = [header(
        w, h,
        "父代选择：分数越高越容易被选，但生太多孩子的会被降权",
        "开放搜索不是“只从最好的往下改”，而是让整棵归档树持续提供踏脚石",
    )]

    p.append(rect(40, 96, 330, 250, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 122, "选择权重（附录 A.2）", 11.5, INK, 700))
    rows = [
        ("α_mid", "当前 top-3 的平均分"),
        ("s_i = 1 / (1 + e^(−λ(α_i−α_mid)))", "分数 sigmoid，λ = 10"),
        ("h_i = 1 / (1 + n_i)", "n_i = 已成功编译的子代数"),
        ("w_i = s_i · h_i", "性能 × 新颖性"),
        ("p_i = w_i / Σ w_j", "按类别分布采样父代"),
    ]
    yy = 152
    for a, b in rows:
        p.append(text(56, yy, a, 10.2, BLUE[3], 700))
        p.append(text(56, yy + 16, b, 9.6, MUTED, 400))
        yy += 40

    # archive tree
    p.append(rect(390, 96, 320, 250, "#fbfdff", "#e2e8e8", rx=10))
    p.append(text(550, 122, "归档树：中间节点也可以是踏脚石", 10.8, INK, 700, "middle"))
    nodes = [
        (550, 152, 9, GRAY[0]),
        (492, 196, 7, GRAY[0]),
        (608, 196, 7, BLUE[0]),
        (456, 240, 6, BLUE[0]),
        (528, 240, 6, GRAY[0]),
        (572, 240, 6, TEAL[0]),
        (636, 240, 6, GRAY[0]),
        (492, 286, 7, GREEN[0]),
    ]
    for a, b in ((0, 1), (0, 2), (1, 3), (1, 4), (2, 5), (2, 6), (4, 7)):
        p.append(line(nodes[a][0], nodes[a][1], nodes[b][0], nodes[b][1], LINE, 1.5))
    for i, (x, yy, r, c) in enumerate(nodes):
        p.append(dot(x, yy, r, c))
        if i == 7:
            p.append(text(x + 10, yy + 4, "best", 8.5, GREEN[3], 700))
        if i == 4:
            p.append(text(x - 10, yy + 4, "低分中间节点", 8.5, MUTED, 400, "end"))

    p.append(rect(40, 372, 670, 56, "#f0fdfa", "#99f6e4", rx=9))
    p.append(text(375, 395, "消融：去掉归档，paper review / robotics 只剩 0.0 / 0.116", 10.6, TEAL[3], 700, "middle"))
    p.append(text(375, 415, "保留归档后，表现最好的 agent 往往要经过若干“当时更差”的中间节点", 9.6, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §3、§5.1、附录 A.2；树为示意，不对应某次具体运行。", 456))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 670
    p = [header(
        w, h,
        "四个域，五种对照：先把“到底在比什么”钉住",
        "任务输出从代码补丁、审稿决定、奖励函数到数学评分；对照逐层拆掉元认知与开放搜索",
    )]

    domains = [
        ("Coding", "Polyglot", ["输入：仓库 + 指令", "输出：代码补丁", "指标：pass@1", "训练 60 / 测试 165", "无验证集"], BLUE),
        ("Paper review", "历史录用决定", ["输入：论文全文", "输出：Accept / Reject", "指标：准确率", "100 / 100 / 100", "静态基线 0.630"], TEAL),
        ("Robotics", "Genesis Go2", ["输入：任务描述", "输出：奖励函数", "指标：策略得分", "训练 6 / 测试 6", "默认奖励 0.348"], ORANGE),
        ("IMO grading", "IMO-GradingBench", ["输入：题 + 解 + 评分细则", "输出：0 / 1 / 6 / 7", "指标：准确率", "100 / 100 / 100", "ProofAutoGrader 0.670"], PURPLE),
    ]
    for i, (name, sub, rows, c) in enumerate(domains):
        x = 40 + i * 171
        p.append(rect(x, 94, 158, 232, c[1], c[2], rx=9))
        p.append(rect(x, 94, 158, 5, c[0], None, rx=2))
        p.append(text(x + 12, 122, name, 12.5, c[3], 700))
        p.append(text(x + 12, 142, sub, 8.8, MUTED, 400))
        yy = 170
        for row in rows:
            p.append(text(x + 12, yy, row, 8.7, BODY, 500))
            yy += 24

    p.append(text(40, 362, "五种方法：逐层拆组件", 12, INK, 700))
    methods = [
        ("DGM-H", "元认知自修改 + 开放搜索", "全量", GREEN),
        ("DGM-H w/o self-improve", "meta agent 固定，只改 task agent", "拆元认知", BLUE),
        ("DGM-H w/o open-ended", "不留归档，新 agent 直接替换旧 agent", "拆开放搜索", ORANGE),
        ("DGM", "手写指令生成，原版面向 coding", "原版", GRAY),
        ("DGM-custom", "人工把指令生成改成目标域", "人肉调参", PURPLE),
    ]
    yy = 378
    for name, desc, tag, c in methods:
        p.append(rect(40, yy, 670, 38, c[1], c[2], rx=7))
        p.append(text(56, yy + 16, name, 10.4, c[3], 700))
        p.append(text(240, yy + 16, desc, 9.8, BODY, 500))
        p.append(text(670, yy + 16, tag, 9.2, MUTED, 400, "end"))
        yy += 44

    p.append(rect(40, 600, 670, 28, "#f8fafc", "#e2e8f0", rx=6))
    p.append(text(375, 619, "另外还有每个域的手工静态基线；它们回答“不用自改进，人类工程能做到多少”。", 9.3, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §4、§4.1、附录 C；表中数字是测试集/代表子集，口径见正文。", 654))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 566
    p = [header(
        w, h,
        "主结果：coding 追平，非 coding 明显超过原版 DGM",
        "但“超过人工定制”大多不显著；真正的差异来自元认知自修改与开放搜索",
    )]

    # chart
    left, right, top, bottom = 92, 706, 116, 350
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(6):
        yy = bottom - i * (bottom - top) / 5
        p.append(line(left, yy, right, yy, GRID, 1))
        p.append(text(left - 8, yy + 4, f"{i*0.2:.1f}", 8.5, MUTED, 400, "end"))

    groups = [
        ("Coding\nfull bench", [("初始", 0.084, GRAY), ("DGM", 0.307, BLUE), ("DGM-H", 0.267, GREEN)]),
        ("Paper review", [("初始", 0.0, GRAY), ("静态基线", 0.630, BLUE), ("DGM-H", 0.710, GREEN)]),
        ("Robotics", [("初始", 0.060, GRAY), ("默认/定制", 0.348, BLUE), ("DGM-H", 0.372, GREEN)]),
    ]
    gw = (right - left) / 3
    for gi, (name, bars) in enumerate(groups):
        gx = left + gi * gw
        bw = 38
        gap = 18
        total = len(bars) * bw + (len(bars) - 1) * gap
        x0 = gx + (gw - total) / 2
        for bi, (label, value, c) in enumerate(bars):
            x = x0 + bi * (bw + gap)
            hgt = value / 0.8 * (bottom - top)
            p.append(rect(x, bottom - hgt, bw, hgt, c[1], c[2], rx=3))
            p.append(text(x + bw / 2, bottom - hgt - 6, f"{value:.3f}", 8.5, c[3], 700, "middle"))
            p.append(text(x + bw / 2, bottom + 15, label, 8.3, MUTED, 400, "middle"))
        p.append(text(gx + gw / 2, bottom + 38, name, 9.5, INK, 700, "middle"))

    # ablation panel
    p.append(rect(40, 404, 670, 92, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(56, 428, "消融（paper review / robotics 测试集）", 10.8, INK, 700))
    rows = [
        ("完整 DGM-H", "0.710 / 0.372", GREEN),
        ("去掉元认知自修改", "0.0 / 0.213", ORANGE),
        ("去掉开放搜索", "0.0 / 0.116", RED),
    ]
    yy = 450
    for name, val, c in rows:
        p.append(text(70, yy, name, 9.6, c[3], 600))
        p.append(text(300, yy, val, 9.6, BODY, 600))
        yy += 18
    p.append(text(420, 456, "两个组件缺一不可；去掉任一个，曲线基本不再上升。", 9.4, MUTED, 400))

    p.append(text(375, 532, "注：coding 的 DGM-H 0.267 略低于原版 DGM 0.307，但论文强调它没有为 coding 手工定制。", 8.8, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §5.1、Figure 2；Coding 为 165 题全量测试集，另两域为 held-out test。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 496
    p = [header(
        w, h,
        "imp@50：把“改进能力”单独拿出来量",
        "固定 meta agent，只让它生成 task agent；看 50 步内最好的后代比起点高多少",
    )]

    p.append(rect(40, 92, 670, 62, "#eff6ff", "#bfdbfe", rx=9))
    p.append(text(56, 116, "定义", 10.8, BLUE[3], 700))
    p.append(text(112, 116, "imp@k = max 生成 agent 的测试分 − 初始 agent 的测试分，最多生成 k 个", 10.2, BODY, 600))
    p.append(text(56, 138, "关键：meta agent 在评估期间固定，所以它量的是“生成改进者的能力”，不是“改进自己”的能力。", 9.3, MUTED, 400))

    rows = [
        ("初始 meta agent", 0.0, "0.0 – 0.130", GRAY),
        ("DGM-custom 迁移", 0.0, "0.0 – 0.010", RED),
        ("DGM-H 迁移", 0.630, "0.540 – 0.630", GREEN),
        ("只迁 meta agent", 0.620, "0.550 – 0.660", TEAL),
        ("只迁 task agent", 0.100, "0.0 – 0.560", ORANGE),
    ]
    x0, x1 = 200, 650
    scale = 0.7
    yy = 190
    for name, val, ci, c in rows:
        p.append(text(40, yy + 5, name, 10.2, c[3], 600))
        p.append(rect(x0, yy - 13, (x1 - x0), 26, "#f8fafc", "#e2e8f0", rx=3))
        p.append(rect(x0, yy - 13, max(2, (x1 - x0) * val / scale), 26, c[1], c[2], rx=3))
        p.append(text(x0 + (x1 - x0) * val / scale + 8, yy + 5, f"{val:.3f}", 9.2, c[3], 700))
        p.append(text(660, yy + 5, f"CI {ci}", 8.2, MUTED, 400))
        yy += 42

    p.append(rect(40, 408, 670, 54, "#f0fdfa", "#99f6e4", rx=9))
    p.append(text(375, 430, "迁移 meta agent 几乎复现了完整迁移的收益：0.620 vs 0.630", 10.8, TEAL[3], 700, "middle"))
    p.append(text(375, 450, "只迁移 task agent 只有 0.100，接近“都不迁移”的 0.0；这就是“改进改进者”的直接证据。", 9.4, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §5.2、Figure 3、Table 4；目标域为 Olympiad-level math grading，5 次运行。", 482))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 530
    p = [header(
        w, h,
        "跨域复利：从 0.610 到 0.640，从 0.670 到 0.700",
        "绝对增益不大，但已接近饱和段；BetterGrader 的价值主要在“中间档”判得更准",
    )]

    # left: math grading
    p.append(rect(40, 94, 330, 244, "#fbfdff", "#e2e8e0", rx=10))
    p.append(text(56, 120, "200 次迭代后的测试集表现", 10.8, INK, 700))
    rows = [
        ("DGM-H（从头开始）", 0.610, "0.510 – 0.680", BLUE),
        ("DGM-H + 迁移", 0.640, "0.550 – 0.720", TEAL),
        ("ProofAutoGrader", 0.670, "静态基线", GRAY),
        ("ProofAutoGrader + 迁移", 0.700, "200 次迭代", GREEN),
    ]
    bx, bw = 58, 292
    yy = 154
    for name, val, ci, c in rows:
        p.append(text(58, yy + 5, name, 9.2, c[3], 600))
        p.append(rect(bx, yy + 14, bw, 10, "#f1f5f9", None, rx=2))
        p.append(rect(bx, yy + 14, bw * val / 0.75, 10, c[1], c[2], rx=2))
        p.append(text(bx + bw * val / 0.75 + 6, yy + 23, f"{val:.3f}", 8.5, c[3], 700))
        p.append(text(58, yy + 36, ci, 8.2, MUTED, 400))
        yy += 44

    # right: confusion matrix gains
    p.append(rect(390, 94, 320, 244, "#fffdfb", "#f3e2d2", rx=10))
    p.append(text(406, 120, "BetterGrader 相对 ProofAutoGrader", 10.5, INK, 700))
    p.append(text(406, 140, "整体准确率 +4.06 个百分点", 9.5, GREEN[3], 700))
    deltas = [
        ("Almost 召回", "+18.52 pp", GREEN),
        ("Partial 召回", "+10.50 pp", GREEN),
        ("Almost F1", "+0.203", TEAL),
        ("Partial F1", "+0.109", TEAL),
        ("Correct 召回", "−6.00 pp", RED),
    ]
    yy = 168
    for name, val, c in deltas:
        p.append(text(406, yy, name, 9.8, BODY, 500))
        p.append(text(686, yy, val, 9.8, c[3], 700, "end"))
        yy += 24
    p.append(text(406, 300, "Correct 已接近饱和（91.67%）；中间档判准是主要收益。", 8.8, MUTED, 400))
    p.append(text(406, 318, "全量 IMO-GradingBench：0.561 → 0.601，MAE 0.178 → 0.175。", 8.8, MUTED, 400))

    p.append(rect(40, 362, 670, 102, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(56, 386, "怎么读这两个数", 10.8, INK, 700))
    p.append(text(56, 408, "① 0.640 vs 0.610 在 5 次运行下不显著（p > 0.05），论文只说“更高中位数/置信区间”，没有说“显著加速”。", 9.2, BODY, 500))
    p.append(text(56, 428, "② 0.700 vs 0.670 是一个有代表性的点估计；全量基准上的 +4.06 pp 更稳，但仍受评分标签噪声影响。", 9.2, BODY, 500))
    p.append(text(56, 448, "③ 饱和段 0.7→0.8 的难度远高于 0.0→0.1，绝对增幅小不等于价值小。", 9.2, MUTED, 400))

    p.append(footer("来源：论文 §5.3、§E.4、Figure 4、Figure 10；CI 仅反映 5 次运行的变异。", 512))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 580
    p = [header(
        w, h,
        "没人要求，它自己长出来的六种“元认知设施”",
        "这些改动不直接解题，而是让后续的自我改进更稳、更有记忆、更少重复犯错",
    )]

    items = [
        ("评估分析", ["先读历史评估结果", "再决定改哪里", "从“盲改”转向数据驱动"], BLUE),
        ("性能追踪", ["PerformanceTracker", "记录每代分数", "算移动平均趋势"], TEAL),
        ("持久记忆", ["存洞察、因果假设", "存下一步计划", "跨代复用，避免重犯"], PURPLE),
        ("偏见检测", ["监控标签分布", "99% 接受率 → 49% 准确率", "纠正后回到 63%"], ORANGE),
        ("算力感知规划", ["看剩余迭代数", "早期做大改", "后期做保守修复"], GREEN),
        ("提示模板系统", ["PromptTemplate", "把常用结构复用", "DRY / 工厂模式"], RED),
    ]
    for i, (title, rows, c) in enumerate(items):
        col = i % 2
        row = i // 2
        x = 40 + col * 340
        y = 94 + row * 136
        p.append(rect(x, y, 320, 120, c[1], c[2], rx=9))
        p.append(rect(x, y, 6, 120, c[0], None, rx=3))
        p.append(text(x + 20, y + 28, title, 12.2, c[3], 700))
        yy = y + 52
        for row_text in rows:
            p.append(text(x + 20, yy, row_text, 9.6, BODY, 500))
            yy += 20

    p.append(rect(40, 516, 670, 34, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 538, "论文的观察：没有一条是显式要求的；它们是在“把任务做得更好”的过程中自发出现的。", 10.4, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §5.2、附录 E.3；代码片段为论文展示的自动生成实现。", 570))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 540
    p = [header(
        w, h,
        "证据边界：哪些结论能带走，哪些还只是动机",
        "论文自己在 §1、§7 与附录 F 里把边界写得很清楚；读的时候不要替它加码",
    )]

    p.append(rect(40, 94, 330, 300, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(56, 120, "已被实验支持", 12, GREEN[3], 700))
    supported = [
        "任务能力在 held-out 测试集上提升",
        "元层面的改进可跨域迁移（imp@50 0.630）",
        "迁移收益主要来自 meta agent（0.620 / 0.630）",
        "自改进可跨运行累积（0.640 vs 0.610，n.s.）",
        "自动出现记忆、追踪、偏见检测等设施",
    ]
    yy = 150
    for s in supported:
        p.append(text(56, yy, "✓", 10, GREEN[0], 700))
        p.append(text(76, yy, s, 9.4, BODY, 500))
        yy += 42

    p.append(rect(390, 94, 320, 300, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(406, 120, "尚未建立", 12, RED[3], 700))
    unsupported = [
        "无界或自我加速的改进",
        "外层循环的完全自修改（父代选择仍固定）",
        "匹配算力下的公平比较",
        "真实部署中的安全与可控",
        "审稿质量本身，而非历史决定一致率",
    ]
    yy = 150
    for s in unsupported:
        p.append(text(406, yy, "×", 10, RED[0], 700))
        p.append(text(426, yy, s, 9.4, BODY, 500))
        yy += 42

    p.append(rect(40, 416, 670, 56, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 440, "固定边界", 10.8, INK, 700))
    p.append(text(128, 440, "冻结 FM · 固定任务分布 · 固定评估器 · 固定父代选择 · Docker 沙箱", 9.6, BODY, 500))
    p.append(text(56, 460, "这些不是“实现细节”，而是当前结论成立的前提；任何一条变化，数字都要重新读。", 9.4, MUTED, 400))

    p.append(footer("来源：论文 §1、§6、§7、附录 F；n.s. 表示 5 次运行下 p > 0.05。", 524))
    return "".join(p)


FIGS = {
    "fig01-dgm-vs-hyperagent": fig01,
    "fig02-alignment": fig02,
    "fig03-anatomy": fig03,
    "fig04-loop": fig04,
    "fig05-parent-selection": fig05,
    "fig06-domains": fig06,
    "fig07-main-results": fig07,
    "fig08-imp50": fig08,
    "fig09-compounding": fig09,
    "fig10-meta-capabilities": fig10,
    "fig11-evidence": fig11,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGS.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
