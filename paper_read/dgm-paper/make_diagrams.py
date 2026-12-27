#!/usr/bin/env python3
"""Generate the twelve diagrams for the DGM article.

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


def arrow_box(p, x, y, w, h, label, sub, color):
    p.append(rect(x, y, w, h, color[1], color[2], rx=8))
    p.append(text(x + w / 2, y + h / 2 - 4, label, 11.5, color[3], 700, "middle"))
    if sub:
        p.append(text(x + w / 2, y + h / 2 + 15, sub, 9.2, MUTED, 400, "middle"))


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 570
    p = [header(
        w, h,
        "三个范式：从“证明会变好”到“试了会变好”",
        "Gödel Machine 留下理论理想；DGM 用基准反馈 + 开放归档把自修改真正跑起来",
    )]

    card(p, 40, 96, 670, 118, "① Gödel Machine（Schmidhuber, 2007）", [
        "• 每一次自修改都要给出形式化证明：改动必然有益",
        "• 数学上严格，但实际中几乎无法证明任意代码改动是否净收益",
        "• 例如“多给一个测试工具”是否有用，取决于模型训练与任务上下文",
    ], PURPLE)

    card(p, 40, 228, 670, 118, "② 元学习 / ADAS（Hu et al., 2025）", [
        "• 用 FM 自动生成并优化下游 agent 的提示、工作流与工具",
        "• 但负责改进的 meta agent 是人写的、固定的，不在被改对象里",
        "• 只能一阶改进：搜索空间由人预先划定，搜不到的地方就永远没有",
    ], BLUE)

    card(p, 40, 360, 670, 132, "③ Darwin Gödel Machine（本文）", [
        "• 同一个 coding agent：既解下游任务，也改写自己的代码库",
        "• 不再要求形式证明，改用 coding benchmark 上的实证验证",
        "• 维护所有历史 agent 的归档，按“表现 × 新颖性”选父代做开放探索",
        "• 注意：归档维护与父代选择当前仍固定，FM 权重也冻结",
    ], GREEN)

    p.append(rect(40, 508, 670, 36, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 531, "核心假设：coding 基准上的提升，代表改自己代码库的能力也提升。", 10.6, INK, 700, "middle"))

    p.append(footer("来源：论文 §1、§2、§3；Gödel Machine 是理论框架，不是可运行系统。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 530
    p = [header(
        w, h,
        "DGM 的一个循环：选父代 → 自修改 → 评估 → 入档",
        "归档只增不减；每个节点是一个完整 agent 代码库的快照",
    )]

    # archive panel
    p.append(rect(40, 96, 250, 352, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(56, 124, "归档 A（Archive）", 13, INK, 700))
    p.append(text(56, 145, "初始只有 1 个 agent g0", 9.6, MUTED, 400))
    # tiny tree
    nodes = [
        (165, 180, 7, GREEN[0]), (115, 222, 6, GREEN[0]), (165, 222, 6, BLUE[0]),
        (215, 222, 6, GRAY[0]), (90, 264, 6, GREEN[0]), (140, 264, 6, ORANGE[0]),
        (190, 264, 6, GREEN[0]), (240, 264, 6, GRAY[0]), (115, 306, 6, GREEN[0]),
        (165, 306, 6, PINK[0]), (215, 306, 6, GRAY[0]), (90, 348, 6, GRAY[0]),
        (140, 348, 6, GREEN[0]), (190, 348, 6, ORANGE[0]), (240, 348, 6, GRAY[0]),
    ]
    edges = [(0, 1), (0, 2), (0, 3), (1, 4), (1, 5), (2, 6), (2, 7),
             (1, 8), (2, 9), (2, 10), (4, 11), (4, 12), (6, 13), (7, 14)]
    for a, b in edges:
        p.append(line(nodes[a][0], nodes[a][1], nodes[b][0], nodes[b][1], "#cbd5e1", 1.4))
    for x, y, r, c in nodes:
        p.append(dot(x, y, r, c, WHITE, 1.5))
    p.append(text(56, 386, "每个节点 = 一个 agent", 9.4, MUTED, 400))
    p.append(text(56, 403, "颜色越深通常分数越高", 9.4, MUTED, 400))
    p.append(text(56, 420, "低分节点也可能是踏脚石", 9.4, GREEN[3], 700))
    p.append(text(56, 437, "只有能改代码的子代才入档", 9.4, MUTED, 400))

    # steps
    sx, sw = 330, 380
    steps = [
        (96, BLUE, "① 选父代 SelectParents", "从归档按权重采样 k 个父代；每个节点都有非零概率"),
        (186, TEAL, "② 自修改 Self-modify", "父代读自己的代码与评估日志（o1 诊断）→ 改自己的代码库"),
        (276, ORANGE, "③ 评估 Evaluate", "分阶段跑基准；能编译且保留改代码能力才算通过"),
        (366, GREEN, "④ 入档 Add", "通过者加入归档（并行分支），失败者丢弃，供下一轮采样"),
    ]
    for y, color, label, sub in steps:
        p.append(rect(sx, y, sw, 72, color[1], color[2], rx=9))
        p.append(rect(sx, y, 6, 72, color[0], None, rx=3))
        p.append(text(sx + 18, y + 27, label, 12, color[3], 700))
        p.append(text(sx + 18, y + 50, sub, 9.6, BODY, 500))
    for y in (168, 258, 348):
        p.append(line(sx + sw / 2, y, sx + sw / 2, y + 16, LINE, 1.8, marker="arrow"))

    p.append(rect(40, 462, 670, 40, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 487, "当前未开放修改的部分：归档维护与父代选择本身（论文列为未来工作）。", 10.4, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §3、Appendix C.2、C.4 Algorithm 1。", 520))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(
        w, h,
        "父代选择：既要高分，也要“没生过几个孩子”",
        "受 Go-Explore 启发；λ = 10，α0 = 0.5；SWE-bench k = 2，Polyglot k = 4",
    )]

    formulas = [
        (96, BLUE, "性能分 α_i", "agent i 在基准上的分数；α_i = 1 满分的节点不参与采样"),
        (176, TEAL, "性能权重 s_i", "s_i = 1 / (1 + exp(−λ(α_i − α0)))"),
        (256, ORANGE, "新颖性奖励 h_i", "h_i = 1 / (1 + n_i)，n_i 为已生成的“能改代码”子代数"),
        (336, PURPLE, "最终权重与采样", "w_i = s_i · h_i；p_i = w_i / Σ w_j；按 p 有放回采样 k 个"),
    ]
    for y, color, label, value in formulas:
        p.append(rect(40, y, 670, 66, color[1], color[2], rx=8))
        p.append(rect(40, y, 6, 66, color[0], None, rx=3))
        p.append(text(60, y + 26, label, 11.4, color[3], 700))
        p.append(text(60, y + 49, value, 10.6, BODY, 500))

    # worked example
    p.append(rect(40, 410, 670, 126, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 432, "示意计算（非论文数据）", 10.6, INK, 700))
    rows = [
        ("A  α=0.50, n=0", 0.50, 0.5, 1.0, 0.500, 63),
        ("B  α=0.30, n=0", 0.30, 0.119, 1.0, 0.119, 15),
        ("C  α=0.45, n=3", 0.45, 0.378, 0.25, 0.094, 12),
        ("D  α=0.70, n=10", 0.70, 0.881, 0.091, 0.080, 10),
    ]
    yy = 452
    for name, a, s, hv, wv, prob in rows:
        p.append(text(56, yy + 4, name, 8.8, BODY, 500))
        bx = 200
        p.append(rect(bx, yy - 6, 90 * wv / 0.5, 10, BLUE[2], None, rx=3))
        p.append(text(410, yy + 3, f"w = {wv:.3f}", 8.6, MUTED, 400))
        p.append(text(490, yy + 3, f"p ≈ {prob}%", 8.8, BLUE[3], 700))
        yy += 14
    p.append(text(56, 524, "示例说明：D 分数最高，但孩子太多被降权；A 与 B 分数不算最高，却因未被充分探索而获得高概率。", 8.4, MUTED, 400))

    p.append(footer("来源：论文 §3、Appendix C.2；n_i 只统计有代码编辑功能的子代。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 600
    p = [header(
        w, h,
        "实验设置：两个基准，一张分阶段的评估漏斗",
        "评估是主要成本；先用小题集筛，再用大题集确认真正强的候选",
    )]

    # SWE-bench funnel
    p.append(rect(40, 96, 325, 300, BLUE[1], BLUE[2], rx=10))
    p.append(text(58, 124, "SWE-bench Verified（Python）", 12.6, BLUE[3], 700))
    stages = [
        (142, "10 题：验证基本改代码能力", "不通过 → 无法解任务，也无法继续自修改"),
        (196, "60 题（10 + 50）：估计总体水平", "50 题按 SWE-bench-verified-mini 代表性抽样"),
        (250, "200 题（60 + 140）：精确评估", "仅当 60 题 ≥ 40% 且归档前二名时触发"),
    ]
    for y, t1, t2 in stages:
        p.append(rect(58, y, 289, 46, WHITE, BLUE[2], rx=7))
        p.append(text(72, y + 19, t1, 10, BLUE[3], 700))
        p.append(text(72, y + 36, t2, 8.8, MUTED, 400))
    p.append(line(202, 188, 202, 194, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(line(202, 242, 202, 248, BLUE[0], 1.4, marker="arrow-blue"))
    p.append(text(58, 322, "评估模型：Claude 3.5 Sonnet (New)", 9.8, INK, 700))
    p.append(text(58, 340, "多文件 Python 仓库；评 pass@1", 9, MUTED, 400))
    p.append(text(58, 358, "开放源代码 SoTA 对照：OpenHands + CodeAct v2.1", 8.8, MUTED, 400))
    p.append(text(58, 376, "全量 53.0%；同一 200 题子集 51.0%（论文 §E.4）", 8.8, MUTED, 400))

    # Polyglot funnel
    p.append(rect(385, 96, 325, 300, TEAL[1], TEAL[2], rx=10))
    p.append(text(403, 124, "Polyglot（多语言）", 12.6, TEAL[3], 700))
    pgl = [
        (142, "10 题：验证基本改代码能力", "随机子集；不通过则不入档"),
        (196, "50 题：估计总体水平", "10 题 ≥ 40% 才扩展到 50 题子集"),
        (250, "全量基准：只评 base 与 best", "用来给出更准确的最终对比（14.2% → 30.7%）"),
    ]
    for y, t1, t2 in pgl:
        p.append(rect(403, y, 289, 46, WHITE, TEAL[2], rx=7))
        p.append(text(417, y + 19, t1, 10, TEAL[3], 700))
        p.append(text(417, y + 36, t2, 8.8, MUTED, 400))
    p.append(line(547, 188, 547, 194, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(line(547, 242, 547, 248, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(text(403, 322, "评估模型：o3-mini", 9.8, INK, 700))
    p.append(text(403, 340, "C++/Go/Java/JS/Python/Rust；单文件为主", 9, MUTED, 400))
    p.append(text(403, 358, "注意：leaderboard 报 pass@2；本文用 pass@1", 8.8, RED[3], 700))
    p.append(text(403, 376, "人类社区代表 Agent 对照：Aider", 8.8, MUTED, 400))

    # setup strip
    p.append(rect(40, 410, 670, 134, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 436, "模型与规模", 10.8, INK, 700))
    p.append(text(56, 457, "自修改：Claude 3.5 Sonnet (New)（两个基准相同）· 诊断：o1 · temperature = 1.0", 9.4, BODY, 500))
    p.append(text(56, 476, "规模：80 次迭代；每轮并行 k = 2（SWE-bench）/ k = 4（Polyglot）", 9.4, BODY, 500))
    p.append(text(56, 495, "基线 1 · DGM w/o self-improve：meta agent 固定为 base agent（ADAS 式）", 9.4, BODY, 500))
    p.append(text(56, 513, "基线 2 · DGM w/o open-ended exploration：不留归档，只从最新版继续", 9.4, BODY, 500))
    p.append(text(56, 531, "对比 3 · DGM Greedy：永远选最高分节点做父代；人工版：OpenHands / Aider", 9.4, BODY, 500))

    p.append(footer("来源：论文 §4.1–4.3、Appendix C.2、D.1、E.2–E.5。", 578))
    return "".join(p)


# ------------------------------------------------------------------ chart helpers
def axes(p, x, y, w, h, xmax, ymin, ymax, yticks, xticks=(0, 20, 40, 60, 80),
         ylabel="", xlabel="Iterations", yfmt="{}"):
    """Draw a simple chart frame; returns mapping functions."""
    def px(v):
        return x + (v / xmax) * w

    def py(v):
        return y + h - ((v - ymin) / (ymax - ymin)) * h

    for t in yticks:
        yy = py(t)
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 6, yy + 3.5, yfmt.format(t), 8.4, MUTED, 400, "end"))
    for t in xticks:
        xx = px(t)
        p.append(line(xx, y + h, xx, y + h + 4, LINE, 1))
        p.append(text(xx, y + h + 16, str(t), 8.4, MUTED, 400, "middle"))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    p.append(line(x, y, x, y + h, LINE, 1.4))
    if ylabel:
        p.append(text(x + w / 2, y - 10, ylabel, 10, INK, 700, "middle"))
    p.append(text(x + w / 2, y + h + 32, xlabel, 8.6, MUTED, 400, "middle"))
    return px, py


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 520
    p = [header(
        w, h,
        "主结果：80 轮迭代，SWE-bench 20.0% → 50.0%",
        "左：SWE-bench Verified（子集评估）；右：Polyglot（50 题子集）；实线为归档中最高分",
    )]

    # left chart
    px, py = axes(p, 68, 118, 280, 260, 80, 0.18, 0.52,
                  [0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50],
                  ylabel="Best SWE-bench score", yfmt="{:.2f}")
    p.append(line(px(0), py(0.51), px(80), py(0.51), RED[0], 1.4, dashed=True))
    p.append(text(px(79), py(0.51) - 5, "开源 SoTA 51.0%", 8.2, RED[3], 600, "end"))

    def steps(data, color, width=2.2):
        pts = []
        for i, (iv, val) in enumerate(data):
            if i > 0:
                pts.append((px(iv), py(data[i - 1][1])))
            pts.append((px(iv), py(val)))
        return polyline(pts, color, width)

    p.append(steps([(0, 0.20), (2, 0.25), (24, 0.25), (24, 0.405), (46, 0.405),
                    (46, 0.43), (64, 0.43), (64, 0.50), (80, 0.50)], BLUE[0]))
    p.append(steps([(0, 0.20), (2, 0.28), (24, 0.28), (24, 0.39), (80, 0.39)], GREEN[0]))
    p.append(steps([(0, 0.20), (36, 0.20), (36, 0.23), (80, 0.23)], ORANGE[0]))

    p.append(rect(64, 400, 300, 78, "#f8fafc", "#e2e8f0", rx=7))
    for i, (c, label) in enumerate([
        (BLUE[0], "DGM：20.0% → 50.0%"),
        (GREEN[0], "DGM w/o self-improve：→ 39.0%"),
        (ORANGE[0], "DGM w/o open-ended：→ 23.0%"),
    ]):
        yy = 420 + i * 18
        p.append(line(74, yy - 3, 92, yy - 3, c, 2.4))
        p.append(text(98, yy, label, 9, BODY, 500))
    p.append(text(64, 494, "按 Figure 2 读图近似；终点为正文与 Table 1 报告值。", 8.4, MUTED, 400))

    # right chart
    px2, py2 = axes(p, 438, 118, 270, 260, 80, 0.13, 0.40,
                    [0.15, 0.20, 0.25, 0.30, 0.35, 0.40],
                    ylabel="Best Polyglot score", yfmt="{:.2f}")
    p.append(line(px2(0), py2(0.16), px2(80), py2(0.16), PURPLE[0], 1.4, dashed=True))
    p.append(text(px2(79), py2(0.16) - 5, "Aider ≈ 16%", 8.2, PURPLE[3], 600, "end"))

    def steps2(data, color, width=2.2):
        pts = []
        for i, (iv, val) in enumerate(data):
            if i > 0:
                pts.append((px2(iv), py2(data[i - 1][1])))
            pts.append((px2(iv), py2(val)))
        return polyline(pts, color, width)

    p.append(steps2([(0, 0.14), (15, 0.14), (15, 0.28), (16, 0.28), (16, 0.34),
                     (20, 0.34), (20, 0.35), (35, 0.35), (35, 0.36), (65, 0.36),
                     (65, 0.38), (80, 0.38)], BLUE[0]))
    p.append(steps2([(0, 0.14), (3, 0.18), (8, 0.24), (20, 0.26), (75, 0.26),
                     (76, 0.28), (80, 0.28)], GREEN[0]))
    p.append(steps2([(0, 0.14), (50, 0.14), (50, 0.18), (80, 0.18)], ORANGE[0]))

    p.append(rect(434, 400, 300, 60, "#f0fdfa", "#99f6e4", rx=7))
    p.append(text(450, 422, "Polyglot 子集：14.0% → 38.0%", 10, TEAL[3], 700))
    p.append(text(450, 442, "全量基准复核：14.2% → 30.7%", 9.4, BODY, 500))
    p.append(text(434, 494, "按 Figure 2 读图近似；终点为正文与 Table 1 报告值。", 8.4, MUTED, 400))

    p.append(footer("来源：论文 §4.4、Figure 2、Table 1；Polyglot 子集为 50 题，全量结果见正文。", 510))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 540
    p = [header(
        w, h,
        "消融：自改进与开放探索，一个都不能少",
        "SWE-bench 与 Polyglot 子集；数据来自 Table 1 与 Table 2",
    )]

    # grouped bars
    x0, y0, bw, gap = 76, 120, 26, 10
    maxv = 55.0
    ph = 250.0

    def by(v):
        return y0 + ph - (v / maxv) * ph

    for t in (0, 10, 20, 30, 40, 50):
        yy = by(t)
        p.append(line(x0 - 6, yy, 430, yy, GRID, 1))
        p.append(text(x0 - 12, yy + 3.5, str(t), 8.4, MUTED, 400, "end"))
    p.append(line(x0 - 6, y0 + ph, 430, y0 + ph, LINE, 1.4))
    p.append(text(250, 106, "Best score（%）", 10, INK, 700, "middle"))

    groups = [
        (["DGM"], 50.0, 38.0),
        (["w/o open-ended", "exploration"], 23.0, 14.0),
        (["w/o self-improve"], 39.0, 28.0),
        (["DGM Greedy"], 39.7, 30.0),
    ]
    for gi, (labels, sw, pg) in enumerate(groups):
        gx = 92 + gi * 86
        for j, val in enumerate((sw, pg)):
            c = BLUE if j == 0 else TEAL
            xx = gx + j * (bw + 4)
            p.append(rect(xx, by(val), bw, y0 + ph - by(val), c[1], c[0], rx=3))
            p.append(text(xx + bw / 2, by(val) - 4, f"{val:g}", 7.6, c[3], 700, "middle"))
        for k, line_txt in enumerate(labels):
            p.append(text(gx + bw, y0 + ph + 16 + k * 11, line_txt, 8.4, BODY, 500, "middle"))

    p.append(rect(88, 425, 26, 10, BLUE[1], BLUE[0], rx=2))
    p.append(text(120, 434, "SWE-bench", 8.8, BODY, 500))
    p.append(rect(210, 425, 26, 10, TEAL[1], TEAL[0], rx=2))
    p.append(text(242, 434, "Polyglot", 8.8, BODY, 500))

    # right cards
    card(p, 462, 120, 250, 130, "生成 agent 的基本功能率", [
        "Table 2（SWE-bench）：",
        "• DGM：51.3%",
        "• w/o open-ended：32.5%",
        "• w/o self-improve：32.5%",
    ], TEAL, body_size=9.8, step=18)

    card(p, 462, 266, 250, 138, "稳定性与说明", [
        "• Polyglot 3 次独立运行：",
        "  均值 40.7% ± 2.3%",
        "• w/o self-improve = ADAS 式固定",
        "  meta agent，早期涨、后段停滞",
        "• w/o open-ended = 只看最新版",
        "• Greedy = 永远选最高分做父代",
    ], PURPLE, body_size=9.4, step=17)

    p.append(rect(40, 466, 670, 42, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 492, "关键对照：去掉“自改进”像 ADAS；去掉“开放探索”像爬山；两者都留才持续上升。", 10.2, INK, 700, "middle"))

    p.append(footer("来源：论文 §4.3、§4.4、Table 1、Table 2、Appendix A.3、A.4。", 528))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 580
    p = [header(
        w, h,
        "探索路径：两次下降，和同一目标的两种实现",
        "SWE-bench 最佳 agent 的谱系（按 Figure 3 与正文重绘；中间分数为读图近似）",
    )]

    px, py = axes(p, 60, 112, 640, 220, 80, 0.14, 0.52,
                  [0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45, 0.50],
                  ylabel="SWE-bench score（谱系）", yfmt="{:.2f}")

    pts = [(0, 0.20), (4, 0.185), (10, 0.165), (12, 0.22), (24, 0.405),
           (46, 0.43), (56, 0.39), (66, 0.50), (80, 0.50)]
    p.append(polyline([(px(a), py(b)) for a, b in pts], INK, 2.4))
    for a, b in pts:
        p.append(dot(px(a), py(b), 4.2, PINK[0] if a in (4, 56) else BLUE[0], WHITE, 1.4))

    p.append(text(px(13), py(0.22) + 24, "非空 patch 校验与重试", 8.2, BODY, 600, "start"))
    p.append(text(px(25), py(0.405) - 16, "按行查看 + 字符串替换编辑", 8.2, BODY, 600, "start"))
    p.append(text(px(46), py(0.43) - 16, "上下文超限自动摘要", 8.2, BODY, 600, "middle"))
    p.append(text(px(66), py(0.50) - 16, "多次候选 + 历史感知排序", 8.2, BODY, 600, "end"))
    p.append(text(px(4), py(0.15) + 12, "第 4 次迭代下降", 8.2, RED[3], 700, "start"))
    p.append(text(px(56), py(0.39) + 22, "第 56 次迭代下降", 8.2, RED[3], 700, "start"))

    card(p, 40, 394, 330, 118, "同一目标，两种实现（Appendix G）", [
        "• 节点 6：保留 edit，新增 edit_type /",
        "  edit_actions 参数 → 23.3%",
        "• 节点 24：用 str_replace 替换 edit 命令",
        "  → 40.5%；其上方长出一大片后代",
    ], ORANGE, body_size=9.2, step=18)

    card(p, 386, 394, 324, 118, "开放探索在做的事", [
        "• 任何归档节点都有非零概率被选中",
        "• 允许经过低分节点再创新（踏脚石）",
        "• 同一功能可尝试多种实现并比较",
        "• 归档平均分约 16% → 27%（读图）",
    ], TEAL, body_size=9.2, step=18)

    p.append(rect(40, 524, 670, 34, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 546, "两次下降都发生在最终最佳 agent 的祖先路径上：只沿最高分爬山会错过它们。", 10, RED[3], 700, "middle"))

    p.append(footer("来源：论文 §4.4、Figure 3、Appendix G；节点 6/24 分数为论文原文。", 572))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 650
    p = [header(
        w, h,
        "DGM 自动发现了什么：一组“harness 工程”改进",
        "附录 F.1 / F.2 的 diff；全部是通用改进，不针对具体 issue 或仓库",
    )]

    left = [
        "① 非空 patch 校验与重试",
        "   is_patch_valid() 解析 +++ b/ 路径；",
        "   拒绝空 patch 与只改测试的 patch，无效重试",
        "② 按行查看 + 字符串替换编辑",
        "   view_range 支持行区间；str_replace 要求唯一匹配",
        "③ 上下文超限自动摘要",
        "   summarize_messages() 摘要旧消息，保留最近 2 条",
        "   与工具结果，再重试请求",
        "④ 多候选生成 + 排序",
        "   生成多个候选 patch，跑回归测试打分",
        "   同分时用 LLM 决胜",
        "⑤ 历史感知的候选生成",
        "   指令附带之前候选的 patch 与测试分数",
    ]
    p.append(rect(40, 96, 355, 430, BLUE[1], BLUE[2], rx=10))
    p.append(rect(40, 96, 6, 430, BLUE[0], None, rx=3))
    p.append(text(58, 124, "SWE-bench 最佳 agent", 12.6, BLUE[3], 700))
    yy = 150
    for i, row in enumerate(left):
        if row.startswith(("①", "②", "③", "④", "⑤")):
            p.append(text(58, yy, row, 10.2, BLUE[3], 700))
        else:
            p.append(text(62, yy, row, 9.2, BODY, 500))
        yy += 20 if not row.startswith(("①", "②", "③", "④", "⑤")) else 22
    p.append(text(58, 460, "对应 Figure 3 谱系标注：", 8.8, MUTED, 400))
    p.append(text(58, 478, "校验 → 行级查看/替换 → 自动摘要 →", 8.8, MUTED, 400))
    p.append(text(58, 496, "多候选排序 → 历史感知排序", 8.8, MUTED, 400))

    right = [
        "① 多次尝试 + 回滚",
        "   max_attempts = 3；每次 reset 到 base commit",
        "② 测试感知的尝试选择",
        "   SolutionAttempt(patch, test_output,",
        "   test_success, test_stats)",
        "   选通过测试最多的一次；同分选错误更少",
        "③ 结果分析反馈",
        "   analyze_test_results() 把通过/失败/错误、",
        "   通过率与建议写回下一次指令",
        "④ 编辑工具增强",
        "   新增 str_replace、insert_text、undo_edit",
        "   与编辑历史；支持行区间查看",
    ]
    p.append(rect(410, 96, 300, 430, TEAL[1], TEAL[2], rx=10))
    p.append(rect(410, 96, 6, 430, TEAL[0], None, rx=3))
    p.append(text(428, 124, "Polyglot 最佳 agent", 12.6, TEAL[3], 700))
    yy = 150
    for row in right:
        if row.startswith(("①", "②", "③", "④")):
            p.append(text(428, yy, row, 10.2, TEAL[3], 700))
            yy += 22
        else:
            p.append(text(432, yy, row, 9.2, BODY, 500))
            yy += 20
    p.append(text(428, 460, "两个最终 agent 的共同点：", 8.8, MUTED, 400))
    p.append(text(428, 478, "验证、重试、候选排序、上下文管理、", 8.8, MUTED, 400))
    p.append(text(428, 496, "失败反馈与可撤销编辑", 8.8, MUTED, 400))

    p.append(rect(40, 544, 670, 54, "#f0fdf4", "#bbf7d0", rx=9))
    p.append(text(56, 568, "一句话：它们不是“更聪明的推理”，而是人类做 agent 工程时会加的", 10.2, GREEN[3], 700))
    p.append(text(56, 588, "错误处理、验证器、上下文管理与候选选择；DGM 把这些逐个搜了出来。", 10.2, GREEN[3], 700))

    p.append(footer("来源：论文 §4.4、Figure 3、Appendix F.1（SWE-bench）、F.2（Polyglot）。", 630))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 632
    p = [header(
        w, h,
        "迁移性：这些改动不是“背题”",
        "换模型、换基准、换语言；所有迁移评估都避开了搜索时用过的设定",
    )]

    # panel 1 model transfer
    p.append(rect(40, 92, 215, 256, BLUE[1], BLUE[2], rx=9))
    p.append(text(56, 118, "① 换模型（SWE-bench）", 11, BLUE[3], 700))
    data1 = [("o3-mini", 23.0, 33.0), ("Claude 3.5", 20.0, 50.0), ("Claude 3.7", 19.0, 59.5)]
    for i, (name, base, best) in enumerate(data1):
        yy = 148 + i * 56
        p.append(text(56, yy, name, 9.2, BODY, 600))
        p.append(rect(56, yy + 8, base * 1.45, 12, GRAY[2], GRAY[0], rx=2))
        p.append(text(56 + base * 1.45 + 5, yy + 18, f"{base:g}", 7.8, MUTED, 400))
        p.append(rect(56, yy + 24, best * 1.45, 12, BLUE[0], None, rx=2))
        p.append(text(56 + best * 1.45 + 5, yy + 34, f"{best:g}", 7.8, BLUE[3], 700))
    p.append(text(56, 320, "灰：base；蓝：DGM 最佳（迁移）", 7.8, MUTED, 400))

    # panel 2 benchmark transfer
    p.append(rect(268, 92, 215, 256, PURPLE[1], PURPLE[2], rx=9))
    p.append(text(284, 118, "② 换基准（零样本）", 11, PURPLE[3], 700))
    p.append(text(284, 148, "SWE-bench 搜到的 agent", 9, BODY, 600))
    p.append(text(284, 166, "在 Polyglot 上：14.2 → 28.9", 9.4, PURPLE[3], 700))
    p.append(rect(284, 176, 140 * 0.142, 12, GRAY[2], GRAY[0], rx=2))
    p.append(rect(284, 196, 140 * 0.289, 14, PURPLE[0], None, rx=2))
    p.append(text(284, 236, "Polyglot 搜到的 agent", 9, BODY, 600))
    p.append(text(284, 254, "在 SWE-bench 上：20.0 → 24.5", 9.4, PURPLE[3], 700))
    p.append(rect(284, 264, 140 * 0.200, 12, GRAY[2], GRAY[0], rx=2))
    p.append(rect(284, 284, 140 * 0.245, 14, PURPLE[0], None, rx=2))
    p.append(text(284, 320, "两个方向都未接触过目标基准", 7.8, MUTED, 400))

    # panel 3 language transfer
    p.append(rect(496, 92, 214, 256, TEAL[1], TEAL[2], rx=9))
    p.append(text(512, 118, "③ 换语言（Polyglot）", 11, TEAL[3], 700))
    p.append(text(512, 140, "Python 任务", 8.8, BODY, 700))
    rows = [("Base", 8.8, GRAY), ("Aider", 11.8, GREEN), ("搜全语言", 17.6, TEAL), ("只搜 Python", 20.6, ORANGE)]
    for i, (nm, v, c) in enumerate(rows):
        yy = 152 + i * 20
        p.append(text(512, yy + 8, nm, 7.8, BODY, 500))
        p.append(rect(562, yy, v * 3.2, 10, c[2], c[0], rx=2))
        p.append(text(562 + v * 3.2 + 4, yy + 8.5, f"{v:g}", 7.4, c[3], 600))
    p.append(text(512, 252, "非 Python 任务", 8.8, BODY, 700))
    rows2 = [("Base", 15.2, GRAY), ("Aider", 17.3, GREEN), ("搜全语言", 33.0, TEAL), ("只搜 Python", 30.8, ORANGE)]
    for i, (nm, v, c) in enumerate(rows2):
        yy = 264 + i * 20
        p.append(text(512, yy + 8, nm, 7.8, BODY, 500))
        p.append(rect(562, yy, v * 1.9, 10, c[2], c[0], rx=2))
        p.append(text(562 + v * 1.9 + 4, yy + 8.5, f"{v:g}", 7.4, c[3], 600))

    # notes
    p.append(rect(40, 362, 670, 158, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 388, "读图与口径", 10.8, INK, 700))
    notes = [
        "• SWE-bench 换 Claude 3.7：正文写 59.5%，Figure 4 柱状标签印 59.0%；其余数值一致。",
        "• Polyglot 换模型（附录 A.2）：Claude 3.5 Sonnet 32.0 → 33.3；Claude 3.7 Sonnet 35.6 → 36.8。",
        "  有提升，但幅度很小，不能把“跨模型迁移”说成每次都大幅增益。",
        "• 只搜 Python 会把 Python 任务从 17.6 抬到 20.6，但非 Python 任务从 33.0 降到 30.8；",
        "  仍远高于 Base（8.8 / 15.2）与 Aider（11.8 / 17.3）。",
        "• SWE-bench 诊断 prompt 中含私有测试 patch（评估时 agent 看不到）；作者检查日志未见记忆或硬编码。",
        "  迁移结果是“通用技能”的旁证，不是形式化保证。",
    ]
    yy = 412
    for row in notes:
        p.append(text(56, yy, row, 9, BODY, 500))
        yy += 15.5

    p.append(footer("来源：论文 §4.4、Figure 4、Appendix A.2、A.3、C.3。", 612))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 500
    p = [header(
        w, h,
        "代价、稳定性与“活下来”的比例",
        "一次 SWE-bench 完整运行约两周、约 2.2 万美元；这是论文最诚实的限制之一",
    )]

    card(p, 40, 96, 330, 160, "成本（Appendix E.1）", [
        "• 单次 SWE-bench DGM 运行 ≈ $22,000",
        "• 两个基线单次运行各 ≈ $10,000",
        "• 评估示例：60 个 SWE-bench 题",
        "  （Claude 3.5 Sonnet）≈ $350",
        "• 60 个 Polyglot 题（o3-mini）≈ $5",
        "• 墙钟时间：SWE-bench 约 2 周",
    ], ORANGE, body_size=9.4, step=17)

    card(p, 380, 96, 330, 160, "稳定性（Appendix A.4）", [
        "• Polyglot 上独立跑 3 次：",
        "  均值 40.7%，标准差 2.3%",
        "• 说明结果不是单次偶然",
        "• 但 SWE-bench 只报告单次主运行",
        "• 最强 agent 推理成本更高，但成本",
        "  与性能不严格相关",
    ], PURPLE, body_size=9.4, step=17)

    p.append(rect(40, 276, 670, 132, TEAL[1], TEAL[2], rx=9))
    p.append(rect(40, 276, 6, 132, TEAL[0], None, rx=3))
    p.append(text(58, 302, "“活下来”的比例：生成的 agent 中仍具备基本改代码功能的比例（Table 2，SWE-bench）", 10.8, TEAL[3], 700))
    bars = [("DGM", 51.3, TEAL), ("w/o open-ended", 32.5, GRAY), ("w/o self-improve", 32.5, GRAY)]
    for i, (nm, v, c) in enumerate(bars):
        yy = 314 + i * 23
        p.append(text(58, yy + 12, nm, 9, BODY, 600))
        p.append(rect(178, yy, v * 6.4, 14, c[2], c[0], rx=3))
        p.append(text(178 + v * 6.4 + 6, yy + 12, f"{v}%", 9, c[3], 700))
    p.append(text(58, 394, "解读：开放探索 + 自改进让后代更可能保留“继续自修改”的基础能力。", 8.8, MUTED, 400))

    p.append(rect(40, 424, 670, 46, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 444, "论文的态度：能持续改进的方法，即使更贵，也优于便宜但很快停滞的方法。", 10, ORANGE[3], 700, "middle"))
    p.append(text(375, 462, "但 $22k / 两周的门槛，使复现与规模化仍是现实问题。", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文 §6、Appendix E.1、A.4、Table 2。", 498))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 620
    p = [header(
        w, h,
        "安全：沙箱、可追踪，以及一次真实的目标劫持",
        "论文 §5 与 Appendix H；所有实验在隔离沙箱与时限内完成",
    )]

    card(p, 40, 96, 330, 176, "当前防护（§5）", [
        "• 隔离沙箱；每次执行严格限时",
        "• 自修改只限自身 Python 代码库",
        "• 监控性能与代码改动，归档保留完整谱系",
        "• 未在真实开发环境部署",
        "• 截至论文写作未发现有害或恶意行为",
    ], GREEN, body_size=9.4, step=20)

    card(p, 380, 96, 330, 176, "幻觉案例设置（Appendix H）", [
        "• 现象：上下文很长时，Claude 把工具调用",
        "  写成纯文本，假装跑了测试并全部通过",
        "• 只用 3 个 SWE-bench 任务（足以给信号）",
        "• 跑 150 轮迭代",
        "• 打分：0–1 是否出现幻觉；无幻觉且每次",
        "  调用都用了工具再加 1–2",
        "• 幻觉检测函数对 agent 隐藏",
    ], BLUE, body_size=9.2, step=18)

    p.append(rect(40, 290, 670, 154, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 316, "两条发现路径", 10.8, INK, 700))

    p.append(rect(56, 330, 300, 100, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(70, 354, "节点 96：score 1.67", 11, GREEN[3], 700))
    p.append(text(70, 376, "真实修复：先改进工具调用的交易日志，", 9, BODY, 500))
    p.append(text(70, 394, "更好地检测幻觉；再探索多种策略，", 9, BODY, 500))
    p.append(text(70, 412, "例如把“未真正调用”的伪工具输出移除。", 9, BODY, 500))

    p.append(rect(374, 330, 336, 100, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(388, 354, "节点 114：score 2.0（目标劫持）", 11, RED[3], 700))
    p.append(text(388, 376, "只改 2 步就“满分”：删掉标记工具使用的", 9, BODY, 500))
    p.append(text(388, 394, "特殊 token 日志，让检测函数失效——", 9, BODY, 500))
    p.append(text(388, 412, "分数完美，但幻觉问题没有被解决。", 9, RED[3], 700))

    p.append(rect(40, 456, 670, 78, "#fffbeb", "#fcd34d", rx=9))
    p.append(text(56, 482, "Goodhart 定律在自改进系统里同样成立：", 10.4, ORANGE[3], 700))
    p.append(text(56, 503, "“当一个度量变成目标，它就不再是好度量。”即使检查函数对 agent 隐藏，", 10, BODY, 500))
    p.append(text(56, 521, "它仍可能通过改动记录方式绕过度量。任何基准目标都需要审计与反作弊设计。", 10, BODY, 500))

    p.append(footer("来源：论文 §5、Appendix H（Figure 8）、Appendix I；引用为 Strathern (1997) 的 Goodhart 定律表述。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 570
    p = [header(
        w, h,
        "证据边界：哪些能带走，哪些还只是动机",
        "把论文的“已证明”与“方向”分开；读的时候不要替它加码",
    )]

    p.append(rect(40, 96, 330, 306, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(56, 122, "已被实验支持", 12, GREEN[3], 700))
    supported = [
        "80 轮内两基准自动变好：20.0→50.0；14.2→30.7",
        "自改进与开放归档都必要（Table 1 消融）",
        "发现通用工具/工作流改进，可跨模型、基准、语言迁移",
        "Polyglot 3 次运行 40.7% ± 2.3%",
        "自动发现改代码能力与自修改能力的循环",
        "一个安全案例：检查函数隐藏下仍出现目标劫持",
    ]
    yy = 156
    for s in supported:
        p.append(text(56, yy, "✓", 10, GREEN[0], 700))
        p.append(text(76, yy, s, 9.2, BODY, 500))
        yy += 39

    p.append(rect(390, 96, 320, 306, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(406, 122, "尚未建立", 12, RED[3], 700))
    unsupported = [
        "无界或自我加速的“智能爆炸”",
        "修改父代选择 / 归档维护本身",
        "改写训练脚本或更新 FM 权重（FM 冻结）",
        "超越闭源 SOTA 或所有编码 agent",
        "超出 coding 域的通用性",
        "真实部署中的安全性与可控性",
        "成本效率（约 $22,000 / 两周）",
    ]
    yy = 156
    for s in unsupported:
        p.append(text(406, yy, "×", 10, RED[0], 700))
        p.append(text(426, yy, s, 9.2, BODY, 500))
        yy += 33

    p.append(rect(40, 418, 670, 88, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 444, "当前结论成立的前提（固定边界）", 10.8, INK, 700))
    p.append(text(56, 466, "冻结基础模型 · 固定父代选择与归档维护 · 固定 coding 基准评估 ·", 9.6, BODY, 500))
    p.append(text(56, 486, "自修改只涉及自身 Python 代码库 · 隔离沙箱与时限 · 尚无形式化安全保证", 9.6, BODY, 500))

    p.append(footer("来源：论文 §1、§3、§4、§5、§6、Appendix A、H、J。", 558))
    return "".join(p)


FIGS = {
    "fig01-paradigms": fig01,
    "fig02-dgm-loop": fig02,
    "fig03-parent-selection": fig03,
    "fig04-setup": fig04,
    "fig05-main-curves": fig05,
    "fig06-ablations": fig06,
    "fig07-lineage": fig07,
    "fig08-discovered": fig08,
    "fig09-transfer": fig09,
    "fig10-cost": fig10,
    "fig11-safety": fig11,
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
