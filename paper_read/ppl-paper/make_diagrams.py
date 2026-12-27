#!/usr/bin/env python3
"""Generate the nine diagrams for the PPL paper-reading article.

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#14532d")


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


def circle(cx, cy, r, fill, stroke=None, width=2, dashed=False):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}{dash}/>'


def ellipse(cx, cy, rx, ry, fill, stroke=None, width=2, dashed=False):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    return (
        f'<ellipse cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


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
        ("arrow-green", GREEN[0]),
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 69, subtitle, 12.5, MUTED, 400, "middle")}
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


def card(x, y, w, h, title, tag, color, rows, size=9):
    p = [rect(x, y, w, h, "#ffffff", GRID, 12)]
    p.append(rect(x, y, w, 4, color[0], None, 2))
    p.append(text(x + w / 2, y + 27, title, 12.5, color[3], 700, "middle"))
    p.append(text(x + w / 2, y + 46, tag, 9, MUTED, 600, "middle"))
    p.append(line(x + 12, y + 58, x + w - 12, y + 58, GRID, 1))
    for i, row in enumerate(rows):
        p.append(bullet(x + 16, y + 82 + i * 29, row, color[0], size))
    return "".join(p)


def box(x, y, w, h, title, sub, color, title_size=13, sub_size=9.5):
    return (
        rect(x, y, w, h, "#ffffff", color[2], 10)
        + rect(x, y, 5, h, color[0], None, 2)
        + text(x + 18, y + 31, title, title_size, color[3], 700)
        + text(x + 18, y + 54, sub, sub_size, BODY)
    )


def frame(x, y, w, h, xmax, ymax, xticks, yticks, xlabel, ylabel, xfmt=None, ymin=0):
    p = [rect(x, y, w, h, "#ffffff", GRID, 4)]
    for yt in yticks:
        yy = y + h - (yt - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 7, yy + 3.5, str(yt), 8.5, MUTED, 400, "end"))
    for xt in xticks:
        xx = x + xt / xmax * w
        p.append(line(xx, y, xx, y + h, GRID, 1))
        p.append(text(xx, y + h + 15, str(xt), 8.5, MUTED, 400, "middle"))
    p.append(line(x, y, x, y + h, LINE, 1.4))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    p.append(text(x + w / 2, y + h + 34, xlabel, 9.5, MUTED, 500, "middle"))
    p.append(
        f'<text x="{x - 34}" y="{y + h / 2}" font-size="9.5" fill="{MUTED}" '
        f'font-weight="500" text-anchor="middle" transform="rotate(-90 {x - 34} {y + h / 2})">{esc(ylabel)}</text>'
    )
    return "".join(p)


def curve(pts, x, y, w, h, xmax, ymax, color, width=2.4, dashed=False, ymin=0):
    mapped = " ".join(
        f"{x + dx / xmax * w:.1f},{y + h - (dy - ymin) / (ymax - ymin) * h:.1f}" for dx, dy in pts
    )
    return polyline(mapped, color, width, dashed)


# ---------------------------------------------------------------- figures
def fig01_problem_space():
    w, h = 750, 480
    p = [header(
        w, h,
        "三条常规路线都依赖仿真器",
        "PPL 把专家反馈降级成排序，把环境模型降级成机器人自己的日志",
    )]
    p.append(card(25, 100, 220, 198, "标准 RL", "要奖励 + 要仿真器", ORANGE, [
        "奖励函数要写对",
        "状态空间一大就难扩展",
        "群体任务难定义个体奖励",
    ]))
    p.append(card(265, 100, 220, 198, "逆强化学习", "要演示 + 要仿真器", RED, [
        "专家得会做目标行为",
        "演示未必最优",
        "每轮还要解一次 RL",
    ]))
    p.append(card(505, 100, 220, 198, "行为克隆 / 直接策略", "要轨迹或目标函数", PURPLE, [
        "缺前向模型，难规划",
        "分布外状态容易崩",
        "高维策略难搜索",
    ]))
    p.append(rect(45, 320, 660, 118, GRAY[1], GRAY[2], 12))
    p.append(text(375, 344, "PPL 的假设", 10.5, MUTED, 600, "middle"))
    p.append(text(375, 366, "专家说不出奖励，也做不出演示", 11, INK, 600, "middle"))
    p.append(text(375, 388, "但能判断两个行为谁更好", 11, BLUE[3], 700, "middle"))
    labels = ["无奖励函数", "无专家演示", "反馈是排序", "行为表示来自日志"]
    for i, label in enumerate(labels):
        p.append(pill(57 + i * 160, 400, 150, 24, label, BLUE, 8.5))
    p.append(footer("问题不是“怎么优化”，而是“优化什么的信号从哪里来”", 462))
    return "".join(p)


def fig02_ppl_loop():
    w, h = 750, 500
    p = [header(
        w, h,
        "四步循环：演示、排序、学习、自训练",
        "每轮只向专家要一次排序，机器人内部要跑很多次策略",
    )]
    p.append(text(375, 96, "初始化：先演示两个策略，由专家排序", 9.5, MUTED, 500, "middle"))
    p.append(box(50, 112, 185, 96, "1  演示", "π_t 跑 H 步，记录 SMS 日志", BLUE))
    p.append(box(282, 112, 185, 96, "2  排序", "专家比较 π_t 与存档，更新 C_t", TEAL))
    p.append(box(514, 112, 185, 96, "3  学习", "RankSVM 解 w_t；J_t(μ)=<w_t,μ>", ORANGE))
    p.append(box(282, 285, 185, 96, "4  自训练", "(1+λ)-ES 生成 π_{t+1}；F=J+αE", PURPLE))
    p.append(line(235, 160, 282, 160, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(467, 160, 514, 160, TEAL[0], 2.2, marker="arrow-teal"))
    p.append(polyline("606,208 606,333 467,333", ORANGE[0], 2.2, marker="arrow-orange"))
    p.append(polyline("282,333 142,333 142,208", PURPLE[0], 2.2, marker="arrow-purple"))
    p.append(text(606, 370, "存档：策略 Π_t / 约束 C_t", 8.5, MUTED, 500, "middle"))
    p.append(footer("排序是唯一的专家输入；回报估计只是代理目标，不是环境奖励", 470))
    return "".join(p)


def fig03_bvr():
    w, h = 750, 520
    p = [header(
        w, h,
        "行为表示 BvR：把传感器-动作流压成直方图",
        "ε-聚类在线累积 SMS；每条轨迹变成时间占比向量",
    )]
    # left: log stream
    p.append(rect(30, 96, 215, 278, "#ffffff", GRID, 10))
    p.append(text(137, 118, "机器人日志 SMS(π)", 10.5, INK, 700, "middle"))
    p.append(text(137, 136, "x_h = 传感器 + 执行器", 8.5, MUTED, 400, "middle"))
    for r in range(8):
        yy = 152 + r * 25
        for c in range(10):
            shade = "#dbeafe" if c < 8 else "#fde68a"
            p.append(rect(48 + c * 17, yy, 13, 13, shade, "#cbd5e1", 2))
        p.append(text(224, yy + 10, "x_%d" % (r + 1), 7, MUTED, 400, "end"))
    p.append(text(137, 362, "每个时间步一个 b 维向量", 8.5, MUTED, 400, "middle"))
    # arrow
    p.append(line(250, 235, 285, 235, LINE, 2, marker="arrow"))
    # middle: clustering
    p.append(rect(295, 96, 205, 278, "#ffffff", GRID, 10))
    p.append(text(397, 118, "在线 ε-聚类", 10.5, INK, 700, "middle"))
    p.append(text(397, 136, "距离 > ε 就新增一个 SMS", 8.5, MUTED, 400, "middle"))
    centers = [(340, 190), (415, 225), (370, 305)]
    dots = [(330, 180), (350, 196), (338, 205), (405, 214), (425, 230),
            (414, 240), (360, 296), (380, 312), (368, 320), (445, 180),
            (315, 260), (400, 280)]
    for cx, cy in centers:
        p.append(circle(cx, cy, 33, "none", BLUE[0], 1.5, dashed=True))
    for dx, dy in dots:
        p.append(circle(dx, dy, 3, BLUE[0], None))
    for i, (cx, cy) in enumerate(centers):
        p.append(circle(cx, cy, 5.5, "#ffffff", BLUE[0], 2))
        p.append(text(cx + 34, cy - 30, "s_%d" % (i + 1), 8.5, BLUE[3], 600))
    p.append(text(397, 362, "S 随策略探索而增长", 8.5, MUTED, 400, "middle"))
    # arrow
    p.append(line(505, 235, 540, 235, LINE, 2, marker="arrow"))
    # right: histogram
    p.append(rect(550, 96, 175, 278, "#ffffff", GRID, 10))
    p.append(text(637, 118, "行为向量 μ_π", 10.5, INK, 700, "middle"))
    p.append(text(637, 136, "每个分量 = 时间占比", 8.5, MUTED, 400, "middle"))
    p.append(line(575, 330, 705, 330, LINE, 1.2))
    heights = [46, 92, 66, 118, 38, 80]
    for i, hh in enumerate(heights):
        bx = 578 + i * 21
        p.append(rect(bx, 330 - hh, 15, hh, BLUE[1], BLUE[2], 3))
        p.append(text(bx + 7.5, 346, "s%d" % (i + 1), 7, MUTED, 400, "middle"))
    p.append(text(637, 364, "Σ μ[i] = 1", 8.5, MUTED, 500, "middle"))
    # bottom pills
    p.append(rect(45, 398, 660, 78, GRAY[1], GRAY[2], 10))
    p.append(text(375, 420, "三个代价", 9.5, MUTED, 600, "middle"))
    p.append(pill(70, 432, 185, 25, "维度随新状态增长", ORANGE, 8.5))
    p.append(pill(280, 432, 185, 25, "旧策略在新维度补 0", TEAL, 8.5))
    p.append(pill(490, 432, 185, 25, "直方图丢失访问顺序", RED, 8.5))
    p.append(footer("空环境只有一个 SMS：表示的信息量来自环境，不来自表示本身", 502))
    return "".join(p)


def fig04_ranksvm():
    w, h = 750, 500
    p = [header(
        w, h,
        "RankSVM：从排序约束到 SMS 权重",
        "J_t(μ)=<w_t,μ> 是策略级打分，不是环境奖励",
    )]
    # left: archive
    p.append(rect(30, 96, 215, 286, "#ffffff", GRID, 10))
    p.append(text(137, 118, "策略存档", 10.5, INK, 700, "middle"))
    p.append(text(137, 136, "按专家偏好从差到好", 8.5, MUTED, 400, "middle"))
    for i in range(5):
        yy = 300 - i * 36
        p.append(rect(55, yy, 150, 26, BLUE[1] if i == 4 else "#f8fafc", BLUE[2] if i == 4 else GRID, 5))
        p.append(text(70, yy + 17, "μ_%d" % (i + 1), 9, BLUE[3] if i == 4 else BODY, 600))
        for j in range(6):
            bh = 4 + ((i * 7 + j * 5) % 14)
            p.append(rect(100 + j * 15, yy + 22 - bh, 9, bh, BLUE[2], None, 1))
    p.append(text(137, 366, "差  →  好", 8.5, MUTED, 500, "middle"))
    # middle: constraints
    p.append(rect(270, 96, 215, 286, "#ffffff", GRID, 10))
    p.append(text(377, 118, "成对约束", 10.5, INK, 700, "middle"))
    p.append(text(377, 136, "t(t−1)/2 条", 8.5, MUTED, 400, "middle"))
    ox, oy, cell = 307, 158, 28
    for i in range(5):
        for j in range(5):
            xx, yy = ox + j * cell, oy + i * cell
            if i == j:
                p.append(rect(xx, yy, cell - 2, cell - 2, GRAY[1], GRID, 3))
            elif j > i:
                p.append(rect(xx, yy, cell - 2, cell - 2, TEAL[1], TEAL[2], 3))
                p.append(text(xx + 13, yy + 18, ">", 10, TEAL[3], 600, "middle"))
            else:
                p.append(rect(xx, yy, cell - 2, cell - 2, "#ffffff", GRID, 3))
    p.append(text(377, 330, "μ_i 优于 μ_j（i > j）", 9.5, TEAL[3], 600, "middle"))
    p.append(text(377, 356, "允许松弛：软间隔", 8.5, MUTED, 400, "middle"))
    # right: weights
    p.append(rect(510, 96, 215, 286, "#ffffff", GRID, 10))
    p.append(text(617, 118, "权重向量 w_t", 10.5, INK, 700, "middle"))
    p.append(text(617, 136, "每个 SMS 一个分量", 8.5, MUTED, 400, "middle"))
    p.append(line(535, 245, 700, 245, LINE, 1.2))
    pos = [38, 62, 86, 110]
    neg = [18, 34, 12]
    for i, hh in enumerate(pos):
        p.append(rect(537 + i * 23, 245 - hh, 14, hh, GREEN[1], GREEN[2], 2))
    for i, hh in enumerate(neg):
        p.append(rect(537 + (4 + i) * 23, 245, 14, hh, RED[1], RED[2], 2))
    p.append(text(535, 300, "正权重：访问它有助于更好策略", 8.3, GREEN[3], 500))
    p.append(text(535, 318, "负权重：访问它拖后腿", 8.3, RED[3], 500))
    p.append(text(617, 344, "权重可随存档上升或下降", 8.5, MUTED, 400, "middle"))
    p.append(text(617, 364, "所以它不是 V*", 9, INK, 600, "middle"))
    # bottom
    p.append(rect(45, 400, 660, 62, BLUE[1], BLUE[2], 10))
    p.append(text(375, 424, "J_t(μ) = <w_t, μ>", 14, BLUE[3], 700, "middle"))
    p.append(text(375, 447, "行为直方图上的线性打分；可用于跨策略参数化的比较", 9, BODY, 400, "middle"))
    p.append(footer("“学到奖励”与“学到打分”在这里是两件事：w_t 依赖存档，不是固定奖励", 488))
    return "".join(p)


def fig05_selftraining():
    w, h = 750, 510
    p = [header(
        w, h,
        "自训练：回报估计 + 多样性",
        "在参数空间采样，在行为空间打分",
    )]
    # left: parameter space
    p.append(rect(30, 96, 215, 290, "#ffffff", GRID, 10))
    p.append(text(137, 118, "参数空间 Θ", 10.5, INK, 700, "middle"))
    p.append(ellipse(137, 225, 82, 82, BLUE[1], BLUE[2], 1.5, dashed=True))
    p.append(circle(137, 225, 5, BLUE[0], None))
    p.append(text(137, 213, "θ_c", 9, BLUE[3], 600, "middle"))
    pts = [(95, 180), (115, 160), (170, 165), (185, 205), (170, 265),
           (110, 270), (90, 235)]
    for x, y in pts:
        p.append(circle(x, y, 4.5, "#ffffff", BLUE[0], 1.8))
        p.append(line(137, 225, x, y, BLUE[2], 1, dashed=True))
    p.append(text(137, 333, "λ = 7 个候选", 9, MUTED, 500, "middle"))
    p.append(text(137, 354, "按 F 选最好的更新分布", 8.5, MUTED, 400, "middle"))
    # middle: behavior space
    p.append(rect(270, 96, 230, 290, "#ffffff", GRID, 10))
    p.append(text(385, 118, "行为空间", 10.5, INK, 700, "middle"))
    archive = [(310, 175), (345, 210), (320, 265), (375, 290)]
    cands = [(420, 165), (430, 240), (400, 315)]
    for i, (x, y) in enumerate(archive):
        p.append(rect(x - 10, y - 7, 20, 14, GRAY[1], GRAY[2], 3))
        p.append(text(x, y + 3, "μ%d" % (i + 1), 6.5, MUTED, 400, "middle"))
    for x, y in cands:
        p.append(circle(x, y, 5, BLUE[0], None))
        nearest = min(archive, key=lambda a: (a[0] - x) ** 2 + (a[1] - y) ** 2)
        p.append(line(x, y, nearest[0], nearest[1], BLUE[0], 1.2, dashed=True))
    p.append(text(385, 348, "E_t(μ)=min Δ(μ, μ_u)", 9, BLUE[3], 600, "middle"))
    p.append(text(385, 368, "离存档越远，探索奖励越高", 8.3, MUTED, 400, "middle"))
    # right: score
    p.append(rect(525, 96, 200, 290, "#ffffff", GRID, 10))
    p.append(text(625, 118, "选择准则", 10.5, INK, 700, "middle"))
    p.append(text(625, 148, "F(μ) = J_t(μ)", 10, ORANGE[3], 600, "middle"))
    p.append(text(625, 168, "+ α_t · E_t(μ)", 10, PURPLE[3], 600, "middle"))
    p.append(text(625, 196, "利用", 8.5, ORANGE[3], 600, "middle"))
    p.append(rect(565, 205, 120, 16, ORANGE[1], ORANGE[2], 4))
    p.append(rect(565, 205, 72, 16, ORANGE[0], None, 4))
    p.append(text(625, 238, "探索", 8.5, PURPLE[3], 600, "middle"))
    p.append(rect(565, 247, 120, 16, PURPLE[1], PURPLE[2], 4))
    p.append(rect(565, 247, 48, 16, PURPLE[0], None, 4))
    p.append(text(625, 288, "α_t 按成功/失败调整", 8.5, MUTED, 500, "middle"))
    p.append(text(625, 309, "成功 → α 增大", 8.5, GREEN[3], 500, "middle"))
    p.append(text(625, 328, "失败 → α 减小", 8.5, RED[3], 500, "middle"))
    p.append(text(625, 352, "p 次失败抵消一次成功", 8, MUTED, 400, "middle"))
    # bottom
    p.append(rect(45, 402, 660, 62, GRAY[1], GRAY[2], 10))
    p.append(text(375, 426, "每轮 n_g 代 × λ 个策略的 rollout，再加一次 RankSVM", 9.5, BODY, 500, "middle"))
    p.append(text(375, 448, "专家只被问一次，机器人内部要执行几十次策略", 9, MUTED, 400, "middle"))
    p.append(footer("探索项不是装饰：新 SMS 在 J_t 里权重为 0，不加 E_t 就不会主动去发现", 495))
    return "".join(p)


def fig06_riverswim():
    w, h = 750, 500
    p = [header(
        w, h,
        "RiverSwim：一步改进的概率下界",
        "布尔 BvR、bitflip 变异、足够小的探索权重",
    )]
    # top: states
    n = 6
    x0, y0, bw, gap = 70, 105, 74, 14
    for i in range(n):
        xx = x0 + i * (bw + gap)
        p.append(rect(xx, y0, bw, 32, "#ffffff", LINE, 5))
        p.append(text(xx + bw / 2, y0 + 21, str(i + 1), 10, INK, 600, "middle"))
    p.append(text(x0 + n * (bw + gap) - gap + 30, y0 + 21, "目标", 9, GREEN[3], 600))
    p.append(line(x0 + n * (bw + gap) - gap + 4, y0 + 16, x0 + n * (bw + gap) - gap + 24, y0 + 16, GREEN[0], 2, marker="arrow-green"))
    p.append(text(x0, 158, "状态 1..N，动作只有向左 / 向右", 9, MUTED, 400))
    # policy row
    p.append(text(45, 190, "策略", 9, MUTED, 600))
    for i in range(n):
        xx = x0 + i * (bw + gap)
        label = "right" if i < 4 else "left"
        p.append(rect(xx, 174, bw, 24, BLUE[1], BLUE[2], 4))
        p.append(text(xx + bw / 2, 190, label, 7.5, BLUE[3], 500, "middle"))
    p.append(text(45, 222, "行为", 9, MUTED, 600))
    for i in range(n):
        xx = x0 + i * (bw + gap)
        val = "1" if i < 4 else "0"
        p.append(rect(xx, 206, bw, 24, TEAL[1] if val == "1" else "#f8fafc", TEAL[2] if val == "1" else GRID, 4))
        p.append(text(xx + bw / 2, 222, val, 9, TEAL[3], 600, "middle"))
    # l(pi) arrow
    lx = x0 + 4 * (bw + gap) - gap / 2
    p.append(line(lx, 240, lx, 260, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(text(lx + 8, 256, "ℓ(π)：第一次向左走的状态", 8.5, TEAL[3], 500))
    # middle: archive chain
    p.append(rect(35, 282, 680, 76, GRAY[1], GRAY[2], 10))
    p.append(text(50, 304, "存档按 ℓ 排成链", 9, MUTED, 600))
    chain = ["μ_1", "μ_2", "…", "μ_t", "μ*"]
    for i, lab in enumerate(chain):
        xx = 180 + i * 100
        color = ORANGE if lab == "μ*" else BLUE
        p.append(rect(xx, 290, 80, 40, color[1], color[2], 6))
        p.append(text(xx + 40, 315, lab, 9.5, color[3], 700, "middle"))
        if i < len(chain) - 1:
            p.append(line(xx + 82, 310, xx + 98, 310, LINE, 1.8, marker="arrow"))
    p.append(text(375, 352, "μ* 是“再往右走一步”的策略", 8.5, ORANGE[3], 500, "middle"))
    # bottom: formulas
    p.append(rect(45, 372, 310, 82, BLUE[1], BLUE[2], 10))
    p.append(text(200, 396, "生成概率下界", 9, MUTED, 600, "middle"))
    p.append(text(200, 422, "P(μ* generated) ≥ 1/(eN)", 13, BLUE[3], 700, "middle"))
    p.append(text(200, 444, "翻转第 ℓ+1 位，前面的位都不翻", 8, BODY, 400, "middle"))
    p.append(rect(370, 372, 335, 82, ORANGE[1], ORANGE[2], 10))
    p.append(text(537, 396, "选择条件", 9, MUTED, 600, "middle"))
    p.append(text(537, 422, "E_t(μ*) > −1 = E_t(存档)", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(537, 444, "且 α_t 足够小，F(μ*) 才会赢", 8, BODY, 400, "middle"))
    p.append(footer("证明依赖：布尔行为、bitflip 变异、单调链；它是一步进步保证，不是一般任务的收敛率", 488))
    return "".join(p)


def fig07_riverswim_results():
    w, h = 750, 520
    p = [header(
        w, h,
        "4×4 RiverSwim：Novelty 先到，PPL 累计更多",
        "按论文 Fig. 2 的趋势重绘，不是逐点数据",
    )]
    x, y, cw, ch = 75, 112, 360, 270
    p.append(frame(x, y, cw, ch, 100, 10, [0, 20, 50, 100], [-5, 0, 5, 10], "专家调用次数", "真实策略回报", ymin=-5))
    novelty = [(0, -4), (5, -1), (10, 3), (15, 6), (20, 8), (30, 8.5), (50, 8.8), (100, 9)]
    ppl = [(0, -4), (10, -2), (20, 1), (30, 7.5), (40, 8), (60, 8.3), (100, 8.5)]
    noexp = [(0, -4), (10, -3), (20, -2), (40, 0), (60, 2), (100, 3.5)]
    p.append(curve(novelty, x, y, cw, ch, 100, 10, TEAL[0], 2.6, ymin=-5))
    p.append(curve(ppl, x, y, cw, ch, 100, 10, BLUE[0], 2.6, ymin=-5))
    p.append(curve(noexp, x, y, cw, ch, 100, 10, ORANGE[0], 2.2, dashed=True, ymin=-5))
    p.append(text(x + cw * 0.18, y + 18, "Novelty-Search", 8.5, TEAL[3], 600))
    p.append(text(x + cw * 0.30, y + 42, "PPL", 8.5, BLUE[3], 600))
    p.append(text(x + cw * 0.55, y + 118, "PPL 去掉探索", 8.5, ORANGE[3], 600))
    # right: alpha
    x2, y2, cw2, ch2 = 500, 112, 205, 270
    p.append(frame(x2, y2, cw2, ch2, 100, 8, [0, 50, 100], [0, 4, 8], "专家调用次数", "探索权重 α_t"))
    alpha = [(0, 1.8), (10, 2.2), (20, 3.1), (30, 4.6), (45, 5.8), (60, 6.8), (80, 7.5), (100, 7.9)]
    p.append(curve(alpha, x2, y2, cw2, ch2, 100, 8, PURPLE[0], 2.6))
    p.append(text(x2 + cw2 * 0.54, y2 + 72, "成功越多，α 越大", 8, PURPLE[3], 500))
    # bottom
    p.append(rect(45, 430, 660, 44, GRAY[1], GRAY[2], 9))
    p.append(text(375, 457, "小网格里纯探索够用：Novelty 第 20 步先到最优；PPL 前 100 步累计发现约 25 个最优策略，Novelty 约 2 个", 8.2, BODY, 500, "middle"))
    p.append(footer("曲线形状是示意；引用具体数值应回到论文图 2", 505))
    return "".join(p)


def fig08_maze_robots():
    w, h = 750, 500
    p = [header(
        w, h,
        "迷宫与双机器人：3 倍和 10 倍",
        "加速按演示次数算，不是总 rollout 数",
    )]
    # left: maze
    p.append(rect(30, 100, 225, 260, "#ffffff", GRID, 10))
    p.append(text(142, 122, "迷宫任务", 10.5, INK, 700, "middle"))
    p.append(text(142, 140, "H=2000，严重感知混叠", 8.5, MUTED, 400, "middle"))
    ox, oy, cell = 58, 158, 20
    for i in range(8):
        for j in range(8):
            p.append(rect(ox + j * cell, oy + i * cell, cell, cell, "#f8fafc", "#e2e8f0", 1))
    walls = [(0, 2), (1, 2), (3, 2), (4, 2), (5, 2), (6, 2), (2, 5), (3, 5), (4, 5), (5, 5), (6, 5), (1, 3), (1, 4)]
    for i, j in walls:
        p.append(rect(ox + j * cell, oy + i * cell, cell, cell, "#cbd5e1", None, 1))
    p.append(circle(ox + 10, oy + 7 * cell + 10, 6, BLUE[0], None))
    p.append(text(ox + 20, oy + 7 * cell + 14, "起点", 7, BLUE[3], 500))
    p.append(rect(ox + 7 * cell, oy, cell, cell, GREEN[2], GREEN[0], 1))
    p.append(text(ox + 7 * cell + 10, oy + 14, "目标", 6.5, GREEN[3], 500, "middle"))
    p.append(text(142, 344, "奖励写不出来，但专家能看轨迹排序", 8, MUTED, 400, "middle"))
    # middle: bar chart
    p.append(rect(280, 100, 250, 260, "#ffffff", GRID, 10))
    p.append(text(405, 122, "演示次数（越少越好）", 10.5, INK, 700, "middle"))
    base_y = 300
    p.append(line(305, base_y, 510, base_y, LINE, 1.2))
    p.append(rect(320, base_y - 140, 45, 140, GRAY[2], GRAY[0], 4))
    p.append(text(342, base_y - 148, "140", 9, MUTED, 600, "middle"))
    p.append(text(342, base_y + 16, "Expert-Only", 8, MUTED, 500, "middle"))
    p.append(rect(400, base_y - 39, 45, 39, BLUE[2], BLUE[0], 4))
    p.append(text(422, base_y - 47, "39", 9, BLUE[3], 600, "middle"))
    p.append(text(422, base_y + 16, "PPL", 8, BLUE[3], 500, "middle"))
    p.append(text(470, base_y - 100, "≈3×", 14, ORANGE[3], 700, "middle"))
    p.append(text(405, 340, "迷宫：39 对 140", 8.5, BODY, 500, "middle"))
    # right: two-robot callout
    p.append(rect(555, 100, 165, 260, "#ffffff", GRID, 10))
    p.append(text(637, 122, "双机器人", 10.5, INK, 700, "middle"))
    p.append(text(637, 140, "同步探索", 8.5, MUTED, 400, "middle"))
    p.append(text(637, 190, "≈10×", 26, TEAL[3], 700, "middle"))
    p.append(text(637, 212, "演示次数加速", 8.5, MUTED, 500, "middle"))
    p.append(text(637, 250, "偏好更稀疏", 8.5, BODY, 400, "middle"))
    p.append(text(637, 270, "Novelty 略差于基线", 8.5, RED[3], 500, "middle"))
    p.append(text(637, 290, "熵初始化后期可能有害", 8.5, ORANGE[3], 500, "middle"))
    p.append(text(637, 324, "10× 是论文报告值", 7.5, MUTED, 400, "middle"))
    # bottom
    p.append(rect(45, 382, 660, 58, GRAY[1], GRAY[2], 10))
    p.append(text(375, 406, "BvR 的价值在迷宫上最清楚：同样的排序约束学在参数 θ 上，没有加速", 9.5, BODY, 500, "middle"))
    p.append(text(375, 428, "Novelty-Search 在 4×4 网格最好，在迷宫和双机器人最差：任务规模决定纯探索是否够用", 8.3, MUTED, 400, "middle"))
    p.append(footer("3× / 10× 是相对 Expert-Only 的演示轮数；每轮内部还有几十次策略执行", 486))
    return "".join(p)


def fig09_lineage():
    w, h = 750, 520
    p = [header(
        w, h,
        "从 PPL 到 RLHF：偏好反馈的一条支线",
        "反馈单位越来越小，学习对象越来越大",
    )]
    p.append(line(55, 250, 695, 250, LINE, 2))
    nodes = [
        (95, "2011", "PPL", "机器人演示 + 专家排序", BLUE, 165),
        (190, "2012", "APRIL", "一比特 + 主动查询", TEAL, 165),
        (285, "2014", "PbF", "偏好反馈编程", PURPLE, 165),
        (380, "2017", "DRLHP", "片段比较 + 深度奖励", ORANGE, 165),
        (475, "2019", "Ziegler", "偏好微调语言模型", RED, 315),
        (570, "2022", "InstructGPT", "RLHF 三步", GREEN, 315),
        (665, "2023", "DPO", "分类损失替代 RL", BLUE, 315),
    ]
    for x, year, name, note, color, ny in nodes:
        p.append(circle(x, 250, 6, "#ffffff", color[0], 2.5))
        p.append(text(x, 232, year, 8.5, MUTED, 600, "middle"))
        p.append(rect(x - 42, ny, 84, 44, color[1], color[2], 7))
        p.append(text(x, ny + 18, name, 9.5, color[3], 700, "middle"))
        p.append(text(x, ny + 33, note, 6.5, BODY, 400, "middle"))
        p.append(line(380, 250, 475, 250, ORANGE[0], 2, dashed=True, marker="arrow-orange"))
    p.append(text(427, 240, "转向深度", 7.5, ORANGE[3], 500, "middle"))
    # bottom contrast
    p.append(rect(45, 380, 660, 88, GRAY[1], GRAY[2], 10))
    p.append(text(375, 402, "反馈单位的变化", 9.5, MUTED, 600, "middle"))
    steps = ["排序", "一比特", "片段比较", "回答比较"]
    for i, s in enumerate(steps):
        p.append(pill(75 + i * 155, 416, 140, 26, s, BLUE if i < 2 else TEAL, 9))
        if i < 3:
            p.append(text(222 + i * 155, 434, "→", 12, LINE, 600, "middle"))
    p.append(text(375, 460, "PPL 是这条线的起点：专家只比较，不演示；后面把比较做得更省、更可扩展", 8.2, MUTED, 400, "middle"))
    p.append(footer("PPL 的技术栈没有成为主流，但“偏好作为监督信号”的问题一直延续到今天", 505))
    return "".join(p)


FIGURES = {
    "fig01-problem-space.svg": fig01_problem_space,
    "fig02-ppl-loop.svg": fig02_ppl_loop,
    "fig03-bvr.svg": fig03_bvr,
    "fig04-ranksvm.svg": fig04_ranksvm,
    "fig05-selftraining.svg": fig05_selftraining,
    "fig06-riverswim.svg": fig06_riverswim,
    "fig07-riverswim-results.svg": fig07_riverswim_results,
    "fig08-maze-robots.svg": fig08_maze_robots,
    "fig09-lineage.svg": fig09_lineage,
}


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGURES.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
