#!/usr/bin/env python3
"""Generate the four diagrams for the DeepSeek-V3 paper-reading article.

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
    p = [header(w, h, "DeepSeek-V3：三本账，一次协同设计",
                "容量看 671B/37B，训练看 14.8T 与 2.788M，效果看基座与 Chat 的分项")]

    # card 1
    p.append(rect(20, 90, 230, 200, "#ffffff", BLUE[2], 10))
    p.append(rect(20, 90, 230, 6, BLUE[0], None, 3))
    p.append(text(36, 118, "容量账", 14, BLUE[3], 700))
    p.append(text(36, 152, "671B / 37B", 23, BLUE[3], 700))
    p.append(text(36, 172, "总参数 / 每 token 激活", 9.2, MUTED, 400))
    p.append(text(36, 198, "18.1× 容量 / 算力比", 11.5, ORANGE[3], 700))
    p.append(line(36, 212, 234, 212, GRAY[2], 1.1))
    p.append(text(36, 232, "58 个 MoE 层", 9.2, BODY, 400))
    p.append(text(36, 250, "1 共享 + 256 路由，top-8", 9.2, BODY, 400))
    p.append(text(36, 268, "专家占总参数约 98%", 9.2, BODY, 400))

    # card 2
    p.append(rect(260, 90, 230, 200, "#ffffff", TEAL[2], 10))
    p.append(rect(260, 90, 230, 6, TEAL[0], None, 3))
    p.append(text(276, 118, "训练账", 14, TEAL[3], 700))
    p.append(text(276, 152, "14.8T", 23, TEAL[3], 700))
    p.append(text(276, 172, "预训练 token", 9.2, MUTED, 400))
    p.append(text(276, 198, "2.788M H800 GPU 小时", 11.5, INK, 700))
    p.append(line(276, 212, 474, 212, GRAY[2], 1.1))
    p.append(text(276, 232, "预训练 2.664M", 9.2, BODY, 400))
    p.append(text(276, 250, "上下文 119K + 后训练 5K", 9.2, BODY, 400))
    p.append(text(276, 268, "约 557.6 万美元（$2/GPU·h）", 9.2, BODY, 400))

    # card 3
    p.append(rect(500, 90, 230, 200, "#ffffff", ORANGE[2], 10))
    p.append(rect(500, 90, 230, 6, ORANGE[0], None, 3))
    p.append(text(516, 118, "效果账", 14, ORANGE[3], 700))
    p.append(text(516, 152, "88.5", 23, ORANGE[3], 700))
    p.append(text(516, 172, "MMLU（Chat）", 9.2, MUTED, 400))
    p.append(text(516, 198, "数学 / 代码竞赛领先", 11.5, TEAL[3], 700))
    p.append(line(516, 212, 714, 212, GRAY[2], 1.1))
    p.append(text(516, 232, "MATH-500 90.2 · AIME 39.2", 9.2, BODY, 400))
    p.append(text(516, 250, "Codeforces 51.6", 9.2, BODY, 400))
    p.append(text(516, 268, "SWE 42.0（Claude 50.8）", 9.2, BODY, 400))

    # three enablers
    chips = [
        (20, "架构", "MLA + DeepSeekMoE", BLUE),
        (260, "目标", "aux-loss-free + MTP", TEAL),
        (500, "工程", "DualPipe + FP8", PURPLE),
    ]
    for x, title, note, color in chips:
        p.append(rect(x, 312, 230, 64, color[1], color[2], 9))
        p.append(text(x + 14, 334, title, 10.5, color[3], 700))
        p.append(text(x + 14, 356, note, 10.0, INK, 700))

    p.append(rect(20, 390, 710, 26, GRAY[1], GRAY[2], 6))
    p.append(text(34, 407, "三层改动叠在一起，才有“671B 的容量、37B 的算力、2.788M 小时的训练”", 9.4, BODY, 400))

    p.append(footer("论文的主线不是“参数更多”，而是“在给定预算下把容量、训练、推理同时往前推”", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "671B 的预算表：98% 在专家里",
                "58 个 MoE 层，每层 1 个共享专家 + 256 个路由专家，每 token 选 8 个")]

    # left: layer stack
    p.append(rect(20, 90, 170, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "61 层 Transformer", 10.5, INK, 700))
    for i in range(3):
        y = 126 + i * 26
        p.append(rect(34, y, 142, 21, BLUE[1], BLUE[0], 4))
        p.append(text(44, y + 14, f"第 {i + 1} 层：稠密 FFN", 8.0, BLUE[3], 600))
    for i in range(5):
        y = 206 + i * 24
        p.append(rect(34, y, 142, 20, ORANGE[1], ORANGE[2], 4))
        p.append(text(44, y + 13, f"第 {i + 4} 层：MoE", 8.0, ORANGE[3], 600))
    p.append(text(105, 334, "⋮  共 58 个 MoE 层", 8.4, MUTED, 400, "middle"))

    # middle: expert pool
    p.append(rect(202, 90, 306, 270, "#ffffff", ORANGE[2], 10))
    p.append(text(216, 114, "单层专家池", 10.5, INK, 700))
    p.append(rect(216, 126, 72, 44, TEAL[1], TEAL[0], 6))
    p.append(text(252, 144, "共享 ×1", 9.2, TEAL[3], 700, "middle"))
    p.append(text(252, 160, "永远在线", 7.6, BODY, 400, "middle"))
    p.append(text(300, 150, "+", 12, MUTED, 700, "middle"))

    # 256 routed as 8x8 grid, each cell = 4 experts
    active = {2, 9, 17, 24, 30, 38, 45, 55}
    for row in range(8):
        for col in range(8):
            x = 314 + col * 22
            y = 126 + row * 22
            idx = row * 8 + col
            p.append(rect(x, y, 17, 17, BLUE[2] if idx in active else GRAY[1],
                          BLUE[0] if idx in active else GRAY[2], 3))
    p.append(text(314, 314, "256 个路由专家（每格代表 4 个）", 8.0, MUTED, 400))
    p.append(text(314, 330, "高亮仅为示意；每 token 选 8 个", 8.6, BLUE[3], 700))
    p.append(text(216, 346, "每个专家中间维 2,048", 8.0, BODY, 400))

    # right: budget
    p.append(rect(520, 90, 210, 270, "#ffffff", TEAL[2], 10))
    p.append(text(534, 114, "参数预算", 10.5, INK, 700))
    p.append(text(534, 146, "671B", 24, TEAL[3], 700))
    p.append(text(606, 146, "总参数", 10.0, BODY, 400))
    p.append(text(534, 176, "37B", 24, ORANGE[3], 700))
    p.append(text(586, 176, "每 token 激活", 10.0, BODY, 400))
    p.append(line(534, 190, 716, 190, GRAY[2], 1.1))
    p.append(text(534, 212, "专家 656.5B（98%）", 9.2, BODY, 400))
    p.append(text(534, 231, "MLA 11.4B（1.7%）", 9.2, BODY, 400))
    p.append(text(534, 250, "稠密 FFN 1.2B", 9.2, BODY, 400))
    p.append(text(534, 269, "嵌入/输出头 1.9B", 9.2, BODY, 400))
    p.append(line(534, 282, 716, 282, GRAY[2], 1.1))
    p.append(text(534, 304, "激活：专家 23.0B", 9.0, BODY, 400))
    p.append(text(534, 322, "注意力 11.4B + 稠密 1.2B", 9.0, BODY, 400))
    p.append(text(534, 344, "18.1× 容量杠杆", 10.2, ORANGE[3], 700))

    p.append(rect(20, 372, 710, 36, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "MoE 省的是每 token 的矩阵乘，不省 671B 的存储，也不省专家并行的 all-to-all", 9.4, INK, 700))
    p.append(text(34, 403, "FP8 权重约 671GB，BF16 约 1.34TB；37B 激活不是显存占用", 8.6, BODY, 400))

    p.append(footer("58 层 × 9 个专家（8 路由 + 1 共享）× 44.0M ≈ 23.0B 激活专家；加注意力与稠密层约 37B", 424))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "DualPipe + FP8：把通信和精度藏进计算",
                "左边让 all-to-all 与计算重叠，右边让大部分 GEMM 走 FP8、敏感算子保精度")]

    # left: pipeline schedule
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "DualPipe：8 个 PP rank 的双向流水", 10.2, INK, 700))
    colors = [BLUE, TEAL, ORANGE, PURPLE, RED, BLUE, TEAL, ORANGE]
    for r in range(8):
        y = 126 + r * 25
        p.append(text(34, y + 13, f"PP{r}", 8.2, MUTED, 600))
        # stylized chunks: alternate compute / comm, with overlap in middle
        for c in range(6):
            x = 72 + c * 48
            if c == 0:
                fill, stroke, label = colors[r][1], colors[r][2], "F"
            elif c == 5:
                fill, stroke, label = GRAY[1], GRAY[2], "B"
            elif c in (2, 3):
                fill, stroke, label = ORANGE[1], ORANGE[2], "↔"
            else:
                fill, stroke, label = colors[r][1], colors[r][2], "F"
            p.append(rect(x, y, 42, 20, fill, stroke, 3))
            p.append(text(x + 21, y + 14, label, 7.6, BODY, 600, "middle"))
    p.append(text(72, 352, "F 前向 · B 反向 · ↔ dispatch/combine 重叠", 7.6, MUTED, 400))
    p.append(text(34, 338, "气泡 (PP/2 − 1)(F&B + B − 3W)；参数 2×，激活 PP + 1", 8.2, INK, 700))

    # right: FP8
    p.append(rect(396, 90, 334, 270, "#ffffff", PURPLE[2], 10))
    p.append(text(410, 114, "FP8 混合精度：分层处理", 10.2, INK, 700))
    rows = [
        (126, "GEMM（Fprop / Dgrad / Wgrad）", "FP8", TEAL),
        (158, "嵌入 / 输出头 / 门控 / 归一化 / 注意力", "BF16·FP32", BLUE),
        (190, "激活 1×128 tile；权重 128×128 block", "细粒度 scale", ORANGE),
        (222, "每 128 个元素搬到 CUDA Core", "FP32 累加", PURPLE),
        (254, "AdamW 一阶/二阶矩", "BF16", GRAY),
    ]
    for y, left, right, color in rows:
        p.append(rect(410, y, 306, 26, color[1], color[2], 5))
        p.append(text(420, y + 17, left, 7.8, BODY, 400))
        p.append(text(706, y + 17, right, 8.4, color[3], 700, "end"))
    p.append(text(410, 306, "loss 相对误差 < 0.25%（16B / 230B 验证）", 8.8, TEAL[3], 700))
    p.append(text(410, 326, "Hopper 的 FP8 累加只有约 14 bit；", 8.2, BODY, 400))
    p.append(text(410, 342, "不提升时，K=4096 的 GEMM 相对误差可近 2%", 8.2, BODY, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "20 / 132 个 SM 做通信；每个 token 最多发往 4 个节点；IB 50GB/s，NVLink 160GB/s", 9.0, INK, 700))
    p.append(text(34, 402, "通信被藏进计算，FP8 被藏进 GEMM；两者都是“用工程换成本”", 8.6, BODY, 400))

    p.append(footer("DualPipe 减少气泡并重叠 all-to-all；FP8 用细粒度缩放 + FP32 累加守住精度", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "2.788M GPU 小时，买到了什么",
                "预训练 2.664M + 上下文 119K + 后训练 5K；约 557.6 万美元（$2/GPU·h）")]

    # stacked bar
    x0, y0, bar_w, bar_h = 40, 108, 670, 44
    pre_w = bar_w * 2664 / 2788
    ctx_w = bar_w * 119 / 2788
    post_w = max(4, bar_w * 5 / 2788)
    p.append(rect(x0, y0, pre_w, bar_h, BLUE[1], BLUE[0], 4))
    p.append(rect(x0 + pre_w, y0, ctx_w, bar_h, TEAL[1], TEAL[0], 0))
    p.append(rect(x0 + pre_w + ctx_w, y0, post_w, bar_h, ORANGE[1], ORANGE[0], 4))
    p.append(text(x0 + 12, y0 + 28, "预训练 2,664K（95.6%）", 10.2, BLUE[3], 700))
    p.append(text(x0 + pre_w + 6, y0 + 28, "119K", 8.6, TEAL[3], 700))
    p.append(text(x0 + pre_w + ctx_w + 4, y0 + 28, "5K", 7.6, ORANGE[3], 700))
    p.append(text(x0, y0 - 12, "2.788M H800 GPU 小时", 12.0, INK, 700))
    p.append(text(x0 + bar_w, y0 - 12, "≈ $5.576M", 12.0, RED[3], 700, "end"))

    # three stat cards
    stats = [
        (20, "180K", "GPU 小时 / 1T token", "预训练每 T token 的成本", BLUE),
        (260, "3.7 天", "1T token / 2,048 张 H800", "每 T token 的墙钟时间", TEAL),
        (500, "54 天", "14.8T token / 2,048 张 H800", "预训练不到两个月", ORANGE),
    ]
    for x, big, label, note, color in stats:
        p.append(rect(x, 178, 230, 78, color[1], color[2], 8))
        p.append(text(x + 14, 206, big, 20, color[3], 700))
        p.append(text(x + 14, 224, label, 8.8, INK, 700))
        p.append(text(x + 14, 240, note, 8.0, BODY, 400))

    # benchmark chips
    p.append(text(20, 282, "Chat 成绩单：强在数学/代码竞赛，弱在事实知识与软件工程", 10.4, INK, 700))
    chips = [
        ("MMLU", "88.5", BLUE),
        ("MMLU-Pro", "75.9", BLUE),
        ("MATH-500", "90.2", TEAL),
        ("AIME 2024", "39.2", TEAL),
        ("Codeforces", "51.6", ORANGE),
        ("SWE Verified", "42.0", RED),
    ]
    for i, (name, value, color) in enumerate(chips):
        x = 20 + (i % 3) * 240
        y = 292 + (i // 3) * 46
        p.append(rect(x, y, 222, 40, color[1], color[2], 6))
        p.append(text(x + 12, y + 25, value, 15, color[3], 700))
        p.append(text(x + 64, y + 25, name, 9.0, BODY, 400))

    p.append(rect(20, 390, 710, 22, GRAY[1], GRAY[2], 5))
    p.append(text(34, 405, "数字的边界：只算官方训练，不含研究/消融/数据/人工；$2/GPU·h 是假设，不是账单", 8.2, MUTED, 400))
    p.append(text(375, 425, "2.788M 是“官方训练算力的租用等价”，不是“做出 V3 的全部成本”", 8.6, MUTED, 400, "middle"))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-moe": fig02,
        "fig03-pipeline": fig03,
        "fig04-ledger": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
