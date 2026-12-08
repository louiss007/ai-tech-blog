#!/usr/bin/env python3
"""Generate the four diagrams for the Qwen-1 paper-reading article.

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
    p = [header(w, h, "Qwen-1 的模型谱系", "一条 Qwen 基座，分出 Chat / Code / Math / VL 四条产品线")]

    p.append(text(25, 100, "基座：3T token 预训练，2K 上下文", 11.5, INK, 700))
    bases = [
        (25, "Qwen-1.8B", "24 层 · 2.2T token", "仅论文评测，未开放", GRAY),
        (265, "Qwen-7B", "32 层 · 2.4T token", "开放权重", BLUE),
        (505, "Qwen-14B", "40 层 · 3.0T token", "开放权重", BLUE),
    ]
    for x, name, spec, note, color in bases:
        p.append(rect(x, 110, 220, 70, color[1], color[2], 10))
        p.append(rect(x, 110, 220, 5, color[0], None, 3))
        p.append(text(x + 12, 136, name, 15, color[3], 700))
        p.append(text(x + 12, 156, spec, 8.8, BODY, 400))
        p.append(text(x + 12, 172, note, 8.8, MUTED, 400))

    p.append(text(25, 218, "对齐：SFT → RLHF", 11.5, INK, 700))
    chat = [
        (25, "Qwen-Chat", "SFT：ChatML / 4,000 步", "RLHF：PMP → RM → PPO", TEAL),
        (265, "Code-Qwen", "继续预训练 90B token", "Code-Qwen-Chat：多阶段 SFT", ORANGE),
        (505, "Math-Qwen-Chat", "数学指令 SFT 50,000 步", "14B / 7B 两个尺寸", PURPLE),
    ]
    for x, name, a, b, color in chat:
        p.append(rect(x, 228, 220, 74, color[1], color[2], 10))
        p.append(rect(x, 228, 220, 5, color[0], None, 3))
        p.append(text(x + 12, 254, name, 14, color[3], 700))
        p.append(text(x + 12, 275, a, 8.8, BODY, 400))
        p.append(text(x + 12, 291, b, 8.8, BODY, 400))

    p.append(line(135, 180, 135, 226, LINE, 2, marker="arrow"))
    p.append(line(375, 180, 375, 226, LINE, 2, marker="arrow"))
    p.append(line(615, 180, 615, 226, LINE, 2, marker="arrow"))

    p.append(rect(25, 318, 700, 54, GRAY[1], GRAY[2], 10))
    p.append(text(40, 340, "另一条线：Qwen-VL / Qwen-VL-Chat（2023-08 单独发布，基于同一批 Qwen 基座）", 9.4, BODY, 600))
    p.append(text(40, 360, "论文的关键取舍：1.8B 只进评测表，开放的是 7B / 14B 的基座与 Chat 权重", 9.4, MUTED, 400))

    p.append(footer("Qwen = 千问（Qianwen）的音译；论文称其含义是“成千上万的提示”", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "预训练：3T token 的四层处理", "数据清洗 → 152K 词表 → LLaMA 式骨架 → 2K 上下文训练")]

    p.append(text(25, 98, "① 数据：公开网页 / 百科 / 书籍 / 代码，英文 + 中文为主", 10.6, INK, 700))
    data = [
        (25, "抽取", "HTML 正文 / 语言识别", BLUE),
        (200, "去重", "归一化精确去重\nMinHash + LSH 模糊去重", BLUE),
        (375, "过滤", "规则 + 模型打分\n色情 / 暴力 / 低质", BLUE),
        (550, "配比", "高质量来源上采样\n指令数据混入预训练", BLUE),
    ]
    for x, name, note, color in data:
        p.append(rect(x, 108, 160, 72, color[1], color[2], 9))
        p.append(text(x + 10, 130, name, 11, color[3], 700))
        first, _, second = note.partition("\n")
        p.append(text(x + 10, 150, first, 8.1, BODY, 400))
        if second:
            p.append(text(x + 10, 165, second, 8.1, BODY, 400))

    p.append(text(25, 210, "② 分词：tiktoken cl100k → 补中文 → 数字拆单字 → 约 152K", 10.6, INK, 700))
    tok = [
        (25, "起点", "cl100k_base", "GPT-3.5 / GPT-4 同源", TEAL),
        (265, "扩充", "常用中文字 / 词 + 其他语种", "提高非英语压缩率", TEAL),
        (505, "数字", "拆成单个数字", "沿用 LLaMA 做法", TEAL),
    ]
    for x, name, big, note, color in tok:
        p.append(rect(x, 220, 220, 54, color[1], color[2], 9))
        p.append(text(x + 10, 240, name, 9.5, color[3], 700))
        p.append(text(x + 10, 256, big, 9.2, BODY, 600))
        p.append(text(x + 10, 270, note, 8.2, MUTED, 400))

    p.append(text(25, 302, "③ 架构：LLaMA 骨架上的五个改动", 10.6, INK, 700))
    arch = [
        (25, "Untied embedding", "输入 / 输出不共享"),
        (165, "RoPE · FP32", "逆频率矩阵用 FP32"),
        (305, "QKV bias", "注意力 QKV 加 bias"),
        (445, "Pre-RMSNorm", "预归一化 + RMSNorm"),
        (585, "SwiGLU · 8/3", "FFN 取 8/3 × hidden"),
    ]
    for x, name, note in arch:
        p.append(rect(x, 312, 132, 40, ORANGE[1], ORANGE[2], 8))
        p.append(text(x + 8, 328, name, 8.8, ORANGE[3], 700))
        p.append(text(x + 8, 343, note, 7.6, BODY, 400))

    p.append(rect(25, 362, 700, 34, GRAY[1], GRAY[2], 8))
    p.append(text(40, 383, "④ 训练：序列 2,048 · batch 4M token · AdamW · cosine 衰减到峰值 10% · BF16 · FlashAttention", 9.0, BODY, 400))

    p.append(footer("1.8B / 7B / 14B 分别训练 2.2T / 2.4T / 3.0T token；三个尺寸共用 3e-4 学习率与 4M token batch", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "对齐：SFT → 奖励模型 → PPO", "4,000 步 SFT 打底，再用 PMP 奖励模型做 RLHF")]

    stages = [
        (22, "① SFT", "ChatML", ["人写多风格对话", "安全数据单独标注", "system / user 掩码", "4,000 步 · lr 2e-6"], BLUE),
        (196, "② PMP", "偏好预训练", ["大规模比较对", "约 6,600 个标签", "按多样性 + 复杂度采样", "同尺寸 Qwen 初始化"], TEAL),
        (370, "③ RM", "奖励模型", ["池化层取句末奖励", "lr 3e-6 · 1 epoch", "Qwen 数据 74.78%", "Anthropic 数据 73.98%"], PURPLE),
        (544, "④ PPO", "四个模型", ["policy / value / ref / reward", "先只训 value 50 步", "每题采 2 个回答", "KL 0.04 · top-p 0.9"], ORANGE),
    ]
    cw, ch, y = 160, 142, 92
    for x, name, big, notes, color in stages:
        p.append(rect(x, y, cw, ch, color[1], color[2], 12))
        p.append(rect(x, y, cw, 6, color[0], None, 3))
        p.append(text(x + 11, y + 26, name, 10.5, color[3], 700))
        p.append(text(x + 11, y + 48, big, 13, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 11, y + 74 + i * 16, note, 8.1, BODY, 400))

    for x in (182, 356, 530):
        p.append(line(x, y + ch / 2, x + 12, y + ch / 2, LINE, 2, marker="arrow"))

    p.append(text(25, 268, "两处容易被忽略的设计", 11.5, INK, 700))
    notes = [
        (25, "预训练梯度", "用预训练数据梯度抵消 alignment tax；系数过大伤对齐，过小无效", BLUE),
        (375, "奖励归一化", "按 running mean 归一化奖励；value loss clip 0.15 稳定训练", TEAL),
    ]
    for x, name, note, color in notes:
        p.append(rect(x, 278, 350, 60, color[1], color[2], 9))
        p.append(text(x + 12, 300, name, 11, color[3], 700))
        p.append(text(x + 12, 320, note, 8.4, BODY, 400))

    p.append(rect(25, 352, 700, 44, GRAY[1], GRAY[2], 9))
    p.append(text(40, 372, "评测：300 条中文指令 × 3 位标注员，按 helpfulness / informativeness / validity 排序", 9.0, BODY, 600))
    p.append(text(40, 388, "结论：RLHF 明显优于 SFT，整体仍落后 GPT-4；自动榜单只作参考", 9.0, MUTED, 400))

    p.append(footer("奖励模型在 Qwen 数据上升 8–12 分，但在 Anthropic Helpful-base 上从 76.52 降到 73.98：领域内拟合与跨域泛化有取舍", 422))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "Qwen-1 的能力地图", "基座越级、代码专才、数学专才、工具与 Agent 四条线")]

    cards = [
        (25, 92, "Qwen-14B 基座", "66.3", BLUE, ["MMLU 5-shot", "C-Eval 72.1", "GSM8K 61.3", "MATH 24.8 / HumanEval 32.3"]),
        (265, 92, "Qwen-14B-Chat", "43.9", TEAL, ["HumanEval 0-shot", "MMLU 66.5 / C-Eval 71.7", "GSM8K 59.3 / BBH 58.7", "RLHF 后人工胜率上升"]),
        (505, 92, "Code-Qwen-Chat-14B", "66.4", ORANGE, ["HumanEval pass@1", "MBPP 52.4", "HumanEvalPack 平均 51.9", "仍落后 GPT-4 的 78.3"]),
        (25, 228, "Math-Qwen-Chat-14B", "69.8", PURPLE, ["GSM8K", "MATH 24.2", "Math401 85.0", "Math23K 78.4"]),
        (265, 228, "工具调用（14B）", "98", ORANGE, ["ReAct 工具选择 98", "参数 Rouge-L 93", "误触发 2.4%", "GPT-4：95 / 90 / 15.0"]),
        (505, 228, "Agent / 解释器", "95.5", TEAL, ["HF Agent Chat 模式 95.5", "解释器可执行率 81.7", "解释器正确率 56.4", "GPT-4：98.5 / 86.8 / 63.8"]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 126, color[1], color[2], 12))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 14, y + 28, title, 10.2, color[3], 700))
        p.append(text(x + 14, y + 60, big, 21, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 14, y + 80 + i * 12, note, 7.9, BODY, 400))

    p.append(footer("同一格里的数字来自不同表、不同 shot 设置；基座与 Chat、自动分数与人工 Elo 不能直接混用", 410))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-lineage": fig01,
        "fig02-pretrain": fig02,
        "fig03-alignment": fig03,
        "fig04-capability": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
