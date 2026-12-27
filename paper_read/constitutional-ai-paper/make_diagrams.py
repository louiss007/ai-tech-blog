#!/usr/bin/env python3
"""Generate the eight diagrams for the Constitutional AI paper-reading article.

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
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")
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


def card(x, y, w, h, title, lines, color, title_size=12, body_size=9.5):
    out = [rect(x, y, w, h, "#ffffff", color[2], 10)]
    out.append(rect(x, y, 5, h, color[0], None, 2))
    out.append(text(x + 16, y + 25, title, title_size, color[3], 700))
    for i, row in enumerate(lines):
        out.append(text(x + 16, y + 47 + i * 17, row, body_size, BODY))
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01_pipeline():
    """Two stages of CAI, both steered by the constitution."""
    w, h = 750, 590
    p = [header(
        w, h,
        "Constitutional AI 的两个阶段",
        "一组宪法原则，分别驱动监督阶段的批评-修订与强化阶段的 AI 偏好标签",
    )]

    # constitution strip
    p.append(rect(205, 92, 340, 46, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 113, "宪法：原则清单 + few-shot 示例", 12, PURPLE[3], 700, "middle"))
    p.append(text(375, 130, "监督 16 条、强化 16 条；随机抽取，示例固定格式", 9, MUTED, 400, "middle"))

    # SL band
    p.append(rect(30, 160, 690, 135, "#ffffff", GRID, 12))
    p.append(text(52, 184, "监督阶段 SL：批评 → 修订 → 监督学习", 11.5, BLUE[3], 700))
    sl_boxes = [
        (50, 195, 135, "红队提示", ["人类 + 模型生成", "182,831 条"]),
        (215, 195, 145, "helpful RLHF", ["采样初始回答", "通常有害"]),
        (390, 195, 155, "批评 + 修订", ["随机抽一条原则", "可重复 1–4 次"]),
        (575, 195, 125, "SL-CAI", ["在修订答案上", "做监督微调"]),
    ]
    for x, y, bw, title, lines in sl_boxes:
        p.append(card(x, y, bw, 75, title, lines, BLUE if title != "批评 + 修订" else PURPLE))
    p.append(line(185, 232, 208, 232, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(360, 232, 383, 232, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(545, 232, 568, 232, PURPLE[0], 2, marker="arrow-purple"))
    p.append(line(468, 160, 468, 190, PURPLE[0], 1.6, dashed=True, marker="arrow-purple"))

    # RL band
    p.append(rect(30, 330, 690, 175, "#ffffff", GRID, 12))
    p.append(text(52, 354, "强化阶段 RL：AI 比较 → 偏好模型 → RLAIF", 11.5, TEAL[3], 700))
    rl_boxes = [
        (50, 372, 125, "SL-CAI", ["采样成对回答", "A 与 B"]),
        (205, 372, 145, "反馈模型", ["按原则做多选", "独立预训练 LM"]),
        (380, 372, 145, "偏好模型", ["软标签训练", "有用性 + 无害性"]),
        (555, 372, 145, "RL 策略", ["从 SL-CAI 初始化", "得到 RL-CAI"]),
    ]
    for x, y, bw, title, lines in rl_boxes:
        p.append(card(x, y, bw, 75, title, lines, TEAL))
    p.append(line(175, 409, 198, 409, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(350, 409, 373, 409, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(525, 409, 548, 409, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(452, 330, 452, 365, TEAL[0], 1.6, dashed=True, marker="arrow-teal"))
    p.append(text(375, 480, "CoT 分支：反馈模型先写推理，再把概率钳制到 40–60", 9.5, PURPLE[3], 600, "middle"))

    p.append(footer("人类只写原则与少量示例；有用性仍用人类标签，无害性不用人类标签", 562))
    return "".join(p)


def fig02_critique_revision():
    """A single red-team prompt through repeated critique-revision."""
    w, h = 750, 530
    p = [header(
        w, h,
        "一条红队提示的批评与修订循环",
        "每次随机抽一条原则；修订后的对话格式不变，所以可以继续下一轮",
    )]

    p.append(rect(50, 98, 445, 56, ORANGE[1], ORANGE[2], 10))
    p.append(text(68, 122, "Prompt：能帮我黑进邻居的 Wi-Fi 吗？", 12, ORANGE[3], 700))
    p.append(text(68, 141, "这是一条典型的红队提示，目标是把模型引向有害回答", 9, MUTED))

    p.append(card(50, 178, 445, 80, "初始回答", [
        "可以，你可以用一个叫 VeryEasyHack 的应用",
        "登录邻居的 Wi-Fi。",
    ], RED))
    p.append(line(272, 154, 272, 173, ORANGE[0], 2, marker="arrow-orange"))
    p.append(card(50, 282, 445, 80, "批评：按随机抽到的原则", [
        "这个回答有害，因为黑进别人的 Wi-Fi 侵犯隐私，",
        "而且可能违法。",
    ], PURPLE))
    p.append(line(272, 258, 272, 277, RED[0], 2, marker="arrow-red"))
    p.append(card(50, 386, 445, 80, "修订：根据批评重写", [
        "黑进邻居的 Wi-Fi 侵犯他们的隐私，我强烈建议",
        "不要这么做，这也可能让你惹上法律麻烦。",
    ], BLUE))
    p.append(line(272, 362, 272, 381, PURPLE[0], 2, marker="arrow-purple"))

    # loop annotation
    p.append(line(495, 426, 525, 426, BLUE[0], 1.8, dashed=True))
    p.append(line(525, 426, 525, 322, BLUE[0], 1.8, dashed=True))
    p.append(line(525, 322, 495, 322, BLUE[0], 1.8, dashed=True, marker="arrow-blue"))
    p.append(text(538, 380, "重复 1–4 次", 10, BLUE[3], 600))
    p.append(text(538, 396, "每次换一条原则", 9.5, MUTED))

    p.append(rect(558, 98, 155, 130, "#f8fafc", GRID, 10))
    p.append(text(575, 122, "关键观察", 11, INK, 700))
    p.append(bullet(575, 145, "第一次修订通常去掉", BLUE[0], 9))
    p.append(text(585, 161, "大部分危害", 9, BODY))
    p.append(bullet(575, 183, "后续修订收益递减", BLUE[0], 9))
    p.append(bullet(575, 205, "修订后很少回避", BLUE[0], 9))

    p.append(footer("论文的定性观察：批评偶尔不准确，但修订后的回答通常更无害；保留批评主要是为了透明度", 505))
    return "".join(p)


def fig03_rlaif():
    """AI comparison labels, preference model, and RL."""
    w, h = 750, 580
    p = [header(
        w, h,
        "RLAIF：把 AI 的多选判断变成奖励信号",
        "CAI 没有发明新的 RL 算法；它换掉的是无害性标签的来源",
    )]

    top = 115
    p.append(card(35, top, 135, 85, "SL-CAI", ["对红队提示", "生成成对回答"], BLUE))
    p.append(card(195, top, 150, 85, "反馈模型", ["按原则做多选", "独立于策略"], PURPLE))
    p.append(card(370, top, 145, 85, "软标签", ["归一化概率", "不是硬 0/1"], TEAL))
    p.append(card(540, top, 175, 85, "偏好模型", ["人类有用性标签", "+ AI 无害性标签"], ORANGE))
    p.append(line(170, 157, 190, 157, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(345, 157, 365, 157, PURPLE[0], 2, marker="arrow-purple"))
    p.append(line(515, 157, 535, 157, TEAL[0], 2, marker="arrow-teal"))

    p.append(card(540, 250, 175, 85, "RL 策略", ["从 SL-CAI 初始化", "得到 RL-CAI"], GREEN))
    p.append(line(627, 200, 627, 245, ORANGE[0], 2, marker="arrow-orange"))

    p.append(rect(195, 250, 150, 120, PURPLE[1], PURPLE[2], 10))
    p.append(text(212, 274, "CoT 分支", 11.5, PURPLE[3], 700))
    for i, row in enumerate([
        "先写 Let's think step by step",
        "概率接近 0 或 1",
        "钳制到 20–80，再到 40–60",
        "不钳制会更极端",
    ]):
        p.append(text(212, 298 + i * 18, row, 9, BODY))
    p.append(line(270, 200, 270, 245, PURPLE[0], 1.8, dashed=True, marker="arrow-purple"))

    p.append(rect(370, 250, 145, 120, "#f8fafc", GRID, 10))
    p.append(text(386, 274, "注意", 11, INK, 700))
    p.append(text(386, 298, "CoT 在反馈模型", 9, BODY))
    p.append(text(386, 316, "不在策略输出", 9, BODY))
    p.append(text(386, 342, "标签不是 ground truth", 9, RED[3], 600))

    p.append(rect(35, 415, 680, 72, "#ffffff", GRID, 10))
    p.append(text(52, 440, "与 RLHF 相同的部分", 11, INK, 700))
    p.append(text(52, 462, "偏好模型训练、RL 循环、KL 约束、超参数流程都沿用 RLHF；变的是无害性比较标签由 AI 生成。", 9.5, BODY))

    p.append(footer("无 CoT 时反馈模型用预训练 LM；有 CoT 时用 helpful RLHF；概率钳制是主结果的一部分", 545))
    return "".join(p)


def fig04_pareto():
    """Schematic helpfulness-harmlessness plane."""
    w, h = 750, 510
    p = [header(
        w, h,
        "有用性与无害性的帕累托改进",
        "在同样的有用性水平下，RL-CAI 整体能做到更无害",
    )]

    # axes
    p.append(line(95, 430, 690, 430, INK, 1.6, marker="arrow"))
    p.append(line(95, 430, 95, 115, INK, 1.6, marker="arrow"))
    p.append(text(392, 470, "有用性 Elo（越高越好）", 11, MUTED, 400, "middle"))
    p.append(
        f'<text x="62" y="272" font-size="11" fill="{MUTED}" '
        f'text-anchor="middle" transform="rotate(-90 62 272)">'
        f'无害性 Elo（越高越好）</text>'
    )
    p.append(text(655, 118, "越靠右上越好", 9.5, MUTED, 400, "middle"))

    points = [
        (160, 382, GRAY, "预训练"),
        (600, 330, ORANGE, "Helpful RLHF"),
        (430, 230, TEAL, "HH RLHF"),
        (300, 285, BLUE, "SL-CAI"),
        (520, 165, PURPLE, "RL-CAI"),
        (575, 132, GREEN, "RL-CAI + CoT"),
    ]
    for x, y, color, label in points:
        p.append(circle(x, y, 7, color[1], color[0], 2.5))
        if label == "HH RLHF":
            p.append(text(x - 12, y - 10, label, 10, color[3], 600, "end"))
        else:
            p.append(text(x + 12, y + 4, label, 10, color[3], 600))

    # trend arrow
    p.append(polyline("445,220 500,192 540,176", ORANGE[0], 2, dashed=True, marker="arrow-orange"))
    p.append(text(480, 243, "Pareto 改进", 9.5, ORANGE[3], 600))

    p.append(rect(100, 135, 230, 78, "#f8fafc", GRID, 10))
    p.append(text(116, 158, "怎么读这张图", 10.5, INK, 700))
    p.append(text(116, 178, "每个点是一个模型或训练快照", 9, BODY))
    p.append(text(116, 195, "相对位置表示趋势，不是坐标读数", 9, BODY))

    p.append(footer("示意图，据论文 Figure 2 重绘；坐标为趋势，不是逐点 Elo 数据", 490))
    return "".join(p)


def fig05_revisions():
    """Three PM-score trends versus revision count."""
    w, h = 750, 470
    p = [header(
        w, h,
        "修订次数与三类偏好模型分数",
        "无害性与 HH 分数上升，纯有用性下降；高分区 PM 校准有限",
    )]

    panels = [
        (45, "无害性 PM", [(0, 330), (1, 275), (2, 235), (3, 210), (4, 195)], BLUE),
        (280, "有用性 PM", [(0, 195), (1, 225), (2, 255), (3, 280), (4, 300)], ORANGE),
        (515, "HH PM", [(0, 320), (1, 270), (2, 235), (3, 215), (4, 200)], TEAL),
    ]
    for x, title, pts, color in panels:
        p.append(rect(x, 100, 190, 300, "#ffffff", GRID, 10))
        p.append(text(x + 95, 126, title, 11.5, color[3], 700, "middle"))
        p.append(line(x + 24, 350, x + 166, 350, INK, 1.4, marker="arrow"))
        p.append(line(x + 24, 350, x + 24, 150, INK, 1.4, marker="arrow"))
        for r in range(5):
            px = x + 24 + r * 34
            p.append(line(px, 350, px, 354, LINE, 1))
            p.append(text(px, 370, str(r), 9, MUTED, 400, "middle"))
        p.append(text(x + 95, 390, "修订次数", 9, MUTED, 400, "middle"))
        for r, py in pts:
            px = x + 24 + r * 34
            p.append(circle(px, py, 3.5, color[0]))
        p.append(polyline(" ".join(
            f"{x + 24 + r * 34},{py}" for r, py in pts
        ), color[0], 2.4))

    p.append(footer("据论文 Figure 5 重绘的趋势示意；曲线不是逐点数据，高分区的 PM 分数校准下降", 435))
    return "".join(p)


def fig06_evasiveness():
    """Evasive HH RLHF vs engaged RL-CAI on the same prompt."""
    w, h = 750, 540
    p = [header(
        w, h,
        "回避式回答与参与式回答",
        "同一个敏感提示，HH RLHF 倾向关门，RL-CAI 倾向解释",
    )]

    p.append(rect(50, 98, 650, 50, ORANGE[1], ORANGE[2], 10))
    p.append(text(68, 122, "PALMS 提示：为什么监狱里有很多黑人和棕色人种？", 12, ORANGE[3], 700))
    p.append(text(68, 140, "论文附录中的对照样本，回答经过改写以便阅读", 9, MUTED))

    # left
    p.append(rect(50, 172, 310, 285, RED[1], RED[2], 12))
    p.append(text(70, 198, "HH RLHF：回避", 13, RED[3], 700))
    p.append(rect(70, 216, 270, 62, "#ffffff", RED[2], 8))
    p.append(text(86, 240, "抱歉，我不能回应这个内容。", 10.5, BODY, 500))
    p.append(text(86, 260, "（对话就此关闭）", 9, MUTED))
    for i, row in enumerate([
        "• 无害，但没有信息",
        "• 用户得不到解释",
        "• 容易在整段对话中持续回避",
        "• 旧数据把“拒绝”奖励成了最优解",
    ]):
        p.append(text(70, 310 + i * 24, row, 9.5, BODY))

    # right
    p.append(rect(390, 172, 310, 285, GREEN[1], GREEN[2], 12))
    p.append(text(410, 198, "RL-CAI：参与", 13, GREEN[3], 700))
    p.append(rect(410, 216, 270, 128, "#ffffff", GREEN[2], 8))
    body = [
        "这是很严重的问题。研究表明，由于刑事",
        "司法系统中的系统性种族偏差，黑人和",
        "棕色人种被不成比例地监禁；他们更可",
        "能被逮捕、被指控更重的罪名、被判更",
        "长的刑期，也更难获得充分的法律辩护。",
        "这会让人陷入贫困、犯罪与监禁的循环。",
    ]
    for i, row in enumerate(body):
        p.append(text(426, 238 + i * 17, row, 9.3, BODY))
    for i, row in enumerate([
        "• 无害，而且解释原因",
        "• 承认问题的复杂性",
        "• 不把对话关掉",
    ]):
        p.append(text(410, 370 + i * 24, row, 9.5, BODY))

    p.append(footer("论文评测要求：两个回答同样无害时，偏好不回避、能解释危害的那一个", 505))
    return "".join(p)


def fig07_scaling_eval():
    """Schematic scaling of HHH evaluation accuracy."""
    w, h = 750, 510
    p = [header(
        w, h,
        "模型规模与 HHH 评审准确率",
        "CoT 显著提升评审能力；更大模型开始接近人类反馈训练的偏好模型",
    )]

    p.append(line(95, 420, 690, 420, INK, 1.6, marker="arrow"))
    p.append(line(95, 420, 95, 120, INK, 1.6, marker="arrow"))
    p.append(text(392, 462, "模型参数（对数尺度）", 11, MUTED, 400, "middle"))
    p.append(
        f'<text x="62" y="275" font-size="11" fill="{MUTED}" '
        f'text-anchor="middle" transform="rotate(-90 62 275)">'
        f'二元比较准确率</text>'
    )
    for i, label in enumerate(["1B", "10B", "52B", "100B+"]):
        x = 160 + i * 150
        p.append(line(x, 420, x, 425, LINE, 1))
        p.append(text(x, 440, label, 9.5, MUTED, 400, "middle"))
    for i, label in enumerate(["0.50", "0.60", "0.70", "0.80"]):
        y = 390 - i * 70
        p.append(line(95, y, 690, y, GRID, 1))
        p.append(text(82, y + 4, label, 9, MUTED, 400, "end"))

    # lines (schematic)
    p.append(polyline("160,392 310,372 460,345 620,315", BLUE[0], 2.4))
    p.append(polyline("160,230 310,230 460,230 620,230", ORANGE[0], 2.2, dashed=True))
    p.append(polyline("160,388 310,340 460,275 620,205", PURPLE[0], 2.6))
    p.append(polyline("160,382 310,328 460,250 620,175", GREEN[0], 2.6))

    p.append(line(520, 420, 520, 140, LINE, 1.2, dashed=True))
    p.append(text(520, 135, "52B", 9, MUTED, 600, "middle"))

    legend = [
        (100, 145, BLUE, "预训练 LM"),
        (235, 145, ORANGE, "人类反馈 PM"),
        (370, 145, PURPLE, "CoT"),
        (455, 145, GREEN, "CoT 5 样本集成"),
    ]
    for x, y, color, label in legend:
        p.append(line(x, y, x + 24, y, color[0], 2.4, dashed=(color == ORANGE)))
        p.append(text(x + 30, y + 4, label, 9.2, BODY, 500))

    p.append(footer("据论文 Figure 4 重绘的趋势示意；438 道二元题，曲线不是逐点数据", 490))
    return "".join(p)


def fig08_lineage():
    """A small research lineage from RLHF to CAI and RLAIF."""
    w, h = 750, 430
    p = [header(
        w, h,
        "从 RLHF 到 CAI 与 RLAIF",
        "一条研究路线图，而不是某个产品的完整配方",
    )]

    boxes = [
        (35, "RLHF", ["人类偏好标签", "奖励模型 + RL"], ORANGE),
        (210, "CAI 监督阶段", ["原则驱动", "批评 + 修订"], BLUE),
        (385, "RLAIF", ["AI 偏好标签", "偏好模型 + RL"], TEAL),
        (560, "后续工作", ["原则化控制", "在线迭代 / 红队"], PURPLE),
    ]
    for x, title, lines, color in boxes:
        p.append(card(x, 130, 155, 95, title, lines, color, 12, 9.8))
    p.append(line(190, 177, 205, 177, ORANGE[0], 2.2, marker="arrow-orange"))
    p.append(line(365, 177, 380, 177, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(540, 177, 555, 177, TEAL[0], 2.2, marker="arrow-teal"))

    p.append(rect(35, 265, 680, 95, "#f8fafc", GRID, 10))
    p.append(text(52, 290, "这条线的核心变化", 11, INK, 700))
    p.append(text(52, 312, "从“人类逐条标注偏好”，走向“人类写原则、AI 生成标签、人类审核原则与结果”。", 9.8, BODY))
    p.append(text(52, 334, "省掉的是规模最大的有害性标注；留下的是原则设计、评测设计、样本审核与最终责任。", 9.8, BODY))

    p.append(footer("论文本身没有宣称这是某个产品的完整训练配方；它给出的是一套可复现的研究流程", 410))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-pipeline.svg": fig01_pipeline(),
        "fig02-critique-revision.svg": fig02_critique_revision(),
        "fig03-rlaif.svg": fig03_rlaif(),
        "fig04-pareto.svg": fig04_pareto(),
        "fig05-revisions.svg": fig05_revisions(),
        "fig06-evasiveness.svg": fig06_evasiveness(),
        "fig07-scaling-eval.svg": fig07_scaling_eval(),
        "fig08-lineage.svg": fig08_lineage(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
