#!/usr/bin/env python3
"""Generate the four diagrams for the DeepSeek-V2 paper-reading article.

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
    p = [header(w, h, "DeepSeek-V2：两个战场，一本成本账",
                "MLA 管推理的 KV cache，DeepSeekMoE 管训练的激活算力")]

    # left: training front
    p.append(rect(20, 90, 218, 238, "#ffffff", BLUE[2], 10))
    p.append(rect(20, 90, 218, 6, BLUE[0], None, 3))
    p.append(text(34, 116, "战场一：训练", 13, BLUE[3], 700))
    p.append(text(34, 136, "稠密 67B → 稀疏 236B", 9.4, MUTED, 400))
    p.append(text(34, 170, "236B", 25, BLUE[3], 700))
    p.append(text(34, 188, "总参数", 9.2, BODY, 400))
    p.append(text(132, 170, "21B", 25, TEAL[3], 700))
    p.append(text(132, 188, "每 token 激活", 9.2, BODY, 400))
    p.append(text(34, 214, "11.2× 容量 / 算力比", 10.2, ORANGE[3], 700))
    p.append(line(34, 228, 224, 228, GRAY[2], 1.2))
    p.append(text(34, 248, "每 1T token 训练成本", 8.8, MUTED, 400))
    p.append(text(34, 270, "300.6K → 172.8K", 13.5, INK, 700))
    p.append(text(34, 288, "GPU 小时，省 42.5%", 9.4, RED[3], 700))
    p.append(text(34, 312, "不靠更少数据，靠每 token 更少 FLOPs", 8.4, BODY, 400))

    # middle: block
    p.append(rect(252, 90, 246, 238, "#ffffff", GRAY[2], 10))
    p.append(text(375, 116, "第 2–60 层：MoE Block", 11.4, INK, 700, "middle"))
    p.append(rect(268, 132, 214, 48, TEAL[1], TEAL[2], 8))
    p.append(text(278, 151, "MLA 注意力", 10.4, TEAL[3], 700))
    p.append(text(278, 168, "128 头 × 128 维；KV 压到 512 + 64", 8.2, BODY, 400))
    p.append(text(375, 196, "↓", 12, LINE, 700, "middle"))
    p.append(rect(268, 208, 214, 66, ORANGE[1], ORANGE[2], 8))
    p.append(text(278, 227, "DeepSeekMoE FFN", 10.4, ORANGE[3], 700))
    p.append(text(278, 244, "2 个共享专家，永远在线", 8.2, BODY, 400))
    p.append(text(278, 260, "160 个路由专家，每 token 选 6 个", 8.2, BODY, 400))
    p.append(text(375, 294, "第 1 层保持稠密 FFN", 8.8, MUTED, 400, "middle"))
    p.append(text(375, 312, "60 层 · d 5120 · 4K 预训练上下文", 8.6, MUTED, 400, "middle"))

    # right: inference front
    p.append(rect(512, 90, 218, 238, "#ffffff", PURPLE[2], 10))
    p.append(rect(512, 90, 218, 6, PURPLE[0], None, 3))
    p.append(text(526, 116, "战场二：推理", 13, PURPLE[3], 700))
    p.append(text(526, 136, "KV cache 是长上下文的瓶颈", 9.4, MUTED, 400))
    p.append(text(526, 170, "−93.3%", 25, PURPLE[3], 700))
    p.append(text(526, 188, "KV cache（部署口径）", 9.2, BODY, 400))
    p.append(text(526, 214, "5.76×", 25, TEAL[3], 700))
    p.append(text(526, 232, "最大生成吞吐", 9.2, BODY, 400))
    p.append(line(526, 246, 716, 246, GRAY[2], 1.2))
    p.append(text(526, 266, "128K 上下文", 11.5, INK, 700))
    p.append(text(526, 284, "8×H800 单节点", 9.2, BODY, 400))
    p.append(text(526, 302, ">50K token/s 生成", 9.2, BODY, 400))
    p.append(text(526, 320, ">100K token/s 预填充", 9.2, BODY, 400))

    p.append(rect(20, 342, 710, 46, GRAY[1], GRAY[2], 9))
    p.append(text(34, 361, "同一个 236B 模型：容量按总参数算，训练按激活算力算，推理按 KV cache 算", 10.2, INK, 700))
    p.append(text(34, 378, "两个改动针对两个不同的成本项，所以可以叠加，而不是互相替代", 9.0, BODY, 400))

    p.append(footer("论文的核心不是“参数更多”，而是把容量、训练成本、推理成本拆开记账", 422))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "MLA：把 K 和 V 一起压成潜向量",
                "每层每 token 只缓存 576 个元素，而不是 MHA 的 32,768 个")]

    panels = [
        (20, "MHA", "每个头独立 K/V", "2·n_h·d_h·l", "32,768 l", GRAY, 0.98),
        (198, "GQA", "8 组共享 K/V", "2·n_g·d_h·l", "2,048 l", TEAL, 0.42),
        (376, "MQA", "全部头共享 1 组", "2·d_h·l", "256 l", ORANGE, 0.14),
        (554, "MLA", "潜向量 + 解耦 RoPE", "(d_c+d_h^R)·l", "576 l", PURPLE, 0.30),
    ]
    for x, name, note, formula, value, color, frac in panels:
        p.append(rect(x, 90, 164, 166, "#ffffff", color[2], 10))
        p.append(rect(x, 90, 164, 6, color[0], None, 3))
        p.append(text(x + 12, 116, name, 14, color[3], 700))
        p.append(text(x + 12, 134, note, 8.6, MUTED, 400))
        # cache bar
        p.append(rect(x + 12, 150, 140, 18, GRAY[1], GRAY[2], 4))
        bar_fill = GRAY[2] if name == "MHA" else color[2]
        bar_stroke = GRAY[0] if name == "MHA" else color[0]
        p.append(rect(x + 12, 150, max(6, 140 * frac), 18, bar_fill, bar_stroke, 4))
        p.append(text(x + 12, 188, formula, 9.0, BODY, 600))
        p.append(text(x + 12, 208, value, 13.0, color[3], 700))
        p.append(text(x + 12, 226, "元素 / token", 8.2, MUTED, 400))

    p.append(text(34, 280, "MLA 的缓存不是一份 K、一份 V，而是一份联合潜变量 c^KV 和一份解耦键 k^R：", 10.0, INK, 700))
    p.append(rect(34, 292, 682, 54, PURPLE[1], PURPLE[2], 8))
    p.append(text(46, 312, "c_t^KV = W^DKV h_t ∈ R^512        k_t^R = RoPE(W^KR h_t) ∈ R^64", 10.2, PURPLE[3], 700))
    p.append(text(46, 332, "缓存 512 + 64 = 576 / 层 / token；K、V 在需要时由 c^KV 上投影得到", 9.2, BODY, 400))

    p.append(rect(20, 356, 350, 44, TEAL[1], TEAL[2], 8))
    p.append(text(32, 374, "省下来的不只是显存", 10.0, TEAL[3], 700))
    p.append(text(32, 391, "同样的显存可以放更大的 batch、更长的上下文", 8.8, BODY, 400))
    p.append(rect(382, 356, 348, 44, ORANGE[1], ORANGE[2], 8))
    p.append(text(394, 374, "质量没有退", 10.0, ORANGE[3], 700))
    p.append(text(394, 391, "论文的消融里 MLA 在多数硬指标上还略高于 MHA", 8.8, BODY, 400))

    p.append(footer("W^UK 可吸进 W^Q，W^UV 可吸进 W^O；RoPE 走独立的 k^R，才不会破坏矩阵吸收", 420))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(w, h, "DeepSeekMoE：236B 参数，21B 激活",
                "59 个 MoE 层，每层 2 个共享专家 + 160 个路由专家，路由选 6 个")]

    # left: layer stack
    p.append(rect(20, 90, 178, 250, "#ffffff", GRAY[2], 10))
    p.append(text(34, 114, "60 层 Transformer", 11.0, INK, 700))
    p.append(rect(34, 126, 150, 24, BLUE[1], BLUE[0], 5))
    p.append(text(44, 143, "第 1 层：稠密 FFN", 8.8, BLUE[3], 700))
    for i in range(5):
        y = 158 + i * 27
        p.append(rect(34, y, 150, 22, ORANGE[1], ORANGE[2], 5))
        p.append(text(44, y + 15, f"第 {i + 2} 层：MoE", 8.6, ORANGE[3], 600))
    p.append(text(109, 312, "⋮", 14, MUTED, 700, "middle"))
    p.append(text(34, 330, "59 个 MoE 层", 9.2, ORANGE[3], 700))

    # middle: expert pool
    p.append(rect(212, 90, 292, 250, "#ffffff", ORANGE[2], 10))
    p.append(text(226, 114, "单层专家池", 11.0, INK, 700))
    p.append(rect(226, 126, 82, 42, TEAL[1], TEAL[0], 6))
    p.append(text(267, 144, "共享 ×2", 9.4, TEAL[3], 700, "middle"))
    p.append(text(267, 160, "永远在线", 8.0, BODY, 400, "middle"))
    p.append(text(316, 148, "+", 12, MUTED, 700, "middle"))
    # routed grid 8 x 10 = 80, represent 160 with 2 per cell
    for row in range(5):
        for col in range(8):
            x = 332 + col * 20
            y = 126 + row * 20
            active = (row * 8 + col) in {3, 14, 27, 39}
            p.append(rect(x, y, 14, 14, BLUE[2] if active else GRAY[1],
                          BLUE[0] if active else GRAY[2], 3))
    p.append(text(332, 238, "160 个路由专家（每格代表 4 个）", 8.2, MUTED, 400))
    p.append(text(332, 256, "每 token 选 6 个", 9.4, BLUE[3], 700))
    p.append(text(226, 278, "每个专家中间维 1536", 9.0, BODY, 400))
    p.append(text(226, 296, "专家参数 ≈ 总参数的 95%", 9.0, ORANGE[3], 700))
    p.append(text(226, 314, "注意力参数 ≈ 9.0B，占激活约 43%", 8.6, BODY, 400))

    # right: devices + losses
    p.append(rect(520, 90, 210, 250, "#ffffff", PURPLE[2], 10))
    p.append(text(534, 114, "8 卡专家并行", 11.0, INK, 700))
    for i in range(8):
        x = 534 + (i % 4) * 47
        y = 126 + (i // 4) * 42
        p.append(rect(x, y, 38, 32, PURPLE[1], PURPLE[2], 5))
        p.append(text(x + 19, y + 20, f"D{i + 1}", 8.0, PURPLE[3], 700, "middle"))
    p.append(text(534, 218, "设备受限路由 M = 3", 9.2, PURPLE[3], 700))
    p.append(text(534, 236, "每个 token 最多发往 3 张卡", 8.2, BODY, 400))
    p.append(line(534, 248, 716, 248, GRAY[2], 1.1))
    p.append(text(534, 266, "三个均衡损失", 9.2, INK, 700))
    p.append(text(534, 284, "专家级 α₁ = 0.003", 8.4, BODY, 400))
    p.append(text(534, 301, "设备级 α₂ = 0.05", 8.4, BODY, 400))
    p.append(text(534, 318, "通信级 α₃ = 0.02", 8.4, BODY, 400))
    p.append(text(534, 335, "训练丢 token，评测不丢", 8.2, MUTED, 400))

    p.append(rect(20, 352, 710, 40, GRAY[1], GRAY[2], 8))
    p.append(text(34, 370, "预算表：总参数 236B，激活 21B；专家占 95%，注意力占 4%，其余是嵌入和第一层", 9.8, INK, 700))
    p.append(text(34, 385, "MoE 省的是每 token 的矩阵乘，不省 236B 的存储，也不省专家并行的 all-to-all 通信", 8.8, BODY, 400))

    p.append(footer("细粒度切分提高组合空间，共享专家吸收公共知识；工程上用设备受限路由把通信扇出压到 3", 424))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(w, h, "三笔账与一张成绩单",
                "三个百分比不是同一把尺子：训练看 GPU 小时，推理看缓存和吞吐")]

    cards = [
        (20, "−42.5%", "训练成本", "300.6K → 172.8K GPU 小时 / 1T token", RED),
        (255, "−93.3%", "KV cache", "部署口径，含 6-bit KV 量化", PURPLE),
        (490, "5.76×", "生成吞吐", "8×H800 单节点，>50K token/s", TEAL),
    ]
    for x, big, title, note, color in cards:
        p.append(rect(x, 90, 220, 86, color[1], color[2], 9))
        p.append(text(x + 14, 120, big, 22, color[3], 700))
        p.append(text(x + 14, 140, title, 10.0, INK, 700))
        p.append(text(x + 14, 160, note, 8.2, BODY, 400))

    # MMLU bars
    p.append(text(20, 206, "MMLU：21B 激活的 V2 在哪一档", 11.0, INK, 700))
    rows = [
        ("DeepSeek 67B（稠密）", 71.3, GRAY),
        ("Qwen1.5 72B（稠密）", 77.2, GRAY),
        ("Mixtral 8x22B（MoE）", 77.6, GRAY),
        ("LLaMA3 70B（稠密）", 78.9, BLUE),
        ("DeepSeek-V2（21B 激活）", 78.5, ORANGE),
    ]
    x0, x1 = 218, 636
    lo, hi = 68, 81
    for i, (name, value, color) in enumerate(rows):
        y = 220 + i * 27
        p.append(text(208, y + 14, name, 8.8,
                      INK if "V2" in name else BODY,
                      700 if "V2" in name else 400, "end"))
        bw = max(4, (value - lo) / (hi - lo) * (x1 - x0))
        p.append(rect(x0, y + 2, bw, 18, color[2], color[0], 3))
        p.append(text(x0 + bw + 6, y + 16, f"{value:.1f}", 9.2, color[3], 700))
    p.append(line(x0, 216, x0, 358, LINE, 1.0))

    p.append(rect(20, 366, 710, 42, ORANGE[1], ORANGE[2], 8))
    p.append(text(34, 384, "同一张表里，V2 只激活 21B；它的 MMLU 与 70B 级稠密模型同档，但训练和推理成本各走各的账本", 9.2, ORANGE[3], 700))
    p.append(text(34, 399, "代价是英文常识略低、IFEval 偏弱、中文选择题不如 Qwen——这些在正文里逐项拆", 8.6, BODY, 400))

    p.append(footer("42.5% 是每 T token 的 GPU 小时；93.3% 是部署缓存；5.76× 是最大吞吐，不能互相换算", 424))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-overview": fig01,
        "fig02-mla": fig02,
        "fig03-moe": fig03,
        "fig04-ledger": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
