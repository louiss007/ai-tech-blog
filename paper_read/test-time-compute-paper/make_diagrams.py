#!/usr/bin/env python3
"""Generate the nine diagrams for the test-time compute article.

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
    dash = ' stroke-dasharray="5 4"' if dashed else ""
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def tag(x, y, label, color, w=None):
    """Small rounded label."""
    width = w if w else max(46, len(label) * 12 + 16)
    return (
        rect(x, y, width, 24, color[1], color[2], rx=12)
        + text(x + width / 2, y + 16, label, 10.5, color[3], 600, "middle")
    )


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 620
    p = [header(
        w, h,
        "两条 scaling 轴：预训练算力与测试时算力",
        "论文问的是：给定总 FLOPs，参数和推理算力应该怎么配比",
    )]

    # Left: two curves
    left, right, top, bottom = 74, 430, 132, 430
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i, lab in enumerate(["0", "25", "50", "75", "100"]):
        y = bottom - i * (bottom - top) / 4
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 8, y + 4, lab, 9.5, MUTED, 400, "end"))
    p.append(text(16, top - 12, "准确率（示意）", 10, MUTED, 400))
    p.append(text((left + right) / 2, bottom + 34, "总 FLOPs（log）", 10, MUTED, 400, "middle"))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v / 100 * (bottom - top)

    # pretrain-only curve: saturating
    def pre_v(t):
        return 8 + 74 * (1 - math.exp(-t / 0.35))

    def ttc_v(t):
        return 2 + 94 * (1 - math.exp(-t / 0.45))

    pre = [(sx(i / 40), sy(pre_v(i / 40))) for i in range(41)]
    p.append(polyline(pre, BLUE[0], 2.8))
    p.append(text(sx(0.52), sy(88), "只放大预训练", 10.5, BLUE[3], 700))

    ttc = [(sx(i / 40), sy(ttc_v(i / 40))) for i in range(41)]
    p.append(polyline(ttc, GREEN[0], 2.8, dashed=True))
    p.append(text(sx(0.05), sy(80), "小模型 + 测试时计算", 10.5, GREEN[3], 700))

    cross_t, best = 0.5, 1e9
    for i in range(1, 400):
        t = i / 400
        d = abs(pre_v(t) - ttc_v(t))
        if d < best:
            best, cross_t = d, t
    xi, yi = sx(cross_t), sy(pre_v(cross_t))
    p.append(dot(xi, yi, 5, RED[0]))
    p.append(text(xi + 12, yi + 26, "交点", 11, RED[3], 700))

    # Right: R and multiplier
    p.append(text(470, 118, "推理负载决定可交换空间", 12.5, INK, 700))
    rows = [
        ("R = 0.16", "约 258×", "自改进 / 离线", GREEN),
        ("R = 0.79", "约 63×", "大致平衡", BLUE),
        ("R = 22", "约 16×", "在线大服务", ORANGE),
    ]
    y = 140
    for label, mult, note, color in rows:
        p.append(rect(454, y, 262, 70, color[1], color[2], rx=8))
        p.append(text(470, y + 26, label, 12, color[3], 700))
        p.append(text(470, y + 48, note, 10, MUTED, 400))
        p.append(text(700, y + 32, mult, 18, color[0], 700, "end"))
        y += 84

    p.append(rect(454, 396, 262, 34, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(585, 418, "R = 推理 token / 预训练 token", 10.5, BODY, 500, "middle"))

    # bottom takeaway
    p.append(rect(40, 470, 670, 104, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 498, "测试时计算不是免费的：它和预训练抢同一本 FLOPs 账", 13, BLUE[3], 700, "middle"))
    p.append(text(375, 522, "参数越大，单次推理越贵；推理次数越多，总成本越偏向推理", 11, MUTED, 500, "middle"))
    p.append(text(375, 544, "所以“小模型 + 多想”是否划算，先看题目难度，再看推理负载 R", 11, MUTED, 500, "middle"))

    p.append(footer("示意：左图为两条 scaling 曲线的相对关系，不代表论文的具体准确率；右图倍率由论文交换公式在 M=14 时算出。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 620
    p = [header(
        w, h,
        "统一视角：提案分布 × 验证器",
        "测试时计算的两个旋钮，一个改“从哪里采样”，一个改“怎么选”",
    )]

    # Two boxes
    p.append(rect(42, 104, 318, 154, BLUE[1], BLUE[2], rx=10))
    p.append(text(58, 132, "① 提案分布 proposer", 13.5, BLUE[3], 700))
    p.append(text(58, 158, "输入层：把上一轮答案放回上下文", 10.5, BODY, 500))
    p.append(text(58, 180, "参数层：SFT / RL 让模型更会改", 10.5, BODY, 500))
    p.append(text(58, 202, "代表：自我修订、迭代精炼", 10.5, MUTED, 400))
    p.append(text(58, 230, "作用：改变候选答案的分布", 10.5, BLUE[3], 600))

    p.append(rect(390, 104, 318, 154, TEAL[1], TEAL[2], rx=10))
    p.append(text(406, 132, "② 验证器 verifier", 13.5, TEAL[3], 700))
    p.append(text(406, 158, "ORM：只看最终答案对不对", 10.5, BODY, 500))
    p.append(text(406, 180, "PRM：给每一步打 reward-to-go", 10.5, BODY, 500))
    p.append(text(406, 202, "用法：best-of-N、束搜索、前瞻", 10.5, MUTED, 400))
    p.append(text(406, 230, "作用：从候选里挑出更好的答案", 10.5, TEAL[3], 600))

    # arrows to center
    p.append(line(201, 258, 330, 300, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(line(549, 258, 420, 300, TEAL[0], 2.2, marker="arrow-teal"))

    p.append(rect(250, 300, 250, 54, "#ffffff", "#cbd5e1", rx=10))
    p.append(text(375, 324, "候选答案分布", 12.5, INK, 700, "middle"))
    p.append(text(375, 344, "Target(θ, N, q)", 10.5, MUTED, 400, "middle"))

    # MCMC analogy
    p.append(rect(70, 380, 610, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 409, "像 MCMC：提案分布负责探索，得分函数负责纠偏；两者不匹配，算力就白花", 11, BODY, 500, "middle"))

    # 2x2 table
    p.append(text(375, 456, "两条轴可以独立调，也可以组合", 12, INK, 700, "middle"))
    cells = [
        (60, 470, 310, 56, "简单题：提案已接近正确", "顺序修订更划算", GREEN),
        (380, 470, 310, 56, "中等题：需要探索不同思路", "并行采样 / 束搜索", BLUE),
        (60, 536, 310, 56, "验证器很准：可以更强地搜索", "束搜索、前瞻搜索", TEAL),
        (380, 536, 310, 56, "验证器不稳：强搜索会放大误差", "best-of-N 更稳", ORANGE),
    ]
    for x, y, ww, hh, l1, l2, color in cells:
        p.append(rect(x, y, ww, hh, color[1], color[2], rx=8))
        p.append(text(x + 12, y + 24, l1, 10, BODY, 500))
        p.append(text(x + 12, y + 44, l2, 11, color[3], 700))

    p.append(footer("来源：论文 §2–§3；图中分类是论文实验结论的定性概括，具体预算点见正文。", 616))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 620
    p = [header(
        w, h,
        "按难度分配算力：从统一策略到自适应策略",
        "五档难度，各选各的搜索方式与预算，而不是所有题都 best-of-N",
    )]

    # table header
    p.append(rect(48, 104, 654, 34, "#e2e8f0", None, rx=6))
    p.append(text(64, 126, "难度档", 11, INK, 700))
    p.append(text(168, 126, "base 模型的表现", 11, INK, 700))
    p.append(text(390, 126, "算力最优策略", 11, INK, 700))
    p.append(text(610, 126, "预算倾向", 11, INK, 700))

    rows = [
        ("1–2 简单", "pass@1 高，答案接近正确", "顺序修订为主", "低", GREEN),
        ("3 中等", "偶尔能做对，需要引导", "束搜索 / 并行采样", "中", BLUE),
        ("4 偏难", "很少一次做对，但可采样到", "束搜索 + 并行重启", "中高", PURPLE),
        ("5 最难", "pass@1 接近 0", "先补 base，搜索收益很小", "不投入", RED),
    ]
    y = 138
    for label, desc, strat, budget, color in rows:
        p.append(rect(48, y, 654, 62, color[1], color[2], rx=8))
        p.append(rect(48, y, 6, 62, color[0], None, rx=3))
        p.append(text(64, y + 26, label, 11.5, color[3], 700))
        p.append(text(64, y + 46, "模型视角", 9.5, MUTED, 400))
        p.append(text(168, y + 27, desc, 10, BODY, 500))
        p.append(text(390, y + 27, strat, 10, BODY, 600))
        p.append(text(610, y + 27, budget, 11, color[3], 700))
        y += 70

    # bottom: two mini curves
    p.append(text(375, 438, "统一 best-of-N 与自适应分配的差别（示意）", 11.5, INK, 700, "middle"))
    left, right, top, bottom = 90, 660, 456, 556

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v / 100 * (bottom - top)

    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text(left - 6, top - 8, "准确率", 9.5, MUTED, 400, "end"))
    p.append(text(right, bottom + 18, "测试时算力 →", 9.5, MUTED, 400, "end"))

    bon = [(sx(i / 30), sy(20 + 45 * (1 - math.exp(-i / 10)))) for i in range(31)]
    adp = [(sx(i / 30), sy(22 + 62 * (1 - math.exp(-i / 16)))) for i in range(31)]
    p.append(polyline(bon, GRAY[0], 2.4, dashed=True))
    p.append(polyline(adp, GREEN[0], 2.8))
    p.append(text(sx(0.60), sy(40), "统一 best-of-N", 10, GRAY[3], 600))
    p.append(text(sx(0.52), sy(78), "按难度自适应", 10, GREEN[3], 700))

    p.append(footer("来源：论文 §3、§5–§6；曲线为定性示意，具体增益随预算与验证器质量变化。", 590))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 610
    p = [header(
        w, h,
        "难度分箱：用模型自己的成功率定义“难”",
        "每题采样 2048 次，按 pass@1 分成五个分位数；再用 PRM 分数模拟部署",
    )]

    # histogram
    left, right, top, bottom = 70, 412, 150, 400
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text((left + right) / 2, bottom + 30, "base 模型 pass@1（每题 2048 次采样）", 10, MUTED, 400, "middle"))
    p.append(text(left - 8, top - 10, "题目数", 9.5, MUTED, 400, "end"))

    heights = [10, 22, 34, 46, 52, 48, 40, 30, 20, 12]
    bw = (right - left) / len(heights)
    for i, hh in enumerate(heights):
        x = left + i * bw
        p.append(rect(x + 1, bottom - hh * 4.2, bw - 2, hh * 4.2, BLUE[2], BLUE[0], rx=2))
    for q in range(1, 5):
        x = left + q * (right - left) / 5
        p.append(line(x, top, x, bottom, RED[0], 1.2, dashed=True))

    labels = ["Q1", "Q2", "Q3", "Q4", "Q5"]
    colors = [GREEN, TEAL, BLUE, PURPLE, RED]
    for i, lab in enumerate(labels):
        x = left + (i + 0.5) * (right - left) / 5
        p.append(tag(x - 18, top - 34, lab, colors[i], 36))

    p.append(text((left + right) / 2, bottom + 48, "Q1 最简单 → Q5 最难", 9.5, MUTED, 400, "middle"))

    # right: oracle vs predicted
    p.append(text(520, 120, "两种难度口径", 12, INK, 700, "middle"))
    p.append(rect(428, 136, 284, 92, GREEN[1], GREEN[2], rx=9))
    p.append(text(444, 162, "Oracle 难度", 11.5, GREEN[3], 700))
    p.append(text(444, 184, "用标准答案算真实 pass@1", 10, BODY, 500))
    p.append(text(444, 206, "准，但部署时拿不到", 10, MUTED, 400))

    p.append(rect(428, 240, 284, 92, BLUE[1], BLUE[2], rx=9))
    p.append(text(444, 266, "Predicted 难度", 11.5, BLUE[3], 700))
    p.append(text(444, 288, "用 PRM 平均分近似难度", 10, BODY, 500))
    p.append(text(444, 310, "可部署，但很贵且有误差", 10, MUTED, 400))

    # two-fold CV
    p.append(text(520, 372, "两折交叉验证：选策略与测性能分开", 10.5, INK, 700, "middle"))
    p.append(rect(428, 388, 130, 66, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(493, 412, "A 折选策略", 10, BODY, 600, "middle"))
    p.append(text(493, 434, "B 折测性能", 10, MUTED, 400, "middle"))
    p.append(rect(586, 388, 130, 66, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(651, 412, "B 折选策略", 10, BODY, 600, "middle"))
    p.append(text(651, 434, "A 折测性能", 10, MUTED, 400, "middle"))
    p.append(text(520, 478, "取两折平均，避免在测试集上过拟合", 9.5, MUTED, 400, "middle"))

    # bottom caveat
    p.append(rect(48, 500, 654, 58, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(64, 522, "代价：每题 2048 次采样本身就是一笔推理预算", 10.5, ORANGE[3], 700))
    p.append(text(64, 542, "论文没有把这笔成本计入总算力；实际部署需要更便宜的难度预测器", 10, BODY, 500))

    p.append(footer("来源：论文 §3.2、附录 C；直方图为示意分布，分位线为五等分。", 590))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 640
    p = [header(
        w, h,
        "三种搜索：把验证器用在不同的地方",
        "同一个 PRM，可以只选最终答案，也可以在每一步剪枝，或向前模拟",
    )]

    panels = [
        (40, "Best-of-N", "采样 N 个完整答案，按最终分选", BLUE),
        (258, "束搜索 Beam", "每步按 PRM 保留前 N/M 个前缀", TEAL),
        (476, "前瞻搜索 Lookahead", "每步向前模拟 k 步再打分", PURPLE),
    ]
    for x0, title, sub, color in panels:
        p.append(rect(x0, 96, 214, 34, color[1], color[2], rx=8))
        p.append(text(x0 + 107, 118, title, 11.5, color[3], 700, "middle"))
        p.append(text(x0 + 107, 146, sub, 9.5, MUTED, 400, "middle"))

    # panel 1: root + 4 leaves
    x0 = 40
    root = (x0 + 117, 180)
    p.append(dot(*root, 7, BLUE[0]))
    for i in range(4):
        lx = x0 + 30 + i * 58
        p.append(line(root[0], root[1], lx, 250, BLUE[0], 1.5))
        p.append(dot(lx, 250, 7, BLUE[2], BLUE[0], 1.5))
        p.append(text(lx, 276, f"y{i+1}", 9.5, MUTED, 400, "middle"))
    p.append(text(x0 + 117, 300, "N 个独立样本 → 选最高分", 9.5, BLUE[3], 600, "middle"))
    p.append(tag(x0 + 72, 316, "成本 N", BLUE, 70))

    # panel 2: levels
    x0 = 258
    p.append(dot(x0 + 117, 180, 7, TEAL[0]))
    l1 = [(x0 + 45, 226), (x0 + 117, 226), (x0 + 189, 226)]
    for lx, ly in l1:
        p.append(line(x0 + 117, 180, lx, ly, TEAL[0], 1.4))
        p.append(dot(lx, ly, 6, TEAL[2], TEAL[0], 1.3))
    # keep two
    keep = [l1[0], l1[2]]
    for lx, ly in keep:
        for dx in (-26, 26):
            p.append(line(lx, ly, lx + dx, 274, TEAL[0], 1.2))
            p.append(dot(lx + dx, 274, 5, TEAL[2], TEAL[0], 1.2))
    p.append(text(x0 + 117, 300, "每轮保留 N/M，再扩展 M 个", 9.5, TEAL[3], 600, "middle"))
    p.append(tag(x0 + 72, 316, "成本 N", TEAL, 70))

    # panel 3: lookahead rollout
    x0 = 476
    p.append(dot(x0 + 117, 180, 7, PURPLE[0]))
    p.append(line(x0 + 117, 180, x0 + 70, 226, PURPLE[0], 1.4))
    p.append(dot(x0 + 70, 226, 6, PURPLE[2], PURPLE[0], 1.3))
    # rollout dashed
    for j in range(3):
        p.append(line(x0 + 70 + j * 16, 226 + j * 18, x0 + 70 + (j + 1) * 16, 244 + j * 18, PURPLE[0], 1.2, dashed=True))
        p.append(dot(x0 + 70 + (j + 1) * 16, 244 + j * 18, 4, PURPLE[2], PURPLE[0], 1.0))
    p.append(text(x0 + 132, 250, "模拟 k 步", 9.5, PURPLE[3], 600))
    p.append(text(x0 + 132, 272, "温度 0，降方差", 9, MUTED, 400))
    p.append(text(x0 + 117, 300, "用末端分数回评当前步", 9.5, PURPLE[3], 600, "middle"))
    p.append(tag(x0 + 60, 316, "成本 N×(k+1)", PURPLE, 114))

    # bottom comparison table
    p.append(text(375, 374, "同预算下的典型表现（按论文趋势）", 11.5, INK, 700, "middle"))
    rows = [
        ("低预算", "束搜索最好", "best-of-N 次之", "前瞻最差"),
        ("高预算", "best-of-N 反超", "束搜索变差", "前瞻仍差"),
        ("简单题", "束搜索预算越高越差", "best-of-N 稳", "容易被 PRM 带偏"),
        ("中等/偏难", "束搜索稳定更好", "best-of-N 次之", "取决于 k"),
    ]
    y = 392
    for a, b, c, d in rows:
        p.append(rect(48, y, 654, 40, "#f8fafc" if (y // 40) % 2 == 0 else "#ffffff", "#e2e8f0", rx=4))
        p.append(text(62, y + 25, a, 10, INK, 600))
        p.append(text(170, y + 25, b, 10, BODY, 500))
        p.append(text(370, y + 25, c, 10, BODY, 500))
        p.append(text(540, y + 25, d, 10, BODY, 500))
        y += 44

    p.append(rect(48, 574, 654, 34, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 596, "共同陷阱：搜索过强会放大 PRM 的虚假特征，产生短答案或重复步骤", 10, RED[3], 600, "middle"))

    p.append(footer("来源：论文 §5.2–§5.3、Figure 3；表格为定性概括。", 626))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 620
    p = [header(
        w, h,
        "搜索的甜区与陷阱：同一个方法，不同难度结果相反",
        "低预算束搜索占优；高预算简单题反而变差，中等题继续受益",
    )]

    # Left line chart
    left, right, top, bottom = 70, 360, 140, 400

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v / 100 * (bottom - top)

    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(5):
        y = bottom - i * (bottom - top) / 4
        p.append(line(left, y, right, y, GRID, 1))
    p.append(text(8, top - 10, "准确率（示意）", 9.5, MUTED, 400, "start"))
    p.append(text((left + right) / 2, bottom + 30, "生成预算（4 → 256，log）", 9.5, MUTED, 400, "middle"))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))

    bon = [(sx(i / 30), sy(18 + 48 * (1 - math.exp(-i / 9)))) for i in range(31)]
    beam = [(sx(i / 30), sy(20 + 40 * (1 - math.exp(-i / 4)) + 10 * i / 30 - 12 * (i / 30) ** 2)) for i in range(31)]
    p.append(polyline(bon, GRAY[0], 2.4, dashed=True))
    p.append(polyline(beam, TEAL[0], 2.8))
    p.append(text(sx(0.70), sy(38), "best-of-N", 10, GRAY[3], 600))
    p.append(text(sx(0.05), sy(56), "束搜索", 10, TEAL[3], 700))
    def bon_v(t):
        return 18 + 48 * (1 - math.exp(-t / 0.30))

    def beam_v(t):
        return 20 + 40 * (1 - math.exp(-t / 0.13)) + 10 * t - 12 * t * t

    cross_t, best = 0.6, 1e9
    for i in range(1, 500):
        t = i / 500
        d = abs(bon_v(t) - beam_v(t))
        if d < best:
            best, cross_t = d, t
    p.append(text(sx(min(0.80, cross_t + 0.04)), sy(30), "高预算交叉", 9.5, RED[3], 600))
    p.append(dot(sx(cross_t), sy(bon_v(cross_t)), 4, RED[0]))

    for i, lab in enumerate(["4", "16", "64", "256"]):
        x = left + i * (right - left) / 3
        p.append(text(x, bottom + 14, lab, 8.5, MUTED, 400, "middle"))

    # Right grouped bars: delta beam - bon by difficulty
    p.append(text(550, 122, "束搜索相对 best-of-N 的增益", 11.5, INK, 700, "middle"))
    bx, by, bw, bh = 410, 150, 300, 250
    p.append(line(bx, by + bh / 2, bx + bw, by + bh / 2, LINE, 1.2))
    p.append(text(bx - 6, by + 16, "+", 10, GREEN[3], 700, "end"))
    p.append(text(bx - 6, by + bh - 4, "−", 10, RED[3], 700, "end"))
    p.append(text(bx + bw / 2, by + bh + 28, "难度档（1 简单 → 5 最难）", 9.5, MUTED, 400, "middle"))

    # values: for each difficulty, 4 budgets; delta in arbitrary units
    data = [
        [6, 4, -2, -9],
        [7, 6, 2, -3],
        [5, 8, 10, 12],
        [2, 6, 9, 11],
        [1, 1, 0, -1],
    ]
    group_w = bw / 5
    for i, vals in enumerate(data):
        gx = bx + i * group_w + 8
        for j, v in enumerate(vals):
            color = GREEN if v >= 0 else RED
            bar_h = abs(v) * 6
            x = gx + j * 11
            if v >= 0:
                p.append(rect(x, by + bh / 2 - bar_h, 8, bar_h, color[2], color[0], rx=2))
            else:
                p.append(rect(x, by + bh / 2, 8, bar_h, color[2], color[0], rx=2))
        p.append(text(bx + (i + 0.5) * group_w, by + bh + 12, str(i + 1), 9, MUTED, 500, "middle"))

    # legend
    p.append(rect(414, 438, 10, 10, TEAL[2], TEAL[0], rx=2))
    p.append(text(430, 447, "4 / 16 / 64 / 256 次生成，越靠右预算越高", 8.5, MUTED, 400))

    # bottom takeaway
    p.append(rect(48, 480, 654, 86, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(375, 506, "简单题：验证器已经够准，强搜索只会放大误差", 11.5, TEAL[3], 700, "middle"))
    p.append(text(375, 528, "中等题：base 很少一次做对，但采得到，搜索能把概率推上去", 11, BODY, 500, "middle"))
    p.append(text(375, 550, "最难题：采不到正确路径，任何搜索都无从下手", 11, BODY, 500, "middle"))

    p.append(footer("来源：论文 Figure 3 与 §5.3；左图曲线与右图柱高均为定性示意。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 620
    p = [header(
        w, h,
        "顺序修订与并行采样：局部修正 vs 全局重启",
        "顺序链擅长改细节，并行样本擅长换思路；最优比例随难度移动",
    )]

    # Left: parallel vs sequential
    p.append(text(190, 112, "并行采样", 12, INK, 700, "middle"))
    p.append(text(560, 112, "顺序修订", 12, INK, 700, "middle"))

    # parallel: 4 independent roots
    for i in range(4):
        x = 90 + i * 66
        p.append(dot(x, 140, 6, BLUE[0]))
        p.append(line(x, 146, x, 210, BLUE[0], 1.5))
        p.append(dot(x, 216, 6, BLUE[2], BLUE[0], 1.3))
        p.append(text(x, 238, f"y{i+1}", 9, MUTED, 400, "middle"))
    p.append(text(190, 262, "互不依赖，覆盖不同思路", 9.5, MUTED, 400, "middle"))

    # sequential chain
    xs = [470, 510, 550, 590, 630]
    for i in range(len(xs) - 1):
        p.append(line(xs[i] + 8, 160, xs[i + 1] - 8, 160, GREEN[0], 2, marker="arrow-green"))
    for i, x in enumerate(xs):
        p.append(dot(x, 160, 8, GREEN[2], GREEN[0], 1.5))
        p.append(text(x, 186, f"r{i+1}", 9, MUTED, 400, "middle"))
    p.append(text(560, 214, "每轮基于上一轮答案", 9.5, MUTED, 400, "middle"))
    p.append(text(560, 234, "局部爬山，容易陷在同一思路", 9.5, MUTED, 400, "middle"))

    # failure badge
    p.append(rect(470, 250, 200, 44, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(570, 268, "注意：约 38% 正确答案", 9.5, RED[3], 700, "middle"))
    p.append(text(570, 284, "会在下一轮被改错", 9.5, RED[3], 700, "middle"))

    # Right: ratio curves
    p.append(text(375, 330, "预算 128 时，顺序/并行比例与准确率（示意）", 11.5, INK, 700, "middle"))
    left, right, top, bottom = 90, 660, 350, 520

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v / 100 * (bottom - top)

    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text(left - 6, top - 8, "准确率", 9.5, MUTED, 400, "end"))
    p.append(text(left + 6, top + 16, "顺序修订占比 →", 9.5, MUTED, 400, "start"))
    for i, lab in enumerate(["0", "25%", "50%", "75%", "100%"]):
        x = left + i * (right - left) / 4
        p.append(text(x, bottom + 14, lab, 8.5, MUTED, 400, "middle"))

    def curve(peak, width, base):
        pts = []
        for i in range(41):
            t = i / 40
            v = base + 70 * math.exp(-((t - peak) ** 2) / (2 * width ** 2))
            pts.append((sx(t), sy(v)))
        return pts

    p.append(polyline(curve(0.88, 0.16, 18), GREEN[0], 2.6))
    p.append(polyline(curve(0.58, 0.20, 20), BLUE[0], 2.6))
    p.append(polyline(curve(0.42, 0.22, 16), PURPLE[0], 2.6))
    p.append(text(sx(0.80), sy(84), "简单题", 10, GREEN[3], 700))
    p.append(text(sx(0.52), sy(88), "中等题", 10, BLUE[3], 700))
    p.append(text(sx(0.28), sy(80), "难题", 10, PURPLE[3], 700))

    # optimum markers
    for t, color in ((0.88, GREEN), (0.58, BLUE), (0.42, PURPLE)):
        p.append(dot(sx(t), sy(18 + 70), 4.5, color[0]))

    p.append(rect(48, 548, 654, 40, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 573, "工程规则：简单题尽量顺序；难题保留并行重启；中等题取中间比例", 11, BLUE[3], 700, "middle"))

    p.append(footer("来源：论文 §6.2、Figure 7；曲线峰值位置为定性示意，不是论文原始数据。", 606))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 630
    p = [header(
        w, h,
        "交换律：难度与推理负载决定胜负",
        "等 FLOPs 下，小模型 + 测试时计算何时能替代 14 倍参数",
    )]

    # Left: phase map
    left, right, top, bottom = 80, 430, 130, 440

    def sx(d):  # difficulty 1..5
        return left + (d - 1) / 4 * (right - left)

    def sy(r):  # log10 R from -1..1.5
        return bottom - (r + 1) / 2.5 * (bottom - top)

    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    # 低难度 + 低 R 偏测试时；高难度 + 高 R 偏预训练
    boundary = []
    for i in range(41):
        d = 1 + i / 40 * 4
        log_r = 0.70 - 1.50 * (d - 1) / 4
        boundary.append((sx(d), sy(log_r)))
    # 绿色在下（低 R），橙色在上（高 R）
    p.append(f'<polygon points="{left},{bottom} {right},{bottom} ' +
             " ".join(f"{x:.1f},{y:.1f}" for x, y in reversed(boundary)) +
             f'" fill="{GREEN[1]}" opacity="0.85"/>')
    p.append(f'<polygon points="{left},{top} ' +
             " ".join(f"{x:.1f},{y:.1f}" for x, y in boundary) +
             f' {right},{top}" fill="{ORANGE[1]}" opacity="0.9"/>')
    p.append(polyline(boundary, RED[0], 2.2, dashed=True))

    p.append(text(sx(1.65), sy(-0.55), "测试时计算更划算", 11.5, GREEN[3], 700))
    p.append(text(sx(3.55), sy(0.75), "预训练更划算", 11.5, ORANGE[3], 700))

    # axes
    p.append(line(left, bottom, right + 4, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    for d in range(1, 6):
        p.append(text(sx(d), bottom + 20, str(d), 9.5, MUTED, 500, "middle"))
    p.append(text((left + right) / 2, bottom + 42, "题目难度（1 简单 → 5 最难）", 9.5, MUTED, 400, "middle"))
    for r, lab in ((-1, "0.1"), (-0.5, "0.32"), (0, "1"), (0.5, "3.2"), (1, "10"), (1.5, "32")):
        p.append(line(left, sy(r), right, sy(r), "#ffffff", 0.8, dashed=True))
        p.append(text(left - 8, sy(r) + 4, lab, 9, MUTED, 400, "end"))
    p.append(text(18, top - 12, "R = 推理 / 预训练", 9.5, MUTED, 400))

    # 三条 R 标记放在图内，避免和右侧卡片打架
    for r, lab, color in ((math.log10(0.16), "0.16", GREEN), (math.log10(0.79), "0.79", BLUE), (math.log10(22), "22", ORANGE)):
        p.append(line(left - 4, sy(r), left + 4, sy(r), color[0], 2.5))
        p.append(rect(left + 8, sy(r) - 12, 44, 17, "#ffffff", color[2], rx=4, opacity=0.95))
        p.append(text(left + 12, sy(r) + 1, f"R={lab}", 8.5, color[3], 600))

    # Right: formula card
    p.append(rect(480, 130, 232, 138, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(494, 156, "等 FLOPs 的推理倍率", 11, BLUE[3], 700))
    p.append(text(494, 184, "M + 3 × (M − 1) / R", 14, BLUE[0], 700))
    p.append(text(494, 208, "M ≈ 14，R = 推理/预训练", 9.5, MUTED, 400))
    p.append(text(494, 230, "R 越小，能花的推理算力越多", 9.5, BODY, 500))
    p.append(text(494, 250, "R 越大，测试时空间越小", 9.5, BODY, 500))

    # Right: three scenarios
    p.append(text(596, 304, "三种负载下的倍率", 11, INK, 700, "middle"))
    scenarios = [
        ("R = 0.16", "约 258×", "自改进 / 离线", GREEN),
        ("R = 0.79", "约 63×", "推理≈预训练", BLUE),
        ("R = 22", "约 16×", "在线大服务", ORANGE),
    ]
    y = 320
    for lab, mult, note, color in scenarios:
        p.append(rect(488, y, 216, 40, color[1], color[2], rx=7))
        p.append(text(500, y + 25, lab, 9.5, color[3], 700))
        p.append(text(570, y + 25, note, 8.5, MUTED, 400))
        p.append(text(698, y + 25, mult, 11, color[0], 700, "end"))
        y += 48

    # bottom caveats
    p.append(rect(48, 470, 654, 88, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 496, "前提 1：大模型那一侧只做贪心解码，没有额外测试时计算", 10.5, BODY, 600, "middle"))
    p.append(text(375, 518, "前提 2：大模型只放大参数、不增加预训练数据（LLaMA 式 scaling）", 10.5, BODY, 600, "middle"))
    p.append(text(375, 540, "前提 3：小模型的 base pass@1 必须非零；接近 0 时搜索无法创造正确答案", 10.5, BODY, 600, "middle"))

    p.append(footer("来源：论文 §7、Figure 9；左图边界为定性示意，右图倍率由论文公式在 M=14 时算出。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 650
    p = [header(
        w, h,
        "工程决策流：先看 pass@1，再选分配策略",
        "把论文的结论压成一张可执行的流程图",
    )]

    # start
    p.append(rect(255, 96, 240, 44, INK, None, rx=22))
    p.append(text(375, 123, "一道题 + 预算 N", 12, WHITE, 700, "middle"))
    p.append(line(375, 140, 375, 172, GRAY[0], 2, marker="arrow-gray"))

    # step 1
    p.append(rect(225, 172, 300, 52, BLUE[1], BLUE[2], rx=9))
    p.append(text(375, 194, "估计 base 模型的 pass@1", 11.5, BLUE[3], 700, "middle"))
    p.append(text(375, 214, "按难度分层，少量样本即可", 9.5, MUTED, 400, "middle"))

    # three branches
    branches = [
        (52, "≈ 0", "完全不会", "补 base / 预训练", RED),
        (268, "中等", "采得到，但少", "并行采样 / 束搜索", BLUE),
        (484, "较高", "接近正确", "顺序修订", GREEN),
    ]
    for x, cond, desc, action, color in branches:
        p.append(line(375, 224, x + 108, 276, GRAY[0], 1.6))
        p.append(rect(x, 276, 216, 46, color[1], color[2], rx=8))
        p.append(text(x + 108, 296, cond, 11.5, color[3], 700, "middle"))
        p.append(text(x + 108, 314, desc, 9, MUTED, 400, "middle"))
        p.append(line(x + 108, 322, x + 108, 350, color[0], 1.6, marker=f"arrow-{('red' if color is RED else 'blue' if color is BLUE else 'green')}"))
        p.append(rect(x, 350, 216, 44, "#ffffff", color[2], rx=8))
        p.append(text(x + 108, 377, action, 10.5, color[3], 700, "middle"))

    # merge to selector
    for x in (160, 376, 592):
        p.append(line(x, 394, 375, 438, GRAY[0], 1.4))
    p.append(rect(235, 438, 280, 48, TEAL[1], TEAL[2], rx=9))
    p.append(text(375, 459, "选择器：PRM / ORM / 多数投票", 11, TEAL[3], 700, "middle"))
    p.append(text(375, 477, "修订链必须选答案，不要信最后一轮", 9, MUTED, 400, "middle"))

    p.append(line(375, 486, 375, 514, GRAY[0], 2, marker="arrow-gray"))

    # evaluation
    p.append(rect(180, 514, 390, 48, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(375, 535, "等 FLOPs 评估 + 监控 reward hacking", 11, INK, 700, "middle"))
    p.append(text(375, 553, "把 R、验证器前向、难度估计都算进总账", 9, MUTED, 400, "middle"))

    # bottom checklist strip
    items = [
        ("简单题", "全顺序"),
        ("中等题", "顺序 + 并行"),
        ("难题", "补 base"),
        ("搜索", "低预算才用"),
    ]
    x = 52
    for a, b in items:
        p.append(rect(x, 584, 154, 42, "#eff6ff", "#bfdbfe", rx=8))
        p.append(text(x + 77, 601, a, 9, MUTED, 400, "middle"))
        p.append(text(x + 77, 618, b, 10.5, BLUE[3], 700, "middle"))
        x += 162

    p.append(footer("来源：论文 §3–§8 的工程化总结；流程是建议顺序，不是论文原文图。", 644))
    return "".join(p)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-two-axes": fig01,
        "fig02-proposer-verifier": fig02,
        "fig03-policy": fig03,
        "fig04-difficulty": fig04,
        "fig05-search": fig05,
        "fig06-search-results": fig06,
        "fig07-revision": fig07,
        "fig08-exchange": fig08,
        "fig09-checklist": fig09,
    }
    for name, fn in figs.items():
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
