#!/usr/bin/env python3
"""Generate the nine diagrams for the Large Language Monkeys article.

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
        rect(x, y, width, 22, color[1], color[2], rx=11)
        + text(x + width / 2, y + 15, label, 10, color[3], 600, "middle")
    )


def arrow(x1, y1, x2, y2, color=GRAY[0], width=1.8, dashed=False):
    return line(x1, y1, x2, y2, color, width, dashed=dashed, marker="arrow-gray")


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(
        w, h,
        "重复采样：覆盖率问“有没有”，精确率问“找不找得到”",
        "同一道题采样 N 次，再用验证器选一个答案；成功率受两个能力共同约束",
    )]

    # Pipeline
    p.append(rect(26, 104, 104, 58, BLUE[1], BLUE[2], rx=9))
    p.append(text(78, 128, "一道题", 11.5, BLUE[3], 700, "middle"))
    p.append(text(78, 148, "prompt", 9.5, MUTED, 400, "middle"))
    p.append(arrow(130, 133, 158, 133, BLUE[0], 1.8))

    p.append(rect(160, 104, 104, 58, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(212, 128, "LLM", 12, INK, 700, "middle"))
    p.append(text(212, 148, "temperature > 0", 9, MUTED, 400, "middle"))
    p.append(arrow(264, 133, 292, 133, GRAY[0], 1.8))

    # sample stack
    for i in range(4):
        p.append(rect(294 + i * 7, 98 + i * 7, 118, 58, "#ffffff", GRAY[2], rx=7, opacity=0.95))
    p.append(rect(300, 104, 118, 58, "#ffffff", GRAY[0], rx=7))
    p.append(text(359, 128, "N 个样本", 11, INK, 700, "middle"))
    p.append(text(359, 148, "独立采样", 9, MUTED, 400, "middle"))
    p.append(arrow(432, 133, 466, 133, GRAY[0], 1.8))

    p.append(rect(468, 104, 122, 58, TEAL[1], TEAL[2], rx=9))
    p.append(text(529, 128, "验证器", 11.5, TEAL[3], 700, "middle"))
    p.append(text(529, 148, "测试 / 检查器 / RM", 8.5, MUTED, 400, "middle"))
    p.append(arrow(590, 133, 622, 133, TEAL[0], 1.8))

    p.append(rect(624, 104, 100, 58, GREEN[1], GREEN[2], rx=9))
    p.append(text(674, 128, "最终答案", 11, GREEN[3], 700, "middle"))
    p.append(text(674, 148, "成功 / 失败", 9, MUTED, 400, "middle"))

    # Two metric cards
    p.append(rect(40, 204, 320, 150, BLUE[1], BLUE[2], rx=10))
    p.append(text(58, 232, "① 覆盖率 coverage", 13, BLUE[3], 700))
    p.append(text(58, 258, "采样 N 次，至少有一个正确答案", 10.5, BODY, 500))
    p.append(text(58, 280, "的题目比例", 10.5, BODY, 500))
    p.append(text(58, 310, "代码任务 = pass@k", 10, MUTED, 400))
    p.append(text(58, 330, "数学任务 = oracle 最终答案", 10, MUTED, 400))
    p.append(text(312, 286, "↑", 26, BLUE[0], 700, "middle"))

    p.append(rect(390, 204, 320, 150, TEAL[1], TEAL[2], rx=10))
    p.append(text(408, 232, "② 精确率 precision", 13, TEAL[3], 700))
    p.append(text(408, 258, "在一堆样本里，把正确的那几个", 10.5, BODY, 500))
    p.append(text(408, 280, "挑出来的能力", 10.5, BODY, 500))
    p.append(text(408, 310, "多数投票 / 奖励模型 / PRM", 10, MUTED, 400))
    p.append(text(408, 330, "自动验证器也会犯错", 10, MUTED, 400))
    p.append(text(662, 286, "↑", 26, TEAL[0], 700, "middle"))

    # Middle inequality
    p.append(rect(150, 380, 450, 48, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(375, 402, "成功率 ≤ 覆盖率", 15, INK, 700, "middle"))
    p.append(text(375, 420, "覆盖率是上限；精确率决定离上限有多近", 9.5, MUTED, 400, "middle"))

    # Dot grid illustration
    p.append(text(375, 462, "一堆样本里，绿色是正确的；验证器能找到吗？", 10, MUTED, 400, "middle"))
    dots = [0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    for i, v in enumerate(dots):
        x = 195 + (i % 10) * 36
        y = 482 + (i // 10) * 30
        p.append(dot(x, y, 8, GREEN[0] if v else RED[2], GREEN[0] if v else RED[0], 1.4))
    p.append(text(375, 552, "覆盖率很高不等于成功率高：稀有正确解需要能 scaling 的验证器", 11, RED[3], 600, "middle"))

    p.append(footer("示意：流程来自论文 Figure 1；两个指标的定义见 §2。", 584))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 620
    p = [header(
        w, h,
        "覆盖率 × 精确率：推理算力的两本账",
        "覆盖率是模型能力，精确率是系统能力；两者都高，采样预算才花得值",
    )]

    # Funnel
    p.append(text(182, 104, "从样本到成功：两级漏斗", 11.5, INK, 700, "middle"))
    stages = [
        (48, 132, 268, 52, "N 个独立样本", "100%（预算）", GRAY),
        (78, 202, 208, 52, "至少一个正确", "覆盖率，例如 80%", BLUE),
        (108, 272, 148, 52, "选中的答案正确", "成功率，例如 40%", TEAL),
    ]
    for x, y, ww, hh, l1, l2, color in stages:
        p.append(rect(x, y, ww, hh, color[1], color[2], rx=9))
        p.append(text(x + ww / 2, y + 22, l1, 11, color[3], 700, "middle"))
        p.append(text(x + ww / 2, y + 41, l2, 9.5, MUTED, 400, "middle"))
    for y in (184, 254):
        p.append(arrow(182, y, 182, y + 16, GRAY[0], 1.6))
    p.append(text(182, 350, "缺口 = 精确率损失", 10.5, RED[3], 700, "middle"))

    # 2x2 matrix
    p.append(text(546, 104, "覆盖率与精确率的组合", 11.5, INK, 700, "middle"))
    mx, my, mw, mh = 402, 132, 300, 210
    p.append(rect(mx, my, mw / 2, mh / 2, GREEN[1], GREEN[2], rx=7))
    p.append(rect(mx + mw / 2, my, mw / 2, mh / 2, ORANGE[1], ORANGE[2], rx=7))
    p.append(rect(mx, my + mh / 2, mw / 2, mh / 2, PURPLE[1], PURPLE[2], rx=7))
    p.append(rect(mx + mw / 2, my + mh / 2, mw / 2, mh / 2, RED[1], RED[2], rx=7))

    p.append(text(mx + mw / 4, my + 30, "高覆盖 + 高精度", 10, GREEN[3], 700, "middle"))
    p.append(text(mx + mw / 4, my + 50, "代码 + 单元测试", 9, BODY, 500, "middle"))
    p.append(text(mx + mw / 4, my + 68, "成功率最高", 9, MUTED, 400, "middle"))

    p.append(text(mx + 3 * mw / 4, my + 30, "高覆盖 + 低精度", 10, ORANGE[3], 700, "middle"))
    p.append(text(mx + 3 * mw / 4, my + 50, "MATH + 多数投票", 9, BODY, 500, "middle"))
    p.append(text(mx + 3 * mw / 4, my + 68, "采样白花", 9, MUTED, 400, "middle"))

    p.append(text(mx + mw / 4, my + mh / 2 + 30, "低覆盖 + 高精度", 10, PURPLE[3], 700, "middle"))
    p.append(text(mx + mw / 4, my + mh / 2 + 50, "最难题 + 好验证器", 9, BODY, 500, "middle"))
    p.append(text(mx + mw / 4, my + mh / 2 + 68, "无米下锅", 9, MUTED, 400, "middle"))

    p.append(text(mx + 3 * mw / 4, my + mh / 2 + 30, "低覆盖 + 低精度", 10, RED[3], 700, "middle"))
    p.append(text(mx + 3 * mw / 4, my + mh / 2 + 50, "超难 + 弱验证器", 9, BODY, 500, "middle"))
    p.append(text(mx + 3 * mw / 4, my + mh / 2 + 68, "先补 base", 9, MUTED, 400, "middle"))

    p.append(text(mx + mw / 2, my + mh + 22, "覆盖率 →", 9.5, MUTED, 400, "middle"))
    p.append(text(mx - 12, my + mh / 2, "精确率 →", 9.5, MUTED, 400, "middle").replace(
        'text-anchor="start"', 'text-anchor="middle" transform="rotate(-90 %d %d)"' % (mx - 12, my + mh / 2)
    ))

    # Bottom
    p.append(rect(48, 388, 654, 96, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 416, "覆盖率回答“模型能不能”，精确率回答“系统能不能”", 12, BLUE[3], 700, "middle"))
    p.append(text(375, 440, "有自动验证器时，两者可以合并；没有时，必须先测覆盖率上限，再单独投资验证器", 10.5, BODY, 500, "middle"))
    p.append(text(375, 462, "把“采样一万次”当成结论，等于只看第一级漏斗", 10.5, RED[3], 600, "middle"))

    p.append(rect(48, 504, 654, 54, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 526, "论文最重要的负面结果：覆盖率从 82.9% 涨到 98.44%，", 10.5, BODY, 600, "middle"))
    p.append(text(375, 546, "选择后的成功率只从 40.50% 涨到 41.41%（MATH，Llama-3-8B-Instruct）", 10.5, BODY, 600, "middle"))

    p.append(footer("来源：论文 §2、§4；漏斗与矩阵是论文概念的可视化，不是原文图。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 640
    p = [header(
        w, h,
        "五个任务，一条验证器谱系",
        "从可靠的证明检查器，到只看最终答案的 oracle，再到会饱和的模型选择器",
    )]

    # Spectrum
    p.append(line(48, 116, 702, 116, GRAY[0], 2, marker="arrow-gray"))
    p.append(text(48, 104, "自动、可靠", 10, GREEN[3], 700))
    p.append(text(702, 104, "模型、易饱和", 10, RED[3], 700, "end"))

    cards = [
        (46, 138, 124, "Lean4 检查器", "MiniF2F-MATH", "证明可机器检查", GREEN),
        (178, 138, 124, "仓库单元测试", "SWE-bench Lite", "flaky / 假阴性", TEAL),
        (310, 138, 124, "隐藏测试用例", "CodeContests", "多正确输出", BLUE),
        (442, 138, 124, "最终答案 oracle", "GSM8K / MATH", "只看结果", ORANGE),
        (574, 138, 128, "多数投票 / RM", "真实选择", "约 100 样本饱和", RED),
    ]
    for x, y, ww, l1, l2, l3, color in cards:
        p.append(rect(x, y, ww, 82, color[1], color[2], rx=8))
        p.append(text(x + ww / 2, y + 24, l1, 10, color[3], 700, "middle"))
        p.append(text(x + ww / 2, y + 45, l2, 9, BODY, 500, "middle"))
        p.append(text(x + ww / 2, y + 64, l3, 8.5, MUTED, 400, "middle"))

    # Table
    p.append(rect(48, 246, 654, 32, "#e2e8f0", None, rx=5))
    p.append(text(62, 267, "任务", 11, INK, 700))
    p.append(text(190, 267, "规模", 11, INK, 700))
    p.append(text(310, 267, "验证器", 11, INK, 700))
    p.append(text(540, 267, "覆盖率口径", 11, INK, 700))

    rows = [
        ("GSM8K", "128 题", "无自动验证器", "oracle 最终答案", ORANGE),
        ("MATH", "128 题", "无自动验证器", "oracle 最终答案", ORANGE),
        ("MiniF2F-MATH", "130 题", "Lean4 证明检查器", "pass@k", GREEN),
        ("CodeContests", "140 题", "隐藏测试用例", "pass@k", BLUE),
        ("SWE-bench Lite", "300 题", "仓库单元测试", "pass@k（250 次）", TEAL),
    ]
    y = 286
    for name, size, verifier, metric, color in rows:
        p.append(rect(48, y, 654, 50, color[1], color[2], rx=6))
        p.append(rect(48, y, 5, 50, color[0], None, rx=2))
        p.append(text(62, y + 30, name, 10.5, color[3], 700))
        p.append(text(190, y + 30, size, 10, BODY, 500))
        p.append(text(310, y + 30, verifier, 10, BODY, 500))
        p.append(text(540, y + 30, metric, 10, color[3], 600))
        y += 56

    # Insight
    p.append(rect(48, 578, 654, 42, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 604, "验证器越靠右，覆盖率越难直接变成成功率；越靠左，验证器本身越可靠", 11, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §2、附录 A–B；任务是 pass-fail 设置，开放式任务不在范围内。", 632))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 650
    p = [header(
        w, h,
        "覆盖率随采样数上升：头条数字与相对增益的陷阱",
        "左：高覆盖率任务；右：低起点任务的相对增益很大，绝对水平仍可能很低",
    )]

    def panel(x0, y0, pw, ph, title, ymax, labels):
        p.append(text(x0 + pw / 2, y0 - 8, title, 11, INK, 700, "middle"))
        left, right, top, bottom = x0, x0 + pw, y0 + 8, y0 + ph
        p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
        for i in range(5):
            y = bottom - i * (bottom - top) / 4
            p.append(line(left, y, right, y, GRID, 1))
            p.append(text(left - 6, y + 4, str(int(ymax * i / 4)), 8.5, MUTED, 400, "end"))
        p.append(line(left, bottom, right, bottom, LINE, 1.2))
        p.append(line(left, top, left, bottom, LINE, 1.2))

        def sx(t):
            return left + t * (right - left)

        def sy(v):
            return bottom - v / ymax * (bottom - top)

        for i, lab in enumerate(["1", "10", "100", "1k", "10k"]):
            x = left + i * (right - left) / 4
            p.append(text(x, bottom + 15, lab, 8, MUTED, 400, "middle"))
        p.append(text((left + right) / 2, bottom + 32, "采样数 k（log）", 9, MUTED, 400, "middle"))
        return sx, sy

    # Left panel: high coverage
    sx, sy = panel(48, 110, 300, 210, "高覆盖率任务", 100, None)
    # MATH 82.9 at 100 (log10=2) -> 98.44 at 10k (log10=4)
    math_curve = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        if logk >= 2:
            v = 82.9 + 15.54 * math.sqrt((logk - 2) / 2)
        else:
            v = 82.9 - 16 * (2 - logk)
        math_curve.append((sx(t), sy(v)))
    p.append(polyline(math_curve, GREEN[0], 2.8))
    p.append(text(sx(0.30), sy(93), "MATH：82.9 → 98.44", 9.5, GREEN[3], 700))
    p.append(dot(sx(0.5), sy(82.9), 4, GREEN[0]))
    p.append(dot(sx(1.0), sy(98.44), 4, GREEN[0]))

    # SWE 15.9 at 1 -> 56 at 250 (log10 250=2.4); saturating
    swe_curve = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        v = 15.9 + 40.7 * (1 - math.exp(-(logk / 1.0) ** 1.6))
        swe_curve.append((sx(t), sy(v)))
    p.append(polyline(swe_curve, BLUE[0], 2.8, dashed=True))
    p.append(text(sx(0.28), sy(46), "SWE-bench：15.9 → 56", 9.5, BLUE[3], 700))
    p.append(dot(sx(0), sy(15.9), 4, BLUE[0]))
    p.append(dot(sx(2.4 / 4), sy(56), 4, BLUE[0]))

    # Right panel: low coverage
    sx2, sy2 = panel(398, 110, 300, 210, "低起点任务的相对增益", 100, None)
    # Pythia-160M MATH: 0.27 -> 57
    py_curve = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        v = 57 * (1 - math.exp(-(logk / 1.9) ** 1.4))
        py_curve.append((sx2(t), sy2(v)))
    p.append(polyline(py_curve, PURPLE[0], 2.8))
    p.append(text(sx2(0.30), sy2(50), "MATH Pythia-160M：0.27 → 57", 9.5, PURPLE[3], 700))
    p.append(dot(sx2(0), sy2(0.27), 4, PURPLE[0]))
    p.append(dot(sx2(1.0), sy2(57), 4, PURPLE[0]))

    # Gemma-2B CodeContests: 0.02 -> 7.1
    gm_curve = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        v = 7.1 * (1 - math.exp(-(logk / 2.3) ** 1.1))
        gm_curve.append((sx2(t), sy2(v)))
    p.append(polyline(gm_curve, ORANGE[0], 2.8, dashed=True))
    p.append(text(sx2(0.30), sy2(13), "CodeContests Gemma-2B：0.02 → 7.1", 9.5, ORANGE[3], 700))
    p.append(dot(sx2(0), sy2(0.02), 4, ORANGE[0]))
    p.append(dot(sx2(1.0), sy2(7.1), 4, ORANGE[0]))

    # Gain cards
    p.append(text(375, 382, "同一个数字，两种读法", 11.5, INK, 700, "middle"))
    cards = [
        (48, 398, 204, "300 倍", "0.02% → 7.1%", "相对增益很大，绝对水平仍低", ORANGE),
        (272, 398, 204, "211 倍", "0.27% → 57%", "相对增益大，绝对水平中等", PURPLE),
        (496, 398, 206, "15.9 → 56", "SWE-bench Lite", "有单元测试，覆盖率≈成功率", TEAL),
    ]
    for x, y, ww, big, mid, note, color in cards:
        p.append(rect(x, y, ww, 88, color[1], color[2], rx=9))
        p.append(text(x + ww / 2, y + 28, big, 17, color[0], 700, "middle"))
        p.append(text(x + ww / 2, y + 50, mid, 10, BODY, 600, "middle"))
        p.append(text(x + ww / 2, y + 70, note, 9, MUTED, 400, "middle"))

    p.append(rect(48, 506, 654, 54, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 528, "例外：Pythia 在 CodeContests 上采样 10,000 次覆盖率仍为 0", 10.5, RED[3], 700, "middle"))
    p.append(text(375, 548, "重复采样只能在模型“偶尔能采到正确答案”的分布上工作", 10, BODY, 500, "middle"))

    p.append(footer("来源：论文 §2、Figure 2–3；曲线形状为定性示意，端点数字来自论文正文。", 620))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 620
    p = [header(
        w, h,
        "指数化幂律与同族 S 曲线：能描述，但不是普适定律",
        "log(c) ≈ a·k^b；同家族曲线形状相似，只差水平偏移",
    )]

    # Left: log coverage vs k
    left, right, top, bottom = 62, 360, 138, 388
    p.append(text((left + right) / 2, 118, "log 覆盖率随采样数增长", 11, INK, 700, "middle"))
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text((left + right) / 2, bottom + 30, "采样数 k（log）", 9.5, MUTED, 400, "middle"))

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v * (bottom - top)

    for i, lab in enumerate(["1", "10", "100", "1k", "10k"]):
        x = left + i * (right - left) / 4
        p.append(text(x, bottom + 14, lab, 8, MUTED, 400, "middle"))

    def fit(a, b, color, dashed=False):
        pts = []
        for i in range(41):
            t = i / 40
            k = 10 ** (t * 4)
            v = min(0.94, a * (k ** b) / 7.0)
            pts.append((sx(t), sy(v)))
        return polyline(pts, color, 2.6, dashed=dashed)

    # normalized illustrative curves
    p.append(fit(0.10, 0.45, BLUE[0]))
    p.append(fit(0.07, 0.42, GREEN[0]))
    p.append(fit(0.04, 0.40, ORANGE[0], dashed=True))
    p.append(text(sx(0.58), sy(0.82), "拟合好", 9.5, BLUE[3], 700))
    p.append(text(sx(0.60), sy(0.58), "拟合好", 9.5, GREEN[3], 700))
    p.append(text(sx(0.62), sy(0.30), "MiniF2F 偏离", 9.5, ORANGE[3], 700))

    # Eq card
    p.append(rect(392, 130, 310, 108, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(408, 156, "指数化幂律", 11, BLUE[3], 700))
    p.append(text(408, 184, "log(c) ≈ a · k^b", 14, BLUE[0], 700))
    p.append(text(408, 208, "c ≈ exp(a · k^b)", 14, BLUE[0], 700))
    p.append(text(408, 226, "a、b 每条曲线单独拟合", 9, MUTED, 400))

    # Right: shifted S curves
    p.append(text(547, 258, "同族模型：平移后曲线重合", 11, INK, 700, "middle"))
    left2, right2, top2, bottom2 = 410, 700, 274, 388
    p.append(rect(left2, top2, right2 - left2, bottom2 - top2, "#fbfdff", "#e2e8f0", rx=6))
    p.append(line(left2, bottom2, right2, bottom2, LINE, 1.2))
    p.append(line(left2, top2, left2, bottom2, LINE, 1.2))

    def sx2(t):
        return left2 + t * (right2 - left2)

    def sy2(v):
        return bottom2 - v / 100 * (bottom2 - top2)

    def s_curve(shift, color, width=2.4):
        pts = []
        for i in range(41):
            t = i / 40
            v = 100 / (1 + math.exp(-6.5 * (t - shift)))
            pts.append((sx2(t), sy2(v)))
        return polyline(pts, color, width)

    p.append(s_curve(0.44, GRAY[0], 2.0))
    p.append(s_curve(0.52, BLUE[0]))
    p.append(s_curve(0.60, TEAL[0]))
    # shift arrows
    p.append(line(sx2(0.60), sy2(88), sx2(0.52), sy2(88), RED[0], 1.6, marker="arrow-red"))
    p.append(text(sx2(0.34), sy2(80), "左移 log(pass@k⁻¹(c*))", 9, RED[3], 600))
    p.append(text(sx2(0.20), sy2(96), "同斜率", 9.5, MUTED, 600))
    p.append(text(sx2(0.20), sy2(88), "不同水平偏移", 9.5, MUTED, 600))

    # Bottom caveats
    p.append(rect(48, 424, 654, 96, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 450, "三个使用边界", 11.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 474, "① a、b 不是通用常数；换模型/任务要重拟合", 10, BODY, 500, "middle"))
    p.append(text(375, 496, "② 拟合范围 1–10,000，外推未验证", 10, BODY, 500, "middle"))
    p.append(text(375, 518, "③ MiniF2F-MATH 明显偏离；“提示存在”不等于“证明存在”", 10, BODY, 500, "middle"))

    p.append(rect(48, 540, 654, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 566, "拟合方法：0–10,000 对数均匀取 40 点，SciPy curve_fit", 10, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §3、Figure 5–6、附录 C；曲线为示意，不代表具体拟合参数。", 606))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 650
    p = [header(
        w, h,
        "等 FLOPs 与等美元：最优模型大小取决于任务",
        "小模型 + 多采样不是万能公式；CodeContests 上大模型反而更划算",
    )]

    # Left: equal FLOPs
    p.append(text(188, 110, "固定总推理 FLOPs：8B 与 70B 谁覆盖率更高", 10.5, INK, 700, "middle"))
    tasks = [
        ("MiniF2F", 82, 64, "8B"),
        ("GSM8K", 88, 70, "8B"),
        ("MATH", 80, 62, "8B"),
        ("CodeContests", 46, 70, "70B"),
    ]
    bx, by = 78, 136
    p.append(line(bx, by + 170, bx + 220, by + 170, LINE, 1.2))
    for i, (name, v8, v70, winner) in enumerate(tasks):
        gx = bx + i * 55
        p.append(rect(gx, by + 170 - v8 * 1.6, 18, v8 * 1.6, BLUE[2], BLUE[0], rx=3))
        p.append(rect(gx + 22, by + 170 - v70 * 1.6, 18, v70 * 1.6, PURPLE[2], PURPLE[0], rx=3))
        p.append(text(gx + 20, by + 186, name, 8.5, MUTED, 400, "middle"))
        color = GREEN if winner == "8B" else ORANGE
        p.append(text(gx + 20, by + 202, winner, 9, color[3], 700, "middle"))
    # legend
    p.append(rect(78, 352, 10, 10, BLUE[2], BLUE[0], rx=2))
    p.append(text(94, 361, "8B-Instruct", 9, MUTED, 400))
    p.append(rect(170, 352, 10, 10, PURPLE[2], PURPLE[0], rx=2))
    p.append(text(186, 361, "70B-Instruct", 9, MUTED, 400))
    p.append(text(188, 384, "4 个任务中，8B 赢 3 个；CodeContests 70B 赢", 9.5, BODY, 600, "middle"))

    # Right: API costs
    p.append(text(548, 110, "SWE-bench Lite：总成本与解决率", 10.5, INK, 700, "middle"))
    rows = [
        ("DeepSeek 5 次", 10.8, 29.62, GREEN),
        ("GPT-4o 1 次", 39, 24.00, BLUE),
        ("Claude 3.5 1 次", 51, 26.70, ORANGE),
    ]
    max_cost = 51
    x0, y0 = 410, 132
    for i, (label, cost, solve, color) in enumerate(rows):
        y = y0 + i * 80
        bw = max(70, 210 * cost / max_cost)
        p.append(text(x0, y + 14, label, 9.5, color[3], 700))
        p.append(rect(x0, y + 20, bw, 18, color[2], color[0], rx=4))
        p.append(text(x0, y + 54, f"解决率 {solve}%  ·  总成本 ${cost}", 9.5, color[3], 600))

    p.append(text(548, 376, "DeepSeek 单次比 GPT-4o 便宜约 18 倍", 9.5, BODY, 600, "middle"))
    p.append(text(548, 394, "5 次总成本仍只有 GPT-4o 的约 1/3.6", 9.5, BODY, 600, "middle"))

    # Bottom: caveats
    p.append(rect(48, 416, 654, 92, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 442, "但 56% 不是 $10.8 买来的", 11.5, BLUE[3], 700, "middle"))
    p.append(text(375, 466, "56% 需要 250 条完整 Agent 轨迹/题；表里的 5 次只到 29.62%", 10, BODY, 500, "middle"))
    p.append(text(375, 488, "FLOPs 口径不含验证器；单元测试、奖励模型、PRM 都要算钱", 10, BODY, 500, "middle"))

    p.append(rect(48, 524, 654, 58, "#f0fdfa", "#99f6e4", rx=8))
    p.append(text(375, 546, "系统视角：重复采样是吞吐型负载", 10.5, TEAL[3], 700, "middle"))
    p.append(text(375, 566, "大 batch、prefix sharing、专用 attention 可降低成本；聊天 API 的延迟假设不适用", 9.5, BODY, 500, "middle"))

    p.append(footer("来源：论文 §2.3、§5、Table 1、Figure 4；柱高为示意，数字来自论文。", 620))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 650
    p = [header(
        w, h,
        "精确率瓶颈：覆盖率继续涨，选择器停在 100 个样本",
        "MATH 上 Llama-3-8B-Instruct：覆盖率 82.9 → 98.44，成功率 40.50 → 41.41",
    )]

    # Chart
    left, right, top, bottom = 70, 420, 138, 388
    p.append(rect(left, top, right - left, bottom - top, "#fbfdff", "#e2e8f0", rx=6))
    for i in range(5):
        y = bottom - i * (bottom - top) / 4
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 6, y + 4, str(i * 25), 8.5, MUTED, 400, "end"))
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text(left + 6, top - 10, "覆盖率 / 准确率 %", 9, MUTED, 400, "start"))

    def sx(t):
        return left + t * (right - left)

    def sy(v):
        return bottom - v / 100 * (bottom - top)

    for i, lab in enumerate(["1", "10", "100", "1k", "10k"]):
        x = left + i * (right - left) / 4
        p.append(text(x, bottom + 14, lab, 8, MUTED, 400, "middle"))
    p.append(text((left + right) / 2, bottom + 32, "采样数 k（log）", 9, MUTED, 400, "middle"))

    # coverage curve: 82.9 at 100 (t=0.5) -> 98.44 at 10k
    cov = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        v = 98.44 - 15.54 * math.exp(-((logk - 2) / 1.6) ** 2) if logk >= 2 else 82.9 * (0.25 + 0.75 * logk / 2)
        cov.append((sx(t), sy(v)))
    p.append(polyline(cov, GREEN[0], 3))
    p.append(text(sx(0.55), sy(93), "覆盖率（oracle）", 9.5, GREEN[3], 700))

    # selector curve plateau ~41
    sel = []
    for i in range(41):
        t = i / 40
        logk = t * 4
        v = 41.41 - 0.91 * math.exp(-((logk - 2) / 1.2) ** 2) if logk >= 2 else 40.5
        sel.append((sx(t), sy(v)))
    p.append(polyline(sel, RED[0], 2.8))
    p.append(text(sx(0.55), sy(47), "多数投票 / 奖励模型", 9.5, RED[3], 700))

    # gap shading
    for i in range(0, 40, 2):
        x1, y1 = cov[i]
        x2, y2 = sel[i]
        p.append(line(x1, y1, x2, y2, "#fca5a5", 0.6, dashed=True))
    p.append(text(sx(0.70), sy(70), "缺口", 11, RED[3], 700))
    p.append(text(sx(0.70), sy(64), "约 57 个百分点", 9, MUTED, 500))

    # markers
    p.append(dot(sx(0.5), sy(82.9), 4, GREEN[0]))
    p.append(dot(sx(1.0), sy(98.44), 4, GREEN[0]))
    p.append(dot(sx(0.5), sy(40.5), 4, RED[0]))
    p.append(dot(sx(1.0), sy(41.41), 4, RED[0]))

    # Right: three methods
    p.append(text(585, 116, "三种常见选择方法", 11, INK, 700, "middle"))
    methods = [
        ("多数投票", "选众数；稀有正确答案不是众数", RED),
        ("奖励模型 + Best-of-N", "偏好模型不等于验证器", ORANGE),
        ("奖励模型 + 多数投票", "加权投票仍然会饱和", PURPLE),
    ]
    y = 136
    for name, note, color in methods:
        p.append(rect(444, y, 282, 74, color[1], color[2], rx=8))
        p.append(text(458, y + 22, name, 10.5, color[3], 700))
        p.append(text(458, y + 40, note, 9, BODY, 500))
        p.append(tag(458, y + 46, "约 100 样本后停滞", color, 126))
        y += 82

    p.append(rect(444, 386, 282, 48, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(585, 406, "奖励模型：ArmoRM-Llama3-8B-v0.1", 9, MUTED, 500, "middle"))
    p.append(text(585, 424, "RewardBench 推理部分得分很高", 9, MUTED, 500, "middle"))

    # Bottom
    p.append(rect(48, 438, 654, 78, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(375, 464, "覆盖率是上限，不是成绩", 12, RED[3], 700, "middle"))
    p.append(text(375, 488, "10,000 个样本里有 98.44% 的题至少一个正确，但选择器只选出 41.41%", 10, BODY, 500, "middle"))
    p.append(text(375, 508, "样本越多，稀有正确答案越多，但众数和奖励模型分数并不会自动跟着变", 10, BODY, 500, "middle"))

    p.append(rect(48, 530, 654, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 558, "误差棒：每个 k 随机抽 100 个子集，报告均值与一个标准差", 9.5, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4.1、Figure 7、附录 D；曲线为定性示意，端点数字来自正文。", 620))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 650
    p = [header(
        w, h,
        "验证器也不完美：flaky tests、假阴性与 105 条 CoT 人评",
        "自动验证器降低精确率难度，但没有消除它；正确样本里确实有信号",
    )]

    # Left card: SWE flaky
    p.append(rect(40, 100, 320, 214, TEAL[1], TEAL[2], rx=10))
    p.append(text(56, 126, "SWE-bench Lite：flaky tests", 12, TEAL[3], 700))
    p.append(text(56, 154, "34 / 300 题 = 11.3%", 18, TEAL[0], 700))
    p.append(text(56, 180, "测试套件不稳定：同一候选解时过时不过", 9.5, BODY, 500))
    p.append(text(56, 202, "30 / 34 题：连数据集标准解也不稳定", 9.5, BODY, 500))
    p.append(text(56, 230, "例：Python set 无序；标准解显式排序，", 9, MUTED, 400))
    p.append(text(56, 248, "模型解不排序，靠“运气”过测试", 9, MUTED, 400))
    p.append(rect(56, 262, 288, 38, "#ffffff", TEAL[2], rx=6))
    p.append(text(200, 286, "处理：flaky 题跑 11 次，多数投票", 9.5, TEAL[3], 600, "middle"))

    # Right card: CodeContests false negatives
    p.append(rect(390, 100, 320, 214, BLUE[1], BLUE[2], rx=10))
    p.append(text(406, 126, "CodeContests：假阴性", 12, BLUE[3], 700))
    p.append(text(406, 154, "35 / 122 题 = 28.7%", 18, BLUE[0], 700))
    p.append(text(406, 180, "官方正确解也会挂测试", 9.5, BODY, 500))
    p.append(text(406, 202, "多正确输出：测试只接受其中一种", 9.5, BODY, 500))
    p.append(text(406, 230, "变异测试输入违反题目约束", 9, MUTED, 400))
    p.append(text(406, 248, "（如正整数变异出 0）", 9, MUTED, 400))
    p.append(rect(406, 262, 288, 38, "#ffffff", BLUE[2], rx=6))
    p.append(text(550, 286, "后果：重复采样带“rolling the dice”成分", 9.5, BLUE[3], 600, "middle"))

    # Middle: human eval
    p.append(text(375, 348, "那正确样本是不是“瞎猜对了”？105 条 GSM8K 思维链人评", 11.5, INK, 700, "middle"))
    p.append(rect(48, 362, 654, 104, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(375, 388, "105 条里 96 条推理正确（>90%）", 18, GREEN[0], 700, "middle"))
    p.append(text(375, 412, "即使 pass@1 只有 0–10% 的难题，正确样本的推理大多也合理", 10, BODY, 500, "middle"))
    p.append(text(375, 434, "正确样本里有信号；问题在于当前选择器抓不住", 10, GREEN[3], 600, "middle"))
    p.append(text(375, 454, "另有 1 条 GSM8K 题（索引 1042）的 ground truth 本身是错的", 9, MUTED, 400, "middle"))

    # Spectrum bottom
    p.append(text(375, 496, "精确率的谱：越靠左越可靠，越靠右越容易饱和", 10.5, INK, 700, "middle"))
    p.append(line(60, 520, 690, 520, GRAY[0], 2, marker="arrow-gray"))
    labels = [
        (60, "证明检查器", GREEN),
        (205, "单元测试", TEAL),
        (350, "测试用例", BLUE),
        (495, "oracle 答案", ORANGE),
        (640, "多数投票/RM", RED),
    ]
    for x, lab, color in labels:
        p.append(dot(x, 520, 5, color[0]))
        p.append(text(x, 542, lab, 8.5, color[3], 600, "middle"))

    p.append(rect(48, 560, 654, 42, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 586, "验证器质量同时影响覆盖率的测量和成功率的上限", 10.5, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §4.1–4.2、Table 2、附录 B；谱系为定性概括。", 626))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 650
    p = [header(
        w, h,
        "工程决策流：先问有没有可靠验证器，再决定采样策略",
        "把覆盖率、精确率、成本三本账压成一张可执行的流程图",
    )]

    # start
    p.append(rect(255, 96, 240, 44, INK, None, rx=22))
    p.append(text(375, 123, "一道题 + 推理预算", 11.5, WHITE, 700, "middle"))
    p.append(arrow(375, 140, 375, 170, GRAY[0], 1.8))

    # decision
    p.append(rect(225, 170, 300, 52, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(375, 192, "有可靠、可扩展的自动验证器？", 11, INK, 700, "middle"))
    p.append(text(375, 210, "单元测试 / 证明检查器 / 规则", 9.5, MUTED, 400, "middle"))

    # branches
    p.append(arrow(300, 222, 175, 264, GREEN[0], 1.8))
    p.append(text(205, 246, "有", 11, GREEN[3], 700))
    p.append(arrow(450, 222, 575, 264, ORANGE[0], 1.8))
    p.append(text(548, 246, "没有", 11, ORANGE[3], 700))

    # left branch
    p.append(rect(58, 264, 240, 92, GREEN[1], GREEN[2], rx=9))
    p.append(text(178, 288, "重复采样 + 健壮验证", 11, GREEN[3], 700, "middle"))
    p.append(text(178, 310, "先测 pass@k；审计 flaky / 假阴性", 9, BODY, 500, "middle"))
    p.append(text(178, 330, "例：代码 Agent、Lean 证明", 9, MUTED, 400, "middle"))

    # right branch
    p.append(rect(452, 264, 240, 92, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(572, 288, "先测覆盖率上限", 11, ORANGE[3], 700, "middle"))
    p.append(text(572, 310, "没有正确样本，验证器再强也没用", 9, BODY, 500, "middle"))
    p.append(text(572, 330, "同时投资验证器 / 保持小 k", 9, MUTED, 400, "middle"))

    # merge
    p.append(arrow(178, 356, 330, 396, GREEN[0], 1.4))
    p.append(arrow(572, 356, 420, 396, ORANGE[0], 1.4))
    p.append(rect(230, 396, 290, 50, BLUE[1], BLUE[2], rx=9))
    p.append(text(375, 418, "等 FLOPs / 等美元比较", 11, BLUE[3], 700, "middle"))
    p.append(text(375, 436, "模型大小 × 采样次数 × 验证器成本", 9, MUTED, 400, "middle"))

    p.append(arrow(375, 446, 375, 474, GRAY[0], 1.8))
    p.append(rect(210, 474, 330, 50, TEAL[1], TEAL[2], rx=9))
    p.append(text(375, 496, "上线后监控 precision gap", 11, TEAL[3], 700, "middle"))
    p.append(text(375, 514, "覆盖率涨、成功率不涨 = 选择器瓶颈", 9, MUTED, 400, "middle"))

    # bottom rules
    rules = [
        ("覆盖率", "先测上限"),
        ("精确率", "独立投资"),
        ("验证器", "审计噪声"),
        ("成本", "分任务算"),
        ("外推", "不要过头"),
    ]
    x = 46
    for a, b in rules:
        p.append(rect(x, 566, 124, 44, "#eff6ff", "#bfdbfe", rx=8))
        p.append(text(x + 62, 584, a, 8.5, MUTED, 400, "middle"))
        p.append(text(x + 62, 601, b, 10.5, BLUE[3], 700, "middle"))
        x += 130

    p.append(footer("来源：论文 §2–§5 的工程化总结；流程是建议顺序，不是论文原文图。", 638))
    return "".join(p)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-pipeline": fig01,
        "fig02-coverage-precision": fig02,
        "fig03-tasks-verifiers": fig03,
        "fig04-coverage-results": fig04,
        "fig05-scaling-law": fig05,
        "fig06-cost": fig06,
        "fig07-precision-gap": fig07,
        "fig08-verifier-imperfections": fig08,
        "fig09-checklist": fig09,
    }
    for name, fn in figs.items():
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
