#!/usr/bin/env python3
"""Generate the six diagrams for the Unified Scaling Laws article.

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
def fig01_two_axes():
    """Two independent axes N and E, plus the 168-model sweep."""
    w, h = 750, 620
    p = [header(w, h, "路由模型的缩放：N 与 E 两条轴",
                "N = 每个 token 交互的稠密参数；E = 专家数；P ≈ N·E 为总参数；F ≈ 2N 为前向计算")]

    # dense panel
    p.append(panel(24, 92, 350, 256, "稠密模型（E = 1）", GRAY))
    cx = 199
    p.append(rect(70, 132, 258, 30, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 152, "输入 x", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(70, 180, 258, 52, PURPLE[1], PURPLE[2], 7))
    p.append(text(cx, 203, "FFN（一套权重）", 9, PURPLE[3], 700, "middle"))
    p.append(text(cx, 220, "每个 token 都经过它", 7, MUTED, 400, "middle"))
    p.append(rect(70, 250, 258, 30, BLUE[1], BLUE[2], 7))
    p.append(text(cx, 270, "输出 y", 8.5, BLUE[3], 600, "middle"))
    p.append(line(cx, 162, cx, 178, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(line(cx, 232, cx, 248, GRAY[0], 1.4, marker="arrow-gray"))
    p.append(text(cx, 308, "总参数 P = N", 8.5, BODY, 700, "middle"))
    p.append(text(cx, 328, "计算 F ≈ 2N（与 N 绑定）", 8, RED[3], 600, "middle"))

    # routed panel
    p.append(panel(376, 92, 350, 256, "路由模型（E 个专家）", ORANGE))
    cx2 = 551
    p.append(rect(400, 130, 300, 28, BLUE[1], BLUE[2], 7))
    p.append(text(cx2, 149, "输入 x", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(400, 172, 300, 30, GREEN[1], GREEN[2], 7))
    p.append(text(cx2, 192, "Router ρ(x)：选 1 个专家（K = 1）", 8, GREEN[3], 700, "middle"))
    p.append(line(cx2, 158, cx2, 170, GREEN[0], 1.4, marker="arrow-green"))
    for i in range(4):
        ex = 406 + i * 73
        active = i == 1
        p.append(rect(ex, 228, 62, 42, ORANGE[1] if active else "#ffffff",
                      ORANGE[0] if active else GRAY[2], 6, 1.5 if active else 1))
        p.append(text(ex + 31, 247, f"E{i}", 8.5, ORANGE[3] if active else MUTED, 700, "middle"))
        p.append(text(ex + 31, 262, "FFN", 6.3, ORANGE[3] if active else MUTED, 500, "middle"))
    p.append(text(cx2, 294, "其余 3 个专家本次不计算", 7, MUTED, 500, "middle"))
    p.append(text(cx2, 318, "总参数 P ≈ N · E", 8.5, ORANGE[3], 700, "middle"))
    p.append(text(cx2, 338, "计算 F 仍 ≈ 2N（路由器开销很小）", 8, TEAL[3], 600, "middle"))

    # sweep panel
    p.append(panel(24, 366, 702, 170, "实验扫描：168 个模型（130B token 固定预算）", BLUE))
    p.append(text(44, 416, "3 种路由技术（S-BASE / RL-R / HASH） × 6 个稠密规模 × 9 个专家数 + 6 个稠密基线 = 168", 8.4, BODY, 600))
    p.append(text(44, 438, "N：15M、25M、55M、130M、370M、1.3B（Table 4 另列 870M，用于 K/R 等补充实验）", 7.8, BODY, 500))
    p.append(text(44, 458, "E：2、4、8、16、32、64、128、256、512；另做 K∈{1,2,4}、R∈{0.25,0.5,1.0} 变体", 7.8, BODY, 500))
    p.append(text(44, 478, "序列长度 2048、batch 256、250k 步（130B token）：所有 N 用同样 token 预算", 7.8, BODY, 500))
    p.append(text(44, 498, "容量因子 C = 2（训练时超容量 token 丢弃；评估时全部保留）；每设备通常放 4–8 个本地专家", 7.4, MUTED, 500))
    for i, (name, color) in enumerate((("S-BASE", BLUE), ("RL-R", ORANGE), ("HASH", TEAL))):
        lx = 470 + i * 84
        p.append(rect(lx, 506, 12, 12, color[1], color[0], 2))
        p.append(text(lx + 16, 516, name, 7, BODY, 600))

    p.append(footer("两个独立轴：N 决定每 token 计算与基础容量，E 决定总参数容量；目标是写出 L(N, E)", 572))
    return "".join(p)


# ---------------------------------------------------------------- figure 2
def fig02_three_techniques():
    """S-BASE, RL-R, HASH mechanisms side by side."""
    w, h = 750, 620
    p = [header(w, h, "三种路由训练技术",
                "S-BASE（SMOE + Sinkhorn 重分配）、RL-R（策略梯度）、HASH（token ID 取模）")]

    # S-BASE
    p.append(panel(20, 92, 230, 420, "S-BASE：SMOE + 均衡", BLUE))
    p.append(rect(34, 132, 202, 26, BLUE[1], BLUE[2], 6))
    p.append(text(135, 149, "x → 线性路由器 Wx + b", 7.5, BLUE[3], 600, "middle"))
    p.append(rect(34, 174, 202, 30, GREEN[1], GREEN[2], 6))
    p.append(text(135, 193, "logits → softmax 概率", 7.5, GREEN[3], 700, "middle"))
    p.append(rect(34, 220, 202, 48, ORANGE[1], ORANGE[0], 6))
    p.append(text(135, 240, "Sinkhorn / 最优传输", 7.5, ORANGE[3], 700, "middle"))
    p.append(text(135, 257, "每 token 和为 1", 6.6, ORANGE[3], 500, "middle"))
    p.append(text(135, 269 - 2, "每专家约收 T/E 个 token", 6.6, ORANGE[3], 500, "middle"))
    p.append(rect(34, 286, 202, 30, PURPLE[1], PURPLE[2], 6))
    p.append(text(135, 306, "逐 token 取 argmax → 专家", 7.4, PURPLE[3], 700, "middle"))
    for y1, y2 in ((158, 172), (204, 218), (268, 284)):
        p.append(line(135, y1, 135, y2, BLUE[0], 1.3, marker="arrow-blue"))
    p.append(text(135, 346, "仍配平衡损失 + 容量 C=2", 7, BODY, 600, "middle"))
    p.append(text(135, 366, "复杂度 O(T·E)", 7, BODY, 500, "middle"))
    p.append(text(135, 386, "端到端开销 1–3% vs Switch", 7, BODY, 500, "middle"))
    p.append(text(135, 412, "对平衡权重 1e-3–1 较稳", 7, TEAL[3], 600, "middle"))
    p.append(text(135, 438, "有学习路由，按层自适应", 7, BLUE[3], 600, "middle"))

    # RL-R
    p.append(panel(260, 92, 230, 420, "RL-R：策略梯度", ORANGE))
    p.append(rect(274, 132, 202, 26, ORANGE[1], ORANGE[0], 6))
    p.append(text(375, 149, "路由器 = 策略 π(x)", 7.5, ORANGE[3], 600, "middle"))
    p.append(rect(274, 174, 202, 30, GREEN[1], GREEN[2], 6))
    p.append(text(375, 193, "动作：每层选一个专家", 7.5, GREEN[3], 700, "middle"))
    p.append(rect(274, 220, 202, 38, PURPLE[1], PURPLE[2], 6))
    p.append(text(375, 239, "前向 → 输出 token 概率", 7.4, PURPLE[3], 700, "middle"))
    p.append(rect(274, 274, 202, 38, BLUE[1], BLUE[2], 6))
    p.append(text(375, 293, "奖励 = 正确 token 的概率", 7.4, BLUE[3], 700, "middle"))
    p.append(text(375, 305, "（等价于最小化 NLL）", 6.3, MUTED, 400, "middle"))
    p.append(line(375, 158, 375, 172, ORANGE[0], 1.3, marker="arrow-orange"))
    p.append(line(375, 204, 375, 218, ORANGE[0], 1.3, marker="arrow-orange"))
    p.append(line(375, 258, 375, 272, ORANGE[0], 1.3, marker="arrow-orange"))
    p.append(text(375, 344, "REINFORCE + 学习基线", 7, BODY, 600, "middle"))
    p.append(text(375, 364, "策略熵 + 平衡损失", 7, BODY, 500, "middle"))
    p.append(text(375, 384, "主方法 RLR-B", 7, ORANGE[3], 700, "middle"))
    p.append(text(375, 406, "变体：RLR-G / RLR-S", 6.8, MUTED, 500, "middle"))
    p.append(text(375, 432, "非严格 MDP；方差大", 6.8, RED[3], 600, "middle"))
    p.append(text(375, 452, "对超参更敏感", 6.8, RED[3], 600, "middle"))

    # HASH
    p.append(panel(500, 92, 230, 420, "HASH：静态哈希", TEAL))
    p.append(rect(514, 132, 202, 26, TEAL[1], TEAL[2], 6))
    p.append(text(615, 149, "token ID（SentencePiece）", 7.4, TEAL[3], 600, "middle"))
    p.append(rect(514, 174, 202, 30, GREEN[1], GREEN[2], 6))
    p.append(text(615, 193, "专家号 = token ID mod E", 7.4, GREEN[3], 700, "middle"))
    p.append(rect(514, 220, 202, 38, PURPLE[1], PURPLE[2], 6))
    p.append(text(615, 243, "固定专家 → FFN", 7.5, PURPLE[3], 700, "middle"))
    p.append(line(615, 158, 615, 172, TEAL[0], 1.3, marker="arrow-teal"))
    p.append(line(615, 204, 615, 218, TEAL[0], 1.3, marker="arrow-teal"))
    p.append(text(615, 292, "无路由器参数", 7.2, BODY, 600, "middle"))
    p.append(text(615, 312, "不随上下文变化", 7.2, BODY, 500, "middle"))
    p.append(text(615, 338, "E 越大越不均衡", 7.2, RED[3], 600, "middle"))
    p.append(text(615, 358, "（Figure 9 溢出上升）", 6.3, MUTED, 400, "middle"))
    p.append(text(615, 384, "无学习开销、实现最简", 7, TEAL[3], 600, "middle"))
    p.append(text(615, 420, "主扫描中效果最弱", 7, RED[3], 600, "middle"))
    p.append(text(615, 442, "Emax 较大、Estart 最大", 6.8, MUTED, 500, "middle"))

    p.append(rect(20, 530, 710, 44, "#ffffff", GRID[2], 8))
    p.append(text(36, 548, "论文关键发现：三种差异很大的路由训练方法，在 N 与 E 上都被同一形式的双线性 scaling law 准确描述。", 7.8, BODY, 600))
    p.append(text(36, 564, "S-BASE 在所有规模上最稳；RL-R 在小 N 很有竞争力但对超参敏感；HASH 最弱，却在单层路由时能追平 S-BASE。", 7.5, MUTED, 500))

    p.append(footer("S-BASE 用 Sinkhorn 最优传输替代 BASE 的 Hungarian 匹配；RL-R 是首个在大型 Transformer 上系统的 RL 路由实验", 594))
    return "".join(p)


# ---------------------------------------------------------------- figure 3
def fig03_bilinear_saturation():
    """Bilinear fit, saturation, and RMSLE comparison."""
    w, h = 750, 620
    p = [header(w, h, "从可分离到双线性，再到有界饱和",
                "log L(N,E) = a log N + b log Ê + c log N log Ê + d；c > 0 表示路由收益随 N 递减")]

    # left plot
    p.append(panel(24, 92, 350, 386, "固定 N 的 loss–E 曲线（示意）", BLUE))
    x0, x1 = 76, 356
    y0, y1 = 400, 178

    def sx(loge):
        return x0 + (math.log10(loge) - math.log10(2)) / (math.log10(512) - math.log10(2)) * (x1 - x0)

    def sy(v):
        return y0 - (v - 2.0) / 1.2 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.1))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.1))
    for v in (2.0, 2.4, 2.8, 3.2):
        p.append(text(x0 - 8, sy(v) + 3, f"{v:.1f}", 6.4, MUTED, 400, "end"))
    for e in (2, 8, 32, 128, 512):
        p.append(text(sx(e), y0 + 15, str(e), 6.4, MUTED, 400, "middle"))
    p.append(text(216, 428, "专家数 E（对数刻度）", 7, MUTED, 400, "middle"))
    p.append(
        f'<text x="28" y="290" font-size="7" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 28 290)">验证 loss</text>'
    )

    curves = [
        ("N = 15M", RED[0], [(2, 2.98), (8, 2.82), (32, 2.68), (128, 2.57), (512, 2.49)]),
        ("N = 130M", ORANGE[0], [(2, 2.70), (8, 2.60), (32, 2.52), (128, 2.46), (512, 2.41)]),
        ("N = 1.3B", BLUE[0], [(2, 2.40), (8, 2.35), (32, 2.31), (128, 2.28), (512, 2.26)]),
    ]
    for name, color, pts in curves:
        p.append(polyline(" ".join(f"{sx(e):.1f},{sy(v):.1f}" for e, v in pts), color, 2.2))
        p.append(text(sx(512) + 4, sy(pts[-1][1]) - 3, name, 6.2, color, 600))
    p.append(text(204, 456, "b(N) = b + c log N：N 越大，斜率越平", 7.2, BLUE[3], 600, "middle"))
    p.append(text(204, 470, "E 小端：Estart 初始开销；E 大端：Emax 饱和", 6.8, MUTED, 500, "middle"))

    # right RMSLE bars
    p.append(panel(390, 92, 336, 386, "拟合误差（Table 1，RMSLE ×10⁻⁴）", ORANGE))
    x0b, y0b, y1b = 436, 408, 200

    def syb(v):
        return y0b - v / 100 * (y0b - y1b)

    p.append(line(x0b, y0b, 712, y0b, GRAY[0], 1.1))
    for v in (0, 20, 40, 60, 80, 100):
        p.append(line(x0b, syb(v), 712, syb(v), GRID[2] if v else GRAY[2], 0.8))
        p.append(text(x0b - 8, syb(v) + 3, str(v), 6.3, MUTED, 400, "end"))

    methods = [("S-BASE", [80, 60, 58, 46]), ("RL-R", [90, 57, 56, 29]), ("HASH", [90, 60, 56, 19])]
    colors = [GRAY[0], BLUE[0], ORANGE[0], TEAL[0]]
    labels = ["可分离 Eq(5)", "双线性 Eq(7)", "双线性+饱和 Eq(1)", "per-N 下界"]
    for mi, (name, vals) in enumerate(methods):
        gx = 460 + mi * 92
        for vi, val in enumerate(vals):
            bx = gx + vi * 15
            p.append(rect(bx, syb(val), 11, y0b - syb(val), colors[vi], colors[vi], 1))
            if vi in (0, 2):
                p.append(text(bx + 5.5, syb(val) - 5, str(val), 5.6, colors[vi], 700, "middle"))
        p.append(text(gx + 22.5, y0b + 16, name, 6.8, BODY, 700, "middle"))
    for i, (lab, color) in enumerate(zip(labels, colors)):
        ly = 132 + i * 16
        p.append(rect(408, ly - 8, 10, 10, color, color, 2))
        p.append(text(422, ly + 1, lab, 6.4, BODY, 500))
    p.append(text(558, 448, "Table 2：稠密拟合 αN = 0.078（Kaplan 0.076），Nc = 3.568e13（8.8e13）", 6.2, MUTED, 500, "middle"))

    # table 3 coefficients
    p.append(rect(24, 500, 702, 70, "#ffffff", GRID[2], 8))
    p.append(text(40, 520, "Eq.(1) 拟合系数（Table 3）：S-BASE  a=-0.082  b=-0.108  c=0.009  d=1.104  Estart=1.847  Emax=314.5", 7.5, BODY, 600))
    p.append(text(40, 538, "RL-R  a=-0.083  b=-0.126  c=0.012  d=1.111  Estart=1.880  Emax=470.0", 7.5, BODY, 600))
    p.append(text(40, 556, "HASH  a=-0.087  b=-0.136  c=0.012  d=1.157  Estart=4.175  Emax=477.7", 7.5, BODY, 600))

    p.append(footer("S-BASE 的 c 最小 → 缩放最好；HASH 的 Estart 最大 → 小 E 端开销最高；Emax 越大越晚饱和", 594))
    return "".join(p)


# ---------------------------------------------------------------- figure 4
def fig04_fb_generalization():
    """Change of variables (N,E) -> (F,B), K and R variations."""
    w, h = 750, 620
    p = [header(w, h, "换变量：(N,E) → (F,B) 让 K 与 R 的等损失线重叠",
                "F = 每 token 前向 TeraFLOPs（≈2N）；P = 总参数；B = P/F；用 F、B̂ 替代 N、Ê")]

    # left panel: (N,E) contours not overlapping
    p.append(panel(24, 92, 350, 368, "(N,E)：不同 K / R 的等损失线不重合", GRAY))
    lx0, lx1, ly0, ly1 = 78, 352, 404, 152
    p.append(line(lx0, ly0, lx1, ly0, GRAY[0], 1.1))
    p.append(line(lx0, ly0, lx0, ly1, GRAY[0], 1.1))
    p.append(text(215, 432, "稠密模型规模 N（示意）", 7, MUTED, 400, "middle"))
    p.append(
        f'<text x="34" y="282" font-size="7" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 34 282)">专家数 E</text>'
    )
    for i, (label, color, shift) in enumerate((
        ("K=1", BLUE[0], 0), ("K=2", ORANGE[0], 26), ("K=4", PURPLE[0], 52),
    )):
        pts = []
        for t in range(6):
            x = lx0 + 25 + t * 38 + shift
            y = ly0 - 14 - t * 36
            pts.append(f"{x},{y}")
        p.append(polyline(" ".join(pts), color, 2.2))
        p.append(text(lx0 + 28 + i * 82, 132, label, 6.6, color, 700))
        p.append(line(lx0 + 8 + i * 82, 128, lx0 + 22 + i * 82, 128, color, 2.2))
    p.append(text(199, 452, "同一 loss 在不同 K 下对应不同的 (N,E)", 6.9, RED[3], 600, "middle"))

    # right panel: (F,B) overlapping
    p.append(panel(384, 92, 342, 368, "(F,B)：不同 K / R 的等损失线几乎重合", ORANGE))
    rx0, rx1, ry0, ry1 = 438, 712, 404, 152
    p.append(line(rx0, ry0, rx1, ry0, GRAY[0], 1.1))
    p.append(line(rx0, ry0, rx0, ry1, GRAY[0], 1.1))
    p.append(text(575, 432, "前向计算 F（TeraFLOPs，示意）", 7, MUTED, 400, "middle"))
    p.append(
        f'<text x="398" y="282" font-size="7" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 398 282)">参数利用率 B</text>'
    )
    for i, (label, color) in enumerate((
        ("K=1", BLUE[0]), ("K=2", ORANGE[0]), ("K=4", PURPLE[0]),
    )):
        pts = []
        for t in range(6):
            x = rx0 + 25 + t * 38 + i * 3
            y = ry0 - 14 - t * 36
            pts.append(f"{x},{y}")
        p.append(polyline(" ".join(pts), color, 1.9, dashed=(i == 2)))
        p.append(text(rx0 + 28 + i * 82, 132, label, 6.6, color, 700))
        p.append(line(rx0 + 8 + i * 82, 128, rx0 + 22 + i * 82, 128, color, 2.2))
    p.append(text(575, 452, "共享拟合可以复用到不同 K / R（R=0.25 略偏）", 6.9, ORANGE[3], 600, "middle"))

    p.append(rect(24, 478, 702, 90, "#ffffff", GRID[2], 8))
    p.append(text(40, 498, "K 的选择：高 K 每步 loss 更好，但 K=1 始终在 FLOPs 帕累托前沿；把 K 减半实测约 2× 训练/推理加速。论文建议 K=1。", 7.4, BODY, 600))
    p.append(text(40, 518, "R 的选择：路由频率越高越好（建议 0.5 ≤ R ≤ 1）；HASH 在高频下变平，S-BASE 受益更多；共享路由决策会削弱 S-BASE。", 7.4, BODY, 600))
    p.append(text(40, 538, "实验网格：K ∈ {1,2,4}、R ∈ {0.25,0.5,1.0}、E ∈ {8,64,256}、N ∈ {15M,370M,870M}；等损失线用 Eq (1)/(2) 计算。", 7.2, MUTED, 500))
    p.append(text(40, 556, "结论：K、R 细节几乎不影响缩放行为；loss 可由 F 与 P 预测（但共享拟合只在 S-BASE 的 K/R 变体上验证）。", 7.2, MUTED, 500))

    p.append(footer("Eq (2)：log L(F,B) = a log F + b log B̂ + c log F log B̂ + d；B=P/F，B→B̂ 用同一饱和变换", 590))
    return "".join(p)


# ---------------------------------------------------------------- figure 5
def fig05_epc_cutoff():
    """Effective parameter count and N_cutoff."""
    w, h = 750, 620
    p = [header(w, h, "有效参数 EPC 与路由上限 N_cutoff",
                "把路由模型映射成同等 loss 的稠密模型 N̄；log L(N,E) = a log N̄ + d")]

    # left plot Nbar_max vs N
    p.append(panel(24, 92, 350, 388, "最大有效参数 N̄_max(N)（log-log 示意）", BLUE))
    x0, x1 = 76, 354
    y0, y1 = 412, 150

    def sx(n):
        return x0 + (math.log10(n) - 7) / 5 * (x1 - x0)

    def sy(n):
        return y0 - (math.log10(n) - 7) / 5 * (y0 - y1)

    p.append(line(x0, y0, x1, y0, GRAY[0], 1.1))
    p.append(line(x0, y0, x0, y1, GRAY[0], 1.1))
    for exp in (7, 9, 11, 12):
        p.append(text(sx(10 ** exp), y0 + 15, f"1e{exp}", 6.2, MUTED, 400, "middle"))
    for exp in (7, 9, 11, 12):
        p.append(text(x0 - 8, sy(10 ** exp) + 3, f"1e{exp}", 6.2, MUTED, 400, "end"))
    p.append(text(215, 438, "基础模型规模 N", 7, MUTED, 400, "middle"))
    p.append(
        f'<text x="30" y="284" font-size="7" fill="{MUTED}" '
        f'font-family="{FONT}" text-anchor="middle" '
        f'transform="rotate(-90 30 284)">有效参数 N̄</text>'
    )
    p.append(line(sx(10 ** 7), sy(10 ** 7), sx(10 ** 12), sy(10 ** 12), GRAY[0], 1.3, dashed=True))
    p.append(text(sx(10 ** 9) + 22, sy(10 ** 8.55) + 4, "N̄ = N（稠密）", 6.4, GRAY[3], 600))

    # Illustrative curves: Nbar > N before cutoff, then joins the diagonal.
    def draw_curve(cut_exp, color, gap_scale=1.0):
        pts = []
        for i in range(61):
            ex = 7 + i * (12 - 7) / 60
            n = 10 ** ex
            if ex <= cut_exp:
                gap = gap_scale * 1.15 * ((cut_exp - ex) / max(0.6, cut_exp - 7)) ** 0.8
                nb = 10 ** (ex + gap)
            else:
                nb = n
            pts.append(f"{sx(n):.1f},{sy(nb):.1f}")
        return polyline(" ".join(pts), color, 2.2)

    p.append(draw_curve(math.log10(937e9), BLUE[0], 1.0))
    p.append(draw_curve(math.log10(85e9), ORANGE[0], 0.92))
    p.append(draw_curve(math.log10(83e9), TEAL[0], 0.78))
    # cutoff markers
    for val, color, label, dx, dy, anchor in (
        (937e9, BLUE[3], "S-BASE 937B", -10, -12, "end"),
        (85e9, ORANGE[3], "RL-R 85B", -8, -10, "end"),
        (83e9, TEAL[3], "HASH 83B", 10, 14, "start"),
    ):
        x, y = sx(val), sy(val)
        p.append(circle(x, y, 3.8, color))
        p.append(text(x + dx, y + dy, label, 6.2, color, 700, anchor))
    p.append(text(199, 460, "N ≤ Ncutoff 时 N̄ > N（路由有益）；N ≥ Ncutoff 时曲线并入对角线", 6.6, BODY, 500, "middle"))

    # right panel: EPC task differences
    p.append(panel(384, 92, 342, 388, "示例：同一模型，不同任务的 EPC", ORANGE))
    p.append(text(409, 142, "N = 110M，E = 32 的模型：", 8, BODY, 700))
    tasks = [
        ("验证集 loss", 370, BLUE),
        ("LAMBADA", 284, TEAL),
        ("The Pile", 535, ORANGE),
    ]
    for i, (name, val, color) in enumerate(tasks):
        y = 176 + i * 58
        p.append(text(410, y, name, 7.4, BODY, 600))
        barw = val / 600 * 270
        p.append(rect(410, y + 10, 270, 16, "#ffffff", GRID[2], 4))
        p.append(rect(410, y + 10, barw, 16, color[1], color[0], 4))
        p.append(text(410 + barw + 6, y + 22, f"{val}M", 7, color[3], 700))
    p.append(text(555, 352, "验证集 370M / LAMBADA 284M / Pile 535M", 6.8, MUTED, 500, "middle"))
    p.append(text(409, 382, "原因：下游任务的缩放系数 a、b、c 不同；", 7.2, BODY, 500))
    p.append(text(409, 400, "WikiText-103 的 b 更大、a 更小；RL-R 在", 7.2, BODY, 500))
    p.append(text(409, 418, "LAMBADA 的 b(N) 到 N=410M 才被 S-BASE 反超；", 7.2, BODY, 500))
    p.append(text(409, 436, "C4 上 S-BASE 始终优于 RL-R。", 7.2, BODY, 500))

    p.append(rect(24, 496, 702, 78, "#ffffff", GRID[2], 8))
    p.append(text(40, 516, "EPC：N̄ = N^{α(Ê)/α(Estart)} · (Ê/Estart)^{b/α(Estart)}，α(E) = a + c log E", 7.6, BODY, 600))
    p.append(text(40, 536, "Ncutoff = 10^{-b/c}：S-BASE 937B、RL-R 85B、HASH 83B；路由不能让有效参数超过 Ncutoff", 7.6, BODY, 600))
    p.append(text(40, 556, "注意：这是从 N ≤ 1.3B 外推的结果；b 只差 0.01 就会让 Ncutoff 移动几个数量级（§G）。", 7.4, RED[3], 600))

    p.append(footer("饱和项 Emax 决定 N̄_max 有界：去掉饱和变换，N̄_max 会无界——Ncutoff 的存在依赖 Eq (10)", 594))
    return "".join(p)


# ---------------------------------------------------------------- figure 6
def fig06_boundaries():
    """Boundaries and lineage."""
    w, h = 750, 620
    p = [header(w, h, "证据边界与后续谱系",
                "130B token 固定预算、以验证 loss 为主；下游任务与 token 数都会改变缩放系数")]

    # left boundaries
    p.append(panel(24, 92, 350, 356, "论文自己的边界 / 未解问题", RED))
    items = [
        "130B token：所有 N 同一预算，非 compute-optimal",
        "未收敛：15M 再训 4×（500B token）仍降 0.05",
        "b 随 token 数变化；LR schedule 也影响 b",
        "大多单 seed；130M/100k 步的 3 seed 差异 ≤ 0.01",
        "下游只测 5 个 zero-shot 任务（App E）",
        "N 只扫到 1.3B（外加 7B RL-R 与不同超参）",
        "Ncutoff 由外推得到，对 b 极敏感",
        "Eq (2) 的共享拟合在 S-BASE 的 K/R 变体上验证",
    ]
    for i, item in enumerate(items):
        y = 138 + i * 34
        p.append(circle(42, y - 5, 3, RED[0]))
        p.append(text(54, y, item, 7.1, BODY, 500))

    # right lineage
    p.append(panel(384, 92, 342, 356, "后续谱系（外部工作）", PURPLE))
    cards = [
        ("2022 本文", "N/E 双轴、EPC、K=1、E 64–128、验证 loss", BLUE),
        ("2024 Mixtral", "8 专家 top-2；47B 总 / 13B 激活；32k", ORANGE),
        ("2024 细粒度 MoE 缩放", "加入粒度 G；G=1 相对最优多花 1.7–2.2× FLOPs", PURPLE),
        ("2024/25 DeepSeek-V3 / OLMoE", "aux-loss-free、671B/37B；64 队 top-8、全开放", TEAL),
    ]
    for i, (title, body, color) in enumerate(cards):
        y = 130 + i * 76
        p.append(rect(400, y, 310, 64, color[1], color[2], 7))
        p.append(text(414, y + 19, title, 7.6, color[3], 700))
        p.append(text(414, y + 38, body, 6.8, BODY, 500))
        if i < 3:
            p.append(line(555, y + 64, 555, y + 74, GRAY[0], 1.3, marker="arrow-gray"))
    p.append(text(555, 440, "不同 token 预算、数据、架构：系数不能直接照搬", 6.8, MUTED, 500, "middle"))

    p.append(rect(24, 466, 702, 84, "#ffffff", GRID[2], 8))
    p.append(text(40, 486, "论文的实践建议：N ≤ 1.3B 时用路由；S-BASE 作默认；目标 E ∈ {64,128}；K=1；路由频率 0.5 ≤ R ≤ 1。", 7.6, BODY, 600))
    p.append(text(40, 506, "新路由方法必须在多个 N、E 上验证——单点结果不能外推；未来研究应重点关注 c 与 Emax。", 7.6, BODY, 600))
    p.append(text(40, 526, "7B RL-R 补充实验（100B token、不同 batch/超参）仍显著优于稠密基线，说明路由收益不只在 1.3B 以下。", 7.2, MUTED, 500))

    p.append(footer("它奠定了 MoE 缩放的共同语言：N/E/P/F/B/EPC；也把 130B token、验证 loss 与外推敏感性留给了后来者", 594))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-two-axes.svg": fig01_two_axes(),
        "fig02-three-techniques.svg": fig02_three_techniques(),
        "fig03-bilinear-saturation.svg": fig03_bilinear_saturation(),
        "fig04-fb-generalization.svg": fig04_fb_generalization(),
        "fig05-epc-cutoff.svg": fig05_epc_cutoff(),
        "fig06-boundaries.svg": fig06_boundaries(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
