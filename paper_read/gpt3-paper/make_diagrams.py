#!/usr/bin/env python3
"""Generate the four diagrams for the GPT-3 paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "四种设置：从微调到上下文学习", "GPT-3 不做梯度更新；任务由 prompt 和示例指定")]

    cards = [
        (30, 105, "Fine-tuning", "更新参数", GRAY, [
            "几千–几万条标注",
            "每个任务训练一次",
            "性能强，成本高",
        ]),
        (385, 105, "Zero-shot", "0 个示例", BLUE, [
            "只有任务描述",
            "不更新任何参数",
            "格式最难猜",
        ]),
        (30, 255, "One-shot", "1 个示例", TEAL, [
            "描述 + 1 个示例",
            "更接近人类交代任务",
            "仍需手写格式",
        ]),
        (385, 255, "Few-shot", "10–100 个示例", ORANGE, [
            "描述 + K 个示例",
            "K 受 2048 上下文限制",
            "不更新任何参数",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 335, 135, color[1], color[2], 12))
        p.append(rect(x, y, 335, 6, color[0], None, 3))
        p.append(text(x + 16, y + 28, title, 13, color[3], 700))
        p.append(text(x + 16, y + 58, big, 21, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 16, y + 84 + i * 17, note, 10.5, BODY, 400))

    p.append(footer("few-shot 不是微调：没有梯度、没有任务头、没有参数更新；只有上下文变长", 422))
    return "".join(p)


LAMBADA = [22.0, 40.6, 57.0, 78.1, 79.1, 81.4, 84.3, 86.4]
TRIVIA = [33.5, 41.3, 48.4, 54.9, 62.9, 69.3, 71.3, 71.2]
ARITH = [0.5, 0.5, 1.0, 4.1, 12.0, 19.6, 38.1, 100.0]
SIZES = ["125M", "350M", "760M", "1.3B", "2.7B", "6.7B", "13B", "175B"]


def fig02():
    w, h = 750, 430
    p = [header(w, h, "8 个尺寸：few-shot 随规模提升", "同一条 prompt 格式，只改模型大小；K 通常为 10–100")]

    x0, y0, pw, ph = 70, 125, 640, 230
    for t in [0, 20, 40, 60, 80, 100]:
        y = y0 + ph - t / 100 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))

    xs = [x0 + pw * i / (len(SIZES) - 1) for i in range(len(SIZES))]
    for x, label in zip(xs, SIZES):
        p.append(text(x, y0 + ph + 22, label, 9.5, MUTED, 400, "middle"))

    series = [
        ("LAMBADA", LAMBADA, BLUE),
        ("TriviaQA", TRIVIA, ORANGE),
        ("2 位数加法", ARITH, TEAL),
    ]
    for name, vals, color in series:
        pts = []
        for x, v in zip(xs, vals):
            y = y0 + ph - v / 100 * ph
            pts.append((x, y))
        p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), color[0], 2.2))
        for x, y in pts:
            p.append(circle(x, y, 3.0, "#ffffff", color[0], 1.7))

    p.append(text(xs[-1] - 4, y0 + ph - 86.4 / 100 * ph - 8, "86.4", 10, BLUE[3], 700, "end"))
    p.append(text(xs[-1] - 4, y0 + ph - 71.2 / 100 * ph + 14, "71.2", 10, ORANGE[3], 700, "end"))
    p.append(text(xs[-2] + 6, y0 + ph - 38.1 / 100 * ph + 16, "38.1", 9.5, TEAL[3], 700))

    # legend
    p.append(line(90, 385, 114, 385, BLUE[0], 2.2))
    p.append(circle(102, 385, 3, "#ffffff", BLUE[0], 1.6))
    p.append(text(120, 389, "LAMBADA 准确率", 10, BODY, 600))
    p.append(line(245, 385, 269, 385, ORANGE[0], 2.2))
    p.append(circle(257, 385, 3, "#ffffff", ORANGE[0], 1.6))
    p.append(text(275, 389, "TriviaQA 准确率", 10, BODY, 600))
    p.append(line(400, 385, 424, 385, TEAL[0], 2.2))
    p.append(circle(412, 385, 3, "#ffffff", TEAL[0], 1.6))
    p.append(text(430, 389, "2 位数加法准确率", 10, BODY, 600))

    p.append(footer("算术能力不是线性外推：13B 只有 38.1，175B 跳到 100；LAMBADA 和问答则较平滑", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "任务光谱：有的超过微调，有的接近随机", "42 个 accuracy 指标；同一模型在不同任务上差异巨大")]

    cards = [
        (30, 105, "语言建模 / 完形", "LAMBADA 86.4", TEAL, [
            "PTB PPL 20.5（zero-shot）",
            "StoryCloze 87.7",
            "HellaSwag 79.3",
        ]),
        (385, 105, "闭卷问答 / 翻译", "TriviaQA 71.2", TEAL, [
            "CoQA 85.0 F1",
            "Fr→En 39.2 BLEU",
            "En→Fr 32.6 vs 45.6",
        ]),
        (30, 255, "比较类任务", "WiC 49.4", RED, [
            "接近随机（50%）",
            "ANLI R1/R2 ≈ 33%",
            "RTE 69.0 vs 71.7",
        ]),
        (385, 255, "精确抽取 / 推理", "DROP 36.5", ORANGE, [
            "QuAC 44.3 vs 74.4",
            "RACE-h 46.8 vs 90.0",
            "ARC-C 51.5 vs 78.5",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 335, 135, color[1], color[2], 12))
        p.append(rect(x, y, 335, 6, color[0], None, 3))
        p.append(text(x + 16, y + 28, title, 13, color[3], 700))
        p.append(text(x + 16, y + 58, big, 21, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 16, y + 84 + i * 17, note, 10.5, BODY, 400))

    p.append(footer("强项：语言建模、闭卷事实问答、翻译成英语；弱项：比较两句话、精确抽取、多步推理", 422))
    return "".join(p)


DETECT = [76, 61, 68, 62, 62, 60, 55, 52]


def fig04():
    w, h = 750, 430
    p = [header(w, h, "人类已经分不清 175B 写的新闻", "25 篇 newser 新闻，约 80 名美国被试；随机猜测为 50%")]

    x0, y0, pw, ph = 70, 125, 640, 230
    ymin, ymax = 50, 90

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [50, 60, 70, 80, 90]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t}%", 10, MUTED, 400, "end"))

    # reference lines
    p.append(line(x0, yy(86), x0 + pw, yy(86), GRAY[0], 1.4, True))
    p.append(text(x0 + 8, yy(86) - 8, "控制模型 86%", 10, GRAY[3], 600))
    p.append(line(x0, yy(50), x0 + pw, yy(50), RED[0], 1.4, True))
    p.append(text(x0 + 330, yy(50) - 8, "随机猜测 50%", 10, RED[3], 600))

    xs = [x0 + pw * i / (len(SIZES) - 1) for i in range(len(SIZES))]
    for x, label in zip(xs, SIZES):
        p.append(text(x, y0 + ph + 22, label, 9.5, MUTED, 400, "middle"))

    pts = [(x, yy(v)) for x, v in zip(xs, DETECT)]
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), BLUE[0], 2.4))
    for x, y in pts:
        p.append(circle(x, y, 3.2, "#ffffff", BLUE[0], 1.8))
    p.append(text(pts[-1][0] + 6, pts[-1][1] + 4, "52%", 11, BLUE[3], 700, "start"))

    p.append(rect(70, 300, 300, 42, ORANGE[1], ORANGE[2], 8))
    p.append(text(85, 319, "500 词 Reuters 新闻：88% → 52%", 10.5, ORANGE[3], 700))
    p.append(text(85, 335, "文章越长，人越难分辨", 9.5, MUTED, 400))

    p.append(footer("准确率按非中性判断计算；模型越大，人花的时间更多，准确率反而更低", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-settings": fig01,
        "fig02-scaling": fig02,
        "fig03-task-spectrum": fig03,
        "fig04-human-detection": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
