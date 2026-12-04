#!/usr/bin/env python3
"""Generate the four diagrams for the Qwen3 paper-reading article.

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
    return f"""    {text(x, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Qwen3 的模型家族与双模式", "6 稠密 + 2 MoE；一个 checkpoint 切换思考 / 非思考")]

    p.append(text(25, 104, "稠密模型（6 个）", 11.5, BLUE[3], 700))
    dense = [
        ("0.6B", "28 层", "16 / 8"),
        ("1.7B", "28 层", "16 / 8"),
        ("4B", "36 层", "32 / 8"),
        ("8B", "36 层", "32 / 8"),
        ("14B", "40 层", "40 / 8"),
        ("32B", "64 层", "64 / 8"),
    ]
    for i, (name, layers, heads) in enumerate(dense):
        x = 25 + i * 118
        p.append(rect(x, 114, 110, 66, BLUE[1], BLUE[2], 10))
        p.append(rect(x, 114, 110, 5, BLUE[0], None, 3))
        p.append(text(x + 10, 140, name, 16, BLUE[3], 700))
        p.append(text(x + 10, 158, layers + " · Q/KV " + heads, 8.8, BODY, 400))
        p.append(text(x + 10, 173, "32K–128K 上下文", 8.4, MUTED, 400))

    p.append(text(25, 208, "MoE 模型（2 个）", 11.5, PURPLE[3], 700))
    moe = [
        (25, "Qwen3-30B-A3B", "总 30B / 激活 3B", "48 层 · 128 专家 / 激活 8", "32 / 4 头 · 128K"),
        (381, "Qwen3-235B-A22B", "总 235B / 激活 22B", "94 层 · 128 专家 / 激活 8", "64 / 4 头 · 128K"),
    ]
    for x, name, scale, experts, heads in moe:
        p.append(rect(x, 218, 344, 66, PURPLE[1], PURPLE[2], 10))
        p.append(rect(x, 218, 344, 5, PURPLE[0], None, 3))
        p.append(text(x + 12, 244, name, 15, PURPLE[3], 700))
        p.append(text(x + 12, 264, scale + "；" + experts, 9.2, BODY, 400))
        p.append(text(x + 12, 280, heads, 9.2, BODY, 400))

    p.append(text(25, 312, "同一套权重，两种推理成本", 11.5, INK, 700))
    modes = [
        (25, "/think · 默认", "AIME’24 85.7", "AIME’25 81.5 / LCB 70.7", TEAL, "慢想：长链推理，适合数学 / 代码 / 难题"),
        (381, "/no_think", "Arena-Hard 96.1", "MATH-500 91.2 / AIME’24 40.1", ORANGE, "快答：直接回应，延迟低、成本低"),
    ]
    for x, flag, big, notes, color, desc in modes:
        p.append(rect(x, 322, 344, 78, color[1], color[2], 10))
        p.append(rect(x, 322, 344, 5, color[0], None, 3))
        p.append(text(x + 12, 346, flag, 12, color[3], 700))
        p.append(text(x + 12, 370, big, 17, color[3], 700))
        p.append(text(x + 12, 390, notes, 8.8, BODY, 400))
        p.append(text(x + 190, 346, desc[:18], 8.2, MUTED, 400))

    p.append(footer("思考预算：思考长度到阈值后截断并插入 stop 指令，基于已有推理作答；论文称该能力是模式融合后自然涌现", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "预训练：36T token 与三阶段", "通用 30T+ @4K → 推理 5T @4K → 长上下文 数千亿 @32K")]

    stages = [
        (25, "S1 通用", "30T+ token", "4,096 序列长度", "119 种语言与世界知识", BLUE),
        (265, "S2 推理", "约 5T token", "4,096 序列长度", "STEM / 代码 / 推理 / 合成数据", TEAL),
        (505, "S3 长上下文", "数千亿 token", "32,768 序列长度", "75% 16–32K；25% 4–16K", PURPLE),
    ]
    for x, name, big, seq, note, color in stages:
        p.append(rect(x, 96, 220, 112, color[1], color[2], 12))
        p.append(rect(x, 96, 220, 6, color[0], None, 3))
        p.append(text(x + 14, 124, name, 12, color[3], 700))
        p.append(text(x + 14, 152, big, 18, color[3], 700))
        p.append(text(x + 14, 176, seq, 9.4, BODY, 600))
        p.append(text(x + 14, 196, note, 8.6, BODY, 400))

    for x in (245, 485):
        p.append(line(x, 152, x + 18, 152, LINE, 2, marker="arrow"))

    p.append(text(25, 240, "数据扩张的三条来源", 11.5, INK, 700))
    sources = [
        (25, "PDF 抽取", "Qwen2.5-VL 识别 + Qwen2.5 精炼", "数万亿 token", ORANGE),
        (265, "合成数据", "Qwen2.5 / Math / Coder 生成", "教科书 / 问答 / 代码", RED),
        (505, "多语言扩充", "29 → 119 种语言和方言", "低资源语言补齐", TEAL),
    ]
    for x, name, how, note, color in sources:
        p.append(rect(x, 250, 220, 82, color[1], color[2], 10))
        p.append(text(x + 12, 274, name, 11.5, color[3], 700))
        p.append(text(x + 12, 296, how, 8.6, BODY, 400))
        p.append(text(x + 12, 316, note, 8.6, MUTED, 400))

    p.append(rect(25, 348, 700, 52, GRAY[1], GRAY[2], 10))
    p.append(text(40, 370, "实例级配比：30T+ token 按教育价值 / 领域 / 学科 / 安全打标，用小代理模型做消融", 9.2, BODY, 400))
    p.append(text(40, 390, "词表 151,669；推理时用 YARN + DCA 把 32K 扩到 128K（4×）", 9.2, BODY, 400))

    p.append(footer("论文未公开实例级配方与来源比例；36T 中含数万亿合成 token，外部无法完整复现", 422))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "后训练：四阶段流水线 + 强到弱蒸馏", "旗舰走完整四阶段；小模型用教师 logits 蒸馏，约 1/10 GPU 小时")]

    stages = [
        (22, "1 长 CoT 冷启动", "long-CoT SFT", ["数学 / 代码 / STEM", "六条过滤规则", "少样本、少步数"], BLUE),
        (196, "2 推理 RL", "GRPO", ["3,995 对验证题", "大 batch / 多 rollout", "AIME 70.1 → 85.1"], TEAL),
        (370, "3 模式融合", "/think · /no_think", ["思考数据：拒绝采样", "非思考：多渠道 SFT", "空 think 块"], PURPLE),
        (544, "4 通用 RL", "20+ 任务", ["规则 / 模型奖励", "Agent 多轮交互", "RAG 抑幻觉"], ORANGE),
    ]
    cw, ch, y = 160, 138, 96
    for x, name, big, notes, color in stages:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 11, y + 26, name, 10.2, color[3], 700))
        p.append(text(x + 11, y + 50, big, 13, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 11, y + 76 + i * 18, note, 8.4, BODY, 400))

    for x in (182, 356, 530):
        p.append(line(x, y + ch / 2, x + 12, y + ch / 2, LINE, 2, marker="arrow"))

    p.append(text(25, 274, "强到弱蒸馏：5 个稠密 + 1 个 MoE", 11.5, INK, 700))
    distill = [
        (25, "Off-policy", "教师 /think 与 /no_think 输出", "先学会基础推理与切换", BLUE),
        (265, "On-policy", "学生自采样，对齐教师 logits", "最小化 KL；扩探索空间", TEAL),
        (505, "收益", "1,800 vs 17,920 GPU 小时", "8B 上比 RL 高 6.8–10.0 分", ORANGE),
    ]
    for x, name, how, note, color in distill:
        p.append(rect(x, 284, 220, 88, color[1], color[2], 10))
        p.append(rect(x, 284, 220, 5, color[0], None, 3))
        p.append(text(x + 12, 308, name, 11.5, color[3], 700))
        p.append(text(x + 12, 330, how, 8.4, BODY, 400))
        p.append(text(x + 12, 352, note, 8.6, MUTED, 400))

    p.append(footer("蒸馏把 AIME’24 Pass@64 从 90.0 提到 93.3、AIME’25 从 83.3 提到 86.7；RL 的 Pass@64 不变", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "235B-A22B 思考模式的能力地图", "强在数学 / 代码 / Agent，短在通用科学 / 多语言知识")]

    cards = [
        (25, 96, "AIME’24", "85.7", TEAL, ["o1 74.3 / R1 79.8", "Gemini 2.5 Pro 92.0", "竞赛数学"]),
        (265, 96, "AIME’25", "81.5", TEAL, ["o1 79.2 / R1 70.0", "Gemini 2.5 Pro 86.7", "竞赛数学"]),
        (505, 96, "LiveCodeBench v5", "70.7", TEAL, ["o1 63.9 / R1 64.3", "Gemini 2.5 Pro 70.4", "无污染代码"]),
        (25, 232, "CodeForces", "2056", TEAL, ["o1 1891 / R1 2029", "Gemini 2001", "Elo 98.2%"]),
        (265, 232, "GPQA-Diamond", "71.1", RED, ["o1 78.0 / R1 71.5", "Gemini 84.0", "研究生科学"]),
        (505, 232, "INCLUDE / MMMLU", "78.7 / 84.3", ORANGE, ["Gemini 85.1 / 86.9", "o1 84.6 / 88.4", "多语言知识"]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 120, color[1], color[2], 12))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 14, y + 28, title, 11.2, color[3], 700))
        p.append(text(x + 14, y + 60, big, 21, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 82 + i * 14, note, 8.4, BODY, 400))

    p.append(footer("绿色：领先或接近最强；橙色：互有胜负；红色：明显短板。跨论文数字非受控实验", 422))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-family": fig01,
        "fig02-pretrain": fig02,
        "fig03-posttrain": fig03,
        "fig04-benchmarks": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
