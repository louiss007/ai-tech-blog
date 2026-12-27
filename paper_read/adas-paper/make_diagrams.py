#!/usr/bin/env python3
"""Generate the twelve diagrams for the ADAS article.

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
        f'font-weight="{weight}" text-anchor="{anchor}" '
        f'xml:space="preserve">{esc(value)}</text>'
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


def axes(p, x, y, w, h, xmax, ymin, ymax, yticks, xticks=(), ylabel="",
         xlabel="", yfmt="{}", xfmt="{}"):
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
        p.append(text(xx, y + h + 16, xfmt.format(t), 8.4, MUTED, 400, "middle"))
    p.append(line(x, y + h, x + w, y + h, LINE, 1.4))
    p.append(line(x, y, x, y + h, LINE, 1.4))
    if ylabel:
        p.append(text(x + w / 2, y - 10, ylabel, 10, INK, 700, "middle"))
    if xlabel:
        p.append(text(x + w / 2, y + h + 32, xlabel, 8.6, MUTED, 400, "middle"))
    return px, py


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(
        w, h,
        "Agent 设计的四代做法：搜索空间一路扩大到代码",
        "从人手设置到代码空间搜索；ADAS 的定位是把整个 agent 交给 meta agent 用代码表达",
    )]

    rows = [
        (92, GRAY, "① 手工设计（Hand-designed）",
         "人写 prompt、工具与工作流；组件固定，靠论文与经验迭代",
         "代表：Chain-of-Thought、Self-Refine、LLM Debate、Step-back Abstraction"),
        (198, BLUE, "② 提示词优化（Prompt Optimization）",
         "FM 自动改写提示词文本；workflow 与其他组件保持人定",
         "代表：OPRO、PromptBreeder；只动措辞，搜索空间仍限在 prompt 字段"),
        (304, PURPLE, "③ 结构 / 组件搜索（Workflow / Tool Search）",
         "搜索图节点连接、少量可调组件或工作流语言；仍有固定部分",
         "代表：DyLAN、DSPy、GPTSwarm、AgentOptimizer、AutoFlow、ASL"),
        (410, GREEN, "④ ADAS / Meta Agent Search（本文）",
         "整个 agent 用 Python 代码定义；meta agent 读归档、写代码、评估、迭代",
         "prompt、工具调用、控制流、多模块协作都可在同一代码空间里被发现"),
    ]
    for y, color, title, body, examples in rows:
        p.append(rect(40, y, 670, 94, color[1], color[2], rx=9))
        p.append(rect(40, y, 6, 94, color[0], None, rx=3))
        p.append(text(58, y + 26, title, 12.2, color[3], 700))
        p.append(text(58, y + 50, body, 9.8, BODY, 500))
        p.append(text(58, y + 72, examples, 8.8, MUTED, 400))
        if y > 92:
            p.append(line(375, y - 12, 375, y - 3, LINE, 1.6, marker="arrow"))

    p.append(rect(40, 520, 670, 46, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 540, "搜索空间：prompt 词句 → 工作流图 → 完整代码（图灵完备）", 10.4, INK, 700, "middle"))
    p.append(text(375, 557, "越往下，能表达的 agent 设计越多，对评估函数与搜索算法的要求也越高", 9.0, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §1、§2、§5；分类按“搜索空间覆盖哪些组件”划分。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 540
    p = [header(
        w, h,
        "ADAS 的三个组件：搜索空间、搜索算法、评估函数",
        "论文把 ADAS 形式化为一个优化过程；三者合起来定义了“自动设计 agent”",
    )]

    cols = [
        (40, BLUE, "Search Space", "搜索空间",
         "哪些 agent 能被表示？",
         ["例：PromptBreeder 只改 prompt 文本；", "DyLAN 搜节点连接；", "ADAS 选：完整代码空间。"],
         "本文选择：Python 代码"),
        (270, TEAL, "Search Algorithm", "搜索算法",
         "如何在空间里探索？",
         ["需要在探索 / 利用之间权衡；", "例：强化学习、FM 迭代生成；", "本文选择：Meta Agent Search。"],
         "本文选择：Meta Agent Search"),
        (500, ORANGE, "Evaluation Function", "评估函数",
         "什么算好 agent？",
         ["可优化性能、成本、时延、安全；", "例：验证集准确率 / F1；", "本文选择：单目标性能。"],
         "本文选择：验证集性能"),
    ]
    for x, color, en, zh, question, bullets, choice in cols:
        p.append(rect(x, 96, 210, 310, color[1], color[2], rx=10))
        p.append(text(x + 15, 124, en, 11, MUTED, 600))
        p.append(text(x + 15, 150, zh, 17, color[3], 700))
        p.append(text(x + 15, 178, question, 10.4, INK, 600))
        yy = 208
        for b in bullets:
            p.append(text(x + 15, yy, b, 9.2, BODY, 500))
            yy += 22
        p.append(rect(x + 12, 330, 186, 54, WHITE, color[2], rx=7))
        p.append(text(x + 105, 352, "本文的位置", 8.4, MUTED, 400, "middle"))
        p.append(text(x + 105, 372, choice, 9.4, color[3], 700, "middle"))

    p.append(rect(40, 424, 670, 50, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 445, "ADAS = 用搜索算法，在搜索空间中寻找 agent，使其优化评估函数。", 11.2, INK, 700, "middle"))
    p.append(text(375, 464, "本文只优化性能一个目标，且单次只针对一个域搜索；多目标与跨域通用 agent 留给未来。", 8.8, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §2、Figure 2、§6 Future Work。", 522))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 684
    p = [header(
        w, h,
        "Meta Agent Search：读归档 → 写代码 → 自反思 → 评估 → 入档",
        "每一步只生成 1 个新 agent；归档只增不减，下一次设计以全部历史为条件",
    )]

    # archive panel
    p.append(rect(34, 92, 250, 430, "#f8fafc", "#cbd5e1", rx=10))
    p.append(text(50, 118, "归档 A（Archive）", 13, INK, 700))
    p.append(text(50, 138, "初始：7 个基线 agent", 9.0, MUTED, 400))
    p.append(text(50, 154, "每轮追加 agent + 验证分数", 9.0, MUTED, 400))

    archive_items = [
        ("Chain-of-Thought", "baseline", GRAY),
        ("Self-Refine", "baseline", GRAY),
        ("Multi-step Peer Review", "iter 5", BLUE),
        ("Divide and Conquer", "iter 8", BLUE),
        ("Verified Multimodal", "iter 12", BLUE),
        ("Dynamic Role-Playing", "iter 21", GREEN),
    ]
    yy = 174
    for name, tag, color in archive_items:
        p.append(rect(48, yy, 222, 40, WHITE, color[2], rx=6))
        p.append(text(60, yy + 17, name, 9.2, INK, 600))
        p.append(text(60, yy + 32, tag, 8.0, MUTED, 400))
        p.append(dot(252, yy + 20, 4, color[0], WHITE, 1))
        yy += 50
    p.append(text(50, 498, "低分/中间设计也保留：", 8.8, MUTED, 400))
    p.append(text(50, 514, "它们可能是后面组合的踏脚石", 8.8, GREEN[3], 700))

    # steps
    sx, sw = 318, 398
    steps = [
        (92, BLUE, "① 读上下文：领域描述 + 框架代码 + 归档", "prompt 要求观察已有 agent 的洞见与踏脚石，并“THINK OUTSIDE THE BOX”"),
        (198, TEAL, "② 设计并写代码", "输出 JSON：thought（设计理由）、name（agent 名）、code（完整 forward 函数）"),
        (304, PURPLE, "③ 两轮自反思", "检查有趣性 / 实现错误 / 改进；第二轮再对“易错示例”修订代码"),
        (410, ORANGE, "④ 验证集评估", "运行生成代码；若运行报错，带错误信息自反思并重跑，最多 5 次"),
        (516, GREEN, "⑤ 入档并进入下一轮", "把 agent 与验证分数加入归档；重复 N = 25（ARC）/ 30（四域）轮"),
    ]
    for y, color, label, sub in steps:
        p.append(rect(sx, y, sw, 84, color[1], color[2], rx=9))
        p.append(rect(sx, y, 6, 84, color[0], None, rx=3))
        p.append(text(sx + 18, y + 26, label, 11.0, color[3], 700))
        # split long sub into two lines at 38 chars
        if len(sub) > 34:
            cut = sub.rfind("，", 0, 38)
            if cut == -1:
                cut = 34
            p.append(text(sx + 18, y + 49, sub[:cut], 8.8, BODY, 500))
            p.append(text(sx + 18, y + 67, sub[cut:].lstrip("，"), 8.8, BODY, 500))
        else:
            p.append(text(sx + 18, y + 52, sub, 8.8, BODY, 500))
        if y < 516:
            p.append(line(sx + sw / 2, y + 84, sx + sw / 2, y + 96, LINE, 1.6, marker="arrow"))

    # archive -> meta arrow
    p.append(line(284, 140, 314, 120, TEAL[0], 1.6, marker="arrow-teal"))
    p.append(text(288, 102, "取历史", 8.0, TEAL[3], 600))

    # loopback arrow from step5 to step1 on far right
    p.append(polyline([(sx + sw, 558), (738, 558), (738, 134), (sx + sw, 134)],
                      LINE, 1.4, dashed=True, marker="arrow"))

    p.append(rect(34, 614, 682, 36, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 637, "注意：被搜索的是“下游 agent”；负责写代码的 meta agent 本身是固定的（更高阶 ADAS 是未来工作）。", 9.6, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §3、Algorithm 1、Appendix B；图示为算法流程，不是代码执行顺序的逐行翻译。", 672))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 590
    p = [header(
        w, h,
        "Meta Agent 的舞台：不到 100 行的框架",
        "框架封装 FM 调用、提示拼接与信息对象；meta agent 只需要写一个 forward() 函数",
    )]

    blocks = [
        (96, BLUE, "Info（namedtuple）",
         ["字段：name / author / content / iteration_idx", "把任务、FM 输出、反馈、工具结果统一成可拼接对象", "FM_Module 会自动把 Info 列表拼成结构化 prompt"]),
        (226, TEAL, "FM_Module",
         ["属性：output_fields / name / role / model / temperature", "generate_prompt()：生成 system + user prompt", "query() / __call__()：调用 FM 并返回若干 Info"]),
        (356, PURPLE, "AgentSystem.forward(taskInfo)",
         ["唯一需要 meta agent 实现的方法", "输入 taskInfo，返回 Info 或字符串", "示例实现：自反思（Self-Refine）循环"]),
    ]
    for y, color, title, rows in blocks:
        p.append(rect(34, y, 322, 112, color[1], color[2], rx=9))
        p.append(rect(34, y, 6, 112, color[0], None, rx=3))
        p.append(text(52, y + 25, title, 11.6, color[3], 700))
        yy = y + 49
        for row in rows:
            p.append(text(52, yy, "• " + row, 8.8, BODY, 500))
            yy += 19

    # code panel
    p.append(rect(376, 96, 340, 372, "#272822", None, rx=10))
    p.append(text(392, 122, "forward() 示例（Self-Refine 简化版）", 9.6, "#f8f8f2", 700))
    code = [
        "def forward(self, taskInfo):",
        "    cot = FM_Module(",
        "        ['thinking', 'answer'], 'Chain-of-Thought')",
        "    critic = FM_Module(",
        "        ['feedback', 'correct'], 'Critic')",
        "    thinking, answer = cot(",
        "        [taskInfo], 'Please think step by step...')",
        "    for i in range(5):",
        "        feedback, correct = critic(",
        "            [taskInfo, thinking, answer],",
        "            'Review the answer...')",
        "        if correct.content == 'True':",
        "            break",
        "        thinking, answer = cot(",
        "            [taskInfo, thinking, answer, feedback],",
        "            'Reflect on previous attempts...')",
        "    return answer",
    ]
    yy = 148
    for row in code:
        color = "#a6e22e" if row.strip().startswith(("def", "for", "if", "break", "return")) else "#f8f8f2"
        p.append(text(392, yy, row, 8.4, color, 400))
        yy += 18

    p.append(rect(34, 488, 682, 54, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 510, "为什么给框架而不是空白？提供 FM API / 工具等基础函数，避免重复造轮子；", 9.6, BODY, 500, "middle"))
    p.append(text(375, 529, "类比 FunSearch：只要求搜索算法写核心函数，不要求从零实现整个系统。", 9.6, BODY, 500, "middle"))

    p.append(footer("来源：论文 §3、Appendix C（Code 1–2）；代码为原文框架的精简示意，不是逐字抄录。", 576))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 620
    p = [header(
        w, h,
        "ARC 上的搜索轨迹：从 6.7% 到 13.7%",
        "按 Figure 3a 读图近似；纵轴为 held-out test 准确率（GPT-3.5），5 次评估中位数",
    )]

    px, py = axes(p, 78, 155, 590, 250, 25, 4, 14.5,
                  [4, 6, 8, 10, 12, 14],
                  [0, 5, 10, 15, 20, 25],
                  ylabel="Held-out Test Accuracy (%)", xlabel="Iteration")

    baselines = [
        ("COT 6.0", 6.0, GRAY[0]),
        ("COT-SC 8.0", 8.0, GREEN[0]),
        ("Self-Refine 6.7", 6.7, ORANGE[0]),
        ("LLM Debate 4.0", 4.0, PINK[0]),
        ("Quality-Diversity 7.0", 7.0, PURPLE[0]),
    ]
    for label, value, color in baselines:
        p.append(line(px(0), py(value), px(25), py(value), color, 1.3, dashed=True))

    # meta agent search step-ish curve (approximate reading of Figure 3a)
    data = [(0, 6.7), (3, 11.7), (5, 12.3), (11, 12.3), (12, 12.3),
            (14, 12.7), (18, 12.7), (25, 13.7)]
    pts = []
    for i, (iv, val) in enumerate(data):
        if i > 0:
            pts.append((px(iv), py(data[i - 1][1])))
        pts.append((px(iv), py(val)))
    p.append(polyline(pts, BLUE[0], 2.4))
    for iv, val in data:
        p.append(dot(px(iv), py(val), 3.4, BLUE[0], WHITE, 1.2))
    p.append(text(px(25) + 6, py(13.7) + 3, "13.7", 8.8, BLUE[3], 700))

    # annotation boxes: (anchor point, box x, box y, width, line 1, line 2)
    ann = [
        (px(3), py(11.7), 66, 82, 148, "it 3：多 COT 生成 →", "精炼 → 集成（关键踏脚石）"),
        (px(5), py(12.3), 205, 110, 120, "it 5：引入多样反馈", ""),
        (px(11), py(12.3), 330, 82, 148, "it 11 / 12：", "专家特质 + 类人反馈"),
        (px(14), py(12.7), 420, 110, 144, "it 14：放大", "前一步想法"),
        (px(25), py(13.7), 520, 82, 146, "最终：多评审 + 集成", "13.7% > 最强基线 8.0%"),
    ]
    for (ax_, ay_, bx, by, bw, l1, l2) in ann:
        p.append(line(ax_, ay_ - 4, bx + bw * 0.5, by + (28 if l2 else 14), LINE, 1.0, dashed=True))
        p.append(rect(bx - 4, by - 12, bw, 34 if l2 else 22, "#ffffff", None, rx=4, opacity=0.94))
        p.append(text(bx, by, l1, 7.8, INK, 600))
        if l2:
            p.append(text(bx, by + 13, l2, 7.8, MUTED, 500))

    # legend below x-axis label
    legend = baselines + [("Meta Agent Search（实线）", None, BLUE[0])]
    lx, ly = 86, 470
    for i, (label, value, color) in enumerate(legend):
        col = i % 3
        row = i // 3
        xx = lx + col * 190
        yy = ly + row * 19
        p.append(line(xx, yy - 3, xx + 18, yy - 3, color, 1.8,
                      dashed=value is not None))
        p.append(text(xx + 23, yy, label, 8.0, BODY, 500))

    p.append(rect(60, 512, 630, 44, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 530, "五个强人工 agent 的虚线都低于搜索曲线：多 COT、精炼、集成、专家反馈被重新组合成一个更复杂的 agent。", 8.8, BODY, 500, "middle"))
    p.append(text(375, 547, "轨迹与标注为按图读近似；关键迭代编号取自论文正文，终值与 Table 3 一致。", 8.4, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §4.1、Figure 3a、Table 3、Appendix D。", 600))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 630
    p = [header(
        w, h,
        "ARC 最佳发现 agent：Structured Feedback and Ensemble Agent",
        "5 个候选 COT → 三类反馈 → 3 轮精炼 → Top-3 集成（附录 D 代码）",
    )]

    # Row 1: initial
    p.append(rect(40, 96, 104, 96, BLUE[1], BLUE[2], rx=9))
    p.append(text(92, 128, "Task", 12, BLUE[3], 700, "middle"))
    p.append(text(92, 148, "ARC 网格", 9, MUTED, 400, "middle"))
    p.append(text(92, 166, "3 个示例 + 测试", 8.4, MUTED, 400, "middle"))

    p.append(rect(170, 96, 150, 96, TEAL[1], TEAL[2], rx=9))
    p.append(text(245, 122, "5 × Initial COT", 10.6, TEAL[3], 700, "middle"))
    p.append(text(245, 143, "写代码给变换规则", 8.6, BODY, 400, "middle"))
    p.append(text(245, 160, "temperature = 0.8", 8.4, MUTED, 400, "middle"))
    p.append(text(245, 177, "保留至少过 1 个示例者", 8.4, MUTED, 400, "middle"))

    p.append(rect(346, 96, 164, 96, ORANGE[1], ORANGE[2], rx=9))
    p.append(text(428, 122, "反馈汇集", 10.6, ORANGE[3], 700, "middle"))
    p.append(text(428, 143, "① 代码执行反馈", 8.6, BODY, 400, "middle"))
    p.append(text(428, 160, "② 类人反馈（启发式）", 8.6, BODY, 400, "middle"))
    p.append(text(428, 177, "③ 3 位专家：效率/可读/简洁", 8.2, BODY, 400, "middle"))

    p.append(rect(536, 96, 174, 96, PURPLE[1], PURPLE[2], rx=9))
    p.append(text(623, 122, "结构化反馈", 10.6, PURPLE[3], 700, "middle"))
    p.append(text(623, 143, "拼接所有反馈文本", 8.6, BODY, 400, "middle"))
    p.append(text(623, 160, "交给精炼模块", 8.6, BODY, 400, "middle"))
    p.append(text(623, 177, "（实现：去重后的词集合）", 8.2, MUTED, 400, "middle"))

    for x1, x2 in ((144, 166), (320, 342), (510, 532)):
        p.append(line(x1, 144, x2, 144, LINE, 1.8, marker="arrow"))

    # Row 2: refinement
    p.append(rect(40, 228, 670, 92, GREEN[1], GREEN[2], rx=9))
    p.append(text(58, 254, "Refinement Module（最多 3 轮）", 11, GREEN[3], 700))
    p.append(text(58, 276, "用结构化反馈精炼代码 → 重新在示例上运行 → 更新 correct_count（通过示例数）", 9.0, BODY, 500))
    p.append(text(58, 297, "每轮保留能通过至少 1 个示例的代码；最终按 correct_count 排序取 Top-3", 9.0, BODY, 500))

    # Row 3: final
    p.append(rect(40, 352, 670, 96, BLUE[1], BLUE[2], rx=9))
    p.append(text(58, 378, "Final Decision Module（temperature = 0.1）", 11, BLUE[3], 700))
    p.append(text(58, 400, "输入：任务 + Top-3 的 thinking / code / feedback → 生成最终代码", 9.0, BODY, 500))
    p.append(text(58, 421, "对测试网格运行最终代码 → 预测输出网格 → Exact Match 计分", 9.0, BODY, 500))

    p.append(rect(40, 478, 670, 78, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(58, 502, "读代码时值得注意的两点", 10.4, INK, 700))
    p.append(text(58, 523, "• “结构化反馈”在附录 D 的代码里是 ' '.join(set(combined_feedback.split()))：按空格切词后集合去重，顺序会丢。", 8.6, BODY, 500))
    p.append(text(58, 541, "• 这个设计不是一次想到的：多 COT 集成、多样反馈、专家评审、类人反馈分别出现在前几轮迭代中。", 8.6, BODY, 500))

    p.append(footer("来源：论文 Figure 3b、Appendix D Code 3；流程按 forward() 代码整理。", 598))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 680
    p = [header(
        w, h,
        "四个域的主结果：每个域都超过最强人工设计与提示词优化",
        "纵轴：DROP 为 F1，其余为准确率 (%)；数值来自 Table 1，误差条为 95% bootstrap CI（略）",
    )]

    panels = [
        (44, 92, "Reading Comprehension（DROP）", "F1", 50, 85, [50, 60, 70, 80],
         [("最强人工设计", 65.8, GRAY), ("OPRO（提示词优化）", 69.1, ORANGE), ("Meta Agent Search", 79.4, BLUE)]),
        (388, 92, "Math（MGSM）", "Accuracy (%)", 20, 60, [20, 30, 40, 50, 60],
         [("最强人工设计", 39.0, GRAY), ("OPRO", 30.6, ORANGE), ("Meta Agent Search", 53.4, BLUE)]),
        (44, 346, "Multi-task（MMLU）", "Accuracy (%)", 60, 73, [60, 64, 68, 72],
         [("最强人工设计", 65.9, GRAY), ("OPRO", 67.6, ORANGE), ("Meta Agent Search", 69.6, BLUE)]),
        (388, 346, "Science（GPQA）", "Accuracy (%)", 25, 38, [25, 29, 33, 37],
         [("最强人工设计", 31.6, GRAY), ("OPRO", 32.9, ORANGE), ("Meta Agent Search", 34.6, BLUE)]),
    ]
    for x, y, title, ylabel, ymin, ymax, ticks, bars in panels:
        p.append(rect(x, y, 318, 232, "#f8fafc", "#e2e8f0", rx=9))
        p.append(text(x + 14, y + 24, title, 11.2, INK, 700))
        px, py = axes(p, x + 52, y + 46, 238, 130, 3, ymin, ymax, ticks, ylabel="")
        p.append(text(x + 52 + 119, y + 36, ylabel, 8.4, MUTED, 500, "middle"))
        base = bars[0][1]
        for i, (label, value, color) in enumerate(bars):
            bx = x + 64 + i * 78
            bw = 48
            top = py(value)
            p.append(rect(bx, top, bw, y + 176 - top, color[0], None, rx=3))
            p.append(text(bx + bw / 2, top - 6, f"{value:.1f}", 9.0, color[3], 700, "middle"))
            if i > 0:
                delta = value - base
                p.append(text(bx + bw / 2, top - 19, f"{delta:+.1f}", 7.8,
                              GREEN[3] if delta >= 0 else RED[3], 600, "middle"))
        for i, (_, _, color) in enumerate(bars):
            bx = x + 64 + i * 78
            p.append(rect(bx, y + 196, 42, 8, color[0], None, rx=2))
            lab = ["人工最强", "OPRO", "本文"][i]
            p.append(text(bx + 21, y + 217, lab, 7.8, MUTED, 400, "middle"))

    p.append(rect(44, 594, 662, 44, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 612, "相对最强人工设计的提升：DROP +13.6，MGSM +14.4，MMLU +3.7，GPQA +3.0；", 9.0, ORANGE[3], 700, "middle"))
    p.append(text(375, 630, "相对 OPRO 全胜（+10.3 / +22.8 / +2.0 / +1.7）：学整个 agent 比只调 prompt 更有空间。", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文 Table 1；OPRO 行在原文标注为 Prompt Optimization (Yang et al., 2024)。", 662))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 730
    p = [header(
        w, h,
        "迁移：数学 agent 换任务，也换模型",
        "上方：MGSM 搜索的 top 3 迁移到 held-out 任务；下方：ARC top 3 迁移到其他 FM",
    )]

    # panel A: math transfer
    p.append(rect(34, 92, 332, 248, "#f0fdfa", "#99f6e4", rx=9))
    p.append(text(50, 118, "跨数学域（held-out）", 11.4, TEAL[3], 700))
    p.append(text(50, 136, "最佳发现 agent vs 最强人工设计，准确率 (%)", 8.4, MUTED, 400))
    math_rows = [
        ("GSM8K", 69.5, 43.6, "+25.9"),
        ("GSM-Hard", 31.2, 18.0, "+13.2"),
        ("SVAMP", 82.6, 78.5, "+4.1"),
        ("ASDiv", 91.8, 89.2, "+2.6"),
    ]
    yy = 158
    for name, ours, base, delta in math_rows:
        p.append(text(50, yy + 12, name, 8.8, INK, 600))
        # simple two bars from same zero, scaled to 100
        p.append(rect(112, yy, 150 * base / 100, 9, GRAY[0], None, rx=2))
        p.append(text(112 + 150 * base / 100 + 5, yy + 8, f"{base:.1f}", 7.8, MUTED, 400))
        p.append(rect(112, yy + 13, 150 * ours / 100, 9, TEAL[0], None, rx=2))
        p.append(text(112 + 150 * ours / 100 + 5, yy + 21, f"{ours:.1f}", 7.8, TEAL[3], 700))
        p.append(text(316, yy + 16, delta, 8.6, GREEN[3], 700, "end"))
        yy += 43

    # panel B: non-math transfer
    p.append(rect(384, 92, 332, 248, "#eff6ff", "#bfdbfe", rx=9))
    p.append(text(400, 118, "跨非数学域（零样本迁移）", 11.4, BLUE[3], 700))
    p.append(text(400, 136, "最佳发现 agent vs 最强人工设计；GPQA 未超过", 8.4, MUTED, 400))
    non_rows = [
        ("DROP (F1)", 71.9, 65.8, "+6.1"),
        ("MMLU (Acc)", 67.0, 65.9, "+1.1"),
        ("GPQA (Acc)", 29.9, 31.6, "-1.7"),
    ]
    yy = 160
    for name, ours, base, delta in non_rows:
        p.append(text(400, yy + 12, name, 8.8, INK, 600))
        p.append(rect(476, yy, 150 * base / 100, 9, GRAY[0], None, rx=2))
        p.append(text(476 + 150 * base / 100 + 5, yy + 8, f"{base:.1f}", 7.8, MUTED, 400))
        p.append(rect(476, yy + 13, 150 * ours / 100, 9, BLUE[0], None, rx=2))
        p.append(text(476 + 150 * ours / 100 + 5, yy + 21, f"{ours:.1f}", 7.8, BLUE[3], 700))
        p.append(text(666, yy + 16, delta, 8.6, GREEN[3] if delta[0] == "+" else RED[3], 700, "end"))
        yy += 48
    p.append(text(400, 312, "注：MMLU 上 3 个迁移 agent 只有 1 个超过最强基线；", 8.0, MUTED, 400))
    p.append(text(400, 328, "Science 上是“接近”而不是超过。", 8.0, MUTED, 400))

    # panel C: model transfer
    p.append(rect(34, 356, 682, 300, "#f8fafc", "#cbd5e1", rx=9))
    p.append(text(50, 382, "跨模型：ARC 上 top 3 发现 agent（GPT-3.5 上搜索）迁移到其他 FM", 11.4, INK, 700))
    p.append(text(50, 400, "每组左柱 = 该模型上最强人工设计；右柱 = 该模型上最佳发现 agent", 8.4, MUTED, 400))

    px, py = axes(p, 86, 426, 600, 156, 4, 0, 52,
                  [0, 10, 20, 30, 40, 50], [], ylabel="ARC Accuracy (%)")
    models = [
        ("GPT-3.5", 8.0, 13.7),
        ("Claude 3 Haiku", 6.3, 9.7),
        ("GPT-4o", 23.0, 37.0),
        ("Claude 3.5 Sonnet", 39.3, 48.3),
    ]
    for i, (name, base, ours) in enumerate(models):
        cx = 86 + 37.5 + i * 150
        p.append(rect(cx - 30, py(base), 26, py(0) - py(base), GRAY[0], None, rx=3))
        p.append(text(cx - 17, py(base) - 5, f"{base:.1f}", 7.8, MUTED, 500, "middle"))
        p.append(rect(cx + 4, py(ours), 26, py(0) - py(ours), BLUE[0], None, rx=3))
        p.append(text(cx + 17, py(ours) - 5, f"{ours:.1f}", 8.2, BLUE[3], 700, "middle"))
        p.append(text(cx, py(0) + 16, name, 8.6, INK, 600, "middle"))
        p.append(text(cx, py(0) + 30, f"+{ours - base:.1f}", 7.8, GREEN[3], 600, "middle"))

    p.append(rect(50, 622, 650, 26, "#fef2f2", "#fca5a5", rx=6))
    p.append(text(375, 640, "口径提醒：top 3 中并非每一格都赢——Haiku 上 5.0 < 6.3，Sonnet 上 38.7 < 39.3；此图每组取最佳者。", 8.2, RED[3], 600, "middle"))

    p.append(footer("来源：论文 §4.3、Table 2–5、Appendix A；GPT-4 即 gpt-4o-2024-05-13，Claude-Sonnet 即 claude-3-5-sonnet-20240620。", 708))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 640
    p = [header(
        w, h,
        "搜索发现了什么：三个可读的 agent 设计",
        "名字由 meta agent 自动生成；下面是附录 G 的代码结构（不是全部代码）",
    )]

    # panel 1
    x = 34
    p.append(rect(x, 92, 220, 460, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(x + 14, 118, "Multi-Step Peer Review", 10.6, PURPLE[3], 700))
    p.append(text(x + 14, 136, "(GPQA 搜索)：跨角色互评", 8.4, MUTED, 400))
    steps1 = [
        ("4 个专家答题", "Physics / Chemistry /", "Biology / Generalist"),
        ("交叉评审", "每个答案由另外 3 个", "Critic 给反馈"),
        ("带反馈精炼", "每个专家读取其余 3 份", "反馈后重答"),
        ("最终决策", "汇总 4 份新答案 →", "Final Decision 模块"),
    ]
    yy = 164
    for title, l1, l2 in steps1:
        p.append(rect(x + 12, yy, 196, 76, WHITE, PURPLE[2], rx=7))
        p.append(text(x + 24, yy + 22, title, 9.4, PURPLE[3], 700))
        p.append(text(x + 24, yy + 42, l1, 8.0, BODY, 500))
        p.append(text(x + 24, yy + 58, l2, 8.0, BODY, 500))
        yy += 92
    p.append(line(x + 110, 240, x + 110, 254, PURPLE[0], 1.2, marker="arrow-purple"))
    p.append(line(x + 110, 332, x + 110, 346, PURPLE[0], 1.2, marker="arrow-purple"))
    p.append(line(x + 110, 424, x + 110, 438, PURPLE[0], 1.2, marker="arrow-purple"))

    # panel 2
    x = 264
    p.append(rect(x, 92, 220, 460, "#f0fdfa", "#99f6e4", rx=10))
    p.append(text(x + 14, 118, "Divide and Conquer", 10.6, TEAL[3], 700))
    p.append(text(x + 14, 136, "先把问题拆小，再派给专家", 8.4, MUTED, 400))
    steps2 = [
        ("Decomposition", "让 FM 把原问题拆成", "若干子问题列表"),
        ("Specialized Experts", "子问题轮流交给", "物理/化学/生物/通用专家"),
        ("Integration", "把所有子问题解答", "整合成最终答案"),
        ("返回", "temperature = 0.1 的", "整合模块输出答案"),
    ]
    yy = 164
    for title, l1, l2 in steps2:
        p.append(rect(x + 12, yy, 196, 76, WHITE, TEAL[2], rx=7))
        p.append(text(x + 24, yy + 22, title, 9.4, TEAL[3], 700))
        p.append(text(x + 24, yy + 42, l1, 8.0, BODY, 500))
        p.append(text(x + 24, yy + 58, l2, 8.0, BODY, 500))
        yy += 92
    p.append(line(x + 110, 240, x + 110, 254, TEAL[0], 1.2, marker="arrow-teal"))
    p.append(line(x + 110, 332, x + 110, 346, TEAL[0], 1.2, marker="arrow-teal"))
    p.append(line(x + 110, 424, x + 110, 438, TEAL[0], 1.2, marker="arrow-teal"))

    # panel 3
    x = 494
    p.append(rect(x, 92, 220, 460, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(x + 14, 118, "Verified Multimodal", 10.6, BLUE[3], 700))
    p.append(text(x + 14, 136, "(MGSM 搜索)：先造图再验证", 8.4, MUTED, 400))
    steps3 = [
        ("Visual Representation", "让 FM 生成问题的文字版", "图示/图形表示"),
        ("Verification", "再让 FM 检查该表示", "是否准确，给反馈与修订"),
        ("Chain-of-Thought", "基于“已验证表示”", "逐步推理并作答"),
        ("注意", "这里没有图像输入模型；", "仍是纯文本 FM 流程"),
    ]
    yy = 164
    for title, l1, l2 in steps3:
        p.append(rect(x + 12, yy, 196, 76, WHITE, BLUE[2], rx=7))
        p.append(text(x + 24, yy + 22, title, 9.4, BLUE[3], 700))
        p.append(text(x + 24, yy + 42, l1, 8.0, BODY, 500))
        p.append(text(x + 24, yy + 58, l2, 8.0, BODY, 500))
        yy += 92
    p.append(line(x + 110, 240, x + 110, 254, BLUE[0], 1.2, marker="arrow-blue"))
    p.append(line(x + 110, 332, x + 110, 346, BLUE[0], 1.2, marker="arrow-blue"))
    p.append(line(x + 110, 424, x + 110, 438, BLUE[0], 1.2, marker="arrow-blue"))

    p.append(rect(34, 570, 682, 36, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 593, "这些模式（多候选、互评、拆解、验证、集成）单看都不新；新的是 meta agent 在有限轮次内把它们组合到了具体任务上。", 8.8, BODY, 500, "middle"))

    p.append(footer("来源：论文 Figure 1、Appendix G（Code 4–6）；附录 G 把 GPQA 误写成 Reading Comprehension，应为 Science。", 628))
    return "".join(p)


# ------------------------------------------------------------------ fig10
def fig10():
    w, h = 750, 650
    p = [header(
        w, h,
        "初始化消融：种子有用，但不是必需",
        "Table 6：空归档 vs 用 7 个基线种子；虚线为最强人工设计基线",
    )]

    panels = [
        (44, 92, "Reading Comprehension（DROP）", "F1", 60, 84, [60, 66, 72, 78, 84], 73.9, 79.4, 65.8),
        (388, 92, "Math（MGSM）", "Accuracy (%)", 30, 75, [30, 45, 60, 75], 67.5, 53.4, 39.0),
        (44, 330, "Multi-task（MMLU）", "Accuracy (%)", 60, 73, [60, 64, 68, 72], 68.5, 69.6, 65.9),
        (388, 330, "Science（GPQA）", "Accuracy (%)", 25, 38, [25, 29, 33, 37], 32.7, 34.6, 31.6),
    ]
    for x, y, title, ylabel, ymin, ymax, ticks, empty, init, base in panels:
        p.append(rect(x, y, 318, 216, "#f8fafc", "#e2e8f0", rx=9))
        p.append(text(x + 14, y + 24, title, 11.0, INK, 700))
        p.append(text(x + 240, y + 24, ylabel, 8.2, MUTED, 500, "end"))
        px, py = axes(p, x + 48, y + 44, 245, 116, 2, ymin, ymax, ticks)
        p.append(line(x + 48, py(base), x + 293, py(base), RED[0], 1.4, dashed=True))
        p.append(text(x + 293, py(base) - 5, f"人工最强 {base:.1f}", 7.8, RED[3], 600, "end"))
        for i, (label, value, color) in enumerate([("空初始化", empty, TEAL), ("基线种子", init, BLUE)]):
            bx = x + 84 + i * 104
            top = py(value)
            p.append(rect(bx, top, 56, y + 160 - top, color[0], None, rx=3))
            p.append(text(bx + 28, top - 6, f"{value:.1f}", 8.8, color[3], 700, "middle"))
            p.append(text(bx + 28, y + 178, label, 8.0, MUTED, 400, "middle"))
        if title.startswith("Math"):
            p.append(text(x + 159, y + 196, "空初始化 +14.1：预置模式反而限制了探索", 8.4, GREEN[3], 700, "middle"))
        else:
            p.append(text(x + 159, y + 196, "种子略好；空初始化也都超过最强基线", 8.2, MUTED, 400, "middle"))

    p.append(rect(44, 562, 662, 40, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 587, "空初始化在四个域都超过全部人工基线，说明代码空间本身可用；但每个设置只报告一次搜索，未给搜索种子方差。", 8.8, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 Appendix I、Table 6；带种子 = 初始归档放入 7 个人工设计基线。", 630))
    return "".join(p)


# ------------------------------------------------------------------ fig11
def fig11():
    w, h = 750, 600
    p = [header(
        w, h,
        "成本、安全与未来工作",
        "论文同时给出 API 开销、安全措施与九条未来方向；这些决定了工作如何被复用",
    )]

    # cost
    p.append(rect(34, 92, 216, 330, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(50, 120, "成本（Appendix J）", 11.6, BLUE[3], 700))
    p.append(text(50, 148, "≈ $500", 20, BLUE[3], 700))
    p.append(text(50, 168, "ARC 单次搜索 + 评估", 8.8, MUTED, 400))
    p.append(text(50, 202, "≈ $300", 20, BLUE[3], 700))
    p.append(text(50, 222, "推理域单次运行", 8.8, MUTED, 400))
    p.append(text(50, 254, "主要开销：评估时调用", 8.8, BODY, 500))
    p.append(text(50, 272, "gpt-3.5-turbo-0125", 8.8, BODY, 700))
    p.append(text(50, 304, "论文当时指出：gpt-4o-mini", 8.6, BODY, 500))
    p.append(text(50, 322, "价格不到其 1/3 且更强；", 8.6, BODY, 500))
    p.append(text(50, 340, "换模型可进一步降本。", 8.6, BODY, 500))
    p.append(text(50, 380, "更聪明的评估函数（读日志）", 8.4, BLUE[3], 600))
    p.append(text(50, 396, "既省成本，也少丢信息。", 8.4, BLUE[3], 600))

    # safety
    p.append(rect(268, 92, 216, 330, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(284, 120, "安全（§6）", 11.6, RED[3], 700))
    p.append(text(284, 148, "已做的措施", 9.2, RED[3], 700))
    for i, row in enumerate(["容器隔离执行生成代码", "人工检查有害行为", "代码库明确风险警告"]):
        p.append(text(284, 170 + i * 20, "• " + row, 8.4, BODY, 500))
    p.append(text(284, 244, "论文的立场", 9.2, RED[3], 700))
    p.append(text(284, 266, "• API 可用、无需 GPU，", 8.4, BODY, 500))
    p.append(text(284, 282, "  ADAS 门槛很低，应公开", 8.4, BODY, 500))
    p.append(text(284, 298, "• 显式工作流更可审计", 8.4, BODY, 500))
    p.append(text(284, 314, "• 建议研究安全 ADAS", 8.4, BODY, 500))
    p.append(text(284, 330, "  （如引入 Constitutional AI）", 8.4, BODY, 500))
    p.append(text(284, 362, "注意：没有对发现 agent", 8.4, RED[3], 600))
    p.append(text(284, 378, "做系统性安全评测或红队。", 8.4, RED[3], 600))

    # future
    p.append(rect(502, 92, 214, 330, "#f5f3ff", "#c4b5fd", rx=10))
    p.append(text(518, 120, "未来工作（§6）", 11.6, PURPLE[3], 700))
    futures = [
        "高阶 ADAS：meta agent 也进化",
        "在线持续学习：部署后继续改",
        "多目标：性能 + 成本/时延/稳健",
        "理解 FM：从架构反推模型能力",
        "更好评估：读日志、主观题、通用",
        "更复杂域：多步交互环境",
        "接入工具 / RAG / 多模态 / 多 FM",
        "新颖性搜索与开放探索算法",
        "从人类组织看复杂性涌现",
    ]
    yy = 145
    for item in futures:
        p.append(text(518, yy, "• " + item, 8.2, BODY, 500))
        yy += 28

    p.append(rect(34, 446, 682, 54, "#f8fafc", "#cbd5e1", rx=8))
    p.append(text(375, 468, "一句话：ADAS 不是“造出 AGI”的结论，而是把“设计 agent”变成一个可测量、可复现的搜索问题。", 10.0, INK, 700, "middle"))
    p.append(text(375, 487, "安全、成本与多目标约束，应该尽早写进评估函数，而不是等能力上去之后再补。", 8.8, MUTED, 400, "middle"))

    p.append(footer("来源：论文 §6、Appendix J；安全措施为论文自述，不等于独立安全评估。", 580))
    return "".join(p)


# ------------------------------------------------------------------ fig12
def fig12():
    w, h = 750, 600
    p = [header(
        w, h,
        "证据边界：哪些结论能带走，哪些仍只是动机",
        "把“实验测到的”和“论文希望指向的”分开，是读这篇论文最重要的一步",
    )]

    p.append(rect(34, 92, 332, 420, "#f0fdf4", "#bbf7d0", rx=10))
    p.append(text(50, 120, "已被实验支持", 12.4, GREEN[3], 700))
    sup_lines = [
        "✓ 代码空间 + Meta Agent Search 在 ARC 与四域超过",
        "   所选人工基线与 OPRO（提示词优化）",
        "✓ 发现 agent 可零样本迁移到 GSM8K、GSM-Hard、",
        "   SVAMP、ASDiv、DROP、MMLU，多数模型上也更好",
        "✓ 空归档初始化在四个域仍超过全部人工基线",
        "✓ 搜索过程保留踏脚石：早期组合成为后期基础",
        "✓ 单次搜索 + 评估约 $300–$500（2024 年 API 价）",
        "✓ 提示词、框架、若干发现 agent 的代码公开",
    ]
    yy = 158
    for item in sup_lines:
        color = BODY if item.startswith("✓") else MUTED
        p.append(text(50, yy, item, 8.8, color, 500))
        yy += 30

    p.append(rect(384, 92, 332, 420, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(400, 120, "尚未建立", 12.4, RED[3], 700))
    unsup_lines = [
        "✗ 更新 FM 权重；所有 agent 仍是冻结模型上的代码",
        "✗ 让 meta agent 自己进化（高阶 ADAS 是未来工作）",
        "✗ 多步交互、真实环境与工具使用",
        "✗ 多目标优化（成本、时延、安全未进评估）",
        "✗ 发现 agent 的系统性安全、鲁棒性评测",
        "✗ 多次搜索种子 / 自反思轮数 / 归档机制的消融",
        "✗ 跨域通用 agent 的专门搜索与评测",
        "✗ 与更强 / 更大规模搜索的算力匹配比较",
    ]
    yy = 158
    for item in unsup_lines:
        p.append(text(400, yy, item, 8.8, BODY, 500))
        yy += 30

    p.append(rect(34, 536, 682, 40, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(375, 560, "一句话：这是“自动化设计 agent”的可行性演示，不是“AI 造 AGI”的证明。", 10.4, ORANGE[3], 700, "middle"))

    p.append(footer("来源：论文 §4–§6、Appendix A/I/J；边界按正文证据与未做实验归纳。", 592))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    figs = [
        ("fig01-paradigms", fig01),
        ("fig02-three-components", fig02),
        ("fig03-meta-loop", fig03),
        ("fig04-framework", fig04),
        ("fig05-arc-search", fig05),
        ("fig06-arc-agent", fig06),
        ("fig07-results", fig07),
        ("fig08-transfer", fig08),
        ("fig09-discovered", fig09),
        ("fig10-init", fig10),
        ("fig11-cost-safety", fig11),
        ("fig12-evidence", fig12),
    ]
    for name, fn in figs:
        svg = fn()
        (IMG_DIR / f"{name}.svg").write_text(svg, encoding="utf-8")
        print(f"wrote {name}.svg")


if __name__ == "__main__":
    main()
