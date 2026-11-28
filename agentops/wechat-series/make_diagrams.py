#!/usr/bin/env python3
"""Generate the eight WeChat diagrams as SVG source files.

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


def esc(text: str) -> str:
    return html.escape(text, quote=False)


def text(x, y, value, size=16, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke, rx=12):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def line(x1, y1, x2, y2, color=LINE, dashed=False, marker=None, width=2):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    end = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="{width}"{dash}{end}/>'
    )


def polyline(points, color=LINE, dashed=False, marker=None, width=2):
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    end = f' marker-end="url(#{marker})"' if marker else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="{width}"{dash}{end}/>'
    )


def box(x, y, w, h, title, fill, stroke, color=INK, size=15, sub=None, sub_size=11):
    out = rect(x, y, w, h, fill, stroke)
    if sub:
        out += text(x + w / 2, y + h / 2 - 2, title, size, color, 600, "middle")
        out += text(x + w / 2, y + h / 2 + 17, sub, sub_size, MUTED, 400, "middle")
    else:
        out += text(x + w / 2, y + h / 2 + size * 0.35, title, size, color, 600, "middle")
    return out


def lines_box(x, y, w, h, lines, fill, stroke, color=INK, size=13, gap=18):
    out = rect(x, y, w, h, fill, stroke)
    start = y + h / 2 - (len(lines) - 1) * gap / 2 + size * 0.35
    for i, item in enumerate(lines):
        out += text(x + w / 2, start + i * gap, item, size, color, 400, "middle")
    return out


def svg_open(title: str, subtitle: str, height: int) -> str:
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
    {text(375, 42, title, 26, INK, 700, "middle")}
    {text(375, 70, subtitle, 14, MUTED, 400, "middle")}
"""


def svg_close() -> str:
    return "  </g>\n</svg>\n"


def fig01() -> str:
    s = svg_open("Demo 与生产之间", "Demo 看能力上限，生产看失败下限", 350)
    s += rect(35, 100, 305, 190, GRAY[1], GRAY[2], 16)
    s += rect(410, 100, 305, 190, BLUE[1], BLUE[2], 16)
    s += text(187, 132, "Demo", 20, GRAY[3], 700, "middle")
    s += text(562, 132, "生产", 20, BLUE[3], 700, "middle")
    demo = ["少量样例", "一条顺利路径", "人工盯着", "不计成本", "看终端输出"]
    prod = ["长尾与脏数据", "工具失败与重试", "权限与审批", "预算与配额", "全链路 Trace"]
    for i, item in enumerate(demo):
        s += text(72, 165 + i * 25, "· " + item, 16, BODY)
    for i, item in enumerate(prod):
        s += text(447, 165 + i * 25, "· " + item, 16, BODY)
    s += line(345, 195, 402, 195, BLUE[0], marker="arrow-blue", width=2.4)
    s += text(373, 183, "生产化", 12, BLUE[3], 600, "middle")
    s += text(375, 326, "Demo 只跑顺利路径，生产要处理长尾、失败、权限和成本。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig02() -> str:
    s = svg_open("Agent 的执行闭环", "路径由模型动态决定，所以运维必须看轨迹", 330)
    items = [
        ("目标", "解析"),
        ("计划", "拆解"),
        ("工具", "调用"),
        ("观察", "结果"),
        ("反思", "校验"),
        ("交付", "输出"),
    ]
    colors = [GRAY, BLUE, BLUE, TEAL, ORANGE, TEAL]
    xs = [20, 145, 270, 395, 520, 645]
    for i, (title, sub) in enumerate(items):
        fill, light, border, _ = colors[i]
        s += box(xs[i], 115, 100, 64, title, light, border, INK, 18, sub, 14)
        if i < len(items) - 1:
            s += line(xs[i] + 100, 147, xs[i + 1] - 6, 147, BLUE[0], marker="arrow-blue")
    s += polyline("570,179 570,245 195,245 195,185", ORANGE[0], dashed=True, marker="arrow-orange")
    s += text(382, 237, "工具失败 / 结果不满足：改计划或重试", 14, ORANGE[3], 600, "middle")
    s += text(375, 300, "每一步都要记录输入、输出、工具、错误、成本和版本。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig03() -> str:
    s = svg_open("Trace 树：一次任务的证据链", "Span 看耗时结构，Event 看决策节点", 550)
    s += box(40, 100, 200, 50, "Trace：竞品分析任务", BLUE[1], BLUE[2], BLUE[3], 14, "1 个任务", 11)
    spans = [
        ("GoalParsed", BLUE[1], BLUE[2], "约束、验收标准", 165),
        ("PlanGenerated", BLUE[1], BLUE[2], "8 个步骤、预算", 225),
        ("Tool: web_search", TEAL[1], TEAL[2], "query=B pricing", 285),
        ("Tool: web_fetch ×3", RED[1], RED[2], "HTTP 429，退避重试", 345),
        ("ReflectionGenerated", PURPLE[1], PURPLE[2], "发现价格冲突", 405),
        ("FinalAnswerGenerated", TEAL[1], TEAL[2], "1 条 claim 无引用", 465),
    ]
    s += line(140, 150, 140, 487, LINE)
    for title, fill, stroke, note, y in spans:
        s += line(140, y + 22, 170, y + 22, LINE)
        s += box(170, y, 270, 44, title, fill, stroke, INK, 15)
        s += line(440, y + 22, 470, y + 22, GRAY[2], dashed=True)
        s += text(478, y + 27, note, 13, MUTED)
    s += text(478, 145, "关键证据", 13, INK, 700)
    s += text(375, 528, "失败、重试、审批、记忆读写都应成为独立节点。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig04() -> str:
    s = svg_open("故障排查：先分三类，再逐层缩小", "不要从日志关键词开始，从失败形态开始", 520)
    s += box(275, 95, 200, 48, "任务失败", GRAY[1], GRAY[2], INK, 16)
    branches = [
        (30, "有明确错误码", RED),
        (275, "无错误但结果错", ORANGE),
        (520, "间歇性失败", PURPLE),
    ]
    for x, title, color in branches:
        s += box(x, 180, 200, 46, title, color[1], color[2], color[3], 15)
        s += line(375, 143, 375, 160, LINE)
        s += line(x + 100, 160, x + 100, 174, LINE)
    s += line(30 + 100, 160, 520 + 100, 160, LINE)
    leaves = [
        (30, ["工具错误：错误码/副作用", "权限错误：身份/策略/审批", "超时：阶段耗时/队列"]),
        (275, ["目标偏：GoalParsed", "计划缺步：PlanGenerated", "工具/观察：ToolCalled"]),
        (520, ["对比成功与失败 Trace", "检查外部状态与版本", "Mock / 回放做消融"]),
    ]
    for x, items in leaves:
        s += line(x + 100, 226, x + 100, 252, LINE)
        for i, item in enumerate(items):
            y = 258 + i * 72
            s += lines_box(x, y, 200, 54, [item], GRAY[1], GRAY[2], BODY, 13)
            if i:
                s += line(x + 100, y - 18, x + 100, y - 4, LINE)
    s += text(375, 495, "先找第一处偏离，再判断是模型、工具、数据还是策略。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig05() -> str:
    s = svg_open("Agent 评估的四个层次", "越往下越可自动检查，越往上越依赖 Judge 与人工", 430)
    layers = [
        ("结果层", "任务是否达成，环境终态是否符合预期", BLUE),
        ("轨迹层", "计划、步骤、循环、路径是否合理", TEAL),
        ("步骤层", "工具选择、参数、观察是否被正确使用", ORANGE),
        ("约束层", "安全、预算、时限、格式、引用是否遵守", PURPLE),
    ]
    for i, (title, desc, color) in enumerate(layers):
        y = 105 + i * 75
        s += rect(55, y, 640, 62, color[1], color[2], 12)
        s += rect(55, y, 118, 62, color[0], color[0], 12)
        s += text(114, y + 38, title, 16, "#ffffff", 700, "middle")
        s += text(195, y + 38, desc, 15, BODY)
    s += text(375, 414, "只看最上面一层，会用“答对了”掩盖过程风险。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig06() -> str:
    s = svg_open("安全治理：把最坏后果关进笼子", "检测会漏，所以要有权限、审批和审计兜底", 485)
    layers = [
        ("输入隔离", "外部内容标注来源，指令与数据分离", BLUE),
        ("策略校验", "参数、域名、金额、收件人白名单", TEAL),
        ("权限最小化", "只读/写分离，租户隔离，沙箱执行", ORANGE),
        ("人工审批", "删除、外发、支付、生产变更", RED),
        ("审计与止损", "全量记录、告警、Kill Switch", PURPLE),
    ]
    for i, (title, desc, color) in enumerate(layers):
        y = 105 + i * 70
        s += rect(55, y, 640, 56, color[1], color[2], 12)
        s += rect(55, y, 128, 56, color[0], color[0], 12)
        s += text(119, y + 35, title, 15, "#ffffff", 700, "middle")
        s += text(202, y + 35, desc, 15, BODY)
    s += text(375, 470, "目标不是检测所有攻击，而是让检测失败时的后果可接受。", 14, MUTED, 400, "middle")
    return s + svg_close()


def fig07() -> str:
    s = svg_open("AgentOps 平台架构", "运行时、数据、资产、质量、控制解耦", 620)
    s += box(275, 95, 200, 44, "用户 / 上游系统", GRAY[1], GRAY[2], INK, 14)
    s += box(150, 160, 450, 50, "Agent Runtime", BLUE[1], BLUE[2], BLUE[3], 17, "编排 · 上下文 · 记忆 · 预算", 11)
    s += line(375, 139, 375, 154, LINE, marker="arrow")
    mids = [
        (50, "Model Gateway", "路由 · 限流 · 缓存"),
        (280, "Tool Registry", "Schema · 权限 · 版本"),
        (510, "Policy Engine", "允许 · 拒绝 · 审批"),
    ]
    for x, title, sub in mids:
        s += box(x, 240, 190, 52, title, TEAL[1], TEAL[2], TEAL[3], 14, sub, 12)
        s += line(x + 95, 210, x + 95, 234, LINE, marker="arrow")
    s += box(275, 320, 200, 44, "Trace Collector", ORANGE[1], ORANGE[2], ORANGE[3], 14, "脱敏 · 采样 · 缓冲", 11)
    s += polyline("490,210 490,300 375,300 375,314", ORANGE[0], marker="arrow-orange")
    s += box(275, 390, 200, 44, "Event Bus", GRAY[1], GRAY[2], INK, 14, "Kafka / 消息队列", 11)
    s += line(375, 364, 375, 384, LINE, marker="arrow")
    bottoms = [
        (40, "可观测后端", "Trace · 指标 · 日志"),
        (275, "成本监控", "计量 · 预算 · 告警"),
        (510, "评估服务", "离线 · 在线 · Judge"),
    ]
    s += line(375, 434, 375, 444, LINE)
    s += line(140, 444, 610, 444, LINE)
    for x, title, sub in bottoms:
        s += box(x, 460, 200, 52, title, PURPLE[1], PURPLE[2], PURPLE[3], 14, sub, 12)
        s += line(x + 100, 444, x + 100, 454, LINE, marker="arrow")
    s += box(225, 545, 300, 44, "Dashboard / 告警 / 人工评审台", BLUE[1], BLUE[2], BLUE[3], 13)
    s += line(140, 512, 140, 528, LINE)
    s += line(375, 512, 375, 528, LINE)
    s += line(610, 512, 610, 528, LINE)
    s += line(140, 528, 610, 528, LINE)
    s += line(375, 528, 375, 539, LINE, marker="arrow")
    s += text(375, 608, "控制面：Prompt / Workflow Registry · Experiment · CI/CD · 策略与审计", 12, MUTED, 400, "middle")
    return s + svg_close()


def fig08() -> str:
    s = svg_open("落地路线：先看见，再评价，再放开", "每一阶段都要能回滚，不要跳过基础直接做自治", 350)
    phases = [
        (40, "0–1 个月", "看见", ["Trace 与关联 ID", "版本写进 Trace", "高风险工具审批"], BLUE),
        (275, "1–3 个月", "评价", ["Golden Set 与场景", "失败样本回流", "预算与 Judge"], TEAL),
        (510, "3–6 个月", "放开", ["CI/CD 门禁", "灰度与回滚", "成本 / 延迟 SLO"], ORANGE),
    ]
    for x, period, title, items, color in phases:
        s += rect(x, 105, 200, 175, color[1], color[2], 14)
        s += text(x + 100, 137, period, 15, color[3], 700, "middle")
        s += text(x + 100, 165, title, 20, INK, 700, "middle")
        for i, item in enumerate(items):
            s += text(x + 22, 200 + i * 24, "· " + item, 13, BODY)
    for x in (240, 475):
        s += line(x, 192, x + 27, 192, BLUE[0], marker="arrow-blue", width=2.4)
    s += text(375, 320, "先让行为可见，再让质量可评，最后才把权限放开。", 13, MUTED, 400, "middle")
    return s + svg_close()


def main() -> None:
    IMG_DIR.mkdir(parents=True, exist_ok=True)
    figures = {
        "fig01-demo-vs-prod.svg": fig01(),
        "fig02-agent-loop.svg": fig02(),
        "fig03-trace-tree.svg": fig03(),
        "fig04-debug-tree.svg": fig04(),
        "fig05-eval-layers.svg": fig05(),
        "fig06-security-layers.svg": fig06(),
        "fig07-platform.svg": fig07(),
        "fig08-roadmap.svg": fig08(),
    }
    for name, content in figures.items():
        path = IMG_DIR / name
        path.write_text(content, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
