#!/usr/bin/env python3
"""Generate the four diagrams for the DeepSeek-R1 paper-reading article.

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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 430
    p = [header(w, h, "DeepSeek-R1：三级火箭，三种产物",
                "R1-Zero 证明纯 RL 可行，R1 做成可用模型，蒸馏把推理能力压进 1.5B–70B")]

    # card 1
    p.append(rect(20, 90, 230, 200, "#ffffff", BLUE[2], 10))
    p.append(rect(20, 90, 230, 6, BLUE[0], None, 3))
    p.append(text(36, 118, "R1-Zero", 14, BLUE[3], 700))
    p.append(text(36, 152, "15.6 → 71.0", 21, BLUE[3], 700))
    p.append(text(36, 172, "AIME 2024 pass@1", 9.2, MUTED, 400))
    p.append(text(36, 198, "纯 RL，无 SFT", 11.5, ORANGE[3], 700))
    p.append(line(36, 212, 234, 212, GRAY[2], 1.1))
    p.append(text(36, 232, "cons@64 86.7", 9.2, BODY, 400))
    p.append(text(36, 250, "反思 / 长 CoT 自发出现", 9.2, BODY, 400))
    p.append(text(36, 268, "可读性差、语言混杂", 9.2, BODY, 400))

    # card 2
    p.append(rect(260, 90, 230, 200, "#ffffff", TEAL[2], 10))
    p.append(rect(260, 90, 230, 6, TEAL[0], None, 3))
    p.append(text(276, 118, "R1", 14, TEAL[3], 700))
    p.append(text(276, 152, "79.8", 23, TEAL[3], 700))
    p.append(text(276, 172, "AIME 2024 pass@1", 9.2, MUTED, 400))
    p.append(text(276, 198, "四段式流水线", 11.5, INK, 700))
    p.append(line(276, 212, 474, 212, GRAY[2], 1.1))
    p.append(text(276, 232, "MATH-500 97.3", 9.2, BODY, 400))
    p.append(text(276, 250, "Codeforces 2,029", 9.2, BODY, 400))
    p.append(text(276, 268, "GPQA 71.5 · MMLU 90.8", 9.2, BODY, 400))

    # card 3
    p.append(rect(500, 90, 230, 200, "#ffffff", ORANGE[2], 10))
    p.append(rect(500, 90, 230, 6, ORANGE[0], None, 3))
    p.append(text(516, 118, "Distill", 14, ORANGE[3], 700))
    p.append(text(516, 152, "72.6", 23, ORANGE[3], 700))
    p.append(text(516, 172, "32B 蒸馏 AIME pass@1", 9.2, MUTED, 400))
    p.append(text(516, 198, "6 个稠密模型", 11.5, TEAL[3], 700))
    p.append(line(516, 212, 714, 212, GRAY[2], 1.1))
    p.append(text(516, 232, "1.5B–70B", 9.2, BODY, 400))
    p.append(text(516, 250, "仅 SFT，无 RL", 9.2, BODY, 400))
    p.append(text(516, 268, "1.5B：28.9 / 83.9", 9.2, BODY, 400))

    # three labels
    chips = [
        (20, "证明", "纯 RL 能激励推理", BLUE),
        (260, "产品化", "冷启动 + 拒绝采样", TEAL),
        (500, "分发", "蒸馏到 1.5B–70B", ORANGE),
    ]
    for x, title, note, color in chips:
        p.append(rect(x, 312, 230, 64, color[1], color[2], 9))
        p.append(text(x + 14, 334, title, 10.5, color[3], 700))
        p.append(text(x + 14, 356, note, 10.0, INK, 700))

    p.append(rect(20, 390, 710, 26, GRAY[1], GRAY[2], 6))
    p.append(text(34, 407, "同一个基座 V3-Base；R1-Zero 是证明，R1 是产品，蒸馏是分发", 9.4, BODY, 400))

    p.append(footer("论文的主线不是“RL 取代 SFT”，而是“强基座 + 可验证奖励 + 冷启动 + 拒绝采样 + 蒸馏”", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "R1-Zero：只给奖励，不给示范",
                "模板只规定 <think> / <answer> 的结构；奖励只有准确率和格式")]

    # left: template
    p.append(rect(20, 90, 230, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "训练模板", 10.5, INK, 700))
    p.append(rect(36, 126, 198, 36, BLUE[1], BLUE[0], 6))
    p.append(text(48, 148, "User: prompt", 9.0, BLUE[3], 600))
    p.append(line(135, 162, 135, 176, BLUE[0], 1.6, marker="arrow-blue"))
    p.append(rect(36, 180, 198, 54, TEAL[1], TEAL[0], 6))
    p.append(text(48, 200, "<think>", 8.8, TEAL[3], 700))
    p.append(text(48, 216, "推理过程", 8.8, BODY, 400))
    p.append(text(48, 230, "</think>", 8.8, TEAL[3], 700))
    p.append(line(135, 234, 135, 248, TEAL[0], 1.6, marker="arrow-teal"))
    p.append(rect(36, 250, 198, 40, ORANGE[1], ORANGE[2], 6))
    p.append(text(48, 274, "<answer> 最终答案 </answer>", 8.6, ORANGE[3], 600))
    p.append(text(34, 316, "只约束结构，不规定反思/策略", 8.4, BODY, 400))
    p.append(text(34, 334, "内容先验降到最低", 8.4, MUTED, 400))

    # middle: rewards
    p.append(rect(260, 90, 230, 270, "#ffffff", GRAY[2], 10))
    p.append(text(274, 114, "规则奖励", 10.5, INK, 700))
    p.append(rect(276, 126, 198, 58, BLUE[1], BLUE[2], 6))
    p.append(text(288, 146, "准确率", 9.2, BLUE[3], 700))
    p.append(text(288, 162, "数学 boxed answer", 8.2, BODY, 400))
    p.append(text(288, 176, "LeetCode 测试用例", 8.2, BODY, 400))
    p.append(rect(276, 196, 198, 58, TEAL[1], TEAL[2], 6))
    p.append(text(288, 216, "格式", 9.2, TEAL[3], 700))
    p.append(text(288, 232, "思考过程必须包在", 8.2, BODY, 400))
    p.append(text(288, 246, "think 标签之间", 8.2, BODY, 400))
    p.append(text(274, 282, "不用神经奖励：", 8.4, BODY, 700))
    p.append(text(274, 298, "reward hacking + 重训成本", 8.4, BODY, 400))
    p.append(text(274, 314, "规则奖励 = 可验证的对错", 8.4, ORANGE[3], 700))
    p.append(text(274, 332, "适用范围：数学 / 代码 / 逻辑", 8.0, MUTED, 400))

    # right: curve
    p.append(rect(500, 90, 230, 270, "#ffffff", GRAY[2], 10))
    p.append(text(514, 114, "AIME 2024", 10.5, INK, 700))
    p.append(text(514, 146, "15.6 → 71.0", 21, ORANGE[3], 700))
    p.append(text(514, 166, "cons@64 86.7", 9.0, BODY, 400))
    # mini line chart
    pts = [(516, 284), (555, 270), (594, 255), (633, 242), (672, 234), (714, 229)]
    poly = " ".join(f"{x},{y}" for x, y in pts)
    p.append(f'<polyline points="{poly}" fill="none" stroke="{ORANGE[0]}" stroke-width="2.2"/>')
    for x, y in pts:
        p.append(f'<circle cx="{x}" cy="{y}" r="2.6" fill="{ORANGE[0]}"/>')
    p.append(line(516, 300, 714, 300, GRAY[2], 1.0))
    p.append(text(514, 316, "训练中 response length 持续变长", 8.0, MUTED, 400))
    p.append(text(514, 334, "从几百到几千 reasoning token", 8.0, BODY, 400))
    p.append(text(514, 352, "自发出现反思与替代解法", 8.0, BODY, 400))

    # bottom quote
    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "“Wait, wait. Wait. That's an aha moment I can flag here.”", 8.8, INK, 700))
    p.append(text(34, 402, "中间 checkpoint 的 Table 3 例子；不是统计指标，不能代表平均行为", 8.2, BODY, 400))

    p.append(footer("纯 RL = 没有 SFT，不是没有先验；模板和奖励函数就是先验", 424))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "R1 的四段式流水线",
                "两次 SFT + 两次 RL；第三段从 V3-Base 重新开始，不是接着 RL checkpoint 往下训")]

    stages = [
        (20, "1 冷启动 SFT", "起点 V3-Base", "几千条长 CoT", "产出 初始 actor", "阶段类型：SFT", BLUE),
        (200, "2 推理 RL", "规则准确率", "语言一致性", "产出 推理 checkpoint", "阶段类型：RL", TEAL),
        (380, "3 拒绝采样 SFT", "起点 V3-Base", "600k + 200k = 800k", "2 epochs", "阶段类型：SFT", ORANGE),
        (560, "4 全场景 RL", "规则 + 偏好奖励", "helpfulness / harmlessness", "产出 R1", "阶段类型：RL", PURPLE),
    ]
    for x, title, l1, l2, l3, stype, color in stages:
        p.append(rect(x, 100, 160 if x < 560 else 170, 160, "#ffffff", color[2], 10))
        p.append(rect(x, 100, 160 if x < 560 else 170, 6, color[0], None, 3))
        p.append(text(x + 12, 128, title, 10.2, color[3], 700))
        p.append(text(x + 12, 156, l1, 8.4, BODY, 400))
        p.append(text(x + 12, 180, l2, 8.4, BODY, 400))
        p.append(text(x + 12, 204, l3, 8.4, BODY, 400))
        p.append(text(x + 12, 242, stype, 7.8, MUTED, 400))

    for x in (180, 360, 540):
        p.append(line(x, 180, x + 18, 180, GRAY[0], 1.8, marker="arrow"))

    # annotations
    p.append(text(20, 298, "① 可读格式：特殊 token + 推理过程 + 特殊 token + summary", 8.6, BLUE[3], 600))
    p.append(text(20, 318, "② 语言一致性奖励：目标语言词占比；论文说会轻微掉点", 8.6, TEAL[3], 600))
    p.append(text(20, 338, "③ 拒绝采样：同一 prompt 采多条，只留正确；过滤混合语言/长段落/代码块", 8.6, ORANGE[3], 600))
    p.append(text(20, 358, "④ helpfulness 只看 summary；harmlessness 看全程（推理 + summary）", 8.6, PURPLE[3], 600))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "R1-Zero 是第 1+2 段的极端版（没有第 1 段）；R1 是完整四段", 9.0, INK, 700))
    p.append(text(34, 402, "第三段的 RL checkpoint 是“数据生成器”，不是“初始化”", 8.6, BODY, 400))

    p.append(footer("四段的分工：稳定 RL → 提升推理 → 把轨迹变成监督数据 → 对齐人类偏好", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "蒸馏 vs RL：32B 上的对照，和 1.5B–70B 的杠杆",
                "32B 蒸馏在四项基准上全面超过 32B 纯 RL；但蒸馏的天花板是教师")]

    # left: horizontal bars
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "AIME 2024 pass@1", 10.5, INK, 700))
    rows = [
        ("GPT-4o", 9.3, GRAY),
        ("Claude-3.5", 16.0, GRAY),
        ("QwQ-32B", 50.0, ORANGE),
        ("R1-Zero-32B", 47.0, RED),
        ("R1-Distill-32B", 72.6, TEAL),
        ("R1", 79.8, BLUE),
    ]
    x0, x1, maxv = 132, 350, 80
    for i, (label, value, color) in enumerate(rows):
        y = 136 + i * 34
        p.append(text(28, y, label, 8.2, BODY, 600))
        p.append(rect(x0, y - 13, x1 - x0, 17, GRAY[1], None, 3))
        p.append(rect(x0, y - 13, max(3, (x1 - x0) * value / maxv), 17, color[1], color[0], 3))
        p.append(text(x0 + max(8, (x1 - x0) * value / maxv) + 5, y, f"{value}", 8.8, color[3], 700))
    p.append(text(28, 344, "R1-Distill-32B vs R1-Zero-32B：72.6 vs 47.0（+25.6）", 8.6, TEAL[3], 700))

    # right: six distilled models
    p.append(rect(396, 90, 334, 270, "#ffffff", TEAL[2], 10))
    p.append(text(410, 114, "六个蒸馏模型（AIME 2024）", 10.5, INK, 700))
    cards = [
        ("Qwen-1.5B", "28.9", BLUE),
        ("Qwen-7B", "55.5", BLUE),
        ("Qwen-14B", "69.7", TEAL),
        ("Qwen-32B", "72.6", TEAL),
        ("Llama-8B", "50.4", ORANGE),
        ("Llama-70B", "70.0", ORANGE),
    ]
    for i, (name, value, color) in enumerate(cards):
        x = 410 + (i % 2) * 156
        y = 126 + (i // 2) * 70
        p.append(rect(x, y, 148, 60, color[1], color[2], 7))
        p.append(text(x + 12, y + 22, name, 8.6, color[3], 700))
        p.append(text(x + 12, y + 48, value, 16, color[3], 700))
        p.append(text(x + 54, y + 48, "AIME", 8.0, MUTED, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "32B：蒸馏 72.6 vs 纯 RL 47.0（+25.6）；1.5B 的 28.9 已超过 GPT-4o 的 9.3", 9.0, INK, 700))
    p.append(text(34, 402, "但 32B 蒸馏仍低于教师 R1 的 79.8；代码差距更大：1,691 vs 2,029", 8.6, BODY, 400))

    p.append(footer("蒸馏买的是“教师已经探索出的推理模式”，不是“小模型自己 RL 的能力”", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-r1zero": fig02,
        "fig03-pipeline": fig03,
        "fig04-distill": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
