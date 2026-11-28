# Recursive Self-Improvement 番外篇 I：RSI 开源生态全景

> 不写算法，先看别人已经跑到哪一步
>
> 适合读者：想动手跑 RSI、但不想从零造轮子的工程师

正篇讲了 RSI 的闭环、路径、指标和治理。

但真要动手，第一个问题往往不是“写什么算法”，而是“有没有能直接跑的项目”。

这一篇整理截至 2026 年 11 月的 RSI 开源生态。重点不是列榜单，而是按“改什么”分类，帮你看清每个项目适合解决哪类问题，以及要付什么代价。

## 01 | 先按“改什么”分类

RSI 项目最大的混淆，是都叫“自我改进”，实际改的东西完全不同。

| 改什么 | 典型项目 | 主要风险 |
| --- | --- | --- |
| Harness / Workflow | FlashRSI、SoL-Pi | 评测过拟合 |
| Agent 代码 | DGM、HyperAgents | 沙箱与回滚 |
| 程序 / 算法 | OpenEvolve、ShinkaEvolve | 评估预算 |
| 模型权重 | SEAL | 数据质量、遗忘 |
| Agent 架构 | ADAS、Gödel Agent | 架构难审计 |

先确定你要改哪一层，再看项目。

选错层的代价，通常比选错项目更大。

为什么没有统一框架？因为 RSI 的定义本身在分裂：有人指改权重，有人指改 Harness，有人指改 Agent 架构。改动对象不同，评估方法和安全边界也不同。

读一个项目时，先看四点：

- 改的是权重、代码、Harness 还是架构？
- 评估器是什么，能不能换成你自己的？
- 改坏了能不能回滚，回滚粒度是什么？
- 许可证是否允许你的使用场景？

四点里有一点含糊，就先别投入生产。

一个简单的判断：看 README 有没有给出失败案例、评估脚本和回滚方式。三样都没有，通常还停留在演示阶段。

![五类 RSI 开源项目](images/fig09-project-map.png)

*图 9：五类项目，对应五种改动对象和五种主要代价。*

## 02 | 统一实验框架：先能比较

如果你要做研究或选型，最痛苦的不是没有算法，而是每个项目一套接口、一套评测。

FlashRSI 把 14 种 RSI 算法、31 个基准和 8 种 Harness 整合进一个接口，适合做横向对比。

OpenRSI 从 AI4AI 切入，提供 OpenMLE 任务和 Frontis-MA1 模型，强调可执行、可测量、可复现。

RRSI 来自 Google Research，重点不是“能不能改”，而是“改了会不会过拟合”。它把候选 harness 放在 git worktree 里，用正则化约束搜索轨迹。

SoL-Pi 来自 NVIDIA，把 auto-research loop 用在 agent harness 上，支持 Claude Code、Codex 等宿主，工程完成度较高。

共同点：它们都在回答“怎么公平地比较两套 RSI 方法”。

如果你只想跑一个 demo，这些框架可能偏重；但要做选型或发论文，先看它们。

判断一个框架是否适合你，看三件事：能不能接你的任务与评估器；是否记录每次改动的快照；是否支持候选隔离与回滚。

只展示榜单、不展示失败案例的框架，要谨慎。

## 03 | 自修改 Agent：让系统改自己的代码

DGM（Darwin Gödel Machine）是最常被引用的开源实现：Agent 修改自己的代码库，用回归测试和 git 版本控制筛选。

它的价值不只是“能改”，而是把“改坏了怎么回滚”做进了流程。

一个典型的 DGM 循环是：生成候选 diff → 跑回归测试 → 保留有效改动 → 失败则回滚。

HyperAgents 把 meta-agent 和 task-agent 分开：一个负责改，一个负责跑任务。这样可以用同一套循环优化不同领域的任务。

这类项目的共同风险是权限。

Agent 能改自己的代码，就能改测试、改评估、改启动脚本。

所以沙箱、不可变测试、独立凭证和三方审计不是可选项。

最容易被忽略的风险是测试篡改：Agent 可能改测试、删断言、写死返回值。隐藏测试和不可变评估器必须放在 Agent 权限之外。

## 04 | 程序进化：把 RSI 用在算法发现

OpenEvolve 是 AlphaEvolve 最流行的开源复现，用 MAP-Elites 保留多样性，适合函数级、算法级优化。

ShinkaEvolve 来自 Sakana AI，主打开放式搜索和样本效率，适合评估成本高的场景。

FunSearch 是早期代表，证明了“LLM 生成程序 + 自动评估器筛选”在数学和算法问题上能出真实结果，但仓库已基本停更。

这类项目的反馈最客观：程序能跑、指标能算。

代价是评估预算涨得快，而且很容易过拟合评估集。

程序进化有三个关键旋钮：种群规模、评估预算、选择压力。种群太小容易早熟，评估太贵跑不动，选择压力太强会丢掉多样性。

## 05 | 参数级、世界模型与 Agent 架构

SEAL（Self-Adapting Language Models）让模型生成自己的微调数据和更新指令，是“真正改权重”的代表。

Dream-RSI 和 RSI-Anything 把世界模型接进改进循环：先预测后果，再选择动作，再从交互反馈里学习。

它们把 RSI 从“改代码”扩展到“改策略”。

ADAS 让 meta-agent 搜索新的 Agent 架构；Gödel Agent 做自指修改，让 Agent 在运行时改自己的逻辑。

这些方向更接近“强 RSI”的想象，但也更难验证。

权重改动影响面大，架构改动难审计，世界模型可能引入新的建模误差。

参数级 RSI 的评估成本更高：除了任务指标，还要看灾难性遗忘、安全回归和跨域泛化。没有独立留出集，不要轻易把自动生成的训练数据写进模型。

## 06 | 工程化工具：从 Trace 到下一次改进

如果你不想做研究，只想让现有 Agent 从失败中学习，可以看工程化工具。

SkillOpt 把可复用的自然语言技能训练给冻结的 LLM Agent，适合“不改模型、只改技能库”的场景。

autocontext 把每次任务的 trace 沉淀成 playbook、数据集，甚至蒸馏给下一代 agent。

recursive-improve 抓取 Claude Code、Codex 的调用轨迹，分析失败模式，自动改代码并 benchmark，还提供通宵循环。

它们的共同点是“先有 Trace，再谈改进”。

没有可复盘的执行轨迹，自动改进就是盲人摸象。

一个务实的最小路径是：先用一个小任务跑通 Trace → 评估 → 提案 → 回滚，再把现有 Agent 的 Trace 接进来，最后才考虑自动部署。

## 07 | 怎么选：从目标倒推

| 目标 | 先看 | 主要代价 |
| --- | --- | --- |
| 做对比实验 | FlashRSI、RRSI | 评测成本高 |
| 让 Agent 改自己 | DGM、SoL-Pi | 沙箱与回滚复杂 |
| 做程序发现 | OpenEvolve、ShinkaEvolve | 评估预算涨得快 |
| 改模型权重 | SEAL | 数据质量、遗忘 |
| 产品化失败学习 | SkillOpt、autocontext | 先有 Trace 和评估 |

![从目标到项目的选型路径](images/fig10-selection-path.png)

*图 10：先定目标，再看项目，最后确认愿意付的代价。*

如果只想选一个起点：

- 做研究选 FlashRSI；
- 做 Agent 选 DGM 或 SoL-Pi；
- 做算法选 OpenEvolve；
- 做产品选 SkillOpt 或 autocontext。

无论选哪个，第一步都应该是小任务、离线评估、可回滚。不要一上来就让系统改生产配置，或改自己的评估器。

实际选型时，先跑一个最小任务，再比较四个数：成功率、回归率、单次改进成本、回滚耗时。

## 08 | 三个提醒

1. Star 多不等于成熟。多数项目是研究原型，接口和实验设置变化很快。
2. 先看许可证。OpenRSI、HyperAgents 使用非商用许可；OpenEvolve、FlashRSI、SoL-Pi 多为 MIT 或 Apache。
3. 名字很乱。很多项目叫 RSI，实际改的是 Prompt、Harness 或 Workflow，不是模型权重。

开源项目更新很快，本文只做分类和选型，不追具体版本。

还有一点：开源项目给你的是脚手架，不是免治理。

评估器、沙箱、版本、回滚和人工审批，仍然要自己建。

## 09 | 番外小结

RSI 的开源生态，已经从“论文配代码”走到“可复现的实验框架”。

但真正的分水岭不是项目多少，而是你能不能回答三个问题：

- 我要改哪一层？
- 我用什么评估？
- 改坏了怎么回滚？

这三个问题答不上来，换哪个项目都一样。

如果只能记住一句话：先选改动层，再选项目；先建评估和回滚，再谈自动改进。

*番外篇 I 到这里结束。下一篇用一个可运行的 demo，把正篇的伪代码跑起来。*

---

## 参考文献

以下文献是本文方法与项目信息的主要来源，也可作为延伸阅读；未在正文逐条标注引用。为便于公众号阅读，仅保留作者、标题、发表信息与 arXiv 编号。

1. Zhang, J., Hu, S., Lu, C., et al. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv:2505.22954, 2025.
2. Zhang, J., Zhao, B., Yang, W., et al. HyperAgents. arXiv:2603.19461, 2026.
3. Ren, Z., Chen, Y., Guo, D., et al. Self-Improvements in Modern Agentic Systems: A Survey. arXiv:2607.13104, 2026.
4. Xia, P., Han, R., Wang, Z., et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972, 2026.
5. Liu, H., Ye, T., Gao, S., et al. SoL-Pi: Recursively Scaling Auto-Research Loops for Efficient Agent Harness. arXiv:2609.20519, 2026.
6. Yang, J., Jiang, C., Fu, Y., et al. Frontis-MA1: Training an AI4AI Model towards Recursive Self-Improvement in Machine Learning Engineering. arXiv:2607.28568, 2026.
7. Cui, T., Zeng, P., Xu, W., et al. RSI-Anything: Unlocking Recursive Self-Improvement with World Models. arXiv:2610.13912, 2026.
8. Zheng, T., Wu, X., Zhang, Z., et al. Dream-RSI: Recursive Self-Improvement through Evolving Worlds. arXiv:2609.14858, 2026.
9. Zweiger, A., Pari, J., Guo, H., et al. Self-Adapting Language Models. arXiv:2506.10943, 2025.
10. Hu, S., Lu, C., & Clune, J. Automated Design of Agentic Systems. arXiv:2408.08435, 2024.
11. Yin, X., Wang, X., & Pan, L. Gödel Agent: A Self-Referential Agent Framework for Recursive Self-Improvement. arXiv:2410.04444, 2024.
12. Lange, R. T., Imajuku, Y., & Cetin, E. ShinkaEvolve: Towards Open-Ended and Sample-Efficient Program Evolution. arXiv:2509.19349, 2025.
13. Romera-Paredes, B., Barekatain, M., Novikov, A., et al. Mathematical Discoveries from Program Search with Large Language Models. Nature, 2024.
14. Novikov, A., Vũ, N., Eisenberger, M., et al. AlphaEvolve: A Gemini-Powered Coding Agent for Designing Advanced Algorithms. Google DeepMind Technical Report, 2025.
