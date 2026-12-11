#!/usr/bin/env python3
"""Generate the eight diagrams for the decaNLP paper-reading article.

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
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def dot(x, y, r, fill, stroke="#ffffff", sw=1.5):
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
    {text(width / 2, 44, title, 23, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.2, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, h, title, sub, color, highlight=False):
    fill = color[1]
    stroke = color[0] if highlight else color[2]
    out = [rect(x, y, w, h, fill, stroke, 7)]
    tx = x + 12
    if highlight:
        out.append(rect(x, y, 5, h, color[0], None, 2))
        tx = x + 18
    out.append(text(tx, y + 20, title, 10.6, color[3], 700))
    out.append(text(tx, y + 37, sub, 8.4, MUTED, 400))
    return "".join(out)


def bar(x, y, w, h, color, rx=3):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{color}"/>'


# ------------------------------------------------------------------ fig 1
def fig01():
    w, h = 750, 620
    p = [header(w, h, "十个任务，一种问法",
                "上下文 c、问题 q、答案 a：任务不再写在模型结构里，而是写在问题里")]

    # schema
    p.append(rect(24, 96, 218, 84, BLUE[1], BLUE[2], 10))
    p.append(text(38, 120, "上下文 Context", 11.5, BLUE[3], 700))
    p.append(text(38, 141, "段落、句子、表格、对话历史", 9.2, BODY, 400))
    p.append(text(38, 160, "长度 l，按 token 计", 8.8, MUTED, 400))

    p.append(rect(266, 96, 218, 84, TEAL[1], TEAL[2], 10))
    p.append(text(280, 120, "问题 Question", 11.5, TEAL[3], 700))
    p.append(text(280, 141, "自然语言问题或任务说明", 9.2, BODY, 400))
    p.append(text(280, 160, "长度 m，标签选项也写在这里", 8.8, MUTED, 400))

    p.append(rect(508, 96, 218, 84, ORANGE[1], ORANGE[2], 10))
    p.append(text(522, 120, "答案 Answer", 11.5, ORANGE[3], 700))
    p.append(text(522, 141, "统一的 token 序列", 9.2, BODY, 400))
    p.append(text(522, 160, "长度 n，可以是词、句子或 SQL", 8.8, MUTED, 400))

    p.append(line(242, 138, 262, 138, GRAY[0], 2.2, marker="arrow"))
    p.append(line(484, 138, 504, 138, GRAY[0], 2.2, marker="arrow"))

    tasks = [
        ("问答", "SQuAD", "nF1"), ("翻译", "IWSLT", "BLEU"),
        ("摘要", "CNN/DM", "ROUGE"), ("推理", "MNLI", "EM"),
        ("情感", "SST", "EM"), ("语义角色", "QA-SRL", "nF1"),
        ("关系", "QA-ZRE", "cF1"), ("对话", "WOZ", "dsEM"),
        ("语义解析", "WikiSQL", "lfEM"), ("指代", "MWSC", "EM"),
    ]
    colors = [BLUE, TEAL, ORANGE, PURPLE, GREEN, BLUE, TEAL, ORANGE, PURPLE, GREEN]
    for i, (name, dataset, metric) in enumerate(tasks):
        col = i % 5
        row = i // 5
        x = 18 + col * 144
        y = 212 + row * 112
        c = colors[i]
        p.append(rect(x, y, 136, 98, c[1], c[2], 9))
        p.append(text(x + 12, y + 24, name, 12, c[3], 700))
        p.append(text(x + 12, y + 46, dataset, 9.4, BODY, 500))
        p.append(text(x + 12, y + 67, "指标 " + metric, 8.6, MUTED, 400))
        p.append(text(x + 12, y + 86, "同一套参数", 8.2, c[0], 500))

    p.append(rect(24, 452, 702, 54, GRAY[1], GRAY[2], 10))
    p.append(text(42, 476, "统一发生在模型层：", 10.6, INK, 700))
    p.append(text(170, 476, "一个模型 · 一套参数 · 一个输出空间 · 一个 token 级损失", 10.6, BODY, 500))
    p.append(text(42, 496, "没有统一的是数据层：小写、截断、过滤、SQL 序列化，仍是任务特定的工程。", 9.4, MUTED, 400))

    p.append(rect(24, 522, 702, 40, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 547, "核心操作：把“任务 ID”换成“问题文本”。模型读问题，而不是读任务编号。", 10.2, ORANGE[3], 600))
    p.append(footer("十个任务、十个数据集；每个任务一个指标，最后相加成 decaScore。", 592))
    return "".join(p)


# ------------------------------------------------------------------ fig 2
def fig02():
    w, h = 750, 720
    p = [header(w, h, "MQAN：双 coattention + 多指针生成器",
                "左边是编码器，右边是解码器；上下文与问题分开编码，答案逐词生成")]

    p.append(rect(24, 94, 340, 500, "#ffffff", BLUE[2], 11))
    p.append(rect(24, 94, 340, 6, BLUE[0], None, 3))
    p.append(text(40, 118, "编码器 Encoder", 12, BLUE[3], 700))

    p.append(rect(386, 94, 340, 500, "#ffffff", TEAL[2], 11))
    p.append(rect(386, 94, 340, 6, TEAL[0], None, 3))
    p.append(text(402, 118, "解码器 Decoder", 12, TEAL[3], 700))

    enc = [
        ("上下文 C / 问题 Q", "l×400 / m×400"),
        ("独立编码 BiLSTM", "共享参数，不共享输入"),
        ("双 coattention", "两个方向互相对齐"),
        ("压缩 BiLSTM", "拼接四种表示"),
        ("自注意力 + FFN", "2 层，3 头，LayerNorm"),
        ("最终 BiLSTM", "输出 C_fin / Q_fin"),
    ]
    dec = [
        ("答案 A", "n×400 + 位置编码"),
        ("答案自注意力", "因果掩码，防止看未来"),
        ("上下文注意力", "对 C_fin 做多头注意力"),
        ("LSTM", "得到循环状态 h_t"),
        ("上下文 / 问题注意力", "权重 α_C / α_Q"),
        ("多指针生成器", "词表 / 上下文 / 问题"),
    ]
    for i, (title, sub) in enumerate(enc):
        y = 132 + i * 74
        p.append(rect(42, y, 304, 56, BLUE[1], BLUE[2], 8))
        p.append(text(56, y + 22, title, 10.6, BLUE[3], 700))
        p.append(text(56, y + 42, sub, 8.8, MUTED, 400))
        if i < len(enc) - 1:
            p.append(line(194, y + 56, 194, y + 72, BLUE[0], 2, marker="arrow-blue"))

    for i, (title, sub) in enumerate(dec):
        y = 132 + i * 74
        p.append(rect(404, y, 304, 56, TEAL[1], TEAL[2], 8))
        p.append(text(418, y + 22, title, 10.6, TEAL[3], 700))
        p.append(text(418, y + 42, sub, 8.8, MUTED, 400))
        if i < len(dec) - 1:
            p.append(line(556, y + 56, 556, y + 72, TEAL[0], 2, marker="arrow-teal"))

    # cross link from final encoder to decoder attention
    p.append(line(346, 532, 404, 310, BLUE[0], 1.6, dashed=True, marker="arrow-blue"))
    p.append(text(352, 404, "C_fin", 8.4, BLUE[3], 600))
    p.append(text(352, 418, "Q_fin", 8.4, BLUE[3], 600))

    # formula band
    p.append(rect(24, 610, 702, 76, ORANGE[1], ORANGE[2], 10))
    p.append(text(42, 636, "多指针生成器：三个分布加权", 11, ORANGE[3], 700))
    p.append(text(42, 660, "p(w) = γ · p_vocab(w) + (1−γ) · [ λ · p_context(w) + (1−λ) · p_question(w) ]", 10.4, BODY, 600))
    p.append(text(42, 679, "γ 控制“生成还是复制”，λ 控制“复制上下文还是复制问题”；两个开关都由 sigmoid 算出。", 8.8, MUTED, 400))
    p.append(footer("答案自注意力是解码器里的 Transformer 式小块；主体仍是 LSTM + 注意力。", 708))
    return "".join(p)


# ------------------------------------------------------------------ fig 3
def fig03():
    w, h = 750, 700
    p = [header(w, h, "多指针生成器学到了什么",
                "模型没有被监督“该复制还是生成”，却按任务选择了不同的输出来源")]

    boxes = [
        (24, ORANGE, "词表生成", "p_vocab", "生成不在上下文/问题里的词"),
        (260, BLUE, "上下文指针", "p_context", "复制上下文中的片段"),
        (496, TEAL, "问题指针", "p_question", "复制问题中的标签或候选"),
    ]
    for x, c, title, formula, sub in boxes:
        p.append(rect(x, 96, 230, 96, c[1], c[2], 10))
        p.append(text(x + 14, 120, title, 11.6, c[3], 700))
        p.append(text(x + 14, 141, formula, 9.6, c[0], 600))
        p.append(text(x + 14, 161, sub, 8.8, MUTED, 400))
        p.append(text(x + 14, 180, "由一个标量开关加权", 8.4, MUTED, 400))

    # matrix
    p.append(rect(24, 214, 702, 394, "#ffffff", GRAY[2], 10))
    p.append(text(40, 240, "任务 × 主要输出来源", 11.4, INK, 700))
    # legend
    p.append(dot(500, 235, 7, BLUE[0]))
    p.append(text(512, 239, "主要", 9, MUTED, 400))
    p.append(f'<circle cx="565" cy="235" r="5" fill="#ffffff" stroke="{BLUE[0]}" stroke-width="1.6"/>')
    p.append(text(576, 239, "次要", 9, MUTED, 400))
    p.append(f'<circle cx="625" cy="235" r="3" fill="{GRAY[2]}" stroke="none"/>')
    p.append(text(634, 239, "很少", 9, MUTED, 400))

    cols = [(382, BLUE, "上下文"), (482, TEAL, "问题"), (582, ORANGE, "词表")]
    for x, c, label in cols:
        p.append(text(x, 270, label, 9.8, c[3], 700, "middle"))

    rows = [
        ("SQuAD", 2, 0, 0),
        ("QA-SRL", 2, 0, 0),
        ("WikiSQL", 2, 0, 0),
        ("CNN/DM", 2, 0, 1),
        ("SST", 0, 2, 0),
        ("MNLI", 0, 2, 0),
        ("MWSC", 0, 2, 0),
        ("IWSLT", 0, 0, 2),
        ("WOZ", 0, 0, 2),
        ("QA-ZRE", 0, 0, 1),
    ]
    for i, (name, ctx, q, vocab) in enumerate(rows):
        y = 300 + i * 29
        if i % 2 == 0:
            p.append(rect(36, y - 18, 678, 28, "#f8fafc", None, 5))
        p.append(text(48, y, name, 10.2, BODY, 600))
        for x, c, level in ((382, BLUE, ctx), (482, TEAL, q), (582, ORANGE, vocab)):
            if level == 2:
                p.append(dot(x, y - 4, 7, c[0]))
            elif level == 1:
                p.append(f'<circle cx="{x}" cy="{y - 4}" r="5" fill="#ffffff" stroke="{c[0]}" stroke-width="1.6"/>')
            else:
                p.append(f'<circle cx="{x}" cy="{y - 4}" r="2.5" fill="{GRAY[2]}" stroke="none"/>')

    p.append(rect(24, 620, 702, 42, TEAL[1], TEAL[2], 8))
    p.append(text(38, 645, "分类任务用问题指针复制标签词；翻译和对话用词表生成；抽取任务用上下文指针。", 10, TEAL[3], 600))
    p.append(footer("论文 Figure 3 只给聚合统计，没有逐任务数值；本图是按正文描述的定性归纳。", 682))
    return "".join(p)


# ------------------------------------------------------------------ fig 4
def fig04():
    w, h = 750, 650
    p = [header(w, h, "十个任务的数据量相差 10,500 倍",
                "训练样本数（对数刻度）；decaScore 等权相加，但训练曝光并不等权")]

    data = [
        ("MWSC", 80), ("WOZ", 2536), ("QA-SRL", 6414), ("SST", 6920),
        ("WikiSQL", 56355), ("SQuAD", 87599), ("IWSLT", 196884),
        ("CNN/DM", 287227), ("MNLI", 392702), ("QA-ZRE", 840000),
    ]
    # log scale from 10^1 to 10^6
    x0, x1 = 190, 700
    import math
    def sx(n):
        return x0 + (math.log10(n) - 1) / 5 * (x1 - x0)

    for tick in (10, 100, 1000, 10000, 100000, 1000000):
        x = sx(tick)
        p.append(line(x, 104, x, 540, GRID, 1))
        label = {10: "10", 100: "100", 1000: "1k", 10000: "10k",
                 100000: "100k", 1000000: "1M"}[tick]
        p.append(text(x, 558, label, 8.6, MUTED, 400, "middle"))

    for i, (name, n) in enumerate(data):
        y = 118 + i * 41
        p.append(text(30, y + 14, name, 9.8, BODY, 600))
        x = sx(n)
        c = ORANGE if n >= 100000 else (BLUE if n >= 10000 else TEAL)
        p.append(bar(x0, y, x - x0, 18, c[0], 3))
        p.append(text(x + 7, y + 14, f"{n:,}", 8.8, c[3], 600))

    p.append(rect(24, 572, 702, 38, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 596, "任务级轮转：80 条的 MWSC 与 84 万的 QA-ZRE 出 batch 频率相同；小任务被过采样，大任务被欠采样。", 9.6, ORANGE[3], 500))
    p.append(footer("总计 1,876,717 条训练样本；数据来自论文表 1。", 640))
    return "".join(p)


# ------------------------------------------------------------------ fig 5
def fig05():
    w, h = 750, 660
    p = [header(w, h, "一个模型对十个模型：总量接近，逐任务不均衡",
                "验证集；灰点 = 单任务 +QPtr，蓝点 = 多任务 +ACurr，右侧为差值")]

    rows = [
        ("SQuAD", 75.5, 74.3),
        ("IWSLT", 25.5, 13.7),
        ("CNN/DM", 24.0, 24.6),
        ("MNLI", 72.8, 69.2),
        ("SST", 88.1, 86.4),
        ("QA-SRL", 75.2, 77.6),
        ("QA-ZRE", 15.6, 34.7),
        ("WOZ", 84.4, 84.1),
        ("WikiSQL", 72.6, 58.7),
        ("MWSC", 52.4, 48.4),
    ]
    x0, x1 = 178, 660
    def sx(v):
        return x0 + v / 100 * (x1 - x0)

    for tick in (0, 25, 50, 75, 100):
        x = sx(tick)
        p.append(line(x, 104, x, 560, GRID, 1))
        p.append(text(x, 578, str(tick), 8.6, MUTED, 400, "middle"))

    highlight = {"QA-ZRE": GREEN, "WikiSQL": RED, "IWSLT": RED}
    for i, (name, single, multi) in enumerate(rows):
        y = 132 + i * 42
        if name in highlight:
            p.append(rect(24, y - 20, 702, 34, highlight[name][1], None, 5))
        p.append(text(30, y, name, 10.2, BODY, 600))
        xa, xb = sx(single), sx(multi)
        p.append(line(xa, y - 4, xb, y - 4, GRAY[2], 3))
        p.append(dot(xa, y - 4, 5.5, GRAY[0]))
        p.append(dot(xb, y - 4, 5.5, BLUE[0]))
        delta = multi - single
        color = GREEN[0] if delta > 0.5 else (RED[0] if delta < -0.5 else MUTED)
        p.append(text(678, y, f"{delta:+.1f}", 9.4, color, 700, "start"))

    p.append(dot(40, 614, 5.5, GRAY[0]))
    p.append(text(52, 618, "单任务 +QPtr", 9.2, MUTED, 400))
    p.append(dot(160, 614, 5.5, BLUE[0]))
    p.append(text(172, 618, "多任务 +ACurr", 9.2, MUTED, 400))
    p.append(text(300, 618, "合计：单任务相加 586.1，多任务 571.7，差 −14.4", 9.2, BODY, 500))
    p.append(footer("单任务 decaScore 在论文中未定义；586.1 是本文把十个单任务分数相加的结果。", 648))
    return "".join(p)


# ------------------------------------------------------------------ fig 6
def fig06():
    w, h = 750, 580
    p = [header(w, h, "反课程：先训 SQuAD，再联合",
                "先易后难反而掉分；不是“越难越好”，而是“选对热身任务”")]

    data = [
        ("完全联合", 562.7, GRAY),
        ("先易课程", 499.6, RED),
        ("SQuAD 先行", 571.7, GREEN),
        ("+IWSLT\n+CNN/DM", 546.2, BLUE),
        ("+MNLI", 557.2, BLUE),
    ]
    base_y = 470
    scale = 0.58  # 600 -> 348
    for i, (label, value, c) in enumerate(data):
        x = 58 + i * 136
        height = value * scale
        p.append(bar(x, base_y - height, 86, height, c[0], 5))
        p.append(text(x + 43, base_y - height - 10, f"{value}", 10.4, c[3], 700, "middle"))
        for j, part in enumerate(label.split("\n")):
            p.append(text(x + 43, base_y + 22 + j * 15, part, 8.8, BODY, 500, "middle"))

    p.append(line(40, base_y, 714, base_y, GRAY[0], 1.5))
    p.append(text(40, 112, "decaScore", 9.4, MUTED, 500))
    p.append(text(40, 128, "0–600", 8.6, MUTED, 400))

    p.append(rect(24, 518, 702, 36, GREEN[1], GREEN[2], 8))
    p.append(text(38, 541, "SQuAD 先行 571.7，比完全联合高 9.0；先易课程 499.6，低 63.1。加更多热身任务并没有更好。", 9.6, GREEN[3], 500))
    p.append(footer("数据来自论文表 3；验证集 decaScore。", 570))
    return "".join(p)


# ------------------------------------------------------------------ fig 7
def fig07():
    w, h = 750, 620
    p = [header(w, h, "三类零样本证据，不要混为一谈",
                "同任务新领域、同任务新标签、新关系；强度不同，结论也不同")]

    # panel A
    p.append(rect(24, 96, 226, 300, "#ffffff", BLUE[2], 10))
    p.append(text(40, 120, "A · SNLI：新领域，同任务", 10.2, BLUE[3], 700))
    p.append(text(40, 140, "MNLI 在 decaNLP 训练中", 8.6, MUTED, 400))
    base = 350
    for i, (label, value, color) in enumerate((
        ("微调", 87, GREEN), ("零样本", 62, ORANGE),
    )):
        x = 62 + i * 90
        height = value * 1.9
        p.append(bar(x, base - height, 58, height, color[0], 4))
        p.append(text(x + 29, base - height - 8, f"{value}%", 10.4, color[3], 700, "middle"))
        p.append(text(x + 29, base + 18, label, 9.2, BODY, 500, "middle"))
    p.append(text(40, 386, "三分类；多数类基线约 34%", 8.4, MUTED, 400))
    p.append(text(40, 380, "", 8.4, MUTED, 400))

    # panel B
    p.append(rect(262, 96, 226, 300, "#ffffff", TEAL[2], 10))
    p.append(text(278, 120, "B · Amazon / Yelp：新领域", 10.2, TEAL[3], 700))
    p.append(text(278, 140, "SST 在 decaNLP 训练中", 8.6, MUTED, 400))
    for i, (label, value) in enumerate((("Amazon", 82.1), ("Yelp", 80.8))):
        x = 300 + i * 90
        height = value * 1.9
        p.append(bar(x, base - height, 58, height, TEAL[0], 4))
        p.append(text(x + 29, base - height - 8, f"{value}%", 10.2, TEAL[3], 700, "middle"))
        p.append(text(x + 29, base + 18, label, 9.0, BODY, 500, "middle"))
    p.append(text(278, 386, "二分类；均为零样本，不微调", 8.4, MUTED, 400))

    # panel C
    p.append(rect(500, 96, 226, 300, "#ffffff", PURPLE[2], 10))
    p.append(text(516, 120, "C · 新任务：英到捷克 / NER", 10.2, PURPLE[3], 700))
    p.append(text(516, 140, "只有学习曲线，没有数值表", 8.6, MUTED, 400))
    p.append(line(526, 350, 710, 350, GRAY[0], 1.2))
    p.append(line(526, 350, 526, 170, GRAY[0], 1.2))
    p.append(polyline([(530, 330), (560, 292), (600, 255), (650, 228), (700, 215)], PURPLE[0], 2.4))
    p.append(polyline([(530, 340), (560, 318), (600, 298), (650, 286), (700, 280)], GRAY[0], 2.2, dashed=True))
    p.append(text(606, 208, "decaNLP 预训练", 8.2, PURPLE[3], 600))
    p.append(text(606, 322, "随机初始化", 8.2, MUTED, 400))
    p.append(text(610, 374, "迭代", 8.2, MUTED, 400, "middle"))
    p.append(text(518, 262, "分数", 8.2, MUTED, 400, "middle"))

    p.append(rect(24, 414, 702, 78, GRAY[1], GRAY[2], 9))
    p.append(text(38, 440, "严格说：A/B 是“领域适应”，不是“新任务零样本”；C 的曲线只说明预训练更好，不能量化。", 10, INK, 600))
    p.append(text(38, 462, "真正的新关系零样本在 QA-ZRE：测试关系在训练中未出现，但它是任务内的关系泛化。", 9.4, BODY, 400))
    p.append(text(38, 482, "标签改名（positive/negative → happy/angry）只测了输出词表的灵活性，且没有具体数值。", 9.4, BODY, 400))
    p.append(text(375, 530, "读法：先问任务见没见过，再问领域见没见过，最后问标签见没见过。", 9.6, BODY, 500, "middle"))
    p.append(footer("SNLI 87% 是微调，62% 是零样本；两者差 25 个点。", 606))
    return "".join(p)


# ------------------------------------------------------------------ fig 8
def fig08():
    w, h = 750, 590
    p = [header(w, h, "decaNLP 在统一 NLP 时间线上的位置",
                "它提前提出“任务写成问题”，但主线后来转向“大规模预训练 + Transformer + 自由指令”")]

    p.append(line(40, 250, 714, 250, GRAY[2], 3))
    p.append(text(40, 276, "2017", 9.2, MUTED, 500))
    p.append(text(690, 276, "2022", 9.2, MUTED, 500))

    nodes = [
        (70, "2017.06", "Attention", "自注意力", GRAY, 1),
        (145, "2018.02", "ELMo", "预训练表示", GRAY, -1),
        (225, "2018.06", "decaNLP", "十任务问答", BLUE, 1),
        (305, "2018.10", "BERT", "双向预训练", GRAY, -1),
        (395, "2019.10", "T5", "text-to-text", GRAY, 1),
        (480, "2020", "UnifiedQA", "多 QA 格式", GRAY, -1),
        (570, "2021", "FLAN / T0", "指令微调", GRAY, 1),
        (665, "2022", "InstructGPT", "RLHF", GRAY, -1),
    ]
    for x, year, name, sub, c, side in nodes:
        p.append(dot(x, 250, 8 if name == "decaNLP" else 5, c[0]))
        if side > 0:
            p.append(line(x, 242, x, 200, c[0], 1.5))
            p.append(text(x, 188, year, 8.4, MUTED, 500, "middle"))
            p.append(text(x, 170, name, 10.2, c[3], 700, "middle"))
            p.append(text(x, 152, sub, 8.4, MUTED, 400, "middle"))
        else:
            p.append(line(x, 258, x, 300, c[0], 1.5))
            p.append(text(x, 316, year, 8.4, MUTED, 500, "middle"))
            p.append(text(x, 334, name, 10.2, c[3], 700, "middle"))
            p.append(text(x, 352, sub, 8.4, MUTED, 400, "middle"))

    p.append(rect(24, 382, 340, 112, BLUE[1], BLUE[2], 9))
    p.append(text(40, 408, "decaNLP 提前做对的事", 10.8, BLUE[3], 700))
    for i, s in enumerate(["任务写成自然语言问题", "没有任务专用输出头", "指针 + 生成混合输出", "课程顺序影响共享表示"]):
        p.append(text(40, 430 + i * 17, "· " + s, 9.2, BODY, 400))

    p.append(rect(386, 382, 340, 112, RED[1], RED[2], 9))
    p.append(text(402, 408, "它错过的四件事", 10.8, RED[3], 700))
    for i, s in enumerate(["大规模预训练（只用了 GloVe）", "Transformer 主体架构", "自由形式的指令", "上千任务的规模化评测"]):
        p.append(text(402, 430 + i * 17, "· " + s, 9.2, BODY, 400))

    p.append(footer("时间线以论文与后续工作的公开时间为准；decaNLP 比 BERT 早不到四个月。", 552))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-ten-tasks-one-format.svg": fig01,
        "fig03-mqan-architecture.svg": fig02,
        "fig05-pointer-switch.svg": fig03,
        "fig02-data-scale.svg": fig04,
        "fig04-single-vs-multitask.svg": fig05,
        "fig06-curriculum.svg": fig06,
        "fig07-transfer-zeroshot.svg": fig07,
        "fig08-timeline.svg": fig08,
    }
    for name, fn in figures.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
