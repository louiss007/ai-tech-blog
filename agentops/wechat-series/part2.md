# AgentOps 技术详解（二）：把 Agent 的每一次决策变成证据

> Trace、事件模型与故障排查，是可观测性的三块地基
>
> 适合读者：正在为 Agent 搭监控、排障和审计体系的团队

线上只留下一句“报告不对”。

研发重跑，结果又对了。

再跑一次，这次卡在工具超时。

这不是偶发，是 Agent 的常态：同一个输入，路径可能不同，外部世界也在变。

这一篇讲三件事：Trace 怎么记，事件怎么设计，故障怎么查。

## 01 | 日志不够，因为 Agent 不是线性服务

普通服务的日志，通常是一行一条事件：请求开始、SQL 执行、异常、请求结束。

它假设调用链是线性的，服务边界清晰，靠一个 request_id 就能串起来。

Agent 打破了这个假设。

一次任务会跨模型网关、工具服务、外部 API；两个工具可能并行；模型可能重试、反思、改计划。

日志能告诉你“调用了搜索工具”，但不能告诉你“为什么第五步选择搜索而不是查数据库”。

| 维度 | 普通日志 | Agent Trace |
| --- | --- | --- |
| 单位 | 一行文本 | Trace、Span、Event |
| 关联 | request_id 为主 | trace_id + span_id |
| 上下文 | 局部、易丢失 | 每步输入输出、版本 |
| 顺序 | 依赖时间戳 | 父子关系与事件序号 |
| 用途 | 排障 | 排障、评估、审计 |

结论很直接：Agent 需要的是结构化的执行证据，不是更多的日志。

## 02 | Trace、Span、Event 是什么

可以用分布式追踪的三层模型来组织。

Trace 是一次任务执行的完整链路，对应一个 trace_id。

Span 是一段有开始和结束的操作，比如一次模型调用、一次工具调用、一次审批等待。

Event 是时间点上的离散事件，比如 ToolFailed、MemoryWrite、HumanApprovalRequested。

Span 回答“花了多久、和谁有父子关系”，Event 回答“这一刻发生了什么”。

两者配合，才能既看清耗时结构，又看清决策节点。

![Trace、Span 与 Event 的树形结构](images/fig03-trace-tree.png)

*图 1：一次任务的 Trace 树。失败、重试、反思都应该成为可见节点。*

Trace 字段不用一上来就记全，但下面这些不建议省。

| 字段 | 作用 | 必要性 |
| --- | --- | --- |
| trace_id / task_id | 关联一次任务 | 必需 |
| span_id / parent_span_id | 还原调用树 | 必需 |
| session_id | 关联多轮会话 | 建议 |
| agent_version | 行为版本 | 必需 |
| model / prompt 版本 | 解释输出差异 | 模型步骤 |
| workflow_version | 解释路径差异 | 必需 |
| step_index / step_type | 定位第几步 | 必需 |
| input / output | 本步实际输入输出 | 必需 |
| thought_summary | 决策摘要 | 建议 |
| tool_name / tool_args | 工具身份与参数 | 工具步骤 |
| tool_result / observation | 返回什么、模型看到什么 | 工具步骤 |
| error / retry_count | 失败与重试 | 失败时 |
| token_usage / cost / latency | 成本与耗时 | 模型步骤 |
| safety_flags / policy | 安全与审批 | 有策略时 |

有两个细节很容易被忽略。

第一，model_id 不要只记别名。供应商的 latest 可能指向不同快照，事后无法判断差异来自哪里。

第二，observation 和 tool_result 可能不同。工具返回 10KB，编排器可能只把前 2KB 放进上下文。

定位“模型为什么忽略关键信息”时，要看 observation，不是只看 tool_result。

## 03 | 事件模型：把关键节点固定下来

事件名要稳定、可聚合，不要频繁改名。

事件不用一次定全，先把关键节点固定下来。

| 事件 | 何时发生 | 用来回答 |
| --- | --- | --- |
| TaskStarted | 任务进入执行 | 排队时间、来源 |
| GoalParsed | 目标解析完成 | 意图、约束对不对 |
| PlanGenerated | 计划生成或重规划 | 计划质量、路径变化 |
| ToolSelected | 模型选定工具 | 工具选得对不对 |
| ToolCalled | 发起工具调用 | 参数、幂等键 |
| ToolFailed | 工具失败 | 错误码、副作用 |
| ObservationReceived | 观察进入上下文 | 模型看到了什么 |
| ReflectionGenerated | 反思完成 | 反思是否有效 |
| HumanApproval* | 请求审批或审批完成 | 谁批准、等了多久 |
| FinalAnswerGenerated | 最终交付 | 质量、引用、格式 |
| TaskFailed | 任务终止 | 失败阶段、根因 |

工具成功、记忆读写、任务超时，也建议各留一个事件：ToolSucceeded、MemoryRead、MemoryWrite、TaskTimeout。

事件多了会不会太碎？判断标准是：这个节点是否能独立回答一个运维问题。

能，就值得记；不能，就合并。

事件要带统一的信封：schema 版本、event_id、trace_id、span_id、step_index、时间戳、actor、payload。

一个简化的事件长这样。

```json
{
  "trace_id": "tr_01J...",
  "task_id": "task_01J...",
  "step": 7,
  "event": "ToolFailed",
  "tool": "web_fetch",
  "error": "HTTP_429",
  "retry": 2,
  "cost_usd": 0.012
}
```

payload 用 Schema 约束，关键上下文直接放进去，不要让查询方 join 五张表才知道发生了什么。

## 04 | 可视化：五秒内回答各自的问题

Trace 数据量很大，可视化不是画得好看，而是让不同角色快速回答自己的问题。

- 时间线：时间花在哪，标出模型、工具、排队、重试。
- DAG：路径是什么，节点是步骤，边是依赖。
- 工具链：调了什么、顺序如何，带上参数和结果。
- 成本分布：钱花在哪，按步骤、模型、租户聚合。
- Prompt diff：输入变了还是模型变了，对比渲染后的 Prompt。

一个实用的设计，是同一任务多视图联动。

从看板点进异常任务，默认打开时间线；点某个工具 Span，右侧显示参数、结果、策略决策；点“对比”，选择另一个版本，进入 step-by-step diff。

排障路径要连贯，不要让工程师在五个系统之间复制 ID。

## 05 | 采样与隐私：全量很贵，不采会瞎

全量 Trace 的成本很高：存储、写入、查询，还有敏感数据暴露面。

但简单随机采样，最需要看的失败样本刚好会被采掉。

比较稳的组合是：

- 高风险任务全量保留；
- 失败、超时、安全拦截、人工接管全量保留；
- 成功任务按任务类型、租户、版本分层采样；
- 尾部采样补录异常任务；
- 记录采样率和采样原因。

隐私处理要尽量前移。

PII、密钥、令牌、身份证、银行卡、手机号，在 SDK 或 Collector 层就掩码或哈希。

大 payload 放对象存储，Trace 只存摘要、哈希和引用。

- 普通成功 Trace：分层采样 5%–20%，热数据保留 7–14 天。
- 失败 Trace：100% 保留，建议 90–180 天。
- 高风险工具调用：100% 保留，按审计要求 1–7 年。
- 原始网页 payload：按任务采样，保留 7–30 天。
- 审计事件：全量保留，1–7 年。

最后记住一个平台指标：Trace 完整率。

它衡量“应该记录的步骤里，实际记录了多少”。

如果只有 80%，基于 Trace 的成功率、成本、根因分析都不可信。

## 06 | 故障排查：先找第一处偏离

Agent 的错误，往往不在报错的地方。

工具返回 200，模型也正常返回，最终答案通顺，但任务是错的。

排查目标不是“找到异常日志”，而是“还原决策链路，找到第一处偏离”。

| 现象 | 常见根因 | 第一检查点 |
| --- | --- | --- |
| 答非所问 | 目标或约束没进上下文 | GoalParsed |
| 步骤缺失 | 规划漏依赖 | PlanGenerated |
| 工具选错 | 描述模糊、工具太多 | ToolSelected |
| 参数错误 | Schema 不清、模型编造 | ToolCalled |
| 工具失败 | 超时、限流、权限 | ToolFailed |
| 上下文丢失 | 截断、摘要丢信息 | 实际入模 Prompt |
| 无限循环 | 完成判据不清 | 重复工具与参数 |
| 最终幻觉 | 检索缺失、无自检 | claim 与 Observation |

定位方法可以按成本从低到高排。

第一，Trace 回放。先看目标、第一处不符、该步输入输出、后续是否放大。

第二，成功与失败对比。按语义阶段对齐，不要按 step_index 硬对齐。

第三，Prompt diff。比渲染后的 Prompt，不要只比模板。

第四，工具参数与 Observation 检查。看单位、时区、ID、截断、排序、注入。

第五，Mock 工具做消融。固定工具返回，只换模型或 Prompt，判断问题在哪一层。

第六，失败样本聚类。把很多个案变成少数根因，再决定修哪里。

![Agent 故障排查的决策树](images/fig04-debug-tree.png)

*图 2：先分“有错误码、无错误但结果错、间歇性失败”，再逐层缩小范围。*

## 07 | 失败样本回流

失败样本是 AgentOps 最有价值的资产。

没有回流，团队会在同一个坑里反复摔倒。

一个可执行的闭环是：

1. 发现：告警、反馈、抽检、Judge 低分、安全拦截。
2. 分诊：判断严重级别、影响范围、是否有副作用。
3. 标注：记录失败类型、根因、责任模块、期望行为。
4. 最小化：去掉无关上下文，保留必要的工具快照。
5. 转回归：加入 Golden Set 或场景测试，写清断言。
6. 修复与门禁：改 Prompt、工具或流程，并纳入上线门禁。

每张失败样本卡，至少要有：任务输入、Trace 引用、期望与实际、根因、影响范围、是否产生副作用、负责人、回归用例 ID。

要小心三个陷阱：只针对单样本改 Prompt 导致过拟合；把敏感数据直接放进测试集；只收不修，失败库越来越大。

下一篇，讲 Agent 评估、安全与成本：怎么判断它真的变好了，怎么保证最坏情况可控。

*下一篇：评估、安全与成本，三座绕不过去的山*

## 参考文献

1. Sigelman, B. H., et al. Dapper, a Large-Scale Distributed Systems Tracing Infrastructure. Google Technical Report, 2010.
2. OpenTelemetry. Generative AI Semantic Conventions. OpenTelemetry Documentation.
3. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
4. Shinn, N., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023. arXiv:2303.11366.
5. Yao, S., et al. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045.
6. Liu, X., et al. AgentBench: Evaluating LLMs as Agents. ICLR 2024. arXiv:2308.03688.
7. Zhou, S., et al. WebArena: A Realistic Web Environment for Building Autonomous Agents. ICLR 2024. arXiv:2307.13854.
8. National Institute of Standards and Technology. Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1, 2023.
