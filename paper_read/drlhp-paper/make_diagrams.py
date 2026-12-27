#!/usr/bin/env python3
"""Generate the nine diagrams for the DRLHP paper-reading article.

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


def pill(x, y, w, h, label, color, size=9):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10):
    return circle(x, y - 4, 2.4, color) + text(x + 9, y, value, size, BODY)


# ---------------------------------------------------------------- figures
def fig01_problem_space():
    """Three existing routes and the gap the paper fills."""
    w, h = 750, 480
    p = [header(
        w, h,
        "奖励函数写不出来，怎么办",
        "四条约束下，找一个能扩展的反馈接口",
    )]

    cards = [
        (130, "模仿学习 / IRL", "需要演示", ORANGE, [
            "高自由度很难演示",
            "非人形机器人更难",
            "奖励常假设线性特征",
        ]),
        (375, "直接人类奖励", "太贵", RED, [
            "每一步都要人看",
            "需要成千小时",
            "无法扩展到深度 RL",
        ]),
        (620, "本文：学奖励模型", "摊销", BLUE, [
            "人只比较片段",
            "监督学习拟合 r-hat",
            "RL 最大化 r-hat",
        ]),
    ]

    for cx, name, tag, color, rows in cards:
        p.append(rect(cx - 105, 100, 210, 200, "#ffffff", GRID, 12))
        p.append(rect(cx - 105, 100, 210, 4, color[0], None, 2))
        p.append(text(cx, 128, name, 13.5, color[3], 700, "middle"))
        p.append(text(cx, 148, tag, 9.5, MUTED, 600, "middle"))
        p.append(line(cx - 88, 162, cx + 88, 162, GRID, 1))
        for i, row in enumerate(rows):
            p.append(bullet(cx - 84, 188 + i * 32, row, color[0], 9.5))

    p.append(rect(55, 322, 640, 104, GRAY[1], GRAY[2], 12))
    p.append(text(375, 346, "论文要求同时满足四条", 10, MUTED, 600, "middle"))
    labels = ["能识别不必演示", "非专家可教", "能扩展到大规模", "反馈足够便宜"]
    for i, label in enumerate(labels):
        p.append(pill(65 + i * 154, 360, 144, 28, label, BLUE, 9.5))

    p.append(text(375, 412, "核心：把“人看”从每一步摊销到每几百步", 11, BLUE[3], 600, "middle"))
    p.append(footer("奖励模型是人与 RL 之间的缓存：标签稀疏，奖励稠密", 462))
    return "".join(p)


def fig02_three_loops():
    """Three asynchronous processes feeding each other."""
    w, h = 750, 490
    p = [header(
        w, h,
        "三个异步进程",
        "策略、标注、奖励模型互相喂数据，没有全局同步点",
    )]

    boxes = [
        (50, 105, 250, 84, "1  策略 π", "与环境交互，产生轨迹", BLUE),
        (450, 105, 250, 84, "2  人类标注", "比较两段 1–2 秒片段", TEAL),
        (450, 300, 250, 84, "3  奖励模型 r-hat", "监督学习拟合比较", ORANGE),
        (50, 300, 250, 84, "4  RL 更新", "最大化 r-hat 的折扣和", PURPLE),
    ]
    for x, y, bw, bh, title, sub, color in boxes:
        p.append(rect(x, y, bw, bh, "#ffffff", color[2], 10))
        p.append(rect(x, y, 5, bh, color[0], None, 2))
        p.append(text(x + 18, y + 32, title, 13, color[3], 700))
        p.append(text(x + 18, y + 58, sub, 9.5, BODY))

    p.append(line(300, 147, 442, 147, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(text(371, 137, "片段对", 9, BLUE[3], 600, "middle"))

    p.append(line(575, 189, 575, 292, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(text(585, 245, "µ 标签", 9, TEAL[3], 600))

    p.append(line(450, 342, 308, 342, ORANGE[0], 2.2, marker="arrow-orange"))
    p.append(text(379, 332, "逐步奖励", 9, ORANGE[3], 600, "middle"))

    p.append(line(175, 300, 175, 197, PURPLE[0], 2.2, marker="arrow-purple"))
    p.append(text(185, 252, "新策略", 9, PURPLE[3], 600))

    p.append(rect(310, 215, 130, 60, GRAY[1], GRAY[2], 10))
    p.append(text(375, 239, "异步", 11, INK, 700, "middle"))
    p.append(text(375, 258, "无全局同步", 8.5, MUTED, 400, "middle"))

    p.append(rect(60, 405, 630, 36, BLUE[1], BLUE[2], 8))
    p.append(text(375, 428, "π：A2C（Atari） / TRPO（MuJoCo）；r-hat 随策略更新而重训", 10.5, BLUE[3], 600, "middle"))

    p.append(footer("轨迹从 1 流向 2，标签从 2 流向 3，参数从 3 流回 1", 470))
    return "".join(p)


def fig03_preference_signal():
    """Two clips, three choices, and the Bradley-Terry curve."""
    w, h = 750, 490
    p = [header(
        w, h,
        "人类只做三选一",
        "两段 1–2 秒的片段：选更好、平局、或无法比较",
    )]

    p.append(text(62, 94, "σ1", 11, BLUE[3], 700))
    p.append(text(232, 94, "σ2", 11, ORANGE[3], 700))
    p.append(rect(50, 102, 150, 170, "#ffffff", BLUE[2], 10))
    p.append(rect(220, 102, 150, 170, "#ffffff", ORANGE[2], 10))
    for x, color in ((50, BLUE), (220, ORANGE)):
        for i in range(3):
            p.append(rect(x + 14, 120 + i * 48, 122, 40, color[1], color[2], 4))
            p.append(line(x + 20, 140 + i * 48, x + 130, 140 + i * 48, color[2], 1))
            p.append(line(x + 20, 150 + i * 48, x + 100, 150 + i * 48, color[2], 1))

    p.append(circle(210, 187, 19, "#ffffff", GRAY[0], 2))
    p.append(text(210, 192, "vs", 10, GRAY[3], 700, "middle"))

    p.append(pill(50, 300, 100, 26, "σ1 更好", BLUE, 9))
    p.append(pill(160, 300, 80, 26, "平局", GRAY, 9))
    p.append(pill(250, 300, 110, 26, "无法比较", RED, 9))
    p.append(text(50, 352, "平局 → µ=(0.5,0.5)", 9, MUTED, 400))
    p.append(text(50, 370, "无法比较 → 这条不进数据集", 9, MUTED, 400))

    # right: sigmoid
    x0, y0, pw, ph = 450, 120, 230, 210

    def px(d):
        return x0 + (d + 3) / 6 * pw

    def py(v):
        return y0 + (1 - v) * ph

    p.append(rect(435, 96, 270, 268, "#ffffff", GRID, 10))
    p.append(text(570, 112, "Bradley–Terry", 10.5, INK, 700, "middle"))

    for v in (0, 0.5, 1):
        p.append(line(x0, py(v), x0 + pw, py(v), GRID, 1))
        p.append(text(x0 - 8, py(v) + 3.5, f"{v:.1f}", 8.5, MUTED, 400, "end"))
    for d in (-3, 0, 3):
        p.append(text(px(d), y0 + ph + 16, str(d), 8.5, MUTED, 400, "middle"))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.4))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.4))
    p.append(line(x0, py(0.5), x0 + pw, py(0.5), LINE, 1.2, dashed=True))

    pts = []
    for i in range(121):
        d = -3 + 6 * i / 120
        v = 1 / (1 + math.exp(-1.7 * d))
        pts.append(f"{px(d):.2f},{py(v):.2f}")
    p.append(polyline(" ".join(pts), BLUE[0], 2.8))
    p.append(circle(px(0), py(0.5), 4, "#ffffff", BLUE[0], 2))

    p.append(text(570, 300, "Δr = 0 → 50%", 9, BLUE[3], 600, "middle"))
    p.append(text(570, 318, "10% 标签噪声把两端压平", 9, MUTED, 400, "middle"))

    p.append(rect(50, 395, 650, 46, GRAY[1], GRAY[2], 8))
    p.append(text(375, 424, "比较对奖励平移不变；正数缩放保持顺序，但改变概率温度", 10, BODY, 600, "middle"))

    p.append(footer("偏好概率只取决于两段奖励之差，这是 Elo 排名的同构", 472))
    return "".join(p)


def fig04_reward_model():
    """Reward fitting equation, patches, and pipeline."""
    w, h = 750, 470
    p = [header(
        w, h,
        "奖励模型：把比较变成逐帧分数",
        "Bradley–Terry + 四个工程补丁",
    )]

    p.append(rect(50, 92, 650, 104, "#ffffff", GRID, 10))
    p.append(text(375, 122, "P(σ1 ≻ σ2) = sigmoid( Σ r-hat(σ1) − Σ r-hat(σ2) )", 15, INK, 700, "middle"))
    p.append(text(375, 150, "loss = − Σ_D [ µ(1) log P(σ1≻σ2) + µ(2) log P(σ2≻σ1) ]", 11, BODY, 400, "middle"))
    p.append(text(375, 178, "只确定奖励差：加常数不影响；缩放改变温度，所以还要归一化", 9, MUTED, 400, "middle"))

    cards = [
        (50, "集成 3 个", ["降低方差", "给查询提供分歧"]),
        (215, "1/e 留出", ["验证损失 1.1–1.5×", "L2 控制过拟合"]),
        (380, "10% 随机", ["人类会犯错", "错误率不随差距消失"]),
        (545, "归一化", ["零均值", "固定标准差"]),
    ]
    for x, title, rows in cards:
        p.append(rect(x, 220, 150, 102, "#ffffff", BLUE[2], 10))
        p.append(text(x + 75, 246, title, 11.5, BLUE[3], 700, "middle"))
        p.append(line(x + 14, 258, x + 136, 258, GRID, 1))
        for i, row in enumerate(rows):
            p.append(text(x + 75, 280 + i * 20, row, 8.5, BODY, 400, "middle"))

    p.append(rect(60, 348, 630, 44, BLUE[1], BLUE[2], 8))
    p.append(text(375, 375, "片段 → 求和 → 比较概率 → 交叉熵 → 更新 r-hat", 11, BLUE[3], 600, "middle"))

    p.append(footer("人类标签是稀疏的片段偏好，r-hat 给出稠密的逐步奖励", 450))
    return "".join(p)


def fig05_query_annealing():
    """Ensemble-variance query selection and label annealing."""
    w, h = 750, 480
    p = [header(
        w, h,
        "问哪些问题：分歧最大的，和越来越少的",
        "集成方差选 query；标签率随训练衰减",
    )]

    p.append(rect(45, 95, 340, 280, "#ffffff", GRID, 10))
    p.append(text(60, 120, "候选对 → 三个预测器的投票", 10.5, INK, 700))
    for x, label in ((195, "P1"), (233, "P2"), (271, "P3"), (312, "分歧")):
        p.append(text(x, 146, label, 8.5, MUTED, 600, "middle"))

    rows = [("对 1", (1, 1, 1), 2), ("对 2", (1, 2, 1), 5), ("对 3", (2, 2, 1), 4),
            ("对 4", (1, 2, 2), 9), ("对 5", (1, 1, 2), 3)]
    for i, (label, votes, spread) in enumerate(rows):
        y = 168 + i * 34
        if i == 3:
            p.append(rect(55, y - 18, 320, 30, ORANGE[1], ORANGE[2], 6))
        p.append(text(62, y, label, 9.5, BODY, 500))
        for j, vote in enumerate(votes):
            color = BLUE if vote == 1 else ORANGE
            p.append(circle(195 + j * 38, y - 4, 7, color[1], color[0], 1.6))
        p.append(rect(305, y - 13, spread * 6, 16, ORANGE[1], ORANGE[2], 4))
        p.append(rect(305, y - 13, spread * 6, 16, ORANGE[0], None, 4))

    p.append(text(60, 350, "选分歧最大的一对；候选数是呈现数的 10 倍", 8.5, MUTED, 400))

    # right: annealing curves
    x0, y0, pw, ph = 455, 130, 225, 200

    def px(t):
        return x0 + t / 50 * pw

    def py(v):
        return y0 + (1 - v) * ph

    p.append(rect(420, 95, 290, 282, "#ffffff", GRID, 10))
    p.append(text(565, 118, "标签率随训练衰减", 10.5, INK, 700, "middle"))
    for v in (0, 0.5, 1):
        p.append(line(x0, py(v), x0 + pw, py(v), GRID, 1))
        p.append(text(x0 - 8, py(v) + 3.5, f"{v:.1f}", 8.5, MUTED, 400, "end"))
    for t in (0, 25, 50):
        p.append(text(px(t), y0 + ph + 16, str(t), 8.5, MUTED, 400, "middle"))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.4))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.4))
    p.append(line(x0, py(0.5), x0 + pw, py(0.5), LINE, 1.1, dashed=True))

    for t0, color in ((2, BLUE), (5, TEAL)):
        pts = []
        for i in range(101):
            t = 50 * i / 100
            rate = 1 / (1 + t / t0)
            pts.append(f"{px(t):.2f},{py(rate):.2f}")
        p.append(polyline(" ".join(pts), color[0], 2.6))

    p.append(text(470, 205, "T0=2M", 8.5, BLUE[3], 600))
    p.append(text(500, 255, "T0=5M", 8.5, TEAL[3], 600))
    p.append(text(565, 370, "训练帧数（百万）", 9.5, BODY, 600, "middle"))

    p.append(rect(50, 395, 650, 46, GRAY[1], GRAY[2], 8))
    p.append(text(375, 424, "MuJoCo: 2e6/(T+2e6)；Atari: 5e6/(T+5e6)；步数翻倍，查询率减半", 9.5, BODY, 600, "middle"))

    p.append(footer("论文承认方差启发式很粗糙；消融里随机查询有时更好", 465))
    return "".join(p)


def fig06_results_map():
    """Qualitative map of MuJoCo and Atari results."""
    w, h = 750, 520
    p = [header(
        w, h,
        "结果地图：哪些任务接近，哪些没有",
        "以任务真实奖励衡量；人类反馈为单次运行",
    )]

    legend = [("接近", BLUE), ("较慢", ORANGE), ("部分", PURPLE), ("失败", RED), ("超过", TEAL)]
    for i, (label, color) in enumerate(legend):
        p.append(pill(45 + i * 100, 92, 90, 24, label, color, 8.5))

    p.append(text(55, 142, "MuJoCo · 700 次人类比较", 10.5, INK, 700))
    p.append(text(400, 142, "Atari · 5,500 次人类比较", 10.5, INK, 700))

    mujoco = [
        ("walker", "接近"), ("hopper", "接近（有台阶）"), ("swimmer", "接近"),
        ("cheetah", "接近"), ("ant", "超过"), ("reacher", "接近"),
        ("double-pendulum", "接近"), ("pendulum", "接近"),
    ]
    for i, (name, status) in enumerate(mujoco):
        y = 164 + i * 40
        p.append(text(55, y + 16, name, 9.5, BODY, 500))
        color = TEAL if status == "超过" else BLUE
        p.append(pill(240, y, 118, 24, status, color, 8.5))

    atari = [
        ("BeamRider", "接近"), ("Pong", "接近"), ("Seaquest", "较慢"),
        ("Qbert", "真人失败"), ("Breakout", "部分"), ("SpaceInvaders", "部分"),
        ("Enduro", "超过"),
    ]
    for i, (name, status) in enumerate(atari):
        y = 164 + i * 40
        p.append(text(400, y + 16, name, 9.5, BODY, 500))
        color = {"接近": BLUE, "较慢": ORANGE, "部分": PURPLE,
                 "真人失败": RED, "超过": TEAL}[status]
        p.append(pill(545, y, 118, 24, status, color, 8.5))

    p.append(text(375, 492, "Atari 合成曲线图例是 3.3k / 5.0k / 10k 标签；正文的 350/700/1400 与图例冲突", 8.5, MUTED, 400, "middle"))
    p.append(footer("状态来自正文与图注的定性描述，不是精确分数", 510))
    return "".join(p)


def fig07_ablation():
    """Ablation findings and the offline failure chain."""
    w, h = 750, 520
    p = [header(
        w, h,
        "消融：在线反馈是生死线",
        "六组消融；MuJoCo 700 合成标签，Atari 5,500",
    )]

    p.append(text(55, 112, "去掉什么", 10, MUTED, 600))
    p.append(text(250, 112, "结果", 10, MUTED, 600))

    rows = [
        ("主动查询，改随机", "有时更好", ORANGE),
        ("集成，改单个预测器", "变差", RED),
        ("在线查询，改只用早期", "严重变差", RED),
        ("L2 正则，只用 dropout", "变差", RED),
        ("片段，改单帧", "明显变差", RED),
        ("比较，改拟合真实总奖励", "连续控制差，Atari 混合", ORANGE),
    ]
    for i, (name, verdict, color) in enumerate(rows):
        y = 146 + i * 46
        if name.startswith("在线"):
            p.append(rect(45, y - 22, 340, 38, RED[1], RED[2], 6))
        p.append(text(55, y, name, 9.5, BODY, 500))
        p.append(text(250, y, verdict, 9, color[3], 700 if name.startswith("在线") else 600))

    p.append(rect(400, 100, 310, 330, "#ffffff", GRID, 10))
    p.append(text(555, 126, "离线训练的失败链", 10.5, INK, 700, "middle"))

    chain = ["只用早期标签", "r-hat 只学到部分奖励", "策略最大化部分奖励", "奇怪行为"]
    for i, label in enumerate(chain):
        y = 150 + i * 70
        color = RED if i >= 2 else GRAY
        p.append(rect(425, y, 260, 44, color[1], color[2], 8))
        p.append(text(555, y + 27, label, 9.5, color[3], 600, "middle"))
        if i < 3:
            p.append(line(555, y + 44, 555, y + 64, GRAY[0], 1.6, marker="arrow-gray"))

    p.append(text(555, 452, "Pong：学会不丢分，但不会得分", 9, RED[3], 600, "middle"))
    p.append(text(555, 470, "→ 无限对拉，episode 不结束", 9, RED[3], 600, "middle"))

    p.append(footer("奖励模型是代理；策略会找到代理的漏洞，所以反馈必须在线", 505))
    return "".join(p)


def fig08_cost():
    """Cost accounting."""
    w, h = 750, 460
    p = [header(
        w, h,
        "成本账：算力与标注已经同一量级",
        "2017 年 GCE 价格与美国最低工资；数量级估算",
    )]

    x0, y0, pw, ph = 120, 120, 210, 180

    def py(v):
        return y0 + ph - v / 40 * ph

    p.append(rect(45, 95, 330, 250, "#ffffff", GRID, 10))
    p.append(text(210, 116, "5,000 条标签的成本（美元）", 10, INK, 700, "middle"))
    for v in (0, 10, 20, 30, 40):
        p.append(line(x0, py(v), x0 + pw, py(v), GRID, 1))
        p.append(text(x0 - 8, py(v) + 3.5, str(v), 8.5, MUTED, 400, "end"))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.4))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.4))

    bars = [("计算", 25, BLUE, 150), ("标注", 36, ORANGE, 235)]
    for label, value, color, x in bars:
        bh = value / 40 * ph
        p.append(rect(x, y0 + ph - bh, 55, bh, color[1], color[2], 4))
        p.append(rect(x, y0 + ph - bh, 55, bh, color[0], None, 4))
        p.append(text(x + 27, y0 + ph - bh - 8, str(value), 10, color[3], 700, "middle"))
        p.append(text(x + 27, y0 + ph + 18, label, 9, BODY, 600, "middle"))

    p.append(rect(395, 95, 310, 250, "#ffffff", GRID, 10))
    p.append(text(550, 118, "人类反馈占比（粗算）", 10, INK, 700, "middle"))
    rows = [
        ("MuJoCo", "700 / 2×10^7", "0.0035%"),
        ("Atari", "5,500 / 5×10^7", "0.011%"),
        ("摘要上界", "—", "< 1%"),
    ]
    for i, (name, ratio, pct) in enumerate(rows):
        y = 160 + i * 55
        p.append(text(415, y, name, 9.5, BODY, 600))
        p.append(text(415, y + 18, ratio, 8.5, MUTED, 400))
        p.append(text(690, y + 8, pct, 15, BLUE[3] if i < 2 else MUTED, 700, "end"))
        p.append(line(415, y + 28, 690, y + 28, GRID, 1))

    p.append(rect(45, 365, 660, 46, BLUE[1], BLUE[2], 8))
    p.append(text(375, 394, "人类时间 15 分钟–5 小时；新行为约 1 小时；算力成本已接近反馈成本", 9.5, BLUE[3], 600, "middle"))

    p.append(footer("继续降低样本复杂度的收益在递减：瓶颈转向标注质量与覆盖", 440))
    return "".join(p)


def fig09_lineage():
    """From preference reward learning to RLHF and DPO."""
    w, h = 750, 460
    p = [header(
        w, h,
        "位置：偏好奖励学习 → RLHF → DPO",
        "实线是论文脉络，虚线是后续影响",
    )]

    p.append(line(50, 215, 720, 215, LINE, 2))

    top = [
        (90, "2012", "Akrour", "偏好 RL", BLUE),
        (260, "2017", "本文", "片段 + 奖励模型", BLUE),
        (540, "2022", "InstructGPT", "RM + PPO", ORANGE),
        (690, "2023", "DPO", "绕过 RM", TEAL),
    ]
    for x, year, name, desc, color in top:
        highlight = name == "本文"
        p.append(circle(x, 215, 9 if highlight else 7,
                        color[0] if highlight else "#ffffff", color[0], 2.5))
        p.append(text(x, 114, year, 8.5, MUTED, 600, "middle"))
        box_y = 120
        p.append(rect(x - 56, box_y, 112, 72,
                      color[0] if highlight else color[1], color[0], 10))
        p.append(text(x, box_y + 26, name, 12,
                      "#ffffff" if highlight else color[3], 700, "middle"))
        p.append(text(x, box_y + 48, desc, 8,
                      "#dbeafe" if highlight else BODY, 400, "middle"))
        p.append(line(x, box_y + 72, x, 206, color[0], 1.2,
                      marker=None if highlight else f"arrow-{color_name(color)}"))

    # PPO below, feeding InstructGPT
    p.append(rect(334, 300, 112, 72, PURPLE[1], PURPLE[0], 10))
    p.append(text(390, 326, "2017 PPO", 11, PURPLE[3], 700, "middle"))
    p.append(text(390, 348, "策略优化", 8, BODY, 400, "middle"))
    p.append(circle(390, 215, 6, "#ffffff", PURPLE[0], 2))
    p.append(line(390, 300, 390, 223, PURPLE[0], 1.2))
    p.append(f'<path d="M 446 300 C 500 270, 520 240, 534 218" fill="none" '
             f'stroke="{PURPLE[0]}" stroke-width="1.6" stroke-dasharray="6 5" '
             f'marker-end="url(#arrow-purple)"/>')

    p.append(line(120, 215, 248, 215, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(552, 215, 680, 215, TEAL[0], 2, dashed=True, marker="arrow-teal"))
    p.append(line(285, 100, 520, 100, ORANGE[0], 1.4, dashed=True, marker="arrow-orange"))
    p.append(text(402, 94, "奖励模型进入 LLM 对齐", 8.5, ORANGE[3], 600, "middle"))

    p.append(text(375, 408, "本文提供奖励模型，PPO 提供策略优化；两者在 InstructGPT 汇合", 10, BODY, 600, "middle"))
    p.append(footer("DPO 用同一偏好似然直接优化策略，去掉显式奖励模型与 RL", 445))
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
    write("fig01-problem-space.svg", fig01_problem_space())
    write("fig02-three-loops.svg", fig02_three_loops())
    write("fig03-preference-signal.svg", fig03_preference_signal())
    write("fig04-reward-model.svg", fig04_reward_model())
    write("fig05-query-annealing.svg", fig05_query_annealing())
    write("fig06-results-map.svg", fig06_results_map())
    write("fig07-ablation.svg", fig07_ablation())
    write("fig08-cost.svg", fig08_cost())
    write("fig09-lineage.svg", fig09_lineage())


if __name__ == "__main__":
    main()
