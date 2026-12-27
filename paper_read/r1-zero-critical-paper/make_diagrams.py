#!/usr/bin/env python3
"""Generate the eight diagrams for the R1-Zero critical-perspective article.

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
    return html.escape(str(value), quote=False)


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
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="{fill}" stroke="{color}" '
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
        ("arrow-gray", GRAY[0]),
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
    return f"""    {text(375, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def bullet(x, y, value, color=BODY, size=10.5):
    return circle(x, y - 4, 2.6, color) + text(x + 10, y, value, size, BODY)


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def save(name, body):
    IMG_DIR.mkdir(exist_ok=True)
    (IMG_DIR / name).write_text(body, encoding="utf-8")
    print(name)


# ---------------------------------------------------------------- fig 01
def fig01_overview():
    w, h = 750, 440
    p = [header(w, h, "把 R1-Zero 拆成三件事", "基座、模板、RL 各自贡献了什么")]
    cards = [
        ("基座", "RL 之前已经会什么", BLUE, [
            "数学能力：6 个基座全都有",
            "探索能力：pass@8 均非零",
            "自我反思：V3-Base 也会",
            "Qwen2.5：无模板最强",
        ]),
        ("模板", "把续写变成答题", TEAL, [
            "R1 / Qwen-Math / 无模板",
            "匹配：能力被引导出来",
            "不匹配：先破坏再恢复",
            "7B + R1 模板：平均 0.0",
        ]),
        ("RL", "目标函数在优化什么", ORANGE, [
            "GRPO：长度 + 难度偏差",
            "Dr. GRPO：删掉两项",
            "≈ RLOO（差一个缩放）",
            "更省 token，准确率不降",
        ]),
    ]
    for i, (name, sub, color, rows) in enumerate(cards):
        x = 28 + i * 238
        p.append(rect(x, 96, 218, 232, "#ffffff", GRID, 12))
        p.append(rect(x, 96, 218, 4, color[0], None, 2))
        p.append(text(x + 16, 128, name, 16, color[3], 700))
        p.append(text(x + 16, 150, sub, 9.5, MUTED, 400))
        for j, row in enumerate(rows):
            p.append(bullet(x + 18, 184 + j * 32, row, color[0], 9.8))
    p.append(rect(28, 348, 694, 44, "#f8fafc", GRID, 8))
    p.append(text(46, 376, "极简配方：Qwen2.5-Math-7B · Qwen-Math 模板 · MATH 3–5 级题 · Dr. GRPO", 10.5, INK, 600))
    p.append(text(706, 376, "43.3 / 51.4 / 27h", 10.5, BLUE[3], 700, "end"))
    p.append(footer("论文的主线：把“纯 RL 涌现推理”拆成可测量的三个变量", 420))
    return "".join(p)


# ---------------------------------------------------------------- fig 02
def fig02_base_checkup():
    w, h = 750, 440
    p = [header(w, h, "基座体检：RL 之前，它已经会什么", "6 个基座 × 500 道 MATH 题 × 3 种模板")]
    panels = [
        ("答题率", "它在答题，还是在续写？", BLUE, [
            "非 Qwen：加模板后答题率↑",
            "Qwen2.5：无模板接近 100%",
            "V3-Base：最像“纯”基座",
            "模板可以破坏答题行为",
        ]),
        ("探索能力", "组内能不能采到正确轨迹？", TEAL, [
            "pass@8：组内探索的度量",
            "全错组 → 优势 0 → 无梯度",
            "6 个基座都非零",
            "Qwen2.5 最高，超过 V3-Base",
        ]),
        ("自我反思", "Aha moment 是否只在 RL 后？", ORANGE, [
            "关键词 + LLM 交叉验证",
            "6 个基座都会出现反思词",
            "V3-Base 也有 Aha / wait",
            "R1-Zero 频率更高，但≠更准",
        ]),
    ]
    for i, (name, sub, color, rows) in enumerate(panels):
        x = 28 + i * 238
        p.append(rect(x, 96, 218, 244, "#ffffff", GRID, 12))
        p.append(rect(x, 96, 218, 4, color[0], None, 2))
        p.append(text(x + 16, 128, name, 15, color[3], 700))
        p.append(text(x + 16, 150, sub, 9.5, MUTED, 400))
        for j, row in enumerate(rows):
            p.append(bullet(x + 18, 186 + j * 34, row, color[0], 9.4))
    chips = ["Qwen2.5-M-1.5B", "Qwen2.5-M-7B", "Qwen2.5-7B",
             "Llama-3.1-8B", "DS-Math-7B", "V3-Base-685B"]
    for i, chip in enumerate(chips):
        x = 30 + i * 115
        p.append(rect(x, 360, 107, 26, GRAY[1], GRAY[2], 13))
        p.append(text(x + 53.5, 377, chip, 8.2, GRAY[3], 600, "middle"))
    p.append(footer("结论：推理的种子已经在基座里；RL 面对的不是一张白纸", 416))
    return "".join(p)


# ---------------------------------------------------------------- fig 03
def fig03_no_template():
    w, h = 750, 440
    p = [header(w, h, "Qwen2.5-Math：不用模板反而最强", "四种输入方式，五个数学基准的平均分")]
    x0, x1, y0, y1 = 80, 700, 120, 330
    vmax = 40

    def yv(v):
        return y1 - v / vmax * (y1 - y0)

    for tick in (0, 10, 20, 30, 40):
        y = yv(tick)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 10, y + 4, str(tick), 9, MUTED, 400, "end"))
    p.append(line(x0, y1, x1, y1, LINE, 1.5))

    data = [
        ("1.5B", 210, [("4-shot", 19.7, GRAY[0]), ("R1 模板", 7.9, RED[0]),
                        ("Qwen 模板", 24.2, BLUE[0]), ("无模板", 33.1, TEAL[0])]),
        ("7B", 520, [("4-shot", 23.8, GRAY[0]), ("R1 模板", 0.0, RED[0]),
                      ("Qwen 模板", 26.5, BLUE[0]), ("无模板", 38.2, TEAL[0])]),
    ]
    for label, cx, bars in data:
        total = 4 * 46 + 3 * 10
        start = cx - total / 2
        for i, (name, value, color) in enumerate(bars):
            x = start + i * 56
            top = yv(value)
            height = y1 - top
            p.append(rect(x, top, 46, max(height, 1.5), color, None, 3))
            p.append(text(x + 23, top - 7, f"{value:g}", 9, color, 700, "middle"))
        p.append(text(cx, y1 + 24, label, 13, INK, 700, "middle"))

    legend = [("4-shot", GRAY[0]), ("R1 模板", RED[0]),
              ("Qwen 模板", BLUE[0]), ("无模板", TEAL[0])]
    for i, (name, color) in enumerate(legend):
        x = 92 + i * 150
        p.append(rect(x, 92, 10, 10, color, None, 2))
        p.append(text(x + 16, 101, name, 9.5, BODY, 500))

    p.append(rect(80, 366, 620, 30, TEAL[1], TEAL[2], 8))
    p.append(text(390, 386, "7B：38.2 vs 23.8（+60%）；1.5B：33.1 vs 19.7（+68%）", 10, TEAL[3], 600, "middle"))
    p.append(footer("R1 模板在 7B 上平均 0.0：不是不会做，是不答题", 422))
    return "".join(p)


# ---------------------------------------------------------------- fig 04
def fig04_grpo_bias():
    w, h = 750, 440
    p = [header(w, h, "GRPO 的两个偏差", "有效优势 = 未归一化优势被长度和难度重新加权")]
    p.append(rect(28, 88, 694, 54, "#f8fafc", GRID, 8))
    p.append(text(46, 116, "a_i,t  =  Ã_i,t  /  ( std(R) · |o_i| )", 19, INK, 700))
    p.append(text(706, 116, "Ã = R − mean(R)", 10, MUTED, 400, "end"))
    p.append(text(46, 134, "长度项", 9.5, RED[3], 600))
    p.append(text(96, 134, "标准差 / 难度项", 9.5, ORANGE[3], 600))

    # left: length bias
    p.append(rect(28, 158, 335, 214, "#ffffff", GRID, 10))
    p.append(text(46, 184, "长度偏差 1/|o_i|", 13, RED[3], 700))
    p.append(text(46, 206, "正确回答：短答的每个 token 权重更大", 9.5, BODY, 400))
    p.append(rect(46, 218, 120, 18, TEAL[2], None, 4))
    p.append(text(172, 232, "→ 策略偏向更短的对答", 9.5, TEAL[3], 600))
    p.append(text(46, 266, "错误回答：长答的每个 token 惩罚更小", 9.5, BODY, 400))
    p.append(rect(46, 278, 270, 18, RED[2], None, 4))
    p.append(text(172, 292, "→ 错误回答越写越长", 9.5, RED[3], 600))
    p.append(line(46, 318, 348, 318, GRID, 1))
    p.append(text(46, 342, "两项合起来：平均长度上涨，", 9.5, INK, 600))
    p.append(text(46, 360, "错误回答的增长尤其明显。", 9.5, INK, 600))

    # right: difficulty bias
    p.append(rect(387, 158, 335, 214, "#ffffff", GRID, 10))
    p.append(text(405, 184, "难度偏差 1/std(R)", 13, ORANGE[3], 700))
    rows = [
        ("太简单（几乎全对）", "std 小 → 权重被放大", 0.9, ORANGE),
        ("能力边界（对错各半）", "std 大 → 权重被压低", 0.35, GRAY),
        ("太难（几乎全错）", "std 小 → 权重被放大", 0.9, ORANGE),
    ]
    for i, (label, note, width, color) in enumerate(rows):
        y = 208 + i * 52
        p.append(text(405, y, label, 9.5, BODY, 500))
        p.append(rect(405, y + 8, 230 * width, 12, color[2], None, 3))
        p.append(text(405, y + 36, note, 8.8, MUTED, 400))

    p.append(rect(28, 388, 694, 30, "#fef2f2", RED[2], 8))
    p.append(text(375, 408, "题目级归一化让不同题目的梯度权重不同：难度分布被扭曲，长度也被推高", 9.8, RED[3], 600, "middle"))
    p.append(footer("Figure 4 的直观含义：蓝色圆圈大小和橙色箭头长短，就是被重加权后的优势", 430))
    return "".join(p)


# ---------------------------------------------------------------- fig 05
def fig05_drgrpo():
    w, h = 750, 440
    p = [header(w, h, "Dr. GRPO：删掉两个归一化", "目标是恢复无偏的 PPO 目标，而不是发明新算法")]

    p.append(rect(28, 96, 330, 228, "#ffffff", GRID, 10))
    p.append(text(46, 122, "从 GRPO 到 Dr. GRPO", 13, INK, 700))
    p.append(rect(46, 142, 294, 46, RED[1], RED[2], 8))
    p.append(text(60, 160, "GRPO：1/|o_i| · 1/std(R)", 10.5, RED[3], 700))
    p.append(text(60, 178, "两项题目级归一化", 8.8, MUTED, 400))
    p.append(text(60, 208, "↓ 删掉长度项和标准差项", 9.3, RED[3], 600))
    p.append(rect(46, 218, 294, 46, TEAL[1], TEAL[2], 8))
    p.append(text(60, 236, "Dr. GRPO：Ã_i,t = R − mean(R)", 11, TEAL[3], 700))
    p.append(text(60, 254, "未归一化的组内相对优势", 8.8, MUTED, 400))
    p.append(text(46, 296, "与 RLOO 只差 G/(G−1) 的缩放，", 9.3, BODY, 400))
    p.append(text(46, 314, "可以吸收进学习率。", 9.3, BODY, 400))

    # right mini charts
    p.append(rect(378, 96, 344, 228, "#ffffff", GRID, 10))
    p.append(text(396, 120, "训练动力学（示意）", 12, INK, 700))
    # total length
    p.append(text(396, 144, "总输出长度", 9, MUTED, 400))
    p.append(line(410, 214, 700, 214, LINE, 1))
    p.append(polyline("410,208 470,186 530,170 590,162 650,157 700,154", ORANGE[0], 2.2))
    p.append(polyline("410,208 470,190 530,180 590,175 650,173 700,172", TEAL[0], 2.2))
    p.append(text(700, 148, "GRPO", 8.5, ORANGE[3], 700, "end"))
    p.append(text(700, 188, "Dr. GRPO", 8.5, TEAL[3], 700, "end"))
    # incorrect length
    p.append(text(396, 246, "错误回答长度", 9, MUTED, 400))
    p.append(line(410, 316, 700, 316, LINE, 1))
    p.append(polyline("410,310 470,290 530,276 590,268 650,264 700,262", ORANGE[0], 2.2))
    p.append(polyline("410,310 470,300 530,295 590,292 650,291 700,290", TEAL[0], 2.2))
    p.append(text(700, 256, "GRPO", 8.5, ORANGE[3], 700, "end"))
    p.append(text(700, 306, "Dr. GRPO", 8.5, TEAL[3], 700, "end"))

    p.append(rect(28, 344, 694, 44, "#f0fdfa", TEAL[2], 8))
    p.append(text(375, 362, "实现只改一个分母：mask.sum(axis=dim) → MAX_TOKENS", 10, TEAL[3], 600, "middle"))
    p.append(text(375, 380, "收益：token 效率↑，准确率不降；代价：不改奖励、不加探索", 9, MUTED, 400, "middle"))
    p.append(footer("注意：Dr. GRPO 不是新算法；它的贡献是诊断、修正和可复现", 420))
    return "".join(p)


# ---------------------------------------------------------------- fig 06
def fig06_template_dataset():
    w, h = 750, 440
    p = [header(w, h, "模板 × 题集：RL 在强化什么", "Qwen2.5-Math-1.5B + Dr. GRPO 的 12 条训练曲线")]
    cols = ["ORZ 57K", "MATH 12K", "GSM 8K", "ASDiv 2K"]
    rows = ["R1 模板", "Qwen-Math", "无模板"]
    cell_w, cell_h = 132, 62
    x0, y0 = 138, 112
    for j, col in enumerate(cols):
        p.append(text(x0 + j * cell_w + cell_w / 2, y0 - 10, col, 10, INK, 600, "middle"))
    cells = [
        [("可到 ~40%", TEAL), ("覆盖不足", ORANGE), ("平台偏低", RED), ("平台最低", RED)],
        [("可到 ~40%", TEAL), ("可到 ~40%", TEAL), ("最佳：难题≈×2", ORANGE), ("可到 ~40%", TEAL)],
        [("可到 ~40%", TEAL), ("可到 ~40%", TEAL), ("可到 ~40%", TEAL), ("可到 ~40%", TEAL)],
    ]
    for i, row in enumerate(rows):
        y = y0 + i * cell_h
        p.append(text(x0 - 12, y + cell_h / 2 + 4, row, 10.5, INK, 700, "end"))
        for j, (label, color) in enumerate(cells[i]):
            x = x0 + j * cell_w
            p.append(rect(x + 3, y + 3, cell_w - 6, cell_h - 6, color[1], color[2], 8))
            p.append(text(x + cell_w / 2, y + cell_h / 2 + 4, label, 9, color[3], 600, "middle"))

    p.append(rect(28, 318, 694, 62, "#f8fafc", GRID, 8))
    p.append(text(46, 342, "模板匹配时：RL 主要强化已有行为，小而 OOD 的 GSM-8K 反而最好。", 9.8, INK, 600))
    p.append(text(46, 362, "模板不匹配时：RL 要先重建答题能力，题集覆盖度才变得关键。", 9.8, INK, 600))
    p.append(footer("“模板破坏后的恢复”不能算成 RL 的净增益", 410))
    return "".join(p)


# ---------------------------------------------------------------- fig 07
def fig07_llama_ladder():
    w, h = 750, 440
    p = [header(w, h, "领域预训练抬高 RL 天花板", "Llama-3.2-3B 的三级台阶（五个基准平均分）")]
    x0, x1, y0, y1 = 80, 700, 120, 330
    vmax = 24

    def yv(v):
        return y1 - v / vmax * (y1 - y0)

    for tick in (0, 6, 12, 18, 24):
        y = yv(tick)
        p.append(line(x0, y, x1, y, GRID, 1))
        p.append(text(x0 - 10, y + 4, str(tick), 9, MUTED, 400, "end"))
    p.append(line(x0, y1, x1, y1, LINE, 1.5))

    bars = [
        ("Llama-3.2-3B", 3.3, GRAY[0]),
        ("+ RL", 6.8, BLUE[0]),
        ("FineMath", 6.0, GRAY[0]),
        ("+ RL", 14.8, BLUE[0]),
        ("NuminaQA", 0.14, GRAY[0]),
        ("+ RL", 20.7, TEAL[0]),
    ]
    start = 95
    width = 70
    gap = 30
    for i, (label, value, color) in enumerate(bars):
        x = start + i * (width + gap)
        top = yv(value)
        p.append(rect(x, top, width, max(y1 - top, 2), color, None, 4))
        p.append(text(x + width / 2, top - 7, f"{value:g}", 10, color, 700, "middle"))
        p.append(text(x + width / 2, y1 + 22, label, 8.6, BODY, 500, "middle"))

    groups = [("原始基座", 95, 265, GRAY), ("数学继续预训练", 295, 465, PURPLE), ("拼接问答继续预训练", 495, 665, TEAL)]
    for label, left, right, color in groups:
        p.append(line(left, 372, right, 372, color[2], 3))
        p.append(text((left + right) / 2, 392, label, 9, color[3], 600, "middle"))

    p.append(rect(28, 404, 694, 1, GRID, None, 0))
    p.append(text(375, 430, "RL 是放大器，不是发动机：基座的数据分布决定天花板", 9.8, MUTED, 400, "middle"))
    return "".join(p)


# ---------------------------------------------------------------- fig 08
def fig08_results():
    w, h = 750, 460
    p = [header(w, h, "7B 模型的结果对比", "AIME 2024 与五基准平均分（论文 Table 4 节选）")]
    models = [
        ("Oat-Zero-7B", 43.3, 51.4),
        ("SimpleRL-Zero-7B", 26.7, 46.6),
        ("PRIME-Zero-7B", 16.7, 48.0),
        ("OpenReasoner-Zero @8k", 13.3, 45.9),
        ("R1-Distill-Qwen-7B @8k", 33.3, 54.7),
        ("Qwen2.5-Math-7B-Instruct", 16.7, 45.1),
    ]
    row_y = 130
    row_h = 42
    name_x = 28
    aime_x, aime_w, aime_max = 212, 150, 50
    avg_x, avg_w, avg_max = 470, 210, 60

    p.append(text(aime_x, 112, "AIME 2024", 10, BLUE[3], 700))
    p.append(text(avg_x, 112, "五基准平均", 10, TEAL[3], 700))

    for i, (name, aime, avg) in enumerate(models):
        y = row_y + i * row_h
        if i == 0:
            p.append(rect(20, y - 10, 710, row_h - 4, "#eff6ff", None, 6))
        p.append(text(name_x, y + 10, name, 9.2, INK if i == 0 else BODY, 700 if i == 0 else 400))
        p.append(rect(aime_x, y, aime / aime_max * aime_w, 18, BLUE[0] if i == 0 else BLUE[2], None, 3))
        p.append(text(aime_x + aime / aime_max * aime_w + 5, y + 13, f"{aime:.1f}", 8.8, BLUE[3], 700))
        p.append(rect(avg_x, y, avg / avg_max * avg_w, 18, TEAL[0] if i == 0 else TEAL[2], None, 3))
        p.append(text(avg_x + avg / avg_max * avg_w + 5, y + 13, f"{avg:.1f}", 8.8, TEAL[3], 700))

    p.append(rect(28, 404, 694, 32, "#f8fafc", GRID, 8))
    p.append(text(375, 424, "Oat-Zero-7B：AIME 43.3、平均 51.4；R1-Distill 平均更高，但它是 SFT 蒸馏 + 8k 预算", 9.2, MUTED, 400, "middle"))
    p.append(footer("同类比较要控制：基座、生成长度、是否 SFT、是否蒸馏", 452))
    return "".join(p)


def main():
    save("fig01-overview.svg", fig01_overview())
    save("fig02-base-checkup.svg", fig02_base_checkup())
    save("fig03-no-template.svg", fig03_no_template())
    save("fig04-grpo-bias.svg", fig04_grpo_bias())
    save("fig05-drgrpo.svg", fig05_drgrpo())
    save("fig06-template-dataset.svg", fig06_template_dataset())
    save("fig07-llama-ladder.svg", fig07_llama_ladder())
    save("fig08-results.svg", fig08_results())


if __name__ == "__main__":
    main()
