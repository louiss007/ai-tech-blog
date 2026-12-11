#!/usr/bin/env python3
"""Generate the five diagrams for the GPT-1 paper-reading article.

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
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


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


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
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


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "GPT-1 的两阶段训练", "先在无标注文本上做生成式预训练，再在标注任务上做判别式微调")]

    p.append(text(195, 105, "Stage 1：生成式预训练", 13, BLUE[3], 700, "middle"))
    p.append(text(555, 105, "Stage 2：判别式微调", 13, ORANGE[3], 700, "middle"))

    # left
    p.append(text(195, 128, "P(u_i | u_<i)", 11, MUTED, 400, "middle"))
    p.append(line(195, 170, 195, 136, BLUE[0], 2, marker="arrow-blue"))
    p.append(rect(95, 170, 200, 92, BLUE[1], BLUE[2], 10))
    p.append(text(195, 207, "Transformer decoder ×12", 12, BLUE[3], 700, "middle"))
    p.append(text(195, 229, "masked self-attention", 10, MUTED, 400, "middle"))
    p.append(line(195, 280, 195, 264, LINE, 2, marker="arrow"))
    p.append(pill(75, 282, 240, 26, "BooksCorpus（无标注）", BLUE))
    p.append(rect(55, 325, 280, 42, GRAY[1], GRAY[2], 8))
    p.append(text(195, 343, "目标：L1 = Σ log P(u_i | u_<i)", 11, BODY, 600, "middle"))
    p.append(text(195, 360, "只在无标注文本上学下一个 token", 10, MUTED, 400, "middle"))

    # right
    p.append(text(555, 128, "任务标签 y", 11, MUTED, 400, "middle"))
    p.append(line(555, 158, 555, 136, ORANGE[0], 2, marker="arrow-orange"))
    p.append(rect(455, 158, 200, 28, GRAY[1], GRAY[2], 8))
    p.append(text(555, 176, "Linear + softmax", 11, BODY, 600, "middle"))
    p.append(line(555, 212, 555, 190, LINE, 2, marker="arrow"))
    p.append(rect(455, 212, 200, 78, BLUE[1], BLUE[2], 10))
    p.append(text(555, 243, "预训练 Transformer", 12, BLUE[3], 700, "middle"))
    p.append(text(555, 264, "复制参数，继续训练", 10, MUTED, 400, "middle"))
    p.append(line(555, 318, 555, 294, LINE, 2, marker="arrow"))
    p.append(pill(435, 318, 240, 26, "标注任务数据（x, y）", ORANGE))
    p.append(rect(425, 360, 260, 42, GRAY[1], GRAY[2], 8))
    p.append(text(555, 378, "目标：L2 + λ·L1", 11, BODY, 600, "middle"))
    p.append(text(555, 395, "λ = 0.5；辅助 LM 目标帮助收敛", 10, MUTED, 400, "middle"))

    p.append(line(295, 235, 453, 235, BLUE[0], 2, dashed=True, marker="arrow-blue"))
    p.append(text(374, 225, "复制参数", 10, BLUE[3], 600, "middle"))

    p.append(footer("微调只新增分类头 W_y 和分隔符 embedding；主体架构不变", 422))
    return "".join(p)


def fig02_architecture():
    w, h = 750, 580
    p = [header(w, h, "GPT-1 的整体结构", "token/位置 embedding 相加 → 12 层 decoder block → linear + softmax")]
    cx = 250

    # input token sequence
    p.append(rect(118, 92, 264, 28, GRAY[1], GRAY[2], 14))
    p.append(text(cx, 111, "输入 token 序列（T 个）", 11, BODY, 600, "middle"))
    p.append(line(185, 120, 185, 140, LINE, 2, marker="arrow"))
    p.append(line(315, 120, 315, 140, LINE, 2, marker="arrow"))

    # embeddings
    p.append(rect(125, 142, 120, 32, BLUE[1], BLUE[2], 6))
    p.append(text(185, 162, "Token Embedding", 10, BLUE[3], 600, "middle"))
    p.append(rect(255, 142, 120, 32, TEAL[1], TEAL[2], 6))
    p.append(text(315, 162, "位置 Embedding", 10, TEAL[3], 600, "middle"))
    p.append(polyline("185,174 185,198 236,198", LINE, 2, marker="arrow"))
    p.append(polyline("315,174 315,198 264,198", LINE, 2, marker="arrow"))
    p.append(circle(cx, 198, 12, GRAY[1], GRAY[2]))
    p.append(text(cx, 203, "+", 13, INK, 700, "middle"))
    p.append(line(cx, 210, cx, 222, BLUE[0], 2, marker="arrow-blue"))

    # transformer block container (stacked look)
    p.append(rect(112, 230, 276, 186, "#f8fafc", GRAY[2], 10))
    p.append(rect(120, 224, 260, 186, "#f8fafc", BLUE[2], 10))
    p.append(text(cx, 245, "Transformer Block（×12）", 11.5, BLUE[3], 700, "middle"))
    p.append(rect(135, 254, 230, 28, BLUE[1], BLUE[2], 6))
    p.append(text(cx, 272, "Masked Multi-Head Self-Attention", 10, BLUE[3], 600, "middle"))
    p.append(rect(135, 290, 230, 20, GRAY[1], GRAY[2], 6))
    p.append(text(cx, 304, "Add & Norm", 10, BODY, 600, "middle"))
    p.append(rect(135, 318, 230, 28, ORANGE[1], ORANGE[2], 6))
    p.append(text(cx, 336, "Feed Forward（3072，GELU）", 10, ORANGE[3], 600, "middle"))
    p.append(rect(135, 354, 230, 20, GRAY[1], GRAY[2], 6))
    p.append(text(cx, 368, "Add & Norm", 10, BODY, 600, "middle"))

    # flow inside block
    p.append(line(cx, 282, cx, 290, LINE, 2))
    p.append(line(cx, 310, cx, 318, LINE, 2))
    p.append(line(cx, 346, cx, 354, LINE, 2))

    # residuals on the left
    p.append(polyline("135,262 103,262 103,300 135,300", GRAY[0], 1.4, marker="arrow"))
    p.append(polyline("135,326 103,326 103,364 135,364", GRAY[0], 1.4, marker="arrow"))
    p.append(
        f'<text x="0" y="0" transform="translate(92,330) rotate(-90)" font-size="10" '
        f'fill="{MUTED}" font-weight="400" text-anchor="middle">残差</text>'
    )

    # final norm and output
    p.append(line(cx, 374, cx, 422, LINE, 2, marker="arrow"))
    p.append(rect(150, 424, 200, 22, TEAL[1], TEAL[2], 6))
    p.append(text(cx, 439, "LayerNorm（最后再加一层）", 9.5, TEAL[3], 600, "middle"))
    p.append(line(cx, 446, cx, 456, LINE, 2, marker="arrow"))
    p.append(rect(150, 458, 200, 28, PURPLE[1], PURPLE[2], 6))
    p.append(text(cx, 476, "Linear + Softmax", 10.5, PURPLE[3], 600, "middle"))
    p.append(line(cx, 486, cx, 496, LINE, 2, marker="arrow"))
    p.append(rect(130, 498, 240, 30, "#f8fafc", GRAY[2], 8))
    p.append(text(cx, 517, "输出：下一个 token 的概率分布", 10, BODY, 600, "middle"))

    # spec card
    p.append(rect(452, 100, 272, 242, "#f8fafc", GRAY[2], 10))
    p.append(text(468, 124, "关键规格", 12, INK, 700))
    specs = [
        "12 层 decoder-only Transformer",
        "hidden 768 · 12 个 attention head",
        "FFN 内层 3072 · GELU",
        "上下文窗口 512 token",
        "BPE 40,000 merges",
        "可学习位置编码（非正弦）",
    ]
    for i, spec in enumerate(specs):
        y = 152 + i * 30
        p.append(circle(470, y - 4, 3, BLUE[0]))
        p.append(text(482, y, spec, 10, BODY, 400))

    # objective card
    p.append(rect(452, 360, 272, 140, ORANGE[1], ORANGE[2], 10))
    p.append(text(468, 384, "预训练目标：语言模型", 12, ORANGE[3], 700))
    p.append(text(468, 410, "L1 = Σ log P(u_i | u_<i)", 10.5, BODY, 600))
    p.append(text(468, 436, "标准 next-token prediction", 9.5, MUTED, 400))
    p.append(text(468, 458, "causal mask：只看左侧上下文", 9.5, MUTED, 400))
    p.append(text(468, 480, "输出层与 token embedding 共享权重", 9.5, MUTED, 400))

    p.append(footer("causal mask 让每个位置只能看到左侧；微调时取 [Extract] 位置的表示接分类头", 564))
    return "".join(p)


def fig03_input_transforms():
    w, h = 750, 430
    p = [header(w, h, "任务感知的输入变换", "把结构化输入拍平成一条 token 序列；用 [Start]、[Extract] 和分隔符区分")]
    rows = [
        ("分类", 140),
        ("蕴含", 210),
        ("相似度", 280),
        ("问答", 350),
    ]
    for label, y in rows:
        p.append(text(35, y + 5, label, 12, INK, 700))

    # classification
    y = 140
    p.append(pill(105, y - 12, 55, 24, "Start", GRAY))
    p.append(pill(165, y - 12, 95, 24, "Text", BLUE))
    p.append(pill(265, y - 12, 70, 24, "Extract", ORANGE))
    p.append(line(340, y, 500, y, LINE, 1.6, marker="arrow"))
    p.append(rect(502, y - 14, 84, 28, BLUE[1], BLUE[2], 6))
    p.append(text(544, y + 5, "Transformer", 9.5, BLUE[3], 600, "middle"))
    p.append(line(586, y, 612, y, LINE, 1.6, marker="arrow"))
    p.append(rect(614, y - 14, 70, 28, GRAY[1], GRAY[2], 6))
    p.append(text(649, y + 5, "Linear", 9.5, BODY, 600, "middle"))

    # entailment
    y = 210
    p.append(pill(105, y - 12, 50, 24, "Start", GRAY))
    p.append(pill(160, y - 12, 78, 24, "Premise", BLUE))
    p.append(pill(243, y - 12, 48, 24, "Delim", PURPLE))
    p.append(pill(296, y - 12, 92, 24, "Hypothesis", BLUE))
    p.append(pill(393, y - 12, 68, 24, "Extract", ORANGE))
    p.append(line(466, y, 500, y, LINE, 1.6, marker="arrow"))
    p.append(rect(502, y - 14, 84, 28, BLUE[1], BLUE[2], 6))
    p.append(text(544, y + 5, "Transformer", 9.5, BLUE[3], 600, "middle"))
    p.append(line(586, y, 612, y, LINE, 1.6, marker="arrow"))
    p.append(rect(614, y - 14, 70, 28, GRAY[1], GRAY[2], 6))
    p.append(text(649, y + 5, "Linear", 9.5, BODY, 600, "middle"))

    # similarity: two orders
    y1, y2 = 264, 296
    for yy, a, b in ((y1, "Text 1", "Text 2"), (y2, "Text 2", "Text 1")):
        p.append(pill(105, yy - 11, 50, 22, "Start", GRAY))
        p.append(pill(160, yy - 11, 58, 22, a, BLUE))
        p.append(pill(223, yy - 11, 44, 22, "Delim", PURPLE))
        p.append(pill(272, yy - 11, 58, 22, b, BLUE))
        p.append(pill(335, yy - 11, 58, 22, "Extract", ORANGE))
        p.append(line(398, yy, 414, yy, LINE, 1.4, marker="arrow"))
        p.append(rect(416, yy - 12, 58, 24, BLUE[1], BLUE[2], 5))
        p.append(text(445, yy + 4, "Trans.", 8.5, BLUE[3], 600, "middle"))
        p.append(line(474, yy, 500, yy, LINE, 1.2))
    p.append(circle(512, 280, 12, GRAY[1], GRAY[2]))
    p.append(text(512, 285, "+", 13, INK, 700, "middle"))
    p.append(line(524, 280, 542, 280, LINE, 1.4, marker="arrow"))
    p.append(rect(544, 266, 70, 28, GRAY[1], GRAY[2], 6))
    p.append(text(579, 285, "Linear", 9.5, BODY, 600, "middle"))
    p.append(text(380, 315, "两个顺序分别编码，再逐元素相加", 9, MUTED, 400, "middle"))

    # QA
    y = 350
    p.append(pill(105, y - 12, 50, 24, "Start", GRAY))
    p.append(pill(160, y - 12, 68, 24, "Context", BLUE))
    p.append(pill(233, y - 12, 44, 24, "Delim", PURPLE))
    p.append(pill(282, y - 12, 72, 24, "Question", BLUE))
    p.append(pill(359, y - 12, 44, 24, "Delim", PURPLE))
    p.append(pill(408, y - 12, 70, 24, "Answer i", ORANGE))
    p.append(pill(483, y - 12, 62, 24, "Extract", ORANGE))
    p.append(line(550, y, 564, y, LINE, 1.4, marker="arrow"))
    p.append(rect(566, y - 14, 70, 28, BLUE[1], BLUE[2], 6))
    p.append(text(601, y + 5, "Trans.", 9, BLUE[3], 600, "middle"))
    p.append(line(636, y, 650, y, LINE, 1.4, marker="arrow"))
    p.append(rect(652, y - 14, 78, 28, ORANGE[1], ORANGE[2], 6))
    p.append(text(691, y + 5, "softmax", 9, ORANGE[3], 600, "middle"))
    p.append(text(660, y + 28, "对每个答案打分", 9, MUTED, 400, "middle"))

    p.append(footer("所有任务共用同一套 Transformer；差异只在输入格式和最后的输出层", 422))
    return "".join(p)


DELTAS = [
    ("MNLI-m", 1.5),
    ("SNLI", 0.6),
    ("SciTail", 5.0),
    ("QNLI", 5.8),
    ("RTE", -5.7),
    ("Story Cloze", 8.9),
    ("RACE", 5.7),
    ("MRPC", -3.7),
    ("QQP", 4.2),
    ("STS-B", 1.0),
    ("CoLA", 10.4),
    ("SST-2", -1.9),
]


def fig04_deltas():
    w, h = 750, 430
    p = [header(w, h, "9 胜 3 负：GPT-1 相对此前最好结果", "12 个 NLU 数据集；差值 = GPT-1 - 此前最好（点）")]

    x0, x1 = 110, 700
    vmin, vmax = -8, 12
    y_start, row_h = 125, 22

    def xx(v):
        return x0 + (v - vmin) / (vmax - vmin) * (x1 - x0)

    for t in [-8, -4, 0, 4, 8, 12]:
        x = xx(t)
        p.append(line(x, y_start - 8, x, y_start + len(DELTAS) * row_h, GRID, 1))
        p.append(text(x, y_start + len(DELTAS) * row_h + 18, f"{t:+d}" if t else "0", 9, MUTED, 400, "middle"))

    zero = xx(0)
    for i, (label, delta) in enumerate(DELTAS):
        y = y_start + i * row_h
        p.append(text(x0 - 10, y + 4, label, 10.5, BODY, 600, "end"))
        xv = xx(delta)
        color = TEAL if delta >= 0 else RED
        left, right = (zero, xv) if delta >= 0 else (xv, zero)
        p.append(rect(left, y - 7, max(1.5, right - left), 14, color[1], color[2], 3))
        if delta >= 0:
            p.append(text(xv + 5, y + 4, f"+{delta:.1f}", 9.5, color[3], 700))
        else:
            p.append(text(xv - 5, y + 4, f"{delta:.1f}", 9.5, color[3], 700, "end"))
    p.append(line(zero, y_start - 10, zero, y_start + len(DELTAS) * row_h + 2, INK, 1.4))

    p.append(footer("9 个数据集超过此前最好；RTE、SST-2、MRPC 没有；CoLA 提升最大（+10.4）", 422))
    return "".join(p)


def fig05_ablation():
    w, h = 750, 430
    p = [header(w, h, "消融：预训练是最大贡献", "平均分是 8 个任务的无加权平均；括号内是相对完整模型的差值")]

    x0, y0, pw, ph = 70, 145, 630, 190
    ymin, ymax = 55, 78

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [55, 60, 65, 70, 75]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))

    bars = [
        ("完整模型", 74.7, BLUE, "74.7"),
        ("无预训练", 59.9, GRAY, "59.9（-14.8）"),
        ("无辅助 LM", 75.0, ORANGE, "75.0（+0.3）"),
        ("LSTM", 69.1, PURPLE, "69.1（-5.6）"),
    ]
    centers = [150, 300, 450, 600]
    for (label, value, color, tag), cx in zip(bars, centers):
        top = yy(value)
        p.append(rect(cx - 35, top, 70, y0 + ph - top, color[1], color[2], 5))
        p.append(text(cx, top - 8, tag, 10.5, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 22, label, 11, BODY, 600, "middle"))

    p.append(line(x0, yy(74.7), x0 + pw, yy(74.7), BLUE[0], 1.2, dashed=True))
    p.append(text(x0 + pw - 4, yy(74.7) - 6, "完整模型 74.7", 9, BLUE[3], 600, "end"))

    p.append(footer("无辅助 LM 平均略高，但 NLI/QNLI 下降；预训练贡献最大（-14.8）", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-two-stage": fig01,
        "fig02-architecture": fig02_architecture,
        "fig03-input-transforms": fig03_input_transforms,
        "fig04-deltas": fig04_deltas,
        "fig05-ablation": fig05_ablation,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
