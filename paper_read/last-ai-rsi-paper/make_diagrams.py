#!/usr/bin/env python3
"""Generate the twelve diagrams for the RSI paper-reading article.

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


def rect(x, y, w, h, fill, stroke=None, rx=8, dashed=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash}/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def chip(x, y, w, label, color, fg=WHITE, h=24, size=11):
    return (
        rect(x, y - h + 6, w, h, color, rx=12)
        + text(x + w / 2, y - 1, label, size, fg, 600, "middle")
    )


def card(x, y, w, h, colour, title, lines, title_size=15, body_size=10.8):
    p = [rect(x, y, w, h, colour[1], colour[2], rx=12)]
    p.append(text(x + 14, y + 26, title, title_size, colour[3], 700))
    for i, item in enumerate(lines):
        yy = y + 52 + i * 20
        p.append(dot(x + 18, yy - 4, 2.6, colour[0]))
        p.append(text(x + 30, yy, item, body_size, BODY, 400))
    return "".join(p)


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 570
    p = [header(w, h, "三笔开发负担，把 RSI 推上台面",
                "训练、反馈、部署都在变贵；RSI 想接管的，是其中一部分协调工作")]

    cards = [
        (18, BLUE, "训练", "2.8T / 2.4T", [
            "Kimi K3：2.8T 参数",
            "Qwen3.8-Max：2.4T 参数",
            "GDPval：9,240 专家小时",
            "GPT-5.6 Sol：数百个实验",
        ]),
        (260, ORANGE, "反馈", ">10%", [
            "DeepSeek-V3.2 后训练",
            "算力超过预训练 10%",
            "AIMO-2：320 万条长推理",
            "另有 170 万条工具解",
        ]),
        (502, TEAL, "部署", "4× / 15×", [
            "agentic token 约 4×",
            "多 agent 约 15×",
            "FBDetect：每周数千回归",
            "诊断一个约 10 人时",
        ]),
    ]
    for x, colour, title, big, bullets in cards:
        p.append(rect(x, 105, 230, 320, colour[1], colour[2], rx=14))
        p.append(text(x + 115, 140, title, 17, colour[3], 700, "middle"))
        p.append(text(x + 115, 188, big, 26, colour[0], 700, "middle"))
        p.append(line(x + 20, 210, x + 210, 210, colour[2], 1))
        for i, b in enumerate(bullets):
            yy = 244 + i * 42
            p.append(dot(x + 24, yy - 4, 3.2, colour[0]))
            p.append(text(x + 36, yy, b, 11.5, BODY, 400))

    p.append(rect(40, 450, 670, 58, "#f8fafc", "#e2e8f0", rx=12))
    p.append(text(375, 474, "改进仍是“人协调的一连串昂贵干预”", 14, INK, 700, "middle"))
    p.append(text(375, 496, "RSI 的问题：哪些协调可以变成系统自己的能力？", 11.5, MUTED, 400, "middle"))
    p.append(footer("数据来源：论文 §1.1；数字均为论文转述的公开材料", 548))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 660
    p = [header(w, h, "2026 年能力前沿：HCI 与剩余空间",
                "深色为 2026 年 HCI；浅色为论文的示意延伸 R_d，不是预测")]

    rows = [
        ("网络安全 agent*", 91.9, 98.2),
        ("高等数学", 86.4, 97.0),
        ("研究生级科学", 85.8, 96.9),
        ("广博知识", 77.2, 95.0),
        ("法律推理", 64.5, 92.2),
        ("多模态推理", 62.2, 91.7),
        ("前沿学术广度", 60.4, 91.3),
        ("搜索 / 终端 agent", 56.8, 90.5),
        ("软件工程", 52.6, 89.6),
        ("工具 agent", 39.9, 86.8),
    ]

    x0, scale = 208, 4.35
    y0, step, bh = 122, 47, 22
    # grid lines
    for tick in (0, 25, 50, 75, 100):
        x = x0 + tick * scale
        p.append(line(x, 108, x, 588, GRID, 1))
        p.append(text(x, 602, str(tick), 9.5, MUTED, 400, "middle"))

    for i, (label, cur, ext) in enumerate(rows):
        y = y0 + i * step
        p.append(text(x0 - 12, y + 15, label, 11.2, BODY, 400, "end"))
        p.append(rect(x0, y, cur * scale, bh, BLUE[0], rx=3))
        p.append(rect(x0 + cur * scale, y, (ext - cur) * scale, bh, BLUE[2], rx=3, dashed=True))
        p.append(text(x0 + cur * scale - 4, y + 15, f"{cur:.1f}", 10, WHITE, 700, "end"))
        p.append(text(x0 + ext * scale + 5, y + 15, f"{ext:.1f}", 9.3, BLUE[3], 400))

    p.append(text(375, 632, "* 网络安全后续观测使用了不同的任务子集或 pass@1 聚合，图中以虚线表示口径变化。", 9.3, MUTED, 400, "middle"))
    p.append(footer("原图：论文 Figure 3；数值：§2.1。HCI=0 表示进入年份前沿，100 表示满分。", 650))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 590
    p = [header(w, h, "一个改进闭环的九个部件",
                "把“改进”拆成经验、改进器、候选、验证、保留、继承，才能问对问题")]

    p.append(rect(28, 102, 694, 342, "#f8fafc", "#cbd5e1", rx=14, dashed=True))
    p.append(text(42, 124, "AI 系统边界", 10.5, MUTED, 600))

    boxes = [
        (56, 150, BLUE, "经验", "来自交互/失败/评审"),
        (290, 150, PURPLE, "改进器 + 策略", "决定去哪搜、怎么生成"),
        (524, 150, ORANGE, "候选改动", "当前轮的直接目标"),
        (524, 338, TEAL, "验证器", "测试/奖励/评审/约束"),
        (290, 338, GREEN, "被接受的改进", "通过接受规则"),
        (56, 338, RED, "系统状态 / 后继", "被下一轮继承"),
    ]
    for x, y, colour, title, sub in boxes:
        p.append(rect(x, y, 170, 66, colour[1], colour[2], rx=10))
        p.append(text(x + 85, y + 27, title, 13.5, colour[3], 700, "middle"))
        p.append(text(x + 85, y + 49, sub, 9.6, BODY, 400, "middle"))

    # arrows
    p.append(line(226, 183, 282, 183, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(254, 174, "提出", 9.2, MUTED, 400, "middle"))
    p.append(line(460, 183, 516, 183, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(488, 174, "实例化", 9.2, MUTED, 400, "middle"))
    p.append(line(609, 220, 609, 332, TEAL[0], 2, marker="arrow-teal"))
    p.append(text(620, 280, "评估", 9.2, MUTED, 400))
    p.append(line(516, 371, 468, 371, GREEN[0], 2, marker="arrow-green"))
    p.append(text(492, 362, "保留", 9.2, MUTED, 400, "middle"))
    p.append(line(282, 371, 234, 371, RED[0], 2, marker="arrow-red"))
    p.append(text(258, 362, "继承", 9.2, MUTED, 400, "middle"))
    p.append(line(141, 330, 141, 222, RED[0], 2, marker="arrow-red"))
    p.append(text(152, 280, "下一轮", 9.2, MUTED, 400))

    p.append(rect(40, 468, 670, 58, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 490, "三个问题：闭环在哪闭合？改了什么、继承了什么？哪些决定仍在外？", 12.5, BLUE[3], 700, "middle"))
    p.append(text(375, 512, "只有“候选变好”不叫 RSI；要看到改动回到系统，并影响下一轮。", 10.5, MUTED, 400, "middle"))
    p.append(footer("依据：论文 §2.2.1 的九个部件与三个跨层问题", 558))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 720
    p = [header(w, h, "从 B0 到 L5：自主性阶梯",
                "B0 只改输出；L1–L5 逐步把改进决定交给 AI，但人类仍保留目标与验收")]

    rows = [
        ("B0", GRAY, "当前输出怎么改", "无（不保留）", "目标、流程、验收"),
        ("L1", BLUE, "执行规定流程", "产物 / 系统状态", "目标、流程、验收"),
        ("L2", PURPLE, "试哪个改进干预", "被接受的修订", "目标、评测、验收"),
        ("L3", TEAL, "下一轮学什么经验", "学习后的状态/技能", "目标、评测、学习规则"),
        ("L4", ORANGE, "哪些部署经验留下", "记忆/技能/harness", "目标、访问边界、发布权"),
        ("L5", RED, "怎么改改进机制", "改进器/评估器/策略", "使命、保护评测、资源权"),
    ]

    y0, rh, gap = 112, 82, 8
    for i, (level, colour, ai, keep, human) in enumerate(rows):
        y = y0 + i * (rh + gap)
        p.append(rect(24, y, 702, rh, colour[1], colour[2], rx=10))
        # level badge
        p.append(rect(36, y + 16, 58, 50, colour[0], rx=8))
        p.append(text(65, y + 48, level, 19, WHITE, 700, "middle"))
        # AI decides
        p.append(text(112, y + 26, "AI 决定", 9.2, MUTED, 600))
        p.append(text(112, y + 48, ai, 12.5, colour[3], 700))
        # retained
        p.append(text(352, y + 26, "保留 / 继承", 9.2, MUTED, 600))
        p.append(text(352, y + 48, keep, 12.0, BODY, 600))
        # human
        p.append(text(540, y + 26, "人类保留", 9.2, MUTED, 600))
        p.append(text(540, y + 48, human, 11.2, BODY, 400))

    p.append(rect(40, 652, 670, 32, "#f8fafc", "#e2e8f0", rx=8))
    p.append(text(375, 673, "证据强度：L1–L2 广；L3–L4 依赖场景；L5 仍是有界原型。自主性↑ ≠ 改进质量↑", 10.8, INK, 600, "middle"))
    p.append(footer("依据：论文 §1.4、§3.7、Table 2；五级台阶不含 B0 参照级", 710))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 600
    p = [header(w, h, "L1：AI 执行人类写好的改进流程",
                "流程、目标、验收由人定；AI 把流程跑完，并把产物写回系统状态")]

    items = [
        (BLUE, "数据", "清洗 / 过滤 / 合成", "质量标准与流程"),
        (TEAL, "训练方法", "改训练信号 / 诊断", "诊断标准与更新规则"),
        (ORANGE, "训练平台", "性能优化 / 故障恢复", "优化与调试流程"),
        (PURPLE, "评测与安全", "按 rubric 规模化评分", "标准、阈值、风险口径"),
        (RED, "部署优化", "转换 / 量化 / 验证", "目标平台与约束"),
        (GREEN, "应用系统", "集成 / 实现 / 测试", "需求、架构、CI 规则"),
    ]
    for i, (colour, title, ai, human) in enumerate(items):
        col, row = i % 3, i // 3
        x = 20 + col * 245
        y = 112 + row * 198
        p.append(rect(x, y, 222, 176, colour[1], colour[2], rx=12))
        p.append(text(x + 14, y + 28, title, 15, colour[3], 700))
        p.append(text(x + 14, y + 58, "AI 执行", 9.2, MUTED, 600))
        p.append(text(x + 14, y + 78, ai, 11.2, BODY, 400))
        p.append(line(x + 14, y + 94, x + 208, y + 94, colour[2], 1))
        p.append(text(x + 14, y + 116, "人类固定", 9.2, MUTED, 600))
        p.append(text(x + 14, y + 136, human, 11.2, BODY, 400))
        p.append(text(x + 14, y + 160, "产物进入下游", 9.4, colour[0], 600))

    p.append(rect(40, 520, 670, 48, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 540, "评估两件事：执行可靠性 + 持久化安全", 12.5, INK, 700, "middle"))
    p.append(text(375, 560, "边界：流程覆盖不到的情况，L1 不能自己改流程。", 10.5, MUTED, 400, "middle"))
    p.append(footer("代表系统：FineWeb-Edu、EDIT、Meta NCCL Debugging、HealthBench、AIPC 等", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 620
    p = [header(w, h, "L2：AI 决定“下一步改什么”",
                "目标、评测、验收仍固定；AI 基于证据诊断，并选择下一个干预")]

    nodes = [
        (24, "观察表现"), (162, "诊断"), (300, "选择干预"),
        (438, "实例化/测试"), (576, "保留/回滚"),
    ]
    for x, label in nodes:
        p.append(rect(x, 112, 126, 54, BLUE[1], BLUE[2], rx=10))
        p.append(text(x + 63, 145, label, 11.8, BLUE[3], 700, "middle"))
    for i in range(len(nodes) - 1):
        x1 = nodes[i][0] + 126
        p.append(line(x1, 139, nodes[i + 1][0] - 6, 139, BLUE[0], 1.8, marker="arrow-blue"))
    # return arrow
    p.append(polyline([(639, 170), (639, 200), (87, 200), (87, 172)], BLUE[0], 1.8, marker="arrow-blue"))
    p.append(text(363, 216, "新一轮", 9.2, MUTED, 400, "middle"))

    p.append(rect(22, 244, 706, 30, "#f8fafc", "#e2e8f0", rx=8, dashed=True))
    p.append(text(375, 264, "外部固定：目标 / 任务边界 / 评测标准 / 验收规则", 10.8, MUTED, 600, "middle"))

    items = [
        (30, PURPLE, "提示词", ["GEPA：轨迹反思 + Pareto", "MPO：多模态提示", "C-Evolve：共识演化"]),
        (265, TEAL, "Agent / Harness", ["Agent Optimizer：重写指令", "ADAS：meta-agent 建 archive", "AFlow：MCTS 搜 workflow"]),
        (500, ORANGE, "模型 / 训练", ["AutoKernel：profile→rewrite", "AgentNAS：LLM 生成搜索空间", "autoresearch：改训练程序"]),
    ]
    for x, colour, title, lines in items:
        p.append(rect(x, 300, 220, 200, colour[1], colour[2], rx=12))
        p.append(text(x + 14, 330, title, 14.5, colour[3], 700))
        for i, item in enumerate(lines):
            p.append(dot(x + 18, 358 + i * 42, 3, colour[0]))
            p.append(text(x + 30, 363 + i * 42, item, 10.5, BODY, 400))

    p.append(rect(40, 528, 670, 46, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 548, "瓶颈从“执行改动”变成“搜索改动”", 12.5, BLUE[3], 700, "middle"))
    p.append(text(375, 567, "风险：基准过拟合、搜索算力混淆、评测器与提出者共享盲区。", 10.2, MUTED, 400, "middle"))
    p.append(footer("依据：论文 §3.3、Table 4；Dropbox 用 GEPA 重写相关性 judge 的提示词", 602))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 640
    p = [header(w, h, "L3：AI 决定“下一轮学什么”",
                "定义性特征是学习者条件化：当前能力与失败，塑造下一轮经验获取")]

    # pipeline row 1
    p.append(rect(26, 108, 150, 56, TEAL[1], TEAL[2], rx=10))
    p.append(text(101, 141, "学习者状态", 12.2, TEAL[3], 700, "middle"))
    p.append(rect(220, 108, 160, 56, BLUE[1], BLUE[2], rx=10))
    p.append(text(300, 141, "选择/生成经验", 12.2, BLUE[3], 700, "middle"))
    p.append(rect(424, 108, 150, 56, PURPLE[1], PURPLE[2], rx=10))
    p.append(text(499, 141, "获取经验", 12.2, PURPLE[3], 700, "middle"))
    p.append(rect(618, 108, 106, 56, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(671, 141, "学习/验证", 11.5, ORANGE[3], 700, "middle"))

    p.append(line(176, 136, 212, 136, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(line(380, 136, 416, 136, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(574, 136, 610, 136, PURPLE[0], 1.8, marker="arrow-purple"))
    # down and back
    p.append(line(671, 164, 671, 210, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(671, 210, 499, 210, ORANGE[0], 1.8))
    p.append(rect(424, 238, 150, 56, GREEN[1], GREEN[2], rx=10))
    p.append(text(499, 271, "更新持久状态", 12.2, GREEN[3], 700, "middle"))
    p.append(line(499, 210, 499, 238, ORANGE[0], 1.8))
    p.append(line(424, 266, 101, 266, GREEN[0], 1.8))
    p.append(line(101, 266, 101, 172, GREEN[0], 1.8, marker="arrow-green"))
    p.append(text(270, 284, "学习改变下一轮经验获取", 9.8, GREEN[3], 600, "middle"))

    # two patterns
    left = (30, 320, 335, 210, TEAL, "自适应任务生成 / 自博弈", [
        "SSP：proposer 奖励随 solver 变",
        "AZR：可学习性奖励 + 代码执行",
        "R-Zero：答案一致性当难度代理",
        "STP / PSV：形式化验证 + 难度分层",
    ])
    right = (385, 320, 335, 210, BLUE, "环境交互中的自主练习", [
        "Voyager：状态/历史 → 新目标 + 技能库",
        "SIMA 2：reward model 评估 → 任务设定",
        "SEAgent：轨迹判断 → 软件指南 → 新任务",
        "持久化在外部状态，不一定要改参数",
    ])
    for x, y, ww, hh, colour, title, lines in (left, right):
        p.append(rect(x, y, ww, hh, colour[1], colour[2], rx=12))
        p.append(text(x + 14, y + 28, title, 13.5, colour[3], 700))
        for i, item in enumerate(lines):
            p.append(dot(x + 18, y + 58 + i * 34, 3, colour[0]))
            p.append(text(x + 30, y + 63 + i * 34, item, 10.2, BODY, 400))

    p.append(rect(40, 552, 670, 46, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(375, 572, "自主性 = 学习者反馈改变下一轮经验议程", 12.2, ORANGE[3], 700, "middle"))
    p.append(text(375, 591, "风险：experience corruption——错误难度代理、失真 judge、持久错误记忆。", 10.0, MUTED, 400, "middle"))
    p.append(footer("依据：论文 §3.4、Table 5；自动化数据管线本身不等于经验自主", 622))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 660
    p = [header(w, h, "L4：AI 决定“哪些部署经验该留下”",
                "把部署交互变成持久改动；目标、访问边界、受保护评测、发布权仍在外")]

    # top loop
    p.append(rect(40, 104, 150, 54, ORANGE[1], ORANGE[2], rx=10))
    p.append(text(115, 136, "部署交互", 12.2, ORANGE[3], 700, "middle"))
    p.append(rect(250, 104, 250, 54, BLUE[1], BLUE[2], rx=10))
    p.append(text(375, 136, "三个持久化机制", 12.2, BLUE[3], 700, "middle"))
    p.append(rect(560, 104, 150, 54, GREEN[1], GREEN[2], rx=10))
    p.append(text(635, 136, "持久状态", 12.2, GREEN[3], 700, "middle"))
    p.append(line(190, 131, 242, 131, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(line(500, 131, 552, 131, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(polyline([(635, 158), (635, 188), (115, 188), (115, 160)], GREEN[0], 1.8, marker="arrow-green"))
    p.append(text(375, 204, "后续任务复用 → 收集新反馈", 9.4, MUTED, 400, "middle"))

    items = [
        (28, PURPLE, "轨迹蒸馏", [
            "Dynamic Cheatsheet：演化笔记",
            "ReasoningBank：judge 后蒸馏策略",
            "Trace2Skill：技能文档",
            "Metis：文本计划 → 可调用代码",
        ]),
        (264, TEAL, "迭代修订", [
            "DecoEvo：solver + rubric 解耦",
            "HarnessDev：隐藏任务回放",
            "ASPIRE：分数不升就回滚",
            "S3Gym：分离经验通道",
        ]),
        (500, ORANGE, "选择性保留", [
            "HDSO：配对 control/treatment",
            "Library Drift：退休 + 容量上限",
            "Tax AI：PR + 回归 + 人工评审",
            "Rethinking Skill：过滤技能编辑",
        ]),
    ]
    for x, colour, title, lines in items:
        p.append(rect(x, 226, 222, 190, colour[1], colour[2], rx=12))
        p.append(text(x + 14, 254, title, 14, colour[3], 700))
        for i, item in enumerate(lines):
            p.append(dot(x + 18, 282 + i * 32, 2.8, colour[0]))
            p.append(text(x + 30, 287 + i * 32, item, 10.0, BODY, 400))

    p.append(rect(40, 440, 670, 44, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(375, 460, "持久状态：记忆 / 技能 / harness / 代码 / 模型参数", 12.2, GREEN[3], 700, "middle"))
    p.append(text(375, 477, "人类 gate：目标、访问边界、受保护评测、重大发布的最终权限", 9.8, MUTED, 400, "middle"))

    p.append(rect(40, 502, 670, 92, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(56, 524, "L4 的典型失败：persistent update failure", 11.8, RED[3], 700))
    p.append(text(56, 546, "从噪声里推错教训  ·  把正确教训用错范围  ·  相关 artifact 没被激活", 10.2, BODY, 400))
    p.append(text(56, 566, "激活了但没被忠实执行  ·  新行为牺牲旧能力  ·  改动很久之后才暴露问题", 10.2, BODY, 400))
    p.append(text(56, 584, "所以：更新质量、激活、忠实使用、下游收益要分开测。", 10.2, RED[3], 600))
    p.append(footer("依据：论文 §3.5、Table 6；Harness Updating Is Not Harness Benefit（Lin 等，2026）", 640))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 650
    p = [header(w, h, "L5：AI 开始改“改进改进的方法”",
                "可编辑对象是 improver、evaluator 或 research policy；关键是递归继承")]

    # two panels
    p.append(rect(30, 104, 330, 196, BLUE[1], BLUE[2], rx=12))
    p.append(text(46, 132, "结构 L5", 15, BLUE[3], 700))
    p.append(text(46, 158, "修订后的机制被继承，", 11.2, BODY, 400))
    p.append(text(46, 178, "并在后续轮次被真正调用。", 11.2, BODY, 400))
    p.append(text(46, 208, "证明“闭环接上了”", 11.2, BLUE[0], 700))
    p.append(text(46, 238, "例：STOP、Gödel Agent、", 10.5, MUTED, 400))
    p.append(text(46, 258, "DGM、HyperAgents", 10.5, MUTED, 400))
    p.append(text(46, 282, "但任务分数涨 ≠ 改进流程更好", 9.8, RED[0], 600))

    p.append(rect(390, 104, 330, 196, GREEN[1], GREEN[2], rx=12))
    p.append(text(406, 132, "有效 L5", 15, GREEN[3], 700))
    p.append(text(406, 158, "在匹配预算和独立评测下，", 11.2, BODY, 400))
    p.append(text(406, 178, "修订后的机制产生更好的后继。", 11.2, BODY, 400))
    p.append(text(406, 208, "证明“接上之后真的更好”", 11.2, GREEN[0], 700))
    p.append(text(406, 238, "例：RQGM 的冻结 epoch +", 10.5, MUTED, 400))
    p.append(text(406, 258, "独立 anchor；A-Evolve-Training", 10.5, MUTED, 400))
    p.append(text(406, 282, "但跨代统计显著累积仍未建立", 9.8, RED[0], 600))

    # three editable objects
    items = [
        (30, PURPLE, "搜索 / 改进流程", ["STOP：improver 改自己源码", "Gödel Agent：任务+更新逻辑", "DGM：变体谱系 + archive"]),
        (265, TEAL, "后继评估器", ["RQGM：epoch 内冻结", "独立 anchor 验证替换", "丢弃不兼容的旧分数"]),
        (500, ORANGE, "研究目标与策略", ["A-Evolve-Training：研究政策", "AIRA2 / AAR：实验执行", "AIDE2：研究 harness"]),
    ]
    for x, colour, title, lines in items:
        p.append(rect(x, 328, 220, 186, colour[1], colour[2], rx=12))
        p.append(text(x + 14, 356, title, 13.5, colour[3], 700))
        for i, item in enumerate(lines):
            p.append(dot(x + 18, 384 + i * 38, 2.8, colour[0]))
            p.append(text(x + 30, 389 + i * 38, item, 10.2, BODY, 400))

    p.append(rect(40, 540, 670, 48, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 560, "当前证据支持“有界元改进”", 12.5, INK, 700, "middle"))
    p.append(text(375, 580, "在可比资源下、跨代统计可靠的累积，仍是开放问题。", 10.5, MUTED, 400, "middle"))
    p.append(footer("依据：论文 §3.6、Table 7、Table 8", 630))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 620
    p = [header(w, h, "四个场景，四种反馈制度",
                "同一个改进闭环，在不同领域需要不同的验证策略")]

    cards = [
        (30, 108, GREEN, "S3 软件工程", "反馈便宜、可执行、可回滚", "L2 最强；L3 出现；L5 有界", "测试 ≠ 用户意图、安全、可维护性"),
        (385, 108, BLUE, "S1 科学", "开放、稀疏、延迟、难归因", "L2 最强；少量 L3", "失败可能来自假设、协议或仪器"),
        (30, 328, ORANGE, "S2 具身智能", "经验内生、物理试验贵、难重置", "L2 强；L3 有；L4 多在仿真", "感知/规划/控制/硬件耦合，安全约束"),
        (385, 328, RED, "S4 医疗", "不能随意试错、结果延迟/异质/混杂", "L2 强；少量 L3", "人群/机构依赖，需专家与机构审批"),
    ]
    for x, y, colour, title, feedback, frontier, barrier in cards:
        p.append(rect(x, y, 335, 192, colour[1], colour[2], rx=12))
        p.append(text(x + 16, y + 30, title, 15, colour[3], 700))
        p.append(text(x + 16, y + 58, "反馈特征", 9.2, MUTED, 600))
        p.append(text(x + 16, y + 78, feedback, 10.8, BODY, 400))
        p.append(line(x + 16, y + 92, x + 319, y + 92, colour[2], 1))
        p.append(text(x + 16, y + 114, "当前前沿", 9.2, MUTED, 600))
        p.append(text(x + 16, y + 134, frontier, 10.8, colour[3], 600))
        p.append(text(x + 16, y + 158, "主要障碍", 9.2, MUTED, 600))
        p.append(text(x + 16, y + 178, barrier, 9.6, BODY, 400))

    p.append(rect(40, 548, 670, 44, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(375, 568, "反馈越便宜、越可执行，RSI 推进越快", 12.5, INK, 700, "middle"))
    p.append(text(375, 586, "软件最快，医疗最慢；科学和具身介于两者之间。", 10.5, MUTED, 400, "middle"))
    p.append(footer("依据：论文 §4 与附录 C", 610))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 590
    p = [header(w, h, "工业界的八个样本",
                "这些案例展示“闭环怎么放进生产”，不是“谁最强”的排行榜")]

    items = [
        (BLUE, "Theseus", "环境—数据—模型", "+18.7～39.7pp"),
        (TEAL, "Lark", "企业数据底座", "52%→65%"),
        (ORANGE, "小红书", "双时间尺度", "+7.0%"),
        (PURPLE, "Humanlaya", "质量保障外环", "9.0%→3.7%"),
        (GREEN, "ModelBest", "零人工 AI 工程", "8h 匹配 Megatron"),
        (RED, "腾讯混元 Hyra", "经验银行", "BPB 0.9015"),
        (BLUE, "Agent-Native", "可验证研究基础设施", "93.7% vs 72.4%"),
        (TEAL, "Frontis.AI", "跨任务元改进", "5.25→5.87"),
    ]
    for i, (colour, name, loop, metric) in enumerate(items):
        col, row = i % 4, i // 4
        x = 20 + col * 182
        y = 112 + row * 198
        p.append(rect(x, y, 168, 176, colour[1], colour[2], rx=12))
        p.append(text(x + 14, y + 30, name, 13.5, colour[3], 700))
        p.append(text(x + 14, y + 56, loop, 10.2, BODY, 400))
        p.append(line(x + 14, y + 72, x + 154, y + 72, colour[2], 1))
        p.append(text(x + 14, y + 106, "关键数字", 9.0, MUTED, 600))
        p.append(text(x + 14, y + 132, metric, 12.0, colour[0], 700))
        p.append(text(x + 14, y + 158, "公司报告", 8.8, MUTED, 400))

    p.append(rect(40, 530, 670, 40, "#fef2f2", "#fca5a5", rx=9))
    p.append(text(375, 555, "口径提醒：数字均为论文转述的公司报告，不是独立复现。", 11.0, RED[3], 600, "middle"))
    p.append(footer("依据：论文 §5；完整公司景观见附录 B 的 72 家公司/团队", 580))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 640
    p = [header(w, h, "怎么证明“真的在自我改进”",
                "六维指标 + 三条审计；结构递归不等于有效递归")]

    dims = [
        ("适应性", "增益 / 轨迹 / 到目标时间"),
        ("保留", "replay loss / 旧任务保持"),
        ("迁移", "域内与跨域 held-out 增益"),
        ("效率", "token / 时间 / 每个验证增益"),
        ("稳定性", "有害更新 / 最大临时下降"),
        ("元递归", "机制复用 / 后继质量"),
    ]
    for i, (name, measure) in enumerate(dims):
        y = 112 + i * 58
        p.append(rect(30, y, 410, 48, BLUE[1], BLUE[2], rx=9))
        p.append(text(46, y + 20, name, 11.8, BLUE[3], 700))
        p.append(text(46, y + 38, measure, 9.6, BODY, 400))

    audit = [
        (TEAL, "机制审计", "改了什么？证据是什么？下一轮真的调用了？"),
        (ORANGE, "预算匹配", "原始/修订机制从可比起点出发，算上评测成本"),
        (PURPLE, "迁移测试", "固定修订后的机制，放到新鲜任务上试"),
    ]
    for i, (colour, title, desc) in enumerate(audit):
        y = 112 + i * 122
        p.append(rect(466, y, 254, 104, colour[1], colour[2], rx=10))
        p.append(text(480, y + 26, title, 12.8, colour[3], 700))
        # wrap desc manually at ~18 chars
        words = desc.split("，")
        for j, part in enumerate(words):
            p.append(text(480, y + 52 + j * 18, part, 9.4, BODY, 400))

    p.append(rect(40, 500, 670, 76, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(56, 524, "结构递归：修订后的机制被继承、被调用。", 11.2, BLUE[3], 600))
    p.append(text(56, 544, "有效递归：在匹配预算和独立评测下，它产生或选择了更好的后继。", 11.2, GREEN[3], 600))
    p.append(text(56, 564, "大多数现有系统只完成了前者。", 10.5, RED[0], 600))
    p.append(footer("依据：论文 §3.6.5、§6；表 8 的六维测量", 620))
    return "".join(p)


FIGS = {
    "fig01-three-burdens": fig01,
    "fig02-hci-2026": fig02,
    "fig03-improvement-loop": fig03,
    "fig04-five-levels": fig04,
    "fig05-l1-pipeline": fig05,
    "fig06-l2-search": fig06,
    "fig07-l3-experience": fig07,
    "fig08-l4-deployment": fig08,
    "fig09-l5-meta": fig09,
    "fig10-four-domains": fig10,
    "fig11-industry-cases": fig11,
    "fig12-evaluation": fig12,
}


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in FIGS.items():
        svg_path = IMG_DIR / f"{name}.svg"
        svg_path.write_text(fn(), encoding="utf-8")
        print(f"wrote {svg_path.name}")


if __name__ == "__main__":
    main()
