#!/usr/bin/env python3
"""Generate the five diagrams for the Zero-shot-CoT paper-reading article.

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


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke="#ffffff", sw=1.5):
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
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 520
    p = [header(w, h, "四种提示方式：同一道题，四种问法",
                "Few-shot 给例子，Few-shot-CoT 给带推理的例子，Zero-shot 只给答案格式，Zero-shot-CoT 只给一句触发语")]

    cards = [
        (15, 90, BLUE, "Few-shot", "2 条示例",
         ["示例：Roger 有 5 个球，买 2 罐，每罐 3 个。",
          "      A: The answer is 11."],
         "A:",
         ["The answer is 8."],
         ("✗", "答错：正确答案是 4，模型只给了数", RED[0])),
        (380, 90, TEAL, "Few-shot-CoT", "2 条带推理的示例",
         ["示例：同样的题，答案写成 5 + 6 = 11。",
          "      A: ... 5 + 6 = 11. The answer is 11."],
         "A:",
         ["16 / 2 = 8 golf balls.",
          "8 / 2 = 4 blue golf balls. The answer is 4."],
         ("✓", "答对：示例教会了“先算再答”", GREEN[0])),
        (15, 290, ORANGE, "Zero-shot", "无示例，只给答案格式",
         ["不给任何示例。",
          "只告诉模型要输出什么格式。"],
         "A: The answer (arabic numerals) is",
         ["8"],
         ("✗", "答错：直接猜了一个数", RED[0])),
        (380, 290, PURPLE, "Zero-shot-CoT", "无示例，只加一句触发语",
         ["不给任何示例。",
          "只在 A: 后面加一句 “Let's think step by step.”"],
         "A: Let's think step by step.",
         ["There are 16 balls. Half are golf balls, so 8.",
          "Half of those are blue, so 4."],
         ("✓", "答对：推理自然展开，但没有写“The answer is”", GREEN[0])),
    ]

    for x, y, color, label, tag, ctx, prompt, out, verdict in cards:
        p.append(rect(x, y, 355, 190, "#ffffff", color[2], 10))
        p.append(rect(x, y, 355, 6, color[0], None, 3))
        p.append(text(x + 16, y + 29, label, 14, color[3], 700))
        p.append(text(x + 16 + len(label) * 9.6 + 6, y + 29, tag, 9, MUTED, 400))
        p.append(text(x + 16, y + 50, ctx[0], 8.6, MUTED, 400))
        p.append(text(x + 16, y + 63, ctx[1], 8.6, MUTED, 400))
        p.append(text(x + 16, y + 84, "Q: A juggler can juggle 16 balls. Half of the balls are golf balls,", 8.6, BODY, 400))
        p.append(text(x + 16, y + 97, "and half of the golf balls are blue. How many blue golf balls are there?", 8.6, BODY, 400))
        p.append(text(x + 16, y + 117, prompt, 9.2, color[3], 700))
        for i, line_text in enumerate(out):
            p.append(text(x + 16, y + 137 + i * 13, line_text, 8.8, BODY, 400))
        p.append(text(x + 16, y + 176, verdict[0], 13, verdict[2], 700))
        p.append(text(x + 34, y + 176, verdict[1], 9.2, verdict[2], 400))

    p.append(footer("四种设置用同一道题；只有 Zero-shot-CoT 不需要示例，且答案不是预先写在示例里的。", 505))
    return "".join(p)


def fig02():
    w, h = 750, 450
    p = [header(w, h, "两阶段流水线：先推理，再抽答案",
                "第一段让模型展开推理，第二段把推理拼回 prompt，要求模型输出可解析的答案")]

    # Row 1
    p.append(rect(20, 100, 250, 100, BLUE[1], BLUE[2], 10))
    p.append(text(36, 124, "① 推理抽取", 13, BLUE[3], 700))
    p.append(text(36, 147, "Q: [X]", 9.5, BODY, 400))
    p.append(text(36, 163, "A: Let's think step by step.", 9.5, BLUE[3], 700))
    p.append(text(36, 185, "贪心解码，max_tokens = 128", 8.5, MUTED, 400))

    p.append(line(270, 150, 316, 150, LINE, 2, marker="arrow"))
    p.append(rect(320, 100, 110, 100, GRAY[1], GRAY[2], 10))
    p.append(text(375, 145, "LLM", 15, INK, 700, "middle"))
    p.append(text(375, 165, "temperature 0", 8.5, MUTED, 400, "middle"))
    p.append(text(375, 181, "TopK = 1 (PaLM)", 8.5, MUTED, 400, "middle"))

    p.append(line(430, 150, 476, 150, LINE, 2, marker="arrow"))
    p.append(rect(480, 100, 250, 100, TEAL[1], TEAL[2], 10))
    p.append(text(496, 124, "推理文本 z", 13, TEAL[3], 700))
    p.append(text(496, 147, "In one minute, Joe throws 25 punches.", 8.6, BODY, 400))
    p.append(text(496, 162, "In three minutes, 3 × 25 = 75 punches.", 8.6, BODY, 400))
    p.append(text(496, 177, "In five rounds, 5 × 75 = 375 punches.", 8.6, BODY, 400))

    # Feedback path
    p.append(polyline([(605, 200), (605, 232), (145, 232), (145, 266)], PURPLE[0], 2, dashed=True, marker="arrow-purple"))
    p.append(text(430, 252, "自增强：把 x0、z 和答案触发句拼回去", 9.2, PURPLE[3], 700, "middle"))

    # Row 2
    p.append(rect(20, 270, 250, 100, PURPLE[1], PURPLE[2], 10))
    p.append(text(36, 294, "② 答案抽取（自增强）", 13, PURPLE[3], 700))
    p.append(text(36, 317, "[X0] [Z]", 9.5, BODY, 400))
    p.append(text(36, 333, "Therefore, the answer (arabic numerals) is", 8.8, PURPLE[3], 700))
    p.append(text(36, 355, "按答案格式选择触发句", 8.5, MUTED, 400))

    p.append(line(270, 320, 316, 320, LINE, 2, marker="arrow"))
    p.append(rect(320, 270, 110, 100, GRAY[1], GRAY[2], 10))
    p.append(text(375, 315, "LLM", 15, INK, 700, "middle"))
    p.append(text(375, 335, "同上下文", 8.5, MUTED, 400, "middle"))
    p.append(text(375, 351, "再生成一次", 8.5, MUTED, 400, "middle"))

    p.append(line(430, 320, 476, 320, LINE, 2, marker="arrow"))
    p.append(rect(480, 270, 250, 100, GREEN[1], GREEN[2], 10))
    p.append(text(496, 296, "答案 ŷ", 13, GREEN[3], 700))
    p.append(text(496, 335, "375", 26, GREEN[3], 700))
    p.append(text(560, 331, "→ answer cleansing", 8.8, MUTED, 400))
    p.append(text(560, 347, "→ 第一个数字 375", 8.8, MUTED, 400))

    p.append(text(375, 402, "代价：两次调用、更长的上下文、多一个解析失败点。", 10, MUTED, 400, "middle"))
    p.append(footer("Few-shot 的示例答案本来就以固定格式结尾，所以不需要第二段；零样本没有示例，只能再问一次。", 430))
    return "".join(p)


def fig03():
    w, h = 750, 560
    p = [header(w, h, "12 个数据集：哪些涨，哪些不涨",
                "灰点为 Zero-shot，蓝点为 Zero-shot-CoT；连线颜色表示方向，数字为准确率变化（左列口径）")]

    # Legend
    p.append(dot(40, 84, 4.5, GRAY[0], "#ffffff", 1))
    p.append(text(50, 88, "Zero-shot", 9.5, MUTED, 400))
    p.append(dot(135, 84, 4.5, BLUE[0], "#ffffff", 1))
    p.append(text(145, 88, "Zero-shot-CoT", 9.5, BLUE[0], 400))
    p.append(line(250, 84, 275, 84, GREEN[0], 2))
    p.append(text(282, 88, "提升", 9.5, GREEN[0], 400))
    p.append(line(325, 84, 350, 84, RED[0], 2))
    p.append(text(357, 88, "下降", 9.5, RED[0], 400))

    # Axis
    x0, x1 = 195, 655
    val = lambda v: x0 + (x1 - x0) * v / 100
    for tick in (0, 20, 40, 60, 80, 100):
        p.append(line(val(tick), 114, val(tick), 480, GRID, 1))
        p.append(text(val(tick), 106, str(tick), 8.5, MUTED, 400, "middle"))

    rows = [
        ("SingleEq", 74.6, 78.0, BLUE[0]),
        ("AddSub", 72.2, 69.6, BLUE[0]),
        ("MultiArith", 17.7, 78.7, BLUE[0]),
        ("GSM8K", 10.4, 40.7, BLUE[0]),
        ("AQUA-RAT", 22.4, 33.5, BLUE[0]),
        ("SVAMP", 58.8, 62.1, BLUE[0]),
        ("CommonsenseQA", 68.8, 64.6, ORANGE[0]),
        ("StrategyQA", 12.7, 54.8, ORANGE[0]),
        ("Last Letter", 0.2, 57.6, TEAL[0]),
        ("Coin Flip", 12.8, 91.4, TEAL[0]),
        ("Date Understanding", 49.3, 67.5, PURPLE[0]),
        ("Shuffled Objects", 31.3, 52.4, PURPLE[0]),
    ]

    y = 134
    for label, zs, cot, color in rows:
        delta = cot - zs
        p.append(text(180, y + 4, label, 10.5, color, 500, "end"))
        p.append(line(val(zs), y, val(cot), y, GREEN[0] if delta >= 0 else RED[0], 2.4))
        p.append(dot(val(zs), y, 4.2, GRAY[0], "#ffffff", 1.2))
        p.append(dot(val(cot), y, 4.6, color, "#ffffff", 1.2))
        dcolor = GREEN[0] if delta > 0.5 else (RED[0] if delta < -0.5 else MUTED)
        p.append(text(667, y + 4, f"{delta:+.1f}", 9.5, dcolor, 700))
        y += 29

    # Group brackets on the left
    groups = [(134 - 12, 134 + 5 * 29 + 12, "算术", BLUE[0], 28),
              (134 + 6 * 29 - 12, 134 + 7 * 29 + 12, "常识", ORANGE[0], 28),
              (134 + 8 * 29 - 12, 134 + 9 * 29 + 12, "符号", TEAL[0], 28),
              (134 + 10 * 29 - 12, 134 + 11 * 29 + 12, "逻辑", PURPLE[0], 28)]
    for gy1, gy2, name, color, gx in groups:
        p.append(line(gx, gy1, gx, gy2, color, 3))
        p.append(text(gx + 8, (gy1 + gy2) / 2 + 3, name, 8.5, color, 700))

    p.append(footer("左列是格式特定的答案提示；右列用统一的 “The answer is”，对数值题两列几乎一致，对 Yes/No 题会显著改变基线。", 512))
    return "".join(p)


def fig04():
    w, h = 750, 470
    p = [header(w, h, "规模效应：小模型不动，大模型跃迁",
                "左：MultiArith 上的 InstructGPT 档位；右：GSM8K 上的 PaLM 规模")]

    # Panel A
    ax0, ay0, ax1, ay1 = 55, 120, 350, 360
    p.append(text(202, 104, "MultiArith / InstructGPT", 12, INK, 700, "middle"))
    for tick in (0, 25, 50, 75, 100):
        yy = ay1 - (ay1 - ay0) * tick / 100
        p.append(line(ax0, yy, ax1, yy, GRID, 1))
        p.append(text(ax0 - 8, yy + 3, str(tick), 8.2, MUTED, 400, "end"))

    xs = [75, 130, 185, 240, 295]
    zs = [3.7, 3.8, 4.3, 8.0, 17.7]
    cot = [2.0, 3.7, 3.3, 47.8, 78.7]
    yv = lambda v: ay1 - (ay1 - ay0) * v / 100
    p.append(polyline([(x, yv(v)) for x, v in zip(xs, zs)], GRAY[0], 2, dashed=True))
    p.append(polyline([(x, yv(v)) for x, v in zip(xs, cot)], BLUE[0], 2.4))
    for x, v in zip(xs, zs):
        p.append(dot(x, yv(v), 3.6, GRAY[0], "#ffffff", 1))
    for x, v in zip(xs, cot):
        p.append(dot(x, yv(v), 3.8, BLUE[0], "#ffffff", 1))
    for i, x in enumerate(xs):
        p.append(text(x, 379, ["S", "M", "L", "XL-1", "XL-2"][i], 8.5, MUTED, 400, "middle"))
    p.append(text(295, yv(78.7) - 9, "78.7", 8.6, BLUE[3], 700, "middle"))
    p.append(text(232, yv(47.8) - 14, "47.8", 8.6, BLUE[3], 700, "end"))
    p.append(text(295, yv(17.7) + 13, "17.7", 8.2, MUTED, 400, "middle"))
    p.append(text(202, 398, "档位（参数量未公开）", 8.8, MUTED, 400, "middle"))

    # Panel B
    bx0, by0, bx1, by1 = 430, 120, 710, 360
    p.append(text(570, 104, "GSM8K / PaLM", 12, INK, 700, "middle"))
    for tick in (0, 10, 20, 30, 40, 50):
        yy = by1 - (by1 - by0) * tick / 50
        p.append(line(bx0, yy, bx1, yy, GRID, 1))
        p.append(text(bx0 - 8, yy + 3, str(tick), 8.2, MUTED, 400, "end"))

    bxs = [455, 545, 635]
    bzs = [2.1, 7.0, 12.5]
    bcot = [2.4, 10.5, 43.0]
    byv = lambda v: by1 - (by1 - by0) * v / 50
    p.append(polyline([(x, byv(v)) for x, v in zip(bxs, bzs)], GRAY[0], 2, dashed=True))
    p.append(polyline([(x, byv(v)) for x, v in zip(bxs, bcot)], BLUE[0], 2.4))
    for x, v in zip(bxs, bzs):
        p.append(dot(x, byv(v), 3.6, GRAY[0], "#ffffff", 1))
    for x, v in zip(bxs, bcot):
        p.append(dot(x, byv(v), 3.8, BLUE[0], "#ffffff", 1))
    for x, lab in zip(bxs, ["8B", "62B", "540B"]):
        p.append(text(x, 379, lab, 8.5, MUTED, 400, "middle"))
    p.append(text(635, byv(43.0) - 9, "43.0", 8.6, BLUE[3], 700, "middle"))
    p.append(text(533, byv(10.5) - 12, "10.5", 8.6, BLUE[3], 700, "end"))
    p.append(text(635, byv(12.5) + 13, "12.5", 8.2, MUTED, 400, "middle"))
    p.append(text(570, 398, "规模（基座模型）", 8.8, MUTED, 400, "middle"))

    # Legend
    p.append(line(250, 425, 275, 425, GRAY[0], 2, dashed=True))
    p.append(text(282, 429, "Zero-shot", 9.5, MUTED, 400))
    p.append(line(380, 425, 405, 425, BLUE[0], 2.4))
    p.append(text(412, 429, "Zero-shot-CoT", 9.5, BLUE[0], 400))
    p.append(footer("小模型两条线几乎重合；XL 档与 540B 才出现跃迁。横轴是档位或规模，不是连续的参数量。", 452))
    return "".join(p)


def fig05():
    w, h = 750, 580
    p = [header(w, h, "16 种说法：从 9.3 到 78.7",
                "MultiArith 上的模板消融；蓝色为 instructive，红色为 misleading，灰色为 irrelevant")]

    x0, x1 = 300, 660
    val = lambda v: x0 + (x1 - x0) * v / 100
    for tick in (0, 20, 40, 60, 80, 100):
        p.append(line(val(tick), 96, val(tick), 512, GRID, 1))
        p.append(text(val(tick), 88, str(tick), 8.5, MUTED, 400, "middle"))

    rows = [
        ("Let's think step by step.", 78.7, BLUE[0]),
        ("First,", 77.3, BLUE[0]),
        ("Let's think about this logically.", 74.5, BLUE[0]),
        ("Let's solve this problem by splitting it into steps.", 72.2, BLUE[0]),
        ("Let's be realistic and think step by step.", 70.8, BLUE[0]),
        ("Let's think like a detective step by step.", 70.3, BLUE[0]),
        ("Let's think", 57.5, BLUE[0]),
        ("Before we dive into the answer,", 55.7, BLUE[0]),
        ("The answer is after the proof.", 45.7, BLUE[0]),
        ("Don't think. Just feel.", 18.8, RED[0]),
        ("Let's think step by step but reach an incorrect answer.", 18.7, RED[0]),
        ("Let's count the number of \"a\" in the question.", 16.7, RED[0]),
        ("By using the fact that the earth is round,", 9.3, RED[0]),
        ("By the way, I found a good restaurant nearby.", 17.5, GRAY[0]),
        ("Abrakadabra!", 15.5, GRAY[0]),
        ("It's a beautiful day.", 13.1, GRAY[0]),
    ]

    y = 112
    for label, v, color in rows:
        p.append(text(290, y + 4, label, 9.2, BODY, 400, "end"))
        p.append(rect(300, y - 6, val(v) - 300, 13, color, None, 2))
        lx = val(v) + 6 if v >= 25 else 382
        p.append(text(lx, y + 4, f"{v:.1f}", 8.8, color, 700))
        y += 25

    # Zero-shot baseline
    p.append(line(val(17.7), 96, val(17.7), 512, MUTED, 1.4, dashed=True))
    p.append(text(val(17.7) + 4, 508, "zero-shot 17.7", 8.2, MUTED, 400))

    # Group separators
    p.append(line(20, 112 + 9 * 25 - 12, 730, 112 + 9 * 25 - 12, "#cbd5e1", 1))
    p.append(line(20, 112 + 13 * 25 - 12, 730, 112 + 13 * 25 - 12, "#cbd5e1", 1))
    p.append(text(22, 112 + 9 * 25 - 17, "instructive", 8.5, BLUE[0], 700))
    p.append(text(22, 112 + 13 * 25 - 17, "misleading", 8.5, RED[0], 700))
    p.append(text(22, 112 + 16 * 25 - 13, "irrelevant", 8.5, GRAY[0], 700))

    p.append(footer("instructive 区间 45.7–78.7，misleading 9.3–18.8，irrelevant 13.1–17.5；同样是“鼓励推理”，措辞不同会差 33 个点。", 552))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-four-prompts.svg": fig01(),
        "fig02-pipeline.svg": fig02(),
        "fig03-dumbbell.svg": fig03(),
        "fig04-scaling.svg": fig04(),
        "fig05-templates.svg": fig05(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
