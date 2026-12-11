#!/usr/bin/env python3
"""Generate the five diagrams for the MT-NLG paper-reading article.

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
    w, h = 750, 540
    p = [header(w, h, "一个 530B 的稠密模型",
                "105 层 · 20,480 hidden · 128 头；参数是 GPT-3 的 3 倍，token/参数 只有 0.51")]

    # model card
    p.append(rect(48, 110, 326, 270, GRAY[1], GRID, 12))
    p.append(text(78, 168, "530B", 50, BLUE[0], 700))
    p.append(text(80, 196, "MT-NLG", 13, MUTED, 600))
    p.append(text(80, 222, "单体稠密 Transformer 解码器", 11.5, BODY, 400))
    specs = [
        ("层数", "105"),
        ("hidden", "20,480"),
        ("注意力头", "128"),
        ("上下文", "2,048"),
        ("全局 batch", "1,920"),
    ]
    y = 258
    for label, value in specs:
        p.append(text(80, y, label, 12, MUTED, 400))
        p.append(text(190, y, value, 13, INK, 700))
        y += 27

    # comparison bars
    p.append(text(420, 120, "参数规模对比", 13, INK, 700))
    bars = [
        ("GPT-3", "175B", 175, 150),
        ("Gopher", "280B", 280, 218),
        ("MT-NLG", "530B", 530, 286),
    ]
    x0, maxw = 420, 230
    for name, value, amount, y in bars:
        p.append(text(x0, y - 8, f"{name}  {value}", 10.5, MUTED, 500))
        bw = max(18, amount / 530 * maxw)
        fill = BLUE[0] if name == "MT-NLG" else GRAY[2]
        stroke = BLUE[2] if name == "MT-NLG" else None
        p.append(rect(x0, y, bw, 24, fill, stroke, 5))
    p.append(text(650, 328, "3× GPT-3 参数", 11, BLUE[0], 700))

    # bottom stats
    stats = [
        ("339B", "语料 token"),
        ("270B", "实际训练 token"),
        ("0.51", "token / 参数"),
        ("2%", "留作验证"),
    ]
    x = 48
    for value, label in stats:
        p.append(rect(x, 410, 154, 78, BLUE[1], BLUE[2], 10))
        p.append(text(x + 77, 444, value, 22, BLUE[3], 700, "middle"))
        p.append(text(x + 77, 468, label, 10.5, MUTED, 400, "middle"))
        x += 166

    p.append(footer("数据来源：论文 §2–§4；参数 × 20 字节 ≈ 10.6 TB 模型状态", 520))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 580
    p = [header(w, h, "3D 并行：一个副本 280 张 GPU",
                "8 路张量 × 35 路流水；再叠加数据并行扩到数千张 A100")]

    # grid: 5 shown rows x 8 tensor slices
    x0, y0 = 76, 148
    cw, ch, gap = 30, 34, 5
    row_labels = ["S1", "S2", "S3", "S4", "S35"]
    for r, label in enumerate(row_labels):
        y = y0 + r * (ch + gap)
        p.append(text(x0 - 12, y + 21, label, 10, MUTED, 500, "end"))
        for c in range(8):
            x = x0 + c * (cw + gap)
            fill = BLUE[0] if r == 0 else BLUE[1]
            stroke = BLUE[2]
            p.append(rect(x, y, cw, ch, fill, stroke, 4))
            color = WHITE if r == 0 else BLUE[3]
            p.append(text(x + cw / 2, y + 21, f"T{c}", 8.5, color, 600, "middle"))
        if r == 3:
            p.append(text(x0 + 8 * (cw + gap) + 4, y + 21, "…", 14, MUTED, 600))
    p.append(text(x0, y0 + 5 * (ch + gap) + 8, "每个格子 = 一张 A100；一行 = 一个流水 stage（3 层）", 10.5, MUTED, 400))

    # axis cards
    cards = [
        ("张量并行 8", "节点内 NVLink；每层都要通信，带宽最高", BLUE, 148),
        ("流水并行 35", "跨节点 IB；只传 stage 边界；1F1B 控气泡", TEAL, 260),
        ("数据并行 ×N", "副本间 all-reduce 梯度；拓扑感知映射", PURPLE, 372),
    ]
    for title, desc, color, y in cards:
        p.append(rect(420, y, 286, 82, color[1], color[2], 10))
        p.append(text(438, y + 28, title, 14, color[3], 700))
        p.append(text(438, y + 53, desc, 10.5, BODY, 400))
        if len(desc) > 27:
            p.append(text(438, y + 70, "", 10, BODY, 400))

    # formula strip
    p.append(rect(40, 470, 670, 54, GRAY[1], GRID, 8))
    p.append(text(375, 493, "8 × 35 = 280 GPU / 副本    ·    105 层 / 35 = 3 层 / stage", 13, INK, 600, "middle"))
    p.append(text(375, 514, "流水效率 = MB / (MB + PP − 1)；MB 为 stage 数的 4× / 8× 时约 81% / 90%", 10.5, MUTED, 400, "middle"))

    p.append(footer("拓扑感知：通信量大的张量并行放节点内，通信量小的流水并行跨节点", 550))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(w, h, "显存与吞吐的两笔账",
                "20 字节/参数 → 10.6 TB；激活 16.9 TB → 梯度累积后 8.8 GB")]

    # memory bars
    p.append(text(48, 112, "显存账", 14, INK, 700))
    rows = [
        ("模型状态", "10.6 TB", "权重 6 + 梯度 6 + Adam 8 = 20 B/参数", BLUE[0], 480),
        ("激活（不累积）", "16.9 TB", "batch 1,920 × 105 层 × 2,048 × 20,480 × 2B", RED[0], 480),
        ("激活（累积）", "8.8 GB", "拆成 1,920 个 micro-batch，峰值激活", GREEN[0], 16),
    ]
    y = 132
    for label, value, desc, color, bw in rows:
        p.append(text(48, y + 16, label, 11.5, BODY, 600))
        p.append(rect(150, y, bw, 26, color, None, 4))
        p.append(text(158 + bw, y + 18, value, 12, color, 700))
        p.append(text(150, y + 44, desc, 9.8, MUTED, 400))
        y += 62
    p.append(text(48, 330, "注：条形长度不代表线性比例；16.9 TB 是“每层边界都存”的上限。", 9.8, MUTED, 400))

    # throughput table
    p.append(text(48, 368, "吞吐账（batch 1,920，Selene）", 14, INK, 700))
    p.append(text(48, 392, "DGX 节点", 10.5, MUTED, 600))
    p.append(text(150, 392, "迭代时间", 10.5, MUTED, 600))
    p.append(text(260, 392, "每 GPU 吞吐（峰值 312）", 10.5, MUTED, 600))
    p.append(text(610, 392, "聚合吞吐", 10.5, MUTED, 600))
    data = [
        ("280", "60.1 s", 126, "282 PFLOPS"),
        ("350", "50.2 s", 121, "339 PFLOPS"),
        ("420", "44.4 s", 113, "380 PFLOPS"),
    ]
    y = 410
    for nodes, it, tflops, agg in data:
        p.append(text(56, y + 18, nodes, 11.5, BODY, 600))
        p.append(text(150, y + 18, it, 11.5, BODY, 400))
        p.append(rect(260, y + 2, 300, 20, GRID, None, 3))
        p.append(rect(260, y + 2, 300 * tflops / 312, 20, TEAL[0], None, 3))
        p.append(text(568, y + 17, str(tflops), 11, TEAL[3], 700))
        p.append(text(610, y + 18, agg, 11.5, BODY, 600))
        y += 38
    p.append(line(260 + 300, 406, 260 + 300, 522, RED[0], 1.2, dashed=True))
    p.append(text(560, 532, "312 = bf16 峰值", 9.5, RED[0], 400))

    p.append(footer("126 / 312 ≈ 40%；到 420 节点降到 113 / 312 ≈ 36%，但聚合吞吐仍在上升", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 620
    p = [header(w, h, "339B token 的数据管线",
                "15 个来源；Common Crawl 只留约 25%，再经分类器、去重与去污染")]

    # source chips
    sources = [
        ("Pile ×11", "160.1B"),
        ("CC 2020-50", "68.7B"),
        ("CC 2021-04", "82.6B"),
        ("RealNews", "21.9B"),
        ("CC-Stories", "5.3B"),
    ]
    x = 34
    for name, tokens in sources:
        p.append(rect(x, 104, 130, 52, GRAY[1], GRID, 8))
        p.append(text(x + 65, 126, name, 11, INK, 600, "middle"))
        p.append(text(x + 65, 145, tokens, 10.5, MUTED, 400, "middle"))
        x += 138

    # five-step pipeline
    p.append(text(34, 196, "五步清洗", 13, INK, 700))
    steps = [
        ("1", "抽取 + 语言识别", "仅约 25%", "pycld2 / jusText", BLUE),
        ("2", "fastText 分类", "90.3%", "2-gram 质量分", TEAL),
        ("3", "Pareto 过滤", "α = 3，−80%", "按质量分卡阈值", ORANGE),
        ("4", "模糊去重", "Jaccard 0.8", "MinHash + LSH", PURPLE),
        ("5", "去污染", "n-gram ±200", "切掉下游任务文本", RED),
    ]
    x = 34
    for num, title, value, desc, color in steps:
        p.append(rect(x, 214, 124, 92, color[1], color[2], 8))
        p.append(text(x + 12, 238, num, 12, color[3], 700))
        p.append(text(x + 28, 238, title, 10.5, color[3], 700))
        p.append(text(x + 12, 264, value, 12.5, color[3], 700))
        p.append(text(x + 12, 285, desc, 9.3, MUTED, 400))
        if x < 580:
            p.append(line(x + 126, 260, x + 138, 260, LINE, 1.5, marker="arrow"))
        x += 138

    # accounting
    p.append(rect(34, 330, 682, 56, BLUE[1], BLUE[2], 10))
    p.append(text(54, 356, "339B", 22, BLUE[3], 700))
    p.append(text(54, 375, "去重后语料", 9.5, MUTED, 400))
    p.append(text(160, 363, "→", 20, BLUE[0], 700))
    p.append(text(196, 356, "270B", 22, BLUE[3], 700))
    p.append(text(196, 375, "实际训练（0.8 epoch）", 9.5, MUTED, 400))
    p.append(text(390, 363, "→", 20, BLUE[0], 700))
    p.append(text(426, 356, "2%", 22, BLUE[3], 700))
    p.append(text(426, 375, "留作验证（5.5B token）", 9.5, MUTED, 400))
    p.append(text(610, 356, "15 个来源", 12, BLUE[3], 700, "middle"))
    p.append(text(610, 374, "异构 batch 混合", 9.5, MUTED, 400, "middle"))

    # top weights
    p.append(text(34, 424, "采样权重最高的 6 个来源", 12, INK, 700))
    weights = [
        ("OpenWebText2", 19.3, BLUE),
        ("CC-2021-04", 15.7, TEAL),
        ("Books3", 14.3, ORANGE),
        ("CC-2020-50", 13.0, PURPLE),
        ("Pile-CC", 9.4, GREEN),
        ("RealNews", 9.0, RED),
    ]
    y = 442
    for name, value, color in weights:
        p.append(text(34, y + 14, name, 10.5, BODY, 500))
        p.append(rect(160, y, value / 19.3 * 420, 18, color[0], None, 3))
        p.append(text(168 + value / 19.3 * 420, y + 13, f"{value}%", 10, color[3], 700))
        y += 25

    p.append(footer("小数据集多跑几遍：OpenWebText2 3.6 epoch、Wikipedia 3.2、Books3 1.5；大块 CC 只过 0.5 遍", 604))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 590
    p = [header(w, h, "一张成绩单：规模买到了什么",
                "收益不均匀；偏见仍在；上下文学习对 shot 分布敏感")]

    panels = [
        (34, "买到了", GREEN, [
            "BoolQ 零样本 78.20",
            "vs GPT-3 60.50（+17.7）",
            "",
            "HANS 少样本 73.16",
            "vs GPT-2 49.79（+23.4）",
            "",
            "HellaSWAG 零样本 80.24",
            "已超过 GPT-3 少样本 79.30",
            "",
            "LAMBADA 少样本 87.15",
            "三个设置都刷新 SOTA",
        ]),
        (266, "没买到", ORANGE, [
            "RACE-h 47.94",
            "有监督 91.40",
            "",
            "ANLI 39.60",
            "有监督 51.40",
            "",
            "WiC 58.46",
            "有监督 77.9",
            "",
            "LAMBADA 少样本",
            "只比 GPT-3 高 0.75",
        ]),
        (498, "没解决", RED, [
            "性别-职业",
            "78% 职业偏男性",
            "平均 bias score −0.77",
            "",
            "族裔-情感",
            "Black 负向词更高",
            "正向词更低",
            "",
            "上下文学习",
            "shot 分布不匹配时",
            "例子越多反而越差",
        ]),
    ]
    for x, title, color, lines in panels:
        p.append(rect(x, 104, 218, 386, color[1], color[2], 12))
        p.append(rect(x, 104, 218, 42, color[0], None, 12))
        p.append(rect(x, 132, 218, 14, color[0], None, 0))
        p.append(text(x + 109, 131, title, 15, WHITE, 700, "middle"))
        y = 174
        for item in lines:
            if not item:
                y += 8
                continue
            p.append(text(x + 16, y, item, 10.6, BODY, 400))
            y += 19

    p.append(rect(34, 510, 682, 42, GRAY[1], GRID, 8))
    p.append(text(375, 530, "270B token / 530B 参数 = 0.51 token/参数；按 Chinchilla 口径，参数跑在数据前面", 11, INK, 600, "middle"))
    p.append(text(375, 546, "8 × 35 = 280 GPU/副本；评测为 2022 年初的 zero/one/few-shot 口径", 9.8, MUTED, 400, "middle"))

    p.append(footer("有监督基线：RACE-h ALBERT 91.40、ANLI InfoBERT 51.40、WiC T5+UDG 77.9", 574))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-model-scale.svg": fig01(),
        "fig02-3d-parallel.svg": fig02(),
        "fig03-memory-throughput.svg": fig03(),
        "fig04-data-pipeline.svg": fig04(),
        "fig05-report-card.svg": fig05(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
