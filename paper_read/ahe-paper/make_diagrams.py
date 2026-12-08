#!/usr/bin/env python3
"""Generate the twelve diagrams for the AHE article.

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
    w, h = 750, 580
    p = [header(
        w, h,
        "AHE：三层可观察性驱动的 harness 自进化",
        "组件、经验、决策都变成另一个 agent 可读的结构化产物",
    )]

    # three columns
    p.append(rect(28, 96, 220, 330, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(138, 122, "I. 组件可观察性", 14, BLUE[3], 700, "middle"))
    p.append(text(138, 141, "NexAU Harness", 9.6, MUTED, 500, "middle"))
    files = [
        ("systemprompt.md", "全局规则"),
        ("tool_descriptions/", "调用说明"),
        ("tools/", "工具实现"),
        ("middleware/", "执行钩子"),
        ("skills/", "按需工作流"),
        ("sub_agents/", "隔离子 agent"),
        ("LongTermMEMORY.md", "跨会话经验"),
    ]
    for i, (name, role) in enumerate(files):
        y = 162 + i * 33
        p.append(rect(42, y, 192, 26, WHITE, "#dbeafe", rx=5))
        p.append(text(52, y + 17, name, 8.8, BLUE[3], 700))
        p.append(text(228, y + 17, role, 7.6, MUTED, 500, "end"))
    p.append(text(138, 410, "七类组件 = 七个文件级动作", 8.8, BLUE[3], 700, "middle"))

    p.append(rect(262, 96, 226, 330, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(375, 122, "II. 经验可观察性", 14, TEAL[3], 700, "middle"))
    p.append(text(375, 141, "Agent Debugger", 9.6, MUTED, 500, "middle"))
    steps = [
        ("原始轨迹", "约 10M tokens", TEAL[1], TEAL[2]),
        ("Agent Debugger", "每条消息一个文件", WHITE, "#99f6e4"),
        ("分层证据", "overview → detail → trace", WHITE, "#99f6e4"),
        ("可消费证据", "约 10K tokens", TEAL[1], TEAL[2]),
    ]
    for i, (a, b, fill, stroke) in enumerate(steps):
        y = 162 + i * 62
        p.append(rect(276, y, 198, 48, fill, stroke, rx=7))
        p.append(text(375, y + 20, a, 9.6, TEAL[3], 700, "middle"))
        p.append(text(375, y + 36, b, 8.2, BODY, 500, "middle"))
        if i < 3:
            p.append(line(375, y + 48, 375, y + 60, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(text(375, 410, "不是摘要，是可下钻的语料", 8.8, TEAL[3], 700, "middle"))

    p.append(rect(500, 96, 222, 330, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(611, 122, "III. 决策可观察性", 14, ORANGE[3], 700, "middle"))
    p.append(text(611, 141, "Evolve Agent", 9.6, MUTED, 500, "middle"))
    blocks = [
        ("change_manifest.json", "每次编辑一条"),
        ("predicted_fixes", "预计修好哪些任务"),
        ("risk_tasks", "可能弄坏哪些任务"),
        ("下一轮任务级 delta", "预测 vs 实际"),
        ("keep / improve / rollback", "文件粒度裁决"),
    ]
    for i, (a, b) in enumerate(blocks):
        y = 160 + i * 49
        p.append(rect(514, y, 194, 37, WHITE, "#fcd34d", rx=6))
        p.append(text(521, y + 15, a, 8.6, ORANGE[3], 700))
        p.append(text(521, y + 30, b, 7.8, BODY, 500))
    p.append(text(611, 410, "不是 rationale，是 prediction", 8.8, ORANGE[3], 700, "middle"))

    # bottom loop
    p.append(rect(28, 448, 694, 62, "#eff6ff", "#bfdbfe", rx=9))
    p.append(text(375, 472, "闭环：rollout → 诊断 → 编辑 → 下一轮验证预测", 12, BLUE[3], 700, "middle"))
    p.append(text(375, 493, "每个编辑都能被下一轮任务级结果证实或推翻；不成立就回滚", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文图 2、§3、算法 1。约 10M / 10K token 为论文图 2 的量级标注。", 560))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 540
    p = [header(
        w, h,
        "为什么 harness 工程还是手工活",
        "三个结构性障碍，指向同一个瓶颈：可观察性",
    )]

    cols = [
        (30, "① 动作空间异构", [
            "七类组件，七套接口",
            "prompt / 工具 / middleware",
            "skill / sub-agent / 记忆",
            "紧耦合框架里改一处",
            "会牵连多处，难以定位",
            "改什么、在哪改、怎么回滚",
        ], BLUE),
        (265, "② 轨迹稀疏嘈杂", [
            "89 题 × k 条 rollout",
            "一轮就是数百万 token",
            "信号散落在错误栈、",
            "工具输出、状态变化里",
            "整体塞进去会淹没信号",
            "真正有用的信号只有几行",
        ], TEAL),
        (500, "③ 编辑难以归因", [
            "一次改动可能修好 A、",
            "弄坏 B，效果延迟显现",
            "只给总分，无法判断",
            "哪个改动起了作用",
            "保留、改进还是回滚",
            "分数变化无法落到具体编辑",
        ], ORANGE),
    ]
    for x, title, body, color in cols:
        card(p, x, 105, 220, 235, title, body, color, 13.5, 9.8, 27)

    p.append(rect(30, 378, 690, 62, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 403, "三个障碍 → 同一个瓶颈", 11.5, INK, 700, "middle"))
    p.append(text(375, 424, "不是进化 agent 不够聪明，而是它看到的世界被压缩、被打散了", 9.8, BODY, 500, "middle"))

    p.append(rect(30, 456, 690, 50, "#eff6ff", "#bfdbfe", rx=9))
    p.append(text(375, 479, "AHE 的答案：让组件、经验、决策三个阶段都变得可观察", 11.2, BLUE[3], 700, "middle"))
    p.append(text(375, 497, "给动作空间一个文件级边界，给诊断一份可下钻语料，给决策一个可证伪出口", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 §1、§3。", 528))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 600
    p = [header(
        w, h,
        "组件可观察性：七类组件，七个文件",
        "松耦合的文件级动作空间，让每个失败模式映射到一个组件类",
    )]

    p.append(rect(30, 98, 400, 420, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(230, 124, "workspace/（唯一可写）", 13.5, BLUE[3], 700, "middle"))
    rows = [
        ("code_agent.yaml", "注册工具 / middleware / skill / sub-agent"),
        ("systemprompt.md", "全局行为规则与工作流"),
        ("tool_descriptions/", "模型调用工具时读到的说明"),
        ("tools/", "工具的真实实现与错误处理"),
        ("middleware/", "插入 agent 循环的执行钩子"),
        ("skills/", "按需加载的可复用工作流"),
        ("sub_agents/", "隔离上下文的子 agent"),
        ("LongTermMEMORY.md", "跨会话保留的陷阱与策略"),
    ]
    for i, (name, role) in enumerate(rows):
        y = 142 + i * 44
        p.append(rect(46, y, 368, 36, WHITE, "#dbeafe", rx=6))
        p.append(text(58, y + 16, name, 9.4, BLUE[3], 700))
        p.append(text(58, y + 30, role, 8.2, MUTED, 500))

    p.append(rect(450, 98, 270, 420, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(585, 124, "边界与回滚", 13.5, ORANGE[3], 700, "middle"))
    bullets = [
        "runs/ 只读",
        "tracer / verifier 只读",
        "LLM 配置只读",
        "seed 提示不可删除",
        "每个逻辑编辑 = 1 个 commit",
        "文件级 diff / rollback",
        "禁止硬编码测试答案",
        "禁止反向工程测试用例",
    ]
    for i, b in enumerate(bullets):
        bullet(p, 470, 160 + i * 38, b, 9.8, ORANGE[3], 0)
    p.append(text(470, 492, "只读边界把「改 harness」与「改评测」分开", 8.4, ORANGE[3], 600))

    p.append(rect(30, 536, 690, 40, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 561, "每个失败模式 → 一个组件类；每次改动 → 可定位、可 diff、可回滚", 10.8, BLUE[3], 700, "middle"))

    p.append(footer("来源：论文 §3.1、附录 B.2 的目录与安全约束。", 592))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 580
    p = [header(
        w, h,
        "经验可观察性：把百万 token 压成可下钻证据",
        "不是一句摘要，而是「总览 → 任务报告 → 原始轨迹」三级入口",
    )]

    stages = [
        (30, 150, "原始 rollout", ["89 题 × k=2", "约 10M tokens", "工具输出 / 错误栈", "每题形成 pass-rate"], TEAL),
        (220, 150, "Agent Debugger", ["每条消息一个文件", "同一 query 分组", "shell / 脚本访问", "报告 + 轨迹都保留"], BLUE),
        (410, 150, "任务报告", ["根因判断", "pass / fail 状态", "detail/{task}.md", "总览由报告聚合"], PURPLE),
        (590, 130, "benchmark 总览", ["每轮入口", "约 10K tokens", "作为分析起点"], ORANGE),
    ]
    for x, ww, title, body, color in stages:
        card(p, x, 120, ww, 150, title, body, color, 11.5, 8.9, 22)

    for x1, x2 in ((180, 218), (370, 408), (560, 588)):
        p.append(line(x1, 210, x2, 210, LINE, 1.8, marker="arrow"))

    p.append(rect(30, 330, 690, 120, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 356, "渐进披露：先读入口，再按需下钻", 12, INK, 700, "middle"))
    ladder = [
        ("① overview.md", "这一轮整体哪些失败、大致哪些模式", BLUE),
        ("② detail/{task}.md", "逐任务根因、失败/通过状态", PURPLE),
        ("③ raw / cleaned trace", "核实报告中的具体断言", TEAL),
    ]
    for i, (a, b, color) in enumerate(ladder):
        x = 48 + i * 225
        p.append(rect(x, 372, 205, 60, WHITE, color[2], rx=7))
        p.append(text(x + 12, 393, a, 9.4, color[3], 700))
        p.append(text(x + 12, 414, b, 8.2, BODY, 500))
        if i < 2:
            p.append(line(x + 205, 402, x + 223, 402, LINE, 1.4, marker="arrow"))

    p.append(rect(30, 468, 690, 46, "#f0fdf4", "#bbf7d0", rx=8))
    p.append(text(375, 490, "报告是入口，原始轨迹是证据；压缩的是入口，不是可核实性", 10.8, GREEN[3], 700, "middle"))
    p.append(text(375, 506, "Agent Debugger 同时保留 raw 与 lightly processed 两套轨迹", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文 §3.2、图 2；Agent Debugger 见参考文献 [16]。", 566))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 610
    p = [header(
        w, h,
        "决策可观察性：每次编辑都是一份可证伪合同",
        "不是「我为什么这么改」，而是「我预计会发生什么」",
    )]

    p.append(rect(30, 98, 330, 430, "#272822", None, rx=10))
    p.append(text(52, 126, "change_manifest.json", 12, "#f8f8f2", 700))
    code_lines = [
        '{',
        '  "iteration": 2,',
        '  "changes": [{',
        '    "id": "chg-1",',
        '    "type": "new",',
        '    "files": ["systemprompt.md"],',
        '    "failure_pattern": "proxy validation",',
        '    "predicted_fixes": ["14 tasks"],',
        '    "risk_tasks": ["3 tasks"],',
        '    "constraint_level": "prompt",',
        '    "why_this_component": "workflow rule"',
        '  }]',
        '}',
    ]
    colors = ["#f8f8f2", "#a6e22e", "#e6db74", "#66d9ef", "#f92672"]
    for i, line_text in enumerate(code_lines):
        p.append(text(52, 154 + i * 25, line_text, 9.2, colors[min(i // 3, 4)], 500))
    p.append(text(52, 500, "每个条目都绑定下一轮任务级 delta", 8.8, "#a6e22e", 600))

    p.append(rect(392, 98, 328, 430, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(556, 126, "下一轮：归因与裁决", 12, ORANGE[3], 700, "middle"))
    rows = [
        ("predicted_fixes ∩ observed", "TP：真的修好了", GREEN),
        ("predicted_fixes − observed", "FP： predicted 但没发生", RED),
        ("observed − predicted_fixes", "FN：修好了但没预测到", ORANGE),
    ]
    for i, (a, b, color) in enumerate(rows):
        y = 150 + i * 62
        p.append(rect(408, y, 296, 50, WHITE, color[2], rx=6))
        p.append(text(420, y + 20, a, 8.4, INK, 700))
        p.append(text(420, y + 37, b, 8.2, color[3], 600))
    verdicts = [
        ("KEEP", "预测成立，保留", GREEN),
        ("IMPROVE", "方向对，补弱点", BLUE),
        ("ROLLBACK", "预测不成立，文件级回滚", RED),
    ]
    for i, (a, b, color) in enumerate(verdicts):
        y = 350 + i * 42
        p.append(rect(408, y, 296, 34, color[1], color[2], rx=6))
        p.append(text(420, y + 22, a, 9.2, color[3], 700))
        p.append(text(500, y + 22, b, 8.2, BODY, 500))
    p.append(text(556, 500, "预测不成立 → 回滚；成立 → 进入下一轮证据", 8.8, ORANGE[3], 600, "middle"))

    p.append(rect(30, 544, 690, 40, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 569, "反思是自我解释；合同是可被外部结果推翻的承诺", 10.8, BLUE[3], 700, "middle"))

    p.append(footer("来源：论文 §3.3、附录 B.2 的 manifest 形状与安全约束。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 590
    p = [header(
        w, h,
        "AHE 外层循环：六个阶段，十轮无人值守",
        "rollout → clean → attribute → distill → edit → commit",
    )]

    boxes = [
        (30, 110, 220, "1  rollout", "每题 k 条轨迹", TEAL),
        (265, 110, 220, "2  clean", "去 base64 / 去重", BLUE),
        (500, 110, 220, "3  attribute", "上一轮 manifest + 回滚", ORANGE),
        (500, 250, 220, "4  distill", "Agent Debugger 分层证据", PURPLE),
        (265, 250, 220, "5  evolve", "编辑 workspace + 新 manifest", GREEN),
        (30, 250, 220, "6  commit", "git 标记本轮", GRAY),
    ]
    for x, y, ww, title, sub, color in boxes:
        arrow_box(p, x, y, ww, 92, title, sub, color, 12, 8.8)

    p.append(line(250, 156, 263, 156, LINE, 1.8, marker="arrow"))
    p.append(line(485, 156, 498, 156, LINE, 1.8, marker="arrow"))
    p.append(line(610, 202, 610, 248, LINE, 1.8, marker="arrow"))
    p.append(line(500, 296, 487, 296, LINE, 1.8, marker="arrow"))
    p.append(line(265, 296, 252, 296, LINE, 1.8, marker="arrow"))
    p.append(polyline([(30, 296), (20, 296), (20, 156), (28, 156)], GREEN[0], 1.6, marker="arrow-green"))

    p.append(rect(30, 390, 690, 58, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 414, "if pass@1(H_t) > pass@1(H_best): H_best ← H_t", 11, INK, 700, "middle"))
    p.append(text(375, 435, "当前 harness 可以回退，best-so-far 不回退", 9.2, MUTED, 500, "middle"))

    p.append(rect(30, 470, 690, 58, "#eff6ff", "#bfdbfe", rx=9))
    p.append(text(375, 494, "k=2，89 题，十轮约 32 小时", 11.2, BLUE[3], 700, "middle"))
    p.append(text(375, 515, "Code Agent / Agent Debugger / Evolve Agent 共用 GPT-5.4 high", 9.2, BODY, 500, "middle"))

    p.append(footer("来源：论文算法 1、§4.2。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 620
    p = [header(
        w, h,
        "主结果：69.7 → 77.0，超过手工与自进化基线",
        "Terminal-Bench 2，89 题；AHE 在总体上最高，Hard 档略低于 Codex",
    )]

    rows = [
        ("opencode", 47.2, GRAY),
        ("terminus-2", 62.9, GRAY),
        ("Codex", 71.9, GRAY),
        ("NexAU0", 69.7, TEAL),
        ("ACE", 68.9, BLUE),
        ("TF-GRPO", 72.3, BLUE),
        ("AHE", 77.0, ORANGE),
    ]
    x0, x1 = 180, 660
    scale = lambda v: x0 + v / 80 * (x1 - x0)

    for ref, label, color, ly in ((69.7, "seed 69.7", TEAL[0], 112), (71.9, "Codex 71.9", GRAY[0], 128)):
        rx = scale(ref)
        p.append(line(rx, 100, rx, 435, color, 1.1, dashed=True))
        p.append(text(rx + 4, ly, label, 7.8, color, 600))

    for i, (name, value, color) in enumerate(rows):
        y = 118 + i * 44
        p.append(text(168, y + 20, name, 10.2, INK if name == "AHE" else BODY, 700 if name == "AHE" else 500, "end"))
        bw = max(4, scale(value) - x0)
        bh = 24
        p.append(rect(x0, y, bw, bh, color[0], None, rx=3, opacity=0.92))
        p.append(text(x0 + bw + 8, y + 17, f"{value:.1f}%", 9.4, color[3], 700))

    p.append(text(375, 460, "同一 seed（GPT-5.4 high）下的 harness 编辑增益：+7.3 pp", 9.4, MUTED, 500, "middle"))

    # difficulty cards
    cards = [
        ("Easy（4 题）", "AHE 100.0 / seed 87.5 / Codex 75.0", GREEN),
        ("Medium（55 题）", "AHE 88.2 / seed 78.2 / Codex 80.0", BLUE),
        ("Hard（30 题）", "AHE 53.3 / seed 51.7 / Codex 56.7", ORANGE),
    ]
    for i, (a, b, color) in enumerate(cards):
        x = 30 + i * 232
        p.append(rect(x, 482, 220, 60, color[1], color[2], rx=8))
        p.append(text(x + 12, 504, a, 9.4, color[3], 700))
        p.append(text(x + 12, 524, b, 8.0, BODY, 500))

    p.append(rect(30, 556, 690, 38, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 580, "Hard 档 53.3 < Codex 56.7；论文归因于组件干扰，memory-only 在 Hard 上可达 63.3", 9.6, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文表 1、图 1。", 610))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 640
    p = [header(
        w, h,
        "泛化：冻结 harness，换基准、换模型",
        "不重新进化，直接把 Terminal-Bench 上得到的 workspace 拿去用",
    )]

    # left: SWE-bench success
    p.append(rect(20, 100, 345, 420, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(192, 126, "SWE-bench-verified（500 题）", 12, INK, 700, "middle"))
    p.append(text(192, 145, "成功率（%）", 8.8, MUTED, 500, "middle"))
    methods = [("ACE", 74.6, 679), ("TF-GRPO", 74.2, 582), ("NexAU0", 75.2, 526), ("AHE", 75.6, 461)]
    colors = [BLUE, BLUE, TEAL, ORANGE]
    x0, x1 = 105, 355
    for i, ((name, v, tok), color) in enumerate(zip(methods, colors)):
        y = 175 + i * 72
        p.append(text(97, y + 20, name, 9.4, color[3] if name == "AHE" else BODY, 700 if name == "AHE" else 500, "end"))
        bw = (v - 70) / 10 * (x1 - x0)
        p.append(rect(x0, y, bw, 26, color[0], None, rx=3, opacity=0.9))
        p.append(text(x0 + bw + 5, y + 18, f"{v:.1f}%", 8.4, color[3], 700))
        p.append(text(x0, y + 44, f"{tok}k tokens", 8.0, MUTED, 500))
    p.append(text(192, 480, "AHE 聚合最高；token 比 seed 少 12%，比 ACE 少 32%", 8.4, GREEN[3], 600, "middle"))

    # right: dumbbell
    p.append(rect(380, 100, 350, 420, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(555, 126, "跨模型评估（pass@1）", 12, INK, 700, "middle"))
    p.append(text(555, 145, "灰点 = NexAU0 seed；橙点 = AHE", 8.4, MUTED, 500, "middle"))
    rows = [
        ("GPT-5.4 med", 65.7, 68.0, "+2.3", BLUE),
        ("GPT-5.4 high*", 69.7, 77.0, "+7.3", ORANGE),
        ("GPT-5.4 xhigh", 72.5, 74.7, "+2.3", BLUE),
        ("gemini-flash-lite", 36.5, 41.6, "+5.1", GREEN),
        ("deepseek-v4-flash", 51.7, 61.8, "+10.1", GREEN),
        ("qwen-3.6-plus", 56.2, 62.5, "+6.3", GREEN),
    ]
    sx0, sx1 = 500, 690
    scale = lambda v: sx0 + (v - 30) / 50 * (sx1 - sx0)
    for i, (name, seed, ahe, gain, color) in enumerate(rows):
        y = 180 + i * 52
        p.append(text(490, y + 4, name, 8.0, BODY, 500, "end"))
        p.append(line(scale(seed), y, scale(ahe), y, color[0], 2.0))
        p.append(dot(scale(seed), y, 3.2, GRAY[0], WHITE, 1.2))
        p.append(dot(scale(ahe), y, 3.6, color[0], WHITE, 1.2))
        p.append(text(scale(ahe) + 6, y + 4, gain, 8.0, color[3], 700))
    p.append(text(555, 505, "五个迁移点全为正；* 为进化操作点，非迁移", 8.2, GREEN[3], 600, "middle"))

    p.append(rect(30, 540, 690, 46, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 563, "同家族 medium / xhigh 只有 +2.3：增益幅度依赖进化操作点", 10.2, ORANGE[3], 700, "middle"))
    p.append(text(375, 580, "步数预算与单题超时按 GPT-5.4 high 拟合，偏离操作点会被预算耦合折扣", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文表 2、图 3、§4.3。", 630))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 610
    p = [header(
        w, h,
        "组件消融：增益在工具、middleware、长期记忆",
        "单独换入一个组件；系统提示是唯一的负增益",
    )]

    rows = [
        ("NexAU0", 69.7, 0.0, GRAY),
        ("+ memory only", 75.3, 5.6, TEAL),
        ("+ tool only", 73.0, 3.3, BLUE),
        ("+ middleware only", 71.9, 2.2, PURPLE),
        ("+ system_prompt only", 67.4, -2.3, RED),
        ("AHE full", 77.0, 7.3, ORANGE),
    ]
    x0, x1 = 210, 650
    scale = lambda v: x0 + (v - 65) / 15 * (x1 - x0)

    p.append(line(scale(69.7), 100, scale(69.7), 400, GRAY[0], 1.2, dashed=True))
    p.append(text(scale(69.7) + 4, 112, "seed 69.7", 7.8, GRAY[0], 600))

    for i, (name, value, gain, color) in enumerate(rows):
        y = 120 + i * 46
        p.append(text(198, y + 19, name, 9.8, INK if name in ("AHE full", "NexAU0") else BODY, 700 if name in ("AHE full", "NexAU0") else 500, "end"))
        bw = max(4, abs(scale(value) - scale(69.7)))
        if value >= 69.7:
            p.append(rect(scale(69.7), y, bw, 24, color[0], None, rx=3, opacity=0.9))
        else:
            p.append(rect(scale(value), y, bw, 24, color[0], None, rx=3, opacity=0.9))
        label = f"{value:.1f}%"
        if gain:
            label += f"  ({gain:+.1f})"
        if value < 69.7:
            p.append(text(scale(value) - 7, y + 17, label, 8.6, color[3], 700, "end"))
        else:
            p.append(text(max(scale(value), scale(69.7)) + 7, y + 17, label, 8.6, color[3], 700))

    p.append(rect(30, 420, 690, 64, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 444, "单项正增益相加：+5.6 + +3.3 + +2.2 = +11.1；全量只有 +7.3", 10.2, INK, 700, "middle"))
    p.append(text(375, 465, "三个组件都在推「完成前再验证一次」；叠加后重复检查吃掉长程回合预算", 8.8, BODY, 500, "middle"))

    p.append(rect(30, 500, 690, 56, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 523, "Hard 档：memory-only 63.3% > AHE full 53.3%", 10.6, ORANGE[3], 700, "middle"))
    p.append(text(375, 542, "进化 agent 的聚合目标被 55 道 Medium 题主导，收敛到 Medium 友好的折中", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文表 3、§4.4.1。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 570
    p = [header(
        w, h,
        "自我归因：知道自己修好了什么，不知道会弄坏什么",
        "修复预测约为随机的 5 倍；回归预测只有约 2 倍",
    )]

    panels = [
        (30, 105, "Fix precision", 33.7, 6.5, "33.7% vs 6.5%", GREEN),
        (390, 105, "Fix recall", 51.4, 10.6, "51.4% vs 10.6%", GREEN),
        (30, 300, "Regression precision", 11.8, 5.6, "11.8% vs 5.6%", RED),
        (390, 300, "Regression recall", 11.1, 5.4, "11.1% vs 5.4%", RED),
    ]
    for x, y, title, ahe, rnd, note, color in panels:
        p.append(rect(x, y, 330, 170, "#f8fafc", "#e2e8f0", rx=9))
        p.append(text(x + 16, y + 24, title, 11.4, INK, 700))
        p.append(text(x + 314, y + 24, "AHE / 随机", 8.2, MUTED, 500, "end"))
        base = y + 140
        maxv = 60
        p.append(line(x + 30, base, x + 300, base, LINE, 1.0))
        bars = [("AHE", ahe, color[0]), ("Random", rnd, GRAY[0])]
        for i, (name, v, c) in enumerate(bars):
            bx = x + 62 + i * 115
            bh = v / maxv * 95
            p.append(rect(bx, base - bh, 62, bh, c, None, rx=3, opacity=0.9))
            p.append(text(bx + 31, base - bh - 6, f"{v:.1f}%", 9.0, c, 700, "middle"))
            p.append(text(bx + 31, base + 16, name, 8.2, MUTED, 500, "middle"))

    p.append(rect(30, 484, 690, 48, "#fef2f2", "#fca5a5", rx=8))
    p.append(text(375, 505, "9 轮：43 个回归预测只中 5 个；40 个真实回归未被预见", 10.6, RED[3], 700, "middle"))
    p.append(text(375, 523, "回归盲区是非单调曲线的直接来源：回退只能等下一轮分数出来才被发现", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文 §4.4.2、图 4、附录 D。", 560))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 650
    p = [header(
        w, h,
        "四个案例：从失败轨迹到可复用规则",
        "四个峰值对应 iteration 2 / 5 / 6 / 8；iteration 7 有一次明显回退",
    )]

    # curve frame
    x0, x1 = 80, 690
    y0, y1 = 100, 330
    ymin, ymax = 68, 78
    p.append(rect(x0, y0, x1 - x0, y1 - y0, "#ffffff", "#e2e8f0", rx=4))
    for v in (68, 70, 72, 74, 76, 78):
        yy = ypos(y0, y1 - y0, ymin, ymax, v)
        p.append(line(x0, yy, x1, yy, GRID, 1))
        p.append(text(x0 - 6, yy + 3, f"{v}", 8.0, MUTED, 400, "end"))
    p.append(line(x0, y0, x0, y1, LINE, 1.2))
    p.append(line(x0, y1, x1, y1, LINE, 1.2))

    pts = [(1, 69.7), (2, 73.5), (3, 72.8), (4, 74.5), (5, 75.1), (6, 75.8), (7, 73.0), (8, 76.97), (9, 76.8), (10, 77.0)]
    xs = lambda i: x0 + (i - 1) / 9 * (x1 - x0)
    ys = lambda v: ypos(y0, y1 - y0, ymin, ymax, v)
    p.append(polyline([(xs(i), ys(v)) for i, v in pts], BLUE[0], 2.4))
    for i, v in pts:
        p.append(dot(xs(i), ys(v), 3.4, BLUE[0], WHITE, 1.2))
        p.append(text(xs(i), y1 + 16, str(i), 8.0, MUTED, 500, "middle"))

    # annotations
    p.append(text(xs(1), ys(69.7) + 20, "69.7", 8.2, BLUE[3], 700, "middle"))
    p.append(text(xs(6), ys(75.8) - 10, "75.8", 8.2, BLUE[3], 700, "middle"))
    p.append(text(xs(7), ys(73.0) + 18, "73.0", 8.2, RED[3], 700, "middle"))
    p.append(text(xs(8) + 12, ys(76.97) - 8, "76.97", 8.2, ORANGE[3], 700))
    p.append(text(xs(10), ys(77.0) - 12, "77.0", 8.2, ORANGE[3], 700, "middle"))

    for i, label, color in ((2, "peak 1", GREEN), (5, "peak 2", GREEN), (6, "peak 3", GREEN), (8, "peak 4", ORANGE)):
        if i == 8:
            p.append(text(xs(i) - 10, y0 + 18, label, 8.0, color[3], 700, "end"))
        else:
            p.append(text(xs(i), y0 + 18, label, 8.0, color[3], 700, "middle"))

    # four case cards
    cards = [
        ("iter 2 · db-wal-recovery", ["68 行 prompt 追加", "四条通用规则生效", "1/2 → 2/2", "level: prompt"], GREEN),
        ("iter 5 · path-tracing", ["publish-state 规则", "+ shell 工具 guard", "0/2 → 2/2", "level: prompt + tool"], BLUE),
        ("iter 6 · mcmc-sampling-stan", ["保护 analysis.R", "+ ExecutionRiskHints", "0/2 → 2/2", "level: tool + middleware"], PURPLE),
        ("iter 8 · configure-git-webserver", ["hard block", "+ FRAMEWORK reminder", "0/2 → 2/2", "level: tool + middleware"], ORANGE),
    ]
    for i, (title, body, color) in enumerate(cards):
        x = 30 + i * 180
        p.append(rect(x, 390, 168, 150, color[1], color[2], rx=8))
        p.append(text(x + 12, 414, title, 8.6, color[3], 700))
        for j, b in enumerate(body):
            p.append(text(x + 12, 442 + j * 22, b, 8.2, BODY, 500))

    p.append(rect(30, 556, 690, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 581, "四轮八项改动，覆盖 prompt、tool implementation、middleware 三个约束层级", 9.8, INK, 700, "middle"))

    p.append(footer("来源：论文附录 C；曲线为示意，标注点为论文明确给出的数值。", 640))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 590
    p = [header(
        w, h,
        "证据边界：哪些结论成立，哪些还没有",
        "读成「受控 benchmark 上的有效性」，而不是「通用自主自改进」",
    )]

    p.append(rect(30, 100, 330, 380, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(195, 128, "已由实验支持", 13.5, GREEN[3], 700, "middle"))
    supported = [
        "TB2 从 69.7 到 77.0，+7.3 pp",
        "总体上超过 Codex / ACE / TF-GRPO",
        "SWE-bench 聚合最高，token −12%",
        "五个迁移配置全为正增益",
        "工具 / middleware / 记忆承载增益",
        "修复预测约为随机的 5 倍",
        "十轮循环可无人值守运行",
    ]
    for i, s in enumerate(supported):
        bullet(p, 50, 160 + i * 46, s, 9.2, GREEN[3], 0)

    p.append(rect(390, 100, 330, 380, "#fff7ed", "#fdba74", rx=10))
    p.append(text(555, 128, "尚未建立 / 需谨慎", 13.5, ORANGE[3], 700, "middle"))
    caution = [
        "任意 coding 环境 / 语言都泛化",
        "Hard 档也赢 Codex（53.3 vs 56.7）",
        "SWE-bench 大幅更准（只 +0.4）",
        "任意模型家族都稳定迁移",
        "回归预测可靠（只有约 2 倍）",
        "组件可线性叠加（+11.1 vs +7.3）",
        "成本低 / 治理完整",
    ]
    for i, s in enumerate(caution):
        bullet(p, 410, 160 + i * 46, s, 9.2, ORANGE[3], 0)

    p.append(rect(30, 500, 690, 48, "#eff6ff", "#bfdbfe", rx=8))
    p.append(text(375, 523, "读法：observability-driven evolution 在受控 benchmark 上有效", 10.4, BLUE[3], 700, "middle"))
    p.append(text(375, 541, "它不是通用、廉价、无风险的自主自改进；回归盲区和算力成本仍是硬约束", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文 §4、§5 Limitations。", 572))
    return "".join(p)


# ------------------------------------------------------------------ main
def main():
    IMG_DIR.mkdir(exist_ok=True)
    figs = {
        "fig01-ahe-overview": fig01,
        "fig02-three-bottlenecks": fig02,
        "fig03-component-observability": fig03,
        "fig04-experience-observability": fig04,
        "fig05-decision-observability": fig05,
        "fig06-algorithm-loop": fig06,
        "fig07-main-results": fig07,
        "fig08-generalization": fig08,
        "fig09-component-ablation": fig09,
        "fig10-self-attribution": fig10,
        "fig11-case-studies": fig11,
        "fig12-evidence-boundary": fig12,
    }
    for name, fn in figs.items():
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
