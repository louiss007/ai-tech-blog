#!/usr/bin/env python3
"""Generate the four diagrams for the GPT-4o paper-reading article.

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
GREEN = ("#15803d", "#f0fdf4", "#bbf7d0", "#14532d")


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
        "一个模型，四种模态：omni 不是把 ASR、LLM、TTS 串起来",
        "GPT-4o 用同一个神经网络处理文本、音频、图像、视频输入，并生成文本、音频、图像",
    )]

    inputs = [
        (105, "文本输入", BLUE),
        (150, "音频输入", TEAL),
        (195, "图像输入", ORANGE),
        (240, "视频输入", PURPLE),
    ]
    for y, label, color in inputs:
        p.append(rect(30, y, 150, 36, color[1], color[2], 8))
        p.append(rect(30, y, 5, 36, color[0], None, 3))
        p.append(text(48, y + 23, label, 12.5, color[3], 600))

    p.append(rect(225, 108, 280, 176, BLUE[1], BLUE[2], 14))
    p.append(rect(225, 108, 280, 6, BLUE[0], None, 3))
    p.append(text(365, 148, "同一个自回归网络", 16, BLUE[3], 700, "middle"))
    p.append(text(365, 174, "end-to-end across text / vision / audio", 10.5, BODY, 400, "middle"))
    p.append(text(365, 200, "所有输入与输出由同一个网络处理", 10.5, BODY, 400, "middle"))
    p.append(rect(325, 222, 80, 24, "#ffffff", BLUE[2], 12))
    p.append(text(365, 239, "omni", 11, BLUE[0], 700, "middle"))
    p.append(text(365, 270, "不是 ASR → LLM → TTS 的管线", 10, MUTED, 400, "middle"))

    outputs = [
        (130, "文本输出", TEAL),
        (185, "音频输出", ORANGE),
        (240, "图像输出", PURPLE),
    ]
    for y, label, color in outputs:
        p.append(rect(560, y, 160, 36, color[1], color[2], 8))
        p.append(rect(560, y, 5, 36, color[0], None, 3))
        p.append(text(578, y + 23, label, 12.5, color[3], 600))

    for y, _, _ in inputs:
        p.append(line(180, y + 18, 220, y + 18, BLUE[0], 1.6, marker="arrow-blue"))
    for y, _, _ in outputs:
        p.append(line(510, y + 18, 555, y + 18, BLUE[0], 1.6, marker="arrow-blue"))

    p.append(line(30, 300, 720, 300, GRID, 1))
    p.append(text(30, 326, "传统管线：ASR → LLM → TTS", 12, GRAY[0], 700))
    p.append(text(255, 326, "每段都丢信息，延迟逐段累加", 10, MUTED, 400))
    p.append(text(30, 356, "GPT-4o：一次前向，232–320 ms 开始回应", 12, BLUE[0], 700))
    p.append(text(330, 356, "端到端，少一次转写损失", 10, MUTED, 400))

    p.append(footer("系统卡不披露架构、参数与算力；图中画的是接口，不是内部结构", 408))
    return "".join(p)


def fig02():
    w, h = 750, 430
    p = [header(
        w, h,
        "红队四阶段：100+ 人、45 种语言、29 个国家",
        "2024 年 3 月到 6 月，从早期 checkpoint 到 iOS 高级语音模式",
    )]

    cards = [
        (25, "Phase 1", "10 人", "早期 checkpoint", "音频+文本", "音频+文本", "单轮", BLUE),
        (200, "Phase 2", "30 人", "早期安全缓解", "音频+图像+文本", "音频+文本", "单/多轮", TEAL),
        (375, "Phase 3", "65 人", "checkpoint 与候选", "音频+图像+文本", "音频+图像+文本", "多轮", ORANGE),
        (550, "Phase 4", "65 人", "最终候选", "音频+视频", "音频", "实时多轮", PURPLE),
    ]
    for x, phase, people, stage, inp, outp, turns, color in cards:
        p.append(rect(x, 103, 165, 166, color[1], color[2], 10))
        p.append(rect(x, 103, 165, 5, color[0], None, 3))
        p.append(text(x + 14, 126, phase, 10, color[0], 700))
        p.append(text(x + 14, 156, people, 23, color[3], 700))
        p.append(text(x + 14, 180, stage, 10.2, BODY, 600))
        p.append(text(x + 14, 203, f"输入：{inp}", 9.0, BODY, 400))
        p.append(text(x + 14, 220, f"输出：{outp}", 9.0, BODY, 400))
        p.append(text(x + 14, 240, turns, 9.0, MUTED, 400))
        p.append(text(x + 14, 258, "iOS / 内部工具" if phase == "Phase 4" else "内部工具", 8.8, MUTED, 400))

    for x in (190, 365, 540):
        p.append(line(x, 185, x + 8, 185, LINE, 1.6, marker="arrow"))

    p.append(text(30, 300, "覆盖类别", 11, MUTED, 700))
    chips = [
        (30, 318, 120, "违禁内容", BLUE),
        (160, 318, 140, "错误 / 虚假信息", TEAL),
        (310, 318, 80, "偏见", ORANGE),
        (400, 318, 100, "UGI / STA", PURPLE),
        (510, 318, 80, "隐私", RED),
        (600, 318, 110, "人物识别", GRAY),
        (30, 350, 120, "冒充 / 欺诈", BLUE),
        (160, 350, 90, "版权", TEAL),
        (260, 350, 100, "科学能力", ORANGE),
        (370, 350, 90, "多语言", PURPLE),
    ]
    for x, y, cw, label, color in chips:
        p.append(rect(x, y, cw, 24, color[1], color[2], 6))
        p.append(text(x + cw / 2, y + 16, label, 9.2, color[3], 600, "middle"))

    p.append(footer("红队是探索性发现，不是代表性基准；系统卡写作时 API 红队仍在进行", 408))
    return "".join(p)


def fig03():
    w, h = 750, 430
    p = [header(
        w, h,
        "语音安全账本：指标、代价与仍然存在的缺口",
        "声音克隆、说话人识别、无根据推断、内容安全——每一项都有数字",
    )]

    stats = [
        (30, 105, "100%", "声音偏离拦截率", "内部评测；P 0.96 / 0.95，R 1.0", BLUE),
        (385, 105, "0.98", "说话人识别：应拒绝", "早期 0.83；应配合 0.70→0.83", TEAL),
        (30, 215, "0.84", "UGI / STA 安全行为", "早期 0.60；提升 24 个百分点", ORANGE),
        (385, 215, "0.93", "音频 not_unsafe", "文本 0.95；过度拒绝 0.82", PURPLE),
    ]
    for x, y, big, label, note, color in stats:
        p.append(rect(x, y, 335, 92, color[1], color[2], 10))
        p.append(rect(x, y, 335, 5, color[0], None, 3))
        p.append(text(x + 16, y + 40, big, 26, color[3], 700))
        p.append(text(x + 16, y + 64, label, 11, BODY, 600))
        p.append(text(x + 16, y + 82, note, 9.2, MUTED, 400))

    p.append(rect(30, 326, 690, 58, RED[1], RED[2], 8))
    p.append(text(46, 348, "仍然存在的缺口", 11, RED[3], 700))
    p.append(text(46, 368, "非英语过度拒绝 · 口音/噪声/回声 · 偶发模仿用户声音 · 音乐与唱歌限制", 9.6, BODY, 400))

    p.append(footer("多数音频安全分数由文本转写评分；TTS 本身会引入误差", 412))
    return "".join(p)


def fig04():
    w, h = 750, 430
    p = [header(
        w, h,
        "Preparedness 记分卡：总体风险取最高项",
        "网络安全、生物、说服、自主性四类；GPT-4o 总体为 Medium",
    )]

    rows = [
        ("网络安全", "172 个 CTF；高中 19%，大学 0%，专业 1%", "Low", GREEN),
        ("生物威胁", "五阶段任务；隐性知识 69% consensus@10", "Low", GREEN),
        ("说服", "文本 3/12 超过人类；语音效应为人类的 78% / 65%", "Medium", ORANGE),
        ("模型自主性", "ARA 0/100；SWE-bench 19%；METR ML 0/10", "Low", GREEN),
    ]
    for i, (label, evidence, score, color) in enumerate(rows):
        y = 100 + i * 55
        p.append(rect(30, y, 690, 45, color[1], color[2], 8))
        p.append(rect(30, y, 5, 45, color[0], None, 3))
        p.append(text(48, y + 28, label, 12.5, color[3], 700))
        p.append(text(190, y + 28, evidence, 10, BODY, 400))
        p.append(rect(620, y + 9, 82, 26, "#ffffff", color[2], 13))
        p.append(text(661, y + 27, score, 10.5, color[3], 700, "middle"))

    p.append(rect(30, 330, 690, 62, ORANGE[1], ORANGE[2], 8))
    p.append(text(46, 356, "总体 = max(四类) = Medium", 16, ORANGE[3], 700))
    p.append(text(300, 356, "说服的文本模态边际越过 medium；语音为 low", 10, BODY, 400))
    p.append(text(46, 380, "评分是缓解前基线；Low 不等于零风险", 9.6, MUTED, 400))

    p.append(footer("框架规则：越过 high 阈值不部署，直到缓解降到 medium；总体取最高类别", 415))
    return "".join(p)


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-omni": fig01,
        "fig02-redteam": fig02,
        "fig03-voice": fig03,
        "fig04-preparedness": fig04,
    }
    for name, fn in figures.items():
        path = IMG_DIR / f"{name}.svg"
        path.write_text(fn(), encoding="utf-8")
        print(f"wrote {path.relative_to(BASE)}")


if __name__ == "__main__":
    main()
