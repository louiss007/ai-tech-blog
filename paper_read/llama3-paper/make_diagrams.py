#!/usr/bin/env python3
"""Generate the four diagrams for the Llama 3 paper-reading article.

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


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Llama 3 的三个杠杆与模型家族", "数据 × 规模 × 管理复杂度；8B / 70B / 405B")]

    levers = [
        (30, "数据", "15.6T token", BLUE, [
            "50% 通用 / 25% 数学",
            "17% 代码 / 8% 多语言",
            "三级去重 + 模型质量分类",
        ]),
        (265, "规模", "405B", ORANGE, [
            "3.8×10^25 FLOPs",
            "16K H100；128K 上下文",
            "约 50× Llama 2 最大模型",
        ]),
        (500, "管理复杂度", "稠密 Transformer", PURPLE, [
            "不做 MoE，优先稳定性",
            "SFT + 拒绝采样 + DPO",
            "不引入更复杂的 RL 算法",
        ]),
    ]
    cw, ch, y = 220, 116, 98
    for x, title, big, color, lines in levers:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 14, y + 27, title, 11.5, color[3], 700))
        p.append(text(x + 14, y + 56, big, 17, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 78 + i * 15, note, 9.2, BODY, 400))

    models = [
        (30, "8B", "32 层 / 4,096 维", "32 头 / 8 KV 头", "峰值 LR 3e-4", BLUE),
        (265, "70B", "80 层 / 8,192 维", "64 头 / 8 KV 头", "峰值 LR 1.5e-4", ORANGE),
        (500, "405B", "126 层 / 16,384 维", "128 头 / 8 KV 头", "峰值 LR 8e-5", PURPLE),
    ]
    my, mh = 248, 132
    for x, name, dim, heads, lr, color in models:
        p.append(rect(x, my, cw, mh, color[1], color[2], 12))
        p.append(text(x + 14, my + 36, name, 24, color[3], 700))
        p.append(text(x + 14, my + 66, dim, 10.2, BODY, 600))
        p.append(text(x + 14, my + 88, heads, 10.2, BODY, 600))
        p.append(text(x + 14, my + 110, lr, 10.2, BODY, 600))
        p.append(text(x + 14, my + 126, "SwiGLU / RoPE θ=500,000 / 128K 词表", 8.6, MUTED, 400))

    p.append(footer("8B/70B 于 2024 年 4 月发布；405B、128K 上下文、多语言与工具调用随 Llama 3.1 于 7 月发布", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "预训练数据：从网页到 15.6T token", "六级过滤 + 领域专项；最终配比 50 / 25 / 17 / 8")]

    stages = [
        (22, "原始语料", ["网页 / 代码", "多语言"], BLUE),
        (166, "安全与清洗", ["PII、HTML", "数学 / 代码"], TEAL),
        (310, "三级去重", ["URL / 文档", "行级去重"], PURPLE),
        (454, "质量过滤", ["启发式规则", "模型质量打分"], ORANGE),
        (598, "领域专项", ["代码 / 数学", "176 种语言"], RED),
    ]
    bw, bh, by = 130, 104, 104
    for x, title, notes, color in stages:
        p.append(rect(x, by, bw, bh, color[1], color[2], 10))
        p.append(rect(x, by, bw, 5, color[0], None, 3))
        p.append(text(x + 10, by + 30, title, 11.2, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 10, by + 58 + i * 19, note, 8.8, BODY, 400))

    for x in (152, 296, 440, 584):
        p.append(line(x, by + bh / 2, x + 14, by + bh / 2, LINE, 2, marker="arrow"))

    # data mix stacked bar
    bar_x, bar_y, bar_w, bar_h = 30, 262, 690, 34
    segments = [
        (0.50, BLUE, "通用知识 50%"),
        (0.25, TEAL, "数学与推理 25%"),
        (0.17, ORANGE, "代码 17%"),
        (0.08, PURPLE, "多语言 8%"),
    ]
    cursor = bar_x
    for ratio, color, label in segments:
        seg_w = bar_w * ratio
        p.append(rect(cursor, bar_y, seg_w, bar_h, color[0], None, 4))
        tx = cursor + seg_w / 2
        p.append(text(tx, bar_y + 22, label, 8.6 if ratio < 0.1 else 9.4, "#ffffff", 700, "middle"))
        cursor += seg_w

    p.append(text(bar_x, 322, "15.6T token；知识截止 2023 年底；来源级配比未公开", 9.6, BODY, 400))
    p.append(text(bar_x, 344, "退火数据（8B）：GSM8K +24.0%，MATH +6.4%；405B 提升可忽略", 9.6, BODY, 400))
    p.append(text(bar_x, 366, "代码/数学合计 42%，远高于传统网页文本配方", 9.6, MUTED, 400))

    p.append(footer("类别配比来自论文 §3.1.2；论文未给出每个来源的具体比例，不能据此完整复现数据", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "后训练：六轮数据飞轮", "奖励模型 → 拒绝采样 / SFT → DPO → 新模型")]

    cards = [
        (28, "1  人类偏好", "4 类偏好", BLUE, [
            "平均 3.8 轮 / 1,041.6 token",
            "通用 82% / 代码 7%",
            "多语言 5% / 推理工具 6%",
        ]),
        (196, "2  奖励模型", "三级排序", PURPLE, [
            "edited > chosen > rejected",
            "去掉 Llama 2 的 margin",
            "prompt + 多回答拼一行",
        ]),
        (364, "3  SFT + 拒绝采样", "K = 10–30", TEAL, [
            "RM 选最佳回答",
            "PagedAttention 吞吐 >2×",
            "8.5K–9K 步；LR 1e-5",
        ]),
        (532, "4  DPO", "β = 0.1", ORANGE, [
            "mask 格式 token 的 loss",
            "chosen 加 0.2 NLL 正则",
            "只用最近几轮偏好数据",
        ]),
    ]
    cw, ch, y = 160, 152, 106
    for x, title, big, color, lines in cards:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 11, y + 26, title, 10.2, color[3], 700))
        p.append(text(x + 11, y + 56, big, 16, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 11, y + 80 + i * 22, note, 8.6, BODY, 400))

    for x in (188, 356, 524):
        p.append(line(x, y + ch / 2, x + 10, y + ch / 2, LINE, 2, marker="arrow"))

    # feedback loop arrow
    p.append(line(612, y + ch + 8, 108, y + ch + 8, GRAY[0], 1.8, True, "arrow"))
    p.append(text(360, y + ch + 30, "六轮迭代：每轮用最新模型采样新数据，奖励模型保持 on-distribution", 9.2, MUTED, 400, "middle"))

    p.append(footer("SFT 数据大部分由模型生成；质量过滤、难度打分和语义去重是后训练的核心工作", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "405B 的能力地图：与 GPT-4o / Claude 3.5 互有胜负", "后训练 Llama 3.1 405B；数字来自论文表 2")]

    cards = [
        (30, 105, "MMLU", "87.3", ORANGE, [
            "GPT-4o 89.1；Claude 88.3",
            "落后约 1–2 分",
            "知识型综合基准",
        ]),
        (265, 105, "GSM8K", "96.8", TEAL, [
            "GPT-4o 94.2；Claude 96.4",
            "高于两者",
            "小学数学应用题",
        ]),
        (500, 105, "HumanEval", "89.0", RED, [
            "GPT-4o 90.2；Claude 92.0",
            "代码仍有差距",
            "Python 函数生成",
        ]),
        (30, 250, "MATH", "73.8", ORANGE, [
            "GPT-4o 76.6；Claude 71.1",
            "互有胜负",
            "竞赛数学",
        ]),
        (265, 250, "MGSM", "91.6", TEAL, [
            "GPT-4o 90.5；Claude 91.6",
            "多语言数学强",
            "8 种语言平均",
        ]),
        (500, 250, "IFEval", "88.6", TEAL, [
            "GPT-4o 85.1；Claude 88.0",
            "指令遵循强",
            "约 500 条可验证指令",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 125, color[1], color[2], 12))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 14, y + 27, title, 12, color[3], 700))
        p.append(text(x + 14, y + 57, big, 20, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 79 + i * 15, note, 8.8, BODY, 400))

    p.append(footer("绿色：领先；橙色：小幅落后；红色：明显短板。不同基准口径不完全统一", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-levers": fig01,
        "fig02-data": fig02,
        "fig03-posttrain": fig03,
        "fig04-benchmarks": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
