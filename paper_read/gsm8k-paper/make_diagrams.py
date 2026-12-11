#!/usr/bin/env python3
"""Generate the ten diagrams for the GSM8K article.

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
MONO = "'SFMono-Regular',Consolas,'Liberation Mono',Menlo,monospace"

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


def mono(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}" '
        f'font-family="{MONO}">{esc(value)}</text>'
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


def card(x, y, w, h, label, fill, stroke, label_color, values, size=15, label_size=17):
    out = rect(x, y, w, h, fill, stroke, rx=12)
    out += text(x + 18, y + 32, label, label_size, label_color, 700)
    out += lines(x + 18, y + 62, values, size, BODY, 400, 24)
    return out


# ---------------------------------------------------------------- fig 1
def fig01():
    w, h = 1500, 900
    body = ""

    # left chain
    lx, ly, lw = 90, 165, 760
    body += rect(lx, ly, lw, 610, "#f8fafc", "#cbd5e1", rx=16)
    body += text(lx + 26, ly + 44, "一条 5 步的解", 21, INK, 700)
    body += text(lx + 26, ly + 72, "第 3 步把数量关系搞反了", 13, MUTED, 400)
    steps = [
        ("第 1 步", "读懂题意：April 卖 48 个"),
        ("第 2 步", "May 是 April 的一半 → 24"),
        ("第 3 步", "把“一半”算成了“两倍”"),
        ("第 4 步", "用错误的数量继续相加"),
        ("第 5 步", "得到一个看起来合理的答案"),
    ]
    sy = ly + 110
    for i, (tag, desc) in enumerate(steps):
        bad = i == 2
        fill = "#fef2f2" if bad else "#ffffff"
        stroke = RED[0] if bad else "#e2e8e8"
        body += rect(lx + 34, sy + i * 88, lw - 68, 66, fill, stroke, rx=10)
        body += text(lx + 56, sy + i * 88 + 26, tag, 13, RED[0] if bad else MUTED, 700)
        body += text(lx + 56, sy + i * 88 + 51, desc, 16, BODY)
        if bad:
            body += text(lx + lw - 58, sy + i * 88 + 42, "错误起点", 13, RED[0], 600, "end")
    body += line(lx + lw - 20, sy + 2 * 88 + 33, lx + lw - 20, sy + 4 * 88 + 33, RED[0], 2, True, "arrow-red")
    body += rect(lx + 34, sy + 5 * 88 + 8, 250, 44, RED[0], None, rx=22)
    body += text(lx + 159, sy + 5 * 88 + 36, "最终答案：错", 16, "#ffffff", 700, "middle")
    body += text(lx + 300, sy + 5 * 88 + 36, "错误从第 3 步开始，后面只是把它放大。", 13, RED[3], 600)

    # right metrics
    rx0, ry0, rw = 900, 165, 510
    body += rect(rx0, ry0, rw, 610, "#ffffff", "#cbd5e1", rx=16)
    body += text(rx0 + 26, ry0 + 44, "两个指标，不要混", 21, INK, 700)
    body += card(
        rx0 + 26, ry0 + 72, rw - 52, 150,
        "test@1", BLUE[1], BLUE[2], BLUE[3],
        ["只采 1 个解；最终答案对才算对。", "它衡量“一次做对”的能力。"],
        14, 18,
    )
    body += card(
        rx0 + 26, ry0 + 244, rw - 52, 150,
        "test@100", TEAL[1], TEAL[2], TEAL[3],
        ["采 100 个解；至少一个对就算对。", "它衡量覆盖率，不是选择能力。"],
        14, 18,
    )
    body += rect(rx0 + 26, ry0 + 420, rw - 52, 140, "#fffbeb", "#fcd34d", rx=12)
    body += text(rx0 + 46, ry0 + 456, "关键区别", 17, ORANGE[3], 700)
    body += lines(rx0 + 46, ry0 + 486, [
        "覆盖率上去了，不等于能挑出对的解。",
        "验证器补的正是“选择”这一环。",
    ], 14, BODY, 400, 24)

    note = "注：论文用 test@N 表示 N 次猜测至少对一次的比例；GSM8K 每题 2–8 步。"
    return w, h, "fig01-error-propagation", header(
        w, h,
        "一步错，整条链就废了",
        "自回归生成没有回头路；中间错一步，后面很难救回来",
    ) + body + footer(note, h - 30)


# ---------------------------------------------------------------- fig 2
def fig02():
    w, h = 1500, 900
    body = ""
    # left stacked bar
    px, py, pw, ph = 70, 150, 610, 610
    body += rect(px, py, pw, ph, "#f8fafc", "#e2e8f0", rx=16)
    body += text(px + 28, py + 46, "8.5K 道题的构成", 21, INK, 700)
    body += text(px + 28, py + 74, "总题数 = 7.5K 训练 + 1K 测试", 13, MUTED, 400)
    bx, by, bw, bh = px + 70, py + 120, 150, 420
    train_h = bh * 7.5 / 8.5
    test_h = bh - train_h
    body += rect(bx, by, bw, train_h, BLUE[0], None, rx=10)
    body += rect(bx, by + train_h, bw, test_h, TEAL[0], None, rx=10)
    body += text(bx + bw / 2, by + train_h / 2 - 4, "7.5K", 26, "#ffffff", 700, "middle")
    body += text(bx + bw / 2, by + train_h / 2 + 24, "训练", 14, "#dbeafe", 400, "middle")
    body += text(bx + bw / 2, by + train_h + test_h / 2 + 5, "1K", 16, "#ffffff", 700, "middle")
    body += text(bx + bw + 26, by + 30, "训练集", 15, BLUE[3], 700)
    body += text(bx + bw + 26, by + 54, "用来微调生成器、训练验证器", 13, BODY, 400)
    body += text(bx + bw + 26, by + train_h + 26, "测试集", 15, TEAL[3], 700)
    body += text(bx + bw + 26, by + train_h + 50, "只用于最终评测", 13, BODY, 400)
    body += line(bx + bw + 14, by + train_h, bx + bw + 14, by + train_h, LINE, 2)
    body += text(px + 28, py + 580, "8.5K 是总数；训练/测试按 7.5K/1K 切分。", 13, MUTED, 400)

    # right principles 2x2
    cards = [
        ("高质量", ["人工出题，不用易出错的抓取", "多轮答案一致性检查", "breaking error < 2%"], BLUE),
        ("高多样性", ["主动避免同一语言模板", "计算题间相似度并反馈", "让留出测试集真正测泛化"], TEAL),
        ("中等难度", ["2–8 步；四则运算", "不超出早期代数", "聪明的中学生应该能做"], ORANGE),
        ("自然语言解", ["要求解释思路，不只看算式", "允许不同语言风格", "方便人类检查推理"], PURPLE),
    ]
    for i, (label, vals, color) in enumerate(cards):
        cx = 730 + (i % 2) * 360
        cy = 150 + (i // 2) * 300
        body += card(cx, cy, 330, 270, label, color[1], color[2], color[3], vals, 13, 19)

    body += rect(70, 790, 1360, 70, "#f8fafc", "#e2e8f0", rx=12)
    body += text(92, 820, "采集流程", 15, INK, 700)
    body += text(92, 846, "Upwork 1,000 题 → Surge AI 扩量 → 另一批人重做全部题 → 1.7% 仍有分歧 → 修复或丢弃", 13, BODY)

    note = "注：数据集中还有 GPT-3 few-shot 生成的种子题；承包商可以直接用、改写或完全自己写。"
    return w, h, "fig02-dataset-anatomy", header(
        w, h,
        "GSM8K 的构成：8.5K 道小学应用题",
        "7.5K 训练 + 1K 测试；2–8 步；自然语言解",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 3
def fig03():
    w, h = 1500, 950
    body = ""
    # left chart
    x0, y0, x1, y1 = 110, 210, 880, 760
    body += line(x0, y1, x1, y1, LINE, 2)
    body += line(x0, y1, x0, y0, LINE, 2)
    for v in (0, 20, 40, 60, 80):
        yy = y1 - v / 80 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, str(v), 12, MUTED, 400, "end")
    body += text(x0 + 14, y0 - 18, "Solve rate (%)", 13, MUTED, 400, "start")
    for v in (0, 20, 40, 60, 80, 100):
        xx = x0 + v / 100 * (x1 - x0)
        body += line(xx, y1, xx, y1 + 8, LINE, 2)
        body += text(xx, y1 + 30, str(v), 12, MUTED, 400, "middle")
    body += text((x0 + x1) / 2, y1 + 62, "训练 epoch", 13, MUTED, 400, "middle")

    def curve(points, color, width=3):
        pts = [(x0 + x / 100 * (x1 - x0), y1 - y / 80 * (y1 - y0)) for x, y in points]
        return polyline(pts, color, width)

    body += curve([(0, 0), (5, 7), (10, 11), (20, 15), (40, 18), (60, 19.5), (80, 20.3), (100, 20.6)], BLUE[0], 3)
    body += curve([(0, 0), (1, 62), (2, 77), (5, 78), (10, 76), (20, 74), (40, 72.5), (60, 71.5), (80, 70.8), (100, 70.2)], TEAL[0], 3)
    # peak marker
    px = x0 + 5 / 100 * (x1 - x0)
    body += line(px, y0, px, y1, ORANGE[0], 1.5, True)
    body += text(px + 10, y0 + 24, "test@100 峰值：前几个 epoch", 12, ORANGE[3], 600)
    body += text(x1 - 10, y1 - 56, "test@100", 14, TEAL[3], 700, "end")
    body += text(x1 - 10, y1 - 30, "test@1", 14, BLUE[3], 700, "end")

    # right bars
    rx, ry, rw, rh = 980, 210, 440, 550
    body += rect(rx, ry, rw, rh, "#f8fafc", "#e2e8f0", rx=16)
    body += text(rx + rw / 2, ry + 40, "全量数据上的对照", 18, INK, 700, "middle")
    body += text(rx + rw / 2, ry + 66, "图 2 / 图 5 读数", 12, MUTED, 400, "middle")
    base = ry + rh - 70
    top = ry + 100
    body += line(rx + 56, base, rx + rw - 36, base, "#cbd5e1", 2)
    bars = [("6B 全解", 20.6, BLUE), ("6B 直接答", 5.2, RED), ("175B 全解", 34.4, TEAL)]
    for i, (label, value, color) in enumerate(bars):
        bx = rx + 72 + i * 112
        bh = (base - top) * value / 40
        body += rect(bx, base - bh, 74, bh, color[0], None, rx=6)
        body += text(bx + 37, base - bh - 14, f"{value}%", 16, color[3], 700, "middle")
        body += text(bx + 37, base + 24, label, 12, BODY, 600, "middle")
    body += text(rx + rw / 2, ry + rh - 24, "写中间步骤，比直接报答案高 15.4 个点", 12, MUTED, 400, "middle")

    note = "注：左图是示意图，依据 Figure 3 的趋势；右图数字来自 Figure 2 与 Figure 5。"
    return w, h, "fig03-finetuning-curves", header(
        w, h,
        "微调的两条曲线：test@1 与 test@100",
        "test@1 缓慢上升；test@100 在前几个 epoch 达峰后下降",
    ) + body + footer(note, h - 24)


# ---------------------------------------------------------------- fig 4
def fig04():
    w, h = 1500, 900
    body = ""
    # code box
    body += rect(90, 150, 1320, 220, "#0f172a", None, rx=14)
    body += mono(120, 192, "Natalia sold 48 clips in April.", 18, "#e2e8f0")
    body += mono(120, 236, "In May she sold half as many: <<48/2=24>> 24 clips.", 18, "#fcd34d")
    body += mono(120, 280, "Total: <<48+24=72>> 72 clips.", 18, "#fcd34d")
    body += text(120, 324, "训练时：注解 token 和其他 token 一样，都是普通语言建模目标。", 13, "#94a3b8")

    # flow
    fy = 470
    boxes = [
        ("模型生成文本", "自然语言解"),
        ("识别 <<...>>", "表达式=结果"),
        ("Python eval", "求值"),
        ("覆盖采样", "写入结果"),
    ]
    bw, gap = 250, 70
    for i, (title, sub) in enumerate(boxes):
        bx = 110 + i * (bw + gap)
        body += rect(bx, fy, bw, 110, "#ffffff", "#cbd5e1", rx=12)
        body += text(bx + bw / 2, fy + 44, title, 17, INK, 700, "middle")
        body += text(bx + bw / 2, fy + 72, sub, 13, MUTED, 400, "middle")
        if i < len(boxes) - 1:
            body += line(bx + bw + 8, fy + 55, bx + bw + gap - 8, fy + 55, INK, 3, False, "arrow-ink")
    # fallback dashed
    body += line(110 + 2 * (bw + gap) + bw / 2, fy + 118, 110 + 2 * (bw + gap) + bw / 2, fy + 150, ORANGE[0], 2, True, "arrow-orange")
    body += rect(110 + 2 * (bw + gap) - 70, fy + 156, 390, 48, ORANGE[1], ORANGE[2], rx=10)
    body += text(110 + 2 * (bw + gap) + 125, fy + 186, "超时 / 报错 → 跳过注解，退回普通采样", 13, ORANGE[3], 600, "middle")

    # bottom cards
    cards = [
        ("注解从哪来", ["硬编码逻辑 + 微调语言模型", "不是人工逐条标注", "可能漏标，但很少标错"], BLUE),
        ("测试时怎么用", ["格式正确才覆盖", "只覆盖 = 后、>> 前", "其余 token 照常采样"], TEAL),
        ("已知 bug", ["原始计算器有实现问题", "报告成绩轻微低估 < 1%", "修好后验证约 +1%"], ORANGE),
    ]
    for i, (label, vals, color) in enumerate(cards):
        cx = 90 + i * 450
        body += card(cx, 700, 420, 150, label, color[1], color[2], color[3], vals, 12, 16)

    note = "注：计算器把“推理”和“算术”分开；它补的是算术错误，不补题意理解错误。"
    return w, h, "fig04-calculator", header(
        w, h,
        "计算器注解：把算术交给 Python",
        "训练时注入 <<表达式=结果>>；测试时覆盖采样",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 5
def fig05():
    w, h = 1500, 950
    body = ""
    # pipeline
    fy = 185
    boxes = [
        ("题目", "GSM8K"),
        ("生成器", "微调 2 epoch"),
        ("100 个解/题", "温度 0.7"),
        ("按最终答案打标", "正 / 负"),
        ("验证器", "训练 1 epoch"),
        ("排序", "验证分数"),
        ("top-1", "自动判分"),
    ]
    bw, gap = 170, 30
    for i, (title, sub) in enumerate(boxes):
        bx = 60 + i * (bw + gap)
        fill = "#ffffff"
        stroke = "#cbd5e1"
        if i in (1, 4):
            fill, stroke = BLUE[1], BLUE[2]
        body += rect(bx, fy, bw, 100, fill, stroke, rx=12)
        body += text(bx + bw / 2, fy + 40, title, 15, INK, 700, "middle")
        body += text(bx + bw / 2, fy + 68, sub, 12, MUTED, 400, "middle")
        if i < len(boxes) - 1:
            body += line(bx + bw + 4, fy + 50, bx + bw + gap - 4, fy + 50, INK, 2.5, False, "arrow-ink")

    # left structure card
    body += rect(70, 350, 640, 470, "#f8fafc", "#e2e8f0", rx=16)
    body += text(96, 392, "验证器结构", 19, INK, 700)
    body += lines(96, 430, [
        "• 一个语言模型 + 一个标量头。",
        "• 标量头只有 bias 和 gain，作用在特殊 token 的 logit 上。",
        "• 默认 token-level：每个 token 后都预测一次。",
        "• 联合目标：验证损失 + 语言建模损失，1:1 混合。",
        "• 训练时 mask 题目 token，只在解的 token 上算损失。",
        "• 默认从生成器初始化；论文说比从预训练模型初始化略好。",
    ], 14, BODY, 400, 30)
    body += rect(96, 620, 588, 160, "#eff6ff", "#bfdbfe", rx=12)
    body += text(116, 656, "token-level 的直观解释", 16, BLUE[3], 700)
    body += lines(116, 686, [
        "每读一个 token，都判断“这条解还有没有希望”。",
        "它像一条随推理推进的信心曲线。",
        "Appendix F 可以把每个 token 染成绿/红，看信心在哪一步掉下去。",
    ], 13, BODY, 400, 24)

    # right data card
    body += rect(750, 350, 680, 470, "#fffbeb", "#fcd34d", rx=16)
    body += text(776, 392, "数据账", 19, ORANGE[3], 700)
    body += lines(776, 430, [
        "• 7.5K 道训练题 × 100 个解 ≈ 75 万个候选解。",
        "• 验证器不是只看 7.5K 道题，而是看 75 万个“题目 + 解”。",
        "• 1:1 混合语言数据，相当于把原始语言数据上采样 100 倍。",
        "• 这个规模是验证器能学到东西的前提。",
        "• 也是它在小数据上容易过拟合的原因：题太少，很快开始背答案。",
    ], 14, BODY, 400, 32)
    body += rect(776, 610, 628, 170, "#ffffff", "#fcd34d", rx=12)
    body += text(798, 646, "为什么分开训练", 16, ORANGE[3], 700)
    body += lines(798, 676, [
        "生成器和验证器分开，限制生成器的训练、防止过拟合。",
        "原则上可以合成一个模型，但这篇论文没有这么做。",
        "默认同尺寸；消融里再单独改变大小。",
    ], 13, BODY, 400, 24)

    note = "注：验证器只看最终答案；答案对、过程错的解会被标成正样本，这是结构性的 false positive。"
    return w, h, "fig05-verifier-pipeline", header(
        w, h,
        "验证器的训练与使用",
        "生成器 2 epoch → 每题 100 个解 → 按最终答案打标 → 验证器 1 epoch",
    ) + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 6
def fig06():
    w, h = 1500, 900
    body = ""
    x0, y0, x1, y1 = 120, 200, 1060, 760
    body += line(x0, y1, x1, y1, LINE, 2)
    body += line(x0, y1, x0, y0, LINE, 2)
    for v in (0, 10, 20, 30, 40, 50, 60):
        yy = y1 - v / 60 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, str(v), 12, MUTED, 400, "end")
    body += text(x0 + 14, y0 - 18, "Test solve rate (%)", 13, MUTED, 400, "start")

    bars = [
        ("6B 微调", 20.6, BLUE, "1 个解"),
        ("6B 验证器", 38.8, TEAL, "100 个解"),
        ("175B 微调", 34.4, BLUE, "1 个解"),
        ("175B 验证器", 55.9, TEAL, "100 个解"),
    ]
    bw = 150
    gap = 80
    for i, (label, value, color, sub) in enumerate(bars):
        bx = x0 + 80 + i * (bw + gap)
        bh = (y1 - y0) * value / 60
        body += rect(bx, y1 - bh, bw, bh, color[0], None, rx=8)
        body += text(bx + bw / 2, y1 - bh - 18, f"{value}%", 20, color[3], 700, "middle")
        body += text(bx + bw / 2, y1 + 28, label, 13, BODY, 600, "middle")
        body += text(bx + bw / 2, y1 + 50, sub, 11, MUTED, 400, "middle")

    # reference line at 34.4
    ry = y1 - (y1 - y0) * 34.4 / 60
    body += line(x0 + 40, ry, x1 - 20, ry, ORANGE[0], 1.5, True)
    body += text(x0 + 20, ry - 8, "虚线 = 175B 微调 34.4%", 12, ORANGE[3], 600, "start")

    # right callout
    body += rect(1130, 200, 310, 560, "#f8fafc", "#e2e8f0", rx=16)
    body += text(1152, 242, "口径提醒", 18, INK, 700)
    body += lines(1152, 278, [
        "• 6B 验证器高 4.4 个点。",
        "• 30× 是参数量之比：",
        "  175B / 6B ≈ 29.2。",
        "• 6B 验证器要生成 100 个解、",
        "  再打分 100 次，推理成本",
        "  反而更高。",
        "• 175B 验证器只有一次运行。",
        "• 这是选择准确率，不是 pass@1。",
    ], 13, BODY, 400, 27)
    body += rect(1152, 640, 266, 90, "#fffbeb", "#fcd34d", rx=10)
    body += text(1170, 672, "不要把“30×”读成", 13, ORANGE[3], 700)
    body += text(1170, 700, "“30× 更便宜”。", 15, ORANGE[3], 700)

    note = "注：数字为 Figure 5 坐标读数；6B 微调 20.6% 来自正文。175B 验证器没有误差棒。"
    return w, h, "fig06-main-results", header(
        w, h,
        "主结果：6B 验证器略胜 175B 微调",
        "Figure 5 读数；100 个解/题；6B 验证器约 38.8%，175B 微调约 34.4%",
    ) + body + footer(note, h - 24)


# ---------------------------------------------------------------- fig 7
def fig07():
    w, h = 1500, 950
    body = ""
    # panel A
    ax, ay, aw, ah = 60, 160, 440, 620
    body += rect(ax, ay, aw, ah, "#f8fafc", "#e2e8f0", rx=16)
    body += text(ax + 24, ay + 44, "A. token-level vs solution-level", 17, INK, 700)
    body += text(ax + 24, ay + 72, "token 起步慢，最终更高", 12, MUTED, 400)
    cx0, cy0, cx1, cy1 = ax + 50, ay + 120, ax + aw - 30, ay + 480
    body += line(cx0, cy1, cx1, cy1, LINE, 2)
    body += line(cx0, cy1, cx0, cy0, LINE, 2)
    body += polyline([(cx0, cy1), (cx0 + 90, cy0 + 150), (cx0 + 190, cy0 + 90), (cx1, cy0 + 40)], BLUE[0], 3)
    body += polyline([(cx0, cy1), (cx0 + 90, cy0 + 80), (cx0 + 190, cy0 + 110), (cx1, cy0 + 150)], ORANGE[0], 3, True)
    body += text(cx1 - 4, cy0 + 30, "token-level", 12, BLUE[3], 600, "end")
    body += text(cx1 - 4, cy0 + 170, "solution-level", 12, ORANGE[3], 600, "end")
    body += text(ax + 24, ay + 530, "solution-level 很快过拟合；", 12, BODY)
    body += text(ax + 24, ay + 554, "token-level 后期还在涨。", 12, BODY)

    # panel B
    bx0, by0, bw0, bh0 = 530, 160, 440, 620
    body += rect(bx0, by0, bw0, bh0, "#f8fafc", "#e2e8f0", rx=16)
    body += text(bx0 + 24, by0 + 44, "B. 联合目标 vs 只做验证", 17, INK, 700)
    body += text(bx0 + 24, by0 + 72, "联合语言建模目标严格更好", 12, MUTED, 400)
    base = by0 + 480
    body += line(bx0 + 60, base, bx0 + bw0 - 40, base, "#cbd5e1", 2)
    bars = [("verification-only", 0.72, GRAY), ("joint", 0.92, TEAL)]
    for i, (label, frac, color) in enumerate(bars):
        bx = bx0 + 90 + i * 150
        bh = 260 * frac
        body += rect(bx, base - bh, 90, bh, color[0], None, rx=8)
        body += text(bx + 45, base - bh - 14, "低" if i == 0 else "高", 15, color[3], 700, "middle")
        body += text(bx + 45, base + 24, label, 11, BODY, 600, "middle")
    body += text(bx0 + 24, by0 + 530, "更好的语言理解，帮助区分样本。", 12, BODY)
    body += text(bx0 + 24, by0 + 554, "注意：语言数据也被上采样了 100×。", 12, MUTED, 400)

    # panel C 2x2
    cx0, cy0, cw, ch = 1000, 160, 440, 620
    body += rect(cx0, cy0, cw, ch, "#f8fafc", "#e2e8f0", rx=16)
    body += text(cx0 + 24, cy0 + 44, "C. 生成器大小 vs 验证器大小", 17, INK, 700)
    body += text(cx0 + 24, cy0 + 72, "大生成器 + 小验证器更划算", 12, MUTED, 400)
    gx, gy = cx0 + 70, cy0 + 120
    cell_w, cell_h = 140, 150
    labels = [
        ("6B Gen", "6B Ver", "低"),
        ("6B Gen", "175B Ver", "中"),
        ("175B Gen", "6B Ver", "较高"),
        ("175B Gen", "175B Ver", "最高"),
    ]
    for i, (g, v, score) in enumerate(labels):
        col = i % 2
        row = i // 2
        x = gx + col * (cell_w + 30)
        y = gy + row * (cell_h + 30)
        fill = "#f0fdf4" if i == 2 else "#ffffff"
        stroke = GREEN[0] if i == 2 else "#cbd5e1"
        body += rect(x, y, cell_w, cell_h, fill, stroke, rx=10)
        body += text(x + cell_w / 2, y + 38, g, 13, INK, 600, "middle")
        body += text(x + cell_w / 2, y + 66, "+", 13, MUTED, 400, "middle")
        body += text(x + cell_w / 2, y + 94, v, 13, INK, 600, "middle")
        body += text(x + cell_w / 2, y + 128, score, 15, GREEN[3] if i == 2 else MUTED, 700, "middle")
    body += text(cx0 + 24, cy0 + 530, "大生成器 + 小验证器 > 小生成器 + 大验证器。", 12, BODY)
    body += text(cx0 + 24, cy0 + 554, "验证器可能只靠粗粒度启发式。", 12, MUTED, 400)

    note = "注：A/B 为示意图，依据论文 Figure 6 的结论；C 的“低/中/较高/最高”是相对排序，不是精确数值。"
    return w, h, "fig07-ablations", header(
        w, h,
        "三个消融：token-level、联合目标、大小配比",
        "每个选择都对应一个工程取舍",
    ) + body + footer(note, h - 22)


# ---------------------------------------------------------------- fig 8
def fig08():
    w, h = 1500, 950
    body = ""
    # left curve
    x0, y0, x1, y1 = 100, 210, 900, 760
    body += line(x0, y1, x1, y1, LINE, 2)
    body += line(x0, y1, x0, y0, LINE, 2)
    for v in (34, 36, 38, 40, 42):
        yy = y1 - (v - 34) / 8 * (y1 - y0)
        body += line(x0, yy, x1, yy, GRID, 1)
        body += text(x0 - 12, yy + 5, str(v), 12, MUTED, 400, "end")
    body += text(x0 + 14, y0 - 18, "6B 验证器 solve rate (%)", 13, MUTED, 400, "start")
    ticks = [25, 100, 400, 1600, 3200]
    for v in ticks:
        xx = x0 + (math.log10(v) - math.log10(25)) / (math.log10(3200) - math.log10(25)) * (x1 - x0)
        body += line(xx, y1, xx, y1 + 8, LINE, 2)
        body += text(xx, y1 + 30, str(v), 12, MUTED, 400, "middle")
    body += text((x0 + x1) / 2, y1 + 62, "每题生成的解数（对数轴）", 13, MUTED, 400, "middle")

    def pt(n, v):
        xx = x0 + (math.log10(n) - math.log10(25)) / (math.log10(3200) - math.log10(25)) * (x1 - x0)
        yy = y1 - (v - 34) / 8 * (y1 - y0)
        return xx, yy

    pts = [pt(25, 36.5), pt(50, 38.0), pt(100, 39.4), pt(200, 40.8), pt(400, 41.9), pt(800, 40.2), pt(1600, 38.8), pt(3200, 37.4)]
    body += polyline(pts, TEAL[0], 3)
    for n, v in [(400, 41.9), (100, 39.4)]:
        xx, yy = pt(n, v)
        body += dot(xx, yy, 7, TEAL[0])
    xx, yy = pt(400, 41.9)
    body += text(xx + 12, yy - 14, "峰值：400 个解", 12, TEAL[3], 600)
    xx, yy = pt(100, 39.4)
    body += text(xx + 12, yy + 26, "默认：100 个解", 12, MUTED, 600)
    xx, yy = pt(3200, 37.4)
    body += text(xx - 10, yy + 30, "3200：下降", 12, RED[3], 600, "end")

    # right voting
    rx, ry, rw, rh = 980, 210, 450, 550
    body += rect(rx, ry, rw, rh, "#f8fafc", "#e2e8f0", rx=16)
    body += text(rx + 24, ry + 44, "多数投票：只数最终答案", 18, INK, 700)
    rows = [
        ("100 个解", "top 3–5 投票", 5),
        ("3200 个解", "top 30 投票", 30),
    ]
    for i, (pool, vote, k) in enumerate(rows):
        yy = ry + 110 + i * 190
        body += text(rx + 26, yy, pool, 14, BODY, 600)
        body += text(rx + 26, yy + 28, vote, 15, TEAL[3], 700)
        # pool dots
        for j in range(10):
            body += rect(rx + 30 + j * 30, yy + 54, 22, 22, "#dbeafe", None, rx=5)
        # top-k highlight
        for j in range(min(k, 10)):
            body += rect(rx + 30 + j * 30, yy + 54, 22, 22, TEAL[0], None, rx=5)
        body += text(rx + 340, yy + 72, f"前 {k}", 11, MUTED, 400, "start")
    body += line(rx + 24, ry + 360, rx + rw - 24, ry + 360, "#e2e8f0", 1)
    body += lines(rx + 26, ry + 400, [
        "候选池越大，越该多听几个意见；",
        "但不能全听，低分样本质量差。",
        "投票只使用最终答案，不看过程。",
    ], 13, BODY, 400, 26)
    body += text(rx + 26, ry + 510, "这是 top-1 的一个 cheap ensemble。", 12, MUTED, 400)

    note = "注：左图依据论文 Figure 7a 的趋势绘制；具体数值为示意，论文只报告“在 400 处达到峰值”。"
    return w, h, "fig08-test-time-compute", header(
        w, h,
        "测试时计算：400 个解是拐点",
        "6B 验证器；搜索越多不一定越好",
    ) + body + footer(note, h - 24)


# ---------------------------------------------------------------- fig 9
def fig09():
    w, h = 1500, 920
    body = ""
    cols = [
        ("微调", "dropout 显著优于基线", BLUE, 0.62, 0.80),
        ("solution-level 验证器", "增益最大；加上后接近 token-level", ORANGE, 0.55, 0.86),
        ("token-level 验证器", "本来不易过拟合；仍有小幅提升", TEAL, 0.82, 0.90),
    ]
    for i, (title, sub, color, v0, v1) in enumerate(cols):
        x = 70 + i * 470
        y = 170
        ww, hh = 430, 560
        body += rect(x, y, ww, hh, "#f8fafc", "#e2e8f0", rx=16)
        body += text(x + 24, y + 44, title, 18, INK, 700)
        body += text(x + 24, y + 70, sub, 12, MUTED, 400)
        base = y + 450
        body += line(x + 50, base, x + ww - 40, base, "#cbd5e1", 2)
        for j, (label, frac) in enumerate([("dropout 0", v0), ("dropout 0.2", v1)]):
            bx = x + 80 + j * 150
            bh = 300 * frac
            body += rect(bx, base - bh, 90, bh, color[0] if j else GRAY[0], None, rx=8)
            body += text(bx + 45, base - bh - 14, "低" if j == 0 else "高", 13, MUTED if j == 0 else color[3], 700, "middle")
            body += text(bx + 45, base + 24, label, 11, BODY, 600, "middle")
        body += text(x + 24, y + 510, "20% residual dropout", 13, color[3], 700)
        if i == 2:
            body += text(x + 24, y + 536, "Figure 8c 还把 batch 放大 4×", 12, MUTED, 400)

    body += rect(70, 770, 1360, 90, "#fffbeb", "#fcd34d", rx=12)
    body += text(92, 804, "一个容易被忽略的前提", 15, ORANGE[3], 700)
    body += text(92, 832, "GPT-3 预训练没有 dropout；要加 dropout，得先带 dropout 额外预训练一段，再微调。它不是零成本开关。", 13, BODY)

    note = "注：柱高为示意图，不是论文报告的精确数值；结论来自 Figure 8 的趋势。"
    return w, h, "fig09-dropout", header(
        w, h,
        "dropout：小数据上的免费正则",
        "20% residual dropout；GPT-3 预训练没有 dropout",
    ) + body + footer(note, h - 18)


# ---------------------------------------------------------------- fig 10
def fig10():
    w, h = 1500, 900
    body = ""
    ty = 430
    body += line(90, ty, 1410, ty, LINE, 3, False, "arrow-ink")
    nodes = [
        ("2021-10", "GSM8K + 验证器", ["结果标签", "best-of-N 选择"], BLUE, True),
        ("2022", "过程 vs 结果监督", ["Uesato 等", "GSM8K 上的比较"], GRAY, False),
        ("2023-05", "PRM800K", ["步级人工标签", "Let's Verify Step by Step"], GREEN, True),
        ("2024", "测试时计算", ["PRM 搜索", "顺序修订"], PURPLE, False),
        ("2024", "Large Language Monkeys", ["重复采样", "覆盖率 vs 精确率"], ORANGE, True),
        ("2024-25", "RLVR / R1", ["可验证奖励", "端到端 RL"], TEAL, False),
    ]
    for i, (year, title, subs, color, above) in enumerate(nodes):
        x = 150 + i * 235
        body += dot(x, ty, 10, color[0])
        if above:
            by = ty - 190
            body += line(x, ty - 12, x, by + 120, color[0], 2)
        else:
            by = ty + 80
            body += line(x, ty + 12, x, by, color[0], 2)
        bw, bh = 210, 120
        bx = x - bw / 2
        body += rect(bx, by, bw, bh, color[1], color[2], rx=12)
        body += text(x, by + 30, year, 13, color[3], 700, "middle")
        body += text(x, by + 56, title, 15, INK, 700, "middle")
        body += text(x, by + 82, subs[0], 12, BODY, 400, "middle")
        body += text(x, by + 104, subs[1], 12, BODY, 400, "middle")

    # bottom band
    body += rect(90, 690, 1320, 140, "#f8fafc", "#e2e8f0", rx=14)
    body += text(116, 726, "同一条主线，三次变化", 16, INK, 700)
    body += lines(116, 758, [
        "评分器：结果验证器（ORM）→ 过程验证器（PRM）→ 可验证奖励函数。",
        "生成器：固定不动 → 只在测试时多采样 → 用 RL 直接更新。",
        "问题：能不能挑出对的解？→ 能不能判断每一步？→ 能不能把判断变成训练信号？",
    ], 13, BODY, 400, 26)

    note = "注：时间线为简化示意；每项工作与 GSM8K 的关系见正文第 11 节。"
    return w, h, "fig10-lineage", header(
        w, h,
        "从 GSM8K 到 PRM、RLVR 与测试时计算",
        "同一条主线：生成多个候选，用一个评分器挑",
    ) + body + footer(note, h - 20)


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figs = [
        fig01, fig02, fig03, fig04, fig05,
        fig06, fig07, fig08, fig09, fig10,
    ]
    for fn in figs:
        w, h, name, svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name} ({w}x{h})")


if __name__ == "__main__":
    main()
