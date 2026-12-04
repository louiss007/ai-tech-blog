#!/usr/bin/env python3
"""Generate the four diagrams for the GPT-4 paper-reading article.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#14532d")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=8):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def circle(cx, cy, r, fill, stroke=None, width=2):
    stroke_attr = f' stroke="{stroke}" stroke-width="{width}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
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


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "一份技术报告的边界：公开行为，保留配方", "GPT-4 Technical Report 第 2 节明确不披露架构、规模、算力、数据与训练方法")]

    panels = [
        (30, "公开", "报告给出的证据", GREEN, [
            "Transformer + 下一 token 预测",
            "图像 + 文本输入，文本输出",
            "公开数据 + 第三方授权数据",
            "RLHF 后训练",
            "考试 / benchmark / 多语言结果",
            "可预测 scaling 与系统卡",
        ]),
        (385, "不公开", "官方理由：竞争与安全", GRAY, [
            "架构细节与模型大小",
            "硬件与训练算力",
            "数据构造与配比",
            "训练方法与超参数",
            "代码与模型权重",
        ]),
    ]
    for x, title, sub, color, items in panels:
        p.append(rect(x, 100, 335, 275, color[1], color[2], 12))
        p.append(rect(x, 100, 335, 6, color[0], None, 3))
        p.append(text(x + 16, 130, title, 15, color[3], 700))
        p.append(text(x + 16, 152, sub, 10.5, MUTED, 400))
        for i, item in enumerate(items):
            yy = 184 + i * 29
            mark = "✓" if title == "公开" else "—"
            p.append(text(x + 18, yy, mark, 12, color[0], 700))
            p.append(text(x + 40, yy, item, 11.5, BODY, 400))
        p.append(text(x + 16, 360, f"{len(items)} 项", 10, MUTED, 400))

    p.append(footer("可检验的是行为，不可复现的是配方；报告把这一点写在了明面上", 408))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "可预测的 scaling：训练前先写下预测", "用小 1,000–10,000 倍算力的模型外推 GPT-4；损失与部分能力可预测")]

    steps = [
        (30, "1", "小模型训练", "算力 ≤ 1/1,000–1/10,000", BLUE),
        (210, "2", "拟合幂律", "损失 + HumanEval", TEAL),
        (390, "3", "登记预测", "训练完成之前", ORANGE),
        (570, "4", "训练后对照", "GPT-4 实测结果", PURPLE),
    ]
    for x, num, title, note, color in steps:
        p.append(rect(x, 110, 150, 92, color[1], color[2], 10))
        p.append(rect(x, 110, 150, 5, color[0], None, 3))
        p.append(text(x + 14, 140, num, 19, color[0], 700))
        p.append(text(x + 34, 138, title, 12.5, color[3], 700))
        p.append(text(x + 14, 166, note, 9.6, BODY, 400))
        p.append(text(x + 14, 184, "同一套训练方法", 9.6, MUTED, 400))

    for x in (180, 360, 540):
        p.append(line(x + 4, 156, x + 26, 156, LINE, 1.8, marker="arrow"))

    p.append(rect(30, 230, 335, 78, BLUE[1], BLUE[2], 10))
    p.append(text(46, 255, "损失：L(C) = aC^b + c", 12.5, BLUE[3], 700))
    p.append(text(46, 277, "内部代码库，真实值与预测高度吻合", 10.4, BODY, 400))
    p.append(text(46, 295, "训练刚开始就预测，不用中间结果", 10.4, MUTED, 400))

    p.append(rect(385, 230, 335, 78, TEAL[1], TEAL[2], 10))
    p.append(text(401, 255, "能力：−log(pass) 也呈幂律", 12.5, TEAL[3], 700))
    p.append(text(401, 277, "HumanEval 第 3 桶预测很准", 10.4, BODY, 400))
    p.append(text(401, 295, "最容易桶 GPT-4 低于预测", 10.4, MUTED, 400))

    p.append(rect(30, 326, 690, 46, ORANGE[1], ORANGE[2], 8))
    p.append(text(46, 346, "边界：15 道最难题未预测；Hindsight Neglect 出现反向 scaling 的反转", 10.8, ORANGE[3], 700))
    p.append(text(46, 363, "幂律能外推一部分能力，但不是所有能力都随规模单调提升", 9.8, MUTED, 400))

    p.append(footer("可预测不等于可解释：预测的是行为，不是机制", 416))
    return "".join(p)


EXAMS = [
    ("律师资格", 10, 90),
    ("LSAT", 40, 88),
    ("SAT 数学", 70, 89),
    ("GRE 数学", 25, 80),
    ("GRE 语文", 63, 99),
    ("USABO", 31, 99),
    ("AP 微积分 BC", 0, 43),
    ("AP 英语文学", 8, 8),
]

ROW_H = 32
Y0 = 108


def fig03():
    w, h = 750, 430
    p = [header(w, h, "考试百分位：从 bottom 10% 到 top 10%", "模拟考试，去除污染题后取较低分；百分位取下界")]

    x0, x1 = 150, 690
    pw = x1 - x0
    for t in (0, 20, 40, 60, 80, 100):
        xx = x0 + pw * t / 100
        p.append(line(xx, Y0 - 4, xx, Y0 + ROW_H * len(EXAMS), GRID, 1))
        p.append(text(xx, Y0 + ROW_H * len(EXAMS) + 16, str(t), 9.5, MUTED, 400, "middle"))

    for i, (name, g35, g4) in enumerate(EXAMS):
        yy = Y0 + i * ROW_H
        if i % 2 == 1:
            p.append(rect(30, yy - 2, 690, ROW_H, "#fafafa", None, 0))
        p.append(text(140, yy + 17, name, 10.4, BODY, 600, "end"))

        for value, color, offset, label_color in (
            (g35, GRAY[0], 4, GRAY[3]),
            (g4, BLUE[0], 17, BLUE[3]),
        ):
            bw = pw * value / 100
            if value > 0:
                p.append(rect(x0, yy + offset, max(bw, 2), 9, color, None, 3))
            p.append(
                text(
                    x0 + max(bw, 2) + 5,
                    yy + offset + 8,
                    f"{value}",
                    8.8,
                    label_color,
                    700,
                )
            )

    # legend
    p.append(rect(430, 88, 10, 9, GRAY[0], None, 2))
    p.append(text(446, 97, "GPT-3.5", 9.5, BODY, 600))
    p.append(rect(510, 88, 10, 9, BLUE[0], None, 2))
    p.append(text(526, 97, "GPT-4", 9.5, BODY, 600))

    p.append(footer("AP 英语文学两版同为 2 分；Codeforces 两版都低于 5th，未画入", 414))
    return "".join(p)


STATS = [
    ("19 pp", "开放域幻觉下降", "相对最新 GPT-3.5", BLUE),
    ("29 pp", "封闭域幻觉下降", "系统卡补充指标", TEAL),
    ("82%", "违规请求响应减少", "相对 GPT-3.5", GREEN),
    ("29%", "敏感请求更合规", "按政策回应的提升", PURPLE),
    ("0.73%", "有毒生成率", "GPT-3.5 为 6.48%", ORANGE),
    ("70.2%", "人类更偏好 GPT-4", "5,214 条真实 prompt", RED),
]


def fig04():
    w, h = 750, 430
    p = [header(w, h, "能力之外：同一份报告里的安全账本", "RLHF + 规则奖励模型 + 红队；指标改善，但 jailbreak 仍然存在")]

    xs = (30, 255, 480)
    ys = (105, 215)
    for idx, (big, label, note, color) in enumerate(STATS):
        x = xs[idx % 3]
        y = ys[idx // 3]
        p.append(rect(x, y, 210, 95, color[1], color[2], 10))
        p.append(rect(x, y, 210, 5, color[0], None, 3))
        p.append(text(x + 14, y + 38, big, 25, color[3], 700))
        p.append(text(x + 14, y + 62, label, 10.6, BODY, 600))
        p.append(text(x + 14, y + 80, note, 9.4, MUTED, 400))

    p.append(rect(30, 330, 690, 52, RED[1], RED[2], 8))
    p.append(text(46, 351, "代价：校准 ECE 0.007 → 0.074；反向模式、对抗 system message 仍可越狱", 10.5, RED[3], 700))
    p.append(text(46, 369, "能力与风险同表报告，是这份报告与 GPT-3 论文最不一样的地方", 9.8, MUTED, 400))

    p.append(footer("安全指标来自报告第 6 节与系统卡；数值是相对此前模型的比较", 416))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-scope": fig01,
        "fig02-exams": fig03,
        "fig03-safety": fig04,
        "fig04-scaling": fig02,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
