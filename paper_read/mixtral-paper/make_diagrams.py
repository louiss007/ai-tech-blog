#!/usr/bin/env python3
"""Generate the six diagrams for the Mixtral of Experts article.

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


def rect(x, y, w, h, fill, stroke=None, rx=8, width=1):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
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
    {text(width / 2, 38, title, 22, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 11.5, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def panel(x, y, w, h, title, color, fill="#f8fafc"):
    return (
        rect(x, y, w, h, fill, GRID[2], 10)
        + text(x + w / 2, y + 26, title, 10.5, color[3], 700, "middle")
    )


# ---------------------------------------------------------------- figure 1
def fig01_architecture():
    """Dense block vs Mixtral MoE block."""
    w, h = 750, 630
    p = [header(w, h, "Mixtral 层：每层 8 个 FFN 专家，每 token 选 2 个",
                "32 层全部替换 FFN；每层专家共享注意力；总参数 47B，每 token 激活 13B")]

    # left panel
    p.append(panel(24, 92, 300, 440, "Mistral 7B 块（稠密）", GRAY))
    cx = 174
    p.append(rect(54, 138, 240, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 159, "输入 x", 9, BLUE[3], 600, "middle"))
    p.append(rect(54, 196, 240, 44, TEAL[1], TEAL[2], 7))
    p.append(text(cx, 223, "Multi-Head Attention", 9, TEAL[3], 700, "middle"))
    p.append(rect(54, 268, 240, 56, PURPLE[1], PURPLE[2], 7))
    p.append(text(cx, 292, "FFN（SwiGLU）", 9, PURPLE[3], 700, "middle"))
    p.append(text(cx, 310, "一套权重，所有 token 共用", 7, MUTED, 400, "middle"))
    p.append(rect(54, 358, 240, 32, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 379, "输出 y", 9, BLUE[3], 600, "middle"))
    for y1, y2 in ((170, 194), (240, 266), (324, 356)):
        p.append(line(cx, y1, cx, y2, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(cx, 430, "32 层，每层 1 个 FFN", 8, BODY, 600, "middle"))
    p.append(text(cx, 450, "参数与每 token 计算绑定", 7.5, RED[3], 500, "middle"))

    # right panel
    p.append(panel(344, 92, 382, 440, "Mixtral 8x7B 块（MoE）", ORANGE))
    cx2 = 535
    p.append(rect(384, 130, 302, 30, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 150, "输入 x", 9, BLUE[3], 600, "middle"))
    p.append(rect(384, 178, 302, 38, TEAL[1], TEAL[2], 7))
    p.append(text(cx2, 202, "Multi-Head Attention（共享）", 9, TEAL[3], 700, "middle"))
    p.append(rect(384, 234, 302, 32, GREEN[1], GREEN[2], 7))
    p.append(text(cx2, 255, "Router：Top-2(x · W_g) → softmax", 8.5, GREEN[3], 700, "middle"))

    expert_names = [f"E{i}" for i in range(8)]
    selected = {1, 6}
    for i, name in enumerate(expert_names):
        row, col = divmod(i, 4)
        ex = 390 + col * 74
        ey = 286 + row * 52
        active = i in selected
        fill = ORANGE[1] if active else "#ffffff"
        stroke = ORANGE[0] if active else GRAY[2]
        p.append(rect(ex, ey, 64, 40, fill, stroke, 7, 1.4 if active else 1))
        p.append(text(ex + 32, ey + 17, name, 9, ORANGE[3] if active else MUTED, 700, "middle"))
        p.append(text(ex + 32, ey + 31, "SwiGLU", 6.5, ORANGE[3] if active else MUTED, 500, "middle"))
        if active:
            p.append(circle(ex + 58, ey + 8, 6, ORANGE[0]))
            p.append(text(ex + 58, ey + 11, "✓", 6, "#ffffff", 700, "middle"))
    p.append(text(cx2, 398, "只计算高亮的 2 个专家；其余 6 个跳过", 7.2, ORANGE[3], 600, "middle"))
    p.append(rect(384, 412, 302, 38, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 436, "y = Σ_{i∈Top-2} p_i · E_i(x)", 8.5, BLUE[3], 700, "middle"))
    p.append(text(cx2, 476, "专家 = 标准 FFN 子块，不是 7B 模型", 7.5, MUTED, 500, "middle"))
    p.append(text(cx2, 496, "32 层 × 8 = 256 个 FFN 专家", 7.5, BODY, 600, "middle"))

    p.append(rect(24, 550, 702, 44, "#ffffff", GRID[2], 8))
    p.append(text(40, 568, "总参数 47B = 256 个专家（约 45.1B）+ 共享注意力（约 1.34B）+ 嵌入（约 0.13B）", 7.8, BODY, 600))
    p.append(text(40, 584, "每 token 激活：2 个专家/层 × 32 层 + 共享部分 ≈ 13B；“8×7B”不是 8 个 7B 模型，也不是 56B", 7.6, MUTED, 400))

    p.append(footer("每个 token、每一层都重新路由；选中的两个专家因 token 而异，输出按门控权重相加", 618))
    return "".join(p)


# ---------------------------------------------------------------- figure 2
def fig02_routing():
    """Top-2 routing and softmax over selected logits."""
    w, h = 750, 600
    p = [header(w, h, "路由：Top-2 logits 与 softmax",
                "G(x) = Softmax(TopK(x · W_g))；n = 8，K = 2；被选中的两个权重和为 1")]

    p.append(rect(26, 132, 86, 46, BLUE[1], BLUE[2], 7))
    p.append(text(69, 152, "输入 x", 8.5, BLUE[3], 700, "middle"))
    p.append(text(69, 167, "d = 4096", 7, MUTED, 400, "middle"))
    p.append(rect(136, 124, 108, 62, GREEN[1], GREEN[2], 7))
    p.append(text(190, 148, "W_g", 9, GREEN[3], 700, "middle"))
    p.append(text(190, 165, "4096 × 8", 7.5, MUTED, 500, "middle"))
    p.append(line(112, 155, 132, 155, GREEN[0], 1.8, marker="arrow-green"))
    p.append(line(244, 155, 268, 155, GREEN[0], 1.8, marker="arrow-green"))

    # logits panel
    p.append(rect(272, 92, 252, 210, "#f8fafc", GRID[2], 10))
    p.append(text(398, 116, "8 个专家的 logits", 8.5, BODY, 700, "middle"))
    logits = [1.8, 0.9, 1.2, 0.6, 1.5, 0.7, 2.1, 1.0]
    base_y = 250
    max_h = 100
    top_idx = {0, 6}
    for i, val in enumerate(logits):
        bx = 286 + i * 28
        bh = val / 2.2 * max_h
        active = i in top_idx
        p.append(rect(bx, base_y - bh, 18, bh, ORANGE[1] if active else BLUE[1],
                      ORANGE[0] if active else BLUE[2], 3))
        p.append(text(bx + 9, base_y - bh - 6, f"{val:.1f}", 6.5,
                      ORANGE[3] if active else MUTED, 700 if active else 400, "middle"))
        p.append(text(bx + 9, base_y + 14, f"E{i}", 6.5,
                      ORANGE[3] if active else MUTED, 700 if active else 400, "middle"))
    p.append(line(280, base_y, 514, base_y, GRAY[0], 1))
    p.append(text(398, 286, "Top-2 = E6（2.1）、E0（1.8）", 7.5, ORANGE[3], 700, "middle"))

    # top2 and softmax
    p.append(rect(544, 104, 178, 50, ORANGE[1], ORANGE[0], 7))
    p.append(text(633, 124, "Top-2：保留 E6、E0", 8, ORANGE[3], 700, "middle"))
    p.append(text(633, 140, "其余 6 个 logits → -∞", 7, MUTED, 400, "middle"))
    p.append(line(524, 132, 540, 128, ORANGE[0], 1.8, marker="arrow-orange"))

    p.append(rect(544, 176, 178, 62, GREEN[1], GREEN[2], 7))
    p.append(text(633, 197, "Softmax（只在 2 个上）", 8, GREEN[3], 700, "middle"))
    p.append(text(633, 213, "p6 = 0.574，p0 = 0.426", 7.5, GREEN[3], 600, "middle"))
    p.append(text(633, 228, "不是先 softmax 全部 8 个", 6.6, MUTED, 400, "middle"))
    p.append(line(633, 154, 633, 172, GREEN[0], 1.8, marker="arrow-green"))

    # experts
    p.append(rect(430, 286, 140, 54, ORANGE[1], ORANGE[0], 7))
    p.append(text(500, 308, "E6 = SwiGLU_6", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(500, 325, "p6 ≈ 0.574", 7, MUTED, 500, "middle"))
    p.append(rect(596, 286, 140, 54, ORANGE[1], ORANGE[0], 7))
    p.append(text(666, 308, "E0 = SwiGLU_0", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(666, 325, "p0 ≈ 0.426", 7, MUTED, 500, "middle"))
    p.append(line(610, 238, 500, 282, ORANGE[0], 1.6, marker="arrow-orange"))
    p.append(line(656, 238, 666, 282, ORANGE[0], 1.6, marker="arrow-orange"))

    p.append(rect(430, 372, 306, 42, BLUE[1], BLUE[2], 7))
    p.append(text(583, 397, "y = 0.574 · E6(x) + 0.426 · E0(x)", 8.5, BLUE[3], 700, "middle"))
    p.append(line(500, 340, 520, 370, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(line(666, 340, 650, 370, BLUE[0], 1.6, marker="arrow-blue"))

    # formula panel
    p.append(rect(40, 448, 670, 78, "#ffffff", GRID[2], 8))
    p.append(mono(56, 472, "G(x) = Softmax(TopK(x · W_g))", 10, BODY, 600))
    p.append(mono(56, 494, "y = Σ_i G(x)_i · E_i(x)    n = 8, K = 2, E_i = SwiGLU_i", 10, BODY, 600))
    p.append(mono(56, 514, "TopK(ℓ)_i = ℓ_i if ℓ_i in top-K else -∞", 9.5, MUTED, 400))

    p.append(footer("论文没有披露路由初始化、负载均衡损失、容量因子或 token 丢弃；这些训练细节留白", 580))
    return "".join(p)


# ---------------------------------------------------------------- figure 3
def fig03_parameter_ledger():
    """Total vs active parameter ledger, derived from Table 1."""
    w, h = 750, 620
    p = [header(w, h, "参数账：47B 总参数 vs 13B 每 token 激活",
                "按 Table 1 手算：每个专家每层 3×4096×14336 ≈ 176M；256 个专家 ≈ 45.1B")]

    # left total
    p.append(panel(24, 92, 340, 386, "总参数：47B（决定显存）", BLUE))
    bar_x, bar_y, bar_w, bar_h = 96, 146, 110, 218
    experts_h = 211
    attn_h = 6
    embed_h = 1
    p.append(rect(bar_x, bar_y, bar_w, experts_h, BLUE[1], BLUE[2], 2))
    p.append(rect(bar_x, bar_y + experts_h, bar_w, attn_h, TEAL[1], TEAL[2], 0))
    p.append(rect(bar_x, bar_y + experts_h + attn_h, bar_w, embed_h, ORANGE[1], ORANGE[0], 0))
    p.append(text(bar_x + bar_w / 2, bar_y + 110, "专家 FFN", 8.5, BLUE[3], 700, "middle"))
    p.append(text(bar_x + bar_w / 2, bar_y + 126, "45.1B · 96%", 8, BLUE[3], 600, "middle"))

    lx = 228
    p.append(line(bar_x + bar_w, bar_y + 100, lx - 8, bar_y + 100, BLUE[0], 1.1))
    p.append(text(lx, bar_y + 100, "256 个 FFN 专家：45.1B", 7.8, BLUE[3], 600))
    p.append(line(bar_x + bar_w, bar_y + experts_h + 3, lx - 8, bar_y + 160, TEAL[0], 1.1))
    p.append(text(lx, bar_y + 164, "32 层注意力：1.34B", 7.8, TEAL[3], 600))
    p.append(line(bar_x + bar_w, bar_y + experts_h + attn_h + 1, lx - 8, bar_y + 200, ORANGE[0], 1.1))
    p.append(text(lx, bar_y + 204, "词嵌入：0.13B", 7.8, ORANGE[3], 600))
    p.append(text(194, 392, "合计 ≈ 46.6B → 论文报 47B", 8.5, BLUE[3], 700, "middle"))
    p.append(text(194, 414, "每层每专家 = 3 个矩阵", 7.4, MUTED, 400, "middle"))
    p.append(text(194, 432, "gate (4096×14336)", 7, MUTED, 400, "middle"))
    p.append(text(194, 450, "up (4096×14336)", 7, MUTED, 400, "middle"))
    p.append(text(194, 466, "down (14336×4096)", 7, MUTED, 400, "middle"))

    # right active
    p.append(panel(386, 92, 340, 386, "每 token 激活：13B（决定计算）", ORANGE))
    bar_x2, bar_y2, bar_w2, bar_h2 = 458, 146, 110, 218
    act_experts_h = 193
    act_attn_h = 23
    act_embed_h = 2
    p.append(rect(bar_x2, bar_y2, bar_w2, act_experts_h, ORANGE[1], ORANGE[0], 2))
    p.append(rect(bar_x2, bar_y2 + act_experts_h, bar_w2, act_attn_h, TEAL[1], TEAL[2], 0))
    p.append(rect(bar_x2, bar_y2 + act_experts_h + act_attn_h, bar_w2, act_embed_h, BLUE[1], BLUE[2], 0))
    p.append(text(bar_x2 + bar_w2 / 2, bar_y2 + 90, "2 个专家", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(bar_x2 + bar_w2 / 2, bar_y2 + 106, "11.3B · 88%", 8, ORANGE[3], 600, "middle"))

    lx2 = 590
    p.append(line(bar_x2 + bar_w2, bar_y2 + 90, lx2 - 8, bar_y2 + 90, ORANGE[0], 1.1))
    p.append(text(lx2, bar_y2 + 90, "2 个/层 × 32 层：11.3B", 7.8, ORANGE[3], 600))
    p.append(line(bar_x2 + bar_w2, bar_y2 + act_experts_h + 11, lx2 - 8, bar_y2 + 160, TEAL[0], 1.1))
    p.append(text(lx2, bar_y2 + 164, "注意力（共享）：1.34B", 7.8, TEAL[3], 600))
    p.append(line(bar_x2 + bar_w2, bar_y2 + act_experts_h + act_attn_h + 1, lx2 - 8, bar_y2 + 200, BLUE[0], 1.1))
    p.append(text(lx2, bar_y2 + 204, "词嵌入（共享）：0.13B", 7.8, BLUE[3], 600))
    p.append(text(556, 392, "合计 ≈ 12.8B → 论文报 13B", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(556, 414, "其余 6 个专家（约 34B）", 7.4, MUTED, 400, "middle"))
    p.append(text(556, 432, "本次前向不参与计算", 7.4, MUTED, 400, "middle"))
    p.append(text(556, 458, "13 / 47 ≈ 28% 参数被激活", 8, RED[3], 700, "middle"))

    p.append(rect(24, 500, 702, 56, "#ffffff", GRID[2], 8))
    p.append(text(40, 520, "每个专家每层：3 × 4096 × 14336 ≈ 176.2M；8 个/层 × 32 层 = 256 个 → 45.1B", 7.8, BODY, 600))
    p.append(text(40, 540, "每 token 每层选 2 个：2 × 176.2M × 32 ≈ 11.3B；加共享注意力/嵌入 ≈ 12.8B → 13B", 7.8, BODY, 600))

    p.append(footer("显存按 47B 备，计算按 13B 算；8×7B 不是 8 个 7B 模型，也不是 56B", 594))
    return "".join(p)


# ---------------------------------------------------------------- figure 4
def fig04_results():
    """Table 2 bar chart vs Llama 2 70B."""
    w, h = 750, 590
    p = [header(w, h, "Table 2：Mixtral 8x7B 对 Llama 2 70B，12 项里 9 胜 3 负",
                "Mixtral 每 token 激活 13B vs Llama 2 70B 的 70B；图中选 8 个代表基准")]

    rows = [
        ("MMLU", 69.9, 70.6),
        ("HellaSwag", 85.4, 84.4),
        ("WinoGrande", 80.4, 77.2),
        ("TriviaQA", 73.0, 71.5),
        ("HumanEval", 29.3, 40.2),
        ("MBPP", 49.8, 60.7),
        ("MATH", 13.8, 28.4),
        ("GSM8K", 69.6, 74.4),
    ]
    x0, x1 = 64, 722
    y0, y1 = 458, 126
    chart_h = y0 - y1

    def sy(v):
        return y0 - v / 100 * chart_h

    p.append(rect(24, 92, 702, 398, "#f8fafc", GRID[2], 10))
    # grid
    for v in (0, 20, 40, 60, 80, 100):
        y = sy(v)
        p.append(line(x0, y, x1, y, GRID[2] if v else GRAY[2], 1))
        p.append(text(x0 - 8, y + 3, f"{v}", 6.5, MUTED, 400, "end"))
    # legend
    p.append(rect(500, 108, 12, 12, BLUE[1], BLUE[2], 2))
    p.append(text(518, 118, "Llama 2 70B", 7, BODY, 600))
    p.append(rect(604, 108, 12, 12, ORANGE[1], ORANGE[0], 2))
    p.append(text(622, 118, "Mixtral 8x7B", 7, BODY, 600))

    group_w = (x1 - x0) / len(rows)
    bar_w = 24
    for i, (name, llama, mixtral) in enumerate(rows):
        gx = x0 + i * group_w + group_w / 2
        lx = gx - bar_w - 2
        mx = gx + 2
        p.append(rect(lx, sy(llama), bar_w, y0 - sy(llama), BLUE[1], BLUE[2], 2))
        p.append(rect(mx, sy(mixtral), bar_w, y0 - sy(mixtral), ORANGE[1], ORANGE[0], 2))
        p.append(text(gx, y0 + 16, name, 6.4, BODY, 600, "middle"))
        delta = mixtral - llama
        color = GREEN[3] if delta >= 0 else RED[3]
        sign = "+" if delta >= 0 else ""
        p.append(text(gx, sy(max(llama, mixtral)) - 8, f"{sign}{delta:.1f}", 6.8, color, 700, "middle"))
    p.append(text((x0 + x1) / 2, 104, "分数（%）", 6.5, MUTED, 400, "middle"))

    p.append(rect(40, 504, 670, 46, "#ffffff", GRID[2], 8))
    p.append(text(54, 522, "注：HellaSwag 0-shot、WinoGrande 0-shot、TriviaQA 无 Wikipedia 上下文、MBPP 人工校验子集、", 7.2, BODY, 500))
    p.append(text(54, 538, "GSM8K 8-shot maj@8、MATH 4-shot maj@4；另有 PIQA +1.0、ARC-e +3.2、ARC-c +3.2、NQ +5.2。", 7.2, BODY, 500))

    p.append(footer("数学与代码大幅领先；HellaSwag、WinoGrande、TriviaQA 略低；不是“所有基准全胜”", 574))
    return "".join(p)


# ---------------------------------------------------------------- figure 5
def fig05_routing_analysis():
    """Routing locality and qualitative observations."""
    w, h = 750, 610
    p = [header(w, h, "路由分析：位置局部性明显，领域专业化很弱",
                "Table 5：相邻 token 重复同一专家分配的比例（8 个 Pile 子集平均）；随机基线 12.5% / 46.4%")]

    # left panel: repeated assignments
    p.append(panel(24, 92, 360, 402, "相邻 token 分配重复率", TEAL))
    cx0, cx1 = 78, 366
    cy0, cy1 = 414, 150

    def sy(v):
        return cy0 - v / 70 * (cy0 - cy1)

    p.append(line(cx0, cy0, cx1, cy0, GRAY[0], 1.1))
    p.append(line(cx0, cy0, cx0, cy1, GRAY[0], 1.1))
    for v in (0, 10, 20, 30, 40, 50, 60, 70):
        y = sy(v)
        p.append(line(cx0, y, cx1, y, GRID[2] if v else GRAY[2], 0.8))
        p.append(text(cx0 - 8, y + 3, f"{v}%", 6.3, MUTED, 400, "end"))

    layers = [("第 0 层", 14.1, 48.0), ("第 15 层", 26.4, 63.7), ("第 31 层", 22.7, 50.9)]
    group_w = (cx1 - cx0) / len(layers)
    bar_w = 26
    for i, (name, first, either) in enumerate(layers):
        gx = cx0 + i * group_w + group_w / 2
        fx = gx - bar_w - 3
        bx = gx + 3
        p.append(rect(fx, sy(first), bar_w, cy0 - sy(first), BLUE[1], BLUE[2], 2))
        p.append(rect(bx, sy(either), bar_w, cy0 - sy(either), TEAL[1], TEAL[2], 2))
        p.append(text(fx + bar_w / 2, sy(first) - 6, f"{first:.1f}", 6.4, BLUE[3], 700, "middle"))
        p.append(text(bx + bar_w / 2, sy(either) - 6, f"{either:.1f}", 6.4, TEAL[3], 700, "middle"))
        p.append(text(gx, cy0 + 16, name, 7, BODY, 600, "middle"))

    # random baselines
    p.append(line(cx0, sy(12.5), cx1, sy(12.5), RED[0], 1.2, dashed=True))
    p.append(text(cx1, sy(12.5) - 5, "随机 12.5%", 6.2, RED[3], 600, "end"))
    p.append(line(cx0, sy(46.4), cx1, sy(46.4), RED[0], 1.2, dashed=True))
    p.append(text(cx1, sy(46.4) - 5, "随机 46.4%", 6.2, RED[3], 600, "end"))

    # legend
    p.append(rect(84, 442, 12, 12, BLUE[1], BLUE[2], 2))
    p.append(text(102, 452, "第一选择相同", 6.6, BODY, 600))
    p.append(rect(204, 442, 12, 12, TEAL[1], TEAL[2], 2))
    p.append(text(222, 452, "第一或第二选择相同", 6.6, BODY, 600))
    p.append(text(204, 476, "第 0 层接近随机；第 15/31 层显著重复", 7, MUTED, 500, "middle"))

    # right panel: qualitative
    p.append(panel(394, 92, 332, 402, "定性观察（Figure 7 / 8）", PURPLE))
    p.append(text(410, 140, "专家份额：各领域都围绕 1/8 波动", 7.5, PURPLE[3], 700))
    p.append(text(410, 158, "ArXiv / PubMed / PhilPapers 分布几乎相同", 6.8, BODY, 500))
    p.append(text(410, 174, "仅 DM Mathematics 略有偏离（合成数据）", 6.8, BODY, 500))

    p.append(text(410, 208, "语法角色更容易落到同一专家：", 7.5, PURPLE[3], 700))
    # token chips Python
    p.append(text(410, 232, "Python 代码", 6.5, MUTED, 500))
    chips1 = [("self", ORANGE), ("=", GRAY), ("self", ORANGE), (".", GRAY), ("encode", TEAL)]
    cx = 410
    for label, color in chips1:
        cw = 14 + len(label) * 5.4
        p.append(rect(cx, 240, cw, 24, color[1], color[0], 4))
        p.append(text(cx + cw / 2, 256, label, 6.2, color[3], 600, "middle"))
        cx += cw + 4
    p.append(text(410, 286, "两个 self 同色 → 同一专家", 6.5, MUTED, 500))

    p.append(text(410, 316, "English 文本", 6.5, MUTED, 500))
    chips2 = [("Question", TEAL), (":", GRAY), ("What", BLUE), ("?", GRAY), ("Question", TEAL)]
    cx = 410
    for label, color in chips2:
        cw = 14 + len(label) * 5.2
        p.append(rect(cx, 324, cw, 24, color[1], color[0], 4))
        p.append(text(cx + cw / 2, 340, label, 6.2, color[3], 600, "middle"))
        cx += cw + 4
    p.append(text(410, 370, "同类 token 跨位置复用专家；缩进 token 也一样", 6.5, MUTED, 500))

    p.append(rect(410, 396, 300, 74, "#ffffff", GRID[2], 7))
    p.append(text(422, 416, "为什么关心", 7.2, BODY, 700))
    p.append(text(422, 434, "高局部性 → EP 中某些专家易过载；", 6.6, BODY, 500))
    p.append(text(422, 450, "反过来可用于缓存（[11]）。", 6.6, BODY, 500))
    p.append(text(422, 464, "但这是推理期的相关性观察，非因果。", 6.4, RED[3], 500))

    p.append(rect(40, 508, 670, 48, "#ffffff", GRID[2], 8))
    p.append(text(54, 526, "连续 token 同专家 → 位置/时间局部性；第 0 层接近随机，中间层和末层明显高于随机。", 7.3, BODY, 600))
    p.append(text(54, 544, "论文结论：路由呈现结构化句法行为，而不是按数学/生物/哲学等学科分工；未测其对下游能力的影响。", 7.1, MUTED, 500))

    p.append(footer("Table 5 只报告层 0/15/31；附录 Figure 10 给全层，Figure 9 拆分第一/第二选择", 592))
    return "".join(p)


# ---------------------------------------------------------------- figure 6
def fig06_lineage():
    """MoE lineage and Mixtral's position."""
    w, h = 750, 580
    p = [header(w, h, "Mixtral 在 MoE 谱系中的位置",
                "从稀疏门控到 GShard、Switch、GLaM、Mixtral，再到细粒度与全开放 MoE")]

    def box(x, y, bw, bh, year, title, lines, color, highlight=False):
        out = []
        fill = ORANGE[1] if highlight else "#f8fafc"
        stroke = ORANGE[0] if highlight else GRID[2]
        width = 2.0 if highlight else 1.0
        out.append(rect(x, y, bw, bh, fill, stroke, 9, width))
        out.append(text(x + bw / 2, y + 20, year, 7.2, color[3], 700, "middle"))
        out.append(text(x + bw / 2, y + 40, title, 8.4, color[3] if highlight else INK, 700, "middle"))
        for i, ln in enumerate(lines):
            out.append(text(x + bw / 2, y + 60 + i * 15, ln, 6.3, BODY if not highlight else ORANGE[3], 500, "middle"))
        return "".join(out)

    bw, bh = 154, 134
    xs = [28, 204, 380, 556]
    y1 = 108
    p.append(text(28, 102, "", 7))
    p.append(box(xs[0], y1, bw, bh, "1991 / 2017", "Adaptive Mixtures /", [
        "Sparsely-Gated MoE",
        "top-k 稀疏门控",
        "LSTM；137B",
    ], BLUE))
    p.append(box(xs[1], y1, bw, bh, "2020", "GShard", [
        "top-2 路由 + 容量",
        "隔层替换 FFN",
        "600B；SPMD",
    ], TEAL))
    p.append(box(xs[2], y1, bw, bh, "2021", "Switch Transformer", [
        "top-1 简化",
        "隔层替换 FFN",
        "1.6T；蒸馏",
    ], TEAL))
    p.append(box(xs[3], y1, bw, bh, "2022", "GLaM / ST-MoE", [
        "64 专家 top-2 / z-loss",
        "1.2T 总 / 97B 激活",
        "269B；稳定性",
    ], PURPLE))
    for i in range(3):
        p.append(line(xs[i] + bw, y1 + bh / 2, xs[i + 1] - 4, y1 + bh / 2, GRAY[0], 1.6, marker="arrow-gray"))

    # separator
    p.append(text(375, 274, "开源与细粒度时代", 8, MUTED, 700, "middle"))
    p.append(line(40, 284, 710, 284, GRID[2], 1))

    y2 = 304
    p.append(box(xs[0], y2, bw, bh, "2023.12 / 2024.01", "Mixtral 8x7B", [
        "top-2；8 个粗粒度专家",
        "全层替换 FFN",
        "47B 总 / 13B 激活",
        "Apache 2.0 开放权重",
    ], ORANGE, highlight=True))
    p.append(box(xs[1], y2, bw, bh, "2024", "DeepSeekMoE", [
        "细粒度专家 + 共享专家",
        "16B / 145B",
        "更细的专家分工",
    ], PURPLE))
    p.append(box(xs[2], y2, bw, bh, "2024 / 2025", "DeepSeek-V3", [
        "671B 总 / 37B 激活",
        "aux-loss-free 均衡",
        "FP8 + MTP",
    ], PURPLE))
    p.append(box(xs[3], y2, bw, bh, "2025", "OLMoE", [
        "64 专家 top-8",
        "6.9B 总 / 1.3B 激活",
        "权重/数据/代码/日志全开",
    ], GREEN))
    for i in range(3):
        p.append(line(xs[i] + bw, y2 + bh / 2, xs[i + 1] - 4, y2 + bh / 2, GRAY[0], 1.6, marker="arrow-gray"))

    p.append(rect(40, 466, 670, 66, "#ffffff", GRID[2], 8))
    p.append(text(54, 486, "Mixtral 的定位：不是新路由算法，而是把 top-2、粗粒度（专家 = 完整 FFN）、全层替换的稀疏 MoE", 7.4, BODY, 600))
    p.append(text(54, 504, "做成开放权重且可直接使用的模型；47B/13B 的“总参数/激活参数”成为开源 MoE 的常用口径。", 7.4, BODY, 600))
    p.append(text(54, 522, "后续证据：细粒度 MoE 测算 G=1（Mixtral 式粗粒度）相对最优粒度多花约 1.7–2.2× FLOPs；OLMoE 观察到其几乎无领域专业化。", 6.9, MUTED, 500))

    p.append(footer("路线继续往更细的专家、共享专家、无辅助损失均衡、更低精度和完全开放走", 560))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-architecture.svg": fig01_architecture(),
        "fig02-routing.svg": fig02_routing(),
        "fig03-parameter-ledger.svg": fig03_parameter_ledger(),
        "fig04-results.svg": fig04_results(),
        "fig05-routing-analysis.svg": fig05_routing_analysis(),
        "fig06-lineage.svg": fig06_lineage(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
