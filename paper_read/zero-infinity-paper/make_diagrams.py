#!/usr/bin/env python3
"""Generate the five diagrams for the ZeRO-Infinity paper-reading article.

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
PINK = ("#db2777", "#fdf2f8", "#fbcfe8", "#9d174d")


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


def dashed_rect(x, y, w, h, stroke=LINE, rx=8, dash="5 4"):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="none" stroke="{stroke}" stroke-width="1.5" '
        f'stroke-dasharray="{dash}"/>'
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
        ("arrow-pink", PINK[0]),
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


def footer(note, y=420):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(
        w, h,
        "20 字节/参数：模型状态的显存账",
        "混合精度 + Adam：p16 2 + g16 2 + p32 4 + g32 4 + m32 4 + v32 4 = 20 字节/参数",
    )]

    x0, total_w = 30, 690
    segments = [
        ("p16 2M", 2, BLUE),
        ("g16 2M", 2, TEAL),
        ("p32 4M", 4, ORANGE),
        ("g32 4M", 4, PURPLE),
        ("m32 4M", 4, RED),
        ("v32 4M", 4, GREEN),
    ]
    x = x0
    for label, weight, color in segments:
        seg_w = total_w * weight / 20
        p.append(rect(x, 96, seg_w, 34, color[0], None, 3))
        p.append(text(x + seg_w / 2, 117, label, 8.5, "#ffffff", 700, "middle"))
        x += seg_w
    p.append(text(x0, 88, "一份 20M 的模型状态", 10, INK, 700))
    p.append(text(x0, 148, "100B ≈ 2TB；1T ≈ 20TB；10T ≈ 200TB；100T ≈ 2PB。多出的 g32 是 20 字节口径的关键。", 9, MUTED, 500))

    # log-scale model-state chart
    p.append(text(x0, 176, "模型状态 vs 显存/存储容量（对数轴）", 10, INK, 700))
    gx, gw = 140, 450
    lo, hi = 100.0, 3_000_000.0  # GB

    def sx(value_gb):
        return gx + gw * (math.log10(value_gb) - math.log10(lo)) / (
            math.log10(hi) - math.log10(lo)
        )

    refs = [
        (500, "单节点 GPU 0.5TB", 0),
        (16_000, "512 卡 16TB", 1),
        (28_000, "单节点 NVMe 28TB", 0),
        (2_688_000, "96 节点 NVMe 2.7PB", 1),
    ]
    for value, label, row in refs:
        xx = sx(value)
        p.append(line(xx, 184, xx, 308, GRID, 1, dashed=True))
        p.append(text(xx, 196 + row * 10, label, 6.8, MUTED, 600, "middle"))

    rows = [
        ("100B", "2TB", 2_000, "64 卡", BLUE),
        ("1T", "20TB", 20_000, "640 卡", TEAL),
        ("10T", "200TB", 200_000, "6250 卡", ORANGE),
        ("100T", "2PB", 2_000_000, "96 节点 NVMe", RED),
    ]
    for i, (name, value, gb, note, color) in enumerate(rows):
        y = 208 + i * 25
        p.append(text(x0, y + 13, name, 10, BODY, 700))
        p.append(text(80, y + 13, value, 9, color[3], 700))
        p.append(rect(gx, y, sx(gb) - gx, 18, color[0], None, 3))
        p.append(text(sx(gb) + 5, y + 13, note, 8, color[3], 700))

    # device tier boxes
    tiers = [
        (30, "GPU", "0.5TB / 节点", "16×32GB；600GB/s GPU-GPU", BLUE),
        (265, "CPU", "1.5TB / 节点", "48GB/s → GPU；3GB/s/GPU", ORANGE),
        (500, "NVMe", "28TB / 节点", "25GB/s → CPU；1.6GB/s/GPU", TEAL),
    ]
    for x, name, cap, bw, color in tiers:
        p.append(rect(x, 330, 220, 60, color[1], color[2], 8))
        p.append(text(x + 12, 350, name, 10, color[3], 700))
        p.append(text(x + 12, 368, cap, 9, BODY, 700))
        p.append(text(x + 12, 383, bw, 7.8, MUTED, 500))

    p.append(footer("20 字节含 FP32 梯度；ZeRO 系列的 16 字节不含，跨论文比较必须先统一口径。"))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "带宽墙：三条状态，三种带宽",
        "eff = AIT×BW / (AIT×BW + 70 TFLOPS)；AIT 越高，越不怕慢内存",
    )]

    panels = [
        (30, "参数 + 梯度", "AIT = bsz × seq", "70GB/s → 50–90%", BLUE,
         [1, 2, 5, 10, 20, 35, 50, 70, 100, 200, 500, 1024],
         {
             "batch 1": [1.4, 2.8, 6.8, 12.8, 22.6, 33.9, 42.2, 50.6, 59.4, 74.5, 88.0, 93.8],
             "batch 4": [5.5, 10.5, 22.6, 36.9, 53.9, 67.2, 74.5, 80.4, 85.4, 92.1, 96.7, 98.4],
             "batch 16": [19.0, 31.9, 53.9, 70.1, 82.4, 89.1, 92.1, 94.3, 95.9, 97.9, 99.2, 99.6],
         }),
        (265, "优化器状态", "AIT = bsz × seq / 4", "1.5TB/s → 90%", ORANGE,
         [10, 25, 50, 100, 250, 500, 750, 1000, 1500, 2000, 4096],
         {
             "batch 1": [3.5, 8.4, 15.5, 26.8, 47.8, 64.6, 73.3, 78.5, 84.6, 88.0, 93.7],
             "batch 2": [6.8, 15.5, 26.8, 42.2, 64.6, 78.5, 84.6, 88.0, 91.6, 93.6, 96.8],
             "batch 4": [12.8, 26.8, 42.2, 59.4, 78.5, 88.0, 91.6, 93.6, 95.6, 96.7, 98.4],
         }),
        (500, "激活 checkpoint", "AIT = 24 × hd × ci", "1–4GB/s 就够", TEAL,
         [1, 2, 4, 8, 16, 32, 64],
         {
             "hd 2K": [41.2, 58.4, 73.7, 84.9, 91.8, 95.7, 97.8],
             "hd 8K": [73.7, 84.9, 91.8, 95.7, 97.8, 98.9, 99.4],
             "hd 32K": [91.8, 95.7, 97.8, 98.9, 99.4, 99.7, 99.8],
         }),
    ]

    for px, title, formula, target, color, xs, series in panels:
        p.append(rect(px, 92, 220, 160, GRAY[1], GRID, 8))
        p.append(text(px + 10, 108, title, 10, INK, 700))
        p.append(text(px + 10, 122, formula, 7.8, MUTED, 600))
        p.append(text(px + 10, 136, target, 7.8, color[3], 700))

        ax0, ax1 = px + 26, px + 208
        ay0, ay1 = 150, 232

        def px_of(xv):
            logs = [math.log10(v) for v in xs]
            return ax0 + (ax1 - ax0) * (math.log10(xv) - logs[0]) / (logs[-1] - logs[0])

        def py_of(ev):
            return ay1 - (ay1 - ay0) * ev / 100.0

        for level in (0, 50, 100):
            yy = py_of(level)
            p.append(line(ax0, yy, ax1, yy, GRID if level else LINE, 1, dashed=bool(level)))
            p.append(text(ax0 - 4, yy + 3, str(level), 6.5, MUTED, 500, "end"))

        # PCIe 12GB/s reference
        if xs[0] <= 12 <= xs[-1]:
            xx = px_of(12)
            p.append(line(xx, ay0, xx, ay1, RED[0], 1.2, dashed=True))
            p.append(text(xx + 2, ay0 + 8, "PCIe 12", 6.4, RED[3], 700))

        for idx, (name, ys) in enumerate(series.items()):
            pts = " ".join(f"{px_of(xv):.1f},{py_of(ev):.1f}" for xv, ev in zip(xs, ys))
            c = color[0] if idx == 1 else (LINE if idx == 0 else color[2])
            p.append(polyline(pts, c, 2.0 if idx == 1 else 1.4))

        legend = "  /  ".join(series.keys())
        p.append(text(px + 10, 246, legend, 6.6, MUTED, 500))

    # summary table
    p.append(text(30, 268, "状态", 8.5, MUTED, 700))
    p.append(text(180, 268, "AIT（FLOP/byte）", 8.5, MUTED, 700))
    p.append(text(360, 268, "效率目标所需带宽", 8.5, MUTED, 700))
    p.append(text(580, 268, "单条 PCIe 12GB/s", 8.5, MUTED, 700))
    rows = [
        ("参数 + 梯度", "bsz × seq", "70GB/s（batch 1，50%）", "勉强 50%", BLUE),
        ("优化器状态", "bsz × seq / 4", "约 1.5TB/s（batch 2，90%）", "差约 100x", ORANGE),
        ("激活 checkpoint", "24 × hd × ci", "1–4GB/s（hd 2K–64K）", "够用", TEAL),
    ]
    for i, (a, b, c, d, color) in enumerate(rows):
        y = 296 + i * 28
        p.append(rect(26, y - 14, 698, 26, color[1], None, 4))
        p.append(text(30, y + 4, a, 8.8, BODY, 700))
        p.append(text(180, y + 4, b, 8.8, BODY, 600))
        p.append(text(360, y + 4, c, 8.8, BODY, 600))
        p.append(text(580, y + 4, d, 8.8, color[3], 700))

    p.append(text(30, 392, "读法：参数/梯度只要 70GB/s，但优化器状态要 1.5TB/s；PCIe 12GB/s 对后者差了约两个数量级。", 8.5, INK, 600))
    p.append(footer("三条曲线各自假设其余状态带宽无限；这是量级指南，不是端到端预测。"))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "三级内存 + 五个设计",
        "容量 0.5TB : 1.5TB : 28TB；到 GPU 的有效带宽 600 : 48 : 25 GB/s（每节点）",
    )]

    tiers = [
        ("NVMe", "28TB / 节点", "25GB/s 聚合；1.6GB/s/GPU", 100, TEAL),
        ("CPU", "1.5TB / 节点", "48GB/s 聚合；3GB/s/GPU", 180, ORANGE),
        ("GPU", "0.5TB / 节点（16×32GB）", "600GB/s GPU-GPU；单卡 32GB", 260, BLUE),
    ]
    for name, cap, bw, y, color in tiers:
        p.append(rect(30, y, 300, 68, color[1], color[2], 8))
        p.append(text(44, y + 23, name, 13, color[3], 700))
        p.append(text(44, y + 43, cap, 9.2, BODY, 700))
        p.append(text(44, y + 59, bw, 8.0, MUTED, 500))

    for y1, y2 in ((168, 180), (248, 260)):
        p.append(line(180, y1 + 2, 180, y2 - 4, LINE, 2, marker="arrow"))
    p.append(text(188, 176, "慢 1 个量级", 7.2, MUTED, 600))
    p.append(text(188, 256, "慢 1 个量级", 7.2, MUTED, 600))

    p.append(text(30, 350, "100B 状态 2TB → 64 卡；1T 20TB → 单节点 NVMe；100T 2PB → 96 节点 NVMe。", 8.2, INK, 700))
    p.append(text(30, 366, "模型状态越往下，容量越大、带宽越低；重叠与预取就是把低带宽藏进计算。", 7.8, MUTED, 500))

    designs = [
        ("① Infinity offload engine", "模型状态可落 GPU / CPU / NVMe", BLUE),
        ("② Memory-centric tiling", "大算子切 tile，单层工作集 ÷ k", ORANGE),
        ("③ Bandwidth-centric partitioning", "参数切到所有 rank，allgather 聚合带宽", TEAL),
        ("④ Overlap-centric design", "NC / CG / GG 与计算重叠", PURPLE),
        ("⑤ Ease-inspired implementation", "hooks + 初始化切分，不改模型代码", GREEN),
    ]
    for i, (title, sub, color) in enumerate(designs):
        y = 96 + i * 50
        p.append(rect(370, y, 350, 42, color[1], color[2], 8))
        p.append(text(382, y + 17, title, 8.9, color[3], 700))
        p.append(text(382, y + 33, sub, 7.8, BODY, 500))

    # device-placement ladder
    p.append(text(30, 394, "放置阶梯：DP → ZeRO-2 → ZeRO-Offload → 3D → ZeRO-3 → ZeRO-Inf-CPU → ZeRO-Inf-NVMe", 8.0, MUTED, 600))
    p.append(footer("Figure 4 的四卡快照：P0..P3 分片、allgather 拼层、reduce-scatter 分梯度、再 offload。"))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "带宽中心切分：一条 PCIe 变十六条",
        "broadcast：一个 rank 先搬全量；allgather：每个 rank 搬 1/dp，所有 PCIe 并行",
    )]

    # left: broadcast
    p.append(text(30, 98, "broadcast（ZeRO / ZeRO-Offload）", 9.5, INK, 700))
    p.append(rect(30, 110, 74, 50, GRAY[1], GRID, 6))
    p.append(text(67, 132, "CPU", 8.5, BODY, 700, "middle"))
    p.append(text(67, 147, "NVMe", 8.5, BODY, 700, "middle"))

    gpu_boxes = [(130, 110), (210, 110), (130, 155), (210, 155)]
    for idx, (x, y) in enumerate(gpu_boxes):
        fill = BLUE[1] if idx == 0 else GRAY[1]
        stroke = BLUE[2] if idx == 0 else GRID
        p.append(rect(x, y, 56, 32, fill, stroke, 5))
        p.append(text(x + 28, y + 20, f"G{idx}", 8.5, BLUE[3] if idx == 0 else BODY, 700, "middle"))

    p.append(line(104, 128, 130, 128, RED[0], 3, marker="arrow-red"))
    p.append(text(116, 108, "全量 P", 6.8, RED[3], 700, "middle"))
    p.append(text(116, 146, "12GB/s", 6.8, RED[3], 700, "middle"))
    for (x1, y1), (x2, y2) in [((186, 126), (210, 126)), ((158, 142), (158, 155)), ((238, 142), (238, 155))]:
        p.append(line(x1, y1, x2, y2, LINE, 1.2, dashed=True, marker="arrow"))
    p.append(text(30, 218, "只有 1 条 PCIe 忙；聚合仍是 12GB/s。", 7.6, MUTED, 600))

    # right: allgather
    p.append(text(390, 98, "allgather（ZeRO-Infinity）", 9.5, INK, 700))
    p.append(rect(390, 110, 74, 50, GRAY[1], GRID, 6))
    p.append(text(427, 132, "CPU", 8.5, BODY, 700, "middle"))
    p.append(text(427, 147, "NVMe", 8.5, BODY, 700, "middle"))

    for idx, y in enumerate((100, 130, 160, 190)):
        p.append(rect(530, y, 100, 24, BLUE[1], BLUE[2], 5))
        p.append(text(580, y + 16, f"G{idx} · P{idx}", 7.8, BLUE[3], 700, "middle"))
        p.append(line(464, 135, 530, y + 12, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(390, 218, "4 条 PCIe 并行；聚合 48GB/s（CPU）/ 25GB/s（NVMe）。", 7.6, MUTED, 600))

    # bottom: prefetch timeline
    p.append(text(30, 244, "一个迭代的流水：算 op i 时，同时为 i+3 / i+2 / i+1 搬数据", 9.5, INK, 700))
    x_labels = ["op i", "op i+1", "op i+2", "op i+3"]
    xs = [110, 260, 410, 560]
    for x, label in zip(xs, x_labels):
        p.append(text(x + 55, 264, label, 8.5, BODY, 700, "middle"))

    p.append(text(30, 291, "GPU 计算", 8.0, INK, 700))
    for x in xs:
        p.append(rect(x, 274, 110, 22, BLUE[1], BLUE[2], 4))

    p.append(text(30, 330, "NC（NVMe→CPU）", 8.0, TEAL[3], 700))
    p.append(text(30, 364, "CG（CPU→GPU）", 8.0, ORANGE[3], 700))
    p.append(text(30, 398, "GG（GPU allgather）", 8.0, PURPLE[3], 700))

    # all three blocks are under op i: this is the overlap
    p.append(rect(xs[0], 316, 110, 20, TEAL[0], None, 4))
    p.append(text(xs[0] + 55, 330, "为 i+3 预取", 7.2, "#ffffff", 700, "middle"))
    p.append(rect(xs[0], 350, 110, 20, ORANGE[0], None, 4))
    p.append(text(xs[0] + 55, 364, "为 i+2 搬运", 7.2, "#ffffff", 700, "middle"))
    p.append(rect(xs[0], 384, 110, 20, PURPLE[0], None, 4))
    p.append(text(xs[0] + 55, 398, "为 i+1 allgather", 7.2, "#ffffff", 700, "middle"))
    p.append(text(xs[0] + 120, 356, "这三件事都与左列的 op i 并行", 7.8, INK, 600))

    p.append(footer("GPU-only 时 broadcast 与 allgather 字节数相同；差别只在慢内存：只有 allgather 能让所有 PCIe 同时工作。"))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(
        w, h,
        "规模与吞吐：1.4B → 1T → 32T",
        "左：最大可训规模；右：512 卡吞吐与单节点吞吐",
    )]

    # left: model scale log bars
    p.append(text(30, 98, "最大可训模型（对数轴）", 9.5, INK, 700))
    gx, gw = 140, 210
    lo, hi = 1.0, 100_000.0  # billions

    def sxb(value):
        return gx + gw * (math.log10(value) - math.log10(lo)) / (
            math.log10(hi) - math.log10(lo)
        )

    rows = [
        ("DP", 1.4, "1.4B", GRAY),
        ("ZeRO-2 / Offload", 13, "13B（9x）", GRAY),
        ("ZeRO-Inf CPU", 100, "~100B", BLUE),
        ("ZeRO-Inf NVMe", 1000, "1T（700x）", TEAL),
        ("ZeRO-Inf 容量", 32000, "32T（50x）", ORANGE),
    ]
    for i, (name, value, label, color) in enumerate(rows):
        y = 116 + i * 28
        p.append(text(30, y + 13, name, 8.3, BODY, 600))
        p.append(rect(gx, y, sxb(value) - gx, 18, color[0], None, 3))
        p.append(text(sxb(value) + 5, y + 13, label, 8.0, color[3], 700))

    p.append(text(30, 278, "32T 需 32 节点 / 512 卡；1T 单节点 16 卡 + 28TB NVMe。", 7.6, MUTED, 500))
    p.append(text(30, 294, "100B 是纯 CPU-offload 参数的上限；NVMe 才把规模推到 1T。", 7.6, MUTED, 500))

    # right top: throughput bars
    p.append(text(400, 98, "512 卡吞吐（TFLOPS/GPU）", 9.5, INK, 700))
    base_y, max_h = 210, 80
    groups = [(430, "0.5T", 47, 46), (500, "5T", None, 49), (570, "10T", None, 43), (640, "20T", None, 34)]
    for x, label, v3d, vinf in groups:
        p.append(text(x + 20, 230, label, 8.2, BODY, 700, "middle"))
        if v3d:
            h3d = max_h * v3d / 55
            p.append(rect(x, base_y - h3d, 16, h3d, ORANGE[0], None, 3))
            p.append(text(x + 8, base_y - h3d - 4, str(v3d), 7.2, ORANGE[3], 700, "middle"))
        hinf = max_h * vinf / 55
        p.append(rect(x + 22, base_y - hinf, 16, hinf, BLUE[0], None, 3))
        p.append(text(x + 30, base_y - hinf - 4, str(vinf), 7.2, BLUE[3], 700, "middle"))
    p.append(line(420, base_y, 720, base_y, LINE, 1))
    p.append(text(420, 246, "3D 在 1T 及以上 OOM；20T 掉到 34 是每卡 batch 1.25。", 7.4, RED[3], 700))
    p.append(text(400, 262, "25 PFLOPS 聚合（40% 峰值）；4 节点已 2.8 PFLOPS（44 TFLOPS/GPU）。", 7.4, INK, 700))

    # right bottom: single node
    p.append(text(400, 286, "单 DGX-2（16 卡，无模型并行）", 9.0, INK, 700))
    single = [
        ("10B", "48", BLUE),
        ("100B", "44", BLUE),
        ("1T", "33", TEAL),
    ]
    for i, (name, val, color) in enumerate(single):
        x = 410 + i * 100
        p.append(rect(x, 300, 82, 54, color[1], color[2], 6))
        p.append(text(x + 41, 320, name, 8.5, BODY, 700, "middle"))
        p.append(text(x + 41, 340, val + " TFLOPS/GPU", 7.8, color[3], 700, "middle"))
    p.append(text(400, 374, "3D 并行在 >20B 时 OOM；ZeRO-Offload 在 10B 约 35 TFLOPS/GPU。", 7.3, MUTED, 500))

    p.append(footer("32T 是容量上限，吞吐实测到 20T；50x 是相对 3D 的 650B，700x 是相对 DP 的 1.4B。"))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-memory": fig01,
        "fig02-bandwidth": fig02,
        "fig03-hierarchy": fig03,
        "fig04-pipeline": fig04,
        "fig05-scale": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
