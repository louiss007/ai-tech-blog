#!/usr/bin/env python3
"""Generate the seven diagrams for the Sparsely-Gated MoE article.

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


def path(d, fill="none", stroke=None, width=2, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<path d="{d}" fill="{fill}"{stroke_attr}{dash}/>'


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
def fig01_architecture():
    """MoE layer inside a stacked LSTM, plus an expanded MoE detail."""
    w, h = 750, 540
    p = [header(w, h, "稀疏门控 MoE：每个位置只选少数专家",
                "MoE 夹在两层 LSTM 之间；门控输出稀疏向量，只有 top-k 专家参与计算")]

    # top pipeline
    boxes = [
        (49, "词嵌入", BLUE),
        (183, "LSTM 1", TEAL),
        (317, "MoE 层", ORANGE),
        (451, "LSTM 2", TEAL),
        (585, "Softmax", PURPLE),
    ]
    for i, (x, label, color) in enumerate(boxes):
        p.append(rect(x, 96, 116, 54, color[1], color[2], 9))
        p.append(text(x + 58, 128, label, 12, color[3], 700, "middle"))
        if i:
            p.append(line(x - 18, 123, x - 2, 123, GRAY[0], 1.6,
                          marker="arrow-gray"))
    p.append(text(375, 172, "同一个 MoE 在每个时间步调用一次，不同位置可以路由到不同专家",
                  9, MUTED, 400, "middle"))

    # zoom
    p.append(line(375, 150, 375, 206, GRAY[0], 1.4, dashed=True))
    p.append(text(386, 184, "放大", 8.5, MUTED, 400))

    # detail panel
    p.append(rect(40, 210, 670, 292, "#f8fafc", GRAY[2], 12))
    p.append(text(58, 236, "MoE 层内部（只画 4 个专家；实际实验最多 65536 个）",
                  10.5, INK, 700))

    # input
    p.append(rect(60, 344, 82, 40, BLUE[1], BLUE[2], 8))
    p.append(text(101, 369, "x_t", 10, BLUE[3], 700, "middle"))

    # gate
    p.append(rect(176, 316, 124, 96, ORANGE[1], ORANGE[2], 9))
    p.append(text(238, 342, "门控 G(x)", 10.5, ORANGE[3], 700, "middle"))
    p.append(text(238, 361, "top-k + softmax", 8.5, ORANGE[3], 600, "middle"))
    p.append(text(238, 380, "只有 k 个非零", 8, MUTED, 400, "middle"))
    p.append(line(142, 364, 174, 364, GRAY[0], 1.4, marker="arrow-gray"))

    # input bus to experts
    p.append(line(320, 364, 348, 364, GRAY[0], 1.4))
    p.append(line(348, 268, 348, 462, GRAY[0], 1.4))
    expert_y = [252, 316, 380, 444]
    for y in expert_y:
        p.append(line(348, y + 23, 368, y + 23, GRAY[0], 1.3,
                      marker="arrow-gray"))

    # experts
    active = {0, 2}
    for i, y in enumerate(expert_y):
        selected = i in active
        fill = BLUE[1] if selected else "#ffffff"
        stroke = BLUE[0] if selected else GRAY[2]
        p.append(rect(370, y, 142, 46, fill, stroke, 8))
        p.append(text(441, y + 20, f"专家 E{i + 1}", 9.5,
                      BLUE[3] if selected else MUTED, 700, "middle"))
        p.append(text(441, y + 36, "选中" if selected else "跳过", 8,
                      BLUE[3] if selected else MUTED, 500, "middle"))
        if selected:
            p.append(line(300, 344 + i * 24, 368, y + 23, ORANGE[0], 1.2,
                          dashed=True, marker="arrow-orange"))
    p.append(text(300, 300, "门控选 top-k", 8, ORANGE[3], 600, "middle"))

    # output
    p.append(rect(548, 340, 142, 54, BLUE[1], BLUE[2], 9))
    p.append(text(619, 362, "y_t = Σ G_i E_i", 9, BLUE[3], 700, "middle"))
    p.append(text(619, 380, "加权求和", 8, MUTED, 400, "middle"))
    for y in (275, 399):
        p.append(line(512, y + 23, 546, 367, BLUE[0], 1.4,
                      marker="arrow-blue"))

    p.append(footer("每个 token 只算 top-k 个专家；专家数可以远大于 k，参数量与计算量因此解耦", 528))
    return "".join(p)


def fig02_gating():
    """Dense softmax gating vs noisy top-k sparse gating."""
    w, h = 750, 480
    p = [header(w, h, "两种门控：稠密 softmax vs 稀疏 noisy top-k",
                "top-k 制造稀疏；噪声让负载估计器 P(x,i) 可微")]

    def panel(x, title, subtitle, color):
        p.append(rect(x, 92, 330, 340, "#f8fafc", GRAY[2], 10))
        p.append(text(x + 16, 118, title, 11, color[3], 700))
        p.append(text(x + 16, 136, subtitle, 8.5, MUTED, 400))

    # left: dense
    panel(24, "Softmax 门控（稠密）", "所有专家都有非零权重", BLUE)
    p.append(rect(40, 168, 54, 34, BLUE[1], BLUE[2], 7))
    p.append(text(67, 190, "x", 10, BLUE[3], 700, "middle"))
    p.append(line(94, 185, 114, 185, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(rect(116, 160, 84, 50, "#ffffff", GRAY[2], 7))
    p.append(text(158, 181, "x · W_g", 8.5, INK, 600, "middle"))
    p.append(text(158, 197, "logits", 7.5, MUTED, 400, "middle"))
    p.append(line(200, 185, 220, 185, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(rect(222, 160, 116, 50, BLUE[1], BLUE[2], 7))
    p.append(text(280, 181, "Softmax", 8.5, BLUE[3], 700, "middle"))
    p.append(text(280, 197, "全部 > 0", 7.5, BLUE[3], 500, "middle"))
    p.append(line(280, 210, 280, 238, GRAY[0], 1.3, marker="arrow-gray"))

    # dense bars
    base = 352
    for i in range(8):
        bx = 48 + i * 36
        p.append(rect(bx, base - 66, 20, 66, BLUE[0], rx=3))
        p.append(text(bx + 10, base + 14, str(i + 1), 7.5, MUTED, 500, "middle"))
    p.append(text(165, 386, "8 / 8 个 gate 非零", 8.5, BLUE[3], 600, "middle"))
    p.append(mono(40, 414, "Gσ(x) = Softmax(x · Wg)", 8.5, BLUE[3], 600))

    # right: sparse
    panel(396, "Noisy Top-K（稀疏）", "只保留 top-k，其余置 -∞", ORANGE)
    p.append(rect(412, 168, 42, 34, ORANGE[1], ORANGE[2], 7))
    p.append(text(433, 190, "x", 9.5, ORANGE[3], 700, "middle"))
    p.append(line(454, 185, 470, 185, GRAY[0], 1.2, marker="arrow-gray"))
    p.append(rect(472, 158, 92, 54, "#ffffff", GRAY[2], 7))
    p.append(text(518, 177, "Wg + 噪声", 8, INK, 600, "middle"))
    p.append(text(518, 192, "Softplus", 7.5, MUTED, 400, "middle"))
    p.append(text(518, 205, "Wnoise", 7.5, MUTED, 400, "middle"))
    p.append(line(564, 185, 578, 185, GRAY[0], 1.2, marker="arrow-gray"))
    p.append(rect(580, 164, 62, 42, ORANGE[1], ORANGE[2], 7))
    p.append(text(611, 182, "top-k", 8, ORANGE[3], 700, "middle"))
    p.append(text(611, 196, "k=2", 7.5, ORANGE[3], 600, "middle"))
    p.append(line(642, 185, 656, 185, GRAY[0], 1.2, marker="arrow-gray"))
    p.append(rect(658, 168, 52, 34, BLUE[1], BLUE[2], 7))
    p.append(text(684, 189, "softmax", 7, BLUE[3], 700, "middle"))
    p.append(line(684, 202, 684, 238, GRAY[0], 1.3, marker="arrow-gray"))

    # sparse bars
    heights = [0, 0, 112, 0, 0, 96, 0, 0]
    for i, bh in enumerate(heights):
        bx = 420 + i * 36
        if bh:
            p.append(rect(bx, base - bh, 20, bh, ORANGE[0], rx=3))
            p.append(text(bx + 10, base - bh - 6, f"{(0.16 + bh / 700):.2f}",
                          7.5, ORANGE[3], 600, "middle"))
        else:
            p.append(rect(bx, base - 3, 20, 3, GRAY[2], rx=1))
        p.append(text(bx + 10, base + 14, str(i + 1), 7.5, MUTED, 500, "middle"))
    p.append(text(537, 386, "2 / 8 个 gate 非零", 8.5, ORANGE[3], 600, "middle"))
    p.append(mono(412, 414, "G = Softmax(KeepTopK(H(x), k))", 8.5, ORANGE[3], 600))

    p.append(footer("噪声不是为了正则，而是为了让负载估计器 P(x,i) 可微；k 固定，所以不需要逐样本稀疏损失", 462))
    return "".join(p)


def fig03_shrinking_batch():
    """Naive slicing vs combined data + model parallel batch."""
    w, h = 750, 500
    p = [header(w, h, "shrinking batch：让每个专家看到更大的 batch",
                "朴素实现每个专家只收到 k·b/n；合并数据并行与模型并行后收到 k·b·d/n")]

    def panel(x, title, color):
        p.append(rect(x, 92, 330, 330, "#f8fafc", GRAY[2], 10))
        p.append(text(x + 16, 118, title, 10, color[3], 700))

    panel(24, "朴素 MoE：每个专家只看到一小片", GRAY)
    panel(396, "数据并行 + 模型并行：合并 batch", BLUE)

    def devices(x0, color):
        for i in range(3):
            x = x0 + i * 78
            p.append(rect(x, 136, 62, 36, color[1], color[2], 7))
            p.append(text(x + 31, 152, f"卡 {i + 1}", 8, color[3], 600, "middle"))
            p.append(text(x + 31, 166, "batch b", 7, MUTED, 400, "middle"))

    devices(40, GRAY)
    devices(412, BLUE)

    # left: slice bar and experts
    p.append(rect(44, 202, 286, 34, "#ffffff", GRAY[2], 7))
    p.append(text(187, 223, "按 k/n 切片，各自只算一部分", 8.5, BODY, 600, "middle"))
    for i in range(3):
        p.append(line(71 + i * 78, 172, 71 + i * 78, 200, GRAY[0], 1.2,
                      marker="arrow-gray"))
    for i in range(4):
        x = 45 + i * 68
        p.append(rect(x, 282, 56, 44, "#ffffff", GRAY[2], 7))
        p.append(text(x + 28, 309, f"E{i + 1}", 8.5, MUTED, 600, "middle"))
        p.append(line(x + 28, 236, x + 28, 280, GRAY[0], 1.2,
                      marker="arrow-gray"))
    p.append(text(187, 350, "每个专家 ≈ k·b / n", 9, GRAY[3], 700, "middle"))
    p.append(text(187, 370, "n 越大，专家 batch 越小", 8, MUTED, 400, "middle"))
    p.append(text(187, 390, "GPU 打不满", 8, RED[0], 600, "middle"))

    # right: merge bar and experts
    p.append(rect(416, 202, 294, 34, BLUE[1], BLUE[2], 7))
    p.append(text(563, 223, "同步合并：batch = d·b", 8.5, BLUE[3], 700, "middle"))
    for i in range(3):
        p.append(line(443 + i * 78, 172, 443 + i * 78, 200, BLUE[0], 1.2,
                      marker="arrow-blue"))
    for i in range(4):
        x = 417 + i * 70
        p.append(rect(x, 282, 58, 44, BLUE[1], BLUE[2], 7))
        p.append(text(x + 29, 309, f"E{i + 1}", 8.5, BLUE[3], 700, "middle"))
        p.append(line(x + 29, 236, x + 29, 280, BLUE[0], 1.2,
                      marker="arrow-blue"))
    p.append(text(563, 350, "每个专家 ≈ k·b·d / n", 9, BLUE[3], 700, "middle"))
    p.append(text(563, 370, "专家数随设备数同比增加", 8, MUTED, 400, "middle"))
    p.append(text(563, 390, "每卡 batch / 显存 / step time 不变", 8, MUTED, 400, "middle"))

    # d x arrow
    p.append(line(356, 260, 390, 260, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(373, 248, "d 倍", 9, BLUE[3], 700, "middle"))

    p.append(footer("卷积性再乘 unroll 步数；循环 MoE 用 activation recomputation 换 batch", 466))
    return "".join(p)


def fig04_load_balance():
    """Collapsed routing vs balanced routing with two CV^2 losses."""
    w, h = 750, 480
    p = [header(w, h, "负载塌缩与两个 CV² 损失",
                "没有均衡损失时，一个专家可能承担 17.8 倍的平均负载，并自我强化")]

    def panel(x, title, subtitle, color):
        p.append(rect(x, 92, 330, 300, "#f8fafc", GRAY[2], 10))
        p.append(text(x + 16, 118, title, 10.5, color[3], 700))
        p.append(text(x + 16, 136, subtitle, 8.5, MUTED, 400))

    panel(24, "没有均衡损失", "门控塌缩会自我强化", RED)
    panel(396, "importance + load", "两个软约束把负载拉平", BLUE)

    base = 352
    # left bars: one huge
    left = [0.20, 0.12, 0.16, 17.8, 0.10, 0.14, 0.11, 0.13]
    for i, v in enumerate(left):
        bx = 48 + i * 36
        bh = max(3, v / 17.8 * 180)
        color = RED[0] if i == 3 else GRAY[0]
        p.append(rect(bx, base - bh, 20, bh, color, rx=3))
        p.append(text(bx + 10, base + 14, str(i + 1), 7.5, MUTED, 500, "middle"))
    p.append(text(172, 158, "17.8×", 11, RED[3], 700, "middle"))
    p.append(line(172, 166, 168, 342, RED[0], 1.2, dashed=True))
    p.append(text(172, 386, "最大 / 平均 = 17.80；困惑度 39.8", 8.5, RED[3], 600, "middle"))

    # right bars: balanced
    right = [1.05, 0.98, 1.02, 1.14, 1.01, 0.99, 1.08, 1.03]
    for i, v in enumerate(right):
        bx = 420 + i * 36
        bh = v / 1.2 * 120
        p.append(rect(bx, base - bh, 20, bh, BLUE[0], rx=3))
        p.append(text(bx + 10, base + 14, str(i + 1), 7.5, MUTED, 500, "middle"))
    p.append(line(412, base - 120, 690, base - 120, GRAY[0], 1, dashed=True))
    p.append(text(680, base - 128, "平均 = 1.0", 7.5, MUTED, 400, "end"))
    p.append(text(545, 386, "最大 / 平均 = 1.14；困惑度 35.6", 8.5, BLUE[3], 600, "middle"))

    # two losses
    p.append(line(356, 240, 390, 240, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(373, 228, "两个损失", 8.5, BLUE[3], 700, "middle"))

    p.append(rect(40, 404, 670, 40, "#f8fafc", GRAY[2], 8))
    p.append(mono(56, 421, "L_importance = w · CV(Importance(X))²", 8.5, BLUE[3], 600))
    p.append(mono(56, 437, "L_load       = w · CV(Load(X))²", 8.5, BLUE[3], 600))
    p.append(text(420, 421, "Importance = Σ_x G(x)_i", 8.5, ORANGE[3], 600))
    p.append(text(420, 437, "Load 用噪声 CDF 做平滑估计", 8.5, ORANGE[3], 600))

    p.append(footer("Table 6：0 / 0 时 39.8 / 17.80；0.1 + 0.1 时 35.6 / 1.14；w 是手调超参", 468))
    return "".join(p)


def fig05_1b_results():
    """1B Word: capacity vs perplexity, compute vs perplexity."""
    w, h = 750, 560
    p = [header(w, h, "1B Word：容量与算力的两条曲线",
                "左图固定约 8M ops/timestep；右图固定 4B 参数的高容量")]

    # left panel
    p.append(rect(24, 92, 340, 400, "#f8fafc", GRAY[2], 10))
    p.append(text(40, 118, "固定算力：容量 vs 困惑度", 10.5, BLUE[3], 700))
    p.append(text(40, 136, "测试困惑度，10 epoch", 8.5, MUTED, 400))

    lx0, lx1 = 78, 344
    ly0, ly1 = 360, 170
    p.append(line(lx0, ly0, lx1, ly0, GRAY[0], 1.2))
    p.append(line(lx0, ly0, lx0, ly1, GRAY[0], 1.2))
    for ppl in (35, 40, 45):
        y = ly0 - (ppl - 34) / 12 * (ly0 - ly1)
        p.append(line(lx0 - 5, y, lx0, y, GRAY[0], 1.1))
        p.append(text(lx0 - 9, y + 3, str(ppl), 7.5, MUTED, 400, "end"))

    models = [
        ("4", 45.0), ("32", 39.7), ("256", 35.7),
        ("256h", 36.0), ("1024h", 34.6), ("4096h", 34.1),
    ]
    pts = []
    for i, (label, ppl) in enumerate(models):
        x = 96 + i * 48
        y = ly0 - (ppl - 34) / 12 * (ly0 - ly1)
        pts.append((x, y))
        p.append(text(x, ly0 + 16, label, 7.5, MUTED, 500, "middle"))
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts),
                      BLUE[0], 2))
    for i, ((x, y), (label, ppl)) in enumerate(zip(pts, models)):
        p.append(circle(x, y, 4, BLUE[0]))
        p.append(text(x, y - 10, f"{ppl:.1f}", 7.5,
                      BLUE[3] if i >= 3 else GRAY[3], 600, "middle"))
    p.append(text(300, 232, "−24%", 10, RED[3], 700, "middle"))
    p.append(line(104, 172, 330, 172, RED[0], 1.2, dashed=True))
    p.append(text(216, 390, "MoE-4 45.0 → MoE-4096-h 34.1", 8, BODY, 600, "middle"))

    # right panel
    p.append(rect(386, 92, 340, 400, "#f8fafc", GRAY[2], 10))
    p.append(text(402, 118, "固定容量（4B）：算力 vs 困惑度", 10.5, ORANGE[3], 700))
    p.append(text(402, 136, "测试困惑度", 8.5, MUTED, 400))

    rx0, rx1 = 448, 714
    ry0, ry1 = 360, 170

    def sx(v):
        return rx0 + (math.log10(v) - math.log10(2)) / (
            math.log10(160) - math.log10(2)) * (rx1 - rx0)

    def sy(v):
        return ry0 - (v - 28) / 27 * (ry0 - ry1)

    p.append(line(rx0, ry0, rx1, ry0, GRAY[0], 1.2))
    p.append(line(rx0, ry0, rx0, ry1, GRAY[0], 1.2))
    for ppl in (30, 35, 40, 45, 50):
        y = sy(ppl)
        p.append(line(rx0 - 5, y, rx0, y, GRAY[0], 1.1))
        p.append(text(rx0 - 9, y + 3, str(ppl), 7.5, MUTED, 400, "end"))
    for v, label in ((10, "10M"), (100, "100M")):
        x = sx(v)
        p.append(text(x, ry0 + 16, label, 7.5, MUTED, 500, "middle"))

    published = [(2.4, 54.1), (4.7, 48.2), (9.4, 43.7), (151, 30.6)]
    moe = [(8.9, 34.1), (33.8, 31.3), (142.7, 28.0)]
    for series, color, marker in ((published, ORANGE[0], "arrow-orange"),
                                  (moe, BLUE[0], "arrow-blue")):
        pts = [(sx(v), sy(ppl)) for v, ppl in series]
        p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts),
                          color, 2.2))
        for (x, y) in pts:
            p.append(circle(x, y, 4, color))

    p.append(text(sx(2.4) - 4, sy(54.1) - 10, "54.1", 7.5, ORANGE[3], 600, "end"))
    p.append(text(sx(4.7), sy(48.2) - 10, "48.2", 7.5, ORANGE[3], 600, "middle"))
    p.append(text(sx(9.4), sy(43.7) - 10, "43.7", 7.5, ORANGE[3], 600, "middle"))
    p.append(text(sx(151) - 2, sy(30.6) - 8, "30.6", 7.5, ORANGE[3], 600, "end"))
    p.append(text(sx(8.9) - 4, sy(34.1) - 10, "34.1", 7.5, BLUE[3], 600, "end"))
    p.append(text(sx(33.8), sy(31.3) + 14, "31.3", 7.5, BLUE[3], 600, "middle"))
    p.append(text(sx(142.7) - 2, sy(28.0) - 8, "28.0", 7.5, BLUE[3], 600, "end"))

    p.append(text(sx(8.9), 206, "6%", 10, RED[3], 700, "middle"))
    p.append(line(sx(8.9), 214, sx(8.9), sy(34.1) - 10, RED[0], 1.2, dashed=True))

    # legend
    p.append(line(402, 394, 424, 394, ORANGE[0], 2.2))
    p.append(text(430, 398, "已发表 LSTM", 8, BODY, 600))
    p.append(line(402, 414, 424, 414, BLUE[0], 2.2))
    p.append(text(430, 418, "MoE 4B", 8, BODY, 600))
    p.append(text(402, 440, "注意：ops/timestep 只数前向乘加，", 8, MUTED, 400))
    p.append(text(402, 456, "TFLOPS 的统计包含反向与 softmax。", 8, MUTED, 400))

    p.append(footer("MoE-4096-h：4.3B 参数 / 8.9M ops，参数约为 MoE-4 的 512 倍，算力约 1.06 倍", 535))
    return "".join(p)


def fig06_100b():
    """100B Word: experts vs perplexity, sweet spot at 65536."""
    w, h = 750, 540
    p = [header(w, h, "100B Word：65536 个专家是甜点",
                "100B 词上，困惑度随专家数下降到 65536，再往上反而变差")]

    p.append(rect(40, 92, 670, 340, "#f8fafc", GRAY[2], 10))
    x0, x1 = 88, 690
    y0, y1 = 360, 140

    def sx(v):
        return x0 + (math.log10(v) - math.log10(8)) / (
            math.log10(131072) - math.log10(8)) * (x1 - x0)

    def sy(v):
        return y0 - (v - 28) / 20 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for ppl in (30, 35, 40, 45):
        y = sy(ppl)
        p.append(line(x0 - 5, y, x0, y, GRAY[0], 1.1))
        p.append(text(x0 - 9, y + 3, str(ppl), 7.5, MUTED, 400, "end"))

    series = [
        (8, 47.0), (32, 40.4), (256, 35.3), (1024, 32.7),
        (4096, 30.9), (16384, 29.7), (65536, 28.9), (131072, 29.2),
    ]
    pts = [(sx(v), sy(ppl)) for v, ppl in series]
    p.append(polyline(" ".join(f"{x:.1f},{y:.1f}" for x, y in pts),
                      BLUE[0], 2.2))
    for i, ((x, y), (v, ppl)) in enumerate(zip(pts, series)):
        if i == 6:
            p.append(circle(x, y, 8, "#ffffff", RED[0], 2.4))
        p.append(circle(x, y, 4.5, BLUE[0]))
        if i == 0:
            p.append(text(x + 6, y - 10, "47.0 基线", 8, MUTED, 600))
        elif i == 6:
            p.append(text(x - 10, y - 26, "68.8B", 7.5, RED[3], 600, "end"))
            p.append(text(x - 10, y - 10, "28.9", 8.5, RED[3], 700, "end"))
        elif i == 7:
            p.append(text(x + 8, y - 26, "137.7B", 7.5, MUTED, 600))
            p.append(text(x + 8, y - 10, "29.2", 8, MUTED, 600))
        else:
            p.append(text(x, y - 10, f"{ppl:.1f}", 7.5, MUTED, 500, "middle"))

    for v, label in ((32, "32"), (256, "256"), (1024, "1024"),
                     (4096, "4096"), (16384, "16K"),
                     (65536, "65536"), (131072, "131K")):
        p.append(text(sx(v), y0 + 16, label, 7.5, MUTED, 500, "middle"))

    # vertical -39% bracket at 65536
    p.append(line(sx(65536), sy(47.0), sx(65536), sy(28.9),
                  RED[0], 1.2, dashed=True))
    p.append(text(sx(65536) + 8, (sy(47.0) + sy(28.9)) / 2, "−39%",
                  10, RED[3], 700))
    p.append(text(sx(65536) + 8, (sy(47.0) + sy(28.9)) / 2 + 16,
                  "vs 基线 47.0", 7.5, RED[3], 600))

    # upper-right note
    p.append(text(440, 166, "65536 是甜点：68.8B 参数", 8.5, RED[3], 700))
    p.append(text(440, 184, "131072 太稀疏：29.2，效率 0.30", 8.5, MUTED, 600))

    # bottom notes
    p.append(rect(60, 444, 630, 26, "#ffffff", GRAY[2], 6))
    p.append(text(76, 461, "65536 专家时层稀疏度 4 / 65536 ≈ 0.0061%，即 99.994% 的专家不参与当前 token",
                  8, BODY, 600))
    p.append(text(76, 486, "131072 专家效率掉到 0.30 TFLOPS/GPU，论文说是 batch 没随 GPU 数同比放大",
                  8, MUTED, 400))

    p.append(footer("所有模型约 8M ops/timestep；1B 词只能喂到约 10 亿参数，100B 词能喂到约 688 亿", 524))
    return "".join(p)


def fig07_specialization():
    """Three expert context cards from Table 9."""
    w, h = 750, 540
    p = [header(w, h, "专家学到的不是随机哈希，而是语法与语义",
                "Table 9：按 G(x)_i 排序的 top contexts；三个 2048 专家中的例子")]

    cards = [
        ("Expert 381", "创新 / 研究", BLUE,
         ["with researchers", "to innovation", "the generation of",
          "technology innovations", "support innovation"]),
        ("Expert 752", "领导 / 核心", ORANGE,
         ["plays a core", "plays a critical", "provides a legislative",
          "assume a leadership", "played a vital"]),
        ("Expert 2004", "快速 / 剧烈", TEAL,
         ["rapidly growing", "to swiftly", "to drastically",
          "the fastest", "quick access"]),
    ]

    for i, (eid, tag, color, lines) in enumerate(cards):
        x = 30 + i * 230
        p.append(rect(x, 100, 220, 370, "#ffffff", color[2], 12))
        p.append(rect(x, 100, 220, 62, color[1], color[2], 12))
        p.append(rect(x, 142, 220, 20, color[1], None, 0))
        p.append(text(x + 16, 128, eid, 12, color[3], 700))
        p.append(text(x + 16, 148, "编码器 MoE · 2048 专家之一", 7.5, MUTED, 400))

        for j, ctx in enumerate(lines):
            y = 196 + j * 32
            p.append(circle(x + 18, y - 4, 2.5, color[0]))
            p.append(mono(x + 28, y, ctx, 8.5, BODY, 500))

        p.append(rect(x + 16, 388, 188, 34, color[1], color[2], 17))
        p.append(text(x + 110, 409, tag, 9, color[3], 700, "middle"))
        p.append(text(x + 16, 444, "门控值最高的上下文", 7.5, MUTED, 400))

    p.append(footer("定性证据：能说明“专家会专业化”，不能说明专业化程度、使用率或跨层稳定性", 516))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-architecture": fig01_architecture,
        "fig02-gating": fig02_gating,
        "fig03-shrinking-batch": fig03_shrinking_batch,
        "fig04-load-balance": fig04_load_balance,
        "fig05-1b-results": fig05_1b_results,
        "fig06-100b": fig06_100b,
        "fig07-specialization": fig07_specialization,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
