<!--
公众号发布备注（转换后不会显示）：
本文是「大语言模型 Agent 技术详解」连载第 4 篇。
建议封面文案：Agent 详解（四）/ 架构、伪代码与十个坑
正文含 2 张配图。
-->

# 大语言模型 Agent 技术详解（四）：工程架构、核心循环与十个坑

> 把 Agent 当一个分布式系统来设计，而不是一段更长的提示词

前三篇讲了原理、模块和工作模式。这一篇进入工程实现：系统怎么分层、循环怎么写、最容易在哪里翻车。

## 01 | 五层架构

一个可落地的 Agent 系统，按职责可以分成五层。

| 层 | 职责 | 关键设计点 |
| --- | --- | --- |
| 接入层 | 请求入口 | 流式返回、可中断、展示中间步骤 |
| 会话层 | 上下文与状态 | 系统提示、任务状态、近期消息分层 |
| 编排层 | 控制执行循环 | 状态机、预算、重试、checkpoint |
| 能力层 | 工具与数据 | 工具注册表、记忆、知识库、沙箱 |
| 支撑层 | 权限、Trace、评估 | 横向贯穿所有层 |

一个容易做错的地方，是把 Agent 逻辑写进 Controller。编排逻辑一旦和业务接口耦合，就无法复用、无法单独测试、无法接入评估。

正确做法是把 Agent 运行时做成独立服务，接口层只负责协议转换。

![LLM Agent 系统工程架构](../images/fig06-architecture.png)

*图 6：五层架构——编排层掌握控制权，能力层提供动作，支撑层保证可控。*

## 02 | 一次请求的数据流

用户请求进来后，大致经过这样一条链路：

身份识别 → 会话加载 → 上下文构建 → 目标理解 → 任务规划 → 选择工具 → 权限与参数校验 → 执行工具 → 观察结果 → 更新状态 → 反思校验 → 继续或收尾 → 生成响应。

三个设计点值得单独强调。

第一，上下文构建是每轮都做的，不是只在入口做一次。模型每轮看到的上下文，应该随任务进度变化。

第二，记忆写入可以异步，但任务状态更新必须同步且持久化。否则进程一挂，任务就丢了。

第三，Trace 和成本记录要异步且不丢。建议先写消息队列再落库。

## 03 | 技术栈怎么选

| 层次 | 可选方案 | 选型建议 |
| --- | --- | --- |
| LLM | GPT、Claude、Gemini、Qwen | 按工具调用、结构化输出、成本评估，至少两家可切换 |
| Agent 框架 | LangGraph、LlamaIndex、AutoGen | 原型用框架，生产建议自研运行时 |
| 向量库 | Milvus、Qdrant、pgvector | 已有 PG 先用 pgvector |
| 消息队列 | Kafka、RabbitMQ、Redis | 长任务异步，轻量场景 Redis 够用 |
| 观测 | OpenTelemetry、Langfuse | Trace 标准化，再叠业务维度 |
| 部署 | Docker、K8s、Serverless | 长任务用 Job，短交互用常驻服务 |

框架的价值在快速验证，生产系统的价值在可控。编排状态、权限、Trace、预算这四件事，应该掌握在自己手里。

## 04 | 核心循环

下面是一段 Python 风格伪代码，省略了具体 SDK 调用，重点看控制流。

```python
MAX_STEPS = 20
state = init(goal, user)

goal, limits = understand_goal(user)
plan = plan_tasks(goal, limits, tools)

while state.step < MAX_STEPS:
    state.step += 1
    ctx = build_context(state)
    action = decide(ctx, state, tools)

    if action.kind == "finish":
        if done(state):
            break
        continue

    if action.kind == "ask_human":
        return suspend(state, action.q)

    tool = tools.get(action.name)
    if not valid(tool, action.args):
        obs = error("INVALID_ARGS")
    elif not allowed(state.user, tool):
        obs = error("DENIED")
    else:
        obs = run(tool, action.args)

    state.obs.append(obs)
    update_state(state, obs)
    update_memory(state, obs)

    if need_check(state, obs):
        if reflect(state).replan:
            plan = plan_tasks(
                goal, limits, tools, state
            )

    if over_budget(state):
        break

return final_answer(state)
```

这段代码有五个关键点。

第一，目标和计划分离。目标不应该在执行中被改写，计划可以改。

第二，工具在规划阶段就按权限过滤。只把用户有权使用的工具交给模型，比“模型选了再拒绝”更安全，也更省 token。

第三，完成判据独立于模型。模型说完成是一回事，判据满足是另一回事。

第四，高风险工具走审批分支。注意是“挂起”而不是“拒绝”，状态要持久化，审批通过后从断点恢复。

第五，预算耗尽不是崩溃，而是降级。带着已有证据生成一份标注了缺口的部分报告。

## 05 | 十个最容易翻车的地方

| 问题 | 根因 | 首要对策 |
| --- | --- | --- |
| 规划不可控 | 模型不懂真实环境 | 计划可编辑、补完成判据 |
| 参数错误 | 语义到结构易错 | schema 收紧、运行时校验 |
| 错误累积 | 多步串联放大误差 | 关键节点校验、缩短链路 |
| 无限循环 | 缺硬终止条件 | 四重预算、重复检测 |
| 幻觉决策 | 倾向生成而非承认不知道 | 强制取证、引用可溯源 |
| 成本失控 | 步数与上下文不可预测 | 模型分级、压缩、缓存 |
| 记忆污染 | 推断被当成事实存储 | 来源标注、TTL、租户隔离 |
| 权限风险 | 真实系统有真实后果 | 最小权限、审批、沙箱 |
| 结果不可复现 | 采样随机、外部状态变化 | 记录版本、提示词与快照 |
| 难以评估 | 任务开放、路径多样 | 黄金集、轨迹指标、回归 |

## 06 | 三个值得深挖的问题

**错误累积。**

如果每一步的成功率是 95%，十步串联后的整体成功率约为 0.95 的十次方，也就是六成左右。

这也是为什么要缩短链路、并行化独立子任务、在关键节点做校验。不要等到最后一步才发现前面某一步错了。

**无限循环。**

常见形态有三种：同一工具同参数被反复调用；A 到 B 再回 A 的振荡；每次重规划都新增步骤。

对策是四重预算：步数、时间、token、金额。再加重复检测和状态指纹。硬限制写在代码里，不要写在提示词里。

**参数错误。**

这是最高频的失败类型，需要三层防御：

- 生成层：schema、示例、低温度。
- 校验层：类型、必填、枚举、业务规则、权限。
- 执行层：参数化查询、最小权限账号、数据库自身约束。

不要指望第一层做到 100%，校验层必须能拦住它并给出可读的错误。

![执行循环的控制流](../images/fig07-control-flow.png)

*图 7：主链路之外，校验失败、高风险、完成、超限各有明确出口。*

*下一篇是最后一篇：安全与权限、评估指标、典型场景、未来趋势，以及给工程团队的落地建议。*

---

## 参考文献

以下文献是本文观点的主要来源，也可作为延伸阅读；未在正文中逐条标注引用。为便于公众号阅读，仅保留 arXiv 编号与发表信息，未附外链。

1. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
2. Wei, J., et al. Chain-of-Thought Prompting Elicits Reasoning in Large Language Models. NeurIPS 2022. arXiv:2201.11903.
3. Wang, L., et al. Plan-and-Solve Prompting: Improving Zero-Shot Chain-of-Thought Reasoning by Large Language Models. ACL 2023. arXiv:2305.04091.
4. Xu, S., et al. ReWOO: Decoupling Reasoning from Observations for Efficient Augmented Language Models. arXiv:2305.18323, 2023.
5. Kim, S., et al. An LLM Compiler for Parallel Function Calling. ICML 2024. arXiv:2312.04511.
6. Shinn, N., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023. arXiv:2303.11366.
7. Anthropic. Model Context Protocol. 2024.
