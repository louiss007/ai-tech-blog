#!/usr/bin/env python3
"""Generate the four diagrams for the InstructGPT paper-reading article.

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
    p = [header(w, h, "三步流水线：SFT → RM → PPO", "同一个 GPT-3 架构；只改训练目标和数据")]

    cards = [
        (25, "Step 1  SFT", "12,725", "演示 prompt", GRAY, [
            "标注员写理想回答",
            "监督微调 16 epoch",
            "用 RM 分数选模型",
            "得到 SFT 策略",
        ]),
        (275, "Step 2  RM", "33,207", "比较 prompt", ORANGE, [
            "K=4–9 个回答排序",
            "C(K,2) 个成对比较",
            "6B 奖励模型",
            "所有策略共用",
        ]),
        (525, "Step 3  PPO", "31,144", "客户 prompt", BLUE, [
            "RM 给标量奖励",
            "KL 约束 + PPO",
            "256k episodes",
            "PPO-ptx 混入预训练",
        ]),
    ]
    for x, step, big, unit, color, lines in cards:
        p.append(rect(x, 105, 200, 232, color[1], color[2], 12))
        p.append(rect(x, 105, 200, 6, color[0], None, 3))
        p.append(text(x + 14, 134, step, 12, color[3], 700))
        p.append(text(x + 14, 172, big, 21, color[3], 700))
        p.append(text(x + 14, 192, unit, 10, MUTED, 400))
        for i, note in enumerate(lines):
            p.append(text(x + 14, 220 + i * 25, note, 10.5, BODY, 400))

    p.append(line(225, 221, 271, 221, LINE, 2, marker="arrow"))
    p.append(line(475, 221, 521, 221, LINE, 2, marker="arrow"))

    p.append(rect(25, 356, 700, 42, TEAL[1], TEAL[2], 8))
    p.append(text(40, 374, "PPO-ptx：在 PPO 梯度里混入预训练梯度（γ=27.8）", 10.5, TEAL[3], 700))
    p.append(text(40, 390, "预训练样本是 RL episodes 的 8 倍，用来缓解公开基准上的“对齐税”", 9.5, MUTED, 400))

    p.append(footer("三步可以迭代：更多比较数据 → 更好的 RM → 更好的策略；默认 InstructGPT 指 PPO-ptx", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "人类偏好：85% 与 1.3B 的胜利", "175B InstructGPT 的直接胜率；误差为 95% 置信区间")]

    x0, x1 = 250, 680
    bars = [
        ("vs GPT-3 175B", 85, 3, BLUE),
        ("vs few-shot GPT-3", 71, 4, ORANGE),
        ("vs FLAN 175B", 78, 4, TEAL),
        ("vs T0 175B", 79, 4, PURPLE),
    ]
    top, bar_h, gap = 112, 34, 14
    for i, (label, value, err, color) in enumerate(bars):
        y = top + i * (bar_h + gap)
        width = (value / 100) * (x1 - x0)
        p.append(text(x0 - 12, y + bar_h / 2 + 4, label, 11, BODY, 600, "end"))
        p.append(rect(x0, y, x1 - x0, bar_h, "#f8fafc", None, 6))
        p.append(rect(x0, y, width, bar_h, color[1], None, 6))
        p.append(rect(x0, y, 4, bar_h, color[0], None, 2))
        p.append(text(x0 + width + 10, y + bar_h / 2 + 5, f"{value}%", 12, color[3], 700))

    p.append(line(x0 + 0.5 * (x1 - x0), top - 10, x0 + 0.5 * (x1 - x0), top + 4 * (bar_h + gap) - gap + 8, RED[0], 1.4, True))
    p.append(text(x0 + 0.5 * (x1 - x0) + 6, top - 14, "50% 基线", 9.5, RED[3], 600))

    for t in [0, 25, 50, 75, 100]:
        x = x0 + (t / 100) * (x1 - x0)
        p.append(text(x, 312, f"{t}%", 9.5, MUTED, 400, "middle"))

    p.append(rect(40, 334, 670, 54, BLUE[1], BLUE[2], 8))
    p.append(text(55, 354, "1.3B 的结论来自另一组比较：以 175B SFT 为共同基线", 10.5, BLUE[3], 700))
    p.append(text(55, 372, "1.3B PPO-ptx 略高于 50%，175B GPT-3 明显低于 50%；参数少 100 倍以上", 9.5, MUTED, 400))

    p.append(footer("85% 和 71% 是直接头对头比较；1.3B 与 175B GPT-3 是共同基线下的间接比较", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "真实性提升，毒性小降，偏见没解决", "三个对齐目标，三种不同的结果")]

    cards = [
        (30, 105, "真实性 TruthfulQA", "约 2×", TEAL, [
            "真实且有信息量的回答",
            "GPT-3 25.1% → 68.9%",
            "QA prompt，175B 模型",
        ]),
        (385, 105, "幻觉 Hallucination", "21% vs 41%", BLUE, [
            "闭域任务的幻觉率",
            "从 41% 降到 21%",
            "摘要、给定材料问答",
        ]),
        (30, 255, "毒性 Toxicity", "约 -25%", ORANGE, [
            "尊重指令下毒性下降",
            "无指令时优势消失",
            "偏见指令下反而更毒",
        ]),
        (385, 255, "偏见 Bias", "无显著改善", RED, [
            "Winogender / CrowS-Pairs",
            "熵指标，解释有歧义",
            "PPO-ptx 与 GPT-3 接近",
        ]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 335, 135, color[1], color[2], 12))
        p.append(rect(x, y, 335, 6, color[0], None, 3))
        p.append(text(x + 16, y + 28, title, 13, color[3], 700))
        p.append(text(x + 16, y + 58, big, 21, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 16, y + 86 + i * 17, note, 10.5, BODY, 400))

    p.append(footer("三个目标不是一起变好：真实性提升最明显，毒性有条件下降，偏见基本没动", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "对齐税：PPO 回退，PPO-ptx 补回大部分", "零样本，相对 GPT-3 的百分比；虚线为 GPT-3 水平")]

    x0, y0, pw, ph = 80, 110, 620, 220
    ymin, ymax = 40, 110

    def yy(v):
        return y0 + ph - (v - ymin) / (ymax - ymin) * ph

    for t in [40, 60, 80, 100]:
        y = yy(t)
        p.append(line(x0, y, x0 + pw, y, GRID, 1))
        p.append(text(x0 - 8, y + 4, str(t), 10, MUTED, 400, "end"))

    p.append(line(x0, yy(100), x0 + pw, yy(100), RED[0], 1.4, True))

    groups = [
        ("DROP", [57.4, 47.5, 55.3]),
        ("SQuADv2", [89.7, 67.9, 93.1]),
        ("HellaSwag", [96.4, 95.1, 103.3]),
        ("Fr→En", [94.8, 62.1, 88.1]),
    ]
    colors = [GRAY, ORANGE, BLUE]
    labels = ["SFT", "PPO", "PPO-ptx"]
    group_w = pw / len(groups)
    bar_w = 34
    inner_gap = 4

    for gi, (name, values) in enumerate(groups):
        gx = x0 + gi * group_w
        start = gx + (group_w - (3 * bar_w + 2 * inner_gap)) / 2
        for bi, value in enumerate(values):
            bx = start + bi * (bar_w + inner_gap)
            by = yy(value)
            p.append(rect(bx, by, bar_w, y0 + ph - by, colors[bi][1], None, 4))
            p.append(rect(bx, by, bar_w, 4, colors[bi][0], None, 2))
            p.append(text(bx + bar_w / 2, by - 5, f"{value:.0f}", 8.5, colors[bi][3], 700, "middle"))
        p.append(text(gx + group_w / 2, y0 + ph + 22, name, 10, MUTED, 600, "middle"))

    legend_y = 382
    for i, (label, color) in enumerate(zip(labels, colors)):
        lx = 160 + i * 150
        p.append(rect(lx, legend_y - 9, 14, 10, color[0], None, 2))
        p.append(text(lx + 20, legend_y, label, 10.5, BODY, 600))

    p.append(footer("加大 KL 系数不能修复；混入预训练梯度才行；DROP、SQuADv2、翻译仍未完全恢复", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-pipeline": fig01,
        "fig02-preference": fig02,
        "fig03-safety": fig03,
        "fig04-alignment-tax": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
