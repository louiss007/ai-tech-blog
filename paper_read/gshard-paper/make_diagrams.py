#!/usr/bin/env python3
"""Generate the eight diagrams for the GShard article.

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
MONO = "'SFMono-Regular',Consolas,Menlo,monospace"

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


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start",
         family=FONT):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-family="{family}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{esc(value)}</text>'
    )


def mono(x, y, value, size=9.5, color=BODY, weight=400, anchor="start"):
    return text(x, y, value, size, color, weight, anchor, MONO)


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
    {text(width / 2, 38, title, 23, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01_moe_transformer():
    """Standard encoder, MoE encoder, and sharded MoE layer."""
    w, h = 750, 560
    p = [header(w, h, "MoE Transformer：每隔一层 FFN 换成一个 MoE",
                "标准编码器 → 把 FFN 换成 MoE → 专家分片到多设备，其余层复制")]

    def panel(x, ww, title, color):
        p.append(rect(x, 92, ww, 410, "#f8fafc", GRAY[2], 12))
        p.append(text(x + ww / 2, 118, title, 10.5, color[3], 700, "middle"))

    # ---- panel 1: standard encoder
    panel(20, 218, "标准 Transformer 编码器", GRAY)
    cx1 = 129
    p.append(rect(45, 148, 168, 34, BLUE[1], BLUE[2], 7))
    p.append(text(cx1, 170, "输入 (token + 位置)", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(45, 212, 168, 40, TEAL[1], TEAL[2], 7))
    p.append(text(cx1, 230, "Multi-Head", 8.5, TEAL[3], 700, "middle"))
    p.append(text(cx1, 243, "Attention", 8.5, TEAL[3], 700, "middle"))
    p.append(text(cx1 + 8, 204, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(45, 292, 168, 40, PURPLE[1], PURPLE[2], 7))
    p.append(text(cx1, 316, "Feed Forward", 8.5, PURPLE[3], 700, "middle"))
    p.append(text(cx1 + 8, 284, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(45, 372, 168, 34, BLUE[1], BLUE[2], 7))
    p.append(text(cx1, 394, "输出", 8.5, BLUE[3], 600, "middle"))
    for y1, y2 in ((182, 210), (252, 290), (332, 370)):
        p.append(line(cx1, y1, cx1, y2, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(34, 286, "N×", 10, GRAY[3], 700, "middle"))

    # ---- panel 2: MoE encoder
    panel(256, 218, "MoE Transformer 编码器", BLUE)
    cx2 = 365
    p.append(rect(281, 148, 168, 34, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 170, "输入 (token + 位置)", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(281, 212, 168, 40, TEAL[1], TEAL[2], 7))
    p.append(text(cx2, 236, "Multi-Head Attention", 8.5, TEAL[3], 700, "middle"))
    p.append(text(cx2 + 8, 204, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(281, 292, 168, 52, ORANGE[1], ORANGE[0], 7))
    p.append(text(cx2, 312, "MoE 层", 9.5, ORANGE[3], 700, "middle"))
    p.append(text(cx2, 328, "top-2 门控 · E 个专家", 7.5, ORANGE[3], 600, "middle"))
    p.append(text(cx2 + 8, 284, "Add & Norm", 7, MUTED, 400, "start"))
    p.append(rect(281, 372, 168, 34, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 394, "输出", 8.5, BLUE[3], 600, "middle"))
    for y1, y2 in ((182, 210), (252, 290), (344, 370)):
        p.append(line(cx2, y1, cx2, y2, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(270, 286, "N×", 10, BLUE[3], 700, "middle"))
    p.append(text(cx2, 432, "只有 MoE 层参数随专家数涨", 7.5, MUTED, 400, "middle"))

    # ---- panel 3: one MoE layer sharded
    panel(492, 238, "一个 MoE 层分片到多设备", ORANGE)
    cx3 = 611
    p.append(rect(520, 144, 182, 38, BLUE[1], BLUE[2], 7))
    p.append(text(cx3, 168, "GATE（复制，top-2）", 8, BLUE[3], 700, "middle"))
    p.append(line(cx3, 182, cx3, 206, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(cx3 + 10, 202, "dispatch", 7, ORANGE[3], 600))
    p.append(rect(520, 208, 182, 30, ORANGE[1], ORANGE[2], 6))
    p.append(text(cx3, 227, "AllToAll：按 token 重排", 7.5, ORANGE[3], 700, "middle"))

    # expert columns
    dev_x = [516, 571, 626, 681]
    labels = ["E1..", "E?", "..", "ED"]
    for i, x in enumerate(dev_x):
        p.append(rect(x, 258, 44, 96, "#ffffff", GRAY[2], 6))
        p.append(text(x + 22, 276, f"卡 {i + 1}", 6.8, MUTED, 500, "middle"))
        p.append(rect(x + 5, 286, 34, 28, ORANGE[0] if i in (1, 2) else GRAY[2], None, 4))
        p.append(text(x + 22, 304, "专家", 6.8, "#ffffff" if i in (1, 2) else GRAY[3], 600, "middle"))
        p.append(text(x + 22, 334, labels[i], 7, MUTED, 500, "middle"))
        p.append(line(x + 22, 238, x + 22, 256, ORANGE[0], 1.1, marker="arrow-orange"))

    p.append(line(cx3, 354, cx3, 378, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(rect(520, 380, 182, 30, ORANGE[1], ORANGE[2], 6))
    p.append(text(cx3, 399, "AllToAll：combine 结果", 7.5, ORANGE[3], 700, "middle"))
    p.append(line(cx3, 410, cx3, 430, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(rect(520, 432, 182, 30, BLUE[1], BLUE[2], 6))
    p.append(text(cx3, 451, "y_s = Σ G·FFN_e(x_s)", 8, BLUE[3], 700, "middle"))

    p.append(footer("专家分片、其余层复制；每个 token 只算 top-2 个专家，总参数随 E 涨、每 token 计算不随 E 涨", 536))
    return "".join(p)


def fig02_top2_gating():
    """Top-2 gating pipeline with capacity, groups, aux loss, random routing."""
    w, h = 750, 560
    p = [header(w, h, "top-2 门控：五个部件各管一件事",
                "容量兜住单专家上限；分组派发换取并行；辅助损失管均衡；随机路由省第二专家容量")]

    # main pipeline, row 1
    boxes = [
        (30, 96, "x_S", "S 个 token", BLUE),
        (150, 120, "softmax(wg·x)", "每个专家的权重", TEAL),
        (312, 112, "top-2", "归一化 g1, g2", PURPLE),
        (466, 128, "e1：c < C ?", "容量检查", ORANGE),
        (616, 116, "combine", "加权求和", BLUE),
    ]
    for x, ww, label, sub, color in boxes:
        p.append(rect(x, 108, ww, 62, color[1], color[2], 9))
        p.append(text(x + ww / 2, 134, label, 8.5, color[3], 700, "middle"))
        p.append(text(x + ww / 2, 151, sub, 7, MUTED, 400, "middle"))
    for x1, x2 in ((126, 148), (270, 310), (424, 464), (594, 614)):
        p.append(line(x1, 139, x2, 139, GRAY[0], 1.4, marker="arrow-gray"))

    # second expert branch
    p.append(line(368, 170, 368, 192, PURPLE[0], 1.3, marker="arrow-purple"))
    p.append(line(368, 192, 540, 192, PURPLE[0], 1.3))
    p.append(line(540, 192, 540, 206, PURPLE[0], 1.3, marker="arrow-purple"))
    p.append(rect(440, 206, 200, 52, PURPLE[1], PURPLE[2], 8))
    p.append(text(540, 228, "e2：随机路由", 8.5, PURPLE[3], 700, "middle"))
    p.append(text(540, 245, "2·g2 > rnd 才派发", 7.5, PURPLE[3], 600, "middle"))

    # overflow path
    p.append(line(530, 170, 530, 184, RED[0], 1.2, dashed=True))
    p.append(text(534, 182, "溢出 → 走残差", 7, RED[3], 600))

    # three mechanism cards
    cards = [
        (30, "专家容量 C", ["每个专家最多收 C 个 token", "C = O(N / E)", "超了就不派，token 走残差"], ORANGE),
        (266, "分组派发", ["G 组，每组 S = N / G", "每组每专家容量 2N/(G·E)", "各组并行，保住整体均衡"], TEAL),
        (502, "辅助损失", ["l_aux = (1/E) Σ (c_e/S)·m_e", "c_e 不可微，用 m_e 近似", "L = l_nll + k · l_aux"], RED),
    ]
    for x, title, lines, color in cards:
        p.append(rect(x, 290, 218, 150, "#f8fafc", color[2], 10))
        p.append(text(x + 14, 316, title, 9.5, color[3], 700))
        for j, ln in enumerate(lines):
            p.append(circle(x + 18, 342 + j * 28 - 4, 2.3, color[0]))
            p.append(text(x + 26, 342 + j * 28, ln, 7.3, BODY, 500))

    # formula strip
    p.append(rect(40, 460, 670, 42, "#ffffff", GRAY[2], 8))
    p.append(mono(56, 478, "gates = softmax(wg · xS)          top-2 → 归一化", 8, BLUE[3], 600))
    p.append(mono(56, 494, "c_e 计数 + 容量 C + 分组容量 2N/(GE) + l_aux + 随机路由", 8, ORANGE[3], 600))

    p.append(footer("和 2017 版相比：没有噪声 top-k，改用硬容量；辅助损失用平均门控做可微近似；随机路由是新加的", 534))
    return "".join(p)


def fig04_einsum_partition():
    """Three Einsum partitioning cases."""
    w, h = 750, 540
    p = [header(w, h, "Einsum 分片的三种通信",
                "batch 维对齐就不用通信；做不到时用 AllToAll reshard、AllReduce 合并、或循环切片")]

    def panel(x, ww, title, color):
        p.append(rect(x, 92, ww, 380, "#f8fafc", GRAY[2], 10))
        p.append(text(x + ww / 2, 118, title, 10, color[3], 700, "middle"))

    # (a) reshard G -> E
    panel(20, 232, "① Reshard：G 维 → E 维", BLUE)
    p.append(text(136, 140, "局部 Einsum 后 AllToAll", 7.5, MUTED, 400, "middle"))
    # two grids
    def grid(x0, y0, rows, cols, cw, ch, label):
        for r in range(rows):
            for c in range(cols):
                p.append(rect(x0 + c * cw, y0 + r * ch, cw - 1, ch - 1, "#ffffff", GRAY[2], 2))
        p.append(text(x0 + cols * cw / 2, y0 + rows * ch + 14, label, 7, MUTED, 500, "middle"))
    grid(36, 158, 4, 4, 16, 16, "G × S")
    p.append(text(110, 198, "×", 11, GRAY[3], 700, "middle"))
    p.append(line(124, 198, 152, 198, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(text(138, 190, "AllToAll", 6.6, BLUE[3], 600, "middle"))
    grid(156, 158, 4, 4, 16, 16, "E × G")
    p.append(text(136, 280, "GSEC × GSM → EGCM", 7.5, BLUE[3], 600, "middle"))
    p.append(text(136, 300, "先在 G 上并行算，再换成 E 维切", 7, MUTED, 400, "middle"))
    p.append(text(136, 320, "MoE dispatch 用的就是这条", 7, ORANGE[3], 600, "middle"))

    # (b) all-reduce
    panel(262, 232, "② 沿收缩维切：局部和", ORANGE)
    p.append(text(378, 140, "每张卡只有部分和", 7.5, MUTED, 400, "middle"))
    p.append(rect(286, 160, 60, 60, ORANGE[1], ORANGE[2], 6))
    p.append(text(316, 194, "A", 10, ORANGE[3], 700, "middle"))
    p.append(text(352, 196, "×", 11, GRAY[3], 700, "middle"))
    p.append(rect(370, 160, 60, 60, BLUE[1], BLUE[2], 6))
    p.append(text(400, 194, "B", 10, BLUE[3], 700, "middle"))
    p.append(line(434, 190, 458, 190, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(rect(460, 160, 12, 60, GRAY[2], None, 2))
    p.append(text(466, 236, "partial", 6.6, MUTED, 500, "middle"))
    p.append(text(378, 268, "AllReduce(Σ)", 8.5, ORANGE[3], 700, "middle"))
    p.append(line(378, 278, 378, 298, ORANGE[0], 1.4, marker="arrow-orange"))
    p.append(rect(340, 300, 76, 36, ORANGE[1], ORANGE[2], 6))
    p.append(text(378, 323, "完整结果", 8, ORANGE[3], 700, "middle"))
    p.append(text(378, 360, "AB,BC→AC 沿 B 切", 7, MUTED, 400, "middle"))
    p.append(text(378, 378, "TPU 上 AllReduce 是 O(1)", 7, TEAL[3], 600, "middle"))

    # (c) loop slicing
    panel(504, 226, "③ 切法不匹配：循环切片", PURPLE)
    p.append(text(617, 140, "不产生全尺寸张量", 7.5, MUTED, 400, "middle"))
    for i in range(4):
        p.append(rect(536, 162 + i * 26, 70, 20, PURPLE[1] if i == 2 else "#ffffff", PURPLE[2], 3))
        p.append(text(571, 176 + i * 26, f"slice {i}", 6.8, PURPLE[3] if i == 2 else MUTED, 600, "middle"))
    p.append(line(612, 190, 636, 190, PURPLE[0], 1.4, marker="arrow-purple"))
    p.append(rect(640, 162, 70, 76, "#ffffff", PURPLE[2], 6))
    p.append(text(675, 190, "局部", 7.5, PURPLE[3], 700, "middle"))
    p.append(text(675, 204, "Einsum", 7.5, PURPLE[3], 700, "middle"))
    p.append(text(675, 220, "循环", 7, MUTED, 400, "middle"))
    p.append(text(617, 276, "CollectivePermute 传输入片", 7, PURPLE[3], 600, "middle"))
    p.append(text(617, 294, "类似 Cannon 算法", 7, MUTED, 400, "middle"))
    p.append(text(617, 316, "两个操作数都切 non-contracting 时用", 6.6, MUTED, 400, "middle"))

    p.append(footer("优先让 batch 维在 LHS、RHS、输出上取同一分片；三种情况分别对应 AllToAll、AllReduce、CollectivePermute", 510))
    return "".join(p)


def fig03_spmd_vs_mpmd():
    """MPMD vs SPMD for a dot product on 4 devices."""
    w, h = 750, 500
    p = [header(w, h, "MPMD vs SPMD：一个程序，还是每张卡一个程序",
                "同一个点积在 4 张设备上；MPMD 图节点随设备数涨，SPMD 编译时间与设备数无关")]

    def panel(x, ww, title, color):
        p.append(rect(x, 92, ww, 340, "#f8fafc", GRAY[2], 10))
        p.append(text(x + ww / 2, 118, title, 10.5, color[3], 700, "middle"))

    # left MPMD
    panel(24, 330, "MPMD：每张设备生成独立算子", RED)
    for i in range(4):
        x = 44 + i * 76
        p.append(rect(x, 140, 62, 54, RED[1], RED[2], 6))
        p.append(text(x + 31, 160, f"设备 {i + 1}", 7.5, RED[3], 700, "middle"))
        p.append(mono(x + 31, 180, "dot local", 6.4, MUTED, 500, "middle"))
        if i:
            p.append(line(x - 14, 167, x - 2, 167, RED[0], 1.1, marker="arrow-red"))
    p.append(text(189, 220, "图里 4 套算子，节点数 O(D)", 7.5, RED[3], 600, "middle"))
    # rising compile time
    p.append(line(60, 300, 300, 300, GRAY[0], 1.2))
    p.append(line(60, 300, 60, 250, GRAY[0], 1.2))
    p.append(polyline("70,296 120,286 170,272 220,254 270,232", RED[0], 2.2))
    p.append(text(300, 304, "D", 7, MUTED, 500, "middle"))
    p.append(text(276, 236, "编译时间", 7, RED[3], 600))
    p.append(text(189, 326, "设备越多，编译越慢", 7, MUTED, 400, "middle"))

    # right SPMD
    panel(396, 330, "SPMD：一个程序，所有设备共用", BLUE)
    p.append(rect(440, 140, 242, 44, BLUE[1], BLUE[2], 7))
    p.append(text(561, 158, "一份程序", 9, BLUE[3], 700, "middle"))
    p.append(text(561, 173, "op 按分片尺寸改写", 7, MUTED, 400, "middle"))
    for i in range(4):
        x = 440 + i * 62
        p.append(line(561, 184, x + 26, 206, BLUE[0], 1.1, marker="arrow-blue"))
        p.append(rect(x, 208, 52, 40, "#ffffff", BLUE[2], 5))
        p.append(text(x + 26, 232, f"设备 {i + 1}", 6.6, BLUE[3], 600, "middle"))
    p.append(text(561, 272, "同一份代码 + AllReduce", 7.5, BLUE[3], 600, "middle"))
    # flat compile time
    p.append(line(430, 322, 680, 322, GRAY[0], 1.2))
    p.append(line(430, 322, 430, 288, GRAY[0], 1.2))
    p.append(line(436, 300, 674, 300, BLUE[0], 2.2))
    p.append(text(680, 326, "D", 7, MUTED, 500, "middle"))
    p.append(text(640, 292, "编译时间 ≈ 常数", 7, BLUE[3], 600, "end"))
    p.append(text(561, 350, "设备数只影响运行时通信", 7, MUTED, 400, "middle"))

    # center arrow
    p.append(line(356, 200, 392, 200, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(374, 188, "选 SPMD", 8, BLUE[3], 700, "middle"))

    p.append(footer("点积 [M,K]×[K,N]=[M,N] 沿 K 切：每张卡算局部 dot，再用 AllReduce 合并；SPMD 让编译时间不随 D 增长", 472))
    return "".join(p)


def fig05_scaling_axes():
    """Depth and experts scaling, capacity bottleneck."""
    w, h = 750, 560
    p = [header(w, h, "两条扩展轴：深度给质量，专家给容量",
                "固定专家数加深，稳定 +2.3 到 +3.7 BLEU；加专家的收益在 128→512 之后明显变小")]

    # left: grouped bars, depth
    p.append(rect(24, 92, 348, 330, "#f8fafc", GRAY[2], 10))
    p.append(text(40, 118, "深度 12L → 36L（固定专家数）", 10, BLUE[3], 700))
    base = 372
    def yv(v):
        return base - (v - 34) / 12 * 190

    groups = [
        ("128E", 36.7, 39.0, "+2.3"),
        ("512E", 40.0, 43.7, "+3.7"),
        ("2048E", 41.3, 44.3, "+3.0"),
    ]
    for i, (label, v12, v36, delta) in enumerate(groups):
        gx = 78 + i * 96
        x12, x36 = gx, gx + 34
        p.append(rect(x12, yv(v12), 28, base - yv(v12), GRAY[0], rx=3))
        p.append(rect(x36, yv(v36), 28, base - yv(v36), BLUE[0], rx=3))
        p.append(text(x12 + 14, yv(v12) - 6, f"{v12:.1f}", 7, MUTED, 600, "middle"))
        p.append(text(x36 + 14, yv(v36) - 6, f"{v36:.1f}", 7, BLUE[3], 600, "middle"))
        p.append(text(gx + 31, base + 16, label, 7.5, MUTED, 600, "middle"))
        p.append(text(gx + 31, yv(max(v12, v36)) - 20, delta, 8, RED[3], 700, "middle"))
    p.append(text(78, 406, "灰：12L", 7, MUTED, 500))
    p.append(text(130, 406, "蓝：36L", 7, BLUE[3], 500))
    p.append(text(198, 406, "数值为平均 BLEU", 7, MUTED, 400))

    # right: line chart, experts
    p.append(rect(390, 92, 336, 330, "#f8fafc", GRAY[2], 10))
    p.append(text(406, 118, "专家数 128 → 512 → 2048", 10, ORANGE[3], 700))
    x0, x1 = 440, 700
    y0, y1 = 372, 170

    def sx(e):
        return x0 + (math.log(e) - math.log(128)) / (math.log(2048) - math.log(128)) * (x1 - x0)

    def sy(v):
        return y0 - (v - 34) / 12 * (y0 - y1)

    # bottleneck band
    p.append(rect(sx(128), y1, sx(512) - sx(128), y0 - y1, "#fffbeb", None, 0))
    p.append(text((sx(128) + sx(512)) / 2, y1 + 16, "容量瓶颈", 7.5, ORANGE[3], 700, "middle"))
    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (35, 40, 45):
        p.append(text(x0 - 8, sy(v) + 3, str(v), 7, MUTED, 400, "end"))

    s12 = [(36.7, 128), (40.0, 512), (41.3, 2048)]
    s36 = [(39.0, 128), (43.7, 512), (44.3, 2048)]
    for series, color in ((s12, GRAY[0]), (s36, ORANGE[0])):
        pts = [(sx(e), sy(v)) for v, e in series]
        p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts), color, 2.2))
        for x, y in pts:
            p.append(circle(x, y, 4, color))
    for e in (128, 512, 2048):
        p.append(text(sx(e), y0 + 16, str(e), 7, MUTED, 500, "middle"))
    p.append(text(sx(512) + 6, sy(43.7) - 8, "43.7", 7, ORANGE[3], 600))
    p.append(text(sx(2048) - 4, sy(44.3) - 10, "44.3", 7, ORANGE[3], 600, "end"))
    p.append(text(sx(2048) - 4, sy(41.3) + 14, "41.3", 7, GRAY[3], 600, "end"))
    p.append(text(430, 410, "灰：12L  橙：36L", 7, MUTED, 500))

    # bottom takeaway
    p.append(rect(40, 436, 670, 54, "#ffffff", GRAY[2], 8))
    p.append(text(56, 456, "12L：128→512 +3.3，512→2048 +1.3；36L：+4.7，+0.6", 7.5, BODY, 600))
    p.append(text(56, 476, "加专家偏帮高资源语言；加深度偏帮低资源迁移。先解容量瓶颈，再加深度。", 7.5, MUTED, 400))

    p.append(footer("容量瓶颈在 128 到 512 专家之间；这是该设置下的实验观察，不是定理", 524))
    return "".join(p)


def fig06_quality_cost():
    """Quality vs cost: 37B->600B sublinear, and comparison bars."""
    w, h = 750, 560
    p = [header(w, h, "质量与成本：16 倍参数，3.6 倍成本",
                "左：MoE 家族的成本-质量曲线；右：覆盖 100 种语言的三条路线")]

    # left panel
    p.append(rect(24, 92, 348, 380, "#f8fafc", GRAY[2], 10))
    p.append(text(40, 118, "MoE 家族：成本 vs ΔBLEU", 10, BLUE[3], 700))
    x0, x1 = 78, 344
    y0, y1 = 372, 168

    def sx(c):
        return x0 + (c / 25) * (x1 - x0)

    def sy(v):
        return y0 - (v - 6) / 9 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (8, 10, 12, 14):
        p.append(line(x0 - 4, sy(v), x0, sy(v), GRAY[0], 1))
        p.append(text(x0 - 8, sy(v) + 3, str(v), 6.8, MUTED, 400, "end"))
    for c in (5, 10, 15, 20, 25):
        p.append(text(sx(c), y0 + 15, str(c), 6.8, MUTED, 400, "middle"))
    p.append(text(210, 400, "TPU core-years", 7, MUTED, 400, "middle"))

    pts = [(6.1, 8.2, "37B"), (15.5, 12.9, "150B"), (22.4, 13.5, "600B")]
    p.append(polyline(" ".join(f"{sx(c):.1f},{sy(v):.1f}" for c, v, _ in pts), BLUE[0], 2.2))
    for c, v, label in pts:
        p.append(circle(sx(c), sy(v), 4.5, BLUE[0]))
        p.append(text(sx(c), sy(v) - 10, f"{label}  {v:.1f}", 7, BLUE[3], 600, "middle"))
    p.append(text(196, 186, "16× 参数 → 3.6× 成本", 8.5, RED[3], 700, "middle"))
    p.append(text(210, 310, "150B→600B 只 +0.6 BLEU", 7.5, ORANGE[3], 600, "middle"))

    # right panel: three routes
    p.append(rect(390, 92, 336, 380, "#f8fafc", GRAY[2], 10))
    p.append(text(406, 118, "覆盖 100 种语言的三条路线", 10, ORANGE[3], 700))
    p.append(text(406, 138, "成本为 TPU v3 core-years（对数刻度）", 7, MUTED, 400))

    routes = [
        ("600B MoE", 22.4, "44.3", BLUE),
        ("100 双语", 29.0, "30.8", GRAY),
        ("T(96L) 稠密", 235.5, "36.9", ORANGE),
    ]
    bx0, bx1 = 470, 690
    def bar(c):
        return (math.log10(c) - math.log10(5)) / (math.log10(300) - math.log10(5)) * (bx1 - bx0)

    for i, (name, cost, bleu, color) in enumerate(routes):
        y = 168 + i * 82
        p.append(text(406, y + 14, name, 8, color[3], 700))
        p.append(rect(bx0, y, bar(cost), 30, color[0], rx=4))
        p.append(text(bx0 + bar(cost) - 6, y + 20, f"{cost:g}", 7.2, "#ffffff", 700, "end"))
        p.append(text(406, y + 46, f"平均 BLEU {bleu}", 7, MUTED, 500))
    p.append(text(406, 416, "600B 比 100 个双语模型省 ~23%，", 7.2, BODY, 600))
    p.append(text(406, 432, "比稠密 T(96L) 省 ~10.5×；", 7.2, BODY, 600))
    p.append(text(406, 448, "但 150B 已很接近 600B。", 7.2, ORANGE[3], 600))

    p.append(footer("成本按核心数 × 墙钟折算；600B 用 2048 卡 4 天 = 22.4 core-years；T(96L) 约 235.5 core-years", 524))
    return "".join(p)


def fig07_efficiency():
    """Memory, step time / roofline, AllToAll scaling."""
    w, h = 750, 540
    p = [header(w, h, "效率：O(1) 显存、1.7× 步时、√D 通信",
                "专家数增加时每设备显存基本不变；16 倍规模步时 1.7 倍；AllToAll 是 O(√D)")]

    # panel A memory
    p.append(rect(20, 92, 228, 360, "#f8fafc", GRAY[2], 10))
    p.append(text(134, 116, "每设备显存（GB）", 9.5, BLUE[3], 700, "middle"))
    mem = [
        ("128E\n12L", 2.2, 2.3), ("512E\n12L", 2.2, 2.2),
        ("2048E\n12L", 2.3, 2.5), ("2048E\n24L", 4.3, 4.5),
        ("2048E\n36L", 6.2, 5.5), ("2048E\n60L", 9.5, 4.5),
    ]
    base = 380
    scale = 200 / 14.0
    for i, (label, wgt, act) in enumerate(mem):
        x = 38 + i * 34
        hw = wgt * scale
        ha = act * scale
        p.append(rect(x, base - hw - ha, 24, ha, RED[0], rx=2))
        p.append(rect(x, base - hw, 24, hw, BLUE[0], rx=2))
        p.append(text(x + 12, base + 14, label.replace("\n", " "), 5.8, MUTED, 500, "middle"))
    p.append(rect(40, 408, 10, 10, BLUE[0], rx=2))
    p.append(text(54, 416, "权重", 6.5, MUTED, 500))
    p.append(rect(96, 408, 10, 10, RED[0], rx=2))
    p.append(text(110, 416, "激活", 6.5, MUTED, 500))

    # panel B step time / roofline
    p.append(rect(260, 92, 228, 360, "#f8fafc", GRAY[2], 10))
    p.append(text(374, 116, "16× 规模：步时 1.7×", 9.5, ORANGE[3], 700, "middle"))
    groups = [("128E", 1.0, 70, TEAL), ("2048E", 1.7, 48, ORANGE)]
    for i, (label, t, roof, color) in enumerate(groups):
        gx = 292 + i * 104
        p.append(rect(gx, 340 - t / 2 * 150, 44, t / 2 * 150, color[0], rx=4))
        p.append(text(gx + 22, 340 - t / 2 * 150 - 8, f"{t:.1f}×", 8, color[3], 700, "middle"))
        p.append(text(gx + 22, 358, label, 7.5, MUTED, 600, "middle"))
    p.append(line(284, 340, 470, 340, GRAY[0], 1.2))
    p.append(text(374, 384, "相对步时（左条 = 1.0）", 7, MUTED, 400, "middle"))
    p.append(text(374, 410, "roofline 利用率：70% → 48%", 7.5, BODY, 600, "middle"))
    p.append(text(374, 428, "dispatch/combine 占比 16% → 36%", 7, RED[3], 600, "middle"))

    # panel C alltoall
    p.append(rect(500, 92, 228, 360, "#f8fafc", GRAY[2], 10))
    p.append(text(614, 116, "AllToAll ≈ O(√D)", 9.5, PURPLE[3], 700, "middle"))
    ax0, ax1, ay0, ay1 = 540, 706, 360, 168

    def lx(d):
        return ax0 + (math.log10(d) - math.log10(16)) / (math.log10(2048) - math.log10(16)) * (ax1 - ax0)

    def ly(t):
        return ay0 - (math.log10(t) / math.log10(12)) * (ay0 - ay1)

    p.append(line(ax0, ay0, ax1, ay0, GRAY[0], 1.1))
    p.append(line(ax0, ay0, ax0, ay1, GRAY[0], 1.1))
    ds = [16, 32, 64, 128, 256, 512, 1024, 2048]
    ts = [1, 1.4, 2, 2.8, 4, 5.6, 8, 9]
    p.append(polyline(" ".join(f"{lx(d):.1f},{ly(t):.1f}" for d, t in zip(ds, ts)), PURPLE[0], 2.2))
    for d in (16, 128, 2048):
        p.append(circle(lx(d), ly(dict(zip(ds, ts))[d]), 3.5, PURPLE[0]))
        p.append(text(lx(d), ay0 + 14, str(d), 6.5, MUTED, 500, "middle"))
    p.append(text(lx(2048) - 8, ly(9) + 16, "9×", 7.5, PURPLE[3], 700, "end"))
    p.append(text(lx(16) + 8, ly(1) - 12, "1×", 7, MUTED, 600))
    p.append(line(ax0 + 10, ay1 + 12, ax1 - 10, ay1 + 12, TEAL[0], 1.6, dashed=True))
    p.append(text(614, 156, "AllReduce ≈ O(1)", 7, TEAL[3], 600, "middle"))
    p.append(text(614, 396, "128× 分区，时间只增 9×", 7, BODY, 600, "middle"))

    p.append(footer("O(1) 显存是“随专家数”；随层数仍线性。rematerialization 用重算换显存：36L 28%，60L 34%", 508))
    return "".join(p)


def fig08_lineage():
    """Two lineage lanes from GShard."""
    w, h = 750, 480
    p = [header(w, h, "GShard 留下的两条线",
                "一条是编译器抽象（注解 + SPMD），一条是 Transformer MoE 配方")]

    # source
    p.append(rect(40, 208, 150, 64, BLUE[1], BLUE[2], 10))
    p.append(text(115, 234, "GShard", 12, BLUE[3], 700, "middle"))
    p.append(text(115, 252, "2020 · 600B", 7.5, MUTED, 600, "middle"))
    p.append(text(115, 266, "注解 + SPMD + MoE", 6.8, MUTED, 400, "middle"))

    # top lane: compilers
    p.append(text(400, 104, "编译器 / 系统线", 9.5, TEAL[3], 700, "middle"))
    p.append(line(190, 228, 246, 228, TEAL[0], 1.6))
    p.append(line(246, 228, 246, 150, TEAL[0], 1.6))
    p.append(line(246, 150, 280, 150, TEAL[0], 1.6, marker="arrow-teal"))
    top = [
        (280, 150, 170, "GSPMD 2021", "通用自动并行"),
        (480, 150, 170, "JAX sharding", "pjit / 分片注解"),
    ]
    for x, y, ww, label, sub in top:
        p.append(rect(x, y, ww, 58, TEAL[1], TEAL[2], 8))
        p.append(text(x + ww / 2, y + 24, label, 8.5, TEAL[3], 700, "middle"))
        p.append(text(x + ww / 2, y + 42, sub, 7, MUTED, 400, "middle"))
    p.append(line(450, 179, 480, 179, TEAL[0], 1.4, marker="arrow-teal"))

    # bottom lane: MoE
    p.append(text(400, 352, "MoE 模型线", 9.5, ORANGE[3], 700, "middle"))
    p.append(line(190, 252, 246, 252, ORANGE[0], 1.6))
    p.append(line(246, 252, 246, 296, ORANGE[0], 1.6))
    p.append(line(246, 296, 280, 296, ORANGE[0], 1.6, marker="arrow-orange"))
    bottom = [
        (280, "Switch 2021", "top-1 · 1.6T"),
        (372, "GLaM 2022", "1.2T / 97B"),
        (464, "ST-MoE 2022", "z-loss"),
        (556, "DeepSeekMoE", "细粒度 + 共享"),
        (648, "DeepSeek-V3", "671B / 37B"),
    ]
    for x, label, sub in bottom:
        p.append(rect(x, 268, 86, 58, ORANGE[1], ORANGE[2], 8))
        p.append(text(x + 43, 292, label, 7.2, ORANGE[3], 700, "middle"))
        p.append(text(x + 43, 310, sub, 6.5, MUTED, 400, "middle"))
        if x > 280:
            p.append(line(x - 8, 297, x, 297, ORANGE[0], 1.2, marker="arrow-orange"))

    # bottom notes
    p.append(rect(40, 388, 670, 42, "#ffffff", GRAY[2], 8))
    p.append(text(56, 406, "编译器线的关键词：模型代码不感知设备数；把切分和通信交给编译器。", 7.5, BODY, 600))
    p.append(text(56, 422, "模型线的关键词：容量与计算解耦；capacity factor、aux loss、AllToAll 专家并行沿用至今。", 7.5, MUTED, 400))

    p.append(footer("两条线不是互斥的：今天的 MoE 训练同时依赖 GSPMD 式自动分片和 GShard 式门控/容量", 456))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-moe-transformer": fig01_moe_transformer,
        "fig02-top2-gating": fig02_top2_gating,
        "fig03-spmd-vs-mpmd": fig03_spmd_vs_mpmd,
        "fig04-einsum-partition": fig04_einsum_partition,
        "fig05-scaling-axes": fig05_scaling_axes,
        "fig06-quality-cost": fig06_quality_cost,
        "fig07-efficiency": fig07_efficiency,
        "fig08-lineage": fig08_lineage,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
