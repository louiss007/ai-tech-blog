#!/usr/bin/env python3
"""Generate the two master diagrams for the AI tools & models series.

Outputs:
    images/fig01-tool-map.svg
    images/fig02-model-stack.svg

Usage:
    python3 make_master_diagrams.py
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
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def text(
    x: float,
    y: float,
    value: str,
    size: int = 16,
    color: str = BODY,
    weight: int = 400,
    anchor: str = "start",
) -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str,
    stroke: str,
    rx: int = 12,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def line(x1: float, y1: float, x2: float, y2: float, color: str = LINE) -> str:
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="2" marker-end="url(#arrow)"/>'
    )


def header(width: int, height: int, title: str, subtitle: str) -> str:
    marker = (
        '<marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" '
        'markerWidth="6" markerHeight="6" orient="auto-start-reverse">'
        f'<path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/></marker>'
    )
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <defs>{marker}</defs>
  <g font-family="{FONT}">
    {text(width / 2, 44, title, 28, INK, 700, "middle")}
    {text(width / 2, 74, subtitle, 15, MUTED, 400, "middle")}
"""


def footer(note: str, y: float) -> str:
    return f"""    {text(375, y, note, 14, MUTED, 400, "middle")}
  </g>
</svg>
"""


def section_label(y: float, value: str) -> str:
    return text(30, y, value, 13, MUTED, 700)


def card(
    x: float,
    y: float,
    w: float,
    h: float,
    palette: tuple[str, str, str, str],
    title: str,
    lines: list[str],
    number: str | None = None,
) -> str:
    fg, bg, border, dark = palette
    out = [rect(x, y, w, h, bg, border)]
    if number:
        out.append(text(x + 12, y + 20, number, 12, fg, 700))
    out.append(text(x + 12, y + 42, title, 17, dark, 700))
    for i, value in enumerate(lines):
        out.append(text(x + 12, y + 66 + i * 20, value, 14, BODY, 400))
    return "\n    ".join(out)


def build_tool_map() -> str:
    width, height = 750, 560
    out = [header(width, height, "AI 工具分类地图", "按「替代工作流的哪一步」分类，而不是按公司或产品名")]

    # Flow label and line
    out.append(section_label(108, "五个任务环节（按工作流顺序）"))
    out.append(line(104, 116, 720, 116))

    stages = [
        ("01", "获取信息", ["AI 搜索", "深度研究"], BLUE, 26),
        ("02", "理解加工", ["对话助手", "写作·翻译", "数据分析"], BLUE, 168),
        ("03", "生产内容", ["编程", "图像·视频", "音频·办公"], BLUE, 310),
        ("04", "执行流程", ["Agent", "工作流", "浏览器操作"], PURPLE, 452),
        ("05", "沉淀知识", ["企业知识库", "客服", "会议归档"], PURPLE, 594),
    ]
    for number, title, lines, palette, x in stages:
        out.append(card(x, 124, 130, 116, palette, title, lines, number))

    out.append(text(30, 260, "配色：蓝色以副驾为主，紫色可到代理", 12, MUTED, 400))

    # Autonomy
    out.append(section_label(282, "自主性：从辅助到代理"))
    autonomy = [
        ("辅助 Assist", ["人做决定，AI 补一步", "补全、校对、问答"], BLUE, 30),
        ("副驾 Copilot", ["人定目标，AI 执行多步", "IDE Agent、深度研究"], TEAL, 265),
        ("代理 Agent", ["人给目标，AI 规划执行", "调用工具、浏览器操作"], PURPLE, 500),
    ]
    for title, lines, palette, x in autonomy:
        fg, bg, border, dark = palette
        out.append(rect(x, 296, 220, 76, bg, border))
        out.append(text(x + 16, 322, title, 16, dark, 700))
        out.append(text(x + 16, 346, lines[0], 14, BODY, 400))
        out.append(text(x + 16, 366, lines[1], 13, MUTED, 400))

    # Delivery forms
    out.append(section_label(412, "四种交付形态"))
    forms = [
        ("网页 / App", "开箱即用"),
        ("插件 / IDE", "嵌入工作流"),
        ("API / SDK", "可编程集成"),
        ("本地部署", "数据可控"),
    ]
    for i, (title, note) in enumerate(forms):
        x = 30 + i * 174
        out.append(rect(x, 426, 162, 70, GRAY[1], GRAY[2]))
        out.append(text(x + 14, 452, title, 15, INK, 700))
        out.append(text(x + 14, 476, note, 13, MUTED, 400))

    out.append(footer("工具决定你能用到多少，模型决定上限；分类的目的，是先把「选哪个」拆成可回答的问题。", 532))
    return "\n    ".join(out)


def build_model_stack() -> str:
    width, height = 750, 764
    out = [header(width, height, "模型与应用链路图", "模型只是六层中的一层：从入口、编排、检索到治理与评测")]

    out.append(section_label(108, "应用六层"))

    layers = [
        ("交互层", "网页 / App / IDE / 语音：用户从哪里进入", BLUE),
        ("编排层", "Prompt / Workflow / Agent / MCP：决定步骤与工具", BLUE),
        ("检索层", "解析 / 切分 / Embedding / 向量库 / Reranker：找对上下文", TEAL),
        ("模型层", "通用 / 推理 / 多模态 / 生成 / 检索：生成与判断", ORANGE),
        ("治理层", "账号 / 权限 / 日志 / 脱敏 / 审计：守住数据边界", GRAY),
        ("评测层", "评测集 / Trace / 成本 / 反馈：知道到底好不好", GRAY),
    ]
    for i, (label, desc, palette) in enumerate(layers):
        y = 120 + i * 54
        fg, bg, border, dark = palette
        out.append(rect(30, y, 132, 46, bg, border))
        out.append(text(46, y + 28, label, 15, dark, 700))
        out.append(text(180, y + 28, desc, 14, BODY, 400))

    # Two core pipelines
    out.append(section_label(474, "两条核心链路"))

    # RAG box
    out.append(rect(30, 488, 330, 150, TEAL[1], TEAL[2]))
    out.append(text(48, 516, "RAG：先检索，再生成", 15, TEAL[3], 700))
    rag_lines = [
        "文档 → 解析 → 切分",
        "→ 向量化 → 召回 → 精排",
        "→ 生成 → 引用 / 拒答",
    ]
    for i, value in enumerate(rag_lines):
        out.append(text(48, 544 + i * 22, value, 14, BODY, 400))
    out.append(text(48, 620, "解决「知道什么」", 13, MUTED, 400))

    # Agent box
    out.append(rect(390, 488, 330, 150, PURPLE[1], PURPLE[2]))
    out.append(text(408, 516, "Agent：目标驱动的循环", 15, PURPLE[3], 700))
    agent_lines = [
        "目标 → 计划 → 工具调用",
        "→ 观察 → 反思 → 继续/结束",
        "高风险动作 → 人工审批",
    ]
    for i, value in enumerate(agent_lines):
        out.append(text(408, 544 + i * 22, value, 14, BODY, 400))
    out.append(text(408, 620, "解决「做什么」", 13, MUTED, 400))

    # Selection order
    out.append(section_label(672, "选型顺序"))
    steps = [
        ("任务", BLUE),
        ("工具形态", BLUE),
        ("模型", ORANGE),
        ("部署", TEAL),
        ("评测", GRAY),
    ]
    for i, (label, palette) in enumerate(steps):
        x = 44 + i * 136
        fg, bg, border, dark = palette
        out.append(rect(x, 686, 120, 40, bg, border, 10))
        out.append(text(x + 60, 711, label, 14, dark, 700, "middle"))
        if i < len(steps) - 1:
            out.append(text(x + 128, 711, "→", 13, MUTED, 400, "middle"))

    out.append(footer("先任务，后工具；先小规模验证，再扩大投入。多数生产问题出在检索、治理与评测。", 750))
    return "\n    ".join(out)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    (IMG_DIR / "fig01-tool-map.svg").write_text(build_tool_map(), encoding="utf-8")
    (IMG_DIR / "fig02-model-stack.svg").write_text(build_model_stack(), encoding="utf-8")
    print("wrote images/fig01-tool-map.svg")
    print("wrote images/fig02-model-stack.svg")


if __name__ == "__main__":
    main()
