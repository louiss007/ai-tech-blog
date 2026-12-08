#!/usr/bin/env python3
"""Generate the 16 WeChat diagrams for the PEFT series.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import math
from pathlib import Path
from statistics import NormalDist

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

COLORS = [BLUE, TEAL, ORANGE, PURPLE, RED, GRAY]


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
    {text(width / 2, 44, title, 25, INK, 700, "middle")}
    {text(width / 2, 72, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 12, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=17, body_size=12):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 16, y + 34, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 16, y + 60 + i * 21, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


def normal_points(x, y, w, h, n=80):
    pts = []
    for i in range(n + 1):
        t = -3 + 6 * i / n
        v = math.exp(-0.5 * t * t)
        pts.append(f"{x + w * i / n:.1f},{y + h * (1 - v):.1f}")
    return " ".join(pts)


def quantile_lines(x, y, w, h, probs, color):
    nd = NormalDist()
    out = []
    for p in probs:
        t = nd.inv_cdf(p)
        xx = x + (max(-3, min(3, t)) + 3) / 6 * w
        out.append(line(xx, y, xx, y + h, color, 1.4))
    return "".join(out)


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "全量微调的训练状态账本", "7B 模型仅权重、梯度、优化器就约 110GB")]
    x0, y0, bw, bh = 60, 118, 630, 54
    segs = [
        ("权重 2B", 2, BLUE),
        ("梯度 2B", 2, TEAL),
        ("主权重 4B", 4, ORANGE),
        ("Adam m 4B", 4, PURPLE),
        ("Adam v 4B", 4, RED),
    ]
    total = sum(s[1] for s in segs)
    x = x0
    for label, share, color in segs:
        sw = bw * share / total
        p.append(rect(x, y0, sw, bh, color[1], color[2], 4))
        p.append(text(x + sw / 2, y0 + 33, label, 11, color[3], 600, "middle"))
        x += sw
    p.append(text(x0, y0 - 8, "每个参数约 16 字节", 12, MUTED))
    p.append(text(x0 + bw, y0 - 8, "越大越贵", 12, MUTED, 400, "end"))

    cards = [("7B", "≈110GB", "单卡放不下"), ("13B", "≈210GB", "必须多卡"), ("70B", "≈1.1TB", "集群级")]
    for i, (name, value, note) in enumerate(cards):
        cx = 35 + i * 235
        p.append(rect(cx, 225, 210, 115, GRAY[1], GRAY[2], 14))
        p.append(text(cx + 16, 257, name, 18, GRAY[3], 700))
        p.append(text(cx + 16, 292, value, 22, BLUE[0], 700))
        p.append(text(cx + 16, 320, note, 12, MUTED))
    p.append(pill(250, 360, 250, 32, "还没算激活值", ORANGE, 12))
    p.append(footer("真实训练占用通常更高；长上下文时激活值可能再翻倍", 412))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "PEFT 方法光谱", "都在冻结基座，区别是把增量放在哪里")]
    cols = [
        ("加性", ["Adapter", "Prefix", "Prompt"], BLUE),
        ("选择性", ["BitFit", "Mask"], TEAL),
        ("重参数化", ["LoRA", "DoRA", "LoKr"], ORANGE),
        ("表示", ["ReFT", "LoReFT"], PURPLE),
    ]
    for i, (title, items, color) in enumerate(cols):
        x = 30 + i * 180
        p.append(rect(x, 105, 165, 250, color[1], color[2], 14))
        p.append(rect(x, 105, 165, 6, color[0], None, 3))
        p.append(text(x + 16, 140, title, 18, color[3], 700))
        p.append(text(x + 16, 166, "代表方法", 11, MUTED))
        for j, item in enumerate(items):
            p.append(pill(x + 16, 185 + j * 44, 133, 30, item, color, 12))
    p.append(line(60, 380, 690, 380, LINE, 2, marker="arrow"))
    p.append(text(60, 400, "参数更多、改结构", 11, MUTED))
    p.append(text(690, 400, "参数更少、改表示", 11, MUTED, 400, "end"))
    p.append(footer("参数效率与表达能力，是一组交换", 425))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "一份基座，多个适配器", "存储从任务数 × 模型大小，变成 1 + 任务数 × 适配器")]
    p.append(rect(35, 102, 320, 280, GRAY[1], GRAY[2], 14))
    p.append(text(55, 134, "全量微调", 18, GRAY[3], 700))
    p.append(text(55, 158, "每个任务一份 14GB", 12, MUTED))
    for i in range(4):
        y = 178 + i * 48
        p.append(rect(65, y, 260, 36, "#ffffff", GRAY[2], 8))
        p.append(text(80, y + 23, f"任务 {chr(65 + i)}", 13, GRAY[3], 600))
        p.append(text(305, y + 23, "14GB", 12, MUTED, 400, "end"))
    p.append(rect(395, 102, 320, 280, BLUE[1], BLUE[2], 14))
    p.append(text(415, 134, "基座 + 适配器", 18, BLUE[3], 700))
    p.append(text(415, 158, "基座只存一份", 12, MUTED))
    p.append(rect(425, 176, 260, 46, BLUE[0], None, 8))
    p.append(text(440, 205, "基座 14GB", 13, "#ffffff", 700))
    for i in range(4):
        y = 240 + i * 32
        p.append(rect(465, y, 180, 24, "#ffffff", BLUE[2], 6))
        p.append(text(555, y + 17, f"适配器 {chr(65 + i)} 80MB", 11, BLUE[3], 600, "middle"))
    p.append(footer("10 个任务：约 140GB vs 14.8GB", 412))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "LoRA 把权重更新拆成两个小矩阵", "W0 冻结，只训练 B 和 A")]
    p.append(rect(40, 120, 150, 180, GRAY[1], GRAY[2], 8))
    p.append(text(115, 205, "W0", 22, GRAY[3], 700, "middle"))
    p.append(text(115, 232, "d × k", 12, MUTED, 400, "middle"))
    p.append(text(115, 255, "冻结", 12, RED[3], 600, "middle"))
    p.append(text(215, 220, "+", 28, MUTED, 400, "middle"))
    p.append(rect(240, 120, 55, 180, BLUE[1], BLUE[2], 8))
    p.append(text(267, 205, "B", 20, BLUE[3], 700, "middle"))
    p.append(text(267, 232, "d × r", 11, MUTED, 400, "middle"))
    p.append(text(310, 220, "·", 28, MUTED, 400, "middle"))
    p.append(rect(330, 180, 150, 55, BLUE[1], BLUE[2], 8))
    p.append(text(405, 207, "A", 18, BLUE[3], 700, "middle"))
    p.append(text(405, 227, "r × k", 11, MUTED, 400, "middle"))
    p.append(text(505, 220, "=", 28, MUTED, 400, "middle"))
    p.append(rect(530, 120, 150, 180, ORANGE[1], ORANGE[2], 8))
    p.append(text(605, 205, "ΔW", 22, ORANGE[3], 700, "middle"))
    p.append(text(605, 232, "d × k", 12, MUTED, 400, "middle"))
    p.append(text(267, 325, "r 很小", 12, BLUE[3], 600, "middle"))
    p.append(pill(240, 345, 260, 34, "h = W0·x + (α/r)·B·A·x", GRAY, 12))
    p.append(footer("r << min(d,k)；训练只更新 B、A，W0 保持冻结", 412))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(w, h, "参数量到底省多少", "以 4096×4096 线性层为例")]
    p.append(text(60, 112, "全量", 13, GRAY[3], 700))
    p.append(rect(150, 96, 480, 26, GRAY[2], GRAY[2], 4))
    p.append(text(640, 115, "16.7M", 12, GRAY[3], 700))
    p.append(line(60, 140, 690, 140, LINE, 1, dashed=True))
    p.append(text(60, 166, "LoRA（单独刻度）", 12, MUTED))
    rows = [("r=64", 0.52, 480), ("r=16", 0.13, 130), ("r=8", 0.065, 65), ("r=4", 0.033, 33)]
    for i, (label, value, barw) in enumerate(rows):
        y = 190 + i * 45
        p.append(text(80, y + 18, label, 13, BLUE[3], 700))
        p.append(rect(150, y, barw, 24, BLUE[0], None, 4))
        p.append(text(158 + barw, y + 17, f"{value:.2f}M", 11, BLUE[3], 600))
    p.append(pill(245, 355, 260, 30, "r=16 仅占全量的 0.78%", ORANGE, 11))
    p.append(footer("r 从 4 到 64，参数量仍远小于全量", 414))
    return "".join(p)


def fig06():
    w, h = 750, 430
    p = [header(w, h, "训练时两条路，推理时一条路", "合并后结构与原模型完全一致")]
    p.append(text(40, 105, "训练", 15, INK, 700))
    p.append(pill(45, 145, 50, 30, "x", GRAY, 12))
    p.append(line(95, 160, 180, 125, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(95, 160, 180, 200, ORANGE[0], 2, marker="arrow-orange"))
    p.append(rect(185, 100, 160, 50, GRAY[1], GRAY[2], 8))
    p.append(text(265, 122, "W0", 16, GRAY[3], 700, "middle"))
    p.append(text(265, 141, "冻结", 11, RED[3], 600, "middle"))
    p.append(rect(185, 185, 85, 40, BLUE[1], BLUE[2], 8))
    p.append(text(227, 210, "A", 15, BLUE[3], 700, "middle"))
    p.append(rect(290, 185, 85, 40, BLUE[1], BLUE[2], 8))
    p.append(text(332, 210, "B", 15, BLUE[3], 700, "middle"))
    p.append(text(280, 217, "·", 18, MUTED, 400, "middle"))
    p.append(line(375, 205, 390, 205, ORANGE[0], 2, marker="arrow-orange"))
    p.append(pill(390, 188, 70, 34, "α/r", ORANGE, 11))
    p.append(line(345, 130, 500, 160, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(460, 205, 500, 180, ORANGE[0], 2, marker="arrow-orange"))
    p.append(f'<circle cx="510" cy="170" r="18" fill="#ffffff" stroke="{LINE}" stroke-width="2"/>')
    p.append(text(510, 176, "+", 20, MUTED, 400, "middle"))
    p.append(line(528, 170, 575, 170, LINE, 2, marker="arrow"))
    p.append(text(585, 176, "h", 16, INK, 700))

    p.append(line(40, 260, 710, 260, LINE, 1, dashed=True))
    p.append(text(40, 292, "推理", 15, INK, 700))
    p.append(pill(45, 330, 50, 30, "x", GRAY, 12))
    p.append(line(95, 345, 180, 345, LINE, 2, marker="arrow"))
    p.append(rect(185, 315, 300, 60, ORANGE[1], ORANGE[2], 10))
    p.append(text(335, 340, "W = W0 + (α/r)·B·A", 14, ORANGE[3], 700, "middle"))
    p.append(text(335, 360, "合并成一个普通线性层", 11, MUTED, 400, "middle"))
    p.append(line(485, 345, 570, 345, LINE, 2, marker="arrow"))
    p.append(text(580, 351, "h", 16, INK, 700))
    p.append(footer("合并后零额外延迟；多适配器也可以保留不合并", 412))
    return "".join(p)


def fig07():
    w, h = 750, 430
    p = [header(w, h, "LoRA 工程流水线", "配置只是开始，数据、合并和评估决定成败")]
    stages = [
        ("数据", "格式 / 去重 / mask", BLUE),
        ("配置", "r / alpha / 模块", TEAL),
        ("训练", "bf16 / 检查点", ORANGE),
        ("评估", "任务 / 回归", PURPLE),
        ("合并/服务", "merge / adapter", RED),
    ]
    xs = [25, 170, 315, 460, 605]
    for (name, note, color), x in zip(stages, xs):
        p.append(pill(x, 125, 120, 46, name, color, 14))
        p.append(text(x + 60, 196, note.split(" / ")[0], 11, MUTED, 400, "middle"))
        p.append(text(x + 60, 214, note.split(" / ")[1], 11, MUTED, 400, "middle"))
        if x < 605:
            p.append(line(x + 122, 148, x + 142, 148, LINE, 2, marker="arrow"))
    p.append(polyline("520,245 520,270 210,270 210,250", PURPLE[0], dashed=True, marker="arrow-purple"))
    p.append(text(260, 264, "不达标就回炉", 11, PURPLE[3], 600))
    p.append(rect(85, 300, 580, 56, GRAY[1], GRAY[2], 12))
    p.append(text(375, 324, "先小数据、小秩跑通，再逐步放大", 14, GRAY[3], 600, "middle"))
    p.append(text(375, 345, "固定数据版本、基座版本和评测口径", 11, MUTED, 400, "middle"))
    p.append(footer("实验记录不是文档，是复现和回滚的依据", 412))
    return "".join(p)


def fig08():
    w, h = 750, 430
    p = [header(w, h, "三种部署形态", "合并、热插拔、多 LoRA 批处理")]
    cards = [
        ("合并部署", ["一任务一模型", "延迟最低", "存储最贵"], BLUE),
        ("适配器热插拔", ["基座常驻", "按请求切换", "有加载开销"], TEAL),
        ("多 LoRA 批处理", ["一个 batch", "混合适配器", "吞吐最高"], ORANGE),
    ]
    for i, (title, lines, color) in enumerate(cards):
        x = 35 + i * 235
        p.append(card(x, 105, 210, 250, title, lines, color, 17, 13))
    p.append(pill(215, 365, 320, 32, "按任务数、QPS 和显存选择", GRAY, 12))
    p.append(footer("多任务不等于多份基座；多租户才需要多 LoRA 调度", 414))
    return "".join(p)


def fig09():
    w, h = 750, 430
    p = [header(w, h, "QLoRA 的三件套", "4-bit 基座 + 双重量化 + 分页优化器")]
    items = [
        ("NF4", "冻结基座压到 4-bit；按正态分布分位量化", BLUE),
        ("Double Quantization", "再量化 absmax 常数；省 0.373 bit/参数", TEAL),
        ("Paged Optimizer", "显存尖峰时换出到 CPU；避免 OOM", ORANGE),
    ]
    for i, (title, note, color) in enumerate(items):
        y = 105 + i * 93
        p.append(rect(35, y, 680, 70, color[1], color[2], 12))
        p.append(rect(35, y, 8, 70, color[0], None, 4))
        p.append(text(60, y + 30, title, 17, color[3], 700))
        p.append(text(60, y + 53, note, 12, BODY))
    p.append(pill(210, 372, 330, 30, "65B 模型可跑单张 48GB", ORANGE, 11))
    p.append(footer("省的是基座权重；激活值仍然随序列长度和 batch 增长", 418))
    return "".join(p)


def fig10():
    w, h = 750, 430
    p = [header(w, h, "NF4 与 INT4 的分桶方式", "权重近似正态分布，分位量化更懂它")]
    panels = [
        (35, "INT4：等宽分桶", [i / 16 for i in range(1, 16)], BLUE, "尾部浪费", "0 附近不够细"),
        (385, "NF4：等概率分桶", [i / 16 for i in range(1, 16)], ORANGE, "每桶概率接近", "0 附近更细"),
    ]
    for x0, title, probs, color, note1, note2 in panels:
        p.append(rect(x0, 100, 330, 250, color[1], color[2], 12))
        p.append(text(x0 + 16, 130, title, 16, color[3], 700))
        cx, cy, cw, ch = x0 + 30, 155, 270, 145
        p.append(polyline(normal_points(cx, cy, cw, ch), color[0], 2))
        p.append(line(cx, cy + ch, cx + cw, cy + ch, LINE, 1.5))
        if title.startswith("INT4"):
            for i in range(1, 16):
                xx = cx + cw * i / 16
                p.append(line(xx, cy, xx, cy + ch, color[0], 1.2))
        else:
            p.append(quantile_lines(cx, cy, cw, ch, probs, color[0]))
        p.append(text(cx, cy + ch + 26, note1, 11, color[3], 600))
        p.append(text(cx + cw, cy + ch + 26, note2, 11, color[3], 600, "end"))
    p.append(footer("NF4 在 4-bit 下保留更多有效信息；量化误差仍要评估", 412))
    return "".join(p)


def fig11():
    w, h = 750, 430
    p = [header(w, h, "4-bit 基座把门槛打下来", "BF16 与 4-bit 的权重显存对比")]
    p.append(rect(500, 92, 18, 12, BLUE[0], None, 2))
    p.append(text(524, 103, "BF16", 11, MUTED))
    p.append(rect(590, 92, 18, 12, ORANGE[0], None, 2))
    p.append(text(614, 103, "4-bit", 11, MUTED))
    rows = [
        ("7B", 14, 3.5, 120),
        ("13B", 26, 6.5, 205),
        ("65B", 130, 32.5, 290),
    ]
    max_w = 480
    for name, bf16, q4, y in rows:
        p.append(text(70, y + 13, name, 15, INK, 700))
        p.append(rect(150, y, bf16 / 130 * max_w, 22, BLUE[0], None, 4))
        p.append(text(158 + bf16 / 130 * max_w, y + 16, f"{bf16}GB", 11, BLUE[3], 600))
        p.append(rect(150, y + 30, q4 / 130 * max_w, 22, ORANGE[0], None, 4))
        p.append(text(158 + q4 / 130 * max_w, y + 46, f"{q4}GB", 11, ORANGE[3], 600))
    p.append(pill(190, 355, 370, 30, "65B：130GB → 32.5GB", GRAY, 11))
    p.append(footer("还不含激活值；实际能否跑起来要看序列长度和 batch", 414))
    return "".join(p)


def fig12():
    w, h = 750, 430
    p = [header(w, h, "其他 PEFT 方法，各自改哪里", "Adapter 改结构，Prefix 改上下文，IA3 改激活")]
    cards = [
        ("Adapter", ["瓶颈 MLP", "2%–4% 参数", "推理有延迟"], BLUE),
        ("Prefix", ["每层 K/V 前缀", "约 0.1% 参数", "占上下文"], TEAL),
        ("Prompt", ["输入软提示", "<0.01% 参数", "大模型才有效"], ORANGE),
        ("IA³", ["缩放 K/V/FFN", "约 0.01% 参数", "可合并"], PURPLE),
        ("BitFit", ["只训 bias", "约 0.08% 参数", "简单基线"], RED),
        ("DoRA", ["幅度 + 方向", "同 LoRA 参数", "低秩更强"], GRAY),
    ]
    for i, (title, lines, color) in enumerate(cards):
        x = 35 + (i % 3) * 235
        y = 105 + (i // 3) * 150
        p.append(card(x, y, 210, 130, title, lines, color, 16, 12))
    p.append(footer("没有全能方法，只有不同的交换", 412))
    return "".join(p)


def fig13():
    w, h = 750, 430
    p = [header(w, h, "PEFT 选型决策树", "先看显存，再看任务，最后看服务形态")]
    p.append(rect(285, 100, 180, 46, GRAY[1], GRAY[2], 10))
    p.append(text(375, 120, "显存够 BF16 LoRA？", 12, GRAY[3], 700, "middle"))
    p.append(text(375, 137, "24GB 跑 7B 是常见起点", 11, MUTED, 400, "middle"))
    p.append(line(330, 146, 180, 190, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(420, 146, 570, 190, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(245, 164, "是", 12, BLUE[3], 700))
    p.append(text(505, 164, "否", 12, ORANGE[3], 700))
    p.append(rect(80, 190, 190, 46, BLUE[1], BLUE[2], 10))
    p.append(text(175, 210, "LoRA", 16, BLUE[3], 700, "middle"))
    p.append(text(175, 227, "全线性层 r=16 起步", 11, MUTED, 400, "middle"))
    p.append(rect(480, 190, 190, 46, ORANGE[1], ORANGE[2], 10))
    p.append(text(575, 210, "QLoRA", 16, ORANGE[3], 700, "middle"))
    p.append(text(575, 227, "4-bit 基座 + LoRA", 11, MUTED, 400, "middle"))
    p.append(line(140, 236, 90, 280, BLUE[0], 2, marker="arrow-blue"))
    p.append(line(210, 236, 260, 280, BLUE[0], 2, marker="arrow-blue"))
    p.append(rect(35, 280, 150, 62, "#ffffff", BLUE[2], 8))
    p.append(text(110, 303, "低秩不够？", 11, BLUE[3], 700, "middle"))
    p.append(text(110, 323, "DoRA / 增秩", 11, BODY, 400, "middle"))
    p.append(rect(205, 280, 150, 62, "#ffffff", BLUE[2], 8))
    p.append(text(280, 303, "多任务？", 11, BLUE[3], 700, "middle"))
    p.append(text(280, 323, "适配器池", 11, BODY, 400, "middle"))
    p.append(line(540, 236, 505, 280, ORANGE[0], 2, marker="arrow-orange"))
    p.append(rect(430, 280, 285, 62, "#ffffff", ORANGE[2], 8))
    p.append(text(572, 303, "质量不够？更大模型 / 全量", 11, ORANGE[3], 700, "middle"))
    p.append(text(572, 323, "太慢？减序列 / 换 BF16", 11, BODY, 400, "middle"))
    p.append(footer("先跑通，再放大；评估决定配置", 412))
    return "".join(p)


def fig14():
    w, h = 750, 430
    p = [header(w, h, "成本要算三本账", "训练、存储、推理，省的不是同一件事")]
    cards = [
        ("训练成本", ["GPU 小时 × 单价", "QLoRA 可能更慢", "看单位任务成本"], BLUE),
        ("存储成本", ["全量 14GB/任务", "LoRA 80MB/任务", "基座只存一份"], TEAL),
        ("推理成本", ["合并延迟最低", "热插拔有切换", "多 LoRA 看吞吐"], ORANGE),
    ]
    for i, (title, lines, color) in enumerate(cards):
        x = 35 + i * 235
        p.append(card(x, 105, 210, 250, title, lines, color, 17, 13))
    p.append(pill(170, 365, 410, 32, "PEFT 降低门槛，不自动降低所有成本", GRAY, 12))
    p.append(footer("比较单位任务成本，而不是单卡显存", 414))
    return "".join(p)


def fig15():
    w, h = 750, 430
    p = [header(w, h, "7B 实战：从数据到部署", "先跑通，再放大，最后用评估决定配置")]
    stages = [
        ("数据", "JSONL / chat template", BLUE),
        ("配置", "r=16 / all-linear", TEAL),
        ("训练", "bf16 / grad accum", ORANGE),
        ("评估", "任务 / 回归 / 安全", PURPLE),
        ("部署", "merge / adapter", RED),
    ]
    xs = [25, 170, 315, 460, 605]
    for (name, note, color), x in zip(stages, xs):
        p.append(pill(x, 120, 120, 46, name, color, 14))
        p.append(text(x + 60, 190, note.split(" / ")[0], 11, MUTED, 400, "middle"))
        p.append(text(x + 60, 208, note.split(" / ")[1], 11, MUTED, 400, "middle"))
        if x < 605:
            p.append(line(x + 122, 143, x + 142, 143, LINE, 2, marker="arrow"))
    p.append(polyline("520,235 520,258 210,258 210,240", PURPLE[0], dashed=True, marker="arrow-purple"))
    p.append(text(260, 252, "不达标就回炉", 11, PURPLE[3], 600))
    p.append(rect(55, 285, 640, 70, GRAY[1], GRAY[2], 12))
    p.append(text(75, 312, "先跑 50–100 步：loss 下降、显存稳定，再跑完整训练", 12, GRAY[3], 600))
    p.append(text(75, 337, "记录：实验 ID / 基座 / 数据版本 / 超参 / 指标 / 成本", 11, MUTED))
    p.append(footer("评估集要覆盖真实流量，不要只覆盖训练分布", 412))
    return "".join(p)


def fig16():
    w, h = 750, 430
    p = [header(w, h, "评估不能只看 loss", "六个层次，少一层都可能翻车")]
    cards = [
        ("训练损失", ["收敛 / 过拟合", "train vs val"], BLUE),
        ("任务指标", ["准确率 / F1", "BLEU / 通过率"], TEAL),
        ("生成质量", ["格式 / 语气", "事实性"], ORANGE),
        ("回归能力", ["通用问答", "安全 / 拒答"], PURPLE),
        ("鲁棒性", ["换 prompt", "换长度 / 语言"], RED),
        ("成本", ["延迟 / 吞吐", "显存 / 单价"], GRAY),
    ]
    for i, (title, lines, color) in enumerate(cards):
        x = 35 + (i % 3) * 235
        y = 105 + (i // 3) * 150
        p.append(card(x, y, 210, 130, title, lines, color, 16, 12))
    p.append(footer("至少 2–3 个种子；看长尾，不只看平均", 412))
    return "".join(p)


FIGS = [
    ("fig01-training-memory.svg", fig01),
    ("fig02-peft-spectrum.svg", fig02),
    ("fig03-base-vs-adapters.svg", fig03),
    ("fig04-lora-decomposition.svg", fig04),
    ("fig05-lora-params.svg", fig05),
    ("fig06-lora-merge.svg", fig06),
    ("fig07-engineering-pipeline.svg", fig07),
    ("fig08-deployment.svg", fig08),
    ("fig09-qlora-stack.svg", fig09),
    ("fig10-nf4-vs-int4.svg", fig10),
    ("fig11-qlora-memory.svg", fig11),
    ("fig12-other-methods.svg", fig12),
    ("fig13-decision-tree.svg", fig13),
    ("fig14-cost-model.svg", fig14),
    ("fig15-practical-loop.svg", fig15),
    ("fig16-evaluation.svg", fig16),
]


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, func in FIGS:
        path = IMG_DIR / name
        path.write_text(func(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
