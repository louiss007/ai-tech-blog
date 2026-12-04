#!/usr/bin/env python3
"""Generate the four diagrams for the Gemma paper-reading article.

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
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 430
    p = [header(w, h, "Gemma：两个尺寸，三条线",
                "2B 面向 CPU/端侧，7B 面向 GPU/TPU；名字里的 2B/7B 是非嵌入参数")]

    # card 1
    p.append(rect(20, 90, 230, 200, "#ffffff", BLUE[2], 10))
    p.append(rect(20, 90, 230, 6, BLUE[0], None, 3))
    p.append(text(36, 118, "2B", 14, BLUE[3], 700))
    p.append(text(36, 152, "2.51B", 22, BLUE[3], 700))
    p.append(text(36, 172, "总参数（含嵌入）", 9.2, MUTED, 400))
    p.append(text(36, 198, "非嵌入 1.98B", 11.5, ORANGE[3], 700))
    p.append(line(36, 212, 234, 212, GRAY[2], 1.1))
    p.append(text(36, 232, "3T token", 9.2, BODY, 400))
    p.append(text(36, 250, "512 TPUv5e", 9.2, BODY, 400))
    p.append(text(36, 268, "18 基准平均 45.0", 9.2, BODY, 400))

    # card 2
    p.append(rect(260, 90, 230, 200, "#ffffff", TEAL[2], 10))
    p.append(rect(260, 90, 230, 6, TEAL[0], None, 3))
    p.append(text(276, 118, "7B", 14, TEAL[3], 700))
    p.append(text(276, 152, "8.54B", 22, TEAL[3], 700))
    p.append(text(276, 172, "总参数（含嵌入）", 9.2, MUTED, 400))
    p.append(text(276, 198, "非嵌入 7.75B", 11.5, INK, 700))
    p.append(line(276, 212, 474, 212, GRAY[2], 1.1))
    p.append(text(276, 232, "6T token", 9.2, BODY, 400))
    p.append(text(276, 250, "4,096 TPUv5e", 9.2, BODY, 400))
    p.append(text(276, 268, "18 基准平均 56.9", 9.2, BODY, 400))

    # card 3
    p.append(rect(500, 90, 230, 200, "#ffffff", ORANGE[2], 10))
    p.append(rect(500, 90, 230, 6, ORANGE[0], None, 3))
    p.append(text(516, 118, "Gemini recipe", 14, ORANGE[3], 700))
    p.append(text(516, 152, "256k", 23, ORANGE[3], 700))
    p.append(text(516, 172, "词表", 9.2, MUTED, 400))
    p.append(text(516, 198, "8K 上下文", 11.5, TEAL[3], 700))
    p.append(line(516, 212, 714, 212, GRAY[2], 1.1))
    p.append(text(516, 232, "RoPE · GeGLU · RMSNorm", 8.8, BODY, 400))
    p.append(text(516, 250, "SFT + RLHF", 9.2, BODY, 400))
    p.append(text(516, 268, "base + IT", 9.2, BODY, 400))

    chips = [
        (20, "2B 端侧", "MQA · 1 KV 头", BLUE),
        (260, "7B GPU/TPU", "MHA · 16 KV 头", TEAL),
        (500, "开放权重", "base + IT", ORANGE),
    ]
    for x, title, note, color in chips:
        p.append(rect(x, 312, 230, 64, color[1], color[2], 9))
        p.append(text(x + 14, 334, title, 10.5, color[3], 700))
        p.append(text(x + 14, 356, note, 10.0, INK, 700))

    p.append(rect(20, 390, 710, 26, GRAY[1], GRAY[2], 6))
    p.append(text(34, 407, "同一个 256k 词表、8K 上下文、SFT + RLHF；两个尺寸服务不同硬件", 9.4, BODY, 400))

    p.append(footer("Gemma 不是 Gemini 蒸馏，而是用 Gemini 的配方从零训练的小模型家族", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "2B 用 MQA，7B 用 MHA",
                "MQA 把 2B 的注意力压到 8.6%；MHA + 宽头维让 7B 的注意力占到 18.2%")]

    # left: two columns
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "架构对照", 10.5, INK, 700))
    p.append(rect(36, 126, 150, 214, BLUE[1], BLUE[2], 7))
    p.append(rect(200, 126, 160, 214, TEAL[1], TEAL[2], 7))
    p.append(text(50, 150, "2B", 14, BLUE[3], 700))
    p.append(text(214, 150, "7B", 14, TEAL[3], 700))
    rows = [
        ("18 层", "28 层"),
        ("d_model 2,048", "d_model 3,072"),
        ("8 头 · 1 KV 头", "16 头 · 16 KV 头"),
        ("MQA", "MHA"),
        ("FFN 16,384×2", "FFN 24,576×2"),
        ("注意力 8.6%", "注意力 18.2%"),
        ("FFN 91.4%", "FFN 81.8%"),
        ("总参数 2.51B", "总参数 8.54B"),
    ]
    for i, (a, b) in enumerate(rows):
        y = 176 + i * 20
        p.append(text(50, y, a, 8.4, BODY, 400))
        p.append(text(214, y, b, 8.4, BODY, 400))

    # right: parameter ledger
    p.append(rect(396, 90, 334, 270, "#ffffff", ORANGE[2], 10))
    p.append(text(410, 114, "参数账：名字 vs 总数", 10.5, INK, 700))
    # 2B stacked bar
    p.append(text(410, 144, "2B 总参数 2.51B", 9.2, BLUE[3], 700))
    p.append(rect(410, 152, 300, 28, BLUE[1], BLUE[2], 4))
    p.append(rect(410, 152, 62, 28, BLUE[0], BLUE[0], 4))
    p.append(text(416, 171, "嵌入 0.52B", 7.8, "#ffffff", 700))
    p.append(text(478, 171, "非嵌入 1.98B", 8.2, BLUE[3], 700))
    # 7B stacked bar
    p.append(text(410, 210, "7B 总参数 8.54B", 9.2, TEAL[3], 700))
    p.append(rect(410, 218, 300, 28, TEAL[1], TEAL[2], 4))
    p.append(rect(410, 218, 28, 28, TEAL[0], TEAL[0], 4))
    p.append(text(416, 237, "0.79", 7.6, "#ffffff", 700))
    p.append(text(444, 237, "非嵌入 7.75B", 8.2, TEAL[3], 700))
    p.append(line(410, 262, 710, 262, GRAY[2], 1.0))
    p.append(text(410, 284, "256k 词表 × d_model = 嵌入参数", 8.6, BODY, 400))
    p.append(text(410, 302, "输入/输出嵌入共享，只计一次", 8.6, BODY, 400))
    p.append(text(410, 324, "2.51B / 8.54B 是总参数；", 8.8, ORANGE[3], 700))
    p.append(text(410, 340, "2B/7B 是非嵌入参数", 8.8, ORANGE[3], 700))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "2B 的 MQA 把注意力压到 8.6%；7B 的 MHA + 宽头维把注意力做到 18.2%", 9.0, INK, 700))
    p.append(text(34, 402, "FFN 单分支 16,384/24,576，都是 8× d_model；表 1 的 32,768/49,152 是两个分支的合计", 8.4, BODY, 400))

    p.append(footer("参数分解按 Q/K/V/O 与 GeGLU 的 gate/up/down 估算；尾差是 bias 和 norm", 424))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "从 3T/6T token 到 IT 模型",
                "预训练 → SFT → RLHF → IT；两段 SFT/RLHF 都重要，formatter 是分布的一部分")]

    stages = [
        (20, "1 预训练", "2B 3T · 7B 6T", "英文 web/math/code", "256k 词表", "512 / 4,096 TPU", BLUE),
        (200, "2 SFT", "合成 + 人工", "LM-as-judge 选配比", "过滤 PII/有毒/重复", "control tokens", TEAL),
        (380, "3 RLHF", "人类偏好对", "Bradley-Terry", "novel RL algorithm", "高能力模型评委", ORANGE),
        (560, "4 IT 模型", "指令 61.2%", "安全 63.5%", "2B 45.0 / 60.1", "base + IT", PURPLE),
    ]
    for x, title, l1, l2, l3, l4, color in stages:
        width = 160 if x < 560 else 170
        p.append(rect(x, 100, width, 160, "#ffffff", color[2], 10))
        p.append(rect(x, 100, width, 6, color[0], None, 3))
        p.append(text(x + 12, 128, title, 10.2, color[3], 700))
        p.append(text(x + 12, 156, l1, 8.2, BODY, 400))
        p.append(text(x + 12, 180, l2, 8.2, BODY, 400))
        p.append(text(x + 12, 204, l3, 8.2, BODY, 400))
        p.append(text(x + 12, 228, l4, 8.2, BODY, 400))

    for x in (180, 360, 540):
        p.append(line(x, 180, x + 18, 180, GRAY[0], 1.8, marker="arrow"))

    p.append(text(20, 298, "预训练：3T/6T token；131 tCO2eq；英文为主", 8.6, BLUE[3], 600))
    p.append(text(20, 318, "SFT：英文、纯文本；LM judge 选数据配比", 8.6, TEAL[3], 600))
    p.append(text(20, 338, "RLHF：偏好数据；奖励模型；未命名的 RL 算法", 8.6, ORANGE[3], 600))
    p.append(text(20, 358, "格式化：user / model / <start_of_turn> / <end_of_turn>", 8.6, PURPLE[3], 600))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "Gemma 1.1 是正文核心结果；1.0 在附录", 9.0, INK, 700))
    p.append(text(34, 402, "两段 SFT/RLHF 都重要；formatter 不是可选项，是分布的一部分", 8.6, BODY, 400))

    p.append(footer("Gemma 的 2B/7B 都走同一条后训练流水线；差别在模型尺寸和人类偏好结果", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "Gemma 7B 的成绩单",
                "18 基准平均 56.9，高于 Mistral 7B 54.5；数学/代码是强项")]

    # left: average bars
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "18 基准平均", 10.5, INK, 700))
    rows = [
        ("Llama 2 7B", 46.9, GRAY),
        ("Llama 2 13B", 52.4, GRAY),
        ("Mistral 7B", 54.5, ORANGE),
        ("Gemma 2B", 45.0, RED),
        ("Gemma 7B", 56.9, TEAL),
    ]
    x0, x1, maxv = 130, 350, 60
    for i, (label, value, color) in enumerate(rows):
        y = 146 + i * 38
        p.append(text(28, y, label, 8.2, BODY, 600))
        p.append(rect(x0, y - 14, x1 - x0, 18, GRAY[1], None, 3))
        p.append(rect(x0, y - 14, max(3, (x1 - x0) * value / maxv), 18, color[1], color[0], 3))
        p.append(text(x0 + max(8, (x1 - x0) * value / maxv) + 5, y, f"{value}", 8.8, color[3], 700))
    p.append(text(28, 340, "简单平均，不是能力总分；跨模型口径不完全一致", 8.2, MUTED, 400))

    # right: key scores
    p.append(rect(396, 90, 334, 270, "#ffffff", TEAL[2], 10))
    p.append(text(410, 114, "7B 的关键单项", 10.5, INK, 700))
    cards = [
        ("MMLU", "64.3", BLUE),
        ("GSM8K", "46.4", TEAL),
        ("MATH", "24.3", ORANGE),
        ("HumanEval", "32.3", PURPLE),
        ("MBPP", "44.4", TEAL),
        ("人类偏好", "61.2 / 63.5", RED),
    ]
    for i, (name, value, color) in enumerate(cards):
        x = 410 + (i % 2) * 156
        y = 126 + (i // 2) * 70
        p.append(rect(x, y, 148, 60, color[1], color[2], 7))
        p.append(text(x + 12, y + 22, name, 8.4, color[3], 700))
        p.append(text(x + 12, y + 48, value, 15, color[3], 700))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "平均 56.9 vs Mistral 54.5；数学/代码领先；2B 平均 45.0", 9.0, INK, 700))
    p.append(text(34, 402, "人类偏好：1.1 IT 7B 指令 61.2%、安全 63.5%；2B 45.0% / 60.1%", 8.6, BODY, 400))

    p.append(footer("18 个基准的简单平均，不是能力总分；跨模型评测口径不完全一致", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-architecture": fig02,
        "fig03-pipeline": fig03,
        "fig04-benchmarks": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
