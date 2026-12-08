#!/usr/bin/env python3
"""Generate the twelve diagrams for the Meta-Harness article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import math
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


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False, opacity=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    op = f' opacity="{opacity}"' if opacity is not None else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}{op}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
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
    {text(width / 2, 42, title, 22, INK, 700, "middle")}
    {text(width / 2, 68, subtitle, 12.2, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2, step=18):
    p.append(rect(x, y, w, h, color[1], color[2], rx=9))
    p.append(rect(x, y, 6, h, color[0], None, rx=3))
    p.append(text(x + 18, y + 26, title, title_size, color[3], 700))
    yy = y + 48
    for row in body:
        p.append(text(x + 18, yy, row, body_size, BODY, 500))
        yy += step


def arrow_box(p, x, y, w, h, label, sub, color, label_size=11.5, sub_size=9.2):
    p.append(rect(x, y, w, h, color[1], color[2], rx=8))
    p.append(text(x + w / 2, y + (h / 2 - 2 if sub else h / 2 + 4), label, label_size, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, BODY, 500, "middle"))


def bullet(p, x, y, value, size=10.2, color=BODY, step=19):
    p.append(dot(x, y - 3, 2.3, color, WHITE, 1))
    p.append(text(x + 10, y, value, size, BODY, 500))


def chart_frame(p, x, y, w, h, ymin, ymax, ticks=4):
    p.append(rect(x, y, w, h, "#ffffff", "#e2e8f0", rx=4))
    for i in range(ticks + 1):
        v = ymin + (ymax - ymin) * i / ticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 6, yy + 3, f"{v:g}", 8.2, MUTED, 400, "end"))
    p.append(line(x, y, x, y + h, LINE, 1.2))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.2))


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


def bar(p, x, ybase, w, h, color, rx=2):
    p.append(rect(x, ybase - h, w, h, color, None, rx=rx))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 520
    p = [header(
        w, h,
        "Agent = Model + Harness",
        "harness 决定存什么、取什么、怎么呈现；模型冻结，换 harness 就可能差 6×",
    )]

    arrow_box(p, 300, 205, 150, 72, "LLM M", "参数冻结", BLUE, 16, 10)

    modules = [
        (40, 100, "系统提示 / 任务指令", "prompt 里放什么规则", BLUE),
        (520, 100, "记忆", "存什么、何时写", TEAL),
        (40, 230, "检索", "取什么、取多少", ORANGE),
        (520, 230, "状态更新", "何时改、改什么", PURPLE),
        (40, 360, "工具接口", "能调用什么", GREEN),
        (520, 360, "上下文组装", "怎么呈现", GRAY),
    ]
    for x, y, title, sub, color in modules:
        arrow_box(p, x, y, 190, 62, title, sub, color, 12, 9.4)

    p.append(line(230, 131, 298, 214, LINE, 1.7, marker="arrow"))
    p.append(line(520, 131, 452, 214, LINE, 1.7, marker="arrow"))
    p.append(line(230, 261, 298, 238, LINE, 1.7, marker="arrow"))
    p.append(line(520, 261, 452, 238, LINE, 1.7, marker="arrow"))
    p.append(line(230, 391, 298, 264, LINE, 1.7, marker="arrow"))
    p.append(line(520, 391, 452, 264, LINE, 1.7, marker="arrow"))

    p.append(rect(30, 450, 690, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 472, "同一个模型，换 harness，SWE-bench Mobile 上可差 6×", 11, INK, 700, "middle"))
    p.append(text(375, 489, "harness 与模型权重同等重要：它是决定模型「看到什么世界」的那层代码", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §1；6× 的出处为参考文献 [47] SWE-bench Mobile。", 512))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 540
    p = [header(
        w, h,
        "反馈带宽：0.002 到 10 MTok / 次评估",
        "已有文本优化器压缩历史；Meta-Harness 保留全部代码、分数与轨迹",
    )]

    rows = [
        ("OPRO", 0.002, "Window", GRAY),
        ("TextGrad", 0.015, "Last", TEAL),
        ("AlphaEvolve", 0.022, "Window", GRAY),
        ("GEPA", 0.008, "Summary", ORANGE),
        ("Feedback Descent", 0.012, "Summary", ORANGE),
        ("TTT-Discover", 0.026, "Window", GRAY),
        ("Meta-Harness", 10.0, "Full", BLUE),
    ]
    x0, x1 = 210, 650
    log_min, log_max = -3.0, 1.0

    for i, (name, value, history, color) in enumerate(rows):
        y = 112 + i * 40
        p.append(text(190, y + 15, name, 10.4, INK if name == "Meta-Harness" else BODY, 700 if name == "Meta-Harness" else 500, "end"))
        frac = (math.log10(value) - log_min) / (log_max - log_min)
        bw = max(4, frac * (x1 - x0))
        p.append(rect(x0, y, bw, 23, color[0], None, rx=3, opacity=0.9))
        if name == "Meta-Harness":
            p.append(text(x1 - 10, y + 16, f"{value:g} MTok", 9.4, WHITE, 600, "end"))
        else:
            p.append(text(x0 + bw + 8, y + 16, f"{value:g} MTok", 9.4, color[3], 600))
        p.append(text(x1 + 12, y + 16, history, 8.8, MUTED, 500))

    p.append(text(430, 410, "对数刻度；0.001 ─────────────── 10 MTok", 8.8, MUTED, 400, "middle"))
    p.append(rect(30, 432, 690, 52, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 454, "10.0 / 0.026 ≈ 385×；论文概括为「约三个数量级」", 11, BLUE[3], 700, "middle"))
    p.append(text(375, 472, "关键不是「更多 token」，而是「可选择性访问的原始诊断信息」", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文表 1。MTok = 百万 token；每行是该方法在其论文最大设置下一次评估的完整上下文估计。", 525))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 580
    p = [header(
        w, h,
        "搜索循环：文件系统就是反馈通道",
        "每个候选一个目录；proposer 按需 grep / cat / diff，不做入口压缩",
    )]

    p.append(rect(30, 100, 300, 375, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(180, 126, "文件系统 D（只增不减）", 13, INK, 700, "middle"))

    dirs = [
        ("cand_001/", "code.py · scores.json · traces/"),
        ("cand_002/", "code.py · scores.json · traces/"),
        ("cand_003/", "code.py · scores.json · traces/"),
        ("…  cand_N/", "全部历史都可被 proposer 读取"),
    ]
    for i, (name, sub) in enumerate(dirs):
        y = 145 + i * 78
        p.append(rect(45, y, 270, 62, WHITE, "#dbeafe", rx=7))
        p.append(text(62, y + 25, name, 10.4, BLUE[3], 700))
        p.append(text(62, y + 45, sub, 8.8, MUTED, 500))

    arrow_box(p, 390, 108, 330, 96, "Coding-agent proposer", "Claude Code + Opus-4.6", BLUE, 13, 9.6)
    p.append(text(555, 188, "grep / cat / diff / edit", 9.2, BLUE[3], 600, "middle"))

    p.append(line(330, 200, 386, 162, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(356, 174, "按需读取", 8.6, BLUE[3], 600, "middle"))

    arrow_box(p, 390, 240, 150, 62, "候选 H1…Hk", "k 个新 harness", TEAL, 11, 8.8)
    arrow_box(p, 560, 240, 160, 62, "接口校验", "运行 / 导入 / 小样例", ORANGE, 11, 8.8)
    p.append(line(555, 204, 465, 238, LINE, 1.6, marker="arrow-teal"))
    p.append(line(540, 271, 558, 271, LINE, 1.6, marker="arrow-orange"))

    arrow_box(p, 390, 335, 330, 60, "在 search set 上评估", "分数 + 完整执行轨迹", PURPLE, 11.5, 9.2)
    p.append(line(465, 302, 465, 333, LINE, 1.6, marker="arrow-purple"))
    p.append(line(640, 302, 640, 333, LINE, 1.6, marker="arrow-purple"))

    arrow_box(p, 390, 425, 330, 52, "写回 D：code + scores + traces", "每个候选一个新目录", GREEN, 11, 9)
    p.append(line(555, 395, 555, 423, LINE, 1.6, marker="arrow-green"))
    p.append(polyline([(390, 451), (330, 451)], GREEN[0], 1.6, marker="arrow-green"))

    p.append(rect(30, 500, 690, 40, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 525, "proposer 看不到 test set；最终只在 Pareto frontier 上做一次 test 评估", 10.6, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §3、算法 1、图 2；proposer 每轮读取文件数中位 82，范围 69–99（表 8）。", 565))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 560
    p = [header(
        w, h,
        "从「它失败了」到「为什么失败」",
        "压缩反馈只能给分数；完整轨迹支持因果诊断",
    )]

    p.append(rect(30, 100, 330, 340, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(195, 128, "压缩反馈", 13.5, RED[3], 700, "middle"))
    arrow_box(p, 50, 145, 290, 52, "只给分数", "「-6.7」", RED, 11.5, 9.2)
    arrow_box(p, 50, 210, 290, 52, "或给摘要", "「agent 陷入了验证循环」", RED, 11.5, 9.2)
    p.append(rect(50, 282, 290, 96, WHITE, "#fecaca", rx=7))
    p.append(text(195, 306, "看不到：", 10.2, RED[3], 700, "middle"))
    p.append(text(195, 328, "哪个早期决策导致了失败；", 9.4, BODY, 500, "middle"))
    p.append(text(195, 348, "两个候选共享了什么改动。", 9.4, BODY, 500, "middle"))
    p.append(text(195, 378, "结果：只能继续随机试", 10.2, RED[3], 700, "middle"))

    p.append(rect(390, 100, 330, 340, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(555, 128, "完整执行轨迹", 13.5, GREEN[3], 700, "middle"))
    steps = [
        ("1  读代码 + 轨迹", "两轮都改了 cleanup prompt"),
        ("2  提假设", "共同因素是 prompt，不是结构修复"),
        ("3  隔离变量", "回退 prompt，只测结构修复"),
        ("4  再行动", "转向纯加性 env snapshot"),
    ]
    for i, (title, sub) in enumerate(steps):
        y = 145 + i * 64
        p.append(rect(410, y, 290, 54, WHITE, "#bbf7d0", rx=7))
        p.append(text(424, y + 22, title, 10.2, GREEN[3], 700))
        p.append(text(424, y + 41, sub, 8.9, BODY, 500))
    p.append(text(555, 418, "结果：从回退中提取可复用教训", 10.2, GREEN[3], 700, "middle"))

    p.append(rect(30, 460, 690, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 487, "代码空间还提供正则化偏置：coding model 倾向提出连贯算法，而不是硬编码 if-chain", 9.8, INK, 600, "middle"))

    p.append(footer("来源：论文 §3、§4.3、附录 A.2。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 560
    p = [header(
        w, h,
        "在线文本分类：平均 +7.7，上下文少约 4×",
        "GPT-OSS-120B；三个数据集；选定 harness 的 test accuracy",
    )]

    chart_frame(p, 70, 105, 620, 330, 0, 100, 5)
    groups = [
        ("USPTO", [15.0, 16.0, 14.0]),
        ("Symptom2D", [78.3, 77.8, 86.8]),
        ("LawBench", [29.0, 29.0, 45.0]),
        ("平均", [40.8, 40.9, 48.6]),
    ]
    colors = [GRAY[0], ORANGE[0], BLUE[0]]
    group_w = 620 / len(groups)
    for gi, (name, vals) in enumerate(groups):
        gx = 70 + gi * group_w
        bw = 38
        gap = 6
        start = gx + (group_w - 3 * bw - 2 * gap) / 2
        for bi, v in enumerate(vals):
            bx = start + bi * (bw + gap)
            bh = v / 100 * 330
            bar(p, bx, 435, bw, bh, colors[bi])
            p.append(text(bx + bw / 2, 435 - bh - 5, f"{v:g}", 8.2, colors[bi], 600, "middle"))
        p.append(text(gx + group_w / 2, 462, name, 10, INK, 600, "middle"))

    lx = 150
    for label, color in zip(["Few-shot (all)", "ACE", "Meta-Harness"], colors):
        p.append(rect(lx, 485, 14, 11, color, None, rx=2))
        p.append(text(lx + 20, 495, label, 9.2, BODY, 500))
        lx += 155

    p.append(text(375, 520, "上下文 token：Few-shot (all) 12.3K · ACE 50.8K · Meta-Harness 11.4K", 9.4, MUTED, 500, "middle"))
    p.append(footer("来源：论文表 2。平均增益 +7.7 = 48.6 − 40.9；USPTO 上 Meta-Harness 低于 ACE。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 590
    p = [header(
        w, h,
        "精度—上下文 Pareto：搜索给出的是一条曲线",
        "横轴为额外上下文字符数（千），纵轴为三分数据平均准确率",
    )]

    x0, y0, cw, ch = 80, 105, 610, 390
    xmax = 55.0
    ymin, ymax = 25.0, 50.0
    chart_frame(p, x0, y0, cw, ch, ymin, ymax, 5)

    def xp(v):
        return x0 + v / xmax * cw

    def yp(v):
        return ypos(y0, ch, ymin, ymax, v)

    for v in (0, 10, 20, 30, 40, 50):
        p.append(text(xp(v), y0 + ch + 18, str(v), 8.4, MUTED, 400, "middle"))
    p.append(text(x0 + cw / 2, y0 + ch + 36, "额外上下文字符数（千）", 9.2, MUTED, 500, "middle"))

    baselines = [
        ("Zero-shot", 0.0, 27.4, GRAY[0]),
        ("Few-shot 8", 2.0, 34.3, GRAY[0]),
        ("Few-shot 32", 7.9, 35.4, GRAY[0]),
        ("Few-shot all", 12.3, 40.8, GRAY[0]),
        ("MCE", 28.5, 40.0, ORANGE[0]),
        ("ACE", 50.8, 40.9, RED[0]),
    ]
    for name, xv, yv, color in baselines:
        p.append(dot(xp(xv), yp(yv), 4.2, color, WHITE, 1.5))

    meta = [
        ("Draft", 5.4, 40.1),
        ("Error", 22.3, 40.2),
        ("CoT", 23.3, 42.1),
        ("Cluster", 31.2, 43.9),
        ("Cascade", 39.2, 44.9),
        ("RRF", 41.4, 47.5),
        ("Relevance", 43.9, 48.2),
        ("Label-Primed", 45.5, 48.6),
    ]
    pts = [(xp(xv), yp(yv)) for _, xv, yv in meta]
    p.append(polyline(pts, BLUE[0], 2.2))
    for name, xv, yv in meta:
        p.append(dot(xp(xv), yp(yv), 4.6, BLUE[0], WHITE, 1.5))

    labels = [
        ("Zero-shot", 0.0, 27.4, 6, -5, "start", GRAY[3]),
        ("Few-shot 8", 2.0, 34.3, 6, 2, "start", GRAY[3]),
        ("Few-shot 32", 7.9, 35.4, 6, -5, "start", GRAY[3]),
        ("Few-shot all", 12.3, 40.8, 6, 2, "start", GRAY[3]),
        ("MCE", 28.5, 40.0, 6, -6, "start", ORANGE[3]),
        ("ACE", 50.8, 40.9, -4, 2, "end", RED[3]),
        ("Draft", 5.4, 40.1, 6, 3, "start", BLUE[3]),
        ("CoT", 23.3, 42.1, 6, 2, "start", BLUE[3]),
        ("Cluster", 31.2, 43.9, 6, -6, "start", BLUE[3]),
        ("Cascade", 39.2, 44.9, 6, -6, "start", BLUE[3]),
        ("RRF", 41.4, 47.5, 6, 2, "start", BLUE[3]),
        ("Label-Primed", 45.5, 48.6, 0, -9, "middle", BLUE[3]),
    ]
    for name, xv, yv, dx, dy, anchor, color in labels:
        p.append(text(xp(xv) + dx, yp(yv) + dy, name, 8.2, color, 600, anchor))

    p.append(rect(80, 548, 16, 3, BLUE[0], None, rx=1))
    p.append(text(102, 553, "Meta-Harness Pareto 变体", 9, BODY, 500))
    p.append(dot(275, 549, 4, GRAY[0], WHITE, 1.2))
    p.append(text(285, 553, "Zero / Few-shot", 9, BODY, 500))
    p.append(dot(390, 549, 4, ORANGE[0], WHITE, 1.2))
    p.append(text(400, 553, "MCE", 9, BODY, 500))
    p.append(dot(455, 549, 4, RED[0], WHITE, 1.2))
    p.append(text(465, 553, "ACE", 9, BODY, 500))

    p.append(footer("来源：论文表 9（Ctx 为千字符）与表 2。表 2 的 Ctx 是千 token；45.5K 字符 ≈ 11.4K token。", 581))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 560
    p = [header(
        w, h,
        "消融与文本优化器：接口比搜索结构更关键",
        "左：给不给原始轨迹；右：同样预算下不同文本优化器",
    )]

    # left panel
    p.append(text(210, 100, "信息接口消融", 12.5, INK, 700, "middle"))
    chart_frame(p, 60, 115, 300, 320, 25, 60, 7)
    left = [("Scores", 34.6, 41.3), ("+Summary", 34.9, 38.7), ("Full", 50.0, 56.7)]
    gw = 300 / 3
    for i, (name, med, best) in enumerate(left):
        gx = 60 + i * gw
        for j, (v, color) in enumerate(((med, BLUE[0]), (best, TEAL[0]))):
            bx = gx + 22 + j * 45
            bh = (v - 25) / 35 * 320
            bar(p, bx, 435, 38, bh, color)
            p.append(text(bx + 19, 435 - bh - 5, f"{v:g}", 7.8, color, 600, "middle"))
        p.append(text(gx + gw / 2, 462, name, 8.6, INK, 600, "middle"))

    # right panel
    p.append(text(570, 100, "与文本优化器比", 12.5, INK, 700, "middle"))
    chart_frame(p, 420, 115, 300, 320, 25, 60, 7)
    right = [
        ("GEPA", 32.6, 40.2),
        ("Best-N", 34.0, 44.2),
        ("OpenEvolve", 39.1, 43.3),
        ("TTT", 34.1, 45.6),
        ("Meta", 50.0, 56.7),
    ]
    gw = 300 / 5
    for i, (name, med, best) in enumerate(right):
        gx = 420 + i * gw
        for j, (v, color) in enumerate(((med, BLUE[0]), (best, TEAL[0]))):
            bx = gx + 8 + j * 26
            bh = (v - 25) / 35 * 320
            bar(p, bx, 435, 21, bh, color)
            p.append(text(bx + 10, 435 - bh - 5, f"{v:g}", 7.2, color, 600, "middle"))
        p.append(text(gx + gw / 2, 462, name, 7.6, INK, 600, "middle"))

    lx = 270
    for label, color in zip(["准确率中位数", "最好准确率"], [BLUE[0], TEAL[0]]):
        p.append(rect(lx, 485, 14, 11, color, None, rx=2))
        p.append(text(lx + 20, 495, label, 9.2, BODY, 500))
        lx += 145

    p.append(text(375, 522, "Full 的中位数 50.0，高于两个消融的最好值 41.3 / 38.7", 9.6, BLUE[3], 700, "middle"))
    p.append(footer("来源：论文表 3、表 4。消融三条件都给代码与分数；Full 额外给原始执行轨迹。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 640
    p = [header(
        w, h,
        "数学检索：搜出来的是一个四路由程序",
        "上：路由、去重、重排、截断都由搜索决定；下：跨五个模型的结果",
    )]

    arrow_box(p, 30, 100, 112, 52, "题目 query", "", GRAY, 10.5)
    arrow_box(p, 170, 100, 145, 52, "词法路由", "关键词 + 几何正则", PURPLE, 10.5, 8.6)
    p.append(line(142, 126, 168, 126, LINE, 1.6, marker="arrow-purple"))

    routes = [
        ("组合数学", "BM25@20 → 去重到 8 → 词法/难度重排 → top 3", BLUE, 90),
        ("几何", "1 条 hard NuminaMath + 2 条原始 BM25，不重排", TEAL, 150),
        ("数论", "BM25@12 → 词法/难度/技巧前置加分 → top 3", ORANGE, 210),
        ("代数 / 其他", "BM25@10 → 重排 → 按分数集中度自适应 K", GRAY, 270),
    ]
    for title, sub, color, y in routes:
        arrow_box(p, 340, y, 380, 50, title, sub, color, 10.5, 8.6)
        p.append(line(315, 126, 338, y + 25, LINE, 1.3, marker="arrow"))

    arrow_box(p, 340, 340, 380, 48, "拼进最终 prompt", "只走被选中的那一条 route，不聚合多路输出", GREEN, 10.5, 8.6)
    p.append(line(530, 320, 530, 338, LINE, 1.6, marker="arrow"))

    p.append(rect(30, 170, 290, 70, "#f8fafc", "#e2e8f0", rx=7))
    p.append(text(175, 192, "共享：数学感知 BM25 tokenizer", 9.4, INK, 700, "middle"))
    p.append(text(175, 211, "LaTeX token（\\frac、^{2}）作为原子单位", 8.4, MUTED, 500, "middle"))
    p.append(text(175, 229, "语料 535,356 题；解截断到 3,000 字符", 8.4, MUTED, 500, "middle"))

    # bottom chart
    p.append(text(375, 415, "相对无检索基线的提升（百分点，五个模型 + 平均）", 10.4, INK, 700, "middle"))
    chart_frame(p, 80, 430, 600, 150, 0, 10, 5)
    data = [
        ("GPT-5.4n", 8.7, BLUE[0]),
        ("GPT-5.4m", 1.6, BLUE[0]),
        ("Gem-3.1FL", 6.3, BLUE[0]),
        ("Gem-3F", 3.7, BLUE[0]),
        ("GPT-OSS-20B", 3.0, BLUE[0]),
        ("平均", 4.7, GREEN[0]),
    ]
    gw = 600 / len(data)
    for i, (name, v, color) in enumerate(data):
        gx = 80 + i * gw
        bw = 52
        bx = gx + (gw - bw) / 2
        bh = v / 10 * 150
        bar(p, bx, 580, bw, bh, color)
        p.append(text(bx + bw / 2, 580 - bh - 5, f"+{v:g}", 8.2, color, 700, "middle"))
        p.append(text(gx + gw / 2, 598, name, 7.4, INK, 600, "middle"))

    p.append(footer("来源：论文表 6、附录 B.2、表 10。提升为相对「无检索」的绝对百分点；平均 +4.7。", 628))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 600
    p = [header(
        w, h,
        "TerminalBench-2：Opus #2，Haiku #1",
        "自动搜索的 harness 在公开、被反复优化的基准上打到前沿",
    )]

    # left panel
    p.append(text(195, 100, "Claude Opus 4.6", 13, INK, 700, "middle"))
    opus = [
        ("ForgeCode", 81.8, ORANGE[0]),
        ("Meta-Harness", 76.4, BLUE[0]),
        ("Capy", 75.3, GRAY[0]),
        ("Terminus-KIRA", 74.7, GRAY[0]),
        ("MAYA-V2", 72.1, GRAY[0]),
        ("TongAgents", 71.9, GRAY[0]),
        ("Droid", 69.9, GRAY[0]),
        ("Mux", 66.5, GRAY[0]),
        ("Terminus 2", 62.9, GRAY[0]),
        ("Claude Code", 58.0, GRAY[0]),
    ]
    for i, (name, v, color) in enumerate(opus):
        y = 125 + i * 27
        p.append(text(140, y + 10, name, 7.8, INK if name == "Meta-Harness" else BODY, 700 if name == "Meta-Harness" else 500, "end"))
        bw = v / 90 * 200
        p.append(rect(150, y, bw, 16, color, None, rx=2))
        p.append(text(150 + bw + 5, y + 12, f"{v:g}", 7.8, color[3] if color != GRAY[0] else BODY, 600))

    # right panel
    p.append(text(570, 100, "Claude Haiku 4.5", 13, INK, 700, "middle"))
    haiku = [
        ("Meta-Harness", 37.6, BLUE[0]),
        ("Goose", 35.5, GRAY[0]),
        ("Terminus-KIRA", 33.7, GRAY[0]),
        ("Mini-SWE-Agent", 29.8, GRAY[0]),
        ("Terminus 2", 28.3, GRAY[0]),
        ("Claude Code", 27.5, GRAY[0]),
        ("OpenHands", 13.9, GRAY[0]),
    ]
    for i, (name, v, color) in enumerate(haiku):
        y = 125 + i * 33
        p.append(text(520, y + 10, name, 7.8, INK if name == "Meta-Harness" else BODY, 700 if name == "Meta-Harness" else 500, "end"))
        bw = v / 90 * 180
        p.append(rect(530, y, bw, 18, color, None, rx=2))
        p.append(text(530 + bw + 5, y + 13, f"{v:g}", 8, color[3] if color != GRAY[0] else BODY, 600))

    p.append(rect(30, 460, 690, 62, "#fff7ed", "#fed7aa", rx=8))
    p.append(text(375, 483, "口径提醒：搜索与最终评估使用同一个 89 题基准，属于 discovery problem，不是 held-out 泛化测试。", 9.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 503, "ForgeCode 的 81.8 论文无法从公开代码复现；1.7 分约等于 1.5 个任务，差 1–2 分要谨慎。", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文表 7。对比方法分数取自官方 leaderboard；Meta-Harness 标记为自动搜索。", 585))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 600
    p = [header(
        w, h,
        "六次回退之后：把「共同因素」找出来",
        "TerminalBench-2 搜索日志；分数为搜索日志口径，不是表 7 的最终评估",
    )]

    phases = [
        (40, 98, 200, 66, "第 1–2 轮", "结构修复 + prompt 重写\n两个候选都回退", RED),
        (260, 98, 220, 66, "第 3 轮", "识别混杂：共同因素是\ncleanup prompt", ORANGE),
        (500, 98, 220, 66, "第 4–6 轮", "继续修控制流 / prompt\n仍然回退", RED),
        (30, 310, 220, 66, "第 7 轮", "转向纯加性修改\nenv snapshot", GREEN),
        (270, 310, 220, 66, "第 8 轮", "与结构修复组合\n两个正交修复", BLUE),
        (510, 310, 220, 66, "第 10 轮", "跨 run 迁移\n「不要 cleanup 服务产物」", PURPLE),
    ]
    for x, y, ww, hh, title, body, color in phases:
        p.append(rect(x, y, ww, hh, color[1], color[2], rx=8))
        p.append(text(x + 14, y + 24, title, 10.6, color[3], 700))
        for j, line_text in enumerate(body.split("\n")):
            p.append(text(x + 14, y + 44 + j * 16, line_text, 8.6, BODY, 500))

    # timeline
    p.append(line(55, 230, 700, 230, "#cbd5e1", 2))
    xs = [70 + i * 68 for i in range(10)]
    scores = ["58.9", "57.8", "63.3", "回退", "回退", "回退", "最好", "组合", "崩溃", "迁移"]
    colors = [RED[0], RED[0], ORANGE[0], RED[0], RED[0], RED[0], GREEN[0], BLUE[0], GRAY[0], PURPLE[0]]
    for i, (x, score, color) in enumerate(zip(xs, scores, colors)):
        p.append(line(x, 222, x, 238, color, 1.2))
        p.append(dot(x, 230, 5.2, color, WHITE, 1.5))
        p.append(text(x, 256, f"{i + 1}", 8.4, MUTED, 600, "middle"))
        p.append(text(x, 272, score, 7.8, color, 700, "middle"))

    # dashed arrows from phase boxes to the relevant iterations
    arrows = [
        (140, 164, 104, 220),
        (370, 164, 206, 220),
        (610, 164, 342, 220),
        (140, 310, 478, 240),
        (380, 310, 546, 240),
        (620, 310, 682, 240),
    ]
    for x1, y1, x2, y2 in arrows:
        p.append(line(x1, y1, x2, y2, LINE, 1.2, dashed=True, marker="arrow"))

    p.append(rect(30, 400, 690, 52, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 423, "关键不是第 7 轮赢，而是 proposer 能说出「为什么这次更安全」", 11, GREEN[3], 700, "middle"))
    p.append(text(375, 441, "前六次都碰了完成流程 / prompt / 观察处理；第 7 轮只做加法，对已通过任务几乎不可能回退。", 9, BODY, 500, "middle"))

    p.append(rect(30, 470, 690, 62, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 493, "第 3 轮的原文大意：「两次回退的共同原因不是结构修复，而是 cleanup prompt 让 agent 删掉了必要状态；", 9.2, BODY, 500, "middle"))
    p.append(text(375, 511, "结构修复被有害的 prompt 改动混淆了。只隔离两个已验证的结构修复再试一次。」", 9.2, BODY, 500, "middle"))
    p.append(text(375, 527, "损失从 -6.7 收窄到 -1.1，支持了这个因果诊断。", 9, MUTED, 500, "middle"))

    p.append(footer("来源：论文附录 A.2；搜索日志基线为 64.4%，与表 7 最终评估的 74.7% 不是同一口径。", 585))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 560
    p = [header(
        w, h,
        "泛化：OOD 文本分类与跨模型数学迁移",
        "左：九个未见数据集的平均；右：一个数学 harness 在五个模型上的提升",
    )]

    # left
    p.append(text(210, 100, "OOD 文本分类平均准确率", 11.5, INK, 700, "middle"))
    chart_frame(p, 60, 115, 300, 320, 60, 75, 5)
    ood = [
        ("0-shot", 67.0, GRAY[0]),
        ("FS8", 68.9, GRAY[0]),
        ("FS32", 69.6, GRAY[0]),
        ("FS-all", 68.2, GRAY[0]),
        ("ACE", 70.2, ORANGE[0]),
        ("Meta", 73.1, BLUE[0]),
    ]
    gw = 300 / len(ood)
    for i, (name, v, color) in enumerate(ood):
        gx = 60 + i * gw
        bw = 30
        bx = gx + (gw - bw) / 2
        bh = (v - 60) / 15 * 320
        bar(p, bx, 435, bw, bh, color)
        p.append(text(bx + bw / 2, 435 - bh - 5, f"{v:g}", 7.6, color[3] if color != GRAY[0] else BODY, 600, "middle"))
        p.append(text(gx + gw / 2, 462, name, 7.2, INK, 600, "middle"))

    # right
    p.append(text(570, 100, "数学：相对无检索的提升", 11.5, INK, 700, "middle"))
    chart_frame(p, 420, 115, 300, 320, 0, 10, 5)
    math_data = [
        ("5.4n", 8.7, BLUE[0]),
        ("5.4m", 1.6, BLUE[0]),
        ("3.1FL", 6.3, BLUE[0]),
        ("3F", 3.7, BLUE[0]),
        ("20B", 3.0, BLUE[0]),
        ("Avg", 4.7, GREEN[0]),
    ]
    gw = 300 / len(math_data)
    for i, (name, v, color) in enumerate(math_data):
        gx = 420 + i * gw
        bw = 30
        bx = gx + (gw - bw) / 2
        bh = v / 10 * 320
        bar(p, bx, 435, bw, bh, color)
        p.append(text(bx + bw / 2, 435 - bh - 5, f"+{v:g}", 7.6, color[3], 600, "middle"))
        p.append(text(gx + gw / 2, 462, name, 7.2, INK, 600, "middle"))

    p.append(text(210, 500, "73.1 vs ACE 70.2（+2.9）；6/9 数据集最好", 9.4, BLUE[3], 700, "middle"))
    p.append(text(570, 500, "五个模型全部为正；平均 +4.7", 9.4, GREEN[3], 700, "middle"))
    p.append(text(375, 528, "边界：OOD 上 FiNER / Bank77 / FPB 仍低于 ACE；数学提升从 +1.6 到 +8.7 不等。", 9, MUTED, 500, "middle"))

    p.append(footer("来源：论文表 5、表 6；表 5 的 Ctx 为千 token，此处省略上下文列。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 630
    p = [header(
        w, h,
        "证据边界：哪些是实验支持的，哪些还没有",
        "读 Meta-Harness 时最容易越界的两类结论",
    )]

    p.append(rect(30, 98, 330, 458, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(195, 126, "论文已支持", 14, GREEN[3], 700, "middle"))
    supported = [
        "三个差异任务上超过手工 / 已有优化器基线",
        "完整轨迹 > 分数 / 摘要（文本分类消融）",
        "数学 harness 跨五个模型，平均 +4.7",
        "OOD 文本分类平均 73.1，6/9 最好",
        "TB2：Opus #2、Haiku #1（同基准搜索）",
        "proposer 能做因果诊断（定性复盘）",
        "代码空间过拟合可人工 / 正则检查",
        "代码空间搜索有正则化偏置（定性）",
    ]
    for i, item in enumerate(supported):
        bullet(p, 52, 160 + i * 45, item, 9.4, GREEN[3], 20)

    p.append(rect(390, 98, 330, 458, "#fff7ed", "#fed7aa", rx=10))
    p.append(text(555, 126, "尚未建立", 14, ORANGE[3], 700, "middle"))
    unsupported = [
        "任意新领域都能复现同样的增益",
        "轨迹是唯一关键变量；proposer 能力也算",
        "任意模型家族 / 数学分布都能迁移",
        "9/9 数据集都最好；平均不等于逐项",
        "TB2 在未见任务上的泛化（不是 held-out）",
        "因果诊断在所有 run 中稳定出现",
        "人工 / 正则检查一定抓得住过拟合",
        "与基线严格算力匹配；搜索成本为零",
    ]
    for i, item in enumerate(unsupported):
        bullet(p, 412, 160 + i * 45, item, 9.2, ORANGE[3], 20)

    p.append(rect(30, 558, 690, 40, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 583, "最稳的读法：在合适 search set 与强 proposer 下，完整诊断经验能显著提升自动 harness 工程；不是「harness 搜索已通用解决」。", 9, BLUE[3], 600, "middle"))

    p.append(footer("来源：论文 §4、§5、附录 A.2、附录 D；边界为本文根据论文口径整理。", 622))
    return "".join(p)


FIGS = [
    ("fig01-harness-definition.svg", fig01),
    ("fig02-feedback-bandwidth.svg", fig02),
    ("fig03-search-loop.svg", fig03),
    ("fig04-code-space-diagnosis.svg", fig04),
    ("fig05-text-classification.svg", fig05),
    ("fig06-pareto-frontier.svg", fig06),
    ("fig07-ablation-and-optimizers.svg", fig07),
    ("fig08-math-harness.svg", fig08),
    ("fig09-terminalbench.svg", fig09),
    ("fig10-proposer-trajectory.svg", fig10),
    ("fig11-generalization.svg", fig11),
    ("fig12-evidence-boundary.svg", fig12),
]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in FIGS:
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
