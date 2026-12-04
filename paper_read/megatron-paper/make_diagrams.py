#!/usr/bin/env python3
"""Generate the five diagrams for the Megatron-LM paper-reading article.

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
        "一张 32GB 的 V100 装不下 8.3B",
        "按混合精度训练常见账本估算；不含激活，论文实际还用了 activation checkpointing",
    )]

    x0, y0, bh, max_gb = 130, 118, 44, 140
    scale = 560 / max_gb
    p.append(text(30, 112, "显存占用（GB）", 10.5, MUTED, 600))
    p.append(rect(x0, y0, 560, bh, "#f1f5f9", None, 6))

    segments = [
        (16.6, BLUE, "权重 16.6"),
        (16.6, TEAL, "梯度 16.6"),
        (99.6, ORANGE, "优化器状态 99.6"),
    ]
    x = x0
    for value, color, label in segments:
        width = value * scale
        p.append(rect(x, y0, width, bh, color[0], None, 4))
        p.append(text(x + width / 2, y0 + 27, label, 10.5, "#ffffff", 700, "middle"))
        x += width

    p.append(text(690, y0 - 8, "合计 132.8 GB", 12, ORANGE[3], 700, "end"))

    limit_x = x0 + 32 * scale
    p.append(line(limit_x, y0 - 12, limit_x, y0 + bh + 8, RED[0], 2, dashed=True))
    p.append(text(limit_x, y0 - 20, "V100 32GB", 11, RED[3], 700, "middle"))

    for tick in (0, 32, 64, 96, 128):
        tx = x0 + tick * scale
        p.append(text(tx, y0 + bh + 24, str(tick), 9.5, MUTED, 400, "middle"))

    cards = [
        (30, "数据并行", "复制完整模型", GRAY, [
            "切 batch",
            "每卡模型状态不变",
            "解决吞吐，不解决容量",
        ]),
        (265, "流水并行", "按层切分", PURPLE, [
            "micro-batch 填流水",
            "有流水线气泡",
            "每层仍要装得下",
        ]),
        (500, "层内并行（本文）", "切一层内的 GEMM", BLUE, [
            "每层 4 次 all-reduce",
            "每卡约 1B 参数",
            "32GB 才装得下",
        ]),
    ]
    for cx, title, big, color, notes in cards:
        p.append(rect(cx, 236, 220, 142, color[1], color[2], 12))
        p.append(rect(cx, 236, 220, 6, color[0], None, 3))
        p.append(text(cx + 14, 263, title, 12, color[3], 700))
        p.append(text(cx + 14, 291, big, 16, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(cx + 14, 315 + i * 17, note, 9.8, BODY, 400))

    p.append(footer("8.3B / 8 ≈ 1.04B 参数/卡；按 16 字节/参数约 16.6GB，32GB 才留得出激活空间", 418))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "MLP：列切 + 行切，只在末尾同步",
        "第一层按列切，GeLU 本地做；第二层按行切，部分和最后 all-reduce",
    )]

    p.append(text(30, 140, "GPU 0", 12, BLUE[3], 700))
    p.append(text(30, 280, "GPU 1", 12, TEAL[3], 700))

    for lane_y, suffix, color in ((115, "1", BLUE), (255, "2", TEAL)):
        boxes = [
            (80, 50, "X", GRAY),
            (160, 75, f"A{suffix}", color),
            (265, 62, "GeLU", ORANGE),
            (357, 62, f"Y{suffix}", color),
            (449, 75, f"B{suffix}", color),
            (554, 62, f"Z{suffix}", GRAY),
        ]
        for bx, bw, label, c in boxes:
            fill = c[1] if label not in ("GeLU",) else ORANGE[1]
            stroke = c[2] if label not in ("GeLU",) else ORANGE[2]
            p.append(rect(bx, lane_y, bw, 40, fill, stroke, 7))
            p.append(text(bx + bw / 2, lane_y + 25, label, 12, c[3], 700, "middle"))
        p.append(text(197, lane_y - 8, "列并行", 9.5, BLUE[0], 600, "middle"))
        p.append(text(486, lane_y - 8, "行并行", 9.5, TEAL[0], 600, "middle"))

        p.append(line(130, lane_y + 20, 160, lane_y + 20, LINE, 1.8, marker="arrow"))
        p.append(line(235, lane_y + 20, 265, lane_y + 20, LINE, 1.8, marker="arrow"))
        p.append(line(327, lane_y + 20, 357, lane_y + 20, LINE, 1.8, marker="arrow"))
        p.append(line(419, lane_y + 20, 449, lane_y + 20, LINE, 1.8, marker="arrow"))
        p.append(line(524, lane_y + 20, 554, lane_y + 20, LINE, 1.8, marker="arrow"))

    p.append(rect(640, 185, 82, 58, BLUE[1], BLUE[2], 9))
    p.append(text(681, 209, "all-reduce", 9.5, BLUE[3], 700, "middle"))
    p.append(text(681, 228, "Z1 + Z2", 11, BLUE[3], 700, "middle"))
    p.append(line(616, 135, 640, 198, LINE, 1.8, marker="arrow"))
    p.append(line(616, 275, 640, 230, LINE, 1.8, marker="arrow"))
    p.append(text(681, 267, "Z", 16, INK, 700, "middle"))

    p.append(dashed_rect(250, 96, 92, 218, ORANGE[2], 10))
    p.append(text(296, 218, "GeLU 前", 9.5, ORANGE[3], 600, "middle"))
    p.append(text(296, 232, "不需要同步", 9.5, ORANGE[3], 600, "middle"))

    p.append(text(30, 358, "第一层：H → 4H，按列切，每卡算一半列", 10.5, BODY, 500))
    p.append(text(30, 378, "第二层：4H → H，按行切，每卡算一半行后求和", 10.5, BODY, 500))
    p.append(footer("all-reduce 的通信量是 b×s×H，而不是 b×s×4H；整个 MLP 块只在末尾同步一次", 418))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "自注意力按头切，每层 4 次 all-reduce",
        "Q/K/V 列并行 → 每个头本地 attention → 输出投影行并行",
    )]

    p.append(text(30, 104, "自注意力块：按头切", 12, BLUE[3], 700))

    p.append(rect(45, 120, 50, 36, GRAY[1], GRAY[2], 7))
    p.append(text(70, 143, "X", 12, GRAY[3], 700, "middle"))

    p.append(rect(125, 112, 95, 52, BLUE[1], BLUE[2], 8))
    p.append(text(172, 134, "Q/K/V 投影", 10.5, BLUE[3], 700, "middle"))
    p.append(text(172, 151, "按头列切", 9.5, BODY, 500, "middle"))

    p.append(rect(250, 104, 112, 44, TEAL[1], TEAL[2], 8))
    p.append(text(306, 122, "GPU 0：头 0–1", 9.8, TEAL[3], 700, "middle"))
    p.append(text(306, 139, "本地 attention", 9.2, BODY, 500, "middle"))

    p.append(rect(250, 160, 112, 44, ORANGE[1], ORANGE[2], 8))
    p.append(text(306, 178, "GPU 1：头 2–3", 9.8, ORANGE[3], 700, "middle"))
    p.append(text(306, 195, "本地 attention", 9.2, BODY, 500, "middle"))

    p.append(rect(400, 125, 105, 52, TEAL[1], TEAL[2], 8))
    p.append(text(452, 147, "输出投影", 10.5, TEAL[3], 700, "middle"))
    p.append(text(452, 164, "按行切", 9.5, BODY, 500, "middle"))

    p.append(rect(540, 128, 88, 46, BLUE[1], BLUE[2], 8))
    p.append(text(584, 148, "all-reduce", 9.5, BLUE[3], 700, "middle"))
    p.append(text(584, 164, "求和", 9.2, BODY, 500, "middle"))

    p.append(line(95, 138, 125, 138, LINE, 1.8, marker="arrow"))
    p.append(line(220, 130, 250, 126, LINE, 1.8, marker="arrow"))
    p.append(line(220, 146, 250, 182, LINE, 1.8, marker="arrow"))
    p.append(line(362, 126, 400, 145, LINE, 1.8, marker="arrow"))
    p.append(line(362, 182, 400, 160, LINE, 1.8, marker="arrow"))
    p.append(line(505, 151, 540, 151, LINE, 1.8, marker="arrow"))
    p.append(text(660, 156, "Z", 16, INK, 700, "middle"))

    p.append(text(306, 222, "头与头之间没有交互，softmax 在头内完成", 9.5, MUTED, 400, "middle"))

    p.append(text(30, 253, "一个 Transformer 层的 4 次通信", 12, INK, 700))
    pills = [
        (30, "① 前向 g", "自注意力", TEAL),
        (190, "② 前向 g", "MLP", TEAL),
        (350, "③ 反向 f", "MLP", BLUE),
        (510, "④ 反向 f", "自注意力", BLUE),
    ]
    for px, label, where, color in pills:
        p.append(rect(px, 266, 150, 56, color[1], color[2], 9))
        p.append(text(px + 12, 288, label, 10.5, color[3], 700))
        p.append(text(px + 12, 308, where, 11, BODY, 600))
    for px in (180, 340, 500):
        p.append(line(px, 294, px + 10, 294, LINE, 1.8, marker="arrow"))

    p.append(text(105, 344, "前向", 10, TEAL[3], 700, "middle"))
    p.append(text(435, 344, "反向", 10, BLUE[3], 700, "middle"))
    p.append(text(375, 370, "通信集中在每个子块末尾，不是每个算子都同步", 10, MUTED, 400, "middle"))

    p.append(footer("每层前向 2 次、反向 2 次 all-reduce；8.3B 的 8 路并行下，这些通信都在 NVSwitch 内完成", 418))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "扩展效率：77%、74% 与 76%",
        "弱扩展保持每卡工作量；强扩展固定 1.2B 模型和 batch 8",
    )]

    p.append(text(30, 104, "弱扩展效率", 11, INK, 700))
    x0, bar_max = 170, 330
    y0, step, bh = 116, 32, 18
    rows = [
        ("1 卡 · MP", 100, BLUE),
        ("2 卡 · MP", 82, BLUE),
        ("4 卡 · MP", 77, BLUE),
        ("8 卡 · MP", 77, BLUE),
        ("64 卡 · MP+DP", 96, TEAL),
        ("128 卡 · MP+DP", 95, TEAL),
        ("256 卡 · MP+DP", 83, TEAL),
        ("512 卡 · MP+DP", 74, TEAL),
    ]
    for pct in (0, 25, 50, 75, 100):
        gx = x0 + bar_max * pct / 100
        p.append(line(gx, 108, gx, 356, GRID, 1))
        p.append(text(gx, 374, f"{pct}%", 8.8, MUTED, 400, "middle"))

    for i, (label, pct, color) in enumerate(rows):
        y = y0 + i * step
        p.append(text(30, y + 13, label, 9.8, BODY, 600))
        p.append(rect(x0, y, bar_max, bh, "#f1f5f9", None, 4))
        p.append(rect(x0, y, bar_max * pct / 100, bh, color[0], None, 4))
        p.append(text(x0 + bar_max * pct / 100 + 7, y + 13, f"{pct}%", 9.5, color[3], 700))

    p.append(rect(540, 104, 182, 250, "#f8fafc", "#e2e8f0", 12))
    p.append(text(558, 130, "76% 怎么算", 12, INK, 700))
    p.append(text(558, 160, "39 TFLOPS × 512", 10.5, BODY, 600))
    p.append(text(558, 182, "= 19.97 PFLOPS", 10.5, BODY, 600))
    p.append(text(558, 210, "15.1 / 19.97", 11, BLUE[3], 700))
    p.append(text(558, 232, "≈ 75.6% → 76%", 12, BLUE[3], 700))
    p.append(line(558, 246, 704, 246, GRID, 1.2))
    p.append(text(558, 270, "强扩展（1.2B）", 10.5, INK, 700))
    p.append(text(558, 292, "1→1.00×  2→1.64×", 9.8, BODY, 500))
    p.append(text(558, 312, "4→2.34×  8→2.98×", 9.8, BODY, 500))
    p.append(text(558, 334, "batch 固定 8", 9.2, MUTED, 400))

    p.append(footer("8 卡模型并行 77%；512 卡模型+数据 74%；整个应用 15.1 PFLOPS ≈ 76%", 418))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(
        w, h,
        "BERT：LayerNorm 的位置决定能不能继续 scale",
        "post-LN 在 752M 出现尖峰；pre-LN 保持稳定",
    )]

    p.append(text(45, 100, "(a) 原始 BERT：post-LN", 10.5, RED[3], 700))
    p.append(text(275, 100, "(b) Megatron：pre-LN", 10.5, BLUE[3], 700))

    post = ["Input", "Self-Attention", "Add", "LayerNorm", "MLP", "Add", "LayerNorm", "Output"]
    pre = ["Input", "LayerNorm", "Self-Attention", "Add", "LayerNorm", "MLP", "Add", "Output"]

    for x, labels, color in ((45, post, RED), (275, pre, BLUE)):
        for i, label in enumerate(labels):
            y = 112 + i * 29
            is_ln = label == "LayerNorm"
            fill = color[1] if is_ln else GRAY[1]
            stroke = color[2] if is_ln else GRAY[2]
            p.append(rect(x, y, 165, 22, fill, stroke, 5))
            p.append(text(x + 82.5, y + 15, label, 9.8, color[3] if is_ln else GRAY[3], 600, "middle"))
            if i < len(labels) - 1:
                p.append(line(x + 82.5, y + 22, x + 82.5, y + 27, LINE, 1.4, marker="arrow"))

    ax_x0, ax_y0, ax_x1, ax_y1 = 500, 310, 700, 145
    p.append(line(ax_x0, ax_y1, ax_x0, ax_y0, LINE, 1.4))
    p.append(line(ax_x0, ax_y0, ax_x1, ax_y0, LINE, 1.4))
    p.append(text(700, 326, "迭代", 9.2, MUTED, 400, "middle"))

    p.append(line(500, 108, 518, 108, GRAY[0], 2))
    p.append(text(524, 112, "336M", 8.8, MUTED, 500))
    p.append(line(570, 108, 588, 108, BLUE[0], 2))
    p.append(text(594, 112, "752M pre-LN", 8.8, BLUE[3], 500))
    p.append(line(500, 126, 518, 126, RED[0], 2))
    p.append(text(524, 130, "752M post-LN", 8.8, RED[3], 500))

    p.append(polyline("500,278 540,262 580,252 620,246 660,242 700,240", GRAY[0], 2))
    p.append(polyline("500,262 540,230 580,208 620,198 660,194 700,192", BLUE[0], 2))
    p.append(polyline("500,268 530,258 550,242 565,155 580,148 600,248 630,262 700,258", RED[0], 2))
    p.append(text(612, 172, "尖峰", 9, RED[3], 700, "middle"))

    p.append(footer("336M 两者都能训；752M 时 post-LN 不稳定，pre-LN 损失更低、更平滑", 418))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-memory": fig01,
        "fig02-mlp": fig02,
        "fig03-attention": fig03,
        "fig04-scaling": fig04,
        "fig05-bert-ln": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
