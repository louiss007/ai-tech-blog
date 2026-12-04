#!/usr/bin/env python3
"""Generate the four diagrams for the Gemma 3 paper-reading article.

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
    p = [header(w, h, "Gemma 3：四个尺寸，一条多模态产品线",
                "1B 纯文本；4B/12B/27B 带视觉；128K 上下文；27B 总参数 27.43B")]

    cards = [
        (20, "1B", "1.000B", "非嵌入 0.698B", "2T token", "32K", "512 TPUv5e", "手机 / CPU 文本", BLUE),
        (196, "4B", "4.301B", "非嵌入 3.209B", "4T token", "128K", "2,048 TPUv5e", "端侧 / 单卡多模态", TEAL),
        (372, "12B", "12.188B", "非嵌入 10.759B", "12T token", "128K", "6,144 TPUv4", "单机 / 单卡", ORANGE),
        (548, "27B", "27.433B", "非嵌入 25.600B", "14T token", "128K", "6,144 TPUv5p", "工作站 / 服务端", PURPLE),
    ]
    for x, name, total, nonemb, tokens, ctx, chips, where, color in cards:
        p.append(rect(x, 90, 166, 210, "#ffffff", color[2], 10))
        p.append(rect(x, 90, 166, 6, color[0], None, 3))
        p.append(text(x + 14, 118, name, 14, color[3], 700))
        p.append(text(x + 14, 148, total, 18, color[3], 700))
        p.append(text(x + 14, 166, "总参数（加总）", 8.6, MUTED, 400))
        p.append(text(x + 14, 190, nonemb, 10.4, INK, 700))
        p.append(line(x + 14, 202, x + 152, 202, GRAY[2], 1.1))
        p.append(text(x + 14, 220, tokens, 9.0, BODY, 400))
        p.append(text(x + 14, 238, f"上下文 {ctx}", 9.0, BODY, 400))
        p.append(text(x + 14, 256, chips, 8.8, BODY, 400))
        p.append(text(x + 14, 282, where, 9.0, color[3], 700))

    chips = [
        (20, "262k 词表", "Gemini 2.0 分词器", BLUE),
        (196, "5:1 局部/全局", "窗口 1,024", TEAL),
        (372, "256 tokens/图", "400M SigLIP", ORANGE),
        (548, "QAT int4 / fp8", "27B 权重 14.1GB", PURPLE),
    ]
    for x, title, note, color in chips:
        p.append(rect(x, 316, 166, 60, color[1], color[2], 9))
        p.append(text(x + 12, 338, title, 9.8, color[3], 700))
        p.append(text(x + 12, 358, note, 8.8, INK, 400))

    p.append(rect(20, 388, 710, 26, GRAY[1], GRAY[2], 6))
    p.append(text(34, 405, "名字更接近总参数；非嵌入参数是 0.698B / 3.209B / 10.759B / 25.600B", 9.4, BODY, 400))

    p.append(footer("参数按 Table 1 三列相加；论文没有解释命名口径，这是本文的算术", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "架构：5 层局部 + 1 层全局，窗口 1,024",
                "只有全局层看全上下文；128K 的 KV cache 主要花在 1/6 的层上")]

    # left: layer stack
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "层示意（从第一层开始）", 10.5, INK, 700))
    pattern = ["局部"] * 5 + ["全局"] + ["局部"] * 4
    y = 128
    for i, kind in enumerate(pattern):
        color = BLUE if kind == "局部" else TEAL
        p.append(rect(36, y, 92, 18, color[1], color[2], 4))
        p.append(text(46, y + 13, f"第 {i + 1} 层 · {kind}", 8.4, color[3], 700))
        p.append(text(144, y + 13, "窗口 1,024" if kind == "局部" else "全上下文", 8.4, BODY, 400))
        y += 20
    p.append(text(36, 352, "5 局部 + 1 全局循环；1B 上下文 32K，其余 128K", 8.4, MUTED, 400))

    # right: KV cache bars
    p.append(rect(396, 90, 334, 270, "#ffffff", ORANGE[2], 10))
    p.append(text(410, 114, "32K 上下文的 KV cache 占比（2B 消融）", 9.6, INK, 700))
    bars = [
        ("global only", 60, "60%", GRAY[0], GRAY[2]),
        ("1:3 + sw=1024", 15, "15%", ORANGE[0], ORANGE[2]),
        ("5:1 + sw=1024", 12, "更低", TEAL[0], TEAL[2]),
    ]
    base_y = 138
    for i, (name, pct, label, color, stroke) in enumerate(bars):
        yy = base_y + i * 34
        p.append(text(410, yy + 12, name, 8.2, BODY, 600))
        p.append(rect(500, yy, 170, 16, GRAY[1], None, 3))
        p.append(rect(500, yy, 170 * pct / 60, 16, stroke, color, 3))
        p.append(text(678, yy + 12, label, 8.6, color, 700))
    p.append(text(410, 248, "KV 增量（Table 3，32K）", 9.2, INK, 700))
    p.append(text(410, 270, "1B 0.9GB · 4B 4.7GB · 12B 14.9GB · 27B 18.7GB", 8.0, BODY, 400))
    p.append(text(410, 290, "四种权重格式下增量相同 → KV 统一按 8 bit 计", 7.8, MUTED, 400))
    p.append(text(410, 314, "27B：14.1GB int4 权重 + 18.7GB KV = 32.8GB", 8.0, ORANGE[3], 700))
    p.append(text(410, 336, "128K 粗算再乘约 4×，约 89GB（上限）", 8.0, RED[3], 700))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "支持 128K ≠ 128K 同样好：27B IT 的 RULER 从 91.1 掉到 66.0", 9.0, INK, 700))
    p.append(text(34, 402, "局部窗口 512 到 4,096 的困惑度差异很小；1,024 是成本与质量的折中", 8.6, BODY, 400))

    p.append(footer("Fig. 5/6：global only 的 KV 开销约 60%，1:3 + sw=1024 降到 15% 以下", 424))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "视觉与量化：256 个 token，14.1GB 权重",
                "SigLIP 896×896 冻结；Pan & Scan 只在推理时补分辨率；QAT 把 27B 压到 int4")]

    # left: vision pipeline
    p.append(rect(20, 90, 360, 270, "#ffffff", TEAL[2], 10))
    p.append(text(34, 114, "一张图 = 256 个 soft token", 10.5, INK, 700))
    p.append(rect(36, 132, 72, 56, TEAL[1], TEAL[2], 6))
    p.append(text(72, 164, "896×896", 9.0, TEAL[3], 700, "middle"))
    p.append(line(112, 160, 142, 160, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(rect(146, 132, 96, 56, "#ffffff", TEAL[2], 6))
    p.append(text(194, 154, "SigLIP 400M", 9.0, INK, 700, "middle"))
    p.append(text(194, 172, "冻结", 8.2, MUTED, 400, "middle"))
    p.append(line(246, 160, 276, 160, TEAL[0], 1.8, marker="arrow-teal"))
    p.append(rect(280, 132, 84, 56, TEAL[1], TEAL[2], 6))
    p.append(text(322, 154, "256 个", 9.0, TEAL[3], 700, "middle"))
    p.append(text(322, 172, "soft token", 8.2, TEAL[3], 400, "middle"))

    p.append(text(34, 218, "Pan & Scan：推理时把大图/非方图切块", 9.4, INK, 700))
    for i in range(3):
        p.append(rect(36 + i * 40, 232, 34, 30, ORANGE[1], ORANGE[2], 4))
    p.append(text(160, 252, "非重叠切块 → 896×896 → 最多 N 块", 8.4, BODY, 400))
    p.append(text(34, 288, "训练时编码器冻结；4B/12B/27B 共用同一个编码器", 8.4, MUTED, 400))
    p.append(text(34, 310, "P&S 是推理时优化，可以关掉换速度", 8.4, MUTED, 400))
    p.append(text(34, 336, "1B 没有视觉编码器，是纯文本模型", 8.6, RED[3], 700))

    # right: QAT bars
    p.append(rect(396, 90, 334, 270, "#ffffff", PURPLE[2], 10))
    p.append(text(410, 114, "27B 的内存账（GB，32K 上下文）", 9.8, INK, 700))
    bars = [
        ("bf16 权重", 54.0, GRAY[0]),
        ("int4 权重", 14.1, PURPLE[0]),
        ("int4 + KV", 32.8, ORANGE[0]),
        ("SFP8 权重", 27.4, TEAL[0]),
        ("SFP8 + KV", 46.1, RED[0]),
    ]
    maxv = 80.0
    for i, (name, value, color) in enumerate(bars):
        yy = 136 + i * 36
        p.append(text(410, yy + 12, name, 8.2, BODY, 600))
        p.append(rect(500, yy, 170, 16, GRAY[1], None, 3))
        p.append(rect(500, yy, 170 * value / maxv, 16, color, color, 3))
        p.append(text(676, yy + 12, f"{value:.1f}", 8.4, color, 700))
    p.append(text(410, 326, "14.1GB 能进 24GB 卡；32.8GB 不能", 8.6, ORANGE[3], 700))
    p.append(text(410, 344, "QAT 约 5,000 步；论文没有给量化后的精度表", 8.0, MUTED, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "P&S 对文档类任务增益最大：27B 的 InfoVQA +17.0、DocVQA +4.8", 9.0, INK, 700))
    p.append(text(34, 402, "固定 256 tokens/图 是成本控制，也是细节压缩；高分辨率图不会免费变清楚", 8.6, BODY, 400))

    p.append(footer("Table 7/8：896 分辨率最好；Table 3：27B bf16 54.0GB → int4 14.1GB", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "成绩单：后训练把数学和代码拉起来",
                "27B IT 对 Gemma 2 27B：MATH +33.4、HumanEval +36.0；知识项只涨一点")]

    # left: benchmark bars
    p.append(rect(20, 90, 360, 270, "#ffffff", BLUE[2], 10))
    p.append(text(34, 114, "Gemma 2 27B IT vs Gemma 3 27B IT", 10.2, INK, 700))
    rows = [
        ("MATH", 55.6, 89.0),
        ("HumanEval", 51.8, 87.8),
        ("MMLU-Pro", 56.9, 67.5),
        ("SimpleQA", 9.2, 10.0),
    ]
    for i, (name, old, new) in enumerate(rows):
        yy = 142 + i * 48
        p.append(text(34, yy, name, 8.6, BODY, 600))
        p.append(text(120, yy, f"{old:.1f}", 8.2, GRAY[3], 400))
        p.append(rect(154, yy - 11, 190 * old / 100, 10, GRAY[2], GRAY[0], 2))
        p.append(text(120, yy + 18, f"{new:.1f}", 8.2, BLUE[3], 700))
        p.append(rect(154, yy + 7, 190 * new / 100, 10, BLUE[2], BLUE[0], 2))
    p.append(text(34, 340, "灰色 = Gemma 2 27B；蓝色 = Gemma 3 27B", 8.0, MUTED, 400))
    p.append(text(34, 356, "知识项不是全面超越：SimpleQA 只 +0.8", 8.0, MUTED, 400))

    # right: Arena ladder
    p.append(rect(396, 90, 334, 270, "#ffffff", PURPLE[2], 10))
    p.append(text(410, 114, "Chatbot Arena Elo（2025-03-08 初步）", 9.6, INK, 700))
    elo = [
        ("Grok-3-Preview", 1412, GRAY),
        ("GPT-4.5-Preview", 1411, GRAY),
        ("DeepSeek-R1", 1363, GRAY),
        ("Gemma-3-27B-IT", 1338, PURPLE),
        ("DeepSeek-V3", 1318, GRAY),
        ("Llama-3.1-405B", 1269, GRAY),
        ("Llama-3.3-70B", 1257, GRAY),
        ("Gemma-2-27B", 1220, GRAY),
    ]
    for i, (name, value, color) in enumerate(elo):
        yy = 140 + i * 27
        p.append(text(410, yy, name, 7.6, BODY, 600))
        bar_w = (value - 1180) / (1440 - 1180) * 130
        p.append(rect(560, yy - 10, bar_w, 11, color[1] if color is not GRAY else "#f1f5f9",
                      color[0], 2))
        p.append(text(562 + bar_w, yy, str(value), 7.8, color[3] if color is not GRAY else BODY, 700))
    p.append(text(410, 350, "Elo 不计视觉能力；排名是相对分数", 7.8, MUTED, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "27B 的 Arena 1338，高于 DeepSeek-V3 1318、Llama-3.1-405B 1269", 9.0, INK, 700))
    p.append(text(34, 402, "但低于 DeepSeek-R1 1363、o1 1352；它是“小尺寸多模态”的位置，不是 SOTA 推理", 8.6, BODY, 400))

    p.append(footer("Table 6/18：MATH 55.6→89.0；Table 5：Arena 1338，rank 9", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-architecture": fig02,
        "fig03-vision-qat": fig03,
        "fig04-scorecard": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
