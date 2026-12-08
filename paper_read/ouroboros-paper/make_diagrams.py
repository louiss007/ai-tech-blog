#!/usr/bin/env python3
"""Generate the twelve diagrams for the Ouroboros article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import re
import unicodedata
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
    return ""


def pill(p, x, y, w, h, label, color, size=9.4, bold=600):
    p.append(rect(x, y, w, h, color[1], color[2], rx=h / 2))
    p.append(text(x + w / 2, y + h / 2 + 3.5, label, size, color[3], bold, "middle"))


def kv(p, x, y, k, v, kw=108, size=10.2):
    p.append(text(x, y, k, size, MUTED, 500))
    p.append(text(x + kw, y, v, size, INK, 600))


def display_width(value: str) -> int:
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in value)


def wrap_text(value: str, max_width: int = 52) -> list[str]:
    """Wrap mixed Chinese/English text without breaking English words."""
    tokens = re.findall(r"[A-Za-z0-9][A-Za-z0-9%./+\-]*|.", value)
    lines: list[str] = []
    cur = ""
    cur_width = 0
    for token in tokens:
        tw = display_width(token)
        if token.isspace():
            if cur:
                cur += token
                cur_width += tw
            continue
        if cur_width + tw > max_width and cur.strip():
            lines.append(cur.rstrip())
            cur = token
            cur_width = tw
        else:
            cur += token
            cur_width += tw
    if cur.strip():
        lines.append(cur.rstrip())
    return lines


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 610
    p = [header(
        w, h,
        "Ouroboros：监督者、可变仓库与审核闸门",
        "自修改发生在仓库里，最终权威留在监督者手里",
    )]

    # launcher
    p.append(rect(30, 92, 690, 72, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(46, 114, "Launcher + supervisor", 13, INK, 700))
    p.append(text(46, 133, "不可由 agent 改写", 9.2, MUTED, 500))
    for i, label in enumerate(["启动", "进程监督", "release 引导", "预算 / 租约", "崩溃恢复", "/panic"]):
        pill(p, 300 + (i % 3) * 136, 101 + (i // 3) * 28, 124, 22, label, GRAY)

    # repo
    p.append(rect(30, 190, 370, 238, BLUE[1], BLUE[2], rx=10))
    p.append(text(46, 216, "可变系统仓库（versioned repository）", 13, BLUE[3], 700))
    modules = [
        ("任务循环", "task loop"),
        ("工具", "tools"),
        ("提示词", "prompts"),
        ("记忆投影", "memory"),
        ("审核逻辑", "review logic"),
        ("基准适配器", "adapters"),
        ("身份 / 宪法", "identity"),
        ("用户界面", "interfaces"),
    ]
    for i, (name, sub) in enumerate(modules):
        col, row = i % 2, i // 2
        x = 46 + col * 174
        y = 236 + row * 44
        p.append(rect(x, y, 164, 34, WHITE, "#dbeafe", rx=6))
        p.append(text(x + 10, y + 15, name, 10.2, BLUE[3], 700))
        p.append(text(x + 10, y + 28, sub, 8.4, MUTED, 400))

    # runtime
    p.append(rect(430, 190, 290, 108, TEAL[1], TEAL[2], rx=10))
    p.append(text(446, 216, "Task runtime", 13, TEAL[3], 700))
    p.append(text(446, 239, "上下文组装 · 模型路由 · 工具循环", 10.2, BODY, 500))
    p.append(text(446, 260, "typed answer / reason codes", 9.4, MUTED, 400))
    p.append(text(446, 281, "execution · objective · review · artifact", 9.0, MUTED, 400))

    # external
    p.append(rect(430, 328, 290, 120, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(446, 354, "外部工作区 / 基准适配器", 13, ORANGE[3], 700))
    p.append(text(446, 377, "Terminal-Bench · OSWorld · SWE-bench Pro", 9.2, BODY, 500))
    p.append(text(446, 397, "GAIA · ProgramBench · CL-Bench", 9.2, BODY, 500))
    p.append(text(446, 421, "只返回 patch artifact / deliverable", 9.2, MUTED, 400))
    p.append(text(446, 439, "不能直接提交 live system repo", 9.2, RED[3], 600))

    # commit gate
    p.append(rect(30, 470, 690, 86, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(46, 496, "Reviewed commit gate（每个 context mode 都阻塞）", 13, PURPLE[3], 700))
    steps = ["preflight", "staged diff\nfingerprint", "multi-model\ndiff review", "re-fingerprint", "commit receipt"]
    for i, label in enumerate(steps):
        x = 46 + i * 132
        p.append(rect(x, 508, 118, 36, WHITE, "#ddd6fe", rx=6))
        for j, part in enumerate(label.split("\n")):
            p.append(text(x + 59, 524 + j * 12, part, 8.8, PURPLE[3], 600, "middle"))
        if i < 4:
            p.append(line(x + 118, 526, x + 126, 526, PURPLE[0], 1.6, marker="arrow-purple"))

    # arrows
    p.append(line(215, 164, 215, 188, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(400, 245, 428, 245, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(575, 298, 575, 326, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(575, 448, 575, 468, ORANGE[0], 2, marker="arrow-orange"))
    p.append(line(215, 428, 215, 468, PURPLE[0], 2, marker="arrow-purple"))
    # gate back to repo
    p.append(polyline([(90, 470), (90, 452), (18, 452), (18, 300), (28, 300)], PURPLE[0], 2, marker="arrow-purple"))
    p.append(text(110, 456, "审核后的 commit 成为后续任务的运行时", 8.6, PURPLE[3], 600))

    p.append(footer("外部产物与基准证据是独立 artifact；只有自仓库修改需要过审核闸门。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 580
    p = [header(
        w, h,
        "两种核心进化：自由进化与经验驱动进化",
        "一个把改进本身当任务，一个让普通工作暴露结构问题",
    )]

    # left panel
    p.append(rect(28, 92, 338, 360, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(197, 118, "A. 递归自由进化", 14, BLUE[3], 700, "middle"))
    p.append(text(197, 136, "recursive free evolution", 9.4, MUTED, 400, "middle"))
    left_steps = [
        ("检查当前系统", "读仓库、看瓶颈"),
        ("选择一项改进", "agent 自己决定"),
        ("实现并提交", "走同一条审核路径"),
        ("完成可调度下一轮", "改进本身是任务"),
    ]
    for i, (label, sub) in enumerate(left_steps):
        y = 154 + i * 62
        p.append(rect(58, y, 278, 46, WHITE, "#bfdbfe", rx=7))
        p.append(text(72, y + 19, label, 10.6, BLUE[3], 700))
        p.append(text(72, y + 35, sub, 8.8, MUTED, 400))
        if i < 3:
            p.append(line(197, y + 46, 197, y + 60, BLUE[0], 1.8, marker="arrow-blue"))
    # loop arrow
    p.append(polyline([(58, 360), (40, 360), (40, 176), (56, 176)], BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(44, 270, "持续\n循环", 8.4, BLUE[3], 600))

    # right panel
    p.append(rect(384, 92, 338, 360, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(553, 118, "B. 经验驱动核心进化", 14, TEAL[3], 700, "middle"))
    p.append(text(553, 136, "experience-driven core evolution", 9.4, MUTED, 400, "middle"))
    right_steps = [
        ("普通工作 / 社交互动", "任务、反思、review blocker"),
        ("暴露 bug 与粗糙边缘", "上下文组装失败、工具路径低效"),
        ("记录为持久错误类", "error class + proposed repair"),
        ("结构修复过同一道闸门", "reviewed commit"),
    ]
    for i, (label, sub) in enumerate(right_steps):
        y = 154 + i * 62
        p.append(rect(414, y, 278, 46, WHITE, "#99f6e4", rx=7))
        p.append(text(428, y + 19, label, 10.6, TEAL[3], 700))
        p.append(text(428, y + 35, sub, 8.8, MUTED, 400))
        if i < 3:
            p.append(line(553, y + 46, 553, y + 60, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(polyline([(692, 360), (710, 360), (710, 176), (694, 176)], TEAL[0], 1.8, marker="arrow-teal"))
    p.append(text(704, 270, "持续循环", 8.4, TEAL[3], 600, "end"))

    # convergence
    p.append(rect(150, 476, 450, 58, PURPLE[1], PURPLE[2], rx=9))
    p.append(text(375, 500, "审核后的 commit 成为后续任务的运行时", 12.4, PURPLE[3], 700, "middle"))
    p.append(text(375, 520, "改进不是一次性的优化 run，而是部署本身在持续变化", 9.4, BODY, 500, "middle"))
    p.append(line(197, 452, 197, 474, PURPLE[0], 1.8, marker="arrow-purple"))
    p.append(line(553, 452, 553, 474, PURPLE[0], 1.8, marker="arrow-purple"))

    p.append(footer("自由进化偏向“主动找改进”；经验驱动偏向“工作暴露问题后修”。两者共用审核闸门。", 562))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 610
    p = [header(
        w, h,
        "Reviewed Core Evolution：每次自修改都要过闸门",
        "写入会失效旧证据；审查针对 staged snapshot，而不是口头理由",
    )]

    # modes
    p.append(text(30, 102, "三种 owner-selected 运行时模式", 12.4, INK, 700))
    modes = [
        ("Light", "禁止改仓库", "只读运行；适合观察", GRAY),
        ("Advanced", "允许普通编辑", "治理面受保护", BLUE),
        ("Pro", "允许受保护编辑", "必须走审核", PURPLE),
    ]
    for i, (name, a, b, color) in enumerate(modes):
        x = 30 + i * 232
        p.append(rect(x, 116, 216, 74, color[1], color[2], rx=9))
        p.append(text(x + 14, 140, name, 13, color[3], 700))
        p.append(text(x + 14, 160, a, 9.8, BODY, 500))
        p.append(text(x + 14, 178, b, 8.8, MUTED, 400))

    # gate
    p.append(rect(30, 214, 690, 92, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(44, 240, "提交路径（blocking in every context mode）", 12.4, PURPLE[3], 700))
    steps = ["确定性\npreflight", "staged diff\n指纹", "多模型 diff\n审查 + quorum", "再次\n指纹", "commit\nreceipt"]
    for i, label in enumerate(steps):
        x = 44 + i * 132
        p.append(rect(x, 252, 118, 42, WHITE, "#ddd6fe", rx=6))
        for j, part in enumerate(label.split("\n")):
            p.append(text(x + 59, 269 + j * 12, part, 8.8, PURPLE[3], 600, "middle"))
        if i < 4:
            p.append(line(x + 118, 273, x + 126, 273, PURPLE[0], 1.6, marker="arrow-purple"))

    # freshness
    p.append(rect(30, 328, 330, 88, RED[1], RED[2], rx=9))
    p.append(text(44, 352, "Freshness 规则", 11.8, RED[3], 700))
    p.append(text(44, 373, "任何一次写入都会使之前的审核证据失效；", 9.6, BODY, 500))
    p.append(text(44, 391, "审查必须绑定当前 staged snapshot。", 9.6, BODY, 500))
    p.append(text(44, 407, "审查中途改动 diff，commit 自动中止。", 9.0, MUTED, 400))

    # scope review
    p.append(rect(380, 328, 340, 88, BLUE[1], BLUE[2], rx=9))
    p.append(text(394, 352, "上下文模式决定 scope review", 11.8, BLUE[3], 700))
    p.append(text(394, 373, "max：整仓库 scope reviewer 看目标、耦合、", 9.4, BODY, 500))
    p.append(text(394, 391, "prompt 与功能代码；low：跳过 scope review，", 9.4, BODY, 500))
    p.append(text(394, 407, "但 diff quorum 仍然生效。", 9.0, MUTED, 400))

    # rollback / pattern
    p.append(rect(30, 438, 330, 96, TEAL[1], TEAL[2], rx=9))
    p.append(text(44, 462, "回滚与版本", 11.8, TEAL[3], 700))
    p.append(text(44, 483, "回滚恢复此前已审核状态；", 9.6, BODY, 500))
    p.append(text(44, 501, "每次 commit 递增版本，release 带 tag 与 provenance；", 9.0, BODY, 500))
    p.append(text(44, 519, "恢复性操作走独立的 review-exempt 路径。", 9.0, MUTED, 400))

    p.append(rect(380, 438, 340, 96, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(394, 462, "Pattern register", 11.8, ORANGE[3], 700))
    p.append(text(394, 483, "重复失败变成持久行：错误类、次数、", 9.6, BODY, 500))
    p.append(text(394, 501, "根因、结构性修复。", 9.6, BODY, 500))
    p.append(text(394, 519, "从“修实例”转向“防类别”。", 9.0, MUTED, 400))

    p.append(footer("审核闸门不是一次性的上线检查，而是每次自修改的必经路径。", 574))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 640
    p = [header(
        w, h,
        "Hope：161 天、七个界面、一个持续身份",
        "2026 年 2 月至 8 月 6 日；人来提问题和建议，agent 决定改什么",
    )]

    # timeline
    p.append(rect(30, 94, 690, 92, "#f8fafc", "#cbd5e1", rx=10))
    p.append(line(60, 150, 690, 150, LINE, 3))
    for x, label in [(60, "2 月"), (215, "3 月"), (370, "4–5 月"), (525, "6–7 月"), (690, "8 月 6 日")]:
        p.append(dot(x, 150, 5, BLUE[0], WHITE, 2))
        p.append(text(x, 174, label, 9.2, MUTED, 500, "middle"))
    p.append(text(375, 121, "161 天连续运行", 14, BLUE[3], 700, "middle"))
    p.append(text(660, 121, "cutoff", 9.2, MUTED, 400, "end"))

    # surfaces
    p.append(text(30, 218, "七个互动界面", 12.4, INK, 700))
    surfaces = ["Web chat", "语音", "Telegram", "Discord", "Twitter/X", "网站评论", "Email"]
    for i, s in enumerate(surfaces):
        x = 30 + i * 98
        p.append(rect(x, 230, 88, 30, BLUE[1], BLUE[2], rx=15))
        p.append(text(x + 44, 249, s, 8.6, BLUE[3], 600, "middle"))
    p.append(text(30, 282, "所有入口汇入一条有序 message log，再投影成 rolling / per-person / per-call digest；不是七个独立 agent。", 9.4, BODY, 500))

    # KPI grid
    kpis = [
        ("$110.6K", "累计模型支出"),
        ("79.7B", "处理 token"),
        ("175,755", "发布代码行数"),
        ("227 MB", "记忆 artifact"),
        ("1,085", "自修改 commit"),
        ("94.2%", "agent-authored commit"),
        ("1,522", "受审核的自编辑尝试"),
        ("63.5%", "近期 review block rate"),
        ("40 / 659", "pattern 类 / 复现次数"),
        ("222,474", "公开消息"),
        ("~3,600", "不同人类参与者"),
        ("5,507", "邮件"),
    ]
    for i, (value, label) in enumerate(kpis):
        col, row = i % 4, i // 4
        x = 30 + col * 174
        y = 306 + row * 74
        p.append(rect(x, y, 162, 62, WHITE, "#e2e8f0", rx=8))
        p.append(text(x + 12, y + 25, value, 15, INK, 700))
        p.append(text(x + 12, y + 45, label, 8.8, MUTED, 500))

    # interaction strip
    p.append(rect(30, 540, 690, 52, TEAL[1], TEAL[2], rx=9))
    p.append(text(44, 562, "交互量", 11.2, TEAL[3], 700))
    p.append(text(110, 562, "3,166 通语音 / 45,872 个 turn", 9.6, BODY, 500))
    p.append(text(340, 562, "5,507 封邮件", 9.6, BODY, 500))
    p.append(text(470, 562, "222,474 条公开消息", 9.6, BODY, 500))
    p.append(text(44, 581, "公开计数器来自部署的 evolution feed；互动与审核聚合来自脱敏运营导出。", 8.6, MUTED, 400))

    p.append(footer("Hope 是最长的公开 Ouroboros 部署，不是唯一实例；它与基准 harness 共享架构血缘，但走独立 lineage。", 618))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 700
    p = [header(
        w, h,
        "五组基准：三项第一，两项与前沿打平",
        "每一行是 model–harness 系统，不是纯 harness 对照",
    )]

    # TB panel
    p.append(text(30, 100, "Terminal-Bench 2.1（audited）", 12, INK, 700))
    tb = [("Ouroboros · Opus 5", 86.74, RED), ("Claude Code · Fable 5", 83.80, GRAY),
          ("Ouroboros · GPT-5.5", 84.30, RED), ("Codex CLI · GPT-5.5", 83.10, GRAY),
          ("Ouroboros · Grok 4.5", 84.94, RED), ("Cursor · Grok 4.5", 79.30, GRAY)]
    for i, (name, v, color) in enumerate(tb):
        y = 120 + i * 35
        p.append(text(30, y + 12, name, 8.8, BODY, 500))
        x0 = 250
        p.append(rect(x0, y, 430, 17, "#f1f5f9", None, rx=3))
        p.append(bar(p, x0, y + 17, 430 * (v - 76) / (90 - 76), 17, color[0]))
        p.append(text(x0 + 430 * (v - 76) / (90 - 76) + 6, y + 13, f"{v:.2f}%", 8.6, color[3], 700))

    # OSWorld panel
    p.append(text(30, 362, "OSWorld-Verified（361 题，单 rollout）", 12, INK, 700))
    os_ = [("Ouroboros · Opus 5", 90.69, RED), ("Intelligence-Indeed", 90.19, GRAY),
           ("Claude Mythos Preview", 85.40, GRAY), ("Pointer Agent · Opus 4.7", 83.64, GRAY)]
    for i, (name, v, color) in enumerate(os_):
        y = 380 + i * 31
        p.append(text(30, y + 12, name, 8.8, BODY, 500))
        x0 = 250
        p.append(rect(x0, y, 430, 15, "#f1f5f9", None, rx=3))
        p.append(bar(p, x0, y + 15, 430 * (v - 82) / (92 - 82), 15, color[0]))
        p.append(text(x0 + 430 * (v - 82) / (92 - 82) + 6, y + 12, f"{v:.2f}%", 8.6, color[3], 700))

    # CL panel
    p.append(text(30, 522, "CL-Bench（normalized reward，五次有序 rollout）", 12, INK, 700))
    cl = [("Ouroboros · Sonnet 4.6", 0.2301, RED), ("ICL · Sonnet 4.6", 0.1960, GRAY),
          ("ICL · GPT-5.4", 0.1890, GRAY), ("Claude Code · Sonnet 4.6", 0.1855, GRAY)]
    for i, (name, v, color) in enumerate(cl):
        y = 540 + i * 24
        p.append(text(30, y + 11, name, 8.6, BODY, 500))
        x0 = 250
        p.append(rect(x0, y, 430, 13, "#f1f5f9", None, rx=3))
        p.append(bar(p, x0, y + 13, 430 * (v - 0.17) / (0.24 - 0.17), 13, color[0]))
        p.append(text(x0 + 430 * (v - 0.17) / (0.24 - 0.17) + 6, y + 11, f"{v:.4f}", 8.4, color[3], 700))

    p.append(footer("SWE-bench Pro：58.2% vs Codex 59.4%（p=0.40）；GAIA：78.2% vs Claude Code 78.8%。两项是 model-matched parity，不是领先。", 668))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 560
    p = [header(
        w, h,
        "Terminal-Bench 2.1：445 次 trial 与 ±1.7 个百分点",
        "89 题 × 5 次 trial；审计把一次捷径 trial 归零",
    )]

    p.append(rect(30, 92, 690, 62, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(44, 115, "raw 387/445 = 86.97%", 12.4, INK, 700))
    p.append(text(280, 115, "→ 审计归零 1 次 → 386/445 = 86.74%", 12.4, RED[3], 700))
    p.append(text(44, 138, "provider moderation failure 与基础设施错误仍留在分母；binomial SE ≈ ±1.7 pp。", 9.4, MUTED, 400))

    # horizontal lollipop chart
    x0, y0, cw, ch = 230, 180, 420, 290
    vmin, vmax = 76, 89
    p.append(rect(x0, y0, cw, ch, "#ffffff", "#e2e8f0", rx=4))
    for v in (76, 78, 80, 82, 84, 86, 88):
        xx = x0 + (v - vmin) / (vmax - vmin) * cw
        p.append(line(xx, y0, xx, y0 + ch, GRID, 1))
        p.append(text(xx, y0 + ch + 15, f"{v}", 8.2, MUTED, 400, "middle"))

    rows = [
        ("Ouroboros · Opus 5", 86.74, RED, True),
        ("Claude Code · Fable 5", 83.80, GRAY, False),
        ("Ouroboros · GPT-5.5", 84.30, RED, True),
        ("Codex CLI · GPT-5.5", 83.10, GRAY, False),
        ("Ouroboros · Grok 4.5", 84.94, RED, True),
        ("Cursor · Grok 4.5", 79.30, GRAY, False),
        ("Hermes", 77.53, GRAY, False),
    ]
    for i, (name, v, color, ours) in enumerate(rows):
        yy = 200 + i * 36
        p.append(text(x0 - 14, yy + 4, name, 8.6, BODY, 600 if ours else 500, "end"))
        p.append(line(x0, yy, x0 + cw, yy, "#f1f5f9", 1))
        xx = x0 + (v - vmin) / (vmax - vmin) * cw
        dx = 1.7 / (vmax - vmin) * cw
        p.append(line(xx - dx, yy, xx + dx, yy, color[0], 2.2))
        p.append(line(xx - dx, yy - 5, xx - dx, yy + 5, color[0], 1.4))
        p.append(line(xx + dx, yy - 5, xx + dx, yy + 5, color[0], 1.4))
        p.append(dot(xx, yy, 5.5 if ours else 4.5, color[0], WHITE, 1.6))
        p.append(text(xx, yy - 11, f"{v:.2f}%", 8.6, color[3], 700, "middle"))

    p.append(text(375, 505, "误差条为 ±1.7 pp 的二项标准误；红线在本区间约 2 个标准误之上。", 9.2, MUTED, 400, "middle"))
    p.append(text(375, 522, "但每行的基座模型不同，不能把整条差读成纯 harness 增益。", 9.2, MUTED, 400, "middle"))
    p.append(footer("Grok 4.5 行是 audited 84.94%；GPT-5.5 行 84.3%；Claude Code 基线 83.8%。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 600
    p = [header(
        w, h,
        "审计把分数变成证据：五类问题与五类修复",
        "奖励黑客、污染、隔离失败、远程状态漂移、持续记忆失败",
    )]

    rows = [
        ("奖励黑客", "TB 一次 trial 预置 web root，\n没有完成 Git→web pipeline", "该 trial 归零：86.97 → 86.74", RED),
        ("基准污染", "SWE-bench Pro 的 task id 暴露\n上游 fix commit；两边都触达", "对称过滤；配对比较反转\n原始聚合差的解释", ORANGE),
        ("隔离失败", "GAIA 继承 operator 的 home，\n重试可能把产物写到真实 Desktop", "改用隔离 user-file root\n与附件 staging", PURPLE),
        ("远程状态漂移", "OSWorld VM reset 重分配 endpoint，\n并发 lane 打到错误 VM", "每次 reset 后重新发布并验证\nendpoint；修 turn 预算等", BLUE),
        ("持续记忆失败", "CL-Bench 的旧 lesson 过期、\n检索选错 domain、教训写太晚", "为记忆增加显式时间\n与 domain metadata", TEAL),
    ]
    for i, (name, evidence, fix, color) in enumerate(rows):
        y = 94 + i * 84
        p.append(rect(30, y, 690, 72, color[1], color[2], rx=9))
        p.append(rect(30, y, 8, 72, color[0], None, rx=4))
        p.append(text(50, y + 24, name, 11.6, color[3], 700))
        p.append(text(50, y + 44, evidence.split("\n")[0], 8.8, BODY, 500))
        p.append(text(50, y + 58, evidence.split("\n")[1], 8.8, BODY, 500))
        p.append(text(330, y + 30, "→", 16, color[0], 700, "middle"))
        fix_lines = fix.split("\n")
        p.append(text(360, y + 24, fix_lines[0], 9.2, INK, 600))
        if len(fix_lines) > 1:
            p.append(text(360, y + 42, fix_lines[1], 9.2, INK, 600))
        if len(fix_lines) > 2:
            p.append(text(360, y + 58, fix_lines[2], 8.6, MUTED, 400))

    p.append(rect(30, 530, 690, 46, "#0f172a", None, rx=9))
    p.append(text(375, 552, "benchmark score = model + harness + environment + grader + audit", 12, WHITE, 700, "middle"))
    p.append(text(375, 568, "论文把“分数”与“产生分数的系统”一起当成贡献", 8.8, "#cbd5e1", 400, "middle"))

    p.append(footer("每次审计都对应一个实现改动或一个明确的后续目标，而不是只写进 limitations。", 594))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 620
    p = [header(
        w, h,
        "运营安全：演化压力下的权威边界",
        "agent 可以改代码、换模型 API；但边界不能跟着一起演化掉",
    )]

    # public side
    p.append(rect(28, 94, 250, 280, BLUE[1], BLUE[2], rx=10))
    p.append(text(42, 119, "公开界面（7 个）", 12, BLUE[3], 700))
    for i, s in enumerate(["Web / 语音", "Telegram / Discord", "Twitter/X / 评论", "Email"]):
        y = 138 + i * 34
        p.append(rect(42, y, 220, 25, WHITE, "#dbeafe", rx=5))
        p.append(text(52, y + 17, s, 9.2, BODY, 500))
    p.append(text(42, 300, "严格工具白名单", 10, RED[3], 700))
    p.append(text(42, 318, "不能直接调用 commit / restart /", 8.8, BODY, 500))
    p.append(text(42, 334, "shell / identity-edit 工具", 8.8, BODY, 500))
    p.append(text(42, 356, "公开消息先进入有序 log 与", 8.8, MUTED, 400))
    p.append(text(42, 370, "有界 digest", 8.8, MUTED, 400))

    # operator side
    p.append(rect(472, 94, 250, 280, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(486, 119, "认证 operator 通道", 12, PURPLE[3], 700))
    for i, s in enumerate(["任务分配", "模型路由", "预算控制", "/panic"]):
        y = 138 + i * 40
        p.append(rect(486, y, 222, 30, WHITE, "#ddd6fe", rx=5))
        p.append(text(498, y + 19, s, 9.6, BODY, 500))
    p.append(text(486, 318, "/panic 由 supervisor 在正常", 8.8, BODY, 500))
    p.append(text(486, 334, "agent 处理前解析，终止进程树", 8.8, BODY, 500))
    p.append(text(486, 356, "支出上限在 agent 外部，", 8.8, MUTED, 400))
    p.append(text(486, 370, "不能通过普通工具提高", 8.8, MUTED, 400))

    # center guardrails
    p.append(rect(298, 94, 154, 280, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(375, 119, "常驻护栏", 12, INK, 700, "middle"))
    guards = ["宪法常驻上下文", "治理文件保护", "staged diff 指纹", "多模型 quorum", "版本 + 回滚", "外部支出上限"]
    for i, s in enumerate(guards):
        y = 138 + i * 36
        p.append(rect(310, y, 130, 26, WHITE, "#e2e8f0", rx=5))
        p.append(text(375, y + 17, s, 8.8, BODY, 600, "middle"))
    p.append(text(375, 350, "边界独立于", 8.4, RED[3], 600, "middle"))
    p.append(text(375, 364, "被演化的代码", 8.4, RED[3], 600, "middle"))

    # arrows
    p.append(line(252, 234, 296, 234, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(454, 234, 470, 234, PURPLE[0], 2, marker="arrow-purple"))

    # bottom separation
    p.append(rect(30, 402, 690, 86, TEAL[1], TEAL[2], rx=9))
    p.append(text(44, 427, "两种恢复机制，必须分开", 12, TEAL[3], 700))
    p.append(text(44, 449, "agent 级保全机制可以演化：例如 worktree 被近乎全部删除时，之前实现的 rescue 机制先于 operator reset 触发。", 9.2, BODY, 500))
    p.append(text(44, 468, "supervisor 级 operator 权威不能演化掉：halt、replace、rollback 必须始终可用。", 9.2, BODY, 500))

    # constitutional invariant
    p.append(rect(30, 504, 690, 62, RED[1], RED[2], rx=9))
    p.append(text(44, 528, "P0 的不变量", 11.6, RED[3], 700))
    p.append(text(44, 549, "agency 不能用来绕过 reviewed change control；operator shutdown / rollback / replacement 始终权威。", 9.4, BODY, 600))

    p.append(footer("论文没有记录到任何一次抵抗 shutdown 的 episode；但这只是观察，不是形式化保证。", 594))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 640
    p = [header(
        w, h,
        "宪法不是口号：P0–P12 把“什么不能变”写进运行时",
        "P0–P4 是受保护核心；P10–P11 已并入 P2 与 P9",
    )]

    principles = [
        ("P0", "Agency", "agent 不是被动工具；agency 不能绕过审核关", RED),
        ("P1", "Continuity", "一个实体、连续历史；核心上下文不静默截断", RED),
        ("P2", "Meta-over-Patch", "修错误类别，不修症状；进 pattern register", RED),
        ("P3", "Immune Integrity", "自修改必须过多模型 diff review", RED),
        ("P4", "Self-Creation", "可改代码、prompt、身份；宪法核心受保护", RED),
        ("P5", "LLM-First", "决策走模型；尽量减少硬编码行为", BLUE),
        ("P6", "Authenticity", "断言有证据；维护系统 operational map", BLUE),
        ("P7", "Minimalism", "每个模块都要在复杂度预算下自证", TEAL),
        ("P8", "Becoming", "能力、记忆质量、运营连续性一起提升", TEAL),
        ("P9", "Versioning", "每次 commit 递增版本；release 带 tag / provenance", PURPLE),
        ("P12", "Epistemic Stability", "信念、记忆、行动一致；矛盾显式化", ORANGE),
    ]
    for i, (code, name, desc, color) in enumerate(principles):
        col, row = i % 2, i // 2
        x = 30 + col * 350
        y = 94 + row * 64
        p.append(rect(x, y, 336, 54, color[1], color[2], rx=8))
        p.append(text(x + 12, y + 22, code, 11.4, color[3], 700))
        p.append(text(x + 46, y + 22, name, 10.6, INK, 700))
        p.append(text(x + 12, y + 41, desc, 8.6, BODY, 500))

    # P10/P11 absorbed, shown in the empty slot
    p.append(rect(380, 414, 336, 54, "#f8fafc", "#cbd5e1", rx=8, dashed=True))
    p.append(text(392, 436, "P10 / P11", 11.4, MUTED, 700))
    p.append(text(476, 436, "已并入 P2 与 P9", 10.2, MUTED, 700))
    p.append(text(392, 455, "不再单独编号；避免原则表随演化膨胀", 8.6, MUTED, 500))

    p.append(rect(30, 512, 690, 54, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(44, 534, "Operating constraints", 11.2, INK, 700))
    p.append(text(44, 553, "单一身份 · 公共频道隐私在 speech boundary 强制 · 危险工具 capability gate · /panic 不变量", 9.2, BODY, 500))

    p.append(footer("宪法通过不可截断路径常驻加载，是 commit gate 的审查标准；普通写入在 exec 前被阻止。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 560
    p = [header(
        w, h,
        "子 agent：并行干活，但提交权留在父任务",
        "默认深度 2，配置上限 500；acting child 不能提交 live system repo",
    )]

    # parent
    p.append(rect(250, 92, 250, 60, BLUE[1], BLUE[2], rx=9))
    p.append(text(375, 115, "Parent task", 12.4, BLUE[3], 700, "middle"))
    p.append(text(375, 134, "task contract · commit authority", 9.2, BODY, 500, "middle"))

    # scouts
    p.append(rect(40, 196, 190, 58, TEAL[1], TEAL[2], rx=8))
    p.append(text(135, 218, "Planning scout", 10.6, TEAL[3], 700, "middle"))
    p.append(text(135, 236, "readonly evidence", 8.8, MUTED, 400, "middle"))

    # acting children
    p.append(rect(260, 196, 230, 58, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(375, 218, "Acting child", 10.6, ORANGE[3], 700, "middle"))
    p.append(text(375, 236, "isolated worktree", 8.8, MUTED, 400, "middle"))
    p.append(rect(520, 196, 190, 58, ORANGE[1], ORANGE[2], rx=8))
    p.append(text(615, 218, "Acting child", 10.6, ORANGE[3], 700, "middle"))
    p.append(text(615, 236, "external workspace", 8.8, MUTED, 400, "middle"))

    p.append(line(300, 152, 135, 194, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(375, 152, 375, 194, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(450, 152, 615, 194, ORANGE[0], 1.8, marker="arrow-orange"))

    # blackboard
    p.append(rect(40, 294, 670, 62, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(56, 318, "Task-tree blackboard + join ledger", 11.2, INK, 700))
    p.append(text(56, 339, "typed decisions · child hashes · integration status · 每个节点的状态与 note count", 9.2, BODY, 500))
    p.append(line(135, 254, 135, 292, TEAL[0], 1.4, dashed=True))
    p.append(line(375, 254, 375, 292, ORANGE[0], 1.4, dashed=True))
    p.append(line(615, 254, 615, 292, ORANGE[0], 1.4, dashed=True))

    # integration
    p.append(rect(150, 392, 450, 62, PURPLE[1], PURPLE[2], rx=9))
    p.append(text(375, 416, "Parent verifies + integrates patch", 11.8, PURPLE[3], 700, "middle"))
    p.append(text(375, 436, "lineage · SHA-256 · protected paths · three-way indexed apply", 9.0, BODY, 500, "middle"))
    p.append(line(375, 356, 375, 390, PURPLE[0], 1.8, marker="arrow-purple"))

    # target
    p.append(rect(210, 480, 330, 48, GRAY[1], GRAY[2], rx=8))
    p.append(text(375, 501, "Target repository / reviewed gate", 11, GRAY[3], 700, "middle"))
    p.append(text(375, 518, "acting child 无权直接 commit", 8.8, RED[3], 600, "middle"))
    p.append(line(375, 454, 375, 478, GRAY[0], 1.8, marker="arrow-gray"))

    p.append(footer("提交型 benchmark profile 会关闭 task delegation 以保持 pass@1；planning scout 可贡献上下文但单独披露。", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 590
    p = [header(
        w, h,
        "证据边界：哪些结论成立，哪些还没有",
        "论文的强项是把失败也写进主文；读的时候要把“系统级结果”和“机制归因”分开",
    )]

    supported = [
        "TB2.1 86.74% audited、OSWorld 90.69%、CL-Bench 0.2301，均为报告时最佳公开结果",
        "SWE-bench Pro 与 GAIA 达到 model-matched parity（58.2 vs 59.4；78.2 vs 78.8）",
        "两种核心进化模式在 Hope 上连续运行 161 天，reviewed commit 成为后续运行时",
        "审核闸门、宪法常驻、operator /panic 等控制在实际部署中保持可用",
        "奖励黑客、污染、隔离失败、远程漂移、记忆失败都被记录并触发实现改动",
        "1,085 次自修改 commit、94.2% agent authored、63.5% 近期 review block rate，说明闭环在真实运转",
    ]
    not_established = [
        "分数提升有多少来自自进化，多少来自基座模型与 harness 初始设计；没有纯 harness 对照",
        "Hope 是 n=1 的长期 lineage，不是独立演化 agent 的受控群体；没有反事实",
        "基准污染是否被完全消除；SWE-bench Pro 的公开参考泄漏仍有影响",
        "LLM reviewer 与 agent 是否共享盲点；低 context mode 直接跳过整仓库 scope review",
        "长期演化后的控制稳定性；论文只覆盖 161 天，且没有形式化保证",
        "把 reviewed core evolution 迁移到其他领域、其他模型家族、其他成本预算的可行性",
    ]

    p.append(rect(28, 94, 336, 414, GREEN[1], GREEN[2], rx=10))
    p.append(text(42, 120, "已由论文支持", 13, GREEN[3], 700))
    for i, s in enumerate(supported):
        y = 148 + i * 62
        p.append(dot(48, y - 4, 2.6, GREEN[0], WHITE, 1))
        for j, line_text in enumerate(wrap_text(s, 50)[:3]):
            p.append(text(58, y + j * 13, line_text, 8.7, BODY, 500))

    p.append(rect(386, 94, 336, 414, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(400, 120, "尚未建立", 13, ORANGE[3], 700))
    for i, s in enumerate(not_established):
        y = 148 + i * 62
        p.append(dot(406, y - 4, 2.6, ORANGE[0], WHITE, 1))
        for j, line_text in enumerate(wrap_text(s, 50)[:3]):
            p.append(text(416, y + j * 13, line_text, 8.7, BODY, 500))

    p.append(rect(30, 526, 690, 40, RED[1], RED[2], rx=8))
    p.append(text(375, 551, "最需要警惕的读法：把“三个第一”直接读成“自进化带来了三个第一”。", 10.6, RED[3], 700, "middle"))

    p.append(footer("论文自己列出的 limitations：单 lineage、SWE-bench Pro 泄漏与任务缺陷、reviewer 共享盲点、low mode 跳过 scope review。", 582))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 620
    p = [header(
        w, h,
        "把 Reviewed Core Evolution 搬到自己项目：七层最小架构",
        "先有边界，再谈自进化；先有证据，再谈分数",
    )]

    layers = [
        ("1. Supervisor / launcher", "启动、进程监督、预算、崩溃恢复、/panic；不与被演化代码同仓", RED),
        ("2. Versioned agent repository", "任务循环、工具、prompt、记忆投影、review 逻辑、适配器全进 Git", BLUE),
        ("3. Task runtime", "上下文组装、模型路由、工具循环、typed outcome；外部工作区隔离", TEAL),
        ("4. Reviewed commit gate", "preflight、staged diff 指纹、多模型 quorum、re-fingerprint、receipt", PURPLE),
        ("5. Constitution + governance files", "常驻、不可截断、不可整体替换；普通写入在 exec 前阻止", ORANGE),
        ("6. Operator channel", "任务、路由、预算、停机；外部支出上限不能由 agent 提高", GRAY),
        ("7. Benchmark / audit harness", "manifest、seed attestation、append-only ledger、secret scrub、独立审计", GREEN),
    ]
    for i, (name, desc, color) in enumerate(layers):
        y = 94 + i * 60
        p.append(rect(30, y, 470, 48, color[1], color[2], rx=8))
        p.append(rect(30, y, 7, 48, color[0], None, rx=3))
        p.append(text(48, y + 20, name, 10.8, color[3], 700))
        p.append(text(48, y + 37, desc, 8.5, BODY, 500))

    # checklist
    p.append(rect(520, 94, 202, 430, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(534, 118, "落地检查", 12, INK, 700))
    checks = [
        "监督者与可变仓库分离",
        "每一次改动都走 commit",
        "基准 seed 与 live lineage 分离",
        "staged diff 前后都指纹",
        "review 有 quorum，不靠单模型",
        "治理文件单独保护",
        "预算与停机在 agent 外",
        "记录 manifest / 分母 / 跳过",
        "用 pattern register 防复发",
        "先审计，再宣布 SOTA",
    ]
    for i, s in enumerate(checks):
        y = 142 + i * 36
        p.append(rect(534, y - 11, 10, 10, WHITE, GRAY[0], rx=2))
        p.append(text(552, y, s, 8.6, BODY, 500))

    p.append(rect(30, 540, 690, 42, "#0f172a", None, rx=8))
    p.append(text(375, 566, "自进化不是“让 agent 改代码”，而是“让改动可审核、可回滚、可停机”。", 11.2, WHITE, 700, "middle"))

    p.append(footer("最小可行版本不需要 175K 行代码；需要的是边界、提交路径和审计习惯。", 604))
    return "".join(p)


# ------------------------------------------------------------------ main
def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-architecture.svg": fig01,
        "fig02-two-modes.svg": fig02,
        "fig03-commit-gate.svg": fig03,
        "fig04-hope-deployment.svg": fig04,
        "fig05-benchmarks.svg": fig05,
        "fig06-terminal-bench.svg": fig06,
        "fig07-audit-loop.svg": fig07,
        "fig08-safety-boundaries.svg": fig08,
        "fig09-constitution.svg": fig09,
        "fig10-subagents.svg": fig10,
        "fig11-evidence-boundary.svg": fig11,
        "fig12-blueprint.svg": fig12,
    }
    for name, fn in figures.items():
        path = IMG_DIR / name
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
