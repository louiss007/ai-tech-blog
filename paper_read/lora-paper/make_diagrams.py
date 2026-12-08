#!/usr/bin/env python3
"""Generate the four diagrams for the LoRA paper-reading article.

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
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'
    )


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
    p = [header(w, h, "LoRA 只训练一条低秩旁路", "W0 冻结，B·A 可训练；推理时可合并回 W0")]

    p.append(circle(58, 210, 22, BLUE[1], BLUE[2]))
    p.append(text(58, 216, "x", 16, BLUE[3], 700, "middle"))

    p.append(rect(150, 130, 190, 68, BLUE[1], BLUE[2]))
    p.append(text(245, 160, "W0  d×k", 16, BLUE[3], 700, "middle"))
    p.append(text(245, 184, "冻结，不更新", 12, MUTED, 400, "middle"))

    p.append(rect(150, 252, 105, 60, ORANGE[1], ORANGE[2]))
    p.append(text(202, 278, "A  r×k", 14, ORANGE[3], 700, "middle"))
    p.append(text(202, 300, "可训练", 11, MUTED, 400, "middle"))

    p.append(rect(305, 252, 105, 60, ORANGE[1], ORANGE[2]))
    p.append(text(357, 278, "B  d×r", 14, ORANGE[3], 700, "middle"))
    p.append(text(357, 300, "可训练", 11, MUTED, 400, "middle"))

    p.append(circle(545, 210, 22, GRAY[1], GRAY[2]))
    p.append(text(545, 218, "+", 20, INK, 700, "middle"))

    p.append(circle(645, 210, 22, TEAL[1], TEAL[2]))
    p.append(text(645, 217, "h", 16, TEAL[3], 700, "middle"))

    p.append(line(80, 202, 148, 164, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(80, 220, 148, 280, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(255, 282, 303, 282, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(340, 164, 523, 202, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(410, 282, 523, 220, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(567, 210, 623, 210, TEAL[0], 2, marker="arrow-teal"))

    p.append(text(278, 238, "低秩旁路", 12, MUTED, 400, "middle"))
    p.append(text(245, 338, "参数量：d·k  →  r·(d+k)", 12, MUTED, 400, "middle"))

    p.append(rect(50, 350, 650, 56, "#f8fafc", GRID, 10))
    p.append(text(70, 374, "训练：h = W0·x + (α/r)·B·A·x", 14, BODY, 600))
    p.append(text(70, 396, "推理：W = W0 + B·A，结构与原模型一致", 14, BODY, 600))
    p.append(footer("原路径完整保留；新增参数只有 r·(d+k)", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "三类参数高效方法的结构差异", "Adapter 串行、Prefix 占序列、LoRA 并行且可合并")]

    xs = [35, 265, 495]
    cards = [("Adapter（串行）", BLUE), ("Prefix（占序列）", PURPLE), ("LoRA（并行）", TEAL)]
    for (title, color), x in zip(cards, xs):
        p.append(rect(x, 105, 220, 285, color[1], color[2], 16))
        p.append(rect(x, 105, 220, 6, color[0], None, 3))
        p.append(text(x + 110, 138, title, 15, color[3], 700, "middle"))

    # Adapter: sequential extra layer
    x = 35
    p.append(rect(x + 20, 158, 180, 36, BLUE[1], BLUE[2], 8))
    p.append(text(x + 110, 181, "Transformer 块", 12, BODY, 600, "middle"))
    p.append(rect(x + 45, 212, 130, 32, ORANGE[1], ORANGE[2], 8))
    p.append(text(x + 110, 233, "Adapter 层", 12, ORANGE[3], 600, "middle"))
    p.append(rect(x + 20, 262, 180, 36, BLUE[1], BLUE[2], 8))
    p.append(text(x + 110, 285, "下一层 / 残差", 12, BODY, 600, "middle"))
    p.append(line(x + 110, 194, x + 110, 210, LINE, 2, marker="arrow"))
    p.append(line(x + 110, 244, x + 110, 260, LINE, 2, marker="arrow"))
    p.append(text(x + 110, 325, "+20.7% ~ +30.3% 延迟", 12, RED[3], 700, "middle"))
    p.append(text(x + 110, 348, "短序列、小 batch 最明显", 11, MUTED, 400, "middle"))

    # Prefix: extra tokens occupy sequence positions
    x = 265
    p.append(rect(x + 18, 160, 72, 44, PURPLE[1], PURPLE[2], 8))
    p.append(text(x + 54, 187, "prefix", 12, PURPLE[3], 600, "middle"))
    p.append(rect(x + 98, 160, 104, 44, GRAY[1], GRAY[2], 8))
    p.append(text(x + 150, 187, "输入 token", 11, BODY, 600, "middle"))
    p.append(rect(x + 18, 238, 184, 40, BLUE[1], BLUE[2], 8))
    p.append(text(x + 110, 263, "Transformer", 12, BODY, 600, "middle"))
    p.append(line(x + 54, 204, x + 54, 236, LINE, 2, marker="arrow"))
    p.append(line(x + 150, 204, x + 150, 236, LINE, 2, marker="arrow"))
    p.append(text(x + 110, 325, "占用可用序列长度", 12, RED[3], 700, "middle"))
    p.append(text(x + 110, 348, "效果随参数增加不单调", 11, MUTED, 400, "middle"))

    # LoRA: parallel branch, mergeable
    x = 495
    p.append(rect(x + 18, 158, 92, 42, BLUE[1], BLUE[2], 8))
    p.append(text(x + 64, 184, "W0 冻结", 12, BLUE[3], 600, "middle"))
    p.append(rect(x + 18, 228, 56, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(x + 46, 250, "A", 13, ORANGE[3], 700, "middle"))
    p.append(rect(x + 82, 228, 56, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(x + 110, 250, "B", 13, ORANGE[3], 700, "middle"))
    p.append(circle(x + 168, 196, 16, GRAY[1], GRAY[2]))
    p.append(text(x + 168, 203, "+", 17, INK, 700, "middle"))
    p.append(text(x + 168, 272, "h", 14, TEAL[3], 700, "middle"))
    p.append(line(x + 110, 200, x + 150, 196, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(x + 138, 245, x + 158, 210, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(x + 168, 212, x + 168, 256, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(x + 70, 292, "B·A", 11, MUTED, 400, "middle"))
    p.append(text(x + 110, 325, "可合并，零额外延迟", 12, TEAL[3], 700, "middle"))
    p.append(text(x + 110, 348, "推理结构与原模型一致", 11, MUTED, 400, "middle"))

    p.append(footer("三类方法交换的是容量、延迟和工程复杂度", 422))
    return "".join(p)


RANK_X = [1, 2, 4, 8, 64]
WIKI = {
    "Wq": [68.8, 69.6, 70.5, 70.4, 70.0],
    "Wq+Wv": [73.4, 73.3, 73.7, 73.8, 73.5],
    "全部四个": [74.1, 73.7, 74.0, 74.0, 73.9],
}
MNLI = {
    "Wq": [90.7, 90.9, 91.1, 90.7, 90.7],
    "Wq+Wv": [91.3, 91.4, 91.3, 91.6, 91.4],
    "全部四个": [91.2, 91.7, 91.7, 91.5, 91.4],
}


def rank_panel(p, x0, y0, w, h, title, data, ymin, ymax, ticks):
    p.append(text(x0 + w / 2, y0 - 14, title, 14, INK, 700, "middle"))
    for t in ticks:
        y = y0 + h - (t - ymin) / (ymax - ymin) * h
        p.append(line(x0, y, x0 + w, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, f"{t:g}", 10, MUTED, 400, "end"))
    for i, r in enumerate(RANK_X):
        x = x0 + i / (len(RANK_X) - 1) * w
        p.append(text(x, y0 + h + 20, str(r), 10, MUTED, 400, "middle"))

    styles = {
        "Wq": (GRAY[0], True),
        "Wq+Wv": (BLUE[0], False),
        "全部四个": (ORANGE[0], False),
    }
    for name, vals in data.items():
        color, dashed = styles[name]
        pts = []
        for i, v in enumerate(vals):
            x = x0 + i / (len(RANK_X) - 1) * w
            y = y0 + h - (v - ymin) / (ymax - ymin) * h
            pts.append((x, y))
        p.append(
            polyline(
                " ".join(f"{x:.1f},{y:.1f}" for x, y in pts),
                color,
                2.2,
                dashed=dashed,
            )
        )
        for x, y in pts:
            p.append(circle(x, y, 3.2, "#ffffff", color, 1.8))
    p.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))


def fig03():
    w, h = 750, 430
    p = [header(w, h, "秩从 1 到 64，效果几乎是一条平线", "GPT-3 175B，WikiSQL / MNLI 验证准确率（论文表 6）")]
    rank_panel(p, 70, 120, 280, 200, "WikiSQL", WIKI, 67.5, 75.0, [68, 70, 72, 74])
    rank_panel(p, 400, 120, 280, 200, "MNLI-m", MNLI, 90.0, 92.0, [90.5, 91.0, 91.5, 92.0])
    p.append(text(375, 362, "秩 r", 12, MUTED, 400, "middle"))

    legend = [
        ("只调 Wq", GRAY, True),
        ("调 Wq + Wv", BLUE, False),
        ("调四个矩阵", ORANGE, False),
    ]
    lx = 128
    for name, color, dashed in legend:
        p.append(line(lx, 390, lx + 24, 390, color[0], 2.2, dashed=dashed))
        p.append(circle(lx + 12, 390, 3.2, "#ffffff", color[0], 1.8))
        p.append(text(lx + 32, 394, name, 11, BODY, 600))
        lx += 190

    p.append(footer("纵轴截断；增大秩没有覆盖更多有效子空间；Wq 单矩阵是例外", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "数据越少，LoRA 的相对优势越明显", "GPT-3 175B 在 MNLI 不同训练样本量下的验证准确率")]
    x0, y0, pw, ph = 80, 120, 620, 200
    ymin, ymax = 30, 95

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [40, 50, 60, 70, 80, 90]:
        p.append(line(x0, yy(t), x0 + pw, yy(t), GRID, 1))
        p.append(text(x0 - 8, yy(t) + 4, str(t), 10, MUTED, 400, "end"))

    groups = [
        ("100", [60.2, 37.6, 63.8]),
        ("1k", [85.8, 75.2, 85.6]),
        ("10k", [88.9, 79.5, 89.2]),
        ("392k", [89.5, 88.6, 91.7]),
    ]
    colors = [GRAY, ORANGE, BLUE]
    centers = [150, 280, 410, 540]
    bw, gap = 22, 4
    for (label, vals), cx in zip(groups, centers):
        total = 3 * bw + 2 * gap
        start = cx - total / 2
        for i, (v, color) in enumerate(zip(vals, colors)):
            bx = start + i * (bw + gap)
            top = yy(v)
            p.append(rect(bx, top, bw, y0 + ph - top, color[1], color[2], 4))
            p.append(text(bx + bw / 2, top - 6, f"{v:.1f}", 10, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 20, label, 12, BODY, 600, "middle"))

    p.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
    p.append(text(x0 + pw / 2, y0 + ph + 46, "训练样本数", 12, MUTED, 400, "middle"))

    legend = [("全量微调", GRAY), ("PrefixEmbed", ORANGE), ("LoRA", BLUE)]
    lx = 150
    for name, color in legend:
        p.append(rect(lx, 382, 16, 12, color[1], color[2], 3))
        p.append(text(lx + 24, 393, name, 11, BODY, 600))
        lx += 185

    p.append(footer("纵轴从 30 开始；100 条样本：LoRA 63.8，全量 60.2", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-lora-reparam": fig01,
        "fig02-adaptation-compare": fig02,
        "fig03-rank-sufficiency": fig03,
        "fig04-low-data": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
