#!/usr/bin/env python3
"""Generate the nine diagrams for the mixed precision article.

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
        rect(x, y, width, 24, color[1], color[2], rx=12)
        + text(x + width / 2, y + 16, label, 10.5, color[3], 600, "middle")
    )


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 640
    p = [header(
        w, h,
        "一次混合精度训练迭代：FP16 干活，FP32 记账",
        "论文 Figure 1 的重新绘制：三个补丁分别作用在三个位置",
    )]

    # main loop
    p.append(rect(45, 115, 200, 60, BLUE[1], BLUE[2], rx=10))
    p.append(text(145, 141, "① FP32 主权重", 13, BLUE[3], 700, "middle"))
    p.append(text(145, 162, "优化器在这里累加更新", 9.5, BODY, 500, "middle"))

    p.append(rect(285, 115, 150, 60, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(360, 141, "cast → FP16", 12, INK, 700, "middle"))
    p.append(text(360, 162, "每步一份工作副本", 9.5, MUTED, 400, "middle"))

    p.append(rect(475, 108, 230, 74, TEAL[1], TEAL[2], rx=10))
    p.append(text(590, 134, "前向 FWD", 12.5, TEAL[3], 700, "middle"))
    p.append(text(590, 155, "FP16 权重 / 激活", 9.5, BODY, 500, "middle"))
    p.append(text(590, 174, "③ 矩阵乘 FP32 累加", 9.5, TEAL[3], 600, "middle"))

    p.append(rect(475, 225, 230, 62, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(590, 251, "损失 × S", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(590, 271, "② loss scaling", 9.5, ORANGE[3], 600, "middle"))

    p.append(rect(255, 225, 180, 62, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(345, 251, "反向 BWD", 12.5, PURPLE[3], 700, "middle"))
    p.append(text(345, 271, "FP16 梯度", 9.5, BODY, 500, "middle"))

    p.append(rect(255, 330, 180, 62, GREEN[1], GREEN[2], rx=10))
    p.append(text(345, 356, "unscale / S", 12.5, GREEN[3], 700, "middle"))
    p.append(text(345, 376, "FP32 优化器更新", 9.5, BODY, 500, "middle"))

    p.append(line(245, 145, 283, 145, GRAY[0], 2, marker="arrow-gray"))
    p.append(line(435, 145, 473, 145, GRAY[0], 2, marker="arrow-gray"))
    p.append(line(590, 182, 590, 223, GRAY[0], 2, marker="arrow-gray"))
    p.append(line(475, 256, 437, 256, GRAY[0], 2, marker="arrow-gray"))
    p.append(line(345, 287, 345, 328, GRAY[0], 2, marker="arrow-gray"))
    p.append(polyline([(255, 361), (160, 361), (160, 177)], GRAY[0], 2, marker="arrow-gray"))
    p.append(text(168, 395, "FP32 更新", 9.5, MUTED, 400))

    # three patch cards
    cards = [
        (40, BLUE, "① 主权重", "小更新 < 2^-24", "在 FP32 里累加", "否则更新被吃掉"),
        (270, ORANGE, "② loss scaling", "小梯度 < 2^-24", "先乘 S，再除回", "否则下溢成 0"),
        (500, TEAL, "③ FP32 累加", "长归约舍入误差", "乘 FP16，加 FP32", "否则越加越偏"),
    ]
    for x, color, title, l2, l3, l4 in cards:
        p.append(rect(x, 430, 210, 132, color[1], color[2], rx=10))
        p.append(text(x + 105, 456, title, 12, color[3], 700, "middle"))
        p.append(text(x + 105, 482, l2, 9.5, BODY, 500, "middle"))
        p.append(text(x + 105, 504, l3, 10.5, color[3], 600, "middle"))
        p.append(text(x + 105, 526, l4, 9.5, MUTED, 400, "middle"))

    p.append(rect(40, 578, 670, 30, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 598, "三个补丁互不替代：主权重管更新，loss scaling 管梯度，FP32 累加管归约", 10, BODY, 500, "middle"))

    p.append(footer("来源：论文 §3、Figure 1；图中流程为训练迭代的简化，归约与点积的精度细节见 §5。", 628))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 620
    p = [header(
        w, h,
        "FP16 的账本：范围与精度是两件事",
        "1 位符号、5 位指数、10 位尾数；范围窄，但尾数不算少",
    )]

    # bit bars (14 px per bit)
    x0 = 100
    bw = 14
    bars = [
        ("FP32", 1, 8, 23, 100),
        ("FP16", 1, 5, 10, 160),
        ("BF16（之后）", 1, 8, 7, 220),
    ]
    for name, s, e, m, y in bars:
        p.append(text(30, y + 20, name, 11, INK, 700))
        total = s + e + m
        p.append(rect(x0, y, s * bw, 30, GRAY[2], GRAY[0], rx=3))
        p.append(rect(x0 + s * bw, y, e * bw, 30, BLUE[2], BLUE[0], rx=3))
        p.append(rect(x0 + (s + e) * bw, y, m * bw, 30, TEAL[2], TEAL[0], rx=3))
        p.append(text(x0 + s * bw / 2, y + 20, "S", 9, GRAY[3], 700, "middle"))
        p.append(text(x0 + s * bw + e * bw / 2, y + 20, f"E{e}", 9, BLUE[3], 700, "middle"))
        p.append(text(x0 + (s + e) * bw + m * bw / 2, y + 20, f"M{m}", 9, TEAL[3], 700, "middle"))
        p.append(text(x0 + total * bw + 12, y + 20, f"{total} bit", 9.5, MUTED, 400))

    p.append(text(600, 105, "指数位决定范围", 11, INK, 700))
    p.append(text(600, 126, "尾数位决定精度", 11, INK, 700))
    p.append(text(600, 152, "FP16：5 位指数", 9.5, MUTED, 400))
    p.append(text(600, 170, "约 3 位十进制精度", 9.5, MUTED, 400))

    # three failure cards
    cards = [
        (40, RED, "范围太窄：下溢", "小于 2^-24 的值 → 0", "补丁：loss scaling", "把梯度整体乘 S"),
        (270, ORANGE, "尾数太短：更新丢失", "权重 / 更新 ≥ 2048", "补丁：FP32 主权重", "更新在 FP32 里累加"),
        (500, PURPLE, "累加会舍入", "长归约越加越偏", "补丁：FP32 累加", "乘 FP16，加 FP32"),
    ]
    for x, color, title, l2, l3, l4 in cards:
        p.append(rect(x, 300, 210, 132, color[1], color[2], rx=10))
        p.append(text(x + 105, 326, title, 11.5, color[3], 700, "middle"))
        p.append(text(x + 105, 352, l2, 9.5, BODY, 500, "middle"))
        p.append(text(x + 105, 378, l3, 10.5, color[3], 600, "middle"))
        p.append(text(x + 105, 400, l4, 9.5, MUTED, 400, "middle"))

    p.append(rect(40, 456, 670, 66, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 480, "范围问题表现为下溢或上溢；精度问题表现为舍入。", 11, INK, 700, "middle"))
    p.append(text(375, 502, "三个补丁分别处理：梯度缩放、主权重、FP32 累加。", 11, BODY, 500, "middle"))

    p.append(footer("来源：论文 §3；FP16 指数偏置为 15，正规数指数范围 [-14,15]；BF16 为论文之后的对照格式。", 586))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 620
    p = [header(
        w, h,
        "第一道坎：小更新被大权重吃掉",
        "FP16 只有 11 位有效数字；权重 / 更新 ≥ 2048 时，更新可能直接消失",
    )]

    # left: two mechanisms
    p.append(rect(40, 95, 350, 320, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(56, 122, "两种消失方式", 12, INK, 700))

    p.append(rect(55, 138, 320, 112, RED[1], RED[2], rx=8))
    p.append(text(70, 164, "① 更新本身太小", 12, RED[3], 700))
    p.append(text(70, 188, "梯度 × 学习率 < 2^-24 → 0", 10, BODY, 500))
    p.append(text(70, 210, "论文统计：约 5% 权重梯度", 9.5, MUTED, 400))
    p.append(text(70, 228, "指数小于 -24", 9.5, MUTED, 400))

    p.append(rect(55, 264, 320, 136, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(70, 290, "② 更新加不进权重", 12, ORANGE[3], 700))
    p.append(text(70, 314, "权重 / 更新 ≥ 2048", 10, BODY, 500))
    p.append(text(70, 336, "11 位有效数字要右移 11 位", 10, BODY, 500))
    p.append(text(70, 358, "掉出 10 位尾数；2048 倍时", 9.5, MUTED, 400))
    p.append(text(70, 376, "还可能靠舍入救回，更大就归零", 9.5, MUTED, 400))

    # right: Mandarin experiment
    p.append(rect(410, 95, 300, 320, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(426, 122, "普通话语音（800 小时，20 epoch）", 10.5, INK, 700))

    p.append(text(426, 154, "FP32 主权重 + FP16 前后向", 10, GREEN[3], 600))
    p.append(rect(426, 162, 260, 24, GREEN[1], GREEN[2], rx=4))
    p.append(rect(426, 162, 8, 24, GREEN[0], None, rx=4))
    p.append(text(442, 179, "与 FP32 基线重合", 9.5, GREEN[3], 600))

    p.append(text(426, 222, "直接更新 FP16 权重", 10, RED[3], 600))
    p.append(rect(426, 230, 260, 24, "#f8fafc", "#e2e8f0", rx=4))
    p.append(rect(426, 230, 208, 24, RED[2], RED[0], rx=4))
    p.append(text(442, 247, "80% 相对精度损失", 9.5, RED[3], 700))

    p.append(text(426, 286, "80% 是相对精度损失，", 9, MUTED, 400))
    p.append(text(426, 302, "不是准确率掉 80 个百分点", 9, MUTED, 400))
    p.append(text(426, 330, "Figure 2a 的三条曲线：", 9, MUTED, 400))
    p.append(text(426, 346, "FP32 / 伪 FP16 + 主权重 / 伪 FP16", 9, MUTED, 400))

    # bottom: memory chips
    chips = [
        ("权重", "4 → 6 B", "+50%", BLUE),
        ("梯度", "4 → 2 B", "−50%", TEAL),
        ("激活", "4 → 2 B", "−50%", GREEN),
        ("整体", "约减半", "激活主导", ORANGE),
    ]
    x = 40
    for name, value, note, color in chips:
        p.append(rect(x, 444, 155, 62, color[1], color[2], rx=8))
        p.append(text(x + 77, 466, name, 9.5, MUTED, 400, "middle"))
        p.append(text(x + 77, 487, value, 13, color[3], 700, "middle"))
        p.append(text(x + 77, 502, note, 9, MUTED, 400, "middle"))
        x += 170

    p.append(text(375, 540, "主权重让更新先在 FP32 里累积；FP16 副本只负责算，不负责记。", 10.5, INK, 600, "middle"))
    p.append(text(375, 562, "这是 SGD 口径；Adam 的显存账见第 08 节。", 9.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §3.1、Figure 2；显存数字按每参数字节数估算，activations 主导整体占用。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 620
    p = [header(
        w, h,
        "第二道坎：小梯度下溢，用 loss scaling 平移",
        "梯度整体乘 S，落进 FP16 可表示区间；更新前再除回来",
    )]

    # left: histogram
    p.append(rect(40, 100, 340, 270, "#fbfdff", "#e2e8f0", rx=8))
    left, right, bottom, top = 58, 368, 342, 122
    p.append(line(left, bottom, right, bottom, LINE, 1.2))
    p.append(line(left, top, left, bottom, LINE, 1.2))
    p.append(text(54, 112, "激活梯度分布（示意）", 10.5, INK, 700))
    p.append(text(204, 365, "梯度量级（log）", 9, MUTED, 400, "middle"))

    # zero bar + bins
    p.append(rect(62, bottom - 170, 30, 170, GRAY[2], GRAY[0], rx=2))
    p.append(text(77, bottom - 178, "67%", 9, GRAY[3], 700, "middle"))
    p.append(text(77, bottom + 14, "0", 9, MUTED, 400, "middle"))

    heights = [10, 18, 30, 55, 80, 95, 70, 40]
    bx = 110
    for i, hh in enumerate(heights):
        color = RED if i < 2 else TEAL
        p.append(rect(bx + i * 30, bottom - hh, 24, hh, color[2], color[0], rx=2))
    p.append(text(bx + 3, bottom + 14, "2^-34", 8, MUTED, 400, "middle"))
    p.append(text(bx + 93, bottom + 14, "2^-24", 8, MUTED, 400, "middle"))
    p.append(text(bx + 183, bottom + 14, "2^-14", 8, MUTED, 400, "middle"))
    p.append(text(bx + 243, bottom + 14, "更大", 8, MUTED, 400, "middle"))

    p.append(line(bx + 90, top, bx + 90, bottom, RED[0], 1.5, dashed=True))
    p.append(text(bx + 96, top + 14, "FP16 下限 2^-24", 8.5, RED[3], 600))
    p.append(rect(bx + 94, top + 24, 180, bottom - top - 30, "#f0fdf4", GREEN[2], rx=4, opacity="0.35"))
    p.append(text(bx + 184, top + 42, "可表示区间", 9, GREEN[3], 600, "middle"))

    p.append(text(375, 394, "论文 Figure 3：Multibox SSD 的激活梯度，67% 是 0；", 9.5, BODY, 500, "middle"))
    p.append(text(375, 412, "不缩放时 SSD 直接发散，S=8 就恢复。", 9.5, BODY, 500, "middle"))

    # right: flow
    p.append(text(425, 112, "缩放与反缩放", 11.5, INK, 700))
    p.append(rect(410, 124, 300, 40, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(560, 149, "损失 L（FP32）", 10.5, ORANGE[3], 700, "middle"))
    p.append(line(560, 164, 560, 186, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(text(572, 180, "× S", 9.5, ORANGE[3], 700))
    p.append(rect(410, 190, 300, 40, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(560, 215, "反向：所有梯度 × S", 10.5, BODY, 600, "middle"))
    p.append(line(560, 230, 560, 252, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(text(572, 246, "unscale / S", 9.5, GREEN[3], 700))
    p.append(rect(410, 256, 300, 40, GREEN[1], GREEN[2], rx=8))
    p.append(text(560, 281, "裁剪 / weight decay / 优化器", 10, GREEN[3], 700, "middle"))

    p.append(rect(410, 312, 300, 44, RED[1], RED[2], rx=8))
    p.append(text(560, 330, "溢出：inf / NaN", 10, RED[3], 700, "middle"))
    p.append(text(560, 347, "跳过更新，S 减半", 9.5, RED[3], 600, "middle"))

    # bottom chips
    chips = [("SSD", "S = 8", ORANGE), ("bigLSTM", "S = 128", RED), ("常见范围", "8 – 32K", BLUE), ("很多网络", "不用缩放", GREEN)]
    x = 40
    for name, value, color in chips:
        p.append(rect(x, 430, 155, 54, color[1], color[2], rx=8))
        p.append(text(x + 77, 451, name, 9, MUTED, 400, "middle"))
        p.append(text(x + 77, 471, value, 12, color[3], 700, "middle"))
        x += 170

    p.append(rect(40, 500, 670, 64, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 523, "上限：max|g| × S < 65504，否则会溢出成 inf / NaN。", 10.5, INK, 600, "middle"))
    p.append(text(375, 545, "S 只平移指数，不增加有效位数：落进区间后，仍然只有 11 位。", 10, BODY, 500, "middle"))

    p.append(footer("来源：论文 §3.2、Figure 3、Table 2 与 §4.5；直方图为定性示意，零值单独计。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 620
    p = [header(
        w, h,
        "第三道坎：累加误差，乘法可以 FP16，累加要 FP32",
        "点积、归约、逐元素：三类运算，三种精度策略",
    )]

    panels = [
        (40, TEAL, "① 点积 / 矩阵乘"),
        (270, BLUE, "② 归约 reduction"),
        (500, PURPLE, "③ 逐元素 pointwise"),
    ]
    for x, color, title in panels:
        p.append(rect(x, 96, 210, 250, color[1], color[2], rx=10))
        p.append(text(x + 105, 122, title, 11.5, color[3], 700, "middle"))

    # panel 1
    x = 40
    p.append(rect(x + 24, 142, 74, 26, TEAL[2], TEAL[0], rx=4))
    p.append(text(x + 61, 159, "A FP16", 8.5, TEAL[3], 700, "middle"))
    p.append(rect(x + 112, 142, 74, 26, TEAL[2], TEAL[0], rx=4))
    p.append(text(x + 149, 159, "B FP16", 8.5, TEAL[3], 700, "middle"))
    p.append(line(x + 105, 180, x + 105, 198, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(rect(x + 24, 202, 162, 30, TEAL[1], TEAL[0], rx=5))
    p.append(text(x + 105, 222, "乘：FP16", 9.5, TEAL[3], 600, "middle"))
    p.append(line(x + 105, 232, x + 105, 250, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(rect(x + 24, 254, 162, 34, "#ffffff", TEAL[0], rx=5))
    p.append(text(x + 105, 276, "累加：FP32", 10, TEAL[3], 700, "middle"))
    p.append(line(x + 105, 288, x + 105, 304, TEAL[0], 1.5, marker="arrow-teal"))
    p.append(text(x + 105, 326, "写回：FP16", 9, TEAL[3], 600, "middle"))

    # panel 2
    x = 270
    p.append(text(x + 105, 140, "很多元素求和", 9, MUTED, 400, "middle"))
    for i, hh in enumerate([18, 34, 50, 42, 58]):
        p.append(rect(x + 30 + i * 30, 210 - hh, 20, hh, BLUE[2], BLUE[0], rx=2))
    p.append(line(x + 105, 212, x + 105, 226, BLUE[0], 1.5, marker="arrow-blue"))
    p.append(rect(x + 24, 230, 162, 34, "#ffffff", BLUE[0], rx=5))
    p.append(text(x + 105, 252, "累加器：FP32", 10, BLUE[3], 700, "middle"))
    p.append(text(x + 105, 284, "BN 统计、softmax 分母", 8.5, BODY, 500, "middle"))
    p.append(text(x + 105, 304, "读 FP16，算 FP32，写 FP16", 8.5, BLUE[3], 600, "middle"))
    p.append(text(x + 105, 326, "内存受限，不拖速度", 8.5, MUTED, 400, "middle"))

    # panel 3
    x = 500
    p.append(rect(x + 30, 142, 150, 32, PURPLE[2], PURPLE[0], rx=4))
    p.append(text(x + 105, 163, "输入 FP16", 9, PURPLE[3], 700, "middle"))
    p.append(line(x + 105, 174, x + 105, 194, PURPLE[0], 1.5, marker="arrow-purple"))
    p.append(rect(x + 55, 196, 100, 36, "#ffffff", PURPLE[0], rx=5))
    p.append(text(x + 105, 219, "ReLU / 逐元素乘", 8.5, PURPLE[3], 700, "middle"))
    p.append(line(x + 105, 232, x + 105, 252, PURPLE[0], 1.5, marker="arrow-purple"))
    p.append(rect(x + 30, 254, 150, 32, PURPLE[2], PURPLE[0], rx=4))
    p.append(text(x + 105, 275, "输出 FP16", 9, PURPLE[3], 700, "middle"))
    p.append(text(x + 105, 310, "内存受限，FP16 足够", 8.5, BODY, 500, "middle"))
    p.append(text(x + 105, 330, "算术精度不影响速度", 8.5, MUTED, 400, "middle"))

    # bottom table
    p.append(text(375, 378, "Tensor Core 的数值模式", 11.5, INK, 700, "middle"))
    rows = [
        ("D = A × B + C", "A / B：FP16", "C / D：FP32 累加", "Volta 4×4×4"),
        ("向量点积", "乘积：FP16", "累加：FP32", "写回：FP16"),
        ("大归约", "输入：FP16", "求和：FP32", "BN / softmax"),
    ]
    y = 392
    for a, b, c, d in rows:
        p.append(rect(45, y, 660, 40, "#f8fafc" if (y // 40) % 2 == 0 else "#ffffff", "#e2e8f0", rx=4))
        p.append(text(58, y + 25, a, 9.5, INK, 600))
        p.append(text(240, y + 25, b, 9.5, BODY, 500))
        p.append(text(420, y + 25, c, 9.5, BODY, 500))
        p.append(text(590, y + 25, d, 9.5, BODY, 500))
        y += 44

    p.append(rect(45, 530, 660, 34, "#f0fdfa", "#99f6e4", rx=8))
    p.append(text(375, 552, "一句话：乘法可以 FP16，累加必须 FP32；归约尤其如此。", 10.5, TEAL[3], 700, "middle"))

    p.append(footer("来源：论文 §3.3；Tensor Core 为 Volta 架构的 4×4×4 矩阵乘加单元，累加器支持 FP32。", 596))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 640
    p = [header(
        w, h,
        "实验结果：六类任务，精度基本重合",
        "ILSVRC、检测、语音、翻译、语言模型、GAN；补丁到位后没有掉点",
    )]

    # left: delta bars
    p.append(text(220, 100, "ILSVRC top-1 差值（MP − FP32，百分点）", 10.5, INK, 700, "middle"))
    left, right, zero, top = 60, 380, 250, 120
    p.append(line(left, zero, right, zero, LINE, 1.2))
    p.append(line(left, top, left, 340, LINE, 1.2))
    for tick in (-0.1, 0, 0.1, 0.2, 0.3):
        y = zero - tick * 300
        p.append(line(left, y, right, y, GRID, 1))
        p.append(text(left - 6, y + 4, f"{tick:+.1f}", 8.5, MUTED, 400, "end"))

    data = [
        ("AlexNet", 0.16),
        ("VGG-D", 0.03),
        ("GoogLeNet", 0.10),
        ("Inc-v2", -0.01),
        ("Inc-v3", 0.28),
        ("ResNet-50", 0.12),
    ]
    for i, (name, value) in enumerate(data):
        x = 78 + i * 49
        hh = abs(value) * 300
        color = GREEN if value >= 0 else RED
        if value >= 0:
            p.append(rect(x, zero - hh, 24, max(hh, 2), color[2], color[0], rx=2))
        else:
            p.append(rect(x, zero, 24, max(hh, 2), color[2], color[0], rx=2))
        p.append(text(x + 12, 338, name, 8, MUTED, 400, "middle"))
        p.append(text(x + 12, zero - hh - 5 if value >= 0 else zero + hh + 11, f"{value:+.2f}", 7.5, color[3], 600, "middle"))

    p.append(text(left - 8, top - 10, "差值", 9, MUTED, 400, "end"))

    # right: cards
    cards = [
        (BLUE, "检测（VOC2007 mAP）", "Faster R-CNN 69.1 → 69.7", "SSD 76.9 → 77.1（无 scaling 发散）"),
        (TEAL, "语音（CER，越低越好）", "英文 2.20 → 1.99", "中文 15.82 → 15.01"),
        (PURPLE, "翻译与语言模型", "MT：3/5 层 LSTM，匹配", "bigLSTM：需 S=128"),
        (ORANGE, "GAN（定性）", "DCGAN 128×128", "FP32 与 MP 输出可比"),
    ]
    y = 100
    for color, title, l1, l2 in cards:
        p.append(rect(420, y, 290, 68, color[1], color[2], rx=9))
        p.append(text(436, y + 22, title, 10, color[3], 700))
        p.append(text(436, y + 43, l1, 9, BODY, 500))
        p.append(text(436, y + 60, l2, 8.5, MUTED, 400))
        y += 76

    p.append(rect(40, 476, 670, 90, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 502, "6 类任务、15+ 个模型、最大 215M 参数；", 11, INK, 700, "middle"))
    p.append(text(375, 524, "补丁到位后没有一例掉点；唯一硬失败是没有 loss scaling 的 SSD。", 11, BODY, 500, "middle"))
    p.append(text(375, 548, "分类网络的差值在 ±0.3 个百分点内，方向不一致，主要是运行噪声。", 9.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 Table 1–3、§4.4–§4.6；柱高为 MP 减 FP32 的百分点差，负值向下。", 610))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 620
    p = [header(
        w, h,
        "速度与显存：2–8× 是算术峰值，不是端到端",
        "论文给的是吞吐和 kernel 数据；端到端加速取决于框架与模型",
    )]

    # left: speed ladder
    p.append(text(210, 100, "速度口径逐层打折", 11.5, INK, 700, "middle"))
    rows = [
        ("FP16 算术峰值（V100）", "约 8×", 280, BLUE),
        ("内存受限 op", "约 2×", 70, TEAL),
        ("DeepBench on Volta", "2–6×", 160, GREEN),
        ("端到端训练", "取决于框架", 0, ORANGE),
    ]
    y = 120
    for name, value, width, color in rows:
        p.append(text(50, y + 20, name, 9.5, BODY, 500))
        if width:
            p.append(rect(50, y + 28, 300, 24, "#f1f5f9", "#e2e8f0", rx=4))
            p.append(rect(50, y + 28, width, 24, color[2], color[0], rx=4))
            p.append(text(365, y + 46, value, 10.5, color[3], 700))
        else:
            p.append(rect(50, y + 28, 300, 24, "#fff7ed", ORANGE[2], rx=4, dashed=True))
            p.append(text(200, y + 45, value, 9.5, ORANGE[3], 700, "middle"))
        y += 62

    p.append(text(50, 378, "峰值 8× 只对矩阵乘成立；内存受限 op 最多 2×；", 9, MUTED, 400))
    p.append(text(50, 396, "延迟受限时更少，甚至不加速。", 9, MUTED, 400))

    # right: memory stacked bars
    p.append(text(585, 100, "每参数显存（字节）", 11.5, INK, 700, "middle"))
    p.append(text(430, 128, "权重/主权重", 8.5, BLUE[3], 600))
    p.append(text(520, 128, "FP16 副本", 8.5, TEAL[3], 600))
    p.append(text(600, 128, "梯度", 8.5, PURPLE[3], 600))
    p.append(text(660, 128, "Adam m/v", 8.5, ORANGE[3], 600))

    specs = [
        ("FP32 + SGD", [(4, BLUE), (4, PURPLE)], "8 B"),
        ("MP + SGD", [(4, BLUE), (2, TEAL), (2, PURPLE)], "8 B"),
        ("FP32 + Adam", [(4, BLUE), (4, PURPLE), (4, ORANGE), (4, ORANGE)], "16 B"),
        ("MP + Adam", [(4, BLUE), (2, TEAL), (2, PURPLE), (4, ORANGE), (4, ORANGE)], "16 B"),
    ]
    y = 150
    for name, parts, total in specs:
        p.append(text(430, y + 19, name, 9, BODY, 600))
        x = 500
        for bytes_, color in parts:
            ww = bytes_ * 12
            p.append(rect(x, y + 4, ww, 24, color[2], color[0], rx=2))
            if ww >= 24:
                p.append(text(x + ww / 2, y + 21, str(bytes_), 8, color[3], 700, "middle"))
            x += ww
        p.append(text(742, y + 21, total, 9.5, INK, 700, "end"))
        y += 48

    p.append(text(430, 356, "激活另算：4 → 2 B/元素", 9.5, GREEN[3], 700))
    p.append(text(430, 374, "论文的“整体约减半”主要来自激活", 8.5, MUTED, 400))

    p.append(rect(40, 420, 670, 96, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 446, "SGD 时代：权重 + 梯度从 8 B 到 8 B，不降；激活减半。", 10.5, BODY, 600, "middle"))
    p.append(text(375, 468, "Adam 时代：主权重 + FP16 副本 + 梯度 + m/v 仍是 16 B，参数相关显存也不降。", 10.5, BODY, 600, "middle"))
    p.append(text(375, 492, "真正稳定减半的是激活；小模型或小 batch 还可能被延迟限制。", 10, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §1、§5、§3.1；V100 峰值引自 NVIDIA V100 白皮书（FP16 125 / FP32 15.7 TFLOPS）。", 592))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 600
    p = [header(
        w, h,
        "之后发生了什么：同一个配方，换更窄的格式",
        "FP16 → AMP → BF16 → FP8；变的是位宽，不变的是记账方式",
    )]

    p.append(line(80, 210, 680, 210, LINE, 2))
    nodes = [
        (120, "2017", "FP16 混合精度", "主权重 + loss scaling", "FP32 累加", True, BLUE),
        (290, "2018–19", "AMP", "op 白/黑名单", "动态 loss scaling", False, TEAL),
        (460, "2018–19", "BF16", "8 位指数，范围同 FP32", "通常不用 scaling", True, PURPLE),
        (630, "2022–24", "FP8", "per-tensor / block scaling", "H100、DeepSeek-V3", False, ORANGE),
    ]
    for x, year, name, l1, l2, above, color in nodes:
        p.append(dot(x, 210, 7, color[0]))
        p.append(text(x + 12, 204, year, 9.5, MUTED, 600, "start"))
        if above:
            p.append(rect(x - 82, 105, 164, 78, color[1], color[2], rx=9))
            p.append(text(x, 128, name, 11, color[3], 700, "middle"))
            p.append(text(x, 150, l1, 8.5, BODY, 500, "middle"))
            p.append(text(x, 170, l2, 8.5, MUTED, 400, "middle"))
            p.append(line(x, 183, x, 203, color[0], 1.5))
        else:
            p.append(rect(x - 82, 246, 164, 78, color[1], color[2], rx=9))
            p.append(text(x, 269, name, 11, color[3], 700, "middle"))
            p.append(text(x, 291, l1, 8.5, BODY, 500, "middle"))
            p.append(text(x, 311, l2, 8.5, MUTED, 400, "middle"))
            p.append(line(x, 217, x, 244, color[0], 1.5))

    p.append(rect(40, 360, 670, 150, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 388, "不变的三件事", 12, INK, 700, "middle"))
    chips = [
        ("高精度主权重 / 优化器状态", BLUE),
        ("缩放：loss / tensor / block", ORANGE),
        ("FP32 累加", TEAL),
    ]
    x = 60
    for label, color in chips:
        p.append(rect(x, 406, 200, 72, color[1], color[2], rx=8))
        p.append(text(x + 100, 434, label, 9.5, color[3], 600, "middle"))
        p.append(text(x + 100, 456, "格式越窄，越要分开记账", 8.5, MUTED, 400, "middle"))
        x += 210

    p.append(text(375, 548, "同一个模式在 16、8 位上重复：把“记账”和“计算”分开。", 10.5, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §3、§5；AMP / BF16 / FP8 为论文之后的工程演进，配方对应关系见正文第 10 节。", 582))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 650
    p = [header(
        w, h,
        "工程清单：先问硬件，再问数值，再问端到端",
        "把论文的配方压成一张排查图",
    )]

    p.append(rect(275, 94, 200, 40, INK, None, rx=20))
    p.append(text(375, 119, "要上混合精度？", 11.5, WHITE, 700, "middle"))
    p.append(line(375, 134, 375, 154, GRAY[0], 1.8, marker="arrow-gray"))

    p.append(rect(225, 158, 300, 52, BLUE[1], BLUE[2], rx=9))
    p.append(text(375, 180, "硬件有 Tensor Core / BF16 / FP8？", 10.5, BLUE[3], 700, "middle"))
    p.append(text(375, 199, "没有的话，收益可能很有限", 8.5, MUTED, 400, "middle"))

    p.append(line(225, 184, 150, 224, RED[0], 1.5, marker="arrow-red"))
    p.append(text(170, 202, "否", 8.5, RED[3], 700))
    p.append(rect(40, 228, 210, 56, RED[1], RED[2], rx=8))
    p.append(text(145, 250, "先 profile 再决定", 10, RED[3], 700, "middle"))
    p.append(text(145, 269, "延迟受限时可能不加速", 8.5, MUTED, 400, "middle"))

    p.append(line(525, 184, 590, 224, GREEN[0], 1.5, marker="arrow-green"))
    p.append(text(548, 202, "是", 8.5, GREEN[3], 700))
    p.append(rect(490, 228, 230, 56, GREEN[1], GREEN[2], rx=8))
    p.append(text(605, 250, "用 AMP", 10, GREEN[3], 700, "middle"))
    p.append(text(605, 269, "白/黑名单 + 动态 scaling", 8.5, MUTED, 400, "middle"))

    p.append(line(375, 210, 375, 300, GRAY[0], 1.8, marker="arrow-gray"))
    p.append(rect(235, 304, 280, 50, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(375, 325, "训练稳定吗？", 10.5, ORANGE[3], 700, "middle"))
    p.append(text(375, 343, "看 inf / NaN、loss spike、skipped steps", 8.5, MUTED, 400, "middle"))

    p.append(line(235, 329, 160, 372, RED[0], 1.5, marker="arrow-red"))
    p.append(text(180, 348, "否", 8.5, RED[3], 700))
    p.append(rect(40, 376, 230, 64, RED[1], RED[2], rx=8))
    p.append(text(155, 398, "查溢出", 10, RED[3], 700, "middle"))
    p.append(text(155, 417, "降 scale、跳过更新、", 8.5, MUTED, 400, "middle"))
    p.append(text(155, 432, "把敏感层放回 FP32", 8.5, MUTED, 400, "middle"))

    p.append(line(515, 329, 590, 372, GREEN[0], 1.5, marker="arrow-green"))
    p.append(text(555, 348, "是", 8.5, GREEN[3], 700))
    p.append(rect(490, 376, 230, 64, GREEN[1], GREEN[2], rx=8))
    p.append(text(605, 398, "对齐 FP32 基线", 10, GREEN[3], 700, "middle"))
    p.append(text(605, 417, "验证精度与下游指标", 8.5, MUTED, 400, "middle"))
    p.append(text(605, 432, "不只看 loss", 8.5, MUTED, 400, "middle"))

    p.append(rect(40, 466, 670, 58, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 490, "最后才算端到端：profile 真实训练，不只看 matmul TFLOPS。", 10.5, INK, 700, "middle"))
    p.append(text(375, 510, "把激活、优化器状态、通信和 latency 都算进总账。", 9.5, MUTED, 400, "middle"))

    chips = [("FP32 主权重", BLUE), ("unscale 前裁剪", ORANGE), ("FP32 归约", TEAL), ("监控 skipped", PURPLE)]
    x = 40
    for label, color in chips:
        p.append(rect(x, 548, 155, 44, color[1], color[2], rx=8))
        p.append(text(x + 77, 575, label, 9.5, color[3], 600, "middle"))
        x += 170

    p.append(footer("来源：论文 §3–§5 的工程化总结；流程是建议顺序，不是论文原文图。", 626))
    return "".join(p)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-training-loop": fig01,
        "fig02-formats": fig02,
        "fig03-master-weights": fig03,
        "fig04-loss-scaling": fig04,
        "fig05-arithmetic": fig05,
        "fig06-results": fig06,
        "fig07-speed-memory": fig07,
        "fig08-lineage": fig08,
        "fig09-checklist": fig09,
    }
    for name, fn in figs.items():
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
