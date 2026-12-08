#!/usr/bin/env python3
"""Generate the five diagrams for the ZeRO++ paper-reading article.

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
        "ZeRO-3 的三笔通信账",
        "每次训练迭代：2 次 all-gather + 1 次 reduce-scatter；合计 3M，是标准 DP 的 1.5 倍",
    )]

    x0, max_w = 210, 330
    rows = [
        ("前向 all-gather 参数", 1.0, BLUE, "M"),
        ("反向 all-gather 参数", 1.0, TEAL, "M"),
        ("反向 reduce-scatter 梯度", 1.0, ORANGE, "M"),
    ]
    y0, step, bh = 108, 58, 24
    for i, (label, value, color, vol) in enumerate(rows):
        y = y0 + i * step
        p.append(text(30, y + 16, label, 10.5, BODY, 600))
        p.append(rect(x0, y, max_w, bh, "#f1f5f9", None, 4))
        width = max_w * value / 3
        p.append(rect(x0, y, width, bh, color[0], None, 4))
        p.append(text(x0 + max_w - 8, y + 16, f"{vol} = 1/3 总量", 9, MUTED, 500, "end"))
        p.append(text(x0 + width + 8, y + 16, vol, 10.5, color[3], 700))

    # totals
    p.append(line(30, 292, 720, 292, GRID, 1))
    p.append(text(30, 316, "ZeRO-3 合计", 10.5, BODY, 700))
    p.append(rect(x0, 300, max_w, 24, PURPLE[0], None, 4))
    p.append(text(x0 + max_w - 8, 316, "3M", 10.5, "#ffffff", 700, "end"))

    p.append(text(30, 358, "标准 DP 的梯度 all-reduce", 10, MUTED, 500))
    p.append(rect(x0, 344, max_w * 2 / 3, 20, GRAY[0], None, 4))
    p.append(text(x0 + max_w * 2 / 3 + 8, 359, "2M", 10, GRAY[3], 700))

    p.append(rect(30, 378, 690, 26, ORANGE[1], ORANGE[2], 6))
    p.append(text(44, 396, "3M / 2M = 1.5：ZeRO-3 用显存换来的，不只是 all-gather，还有这多出来的 1M 通信。", 10, ORANGE[3], 600))

    p.append(footer("M = 一次集合通信的模型数据量；FP16 下约 2×参数量。按论文口径，每次集合通信记 M。", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "三把刀，三次通信",
        "每个优化只对准一次集合通信；跨节点体积从 3M 降到 0.75M",
    )]

    cols = [
        (30, "前向 all-gather", "M → 0.5M", "qwZ", "FP16 → INT8\n分块量化", BLUE),
        (270, "反向 all-gather", "M → 0", "hpZ", "节点内副分片\n跨节点不再取", GREEN),
        (510, "梯度 reduce-scatter", "M → 0.25M", "qgZ", "INT4 + 两级\nall-to-all", ORANGE),
    ]
    for x, top, vol, name, detail, color in cols:
        p.append(text(x + 90, 104, top, 11, MUTED, 600, "middle"))
        p.append(rect(x, 114, 180, 92, color[1], color[2], 10))
        p.append(text(x + 90, 144, name, 20, color[3], 700, "middle"))
        p.append(text(x + 90, 166, vol, 14, color[3], 700, "middle"))
        p.append(text(x + 90, 188, detail, 9.5, BODY, 500, "middle"))

    # bottom summary
    p.append(rect(30, 240, 690, 56, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 264, "3M → 0.5M + 0 + 0.25M = 0.75M", 18, PURPLE[3], 700, "middle"))
    p.append(text(375, 285, "跨节点通信量降到 1/4；节点内通信仍在，但走 NVLink/NVSwitch，便宜得多。", 10, BODY, 500, "middle"))

    p.append(text(30, 328, "三个共同点", 10.5, INK, 700))
    points = [
        "量化：只压要过网的数据，本地权重分片保持 FP16；",
        "分层：节点内先做一遍，跨节点只搬压缩后的必要部分；",
        "重叠：量化/反量化与通信、节点内与节点外尽量并行。",
    ]
    for i, point in enumerate(points):
        p.append(text(44, 352 + i * 22, f"{i + 1}. {point}", 10, BODY, 500))

    p.append(footer("0.75M 是跨节点体积，不含节点内；qgZ 的两级 all-to-all 总流量其实增加了。", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "hpZ：主分片 + 节点内副分片",
        "前向按全局分片 all-gather；反向只在本节点 all-gather；用显存换掉跨机流量",
    )]

    # two nodes, each with four GPUs
    node_y, node_h = 112, 150
    for ni, nx in enumerate((32, 250)):
        p.append(dashed_rect(nx, node_y, 196, node_h, LINE, 10))
        p.append(text(nx + 98, node_y + 20, f"Node {ni}", 10.5, INK, 700, "middle"))
        p.append(text(nx + 98, node_y + 38, "primary：P0–P3（全局 4/8）" if ni == 0 else "primary：P4–P7（全局 4/8）", 8, MUTED, 500, "middle"))

        for gi in range(4):
            gx = nx + 10 + gi * 45
            gy = node_y + 54
            p.append(rect(gx, gy, 41, 34, BLUE[1], BLUE[2], 5))
            p.append(text(gx + 20.5, gy + 15, f"P{ni * 4 + gi}", 8.5, BLUE[3], 700, "middle"))
            p.append(text(gx + 20.5, gy + 28, "primary", 6.5, MUTED, 500, "middle"))

            p.append(rect(gx, gy + 46, 41, 30, GREEN[1], GREEN[2], 5))
            p.append(text(gx + 20.5, gy + 60, f"S{gi}", 8.5, GREEN[3], 700, "middle"))
            p.append(text(gx + 20.5, gy + 72, "secondary", 6.5, MUTED, 500, "middle"))

        p.append(text(nx + 98, node_y + 138, "每节点各存一份完整 FP16 权重，按 4 卡切分", 7.5, MUTED, 400, "middle"))

    # arrows
    p.append(line(130, 100, 348, 100, RED[0], 2, dashed=True, marker="arrow-red"))
    p.append(text(239, 92, "前向：跨节点 all-gather（全局 primary）", 7.5, RED[3], 600, "middle"))
    p.append(line(60, 300, 200, 300, GREEN[0], 2, marker="arrow-green"))
    p.append(text(130, 292, "反向：节点内 all-gather", 8, GREEN[3], 600, "middle"))

    # memory panel
    px = 470
    p.append(rect(px, 112, 250, 178, GRAY[1], GRID, 10))
    p.append(text(px + 14, 136, "每卡模型状态", 10.5, INK, 700))
    formula = [
        ("标准 DP", "16M", GRAY[3]),
        ("ZeRO-3", "16M / P", BLUE[3]),
        ("hpZ", "16M / P + 2M / N", GREEN[3]),
    ]
    for i, (name, expr, color) in enumerate(formula):
        y = 160 + i * 26
        p.append(text(px + 14, y, name, 9.5, MUTED, 600))
        p.append(text(px + 236, y, expr, 10.5, color, 700, "end"))
    p.append(line(px + 14, 240, px + 236, 240, GRID, 1))
    p.append(text(px + 14, 260, "100B, P=1024, N=16", 9, BODY, 600))
    p.append(text(px + 236, 260, "1.56GB → 14.06GB", 9, GREEN[3], 700, "end"))
    p.append(text(px + 14, 278, "8.9× ZeRO-3，仍比 DP 省 114×", 9, ORANGE[3], 600))

    p.append(rect(30, 318, 690, 58, GREEN[1], GREEN[2], 8))
    p.append(text(44, 340, "N 是显存—通信的旋钮：N=1 每卡存全量权重，反向 gather 不通信；N=P 副分片变全局，跨机通信回来。", 10, GREEN[3], 600))
    p.append(text(44, 360, "默认 N 取一个节点（8/16 卡），因为节点内带宽是跨节点的数倍。代价是副分片要一直占着显存。", 9.5, BODY, 500))

    p.append(footer("例：100B 参数按 16 字节/参数、P=1024、N=16 估算；K=12 的 Adam 混合精度账。", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "qgZ：从 ring 到两级 all-to-all",
        "先量化再 all-to-all，归约前恢复精度；跨节点梯度流量 M → 0.25M",
    )]

    # panel a: ring
    p.append(text(30, 104, "① ring reduce-scatter + 量化", 10.5, INK, 700))
    cx, cy = 130, 175
    pts = [(cx - 45, cy - 35), (cx + 45, cy - 35), (cx + 45, cy + 35), (cx - 45, cy + 35)]
    for i in range(4):
        x1, y1 = pts[i]
        x2, y2 = pts[(i + 1) % 4]
        p.append(line(x1, y1, x2, y2, ORANGE[0], 2, marker="arrow-orange"))
    for i, (x, y) in enumerate(pts):
        p.append(rect(x - 18, y - 12, 36, 24, ORANGE[1], ORANGE[2], 5))
        p.append(text(x, y + 4, f"G{i}", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(130, 240, "Q/D 次数 = N", 9.5, RED[3], 700, "middle"))
    p.append(text(130, 258, "跨节点 M", 9.5, BODY, 600, "middle"))

    # panel b: 1-hop
    p.append(text(290, 104, "② 1-hop all-to-all", 10.5, INK, 700))
    cx, cy = 390, 175
    pts = [(cx - 45, cy - 35), (cx + 45, cy - 35), (cx + 45, cy + 35), (cx - 45, cy + 35)]
    for i in range(4):
        for j in range(4):
            if i == j:
                continue
            x1, y1 = pts[i]
            x2, y2 = pts[j]
            p.append(line(x1, y1, x2, y2, BLUE[0], 1))
    for i, (x, y) in enumerate(pts):
        p.append(rect(x - 18, y - 12, 36, 24, BLUE[1], BLUE[2], 5))
        p.append(text(x, y + 4, f"G{i}", 8.5, BLUE[3], 700, "middle"))
    p.append(text(390, 240, "Q/D 次数 = 1", 9.5, GREEN[3], 700, "middle"))
    p.append(text(390, 258, "跨节点 N×M/Z", 9.5, RED[3], 700, "middle"))

    # panel c: 2-hop
    p.append(text(550, 104, "③ 2-hop all-to-all", 10.5, INK, 700))
    p.append(dashed_rect(500, 120, 80, 100, LINE, 7))
    p.append(dashed_rect(610, 120, 80, 100, LINE, 7))
    p.append(text(540, 136, "Node 0", 8, MUTED, 600, "middle"))
    p.append(text(650, 136, "Node 1", 8, MUTED, 600, "middle"))
    for nx in (500, 610):
        for gi in range(2):
            p.append(rect(nx + 12 + gi * 32, 150, 26, 24, PURPLE[1], PURPLE[2], 4))
            p.append(text(nx + 25 + gi * 32, 166, f"G{gi}", 7, PURPLE[3], 700, "middle"))
        p.append(text(nx + 40, 184, "↔", 11, GREEN[3], 700, "middle"))
        p.append(text(nx + 40, 198, "节点内", 7, GREEN[3], 600, "middle"))
    p.append(line(580, 162, 610, 162, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(595, 154, "跨节点", 7, ORANGE[3], 600, "middle"))
    p.append(text(595, 238, "先节点内，后跨节点", 8, BODY, 500, "middle"))
    p.append(text(595, 258, "跨节点 M/Z", 9.5, GREEN[3], 700, "middle"))

    # bottom formula
    p.append(rect(30, 286, 690, 46, PURPLE[1], PURPLE[2], 8))
    p.append(text(44, 306, "INT4：Z=4，M → 0.25M；INT8：Z=2，M → 0.5M。归约在反量化后的高精度值上做。", 10, PURPLE[3], 600))
    p.append(text(44, 324, "tensor slice reorder：两级 all-to-all 会错位，交换第 2、3 片即可把梯度送回正确的卡。", 9.5, BODY, 500))

    p.append(footer("1-hop 的跨节点量会变成 N×M/Z；2-hop 先节点内归约，把每卡数据降到 M/(Z×N)，再跨节点。", 420))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(
        w, h,
        "收益取决于瓶颈有多硬",
        "同一套 ZeRO++，在不同带宽、batch、负载下的加速比",
    )]

    rows = [
        ("10GbE · 18B · 512 tokens", 4.00, ORANGE),
        ("10GbE · 18B · 1K tokens", 3.85, ORANGE),
        ("RLHF · Llama-2-70B · 64 GPU", 3.28, PURPLE),
        ("1 IB · 384 GPU · 18B · 1K", 2.16, BLUE),
        ("1 IB · 384 GPU · 18B · 2K", 1.79, BLUE),
        ("8 IB · 384 GPU · 18B · 1K", 1.21, TEAL),
        ("8 IB · 384 GPU · 18B · 2K", 1.13, TEAL),
        ("A100 · 4 IB · 18B · 2K", 1.00, GRAY),
    ]
    x0, max_w = 270, 330
    y0, step, bh = 104, 30, 20
    for i, (label, value, color) in enumerate(rows):
        y = y0 + i * step
        p.append(text(30, y + 14, label, 8.5, BODY, 500))
        p.append(rect(x0, y, max_w, bh, "#f1f5f9", None, 3))
        width = max(3, max_w * value / 4.2)
        p.append(rect(x0, y, width, bh, color[0], None, 3))
        p.append(text(x0 + width + 6, y + 14, f"{value:.2f}×", 9.5, color[3], 700))

    p.append(line(x0, 380, x0 + max_w, 380, LINE, 1))
    for tick in (1, 2, 3, 4):
        tx = x0 + max_w * tick / 4.2
        p.append(line(tx, 380, tx, 385, LINE, 1))
        p.append(text(tx, 397, f"{tick}×", 8, MUTED, 400, "middle"))

    p.append(rect(30, 342, 690, 24, GRAY[1], GRID, 5))
    p.append(text(44, 358, "4× 是通信量；加速比还取决于计算、节点内通信、内核开销与重叠。带宽越低，越接近 4×。", 9.5, INK, 600))

    p.append(footer("来源：Table 1、Figure 6、Figure 8、Table 8；不同行是不同配置，不能当成同一个实验的梯度。", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-ledger": fig01,
        "fig02-three": fig02,
        "fig03-hpz": fig03,
        "fig04-qgz": fig04,
        "fig05-speedup": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
