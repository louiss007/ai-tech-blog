#!/usr/bin/env python3
"""Generate the four diagrams for the Qwen2 paper-reading article.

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


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "Qwen2 的模型家族", "4 个稠密 + 1 个 MoE，覆盖 0.5B–72B；57B-A14B 从 7B upcycle")]

    p.append(text(20, 96, "基座：4 个稠密尺寸 + 1 个 MoE", 10.8, INK, 700))
    cards = [
        (20, "Qwen2-0.5B", "24 层 · 12T token", "端侧 / 手机耳机", GRAY),
        (165, "Qwen2-1.5B", "28 层 · 7T token", "轻量服务", BLUE),
        (310, "Qwen2-7B", "28 层 · 7T token", "16GB 单卡 BF16", TEAL),
        (455, "Qwen2-57B-A14B", "64 路由 / 8 激活", "14B 激活 · +4.5T", ORANGE),
        (600, "Qwen2-72B", "80 层 · 7T token", "旗舰 / 8 KV heads", PURPLE),
    ]
    for x, name, a, b, color in cards:
        p.append(rect(x, 106, 130, 82, color[1], color[2], 9))
        p.append(rect(x, 106, 130, 5, color[0], None, 3))
        p.append(text(x + 8, 128, name, 9.0, color[3], 700))
        p.append(text(x + 8, 150, a, 7.8, BODY, 400))
        p.append(text(x + 8, 168, b, 7.8, MUTED, 400))

    p.append(text(20, 214, "Instruct：每个尺寸都有对齐版本", 10.8, INK, 700))
    for i, (x, name) in enumerate(
        [
            (20, "0.5B-Instruct"),
            (165, "1.5B-Instruct"),
            (310, "7B-Instruct"),
            (455, "57B-A14B-Instruct"),
            (600, "72B-Instruct"),
        ]
    ):
        color = cards[i][4]
        p.append(rect(x, 224, 130, 46, "#ffffff", color[2], 8))
        p.append(text(x + 8, 244, name, 8.6, color[3], 700))
        p.append(text(x + 8, 261, "SFT → 离线 / 在线 DPO", 7.4, MUTED, 400))

    p.append(rect(20, 288, 710, 76, GRAY[1], GRAY[2], 10))
    p.append(text(36, 310, "三组关键数字", 9.8, INK, 700))
    p.append(text(36, 330, "词表 151,646（151,643 常规 + 3 控制）", 8.6, BODY, 400))
    p.append(text(36, 348, "上下文：4,096 → 32,768 训练；YARN + DCA 外推到 131,072", 8.6, BODY, 400))
    p.append(text(430, 310, "语言：约 30 种", 8.8, BODY, 600))
    p.append(text(430, 330, "英文 / 中文之外再加 27 种", 8.2, MUTED, 400))
    p.append(text(430, 348, "72B 千问许可；其余 Apache 2.0", 8.2, MUTED, 400))

    p.append(footer("Qwen2-57B-A14B 是从 Qwen2-7B upcycle，不是从零训练；Table 1 的 4.5T 是增量", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "预训练：质量优先的 7T 与 32K 上下文", "3T → 7T；12T 是负结果；4K → 32K 训练 → 128K 外推")]

    p.append(text(20, 96, "① 数据：三处改造", 10.8, INK, 700))
    data = [
        (20, "质量增强", ["规则 + 模型打分", "用 Qwen 过滤低质", "也用 Qwen 合成数据"], BLUE),
        (255, "数据扩张", ["更多代码 / 数学", "约 30 种语言", "英文 + 中文之外 27 种"], TEAL),
        (490, "分布改进", ["小模型做混合实验", "调来源与领域比例", "目标：接近 human-like"], ORANGE),
    ]
    for x, name, notes, color in data:
        p.append(rect(x, 106, 220, 74, color[1], color[2], 9))
        p.append(text(x + 10, 128, name, 10.2, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 10, 148 + i * 13, note, 7.8, BODY, 400))

    p.append(text(20, 210, "② 规模：3T → 7T，12T 没有明显收益", 10.8, INK, 700))
    p.append(rect(20, 220, 130, 52, BLUE[1], BLUE[2], 8))
    p.append(text(36, 241, "Qwen1.5", 8.6, BLUE[3], 700))
    p.append(text(36, 258, "3T token", 10.5, BODY, 600))
    p.append(line(152, 246, 200, 246, LINE, 2, marker="arrow"))
    p.append(rect(202, 220, 150, 52, TEAL[1], TEAL[2], 8))
    p.append(text(218, 241, "Qwen2 大模型", 8.6, TEAL[3], 700))
    p.append(text(218, 258, "7T token", 10.5, BODY, 600))
    p.append(rect(392, 220, 338, 52, RED[1], RED[2], 8, dashed=True))
    p.append(text(408, 241, "12T：放宽质量阈值", 8.8, RED[3], 700))
    p.append(text(408, 258, "大模型无明显提升；0.5B 用了 12T", 8.2, BODY, 400))

    p.append(text(20, 304, "③ 长上下文：训练到 32K，外推到 128K", 10.8, INK, 700))
    stages = [
        (20, "4,096", "常规预训练", BLUE),
        (190, "32,768", "末期长文训练", TEAL),
        (360, "131,072", "YARN + DCA 外推", ORANGE),
    ]
    for x, big, note, color in stages:
        p.append(rect(x, 314, 150, 48, color[1], color[2], 8))
        p.append(text(x + 12, 335, big, 13, color[3], 700))
        p.append(text(x + 12, 352, note, 7.8, MUTED, 400))
    p.append(line(172, 338, 186, 338, LINE, 2, marker="arrow"))
    p.append(line(342, 338, 356, 338, LINE, 2, marker="arrow"))
    p.append(text(530, 328, "RoPE base", 8.2, MUTED, 400))
    p.append(text(530, 344, "10,000 → 1,000,000", 9.2, BODY, 600))
    p.append(text(530, 360, "32K 以内行为不变", 7.8, MUTED, 400))

    p.append(footer("MoE 在 7B 已训 7T 的基础上再训 4.5T；0.5B 反而吃满 12T", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "后训练：人标 + 合成 → SFT → DPO", "超过 50 万条 SFT，离线 DPO + 在线 DPO；这次没有 PPO")]

    p.append(text(20, 96, "① 两条数据腿", 10.8, INK, 700))
    p.append(rect(20, 106, 345, 112, BLUE[1], BLUE[2], 10))
    p.append(text(34, 128, "协作式人工标注", 10.4, BLUE[3], 700))
    for i, note in enumerate(
        ["InsTag 抽本体 + 人工修正", "按多样性 / 复杂度选指令", "self-evolution 加约束", "多模型回答，人工排序"]
    ):
        p.append(text(34, 148 + i * 16, "· " + note, 8.2, BODY, 400))

    p.append(rect(385, 106, 345, 112, TEAL[1], TEAL[2], 10))
    p.append(text(399, 128, "自动化数据合成", 10.4, TEAL[3], 700))
    for i, note in enumerate(
        ["拒绝采样：数学推理路径", "执行反馈：代码编译 / 测试", "数据再利用：文学 / 角色", "宪法反馈：安全 / 价值观"]
    ):
        p.append(text(399, 148 + i * 16, "· " + note, 8.2, BODY, 400))

    p.append(rect(20, 234, 710, 44, ORANGE[1], ORANGE[2], 9))
    p.append(text(36, 254, "② SFT：>500K 条 · 2 epochs · 32K 序列 · lr 7e-6 → 7e-7 · weight decay 0.1", 8.6, ORANGE[3], 700))
    p.append(text(36, 270, "SFT 阶段就在 32K 上训练，不是等推理时再外推", 7.8, BODY, 400))

    p.append(text(20, 302, "③ 对齐：离线 DPO → 在线 DPO → Online Merging Optimizer", 10.8, INK, 700))
    stages = [
        (20, "离线 DPO", "预先构建的偏好对", "提高 y+ / 降低 y-", BLUE),
        (255, "在线 DPO", "当前 policy 采样", "RM 选最好 / 最差", TEAL),
        (490, "Online Merging", "缓解 alignment tax", "保留基座 / SFT 能力", PURPLE),
    ]
    for x, name, a, b, color in stages:
        p.append(rect(x, 312, 220, 54, color[1], color[2], 9))
        p.append(text(x + 10, 332, name, 9.6, color[3], 700))
        p.append(text(x + 10, 348, a, 7.8, BODY, 400))
        p.append(text(x + 10, 361, b, 7.8, MUTED, 400))
    for x in (242, 477):
        p.append(line(x, 339, x + 11, 339, LINE, 2, marker="arrow"))

    p.append(footer("Qwen1：SFT → PMP → RM → PPO（4 个模型）；Qwen2：SFT → DPO（链路更短）", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "Qwen2 的能力地图", "四个尺寸、基座与 Instruct、开放与自建评测：数字不能跨表混用")]

    cards = [
        (20, 92, "72B 基座", "84.2", BLUE, ["MMLU", "HumanEval 64.6", "GSM8K 89.5", "MATH 51.1"]),
        (265, 92, "57B-A14B 基座", "76.5", ORANGE, ["14B 激活 · MMLU", "HumanEval 53.0", "GSM8K 80.7", "MATH 43.0"]),
        (510, 92, "7B 基座", "70.3", TEAL, ["MMLU", "HumanEval 51.2", "GSM8K 79.9", "MATH 44.2"]),
        (20, 228, "1.5B 基座", "56.5", GRAY, ["MMLU", "HumanEval 31.1", "GSM8K 58.5", "C-Eval 70.6"]),
        (265, 228, "72B-Instruct", "9.12", PURPLE, ["MT-Bench", "Arena-Hard 48.1", "LiveCodeBench 35.7", "IFEval 77.6"]),
        (510, 228, "自建中文评测", "69.58", RED, ["GPT-4o 68.87", "英文 72.94", "Llama-3-70B 74.06", "英文仍落后"]),
    ]
    for x, y, title, big, color, lines in cards:
        p.append(rect(x, y, 220, 118, color[1], color[2], 11))
        p.append(rect(x, y, 220, 6, color[0], None, 3))
        p.append(text(x + 12, y + 26, title, 9.6, color[3], 700))
        p.append(text(x + 12, y + 56, big, 19, color[3], 700))
        for i, note in enumerate(lines):
            p.append(text(x + 12, y + 76 + i * 11, note, 7.6, BODY, 400))

    p.append(rect(20, 360, 710, 30, GRAY[1], GRAY[2], 8))
    p.append(text(36, 379, "读法：72B 基座不是全胜（HellaSwag / Winogrande / TruthfulQA 有落后项）；7B-Instruct 的 IFEval 54.7 是明显短板", 7.9, BODY, 400))

    p.append(footer("基座 / Instruct / 自建评测来自不同表、不同 shot 设置；中文 69.58 主要靠知识 / 考试 / 推理拉起", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-family": fig01,
        "fig02-pretrain": fig02,
        "fig03-posttrain": fig03,
        "fig04-capability": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
