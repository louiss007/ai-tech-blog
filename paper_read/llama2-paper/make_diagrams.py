#!/usr/bin/env python3
"""Generate the four diagrams for the Llama 2 paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Llama 2-Chat 的四段式训练流水线", "预训练 → SFT → 奖励模型 → RLHF 与安全微调")]

    cards = [
        (25, "1  预训练", "2T token", BLUE, [
            "7B–70B；4k 上下文",
            "公开数据，无 Meta 用户数据",
            "3.3M GPU 小时；539 t",
        ]),
        (205, "2  SFT", "27,540 条", TEAL, [
            "公开指令数据起步",
            "人工高质量对话",
            "2 epoch；只算答案 loss",
        ]),
        (385, "3  奖励模型", "1.4M 比较", PURPLE, [
            "Helpfulness RM",
            "Safety RM",
            "4 点偏好 + margin",
        ]),
        (565, "4  RLHF + 安全", "RS + PPO", ORANGE, [
            "V1–V5 迭代",
            "GAtt / 安全蒸馏",
            "红队 350+ 人",
        ]),
    ]
    cw, ch, y = 160, 238, 108
    for x, title, big, color, lines in cards:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 12, y + 28, title, 11.5, color[3], 700))
        p.append(text(x + 12, y + 66, big, 18, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 12, y + 94 + i * 26, note, 9.4, BODY, 400))

    for x in (185, 365, 545):
        p.append(line(x, y + ch / 2, x + 18, y + ch / 2, LINE, 2, marker="arrow"))

    p.append(footer("每轮新偏好数据回流，奖励模型保持 on-distribution；小模型用 70B 的拒绝采样数据蒸馏", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "Llama 2 家族：四个尺寸，两个版本", "34B 只出现在论文里；开源的基座与 Chat 版为 7B/13B/70B")]

    cards = [
        (25, "7B", "2T", "4k 上下文", "GQA 否", "开源", BLUE),
        (205, "13B", "2T", "4k 上下文", "GQA 否", "开源", BLUE),
        (385, "34B", "2T", "4k 上下文", "GQA 是", "仅论文", GRAY),
        (565, "70B", "2T", "4k 上下文", "GQA 是", "开源", ORANGE),
    ]
    cw, ch, y = 160, 220, 112
    for x, name, tokens, ctx, gqa, status, color in cards:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 14, y + 42, name, 25, color[3], 700))
        p.append(text(x + 14, y + 82, tokens, 20, color[3], 700))
        p.append(text(x + 14, y + 106, "预训练 token", 9.5, MUTED, 400))
        p.append(text(x + 14, y + 138, ctx, 10.5, BODY, 600))
        p.append(text(x + 14, y + 162, gqa, 10.5, BODY, 600))
        p.append(text(x + 14, y + 192, status, 11, color[3], 700))
        if status == "仅论文":
            p.append(line(x + 70, y + 186, x + 140, y + 186, GRAY[0], 1.4, True))

    p.append(footer("所有模型 batch 4M；7B/13B 学习率 3e-4，34B/70B 1.5e-4；34B 因红队时间不足暂不发布", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "70B 的能力地图：追上 PaLM，未追上 GPT-4", "Llama 2 70B 与 GPT-3.5 / PaLM-540B / GPT-4 对比")]

    cards = [
        (30, 105, "MMLU", "68.9", ORANGE, [
            "GPT-3.5 70.0；PaLM 69.3",
            "GPT-4 86.4",
            "差 GPT-3.5 约 1 分",
        ]),
        (265, 105, "GSM8K", "56.8", TEAL, [
            "GPT-3.5 57.1；PaLM 56.5",
            "GPT-4 92.0",
            "与 GPT-3.5 基本打平",
        ]),
        (500, 105, "HumanEval", "29.9", RED, [
            "GPT-3.5 48.1；PaLM 26.2",
            "GPT-4 67.0",
            "代码是最大短板",
        ]),
        (30, 250, "TriviaQA", "85.0", TEAL, [
            "PaLM 81.4",
            "PaLM-2-L 86.1",
            "超过 PaLM-540B",
        ]),
        (265, 250, "Natural Questions", "33.0", TEAL, [
            "PaLM 29.3",
            "PaLM-2-L 37.5",
            "1-shot exact match",
        ]),
        (500, 250, "BBH", "51.2", ORANGE, [
            "PaLM 52.3",
            "PaLM-2-L 65.7",
            "略低于 PaLM-540B",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 125, color[1], color[2], 12))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 14, y + 27, title, 12, color[3], 700))
        p.append(text(x + 14, y + 55, big, 18, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 77 + i * 16, note, 9.6, BODY, 400))

    p.append(footer("绿色：持平或超过；橙色：小幅落后；红色：明显短板。数字来自论文表 4，口径不完全统一", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "安全与有用性：四个关键数字", "Llama 2-Chat 70B；安全数据从 0 加到 100%，有用性基本不变")]

    cards = [
        (35, 105, "TruthfulQA", "64.14", ORANGE, [
            "ChatGPT 78.46",
            "比基座 50.18 明显提升",
            "但仍低于 ChatGPT",
        ]),
        (385, 105, "ToxiGen", "0.01", TEAL, [
            "ChatGPT 0.20",
            "Chat 版各尺寸接近 0",
            "安全微调效果显著",
        ]),
        (35, 250, "误拒率", "~0.05%", TEAL, [
            "有用性测试集",
            "即使安全数据加到 100%",
            "边界集上会更高",
        ]),
        (385, 250, "安全数据 scaling", "0 → 100%", PURPLE, [
            "约 0.1M 安全数据",
            "Safety RM 分数上升",
            "Helpfulness 基本持平",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 330, 125, color[1], color[2], 12))
        p.append(rect(x, y, 330, 6, color[0], None, 3))
        p.append(text(x + 16, y + 28, title, 12, color[3], 700))
        p.append(text(x + 16, y + 60, big, 22, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 16, y + 84 + i * 16, note, 9.6, BODY, 400))

    p.append(footer("安全评估受 prompt 集、评审标准和评分者主观性影响；这些数字是信号，不是安全证书", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-pipeline": fig01,
        "fig02-family": fig02,
        "fig03-benchmarks": fig03,
        "fig04-safety": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
