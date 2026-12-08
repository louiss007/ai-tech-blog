#!/usr/bin/env python3
"""Generate the nine diagrams for the Chinchilla paper-reading article.

Usage:
    python3 make_diagrams.py
    python3 render_diagrams.py
"""

from __future__ import annotations

import html
import math
from pathlib import Path

BASE = Path(__file__).resolve().parent
IMG_DIR = BASE / "images"
FONT = "'PingFang SC','Hiragino Sans GB','Microsoft YaHei',sans-serif"

INK = "#0f172a"
MUTED = "#64748b"
BODY = "#334155"
LINE = "#94a3b8"
GRID = "#e2e8f0"
WHITE = "#ffffff"

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#b45309", "#fffbeb", "#fcd34d", "#92400e")
PURPLE = ("#6d28d9", "#f5f3ff", "#c4b5fd", "#5b21b6")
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


def polyline(points, color=LINE, width=2, dashed=False, marker=None):
    pts = " ".join(f"{x},{y}" for x, y in points)
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{pts}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{mark}/>'
    )


def path(d, color=LINE, width=2, fill="none"):
    return (
        f'<path d="{d}" fill="{fill}" stroke="{color}" '
        f'stroke-width="{width}"/>'
    )


def dot(x, y, r, fill, stroke=WHITE, sw=1.5):
    return (
        f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" '
        f'stroke="{stroke}" stroke-width="{sw}"/>'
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
    {text(width / 2, 42, title, 23, INK, 700, "middle")}
    {text(width / 2, 70, subtitle, 12.5, MUTED, 400, "middle")}
"""


def footer(note, y, x=375):
    return f"""    {text(x, y, note, 10.5, MUTED, 400, "middle")}
  </g>
</svg>
"""


# ------------------------------------------------------------------ fig01
def fig01():
    w, h = 750, 600
    p = [header(w, h, "过去两年模型大了 3 倍，token 数几乎没动",
                "横轴参数量，纵轴训练 token；现有模型大多停在 1 token/参数附近")]

    left, right, top, bottom = 108, 96, 140, 450
    plot_w = w - left - right
    plot_h = bottom - top
    xlo, xhi = 10.65, 12.05
    ylo, yhi = 10.75, 12.6

    def sx(ln):
        return left + (ln - xlo) / (xhi - xlo) * plot_w

    def sy(ld):
        return bottom - (ld - ylo) / (yhi - ylo) * plot_h

    for ly in (11.0, 11.5, 12.0, 12.5):
        p.append(line(left, sy(ly), w - right, sy(ly), GRID, 1))
        p.append(text(left - 10, sy(ly) + 4, f"10^{ly:g}", 10.5, MUTED, 400, "end"))
    for lx in (11.0, 11.5, 12.0):
        p.append(line(sx(lx), top, sx(lx), bottom, GRID, 1))
        p.append(text(sx(lx), bottom + 24, f"10^{lx:g}", 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "训练 token D", 11, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 48, "模型参数 N", 11, MUTED, 400, "middle"))

    # D = N and D = 20N reference lines
    p.append(line(sx(10.9), sy(10.9), sx(12.0), sy(12.0), LINE, 1.5, dashed=True))
    p.append(text(sx(11.92), sy(11.86), "1 token/参数", 10.5, MUTED, 500, "end"))

    pts20 = [(sx(10.7 + i * 0.6 / 30), sy(10.7 + i * 0.6 / 30 + math.log10(20))) for i in range(31)]
    p.append(polyline(pts20, BLUE[0], 2.5))
    p.append(text(sx(10.73), sy(10.73 + math.log10(20)) + 16, "20 token/参数", 10.5, BLUE[3], 600))

    models = [
        (137e9, 168e9, "LaMDA 137B", TEAL[0], "end", -12),
        (175e9, 300e9, "GPT-3 / Jurassic", BLUE[0], "middle", -14),
        (280e9, 300e9, "Gopher 280B", PURPLE[0], "start", 18),
        (530e9, 270e9, "MT-NLG 530B", GRAY[0], "start", 5),
        (70e9, 1.4e12, "Chinchilla 70B / 1.4T", ORANGE[0], "start", -14),
    ]
    for params, tokens, label, color, anchor, dy in models:
        x, y = sx(math.log10(params)), sy(math.log10(tokens))
        p.append(dot(x, y, 6.5, color))
        p.append(text(x, y + dy, label, 10.5, color, 700, anchor))

    p.append(rect(470, 360, 228, 62, "#fffbeb", "#fcd34d", rx=8))
    p.append(text(484, 383, "同一预算，两种花法", 11.5, ORANGE[3], 700))
    p.append(text(484, 403, "Gopher：280B / 0.3T", 10.5, BODY, 500))
    p.append(text(484, 419, "Chinchilla：70B / 1.4T", 10.5, BODY, 500))

    p.append(rect(40, 500, 670, 46, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 521, "约 5.76×10^23 FLOPs：模型小 4 倍，数据多 4.7 倍，下游成绩反而更好", 12.5, BLUE[3], 700, "middle"))
    p.append(text(375, 539, "这不是“模型不重要”，而是“在固定训练算力下，模型和数据要一起长大”", 10.5, MUTED, 400, "middle"))
    p.append(footer("数据来源：论文 Table 1；token/参数按表中数字相除，未做 tokenizer 校正。", 572))
    return "".join(p)


# ------------------------------------------------------------------ fig02
def fig02():
    w, h = 750, 560
    p = [header(w, h, "三条独立路线，指向同一个指数",
                "三种拟合方法、不同的模型集合，最后都得到 a≈b≈0.5")]

    panels = [
        (24, "① 固定 N，扫训练时长", "每个模型扫 4 个 cosine 长度", "取每个 FLOP 的最低点"),
        (258, "② 固定 C，扫模型大小", "固定算力，扫模型大小", "IsoFLOP 剖面找损失谷底"),
        (492, "③ 参数化 L(N,D)", "用 E+A/N^α+B/D^β 拟合", "再闭式求约束最优"),
    ]
    for x, title, sub1, sub2 in panels:
        p.append(rect(x, 104, 234, 330, "#f8fafc", "#e2e8f0", rx=12))
        p.append(text(x + 117, 132, title, 13.5, INK, 700, "middle"))
        p.append(text(x + 117, 152, sub1, 10.3, MUTED, 400, "middle"))
        p.append(text(x + 117, 168, sub2, 10.3, MUTED, 400, "middle"))

    # panel A: decaying curves + envelope
    ax, ay, aw, ah = 40, 176, 202, 196
    p.append(line(ax, ay + ah, ax + aw, ay + ah, LINE, 1.2))
    p.append(line(ax, ay, ax, ay + ah, LINE, 1.2))
    for i, color in enumerate((BLUE[0], TEAL[0], ORANGE[0], PURPLE[0])):
        pts = []
        for k in range(0, 61):
            t = k / 60
            loss = 0.18 + 0.62 * (1.15 - 0.18 * i) / (1 + 5.5 * t) + 0.10 * i
            pts.append((ax + t * aw, ay + ah - (loss - 0.15) / 0.85 * ah))
        p.append(polyline(pts, color, 2))
    p.append(text(ax + 6, ay + 14, "loss", 10.5, MUTED, 500))
    p.append(text(ax + aw - 4, ay + ah + 16, "tokens", 10, MUTED, 400, "end"))
    p.append(text(ax + 8, ay + ah - 8, "包络 = 每个预算的最低点", 10, BLUE[3], 600))

    # panel B: U curves
    bx, by, bw, bh = 274, 176, 202, 196
    p.append(line(bx, by + bh, bx + bw, by + bh, LINE, 1.2))
    p.append(line(bx, by, bx, by + bh, LINE, 1.2))
    for i, (color, cx) in enumerate(((BLUE[0], 0.30), (TEAL[0], 0.46), (ORANGE[0], 0.62))):
        pts = []
        for k in range(0, 61):
            u = -1.6 + k * 3.2 / 60
            loss = 0.55 + 0.55 * u ** 2 + i * 0.11
            pts.append((bx + (0.5 + u * 0.24) * bw, by + bh - loss / 1.9 * bh))
        p.append(polyline(pts, color, 2))
        p.append(dot(bx + cx * bw, by + bh - (0.55 + i * 0.11) / 1.9 * bh, 4, color))
    p.append(text(bx + 6, by + 14, "loss", 10.5, MUTED, 500))
    p.append(text(bx + bw - 4, by + bh + 16, "N", 10, MUTED, 400, "end"))
    p.append(text(bx + 8, by + bh - 8, "谷底就是 N_opt", 10, ORANGE[3], 600))

    # panel C: contours + frontier
    cx0, cy0, cw, ch = 508, 176, 202, 196
    p.append(line(cx0, cy0 + ch, cx0 + cw, cy0 + ch, LINE, 1.2))
    p.append(line(cx0, cy0, cx0, cy0 + ch, LINE, 1.2))
    for i, color in enumerate((BLUE[0], TEAL[0], ORANGE[0])):
        xa = cx0 + 22
        ya = cy0 + 20 + i * 20
        xb = cx0 + cw - 22
        yb = cy0 + ch - 20 - i * 20
        p.append(path(
            f"M {xa} {ya} C {cx0 + 70} {cy0 + ch - 80 - i * 8}, "
            f"{cx0 + 92} {cy0 + ch - 106 - i * 8}, {xb} {yb}",
            color, 1.8, "none"))
    p.append(line(cx0 + 28, cy0 + ch - 30, cx0 + cw - 28, cy0 + 30, PURPLE[0], 2.5))
    p.append(text(cx0 + 6, cy0 + 14, "D", 10.5, MUTED, 500))
    p.append(text(cx0 + cw - 4, cy0 + ch + 16, "N", 10, MUTED, 400, "end"))
    p.append(text(cx0 + 38, cy0 + 64, "等损失线", 10, MUTED, 500))
    p.append(text(cx0 + 104, cy0 + 122, "有效前沿", 10, PURPLE[3], 600))

    rows = [
        ("① 训练曲线包络", "0.50", "0.50", BLUE),
        ("② IsoFLOP 剖面", "0.49", "0.51", TEAL),
        ("③ 参数化拟合", "0.46", "0.54", ORANGE),
    ]
    for i, (name, a, b, colour) in enumerate(rows):
        y = 460 + i * 26
        p.append(dot(52, y - 4, 3.5, colour[0]))
        p.append(text(64, y, name, 11.5, BODY, 600))
        p.append(text(330, y, f"a = {a}", 12, colour[3], 700))
        p.append(text(462, y, f"b = {b}", 12, colour[3], 700))
    p.append(text(600, 486, "a + b ≈ 1", 13, INK, 700))

    p.append(footer("数据来源：论文 Table 2；三条路线的 a、b 分别估计 N_opt∝C^a 与 D_opt∝C^b。", 546))
    return "".join(p)


# ------------------------------------------------------------------ fig03
def fig03():
    w, h = 750, 600
    p = [header(w, h, "IsoFLOP 山谷：给定算力，模型有一个最佳尺寸",
                "曲线形状按论文 L=E+A/N^0.34+B/D^0.28 绘制，谷底位置按 Table A3 校准")]

    left, right, top, bottom = 92, 104, 142, 440
    plot_w = w - left - right
    plot_h = bottom - top
    xlo, xhi = 8.25, 11.35
    ylo, yhi = 1.72, 3.10

    def sx(ln):
        return left + (ln - xlo) / (xhi - xlo) * plot_w

    def sy(loss):
        return bottom - (loss - ylo) / (yhi - ylo) * plot_h

    for loss in (1.8, 2.0, 2.2, 2.4, 2.6, 2.8, 3.0):
        p.append(line(left, sy(loss), w - right, sy(loss), GRID, 1))
        p.append(text(left - 10, sy(loss) + 4, f"{loss:.1f}", 10.5, MUTED, 400, "end"))
    for ln, lab in ((8.5, "0.3B"), (9.0, "1B"), (9.5, "3B"), (10.0, "10B"), (10.5, "30B"), (11.0, "100B")):
        p.append(line(sx(ln), top, sx(ln), bottom, GRID, 1))
        p.append(text(sx(ln), bottom + 24, lab, 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "最终损失（nats/token）", 11, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 48, "模型参数 N（log）", 11, MUTED, 400, "middle"))

    E, A, alpha, beta = 1.69, 406.4, 0.34, 0.28
    curves = [
        (2e19, 0.4e9, "2×10^19", BLUE),
        (1.2e20, 1e9, "1.2×10^20", TEAL),
        (1.3e22, 10e9, "1.3×10^22", PURPLE),
        (5.76e23, 67e9, "5.76×10^23", ORANGE),
    ]
    for budget, nstar, label, colour in curves:
        # Calibrate B so the valley sits at nstar for this budget.
        B = (alpha * A / beta) * (budget / 6) ** beta / nstar ** (alpha + beta)

        def loss_at(n):
            d = budget / (6 * n)
            return E + A / n ** alpha + B / d ** beta

        seg: list[tuple[float, float]] = []
        for k in range(0, 121):
            ln = xlo + k * (xhi - xlo) / 120
            n = 10 ** ln
            loss = loss_at(n)
            if ylo <= loss <= yhi:
                seg.append((sx(ln), sy(loss)))
            else:
                if len(seg) > 1:
                    p.append(polyline(seg, colour[0], 2.6))
                seg = []
        if len(seg) > 1:
            p.append(polyline(seg, colour[0], 2.6))
        x, y = sx(math.log10(nstar)), sy(loss_at(nstar))
        p.append(dot(x, y, 5.5, colour[0]))
        p.append(text(x, y - 12, label, 9.5, colour[3], 700, "middle"))

    p.append(line(sx(math.log10(70e9)), top, sx(math.log10(70e9)), bottom, ORANGE[0], 1.4, dashed=True))
    p.append(text(sx(math.log10(70e9)) + 6, bottom - 10, "Chinchilla 70B", 9.5, ORANGE[3], 700))

    p.append(rect(432, 158, 228, 86, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(448, 182, "谷底很浅，偏离也不致命", 11.5, ORANGE[3], 700))
    p.append(text(448, 204, "按拟合式估算：N 偏离 2 倍，", 10.5, BODY, 400))
    p.append(text(448, 222, "损失只多约 0.01–0.03 nats", 10.5, BODY, 600))
    p.append(text(448, 238, "但偏离 10 倍，代价会明显变大", 9.5, MUTED, 400))

    p.append(rect(40, 504, 670, 60, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(56, 527, "同一算力预算下，把模型放大，就只能少喂 token；曲线右侧上升得很快", 11, BLUE[3], 700))
    p.append(text(56, 547, "Gopher 的 280B 相当于在更低的预算下选了远大于谷底的模型；Chinchilla 的 70B 则落在谷底附近", 9.8, BODY, 400))
    p.append(footer("示意：曲线由 L=1.69+406.4/N^0.34+B/(C/6N)^0.28 生成，B 按每个预算的谷底 N* 校准；不是原始实验点。", 588))
    return "".join(p)


# ------------------------------------------------------------------ fig04
def fig04():
    w, h = 750, 590
    p = [header(w, h, "同一份 5.76×10^23 FLOPs：Kaplan 说 272B，Chinchilla 说 67B",
                "两条前沿在小算力处几乎重合，向外推才分叉；斜率决定把预算给模型还是数据")]

    top, bottom = 150, 432
    plot_h = bottom - top
    cl, cr = 1e21, 1e26

    def panel(x, y, pw, title, ylab, ylo, yhi, is_n):
        p.append(text(x + pw / 2, y - 12, title, 13, INK, 700, "middle"))
        for ly in range(int(math.log10(ylo)), int(math.log10(yhi)) + 1):
            yy = y + plot_h - (ly - math.log10(ylo)) / (math.log10(yhi) - math.log10(ylo)) * plot_h
            p.append(line(x, yy, x + pw, yy, GRID, 1))
            p.append(text(x - 8, yy + 4, f"10^{ly:g}", 10, MUTED, 400, "end"))
        for lc in range(21, 27):
            xx = x + (lc - 21) / 5 * pw
            p.append(line(xx, y, xx, y + plot_h, GRID, 1))
            p.append(text(xx, y + plot_h + 20, f"10^{lc}", 9.5, BODY, 500, "middle"))
        p.append(line(x, y + plot_h, x + pw, y + plot_h, LINE, 1.4))
        p.append(line(x, y, x, y + plot_h, LINE, 1.4))
        p.append(text(x - 8, y - 8, ylab, 10, MUTED, 400, "start"))

    def sy(y, val, ylo, yhi):
        return y + plot_h - (math.log10(val) - math.log10(ylo)) / (math.log10(yhi) - math.log10(ylo)) * plot_h

    def clipped(points, color, width, dashed=False):
        out = []
        seg: list[tuple[float, float]] = []
        for x, y in points:
            if top - 1 <= y <= bottom + 1:
                seg.append((x, y))
            else:
                if len(seg) > 1:
                    out.append(polyline(seg, color, width, dashed=dashed))
                seg = []
        if len(seg) > 1:
            out.append(polyline(seg, color, width, dashed=dashed))
        return "".join(out)

    # left: N
    x1, pw1 = 100, 270
    panel(x1, top, pw1, "最优模型大小 N_opt", "N", 1e9, 1e12, True)

    def sx1(c):
        return x1 + (math.log10(c) - 21) / 5 * pw1

    # draw curves as clipped polylines
    pts_k, pts_c = [], []
    for i in range(101):
        c = 10 ** (21 + i * 5 / 100)
        pts_k.append((sx1(c), sy(top, 272e9 * (c / 5.76e23) ** 0.73, 1e9, 1e12)))
        pts_c.append((sx1(c), sy(top, 67e9 * (c / 5.76e23) ** 0.5, 1e9, 1e12)))
    p.append(clipped(pts_k, GRAY[0], 2.6, dashed=True))
    p.append(clipped(pts_c, ORANGE[0], 3))

    # Gopher budget line
    xg = sx1(5.76e23)
    p.append(line(xg, top, xg, bottom, INK, 1.2, dashed=True))
    p.append(text(xg + 5, top + 14, "Gopher 预算", 9.5, INK, 600))
    p.append(dot(xg, sy(top, 272e9, 1e9, 1e12), 6, GRAY[0]))
    p.append(dot(xg, sy(top, 67e9, 1e9, 1e12), 6, ORANGE[0]))
    p.append(text(xg - 8, sy(top, 272e9, 1e9, 1e12) - 10, "Kaplan ≈272B", 9.5, GRAY[3], 700, "end"))
    p.append(text(xg - 8, sy(top, 67e9, 1e9, 1e12) + 20, "Chinchilla 67B", 9.5, ORANGE[3], 700, "end"))
    p.append(text(xg + 10, (sy(top, 272e9, 1e9, 1e12) + sy(top, 67e9, 1e9, 1e12)) / 2, "×4", 13, RED[0], 700))

    # right: D
    x2, pw2 = 470, 240
    panel(x2, top, pw2, "最优训练 token D_opt", "D", 1e10, 1e14, False)

    def sx2(c):
        return x2 + (math.log10(c) - 21) / 5 * pw2

    pts_k2, pts_c2 = [], []
    for i in range(101):
        c = 10 ** (21 + i * 5 / 100)
        pts_k2.append((sx2(c), sy(top, 353e9 * (c / 5.76e23) ** 0.27, 1e10, 1e14)))
        pts_c2.append((sx2(c), sy(top, 1.5e12 * (c / 5.76e23) ** 0.5, 1e10, 1e14)))
    p.append(polyline(pts_k2, GRAY[0], 2.6, dashed=True))
    p.append(polyline(pts_c2, ORANGE[0], 3))

    xg2 = sx2(5.76e23)
    p.append(line(xg2, top, xg2, bottom, INK, 1.2, dashed=True))
    p.append(dot(xg2, sy(top, 353e9, 1e10, 1e14), 6, GRAY[0]))
    p.append(dot(xg2, sy(top, 1.5e12, 1e10, 1e14), 6, ORANGE[0]))
    p.append(text(xg2 + 8, sy(top, 353e9, 1e10, 1e14) + 4, "Kaplan ≈353B", 9.5, GRAY[3], 700))
    p.append(text(xg2 + 8, sy(top, 1.5e12, 1e10, 1e14) - 10, "Chinchilla 1.5T", 9.5, ORANGE[3], 700))

    # legend
    p.append(line(112, 470, 142, 470, GRAY[0], 2.6, dashed=True))
    p.append(text(150, 474, "Kaplan 2020（a=0.73, b=0.27）", 10.5, GRAY[3], 600))
    p.append(line(112, 492, 142, 492, ORANGE[0], 3))
    p.append(text(150, 496, "Chinchilla Approach 1（a=b=0.50）", 10.5, ORANGE[3], 600))

    p.append(rect(40, 514, 670, 48, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(375, 536, "10 倍算力：Kaplan 配 5.4 倍模型、1.9 倍数据；Chinchilla 配 3.16 倍模型、3.16 倍数据", 12, BLUE[3], 700, "middle"))
    p.append(text(375, 553, "注意：这里把 Kaplan 的线锚在 GPT-3 上做外推；论文实际比较的是 5.5×/1.8× 这组倍数", 9.5, MUTED, 400, "middle"))
    p.append(footer("数据来源：论文 Table 2、Table 3；Kaplan et al. 2020 的 N∝C^0.73、D∝C^0.27。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig05
def fig05():
    w, h = 750, 560
    p = [header(w, h, "10 倍算力怎么分：两种配方，两种世界",
                "Kaplan 把大部分增量给模型；Chinchilla 让模型和数据同比增长")]

    rows = [
        ("Kaplan 2020", "模型 N", 5.4, GRAY, "N ∝ C^0.73"),
        ("", "数据 D", 1.9, GRAY, "D ∝ C^0.27"),
        ("Chinchilla", "模型 N", 3.16, ORANGE, "N ∝ C^0.50"),
        ("", "数据 D", 3.16, ORANGE, "D ∝ C^0.50"),
    ]
    x0, x1 = 210, 660
    for i, (group, name, mult, colour, law) in enumerate(rows):
        y = 126 + i * 74
        if group:
            p.append(text(44, y + 14, group, 12, colour[3], 700))
        p.append(text(44, y + 34, name, 10.5, BODY, 500))
        p.append(rect(x0, y, x1 - x0, 42, "#f8fafc", "#e2e8f0", rx=8))
        p.append(rect(x0, y, (x1 - x0) * mult / 5.6, 42, colour[0], rx=8))
        p.append(text(x0 + 12, y + 27, f"×{mult:g}", 14, WHITE, 700))
        p.append(text(x1 + 4, y + 27, law, 9.5, colour[3], 600))

    p.append(line(x0, 118, x0, 126 + 4 * 74 - 24, GRID, 0))
    p.append(rect(44, 430, 662, 58, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(60, 453, "差别不在“要不要做大”，而在“数据要不要同步做大”", 12.5, BLUE[3], 700))
    p.append(text(60, 475, "10× 算力 → 两边都约 3.16×；模型与数据的比例近似保持不变", 10.5, BODY, 400))

    p.append(footer("数据来源：论文 §3、Table 2；Kaplan et al. 2020。倍数按 10^指数 计算。", 526))
    return "".join(p)


# ------------------------------------------------------------------ fig06
def fig06():
    w, h = 750, 600
    p = [header(w, h, "为什么 Kaplan 会得出“模型优先”：一个余弦调度的陷阱",
                "统一用 130B 的 cosine 调度，会让“少喂数据”的中间损失看起来更差")]

    left, right, top, bottom = 96, 120, 150, 438
    plot_w = w - left - right
    plot_h = bottom - top

    def sx(t):
        return left + t / 140 * plot_w

    def sy(loss):
        return bottom - (loss - 2.0) / 0.8 * plot_h

    for loss in (2.0, 2.2, 2.4, 2.6, 2.8):
        p.append(line(left, sy(loss), w - right, sy(loss), GRID, 1))
        p.append(text(left - 10, sy(loss) + 4, f"{loss:.1f}", 10.5, MUTED, 400, "end"))
    for t in (0, 20, 40, 80, 120, 140):
        p.append(line(sx(t), top, sx(t), bottom, GRID, 1))
        p.append(text(sx(t), bottom + 24, f"{t}B", 10.5, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "训练损失（示意）", 11, MUTED, 400, "start"))
    p.append(text((left + w - right) / 2, bottom + 48, "训练 token 数", 11, MUTED, 400, "middle"))

    floor, amp = 2.0, 0.70

    def loss_curve(t, horizon):
        prog = min(1.0, t / horizon)
        lr = 0.5 * (1 + math.cos(math.pi * prog))
        return floor + amp * (0.35 + 0.65 * lr)

    for horizon, color, dash, label, dy in (
        (20, ORANGE[0], False, "调度匹配 20B", -12),
        (130, GRAY[0], True, "统一 130B 调度", -12),
    ):
        pts = []
        for k in range(0, 281):
            t = k * 0.5
            if t > horizon:
                break
            pts.append((sx(t), sy(loss_curve(t, horizon))))
        p.append(polyline(pts, color, 3, dashed=dash))
        p.append(text(sx(horizon) + 6, sy(loss_curve(horizon, horizon)) + dy, label, 10.5, color, 700))

    p.append(line(sx(20), top, sx(20), bottom, INK, 1, dashed=True))
    p.append(dot(sx(20), sy(loss_curve(20, 130)), 6, GRAY[0]))
    p.append(dot(sx(20), sy(loss_curve(20, 20)), 6, ORANGE[0]))
    p.append(line(sx(20) + 8, sy(loss_curve(20, 130)), sx(20) + 44, sy(loss_curve(20, 130)), GRAY[0], 1))
    p.append(text(sx(20) + 50, sy(loss_curve(20, 130)) + 4, "高估", 10, GRAY[3], 700))
    p.append(line(sx(20) + 8, sy(loss_curve(20, 20)), sx(20) + 44, sy(loss_curve(20, 20)), ORANGE[0], 1))
    p.append(text(sx(20) + 50, sy(loss_curve(20, 20)) + 4, "真实", 10, ORANGE[3], 700))

    p.append(rect(432, 166, 230, 78, "#fef2f2", "#fca5a5", rx=10))
    p.append(text(448, 190, "同模型、同数据量", 11, RED[3], 700))
    p.append(text(448, 210, "只因为 cosine 太长", 10.5, BODY, 400))
    p.append(text(448, 228, "20B 处的损失被高估约 0.4", 10.5, RED[3], 700))

    p.append(rect(40, 494, 670, 70, "#fffbeb", "#fcd34d", rx=10))
    p.append(text(56, 518, "被高估的中间点进入包络 → 数据看起来“不值钱” → 预算被推向更大的模型", 11.5, ORANGE[3], 700))
    p.append(text(56, 540, "Chinchilla 的做法：cosine 长度约等于目标 token 数，10× 衰减；超过目标 25% 就会明显变差", 10.5, BODY, 400))
    p.append(footer("示意：曲线按 cosine 衰减形状绘制；数值用于表达方向，不是论文原始训练日志。", 578))
    return "".join(p)


# ------------------------------------------------------------------ fig07
def fig07():
    w, h = 750, 580
    p = [header(w, h, "1.4T token 从哪来：MassiveText 的配比与 epoch",
                "Chinchilla 与 Gopher 用同一套数据，但重排了子集比例")]

    x0, x1, y, bh = 54, 696, 150, 74
    total = 100.0
    data = [
        ("MassiveWeb", 45, 1.24, BLUE[0]),
        ("Books", 30, 0.75, TEAL[0]),
        ("C4", 10, 0.77, ORANGE[0]),
        ("News", 10, 0.21, PURPLE[0]),
        ("GitHub", 4, 0.13, RED[0]),
        ("Wikipedia", 1, 3.40, GREEN[0]),
    ]
    cursor = x0
    for name, share, epochs, color in data:
        seg = (x1 - x0) * share / total
        p.append(rect(cursor, y, seg, bh, color, WHITE, rx=0))
        if share >= 10:
            p.append(text(cursor + seg / 2, y + 32, f"{share}%", 15, WHITE, 700, "middle"))
            p.append(text(cursor + seg / 2, y + 55, name, 9.5, WHITE, 500, "middle"))
        cursor += seg

    p.append(text(x0, y - 14, "采样比例", 11, MUTED, 400))
    p.append(text(x1, y - 14, "100%", 11, MUTED, 400, "end"))

    # table below
    ty = 268
    for i, (name, share, epochs, color) in enumerate(data):
        yy = ty + i * 34
        p.append(dot(60, yy - 4, 4.5, color))
        p.append(text(76, yy, name, 11.5, BODY, 600))
        p.append(text(228, yy, f"{share}%", 11.5, BODY, 500))
        p.append(text(330, yy, f"{epochs:.2f}", 11.5, color, 700))
        p.append(text(430, yy, "1 epoch 以内" if epochs <= 1 else "超过 1 epoch", 10.5, MUTED, 400))

    p.append(text(228, ty - 24, "占比", 10, MUTED, 600))
    p.append(text(330, ty - 24, "1.4T 下 epoch", 10, MUTED, 600))
    p.append(text(430, ty - 24, "备注", 10, MUTED, 600))

    p.append(rect(500, 264, 216, 172, "#f8fafc", "#e2e8f0", rx=10))
    p.append(text(516, 288, "两个口径", 11.5, INK, 700))
    p.append(text(516, 312, "分析实验：< 1 epoch", 10.5, BODY, 600))
    p.append(text(516, 332, "Chinchilla：MassiveWeb 1.24、", 10, BODY, 400))
    p.append(text(516, 350, "Wikipedia 3.40 epoch", 10, BODY, 400))
    p.append(text(516, 376, "多 epoch 会不会改变", 10.5, ORANGE[3], 600))
    p.append(text(516, 394, "最优配比？论文留作", 10, MUTED, 400))
    p.append(text(516, 412, "未来工作。", 10, MUTED, 400))

    p.append(rect(40, 470, 670, 52, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(56, 493, "数据不是“越多越好”，而是“高质量 + 配比合理 + 注意重复”", 12, BLUE[3], 700))
    p.append(text(56, 512, "论文的讨论部分明确说：更大的数据集只有在质量高时才有益；重复 epoch 与泄漏要单独评估", 10.5, BODY, 400))

    p.append(footer("数据来源：论文 Table A1；epoch 为训练 1.4T token 时各子集被重复的遍数。", 554))
    return "".join(p)


# ------------------------------------------------------------------ fig08
def fig08():
    w, h = 750, 620
    p = [header(w, h, "70B 的成绩单：多数任务超过 280B Gopher",
                "同一训练算力，模型小 4 倍；下列指标口径不同，不能直接平均")]

    rows = [
        ("MMLU（5-shot）", 60.0, 67.6, "+7.6"),
        ("BIG-bench（平均）", 54.4, 65.1, "+10.7"),
        ("LAMBADA（0-shot）", 74.5, 77.4, "+2.9"),
        ("RACE-m（few-shot）", 75.1, 86.8, "+11.7"),
        ("RACE-h（few-shot）", 71.6, 82.3, "+10.7"),
        ("NQ（64-shot）", 28.2, 35.5, "+7.3"),
        ("TriviaQA（64-shot）", 61.3, 72.3, "+11.0"),
    ]
    x0, x1 = 214, 650
    for i, (name, gopher, chin, delta) in enumerate(rows):
        y = 128 + i * 62
        p.append(text(24, y + 16, name, 12, BODY, 600))
        # gopher
        p.append(rect(x0, y, (x1 - x0) * gopher / 100, 16, GRAY[0], rx=4))
        p.append(text(x0 + (x1 - x0) * gopher / 100 + 5, y + 12, f"{gopher:.1f}", 10, GRAY[3], 600))
        # chinchilla
        p.append(rect(x0, y + 22, (x1 - x0) * chin / 100, 16, ORANGE[0], rx=4))
        p.append(text(x0 + (x1 - x0) * chin / 100 + 5, y + 34, f"{chin:.1f}", 10, ORANGE[3], 600))
        p.append(text(x1 + 8, y + 27, delta, 10.5, GREEN[0], 700))

    for tick in (0, 25, 50, 75, 100):
        xx = x0 + (x1 - x0) * tick / 100
        p.append(line(xx, 112, xx, 560, GRID, 1))
        p.append(text(xx, 578, f"{tick}", 9.5, MUTED, 400, "middle"))

    p.append(line(54, 590, 84, 590, GRAY[0], 7))
    p.append(text(92, 594, "Gopher 280B", 10.5, GRAY[3], 600))
    p.append(line(202, 590, 232, 590, ORANGE[0], 7))
    p.append(text(240, 594, "Chinchilla 70B", 10.5, ORANGE[3], 600))

    p.append(footer("数据来源：论文 Table 6–9、§4.2；MMLU 摘要写 67.5%，表 6 写 67.6%；此处取表 6。", 612))
    return "".join(p)


# ------------------------------------------------------------------ fig09
def fig09():
    w, h = 750, 590
    p = [header(w, h, "配比没有终点：从 1 token/参数，到 20，再到上千",
                "Chinchilla 回答的是训练算力最优；部署时代把推理成本放进目标函数")]

    left, right, top, bottom = 84, 84, 148, 436
    plot_w = w - left - right
    plot_h = bottom - top
    xlo, xhi = 2020.0, 2024.7
    ylo, yhi = -0.6, 3.6

    def sx(year):
        return left + (year - xlo) / (xhi - xlo) * plot_w

    def sy(ratio):
        return bottom - (math.log10(ratio) - ylo) / (yhi - ylo) * plot_h

    for lv, lab in ((-0.3, "0.5"), (0.0, "1"), (0.5, "3"), (1.0, "10"), (2.0, "100"), (3.0, "1000")):
        yy = bottom - (lv - ylo) / (yhi - ylo) * plot_h
        p.append(line(left, yy, w - right, yy, GRID, 1))
        p.append(text(left - 10, yy + 4, lab, 10, MUTED, 400, "end"))
    for year in (2020, 2021, 2022, 2023, 2024):
        p.append(line(sx(year), top, sx(year), bottom, GRID, 1))
        p.append(text(sx(year), bottom + 24, str(year), 10, BODY, 500, "middle"))

    p.append(line(left, bottom, w - right + 4, bottom, LINE, 1.5))
    p.append(line(left, top, left, bottom, LINE, 1.5))
    p.append(text(left - 10, top - 12, "token / 参数（log）", 10.5, MUTED, 400, "start"))

    band_top, band_bot = sy(25), sy(15)
    p.append(rect(left, band_top, w - right - left, band_bot - band_top, "#fffbeb", None, rx=0))
    p.append(text(w - right - 8, band_top - 6, "Chinchilla ≈ 20×", 9.5, ORANGE[3], 600, "end"))

    points = [
        (2020.45, 1.71, "GPT-3 1.7", TEAL[0], "start", -12),
        (2021.95, 1.07, "Gopher 1.1", GRAY[0], "end", -10),
        (2022.06, 0.51, "MT-NLG 0.5", MUTED, "start", 18),
        (2022.30, 20.0, "Chinchilla 20", ORANGE[0], "start", -12),
        (2023.50, 285.7, "Llama 2 286", GREEN[0], "middle", -12),
        (2024.30, 1875.0, "Llama 3 1875", RED[0], "end", -12),
    ]
    for year, ratio, label, color, anchor, dy in points:
        x, y = sx(year), sy(ratio)
        p.append(dot(x, y, 6, color))
        p.append(text(x, y + dy, label, 9.5, color, 700, anchor))

    p.append(rect(40, 488, 670, 58, "#eff6ff", "#bfdbfe", rx=10))
    p.append(text(56, 511, "训练最优：70B / 1.4T ≈ 20 token/参数", 11.5, BLUE[3], 700))
    p.append(text(56, 531, "部署最优：小模型多训，推理更便宜；Llama 2/3 的 286×/1875× 是另一种目标函数下的答案", 10.5, BODY, 400))
    p.append(footer("数据来源：论文 Table 1；Llama 2/3 数据来自各自报告，用来对照，不是本文结论。", 576))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = [
        ("fig01-model-vs-tokens", fig01),
        ("fig02-three-approaches", fig02),
        ("fig03-isoflop-valley", fig03),
        ("fig04-frontiers", fig04),
        ("fig05-allocation", fig05),
        ("fig06-schedule-trap", fig06),
        ("fig07-data-mixture", fig07),
        ("fig08-results", fig08),
        ("fig09-ratios-timeline", fig09),
    ]
    for name, fn in figures:
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
