#!/usr/bin/env python3
"""Generate the four diagrams for the T5 paper-reading article.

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


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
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
        ("arrow-ink", INK),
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


def footer(note, y=418):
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
    """Text-to-text framework: four tasks, one model."""
    w, h = 750, 430
    p = [header(w, h, "一个框架，所有任务",
                "输入是文本，输出也是文本；任务靠前缀区分，模型与损失完全共用")]

    rows = [
        (100, "翻译", "translate English to German: That is good.",
         "Das ist gut.", BLUE),
        (162, "语法判断", "cola sentence: The course is jumping well.",
         "not acceptable", TEAL),
        (224, "句子相似度", "stsb sentence1: ... sentence2: ...",
         "3.8", ORANGE),
        (286, "摘要", "summarize: state authorities dispatched...",
         "six people hospitalized...", PURPLE),
    ]

    p.append(rect(330, 96, 110, 240, BLUE[1], BLUE[2], 12))
    p.append(text(385, 200, "T5", 26, BLUE[3], 700, "middle"))
    p.append(text(385, 222, "encoder-decoder", 9, MUTED, 400, "middle"))
    p.append(text(385, 240, "文本 → 文本", 9.5, BODY, 600, "middle"))

    for y, tag, inp, out, color in rows:
        cy = y + 24
        p.append(rect(20, y, 276, 48, "#ffffff", GRID, 9))
        p.append(pill(32, y + 9, 58, 20, tag, color, 8.5))
        p.append(text(98, y + 24, inp, 8.2, BODY, 400))
        p.append(line(296, cy, 328, cy, color[0], 1.6, marker="arrow"))
        p.append(rect(454, y, 276, 48, color[1], color[2], 9))
        p.append(text(592, cy + 4, out, 10, color[3], 600, "middle"))
        p.append(line(442, cy, 452, cy, color[0], 1.6, marker="arrow"))

    p.append(footer("同一个最大似然目标、同一个解码流程；“翻译/分类/回归/摘要”只是前缀不同", 418))
    return "".join(p)


def fig02():
    """Three attention-mask patterns behind the architecture variants."""
    w, h = 750, 430
    p = [header(w, h, "三种架构，三种掩码",
                "架构的差别最终落在：输出位置能看见输入序列的哪些位置")]

    panels = [
        (20, "编码器 / 全可见", "每个位置都能看整个输入",
         lambda i, j: True, BLUE),
        (265, "语言模型 / 因果", "只能看左侧与当前位置",
         lambda i, j: j <= i, ORANGE),
        (510, "Prefix LM / 前缀全可见", "前缀全可见，目标部分因果",
         lambda i, j: i < 2 or j <= i, PURPLE),
    ]

    n, cell = 5, 24
    for x, title, tag, allowed, color in panels:
        p.append(rect(x, 92, 220, 290, "#ffffff", GRID, 12))
        p.append(text(x + 110, 116, title, 12, color[3], 700, "middle"))
        p.append(text(x + 110, 135, tag, 9, MUTED, 400, "middle"))
        gx, gy = x + 50, 158
        for i in range(n):
            for j in range(n):
                on = allowed(i, j)
                fill = color[0] if on else "#eef2f7"
                p.append(rect(gx + j * cell, gy + i * cell, cell - 2, cell - 2,
                              fill, None, 3))
        p.append(text(gx + 60, gy + n * cell + 18, "输入位置 →", 8.5, MUTED, 400, "middle"))
        p.append(
            f'<text x="{gx - 14}" y="{gy + 60}" font-size="8.5" fill="{MUTED}" '
            f'text-anchor="middle" transform="rotate(-90 {gx - 14} {gy + 60})">'
            f'输出位置</text>'
        )

    p.append(text(375, 400, "深色 = 允许 attend；浅色 = 被掩码挡住。"
                            "编码器-解码器用“全可见 + 因果”，共享参数几乎不掉点",
                  10, BODY, 400, "middle"))

    p.append(footer("T5 的结论：显式 cross-attention 的编码器-解码器最好；decoder-only 在 SQuAD 上损失最大", 418))
    return "".join(p)


def fig03():
    """Span corruption objective."""
    w, h = 750, 430
    p = [header(w, h, "Span corruption：遮连续片段，用哨兵标记",
                "破坏 15% 的 token，平均 span 长度 3；目标只重建被遮片段")]

    orig = ["Thank", "you", "for", "inviting", "me", "to",
            "your", "party", "last", "week", "."]
    inp = ["Thank", "you", "<X>", "me", "to", "your",
           "party", "<Y>", "week", "."]
    tgt = ["<X>", "for", "inviting", "<Y>", "last", "<Z>"]

    def token_row(y, tokens, label, transform):
        p.append(text(20, y + 21, label, 10, MUTED, 600))
        for i, tok in enumerate(tokens):
            x = 64 + i * 60
            color, t = transform(i, tok)
            p.append(rect(x, y, 54, 32, color[1], color[2], 7))
            p.append(text(x + 27, y + 21, t, 8.4, color[3], 600, "middle"))

    corrupted = {2, 3, 8}

    def orig_style(i, tok):
        if i in corrupted:
            return ORANGE, tok
        return GRAY, tok

    def inp_style(i, tok):
        if tok.startswith("<"):
            return PURPLE, tok
        return GRAY, tok

    def tgt_style(i, tok):
        if tok.startswith("<"):
            return PURPLE, tok
        return BLUE, tok

    p.append(text(20, 105, "原文", 10, MUTED, 600))
    token_row(116, orig, "", orig_style)
    p.append(text(20, 187, "输入", 10, MUTED, 600))
    token_row(198, inp, "", inp_style)
    p.append(text(20, 269, "目标", 10, MUTED, 600))
    token_row(280, tgt, "", tgt_style)

    p.append(rect(64, 330, 420, 44, PURPLE[1], PURPLE[2], 9))
    p.append(text(274, 349, "连续被遮片段 → 一个唯一哨兵 <X>、<Y>…", 9.5, PURPLE[3], 600, "middle"))
    p.append(text(274, 365, "目标只输出被遮片段，解码器不用重建全文", 9.5, PURPLE[3], 600, "middle"))

    p.append(footer("比逐 token 独立破坏更短、更快；破坏比例 15%、平均 span 3 在论文里略优于 i.i.d.", 418))
    return "".join(p)


def fig04():
    """Final recipe: size ladder plus non-scaling gains."""
    w, h = 750, 430
    p = [header(w, h, "最终配方：规模 + 非规模改动",
                "同一套 1 万亿 token 预训练下，把系统性研究的结论叠上去")]

    # left: size ladder
    p.append(text(30, 108, "模型规模阶梯（GLUE 平均）", 12, INK, 700))
    ladder = [
        ("Small", "60M", 77.4, 74),
        ("Base", "220M", 82.7, 127),
        ("Large", "770M", 86.4, 164),
        ("3B", "2.8B", 88.5, 185),
        ("11B", "11B", 90.3, 203),
    ]
    for idx, (name, params, score, bw) in enumerate(ladder):
        y = 140 + idx * 48
        p.append(text(30, y + 17, name, 10, BODY, 600))
        p.append(text(30, y + 31, params, 8, MUTED, 400))
        p.append(rect(96, y, bw, 26, BLUE[1], BLUE[2], 5))
        p.append(text(96 + bw + 8, y + 18, f"{score}", 10, BLUE[3], 700))

    # right: same 1T tokens, non-scaling gains
    p.append(rect(370, 96, 360, 290, "#ffffff", GRID, 12))
    p.append(text(550, 120, "同样约 1T token，差别在非规模改动", 11.5, INK, 700, "middle"))

    steps = [
        (148, "基线 34B token", "GLUE 83.28", GRAY),
        (226, "基线 1T token", "GLUE 84.80", ORANGE),
        (304, "T5-Base 1T token", "GLUE 85.97", TEAL),
    ]
    for y, label, score, color in steps:
        p.append(rect(400, y, 300, 48, color[1], color[2], 9))
        p.append(text(550, y + 21, label, 10.5, color[3], 700, "middle"))
        p.append(text(550, y + 38, score, 9.5, BODY, 500, "middle"))

    p.append(line(550, 198, 550, 222, LINE, 1.6, marker="arrow"))
    p.append(line(550, 276, 550, 300, LINE, 1.6, marker="arrow"))
    p.append(text(616, 285, "+1.17", 9, TEAL[3], 700))

    p.append(footer("规模带来 +1.5；但同样 1T token 下，目标、数据、多任务、微调等改动再带来 +1.17", 418))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-text-to-text": fig01,
        "fig02-architectures": fig02,
        "fig03-span-corruption": fig03,
        "fig04-recipe": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
