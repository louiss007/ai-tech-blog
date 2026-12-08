#!/usr/bin/env python3
"""Generate the five diagrams for the FLAN paper-reading article.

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
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 560
    p = [header(w, h, "三种范式：为什么要在训练时教模型读指令",
                "Pretrain–finetune 每个任务一个模型；Prompting 不改模型；Instruction tuning 用一个模型泛化到新任务")]

    cards = [
        (15, BLUE, "A · Pretrain–finetune",
         ["Pretrained LM", "Finetune on task A", "Inference on task A"],
         "每个任务一个模型，需要大量标注"),
        (258, ORANGE, "B · Prompting",
         ["Pretrained LM", "Few-shot 示例 / prompt engineering", "Inference on task A"],
         "一个模型，靠 prompt 适配任务"),
        (501, TEAL, "C · Instruction tuning",
         ["Pretrained LM", "Instruction-tune on many tasks", "Inference on task A / 未见任务"],
         "一个模型，学会跟随指令"),
    ]

    for x, color, label, boxes, note in cards:
        p.append(rect(x, 100, 233, 386, "#ffffff", color[2], 12))
        p.append(rect(x, 100, 233, 7, color[0], None, 3))
        p.append(text(x + 16, 132, label, 13.5, color[3], 700))
        ys = [152, 240, 328]
        for by, content in zip(ys, boxes):
            p.append(rect(x + 14, by, 205, 58, color[1], color[2], 8))
            # wrap at most two lines manually
            if content == "Instruction-tune on many tasks":
                p.append(text(x + 24, by + 25, "Instruction-tune", 11, color[3], 600))
                p.append(text(x + 24, by + 43, "on many tasks B, C, D, …", 11, color[3], 600))
            elif content == "Few-shot 示例 / prompt engineering":
                p.append(text(x + 24, by + 25, "Few-shot 示例 /", 11, color[3], 600))
                p.append(text(x + 24, by + 43, "prompt engineering", 11, color[3], 600))
            elif content == "Inference on task A / 未见任务":
                p.append(text(x + 24, by + 25, "Inference on task A", 11, color[3], 600))
                p.append(text(x + 24, by + 43, "或未见任务簇", 11, color[3], 600))
            else:
                p.append(text(x + 24, by + 34, content, 11, color[3], 600))
        for y1, y2 in ((210, 240), (298, 328)):
            p.append(line(x + 116, y1, x + 116, y2, color[0], 2, marker="arrow"))
        p.append(text(x + 16, 430, note, 9.2, MUTED, 400))
        p.append(text(x + 16, 452, "监督信号：任务 A 的标注" if x == 15 else
                      ("监督信号：无（只改输入）" if x == 258 else "监督信号：多任务指令"), 9.2, MUTED, 400))
        p.append(text(x + 16, 474, "推理时示例：不需要" if x == 15 else
                      ("推理时示例：需要几条" if x == 258 else "推理时示例：不需要"), 9.2, MUTED, 400))

    p.append(footer("FLAN 走的是 C：训练时见大量任务描述，推理时零样本迁移到没见过的任务簇。", 536))
    return "".join(p)


def fig02():
    w, h = 750, 520
    p = [header(w, h, "指令微调流水线：62 个数据集如何变成 FLAN",
                "先按任务簇组织，再给每个数据集写 10 个自然语言模板，混合采样后微调 137B 基座")]

    row1 = [
        (20, "62 个数据集", ["TensorFlow Datasets", "NLU + NLG 混合"]),
        (270, "12 个任务簇", ["NLI / 阅读理解 / 翻译…", "同簇任务类型相同"]),
        (520, "每数据集 10 个模板", ["自然语言指令", "最多 3 个“反过来”"]),
    ]
    row2 = [
        (20, "混合采样", ["每数据集 ≤ 30k 样本", "mixing rate max 3k"]),
        (270, "指令微调", ["30k steps / 8,192 token", "Adafactor 3e-5 / 60 TPUv3-h"]),
        (520, "FLAN 137B", ["零样本推理", "目标：未见任务簇"]),
    ]

    for x, title, details in row1:
        p.append(rect(x, 104, 210, 104, BLUE[1], BLUE[2], 10))
        p.append(text(x + 16, 130, title, 12.5, BLUE[3], 700))
        p.append(text(x + 16, 154, details[0], 9.2, BODY, 400))
        p.append(text(x + 16, 174, details[1], 9.2, BODY, 400))
        p.append(text(x + 16, 194, "① 组织" if x == 20 else ("② 分组" if x == 270 else "③ 改写"), 8.5, MUTED, 400))
    p.append(line(230, 156, 264, 156, LINE, 2, marker="arrow"))
    p.append(line(480, 156, 514, 156, LINE, 2, marker="arrow"))

    # serpentine from templates (right) to mix (left)
    p.append(polyline([(625, 208), (625, 246), (125, 246), (125, 292)], PURPLE[0], 2, dashed=True, marker="arrow-purple"))
    p.append(text(375, 238, "把不同数据集、不同模板的样本混在一起", 8.8, PURPLE[3], 600, "middle"))

    for x, title, details in row2:
        p.append(rect(x, 296, 210, 110, TEAL[1] if x != 520 else GREEN[1],
                      TEAL[2] if x != 520 else GREEN[2], 10))
        color = TEAL[3] if x != 520 else GREEN[3]
        p.append(text(x + 16, 322, title, 12.5, color, 700))
        p.append(text(x + 16, 346, details[0], 9.2, BODY, 400))
        p.append(text(x + 16, 366, details[1], 9.2, BODY, 400))
        p.append(text(x + 16, 392, "④ 采样" if x == 20 else ("⑤ 训练" if x == 270 else "⑥ 产出"), 8.5, MUTED, 400))
    p.append(line(230, 350, 264, 350, LINE, 2, marker="arrow"))
    p.append(line(480, 350, 514, 350, LINE, 2, marker="arrow"))

    p.append(rect(20, 432, 710, 40, GRAY[1], GRAY[2], 8))
    p.append(text(32, 457, "关键配比：任务簇多样性 > 每簇数据集数量 > 每数据集模板数量；后文消融会给出三者的量级。", 9.4, BODY, 400))
    p.append(footer("额外训练步数不到预训练的 2%；真正的成本在 137B 的推理服务。", 500))
    return "".join(p)


def fig03():
    w, h = 750, 590
    p = [header(w, h, "任务簇留出：零样本到底“零”在哪",
                "每次留出一个完整任务簇做评测，用其余 11 个簇做指令微调；每个留出簇对应一个独立 checkpoint")]

    chips = [
        ("NLI", True), ("阅读理解", False), ("常识推理", False), ("情感分析", False),
        ("闭卷问答", False), ("释义识别", False), ("指代消解", False), ("阅读理解 + 常识", False),
        ("摘要", False), ("翻译", False), ("结构化转文本", False), ("其他", False),
    ]
    x0, y0, cw, ch, gx, gy = 22, 100, 168, 38, 8, 8
    for i, (name, held) in enumerate(chips):
        col, row = i % 4, i // 4
        x = x0 + col * (cw + gx)
        y = y0 + row * (ch + gy)
        fill = RED[1] if held else BLUE[1]
        stroke = RED[2] if held else BLUE[2]
        p.append(rect(x, y, cw, ch, fill, stroke, 7))
        p.append(text(x + cw / 2, y + 24, name, 10.5, RED[3] if held else BLUE[3], 600, "middle"))
        if held:
            p.append(text(x + cw - 8, y + 12, "留出", 7.5, RED[0], 700, "middle"))

    # legend
    p.append(rect(500, 82, 10, 10, RED[1], RED[2], 2))
    p.append(text(516, 91, "留出评测", 8.5, RED[3], 400))
    p.append(rect(585, 82, 10, 10, BLUE[1], BLUE[2], 2))
    p.append(text(601, 91, "参与指令微调", 8.5, BLUE[3], 400))

    # arrow down
    p.append(line(375, 240, 375, 262, LINE, 2, marker="arrow"))
    p.append(text(388, 254, "每个要评测的簇留出一次 → 一个独立 checkpoint", 9.2, MUTED, 400))

    # checkpoint cards
    cards = [
        ("留出 NLI", "用其余 11 簇训练", "→ 在 NLI 上零样本评测"),
        ("留出翻译", "用其余 11 簇训练", "→ 在翻译上零样本评测"),
        ("…", "按需留出", "→ 主文 7 个 + 附录 3 个"),
    ]
    for i, (a, b, c) in enumerate(cards):
        x = 22 + i * 242
        p.append(rect(x, 274, 226, 92, "#ffffff", GRAY[2], 10))
        p.append(text(x + 14, 300, a, 11.5, INK, 700))
        p.append(text(x + 14, 322, b, 9, BODY, 400))
        p.append(text(x + 14, 344, c, 9, BODY, 400))

    # bottom rule box
    p.append(rect(22, 392, 706, 116, ORANGE[1], ORANGE[2], 10))
    p.append(text(38, 418, "这意味着什么", 12, ORANGE[3], 700))
    p.append(text(38, 442, "论文里的 FLAN 是一组模型，不是单一模型：评哪个簇，就用没见过该簇的 checkpoint。", 9.2, BODY, 400))
    p.append(text(38, 462, "它保证的是“任务类型层面”的泛化，不是“任意新任务”的泛化；簇的边界由人划定。", 9.2, BODY, 400))
    p.append(text(38, 482, "实际部署通常用所有簇训练一个模型；那时“零样本”已不再是严格的留出评测。", 9.2, BODY, 400))

    p.append(footer("论文还处理了相邻簇的泄漏：评 NLI 时也去掉释义；评阅读理解/常识时去掉“阅读理解 + 常识”。", 548))
    return "".join(p)


def fig04():
    w, h = 750, 490
    p = [header(w, h, "三个任务大类：零样本 FLAN 的位置",
                "柱状图是各数据集的平均；右上角 20/25 是 best-dev 模板口径")]

    x0, x1 = 90, 700
    y0, y1 = 130, 390
    yv = lambda v: y1 - (y1 - y0) * v / 100
    for tick in (0, 25, 50, 75, 100):
        p.append(line(x0, yv(tick), x1, yv(tick), GRID, 1))
        p.append(text(x0 - 10, yv(tick) + 3, str(tick), 8.5, MUTED, 400, "end"))

    groups = [
        ("NLI", [42.9, 53.2, 56.2]),
        ("阅读理解", [63.7, 72.6, 77.4]),
        ("闭卷问答", [49.8, 55.7, 56.6]),
    ]
    colors = [GRAY[0], ORANGE[0], BLUE[0]]
    centers = [190, 395, 600]
    bw, gap = 46, 7
    for (name, values), cx in zip(groups, centers):
        start = cx - (3 * bw + 2 * gap) / 2
        for j, (v, color) in enumerate(zip(values, colors)):
            bx = start + j * (bw + gap)
            p.append(rect(bx, yv(v), bw, y1 - yv(v), color, None, 3))
            p.append(text(bx + bw / 2, yv(v) - 7, f"{v:.1f}", 8.8, color, 700, "middle"))
        p.append(text(cx, y1 + 24, name, 11, INK, 600, "middle"))

    # legend
    p.append(rect(150, 88, 10, 10, GRAY[0], None, 2))
    p.append(text(166, 97, "GPT-3 zero-shot", 8.5, MUTED, 400))
    p.append(rect(290, 88, 10, 10, ORANGE[0], None, 2))
    p.append(text(306, 97, "GPT-3 few-shot", 8.5, ORANGE[3], 400))
    p.append(rect(425, 88, 10, 10, BLUE[0], None, 2))
    p.append(text(441, 97, "FLAN zero-shot", 8.5, BLUE[3], 400))

    p.append(text(735, 108, "20 / 25", 16, GREEN[0], 700, "end"))
    p.append(text(735, 124, "best-dev 口径", 7.2, MUTED, 400, "end"))
    p.append(footer("NLI：42.9 / 53.2 / 56.2；阅读理解：63.7 / 72.6 / 77.4；闭卷问答：49.8 / 55.7 / 56.6。", 462))
    return "".join(p)


def fig05():
    w, h = 750, 700
    p = [header(w, h, "三个消融：任务、指令、规模",
                "任务簇越多越好；去掉指令会显著掉分；规模不够时指令微调反而有害")]

    # Panel A: clusters
    ax0, ax1, ay0, ay1 = 70, 355, 140, 310
    p.append(rect(20, 96, 350, 250, "#ffffff", GRAY[2], 10))
    p.append(text(36, 120, "A · 任务簇数量", 12, INK, 700))
    av = lambda v: ay1 - (ay1 - ay0) * (v - 45) / 20
    for tick in (45, 50, 55, 60, 65):
        p.append(line(ax0, av(tick), ax1, av(tick), GRID, 1))
        p.append(text(ax0 - 8, av(tick) + 3, str(tick), 7.8, MUTED, 400, "end"))
    vals = [49.9, 55.0, 59.3, 59.2, 60.8, 61.9, 63.5]
    xs = [ax0 + i * (ax1 - ax0) / 6 for i in range(7)]
    p.append(polyline([(x, av(v)) for x, v in zip(xs, vals)], BLUE[0], 2.4))
    for x, v in zip(xs, vals):
        p.append(dot(x, av(v), 3.4, BLUE[0], "#ffffff", 1))
    for i, x in enumerate(xs):
        p.append(text(x, 326, str(i + 1), 7.6, MUTED, 400, "middle"))
    p.append(text((ax0 + ax1) / 2, 342, "指令微调簇数（1→7）", 8.2, MUTED, 400, "middle"))
    p.append(text(xs[-1] - 2, av(63.5) - 10, "63.5", 8.5, BLUE[3], 700, "end"))
    p.append(text(xs[0] + 2, av(49.9) + 14, "49.9", 8.5, BLUE[3], 700))

    # Panel B: instructions
    p.append(rect(390, 96, 340, 250, "#ffffff", GRAY[2], 10))
    p.append(text(406, 120, "B · 指令的作用", 12, INK, 700))
    bx0, bx1, by0, by1 = 425, 715, 170, 310
    bv = lambda v: by1 - (by1 - by0) * v / 60
    for tick in (0, 20, 40, 60):
        p.append(line(bx0, bv(tick), bx1, bv(tick), GRID, 1))
        p.append(text(bx0 - 8, bv(tick) + 3, str(tick), 7.8, MUTED, 400, "end"))
    items = [("无指令", 37.3, RED[0]), ("名→指令", 46.6, ORANGE[0]),
             ("名→名", 47.0, ORANGE[0]), ("指令→指令", 55.2, BLUE[0])]
    bxs = [bx0 + 34 + i * 68 for i in range(4)]
    for x, (name, v, color) in zip(bxs, items):
        p.append(rect(x - 18, bv(v), 36, by1 - bv(v), color, None, 2))
        p.append(text(x, bv(v) - 6, f"{v:.1f}", 8.2, color, 700, "middle"))
        p.append(text(x, 326, name, 7.6, MUTED, 400, "middle"))
    p.append(text((bx0 + bx1) / 2, 342, "四簇平均（%）", 8.2, MUTED, 400, "middle"))

    # Panel C: scale schematic
    p.append(rect(20, 360, 710, 250, "#ffffff", GRAY[2], 10))
    p.append(text(36, 386, "C · 模型规模（示意图，论文只给趋势）", 12, INK, 700))
    cx0, cx1, cy0, cy1 = 90, 700, 440, 560
    p.append(line(cx0, cy1, cx1, cy1, LINE, 1.4))
    p.append(line(cx0, cy1, cx0, cy0, LINE, 1.4))
    p.append(text(52, (cy0 + cy1) / 2, "留出任务表现", 8.5, MUTED, 400, "middle"))
    sizes = ["422M", "2B", "8B", "68B", "137B"]
    sxs = [cx0 + 55 + i * (cx1 - cx0 - 80) / 4 for i in range(5)]
    for x, s in zip(sxs, sizes):
        p.append(text(x, cy1 + 18, s, 8.6, MUTED, 400, "middle"))
    p.append(line(cx0, 500, cx1, 488, GRAY[0], 2, dashed=True))
    p.append(polyline([(sxs[0], 518), (sxs[1], 510), (sxs[2], 498), (sxs[3], 465), (sxs[4], 454)], BLUE[0], 2.6))
    for x, y in [(sxs[0], 518), (sxs[1], 510), (sxs[2], 498), (sxs[3], 465), (sxs[4], 454)]:
        p.append(dot(x, y, 3.6, BLUE[0], "#ffffff", 1))
    p.append(text(sxs[2] + 10, 470, "8B 附近是分界", 8.4, RED[0], 600))
    p.append(text(sxs[0] + 10, 538, "≤8B：指令微调反而变差", 8.6, RED[0], 600))
    p.append(text(sxs[3] - 30, 442, "68B/137B：明显变好", 8.6, GREEN[0], 600))
    # legend
    p.append(line(470, 404, 492, 404, GRAY[0], 2, dashed=True))
    p.append(text(498, 408, "未指令微调", 8, MUTED, 400))
    p.append(line(570, 404, 592, 404, BLUE[0], 2.6))
    p.append(text(598, 408, "指令微调后", 8, BLUE[3], 400))

    p.append(footer("A 是三个留出簇平均；B 是四个留出簇平均；C 仅示意趋势，论文未给逐点数值。", 660))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figures = {
        "fig01-paradigms.svg": fig01(),
        "fig02-pipeline.svg": fig02(),
        "fig03-holdout.svg": fig03(),
        "fig04-main-results.svg": fig04(),
        "fig05-ablations.svg": fig05(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
