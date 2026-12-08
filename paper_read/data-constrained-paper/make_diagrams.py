#!/usr/bin/env python3
"""Generate the nine diagrams for the data-constrained scaling article.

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


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 610
    p = [header(w, h, "数据墙：token 需求会先撞上可用文本",
                "论文的问题不是“模型还能不能更大”，而是“数据不够时算力往哪放”")]

    # Left: schematic demand curve vs supply ceiling
    left, right, top, bottom = 78, 388, 128, 408
    plot_w = right - left
    plot_h = bottom - top

    def sx(lc):  # log10 compute 19..25
        return left + (lc - 19) / 6 * plot_w

    def sy(ld):  # log10 tokens 9..14
        return bottom - (ld - 9) / 5 * plot_h

    p.append(rect(left, top, plot_w, plot_h, "#fbfdff", "#e2e8f0", rx=4))
    for ld in (10, 11, 12, 13):
        p.append(line(left, sy(ld), right, sy(ld), GRID, 1))
        p.append(text(left - 8, sy(ld) + 4, f"10^{ld}", 9.5, MUTED, 400, "end"))
    for lc in (20, 21, 22, 23, 24):
        p.append(line(sx(lc), top, sx(lc), bottom, GRID, 1))
        p.append(text(sx(lc), bottom + 20, f"10^{lc}", 9.5, MUTED, 400, "middle"))

    p.append(line(left, bottom, right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 4, top - 12, "所需 token D（log）", 10, MUTED, 400, "start"))
    p.append(text((left + right) / 2, bottom + 42, "训练算力 C（log FLOPs）", 10, MUTED, 400, "middle"))

    # Chinchilla demand: D = sqrt(C/0.3)
    pts = []
    for i in range(61):
        lc = 19 + i * 6 / 60
        c = 10 ** lc
        d = math.sqrt(c / 0.3)
        if 10 ** 9 <= d <= 10 ** 14:
            pts.append((sx(lc), sy(math.log10(d))))
    p.append(polyline(pts, BLUE[0], 2.6))
    p.append(text(sx(20.2), sy(10.15), "Chinchilla：D ∝ C^0.5", 10.5, BLUE[3], 700))

    # Supply ceiling (schematic)
    p.append(line(left, sy(12.0), right, sy(12.0), RED[0], 1.8, dashed=True))
    p.append(text(left + 8, sy(12.0) - 8, "可用唯一文本（示意）", 10, RED[3], 600, "start"))

    # intersection at D=1e12 -> C=3e23
    xi, yi = sx(math.log10(3e23)), sy(12)
    p.append(dot(xi, yi, 5, RED[0]))
    p.append(text(xi + 10, yi - 12, "数据墙", 11, RED[3], 700))
    p.append(rect(xi - 130, yi - 56, 118, 40, "#fef2f2", "#fca5a5", rx=6))
    p.append(text(xi - 122, yi - 38, "之后只能重复、", 9.5, RED[3], 600))
    p.append(text(xi - 122, yi - 23, "补代码或放宽过滤", 9.5, RED[3], 600))

    # Right: three levers
    p.append(text(420, 116, "三条应对路径", 12.5, INK, 700))
    cards = [
        ("① 重复数据", "4 epoch 内几乎无损", "16 epoch 半衰期；40 epoch 基本无价值", GREEN),
        ("② 代码增广", "最多 50% 混合 ≈ 2× 有效 token", "超过 50% 自然语言成绩下降", BLUE),
        ("③ 过滤策略", "脏数据：困惑度过滤有效", "干净数据：去重可能反而有害", ORANGE),
    ]
    y = 132
    for title, l1, l2, color in cards:
        p.append(rect(408, y, 306, 78, color[1], color[2], rx=8))
        p.append(rect(408, y, 5, 78, color[0], None, rx=3))
        p.append(text(424, y + 24, title, 12.5, color[3], 700))
        p.append(text(424, y + 45, l1, 10.5, BODY, 500))
        p.append(text(424, y + 62, l2, 10.5, MUTED, 400))
        y += 90

    # Bottom takeaway
    p.append(rect(40, 470, 670, 82, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 496, "C ≈ 6ND：算力固定时，N 和 D 是两条此消彼长的路", 13, BLUE[3], 700, "middle"))
    p.append(text(375, 518, "数据受限时，第三条路是“把同一批 token 用得更久”", 11, MUTED, 500, "middle"))
    p.append(text(375, 538, "但重复会贬值，参数也会贬值——关键是谁贬值得更快", 11, MUTED, 500, "middle"))

    p.append(footer("数据来源：论文 §1、§5–§7；右侧三条路径的数字均为论文正文口径，“可用唯一文本”为示意线。", 580))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 610
    p = [header(w, h, "三种协议：分别回答“怎么分”和“还值多少”",
                "400+ 次训练，固定数据、固定算力、参数化拟合三条线互相校验")]

    cards = [
        ("01", "固定唯一数据", "Fixed Unique Data", GREEN, [
            "D_C = 100M / 400M / 1.5B",
            "固定数据，变 N 与 epoch",
            "93 / 34 / 37 个模型",
            "回答：Allocation",
        ]),
        ("02", "固定算力", "Fixed FLOPs", BLUE, [
            "3 个预算：9.3e20 / 2.1e21 / 9.3e21",
            "每个预算 8 个数据预算",
            "变 D_C，从而变 U_D、U_N",
            "回答：Return",
        ]),
        ("03", "参数化拟合", "Parametric Fit", PURPLE, [
            "182 个训练 run",
            "7M–9B 参数，1–500 epoch",
            "Huber + LSE + LBFGS",
            "回答：预测未跑过的配置",
        ]),
    ]

    x = 40
    for num, title, en, color, lines in cards:
        p.append(rect(x, 112, 210, 330, color[1], color[2], rx=10))
        p.append(rect(x, 112, 210, 46, color[0], None, rx=10))
        p.append(rect(x, 146, 210, 12, color[0], None, rx=0))
        p.append(text(x + 16, 142, f"{num}  {title}", 13, WHITE, 700))
        p.append(text(x + 16, 184, en, 10.5, color[3], 700))
        yy = 214
        for ln in lines:
            p.append(text(x + 16, yy, ln, 10.5, BODY, 400))
            yy += 44
        x += 232

    # arrows between cards
    p.append(line(252, 277, 268, 277, LINE, 1.5, marker="arrow"))
    p.append(line(484, 277, 500, 277, LINE, 1.5, marker="arrow"))

    # Shared setup band
    p.append(rect(40, 466, 670, 94, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(58, 492, "共享设置", 12, INK, 700))
    p.append(text(58, 514, "GPT-2 架构与 tokenizer · C4 与 OSCAR · 留出测试损失 · 最多 900B token / 1500 epoch", 10.5, BODY, 400))
    p.append(text(58, 536, "cosine 学习率衰减 10× · 不做早停 · 约 3M GPU 小时（LUMI，AMD MI250X）", 10.5, BODY, 400))

    p.append(footer("数据来源：论文 §3–§4、Appendix S；箭头表示三组实验的互补关系，不是训练流程。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 630
    p = [header(w, h, "重复数据的有效价值：4 个 epoch 后开始明显贬值",
                "D' = U + U·R_D*·(1 − e^(−R_D/R_D*))，R_D* ≈ 15.4；D'/U 是有效数据倍率")]

    left, right, top, bottom = 96, 72, 126, 500
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(e):
        return left + math.log10(e) / 2 * plot_w  # 1..100

    def sy(v):
        return bottom - v / 18 * plot_h

    # bands
    p.append(rect(sx(1), top, sx(4) - sx(1), plot_h, "#f0fdf4", None, rx=0))
    p.append(rect(sx(4), top, sx(16) - sx(4), plot_h, "#fffbeb", None, rx=0))
    p.append(rect(sx(16), top, sx(100) - sx(16), plot_h, "#fef2f2", None, rx=0))
    p.append(text((sx(1) + sx(4)) / 2, top + 16, "几乎无损", 9.5, GREEN[3], 600, "middle"))
    p.append(text((sx(4) + sx(16)) / 2, top + 16, "收益递减", 9.5, ORANGE[3], 600, "middle"))
    p.append(text((sx(16) + sx(100)) / 2, top + 16, "接近平台", 9.5, RED[3], 600, "middle"))

    # grid
    for v in (0, 4, 8, 12, 16):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 8, sy(v) + 4, f"{v}", 9.5, MUTED, 400, "end"))
    for e in (1, 2, 4, 8, 16, 32, 64, 100):
        p.append(line(sx(e), top, sx(e), bottom, GRID, 1))
        p.append(text(sx(e), bottom + 20, f"{e}", 9.5, MUTED, 400, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 8, top - 10, "有效数据 D'/U", 10.5, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 44, "总 epoch 数（对数轴）", 10.5, MUTED, 400, "middle"))

    # y = x reference
    ref = [(sx(e), sy(e)) for e in [1 + i * 0.5 for i in range(35)] if e <= 18]
    p.append(polyline(ref, LINE, 1.4, dashed=True))
    p.append(text(sx(9), sy(9.9), "如果重复 = 新数据", 9.5, MUTED, 500))

    # effective data curve
    curve = []
    e = 1.0
    while e <= 100.001:
        v = 1 + 15.4 * (1 - math.exp(-(e - 1) / 15.4))
        curve.append((sx(e), sy(v)))
        e += 0.5
    p.append(polyline(curve, BLUE[0], 2.8))

    # asymptote
    p.append(line(left, sy(16.4), w - right, sy(16.4), BLUE[0], 1.4, dashed=True))
    p.append(text(w - right - 4, sy(16.4) - 8, "平台 ≈ 16.4×U", 9.5, BLUE[3], 600, "end"))

    # markers
    marks = [
        (4, "4 epoch：3.73（93%）", 36, -16, "end"),
        (16, "16 epoch：10.6（66%）", 10, -14, "start"),
        (40, "40 epoch：15.2（38%）", -6, 22, "end"),
    ]
    for ep, label, dx, dy, anchor in marks:
        v = 1 + 15.4 * (1 - math.exp(-(ep - 1) / 15.4))
        p.append(dot(sx(ep), sy(v), 4.5, BLUE[0]))
        p.append(text(sx(ep) + dx, sy(v) + dy, label, 9.5, BLUE[3], 600, anchor))

    # note
    p.append(rect(40, 548, 670, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(58, 568, "读法：纵轴是“等效于多少个唯一 token”，不是损失。", 10, BODY, 500))
    p.append(text(58, 584, "有效数据损失 7%，经幂律折算到损失上只有约 0.5%（8.7B / 4 epoch 的实测）。", 10, MUTED, 400))

    p.append(footer("按论文 Eq. 13/17 与 R_D* = 15.387756 计算；4 epoch 对应 R_D = 3。", 616))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 620
    p = [header(w, h, "同样算力，少 27% 参数、多一点 epoch，损失反而更低",
                "9.3×10^21 FLOPs、25B 唯一 token：Chinchilla 前沿 vs 数据受限前沿")]

    # Left panel: two answer cards
    p.append(text(40, 112, "A. 10^22 FLOPs 量级的两个答案", 12.5, INK, 700))
    cards = [
        ("Chinchilla 前沿", "8.67B 参数 · 178B token", "7.1 epoch · loss 2.376", GRAY),
        ("数据受限前沿", "6.34B 参数 · 242B token", "9.7 epoch · loss 2.359", GREEN),
    ]
    y = 128
    for title, l1, l2, color in cards:
        p.append(rect(40, y, 320, 92, color[1], color[2], rx=8))
        p.append(rect(40, y, 5, 92, color[0], None, rx=3))
        p.append(text(56, y + 24, title, 11.5, color[3], 700))
        p.append(text(56, y + 48, l1, 11, BODY, 500))
        p.append(text(56, y + 70, l2, 11, BODY, 500))
        y += 108
    p.append(line(200, 236, 200, 244, LINE, 1.5, marker="arrow"))
    p.append(text(200, 356, "参数 −27% · token +36% · loss −0.017", 10.5, GREEN[3], 700, "middle"))

    # Right panel: Galactica case
    p.append(text(410, 112, "B. Galactica：更极端的参数过量", 12.5, INK, 700))
    p.append(rect(410, 128, 300, 200, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(426, 154, "实际配置", 10.5, ORANGE[3], 700))
    p.append(text(426, 176, "120B 参数 · 450B token", 10.5, BODY, 500))
    p.append(text(426, 196, "4.25 epoch · 106B 唯一 token", 10.5, BODY, 500))
    p.append(line(426, 210, 694, 210, "#fcd34d", 1))
    p.append(text(426, 234, "数据受限公式估计", 10.5, ORANGE[3], 700))
    p.append(text(426, 256, "40B 参数 · 1.35T token", 10.5, BODY, 500))
    p.append(text(426, 276, "12.75 epoch", 10.5, BODY, 500))
    p.append(text(426, 304, "参数约 −67%，token 约 +3×", 10, ORANGE[3], 600))
    p.append(text(426, 320, "注意：公式在 C4 上拟合，这里是方向性估计", 9, MUTED, 400))

    # Bottom: nuance
    p.append(rect(40, 376, 670, 118, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(58, 402, "关键不是“模型越小越好”，而是“两边都要加，epoch 更快”", 12.5, BLUE[3], 700))
    p.append(text(58, 426, "100M token 的例子：单 epoch 最优约 7M 参数；", 10.5, BODY, 500))
    p.append(text(58, 446, "数据受限最优约 146M 参数 / 59 epoch——参数约 20×，epoch 约 59×。", 10.5, BODY, 500))
    p.append(text(58, 470, "相对 Chinchilla 前沿，模型小一点；相对单 epoch 最优，模型仍然大得多。", 10.5, MUTED, 400))

    p.append(footer("数据来源：论文 §5、Figure 1 右、Appendix G；Galactica 的 40B/1.35T 是 C4 公式的反事实推演。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 630
    p = [header(w, h, "回报曲线：前几个 epoch 几乎无损，之后迅速变平",
                "固定算力下，用重复数据补齐 vs 用唯一数据训练；曲线为示意，标注为论文口径")]

    left, right, top, bottom = 96, 76, 128, 500
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(e):
        return left + math.log10(e) / math.log10(50) * plot_w

    def sy(v):
        return bottom - (v - 2.15) / 0.40 * plot_h

    # bands
    bands = [
        (1, 4, "#f0fdf4", "几乎无损"),
        (4, 16, "#fffbeb", "递减"),
        (16, 40, "#fff7ed", "接近平台"),
        (40, 50, "#fef2f2", "失败风险"),
    ]
    for e1, e2, fill, label in bands:
        p.append(rect(sx(e1), top, sx(e2) - sx(e1), plot_h, fill, None, rx=0))
        p.append(text((sx(e1) + sx(e2)) / 2, top + 16, label, 9, MUTED, 600, "middle"))

    # grid / axes
    for v in (2.2, 2.3, 2.4, 2.5):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 8, sy(v) + 4, f"{v:.1f}", 9.5, MUTED, 400, "end"))
    for e in (1, 2, 4, 8, 16, 32, 50):
        p.append(line(sx(e), top, sx(e), bottom, GRID, 1))
        p.append(text(sx(e), bottom + 20, f"{e}", 9.5, MUTED, 400, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 8, top - 10, "相对验证损失", 10.5, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 44, "总 epoch 数（对数轴）", 10.5, MUTED, 400, "middle"))

    # schematic curve
    curve = []
    e = 1.0
    while e <= 50.001:
        v = 2.18 + 0.30 * math.exp(-(e - 1) / 4.5) + 0.04 * math.exp(-(e - 1) / 20)
        curve.append((sx(e), sy(v)))
        e += 0.25
    p.append(polyline(curve, BLUE[0], 2.8))

    # markers + annotations
    marks = [
        (1, "1 epoch：基线", 10, 24, "start"),
        (4, "4 epoch：+0.5%（8.7B）", 8, 20, "start"),
        (16, "16 epoch：半衰期", 8, -12, "start"),
        (40, "40 epoch：基本无价值", -8, -14, "end"),
    ]
    for ep, label, dx, dy, anchor in marks:
        v = 2.18 + 0.30 * math.exp(-(ep - 1) / 4.5) + 0.04 * math.exp(-(ep - 1) / 20)
        p.append(dot(sx(ep), sy(v), 4.5, BLUE[0]))
        p.append(text(sx(ep) + dx, sy(v) + dy, label, 9.5, BLUE[3], 600, anchor))

    # 44+ note
    p.append(text(sx(44), sy(2.185) + 18, "44+：部分模型发散", 9.5, RED[3], 700, "end"))

    p.append(rect(40, 548, 670, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(58, 568, "示意曲线按论文 §6 的趋势重绘，纵轴是相对损失，不是逐点实测值。", 10, BODY, 500))
    p.append(text(58, 584, "精确结论：R_D* ≈ 15.4；8.7B/4 epoch 的验证损失只比 1 epoch 高 0.5%。", 10, MUTED, 400))

    p.append(footer("数据来源：论文 §6、Figure 1 左、Figure 5；44 epoch 的失败与附录 D 的双下降见正文。", 618))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 610
    p = [header(w, h, "下游平均分：4 个 epoch 内基本持平，44 个 epoch 明显下降",
                "19 个任务、0–5 shot、114 个分数归一化后的平均；C4 上的三个模型尺寸")]

    left, right, top, bottom = 88, 120, 132, 480
    plot_w = w - left - right
    plot_h = bottom - top
    epochs = [1, 2, 3, 4, 5, 7, 14, 44]

    def sx(e):
        return left + math.log10(e) / math.log10(44) * plot_w

    def sy(v):
        return bottom - (v - 10) / 18 * plot_h

    for v in (10, 14, 18, 22, 26):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 8, sy(v) + 4, f"{v}", 9.5, MUTED, 400, "end"))
    for e in epochs:
        p.append(line(sx(e), top, sx(e), bottom, GRID, 1))
        p.append(text(sx(e), bottom + 20, f"{e}", 9.5, MUTED, 400, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 8, top - 10, "19 任务平均分", 10.5, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 44, "总 epoch 数（对数轴）", 10.5, MUTED, 400, "middle"))

    series = [
        ("2.8B", BLUE, [20.9, 20.4, 20.4, 20.6, 19.9, 19.7, 19.2, 14.1]),
        ("4.2B", ORANGE, [22.1, 22.3, 21.9, 22.8, 22.5, 21.6, 20.6, 15.2]),
        ("8.7B", PURPLE, [26.2, 26.3, 24.3, 26.8, 26.1, 23.5, 22.4, 18.3]),
    ]
    for name, color, vals in series:
        pts = [(sx(e), sy(v)) for e, v in zip(epochs, vals)]
        p.append(polyline(pts, color[0], 2.4))
        for x, y in pts:
            p.append(dot(x, y, 3.4, color[0]))
        p.append(text(sx(1) + 10, sy(vals[0]) - 10, name, 10, color[3], 700, "start"))

    # 4 epoch line
    p.append(line(sx(4), top, sx(4), bottom, GREEN[0], 1.2, dashed=True))
    p.append(text(sx(4) + 6, top + 12, "4 epoch", 9.5, GREEN[3], 700))

    # annotation
    p.append(text(sx(44) - 8, sy(8) + 4, "", 9, MUTED, 400, "end"))
    p.append(rect(470, 152, 206, 58, "#f0fdf4", "#bbf7d0", rx=6))
    p.append(text(482, 172, "1–4 epoch：差异不显著", 9.5, GREEN[3], 700))
    p.append(text(482, 190, "5–14 epoch：缓慢下降", 9.5, BODY, 500))
    p.append(text(482, 206, "44 epoch：−6 到 −8 分", 9.5, RED[3], 700))

    p.append(footer("数据来源：论文 Table 3/5/7（C4）；分数按随机基线归一化，多数配置为 5 个种子的均值。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 590
    p = [header(w, h, "代码增广：50% 以内不掉自然语言点，约等于 2 倍有效 token",
                "4.2B 模型、84B 总 token；横轴是 Python 占比，纵轴是 19 任务平均分")]

    left, right, top, bottom = 88, 110, 132, 470
    plot_w = w - left - right
    plot_h = bottom - top
    xs = list(range(0, 100, 10))

    def sx(pct):
        return left + pct / 90 * plot_w

    def sy(v):
        return bottom - (v - 18) / 7 * plot_h

    # bands
    p.append(rect(sx(0), top, sx(50) - sx(0), plot_h, "#f0fdf4", None, rx=0))
    p.append(rect(sx(50), top, sx(90) - sx(50), plot_h, "#fef2f2", None, rx=0))
    p.append(text((sx(0) + sx(50)) / 2, bottom - 12, "自然语言不掉点", 9.5, GREEN[3], 600, "middle"))
    p.append(text((sx(50) + sx(90)) / 2, bottom - 12, "开始下降", 9.5, RED[3], 600, "middle"))

    for v in (18, 20, 22, 24):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 8, sy(v) + 4, f"{v}", 9.5, MUTED, 400, "end"))
    for x in xs:
        p.append(line(sx(x), top, sx(x), bottom, GRID, 1))
        p.append(text(sx(x), bottom + 20, f"{x}%", 9.5, MUTED, 400, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 8, top - 10, "19 任务平均分", 10.5, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 44, "Python 在训练数据中的占比", 10.5, MUTED, 400, "middle"))

    with_babi = [22.1, 23.7, 22.0, 23.1, 23.5, 23.8, 22.8, 22.0, 20.8, 19.3]
    without = [23.4, 24.4, 22.5, 23.5, 23.9, 23.8, 22.8, 21.8, 20.6, 19.1]

    for vals, color, dashed in ((with_babi, BLUE, False), (without, ORANGE, True)):
        pts = [(sx(x), sy(v)) for x, v in zip(xs, vals)]
        p.append(polyline(pts, color[0], 2.4, dashed=dashed))
        for x, y in pts:
            p.append(dot(x, y, 3.2, color[0]))

    p.append(dot(sx(50), sy(23.8), 5.5, GREEN[0]))
    p.append(text(sx(50) - 8, sy(23.8) - 14, "50%：23.8 / 23.8", 9.5, GREEN[3], 700, "end"))
    p.append(line(sx(50), top, sx(50), bottom, GREEN[0], 1.2, dashed=True))

    # legend
    p.append(line(430, 150, 456, 150, BLUE[0], 2.4))
    p.append(text(462, 154, "含 bAbI", 9.5, BODY, 500))
    p.append(line(530, 150, 556, 150, ORANGE[0], 2.4, dashed=True))
    p.append(text(562, 154, "不含 bAbI", 9.5, BODY, 500))

    p.append(rect(40, 520, 670, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(58, 540, "代码对 bAbI（推理）和 WebNLG（生成）有额外帮助，所以“含 bAbI”的线在 50% 附近更高。", 10, BODY, 500))
    p.append(text(58, 556, "论文只评测自然语言任务；代码任务本身的表现不在这个图里。", 10, MUTED, 400))

    p.append(footer("数据来源：论文 Table 9（4.2B，C4 + The Stack Python，84B 总 token）。", 580))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 570
    p = [header(w, h, "过滤策略：C4 上去重变差，OSCAR 上过滤有效",
                "4.2B 模型，19 任务平均分；C4 与 OSCAR 的四种处理")]

    left, right, top, bottom = 88, 90, 140, 460
    plot_w = w - left - right
    plot_h = bottom - top

    def sy(v):
        return bottom - (v - 18) / 9 * plot_h

    for v in (18, 20, 22, 24, 26):
        p.append(line(left, sy(v), w - right, sy(v), GRID, 1))
        p.append(text(left - 8, sy(v) + 4, f"{v}", 9.5, MUTED, 400, "end"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.3))
    p.append(line(left, top, left, bottom, LINE, 1.3))
    p.append(text(left - 8, top - 10, "19 任务平均分", 10.5, MUTED, 400, "start"))

    groups = [
        ("C4", [
            ("不过滤", 22.2, GRAY),
            ("PPL top25", 25.3, BLUE),
            ("去重", 20.5, ORANGE),
        ]),
        ("OSCAR", [
            ("不过滤", 21.4, GRAY),
            ("PPL top25", 23.3, BLUE),
            ("去重扩展", 22.8, ORANGE),
            ("ROOTS", 22.0, PURPLE),
        ]),
    ]

    group_centers = [left + plot_w * 0.28, left + plot_w * 0.72]
    bar_w = 34
    for (gname, bars), center in zip(groups, group_centers):
        n = len(bars)
        total_w = n * bar_w + (n - 1) * 10
        x0 = center - total_w / 2
        p.append(text(center, bottom + 26, gname, 11.5, INK, 700, "middle"))
        for i, (label, val, color) in enumerate(bars):
            x = x0 + i * (bar_w + 10)
            y = sy(val)
            p.append(rect(x, y, bar_w, bottom - y, color[0], None, rx=3))
            p.append(text(x + bar_w / 2, y - 8, f"{val:.1f}", 9.5, color[3], 700, "middle"))
            p.append(text(x + bar_w / 2, bottom + 44, label, 8.5, BODY, 500, "middle"))

    # annotations
    p.append(text(group_centers[0], sy(25.3) - 28, "+3.1", 10, GREEN[3], 700, "middle"))
    p.append(text(group_centers[0] + 74, sy(20.5) - 10, "−1.7", 9.5, RED[3], 700, "middle"))
    p.append(text(group_centers[1], sy(23.3) - 28, "+1.9", 10, GREEN[3], 700, "middle"))

    p.append(rect(40, 512, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 536, "读法：过滤不是默认更好。干净数据上，去重可能损失有用信号；脏数据上，困惑度过滤更稳。", 10, BODY, 500, "middle"))

    p.append(footer("数据来源：论文 Table 12/13；C4 没有 ROOTS 结果，因此只画三根柱。", 566))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 640
    p = [header(w, h, "数据受限时的决策顺序：先重复、再补代码、最后才过滤",
                "把论文的结论落成一张可执行流程图；阈值来自 C4/OSCAR、≤8.7B 的拟合")]

    # Top question
    p.append(rect(250, 96, 250, 48, "#eff6ff", "#bfdbfe", rx=24))
    p.append(text(375, 125, "唯一数据 D_C 够不够？", 12, BLUE[3], 700, "middle"))

    # yes branch
    p.append(line(250, 120, 150, 120, LINE, 1.5))
    p.append(line(150, 120, 150, 168, LINE, 1.5, marker="arrow"))
    p.append(text(168, 112, "够", 10, GREEN[3], 700))
    p.append(rect(40, 170, 220, 72, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(56, 194, "按 Chinchilla 配比", 11, GREEN[3], 700))
    p.append(text(56, 214, "N 与 D 大致等比例", 10, BODY, 500))
    p.append(text(56, 232, "20 token/参数是起点", 10, MUTED, 400))

    # no branch
    p.append(line(500, 120, 600, 120, LINE, 1.5))
    p.append(line(600, 120, 600, 156, LINE, 1.5, marker="arrow"))
    p.append(text(520, 112, "不够", 10, ORANGE[3], 700))

    steps = [
        ("① 重复整个语料到 4 epoch", "几乎无损：8.7B/4 epoch 只 +0.5%", GREEN),
        ("② 用代码补到最多 50%", "C4 + Python：约 2× 有效 token", BLUE),
        ("③ 继续重复到约 16 epoch", "半衰期；之后收益迅速变小", ORANGE),
        ("④ 只在数据脏时过滤", "困惑度优先；去重看场景", PURPLE),
    ]
    y = 158
    for title, note, color in steps:
        p.append(rect(390, y, 320, 70, color[1], color[2], rx=8))
        p.append(rect(390, y, 5, 70, color[0], None, rx=3))
        p.append(text(406, y + 26, title, 11, color[3], 700))
        p.append(text(406, y + 48, note, 9.5, BODY, 500))
        y += 84

    # arrows between steps
    for yy in (228, 312, 396):
        p.append(line(550, yy, 550, yy + 12, color="#cbd5e1", width=1.5, marker="arrow"))

    # Bottom warnings
    p.append(rect(40, 512, 670, 76, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(58, 536, "不要做：把 0.1% 的高质量子集重复 100 次", 11, RED[3], 700))
    p.append(text(58, 556, "这是“上采样”，不是本文的“整语料重复”；Hernandez et al. 发现它会显著伤害性能。", 9.5, BODY, 500))
    p.append(text(58, 574, "阈值也不是定律：换数据、换模型规模、换 tokenizer，都应该重新拟合。", 9.5, MUTED, 400))

    p.append(footer("数据来源：论文 §5–§7、Appendix Q；流程是建议顺序，不是唯一解。", 612))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-data-wall.svg": fig01(),
        "fig02-experiments.svg": fig02(),
        "fig03-effective-data.svg": fig03(),
        "fig04-allocation.svg": fig04(),
        "fig05-return.svg": fig05(),
        "fig06-downstream.svg": fig06(),
        "fig07-code.svg": fig07(),
        "fig08-filtering.svg": fig08(),
        "fig09-decision.svg": fig09(),
    }
    for name, svg in figs.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
