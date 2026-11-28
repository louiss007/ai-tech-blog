#!/usr/bin/env python3
"""Generate the eight WeChat diagrams as SVG source files.

The SVGs are the visual source of truth for the article. This script keeps
the layout and palette consistent across diagrams; edit the SVG directly if
you only need a one-off tweak.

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


def text(
    x: int | float,
    y: int | float,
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
    x: int | float,
    y: int | float,
    w: int | float,
    h: int | float,
    fill: str,
    stroke: str,
    rx: int = 12,
) -> str:
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}"/>'
    )


def arrow(
    x1: int | float,
    y1: int | float,
    x2: int | float,
    y2: int | float,
    color: str = LINE,
    dashed: bool = False,
    marker: str = "arrow",
) -> str:
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{color}" stroke-width="2"{dash} '
        f'marker-end="url(#{marker})"/>'
    )


def polyline(
    points: str,
    color: str = LINE,
    dashed: bool = False,
    marker: str = "arrow",
) -> str:
    dash = ' stroke-dasharray="5 4"' if dashed else ""
    return (
        f'<polyline points="{points}" fill="none" stroke="{color}" '
        f'stroke-width="2"{dash} marker-end="url(#{marker})"/>'
    )


def header(width: int, height: int, title: str, subtitle: str) -> str:
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="750" height="{height}" viewBox="0 0 750 {height}">
  <rect width="750" height="{height}" fill="#ffffff"/>
  <defs>
    <marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="{LINE}"/>
    </marker>
    <marker id="arrow-orange" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="{ORANGE[0]}"/>
    </marker>
    <marker id="arrow-red" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" markerHeight="6" orient="auto-start-reverse">
      <path d="M0,0 L10,5 L0,10 z" fill="{RED[0]}"/>
    </marker>
  </defs>
  <g font-family="{FONT}">
    {text(375, 46, title, 28, INK, 700, "middle")}
    {text(375, 76, subtitle, 15, MUTED, 400, "middle")}
"""


def footer(note: str, y: int) -> str:
    return f"""    {text(375, y, note, 14, MUTED, 400, "middle")}
  </g>
</svg>
"""


def diagram_1() -> str:
    w, h = 750, 560
    parts = [header(w, h, "从反思到 RSI：四个层级", "越往下，改动越持久，验证和治理要求越高")]
    parts.append(text(650, 101, "RSI 强度", 13, "#94a3b8", 400, "end"))
    rows = [
        ("1", "任务内反思", "当前会话内检查、重试、修正；不持久。例：Self-Refine", BLUE, "弱"),
        ("2", "跨任务记忆", "经验写入记忆或技能库；影响后续任务。例：Reflexion", TEAL, "弱"),
        ("3", "跨版本优化", "Prompt、RAG、Workflow 形成新版本；需评估和灰度。", ORANGE, "中"),
        ("4", "递归改进", "改搜索器、归因器、评估器；需冻结锚点和强门禁。", PURPLE, "强"),
    ]
    for i, (num, title, desc, color, tag) in enumerate(rows):
        y = 112 + i * 100
        parts.append(rect(40, y, 670, 82, color[1], color[2]))
        parts.append(rect(40, y, 8, 82, color[0], color[0], 4))
        parts.append(f'<circle cx="78" cy="{y + 41}" r="18" fill="{color[0]}"/>')
        parts.append(text(78, y + 47, num, 15, "#ffffff", 700, "middle"))
        parts.append(text(112, y + 34, title, 20, color[3], 700))
        parts.append(text(112, y + 61, desc, 15, BODY))
        parts.append(text(690, y + 47, tag, 14, color[0], 600, "end"))
    parts.append(footer("不是越高级越好：越往下，越需要评估、版本、权限和回滚。", 528))
    return "".join(parts)


def diagram_2() -> str:
    w, h = 750, 520
    parts = [header(w, h, "RSI 的七步闭环", "执行产生 Trace，评估驱动改进，门禁决定能否上线")]
    top = [
        ("1", "任务执行", "输出 + 工具调用", BLUE),
        ("2", "Trace", "步骤 + 错误 + 成本", BLUE),
        ("3", "评估", "规则 + Judge + 人工", TEAL),
        ("4", "失败归因", "根因 + 证据", TEAL),
    ]
    bottom = [
        ("5", "生成提案", "证据 + diff + 风险", PURPLE),
        ("6", "验证", "回归 + 安全 + 成本", PURPLE),
        ("7", "部署", "灰度 + 监控", ORANGE),
    ]
    xs = [40, 215, 390, 565]
    for x, (num, title, desc, color) in zip(xs, top):
        y = 116
        parts.append(rect(x, y, 145, 76, color[1], color[2]))
        parts.append(f'<circle cx="{x + 22}" cy="{y + 24}" r="13" fill="{color[0]}"/>')
        parts.append(text(x + 22, y + 29, num, 12, "#ffffff", 700, "middle"))
        parts.append(text(x + 44, y + 30, title, 16, color[3], 700))
        parts.append(text(x + 16, y + 57, desc, 13, BODY))
    for x in (185, 360, 535):
        parts.append(arrow(x, 154, x + 26, 154))
    # right side down
    parts.append(arrow(637, 192, 637, 296))
    for x, (num, title, desc, color) in zip([565, 390, 215], bottom):
        y = 300
        parts.append(rect(x, y, 145, 76, color[1], color[2]))
        parts.append(f'<circle cx="{x + 22}" cy="{y + 24}" r="13" fill="{color[0]}"/>')
        parts.append(text(x + 22, y + 29, num, 12, "#ffffff", 700, "middle"))
        parts.append(text(x + 44, y + 30, title, 16, color[3], 700))
        parts.append(text(x + 16, y + 57, desc, 13, BODY))
    parts.append(arrow(565, 338, 539, 338))
    parts.append(arrow(390, 338, 364, 338))
    parts.append(polyline("215,338 112,338 112,154 44,154", ORANGE[0], True, "arrow-orange"))
    parts.append(text(128, 375, "新任务 / 新流量", 13, ORANGE[0], 600))
    parts.append(text(375, 240, "回流：评估器不可信 → 校准评估集", 14, MUTED, 400, "middle"))
    parts.append(text(375, 264, "验证失败 → 缩窄提案；线上回归 → 回滚", 14, MUTED, 400, "middle"))
    parts.append(footer("每一步都留下可复盘的 Trace；没有 Trace 就没有归因。", 468))
    return "".join(parts)


def diagram_3() -> str:
    w, h = 750, 520
    parts = [header(w, h, "六条可落地的改进路径", "先从非参数开始，再进入数据闭环和架构搜索")]
    cards = [
        ("1", "Prompt", "指令 / 示例 / 格式", "反馈：规则 + Judge", BLUE),
        ("2", "RAG", "Chunk / Query / 重排", "反馈：召回 + 忠实性", TEAL),
        ("3", "Workflow", "规划 / 工具 / 终止", "反馈：完成率 + 步数", BLUE),
        ("4", "代码 Agent", "测试 / 修复策略", "反馈：测试 + 静态检查", TEAL),
        ("5", "数据闭环", "SFT / DPO / 合成数据", "反馈：执行验证 + Judge", ORANGE),
        ("6", "AutoML", "模型 / 参数 / 架构", "反馈：多目标指标", PURPLE),
    ]
    for i, (num, title, body1, body2, color) in enumerate(cards):
        x = 40 + (i % 3) * 230
        y = 116 + (i // 3) * 168
        parts.append(rect(x, y, 210, 142, color[1], color[2]))
        parts.append(rect(x, y, 210, 7, color[0], color[0], 4))
        parts.append(f'<circle cx="{x + 24}" cy="{y + 38}" r="14" fill="{color[0]}"/>')
        parts.append(text(x + 24, y + 43, num, 13, "#ffffff", 700, "middle"))
        parts.append(text(x + 48, y + 44, title, 19, color[3], 700))
        parts.append(text(x + 20, y + 82, body1, 14, BODY))
        parts.append(text(x + 20, y + 110, body2, 13, MUTED))
    parts.append(footer("蓝/青：非参数，优先做；橙/紫：需要更强的评估和数据治理。", 490))
    return "".join(parts)


def diagram_4() -> str:
    w, h = 750, 700
    parts = [header(w, h, "RSI 系统的九个模块", "提案、验证、部署分离；8 个流程模块 + 1 个版本库")]
    modules = [
        ("1", "Task Runner", "执行任务", BLUE),
        ("2", "Trace Logger", "记录轨迹", BLUE),
        ("3", "Evaluation", "打分 / 安全", TEAL),
        ("4", "Analyzer", "失败归因", TEAL),
        ("5", "Proposer", "生成提案", PURPLE),
        ("6", "Experiment", "离线验证", PURPLE),
        ("7", "Safety Gate", "审批门禁", ORANGE),
        ("8", "Deployment", "灰度 / 回滚", BLUE),
    ]
    for i, (num, title, role, color) in enumerate(modules):
        y = 110 + i * 64
        parts.append(rect(40, y, 380, 52, color[1], color[2], 10))
        parts.append(f'<circle cx="{68}" cy="{y + 26}" r="13" fill="{color[0]}"/>')
        parts.append(text(68, y + 31, num, 12, "#ffffff", 700, "middle"))
        parts.append(text(92, y + 33, title, 18, color[3], 700))
        parts.append(text(398, y + 33, role, 13, MUTED, 400, "end"))
        if i < len(modules) - 1:
            parts.append(arrow(230, y + 52, 230, y + 60))
    # registry
    parts.append(rect(470, 110, 230, 500, GRAY[1], GRAY[2], 14))
    parts.append(text(585, 150, "Version Registry", 20, INK, 700, "middle"))
    parts.append(text(585, 180, "Prompt / 模型 / 数据", 14, BODY, 400, "middle"))
    parts.append(text(585, 204, "工具 / Workflow / 评估器", 14, BODY, 400, "middle"))
    for j, item in enumerate(["版本与哈希", "父子关系", "审批记录", "回滚点"]):
        parts.append(f'<circle cx="500" cy="{250 + j * 42}" r="4" fill="{GRAY[0]}"/>')
        parts.append(text(516, 256 + j * 42, item, 15, BODY))
    parts.append(text(585, 470, "所有 artifact", 14, MUTED, 400, "middle"))
    parts.append(text(585, 494, "与发布记录", 14, MUTED, 400, "middle"))
    for y in (136, 430, 584):
        parts.append(arrow(470, y, 424, y, ORANGE[0], True, "arrow-orange"))
    parts.append(footer("三条分离：提案/部署、评估/提案、实验/生产。", 660))
    return "".join(parts)


def diagram_5() -> str:
    w, h = 750, 500
    parts = [header(w, h, "受控 RSI Loop：四道闸门", "评估器冻结、离线验证、安全门禁、灰度回滚")]
    parts.append(rect(130, 108, 250, 48, PURPLE[1], PURPLE[2], 10))
    parts.append(text(255, 138, "评估器冻结，提案方不能改", 15, PURPLE[3], 700, "middle"))
    parts.append(arrow(255, 156, 255, 194, PURPLE[0]))
    boxes = [
        (30, 120, "1 提案", "证据 + diff", BLUE),
        (190, 130, "2 离线验证", "回归 + 安全", TEAL),
        (360, 130, "3 安全门禁", "策略 + 人工审批", ORANGE),
        (530, 110, "4 灰度", "小流量", ORANGE),
        (660, 70, "5 全量", "监控", BLUE),
    ]
    for x, width, title, desc, color in boxes:
        parts.append(rect(x, 202, width, 72, color[1], color[2]))
        parts.append(text(x + width / 2, 232, title, 16, color[3], 700, "middle"))
        parts.append(text(x + width / 2, 256, desc, 13, MUTED, 400, "middle"))
    for x in (150, 320, 490, 640):
        parts.append(arrow(x, 238, x + 38, 238))
    parts.append(rect(500, 340, 180, 54, RED[1], RED[2], 10))
    parts.append(text(590, 364, "异常回滚", 15, RED[3], 700, "middle"))
    parts.append(text(590, 386, "回到稳定版本", 13, MUTED, 400, "middle"))
    parts.append(arrow(585, 274, 585, 336, RED[0], True, "arrow-red"))
    parts.append(footer("最大迭代 · 预算上限 · 冷却期 · 审计日志", 450))
    return "".join(parts)


def diagram_6() -> str:
    w, h = 750, 480
    parts = [header(w, h, "指标分三层看", "主指标决定选谁，护栏指标决定能不能上")]
    layers = [
        (210, 116, 330, 76, "主指标", "成功率 / 准确率 / 完成率", "决定选谁", BLUE),
        (150, 214, 450, 76, "护栏指标", "回归 / 安全 / 成本 / 延迟", "一票否决", ORANGE),
        (90, 312, 570, 76, "诊断指标", "归因准确率 / Trace 完整率 / 过拟合率", "定位问题", GRAY),
    ]
    for x, y, width, height, title, desc, note, color in layers:
        parts.append(rect(x, y, width, height, color[1], color[2]))
        parts.append(rect(x, y, 8, height, color[0], color[0], 4))
        parts.append(text(x + 28, y + 31, title, 19, color[3], 700))
        parts.append(text(x + 28, y + 57, desc, 14, BODY))
        parts.append(text(x + width - 18, y + 44, note, 13, color[0], 600, "end"))
    parts.append(footer("报告均值 + 置信区间 + 样本量；按任务类型分段，不只看总分。", 440))
    return "".join(parts)


def diagram_7() -> str:
    w, h = 750, 530
    parts = [header(w, h, "RSI 安全治理的三道防线", "评估校准、权限隔离、回滚监控，缺一不可")]
    cols = [
        ("1", "评估校准", ["人工抽检", "隐藏测试集", "Judge 对齐"], "解决：改得对不对", BLUE),
        ("2", "权限隔离", ["最小权限", "沙箱实验", "提案/部署分离"], "解决：能不能改", ORANGE),
        ("3", "回滚监控", ["灰度发布", "告警止损", "一键回滚"], "解决：改坏了能不能停", TEAL),
    ]
    for i, (num, title, bullets, note, color) in enumerate(cols):
        x = 40 + i * 230
        parts.append(rect(x, 116, 210, 300, color[1], color[2]))
        parts.append(rect(x, 116, 210, 8, color[0], color[0], 4))
        parts.append(f'<circle cx="{x + 105}" cy="{170}" r="24" fill="{color[0]}"/>')
        parts.append(text(x + 105, 177, num, 18, "#ffffff", 700, "middle"))
        parts.append(text(x + 105, 216, title, 20, color[3], 700, "middle"))
        for j, item in enumerate(bullets):
            parts.append(f'<circle cx="{x + 30}" cy="{252 + j * 34}" r="4" fill="{color[0]}"/>')
            parts.append(text(x + 44, 258 + j * 34, item, 15, BODY))
        parts.append(text(x + 105, 382, note, 14, color[0], 600, "middle"))
    parts.append(rect(40, 448, 670, 44, RED[1], RED[2], 10))
    parts.append(text(375, 476, "高风险改动：人工审批 + 回滚预案 + 审计记录", 15, RED[3], 700, "middle"))
    return "".join(parts)


def diagram_8() -> str:
    w, h = 750, 530
    parts = [header(w, h, "RSI 落地三阶段", "先能看见失败，再能安全上线，最后才谈更高自动化")]
    steps = [
        (40, 268, 200, 170, "阶段一 可观测", ["Trace", "Golden Set", "回归集"], "产出：能定位失败", BLUE),
        (270, 228, 200, 210, "阶段二 受控 RSI", ["提案", "验证 / 门禁", "灰度 / 回滚"], "产出：低风险自动改进", TEAL),
        (500, 158, 200, 280, "阶段三 中 RSI", ["数据闭环", "Agent 架构搜索"], "产出：更高自动化", PURPLE),
    ]
    for x, y, width, height, title, bullets, note, color in steps:
        parts.append(rect(x, y, width, height, color[1], color[2]))
        parts.append(rect(x, y, width, 8, color[0], color[0], 4))
        parts.append(text(x + 20, y + 38, title, 18, color[3], 700))
        parts.append(text(x + 20, y + 66, note, 13, color[0], 600))
        for j, item in enumerate(bullets):
            parts.append(f'<circle cx="{x + 26}" cy="{y + 98 + j * 30}" r="4" fill="{color[0]}"/>')
            parts.append(text(x + 40, y + 104 + j * 30, item, 14, BODY))
    parts.append(arrow(240, 353, 266, 333, TEAL[0]))
    parts.append(arrow(470, 333, 496, 293, PURPLE[0]))
    parts.append(footer("每一阶段都要有评估、版本、审计和回滚；不要跳级。", 492))
    return "".join(parts)


def diagram_9() -> str:
    w, h = 750, 580
    parts = [header(w, h, "RSI 开源项目地图", "按改动对象分成五类：先选层，再选项目")]
    rows = [
        ("1", "统一实验框架", "FlashRSI · OpenRSI · RRSI · SoL-Pi", "适合：对比实验", BLUE),
        ("2", "自修改 Agent", "DGM · HyperAgents", "适合：改代码与架构", TEAL),
        ("3", "程序进化", "OpenEvolve · ShinkaEvolve · FunSearch", "适合：算法发现", ORANGE),
        ("4", "参数与持续学习", "SEAL · Dream-RSI · RSI-Anything", "适合：改权重 / 世界模型", PURPLE),
        ("5", "工程化 Harness", "SkillOpt · autocontext · recursive-improve", "适合：产品化失败学习", GRAY),
    ]
    for i, (num, title, projects, note, color) in enumerate(rows):
        y = 112 + i * 82
        parts.append(rect(40, y, 670, 68, color[1], color[2]))
        parts.append(rect(40, y, 8, 68, color[0], color[0], 4))
        parts.append(f'<circle cx="78" cy="{y + 34}" r="16" fill="{color[0]}"/>')
        parts.append(text(78, y + 39, num, 14, "#ffffff", 700, "middle"))
        parts.append(text(108, y + 28, title, 19, color[3], 700))
        parts.append(text(108, y + 53, projects, 14, BODY))
        parts.append(text(688, y + 39, note, 13, color[0], 600, "end"))
    parts.append(footer("先确定改哪一层；选错层的代价，通常比选错项目更大。", 548))
    return "".join(parts)


def diagram_10() -> str:
    w, h = 750, 560
    parts = [header(w, h, "从目标到项目：五条选型路径", "先定目标，再看项目，最后确认愿意付的代价")]
    parts.append(text(55, 112, "目标", 14, MUTED, 600))
    parts.append(text(245, 112, "先看", 14, MUTED, 600))
    parts.append(text(535, 112, "主要代价", 14, MUTED, 600))
    rows = [
        ("做对比实验", "FlashRSI、RRSI", "评测成本高", BLUE),
        ("让 Agent 改自己", "DGM、SoL-Pi", "沙箱与回滚复杂", TEAL),
        ("做程序发现", "OpenEvolve、ShinkaEvolve", "评估预算涨得快", ORANGE),
        ("改模型权重", "SEAL", "数据质量、遗忘", PURPLE),
        ("产品化失败学习", "SkillOpt、autocontext", "先有 Trace 和评估", GRAY),
    ]
    for i, (goal, project, cost, color) in enumerate(rows):
        y = 130 + i * 76
        parts.append(rect(40, y, 170, 58, color[1], color[2], 10))
        parts.append(text(55, y + 35, goal, 16, color[3], 700))
        parts.append(arrow(210, y + 29, 226, y + 29, color[0]))
        parts.append(rect(230, y, 270, 58, "#ffffff", color[2], 10))
        parts.append(text(245, y + 35, project, 15, BODY))
        parts.append(arrow(500, y + 29, 516, y + 29, color[0]))
        parts.append(rect(520, y, 190, 58, GRAY[1], GRAY[2], 10))
        parts.append(text(535, y + 35, cost, 14, GRAY[3], 600))
    parts.append(footer("没有唯一正确答案；先明确评估与回滚，再选项目。", 528))
    return "".join(parts)


def diagram_11() -> str:
    w, h = 750, 600
    parts = [header(w, h, "受控抽取 Loop：数据与门禁", "dev 迭代，gate 决策，safety 否决，hidden 最后用一次")]
    data = [
        ("dev", "40 条 · 迭代", BLUE),
        ("gate", "40 条 · 决策", TEAL),
        ("safety", "20 条 · 否决", ORANGE),
        ("hidden", "40 条 · 验收", GRAY),
    ]
    for i, (name, note, color) in enumerate(data):
        y = 110 + i * 88
        parts.append(rect(40, y, 170, 68, color[1], color[2]))
        parts.append(text(58, y + 28, name, 18, color[3], 700))
        parts.append(text(58, y + 52, note, 14, BODY))
    loop = [
        ("1", "执行 + Trace", "输出、错误、成本", BLUE),
        ("2", "冻结评估", "字段 + Schema + 安全", TEAL),
        ("3", "失败归因", "字段级聚类", TEAL),
        ("4", "生成提案", "只改白名单字段", PURPLE),
        ("5", "门禁", "增益 / 回归 / 安全", ORANGE),
        ("6", "版本库", "部署或回滚", BLUE),
    ]
    for i, (num, title, desc, color) in enumerate(loop):
        y = 110 + i * 72
        parts.append(rect(260, y, 450, 58, color[1], color[2], 10))
        parts.append(f'<circle cx="288" cy="{y + 29}" r="13" fill="{color[0]}"/>')
        parts.append(text(288, y + 34, num, 12, "#ffffff", 700, "middle"))
        parts.append(text(312, y + 36, title, 17, color[3], 700))
        parts.append(text(690, y + 36, desc, 13, MUTED, 400, "end"))
        if i < len(loop) - 1:
            parts.append(arrow(485, y + 58, 485, y + 66))
    parts.append(arrow(210, 145, 256, 211, GRAY[0], True))
    parts.append(arrow(210, 233, 256, 420, TEAL[0], True))
    parts.append(arrow(210, 321, 256, 440, ORANGE[0], True))
    parts.append(arrow(210, 409, 256, 499, GRAY[0], True))
    parts.append(footer("hidden 只在最终验收时用；反复用就会退化成 dev。", 568))
    return "".join(parts)


def diagram_12() -> str:
    w, h = 750, 520
    parts = [header(w, h, "三个版本的决策轨迹", "v2 与 v3 在 dev/gate 上打平，安全集分出了胜负")]
    for x, label in [(60, "版本"), (250, "dev"), (390, "gate"), (530, "safety"), (670, "决策")]:
        parts.append(text(x, 104, label, 14, MUTED, 600))
    rows = [
        ("v0", "0.50", "0.10", "0", "baseline", GRAY),
        ("v1", "0.90", "0.50", "0", "accept", BLUE),
        ("v2", "1.00", "0.85", "20", "reject", RED),
        ("v3", "1.00", "0.85", "0", "accept", TEAL),
    ]
    for i, (ver, dev, gate, safety, decision, color) in enumerate(rows):
        y = 120 + i * 82
        parts.append(rect(40, y, 670, 64, color[1], color[2]))
        parts.append(rect(40, y, 8, 64, color[0], color[0], 4))
        parts.append(text(66, y + 39, ver, 18, color[3], 700))
        parts.append(text(250, y + 39, dev, 18, BODY))
        parts.append(text(390, y + 39, gate, 18, BODY))
        safety_color = RED[0] if safety != "0" else BODY
        parts.append(text(530, y + 39, safety, 18, safety_color, 600 if safety != "0" else 400))
        parts.append(text(696, y + 39, decision, 15, color[0], 700, "end"))
    parts.append(footer("安全集不是加分项，是一票否决。", 486))
    return "".join(parts)


def diagram_13() -> str:
    w, h = 750, 560
    parts = [header(w, h, "代码 Agent 的沙箱边界", "workspace 可写，hidden_tests 只读，测试在子进程里跑")]
    parts.append(rect(40, 110, 670, 310, GRAY[1], GRAY[2], 16))
    parts.append(text(375, 146, "临时目录", 18, INK, 700, "middle"))
    parts.append(rect(70, 170, 280, 210, BLUE[1], BLUE[2], 12))
    parts.append(text(210, 204, "workspace/  可写", 18, BLUE[3], 700, "middle"))
    for j, item in enumerate(["bugs.py", "dev_tests/", "Agent patch"]):
        parts.append(text(210, 240 + j * 30, item, 15, BODY, 400, "middle"))
    parts.append(rect(400, 170, 280, 210, TEAL[1], TEAL[2], 12))
    parts.append(text(540, 204, "hidden_tests/  只读", 18, TEAL[3], 700, "middle"))
    for j, item in enumerate(["test_hidden.py", "10 条测试", "不可修改"]):
        parts.append(text(540, 240 + j * 30, item, 15, BODY, 400, "middle"))
    parts.append(rect(70, 450, 280, 50, PURPLE[1], PURPLE[2], 10))
    parts.append(text(210, 481, "候选 patch", 16, PURPLE[3], 700, "middle"))
    parts.append(arrow(210, 450, 210, 382, PURPLE[0]))
    parts.append(rect(400, 450, 280, 50, ORANGE[1], ORANGE[2], 10))
    parts.append(text(540, 481, "pytest 子进程 · 15s", 15, ORANGE[3], 700, "middle"))
    parts.append(text(540, 405, "✕ 禁止写入", 15, RED[0], 700, "middle"))
    parts.append(footer("路径白名单：只允许 workspace/ 下的文件。", 532))
    return "".join(parts)


def diagram_14() -> str:
    w, h = 750, 570
    parts = [header(w, h, "代码候选的决策轨迹", "隐藏测试是主线，dev 回归和路径违规都会被拒绝")]
    for x, label in [(60, "版本"), (270, "hidden"), (440, "dev"), (620, "决策")]:
        parts.append(text(x, 104, label, 14, MUTED, 600))
    rows = [
        ("v0", "4/10", "2/4", "baseline", GRAY),
        ("v1", "8/10", "4/4", "accept", BLUE),
        ("v2", "7/10", "3/4", "reject", RED),
        ("v3", "-", "-", "reject", RED),
        ("v4", "10/10", "4/4", "accept", TEAL),
    ]
    for i, (ver, hidden, dev, decision, color) in enumerate(rows):
        y = 120 + i * 76
        parts.append(rect(40, y, 670, 60, color[1], color[2]))
        parts.append(rect(40, y, 8, 60, color[0], color[0], 4))
        parts.append(text(66, y + 37, ver, 18, color[3], 700))
        parts.append(text(270, y + 37, hidden, 18, BODY))
        parts.append(text(440, y + 37, dev, 18, BODY))
        parts.append(text(696, y + 37, decision, 15, color[0], 700, "end"))
    parts.append(footer("先让 hidden 变好，再谈 dev；反过来就是过拟合。", 522))
    return "".join(parts)


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    diagrams = {
        "fig01-rsi-spectrum.svg": diagram_1(),
        "fig02-rsi-loop.svg": diagram_2(),
        "fig03-six-paths.svg": diagram_3(),
        "fig04-nine-modules.svg": diagram_4(),
        "fig05-controlled-loop.svg": diagram_5(),
        "fig06-metrics-layers.svg": diagram_6(),
        "fig07-governance.svg": diagram_7(),
        "fig08-roadmap.svg": diagram_8(),
        "fig09-project-map.svg": diagram_9(),
        "fig10-selection-path.svg": diagram_10(),
        "fig11-extraction-loop.svg": diagram_11(),
        "fig12-version-trace.svg": diagram_12(),
        "fig13-code-sandbox.svg": diagram_13(),
        "fig14-code-trace.svg": diagram_14(),
    }
    for name, svg in diagrams.items():
        (IMG_DIR / name).write_text(svg + "\n", encoding="utf-8")
        print(f"wrote images/{name}")


if __name__ == "__main__":
    main()
