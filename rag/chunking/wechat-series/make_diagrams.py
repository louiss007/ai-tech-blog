#!/usr/bin/env python3
"""Generate the nine WeChat diagrams for the RAG chunking series.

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
    p = [header(w, h, "Chunk 的两个身份", "检索要准，上下文要全，不一定要用同一个块")]

    p.append(rect(35, 100, 310, 280, BLUE[1], BLUE[2], 16))
    p.append(text(55, 132, "检索单元", 18, BLUE[3], 700))
    p.append(text(55, 154, "子块 128–256 Token", 12, MUTED, 400))
    for i in range(4):
        y = 180 + i * 48
        fill = BLUE[0] if i == 1 else "#ffffff"
        color = "#ffffff" if i == 1 else BLUE[3]
        p.append(rect(55, y, 150, 34, fill, BLUE[2], 8))
        p.append(text(130, y + 22, f"子块 {i + 1}", 13, color, 600, "middle"))
    p.append(pill(55, 380, 150, 34, "用户问题", GRAY, 13))
    p.append(line(130, 380, 130, 358, LINE, 2, marker="arrow"))

    p.append(rect(405, 100, 310, 280, ORANGE[1], ORANGE[2], 16))
    p.append(text(425, 132, "上下文单元", 18, ORANGE[3], 700))
    p.append(text(425, 154, "父块 512–1024 Token", 12, MUTED, 400))
    p.append(rect(425, 180, 270, 180, "#ffffff", ORANGE[2], 12))
    p.append(text(560, 220, "标题 + 定义 + 子块", 13, BODY, 600, "middle"))
    p.append(text(560, 248, "+ 前后文", 13, BODY, 600, "middle"))
    p.append(text(560, 300, "一次给模型足够的证据", 12, MUTED, 400, "middle"))

    p.append(line(205, 245, 400, 245, ORANGE[0], 2, marker="arrow-orange"))
    p.append(text(246, 234, "命中后扩展", 11, ORANGE[3], 600))
    p.append(footer("小块建索引，父块交给模型；检索和上下文解耦", 410))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(w, h, "小块和大块，各有各的失败模式", "没有最优块大小，只有当前查询下的最佳平衡")]

    p.append(rect(35, 100, 330, 230, BLUE[1], BLUE[2], 14))
    p.append(text(55, 132, "小块", 18, BLUE[3], 700))
    p.append(text(55, 156, "检索更准", 13, BLUE[3], 600))
    p.append(text(55, 184, "但容易：", 13, BODY, 600))
    for i, item in enumerate(["指代不清", "定义缺失", "表头 / import 丢失", "跨块推理断裂"]):
        p.append(text(70, 210 + i * 22, "· " + item, 12, BODY, 400))
    for i in range(3):
        p.append(rect(290, 115 + i * 28, 40, 22, BLUE[0], "#ffffff", 4))

    p.append(rect(385, 100, 330, 230, ORANGE[1], ORANGE[2], 14))
    p.append(text(405, 132, "大块", 18, ORANGE[3], 700))
    p.append(text(405, 156, "上下文更全", 13, ORANGE[3], 600))
    p.append(text(405, 184, "但容易：", 13, BODY, 600))
    for i, item in enumerate(["语义稀释", "噪声变多", "lost in the middle", "成本上升"]):
        p.append(text(420, 210 + i * 22, "· " + item, 12, BODY, 400))
    p.append(rect(620, 115, 60, 110, ORANGE[0], "#ffffff", 6))

    p.append(line(70, 380, 680, 380, LINE, 2, marker="arrow"))
    p.append(text(70, 405, "小块", 12, BLUE[3], 600))
    p.append(text(680, 405, "大块", 12, ORANGE[3], 600, "end"))
    p.append(pill(300, 345, 150, 30, "512 只是起点", GRAY, 12))
    p.append(footer("块大小由文档结构、查询类型、embedding 窗口和成本共同决定", 425))
    return "".join(p)


def fig03():
    w, h = 750, 330
    p = [header(w, h, "分块位于解析与嵌入之间", "它既是信息损失的第一现场，也是检索与生成的契约")]

    offline = [("文档", 40), ("解析", 170), ("分块", 300), ("嵌入", 430), ("索引", 560)]
    for name, x in offline:
        color = ORANGE if name == "分块" else BLUE
        p.append(pill(x, 110, 110, 42, name, color, 14))
        if x < 560:
            p.append(line(x + 112, 131, x + 128, 131, LINE, 2, marker="arrow"))
    online = [("查询", 60), ("检索", 215), ("重排", 370), ("生成", 525)]
    for name, x in online:
        p.append(pill(x, 210, 120, 42, name, GRAY, 14))
        if x < 525:
            p.append(line(x + 122, 231, x + 138, 231, LINE, 2, marker="arrow"))
    p.append(polyline("615,152 615,180 275,180 275,205", LINE, dashed=True, marker="arrow"))
    p.append(text(445, 172, "索引供检索使用", 11, MUTED, 400))
    p.append(text(355, 300, "切错 = 检索不到完整证据", 12, ORANGE[3], 600, "middle"))
    p.append(footer("解析丢结构，分块丢上下文；后面的模块很难补救", 322))
    return "".join(p)


def fig04():
    w, h = 750, 460
    p = [header(w, h, "分块方法的光谱", "越往右，语义理解越强，索引成本也越高")]

    methods = [
        ("固定长度", "Token / 字符数", "最快，切断结构", BLUE),
        ("递归字符", "分隔符优先级", "无结构文本默认", TEAL),
        ("结构感知", "标题 / 条款 / AST", "技术文档首选", PURPLE),
        ("句子 / 段落", "标点 / 空行", "FAQ、新闻", GRAY),
        ("命题", "LLM 改写", "原子事实", ORANGE),
        ("语义分块", "相邻句距离", "叙事、访谈", ORANGE),
        ("上下文增强", "LLM / 全文编码", "补块内语义", RED),
        ("树 / 图", "聚类 / 实体关系", "全局、多跳", RED),
    ]
    for i, (title, desc, note, color) in enumerate(methods):
        row, col = i // 4, i % 4
        x = 40 + col * 172
        y = 105 + row * 145
        p.append(rect(x, y, 160, 120, color[1], color[2], 12))
        p.append(rect(x, y, 160, 5, color[0], None, 2))
        p.append(text(x + 14, y + 30, title, 14, color[3], 700))
        p.append(text(x + 14, y + 54, desc, 11, BODY, 400))
        p.append(text(x + 14, y + 78, note, 11, MUTED, 400))

    p.append(line(50, 405, 700, 405, LINE, 2, marker="arrow"))
    p.append(text(50, 430, "规则 / 结构", 11, BLUE[3], 600))
    p.append(text(700, 430, "语义 / 模型", 11, RED[3], 600, "end"))
    p.append(footer("先结构，后语义，最后模型；不要一上来就上 LLM", 447))
    return "".join(p)


def fig05():
    w, h = 750, 430
    p = [header(w, h, "父子块：小块检索，父块返回", "同时拿到检索精度和上下文完整性")]

    p.append(pill(30, 180, 110, 42, "用户问题", GRAY, 13))
    p.append(line(142, 201, 185, 201, LINE, 2, marker="arrow"))

    p.append(rect(190, 105, 220, 250, BLUE[1], BLUE[2], 14))
    p.append(text(210, 135, "子块索引", 16, BLUE[3], 700))
    p.append(text(210, 157, "128–256 Token", 11, MUTED, 400))
    for i in range(4):
        y = 180 + i * 42
        fill = BLUE[0] if i == 1 else "#ffffff"
        color = "#ffffff" if i == 1 else BLUE[3]
        p.append(rect(210, y, 170, 30, fill, BLUE[2], 7))
        p.append(text(295, y + 20, f"子块 {i + 1}", 12, color, 600, "middle"))
    p.append(text(300, 365, "命中子块 2", 11, BLUE[3], 600, "middle"))

    p.append(line(410, 243, 455, 243, ORANGE[0], 2, marker="arrow-orange"))

    p.append(rect(460, 105, 250, 250, ORANGE[1], ORANGE[2], 14))
    p.append(text(480, 135, "父块", 16, ORANGE[3], 700))
    p.append(text(480, 157, "512–1024 Token", 11, MUTED, 400))
    p.append(rect(480, 180, 210, 145, "#ffffff", ORANGE[2], 10))
    for i, item in enumerate(["标题", "定义", "命中的子块", "前后文"]):
        p.append(text(500, 210 + i * 28, item, 12, BODY, 600))
    p.append(text(585, 365, "返回给模型", 11, ORANGE[3], 600, "middle"))
    p.append(footer("命中多个子块时，可自动合并到父块", 410))
    return "".join(p)


def fig06():
    w, h = 750, 460
    p = [header(w, h, "两种上下文增强", "一个补文本，一个补表示")]

    p.append(rect(30, 95, 690, 150, BLUE[1], BLUE[2], 14))
    p.append(text(50, 122, "Contextual Retrieval", 15, BLUE[3], 700))
    for name, x in [("文档", 50), ("LLM 生成上下文", 190), ("块 + 上下文", 360), ("Embedding", 540)]:
        p.append(pill(x, 145, 130, 38, name, BLUE, 12))
        if x < 540:
            p.append(line(x + 132, 164, x + 150, 164, LINE, 2, marker="arrow"))
    p.append(text(50, 230, "索引成本：LLM 调用；适合已有分块的通用知识库", 11, MUTED, 400))

    p.append(rect(30, 270, 690, 150, ORANGE[1], ORANGE[2], 14))
    p.append(text(50, 297, "Late Chunking", 15, ORANGE[3], 700))
    for name, x in [("完整文档", 40), ("长上下文编码器", 170), ("Token 向量", 330), ("按块池化", 480), ("块向量", 610)]:
        p.append(pill(x, 320, 110, 38, name, ORANGE, 11))
        if x < 610:
            p.append(line(x + 112, 339, x + 128, 339, LINE, 2, marker="arrow"))
    p.append(text(50, 405, "索引成本：长文档编码；需要 Token 级输出", 11, MUTED, 400))
    p.append(footer("Contextual Retrieval 补文本，Late Chunking 补表示", 445))
    return "".join(p)


def fig07():
    w, h = 750, 460
    p = [header(w, h, "不同文档，走不同的切分路径", "结构信号决定切分单元和 metadata")]

    p.append(text(40, 95, "文档类型", 11, MUTED, 600))
    p.append(text(250, 95, "切分单元", 11, MUTED, 600))
    p.append(text(520, 95, "关键 metadata", 11, MUTED, 600))

    rows = [
        ("Markdown", "最小完整小节", "section_path", BLUE),
        ("PDF 论文", "章节 + 表格 + 图注", "page、table_id", TEAL),
        ("合同", "条款（含但书）", "article_no、clause_no", PURPLE),
        ("财报", "整表 / 行组", "unit、period", ORANGE),
        ("源代码", "函数 / 类", "path、symbol", GRAY),
        ("FAQ / 邮件", "单 Q/A / 单封邮件", "intent、thread_id", RED),
    ]
    for i, (doc, unit, meta, color) in enumerate(rows):
        y = 110 + i * 50
        p.append(rect(30, y, 170, 36, color[1], color[2], 8))
        p.append(text(115, y + 23, doc, 12, color[3], 700, "middle"))
        p.append(rect(215, y, 250, 36, "#ffffff", color[2], 8))
        p.append(text(340, y + 23, unit, 11, BODY, 500, "middle"))
        p.append(rect(480, y, 240, 36, "#ffffff", color[2], 8))
        p.append(text(600, y + 23, meta, 11, BODY, 500, "middle"))

    p.append(footer("先解析结构，再按结构切；不要一套参数打天下", 445))
    return "".join(p)


def fig08():
    w, h = 750, 430
    p = [header(w, h, "分块评估闭环", "没有 golden set，就没有 chunking")]

    boxes = [
        (275, 100, 200, 70, "Golden set", "100–300 Q/A + gold span", BLUE),
        (520, 190, 190, 70, "Chunker 变体", "每次只改一个变量", TEAL),
        (275, 300, 200, 70, "检索 + 重排", "向量 + BM25 + rerank", ORANGE),
        (40, 190, 190, 70, "指标", "Recall@k / nDCG / Token", PURPLE),
    ]
    for x, y, bw, bh, title, desc, color in boxes:
        p.append(card(x, y, bw, bh, title, [desc], color, 15, 11))

    p.append(polyline("475,135 520,135 520,188", LINE, marker="arrow"))
    p.append(polyline("615,260 615,300 475,300", LINE, marker="arrow"))
    p.append(polyline("275,335 230,335 230,262", LINE, marker="arrow"))
    p.append(polyline("230,190 230,135 273,135", LINE, marker="arrow"))
    p.append(text(375, 235, "固定检索器和生成器", 12, INK, 600, "middle"))
    p.append(footer("先看证据级召回，再看最终答案；用置信区间比较", 410))
    return "".join(p)


def fig09():
    w, h = 750, 430
    p = [header(w, h, "一套可执行的默认流水线", "结构优先，递归兜底，父子补上下文")]

    stages = [
        ("解析结构", "Markdown / PDF / AST", BLUE),
        ("按类型路由", "不要一套参数", TEAL),
        ("结构切分", "小节 / 条款 / 函数", PURPLE),
        ("原子块保护", "表格 / 代码 / 公式", ORANGE),
        ("metadata 富化", "section_path / page", GRAY),
        ("质量检查", "空块 / 超长 / 表头", RED),
        ("父子扩展", "子块 → 父块", BLUE),
        ("混合检索 + rerank", "向量 + BM25", TEAL),
        ("生成", "证据放中间", PURPLE),
    ]
    for i, (title, desc, color) in enumerate(stages):
        row, col = i // 3, i % 3
        x = 40 + col * 235
        y = 105 + row * 105
        p.append(rect(x, y, 210, 78, color[1], color[2], 12))
        p.append(rect(x, y, 210, 5, color[0], None, 2))
        p.append(text(x + 14, y + 28, title, 14, color[3], 700))
        p.append(text(x + 14, y + 50, desc, 11, BODY, 400))
        if col < 2:
            p.append(line(x + 212, y + 39, x + 230, y + 39, LINE, 2, marker="arrow"))
        if col == 2 and row < 2:
            p.append(polyline(f"{x + 105},{y + 80} {x + 105},{y + 97} 40,{y + 97} 40,{y + 103}", LINE, marker="arrow"))

    p.append(footer("先让证据被召回，再让上下文够完整，最后再谈生成质量", 415))
    return "".join(p)


FIGURES = {
    "fig01-chunk-dual-role": fig01,
    "fig02-chunk-tradeoff": fig02,
    "fig03-rag-pipeline": fig03,
    "fig04-method-spectrum": fig04,
    "fig05-parent-child": fig05,
    "fig06-context-enhance": fig06,
    "fig07-doc-routing": fig07,
    "fig08-eval-loop": fig08,
    "fig09-default-pipeline": fig09,
}


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    for name, build in FIGURES.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(build(), encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
