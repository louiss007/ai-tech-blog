#!/usr/bin/env python3
"""Generate the eight diagrams for the PaLM paper-reading article.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(str(value), quote=False)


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
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None, fill="none"):
    dash = ' stroke-dasharray="6 5"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="{fill}" stroke="{color}" '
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
        ("arrow-gray", GRAY[0]),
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
    {text(width / 2, 44, title, 24, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


def pill(x, y, w, h, label, color, size=10):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 4, label, size, color[3], 600, "middle")
    )


def bullet(x, y, value, color=BODY, size=10.5):
    return circle(x, y - 4, 2.6, color) + text(x + 10, y, value, size, BODY)


def stat_card(x, y, w, h, value, label, sub, color):
    return (
        rect(x, y, w, h, color[1], color[2], 12)
        + text(x + w / 2, y + 36, value, 27, color[3], 700, "middle")
        + text(x + w / 2, y + 58, label, 10.5, color[3], 600, "middle")
        + text(x + w / 2, y + 76, sub, 9, MUTED, 400, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01_overview():
    """One-page summary: four stats, three layers, one conclusion."""
    w, h = 750, 470
    p = [header(
        w, h,
        "PaLM 一页纸",
        "540B 稠密模型 + Pathways + 780B token；规模仍然有效，但不是万能",
    )]

    p.append(stat_card(24, 96, 166, 88, "540B", "稠密参数", "8B / 62B / 540B", BLUE))
    p.append(stat_card(200, 96, 166, 88, "780B", "训练 token", "单 epoch，六类数据", TEAL))
    p.append(stat_card(376, 96, 166, 88, "6144", "TPU v4", "两个 Pod，无流水线", ORANGE))
    p.append(stat_card(552, 96, 174, 88, "28 / 29", "英文基准 SOTA", "few-shot 口径", PURPLE))

    # three layers
    cards = [
        (
            "系统层", "Pathways",
            ["两个 Pod，3072 卡 / Pod", "12 路模型并行 + 256 路 FSDP", "MFU 46.2%，弱扩展 97%"],
            BLUE,
        ),
        (
            "能力层", "规模 + 思维链",
            ["多数任务对数线性提升", "部分任务 62B→540B 跃迁", "GSM8K：17% → 54% → 58%"],
            TEAL,
        ),
        (
            "风险层", "规模不是解药",
            ["540B 记忆 2.4% 训练数据", "偏见与毒性没有消失", "10/29 基准有部分污染"],
            RED,
        ),
    ]
    for i, (tag, title, items, color) in enumerate(cards):
        x = 24 + i * 238
        p.append(rect(x, 208, 220, 150, color[1], color[2], 12))
        p.append(rect(x, 208, 220, 4, color[0], None, 2))
        p.append(text(x + 14, 234, tag, 9.5, color[3], 600))
        p.append(text(x + 14, 258, title, 14, color[3], 700))
        for j, item in enumerate(items):
            p.append(bullet(x + 16, 286 + j * 22, item, color[0], 9.3))

    p.append(rect(24, 380, 702, 42, "#f8fafc", GRID, 10))
    p.append(text(375, 400, "一句话：规模 + 好的数据 + 思维链，仍然是最可靠的提升路径；", 10.5, INK, 600, "middle"))
    p.append(text(375, 415, "但记忆、偏见、毒性和污染，需要单独面对。", 10.5, MUTED, 400, "middle"))
    return "".join(p)


def fig02_pathways():
    """Two pods, pod-level data parallelism, gradient exchange."""
    w, h = 750, 470
    p = [header(
        w, h,
        "Pathways：两个 Pod 的无流水线训练",
        "每个 Pod 放一份完整参数；Pod 内模型 + 数据并行，Pod 间只交换梯度",
    )]

    # pods
    for i, x in enumerate((30, 390)):
        p.append(rect(x, 100, 330, 210, "#ffffff", GRID, 14))
        p.append(rect(x, 100, 330, 4, BLUE[0] if i == 0 else TEAL[0], None, 2))
        p.append(text(x + 165, 128, f"TPU v4 Pod {i + 1}", 15, INK, 700, "middle"))
        p.append(text(x + 165, 148, "3072 芯片 / 768 主机", 9.5, MUTED, 400, "middle"))
        p.append(rect(x + 18, 164, 140, 58, BLUE[1], BLUE[2], 10))
        p.append(text(x + 88, 186, "组件 A", 11, BLUE[3], 700, "middle"))
        p.append(text(x + 88, 203, "前向 + 反向", 8.8, BODY, 400, "middle"))
        p.append(text(x + 88, 216, "得到本地梯度", 8.2, MUTED, 400, "middle"))
        p.append(rect(x + 172, 164, 140, 58, ORANGE[1], ORANGE[2], 10))
        p.append(text(x + 242, 186, "组件 B", 11, ORANGE[3], 700, "middle"))
        p.append(text(x + 242, 203, "优化器更新", 8.8, BODY, 400, "middle"))
        p.append(text(x + 242, 216, "累加本地 + 远程梯度", 8.2, MUTED, 400, "middle"))
        p.append(text(x + 165, 250, "12-way model parallel", 9, BODY, 600, "middle"))
        p.append(text(x + 165, 268, "256-way fully sharded data parallel", 9, BODY, 600, "middle"))
        p.append(text(x + 165, 290, "参数分片；激活按需重计算", 8.5, MUTED, 400, "middle"))

    # DCN band
    p.append(rect(30, 330, 690, 54, "#f8fafc", GRID, 10))
    p.append(text(375, 350, "数据中心网络（DCN）", 10.5, INK, 700, "middle"))
    p.append(text(375, 368, "每对主机每步交换约 1.3 GB 梯度；聚合突发约 81 Tbps；切块后分散到多条链路", 9, MUTED, 400, "middle"))

    # arrows between components
    p.append(line(350, 193, 386, 193, BLUE[0], 1.8, marker="arrow-blue"))
    p.append(line(386, 193, 350, 193, ORANGE[0], 1.8, marker="arrow-orange"))
    p.append(text(368, 184, "梯度", 8, MUTED, 400, "middle"))

    # metrics
    metrics = [
        ("1.95×", "双 Pod 吞吐", "相对单 Pod"),
        ("97%", "弱扩展效率", "batch 同时翻倍"),
        ("46.2%", "MFU", "不含重计算"),
        ("57.8%", "HFU", "含重计算"),
    ]
    for i, (value, label, sub) in enumerate(metrics):
        x = 30 + i * 175
        p.append(text(x + 80, 410, value, 18, INK, 700, "middle"))
        p.append(text(x + 80, 428, label, 8.8, BODY, 600, "middle"))
        p.append(text(x + 80, 443, sub, 8, MUTED, 400, "middle"))

    return "".join(p)


def fig03_architecture():
    """Serial vs parallel block, plus the six changes."""
    w, h = 750, 470
    p = [header(
        w, h,
        "一个标准 Transformer，六个结构改动",
        "架构不是这篇论文的主角：改动大多来自前人工作，PaLM 把它们推到 540B",
    )]

    # serial
    p.append(text(184, 96, "标准串行块", 12, INK, 700, "middle"))
    sx, sw = 54, 260
    sy = 104
    p.append(rect(sx, sy, sw, 22, GRAY[1], GRID, 6))
    p.append(text(sx + sw / 2, sy + 15, "x", 10, BODY, 600, "middle"))
    p.append(line(sx + sw / 2, sy + 22, sx + sw / 2, sy + 32, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 32, sw, 22, BLUE[1], BLUE[2], 6))
    p.append(text(sx + sw / 2, sy + 47, "LayerNorm", 9, BLUE[3], 600, "middle"))
    p.append(line(sx + sw / 2, sy + 54, sx + sw / 2, sy + 64, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 64, sw, 22, BLUE[1], BLUE[2], 6))
    p.append(text(sx + sw / 2, sy + 79, "Attention", 9, BLUE[3], 600, "middle"))
    p.append(line(sx + sw / 2, sy + 86, sx + sw / 2, sy + 96, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 96, sw, 20, GRAY[1], GRID, 6))
    p.append(text(sx + sw / 2, sy + 110, "+ residual", 8.5, BODY, 500, "middle"))
    p.append(line(sx + sw / 2, sy + 116, sx + sw / 2, sy + 126, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 126, sw, 22, TEAL[1], TEAL[2], 6))
    p.append(text(sx + sw / 2, sy + 141, "LayerNorm", 9, TEAL[3], 600, "middle"))
    p.append(line(sx + sw / 2, sy + 148, sx + sw / 2, sy + 158, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 158, sw, 22, TEAL[1], TEAL[2], 6))
    p.append(text(sx + sw / 2, sy + 173, "MLP", 9, TEAL[3], 600, "middle"))
    p.append(line(sx + sw / 2, sy + 180, sx + sw / 2, sy + 190, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(sx, sy + 190, sw, 20, GRAY[1], GRID, 6))
    p.append(text(sx + sw / 2, sy + 204, "+ residual", 8.5, BODY, 500, "middle"))
    p.append(text(sx + sw / 2, sy + 228, "y", 10, BODY, 600, "middle"))

    # parallel
    p.append(text(566, 96, "PaLM 并行块", 12, INK, 700, "middle"))
    px, pw = 436, 260
    py = 104
    p.append(rect(px, py, pw, 22, GRAY[1], GRID, 6))
    p.append(text(px + pw / 2, py + 15, "x", 10, BODY, 600, "middle"))
    p.append(line(px + pw / 2, py + 22, px + pw / 2, py + 32, LINE, 1.2, marker="arrow-gray"))
    p.append(rect(px, py + 32, pw, 22, PURPLE[1], PURPLE[2], 6))
    p.append(text(px + pw / 2, py + 47, "LayerNorm（共享输入）", 9, PURPLE[3], 600, "middle"))
    # split
    p.append(line(px + pw / 2, py + 54, px + 66, py + 74, PURPLE[0], 1.4, marker="arrow-purple"))
    p.append(line(px + pw / 2, py + 54, px + pw - 66, py + 74, PURPLE[0], 1.4, marker="arrow-purple"))
    p.append(rect(px + 16, py + 74, 100, 28, BLUE[1], BLUE[2], 8))
    p.append(text(px + 66, py + 92, "Attention", 9.5, BLUE[3], 700, "middle"))
    p.append(rect(px + pw - 116, py + 74, 100, 28, TEAL[1], TEAL[2], 8))
    p.append(text(px + pw - 66, py + 92, "MLP", 9.5, TEAL[3], 700, "middle"))
    p.append(line(px + 66, py + 102, px + 66, py + 128, BLUE[0], 1.2, marker="arrow-blue"))
    p.append(line(px + pw - 66, py + 102, px + pw - 66, py + 128, TEAL[0], 1.2, marker="arrow-teal"))
    p.append(rect(px + 46, py + 128, pw - 92, 24, "#f8fafc", GRID, 8))
    p.append(text(px + pw / 2, py + 144, "+ residual（相加）", 9, BODY, 600, "middle"))
    p.append(line(px + pw / 2, py + 152, px + pw / 2, py + 168, LINE, 1.2, marker="arrow-gray"))
    p.append(text(px + pw / 2, py + 186, "y", 10, BODY, 600, "middle"))
    p.append(text(px + pw / 2, py + 212, "融合 attention 与 MLP 的输入矩阵乘", 8.5, MUTED, 400, "middle"))
    p.append(text(px + pw / 2, py + 228, "论文称大规模下约快 15%", 8.5, MUTED, 400, "middle"))

    # six changes
    changes = [
        ("SwiGLU", "MLP 三次矩阵乘", BLUE),
        ("并行层", "约 15% 加速", PURPLE),
        ("MQA", "共享 KV，解码更省", TEAL),
        ("RoPE", "长序列更好", ORANGE),
        ("共享嵌入", "输入输出同矩阵", BLUE),
        ("无 bias", "训练更稳", GRAY),
    ]
    for i, (name, sub, color) in enumerate(changes):
        x = 24 + i * 120
        p.append(rect(x, 360, 110, 62, color[1], color[2], 10))
        p.append(text(x + 55, 383, name, 11, color[3], 700, "middle"))
        p.append(text(x + 55, 401, sub, 7.8, MUTED, 400, "middle"))

    p.append(rect(24, 434, 702, 26, "#f8fafc", GRID, 8))
    p.append(text(375, 451, "256k 词表：无损可逆，保留空白，数字拆成单个 digit token", 8.8, MUTED, 400, "middle"))
    return "".join(p)


def fig04_data():
    """Data mixture and language split."""
    w, h = 750, 450
    p = [header(
        w, h,
        "780B token 的六种来源",
        "单 epoch，同一套打乱顺序；英语占近 78%，非英语约 22%",
    )]

    # left: source bars
    p.append(text(36, 106, "数据来源", 12, INK, 700))
    sources = [
        ("社交对话", 50, BLUE),
        ("过滤网页", 27, TEAL),
        ("书籍", 13, ORANGE),
        ("GitHub", 5, PURPLE),
        ("Wikipedia", 4, GREEN),
        ("新闻", 1, GRAY),
    ]
    max_w = 300
    for i, (name, value, color) in enumerate(sources):
        y = 124 + i * 31
        p.append(text(36, y + 13, name, 9.5, BODY, 500))
        p.append(rect(126, y, max_w, 20, "#f1f5f9", None, 5))
        p.append(rect(126, y, max_w * value / 50, 20, color[0], None, 5))
        p.append(text(126 + max(12, max_w * value / 50) + 8, y + 14, f"{value}%", 9, color[3], 700))

    # right: language donut-ish bars
    p.append(text(462, 106, "语言分布（非代码）", 12, INK, 700))
    langs = [
        ("英语", 78.0, 300, BLUE),
        ("德语", 3.5, 13.5, TEAL),
        ("法语", 3.25, 12.5, TEAL),
        ("西班牙语", 2.1, 8.1, ORANGE),
        ("其他 100+ 种", 13.15, 50.6, GRAY),
    ]
    for i, (name, value, width, color) in enumerate(langs):
        y = 124 + i * 33
        p.append(text(462, y + 12, name, 9, BODY, 500))
        p.append(rect(540, y, 170, 16, "#f1f5f9", None, 5))
        p.append(rect(540, y, max(6, 170 * width / 300), 16, color[0], None, 5))
        if width >= 300:
            p.append(text(702, y + 12, f"{value}%", 8.5, "#ffffff", 700, "end"))
        else:
            p.append(text(716, y + 12, f"{value}%", 8.5, color[3], 700, "end"))

    p.append(rect(24, 312, 340, 96, "#f8fafc", GRID, 10))
    p.append(text(40, 334, "代码数据", 10.5, INK, 700))
    p.append(text(40, 356, "196 GB 原始代码，24 种语言", 9, BODY, 400))
    p.append(text(40, 374, "39B token，其中 Python 约 2.7B", 9, BODY, 400))
    p.append(text(40, 392, "按许可证过滤，Levenshtein 去重", 9, MUTED, 400))

    p.append(rect(386, 312, 340, 96, "#fff7ed", ORANGE[2], 10))
    p.append(text(402, 334, "三个边界", 10.5, ORANGE[3], 700))
    p.append(text(402, 356, "社交对话占 50%，风格影响未拆解", 9, BODY, 400))
    p.append(text(402, 374, "780B 后部分子集开始重复", 9, BODY, 400))
    p.append(text(402, 392, "没有做数据配比消融", 9, MUTED, 400))

    p.append(text(375, 432, "数据质量是 PaLM 的一部分，不是背景条件；但论文无法单独归因它的贡献", 9.5, MUTED, 400, "middle"))
    return "".join(p)


def fig05_scaling():
    """Avg NLG/NLU and MMLU across scales."""
    w, h = 750, 460
    p = [header(
        w, h,
        "规模收益：三个点，两条曲线",
        "多数任务对数线性提升；但三个点不足以证明幂律，也不足以外推所有任务",
    )]

    # left chart
    x0, x1 = 70, 410
    y0, y1 = 360, 120
    p.append(line(x0, y0, x1, y0, LINE, 1.4))
    p.append(line(x0, y0, x0, y1, LINE, 1.4))
    for v in (40, 50, 60, 70, 80):
        y = y0 - (v - 40) / 40 * (y0 - y1)
        p.append(line(x0 - 4, y, x0, y, LINE, 1))
        p.append(text(x0 - 8, y + 3, str(v), 8, MUTED, 400, "end"))
    p.append(text(x0 + 170, 392, "模型规模（对数间距）", 9, MUTED, 400, "middle"))
    p.append(text(30, 240, "分数", 9, MUTED, 400, "middle"))

    xs = [90, 230, 370]
    labels = ["8B", "62B", "540B"]
    for x, label in zip(xs, labels):
        p.append(text(x, y0 + 18, label, 8.5, BODY, 600, "middle"))

    def py(v):
        return y0 - (v - 40) / 40 * (y0 - y1)

    nlg = [41.5, 57.7, 63.9]
    nlu = [59.2, 67.3, 74.7]
    p.append(polyline(" ".join(f"{x},{py(v)}" for x, v in zip(xs, nlg)),
                      BLUE[0], 2.2))
    p.append(polyline(" ".join(f"{x},{py(v)}" for x, v in zip(xs, nlu)),
                      TEAL[0], 2.2))
    for x, v in zip(xs, nlg):
        p.append(circle(x, py(v), 4, "#ffffff", BLUE[0], 2))
        p.append(text(x, py(v) - 10, f"{v}", 8.5, BLUE[3], 700, "middle"))
    for x, v in zip(xs, nlu):
        p.append(circle(x, py(v), 4, "#ffffff", TEAL[0], 2))
        p.append(text(x, py(v) - 10, f"{v}", 8.5, TEAL[3], 700, "middle"))

    # GPT-3 reference
    p.append(line(x0 + 6, py(52.9), x1 - 6, py(52.9), RED[0], 1.2, dashed=True))
    p.append(text(x0 + 8, py(52.9) - 6, "GPT-3 NLG 52.9", 8, RED[3], 500))
    p.append(line(x0 + 6, py(65.4), x1 - 6, py(65.4), RED[0], 1.2, dashed=True))
    p.append(text(x0 + 8, py(65.4) - 6, "GPT-3 NLU 65.4", 8, RED[3], 500))

    p.append(rect(72, 404, 12, 4, BLUE[0], None, 0))
    p.append(text(90, 409, "平均 NLG", 8.5, BODY, 400))
    p.append(rect(170, 404, 12, 4, TEAL[0], None, 0))
    p.append(text(188, 409, "平均 NLU", 8.5, BODY, 400))

    # right chart MMLU
    p.append(text(470, 106, "MMLU 5-shot", 12, INK, 700))
    bx0, bw = 482, 210
    bars = [
        ("8B", 25.3, GRAY),
        ("62B", 53.7, TEAL),
        ("540B", 69.3, BLUE),
    ]
    for i, (label, value, color) in enumerate(bars):
        y = 140 + i * 56
        p.append(text(bx0, y + 14, label, 9.5, BODY, 600))
        p.append(rect(bx0 + 44, y, bw, 22, "#f1f5f9", None, 5))
        p.append(rect(bx0 + 44, y, bw * value / 100, 22, color[0], None, 5))
        p.append(text(bx0 + 48 + bw * value / 100, y + 15, f"{value}", 9.5, color[3], 700))

    p.append(line(bx0 + 44 + bw * 0.675, 130, bx0 + 44 + bw * 0.675, 320, RED[0], 1.3, dashed=True))
    p.append(text(bx0 + 44 + bw * 0.675 + 5, 128, "Chinchilla 67.5", 8, RED[3], 500))

    p.append(rect(470, 340, 256, 86, "#f8fafc", GRID, 10))
    p.append(text(486, 362, "读图提醒", 10, INK, 700))
    p.append(text(486, 381, "只有 8B / 62B / 540B 三个点", 8.8, BODY, 400))
    p.append(text(486, 399, "62B 实际训了 795B token", 8.8, BODY, 400))
    p.append(text(486, 417, "主结果用最终 checkpoint，不是最佳", 8.8, MUTED, 400))

    p.append(text(375, 446, "规模收益很强，但“三个点 + 一条线”不是严格的外推证明", 9.5, MUTED, 400, "middle"))
    return "".join(p)


def fig06_cot():
    """GSM8K bars and error analysis."""
    w, h = 750, 450
    p = [header(
        w, h,
        "GSM8K：规模 × 思维链的乘法效应",
        "540B 不用 CoT 只有 17%；62B 用 CoT 只有 33%；两者都有才到 54% / 58%",
    )]

    rows = [
        ("540B，不用 CoT", 17, GRAY),
        ("62B，用 CoT", 33, ORANGE),
        ("GPT-3，微调 + CoT + 计算器 + 验证器", 55, RED),
        ("540B，用 CoT", 54, BLUE),
        ("540B，用 CoT + 计算器", 58, BLUE),
    ]
    x0, bw = 280, 300
    for i, (label, value, color) in enumerate(rows):
        y = 112 + i * 52
        p.append(text(36, y + 17, label, 9.2, BODY, 600))
        p.append(rect(x0, y, bw, 26, "#f1f5f9", None, 6))
        p.append(rect(x0, y, bw * value / 60, 26, color[0], None, 6))
        p.append(text(x0 + bw * value / 60 + 8, y + 18, f"{value}%", 10, color[3], 700))

    # bracket for PaLM
    p.append(text(36, 390, "误差分析：62B 在 150 道题里错 45 道，540B 修复了：", 9.5, INK, 700))
    fixes = [
        ("缺一步推理", "12 / 18", TEAL),
        ("语义理解", "6 / 20", BLUE),
        ("其他", "4 / 7", PURPLE),
    ]
    for i, (label, value, color) in enumerate(fixes):
        x = 36 + i * 226
        p.append(rect(x, 402, 206, 34, color[1], color[2], 8))
        p.append(text(x + 10, 423, label, 9, color[3], 600))
        p.append(text(x + 196, 423, value, 9.5, color[3], 700, "end"))

    p.append(text(375, 106, "GSM8K 8-shot 准确率", 10.5, MUTED, 400, "middle"))
    return "".join(p)


def fig07_bigbench():
    """Discontinuous improvement on logical sequence and proverbs."""
    w, h = 750, 450
    p = [header(
        w, h,
        "BIG-bench：不连续跃迁",
        "logical sequence 从 13% → 25% → 87%，比 8B→62B 的线性外推高 50 个点",
    )]

    # chart
    x0, x1 = 76, 430
    y0, y1 = 340, 120
    p.append(line(x0, y0, x1, y0, LINE, 1.4))
    p.append(line(x0, y0, x0, y1, LINE, 1.4))
    for v in (0, 20, 40, 60, 80, 100):
        y = y0 - v / 100 * (y0 - y1)
        p.append(line(x0 - 4, y, x0, y, LINE, 1))
        p.append(text(x0 - 8, y + 3, str(v), 8, MUTED, 400, "end"))
    xs = [110, 250, 390]
    for x, label in zip(xs, ["8B", "62B", "540B"]):
        p.append(text(x, y0 + 18, label, 8.5, BODY, 600, "middle"))
    p.append(text(250, 372, "模型规模", 9, MUTED, 400, "middle"))
    p.append(text(76, 102, "归一化准确率（%）", 9, MUTED, 400))

    def py(v):
        return y0 - v / 100 * (y0 - y1)

    vals = [13, 25, 87]
    p.append(polyline(" ".join(f"{x},{py(v)}" for x, v in zip(xs, vals)), BLUE[0], 2.4))
    for x, v in zip(xs, vals):
        p.append(circle(x, py(v), 5, "#ffffff", BLUE[0], 2.2))
        p.append(text(x, py(v) - 12, f"{v}%", 10, BLUE[3], 700, "middle"))

    # extrapolation
    p.append(line(xs[1], py(25), xs[2], py(37), RED[0], 1.4, dashed=True))
    p.append(circle(xs[2], py(37), 4, "#ffffff", RED[0], 1.8))
    p.append(text(xs[2] + 8, py(37) + 4, "线性外推 37%", 8, RED[3], 500))
    p.append(line(xs[2] + 26, py(37), xs[2] + 26, py(87), ORANGE[0], 1.2, marker="arrow-orange"))
    p.append(text(xs[2] + 34, (py(37) + py(87)) / 2, "+50", 12, ORANGE[3], 700))

    # right stats
    p.append(text(490, 106, "150 个任务上的分布", 10.5, INK, 700))
    stats = [
        ("25%", "不连续 > +10 点", TEAL),
        ("15%", "不连续 > +20 点", BLUE),
        ("35%", "人类平均仍更高", ORANGE),
        ("3 / 24", "BIG-bench Lite 超过最好人类", RED),
    ]
    for i, (value, label, color) in enumerate(stats):
        y = 126 + i * 48
        p.append(rect(480, y, 240, 38, color[1], color[2], 8))
        p.append(text(494, y + 24, value, 13, color[3], 700))
        p.append(text(548, y + 24, label, 8.5, BODY, 500))

    p.append(rect(480, 330, 240, 76, "#f8fafc", GRID, 10))
    p.append(text(494, 352, "english proverbs", 9.5, INK, 700))
    p.append(text(494, 372, "62B 25% → 540B 87%", 9, BODY, 400))
    p.append(text(494, 390, "抽象隐喻理解在 540B 才“长出来”", 8.5, MUTED, 400))

    p.append(text(375, 420, "“不连续”是对数线性外推的残差，不是能力从 0 到 1 的严格证明", 9.2, MUTED, 400, "middle"))
    return "".join(p)


def fig08_limits():
    """2x2 matrix: what scale buys, what needs help, what remains, what worsens."""
    w, h = 750, 460
    p = [header(
        w, h,
        "规模买到了什么，没买到什么",
        "规模是必要不充分条件：有些能力要配合提示，有些风险不会自动消失",
    )]

    quads = [
        ("明显提升", "知识、语言建模、代码", [
            "TriviaQA 81.4 / NQ 39.6",
            "MMLU 69.3，超过 Chinchilla 67.5",
            "HumanEval pass@1 26.2，PaLM-Coder 36.0",
        ], GREEN),
        ("需要配合", "多步推理、部分语言对", [
            "540B 不用 CoT：GSM8K 17%",
            "540B + CoT + 计算器：58%",
            "62B→540B 翻译跃迁 13–17 BLEU",
        ], BLUE),
        ("提升但不够", "多语言、偏见", [
            "non-English 只占 22%",
            "Winogender 79.4%（人类 95.9%）",
            "gotcha 样本仍明显更差",
        ], ORANGE),
        ("不会自动消失", "记忆、毒性、污染", [
            "540B 记忆 2.4% 训练数据",
            "62B/540B 毒性略高于 8B",
            "10/29 基准有部分污染",
        ], RED),
    ]
    for i, (tag, title, items, color) in enumerate(quads):
        col = i % 2
        row = i // 2
        x = 30 + col * 352
        y = 100 + row * 160
        p.append(rect(x, y, 338, 142, color[1], color[2], 12))
        p.append(rect(x, y, 4, 142, color[0], None, 2))
        p.append(text(x + 16, y + 24, tag, 9.5, color[3], 600))
        p.append(text(x + 16, y + 48, title, 13.5, INK, 700))
        for j, item in enumerate(items):
            p.append(bullet(x + 18, y + 78 + j * 21, item, color[0], 8.8))

    p.append(rect(30, 430, 690, 22, "#f8fafc", GRID, 8))
    p.append(text(375, 445, "读法：不要问“规模有没有用”，要问“这个能力需要规模之外的什么”", 9, MUTED, 400, "middle"))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview.svg": fig01_overview(),
        "fig02-pathways.svg": fig02_pathways(),
        "fig03-architecture.svg": fig03_architecture(),
        "fig04-data.svg": fig04_data(),
        "fig05-scaling.svg": fig05_scaling(),
        "fig06-cot.svg": fig06_cot(),
        "fig07-bigbench.svg": fig07_bigbench(),
        "fig08-limits.svg": fig08_limits(),
    }
    for name, svg in figures.items():
        (IMG_DIR / name).write_text(svg, encoding="utf-8")
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
