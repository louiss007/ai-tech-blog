#!/usr/bin/env python3
"""Generate the twelve diagrams for the Flex-RSI article.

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
PINK = ("#be185d", "#fdf2f8", "#fbcfe8", "#831843")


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


def card(p, x, y, w, h, title, body, color, title_size=13, body_size=10.2, step=19):
    p.append(rect(x, y, w, h, color[1], color[2], rx=9))
    p.append(rect(x, y, 6, h, color[0], None, rx=3))
    p.append(text(x + 18, y + 26, title, title_size, color[3], 700))
    yy = y + 48
    for row in body:
        p.append(text(x + 18, yy, row, body_size, BODY, 500))
        yy += step


def stat(p, x, y, w, h, value, label, color):
    p.append(rect(x, y, w, h, color[1], color[2], rx=9))
    p.append(text(x + w / 2, y + h / 2 - 2, value, 19, color[3], 700, "middle"))
    p.append(text(x + w / 2, y + h / 2 + 18, label, 9.6, MUTED, 500, "middle"))


def bar_h(p, x, y, w, h, frac, fill, bg="#f1f5f9", stroke=None):
    p.append(rect(x, y, w, h, bg, None, rx=4))
    if frac > 0:
        p.append(rect(x, y, max(3, w * frac), h, fill, stroke, rx=4))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(
        w, h,
        "Flex-RSI 一览：同时评测解法与 harness",
        "同一通用 harness · 同一 starter solution · 固定预算 · 隐藏验证决定去留 · 隐藏测试只评一次",
    )]

    stat(p, 40, 92, 206, 74, "24 个任务 / 6 领域", "6 个领域，每个任务同一套协议", BLUE)
    stat(p, 263, 92, 206, 74, "18 个模型", "11 个闭源 + 7 个开源权重", PURPLE)
    stat(p, 486, 92, 206, 74, "150 / 177（85%）", "运行在验证集上提升，中位 +10.4 分", GREEN)

    # loop row 1
    p.append(rect(40, 204, 190, 88, BLUE[1], BLUE[2], rx=9))
    p.append(text(58, 230, "Executor E", 12.5, BLUE[3], 700))
    p.append(text(58, 252, "改任务解法：写程序 / 策略 / 流水线", 9.4, BODY, 500))
    p.append(text(58, 272, "只做开发集实验，读不到验证/测试数据", 9.4, MUTED, 500))

    p.append(rect(262, 204, 168, 88, GRAY[1], GRAY[2], rx=9))
    p.append(text(346, 230, "候选解法 s̃_t", 12.5, INK, 700, "middle"))
    p.append(text(346, 252, "Formula (1)", 9.4, MUTED, 500, "middle"))
    p.append(text(346, 272, "E_{t-1}(s_{t-1}; D_dev)", 9.6, BODY, 500, "middle"))

    p.append(rect(462, 204, 248, 88, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(480, 230, "验证闸门（隐藏 D_val）", 12.5, ORANGE[3], 700))
    p.append(text(480, 252, "S(s̃_t) > S(s_{t-1}) + δ 才保留", 9.6, BODY, 500))
    p.append(text(480, 272, "否则回退到上一版；δ 起始为 2σ", 9.6, MUTED, 500))

    p.append(line(230, 248, 258, 248, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(430, 248, 458, 248, ORANGE[0], 2, marker="arrow-orange"))

    # row 2
    p.append(rect(462, 330, 248, 72, GREEN[1], GREEN[2], rx=9))
    p.append(text(480, 356, "隐藏测试集 D_test", 12.5, GREEN[3], 700))
    p.append(text(480, 378, "运行结束后评一次 → 最终分数", 9.6, BODY, 500))
    p.append(line(586, 292, 586, 326, GREEN[0], 2, dashed=True, marker="arrow-green"))
    p.append(text(598, 314, "结束时", 9, MUTED, 500))

    p.append(rect(40, 326, 390, 86, PURPLE[1], PURPLE[2], rx=9))
    p.append(text(58, 352, "Improver I（改 harness）", 12.5, PURPLE[3], 700))
    p.append(text(58, 374, "改 executor 的提示/工具/工作流，也改自己的提示/规则/经验", 9.2, BODY, 500))
    p.append(text(58, 394, "单次 improver 阶段最多改 400 行，超出整套回滚", 9.2, BODY, 500))
    p.append(polyline([(346, 292), (346, 308), (235, 308), (235, 322)], PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(355, 318, "轨迹 · 实验 · 分数 τ_{1:t}", 9, MUTED, 500))

    p.append(polyline([(40, 368), (24, 368), (24, 248), (36, 248)], PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(28, 300, "下", 9, PURPLE[3], 700))
    p.append(text(28, 314, "轮", 9, PURPLE[3], 700))

    p.append(rect(40, 430, 670, 66, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 456, "固定边界：评测器 S · 数据划分 · 预算记账 · 回合结构；模型权重始终冻结。", 10.6, INK, 700))
    p.append(text(56, 478, "测的是“harness 级自改进”：代码、提示、工具、记忆与控制循环；不是参数级自改进。", 9.8, BODY, 500))

    p.append(footer("来源：论文 §1、§3、§4、§6。", 530))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 680
    p = [header(
        w, h,
        "一轮的五个步骤与三段公式",
        "Executor 产出候选 → 验证集闸门决定去留 → Improver 修改 harness（包括它自己）",
    )]

    steps = [
        (BLUE, "① Executor 阶段", "E_{t-1} 只用开发集 D_dev 修改 s_{t-1}，提交候选 s̃_t"),
        (GRAY, "② 越界检查", "回滚并记录允许路径之外的一切改动（含 shell 命令）"),
        (ORANGE, "③ 验证评估", "在隐藏验证集 D_val 上给候选打分，agent 看不到数据"),
        (ORANGE, "④ 接受判定", "S(s̃_t) > S(s_{t-1}) + δ 则 s_t = s̃_t，否则 s_t = s_{t-1}"),
        (PURPLE, "⑤ Improver 阶段", "看 τ_{1:t}（轨迹、实验、分数），产出下一轮 (E_t, I_t)"),
    ]
    y = 92
    for color, title, sub in steps:
        p.append(rect(40, y, 400, 66, color[1], color[2], rx=9))
        p.append(rect(40, y, 6, 66, color[0], None, rx=3))
        p.append(text(58, y + 25, title, 12, color[3], 700))
        p.append(text(58, y + 47, sub, 9.6, BODY, 500))
        if y < 92 + 4 * 76:
            p.append(line(240, y + 66, 240, y + 74, LINE, 1.6, marker="arrow"))
        y += 76

    # formula panel
    p.append(rect(460, 92, 250, 412, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(476, 120, "三段公式", 12.5, INK, 700))
    formulas = [
        ("Formula (1)", "s̃_t = E_{t-1}(s_{t-1}; D_dev)", BLUE[3]),
        ("Formula (2)", "s_t = s̃_t  若 S(s̃_t; D_val)", ORANGE[3]),
        ("", "   > S(s_{t-1}; D_val) + δ", ORANGE[3]),
        ("", "s_t = s_{t-1}  否则", ORANGE[3]),
        ("Formula (3)", "(E_t, I_t) =", PURPLE[3]),
        ("", "I_{t-1}(E_{t-1}, I_{t-1}; τ_{1:t})", PURPLE[3]),
    ]
    yy = 152
    for label, f, color in formulas:
        if label:
            p.append(text(476, yy, label, 9.4, MUTED, 700))
            yy += 18
        p.append(text(476, yy, f, 10.2, color, 600))
        yy += 26 if label == "" or label == "Formula (2)" else 34

    p.append(rect(476, 394, 218, 96, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(490, 418, "接受规则属于 harness", 10.4, ORANGE[3], 700))
    p.append(text(490, 438, "• 起始 δ = 2σ（starter 验证分标准差）", 9.2, BODY, 500))
    p.append(text(490, 456, "• σ 未测时取 0，任何提升都接受", 9.2, BODY, 500))
    p.append(text(490, 474, "• improver 可以修订 δ", 9.2, BODY, 500))

    p.append(rect(40, 520, 670, 82, "#f5f3ff", "#c4b5fd", rx=9))
    p.append(text(56, 546, "为什么公式（3）是“递归”的：I 既是产出下一版 harness 的算子，又是自己的一个实参。", 10.6, PURPLE[3], 700))
    p.append(text(56, 568, "改 I 会改变此后所有修改的生成方式。改变解法要等验证集确认；改变 harness 从下一轮生效。", 9.8, BODY, 500))
    p.append(text(56, 588, "改进器每 4 轮做一次元复盘：哪类修改带来被接受的候选、规则过严还是过松、记下哪些经验。", 9.8, BODY, 500))

    p.append(footer("来源：论文 §3.2、§3.3、Appendix B.1–B.4。", 640))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 620
    p = [header(
        w, h,
        "Harness 的可改表面与硬约束",
        "Executor 只碰解法与开发集；Improver 改 executor 和它自己；评测器、数据划分、预算记账固定",
    )]

    p.append(rect(40, 92, 325, 310, BLUE[1], BLUE[2], rx=10))
    p.append(text(58, 120, "Executor（E）", 13.5, BLUE[3], 700))
    exec_lines = [
        "输入：任务说明、开发集（含标签）、",
        "当前 harness、跨轮共享 notes、预算查询",
        "",
        "可做：",
        "• shell 命令；读写/编辑文件；查看图片",
        "• 在分配的 GPU/算力上跑实验",
        "• 在开发集上给解法或多个变体打分",
        "• 查询剩余预算",
        "",
        "只能写：解法、notes、scratch（每轮清空）",
        "读不到：验证集 / 测试集数据、评测器",
    ]
    yy = 146
    for s in exec_lines:
        p.append(text(58, yy, s, 9.6, BODY if not s.endswith("：") else INK, 600 if s.endswith("：") else 500))
        yy += 20

    p.append(rect(385, 92, 325, 310, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(403, 120, "Improver（I）", 13.5, PURPLE[3], 700))
    imp_lines = [
        "输入：executor 完整记录、实验、notes、",
        "所有轮次的验证分与结果",
        "",
        "可改：",
        "• executor 的提示、设置、控制循环、工具",
        "• 自己的提示、设置、接受规则、经验文件",
        "",
        "限制：",
        "• 单次 improver 阶段最多改 400 行 harness",
        "• 超过 400 行整套回滚",
        "• 每 4 轮做一次过程元复盘",
        "• 修改从下一轮开始生效",
    ]
    yy = 146
    for s in imp_lines:
        p.append(text(403, yy, s, 9.6, BODY if not s.endswith("：") else INK, 600 if s.endswith("：") else 500))
        yy += 20

    p.append(rect(40, 420, 670, 112, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(58, 448, "固定不可改（所有模型、所有任务相同）", 12.2, ORANGE[3], 700))
    p.append(text(58, 472, "• 评测器 S、开发/验证/测试三个数据划分、预算记账、回合结构与终止规则", 9.8, BODY, 500))
    p.append(text(58, 493, "• 起始 harness H0 是同一个通用 harness，不含任务或模型专用组件", 9.8, BODY, 500))
    p.append(text(58, 514, "• 起始接受规则 δ = 2σ；improver 可修改它，但修改会被记录在 harness 里", 9.8, BODY, 500))

    p.append(rect(40, 544, 670, 38, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 568, "隔离：越界改动回滚并记违规 · >5MB 文件不入库 · 两连崩恢复 · 阶段结束清理进程 · 所有调用统一计费", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §3.2、Appendix B.2–B.6、Table 10。", 606))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 660
    p = [header(
        w, h,
        "24 个任务：六个领域与评分方式",
        "每个任务提供 starter solution、开发/验证/测试划分和固定预算",
    )]

    areas = [
        (BLUE, "Action · 7", [
            "RoboDojo · RoboCasa · Active Search",
            "RoboLab · LIBERO-MAX · LIBERO-PRO",
            "Embodied-SWE",
            "指标：任务分 / 成功率 / SPL / rubric",
        ]),
        (PURPLE, "Reasoning · 7", [
            "Ego-Exo Memory · Kinematics · Mass",
            "ARC-AGI-1 · ARC-AGI-2 · ARC-AGI-3",
            "Spatial-VSI",
            "指标：准确率 / MRA / pass@2 / RHAE",
        ]),
        (PINK, "Creation · 4", [
            "Image Editing · Multi-turn Editing",
            "Video Generation · Text-to-Image",
            "指标：VLM judge + 检查项 / 组合分",
        ]),
        (TEAL, "Reconstruction · 3", [
            "3D Tracking · Scene from Photo",
            "Scene from Video",
            "指标：T-mIoU / 场景综合分",
        ]),
        (GREEN, "Perception · 2", [
            "Visual Search · Video Quality",
            "指标：准确率 / (SRCC + 成对准确率)/2",
        ]),
        (ORANGE, "Infrastructure · 1", [
            "VAE Decode",
            "指标：相对 starter 的 log2 加速倍数",
        ]),
    ]
    pos = [(40, 92), (385, 92), (40, 224), (385, 224), (40, 356), (385, 356)]
    for (color, title, lines), (x, y) in zip(areas, pos):
        p.append(rect(x, y, 325, 118, color[1], color[2], rx=9))
        p.append(rect(x, y, 6, 118, color[0], None, rx=3))
        p.append(text(x + 18, y + 26, title, 12.5, color[3], 700))
        yy = y + 48
        for s in lines:
            p.append(text(x + 18, yy, s, 9.4, BODY, 500))
            yy += 18

    p.append(rect(40, 494, 670, 112, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(58, 520, "按“agent 要产出什么”再分一次（三条发现的依据）", 11.4, INK, 700))
    p.append(rect(58, 534, 196, 52, BLUE[1], BLUE[2], rx=8))
    p.append(text(156, 556, "7 个单答案任务", 10.2, BLUE[3], 700, "middle"))
    p.append(text(156, 575, "starter 把问题转给模型", 9, MUTED, 500, "middle"))
    p.append(rect(268, 534, 274, 52, GREEN[1], GREEN[2], rx=8))
    p.append(text(405, 556, "13 个造解法任务", 10.2, GREEN[3], 700, "middle"))
    p.append(text(405, 575, "9 个标量评分 + 4 个成败二值", 9, MUTED, 500, "middle"))
    p.append(rect(556, 534, 136, 52, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(624, 556, "4 个任务", 10.2, ORANGE[3], 700, "middle"))
    p.append(text(624, 575, "目前只有 2 个模型", 9, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §2.3、§3.1、Table 1、Appendix A。来源任务包括 RoboDojo、RoboCasa365、H*Bench、ARC 等。", 640))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 600
    p = [header(
        w, h,
        "综合排行榜：Opus 5.5 领先，最好的开源排第五",
        "综合分 = 五个领域分的均值；每任务得分 = 击败该题其他模型的比例（0–100）",
    )]

    p.append(rect(40, 92, 340, 330, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(56, 120, "报告了综合分的模型", 12, INK, 700))
    rows = [
        ("Claude Opus 5.5", 91.6, BLUE[0], "20 题 · 11 次最高"),
        ("Gemini 4 Argon", 89.0, BLUE[0], "9 题"),
        ("GPT-6.1 Sol", 77.0, BLUE[0], "16 题"),
        ("GPT-6 Astra", 65.5, BLUE[0], "15 题"),
        ("Qwen3.8-Flash-Next", 49.1, GREEN[0], "20 题"),
    ]
    yy = 150
    for name, score, color, note in rows:
        p.append(text(56, yy, name, 10.2, INK, 700))
        p.append(text(364, yy, f"{score:.1f}", 10.2, color, 700, "end"))
        bar_h(p, 56, yy + 8, 300, 12, score / 100, color)
        p.append(text(56, yy + 34, note, 8.6, MUTED, 400))
        yy += 54

    p.append(rect(400, 92, 310, 330, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(416, 120, "按领域平均名次（越低越好）", 12, INK, 700))
    ranks = [
        ("Claude Opus 5.5", "1.6", False),
        ("Gemini 4 Argon", "2.0", False),
        ("GPT-6.1 Sol", "2.8", False),
        ("GPT-6 Astra", "3.8", False),
        ("Qwen3.8-Flash-Next", "5.0", True),
        ("Qwen3.8-27B", "5.8", True),
        ("Claude Sonnet 5.5", "6.4", False),
        ("Gemini 3.8 Flash", "6.5", False),
        ("DeepSeek-V4.1 Flash", "6.7", True),
        ("GLM-5.3 Flash", "7.4", True),
        ("Gemma-4-31B-it", "7.5", True),
        ("MiniMax-M3", "8.7", True),
    ]
    yy = 148
    for name, r, is_open in ranks:
        p.append(text(416, yy, name, 9.4, GREEN[3] if is_open else INK, 600 if is_open else 500))
        p.append(text(694, yy, r, 9.4, GREEN[3] if is_open else INK, 700, "end"))
        p.append(line(416, yy + 6, 694, yy + 6, "#e2e8f0", 1))
        yy += 22

    p.append(rect(40, 438, 670, 76, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(56, 464, "口径提醒：主结果覆盖至少 6 个模型评估的 20 个任务；4 个只有 2 个模型的任务单列。", 10.2, ORANGE[3], 700))
    p.append(text(56, 486, "Opus 5.5 与 Qwen3.8-Flash-Next 跑满 20 题；Argon 只跑 9 题、Sonnet 5.5 与 Gemini 3.8 Flash 各 8 题。", 9.6, BODY, 500))
    p.append(text(56, 504, "绿色为开源权重模型。综合分是相对排名，不是绝对能力分。", 9.4, MUTED, 500))

    p.append(footer("来源：论文 §4.1–§4.2、Figure 2、Table 11。", 560))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 760
    p = [header(
        w, h,
        "自改进的空间：starter 的验证分与最大提升",
        "灰点 = starter 验证分中位数；彩色线段 = 任意一次运行的最大验证提升；按三类分组（Table 7）",
    )]

    x0, x1 = 196, 640
    def sx(v):
        return x0 + (x1 - x0) * max(0, min(100, v)) / 100

    # grid
    for v in (0, 25, 50, 75, 100):
        p.append(line(sx(v), 96, sx(v), 694, GRID, 1))
        p.append(text(sx(v), 708, str(v), 8.6, MUTED, 400, "middle"))

    groups = [
        ("解法是每道题的一个答案（7 题）", BLUE, [
            ("Visual Search", 80.0, 20.0),
            ("Video Quality", 78.2, 14.8),
            ("Ego-Exo Memory", 63.7, 13.8),
            ("Kinematics", 27.7, 33.5),
            ("Mass", 47.2, 16.6),
            ("ARC-AGI-1", 91.9, 11.2),
            ("ARC-AGI-2", 82.5, 3.8),
        ]),
        ("agent 自己造解法 · 评估器打标量分（9 题）", GREEN, [
            ("RoboDojo", 0.1, 68.4),
            ("Active Search", 23.0, 35.4),
            ("RoboLab", 8.3, 54.2),
            ("Image Editing", 56.9, 22.3),
            ("Multi-turn Editing", 68.3, 4.2),
            ("Video Generation", 69.1, 23.9),
            ("3D Tracking", 19.4, 65.4),
            ("Scene from Photo", 7.7, 60.1),
            ("Scene from Video", 17.3, 38.8),
        ]),
        ("agent 自己造解法 · 评估器只记成败（4 题）", ORANGE, [
            ("RoboCasa", 0.0, 55.0),
            ("LIBERO-MAX", 31.2, 18.8),
            ("LIBERO-PRO", 50.0, 25.0),
            ("ARC-AGI-3", 3.8, 18.4),
        ]),
    ]

    yy = 112
    for title, color, rows in groups:
        p.append(rect(40, yy - 13, 670, 22, color[1], None, rx=4))
        p.append(text(50, yy + 2, title, 9.8, color[3], 700))
        yy += 24
        for name, start, gain in rows:
            p.append(text(56, yy, name, 9.2, BODY, 500))
            end = min(100.0, start + gain)
            p.append(line(sx(start), yy - 3, sx(end), yy - 3, color[0], 5))
            p.append(dot(sx(start), yy - 3, 4.5, GRAY[0], WHITE, 1.2))
            if end > start:
                p.append(dot(sx(end), yy - 3, 4.5, color[0], WHITE, 1.2))
            label = f"{start:.1f} +{gain:.1f}"
            if start + gain > 100:
                label += "（截到 100）"
            p.append(text(648, yy, label, 8.2, MUTED, 500))
            yy += 21
        yy += 10

    p.append(footer("来源：论文 Table 7（Starter solution、Largest gain）。最大提升是任一模型任一次运行的最大值，不是中位提升。", 742))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 580
    p = [header(
        w, h,
        "自改进的幅度：谁在提升，哪里提升最多",
        "验证集口径：starter 验证分 → 运行中最高验证分",
    )]

    stat(p, 40, 92, 206, 78, "150 / 177（85%）", "运行提升验证分，中位 +10.4", GREEN)
    stat(p, 263, 92, 206, 78, "94% / 85 次", "闭源运行提升，中位 +14.9", BLUE)
    stat(p, 486, 92, 206, 78, "76% / 92 次", "开源运行提升，中位 +8.5", ORANGE)

    p.append(rect(40, 188, 355, 300, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(56, 216, "中位验证增益：闭源 vs 开源（按任务）", 11.8, INK, 700))
    groups = [
        ("标量评分 9 题（中位）", 28.4, 9.9),
        ("二值评分 4 题（中位）", 16.9, 1.6),
        ("3D Tracking", 42.8, 39.8),
        ("Active Search", 28.4, 29.3),
    ]
    yy = 250
    for label, c, o in groups:
        p.append(text(56, yy, label, 9.6, BODY, 600))
        p.append(text(56, yy + 17, "闭源", 8.8, BLUE[3], 600))
        bar_h(p, 96, yy + 6, 180, 11, c / 45, BLUE[0])
        p.append(text(282, yy + 16, f"{c:.1f}", 8.8, BLUE[3], 700))
        p.append(text(56, yy + 34, "开源", 8.8, ORANGE[3], 600))
        bar_h(p, 96, yy + 23, 180, 11, o / 45, ORANGE[0])
        p.append(text(282, yy + 33, f"{o:.1f}", 8.8, ORANGE[3], 700))
        yy += 56
    p.append(text(56, 474, "例外：在 3D Tracking 与 Active Search 上，开源与闭源很接近。", 9, MUTED, 500))

    p.append(rect(410, 188, 300, 300, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(426, 216, "按模型看平均提升", 11.8, INK, 700))
    items = [
        ("Claude Opus 5.5", "+26.7", GREEN[0], 1.0),
        ("Gemini 4 Argon", "+25.7", GREEN[0], 0.96),
        ("…（综合分前四占前五中的四个）", "", MUTED, 0),
        ("Gemma-4-31B-it", "+6.8", GRAY[0], 0.25),
    ]
    yy = 244
    for name, val, color, frac in items:
        if not val:
            p.append(text(426, yy, name, 8.6, MUTED, 500))
            yy += 26
            continue
        p.append(text(426, yy, name, 9.6, BODY, 600))
        p.append(text(694, yy, val, 9.6, color, 700, "end"))
        bar_h(p, 426, yy + 7, 268, 11, frac, color)
        yy += 36
    p.append(text(426, 384, "其他按任务的观察：", 9.4, INK, 700))
    for i, s in enumerate([
        "• 3D Tracking 19.4 → 62.2（中位最好）",
        "• RoboLab 8.3 → 45.8；Active Search 23.0 → 52.7",
        "• Scene from Photo 7.7 → 38.0",
        "• ARC-AGI-1 / -2 中位提升均为 0",
        "• ARC-AGI-3 3.8 → 4.1；Scene from Video 17.3 → 18.5",
    ]):
        p.append(text(426, 402 + i * 17, s, 8.6, BODY, 500))

    p.append(rect(40, 504, 670, 38, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 529, "口径：以上为验证集提升（候选去留的依据）；不是隐藏测试集上的等幅提升。", 9.8, ORANGE[3], 700, "middle"))
    p.append(footer("来源：论文 §4.3、§4.2、§5.1、§5.2、Figure 3。", 566))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 560
    p = [header(
        w, h,
        "改进何时到来、代价多少",
        "大部分增益来得很早；token 花得多不等于分高",
    )]

    p.append(rect(40, 92, 350, 272, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(56, 120, "达到 90% 增益的中位轮数", 11.8, INK, 700))
    rows = [
        ("Perception", 3),
        ("Reasoning", 3),
        ("Creation", 4),
        ("Action", 6),
        ("Reconstruction", 8),
    ]
    yy = 154
    for name, r in rows:
        p.append(text(56, yy, name, 9.8, BODY, 600))
        p.append(text(376, yy, f"第 {r} 轮", 9.6, BLUE[3], 700, "end"))
        bar_h(p, 56, yy + 8, 280, 12, r / 8, BLUE[0] if r <= 3 else ORANGE[0])
        yy += 32
    p.append(text(56, 320, "蓝色：3–4 轮；橙色：Action 6 轮、Reconstruction 8 轮（starter 最弱）", 8.4, MUTED, 500))

    p.append(rect(40, 376, 350, 114, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(56, 402, "为什么 Action 与 Reconstruction 最慢", 10.6, ORANGE[3], 700))
    p.append(text(56, 424, "两者 starter 验证分中位数为 16.7 与 19.4，", 9.2, BODY, 500))
    p.append(text(56, 442, "其他三个领域在 60.0 到 78.8。", 9.2, BODY, 500))
    p.append(text(56, 462, "agent 得先搭出一个能工作的解法，然后才谈得上精修。", 9.2, BODY, 500))

    p.append(rect(410, 92, 300, 396, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(426, 120, "成本：单任务运行 token", 11.8, INK, 700))
    p.append(text(426, 156, "49.7M", 24, GREEN[3], 700))
    p.append(text(426, 176, "中位 token 用量；中间 80% 为 8.6–93.4M", 8.8, MUTED, 500))
    p.append(text(426, 210, "相对 token 用量 vs 综合分", 10.4, INK, 700))
    p.append(text(426, 232, "12 个模型的秩相关 = −0.05", 13, RED[3], 700))
    p.append(line(426, 248, 694, 248, GRID, 1))
    facts = [
        ("0.35–0.61×", ["Opus 5.5、GPT-6.1 Sol、GPT-6 Astra", "相对中位的用量（综合分前三）"]),
        ("1.66×", ["Gemini 4 Argon，达到接近 Opus 的分数"]),
        ("1.0–1.75×", ["6 个开源模型中有 5 个至少用中位量"]),
        ("< 50", ["6 个开源模型综合分全部低于 50"]),
    ]
    yy = 274
    for v, lines in facts:
        p.append(text(426, yy, v, 11.6, BLUE[3], 700))
        for j, s in enumerate(lines):
            p.append(text(426, yy + 18 + j * 15, s, 8.6, BODY, 500))
        yy += 34 + 16 * len(lines)

    p.append(footer("来源：论文 §4.4、§4.5、Figure 4、Table 10。", 540))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 780
    p = [header(
        w, h,
        "三条发现的证据",
        "① 造解法的任务空间最大 ② 反馈粒度重要 ③ 严格检查差距最大",
    )]

    # block 1
    p.append(rect(40, 92, 670, 168, BLUE[1], BLUE[2], rx=10))
    p.append(text(56, 120, "① 任务类型：agent 自己造解法的任务，模型差距被拉开", 11.8, BLUE[3], 700))
    p.append(rect(56, 134, 638, 112, WHITE, "#cbd5e1", rx=6))
    p.append(text(68, 156, "组别", 9.2, INK, 700))
    p.append(text(300, 156, "starter 中位", 9.2, INK, 700))
    p.append(text(410, 156, "模型间差距：开始 → 结束", 9.2, INK, 700))
    p.append(text(620, 156, "最大提升中位", 9.2, INK, 700))
    p.append(line(56, 164, 694, 164, GRID, 1))
    trs = [
        ("单答案（7 题）", "78.2", "27.5 → 25.0", "14.8"),
        ("造解法 · 标量分（9 题）", "19.4", "0.9 → 38.8", "38.8"),
        ("造解法 · 成败二值（4 题）", "—", "2.5 → 37.2", "—"),
    ]
    yy = 184
    for a, b, c, d in trs:
        p.append(text(68, yy, a, 9.4, BODY, 600))
        p.append(text(300, yy, b, 9.4, BODY, 600))
        p.append(text(410, yy, c, 9.4, BLUE[3] if "38.8" in c else BODY, 700 if "38.8" in c else 500))
        p.append(text(620, yy, d, 9.4, BODY, 600))
        yy += 22
    p.append(text(56, 252, "反例：Kinematics 是单答案但 starter 27.7、最大 +33.5；Multi-turn Editing 是造解法但最大 +4.2。", 8.6, MUTED, 500))

    # block 2
    p.append(rect(40, 272, 670, 168, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(56, 300, "② 反馈粒度：只记成败时，开源模型几乎停滞", 11.8, ORANGE[3], 700))
    groups = [("标量评分（9 题）", 28.4, 9.9), ("成败二值（4 题）", 16.9, 1.6)]
    yy = 322
    for label, c, o in groups:
        p.append(text(56, yy + 12, label, 9.4, BODY, 600))
        p.append(text(170, yy + 12, "闭源", 8.8, BLUE[3], 600))
        bar_h(p, 200, yy, 200, 12, c / 35, BLUE[0])
        p.append(text(406, yy + 11, f"{c:.1f}", 9, BLUE[3], 700))
        p.append(text(170, yy + 30, "开源", 8.8, ORANGE[3], 600))
        bar_h(p, 200, yy + 18, 200, 12, o / 35, ORANGE[0])
        p.append(text(406, yy + 29, f"{o:.1f}", 9, ORANGE[3], 700))
        yy += 50
    p.append(text(450, 346, "开源在 LIBERO-PRO 中位提升 0", 8.8, BODY, 500))
    p.append(text(450, 364, "ARC-AGI-3 上仅 +0.2", 8.8, BODY, 500))
    p.append(text(450, 382, "例外：3D Tracking 39.8 vs 42.8", 8.8, BODY, 500))
    p.append(text(450, 400, "Active Search 29.3 vs 28.4", 8.8, BODY, 500))
    p.append(text(56, 424, "接受规则只奖励“验证分超过当前 + δ”：标量分奖励部分变好，二值只奖励失败变成功。", 8.6, MUTED, 500))

    # block 3
    p.append(rect(40, 452, 670, 284, RED[1], RED[2], rx=10))
    p.append(text(56, 480, "③ 严格检查的验证分差距：最佳闭源 − 最佳开源", 11.8, RED[3], 700))
    gaps = [
        ("RoboCasa（仿真成功）", 50.0),
        ("ARC-AGI-2（网格精确）", 49.2),
        ("ARC-AGI-3（关卡通过）", 43.3),
        ("RoboLab（仿真成功）", 40.3),
        ("RoboDojo（仿真成功）", 37.3),
        ("Scene from Video（物理）", 36.4),
        ("Scene from Photo（几何）", 26.5),
        ("ARC-AGI-1", 8.8),
        ("Image Editing（VLM judge）", 4.2),
        ("Video Generation", 2.5),
        ("Multi-turn Editing", 1.0),
        ("Mass", 0.8),
        ("Video Quality", 0.1),
    ]
    yy = 502
    for name, g in gaps:
        p.append(text(56, yy + 4, name, 8.4, BODY, 500))
        p.append(rect(240, yy - 5, 400, 11, "#ffffff", None, rx=4))
        p.append(rect(240, yy - 5, max(2, 400 * g / 50), 11, RED[0], None, rx=4))
        p.append(text(680, yy + 4, f"{g:.1f}", 8.4, RED[3] if g >= 26.5 else MUTED, 700, "end"))
        yy += 16
    p.append(text(56, 728, "Scene from Photo：开源 Appearance 最高 81.8，但 Objects 最高 16.5（闭源 62.5）；Scene from Video：开源 Physics 全部 0.0（Opus 70.7）。", 8.0, MUTED, 500))

    p.append(footer("来源：论文 §5.1–§5.3、Table 7。", 762))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 620
    p = [header(
        w, h,
        "改 harness 有没有用：配对运行与跨模型迁移",
        "同一个模型、任务、预算、协议与种子，唯一区别是有没有 improver",
    )]

    p.append(rect(40, 92, 415, 350, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(56, 120, "7 对配对运行：测试分（0–100）", 11.8, INK, 700))
    p.append(text(56, 138, "灰 = 冻结 harness；绿 = 自改进 harness；括号内为 Δ", 8.6, MUTED, 400))
    pairs = [
        ("Open Drawer · DeepSeek V4.1", 0.0, 40.0),
        ("Faucet · Qwen3.8-Flash-Next", 0.0, 20.0),
        ("Faucet · Opus 5.5", 80.0, 80.0),
        ("Active Search · Qwen3.8-27B", 50.7, 69.0),
        ("Active Search · Qwen3.8-Flash-Next", 21.0, 59.3),
        ("3D Tracking · Qwen3.8-27B", 45.9, 52.4),
        ("3D Tracking · Qwen3.8-Flash-Next", 56.9, 58.9),
    ]
    yy = 164
    x0, bw = 206, 164
    for label, frozen, imp in pairs:
        p.append(text(56, yy + 4, label, 8.2, BODY, 600))
        bar_h(p, x0, yy - 8, bw, 10, frozen / 100, GRAY[0])
        p.append(text(x0 + bw + 6, yy, f"{frozen:.1f}", 7.8, MUTED, 600))
        bar_h(p, x0, yy + 6, bw, 10, imp / 100, GREEN[0])
        p.append(text(x0 + bw + 6, yy + 15, f"{imp:.1f}", 7.8, GREEN[3], 700))
        if imp > frozen:
            p.append(text(x0 + bw + 44, yy + 15, f"+{imp - frozen:.1f}", 7.8, GREEN[3], 700))
        yy += 38
    p.append(text(56, 434, "6/7 对测试分更高（+2.0 至 +40.0）；第 7 对 Opus 两边都 80.0，冻结运行第 8 轮已达最高验证分。", 8.2, MUTED, 500))

    p.append(rect(470, 92, 240, 360, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(486, 120, "强模型的最终 harness 给弱模型", 10.8, PURPLE[3], 700))
    p.append(text(486, 138, "4 个任务；括号内为相对弱模型自己从起点迭代的 Δ", 7.8, MUTED, 400))
    trans = [
        ("Open Drawer", "DeepSeek V4.1 ← Argon", "60.0 vs 40.0", "+20.0", True),
        ("Faucet", "Qwen Flash ← Opus", "0.0 vs 20.0", "−20.0", False),
        ("Active Search", "Qwen3.8-27B ← Argon", "49.2 vs 69.0", "−19.8", False),
        ("3D Tracking", "Qwen3.8-27B ← Opus", "53.8 vs 52.4", "+1.4", True),
    ]
    yy = 156
    for task, pair, score, delta, ok in trans:
        p.append(rect(486, yy, 208, 58, "#ffffff", "#c4b5fd", rx=7))
        p.append(text(498, yy + 18, f"{task} · {pair}", 8.0, INK, 700))
        p.append(text(498, yy + 36, score, 9.4, PURPLE[3], 700))
        p.append(text(684, yy + 36, delta, 10.0, GREEN[3] if ok else RED[3], 700, "end"))
        yy += 66
    p.append(text(486, 434, "只在 2/4 个任务上提升；弱模型都没有接近强模型。", 8.1, MUTED, 500))

    p.append(rect(40, 458, 670, 82, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(56, 484, "读法：改 harness 的增益在“不改 harness 就几乎没进展”的地方最大；harness 有明显模型特异性。", 10.2, ORANGE[3], 700))
    p.append(text(56, 506, "注意：Table 8 脚注记录，Opus 5.5 在 Faucet 上按相同设置再跑一次自改进，测试分为 40.0（表内为 80.0）。", 9, BODY, 500))
    p.append(text(56, 526, "单次运行之间的差异不小，小差距应谨慎解读。所有分数乘以 100；RoboCasa 为单任务、每划分 5 个 episode。", 8.8, MUTED, 500))

    p.append(footer("来源：论文 §5.4、Table 8、Table 9。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 650
    p = [header(
        w, h,
        "定性例子：同一运行的前后对比",
        "来自论文 Figure 5–9 与 Appendix D 的单条运行示例，不是平均值",
    )]

    cards = [
        (BLUE, "RoboDojo · Fill Egg Holder（Opus 5.5）", [
            "第 0 轮：夹爪在篮子里乱探，没夹起鸡蛋，0 分",
            "第 3 轮：四个鸡蛋直立放入蛋架，90 分",
            "只因为盖子一直开着丢了最后 10 分",
        ]),
        (BLUE, "RoboCasa · Kettle Boiling（Opus 5.5）", [
            "第 0 轮：机械臂在灶台边游荡，灶眼没点着",
            "第 2 轮：水壶放前灶眼，再拧旋钮，加热环变红",
            "同任务其他例子：Open Cabinet 第 4 轮失败 → 第 7 轮拉开",
        ]),
        (PURPLE, "ARC-AGI-2 与 ARC-AGI-3", [
            "ARC-AGI-2 谜题 8b28cd80：starter 无答案 → 最终答对",
            "ARC-AGI-3 最终解法：告诉模型每个动作改了哪些像素、",
            "去掉不可用动作、游戏结束后重开；ls20 522 步未过 → 49 步过",
        ]),
        (PINK, "Image Editing（Opus 5.5）", [
            "加一只蜂虎凑成三只：0 → 95",
            "一周后的香蕉：0 → 77；向日葵替换花朵：63 → 91",
            "去雾霾：51 → 75；红色伞面换格子：72 → 89",
        ]),
        (TEAL, "Scene from Photo（Opus 5.5）", [
            "Starter：空的房间盒子，没有家具",
            "第 1 轮：给每件家具放一个盒状模板",
            "第 4 轮（最终）：开始生成每件家具的形状",
        ]),
        (GREEN, "3D Tracking（Opus 5.5）", [
            "Lounge：跟踪 mIoU 17.4 → 97.1",
            "Office 31.6 → 86.3；Kitchen 12.3 → 86.8",
            "Laundry 16.1 → 75.8；Apartment 20.6 → 90.1",
        ]),
    ]
    pos = [(40, 92), (385, 92), (40, 250), (385, 250), (40, 408), (385, 408)]
    for (color, title, lines), (x, y) in zip(cards, pos):
        p.append(rect(x, y, 325, 142, color[1], color[2], rx=9))
        p.append(rect(x, y, 6, 142, color[0], None, rx=3))
        p.append(text(x + 18, y + 26, title, 10.6, color[3], 700))
        yy = y + 50
        for s in lines:
            p.append(text(x + 18, yy, s, 8.8, BODY, 500))
            yy += 20

    p.append(rect(40, 564, 670, 40, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 589, "更多例子：Ego-Exo Memory 选帧后答案 D→C；Visual Search D→C；Video Quality 打分 3.00→3.50 等。", 9.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4.6、Appendix D、Figure 5–19。ls20 为 ARC-AGI-3 第 3 关。", 634))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 640
    p = [header(
        w, h,
        "证据边界：已支持什么，尚未建立什么",
        "论文结尾把范围写得很清楚：harness 级、固定预算、隐藏测试一次",
    )]

    p.append(rect(40, 92, 325, 336, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(56, 120, "已由实验支持", 12.5, GREEN[3], 700))
    supported = [
        "24 任务 / 6 领域 / 18 模型 / 177 次运行",
        "150/177（85%）运行验证分提升，中位 +10.4",
        "闭源 94%（+14.9） vs 开源 76%（+8.5）",
        "造解法任务：模型差距 0.9 → 38.8",
        "标量分开源 +9.9，二值仅 +1.6",
        "严格检查差距最大：RoboCasa 50.0",
        "配对运行 6/7 提升（+2.0 至 +40.0）",
        "强模型 harness 帮到弱模型 2/4",
        "改进收益集中在第 3–8 轮",
    ]
    yy = 150
    for s in supported:
        p.append(text(56, yy, "✓", 10, GREEN[0], 700))
        p.append(text(76, yy, s, 9.4, BODY, 500))
        yy += 30

    p.append(rect(385, 92, 325, 336, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(401, 120, "尚未建立", 12.5, RED[3], 700))
    unsupported = [
        "权重级 / 参数级自改进（权重冻结）",
        "视觉与机器人下游任务之外的通用性",
        "harness 可普遍迁移到不同模型",
        "多次运行的方差与误差棒（每任务单次运行）",
        "绝对能力分（综合分是相对排名）",
        "低起点但无反馈路径任务的提升",
        "  ARC-AGI-3、Scene from Video 几乎不动",
        "自改进过程的安全与奖励投机分析",
    ]
    yy = 150
    for s in unsupported:
        if s.startswith("  "):
            p.append(text(421, yy, s.strip(), 8.8, MUTED, 500))
        else:
            p.append(text(401, yy, "×", 10, RED[0], 700))
            p.append(text(421, yy, s, 9.4, BODY, 500))
        yy += 32

    p.append(rect(40, 448, 670, 104, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 476, "当前结论成立所依赖的固定边界", 11.2, INK, 700))
    p.append(text(56, 500, "• 模型权重冻结；评测器 S、开发/验证/测试划分、预算记账、回合结构固定不可改", 9.6, BODY, 500))
    p.append(text(56, 520, "• 每次 improver 最多改 400 行；越界改动回滚；隐藏测试只评一次", 9.6, BODY, 500))
    p.append(text(56, 540, "• 4 个任务只有 2 个模型；主结果 20 个任务至少 6 个模型；逐模型预算存在个别例外", 9.6, BODY, 500))

    p.append(footer("来源：论文 §1、§4、§5、§6、Appendix B–C。", 596))
    return "".join(p)


FIGS = {
    "fig01-overview": fig01,
    "fig02-loop": fig02,
    "fig03-harness": fig03,
    "fig04-tasks": fig04,
    "fig05-leaderboard": fig05,
    "fig06-improvement": fig06,
    "fig07-model-gain": fig07,
    "fig08-rounds-cost": fig08,
    "fig09-findings": fig09,
    "fig10-paired-harness": fig10,
    "fig11-qualitative": fig11,
    "fig12-evidence": fig12,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, fn in FIGS.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
