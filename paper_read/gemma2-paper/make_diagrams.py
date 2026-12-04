#!/usr/bin/env python3
"""Generate the four diagrams for the Gemma 2 paper-reading article.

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
    p = [header(w, h, "Gemma 2：三个尺寸，两条路线",
                "2B/9B 蒸馏，27B 从零；总参数 2.61B / 9.24B / 27.23B")]

    cards = [
        (20, "2B", "2.61B", "非嵌入 2.02B", "2T token", "512 TPUv5e", "蒸馏 · 教师未点名", "端侧 / CPU", BLUE),
        (260, "9B", "9.24B", "非嵌入 8.32B", "8T token", "4,096 TPUv4", "蒸馏 · 教师 27B", "单卡 / 单机", TEAL),
        (500, "27B", "27.23B", "非嵌入 26.05B", "13T token", "6,144 TPUv5p", "从零训练", "工作站 / 服务端", ORANGE),
    ]
    for x, name, total, nonemb, tokens, chips, route, where, color in cards:
        p.append(rect(x, 90, 230, 200, "#ffffff", color[2], 10))
        p.append(rect(x, 90, 230, 6, color[0], None, 3))
        p.append(text(x + 16, 118, name, 14, color[3], 700))
        p.append(text(x + 16, 152, total, 22, color[3], 700))
        p.append(text(x + 16, 172, "总参数（含嵌入）", 9.2, MUTED, 400))
        p.append(text(x + 16, 198, nonemb, 11.5, INK, 700))
        p.append(line(x + 16, 212, x + 214, 212, GRAY[2], 1.1))
        p.append(text(x + 16, 232, tokens, 9.2, BODY, 400))
        p.append(text(x + 16, 250, chips, 9.2, BODY, 400))
        p.append(text(x + 16, 268, route, 9.2, color[3], 700))

    chips = [
        (20, "256k 词表", "Gemma/Gemini 分词器", BLUE),
        (260, "8K 上下文", "4,096 局部 + 8,192 全局", TEAL),
        (500, "GQA", "num_groups = 2", ORANGE),
    ]
    for x, title, note, color in chips:
        p.append(rect(x, 310, 230, 64, color[1], color[2], 9))
        p.append(text(x + 14, 332, title, 10.5, color[3], 700))
        p.append(text(x + 14, 354, note, 9.6, INK, 400))

    p.append(rect(20, 388, 710, 26, GRAY[1], GRAY[2], 6))
    p.append(text(34, 405, "三个尺寸共用词表、上下文和注意力骨架；差别是尺寸、token 预算和是否蒸馏", 9.4, BODY, 400))

    p.append(footer("名字里的 2B/9B/27B 是非嵌入参数；总参数要加上 256k 词表的嵌入", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "架构：滑窗 + 全局，GQA，软截断",
                "每隔一层交替 4,096 局部 / 8,192 全局；KV cache 降到 MHA 的一半")]

    # left: layer stack
    p.append(rect(20, 90, 360, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "层示意（以 27B 的 46 层为例）", 10.5, INK, 700))
    labels = [
        ("全局注意力", "跨度 8,192", TEAL),
        ("局部滑窗", "窗口 4,096", BLUE),
        ("全局注意力", "跨度 8,192", TEAL),
        ("局部滑窗", "窗口 4,096", BLUE),
        ("……", "每隔一层交替", GRAY),
        ("全局注意力", "跨度 8,192", TEAL),
        ("局部滑窗", "窗口 4,096", BLUE),
    ]
    y = 128
    for name, note, color in labels:
        p.append(rect(36, y, 150, 24, color[1], color[2], 5))
        p.append(text(46, y + 16, name, 8.6, color[3], 700))
        p.append(text(196, y + 16, note, 8.4, BODY, 400))
        y += 30
    p.append(text(36, 346, "2B 26 层 · 9B 42 层 · 27B 46 层；全局层保留全上下文通路", 8.4, MUTED, 400))

    # right: GQA + soft cap
    p.append(rect(396, 90, 334, 270, "#ffffff", ORANGE[2], 10))
    p.append(text(410, 114, "GQA：每 2 个 query 头共享 1 个 KV 头", 10.2, INK, 700))
    p.append(text(410, 140, "模型", 8.0, MUTED, 700))
    p.append(text(470, 140, "头数", 8.0, MUTED, 700))
    p.append(text(520, 140, "KV 头", 8.0, MUTED, 700))
    p.append(text(580, 140, "头维", 8.0, MUTED, 700))
    p.append(text(640, 140, "KV cache", 8.0, MUTED, 700))
    rows = [("2B", "8", "4", "256", "1/2"), ("9B", "16", "8", "256", "1/2"), ("27B", "32", "16", "128", "1/2")]
    for i, (m, hd, kv, hz, cache) in enumerate(rows):
        yy = 162 + i * 22
        p.append(text(410, yy, m, 8.2, INK, 700))
        p.append(text(470, yy, hd, 8.2, BODY, 400))
        p.append(text(520, yy, kv, 8.2, BODY, 400))
        p.append(text(580, yy, hz, 8.2, BODY, 400))
        p.append(text(640, yy, cache, 8.2, TEAL[3], 700))

    p.append(line(410, 238, 716, 238, GRAY[2], 1.0))
    p.append(text(410, 260, "logit soft-capping", 9.6, ORANGE[3], 700))
    p.append(text(410, 280, "注意力：50.0 · tanh(logits / 50.0)", 8.6, BODY, 400))
    p.append(text(410, 298, "最终层：30.0 · tanh(logits / 30.0)", 8.6, BODY, 400))
    p.append(text(410, 320, "pre-norm + post-norm RMSNorm", 8.6, BODY, 400))
    p.append(text(410, 340, "GeGLU · RoPE · 共享嵌入", 8.6, BODY, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "滑窗是“把 8K 的成本压低”，不是“能处理任意长文本”；软截断不是采样温度", 9.0, INK, 700))
    p.append(text(34, 402, "GQA 用 2 组，不是最省的 MQA，而是质量/速度的折中", 8.6, BODY, 400))

    p.append(footer("Table 8：9B 上 GQA 50.8 vs MHA 50.3；Table 9：深 9B 52.0 vs 宽 9B 50.8", 424))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "蒸馏：把 one-hot 换成教师分布",
                "学生匹配教师的整个词表分布；2B/9B 用远超算力最优的 token 预算")]

    # left: one-hot vs teacher distribution
    p.append(rect(20, 90, 360, 270, "#ffffff", BLUE[2], 10))
    p.append(text(34, 114, "监督信号：one-hot vs 教师分布", 10.5, INK, 700))
    p.append(text(34, 146, "one-hot：只有目标 token 是 1", 8.8, MUTED, 400))
    p.append(rect(36, 156, 14, 60, GRAY[2], GRAY[0], 2))
    p.append(rect(56, 196, 14, 20, BLUE[0], BLUE[0], 2))
    p.append(rect(76, 156, 14, 60, GRAY[2], GRAY[0], 2))
    p.append(text(36, 232, "目标", 7.6, MUTED, 400))
    p.append(text(34, 262, "教师分布：每个 token 都有概率", 8.8, MUTED, 400))
    bars = [(36, 40, BLUE[0]), (56, 60, BLUE[0]), (76, 34, BLUE[0]), (96, 22, BLUE[0]), (116, 14, BLUE[0])]
    for x, bh, color in bars:
        p.append(rect(x, 326 - bh, 14, bh, color, color, 2))
    p.append(text(36, 346, "高概率", 7.6, MUTED, 400))
    p.append(text(96, 346, "长尾", 7.6, MUTED, 400))
    p.append(text(200, 210, "min -Σ P_T log P_S", 10.2, BLUE[3], 700))
    p.append(text(200, 232, "P_T：教师概率", 8.2, BODY, 400))
    p.append(text(200, 250, "P_S：学生概率", 8.2, BODY, 400))
    p.append(text(200, 276, "软标签 = 更密的梯度", 8.4, TEAL[3], 700))

    # right top: ablation bars
    p.append(rect(396, 90, 334, 150, "#ffffff", TEAL[2], 10))
    p.append(text(410, 114, "2B · 500B token · 3 基准平均", 9.8, INK, 700))
    p.append(text(410, 148, "从零", 8.4, BODY, 400))
    p.append(rect(470, 136, 200, 16, GRAY[1], None, 3))
    p.append(rect(470, 136, 200 * 60.3 / 70, 16, GRAY[2], GRAY[0], 3))
    p.append(text(676, 149, "60.3", 8.6, GRAY[3], 700))
    p.append(text(410, 180, "蒸馏", 8.4, BODY, 400))
    p.append(rect(470, 168, 200, 16, TEAL[1], None, 3))
    p.append(rect(470, 168, 200 * 67.7 / 70, 16, TEAL[0], TEAL[0], 3))
    p.append(text(676, 181, "67.7", 8.6, TEAL[3], 700))
    p.append(text(410, 210, "500B 已是 2B 算力最优的 10×，蒸馏仍涨 7.4 分", 8.0, MUTED, 400))

    # right bottom: perplexity
    p.append(rect(396, 252, 334, 108, "#ffffff", ORANGE[2], 10))
    p.append(text(410, 276, "困惑度：教师 7B，学生 200M/400M/1B", 9.4, INK, 700))
    p.append(text(410, 302, "从零", 8.2, BODY, 400))
    p.append(text(470, 302, "23", 8.4, GRAY[3], 700))
    p.append(text(510, 302, "19", 8.4, GRAY[3], 700))
    p.append(text(550, 302, "17", 8.4, GRAY[3], 700))
    p.append(text(410, 328, "蒸馏", 8.2, BODY, 400))
    p.append(text(470, 328, "21", 8.4, ORANGE[3], 700))
    p.append(text(510, 328, "17", 8.4, ORANGE[3], 700))
    p.append(text(550, 328, "15", 8.4, ORANGE[3], 700))
    p.append(text(590, 315, "三个尺寸都降 2 点", 8.0, MUTED, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "27B 从零训练，是 9B 的教师，也是这套配方的对照；2B 的最终教师正文没点名", 9.0, INK, 700))
    p.append(text(34, 402, "“>50×”说的是 token 预算，不是推理成本；教师前向的算力没有单独披露", 8.6, BODY, 400))

    p.append(footer("Table 6：60.3 → 67.7；Table 7：困惑度 23/19/17 → 21/17/15", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "成绩单：27B 的五个格子",
                "对 Qwen1.5 32B 五项全胜；对 Llama-3 70B 只赢 ARC-c")]

    # left: benchmark table/bars
    p.append(rect(20, 90, 380, 270, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "27B vs 32B vs 70B（Table 12）", 10.5, INK, 700))
    p.append(text(34, 138, "基准", 8.0, MUTED, 700))
    p.append(text(140, 138, "Llama-3 70B", 8.0, MUTED, 700))
    p.append(text(235, 138, "Qwen1.5 32B", 8.0, MUTED, 700))
    p.append(text(325, 138, "Gemma-2 27B", 8.0, MUTED, 700))
    rows = [
        ("MMLU", "79.2", "74.3", "75.2"),
        ("GSM8K", "76.9", "61.1", "74.0"),
        ("ARC-c", "68.8", "63.6", "71.4"),
        ("HellaSwag", "88.0", "85.0", "86.4"),
        ("WinoGrande", "85.3", "81.5", "83.7"),
    ]
    for i, (name, llama, qwen, gemma) in enumerate(rows):
        yy = 162 + i * 30
        p.append(text(34, yy, name, 8.2, BODY, 600))
        p.append(text(140, yy, llama, 8.2, GRAY[3], 400))
        p.append(text(235, yy, qwen, 8.2, ORANGE[3], 400))
        p.append(text(325, yy, gemma, 8.2, TEAL[3], 700))
    p.append(text(34, 330, "27B 对 Qwen1.5 32B 五项全胜；对 Llama-3 70B 只赢 ARC-c", 8.2, MUTED, 400))
    p.append(text(34, 346, "MMLU -4.0、GSM8K -2.9、HellaSwag -1.6、WinoGrande -1.6", 8.2, MUTED, 400))

    # right: Elo ladder
    p.append(rect(416, 90, 314, 270, "#ffffff", PURPLE[2], 10))
    p.append(text(430, 114, "Chatbot Arena Elo（2024 年中快照）", 9.8, INK, 700))
    elo = [
        ("gemma-2-27b-it", 1218, PURPLE),
        ("llama-3-70b", 1206, GRAY),
        ("gemma-2-9b-it", 1187, PURPLE),
        ("gpt-4-0314", 1186, GRAY),
        ("gemma-2-2b-it", 1126, PURPLE),
        ("gpt-3.5-turbo", 1116, GRAY),
    ]
    x0, x1 = 430, 700
    for i, (name, value, color) in enumerate(elo):
        yy = 148 + i * 32
        p.append(text(430, yy, name, 7.8, BODY, 600))
        bar_w = (value - 1080) / (1240 - 1080) * 120
        p.append(rect(x0 + 150, yy - 11, bar_w, 12, color[1], color[0], 2))
        p.append(text(x0 + 150 + bar_w + 5, yy, str(value), 8.0, color[3], 700))
    p.append(text(430, 346, "2B 的 CI ±10，和 1125/1124 基本平手", 8.0, MUTED, 400))

    p.append(rect(20, 372, 710, 34, GRAY[1], GRAY[2], 8))
    p.append(text(34, 389, "27B 填补 8B 与 70B 之间的空档；9B 打 8B 级；2B 打端侧", 9.0, INK, 700))
    p.append(text(34, 402, "Elo 是相对分数，会随榜单和时间变化；不要当成绝对能力分", 8.6, BODY, 400))

    p.append(footer("Table 12：五项 HuggingFace 基准；Table 14：Chatbot Arena Elo", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-architecture": fig02,
        "fig03-distillation": fig03,
        "fig04-scorecard": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
