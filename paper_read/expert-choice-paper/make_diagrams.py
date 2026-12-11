#!/usr/bin/env python3
"""Generate the six diagrams for the Expert Choice article.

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
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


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


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None,
         opacity=1.0):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}" stroke-opacity="{opacity}"'
        f'{dash}{mark}/>'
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
    {text(width / 2, 38, title, 23, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 12, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def panel(x, y, w, h, title, color, fill="#f8fafc"):
    return (
        rect(x, y, w, h, fill, GRID[2], 10)
        + text(x + w / 2, y + 26, title, 10.5, color[3], 700, "middle")
    )


# ---------------------------------------------------------------- figure 1
def fig01_token_vs_expert():
    """Token-choice vs expert-choice bipartite routing."""
    w, h = 750, 620
    p = [header(w, h, "Token-choice vs Expert-choice：谁来做选择",
                "8 个 token、4 个专家、平均每个 token 2 个专家；左边 token 选专家，右边专家选 token")]

    def draw_panel(x0, title, mode):
        p.append(panel(x0, 92, 330, 470, title, ORANGE if mode == "expert" else BLUE))
        # experts
        expert_x = [x0 + 22, x0 + 100, x0 + 178, x0 + 256]
        for i, ex in enumerate(expert_x):
            fill = ORANGE[1] if mode == "expert" else BLUE[1]
            stroke = ORANGE[0] if mode == "expert" else BLUE[0]
            p.append(rect(ex, 136, 54, 42, fill, stroke, 7))
            p.append(text(ex + 27, 154, f"E{i + 1}", 9, BODY, 700, "middle"))
            if mode == "token":
                load = [3, 8, 4, 1][i]
                color = RED[3] if load > 4 else (GREEN[3] if load < 4 else BODY)
                label = f"{load}/4"
                if load > 4:
                    label += " 溢出"
                p.append(text(ex + 27, 168, label, 6.4, color, 600, "middle"))
            else:
                p.append(text(ex + 27, 168, "4/4", 6.4, GREEN[3], 600, "middle"))

        # router bar (between experts and tokens)
        p.append(rect(x0 + 34, 230, 262, 30, GREEN[1], GREEN[2], 7))
        if mode == "token":
            p.append(text(x0 + 165, 249, "Router：每个 token 独立 top-2", 7.4, GREEN[3], 700, "middle"))
        else:
            p.append(text(x0 + 165, 249, "Router：每个专家对全 batch 取 top-4", 7.2, GREEN[3], 700, "middle"))

        # tokens
        token_x = [x0 + 18 + i * 36 for i in range(8)]
        p.append(text(x0 + 165, 316, "token", 7.5, MUTED, 600, "middle"))
        for i, tx in enumerate(token_x):
            p.append(rect(tx, 330, 28, 26, "#ffffff", GRAY[2], 5))
            p.append(text(tx + 14, 347, f"t{i + 1}", 7, BODY, 600, "middle"))

        # links
        if mode == "token":
            # token -> router -> experts; draw token-to-expert directly for clarity
            # 8 tokens x 2 experts; counts E1=3, E2=8, E3=4, E4=1
            links = [
                (0, 0), (0, 1),
                (1, 0), (1, 1),
                (2, 0), (2, 1),
                (3, 1), (3, 2),
                (4, 1), (4, 2),
                (5, 1), (5, 2),
                (6, 1), (6, 2),
                (7, 1), (7, 3),
            ]
            for ti, ei in links:
                tx = token_x[ti] + 14
                ex = expert_x[ei] + 27
                p.append(line(tx, 330, ex, 180, BLUE[0], 1.1, opacity=0.55))
            # overflow markers
            p.append(text(expert_x[3] + 27, 200, "几乎空闲", 6.4, RED[3], 600, "middle"))
            # token expert counts
            counts = [2, 2, 2, 2, 2, 2, 2, 2]
            for i, tx in enumerate(token_x):
                p.append(text(tx + 14, 372, str(counts[i]), 6.4, MUTED, 500, "middle"))
            p.append(text(x0 + 165, 390, "每个 token 固定 2 个专家", 7, MUTED, 500, "middle"))
        else:
            # expert -> token: each expert picks 4
            picks = {
                0: [0, 1, 2, 3],
                1: [0, 1, 4, 5],
                2: [0, 2, 4, 6],
                3: [1, 3, 5, 6],
            }
            for ei, tis in picks.items():
                for ti in tis:
                    tx = token_x[ti] + 14
                    ex = expert_x[ei] + 27
                    p.append(line(ex, 178, tx, 330, ORANGE[0], 1.1, opacity=0.55))
            counts = [3, 3, 2, 2, 2, 2, 2, 0]
            for i, tx in enumerate(token_x):
                color = RED[3] if counts[i] == 0 else (ORANGE[3] if counts[i] >= 3 else MUTED)
                p.append(text(tx + 14, 372, str(counts[i]), 6.4, color, 600, "middle"))
            p.append(text(x0 + 165, 390, "每个 token 的专家数可变；t8 为 0", 7, MUTED, 500, "middle"))
            p.append(text(expert_x[0] + 27, 200, "每个桶恰好 4 个", 6.4, GREEN[3], 700, "middle"))

        # bottom note
        if mode == "token":
            p.append(rect(x0 + 22, 416, 286, 70, "#ffffff", GRID[2], 8))
            p.append(text(x0 + 36, 438, "问题：E2 过载、E4 空闲", 7.4, RED[3], 700))
            p.append(text(x0 + 36, 456, "辅助损失只能“劝”，容量只能“卡”；", 7.0, BODY, 400))
            p.append(text(x0 + 36, 472, "溢出 token 被丢弃，step 被最忙专家拖慢。", 7.0, BODY, 400))
        else:
            p.append(rect(x0 + 22, 416, 286, 70, "#ffffff", GRID[2], 8))
            p.append(text(x0 + 36, 438, "优点：每个专家恰好 k 个 token", 7.4, GREEN[3], 700))
            p.append(text(x0 + 36, 456, "负载均衡由构造保证；token 按亲和度", 7.0, BODY, 400))
            p.append(text(x0 + 36, 472, "拿到可变专家数，不需要辅助损失。", 7.0, BODY, 400))

        p.append(text(x0 + 165, 520, "上排：专家；中排：路由器；下排：token", 6.8, MUTED, 400, "middle"))
        p.append(text(x0 + 165, 536, "同一批 token、同一总计算（16 次分配）", 6.8, MUTED, 400, "middle"))

    draw_panel(24, "token-choice：token 选专家", "token")
    draw_panel(396, "expert-choice：专家选 token", "expert")

    p.append(footer("token-choice 的均衡是“涌现 + 补丁”；expert-choice 的均衡是“构造”；代价是后者依赖整个 batch", 592))
    return "".join(p)


# ---------------------------------------------------------------- figure 2
def fig02_routing_matrix():
    """S, S^T, top-k, and the P gather/scatter pipeline."""
    w, h = 750, 650
    p = [header(w, h, "路由矩阵：从 S 到 S^T，再到 P",
                "S = softmax(X·W_g)；对 S^T 的每一行取 top-k；P 负责 gather 与 scatter")]

    values = [
        [0.40, 0.25, 0.20, 0.15],
        [0.10, 0.45, 0.30, 0.15],
        [0.20, 0.30, 0.35, 0.15],
        [0.15, 0.20, 0.25, 0.40],
        [0.30, 0.40, 0.20, 0.10],
        [0.10, 0.20, 0.45, 0.25],
        [0.25, 0.15, 0.20, 0.40],
        [0.15, 0.25, 0.30, 0.30],
    ]
    selected = [[False] * 4 for _ in range(8)]
    for e in range(4):
        col = sorted(range(8), key=lambda r: values[r][e], reverse=True)[:4]
        for r in col:
            selected[r][e] = True

    def heatmap(x0, y0, rows, cols, row_labels, col_labels, title, color):
        p.append(panel(x0, y0, 330, 240, title, color))
        cw, ch = 44, 21
        gx, gy = x0 + 46, y0 + 50
        for c, lab in enumerate(col_labels):
            p.append(text(gx + c * cw + cw / 2, gy - 8, lab, 7, MUTED, 600, "middle"))
        for r, lab in enumerate(row_labels):
            p.append(text(gx - 8, gy + r * ch + 14, lab, 7, MUTED, 500, "end"))
        for r in range(rows):
            for c in range(cols):
                v = values[r][c]
                sel = selected[r][c]
                fill = "#fef3c7" if sel else "#ffffff"
                stroke = ORANGE[0] if sel else GRID[2]
                p.append(rect(gx + c * cw, gy + r * ch, cw - 2, ch - 2, fill, stroke, 3))
                p.append(text(gx + c * cw + cw / 2 - 1, gy + r * ch + 14,
                              f"{v:.2f}", 6.4, ORANGE[3] if sel else MUTED,
                              700 if sel else 400, "middle"))
        p.append(text(x0 + 165, y0 + 224, "高亮 = 被选中的 top-k", 6.8, MUTED, 400, "middle"))

    heatmap(24, 92, 8, 4, [f"t{i + 1}" for i in range(8)], ["E1", "E2", "E3", "E4"],
            "S：n×e（每个 token 一行）", BLUE)
    # transpose
    p.append(text(354, 210, "转置", 8, BODY, 700, "middle"))
    p.append(line(330, 210, 376, 210, BLUE[0], 1.6, marker="arrow-blue"))

    # build transposed display from values
    p.append(panel(396, 92, 330, 240, "S^T：e×n（每个专家一行，取 top-4）", ORANGE))
    cw, ch = 30, 21
    gx, gy = 396 + 46, 92 + 50
    for c in range(8):
        p.append(text(gx + c * cw + cw / 2, gy - 8, f"t{c + 1}", 6.4, MUTED, 500, "middle"))
    for e in range(4):
        p.append(text(gx - 8, gy + e * ch + 14, f"E{e + 1}", 6.8, MUTED, 600, "end"))
    for e in range(4):
        for t in range(8):
            v = values[t][e]
            sel = selected[t][e]
            fill = "#fef3c7" if sel else "#ffffff"
            stroke = ORANGE[0] if sel else GRID[2]
            p.append(rect(gx + t * cw, gy + e * ch, cw - 2, ch - 2, fill, stroke, 3))
            p.append(text(gx + t * cw + cw / 2 - 1, gy + e * ch + 14,
                          f"{v:.2f}", 5.2, ORANGE[3] if sel else MUTED,
                          700 if sel else 400, "middle"))
    p.append(text(561, 300, "每行恰好 4 个高亮（k=4）", 6.8, ORANGE[3], 600, "middle"))

    # bottom pipeline
    p.append(panel(24, 352, 702, 236, "从 P 到输出：gather → 专家 FFN → scatter", GREEN))
    steps = [
        (46, "X[n×d]", "输入 token", BLUE),
        (166, "P·X", "gather 到专家", TEAL),
        (286, "X_in[e×k×d]", "每个专家 k 个 token", ORANGE),
        (436, "FFN × e", "GeLU(X·W1)·W2", PURPLE),
        (586, "P^T / G", "加权 scatter 回 token", GREEN),
    ]
    for i, (x, title, sub, color) in enumerate(steps):
        p.append(rect(x, 408, 112, 58, color[1], color[2], 8))
        p.append(text(x + 56, 430, title, 8.2, color[3], 700, "middle"))
        p.append(text(x + 56, 448, sub, 6.4, MUTED, 400, "middle"))
        if i < len(steps) - 1:
            p.append(line(x + 114, 437, x + 150, 437, GRAY[0], 1.5, marker="arrow-gray"))

    p.append(rect(46, 494, 652, 72, "#ffffff", GRID[2], 8))
    p.append(text(60, 516, "X_in = P · X：P 是 e×k×n 的 one-hot；每个专家拿到 k 个 token。", 7.6, BODY, 700))
    p.append(text(60, 536, "X_out[l,d] = Σ P[i,j,l] · G[i,j] · X_e[i,j,d]：同一个 token 可以被多个专家写回。", 7.4, BODY, 400))
    p.append(text(60, 554, "G 直接取自 S 的 softmax 分数，没有在选中专家之间重新归一化；权重和 ≤ 1。", 7.2, ORANGE[3], 600))

    p.append(footer("token-choice 对行取 top-k；expert-choice 对列取 top-k；矩阵转置就是整篇论文的核心操作", 620))
    return "".join(p)


# ---------------------------------------------------------------- figure 3
def fig03_routing_distribution():
    """Per-expert bucket fill and per-token expert count distribution."""
    w, h = 750, 600
    p = [header(w, h, "负载均衡与 token 级异构",
                "左边：专家桶是否装满；右边：每个 token 被几个专家选中（示意，按论文文字重绘）")]

    # left: bucket fill
    p.append(panel(24, 92, 350, 400, "专家桶：容量 4", BLUE))
    p.append(text(199, 128, "token-choice", 8.5, BLUE[3], 700, "middle"))
    p.append(text(199, 144, "E2 溢出、E4 空闲", 6.6, RED[3], 600, "middle"))
    loads = [2, 8, 5, 1]
    for e, load in enumerate(loads):
        x = 48 + e * 80
        p.append(text(x + 28, 176, f"E{e + 1}", 7.2, BODY, 700, "middle"))
        for s in range(4):
            y = 190 + s * 22
            filled = s < min(load, 4)
            p.append(rect(x, y, 56, 17, BLUE[1] if filled else "#ffffff",
                          BLUE[0] if filled else GRID[2], 3))
            if filled:
                p.append(text(x + 28, y + 12, "✓", 6.2, BLUE[3], 700, "middle"))
        if load > 4:
            p.append(text(x + 28, 286, f"+{load - 4} 溢出", 6.2, RED[3], 700, "middle"))
        elif load == 4:
            p.append(text(x + 28, 286, "满", 6.2, GREEN[3], 600, "middle"))
        else:
            p.append(text(x + 28, 286, "有空位", 5.8, RED[3], 500, "middle"))

    p.append(text(199, 330, "expert-choice", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(199, 346, "每个桶恰好 4 个", 6.6, GREEN[3], 600, "middle"))
    for e in range(4):
        x = 48 + e * 80
        p.append(text(x + 28, 374, f"E{e + 1}", 7.2, BODY, 700, "middle"))
        for s in range(4):
            y = 388 + s * 22
            p.append(rect(x, y, 56, 17, ORANGE[1], ORANGE[0], 3))
            p.append(text(x + 28, y + 12, "✓", 6.2, ORANGE[3], 700, "middle"))

    p.append(text(199, 456, "token-choice 的瓶颈在“最忙的专家”；", 7.0, BODY, 500, "middle"))
    p.append(text(199, 472, "expert-choice 的瓶颈在“token 拿几个专家”。", 7.0, BODY, 500, "middle"))

    # right: histogram
    p.append(panel(390, 92, 336, 400, "每个 token 的专家数（100M/64E）", ORANGE))
    x0, y0, x1, y1 = 426, 396, 704, 176
    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    # y grid 0..40%
    for v in (0, 10, 20, 30, 40):
        yy = y0 - v / 40 * (y0 - y1)
        p.append(line(x0, yy, x1, yy, GRID[2], 0.8, dashed=True))
        p.append(text(x0 - 8, yy + 3, f"{v}%", 6.2, MUTED, 400, "end"))

    bars = [("0", 5, "?"), ("1", 30, ""), ("2", 38, ""), ("3", 15, ""), ("4", 8, ""), (">4", 4, "")]
    bw = 36
    for i, (label, val, mark) in enumerate(bars):
        x = x0 + 10 + i * 44
        hgt = val / 40 * (y0 - y1)
        if label == "0":
            p.append(rect(x, y0 - hgt, bw, hgt, "#ffffff", RED[0], 3))
            p.append(text(x + bw / 2, y0 - hgt - 6, "未报告", 5.4, RED[3], 600, "middle"))
        else:
            p.append(rect(x, y0 - hgt, bw, hgt, ORANGE[1], ORANGE[0], 3))
            p.append(text(x + bw / 2, y0 - hgt - 6, f"{val}%", 5.8, ORANGE[3], 600, "middle"))
        p.append(text(x + bw / 2, y0 + 16, label, 7, BODY, 600, "middle"))
    p.append(text(565, 430, "被几个专家选中", 6.8, MUTED, 400, "middle"))
    p.append(text(565, 452, "1–2 个：多数；3–4 个：23%；>4：约 3%", 6.4, BODY, 500, "middle"))
    p.append(text(565, 468, "0 专家档论文未报告；c=0.5 时平均每 token 半个专家", 6.0, RED[3], 500, "middle"))

    p.append(footer("expert-choice 把“专家过载”换成了“token 可能没有专家”；均衡的对象变了，代价也变了", 558))
    return "".join(p)


# ---------------------------------------------------------------- figure 4
def fig04_convergence():
    """Convergence curves and expert scaling."""
    w, h = 750, 600
    p = [header(w, h, "2× 收敛与专家扩展",
                "左：EC-CF2 vs GShard top-2；右：固定专家大小，专家数 16→128")]

    # left
    p.append(panel(24, 92, 350, 400, "验证困惑度 vs 训练步数", BLUE))
    x0, y0, x1, y1 = 76, 420, 344, 166

    def sx(step):
        return x0 + step / 600 * (x1 - x0)

    def sy(v):
        return y0 - (v - 2.68) / 0.52 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (2.70, 2.80, 2.90, 3.00, 3.10):
        p.append(text(x0 - 8, sy(v) + 3, f"{v:.2f}", 6.4, MUTED, 400, "end"))
    for s in (0, 100, 200, 300, 400, 500, 600):
        p.append(text(sx(s), y0 + 16, str(s), 6.4, MUTED, 400, "middle"))
    p.append(text(210, 448, "10K 步", 6.8, MUTED, 400, "middle"))

    gs = [(0, 3.15), (100, 3.05), (200, 2.97), (300, 2.91), (400, 2.86), (500, 2.82), (600, 2.79)]
    ec = [(0, 3.15), (100, 2.93), (200, 2.84), (300, 2.79), (400, 2.76), (500, 2.74), (600, 2.72)]
    p.append(polyline(" ".join(f"{sx(s):.1f},{sy(v):.1f}" for s, v in gs), GRAY[0], 2.2))
    p.append(polyline(" ".join(f"{sx(s):.1f},{sy(v):.1f}" for s, v in ec), ORANGE[0], 2.6))
    # annotation at 2.84
    p.append(line(sx(200), sy(2.84), sx(430), sy(2.84), RED[0], 1.2, dashed=True))
    p.append(text(sx(205), sy(2.84) - 8, "EC：约 200", 6.2, ORANGE[3], 700))
    p.append(text(sx(435), sy(2.84) - 8, "GS：约 430", 6.2, GRAY[3], 700))
    p.append(text(210, 474, "同一困惑度，步数不到一半", 7.2, RED[3], 700, "middle"))
    # legend
    p.append(line(86, 132, 102, 132, ORANGE[0], 2.6))
    p.append(text(108, 135, "EC-CF2", 6.6, MUTED, 600))
    p.append(line(176, 132, 192, 132, GRAY[0], 2.2))
    p.append(text(198, 135, "GShard top-2", 6.6, MUTED, 600))

    # right
    p.append(panel(390, 92, 336, 400, "验证困惑度 vs 专家数", ORANGE))
    rx0, ry0, rx1, ry1 = 444, 420, 704, 166

    def rxs(e):
        return rx0 + (math.log2(e) - 4) / 3 * (rx1 - rx0)

    def rys(v):
        return ry0 - (v - 2.68) / 0.44 * (ry0 - ry1)

    p.append(line(rx0, ry0, rx1, ry0, GRAY[0], 1.2))
    p.append(line(rx0, ry0, rx0, ry1, GRAY[0], 1.2))
    for v in (2.70, 2.80, 2.90, 3.00, 3.10):
        p.append(text(rx0 - 8, rys(v) + 3, f"{v:.2f}", 6.4, MUTED, 400, "end"))
    for e in (16, 32, 64, 128):
        p.append(text(rxs(e), ry0 + 16, str(e), 6.6, MUTED, 400, "middle"))
    p.append(text(574, 448, "专家数（固定每个专家大小）", 6.6, MUTED, 400, "middle"))

    ec_pts = [(16, 3.02), (32, 2.92), (64, 2.84), (128, 2.78)]
    gs_pts = [(16, 3.08), (32, 3.00), (64, 2.94), (128, 2.90)]
    for pts, color, name in ((gs_pts, GRAY[0], "GS top-2"), (ec_pts, ORANGE[0], "EC")):
        p.append(polyline(" ".join(f"{rxs(e):.1f},{rys(v):.1f}" for e, v in pts), color, 2.4))
        for e, v in pts:
            p.append(circle(rxs(e), rys(v), 3.4, color))
    p.append(text(574, 474, "专家越多，困惑度越低；EC 在各规模都更低", 6.6, BODY, 600, "middle"))

    p.append(rect(40, 510, 670, 44, "#ffffff", GRID[2], 8))
    p.append(text(56, 530, "EC-CF2 对齐 GShard top-2 的每 token 激活计算；EC 到同等困惑度不到一半步数，", 7.4, BODY, 600))
    p.append(text(56, 548, "GShard 每步还慢 20%（负载不均，step 被最忙专家拖住）。", 7.4, MUTED, 400))

    p.append(footer("2× 是 8B/64E、c=2、对比 GShard top-2 的步数结果；不是所有设置都 2×", 584))
    return "".join(p)


# ---------------------------------------------------------------- figure 5
def fig05_downstream():
    """Downstream averages across scales and per-task deltas at 8B/64E."""
    w, h = 750, 640
    p = [header(w, h, "下游：11 个 GLUE / SuperGLUE 任务",
                "左：四个规模的平均分；右：8B/64E 对稠密 8B 的逐任务差值")]

    # left grouped bars
    p.append(panel(24, 92, 360, 400, "四个规模的平均分", BLUE))
    x0, y0, x1, y1 = 62, 410, 368, 170

    def sy(v):
        return y0 - (v - 75) / 20 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.2))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.2))
    for v in (75, 80, 85, 90, 95):
        p.append(line(x0, sy(v), x1, sy(v), GRID[2], 0.8, dashed=True))
        p.append(text(x0 - 8, sy(v) + 3, str(v), 6.4, MUTED, 400, "end"))

    groups = [
        ("128E", 81.0, 81.3, 82.6),
        ("64E", 78.4, 82.2, 84.0),
        ("32E", 80.6, 83.5, 85.0),
        ("8B/64E", 88.9, 90.3, 92.6),
    ]
    colors = [GRAY[0], BLUE[0], ORANGE[0]]
    bw = 20
    for i, (name, st, gs, ec) in enumerate(groups):
        gx = 82 + i * 72
        for j, val in enumerate((st, gs, ec)):
            x = gx + j * (bw + 3)
            p.append(rect(x, sy(val), bw, y0 - sy(val), colors[j], colors[j], 2))
            p.append(text(x + bw / 2, sy(val) - 5, f"{val:.1f}", 5.8, colors[j], 700, "middle"))
        p.append(text(gx + 32, y0 + 16, name, 6.8, BODY, 600, "middle"))

    # legend
    for j, name in enumerate(("ST top-1", "GS top-2", "EC-CF2")):
        lx = 78 + j * 100
        p.append(rect(lx, 128, 10, 10, colors[j], colors[j], 2))
        p.append(text(lx + 14, 137, name, 6.4, MUTED, 600))

    p.append(text(196, 472, "100M/32E 是 EC 和 GS 的最佳规模；上游困惑度不总是预测下游。", 6.8, BODY, 500, "middle"))

    # right per-task deltas
    p.append(panel(396, 92, 330, 400, "8B/64E：EC − Dense（百分点）", ORANGE))
    tasks = [
        ("BoolQ", 1.0), ("CB", 0.0), ("CoLA", 2.7), ("MNLI", -0.2),
        ("MRPC", 3.9), ("QNLI", 0.3), ("QQP", 2.6), ("RTE", 3.0),
        ("SST2", 0.5), ("WiC", 8.2), ("WNLI", 14.7),
    ]
    zx = 520
    def dx(v):
        return zx + v / 16 * 180
    p.append(line(zx, 160, zx, 456, GRAY[0], 1.2))
    for v in (0, 4, 8, 12, 16):
        p.append(text(dx(v), 470, str(v), 6.2, MUTED, 400, "middle"))
    p.append(text(610, 486, "平均 +3.4", 7.0, ORANGE[3], 700, "middle"))
    for i, (name, val) in enumerate(tasks):
        y = 174 + i * 25
        p.append(text(412, y + 7, name, 6.4, BODY, 500))
        color = GREEN[0] if val > 0 else (RED[0] if val < 0 else GRAY[0])
        x2 = dx(val)
        p.append(rect(min(zx, x2), y, abs(x2 - zx), 14, color, color, 2))
        label = f"{val:+.1f}"
        if val >= 0:
            p.append(text(x2 + 4, y + 10, label, 5.8, color, 600))
        else:
            p.append(text(x2 - 4, y + 10, label, 5.8, color, 600, "end"))

    p.append(rect(40, 536, 670, 54, "#ffffff", GRID[2], 8))
    p.append(text(56, 556, "8B/64E 平均 92.6 vs 稠密 8B 89.2（+3.4）；11 个任务赢 9、平 1（CB）、输 1（MNLI）。", 7.2, BODY, 600))
    p.append(text(56, 574, "注意：稠密 8B 冻结注意力/FFN，MoE 8B 不冻结；这是“最佳配方 vs 最佳配方”，不是纯架构消融。", 7.0, MUTED, 400))

    p.append(footer("主表是单次微调、dev split、无误差棒；只有 100M/64E 的消融做了 3 次并报告标准差", 614))
    return "".join(p)


# ---------------------------------------------------------------- figure 6
def fig06_lineage():
    """Two routing families and their trade-offs."""
    w, h = 750, 600
    p = [header(w, h, "两条路由路线：谁选谁，决定了什么",
                "token-choice 适合因果推理；expert-choice 把均衡写进结构；两者不是替代关系，而是约束不同")]

    # top row: token-choice
    p.append(text(40, 104, "token-choice：每个 token 选专家", 10, BLUE[3], 700))
    p.append(text(40, 120, "可因果、可流式；均衡靠 aux loss + capacity；per-token 计算固定", 7, MUTED, 400))
    top = [
        ("Shazeer 2017", "top-k", "稀疏门控"),
        ("GShard 2020", "top-2", "600B"),
        ("Switch 2021", "top-1", "1.6T"),
        ("GLaM 2022", "top-2", "1.2T / 97B"),
        ("DeepSeekMoE 2024", "细粒度 + 共享", "16B / 145B"),
        ("DeepSeek-V3 2024", "aux-loss-free", "671B / 37B"),
    ]
    for i, (name, route, scale) in enumerate(top):
        x = 40 + i * 118
        p.append(rect(x, 136, 106, 64, BLUE[1], BLUE[2], 7))
        p.append(text(x + 53, 156, name, 7.0, BLUE[3], 700, "middle"))
        p.append(text(x + 53, 172, route, 6.6, BODY, 500, "middle"))
        p.append(text(x + 53, 188, scale, 6.2, MUTED, 400, "middle"))
        if i < len(top) - 1:
            p.append(line(x + 108, 168, x + 116, 168, GRAY[0], 1.2, marker="arrow-gray"))

    # divider
    p.append(line(40, 226, 710, 226, GRID[2], 1.2))
    p.append(text(375, 246, "反转选择方向", 7.2, ORANGE[3], 700, "middle"))
    p.append(line(375, 214, 375, 232, ORANGE[0], 1.4, dashed=True, marker="arrow-orange"))

    # bottom row: expert-choice
    p.append(text(40, 282, "expert-choice：每个专家选 token", 10, ORANGE[3], 700))
    p.append(text(40, 298, "均衡由构造保证；batch 依赖、非因果；per-token 计算可变", 7, MUTED, 400))
    bottom = [
        ("Base Layers 2021", "线性分配", "每专家等量"),
        ("Hash Layers 2021", "哈希映射", "天然均衡"),
        ("Expert Choice 2022", "每专家 top-k", "无 aux loss"),
    ]
    for i, (name, route, note) in enumerate(bottom):
        x = 40 + i * 230
        p.append(rect(x, 314, 210, 64, ORANGE[1], ORANGE[2], 7))
        p.append(text(x + 105, 334, name, 7.6, ORANGE[3], 700, "middle"))
        p.append(text(x + 105, 350, route, 6.8, BODY, 500, "middle"))
        p.append(text(x + 105, 366, note, 6.4, MUTED, 400, "middle"))

    # comparison box
    p.append(rect(40, 408, 670, 128, "#ffffff", GRID[2], 8))
    p.append(text(56, 430, "同一问题：负载均衡。不同约束：", 8.0, BODY, 700))
    p.append(text(56, 452, "token-choice 可以逐 token、因果地路由，适合 decoder 推理；代价是 aux loss 与 capacity 的拉扯。", 7.2, BLUE[3], 600))
    p.append(text(56, 472, "expert-choice 用全局 top-k 换构造均衡，适合编码器、prefix-LM 或大批量预训练；代价是 batch 依赖。", 7.2, ORANGE[3], 600))
    p.append(text(56, 494, "DeepSeek-V3 的 aux-loss-free 偏置是第三条路：保持 token-choice，用偏置而不是损失来均衡。", 7.2, PURPLE[3], 600))
    p.append(text(56, 514, "Expert Choice 的长期价值：证明“均衡”可以是结构约束，而不是损失项；把路由的选择空间打开了一格。", 7.2, GREEN[3], 600))

    p.append(footer("主流 decoder-only MoE 仍是 token-choice；expert-choice 更像一个“非因果/大批量”场景的方案", 570))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-token-vs-expert-choice": fig01_token_vs_expert,
        "fig02-routing-matrix": fig02_routing_matrix,
        "fig03-routing-distribution": fig03_routing_distribution,
        "fig04-convergence": fig04_convergence,
        "fig05-downstream": fig05_downstream,
        "fig06-lineage": fig06_lineage,
    }
    for name, fn in figures.items():
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
