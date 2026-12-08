#!/usr/bin/env python3
"""Generate the eleven diagrams for the RRSI article.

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


def star(x, y, r, fill):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rr = r if i % 2 == 0 else r * 0.45
        pts.append(f"{x + rr * math.cos(ang):.2f},{y + rr * math.sin(ang):.2f}")
    return (
        f'<polygon points="{" ".join(pts)}" fill="{fill}" '
        f'stroke="{WHITE}" stroke-width="1.5"/>'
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
    {text(width / 2, 40, title, 22, INK, 700, "middle")}
    {text(width / 2, 64, subtitle, 12.2, MUTED, 400, "middle")}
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


def pill(p, x, y, w, h, label, color, size=9.6):
    p.append(rect(x, y, w, h, color[1], color[2], rx=h / 2))
    p.append(text(x + w / 2, y + h / 2 + 3.4, label, size, color[3], 600, "middle"))


def axis(p, x, y, w, h, xmin, xmax, ymin, ymax, xticks, yticks, xlabel, ylabel,
         xfmt=lambda v: f"{v:g}", yfmt=lambda v: f"{v:g}"):
    p.append(line(x, y, x, y + h, LINE, 1.4))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    for i in range(yticks + 1):
        v = ymin + (ymax - ymin) * i / yticks
        yy = y + h - (v - ymin) / (ymax - ymin) * h
        p.append(line(x, yy, x + w, yy, GRID, 1))
        p.append(text(x - 8, yy + 3, yfmt(v), 8.4, MUTED, 400, "end"))
    for i in range(xticks + 1):
        v = xmin + (xmax - xmin) * i / xticks
        xx = x + (v - xmin) / (xmax - xmin) * w
        p.append(line(xx, y + h, xx, y + h + 4, LINE, 1))
        p.append(text(xx, y + h + 16, xfmt(v), 8.4, MUTED, 400, "middle"))
    p.append(text(x + w / 2, y + h + 34, xlabel, 10, MUTED, 500, "middle"))
    # vertical y label
    p.append(
        f'<text x="{x - 48}" y="{y + h / 2}" font-size="10" fill="{MUTED}" '
        f'font-weight="500" text-anchor="middle" '
        f'transform="rotate(-90 {x - 48} {y + h / 2})">{esc(ylabel)}</text>'
    )


def xpos(x, w, xmin, xmax, v):
    return x + (v - xmin) / (xmax - xmin) * w


def ypos(y, h, ymin, ymax, v):
    return y + h - (v - ymin) / (ymax - ymin) * h


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 680
    p = [header(
        w, h,
        "Agent = 冻结策略 + 可编辑 Harness",
        "harness 决定模型每一步看到什么；改进 harness 就是 agent 系统级的递归自我改进",
    )]

    p.append(rect(300, 190, 150, 72, BLUE[1], BLUE[2], rx=12))
    p.append(text(375, 222, "冻结策略 π", 15, BLUE[3], 700, "middle"))
    p.append(text(375, 244, "权重不变", 9.6, BODY, 500, "middle"))

    left = [
        (40, 96, "系统 / 任务提示", "告诉它目标与规则"),
        (40, 178, "控制流", "何时计划、行动、反思"),
        (40, 260, "工具接口", "能调用什么、怎么描述"),
        (40, 342, "记忆", "存什么、何时写"),
        (40, 424, "技能 / 子代理", "可复用的能力单元"),
    ]
    right = [
        (550, 96, "上下文管理", "每一步看到什么"),
        (550, 178, "动态工具带", "按任务装配工具"),
        (550, 260, "配置", "超时、轮数、预算"),
        (550, 342, "输出管线", "交付物怎么落盘"),
        (550, 424, "反馈分析器", "失败轨迹归因"),
    ]
    for x, y, title, sub in left:
        arrow_box(p, x, y, 160, 58, title, sub, TEAL, 11.2, 8.8)
        p.append(line(x + 160, y + 29, 298, 220, LINE, 1.5, marker="arrow"))
    for x, y, title, sub in right:
        arrow_box(p, x, y, 160, 58, title, sub, PURPLE, 11.2, 8.8)
        p.append(line(x, y + 29, 452, 220, LINE, 1.5, marker="arrow"))

    # execution loop strip (below the anatomy, no overlap)
    p.append(line(375, 262, 375, 506, LINE, 1.6, marker="arrow"))
    p.append(text(388, 292, "任务 x", 9.5, MUTED, 500))
    loops = [
        (30, "H_t 执行", "在 evolve set 上跑"),
        (175, "轨迹 τ", "工具调用 / 输出 / 状态"),
        (320, "Verifier", "r(x,τ) ∈ [0,1]"),
        (465, "反馈 F_t", "跨轮失败分析"),
        (610, "提案 + 选择", "生成并筛选候选"),
    ]
    for x, title, sub in loops:
        arrow_box(p, x, 510, 120, 58, title, sub, BLUE, 10.4, 8.2)
    for x in (150, 295, 440, 585):
        p.append(line(x, 539, x + 23, 539, LINE, 1.5, marker="arrow"))
    p.append(polyline([(730, 539), (738, 539), (738, 590), (90, 590), (90, 568)],
                      BLUE[0], 1.6, dashed=True, marker="arrow-blue"))
    p.append(text(410, 608, "H_{t+1} 回到下一轮：递归自我改进的循环", 10.5, BLUE[3], 600, "middle"))

    p.append(text(375, 634, "同一个冻结模型，换一套 harness，系统能力可以显著不同。", 11.5, INK, 600, "middle"))
    p.append(text(375, 654, "RRSI 不改权重，也不限制可编辑空间；它约束的是「反馈如何变成永久修改」。", 10.4, MUTED, 500, "middle"))
    p.append(footer("示意图；模块按论文定义归纳，不代表固定实现。", 674))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 520
    p = [header(
        w, h,
        "进化分数涨了，迁移收益却不一定留下",
        "agentic workspace：横轴是 evolve split 相对提升，纵轴是 OOD held-out 相对提升",
    )]
    x0, y0, pw, ph = 110, 100, 560, 300
    xmin, xmax, ymin, ymax = 0, 5, -6, 12
    axis(p, x0, y0, pw, ph, xmin, xmax, ymin, ymax, 5, 6,
         "evolve split 相对提升 (%)", "OOD held-out 相对提升 (%)")

    # no-transfer region
    yzero = ypos(y0, ph, ymin, ymax, 0)
    p.append(rect(x0, yzero, pw, y0 + ph - yzero, "#fef2f2", None, rx=0, opacity="0.9"))
    p.append(text(x0 + 12, y0 + ph - 14, "OOD 不涨：进化收益没有迁移", 9.4, RED[3], 600))

    # 1:1 line
    p.append(line(xpos(x0, pw, xmin, xmax, 0), ypos(y0, ph, ymin, ymax, 0),
                  xpos(x0, pw, xmin, xmax, 5), ypos(y0, ph, ymin, ymax, 5),
                  LINE, 1.4, dashed=True))
    p.append(text(xpos(x0, pw, xmin, xmax, 3.55), ypos(y0, ph, ymin, ymax, 4.15),
                  "1:1 transfer", 8.8, MUTED, 500))

    pts = [
        ("RRSI", 1.23, 9.82, BLUE[0], "star", (12, -16)),
        ("Meta-Harness", 4.03, 2.34, GRAY[0], "dot", (14, -8)),
        ("Unregularized", 3.80, 1.51, GRAY[0], "dot", (14, 14)),
        ("HarnessX", 2.68, 0.00, GRAY[0], "dot", (14, 14)),
        ("AHE", 1.45, -1.34, GRAY[0], "dot", (-10, -12)),
        ("TTHE", 1.90, -4.35, RED[0], "dot", (14, 6)),
    ]
    for label, xv, yv, color, shape, (dx, dy) in pts:
        xx = xpos(x0, pw, xmin, xmax, xv)
        yy = ypos(y0, ph, ymin, ymax, yv)
        if shape == "star":
            p.append(star(xx, yy, 9, color))
        else:
            p.append(dot(xx, yy, 5.5, color))
        p.append(text(xx + dx, yy + dy, label, 9.6 if label != "RRSI" else 10.6,
                      color if label == "RRSI" else BODY, 700 if label == "RRSI" else 500,
                      "start" if dx > 0 else "end"))

    p.append(text(375, 456, "先验方法把 evolve 分数推高，OOD 收益却很少；TTHE 甚至低于起点 H0。", 11, INK, 600, "middle"))
    p.append(text(375, 478, "RRSI 的 evolve 涨幅最小，OOD 涨幅最大：这正是正则化刻意做的交换。", 10.4, MUTED, 500, "middle"))
    p.append(footer("数据来自论文表 1；相对提升 = (分数 − H0) / H0。", 506))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 380
    p = [header(
        w, h,
        "过拟合不是一种行为，而是三种耦合行为",
        "基准拟合、噪声追逐、复杂度累积，一起把 evolve→transfer 的缺口拉大",
    )]
    cols = [
        (30, "基准拟合", "把评分器 / 体裁 / 任务模式写进 harness", ORANGE, [
            "任务名、实体名、答案值",
            "评分 rubric 的词汇与维度",
            "特定交付物体裁的协议块",
        ]),
        (265, "噪声追逐", "在有限 evolve set 上反复自适应", PURPLE, [
            "同一批任务被多轮复用",
            "随机赢家变成永久状态",
            "小回退被误判为噪声",
        ]),
        (500, "复杂度累积", "用更多 token / 步数换分数", GRAY, [
            "上下文与工具不断膨胀",
            "增量收益无法归因",
            "分数涨、机制没变",
        ]),
    ]
    for x, title, sub, color, rows in cols:
        p.append(rect(x, 92, 220, 168, color[1], color[2], rx=10))
        p.append(rect(x, 92, 220, 5, color[0], None, rx=2))
        p.append(text(x + 16, 122, title, 14, color[3], 700))
        p.append(text(x + 16, 143, sub, 9.2, BODY, 500))
        yy = 170
        for row in rows:
            bullet(p, x + 16, yy, row, 9.6, color[0])
            yy += 24

    for cx in (140, 375, 610):
        p.append(line(cx, 266, cx, 294, RED[0], 1.8, marker="arrow-red"))
    p.append(rect(80, 300, 590, 42, RED[1], RED[2], rx=10))
    p.append(text(375, 326, "有限反馈 + 高表达力搜索 = 自适应过拟合", 13, RED[3], 700, "middle"))
    p.append(text(375, 362, "关键不是「留出更多任务」，而是约束反馈如何被用来做决定。", 10.4, MUTED, 500, "middle"))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 680
    p = [header(
        w, h,
        "RRSI：正则化搜索轨迹，而不是限制编辑空间",
        "prompt、控制流、工具、记忆、技能、子代理……全部保持可编辑",
    )]
    p.append(rect(150, 84, 450, 34, BLUE[1], BLUE[2], rx=17))
    p.append(text(375, 106, "Ω(H) 全开：任何 harness 组件都可以改、加、删", 10.4, BLUE[3], 600, "middle"))

    # proposal side
    p.append(rect(24, 136, 336, 416, "#f8fafc", "#e2e8f0", rx=12))
    p.append(text(192, 162, "提案侧：控制搜索容量怎么用", 12.4, TEAL[3], 700, "middle"))
    prop = [
        ("A  L0 风格：退火编辑预算", ["早期允许多个协调修改", "后期只允许 1 个可归因编辑"]),
        ("B  证据感知的信用分配", ["记录组件、假设、diff、ΔS、ΔC", "被否证的假设不再反复试探"]),
        ("C  结构化探索", ["监控是否卡在 prompt 改写", "停滞时把预算转向未试组件"]),
    ]
    yy = 184
    for title, rows in prop:
        p.append(rect(42, yy, 300, 104, TEAL[1], TEAL[2], rx=9))
        p.append(text(56, yy + 23, title, 10.8, TEAL[3], 700))
        for j, row in enumerate(rows):
            p.append(text(56, yy + 47 + j * 19, row, 9.2, BODY, 500))
        yy += 118

    # selection side
    p.append(rect(390, 136, 336, 416, "#f8fafc", "#e2e8f0", rx=12))
    p.append(text(558, 162, "选择侧：哪些涨分能变成永久状态", 12.4, PURPLE[3], 700, "middle"))
    sel = [
        ("D  泄漏筛查：先看 diff，再看分数", "拒绝任务名 / 实体名 / 答案 / 惰性机械"),
        ("E  噪声下限：S ≥ S* − δ", "不让一连串小回退伪装成噪声"),
        ("F  成本感知接受：ΔC ≤ β0 + β1ΔS", "多花的 token 必须由可测收益买单"),
        ("G  结构化剪枝：删掉没有正贡献的组件", "让保留的 harness 结构上更稀疏"),
    ]
    yy = 184
    for title, sub in sel:
        p.append(rect(408, yy, 300, 78, PURPLE[1], PURPLE[2], rx=9))
        p.append(text(422, yy + 23, title, 10.6, PURPLE[3], 700))
        p.append(text(422, yy + 46, sub, 9.0, BODY, 500))
        yy += 90

    # center transition
    p.append(line(360, 330, 388, 330, LINE, 1.8, marker="arrow"))
    p.append(line(330, 574, 330, 604, LINE, 1.8, marker="arrow"))
    p.append(rect(146, 610, 460, 30, "#f1f5f9", "#e2e8f0", rx=8))
    p.append(text(376, 630, "H_{t+1} = 最佳可接受候选；一个都不合格就保留 H_t", 10.2, INK, 600, "middle"))
    p.append(footer("对应论文图 2 的 A–G 七项约束；L0 / L1 / L2 是角色类比，不是形式化惩罚项。", 662))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 452
    p = [header(
        w, h,
        "编辑预算随时间退火：早期探索，后期归因",
        "b_t = b_min + (b_max − b_min) · ½(1 + cos(πt / T))",
    )]
    x0, y0, pw, ph = 105, 105, 555, 235
    xmin, xmax, ymin, ymax = 0, 20, 0, 5
    axis(p, x0, y0, pw, ph, xmin, xmax, ymin, ymax, 5, 5,
         "进化轮次 t", "单个候选可捆绑的编辑数 b_t", xfmt=lambda v: f"{int(v)}")

    def curve(bmax, color, dashed=False):
        pts = []
        for i in range(101):
            t = 20 * i / 100
            b = 1 + (bmax - 1) * 0.5 * (1 + math.cos(math.pi * t / 20))
            pts.append((xpos(x0, pw, xmin, xmax, t), ypos(y0, ph, ymin, ymax, b)))
        return polyline(pts, color, 2.4, dashed=dashed)

    p.append(curve(4, BLUE[0]))
    p.append(curve(3, TEAL[0], dashed=True))
    p.append(text(430, 150, "coding / engineering：b_max = 4", 9.4, BLUE[3], 600))
    p.append(text(430, 170, "agentic workspace：b_max = 3", 9.4, TEAL[3], 600))
    p.append(text(x0 + 330, y0 + 92, "后期 b_t → 1", 9.8, BLUE[3], 600))
    p.append(text(x0 + 330, y0 + 110, "单个编辑的效果可归因", 8.8, BODY, 500))

    # bars at a few rounds
    for t, b, color in ((0, 4, BLUE[0]), (5, 3.5, BLUE[0]), (10, 2.5, BLUE[0]), (15, 1.5, BLUE[0]), (19, 1, BLUE[0])):
        xx = xpos(x0, pw, xmin, xmax, t)
        yy = ypos(y0, ph, ymin, ymax, b)
        p.append(polyline([(xx, y0 + ph), (xx, yy)], color, 1.4, dashed=True))
        p.append(dot(xx, yy, 3.6, color))

    p.append(rect(70, 390, 610, 34, BLUE[1], BLUE[2], rx=8))
    p.append(text(375, 411, "提案池每轮约 80 个原子编辑；b_t 限制的是「捆绑进一个候选」的数量，不是可提案空间。", 9.8, BLUE[3], 600, "middle"))
    p.append(footer("曲线按论文式 (4) 重绘；超参数见论文表 5。", 442))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 570
    p = [header(
        w, h,
        "选择侧是一条非补偿式流水线",
        "任何一道门不过，候选就不能替换现任 harness；分数不能补偿其它缺陷",
    )]

    def box(x, y, ww, hh, label, sub, color, ls=10.4, ss=8.6):
        arrow_box(p, x, y, ww, hh, label, sub, color, ls, ss)

    box(30, 96, 145, 52, "候选 diff", "实际改动，不是提案理由", GRAY, 10.0, 8.2)
    box(195, 96, 165, 52, "D 泄漏筛查", "critic 在评估前读 diff", RED, 10.2, 8.4)
    box(380, 96, 180, 52, "全量评估", "在 D_evolve 上跑 k 次", BLUE, 10.2, 8.4)
    p.append(line(175, 122, 193, 122, LINE, 1.6, marker="arrow"))
    p.append(line(360, 122, 378, 122, LINE, 1.6, marker="arrow"))
    p.append(text(292, 86, "评估前拦截", 9.0, RED[3], 600, "middle"))

    box(380, 178, 180, 52, "E 噪声下限", "S′ ≥ S* − δ", PURPLE, 10.4, 8.8)
    p.append(line(470, 148, 470, 176, LINE, 1.6, marker="arrow"))

    p.append(text(470, 260, "ΔS > δ ?", 10.6, INK, 700, "middle"))
    p.append(line(470, 230, 470, 250, LINE, 1.6))
    p.append(line(470, 268, 470, 282, LINE, 1.6))
    p.append(line(215, 282, 535, 282, LINE, 1.6))
    p.append(line(215, 282, 215, 290, LINE, 1.6, marker="arrow"))
    p.append(line(535, 282, 535, 290, LINE, 1.6, marker="arrow"))
    p.append(text(335, 275, "是", 9.2, GREEN[3], 600, "middle"))
    p.append(text(545, 275, "否", 9.2, ORANGE[3], 600))

    box(70, 292, 290, 68, "F 成本感知接受", "ΔC ≤ β0 + β1ΔS", GREEN, 10.2, 8.6)
    box(390, 292, 290, 68, "区间内规则", "w_sΔS − w_cΔC + w_nν > 0", ORANGE, 10.2, 8.6)
    p.append(text(215, 348, "多花的 token 必须由收益买单", 8.2, BODY, 500, "middle"))
    p.append(text(535, 348, "省成本或尝试未用过的结构组件", 8.2, BODY, 500, "middle"))

    box(255, 396, 240, 48, "可接受集合 A_t", "通过所有门的候选", BLUE, 10.2, 8.4)
    p.append(line(215, 360, 215, 382, LINE, 1.6))
    p.append(line(215, 382, 300, 382, LINE, 1.6))
    p.append(line(300, 382, 300, 394, LINE, 1.6, marker="arrow-blue"))
    p.append(line(535, 360, 535, 382, LINE, 1.6))
    p.append(line(535, 382, 450, 382, LINE, 1.6))
    p.append(line(450, 382, 450, 394, LINE, 1.6, marker="arrow-blue"))

    box(230, 470, 290, 44, "H_{t+1} = argmax S′ 或保留 H_t", "S* 只更新，不下降", PURPLE, 9.6, 8.2)
    p.append(line(375, 444, 375, 468, LINE, 1.6, marker="arrow"))

    # pruning feedback
    box(30, 470, 170, 44, "G 剪枝目标", "近期无正贡献的组件", GRAY, 9.6, 8.2)
    p.append(polyline([(30, 492), (16, 492), (16, 80), (30, 80)],
                      GRAY[0], 1.4, dashed=True, marker="arrow-gray"))
    p.append(text(24, 244, "G 剪枝目标", 8.2, MUTED, 600))
    p.append(text(24, 258, "反馈给提案者", 8.0, MUTED, 500))
    p.append(footer("对应论文 Algorithm 2；区间内规则仅用于 ΔS ≤ δ 的分支。", 558))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 600
    p = [header(
        w, h,
        "九个 split 全部不倒退",
        "灰色为未进化 H0，蓝色为 RRSI；右侧为绝对分数变化",
    )]
    rows = [
        ("Coding", None, None, None),
        ("Terminal-Bench 2.1", 6.0, "74.2 → 80.2", "evolve"),
        ("SWE-bench Verified", 1.8, "82.0 → 83.8", "ood"),
        ("Agentic workspace", None, None, None),
        ("Harvey LAB", 1.1, "89.4 → 90.5", "evolve"),
        ("Harvey LAB held-out", 2.3, "86.9 → 89.2", "id"),
        ("JobBench", 4.7, "36.0 → 40.7", "ood"),
        ("GDPval", 3.5, "48.8 → 52.3", "ood"),
        ("APEX-Agents", 3.7, "34.2 → 37.9", "ood"),
        ("Engineering design", None, None, None),
        ("EngDesign", 4.9, "50.0 → 54.9", "evolve"),
        ("Frontier-Eng", 4.3, "17.7 → 22.0", "ood"),
    ]
    x0, xmax = 315, 7.0
    scale = 48
    y = 100
    for label, val, raw, role in rows:
        if val is None:
            p.append(text(40, y + 4, label, 11.2, INK, 700))
            p.append(line(40, y + 12, 700, y + 12, GRID, 1))
            y += 26
            continue
        color = {"evolve": "#93c5fd", "id": "#60a5fa", "ood": "#2563eb"}[role]
        p.append(text(40, y + 4, label, 9.8, BODY, 500))
        p.append(text(x0 - 8, y + 4, f"{val:+.1f}", 10.0, color, 700, "end"))
        p.append(rect(x0, y - 10, val * scale, 17, color, None, rx=3))
        p.append(text(x0 + val * scale + 8, y + 4, raw, 8.8, MUTED, 500))
        y += 37

    # axis
    ax_y = 552
    p.append(line(x0, ax_y, x0 + 7.2 * scale, ax_y, LINE, 1.2))
    for i in range(8):
        xx = x0 + i * scale
        p.append(line(xx, ax_y, xx, ax_y + 4, LINE, 1))
        p.append(text(xx, ax_y + 15, str(i), 8.2, MUTED, 400, "middle"))
    p.append(text(x0 + 3.6 * scale, ax_y + 30, "相对 H0 的提升（百分点）", 9.6, MUTED, 500, "middle"))

    # legend
    for i, (lab, c) in enumerate((("evolve", "#93c5fd"), ("ID held-out", "#60a5fa"), ("OOD", "#2563eb"))):
        p.append(rect(48 + i * 145, 570, 14, 10, c, None, rx=2))
        p.append(text(68 + i * 145, 579, lab, 9.0, BODY, 500))
    p.append(footer("数据来自论文图 3 与表 7 Run 1；绝对分数为百分制。", 594))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 500
    p = [header(
        w, h,
        "消融：去掉正则化，evolve 分数更高，迁移更差",
        "横轴是每个 trial 的 policy token（百万），纵轴是三个 agentic OOD 基准的平均分",
    )]
    x0, y0, pw, ph = 100, 100, 570, 300
    xmin, xmax, ymin, ymax = 1.5, 4.0, 39.0, 45.0
    axis(p, x0, y0, pw, ph, xmin, xmax, ymin, ymax, 5, 6,
         "policy tokens / trial（百万）", "OOD 平均分")

    # dominated region
    rx = xpos(x0, pw, xmin, xmax, 2.42)
    ry = ypos(y0, ph, ymin, ymax, 43.6)
    p.append(rect(rx, ry, x0 + pw - rx, y0 + ph - ry, "#f8fafc", None, rx=0))
    p.append(text(x0 + pw - 12, y0 + ph - 14, "RRSI 支配区：更多 token、更低 OOD", 8.8, MUTED, 500, "end"))

    pts = [
        ("H0", 1.56, 39.7, GRAY[0], "evolve 89.4", (10, 14)),
        ("Unregularized", 3.80, 40.3, RED[0], "evolve 92.8", (12, 18)),
        ("w/o proposal", 2.69, 41.9, ORANGE[0], "evolve 90.7", (-10, -10)),
        ("w/o acceptance", 3.59, 41.0, PURPLE[0], "evolve 91.5", (-14, -18)),
        ("RRSI", 2.42, 43.6, BLUE[0], "evolve 90.5", (10, -10)),
    ]
    for label, xv, yv, color, sub, (dx, dy) in pts:
        xx = xpos(x0, pw, xmin, xmax, xv)
        yy = ypos(y0, ph, ymin, ymax, yv)
        p.append(dot(xx, yy, 6 if label != "RRSI" else 8, color))
        anchor = "middle" if dx == 0 else ("start" if dx > 0 else "end")
        p.append(text(xx + dx, yy + dy, label, 9.8, color if label == "RRSI" else BODY, 700 if label == "RRSI" else 600, anchor))
        p.append(text(xx + dx, yy + dy + 14, sub, 8.4, MUTED, 500, anchor))

    p.append(text(375, 446, "Unregularized 的 evolve 分数最高（92.8），OOD 只比 H0 高 0.6 分，token 却翻到 3.80M。", 10.2, INK, 600, "middle"))
    p.append(text(375, 466, "RRSI 主动放弃一部分 evolve 分数，换来 OOD 43.6 与 2.42M token。", 9.8, MUTED, 500, "middle"))
    p.append(footer("数据来自论文表 2；OOD Avg. 为 JobBench / GDPval / APEX-Agents 的平均。", 490))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 520
    p = [header(
        w, h,
        "轨迹更短，token 更省",
        "agentic workspace 每个 trial 的平均步数；右侧标注可核对的 policy token 成本",
    )]
    rows = [
        ("AHE", 34.6, "3.82M"),
        ("HarnessX", 29.5, "约 2.9M"),
        ("Meta-Harness", 28.7, "约 2.7M"),
        ("TTHE", 27.3, "约 2.5M"),
        ("RRSI", 26.3, "2.42M"),
        ("H0", 21.2, "1.56M"),
    ]
    x0, scale = 220, 9.5
    y = 108
    for label, val, tok in rows:
        color = BLUE[0] if label == "RRSI" else ("#cbd5e1" if label == "H0" else GRAY[0])
        p.append(text(210, y + 5, label, 10.2, BODY, 700 if label == "RRSI" else 500, "end"))
        p.append(rect(x0, y - 10, val * scale, 20, color, None, rx=3))
        p.append(text(x0 + val * scale + 10, y + 5, f"{val:.1f} 步", 9.6, INK, 600))
        p.append(text(730, y + 5, f"token: {tok}", 9.0, MUTED, 500, "end"))
        y += 50

    p.append(line(x0, 420, x0 + 40 * scale, 420, LINE, 1.2))
    for i in range(0, 41, 10):
        xx = x0 + i * scale
        p.append(line(xx, 420, xx, 424, LINE, 1))
        p.append(text(xx, 437, str(i), 8.2, MUTED, 400, "middle"))
    p.append(text(x0 + 20 * scale, 454, "steps per trial", 9.6, MUTED, 500, "middle"))

    p.append(rect(70, 470, 610, 30, BLUE[1], BLUE[2], rx=8))
    p.append(text(375, 489, "AHE 比 RRSI 多 58% 的 token，但 OOD 平均低 4.4 分；RRSI 仍比 H0 多用 55% token。", 9.6, BLUE[3], 600, "middle"))
    p.append(footer("步数来自论文正文与图 4(b)；token 精确值仅 H0 / RRSI / AHE 在正文给出。", 516))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 590
    p = [header(
        w, h,
        "四个候选，四种被拒绝 / 接受的理由",
        "分数不是唯一标准：具体性、稳定性、成本一起决定去留",
    )]
    cards = [
        (34, 96, 330, 196, "Coding R0-A · 接受", GREEN, [
            "加入有界的完成前验证审计",
            "加入长任务非阻塞轮询指引",
            "evolve +3.93 分",
            "通过：收益 > 噪声，成本可接受",
        ]),
        (386, 96, 330, 196, "Coding R0-B · 拒绝", ORANGE, [
            "类似验证提醒 + 长任务指引",
            "evolve +1.69 分，但成本 +26.1%",
            "落在噪声带内，却要多花算力",
            "被成本规则拒绝",
        ]),
        (34, 314, 330, 196, "Coding R8-B · 拒绝", RED, [
            "把原始任务指令钉进完成门",
            "性能 −2.81 分，成本 −13.6%",
            "省 token 不能补偿性能下滑",
            "被噪声调整下限拒绝",
        ]),
        (386, 314, 330, 196, "Engineering R2 · 接受", GREEN, [
            "针对反复出现的工具错误",
            "“workdir must be an existing directory”",
            "122/244 → 128/244 passes",
            "成本仅 +1.6%，小而可复用",
        ]),
    ]
    for x, y, ww, hh, title, color, rows in cards:
        p.append(rect(x, y, ww, hh, color[1], color[2], rx=10))
        p.append(rect(x, y, 6, hh, color[0], None, rx=3))
        p.append(text(x + 20, y + 28, title, 11.8, color[3], 700))
        yy = y + 56
        for row in rows:
            bullet(p, x + 20, yy, row, 9.4, color[0])
            yy += 30

    p.append(text(375, 548, "R0-A 与 R0-B 表面上很像，但只有收益足够大、成本可解释的那个被留下。", 10.4, INK, 600, "middle"))
    p.append(text(375, 568, "RRSI 不是「分数高的就收」，而是「能通过多道非补偿式门槛的才收」。", 9.8, MUTED, 500, "middle"))
    p.append(footer("案例来自论文表 8。", 584))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 665
    p = [header(
        w, h,
        "留下的到底是机制，还是对评分器的拟合？",
        "同样的 base harness、evolve split、policy 与候选预算；三条最终 harness 的迁移对比",
    )]

    # two panels
    p.append(rect(36, 92, 330, 270, "#f8fafc", "#e2e8f0", rx=10))
    p.append(rect(384, 92, 330, 270, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(201, 116, "Harvey LAB evolve 分数", 10.6, INK, 700, "middle"))
    p.append(text(549, 116, "三个 agentic OOD 的平均分", 10.6, INK, 700, "middle"))

    def bars(panel_x, panel_w, ymin, ymax, values, title_color):
        base_y = 330
        chart_h = 180
        # axis
        p.append(line(panel_x + 44, 132, panel_x + 44, base_y, LINE, 1.0))
        for i in range(5):
            v = ymin + (ymax - ymin) * i / 4
            yy = base_y - (v - ymin) / (ymax - ymin) * chart_h
            p.append(line(panel_x + 44, yy, panel_x + panel_w - 20, yy, GRID, 1))
            p.append(text(panel_x + 38, yy + 3, f"{v:g}", 7.8, MUTED, 400, "end"))
        bw = 46
        gap = (panel_w - 90) / len(values)
        for i, (label, value, color) in enumerate(values):
            xx = panel_x + 62 + i * gap
            hh = (value - ymin) / (ymax - ymin) * chart_h
            p.append(rect(xx, base_y - hh, bw, hh, color, None, rx=2))
            p.append(text(xx + bw / 2, base_y - hh - 6, f"{value:.1f}", 8.8,
                          title_color if label == "RRSI" else BODY, 700 if label == "RRSI" else 500, "middle"))
            p.append(text(xx + bw / 2, base_y + 16, label, 8.2, BODY, 500, "middle"))

    bars(36, 330, 88, 94, [
        ("H0", 89.4, "#cbd5e1"),
        ("TTHE", 91.1, GRAY[0]),
        ("Meta", 93.0, GRAY[0]),
        ("RRSI", 90.5, BLUE[0]),
    ], BLUE[3])
    bars(384, 330, 37, 45, [
        ("H0", 39.7, "#cbd5e1"),
        ("TTHE", 38.0, RED[0]),
        ("Meta", 40.6, GRAY[0]),
        ("RRSI", 43.6, BLUE[0]),
    ], BLUE[3])

    # description cards
    descriptions = [
        ("Meta-Harness  ·  evolve 93.0 → OOD 40.6", "730 词必选工作法，item × dimension 覆盖矩阵；复述评分 rubric，按评分器而非任务拟合。", GRAY[0]),
        ("TTHE  ·  evolve 91.1 → OOD 38.0", "10 个协议块约 8,500 词；含 redline / tracked-changes 体裁，换基准就失效。", RED[0]),
        ("RRSI  ·  evolve 90.5 → OOD 43.6", "32 个候选中接受 4 个编辑：1 个覆盖/深度复查 + 3 个标准库探针，无 rubric / 领域词汇。", BLUE[0]),
    ]
    y = 386
    for title, desc, color in descriptions:
        p.append(rect(40, y, 670, 62, WHITE, "#e2e8f0", rx=8))
        p.append(rect(40, y, 5, 62, color, None, rx=2))
        p.append(text(56, y + 22, title, 10.2, INK, 700))
        p.append(text(56, y + 44, desc, 8.8, BODY, 500))
        y += 72

    p.append(text(375, 614, "进化分数最高 ≠ 迁移最好；留下的是机制还是对评分器的拟合，才是分水岭。", 10.0, INK, 600, "middle"))
    p.append(footer("数据来自论文表 1 与表 9；描述为论文对最终 harness 的定性归纳。", 648))
    return "".join(p)


# ------------------------------------------------------------------ main
def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figs = [
        ("fig01-harness-rsi.svg", fig01),
        ("fig02-overfitting-gap.svg", fig02),
        ("fig03-three-failure-modes.svg", fig03),
        ("fig04-rrsi-overview.svg", fig04),
        ("fig05-annealed-budget.svg", fig05),
        ("fig06-selection-gates.svg", fig06),
        ("fig07-main-results.svg", fig07),
        ("fig08-ablation.svg", fig08),
        ("fig09-cost-steps.svg", fig09),
        ("fig10-case-study.svg", fig10),
        ("fig11-what-survives.svg", fig11),
    ]
    for name, fn in figs:
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
