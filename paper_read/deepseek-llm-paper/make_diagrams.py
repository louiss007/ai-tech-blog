#!/usr/bin/env python3
"""Generate the four diagrams for the DeepSeek LLM paper-reading article.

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


def circle(cx, cy, r, fill, stroke=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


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
    p = [header(w, h, "DeepSeek LLM 的位置", "7B / 67B，2T 中英 token，Scaling Law 指导的从头训练")]

    p.append(text(20, 100, "时间线：2024 年 1 月的起点，后面是 V2 / V3 / R1", 10.8, INK, 700))
    p.append(line(40, 126, 710, 126, LINE, 2))

    nodes = [
        (80, "2023-07", "LLaMA-2 70B", BLUE, False),
        (225, "2024-01", "DeepSeek LLM", ORANGE, False),
        (390, "2024-05", "DeepSeek-V2", GRAY, True),
        (545, "2024-12", "DeepSeek-V3", GRAY, True),
        (685, "2025-01", "DeepSeek-R1", GRAY, True),
    ]
    for cx, date, name, color, dashed in nodes:
        p.append(circle(cx, 126, 6, "#ffffff", color[0]))
        p.append(circle(cx, 126, 3.2, color[0]))
        p.append(text(cx, 148, date, 8.0, MUTED, 500, "middle"))
        p.append(text(cx, 164, name, 8.6, color[3], 700, "middle"))

    p.append(text(20, 196, "两个尺寸：单卡与多卡，各训 2.0T token", 10.8, INK, 700))

    cards = [
        (
            20, "DeepSeek LLM 7B", "单卡 / 端侧", BLUE,
            ["30 层 · d_model 4,096", "32 query / 32 KV · MHA", "2.0T token · lr 4.2e-4"],
        ),
        (
            385, "DeepSeek LLM 67B", "多卡 / 旗舰", TEAL,
            ["95 层 · d_model 8,192", "64 query / 8 KV · GQA", "2.0T token · lr 3.2e-4"],
        ),
    ]
    for x, name, tag, color, notes in cards:
        p.append(rect(x, 206, 345, 94, color[1], color[2], 10))
        p.append(rect(x, 206, 345, 5, color[0], None, 3))
        p.append(text(x + 14, 230, name, 11.5, color[3], 700))
        p.append(text(x + 272, 230, tag, 8.2, MUTED, 400, "end"))
        for i, note in enumerate(notes):
            p.append(text(x + 14, 252 + i * 15, note, 8.4, BODY, 400))

    p.append(text(20, 326, "三个关键数字", 10.8, INK, 700))
    stats = [
        (20, "2.0T", "7B 与 67B 同预算", BLUE),
        (255, "100,015", "词表实际大小；配置 102,400", ORANGE),
        (490, "a=0.5243 / b=0.4757", "模型 / 数据配比几乎对半", PURPLE),
    ]
    for x, big, note, color in stats:
        p.append(rect(x, 336, 220, 50, color[1], color[2], 8))
        p.append(text(x + 12, 358, big, 12.5, color[3], 700))
        p.append(text(x + 12, 376, note, 7.6, MUTED, 400))

    p.append(footer("67B 在代码、数学、推理和中文上领先 LLaMA-2 70B；英文阅读理解并非全胜", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "Scaling Law 四步", "先调超参数，再用 M 表示模型规模，最后把数据质量纳入配比")]

    boxes = [
        (
            20, 96, "① 超参数：先找近优点",
            ["B_opt = 0.2920 · C^0.3271", "lr_opt = 0.3118 · C^-0.1250", "近优带很宽，选参不难"], BLUE,
        ),
        (
            385, 96, "② IsoFLOP：拟合配比",
            ["8 个预算：1e17 → 3e20", "每个预算约 10 组配比", "100M token 验证集 · BPB"], TEAL,
        ),
        (
            20, 222, "③ 用 M 替代 N",
            ["M = 72·n_layer·d² + 12·n_layer·d·l_seq", "C = M · D", "6N1 / 6N2 小模型误差可达 50%"], ORANGE,
        ),
        (
            385, 222, "④ 数据质量改变配比",
            ["质量↑ → a↑、b↓", "更多算力给模型，而不是数据", "早期 0.450/0.550 → 当前 0.524/0.476"], PURPLE,
        ),
    ]
    for x, y, title, notes, color in boxes:
        p.append(rect(x, y, 345, 108, color[1], color[2], 10))
        p.append(rect(x, y, 345, 5, color[0], None, 3))
        p.append(text(x + 14, y + 24, title, 10.2, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 14, y + 46 + i * 16, note, 8.0, BODY, 400))

    p.append(rect(20, 344, 710, 62, GRAY[1], GRAY[2], 9))
    p.append(text(34, 362, "拟合结果", 9.8, INK, 700))
    p.append(text(34, 380, "M_opt = 0.1715 · C^0.5243；D_opt = 5.8316 · C^0.4757", 8.8, BODY, 600))
    p.append(text(34, 396, "a = 0.5243, b = 0.4757；指数几乎对半开", 8.4, BODY, 500))
    p.append(text(560, 380, "预测约 1000× 算力", 8.2, MUTED, 400))
    p.append(text(560, 396, "7B / 67B 落在曲线上", 7.8, MUTED, 400))

    p.append(footer("M 比 6N 更准：它把注意力 FLOPs 算进去，但不含词表计算", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "对齐：1.5M 指令 → SFT → DPO", "没有 RM / PPO；7B 两阶段，67B 一阶段")]

    p.append(rect(20, 96, 710, 74, BLUE[1], BLUE[2], 10))
    p.append(text(34, 118, "数据：约 150 万条指令，中英双语", 10.2, BLUE[3], 700))
    p.append(text(34, 138, "Helpful 120 万：31.2% 通用语言 / 46.6% 数学 / 22.2% 代码", 8.2, BODY, 400))
    p.append(text(34, 156, "Safety 30 万：覆盖各类敏感话题", 8.2, BODY, 400))
    p.append(text(580, 118, "数学 + 代码 = 68.8%", 8.0, MUTED, 600, "end"))

    stages = [
        (20, "SFT", ["7B：4 epoch · lr 1e-5", "67B：2 epoch · lr 5e-6", "67B 过拟合更明显"], TEAL),
        (265, "DPO", ["1 epoch · lr 5e-6", "batch 512 · warmup+cosine", "helpfulness + harmlessness"], ORANGE),
        (510, "Chat", ["AlignBench 6.69", "MT-Bench 8.76", "超过 GPT-3.5"], PURPLE),
    ]
    for x, name, notes, color in stages:
        p.append(rect(x, 196, 220, 94, color[1], color[2], 10))
        p.append(rect(x, 196, 220, 5, color[0], None, 3))
        p.append(text(x + 14, 220, name, 12, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 14, 242 + i * 16, note, 8.0, BODY, 400))
    for x in (242, 487):
        p.append(line(x, 243, x + 20, 243, LINE, 2, marker="arrow"))

    p.append(rect(20, 306, 710, 80, GRAY[1], GRAY[2], 10))
    p.append(text(34, 328, "7B 两阶段：Stage 1 全量 → Stage 2 去掉数学/代码", 9.8, INK, 700))
    p.append(text(34, 348, "重复率 2.0% → 1.4%；IFEval 38.0 → 41.2；HumanEval 48.2 → 48.2；GSM8K 63.9 → 63.0", 8.4, BODY, 500))
    p.append(text(34, 368, "67B 一阶段：Stage 1 后重复率已低于 1%，第二阶段反而伤分", 8.0, MUTED, 400))

    p.append(footer("SFT 学格式，DPO 学偏好；DPO 提升开放对话，MATH / HumanEval 略降", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "能力地图：基座、Chat、开放与 held-out", "数字来自不同表、不同 shot 设置，不能跨表直接比较")]

    cards = [
        (20, 92, "67B 基座", "71.3", BLUE, ["MMLU", "HumanEval 42.7", "GSM8K 63.4", "MATH 18.7"]),
        (265, 92, "67B Chat", "84.1", TEAL, ["GSM8K", "HumanEval 73.8", "MATH 32.6", "MMLU 71.1"]),
        (510, 92, "AlignBench", "6.69", ORANGE, ["Chat-DPO 总分", "Chat 6.43", "GPT-3.5 6.08", "GPT-4 8.01"]),
        (20, 226, "MT-Bench", "8.76", PURPLE, ["Chat-DPO 均分", "Chat 8.35", "GPT-3.5 8.39", "GPT-4 9.26"]),
        (265, 226, "Held-out", "17.5", RED, ["LeetCode", "匈牙利 58", "IFEval 55.5", "GPT-4 48.4 / 68 / 79.3"]),
        (510, 226, "安全", "97.8", GRAY, ["Do-Not-Answer", "内部 95.7%", "ChatGPT 97.7", "GPT-4 96.5"]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 118, color[1], color[2], 11))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 12, y + 26, title, 9.6, color[3], 700))
        p.append(text(x + 12, y + 56, big, 19, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 12, y + 76 + i * 11, note, 7.6, BODY, 400))

    p.append(rect(20, 358, 710, 30, GRAY[1], GRAY[2], 8))
    p.append(text(36, 377, "读法：67B 在代码/数学/中文领先；开放对话超过 GPT-3.5；held-out 仍离 GPT-4 很远", 7.9, BODY, 400))

    p.append(footer("基座 / Chat / 开放 / held-out 来自不同表；中文 benchmark 有主场优势", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-position": fig01,
        "fig02-scaling": fig02,
        "fig03-alignment": fig03,
        "fig04-capability": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
