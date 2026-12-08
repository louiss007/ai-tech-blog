#!/usr/bin/env python3
"""Generate the nine WeChat diagrams for the Agentic RAG series.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=10):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, dashed=False, marker="arrow"):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="2"{dash}{mark}/>'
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
    ):
        markers += (
            f'<marker id="{name}" viewBox="0 0 10 10" refX="8" refY="5" '
            f'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
            f'<path d="M0,0 L10,5 L0,10 z" fill="{color}"/></marker>'
        )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="750" height="{height}" viewBox="0 0 750 {height}">
  <rect width="750" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(375, 44, title, 26, INK, 700, "middle")}
    {text(375, 72, subtitle, 14, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 13, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=17, body_size=13):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 16, y + 34, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 16, y + 62 + i * 22, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


def box(x, y, w, h, title, desc, color, title_size=14, desc_size=11):
    out = [rect(x, y, w, h, color[1], color[2], 10)]
    out.append(text(x + 12, y + 22, title, title_size, color[3], 700))
    if desc:
        out.append(text(x + 12, y + 42, desc, desc_size, BODY, 400))
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 440
    p = [header(w, h, "一次性 RAG vs Agentic RAG", "流水线是固定的，循环由观察驱动")]

    p.append(rect(35, 100, 300, 280, BLUE[1], BLUE[2], 14))
    p.append(text(55, 132, "一次性 RAG", 18, BLUE[3], 700))
    p.append(text(55, 154, "写代码时定好每一步", 11, MUTED, 400))
    for i, name in enumerate(["查询", "检索", "生成"]):
        y = 180 + i * 58
        p.append(pill(70, y, 230, 40, name, BLUE, 13))
        if i < 2:
            p.append(line(185, y + 42, 185, y + 54, LINE, 2, marker="arrow"))

    p.append(rect(395, 100, 320, 280, ORANGE[1], ORANGE[2], 14))
    p.append(text(415, 132, "Agentic RAG", 18, ORANGE[3], 700))
    p.append(text(415, 154, "下一步由观察决定", 11, MUTED, 400))
    p.append(box(420, 175, 120, 55, "计划", "子任务", ORANGE))
    p.append(box(575, 175, 120, 55, "执行", "工具调用", ORANGE))
    p.append(box(575, 255, 120, 55, "观察", "解析结果", ORANGE))
    p.append(box(420, 255, 120, 55, "反思", "够不够", ORANGE))
    p.append(line(542, 202, 573, 202, LINE, 2, marker="arrow"))
    p.append(line(635, 232, 635, 253, LINE, 2, marker="arrow"))
    p.append(line(573, 282, 542, 282, LINE, 2, marker="arrow"))
    p.append(line(480, 253, 480, 232, LINE, 2, marker="arrow"))
    p.append(pill(495, 335, 120, 34, "停止 / 回答", GRAY, 12))
    p.append(polyline("480,310 480,322 555,322 555,333", LINE, marker="arrow"))

    p.append(footer("是否需要根据中间结果改变下一步，是判断要不要上 Agent 的核心标准", 410))
    return "".join(p)


def fig02():
    w, h = 750, 450
    p = [header(w, h, "Agent 控制循环", "路由、计划、执行、观察、反思、停止")]

    stages = [("路由", 30, BLUE), ("计划", 170, TEAL), ("执行", 310, PURPLE),
              ("观察", 450, ORANGE), ("反思 / 停止", 590, RED)]
    for name, x, color in stages:
        p.append(box(x, 140, 120, 60, name, "", color, 13))
        if x < 590:
            p.append(line(x + 122, 170, x + 138, 170, LINE, 2, marker="arrow"))

    p.append(polyline("650,202 650,250 230,250 230,202", LINE, marker="arrow"))
    p.append(text(440, 242, "继续：证据不足 / 有进展", 11, MUTED, 400, "middle"))
    p.append(line(660, 202, 660, 320, LINE, 2, marker="arrow"))
    p.append(pill(590, 322, 140, 44, "回答 + 引用", TEAL, 12))
    p.append(text(560, 350, "完成", 11, TEAL[3], 600, "end"))

    p.append(rect(30, 320, 500, 55, GRAY[1], GRAY[2], 10))
    p.append(text(50, 345, "状态：已收集证据 / 未完成子任务 / 预算余量", 12, BODY, 600))
    p.append(text(50, 365, "停止条件：成功、预算耗尽、无进展、需要人工", 11, MUTED, 400))

    p.append(footer("循环本身不复杂，复杂的是每一步的判断", 430))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "先路由，再决定路径", "不是所有问题都值得上 Agent")]

    cards = [
        (40, "简单", ["一次性 RAG", "0 次工具调用"], BLUE),
        (270, "中等", ["多轮检索", "1–2 步"], TEAL),
        (500, "复杂", ["计划-执行 Agent", "3–5 步"], ORANGE),
    ]
    for x, title, lines, color in cards:
        p.append(card(x, 105, 210, 150, title, lines, color, 17, 12))

    p.append(line(252, 180, 268, 180, LINE, 2, marker="arrow"))
    p.append(line(482, 180, 498, 180, LINE, 2, marker="arrow"))
    p.append(text(375, 288, "复杂度上升 → 成本和延迟上升", 12, MUTED, 400, "middle"))

    p.append(rect(180, 315, 390, 55, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 339, "下一步是否依赖观察？", 14, PURPLE[3], 700, "middle"))
    p.append(text(375, 359, "否 → 工作流；是 → Agent", 11, BODY, 400, "middle"))

    p.append(footer("问题不清楚时，先澄清，不要用 Agent 硬跑", 410))
    return "".join(p)


def fig04():
    w, h = 750, 445
    p = [header(w, h, "一次工具调用的完整链路", "选择、填参、调用、观察、更新状态")]

    p.append(box(40, 100, 200, 60, "1 查询", "用户意图", BLUE))
    p.append(box(275, 100, 200, 60, "2 选工具", "按描述匹配", TEAL))
    p.append(box(510, 100, 200, 60, "3 填参数", "schema 约束", PURPLE))
    p.append(box(510, 220, 200, 60, "4 调用", "超时 / 重试", ORANGE))
    p.append(box(275, 220, 200, 60, "5 观察", "解析 + 截断", RED))
    p.append(box(40, 220, 200, 60, "6 更新状态", "证据 / 进度", GRAY))

    p.append(line(242, 130, 273, 130, LINE, 2, marker="arrow"))
    p.append(line(477, 130, 508, 130, LINE, 2, marker="arrow"))
    p.append(line(610, 162, 610, 218, LINE, 2, marker="arrow"))
    p.append(line(508, 250, 477, 250, LINE, 2, marker="arrow"))
    p.append(line(273, 250, 242, 250, LINE, 2, marker="arrow"))

    p.append(rect(40, 320, 670, 70, GRAY[1], GRAY[2], 10))
    p.append(text(60, 346, "工具定义四件套", 13, INK, 700))
    p.append(text(60, 370, "name / description / parameters / output + error", 11, BODY, 400))

    p.append(footer("工具不是越多越好；每多一个，模型就多一个选错的机会", 425))
    return "".join(p)


def fig05():
    w, h = 750, 425
    p = [header(w, h, "计划：把任务拆成有依赖的子任务", "可并行的并行，有依赖的串行")]

    p.append(rect(295, 95, 160, 55, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 128, "比较三份合同", 13, PURPLE[3], 700, "middle"))

    subs = [("合同 A", 60, BLUE), ("合同 B", 295, TEAL), ("合同 C", 530, ORANGE)]
    for name, x, color in subs:
        p.append(rect(x, 200, 160, 55, color[1], color[2], 10))
        p.append(text(x + 80, 233, name + " 风险条款", 12, color[3], 600, "middle"))

    p.append(polyline("375,150 375,175 140,175 140,198", LINE, marker="arrow"))
    p.append(line(375, 150, 375, 198, LINE, 2, marker="arrow"))
    p.append(polyline("375,150 375,175 610,175 610,198", LINE, marker="arrow"))

    p.append(text(700, 294, "子任务可并行", 11, MUTED, 600, "end"))
    p.append(rect(295, 310, 160, 55, RED[1], RED[2], 10))
    p.append(text(375, 343, "对齐比较", 13, RED[3], 700, "middle"))

    p.append(polyline("140,257 140,282 320,282 320,308", LINE, marker="arrow"))
    p.append(line(375, 257, 375, 308, LINE, 2, marker="arrow"))
    p.append(polyline("610,257 610,282 430,282 430,308", LINE, marker="arrow"))

    p.append(footer("计划要校验：循环依赖、漏任务、工具缺失、总步数超预算", 405))
    return "".join(p)


def fig06():
    w, h = 750, 440
    p = [header(w, h, "反思与停止", "证据够不够？不够就修正，够了就回答")]

    p.append(rect(300, 100, 150, 55, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 133, "反思", 14, PURPLE[3], 700, "middle"))

    p.append(
        f'<polygon points="375,185 455,225 375,265 295,225" '
        f'fill="{ORANGE[1]}" stroke="{ORANGE[2]}"/>'
    )
    p.append(text(375, 230, "足够？", 13, ORANGE[3], 700, "middle"))

    p.append(box(535, 255, 150, 50, "回答", "带引用", TEAL))
    p.append(box(65, 255, 150, 50, "修正", "改写 / 换工具", RED))
    p.append(box(65, 345, 150, 50, "执行", "重试", BLUE))
    p.append(box(300, 345, 150, 50, "观察", "新证据", GRAY))

    p.append(line(375, 157, 375, 183, LINE, 2, marker="arrow"))
    p.append(polyline("455,225 610,225 610,253", TEAL[0], marker="arrow-teal"))
    p.append(text(540, 217, "是", 11, TEAL[3], 600, "middle"))
    p.append(polyline("295,225 140,225 140,253", RED[0], marker="arrow-red"))
    p.append(text(210, 217, "否", 11, RED[3], 600, "middle"))
    p.append(line(140, 307, 140, 343, LINE, 2, marker="arrow"))
    p.append(line(217, 370, 298, 370, LINE, 2, marker="arrow"))
    p.append(polyline("375,343 375,300 375,267", LINE, marker="arrow"))

    p.append(rect(535, 340, 180, 55, GRAY[1], GRAY[2], 10))
    p.append(text(625, 364, "停止条件", 12, INK, 700, "middle"))
    p.append(text(625, 384, "成功 / 预算 / 无进展", 10, MUTED, 400, "middle"))

    p.append(footer("没有停止条件的 Agent，一定会绕圈或无限调用", 425))
    return "".join(p)


def fig07():
    w, h = 750, 430
    p = [header(w, h, "轨迹评估：看过程，不只看答案", "任务、轨迹、工具、答案，四层一起看")]

    p.append(line(80, 145, 680, 145, LINE, 2))
    steps = [("1 检索", 100, BLUE), ("2 检索", 290, TEAL), ("3 比较", 480, ORANGE), ("4 回答", 650, PURPLE)]
    for label, x, color in steps:
        p.append(f'<circle cx="{x}" cy="145" r="12" fill="{color[0]}"/>')
        p.append(text(x, 178, label, 11, color[3], 600, "middle"))

    metrics = [
        (40, "任务成功", ["Task Success", "端到端"], TEAL),
        (210, "步数比", ["实际 / 最优", "越接近 1 越好"], BLUE),
        (380, "工具准确率", ["选对 / 参数对", "调用质量"], ORANGE),
        (550, "冗余率", ["重复动作", "越低越好"], RED),
    ]
    for x, title, lines, color in metrics:
        p.append(card(x, 225, 165, 120, title, lines, color, 14, 11))

    p.append(footer("只标最终答案，无法判断 Agent 是“会做”还是“蒙对”", 410))
    return "".join(p)


def fig08():
    w, h = 750, 430
    p = [header(w, h, "每一步都要付费", "预算不是建议，是硬约束")]

    p.append(line(90, 340, 690, 340, LINE, 2, marker="arrow"))
    p.append(line(90, 340, 90, 115, LINE, 2, marker="arrow"))
    p.append(text(100, 125, "成本", 11, MUTED, 600))

    bars = [(120, 70, BLUE), (220, 120, TEAL), (320, 95, PURPLE), (420, 160, ORANGE), (520, 110, RED)]
    for x, height, color in bars:
        p.append(rect(x, 340 - height, 60, height, color[1], color[2], 6))
        p.append(text(x + 30, 358, f"步{(x - 120) // 100 + 1}", 11, MUTED, 600, "middle"))

    p.append(line(90, 180, 690, 180, RED[0], 2, dashed=True))
    p.append(text(690, 172, "预算上限", 11, RED[3], 600, "end"))

    p.append(footer("超过预算就停；不要用“再试一次”消耗用户耐心", 410))
    return "".join(p)


def fig09():
    w, h = 750, 495
    p = [header(w, h, "一套可执行的默认 Agent 架构", "路由、循环、工具、状态、输出、降级")]

    p.append(text(40, 100, "接入层", 11, MUTED, 600))
    p.append(box(40, 110, 90, 45, "查询", "", GRAY))
    p.append(box(150, 110, 110, 45, "路由", "简单 / 复杂", BLUE))
    p.append(box(280, 110, 150, 45, "一次性 RAG", "简单问题", TEAL))
    p.append(box(450, 110, 120, 45, "输出", "答案", PURPLE))
    p.append(line(132, 132, 148, 132, LINE, 2, marker="arrow"))
    p.append(line(262, 132, 278, 132, LINE, 2, marker="arrow"))
    p.append(line(432, 132, 448, 132, LINE, 2, marker="arrow"))

    p.append(text(40, 190, "控制层", 11, MUTED, 600))
    stages = [("计划", 40, TEAL), ("执行", 175, PURPLE), ("观察", 310, ORANGE),
              ("反思", 445, RED), ("停止", 580, GRAY)]
    for name, x, color in stages:
        p.append(box(x, 200, 120, 50, name, "", color, 13))
        if x < 580:
            p.append(line(x + 122, 225, x + 138, 225, LINE, 2, marker="arrow"))

    p.append(text(40, 280, "工具层", 11, MUTED, 600))
    for name, x, color in [("知识库检索", 40, BLUE), ("业务 API", 270, TEAL), ("计算器", 500, ORANGE)]:
        p.append(box(x, 290, 210, 45, name, "", color, 12))

    p.append(text(40, 365, "状态层", 11, MUTED, 600))
    p.append(box(40, 375, 320, 45, "工作记忆", "任务 / 证据 / 进度", PURPLE))
    p.append(box(390, 375, 320, 45, "轨迹日志", "步骤 / 工具 / 错误", GRAY))

    p.append(text(40, 455, "降级：一次性 RAG / 固定工作流 / 人工", 11, RED[3], 600))

    p.append(footer("先路由，再循环；每一步有工具、有状态、有预算、有降级", 482))
    return "".join(p)


FIGURES = {
    "fig01-one-shot-vs-agentic": fig01,
    "fig02-router": fig03,
    "fig03-agent-loop": fig02,
    "fig04-tool-calling": fig04,
    "fig05-plan-execute": fig05,
    "fig06-reflection": fig06,
    "fig07-eval-trajectory": fig07,
    "fig08-cost-budget": fig08,
    "fig09-default-agentic-architecture": fig09,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
