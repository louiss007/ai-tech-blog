#!/usr/bin/env python3
"""Generate the ten diagrams for the Let's Verify Step by Step article.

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


def lines(x, y, values, size=14, color=BODY, weight=400, lh=22, anchor="start"):
    return "".join(
        text(x, y + i * lh, v, size, color, weight, anchor)
        for i, v in enumerate(values)
    )


def rect(x, y, w, h, fill, stroke=None, rx=10, dashed=False, width=1.5):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=3, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}" stroke-linejoin="round" '
        f'stroke-linecap="round"{dash}{mark}/>'
    )


def path(d, color=LINE, width=3, fill="none", dashed=False, marker=None):
    dash = ' stroke-dasharray="7 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" stroke-width="{width}" '
        f'stroke-linejoin="round" stroke-linecap="round"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke="#ffffff", sw=2):
    return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" stroke="{stroke}" stroke-width="{sw}"/>'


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
        ("arrow-ink", INK),
    ):
        markers += (
            f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="9" markerHeight="9" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width // 2}" height="{height // 2}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(width / 2, 48, title, 25, INK, 700, "middle")}
    {text(width / 2, 78, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y, x=None, width=1500):
    return f"""    {text(x if x is not None else width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, label, fill, stroke, label_color, values, size=17, label_size=15):
    out = rect(x, y, w, h, fill, stroke, rx=12)
    out += text(x + 18, y + 30, label, label_size, label_color, 700)
    out += lines(x + 18, y + 58, values, size, BODY, 400, 24)
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""
    body += text(w / 2, 118, "同一道题、同一条解；绿色=正，红色=负", 13, MUTED, 400, "middle")

    # left ORM
    lx, ly, lw, lh = 80, 150, 640, 610
    body += rect(lx, ly, lw, lh, "#f8fafc", "#cbd5e1", rx=16)
    body += text(lx + 24, ly + 42, "结果监督 ORM", 21, GRAY[3], 700)
    body += text(lx + 24, ly + 70, "只看最终答案，整条解一个标签", 13, MUTED, 400)
    steps = ["第 1 步：展开恒等式", "第 2 步：代入已知条件", "第 3 步：这里算错了", "第 4 步：得到最终答案"]
    sy = ly + 110
    for i, s in enumerate(steps):
        fill = "#fef2f2" if i == 2 else "#ffffff"
        stroke = RED[0] if i == 2 else "#e2e8f0"
        body += rect(lx + 30, sy + i * 92, lw - 60, 70, fill, stroke, rx=10)
        body += text(lx + 50, sy + i * 92 + 44, s, 16, BODY)
        if i == 2:
            body += text(lx + lw - 52, sy + i * 92 + 44, "隐蔽错误", 13, RED[0], 600, "end")
    body += line(lx + lw - 90, sy + 300, lx + lw - 90, sy + 390, GRAY[0], 2.5, False, "arrow-ink")
    body += rect(lx + lw - 250, sy + 400, 160, 54, GRAY[0], None, rx=27)
    body += text(lx + lw - 170, sy + 434, "整条：正确", 17, "#ffffff", 700, "middle")
    body += lines(lx + 30, ly + lh - 54,
                  ["最终答案对，但过程错 → 被判成正样本。"], 13, RED[3], 600, 20)

    # right PRM
    rx0, ry0, rw, rh = 780, 150, 640, 610
    body += rect(rx0, ry0, rw, rh, "#f0fdf4", "#86efac", rx=16)
    body += text(rx0 + 24, ry0 + 42, "过程监督 PRM", 21, GREEN[3], 700)
    body += text(rx0 + 24, ry0 + 70, "每一步一个标签，能定位错误", 13, MUTED, 400)
    for i, s in enumerate(steps):
        bad = i == 2
        fill = "#fef2f2" if bad else "#ffffff"
        stroke = RED[0] if bad else "#bbf7d0"
        body += rect(rx0 + 30, sy + i * 92, rw - 60, 70, fill, stroke, rx=10)
        body += text(rx0 + 50, sy + i * 92 + 44, s, 16, BODY)
        body += dot(rx0 + rw - 60, sy + i * 92 + 35, 16, RED[0] if bad else GREEN[0])
        body += text(rx0 + rw - 60, sy + i * 92 + 41, "−" if bad else "＋", 18, "#ffffff", 700, "middle")
    body += line(rx0 + rw - 90, sy + 300, rx0 + rw - 90, sy + 390, GREEN[0], 2.5, False, "arrow-green")
    body += rect(rx0 + rw - 300, sy + 400, 210, 54, GREEN[0], None, rx=27)
    body += text(rx0 + rw - 195, sy + 434, "解级分数=乘积", 17, "#ffffff", 700, "middle")
    body += lines(rx0 + 30, ry0 + rh - 54,
                  ["错误定位在第 3 步 → 分数被压低。"], 13, GREEN[3], 600, 20)

    note = "注：ORM 的失败模式是“答案对、过程错”的假阳性；PRM 的步级标签正好能指出这类错误。"
    return w, h, "fig01-two-supervisions", header(w, h, "两种监督：一个终局标签 vs 每步一个标签",
                                                        "ORM 只回答“整条解对不对”；PRM 回答“每一步对不对”") + body + footer(note, h - 35)


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 900
    body = ""
    y = 170
    # problem
    body += rect(70, y + 110, 230, 120, BLUE[1], BLUE[2], rx=14)
    body += lines(185, y + 150, ["数学题", "（MATH）"], 19, BLUE[3], 700, 28, "middle")
    body += line(300, y + 170, 390, y + 170, BLUE[0], 3, False, "arrow-blue")

    # generator
    body += rect(390, y + 70, 270, 200, "#ffffff", "#cbd5e1", rx=14)
    body += text(525, y + 108, "固定生成器", 19, INK, 700, "middle")
    body += text(525, y + 140, "按换行分步输出", 13, MUTED, 400, "middle")
    for i in range(3):
        body += rect(425 + i * 70, y + 170, 56, 48, GRAY[1], "#cbd5e1", rx=8)
        body += text(453 + i * 70, y + 200, "解", 14, GRAY[3], 600, "middle")
    body += text(525, y + 248, "N = 最多 1860", 12, MUTED, 400, "middle")
    body += line(660, y + 170, 750, y + 170, INK, 3, False, "arrow-ink")

    # two RMs
    body += rect(750, y + 20, 300, 150, ORANGE[1], ORANGE[2], rx=14)
    body += text(900, y + 56, "ORM", 20, ORANGE[3], 700, "middle")
    body += lines(900, y + 88, ["最终 token 一个分数", "只看整条解对/错"], 13, BODY, 400, 22, "middle")

    body += rect(750, y + 210, 300, 150, GREEN[1], GREEN[2], rx=14)
    body += text(900, y + 246, "PRM", 20, GREEN[3], 700, "middle")
    body += lines(900, y + 278, ["每步一个分数", "解级分数=各步概率乘积"], 13, BODY, 400, 22, "middle")

    # merge
    body += line(1050, y + 95, 1140, y + 170, ORANGE[0], 3, False, "arrow-orange")
    body += line(1050, y + 285, 1140, y + 210, GREEN[0], 3, False, "arrow-green")
    body += rect(1140, y + 120, 190, 100, "#ffffff", "#cbd5e1", rx=14)
    body += lines(1235, y + 158, ["排序", "取 top-1"], 18, INK, 700, 26, "middle")
    body += line(1330, y + 170, 1400, y + 170, INK, 3, False, "arrow-ink")
    body += rect(1400, y + 130, 70, 80, BLUE[1], BLUE[2], rx=12)
    body += text(1435, y + 178, "判分", 15, BLUE[3], 700, "middle")

    # bottom scope
    body += rect(120, 600, 1260, 190, "#f8fafc", "#e2e8f0", rx=14)
    body += text(150, 640, "论文的研究范围", 17, INK, 700)
    body += lines(150, 676, [
        "• 生成器固定，不通过 RL 改进；过程/结果监督只施加给奖励模型。",
        "• 评测是 best-of-N：从 N 个采样解里选一个，自动判最终答案。",
        "• 78.2% 衡量“选择能力”，不是 pass@1，也不是端到端 RL 系统的成绩。",
    ], 15, BODY, 400, 30)
    note = "注：N=1860 是论文报告的最大值；Figure 3 的横轴从 10 到 1860。"
    return w, h, "fig02-pipeline", header(w, h, "生成 → 排序 → 自动判分", "生成器固定，奖励模型只做 best-of-N 选择") + body + footer(note, h - 30)


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 1000
    body = ""
    cx, cy = 750, 540
    nodes = [
        (cx, 200, "生成 N 个解", "小规模生成器"),
        (cx + 330, 340, "当前 PRM 排序", "打分，挑 top-K"),
        (cx + 330, 650, "挑高分错答案", "convincing wrong"),
        (cx, 790, "人工逐步标注", "正 / 负 / 中性"),
        (cx - 330, 650, "重训 PRM", "用全部最新数据"),
        (cx - 330, 340, "进入下一代", "10 代，约 80 万条"),
    ]
    boxes = []
    for x, y, title, sub in nodes:
        bw, bh = 250, 108
        boxes.append((x - bw / 2, y - bh / 2, bw, bh, title, sub))
    edges = [
        (cx, 254, cx + 199, 300, "arrow-blue"),
        (cx + 330, 394, cx + 330, 590, "arrow-orange"),
        (cx + 205, 690, cx + 60, 731, "arrow-purple"),
        (cx - 60, 745, cx - 199, 690, "arrow-teal"),
        (cx - 330, 596, cx - 330, 400, "arrow-green"),
        (cx - 199, 300, cx - 60, 260, "arrow-red"),
    ]
    for x1, y1, x2, y2, marker in edges:
        body += line(x1, y1, x2, y2, LINE, 3, False, marker)
    for (x, y, bw, bh, title, sub) in boxes:
        body += rect(x, y, bw, bh, "#ffffff", "#cbd5e1", rx=14)
        body += text(x + bw / 2, y + 45, title, 18, INK, 700, "middle")
        body += text(x + bw / 2, y + 75, sub, 13, MUTED, 400, "middle")
    body += text(cx, cy + 12, "主动学习循环", 22, INK, 700, "middle")
    body += text(cx, cy + 44, "只标“PRM 打高分、但最终答案错”的解", 13, MUTED, 400, "middle")
    # phase 1 callout
    body += rect(80, 850, 500, 90, ORANGE[1], ORANGE[2], rx=12)
    body += text(105, 884, "Phase 1：约 5%，4 万条", 15, ORANGE[3], 700)
    body += text(105, 912, "每步给多个备选续写，重复度高、效率低", 13, BODY)
    body += rect(920, 850, 500, 90, BLUE[1], BLUE[2], rx=12)
    body += text(945, 884, "Phase 2：主体，10 代", 15, BLUE[3], 700)
    body += text(945, 912, "预生成整解，遇到第一个负步就结束", 13, BODY)
    note = "注：原始 1,085,590 条标签 / 101,599 个解；过滤后约 80 万条 / 7.5 万个解。"
    return w, h, "fig03-prm800k-loop", header(w, h, "PRM800K 的主动学习循环", "只把“当前 PRM 打高分、但最终答案错”的解交给人工") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 4
def fig04():
    w, h = 1500, 850
    body = ""
    # left panel solutions
    panel = [(80, 140, 640, 600, "最终答案正确的解占比", [("Phase 1", 85.1, ORANGE), ("Phase 2", 13.2, BLUE), ("合并", 14.2, GRAY)])]
    panel.append((780, 140, 640, 600, "正确的步占比", [("Phase 1", 58.6, ORANGE), ("Phase 2", 74.1, BLUE), ("合并", 73.1, GRAY)]))
    for (px, py, pw, ph, title, bars) in panel:
        body += rect(px, py, pw, ph, "#f8fafc", "#e2e8f0", rx=16)
        body += text(px + pw / 2, py + 44, title, 19, INK, 700, "middle")
        base = py + ph - 70
        top = py + 90
        body += line(px + 70, base, px + pw - 40, base, "#cbd5e1", 2)
        for i in range(6):
            yy = base - i * (base - top) / 5
            body += line(px + 70, yy, px + pw - 40, yy, GRID, 1)
            body += text(px + 55, yy + 5, f"{i * 20}%", 12, MUTED, 400, "end")
        bw = 90
        gap = (pw - 180) / 3
        for i, (label, value, color) in enumerate(bars):
            bx = px + 100 + i * gap
            bh = (base - top) * value / 100
            body += rect(bx, base - bh, bw, bh, color[0], None, rx=6)
            body += text(bx + bw / 2, base - bh - 14, f"{value}%", 18, color[3], 700, "middle")
            body += text(bx + bw / 2, base + 22, label, 13, BODY, 600, "middle")
    body += text(w / 2, 800, "Phase 2 的解大多最终错误，但大多数步骤仍然正确；“只标到第一个错误步”是主要原因。", 14, MUTED, 400, "middle")
    return w, h, "fig04-data-balance", header(w, h, "两阶段的数据分布", "数据来源：论文 Table 3") + body + footer("注：Phase 2 只有 13.2% 的解最终正确，但有 74.1% 的步正确。", h - 20)


# ---------------------------------------------------------------- fig 5
def fig05():
    w, h = 1500, 950
    body = ""
    x0, y0, x1, y1 = 130, 180, 1320, 760
    body += line(x0, y1, x1, y1, "#94a3b8", 2)
    body += line(x0, y1, x0, y0, "#94a3b8", 2)
    # y grid 62..80
    for v in (62, 66, 70, 74, 78, 82):
        yy = y1 - (v - 62) / 20 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, str(v), 12, MUTED, 400, "end")
    body += text(x0 + 12, y0 - 18, "Solved (%)", 13, MUTED, 400, "start")
    # x log ticks
    for v in (10, 30, 100, 300, 1000, 1860):
        xx = x0 + (math.log10(v) - 1) / (math.log10(1860) - 1) * (x1 - x0)
        body += line(xx, y1, xx, y1 + 8, "#94a3b8", 2)
        body += text(xx, y1 + 30, str(v), 12, MUTED, 400, "middle")
    body += text((x0 + x1) / 2, y1 + 62, "N = number of solutions per problem（对数轴）", 13, MUTED, 400, "middle")

    def curve(points, color, width=3):
        pts = []
        for n, v in points:
            xx = x0 + (math.log10(n) - 1) / (math.log10(1860) - 1) * (x1 - x0)
            yy = y1 - (v - 62) / 20 * (y1 - y0)
            pts.append((xx, yy))
        return polyline(pts, color, width)

    # schematic curves
    majority = [(1, 64.0), (10, 66.0), (100, 68.4), (1000, 69.3), (1860, 69.6)]
    orm = [(1, 64.5), (10, 66.8), (100, 69.8), (1000, 71.8), (1860, 72.4)]
    prm = [(1, 65.0), (10, 68.0), (100, 71.8), (1000, 76.2), (1860, 78.2)]
    body += curve(majority, GRAY[0], 3)
    body += curve(orm, ORANGE[0], 3)
    body += curve(prm, BLUE[0], 4)

    # endpoint labels
    body += dot(x1, y1 - (78.2 - 62) / 20 * (y1 - y0), 7, BLUE[0])
    body += text(x1 - 20, y1 - (78.2 - 62) / 20 * (y1 - y0) + 34, "PRM 78.2", 18, BLUE[3], 700, "end")
    body += dot(x1, y1 - (72.4 - 62) / 20 * (y1 - y0), 7, ORANGE[0])
    body += text(x1 - 20, y1 - (72.4 - 62) / 20 * (y1 - y0) - 14, "ORM 72.4", 18, ORANGE[3], 700, "end")
    body += dot(x1, y1 - (69.6 - 62) / 20 * (y1 - y0), 7, GRAY[0])
    body += text(x1 - 20, y1 - (69.6 - 62) / 20 * (y1 - y0) + 42, "多数投票 69.6", 16, GRAY[3], 700, "end")

    # legend
    body += rect(600, 130, 720, 54, "#ffffff", "#e2e8f0", rx=12)
    body += line(625, 158, 665, 158, BLUE[0], 4)
    body += text(675, 164, "PRM", 14, BODY, 600)
    body += line(760, 158, 800, 158, ORANGE[0], 3)
    body += text(810, 164, "ORM", 14, BODY, 600)
    body += line(895, 158, 935, 158, GRAY[0], 3)
    body += text(945, 164, "多数投票", 14, BODY, 600)
    note = "注：曲线为示意，端点标注来自论文 Figure 3；评测为 500 题子集，N≤1000 时论文报告了子采样方差。"
    return w, h, "fig05-large-scale", header(w, h, "Best-of-N：PRM 的优势随 N 扩大", "PRM 在每个 N 上都更高，而且差距随 N 扩大") + body + footer(note, h - 26)


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 950
    body = ""
    x0, y0, x1, y1 = 140, 200, 1300, 740
    body += line(x0, y1, x1, y1, "#94a3b8", 2)
    body += line(x0, y1, x0, y0, "#94a3b8", 2)
    for v in (10, 20, 30, 40, 50):
        yy = y1 - (v - 10) / 40 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, str(v), 12, MUTED, 400, "end")
    body += text(x0 + 12, y0 - 18, "Solved (%)", 13, MUTED, 400, "start")
    for v in (1, 10, 100, 200):
        xx = x0 + (math.log10(v)) / math.log10(200) * (x1 - x0)
        body += line(xx, y1, xx, y1 + 8, "#94a3b8", 2)
        body += text(xx, y1 + 30, str(v), 12, MUTED, 400, "middle")
    body += text((x0 + x1) / 2, y1 + 62, "每题标注的解数量（对数轴）", 13, MUTED, 400, "middle")

    def curve(points, color, width=4):
        pts = []
        for n, v in points:
            xx = x0 + math.log10(n) / math.log10(200) * (x1 - x0)
            yy = y1 - (v - 10) / 40 * (y1 - y0)
            pts.append((xx, yy))
        return polyline(pts, color, width)

    proc = [(1, 20.0), (10, 31.0), (100, 42.0), (200, 46.0)]
    out_oracle = [(1, 18.5), (10, 28.0), (100, 37.0), (200, 41.0)]
    out_answer = [(1, 17.5), (10, 25.5), (100, 33.5), (200, 36.5)]
    body += curve(proc, GREEN[0], 4)
    body += curve(out_oracle, BLUE[0], 3)
    body += curve(out_answer, ORANGE[0], 3)

    body += text(x1 - 10, y1 - (46 - 10) / 40 * (y1 - y0) - 14, "过程监督", 17, GREEN[3], 700, "end")
    body += text(x1 - 10, y1 - (41 - 10) / 40 * (y1 - y0) + 30, "结果监督（PRM-large）", 16, BLUE[3], 700, "end")
    body += text(x1 - 10, y1 - (36.5 - 10) / 40 * (y1 - y0) + 42, "结果监督（自动判分）", 16, ORANGE[3], 700, "end")

    body += rect(120, 790, 1260, 100, "#f8fafc", "#e2e8f0", rx=12)
    body += lines(150, 826, [
        "• 三种监督共用同一批数据、同一个生成器，唯一变量是监督形式。",
        "• PRM-large 做结果监督时，能压低“答案对、过程错”的假阳性，所以优于自动判分。",
    ], 14, BODY, 400, 28)
    note = "注：曲线为示意，具体以论文 Figure 4 为准；评测为 best-of-500。"
    return w, h, "fig06-small-scale", header(w, h, "小规模受控：只换监督形式", "同一批数据、同一生成器；过程监督在所有数据规模上都更好") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 850
    body = ""
    # left: 80/20
    px, py, pw, ph = 90, 150, 540, 560
    body += rect(px, py, pw, ph, "#f8fafc", "#e2e8f0", rx=16)
    body += text(px + pw / 2, py + 44, "每批数据的配方", 19, INK, 700, "middle")
    bar_x, bar_y, bar_w, bar_h = px + 60, py + 100, pw - 120, 80
    body += rect(bar_x, bar_y, bar_w, bar_h, ORANGE[1], ORANGE[2], rx=8)
    body += rect(bar_x, bar_y, bar_w * 0.8, bar_h, ORANGE[0], None, rx=8)
    body += text(bar_x + bar_w * 0.4, bar_y + 50, "80% 高分错答案", 18, "#ffffff", 700, "middle")
    body += rect(bar_x, bar_y + bar_h + 24, 16, 16, ORANGE[2], None, rx=3)
    body += text(bar_x + 26, bar_y + bar_h + 38, "20% 其余（对错都可能）", 15, ORANGE[3], 600)
    body += lines(bar_x, py + 270, [
        "选样本：PRM-selector 给每题 1000 个样本打分",
        "挑样本：80% 选高分错答案，20% 保留多样性",
        "打标签：用 PRM-large 给步级分数",
        "训练：用这些分数训练更大的 PRM",
    ], 14, BODY, 400, 38)
    body += text(px + pw / 2, py + ph - 34, "不是系统消融出来的最优比例", 13, MUTED, 400, "middle")

    # right: curves
    qx, qy, qw, qh = 720, 150, 690, 560
    body += rect(qx, qy, qw, qh, "#ffffff", "#e2e8f0", rx=16)
    body += text(qx + qw / 2, qy + 44, "数据效率：2.6× 的示意", 19, INK, 700, "middle")
    ax0, ay0, ax1, ay1 = qx + 80, qy + 100, qx + qw - 60, qy + 430
    body += line(ax0, ay1, ax1, ay1, "#94a3b8", 2)
    body += line(ax0, ay1, ax0, ay0, "#94a3b8", 2)
    body += text((ax0 + ax1) / 2, ay1 + 34, "标注预算", 13, MUTED, 400, "middle")
    body += text(ax0 - 40, (ay0 + ay1) / 2, "性能", 13, MUTED, 400, "middle")
    body += polyline([(ax0, ay1), (ax1 - 40, ay0 + 40)], GRAY[0], 3)
    body += polyline([(ax0, ay1), (ax1 - 140, ay0 + 40)], BLUE[0], 4)
    body += text(ax1 - 45, ay0 + 22, "均匀采样", 14, GRAY[3], 600, "middle")
    body += text(ax1 - 145, ay0 + 22, "主动学习", 14, BLUE[3], 600, "middle")
    # 2.6x gap at fixed performance
    ux1, uy1 = ax1 - 40, ay0 + 40
    axx1, ayy1 = ax1 - 140, ay0 + 40
    y_mid = (uy1 + ay1) / 2
    xu = ax0 + (y_mid - ay1) / (uy1 - ay1) * (ux1 - ax0)
    xa = ax0 + (y_mid - ay1) / (ayy1 - ay1) * (axx1 - ax0)
    body += line(xa, y_mid, xu, y_mid, RED[0], 3, False, "arrow-red")
    body += text((xa + xu) / 2, y_mid - 14, "2.6×", 18, RED[3], 700, "middle")
    body += text(qx + qw / 2, qy + qh - 44, "200 样本/题时收益低于趋势线（选择池饱和）", 12.5, MUTED, 400, "middle")
    note = "注：2.6× 来自两条拟合曲线的斜率比，是量级估计，不是严格 A/B。"
    return w, h, "fig07-active-learning", header(w, h, "主动学习：80/20 配方与 2.6× 数据效率", "80% 高分错答案 + 20% 其余；收益随选择池饱和而递减") + body + footer(note, h - 26)


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 900
    body = ""
    x0, y0, x1, y1 = 150, 190, 1360, 690
    body += line(x0, y1, x1, y1, "#94a3b8", 2)
    body += line(x0, y1, x0, y0, "#94a3b8", 2)
    for v in (0, 20, 40, 60, 80, 100):
        yy = y1 - v / 100 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, f"{v}%", 12, MUTED, 400, "end")
    groups = [
        ("AP Calculus", [68.9, 86.7, 80.0]),
        ("AP Chemistry", [68.9, 80.0, 71.7]),
        ("AP Physics", [77.8, 86.7, 82.2]),
        ("AMC10/12", [49.1, 53.2, 32.8]),
        ("聚合", [63.8, 72.9, 61.3]),
    ]
    colors = [ORANGE[0], BLUE[0], GRAY[0]]
    gw = (x1 - x0) / len(groups)
    bw = 58
    for gi, (label, vals) in enumerate(groups):
        gx = x0 + gi * gw + gw / 2
        for bi, v in enumerate(vals):
            bx = gx - bw * 1.5 - 6 + bi * (bw + 6)
            bh = v / 100 * (y1 - y0)
            body += rect(bx, y1 - bh, bw, bh, colors[bi], None, rx=5)
            body += text(bx + bw / 2, y1 - bh - 10, f"{v:.1f}", 13, colors[bi], 700, "middle")
        body += text(gx, y1 + 32, label, 13, BODY, 600, "middle")
    # legend
    body += rect(560, 120, 720, 48, "#ffffff", "#e2e8f0", rx=10)
    body += rect(585, 136, 18, 18, ORANGE[0], None, rx=3)
    body += text(612, 151, "ORM", 14, BODY, 600)
    body += rect(735, 136, 18, 18, BLUE[0], None, rx=3)
    body += text(762, 151, "PRM", 14, BODY, 600)
    body += rect(885, 136, 18, 18, GRAY[0], None, rx=3)
    body += text(912, 151, "多数投票", 14, BODY, 600)
    body += text(1030, 151, "best-of-100", 13, MUTED, 400)
    body += rect(120, 760, 1260, 82, "#f8fafc", "#e2e8f0", rx=12)
    body += lines(150, 794, [
        "• PRM 在四个数据集上都最高；聚合 72.9% vs ORM 63.8% vs 多数投票 61.3%。",
        "• 正文写 224 题，Table 1 四行相加为 234 题；引用时建议写“约 230 题”。",
    ], 14, BODY, 400, 28)
    note = "注：数据来自论文 Table 1；题数只有两百多，绝对数字的误差不小。"
    return w, h, "fig08-ood", header(w, h, "OOD：四组新考试上的 best-of-100", "PRM 在四个数据集上都最高，聚合领先 ORM 9.1 个点") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 800
    body = ""
    cells = [
        (330, 180, "乘积", "中性算正", "78.2%", BLUE, True),
        (830, 180, "最小值", "中性算正", "77.6%", GRAY, False),
        (330, 430, "乘积", "中性算负", "77.4%", GRAY, False),
        (830, 430, "最小值", "中性算负", "77.8%", GRAY, False),
    ]
    for x, y, row, col, value, color, best in cells:
        cw, ch = 400, 190
        body += rect(x, y, cw, ch, color[1] if best else "#ffffff",
                     color[0] if best else "#e2e8f0", rx=16, width=2.5 if best else 1.5)
        body += text(x + cw / 2, y + 46, f"{row} × {col}", 17, color[3] if best else BODY, 600, "middle")
        body += text(x + cw / 2, y + 118, value, 44, color[0] if best else INK, 700, "middle")
        body += text(x + cw / 2, y + 158, "best-of-1860" + ("，最优" if best else ""), 13,
                     color[3] if best else MUTED, 400, "middle")
    body += rect(180, 670, 1140, 70, "#f8fafc", "#e2e8f0", rx=12)
    body += text(750, 712, "四种策略只差 0.8 个点：78.2 不是靠评分技巧调出来的，但结论对策略不敏感。", 14, BODY, 400, "middle")
    note = "注：乘积会轻微不利于步骤更多的解；论文仍选它，因为它在四种策略里最好且实现简单。"
    return w, h, "fig09-scoring", header(w, h, "四种评分策略：差异只有 0.8 个点", "78.2 是“乘积 + 中性算正”，但结论对策略不敏感") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 10
def fig10():
    w, h = 1500, 1050
    body = ""
    items = [
        "N 是多少？best-of-1860 还是 pass@1？",
        "评测集多大？500 题的置信区间不窄。",
        "ORM 的训练集是什么？和 PRM 可比吗？",
        "自动判分的假阳性有没有被隔离？",
        "过程监督标到第一个错误，还是更多？",
        "小规模实验的 oracle 是谁？阈值多少？",
        "评分策略是乘积还是最小值？中性怎么算？",
        "主动学习比例多少？选择池多大？",
        "OOD 题数是 224 还是 234？",
        "结论外推到数学之外了吗？",
    ]
    for i, item in enumerate(items):
        col = i % 2
        row = i // 2
        x = 110 + col * 660
        y = 180 + row * 150
        body += rect(x, y, 600, 110, "#ffffff", "#e2e8f0", rx=14)
        body += dot(x + 54, y + 55, 26, BLUE[0])
        body += text(x + 54, y + 63, str(i + 1), 18, "#ffffff", 700, "middle")
        body += text(x + 100, y + 64, item, 16, BODY, 500)
    body += text(750, 960, "先问口径，再谈 78.2；先看测试集，再谈百分点。", 16, INK, 700, "middle")
    note = "注：这份清单对应论文 §2–§5、Appendix A–H 中最容易被转述带偏的十个点。"
    return w, h, "fig10-checklist", header(w, h, "引用这篇论文前的十个问题", "先问口径，再谈 78.2") + body + footer(note, h - 30)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09, fig10]
    for fig in figs:
        w, h, name, svg = fig()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name} ({w}x{h})")


if __name__ == "__main__":
    main()
