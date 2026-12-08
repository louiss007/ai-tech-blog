#!/usr/bin/env python3
"""Generate the four diagrams for the ELMo paper-reading article.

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


def footer(note, y=422):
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
    """The biLM architecture: char CNN + two LSTM directions."""
    w, h = 750, 430
    p = [header(w, h, "ELMo 的 biLM 架构",
                "字符级 CNN 处理 OOV；两层 LSTM 分别从左右两侧建模")]

    # character input
    p.append(text(120, 108, "字符输入", 9.5, MUTED, 600, "middle"))
    for i, ch in enumerate("play"):
        p.append(pill(78 + i * 22, 116, 20, 20, ch, GRAY, 8))
    p.append(line(120, 136, 120, 154, LINE, 1.4, marker="arrow"))

    p.append(rect(40, 156, 160, 36, BLUE[1], BLUE[2], 7))
    p.append(text(120, 178, "Char CNN（2048 filters）", 8.5, BLUE[3], 600, "middle"))
    p.append(line(120, 192, 120, 208, LINE, 1.4, marker="arrow"))

    p.append(rect(40, 210, 160, 30, BLUE[1], BLUE[2], 7))
    p.append(text(120, 229, "2 × Highway", 9, BLUE[3], 600, "middle"))
    p.append(line(120, 240, 120, 256, LINE, 1.4, marker="arrow"))

    p.append(rect(50, 258, 140, 30, GRAY[1], GRAY[2], 7))
    p.append(text(120, 277, "x_k（512d）", 9.5, BODY, 600, "middle"))
    p.append(text(40, 302, "上下文无关", 8, MUTED, 400, "start"))

    # towers
    for cx, label, color, arrow in (
        (280, "Forward LSTM", BLUE, "arrow-blue"),
        (480, "Backward LSTM", ORANGE, "arrow-orange"),
    ):
        p.append(rect(cx - 35, 270, 70, 40, color[1], color[2], 7))
        p.append(text(cx, 289, "LSTM 1", 9.5, color[3], 600, "middle"))
        p.append(text(cx, 302, "4096 → 512", 7.5, MUTED, 400, "middle"))
        p.append(rect(cx - 35, 205, 70, 40, color[1], color[2], 7))
        p.append(text(cx, 224, "LSTM 2", 9.5, color[3], 600, "middle"))
        p.append(text(cx, 237, "4096 → 512", 7.5, MUTED, 400, "middle"))
        p.append(line(cx, 270, cx, 247, color[0], 1.5, marker=arrow))
        p.append(text(cx, 340, label, 10, color[3], 700, "middle"))

    # x_k bus to both towers
    p.append(line(120, 288, 120, 322, LINE, 1.4))
    p.append(line(120, 322, 280, 322, LINE, 1.4))
    p.append(line(280, 322, 280, 312, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(line(120, 322, 480, 322, LINE, 1.4))
    p.append(line(480, 322, 480, 312, ORANGE[0], 1.4, marker="arrow-orange"))

    # shared softmax
    p.append(rect(300, 102, 160, 40, GRAY[1], GRAY[2], 8))
    p.append(text(380, 120, "共享 Softmax", 10, BODY, 700, "middle"))
    p.append(text(380, 134, "预测下一词 / 上一词", 8, MUTED, 400, "middle"))
    p.append(line(280, 205, 325, 146, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(line(480, 205, 435, 146, ORANGE[0], 1.4, marker="arrow-orange"))

    p.append(text(380, 382, "前向和后向共享 token 表示与 Softmax", 9.5, BODY, 600, "middle"))
    p.append(text(380, 400, "LSTM 参数各自独立；残差连接：第 1 层 → 第 2 层", 8.5, MUTED, 400, "middle"))

    p.append(footer("训练目标：两个方向的对数似然之和；字符输入让 OOV 也能得到表示", 422))
    return "".join(p)


def fig02():
    """ELMo representation: layer weighting + task input."""
    w, h = 750, 430
    p = [header(w, h, "ELMo：把 2L+1 个向量加权成一个",
                "冻结 biLM；每个下游任务学习层权重 s_j 和缩放 γ")]

    rows = [
        (126, "h_0", "token 表示", "上下文无关", GRAY),
        (186, "h_1", "LSTM 第 1 层", "前向 ⊕ 后向", BLUE),
        (246, "h_2", "LSTM 第 2 层", "前向 ⊕ 后向", TEAL),
    ]
    for y, name, label, sub, color in rows:
        p.append(text(48, y + 20, name, 11, color[3], 700, "middle"))
        p.append(rect(78, y, 168, 36, color[1], color[2], 7))
        p.append(text(162, y + 15, label, 9.5, color[3], 600, "middle"))
        p.append(text(162, y + 29, sub, 7.5, MUTED, 400, "middle"))

    # arrows to weighted sum
    p.append(circle(340, 204, 30, BLUE[1], BLUE[2], 2))
    p.append(text(340, 202, "Σ s_j h_j", 9, BLUE[3], 700, "middle"))
    p.append(text(340, 216, "softmax", 7.5, MUTED, 400, "middle"))
    for label, sy in (("s_0", 144), ("s_1", 204), ("s_2", 264)):
        p.append(line(246, sy, 300, sy, LINE, 1.3))
        p.append(text(274, sy - 5, label, 8.5, MUTED, 600, "middle"))
    p.append(line(300, 144, 300, 264, LINE, 1.3))
    p.append(line(300, 204, 308, 204, BLUE[0], 1.5, marker="arrow-blue"))

    # gamma and ELMo vector
    p.append(line(370, 204, 430, 204, BLUE[0], 1.5, marker="arrow-blue"))
    p.append(rect(432, 184, 72, 40, ORANGE[1], ORANGE[2], 8))
    p.append(text(468, 202, "× γ", 11, ORANGE[3], 700, "middle"))
    p.append(text(468, 216, "任务缩放", 7, MUTED, 400, "middle"))
    p.append(line(504, 204, 540, 204, ORANGE[0], 1.5, marker="arrow-orange"))
    p.append(rect(542, 184, 180, 40, TEAL[1], TEAL[2], 8))
    p.append(text(632, 202, "ELMo_k", 10, TEAL[3], 700, "middle"))
    p.append(text(632, 216, "任务特定的上下文向量", 7.5, MUTED, 400, "middle"))

    p.append(line(632, 224, 632, 250, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(rect(542, 252, 180, 32, GRAY[1], GRAY[2], 7))
    p.append(text(632, 272, "拼接 [x_k ; ELMo_k]", 9.5, BODY, 600, "middle"))
    p.append(line(632, 284, 632, 308, LINE, 1.4, marker="arrow"))
    p.append(rect(562, 310, 140, 34, BLUE[1], BLUE[2], 7))
    p.append(text(632, 331, "下游任务模型", 9.5, BLUE[3], 600, "middle"))

    p.append(text(78, 320, "ELMo_k = γ · Σ s_j h_{k,j}", 11, INK, 700))
    p.append(text(78, 340, "j = 0 ... L", 8.5, MUTED, 400))
    p.append(text(78, 366, "s_j 是 softmax 归一化的层权重", 8.5, MUTED, 400))
    p.append(text(78, 382, "γ 是任务特定的标量缩放", 8.5, MUTED, 400))

    p.append(footer("L=2 时每个 token 有 2L+1=5 个向量；任务模型只学 s_j、γ 和自身参数", 422))
    return "".join(p)


RESULTS = [
    ("SQuAD（81.1→85.8）", 4.7, 24.9),
    ("SST-5（51.4→54.7）", 3.3, 6.8),
    ("SRL（81.4→84.6）", 3.2, 17.2),
    ("Coref（67.2→70.4）", 3.2, 9.8),
    ("NER（90.15→92.22）", 2.06, 21.0),
    ("SNLI（88.0→88.7）", 0.7, 5.8),
]


def fig03():
    """Absolute improvement on six tasks."""
    w, h = 750, 430
    p = [header(w, h, "六项任务：ELMo 的绝对提升",
                "相对各自的强基线；括号内是相对误差降低")]

    x0, x1 = 205, 620
    vmax = 5.5
    y0, row_h = 122, 44

    def xx(v):
        return x0 + v / vmax * (x1 - x0)

    for t in [0, 1, 2, 3, 4, 5]:
        x = xx(t)
        p.append(line(x, y0 - 8, x, y0 + len(RESULTS) * row_h, GRID, 1))
        p.append(text(x, y0 + len(RESULTS) * row_h + 16, str(t), 9, MUTED, 400, "middle"))

    for i, (label, value, rel) in enumerate(RESULTS):
        y = y0 + i * row_h
        p.append(text(x0 - 12, y + 4, label, 9.5, BODY, 600, "end"))
        end = xx(value)
        p.append(rect(x0, y - 10, end - x0, 20, TEAL[1], TEAL[2], 4))
        tag = f"+{value:.2f}".rstrip("0").rstrip(".") + f"（{rel:.1f}%）"
        p.append(text(end + 8, y + 4, tag, 9.5, TEAL[3], 700))

    p.append(footer("六项任务全部超过强基线；相对误差降低 5.8%–24.9%", 422))
    return "".join(p)


def fig04():
    """Layer-wise probing: WSD vs POS."""
    w, h = 750, 430
    p = [header(w, h, "哪一层学到了什么",
                "WSD 用第二层更好，POS 用第一层更好")]

    def panel(x, title, note, values, ymin, ymax, color_a, color_b):
        p.append(rect(x, 92, 330, 285, "#ffffff", GRID, 10))
        p.append(text(x + 165, 116, title, 11.5, INK, 700, "middle"))
        p.append(text(x + 165, 134, note, 8.5, MUTED, 400, "middle"))

        px0, py0, pw, ph = x + 46, 310, 250, 150

        def yy(v):
            return py0 - (v - ymin) / (ymax - ymin) * ph

        for t in range(int(ymin), int(ymax) + 1, 2):
            y = yy(t)
            p.append(line(px0, y, px0 + pw, y, GRID, 1))
            p.append(text(px0 - 8, y + 4, str(t), 8, MUTED, 400, "end"))

        centers = [px0 + 42, px0 + 86, px0 + 160, px0 + 204]
        bars = [
            (centers[0], values[0], color_a, "L1"),
            (centers[1], values[1], color_a, "L2"),
            (centers[2], values[2], color_b, "L1"),
            (centers[3], values[3], color_b, "L2"),
        ]
        for cx, value, color, tag in bars:
            top = yy(value)
            p.append(rect(cx - 18, top, 36, py0 - top, color[1], color[2], 4))
            p.append(text(cx, top - 6, f"{value:.1f}", 8.5, color[3], 700, "middle"))
            p.append(text(cx, py0 + 15, tag, 8, MUTED, 400, "middle"))

        p.append(text(px0 + 64, py0 + 34, "CoVe", 9, color_a[3], 600, "middle"))
        p.append(text(px0 + 182, py0 + 34, "biLM", 9, color_b[3], 600, "middle"))

    panel(20, "WSD（F1，越高越好）", "第二层 > 第一层（高层偏语义）",
          (59.4, 64.7, 67.4, 69.0), 55, 72, PURPLE, BLUE)
    panel(400, "POS（Acc，越高越好）", "第一层 > 第二层（低层偏语法）",
          (93.3, 92.8, 97.3, 96.8), 90, 99, PURPLE, TEAL)

    p.append(footer("biLM 两层都优于 CoVe；方向相反说明不同层承担不同信息", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-bilm-architecture": fig01,
        "fig02-elmo-representation": fig02,
        "fig03-six-tasks": fig03,
        "fig04-layer-probing": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
