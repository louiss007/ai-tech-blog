#!/usr/bin/env python3
"""Generate the four diagrams for the DeepSeekMoE paper-reading article.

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


def path(d, color=LINE, width=2, marker=None, dashed=False):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<path d="{d}" fill="none" stroke="{color}" '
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
    p = [header(w, h, "MoE 的两笔账与两种病", "参数与算力解耦；但省下来的参数未必被专业化地使用")]

    stats = [
        (20, "2.0B", "总参数 → 容量", BLUE),
        (255, "0.3B", "激活参数 → 每 token 算力", TEAL),
        (490, "6.7×", "参数 / 算力比", ORANGE),
    ]
    for x, big, note, color in stats:
        p.append(rect(x, 88, 220, 52, color[1], color[2], 9))
        p.append(text(x + 12, 112, big, 17, color[3], 700))
        p.append(text(x + 12, 130, note, 9.2, MUTED, 400))

    p.append(rect(20, 154, 345, 156, "#ffffff", BLUE[2], 10))
    p.append(text(34, 178, "病一：知识混合", 12, BLUE[3], 700))
    p.append(rect(34, 192, 116, 100, BLUE[1], BLUE[2], 9))
    p.append(text(92, 224, "专家 3", 11.5, BLUE[3], 700, "middle"))
    p.append(text(92, 246, "容量固定", 9.0, BODY, 400, "middle"))
    p.append(text(92, 264, "被迫装下", 9.0, BODY, 400, "middle"))
    p.append(text(92, 282, "三类知识", 9.0, BODY, 400, "middle"))

    chips = [
        (196, 198, "def f(x): return x"),
        (196, 234, "第 3 条：乙方应…"),
        (196, 270, "您好呀，请问…"),
    ]
    for x, y, sample in chips:
        p.append(rect(x, y, 150, 26, GRAY[1], GRAY[2], 6))
        p.append(text(x + 7, y + 17, sample, 8.6, BODY, 400))
        p.append(line(x - 6, y + 13, 154, y + 13, LINE, 1.4, marker="arrow"))

    p.append(rect(385, 154, 345, 156, "#ffffff", RED[2], 10))
    p.append(text(399, 178, "病二：知识冗余", 12, RED[3], 700))
    for i, (x, y) in enumerate(((399, 192), (554, 192), (399, 246), (554, 246))):
        p.append(rect(x, y, 140, 46, RED[1], RED[2], 8))
        p.append(text(x + 8, y + 18, f"专家 {i + 2}", 9.4, RED[3], 700))
        p.append(text(x + 8, y + 35, "都学了「英语语法」", 8.6, BODY, 400))
    p.append(text(399, 302, "同一份公共知识，被多个专家各存了一遍", 8.8, MUTED, 400))

    p.append(rect(20, 326, 710, 58, GRAY[1], GRAY[2], 9))
    p.append(text(34, 347, "结果：MoE 拿不到「同总参数稠密模型」这个理论上界", 10.4, INK, 700))
    p.append(text(34, 366, "参数变多了，有效容量没有变多；专家名义上存在，实际只是小号稠密 FFN", 9.2, BODY, 400))

    p.append(footer("DeepSeekMoE 的两个动作，分别针对「混合」和「冗余」", 420))
    return "".join(p)


def squares(x, y, n, size, gap, active, fill, stroke, active_fill, active_stroke):
    out = []
    for i in range(n):
        cx = x + i * (size + gap)
        is_active = i in active
        out.append(rect(
            cx, y, size, size,
            active_fill if is_active else fill,
            active_stroke if is_active else stroke,
            2,
        ))
    return "".join(out)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "两个动作，一本守恒账", "总专家参数 16×FFN、激活 2×FFN 不变，只改组织方式")]

    # (a) conventional top-2
    p.append(text(20, 100, "① 传统 top-2：16 个 1.0 专家，激活 2 个", 11.6, INK, 700))
    p.append(squares(60, 110, 16, 30, 6, {2, 9}, GRAY[1], GRAY[2], BLUE[1], BLUE[0]))
    p.append(text(652, 130, "2 FFN", 10.2, BLUE[3], 700))
    p.append(text(652, 146, "算力", 8.8, MUTED, 400))

    # (b) fine-grained
    p.append(text(20, 176, "② 细粒度：64 个 0.25 专家，激活 8 个", 11.6, INK, 700))
    p.append(squares(60, 186, 64, 6, 2, {1, 8, 17, 23, 34, 41, 52, 60},
                     GRAY[1], GRAY[2], BLUE[1], BLUE[0]))
    p.append(text(600, 196, "2 FFN", 10.2, BLUE[3], 700))
    p.append(text(600, 212, "8 × 0.25", 8.8, MUTED, 400))

    # (c) shared expert
    p.append(text(20, 252, "③ + 共享：1 个常亮 + 63 个路由，激活 7 个", 11.6, INK, 700))
    p.append(squares(60, 262, 64, 6, 2, {0}, GRAY[1], GRAY[2], ORANGE[1], ORANGE[0]))
    p.append(squares(60, 262, 64, 6, 2, {1, 8, 17, 23, 34, 41, 52},
                     "none", "none", BLUE[1], BLUE[0]))
    p.append(text(600, 272, "2 FFN", 10.2, BLUE[3], 700))
    p.append(text(600, 288, "1 + 7 × 0.25", 8.8, MUTED, 400))

    p.append(text(60, 304, "橙色 = 共享专家，永远在线；蓝色 = 被路由选中的专家", 8.8, MUTED, 400))

    cards = [
        (20, "总专家参数", "16 × FFN", "跟传统 MoE 完全一样", BLUE),
        (255, "激活专家参数", "2 × FFN", "每 token 算力完全一样", TEAL),
        (490, "组合数", "120 → 44 亿", "C(16,2) → C(64,8)", ORANGE),
    ]
    for x, title, big, note, color in cards:
        p.append(rect(x, 318, 220, 64, color[1], color[2], 9))
        p.append(text(x + 12, 338, title, 9.0, MUTED, 500))
        p.append(text(x + 12, 361, big, 14.5, color[3], 700))
        p.append(text(x + 12, 377, note, 8.4, BODY, 400))

    p.append(footer("先切细，再隔离公共知识；每一步都不加预算，只换分配方式", 418))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "2B 的实验账本：损失 vs 算力", "Pile 损失越低越好；右列是每 2K token 的 FLOPs")]

    rows = [
        ("Dense 0.2B", 2.060, "2.9T", GRAY),
        ("Hash Layer", 1.932, "2.9T", GRAY),
        ("Switch", 1.881, "2.9T", GRAY),
        ("GShard", 1.867, "4.3T", TEAL),
        ("GShard×1.5", 1.808, "5.8T", TEAL),
        ("DeepSeekMoE", 1.808, "4.3T", ORANGE),
        ("Dense×16（上界）", 1.806, "24.6T", PURPLE),
    ]
    x0, x1 = 150, 560
    lo, hi = 1.75, 2.09
    for i, (name, value, flops, color) in enumerate(rows):
        y = 102 + i * 38
        p.append(text(142, y + 16, name, 9.6, INK if name == "DeepSeekMoE" else BODY,
                      700 if name == "DeepSeekMoE" else 400, "end"))
        bw = max(4, (value - lo) / (hi - lo) * (x1 - x0))
        p.append(rect(x0, y + 2, bw, 22, color[1], color[2], 4))
        p.append(text(x0 + bw + 8, y + 18, f"{value:.3f}", 10.0, color[3], 700))
        p.append(text(700, y + 18, flops, 9.4, MUTED, 400, "end"))

    p.append(text(700, 98, "FLOPs", 8.8, MUTED, 600, "end"))
    p.append(line(x0, 96, x0, 372, LINE, 1.2))

    p.append(rect(20, 370, 710, 38, ORANGE[1], ORANGE[2], 8))
    p.append(text(34, 387, "同 4.3T 算力：DeepSeekMoE 追平 5.8T 的 GShard×1.5 和 24.6T 的 Dense×16", 9.4, ORANGE[3], 700))
    p.append(text(34, 402, "上界用 16 个共享专家构造，激活参数 1.89B；DeepSeekMoE 只激活 0.24B", 8.6, BODY, 400))

    p.append(footer("2B / 100B token 的验证实验：绝对分数低，只看排序和差距", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "三次放大：同一套配置，三个规模", "总专家参数 ≈ 16–16.5×FFN、激活 ≈ 2×FFN 是不变量")]

    cards = [
        (
            20, "2B 验证", "9 层 · d 1280", BLUE,
            ["1 共享 + 63 路由", "粒度 0.25 · 激活 7", "2.0B / 0.3B", "100B token", "打平 GShard×1.5"],
        ),
        (
            265, "16B 主模型", "28 层 · d 2048", TEAL,
            ["2 共享 + 64 路由", "粒度 0.25 · 激活 6", "16.4B / 2.8B", "2T token", "40.5% 算力追平 7B"],
        ),
        (
            510, "145B 初探", "62 层 · d 4096", ORANGE,
            ["4 共享 + 128 路由", "粒度 0.125 · 激活 12", "144.6B / 22.2B", "245B token", "28.5% 算力追平 67B"],
        ),
    ]
    for x, title, sub, color, notes in cards:
        p.append(rect(x, 92, 220, 216, color[1], color[2], 11))
        p.append(rect(x, 92, 220, 6, color[0], None, 3))
        p.append(text(x + 13, 118, title, 12.5, color[3], 700))
        p.append(text(x + 13, 136, sub, 9.0, MUTED, 400))
        for i, note in enumerate(notes):
            p.append(text(x + 13, 164 + i * 27, note, 9.4, BODY if i < 4 else color[3],
                          400 if i < 4 else 700))

    p.append(rect(20, 326, 710, 66, GRAY[1], GRAY[2], 9))
    p.append(text(34, 347, "不变量：总专家参数 ≈ 16.5 个标准 FFN，激活专家参数 ≈ 2 个标准 FFN", 10.0, INK, 700))
    p.append(text(34, 366, "变的是粒度（0.25 → 0.125）和专家数（64 → 132）；半激活 142B 把激活压到 12.2B", 9.0, BODY, 400))
    p.append(text(34, 383, "于是 145B 用 28.5%、142B 用 18.2% 的算力，追平 DeepSeek 67B", 9.0, BODY, 600))

    p.append(footer("2B 用 100B token 排架构；16B 用 2T token 验证可迁移；145B 只训 245B token，尚未收敛", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-problem": fig01,
        "fig02-architecture": fig02,
        "fig03-ledger": fig03,
        "fig04-scale": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
