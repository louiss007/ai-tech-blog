#!/usr/bin/env python3
"""Generate the four diagrams for the Qwen2.5 paper-reading article.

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


def circle(cx, cy, r, fill, stroke=None):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    return f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}"{stroke_attr}/>'


def polyline(points, color, width=2, dashed=False):
    dash = ' stroke-dasharray="6 4"' if dashed else ""
    pts = " ".join(f"{x},{y}" for x, y in points)
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash} stroke-linejoin="round"/>'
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
    p = [header(w, h, "Qwen2.5 的模型家族：7 个稠密 + 2 个 MoE API",
                "开放权重覆盖 0.5B–72B；Turbo / Plus 只走 API；上下文 32K / 128K / 1M")]

    p.append(text(21, 98, "稠密开放权重（Base + Instruct）", 10.8, INK, 700))
    cards = [
        ("Qwen2.5-0.5B", "24 层", "14 / 2", "32K / 8K", "Apache 2.0", GRAY),
        ("Qwen2.5-1.5B", "28 层", "12 / 2", "32K / 8K", "Apache 2.0", BLUE),
        ("Qwen2.5-3B", "36 层", "16 / 2", "32K / 8K", "Qwen Research", TEAL),
        ("Qwen2.5-7B", "28 层", "28 / 4", "128K / 8K", "Apache 2.0", ORANGE),
        ("Qwen2.5-14B", "48 层", "40 / 8", "128K / 8K", "Apache 2.0", PURPLE),
        ("Qwen2.5-32B", "64 层", "40 / 8", "128K / 8K", "Apache 2.0", RED),
        ("Qwen2.5-72B", "80 层", "64 / 8", "128K / 8K", "Qwen", BLUE),
    ]
    for i, (name, layers, heads, ctx, lic, color) in enumerate(cards):
        x = 21 + i * 102
        p.append(rect(x, 106, 96, 126, color[1], color[2], 9))
        p.append(rect(x, 106, 96, 5, color[0], None, 3))
        p.append(text(x + 7, 128, name, 6.9, color[3], 700))
        p.append(text(x + 7, 150, layers, 8.2, BODY, 600))
        p.append(text(x + 7, 167, heads + " heads", 7.1, MUTED, 400))
        p.append(text(x + 7, 192, ctx, 8.4, BODY, 700))
        p.append(text(x + 7, 209, "context / gen", 6.6, MUTED, 400))
        p.append(text(x + 7, 224, lic, 6.6, color[3], 600))

    p.append(text(21, 256, "MoE 只通过阿里云 API 提供", 10.8, INK, 700))
    api = [
        (21, "Qwen2.5-Turbo（MoE）", "1M 上下文 · 渐进 32K → 256K", "对标 GPT-4o-mini", ORANGE),
        (384, "Qwen2.5-Plus（MoE）", "MMLU-Pro 64.0 · 9/13 项超 72B", "对标 GPT-4o", PURPLE),
    ]
    for x, name, a, b, color in api:
        p.append(rect(x, 266, 345, 66, color[1], color[2], 9))
        p.append(text(x + 12, 288, name, 9.8, color[3], 700))
        p.append(text(x + 12, 306, a, 8.2, BODY, 400))
        p.append(text(x + 12, 322, b, 8.2, MUTED, 400))

    p.append(rect(21, 348, 708, 46, GRAY[1], GRAY[2], 9))
    p.append(text(35, 368, "18T 预训练 token · 151,643 常规 token + 22 控制 token · 8K 生成", 8.6, BODY, 600))
    p.append(text(35, 385, "开放模型 128K；Turbo 1M；Qwen2 的 57B-A14B 不再开放，MoE 转为闭源服务", 8.2, MUTED, 400))

    p.append(footer("Table 1 口径：Heads 为 Q / KV；0.5B–3B 绑定词嵌入，7B 以上不绑定", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "预训练：7T → 18T，数据质量与长上下文两条线",
                "四条数据改造；4K → 32K 训练；YARN + DCA 做 4 倍外推；Turbo 单独走到 256K")]

    p.append(text(20, 98, "四条数据改造", 10.8, INK, 700))
    boxes = [
        (20, 106, "① 更好的过滤", ["Qwen2-Instruct 多维打分", "保留高质 / 剔除低质"], BLUE),
        (255, 106, "② 数学与代码", ["Qwen2.5-Math / Coder", "领域数据进预训练"], TEAL),
        (20, 194, "③ 合成数据", ["Qwen2-72B / Math-72B", "通用 RM + 数学 RM 过滤"], ORANGE),
        (255, 194, "④ 数据配比", ["降采样电商 / 社交 / 娱乐", "升采样科技 / 科学 / 学术"], PURPLE),
    ]
    for x, y, name, notes, color in boxes:
        p.append(rect(x, y, 220, 78, color[1], color[2], 9))
        p.append(text(x + 10, y + 21, name, 9.8, color[3], 700))
        for i, note in enumerate(notes):
            p.append(text(x + 10, y + 42 + i * 15, note, 7.8, BODY, 400))

    p.append(rect(495, 106, 235, 78, GRAY[1], GRAY[2], 9))
    p.append(text(507, 128, "7T → 18T", 17, INK, 700))
    p.append(text(507, 149, "Qwen2 7T · Qwen1.5 3T", 8.2, MUTED, 400))
    p.append(text(507, 166, "18T ≈ 2.6 倍 Qwen2", 8.2, BODY, 600))

    p.append(rect(495, 194, 235, 78, RED[1], RED[2], 9, dashed=True))
    p.append(text(507, 216, "报告没给的", 9.8, RED[3], 700))
    p.append(text(507, 236, "各领域 token 配比", 7.8, BODY, 400))
    p.append(text(507, 252, "去重规则 / 唯一 token 数", 7.8, BODY, 400))
    p.append(text(507, 268, "18T 是否含重复 epoch", 7.8, BODY, 400))

    p.append(text(20, 306, "长上下文：两段式预训练 + 4 倍外推", 10.8, INK, 700))
    stages = [
        (20, "4,096", "常规预训练", BLUE),
        (140, "32,768", "末期长文训练", TEAL),
        (270, "131,072", "YARN + DCA 外推", ORANGE),
    ]
    for x, big, note, color in stages:
        p.append(rect(x, 316, 105, 48, color[1], color[2], 8))
        p.append(text(x + 10, 338, big, 13, color[3], 700))
        p.append(text(x + 10, 355, note, 7.2, MUTED, 400))
    p.append(line(127, 340, 137, 340, LINE, 2, marker="arrow"))
    p.append(line(247, 340, 267, 340, LINE, 2, marker="arrow"))

    p.append(rect(400, 316, 329, 48, PURPLE[1], PURPLE[2], 8))
    p.append(text(412, 336, "Turbo：32K → 64K → 128K → 256K → 1M", 8.8, PURPLE[3], 700))
    p.append(text(412, 353, "RoPE base 10M；每阶段 40% 最长序列 + 60% 短序列", 7.4, BODY, 400))

    p.append(footer("ABF 把 RoPE base 从 10,000 提到 1,000,000；32K 以内 YARN + DCA 不改变模型行为", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "后训练：1M SFT → 15 万对 DPO → GRPO 在线 RL",
                "SFT 补九个方向；离线 RL 管客观题；在线 RL 管偏好与细微质量")]

    cols = [
        (20, "① SFT", ">1M", [
            "长文 8K / 数学 CoT",
            "代码 ~40 语言 / 沙箱",
            "指令遵循 / 结构化数据",
            "逻辑推理 70K / 跨语言",
            "系统提示 / 响应过滤",
        ], "2 epochs · 32K · lr 7e-6→7e-7", BLUE),
        (255, "② 离线 RL", "150K 对", [
            "数学 / 代码 / IF / 逻辑",
            "SFT 重采样：过 = 正例",
            "不过 = 负例",
            "DPO + Online Merging",
            "1 epoch · lr 7e-7",
        ], "客观题有标准答案；RM 难评", TEAL),
        (490, "③ 在线 RL", "GRPO", [
            "每 query 采 8 条",
            "按 RM 分数方差排序",
            "6 维：真实 / 有用 / 简洁",
            "相关 / 无害 / 去偏",
            "batch 2048",
        ], "同一 query 集训练 RM 和 RL", PURPLE),
    ]
    for x, title, big, bullets, param, color in cols:
        p.append(rect(x, 100, 220, 250, color[1], color[2], 10))
        p.append(rect(x, 100, 220, 6, color[0], None, 3))
        p.append(text(x + 12, 128, title, 10.8, color[3], 700))
        p.append(text(x + 12, 164, big, 21, color[3], 700))
        for i, note in enumerate(bullets):
            p.append(text(x + 12, 190 + i * 17, "· " + note, 7.8, BODY, 400))
        p.append(text(x + 12, 292, param, 6.9, MUTED, 400))

    p.append(line(242, 225, 252, 225, LINE, 2, marker="arrow"))
    p.append(line(477, 225, 487, 225, LINE, 2, marker="arrow"))

    p.append(rect(20, 364, 710, 36, GRAY[1], GRAY[2], 8))
    p.append(text(34, 386, "奖励模型四套基准：RewardBench / RMB / PPE / 中文偏好；RM 基准高分 ≠ RL 后模型更强", 8.2, BODY, 600))

    p.append(footer("Qwen2 是 SFT → 离线 DPO → 在线 DPO；Qwen2.5 把在线阶段换成 GRPO", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "能力地图：72B 与 405B 互有胜负，长上下文靠 DCA + YARN",
                "左：72B-Instruct vs Llama-3.1-405B-Instruct；右：RULER 上 72B 的 4K–128K 表现")]

    # left panel
    p.append(rect(20, 92, 350, 268, "#ffffff", GRAY[2], 10))
    p.append(text(34, 116, "六项关键基准（Instruct）", 9.6, INK, 700))
    p.append(text(34, 134, "蓝色：Qwen2.5-72B · 紫色：Llama-3.1-405B", 7.2, MUTED, 400))

    rows = [
        ("MMLU-Pro", 71.1, 73.3),
        ("MATH", 83.1, 73.8),
        ("GSM8K", 95.8, 96.8),
        ("HumanEval", 86.6, 89.0),
        ("LiveCodeBench", 55.5, 41.6),
        ("Arena-Hard", 81.2, 69.3),
    ]
    base_y = 158
    for i, (name, a, b) in enumerate(rows):
        y = base_y + i * 33
        p.append(text(32, y + 12, name, 7.6, BODY, 600))
        x0 = 128
        maxw = 205
        wa = a / 100 * maxw
        wb = b / 100 * maxw
        p.append(rect(x0, y, wa, 9, BLUE[0], None, 3))
        p.append(rect(x0, y + 11, wb, 9, PURPLE[0], None, 3))
        p.append(text(x0 + wa + 4, y + 8, f"{a}", 6.8, BLUE[3], 700))
        p.append(text(x0 + wb + 4, y + 19, f"{b}", 6.8, PURPLE[3], 700))

    # right panel
    p.append(rect(390, 92, 340, 268, "#ffffff", GRAY[2], 10))
    p.append(text(404, 116, "RULER：Qwen2.5-72B", 9.6, INK, 700))
    p.append(text(404, 134, "蓝色实线：DCA + YARN · 红色虚线：去掉外推", 7.2, MUTED, 400))

    ox, oy = 432, 300
    pw, ph = 270, 155
    # grid + y labels
    for val in (0, 25, 50, 75, 100):
        y = oy - val / 100 * ph
        p.append(line(ox, y, ox + pw, y, GRAY[2], 1))
        p.append(text(ox - 8, y + 3, str(val), 6.8, MUTED, 400, "end"))

    labels = ["4K", "8K", "16K", "32K", "64K", "128K"]
    xs = [ox + i * (pw / 5) for i in range(6)]
    for x, lab in zip(xs, labels):
        p.append(text(x, oy + 16, lab, 6.8, MUTED, 400, "middle"))

    with_ext = [97.7, 97.2, 97.7, 96.5, 93.0, 88.4]
    without = [97.7, 97.2, 97.7, 96.5, 88.5, 67.0]
    pts_a = [(x, oy - v / 100 * ph) for x, v in zip(xs, with_ext)]
    pts_b = [(x, oy - v / 100 * ph) for x, v in zip(xs, without)]
    p.append(polyline(pts_b, RED[0], 2, dashed=True))
    p.append(polyline(pts_a, BLUE[0], 2.4))
    for (x, y), v in zip(pts_a, with_ext):
        p.append(circle(x, y, 2.6, BLUE[0]))
    for (x, y), v in zip(pts_b, without):
        p.append(circle(x, y, 2.6, RED[0]))
    p.append(text(pts_a[-1][0] - 2, pts_a[-1][1] - 7, "88.4", 7.2, BLUE[3], 700, "end"))
    p.append(text(pts_b[-1][0] - 2, pts_b[-1][1] + 13, "67.0", 7.2, RED[3], 700, "end"))

    p.append(text(404, 338, "64K：93.0 vs 88.5 · 128K：88.4 vs 67.0", 7.2, BODY, 500))
    p.append(text(404, 353, "LV-Eval 128K 50.9 vs 27.0；256K 45.2 vs 2.4", 7.2, MUTED, 400))

    p.append(footer("RULER / LV-Eval 是合成检索与关键词召回；1M passkey 100% 不等于 1M 推理", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-family": fig01,
        "fig02-pretrain": fig02,
        "fig03-posttrain": fig03,
        "fig04-benchmark": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
