#!/usr/bin/env python3
"""Generate the four diagrams for the Qwen3.5 paper-reading article.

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#166534")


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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Qwen3.5 的八个尺寸与稀疏度", "3 个 MoE + 5 个稠密；397B 只激活 17B，35B-A3B 只激活 3B")]

    p.append(text(25, 104, "MoE（3 个）", 11.5, PURPLE[3], 700))
    moe = [
        (25, "397B-A17B", "397B / 17B · 4.3%", "60 层 · 512 专家（10+1）"),
        (265, "122B-A10B", "122B / 10B · 8.2%", "48 层 · 256 专家（8+1）"),
        (505, "35B-A3B", "35B / 3B · 8.6%", "40 层 · 256 专家（8+1）"),
    ]
    for x, name, scale, structure in moe:
        p.append(rect(x, 114, 220, 80, PURPLE[1], PURPLE[2], 10))
        p.append(rect(x, 114, 220, 5, PURPLE[0], None, 3))
        p.append(text(x + 13, 140, name, 15, PURPLE[3], 700))
        p.append(text(x + 13, 161, scale, 9.2, BODY, 600))
        p.append(text(x + 13, 180, structure, 8.4, BODY, 400))

    p.append(text(25, 222, "稠密（5 个）", 11.5, BLUE[3], 700))
    dense = [
        (25, "27B", "64 层", "FFN 17,408"),
        (169, "9B", "32 层", "FFN 12,288"),
        (313, "4B", "32 层", "FFN 9,216"),
        (457, "2B", "24 层", "FFN 6,144"),
        (601, "0.8B", "24 层", "FFN 3,584"),
    ]
    for x, name, layers, ffn in dense:
        p.append(rect(x, 232, 134, 70, BLUE[1], BLUE[2], 10))
        p.append(rect(x, 232, 134, 5, BLUE[0], None, 3))
        p.append(text(x + 11, 257, name, 14, BLUE[3], 700))
        p.append(text(x + 11, 275, layers, 8.8, BODY, 500))
        p.append(text(x + 11, 292, ffn, 8.0, MUTED, 400))

    p.append(rect(25, 320, 700, 52, GRAY[1], GRAY[2], 10))
    p.append(text(40, 342, "激活比例：397B 4.3% · 122B 8.2% · 35B 8.6%（Qwen3-235B 是 9.4%）", 9.4, BODY, 500))
    p.append(text(40, 362, "原生上下文 262,144；全部 Apache 2.0；全部带视觉编码器", 9.4, BODY, 400))

    p.append(footer("397B 是总参数、17B 是每 token 激活：显存按 397B 装，算力大致按 17B 走", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "3:1 混合注意力：75% 层换效率，25% 层保召回", "每 4 层一个块：3 × Gated DeltaNet + 1 × Gated Attention，每层后接 MoE")]

    p.append(text(25, 100, "一个四层块（397B 共 15 块 = 60 层）", 11.5, INK, 700))
    blocks = [
        (25, "GDN 层", "线性注意力", "固定状态 · 解码 O(1)", PURPLE),
        (195, "GDN 层", "线性注意力", "固定状态 · 解码 O(1)", PURPLE),
        (365, "GDN 层", "线性注意力", "固定状态 · 解码 O(1)", PURPLE),
        (535, "Gated Attention", "全注意力", "GQA 2 KV · 头维 256", TEAL),
    ]
    for x, name, kind, note, color in blocks:
        p.append(rect(x, 110, 160, 108, color[1], color[2], 12))
        p.append(rect(x, 110, 160, 6, color[0], None, 3))
        p.append(text(x + 12, 137, name, 11.8, color[3], 700))
        p.append(text(x + 12, 159, kind, 9.2, BODY, 500))
        p.append(text(x + 12, 180, note, 8.4, BODY, 400))
        p.append(text(x + 12, 202, "→ MoE", 8.8, color[0], 600))

    for x in (185, 355, 525):
        p.append(line(x, 164, x + 10, 164, LINE, 2, marker="arrow"))

    p.append(rect(25, 234, 700, 34, GRAY[1], GRAY[2], 8))
    p.append(text(40, 256, "397B：45 层 GDN + 15 层 Gated Attention；35B：30 + 10；27B：48 + 16；9B：24 + 8", 9.0, BODY, 500))

    cards = [
        (25, "稀疏 MoE", "512 专家 · 10 路由 + 1 共享", "专家中间维 1,024", PURPLE),
        (265, "多步 MTP", "训练时预测多个未来 token", "推理时可当投机解码 draft", ORANGE),
        (505, "词表与视觉", "248,320 词表（约 25 万）", "视觉编码器 SigLIP2", BLUE),
    ]
    for x, name, line1, line2, color in cards:
        p.append(rect(x, 284, 220, 78, color[1], color[2], 10))
        p.append(rect(x, 284, 220, 5, color[0], None, 3))
        p.append(text(x + 12, 309, name, 11.5, color[3], 700))
        p.append(text(x + 12, 330, line1, 8.4, BODY, 400))
        p.append(text(x + 12, 348, line2, 8.4, MUTED, 400))

    p.append(footer("3:1 比例与 GDN 选型继承自 Qwen3-Next；Qwen3.5 没有重新给这个比例做消融", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "预训练三线 + 训练基础设施", "力量、效率、覆盖同时押注；系统把多模态训练吞吐拉到接近纯文本")]

    cols = [
        (25, "Power 力量", "多模态 token 显著扩容", ["201 语言 / 250k 词表", "397B-Base ≈ >1T Qwen3-Max-Base"], BLUE),
        (265, "Efficiency 效率", "32K / 256K 解码吞吐", ["8.6× / 19.0× vs Qwen3-Max", "3.5× / 7.2× vs Qwen3-235B"], TEAL),
        (505, "Versatility 覆盖", "文本-视觉早期融合", ["STEM / 视频数据扩容", "同规模超越 Qwen3-VL"], ORANGE),
    ]
    for x, name, big, notes, color in cols:
        p.append(rect(x, 96, 220, 118, color[1], color[2], 12))
        p.append(rect(x, 96, 220, 6, color[0], None, 3))
        p.append(text(x + 13, 123, name, 11.5, color[3], 700))
        p.append(text(x + 13, 148, big, 10.2, BODY, 600))
        for i, note in enumerate(notes):
            p.append(text(x + 13, 172 + i * 19, note, 8.4, BODY, 400))

    p.append(text(25, 246, "训练基础设施：三条流水线", 11.5, INK, 700))
    infra = [
        (25, "异构并行", "视觉 / 语言解耦并行策略", "多模态吞吐接近纯文本 100%", TEAL),
        (265, "原生 FP8", "激活 / 路由 / GEMM 低精度", "激活显存约降 50%，提速 >10%", PURPLE),
        (505, "异步 RL", "训练-推理完全分离", "端到端 3–5×，百万级 agent", ORANGE),
    ]
    for x, name, how, gain, color in infra:
        p.append(rect(x, 256, 220, 84, color[1], color[2], 10))
        p.append(rect(x, 256, 220, 5, color[0], None, 3))
        p.append(text(x + 12, 281, name, 11.5, color[3], 700))
        p.append(text(x + 12, 303, how, 8.3, BODY, 400))
        p.append(text(x + 12, 323, gain, 8.3, MUTED, 400))

    p.append(rect(25, 356, 700, 34, GRAY[1], GRAY[2], 8))
    p.append(text(40, 378, "官方未给主模型 token 总数；只在 FP8 段落说“稳定扩展到数十万亿 token”", 9.0, BODY, 500))

    p.append(footer("8.6× / 19.0× 是解码吞吐，不是端到端延迟；3–5× 是 RL 框架加速，不是模型能力", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "Qwen3.5-397B 的能力地图", "强在指令跟随 / Agent 规划 / 视觉数学 / OCR；短在硬科学 / 竞赛代码 / 仓库级工程")]

    cards = [
        (25, 96, "IFBench", "76.5", "表内最高", GREEN),
        (195, 96, "MultiChallenge", "67.6", "表内最高", GREEN),
        (365, 96, "MathVision", "88.6", "表内最高", GREEN),
        (535, 96, "OCRBench", "93.1", "表内最高", GREEN),
        (25, 216, "HLE", "28.7", "Gemini-3 Pro 37.5", RED),
        (195, 216, "LiveCodeBench v6", "83.6", "Gemini-3 Pro 90.7", RED),
        (365, 216, "SWE-bench Verified", "76.4", "Claude 4.5 Opus 80.9", RED),
        (535, 216, "AA-LCR", "68.7", "Claude 4.5 Opus 74.0", ORANGE),
    ]
    for x, y, title, big, note, color in cards:
        p.append(rect(x, y, 160, 104, color[1], color[2], 12))
        p.append(rect(x, y, 160, 6, color[0], None, 3))
        p.append(text(x + 12, y + 28, title, 10.2, color[3], 700))
        p.append(text(x + 12, y + 56, big, 20, color[3], 700))
        p.append(text(x + 12, y + 78, note, 8.2, BODY, 400))

    p.append(rect(25, 338, 700, 34, GRAY[1], GRAY[2], 8))
    p.append(text(40, 360, "绿色：领先项；橙色：互有胜负；红色：明显短板", 9.0, BODY, 500))

    p.append(footer("思考模式；跨模型数字来自各自自报，不是受控实验；BrowseComp 等特殊口径见正文", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-family": fig01,
        "fig02-architecture": fig02,
        "fig03-training": fig03,
        "fig04-benchmarks": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
