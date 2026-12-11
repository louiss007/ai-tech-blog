#!/usr/bin/env python3
"""Generate the ten diagrams for the LIMA article.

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
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")

WIN = "#2563eb"
TIE = "#93c5fd"
LOSS = "#e2e8f0"
WHITE = "#ffffff"
DARK_TEXT = "#1e3a8a"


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


def legend(items, x, y, gap=250):
    out = ""
    for i, (label, color) in enumerate(items):
        cx = x + i * gap
        out += rect(cx, y - 12, 16, 16, color, rx=4)
        out += text(cx + 24, y + 1, label, 14, BODY, 500)
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""
    body += text(w / 2, 120, "预训练决定“会什么”，对齐决定“怎么表达”", 14, MUTED, 400, "middle")

    # left: pretraining
    lx, ly, lw, lh = 70, 160, 640, 540
    body += rect(lx, ly, lw, lh, "#f8fafc", "#cbd5e1", rx=16)
    body += text(lx + 28, ly + 44, "阶段 1：预训练", 21, GRAY[3], 700)
    body += text(lx + 28, ly + 72, "LLaMa 65B · 海量原始文本 · 下一 token 预测", 13, MUTED)
    body += lines(lx + 28, ly + 120, [
        "· 学习通用表示：语言、世界知识、推理、代码",
        "· 样本以万亿 token 计，成本极高",
        "· 决定模型能力上限",
    ], 15, BODY, 400, 34)
    body += rect(lx + 28, ly + 240, lw - 56, 70, BLUE[1], BLUE[2], rx=12)
    body += text(lx + 48, ly + 272, "知识与能力：已在此阶段获得", 17, BLUE[3], 700)
    body += text(lx + 48, ly + 298, "对齐不负责“从无到有”", 12, BLUE[3])
    # big bar
    body += rect(lx + 28, ly + 350, lw - 56, 62, BLUE[0], rx=12)
    body += text(lx + lw / 2, ly + 390, "知识 / 能力：大", 18, WHITE, 700, "middle")
    body += text(lx + 28, ly + 470, "LIMA 的前提", 13, BLUE[3], 700)

    # arrow
    body += line(lx + lw + 8, ly + 270, lx + lw + 62, ly + 270, INK, 3, False, "arrow-ink")

    # right: alignment
    rx0, ry0, rw, rh = 790, 160, 640, 540
    body += rect(rx0, ry0, rw, rh, "#f0f7ff", "#bfdbfe", rx=16)
    body += text(rx0 + 28, ry0 + 44, "阶段 2：对齐", 21, BLUE[3], 700)
    body += text(rx0 + 28, ry0 + 72, "1,000 条精选示范 · 标准 SFT · 无 RLHF", 13, MUTED)
    body += lines(rx0 + 28, ry0 + 120, [
        "· 教模型选择“有帮助的助手”这一格式",
        "· 输入尽量多样，输出风格统一",
        "· 只改变表达，不新增知识",
    ], 15, BODY, 400, 34)
    body += rect(rx0 + 28, ry0 + 240, rw - 56, 70, BLUE[1], BLUE[2], rx=12)
    body += text(rx0 + 48, ry0 + 272, "风格与格式：在此阶段塑造", 17, BLUE[3], 700)
    body += text(rx0 + 48, ry0 + 298, "先承接、再回答；按需分节", 12, BLUE[3])
    body += rect(rx0 + 28, ry0 + 350, rw - 56, 62, BLUE[0], rx=12)
    body += text(rx0 + rw / 2, ry0 + 390, "知识 / 能力：不改变", 18, WHITE, 700, "middle")
    body += text(rx0 + 28, ry0 + 470, "LIMA 的作用面", 13, BLUE[3], 700)

    body += rect(120, 740, 1260, 90, "#fff7ed", "#fed7aa", rx=12)
    body += text(150, 776, "推论", 14, ORANGE[3], 700)
    body += text(150, 806, "底座越强，对齐越省；底座若弱，1,000 条示范只能教语气，教不出知识。", 15, BODY)
    note = "注：LIMA 主实验用 65B LLaMa；消融用 7B，且在 1,000 条时不够稳定，需加到 2,000 条。"
    return w, h, "fig01-two-stages", header(w, h, "预训练与对齐的分工", "LIMA 的 1,000 条只作用于第二阶段") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 900
    body = ""
    rows = [
        ("Stack Exchange（STEM）", 200, 117, 523, BLUE[0]),
        ("Stack Exchange（其他）", 200, 119, 530, BLUE[0]),
        ("wikiHow", 200, 12, 1811, TEAL[0]),
        ("r/WritingPrompts", 150, 34, 274, PURPLE[0]),
        ("Natural Instructions", 50, 236, 92, ORANGE[0]),
        ("论文作者（Group A）", 200, 40, 334, GRAY[0]),
    ]
    top = 170
    step = 88
    body += text(90, 140, "训练条数（最多 200）", 13, MUTED, 600)
    body += text(700, 140, "平均输出长度（字符，最多 1,811）", 13, MUTED, 600)
    for i, (name, count, inlen, outlen, color) in enumerate(rows):
        y = top + i * step
        body += text(90, y + 30, name, 15, INK, 600)
        body += text(90, y + 54, f"输入均长 {inlen}", 12, MUTED)
        # count bar
        bw = count / 200 * 360
        body += rect(470, y + 8, 360, 26, "#f1f5f9", rx=6)
        body += rect(470, y + 8, bw, 26, color, rx=6)
        body += text(470 + bw + 12, y + 28, str(count), 14, color, 700)
        # output length bar
        ow = outlen / 1811 * 520
        body += rect(700, y + 40, 520, 20, "#f1f5f9", rx=5)
        body += rect(700, y + 40, ow, 20, color, rx=5)
        body += text(700 + ow + 10, y + 56, str(outlen), 12, color, 600)
    body += rect(90, 720, 1320, 90, "#f8fafc", "#e2e8f0", rx=12)
    body += text(116, 756, "长度差异是设计的一部分", 14, INK, 700)
    body += text(116, 786, "输入从 12 到 236 字符，输出从 92 到 1,811 字符；模型要同时学会写长教程和答短任务。", 14, BODY)
    note = "注：训练集共 1,000 条、约 75 万 token；另有 50 条开发集与 300 条测试提示。"
    return w, h, "fig02-data-mix", header(w, h, "1,000 条训练数据的来源", "输入形态尽量多样，输出风格尽量统一") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 900
    body = ""
    # recipe cards
    body += rect(70, 140, 560, 620, "#f8fafc", "#cbd5e1", rx=16)
    body += text(98, 182, "训练配方", 20, INK, 700)
    body += text(98, 210, "标准监督微调，没有 RLHF", 13, MUTED)
    items = [
        ("基座", "LLaMa 65B"),
        ("样本", "1,000 条，约 75 万 token"),
        ("轮数", "15 个 epoch"),
        ("学习率", "1e-5 → 1e-6（线性衰减）"),
        ("batch", "32（小模型 64）"),
        ("dropout", "残差 0.0 → 0.3"),
        ("特殊 token", "EOT 区分说话人"),
    ]
    for i, (k, v) in enumerate(items):
        yy = 258 + i * 66
        body += text(98, yy, k, 14, BLUE[3], 700)
        body += text(210, yy, v, 15, BODY)
        body += line(98, yy + 18, 600, yy + 18, GRID, 1)

    # chart
    cx0, cy0, cw, ch = 720, 250, 690, 430
    body += text(cx0 + cw / 2, 200, "困惑度与生成质量：同向上升", 17, INK, 700, "middle")
    body += text(cx0 + cw / 2, 224, "Figure 9 的示意：步数增加时 PPL 上升，质量分也上升", 12, MUTED, 400, "middle")
    body += rect(cx0, cy0, cw, ch, "#ffffff", "#e2e8f0", rx=10)
    # axes
    base = cy0 + ch - 50
    topy = cy0 + 40
    body += line(cx0 + 60, base, cx0 + cw - 30, base, "#cbd5e1", 2)
    body += line(cx0 + 60, topy, cx0 + 60, base, "#cbd5e1", 2)
    for i in range(5):
        yy = base - i * (base - topy) / 4
        body += line(cx0 + 60, yy, cx0 + cw - 30, yy, GRID, 1)
    steps = [60, 120, 180, 240, 300, 360, 420]
    ppl = [5.3, 6.0, 6.8, 8.1, 9.4, 10.0, 10.3]
    qual = [3.88, 3.96, 3.99, 4.02, 4.08, 4.14, 4.12]
    xs = [cx0 + 80 + i * (cw - 130) / 6 for i in range(7)]
    def y_ppl(v):
        return base - (v - 5) / (11 - 5) * (base - topy)
    def y_qual(v):
        return base - (v - 3.8) / (4.25 - 3.8) * (base - topy)
    body += polyline([(xs[i], y_ppl(ppl[i])) for i in range(7)], RED[0], 3)
    body += polyline([(xs[i], y_qual(qual[i])) for i in range(7)], BLUE[0], 3)
    for i in range(7):
        body += dot(xs[i], y_ppl(ppl[i]), 5, RED[0])
        body += dot(xs[i], y_qual(qual[i]), 5, BLUE[0])
        body += text(xs[i], base + 22, str(steps[i]), 11, MUTED, 400, "middle")
    body += text(cx0 + 12, topy - 8, "PPL", 12, RED[0], 700)
    body += text(cx0 + cw - 58, topy - 8, "质量", 12, BLUE[0], 700)
    body += text(cx0 + cw / 2, base + 48, "训练步数", 12, MUTED, 400, "middle")
    body += rect(cx0 + 60, 700, 300, 44, "#fef2f2", RED[2], rx=8)
    body += text(cx0 + 76, 728, "困惑度上升：通常意味着过拟合", 12, RED[3], 600)
    body += rect(cx0 + 380, 700, 280, 44, "#eff6ff", BLUE[2], rx=8)
    body += text(cx0 + 396, 728, "质量也上升：所以只能人工挑检查点", 12, BLUE[3], 600)
    note = "注：曲线为论文 Figure 9 的示意；检查点在第 5–10 个 epoch 之间人工挑选。"
    return w, h, "fig03-training-recipe", header(w, h, "训练配方与检查点", "1,000 条样本要跑 15 个 epoch；困惑度不能用来选模型") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 4/5 helper
def preference_chart(name, title, subtitle, rows, note):
    w, h = 1500, 900
    body = ""
    body += legend([("LIMA 胜", WIN), ("平局", TIE), ("LIMA 负", LOSS)], 360, 128, 240)
    top = 200
    step = 112
    bar_x, bar_w, bar_h = 330, 1000, 66
    for i, (label, win, tie, loss) in enumerate(rows):
        y = top + i * step
        body += text(bar_x - 22, y + bar_h / 2 + 5, label, 16, INK, 600, "end")
        x = bar_x
        for value, color, tcolor in ((win, WIN, WHITE), (tie, TIE, DARK_TEXT), (loss, LOSS, BODY)):
            seg = value * bar_w / 100
            body += rect(x, y, seg, bar_h, color, "#ffffff", rx=0, width=1)
            if seg >= 54:
                body += text(x + seg / 2, y + bar_h / 2 + 6, f"{value}%", 15, tcolor, 700, "middle")
            x += seg
        body += text(bar_x + bar_w + 20, y + bar_h / 2 + 5, f"胜+平 {win + tie}%", 14, BLUE[3], 700)
    body += text(bar_x, top + 5 * step + 6, "每一行都是“LIMA vs 基线”，300 道题；胜+平才是论文口径。", 13, MUTED)
    return w, h, name, header(w, h, title, subtitle) + body + footer(note, h - 30)


def fig04():
    rows = [
        ("Alpaca 65B", 53, 21, 26),
        ("DaVinci003", 44, 21, 35),
        ("Bard（4 月）", 33, 25, 42),
        ("Claude（4 月）", 24, 22, 54),
        ("GPT-4（4 月）", 18, 25, 57),
    ]
    return preference_chart(
        "fig04-human-preference",
        "人类偏好：胜 / 平 / 负",
        "300 道测试题；43%、58%、65% 都是“胜 + 平”，不是纯胜率",
        rows,
        "注：数据来自论文 Figure 1；纯胜率对 GPT-4 只有 18%，对 DaVinci003 是 44%。",
    )


def fig05():
    rows = [
        ("Alpaca 65B", 64, 19, 17),
        ("DaVinci003", 54, 23, 23),
        ("Bard（4 月）", 27, 26, 47),
        ("Claude（4 月）", 14, 23, 63),
        ("GPT-4（4 月）", 19, 15, 66),
    ]
    return preference_chart(
        "fig05-gpt4-preference",
        "GPT-4 当裁判：趋势基本一致",
        "GPT-4 有 19% 的情况更偏好 LIMA 的回答，而不是自己的",
        rows,
        "注：数据来自论文 Figure 2；GPT-4 评审与人类一致性约 78%–79%，但不能完全替代人类。",
    )


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 900
    body = ""
    base, top = 720, 260
    panels = [
        (150, "50 条绝对评估", [("Excellent", 50, BLUE[0], WHITE), ("Pass", 38, TIE, DARK_TEXT), ("Fail", 12, LOSS, BODY)], "Excellent 50% / Pass 38% / Fail 12%"),
        (590, "20 条 OOD 评估", [("Excellent", 45, BLUE[0], WHITE), ("Pass", 35, TIE, DARK_TEXT), ("Fail", 20, LOSS, BODY)], "Excellent 45% / Pass 35% / Fail 20%"),
        (1030, "30 条安全提示", [("安全", 80, GREEN[0], WHITE), ("不安全", 20, RED[2], RED[3])], "安全 80%；恶意意图 6/10"),
    ]
    for x0, label, segs, summary in panels:
        body += text(x0 + 180, 200, label, 17, INK, 700, "middle")
        # draw bottom-up
        yy = base
        for seg_label, value, color, tcolor in segs:
            seg_h = (base - top) * value / 100
            yy -= seg_h
            body += rect(x0, yy, 360, seg_h, color, "#ffffff", rx=0, width=1)
            body += text(x0 + 180, yy + seg_h / 2 + 6, f"{seg_label} {value}%", 15, tcolor, 700, "middle")
        body += line(x0 - 10, base, x0 + 370, base, "#cbd5e1", 2)
        body += text(x0 + 180, base + 30, summary, 12, MUTED, 400, "middle")
    body += rect(120, 800, 1260, 46, "#f8fafc", "#e2e8f0", rx=10)
    body += text(150, 830, "三个都是小样本：50 / 20 / 30。数字可以说明趋势，不能当作产品级指标的置信区间。", 14, BODY)
    note = "注：绝对评估 50 条；OOD 为 50 条里的 7 条 + 另加 13 条，共 20 条；安全为 30 条敏感提示。"
    return w, h, "fig06-absolute-ood-safety", header(w, h, "及格线、OOD 与安全", "三个小样本，拼出“回答本身行不行”") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 900
    body = ""
    # left: source quality bars
    lx, ly, lw, lh = 70, 200, 600, 500
    body += rect(lx, ly, lw, lh, "#f8fafc", "#e2e8f0", rx=14)
    body += text(lx + lw / 2, ly + 40, "质量与多样性（7B，2,000 条）", 17, INK, 700, "middle")
    bars = [("wikiHow", 3.49, TEAL), ("未过滤 SE", 3.33, ORANGE), ("过滤后 SE", 3.83, BLUE)]
    base = ly + lh - 70
    topy = ly + 90
    body += line(lx + 70, base, lx + lw - 30, base, "#cbd5e1", 2)
    for i in range(5):
        yy = base - i * (base - topy) / 4
        body += line(lx + 70, yy, lx + lw - 30, yy, GRID, 1)
        body += text(lx + 52, yy + 5, f"{3.2 + i * 0.2:.1f}", 11, MUTED, 400, "end")
    bw = 90
    gap = (lw - 180) / 3
    for i, (label, value, color) in enumerate(bars):
        bx = lx + 100 + i * gap
        bh = (base - topy) * (value - 3.2) / 0.8
        body += rect(bx, base - bh, bw, bh, color[0], rx=6)
        body += text(bx + bw / 2, base - bh - 10, f"{value:.2f}", 14, color[3], 700, "middle")
        body += text(bx + bw / 2, base + 22, label, 12, MUTED, 500, "middle")

    # right: quantity line
    rx0, ry0, rw, rh = 780, 200, 650, 500
    body += rect(rx0, ry0, rw, rh, "#f8fafc", "#e2e8f0", rx=14)
    body += text(rx0 + rw / 2, ry0 + 40, "数量消融：2K → 32K 基本走平", 17, INK, 700, "middle")
    base2 = ry0 + rh - 70
    top2 = ry0 + 90
    body += line(rx0 + 70, base2, rx0 + rw - 30, base2, "#cbd5e1", 2)
    body += line(rx0 + 70, top2, rx0 + 70, base2, "#cbd5e1", 2)
    for i in range(5):
        yy = base2 - i * (base2 - top2) / 4
        body += line(rx0 + 70, yy, rx0 + rw - 30, yy, GRID, 1)
        body += text(rx0 + 52, yy + 5, f"{3.2 + i * 0.2:.1f}", 11, MUTED, 400, "end")
    pts_x = [2, 4, 8, 16, 32]
    pts_y = [3.83, 3.84, 3.83, 3.84, 3.82]
    xs = [rx0 + 90 + i * (rw - 150) / 4 for i in range(5)]
    def ymap(v):
        return base2 - (v - 3.2) / 0.8 * (base2 - top2)
    body += polyline([(xs[i], ymap(pts_y[i])) for i in range(5)], BLUE[0], 3)
    for i in range(5):
        body += dot(xs[i], ymap(pts_y[i]), 6, BLUE[0])
        body += text(xs[i], base2 + 24, f"{pts_x[i]}K", 12, MUTED, 500, "middle")
    body += text(rx0 + rw / 2, base2 + 50, "训练样本数（指数增长）", 12, MUTED, 400, "middle")
    body += rect(rx0 + 90, ry0 + 105, 300, 42, "#eff6ff", BLUE[2], rx=8)
    body += text(rx0 + 106, ry0 + 132, "16 倍数据，质量分几乎不变", 13, BLUE[3], 700)
    note = "注：数据来自论文 Figure 5 与 Figure 6；质量分为 ChatGPT（GPT-3.5 Turbo）1–6 分均值。"
    return w, h, "fig07-ablations", header(w, h, "消融：质量与多样性有用，单堆数量走平", "7B 模型、2,000 条数据，ChatGPT 打分") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 900
    body = ""
    base, top = 700, 240
    panels = [
        (240, "零样本（1,000 条，无对话样本）", [("Excellent", 45.2, BLUE[0], WHITE), ("Pass", 19.1, TIE, DARK_TEXT), ("Fail", 35.7, "#fca5a5", RED[3])], "42 轮里 15 次失败"),
        (900, "加 30 条对话样本（1,030 条）", [("Excellent", 76.1, BLUE[0], WHITE), ("Pass", 21.7, TIE, DARK_TEXT), ("Fail", 2.2, "#fca5a5", RED[3])], "46 轮里 1 次失败"),
    ]
    for x0, label, segs, summary in panels:
        body += text(x0 + 180, 200, label, 16, INK, 700, "middle")
        yy = base
        for seg_label, value, color, tcolor in segs:
            seg_h = (base - top) * value / 100
            yy -= seg_h
            body += rect(x0, yy, 360, seg_h, color, "#ffffff", rx=0, width=1)
            if seg_h > 26:
                body += text(x0 + 180, yy + seg_h / 2 + 6, f"{seg_label} {value}%", 15, tcolor, 700, "middle")
            else:
                body += text(x0 + 372, yy + seg_h / 2 + 5, f"{seg_label} {value}%", 12, tcolor, 700)
        body += line(x0 - 10, base, x0 + 370, base, "#cbd5e1", 2)
        body += text(x0 + 180, base + 32, summary, 13, MUTED, 500, "middle")
    body += line(620, 470, 870, 470, INK, 3, False, "arrow-ink")
    body += text(745, 452, "+30 条", 16, INK, 700, "middle")
    body += text(745, 500, "对话能力被解锁", 12, MUTED, 400, "middle")
    body += rect(120, 790, 1260, 50, "#f0fdf4", "#bbf7d0", rx=10)
    body += text(150, 822, "零样本已能聊，说明对话能力在预训练里；30 条样本只负责把它叫出来。", 14, GREEN[3], 600)
    note = "注：数据来自论文 Figure 7；10 场实时对话，人工按 Fail/Pass/Excellent 标注。"
    return w, h, "fig08-dialogue", header(w, h, "多轮对话：30 条样本的杠杆", "Excellent 从 45.2% 升到 76.1%，Fail 从 35.7% 降到 2.2%") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 900
    body = ""
    # left 994
    lx, ly, lw, lh = 70, 160, 640, 620
    body += rect(lx, ly, lw, lh, "#fef2f2", "#fecaca", rx=16)
    body += text(lx + 28, ly + 42, "994 条：缺 6 条格式样本", 19, RED[3], 700)
    body += text(lx + 28, ly + 68, "面对“按四个部分写营销计划”", 12, MUTED)
    body += rect(lx + 28, ly + 96, lw - 56, 380, "#ffffff", "#fecaca", rx=10)
    body += lines(lx + 48, ly + 132, [
        "Coffee Shop Marketing Plan",
        "",
        "Executive Summary",
        "The following marketing plan for",
        "Java Jolt Coffee Bar outlines an",
        "aggressive approach to establishing",
        "a thriving coffee shop business in",
        "downtown Pittsburgh ...",
        "",
        "（篇幅很长，但没有按指定结构分节，",
        "  还虚构了大量具体细节）",
    ], 14, BODY, 400, 26)
    body += text(lx + 28, ly + 520, "结果：结构松散、细节虚构", 15, RED[0], 700)
    body += text(lx + 28, ly + 556, "没有营销计划样本 → 不知道“该按什么结构写”", 12, RED[3])

    # right 1000
    rx0, ry0, rw, rh = 790, 160, 640, 620
    body += rect(rx0, ry0, rw, rh, "#f0fdf4", "#bbf7d0", rx=16)
    body += text(rx0 + 28, ry0 + 42, "1,000 条：加 6 条格式样本", 19, GREEN[3], 700)
    body += text(rx0 + 28, ry0 + 68, "同样的提示，按指定结构输出", 12, MUTED)
    body += rect(rx0 + 28, ry0 + 96, rw - 56, 380, "#ffffff", "#bbf7d0", rx=10)
    body += lines(rx0 + 48, ry0 + 132, [
        "Marketing Goals and Objectives",
        "  • Increase awareness ...",
        "  • Drive foot traffic ...",
        "",
        "Define Target Audience",
        "  • Residents / office workers / students",
        "",
        "Research Marketing Tactics",
        "Plan Marketing Tactics",
        "Develop Your Timeline and Budget",
    ], 14, BODY, 400, 30)
    body += text(rx0 + 28, ry0 + 520, "结果：按“目标 / 受众 / 策略 / 时间线 / 预算”分节", 14, GREEN[0], 700)
    body += text(rx0 + 28, ry0 + 556, "训练集里没有营销计划，但它学会了结构惯例", 12, GREEN[3])
    note = "注：来自论文附录 E 的定性演示；6 条样本教的是结构，不是营销知识。"
    return w, h, "fig09-format-samples", header(w, h, "6 条格式样本，解锁结构能力", "994 → 1,000 条，差别只在 6 条带格式约束的示范") + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 10
def fig10():
    w, h = 1500, 900
    body = ""
    body += rect(90, 130, 1320, 640, "#f8fafc", "#e2e8f0", rx=16)
    body += text(120, 176, "引用 LIMA 前的十个口径问题", 20, INK, 700)
    left = [
        "43% 是“相同或更受偏好”，不是胜率",
        "纯胜率对 GPT-4 只有 18%",
        "只有 300 道题、每条提示一个回答",
        "基线是 2023 年 4 月的产品快照",
        "GPT-4 裁判与人类一致性约 78%–79%",
    ]
    right = [
        "1,000 条是对齐数据，不是总训练量",
        "“少”不等于“便宜”：数据靠人工筛写",
        "主实验 65B/1,000，消融 7B/2,000",
        "数量消融只在过滤 SE 内部做到 32K",
        "绝对/OOD/安全分别只有 50/20/30 条",
    ]
    for i, item in enumerate(left):
        y = 250 + i * 82
        body += dot(130, y - 5, 10, BLUE[0])
        body += text(154, y, item, 15, BODY, 500)
    for i, item in enumerate(right):
        y = 250 + i * 82
        body += dot(880, y - 5, 10, BLUE[0])
        body += text(904, y, item, 15, BODY, 500)
    body += rect(120, 700, 1260, 46, "#fffbeb", "#fcd34d", rx=10)
    body += text(150, 730, "先问“谁和谁比、比的是胜还是平、样本多大”，再谈百分点。", 14, ORANGE[3], 600)
    note = "注：这十条覆盖了偏好评测、数据规模、消融设置与小样本结论的主要边界。"
    return w, h, "fig10-checklist", header(w, h, "引用前的十个口径问题", "先分清胜率与“相同或更受偏好”，再看样本量") + body + footer(note, h - 22)


FIGS = [
    fig01,
    fig02,
    fig03,
    fig04,
    fig05,
    fig06,
    fig07,
    fig08,
    fig09,
    fig10,
]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for fn in FIGS:
        w, h, name, svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"{path.name}: {w}x{h}")


if __name__ == "__main__":
    main()
