#!/usr/bin/env python3
"""Generate the fourteen WeChat diagrams as SVG source files.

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


def text(
    x: float,
    y: float,
    value: str,
    size: int = 14,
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
    stroke: str | None = None,
    rx: int = 10,
) -> str:
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}/>'
    )


def line(
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    color: str = LINE,
    width: int = 2,
    dashed: bool = False,
    marker: str | None = None,
) -> str:
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(
    points: str,
    color: str = LINE,
    dashed: bool = False,
    marker: str | None = "arrow",
) -> str:
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="2"{dash}{mark}/>'
    )


def header(width: int, height: int, title: str, subtitle: str) -> str:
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


def footer(note: str, y: int) -> str:
    return f"""    {text(375, y, note, 13, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(
    x: float,
    y: float,
    w: float,
    h: float,
    title: str,
    lines: list[str],
    color: tuple[str, str, str, str],
    title_size: int = 17,
    body_size: int = 13,
) -> str:
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 16, y + 34, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 16, y + 62 + i * 22, item, body_size, BODY))
    return "".join(out)


def pill(
    x: float,
    y: float,
    w: float,
    h: float,
    label: str,
    color: tuple[str, str, str, str],
    size: int = 13,
) -> str:
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01() -> str:
    w, h = 750, 410
    p = [header(w, h, "推理成本的三重放大器", "请求量、上下文长度、调用次数，是相乘关系")]
    cards = [
        ("请求量", "×10", "推广到全公司", BLUE),
        ("上下文", "×2.2", "8 篇文档 + 多轮", ORANGE),
        ("Agent 调用", "×5", "规划、工具、观察", PURPLE),
    ]
    xs = [38, 278, 518]
    for x, (label, big, sub, color) in zip(xs, cards):
        p.append(rect(x, 108, 194, 158, color[1], color[2], 14))
        p.append(rect(x, 108, 194, 6, color[0], None, 3))
        p.append(text(x + 97, 142, label, 15, color[3], 600, "middle"))
        p.append(text(x + 97, 196, big, 34, color[0], 700, "middle"))
        p.append(text(x + 97, 236, sub, 12, MUTED, 400, "middle"))
    p.append(text(250, 195, "×", 24, LINE, 700, "middle"))
    p.append(text(490, 195, "×", 24, LINE, 700, "middle"))
    p.append(rect(38, 300, 674, 58, BLUE[1], BLUE[2], 12))
    p.append(text(375, 336, "总成本 ≈ 10 × 2.2 × 5 = 110 倍", 20, BLUE[3], 700, "middle"))
    p.append(footer("加机器是线性扩容，成本却是乘积增长", 390))
    return "".join(p)


def fig02() -> str:
    w, h = 750, 410
    p = [header(w, h, "用户感知的三段延迟", "首 Token、输出速度、长尾，是三种不同的等待")]
    p.append(rect(50, 128, 140, 44, ORANGE[1], ORANGE[2], 8))
    p.append(rect(190, 128, 430, 44, BLUE[1], BLUE[2], 8))
    p.append(rect(620, 128, 80, 44, GRAY[1], GRAY[2], 8))
    p.append(text(120, 155, "排队 + Prefill", 12, ORANGE[3], 600, "middle"))
    p.append(text(405, 155, "Decode 逐 Token", 12, BLUE[3], 600, "middle"))
    p.append(text(660, 155, "收尾", 12, GRAY[3], 600, "middle"))
    p.append(text(120, 118, "TTFT", 12, ORANGE[3], 700, "middle"))
    p.append(text(405, 118, "TPOT × N", 12, BLUE[3], 700, "middle"))
    p.append(line(50, 196, 700, 196, LINE, 2, marker="arrow"))
    p.append(text(700, 216, "时间", 11, MUTED, 400, "end"))
    callouts = [
        (38, "TTFT", "有没有反应", "> 3s 大量用户流失", ORANGE),
        (275, "TPOT", "跟不跟得上阅读", "> 150ms 明显卡顿", BLUE),
        (512, "P99", "高峰期稳不稳", "平均值会骗人", RED),
    ]
    for x, name, effect, detail, color in callouts:
        p.append(rect(x, 238, 200, 102, color[1], color[2], 12))
        p.append(text(x + 16, 264, name, 15, color[3], 700))
        p.append(text(x + 16, 290, effect, 13, BODY, 500))
        p.append(text(x + 16, 316, detail, 12, MUTED, 400))
    p.append(footer("真正影响口碑的，几乎总是长尾", 385))
    return "".join(p)


def fig03() -> str:
    w, h = 750, 500
    p = [header(w, h, "一次推理的流水线", "生成 N 个 Token，就要跑 N 次这个循环")]
    stages = [
        ("Tokenizer", "文本 → Token ID", BLUE),
        ("Embedding", "查表 + 位置编码", TEAL),
        ("Transformer × N", "Attention + FFN", PURPLE),
        ("Logits", "投影到整个词表", ORANGE),
        ("Sampling", "选出下一个 Token", RED),
    ]
    ys = [100, 170, 240, 310, 380]
    for (name, desc, color), y in zip(stages, ys):
        p.append(rect(80, y, 390, 56, color[1], color[2], 12))
        p.append(rect(80, y, 6, 56, color[0], None, 3))
        p.append(text(104, y + 25, name, 15, color[3], 700))
        p.append(text(104, y + 45, desc, 12, MUTED, 400))
        if y != ys[-1]:
            p.append(line(275, y + 56, 275, y + 68, LINE, 2, marker="arrow"))
    p.append(polyline("470,408 580,408 580,198 470,198", BLUE[0], marker="arrow-blue"))
    p.append(text(592, 275, "新 Token 回到输入", 12, BLUE[3], 500))
    p.append(text(592, 295, "再跑一次", 12, BLUE[3], 500))
    p.append(footer("Prefill 一次算完整段 Prompt，Decode 每次只前进一步", 480))
    return "".join(p)


def fig04() -> str:
    w, h = 750, 430
    p = [header(w, h, "Prefill 与 Decode：两种负载", "一个高度并行，一个严格串行")]
    p.append(rect(32, 100, 335, 228, BLUE[1], BLUE[2], 14))
    p.append(text(52, 130, "Prefill", 18, BLUE[3], 700))
    p.append(text(52, 154, "整段 Prompt，一次前向", 12, MUTED, 400))
    for row in range(4):
        for col in range(7):
            p.append(rect(55 + col * 24, 176 + row * 24, 18, 18, BLUE[0], None, 4))
    p.append(text(55, 300, "所有位置并行计算，生成 KV Cache", 12, BLUE[3], 500))
    p.append(rect(383, 100, 335, 228, ORANGE[1], ORANGE[2], 14))
    p.append(text(403, 130, "Decode", 18, ORANGE[3], 700))
    p.append(text(403, 154, "每步只算 1 个新 Token", 12, MUTED, 400))
    p.append(rect(403, 182, 28, 28, ORANGE[0], None, 5))
    p.append(line(439, 196, 468, 196, ORANGE[0], 2, marker="arrow-orange"))
    p.append(rect(476, 186, 220, 20, "#fde68a", None, 10))
    p.append(text(586, 200, "读取全部历史 KV", 11, ORANGE[3], 600, "middle"))
    p.append(text(403, 246, "权重只读一次，却只服务 1 个 Token", 12, ORANGE[3], 500))
    p.append(text(403, 270, "算术强度低，等显存", 12, ORANGE[3], 500))
    p.append(pill(52, 352, 300, 34, "计算密集 · 决定 TTFT", BLUE))
    p.append(pill(398, 352, 300, 34, "带宽密集 · 决定 TPOT", ORANGE))
    p.append(footer("同一次请求，前后两段的瓶颈完全不同", 410))
    return "".join(p)


def fig05() -> str:
    w, h = 750, 440
    p = [header(w, h, "KV Cache 什么时候超过权重", "70B 模型、FP16、GQA，不同并发下的显存占用")]
    base_y, top_y = 330, 120
    max_gb = 360
    scale = (base_y - top_y) / max_gb
    for gb in (0, 120, 240, 360):
        y = base_y - gb * scale
        p.append(line(78, y, 700, y, "#e2e8f0", 1))
        p.append(text(68, y + 4, f"{gb}GB", 11, MUTED, 400, "end"))
    p.append(rect(500, 96, 14, 14, GRAY[0], None, 3))
    p.append(text(520, 108, "权重 140GB", 12, BODY, 500))
    p.append(rect(620, 96, 14, 14, BLUE[0], None, 3))
    p.append(text(640, 108, "KV Cache", 12, BODY, 500))
    groups = [
        (180, "8K × 32", 84),
        (390, "32K × 32", 336),
        (600, "128K × 8", 336),
    ]
    for cx, label, kv in groups:
        wh = 140 * scale
        kh = kv * scale
        p.append(rect(cx - 58, base_y - wh, 52, wh, GRAY[2], GRAY[1], 4))
        p.append(rect(cx + 6, base_y - kh, 52, kh, BLUE[0], BLUE[1], 4))
        p.append(text(cx, base_y + 24, label, 13, BODY, 600, "middle"))
        p.append(text(cx + 32, base_y - kh - 8, f"{kv}GB", 11, BLUE[3], 600, "middle"))
    p.append(line(78, base_y, 700, base_y, LINE, 1.5))
    p.append(footer("8 卡 H100 总显存 640GB；长上下文时，KV 才是主角", 415))
    return "".join(p)


def fig06() -> str:
    w, h = 750, 460
    p = [header(w, h, "KV Cache 的四类优化", "先判断瓶颈是容量、带宽还是碎片")]
    quads = [
        (35, 100, "少存", ["GQA / MQA / MLA", "KV 量化到 FP8 / INT4"], BLUE),
        (385, 100, "复用", ["Prefix Cache", "多请求共享公共前缀"], TEAL),
        (35, 265, "管好", ["PagedAttention", "滑窗 / 淘汰策略"], ORANGE),
        (385, 265, "扩容", ["CPU / GPU 分层缓存", "冷 KV 换出到 NVMe"], PURPLE),
    ]
    for x, y, title, lines, color in quads:
        p.append(card(x, y, 330, 145, title, lines, color, 18, 13))
        p.append(text(x + 314, y + 34, "0" + str(quads.index((x, y, title, lines, color)) + 1), 12, color[0], 700, "end"))
    p.append(footer("四种手段可以组合，但要先知道自己在省哪一项", 440))
    return "".join(p)


def fig07() -> str:
    w, h = 750, 390
    p = [header(w, h, "一次 3.2 秒请求，时间花在哪", "示例拆解：Decode 约占七成")]
    x0, total_w = 50, 650
    total_ms = 3200
    scale = total_w / total_ms
    segments = [
        (300, "网关排队", ORANGE[0]),
        (20, "分词", GRAY[0]),
        (200, "调度排队", "#f59e0b"),
        (400, "Prefill", BLUE[0]),
        (2200, "Decode", PURPLE[0]),
        (30, "后处理", GRAY[0]),
        (50, "网络", GRAY[0]),
    ]
    x = x0
    for ms, name, color in segments:
        seg_w = max(ms * scale, 3)
        p.append(rect(x, 132, seg_w, 44, color, "#ffffff", 3))
        x += seg_w
    p.append(line(50, 190, 700, 190, LINE, 1, marker="arrow"))
    p.append(text(700, 208, "时间", 11, MUTED, 400, "end"))
    legend = [
        (60, 238, ORANGE[0], "网关排队", "300ms · 9%"),
        (60, 274, "#f59e0b", "调度排队", "200ms · 6%"),
        (60, 310, GRAY[0], "分词 + 后处理", "50ms · 2%"),
        (390, 238, BLUE[0], "Prefill", "400ms · 13%"),
        (390, 274, PURPLE[0], "Decode", "2200ms · 69%"),
        (390, 310, GRAY[0], "网络", "50ms · 2%"),
    ]
    for x, y, color, name, value in legend:
        p.append(rect(x, y - 10, 12, 12, color, None, 3))
        p.append(text(x + 22, y, name, 13, BODY, 500))
        p.append(text(x + 210, y, value, 12, MUTED, 400, "end"))
    p.append(footer("Decode 是大头，但排队也值得单独治理", 365))
    return "".join(p)


def fig08() -> str:
    w, h = 750, 450
    p = [header(w, h, "五层瓶颈，从外到内排查", "先看用户等在哪，再看资源卡在哪")]
    rows = [
        ("服务层", "网络 / 序列化 / 分词", "非模型时间 > 20%", RED),
        ("调度层", "排队 / 队头阻塞 / 抢占", "queue time 占比高", ORANGE),
        ("带宽层", "Decode 读权重和 KV", "GPU 低、HBM 高", PURPLE),
        ("容量层", "权重 + KV + 激活 + 碎片", "显存 > 90%、OOM", BLUE),
        ("计算层", "Prefill / 矩阵乘 / 输出层", "MFU 高但仍然慢", TEAL),
    ]
    ys = [100, 163, 226, 289, 352]
    for (name, detail, signal, color), y in zip(rows, ys):
        p.append(rect(50, y, 650, 54, color[1], color[2], 10))
        p.append(rect(50, y, 6, 54, color[0], None, 3))
        p.append(text(72, y + 33, name, 15, color[3], 700))
        p.append(text(190, y + 33, detail, 13, BODY, 400))
        p.append(text(480, y + 33, signal, 12, color[3], 500))
    p.append(line(34, 112, 34, 392, LINE, 2, marker="arrow"))
    p.append('<text x="22" y="252" font-size="11" fill="#64748b" text-anchor="middle" transform="rotate(-90 22 252)">排查顺序</text>')
    p.append(footer("大多数『模型慢』，最后发现是排队或服务层", 430))
    return "".join(p)


def fig09() -> str:
    w, h = 750, 380
    p = [header(w, h, "精度光谱：从 FP32 到 INT4", "显存和带宽下降，精度风险上升")]
    chips = [
        ("FP32", "4 字节", "精度基准", GRAY),
        ("FP16", "2 字节", "推理基线", BLUE),
        ("BF16", "2 字节", "训练主流", TEAL),
        ("FP8", "1 字节", "H100+", PURPLE),
        ("INT8", "1 字节", "W8A8", ORANGE),
        ("INT4", "0.5 字节", "权重量化", RED),
    ]
    x0, cw, gap = 35, 106, 7
    for i, (name, size, use, color) in enumerate(chips):
        x = x0 + i * (cw + gap)
        p.append(rect(x, 112, cw, 132, color[1], color[2], 12))
        p.append(text(x + cw / 2, 142, name, 17, color[3], 700, "middle"))
        p.append(text(x + cw / 2, 180, size, 15, color[0], 700, "middle"))
        p.append(text(x + cw / 2, 216, use, 11, MUTED, 400, "middle"))
    p.append(line(50, 282, 700, 282, LINE, 2, marker="arrow"))
    p.append(text(50, 306, "更省显存 / 更快", 12, MUTED, 400))
    p.append(text(700, 306, "更高精度风险", 12, MUTED, 400, "end"))
    p.append(footer("量化不是越激进越好，要看任务和硬件", 355))
    return "".join(p)


def fig10() -> str:
    w, h = 750, 430
    p = [header(w, h, "FlashAttention：改变计算顺序", "数学结果不变，变的是 HBM 读写")]
    p.append(rect(32, 100, 335, 270, RED[1], RED[2], 14))
    p.append(text(52, 130, "标准 Attention", 17, RED[3], 700))
    p.append(rect(52, 152, 70, 34, "#ffffff", RED[2], 6))
    p.append(text(87, 174, "Q, K", 12, BODY, 600, "middle"))
    p.append(line(130, 169, 158, 169, RED[0], 2, marker="arrow-red"))
    p.append(rect(166, 146, 150, 46, "#fee2e2", RED[0], 4))
    p.append(text(241, 174, "N × N 矩阵", 12, RED[3], 600, "middle"))
    p.append(line(241, 192, 241, 218, RED[0], 2, marker="arrow-red"))
    p.append(rect(166, 224, 150, 40, "#ffffff", RED[2], 6))
    p.append(text(241, 249, "softmax → PV", 12, BODY, 600, "middle"))
    p.append(text(52, 300, "中间矩阵写入 HBM", 13, RED[3], 600))
    p.append(text(52, 326, "显存 O(N²)，带宽 O(N²)", 13, RED[3], 600))
    p.append(rect(383, 100, 335, 270, BLUE[1], BLUE[2], 14))
    p.append(text(403, 130, "FlashAttention", 17, BLUE[3], 700))
    p.append(rect(403, 152, 150, 36, "#ffffff", BLUE[2], 6))
    p.append(text(478, 175, "Q 分块 → SRAM", 12, BODY, 600, "middle"))
    p.append(line(478, 188, 478, 210, BLUE[0], 2, marker="arrow-blue"))
    p.append(rect(403, 216, 150, 40, "#dbeafe", BLUE[2], 6))
    p.append(text(478, 241, "遍历 K/V 分块", 12, BLUE[3], 600, "middle"))
    p.append(polyline("553,236 585,236 585,180 553,180", BLUE[0], marker="arrow-blue"))
    p.append(text(596, 212, "在线 softmax", 11, BLUE[3], 500))
    p.append(text(403, 300, "不物化 N × N", 13, BLUE[3], 600))
    p.append(text(403, 326, "显存 O(N)，HBM 访问更少", 13, BLUE[3], 600))
    p.append(footer("长上下文 Prefill 收益最大，短 Decode 收益有限", 405))
    return "".join(p)


def fig11() -> str:
    w, h = 750, 520
    p = [header(w, h, "静态 batch 与连续批处理", "同样的卡，吞吐差距主要来自调度")]
    p.append(rect(32, 96, 686, 180, GRAY[1], GRAY[2], 12))
    p.append(text(48, 120, "静态 batch", 15, GRAY[3], 700))
    p.append(text(48, 142, "一起开始，一起结束", 11, MUTED, 400))
    top = [("A", 150, 300), ("B", 150, 430), ("C", 150, 540), ("D", 150, 690)]
    for i, (name, start, end) in enumerate(top):
        y = 160 + i * 23
        p.append(rect(start, y, end - start, 16, GRAY[2], GRAY[1], 4))
        p.append(text(start + 8, y + 13, name, 11, GRAY[3], 700))
        if end < 690:
            p.append(rect(end, y, 690 - end, 16, "#ffffff", LINE, 4))
            p.append(line(end + 4, y + 8, 686, y + 8, LINE, 1, dashed=True))
    p.append(text(150, 262, "短请求完成后，槽位空着等最慢的请求", 12, GRAY[3], 500))
    p.append(rect(32, 296, 686, 180, BLUE[1], BLUE[2], 12))
    p.append(text(48, 320, "连续批处理", 15, BLUE[3], 700))
    p.append(text(48, 342, "完成即移出，空位即加入", 11, MUTED, 400))
    bottom = [("A", 150, 300), ("B", 150, 430), ("C", 300, 540), ("D", 430, 690)]
    for i, (name, start, end) in enumerate(bottom):
        y = 356 + i * 23
        p.append(rect(start, y, end - start, 16, BLUE[2], BLUE[1], 4))
        p.append(text(start + 8, y + 13, name, 11, BLUE[3], 700))
    p.append(text(150, 462, "C 在 A 结束后立刻进入，D 在 B 结束后进入", 12, BLUE[3], 500))
    p.append(footer("GPU 几乎不空转，吞吐自然更高", 500))
    return "".join(p)


def fig12() -> str:
    w, h = 750, 430
    p = [header(w, h, "PagedAttention：把 KV 当成内存页", "块可以不连续，前缀可以共享")]
    p.append(text(45, 112, "逻辑序列", 13, INK, 700))
    p.append(text(45, 153, "请求 A", 12, BODY, 600))
    for i in range(3):
        p.append(rect(115 + i * 64, 132, 56, 32, BLUE[1], BLUE[2], 6))
        p.append(text(143 + i * 64, 153, f"A{i}", 12, BLUE[3], 600, "middle"))
    p.append(text(45, 213, "请求 B", 12, BODY, 600))
    for i in range(2):
        p.append(rect(115 + i * 64, 192, 56, 32, TEAL[1], TEAL[2], 6))
        p.append(text(143 + i * 64, 213, f"B{i}", 12, TEAL[3], 600, "middle"))
    p.append(rect(315, 124, 155, 112, GRAY[1], GRAY[2], 10))
    p.append(text(330, 150, "Block Table", 13, INK, 700))
    p.append(text(330, 178, "A → [3, 7, 9]", 12, BLUE[3], 600))
    p.append(text(330, 204, "B → [3, 8]", 12, TEAL[3], 600))
    p.append(text(330, 228, "3 号块 ref = 2", 11, MUTED, 400))
    p.append(line(475, 180, 500, 180, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(text(510, 112, "物理块", 13, INK, 700))
    blocks = [
        ("3", 510, 130, BLUE), ("7", 580, 130, BLUE), ("9", 650, 130, BLUE),
        ("8", 510, 196, TEAL), ("5", 580, 196, GRAY), ("6", 650, 196, GRAY),
    ]
    for label, x, y, color in blocks:
        p.append(rect(x, y, 60, 44, color[1], color[2], 8))
        p.append(text(x + 30, y + 28, label, 15, color[3], 700, "middle"))
    p.append(text(510, 280, "3 号块同时服务 A0 和 B0", 11, BLUE[3], 500))
    p.append(text(45, 330, "按需分配固定大小块，最后一块允许尾部浪费；释放后立即可复用。", 12, BODY, 400))
    p.append(footer("碎片接近零，显存利用率转化为更大的 batch", 405))
    return "".join(p)


def fig13() -> str:
    w, h = 750, 500
    p = [header(w, h, "推理服务的九个模块", "每层都可以独立扩展，不必塞进一个进程")]
    main = [
        ("Client / SDK", 96, BLUE),
        ("API Gateway", 150, ORANGE),
        ("Request Scheduler", 204, PURPLE),
        ("Tokenizer Service", 258, TEAL),
        ("Inference Engine", 312, RED),
        ("Streaming Response", 380, BLUE),
    ]
    for name, y, color in main:
        p.append(rect(265, y, 220, 44, color[1], color[2], 10))
        p.append(text(375, y + 27, name, 14, color[3], 700, "middle"))
    for y in (140, 194, 248, 302, 356):
        p.append(line(375, y, 375, y + 8, LINE, 2, marker="arrow"))
    side = [
        ("Safety & Policy", 40, 150, 180, 44, TEAL, "right"),
        ("Model Registry", 40, 300, 180, 44, BLUE, "right"),
        ("Cache Layer", 40, 360, 180, 44, PURPLE, "right"),
        ("Observability", 530, 300, 180, 44, ORANGE, "left"),
        ("Autoscaling", 530, 360, 180, 44, GRAY, "left"),
    ]
    for name, x, y, bw, bh, color, direction in side:
        p.append(rect(x, y, bw, bh, color[1], color[2], 10))
        p.append(text(x + bw / 2, y + 27, name, 12, color[3], 600, "middle"))
    p.append(line(220, 172, 265, 172, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(line(220, 322, 265, 334, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(line(220, 382, 265, 360, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(line(485, 334, 530, 322, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(line(620, 344, 620, 356, LINE, 1.5, dashed=True, marker="arrow"))
    p.append(footer("网关无状态、引擎有状态、缓存与监控独立扩展", 480))
    return "".join(p)


def fig14() -> str:
    w, h = 750, 400
    p = [header(w, h, "推理优化的闭环", "没有基准的优化，都是盲人摸象")]
    steps = [
        ("定目标", "TTFT / TPOT / 成本", BLUE),
        ("建基准", "真实长度分布", TEAL),
        ("拆瓶颈", "五层延迟拆解", PURPLE),
        ("选策略", "按场景组合", ORANGE),
        ("回归验证", "质量 + 性能", RED),
    ]
    xs = [28, 166, 304, 442, 580]
    for x, (name, detail, color) in zip(xs, steps):
        p.append(rect(x, 126, 120, 72, color[1], color[2], 12))
        p.append(text(x + 60, 156, name, 15, color[3], 700, "middle"))
        p.append(text(x + 60, 180, detail, 11, MUTED, 400, "middle"))
    for i in range(4):
        p.append(line(xs[i] + 124, 162, xs[i + 1] - 6, 162, LINE, 2, marker="arrow"))
    p.append(polyline("640,198 640,280 88,280 88,206", BLUE[0], dashed=True, marker="arrow-blue"))
    p.append(text(375, 312, "真实流量是起点，也是终点", 14, BLUE[3], 600, "middle"))
    p.append(footer("优化不是一次性项目，而是持续循环", 375))
    return "".join(p)


FIGURES = {
    "fig01-cost-amplifiers": fig01,
    "fig02-latency-perception": fig02,
    "fig03-inference-pipeline": fig03,
    "fig04-prefill-decode": fig04,
    "fig05-kv-growth": fig05,
    "fig06-kv-optimizations": fig06,
    "fig07-latency-breakdown": fig07,
    "fig08-five-bottlenecks": fig08,
    "fig09-precision-spectrum": fig09,
    "fig10-flashattention": fig10,
    "fig11-continuous-batching": fig11,
    "fig12-paged-attention": fig12,
    "fig13-serving-architecture": fig13,
    "fig14-optimization-loop": fig14,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
