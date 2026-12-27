#!/usr/bin/env python3
"""Generate the 12 WeChat diagrams for the Attention series.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#7c3aed", "#f5f3ff", "#c4b5fd", "#5b21b6")
RED = ("#dc2626", "#fef2f2", "#fca5a5", "#991b1b")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=10, dash=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash_attr = ' stroke-dasharray="6 4"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash_attr}/>'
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
    {text(width / 2, 42, title, 24, INK, 700, "middle")}
    {text(width / 2, 68, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 12, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=16, body_size=12):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 15, y + 33, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 15, y + 53 + i * 18, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


def small_box(x, y, w, h, label, color, size=12):
    return (
        rect(x, y, w, h, color[1], color[2], 8)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 470
    out = [header(w, h, "Seq2Seq 的信息瓶颈", "整句信息被压进一个固定向量 c，长句尤其吃亏")]
    tokens = ["我", "喜欢", "周末", "读", "论文", ".", "它"]
    x0, gap, bw = 55, 96, 76
    for i, tok in enumerate(tokens):
        out.append(small_box(x0 + i * gap, 104, bw, 38, tok, BLUE, 13))
    out.append(card(90, 164, 570, 58, "Encoder：RNN 逐步编码", [], TEAL, 15))
    out.append(rect(255, 250, 240, 62, RED[1], RED[2], 12))
    out.append(text(375, 278, "固定上下文向量 c", 16, RED[3], 700, "middle"))
    out.append(text(375, 298, "语义、指代、顺序全部挤在一起", 11, BODY, 400, "middle"))
    out.append(line(375, 164, 375, 248, LINE, 2, marker="arrow"))
    out.append(line(375, 312, 375, 342, LINE, 2, marker="arrow"))
    out.append(card(90, 344, 570, 58, "Decoder：每一步都只能看同一个 c", [], ORANGE, 15))
    out.append(footer("生成每个目标词时，无法动态回看源句的不同位置", 438))
    return "".join(out)


def fig02():
    w, h = 750, 430
    out = [header(w, h, "一次注意力计算在做什么", "Query 决定读什么，Key 决定被匹配，Value 决定取什么")]
    steps = [
        ("1. 打分", ["e_ij = q_i · k_j / √d", "Query 与每个 Key 匹配"], BLUE),
        ("2. 归一化", ["α_ij = softmax_j(e_ij)", "每个 Query 一行权重"], TEAL),
        ("3. 聚合", ["o_i = Σ_j α_ij v_j", "按权重读取 Value"], ORANGE),
    ]
    for i, (title, lines, color) in enumerate(steps):
        x = 38 + i * 232
        out.append(card(x, 112, 210, 122, title, lines, color, 16, 13))
        if i < 2:
            out.append(line(x + 212, 173, x + 230, 173, LINE, 2, marker="arrow"))
    out.append(rect(38, 270, 674, 58, GRAY[1], GRAY[2], 12))
    out.append(text(60, 295, "Q = X W_Q    K = X W_K    V = X W_V", 14, GRAY[3], 700))
    out.append(text(60, 315, "同一个 X，用三套投影分别扮演“查询 / 索引 / 内容”", 12, BODY))
    out.append(rect(38, 344, 674, 44, BLUE[1], BLUE[2], 10))
    out.append(text(375, 371, "注意力 ≠ 平均加权：权重由当前 Query 动态决定", 14, BLUE[3], 700, "middle"))
    return "".join(out)


def fig03():
    w, h = 750, 460
    out = [header(w, h, "四种注意力模式", "先看 Q 与 K/V 来自哪里，再看能不能看未来")]
    items = [
        (40, 105, "Seq2Seq Attention", ["Q = Decoder", "K/V = Encoder", "典型：翻译对齐"], BLUE),
        (385, 105, "Self-Attention", ["Q = K = V = 同一序列", "双向看全序列", "典型：BERT / 理解"], TEAL),
        (40, 265, "Cross-Attention", ["Q = 目标 / 查询侧", "K/V = 源 / 图像 / 文档", "典型：T5 / 多模态 / RAG"], PURPLE),
        (385, 265, "Causal Self-Attention", ["Q = K = V = 同一序列", "只看当前位置及之前", "典型：GPT / 自回归生成"], ORANGE),
    ]
    for x, y, title, lines, color in items:
        out.append(card(x, y, 325, 130, title, lines, color, 16, 13))
    out.append(footer("核心差别：Q 与 K/V 是否同源；是否允许看到未来 token", 432))
    return "".join(out)


def fig04():
    w, h = 750, 430
    out = [header(w, h, "Mask：在 softmax 之前挡住位置", "Padding Mask 遮填充；Causal Mask 遮未来")]
    x0, y0, cell = 95, 118, 44
    out.append(text(x0 - 64, y0 - 14, "Key", 12, MUTED))
    out.append(text(x0 - 58, y0 + 22, "Q", 12, MUTED))
    for i in range(4):
        out.append(text(x0 - 14, y0 + i * cell + 27, str(i), 12, MUTED, anchor="middle"))
        out.append(text(x0 + i * cell + 22, y0 - 14, str(i), 12, MUTED, anchor="middle"))
        for j in range(4):
            color = GREEN if j <= i else RED
            out.append(rect(x0 + j * cell, y0 + i * cell, cell - 4, cell - 4, color[1], color[2], 5))
            out.append(text(x0 + j * cell + 20, y0 + i * cell + 26, "✓" if j <= i else "×", 13, color[3], 700, "middle"))
    out.append(text(195, 324, "下三角可见，上三角被遮住", 13, INK, 600, "middle"))
    out.append(card(390, 112, 322, 82, "Padding Mask", ["batch 中补齐的 <pad> 不应被关注"], BLUE, 15, 12))
    out.append(card(390, 204, 322, 82, "Causal Mask", ["自回归生成不能看到 j > i 的未来"], ORANGE, 15, 12))
    out.append(card(390, 296, 322, 82, "实现顺序", ["scores + mask → softmax → 权重"], TEAL, 15, 12))
    out.append(footer("被 mask 的位置权重为 0；整行全遮会导致 softmax 输出 NaN", 404))
    return "".join(out)


def fig05():
    w, h = 750, 430
    out = [header(w, h, "Multi-Head：在不同子空间并行建模", "多个头各自做注意力，拼接后再融合")]
    out.append(small_box(24, 186, 70, 50, "X", GRAY, 15))
    out.append(line(96, 211, 124, 211, LINE, 2, marker="arrow"))
    out.append(card(126, 150, 110, 122, "QKV", ["线性投影", "拆成 h 个头"], BLUE, 15, 12))
    for i in range(4):
        y = 104 + i * 62
        out.append(line(238, 211, 268, y + 24, BLUE[0], 1.5, marker="arrow-blue"))
        out.append(small_box(270, y, 118, 48, f"Head {i + 1}", TEAL, 13))
        out.append(text(394, y + 16, "Attention", 12, MUTED))
        out.append(line(388, y + 24, 456, y + 24, LINE, 1.5))
    out.append(rect(458, 128, 72, 170, PURPLE[1], PURPLE[2], 10))
    out.append(text(494, 205, "Concat", 13, PURPLE[3], 700, "middle"))
    out.append(line(532, 211, 562, 211, LINE, 2, marker="arrow"))
    out.append(card(564, 166, 66, 90, "W_O", ["融合"], ORANGE, 14, 11))
    out.append(line(632, 211, 662, 211, LINE, 2, marker="arrow"))
    out.append(small_box(664, 186, 66, 50, "输出", GRAY, 13))
    out.append(footer("每个头有独立的 Q/K/V 投影；输出投影 W_O 负责融合各头信息", 398))
    return "".join(out)


def fig06():
    w, h = 750, 410
    out = [header(w, h, "RoPE：把位置变成旋转角度", "位置 m 的 Q/K 旋转 mθ，点积只依赖相对位置 n-m")]
    cx, cy, r = 185, 238, 92
    out.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="#f8fafc" stroke="{GRAY[2]}" stroke-width="2"/>')
    out.append(line(cx, cy, cx + r, cy, LINE, 1))
    out.append(line(cx, cy, cx, cy - r, LINE, 1))
    for ang, color, label in ((28, BLUE, "m"), (62, ORANGE, "n")):
        rad = math.radians(ang)
        x2 = cx + r * 0.88 * math.cos(rad)
        y2 = cy - r * 0.88 * math.sin(rad)
        out.append(line(cx, cy, x2, y2, color[0], 3, marker="arrow"))
        out.append(text(x2 + (8 if label == "m" else -6), y2 - 8, label, 14, color[3], 700))
    out.append(text(cx, cy + r + 26, "同一向量，按位置旋转不同角度", 12, MUTED, anchor="middle"))
    out.append(card(342, 106, 372, 84, "对每个二维子空间旋转", ["x' = x cos(mθ) - y sin(mθ)", "y' = x sin(mθ) + y cos(mθ)"], BLUE, 15, 12))
    out.append(card(342, 200, 372, 68, "点积中自然出现相对位置", ["(R_m q)^T (R_n k) = q^T R_(n-m) k"], TEAL, 15, 13))
    out.append(card(342, 278, 372, 74, "工程要点", ["只旋转 Q/K，不旋转 V；不加额外参数"], ORANGE, 15, 12))
    out.append(footer("LLaMA、Qwen、Mistral、DeepSeek 等模型广泛使用 RoPE 及其缩放变体", 390))
    return "".join(out)


def fig07():
    w, h = 750, 420
    out = [header(w, h, "长上下文：长度 ×32，注意力矩阵 ×1024", "自注意力需要所有 token 两两交互")]
    base_y, max_h = 300, 150
    bars = [("4K", 1, 18, BLUE), ("32K", 64, 82, ORANGE), ("128K", 1024, 150, RED)]
    for i, (label, mult, bh, color) in enumerate(bars):
        x = 78 + i * 100
        out.append(rect(x, base_y - bh, 62, bh, color[1], color[2], 8))
        out.append(text(x + 31, base_y - bh - 12, f"×{mult}", 13, color[3], 700, "middle"))
        out.append(text(x + 31, base_y + 24, label, 13, INK, 600, "middle"))
    out.append(line(50, base_y, 360, base_y, GRAY[2], 1.5))
    out.append(text(205, 350, "相对 4K：注意力矩阵元素数量", 12, MUTED, anchor="middle"))
    items = [
        ("计算", ["QK^T：O(L² d)", "softmax：O(L²)"], BLUE),
        ("显存", ["朴素实现存 L×L", "多头、多层再放大"], ORANGE),
        ("推理", ["KV Cache 随 L 线性增长", "decode 受显存带宽限制"], TEAL),
    ]
    for i, (title, lines, color) in enumerate(items):
        out.append(card(400, 98 + i * 90, 315, 84, title, lines, color, 15, 12))
    out.append(footer("FlashAttention 降低显存和 IO，但计算复杂度仍是 O(L² d)", 398))
    return "".join(out)


def fig08():
    w, h = 750, 450
    out = [header(w, h, "KV Cache：历史 K/V 只算一次", "Prefill 写缓存，Decode 只算新 token 并读取历史")]
    out.append(card(36, 104, 320, 96, "Prefill：一次处理 prompt", ["计算每层所有 token 的 K/V", "写入 KV Cache"], BLUE, 16, 13))
    out.append(line(356, 152, 392, 152, BLUE[0], 2, marker="arrow-blue"))
    out.append(rect(394, 108, 320, 88, PURPLE[1], PURPLE[2], 12))
    out.append(text(412, 136, "KV Cache（每层一份）", 15, PURPLE[3], 700))
    for j in range(8):
        out.append(rect(410 + j * 36, 150, 28, 28, GREEN[1] if j < 6 else BLUE[1], GREEN[2] if j < 6 else BLUE[2], 4))
    out.append(text(410, 216, "历史 K/V 已缓存；新 token 追加到末尾", 12, BODY))
    out.append(card(36, 262, 320, 96, "Decode：每步生成 1 个 token", ["只计算新 token 的 q/k/v", "k/v 追加进缓存"], ORANGE, 16, 13))
    out.append(line(356, 310, 392, 310, ORANGE[0], 2, marker="arrow-orange"))
    out.append(rect(394, 272, 320, 78, GRAY[1], GRAY[2], 12))
    out.append(text(412, 302, "新 q 读取全部历史 K/V", 14, GRAY[3], 700))
    out.append(text(412, 326, "计算注意力 → 输出 → 下一步", 12, BODY))
    out.append(footer("用显存换时间：KV Cache 不改变注意力公式，也不降低答案质量", 420))
    return "".join(out)


def fig09():
    w, h = 750, 430
    out = [header(w, h, "MHA / MQA / GQA：共享 KV 头", "Query 头数量不变，减少 KV 头以压缩缓存")]
    panels = [
        ("MHA", 4, 1, BLUE, "4 个 KV 头 · 缓存 1×"),
        ("MQA", 1, 1, ORANGE, "1 个 KV 头 · 缓存 1/4"),
        ("GQA", 2, 2, TEAL, "2 个 KV 头 · 缓存 1/2"),
    ]
    for pi, (name, groups, per_group, color, note) in enumerate(panels):
        x0 = 26 + pi * 244
        out.append(card(x0, 100, 222, 250, name, [], color, 19, 12))
        kv_count = groups
        total_q = 4
        q_per_kv = total_q // kv_count
        for q in range(total_q):
            y = 154 + q * 42
            kv = q // q_per_kv
            out.append(f'<circle cx="{x0 + 42}" cy="{y}" r="12" fill="{color[1]}" stroke="{color[2]}" stroke-width="2"/>')
            out.append(text(x0 + 42, y + 4, "Q", 10, color[3], 700, "middle"))
            out.append(line(x0 + 56, y, x0 + 104, y, color[0], 1.5))
            kv_y = 154 + kv * (q_per_kv * 42) + (q_per_kv - 1) * 21
            if q % q_per_kv == 0:
                out.append(rect(x0 + 108, kv_y - 17, 88, 34, color[1], color[2], 8))
                out.append(text(x0 + 152, kv_y + 5, "K/V", 12, color[3], 700, "middle"))
            out.append(line(x0 + 104, y, x0 + 108, kv_y, color[0], 1, dashed=True))
        out.append(text(x0 + 111, 330, note, 12, color[3], 600, "middle"))
    out.append(footer("KV Cache 大小由 KV 头数决定，而不是 Query 头数；GQA 是现代 LLM 常见折中", 398))
    return "".join(out)


def fig10():
    w, h = 750, 440
    out = [header(w, h, "FlashAttention：分块计算，少搬数据", "不把完整 L×L 注意力矩阵写回 HBM")]
    out.append(rect(30, 104, 202, 270, GRAY[1], GRAY[2], 14))
    out.append(text(52, 134, "HBM（大而慢）", 15, GRAY[3], 700))
    for i in range(4):
        out.append(small_box(52, 154 + i * 46, 70, 32, f"Q{i + 1}", BLUE, 11))
        out.append(small_box(140, 154 + i * 46, 70, 32, f"K/V {i + 1}", TEAL, 11))
    out.append(line(234, 200, 278, 200, BLUE[0], 2, marker="arrow-blue"))
    out.append(text(256, 188, "按块读取", 11, BLUE[3], 600, "middle"))
    out.append(rect(282, 104, 438, 270, BLUE[1], BLUE[2], 14))
    out.append(text(304, 134, "SRAM（小而快）：只放当前块", 15, BLUE[3], 700))
    out.append(small_box(304, 158, 118, 38, "Q 块 Q_i", BLUE, 12))
    out.append(small_box(438, 158, 118, 38, "K/V 块 K_j,V_j", TEAL, 12))
    out.append(small_box(578, 158, 118, 38, "S_ij = Q_i K_j^T", ORANGE, 11))
    out.append(line(362, 198, 362, 226, LINE, 2, marker="arrow"))
    out.append(line(497, 198, 497, 226, LINE, 2, marker="arrow"))
    out.append(card(304, 226, 392, 62, "online softmax", ["更新最大值 m、分母 l、输出累加器 O"], PURPLE, 14, 11))
    out.append(card(304, 296, 392, 64, "遍历所有 K/V 块", ["最终输出 = O / l，无需保存完整注意力矩阵"], ORANGE, 14, 11))
    out.append(footer("数学上仍是标准注意力；改变的是计算顺序与内存访问，复杂度仍为 O(L² d)", 412))
    return "".join(out)


def fig11():
    w, h = 750, 470
    out = [header(w, h, "长上下文注意力工具箱", "没有银弹：在位置、计算、缓存和上下文组织上一起省")]
    items = [
        (30, 100, "RoPE Scaling", ["位置插值 / NTK / YaRN", "代价：需适配与评测"], BLUE),
        (385, 100, "Sliding Window", ["每层只看最近窗口", "代价：远程依赖靠多层传播"], TEAL),
        (30, 192, "Attention Sink", ["保留开头 sink + 最近窗口", "代价：经验性、任务相关"], PURPLE),
        (385, 192, "Retrieval / RAG", ["先检索相关片段再入上下文", "代价：召回和排序决定上限"], ORANGE),
        (30, 284, "Context Compression", ["摘要、token 压缩、软提示", "代价：信息损失"], RED),
        (385, 284, "Prefix Cache", ["复用共享前缀的 KV", "代价：一致性、隔离、内存"], GREEN),
    ]
    for x, y, title, lines, color in items:
        out.append(card(x, y, 335, 82, title, lines, color, 15, 12))
    out.append(rect(30, 388, 690, 42, GRAY[1], GRAY[2], 10))
    out.append(text(375, 415, "推荐组合：RoPE scaling + GQA + FlashAttention + Prefix Cache + 检索", 13, GRAY[3], 700, "middle"))
    return "".join(out)


def fig12():
    w, h = 750, 390
    out = [header(w, h, "注意力机制的演进路线", "从“辅助对齐模块”到“大模型的核心计算原语”")]
    y = 196
    out.append(line(42, y, 708, y, GRAY[2], 3))
    nodes = [
        (60, "2014", "RNN + Attention", ["动态对齐源句", "打破固定向量"], BLUE),
        (222, "2017", "Transformer", ["Self-Attention", "全序列并行"], TEAL),
        (384, "2019-23", "KV Cache / MQA", ["推理复用历史 K/V", "压缩 KV 头"], ORANGE),
        (546, "2022", "FlashAttention", ["IO-aware 分块", "省显存提速度"], PURPLE),
        (664, "2023+", "长上下文", ["GQA / 稀疏", "线性 / SSM"], GREEN),
    ]
    for x, year, title, lines, color in nodes:
        out.append(f'<circle cx="{x}" cy="{y}" r="12" fill="{color[0]}" stroke="#fff" stroke-width="3"/>')
        out.append(text(x, y - 26, year, 12, color[3], 700, "middle"))
        out.append(text(x, y + 38, title, 13, INK, 700, "middle"))
        for i, ln in enumerate(lines):
            out.append(text(x, y + 60 + i * 20, ln, 11, BODY, 400, "middle"))
    out.append(footer("不变的核心：用 Query 动态匹配 Key，再按权重聚合 Value", 372))
    return "".join(out)


FIGURES = [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09, fig10, fig11, fig12]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for i, fn in enumerate(FIGURES, 1):
        svg = fn()
        path = IMG_DIR / f"fig{i:02d}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
