# Recursive Self-Improvement（二）：六条可落地的自我改进路径

> Prompt、RAG、Agent Workflow、代码、数据闭环与 AutoML
>
> 这一篇只讲工程上能跑起来的部分

RSI 最容易被误解成“让模型自己改权重”。

现实里，绝大多数团队应该先从非参数层面做起：改 Prompt、改检索、改 Workflow、改工具策略。

它们反馈快、可回滚、可解释，适合先把闭环跑通。

这一篇拆六条路径，再给一套九模块架构。

![六条可落地的改进路径](images/fig03-six-paths.png)

*图 3：六条路径，蓝/青优先做，橙/紫需要更强治理。*

## 01 | Prompt 自我优化

Prompt 优化的闭环通常是：

> 失败聚类 → 归因 → 生成候选 → 离线评估 → 选优 → 灰度 → 监控

失败样本可以来自低评分、转人工、用户追问、投诉、红队和人工抽检。

不要对所有失败一视同仁。优先处理高频、高影响、可归因的失败簇。

常见的 Prompt 改动：

| 改动类型 | 适用失败 | 风险 |
| --- | --- | --- |
| 补充约束 | 漏条件、格式错 | 约束过多、任务僵化 |
| 增加示例 | 风格不稳、边界案例 | 示例偏差、上下文变长 |
| 调整顺序 | 指令冲突、优先级不清 | 长 Prompt 难预测 |
| 任务分解 | 多步任务、复杂约束 | 延迟和成本上升 |
| 输出模板 | 结构化输出、引用格式 | 模板僵化、例外难覆盖 |
| 澄清策略 | 输入歧义、信息不足 | 过度追问、体验下降 |

一次只改一类东西，否则验证时无法归因。

### 例子：退货政策回答不完整

用户问：上个月买的耳机，已经拆封，从海外仓发货，还能退吗？

系统只答了“签收后 7 天内可退，请保持商品完好”。

这条回答的问题不是语气，而是只覆盖了国内、未拆封、7 天内的默认情况。

Trace 显示：检索只召回“国内退货政策”；Prompt 没有要求按订单类型分支；模型直接套用了最相似的默认政策。

于是拆成两个提案：

- A：Prompt 增加订单类型、商品状态、签收时间三个分支，信息不足先追问；
- B：检索增加跨境退货文档，Query Rewrite 加入“海外仓、跨境、国际订单”。

验证时分别跑 300 条退货 Golden Set：

- A 的完整率从 61% 到 78%；
- B 从 61% 到 74%；
- A+B 组合到 86%；
- 换货、保修出现轻微回归，缩小 Prompt 作用范围后恢复；
- 安全集检查是否承诺“无条件退货”；
- 输入 token 增加约 15%，需要评估成本是否可接受。

这些数字是示意，但流程是真实的：先归因，再拆提案，分别验证，最后组合灰度。

### 防止过拟合评估集

Prompt 优化最大的坑，是在评估集上刷分。

常见表现：

- Prompt 堆满针对测试措辞的规则；
- Few-shot 与测试样本高度相似；
- 固定 200 条上提升，换一批真实问题就退化；
- Prompt 越来越长，没人敢改。

防护手段：

- 按意图和时间切分数据，不只随机切；
- 维护隐藏测试集，只在验收时用；
- 保留跨域、跨意图留出集；
- 对 Prompt 长度、规则数、Few-shot 数做复杂度惩罚；
- 定期轮换评估集，补充新失败样本；
- 检查测试集是否泄漏进 Few-shot 或训练数据。

## 02 | RAG 自我改进

RAG 的失败模式更结构化，适合做自动归因。

| 失败现象 | 可能原因 | 改进动作 |
| --- | --- | --- |
| 缺少关键条款 | Chunk 切断、召回不全 | 调 Chunk/Overlap、父子检索 |
| 召回文档不相关 | Query 与文档表述不一致 | Query Rewrite、混合检索 |
| 多跳问题答一半 | 单轮检索、缺少迭代 | 多轮检索、查询分解 |
| 文档过期 | 知识库未更新 | 缺口检测、人工补录 |
| 有文档但不引用 | 生成未利用上下文 | 引用约束、忠实性检查 |
| 该拒答却编造 | 缺少弃权策略 | 阈值、拒答 Prompt |

可以自动化的部分：

- 检索参数：Chunk、Overlap、Top-k、混合权重、Reranker 阈值；
- Query Rewrite：多查询、同义词、指代消解、时间/地域过滤；
- Reranker 选择：按 nDCG 和最终答案质量比较；
- 上下文压缩：在 token 预算内选最相关片段；
- 文档缺口检测：聚类“检索为空”或“低忠实性”的问题。

不能自动化的部分：

- 知识库内容的最终真实性；
- 文档的权限和合规边界；
- 两份冲突文档的裁决。

系统可以建议“补一篇跨境退货文档”，但不能凭空生成政策条款并直接上线。

成熟做法是把“补全建议”和“文档发布”分开：系统出缺口报告、草稿和来源，人类编辑审核后入库。

## 03 | Agent Workflow 自我改进

Agent 的 Trace 天然适合做步骤级归因。

常见失败步骤：

- 规划遗漏、顺序错误、目标漂移；
- 工具选错、参数构造错；
- 观察误读，把错误码当成功；
- 循环、超步、无法终止；
- 信息不足就下结论；
- 长 Trace 丢失早期约束。

| 失败步骤 | 改进动作 | 验证方式 |
| --- | --- | --- |
| 规划遗漏 | 改模板、加检查清单 | 完成率、覆盖率 |
| 工具选错 | 改工具描述、加路由 | 工具选择准确率 |
| 参数错误 | 加 Schema、示例、校验 | 工具调用成功率 |
| 观察误读 | 加解析器、错误分类 | 错误恢复率 |
| 循环 | 加最大步数、重复检测 | 平均步数、超时率 |
| 过早终止 | 加完成度、覆盖度检查 | 完成率、遗漏率 |
| 上下文溢出 | 摘要、状态外置、分段 | 长任务成功率 |

Workflow 改动比 Prompt 风险高，因为它改的是控制流。

“增加重试”可能让失败任务消耗更多预算；“减少审批点”可能让高风险动作直接执行。

因此 Workflow 改动应满足：

- 有步骤级测试，不只端到端评分；
- 有预算上限和终止条件；
- 不修改权限、审批和安全策略；
- 先在沙箱和 Shadow 中跑，再灰度。

## 04 | 代码 Agent 自我改进

代码 Agent 是 RSI 最自然的试验场，因为反馈可执行：

> 生成代码 → 跑测试 → 解析失败 → 定位问题 → 修改 → 重跑

可以进一步扩展：

- 生成测试：根据需求、接口、已有测试生成用例；
- 变异测试：注入小错误，看测试能否捕获；
- 错误模式挖掘：统计常见失败，写进 Prompt 或检查规则；
- 策略改进：先读代码还是先写测试，局部修复还是重写；
- 测试集扩展：把线上失败转成回归测试。

特殊风险：

1. 测试篡改。Agent 可能改测试让结果通过，必须用不可变隐藏测试。
2. 自生成测试不可靠。测试本身可能有错，需要人工抽检和变异测试。
3. 奖励黑客。只看“测试通过”，Agent 可能写死返回值、吞异常、删断言。
4. 供应链与权限。必须在沙箱里跑，限制网络、文件系统和凭证。
5. 修复收益有限。多修几轮不一定更好，失败信息的质量很关键。

## 05 | 数据闭环与自训练

数据闭环是弱 RSI 走向中 RSI 的关键一步。

典型流程：

> 成功 Trace → 过滤验证 → SFT 数据
>
> 失败 Trace + 人工修正 → 偏好对 → DPO
>
> 合成数据 → 执行验证/Judge → 训练集

| 数据类型 | 用途 | 主要风险 |
| --- | --- | --- |
| 成功轨迹 | SFT、行为克隆 | 把偶然成功当规律 |
| 修正样本 | SFT、DPO | 修正本身有错 |
| 偏好对 | DPO、RLHF | 偏好偏差、冗长偏好 |
| 合成数据 | SFT、数据增强 | 错误累积、风格单一 |
| 难例 | 课程学习、评估集 | 难度定义主观 |
| 安全样本 | 安全训练、回归 | 覆盖不足、对抗演化 |

核心不是“收集更多数据”，而是“收集可验证的数据”。

代码、数学、结构化查询有明确验证器，自动闭环相对可靠；开放域问答、创意写作、咨询建议缺少验证器，自动生成的数据很容易把模型偏差固化。

还要警惕模型坍塌：训练数据大量来自模型自身，且缺少新鲜真实数据时，模型可能丢失多样性、尾部知识和鲁棒性。

缓解方式：保留真实数据比例、严格过滤合成数据、用独立验证器、监控输出多样性、定期用新鲜样本校准评估集。

## 06 | AutoML / AutoAgent

AutoML 和 AutoAgent 把“搜索”本身自动化。

可搜索的对象包括：模型、Embedding、检索参数、Prompt、工具组合、Agent 架构、系统配置。

工程建议是从低维搜索开始：

1. 先搜检索参数和模型路由；
2. 再搜 Prompt 和工具组合；
3. 最后才考虑 Workflow/架构级搜索。

每一层都要有独立评估集、成本预算和回滚方案。

AutoAgent 的代表工作是 ADAS：让元 Agent 生成新的 Agent 架构，并在基准上评估。

风险是基准过拟合、复杂度膨胀、评估成本失控、架构难审计。

## 07 | 工程架构：九个模块

一个可落地的 RSI 系统，可以拆成九个模块：

> Task Runner → Trace Logger → Evaluation → Analyzer → Proposer → Experiment → Safety Gate → Deployment → Registry

![RSI 系统的九个模块](images/fig04-nine-modules.png)

*图 4：九个模块，提案、验证、部署分离，版本库是事实源。*

| 模块 | 职责 | 关键控制 |
| --- | --- | --- |
| Task Runner | 跑任务 | 预算、超时、权限 |
| Trace Logger | 记轨迹 | 脱敏、不可篡改 |
| Evaluation | 打分 | Judge 校准、版本化 |
| Analyzer | 失败归因 | 证据链接、人工复核 |
| Proposer | 出提案 | 白名单、diff 限制 |
| Experiment | 跑验证 | 对照、随机化 |
| Safety Gate | 安全门禁 | 人工审批、fail closed |
| Deployment | 灰度回滚 | 独立凭证、监控 |
| Registry | 版本事实源 | 哈希、审计 |

三条硬性分离：

1. 提案与部署分离。Proposer 只能写候选，不能直接上线。
2. 评估与提案分离。Proposer 不能改评估器、测试集和阈值。
3. 实验与生产分离。Experiment 在沙箱/Shadow 中跑，不能写生产库。

这三条对应三个失效模式：自己改自己、自己判自己、自己上线。

## 08 | 第二篇小结

这一篇的核心结论：

1. 先做非参数 RSI：Prompt、RAG、Workflow、工具策略。
2. 一次只改一类东西，先归因，再提案，再验证。
3. 架构上必须把提案、评估、验证、部署分开。

下一篇给一段可控的 RSI Loop 伪代码，再讲评估指标和十类风险。

*下一篇：伪代码、指标与十类风险。*

---

## 参考文献

以下文献是本文方法与观点的主要来源，也可作为延伸阅读；未在正文逐条标注引用。为便于公众号阅读，仅保留作者、标题、发表信息与 arXiv 编号。

1. Yang, C., Wang, X., Lu, Y., et al. Large Language Models as Optimizers. arXiv:2309.03409, 2023.
2. Fernando, C., Banarse, D., Michalewski, H., et al. Promptbreeder: Self-Referential Self-Improvement via Prompt Evolution. ICLR 2024. arXiv:2309.16797.
3. Hu, S., Lu, C., & Clune, J. Automated Design of Agentic Systems. arXiv:2408.08435, 2024.
4. Wang, G., Xie, Y., Jiang, Y., et al. Voyager: An Open-Ended Embodied Agent with Large Language Models. arXiv:2305.16291, 2023.
5. Jimenez, C. E., Yang, J., Wettig, A., et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR 2024. arXiv:2310.06770.
6. Olausson, T. X., Inala, J. P., Wang, C., et al. Is Self-Repair a Silver Bullet for Code Generation? ICLR 2024. arXiv:2306.02907.
7. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
8. Shumailov, I., Shumaylov, Z., Zhao, Y., et al. AI Models Collapse When Trained on Recursively Generated Data. Nature, 2024.
9. Martínez, G., Watson, L., Reviriego, P., et al. The Curse of Recursion: Training on Generated Data Makes Models Forget. arXiv:2305.17493, 2023.
10. Romera-Paredes, B., Barekatain, M., Novikov, A., et al. Mathematical Discoveries from Program Search with Large Language Models. Nature, 2024.
11. Novikov, A., Vũ, N., Eisenberger, M., et al. AlphaEvolve: A Gemini-Powered Coding Agent for Designing Advanced Algorithms. Google DeepMind Technical Report, 2025.
