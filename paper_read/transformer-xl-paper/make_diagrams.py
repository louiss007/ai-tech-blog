#!/usr/bin/env python3
"""Generate the five diagrams for the Transformer-XL paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01_fixed_context():
    w, h = 750, 440
    p = [header(w, h, "定长上下文的两笔账", "段内训练、段间断开；切分不尊重句子边界，评估逐 token 重算")]

    seg_x = [50, 274, 498]
    labels = ["Segment 1", "Segment 2", "Segment 3"]
    idx = 0
    for sx, label in zip(seg_x, labels):
        p.append(rect(sx, 94, 204, 52, GRAY[1], GRAY[2], 10))
        p.append(text(sx + 102, 166, label, 11, BODY, 600, "middle"))
        for k in range(4):
            tx = sx + 10 + k * 50
            p.append(rect(tx, 106, 38, 28, BLUE[1], BLUE[2], 6))
            p.append(text(tx + 19, 125, f"x{idx + 1}", 10, BLUE[3], 600, "middle"))
            idx += 1
        p.append(line(sx + 52, 142, sx + 158, 142, BLUE[0], 1.4, marker="arrow-blue"))

    for cx in (264, 488):
        p.append(line(cx, 88, cx, 176, RED[0], 1.6, dashed=True))
        p.append(circle(cx, 132, 11, RED[1], RED[2]))
        p.append(text(cx, 136, "×", 12, RED[3], 700, "middle"))
        p.append(text(cx, 188, "段间断开", 9.5, RED[3], 600, "middle"))

    # card 1
    p.append(rect(50, 206, 310, 108, "#f8fafc", GRAY[2], 10))
    p.append(text(66, 232, "问题 1 · 依赖上限", 13, INK, 700))
    p.append(text(66, 258, "最大依赖长度 ≤ 段长 L", 11.5, BODY, 600))
    p.append(text(66, 280, "字符级 L 通常只有几百个字符", 10, MUTED, 400))
    p.append(rect(66, 294, 278, 8, GRID, None, 4))
    p.append(rect(66, 294, 110, 8, ORANGE[0], None, 4))
    p.append(text(182, 301, "看得到的范围", 8.5, ORANGE[3], 600))

    # card 2
    p.append(rect(390, 206, 310, 108, "#f8fafc", GRAY[2], 10))
    p.append(text(406, 232, "问题 2 · 上下文碎片化", 13, INK, 700))
    p.append(text(406, 258, "切点落在句子中间", 11.5, BODY, 600))
    p.append(text(406, 280, "段首几个 token 缺少左侧上下文", 10, MUTED, 400))
    p.append(rect(406, 292, 130, 18, BLUE[1], BLUE[2], 4))
    p.append(text(471, 305, "句子前半", 8.5, BLUE[3], 600, "middle"))
    p.append(rect(538, 292, 146, 18, RED[1], RED[2], 4))
    p.append(text(611, 305, "后半：段首缺上下文", 8.5, RED[3], 600, "middle"))

    # evaluation card
    p.append(rect(50, 330, 650, 56, ORANGE[1], ORANGE[2], 10))
    p.append(text(66, 354, "评估：窗口每次只右移 1 个 token，却要把整段重新算一遍", 12, ORANGE[3], 700))
    p.append(text(66, 374, "→ 生成长文本时，每一步都在重复计算几乎相同的内容", 10.5, BODY, 400))

    p.append(footer("段级训练让依赖被 L 截断；固定切分又让段首缺少上下文", 428))
    return "".join(p)


def fig02_recurrence():
    w, h = 750, 570
    p = [header(w, h, "段级递归：把上一段的 hidden state 当记忆", "缓存上一段、拼接当前段，让 K/V 看到扩展上下文；缓存部分不做梯度")]

    # left panel
    p.append(rect(45, 90, 310, 196, "#f8fafc", GRAY[2], 10))
    p.append(text(200, 116, "Segment τ（已算完，缓存）", 12, BLUE[3], 700, "middle"))
    for k in range(4):
        x = 62 + k * 60
        p.append(rect(x, 132, 52, 24, BLUE[1], BLUE[2], 12))
        p.append(text(x + 26, 148, f"xτ{k + 1}", 9, BLUE[3], 600, "middle"))
    p.append(rect(105, 176, 190, 40, BLUE[1], BLUE[2], 8))
    p.append(text(200, 201, "h_τ^{n-1} ∈ R^{L×d}", 11, BLUE[3], 600, "middle"))
    p.append(line(200, 156, 200, 176, LINE, 1.6, marker="arrow"))
    p.append(rect(105, 236, 190, 38, ORANGE[1], ORANGE[2], 8))
    p.append(text(200, 253, "SG(·) + cache", 11, ORANGE[3], 600, "middle"))
    p.append(text(200, 268, "停止梯度，只做前向", 8.5, MUTED, 400, "middle"))
    p.append(line(200, 216, 200, 236, LINE, 1.6, marker="arrow"))

    # right panel
    p.append(rect(395, 90, 310, 152, "#f8fafc", GRAY[2], 10))
    p.append(text(550, 116, "Segment τ+1（当前段）", 12, TEAL[3], 700, "middle"))
    for k in range(4):
        x = 414 + k * 60
        p.append(rect(x, 132, 52, 24, TEAL[1], TEAL[2], 12))
        p.append(text(x + 26, 148, f"xτ+1,{k + 1}", 8.5, TEAL[3], 600, "middle"))
    p.append(rect(455, 176, 190, 40, TEAL[1], TEAL[2], 8))
    p.append(text(550, 201, "h_{τ+1}^{n-1} ∈ R^{L×d}", 10.5, TEAL[3], 600, "middle"))
    p.append(line(550, 156, 550, 176, LINE, 1.6, marker="arrow"))

    # concat
    p.append(rect(390, 300, 320, 46, "#f8fafc", PURPLE[2], 8))
    p.append(text(550, 321, "h~ = [ SG(h_τ^{n-1}) ◦ h_{τ+1}^{n-1} ]", 11.5, PURPLE[3], 700, "middle"))
    p.append(text(550, 337, "沿长度维度拼接", 8.5, MUTED, 400, "middle"))
    p.append(polyline("200,274 200,290 372,290 372,323 390,323", LINE, 1.6, marker="arrow"))
    p.append(polyline("550,216 550,300", LINE, 1.6, marker="arrow"))

    # qkv -> attention -> output
    p.append(rect(410, 372, 280, 42, BLUE[1], BLUE[2], 8))
    p.append(text(550, 392, "Q, K, V ← h~", 11, BLUE[3], 700, "middle"))
    p.append(text(550, 407, "K/V 覆盖 memory + 当前段", 8.5, MUTED, 400, "middle"))
    p.append(line(550, 346, 550, 372, LINE, 1.6, marker="arrow"))

    p.append(rect(410, 438, 280, 42, TEAL[1], TEAL[2], 8))
    p.append(text(550, 458, "Masked Self-Attention + FFN", 11, TEAL[3], 700, "middle"))
    p.append(text(550, 473, "当前段 query 只看向左的扩展上下文", 8.5, MUTED, 400, "middle"))
    p.append(line(550, 414, 550, 438, LINE, 1.6, marker="arrow"))

    p.append(rect(430, 504, 240, 38, PURPLE[1], PURPLE[2], 8))
    p.append(text(550, 528, "h_{τ+1}^n ∈ R^{L×d}", 11.5, PURPLE[3], 700, "middle"))
    p.append(line(550, 480, 550, 504, LINE, 1.6, marker="arrow"))

    # detail card
    p.append(rect(45, 300, 310, 178, ORANGE[1], ORANGE[2], 10))
    p.append(text(61, 326, "四个关键点", 12, ORANGE[3], 700))
    details = [
        "递归依赖下沉一层：h_{τ+1}^n ← h_τ^{n-1}",
        "最大依赖随层数与段数线性增长：O(N×L)",
        "memory：训练 M=L，评估可加大到数倍",
        "梯度只在当前段内反传，类似 truncated BPTT",
    ]
    for i, item in enumerate(details):
        y = 352 + i * 29
        p.append(circle(63, y - 4, 3, ORANGE[0]))
        p.append(text(74, y, item, 9, BODY, 400))

    p.append(footer("缓存的是整段 hidden state，不是最后一个状态；这是它和 RNN 递推的关键差别", 562))
    return "".join(p)


def fig03_relative_position():
    w, h = 750, 570
    p = [header(w, h, "相对位置：让被复用的状态仍然知道隔多远", "绝对位置在段间重复；相对位置只编码 i-j，再重参数化四项注意力分数")]

    # left: absolute failure
    p.append(rect(40, 90, 310, 320, "#f8fafc", GRAY[2], 10))
    p.append(text(195, 116, "绝对位置：段间重复", 13, RED[3], 700, "middle"))

    for row, (yy, seg) in enumerate(((126, "Segment τ"), (256, "Segment τ+1"))):
        p.append(rect(55, yy, 280, 96, "#ffffff", GRAY[2], 8))
        p.append(text(195, yy + 20, seg, 10, BODY, 600, "middle"))
        for k in range(4):
            x = 66 + k * 66
            p.append(rect(x, yy + 30, 50, 22, BLUE[1], BLUE[2], 11))
            p.append(text(x + 25, yy + 45, f"x{k + 1}", 8.5, BLUE[3], 600, "middle"))
            p.append(text(x + 25, yy + 72, f"U{k + 1}", 9, MUTED, 500, "middle"))
        p.append(rect(132, yy + 58, 50, 18, RED[1], RED[2], 4))

    p.append(line(157, 202, 157, 256, RED[0], 1.8, dashed=True, marker="arrow-red"))
    p.append(text(180, 243, "同一个 U_2", 10, RED[3], 700))
    p.append(text(195, 378, "x_τ,2 与 x_τ+1,2 位置编码相同", 10.5, BODY, 600, "middle"))
    p.append(text(195, 398, "模型无法区分 → 时间混淆", 10.5, RED[3], 700, "middle"))

    # right: reparameterization
    p.append(rect(390, 90, 320, 320, "#f8fafc", GRAY[2], 10))
    p.append(text(550, 116, "相对位置：只编码 i-j", 13, TEAL[3], 700, "middle"))

    p.append(rect(404, 128, 292, 92, "#ffffff", GRAY[2], 8))
    p.append(text(418, 150, "A_abs 的四项", 10, INK, 700))
    terms = ["(a) 内容 × 内容", "(b) 内容 × 位置", "(c) 位置 × 内容", "(d) 位置 × 位置"]
    for i, term in enumerate(terms):
        p.append(text(418 + (i % 2) * 142, 172 + (i // 2) * 22, term, 9, BODY, 400))

    p.append(line(550, 220, 550, 238, LINE, 1.6, marker="arrow"))
    p.append(rect(404, 240, 292, 138, "#ffffff", GRAY[2], 8))
    p.append(text(418, 262, "三处重参数化", 10, INK, 700))
    reps = [
        "U_j → R_{i-j}          (b)(d)",
        "U_i^T W_q → u / v      (c)(d)",
        "W_k → W_{k,E}, W_{k,R}",
        "R 用正弦，无可学习参数",
    ]
    for i, item in enumerate(reps):
        p.append(text(418, 286 + i * 22, item, 9, BODY, 400))

    # formula card
    p.append(rect(40, 425, 670, 90, TEAL[1], TEAL[2], 10))
    p.append(text(56, 449, "重参数化后的注意力分数", 10, TEAL[3], 700))
    p.append(text(56, 473, "A_rel(i,j) = E_i^T W_q^T W_{k,E} E_j + E_i^T W_q^T W_{k,R} R_{i-j}", 10.5, BODY, 600))
    p.append(text(56, 493, "           + u^T W_{k,E} E_j + v^T W_{k,R} R_{i-j}", 10.5, BODY, 600))
    p.append(text(56, 509, "(a) 内容寻址 · (b) 内容相关位置偏置 · (c) 全局内容偏置 · (d) 全局位置偏置", 8.5, MUTED, 400))

    p.append(footer("绝对位置在段间重复；相对距离 i-j 不随段号变化，状态复用才可行", 558))
    return "".join(p)


RESULTS = [
    ("WikiText-103 (PPL)", 10.7, "20.5 → 18.3"),
    ("One Billion Word (PPL)", 8.0, "23.7 → 21.8"),
    ("enwik8 (bpc, 12L)", 4.5, "1.11 → 1.06"),
    ("text8 (bpc)", 4.4, "1.13 → 1.08"),
    ("Penn Treebank (PPL)", 1.4, "55.3 → 54.52"),
]


def fig04_main_results():
    w, h = 750, 440
    p = [header(w, h, "五个数据集：相对此前最好全部下降", "条形长度 = 相对下降幅度；括号内是原始指标，PPL / bpc 都是越低越好")]

    x0, x1 = 210, 620
    vmax = 12
    y_start, row_h = 118, 50

    def xx(v):
        return x0 + (v / vmax) * (x1 - x0)

    for t in (0, 3, 6, 9, 12):
        x = xx(t)
        p.append(line(x, y_start - 10, x, y_start + len(RESULTS) * row_h - 8, GRID, 1))
        p.append(text(x, y_start + (len(RESULTS) - 1) * row_h + 32, f"-{t}%" if t else "0", 9, MUTED, 400, "middle"))

    for i, (label, pct, raw) in enumerate(RESULTS):
        y = y_start + i * row_h
        p.append(text(x0 - 12, y + 4, label, 10.5, BODY, 600, "end"))
        p.append(rect(x0, y - 9, xx(pct) - x0, 18, TEAL[1], TEAL[2], 5))
        p.append(text(xx(pct) + 6, y + 4, f"-{pct:.1f}%", 9.5, TEAL[3], 700))
        p.append(text(xx(pct) + 52, y + 4, raw, 9, MUTED, 400))
    p.append(line(x0, y_start - 10, x0, y_start + len(RESULTS) * row_h - 8, INK, 1.4))

    p.append(rect(210, 368, 410, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(415, 389, "enwik8 24L 另做到 0.99；PTB 仅限“无两步微调”", 9.5, ORANGE[3], 600, "middle"))

    p.append(footer("WikiText-103 -10.7%；1BW -8.0%；enwik8 / text8 约 -4.5%；PTB -1.4%", 428))
    return "".join(p)


def fig05_evidence():
    w, h = 750, 520
    p = [header(w, h, "消融与有效上下文：两件事都不能少", "左：128M 模型消融；右：RECL（r=0.1）——递归与相对位置同时使用才最好")]

    # left: ablation bars
    p.append(rect(35, 90, 330, 330, "#f8fafc", GRAY[2], 10))
    p.append(text(200, 116, "WikiText-103 PPL（128M）", 12, INK, 700, "middle"))
    x0, y0, pw, ph = 70, 150, 270, 220
    ymin, ymax = 25, 32

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in (25, 27, 29, 31):
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 9, MUTED, 400, "end"))

    bars = [
        ("递归+本文", 26.77, TEAL),
        ("递归+Shaw", 27.94, BLUE),
        ("无递归+绝对", 30.97, ORANGE),
        ("无递归+Al-Rfou", 31.16, GRAY),
    ]
    centers = [105, 175, 245, 315]
    for (label, value, color), cx in zip(bars, centers):
        top = yy(value)
        p.append(rect(cx - 24, top, 48, y0 + ph - top, color[1], color[2], 5))
        p.append(text(cx, top - 7, f"{value:.2f}", 9, color[3], 700, "middle"))
        p.append(text(cx, y0 + ph + 18, label, 8, BODY, 600, "middle"))

    p.append(line(x0, yy(26.77), x0 + pw, yy(26.77), TEAL[0], 1.2, dashed=True))
    p.append(text(x0 + pw - 2, yy(26.77) - 6, "26.77", 8.5, TEAL[3], 600, "end"))

    # right: RECL bars
    p.append(rect(385, 90, 330, 330, "#f8fafc", GRAY[2], 10))
    p.append(text(550, 116, "RECL（r = 0.1，词）", 12, INK, 700, "middle"))
    rx0, rx1 = 495, 690
    ry = 145
    recl = [
        ("XL 151M", 900, TEAL),
        ("XL 128M", 700, TEAL),
        ("QRNN", 500, BLUE),
        ("LSTM", 400, BLUE),
        ("Transformer", 128, GRAY),
    ]
    for i, (label, value, color) in enumerate(recl):
        y = ry + i * 42
        p.append(text(rx0 - 8, y + 4, label, 9, BODY, 600, "end"))
        p.append(rect(rx0, y - 9, (value / 900) * (rx1 - rx0), 18, color[1], color[2], 5))
        p.append(text(rx0 + (value / 900) * (rx1 - rx0) + 5, y + 4, str(value), 8.5, color[3], 700))
    p.append(text(550, 368, "900 / 500 ≈ 1.80；700 / 128 ≈ 5.47", 8.5, MUTED, 400, "middle"))

    p.append(rect(35, 438, 680, 36, ORANGE[1], ORANGE[2], 8))
    p.append(text(375, 461, "1BW：有递归 25.2 / 无递归 27.1；评估最高 1,874× 加速", 9.5, ORANGE[3], 600, "middle"))

    p.append(footer("递归缓解碎片化，相对位置让评估上下文可拉长；去掉任一项都会退", 508))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-fixed-context": fig01_fixed_context,
        "fig02-recurrence": fig02_recurrence,
        "fig03-relative-position": fig03_relative_position,
        "fig04-main-results": fig04_main_results,
        "fig05-evidence": fig05_evidence,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
