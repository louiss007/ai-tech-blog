# Recursive Self-Improvement（一）：AI 真的能改进自己吗？

> 从反思、Agent 闭环到自动化研发，拆开 RSI 的真实边界
>
> 适合读者：有 LLM、Agent 或机器学习基础的技术同学

你可能见过这样的演示。

代码 Agent 生成一段程序，单元测试失败。它读报错、改代码、再跑，通过了。

客服 Agent 发现用户不满意，反思一下，换一种说法，用户接受了。

看起来很像是“AI 在改进自己”。但这两件事，离 Recursive Self-Improvement（RSI）还有距离。

这个系列想讲清楚三件事：RSI 到底是什么，当前能落地到哪一步，工程上该怎么控制风险。

第一篇先回答：为什么 RSI 重新受关注，它和普通自我修正有什么区别，一个完整的 RSI 闭环长什么样。

## 01 | 为什么现在重新受关注

三个变化同时发生。

第一，模型具备了局部自我反馈能力。生成答案后检查，推理结束后回顾，根据报错修代码，读取工具返回调整下一步。

第二，Agent 把执行变成了闭环。规划、调用工具、观察结果、更新状态，每一步都留下 Trace。改进对象从“答案”扩展到“策略”。

第三，AI 研发流程开始自动化。自动生成数据、自动评估、自动搜 Prompt、自动生成和测试代码、自动管理实验。

研究前沿也出现了一些更激进的系统：FunSearch 用 LLM 生成程序、用评估器筛选；AlphaEvolve 把代码生成与自动评估结合；Darwin Gödel Machine 让 Agent 修改自己的代码并在基准上验证；STOP 让模型生成更好的“自我改进脚手架”。

它们证明了“LLM + 评估器 + 搜索”在封闭领域能产生真实增益，但距离通用、自主、无人监管的 RSI 还很远。

## 02 | 会反思，不等于会自我改进

回到开头那两个演示。会反思、能按报错改代码，不等于系统在改进自己。

反馈的来源不同，可靠性差别很大。

| 反馈形态 | 可靠性 | 典型场景 |
| --- | --- | --- |
| 执行反馈 | 中到高 | 编译器、单测、工具返回 |
| 裁判反馈 | 中 | LLM Judge、规则评分 |
| 纯自我反思 | 低到中 | 让模型“再检查一遍” |

执行反馈相对客观：测试失败就是失败，API 报错就是报错。

纯自我反思没有新证据。模型只是在原有上下文里重新组织判断，很容易把错误答案解释得更完整，甚至把正确答案改错。

已有研究反复指出：没有外部反馈时，LLM 的自我纠正能力有限，在推理任务上甚至可能降低准确率。

所以，一个严肃的 RSI 系统，第一优先级不是“让模型反思”，而是**让反馈变得可验证**。

## 03 | RSI 的工程定义

先给一个可操作的定义：

> RSI 指一个 AI 系统分析自身任务表现，识别缺陷，生成改进方案，并应用到自身或运行环境中，从而提升后续表现；当“改进能力”本身也能被改进时，就形成递归式自我改进。

用一个简化公式表示：

```text
S(t+1) = Improve(S(t), Feedback(S(t)))
```

其中 `S(t)` 是当前系统，包含模型、Prompt、工具、记忆、Workflow、评估器等组件。

如果 `Improve` 或 `Feedback` 本身也在可修改范围内，并影响下一轮改进质量，系统就是递归的；否则只是迭代优化。

这个定义有三个必要条件：

| 条件 | 含义 | 反例 |
| --- | --- | --- |
| 闭环反馈 | 结果能回流为评估信号 | 人看几条 bad case 手改 Prompt |
| 自我指向 | 改动作用于系统自身 | 只优化外部文档，不改系统 |
| 递归 | 改进能力也进入改进对象 | 人定搜索空间，自动跑 100 轮 |

这里最容易含糊的是“自我”的边界。

模型改自己的权重是自我改进；Agent 改自己的记忆、工具策略和编排图也是；平台改自己的 Prompt 搜索器、归因器和评估器，同样是。

讨论 RSI 前必须先说明系统边界，否则“它到底改了什么”无法审计。

另外，“改进”要以任务分布上的表现衡量，而不是单条样本。

一条失败样本改对了，不叫改进；同类任务稳定提升，且没有引入回归，才叫改进。

## 04 | 弱 RSI、中 RSI、强 RSI

按改进对象的深度，可以分三档：

| 层级 | 改什么 | 当前状态 |
| --- | --- | --- |
| 弱 RSI | Prompt、RAG、工具、Workflow | 生产可用 |
| 中 RSI | 数据闭环、SFT/DPO、Agent 架构 | 早期生产/试点 |
| 强 RSI | 核心模型能力、下一代架构 | 研究前沿 |

当前工程实践主要集中在弱 RSI。

少数团队在数据闭环和 Agent 架构搜索上进入中 RSI。强 RSI 仍在沙箱、固定基准和人类监督下运行。

有两个误读要避免。

第一，弱 RSI 不等于低风险。一个能自动改生产 Prompt 和工具权限的系统，如果缺少门禁，照样能出事故。

第二，强 RSI 不等于递归。由人设定目标、AI 执行实验的系统，可能是强改进但不递归；只改 Prompt 优化器的系统，可能是弱改进但递归。

真正需要警惕的是“强目标 + 闭环 + 弱监督”的组合。

![从反思到 RSI 的四个层级](images/fig01-rsi-spectrum.png)

*图 1：从任务内反思到递归改进，越往下改动越持久，治理要求越高。*

## 05 | 它和 Fine-tuning、RL、AutoML 有什么区别

这些概念经常被混在一起。它们确实有重叠，RSI 可以把它们当组件。

区别不在“用了什么算法”，而在闭环是否闭合、改进对象是否包含自身、改进能力是否进入回路。

| 概念 | 核心区别 | 与 RSI 的关系 |
| --- | --- | --- |
| Fine-tuning | 用数据改模型权重 | 可以是参数级执行器 |
| RL | 用奖励优化策略 | 可优化策略或奖励模型 |
| AutoML | 搜模型、超参、架构 | 自动化搜索，不一定自我指向 |
| Self-Training | 用自身预测扩数据 | 一种参数级自改进 |
| Reflection | 在上下文里自我批评 | 任务内弱改进组件 |
| Agent Learning | 从经验改策略/记忆 | 提供 Trace 和改进目标 |
| RSI | 改进系统自身及改进能力 | 包住以上组件的治理闭环 |

一句话总结：

> RSI 不是一个单独算法，而是一类由反馈、评估、优化和再部署组成的闭环系统。

很多被称为 RSI 的系统，其实只是“带自动搜索的迭代优化”：目标、搜索空间、评估集和发布规则都是人定的。

把它们叫“自动化改进系统”更准确。只有当系统开始改自己的搜索策略、归因器、评估器或代码时，才进入严格意义上的递归讨论。

## 06 | 一个完整的 RSI 闭环

一个可落地的 RSI 循环，至少包含七步：

> 任务执行 → Trace 记录 → 评估 → 失败归因 → 生成提案 → 验证 → 灰度/回滚

| 阶段 | 关键产物 | 常见失败 |
| --- | --- | --- |
| 任务执行 | 输出、工具调用 | 任务不代表真实分布 |
| Trace | 步骤、错误、成本 | 记录不全，无法归因 |
| 评估 | 分数、失败标签 | 评估器有偏 |
| 归因 | 根因、证据 | 把评估误判当模型问题 |
| 提案 | 结构化 diff | 改动太大、无法解释 |
| 验证 | 回归、安全报告 | 只在评估集上有效 |
| 部署 | 灰度、监控、回滚 | 没有回滚或审计 |

![RSI 的七步闭环](images/fig02-rsi-loop.png)

*图 2：七步闭环与三条回流。*

这个图看起来是线性的，实际会有多条回流：

- 评估发现评估器不可信，先校准评估集；
- 归因发现证据不足，先补 Trace 或人工复盘；
- 验证发现候选只对某类样本有效，退回更窄的改动；
- 上线后发现回归，自动回滚，并把样本加入下一轮评估。

工程上最重要的是：**每一段回流都有触发条件、责任人和上限**。

没有上限的回路不是 RSI，是失控的自动化。

## 07 | 第一篇小结

这一篇讲了三个结论：

1. 会反思不等于会自我改进，可信的反馈源才是起点。
2. RSI 的关键不是“多跑几轮”，而是改进能力是否进入回路。
3. 当前能落地的主要是弱 RSI，强 RSI 仍是研究前沿。

下一篇讲具体路径：Prompt、RAG、Agent Workflow、代码 Agent、数据闭环和 AutoML，分别怎么改、怎么验证。

*下一篇：六条可落地的自我改进路径。*

---

## 参考文献

以下文献是本文观点与方法的主要来源，也可作为延伸阅读；未在正文逐条标注引用。为便于公众号阅读，仅保留作者、标题、发表信息与 arXiv 编号。

1. Good, I. J. Speculations Concerning the First Ultraintelligent Machine. Advances in Computers, 1965.
2. Schmidhuber, J. Gödel Machines: Fully Self-Referential Optimal Universal Self-Improvers. Artificial General Intelligence, 2007. arXiv:cs/0309048.
3. Zelikman, E., Wu, Y., Mu, J., et al. STaR: Bootstrapping Reasoning With Reasoning. NeurIPS 2022. arXiv:2203.14465.
4. Madaan, A., Tandon, N., Gupta, P., et al. Self-Refine: Iterative Refinement with Self-Feedback. NeurIPS 2023. arXiv:2303.17651.
5. Shinn, N., Cassano, F., Gopinath, A., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023. arXiv:2303.11366.
6. Yao, S., Zhao, J., Yu, D., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
7. Huang, J., Chen, X., Mishra, S., et al. Large Language Models Cannot Self-Correct Reasoning Yet. ICLR 2024. arXiv:2310.01798.
8. Kamoi, R., Zhang, Y., Zhang, N., et al. When Can LLMs Actually Correct Their Own Mistakes? A Critical Survey of Self-Correction. TACL 2024. arXiv:2406.01297.
9. Zelikman, E., Huang, Q., Poesia, G., et al. Self-Taught Optimizer (STOP): Recursively Self-Improving Code Generation. arXiv:2310.02304.
10. Zhang, J., Hu, S., Lu, C., et al. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv:2505.22954.
11. Romera-Paredes, B., Barekatain, M., Novikov, A., et al. Mathematical Discoveries from Program Search with Large Language Models. Nature, 2024.
12. Novikov, A., Vũ, N., Eisenberger, M., et al. AlphaEvolve: A Gemini-Powered Coding Agent for Designing Advanced Algorithms. Google DeepMind Technical Report, 2025.
