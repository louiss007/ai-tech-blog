#!/usr/bin/env python3
"""Generate the seven diagrams for the DPO paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01_pipeline():
    """RLHF's two-stage loop vs DPO's one-stage classification."""
    w, h = 750, 500
    p = [header(
        w, h,
        "RLHF 的两段式与 DPO 的一步式",
        "DPO 把“奖励建模 + RL”压成“对策略做一次分类”",
    )]

    # RLHF band
    p.append(rect(40, 92, 670, 166, "#ffffff", GRID, 12))
    p.append(text(62, 116, "RLHF：显式奖励模型 + RL 循环", 11.5, ORANGE[3], 700))
    boxes = [
        (70, "SFT", "监督微调\n得到 π_SFT", BLUE),
        (285, "奖励建模", "Bradley-Terry\n拟合 r_φ", ORANGE),
        (500, "PPO", "采样 + 优势\n+ 价值网络", PURPLE),
    ]
    for x, name, sub, color in boxes:
        p.append(rect(x, 138, 170, 88, "#ffffff", color[2], 10))
        p.append(rect(x, 138, 5, 88, color[0], None, 2))
        p.append(text(x + 16, 166, name, 13, color[3], 700))
        for i, row in enumerate(sub.split("\n")):
            p.append(text(x + 16, 190 + i * 18, row, 9.5, BODY))
    p.append(line(240, 182, 277, 182, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(455, 182, 492, 182, ORANGE[0], 2.2, marker="arrow-orange"))

    # sampling loop
    p.append(line(585, 226, 585, 252, PURPLE[0], 1.8, dashed=True,
                  marker="arrow-purple"))
    p.append(line(585, 252, 370, 252, PURPLE[0], 1.8, dashed=True))
    p.append(line(370, 252, 370, 230, PURPLE[0], 1.8, dashed=True,
                  marker="arrow-purple"))
    p.append(text(478, 270, "训练循环中反复采样", 9, PURPLE[3], 600, "middle"))

    # DPO band
    p.append(rect(40, 300, 670, 150, "#ffffff", GRID, 12))
    p.append(text(62, 324, "DPO：离线偏好数据 + 分类损失", 11.5, BLUE[3], 700))
    dboxes = [
        (70, "偏好数据集", "成对比较\n(x, y_w, y_l)", TEAL),
        (285, "DPO 损失", "对策略做\nlogistic 回归", BLUE),
        (500, "策略 π_θ", "隐式奖励\nr̂ = β log(π/π_ref)", GREEN),
    ]
    for x, name, sub, color in dboxes:
        p.append(rect(x, 348, 170, 84, "#ffffff", color[2], 10))
        p.append(rect(x, 348, 5, 84, color[0], None, 2))
        p.append(text(x + 16, 376, name, 13, color[3], 700))
        for i, row in enumerate(sub.split("\n")):
            p.append(text(x + 16, 400 + i * 17, row, 9.5, BODY))
    p.append(line(240, 390, 277, 390, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(line(455, 390, 492, 390, BLUE[0], 2.2, marker="arrow-blue"))

    # crossed-out labels
    p.append(text(375, 288, "没有单独奖励模型 · 没有 RL 循环", 9.5, RED[3], 600, "middle"))

    p.append(footer("DPO 仍然需要参考模型 π_ref；被省掉的是显式奖励模型和训练中的采样", 482))
    return "".join(p)


def fig02_derivation():
    """The four-step derivation from the KL objective to the DPO loss."""
    w, h = 750, 620
    p = [header(
        w, h,
        "推导链：从 KL 目标到分类损失",
        "关键不是近似，而是换变量；配分函数在成对相减时消掉",
    )]

    rows = [
        ("1", "KL 约束的奖励最大化", "max E[r] − β·KL(π || π_ref)", "起点：和 PPO 同一个目标", BLUE),
        ("2", "最优策略有闭式解", "π_r = (1/Z)·π_ref·exp(r/β)", "Gibbs 不等式：KL 最小在两者相等", TEAL),
        ("3", "把奖励反解出来", "r = β·log(π_r/π_ref) + β·log Z", "奖励和策略是一一对应的", ORANGE),
        ("4", "代入 Bradley-Terry", "p* = σ(β·log π*/π_ref 之差)", "两个 log Z 相减，正好抵消", PURPLE),
        ("5", "对策略做最大似然", "L_DPO = −E log σ(隐式奖励之差)", "得到二分类式的 DPO 损失", GREEN),
    ]

    y0, step = 96, 96
    for i, (num, title, formula, note, color) in enumerate(rows):
        y = y0 + i * step
        p.append(rect(56, y, 638, 72, "#ffffff", color[2], 10))
        p.append(circle(84, y + 36, 15, color[1], color[0], 2))
        p.append(text(84, y + 41, num, 12, color[3], 700, "middle"))
        p.append(text(112, y + 27, title, 12, color[3], 700))
        p.append(text(112, y + 50, formula, 11, INK, 600))
        p.append(text(560, y + 27, note, 8.5, MUTED, 400, "end"))
        p.append(text(560, y + 46, "", 8.5, MUTED, 400, "end"))
        if i < len(rows) - 1:
            p.append(line(84, y + 72, 84, y + step - 4, LINE, 1.6,
                          marker="arrow-gray"))

    p.append(footer("前四步是精确的变量替换；近似发生在用参数化策略和有限数据去拟合时", 604))
    return "".join(p)


def fig03_gradient():
    """What the DPO gradient does, and why the weight matters."""
    w, h = 750, 440
    p = [header(
        w, h,
        "DPO 的梯度在做什么",
        "提高好回答、压低差回答，并按“模型排错了多少”加权",
    )]

    # pair box
    p.append(rect(55, 105, 150, 90, TEAL[1], TEAL[2], 10))
    p.append(text(130, 132, "一个偏好对", 12, TEAL[3], 700, "middle"))
    p.append(text(130, 156, "y_w  ≻  y_l", 13, INK, 700, "middle"))
    p.append(text(130, 178, "同一个 prompt x", 8.5, MUTED, 400, "middle"))

    # implicit reward box
    p.append(rect(255, 105, 190, 90, BLUE[1], BLUE[2], 10))
    p.append(text(350, 130, "隐式奖励差", 12, BLUE[3], 700, "middle"))
    p.append(text(350, 154, "r̂(y_w) − r̂(y_l)", 12, INK, 700, "middle"))
    p.append(text(350, 177, "r̂ = β log(πθ/π_ref)", 9, MUTED, 400, "middle"))

    # weight box
    p.append(rect(495, 105, 200, 90, ORANGE[1], ORANGE[2], 10))
    p.append(text(595, 130, "动态权重", 12, ORANGE[3], 700, "middle"))
    p.append(text(595, 154, "σ(r̂(y_l) − r̂(y_w))", 12, INK, 700, "middle"))
    p.append(text(595, 177, "排错越多，权重越大", 9, MUTED, 400, "middle"))

    p.append(line(207, 150, 247, 150, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(line(447, 150, 487, 150, BLUE[0], 2.2, marker="arrow-blue"))

    # policy update
    p.append(rect(255, 235, 440, 78, "#ffffff", GRID, 10))
    p.append(text(475, 260, "策略更新方向", 11, INK, 700, "middle"))
    p.append(text(475, 283, "∇ log πθ(y_w) − ∇ log πθ(y_l)", 11, BODY, 600, "middle"))
    p.append(text(475, 302, "上升好回答的对数概率，下降差回答的对数概率", 8.5, MUTED, 400, "middle"))
    p.append(line(350, 197, 350, 227, ORANGE[0], 2.0, marker="arrow-orange"))
    p.append(line(595, 197, 595, 227, ORANGE[0], 2.0, marker="arrow-orange"))

    # beta strip
    p.append(rect(55, 340, 640, 42, GRAY[1], GRAY[2], 8))
    p.append(text(375, 358, "β 的双重角色", 10, GRAY[3], 700, "middle"))
    p.append(text(375, 375, "控制隐式奖励的尺度，也控制允许偏离 π_ref 的程度", 9, BODY, 400, "middle"))

    p.append(footer("这里的“奖励”不是单独的网络，而是策略相对参考模型的对数比", 426))
    return "".join(p)


def fig04_frontier():
    """Schematic reward-KL frontier, redrawn from the paper's Figure 2."""
    w, h = 750, 510
    p = [header(
        w, h,
        "reward–KL 前沿：越靠左上越好",
        "示意图，据论文 Figure 2 重绘；曲线不按逐点数据精确复现",
    )]

    x0, y0, pw, ph = 95, 105, 585, 335

    def px(v):
        return x0 + v * pw

    def py(v):
        return y0 + (1 - v) * ph

    # grid
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        p.append(line(x0, py(v), x0 + pw, py(v), GRID, 1))
        p.append(text(x0 - 10, py(v) + 3, f"{v:.2f}", 8.5, MUTED, 400, "end"))
    for v in (0.0, 0.25, 0.5, 0.75, 1.0):
        p.append(line(px(v), y0, px(v), y0 + ph, GRID, 1))
        p.append(text(px(v), y0 + ph + 16, f"{v:.2f}", 8.5, MUTED, 400, "middle"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.5))
    p.append(line(x0, y0, x0, y0 + ph, LINE, 1.5))
    p.append(text(x0 + pw / 2, y0 + ph + 32, "KL(πθ || π_ref)", 10, BODY, 600, "middle"))
    p.append(
        f'<text x="40" y="{y0 + ph / 2}" font-size="10" fill="{BODY}" '
        f'font-weight="600" text-anchor="middle" '
        f'transform="rotate(-90 40 {y0 + ph / 2})">奖励</text>'
    )

    # curves: x in [0.03, 0.95], y from 0.15 up
    def curve(points, color, width=3, dashed=False):
        coords = " ".join(f"{px(x):.1f},{py(y):.1f}" for x, y in points)
        return polyline(coords, color[0], width, dashed=dashed)

    dpo = [(0.03, 0.22), (0.10, 0.44), (0.20, 0.62), (0.33, 0.76),
           (0.48, 0.84), (0.62, 0.87), (0.78, 0.88), (0.93, 0.87)]
    ppo_gt = [(0.03, 0.20), (0.10, 0.38), (0.20, 0.53), (0.33, 0.64),
              (0.48, 0.71), (0.62, 0.74), (0.78, 0.75), (0.93, 0.74)]
    ppo = [(0.03, 0.18), (0.10, 0.33), (0.20, 0.46), (0.33, 0.56),
           (0.48, 0.62), (0.62, 0.65), (0.78, 0.66), (0.93, 0.65)]
    unlike = [(0.03, 0.16), (0.10, 0.28), (0.20, 0.38), (0.33, 0.44),
              (0.48, 0.47), (0.62, 0.48), (0.78, 0.46), (0.93, 0.43)]
    pref = [(0.03, 0.14), (0.07, 0.19), (0.12, 0.21), (0.18, 0.22)]

    p.append(curve(unlike, GRAY, 2.0, dashed=True))
    p.append(curve(ppo, ORANGE, 2.4))
    p.append(curve(ppo_gt, PURPLE, 2.4))
    p.append(curve(dpo, BLUE, 3.4))
    p.append(curve(pref, TEAL, 2.2, dashed=True))
    p.append(circle(px(0.18), py(0.22), 3.5, TEAL[0]))

    # labels
    p.append(text(px(0.74), py(0.91), "DPO", 11, BLUE[3], 700))
    p.append(text(px(0.74), py(0.77), "PPO-GT", 10, PURPLE[3], 600))
    p.append(text(px(0.74), py(0.68), "PPO", 10, ORANGE[3], 600))
    p.append(text(px(0.74), py(0.49), "Unlikelihood", 9, GRAY[3], 600))
    p.append(text(px(0.19), py(0.245), "Preferred-FT", 8.5, TEAL[3], 600))

    p.append(pill(520, 92, 150, 22, "左上 = 同 KL 更高奖励", BLUE, 8.5))
    p.append(footer("论文结论：DPO 在整个 KL 区间取得最高奖励，甚至优于能访问真实奖励的 PPO-GT", 496))
    return "".join(p)


def fig05_benchmarks():
    """Three benchmark numbers, each with its own metric."""
    w, h = 750, 470
    p = [header(
        w, h,
        "三组关键数字，三种评测口径",
        "TL;DR 与 OOD 用 GPT-4 胜率；人类研究是另一组头对头比较",
    )]

    def panel(x, title, sub):
        out = [rect(x, 92, 206, 310, "#ffffff", GRID, 10)]
        out.append(text(x + 103, 117, title, 11, INK, 700, "middle"))
        out.append(text(x + 103, 136, sub, 8.5, MUTED, 400, "middle"))
        return out

    def bars(x, base_y, values, labels, colors, maxv, ph=190):
        out = []
        n = len(values)
        bw = 34 if n <= 2 else 26
        gap = 16
        total = n * bw + (n - 1) * gap
        start = x + (206 - total) / 2
        for i, (v, lab, color) in enumerate(zip(values, labels, colors)):
            bx = start + i * (bw + gap)
            bh = v / maxv * ph
            out.append(rect(bx, base_y - bh, bw, bh, color[1], color[2], 4))
            out.append(rect(bx, base_y - bh, bw, bh, color[0], None, 4))
            out.append(text(bx + bw / 2, base_y - bh - 7, f"{v:g}", 9.5, color[3], 700, "middle"))
            out.append(text(bx + bw / 2, base_y + 15, lab, 8, BODY, 600, "middle"))
        return out

    # panel 1: TL;DR
    p.extend(panel(48, "TL;DR 摘要", "GPT-4 胜率，温度 0"))
    p.extend(bars(48, 345, [61, 57], ["DPO", "PPO"], [BLUE, ORANGE], 70))

    # panel 2: OOD
    p.extend(panel(272, "CNN/DM 分布外", "GPT-4 胜率，对照参考摘要"))
    p.extend(bars(272, 345, [36, 31, 26, 23],
                  ["D0", "D.25", "P0", "P.25"],
                  [BLUE, BLUE, ORANGE, ORANGE], 45))
    p.append(text(375, 392, "D = DPO，P = PPO；数字为采样温度", 7.5, MUTED, 400, "middle"))

    # panel 3: human
    p.extend(panel(496, "人类头对头", "DPO 胜过 PPO 的比例"))
    p.extend(bars(496, 345, [58, 42], ["DPO", "PPO"], [BLUE, ORANGE], 70))

    p.append(pill(250, 412, 250, 22, "三组数字口径不同，不能横向相加", GRAY, 9))
    p.append(footer("TL;DR 61% 对 57%；分布外 0.36 对 0.26；人类 58% 对 42%", 452))
    return "".join(p)


def fig06_human():
    """Human study: method win rates under humans and two GPT-4 prompts."""
    w, h = 750, 490
    p = [header(
        w, h,
        "人类研究与 GPT-4 评审的一致性",
        "TL;DR 摘要，三个方法分别与 PPO 温度 0 比较",
    )]

    # legend
    p.append(circle(205, 98, 5, BLUE[0]))
    p.append(text(215, 102, "人类", 9, BODY, 600))
    p.append(circle(285, 98, 5, TEAL[0]))
    p.append(text(295, 102, "GPT-4 简单提示", 9, BODY, 600))
    p.append(circle(420, 98, 5, ORANGE[0]))
    p.append(text(430, 102, "GPT-4 简洁提示", 9, BODY, 600))

    x0, y0, ph = 110, 350, 220
    # y grid 0..100
    for v in (0, 20, 40, 60, 80, 100):
        y = y0 - v / 100 * ph
        p.append(line(x0, y, 660, y, GRID, 1))
        p.append(text(x0 - 10, y + 3, str(v), 8.5, MUTED, 400, "end"))
    p.append(line(x0, y0, 660, y0, LINE, 1.4))
    p.append(line(x0, y0 - ph, x0, y0, LINE, 1.4))

    groups = [
        ("DPO", [58, 47, 54], [BLUE, TEAL, ORANGE], 180),
        ("SFT", [43, 27, 32], [BLUE, TEAL, ORANGE], 375),
        ("PPO-1", [17, 13, 12], [BLUE, TEAL, ORANGE], 570),
    ]
    bw, gap = 34, 10
    for name, vals, colors, cx in groups:
        start = cx - (3 * bw + 2 * gap) / 2
        for i, (v, color) in enumerate(zip(vals, colors)):
            bx = start + i * (bw + gap)
            bh = v / 100 * ph
            p.append(rect(bx, y0 - bh, bw, bh, color[1], color[2], 4))
            p.append(rect(bx, y0 - bh, bw, bh, color[0], None, 4))
            p.append(text(bx + bw / 2, y0 - bh - 6, str(v), 9, color[3], 700, "middle"))
        p.append(text(cx, y0 + 18, name, 10, INK, 700, "middle"))

    p.append(text(375, 392, "胜率（%）", 9, BODY, 600, "middle"))

    # agreement strip
    p.append(rect(60, 412, 630, 44, GRAY[1], GRAY[2], 8))
    p.append(text(375, 430, "GPT-4 与人类一致率（DPO / SFT / PPO-1）", 9, GRAY[3], 700, "middle"))
    p.append(text(375, 447, "简单 70/77/86 · 简洁 67/79/85 · 人–人 65/—/87", 8.5, BODY, 400, "middle"))

    p.append(footer("论文结论：GPT-4 与人类的一致率，通常和人类评审员之间的一致率相当", 480))
    return "".join(p)


def fig07_lineage():
    """DPO's position: method variants, industrial adoption, and later RL."""
    w, h = 750, 460
    p = [header(
        w, h,
        "DPO 的位置：从 RLHF 到偏好优化工具箱",
        "实线是论文的方法脉络，虚线是论文之后的采用与演化",
    )]

    p.append(line(55, 230, 700, 230, LINE, 2))

    nodes = [
        (95, "2022", "RLHF", "InstructGPT\nSFT + RM + PPO", ORANGE, 118),
        (250, "2023", "DPO", "闭式重参数化\n分类损失", BLUE, 118),
        (415, "2023–24", "变体", "IPO / KTO\nORPO / SimPO", PURPLE, 118),
        (565, "2024", "工业采用", "Zephyr / Tulu 2\nLlama 3 / Qwen2", TEAL, 118),
        (680, "2024–25", "在线 RL 回归", "迭代 DPO / GRPO\nRLVR", RED, 288),
    ]

    for x, year, name, desc, color, box_y in nodes:
        highlight = name == "DPO"
        p.append(circle(x, 230, 10 if highlight else 7,
                        color[0] if highlight else "#ffffff", color[0], 2.5))
        if box_y < 230:
            p.append(text(x - 16, 214, year, 9, MUTED, 600, "end"))
        else:
            p.append(text(x, 212, year, 9, MUTED, 600, "middle"))
        box_h = 78
        p.append(rect(x - 62, box_y, 124, box_h,
                      color[1] if not highlight else color[0], color[0], 10))
        p.append(text(x, box_y + 24, name, 11.5,
                      color[3] if not highlight else "#ffffff", 700, "middle"))
        for i, row in enumerate(desc.split("\n")):
            p.append(text(x, box_y + 45 + i * 15, row, 8,
                          BODY if not highlight else "#dbeafe", 400, "middle"))
        if box_y < 230:
            p.append(line(x, box_y + box_h, x, 220, color[0], 1.4,
                          marker="arrow-" + {
                              "BLUE": "blue", "TEAL": "teal", "ORANGE": "orange",
                              "PURPLE": "purple", "RED": "red", "GREEN": "green",
                              "GRAY": "gray",
                          }[color_name(color)]))
        else:
            p.append(line(x, box_y, x, 240, color[0], 1.4, dashed=True,
                          marker="arrow-" + {
                              "BLUE": "blue", "TEAL": "teal", "ORANGE": "orange",
                              "PURPLE": "purple", "RED": "red", "GREEN": "green",
                              "GRAY": "gray",
                          }[color_name(color)]))

    # phase brackets
    p.append(line(95, 100, 415, 100, BLUE[0], 1.6))
    p.append(text(255, 94, "方法：把偏好学习做轻", 9, BLUE[3], 600, "middle"))
    p.append(line(455, 100, 690, 100, TEAL[0], 1.6, dashed=True))
    p.append(text(572, 94, "落地：成为后训练标准组件", 9, TEAL[3], 600, "middle"))

    p.append(footer("DPO 降低了离线偏好优化的门槛；需要在线探索和可验证奖励时，RL 仍然在场", 450))
    return "".join(p)


def color_name(color):
    for name, value in (
        ("BLUE", BLUE), ("TEAL", TEAL), ("ORANGE", ORANGE),
        ("PURPLE", PURPLE), ("RED", RED), ("GREEN", GREEN), ("GRAY", GRAY),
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
    write("fig01-pipeline.svg", fig01_pipeline())
    write("fig02-derivation.svg", fig02_derivation())
    write("fig03-gradient.svg", fig03_gradient())
    write("fig04-frontier.svg", fig04_frontier())
    write("fig05-benchmarks.svg", fig05_benchmarks())
    write("fig06-human-study.svg", fig06_human())
    write("fig07-lineage.svg", fig07_lineage())


if __name__ == "__main__":
    main()
