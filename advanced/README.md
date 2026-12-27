# Agent 后训练与模型后训练 — 图文长文

本目录是《Agent 后训练与模型后训练：区别、优势、适用场景与样本构建实践》的技术长文与配图源文件。

## 文件说明

| 文件 | 内容 |
| --- | --- |
| `Agent后训练与模型后训练技术详解.md` | 技术长文（唯一正文源稿）：概念边界、六维对比、优势局限、选型矩阵、混合路线、两个样本构建 Case、参考文献 |
| `images/fig01–09.svg` | 9 张配图的矢量源文件，画布宽 750px |
| `images/fig01–09.png` | 2x 渲染 PNG，宽 1500px，正文引用这些文件 |
| `make_diagrams.py` | 生成 9 张 SVG（会覆盖 `images/*.svg`） |
| `render_diagrams.py` | SVG → 2x PNG（Playwright） |

## 内容结构

1. 引言：为什么区分两种后训练
2. 概念边界：模型后训练 vs Agent 后训练，五个容易混淆的边界
3. 核心区别：问题建模、数据形态、奖励监督、训练方法、工程系统、评估体系
4. 各自优势、局限与常见失败模式
5. 适用场景与选型：四问、2×2 矩阵、场景表、混合路线
6. Case 1：单轮代码修复模型的样本构建（SFT / 偏好对 / RLVR）
7. Case 2：仓库级 SWE Agent 的样本构建（环境实例 + 轨迹 + 奖励）
8. 两种样本构建范式对照
9. 结论与落地建议 + 28 条参考文献

## 配图清单

| 图 | 文件 | 内容 |
| --- | --- | --- |
| 图 1 | `images/fig01-overview.png` | 后训练全景与混合路线 |
| 图 2 | `images/fig02-modeling.png` | 静态条件生成 vs 交互式决策 |
| 图 3 | `images/fig03-data-shape.png` | 两种样本形态对比 |
| 图 4 | `images/fig04-pipeline.png` | 离线数据管线 vs 环境在环闭环 |
| 图 5 | `images/fig05-selection.png` | 交互深度 × 反馈可验证性选型矩阵 |
| 图 6 | `images/fig06-hybrid.png` | 混合路线四阶段 |
| 图 7 | `images/fig07-case-model.png` | Case 1 样本构建流水线 |
| 图 8 | `images/fig08-case-agent.png` | Case 2 样本构建流水线 |
| 图 9 | `images/fig09-compare.png` | 两种样本构建范式一页对照 |

## 重新生成配图

```bash
cd advanced
python3 make_diagrams.py     # 生成 9 张 SVG
python3 render_diagrams.py   # 输出 1500px 宽 PNG
```

依赖：`playwright`（Chromium）。优先修改 `make_diagrams.py` 或 SVG，不要直接改 PNG。
