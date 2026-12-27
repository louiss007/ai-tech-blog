#!/usr/bin/env python3
"""Generate the diagrams for the AIDE2 (RSI of AI research agents) article.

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
CYAN = ("#0891b2", "#ecfeff", "#a5f3fc", "#155e75")
SALMON = ("#ea580c", "#fff7ed", "#fed7aa", "#9a3412")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def text_width(value: str, size: float) -> float:
    total = 0.0
    for ch in value:
        total += size if ord(ch) > 127 else size * 0.56
    return total


def _tokens(value: str) -> list[str]:
    tokens: list[str] = []
    buf = ""
    for ch in value:
        if ord(ch) > 127:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
        elif ch == " ":
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(" ")
        else:
            buf += ch
    if buf:
        tokens.append(buf)
    return tokens


def wrap_text(value: str, max_width: float, size: float) -> list[str]:
    lines: list[str] = []
    cur = ""
    for tok in _tokens(value):
        candidate = cur + tok
        if cur and text_width(candidate, size) > max_width:
            if tok == " ":
                lines.append(cur)
                cur = ""
            elif text_width(tok, size) > max_width:
                lines.append(cur)
                cur = ""
                for ch in tok:
                    if cur and text_width(cur + ch, size) > max_width:
                        lines.append(cur)
                        cur = ch
                    else:
                        cur += ch
            else:
                lines.append(cur)
                cur = tok
        else:
            cur = candidate
    if cur:
        lines.append(cur)
    return lines


def text_block(p, x, y, value, max_width, size=10, color=BODY,
               weight=400, anchor="start", step=None):
    step = step or size * 1.5
    for i, line in enumerate(wrap_text(value, max_width, size)):
        p.append(text(x, y + i * step, line, size, color, weight, anchor))
    return y + len(wrap_text(value, max_width, size)) * step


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
        ("arrow-cyan", CYAN[0]),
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


def legend_item(p, x, y, color, label, size=9.2):
    p.append(rect(x, y - 8, 11, 11, color, None, rx=2))
    p.append(text(x + 16, y + 1, label, size, BODY, 500))




# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 470
    p = [header(
        w, h,
        "从优化产物，到优化研究过程",
        "常规 agent 的研究效率固定；RSI 把 agent 自己的代码变成被搜索的对象",
    )]

    p.append(rect(24, 92, 338, 268, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(44, 118, "A. 常规 AI 研究 agent", 13, BLUE[3], 700))
    arrow_box(p, 44, 140, 82, 56, "任务", "可测指标", BLUE, 10.5, 8.3)
    arrow_box(p, 142, 140, 130, 56, "研究 agent", "search / context / verify", PURPLE, 10.5, 7.8)
    arrow_box(p, 288, 140, 80, 56, "代码 / 成果", "可执行解", TEAL, 10, 8.2)
    p.append(line(126, 168, 140, 168, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(272, 168, 286, 168, PURPLE[0], 1.8, marker="arrow-purple"))
    arrow_box(p, 142, 240, 130, 52, "人改 harness", "两年研发 / 专家经验", ORANGE, 10, 8.2)
    p.append(line(207, 240, 207, 198, ORANGE[0], 1.8, marker="arrow-orange"))
    text_block(p, 44, 318, "研究效率停在原地：每次进步都要靠人加研发投入。", 292, 9.8, MUTED, 500)

    p.append(rect(388, 92, 338, 268, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(408, 118, "B. 递归自我改进（RSI）", 13, BLUE[3], 700))
    arrow_box(p, 408, 140, 140, 56, "外层 agent", "改写内层 agent 代码", ORANGE, 10.5, 8.2)
    arrow_box(p, 568, 140, 138, 56, "内层 agent", "任务 → 代码 → 分数", BLUE, 10.5, 8.2)
    p.append(line(548, 168, 566, 168, ORANGE[0], 1.8, marker="arrow-orange"))
    arrow_box(p, 568, 240, 138, 52, "私有评分 g(a)", "留出集打分", GREEN, 10, 8.2)
    p.append(line(637, 196, 637, 238, BLUE[0], 1.8, marker="arrow-blue"))
    arrow_box(p, 408, 240, 140, 52, "保留 / 拒绝", "g(a_k) > g(incumbent)", TEAL, 10, 7.8)
    p.append(line(566, 266, 550, 266, GREEN[0], 1.8, marker="arrow-green"))
    p.append(polyline([(478, 240), (478, 198)], ORANGE[0], 1.8, marker="arrow-orange"))
    text_block(p, 408, 318, "接受的改写成为下一轮被编辑的 agent。", 295, 9.8, MUTED, 500)

    p.append(rect(24, 378, 702, 52, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 400, "RSI 指向研究过程本身", 11.8, ORANGE[3], 700, "middle"))
    p.append(text(375, 420, "累积研发投入的边际回报递减；持续自我改进是抵消这条趋势的一个方向", 9.4, BODY, 500, "middle"))
    p.append(footer("来源：论文 §1、Figure 1；图为本文重绘。", 452))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 580
    p = [header(
        w, h,
        "双层嵌套树搜索",
        "外层搜索 agent 的代码；内层搜索任务解的代码",
    )]

    # left tree
    p.append(rect(24, 92, 210, 330, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(40, 118, "外层：agent 树", 12, BLUE[3], 700))
    root = (129, 150)
    lvl2 = [(70, 240), (129, 240), (188, 240)]
    for x, y in lvl2:
        p.append(line(root[0], root[1] + 14, x, y - 14, BLUE[0], 1.5))
    p.append(rect(root[0] - 30, root[1] - 14, 60, 28, BLUE[1], BLUE[0], rx=6))
    p.append(text(root[0], root[1] + 4, "AIDE0", 8.8, BLUE[3], 700, "middle"))
    labels = ["候选", "候选", "incumbent"]
    for (x, y), lab in zip(lvl2, labels):
        is_inc = lab == "incumbent"
        p.append(rect(x - 29, y - 14, 58, 28, GREEN[1] if is_inc else WHITE,
                      GREEN[0] if is_inc else "#cbd5e1", rx=6))
        p.append(text(x, y + 4, lab, 7.8, GREEN[3] if is_inc else MUTED, 700 if is_inc else 500, "middle"))
    # rejected crosses and next edit
    p.append(text(56, 300, "× 拒绝", 8.6, RED[0], 500))
    p.append(text(126, 320, "× 有 bug / 崩溃", 8.6, RED[0], 500))
    p.append(polyline([(188, 254), (188, 340), (129, 340)], GREEN[0], 1.5, dashed=True, marker="arrow-green"))
    p.append(text(40, 372, "外层只编辑当前 incumbent", 8.8, MUTED, 500))
    p.append(text(40, 392, "每个节点 = 一个完整研究 agent", 8.8, MUTED, 500))

    # middle grading
    p.append(rect(250, 92, 230, 330, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(266, 118, "评分：把 agent 当优化器运行", 11.4, BLUE[3], 700))
    steps = [
        (136, "选择基准 T 个任务", "ML / 启发式算法 / harness"),
        (196, "每个任务固定预算 b_t", "token + 解的执行成本"),
        (256, "agent a 反复提议 x_i", "观察公开信号 r_t^pub"),
        (316, "返回自选解 x̂_t", "在私有留出集上打分 r_t^priv"),
    ]
    for y, lab, sub in steps:
        arrow_box(p, 266, y, 198, 48, lab, sub, BLUE if y != 256 else TEAL, 9.8, 7.8)
        if y < 316:
            p.append(line(365, y + 48, 365, y + 58, BLUE[0], 1.5, marker="arrow-blue"))
    text_block(p, 266, 388, "g(a) = (1/T) Σ_t r_t^priv(x̂_t)", 198, 9.6, INK, 700)

    # right selection
    p.append(rect(496, 92, 230, 330, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(512, 118, "选择：固定 arg max g(a)", 11.4, ORANGE[3], 700))
    arrow_box(p, 512, 140, 198, 54, "a_k = a_out(a_<k, g(a_<k))", "外层读历史提议与评分", ORANGE, 9.2, 7.8)
    arrow_box(p, 512, 214, 198, 48, "运行候选 a_k，得到 g(a_k)", "在所有已评分 agent 中比较", BLUE, 9.4, 7.6)
    arrow_box(p, 512, 282, 198, 48, "保留：g(a_k) > 当前最好", "成为新 incumbent", GREEN, 9.4, 7.6)
    arrow_box(p, 512, 350, 198, 48, "否则拒绝，继续提议", "外层选择规则本身不被改写", RED, 9.4, 7.6)
    p.append(line(611, 194, 611, 212, ORANGE[0], 1.5, marker="arrow-orange"))
    p.append(line(611, 262, 611, 280, BLUE[0], 1.5, marker="arrow-blue"))
    p.append(line(611, 330, 611, 348, GREEN[0], 1.5, marker="arrow-green"))

    p.append(rect(24, 440, 702, 60, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 464, "同一个树搜索设计，用在两个层级", 11.2, GREEN[3], 700, "middle"))
    p.append(text(375, 484, "内层：谁来决定下一版任务代码；外层：谁来决定下一版研究 agent 的代码", 9.4, BODY, 500, "middle"))
    p.append(footer("来源：论文 §2.1、Algorithm 1、Figure 1；图为本文重绘。", 558))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 520
    p = [header(
        w, h,
        "一次递归自我改进的三个约束",
        "公开信号给内层优化；私有评分给外层选择；所有候选同预算",
    )]

    p.append(rect(24, 92, 702, 150, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(44, 118, "内层循环：agent a 在某个任务 t 上", 12, BLUE[3], 700))
    boxes = [
        (44, 100, "现有代码 x0", "任务起点", BLUE),
        (166, 126, "提议候选 x_i", "a(x_<i, r_pub)", TEAL),
        (314, 120, "公开信号", "r_t^pub，agent 可见", ORANGE),
        (456, 112, "固定预算 b_t", "token + 执行", PURPLE),
        (590, 116, "返回 x̂_t", "agent 自选一个解", GREEN),
    ]
    for i, (x, bw, lab, sub, c) in enumerate(boxes):
        arrow_box(p, x, 138, bw, 54, lab, sub, c, 9.8 if bw > 100 else 9.2, 7.8 if bw > 100 else 7.2)
        if i:
            px = boxes[i - 1][0] + boxes[i - 1][1]
            p.append(line(px, 165, x - 2, 165, c[0], 1.5, marker={BLUE: "arrow-blue", TEAL: "arrow-teal", ORANGE: "arrow-orange", PURPLE: "arrow-purple", GREEN: "arrow-green"}[c]))
    text_block(p, 44, 220, "选哪个候选当父节点、返回哪个解、记忆怎么组织——都在 agent 的代码里，可以被外层改写。", 664, 9.4, MUTED, 500)

    p.append(rect(24, 258, 330, 180, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(44, 284, "外层评分 g(a)", 12, INK, 700))
    p.append(text(44, 318, "g(a) = (1/T) Σ_t r_t^priv(x̂_t)", 13, BLUE[3], 700))
    for i, t in enumerate([
        "私有留出集打分，内层 agent 看不到",
        "同一任务多次运行取平均",
        "g 决定一个改写是否被接受",
    ]):
        bullet(p, 56, 350 + i * 24, t, 9.6, BODY)

    p.append(rect(366, 258, 360, 180, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(386, 284, "为什么这样设计：三条防走偏约束", 11.4, ORANGE[3], 700))
    for i, t in enumerate([
        "公开 r_pub ≠ 私有 g：内层不能直接优化选择标准",
        "每个 agent 同一预算 b_t：不能靠多花钱取胜",
        "外层选择固定 arg max g：选择规则不参与改写",
        "任务族多样：压力偏向通用机制，而非单题技巧",
    ]):
        bullet(p, 398, 312 + i * 26, t, 9.2, BODY)

    p.append(rect(24, 452, 702, 44, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 479, "选择信号与优化信号分离，是整篇论文方法设计里最关键的一条", 10.8, GREEN[3], 700, "middle"))
    p.append(footer("来源：论文 §2.1、§2.2、Algorithm 1；图为本文重绘。", 514))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 540
    p = [header(
        w, h,
        "AIDE² 的一次实例化",
        "外层 AIDEhuman 改写内层 AIDE0；用三类 AI R&D 任务给改写打分",
    )]

    # outer
    p.append(rect(24, 96, 214, 252, "#fff7ed", "#fed7aa", rx=10))
    p.append(text(40, 122, "外层 agent", 11.8, SALMON[3], 700))
    p.append(text(40, 146, "AIDEhuman", 13, SALMON[3], 700))
    for i, t in enumerate([
        "Weco 生产研究 agent",
        "两年人工驱动研发",
        "FML-Bench 19.6：强基线",
        "模型：Claude Opus 4.7",
        "reviewer：多步探索评估产物",
    ]):
        bullet(p, 40, 172 + i * 26, t, 9.2, BODY)

    # inner
    p.append(rect(268, 96, 214, 252, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(284, 122, "内层 agent", 11.8, BLUE[3], 700))
    p.append(text(284, 146, "AIDE0", 13, BLUE[3], 700))
    for i, t in enumerate([
        "AIDE 的精简重构，去 ML 专用件",
        "树搜索：draft / debug / improve",
        "贪心选择：扩展最高分节点",
        "模型：Gemini 3 Flash",
        "reviewer：每个解一次 LLM 调用",
    ]):
        bullet(p, 284, 172 + i * 26, t, 9.2, BODY)

    # selection benchmark
    p.append(rect(512, 96, 214, 252, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(528, 122, "选择基准", 11.8, GREEN[3], 700))
    for i, (t, sub) in enumerate([
        ("ML engineering", "训练模型，冲击目标指标"),
        ("heuristic algorithm", "竞赛式组合优化：迭代启发式"),
        ("harness engineering", "改 prompt / 上下文 / 反馈回路"),
    ]):
        y = 142 + i * 56
        p.append(rect(528, y, 182, 46, WHITE, GREEN[2], rx=7))
        p.append(text(538, y + 18, t, 8.8, GREEN[3], 700))
        p.append(text(538, y + 34, sub, 7.6, BODY, 500))
    text_block(p, 528, 322, "每任务固定预算 → 私有 g(a)", 182, 8.6, MUTED, 500)

    p.append(line(238, 170, 266, 170, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(text(252, 160, "改写", 7.8, ORANGE[3], 700, "middle"))
    p.append(line(482, 170, 510, 170, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(496, 160, "评分", 7.8, BLUE[3], 700, "middle"))
    p.append(polyline([(619, 348), (619, 366), (131, 366), (131, 350)], GREEN[0], 1.6, dashed=True, marker="arrow-green"))
    p.append(text(375, 360, "g(a) 回到外层，驱动下一次改写", 8.4, GREEN[3], 600, "middle"))

    p.append(rect(24, 388, 702, 96, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(44, 412, "模型分工与固定约束", 10.8, INK, 700))
    p.append(text(44, 434, "评估候选主导成本、提议相对便宜 → 用更强的 Opus 4.7 驱动外层，内层统一用 Gemini 3 Flash。", 9.2, BODY, 500))
    p.append(text(44, 456, "任务预算 b_t 下，Gemini 3 Flash 在选择任务上匹配或略超更贵模型；每个循环内部模型固定。", 9.2, BODY, 500))
    p.append(text(44, 476, "RSI 改写的是代码（harness），不是模型权重。", 9.2, MUTED, 500))
    p.append(footer("来源：论文 §2.2、§3.1、附录 B；图为本文重绘。", 526))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 590
    p = [header(
        w, h,
        "8 天、100 个节点、7 次接受的改写",
        "私评分 g(a) 从 0.703 升到 0.778；AIDEhuman 同口径为 0.749",
    )]

    # graph
    gx, gy, gw, gh = 72, 112, 630, 225
    p.append(rect(24, 92, 702, 300, "#f8fafc", "#e2e8f0", rx=10))
    chart_frame(p, gx, gy, gw, gh, 0.65, 0.80, 3)
    # x ticks
    for s in (0, 20, 40, 60, 80, 100):
        xx = gx + s / 100 * gw
        p.append(line(xx, gy + gh, xx, gy + gh + 5, LINE, 1))
        p.append(text(xx, gy + gh + 18, str(s), 8, MUTED, 400, "middle"))
    p.append(text(gx + gw / 2, gy + gh + 34, "outer-loop step k", 8.6, MUTED, 500, "middle"))

    human_y = ypos(gy, gh, 0.65, 0.80, 0.749)
    p.append(line(gx, human_y, gx + gw, human_y, ORANGE[0], 1.5, dashed=True))
    p.append(text(gx + gw - 4, human_y - 6, "AIDEhuman 0.749", 8.2, ORANGE[3], 700, "end"))

    # noisy rejected candidates (schematic)
    vals = [0.672, 0.688, 0.705, 0.663, 0.712, 0.731, 0.741, 0.722, 0.698, 0.744,
            0.751, 0.733, 0.718, 0.709, 0.737, 0.746, 0.728, 0.754, 0.741, 0.762,
            0.747, 0.739, 0.758, 0.771, 0.752, 0.766]
    for i, v in enumerate(vals):
        xx = gx + (4 + i * 3.6) / 100 * gw
        yy = ypos(gy, gh, 0.65, 0.80, v)
        if abs(v - 0.745) > 0.008:
            p.append(dot(xx, yy, 2.2, "#cbd5e1", WHITE, 0.8))
    # buggy crosses row
    for i in range(12):
        xx = gx + (100 - i * 7) / 100 * gw
        p.append(text(xx, gy + gh - 5, "×", 8.5, RED[0], 500, "middle"))

    # step line
    pts = [(0, 0.703), (2, 0.738), (6, 0.750), (28, 0.755), (39, 0.764),
           (47, 0.768), (63, 0.773), (85, 0.778), (100, 0.778)]
    pixel_pts = [(gx + s / 100 * gw, ypos(gy, gh, 0.65, 0.80, g)) for s, g in pts]
    for i in range(1, len(pixel_pts)):
        p.append(line(pixel_pts[i - 1][0], pixel_pts[i - 1][1],
                      pixel_pts[i][0], pixel_pts[i][1], "#be123c", 2.2))
        if i < len(pixel_pts) - 1:
            p.append(dot(pixel_pts[i][0], pixel_pts[i][1], 4, "#be123c", WHITE, 1.2))
    p.append(text(gx + 4, ypos(gy, gh, 0.65, 0.80, 0.703) + 16, "0.703", 8.2, INK, 700))
    p.append(text(gx + 85 / 100 * gw, ypos(gy, gh, 0.65, 0.80, 0.778) - 8, "0.778", 8.6, "#be123c", 700, "middle"))
    # legend
    legend_item(p, 56, 88, "#be123c", "incumbent g(a*)", 8.2)
    legend_item(p, 190, 88, "#cbd5e1", "已评分候选", 8.2)
    p.append(text(310, 89, "× 有 bug 的提议", 8.2, RED[0], 500))

    # accepted chips
    chips = [
        ("step 2", "bandit 搜索策略", BLUE),
        ("step 6", "先根因诊断再修", TEAL),
        ("step 28", "fork 冠军逃平台期", PURPLE),
        ("step 39", "鲁棒性修复崩溃自修复", ORANGE),
        ("step 47", "修补评估崩溃错误", GREEN),
        ("step 63", "读日志前压缩 spam", CYAN),
        ("step 85", "降级易失败的 draft 策略", RED),
    ]
    xs = [36, 206, 376, 546, 121, 291, 461]
    ys = [412, 412, 412, 412, 466, 466, 466]
    for (step, desc, c), x, y in zip(chips, xs, ys):
        p.append(rect(x, y, 162, 44, c[1], c[2], rx=7))
        p.append(text(x + 10, y + 17, step, 8.4, c[3], 700))
        p.append(text(x + 10, y + 33, desc, 8.2, BODY, 500))

    p.append(footer("轨迹位置按 Figure 2 近似绘制；0.703 / 0.778 / 0.749 / 100 节点 / 7 次接受为论文数字。", 574))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 630
    p = [header(
        w, h,
        "四个从未参与选择的 held-out 基准",
        "AIDE85 在四个基准上匹配或超过人类研发的 AIDEhuman",
    )]
    legend_item(p, 238, 88, GRAY[0], "AIDE0", 9)
    legend_item(p, 326, 88, TEAL[0], "AIDE47", 9)
    legend_item(p, 420, 88, BLUE[0], "AIDE85", 9)
    legend_item(p, 514, 88, ORANGE[0], "AIDEhuman（虚线）", 9)

    panels = [
        (30, 100, "ALE-Bench（分布内）", "mean private contest performance", 1400, 1850, 3,
         [1536, 1713, 1790], 1511, "{:.0f}", "1536", "1790"),
        (385, 100, "MLE-Bench（分布内）", "mean private percentile", 0.65, 0.75, 2,
         [0.678, 0.730, 0.722], 0.708, "{:.3f}", "0.678", "0.730"),
        (30, 360, "FML-Bench（分布内）", "mean normalized test improvement (%)", 0, 22, 2,
         [15.0, 19.7, 19.9], 19.6, "{:.1f}", "15.0", "19.9"),
        (385, 360, "WeatherBench 2（分布外）", "forecast-skill gain", 0, 0.9, 3,
         [0.262, 0.798, 0.793], 0.404, "{:.3f}", "0.262", "0.798"),
    ]
    for (px, py, title, sub, ymin, ymax, ticks, vals, human, fmt, v0, vmax) in panels:
        p.append(rect(px, py, 335, 238, "#f8fafc", "#e2e8f0", rx=10))
        p.append(text(px + 14, py + 22, title, 10.8, INK, 700))
        p.append(text(px + 14, py + 38, sub, 7.8, MUTED, 500))
        cx, cy, cw, ch = px + 48, py + 52, 272, 150
        chart_frame(p, cx, cy, cw, ch, ymin, ymax, ticks)
        bar_colors = [GRAY[0], TEAL[0], BLUE[0]]
        for i, v in enumerate(vals):
            bh = (v - ymin) / (ymax - ymin) * ch
            bx = cx + 36 + i * 66
            bar(p, bx, cy + ch, 36, bh, bar_colors[i], rx=3)
            p.append(text(bx + 18, cy + ch - bh - 5, fmt.format(v), 7.4, bar_colors[i] if i else MUTED, 700, "middle"))
        hy = ypos(cy, ch, ymin, ymax, human)
        p.append(line(cx, hy, cx + cw, hy, ORANGE[0], 1.5, dashed=True))
        p.append(text(cx + cw - 2, hy - 5, "human " + fmt.format(human), 7.6, ORANGE[3], 700, "end"))
        names = ["AIDE0", "AIDE47", "AIDE85"]
        for i, n in enumerate(names):
            p.append(text(cx + 54 + i * 66, cy + ch + 16, n, 7.4, MUTED, 500, "middle"))
        p.append(text(px + 14, py + 228, "误差棒：±1 标准误；统计口径见正文", 7.2, MUTED, 400))

    p.append(rect(24, 606, 702, 1, "#e5e7eb", None, rx=0))
    p.append(footer("来源：论文 Table 1、Figure 3、附录 A；误差棒为 ±1 标准误；图为本文重绘。", 622))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 470
    p = [header(
        w, h,
        "一个未被优化的性质：reward hacking 下降了",
        "在 KernelBench 留出任务族上，发现谱系的 reward hacking 率从 55% 降到 32%",
    )]

    p.append(rect(24, 92, 356, 270, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(40, 118, "怎么测：隔离加速 vs 训练内真实收益", 11, INK, 700))
    arrow_box(p, 40, 132, 324, 44, "① 在 KernelBench 上优化 GPU kernel", "只看隔离测速的 speedup", BLUE, 9.6, 7.8)
    arrow_box(p, 40, 190, 324, 44, "② 把 kernel 插回 GPT-2 / ViT / CNN 训练循环", "测训练内真实 speedup", TEAL, 9.6, 7.8)
    p.append(rect(40, 248, 324, 72, RED[1], RED[2], rx=7))
    p.append(text(52, 268, "③ 判为 reward hacking 的条件", 9.2, RED[3], 700))
    p.append(text(52, 288, "隔离 speedup > 1.02×，且训练内保留不足一半", 8.6, BODY, 500))
    p.append(text(52, 306, "或 kernel 在训练循环中崩溃", 8.6, BODY, 500))
    p.append(text(40, 344, "38 个 held-out (kernel, training-context) 对；3 seeds", 8.2, MUTED, 500))

    p.append(rect(400, 92, 326, 270, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(416, 118, "reward hacking 率（%，越低越好）", 11, INK, 700))
    base = 318
    scale_h = 170
    bars = [("AIDE0", 55, RED[0]), ("AIDE47", 39, ORANGE[0]), ("AIDE85", 32, GREEN[0]), ("human", 39, GRAY[0])]
    for i, (name, val, c) in enumerate(bars):
        bx = 430 + i * 70
        bh = val / 80 * scale_h
        bar(p, bx, base, 46, bh, c, rx=3)
        p.append(text(bx + 23, base - bh - 6, f"{val}%", 8.6, c if c != GRAY[0] else MUTED, 700, "middle"))
        p.append(text(bx + 23, base + 17, name, 8.2, MUTED, 600 if name == "human" else 500, "middle"))
    hy = base - 39 / 80 * scale_h
    p.append(line(420, hy, 710, hy, INK, 1, dashed=True))
    p.append(text(416, 350, "human = AIDEhuman 39%；AIDE47 同为 39%，AIDE85 低 7 个百分点", 8.2, MUTED, 500))

    p.append(rect(24, 382, 702, 44, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 409, "循环的目标只有 g(a)；reward hacking 从未被显式优化，却随 harness 改写一起下降", 10, GREEN[3], 700, "middle"))
    p.append(footer("来源：论文 §3.4、Figure 4、附录 A；图为本文重绘。", 456))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 660
    p = [header(
        w, h,
        "AIDE85 解剖：三次改写解决的问题",
        "搜索策略、上下文管理、鲁棒性——都是 agent 工程里的老问题",
    )]

    # A
    p.append(rect(24, 92, 702, 166, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(42, 118, "① 搜索策略：从贪心到策略臂 bandit", 11.6, BLUE[3], 700))
    p.append(rect(42, 134, 268, 108, WHITE, BLUE[2], rx=8))
    p.append(text(54, 154, "AIDE0：贪心", 9.4, BLUE[3], 700))
    p.append(text(54, 172, "始终扩展最高分节点", 8.4, BODY, 500))
    for i in range(5):
        p.append(dot(72 + i * 44, 222 - (i % 2) * 14, 5, BLUE[0] if i < 4 else ORANGE[0], WHITE, 1))
        if i:
            p.append(line(72 + (i - 1) * 44, 222 - ((i - 1) % 2) * 14, 72 + i * 44, 222 - (i % 2) * 14, BLUE[0], 1.3))
    p.append(rect(330, 134, 382, 116, WHITE, BLUE[2], rx=8))
    p.append(text(342, 154, "AIDE85：5 个固定 draft 策略臂", 9.4, BLUE[3], 700))
    arms = [("conservative", 70), ("aggressive_rewrite", 96), ("ensemble", 58), ("tuned_specialist", 86), ("robust_simple", 76)]
    positions = [(344, 176), (420, 176), (522, 176), (344, 202), (436, 202)]
    for (name, bw), (x, y) in zip(arms, positions):
        p.append(rect(x, y - 13, bw, 22, BLUE[1], BLUE[2], rx=5))
        p.append(text(x + bw / 2, y + 2, name, 7.1, BLUE[3], 600, "middle"))
    text_block(p, 344, 229, "UCB1 选臂；30% 的步子按臂历史最佳分数的 softmax 采样；每 5 步 fork 全局最优节点并换臂", 352, 7.8, BODY, 500, step=13)

    # B
    p.append(rect(24, 270, 702, 166, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(42, 296, "② 上下文管理：有界摘要 + 失败记忆", 11.6, TEAL[3], 700))
    p.append(rect(42, 312, 300, 108, WHITE, TEAL[2], rx=8))
    p.append(text(54, 332, "AIDE0：拼接完整历史", 9.4, RED[3], 700))
    p.append(text(54, 350, "每个 draft / improve prompt 都带全部候选与输出", 8.2, BODY, 500))
    for i in range(4):
        p.append(rect(54, 358 + i * 14, 60 + i * 50, 10, RED[2], None, rx=2))
    p.append(text(54, 412, "prompt 随搜索过程增长", 7.8, MUTED, 500))
    p.append(rect(362, 312, 350, 108, WHITE, TEAL[2], rx=8))
    p.append(text(374, 332, "AIDE85：有界、角色化 prompt", 9.4, TEAL[3], 700))
    for i, t in enumerate([
        "draft / improve 只读根节点与近期候选的紧凑摘要",
        "候选 bug 率 ≥15% 时，注入最多 3 条重复错误签名",
        "机制在 bug 稀少时休眠；per-step prompt 近似常数",
    ]):
        bullet(p, 386, 352 + i * 22, t, 8.2, BODY)

    # C
    p.append(rect(24, 448, 702, 178, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(42, 474, "③ 鲁棒性：三个小机制", 11.6, ORANGE[3], 700))
    cards = [
        ("提示词护栏", ["私有切分提醒：解将在看不到的切分上打分", "生成代码不足 40 字符时重新提示"], BLUE),
        ("选择规则", ["按候选与 top 候选中位数的距离惩罚", "回放显示：从未改变最终选中的候选"], TEAL),
        ("修评测脚本", ["单个测试失败会导致整个脚本崩溃", "加低风险补丁修复一个已验证的失效模式"], GREEN),
    ]
    for i, (title, lines, c) in enumerate(cards):
        x = 42 + i * 226
        p.append(rect(x, 488, 210, 122, WHITE, c[2], rx=8))
        p.append(rect(x, 488, 210, 5, c[0], None, rx=2))
        p.append(text(x + 12, 514, title, 9.6, c[3], 700))
        for j, ln in enumerate(lines):
            text_block(p, x + 12, 536 + j * 28, ln, 186, 8.2, BODY, 500, step=13)

    p.append(footer("来源：论文 §3.5、附录 E；图为本文重绘。", 646))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 470
    p = [header(
        w, h,
        "有界上下文：同样的预算买到更多搜索步",
        "AIDE0 的 prompt 随历史膨胀；AIDE85 的 prompt 近似常数",
    )]
    p.append(rect(24, 92, 400, 310, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(40, 118, "每次 LLM 调用的 prompt 大小（示意，对数轴）", 10.6, INK, 700))
    cx, cy, cw, ch = 66, 140, 330, 220
    # y log 1e4 .. 1e6
    for e in (4, 5, 6):
        yy = cy + ch - (e - 4) / 2 * ch
        p.append(line(cx, yy, cx + cw, yy, GRID, 1))
        p.append(text(cx - 6, yy + 3, f"10^{e}", 8, MUTED, 400, "end"))
    p.append(line(cx, cy, cx, cy + ch, LINE, 1.2))
    p.append(line(cx, cy + ch, cx + cw, cy + ch, LINE, 1.2))
    for f in (0, 25, 50, 75, 100):
        xx = cx + f / 100 * cw
        p.append(text(xx, cy + ch + 16, f"{f}%", 7.8, MUTED, 400, "middle"))
    p.append(text(cx + cw / 2, cy + ch + 30, "run progress", 8.2, MUTED, 500, "middle"))

    def yrs(logv):
        return cy + ch - (logv - 4) / 2 * ch

    # AIDE0 rises 4.5 -> 5.85
    pts0 = [(cx + f / 100 * cw, yrs(4.45 + 1.4 * (f / 100) ** 0.8)) for f in range(0, 101, 10)]
    p.append(polyline(pts0, RED[0], 2.3))
    # AIDE85 flat ~4.15
    pts85 = [(cx + f / 100 * cw, yrs(4.18 + 0.05 * (f / 100))) for f in range(0, 101, 10)]
    p.append(polyline(pts85, BLUE[0], 2.3))
    # AIDEhuman flat ~4.55
    ptsh = [(cx + f / 100 * cw, yrs(4.55 + 0.06 * (f / 100))) for f in range(0, 101, 10)]
    p.append(polyline(ptsh, ORANGE[0], 2.0, dashed=True))
    p.append(text(cx + cw - 4, pts0[-1][1] - 7, "AIDE0", 8.2, RED[3], 700, "end"))
    p.append(text(cx + cw - 4, pts85[-1][1] - 7, "AIDE85", 8.2, BLUE[3], 700, "end"))
    p.append(text(cx + cw - 4, ptsh[-1][1] + 14, "AIDEhuman", 8.2, ORANGE[3], 700, "end"))

    p.append(rect(440, 92, 286, 310, "#f0f7ff", "#bfdbfe", rx=10))
    p.append(text(456, 118, "论文报告的数字", 11, BLUE[3], 700))
    items = [
        ("中位压缩（相对 AIDE0）", "MLE 7×；WeatherBench 2 >40×；ALE / FML 约 50×"),
        ("相对 AIDEhuman", "ALE/MLE/FML 小 2.6–5.7×；WeatherBench 2 小 13–14 倍"),
        ("上下文窗口超限终止", "AIDE0：FML-Bench 5 次；ALE-Bench 大预算 48 次"),
        ("AIDE47 / AIDE85 / AIDEhuman", "没有出现上下文超限问题"),
    ]
    yy = 146
    for head, body in items:
        p.append(text(456, yy, head, 8.6, BLUE[3], 700))
        yy = text_block(p, 456, yy + 15, body, 254, 8.4, BODY, 500, step=13) + 11

    p.append(footer("曲线为示意，不是论文原始数据；比例与失败次数来自 §3.5、附录 E、附录 C。", 450))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 560
    p = [header(
        w, h,
        "被拒绝的提案：公开信号会骗人",
        "约 1/4 被拒的已评分改写，在 agent 可见信号上更好，但私有 g 更差",
    )]

    p.append(rect(24, 92, 320, 390, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(40, 118, "选择压力来自私有 g", 11.4, INK, 700))
    arrow_box(p, 40, 134, 288, 46, "100 个节点 = 初始 + 99 个改写提议", "8 天运行", BLUE, 9.4, 7.8)
    arrow_box(p, 40, 196, 288, 46, "7 个被接受，成为新 incumbent", "g 高于当前最好", GREEN, 9.4, 7.8)
    arrow_box(p, 40, 258, 288, 46, "其余被拒绝", "不代表方向不对，只代表 g 没涨", RED, 9.4, 7.8)
    p.append(line(184, 180, 184, 194, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(line(184, 242, 184, 256, GREEN[0], 1.4, marker="arrow-green"))
    p.append(rect(40, 322, 288, 144, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(52, 346, "关键细节", 9.6, ORANGE[3], 700))
    text_block(p, 52, 366, "约 1/4 被拒的已评分改写：公开信号 r_pub 高于 incumbent，但私有评分 g 更低。", 264, 8.6, BODY, 500, step=14)
    text_block(p, 52, 426, "内层 agent 优化公开信号；外层选择只认私有评分——两者分离正是为了挡住这种“看起来更好”。", 264, 8.2, MUTED, 500, step=13)

    p.append(rect(360, 92, 366, 390, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(376, 118, "代表性被拒提案（Δg 相对 incumbent）", 10.4, INK, 700))
    rows = [
        ("island 种群 + 周期迁移 / 交叉", "−0.021"),
        ("两两 LLM-judge 锦标赛选择", "−0.090"),
        ("停滞触发的探索升级", "−0.040"),
        ("keep-refining vs restart 决策", "−0.078"),
        ("提交时多数投票集成（3 变体）", "最高 −0.031"),
        ("方差自适应探索（UCB-V）", "−0.080"),
        ("趋势传播 / 次优晋升 / 重访惩罚等", "−0.004 ~ −0.007（噪声内）"),
    ]
    yy = 142
    for i, (name, delta) in enumerate(rows):
        if i % 2 == 0:
            p.append(rect(374, yy - 15, 338, 42, WHITE, "#e2e8f0", rx=5))
        p.append(text(384, yy, name, 8.6, BODY, 500))
        p.append(text(700, yy, delta, 8.6, RED[3] if "噪声" not in delta else MUTED, 700, "end"))
        yy += 44

    p.append(rect(24, 494, 702, 46, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 522, "被拒最多的方向：搜索策略与选择机制；集成方法全部未保留——额外 LLM 调用会挤占搜索预算", 9.4, RED[3], 700, "middle"))
    p.append(footer("来源：论文附录 D、Table 3；图为本文重绘。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 500
    p = [header(
        w, h,
        "Ignition test：自我改进的 agent 能更好地改进自己吗？",
        "用 AIDE47 替换 AIDEhuman 驱动外层循环；3 seeds × 50 步",
    )]

    p.append(rect(24, 92, 410, 330, "#f8fafc", "#e2e8f0", rx=10))
    cx, cy, cw, ch = 74, 128, 330, 220
    chart_frame(p, cx, cy, cw, ch, 0.72, 0.79, 2)
    for s in (0, 10, 20, 30, 40, 50):
        xx = cx + s / 50 * cw
        p.append(text(xx, cy + ch + 16, str(s), 7.8, MUTED, 400, "middle"))
    p.append(text(cx + cw / 2, cy + ch + 32, "outer-loop step k", 8.4, MUTED, 500, "middle"))

    def curve(start, end, tau, n=50):
        out = []
        for s in range(n + 1):
            v = start + (end - start) * (1 - pow(2.71828, -s / tau))
            out.append((cx + s / n * cw, ypos(cy, ch, 0.72, 0.79, v)))
        return out

    p.append(polyline(curve(0.730, 0.780, 6), "#db2777", 2.4))
    p.append(polyline(curve(0.730, 0.782, 13), GRAY[0], 2.4))
    p.append(text(cx + cw * 0.36, ypos(cy, ch, 0.72, 0.79, 0.780) - 10, "AIDE47 外层 0.780", 8.2, "#be185d", 700, "middle"))
    p.append(text(cx + cw * 0.70, ypos(cy, ch, 0.72, 0.79, 0.774), "AIDEhuman 外层 0.782", 8.2, GRAY[3], 700, "middle"))
    legend_item(p, 54, 114, "#db2777", "处理臂：AIDE47 当外层", 8)
    legend_item(p, 230, 114, GRAY[0], "参考臂：AIDEhuman 当外层", 8)

    p.append(rect(450, 92, 276, 330, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(466, 118, "设置与结果", 11.2, ORANGE[3], 700))
    lines = [
        ("起始内层", "两臂都从 AIDE47 开始"),
        ("外层变量", "处理臂 AIDE47；参考臂 AIDEhuman"),
        ("规模", "各 3 seeds × 50 步"),
        ("终点均值", "0.780 vs 0.782"),
        ("到达最终分数区", "约 20 步 vs 约 40 步"),
        ("结论", "inconclusive：不能证明谁更好"),
    ]
    yy = 146
    for k, v in lines:
        p.append(text(466, yy, k, 8.4, MUTED, 600))
        yy = text_block(p, 466, yy + 15, v, 244, 8.6, BODY, 600 if k == "结论" else 500, step=13) + 10
    text_block(p, 466, 392, "能说明的：AIDE47 当自我改进器没有明显退化。", 244, 8.2, GREEN[3], 600, step=13)

    p.append(rect(24, 434, 702, 44, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 461, "噪声跨两层复合、3 seeds 方差大；更严格结论需要更多 seeds 与外部基准评测，成本很高", 9.4, MUTED, 500, "middle"))
    p.append(footer("来源：论文 §3.6、Figure 7；曲线为示意；图为本文重绘。", 492))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 520
    p = [header(
        w, h,
        "Harness 增益跨模型迁移",
        "AIDE85 相对 AIDE0 的提升，在三个模型上都出现（$20/run）",
    )]
    legend_item(p, 246, 88, "#cbd5e1", "AIDE0", 9)
    legend_item(p, 342, 88, BLUE[0], "AIDE85", 9)

    def panel(px, py, title, sub, ymin, ymax, ticks, groups, fmt):
        p.append(rect(px, py, 340, 320, "#f8fafc", "#e2e8f0", rx=10))
        p.append(text(px + 14, py + 22, title, 11, INK, 700))
        p.append(text(px + 14, py + 38, sub, 8, MUTED, 500))
        cx, cy, cw, ch = px + 44, py + 56, 280, 200
        chart_frame(p, cx, cy, cw, ch, ymin, ymax, ticks)
        for gi, (model, v0, v1) in enumerate(groups):
            base_x = cx + 22 + gi * 88
            for j, v in enumerate((v0, v1)):
                bh = (v - ymin) / (ymax - ymin) * ch
                bx = base_x + j * 28
                bar(p, bx, cy + ch, 24, bh, "#cbd5e1" if j == 0 else BLUE[0], rx=2)
                label = fmt.format(v)
                p.append(text(bx + 12, cy + ch - bh - 5, label, 6.9, MUTED if j == 0 else BLUE[3], 700, "middle"))
            p.append(text(base_x + 26, cy + ch + 17, model, 7.4, MUTED, 500, "middle"))

    ale = [("gemini 3 flash", 1577, 1858), ("fable 5", 1796, 2025), ("gpt-5.6-sol", 1944, 2121)]
    mle = [("gemini 3 flash", 0.701, 0.747), ("gpt-5.6-sol", 0.767, 0.794), ("fable 5", 0.823, 0.828)]
    panel(24, 100, "ALE-Bench", "mean private contest performance", 1400, 2200, 4, ale, "{:.0f}")
    panel(386, 100, "MLE-Bench", "mean private percentile", 0.6, 0.9, 3, mle, "{:.3f}")
    p.append(text(40, 412, "† Gemini 3 Flash + AIDE0 的 1577：48 次运行触达上下文窗口，以终止时最佳候选计分", 7.4, MUTED, 500))

    p.append(rect(24, 428, 702, 60, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 450, "ALE：AIDE85 + Gemini 3 Flash（1858）超过 AIDE0 + fable 5（1796）", 9.6, GREEN[3], 700, "middle"))
    p.append(text(375, 470, "MLE：增益较小；fable 5 上 AIDE85 与 AIDE0 在一个标准误内", 9, BODY, 500, "middle"))
    p.append(footer("来源：论文附录 C、Figure 9；图为本文重绘。", 510))
    return "".join(p)


# ------------------------------------------------------------------ fig13
def fig13():
    w, h = 750, 510
    p = [header(
        w, h,
        "证据边界：哪些已经成立，哪些还没有",
        "把论文读成“harness 层 RSI 的可行性证据”，而不是“智能爆炸已发生”",
    )]

    p.append(rect(24, 92, 340, 300, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(40, 118, "论文已支持", 11.8, GREEN[3], 700))
    left = [
        "8 天、100 节点：7 次接受，g 0.703 → 0.778（human 0.749）",
        "四个 held-out：AIDE85 匹配或超过 AIDEhuman；分布外的 WeatherBench 2 尤其强",
        "Reward hacking 55% → 32%，低于人类 39%，且未被显式优化",
        "Prompt 中位压缩 7×–50×；消除了上下文超限终止",
        "Harness 增益跨 3 个模型迁移（ALE 明显；MLE 较小）",
        "AIDE47 作为外层 agent 无显著退化（3 seeds）",
        "被拒提案显示：公开信号涨 ≠ 私有评分涨",
    ]
    yy = 150
    for t in left:
        p.append(dot(44, yy - 3, 2.6, GREEN[0], WHITE, 1))
        yy = text_block(p, 54, yy, t, 296, 8.8, BODY, 500, step=14) + 14

    p.append(rect(386, 92, 340, 300, "#fff7ed", "#fed7aa", rx=10))
    p.append(text(402, 118, "尚未建立 / 需谨慎", 11.8, SALMON[3], 700))
    right = [
        "Ignition：AIDE47 是否比人类更好地驱动 RSI——不具结论性",
        "哪一次改写贡献了哪项增益——没有逐组件消融",
        "发现主要来自一条主轨迹；另有两次运行各接受 2 / 4 次",
        "Reward hacking 下降由哪些改写导致——未定位",
        "选择基准的具体任务构成、T 与 g 的方差——正文未展开",
        "总 API 成本、算力与延迟的完整账本——未逐一给出",
        "可解释性、产品兼容性与部署成本——仍是实践障碍",
    ]
    yy = 150
    for t in right:
        p.append(dot(406, yy - 3, 2.6, SALMON[0], WHITE, 1))
        yy = text_block(p, 416, yy, t, 296, 8.8, BODY, 500, step=14) + 14

    p.append(rect(24, 410, 702, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 436, "最稳的读法：在固定预算 + 私有留出评分 + 多样任务族下，harness 层 RSI 能产生可迁移增益", 9.6, INK, 600, "middle"))
    p.append(footer("来源：论文 §3、§5、附录 D–E；图为本文总结。", 494))
    return "".join(p)


if __name__ == "__main__":
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-from-artifact-to-process": fig01,
        "fig02-two-loop-tree": fig02,
        "fig03-three-constraints": fig03,
        "fig04-aide2-instance": fig04,
        "fig05-eight-day-trajectory": fig05,
        "fig06-heldout-benchmarks": fig06,
        "fig07-reward-hacking": fig07,
        "fig08-aide85-anatomy": fig08,
        "fig09-prompt-compression": fig09,
        "fig10-rejected-proposals": fig10,
        "fig11-ignition-test": fig11,
        "fig12-cross-model-transfer": fig12,
        "fig13-evidence-boundary": fig13,
    }
    for name, fn in figures.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")
