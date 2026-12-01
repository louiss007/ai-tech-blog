#!/usr/bin/env python3
"""Generate the nine WeChat diagrams for the RAG retrieval series.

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


def rect(x, y, w, h, fill, stroke=None, rx=10):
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


def polyline(points, color=LINE, dashed=False, marker="arrow"):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    mark = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="2"{dash}{mark}/>'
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
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="750" height="{height}" viewBox="0 0 750 {height}">
  <rect width="750" height="{height}" fill="#ffffff"/>
  <defs>{markers}</defs>
  <g font-family="{FONT}">
    {text(375, 44, title, 26, INK, 700, "middle")}
    {text(375, 72, subtitle, 14, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 13, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=17, body_size=13):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 16, y + 34, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 16, y + 62 + i * 22, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 430
    p = [header(w, h, "检索在 RAG 流水线中的位置", "检索决定召回上限：证据进不来，生成再好也无能为力")]

    offline = [("文档", 40), ("解析", 165), ("分块", 290), ("嵌入", 415), ("索引", 540)]
    for name, x in offline:
        p.append(pill(x, 105, 105, 42, name, GRAY, 13))
        if x < 540:
            p.append(line(x + 107, 126, x + 123, 126, LINE, 2, marker="arrow"))
    p.append(text(40, 92, "离线：建索引", 11, MUTED, 600))

    online = [("查询", 55), ("检索", 200), ("重排", 345), ("生成", 490)]
    for name, x in online:
        color = ORANGE if name == "检索" else BLUE
        p.append(pill(x, 215, 120, 44, name, color, 14))
        if x < 490:
            p.append(line(x + 122, 237, x + 138, 237, LINE, 2, marker="arrow"))
    p.append(text(55, 202, "在线：查一次", 11, MUTED, 600))

    p.append(polyline("592,147 592,180 260,180 260,212", LINE, dashed=True, marker="arrow"))
    p.append(text(420, 172, "索引供检索使用", 11, MUTED, 400))

    p.append(rect(35, 300, 680, 70, ORANGE[1], ORANGE[2], 12))
    p.append(text(55, 327, "召回上限", 14, ORANGE[3], 700))
    p.append(text(55, 351, "没被召回的证据，重排和生成都无法补救", 12, BODY, 400))
    p.append(footer("分块决定证据的形状，检索决定证据能否被找到", 410))
    return "".join(p)


def fig02():
    w, h = 750, 440
    p = [header(w, h, "稀疏与稠密：两种匹配方式", "一个保留词项，一个压缩语义；盲区几乎不重叠")]

    p.append(rect(35, 100, 320, 270, BLUE[1], BLUE[2], 14))
    p.append(text(55, 132, "稀疏表示（BM25）", 17, BLUE[3], 700))
    p.append(text(55, 154, "词项 → 权重，倒排索引", 11, MUTED, 400))

    terms = [("ERR_CONN_REFUSED", 210), ("pool_size", 160), ("连接池", 120), ("timeout", 90)]
    for i, (term, bar) in enumerate(terms):
        y = 180 + i * 43
        p.append(text(55, y + 14, term, 12, BODY, 600))
        p.append(rect(55, y + 20, bar, 9, BLUE[0], None, 4))
    p.append(text(55, 356, "精确匹配强，同义匹配弱", 11, BLUE[3], 600))

    p.append(rect(395, 100, 320, 270, ORANGE[1], ORANGE[2], 14))
    p.append(text(415, 132, "稠密表示（双塔）", 17, ORANGE[3], 700))
    p.append(text(415, 154, "整段文本 → 一个向量", 11, MUTED, 400))

    for row in range(2):
        label = "查询向量" if row == 0 else "文档向量"
        y = 178 + row * 70
        p.append(text(415, y + 12, label, 11, BODY, 600))
        for j in range(8):
            fill = ORANGE[0] if (j + row) % 3 else ORANGE[2]
            p.append(rect(505 + j * 24, y, 20, 30, fill, "#ffffff", 4))

    p.append(text(555, 330, "cos 0.72", 13, ORANGE[3], 700, "middle"))
    p.append(text(415, 356, "语义泛化强，精确词易丢", 11, ORANGE[3], 600))

    p.append(footer("不要把两者对立：它们解决的是不同的匹配问题", 420))
    return "".join(p)


def fig03():
    w, h = 750, 385
    p = [header(w, h, "两种方法的失败模式", "不是谁更强，而是谁在什么查询上更强")]

    p.append(card(35, 100, 310, 175, "BM25 的盲区", [
        "· 同义改写：优雅停机 / graceful",
        "· 跨语言：中文问、英文文档",
        "· 口语表达：怎么弄、咋办",
        "· 语义泛化：近义但不同词",
    ], BLUE, 17, 12))

    p.append(card(405, 100, 310, 175, "向量检索的盲区", [
        "· 错误码、编号、条款号",
        "· 产品型号、API 名称",
        "· 引号内的精确短语",
        "· 领域长尾新词",
    ], ORANGE, 17, 12))

    p.append(rect(35, 305, 680, 46, TEAL[1], TEAL[2], 10))
    p.append(text(375, 334, "混合检索：让每个查询至少被一条路线召回", 13, TEAL[3], 700, "middle"))
    p.append(footer("先记录谁漏了，再决定补哪一路；不要盲目换模型", 370))
    return "".join(p)


def fig04():
    w, h = 750, 490
    p = [header(w, h, "混合检索：按名次融合", "RRF(d) = Σ 1/(k + rank)，k 常取 60")]

    p.append(pill(305, 95, 140, 40, "查询", GRAY, 13))
    p.append(line(320, 137, 190, 168, LINE, 2, marker="arrow"))
    p.append(line(430, 137, 560, 168, LINE, 2, marker="arrow"))

    p.append(rect(40, 172, 280, 200, BLUE[1], BLUE[2], 14))
    p.append(text(60, 200, "BM25 top 50", 15, BLUE[3], 700))
    for i, doc in enumerate(["d1", "d2", "d3", "d4"]):
        y = 218 + i * 34
        fill = BLUE[0] if i == 0 else "#ffffff"
        color = "#ffffff" if i == 0 else BLUE[3]
        p.append(rect(60, y, 110, 26, fill, BLUE[2], 6))
        p.append(text(115, y + 18, doc, 12, color, 600, "middle"))
        p.append(text(185, y + 18, f"rank {i + 1}", 11, MUTED, 400))

    p.append(rect(430, 172, 280, 200, ORANGE[1], ORANGE[2], 14))
    p.append(text(450, 200, "向量 top 50", 15, ORANGE[3], 700))
    for i, doc in enumerate(["d3", "d1", "d4", "d2"]):
        y = 218 + i * 34
        fill = ORANGE[0] if i == 0 else "#ffffff"
        color = "#ffffff" if i == 0 else ORANGE[3]
        p.append(rect(450, y, 110, 26, fill, ORANGE[2], 6))
        p.append(text(505, y + 18, doc, 12, color, 600, "middle"))
        p.append(text(575, y + 18, f"rank {i + 1}", 11, MUTED, 400))

    p.append(line(180, 372, 300, 402, LINE, 2, marker="arrow"))
    p.append(line(570, 372, 450, 402, LINE, 2, marker="arrow"))

    p.append(rect(255, 405, 240, 52, PURPLE[1], PURPLE[2], 12))
    p.append(text(375, 428, "RRF 融合 + 去重", 14, PURPLE[3], 700, "middle"))
    p.append(text(375, 447, "d1 ≈ d3 > d2 > d4", 11, BODY, 400, "middle"))

    p.append(footer("两路都出现的文档得分最高；只看名次，不赌分数尺度", 483))
    return "".join(p)


def fig05():
    w, h = 750, 440
    p = [header(w, h, "ColBERT：late interaction", "每个查询 token 找最相似的文档 token，再求和")]

    p.append(text(55, 110, "查询 token", 12, MUTED, 600))
    q_tokens = ["如何", "配置", "连接池"]
    for i, tok in enumerate(q_tokens):
        p.append(pill(45, 130 + i * 62, 120, 40, tok, BLUE, 13))

    p.append(text(300, 110, "文档 token", 12, MUTED, 600))
    d_tokens = [("建议", 300, 130), ("CPU 核数", 480, 130),
                ("设为", 300, 192), ("pool_size", 480, 192),
                ("连接池", 300, 254), ("2–4 倍", 480, 254)]
    for tok, x, y in d_tokens:
        p.append(pill(x, y, 150, 40, tok, ORANGE, 12))

    # Best-match edges: 如何 -> 建议, 配置 -> 设为, 连接池 -> 连接池
    p.append(line(167, 150, 297, 150, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(167, 212, 297, 212, TEAL[0], 2, marker="arrow-teal"))
    p.append(line(167, 274, 297, 274, TEAL[0], 2, marker="arrow-teal"))

    p.append(rect(45, 345, 660, 55, TEAL[1], TEAL[2], 12))
    p.append(text(375, 369, "score = Σ max sim(q_i, d_j)", 15, TEAL[3], 700, "middle"))
    p.append(text(375, 389, "文档 token 向量可离线计算，在线只做轻量匹配", 11, BODY, 400, "middle"))

    p.append(footer("精度高于双塔，存储是双塔的 token 倍数", 430))
    return "".join(p)


def fig06():
    w, h = 750, 450
    p = [header(w, h, "三种向量检索方式", "精确检索最准但最慢；IVF 缩小范围；HNSW 用图导航")]

    p.append(card(30, 100, 215, 250, "精确检索", [
        "逐个比较全部向量",
        "复杂度 O(N·d)",
        "召回率 100%",
        "只适合小规模",
    ], GRAY, 16, 11))

    p.append(card(267, 100, 215, 250, "IVF", [
        "先聚类，再搜簇",
        "nlist / nprobe",
        "召回率可调",
        "适合千万级",
    ], BLUE, 16, 11))

    p.append(card(504, 100, 215, 250, "HNSW", [
        "多层图贪心下降",
        "M / efSearch",
        "毫秒级延迟",
        "内存占用较高",
    ], ORANGE, 16, 11))

    # Small visuals under each title area
    for i in range(9):
        p.append(rect(50 + (i % 3) * 26, 270 + (i // 3) * 22, 16, 14, GRAY[0], None, 3))
    for i in range(3):
        p.append(rect(287 + i * 60, 292, 44, 44, BLUE[2], BLUE[0], 8))
        p.append(text(309 + i * 60, 319, "簇", 11, BLUE[3], 600, "middle"))
    for i, (cx, cy) in enumerate([(560, 292), (640, 292), (600, 330)]):
        p.append(rect(cx - 16, cy - 16, 32, 32, ORANGE[2], ORANGE[0], 16))
    p.append(line(560, 292, 600, 330, ORANGE[0], 2))
    p.append(line(640, 292, 600, 330, ORANGE[0], 2))

    p.append(footer("召回率、延迟、内存三者不可兼得；按规模和预算选型", 435))
    return "".join(p)


def fig07():
    w, h = 750, 405
    p = [header(w, h, "查询理解：改写、扩展、分解", "原始查询往往不是理想的检索查询")]

    p.append(pill(215, 95, 320, 42, "那个连接池的报错怎么弄", GRAY, 13))
    p.append(line(300, 139, 150, 178, LINE, 2, marker="arrow"))
    p.append(line(375, 139, 375, 178, LINE, 2, marker="arrow"))
    p.append(line(450, 139, 600, 178, LINE, 2, marker="arrow"))

    p.append(card(35, 182, 220, 125, "改写", [
        "口语 → 术语",
        "补全省略对象",
        "加同义词",
    ], BLUE, 16, 11))
    p.append(card(265, 182, 220, 125, "多查询", [
        "生成 3 个变体",
        "分别检索",
        "RRF 融合",
    ], TEAL, 16, 11))
    p.append(card(495, 182, 220, 125, "分解", [
        "拆成子问题",
        "逐步检索",
        "按证据迭代",
    ], ORANGE, 16, 11))

    p.append(rect(145, 330, 460, 46, PURPLE[1], PURPLE[2], 10))
    p.append(text(375, 359, "保留原始查询，改写结果与之融合，避免漂移", 12, PURPLE[3], 700, "middle"))
    p.append(footer("精确词、错误码、引号短语，不要改写", 392))
    return "".join(p)


def fig08():
    w, h = 750, 440
    p = [header(w, h, "召回与重排的漏斗", "召回做覆盖，重排做精度，生成做取舍")]

    rows = [
        ("全量索引", "100k 块", 640, 375, BLUE),
        ("混合召回", "top 100", 480, 375, TEAL),
        ("cross-encoder 重排", "top 20", 320, 375, ORANGE),
        ("交给生成", "top 5", 180, 375, RED),
    ]
    for i, (label, count, width, cx, color) in enumerate(rows):
        y = 100 + i * 68
        x = cx - width / 2
        p.append(rect(x, y, width, 46, color[1], color[2], 10))
        p.append(text(cx - width / 2 + 16, y + 29, label, 13, color[3], 700))
        p.append(text(cx + width / 2 - 16, y + 29, count, 12, color[3], 600, "end"))
        if i < len(rows) - 1:
            p.append(line(cx, y + 48, cx, y + 64, LINE, 2, marker="arrow"))

    p.append(footer("重排不能救回没被召回的文档；先看 Recall@100", 425))
    return "".join(p)


def fig09():
    w, h = 750, 470
    p = [header(w, h, "一套可执行的默认检索架构", "两路召回，RRF 融合，cross-encoder 重排")]

    stages = [
        ("查询理解", "改写可选 / 保留原查询", BLUE),
        ("两路召回", "BM25 + 稠密向量", TEAL),
        ("RRF 融合", "按名次合并 + 去重", PURPLE),
        ("重排", "20–50 候选 → 10", ORANGE),
        ("上下文组装", "去重 / MMR / Token 预算", GRAY),
        ("生成 + 引用", "证据 + 出处", RED),
    ]
    for i, (title, desc, color) in enumerate(stages):
        row, col = i // 3, i % 3
        x = 40 + col * 235
        y = 105 + row * 115
        p.append(rect(x, y, 210, 82, color[1], color[2], 12))
        p.append(rect(x, y, 210, 5, color[0], None, 2))
        p.append(text(x + 14, y + 30, title, 14, color[3], 700))
        p.append(text(x + 14, y + 54, desc, 11, BODY, 400))
        if col < 2:
            p.append(line(x + 212, y + 41, x + 230, y + 41, LINE, 2, marker="arrow"))
        if col == 2 and row < 1:
            p.append(polyline(f"{x + 105},{y + 84} {x + 105},{y + 100} 145,{y + 100} 145,{y + 108}", LINE, marker="arrow"))

    p.append(rect(40, 355, 680, 62, BLUE[1], BLUE[2], 12))
    p.append(text(60, 381, "离线索引", 13, BLUE[3], 700))
    p.append(text(60, 403, "分块 → 稠密 embedding + BM25 索引 → 统一版本号", 11, BODY, 400))
    p.append(footer("先让证据被召回，再让排序变准，最后控制 Token 预算", 452))
    return "".join(p)


FIGURES = {
    "fig01-retrieval-pipeline": fig01,
    "fig02-sparse-vs-dense": fig02,
    "fig03-failure-modes": fig03,
    "fig04-hybrid-fusion": fig04,
    "fig05-late-interaction": fig05,
    "fig06-ann-index": fig06,
    "fig07-query-rewrite": fig07,
    "fig08-rerank-funnel": fig08,
    "fig09-default-architecture": fig09,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
