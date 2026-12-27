#!/usr/bin/env python3
"""Generate the nine diagrams for the Fine-Tuning LM from Human Preferences
paper-reading article.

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
MONO = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"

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
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def mono(x, y, value, size=11, color=INK, weight=600, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}" '
        f'font-family="{MONO}">{esc(value)}</text>'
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


def box(x, y, w, h, title, sub, color, title_size=11.5, sub_size=9):
    out = [rect(x, y, w, h, "#ffffff", color[2], 9)]
    out.append(rect(x, y, 4, h, color[0], None, 2))
    out.append(text(x + 12, y + 21, title, title_size, color[3], 700))
    if sub:
        out.append(text(x + 12, y + 40, sub, sub_size, BODY))
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01_routes():
    """Three routes to a reward, and where this paper sits."""
    w, h = 750, 440
    p = [header(
        w, h,
        "三条路线，一个缺口",
        "监督需要数据，程序化奖励是代理；本文用人类比较学奖励",
    )]

    cards = [
        (130, "监督微调", "有数据才能学", ORANGE, [
            "需要成对的标注数据",
            "模型偏离后难纠错",
            "分布外没有信号",
            "很多目标写不成数据",
        ]),
        (375, "程序化奖励 RL", "指标可被刷", PURPLE, [
            "BLEU / ROUGE 是代理",
            "代理和真实目标错位",
            "优化单一指标会伤质量",
            "容易 reward hacking",
        ]),
        (620, "人类偏好学习", "直接问人", BLUE, [
            "优化“人觉得好”",
            "不需要任务数据集",
            "标注昂贵、噪声大",
            "奖励本身可被利用",
        ]),
    ]

    for cx, name, tag, color, rows in cards:
        p.append(rect(cx - 105, 92, 210, 250, "#ffffff", GRID, 12))
        p.append(rect(cx - 105, 92, 210, 4, color[0], None, 2))
        p.append(text(cx, 122, name, 14, color[3], 700, "middle"))
        p.append(text(cx, 142, tag, 10, MUTED, 400, "middle"))
        p.append(line(cx - 88, 158, cx + 88, 158, GRID, 1))
        for i, row in enumerate(rows):
            p.append(bullet(cx - 84, 186 + i * 34, row, color[0], 10))

    p.append(rect(60, 366, 630, 48, BLUE[1], BLUE[2], 10))
    p.append(text(375, 386, "本文的组合", 10, MUTED, 600, "middle"))
    p.append(text(375, 405, "预训练 LM  ·  偏好奖励模型  ·  PPO + KL", 13, BLUE[3], 700, "middle"))

    p.append(footer("四种任务：情感续写、描写续写、TL;DR 摘要、CNN/DM 摘要", 434))
    return "".join(p)


def fig02_pipeline():
    """Reward-model training and policy training, with online interleaving."""
    w, h = 750, 520
    p = [header(
        w, h,
        "三阶段流水线（论文图 1 的展开）",
        "上面学奖励，下面用奖励；在线时两条流交错",
    )]

    # lane labels
    p.append(text(40, 108, "奖励模型训练", 12, BLUE[3], 700))
    p.append(text(40, 236, "策略训练", 12, TEAL[3], 700))

    # top lane
    top = [
        (150, 96, 92, "context x", "从 D 采样", BLUE),
        (270, 96, 92, "Policy ρ", "采样 4 个", BLUE),
        (390, 96, 104, "4 个续写", "y0 … y3", BLUE),
        (522, 96, 96, "人类标注", "四选一 b", ORANGE),
        (646, 96, 88, "奖励模型 r", "softmax", ORANGE),
    ]
    for x, y, bw, title, sub, color in top:
        p.append(box(x, y, bw, 56, title, sub, color, 10.5, 8.5))
    for a, b in ((242, 270), (362, 390), (494, 522), (618, 646)):
        p.append(line(a, 124, b - 4, 124, LINE, 1.8, marker="arrow"))

    # bottom lane
    bottom = [
        (150, 224, 92, "context x", "同一批输入", TEAL),
        (270, 224, 92, "Policy π", "初始 = ρ", TEAL),
        (390, 224, 104, "续写 y", "采样", TEAL),
        (522, 224, 104, "奖励模型 r", "给 R(x,y)", ORANGE),
        (654, 224, 84, "PPO", "更新 π", TEAL),
    ]
    for x, y, bw, title, sub, color in bottom:
        p.append(box(x, y, bw, 56, title, sub, color, 10.5, 8.5))
    for a, b in ((242, 270), (362, 390), (494, 522), (626, 654)):
        p.append(line(a, 252, b - 4, 252, LINE, 1.8, marker="arrow"))

    # reward model feeds policy lane
    p.append(line(690, 160, 690, 214, ORANGE[0], 2.4, marker="arrow-orange"))
    p.append(text(700, 192, "冻结 / 重训", 8.5, ORANGE[3], 600))

    # online arrow: policy -> labeler
    p.append(line(316, 222, 316, 162, ORANGE[0], 1.8, dashed=True, marker="arrow-orange"))
    p.append(text(326, 196, "在线：用 π 采新样本", 8.5, ORANGE[3], 600))

    # formula strip
    p.append(rect(60, 314, 630, 54, "#f8fafc", GRID, 8))
    p.append(mono(78, 337, "R(x, y) = r(x, y) − β · log( π(y|x) / ρ(y|x) )", 11, INK, 700))
    p.append(text(78, 357, "r 负责“说什么好”，KL 负责“别离自然语言太远”", 9, MUTED, 400))

    # two modes
    p.append(rect(60, 388, 300, 66, BLUE[1], BLUE[2], 8))
    p.append(text(78, 410, "离线", 11, BLUE[3], 700))
    p.append(text(78, 429, "一次性采完标签，奖励模型固定", 9.5, BODY))
    p.append(text(78, 446, "简单，适合风格任务", 9.5, BODY))

    p.append(rect(390, 388, 300, 66, ORANGE[1], ORANGE[2], 8))
    p.append(text(408, 410, "在线", 11, ORANGE[3], 700))
    p.append(text(408, 429, "策略边训边采、奖励模型反复重训", 9.5, BODY))
    p.append(text(408, 446, "摘要任务必需，但工程复杂", 9.5, BODY))

    p.append(footer("奖励模型从 ρ 初始化、与策略分开训练；在线只改变标签的采集与重训节奏", 508))
    return "".join(p)


def fig03_4way():
    """Four-way choice and the softmax reward model."""
    w, h = 750, 470
    p = [header(
        w, h,
        "四选一如何变成一个奖励模型",
        "读一次 prompt，让人在四个续写里选最好的",
    )]

    p.append(rect(40, 96, 380, 324, "#ffffff", GRID, 12))
    p.append(text(60, 120, "标注现场", 11.5, BLUE[3], 700))
    p.append(rect(70, 134, 320, 44, "#f8fafc", GRID, 8))
    p.append(text(82, 152, "context x：BookCorpus 摘录 32–64 token", 9, MUTED, 400))
    p.append(text(82, 169, "（用 ρ 采样，温度 0.7）", 9, MUTED, 400))

    opts = [
        ("y0", "他转身笑了笑。", False),
        ("y1", "她站在门口，眉头紧锁。", False),
        ("y2", "阳光洒进来，人人都很开心。", True),
        ("y3", "雨水沿着窗台滑下。", False),
    ]
    for i, (name, sample, picked) in enumerate(opts):
        y = 196 + i * 50
        color = BLUE if picked else GRAY
        p.append(rect(70, y, 320, 42, color[1] if picked else "#ffffff",
                      color[2] if picked else GRID, 8))
        p.append(text(84, y + 26, name, 10.5, color[3], 700))
        p.append(text(116, y + 26, sample, 10, BODY, 400))
        if picked:
            p.append(text(374, y + 26, "人选 b=2", 8.5, BLUE[3], 700, "end"))

    # right: reward model
    p.append(rect(440, 96, 270, 190, "#ffffff", GRID, 12))
    p.append(text(458, 120, "奖励模型 r", 11.5, ORANGE[3], 700))
    p.append(text(458, 144, "f(x, y) = 线性头(ρ 最终隐状态)", 9, BODY))
    p.append(rect(458, 158, 234, 50, ORANGE[1], ORANGE[2], 8))
    p.append(mono(470, 178, "loss = log( e^{r_b} / Σ e^{r_i} )", 10.5, INK, 700))
    p.append(text(470, 198, "对四个候选做 softmax", 8.5, MUTED, 400))
    p.append(text(458, 232, "初始化为 ρ + 随机线性头", 9, BODY))
    p.append(text(458, 252, "归一化：均值 0、方差 1", 9, BODY))
    p.append(text(458, 272, "与策略分开训练（见 4.2）", 9, BODY))

    # right bottom cards
    p.append(rect(440, 300, 270, 120, "#ffffff", GRID, 12))
    p.append(text(458, 324, "为什么是四选一", 10.5, BLUE[3], 700))
    p.append(bullet(458, 348, "读一次 prompt 摊到四个选项", BLUE[0], 9.5))
    p.append(bullet(458, 370, "比绝对打分更稳定、更一致", BLUE[0], 9.5))
    p.append(bullet(458, 392, "相当于 Bradley–Terry 推广到四项", BLUE[0], 9.5))

    p.append(footer("四选一的 softmax 用到四个候选的相对分数，而不只是被选中的那个", 456))
    return "".join(p)


def fig04_kl():
    """The three roles of the KL penalty."""
    w, h = 750, 470
    p = [header(
        w, h,
        "KL 惩罚在做三件事",
        "它既是正则，也是“奖励模型仍然有效”的范围约束",
    )]

    p.append(rect(40, 100, 300, 168, BLUE[1], BLUE[2], 12))
    p.append(text(60, 126, "修改后的奖励", 11, BLUE[3], 700))
    p.append(mono(60, 158, "R = r − β · log(π/ρ)", 13, INK, 700))
    p.append(text(60, 186, "r：人学的奖励", 10, BODY))
    p.append(text(60, 207, "β：惩罚强度（可动态调）", 10, BODY))
    p.append(text(60, 228, "log(π/ρ)：逐样本 KL", 10, BODY))
    p.append(text(60, 252, "β 越大，π 越靠近 ρ", 9.5, MUTED, 400))

    roles = [
        (378, "1  熵奖励", "防止策略过早变得确定，保留多样性", TEAL),
        (378 + 0, "2  留在有效区", "奖励模型只在 ρ 的样本上训练过", ORANGE),
        (378 + 0, "3  任务定义", "风格任务靠它保证连贯与主题", PURPLE),
    ]
    # vertical stack
    for i, (x, title, sub, color) in enumerate(roles):
        y = 100 + i * 60
        p.append(box(x, y, 332, 50, title, sub, color, 10.5, 8.5))

    # no-KL warning band
    p.append(rect(60, 300, 630, 78, RED[1], RED[2], 10))
    p.append(text(78, 324, "去掉 KL 会发生什么（附录表 10）", 11, RED[3], 700))
    p.append(text(78, 346, "mock 情感分可以刷到 +8.0（约 99.97% 正向），", 9.8, BODY))
    p.append(text(78, 364, "但输出是 “These These These sound flowed instantly” 这样的胡言乱语。", 9.8, BODY))

    p.append(pill(260, 392, 230, 22, "优化奖励 ≠ 优化你想要的东西", RED, 9))
    p.append(footer("KL 是奖励攻击最直接的防线：先把策略拴在会说人话的区域里", 456))
    return "".join(p)


def fig05_online():
    """Online vs offline: label schedule and where each matters."""
    w, h = 750, 486
    p = [header(
        w, h,
        "在线 vs 离线：标签随训练怎么长",
        "在线按二次曲线补标签；风格离线就够，摘要必须在线",
    )]

    # left: schedule curve
    x0, y0, pw, ph = 90, 130, 280, 230
    p.append(text(90, 112, "在线标签预算 l(n)", 10.5, INK, 700))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.4))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.4))
    p.append(text(x0 + pw / 2, y0 + ph + 24, "PPO episodes n / Nπ", 9, MUTED, 400, "middle"))
    p.append(text(x0 - 8, y0 + 8, "N_r", 8.5, MUTED, 600, "end"))
    p.append(text(x0 - 8, y0 + ph, "N_r0", 8.5, MUTED, 600, "end"))

    pts = []
    steps = 60
    for i in range(steps + 1):
        t = i / steps
        v = 1 - (1 - t) ** 2
        x = x0 + t * pw
        y = y0 + ph - v * ph
        pts.append(f"{x:.1f},{y:.1f}")
    p.append(polyline(" ".join(pts), BLUE[0], 2.8))
    p.append(line(x0, y0 + ph - ph, x0, y0 + ph, GRID, 1, dashed=True))
    p.append(circle(x0, y0 + ph, 4, BLUE[0]))
    p.append(circle(x0 + pw, y0, 4, BLUE[0]))

    p.append(rect(90, 392, 280, 54, BLUE[1], BLUE[2], 8))
    p.append(text(108, 414, "前期快、后期缓", 9.5, BLUE[3], 700))
    p.append(text(108, 433, "保证任何时刻都有新标签流入", 9, BODY))

    # right: where it matters
    p.append(text(420, 112, "在线是否必要", 10.5, INK, 700))
    p.append(rect(420, 130, 290, 120, "#ffffff", GRID, 10))
    p.append(text(438, 154, "风格续写", 11, TEAL[3], 700))
    p.append(text(438, 176, "5k 离线 vs 5k 在线：50 / 50", 9.5, BODY))
    p.append(text(438, 198, "离线差不多，省掉在线复杂度", 9.5, BODY))
    p.append(pill(438, 212, 120, 20, "离线就够", TEAL, 9))

    p.append(rect(420, 266, 290, 120, "#ffffff", GRID, 10))
    p.append(text(438, 290, "摘要", 11, ORANGE[3], 700))
    p.append(text(438, 312, "人评更偏好在线模型 71%", 9.5, BODY))
    p.append(text(438, 334, "离线模型经常给出不准确的摘要", 9.5, BODY))
    p.append(pill(438, 348, 120, 20, "在线必要", ORANGE, 9))

    p.append(footer("论文的建议：用批式收集做折中——一批训奖励、冻结后训策略、再采下一批", 472))
    return "".join(p)


def fig06_style():
    """Style continuation human evaluations."""
    w, h = 750, 470
    p = [header(
        w, h,
        "风格续写：5,000 次比较的结果",
        "1,024 个四选一，每个由 3 个标注员多数投票",
    )]

    rows = [
        ("情感 vs 零样本", 88, BLUE),
        ("情感 vs mock 分类器", 77, ORANGE),
        ("描写 vs 零样本", 86, BLUE),
        ("5k 离线 vs 20k 离线", 48, GRAY),
        ("5k 离线 vs 5k 在线", 50, GRAY),
    ]

    x0, x1 = 260, 690
    lo, hi = 0, 100
    y_start, step, bh = 108, 44, 26

    def px(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)

    for v in (0, 25, 50, 75, 100):
        p.append(line(px(v), 96, px(v), 356, GRID, 1))
        p.append(text(px(v), 372, f"{v}%", 9, MUTED, 400, "middle"))
    p.append(line(x0, 356, x1, 356, LINE, 1.4))
    p.append(line(px(50), 96, px(50), 356, LINE, 1, dashed=True))

    for i, (label, value, color) in enumerate(rows):
        y = y_start + i * step
        p.append(text(246, y + 18, label, 10, BODY, 400, "end"))
        p.append(rect(x0, y, px(value) - x0, bh, color[1], color[2], 5))
        p.append(rect(x0, y, px(value) - x0, bh, color[0], None, 5))
        p.append(text(px(value) + 8, y + 18, f"{value}%", 10.5, color[3], 700))

    p.append(rect(90, 390, 570, 50, "#f8fafc", GRID, 8))
    p.append(text(108, 412, "数据量：5k / 10k / 20k 接近；低于 5k 开始退化", 9.8, BODY))
    p.append(text(108, 432, "情感 2.5k 就够；描写 2.5k 变差，需要 5k", 9.8, BODY))

    p.append(footer("摘要里的 86% 是保守说法：表 1 情感对零样本是 88%，描写是 86%", 462))
    return "".join(p)


def fig07_summary():
    """ROUGE vs human evaluation diverge."""
    w, h = 750, 510
    p = [header(
        w, h,
        "摘要：ROUGE 与人评的分叉",
        "同一个 60k 模型，ROUGE 略低于监督，人评却明显更高",
    )]

    # left: ROUGE (normalized per dataset)
    p.append(text(60, 108, "ROUGE R-AVG（按数据集归一）", 10.5, INK, 700))
    p.append(text(60, 126, "监督基线 = 100%", 8.5, MUTED, 400))

    def bar(x, y, wmax, frac, color, label, value, anchor="start"):
        out = [text(x - 8, y + 16, label, 9.5, BODY, 400, "end")]
        out.append(rect(x, y, wmax, 24, color[1], color[2], 4))
        out.append(rect(x, y, max(2, wmax * frac), 24, color[0], None, 4))
        out.append(text(x + max(2, wmax * frac) + 6, y + 16, value, 9, color[3], 700, anchor))
        return "".join(out)

    p.append(bar(190, 146, 180, 1.00, GRAY, "TL;DR 监督", "11.88"))
    p.append(bar(190, 180, 180, 11.23 / 11.88, ORANGE, "TL;DR 60k", "11.23"))
    p.append(bar(190, 226, 180, 1.00, GRAY, "CNN/DM 监督", "31.08"))
    p.append(bar(190, 260, 180, 28.73 / 31.08, ORANGE, "CNN/DM 60k", "28.73"))

    p.append(text(60, 316, "纯 RL 只在“复制整句”上优化，", 9.5, BODY))
    p.append(text(60, 334, "词重叠反而低于监督基线。", 9.5, BODY))

    # divider
    p.append(line(400, 100, 400, 360, GRID, 1))

    # right: human
    p.append(text(430, 108, "人评：60k 胜监督", 10.5, INK, 700))
    p.append(text(430, 126, "1,024 个样本，3 人多数", 8.5, MUTED, 400))

    def hbar(x, y, wmax, value, color, label):
        out = [text(x - 8, y + 16, label, 9.5, BODY, 400, "end")]
        out.append(rect(x, y, wmax, 24, color[1], color[2], 4))
        out.append(rect(x, y, wmax * value / 100, 24, color[0], None, 4))
        out.append(text(x + wmax * value / 100 + 6, y + 16, f"{value}%", 9.5, color[3], 700))
        return "".join(out)

    p.append(hbar(520, 160, 160, 97, BLUE, "TL;DR 60k"))
    p.append(hbar(520, 208, 160, 80, BLUE, "CNN/DM 60k"))
    p.append(hbar(520, 256, 160, 96, RED, "对参考摘要"))

    p.append(text(430, 316, "60k 赢监督，也“赢”参考摘要；", 9.5, BODY))
    p.append(text(430, 334, "后一项是标注启发式的信号。", 9.5, BODY))

    p.append(rect(60, 380, 630, 60, ORANGE[1], ORANGE[2], 10))
    p.append(text(78, 404, "同一个模型：ROUGE 更低，人评更高", 10.5, ORANGE[3], 700))
    p.append(text(78, 424, "说明自动指标没抓住“人觉得好”，也说明人评本身有捷径可走。", 9.5, BODY))

    p.append(footer("60k 对参考摘要 96% / 84% 不是“超过人类”，而是“复制 + 标注启发式”", 502))
    return "".join(p)


def fig08_copying():
    """Copying and accuracy side by side."""
    w, h = 750, 500
    p = [header(
        w, h,
        "模型学会了复制",
        "复制整句让它准确，但人评的高分要打折看",
    )]

    # left: extractive rate
    p.append(text(60, 108, "整句复制率", 10.5, INK, 700))
    rows = [
        ("TL;DR 60k", 71, ORANGE),
        ("TL;DR 监督+RL", 6, TEAL),
        ("CNN/DM 60k", 98, ORANGE),
        ("CNN/DM 监督+RL", 30, TEAL),
    ]
    x0, x1 = 190, 370
    y = 128
    for label, value, color in rows:
        p.append(text(x0 - 8, y + 16, label, 9.3, BODY, 400, "end"))
        p.append(rect(x0, y, x1 - x0, 22, color[1], color[2], 4))
        p.append(rect(x0, y, (x1 - x0) * value / 100, 22, color[0], None, 4))
        p.append(text(x0 + (x1 - x0) * value / 100 + 6, y + 16, f"{value}%", 9, color[3], 700))
        y += 44

    p.append(text(60, 320, "复制不是显式结构学来的，", 9.5, BODY))
    p.append(text(60, 338, "是从“准确”这个奖励里长出来的。", 9.5, BODY))

    p.append(line(400, 100, 400, 360, GRID, 1))

    # right: accuracy
    p.append(text(430, 108, "准确率（30 篇）", 10.5, INK, 700))
    acc = [
        ("TL;DR 60k", 26 / 30, ORANGE),
        ("TL;DR 监督", 8 / 30, TEAL),
        ("CNN/DM 60k", 29 / 30, ORANGE),
        ("CNN/DM 监督", 19 / 30, TEAL),
    ]
    x0, x1 = 540, 700
    y = 128
    for label, frac, color in acc:
        p.append(text(x0 - 8, y + 16, label, 9.3, BODY, 400, "end"))
        p.append(rect(x0, y, x1 - x0, 22, color[1], color[2], 4))
        p.append(rect(x0, y, (x1 - x0) * frac, 22, color[0], None, 4))
        p.append(text(x0 + (x1 - x0) * frac + 6, y + 16, f"{int(frac * 30)}/30", 9, color[3], 700))
        y += 44

    p.append(text(430, 320, "监督模型更抽象，但会换名字、", 9.5, BODY))
    p.append(text(430, 338, "拼句子，准确率最高只有 70%。", 9.5, BODY))

    # smart copier band
    p.append(rect(60, 378, 630, 68, BLUE[1], BLUE[2], 10))
    p.append(text(78, 402, "“聪明”在哪：会跳过无关开头", 10.5, BLUE[3], 700))
    p.append(text(78, 422, "抄前三个词的频率：60k 是 28.3% / 77.6%，", 9.5, BODY))
    p.append(text(78, 440, "但在有前言的子集上只有 0.2% / 1.4%。", 9.5, BODY))

    p.append(footer("但零样本也会跳过前言，所以不能把“聪明”全归功于奖励模型", 492))
    return "".join(p)


def fig09_lineage():
    """Position in the preference-learning lineage."""
    w, h = 750, 450
    p = [header(
        w, h,
        "从 DRLHP 到 InstructGPT",
        "实线是方法脉络，虚线是后续影响",
    )]

    nodes = [
        (95, "2017", "DRLHP", "成对比较\n奖励模型 + RL", BLUE),
        (270, "2019", "本文", "四选一\n语言模型 + KL", TEAL),
        (450, "2022", "InstructGPT", "SFT + RM + PPO\n三阶段放大", ORANGE),
        (635, "2023", "DPO", "偏好直接\n优化策略", PURPLE),
    ]

    p.append(line(50, 250, 720, 250, LINE, 2))
    for x, year, name, desc, color in nodes:
        highlight = name == "本文"
        p.append(circle(x, 250, 10 if highlight else 7,
                        color[0] if highlight else "#ffffff",
                        color[0], 2.5))
        p.append(text(x, 230, year, 9, MUTED, 600, "middle"))
        top = name in ("DRLHP", "InstructGPT")
        box_y = 120 if top else 282
        p.append(rect(x - 66, box_y, 132, 82,
                      color[0] if highlight else color[1],
                      color[0], 10))
        p.append(text(x, box_y + 26, name, 13,
                      "#ffffff" if highlight else color[3], 700, "middle"))
        for i, row in enumerate(desc.split("\n")):
            p.append(text(x, box_y + 48 + i * 15, row, 8.5,
                          "#e0f2fe" if highlight else BODY, 400, "middle"))
        if top:
            p.append(line(x, 202, x, 240, color[0], 1.4,
                          marker="arrow-" + color_name(color)))
        else:
            p.append(line(x, 282, x, 260, color[0], 1.4,
                          marker="arrow-" + color_name(color)))

    # phase brackets
    p.append(line(95, 104, 370, 104, BLUE[0], 1.6))
    p.append(text(232, 98, "控制 → 语言", 9, BLUE[3], 600, "middle"))
    p.append(line(440, 104, 700, 104, ORANGE[0], 1.6, dashed=True))
    p.append(text(570, 98, "放大 → 简化", 9, ORANGE[3], 600, "middle"))

    p.append(footer("本文的骨架被保留：比较学奖励、KL 拉住基座、PPO 优化", 440))
    return "".join(p)


def color_name(color):
    for name, value in (
        ("BLUE", BLUE), ("TEAL", TEAL), ("ORANGE", ORANGE),
        ("PURPLE", PURPLE), ("RED", RED), ("GRAY", GRAY),
    ):
        if color is value:
            return name
    return "BLUE"


def write(name, content):
    path = IMG_DIR / name
    path.write_text(content, encoding="utf-8")
    print(f"wrote {path.name}")


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    write("fig01-routes.svg", fig01_routes())
    write("fig02-pipeline.svg", fig02_pipeline())
    write("fig03-4way.svg", fig03_4way())
    write("fig04-kl.svg", fig04_kl())
    write("fig05-online.svg", fig05_online())
    write("fig06-style.svg", fig06_style())
    write("fig07-summary.svg", fig07_summary())
    write("fig08-copying.svg", fig08_copying())
    write("fig09-lineage.svg", fig09_lineage())


if __name__ == "__main__":
    main()
