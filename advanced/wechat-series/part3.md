# Agent 后训练与模型后训练（三）：算法名字一样，训练链路完全不同

> 同样叫 SFT、GRPO、蒸馏，输入分布和工程系统却不是一回事
>
> 对应长文第三章后半部分

很多人判断一个项目是不是 Agent 后训练，会看它用了什么算法。

用了 GRPO 就是 Agentic RL？用了 SFT 就是模型后训练？

这种判断很容易出错。

算法名字在两种范式里大量重叠，但训练方法、工程系统和评估体系完全不同。

## 01 | 训练方法：算法名称重叠，输入分布不同

模型后训练和 Agent 后训练都会用到 SFT、拒绝采样、PPO/GRPO、蒸馏这些名词，但它们在两者中的用法并不相同：

| 方法 | 在模型后训练中 | 在 Agent 后训练中 |
| --- | --- | --- |
| SFT | 指令—回答对，单轮为主 | 多轮轨迹，只监督助手动作 |
| 拒绝采样 | 同题采多条回答，验证后保留 | 同环境采多条轨迹，按终态筛选 |
| 偏好优化 | 对同一输入的多个回答排序 | 对同一任务的多条轨迹排序 |
| PPO / GRPO | 验证器对最终输出打分 | 环境对整条轨迹打分 |
| 蒸馏 | 教师回答或 logits 迁移 | 教师轨迹迁移，配合脚手架 |
| 奖励模型 / PRM | 评回答或推理步骤 | 评轨迹步骤或终态，风险更高 |

在模型后训练里，GRPO 这类算法对同一个 prompt 采样一组回答，用组内相对奖励估计优势。

环境是静态的验证器，所有回答长度与过程互不影响。

在 Agent 后训练里，同一个任务可以重置环境后采样多条轨迹，再用结果奖励做组内比较。

但每条轨迹会改变环境，必须确保每次采样都从相同初始状态开始，且工具输出可复现。

如果采用轨迹级优势，还要处理不同轨迹步数不等、长度不等、观测占比不同带来的方差与偏置问题。

因此，不要把“用了 GRPO”当作 Agent 后训练的标志。关键判断是：

- rollout 是否在真实或模拟环境中执行多步动作？
- 奖励是否依赖环境状态或工具执行结果？
- 损失是否只覆盖助手动作 token？
- 数据是否需要环境重置、轨迹校验和反作弊？

## 02 | 工程系统：静态数据管线 vs 环境农场

模型后训练的工程链路以数据为中心：采集、清洗、去重、去污、质量打分、格式转换、打包训练、离线评估。

数据是静态文件，训练可复现，失败通常可以离线定位到具体样本。

Agent 后训练的工程链路以环境为中心。

需要维护一个环境池，每个环境是一个可重置的容器、虚拟机或模拟器，带有固定镜像、依赖、数据集快照和工具服务。

rollout worker 异步拉取任务、执行多轮交互、记录轨迹、调用验证器、回收结果。

训练侧消费过滤后的轨迹，或直接与环境池组成在线闭环。

![训练链路：离线数据管线 vs 环境在环的异步闭环](images/fig04-pipeline.png)

*图 4：模型后训练以离线数据管线为主；Agent 后训练需要环境池、异步 rollout、奖励校验与权重回流。*

| 工程组件 | 模型后训练 | Agent 后训练 |
| --- | --- | --- |
| 数据来源 | 静态文件、数据库、合成 | 环境实例 + 在线 rollout |
| 执行环境 | 通常不需要 | 沙箱、浏览器、数据库、OS |
| 吞吐瓶颈 | 数据清洗与训练算力 | 环境并发、长尾任务、重置 |
| 可复现性 | 高，样本固定 | 受镜像、依赖、网络影响 |
| 奖励服务 | 离线脚本或裁判模型 | 在线验证 + 状态检查 + 反作弊 |
| 典型失败 | 泄漏、噪声标注、分布偏移 | 不可复现、作弊、超时、死循环 |

工程上常见的优化手段包括：环境预热与快照恢复、任务分级调度、失败重试与隔离、会话级沙箱、工具输出截断与摘要、异步 off-policy 训练、按环境版本打标签，以及带预算的早停策略。

需要强调的是，环境即数据。

一个稳定、可复现、可并行重置的环境实例，比多写几千条人工规则更有价值。

## 03 | 评估体系：一次性正确 vs 任务完成与一致性

模型后训练通常看单次输出质量：准确率、pass@1、相对参考模型的胜率、裁判评分、格式合法率、安全通过率、幻觉率等。

评估集需要做去污，确保训练样本没有泄漏。

Agent 后训练还需要看交互相关的指标：

- 任务成功率：在固定环境版本下完成任务的比例；
- pass^k：同一任务重复 k 次都成功的概率，衡量稳定性；
- 效率指标：平均步数、轮数、token、耗时、工具调用次数；
- 恢复能力：遇到工具报错、超时、空结果后能否自我纠正；
- 过程质量：工具调用合法率、无效循环比例、是否违规改测试；
- 安全指标：越权操作、危险命令、数据泄露、不可逆副作用；
- 环境可复现性：相同任务重复执行的结果一致率。

| 评估维度 | 模型后训练 | Agent 后训练 |
| --- | --- | --- |
| 核心指标 | 准确率、胜率、pass@1 | 任务成功率、pass^k、成本 |
| 评估输入 | 固定提示与参考答案 | 固定任务 + 环境版本 + 工具 |
| 随机来源 | 采样温度 | 采样、工具、环境、用户 |
| 常用方法 | 离线评测、Judge、人工抽检 | 回放环境、多次重复、轨迹审计 |
| 主要风险 | 数据污染、裁判偏差 | 环境漂移、随机任务、作弊 |

*下一篇：两种范式各自有什么优势、局限和常见失败模式？到底该怎么选？*

## 参考文献

1. Yu Q, et al. DAPO: An Open-Source LLM Reinforcement Learning System at Scale. arXiv:2503.14476, 2025.
2. Zelikman E, et al. STaR: Bootstrapping Reasoning With Reasoning. arXiv:2203.14465, 2022.
3. Singh A, et al. Beyond Human Data: Scaling Self-Training for Problem-Solving with Language Models. arXiv:2312.06585, 2023.
4. Feng J, et al. ReTool: Reinforcement Learning for Strategic Tool Use in LLMs. arXiv:2504.11536, 2025.
5. Wang Z, et al. RAGEN: Understanding Self-Evolution in LLM Agents via Multi-Turn Reinforcement Learning. arXiv:2504.20073, 2025.
6. Qi Z, et al. WebRL: Training LLM Web Agents via Self-Evolving Online Curriculum Reinforcement Learning. arXiv:2411.02337, 2024.
7. Zhou S, et al. WebArena: A Realistic Web Environment for Building Autonomous Agents. arXiv:2307.13854, 2023.
8. Xie T, et al. OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. arXiv:2404.07972, 2024.
9. Liu X, et al. AgentBench: Evaluating LLMs as Agents. arXiv:2308.03688, 2023.
