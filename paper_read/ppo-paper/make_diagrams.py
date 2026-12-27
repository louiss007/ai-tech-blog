#!/usr/bin/env python3
"""Generate the six diagrams for the PPO paper-reading article.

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


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10.5):
    return circle(x, y - 4, 2.6, color) + text(x + 10, y, value, size, BODY)


# ---------------------------------------------------------------- figures
def fig01_problem_space():
    """Three method families and the gap PPO tries to fill."""
    w, h = 750, 430
    p = [header(
        w, h,
        "PPO 要补的缺口",
        "TRPO 的稳定与数据效率，一阶优化的简单与通用",
    )]

    cards = [
        (130, "Vanilla PG", "实现最简单", ORANGE, [
            "每个样本只更新一次",
            "同一轨迹多步更新会崩",
            "步长敏感，更新易过大",
            "数据效率与鲁棒性差",
        ]),
        (375, "TRPO", "信任域最稳", BLUE, [
            "KL 硬约束 + 共轭梯度",
            "二阶近似，实现复杂",
            "每轮都要解约束问题",
            "不兼容 dropout / 参数共享",
        ]),
        (620, "DQN", "离散动作强", PURPLE, [
            "需要离散动作空间",
            "连续控制表现差",
            "函数逼近下理论解释弱",
            "与策略梯度是另一条线",
        ]),
    ]

    for cx, name, tag, color, rows in cards:
        p.append(rect(cx - 105, 92, 210, 246, "#ffffff", GRID, 12))
        p.append(rect(cx - 105, 92, 210, 4, color[0], None, 2))
        p.append(text(cx, 122, name, 14, color[3], 700, "middle"))
        p.append(text(cx, 142, tag, 10, MUTED, 400, "middle"))
        p.append(line(cx - 88, 158, cx + 88, 158, GRID, 1))

        for i, row in enumerate(rows):
            y = 184 + i * 32
            p.append(bullet(cx - 84, y, row, color[0], 10))

    # bottom target band
    p.append(rect(60, 356, 630, 48, BLUE[1], BLUE[2], 10))
    p.append(text(375, 376, "PPO 的目标", 10, MUTED, 600, "middle"))
    p.append(text(375, 394, "一阶梯度  ·  多轮 minibatch  ·  近似信任域", 13, BLUE[3], 700, "middle"))

    p.append(footer("论文要在三者之间取一个工程上更好的平衡点", 424))
    return "".join(p)


def fig02_clip_curves():
    """L_CLIP as a function of the probability ratio, for A > 0 and A < 0."""
    w, h = 750, 470
    p = [header(
        w, h,
        "裁剪目标到底裁了什么",
        "ε = 0.2；r = 1 是旧策略，r 偏离越远，更新越大",
    )]

    eps = 0.2

    p.append(
        '<defs>'
        '<clipPath id="clip-left"><rect x="80" y="120" width="290" height="255"/></clipPath>'
        '<clipPath id="clip-right"><rect x="430" y="120" width="290" height="255"/></clipPath>'
        '</defs>'
    )

    def panel(x0, y0, pw, ph, ymin, ymax, title, color, advantage, clip_id):
        out = []
        out.append(rect(x0 - 15, y0 - 26, pw + 30, ph + 64, "#ffffff", GRID, 10))
        out.append(text(x0 + pw / 2, y0 - 8, title, 11.5, color[3], 700, "middle"))

        def px(r):
            return x0 + r / 2.0 * pw

        def py(v):
            return y0 + (ymax - v) / (ymax - ymin) * ph

        # grid + axes
        for v in (-1.5, -1.0, -0.5, 0.0, 0.5, 1.0, 1.5):
            if ymin - 0.01 <= v <= ymax + 0.01:
                out.append(line(x0, py(v), x0 + pw, py(v), GRID, 1))
                out.append(text(x0 - 8, py(v) + 3.5, f"{v:.1f}", 8, MUTED, 400, "end"))
        out.append(line(x0, py(0), x0 + pw, py(0), LINE, 1.6))
        out.append(line(x0, y0, x0, y0 + ph, LINE, 1.6))
        out.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.6))

        # vertical markers
        for r, label in ((1 - eps, "1-ε"), (1.0, "1"), (1 + eps, "1+ε")):
            out.append(line(px(r), y0, px(r), y0 + ph, LINE, 1.2, dashed=True))
            out.append(text(px(r), y0 + ph + 16, label, 8.5, MUTED, 600, "middle"))
        out.append(text(x0 + pw / 2, y0 + ph + 32, "概率比 r", 9.5, BODY, 600, "middle"))

        # curves
        raw_pts, clip_pts = [], []
        steps = 201
        for i in range(steps):
            r = 2.0 * i / (steps - 1)
            raw = advantage * r
            clipped = advantage * max(1 - eps, min(1 + eps, r))
            val = min(raw, clipped)
            raw_pts.append(f"{px(r):.2f},{py(raw):.2f}")
            clip_pts.append(f"{px(r):.2f},{py(val):.2f}")

        out.append(f'<g clip-path="url(#{clip_id})">')
        out.append(polyline(" ".join(raw_pts), GRAY[0], 1.6, dashed=True))
        out.append(polyline(" ".join(clip_pts), color[0], 3.0))
        out.append(circle(px(1), py(advantage), 4.5, "#ffffff", color[0], 2))
        out.append("</g>")
        return out

    p.extend(panel(80, 120, 290, 255, -0.15, 1.45,
                   "A > 0：截断向上偏离", BLUE, 1.0, "clip-left"))
    p.extend(panel(430, 120, 290, 255, -1.45, 0.15,
                   "A < 0：截断向下偏离", ORANGE, -1.0, "clip-right"))

    # annotations
    p.append(text(305, 150, "r > 1+ε 后不再奖励", 8.5, BLUE[3], 600, "end"))
    p.append(text(440, 370, "r < 1-ε 后不再奖励", 8.5, ORANGE[3], 600))
    p.append(pill(278, 422, 194, 22, "实线 L_CLIP  ·  虚线 r·A", GRAY, 9))

    p.append(footer("取 min 的结果是未裁剪目标的悲观下界：只忽略有利方向的越界，保留不利方向的惩罚", 460))
    return "".join(p)


def fig03_algorithm_loop():
    """One PPO iteration: sample, estimate advantages, optimize K epochs, sync."""
    w, h = 750, 430
    p = [header(
        w, h,
        "PPO 的一轮迭代",
        "N 个 actor 各采 T 步，NT 条数据被复用 K 个 epoch",
    )]

    boxes = [
        (60, 108, 250, 82, "1  采样", "N 个 actor 用 π_old 各跑 T 步", BLUE),
        (440, 108, 250, 82, "2  估计优势", "GAE(γ, λ) 得到 Â_1 … Â_T", TEAL),
        (440, 262, 250, 82, "3  优化替代目标", "K 个 epoch，minibatch M ≤ NT", ORANGE),
        (60, 262, 250, 82, "4  同步旧策略", "θ_old ← θ，然后丢弃数据重采", PURPLE),
    ]
    for x, y, bw, bh, title, sub, color in boxes:
        p.append(rect(x, y, bw, bh, "#ffffff", color[2], 10))
        p.append(rect(x, y, 5, bh, color[0], None, 2))
        p.append(text(x + 18, y + 30, title, 12.5, color[3], 700))
        p.append(text(x + 18, y + 54, sub, 9.5, BODY))

    # clockwise arrows
    p.append(line(310, 149, 432, 149, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(565, 190, 565, 254, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(line(440, 303, 318, 303, ORANGE[0], 2.2, marker="arrow-orange"))
    p.append(line(185, 262, 185, 198, PURPLE[0], 2.2, marker="arrow-purple"))

    # center note
    p.append(rect(312, 188, 126, 70, BLUE[1], BLUE[2], 10))
    p.append(text(375, 212, "同一批 NT 数据", 9.5, BLUE[3], 700, "middle"))
    p.append(text(375, 231, "复用 K 次", 9.5, BLUE[3], 700, "middle"))
    p.append(text(375, 249, "M ≤ NT", 8.5, MUTED, 600, "middle"))

    # objective strip
    p.append(rect(70, 366, 610, 32, GRAY[1], GRAY[2], 8))
    p.append(text(375, 387, "L = L_CLIP − c1·L_VF + c2·S[π]", 12, INK, 600, "middle"))

    p.append(footer("每轮只采一次数据；K 个 epoch 都在这批数据上做梯度上升", 420))
    return "".join(p)


def fig04_table1_scores():
    """Normalized scores from Table 1."""
    w, h = 750, 540
    p = [header(
        w, h,
        "Table 1：替代目标的归一化分数",
        "7 个 MuJoCo 任务 × 3 seeds × 1M 步，共 21 次运行",
    )]

    rows = [
        ("无裁剪、无惩罚", -0.39, RED),
        ("裁剪 ε = 0.1", 0.76, BLUE),
        ("裁剪 ε = 0.2", 0.82, BLUE),
        ("裁剪 ε = 0.3", 0.70, BLUE),
        ("自适应 KL，d_targ = 0.003", 0.68, TEAL),
        ("自适应 KL，d_targ = 0.01", 0.74, TEAL),
        ("自适应 KL，d_targ = 0.03", 0.71, TEAL),
        ("固定 KL，β = 0.3", 0.62, PURPLE),
        ("固定 KL，β = 1", 0.71, PURPLE),
        ("固定 KL，β = 3", 0.72, PURPLE),
        ("固定 KL，β = 10", 0.69, PURPLE),
    ]

    x0, x1 = 300, 700
    lo, hi = -0.5, 0.9
    y_start, step, bh = 102, 36, 22

    def px(v):
        return x0 + (v - lo) / (hi - lo) * (x1 - x0)

    # grid
    for v in (-0.5, 0.0, 0.5, 0.9):
        p.append(line(px(v), 90, px(v), 500, GRID, 1))
        p.append(text(px(v), 516, f"{v:.1f}", 9, MUTED, 400, "middle"))
    p.append(line(x0, 500, x1, 500, LINE, 1.4))

    for i, (label, value, color) in enumerate(rows):
        y = y_start + i * step
        p.append(text(282, y + 15, label, 9.5, BODY, 400, "end"))
        left = px(min(0, value))
        width = abs(px(value) - px(0))
        p.append(rect(left, y, max(width, 2), bh, color[1], color[2], 5))
        p.append(rect(left, y, max(width, 2), bh, color[0], None, 5))
        # value label
        vx = px(value) + (6 if value >= 0 else -6)
        anchor = "start" if value >= 0 else "end"
        weight = 700 if value == 0.82 else 600
        p.append(text(vx, y + 16, f"{value:.2f}", 10, color[3], weight, anchor))

    p.append(footer("随机策略 = 0，当时最好结果 = 1；负分来自 HalfCheetah 上比随机策略还差", 532))
    return "".join(p)


def fig05_atari_wins():
    """Atari wins under two scoring metrics."""
    w, h = 750, 430
    p = [header(
        w, h,
        "Atari：两种计分口径下的胜场",
        "49 个游戏，3 次试验平均后逐游戏比较",
    )]

    def axis(x0, y0, pw, ph):
        out = []
        for v in (0, 10, 20, 30, 40, 49):
            y = y0 + ph - v / 49 * ph
            out.append(line(x0, y, x0 + pw, y, GRID, 1))
            out.append(text(x0 - 8, y + 3, str(v), 8.5, MUTED, 400, "end"))
        out.append(line(x0, y0, x0, y0 + ph, LINE, 1.4))
        out.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.4))
        return out

    # group 1
    p.append(text(200, 104, "全部训练期的平均奖励", 11, INK, 700, "middle"))
    p.append(text(200, 120, "偏向学得快", 8.5, MUTED, 400, "middle"))
    p.extend(axis(110, 145, 180, 200))
    g1 = [("A2C", 1, GRAY, 125), ("ACER", 18, ORANGE, 185), ("PPO", 30, BLUE, 245)]
    for label, value, color, x in g1:
        bh = value / 49 * 200
        p.append(rect(x, 345 - bh, 42, bh, color[1], color[2], 4))
        p.append(rect(x, 345 - bh, 42, bh, color[0], None, 4))
        p.append(text(x + 21, 337 - bh, str(value), 11, color[3], 700, "middle"))
        p.append(text(x + 21, 363, label, 9, BODY, 600, "middle"))

    # group 2
    p.append(text(555, 104, "最后 100 episode 的平均奖励", 11, INK, 700, "middle"))
    p.append(text(555, 120, "偏向最终性能", 8.5, MUTED, 400, "middle"))
    p.extend(axis(430, 145, 250, 200))
    g2 = [("A2C", 1, GRAY, 448), ("ACER", 28, ORANGE, 503), ("PPO", 19, BLUE, 558), ("Tie", 1, GRAY, 613)]
    for label, value, color, x in g2:
        bh = value / 49 * 200
        p.append(rect(x, 345 - bh, 38, bh, color[1], color[2], 4))
        p.append(rect(x, 345 - bh, 38, bh, color[0], None, 4))
        p.append(text(x + 19, 337 - bh, str(value), 11, color[3], 700, "middle"))
        p.append(text(x + 19, 363, label, 9, BODY, 600, "middle"))

    p.append(pill(280, 390, 160, 22, "PPO 更偏“学得快”", BLUE, 9))
    p.append(footer("样本复杂度：PPO 30 胜；最终性能：ACER 28 胜，PPO 19 胜", 420))
    return "".join(p)


def fig06_lineage():
    """PPO's position in the policy-optimization lineage."""
    w, h = 750, 430
    p = [header(
        w, h,
        "PPO 的位置：从 TRPO 到 RLHF",
        "实线是论文本身的方法脉络，虚线是论文之后的影响",
    )]

    nodes = [
        (90, "2015", "TRPO", "KL 硬约束\n二阶优化", BLUE),
        (245, "2016", "GAE", "优势估计\n降低方差", TEAL),
        (400, "2017", "PPO", "裁剪概率比\n一阶 + 多轮", BLUE),
        (555, "2022", "RLHF", "InstructGPT\nPPO 做偏好优化", ORANGE),
        (690, "2023-24", "DPO / GRPO", "绕过或改造\n策略优化", PURPLE),
    ]

    # timeline
    p.append(line(50, 228, 720, 228, LINE, 2))
    for x, year, name, desc, color in nodes:
        highlight = name == "PPO"
        p.append(circle(x, 228, 10 if highlight else 7,
                        color[0] if highlight else "#ffffff",
                        color[0], 2.5))
        p.append(text(x, 208, year, 9, MUTED, 600, "middle"))
        box_y = 118 if name in ("TRPO", "PPO", "DPO / GRPO") else 272
        box_h = 76
        p.append(rect(x - 54, box_y, 108, box_h,
                      color[1] if not highlight else color[0],
                      color[0], 10))
        p.append(text(x, box_y + 25, name, 13,
                      color[3] if not highlight else "#ffffff", 700, "middle"))
        lines = desc.split("\n")
        for i, row in enumerate(lines):
            p.append(text(x, box_y + 46 + i * 15, row, 8.5,
                          BODY if not highlight else "#dbeafe", 400, "middle"))
        # connector
        if box_y < 228:
            p.append(line(x, 194, x, 218, color[0], 1.4, marker="arrow-" + {
                "BLUE": "blue", "TEAL": "teal", "ORANGE": "orange",
                "PURPLE": "purple", "RED": "red", "GRAY": "gray",
            }[color_name(color)]))
        else:
            p.append(line(x, 272, x, 238, color[0], 1.4, marker="arrow-" + {
                "BLUE": "blue", "TEAL": "teal", "ORANGE": "orange",
                "PURPLE": "purple", "RED": "red", "GRAY": "gray",
            }[color_name(color)]))

    # phase brackets
    p.append(line(90, 102, 400, 102, BLUE[0], 1.6))
    p.append(text(245, 96, "论文本身：替代目标的演化", 9, BLUE[3], 600, "middle"))
    p.append(line(420, 102, 700, 102, ORANGE[0], 1.6, dashed=True))
    p.append(text(560, 96, "论文之后：成为 RLHF 的默认起点", 9, ORANGE[3], 600, "middle"))

    p.append(footer("PPO 不是终点：DPO 去掉显式奖励模型，GRPO 去掉价值网络", 420))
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
    write("fig02-clip-curves.svg", fig02_clip_curves())
    write("fig03-algorithm-loop.svg", fig03_algorithm_loop())
    write("fig04-table1-scores.svg", fig04_table1_scores())
    write("fig05-atari-wins.svg", fig05_atari_wins())
    write("fig06-lineage.svg", fig06_lineage())


if __name__ == "__main__":
    main()
