#!/usr/bin/env python3
"""Generate article-specific diagrams for the WeChat series.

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

BLUE = ("#2563eb", "#eff6ff", "#bfdbfe", "#1e3a8a")
TEAL = ("#0f766e", "#f0fdfa", "#99f6e4", "#115e59")
ORANGE = ("#d97706", "#fffbeb", "#fcd34d", "#92400e")
GRAY = ("#64748b", "#f8fafc", "#e2e8f0", "#334155")


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def text(
    x: float,
    y: float,
    value: str,
    size: int = 16,
    color: str = BODY,
    weight: int = 400,
    anchor: str = "start",
) -> str:
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    fill: str,
    stroke: str,
    rx: int = 12,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def header(width: int, height: int, title: str, subtitle: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
  <rect width="{width}" height="{height}" fill="#ffffff"/>
  <g font-family="{FONT}">
    {text(width / 2, 44, title, 28, INK, 700, "middle")}
    {text(width / 2, 74, subtitle, 15, MUTED, 400, "middle")}
"""


def footer(note: str, y: float) -> str:
    return f"""    {text(375, y, note, 14, MUTED, 400, "middle")}
  </g>
</svg>
"""


def build_six_dimensions() -> str:
    width, height = 750, 550
    out = [header(
        width,
        height,
        "通用对话助手的六个评估维度",
        "先按任务分工，再按维度比较；不要用同一个助手做所有事",
    )]
    out.append(text(30, 108, "六个维度", 13, MUTED, 700))

    cards = [
        ("01", "长文档与文件", "能不能读完、读准？", "上传成功 ≠ 读完", BLUE),
        ("02", "联网与搜索", "能不能查到、给出处？", "有引用 ≠ 支持结论", BLUE),
        ("03", "上下文与记忆", "能不能记住项目与偏好？", "上下文长 ≠ 记得住", TEAL),
        ("04", "生态与工具", "能不能接文档、代码、插件？", "功能多 ≠ 用得上", TEAL),
        ("05", "价格与限额", "高频使用会不会被限？", "免费 ≠ 够用", ORANGE),
        ("06", "隐私与数据", "资料会不会被留存或训练？", "关闭训练 ≠ 零留存", ORANGE),
    ]
    for i, (number, title, question, mistake, palette) in enumerate(cards):
        x = 33 + (i % 3) * 234
        y = 124 + (i // 3) * 138
        fg, bg, border, dark = palette
        out.append(rect(x, y, 216, 120, bg, border))
        out.append(text(x + 14, y + 22, number, 12, fg, 700))
        out.append(text(x + 14, y + 46, title, 17, dark, 700))
        out.append(text(x + 14, y + 72, question, 14, BODY, 400))
        out.append(text(x + 14, y + 98, mistake, 12, MUTED, 400))

    out.append(text(30, 422, "选择顺序", 13, MUTED, 700))
    steps = [
        ("1", "任务", BLUE),
        ("2", "六维评估", BLUE),
        ("3", "四周试用", TEAL),
        ("4", "一主一备", GRAY),
    ]
    for i, (number, label, palette) in enumerate(steps):
        x = 37 + i * 172
        fg, bg, border, dark = palette
        out.append(rect(x, 436, 160, 44, bg, border, 10))
        out.append(text(x + 14, 464, number, 13, fg, 700))
        out.append(text(x + 34, 464, label, 14, dark, 700))

    out.append(footer("通用助手是默认入口，不是企业知识库，也不是批量自动化工具。", 520))
    return "\n    ".join(out)


def build_search_verification() -> str:
    width, height = 750, 600
    out = [header(
        width,
        height,
        "搜索型 AI 的可信度链路",
        "先检索、再生成；引用是线索，不是证据",
    )]
    out.append(text(30, 110, "一条链路", 13, MUTED, 700))

    stages = [
        ("01", "查询改写", "理解问题"),
        ("02", "多源召回", "网页与文档"),
        ("03", "阅读摘录", "只取相关段落"),
        ("04", "生成答案", "组织语言"),
        ("05", "附上引用", "链接与出处"),
    ]
    for i, (number, title, note) in enumerate(stages):
        x = 24 + i * 144
        out.append(rect(x, 126, 126, 92, BLUE[1], BLUE[2]))
        out.append(text(x + 12, 148, number, 11, BLUE[0], 700))
        out.append(text(x + 12, 172, title, 16, BLUE[3], 700))
        out.append(text(x + 12, 198, note, 11, MUTED, 400))
        if i < len(stages) - 1:
            out.append(text(x + 127, 178, "→", 15, "#94a3b8", 700))

    failures = ["改写丢条件", "来源质量差", "只读开头", "拼接不同来源", "引用错挂"]
    for i, failure in enumerate(failures):
        out.append(text(24 + i * 144 + 2, 246, failure, 11, "#b45309", 400))

    out.append(text(30, 300, "三查", 13, MUTED, 700))
    checks = [
        ("查来源", "谁发布的？一手还是二手", "营销号、聚合站、无署名", ORANGE),
        ("查日期", "发布时间、版本、生效日期", "旧文当新文、法规不标版本", TEAL),
        ("查原文", "结论句在不在原文里", "链接失效、原文无此句", BLUE),
    ]
    for i, (title, question, signal, palette) in enumerate(checks):
        x = 33 + i * 234
        fg, bg, border, dark = palette
        out.append(rect(x, 318, 216, 118, bg, border))
        out.append(text(x + 14, 346, title, 18, dark, 700))
        out.append(text(x + 14, 374, question, 13, BODY, 400))
        out.append(text(x + 14, 404, "警惕：" + signal, 11, MUTED, 400))

    out.append(rect(28, 462, 694, 66, BLUE[1], BLUE[2]))
    out.append(text(375, 490, "能点回原文的，才算证据；点不回去的，只是线索。", 16, BLUE[3], 700, "middle"))
    out.append(text(375, 514, "关键结论抽查 3–5 条，旧版本与转载不算独立来源", 12, MUTED, 400, "middle"))

    out.append(footer("答案质量 ≈ 检索质量 × 阅读质量 × 生成质量", 570))
    return "\n    ".join(out)


def build_writing_stack() -> str:
    width, height = 750, 600
    out = [header(
        width,
        height,
        "AI 写作工具链：从素材到定稿",
        "AI 负责结构和草稿，人负责观点、事实和判断",
    )]
    out.append(text(30, 110, "一条写作流程", 13, MUTED, 700))

    stages = [
        ("01", "素材与事实表", "先锁数字"),
        ("02", "提纲", "先立观点"),
        ("03", "初稿", "一次成段"),
        ("04", "改写", "去 AI 味"),
        ("05", "核查", "回原文"),
    ]
    for i, (number, title, note) in enumerate(stages):
        x = 24 + i * 144
        out.append(rect(x, 126, 126, 92, BLUE[1], BLUE[2]))
        out.append(text(x + 12, 148, number, 11, BLUE[0], 700))
        out.append(text(x + 12, 172, title, 16, BLUE[3], 700))
        out.append(text(x + 12, 198, note, 11, MUTED, 400))
        if i < len(stages) - 1:
            out.append(text(x + 127, 178, "→", 15, "#94a3b8", 700))

    failures = ["事实没锁住", "正确但没观点", "空话 + 丢数字", "改着改着改事实", "数字对不上"]
    for i, failure in enumerate(failures):
        out.append(text(24 + i * 144 + 2, 246, failure, 11, "#b45309", 400))

    out.append(text(30, 300, "三条赛道", 13, MUTED, 700))
    lanes = [
        ("付费首选", "Claude Pro", "备选：Kimi Pro / Copilot", ORANGE, 17),
        ("免费首选", "DeepSeek", "备选：豆包 / Kimi 免费版", TEAL, 17),
        ("开源首选", "Open WebUI + Qwen3.8 27B", "备选：DeepSeek V4 Pro", BLUE, 13),
    ]
    for i, (title, main, alt, palette, main_size) in enumerate(lanes):
        x = 33 + i * 234
        fg, bg, border, dark = palette
        out.append(rect(x, 318, 216, 118, bg, border))
        out.append(text(x + 14, 346, title, 14, fg, 700))
        out.append(text(x + 14, 378, main, main_size, dark, 700))
        out.append(text(x + 14, 408, alt, 11, MUTED, 400))

    out.append(rect(28, 462, 694, 66, BLUE[1], BLUE[2]))
    out.append(text(375, 490, "能发布的标准：每个数字能回到素材，每个观点有人负责。", 16, BLUE[3], 700, "middle"))
    out.append(text(375, 514, "先抽事实表，再让 AI 写；不新增素材之外的细节", 12, MUTED, 400, "middle"))

    out.append(footer("写作工具会换，流程不会：事实 → 提纲 → 初稿 → 改写 → 核查", 570))
    return "\n    ".join(out)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    (IMG_DIR / "fig03-assistant-six-dimensions.svg").write_text(
        build_six_dimensions(), encoding="utf-8"
    )
    print("wrote images/fig03-assistant-six-dimensions.svg")
    (IMG_DIR / "fig04-search-verification.svg").write_text(
        build_search_verification(), encoding="utf-8"
    )
    print("wrote images/fig04-search-verification.svg")
    (IMG_DIR / "fig05-writing-stack.svg").write_text(
        build_writing_stack(), encoding="utf-8"
    )
    print("wrote images/fig05-writing-stack.svg")


if __name__ == "__main__":
    main()
