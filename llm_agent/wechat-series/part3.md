<!--
公众号发布备注（转换后不会显示）：
本文是「大语言模型 Agent 技术详解」连载第 3 篇。
建议封面文案：Agent 详解（三）/ 四种模式，一次完整执行
正文含 2 张配图。
-->

# 大语言模型 Agent 技术详解（三）：四种工作模式与一次完整执行

> 同样是“规划 + 工具 + 观察”，控制流不同，成本和可控性完全不同

上一篇拆了七个模块，回答的是“它由什么组成”。这一篇回答“这些模块怎么串起来跑”。

## 01 | ReAct：边推理边行动

ReAct 的核心是让模型在每一步交替进行推理和行动，并用行动的结果修正推理。

```text
Thought: 下一步做什么
Action: 调用工具 + 参数
Observation: 工具返回
→ 回到 Thought
```

它适合探索型任务：下一步做什么，取决于上一步看到了什么。

问题也很明显：容易短视，只盯着下一步；步数偏多；对工具结果依赖强，一次错误结果可能带偏后续所有判断。

## 02 | Plan-and-Execute：先规划后执行

Planner 负责拆，Executor 负责做，Replanner 负责按结果修正。

计划可以建模成 DAG：无依赖的任务并行，有依赖的任务串行，汇聚型任务等所有前置完成。

它适合步骤可预判、需要审计的任务，比如报告生成、代码迁移、合规检查。全局视野好，token 也更省，因为执行器每次只看当前子任务。

缺点是初始计划可能不准确，尤其是探索型任务；需要额外的重规划机制，否则会一条路走到黑。

## 03 | Multi-Agent：角色分工

把任务分给多个角色化 Agent：Planner 拆解，Researcher 检索，Coder 写代码，Reviewer 审查，Coordinator 汇总。

角色专精和上下文隔离是它的价值。但隐性成本很高：每个 Agent 都有自己的提示词和上下文，总消耗往往是单 Agent 的数倍；不同 Agent 可能得出矛盾结论；一个错误会在多个 Agent 之间来回传递。

一个实用判断：如果你没法用一句话说清“哪个 Agent 负责哪一段、交接物是什么”，那就还不该上 Multi-Agent。

## 04 | Human-in-the-loop：关键节点让人决策

在关键节点引入人工审批、补充信息或纠偏，而不是让人全程参与或全程不参与。

适合高风险、不可逆的动作：转账、发布、删除、改配置。也适合信息不完整、需要人补充背景的任务。

设计要点：审批点要少而准；展示动作、参数、影响和依据；允许人改参数而不只是通过或拒绝；设置超时默认策略，不能无限挂起。

## 05 | 四种模式怎么选

| 模式 | 适合场景 | 主要代价 |
| --- | --- | --- |
| ReAct | 探索型、工具调用密集 | 路径不稳、步数偏多 |
| Plan-and-Execute | 流程长、步骤可预判 | 初始计划容易失真 |
| Multi-Agent | 异构子任务、多视角 | 成本高、难调试 |
| HITL | 高风险、强合规 | 延迟与人力成本 |

生产系统通常是组合：用 Plan-and-Execute 定骨架，用 ReAct 执行子任务，在高风险动作前插入 HITL。只有在任务确实需要异构角色时，才用 Multi-Agent。

![四种典型工作模式](../images/fig04-patterns.png)

*图 4：四种模式的控制流差异——灵活性、成本与可控性此消彼长。*

## 06 | 和 Chatbot、RAG、Workflow 的区别

| 系统 | 核心目标 | 主要边界 |
| --- | --- | --- |
| Chatbot | 交互与问答 | 不承担执行责任 |
| RAG | 知识增强 | 一次问答，没有行动 |
| Workflow | 确定性流程编排 | 路径固定，不灵活 |
| Agent | 目标驱动的任务执行 | 成本与不确定性高 |

选型上有一条经验法则：

能用一个固定 Workflow 解决的，不要用 Agent。确定性的东西交给代码，成本和可靠性都更好。

只需要“答得准”的，用 RAG 就够，不必引入执行循环。

只有在路径无法预先枚举、需要根据中间结果调整时，才引入 Agent。

最稳的生产形态往往是 Workflow 骨架加 Agent 节点：关键路径由 Workflow 保证，不确定环节交给 Agent。

## 07 | 一次真实任务怎么跑

用户输入：

> 请帮我比较 LangChain、LlamaIndex 和 AutoGen，判断哪个更适合构建企业内部知识库问答系统，并输出技术选型报告。

一个可执行的流程可以归成七个阶段：

| 阶段 | 做什么 | 主要工具 |
| --- | --- | --- |
| 理解 | 提取目标、约束、待确认项 | LLM |
| 计划 | 任务 DAG、完成判据、重试策略 | Planner |
| 检索 | 生成查询、搜索、抓取、解析 | 搜索、浏览器、解析器 |
| 抽取 | 结构化事实、交叉验证 | 抽取器、规则校验 |
| 对比 | 对比矩阵、中间结论 | LLM、规则校验 |
| 补检 | 缺口清单、追加检索 | Reflection、搜索 |
| 交付 | 报告、引用、不确定性说明 | 模板、文件写入 |

这里有三个容易被低估的难点。

第一，约束是隐含的。“企业内部知识库”意味着私有化部署、数据不出域、权限体系集成，这些都要显式写进约束，否则评估会跑偏。

第二，事实必须带来源。没有出处的抽取结果无法交叉验证，也无法在报告里引用。报告里的每个关键结论都应该能点回某个观察记录。

第三，补检必须有上限。Agent 很容易陷入“永远觉得信息不够”，花掉五到十倍预算。达到上限就带着缺口交付，并在报告里标注。

![技术选型报告的 Agent 执行流程](../images/fig05-execution-flow.png)

*图 5：15 个步骤归并为 7 个阶段；发现缺口会回退到检索阶段。*

*下一篇进入工程实现：五层架构、核心循环伪代码，以及最容易翻车的十个地方。*

---

## 参考文献

以下文献是本文观点的主要来源，也可作为延伸阅读；未在正文中逐条标注引用。为便于公众号阅读，仅保留 arXiv 编号与发表信息，未附外链。

1. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
2. Wang, L., et al. Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models. ACL 2023. arXiv:2305.04091.
3. Shinn, N., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023. arXiv:2303.11366.
4. Wu, Q., et al. AutoGen: Enabling Next-Gen LLM Applications via Multi-Agent Conversation. arXiv:2308.08155, 2023.
5. Hong, S., et al. MetaGPT: Meta Programming for A Multi-Agent Collaborative Framework. ICLR 2024. arXiv:2308.00352.
6. Xu, S., et al. ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models. arXiv:2305.18323, 2023.
7. Kim, S., et al. An LLM Compiler for Parallel Function Calling. ICML 2024. arXiv:2312.04511.
