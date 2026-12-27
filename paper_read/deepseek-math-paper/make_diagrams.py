#!/usr/bin/env python3
"""Generate the diagrams for the DeepSeekMath paper-reading article.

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#14532d")


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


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


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="{fill}" stroke="{color}" '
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
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10):
    return circle(x, y - 4, 2.6, color) + text(x + 9, y, value, size, BODY)


# ---------------------------------------------------------------- figures
def fig01_overview():
    w, h = 750, 440
    p = [header(
        w, h,
        "DeepSeekMath 的三段式",
        "代码基座 → 数学继续预训练 → 指令微调 → 在线强化学习",
    )]

    cards = [
        (36, "代码基座", "DeepSeek-Coder\nBase-v1.5 7B", GRAY, [
            "起点不是通用 LLM",
            "代码预训练先验",
            "7B 稠密模型",
        ]),
        (214, "继续预训练", "500B token", BLUE, [
            "56% 数学语料",
            "20% 代码 + 10% arXiv",
            "10% 自然语言 + 4% 代数代码",
            "→ DeepSeekMath-Base",
        ]),
        (392, "指令微调", "776K 样本", TEAL, [
            "CoT / PoT / TIR",
            "GSM8K / MATH / 中文 K-12",
            "500 步，lr 5e-5",
            "→ Instruct 7B",
        ]),
        (570, "强化学习", "GRPO", ORANGE, [
            "144K GSM8K/MATH 问题",
            "G = 64，KL = 0.04",
            "策略 lr 1e-6",
            "→ RL 7B",
        ]),
    ]

    for cx, name, big, color, rows in cards:
        p.append(rect(cx, 106, 144, 214, "#ffffff", GRID, 12))
        p.append(rect(cx, 106, 144, 4, color[0], None, 2))
        p.append(text(cx + 72, 134, name, 11, MUTED, 600, "middle"))
        for i, part in enumerate(big.split("\n")):
            p.append(text(cx + 72, 164 + i * 18, part, 12.5, color[3], 700, "middle"))
        p.append(line(cx + 14, 206, cx + 130, 206, GRID, 1))
        for i, row in enumerate(rows):
            p.append(bullet(cx + 16, 232 + i * 24, row, color[0], 9.2))

    for x in (180, 358, 536):
        p.append(line(x, 214, x + 30, 214, LINE, 2, marker="arrow"))

    p.append(rect(56, 350, 638, 46, BLUE[1], BLUE[2], 10))
    p.append(text(375, 370, "MATH Top1：不用工具、不投票", 9.5, MUTED, 600, "middle"))
    p.append(text(375, 389, "36.2  →  46.8  →  51.7   （SFT +10.6，RL +4.9）", 13, BLUE[3], 700, "middle"))

    p.append(footer("三段之间是继续预训练、指令微调、在线 RL；不是三个独立模型", 428))
    return "".join(p)


def fig02_pipeline():
    w, h = 750, 510
    p = [header(
        w, h,
        "120B 数学 token 是怎么挖出来的",
        "以 OpenWebMath 为种子，用 fastText 反复召回、人工回填、再召回",
    )]

    # loop arrows first, so boxes sit on top
    p.append(line(470, 128, 574, 190, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(600, 286, 470, 356, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(300, 364, 178, 292, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(154, 210, 270, 146, BLUE[0], 2, marker="arrow-blue"))

    boxes = [
        (250, 104, 250, 68, "① 种子语料", "OpenWebMath；500k 正例 / 500k 负例", BLUE),
        (500, 180, 210, 96, "② fastText 分类器", "dim 256，lr 0.1，n-gram 3；\n给 Common Crawl 网页打分", TEAL),
        (250, 350, 250, 82, "③ 从 CC 召回", "URL 去重 + 近去重；保留 top\n40B / 80B / 120B / 160B token 试验", ORANGE),
        (50, 180, 210, 96, "④ 领域回填", "域名内 >10% 网页被召回 → 判为\n数学站；人工标注 URL，补进种子", PURPLE),
    ]
    for x, y, bw, bh, title, sub, color in boxes:
        p.append(rect(x, y, bw, bh, "#ffffff", color[2], 10))
        p.append(rect(x, y, 5, bh, color[0], None, 2))
        p.append(text(x + 16, y + 24, title, 11.5, color[3], 700))
        for i, part in enumerate(sub.split("\n")):
            p.append(text(x + 16, y + 44 + i * 15, part, 8.8, BODY))

    p.append(rect(280, 214, 190, 88, BLUE[1], BLUE[2], 10))
    p.append(text(375, 238, "4 轮迭代", 13, BLUE[3], 700, "middle"))
    p.append(text(375, 257, "35.5M 网页 / 120B token", 9.5, BLUE[3], 600, "middle"))
    p.append(text(375, 275, "第 4 轮 98% 已在第 3 轮出现", 8.5, MUTED, 600, "middle"))
    p.append(text(375, 291, "→ 停止收集", 8.5, MUTED, 600, "middle"))

    p.append(rect(56, 450, 638, 34, GRAY[1], GRAY[2], 8))
    p.append(text(375, 472, "去污染：10-gram 精确匹配；短于 10-gram 但 ≥3-gram 的基准文本也精确匹配", 9.5, INK, 600, "middle"))

    p.append(footer("管线只依赖“种子语料 + 分类器 + 领域回填”，换一个领域（如代码）也能复用", 502))
    return "".join(p)


def fig03_corpus_bars():
    w, h = 750, 520
    p = [header(
        w, h,
        "语料对照：1.3B 模型，每个语料 150B token",
        "DeepSeekMath Corpus 在 8 个基准上领先；下面只画 GSM8K 与 MATH",
    )]

    rows = [
        ("No Math", 2.9, 3.0, GRAY),
        ("MathPile", 2.7, 3.3, ORANGE),
        ("OpenWebMath", 11.5, 8.9, TEAL),
        ("Proof-Pile-2", 14.3, 11.2, PURPLE),
        ("DeepSeekMath", 23.8, 13.6, BLUE),
    ]

    def panel(x0, y0, pw, ph, title, idx, vmax):
        out = []
        out.append(text(x0 + pw / 2, y0 - 16, title, 12, INK, 700, "middle"))
        # grid
        for v in range(0, vmax + 1, 5):
            x = x0 + v / vmax * pw
            out.append(line(x, y0, x, y0 + ph, GRID, 1))
            out.append(text(x, y0 + ph + 16, str(v), 8, MUTED, 400, "middle"))
        out.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
        out.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
        for i, (label, gsm, math, color) in enumerate(rows):
            value = (gsm, math)[idx]
            y = y0 + 12 + i * 36
            out.append(text(x0 - 8, y + 16, label, 9, BODY, 400, "end"))
            bw = value / vmax * pw
            out.append(rect(x0, y, max(bw, 2), 24, color[1], color[2], 4))
            out.append(rect(x0, y, max(bw, 2), 24, color[0], None, 4))
            out.append(text(x0 + bw + 6, y + 16, f"{value:.1f}", 9, color[3], 600))
        out.append(text(x0 + pw / 2, y0 + ph + 34, "准确率（%）", 9, MUTED, 600, "middle"))
        return out

    p.extend(panel(140, 120, 210, 250, "GSM8K", 0, 25))
    p.extend(panel(470, 120, 210, 250, "MATH", 1, 25))

    p.append(rect(70, 430, 610, 34, BLUE[1], BLUE[2], 8))
    p.append(text(375, 452, "中文 CMATH：DeepSeekMath 41.5%  vs  Proof-Pile-2 19.9%  vs  OpenWebMath 16.8%", 10, BLUE[3], 700, "middle"))
    p.append(footer("小语料被重复多轮，曲线很快平台化；这不是纯“质量”对照，而是“质量 + 规模 + 重复”的综合对照", 504))
    return "".join(p)


def fig04_grpo():
    w, h = 750, 560
    p = [header(
        w, h,
        "PPO 与 GRPO：把 value model 换成组内基线",
        "两者都保留 policy、reference、reward；GRPO 去掉的是 value model 与 GAE",
    )]

    # PPO panel
    p.append(rect(36, 96, 678, 190, "#ffffff", GRID, 12))
    p.append(text(52, 120, "PPO", 14, BLUE[3], 700))
    p.append(text(92, 120, "policy 与 value 都训练；reference 与 reward 冻结", 9.5, MUTED))

    p.append(rect(52, 150, 42, 34, GRAY[1], GRAY[2], 6))
    p.append(text(73, 172, "q", 12, INK, 700, "middle"))
    p.append(rect(112, 145, 96, 44, BLUE[1], BLUE[2], 8))
    p.append(text(160, 172, "Policy", 10.5, BLUE[3], 700, "middle"))
    p.append(rect(226, 150, 42, 34, GRAY[1], GRAY[2], 6))
    p.append(text(247, 172, "o", 12, INK, 700, "middle"))

    p.append(rect(292, 126, 104, 34, BLUE[1], BLUE[2], 7))
    p.append(text(344, 148, "Reward Model", 9.5, BLUE[3], 700, "middle"))
    p.append(rect(292, 172, 104, 34, GRAY[1], GRAY[2], 7))
    p.append(text(344, 194, "Reference", 9.5, GRAY[3], 700, "middle"))
    p.append(rect(292, 218, 104, 34, ORANGE[1], ORANGE[2], 7))
    p.append(text(344, 240, "Value Model", 9.5, ORANGE[3], 700, "middle"))

    p.append(rect(426, 146, 62, 34, GRAY[1], GRAY[2], 7))
    p.append(text(457, 168, "GAE", 10, INK, 700, "middle"))
    p.append(rect(510, 146, 42, 34, GRAY[1], GRAY[2], 7))
    p.append(text(531, 168, "A", 12, INK, 700, "middle"))

    p.append(line(94, 167, 110, 167, LINE, 1.8, marker="arrow"))
    p.append(line(208, 167, 224, 167, LINE, 1.8, marker="arrow"))
    p.append(line(268, 167, 290, 150, LINE, 1.8, marker="arrow"))
    p.append(line(396, 143, 424, 155, LINE, 1.8, marker="arrow"))
    p.append(line(396, 235, 424, 180, LINE, 1.8, marker="arrow"))
    p.append(line(344, 172, 344, 126, LINE, 1.4, dashed=True))
    p.append(text(350, 111, "KL", 8, MUTED, 600))
    p.append(line(488, 163, 508, 163, LINE, 1.8, marker="arrow"))

    # GRPO panel
    p.append(rect(36, 306, 678, 190, "#ffffff", GRID, 12))
    p.append(text(52, 330, "GRPO", 14, ORANGE[3], 700))
    p.append(text(100, 330, "只有 policy 训练；reference 冻结；reward 在迭代间继续训练；没有 value model", 9.5, MUTED))

    p.append(rect(52, 366, 42, 34, GRAY[1], GRAY[2], 6))
    p.append(text(73, 388, "q", 12, INK, 700, "middle"))
    p.append(rect(112, 361, 96, 44, ORANGE[1], ORANGE[2], 8))
    p.append(text(160, 388, "Policy", 10.5, ORANGE[3], 700, "middle"))

    # output stack
    p.append(rect(232, 350, 58, 92, GRAY[1], GRAY[2], 7))
    for i, name in enumerate(("o1", "o2", "…", "oG")):
        p.append(text(261, 371 + i * 20, name, 9.5, INK, 600, "middle"))

    p.append(rect(316, 344, 104, 34, ORANGE[1], ORANGE[2], 7))
    p.append(text(368, 366, "Reward Model", 9.5, ORANGE[3], 700, "middle"))
    p.append(rect(316, 406, 104, 34, GRAY[1], GRAY[2], 7))
    p.append(text(368, 428, "Reference", 9.5, GRAY[3], 700, "middle"))

    p.append(rect(446, 350, 82, 92, GRAY[1], GRAY[2], 7))
    for i, name in enumerate(("r1", "r2", "…", "rG")):
        p.append(text(487, 371 + i * 20, name, 9.5, INK, 600, "middle"))

    p.append(rect(552, 362, 140, 68, TEAL[1], TEAL[2], 10))
    p.append(text(622, 386, "Group Computation", 9.5, TEAL[3], 700, "middle"))
    p.append(text(622, 404, "mean / std", 9, BODY, 600, "middle"))
    p.append(text(622, 420, "Â1 … ÂG", 9, BODY, 600, "middle"))

    p.append(line(94, 383, 110, 383, LINE, 1.8, marker="arrow"))
    p.append(line(208, 383, 230, 383, LINE, 1.8, marker="arrow"))
    p.append(line(290, 383, 314, 365, LINE, 1.8, marker="arrow"))
    p.append(line(420, 362, 444, 380, LINE, 1.8, marker="arrow"))
    p.append(line(368, 406, 368, 380, LINE, 1.4, dashed=True))
    p.append(text(374, 395, "KL", 8, MUTED, 600))
    p.append(line(528, 396, 550, 396, LINE, 1.8, marker="arrow"))

    p.append(rect(70, 512, 610, 32, GRAY[1], GRAY[2], 8))
    p.append(text(375, 533, "Âi,t = (ri − mean(r)) / std(r)；结果监督下，同一组所有 token 共享这个优势", 9.5, INK, 600, "middle"))

    p.append(footer("主实验 G = 64；每个探索阶段策略只更新一次，因此 clip 基本不参与", 552))
    return "".join(p)


def fig05_rl_gains():
    w, h = 750, 530
    p = [header(
        w, h,
        "RL 之后：四个基准全部上涨",
        "训练数据只有 GSM8K / MATH 的 CoT 问题，MGSM-zh 与 CMATH 是域外",
    )]

    cot = [("GSM8K", 82.9, 88.2), ("MATH", 46.8, 51.7), ("MGSM-zh", 73.2, 79.6), ("CMATH", 84.6, 88.8)]
    tir = [("GSM8K", 83.7, 86.7), ("MATH", 57.4, 58.8), ("MGSM-zh", 72.0, 78.4), ("CMATH", 84.3, 87.6)]

    def panel(x0, y0, pw, ph, title, rows, color):
        out = []
        out.append(text(x0 + pw / 2, y0 - 22, title, 12, INK, 700, "middle"))
        lo, hi = 40, 95
        for v in range(40, 96, 10):
            x = x0 + (v - lo) / (hi - lo) * pw
            out.append(line(x, y0, x, y0 + ph, GRID, 1))
            out.append(text(x, y0 + ph + 16, str(v), 8, MUTED, 400, "middle"))
        out.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
        for i, (label, before, after) in enumerate(rows):
            y = y0 + 24 + i * 46
            out.append(text(x0 - 10, y + 4, label, 9.5, BODY, 600, "end"))
            xb = x0 + (before - lo) / (hi - lo) * pw
            xa = x0 + (after - lo) / (hi - lo) * pw
            out.append(line(xb, y, xa, y, color[2], 3))
            out.append(circle(xb, y, 5, "#ffffff", GRAY[0], 2))
            out.append(circle(xa, y, 6, color[0]))
            out.append(text(xa + 8, y - 7, f"{after:.1f}", 9, color[3], 700))
            out.append(text((xa + x0 + pw) / 2 + 8, y + 14, f"+{after - before:.1f}", 8.5, MUTED, 600, "middle"))
        out.append(text(x0 + pw / 2, y0 + ph + 34, "准确率（%）", 9, MUTED, 600, "middle"))
        return out

    p.extend(panel(125, 120, 220, 270, "Chain-of-Thought", cot, BLUE))
    p.extend(panel(465, 120, 220, 270, "Tool-Integrated", tir, ORANGE))

    p.append(circle(170, 432, 5, "#ffffff", GRAY[0], 2))
    p.append(text(182, 436, "Instruct", 9, BODY, 600))
    p.append(circle(270, 432, 6, BLUE[0]))
    p.append(text(282, 436, "RL", 9, BODY, 600))
    p.append(text(375, 436, "实线长度 = 提升幅度", 9, MUTED, 600, "middle"))

    p.append(rect(70, 454, 610, 32, BLUE[1], BLUE[2], 8))
    p.append(text(375, 475, "CoT：88.2 / 51.7 / 79.6 / 88.8     TIR：86.7 / 58.8 / 78.4 / 87.6", 10.5, BLUE[3], 700, "middle"))
    p.append(footer("CoT 的 MATH 提升 +4.9；TIR 的 MATH 只提升 +1.4，因为 RL 只用了 CoT 格式数据", 518))
    return "".join(p)


def fig06_unified():
    w, h = 750, 520
    p = [header(
        w, h,
        "统一范式：数据源 × 梯度系数",
        "所有方法都可以写成 E[GC · ∇log π]；差别在“数据从哪来”和“梯度给多大”",
    )]

    x0, x1 = 100, 700
    y0, y1 = 120, 390
    p.append(rect(x0, y0, x1 - x0, y1 - y0, "#ffffff", GRID, 8))
    p.append(line((x0 + x1) / 2, y0, (x0 + x1) / 2, y1, LINE, 1.2, dashed=True))
    p.append(line(x0, (y0 + y1) / 2, x1, (y0 + y1) / 2, LINE, 1.2, dashed=True))

    p.append(text((x0 + x1) / 4, y0 - 12, "离线采样", 11, MUTED, 700, "middle"))
    p.append(text((x0 + 3 * x1) / 4, y0 - 12, "在线采样", 11, MUTED, 700, "middle"))
    p.append(text(x0 - 14, (y0 + y1) / 4, "分级 / 带符号", 10, MUTED, 700, "middle"))
    p.append(text(x0 - 14, (y0 + 3 * y1) / 4, "均匀 / 0-1", 10, MUTED, 700, "middle"))

    def node(cx, cy, name, sub, color):
        out = [rect(cx - 62, cy - 28, 124, 56, color[1], color[2], 10)]
        out.append(text(cx, cy - 6, name, 12, color[3], 700, "middle"))
        out.append(text(cx, cy + 13, sub, 8.5, BODY, 400, "middle"))
        return out

    p.extend(node(205, 330, "SFT", "GC = 1", GRAY))
    p.extend(node(330, 330, "RFT", "GC = 0 / 1", TEAL))
    p.extend(node(250, 205, "DPO", "成对偏好，GC 由 σ 给出", PURPLE))
    p.extend(node(520, 330, "Online RFT", "GC = 0 / 1", ORANGE))
    p.extend(node(490, 195, "PPO", "GC = GAE 优势", BLUE))
    p.extend(node(625, 245, "GRPO", "GC = 组内归一化优势", RED))

    p.append(line(396, 330, 454, 330, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(425, 320, "改成在线采样", 8, MUTED, 600, "middle"))

    p.append(rect(70, 428, 610, 48, GRAY[1], GRAY[2], 8))
    p.append(text(375, 452, "1.3B 对照（Figure 5）：GRPO+PS > GRPO+OS > Online RFT > RFT", 10.5, INK, 700, "middle"))
    p.append(text(375, 470, "在线采样与带符号、分级梯度系数各自带来增益", 9, MUTED, 600, "middle"))

    p.append(footer("这不是等价性证明，而是一个把 SFT、RFT、DPO、PPO、GRPO 放到同一坐标系的描述框架", 506))
    return "".join(p)


def fig07_pass_maj():
    w, h = 750, 520
    p = [header(
        w, h,
        "RL 提升的是 Maj@K，不是 Pass@K",
        "GSM8K 与 MATH；温度 0.7；K 取 1、4、8、16、32、64",
    )]

    ks = [1, 4, 8, 16, 32, 64]
    pos = {1: 0, 4: 1.6, 8: 2.6, 16: 3.6, 32: 4.6, 64: 5.6}

    gsm = {
        "Maj-Instruct": [81.5, 85.8, 87.4, 89.3, 89.2, 89.3],
        "Maj-RL": [88.0, 89.4, 90.1, 90.5, 90.7, 90.9],
        "Pass-Instruct": [81.5, 92.6, 94.3, 96.1, 97.8, 99.0],
        "Pass-RL": [88.3, 92.8, 94.2, 95.6, 96.4, 97.2],
    }
    math = {
        "Maj-Instruct": [45.0, 51.0, 55.5, 58.3, 59.5, 60.0],
        "Maj-RL": [51.0, 55.0, 58.0, 59.8, 60.6, 61.0],
        "Pass-Instruct": [45.0, 63.5, 70.0, 75.0, 80.5, 87.5],
        "Pass-RL": [51.0, 63.8, 70.8, 75.2, 81.2, 86.0],
    }

    colors = {
        "Maj-Instruct": PURPLE,
        "Maj-RL": ORANGE,
        "Pass-Instruct": GREEN,
        "Pass-RL": BLUE,
    }

    def panel(x0, y0, pw, ph, title, data, lo, hi):
        out = []
        out.append(text(x0 + pw / 2, y0 - 20, title, 12, INK, 700, "middle"))
        for v in range(int(lo), int(hi) + 1, 5 if hi - lo < 20 else 10):
            y = y0 + ph - (v - lo) / (hi - lo) * ph
            out.append(line(x0, y, x0 + pw, y, GRID, 1))
            out.append(text(x0 - 8, y + 3, str(v), 8, MUTED, 400, "end"))
        out.append(line(x0, y0, x0, y0 + ph, LINE, 1.2))
        out.append(line(x0, y0 + ph, x0 + pw, y0 + ph, LINE, 1.2))
        for label, values in data.items():
            color = colors[label]
            pts = []
            for k, v in zip(ks, values):
                x = x0 + pos[k] / 5.6 * pw
                y = y0 + ph - (v - lo) / (hi - lo) * ph
                pts.append(f"{x:.1f},{y:.1f}")
            out.append(polyline(" ".join(pts), color[0], 2.6))
            for k, v in zip(ks, values):
                x = x0 + pos[k] / 5.6 * pw
                y = y0 + ph - (v - lo) / (hi - lo) * ph
                out.append(circle(x, y, 2.8, color[0]))
        for k in ks:
            x = x0 + pos[k] / 5.6 * pw
            out.append(text(x, y0 + ph + 16, str(k), 8.5, MUTED, 600, "middle"))
        out.append(text(x0 + pw / 2, y0 + ph + 34, "K：候选数", 9, MUTED, 600, "middle"))
        return out

    p.extend(panel(95, 110, 250, 270, "GSM8K", gsm, 80, 100))
    p.extend(panel(455, 110, 250, 270, "MATH", math, 40, 90))

    # legend
    lx, ly = 110, 432
    for i, label in enumerate(("Maj-Instruct", "Maj-RL", "Pass-Instruct", "Pass-RL")):
        color = colors[label]
        x = lx + (i % 2) * 285
        y = ly + (i // 2) * 22
        p.append(line(x, y, x + 22, y, color[0], 2.6))
        p.append(circle(x + 11, y, 2.8, color[0]))
        p.append(text(x + 30, y + 4, label, 9, BODY, 600))

    p.append(rect(70, 468, 610, 24, GRAY[1], GRAY[2], 7))
    p.append(text(375, 485, "曲线按 Figure 7 读取的近似值；高 K 时 RL 的 Pass@K 与 Instruct 基本重合，GSM8K 甚至略低", 8.8, INK, 600, "middle"))

    p.append(footer("RL 让输出分布更“稳”，提高多数投票命中率；但没有抬高覆盖率上限", 512))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview.svg": fig01_overview,
        "fig02-data-pipeline.svg": fig02_pipeline,
        "fig03-corpus-bars.svg": fig03_corpus_bars,
        "fig04-grpo.svg": fig04_grpo,
        "fig05-rl-gains.svg": fig05_rl_gains,
        "fig06-unified.svg": fig06_unified,
        "fig07-pass-maj.svg": fig07_pass_maj,
    }
    for name, fn in figures.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
