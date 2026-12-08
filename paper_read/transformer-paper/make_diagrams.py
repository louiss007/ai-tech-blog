#!/usr/bin/env python3
"""Generate the four diagrams for the Transformer paper-reading article.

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
    p = [header(w, h, "Transformer 的整体结构", "Encoder 和 Decoder 各堆 6 层；每层都是子层 + 残差 + LayerNorm")]

    # panel titles
    p.append(text(195, 105, "Encoder ×6", 13, BLUE[3], 700, "middle"))
    p.append(text(425, 105, "Decoder ×6", 13, PURPLE[3], 700, "start"))

    # ---- encoder: main bottom-up flow ----
    p.append(line(195, 315, 195, 290, LINE, 2, marker="arrow"))
    p.append(line(195, 255, 195, 246, LINE, 2, marker="arrow"))
    p.append(line(195, 220, 195, 211, LINE, 2, marker="arrow"))
    p.append(line(195, 185, 195, 176, LINE, 2, marker="arrow"))
    p.append(line(195, 150, 195, 138, BLUE[0], 2, marker="arrow-blue"))

    p.append(rect(55, 255, 280, 33, BLUE[1], BLUE[2], 6))
    p.append(text(195, 276, "Multi-Head Self-Attention", 11, BLUE[3], 600, "middle"))
    p.append(rect(55, 220, 280, 24, GRAY[1], GRAY[2], 6))
    p.append(text(195, 237, "Add & Norm", 11, BODY, 600, "middle"))
    p.append(rect(55, 185, 280, 24, ORANGE[1], ORANGE[2], 6))
    p.append(text(195, 202, "Feed Forward", 11, ORANGE[3], 600, "middle"))
    p.append(rect(55, 150, 280, 24, GRAY[1], GRAY[2], 6))
    p.append(text(195, 167, "Add & Norm", 11, BODY, 600, "middle"))

    # encoder residuals: one bypass per sublayer, on the left
    p.append(polyline("195,300 35,300 35,232 55,232", GRAY[0], 1.5, marker="arrow"))
    p.append(polyline("195,214 35,214 35,162 55,162", GRAY[0], 1.5, marker="arrow"))
    p.append(
        f'<text x="0" y="0" transform="translate(26,282) rotate(-90)" font-size="10" '
        f'fill="{MUTED}" font-weight="400" text-anchor="middle">残差</text>'
    )

    # ---- decoder: main bottom-up flow ----
    p.append(line(560, 345, 560, 328, LINE, 2, marker="arrow"))
    p.append(line(560, 298, 560, 289, LINE, 2, marker="arrow"))
    p.append(line(560, 266, 560, 258, LINE, 2, marker="arrow"))
    p.append(line(560, 232, 560, 224, LINE, 2, marker="arrow"))
    p.append(line(560, 202, 560, 194, LINE, 2, marker="arrow"))
    p.append(line(560, 168, 560, 160, LINE, 2, marker="arrow"))
    p.append(line(560, 138, 560, 102, PURPLE[0], 2, marker="arrow-purple"))

    p.append(rect(425, 298, 270, 30, PURPLE[1], PURPLE[2], 6))
    p.append(text(560, 317, "Masked Multi-Head Self-Attention", 10.5, PURPLE[3], 600, "middle"))
    p.append(rect(425, 266, 270, 22, GRAY[1], GRAY[2], 6))
    p.append(text(560, 281, "Add & Norm", 10.5, BODY, 600, "middle"))
    p.append(rect(425, 232, 270, 26, ORANGE[1], ORANGE[2], 6))
    p.append(text(560, 250, "Encoder-Decoder Attention", 10.5, ORANGE[3], 600, "middle"))
    p.append(rect(425, 202, 270, 22, GRAY[1], GRAY[2], 6))
    p.append(text(560, 217, "Add & Norm", 10.5, BODY, 600, "middle"))
    p.append(rect(425, 168, 270, 26, ORANGE[1], ORANGE[2], 6))
    p.append(text(560, 186, "Feed Forward", 10.5, ORANGE[3], 600, "middle"))
    p.append(rect(425, 138, 270, 22, GRAY[1], GRAY[2], 6))
    p.append(text(560, 153, "Add & Norm", 10.5, BODY, 600, "middle"))

    # decoder residuals: one bypass per sublayer, on the right
    p.append(polyline("560,337 718,337 718,277 695,277", GRAY[0], 1.5, marker="arrow"))
    p.append(polyline("560,262 718,262 718,213 695,213", GRAY[0], 1.5, marker="arrow"))
    p.append(polyline("560,198 718,198 718,149 695,149", GRAY[0], 1.5, marker="arrow"))
    p.append(
        f'<text x="0" y="0" transform="translate(736,270) rotate(-90)" font-size="10" '
        f'fill="{MUTED}" font-weight="400" text-anchor="middle">残差</text>'
    )

    # decoder top
    p.append(rect(500, 82, 120, 18, GRAY[1], GRAY[2], 6))
    p.append(text(560, 95, "Linear + Softmax", 10, BODY, 600, "middle"))

    # encoder / decoder input
    p.append(rect(55, 315, 170, 26, BLUE[1], BLUE[2], 6))
    p.append(text(140, 333, "Input Embedding", 10.5, BLUE[3], 600, "middle"))
    p.append(circle(270, 328, 14, GRAY[1], GRAY[2]))
    p.append(text(270, 333, "+", 13, INK, 700, "middle"))
    p.append(text(300, 333, "Positional Encoding", 10, MUTED, 400))
    p.append(line(140, 341, 140, 370, LINE, 2))
    p.append(text(140, 388, "Inputs", 11, BODY, 600, "middle"))

    p.append(rect(425, 345, 170, 24, PURPLE[1], PURPLE[2], 6))
    p.append(text(510, 361, "Output Embedding", 10.5, PURPLE[3], 600, "middle"))
    p.append(circle(640, 357, 13, GRAY[1], GRAY[2]))
    p.append(text(640, 362, "+", 12, INK, 700, "middle"))
    p.append(text(658, 362, "PE", 10, MUTED, 400))
    p.append(text(560, 390, "Outputs (shifted right)", 10, MUTED, 400, "middle"))

    # encoder -> decoder cross attention
    p.append(polyline("335,150 380,150 380,245 425,245", BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(385, 195, "K, V", 10, BLUE[3], 600))

    p.append(
        footer(
            "灰色旁路为残差连接：每个子层各自绕过子层、与输入相加后再 LayerNorm；"
            "Decoder 自注意力带 mask",
            422,
        )
    )
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "注意力：从 Q、K、V 到多头", "Scaled Dot-Product 是基本单元；多头把它并行做 8 次")]
    p.append(text(195, 108, "Scaled Dot-Product Attention", 12, INK, 700, "middle"))
    p.append(text(560, 108, "Multi-Head Attention", 12, INK, 700, "middle"))

    # left flow
    p.append(rect(65, 130, 50, 28, BLUE[1], BLUE[2], 6))
    p.append(text(90, 149, "Q", 12, BLUE[3], 700, "middle"))
    p.append(rect(125, 130, 50, 28, BLUE[1], BLUE[2], 6))
    p.append(text(150, 149, "K", 12, BLUE[3], 700, "middle"))
    p.append(rect(280, 130, 50, 28, ORANGE[1], ORANGE[2], 6))
    p.append(text(305, 149, "V", 12, ORANGE[3], 700, "middle"))
    p.append(line(90, 158, 90, 178, LINE, 2, marker="arrow"))
    p.append(line(150, 158, 150, 178, LINE, 2, marker="arrow"))
    p.append(rect(65, 180, 110, 28, GRAY[1], GRAY[2], 6))
    p.append(text(120, 199, "MatMul", 11, BODY, 600, "middle"))
    p.append(line(120, 208, 120, 226, LINE, 2, marker="arrow"))
    p.append(rect(65, 228, 110, 26, GRAY[1], GRAY[2], 6))
    p.append(text(120, 246, "Scale 1/√dk", 10.5, BODY, 600, "middle"))
    p.append(line(120, 254, 120, 270, LINE, 2, marker="arrow"))
    p.append(rect(65, 272, 110, 24, GRAY[1], GRAY[2], 6))
    p.append(text(120, 289, "Mask (opt.)", 10.5, BODY, 600, "middle"))
    p.append(line(120, 296, 120, 312, LINE, 2, marker="arrow"))
    p.append(rect(65, 314, 110, 26, GRAY[1], GRAY[2], 6))
    p.append(text(120, 332, "Softmax", 10.5, BODY, 600, "middle"))
    p.append(line(120, 340, 120, 356, LINE, 2, marker="arrow"))
    p.append(rect(65, 358, 110, 26, ORANGE[1], ORANGE[2], 6))
    p.append(text(120, 376, "MatMul × V", 10.5, ORANGE[3], 600, "middle"))
    p.append(polyline("305,158 305,371 175,371", ORANGE[0], 1.8, marker="arrow-orange"))

    # right multi-head
    p.append(rect(430, 330, 60, 26, BLUE[1], BLUE[2], 6))
    p.append(text(460, 348, "Q", 11, BLUE[3], 700, "middle"))
    p.append(rect(500, 330, 60, 26, BLUE[1], BLUE[2], 6))
    p.append(text(530, 348, "K", 11, BLUE[3], 700, "middle"))
    p.append(rect(570, 330, 60, 26, ORANGE[1], ORANGE[2], 6))
    p.append(text(600, 348, "V", 11, ORANGE[3], 700, "middle"))
    p.append(line(460, 330, 460, 312, LINE, 2, marker="arrow"))
    p.append(line(530, 330, 530, 312, LINE, 2, marker="arrow"))
    p.append(line(600, 330, 600, 312, LINE, 2, marker="arrow"))
    p.append(rect(425, 285, 250, 24, GRAY[1], GRAY[2], 6))
    p.append(text(550, 302, "Linear 投影（h 组）", 10.5, BODY, 600, "middle"))
    p.append(line(550, 285, 550, 268, LINE, 2, marker="arrow"))
    p.append(rect(425, 238, 250, 28, PURPLE[1], PURPLE[2], 6))
    p.append(text(550, 257, "h × Scaled Dot-Product Attention", 10.5, PURPLE[3], 600, "middle"))
    p.append(line(550, 238, 550, 222, LINE, 2, marker="arrow"))
    p.append(rect(425, 196, 250, 24, GRAY[1], GRAY[2], 6))
    p.append(text(550, 213, "Concat", 10.5, BODY, 600, "middle"))
    p.append(line(550, 196, 550, 180, LINE, 2, marker="arrow"))
    p.append(rect(425, 154, 250, 24, GRAY[1], GRAY[2], 6))
    p.append(text(550, 171, "Linear W^O", 10.5, BODY, 600, "middle"))
    p.append(line(550, 154, 550, 140, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(550, 132, "输出", 11, BODY, 600, "middle"))
    p.append(text(675, 255, "h = 8", 11, PURPLE[3], 700))

    p.append(text(195, 412, "softmax(QK^T / √dk) · V", 12, INK, 700, "middle"))
    p.append(text(560, 412, "Concat(heads) · W^O", 12, INK, 700, "middle"))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "为什么 self-attention：路径更短，顺序更少", "RNN 要按时间步递推，self-attention 让所有位置直接相连")]

    p.append(text(200, 110, "RNN：按时间步递推", 13, BLUE[3], 700, "middle"))
    p.append(text(550, 110, "Self-Attention：所有位置直连", 13, PURPLE[3], 700, "middle"))

    # RNN chain
    xs = [80, 160, 240, 320]
    for i, x in enumerate(xs):
        p.append(circle(x, 200, 24, BLUE[1], BLUE[2]))
        p.append(text(x, 206, f"x{i+1}", 12, BLUE[3], 700, "middle"))
        if i < 3:
            p.append(line(x + 24, 200, xs[i + 1] - 24, 200, LINE, 2, marker="arrow"))
    p.append(text(200, 265, "顺序操作：O(n)", 12, BODY, 700, "middle"))
    p.append(text(200, 290, "最长路径：O(n)", 12, BODY, 700, "middle"))

    # self-attention all-to-all
    inputs = [430, 510, 590, 670]
    for i, x in enumerate(inputs):
        p.append(circle(x, 300, 20, PURPLE[1], PURPLE[2]))
        p.append(text(x, 305, f"x{i+1}", 11, PURPLE[3], 700, "middle"))
        p.append(circle(x, 175, 20, TEAL[1], TEAL[2]))
        p.append(text(x, 180, f"y{i+1}", 11, TEAL[3], 700, "middle"))
    for x1 in inputs:
        for x2 in inputs:
            p.append(line(x1, 280, x2, 195, GRAY[0], 0.8))
    p.append(text(550, 350, "顺序操作：O(1)", 12, BODY, 700, "middle"))
    p.append(text(550, 375, "最长路径：O(1)", 12, BODY, 700, "middle"))

    p.append(text(375, 405, "代价：注意力矩阵是 n×n，计算和显存都是 O(n²)", 11, RED[3], 600, "middle"))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "BLEU 更高，训练成本更低", "WMT 2014 英德；FLOPs 为论文按硬件峰值估算，不是实测墙钟")]

    x0, y0, pw, ph = 80, 125, 620, 220
    xmin, xmax = 18, 21
    ymin, ymax = 23, 29

    def xx(v):
        return x0 + (math.log10(v) - xmin) / (xmax - xmin) * pw

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [18, 19, 20, 21]:
        x = x0 + (t - xmin) / (xmax - xmin) * pw
        p.append(line(x, y0, x, y0 + ph, GRID, 1))
        p.append(text(x, y0 + ph + 20, f"1e{t}", 10, MUTED, 400, "middle"))
    for t in [23, 24, 25, 26, 27, 28, 29]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(text(x0 + pw / 2, y0 + ph + 45, "训练 FLOPs", 11, MUTED, 400, "middle"))
    p.append(text(x0 - 45, y0 + ph / 2, "BLEU", 11, MUTED, 400, "middle"))

    points = [
        ("GNMT+RL", 24.6, 2.3e19, GRAY[0], -8, 14),
        ("ConvS2S", 25.16, 9.6e18, GRAY[0], 8, 14),
        ("MoE", 26.03, 2.0e19, GRAY[0], 8, 14),
        ("GNMT+RL ens.", 26.30, 1.8e20, GRAY[0], -8, -12),
        ("ConvS2S ens.", 26.36, 7.7e19, GRAY[0], -8, -12),
        ("Transformer base", 27.3, 3.3e18, BLUE[0], 8, -10),
        ("Transformer big", 28.4, 2.3e19, ORANGE[0], 8, 6),
    ]
    for name, bleu, flops, color, dx, dy in points:
        x, y = xx(flops), yy(bleu)
        p.append(circle(x, y, 4.5, "#ffffff", color, 2))
        p.append(text(x + dx, y + dy, name, 10, color, 700 if "Transformer" in name else 400))

    p.append(footer("Transformer big：28.4 BLEU，2.3e19 FLOPs；此前最好的 ensemble：26.36，7.7e19", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-transformer-architecture": fig01,
        "fig02-attention": fig02,
        "fig03-self-attention": fig03,
        "fig04-bleu-cost": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
