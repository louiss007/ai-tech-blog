#!/usr/bin/env python3
"""Generate the four diagrams for the Adapter paper-reading article.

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


def rect(x, y, w, h, fill, stroke=None, rx=10):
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


def mix(c1, c2, t):
    a = tuple(int(c1[i : i + 2], 16) for i in (1, 3, 5))
    b = tuple(int(c2[i : i + 2], 16) for i in (1, 3, 5))
    return "#" + "".join(f"{round(a[i] + (b[i] - a[i]) * t):02x}" for i in range(3))


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Adapter 模块：先降维，再升维", "插在每个子层之后、残差相加之前；原始权重全部冻结")]

    # left: insertion point
    p.append(text(215, 105, "插入位置", 13, INK, 700, "middle"))
    p.append(rect(65, 120, 300, 36, BLUE[1], BLUE[2], 8))
    p.append(text(215, 143, "子层输出（d）", 12, BLUE[3], 600, "middle"))
    p.append(line(215, 156, 215, 176, LINE, 2, marker="arrow"))
    p.append(rect(115, 178, 200, 42, ORANGE[1], ORANGE[2], 8))
    p.append(text(215, 204, "Adapter", 13, ORANGE[3], 700, "middle"))
    p.append(line(215, 220, 215, 233, LINE, 2))
    p.append(circle(215, 247, 14, GRAY[1], GRAY[2]))
    p.append(text(215, 253, "+", 16, INK, 700, "middle"))
    p.append(polyline("365,138 365,247 231,247", LINE, 1.8, marker="arrow"))
    p.append(line(215, 261, 215, 278, LINE, 2, marker="arrow"))
    p.append(rect(65, 280, 300, 36, GRAY[1], GRAY[2], 8))
    p.append(text(215, 303, "Layer Norm", 12, BODY, 600, "middle"))
    p.append(text(215, 345, "每个 Transformer 层有 2 处", 11, MUTED, 400, "middle"))
    p.append(text(215, 365, "Attention 后、FFN 后各一个", 11, MUTED, 400, "middle"))

    # divider
    p.append(line(395, 110, 395, 380, GRID, 1.2))

    # right: bottleneck internals
    p.append(text(555, 105, "Adapter 内部", 13, INK, 700, "middle"))
    p.append(circle(425, 185, 24, BLUE[1], BLUE[2]))
    p.append(text(425, 191, "x (d)", 12, BLUE[3], 700, "middle"))
    p.append(rect(455, 160, 105, 50, ORANGE[1], ORANGE[2], 8))
    p.append(text(507, 184, "降维 d×m", 12, ORANGE[3], 700, "middle"))
    p.append(text(507, 200, "W_down", 12, MUTED, 400, "middle"))
    p.append(rect(570, 160, 80, 50, GRAY[1], GRAY[2], 8))
    p.append(text(610, 184, "非线性", 12, BODY, 600, "middle"))
    p.append(text(610, 200, "ReLU", 10, MUTED, 400, "middle"))
    p.append(rect(455, 255, 105, 50, ORANGE[1], ORANGE[2], 8))
    p.append(text(507, 279, "升维 m×d", 12, ORANGE[3], 700, "middle"))
    p.append(text(507, 295, "W_up", 12, MUTED, 400, "middle"))
    p.append(circle(685, 280, 24, TEAL[1], TEAL[2]))
    p.append(text(685, 286, "d", 13, TEAL[3], 700, "middle"))

    p.append(line(449, 185, 455, 185, LINE, 2, marker="arrow"))
    p.append(line(560, 185, 570, 185, LINE, 2, marker="arrow"))
    p.append(polyline("650,210 650,280 560,280", LINE, 1.8, marker="arrow"))
    p.append(line(560, 280, 661, 280, LINE, 2, marker="arrow"))
    p.append(polyline("425,161 425,130 685,130 685,256", LINE, 1.6, dashed=True, marker="arrow"))
    p.append(text(555, 124, "skip", 11, MUTED, 400, "middle"))
    p.append(text(555, 340, "每层新增参数：2md + d + m", 13, INK, 700, "middle"))
    p.append(text(555, 362, "m << d；m 是容量和参数的旋钮", 11, MUTED, 400, "middle"))

    p.append(footer("初始化：投影层接近 0，模块 ≈ 恒等；每任务还训练 LayerNorm 和分类头", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "三种迁移方式：到底训练什么", "Feature-based 只训任务头，Fine-tuning 训全部，Adapter 只训每层小模块")]
    xs = [35, 265, 495]
    cards = [("Feature-based", BLUE), ("Fine-tuning", ORANGE), ("Adapter", TEAL)]
    for (title, color), x in zip(cards, xs):
        p.append(rect(x, 105, 220, 285, color[1], color[2], 16))
        p.append(rect(x, 105, 220, 6, color[0], None, 3))
        p.append(text(x + 110, 138, title, 15, color[3], 700, "middle"))

    # feature-based
    x = 35
    p.append(rect(x + 20, 160, 180, 42, BLUE[1], BLUE[2], 8))
    p.append(text(x + 110, 186, "φ_w 冻结", 12, BLUE[3], 700, "middle"))
    p.append(line(x + 110, 202, x + 110, 220, LINE, 2, marker="arrow"))
    p.append(rect(x + 20, 222, 180, 42, ORANGE[1], ORANGE[2], 8))
    p.append(text(x + 110, 248, "χ_v 训练", 12, ORANGE[3], 700, "middle"))
    p.append(text(x + 110, 300, "只训练任务头", 12, BODY, 700, "middle"))
    p.append(text(x + 110, 324, "基座特征不变", 11, MUTED, 400, "middle"))
    p.append(text(x + 110, 346, "表达受限于特征", 11, MUTED, 400, "middle"))

    # fine-tuning
    x = 265
    p.append(rect(x + 20, 158, 180, 110, ORANGE[1], ORANGE[2], 8))
    p.append(text(x + 110, 190, "全部权重更新", 13, ORANGE[3], 700, "middle"))
    p.append(text(x + 110, 214, "w → w'", 12, BODY, 600, "middle"))
    p.append(text(x + 110, 240, "每任务一份副本", 11, MUTED, 400, "middle"))
    p.append(text(x + 110, 300, "每任务 100% 参数", 12, BODY, 700, "middle"))
    p.append(text(x + 110, 324, "存储 N× 基座", 11, MUTED, 400, "middle"))
    p.append(text(x + 110, 346, "任务间不共享", 11, MUTED, 400, "middle"))

    # adapter
    x = 495
    p.append(rect(x + 20, 158, 180, 32, BLUE[1], BLUE[2], 6))
    p.append(text(x + 110, 179, "Transformer 层（冻结）", 12, BLUE[3], 600, "middle"))
    p.append(rect(x + 20, 196, 180, 26, TEAL[1], TEAL[2], 6))
    p.append(text(x + 110, 214, "Adapter（训练）", 12, TEAL[3], 700, "middle"))
    p.append(rect(x + 20, 228, 180, 32, BLUE[1], BLUE[2], 6))
    p.append(text(x + 110, 249, "Transformer 层（冻结）", 12, BLUE[3], 600, "middle"))
    p.append(rect(x + 20, 266, 180, 26, TEAL[1], TEAL[2], 6))
    p.append(text(x + 110, 284, "Adapter（训练）", 12, TEAL[3], 700, "middle"))
    p.append(text(x + 110, 324, "每任务 3.6% 参数", 12, BODY, 700, "middle"))
    p.append(text(x + 110, 346, "基座共享、可增量加任务", 12, MUTED, 400, "middle"))

    p.append(footer("Adapter 同时拿到：接近全量的效果 + 小增量 + 可增量加任务", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "GLUE：0.4 分差距，1.3× 对 9× 总参数", "BERT-Large，9 个评估列；总参数以 BERT-Large 为 1×")]

    # left: accuracy
    x0, y0, pw, ph = 60, 130, 300, 200
    p.append(text(x0 + pw / 2, 110, "GLUE 平均分", 13, INK, 700, "middle"))
    for t in [78, 79, 80, 81]:
        y = y0 + ph - (t - 78) / 3 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 11, MUTED, 400, "end"))
    acc = [("全量微调", 80.4, GRAY), ("Adapter 8–256", 80.0, BLUE), ("Adapter 64", 79.6, ORANGE)]
    for i, (label, v, color) in enumerate(acc):
        cx = x0 + 50 + i * 100
        top = y0 + ph - (v - 78) / 3 * ph
        p.append(rect(cx - 28, top, 56, y0 + ph - top, color[1], color[2], 4))
        p.append(text(cx, top - 6, f"{v:.1f}", 11, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 20, label, 11, BODY, 600, "middle"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))

    # right: total parameters
    x0, y0, pw, ph = 410, 130, 300, 200
    p.append(text(x0 + pw / 2, 110, "总参数（相对基座）", 13, INK, 700, "middle"))
    for t in [0, 2, 4, 6, 8, 10]:
        y = y0 + ph - t / 10 * ph
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 11, MUTED, 400, "end"))
    params = [("全量微调", 9.0, GRAY), ("Adapter 8–256", 1.3, BLUE), ("Adapter 64", 1.2, ORANGE)]
    for i, (label, v, color) in enumerate(params):
        cx = x0 + 50 + i * 100
        top = y0 + ph - v / 10 * ph
        p.append(rect(cx - 28, top, 56, y0 + ph - top, color[1], color[2], 4))
        p.append(text(cx, top - 6, f"{v:.1f}×", 11, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 20, label, 11, BODY, 600, "middle"))
    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(text(375, 388, "每任务训练参数：100% / 3.6% / 2.1%", 11, MUTED, 400, "middle"))

    p.append(footer("数据来自论文 Table 1；Adapter 用更少的总参数换到 0.4 分以内的平均差距", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "移除 Adapter：单层影响小，全部移除就崩", "BERT-Base + adapter size 64；不重新训练，直接在验证集评估")]

    # left: depth gradient
    p.append(text(155, 108, "层深与影响", 12, INK, 700, "middle"))
    rows, top, row_h = 12, 125, 18
    for i in range(rows):
        # i=0 is bottom layer, i=11 top
        t = i / (rows - 1)
        fill = mix("#ffedd5", "#b91c1c", t)
        color = "#7c2d12" if t < 0.55 else "#ffffff"
        y = top + (rows - 1 - i) * row_h
        p.append(rect(75, y, 160, row_h - 2, fill, None, 3))
        p.append(text(155, y + 13, f"Layer {i}", 11.5, color, 600, "middle"))
    p.append(text(180, 350, "层深增加 → 影响增大", 12, MUTED, 400, "middle"))

    # right: three facts
    facts = [
        ("单层移除", "最大 -2%", ORANGE),
        ("全部移除", "MNLI 37%", RED),
        ("全部移除", "CoLA 69%", RED),
    ]
    for i, (label, value, color) in enumerate(facts):
        y = 125 + i * 82
        p.append(rect(320, y, 380, 68, color[1], color[2], 12))
        p.append(text(345, y + 27, label, 13, BODY, 600))
        p.append(text(345, y + 54, value, 22, color[3], 700))
    p.append(text(510, 380, "37% / 69% 是多数类基线", 11, MUTED, 400, "middle"))

    p.append(footer("论文 Figure 6 的定性总结；移除单层最多掉 2 分，移除全部则退化为多数类", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-adapter-module": fig01,
        "fig02-transfer-paradigms": fig02,
        "fig03-glue-results": fig03,
        "fig04-ablation": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
