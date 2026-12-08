#!/usr/bin/env python3
"""Generate the nine diagrams for the CoVe article.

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
WHITE = "#ffffff"

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}{op}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke=WHITE, sw=1.5):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(
        w, h,
        "CoVe 的两段式流程：先学翻译，再借编码器",
        "论文 Figure 1 的重绘：编码器只在翻译任务上训练，下游冻结使用",
    )]

    # left panel: MT training
    p.append(rect(35, 92, 330, 330, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(52, 118, "a) 预训练：英德翻译", 12, INK, 700))
    p.append(rect(52, 132, 296, 36, BLUE[1], BLUE[2], rx=6))
    p.append(text(200, 155, "源句：GloVe 300 维（冻结）", 9.5, BLUE[3], 600, "middle"))
    p.append(line(200, 168, 200, 186, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(rect(52, 190, 296, 56, TEAL[1], TEAL[2], rx=8))
    p.append(text(200, 212, "MT-LSTM：2 层 BiLSTM，隐藏 300", 9.5, TEAL[3], 700, "middle"))
    p.append(text(200, 232, "每个 token 输出 600 维", 9, BODY, 500, "middle"))
    p.append(line(200, 246, 200, 264, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(rect(52, 268, 296, 36, ORANGE[1], ORANGE[2], rx=6))
    p.append(text(200, 291, "注意力解码器 → 德语句子", 9.5, ORANGE[3], 600, "middle"))
    p.append(text(52, 330, "训练信号：平行语料，英-德句对", 9, MUTED, 400))
    p.append(text(52, 350, "编码器必须保留源句信息，才能翻译", 9, MUTED, 400))
    p.append(text(52, 382, "解码器在迁移时丢弃", 9, RED[3], 600))

    # right panel: transfer
    p.append(rect(385, 92, 330, 330, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(402, 118, "b) 迁移：下游任务", 12, INK, 700))
    p.append(rect(402, 132, 296, 36, "#f8fafc", "#cbd5e1", rx=6))
    p.append(text(550, 155, "下游句子（单句或句对）", 9.5, INK, 600, "middle"))
    p.append(line(550, 168, 550, 186, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(rect(402, 190, 296, 56, PURPLE[1], PURPLE[2], rx=8))
    p.append(text(550, 212, "GloVe 300 + CoVe 600", 9.5, PURPLE[3], 700, "middle"))
    p.append(text(550, 232, "拼接成 900 维", 9, BODY, 500, "middle"))
    p.append(line(550, 246, 550, 264, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(rect(402, 268, 296, 36, GREEN[1], GREEN[2], rx=6))
    p.append(text(550, 291, "任务模型：BCN / DCN", 9.5, GREEN[3], 600, "middle"))
    p.append(text(402, 330, "GloVe 与 CoVe 都冻结", 9, MUTED, 400))
    p.append(text(402, 350, "只训练下游任务模型", 9, MUTED, 400))
    p.append(text(402, 382, "CoVe 是额外特征，不是新词表", 9, PURPLE[3], 600))

    # transfer arrow
    p.append(line(348, 218, 400, 218, PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(374, 208, "复制", 8.5, PURPLE[3], 600, "middle"))
    p.append(text(374, 236, "冻结", 8.5, PURPLE[3], 600, "middle"))

    p.append(rect(35, 448, 680, 56, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 472, "同一个词在不同句子里得到不同的 CoVe；但编码函数本身不随下游任务改变。", 10.5, INK, 600, "middle"))
    p.append(text(375, 494, "这就是 feature-based 迁移：预训练一次，冻结复用。", 9.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 Figure 1、§3–§4；图中只画主路径，注意力与解码细节见 §3。", 576))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 600
    p = [header(
        w, h,
        "静态词向量与上下文向量：一个词，两种命运",
        "GloVe 查表得到词型向量；CoVe 由整句双向编码得到词例向量",
    )]

    # left: GloVe
    p.append(rect(35, 92, 330, 300, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(52, 118, "GloVe：一个词型一个向量", 12, INK, 700))
    p.append(rect(52, 134, 296, 38, "#f8fafc", "#cbd5e1", rx=6))
    p.append(text(64, 158, "河岸：the bank was steep", 9.5, BODY, 500))
    p.append(rect(52, 182, 296, 38, "#f8fafc", "#cbd5e1", rx=6))
    p.append(text(64, 206, "银行：the bank raised rates", 9.5, BODY, 500))
    p.append(line(200, 220, 200, 242, GRAY[0], 1.6, marker="arrow-gray"))
    p.append(rect(92, 246, 216, 44, BLUE[1], BLUE[2], rx=6))
    p.append(text(200, 264, "bank → 一个 300 维向量", 9.5, BLUE[3], 700, "middle"))
    p.append(text(200, 282, "两句话共用同一个向量", 9, MUTED, 400, "middle"))
    p.append(text(52, 326, "查表：上下文不参与计算；", 9, MUTED, 400))
    p.append(text(52, 346, "多义词只能取平均。", 9, MUTED, 400))

    # right: CoVe
    p.append(rect(385, 92, 330, 300, "#fbfdff", "#e2e8f0", rx=10))
    p.append(text(402, 118, "CoVe：一个词例一个向量", 12, INK, 700))
    p.append(rect(402, 134, 140, 38, "#f8fafc", "#cbd5e1", rx=6))
    p.append(text(472, 158, "河岸句", 9.5, BODY, 600, "middle"))
    p.append(rect(558, 134, 140, 38, "#f8fafc", "#cbd5e1", rx=6))
    p.append(text(628, 158, "银行句", 9.5, BODY, 600, "middle"))
    p.append(line(472, 172, 500, 194, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(line(628, 172, 600, 194, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(rect(470, 198, 160, 54, TEAL[1], TEAL[2], rx=8))
    p.append(text(550, 220, "2 层 BiLSTM", 9.5, TEAL[3], 700, "middle"))
    p.append(text(550, 240, "整句作为输入", 8.5, MUTED, 400, "middle"))
    p.append(line(500, 252, 472, 272, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(line(600, 252, 628, 272, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(rect(402, 276, 140, 44, PURPLE[1], PURPLE[2], rx=6))
    p.append(text(472, 294, "bank → v1", 9.5, PURPLE[3], 700, "middle"))
    p.append(text(472, 311, "600 维", 8.5, MUTED, 400, "middle"))
    p.append(rect(558, 276, 140, 44, PURPLE[1], PURPLE[2], rx=6))
    p.append(text(628, 294, "bank → v2", 9.5, PURPLE[3], 700, "middle"))
    p.append(text(628, 311, "600 维", 8.5, MUTED, 400, "middle"))
    p.append(text(402, 346, "同一个词，不同句子，不同向量。", 9, MUTED, 400))

    chips = [("上下文：整句", BLUE), ("计算：双向 LSTM", TEAL), ("下游：冻结拼接", PURPLE)]
    x = 35
    for label, color in chips:
        p.append(rect(x, 418, 220, 44, color[1], color[2], rx=8))
        p.append(text(x + 110, 445, label, 10, color[3], 600, "middle"))
        x += 232

    p.append(text(375, 500, "CoVe 不是把 GloVe 换掉，而是在它旁边再加一份“读完整句之后”的表示。", 10.5, INK, 600, "middle"))
    p.append(text(375, 522, "代价是每个 token 从 300 维变成 900 维，多了一次编码器前向。", 9.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §1、§4；图中向量维度按论文的 300 / 600 标注。", 570))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 640
    p = [header(
        w, h,
        "MT-LSTM：为翻译而生的两层双向编码器",
        "输入 300 维 GloVe，输出每个 token 600 维隐藏状态",
    )]

    xs = [55, 145, 235, 325]
    for i, x in enumerate(xs):
        p.append(rect(x, 100, 70, 30, "#f8fafc", "#cbd5e1", rx=5))
        p.append(text(x + 35, 120, f"w{i + 1}", 10, INK, 700, "middle"))
        p.append(rect(x, 144, 70, 26, BLUE[1], BLUE[2], rx=4))
        p.append(text(x + 35, 161, "GloVe", 8.5, BLUE[3], 600, "middle"))
        p.append(line(x + 35, 170, x + 35, 186, GRAY[0], 1.4, marker="arrow-gray"))

    # forward
    p.append(text(430, 152, "前向 →", 9, TEAL[3], 600))
    for i, x in enumerate(xs):
        p.append(rect(x, 190, 70, 40, TEAL[1], TEAL[2], rx=5))
        p.append(text(x + 35, 215, f"LSTM→{i + 1}", 8.5, TEAL[3], 600, "middle"))
        if i < 3:
            p.append(line(x + 70, 210, xs[i + 1], 210, TEAL[0], 1.5, marker="arrow-teal"))
        p.append(line(x + 35, 230, x + 35, 250, TEAL[0], 1.3, marker="arrow-teal"))

    # per-token concatenation sits between the two directions
    for i, x in enumerate(xs):
        p.append(rect(x, 254, 70, 34, ORANGE[1], ORANGE[2], rx=5))
        p.append(text(x + 35, 276, "600 维", 8.5, ORANGE[3], 700, "middle"))

    # backward
    p.append(text(430, 302, "← 后向", 9, PURPLE[3], 600))
    for i, x in enumerate(xs):
        p.append(line(x + 35, 310, x + 35, 290, PURPLE[0], 1.3, marker="arrow-purple"))
        p.append(rect(x, 312, 70, 40, PURPLE[1], PURPLE[2], rx=5))
        p.append(text(x + 35, 337, f"LSTM←{i + 1}", 8.5, PURPLE[3], 600, "middle"))
        if i < 3:
            p.append(line(xs[i + 1], 332, x + 70, 332, PURPLE[0], 1.5, marker="arrow-purple"))
    p.append(text(55, 372, "两向共享同一 GloVe 输入；图中省略了第二组输入箭头。", 8.5, MUTED, 400))

    # decoder
    p.append(rect(525, 200, 190, 150, GREEN[1], GREEN[2], rx=10))
    p.append(text(620, 226, "注意力解码器", 11, GREEN[3], 700, "middle"))
    p.append(text(620, 250, "2 层单向 LSTM", 9, BODY, 500, "middle"))
    p.append(text(620, 272, "α = softmax(H·W1h + b1)", 8, BODY, 500, "middle"))
    p.append(text(620, 292, "h̃ = tanh(W2[Hᵀα; h] + b2)", 8, BODY, 500, "middle"))
    p.append(text(620, 316, "输出：德语词分布", 9, GREEN[3], 600, "middle"))
    p.append(line(395, 271, 523, 280, GRAY[0], 1.6, marker="arrow-gray"))

    # equations
    p.append(rect(35, 410, 680, 110, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(50, 436, "编码：h = MT-LSTM(GloVe(wˣ))", 10.5, INK, 700))
    p.append(text(50, 462, "注意力：αₜ = softmax(H(W₁hₜᵈᵉᶜ + b₁))", 10, BODY, 500))
    p.append(text(50, 488, "上下文：h̃ₜ = tanh(W₂[Hᵀαₜ; hₜᵈᵉᶜ] + b₂)", 10, BODY, 500))
    p.append(text(50, 510, "解码：p(ŵₜᶻ | X, w₁ᶻ…wₜ₋₁ᶻ) = softmax(W_out h̃ₜ + b_out)", 9, MUTED, 400))

    p.append(text(375, 552, "训练：SGD，学习率从 1 开始，验证困惑度首次上升后每轮减半；dropout 0.2。", 9.5, BODY, 500, "middle"))
    p.append(text(375, 574, "迁移时只保留左侧编码器；右侧解码器完成翻译任务后即丢弃。", 9.5, RED[3], 600, "middle"))

    p.append(footer("来源：论文 §3、式 (1)–(4)；图中 GloVe 固定，目标端词向量随机初始化。", 614))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 600
    p = [header(
        w, h,
        "CoVe 的拼贴：每个 token 900 维",
        "300 维 GloVe + 600 维 CoVe；逐 token 拼接，不是句向量",
    )]

    p.append(rect(180, 92, 390, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 118, "w̃ = [GloVe(w); CoVe(w)]", 13, INK, 700, "middle"))

    xs = [55, 210, 365, 520]
    for i, x in enumerate(xs):
        p.append(text(x + 65, 172, f"token {i + 1}", 10, INK, 700, "middle"))
        p.append(rect(x, 184, 130, 38, BLUE[1], BLUE[2], rx=5))
        p.append(text(x + 65, 208, "GloVe 300", 9, BLUE[3], 600, "middle"))
        p.append(rect(x, 232, 130, 62, TEAL[1], TEAL[2], rx=5))
        p.append(text(x + 65, 256, "CoVe 600", 9, TEAL[3], 600, "middle"))
        p.append(text(x + 65, 276, "前向 300 + 后向 300", 7.5, MUTED, 400, "middle"))
        p.append(line(x + 65, 294, x + 65, 316, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 320, 130, 38, PURPLE[1], PURPLE[2], rx=5))
        p.append(text(x + 65, 344, "900 维", 10, PURPLE[3], 700, "middle"))

    cards = [
        (35, BLUE, "逐 token", "保留序列长度", "可直接接 LSTM / 注意力"),
        (215, TEAL, "600 = 2 × 300", "双向拼接", "前向与后向各 300"),
        (395, PURPLE, "冻结", "不参与下游训练", "预训练后是一个固定函数"),
        (575, ORANGE, "成本", "每句多一次前向", "900 维输入，显存更高"),
    ]
    for x, color, title, l2, l3 in cards:
        p.append(rect(x, 392, 160, 96, color[1], color[2], rx=8))
        p.append(text(x + 80, 416, title, 10.5, color[3], 700, "middle"))
        p.append(text(x + 80, 440, l2, 8.5, BODY, 500, "middle"))
        p.append(text(x + 80, 460, l3, 8, MUTED, 400, "middle"))

    p.append(rect(35, 510, 680, 56, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 534, "对比 skip-thought：它给整句一个 4800 维向量；CoVe 给每个 token 一个 600 维向量。", 10, INK, 600, "middle"))
    p.append(text(375, 554, "前者适合句级相似度，后者能直接插进序列模型。", 9.5, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §4、式 (5)–(6)、§8.2；维度为论文设置。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 700
    p = [header(
        w, h,
        "BCN：先把两句话互相看一遍",
        "Biattentive Classification Network 是测试 CoVe 的通用分类底座",
    )]

    for x, label, color in ((70, "序列 x", BLUE), (430, "序列 y", TEAL)):
        p.append(rect(x, 96, 250, 34, color[1], color[2], rx=6))
        p.append(text(x + 125, 118, label, 10, color[3], 700, "middle"))
        p.append(line(x + 125, 130, x + 125, 148, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 152, 250, 34, "#f8fafc", "#cbd5e1", rx=6))
        p.append(text(x + 125, 174, "ReLU 前馈网络 f", 9, BODY, 600, "middle"))
        p.append(line(x + 125, 186, x + 125, 204, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 208, 250, 34, color[1], color[2], rx=6))
        p.append(text(x + 125, 230, "BiLSTM → X / Y", 9, color[3], 700, "middle"))

    # biattention
    p.append(rect(205, 268, 340, 76, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(375, 292, "Biattention", 11, PURPLE[3], 700, "middle"))
    p.append(text(375, 312, "A = XYᵀ；行 / 列 softmax", 8.5, BODY, 500, "middle"))
    p.append(text(375, 331, "Cx = AᵀxX，Cy = AᵀyY", 8.5, BODY, 500, "middle"))
    p.append(line(195, 242, 245, 266, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(line(555, 242, 505, 266, GRAY[0], 1.5, marker="arrow-gray"))

    for x, cond, color in ((70, "[X; X − Cy; X ⊙ Cy]", BLUE), (430, "[Y; Y − Cx; Y ⊙ Cx]", TEAL)):
        p.append(line(375, 344, x + 125, 376, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 380, 250, 56, color[1], color[2], rx=7))
        p.append(text(x + 125, 404, "条件化拼接", 9.5, color[3], 700, "middle"))
        p.append(text(x + 125, 424, cond, 8.5, BODY, 500, "middle"))
        p.append(line(x + 125, 436, x + 125, 454, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 458, 250, 34, "#f8fafc", "#cbd5e1", rx=6))
        p.append(text(x + 125, 480, "再过一个 BiLSTM", 9, BODY, 600, "middle"))
        p.append(line(x + 125, 492, x + 125, 510, GRAY[0], 1.5, marker="arrow-gray"))
        p.append(rect(x, 514, 250, 50, color[1], color[2], rx=6))
        p.append(text(x + 125, 536, "池化：max / mean / min", 8.5, color[3], 600, "middle"))
        p.append(text(x + 125, 554, "+ self-attentive", 8.5, color[3], 600, "middle"))

    p.append(line(320, 564, 350, 590, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(line(555, 564, 465, 590, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(rect(275, 594, 200, 34, INK, None, rx=6))
    p.append(text(375, 616, "3 层 maxout + BN", 9.5, WHITE, 700, "middle"))
    p.append(line(375, 628, 375, 644, GRAY[0], 1.5, marker="arrow-gray"))
    p.append(text(375, 662, "类别分布", 9.5, INK, 700, "middle"))

    p.append(text(35, 600, "单句任务：", 8.5, MUTED, 600))
    p.append(text(35, 616, "复制成两路", 8.5, MUTED, 400))
    p.append(text(35, 632, "做自注意力", 8.5, MUTED, 400))

    p.append(footer("来源：论文 §5、Figure 2、式 (7)–(16)；BCN 是测试底座，不是论文的主要贡献。", 688))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 620
    p = [header(
        w, h,
        "七项任务的增益：CoVe-L 相对 GloVe",
        "验证集上全部为正；增益从 +0.2 到 +3.5 不等",
    )]

    x0, scale = 150, 65
    p.append(text(40, 100, "验证集增益（百分点）", 10.5, INK, 700))
    for tick in range(0, 5):
        x = x0 + tick * scale
        p.append(line(x, 112, x, 500, GRID, 1))
        p.append(text(x, 528, str(tick), 8.5, MUTED, 400, "middle"))

    rows = [
        ("SST-2", 2.7, BLUE),
        ("SST-5", 1.0, TEAL),
        ("IMDb", 0.6, PURPLE),
        ("TREC-6", 0.9, ORANGE),
        ("TREC-50", 1.3, GREEN),
        ("SNLI", 0.2, GRAY),
        ("SQuAD (F1)", 3.5, RED),
    ]
    for i, (name, value, color) in enumerate(rows):
        y = 128 + i * 52
        p.append(text(140, y + 14, name, 9.5, BODY, 600, "end"))
        p.append(rect(x0, y, max(value * scale, 2), 22, color[2], color[0], rx=3))
        p.append(text(x0 + value * scale + 6, y + 15, f"+{value:.1f}", 9, color[3], 700))

    p.append(rect(455, 100, 260, 400, "#fbfdff", "#e2e8f0", rx=9))
    p.append(text(585, 126, "测试集：只有两项 SOTA", 10.5, INK, 700, "middle"))
    p.append(text(470, 152, "任务", 8, MUTED, 600))
    p.append(text(550, 152, "本文", 8, MUTED, 600))
    p.append(text(605, 152, "此前最好", 8, MUTED, 600))
    p.append(text(690, 152, "结果", 8, MUTED, 600, "end"))

    tests = [
        ("SST-5", "53.7", "53.1", "SOTA", GREEN),
        ("SNLI", "88.1", "88.0", "SOTA", GREEN),
        ("SST-2", "90.3", "91.8", "未夺冠", RED),
        ("IMDb", "91.8", "94.1", "未夺冠", RED),
        ("TREC-6", "95.8", "96.1", "未夺冠", RED),
        ("TREC-50", "90.2", "97.2", "未夺冠", RED),
    ]
    for i, (name, ours, best, verdict, color) in enumerate(tests):
        y = 178 + i * 48
        p.append(text(470, y, name, 8.5, BODY, 600))
        p.append(text(550, y, ours, 8.5, INK, 600))
        p.append(text(605, y, best, 8.5, MUTED, 400))
        p.append(text(690, y, verdict, 8, color[3], 700, "end"))

    p.append(text(585, 484, "SQuAD 未提交测试集", 8.5, RED[3], 600, "middle"))

    p.append(rect(40, 540, 670, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 567, "七项验证集全部上涨，但平均只有约 1.5 个点；SQuAD 的 +3.5 是 F1，不是准确率。", 10, INK, 600, "middle"))

    p.append(footer("来源：论文 Table 2（验证）、Table 3–4（测试）；论文未给方差或显著性检验。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 640
    p = [header(
        w, h,
        "更多翻译数据，是否带来更好的下游表示？",
        "30k → 210k → 7M 句对；多数任务上涨，但小数据也会伤",
    )]

    zero, scale = 150, 42
    p.append(text(40, 100, "相对 GloVe 的验证集变化（百分点）", 10.5, INK, 700))
    p.append(line(zero, 112, zero, 500, LINE, 1.2))
    for tick in (-1, 0, 1, 2, 3, 4):
        x = zero + tick * scale
        p.append(line(x, 112, x, 500, GRID, 1))
        p.append(text(x, 520, f"{tick:+d}", 8, MUTED, 400, "middle"))

    rows = [
        ("SST-2", [0.6, 2.5, 2.7]),
        ("SST-5", [0.5, 1.2, 1.0]),
        ("IMDb", [-0.5, 0.5, 0.6]),
        ("TREC-6", [-0.2, 0.2, 0.9]),
        ("TREC-50", [0.4, 0.4, 1.3]),
        ("SNLI", [-0.4, -0.2, 0.2]),
        ("SQuAD (F1)", [0.5, 1.1, 3.5]),
    ]
    for i, (name, vals) in enumerate(rows):
        y = 128 + i * 52
        p.append(text(134, y + 14, name, 9, BODY, 600, "end"))
        for j, value in enumerate(vals):
            color = (BLUE, TEAL, ORANGE)[j]
            ww = abs(value) * scale
            x = zero if value >= 0 else zero - ww
            p.append(rect(x, y + j * 7, max(ww, 1.5), 6, color[2], color[0], rx=2))
        p.append(text(322, y + 14, f"{vals[0]:+.1f} / {vals[1]:+.1f} / {vals[2]:+.1f}", 7.2, MUTED, 400))

    # legend
    for i, (label, color) in enumerate((("CoVe-S：3 万句对", BLUE), ("CoVe-M：21 万", TEAL), ("CoVe-L：700 万", ORANGE))):
        x = 40 + i * 150
        p.append(rect(x, 536, 14, 8, color[2], color[0], rx=2))
        p.append(text(x + 20, 544, label, 8, MUTED, 400))

    p.append(rect(415, 100, 320, 330, "#fbfdff", "#e2e8f0", rx=9))
    p.append(text(575, 126, "对照：skip-thought", 10.5, INK, 700, "middle"))
    p.append(text(432, 152, "数据集", 8, MUTED, 600))
    p.append(text(515, 152, "Skip", 8, MUTED, 600))
    p.append(text(580, 152, "CoVe-L", 8, MUTED, 600))
    p.append(text(720, 152, "差值", 8, MUTED, 600, "end"))
    st = [("SST-2", "88.7", "91.2"), ("SST-5", "52.1", "55.2"), ("TREC-6", "94.2", "95.8"), ("TREC-50", "89.6", "91.2"), ("SNLI", "86.0", "88.1")]
    for i, (name, a, b) in enumerate(st):
        y = 180 + i * 42
        p.append(text(432, y, name, 8.5, BODY, 600))
        p.append(text(515, y, a, 8.5, MUTED, 400))
        p.append(text(580, y, b, 8.5, INK, 600))
        p.append(text(720, y, f"+{float(b) - float(a):.1f}", 8, GREEN[3], 700, "end"))

    p.append(text(575, 404, "CoVe-L 全面更高；但维度 600 vs 4800，", 7.8, MUTED, 400, "middle"))
    p.append(text(575, 420, "一个是 token 级，一个是句级。", 7.8, MUTED, 400, "middle"))

    p.append(rect(40, 570, 670, 44, "#fff7ed", ORANGE[2], rx=8))
    p.append(text(375, 597, "只有三个数据点；数据量、领域、语言复杂度同时变化，不能当作 scaling law。", 10, ORANGE[3], 600, "middle"))

    p.append(footer("来源：论文 Table 2、Table 5、Figure 4；差值由表中数字相减得到。", 628))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 620
    p = [header(
        w, h,
        "CoVe 在预训练谱系里的位置",
        "从句子向量到 token 向量，从冻结特征到微调",
    )]

    p.append(line(80, 250, 690, 250, LINE, 2))
    nodes = [
        (140, "2015", "skip-thought", "无监督句向量", "整句 4800 维", "冻结", BLUE, True),
        (320, "2017", "CoVe", "监督翻译编码器", "token 600 维", "冻结", TEAL, False),
        (500, "2018", "ELMo", "无监督 biLM", "全层融合", "冻结", PURPLE, True),
        (660, "2018", "GPT / BERT", "无监督 Transformer", "token 表示", "微调", ORANGE, False),
    ]
    for x, year, name, l1, l2, l3, color, above in nodes:
        p.append(dot(x, 250, 7, color[0]))
        p.append(text(x, 276, year, 9, MUTED, 600, "middle"))
        if above:
            p.append(rect(x - 76, 128, 152, 86, color[1], color[2], rx=8))
            p.append(text(x, 152, name, 10.5, color[3], 700, "middle"))
            p.append(text(x, 174, l1, 8, BODY, 500, "middle"))
            p.append(text(x, 192, l2, 8, BODY, 500, "middle"))
            p.append(text(x, 208, l3, 8, MUTED, 400, "middle"))
            p.append(line(x, 214, x, 243, color[0], 1.4))
        else:
            p.append(rect(x - 76, 294, 152, 86, color[1], color[2], rx=8))
            p.append(text(x, 318, name, 10.5, color[3], 700, "middle"))
            p.append(text(x, 340, l1, 8, BODY, 500, "middle"))
            p.append(text(x, 358, l2, 8, BODY, 500, "middle"))
            p.append(text(x, 374, l3, 8, MUTED, 400, "middle"))
            p.append(line(x, 257, x, 292, color[0], 1.4))

    p.append(rect(40, 430, 320, 108, "#f0fdf4", "#bbf7d0", rx=9))
    p.append(text(56, 454, "留下的三件事", 10.5, GREEN[3], 700))
    p.append(text(56, 478, "· token 级表示可以直接接序列模型", 8.5, BODY, 500))
    p.append(text(56, 498, "· 预训练编码器可以迁移到下游", 8.5, BODY, 500))
    p.append(text(56, 518, "· 上下文向量比静态词向量多一层信息", 8.5, BODY, 500))

    p.append(rect(390, 430, 320, 108, "#fef2f2", "#fca5a5", rx=9))
    p.append(text(406, 454, "被替换的三件事", 10.5, RED[3], 700))
    p.append(text(406, 478, "· 源任务：翻译 → 单语语言模型", 8.5, BODY, 500))
    p.append(text(406, 498, "· 架构：2 层 LSTM → 深层 Transformer", 8.5, BODY, 500))
    p.append(text(406, 518, "· 用法：冻结拼接 → 端到端微调", 8.5, BODY, 500))

    p.append(text(375, 568, "CoVe 证明了“预训练编码器可迁移”；ELMo 证明了“不用平行语料也能做”；GPT/BERT 证明了“微调更强”。", 9.5, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §1、§9；ELMo、GPT、BERT 的时间与定位见正文第 09 节。", 598))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 650
    p = [header(
        w, h,
        "如果今天复现 CoVe：先问五个问题",
        "论文的结论是“有用”，不是“最强”；复现时最容易高估的是增益",
    )]

    items = [
        ("01", "源任务有足够监督数据吗？", "CoVe 用 3 万、21 万、700 万句对做对照；小数据可能不如 GloVe。", BLUE),
        ("02", "输出是 token 级、可直接拼接吗？", "句向量要先对齐到 token；CoVe 的优势是序列长度不变。", TEAL),
        ("03", "和最强基线比过吗？", "论文的对照是 GloVe、Char；表里没有 GloVe+Char 的完整行。", PURPLE),
        ("04", "冻结还是微调？", "CoVe 全部冻结；微调通常更强，但会改变“特征迁移”的问题设定。", ORANGE),
        ("05", "成本、方差、测试集算过吗？", "多一次 BiLSTM 前向；未给方差；SQuAD 只报验证集。", RED),
    ]
    for i, (num, question, note, color) in enumerate(items):
        y = 96 + i * 94
        p.append(rect(40, y, 670, 78, color[1], color[2], rx=9))
        p.append(text(66, y + 34, num, 15, color[3], 700))
        p.append(text(104, y + 32, question, 11.5, INK, 700))
        p.append(text(104, y + 56, note, 8.8, MUTED, 400))

    p.append(rect(40, 572, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 597, "一句话：先复现最强基线，再谈 CoVe 的增量；先看测试集，再谈 SOTA。", 10, INK, 600, "middle"))

    p.append(footer("来源：论文 §8 的实验设置与本文第 08–10 节的分析；这是复现建议，不是论文原文。", 632))
    return "".join(p)


def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-pipeline": fig01,
        "fig02-static-contextual": fig02,
        "fig03-mt-lstm": fig03,
        "fig04-concatenation": fig04,
        "fig05-bcn": fig05,
        "fig06-gains": fig06,
        "fig07-data": fig07,
        "fig08-lineage": fig08,
        "fig09-checklist": fig09,
    }
    for name, fn in figs.items():
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
