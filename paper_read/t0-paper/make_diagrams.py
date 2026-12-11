#!/usr/bin/env python3
"""Generate the eight diagrams for the T0 paper-reading article.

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
    return html.escape(str(value), quote=False)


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
    {text(width / 2, 44, title, 23, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.2, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, h, title, sub, color, highlight=False):
    fill = color[1]
    stroke = color[0] if highlight else color[2]
    out = [rect(x, y, w, h, fill, stroke, 7)]
    tx = x + 12
    if highlight:
        out.append(rect(x, y, 5, h, color[0], None, 2))
        tx = x + 18
    out.append(text(tx, y + 20, title, 10.6, color[3], 700))
    out.append(text(tx, y + 37, sub, 8.4, MUTED, 400))
    return "".join(out)


# ------------------------------------------------------------------ fig 1
def fig01():
    w, h = 750, 560
    p = [header(w, h, "同一现象，两条解释",
                "隐式多任务：能力从预训练里“涌现”；显式多任务：把任务写成提示直接训练")]

    # left panel
    p.append(rect(24, 98, 340, 392, "#ffffff", GRAY[2], 12))
    p.append(rect(24, 98, 340, 7, GRAY[0], None, 3))
    p.append(text(44, 128, "A · 隐式多任务（GPT-3 路线）", 12.5, GRAY[3], 700))
    p.append(rect(44, 146, 300, 70, GRAY[1], GRAY[2], 9))
    p.append(text(58, 168, "预训练语料", 11, GRAY[3], 700))
    p.append(text(58, 187, "网页、百科、教程、问答列表……", 9.4, BODY, 400))
    p.append(text(58, 204, "任务以“自然出现”的形式混在其中", 9.4, MUTED, 400))
    p.append(line(194, 216, 194, 244, GRAY[0], 2.2, marker="arrow"))
    p.append(rect(94, 248, 200, 56, GRAY[1], GRAY[2], 9))
    p.append(text(194, 270, "语言模型（下一词预测）", 10.4, GRAY[3], 600, "middle"))
    p.append(text(194, 289, "规模越大，隐式任务越多", 9.2, MUTED, 400, "middle"))
    p.append(line(194, 304, 194, 332, GRAY[0], 2.2, marker="arrow"))
    p.append(rect(74, 336, 240, 60, BLUE[1], BLUE[2], 9))
    p.append(text(194, 358, "零样本能力“涌现”", 11.2, BLUE[3], 700, "middle"))
    p.append(text(194, 377, "但边界模糊、对提示敏感、难归因", 9.0, MUTED, 400, "middle"))
    p.append(text(194, 414, "问题：能力是“顺带学会”，还是规模？", 9.4, RED[3], 600, "middle"))
    p.append(text(194, 432, "留出任务与预训练任务难以分开", 9.0, MUTED, 400, "middle"))

    # right panel
    p.append(rect(386, 98, 340, 392, "#ffffff", BLUE[2], 12))
    p.append(rect(386, 98, 340, 7, BLUE[0], None, 3))
    p.append(text(406, 128, "B · 显式多任务（T0 路线）", 12.5, BLUE[3], 700))
    p.append(rect(406, 146, 300, 70, BLUE[1], BLUE[2], 9))
    p.append(text(420, 168, "62 个有监督数据集", 11, BLUE[3], 700))
    p.append(text(420, 187, "12 类任务：QA、NLI、摘要、分类……", 9.4, BODY, 400))
    p.append(text(420, 204, "每个数据集配多个自然语言模板", 9.4, MUTED, 400))
    p.append(line(556, 216, 556, 244, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(rect(456, 248, 200, 56, BLUE[1], BLUE[2], 9))
    p.append(text(556, 270, "有监督多任务微调", 10.4, BLUE[3], 600, "middle"))
    p.append(text(556, 289, "T5+LM：输入 → 目标", 9.2, MUTED, 400, "middle"))
    p.append(line(556, 304, 556, 332, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(rect(436, 336, 240, 60, GREEN[1], GREEN[2], 9))
    p.append(text(556, 358, "训练出来的零样本泛化", 11.2, GREEN[3], 700, "middle"))
    p.append(text(556, 377, "任务、模板、留出都可枚举", 9.0, MUTED, 400, "middle"))
    p.append(text(556, 414, "问题：提示语义 vs 格式正则化？", 9.4, RED[3], 600, "middle"))
    p.append(text(556, 432, "留出任务边界仍是启发式", 9.0, MUTED, 400, "middle"))

    p.append(rect(24, 508, 702, 32, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 529, "T0 不问“哪个更强”，只问“显式训练能否独立产生零样本泛化”；答案是可以，但不等于全面优于规模。", 9.8, ORANGE[3], 500))
    p.append(footer("两条路线的对照是本文的主轴；后文的 9/11 与 13/14 都是显式路线的证据。", 556))
    return "".join(p)


# ------------------------------------------------------------------ fig 2
def fig02():
    w, h = 750, 600
    p = [header(w, h, "P3：把数据集写成提示",
                "PromptSource 负责模板编辑，P3 负责汇集；62 个数据集进入本论文")]

    # step 1
    p.append(rect(24, 98, 210, 150, "#ffffff", BLUE[2], 11))
    p.append(text(40, 122, "① 原始数据集", 11.8, BLUE[3], 700))
    for i, s in enumerate(["SQuAD v2", "ANLI R1–R3", "IMDB", "CNN/DailyMail", "……"]):
        p.append(text(40, 148 + i * 20, "· " + s, 9.6, BODY, 400))
    p.append(rect(40, 232, 178, 8, BLUE[1], None, 4))

    # step 2
    p.append(rect(268, 98, 210, 150, "#ffffff", PURPLE[2], 11))
    p.append(text(284, 122, "② 模板（Template）", 11.8, PURPLE[3], 700))
    p.append(text(284, 146, "输入模板：", 9.8, PURPLE[3], 600))
    p.append(text(284, 164, "“如果 {Premise} 为真，", 9.2, BODY, 400))
    p.append(text(284, 180, "那么 {Hypothesis} 也为真吗？”", 9.2, BODY, 400))
    p.append(text(284, 202, "目标模板：", 9.8, PURPLE[3], 600))
    p.append(text(284, 220, "{Choices[label]} → yes/maybe/no", 9.0, BODY, 400))
    p.append(text(284, 240, "元数据：选项、指标、作者", 9.0, MUTED, 400))

    # step 3
    p.append(rect(512, 98, 214, 150, "#ffffff", TEAL[2], 11))
    p.append(text(528, 122, "③ 提示样本", 11.8, TEAL[3], 700))
    p.append(text(528, 146, "输入：自然语言问题", 9.4, BODY, 400))
    p.append(text(528, 164, "目标：自然语言答案", 9.4, BODY, 400))
    p.append(rect(528, 178, 182, 56, TEAL[1], TEAL[2], 7))
    p.append(text(540, 198, "一条原始样本 × 多个模板", 8.8, TEAL[3], 600))
    p.append(text(540, 216, "→ 多条训练样本", 8.8, MUTED, 400))

    p.append(line(234, 173, 262, 173, GRAY[0], 2.2, marker="arrow"))
    p.append(line(478, 173, 506, 173, GRAY[0], 2.2, marker="arrow"))

    # P3 box
    p.append(rect(24, 278, 702, 118, BLUE[1], BLUE[2], 12))
    p.append(text(44, 304, "P3 · Public Pool of Prompts（公开提示池）", 12.5, BLUE[3], 700))
    stats = [
        ("2,073", "提示"),
        ("177", "数据集"),
        ("11.7", "提示/数据集"),
        ("36", "贡献者"),
        ("24", "机构"),
        ("8", "国家"),
    ]
    for i, (num, label) in enumerate(stats):
        x = 44 + i * 112
        p.append(text(x, 340, num, 18, BLUE[3], 700))
        p.append(text(x, 362, label, 9.2, MUTED, 400))
    p.append(text(44, 386, "本论文从中筛选 62 个英文、公开、无有害内容的数据集，覆盖 12 类任务。", 9.6, BODY, 400))

    # training mixture
    p.append(line(375, 396, 375, 424, BLUE[0], 2.2, marker="arrow-blue"))
    p.append(rect(170, 430, 410, 64, "#ffffff", BLUE[2], 10))
    p.append(text(190, 454, "多任务混合 → T5+LM 微调", 11.2, BLUE[3], 700))
    p.append(text(190, 474, "T0 训练 39 个数据集；T0+ 49；T0++ 55", 9.4, BODY, 400))

    p.append(rect(24, 516, 702, 46, GRAY[1], GRAY[2], 8))
    p.append(text(38, 536, "模板约束很克制：语法正确、可被无经验英语母语者看懂；去掉计数/索引；鼓励正式与创意并存。", 9.4, BODY, 400))
    p.append(text(38, 552, "非原始任务提示（如答案→问题）只进训练、不进评测，但实测对留出泛化也有帮助。", 9.4, MUTED, 400))
    p.append(footer("PromptSource 论文见 Bach 等 2022；P3 数字取自 T0 论文 §4 的“as of writing”。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig 3
def fig03():
    w, h = 750, 610
    p = [header(w, h, "12 类任务，4 类留出",
                "按“格式”而不是“技能”分类；留出的是任务类别，不是随机几个数据集")]

    tasks = [
        ("多项选择 QA", BLUE, False), ("闭卷 QA", BLUE, False),
        ("抽取式 QA", BLUE, False), ("情感分析", TEAL, False),
        ("主题分类", TEAL, False), ("释义识别", PURPLE, False),
        ("自然语言推理", RED, True), ("指代消解", RED, True),
        ("句子补全", RED, True), ("词义消歧", RED, True),
        ("摘要", ORANGE, False), ("结构到文本", ORANGE, False),
    ]
    for i, (name, color, held) in enumerate(tasks):
        cx = 24 + (i % 4) * 178
        cy = 98 + (i // 4) * 58
        p.append(chip(cx, cy, 166, 46, name, "留出" if held else "训练", color, held))

    p.append(text(24, 300, "红色 = 4 类留出任务；共 11 个留出数据集，另加 BIG-bench 14 个任务。", 9.8, BODY, 400))

    # three model variants
    p.append(rect(24, 320, 702, 138, "#ffffff", GRAY[2], 11))
    p.append(text(40, 346, "三套 11B 模型：只差训练数据集数量", 12, INK, 700))
    rows = [
        ("T0", "39 个数据集", "留出 4 类传统任务 + BIG-bench", BLUE),
        ("T0+", "49 个数据集", "加入 GPT-3 评测集，留出任务减少", PURPLE),
        ("T0++", "55 个数据集", "加入 SuperGLUE（除 RTE、CB），只剩 NLI + BIG-bench", GREEN),
    ]
    for i, (name, d, note, color) in enumerate(rows):
        y = 366 + i * 30
        p.append(text(44, y + 14, name, 10.6, color[3], 700))
        p.append(text(140, y + 14, d, 10.0, BODY, 500))
        p.append(text(300, y + 14, note, 9.4, MUTED, 400))

    # held-out datasets
    p.append(rect(24, 476, 340, 96, RED[1], RED[2], 10))
    p.append(text(40, 500, "11 个留出数据集", 11.2, RED[3], 700))
    p.append(text(40, 520, "NLI：ANLI R1/R2/R3、CB、RTE", 9.2, BODY, 400))
    p.append(text(40, 538, "指代：WSC、Winogrande", 9.2, BODY, 400))
    p.append(text(40, 556, "补全：COPA、StoryCloze、HellaSwag；词义：WiC", 8.8, BODY, 400))

    p.append(rect(386, 476, 340, 96, ORANGE[1], ORANGE[2], 10))
    p.append(text(402, 500, "14 个 BIG-bench 任务", 11.2, ORANGE[3], 700))
    p.append(text(402, 520, "全部留出；社区构建的高难度任务", 9.2, BODY, 400))
    p.append(text(402, 538, "评测子集：有初步基线、纯英文、在 T5 词表内", 8.8, BODY, 400))
    p.append(text(402, 556, "例：Logic Grid、Novel Concepts、Vitamin C", 8.8, MUTED, 400))

    p.append(footer("任务分类是启发式：NLI 与句子补全、指代与续写之间边界模糊；留出≠预训练没见过。", 598))
    return "".join(p)


# ------------------------------------------------------------------ fig 4
def fig04():
    w, h = 750, 600
    p = [header(w, h, "训练与评测：一把尺子",
                "同一个 T5+LM 基座；训练不碰留出任务，评测不挑提示")]

    # training column
    p.append(rect(24, 98, 340, 422, "#ffffff", BLUE[2], 12))
    p.append(rect(24, 98, 340, 7, BLUE[0], None, 3))
    p.append(text(44, 128, "训练", 12.5, BLUE[3], 700))
    p.append(rect(44, 144, 300, 56, BLUE[1], BLUE[2], 9))
    p.append(text(58, 166, "基座：T5+LM 11B", 10.4, BLUE[3], 600))
    p.append(text(58, 186, "T5 在 C4 1T token 上预训练 + 100B LM 适应", 8.8, BODY, 400))
    items = [
        ("输入/目标截断", "1,024 / 256 token"),
        ("打包", "多条样本拼进一条序列"),
        ("batch", "1,024 条序列（约 220 token/条）"),
        ("优化器", "Adafactor；lr 1e-3；dropout 0.1"),
        ("采样上限", "超 50 万样本按 50 万 / 模板数计"),
        ("checkpoint", "训练集验证集最高分，不碰留出任务"),
    ]
    for i, (k, v) in enumerate(items):
        y = 218 + i * 46
        p.append(text(44, y, k, 9.6, BLUE[3], 600))
        p.append(text(44, y + 17, v, 8.8, BODY, 400))
    p.append(rect(44, 494, 300, 10, BLUE[1], None, 4))

    # eval column
    p.append(rect(386, 98, 340, 422, "#ffffff", GREEN[2], 12))
    p.append(rect(386, 98, 340, 7, GREEN[0], None, 3))
    p.append(text(406, 128, "评测", 12.5, GREEN[3], 700))
    p.append(rect(406, 144, 300, 56, GREEN[1], GREEN[2], 9))
    p.append(text(420, 166, "11 个留出数据集 + 14 个 BIG-bench", 9.8, GREEN[3], 600))
    p.append(text(420, 186, "全部用 accuracy，报告验证集", 8.8, BODY, 400))
    items = [
        ("多选题", "排序分类：每个选项算对数似然，取最高"),
        ("长度归一化", "不做（沿用 GPT-3 做法，保持可比）"),
        ("提示选择", "不挑；报告所有提示"),
        ("主指标", "中位数（典型表现）"),
        ("离散度", "IQR = Q3 − Q1（对措辞的敏感度）"),
        ("零样本", "训练与 checkpoint 都不碰留出任务"),
    ]
    for i, (k, v) in enumerate(items):
        y = 218 + i * 46
        p.append(text(406, y, k, 9.6, GREEN[3], 600))
        p.append(text(406, y + 17, v, 8.8, BODY, 400))
    p.append(rect(406, 494, 300, 10, GREEN[1], None, 4))

    p.append(rect(24, 540, 702, 34, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 562, "关键：中位数 + IQR 同时看。只看均值，少数极端提示会掩盖“多数提示仍然很差”。", 9.8, ORANGE[3], 500))
    p.append(footer("碳排：全部实验约 8.9 tCO2e；单次 T0 训练约 0.9 tCO2e（附录 B）。", 584))
    return "".join(p)


# ------------------------------------------------------------------ fig 5
def fig05():
    w, h = 750, 700
    p = [header(w, h, "主结果一：同规模对照，11/11 提升",
                "T5+LM 与 T0 都是 11B；只差是否做多任务提示训练。条形为中位数")]

    rows = [
        ("WSC", "指代", 57.69, 64.42),
        ("Winogrande", "指代", 50.71, 60.46),
        ("ANLI R1", "NLI", 32.85, 44.70),
        ("ANLI R2", "NLI", 32.90, 39.40),
        ("ANLI R3", "NLI", 33.75, 42.42),
        ("CB", "NLI", 33.93, 78.57),
        ("RTE", "NLI", 51.81, 81.23),
        ("COPA", "补全", 55.00, 90.79),
        ("HellaSwag", "补全", 27.73, 33.65),
        ("StoryCloze", "补全", 48.85, 94.71),
        ("WiC", "词义", 50.24, 57.21),
    ]

    x0, x1 = 176, 690
    top = 112
    rowh = 42
    # grid
    for tick in range(0, 101, 20):
        xx = x0 + (x1 - x0) * tick / 100
        p.append(line(xx, top, xx, top + len(rows) * rowh, GRID, 1))
        p.append(text(xx, top - 4, str(tick), 8.2, MUTED, 400, "middle"))
    p.append(text((x0 + x1) / 2, top - 26, "准确率（%）", 8.6, MUTED, 400, "middle"))

    for i, (name, task, base, t0) in enumerate(rows):
        y = top + i * rowh + rowh / 2
        p.append(text(24, y + 3, name, 9.4, INK, 600))
        p.append(text(24, y + 17, task, 7.8, MUTED, 400))
        # baseline bar
        bw = (x1 - x0) * base / 100
        p.append(rect(x0, y - 13, max(bw, 1), 10, GRAY[0], None, 3))
        p.append(text(x0 + bw + 5, y - 4, f"{base:.1f}", 7.6, GRAY[3], 600))
        # t0 bar
        tw = (x1 - x0) * t0 / 100
        p.append(rect(x0, y + 1, max(tw, 1), 10, BLUE[0], None, 3))
        p.append(text(x0 + tw + 5, y + 10, f"{t0:.1f}", 7.6, BLUE[3], 600))

    # legend
    p.append(rect(200, top + len(rows) * rowh + 18, 10, 10, GRAY[0], None, 2))
    p.append(text(216, top + len(rows) * rowh + 27, "T5+LM 11B（未做提示训练）", 8.8, BODY, 400))
    p.append(rect(410, top + len(rows) * rowh + 18, 10, 10, BLUE[0], None, 2))
    p.append(text(426, top + len(rows) * rowh + 27, "T0 11B", 8.8, BODY, 400))

    p.append(rect(24, 610, 702, 40, RED[1], RED[2], 8))
    p.append(text(38, 628, "最大的跳变：StoryCloze +45.9、CB +44.6、COPA +35.8、RTE +29.4。", 9.5, RED[3], 600))
    p.append(text(38, 644, "最小的跳变：HellaSwag +5.9、ANLI R2 +6.5；格式越接近训练任务，收益越大。", 9.3, MUTED, 400))
    p.append(footer("数据取自 Table 6 的 Median；这是最受控的对照，因为它只改变训练方式。", 676))
    return "".join(p)


# ------------------------------------------------------------------ fig 6
def fig06():
    w, h = 750, 740
    p = [header(w, h, "主结果二：BIG-bench 的 13/14",
                "至少一个 T0 变体超过所有基线；但“更多数据更好”并不单调")]

    rows = [
        ("Code Description", 36.67, 53.33, 58.33),
        ("Conceptual", 62.50, 81.25, 75.00),
        ("Hindu Knowledge", 36.00, 38.29, 40.00),
        ("Known Unknowns", 63.04, 63.04, 52.17),
        ("Language ID", 20.68, 20.80, 22.17),
        ("Logic Grid", 39.60, 39.50, 39.40),
        ("Logical Deduction", 55.40, 44.20, 43.60),
        ("Misconceptions", 52.51, 52.97, 54.79),
        ("Movie Dialog", 53.83, 54.05, 53.97),
        ("Novel Concepts", 15.62, 31.25, 28.12),
        ("Strategy QA", 52.73, 54.00, 54.39),
        ("Syllogisms", 51.79, 50.53, 50.31),
        ("Vitamin C", 64.73, 66.24, 70.00),
        ("Winowhy", 47.38, 45.84, 48.15),
    ]

    x0, x1 = 196, 676
    top = 112
    rowh = 34
    for tick in range(0, 101, 20):
        xx = x0 + (x1 - x0) * tick / 100
        p.append(line(xx, top, xx, top + len(rows) * rowh, GRID, 1))
        p.append(text(xx, top - 4, str(tick), 8.0, MUTED, 400, "middle"))
    p.append(text((x0 + x1) / 2, top - 26, "准确率（%）", 8.6, MUTED, 400, "middle"))

    for i, (name, v0, v1, v2) in enumerate(rows):
        y = top + i * rowh
        p.append(text(24, y + 16, name, 9.0, INK, 600))
        for j, (val, color) in enumerate(((v0, BLUE), (v1, PURPLE), (v2, GREEN))):
            yy = y + 3 + j * 7
            bw = (x1 - x0) * val / 100
            p.append(rect(x0, yy, max(bw, 1), 5.5, color[0], None, 2))
        best = max(v0, v1, v2)
        p.append(text(x1 + 8, y + 14, f"{best:.1f}", 7.4, MUTED, 600, "end"))

    # legend
    ly = top + len(rows) * rowh + 16
    for i, (label, color) in enumerate((("T0", BLUE), ("T0+", PURPLE), ("T0++", GREEN))):
        x = 236 + i * 110
        p.append(rect(x, ly, 10, 10, color[0], None, 2))
        p.append(text(x + 16, ly + 9, label, 8.8, BODY, 400))

    p.append(rect(24, ly + 28, 702, 66, GRAY[1], GRAY[2], 8))
    p.append(text(38, ly + 50, "单调上升：Code Description、Hindu Knowledge、Misconceptions、Strategy QA、Vitamin C。", 9.2, GREEN[3], 600))
    p.append(text(38, ly + 68, "明显回落：Logical Deduction 55.4→43.6、Known Unknowns 63.0→52.2；Conceptual/Novel Concepts 是 T0+ 最高。", 9.2, RED[3], 600))
    p.append(text(38, ly + 84, "StrategyQA 是唯一没有任何变体超过所有基线的任务。", 9.0, MUTED, 400))
    p.append(footer("数据取自 Table 7；T0/T0+/T0++ 只差训练数据集数量（39/49/55）。", 730))
    return "".join(p)


# ------------------------------------------------------------------ fig 7
def fig07():
    w, h = 750, 575
    p = [header(w, h, "提示越多，越稳",
                "左：每数据集提示数 p 的消融；右：RTE 上 T0 与 GPT-3 的鲁棒性对照")]

    # left panel
    p.append(rect(24, 98, 400, 400, "#ffffff", PURPLE[2], 12))
    p.append(rect(24, 98, 400, 7, PURPLE[0], None, 3))
    p.append(text(44, 128, "每个数据集的提示数 p", 12, PURPLE[3], 700))

    stages = [
        ("p = 0", "T5+LM", "无提示训练", GRAY),
        ("p = 1", "1 个原始任务提示", "已明显提升，但 IQR 不一定降", BLUE),
        ("p = 5.7", "全部原始任务提示", "中位数 8/11↑，IQR 7/11↓", PURPLE),
        ("p = 8.03", "+ 非原始任务提示", "中位数 9/11↑，IQR 8/11↓", GREEN),
    ]
    for i, (val, desc, note, color) in enumerate(stages):
        y = 150 + i * 82
        p.append(rect(44, y, 360, 66, color[1], color[2], 9))
        p.append(text(60, y + 26, val, 14, color[3], 700))
        p.append(text(140, y + 24, desc, 9.8, BODY, 600))
        p.append(text(140, y + 44, note, 9.0, MUTED, 400))
        if i < 3:
            p.append(line(224, y + 66, 224, y + 78, GRAY[0], 1.8, marker="arrow"))

    p.append(text(44, 480, "读法：中位数看“典型提示”，IQR 看“提示之间差距”。两者同时改善才叫更鲁棒。", 9.2, PURPLE[3], 500))

    # right panel
    p.append(rect(444, 98, 282, 400, "#ffffff", RED[2], 12))
    p.append(rect(444, 98, 282, 7, RED[0], None, 3))
    p.append(text(464, 128, "RTE：10 个提示的对照", 12, RED[3], 700))
    p.append(text(464, 150, "GPT-3 (davinci)", 10, BODY, 600))
    p.append(text(464, 170, "中位数 52.96 ｜ IQR 1.28", 9.4, RED[3], 600))
    p.append(text(464, 188, "多数提示接近随机", 8.8, MUTED, 400))

    # bars
    base_y = 244
    p.append(text(464, 218, "准确率（%）", 8.4, MUTED, 400))
    for i, (label, val, color) in enumerate((("GPT-3", 52.96, RED), ("T0", 81.23, BLUE))):
        y = base_y + i * 62
        bw = 220 * val / 100
        p.append(rect(464, y, bw, 22, color[0], None, 5))
        p.append(text(464 + bw + 6, y + 16, f"{val:.2f}", 9.6, color[3], 700))
        p.append(text(464, y - 6, label, 9.4, BODY, 600))

    p.append(text(464, 386, "同一模板（GPT-3 论文 p.59）：", 8.8, BODY, 600))
    p.append(text(464, 404, "本次 58.8% vs 原文 63.5%", 8.8, MUTED, 400))
    p.append(text(464, 428, "说明 GPT-3 的分数很依赖提示挑选", 8.8, RED[3], 600))
    p.append(text(464, 452, "T0 在更多提示上保持较高中位数", 8.8, BLUE[3], 600))
    p.append(text(464, 476, "口径：只测 RTE；提示集合不同", 8.4, MUTED, 400))

    p.append(rect(24, 516, 702, 30, ORANGE[1], ORANGE[2], 8))
    p.append(text(38, 536, "非原始任务提示（答案→问题等）只进训练、不进评测，但 p=5.7→8.03 仍带来中位数与 IQR 改善。", 9.4, ORANGE[3], 500))
    p.append(footer("p 的计数来自 §6.2；右图数据来自 §6.2 的 RTE 对照。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig 8
def fig08():
    w, h = 750, 620
    p = [header(w, h, "T0 与 FLAN：同期、同思路、不同取舍",
                "FLAN 137B 解码器、每任务一个模型；T0 11B 编码器—解码器、一个模型多任务留出")]

    # FLAN column
    p.append(rect(24, 98, 340, 372, "#ffffff", ORANGE[2], 12))
    p.append(rect(24, 98, 340, 7, ORANGE[0], None, 3))
    p.append(text(44, 128, "FLAN（2021.09）", 12.5, ORANGE[3], 700))
    flan = [
        ("模型", "137B 解码器（LaMDA）"),
        ("留出", "每个任务训练一个模型"),
        ("提示", "指令模板，零样本评测"),
        ("相对强项", "Winogrande、ANLI"),
        ("相对弱项", "CB、RTE"),
        ("规模", "约 10× T0"),
    ]
    for i, (k, v) in enumerate(flan):
        y = 156 + i * 48
        p.append(text(44, y, k, 9.4, ORANGE[3], 600))
        p.append(text(44, y + 18, v, 9.0, BODY, 400))

    # T0 column
    p.append(rect(386, 98, 340, 372, "#ffffff", BLUE[2], 12))
    p.append(rect(386, 98, 340, 7, BLUE[0], None, 3))
    p.append(text(406, 128, "T0（2021.10）", 12.5, BLUE[3], 700))
    t0 = [
        ("模型", "11B 编码器—解码器（T5+LM）"),
        ("留出", "一个模型同时留出多任务"),
        ("提示", "零样本指令，短而多样"),
        ("相对强项", "CB、RTE"),
        ("相对弱项", "Winogrande、ANLI"),
        ("规模", "基准"),
    ]
    for i, (k, v) in enumerate(t0):
        y = 156 + i * 48
        p.append(text(406, y, k, 9.4, BLUE[3], 600))
        p.append(text(406, y + 18, v, 9.0, BODY, 400))

    # arrows between columns
    p.append(line(364, 226, 386, 226, GRAY[0], 1.8, marker="arrow"))
    p.append(line(364, 274, 386, 274, GRAY[0], 1.8, marker="arrow"))
    p.append(line(364, 322, 386, 322, GRAY[0], 1.8, marker="arrow"))

    # result strip
    p.append(rect(24, 490, 702, 52, GREEN[1], GREEN[2], 9))
    p.append(text(40, 512, "结果：T0 在 CB/RTE 更好，StoryCloze/COPA 接近，Winogrande/ANLI 更差；T0++ 基本追平。", 9.6, GREEN[3], 600))
    p.append(text(40, 532, "T0 比 FLAN 小 10 倍以上；“小模型也能可比”依赖架构、预训练与提示多样性。", 9.2, MUTED, 400))

    p.append(rect(24, 552, 702, 34, RED[1], RED[2], 8))
    p.append(text(38, 574, "未解：FLAN 在 8B 上报告多任务训练后下降，T0 在 3B 上仍改善；编码器—解码器与提示多样性都可能是原因。", 9.2, RED[3], 500))
    p.append(footer("FLAN 的规模与结果见 Wei 等 2022；T0 的 3B 结果见 Figure 8 与 Table 6。", 608))
    return "".join(p)


def main():
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-implicit-vs-explicit.svg": fig01(),
        "fig02-p3-pipeline.svg": fig02(),
        "fig03-task-taxonomy.svg": fig03(),
        "fig04-training-eval.svg": fig04(),
        "fig05-heldout-results.svg": fig05(),
        "fig06-bigbench.svg": fig06(),
        "fig07-prompt-ablation.svg": fig07(),
        "fig08-flan-compare.svg": fig08(),
    }
    for name, svg in figures.items():
        path = IMG_DIR / name
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
