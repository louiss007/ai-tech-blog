#!/usr/bin/env python3
"""Generate the seventeen diagrams for the Dream-RSI article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import re
import unicodedata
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
NAVY = ("#1e3a8a", "#eef2ff", "#c7d2fe", "#172554")
PINK = ("#be185d", "#fdf2f8", "#fbcfe8", "#831843")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None, sw=1):
    stroke_attr = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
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
        ("arrow-navy", NAVY[0]),
        ("arrow-pink", PINK[0]),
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
    {text(width / 2, 40, title, 21, INK, 700, "middle")}
    {text(width / 2, 65, subtitle, 11.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 9.6, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2, step=17):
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


def pill(p, x, y, w, h, label, color, size=9.4, bold=600):
    p.append(rect(x, y, w, h, color[1], color[2], rx=h / 2))
    p.append(text(x + w / 2, y + h / 2 + 3.5, label, size, color[3], bold, "middle"))


def display_width(value: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in value)


def wrap_text(value: str, max_width: int = 52) -> list[str]:
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9%./+\-]*|.", value)
    lines: list[str] = []
    cur = ""
    cur_width = 0
    for token in tokens:
        tw = display_width(token)
        if token.isspace():
            if cur:
                cur += token
                cur_width += tw
            continue
        if cur_width + tw > max_width and cur.strip():
            lines.append(cur.rstrip())
            cur = token
            cur_width = tw
        else:
            cur += token
            cur_width += tw
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


def para(p, x, y, value, width=46, size=10.2, color=BODY, step=16):
    for i, ln in enumerate(wrap_text(value, width)):
        p.append(text(x, y + i * step, ln, size, color, 500))


def chart_frame(p, x, y, w, h, ymin, ymax, ticks=4, fmt="{:.2f}"):
    p.append(rect(x, y, w, h, "#ffffff", "#e2e8f0", rx=4))
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 6, yy + 3, fmt.format(v), 8.2, MUTED, 400, "end"))
    p.append(line(x, y, x, y + h, LINE, 1.2))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.2))


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


def bar(p, x, ybase, w, h, color, rx=2):
    p.append(rect(x, ybase - h, w, h, color, None, rx=rx))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 540
    p = [header(w, h, "Dream-RSI：三层循环，只改探索策略",
                "线上探索 → 回放世界 → 做梦改进；模型、评估器、执行接口全程固定")]

    card(p, 50, 110, 300, 120, "1  线上探索",
         ["当前策略 π_t 驱动固定的发现 agent",
          "在真实环境展开一棵发现树",
          "记录每个节点的尝试与分数"], BLUE)
    card(p, 400, 110, 300, 120, "2  回放世界",
         ["发现树沉淀为可复用的模拟器池",
          "历史 H_t = H_{t-1} + {T_t}",
          "每个节点结果都可重放"], TEAL)
    card(p, 225, 330, 300, 120, "3  做梦改进",
         ["M 个候选策略在历史树里重放",
          "快速得到质量—成本反馈",
          "最好的版本部署到下一轮"], PURPLE)

    # cycle arrows
    p.append(line(352, 170, 396, 170, BLUE[0], 2.4, marker="arrow-blue"))
    p.append(polyline([(550, 234), (550, 290), (378, 290), (378, 326)], TEAL[0], 2.4, marker="arrow-teal"))
    p.append(polyline([(372, 326), (372, 290), (200, 290), (200, 236)], PURPLE[0], 2.4, marker="arrow-purple"))

    p.append(rect(40, 485, 670, 34, GRAY[1], GRAY[2], rx=8))
    p.append(text(375, 507, "固定不动：基座 agent · 评估器 · 执行接口 · 模型权重",
                  10.2, GRAY[3], 600, "middle"))

    return "".join(p) + footer(
        "只有探索策略的代码在变；对象层的候选生成仍由固定 agent 完成。", 470)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 500
    p = [header(w, h, "探索策略的两难",
                "固定策略便宜但不学习；在线优化能学，但每次评估都要长 rollout")]

    card(p, 40, 110, 310, 210, "固定探索策略",
         ["优点：便宜、稳定、可解释",
          "缺点：不会从历史里学习",
          "搜索空间变大后，容易把算力",
          "投到没有产出的方向",
          "代表：AlphaEvolve / PACEvolve"], GRAY)
    card(p, 400, 110, 310, 210, "在线优化元策略",
         ["优点：能从发现反馈里调整",
          "缺点：元层反馈延迟且昂贵",
          "每次评估都要跑很长 rollout",
          "元策略空间很大，试错成本高",
          "代表：EvoX 一类 meta-evolution"], ORANGE)

    p.append(rect(120, 365, 510, 78, GREEN[1], GREEN[2], rx=10))
    p.append(text(375, 393, "Dream-RSI 在中间插入一个廉价的离线评估层",
                  12.2, GREEN[3], 700, "middle"))
    p.append(text(375, 416, "把已完成的发现树当成回放模拟器，先筛策略，再上线",
                  10.4, BODY, 500, "middle"))
    p.append(line(200, 362, 200, 324, GREEN[0], 2, marker="arrow-green"))
    p.append(line(550, 362, 550, 324, GREEN[0], 2, marker="arrow-green"))

    return "".join(p) + footer(
        "两难的实质：对象层评估是「跑一次」，元层评估是「跑很多次」。", 475)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(w, h, "发现历史作为回放模拟器",
                "同一棵记录树，不同策略走不同路径；评分只读已记录的结果")]

    # left tree
    lx, ly = 150, 135
    p.append(text(lx, 105, "一次线上探索留下的树", 11.5, INK, 700, "middle"))
    p.append(dot(lx, ly, 12, BLUE[0]))
    p.append(text(lx, ly + 4, "r", 9, WHITE, 700, "middle"))
    lvl1 = [(70, 210), (230, 210)]
    lvl2 = [(40, 290), (105, 290), (195, 290), (260, 290)]
    lvl3 = [(25, 365), (65, 365), (90, 365), (125, 365), (180, 365), (220, 365), (245, 365), (280, 365)]
    for a in lvl1:
        p.append(line(lx, ly + 12, a[0], a[1] - 10, LINE, 1.6))
        p.append(dot(a[0], a[1], 9, TEAL[0]))
    for i, a in enumerate(lvl1):
        kids = lvl2[i * 2:(i + 1) * 2]
        for b in kids:
            p.append(line(a[0], a[1] + 9, b[0], b[1] - 8, LINE, 1.4))
            p.append(dot(b[0], b[1], 8, PURPLE[0]))
    for i, b in enumerate(lvl2):
        kids = lvl3[i * 2:(i + 1) * 2]
        for c in kids:
            p.append(line(b[0], b[1] + 8, c[0], c[1] - 7, LINE, 1.2))
            p.append(dot(c[0], c[1], 7, ORANGE[0]))
    p.append(text(150, 420, "每个节点：父节点 + 工作区快照 + 分数", 9.6, MUTED, 400, "middle"))

    # right: three traversal styles
    styles = [
        ("策略 A：深挖", "沿一条分支走到很深", BLUE, [(0, 0), (0, 1), (0, 1, 0), (0, 1, 0, 0)]),
        ("策略 B：广开", "先打开多个根，再并行", TEAL, [(0, 0), (0, 1), (1, 0), (1, 1)]),
        ("策略 C：早停", "拿到够好的解就停止", ORANGE, [(0, 0), (0, 1)]),
    ]
    for si, (title, sub, color, _) in enumerate(styles):
        bx = 330 + si * 140
        p.append(text(bx + 60, 105, title, 10.6, color[3], 700, "middle"))
        p.append(text(bx + 60, 122, sub, 8.4, MUTED, 400, "middle"))
        root = (bx + 60, 155)
        p.append(dot(root[0], root[1], 9, color[0]))
        # draw a small uniform tree
        n1 = (bx + 25, 215)
        n2 = (bx + 95, 215)
        n3 = (bx + 12, 275)
        n4 = (bx + 45, 275)
        n5 = (bx + 90, 275)
        n6 = (bx + 118, 275)
        for n in (n1, n2):
            p.append(line(root[0], root[1] + 9, n[0], n[1] - 7, "#cbd5e1", 1.2))
            p.append(dot(n[0], n[1], 6.5, "#cbd5e1"))
        for par, kids in ((n1, (n3, n4)), (n2, (n5, n6))):
            for k in kids:
                p.append(line(par[0], par[1] + 7, k[0], k[1] - 6, "#cbd5e1", 1.1))
                p.append(dot(k[0], k[1], 5.5, "#cbd5e1"))
        # highlight path
        if si == 0:
            for a, b in ((root, n1), (n1, n3)):
                p.append(line(a[0], a[1] + 9, b[0], b[1] - 7, color[0], 2.4))
        elif si == 1:
            for a, b in ((root, n1), (root, n2)):
                p.append(line(a[0], a[1] + 9, b[0], b[1] - 7, color[0], 2.4))
        else:
            p.append(line(root[0], root[1] + 9, n1[0], n1[1] - 7, color[0], 2.4))

    p.append(rect(330, 330, 390, 62, GREEN[1], GREEN[2], rx=9))
    p.append(text(525, 354, "回放：读已记录节点，不重跑 agent / 评估器",
                  10.4, GREEN[3], 700, "middle"))
    p.append(text(525, 375, "一次昂贵的线上运行，资助许多廉价的 off-policy 评估",
                  9.4, BODY, 500, "middle"))

    return "".join(p) + footer(
        "回放只能评估已经记录的分支；它不能回答「从未走过的分支会怎样」。", 500)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 520
    p = [header(w, h, "三层结构：线上、回放、做梦",
                "只有探索策略代码在变；其他组件全部固定")]

    boxes = [
        (40, "① 线上探索", "当前策略 π_t 驱动固定 agent", "展开发现树，记录每个节点", "执行策略", BLUE),
        (275, "② 回放世界", "树沉淀为模拟器池", "H_t 累积历史，供反复重放", "沉淀历史", TEAL),
        (510, "③ 做梦改进", "M 个策略版本在历史树里重放", "选出最好的 π_{t+1}", "只改策略代码", PURPLE),
    ]
    for x, title, l1, l2, pill_text, color in boxes:
        p.append(rect(x, 120, 200, 128, color[1], color[2], rx=10))
        p.append(text(x + 100, 150, title, 12.6, color[3], 700, "middle"))
        p.append(text(x + 100, 180, l1, 9.2, BODY, 500, "middle"))
        p.append(text(x + 100, 202, l2, 9.2, BODY, 500, "middle"))
        p.append(rect(x + 10, 220, 180, 18, color[0], None, rx=4, opacity=0.12))
        p.append(text(x + 100, 233, pill_text, 8.8, color[3], 700, "middle"))

    p.append(line(242, 184, 270, 184, BLUE[0], 2.4, marker="arrow-blue"))
    p.append(line(477, 184, 505, 184, TEAL[0], 2.4, marker="arrow-teal"))
    p.append(polyline([(610, 252), (610, 320), (140, 320), (140, 254)], PURPLE[0], 2.2, marker="arrow-purple"))
    p.append(text(375, 340, "改进后的策略进入下一轮线上探索", 9.6, PURPLE[3], 600, "middle"))

    # fixed band
    p.append(rect(40, 365, 670, 92, GRAY[1], GRAY[2], rx=10))
    p.append(text(60, 392, "固定不动", 11.8, GRAY[3], 700))
    fixed_items = [
        ("基座 agent", "生成候选"),
        ("评估器", "打分 / 正确性"),
        ("执行接口", "工具 / 环境"),
        ("模型权重", "不训练"),
    ]
    for i, (name, sub) in enumerate(fixed_items):
        x = 70 + i * 158
        p.append(rect(x, 405, 145, 36, WHITE, GRAY[2], rx=7))
        p.append(text(x + 72, 421, name, 9.6, INK, 700, "middle"))
        p.append(text(x + 72, 435, sub, 8.2, MUTED, 400, "middle"))

    return "".join(p) + footer(
        "元层闭环发生在「策略」这一层，不是模型权重或 harness 层。", 495)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 540
    p = [header(w, h, "决策接口：根 + 叶子，批量不超过 W",
                "策略只看到已揭示的前缀；线上生成新节点，回放只揭示旧节点")]

    # tree
    root = (180, 140)
    l1 = [(100, 225), (180, 225), (260, 225)]
    l2 = [(70, 310), (120, 310), (155, 310), (205, 310), (240, 310), (285, 310)]
    p.append(dot(root[0], root[1], 14, BLUE[0]))
    p.append(text(root[0], root[1] + 4, "r", 10, WHITE, 700, "middle"))
    for a in l1:
        p.append(line(root[0], root[1] + 14, a[0], a[1] - 10, LINE, 1.8))
        p.append(dot(a[0], a[1], 10, TEAL[0]))
    for i, a in enumerate(l1):
        kids = l2[i * 2:(i + 1) * 2]
        for b in kids:
            p.append(line(a[0], a[1] + 10, b[0], b[1] - 9, LINE, 1.5))
            p.append(dot(b[0], b[1], 9, PURPLE[0]))

    # highlight eligible leaves
    for b in l2:
        p.append(dot(b[0], b[1], 14, "none", BLUE[0], 2))
    p.append(dot(root[0], root[1], 19, "none", BLUE[0], 2))
    p.append(text(180, 375, "A(T) = {根} ∪ {所有叶子}", 10.2, BLUE[3], 700, "middle"))

    # batch callout
    p.append(rect(355, 120, 360, 150, BLUE[1], BLUE[2], rx=10))
    p.append(text(375, 148, "一个批量动作 C", 12.2, BLUE[3], 700))
    p.append(text(375, 172, "C ⊆ A(T)，|C| ≤ W", 13, BODY, 600))
    p.append(text(375, 198, "同时决定：往哪里继续 + 并行几个", 9.6, BODY, 500))
    p.append(text(375, 220, "W 个 worker，每个跑一个生成—评估请求", 9.6, BODY, 500))

    # workers
    for i in range(3):
        x = 380 + i * 110
        p.append(rect(x, 300, 95, 62, WHITE, BLUE[2], rx=8))
        p.append(text(x + 47, 322, f"worker {i+1}", 9.4, BLUE[3], 700, "middle"))
        p.append(text(x + 47, 342, "生成 + 评估", 8.6, MUTED, 400, "middle"))
    p.append(polyline([(535, 272), (535, 285), (420, 285), (420, 296)], BLUE[0], 1.8, marker="arrow-blue"))

    p.append(rect(355, 400, 360, 82, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(375, 426, "线上 vs 离线", 10.8, ORANGE[3], 700))
    p.append(text(375, 448, "线上：选中节点长出新的子节点（随机）", 9.4, BODY, 500))
    p.append(text(375, 468, "离线：只返回已记录的子节点（确定）", 9.4, BODY, 500))

    return "".join(p) + footer(
        "同一套接口，两种状态转移；这让回放成为可比较的离线评估。", 515)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 540
    p = [header(w, h, "一次外层迭代：线上跑一轮，离线改策略",
                "选择规则保证回放分数不更差，但不保证线上任务分数不更差")]

    # top online row
    p.append(rect(30, 105, 690, 82, BLUE[1], BLUE[2], rx=10))
    p.append(text(48, 128, "线上 rollout", 11.6, BLUE[3], 700))
    p.append(text(48, 150, "π_t 驱动发现 agent，跑最多 K1 轮", 9.6, BODY, 500))
    p.append(text(48, 170, "得到树 T_t，追加进历史 H_t = H_{t-1} ∪ {T_t}", 9.6, BODY, 500))
    # mini tree
    p.append(dot(600, 125, 8, BLUE[0]))
    for dx, dy in ((575, 160), (600, 165), (625, 160)):
        p.append(line(600, 133, dx, dy - 6, LINE, 1.2))
        p.append(dot(dx, dy, 6, TEAL[0]))

    # offline row
    p.append(rect(30, 215, 690, 150, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(48, 240, "离线：构造 M 个策略版本，在全部历史树上重放", 11.6, PURPLE[3], 700))
    # version boxes
    for i in range(4):
        x = 55 + i * 105
        p.append(rect(x, 258, 92, 42, WHITE, PURPLE[2], rx=7))
        p.append(text(x + 46, 276, f"π_t^{i}", 9.6, PURPLE[3], 700, "middle"))
        p.append(text(x + 46, 292, "当前" if i == 0 else "候选", 8.2, MUTED, 400, "middle"))
    p.append(text(480, 276, "× 历史树 T_1 … T_t", 10.2, BODY, 600))
    p.append(text(480, 296, "× 预算偏好 ρ ∈ {0, .25, .5, .75, 1}", 9.6, BODY, 500))
    p.append(text(55, 330, "每个组合得到一条质量—成本曲线 → 回放分数 V^m", 9.6, BODY, 500))
    p.append(text(55, 350, "取平均，选出 m* = argmax V^m", 9.6, BODY, 500))

    # bottom deploy
    p.append(rect(170, 405, 410, 66, GREEN[1], GREEN[2], rx=10))
    p.append(text(375, 430, "π_{t+1} = π_t^{m*}  部署到下一轮线上", 11.8, GREEN[3], 700, "middle"))
    p.append(text(375, 452, "当前策略也在候选里，所以 V^{m*} ≥ V^0（回放口径）", 9.4, BODY, 500, "middle"))
    p.append(line(375, 368, 375, 400, GREEN[0], 2.2, marker="arrow-green"))
    p.append(polyline([(720, 290), (735, 290), (735, 438), (585, 438)], GREEN[0], 1.6, dashed=True, marker="arrow-green"))

    return "".join(p) + footer(
        "注意：单调性是对 H_t 上的平均回放分数说的，不是对线上任务分数说的。", 510)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 500
    p = [header(w, h, "回放目标：质量—成本 Pareto 前沿 + 并行惩罚",
                "V = 前沿下归一化面积 − λ × 平均「顺序轮数 / 调用数」")]

    # left chart
    cx, cy, cw, ch = 70, 120, 330, 260
    p.append(text(cx + cw / 2, 102, "质量—成本前沿", 11.4, INK, 700, "middle"))
    chart_frame(p, cx, cy, cw, ch, 0, 1, 4, "{:.1f}")
    p.append(text(cx + cw / 2, cy + ch + 32, "调用次数 →", 9.4, MUTED, 500, "middle"))
    p.append(text(cx - 40, cy + ch / 2, "质量", 9.4, MUTED, 500, "middle"))

    # points
    pts = [(40, 0.28), (95, 0.52), (160, 0.68), (230, 0.80), (300, 0.88)]
    # shade area
    poly = [(cx + 8, cy + ch)] + [(cx + x, ypos(cy, ch, 0, 1, y)) for x, y in pts] + [(cx + pts[-1][0], cy + ch)]
    p.append(f'<polygon points="{" ".join(f"{x:.1f},{y:.1f}" for x,y in poly)}" fill="{BLUE[0]}" opacity="0.10"/>')
    for i, (x, y) in enumerate(pts):
        px, py = cx + x, ypos(cy, ch, 0, 1, y)
        if i:
            lx, ly = cx + pts[i - 1][0], ypos(cy, ch, 0, 1, pts[i - 1][1])
            p.append(line(lx, ly, px, ly, BLUE[0], 1.4, dashed=True))
            p.append(line(px, ly, px, py, BLUE[0], 1.4, dashed=True))
        p.append(dot(px, py, 5.5, BLUE[0]))
        p.append(text(px + 6, py - 7, f"ρ={[0, .25, .5, .75, 1][i]}", 7.6, MUTED, 500))

    # right penalty
    rx, ry = 470, 120
    p.append(text(rx + 120, 102, "并行惩罚", 11.4, INK, 700, "middle"))
    bars = [("完全串行", 1.0, RED), ("部分并行", 0.45, ORANGE), ("满批并行", 0.10, GREEN)]
    base = ry + 230
    for i, (label, val, color) in enumerate(bars):
        x = rx + i * 84
        bh = val * 180
        bar(p, x, base, 54, bh, color[0])
        p.append(text(x + 27, base - bh - 7, f"{val:.2f}", 9, INK, 700, "middle"))
        p.append(text(x + 27, base + 16, label, 8.4, MUTED, 500, "middle"))
    p.append(line(rx, base, rx + 250, base, LINE, 1.4))
    p.append(text(rx + 125, base + 42, "轮数 / 调用数（越低越并行）", 8.8, MUTED, 500, "middle"))

    return "".join(p) + footer(
        "第一项奖励「少调用、高质量」；第二项防止策略退化成一次只跑一个。", 470)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 520
    p = [header(w, h, "代码即策略：可检查、可复现、可部署",
                "策略开发 agent 读回放轨迹，改写一段 prefix-only 的 Python 代码")]

    # code box
    p.append(rect(35, 105, 360, 290, "#0f172a", None, rx=10))
    p.append(text(55, 130, "OptimalPolicy.solve", 10.8, "#93c5fd", 700))
    lines = [
        "def solve(self, question, budget=None):",
        "    question.reset()",
        "    while not _budget_done(...):",
        "        prefix = question.observed()",
        "        batch = select_batch(prefix, ...)",
        "        if not batch: break",
        "        question.probe_batch(batch, ...)",
        "    return finalize_result(...)",
    ]
    for i, ln in enumerate(lines):
        p.append(text(55, 158 + i * 24, ln.replace(" ", " "), 9.2, "#e2e8f0", 400))
    p.append(text(55, 372, "只改 select_batch 及其辅助函数", 8.8, "#94a3b8", 500))

    # right loop
    steps = [
        ("回放轨迹 + 分数", "看哪些决策有效、哪些失败反复", BLUE),
        ("策略开发 agent", "识别模式，改写代码", PURPLE),
        ("同一批历史树", "重放新版本，确定性地比较", TEAL),
        ("最好版本部署", "替换线上策略文件", GREEN),
    ]
    for i, (title, sub, color) in enumerate(steps):
        y = 110 + i * 78
        p.append(rect(430, y, 285, 60, color[1], color[2], rx=8))
        p.append(text(448, y + 24, title, 10.6, color[3], 700))
        p.append(text(448, y + 44, sub, 8.6, BODY, 500))
        if i < 3:
            p.append(line(572, y + 60, 572, y + 74, color[0], 1.8, marker=f"arrow-{['blue','purple','teal'][i]}"))

    p.append(rect(35, 415, 680, 58, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(55, 438, "硬约束：只能看已揭示的前缀", 10.4, ORANGE[3], 700))
    p.append(text(55, 458, "不能偷看未揭示分数、真实最优解、硬编码获胜节点 id、绝对分数阈值。", 9.2, BODY, 500))

    return "".join(p) + footer(
        "代码策略让「改了什么」变成可 diff 的文本，而不是不可解释的直觉。", 500)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 520
    p = [header(w, h, "9 个任务、4 个领域、一个受控基线",
                "共享同一起点；从第二轮起，只有 Dream-RSI 更新探索策略")]

    cols = [
        ("算法工程", ["Lasso（Pro）", "Lasso（Flash）"], BLUE),
        ("GPU kernel", ["VGG16", "LayerNorm", "ConvDiv", "ConvMax"], TEAL),
        ("数学优化", ["Sum–Difference", "Autocorrelation", "Circle Packing"], ORANGE),
        ("Harness", ["Terminal-Bench 2.1"], PURPLE),
    ]
    for ci, (name, tasks, color) in enumerate(cols):
        x = 30 + ci * 175
        p.append(rect(x, 105, 160, 250, color[1], color[2], rx=10))
        p.append(text(x + 80, 132, name, 11.8, color[3], 700, "middle"))
        for ti, task in enumerate(tasks):
            ty = 155 + ti * 44
            p.append(rect(x + 12, ty, 136, 32, WHITE, color[2], rx=6))
            p.append(text(x + 80, ty + 21, task, 9.0, BODY, 600, "middle"))
        count = "1 个任务 · 2 个基座" if ci == 0 else f"{len(tasks)} 个任务"
        p.append(text(x + 80, 340, count, 8.6, MUTED, 500, "middle"))

    # baseline split
    p.append(rect(80, 390, 590, 85, GRAY[1], GRAY[2], rx=10))
    p.append(text(100, 416, "同一个起点：相同的发现 agent、评估器、初始化、每轮预算、起始策略",
                  9.8, GRAY[3], 700))
    p.append(rect(110, 432, 250, 30, WHITE, GRAY[2], rx=6))
    p.append(text(235, 452, "Recursive Fixed：策略不变", 9.2, GRAY[3], 600, "middle"))
    p.append(rect(390, 432, 250, 30, GREEN[1], GREEN[2], rx=6))
    p.append(text(515, 452, "Dream-RSI：回放更新策略", 9.2, GREEN[3], 600, "middle"))

    return "".join(p) + footer(
        "这个设计隔离的是「策略更新」的贡献，不是「多轮递归」本身的贡献。", 495)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 660
    p = [header(w, h, "GPU kernel：效率和效果各自改善",
                "VGG16 / LayerNorm 是「同性能、更少代数」；ConvDiv / ConvMax 是「相近预算、更高分数」")]

    # shared legend
    p.append(line(250, 88, 285, 88, BLUE[0], 2.4))
    p.append(text(292, 92, "Dream-RSI", 9.0, BODY, 600))
    p.append(line(390, 88, 425, 88, GRAY[0], 2.4, dashed=True))
    p.append(text(432, 92, "Recursive Fixed", 9.0, BODY, 600))

    panels = [
        ("VGG16", "2.43× 更少代数达到可比性能",
         [0.36, 0.40, 0.47, 0.50, 0.52, 0.53], [0, .14, .30, .48, .66, .86],
         [0.36, 0.38, 0.42, 0.46, 0.50, 0.53], [0, .22, .42, .62, .82, 1.0], 0.55, BLUE),
        ("LayerNorm", "1.79× 更少代数达到可比性能",
         [0.98, 1.02, 1.08, 1.11, 1.14, 1.15], [0, .14, .30, .48, .66, .86],
         [0.98, 1.00, 1.04, 1.09, 1.12, 1.15], [0, .22, .42, .62, .82, 1.0], 1.18, BLUE),
        ("ConvDiv", "2.09× 更高分数（相近预算）",
         [0.45, 0.50, 0.62, 0.85, 1.40, 1.90], [0, .2, .4, .6, .8, 1.0],
         [0.45, 0.48, 0.55, 0.65, 0.70, 0.72], [0, .2, .4, .6, .8, 1.0], 2.1, ORANGE),
        ("ConvMax", "1.44× 更高分数（相近预算）",
         [0.22, 0.24, 0.28, 0.35, 0.40, 0.44], [0, .2, .4, .6, .8, 1.0],
         [0.22, 0.23, 0.25, 0.27, 0.28, 0.29], [0, .2, .4, .6, .8, 1.0], 0.48, ORANGE),
    ]
    for pi, (name, note, dream, dream_x, fixed, fixed_x, ymax, color) in enumerate(panels):
        px = 45 + (pi % 2) * 355
        py = 112 + (pi // 2) * 255
        pw, ph = 300, 185
        p.append(text(px + pw / 2, py + 4, name, 11.6, INK, 700, "middle"))
        p.append(text(px + pw / 2, py + 20, note, 8.8, color[3], 600, "middle"))
        cx, cy = px + 30, py + 35
        chart_frame(p, cx, cy, pw - 35, ph, 0, ymax, 3, "{:.2f}")
        # curves
        for series, xs, col, dash in ((dream, dream_x, color[0], False), (fixed, fixed_x, GRAY[0], True)):
            points = []
            for xf, v in zip(xs, series):
                x = cx + xf * (pw - 45)
                y = ypos(cy, ph, 0, ymax, v)
                points.append((x, y))
            p.append(polyline(points, col, 2.4, dashed=dash))
            for x, y in points:
                p.append(dot(x, y, 2.8, col))
        p.append(text(cx + (pw - 35) / 2, cy + ph + 20, "发现代数 →", 8.0, MUTED, 400, "middle"))

    return "".join(p) + footer(
        "曲线为示意，数值与论文图 3 的终值和倍数一致；纵轴是性能（1/ms）。", 628)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 500
    p = [header(w, h, "数学优化：一胜一平一负",
                "Sum–Difference 小幅领先；Circle Packing 并列；Autocorrelation 低于 SimpleTES 与固定基线")]

    panels = [
        ("Sum–Difference ↑", [1.144047, 1.143975, 1.145427], 1.1430, 1.1460, "{:.6f}",
         ["Fixed", "SimpleTES", "Dream"], [GRAY, BLUE, GREEN]),
        ("Autocorrelation ↓", [1.456001, 1.453675, 1.456375], 1.4530, 1.4570, "{:.6f}",
         ["Fixed", "SimpleTES", "Dream"], [GRAY, BLUE, RED]),
        ("Circle Packing ↑", [2.635983, 2.635983, 2.635983], 2.6350, 2.6365, "{:.6f}",
         ["Fixed", "SimpleTES", "Dream"], [GRAY, BLUE, GREEN]),
    ]
    for pi, (name, vals, ymin, ymax, fmt, labels, colors) in enumerate(panels):
        px = 30 + pi * 245
        py = 110
        pw, ph = 215, 240
        p.append(text(px + pw / 2, py - 8, name, 11.2, INK, 700, "middle"))
        cx, cy = px + 25, py + 12
        chart_frame(p, cx, cy, pw - 30, ph, ymin, ymax, 3, fmt)
        base = cy + ph
        bw = 36
        for i, (v, col) in enumerate(zip(vals, colors)):
            bx = cx + 28 + i * 52
            bh = (v - ymin) / (ymax - ymin) * ph
            bar(p, bx, base, bw, max(3, bh), col[0])
            p.append(text(bx + bw / 2, base - bh - 6, fmt.format(v), 7.6, INK, 700, "middle"))
            p.append(text(bx + bw / 2, base + 14, labels[i], 7.6, MUTED, 500, "middle"))
        if pi == 1:
            p.append(text(px + pw / 2, py + ph + 42, "越低越好", 8.6, RED[3], 600, "middle"))
        elif pi == 2:
            p.append(text(px + pw / 2, py + ph + 42, "三者并列最强", 8.6, GREEN[3], 600, "middle"))
        else:
            p.append(text(px + pw / 2, py + ph + 42, "Dream 小幅领先", 8.6, GREEN[3], 600, "middle"))

    return "".join(p) + footer(
        "纵轴从各自下界截断以显示微小差异；论文摘要的「两胜/平」正对应：Sum 超过、Circle 匹配、AutoCorr 未超过。", 455)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 540
    p = [header(w, h, "Lasso：平均数更好，但逐数据集看是混合的",
                "Pro 的平均改进主要由 RCV1 驱动；另外五个数据集反而更慢")]

    # left: average runtime (horizontal bars)
    p.append(text(200, 100, "六个留出集平均运行时间（ms）", 10.8, INK, 700, "middle"))
    rows = [
        ("Fixed · Pro", 3587.1, 550, GRAY),
        ("Dream · Pro", 2931.0, 317, GREEN),
        ("Fixed · Flash", 2516.7, 3200, GRAY),
        ("Dream · Flash", 2350.6, 1879, GREEN),
    ]
    maxv = 3800
    for i, (name, val, calls, color) in enumerate(rows):
        y = 140 + i * 70
        bh = val / maxv * 185
        p.append(text(28, y + 15, name, 9.2, BODY, 600))
        p.append(rect(120, y, bh, 22, color[0], None, rx=4))
        p.append(text(126 + bh, y + 15, f"{val:,.1f} ms", 8.8, INK, 700))
        p.append(text(120, y + 38, f"{calls} calls", 8.0, MUTED, 400))
    p.append(text(120, 415, "条长 = 平均运行时间；下方 = 发现 agent 调用次数", 7.8, MUTED, 400))

    # right: deltas
    p.append(text(545, 100, "逐数据集 Δ（Dream − Fixed，Pro）", 10.4, INK, 700, "middle"))
    ds = [("Gisette", 979.2), ("RCV1", -4934.1), ("DNA", 8.4), ("Leukemia", 4.1), ("Colon", 1.9), ("Duke", 4.1)]
    zero = 235
    p.append(line(390, zero, 720, zero, LINE, 1.2))
    maxabs = 5000
    for i, (name, d) in enumerate(ds):
        x = 400 + i * 52
        bh = abs(d) / maxabs * 95
        if d >= 0:
            p.append(rect(x, zero - bh, 34, bh, RED[0], None, rx=2))
            p.append(text(x + 17, zero - bh - 6, f"+{d:,.0f}", 7.2, RED[3], 700, "middle"))
        else:
            p.append(rect(x, zero, 34, bh, GREEN[0], None, rx=2))
            p.append(text(x + 17, zero + bh + 12, f"{d:,.0f}", 7.2, GREEN[3], 700, "middle"))
        p.append(text(x + 17, zero + 135, name, 7.2, MUTED, 500, "middle"))
    p.append(text(560, 122, "↑ 更慢", 8.0, RED[3], 600))
    p.append(text(650, 122, "↓ 更快", 8.0, GREEN[3], 600))

    p.append(rect(30, 445, 690, 48, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(48, 466, "读法：RCV1 一个数据集的 −4.9k ms 抵消了另外五个数据集的小幅退化。",
                  9.6, ORANGE[3], 700))
    p.append(text(48, 484, "「平均更好」不等于「每个实例都更好」；最坏情况敏感的场景要单看逐数据集。",
                  9.2, BODY, 500))

    return "".join(p) + footer(
        "数值取自论文表 4 / 图 4；Flash 在 6 个数据集中的 5 个上变快，Pro 只在 RCV1 上变快。", 520)


# ------------------------------------------------------------------ fig13
def fig13():
    w, h = 750, 490
    p = [header(w, h, "Harness 优化：从 0.7247 到 0.8090",
                "Terminal-Bench 2.1，89 个任务，每个任务独立跑两次")]

    # left step chart
    p.append(text(220, 100, "发现过程中的 best-so-far", 10.8, INK, 700, "middle"))
    cx, cy, cw, ch = 70, 120, 320, 200
    chart_frame(p, cx, cy, cw, ch, 0.71, 0.82, 3, "{:.2f}")
    pts = [(0, 0.7247), (8, 0.780), (14, 0.780), (22, 0.791), (30, 0.791), (40, 0.802), (52, 0.8090), (60, 0.8090)]
    poly = [(cx + x / 60 * cw, ypos(cy, ch, 0.71, 0.82, y)) for x, y in pts]
    p.append(polyline(poly, GREEN[0], 2.4))
    p.append(text(cx + 8, ypos(cy, ch, 0.71, 0.82, 0.7247) - 8, "seed 0.7247", 8.2, MUTED, 500))
    p.append(text(cx + cw - 8, ypos(cy, ch, 0.71, 0.82, 0.8090) - 8, "0.8090", 8.6, GREEN[3], 700, "end"))
    p.append(text(cx + cw / 2, cy + ch + 24, "发现代数 →", 8.6, MUTED, 400, "middle"))

    # right bars
    p.append(text(575, 100, "全套对比", 10.8, INK, 700, "middle"))
    bars = [("CC", 0.75, GRAY), ("TK", 0.7247, GRAY), ("MH", 0.79, BLUE), ("Dream", 0.8090, GREEN)]
    base = 330
    for i, (name, v, color) in enumerate(bars):
        x = 430 + i * 62
        bh = (v - 0.70) / 0.12 * 180
        bar(p, x, base, 44, bh, color[0], rx=3)
        p.append(text(x + 22, base - bh - 7, f"{v:.4f}", 7.6, INK, 700, "middle"))
        p.append(text(x + 22, base + 15, name, 8.2, MUTED, 600, "middle"))
    p.append(line(420, base, 720, base, LINE, 1.4))
    p.append(text(570, base + 36, "CC=Claude Code  TK=Terminus-Kira  MH=Meta-Harness", 7.4, MUTED, 400, "middle"))

    p.append(rect(30, 395, 690, 45, RED[1], RED[2], rx=8))
    p.append(text(48, 416, "边界：没有固定策略对照。额外跑一次完整搜索估计超过 10 万美元，",
                  9.4, RED[3], 700))
    p.append(text(48, 433, "因此无法把 +8.4 分严格归因于「策略更新」还是「多轮搜索」本身。",
                  9.0, BODY, 500))

    return "".join(p) + footer(
        "和 Meta-Harness 的 0.79 相比高 1.9 个百分点，但搜索预算/协议并未对齐。", 470)


# ------------------------------------------------------------------ fig14
def fig14():
    w, h = 750, 470
    p = [header(w, h, "消融：多世界有用，但「指导」不如「重放」",
                "两组分析都在 ConvDiv 上；没有多 seed 与误差棒")]

    # left: history accumulation
    p.append(text(195, 100, "全部历史 vs 只用当前轮", 10.8, INK, 700, "middle"))
    bars = [("全部历史", 1.90, "786 calls", GREEN), ("当前轮", 1.59, "430 calls", GRAY)]
    base = 330
    for i, (name, v, sub, color) in enumerate(bars):
        x = 100 + i * 110
        bh = v / 2.0 * 210
        bar(p, x, base, 70, bh, color[0], rx=4)
        p.append(text(x + 35, base - bh - 8, f"{v:.2f}", 10.4, INK, 700, "middle"))
        p.append(text(x + 35, base - 12, sub, 8.0, WHITE, 700, "middle"))
        p.append(text(x + 35, base + 16, name, 8.8, BODY, 600, "middle"))
    p.append(line(80, base, 310, base, LINE, 1.4))
    p.append(text(195, 370, "性能 ↑", 8.4, MUTED, 500, "middle"))

    # right: guidance schematic
    p.append(text(550, 100, "加入语义指导后，两者都下降", 10.8, INK, 700, "middle"))
    groups = [("固定基线", 150, GRAY), ("Dream-RSI", 230, GREEN)]
    base2 = 330
    for gi, (name, val, color) in enumerate(groups):
        x = 410 + gi * 150
        # no guidance
        bh = val / 240 * 210
        bar(p, x, base2, 48, bh, color[0], rx=3)
        p.append(text(x + 24, base2 - bh - 7, "无指导", 7.8, MUTED, 600, "middle"))
        # with guidance (lower)
        bh2 = bh * 0.72
        p.append(rect(x + 58, base2 - bh2, 48, bh2, color[0], None, rx=3, opacity=0.45))
        p.append(text(x + 82, base2 - bh2 - 7, "加指导 ↓", 7.8, RED[3], 700, "middle"))
        p.append(text(x + 53, base2 + 16, name, 8.6, BODY, 600, "middle"))
    p.append(line(390, base2, 710, base2, LINE, 1.4))

    p.append(rect(30, 395, 690, 42, BLUE[1], BLUE[2], rx=8))
    p.append(text(48, 416, "论文解释：显式方向性指导可能约束探索；回放保留完整树结构，保留了更多可选性。",
                  9.2, BLUE[3], 600))
    p.append(text(48, 432, "注意：两张图都是示意图；左图数值来自表 2，右图只画方向。", 8.6, MUTED, 400))

    return "".join(p) + footer(
        "多世界与多算力还没完全解耦；语义指导的下降也没有给出具体数值。", 458)


# ------------------------------------------------------------------ fig15
def fig15():
    w, h = 750, 540
    p = [header(w, h, "探索行为的演化：先省算力，平台期再扩张",
                "ConvDiv 上九轮递归执行；分数上升时减少尝试，停滞时重新加码")]

    rounds = [f"E{i}" for i in range(9)]
    scores = [0.427, 0.625, 0.855, 1.403, 1.488, 1.499, 1.770, 1.880, 1.898]
    attempts = [110, 110, 87, 80, 50, 92, 80, 91, 86]

    # top line
    p.append(text(375, 98, "轮内最好分数", 10.8, INK, 700, "middle"))
    cx, cy, cw, ch = 70, 115, 610, 150
    chart_frame(p, cx, cy, cw, ch, 0, 2.0, 4, "{:.1f}")
    pts = [(cx + i / 8 * cw, ypos(cy, ch, 0, 2.0, v)) for i, v in enumerate(scores)]
    p.append(polyline(pts, BLUE[0], 2.2))
    for i, (x, y) in enumerate(pts):
        p.append(dot(x, y, 3.4, BLUE[0]))
        p.append(text(x, cy + ch + 14, rounds[i], 8.0, MUTED, 500, "middle"))
        p.append(text(x, y - 8, f"{scores[i]:.3f}", 7.2, INK, 600, "middle"))

    # bottom bars
    p.append(text(375, 315, "每轮评估尝试数", 10.8, INK, 700, "middle"))
    bx, by, bw, bh = 70, 335, 610, 130
    p.append(line(bx, by + bh, bx + bw, by + bh, LINE, 1.2))
    maxa = 120
    for i, v in enumerate(attempts):
        x = bx + i * (bw / 9) + 12
        hbar = v / maxa * bh
        color = GREEN if v <= 60 else (ORANGE if v <= 90 else BLUE)
        bar(p, x, by + bh, 40, hbar, color[0], rx=2)
        p.append(text(x + 20, by + bh - hbar - 6, str(v), 8.0, INK, 700, "middle"))
        p.append(text(x + 20, by + bh + 14, rounds[i], 8.0, MUTED, 500, "middle"))
    p.append(text(bx + 235, by + 5, "110 → 50：节省算力", 8.8, GREEN[3], 700))
    p.append(text(bx + 440, by + 5, "平台期后回到 ~90", 8.8, ORANGE[3], 700))

    return "".join(p) + footer(
        "数值来自论文图 7；这是单任务、单次运行的行为观察，不是统计结论。", 510)


# ------------------------------------------------------------------ fig16
def fig16():
    w, h = 750, 540
    p = [header(w, h, "相关工作版图：历史从「上下文」变成「可执行模拟器」",
                "横轴：改进对象；纵轴：历史用法")]

    x0, y0, x1, y1 = 90, 110, 710, 420
    p.append(line(x0, y1, x1, y1, LINE, 1.4))
    p.append(line(x0, y0, x0, y1, LINE, 1.4))
    p.append(text((x0 + x1) / 2, y1 + 30, "对象层  →  元层", 10.4, MUTED, 600, "middle"))
    midy = (y0 + y1) / 2
    p.append(
        f'<text x="{x0 - 24}" y="{midy}" font-size="9.6" fill="{MUTED}" '
        f'font-weight="600" text-anchor="middle" '
        f'transform="rotate(-90 {x0 - 24} {midy})">'
        f'{esc("上下文 / 记忆  →  可执行模拟器")}</text>'
    )

    # quadrant guides
    p.append(line((x0 + x1) / 2, y0, (x0 + x1) / 2, y1, GRID, 1))
    p.append(line(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, GRID, 1))

    items = [
        ("AlphaEvolve", 160, 370, BLUE),
        ("OpenEvolve", 210, 345, BLUE),
        ("PACEvolve", 150, 320, BLUE),
        ("DeltaEvolve", 300, 360, TEAL),
        ("MLEvolve", 330, 335, TEAL),
        ("EvoX", 560, 345, ORANGE),
        ("Meta-Harness", 600, 300, ORANGE),
        ("Dream-RSI", 600, 170, GREEN),
    ]
    for name, x, y, color in items:
        p.append(rect(x - 55, y - 14, 110, 28, color[1], color[2], rx=14))
        p.append(text(x, y + 4, name, 8.6, color[3], 700, "middle"))

    p.append(text(200, 430, "历史 = 上下文 / 记忆 / 训练数据", 9.2, MUTED, 500, "middle"))
    p.append(text(570, 430, "历史 = 可重放的评估环境", 9.2, GREEN[3], 700, "middle"))

    return "".join(p) + footer(
        "Dream-RSI 的位置：元层 + 可执行回放。它既不是对象层进化，也不是把历史当 prompt。", 505)


# ------------------------------------------------------------------ fig17
def fig17():
    w, h = 750, 500
    p = [header(w, h, "证据边界：三档结论",
                "绿色：论文支持；黄色：有条件支持；红色：尚未建立")]

    cols = [
        ("已支持", GREEN, [
            "8 个科学任务上，回放分数不低于固定基线",
            "kernel：2.43× / 1.79× 更少代数",
            "kernel：2.09× / 1.44× 更高分数",
            "harness：0.7247 → 0.8090",
            "ConvDiv：全历史 1.90 > 当前轮 1.59",
            "ConvDiv：回放优于语义指导",
            "策略学到「先省后扩」的节奏",
        ]),
        ("部分支持", ORANGE, [
            "「更高效」因任务而异：数学一胜一平一负",
            "Lasso Pro 平均更好，但 5/6 数据集更慢",
            "跨领域：9 任务，主模型单一",
            "「第一个元层 RSI 闭环」是新颖性主张",
            "「scalable」缺 W/B/T 的 scaling 曲线",
        ]),
        ("尚未建立", RED, [
            "线上单调性：只保证回放分数",
            "超出已实现搜索空间的泛化",
            "wall-clock / 美元节省",
            "方差与多 seed",
            "harness 的固定策略对照",
            "与 SimpleTES 的 compute-matched 比较",
            "对象层能力提升 / 长期复利",
        ]),
    ]
    for ci, (title, color, items) in enumerate(cols):
        x = 20 + ci * 240
        p.append(rect(x, 95, 225, 320, color[1], color[2], rx=10))
        p.append(text(x + 112, 125, title, 13.2, color[3], 700, "middle"))
        yy = 155
        for item in items:
            lines = wrap_text(item, 21)
            for li, ln in enumerate(lines):
                if li == 0:
                    p.append(dot(x + 16, yy - 3, 2.6, color[0], WHITE, 1))
                p.append(text(x + 26, yy, ln, 8.6, BODY, 500))
                yy += 14
            yy += 10

    p.append(rect(30, 432, 690, 28, GRAY[1], GRAY[2], rx=7))
    p.append(text(375, 451, "最关键的两条：回放分数单调 ≠ 线上分数单调；已实现空间 ≠ 全部搜索空间。",
                  9.0, GRAY[3], 600, "middle"))

    return "".join(p) + footer(
        "本图把论文的结论按证据强度重排；不是论文原图。", 478)


FIGURES = [
    ("fig01-loop", fig01),
    ("fig02-dilemma", fig02),
    ("fig03-replay-world", fig03),
    ("fig04-three-layers", fig04),
    ("fig05-interface", fig05),
    ("fig06-online-offline", fig06),
    ("fig07-objective", fig07),
    ("fig08-policy-code", fig08),
    ("fig09-tasks", fig09),
    ("fig10-kernel", fig10),
    ("fig11-math", fig11),
    ("fig12-lasso", fig12),
    ("fig13-harness", fig13),
    ("fig14-ablation", fig14),
    ("fig15-behavior", fig15),
    ("fig16-landscape", fig16),
    ("fig17-boundary", fig17),
]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, func in FIGURES:
        path = IMG_DIR / f"{name}.svg"
        path.write_text(func(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
