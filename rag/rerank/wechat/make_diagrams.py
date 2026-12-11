#!/usr/bin/env python3
"""Generate the five WeChat diagrams for the rerank article.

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
        out.append(text(x + 16, y + 62 + i * 24, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 420
    p = [header(w, h, "重排在 RAG 流水线中的位置", "召回决定证据能否进来，重排决定证据排在第几")]

    offline = [("文档", 35), ("解析", 175), ("分块", 315), ("索引", 455)]
    for name, x in offline:
        p.append(pill(x, 100, 110, 40, name, GRAY, 13))
        if x < 455:
            p.append(line(x + 112, 120, x + 138, 120, LINE, 2, marker="arrow"))
    p.append(text(35, 88, "离线：建索引", 11, MUTED, 600))

    online = [("查询", 35), ("混合召回", 175), ("重排", 335), ("生成", 495)]
    for name, x in online:
        color = ORANGE if name == "重排" else BLUE
        p.append(pill(x, 215, 120, 44, name, color, 14))
    for x1, x2 in [(157, 171), (297, 331), (457, 491)]:
        p.append(line(x1, 237, x2, 237, LINE, 2, marker="arrow"))
    p.append(text(35, 202, "在线：查一次", 11, MUTED, 600))

    p.append(rect(35, 300, 680, 68, ORANGE[1], ORANGE[2], 12))
    p.append(text(55, 326, "收益边界", 14, ORANGE[3], 700))
    p.append(text(55, 350, "没被召回的文档，重排和生成都救不回来", 12, BODY, 400))
    p.append(footer("先看 Recall@k，再决定要不要加重排", 405))
    return "".join(p)


def fig02():
    w, h = 750, 455
    p = [header(w, h, "三类重排器：精度、延迟、成本的三角", "没有全能模型，只有给定预算下的最佳取舍")]

    p.append(card(30, 100, 220, 235, "Cross-encoder", [
        "query + 文档联合编码",
        "精度最高",
        "每个候选一次前向",
        "适合 20–100 候选",
        "部署简单、可微调",
    ], BLUE, 16, 12))

    p.append(card(265, 100, 220, 235, "Late interaction", [
        "token 级向量 + MaxSim",
        "精度接近 cross-encoder",
        "文档向量可预计算",
        "存储成本高",
        "适合大规模低延迟",
    ], TEAL, 16, 12))

    p.append(card(500, 100, 220, 235, "LLM rerank", [
        "pointwise / listwise",
        "理解复杂约束",
        "成本和延迟最高",
        "有位置偏差",
        "适合低 QPS 或蒸馏",
    ], ORANGE, 16, 12))

    p.append(rect(30, 365, 690, 48, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 394, "生产系统通常级联：小模型粗排，大模型精排，LLM 只处理高价值 query", 12, PURPLE[3], 700, "middle"))
    p.append(footer("late interaction 用存储换延迟，cross-encoder 用延迟换精度", 440))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "级联重排：把预算花在刀刃上", "每往下一级，候选更少、模型更强、单位成本更高")]

    rows = [
        ("混合召回", "100", 640, 375, BLUE),
        ("小 cross-encoder", "30", 480, 375, TEAL),
        ("大 cross-encoder", "10", 320, 375, ORANGE),
        ("LLM（可选）", "5", 180, 375, RED),
    ]
    for i, (label, count, width, cx, color) in enumerate(rows):
        y = 100 + i * 68
        x = cx - width / 2
        p.append(rect(x, y, width, 46, color[1], color[2], 10))
        p.append(text(cx - width / 2 + 24, y + 29, label, 12, color[3], 700))
        p.append(text(cx + width / 2 - 16, y + 29, count, 12, color[3], 600, "end"))
        if i < len(rows) - 1:
            p.append(line(cx, y + 48, cx, y + 64, LINE, 2, marker="arrow"))

    p.append(footer("小模型处理 100 个，大模型处理 10 个，才是合理分工", 415))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "分数不可比：不同 query 的尺度不同", "同一个阈值，可能把另一个 query 全部判为不相关")]

    # axes
    p.append(line(70, 340, 600, 340, LINE, 2))
    p.append(line(70, 340, 70, 130, LINE, 2))
    for x, label in [(70, "0"), (195, "2.5"), (320, "5"), (445, "7.5"), (570, "10")]:
        p.append(line(x, 340, x, 346, LINE, 1))
        p.append(text(x, 365, label, 11, MUTED, 400, "middle"))
    p.append(text(335, 390, "重排分数", 12, MUTED, 400, "middle"))

    # query A distribution (peak near 8)
    p.append(f'<path d="M120,338 C210,338 220,160 300,160 C380,160 390,338 480,338" fill="{BLUE[1]}" stroke="{BLUE[0]}" stroke-width="2"/>')
    p.append(text(85, 128, "Query A：峰值 8.2", 12, BLUE[3], 700))

    # query B distribution (peak near 3)
    p.append(f'<path d="M250,338 C310,338 320,250 375,250 C430,250 440,338 500,338" fill="{ORANGE[1]}" stroke="{ORANGE[0]}" stroke-width="2"/>')
    p.append(text(505, 300, "Query B：峰值 3.1", 12, ORANGE[3], 700))

    # threshold
    p.append(line(320, 130, 320, 338, RED[0], 2, dashed=True))
    p.append(text(334, 112, "固定阈值 5.0", 12, RED[3], 700))
    p.append(text(334, 134, "Query B 全部被过滤", 11, RED[3], 400))

    p.append(rect(70, 395, 620, 26, GRAY[1], GRAY[2], 8))
    p.append(text(380, 413, "先按 query 校准，再按业务误判成本设阈值", 11, GRAY[3], 600, "middle"))
    return "".join(p)


def fig05():
    w, h = 760, 480
    p = [header(w, h, "一套可执行的默认重排架构", "先保证召回，再用级联把精度拉满")]

    stages = [
        ("混合召回", "top 100", BLUE),
        ("RRF + 去重", "100 → 100", PURPLE),
        ("小模型", "100 → 30", TEAL),
        ("大模型", "30 → 10", ORANGE),
        ("上下文组装", "5–8 块", GRAY),
        ("生成", "证据 + 出处", RED),
    ]
    for i, (title, desc, color) in enumerate(stages):
        row, col = i // 3, i % 3
        x = 40 + col * 235
        y = 105 + row * 120
        p.append(rect(x, y, 210, 84, color[1], color[2], 12))
        p.append(rect(x, y, 210, 5, color[0], None, 2))
        p.append(text(x + 14, y + 30, title, 14, color[3], 700))
        p.append(text(x + 14, y + 55, desc, 11, BODY, 400))
        if col < 2:
            p.append(line(x + 212, y + 42, x + 230, y + 42, LINE, 2, marker="arrow"))
        if col == 2 and row == 0:
            p.append(polyline(f"{x + 105},{y + 86} {x + 105},{y + 102} 145,{y + 102} 145,{y + 118}", LINE, marker="arrow"))

    p.append(rect(40, 365, 680, 62, BLUE[1], BLUE[2], 12))
    p.append(text(60, 391, "离线索引", 13, BLUE[3], 700))
    p.append(text(60, 413, "分块 → BM25 + 稠密向量 → 统一版本号", 11, BODY, 400))
    p.append(footer("在线只跑重排，不跑训练；超时回退到融合排序", 455))
    return "".join(p)


FIGURES = {
    "fig01-rerank-position": fig01,
    "fig02-model-spectrum": fig02,
    "fig03-cascade": fig03,
    "fig04-score-calibration": fig04,
    "fig05-default-architecture": fig05,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
