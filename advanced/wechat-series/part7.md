# Agent 后训练与模型后训练（七）：两种范式对照与落地清单

> 一页对照、落地建议和全系列总结
>
> 对应长文第八、九章

前面六篇，从概念、区别、选型一路讲到两个样本构建实战 Case。

最后一篇做两件事：把两种范式放在一起对照，再给出一份可以直接拿去用的落地检查清单。

## 01 | 两种范式样本构建对照

![两种样本构建范式一页对照](images/fig09-compare.png)

*图 9：模型后训练与 Agent 后训练在样本单位、关键字段、验证方式、生产成本、复现性、更新节奏与主要风险上的对照。*

把两个 Case 并排看，会发现它们共享一般的数据工程原则：去重、去污、分层、版本化、评估独立。

但侧重点完全不同。

Case 1 的核心资产是“高质量题目 + 可靠验证器”。

任务一旦通过沙箱验证，就可以低成本复制成 SFT、偏好对和 RLVR 提示三种形态；数据规模大、迭代快。

Case 2 的核心资产是“可重置环境 + 合法轨迹 + 奖励明细”。

样本生产受限于环境吞吐与轨迹校验；但同一条环境可以反复采样、验证与回流，形成长期数据飞轮。

两者的衔接关系也很自然。

Case 1 训练出的单轮代码修复能力，可以作为 Case 2 的底座，先做模型后训练打底，再通过轨迹 SFT 与 Agentic RL 获得多轮交互、状态管理与错误恢复能力。

反过来，Agent 环境中产生的失败轨迹和困难任务，也可以整理成单轮样本，反哺模型后训练。

## 02 | 结论

Agent 后训练与模型后训练不是“谁取代谁”的关系，而是针对不同反馈结构的两种优化方式。

第一，任务可以单次完成、成败由输出内容决定时，模型后训练更便宜、更稳定、更容易规模化。

第二，任务需要多轮交互、改变外部状态、依据环境反馈纠错时，Agent 后训练才能学到关键策略，但必须承担环境、奖励与安全的工程成本。

第三，两者共享 SFT、拒绝采样、RL 等方法名称，真正的区别在于样本单位、奖励来源、损失掩码、环境是否在环、评估是否看重一致性。

第四，实际落地最可靠的路径是：先建评估与验证器，再建数据；先做模型后训练与轨迹 SFT，再做 Agentic RL；先离线可复现，再半在线，最后在线回流。

## 03 | 落地检查清单

第一，先定义成功判据。

是 final answer 正确，还是环境状态改变？判据决定范式。

第二，验证器先于样本。

没有可靠验证器，不要急着构造 RL 数据。

第三，数据版本化。

样本、环境镜像、工具 schema、测试哈希、数据切分方式全部可追溯。

第四，保护评估集。

按仓库、时间、任务切分，持续去污，避免训练集泄漏。

第五，控制成本与安全。

奖励中加入步数、token、时间惩罚；环境中加入沙箱、白名单、只读测试与审计。

第六，小步快跑。

先用 SFT 或拒绝采样验证格式与流程，再逐步引入组采样与在线 RL。

第七，持续回流。

上线失败轨迹是最有价值的数据来源，但要经过同样的校验与去作弊流程。

## 04 | 写在最后

模型后训练让模型“会答题”，Agent 后训练让模型“会办事”。

先有可靠的反馈结构，再谈用哪种范式训练。

*本系列完。建议收藏两个 Case 的流水线图，做样本建设时逐项对照。*

## 参考文献

1. Ouyang L, et al. Training language models to follow instructions with human feedback. arXiv:2203.02155, 2022.
2. Rafailov R, et al. Direct Preference Optimization: Your Language Model is Secretly a Reward Model. arXiv:2305.18290, 2023.
3. Yu Q, et al. DAPO: An Open-Source LLM Reinforcement Learning System at Scale. arXiv:2503.14476, 2025.
4. Lambert N, et al. Tulu 3: Pushing Frontiers in Open Language Model Post-Training. arXiv:2411.15124, 2024.
5. Yang A, et al. Qwen3 Technical Report. arXiv:2505.09388, 2025.
6. Kimi Team. Kimi K2: Open Agentic Intelligence. arXiv:2507.20534, 2025.
7. Jimenez C E, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? arXiv:2310.06770, 2023.
8. Yao S, et al. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045, 2024.
