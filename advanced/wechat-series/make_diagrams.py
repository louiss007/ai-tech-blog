#!/usr/bin/env python3
"""Generate the 9 diagrams for the post-training comparison article.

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
GREEN = ("#16a34a", "#f0fdf4", "#bbf7d0", "#166534")


def esc(value: str) -> str:
    return html.escape(value, quote=False)


def text(x, y, value, size=14, color=BODY, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
        f'font-weight="{weight}" text-anchor="{anchor}">{esc(value)}</text>'
    )


def rect(x, y, w, h, fill, stroke=None, rx=10, dash=False):
    stroke_attr = f' stroke="{stroke}"' if stroke else ""
    dash_attr = ' stroke-dasharray="6 4"' if dash else ""
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}"{stroke_attr}{dash_attr}/>'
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
    {text(width / 2, 42, title, 24, INK, 700, "middle")}
    {text(width / 2, 68, subtitle, 13, MUTED, 400, "middle")}
"""


def footer(note, y):
    return f"""    {text(375, y, note, 12, MUTED, 400, "middle")}
  </g>
</svg>
"""


def card(x, y, w, h, title, lines, color, title_size=16, body_size=12, gap=18):
    out = [rect(x, y, w, h, color[1], color[2], 14)]
    out.append(rect(x, y, w, 6, color[0], None, 3))
    out.append(text(x + 15, y + 33, title, title_size, color[3], 700))
    for i, item in enumerate(lines):
        out.append(text(x + 15, y + 53 + i * gap, item, body_size, BODY))
    return "".join(out)


def pill(x, y, w, h, label, color, size=13):
    return (
        rect(x, y, w, h, color[1], color[2], h // 2)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


def small_box(x, y, w, h, label, color, size=12):
    return (
        rect(x, y, w, h, color[1], color[2], 8)
        + text(x + w / 2, y + h / 2 + 5, label, size, color[3], 600, "middle")
    )


# ---------------------------------------------------------------- figures
def fig01():
    w, h = 750, 486
    out = [header(w, h, "后训练全景：模型后训练与 Agent 后训练",
                  "同属后训练；一个优化单轮回答质量，一个优化交互行动策略")]
    out.append(small_box(255, 96, 240, 44, "预训练基座模型 Base LLM", GRAY, 14))
    out.append(polyline("375,142 375,158 195,158 195,174", BLUE[0], 2, marker="arrow-blue"))
    out.append(polyline("375,142 375,158 555,158 555,174", PURPLE[0], 2, marker="arrow-purple"))

    # left: model post-training
    out.append(rect(30, 176, 330, 196, BLUE[1], BLUE[2], 14))
    out.append(rect(30, 176, 330, 6, BLUE[0], None, 3))
    out.append(text(48, 208, "模型后训练（Model Post-Training）", 15, BLUE[3], 700))
    out.append(pill(48, 224, 294, 32, "SFT 指令微调", BLUE, 13))
    out.append(pill(48, 262, 294, 32, "偏好优化 DPO / RLHF / RLAIF", BLUE, 13))
    out.append(pill(48, 300, 294, 32, "可验证奖励 RLVR / 拒绝采样", BLUE, 13))
    out.append(text(48, 354, "静态样本：prompt → response / 偏好对", 12, BODY))

    # right: agent post-training
    out.append(rect(390, 176, 330, 196, PURPLE[1], PURPLE[2], 14))
    out.append(rect(390, 176, 330, 6, PURPLE[0], None, 3))
    out.append(text(408, 208, "Agent 后训练（Agentic Post-Training）", 15, PURPLE[3], 700))
    out.append(pill(408, 224, 294, 32, "轨迹 SFT / 行为克隆", PURPLE, 13))
    out.append(pill(408, 262, 294, 32, "轨迹筛选 / 拒绝采样", PURPLE, 13))
    out.append(pill(408, 300, 294, 32, "Agentic RL（环境在环）", PURPLE, 13))
    out.append(text(408, 354, "交互样本：环境实例 + 轨迹 + 奖励", 12, BODY))

    out.append(rect(30, 392, 690, 46, GRAY[1], GRAY[2], 12))
    out.append(text(375, 421, "常见路线：模型后训练打底 → Agent 轨迹 SFT → Agentic RL 在线优化", 13, GRAY[3], 700, "middle"))
    out.append(footer("边界不是绝对的：Agent 后训练也会用 SFT，模型后训练也会用 RL", 466))
    return "".join(out)


def fig02():
    w, h = 750, 456
    out = [header(w, h, "问题建模：一次函数求值 vs 交互式决策",
                  "模型后训练学 P(y|x)；Agent 后训练学 π(a_t | h_t) 并承担环境后果")]

    # left
    out.append(rect(30, 92, 330, 300, BLUE[1], BLUE[2], 14))
    out.append(rect(30, 92, 330, 6, BLUE[0], None, 3))
    out.append(text(48, 126, "模型后训练：静态条件生成", 15, BLUE[3], 700))
    out.append(small_box(55, 150, 112, 42, "输入 x：prompt", BLUE, 12))
    out.append(line(169, 171, 197, 171, LINE, 2, marker="arrow"))
    out.append(small_box(199, 150, 140, 42, "模型 πθ(y|x)", BLUE, 13))
    out.append(line(269, 194, 269, 222, LINE, 2, marker="arrow"))
    out.append(small_box(199, 224, 140, 42, "输出 y", TEAL, 13))
    out.append(line(199, 245, 112, 245, LINE, 2, marker="arrow"))
    out.append(small_box(55, 224, 56, 42, "r(x,y)", ORANGE, 11))
    out.append(text(48, 304, "奖励来自单次输出的结果：", 12, BODY, 600))
    out.append(text(48, 324, "规则验证器 / 单测 / 偏好裁判", 12, BODY))
    out.append(text(48, 356, "max E[r(x,y)] − β·KL(π ‖ π_ref)", 12, BLUE[3], 600))
    out.append(text(48, 378, "上下文固定；样本彼此独立", 12, MUTED))

    # right
    out.append(rect(390, 92, 330, 300, PURPLE[1], PURPLE[2], 14))
    out.append(rect(390, 92, 330, 6, PURPLE[0], None, 3))
    out.append(text(408, 126, "Agent 后训练：带状态的交互策略", 15, PURPLE[3], 700))
    out.append(small_box(408, 148, 142, 44, "策略 πθ(a_t | h_t)", PURPLE, 13))
    out.append(line(552, 170, 578, 170, PURPLE[0], 2, marker="arrow-purple"))
    out.append(small_box(580, 148, 122, 44, "动作 a_t", ORANGE, 13))
    out.append(text(632, 214, "工具调用 / 代码", 11, MUTED, 400, "end"))
    out.append(line(641, 194, 641, 222, ORANGE[0], 2, marker="arrow-orange"))
    out.append(small_box(568, 224, 134, 50, "环境 / 工具 / 用户", GRAY, 12))
    out.append(line(566, 249, 552, 249, GRAY[0], 2, marker="arrow"))
    out.append(small_box(408, 224, 142, 50, "观测 o_{t+1} + 状态", TEAL, 12))
    out.append(line(479, 222, 479, 196, TEAL[0], 2, marker="arrow-teal"))
    out.append(text(490, 214, "更新 h_t", 11, TEAL[3], 600))
    out.append(rect(408, 292, 294, 40, ORANGE[1], ORANGE[2], 10))
    out.append(text(555, 317, "轨迹奖励 R(τ)：结果 + 过程 − 成本", 12, ORANGE[3], 600, "middle"))
    out.append(text(408, 358, "max E_τ [ R(τ) − β·KL ]", 12, PURPLE[3], 600))
    out.append(text(408, 378, "状态部分可观测；上下文随交互增长", 12, MUTED))
    out.append(footer("关键差别：动作会改变外部状态，后续观测依赖前面的动作，奖励常延迟到轨迹结束", 434))
    return "".join(out)


def fig03():
    w, h = 750, 492
    out = [header(w, h, "样本形态：静态样本 vs 环境实例 + 轨迹 + 奖励",
                  "模型样本可离线复制；Agent 样本必须绑定一个可重置、可执行的环境")]
    # left
    out.append(rect(30, 96, 325, 300, BLUE[1], BLUE[2], 14))
    out.append(rect(30, 96, 325, 6, BLUE[0], None, 3))
    out.append(text(46, 130, "模型后训练样本", 16, BLUE[3], 700))
    out.append(rect(46, 146, 293, 138, "#ffffff", GRAY[2], 10))
    code_lines = [
        '{',
        '  "prompt": "题目 / 上下文",',
        '  "response": "答案 / 补丁 / 推理",',
        '  "label": "chosen | rejected",',
        '  "reward": 1.0',
        '}',
    ]
    for i, ln in enumerate(code_lines):
        out.append(text(60, 170 + i * 20, ln, 12, GRAY[3]))
    out.append(text(46, 314, "三种常见形态：", 13, INK, 700))
    out.append(text(46, 338, "SFT：(x, y)；偏好：(x, y+, y−)", 12, BODY))
    out.append(text(46, 362, "RLVR：(x, verifier) 不给参考答案", 12, BODY))

    # right
    out.append(rect(395, 96, 325, 300, PURPLE[1], PURPLE[2], 14))
    out.append(rect(395, 96, 325, 6, PURPLE[0], None, 3))
    out.append(text(411, 130, "Agent 后训练样本", 16, PURPLE[3], 700))
    blocks = [
        ("① 环境实例", "镜像/提交 · 工具白名单 · 重置脚本", TEAL),
        ("② 轨迹 τ", "user → tool_call → observation → …", BLUE),
        ("③ 奖励 R(τ)", "结果 + 过程 + 成本 − 违规", ORANGE),
    ]
    for i, (title, note, color) in enumerate(blocks):
        y = 146 + i * 58
        out.append(rect(411, y, 293, 48, color[1], color[2], 10))
        out.append(text(425, y + 20, title, 13, color[3], 700))
        out.append(text(425, y + 39, note, 11, BODY))
    out.append(text(411, 334, "一条样本 = env_id + messages + reward", 12, GRAY[3]))
    out.append(text(411, 358, "观测 token 通常不计 loss，只监督助手动作", 12, BODY))

    out.append(rect(30, 412, 690, 42, GRAY[1], GRAY[2], 12))
    out.append(text(375, 439, "模型样本重“标注质量”；Agent 样本重“环境可复现 + 轨迹可验证”", 13, GRAY[3], 700, "middle"))
    out.append(footer("Agent 单条样本更贵、更长，但可通过环境重置反复采样与筛选", 478))
    return "".join(out)


def fig04():
    w, h = 750, 506
    out = [header(w, h, "训练链路：离线数据管线 vs 环境在环的异步闭环",
                  "前者瓶颈在数据质量；后者瓶颈在环境吞吐、可复现性与奖励可靠性")]

    out.append(text(30, 104, "模型后训练（离线为主）", 15, BLUE[3], 700))
    steps = [
        ("① 采集与清洗", "PR / 问答 / 草稿"),
        ("② 去重 / 去污", "仓库级 / 时间级"),
        ("③ 构造样本", "SFT / 偏好 / RL"),
        ("④ 离线验证", "单测 / 规则 / 裁判"),
        ("⑤ 训练", "SFT / DPO / RLVR"),
    ]
    xs = [30, 162, 294, 426, 558]
    for i, ((title, note), x) in enumerate(zip(steps, xs)):
        color = BLUE if i < 4 else TEAL
        out.append(rect(x, 118, 122, 58, color[1], color[2], 10))
        out.append(text(x + 61, 142, title, 12, color[3], 700, "middle"))
        out.append(text(x + 61, 162, note, 11, BODY, 400, "middle"))
        if i < 4:
            out.append(line(x + 124, 147, x + 130, 147, LINE, 2, marker="arrow"))
    out.append(text(30, 204, "可复制、可回放；样本边际成本低；失败通常能离线定位", 12, MUTED))
    out.append(line(30, 224, 720, 224, GRAY[2], 1.5, dashed=True))

    out.append(text(30, 254, "Agent 后训练（环境在环，常为半在线）", 15, PURPLE[3], 700))
    row = [
        ("任务与环境注册", "版本 / 镜像 / 重置", TEAL),
        ("环境池", "沙箱 / 模拟器 / 用户", TEAL),
        ("异步 Rollout", "采样整条轨迹", BLUE),
        ("奖励与校验", "结果验证 / 去作弊", ORANGE),
    ]
    rxs = [30, 205, 380, 555]
    for i, ((title, note, color), x) in enumerate(zip(row, rxs)):
        out.append(rect(x, 272, 160, 62, color[1], color[2], 10))
        out.append(text(x + 80, 298, title, 13, color[3], 700, "middle"))
        out.append(text(x + 80, 319, note, 11, BODY, 400, "middle"))
        if i < 3:
            out.append(line(x + 162, 303, x + 173, 303, LINE, 2, marker="arrow"))
    out.append(line(635, 336, 635, 362, ORANGE[0], 2, marker="arrow-orange"))
    out.append(rect(475, 364, 240, 56, PURPLE[1], PURPLE[2], 10))
    out.append(text(595, 388, "轨迹过滤 → 训练", 13, PURPLE[3], 700, "middle"))
    out.append(text(595, 408, "轨迹 SFT / Agentic RL", 11, BODY, 400, "middle"))
    out.append(polyline("475,392 105,392 105,336", PURPLE[0], 2, marker="arrow-purple"))
    out.append(text(290, 384, "权重更新 + 失败任务回流 / 课程更新", 11, PURPLE[3], 600, "middle"))
    out.append(footer("Agent 链路每轮都可能重跑环境；吞吐、隔离、版本一致性和奖励验证是关键工程约束", 488))
    return "".join(out)


def fig05():
    w, h = 750, 540
    out = [header(w, h, "选型矩阵：交互深度 × 反馈可验证性",
                  "先问任务是否要改变外部状态，再问成败能否自动判定")]
    out.append(text(100, 100, "↑ 反馈客观：可执行验证（单测 / 环境状态 / 规则）", 12, BLUE[3], 600))
    # quadrant boxes
    out.append(card(100, 112, 281, 156, "模型后训练 · RLVR / 拒绝采样",
                    ["数学、代码、结构化输出", "一次生成，规则或单测验证", "样本便宜，适合大规模扩量"], BLUE, 14, 12))
    out.append(card(397, 112, 283, 156, "Agent 后训练 · 环境奖励 RL",
                    ["SWE Agent、搜索、API 事务", "多轮动作，结果由环境状态验证", "奖励客观，但环境与采样成本高"], PURPLE, 14, 12))
    out.append(card(100, 285, 281, 157, "模型后训练 · SFT + 偏好优化",
                    ["写作、风格、安全对齐、问答", "人 / 模型偏好作为奖励", "重视数据质量与去偏，不依赖环境"], TEAL, 14, 12))
    out.append(card(397, 285, 283, 157, "Agent SFT / 轨迹蒸馏 + 过程奖励",
                    ["多轮客服、研究助手、弱验证任务", "先模仿专家轨迹，慎用在线 RL", "需人工抽检 + LLM Judge + 护栏"], ORANGE, 14, 12))
    out.append(line(390, 112, 390, 442, GRAY[2], 1.5, dashed=True))
    out.append(line(100, 274, 680, 274, GRAY[2], 1.5, dashed=True))
    out.append(text(100, 464, "↓ 反馈主观：偏好 / LLM Judge（弱验证）", 12, ORANGE[3], 600))
    out.append(text(100, 492, "单轮 / 无状态", 13, INK, 700))
    out.append(text(680, 492, "多轮 / 有状态 / 工具交互", 13, INK, 700, "end"))
    out.append(footer("左上与左下优先模型后训练；右上最匹配 Agent 后训练；右下先用轨迹 SFT 打底", 524))
    return "".join(out)


def fig06():
    w, h = 750, 430
    out = [header(w, h, "混合路线：先打底、再交互、后在线",
                  "两种范式不是二选一；大规模 Agent 模型通常走分段式后训练流水线")]
    cards = [
        ("① 模型后训练", ["SFT + 偏好 + RLVR", "推理 / 指令遵循", "工具调用格式 / 安全"], BLUE),
        ("② Agent 轨迹 SFT", ["老师 / 专家轨迹", "工具协议与流程", "基本的错误处理"], TEAL),
        ("③ Agentic RL", ["环境在环 rollout", "结果导向的规划", "纠错与长程执行"], PURPLE),
        ("④ 持续改进", ["上线轨迹回流", "失败模式分析", "刷新数据与环境"], ORANGE),
    ]
    for i, (title, lines, color) in enumerate(cards):
        x = 30 + i * 178
        out.append(card(x, 104, 164, 142, title, lines, color, 14, 11, 20))
        if i < 3:
            out.append(line(x + 165, 175, x + 175, 175, LINE, 2, marker="arrow"))
    out.append(rect(30, 266, 690, 64, GRAY[1], GRAY[2], 12))
    out.append(text(48, 294, "评估门禁：任务成功率 / pass^k / 步数与成本 / 安全违规", 13, GRAY[3], 700))
    out.append(text(48, 316, "跳过 ① 直接 ③ 往往格式与推理不稳；只做 ② 不做 ③ 遇到分布外状态难以恢复", 11, BODY))
    out.append(rect(30, 344, 690, 40, TEAL[1], TEAL[2], 10))
    out.append(text(375, 370, "权重轨迹：模型能力 → 工具协议 → 交互策略 → 持续数据飞轮", 13, TEAL[3], 700, "middle"))
    out.append(footer("先让模型“会答题”，再让它“会办事”；环境反馈用于打磨交互策略", 410))
    return "".join(out)


def fig07():
    w, h = 750, 510
    out = [header(w, h, "Case 1：单轮代码修复模型的样本构建",
                  "从真实 PR 出发，经可执行验证后拆成 SFT / 偏好 / RLVR 三类样本")]
    row = [
        ("① 采集", ["issue + base commit", "+ gold patch + tests"], BLUE),
        ("② 合规与去重", ["许可证 / 隐私扫描", "仓库级去重与去污"], BLUE),
        ("③ 沙箱验证", ["应用 gold patch", "跑 F2P 与 P2P"], TEAL),
        ("④ 分层与打分", ["难度 / 质量 / flaky", "过滤并检查泄漏"], TEAL),
    ]
    xs = [30, 199, 368, 537]
    for i, ((title, lines, color), x) in enumerate(zip(row, xs)):
        out.append(card(x, 98, 160, 78, title, lines, color, 14, 11, 18))
        if i < 3:
            out.append(line(x + 162, 137, x + 167, 137, LINE, 2, marker="arrow"))
    out.append(text(30, 208, "⑤ 三路转换", 14, BLUE[3], 700))
    out.append(polyline("617,176 617,194 611,194", LINE, 2))
    out.append(line(137, 194, 611, 194, LINE, 2))
    for cx in (137, 374, 611):
        out.append(line(cx, 194, cx, 218, LINE, 2, marker="arrow"))

    items = [
        ("SFT 样本", ["prompt：issue + 上下文", "response：分析 + diff", "loss 只算 assistant", "规模：万级（示意）"], BLUE),
        ("偏好对 DPO", ["chosen：通过测试的补丁", "rejected：失败但合理", "同题配对、控制长度", "规模：数万对（示意）"], PURPLE),
        ("RLVR 提示", ["只有题面 + 验证器", "不给参考答案", "奖励：F2P / P2P + 格式", "规模：数千题（示意）"], ORANGE),
    ]
    for i, (title, lines, color) in enumerate(items):
        x = 30 + i * 237
        out.append(card(x, 222, 216, 148, title, lines, color, 15, 12, 22))
    out.append(rect(30, 392, 690, 46, GRAY[1], GRAY[2], 12))
    out.append(text(48, 420, "⑥ 配比与封存：按仓库与时间切分 train / dev / test，manifest 固化版本与哈希", 12, GRAY[3], 600))
    out.append(footer("要点：验证器先于样本；没有可执行验证不过 RLVR；偏好对要“错得可信”", 490))
    return "".join(out)


def fig08():
    w, h = 750, 548
    out = [header(w, h, "Case 2：仓库级 SWE Agent 的样本构建",
                  "样本 = 环境实例 + 多轮轨迹 + 奖励；先能重置复现，再谈训练")]
    row1 = [
        ("① 任务挖掘", ["issue + PR + 测试", "校验 F2P / P2P"], BLUE),
        ("② 环境构建", ["镜像 / 提交固定", "reset / 离线 / 超时"], TEAL),
        ("③ 任务与工具", ["工具 schema、预算", "成功判据、安全策略"], BLUE),
        ("④ 轨迹采集", ["教师模型 / 专家", "同题多条 rollout"], PURPLE),
    ]
    xs = [30, 199, 368, 537]
    for i, ((title, lines, color), x) in enumerate(zip(row1, xs)):
        out.append(card(x, 98, 160, 78, title, lines, color, 14, 11, 18))
        if i < 3:
            out.append(line(x + 162, 137, x + 167, 137, LINE, 2, marker="arrow"))
    # snake down to second row (right-to-left)
    out.append(line(617, 176, 617, 218, PURPLE[0], 2, marker="arrow-purple"))
    row2 = [
        (537, "⑤ 校验与去作弊", ["工具调用合法", "禁改测试 / 查答案"], TEAL),
        (368, "⑥ 奖励标注", ["结果 + 过程", "− 成本 − 违规"], ORANGE),
        (199, "⑦ SFT 转换", ["mask 观测 token", "保留助手动作"], PURPLE),
        (30, "⑧ RL 环境注册", ["env_id + 奖励函数", "可重置、可并行"], PURPLE),
    ]
    for i, (x, title, lines, color) in enumerate(row2):
        out.append(card(x, 222, 160, 78, title, lines, color, 14, 11, 18))
        if i < 3:
            out.append(line(x - 2, 261, x - 7, 261, LINE, 2, marker="arrow"))
    out.append(rect(30, 318, 690, 78, PURPLE[1], PURPLE[2], 12))
    out.append(text(48, 346, "训练侧两路输出", 13, PURPLE[3], 700))
    out.append(text(48, 368, "轨迹 SFT：完整 messages，仅 assistant token 计 loss（含工具调用 JSON）", 12, BODY))
    out.append(text(48, 388, "Agentic RL：按 env_id 重置采样多条轨迹，用结果奖励做组内比较 / 策略更新", 12, BODY))
    out.append(rect(30, 412, 690, 58, GRAY[1], GRAY[2], 12))
    out.append(text(48, 436, "⑨ 版本化与刷新：镜像 digest、测试哈希、仓库 / 时间切分", 12, GRAY[3], 700))
    out.append(text(48, 458, "上线失败轨迹回流 → 重新校验与标注 → 补进轨迹采集与 RL 环境池", 12, BODY))
    out.append(footer("与 Case 1 的差别：样本不是“一对文本”，而是“可重置环境 + 轨迹 + 奖励明细”", 528))
    return "".join(out)


def fig09():
    w, h = 750, 480
    out = [header(w, h, "两种样本构建范式一页对照",
                  "同样是后训练数据，样本单位、验证方式和工程约束完全不同")]
    x0, y0 = 30, 94
    cols = [130, 280, 280]
    head = ["维度", "模型后训练", "Agent 后训练"]
    out.append(rect(x0, y0, 690, 40, GRAY[3], None, 10))
    cx = x0
    for i, label in enumerate(head):
        out.append(text(cx + 14, y0 + 26, label, 13, "#ffffff", 700))
        cx += cols[i]
    rows = [
        ("样本单位", "prompt → response / 偏好对", "环境实例 + 轨迹 + 奖励"),
        ("关键字段", "messages、label、reward", "env_id、轨迹、工具调用、奖励明细"),
        ("验证方式", "单测 / 规则 / 偏好裁判", "环境终态 + 过程分 − 违规"),
        ("生产成本", "低-中，可批量复制", "高，需环境重置与执行"),
        ("复现性", "高，离线可重放", "中-低，受环境漂移影响"),
        ("更新节奏", "按版本批量刷新", "小步快跑，持续回流"),
        ("主要风险", "分布外、奖励作弊", "稀疏奖励、作弊、安全违规"),
    ]
    for ri, row in enumerate(rows):
        y = y0 + 40 + ri * 44
        fill = "#ffffff" if ri % 2 == 0 else GRAY[1]
        out.append(rect(x0, y, 690, 44, fill, GRAY[2], 0))
        cx = x0
        for ci, cell in enumerate(row):
            color = GRAY[3] if ci == 0 else BODY
            weight = 700 if ci == 0 else 400
            out.append(text(cx + 14, y + 27, cell, 12, color, weight))
            cx += cols[ci]
    out.append(footer("没有更高级的范式，只有更匹配的反馈结构", 458))
    return "".join(out)


FIGURES = [fig01, fig02, fig03, fig04, fig05, fig06, fig07, fig08, fig09]
NAMES = [
    "fig01-overview",
    "fig02-modeling",
    "fig03-data-shape",
    "fig04-pipeline",
    "fig05-selection",
    "fig06-hybrid",
    "fig07-case-model",
    "fig08-case-agent",
    "fig09-compare",
]


def main() -> None:
    IMG_DIR.mkdir(exist_ok=True)
    for name, fn in zip(NAMES, FIGURES):
        svg = fn()
        path = IMG_DIR / f"{name}.svg"
        path.write_text(svg, encoding="utf-8")
        print(f"wrote {path.name}")


if __name__ == "__main__":
    main()
