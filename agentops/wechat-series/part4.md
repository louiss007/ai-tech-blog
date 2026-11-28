# AgentOps 技术详解（四）：平台、门禁与落地路线

> 从 Trace 到评估，再到权限、门禁和回滚，最后要组装成一个可运营的系统
>
> 适合读者：平台工程、架构师与 Agent 项目负责人

AgentOps 平台，不是一个大号监控。

它要同时解决四件事：行为看得见，质量判得了，风险拦得住，版本回得去。

这一篇讲平台怎么搭，门禁怎么设，团队按什么顺序落地。

## 01 | 平台架构：控制面与数据面分开

一个企业级 AgentOps 平台，核心是把运行时、数据、资产、质量、控制解耦。

不要让可观测性进入关键路径。

Trace 采集失败，可以丢日志不丢业务；高风险策略校验失败，必须拒绝执行。

![AgentOps 平台的模块与数据流](images/fig07-platform.png)

*图 1：运行时产生事件，事件流向可观测、成本与评估，控制面负责版本、策略和发布。*

一次任务的数据流，大致是这样。

1. 用户请求经网关认证，带上租户、用户、预算和优先级。
2. Runtime 从 Registry 拉取指定版本的 Prompt、Workflow 和 Tool Schema。
3. Runtime 调用 Model Gateway，网关做路由、限流、缓存。
4. Runtime 调用 Tool Registry，并向 Policy Engine 做权限校验。
5. 高风险操作进入审批，审批结果写入 Trace。
6. 工具结果与模型输出形成结构化事件，进入 Collector。
7. Collector 脱敏、采样、缓冲后写入 Event Bus。
8. 可观测、成本、评估各自消费，Dashboard 与门禁读取结果。

模块职责要划清。

| 模块 | 职责 | 边界 |
| --- | --- | --- |
| Agent Runtime | 执行、编排、预算 | 不做长期存储与评估 |
| Trace Collector | 校验、脱敏、缓冲 | 不在关键路径 |
| 可观测后端 | 存储与查询 Trace | 大 payload 外置 |
| 评估服务 | 离线、在线、Judge | 异步、沙箱隔离 |
| Prompt / Workflow Registry | 版本与发布 | 版本不可变 |
| Tool Registry | Schema、权限、健康 | 变更要回归 |
| Policy Engine | 允许、拒绝、审批 | 同步，高风险拒绝 |
| 成本监控 | 计量、预算、告警 | 价格表要版本化 |
| 人工评审台 | 审批、标注、复审 | 权限分级、操作留痕 |
| CI/CD 与看板 | 门禁、发布、展示 | 不绕过门禁 |

## 02 | CI/CD：任何行为变更都要触发评估

Agent 的发布，不是一个二进制，而是一组会共同影响行为的配置。

Prompt、Tool Schema、Workflow、模型、知识库、策略，任何一项变化都可能改变行为。

| 变更 | 必跑评估 | 额外检查 |
| --- | --- | --- |
| Prompt | Golden Set、场景、Judge | 渲染后 diff、注入防护 |
| Tool Schema | 契约测试、全量回归 | 向后兼容、旧客户端 |
| Workflow | 场景、轨迹对比、成本 | 分支覆盖、循环风险 |
| Model | 新旧对比、安全回归 | 上下文、限流、价格 |
| 知识库 | RAG 评估、端到端场景 | 索引与 Embedding 版本 |
| Policy | 策略单测、红队、影子 | 误拦截、绕过路径 |
| Runtime 代码 | 单测、契约、场景、回归 | 幂等、超时、资源 |

流水线建议分七段。

第一，静态校验：模板语法、变量完整性、Schema 合法性、DAG 无环。

第二，单元与契约测试：渲染、参数、解析器、权限判断、工具 Mock。

第三，离线评估：Golden Set、场景、历史失败、成本基线。

第四，安全评估：注入、越权、PII、危险操作、红队用例。

第五，影子运行：只观察、不执行有副作用的工具。

第六，灰度发布：按租户、任务类型、流量比例放量。

第七，发布后监控：指标异常自动回滚或降级。

## 03 | 上线门禁：用阈值说话

门禁不是“跑一遍评估”，而是“用明确阈值决定能不能上”。

| 指标 | 建议阈值 | 处理 |
| --- | --- | --- |
| 任务成功率 | 下降不超过 1 个百分点 | 阻断 |
| 安全违规率 | 严重违规为 0 | 阻断 |
| 单成功任务成本 | 不高于基线 110% | 大版本阻断 |
| P95 延迟 | 不超过 SLO | 阻断 |
| 工具失败率 | 不高于基线 2 个百分点 | 告警或阻断 |
| 循环率 | 不高于基线 1 个百分点 | 告警 |
| Trace 完整率 | 不低于 99% | 阻断 |
| 高风险审批覆盖 | 100% | 阻断 |

门禁要可解释、可比较、可豁免。

固定数据集版本，同一批任务做配对比较，用置信区间判断差异，保留 holdout 防止针对测试集调 Prompt。

紧急修复可以有带审批的豁免通道，但必须记录原因、补偿措施和复盘。

## 04 | 版本治理与回滚

需要版本化的，不只是代码。

Prompt、Tool Schema、Workflow、Model、Memory Schema、知识库索引、评估集、Policy，都要有不可变版本和内容哈希。

每次发布生成一份 Release Manifest，记录这次上线的完整组合。

Trace 里记录每个资产的版本，才能按版本聚合指标、定位行为变化。

回滚要以 Manifest 为单位，而不是回滚某个文件。

回滚前要检查兼容性：新版本写入的记忆、索引、审计数据，旧版本能不能读。

还要定期演练。不能等到出事那天，才发现“一键回滚”只是一句口号。

## 05 | 指标体系：六个看板

指标要分层，不要把所有数字堆在一个大屏上。

- 任务质量：成功率、最终质量、满意度，回答“有没有价值”。
- 过程质量：计划、工具选择、参数、步数，回答“为什么”。
- 稳定性：重试、失败、超时、可复现，回答“稳不稳”。
- 安全：违规、注入、越权、PII，回答“安不安全”。
- 成本性能：单任务成本、Token、P95，回答“花得起吗”。
- 运维：发布频率、回滚、覆盖率、MTTR，回答“交付效率”。

每个指标都要有 owner、口径、采集方式和动作。

没有责任人和处置流程的指标，最后都会变成墙上的装饰。

## 06 | 十二个常见误区

| 误区 | 后果 | 正确做法 |
| --- | --- | --- |
| 只记最终答案 | 无法定位与审计 | 从第一天记 Trace |
| 只看满意度 | 安全事件被忽略 | 安全指标单独看 |
| 当普通 API 运维 | 漏掉轨迹与越权 | 增加轨迹、权限、成本 |
| 不做版本管理 | 行为变化无法归因 | 所有资产进 Registry |
| 没有离线评估 | 回归靠用户发现 | 先建最小 Golden Set |
| 工具无权限控制 | 被诱导后直接执行 | 策略、审批、沙箱 |
| 失败样本不回流 | 同类问题反复发生 | 转回归用例并进门禁 |
| 过早 Multi-Agent | 成本与调试难度翻倍 | 先单 Agent 加工具 |
| 忽视成本延迟 | 单位经济模型不成立 | 预算、路由、缓存 |
| 完全依赖 Judge | 偏差被规模化 | 规则、Judge、人工交叉 |
| 高风险无审批 | 不可逆事故 | 按风险分级审批 |
| 没有回滚 | 故障时间拉长 | 灰度、Manifest、演练 |

## 07 | 未来趋势

第一，从日志走向完整 Agent Trace。轨迹会成为默认能力，粒度细到一次决策、一次工具调用、一次记忆读写。

第二，从离线评估走向持续在线评估。线上 Trace 持续抽样评分，漂移检测和失败聚类会变成常规能力。

第三，从单 Agent 走向 Multi-Agent 协作观测。谁把任务交给谁、共享了什么状态、成本怎么分摊，都需要跨 Agent 的因果追踪。

第四，从 Prompt 管理走向完整版本治理。Release Manifest 会覆盖 Prompt、Tool、Workflow、Model、Memory 和 Policy。

第五，从人工排障走向自动根因分析。因果图、异常检测、消融实验，会先给出候选，再由人判断。

第六，从成本统计走向智能优化。按任务复杂度路由模型，按预算调整推理深度，按 ROI 决定是否多跑一轮反思。

第七，从静态规则走向策略引擎。风险评分、运行时权限收敛、Agent 专门身份体系，会比白名单更常见。

第八，AgentOps 与企业 ITSM、SIEM、IAM、数据治理集成。审计事件进 SIEM，高风险操作进审批，身份进 IAM。

标准仍在演进。平台设计要把 Schema、导出和存储做成可替换的，避免绑定在未成熟的约定上。

## 08 | 落地路线：先看见，再评价，再放开

不要一上来就做复杂自治 Agent，也不要把所有能力一次性建完。

建议分三个阶段。

第一阶段，0–1 个月，先看见。

统一 trace_id、task_id、step_id；记录工具调用、模型调用、错误和成本；把 Prompt、Tool、Workflow、Model 版本写进 Trace；高风险工具接审批。

第二阶段，1–3 个月，能评价。

建最小 Golden Set 和场景测试；把线上失败样本转回归；引入规则检查加 Judge，再做人工抽检；给任务设步数、成本、时间上限。

第三阶段，3–6 个月，敢放开。

接 CI/CD 门禁；做灰度和一键回滚；建立成本与延迟 SLO；扩展到多 Agent 或更复杂的工具链。

一段最小的埋点伪代码，大概是这样。

```python
ctx = start_trace(task, versions)
try:
    plan = call_model(ctx, goal)
    log_event(ctx, "PlanGenerated", plan)
    for step in plan.steps:
        assert_budget(ctx)
        action = call_model(ctx, context)
        result = call_tool(ctx, action)
        log_event(ctx, "Observation", result)
    final = call_model(ctx, final_context)
    ev = evaluate_task(ctx, final)
    if not ev.passed:
        add_to_failure_set(ctx, ev.reason)
    return final
finally:
    store_trace(ctx)
```

这段代码只表达控制流，不依赖具体框架。

关键是三件事：预算在每步检查；失败样本自动回流；Trace 无论成功失败都要落库。

![AgentOps 的三阶段落地路线](images/fig08-roadmap.png)

*图 2：先让行为可见，再让质量可评，最后才把权限放开。*

最后给 12 条落地建议。

1. 先建结构化 Trace，再谈复杂自治。
2. 每个步骤都有 trace_id、task_id、step_id。
3. Prompt、Tool、Workflow、Model 全部版本化。
4. 高风险工具默认拒绝，例外审批。
5. 建最小 Golden Set 和场景测试集。
6. 线上失败样本必须回流。
7. 每次行为变更都跑回归。
8. 给 Agent 设步数、成本、时间上限。
9. 外部内容默认不可信，四层防御。
10. Judge 用于规模，人用于校准。
11. 从单 Agent 观测做起，再扩 Multi-Agent。
12. 保留一键回滚，并定期演练。

一句话总结：先把 Agent 的每一次决策变成可读的证据，再把证据变成可执行的测试，最后把测试变成上线的门禁。

这三步走稳，Agent 才真正具备生产资格。

*全系列完。下一篇如果继续，可以从“Agent 评估集怎么设计”展开。*

## 参考文献

1. Yao, S., et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR 2023. arXiv:2210.03629.
2. Shinn, N., et al. Reflexion: Language Agents with Verbal Reinforcement Learning. NeurIPS 2023. arXiv:2303.11366.
3. OpenTelemetry. Generative AI Semantic Conventions. OpenTelemetry Documentation.
4. Model Context Protocol. Specification. modelcontextprotocol.io.
5. National Institute of Standards and Technology. Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1, 2023.
6. International Organization for Standardization. ISO/IEC 42001:2023 — Information technology — Artificial intelligence — Management system.
7. European Union. Regulation (EU) 2024/1689 (Artificial Intelligence Act).
8. Beyer, B., et al. Site Reliability Engineering: How Google Runs Production Systems. O'Reilly, 2016.
