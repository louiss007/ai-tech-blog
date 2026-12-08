#!/usr/bin/env python3
"""Generate the twelve diagrams for the Freehand article.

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


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    pts = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="{fill}" stroke="{color}" '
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
    if sub:
        p.append(text(x + w / 2, y + h / 2 - 2, label, label_size, color[3], 700, "middle"))
        p.append(text(x + w / 2, y + h / 2 + 15, sub, sub_size, BODY, 500, "middle"))
    else:
        p.append(text(x + w / 2, y + h / 2 + 4, label, label_size, color[3], 700, "middle"))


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
    w, h = 750, 560
    p = [header(
        w, h,
        "预设：从拐杖到牢笼",
        "同一个“任务开始前就固定的决定”，在弱模型上是拐杖，在 frontier 模型上是牢笼",
    )]

    # weak model panel
    p.append(rect(30, 92, 330, 300, GREEN[1], GREEN[2], rx=12))
    p.append(text(195, 122, "弱模型 · 拐杖", 15, GREEN[3], 700, "middle"))
    p.append(text(195, 143, "预设预防的错误  >  它挡掉的正确调整", 9.4, BODY, 500, "middle"))
    arrow_box(p, 150, 176, 92, 58, "弱模型", "还不会自己规划", GRAY, 11, 8)
    # crutches under the model
    for i, lab in enumerate(["提示词", "工作流", "固定超时", "阈值压缩"]):
        x = 60 + i * 74
        p.append(rect(x, 258, 64, 30, GREEN[1], GREEN[2], rx=5))
        p.append(text(x + 32, 277, lab, 8.2, GREEN[3], 600, "middle"))
    p.append(line(196, 234, 196, 256, GREEN[0], 2.4))
    p.append(text(195, 320, "预设替模型兜底：先把题做出来", 9.6, BODY, 500, "middle"))
    p.append(text(195, 344, "first-party harness 领先 5.1–6.7 pp", 10.4, GREEN[3], 700, "middle"))
    p.append(rect(70, 360, 250, 20, GREEN[1], None, rx=4))

    # front model panel
    p.append(rect(390, 92, 330, 300, RED[1], RED[2], rx=12))
    p.append(text(555, 122, "Frontier 模型 · 牢笼", 15, RED[3], 700, "middle"))
    p.append(text(555, 143, "它挡掉的正确调整  >  预设预防的错误", 9.4, BODY, 500, "middle"))
    arrow_box(p, 510, 176, 92, 58, "Frontier", "会用任务证据自己调整", GRAY, 11, 8)
    # cage bars around the model
    for i, lab in enumerate(["提示词", "工作流", "固定超时", "阈值压缩"]):
        x = 420 + i * 74
        p.append(rect(x, 244, 64, 26, RED[1], RED[2], rx=5))
        p.append(text(x + 32, 262, lab, 8.2, RED[3], 600, "middle"))
    for i in range(5):
        p.append(line(416 + i * 62, 250, 416 + i * 62, 236, RED[0], 1.6))
    p.append(text(555, 296, "预设覆盖了更好的运行时判断，", 9.6, BODY, 500, "middle"))
    p.append(text(555, 314, "还每步收 token 与轮次的“过路费”", 9.6, BODY, 500, "middle"))
    p.append(text(555, 344, "Freehand 反超 2.5–7.6 pp", 10.4, RED[3], 700, "middle"))

    # center arrow "capability up"
    p.append(line(366, 240, 384, 240, INK, 2, marker="arrow"))
    p.append(text(375, 226, "能力↑", 8.6, INK, 700, "middle"))

    # bottom balance band
    p.append(rect(40, 414, 670, 96, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 440, "预设的价值  =  它预防的错误  −  它挡掉的正确调整", 12.4, INK, 700, "middle"))
    p.append(text(375, 466, "预设固定在任务开始前；模型依据的是任务进行中才出现的证据（报错、测试、耗时估计）", 9.4, BODY, 500, "middle"))
    p.append(text(375, 490, "模型越会用这些证据，天平就越向“交还”倾斜——这就是 Harness 的苦涩教训", 9.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §1、§5.2、论文图 5、表 7；本文图 1 为手绘示意。", 546))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 540
    p = [header(
        w, h,
        "每一轮，三个问题",
        "主流 harness 在任务开始前把 A1/A2/A3 全部答好；Freehand 把决定连同杠杆一起还给模型",
    )]

    # loop on top
    arrow_box(p, 275, 85, 200, 46, "observe → reason → act", "只保留核心循环", BLUE, 11, 8.4)

    cols = [
        ("A1  策略", "下一步做什么", "提示词 / 工作流 / 提醒", "无预设策略；约 200 词描述性提示词", PURPLE),
        ("A2  执行", "怎么动手、等多久", "专用工具集 / 固定超时", "单一 bash，自定超时 1–86400s", ORANGE),
        ("A3  记忆", "哪些证据带进下一轮", "阈值触发的自动压缩", "可编辑 transcript + 每轮成本仪表", TEAL),
    ]
    for i, (title, q, main, free, color) in enumerate(cols):
        x = 30 + i * 232
        p.append(rect(x, 150, 212, 250, color[1], color[2], rx=10))
        p.append(rect(x, 150, 212, 8, color[0], None, rx=4))
        p.append(text(x + 106, 182, title, 14.5, color[3], 700, "middle"))
        p.append(text(x + 106, 206, q, 9.6, INK, 600, "middle"))
        p.append(text(x + 16, 236, "主流 harness", 8.6, MUTED, 700))
        # wrap main
        for j, ln in enumerate(_wrap(main, 21)):
            p.append(text(x + 16, 256 + j * 17, ln, 8.4, BODY, 500))
        yy = 256 + len(_wrap(main, 21)) * 17 + 18
        p.append(line(x + 16, yy, x + 196, yy, color[2], 1.2))
        p.append(text(x + 16, yy + 22, "Freehand", 8.6, color[3], 700))
        for j, ln in enumerate(_wrap(free, 21)):
            p.append(text(x + 16, yy + 42 + j * 17, ln, 8.4, BODY, 500))

    p.append(rect(40, 424, 670, 52, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 448, "留在宿主侧的是“边界”，不是“怎么解题”", 11.6, INK, 700, "middle"))
    p.append(text(375, 468, "权限 · 沙箱 · 总预算：限制 agent 能做什么，不规定它该怎么做", 9.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §1、§2、论文图 2；本文图 2 为手绘示意。", 526))
    return "".join(p)


def _cwidth(ch: str) -> int:
    return 2 if ord(ch) > 0x2E80 else 1


def _wrap(s, n):
    """Width-aware wrap; keeps ASCII/number runs intact, CJK counts double."""
    import re

    tokens = re.findall(r"[A-Za-z0-9_\.\-\+/%×~=−–]+|.", s)
    out, cur, w = [], "", 0
    for tok in tokens:
        tw = sum(_cwidth(c) for c in tok)
        if w + tw > n and cur:
            out.append(cur.rstrip())
            cur, w = "", 0
        cur += tok
        w += tw
    if cur:
        out.append(cur.rstrip())
    return out or [""]


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 560
    p = [header(
        w, h,
        "主流 harness 的体检报告",
        "静态前缀与默认工具数：主流 harness 在循环外面越堆越厚；Freehand 只有一行",
    )]

    rows = [
        ("Codex CLI", 15.1, 23, GRAY),
        ("Gemini CLI", 9.5, 16, GRAY),
        ("Claude Code", 8.5, 22, GRAY),
        ("DeepSeek Harness", 6.5, 34, GRAY),
        ("OpenCode", 5.2, 10, GRAY),
        ("Pi", 1.2, 4, GRAY),
        ("Freehand", 0.35, 1, GREEN),
    ]
    x0, x1 = 150, 560
    vmax = 16.0
    p.append(text(60, 96, "静态前缀（千 token）", 10.6, INK, 700))
    p.append(text(660, 96, "默认工具", 10.6, INK, 700))
    for i, (name, prefix, tools, color) in enumerate(rows):
        y = 118 + i * 52
        p.append(text(140, y + 17, name, 9.8, color[3], 700, "end"))
        bw = (prefix / vmax) * (x1 - x0)
        p.append(rect(x0, y, bw, 24, color[0] if color is GREEN else "#cbd5e1", None, rx=3))
        p.append(text(x0 + bw + 6, y + 17, f"{prefix:g}K", 9.2, color[3], 700))
        # tools count
        p.append(rect(660, y - 2, 34, 28, color[1] if color is GREEN else "#f1f5f9", color[2] if color is GREEN else "#e2e8f0", rx=5))
        p.append(text(677, y + 17, str(tools), 10, color[3] if color is GREEN else BODY, 700, "middle"))

    # callouts
    p.append(rect(40, 500, 670, 40, GREEN[1], GREEN[2], rx=8))
    p.append(text(375, 520, "静态前缀 −93% 到 −98%；工具从几十个降到 1 个 bash", 10.6, GREEN[3], 700, "middle"))
    p.append(text(375, 535, "主流 harness 还规定“先用哪个工具、先读再改、何时压缩”——这些都在任务开始前固定", 8.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文表 1、表 3；前缀 token 与工具数取默认会话下的实测值。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 560
    p = [header(
        w, h,
        "Freehand：shell + memory + meter",
        "约 200 词提示词、单一 bash 接口、一行每轮状态——其余全交给模型",
    )]

    p.append(rect(40, 88, 670, 44, BLUE[1], BLUE[2], rx=8))
    p.append(text(375, 108, "一套机制替代许多专用机制", 11.6, BLUE[3], 700, "middle"))
    p.append(text(375, 124, "文件工具 · 图像查看器 · 压缩器 · 记忆接口 · GUI 工具包 → 全部复用同一个 bash", 8.6, BODY, 500, "middle"))

    cards = [
        ("① shell：时间归模型", ORANGE, [
            "bash(command, timeout_s?)",
            "默认 120s，可指定 1–86400s",
            "图灵完备：调系统库、现场造工具",
            "长计算直接等，不必轮询",
        ]),
        ("② memory：记忆是一个文件", TEAL, [
            "transcript.json，provider 原生格式",
            "剪枝 / 压缩 / 重排 / checkpoint",
            "base64 插入截图 → 下一轮就能看图",
            "省掉专用图像工具",
        ]),
        ("③ meter：仪表代替规则", PURPLE, [
            "每轮追加一行状态脚注",
            "轮次 · 上下文大小 · token · 成本 · 耗时",
            "只告诉你身处何地",
            "不告诉你该怎么做",
        ]),
    ]
    for i, (title, color, body) in enumerate(cards):
        x = 26 + i * 238
        p.append(rect(x, 152, 220, 250, color[1], color[2], rx=10))
        p.append(rect(x, 152, 220, 8, color[0], None, rx=4))
        p.append(text(x + 110, 188, title, 12.4, color[3], 700, "middle"))
        for j, row in enumerate(body):
            p.append(dot(x + 20, 222 + j * 40, 2.6, color[0], WHITE, 1))
            p.append(text(x + 31, 226 + j * 40, row, 8.6, BODY, 500))

    p.append(rect(40, 420, 670, 92, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 446, "只删预设不够：交还一项决定，前提是把做这项决定的手段也交出去", 11.2, INK, 700, "middle"))
    p.append(text(375, 470, "只剩 shell、却仍被固定超时和只增不减的历史困住的模型，依然决定不了“等多久 / 忘什么 / 值不值”", 8.8, BODY, 500, "middle"))
    p.append(text(375, 492, "Freehand 没往循环里加新组件；它改变了循环里由谁做决定，并给出做决定的手段", 8.8, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §3、附录 B；本文图 4 为手绘示意。", 546))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 560
    p = [header(
        w, h,
        "更好、更便宜、更快，三者同时",
        "10 个 GPT-6-astra / Claude Opus 5.5 设置的平均（图 3 的数据）",
    )]

    groups = [
        ("平均分 (%)  ↑", [("First-party", 58.4), ("OpenCode", 56.8), ("Pi", 59.3), ("DeepSeek", 57.4), ("Freehand", 63.2)], 50, 66, BLUE),
        ("每任务成本 ($)  ↓", [("First-party", 6.70), ("OpenCode", 5.16), ("Pi", 4.49), ("DeepSeek", 12.76), ("Freehand", 3.23)], 0, 14, ORANGE),
        ("净时间 (min)  ↓", [("First-party", 33.0), ("OpenCode", 32.0), ("Pi", 36.5), ("DeepSeek", 35.1), ("Freehand", 31.7)], 29, 38, TEAL),
    ]
    for gi, (title, rows, vmin, vmax, color) in enumerate(groups):
        x = 30 + gi * 238
        pw = 214
        p.append(rect(x, 92, pw, 396, "#ffffff", "#e2e8f0", rx=9))
        p.append(text(x + pw / 2, 116, title, 11.6, color[3], 700, "middle"))
        base = 452
        ch = 300
        for ti in range(5):
            v = vmin + (vmax - vmin) * ti / 4
            yy = ypos(150, ch, vmin, vmax, v)
            p.append(line(x + 34, yy, x + pw - 10, yy, GRID, 1))
            p.append(text(x + 30, yy + 3, f"{v:g}", 7.4, MUTED, 400, "end"))
        bw = (pw - 50) / len(rows)
        for ri, (name, val) in enumerate(rows):
            bx = x + 40 + ri * bw
            hh = (val - vmin) / (vmax - vmin) * ch
            best = name == "Freehand"
            p.append(rect(bx, base - hh, bw - 8, hh, color[0] if best else "#cbd5e1", None, rx=3, opacity=0.95 if best else 1))
            p.append(text(bx + (bw - 8) / 2, base - hh - 5, f"{val:g}", 7.8, INK if best else MUTED, 700 if best else 500, "middle"))
        for ri, (name, val) in enumerate(rows):
            bx = x + 40 + ri * bw
            short = name.replace("First-party", "First").replace("OpenCode", "Open").replace("DeepSeek", "Deep")
            p.append(f'<text transform="rotate(-38 {bx + (bw - 8) / 2} {base + 14})" x="{bx + (bw - 8) / 2}" y="{base + 14}" font-size="7.6" fill="{MUTED}" text-anchor="end">{esc(short)}</text>')

    p.append(rect(40, 500, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 520, "11 个设置里，Freehand 在每一个上都同时是最高分和最低成本", 10.6, INK, 700, "middle"))
    p.append(text(375, 535, "相对 first-party：平均 +5.1 pp、成本 −49%（$3.73 vs $7.34）", 8.6, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4.2、论文图 3、表 2；成本轴为线性，论文主图原为对数轴。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 560
    p = [header(
        w, h,
        "成本下降 49%，来自三条轴",
        "每一条分别对应 A1 策略、A2 执行、A3 记忆",
    )]

    cards = [
        ("A1 · 规定流程", PURPLE, [
            "不再花轮次“走流程”",
            "按任务难度自己安排节奏",
            "更少、密度更高的轮次",
            "提醒从每组 38–199 条到 0",
        ]),
        ("A2 · 静态前缀", ORANGE, [
            "5.2K–15.1K → 0.35K token",
            "−93% 到 −98%",
            "通用执行原语，按问题粒度造工具",
            "累计输入 −44% 到 −91%",
        ]),
        ("A3 · 上下文自管", TEAL, [
            "短任务 99.8% 不碰历史",
            "长任务在子任务边界复位",
            "TB-Science：24.54M → 8.92M",
            "−64%，盖过缓存重建成本",
        ]),
    ]
    for i, (title, color, body) in enumerate(cards):
        x = 26 + i * 238
        p.append(rect(x, 92, 220, 196, color[1], color[2], rx=10))
        p.append(rect(x, 92, 220, 8, color[0], None, rx=4))
        p.append(text(x + 110, 124, title, 12.4, color[3], 700, "middle"))
        for j, row in enumerate(body):
            p.append(dot(x + 18, 154 + j * 34, 2.4, color[0], WHITE, 1))
            p.append(text(x + 29, 158 + j * 34, row, 8.6, BODY, 500))

    # cumulative input tokens comparison
    p.append(text(40, 318, "累计输入 token：first-party vs Freehand（百万）", 10.4, INK, 700))
    data = [
        ("OSWorld Astra", 12.66, 1.11, "−91%"),
        ("ALE Astra", 2.70, 0.59, "−78%"),
        ("TB4 Astra", 3.32, 0.99, "−70%"),
        ("TB-Sci Opus", 24.54, 8.92, "−64%"),
    ]
    y0 = 336
    for i, (name, base, fr, red) in enumerate(data):
        y = y0 + i * 38
        p.append(text(126, y + 15, name, 9.0, BODY, 600, "end"))
        vmax = 25.0
        p.append(rect(140, y, (base / vmax) * 380, 12, "#cbd5e1", None, rx=2))
        p.append(rect(140, y + 14, (fr / vmax) * 380, 12, BLUE[0], None, rx=2))
        p.append(text(140 + (base / vmax) * 380 + 6, y + 10, f"{base:g}M", 7.4, MUTED, 500))
        p.append(text(140 + (fr / vmax) * 380 + 6, y + 24, f"{fr:g}M", 7.4, BLUE[3], 700))
        p.append(text(560, y + 18, red, 9.4, RED[3], 700))
    p.append(rect(146, 500, 12, 8, "#cbd5e1", None, rx=2))
    p.append(text(163, 507, "first-party", 7.6, MUTED, 500))
    p.append(rect(246, 500, 12, 8, BLUE[0], None, rx=2))
    p.append(text(263, 507, "Freehand", 7.6, MUTED, 500))

    p.append(footer("来源：论文 §5.1、表 5、表 6；本文图 6 为手绘示意。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 560
    p = [header(
        w, h,
        "同一套循环内的因子消融",
        "GPT-6-astra；ALE 3 轮、Terminal-Bench 4 5 轮。装回 Codex 提示词 + 工具会同时掉分、涨价",
    )]

    panels = [
        ("Agents' Last Exam", 60, 72, [
            ("Freehand", 67.5, 1.92, GREEN),
            ("去掉自管", 67.7, 2.28, ORANGE),
            ("装回 Codex", 63.7, 3.23, RED),
        ], 58, 70),
        ("Terminal-Bench 4", 380, 72, [
            ("Freehand", 57.1, 3.12, GREEN),
            ("去掉自管", 56.8, 3.35, ORANGE),
            ("装回 Codex", 54.6, 4.78, RED),
            ("mini-swe", 53.7, 4.21, GRAY),
        ], 50, 60),
    ]
    for pi, (title, px, py, rows, vmin, vmax) in enumerate(panels):
        pw = 330
        p.append(rect(px, 92, pw, 390, "#ffffff", "#e2e8f0", rx=9))
        p.append(text(px + pw / 2, 118, title, 12.2, INK, 700, "middle"))
        base = 440
        ch = 290
        for ti in range(5):
            v = vmin + (vmax - vmin) * ti / 4
            yy = ypos(150, ch, vmin, vmax, v)
            p.append(line(px + 40, yy, px + pw - 14, yy, GRID, 1))
            p.append(text(px + 36, yy + 3, f"{v:g}", 7.2, MUTED, 400, "end"))
        bw = (pw - 60) / len(rows)
        for ri, (name, score, cost, color) in enumerate(rows):
            bx = px + 46 + ri * bw
            hh = (score - vmin) / (vmax - vmin) * ch
            p.append(rect(bx, base - hh, bw - 12, hh, color[0] if color is not GRAY else "#cbd5e1", None, rx=3))
            p.append(text(bx + (bw - 12) / 2, base - hh - 6, f"{score:g}%", 8.2, color[3] if color is not GRAY else BODY, 700, "middle"))
            p.append(text(bx + (bw - 12) / 2, base + 14, f"${cost:g}", 8.0, MUTED, 600, "middle"))
            for j, ln in enumerate(_wrap(name, 16)):
                p.append(text(bx + (bw - 12) / 2, base + 20 + j * 12, ln, 7.2, MUTED, 500, "middle"))

    p.append(rect(40, 500, 670, 44, "#f8fefc", GREEN[2], rx=8))
    p.append(text(375, 520, "分数看柱高，成本看柱下标注；绿色是 Freehand，橙色/红色是消融变体", 9.8, BODY, 600, "middle"))
    p.append(text(375, 536, "装回 Codex 提示词 + 工具：ALE −3.8 pp / +68%，TB4 −2.5 pp / +53%", 8.8, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5.2、论文图 4、表 6；本文图 7 为手绘示意。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 560
    p = [header(
        w, h,
        "拐杖到牢笼：能力反转",
        "Terminal-Bench 4；Δ = Freehand − first-party harness（5 轮均值）",
    )]

    rows = [
        ("GPT-6 Sol", "Codex", 34.9, 29.2, RED),
        ("Claude Sonnet 5.5", "Claude Code", 41.6, 34.9, RED),
        ("DeepSeek V4.1 Flash", "DeepSeek Harness", 28.9, 23.8, RED),
        ("GPT-6-astra", "Codex", 54.6, 57.1, GREEN),
        ("Claude Opus 5.5", "Claude Code", 54.9, 61.9, GREEN),
        ("Gemini 4 Carbon", "Gemini CLI", 49.5, 57.1, GREEN),
    ]
    # plot area
    x0, x1 = 190, 560
    vmin, vmax = 20, 65
    def xp(v):
        return x0 + (v - vmin) / (vmax - vmin) * (x1 - x0)

    p.append(text(x0, 100, "弱模型 · first-party 领先", 10.6, RED[3], 700))
    p.append(text(x1, 100, "frontier · Freehand 反超", 10.6, GREEN[3], 700, "end"))
    for v in (20, 30, 40, 50, 60):
        xx = xp(v)
        p.append(line(xx, 112, xx, 436, GRID, 1))
        p.append(text(xx, 450, str(v), 7.6, MUTED, 400, "middle"))

    for i, (model, harness, fp, fh, color) in enumerate(rows):
        y = 128 + i * 50
        p.append(text(180, y - 4, model, 9.0, INK, 700, "end"))
        p.append(text(180, y + 9, harness, 7.4, MUTED, 500, "end"))
        xfp, xfh = xp(fp), xp(fh)
        p.append(line(min(xfp, xfh), y, max(xfp, xfh), y, color[0], 2.2))
        p.append(dot(xfp, y, 4.4, WHITE, color[0], 2))
        p.append(dot(xfh, y, 4.4, color[0], WHITE, 1.4))
        delta = fh - fp
        sign = "+" if delta > 0 else ""
        p.append(text(max(xfp, xfh) + 8, y + 4, f"{fp:g}→{fh:g}  ({sign}{delta:.1f} pp)", 7.8, color[3] if color is GREEN else color[3], 700))

    # legend
    p.append(dot(196, 470, 4, WHITE, INK, 2))
    p.append(text(206, 474, "first-party harness", 7.8, MUTED, 500))
    p.append(dot(310, 470, 4, INK, WHITE, 1.4))
    p.append(text(320, 474, "Freehand", 7.8, MUTED, 500))

    p.append(rect(40, 492, 670, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 513, "DiD 交互检验：Claude 家族反转 +13.7 pp（p<0.001），合并 +11.0 pp（p<0.001）", 9.8, INK, 700, "middle"))
    p.append(text(375, 530, "同一份 DeepSeek Harness：弱模型 +5.1 pp，frontier −6.0 / −4.4 pp——反转来自模型能力", 8.4, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5.2、论文图 5、表 7、表 13；本文图 8 为手绘示意。", 554))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 560
    p = [header(
        w, h,
        "模型自己决定时发生了什么",
        "上下文编辑率随任务变长上升；长任务峰值被锯齿状复位压住",
    )]

    # left: edit rate
    p.append(text(40, 96, "任务中触发 transcript 编辑的比例", 10.8, INK, 700))
    bars = [
        ("AutoBench", 0.2, 0.2),
        ("ALE", 6.7, 22.9),
        ("TB4", 28.6, 39.7),
        ("TB-Sci", 58.6, 64.3),
        ("OSWorld", 77.8, 91.7),
    ]
    x0, x1 = 86, 340
    y0, y1 = 300, 120
    for i, (name, lo, hi) in enumerate(bars):
        x = x0 + i * 52
        h_lo = (lo / 100) * (y0 - y1)
        h_hi = (hi / 100) * (y0 - y1)
        p.append(rect(x, y0 - h_hi, 30, h_hi, BLUE[1], BLUE[2], rx=3))
        p.append(rect(x, y0 - h_lo, 30, h_lo, BLUE[0], None, rx=3))
        p.append(text(x + 15, y0 + 16, name, 7.4, MUTED, 600, "middle"))
        p.append(text(x + 15, y0 - h_hi - 4, f"{hi:g}%", 7.4, BLUE[3], 700, "middle"))
    p.append(line(x0 - 6, y0, x1 + 6, y0, LINE, 1.2))
    p.append(text(40, 348, "深色 = 较低的那个模型；浅色 = 较高的那个（GPT-6-astra / Opus 5.5）", 7.6, MUTED, 500))

    # right: microarch context
    p.append(text(410, 96, "microarch-modeling：每轮活跃上下文", 10.8, INK, 700))
    cx0, cx1 = 430, 700
    cy0, cy1 = 300, 120
    p.append(line(cx0, cy0, cx1, cy0, LINE, 1.2))
    p.append(line(cx0, cy0, cx0, cy1, LINE, 1.2))
    for v in (0, 60, 120, 180, 240):
        yy = cy0 - (v / 250) * (cy0 - cy1)
        p.append(line(cx0, yy, cx1, yy, GRID, 1))
        p.append(text(cx0 - 6, yy + 3, f"{v}K", 7.2, MUTED, 400, "end"))
    # Codex monotonic
    pts = [(cx0 + i * (cx1 - cx0) / 12, cy0 - (241.6 * (0.02 + 0.98 * i / 12)) / 250 * (cy0 - cy1)) for i in range(13)]
    p.append(polyline(pts, RED[0], 2))
    p.append(text(cx1 - 4, pts[-1][1] - 8, "Codex 241.6K", 7.8, RED[3], 700, "end"))
    # Freehand sawtooth: 6 resets, peak 48.7K, floor 6.9K
    fh = []
    peaks = [22, 48.7, 40, 45, 38, 48.7]
    seg = 13
    for k in range(6):
        start = 4 + k * 1.6
        fh.append((cx0 + (start / 13) * (cx1 - cx0), cy0 - (6.9 / 250) * (cy0 - cy1)))
        fh.append((cx0 + ((start + 1.2) / 13) * (cx1 - cx0), cy0 - (peaks[k] / 250) * (cy0 - cy1)))
    fh.append((cx1, cy0 - (10 / 250) * (cy0 - cy1)))
    p.append(polyline(fh, GREEN[0], 2))
    p.append(text(cx1 - 4, cy0 - (48.7 / 250) * (cy0 - cy1) - 10, "Freehand 峰值 48.7K", 7.8, GREEN[3], 700, "end"))
    p.append(text(cx0 + 4, cy1 + 12, "轮次 0 → 120", 7.2, MUTED, 500))

    # bottom: three behavior stats
    stats = [
        ("85.1% vs 51.5%", "ALE 上多阶段管线/自写脚本占比", PURPLE),
        ("11.6 vs 0", "Codex 每任务 write_stdin 轮询", ORANGE),
        ("38–199", "Claude Code 每任务运行时提醒", TEAL),
    ]
    for i, (big, small, color) in enumerate(stats):
        x = 26 + i * 238
        p.append(rect(x, 372, 220, 74, color[1], color[2], rx=9))
        p.append(text(x + 110, 402, big, 15, color[3], 700, "middle"))
        p.append(text(x + 110, 430, small, 7.8, BODY, 500, "middle"))

    p.append(rect(40, 462, 670, 40, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 482, "同样的活干完：Freehand 104 轮 / $8.60，Codex 114 轮 / $25.13（−66%）", 9.8, INK, 700, "middle"))
    p.append(text(375, 496, "上下文自管在短任务上几乎零开销，在长任务上把峰值压到 1/5", 8.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5.3、论文图 6、表 8；本文图 9 为手绘示意。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 560
    p = [header(
        w, h,
        "专用工具把模型锚在受限空间",
        "左：OSWorld GUI 任务；右：ALE 的 78 页 PDF 解析",
    )]

    # left panel
    p.append(rect(26, 92, 338, 356, RED[1], RED[2], rx=10))
    p.append(text(195, 118, "OSWorld · GUI 任务", 12.4, RED[3], 700, "middle"))
    p.append(text(195, 136, "20+ 桌面工具：点击/截图/看图各算一次调用", 8.4, BODY, 500, "middle"))
    steps = ["click", "capture", "view", "key", "capture", "view", "..."]
    for i, s in enumerate(steps):
        x = 44 + i * 42
        p.append(rect(x, 156, 38, 24, WHITE, RED[2], rx=4))
        p.append(text(x + 19, 172, s, 7.0, RED[3], 600, "middle"))
    p.append(text(195, 200, "Codex：每个动作 / 截图 / 看图都各花一次调用", 7.8, MUTED, 500, "middle"))
    p.append(rect(44, 214, 302, 92, WHITE, RED[2], rx=7))
    p.append(text(60, 236, "Task 029：202 轮 · $19.53 · 0.00", 8.8, RED[3], 700))
    p.append(text(60, 258, "Task 038：545 轮 · $72.68", 8.8, RED[3], 700))
    p.append(text(60, 280, "Task 065：76 min · 50.7M tok · $57.45 失败", 8.4, BODY, 600))
    p.append(rect(44, 318, 302, 110, GREEN[1], GREEN[2], rx=7))
    p.append(text(60, 340, "Freehand：一段自写脚本批量执行", 9.0, GREEN[3], 700))
    p.append(text(60, 362, "pyautogui 批输入 + 裁剪区校验 + 剪旧截图", 8.2, BODY, 500))
    p.append(text(60, 386, "Task 029：25 轮 · $2.00 · 0.96", 8.6, GREEN[3], 700))
    p.append(text(60, 408, "Task 038：36 轮 · $1.52 · 1.00", 8.6, GREEN[3], 700))

    # right panel
    p.append(rect(386, 92, 338, 356, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(555, 118, "ALE · sec_10k_financial_parsing", 11.6, ORANGE[3], 700, "middle"))
    p.append(text(555, 136, "OpenCode 的 read 工具：整份 PDF 进上下文", 8.4, BODY, 500, "middle"))
    # context growth bars
    p.append(text(404, 168, "上下文大小（每调用输入 token）", 8.0, INK, 700))
    for i, (lab, val, color) in enumerate([("call 3 整份读入", 260, RED), ("之后每次重发", 260, RED), ("Freehand grep 片段", 20, GREEN)]):
        y = 180 + i * 34
        p.append(text(404, y + 12, lab, 7.4, BODY, 600))
        p.append(rect(404, y + 16, 300, 10, "#e2e8f0", None, rx=2))
        p.append(rect(404, y + 16, val, 10, color[0], None, rx=2))
    p.append(rect(404, 296, 302, 74, WHITE, ORANGE[2], rx=7))
    p.append(text(420, 318, "OpenCode：44 calls · 9.09M tok · $13.09", 8.8, RED[3], 700))
    p.append(text(420, 338, "Freehand：27 calls · 1.16M tok · $2.66", 8.8, GREEN[3], 700))
    p.append(text(420, 358, "最终分数几乎相同：0.915 vs 0.914", 8.4, BODY, 600))

    p.append(rect(40, 462, 670, 42, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 483, "同一个任务，成本差最高 48 倍（$72.68 vs $1.52）；工具越专用，模型越难按问题粒度动手", 9.4, INK, 700, "middle"))
    p.append(text(375, 498, "面板为单次运行；成对轨迹来自全部 191 个评测轮", 8.0, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5.4、论文图 7、附录 F；本文图 10 为手绘示意。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 560
    p = [header(
        w, h,
        "两个预设，两种失败",
        "左：固定超时把“等一次”变成轮询爆炸；右：厚提示词让良性任务假拒绝",
    )]

    # left: timeout
    p.append(rect(26, 92, 338, 366, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(195, 118, "固定 30 秒超时", 12.4, ORANGE[3], 700, "middle"))
    p.append(text(195, 136, "Terminal-Bench 4 · ctr-optimization", 8.4, BODY, 500, "middle"))
    p.append(text(44, 166, "mini-swe-agent：sleep 29s × 334", 9.0, RED[3], 700))
    p.append(text(44, 186, "403 次调用 · 60.32M tok · $70.77", 8.4, BODY, 600))
    p.append(text(44, 206, "打断 60%（38/63）的 TB4 任务", 8.4, BODY, 500))
    p.append(text(44, 224, "5 轮均值：$45.99（Freehand 的 12×）", 8.4, RED[3], 600))

    # polling dots
    for i in range(16):
        x = 44 + (i % 8) * 36
        y = 242 + (i // 8) * 20
        p.append(dot(x, y, 3.2, RED[0], WHITE, 1))
    p.append(text(370, 262, "…334", 7.6, RED[3], 700, "end"))

    p.append(rect(44, 288, 302, 84, WHITE, ORANGE[2], rx=7))
    p.append(text(60, 310, "Freehand：自己设 timeout_s", 9.0, GREEN[3], 700))
    p.append(text(60, 330, "一次调用等 24 分钟 → 42 次调用", 8.4, BODY, 600))
    p.append(text(60, 350, "$2.28（5 轮均值 $3.92）", 8.4, GREEN[3], 600))
    p.append(rect(44, 382, 302, 58, GREEN[1], GREEN[2], rx=7))
    p.append(text(60, 404, "Codex 早返回终端：5 轮均值 $58.68（15×）", 8.2, RED[3], 600))
    p.append(text(60, 424, "Claude Code 120s 截断 + 127 提醒：298 轮 $8.83", 8.0, BODY, 500))

    # right: false refusal
    p.append(rect(386, 92, 338, 366, RED[1], RED[2], rx=10))
    p.append(text(555, 118, "厚重提示词 → 假拒绝", 12.4, RED[3], 700, "middle"))
    p.append(text(555, 136, "ALE · zdock（良性结构生物学）", 8.4, BODY, 500, "middle"))
    rows = [
        ("原生 Codex（3,000+ 词）", "Turn-1 拒绝 · 3/3", RED),
        ("Freehand + 仅换 Codex 提示词", "Turn-1 拒绝 · 10/10", RED),
        ("未改动的 Freehand（~200 词）", "3/3 通过 · 10/10 通过", GREEN),
    ]
    for i, (name, res, color) in enumerate(rows):
        y = 170 + i * 52
        p.append(rect(404, y, 302, 42, WHITE, color[2], rx=6))
        p.append(rect(404, y, 5, 42, color[0], None, rx=3))
        for j, ln in enumerate(_wrap(name, 34)):
            p.append(text(420, y + 20 + j * 14, ln, 8.2, BODY, 600))
        p.append(text(694, y + 25, res, 8.2, color[3], 700, "end"))
    p.append(rect(404, 330, 302, 108, "#fffbeb", ORANGE[2], rx=7))
    p.append(text(420, 352, "锁定的变量：接口、循环、上下文自管全不变", 8.4, ORANGE[3], 700))
    p.append(text(420, 374, "唯一变化：换进 Codex 的系统提示词", 8.4, BODY, 600))
    p.append(text(420, 396, "提示词里没有任何生物安全条款", 8.4, BODY, 500))
    p.append(text(420, 418, "→ 假拒绝来自“重提示词”本身，不是任务风险", 8.4, RED[3], 700))

    p.append(rect(40, 472, 670, 46, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 493, "预算一样，差别只在“谁来决定”", 12, INK, 700, "middle"))
    p.append(text(375, 511, "固定超时定死“等多久”，厚提示词定死“怎么理解任务”——两者都在任务开始前就替模型做了判断", 8.2, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §5.4、论文图 7；左为单次运行，右为 10 变量受控消融。", 552))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 560
    p = [header(
        w, h,
        "证据边界",
        "受控设置下的能力反转，不是所有模型、所有 harness、所有部署的通用定律",
    )]

    p.append(rect(26, 92, 340, 340, GREEN[1], GREEN[2], rx=10))
    p.append(text(196, 120, "论文已支持", 14, GREEN[3], 700, "middle"))
    supported = [
        "5 基准 × 3 frontier 家族 × 11 设置：全胜",
        "相对 first-party：+5.1 pp、成本 −49%",
        "11/11 显著；符号检验 p ≈ 0.001",
        "对逐设置最强基线仍 +2.7 pp、−38.6%",
        "留一基准：+4.80 到 +5.52 pp",
        "能力反转 DiD 显著（合并 +11.0 pp）",
        "受控消融：归因于提示词/工具 + 执行自由",
    ]
    for i, s in enumerate(supported):
        p.append(dot(44, 152 + i * 36, 2.6, GREEN[0], WHITE, 1))
        for j, ln in enumerate(_wrap(s, 34)):
            p.append(text(56, 156 + i * 36 + j * 14, ln, 8.4, BODY, 500))

    p.append(rect(384, 92, 340, 340, RED[1], RED[2], rx=10))
    p.append(text(554, 120, "尚未建立", 14, RED[3], 700, "middle"))
    unsupported = [
        "任意模型家族、规模、训练配方",
        "任意 harness、任意部署与定价",
        "换基准权重/任务集后结论不变",
        "拐点由模型规模/推理预算/任务跨度的哪个变量决定",
        "小基准（N=63/70）上逐对 2–6 pp 各自显著",
        "所有硬件/API/时间窗下排序不变",
        "安全边界可以从提示词里省略",
    ]
    for i, s in enumerate(unsupported):
        p.append(dot(402, 152 + i * 36, 2.6, RED[0], WHITE, 1))
        for j, ln in enumerate(_wrap(s, 34)):
            p.append(text(414, 156 + i * 36 + j * 14, ln, 8.4, BODY, 500))

    p.append(rect(40, 452, 670, 60, "#f8fafc", "#e2e8f0", rx=9))
    p.append(text(375, 474, "最稳的读法：在冻结权重 + 可编辑 harness 的设定下，", 9.8, INK, 600, "middle"))
    p.append(text(375, 490, "把 A1–A3 的决定连同杠杆交还模型，会让 frontier agent 更好、更便宜、更快；", 9.8, INK, 600, "middle"))
    p.append(text(375, 506, "但弱模型仍需要拐杖——真问题不是“要不要预设”，而是“边界画在哪”。", 8.6, MUTED, 500, "middle"))

    p.append(footer("来源：论文 §4–§7、附录 G/H；本文图 12 为总结。", 552))
    return "".join(p)


FIGURES = {
    "fig01-bitter-lesson": fig01,
    "fig02-three-decisions": fig02,
    "fig03-harness-audit": fig03,
    "fig04-freehand-design": fig04,
    "fig05-main-results": fig05,
    "fig06-cost-sources": fig06,
    "fig07-ablations": fig07,
    "fig08-crutch-cage": fig08,
    "fig09-behavior-shifts": fig09,
    "fig10-tool-anchoring": fig10,
    "fig11-timeout-refusal": fig11,
    "fig12-evidence-boundary": fig12,
}


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
