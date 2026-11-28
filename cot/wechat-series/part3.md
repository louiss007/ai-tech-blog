# 思维链（三）：推理阶段，别只会说“一步一步思考”

> Zero-shot、Few-shot、Self-Consistency、ToT、PoT 与工具增强

同一个模型，换一种推理策略，准确率、延迟和成本可能差一个量级。

这一篇讲推理阶段怎么用 CoT。核心原则只有一句：**按任务难度分配推理预算，不要默认全开。**

## 01 | Zero-shot CoT：一句话的边界

Zero-shot CoT 最简单：在问题后加一句“请一步一步思考”。

它适合模型已经具备较强推理能力、任务需要多步推导、但没有现成示例的场景。

优点是零样本、低成本、易接入。Kojima 等人（2022）报告过它在多步算术任务上的提升。

但它不是通用算法，更像一个分布触发器：

- 对提示措辞敏感，换一种说法效果可能差很多。
- 小模型可能生成“看起来像步骤”的废话。
- 简单任务会增加延迟，收益接近零。

工程上应该在自己的评估集上验证，而不是因为论文有效就默认开启。

如果模型在训练中从未见过分步解答，单靠一句提示也很难凭空创造推理能力。

## 02 | Few-shot CoT：示例比数量重要

Few-shot CoT 给模型几个带推理步骤的示例，让它模仿格式和推理方式。

关键点不是“给多少”，而是“给得准不准”：

- 3 到 5 个高质量示例，通常比 20 个粗糙示例更好。
- 示例的步骤分隔符、答案标记、语言风格要一致。
- 示例要和任务同分布，数学题配数学示例。
- 示例顺序会影响输出，标签分布要平衡。
- 可以从示例库按相似度检索，而不是固定一套。

它适合格式相对固定、但问题难度较高的任务。代价是占用上下文，示例还可能引入偏差。

示例也不是越多越好：示例太长会挤占上下文，示例太相似会让模型过拟合模板。

## 03 | Self-Consistency：多采样，再投票

Self-Consistency 对同一个问题采样多条推理链，再对最终答案投票。

基本流程是：采样 K 条 → 抽取答案 → 归一化 → 分组投票 → 选最高票。

下面是一段压缩后的伪代码：

```python
# 1. 采样 K 条独立思维链
def self_consistency(q, k=8):
  samples = []
  for _ in range(k):
    samples.append(cot(q))

  # 2. 按答案分组
  groups = group_by_answer(samples)

  # 3. 验证器优先，票数次之
  best = rank(groups, verifier)[0]

  # 4. 票数不足则弃权
  if best.votes < 3:
    return abstain()

  # 5. 只给用户摘要
  return {
    "answer": best.answer,
    "confidence": best.votes / k,
    "explanation": sum(best.trace),
    "trace_id": log(samples),
  }
```

这段代码的重点不是投票，而是围绕投票的工程约束：

- **温度不能为 0。** 否则 K 条轨迹几乎相同，投票没有意义。
- **答案抽取要结构化。** 用 `<answer>` 标记，比从自然语言里正则抽取可靠。
- **归一化决定投票是否有效。** `0.5`、`1/2`、`50%` 是否等价，要看题目语义。
- **验证器不是 Ground Truth。** 无法验证时返回 `None`，不要当成 `False`。
- **票数不足要弃权。** 两条样本里一条正确就输出，是生产事故的常见来源。

投票是启发式，不是概率校准。模型可能一致地错；验证器可靠时，先验证再投票更稳。

成本是 K 倍。工程上要设置预算、超时和早停；如果前几条已经高度一致，可以提前结束。

K 也不是越大越好。收益会饱和，成本线性上升；先画准确率-成本曲线，再定 K。

## 04 | Tree-of-Thought：把推理变成搜索

Tree-of-Thought 把推理过程看成一棵搜索树。

每个节点是一个中间状态，模型提出候选下一步，评估器打分，搜索算法决定扩展、剪枝或回溯。

它适合规划、谜题、组合搜索这类“答案空间可搜索、中间状态可评估”的任务。

优点是能探索多条路径，支持回溯；缺点是工程复杂、成本高，评估器质量决定上限。

评估器错了，会剪掉正确路径。分支因子和深度一上来，成本还会爆炸。

所以 ToT 不适合作为默认策略，先用 CoT + Self-Consistency 确认瓶颈在搜索，再考虑它。

## 05 | Program-of-Thought：把计算交给程序

Program-of-Thought 让模型生成可执行程序，把计算交给 Python、SQL 或符号系统。

它适合数学计算、数据分析、统计汇总，以及需要精确算术和字符串处理的任务。

优点是计算精确、程序可测试、推理和计算分离。模型负责形式化，解释器负责执行。

局限也很明显：

- 需要沙箱，安全和资源隔离是硬要求。
- 模型可能形式化错问题：代码跑通，但算的不是题目要的。
- 代码可能报错、超时、依赖不存在的库。
- 执行错误要反馈给模型修复，增加轮次。

工程上要做“执行—观察—修复”闭环，并限制时间、内存、网络和文件系统权限。

代码跑通不等于题意正确。需要输入输出断言、边界测试和人工抽检。

## 06 | Tool-Augmented CoT：边想边查

工具增强 CoT 在推理过程中调用搜索、计算器、数据库、代码执行器或内部 API。

模型每一步判断是否需要工具、调用什么、参数怎么填，再把工具结果作为新观察继续推理。

ReAct 的 Thought / Action / Observation 循环是典型结构。

工程上要控制四件事：

- **工具选择**：不要为了调用而调用。
- **参数校验**：schema、类型、范围、权限都要检查。
- **结果注入**：工具返回内容是不可信数据，可能包含恶意指令。
- **错误恢复**：超时、报错、空结果时，能重试、换工具或降级。

工具返回内容可能包含注入指令，要当作不可信数据；写入类工具要幂等，重试要有上限。

工具调用把 CoT 从“文本推理”变成“有副作用的行动”。一旦有副作用，安全边界就从输出内容扩展到系统权限。

## 07 | Hidden CoT：内部推理，外部简洁

Hidden CoT 指模型内部使用推理，但对用户只输出结论和简要解释；Answer-only 更极端，只给答案。

它适合生产环境的普通问答、高风险领域，以及用户只关心结论的场景。

优点是输出简洁、降低泄露风险、减少用户被错误中间步骤误导。

缺点是用户无法自行检查推理，系统要承担更多验证责任；出问题时，必须依赖内部 trace 排查。

工程上要把“内部推理”和“用户解释”分开：内部保留完整 trace，用户只看到经过安全过滤和事实核对的摘要。

隐藏 CoT 不是安全边界。模型仍然可能被攻击；还需要输入输出过滤、权限控制和审计。

## 08 | 策略对比与预算路由

![推理策略：从便宜到昂贵](images/fig03-inference-strategies.png)

*图 3：从直接回答到工具增强，成本、复杂度和适用场景逐级上升。*

| 策略 | 适合场景 | 主要代价 |
| --- | --- | --- |
| Direct Answer | 简单问答、分类、抽取 | 多步任务容易错 |
| Zero-shot CoT | 中等难度推理、快速验证 | 对提示敏感 |
| Few-shot CoT | 格式固定的复杂任务 | 占上下文、示例有偏 |
| Self-Consistency | 数学、逻辑、可验证任务 | K 倍成本 |
| Tree-of-Thought | 规划、谜题、组合搜索 | 工程复杂、成本高 |
| Program-of-Thought | 数学计算、数据分析 | 需要沙箱 |
| Tool-Augmented | 知识问答、实时数据、Agent | 延迟、权限、注入风险 |
| Hidden CoT | 生产问答、高风险场景 | 不透明、审计难 |

一个实用的预算路由：

| 请求难度 | 建议策略 | 控制点 |
| --- | --- | --- |
| 简单 | Direct Answer | 置信度低时升级 |
| 中等 | Zero-shot / Few-shot CoT | 答案格式校验 |
| 困难 | CoT + 验证器 / Self-Consistency | 预算上限、超时降级 |
| 极难 | ToT / 工具增强 / Agent | 循环控制、权限、人工兜底 |

路由本身也可能错。要有兜底：轻量策略失败或置信度低时，升级到更重的策略；同时监控升级率和单位成功成本。

实际落地可以按这个顺序：

1. 先直接回答，测基线。
2. 加 CoT，看准确率和成本。
3. 答案可验证，就加验证器。
4. 仍不稳定，再上 Self-Consistency。
5. 需要多路径探索，才考虑 ToT。
6. 需要外部数据或动作，才上工具。

原则是：先用便宜的手段确认瓶颈，再增加复杂度。

下一篇讲生产环境：为什么完整 CoT 不能直接给用户看，以及怎么评估、怎么架构。

## 参考文献

1. Kojima, T., et al. Large Language Models are Zero-Shot Reasoners. NeurIPS 2022. arXiv:2205.11916.
2. Wang, X., et al. Self-Consistency Improves Chain of Thought Reasoning in Language Models. ICLR 2023. arXiv:2203.11171.
3. Yao, S., et al. Tree of Thoughts: Deliberate Problem Solving with Large Language Models. NeurIPS 2023. arXiv:2305.10601.
4. Chen, W., et al. Program of Thoughts Prompting: Disentangling Computation from Reasoning for Numerical Reasoning Tasks. TMLR 2023. arXiv:2211.12588.
5. Gao, L., et al. PAL: Program-aided Language Models. ICML 2023. arXiv:2211.10435.
6. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
7. Wang, X., Zhou, D. Chain-of-Thought Reasoning Without Prompting. NeurIPS 2024. arXiv:2402.13717.
