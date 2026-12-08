#!/usr/bin/env python3
"""Generate the four diagrams for the Gemma 4 paper-reading article.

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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.2, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.2, MUTED, 400, "middle")}
  </g>
</svg>
"""


def fig01():
    w, h = 750, 430
    p = [header(w, h, "Gemma 4：五个尺寸，一条多模态产品线",
                "E2B/E4B 用 per-layer embeddings；12B 编码器-free；26B-A4B 是 MoE；31B 是 dense 旗舰")]

    cards = [
        (10, "E2B", "2.3B", "effective / 5.1B total", "总参数 5.1B（含 PLE）",
         "音频 305M · 视觉 150M", "4.6 → 0.8GB", "局部/全局 4:1", "端侧 / 手机", BLUE),
        (158, "E4B", "4.5B", "effective / 8.0B total", "总参数 8.0B（含 PLE）",
         "音频 305M · 视觉 150M", "9.0 → 2.3GB", "局部/全局 5:1", "端侧 / 单卡", TEAL),
        (306, "12B", "12B", "dense / 12.3B total", "总参数 12.3B",
         "无视觉 / 音频编码器", "24.0 → 7.65GB", "局部/全局 5:1", "单卡 / 统一", ORANGE),
        (454, "26B-A4B", "3.8B", "active / 26.2B total", "总参数 26.2B（MoE）",
         "视觉 550M · 无音频", "52.0/7.6 → 16.2/2.8GB", "局部/全局 5:1", "MoE / 高吞吐", PURPLE),
        (602, "31B", "31B", "dense / 31.8B total", "总参数 31.8B",
         "视觉 550M · 无音频", "64.0 → 19.2GB", "局部/全局 5:1", "工作站 / 旗舰", RED),
    ]
    for x, name, eff, sub, total, enc, mem, attn, where, color in cards:
        p.append(rect(x, 88, 138, 212, "#ffffff", color[2], 10))
        p.append(rect(x, 88, 138, 6, color[0], None, 3))
        p.append(text(x + 11, 114, name, 12.0, color[3], 700))
        p.append(text(x + 11, 143, eff, 17.0, color[3], 700))
        p.append(text(x + 11, 159, sub, 7.2, MUTED, 400))
        p.append(line(x + 11, 169, x + 127, 169, GRAY[2], 1.0))
        p.append(text(x + 11, 188, total, 7.8, BODY, 400))
        p.append(text(x + 11, 204, enc, 7.8, BODY, 400))
        p.append(text(x + 11, 220, mem, 7.8, color[3], 700))
        p.append(text(x + 11, 236, attn, 7.8, BODY, 400))
        p.append(rect(x + 11, 252, 116, 26, color[1], color[2], 5))
        p.append(text(x + 69, 269, where, 7.6, color[3], 700, "middle"))

    p.append(rect(10, 314, 730, 62, GRAY[1], GRAY[2], 8))
    p.append(text(24, 333, "名字口径：E = effective，A = active；E2B/E4B 的 PLE（2,340M / 2,820M）不计入 effective，但会占内存。", 8.8, INK, 700))
    p.append(text(24, 350, "Table 3 的 bf16 也只按 effective 算：E2B 4.6GB、E4B 9.0GB 不含 PLE；端侧容量规划要自己补这一块。", 8.2, BODY, 400))
    p.append(text(24, 366, "12B 是唯一没有独立视觉/音频编码器的型号；26B-A4B/31B 有视觉但没有音频。", 8.2, BODY, 400))

    p.append(footer("参数来自 Table 1；内存来自 Table 3；Einsums 列论文未定义，本文按语言主干理解", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "注意力：4:1 / 5:1，p-RoPE 与 KV 共享",
                "37.5% 是 p-RoPE + K=V + KV 共享的合计，不是 p-RoPE 单项")]

    # left: layer patterns
    p.append(rect(20, 86, 360, 258, "#ffffff", GRAY[2], 10))
    p.append(text(34, 110, "层示意：E2B 4:1，其余 5:1", 10.4, INK, 700))

    def stack(x, label, pattern):
        p.append(text(x, 134, label, 8.4, MUTED, 600))
        y = 146
        for kind in pattern:
            color = BLUE if kind == "L" else TEAL
            p.append(rect(x, y, 58, 17, color[1], color[2], 4))
            p.append(text(x + 8, y + 12, "局部" if kind == "L" else "全局", 7.8, color[3], 700))
            p.append(text(x + 66, y + 12, "窗口 10k" if kind == "L" else "全上下文 · 1M", 7.4, BODY, 400))
            y += 21

    stack(38, "E2B：4 局部 + 1 全局", ["L", "L", "L", "L", "G"])
    stack(206, "12B/26B/31B：5 局部 + 1 全局", ["L", "L", "L", "L", "L", "G"])

    p.append(text(34, 292, "global 层：K=V（E2B/E4B 除外）", 8.2, BODY, 600))
    p.append(text(34, 308, "p-RoPE：p=0.25，只作用于 global 层", 8.2, BODY, 600))
    p.append(text(34, 324, "KV 共享：20/35（E2B）、18/42（E4B）", 8.2, BODY, 600))

    # right: KV bars
    p.append(rect(396, 86, 334, 258, "#ffffff", BLUE[2], 10))
    p.append(text(410, 110, "global KV 的相对开销", 10.4, INK, 700))
    p.append(text(410, 132, "global only", 8.4, BODY, 600))
    p.append(rect(410, 140, 290, 17, GRAY[1], None, 3))
    p.append(rect(410, 140, 290, 17, GRAY[2], GRAY[0], 3))
    p.append(text(704, 153, "100%", 8.4, GRAY[3], 700, "end"))
    p.append(text(410, 180, "Gemma 4（三项合计）", 8.4, BODY, 600))
    p.append(rect(410, 188, 290, 17, GRAY[1], None, 3))
    p.append(rect(410, 188, 181, 17, BLUE[2], BLUE[0], 3))
    p.append(text(704, 201, "≤ 62.5%", 8.4, BLUE[3], 700, "end"))

    p.append(text(410, 232, "p-RoPE：25% 维度带位置信息", 8.0, BODY, 400))
    p.append(text(410, 248, "K=V：global 层省一份 V", 8.0, BODY, 400))
    p.append(text(410, 264, "KV 共享：跨层复用 K/V", 8.0, BODY, 400))
    p.append(rect(410, 280, 290, 42, TEAL[1], TEAL[2], 6))
    p.append(text(422, 297, "p-RoPE 不是单独贡献 37.5%；论文写的是", 7.6, TEAL[3], 600))
    p.append(text(422, 312, "combined / up to，别把三项合并的账记到一项上。", 7.6, TEAL[3], 600))

    p.append(rect(20, 356, 710, 32, GRAY[1], GRAY[2], 8))
    p.append(text(34, 376, "论文没给局部窗口、层数、头数、GQA；不能沿用 Gemma 3 的 1,024。", 8.8, INK, 700))

    p.append(footer("§2：4:1 for E2B，5:1 for the rest；p=0.25；RoPE 1M global / 10k local", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "12B：把视觉和音频编码器都拆掉",
                "图像 48×48×3 → 35M matmul；音频 40ms@16kHz = 640 维 → 线性投影")]

    # left: encoder-based
    p.append(rect(20, 86, 350, 150, "#ffffff", TEAL[2], 10))
    p.append(text(34, 109, "有编码器：E4B / 31B", 10.0, INK, 700))
    p.append(rect(34, 122, 74, 30, TEAL[1], TEAL[2], 5))
    p.append(text(71, 141, "图像", 8.2, TEAL[3], 700, "middle"))
    p.append(line(112, 137, 136, 137, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(rect(140, 122, 96, 30, "#ffffff", TEAL[2], 5))
    p.append(text(188, 141, "ViT 150M/550M", 7.8, INK, 600, "middle"))
    p.append(line(238, 137, 262, 137, TEAL[0], 1.4, marker="arrow-teal"))
    p.append(rect(266, 122, 88, 30, TEAL[1], TEAL[2], 5))
    p.append(text(310, 141, "soft tokens", 7.8, TEAL[3], 600, "middle"))

    p.append(rect(34, 164, 74, 30, ORANGE[1], ORANGE[2], 5))
    p.append(text(71, 183, "音频", 8.2, ORANGE[3], 700, "middle"))
    p.append(line(112, 179, 136, 179, ORANGE[0], 1.4, marker="arrow-orange"))
    p.append(rect(140, 164, 96, 30, "#ffffff", ORANGE[2], 5))
    p.append(text(188, 183, "USM 305M", 7.8, INK, 600, "middle"))
    p.append(line(238, 179, 262, 179, ORANGE[0], 1.4, marker="arrow-orange"))
    p.append(rect(266, 164, 88, 30, ORANGE[1], ORANGE[2], 5))
    p.append(text(310, 183, "连续表示", 7.8, ORANGE[3], 600, "middle"))

    p.append(text(34, 218, "两段式：编码器冻结，LLM 只吃编码后的 token。", 7.8, MUTED, 400))

    # right: encoder-free
    p.append(rect(380, 86, 350, 150, "#ffffff", PURPLE[2], 10))
    p.append(text(394, 109, "12B：encoder-free", 10.0, INK, 700))
    p.append(rect(394, 122, 96, 30, PURPLE[1], PURPLE[2], 5))
    p.append(text(442, 141, "48×48×3 patch", 7.8, PURPLE[3], 700, "middle"))
    p.append(line(494, 137, 518, 137, PURPLE[0], 1.4, marker="arrow-purple"))
    p.append(rect(522, 122, 82, 30, "#ffffff", PURPLE[2], 5))
    p.append(text(563, 141, "35M matmul", 7.8, INK, 600, "middle"))
    p.append(line(608, 137, 632, 137, PURPLE[0], 1.4, marker="arrow-purple"))
    p.append(rect(636, 122, 78, 30, PURPLE[1], PURPLE[2], 5))
    p.append(text(675, 141, "LLM", 8.2, PURPLE[3], 700, "middle"))

    p.append(rect(394, 164, 96, 30, RED[1], RED[2], 5))
    p.append(text(442, 183, "40ms = 640 维", 7.6, RED[3], 700, "middle"))
    p.append(line(494, 179, 518, 179, RED[0], 1.4, marker="arrow-red"))
    p.append(rect(522, 164, 82, 30, "#ffffff", RED[2], 5))
    p.append(text(563, 183, "线性投影", 7.8, INK, 600, "middle"))
    p.append(line(608, 179, 632, 179, RED[0], 1.4, marker="arrow-red"))
    p.append(rect(636, 164, 78, 30, RED[1], RED[2], 5))
    p.append(text(675, 183, "LLM", 8.2, RED[3], 700, "middle"))

    p.append(text(394, 218, "无编码器：没有 ViT，没有 USM；音频也不加位置编码。", 7.8, MUTED, 400))

    # bottom: algorithm
    p.append(rect(20, 250, 710, 100, "#ffffff", GRAY[2], 10))
    p.append(text(34, 273, "Algorithm 1：572×1024 → 96×192 → 72 patch → 8 token", 9.6, INK, 700))
    boxes = [
        (34, "572×1024", "原图 1:1.79"),
        (176, "96×192", "Nmax=10，按像素预算缩放"),
        (338, "72 × 16×16", "3×3 pool → 8 token"),
        (530, "8 soft token", "实际 ≤ Nmax"),
    ]
    for x, title, note in boxes:
        p.append(rect(x, 286, 138, 42, GRAY[1], GRAY[2], 6))
        p.append(text(x + 69, 304, title, 8.8, INK, 700, "middle"))
        p.append(text(x + 69, 319, note, 7.2, MUTED, 400, "middle"))
    for x in (172, 334, 526):
        p.append(line(x - 4, 307, x + 4, 307, GRAY[0], 1.4, marker="arrow"))

    p.append(rect(20, 362, 710, 28, GRAY[1], GRAY[2], 8))
    p.append(text(34, 380, "省掉 550M 视觉 + 305M 音频；代价是低 token 预算下文档/信息图掉点（Table 12）。", 8.8, INK, 700))

    p.append(footer("§2.3：48×48×3 = 6,912 维；640 = 16,000Hz × 0.04s；Figure 2 / Algorithm 1", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "成绩单：Arena 1451，AIME 89.2",
                "31B 是 dense open 第一；Gemma 3 27B 是非 thinking，差距里混了多个变量")]

    # left: Arena ladder
    p.append(rect(20, 86, 380, 258, "#ffffff", PURPLE[2], 10))
    p.append(text(34, 110, "Arena Text Elo（2026-06-19）", 9.6, INK, 700))
    elo = [
        ("Claude Fable 5（闭源）", 1508, GRAY),
        ("GLM 5.1", 1475, GRAY),
        ("DeepSeek V4 Pro Thinking", 1458, GRAY),
        ("Gemma 4 31B", 1451, PURPLE),
        ("Kimi K2.5 Thinking", 1450, GRAY),
        ("Qwen 3.5 397B-A17B", 1444, GRAY),
        ("Gemma 4 26B-A4B", 1438, TEAL),
        ("Gemma 3 27B", 1366, GRAY),
    ]
    base = 1340
    span = 1520 - base
    for i, (name, value, color) in enumerate(elo):
        yy = 138 + i * 24
        p.append(text(34, yy, name, 7.4, BODY, 600))
        bar_w = max(2, (value - base) / span * 150)
        fill = color[1] if color is not GRAY else "#f1f5f9"
        stroke = color[0] if color is not GRAY else GRAY[2]
        p.append(rect(230, yy - 9, bar_w, 10, fill, stroke, 2))
        p.append(text(232 + bar_w, yy, str(value), 7.2, color[3] if color is not GRAY else BODY, 700))

    p.append(text(34, 334, "31B 距 DeepSeek V4 Pro 只差 7 分；前面的 open 模型几乎都是 MoE。", 7.6, MUTED, 400))

    # right: grouped bars
    p.append(rect(396, 86, 334, 258, "#ffffff", BLUE[2], 10))
    p.append(text(410, 110, "31B vs Gemma 3 27B（thinking）", 9.6, INK, 700))
    rows = [
        ("MMLU Pro", 67.6, 85.2),
        ("AIME 2026", 20.8, 89.2),
        ("LiveCodeBench", 29.1, 80.0),
        ("GPQA Diamond", 42.4, 84.3),
        ("MRCR 128k", 13.5, 66.4),
    ]
    for i, (name, old, new) in enumerate(rows):
        yy = 140 + i * 40
        p.append(text(410, yy, name, 7.6, BODY, 600))
        p.append(text(410, yy + 12, f"{old:.1f}", 7.0, GRAY[3], 400))
        p.append(rect(438, yy + 3, 170 * old / 100, 8, GRAY[2], GRAY[0], 2))
        p.append(text(410, yy + 24, f"{new:.1f}", 7.0, BLUE[3], 700))
        p.append(rect(438, yy + 15, 170 * new / 100, 8, BLUE[2], BLUE[0], 2))
    p.append(text(410, 334, "灰色 = Gemma 3 27B（non-thinking）；蓝色 = Gemma 4 31B", 6.8, MUTED, 400))

    p.append(rect(20, 356, 710, 32, GRAY[1], GRAY[2], 8))
    p.append(text(34, 376, "31B 比 Gemma 3 27B 高 85 分；但 31B 是 thinking，Gemma 3 是 non-thinking，不能把差距全归因于规模。", 8.6, INK, 700))

    p.append(footer("Table 4 / Table 5：Arena 1451（rank 43），AIME 89.2，MMLU Pro 85.2，MRCR 66.4", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-attention": fig02,
        "fig03-encoder-free": fig03,
        "fig04-scorecard": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
