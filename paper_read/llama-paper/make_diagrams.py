#!/usr/bin/env python3
"""Generate the four diagrams for the LLaMA paper-reading article.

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
    p = [header(w, h, "训练算力最优 ≠ 推理成本最优", "Chinchilla 优化训练 FLOPs；LLaMA 优化部署后的推理预算")]

    cards = [
        (30, 105, 335, "Chinchilla 视角", "10B × 200B", "约 20 token / 参数", GRAY, [
            "固定训练算力",
            "选验证损失最低的模型",
            "不考虑推理成本",
        ]),
        (385, 105, 335, "LLaMA 视角", "7B × 1T", "约 143 token / 参数", BLUE, [
            "固定推理预算",
            "选推理最快的模型",
            "小模型 + 更多 token",
        ]),
    ]
    for x, y, cw, title, big, sub, color, lines in cards:
        p.append(rect(x, y, cw, 160, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 18, y + 30, title, 13, color[3], 700))
        p.append(text(x + 18, y + 68, big, 25, color[3], 700))
        p.append(text(x + 18, y + 94, sub, 11.5, BODY, 600))
        for i, note in enumerate(lines):
            p.append(text(x + 18, y + 120 + i * 18, note, 10.5, BODY, 400))

    # token-per-parameter strip
    p.append(rect(30, 288, 690, 88, "#f8fafc", "#e2e8f0", 10))
    p.append(text(48, 312, "token / 参数：越小，训练得越“过度”", 11.5, INK, 700))
    pills = [
        (48, "7B", "143"),
        (210, "13B", "77"),
        (372, "33B", "42"),
        (534, "65B", "21.5"),
    ]
    for x, name, value in pills:
        p.append(rect(x, 326, 140, 36, BLUE[1], BLUE[2], 7))
        p.append(text(x + 12, 349, name, 10.5, MUTED, 600))
        p.append(text(x + 128, 350, value, 16, BLUE[3], 700, "end"))

    p.append(footer("训练成本一次性；推理成本随请求量重复发生，长期服务时小模型更划算", 422))
    return "".join(p)


DATA = [
    ("CommonCrawl", 67.0, 1.10, BLUE),
    ("C4", 15.0, 1.06, BLUE),
    ("GitHub", 4.5, 0.64, TEAL),
    ("Wikipedia", 4.5, 2.45, TEAL),
    ("Gutenberg + Books3", 4.5, 2.23, TEAL),
    ("ArXiv", 2.5, 1.06, ORANGE),
    ("StackExchange", 2.0, 1.03, ORANGE),
]


def fig02():
    w, h = 750, 430
    p = [header(w, h, "1.4T token 的公开数据配方", "按 1.4T token 训练统计；1T token 训练保持相同采样比例")]

    p.append(text(30, 104, "数据源", 10.5, MUTED, 600))
    p.append(text(484, 104, "采样比例", 10.5, MUTED, 600))
    p.append(text(720, 104, "轮数", 10.5, MUTED, 600, "end"))

    x0, bar_max = 170, 300
    y0, step, bh = 116, 36, 20
    for i, (name, pct, epochs, color) in enumerate(DATA):
        y = y0 + i * step
        p.append(text(30, y + 15, name, 11.5, BODY, 600))
        p.append(rect(x0, y, bar_max, bh, "#f1f5f9", None, 4))
        p.append(rect(x0, y, bar_max * pct / 67.0, bh, color[0], None, 4))
        p.append(text(x0 + bar_max + 14, y + 15, f"{pct:.1f}%", 11, color[3], 700))
        p.append(text(720, y + 15, f"{epochs:.2f}×", 11, MUTED, 600, "end"))

    p.append(footer("CommonCrawl 占 67%，但只过 1.10 遍；Wikipedia 只占 4.5%，却过 2.45 遍", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "能力地图：小模型赢在哪，输在哪", "LLaMA-65B/13B 与同代大模型对比；数字来自论文表 3–9")]

    cards = [
        (30, 105, "常识推理", "HellaSwag 84.2", TEAL, [
            "PaLM-540B 83.4",
            "65B 在多数常识任务上追平",
            "SIQA 波动大，慎读",
        ]),
        (265, 105, "闭卷问答", "NQ 13B 31.9", TEAL, [
            "GPT-3 175B 29.9（64-shot）",
            "13B 可在单张 V100 上跑",
            "TriviaQA 65B 73.0",
        ]),
        (500, 105, "阅读理解", "RACE-high 51.6", TEAL, [
            "PaLM-540B 49.1",
            "RACE-middle 67.9 vs 68.1",
            "65B 基本持平",
        ]),
        (30, 250, "数学", "GSM8k 50.9", ORANGE, [
            "Minerva-62B 52.4",
            "+maj 69.7 vs 68.5",
            "MATH 10.6 vs 27.6",
        ]),
        (265, 250, "代码", "HumanEval 23.7", ORANGE, [
            "PaLM-540B 26.2",
            "MBPP 37.7 vs 36.8",
            "13B 超过 LaMDA-137B",
        ]),
        (500, 250, "MMLU", "MMLU 63.4", RED, [
            "Chinchilla-70B 67.5",
            "PaLM-540B 69.3",
            "书籍数据少 177GB vs 2TB",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 125, color[1], color[2], 12))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 14, y + 27, title, 12, color[3], 700))
        p.append(text(x + 14, y + 55, big, 18, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 77 + i * 16, note, 9.6, BODY, 400))

    p.append(footer("绿色：追平或超过大模型；橙色：明显落后；红色：知识广度差距最大", 422))
    return "".join(p)


CARBON = [
    ("LLaMA-7B", 36, 14, BLUE),
    ("LLaMA-13B", 59, 23, BLUE),
    ("LLaMA-33B", 233, 90, BLUE),
    ("LLaMA-65B", 449, 173, BLUE),
    ("OPT-175B", 356, 137, GRAY),
    ("BLOOM-175B", 475, 183, GRAY),
]


def fig04():
    w, h = 750, 430
    p = [header(w, h, "训练能耗与碳排放：同一口径估算", "PUE 1.1；A100-80GB 400W；美国平均电网 0.385 kg CO2/kWh")]

    x0, bar_max, max_mwh = 150, 430, 500
    y0, step, bh = 112, 36, 20
    for mwh in [0, 100, 200, 300, 400, 500]:
        x = x0 + bar_max * mwh / max_mwh
        p.append(line(x, 100, x, 354, GRID, 1))
        p.append(text(x, 374, str(mwh), 9.5, MUTED, 400, "middle"))
    p.append(text(x0 + bar_max / 2, 394, "MWh", 10, MUTED, 400, "middle"))

    for i, (name, mwh, tons, color) in enumerate(CARBON):
        y = y0 + i * step
        p.append(text(30, y + 15, name, 11.5, BODY, 600))
        p.append(rect(x0, y, bar_max, bh, "#f1f5f9", None, 4))
        p.append(rect(x0, y, bar_max * mwh / max_mwh, bh, color[0], None, 4))
        p.append(text(x0 + bar_max * mwh / max_mwh + 8, y + 15, f"{mwh} MWh / {tons} t", 10, color[3], 700))

    p.append(footer("65B 的 173 吨与 OPT-175B 的 137 吨同一量级；但 65B 参数量只有 OPT-175B 的 37%", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-budget": fig01,
        "fig02-data": fig02,
        "fig03-capabilities": fig03,
        "fig04-carbon": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
