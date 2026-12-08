#!/usr/bin/env python3
"""Generate the ten diagrams for the ScaleRL article.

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
    width = w if w else max(46, len(label) * 12 + 16)
    return (
        rect(x, y, width, 24, color[1], color[2], rx=12)
        + text(x + width / 2, y + 16, label, 10.5, color[3], 600, "middle")
    )


def cards_row(p, items, x0, y0, w, h, gap, colors):
    for i, (title, line1, line2) in enumerate(items):
        x = x0 + i * (w + gap)
        c = colors[i]
        p.append(rect(x, y0, w, h, c[1], c[2], rx=10))
        p.append(rect(x, y0, 6, h, c[0], None, rx=3))
        p.append(text(x + 18, y0 + 30, title, 13, c[3], 700))
        p.append(text(x + 18, y0 + 56, line1, 10.5, BODY, 500))
        p.append(text(x + 18, y0 + 76, line2, 10.5, BODY, 500))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 620
    p = [header(
        w, h,
        "RL 的算力账本已经翻篇",
        "预训练有 scaling law，RL 后训练还没有；论文想补上这把尺子",
    )]

    stats = [
        ("10 万 H800 小时", "DeepSeek-R1-Zero 的 RL 算力", "约为其预训练的 3.75%"),
        ("> 10×", "o1 到 o3 的 RL 算力增长", "Grok-3 到 Grok-4 类似"),
        ("40 万 GB200 小时", "本论文累计实验量", "最大单次 10 万小时"),
    ]
    cards_row(p, stats, 40, 104, 210, 104, 20, [BLUE, ORANGE, TEAL])

    # left: three questions
    p.append(text(60, 252, "于是有三个问题没有答案", 12.5, INK, 700))
    qs = [
        ("怎么扩？", "算力加到哪里，性能才会继续涨"),
        ("扩什么？", "模型、上下文、批量，还是每提示生成数"),
        ("怎么判断？", "一个方法能不能扩，能不能提前知道"),
    ]
    y = 274
    for i, (q, a) in enumerate(qs):
        p.append(rect(48, y, 320, 62, "#f8fafc", "#e2e8f0", rx=8))
        p.append(text(64, y + 25, q, 12, BLUE[3], 700))
        p.append(text(64, y + 45, a, 10, MUTED, 400))
        y += 70

    # right: paper's answer
    p.append(rect(400, 246, 312, 226, BLUE[1], BLUE[2], rx=10))
    p.append(text(418, 274, "论文的做法", 12.5, BLUE[3], 700))
    steps = [
        ("① 拟合", "把通过率 vs 算力拟合成 sigmoid"),
        ("② 读数", "A 看天花板，B 和 C_mid 看效率"),
        ("③ 外推", "用一半预算预测剩余预算"),
        ("④ 验证", "跑到 10 万小时，看预测准不准"),
    ]
    yy = 300
    for k, v in steps:
        p.append(text(418, yy, k, 11, BLUE[3], 700))
        p.append(text(468, yy, v, 10.5, BODY, 500))
        yy += 38

    # bottom band
    p.append(rect(40, 500, 670, 70, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 526, "核心判断：不是“这个配方在小预算下分数高”，而是“它的曲线还能不能往上走”", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 548, "前者是排行榜，后者才是 scaling", 10.5, BODY, 500, "middle"))

    p.append(footer("来源：论文摘要、§1；DeepSeek-R1-Zero 的 3.75% 为论文引用的口径。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 640
    p = [header(
        w, h,
        "一条 sigmoid 曲线，三个参数",
        "A 是天花板，B 和 C_mid 是到达天花板的快慢",
    )]

    left, right, top, bottom = 70, 430, 120, 400

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v * (bottom - top)

    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(5):
        y = bottom - i * (bottom - top) / 4
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 8, y + 4, f"{i*25}", 9, MUTED, 400, "end"))
    p.append(text(14, top - 12, "验证通过率（%）", 10, MUTED, 400))
    p.append(text((left + right) / 2, bottom + 34, "训练算力（log）", 10, MUTED, 400, "middle"))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))

    A, Cmid, B, R0 = 0.88, 0.42, 1.8, 0.18

    def curve(t):
        c = 10 ** (t * 3.2 - 1.2)
        cmid = 10 ** (Cmid * 3.2 - 1.2)
        return R0 + (A - R0) / (1 + (cmid / c) ** B)

    pts = [(sx(i / 80), sy(curve(i / 80))) for i in range(81)]
    p.append(polyline(pts, BLUE[0], 3))

    # asymptote
    p.append(line(left, sy(A), right, sy(A), RED[0], 1.3, dashed=True))
    p.append(text(right - 4, sy(A) - 8, "A：渐近性能（天花板）", 10.5, RED[3], 700, "end"))

    # half point
    half = sy((A + R0) / 2)
    p.append(line(left, half, sx(Cmid), half, GREEN[0], 1.2, dashed=True))
    p.append(line(sx(Cmid), half, sx(Cmid), bottom, GREEN[0], 1.2, dashed=True))
    p.append(dot(sx(Cmid), half, 4.5, GREEN[0]))
    p.append(text(sx(Cmid) + 8, half - 8, "C_mid：半程算力点", 10, GREEN[3], 700))
    p.append(text(sx(Cmid) + 8, bottom - 10, "越小越早进入快速段", 9, MUTED, 400))

    # steepness annotation
    p.append(text(sx(0.72), sy(0.40), "B：曲线陡峭度", 10, BLUE[3], 700))
    p.append(text(sx(0.72), sy(0.35), "越大效率越高", 9, MUTED, 400))
    p.append(rect(sx(0.30), sy(0.30), 124, 34, "#eff6ff", "#bfdbfe", rx=6))
    p.append(text(sx(0.30) + 62, sy(0.30) + 21, "R_C = R_0 + (A−R_0)/(1+(C_mid/C)^B)", 8.2, BLUE[3], 600, "middle"))

    # right: power law vs sigmoid
    p.append(text(565, 118, "同一段数据，两种外推", 11.5, INK, 700, "middle"))
    rx0, ry0, rw, rh = 470, 140, 250, 250
    p.append(rect(rx0, ry0, rw, rh, "#fbfdff", "#e2e8f0", rx=6))
    p.append(line(rx0, ry0 + rh, rx0 + rw, ry0 + rh, LINE, 1.1))
    p.append(line(rx0, ry0, rx0, ry0 + rh, LINE, 1.1))
    p.append(text(rx0 + rw / 2, ry0 + rh + 24, "算力（log）", 9, MUTED, 400, "middle"))
    p.append(text(rx0 - 4, ry0 - 8, "通过率", 9, MUTED, 400, "end"))

    def rxs(t):
        return rx0 + 14 + t * (rw - 24)

    def rys(v):
        return ry0 + rh - 16 - v * (rh - 40)

    # observed points
    for i in range(9):
        t = 0.04 + i * 0.085
        c = 10 ** (t * 3.2 - 1.2)
        v = 0.18 + (0.645 - 0.18) / (1 + (10 ** (0.42 * 3.2 - 1.2) / c) ** 1.7)
        p.append(dot(rxs(t), rys(v), 3.2, BLUE[0], WHITE, 1))

    # power law extrapolation
    pl = [(rxs(t), rys(0.18 + (1.0 - 0.18) * (1 - math.exp(-t * 2.2)))) for i in range(61) for t in [i / 60]]
    p.append(polyline(pl, ORANGE[0], 2.3, dashed=True))
    p.append(text(rxs(0.60), rys(0.92), "幂律外推：A → 1.0", 9, ORANGE[3], 700))

    sig = [(rxs(t), rys(0.18 + (0.645 - 0.18) / (1 + (10 ** (0.42 * 3.2 - 1.2) / (10 ** (t * 3.2 - 1.2))) ** 1.7))) for i in range(61) for t in [i / 60]]
    p.append(polyline(sig, GREEN[0], 2.6))
    p.append(text(rxs(0.52), rys(0.66), "sigmoid：A ≈ 0.645", 9, GREEN[3], 700))

    # bottom band
    p.append(rect(40, 500, 670, 88, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(375, 526, "为什么不用幂律？指标有界、评估点少、早期外推更稳", 11.5, TEAL[3], 700, "middle"))
    p.append(text(375, 548, "10 万小时主实验只有约 75 个评估点；幂律换一个拟合窗口，答案就变", 10.5, BODY, 500, "middle"))
    p.append(text(375, 570, "在算力远大于 C_mid 的高算力段，sigmoid 又近似退化为幂律", 10.5, BODY, 500, "middle"))

    p.append(footer("来源：论文 §2.1、附录 A.4；左图为参数示意，不是具体实验曲线。", 612))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 600
    p = [header(
        w, h,
        "三条原则：天花板、苦涩教训、常识重估",
        "它们不是三个技巧，而是阅读任何 RL 曲线的三个坐标",
    )]

    items = [
        ("01", "天花板不是通用的", "损失函数、FP32、批量会改变 A", "FP32 让 A 从 0.52 到 0.61", BLUE),
        ("02", "小预算赢家可能输", "低算力上升快，不代表渐近值高", "小批量早期好，大算力掉队", ORANGE),
        ("03", "很多技巧只改效率", "聚合、归一化、课程、长度惩罚", "主要动 B，不大动 A", TEAL),
    ]
    y = 104
    for num, title, line1, line2, c in items:
        p.append(rect(48, y, 654, 108, c[1], c[2], rx=10))
        p.append(rect(48, y, 8, 108, c[0], None, rx=4))
        p.append(text(76, y + 40, num, 22, c[0], 800))
        p.append(text(126, y + 34, title, 15, c[3], 700))
        p.append(text(126, y + 60, line1, 10.8, BODY, 500))
        p.append(text(126, y + 82, line2, 10.8, MUTED, 400))
        y += 120

    # decision order
    p.append(rect(48, 470, 654, 66, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(70, 496, "决策顺序", 11.5, BLUE[3], 700))
    p.append(text(160, 496, "先选能抬高 A 的设计", 11, BODY, 600))
    p.append(line(310, 492, 350, 492, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(text(362, 496, "再在同等 A 下优化 B 和 C_mid", 11, BODY, 600))
    p.append(text(70, 520, "理由：A 决定算力足够大时的最终位置；B 只是让你更早到达那里", 9.8, MUTED, 400))

    p.append(footer("来源：论文 §1、§3、§4、附录 A.8；数字为 8B dense 的默认设置。", 576))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 650
    p = [header(
        w, h,
        "ScaleRL：七个组件分布在一条流水线上",
        "目标不是单点提分，而是让曲线稳定、可外推",
    )]

    # pipeline
    p.append(rect(40, 100, 670, 116, "#fbfdff", "#e2e8f0", rx=10))
    boxes = [
        (60, "提示批次", "48 × 16 = 768", BLUE),
        (212, "生成器 ×64", "推理 kernel", TEAL),
        (384, "训练器 ×16", "FSDP 更新", PURPLE),
        (546, "权重回推", "PipelineRL-8", ORANGE),
    ]
    for x, t1, t2, c in boxes:
        p.append(rect(x, 118, 138, 80, c[1], c[2], rx=8))
        p.append(text(x + 69, 146, t1, 11.5, c[3], 700, "middle"))
        p.append(text(x + 69, 170, t2, 9.5, MUTED, 400, "middle"))
    p.append(line(198, 158, 208, 158, LINE, 1.8, marker="arrow"))
    p.append(line(350, 158, 380, 158, LINE, 1.8, marker="arrow"))
    p.append(line(522, 158, 542, 158, LINE, 1.8, marker="arrow"))
    # feedback arrow
    p.append(line(615, 206, 615, 228, ORANGE[0], 1.8))
    p.append(line(615, 228, 129, 228, ORANGE[0], 1.8))
    p.append(line(129, 228, 129, 202, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(text(372, 222, "流式：训练一完成就推给生成器", 9.5, ORANGE[3], 600, "middle"))

    # components left
    p.append(text(60, 272, "七件套 + 长度控制", 13, INK, 700))
    comps = [
        ("PipelineRL-8", "异步流式，最多领先 8 步", TEAL),
        ("CISPO 损失", "截断重要性采样 + 朴素策略梯度", BLUE),
        ("FP32 logits", "生成器与训练器头部都用 FP32", PURPLE),
        ("提示级聚合", "每个提示等权", GREEN),
        ("批级优势归一化", "按整批标准差归一", ORANGE),
        ("零方差过滤", "只把非零方差提示计入有效批", RED),
        ("No-Positive-Resampling", "历史通过率 ≥ 0.9 永久移除", GRAY),
        ("强制打断", "10k–12k 随机位置插入结束语", TEAL),
    ]
    y = 292
    for i, (t1, t2, c) in enumerate(comps):
        col = i % 2
        row = i // 2
        x = 48 + col * 332
        yy = y + row * 52
        p.append(rect(x, yy, 318, 42, c[1], c[2], rx=7))
        p.append(text(x + 12, yy + 18, t1, 10.5, c[3], 700))
        p.append(text(x + 12, yy + 34, t2, 9.2, MUTED, 400))

    # classification band
    p.append(rect(48, 512, 654, 86, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(70, 538, "抬天花板 A", 11.5, BLUE[3], 700))
    p.append(text(70, 558, "损失函数、FP32、批量、模型规模", 10.5, BODY, 500))
    p.append(text(70, 578, "这类选择决定“最终能到哪”", 9.8, MUTED, 400))
    p.append(line(400, 522, 400, 590, BLUE[2], 1.2))
    p.append(text(420, 538, "提效率 B / C_mid", 11.5, GREEN[3], 700))
    p.append(text(420, 558, "异步方案、聚合、归一化、过滤、课程", 10.5, BODY, 500))
    p.append(text(420, 578, "这类选择决定“多快能到”", 9.8, MUTED, 400))

    p.append(footer("来源：论文 §3–§4、Equation 6；流水线为示意，GPU 数为 80 卡实验的 64/16 切分。", 626))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 600
    p = [header(
        w, h,
        "同步 off-policy 与流式 PipelineRL",
        "同样的 GPU 小时，谁的空闲气泡更少",
    )]

    # top timeline: PPO-off-policy
    p.append(text(48, 108, "PPO-off-policy：生成与训练交替", 11.5, INK, 700))
    x = 48
    phases = [
        ("生成", 110, TEAL), ("训练 k 步", 66, PURPLE), ("等待", 22, GRAY),
        ("生成", 110, TEAL), ("训练 k 步", 66, PURPLE), ("等待", 22, GRAY),
        ("生成", 110, TEAL), ("训练", 45, PURPLE),
    ]
    for label, ww, c in phases:
        p.append(rect(x, 122, ww, 48, c[1], c[2], rx=5))
        p.append(text(x + ww / 2, 150, label, 9.5, c[3], 600, "middle"))
        x += ww + 3
    p.append(text(660, 118, "空泡", 9.5, RED[3], 700, "end"))
    p.append(text(660, 136, "= 算力闲置", 9, MUTED, 400, "end"))

    # bottom timeline: PipelineRL
    p.append(text(48, 222, "PipelineRL：生成器连续产出，权重即时回推", 11.5, INK, 700))
    p.append(rect(48, 236, 650, 40, TEAL[1], TEAL[2], rx=5))
    p.append(text(373, 260, "生成器：持续生成，不等待整批", 10, TEAL[3], 700, "middle"))
    p.append(rect(48, 282, 650, 34, PURPLE[1], PURPLE[2], rx=5))
    p.append(text(373, 303, "训练器：按批更新，完成后立刻广播权重", 10, PURPLE[3], 700, "middle"))
    for xx in (170, 300, 430, 560):
        p.append(line(xx, 236, xx, 282, ORANGE[0], 1.3, dashed=True))
        p.append(dot(xx, 236, 3.5, ORANGE[0]))
    p.append(text(620, 232, "↑ 权重回推", 9, ORANGE[3], 700))

    # comparison table
    p.append(text(375, 356, "两种方案在 8B 上的读数", 11.5, INK, 700, "middle"))
    rows = [
        ("方案", "A", "B", "说明"),
        ("PipelineRL-8", "相近", "更高", "空闲更少，单位 GPU 小时有效 token 更多"),
        ("PPO-off-policy-8", "相近", "更低", "训练器更新时生成器等待，分布错配更大"),
        ("LOO 撤掉 PipelineRL", "0.605", "1.89", "原始拟合；固定 A 后 2.01 → 1.89"),
    ]
    y = 370
    for i, row in enumerate(rows):
        bg = "#f1f5f9" if i == 0 else ("#ffffff" if i % 2 else "#fafafa")
        p.append(rect(48, y, 654, 36, bg, "#e2e8f0", rx=4))
        p.append(text(62, y + 23, row[0], 10, INK if i == 0 else BODY, 700 if i == 0 else 500))
        p.append(text(250, y + 23, row[1], 10, RED[3] if row[1] == "更高" else BODY, 600))
        p.append(text(330, y + 23, row[2], 10, GREEN[3] if row[2] == "更高" else BODY, 600))
        p.append(text(410, y + 23, row[3], 9.5, MUTED, 400))
        y += 38

    p.append(rect(48, 534, 654, 48, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(64, 555, "读法：异步首先是一笔效率账；论文认为它也可能影响天花板，", 10, ORANGE[3], 700))
    p.append(text(64, 571, "但在 8B 这组实验里，可测到的主要是 B。", 10, BODY, 500))

    p.append(footer("来源：论文 §3.1、Figure 4、附录 A.11；A/B 为相对定性描述，精确值见 LOO 表。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 640
    p = [header(
        w, h,
        "留一法：A 差不多，差在 B",
        "固定 A=0.605 后重新拟合，效率高低才可比",
    )]

    data = [
        ("ScaleRL", 2.01, "完整配方", GREEN),
        ("去 FP32", 1.97, "数值修正", BLUE),
        ("去掉 PipelineRL", 1.89, "改回 PPO-off-policy", TEAL),
        ("样本平均", 1.84, "改回 sample average", PURPLE),
        ("改回 DAPO", 1.83, "损失函数", ORANGE),
        ("提示级优势归一化", 1.82, "改回 prompt level", BLUE),
        ("长度惩罚", 1.75, "替换强制打断", ORANGE),
        ("全批计入", 1.69, "去掉零方差过滤", RED),
        ("均匀采样", 1.62, "去掉 No-Positive", RED),
    ]
    left, right = 230, 690
    top = 112
    row_h = 48
    vmax = 2.1

    def bx(v):
        return left + (v / vmax) * (right - left)

    for i in range(5):
        x = bx(i * 0.5)
        p.append(line(x, top - 8, x, top + row_h * len(data) - 6, GRID, 1))
        p.append(text(x, top + row_h * len(data) + 14, f"{i*0.5:.1f}", 8.5, MUTED, 400, "middle"))
    p.append(text((left + right) / 2, top + row_h * len(data) + 34, "固定 A 后的效率指数 B", 9.5, MUTED, 400, "middle"))

    for i, (label, val, note, c) in enumerate(data):
        y = top + i * row_h
        p.append(text(218, y + 16, label, 9.8, INK if i == 0 else BODY, 700 if i == 0 else 500, "end"))
        p.append(text(218, y + 31, note, 7.8, MUTED, 400, "end"))
        p.append(rect(left, y + 6, bx(val) - left, 20, c[2], c[0], rx=3))
        p.append(text(bx(val) + 6, y + 21, f"{val:.2f}", 9.8, c[3], 700))

    p.append(rect(48, 566, 654, 46, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(64, 586, "注意：直接比原始 B 会被不同的 A 污染；", 9.8, RED[3], 700))
    p.append(text(64, 602, "固定 A 后，ScaleRL 最高，课程与零方差过滤的贡献最大。", 9.8, BODY, 500))

    p.append(footer("来源：论文 Figure 7、附录 A.9；数值为固定 A=0.605 后的 B。", 626))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 640
    p = [header(
        w, h,
        "10 万小时外推：预测曲线贴住真实训练",
        "只用前 5 万小时拟合，外推到 10 万小时",
    )]

    # left chart
    left, right, top, bottom = 66, 410, 118, 396

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - (v - 0.40) / (0.75 - 0.40) * (bottom - top)

    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(5):
        v = 0.40 + i * 0.0875
        y = sy(v)
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 8, y + 4, f"{v:.2f}", 8.5, MUTED, 400, "end"))
    p.append(text(10, top - 12, "验证通过率", 9.5, MUTED, 400))
    p.append(text((left + right) / 2, bottom + 32, "GPU 小时（log）", 9.5, MUTED, 400, "middle"))
    p.append(line(left, bottom, right, bottom, LINE, 1.1))
    p.append(line(left, top, left, bottom, LINE, 1.1))

    for t, lab in [(0.0, "1k"), (0.35, "5k"), (0.6, "16k"), (0.85, "50k"), (1.0, "100k")]:
        p.append(text(sx(t), bottom + 14, lab, 8, MUTED, 400, "middle"))

    A8, C8, B8 = 0.645, 4200, 1.7

    def c8(t):
        c = 10 ** (3 + 2 * t)
        return 0.405 + (A8 - 0.405) / (1 + (C8 / c) ** B8)

    fit = [(sx(i / 50 * 0.85), sy(c8(i / 50 * 0.85))) for i in range(51)]
    ext = [(sx(0.85 + i / 30 * 0.15), sy(c8(0.85 + i / 30 * 0.15))) for i in range(31)]
    p.append(polyline(fit, BLUE[0], 2.6))
    p.append(polyline(ext, BLUE[0], 2.2, dashed=True))
    for i in range(11):
        t = 0.04 + i * 0.078
        p.append(dot(sx(t), sy(c8(t)), 3, BLUE[0], WHITE, 1))
    for t in (0.87, 0.90, 0.93, 0.96, 0.99):
        p.append(dot(sx(t), sy(c8(t) + 0.006), 3, BLUE[0], WHITE, 1))
    p.append(text(sx(0.50), sy(0.585), "8B dense", 9.5, BLUE[3], 700))
    p.append(text(sx(0.50), sy(0.560), "A = 0.645", 8.8, MUTED, 400))

    # Scout
    A2, C2, B2 = 0.710, 1700, 1.65
    def c2(t):
        c = 10 ** (3 + 2 * t)
        return 0.52 + (A2 - 0.52) / (1 + (C2 / c) ** B2)
    sc = [(sx(i / 50 * 0.55), sy(c2(i / 50 * 0.55))) for i in range(51)]
    p.append(polyline(sc, ORANGE[0], 2.4, dashed=True))
    p.append(text(sx(0.12), sy(0.695), "Scout MoE", 9.5, ORANGE[3], 700))
    p.append(text(sx(0.12), sy(0.672), "A = 0.710", 8.8, MUTED, 400))

    # right table
    p.append(text(585, 110, "跨配方：同 A 比 B", 11.5, INK, 700, "middle"))
    rows = [
        ("ScaleRL", "1.97", "0.610", GREEN),
        ("MiniMax", "1.77", "0.610", BLUE),
        ("Magistral", "1.44", "0.535", ORANGE),
        ("Qwen2.5 DAPO", "1.85", "0.515", PURPLE),
        ("DeepSeek GRPO", "1.17", "0.490", RED),
    ]
    p.append(rect(448, 124, 264, 30, "#f1f5f9", None, rx=4))
    p.append(text(462, 144, "配方", 9.5, INK, 700))
    p.append(text(600, 144, "B", 9.5, INK, 700))
    p.append(text(680, 144, "A", 9.5, INK, 700, "end"))
    y = 154
    for name, b, a, c in rows:
        p.append(rect(448, y, 264, 38, c[1] if name == "ScaleRL" else WHITE, c[2] if name == "ScaleRL" else "#e2e8f0", rx=4))
        p.append(text(462, y + 24, name, 9.5, c[3] if name == "ScaleRL" else BODY, 700 if name == "ScaleRL" else 500))
        p.append(text(600, y + 24, b, 9.5, c[3], 700))
        p.append(text(680, y + 24, a, 9.5, c[3], 700, "end"))
        y += 42

    p.append(rect(448, 382, 264, 84, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(460, 404, "读法提醒", 10, ORANGE[3], 700))
    p.append(text(460, 424, "ScaleRL 与 MiniMax 的 A 打平；", 9.2, BODY, 500))
    p.append(text(460, 440, "优势在 B（1.97 vs 1.77）。", 9.2, BODY, 500))
    p.append(text(460, 456, "说“A 更高”并不准确。", 9.2, RED[3], 600))

    # bottom
    p.append(rect(40, 510, 670, 84, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(375, 536, "外推稳健性：1.5k–50k、0–50k、5k–50k 都给出 A≈0.645", 11, TEAL[3], 700, "middle"))
    p.append(text(375, 558, "只有包含极低算力段的 0–100k 给出 0.655，仍在 ±0.02 误差内", 10.2, BODY, 500, "middle"))
    p.append(text(375, 578, "Scout 用前 16k 拟合、外推到 45k，实际训练 50k；约 1/6 算力超过 8B 最终表现", 10.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 Figure 1、Figure 2、§5、附录 A.7；左图为示意曲线，非逐点复刻。", 616))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 640
    p = [header(
        w, h,
        "四条 scaling 轴：哪个旋钮真的抬天花板",
        "看 A 的变化，也看 C_mid 的代价",
    )]

    panels = [
        (40, 100, "模型规模", "8B → Scout 17B×16", "A: 0.610 → 0.710", "起点更高，B 和 C_mid 并不更好", "起点与天花板都更高", GREEN),
        (390, 100, "生成长度", "14k → 32k", "A: 0.610 → 0.645", "C_mid: 2.5k → 11.3k", "抬天花板，早期更慢", BLUE),
        (40, 330, "全局批量", "768 → 2048", "A: 0.610 → 0.645", "C_mid: 2.5k → 10.9k", "先输后赢，下游更稳", ORANGE),
        (390, 330, "每提示生成数", "16 → 8 / 24 / 32", "A: 0.585–0.595", "B: 2.07–2.44", "中等批量下二阶选择", PURPLE),
    ]
    for x, y, title, sub, l1, l2, verdict, c in panels:
        p.append(rect(x, y, 320, 206, c[1], c[2], rx=10))
        p.append(text(x + 18, y + 30, title, 13.5, c[3], 700))
        p.append(text(x + 18, y + 52, sub, 10, MUTED, 400))
        p.append(text(x + 18, y + 84, l1, 11, BODY, 600))
        p.append(text(x + 18, y + 106, l2, 11, BODY, 600))
        p.append(rect(x + 18, y + 128, 284, 56, "#ffffff", c[2], rx=8))
        p.append(text(x + 30, y + 150, "结论", 9.2, MUTED, 400))
        p.append(text(x + 30, y + 170, verdict, 10.8, c[3], 700,  ))

    p.append(rect(40, 558, 670, 46, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(56, 578, "共同点：四条轴的早期外推都贴住了延长的训练曲线；", 9.8, BLUE[3], 700))
    p.append(text(56, 594, "差别在“用多少算力换多少 A”，而不是“能不能预测”。", 9.8, BODY, 500))

    p.append(footer("来源：论文 §5、Table 1；A/B/C_mid 为各自独立拟合，跨模型不可直接横比。", 626))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 620
    p = [header(
        w, h,
        "稳定性：截断率是最诚实的警报器",
        "一条训不到大算力的曲线，谈不上外推",
    )]

    # left: truncation zones
    left, right, top, bottom = 70, 410, 118, 390

    def sy(v):
        return bottom - v / 20 * (bottom - top)

    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(5):
        v = i * 5
        y = sy(v)
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 8, y + 4, f"{v}%", 8.5, MUTED, 400, "end"))
    p.append(text(10, top - 12, "截断率", 9.5, MUTED, 400))
    p.append(text((left + right) / 2, bottom + 30, "训练进程", 9.5, MUTED, 400, "middle"))

    # danger band
    p.append(rect(left, sy(15), right - left, sy(10) - sy(15), "#fef2f2", None, rx=0, opacity=0.9))
    p.append(text(right - 8, sy(15) + 18, "10%–15%：批量 768 下失稳区", 9, RED[3], 700, "end"))
    p.append(line(left, sy(5), right, sy(5), GREEN[0], 1.1, dashed=True))
    p.append(text(right - 8, sy(5) - 10, "5%", 8.5, GREEN[3], 600, "end"))

    def prog(x):
        return left + x * (right - left)

    scale = [(prog(i / 40), sy(4.2 + 0.6 * math.sin(i / 3))) for i in range(41)]
    p.append(polyline(scale, BLUE[0], 2.4))
    p.append(text(prog(0.04), sy(9.2), "ScaleRL 8B：>90% 时间 <5%", 9, BLUE[3], 700))

    scout = [(prog(i / 40), sy(1.3 + 0.3 * math.sin(i / 2))) for i in range(41)]
    p.append(polyline(scout, GREEN[0], 2.2))
    p.append(text(prog(0.04), sy(2.6), "Scout：>90% 步低于 1%", 9, GREEN[3], 700))

    bs = [(prog(i / 40), sy(6.2 + 0.7 * math.sin(i / 2.4))) for i in range(41)]
    p.append(polyline(bs, ORANGE[0], 2.0, dashed=True))
    p.append(text(prog(0.64), sy(8.2), "批量 2048：偶尔 ~7%", 9, ORANGE[3], 700))

    # right: entropy note
    p.append(rect(430, 112, 282, 128, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(446, 138, "熵不是可靠的性能代理", 11, INK, 700))
    p.append(text(446, 162, "批量 768 与 2048：", 9.8, BODY, 500))
    p.append(text(446, 182, "每步熵轨迹几乎相同", 9.8, BODY, 500))
    p.append(text(446, 204, "但 2048 的下游表现明显更好", 9.8, RED[3], 600))
    p.append(text(446, 226, "结论：别只用熵预测性能", 9.2, MUTED, 400))

    p.append(rect(430, 256, 282, 128, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(446, 282, "大模型更稳", 11, ORANGE[3], 700))
    p.append(text(446, 306, "Scout 指令跟随更强，", 9.8, BODY, 500))
    p.append(text(446, 326, "打断信号更有效；", 9.8, BODY, 500))
    p.append(text(446, 348, "8B 上有效的长度惩罚，", 9.8, BODY, 500))
    p.append(text(446, 368, "不一定能替代打断。", 9.8, BODY, 500))

    # bottom checklist
    p.append(rect(40, 478, 670, 78, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(56, 502, "工程动作", 10.5, TEAL[3], 700))
    p.append(text(126, 502, "截断率 >10%：先查长度预算、打断机制、有效批量", 9.8, BODY, 500))
    p.append(text(126, 522, "别急着调学习率；先确认批量是否被截断悄悄变小", 9.8, BODY, 500))
    p.append(text(126, 542, "增大批量/上下文会改 C_mid，要配更长预算和更稳的数值设置", 9.8, BODY, 500))

    p.append(footer("来源：论文附录 A.12、A.15；曲线为示意，具体截断率见原文。", 602))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 620
    p = [header(
        w, h,
        "工程决策流：先稳定，再比 A，最后比 B",
        "把论文的实验阶梯变成团队的检查顺序",
    )]

    steps = [
        ("1", "固定评测口径", "同模型、同数据、同奖励；留出 1k 提示", BLUE),
        ("2", "小规模前向消融", "3.5k–4k GPU 小时；先筛掉不稳定候选", TEAL),
        ("3", "合成候选配方", "把抬 A 的选择放一起，保留稳定器", PURPLE),
        ("4", "16k 留一法", "前 8k 拟合、后 8k 外推；固定 A 比 B", ORANGE),
        ("5", "大规模验证", "30k–100k；一半预算拟合，一半预算检验", GREEN),
    ]
    y = 104
    for num, title, desc, c in steps:
        p.append(rect(48, y, 350, 78, c[1], c[2], rx=10))
        p.append(dot(84, y + 39, 18, c[0]))
        p.append(text(84, y + 45, num, 13, WHITE, 800, "middle"))
        p.append(text(120, y + 32, title, 12.5, c[3], 700))
        p.append(text(120, y + 55, desc, 9.5, BODY, 500))
        if num != "5":
            p.append(line(84, y + 78, 84, y + 88, c[0], 1.6))
        y += 88

    # right side checks
    p.append(rect(430, 104, 282, 386, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(446, 130, "每一步都要问", 11, INK, 700))
    checks = [
        "A 的差是否超过 ±0.02？",
        "B 是否在同 A 下比较？",
        "截断率是否 <5%？",
        "有效批量是否被截断吃掉？",
        "下游是否与验证集同向？",
        "换拟合窗口结论是否稳定？",
    ]
    yy = 158
    for c in checks:
        p.append(text(446, yy, "□", 12, MUTED, 500))
        p.append(text(464, yy, c, 9.8, BODY, 500))
        yy += 38

    p.append(rect(430, 504, 282, 58, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(446, 526, "不要做的事", 9.8, BLUE[3], 700))
    p.append(text(446, 546, "用固定预算点的分数代替渐近值", 9.5, BODY, 500))

    p.append(rect(48, 542, 350, 46, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(64, 562, "反例：小批量早期分数更高，", 9.5, RED[3], 700))
    p.append(text(64, 578, "但大算力下 A 更低、下游停滞。", 9.5, BODY, 500))

    p.append(footer("来源：论文 §3–§5；流程为对论文实验阶梯的工程化改写。", 606))
    return "".join(p)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-rl-compute-gap": fig01,
        "fig02-sigmoid": fig02,
        "fig03-three-principles": fig03,
        "fig04-scalerl-recipe": fig04,
        "fig05-async-pipeline": fig05,
        "fig06-loo": fig06,
        "fig07-100k": fig07,
        "fig08-scaling-axes": fig08,
        "fig09-stability": fig09,
        "fig10-checklist": fig10,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
