#!/usr/bin/env python3
"""Generate the five diagrams for the ZeRO paper-reading article.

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")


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


def dashed_rect(x, y, w, h, stroke=LINE, rx=8):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="none" stroke="{stroke}" stroke-width="1.5" '
        f'stroke-dasharray="5 4"/>'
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


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(
        w, h,
        "16 字节/参数：模型状态只是第一层",
        "1.5B GPT-2：权重 3GB，模型状态 24GB，激活 60GB；32GB 的 V100 装不下",
    )]

    x0, x1 = 70, 710
    max_gb = 90
    scale = (x1 - x0) / max_gb

    def gx(gb):
        return x0 + gb * scale

    # axis
    p.append(line(x0, 330, x1, 330, LINE, 1.2))
    for tick in (0, 16, 32, 48, 64, 80):
        tx = gx(tick)
        p.append(line(tx, 330, tx, 336, LINE, 1.2))
        p.append(text(tx, 350, str(tick), 9.5, MUTED, 400, "middle"))
    p.append(text(720, 350, "GB", 9.5, MUTED, 400, "end"))

    # 32GB limit
    limit_x = gx(32)
    p.append(line(limit_x, 100, limit_x, 330, RED[0], 1.8, dashed=True))
    p.append(text(limit_x, 94, "V100 32GB", 10.5, RED[3], 700, "middle"))

    # model states
    y = 112
    p.append(text(x0, y - 7, "模型状态：16Ψ = 24GB", 11, INK, 700))
    segs = [
        (6, BLUE, "6GB"),
        (18, ORANGE, "优化器 18GB"),
    ]
    x = x0
    for value, color, label in segs:
        width = value * scale
        p.append(rect(x, y, width, 34, color[0], None, 4))
        p.append(text(x + width / 2, y + 22, label, 9.5, "#ffffff", 700, "middle"))
        x += width
    p.append(text(gx(24) + 8, y + 22, "24GB", 11, ORANGE[3], 700))

    # activations
    y = 186
    p.append(text(x0, y - 7, "激活：60GB（batch 32，seq 1K）", 11, INK, 700))
    p.append(rect(x0, y, 60 * scale, 34, PURPLE[0], None, 4))
    p.append(text(gx(30), y + 22, "60GB", 11, "#ffffff", 700, "middle"))
    p.append(rect(x0, y + 7, 8 * scale, 20, "none", "#ffffff", 4))
    p.append(text(gx(8) + 6, y + 22, "checkpoint 后约 8GB", 9, "#ffffff", 600))

    # temporary buffer
    y = 260
    p.append(text(x0, y - 7, "临时缓冲：1.5B 的 fp32 扁平缓冲 6GB", 11, INK, 700))
    p.append(rect(x0, y, 6 * scale, 34, GRAY[0], None, 4))
    p.append(text(gx(6) + 8, y + 22, "6GB", 10.5, GRAY[3], 700))

    # legend
    p.append(rect(70, 370, 12, 12, BLUE[0], None, 3))
    p.append(text(88, 380, "fp16 权重 + 梯度", 9.5, BODY, 500))
    p.append(rect(170, 370, 12, 12, ORANGE[0], None, 3))
    p.append(text(188, 380, "fp32 主权重 + Adam m/v", 9.5, BODY, 500))
    p.append(rect(360, 370, 12, 12, PURPLE[0], None, 3))
    p.append(text(378, 380, "激活", 9.5, BODY, 500))
    p.append(rect(430, 370, 12, 12, GRAY[0], None, 3))
    p.append(text(448, 380, "临时缓冲", 9.5, BODY, 500))
    p.append(text(560, 380, "各项非同一时刻简单相加", 9, MUTED, 400))

    p.append(footer("16Ψ 是混合精度 Adam 的账本；1.5B × 16 = 24GB，1T × 16 = 16TB；残差内存另算", 410))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "ZeRO-DP：三级切分，4x / 8x / Nd",
        "每一级只切一种模型状态；通信从 2Ψ 到 3Ψ",
    )]

    cols = [
        (110, "Pos", "切优化器状态", ORANGE),
        (320, "Pos+g", "再切梯度", TEAL),
        (530, "Pos+g+p", "再切参数", BLUE),
    ]
    for cx, name, sub, color in cols:
        p.append(rect(cx, 98, 190, 42, color[1], color[2], 9))
        p.append(text(cx + 95, 117, name, 14, color[3], 700, "middle"))
        p.append(text(cx + 95, 134, sub, 9.8, BODY, 500, "middle"))

    rows = [
        ("参数", "完整", "完整", "1/Nd", BLUE),
        ("梯度", "完整", "1/Nd", "1/Nd", TEAL),
        ("优化器状态", "1/Nd", "1/Nd", "1/Nd", ORANGE),
        ("通信", "2Ψ", "2Ψ", "3Ψ", PURPLE),
    ]
    y0, rh, gap = 152, 38, 8
    for i, (label, a, b, c, color) in enumerate(rows):
        y = y0 + i * (rh + gap)
        p.append(text(30, y + 24, label, 9.2, MUTED, 600))
        for cx, value in ((110, a), (320, b), (530, c)):
            is_full = value == "完整"
            fill = GRAY[1] if is_full else color[1]
            stroke = GRAY[2] if is_full else color[2]
            p.append(rect(cx, y, 190, rh, fill, stroke, 7))
            p.append(text(cx + 10, y + 24, value, 12, GRAY[3] if is_full else color[3], 700))
            if is_full:
                right = "每卡复制"
            elif label == "通信":
                right = "相对 DP"
            else:
                right = "按 DP 切"
            p.append(text(cx + 180, y + 24, right, 8.5, MUTED if is_full else color[3], 500, "end"))

    p.append(text(30, 360, "每卡模型状态：16Ψ → 4Ψ → 2Ψ → 16Ψ/Nd", 13, INK, 700))
    p.append(text(30, 382, "7.5B，Nd=64：120GB → 31.4GB → 16.6GB → 1.88GB", 12, BODY, 600))
    p.append(footer("“完整”表示每卡仍保存一份；Pos/Pg 通信与 DP 相同，Pp 只多 1Ψ（1.5x）", 410))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "同一套切分，三个模型规模",
        "每卡模型状态；括号内是 DP 度数；蓝色表示能装进 32GB",
    )]

    panels = [
        (105, "7.5B · Nd=64", [
            ("DP", 120, "120GB", False),
            ("Pos", 31.4, "31.4GB", True),
            ("Pos+g", 16.6, "16.6GB", True),
            ("Pos+g+p", 1.88, "1.88GB", True),
        ]),
        (210, "128B · Nd=64", [
            ("DP", 2048, "2048GB", False),
            ("Pos", 536, "536GB", False),
            ("Pos+g", 284, "284GB", False),
            ("Pos+g+p", 32, "32GB", True),
        ]),
        (315, "1T · Nd=1024", [
            ("DP", 16000, "16TB", False),
            ("Pos", 4011, "4011GB", False),
            ("Pos+g", 2013, "2013GB", False),
            ("Pos+g+p", 15.6, "15.6GB", True),
        ]),
    ]

    x0, bar_w = 230, 360
    for top, title, rows in panels:
        p.append(text(30, top + 10, title, 11, INK, 700))
        max_value = rows[0][1]
        for i, (stage, value, label, fits) in enumerate(rows):
            y = top + 22 + i * 19
            p.append(text(150, y + 10, stage, 8.8, MUTED, 500, "end"))
            width = max(6, bar_w * value / max_value)
            color = BLUE if fits else GRAY
            p.append(rect(x0, y, width, 12, color[0], None, 3))
            p.append(text(x0 + width + 6, y + 10, label, 9, color[3], 700))

    p.append(footer("表 1 的数字；只算模型状态，不含激活、临时缓冲和碎片；32GB 是 V100 的容量", 418))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "通信账：2Ψ、2Ψ、3Ψ",
        "标准 DP 的 all-reduce 也是 2Ψ；Pp 把参数按需 all-gather，才多出 1Ψ",
    )]

    rows = [
        ("标准 DP", 2, "all-reduce = reduce-scatter Ψ + all-gather Ψ", GRAY),
        ("Pos", 2, "梯度 reduce-scatter Ψ + 参数 all-gather Ψ", ORANGE),
        ("Pos+g", 2, "梯度 reduce-scatter Ψ + 参数 all-gather Ψ", TEAL),
        ("Pos+g+p", 3, "前向 all-gather Ψ + 反向 all-gather Ψ + 梯度 reduce-scatter Ψ", BLUE),
    ]
    x0, max_w = 170, 330
    y0, step, bh = 112, 44, 22
    for i, (label, value, note, color) in enumerate(rows):
        y = y0 + i * step
        p.append(text(30, y + 16, label, 10.5, BODY, 700))
        p.append(rect(x0, y, max_w, bh, "#f1f5f9", None, 4))
        width = max_w * value / 3
        p.append(rect(x0, y, width, bh, color[0], None, 4))
        p.append(text(x0 + width + 7, y + 16, f"{value}Ψ", 10.5, color[3], 700))
        p.append(text(30, y + 34, note, 8.5, MUTED, 400))

    p.append(rect(30, 306, 690, 66, PURPLE[1], PURPLE[2], 10))
    p.append(text(44, 328, "ZeRO-R 的 Pa：每层 MP 通信 12×S×H，Pa 只加 1×S×H", 10.5, PURPLE[3], 700))
    p.append(text(44, 350, "约为 MP 通信的 1/12 ≈ 8.3%；换来激活检查点按 MP 度数切分，可把 batch 放大最多 16 倍", 9.5, BODY, 500))
    p.append(footer("通信量按带宽 bound 计；1.5x 是字节数，不是端到端时间；all-gather/reduce-scatter 可与计算重叠", 410))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(
        w, h,
        "从 1.5B 到 1T：实测与推算",
        "蓝色为论文实测；紫色虚线为 1024 卡上的可行性分析",
    )]

    x0, x1 = 190, 690
    decades = 3.0
    span = x1 - x0

    def gx(billions):
        return x0 + math.log10(billions) / decades * span

    p.append(line(x0, 330, x1, 330, LINE, 1.2))
    for tick, label in ((1, "1B"), (10, "10B"), (100, "100B"), (1000, "1T")):
        tx = gx(tick)
        p.append(line(tx, 330, tx, 336, LINE, 1.2))
        p.append(text(tx, 350, label, 9.5, MUTED, 400, "middle"))

    rows = [
        ("1.4B", "DDP 在 32GB 上 OOM", RED, False, 112),
        ("13B", "无 MP，128 GPU", BLUE, False, 148),
        ("17B", "Turing-NLG", BLUE, False, 184),
        ("100B", "400 GPU，15 PFLOPS", BLUE, False, 220),
        ("170B", "400 GPU，MP=16", BLUE, False, 256),
        ("1T", "分析：1024 GPU，16GB/卡", PURPLE, True, 292),
    ]
    for label, note, color, projected, y in rows:
        value = 1000 if label == "1T" else float(label.rstrip("B"))
        end = gx(value)
        p.append(text(30, y + 5, label, 11, color[3], 700))
        p.append(text(30, y + 21, note, 8.8, MUTED, 400))
        p.append(line(x0, y, end, y, color[0], 3, dashed=projected))
        if projected:
            p.append(rect(end - 5, y - 5, 10, 10, "#ffffff", color[0], 3))
        else:
            p.append(rect(end - 4, y - 4, 8, 8, color[0], None, 2))

    p.append(text(190, 100, "模型规模（对数轴）", 9, MUTED, 500))
    p.append(rect(540, 90, 14, 8, BLUE[0], None, 2))
    p.append(text(560, 98, "实测", 9, BLUE[3], 600))
    p.append(line(600, 94, 620, 94, PURPLE[0], 2, dashed=True))
    p.append(text(626, 98, "推算", 9, PURPLE[3], 600))

    p.append(footer("170B 是 ZeRO-100B + MP 的实测；1T 只做了显存与通信分析，训练时间仍超过一年", 410))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-memory": fig01,
        "fig02-stages": fig02,
        "fig03-ledger": fig03,
        "fig04-comm": fig04,
        "fig05-ladder": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
