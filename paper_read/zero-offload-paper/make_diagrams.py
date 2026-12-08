#!/usr/bin/env python3
"""Generate the five diagrams for the ZeRO-Offload paper-reading article.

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


def dashed_rect(x, y, w, h, stroke=LINE, rx=8):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="none" stroke="{stroke}" stroke-width="1.5" '
        f'stroke-dasharray="5 4"/>'
    )


def line(x1, y1, x2, y2, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{mark}/>'
    )


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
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
        ("arrow-green", GREEN[0]),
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


def footer(note, y):
    return f"""    {text(375, y, note, 11, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(
        w, h,
        "16 字节/参数：32GB 显卡的墙",
        "混合精度 + Adam：p16 2 + g16 2 + p32 4 + m32 4 + v32 4 = 16 字节/参数",
    )]

    x0, total_w = 30, 690
    segments = [
        ("p16 2M", 2, BLUE),
        ("g16 2M", 2, TEAL),
        ("p32 4M", 4, ORANGE),
        ("m32 4M", 4, PURPLE),
        ("v32 4M", 4, RED),
    ]
    x = x0
    for label, weight, color in segments:
        seg_w = total_w * weight / 16
        p.append(rect(x, 96, seg_w, 34, color[0], None, 3))
        p.append(text(x + seg_w / 2, 117, label, 9, "#ffffff", 700, "middle"))
        x += seg_w
    p.append(text(x0, 88, "一份 16M 的模型状态", 10, INK, 700))
    p.append(text(x0, 148, "M = 参数量；1.4B 的模型状态约 22.4GB，10B 约 160GB，13B 约 208GB。", 9.5, MUTED, 500))

    p.append(text(x0, 180, "模型状态 vs 32GB 显存墙", 10.5, INK, 700))
    scale_max, bar_max = 220.0, 300.0

    def bar_x(gb):
        return 150 + bar_max * gb / scale_max

    wall_x = bar_x(32)
    p.append(line(wall_x, 190, wall_x, 282, RED[0], 1.5, dashed=True))
    p.append(text(wall_x + 4, 201, "32GB 墙", 8.5, RED[3], 700))

    rows = [
        ("1.4B", 22.4, GREEN, "余 9.6GB"),
        ("10B", 160.0, RED, "超 5.0x"),
        ("13B", 208.0, RED, "超 6.5x"),
    ]
    for i, (name, gb, color, note) in enumerate(rows):
        y = 194 + i * 30
        p.append(text(x0, y + 13, name, 9.5, BODY, 600))
        p.append(rect(150, y, bar_x(gb) - 150, 18, color[0], None, 3))
        p.append(text(470, y + 13, f"{gb:g}GB，{note}", 9, color[3], 700))

    p.append(text(x0, 306, "offload 后的切分", 10.5, INK, 700))
    p.append(rect(150, 316, 300 * 2 / 16, 30, BLUE[0], None, 3))
    p.append(text(168.75, 336, "GPU 2M", 7.2, "#ffffff", 700, "middle"))
    p.append(rect(150 + 300 * 2 / 16, 316, 300 * 14 / 16, 30, ORANGE[0], None, 3))
    p.append(text(230, 336, "CPU 14M：g16 2 + p32/m32/v32 12", 9, "#ffffff", 700))
    p.append(text(470, 330, "GPU 模型状态 16M → 2M", 9.5, BLUE[3], 700))
    p.append(text(470, 348, "8x，CPU 多出 14M", 9.5, ORANGE[3], 700))

    p.append(footer("1.4B 是论文评测中 PyTorch DDP 的单卡上限；引言另写 1.2B，正文会说明这处不一致。", 420))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "把训练画成数据流图：最小割是 4M",
        "FWD/BWD 留在 GPU；g16 与 Update Super 搬到 CPU；GPU 只留 p16",
    )]

    p.append(dashed_rect(30, 96, 330, 198, LINE, 10))
    p.append(dashed_rect(390, 96, 330, 198, LINE, 10))
    p.append(text(195, 114, "GPU", 10, BLUE[3], 700, "middle"))
    p.append(text(555, 114, "CPU", 10, ORANGE[3], 700, "middle"))
    p.append(line(375, 90, 375, 300, RED[0], 1.5, dashed=True))
    p.append(text(375, 88, "分区边界：切 2 条边 = 4M", 8.5, RED[3], 700, "middle"))

    # nodes
    p.append(rect(50, 128, 130, 62, BLUE[1], BLUE[2], 8))
    p.append(text(115, 152, "FWD + BWD", 13, BLUE[3], 700, "middle"))
    p.append(text(115, 172, "O(MB)，必须留 GPU", 8.5, BODY, 500, "middle"))

    p.append(rect(230, 128, 100, 62, BLUE[1], BLUE[2], 8))
    p.append(text(280, 154, "p16", 16, BLUE[3], 700, "middle"))
    p.append(text(280, 174, "2M", 10, BLUE[3], 700, "middle"))

    p.append(rect(440, 128, 100, 62, ORANGE[1], ORANGE[2], 8))
    p.append(text(490, 154, "g16", 16, ORANGE[3], 700, "middle"))
    p.append(text(490, 174, "2M", 10, ORANGE[3], 700, "middle"))

    p.append(rect(570, 120, 130, 82, ORANGE[1], ORANGE[2], 8))
    p.append(text(635, 144, "Update Super", 12, ORANGE[3], 700, "middle"))
    p.append(text(635, 163, "p32 / m32 / v32", 8.5, BODY, 600, "middle"))
    p.append(text(635, 179, "float2half", 8.5, BODY, 600, "middle"))
    p.append(text(635, 195, "12M", 9.5, ORANGE[3], 700, "middle"))

    # edges
    p.append(line(180, 159, 230, 159, BLUE[0], 2, marker="arrow-blue"))
    p.append(text(205, 151, "4M", 9, BLUE[3], 700, "middle"))
    p.append(line(540, 159, 570, 159, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(555, 151, "2M", 9, ORANGE[3], 700, "middle"))

    p.append(polyline("115,190 115,248 490,248 490,190", ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(300, 241, "g16 下传 2M", 9, ORANGE[3], 700, "middle"))

    p.append(polyline("635,202 635,276 280,276 280,190", BLUE[0], 2, marker="arrow-blue"))
    p.append(text(455, 269, "p16 回传 2M", 9, BLUE[3], 700, "middle"))

    # table
    p.append(text(30, 322, "g16 / Update 放置", 9, MUTED, 700))
    p.append(text(330, 322, "GPU 模型状态", 9, MUTED, 700))
    p.append(text(500, 322, "节省", 9, MUTED, 700))
    rows = [
        ("GPU / GPU（无 offload）", "16M", "1x", None),
        ("CPU / GPU", "14M", "1.14x", None),
        ("GPU / CPU", "4M", "4x", None),
        ("CPU / CPU", "2M", "8x", GREEN),
    ]
    for i, (place, mem, save, hi) in enumerate(rows):
        y = 330 + i * 20
        if hi:
            p.append(rect(26, y, 690, 18, GREEN[1], None, 3))
        p.append(text(30, y + 13, place, 9, BODY, 600))
        p.append(text(330, y + 13, mem, 9, BODY, 700))
        p.append(text(500, y + 13, save, 9, BODY, 700))

    p.append(footer("论文 Table 1 最后一行写 4M，但 8x 对应 16M/2M；按 2M 理解才与正文一致。", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "单卡一个迭代：2M 下、2M 上",
        "梯度随算随传，与反向重叠；p16 分块回传，与 CPU Adam 重叠",
    )]

    x0, x1 = 140, 720
    span = x1 - x0

    def tx(pct):
        return x0 + span * pct / 100

    lanes = [
        ("GPU 计算", 104),
        ("PCIe", 169),
        ("CPU", 234),
    ]
    for name, y in lanes:
        p.append(text(30, y + 25, name, 10, INK, 700))
        p.append(rect(x0, y, span, 44, GRAY[1], GRID, 4))

    p.append(rect(tx(0), 104, tx(28) - tx(0), 44, BLUE[0], None, 4))
    p.append(text((tx(0) + tx(28)) / 2, 130, "FWD（p16 在 GPU）", 8.5, "#ffffff", 700, "middle"))

    p.append(rect(tx(28), 104, tx(66) - tx(28), 44, TEAL[0], None, 4))
    p.append(text((tx(28) + tx(66)) / 2, 130, "BWD：逐层算梯度", 8.5, "#ffffff", 700, "middle"))

    p.append(dashed_rect(tx(66), 104, tx(100) - tx(66), 44, LINE, 4))
    p.append(text((tx(66) + tx(100)) / 2, 130, "下一步 FWD", 8.5, MUTED, 600, "middle"))

    p.append(rect(tx(28), 169, tx(66) - tx(28), 44, ORANGE[0], None, 4))
    p.append(text((tx(28) + tx(66)) / 2, 195, "g16 下传 2M", 8.5, "#ffffff", 700, "middle"))
    p.append(text((tx(28) + tx(66)) / 2, 160, "与反向重叠", 8, ORANGE[3], 700, "middle"))

    p.append(rect(tx(70), 169, tx(92) - tx(70), 44, BLUE[0], None, 4))
    p.append(text((tx(70) + tx(92)) / 2, 195, "p16 上传 2M", 8.5, "#ffffff", 700, "middle"))
    p.append(text((tx(70) + tx(92)) / 2, 160, "分块回传", 8, BLUE[3], 700, "middle"))

    p.append(rect(tx(66), 234, tx(92) - tx(66), 44, PURPLE[0], None, 4))
    p.append(text((tx(66) + tx(92)) / 2, 260, "Adam 更新（O(M)）", 8.5, "#ffffff", 700, "middle"))

    p.append(text(30, 304, "4M / 迭代 = 2M g16 下传 + 2M p16 回传", 10, INK, 700))

    p.append(rect(30, 316, 330, 58, BLUE[1], BLUE[2], 8))
    p.append(text(44, 338, "GPU：只留 p16", 10, BLUE[3], 700))
    p.append(text(44, 360, "2M / 参数；前向、反向都在这里", 9, BODY, 500))

    p.append(rect(390, 316, 330, 58, ORANGE[1], ORANGE[2], 8))
    p.append(text(404, 338, "CPU：g16 + 优化器状态", 10, ORANGE[3], 700))
    p.append(text(404, 360, "2M + 12M = 14M / 参数；Adam 在 CPU", 9, BODY, 500))

    p.append(footer("示意图；实际按层/分块流水，4M 是通信体积，不是墙钟时间。", 420))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "一步延迟更新：用 1 步陈旧换重叠",
        "第 N 步跳过更新；第 N+1 步 CPU 更新 p(N)，GPU 用 p(N-1) 算 g(N+1)",
    )]

    x0, x1 = 140, 700
    step_w = (x1 - x0) / 4
    steps = ["Step N-1", "Step N", "Step N+1", "Step N+2"]
    for i, name in enumerate(steps):
        cx = x0 + step_w * (i + 0.5)
        p.append(text(cx, 100, name, 9.5, INK, 700, "middle"))
        if i:
            p.append(line(x0 + step_w * i, 104, x0 + step_w * i, 286, GRID, 1, dashed=True))

    for name, y in (("GPU 计算", 110), ("CPU 更新", 175), ("PCIe", 240)):
        p.append(text(30, y + 27, name, 9.5, INK, 700))
        p.append(rect(x0, y, x1 - x0, 46, GRAY[1], GRID, 4))

    def cell(i, y, fill, title, sub="", text_color="#ffffff"):
        x = x0 + step_w * i + 4
        p.append(rect(x, y + 4, step_w - 8, 38, fill, None, 4))
        p.append(text(x + (step_w - 8) / 2, y + 22, title, 8, text_color, 700, "middle"))
        if sub:
            p.append(text(x + (step_w - 8) / 2, y + 35, sub, 7.5, text_color, 500, "middle"))

    # step N-1: normal warmup
    cell(0, 110, BLUE[0], "FWD/BWD", "p(N-1)", "#ffffff")
    cell(0, 175, PURPLE[0], "Adam p(N-1)", "正常更新", "#ffffff")
    cell(0, 240, GRAY[0], "g↓ / p↑", "", "#ffffff")

    # step N: skip CPU update
    cell(1, 110, BLUE[0], "FWD/BWD", "p(N-1) → g(N)", "#ffffff")
    cell(1, 175, GRAY[2], "跳过更新", "不更新 p16", GRAY[3])
    cell(1, 240, ORANGE[0], "g(N) ↓", "只下传", "#ffffff")

    # step N+1: overlap
    cell(2, 110, BLUE[0], "FWD/BWD", "p(N-1) → g(N+1)", "#ffffff")
    cell(2, 175, PURPLE[0], "Adam p(N)", "用 g(N)，与 GPU 并行", "#ffffff")
    cell(2, 240, TEAL[0], "g↓ / p(N) ↑", "", "#ffffff")

    # step N+2
    cell(3, 110, BLUE[0], "FWD/BWD", "p(N) → g(N+2)", "#ffffff")
    cell(3, 175, PURPLE[0], "Adam p(N+1)", "用 g(N+1)", "#ffffff")
    cell(3, 240, TEAL[0], "g↓ / p(N+1) ↑", "", "#ffffff")

    p.append(line(x0 + step_w * 2, 300, x0 + step_w * 3, 300, RED[0], 2, marker="arrow-red"))
    p.append(text((x0 + step_w * 2.5), 316, "GPU 落后一步：用 p(N-1) 算第 N+1 步；CPU 同时追 p(N)", 9, RED[3], 700, "middle"))

    p.append(text(30, 344, "吞吐：micro batch 8 时 1.12–1.59x", 9.5, GREEN[3], 700))
    p.append(text(30, 364, "收敛：GPT-2 100K 步、BERT-Large SQuAD F1 92.8", 9.5, BODY, 600))
    p.append(text(30, 384, "启用：前 39 步正常训练，第 40 步后打开 DPU", 9.5, BODY, 600))

    p.append(footer("DPU 改变训练语义；论文只在 GPT-2 预训练与 BERT 微调上验证收敛。", 420))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(
        w, h,
        "模型规模与扩展性：单卡 13B，单节点 70B",
        "左：单 GPU 上限；右：单 DGX-2 节点上限；下：1–128 卡的吞吐区间",
    )]

    # left: single GPU
    p.append(text(30, 100, "单 GPU 最大可训模型（十亿参数）", 9.5, INK, 700))
    left_x, left_max, left_scale = 160, 220, 20.0
    rows_left = [
        ("PyTorch", 1.4, GRAY),
        ("Megatron", 1.4, GRAY),
        ("ZeRO-2", 1.4, GRAY),
        ("ZeRO-Offload", 13.0, BLUE),
        ("L2L", 17.0, ORANGE),
    ]
    for i, (name, value, color) in enumerate(rows_left):
        y = 116 + i * 28
        p.append(text(30, y + 13, name, 8.5, BODY, 600))
        width = left_max * value / left_scale
        p.append(rect(left_x, y, width, 18, color[0], None, 3))
        p.append(text(left_x + width + 5, y + 13, f"{value:g}B", 8.5, color[3], 700))

    p.append(text(30, 278, "Megatron / ZeRO-2 单卡不增规模；L2L 单卡 17B，但无多卡扩展。", 7.8, MUTED, 500))

    # right: single DGX-2 node
    p.append(text(400, 100, "单 DGX-2 节点最大可训模型（十亿参数）", 9.5, INK, 700))
    right_x, right_max, right_scale = 530, 190, 80.0
    rows_right = [
        ("PyTorch", 1.4, GRAY),
        ("ZeRO-2", 8.5, GRAY),
        ("Megatron", 15.0, GRAY),
        ("L2L", 17.0, ORANGE),
        ("ZeRO-Offload", 70.0, BLUE),
    ]
    for i, (name, value, color) in enumerate(rows_right):
        y = 116 + i * 28
        p.append(text(400, y + 13, name, 8.5, BODY, 600))
        width = right_max * value / right_scale
        p.append(rect(right_x, y, width, 18, color[0], None, 3))
        p.append(text(right_x + width + 5, y + 13, f"{value:g}B", 8.5, color[3], 700))

    p.append(text(400, 278, "70B 需要 MP=8、16 卡；单卡上限仍是 13B。", 7.8, MUTED, 500))

    # bottom: regimes
    boxes = [
        (30, "1–16 卡", "ZeRO-2 OOM", "ZeRO-Offload 可训"),
        (265, "32 卡", "ZeRO-Offload 略优", "更大的 micro batch"),
        (500, "64–128 卡", "ZeRO-2 反超", "Offload 仍近线性"),
    ]
    for x, title, line1, line2 in boxes:
        p.append(rect(x, 292, 220, 66, GRAY[1], GRID, 8))
        p.append(text(x + 12, 314, title, 10, INK, 700))
        p.append(text(x + 12, 334, line1, 9, BODY, 600))
        p.append(text(x + 12, 351, line2, 8.5, MUTED, 500))

    p.append(text(30, 380, "10B 模型在 1–128 卡上保持 >30 TFLOPS/GPU；聚合吞吐接近线性。", 9, BLUE[3], 700))

    p.append(footer("50x/4.5x/7.8x/4.2x 的分母：PyTorch 1.4B / Megatron 15B / ZeRO-2 ~8–9B / L2L 17B。", 420))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-memory": fig01,
        "fig02-dataflow": fig02,
        "fig03-schedule": fig03,
        "fig04-dpu": fig04,
        "fig05-scale": fig05,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
