#!/usr/bin/env python3
"""Generate the five diagrams for the BERT paper-reading article.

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


def footer(note, y=422):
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
def fig01():
    """Three pre-training routes: BERT, GPT, ELMo."""
    w, h = 750, 430
    p = [header(w, h, "三条预训练路线",
                "区别不在是否用 Transformer，而在每个 token 能看到多少上下文")]

    panels = [
        (130, "BERT（Ours）", "双向 Transformer", BLUE),
        (375, "OpenAI GPT", "单向 Transformer", ORANGE),
        (620, "ELMo", "两个单向 LSTM 独立训练，顶层拼接", PURPLE),
    ]
    for cx, name, tag, color in panels:
        p.append(rect(cx - 105, 88, 210, 300, "#ffffff", GRID, 12))
        p.append(text(cx, 112, name, 12.5, color[3], 700, "middle"))
        p.append(text(cx, 130, tag, 9.5, MUTED, 400, "middle"))

    # BERT and GPT: four tokens x four rows
    for cx, color, bidirectional in ((130, BLUE, True), (375, ORANGE, False)):
        xs = [cx - 60, cx - 20, cx + 20, cx + 60]
        ys = [310, 255, 200, 145]
        for y in ys:
            for x in xs:
                p.append(circle(x, y, 9, color[1], color[2], 1.5))
        for y in ys:
            for i in range(3):
                x1, x2 = xs[i] + 9, xs[i + 1] - 9
                arrow = "arrow-" + ("blue" if color is BLUE else "orange")
                p.append(line(x1, y, x2, y, color[0], 1.4, marker=arrow))
                if bidirectional:
                    p.append(line(x2, y, x1, y, color[0], 1.4, marker=arrow))
        for i in range(3):
            for x in xs:
                p.append(line(x, ys[i] - 9, x, ys[i + 1] + 9, color[0], 1.3,
                              marker="arrow-" + ("blue" if color is BLUE else "orange")))
        p.append(text(cx, 330, "输入 token", 9.5, MUTED, 400, "middle"))

    p.append(text(130, 352, "每层都同时看左右", 10, BLUE[3], 600, "middle"))
    p.append(text(375, 352, "只能看左侧", 10, ORANGE[3], 600, "middle"))

    # ELMo: two independent LSTM towers + concat
    cx = 620
    for side, label, color, arrow in (
        (-42, "LSTM →", TEAL, "arrow-teal"),
        (42, "← LSTM", PURPLE, "arrow-purple"),
    ):
        x = cx + side
        for y in (310, 255, 200):
            p.append(rect(x - 30, y - 15, 60, 30, color[1], color[2], 7))
            p.append(text(x, y + 4, label, 9.5, color[3], 600, "middle"))
            if y < 310:
                p.append(line(x, y - 15, x, y - 38, color[0], 1.4, marker=arrow))
        p.append(line(x, 185, x, 177, color[0], 1.4, marker=arrow))

    p.append(pill(cx - 90, 336, 180, 24, "同一段文本", GRAY, 9.5))
    p.append(line(cx - 42, 336, cx - 42, 327, TEAL[0], 1.2, marker="arrow-teal"))
    p.append(line(cx + 42, 336, cx + 42, 327, PURPLE[0], 1.2, marker="arrow-purple"))
    p.append(rect(cx - 70, 145, 140, 30, GRAY[1], GRAY[2], 7))
    p.append(text(cx, 164, "拼接 [LTR; RTL]", 10, BODY, 600, "middle"))

    p.append(footer("BERT 是深度双向；ELMo 是左/右两个单向模型的浅层拼接", 422))
    return "".join(p)


def fig02_architecture():
    """Overall BERT encoder architecture."""
    w, h = 750, 580
    p = [header(w, h, "BERT 的整体结构",
                "三种 embedding 相加 → L 层双向编码器 → C / T_i 接任务输出层")]
    cx = 250

    # input token sequence
    tokens = [
        ("[CLS]", 125, 48),
        ("Tok 1", 181, 46),
        ("…", 235, 26),
        ("Tok N", 269, 46),
        ("[SEP]", 323, 48),
    ]
    for label, x, tw in tokens:
        color = GRAY if label in ("[CLS]", "[SEP]") else BLUE
        p.append(pill(x, 90, tw, 24, label, color, 8.5))
    p.append(line(248, 114, 248, 126, LINE, 2, marker="arrow"))
    p.append(line(160, 128, 340, 128, LINE, 2))
    for x in (160, 250, 340):
        p.append(line(x, 128, x, 137, LINE, 2, marker="arrow"))

    # three embeddings
    emb = [
        (120, "Token Emb.", BLUE),
        (210, "Segment Emb.", ORANGE),
        (300, "Position Emb.", TEAL),
    ]
    for x, label, color in emb:
        p.append(rect(x, 139, 80, 32, color[1], color[2], 6))
        p.append(text(x + 40, 159, label, 9, color[3], 600, "middle"))

    # merge embeddings
    p.append(polyline("160,171 160,191 236,203", LINE, 2, marker="arrow"))
    p.append(polyline("250,171 250,191", LINE, 2, marker="arrow"))
    p.append(polyline("340,171 340,191 264,203", LINE, 2, marker="arrow"))
    p.append(circle(cx, 203, 12, GRAY[1], GRAY[2]))
    p.append(text(cx, 208, "+", 13, INK, 700, "middle"))
    p.append(line(cx, 215, cx, 222, BLUE[0], 2, marker="arrow-blue"))

    # encoder stack
    p.append(rect(112, 230, 276, 182, "#f8fafc", GRAY[2], 10))
    p.append(rect(120, 224, 260, 182, "#f8fafc", BLUE[2], 10))
    p.append(text(cx, 246, "Transformer Encoder（×L）", 11.5, BLUE[3], 700, "middle"))
    p.append(rect(135, 255, 230, 30, BLUE[1], BLUE[2], 6))
    p.append(text(cx, 275, "Bidirectional Multi-Head Self-Attention", 9.5, BLUE[3], 600, "middle"))
    p.append(rect(135, 293, 230, 20, GRAY[1], GRAY[2], 6))
    p.append(text(cx, 307, "Add & Norm", 10, BODY, 600, "middle"))
    p.append(rect(135, 321, 230, 28, ORANGE[1], ORANGE[2], 6))
    p.append(text(cx, 339, "Feed Forward（4H，GELU）", 10, ORANGE[3], 600, "middle"))
    p.append(rect(135, 357, 230, 20, GRAY[1], GRAY[2], 6))
    p.append(text(cx, 371, "Add & Norm", 10, BODY, 600, "middle"))

    # flow inside encoder
    p.append(line(cx, 285, cx, 293, LINE, 2))
    p.append(line(cx, 313, cx, 321, LINE, 2))
    p.append(line(cx, 349, cx, 357, LINE, 2))

    # residuals on the left
    p.append(polyline("135,263 103,263 103,303 135,303", GRAY[0], 1.4, marker="arrow"))
    p.append(polyline("135,329 103,329 103,367 135,367", GRAY[0], 1.4, marker="arrow"))
    p.append(
        f'<text x="0" y="0" transform="translate(92,332) rotate(-90)" font-size="10" '
        f'fill="{MUTED}" font-weight="400" text-anchor="middle">残差</text>'
    )

    # split into C and T_i
    p.append(line(cx, 377, cx, 416, LINE, 2))
    p.append(line(182, 416, 318, 416, LINE, 2))
    p.append(line(182, 416, 182, 422, LINE, 2, marker="arrow"))
    p.append(line(318, 416, 318, 422, LINE, 2, marker="arrow"))
    p.append(rect(120, 424, 125, 32, BLUE[1], BLUE[2], 6))
    p.append(text(182, 444, "C（[CLS]）", 10, BLUE[3], 600, "middle"))
    p.append(rect(255, 424, 125, 32, PURPLE[1], PURPLE[2], 6))
    p.append(text(318, 444, "T_i（各 token）", 10, PURPLE[3], 600, "middle"))

    # task heads
    p.append(line(182, 456, 182, 464, LINE, 1.6, marker="arrow"))
    p.append(line(318, 456, 318, 464, LINE, 1.6, marker="arrow"))
    p.append(rect(120, 466, 125, 28, "#f8fafc", GRAY[2], 6))
    p.append(text(182, 483, "Linear → 句级 label", 8.5, BODY, 600, "middle"))
    p.append(rect(255, 466, 125, 28, "#f8fafc", GRAY[2], 6))
    p.append(text(318, 483, "Linear → span / tag", 8.5, BODY, 600, "middle"))

    # model size card
    p.append(rect(452, 100, 272, 176, "#f8fafc", GRAY[2], 10))
    p.append(text(468, 124, "模型配置", 12, INK, 700))
    specs = [
        "BERT_BASE：L=12 / H=768 / A=12",
        "BERT_LARGE：L=24 / H=1024 / A=16",
        "FFN 内层 4H（3072 / 4096）",
        "参数量 110M / 340M",
    ]
    for i, spec in enumerate(specs):
        y = 152 + i * 30
        p.append(circle(470, y - 4, 3, BLUE[0]))
        p.append(text(482, y, spec, 10, BODY, 400))

    # input / objective card
    p.append(rect(452, 292, 272, 200, ORANGE[1], ORANGE[2], 10))
    p.append(text(468, 316, "预训练与输入", 12, ORANGE[3], 700))
    notes = [
        "双向注意力：无 causal mask",
        "WordPiece 词表 30,000",
        "最长序列 512 个 token",
        "[CLS] 向量 C；[SEP] 分隔句子",
        "预训练任务：MLM + NSP",
    ]
    for i, note in enumerate(notes):
        y = 344 + i * 26
        p.append(circle(470, y - 4, 3, ORANGE[0]))
        p.append(text(482, y, note, 9.5, BODY, 400))

    p.append(footer("预训练时接 MLM / NSP 头；微调时换成任务输出层，编码器主体不变", 556))
    return "".join(p)


def fig03_input_representation():
    """Input representation: token + segment + position."""
    w, h = 750, 430
    p = [header(w, h, "BERT 的输入表示",
                "token、segment、position 三种 embedding 逐元素相加")]

    tokens = ["[CLS]", "my", "dog", "is", "cute", "[SEP]",
              "he", "likes", "play", "##ing", "[SEP]"]
    n = len(tokens)
    x0, col_w = 62, 58
    xs = [x0 + i * col_w for i in range(n)]

    p.append(text(28, 104, "Input", 10, MUTED, 600, "middle"))
    for x, tok in zip(xs, tokens):
        p.append(pill(x, 92, 52, 22, tok, GRAY, 8.5))

    rows = [
        (140, "Token", BLUE, [f"E_{t}" if t not in ("[CLS]", "[SEP]") else
                              ("E_CLS" if t == "[CLS]" else "E_SEP")
                              for t in tokens]),
        (200, "Segment", ORANGE, ["E_A"] * 6 + ["E_B"] * 5),
        (260, "Position", TEAL, [f"E{i}" for i in range(n)]),
    ]
    for y, label, color, values in rows:
        p.append(text(28, y + 16, label, 9.5, MUTED, 600, "middle"))
        for x, value in zip(xs, values):
            p.append(rect(x, y, 52, 30, color[1], color[2], 5))
            p.append(text(x + 26, y + 20, value, 7.5, color[3], 600, "middle"))

    for y in (176, 236):
        p.append(text(42, y, "+", 16, INK, 700, "middle"))

    p.append(line(375, 292, 375, 312, LINE, 1.8, marker="arrow"))
    p.append(text(458, 304, "三行逐元素相加", 8.5, MUTED, 400))
    p.append(rect(170, 314, 410, 34, BLUE[1], BLUE[2], 8))
    p.append(text(375, 336, "输入表示 T_i = token + segment + position",
                  11, BLUE[3], 600, "middle"))

    p.append(text(375, 370, "WordPiece 词表 30,000；最长 512 个 token",
                  10, MUTED, 400, "middle"))
    p.append(text(375, 390, "[CLS] 的最终向量 C 用于句级分类；[SEP] 分隔句子",
                  10, MUTED, 400, "middle"))

    p.append(footer("句对任务用 segment embedding 区分 A/B；位置 embedding 在预训练中学到", 422))
    return "".join(p)


def fig04_pretraining_tasks():
    """Masked LM and NSP."""
    w, h = 750, 430
    p = [header(w, h, "两个预训练任务",
                "Masked LM 学词级上下文，NSP 学句间关系")]

    # left panel: MLM
    p.append(rect(20, 88, 350, 300, "#ffffff", GRID, 12))
    p.append(text(195, 112, "Task 1：Masked LM", 12.5, BLUE[3], 700, "middle"))
    p.append(text(195, 130, "随机遮住 15% 的 WordPiece", 10, MUTED, 400, "middle"))

    words = ["[CLS]", "the", "man", "went", "to", "[MASK]", "store", "[SEP]"]
    wx = [34 + i * 40 for i in range(len(words))]
    for x, word in zip(wx, words):
        color = BLUE if word == "[MASK]" else GRAY
        p.append(pill(x, 148, 36, 22, word, color, 7.5))

    p.append(text(34, 190, "被选中的 token 按概率替换", 9.5, MUTED, 400, "start"))
    branches = [
        (82, "80%  [MASK]", "原词 → [MASK]", BLUE),
        (195, "10%  随机词", "原词 → apple", ORANGE),
        (308, "10%  保持不变", "原词 → 原词", TEAL),
    ]
    p.append(line(234, 172, 234, 208, LINE, 1.2))
    p.append(line(82, 208, 308, 208, LINE, 1.2))
    for x, label, example, color in branches:
        p.append(line(x, 208, x, 216, LINE, 1.2, marker="arrow"))
        p.append(rect(x - 50, 218, 100, 40, color[1], color[2], 6))
        p.append(text(x, 234, label, 8.5, color[3], 600, "middle"))
        p.append(text(x, 250, example, 7.5, MUTED, 400, "middle"))

    p.append(text(195, 310, "只对 15% 的被遮位置算交叉熵", 9.5, BODY, 600, "middle"))
    p.append(text(195, 332, "L = -Σ log P(x_i | 左右上下文)", 9.5, BLUE[3], 600, "middle"))
    p.append(text(195, 360, "训练目标：还原被遮住的原词", 8.5, MUTED, 400, "middle"))

    # right panel: NSP
    p.append(rect(380, 88, 350, 300, "#ffffff", GRID, 12))
    p.append(text(555, 112, "Task 2：Next Sentence Prediction", 12.5, ORANGE[3], 700, "middle"))
    p.append(text(555, 130, "判断 B 是不是 A 的真实下一句", 10, MUTED, 400, "middle"))

    p.append(pill(400, 152, 310, 24, "A：the man went to the store", BLUE, 9.5))
    p.append(pill(400, 186, 310, 24, "B：he bought a gallon of milk", TEAL, 9.5))
    p.append(text(555, 224, "50%：真实下一句 → IsNext", 9.5, TEAL[3], 600, "middle"))

    p.append(pill(400, 244, 310, 24, "A：the man went to the store", BLUE, 9.5))
    p.append(pill(400, 278, 310, 24, "B：the cat sat on the mat", RED, 9.5))
    p.append(text(555, 316, "50%：随机句子 → NotNext", 9.5, RED[3], 600, "middle"))

    p.append(rect(455, 334, 200, 30, ORANGE[1], ORANGE[2], 7))
    p.append(text(555, 353, "[CLS] → Linear → 二分类", 9.5, ORANGE[3], 600, "middle"))

    p.append(footer("MLM 让每个位置利用双向上下文；NSP 给 [CLS] 注入句间关系信号", 422))
    return "".join(p)


def fig05_fine_tuning():
    """Four fine-tuning task shapes."""
    w, h = 750, 430
    p = [header(w, h, "微调：四种任务形态，一个编码器",
                "任务差异只体现在输入拼接和输出层；所有参数一起微调")]

    panels = [
        (20, 88, "（a）句对分类", "MNLI / QQP / QNLI / STS-B / MRPC / RTE"),
        (380, 88, "（b）单句分类", "SST-2 / CoLA"),
        (20, 248, "（c）抽取式问答", "SQuAD v1.1 / v2.0"),
        (380, 248, "（d）序列标注", "CoNLL-2003 NER"),
    ]
    for x, y, title, datasets in panels:
        p.append(rect(x, y, 350, 150, "#ffffff", GRID, 10))
        p.append(text(x + 14, y + 22, title, 11.5, INK, 700))
        p.append(text(x + 14, y + 39, datasets, 8.5, MUTED, 400))

    # (a) sentence pair classification
    x, y = 20, 88
    p.append(pill(x + 14, y + 56, 38, 20, "[CLS]", GRAY, 7))
    p.append(pill(x + 56, y + 56, 74, 20, "Sentence A", BLUE, 7.5))
    p.append(pill(x + 134, y + 56, 38, 20, "[SEP]", GRAY, 7))
    p.append(pill(x + 176, y + 56, 74, 20, "Sentence B", TEAL, 7.5))
    p.append(pill(x + 254, y + 56, 38, 20, "[SEP]", GRAY, 7))
    p.append(rect(x + 96, y + 92, 92, 28, BLUE[1], BLUE[2], 6))
    p.append(text(x + 142, y + 110, "BERT", 9.5, BLUE[3], 700, "middle"))
    p.append(line(x + 142, y + 78, x + 142, y + 90, LINE, 1.4, marker="arrow"))
    p.append(text(x + 205, y + 110, "C → Linear → label", 8.5, BODY, 600))
    p.append(line(x + 188, y + 106, x + 203, y + 106, LINE, 1.2, marker="arrow"))

    # (b) single sentence classification
    x, y = 380, 88
    p.append(pill(x + 14, y + 56, 38, 20, "[CLS]", GRAY, 7))
    p.append(pill(x + 56, y + 56, 124, 20, "Sentence", BLUE, 7.5))
    p.append(pill(x + 184, y + 56, 38, 20, "[SEP]", GRAY, 7))
    p.append(rect(x + 80, y + 92, 92, 28, BLUE[1], BLUE[2], 6))
    p.append(text(x + 126, y + 110, "BERT", 9.5, BLUE[3], 700, "middle"))
    p.append(line(x + 126, y + 78, x + 126, y + 90, LINE, 1.4, marker="arrow"))
    p.append(text(x + 190, y + 110, "C → Linear → label", 8.5, BODY, 600))
    p.append(line(x + 172, y + 106, x + 187, y + 106, LINE, 1.2, marker="arrow"))

    # (c) extractive QA
    x, y = 20, 248
    p.append(pill(x + 14, y + 52, 38, 20, "[CLS]", GRAY, 7))
    p.append(pill(x + 56, y + 52, 60, 20, "Question", BLUE, 7.5))
    p.append(pill(x + 120, y + 52, 38, 20, "[SEP]", GRAY, 7))
    p.append(pill(x + 162, y + 52, 76, 20, "Passage", TEAL, 7.5))
    p.append(pill(x + 242, y + 52, 38, 20, "[SEP]", GRAY, 7))
    p.append(rect(x + 96, y + 86, 92, 26, BLUE[1], BLUE[2], 6))
    p.append(text(x + 142, y + 103, "BERT", 9.5, BLUE[3], 700, "middle"))
    p.append(line(x + 142, y + 73, x + 142, y + 84, LINE, 1.4, marker="arrow"))
    p.append(text(x + 205, y + 98, "T_i → S·T_i + E·T_j", 8.5, BODY, 600))
    p.append(text(x + 205, y + 116, "取最高分 span", 8, MUTED, 400))
    p.append(line(x + 188, y + 96, x + 203, y + 96, LINE, 1.2, marker="arrow"))

    # (d) sequence tagging
    x, y = 380, 248
    p.append(pill(x + 14, y + 52, 38, 20, "[CLS]", GRAY, 7))
    p.append(pill(x + 56, y + 52, 46, 20, "Tok 1", BLUE, 7.5))
    p.append(pill(x + 106, y + 52, 46, 20, "Tok 2", BLUE, 7.5))
    p.append(text(x + 158, y + 66, "…", 12, MUTED, 600, "middle"))
    p.append(pill(x + 170, y + 52, 46, 20, "Tok N", BLUE, 7.5))
    p.append(pill(x + 220, y + 52, 38, 20, "[SEP]", GRAY, 7))
    p.append(rect(x + 96, y + 86, 92, 26, BLUE[1], BLUE[2], 6))
    p.append(text(x + 142, y + 103, "BERT", 9.5, BLUE[3], 700, "middle"))
    p.append(line(x + 142, y + 73, x + 142, y + 84, LINE, 1.4, marker="arrow"))
    p.append(text(x + 205, y + 98, "T_i → Linear → tag", 8.5, BODY, 600))
    p.append(line(x + 188, y + 96, x + 203, y + 96, LINE, 1.2, marker="arrow"))

    p.append(footer("句级任务用 [CLS] 的 C；词级任务用每个 token 的 T_i", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-three-architectures": fig01,
        "fig02-architecture": fig02_architecture,
        "fig03-input-representation": fig03_input_representation,
        "fig04-pretraining-tasks": fig04_pretraining_tasks,
        "fig05-fine-tuning": fig05_fine_tuning,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
