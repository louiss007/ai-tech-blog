#!/usr/bin/env python3
"""Generate the six diagrams for the OLMoE article.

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
    {text(width / 2, 38, title, 22, INK, 700, "middle")}
    {text(width / 2, 62, subtitle, 11.5, MUTED, 400, "middle")}
"""


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def panel(x, y, w, h, title, color, fill="#f8fafc", size=10.5):
    return (
        rect(x, y, w, h, fill, GRID[2], 10)
        + text(x + w / 2, y + 25, title, size, color[3], 700, "middle")
    )


def axes(x0, y0, w, h, xmin, xmax, ymin, ymax, xticks, yticks,
         xlabel="", ylabel="", xfmt=str, yfmt=str):
    out = []
    for yt in yticks:
        yy = y0 + h - (yt - ymin) / (ymax - ymin) * h
        out.append(line(x0, yy, x0 + w, yy, GRID, 1))
        out.append(text(x0 - 7, yy + 3, yfmt(yt), 8, MUTED, 400, "end"))
    for xt in xticks:
        xx = x0 + (xt - xmin) / (xmax - xmin) * w
        out.append(line(xx, y0, xx, y0 + h, GRID, 1))
        out.append(text(xx, y0 + h + 15, xfmt(xt), 8, MUTED, 400, "middle"))
    out.append(line(x0, y0, x0, y0 + h, LINE, 1.2))
    out.append(line(x0, y0 + h, x0 + w, y0 + h, LINE, 1.2))
    if xlabel:
        out.append(text(x0 + w / 2, y0 + h + 31, xlabel, 8.5, MUTED, 500, "middle"))
    if ylabel:
        out.append(text(x0, y0 - 9, ylabel, 8.5, MUTED, 500, "start"))
    return "".join(out)


def curve(fn, x0, y0, w, h, xmin, xmax, ymin, ymax, color, width=2.4,
          dashed=False, samples=120):
    pts = []
    for i in range(samples + 1):
        xv = xmin + (xmax - xmin) * i / samples
        yv = fn(xv)
        px = x0 + (xv - xmin) / (xmax - xmin) * w
        py = y0 + h - (yv - ymin) / (ymax - ymin) * h
        pts.append(f"{px:.1f},{py:.1f}")
    return polyline(" ".join(pts), color, width, dashed)


# ---------------------------------------------------------------- figure 1
def fig01_parameter_ledger():
    """Dense FFN vs 64 experts, plus the parameter ledger."""
    w, h = 750, 620
    p = [header(w, h, "6.9B 总参数，1.3B 激活：钱花在哪",
                "16 层、d=2048、64 个 FFN 1024 的专家；每 token 只走 8 个")]

    p.append(panel(24, 92, 352, 400, "一层 FFN：一个大块 vs 64 个小块", BLUE))

    # dense
    p.append(text(56, 130, "稠密 FFN", 10, BLUE[3], 700))
    p.append(rect(56, 144, 108, 84, BLUE[1], BLUE[0], 8))
    p.append(text(110, 178, "FFN", 12, BLUE[3], 700, "middle"))
    p.append(text(110, 196, "8,192", 10, BLUE[3], 600, "middle"))
    p.append(text(110, 212, "1 个块", 8, MUTED, 400, "middle"))

    # arrow
    p.append(line(176, 186, 204, 186, GRAY[0], 1.6, marker="arrow-gray"))

    # moe
    p.append(text(212, 130, "MoE：64 个专家", 10, ORANGE[3], 700))
    p.append(rect(212, 144, 128, 26, GREEN[1], GREEN[0], 6))
    p.append(text(276, 161, "Router · top-8", 8.2, GREEN[3], 700, "middle"))

    grid_x, grid_y = 212, 184
    cell, gap = 13, 3
    picks = {(0, 0), (1, 2), (2, 4), (3, 6), (4, 1), (5, 3), (6, 5), (7, 7)}
    for r in range(8):
        for c in range(8):
            x = grid_x + c * (cell + gap)
            y = grid_y + r * (cell + gap)
            on = (r, c) in picks
            p.append(rect(x, y, cell, cell,
                          ORANGE[0] if on else "#ffffff",
                          ORANGE[0] if on else GRID[2], 2))
    p.append(text(276, 330, "64 个专家 × 16 层", 8.2, BODY, 500, "middle"))
    p.append(text(276, 345, "橙色 = 每 token 激活的 8 个", 8, MUTED, 400, "middle"))

    # notes
    p.append(rect(44, 370, 312, 96, "#ffffff", GRID[2], 8))
    p.append(text(58, 392, "等价关系", 8.8, INK, 700))
    p.append(text(58, 410, "稠密 8,192 ≈ 8 × 1,024（激活）", 8.4, BODY, 400))
    p.append(text(58, 427, "但 MoE 还多存 56 个未激活专家", 8.4, BODY, 400))
    p.append(text(58, 444, "组合数：C(64,8) ≈ 4.4B", 8.4, ORANGE[3], 600))

    # right: composition bars
    p.append(panel(396, 92, 330, 400, "参数构成：总参数 vs 激活参数", TEAL))

    def stacked(x, y, total_w, parts, title, note, legend):
        p.append(text(x, y - 12, title, 9.5, INK, 700))
        cx = x
        for label, value, color in parts:
            seg = total_w * value
            p.append(rect(cx, y, max(seg, 0.8), 34, color[1], color[0], 4))
            if seg > 52:
                p.append(text(cx + seg / 2, y + 16, label, 8.2, color[3], 700, "middle"))
                p.append(text(cx + seg / 2, y + 29, f"{value * 100:.0f}%", 7.4, color[3], 500, "middle"))
            cx += seg
        p.append(text(x, y + 50, note, 8, MUTED, 400))
        p.append(text(x, y + 68, legend, 7.8, BODY, 500))

    stacked(420, 150, 282, [
        ("专家 6.44B", 0.932, ORANGE),
        ("注意力 0.27B", 0.039, BLUE),
        ("词嵌入 0.21B", 0.030, GRAY),
    ], "总参数 6.91B", "93% 的权重在专家里；它们都要存进显存",
        "专家 93% · 注意力 4% · 词嵌入 3%")

    stacked(420, 262, 282, [
        ("专家 0.81B", 0.629, ORANGE),
        ("注意力 0.27B", 0.210, BLUE),
        ("词嵌入 0.21B", 0.161, GRAY),
    ], "激活参数 1.28B", "每 token 只有 63% 的计算花在专家上",
        "专家 63% · 注意力 21% · 词嵌入 16%")

    p.append(rect(420, 348, 282, 118, "#ffffff", GRID[2], 8))
    p.append(mono(434, 370, "6.44 + 0.27 + 0.21 = 6.91B", 9.6, INK, 600))
    p.append(mono(434, 391, "0.81 + 0.27 + 0.21 = 1.28B", 9.6, INK, 600))
    p.append(text(434, 415, "路由器：2048 × 64 × 16 ≈ 2.1M", 8.2, MUTED, 400))
    p.append(text(434, 433, "可忽略，不计入上图", 8.2, MUTED, 400))
    p.append(text(434, 455, "“1B-7B”是四舍五入的标签", 8.6, RED[3], 600))

    p.append(footer("MoE 省的是每 token 计算，不省显存：总参数决定容量，激活参数决定 FLOPs", 552))
    return "".join(p)


# ---------------------------------------------------------------- figure 2
def fig02_data_mix():
    """OLMoE-Mix composition and the token budget."""
    w, h = 750, 600
    p = [header(w, h, "5.1T token 从哪来：DCLM 占 95%",
                "唯一 token 4.06T；训练 1.3 个 epoch，最后 100B 退火")]

    p.append(panel(24, 92, 702, 205, "OLMoE-Mix：按 GPT-NeoX tokenizer 计数", TEAL))

    # total strip
    x0, y0, total_w = 52, 138, 646
    segs = [
        ("DCLM 3,860B", 0.9507, ORANGE),
        ("StarCoder 101B", 0.0249, BLUE),
        ("peS2o 57B", 0.0141, TEAL),
        ("arXiv 21B", 0.0052, PURPLE),
        ("其他 3 项", 0.0051, GRAY),
    ]
    cx = x0
    for label, frac, color in segs:
        seg = total_w * frac
        p.append(rect(cx, y0, max(seg, 1), 42, color[1], color[0], 4))
        if seg > 100:
            p.append(text(cx + seg / 2, y0 + 19, label, 10, color[3], 700, "middle"))
            p.append(text(cx + seg / 2, y0 + 34, f"{frac * 100:.1f}%", 8.2, color[3], 500, "middle"))
        cx += seg

    p.append(text(x0, y0 + 64, "DCLM-Baseline 一家占 95.1%；代码、论文、数学、百科加起来不到 5%", 8.8, BODY, 400))
    p.append(text(x0, y0 + 83, "论文称约 1.3 epoch；实际计费 5,033B；再加 100B 退火 → 5,133B", 8.8, BODY, 500))
    p.append(text(x0, y0 + 112, "细段：StarCoder 2.5% · peS2o 1.4% · arXiv 0.5% · 其他 0.5%", 8, MUTED, 400))

    # zoom panel
    p.append(panel(24, 314, 702, 190, "把非 DCLM 部分放大：长尾约 208B token", BLUE))

    rows = [
        ("StarCoder", 101, "代码"),
        ("peS2o", 57.2, "STEM 论文"),
        ("arXiv", 21.1, "STEM 论文"),
        ("OpenWebMath", 12.7, "数学网页"),
        ("Algebraic Stack", 12.6, "数学证明代码"),
        ("Wikipedia & Wikibooks", 3.69, "百科"),
    ]
    maxv = 101
    bx, by = 190, 346
    for i, (name, value, kind) in enumerate(rows):
        y = by + i * 24
        p.append(text(bx - 10, y + 10, name, 8.4, BODY, 600, "end"))
        bw = 360 * value / maxv
        p.append(rect(bx, y, max(bw, 2), 14, BLUE[1], BLUE[0], 3))
        p.append(text(bx + bw + 6, y + 11, f"{value}B · {kind}", 7.8, MUTED, 400))

    p.append(footer("过滤规则：32 次以上重复 n-gram（n=1–13）整篇删除；StarCoder 另删低星仓库与高频词文档", 548))
    return "".join(p)


# ---------------------------------------------------------------- figure 3
def fig03_three_vs_two():
    """MoE vs dense: token/FLOP account vs wall-clock account."""
    w, h = 750, 640
    p = [header(w, h, "3× 的 token 账，为什么只剩 2× 墙钟",
                "同一受控实验：1.3B 激活 vs 1.3B 稠密，各 130B token，128 张 H100")]

    # curves
    dense = lambda t: 2.52 + 0.58 * math.exp(-t / 45.0)
    moe = lambda t: 2.51 + 0.59 * math.exp(-t / 14.0)

    # left: tokens
    p.append(panel(24, 92, 345, 410, "loss vs 训练 token", BLUE))
    ax0, ay0, aw, ah = 66, 140, 270, 300
    p.append(axes(ax0, ay0, aw, ah, 0, 130, 2.45, 3.1,
                  [0, 40, 80, 120], [2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1],
                  "训练 token（B）", "loss", xfmt=lambda v: f"{int(v)}"))
    p.append(curve(dense, ax0, ay0, aw, ah, 0, 130, 2.45, 3.1, BLUE[0], 2.4))
    p.append(curve(moe, ax0, ay0, aw, ah, 0, 130, 2.45, 3.1, ORANGE[0], 2.4))
    # target line
    ty = ay0 + ah - (2.60 - 2.45) / (3.1 - 2.45) * ah
    p.append(line(ax0, ty, ax0 + aw, ty, RED[0], 1.2, dashed=True))
    p.append(text(ax0 + aw - 4, ty - 6, "同一 loss", 8, RED[3], 600, "end"))
    # markers
    p.append(circle(ax0 + 89 / 130 * aw, ty, 4, "#ffffff", BLUE[0], 2))
    p.append(circle(ax0 + 27 / 130 * aw, ty, 4, "#ffffff", ORANGE[0], 2))
    p.append(text(ax0 + 92 / 130 * aw, ty - 12, "稠密 ~89B", 7.8, BLUE[3], 600, "middle"))
    p.append(text(ax0 + 24 / 130 * aw, ty + 18, "MoE ~27B", 7.8, ORANGE[3], 600, "middle"))
    lx, ly = ax0 + aw - 86, ay0 + 8
    p.append(rect(lx, ly, 78, 36, "#ffffff", GRID[2], 4))
    p.append(line(lx + 8, ly + 12, lx + 24, ly + 12, ORANGE[0], 2.2))
    p.append(text(lx + 29, ly + 15, "MoE", 7.6, ORANGE[3], 700))
    p.append(line(lx + 8, ly + 26, lx + 24, ly + 26, BLUE[0], 2.2))
    p.append(text(lx + 29, ly + 29, "稠密", 7.6, BLUE[3], 700))
    p.append(text(ax0 + aw / 2, ay0 + ah - 18, "同等 loss：约 3× 更少 token / FLOP", 8.8, ORANGE[3], 700, "middle"))

    # right: wall clock
    p.append(panel(381, 92, 345, 410, "loss vs 墙钟（小时）", ORANGE))
    bx0, by0, bw, bh = 423, 140, 270, 300
    p.append(axes(bx0, by0, bw, bh, 0, 8, 2.45, 3.1,
                  [0, 2, 4, 6, 8], [2.5, 2.6, 2.7, 2.8, 2.9, 3.0, 3.1],
                  "训练时间（小时）", "loss", xfmt=lambda v: f"{int(v)}"))
    dense_h = lambda hr: dense(hr * 128 * 37500 * 3600 / 1e9)
    moe_h = lambda hr: moe(hr * 128 * 23600 * 3600 / 1e9)
    p.append(curve(dense_h, bx0, by0, bw, bh, 0, 8, 2.45, 3.1, BLUE[0], 2.4))
    p.append(curve(moe_h, bx0, by0, bw, bh, 0, 8, 2.45, 3.1, ORANGE[0], 2.4))
    ty2 = by0 + bh - (2.60 - 2.45) / (3.1 - 2.45) * bh
    p.append(line(bx0, ty2, bx0 + bw, ty2, RED[0], 1.2, dashed=True))
    p.append(text(bx0 + bw - 4, ty2 - 6, "同一 loss", 8, RED[3], 600, "end"))
    lx2, ly2 = bx0 + bw - 86, by0 + 8
    p.append(rect(lx2, ly2, 78, 36, "#ffffff", GRID[2], 4))
    p.append(line(lx2 + 8, ly2 + 12, lx2 + 24, ly2 + 12, ORANGE[0], 2.2))
    p.append(text(lx2 + 29, ly2 + 15, "MoE", 7.6, ORANGE[3], 700))
    p.append(line(lx2 + 8, ly2 + 26, lx2 + 24, ly2 + 26, BLUE[0], 2.2))
    p.append(text(lx2 + 29, ly2 + 29, "稠密", 7.6, BLUE[3], 700))
    p.append(text(bx0 + bw / 2, by0 + bh - 18, "同等 loss：约 2× 墙钟", 8.8, ORANGE[3], 700, "middle"))

    # bottom numbers
    p.append(rect(24, 522, 702, 50, "#ffffff", GRID[2], 8))
    p.append(text(40, 543, "吞吐：MoE 23,600 token/s/GPU", 9.2, ORANGE[3], 700))
    p.append(text(40, 561, "稠密 37,500 token/s/GPU", 9.2, BLUE[3], 700))
    p.append(text(360, 543, "3× = 算法账（token / FLOP）", 9.2, BODY, 600))
    p.append(text(360, 561, "2× = 系统账（显存、AllToAll、GEMM 形状）", 9.2, BODY, 600))

    p.append(footer("曲线按论文报告的数字重绘，是示意图，不是原始训练日志；换集群与 batch，2× 会变", 600))
    return "".join(p)


# ---------------------------------------------------------------- figure 4
def fig04_decision_map():
    """Four design decisions, their evidence and the final choice."""
    w, h = 750, 650
    p = [header(w, h, "四个设计选择：论文买哪本账",
                "粒度、共享专家、路由、上采样；每一项都是一次受控对照")]

    cards = [
        ("专家粒度", "8 → 32 → 64 个小专家", "选 64 × 1024，top-8",
         ["8 → 32：HellaSwag / MMLU Var 约 +10%", "32 → 64：再 +1–2%，边际递减", "组合数 C(64,8) ≈ 4.4B"], ORANGE),
        ("共享专家", "要不要一个永远激活的专家", "不用",
         ["31 路由 + 1 共享：组合数少约 90%", "性能相近，共享略差", "LBL 不允许“常开专家”自然学出"], PURPLE),
        ("路由算法", "token 选专家，还是专家选 token", "dropless token-choice",
         ["TC 在所有任务上优于 EC", "EC 吞吐高约 20%（29,400 vs 24,400）", "EC 可能丢 token、依赖整个 batch"], TEAL),
        ("稀疏上采样", "从稠密检查点克隆专家，还是从头训", "不用",
         ["从 OLMo-1B 2T 上采样，再训 610B", "从头训约 500B 追上、600B 反超", "约 25% 稠密预算，而非 120%"], BLUE),
    ]

    for i, (title, question, choice, evidence, color) in enumerate(cards):
        col, row = i % 2, i // 2
        x = 24 + col * 362
        y = 92 + row * 262
        p.append(panel(x, y, 340, 244, title, color))
        p.append(text(x + 16, y + 52, question, 8.4, MUTED, 400))
        p.append(rect(x + 16, y + 62, 308, 34, color[1], color[2], 6))
        p.append(text(x + 170, y + 84, choice, 10, color[3], 700, "middle"))
        yy = y + 118
        for e in evidence:
            p.append(circle(x + 20, yy - 3, 2.2, color[0]))
            p.append(text(x + 30, yy, e, 8.2, BODY, 400))
            yy += 22
        p.append(text(x + 16, y + 218, "证据强度：单次运行 / 特定规模", 7.4, MUTED, 400))

    p.append(footer("结论都带条件：1.3B 激活、5T token、dropless + LBL；换规模或均衡策略可能翻转", 610))
    return "".join(p)


# ---------------------------------------------------------------- figure 5
def fig05_mmlu_active():
    """MMLU vs active parameters for the models in Table 4."""
    w, h = 750, 620
    p = [header(w, h, "MMLU vs 激活参数：OLMoE 在 ≤2B 激活区间最高",
                "OLMES 5-shot；点越靠左上，单位激活参数的能力越强")]

    x0, y0, aw, ah = 78, 120, 630, 390
    p.append(axes(x0, y0, aw, ah, 0.8, 9.6, 25, 75,
                  [1, 2, 4, 6, 8, 9], [30, 40, 50, 60, 70],
                  "激活参数（B）", "MMLU（%）", xfmt=lambda v: f"{v:g}"))

    # ≤2B band
    band_x = x0 + (2.0 - 0.8) / (9.6 - 0.8) * aw
    p.append(rect(x0, y0, band_x - x0, ah, ORANGE[1], None, 0))
    p.append(text(x0 + 10, y0 + 18, "≤2B 激活", 8.6, ORANGE[3], 700))

    def px(v):
        return x0 + (v - 0.8) / (9.6 - 0.8) * aw

    def py(v):
        return y0 + ah - (v - 25) / 50 * ah

    points = [
        ("OLMoE-1B-7B", 1.3, 54.1, RED, 12, -10, 9.5, True),
        ("OLMo-7B", 6.9, 54.9, BLUE, 10, -8, 8.2, False),
        ("Llama2-7B", 6.7, 46.2, BLUE, -8, -10, 8.2, False),
        ("Mistral-7B", 7.3, 64.0, BLUE, 10, 2, 8.2, False),
        ("DCLM-7B", 6.9, 64.4, BLUE, -8, -10, 8.2, False),
        ("Llama3.1-8B", 8.0, 66.9, BLUE, 10, 0, 8.2, False),
        ("Gemma2-9B", 9.2, 70.6, BLUE, -20, -12, 8.2, False),
        ("Qwen1.5-3B-14B", 2.7, 62.4, TEAL, 8, -8, 8.2, False),
        ("JetMoE", 2.2, 49.1, TEAL, 8, 10, 8.2, False),
        ("DeepSeek-3B-16B", 2.9, 45.5, TEAL, 8, 5, 8.2, False),
        ("Gemma2-3B", 2.6, 53.3, TEAL, 6, -8, 7.6, False),
        ("OpenMoE", 2.6, 27.4, TEAL, 8, 8, 7.6, False),
        ("DCLM-1B", 1.4, 48.5, ORANGE, 8, -8, 8.2, False),
        ("Llama3.2-1B", 1.2, 38.2, ORANGE, 8, 10, 8.2, False),
        ("OLMo-1B", 1.3, 32.1, ORANGE, 10, 16, 7.6, False),
    ]

    for label, xv, yv, color, dx, dy, size, star in points:
        cx, cy = px(xv), py(yv)
        if star:
            pts = []
            for k in range(10):
                ang = -math.pi / 2 + k * math.pi / 5
                r = 8 if k % 2 == 0 else 3.6
                pts.append(f"{cx + r * math.cos(ang):.1f},{cy + r * math.sin(ang):.1f}")
            p.append(
                f'<polygon points="{" ".join(pts)}" fill="{RED[0]}" '
                f'stroke="{RED[0]}" stroke-width="1.2"/>'
            )
        else:
            p.append(circle(cx, cy, 4.2, color[1], color[0], 1.6))
        p.append(text(cx + dx, cy + dy, label, size, color[3] if not star else RED[3], 700 if star else 500,
                      "middle" if dx == 0 else ("start" if dx > 0 else "end")))

    p.append(footer("数据来自论文 Table 4；模型名中的数字是四舍五入后的标签；MMLU 为 5-shot", 566))
    return "".join(p)


# ---------------------------------------------------------------- figure 6
def fig06_routing_analysis():
    """Saturation, domain specialization, and vocabulary specialization."""
    w, h = 750, 700
    p = [header(w, h, "路由分析：早期饱和，领域与词表分化",
                "C4 验证集 0.5%；k=1 的词表分析；模型有 244 个公开检查点")]

    # left: saturation
    p.append(panel(24, 92, 340, 270, "路由饱和：1% 时 top-8 已到 ~60%", BLUE, size=9.6))
    sx, sy, sw, sh = 66, 136, 270, 185
    p.append(axes(sx, sy, sw, sh, 0, 42, 0, 100, [1, 10, 20, 40], [0, 20, 40, 60, 80, 100],
                  "预训练进度（%）", "饱和率（%）", xfmt=lambda v: f"{int(v)}"))
    stages = [1, 10, 20, 40]
    top8 = [60, 72, 76, 80]
    top1 = [36, 45, 50, 55]

    def cat_line(vals, color, width=2.2):
        pts = []
        for s, v in zip(stages, vals):
            xx = sx + (s / 42) * sw
            yy = sy + sh - (v / 100) * sh
            pts.append(f"{xx:.1f},{yy:.1f}")
        return polyline(" ".join(pts), color, width)

    p.append(cat_line(top8, ORANGE[0]))
    p.append(cat_line(top1, TEAL[0]))
    for s, v in zip(stages, top8):
        p.append(circle(sx + s / 42 * sw, sy + sh - v / 100 * sh, 3, ORANGE[0]))
    for s, v in zip(stages, top1):
        p.append(circle(sx + s / 42 * sw, sy + sh - v / 100 * sh, 3, TEAL[0]))
    # random baselines
    for val, label, color in ((12.5, "随机 top-8 = 12.5%", GRAY[0]), (1.6, "随机 top-1 = 1.6%", GRAY[0])):
        yy = sy + sh - val / 100 * sh
        p.append(line(sx, yy, sx + sw, yy, color, 1, dashed=True))
    p.append(text(sx + 4, sy + 10, "top-8", 8.4, ORANGE[3], 700))
    p.append(text(sx + 4, sy + 23, "top-1", 8.4, TEAL[3], 700))
    p.append(text(sx + sw - 4, sy + sh - 18, "随机基线 1.6% / 12.5%", 7.2, MUTED, 400, "end"))

    # right: domain specialization
    p.append(panel(384, 92, 342, 270, "领域专业化：arXiv vs C4（第 0 层）", ORANGE, size=9.6))
    dx, dy, dw, dh = 426, 136, 270, 185
    p.append(axes(dx, dy, dw, dh, 0, 3, 0, 100, [0, 1, 2], [0, 20, 40, 60, 80, 100],
                  "专家 ID（第 0 层）", "该领域 token 占比（%）",
                  xfmt=lambda v: f"E{int(v)}"))
    vals = [
        ([98, 25, 15], "arXiv", ORANGE),
        ([13, 12, 12], "C4", BLUE),
    ]
    for j, (vs, label, color) in enumerate(vals):
        for i, v in enumerate(vs):
            bx = dx + 22 + i * 80 + j * 26
            bh = v / 100 * dh
            p.append(rect(bx, dy + dh - bh, 22, bh, color[1], color[0], 3))
            p.append(text(bx + 11, dy + dh - bh - 5, f"{v}%", 7.4, color[3], 700, "middle"))
        p.append(rect(dx + dw - 104 + j * 52, dy + 18, 10, 8, color[1], color[0], 2))
        p.append(text(dx + dw - 90 + j * 52, dy + 26, label, 7.8, BODY, 600))
    # uniform baseline
    yy = dy + dh - 12.5 / 100 * dh
    p.append(line(dx, yy, dx + dw, yy, GRAY[0], 1, dashed=True))
    p.append(text(dx + dw - 4, yy - 4, "均匀 12.5%", 7.2, MUTED, 400, "end"))

    # bottom: vocabulary chips
    p.append(panel(24, 384, 702, 236, "词表专业化：第 7 层，k=1 时最偏向的 token", PURPLE, size=9.8))
    chips = [
        ("E27", "非拉丁字母", "西里尔、天城文等脚本", ORANGE),
        ("E58", "标点与关系词", "引号、括号、§、such、which", BLUE),
        ("E7", "宗教文本", "God、Jesus、Quran、pray", PURPLE),
        ("E37", "日期与赛事", "Sunday、Christmas、Olympic", TEAL),
        ("E43", "地理与地缘", "Iraq、Iran、Saudi、Asia", GREEN),
        ("E4", "度量与科学记号", "sq、YR、GHz、mg、pixels", RED),
        ("E3", "家庭称谓", "grandmother、wife、daughter", ORANGE),
        ("E48 / E23", "连接词", "Then、Therefore、So、But", BLUE),
    ]
    cw, chh = 160, 86
    for i, (eid, role, examples, color) in enumerate(chips):
        col, row = i % 4, i // 4
        x = 40 + col * 170
        y = 414 + row * 96
        p.append(rect(x, y, cw, chh, color[1], color[2], 7))
        p.append(text(x + 10, y + 19, eid, 9.2, color[3], 700))
        p.append(text(x + 10, y + 37, role, 8.4, INK, 700))
        p.append(text(x + 10, y + 55, examples, 7.2, BODY, 400))

    p.append(footer("专业化 ≠ 功能性必要：论文没有做删专家消融；曲线按 Figure 20 重绘，领域与词表为示意", 654))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = [
        ("fig01-parameter-ledger.svg", fig01_parameter_ledger),
        ("fig02-data-mix.svg", fig02_data_mix),
        ("fig03-three-vs-two.svg", fig03_three_vs_two),
        ("fig04-decision-map.svg", fig04_decision_map),
        ("fig05-mmlu-active.svg", fig05_mmlu_active),
        ("fig06-routing-analysis.svg", fig06_routing_analysis),
    ]
    for name, fn in figures:
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
