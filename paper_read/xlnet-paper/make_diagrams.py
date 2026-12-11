#!/usr/bin/env python3
"""Generate the six diagrams for the XLNet paper-reading article.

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


def footer(note, y, width=750):
    return f"""    {text(width / 2, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=9.5):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def dot(x, y, color, r=4):
    return circle(x, y, r, color)


# ---------------------------------------------------------------- figures
def fig01_objectives():
    """Comparison matrix: AR / AE / XLNet."""
    w, h = 750, 430
    p = [header(w, h, "三种预训练目标的对照",
                "AR 只向一侧，AE 靠遮词重建，XLNet 在分解顺序上取期望")]

    # header cells
    cols = [
        (146, 186, "AR：GPT", "自回归，链式法则", ORANGE),
        (340, 186, "AE：BERT", "去噪自编码", PURPLE),
        (534, 186, "XLNet", "广义自回归", BLUE),
    ]
    for x, cw, name, tag, color in cols:
        p.append(rect(x, 92, cw, 40, color[1], color[2], 8))
        p.append(text(x + cw / 2, 110, name, 11.5, color[3], 700, "middle"))
        p.append(text(x + cw / 2, 125, tag, 8, MUTED, 400, "middle"))

    good = TEAL
    bad = RED
    neu = GRAY
    rows = [
        ("上下文方向", [("只看左侧", bad), ("左右双向", good),
                        ("左右双向", good)]),
        ("分解方式", [("链式法则", neu), ("各 mask 独立", neu),
                      ("随机分解顺序", neu)]),
        ("独立性假设", [("无", good), ("有（≈ 号）", bad), ("无", good)]),
        ("输入噪声", [("无", good), ("[MASK] / 随机词", bad), ("无", good)]),
        ("预训练-微调", [("一致", good), ("不一致", bad), ("一致", good)]),
        ("联合概率", [("严格乘积", good), ("近似", bad), ("严格乘积", good)]),
    ]
    for i, (label, cells) in enumerate(rows):
        top = 138 + i * 42
        p.append(text(138, top + 21, label, 9.5, BODY, 600, "end"))
        for j, (value, color) in enumerate(cells):
            x = 146 + j * 194
            p.append(rect(x, top, 186, 32, color[1], color[2], 6))
            p.append(text(x + 93, top + 20, value, 9, color[3], 600, "middle"))

    p.append(footer("XLNet 保留 AR 的严格分解，又拿到双向上下文；代价是采样近似与实现复杂度", 422))
    return "".join(p)


def fig02_permutation():
    """Permutation LM: orders and attention mask."""
    w, h = 750, 460
    p = [header(w, h, "排列语言模型：换的是分解顺序，不是句子顺序",
                "同一个输入序列，采样不同顺序 z；所有顺序共享同一套参数")]

    # original sequence
    p.append(text(30, 112, "原始序列", 10, INK, 700))
    p.append(text(30, 128, "位置编码不变", 8.5, MUTED, 400))
    for i, tok in enumerate(["x1", "x2", "x3", "x4"]):
        x = 170 + i * 60
        p.append(pill(x, 96, 46, 26, tok, BLUE, 9))
        p.append(text(x + 23, 136, str(i + 1), 8, MUTED, 400, "middle"))

    # sampled orders
    p.append(text(30, 166, "采样 4 个分解顺序", 10, INK, 700))
    orders = [
        (["x3", "x2", "x4", "x1"], "x1"),
        (["x2", "x3", "x1", "x4"], "x4"),
        (["x4", "x1", "x2", "x3"], "x3"),
        (["x1", "x4", "x3", "x2"], "x2"),
    ]
    for r, (order, target) in enumerate(orders):
        cy = 185 + r * 32
        p.append(text(34, cy + 17, f"z{r + 1}", 8.5, MUTED, 600))
        for i, tok in enumerate(order):
            x = 70 + i * 54
            is_target = tok == target and i == 3
            color = BLUE if is_target else GRAY
            weight = 700 if is_target else 600
            p.append(rect(x, cy, 46, 26, color[1], color[2], 13))
            p.append(text(x + 23, cy + 17, tok, 9, color[3], weight, "middle"))
            if i < 3:
                p.append(line(x + 47, cy + 13, x + 53, cy + 13,
                              LINE, 1.2, marker="arrow"))
        p.append(text(298, cy + 17, f"预测 {target}", 8.5, BLUE[3], 600))

    # attention mask for order [3,2,4,1]
    mx, my, cell = 500, 178, 34
    p.append(text(mx + 68, 160, "顺序 [3,2,4,1] 的 query 掩码", 9.5, INK, 700, "middle"))
    order_idx = [3, 2, 4, 1]
    rank = {tok: i for i, tok in enumerate(order_idx)}
    for i in range(4):
        p.append(text(mx - 6, my + i * cell + 21, f"x{i + 1}",
                      8, MUTED, 600, "end"))
        p.append(text(mx + i * cell + 17, my - 6, f"x{i + 1}",
                      8, MUTED, 600, "middle"))
        for j in range(4):
            visible = rank[j + 1] < rank[i + 1]
            fill = BLUE[1] if visible else "#ffffff"
            stroke = BLUE[2] if visible else GRID
            p.append(rect(mx + j * cell, my + i * cell, cell, cell,
                          fill, stroke, 3))
            if visible:
                p.append(dot(mx + j * cell + 17, my + i * cell + 17, BLUE[0], 3))
    p.append(text(mx + 68, my + 4 * cell + 18,
                  "行 = query，列 = key；蓝点 = 可见（不含自己）", 8, MUTED, 400, "middle"))

    # formula
    p.append(mono(30, 382, "max E_{z~Z_T} Σ_t log pθ(x_zt | x_z<t)",
                  10, BLUE[3], 600))
    p.append(text(30, 408, "T! 个顺序不必穷举：每步采样一个，参数在所有顺序间共享",
                  8.5, MUTED, 400))

    p.append(footer("每个 token 都会在某个顺序里成为目标，因此都能从两侧收到梯度", 450))
    return "".join(p)


def fig03_two_stream():
    """Two-stream self-attention."""
    w, h = 750, 580
    p = [header(w, h, "双流自注意力：content 看自己，query 不看自己",
                "以位置 3 为例；两套表示共享参数，query stream 只在预训练时使用")]

    # content stream
    p.append(text(24, 106, "content stream", 12, BLUE[3], 700))
    p.append(text(150, 106, "标准自注意力，KV 含当前位置", 8.5, MUTED, 400))
    for i in range(4):
        x = 90 + i * 80
        p.append(circle(x, 165, 17, BLUE[1], BLUE[2], 2))
        p.append(text(x, 170, f"h{i + 1}", 9, BLUE[3], 700, "middle"))
    p.append(text(24, 212, "初始：h_t^(0) = e(x_t)", 8.5, MUTED, 400))
    p.append(rect(285, 240, 90, 36, BLUE[1], BLUE[2], 8))
    p.append(text(330, 263, "h3^(m)", 10.5, BLUE[3], 700, "middle"))
    for i in range(3):
        x = 90 + i * 80
        p.append(line(x, 182, 330, 240, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(text(24, 305, "h3 的内容被编码，可以留给后面的 token 用",
                  8.5, BODY, 400))

    # query stream
    p.append(text(24, 336, "query stream", 12, ORANGE[3], 700))
    p.append(text(150, 336, "以 content 为 key；g3 只 attend h1、h2", 8.5, MUTED, 400))
    for i in range(4):
        x = 90 + i * 80
        p.append(circle(x, 392, 17, GRAY[1], GRAY[2], 2))
        p.append(text(x, 397, f"h{i + 1}", 9, GRAY[3], 700, "middle"))
    p.append(text(24, 440, "初始：g_t^(0) = w（所有位置共用的可学习向量）",
                  8.5, MUTED, 400))
    p.append(rect(285, 455, 90, 36, ORANGE[1], ORANGE[2], 8))
    p.append(text(330, 478, "g3^(m)", 10.5, ORANGE[3], 700, "middle"))
    for i in range(2):
        x = 90 + i * 80
        p.append(line(x, 409, 330, 455, ORANGE[0], 1.4, marker="arrow-orange"))
    p.append(line(330, 409, 330, 446, RED[0], 1.6, dashed=True))
    p.append(line(323, 442, 337, 456, RED[0], 1.6))
    p.append(line(337, 442, 323, 456, RED[0], 1.6))
    p.append(text(344, 442, "不看 h3", 8.5, RED[3], 600))
    p.append(text(24, 518, "g3 只看见 h1、h2，目标位置的内容不会泄漏",
                  8.5, BODY, 400))

    # right cards
    p.append(rect(450, 100, 280, 100, "#f8fafc", GRAY[2], 10))
    p.append(text(466, 124, "初始化（第 0 层）", 10.5, INK, 700))
    p.append(mono(466, 148, "h_t^(0) = e(x_t)", 9, BODY))
    p.append(text(612, 148, "# 词嵌入", 8, MUTED))
    p.append(mono(466, 170, "g_t^(0) = w", 9, BODY))
    p.append(text(566, 170, "# 可学习向量", 8, MUTED))

    p.append(rect(450, 215, 280, 165, BLUE[1], BLUE[2], 10))
    p.append(text(466, 239, "第 m 层更新", 10.5, BLUE[3], 700))
    p.append(mono(466, 263, "g_zt ← Attention(", 9, BLUE[3], 600))
    p.append(mono(478, 280, "Q=g_zt, KV=h_z<t)", 9, BLUE[3], 600))
    p.append(mono(466, 306, "h_zt ← Attention(", 9, BLUE[3], 600))
    p.append(mono(478, 323, "Q=h_zt, KV=h_z≤t)", 9, BLUE[3], 600))
    p.append(text(466, 352, "差别只在 KV 是否包含 z_t", 8.5, MUTED, 400))

    p.append(rect(450, 395, 280, 100, ORANGE[1], ORANGE[2], 10))
    p.append(text(466, 419, "微调时", 10.5, ORANGE[3], 700))
    p.append(text(466, 443, "丢弃 query stream", 9, BODY, 600))
    p.append(text(466, 462, "只用 content stream", 9, BODY, 600))
    p.append(text(466, 482, "微调 = 双向编码器", 8.5, MUTED, 400))

    p.append(footer("两套表示共享同一组 Transformer 参数，不是两个模型", 556))
    return "".join(p)


def fig04_partial_prediction():
    """Partial prediction and the denser dependency signal."""
    w, h = 750, 430
    p = [header(w, h, "部分预测：只算排列末尾的一段，目标之间不再独立",
                "左：切点 c 之后才是预测目标；右：同样的目标，XLNet 多保留一个依赖")]

    # left: sequence with cut
    p.append(text(30, 106, "在排列 z 上切一刀", 10, INK, 700))
    for i in range(6):
        x = 30 + i * 48
        color = GRAY if i < 3 else BLUE
        p.append(rect(x, 128, 42, 26, color[1], color[2], 13))
        p.append(text(x + 21, 145, f"z{i + 1}", 8.5, color[3], 600, "middle"))
    p.append(line(168, 118, 168, 160, RED[0], 1.6, dashed=True))
    p.append(text(168, 112, "切点 c", 8.5, RED[3], 600, "middle"))

    # span bracket
    p.append(polyline("174,166 174,160 312,160 312,166", BLUE[0], 1.6))
    p.append(text(243, 184, "连续 span（L=3）", 8, BLUE[3], 600, "middle"))

    p.append(text(30, 206, "z≤c：条件，不算 loss", 8.5, GRAY[3], 600))
    p.append(text(180, 206, "z>c：目标，算 loss", 8.5, BLUE[3], 600))

    p.append(text(30, 236, "K = 6 → 约 1/6 的 token 参与预测", 9, BODY, 600))
    p.append(text(30, 256, "和 BERT 的 15% 在同一量级", 8.5, MUTED, 400))

    p.append(text(30, 286, "先采长度 L∈[1,5]，再在 K·L 个 token 里选连续 L 个",
                  8.5, BODY, 400))
    p.append(text(30, 306, "比逐个随机选更接近下游的 span 抽取", 8.5, MUTED, 400))
    p.append(text(30, 336, "未选中的 query 表示不计算，省算力与显存",
                  8.5, BODY, 400))

    # right: BERT vs XLNet
    p.append(text(390, 106, "[New, York, is, a, city]", 9.5, INK, 700))

    p.append(rect(390, 118, 340, 96, ORANGE[1], ORANGE[2], 8))
    p.append(text(404, 140, "BERT：两个条件都只看上下文", 9, ORANGE[3], 700))
    p.append(mono(404, 162, "J = log p(New | is a city)", 9, BODY))
    p.append(mono(404, 182, "  + log p(York | is a city)", 9, BODY))
    p.append(text(404, 204, "New 和 York 之间的依赖被丢掉", 8, MUTED, 400))

    p.append(rect(390, 226, 340, 116, BLUE[1], BLUE[2], 8))
    p.append(text(404, 248, "XLNet：顺序 [is, a, city, New, York]", 9, BLUE[3], 700))
    p.append(mono(404, 270, "J = log p(New | is a city)", 9, BODY))
    p.append(mono(404, 290, "  + log p(York | ", 9, BODY))
    p.append(mono(494, 290, "New", 9, BLUE[0], 700))
    p.append(mono(510, 290, ", is a city)", 9, BODY))
    p.append(text(404, 312, "预测 York 时，条件里多了 New", 8, MUTED, 400))
    p.append(text(404, 330, "同样的目标集合，多一个依赖对", 8, BLUE[3], 600))

    p.append(text(30, 388, "部分预测两边都做；差别在于目标之间是否独立",
                  9, INK, 600))
    p.append(footer("依赖对覆盖更密，是 XLNet 在相同目标数下拿到更多训练信号的来源", 420))
    return "".join(p)


def fig05_transformer_xl():
    """Transformer-XL integration: memory and relative encoding."""
    w, h = 750, 500
    p = [header(w, h, "接上 Transformer-XL：memory 拼进 KV，位置只认原始序列",
                "上一段的 content 表示缓存为 memory；相对位置让 memory 可复用")]

    # previous segment
    p.append(text(24, 118, "段 τ−1", 9.5, INK, 700))
    for i in range(4):
        x = 90 + i * 50
        p.append(pill(x, 132, 40, 24, f"x{i + 1}", GRAY, 8.5))
    p.append(rect(90, 190, 190, 32, GRAY[1], GRAY[2], 7))
    p.append(text(185, 211, "memory h̃^(m-1)（content）", 9, BODY, 600, "middle"))
    for i in range(4):
        x = 110 + i * 50
        p.append(line(x, 156, x, 190, LINE, 1.3, marker="arrow"))

    # current segment
    p.append(text(24, 258, "段 τ", 9.5, INK, 700))
    for i in range(4):
        x = 90 + i * 50
        p.append(pill(x, 242, 40, 24, f"x{i + 5}", BLUE, 8.5))

    # attention
    p.append(rect(70, 306, 240, 50, BLUE[1], BLUE[2], 8))
    p.append(text(190, 326, "Attention（第 m 层）", 9.5, BLUE[3], 700, "middle"))
    p.append(text(190, 344, "KV = [memory, 当前段]", 8.5, BLUE[3], 600, "middle"))
    p.append(line(185, 222, 185, 306, LINE, 1.5, marker="arrow"))
    p.append(line(215, 266, 215, 306, LINE, 1.5, marker="arrow"))

    p.append(rect(90, 396, 190, 32, BLUE[1], BLUE[2], 7))
    p.append(text(185, 417, "h^(m)（当前段）", 9, BLUE[3], 600, "middle"))
    p.append(line(190, 356, 190, 396, BLUE[0], 1.6, marker="arrow-blue"))

    p.append(text(24, 452, "memory 只缓存 content stream；query stream 不跨段",
                  8.5, MUTED, 400))

    # right cards
    p.append(rect(470, 100, 260, 94, TEAL[1], TEAL[2], 10))
    p.append(text(486, 123, "相对位置编码", 10.5, TEAL[3], 700))
    p.append(text(486, 145, "基于原始序列的位置", 8.5, BODY, 400))
    p.append(text(486, 165, "与分解顺序 z 无关", 8.5, BODY, 400))
    p.append(text(486, 185, "跨段复用不会位置混淆", 8, MUTED, 400))

    p.append(rect(470, 208, 260, 104, PURPLE[1], PURPLE[2], 10))
    p.append(text(486, 231, "相对段编码", 10.5, PURPLE[3], 700))
    p.append(text(486, 253, "同段 s+，异段 s−", 8.5, BODY, 400))
    p.append(mono(486, 276, "a_ij = (q_i + b)^T s_ij", 9, PURPLE[3], 600))
    p.append(text(486, 298, "可处理两个以上输入段", 8, MUTED, 400))

    p.append(rect(470, 326, 260, 104, BLUE[1], BLUE[2], 10))
    p.append(text(486, 349, "为什么能缓存", 10.5, BLUE[3], 700))
    p.append(text(486, 371, "位置编码不依赖 z", 8.5, BODY, 400))
    p.append(text(486, 391, "h 一旦算出即可复用", 8.5, BODY, 400))
    p.append(text(486, 411, "模型在期望意义上学会用 memory", 8, MUTED, 400))

    p.append(footer("段级递归负责跨段，相对位置负责不混淆；两者缺一不可", 486))
    return "".join(p)


def fig06_results():
    """Fair comparison dumbbell and full-data test scores."""
    w, h = 750, 430
    p = [header(w, h, "结果：公平对比 11 项全赢，放大后仍领先 RoBERTa",
                "左：同数据同超参；右：全量数据下的测试集分数")]

    # ---- left: dumbbell
    p.append(text(24, 104, "同数据、同超参：BERT-Large vs XLNet-Large-wikibooks",
                  8.5, INK, 700))
    p.append(dot(30, 122, ORANGE[0]))
    p.append(text(38, 125, "BERT", 8, MUTED, 600))
    p.append(dot(96, 122, BLUE[0]))
    p.append(text(104, 125, "XLNet", 8, MUTED, 600))

    rows = [
        ("RTE", 74.0, 81.2, "+7.2"),
        ("SQuAD2.0", 85.5, 87.8, "+2.3"),
        ("RACE", 75.1, 77.4, "+2.3"),
        ("CoLA", 63.7, 65.2, "+1.5"),
        ("MRPC", 88.7, 90.0, "+1.3"),
        ("SQuAD1.1", 92.8, 94.0, "+1.2"),
        ("MNLI", 87.3, 88.4, "+1.1"),
        ("QNLI", 93.0, 93.9, "+0.9"),
        ("STS-B", 90.2, 91.1, "+0.9"),
        ("QQP", 91.4, 91.8, "+0.4"),
        ("SST-2", 94.0, 94.4, "+0.4"),
    ]
    x0, x1 = 120, 375
    lo, hi = 60.0, 97.0

    def sx(value: float) -> float:
        return x0 + (value - lo) / (hi - lo) * (x1 - x0)

    for tick in (60, 70, 80, 90):
        x = sx(tick)
        p.append(line(x, 136, x, 360, GRID, 1))
        p.append(text(x, 374, str(tick), 7.5, MUTED, 400, "middle"))

    for i, (name, bert, xlnet, delta) in enumerate(rows):
        y = 145 + i * 20
        p.append(text(114, y + 4, name, 8.5, BODY, 600, "end"))
        p.append(line(sx(bert), y, sx(xlnet), y, GRAY[2], 2.5))
        p.append(dot(sx(bert), y, ORANGE[0], 3.5))
        p.append(dot(sx(xlnet), y, BLUE[0], 3.5))
        p.append(text(383, y + 4, delta, 8, BLUE[3], 600))

    p.append(text(24, 398, "SQuAD 为 F1，其余为准确率；MNLI 未分 m/mm",
                  7.5, MUTED, 400))

    # ---- right: grouped bars
    p.append(text(470, 104, "全量数据：SQuAD 测试 F1 与 RACE 准确率", 8.5, INK, 700))
    legend = [("BERT", ORANGE[0], 470), ("RoBERTa", TEAL[0], 512),
              ("XLNet", BLUE[0], 570)]
    for label, color, lx in legend:
        p.append(rect(lx, 113, 8, 8, color, rx=2))
        p.append(text(lx + 12, 121, label, 7, MUTED, 600))

    groups = [
        ("SQuAD1.1", [91.8, 93.3, 95.1]),
        ("SQuAD2.0", [83.1, 89.8, 90.7]),
        ("RACE", [72.0, 83.2, 85.4]),
    ]
    colors = [ORANGE[0], TEAL[0], BLUE[0]]
    base, top = 340, 145
    ylo, yhi = 70.0, 97.0

    def sy(value: float) -> float:
        return base - (value - ylo) / (yhi - ylo) * (base - top)

    for tick in (70, 80, 90):
        y = sy(tick)
        p.append(line(500, y, 726, y, GRID, 1))
        p.append(text(494, y + 3, str(tick), 7, MUTED, 400, "end"))

    for gi, (label, values) in enumerate(groups):
        cx = 535 + gi * 75
        for bi, value in enumerate(values):
            x = cx + (bi - 1) * 15 - 6
            y = sy(value)
            p.append(rect(x, y, 12, base - y, colors[bi], rx=2))
            p.append(text(x + 6, y - 4, f"{value:.1f}", 6.5, BODY, 600, "middle"))
        p.append(text(cx, 358, label, 7.5, BODY, 600, "middle"))

    p.append(text(470, 382, "SQuAD 为 F1；RACE 为准确率", 7.5, MUTED, 400))

    p.append(footer("左表 11 项全部为正；右图全量数据下三项也全部领先", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-objectives": fig01_objectives,
        "fig02-permutation": fig02_permutation,
        "fig03-two-stream": fig03_two_stream,
        "fig04-partial-prediction": fig04_partial_prediction,
        "fig05-transformer-xl": fig05_transformer_xl,
        "fig06-results": fig06_results,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
