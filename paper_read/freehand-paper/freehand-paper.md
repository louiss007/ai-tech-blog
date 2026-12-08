# 给模型一把 shell、一份记忆、一个仪表：Harness 的「苦涩教训」

前沿 agent 的默认做法，是让 harness 替模型做尽可能多的决定：提示词规定先调研再规划再执行，工具集规定用 `read` 而不是 `cat`、用 `apply_patch` 而不是随手改文件，超时规定一条命令最多等 30 秒，压缩阈值规定上下文到 90% 就自动总结。这些决定有一个共同点——**它们都在模型看到任务之前就写死了。**

《Freehand: The Bitter Lesson Comes to Agent Harnesses》的立场很直接：这些预设不是错误，它们编码的是「模型还不会长程规划、不会自己造工具、不会管理上下文」那个时代的经验。对弱模型，它们是拐杖；对 frontier 模型，它们变成了牢笼。Freehand 只保留一条规则：

> 给模型一个 shell、它自己的记忆、和一个仪表——其余全让它自己决定。

一句话概括论文的成绩单：5 个领域、3 个 frontier 模型家族、11 个模型–基准设置，Freehand 在**全部 11 个设置上同时拿到最高分和最低成本**，平均高 5.1 个百分点、每任务成本低 49%，而且平均跑得最快——受控的 5 路并跑重测里，其他 harness 比它慢 17%–62%。更关键的是**顺序会随模型能力反转**：换到同一家族的弱模型，first-party harness 反而赢 5.1–6.7 个百分点。同一份 DeepSeek Harness，在 DeepSeek V4.1 Flash 上帮忙 +5.1 pp，在 GPT-6-astra 上却落后 Freehand 6.0 pp。

这篇论文不是又一个「更聪明的 harness 工程」，而是一个更锋利、也更可检验的判断：**模型越强，harness 应当替它做的决定越少。** 它把「harness 该多厚」这个问题，从工程直觉变成了一个可以测量、可以用统计检验的能力反转。

![从拐杖到牢笼](images/fig01-bitter-lesson.png)

*图 1：论文的核心叙事。同一个预设，在弱模型上是防止错误的拐杖，在 frontier 模型上却覆盖了后者基于任务证据做出的更好判断，还要在每一步继续收 token 和轮次的“过路费”。*

## 00 | 论文速览：一条规则，三样东西，两笔账

| 项目 | 内容 |
|---|---|
| 题目 | Freehand: The Bitter Lesson Comes to Agent Harnesses |
| 作者 | Zezi Zeng、Yuke Zhao、Muzhao Tian、Yifan Yang、Qi Dai、Bei Liu、Kai Qiu、Bohan Zhuang、Jihua Zhu、Chong Luo |
| 机构 | 西安交通大学；浙江大学；复旦大学；微软研究院（Microsoft Research） |
| 版本 | arXiv:2612.02442v1，2026-12-01，31 页 |
| 代码 | github.com/microsoft/FreeHand |
| 主页 | microsoft.github.io/FreeHand |
| 基准 | Terminal-Bench 4、Terminal-Bench Science、Agents' Last Exam、OSWorld 2.1、AutomationBench |
| 模型 | GPT-6-astra、Claude Opus 5.5、Gemini 4 Carbon；对照弱模型 GPT-6 Sol、Claude Sonnet 5.5、DeepSeek V4.1 Flash |
| 核心主张 | harness 里在任务开始前就固定的决定，对弱模型是拐杖、对 frontier 模型是牢笼；把这些决定连同“做决定的杠杆”一起交还模型，会同时更准、更便宜、更快 |

如果只记三句话：

- **预设是“任务开始前就做好的决定”。** 每一轮 agent 循环要回答三个问题——做什么（策略）、怎么动手和等多久（执行）、把哪些证据带进下一轮（记忆）。主流 harness 用提示词、工具集、超时、压缩阈值把这三点全部提前定好。
- **Freehand 把这三个决定连同杠杆一起交还。** 一个可自定超时的 bash、一份原生格式的可编辑 transcript、一行每轮刷新的成本仪表；提示词约 200 词，不规定任何工作流。
- **能力越强，交还越划算。** 11 个 frontier 设置全面领先、成本近乎减半；弱模型上顺序反转。论文用 63 个共享任务的差中差（DiD）检验，把这次反转测成了统计显著（Claude 家族 +13.7 pp，合并 +11.0 pp）。

章节地图：

| 章节 | 回答的问题 |
|---|---|
| 第 1 章 | 论文的判断：预设什么时候从拐杖变成牢笼 |
| 第 2 章 | 审计：主流 harness 在循环外面加固了什么 |
| 第 3 章 | Freehand：shell + memory + meter 具体怎么做 |
| 第 4 章 | 主结果：更好、更便宜、更快 |
| 第 5 章 | 增益从哪来：三条成本来源与受控消融 |
| 第 6 章 | 从拐杖到牢笼：弱模型与 frontier 的能力反转 |
| 第 7 章 | 轨迹层面：模型自己决定时发生了什么 |
| 第 8 章 | 三个案例：工具锚定、固定超时、假拒绝 |
| 第 9 章 | 与已有工作的关系 |
| 第 10 章 | 证据边界：哪些结论成立，哪些还没有 |
| 第 11 章 | 工程启示与结论 |

关键数字先放在这里，后文逐个解释口径：

| 数字 | 出处 | 说明 |
|---|---|---|
| +5.1 pp / −49% | 摘要、§4.2 | 11 个设置上相对 first-party harness 的平均分增益与成本降幅 |
| 63.2% vs 58.4% | §4.2、论文图 3 | 10 个 Astra/Opus 设置的平均分 |
| $3.23 vs $6.70 | §4.2、论文图 3 | 同上，每任务成本 |
| 31.7 vs 33.0 min | §4.2、论文图 3 | 同上，归一化净运行时间 |
| 17%–62% | 摘要、附录 H.2 | 受控 5 路并跑中，其他 harness 比 Freehand 慢的幅度 |
| 0.35K vs 5.2K–15.1K | 表 1 | Freehand 静态前缀 token vs 主流 harness |
| 85.1% vs 51.5% | §5.3 | ALE 上“多阶段管线/自写脚本”占比 |
| 11.6 vs 0 | §5.3 | Codex 每任务 `write_stdin` 轮询次数 vs Freehand |
| 38–199 | §5.3 | Claude Code 每任务的运行时提醒条数 |
| +13.7 / +11.0 pp | 表 13 | Claude 家族、合并家族的 DiD 反转幅度 |
| −5.1 ~ −6.7 pp | 论文图 5、表 7 | 弱模型上 first-party harness 的领先幅度 |
| 0.2% → 91.7% | 表 8、论文图 6 | 上下文编辑率从短任务到 GUI 任务的变化 |
| 48.7K vs 241.6K | §5.3、论文图 6b | microarch 任务的峰值上下文 |
| $8.60 vs $25.13 | §5.3、论文图 6b | 同一任务的成本 |

一个术语提醒：论文里的 “harness” 指**驱动模型完成任务的外层框架**——负责拼上下文、调用模型、执行动作、把观测结果追加回去的那套循环和它周围的脚手架。本文沿用这个用法；“first-party harness” 指模型厂商自己配的那一套（Codex 之于 GPT、Claude Code 之于 Claude、Gemini CLI 之于 Gemini）。

## 01 | 判断：预设是任务开始前就做好的决定

先看论文最锋利的那句话，它也是全文的论证主线：

> 对于 frontier 模型，harness 提前固定的决定——如何着手一个任务、如何动手、记住什么——花掉的比省下的更多；把这些决定留给模型，会同时改善性能和成本。

为什么是这三个决定？因为 agent 循环的每一轮，本质上都在回答三个问题：

1. **策略（A1）**：下一步做什么。主流 harness 用系统提示词、阶段性工作流、运行时提醒来回答。
2. **执行（A2）**：怎么作用于环境、等多久。主流 harness 用专用工具集、固定超时来回答。
3. **记忆（A3）**：把哪些证据带进下一轮。主流 harness 用固定阈值的自动压缩来回答。

主流 harness 把这三件事全部提前定好。Freehand 把它们全部还给模型。

这个判断背后有一个很朴素的权衡。论文的原话是：**只要“预设能预防的错误”多于“它挡掉的正确调整”，预设就是划算的。** 但预设是任务开始前固定的，而模型做出调整依据的是任务过程中才出现的证据——一条报错、一个测试结果、对某个 job 要跑多久的估计。模型越会用这些证据，天平就越往“交还”那一侧倾斜。

论文举了一个非常具体的例子：**固定命令超时**。一个 30 秒的硬超时，能救回卡在交互式提示符里的 agent；但在一项长优化任务里，它会砍掉模型本来预期要跑几分钟的计算。在某个 Terminal-Bench 4 的任务上，30 秒的截断把“等一次”变成了 **334 次轮询调用**，成本是“自己设定超时”的 agent 的十倍以上（§5.4）。预算一样，差别只在——**谁来决定这条命令值得等多久。**

这里有一个容易被误读的地方：论文不是说预设“错了”。它说的是，预设的价值取决于模型有多弱。论文甚至把这条写进了假设：弱模型需要拐杖，是因为它们还不会长程规划、不会自己造工具、不会整理上下文；对它们，预设预防的错误确实多于它挡掉的调整。真正的新意，是把这个权衡变成了**可测的能力反转**，而不是停留在“简单 vs 复杂”的美学争论。

![一轮三问](images/fig02-three-decisions.png)

*图 2：agent 循环每一轮要回答的三个问题。Freehand 只留下 observe–reason–act 的核心循环，把 A1/A2/A3 三个决定全交给模型；留在宿主侧的是权限、沙箱和总预算这些“边界”，而不是“怎么解题”。*

## 02 | 审计：主流 harness 在循环外面加固了什么

论文没有停在抽象论证上。作者用源码审计加 API 抓包，检查了八个广泛使用的 harness——Codex、Gemini CLI、Claude Code、DeepSeek Harness、OpenCode、Pi、GitHub Copilot CLI、Aider——外加最小基线 mini-swe-agent，看它们在 ReAct 式的核心循环外面加了多少东西。

结果浓缩成表 1。这张表是全文的“体检报告”，值得完整看一遍：

| Harness | 静态前缀 | 默认工具数 | 默认上下文管理 |
|---|---|---|---|
| Codex CLI | ~15.1K | 23 | 90% 窗口自动总结 |
| Gemini CLI | ~9.5K | 16 | 阈值压缩 + 输出掩码 |
| Claude Code | ~8.5K | 22 | 自动总结 + 输出清理 |
| DeepSeek Harness | ~6.5K | 34 | 8,192 字符剪枝 + 80% 自动总结 |
| OpenCode | ~5.2K | 10 | 溢出总结 + 保留近期尾部 |
| Pi | ~1.2K | 4 | 接近窗口上限时自动总结 |
| **Freehand** | **~0.35K** | **1（bash）** | **模型侧直接自管上下文** |

（每个 harness 的“代表性规则”放在下面 A1 段逐一展开。）

三条轴，逐条看。

**A1：任务求解的行为指导。** 主流 harness 把操作约定写进系统提示词和中途注入。Gemini CLI 的提示词约 3.9K 词，规定“调研 → 策略 → 执行”生命周期、“计划 → 行动 → 验证”循环，还从第 30 轮起挂一个自适应 LLM 循环检查器。Codex 约 3.3K 词，固化 rg-first 搜索、并行读写批处理、定向测试等规则。OpenCode 约 1.5K 词，要求优先用专用工具而不是 shell、批量并行读、所有编辑走 `apply_patch`。Claude Code 规定工具选择（先读后改、优先专用搜索/文件工具而非 Bash）、子 agent 委派标准，并在执行中反复注入 `<system-reminder>` 块。DeepSeek Harness 鼓励并发子 agent 卸载上下文，并在连续 3、5、8 次相同工具调用后注入提醒。就连轻量的 Pi，也明确要求用 `read` 而不是 `cat`/`sed`、用 `edit` 做定向替换。

**A2：专用的动作与观测接口。** 主流 harness 把日常操作包成几十个内置工具，通过 MCP 再挂上领域特定的交互层（比如桌面 GUI 控制）。目的是给模型一个比裸终端“更安全、更好消化”的接口，降低探索开销。默认会话里，Codex 暴露 23 个可调用入口、Gemini CLI 16 个、Claude Code 22 个、DeepSeek Harness 34 个、OpenCode 10 个、Pi 4 个。大多数 harness 还在提示词或工具描述里要求优先用专用工具。

**A3：阈值驱动的上下文管理。** 主流 harness 把对话历史当成只增不减的日志，模型没有任何剪枝或重排的手段；为了不超窗口，它们把“逐输出截断 + 被动阈值触发压缩”组合起来。Codex 在 90% 窗口触发 LLM 总结；DeepSeek Harness 把超过 8,192 字符的工具输出剪掉中段，在 80% 压力时结构化总结并保留 16% 尾部；Gemini CLI 把阈值压缩和对 256 KiB 以上历史工具响应的掩码配对；Claude Code 在接近窗口上限（约 window − 33K）时自动总结；OpenCode 在输入溢出时总结并保留近期尾部；Pi 在 window − 16,384 时总结。

论文还点出一个反直觉的行业事实：**基础模型一直在进步，主流 harness 却没有变轻。** 对生产级编码 agent 的纵向审计显示，隐藏的指令栈——尤其是工具定义——在多数被审计的 agent 里随版本显著膨胀。与此同时，harness engineering 和自动 harness 进化这两条线，仍在往同一个方向加东西：预先注入环境、验证与风控中间件、执行守卫、定制控制流。论文由此提出一个反向的问题：**如果把策略、动作接口、上下文管理这三个跨度的外部规定同时拿掉，frontier 模型上会发生什么？**

![主流 harness 的体检](images/fig03-harness-audit.png)

*图 3：审计结果的可视化（论文表 1 的七套 harness）。静态前缀从约 1.2K 到 15.1K token 不等，默认工具从 4 个到 34 个不等；Freehand 只有约 0.35K 前缀和 1 个 bash，并把上下文管理交给模型自己。*

## 03 | Freehand：shell、memory、meter

Freehand 的回答就三样东西，和一句“其余归你”。

**描述性的约 200 词提示词（A1）。** 它只描述执行循环怎么运转、有什么接口和上下文编辑能力、状态栏里会出现哪些资源指标，不规定工作流、编码约定或工具偏好，也不注入运行时提醒。提示词原文（附录 B，跨所有模型和基准完全相同）：

```text
You are a coding agent. You run inside a minimal framework: one loop that
sends this conversation to you, executes the tools you call, and appends
their results. Nothing else is decided for you. How you approach the task,
how you use your context, and so on are all yours to manage. We do not
restrict how you complete the task; your goal is to complete it as
efficiently and accurately as possible, giving it your best effort.

Tool: bash.

Your editable context is stored in {transcript_path}. The framework writes
it after every turn. You can edit it to remove, shorten or reorganize
anything; if the file changes, your version is what gets sent next. Good
context management should reduce overhead and remove irrelevant information
so you can stay more focused and do better work. To view an image, add it
as {image_part} to {transcript_path}; you will see it on the next turn.

After each turn the framework appends one line with the turn number, the
current context size, tokens and cost so far, and elapsed time. When the
task is done, reply without calling a tool: that reply ends the task, so
say what was produced and where.
```

**单一 bash 原语（A2）。** 只有一个函数工具 `bash(command, timeout_s?)`，没有任务相关的包装或辅助工具；不回工具调用、直接回复就干净地结束循环。默认超时 120 秒，但模型可以给任何一条命令指定 1 到 86,400 秒之间的超时（比如给长科学仿真或全系统构建写 1800 秒）。它用的是一门模型本就流利的语言，是一个图灵完备的执行原语：可以自由调用系统工具和软件库，可以按问题的粒度现场写脚本、造领域工具。

**直接自管上下文 + 成本反馈（A3）。** 活跃的对话历史以可变的 JSON 文件 `transcript.json` 放在环境里，模型可以直接检查、剪枝、压缩、重排历史轮次和臃肿输出。关键在于它用的是 provider 的**原生消息格式**：连“看图”都不需要专用图像工具——模型通过 bash 把截图或图表 base64 编码，作为原生 image block 插进 `transcript.json`，下一轮就能看见，不需要时再用同样的方式删掉。每轮结束，harness 追加一行状态脚注，报告轮次、当前上下文大小、累计 token 与成本、已用时间。

三样东西合起来，论文的概括是：**一个通用机制替代了许多专用机制**——文件工具、图像查看器、压缩器、记忆接口、GUI 工具包——同一套 harness 跨终端、科学计算、知识工作、GUI、工作流五类任务，不需要任何领域特定工具。Freehand 并没有往 agent 循环里加新组件；“它改变的是循环里由谁来做决定，并把做决定的手段交给模型。”

![Freehand 的三件事](images/fig04-freehand-design.png)

*图 4：Freehand 的模型侧表面只有约 200 词提示词、单一 bash 接口、一行每轮状态脚注。左边是它拿走的（预设工作流、专用工具、阈值压缩），右边是它给出的（自定超时、可编辑 transcript、显式成本）。*

## 04 | 主结果：更好、更便宜、更快

论文在 5 个基准、3 个模型上跑了 11 个设置，全部开高推理强度。基准覆盖了 agent 任务的五个典型面：

- **Terminal-Bench 4**：63 个系统/安全类终端任务；
- **Terminal-Bench Science**：70 个科学计算任务；
- **Agents' Last Exam（ALE）**：105 个研究/工程任务；
- **OSWorld 2.1**：108 个 Ubuntu 桌面 GUI 任务；
- **AutomationBench**：600 个企业工作流任务。

对照的是每个模型的 first-party harness（Codex / Claude Code / Gemini CLI），外加 OpenCode、Pi、DeepSeek Harness，以及在 Terminal-Bench 4 上的最小 bash 基线 mini-swe-agent。整套评测跨 191 个评测轮（每个基准 2–5 个独立轮次），Freehand 的跨轮分数标准差 0.2–4.0 pp。

先看汇总（论文图 3，10 个 GPT-6-astra 与 Claude Opus 5.5 设置的平均）：

| Harness | 平均分 | 每任务成本 | 归一化净时间 |
|---|---|---|---|
| **Freehand** | **63.2%** | **$3.23** | **31.7 min** |
| First-party（Codex/Claude Code） | 58.4% | $6.70 | 33.0 min |
| Pi | 59.3% | $4.49 | 36.5 min |
| DeepSeek Harness | 57.4% | $12.76 | 35.1 min |
| OpenCode | 56.8% | $5.16 | 32.0 min |

![主结果三块板](images/fig05-main-results.png)

*图 5：10 个 GPT-6-astra / Claude Opus 5.5 设置的平均。三块板分别是分数、每任务成本、归一化净时间；Freehand 在第一块最高，后两块最低。*

更严格的说法是：**11 个设置里，Freehand 在每一个设置上都同时是最高分和最低成本**，没有例外。相对 first-party harness，平均 +5.1 pp、成本降 49%（$3.73 vs $7.34，逐设置降 30%–74%）。其中 OSWorld 2.1 的对比尤其说明问题：Freehand 只有 bash，却打赢了自带桌面 GUI 工具栈的官方 harness——Astra 上 76.2%、$3.96、12.0 分钟，Opus 上 80.1%、$2.09、15.5 分钟，大约是 first-party 成本的四分之一、运行时的一半。

完整的逐设置表（论文表 2），按基准拆成五张，手机上更好读：

**Terminal-Bench 4**（63 个系统/安全任务，5 轮）

| 模型 | Harness | 分数 (%) | 成本 ($) | 时间 (min) |
|---|---|---|---|---|
| GPT-6-astra | Codex | 54.6 | 5.88 | 19.0 |
| | OpenCode | 54.3 | 5.33 | 21.2 |
| | mini-swe-agent | 53.7 | 4.21 | 19.2 |
| | Pi | 51.1 | 3.89 | 19.6 |
| | DeepSeek Harness | 51.1 | 16.24 | 33.2 |
| | **Freehand** | **57.1** | **3.12** | **18.7** |
| Claude Opus 5.5 | Claude Code | 54.9 | 4.91 | 43.6 |
| | OpenCode | 48.9 | 4.38 | 43.1 |
| | Pi | 57.1 | 5.23 | 47.4 |
| | DeepSeek Harness | 57.5 | 4.10 | 35.3 |
| | **Freehand** | **61.9** | **3.38** | **39.3** |
| Gemini 4 Carbon | Gemini CLI | 49.5 | 13.72 | 108.1 |
| | **Freehand** | **57.1** | **8.76** | **107.9** |

**Terminal-Bench Science**（70 个科学计算任务，3 轮）

| 模型 | Harness | 分数 (%) | 成本 ($) | 时间 (min) |
|---|---|---|---|---|
| GPT-6-astra | Codex | 58.1 | 12.99 | 35.3 |
| | OpenCode | 61.0 | 9.96 | 47.7 |
| | Pi | 62.9 | 8.96 | 47.4 |
| | DeepSeek Harness | 52.9 | 56.56 | 68.2 |
| | **Freehand** | **63.8** | **7.71** | **58.9** |
| Claude Opus 5.5 | Claude Code | 54.3 | 12.86 | 132.9 |
| | OpenCode | 39.5 | 9.36 | 115.6 |
| | Pi | 47.1 | 11.02 | 164.1 |
| | DeepSeek Harness | 49.5 | 12.23 | 110.3 |
| | **Freehand** | **55.2** | **8.16** | **129.7** |

**Agents' Last Exam**（105 个研究/工程任务，3 轮）

| 模型 | Harness | 分数 (%) | 成本 ($) | 时间 (min) |
|---|---|---|---|---|
| GPT-6-astra | Codex | 63.6 | 4.45 | 13.4 |
| | OpenCode | 63.6 | 3.73 | 17.9 |
| | Pi | 66.5 | 2.62 | 14.8 |
| | DeepSeek Harness | 60.3 | 7.86 | 17.6 |
| | **Freehand** | **67.5** | **1.92** | **14.3** |
| Claude Opus 5.5 | Claude Code | 62.2 | 2.29 | 31.2 |
| | OpenCode | 63.7 | 2.64 | 27.9 |
| | Pi | 62.1 | 1.46 | 27.0 |
| | DeepSeek Harness | 63.9 | 2.26 | 28.5 |
| | **Freehand** | **66.5** | **1.16** | **25.6** |

**OSWorld 2.1**（108 个 Ubuntu GUI 任务，3 轮）

| 模型 | Harness | 分数 (%) | 成本 ($) | 时间 (min) |
|---|---|---|---|---|
| GPT-6-astra | Codex | 68.3 | 14.94 | 23.2 |
| | OpenCode | 70.9 | 12.34 | 25.3 |
| | Pi | 72.0 | 8.17 | 20.1 |
| | DeepSeek Harness | 66.8 | 19.58 | 27.4 |
| | **Freehand** | **76.2** | **3.96** | **12.0** |
| Claude Opus 5.5 | Claude Code | 74.9 | 7.49 | 28.2 |
| | OpenCode | 70.9 | 2.72 | 17.2 |
| | Pi | 72.9 | 2.77 | 21.7 |
| | DeepSeek Harness | 77.8 | 7.52 | 26.0 |
| | **Freehand** | **80.1** | **2.09** | **15.5** |

**AutomationBench**（600 个企业工作流任务，2 轮）

| 模型 | Harness | 分数 (%) | 成本 ($) | 时间 (min) |
|---|---|---|---|---|
| GPT-6-astra | Codex | 44.8 | 0.89 | 2.2 |
| | OpenCode | 44.5 | 0.90 | 2.6 |
| | Pi | 47.8 | 0.59 | 2.0 |
| | DeepSeek Harness | 43.8 | 1.00 | 3.6 |
| | **Freehand** | **49.5** | **0.56** | **2.0** |
| Claude Opus 5.5 | Claude Code | 47.9 | 0.27 | 1.0 |
| | OpenCode | 51.0 | 0.22 | 1.1 |
| | Pi | 53.3 | 0.20 | 0.9 |
| | DeepSeek Harness | 50.8 | 0.24 | 1.3 |
| | **Freehand** | **54.4** | **0.19** | **0.9** |

几个值得单独的读法：

- **对第三方 harness 同样是严格支配。** 所有 10 个 Astra/Opus 设置上，Freehand 的分数和成本都优于 OpenCode、Pi、DeepSeek Harness。对 DeepSeek Harness，逐设置领先 +2.3 到 +10.9 pp（平均 +5.8），成本低 18%–86%（平均 75%：$3.23 vs $12.76）。
- **“工具少”不是解释。** 那个同样只给 bash 的 mini-swe-agent，在 Terminal-Bench 4 上比 Freehand 低 3.5 pp、成本高 35%（$4.21 vs $3.12）——因为它虽然工具少，却仍然把工作流、超时、历史“定死”了。
- **速度不是靠少做事换来的。** 在受控的 5 路并跑重测里（同机、同 API、同时间窗，44 个共同任务、440 次试验），Freehand 平均 6.25 分钟（1.00×），同时平均分最高 69.1%；Pi 7.24 分钟（1.17×）、Codex/Claude Code 7.18 分钟（1.22×）、DeepSeek Harness 6.89 分钟（1.28×）、OpenCode 8.70 分钟（1.62×）。

## 05 | 增益从哪来：三条成本来源与受控消融

“更好”和“更便宜”同时发生，值得追问机制。论文把 49% 的成本下降拆成三条，每条都对应 A1–A3 中的一条轴：

**第一条：没有规定流程的开销（A1）。** 不再被迫满足外部流程、统一的“仪式”和反复的运行时提醒，模型不再花轮次去“走流程”；它按任务结构和难度自己安排节奏，用更少、密度更高的轮次收敛到解。

**第二条：用直接命令和脚本替代碎片化工具调用（A2）。** 这一步同时省了两笔钱。第一笔是每轮都要付的静态前缀：主流 harness 的 5.2K–15.1K token 前缀，在 Freehand 里只有约 0.35K（−93% 到 −98%）。第二笔更隐蔽：通用执行原语把“交互模式和抽象粒度”的选择权还给模型，模型可以直接站在底层系统生态上写代码、造工具，按问题自然的抽象层级解决，从而避开受限工具空间导致的绕路和多轮试错。跨 11 个设置，累计输入 token 相对 first-party 下降 44%–91%：OSWorld Astra 从 12.66M 降到 1.11M（−91%），ALE Astra 从 2.70M 降到 0.59M（−78%），TB4 Astra 从 3.32M 降到 0.99M（−70%）。

**第三条：按时间跨度选择性整理工作记忆（A3）。** 短任务上（AutomationBench，约 14 轮），上下文本来就小，99.8% 的任务完全不碰历史——零管理开销，却因为每轮更精简而省下 51%–67% 的 token。长任务上（多小时的科学计算），主动整理把 Opus 的累计输入从 24.54M 压到 8.92M（−64%），收益远远盖过局部缓存重建的成本。

为了确认这三条不是“跑分器差异”，论文在**同一套 Freehand 循环内部**做了受控消融（GPT-6-astra，ALE 3 轮、TB4 5 轮）：

| 变体 | ALE 分数 | ALE 成本 | TB4 分数 | TB4 成本 |
|---|---|---|---|---|
| Freehand | 67.5% | $1.92 | 57.1% | $3.12 |
| 去掉上下文自管（改 90% 阈值压缩） | 67.7% | $2.28 (+19%) | 56.8% | $3.35 (+7%) |
| 装回 Codex 提示词 + 专用工具 | 63.7% (−3.8 pp) | $3.23 (+68%) | 54.6% (−2.5 pp) | $4.78 (+53%) |
| mini-swe-agent（只给 bash 但定死流程） | — | — | 53.7% (−3.5 pp) | $4.21 (+35%) |

这张表把账算得很清楚：

- **去掉上下文自管**，准确率统计上不变（ALE 上 90% TOST 区间完全落在 ±3 pp 等价边界内），但每任务成本升 19%（ALE）、7%（TB4），累计输入 +56%、+41%。也就是说——**能力增益和大部分成本节省来自策略与执行自由，上下文自管是在长程任务上进一步省钱。**
- **只把 Codex 的提示词和工具装回 Freehand 循环**，准确率掉、成本大涨。ALE 掉 3.8 pp、成本 +68%（输入 0.59M → 1.33M）；TB4 掉 2.5 pp、成本 +53%（输入 0.99M → 2.11M）。论文的结论很直白：**规定性的提示词和专用工具，是分数损失和成本膨胀的主要来源。**
- **mini-swe-agent** 说明“简单”不等于“交还”。它也只给 bash，但一个六步 SWE 清单和一个硬编码的 30 秒超时，让它低 3.5 pp、贵 35%，且跨轮标准差几乎翻倍（±5.5 vs ±3.0）。

![成本从哪来](images/fig06-cost-sources.png)

*图 6：三条成本来源。静态前缀（A2）是一次性、每轮都付的“税”；规定流程（A1）是轮次级开销；上下文自管（A3）则在长任务上把累计输入压下来。*

![受控消融](images/fig07-ablations.png)

*图 7：同一套 Freehand 循环内的因子消融。装回 Codex 提示词 + 工具会同时拉低分数、抬高成本；去掉上下文自管准确率不变但更贵；mini-swe-agent 证明“工具少但流程定死”仍会吃亏。*

## 06 | 从拐杖到牢笼：弱模型与 frontier 的能力反转

如果论文只是“在 frontier 上更强”，那它还不够特别。真正的主菜是**同一批预设，在弱模型上仍然有用，在 frontier 上开始有害**——这就是标题里的“苦涩教训”。

论文的检验很干净：在同一个 Terminal-Bench 4 上，把弱模型和 frontier 模型分别配各自 first-party harness，对比 Freehand（论文图 5、表 7）。结果是一条整齐的分界线：

| 档位 | 模型（first-party harness） | first-party | Freehand | Δ |
|---|---|---|---|---|
| 弱 | GPT-6 Sol（Codex） | 34.9% | 29.2% | −5.7 pp |
| 弱 | Claude Sonnet 5.5（Claude Code） | 41.6% | 34.9% | −6.7 pp |
| 弱 | DeepSeek V4.1 Flash（DeepSeek Harness） | 28.9% | 23.8% | −5.1 pp |
| frontier | GPT-6-astra（Codex） | 54.6% | 57.1% | +2.5 pp |
| frontier | Claude Opus 5.5（Claude Code） | 54.9% | 61.9% | +7.0 pp |
| frontier | Gemini 4 Carbon（Gemini CLI） | 49.5% | 57.1% | +7.6 pp |

弱模型上，first-party harness 一致领先 5.1–6.7 pp；frontier 上，顺序完全反过来。更关键的是，**反转不是“弱 harness 实现差”造成的**：同一份 DeepSeek Harness（0.2.2rc2），在 DeepSeek V4.1 Flash 上比 Freehand 高 5.1 pp，在 GPT-6-astra 上却低 6.0 pp、在 Claude Opus 5.5 上低 4.4 pp——同一个 harness，10 个 frontier 设置平均落后 5.8 pp。差异来自模型能力，而不是某一个 harness 的工程质量。

论文没有停在“看，顺序反了”。它在同样的 63 个 TB4 任务上做了**差中差（DiD）交互检验**，直接检验“反转”是否显著：

| 家族 | 弱模型 Δ | frontier Δ | 反转幅度（DiD） | 显著性 |
|---|---|---|---|---|
| Claude（Sonnet 5.5 → Opus 5.5） | −6.7 pp | +7.0 pp | +13.7 pp | p < 0.001 |
| GPT-6（Sol → astra） | −5.7 pp | +2.5 pp | +8.3 pp | p ≈ 0.05 |
| 合并两家族 | −6.2 pp | +4.8 pp | +11.0 pp | p < 0.001 |

Claude 家族的反转是干净的 +13.7 pp（95% CI [+4.1, +23.5]）；GPT-6 家族是 +8.3 pp，正好卡在 63 个二元任务的 5% 边界上（符号翻转 p = 0.052、配对 t 检验 p = 0.044）；合并 +11.0 pp（95% CI [+3.7, +18.6]）。再加上 DeepSeek 那条独立的第三方反转（同 harness 在弱模型 +5.1、在 frontier −6.0/−4.4，摆动 9.5–11.1 pp），“拐杖变牢笼”就从叙事变成了统计上站得住的结论。

![拐杖到牢笼](images/fig08-crutch-cage.png)

*图 8：Terminal-Bench 4 上的能力反转。弱模型一侧，first-party harness 领先 5.1–6.7 pp；frontier 一侧，Freehand 反超 2.5–7.6 pp。DiD 检验把这次反转测成了显著（Claude 家族 +13.7 pp，合并 +11.0 pp）。*

## 07 | 轨迹层面：模型自己决定时发生了什么

分数和成本之外，论文还从请求级日志里读出了三个行为变化，解释了“为什么更好、也更便宜”。

**一、任务适配的程序化执行。** 拿到 bash 后，frontier 模型会按问题的粒度现场造探针、写解析器、搭验证管线。在 ALE（Astra）上，Freehand 有 **85.1%** 的调用执行的是多阶段管线或定制 Python 脚本，Codex 只有 **51.5%**。这不是“工具更少所以更笨”，而是“工具更通用所以更贴近问题”。

**二、消除了轮询和提醒循环。** Codex 在 ALE 上平均每任务有 **11.6 次** `write_stdin` PTY 轮询，Freehand 是 **0** 次。Claude Code 跨基准每任务注入 **38–199 条**运行时提醒，在命令数相同时几乎把模型轮次翻倍。这些轮次本身不产生解题价值，却在每一步收 token 和时间的费。

**三、按时间跨度自适应地整理记忆。** 上下文编辑率随任务变长平滑上升：AutomationBench（约 14 轮）只有 0.2%，Terminal-Bench Science（63–110 轮）到 58.6%–64.3%，GUI 的 OSWorld 2.1（约 60 轮）到 77.8%–91.7%——在 GUI 上，模型还直接用 `transcript.json` 插入和剪裁裁剪后的截图。一个代表性案例是 TB-Science 的 microarch-modeling：GPT-6-astra 在六个子任务边界把臃肿的仿真输出剪掉、把代理模型进度 checkpoint 到磁盘，做了六次锯齿状复位，峰值上下文被压到 **48.7K**（复位时低到 6.9K），104 轮、$8.60 完成；Codex 不压缩地爬到 **241.6K**，114 轮、$25.13（成本 −66%）。

![行为变化](images/fig09-behavior-shifts.png)

*图 9：三个行为变化。左：上下文编辑率随任务变长单调上升，GUI 任务最高；右：microarch 任务上 Freehand 的锯齿状上下文（六次复位、峰值 48.7K）对比 Codex 的单调爬升（241.6K），同样的活干完，成本低 66%。*

## 08 | 三个案例：工具锚定、固定超时、假拒绝

论文用跨 191 个评测轮的配对轨迹，给出三个非常具体的“预设如何拖后腿”的故事（论文图 7）。它们比任何平均值都更能说明机制。

**案例一：专用工具把模型锚在受限的动作空间里（OSWorld 2.1 & ALE）。** 即便容器或虚拟机给了完整终端权限，细粒度工具仍会把模型拽进低效的交互空间。OSWorld 上，20 多个桌面工具让 Codex 陷入成百上千次“截图—点击—看图”的轮次：Task 029 用了 202 轮、$19.53，得分 0.00；Task 038 用了 545 轮、$72.68。Freehand 只握着 bash，却写出脚本配合裁剪后的视觉检查（把裁剪截图 base64 编码进 `transcript.json`）：同样的 Task 029，0.96 分、25 轮、$2.00；Task 038，1.00 分、36 轮、$1.52。即便是纯 GUI 的订火车票任务（Task 065），Freehand 脚本批量调用 pyautogui 并做本地校验，Astra 上 $9.95 通过（Codex $57.45 失败），Opus 上 $3.62 通过（Claude Code 931 轮、$34.55）。

文件读取是另一个同构的例子。ALE 的 `sec_10k_financial_parsing`：OpenCode 让模型优先用专用 `read` 工具，而这种包装只能把整份 PDF 直接灌进对话——第 3 轮一次调用就把 78 页申报文件整个读进上下文，之后每次调用都要背着并重复支付这份巨大的 token。结果 44 次调用、9.09M 输入 token、$13.09。Freehand 反过来：先在磁盘上用 `pdftotext` 批量转换，再 `grep`/`sed` 只把目标报表片段送进上下文——27 次调用、1.16M token、$2.66，零上下文编辑，最终分数几乎相同（0.915 vs 0.914）。

**案例二：交还控制权，而不是单纯“做减法”（TB4 & Science）。** mini-swe-agent 同样只给 bash，却更低分、贵 35%，因为它**不给控制权**：硬编码的 30 秒超时打断了 60%（38/63）的 TB4 任务，逼模型转后台、反复轮询日志。在 `ctr-optimization` 上，Freehand 按负载设置 `timeout_s`，一次调用最长等 24 分钟，42 次调用、$2.28 收工；mini-swe-agent 轮询 334 次、共 403 次调用、$70.77（5 轮均值 $3.92 vs $45.99，12 倍）；它的六步模板还在 `kv-live-surgery` 上导致提前退出或修复后回归（2/5 vs Freehand 5/5）。主流 harness 也一样：Codex 的早返回交互终端把 `ctr-optimization` 推向 5 轮均值 $58.68（Freehand 的 15 倍）；在 `ambient-rna-correction` 上，Codex 触发 104 次 `write_stdin` 轮询花 $9.13，Claude Code 的 120 秒截断加 127 条预算提醒烧掉 298 轮、$8.83——两者得分都是 0.00（3 轮均值 $7.99、$12.16，各只过 1/3），而 Freehand 同步跑似然拟合，两个模型上都是 3/3（3 轮均值 $4.82、$8.06）。

**案例三：厚重的 harness 提示词诱发良性任务的假拒绝，并强化对用户的依赖（ALE）。** 在良性的结构生物学任务 `zdock`（给蛋白二聚体对接位姿打分）上，原生 Codex 在第一轮就拒绝，3/3 轮（0.00）；Freehand 3/3 通过。论文做了一个单变量受控消融确认原因：保持 Freehand 的接口和循环不变，只把 Codex 的系统提示词换进来——尽管里面没有任何生物安全条款——就触发了 10/10 次第一轮拒绝，而未改动的 Freehand 是 10/10 次通过。类似的，`ff5_public_reconstruction` 在论文链接遇到 HTTP 403 时，所需数据其实全部公开可得，但面向产品的“依赖用户”倾向让 Codex 在第一轮就停下、3/3 轮请求 PDF（0.00）；Freehand 则自主转向 SEC 申报和 Kenneth French 档案，重建全部五因子序列（3/3，平均 0.96）。

![工具锚定](images/fig10-tool-anchoring.png)

*图 10：专用工具锚定 vs. 模型自写自动化。OSWorld 的 GUI 任务上，Codex 为每个动作、截图、看图各花一次调用；Freehand 把它批处理成一段自写脚本，顺带剪掉旧截图。ALE 的 PDF 任务上，OpenCode 的 read 工具把整份 78 页文件灌进上下文并反复重发，Freehand 用 pdftotext + grep 只取片段。*

![固定超时与假拒绝](images/fig11-timeout-refusal.png)

*图 11：左：硬编码 30 秒超时把“等一次”变成 334 次轮询；Freehand 自己设超时，一次调用等 24 分钟。右：只把 Codex 的提示词换进 Freehand，就让一个良性任务的 10/10 次运行全部第一轮假拒绝，而未改动的 Freehand 10/10 通过。*

## 09 | 与已有工作的关系

论文把自己放在三条线的交叉处。

**Harness engineering 与自动进化。** 主流 agent 研究沿着 ReAct 的 observe–reason–act 循环，在模型外面堆更丰富的外部先验和预设抽象：专用 agent–computer 接口、多工具编码与分层 GUI 平台、步级动作验证器、生命周期验证机制和独立评审。自动进化的那条线（Meta-Harness、Agentic Harness Engineering 等）则从执行轨迹里自动搜索 harness，或用反馈门控的编辑去“训练”外部文本状态（如 SkillOpt）。论文对这条线的批评很具体：Zhao 等报告，基准特定的验证和交付约束、以及进化中固化的冲突工作流，会造成严重的跨任务退化。**这条线一直在“手工造或自动搜更重的外部预设”；论文主张的是相反的方向：把控制权还给 frontier 模型。**

**Harness 对性能的影响。** 并行工作里，Zhang 等发现 harness 选择有时能压过模型差异、甚至反转排名，据此论证外部控制仍是强模型也无法消除的长程瓶颈；Hu 等（评测非思考型开源模型）认为复杂 harness 会放大开放式任务上的能力。论文的实验直接挑战这个结论：**对 frontier 推理模型，在 harness 层给足自主权反而更强。** 有意思的是，论文认为这些发现其实与自己的假设一致——它们评测的是弱模型，外部预设对弱模型仍是拐杖。

**重新审视厚重的 harness 预设。** 最近少数研究开始质疑重预设，但都局限在窄场景：Patel 等用 Python 代码替代 JSON 工具调用，但仍限于在函数调用基准上调用预定义桩；另外两项分别研究数据分析、自主 MLE 单一领域，发现重型手工外层编排收益递减，但它们把主流编码 harness 当基线，没有质疑 harness 内部的预设本身；Li 等比较现成 harness 在不同模型上的表现，把这些现象框定为“模型–任务相关的经验拟合”，主张逐设置挑选现成 harness，而不是重新思考 harness 范式。论文的区别是：**跨越多个领域和能力档位、直接演示“从拐杖到牢笼”的反转**，并据此主张 harness 设计本身要从“弥补模型局限”转向“释放模型原生能动性”。

## 10 | 证据边界：哪些结论成立，哪些还没有

这篇论文的结论很强，但作者对边界写得很克制，而且给了完整的统计附录（附录 G/H）。下面这些点，读数字和引用结论时都值得盯住。

| 论文已支持 | 尚未建立 |
|---|---|
| 5 个基准、3 个 frontier 家族、11 个设置：Freehand 在每个设置上同时最高分、最低成本 | 任意模型家族、任意规模、任意训练配方都成立 |
| 相对 first-party 平均 +5.1 pp、成本 −49%，11/11 显著性（符号检验 p ≈ 0.001） | 绝对数字在任何部署、任何定价下都能复现 |
| 相对第三方同样全胜；对“逐设置最强基线”仍 +2.7 pp、成本 −38.6% | 对未评测的 harness 也成立 |
| 留一基准检验下增益稳定在 +4.80 到 +5.52 pp、成本降 40.0%–54.2% | 换一套基准权重、换一批任务，结论不变 |
| 能力反转在 TB4 的 63 个共享任务上 DiD 显著（合并 +11.0 pp，p < 0.001） | “拐点”在何处、由模型规模/推理预算/任务跨度中的哪个变量决定 |
| 受控消融把分数损失归因于规定性提示词与专用工具，成本节省归因于策略/执行自由 + 长程记忆整理 | 这些归因没有其他混杂因素；任务难度、领域知识也在起作用 |
| 弱模型上 first-party harness 领先 5.1–6.7 pp | 所有弱模型都如此；弱端的领先幅度因模型而异 |
| 单个大基准（N ≥ 105：AutomationBench、OSWorld、ALE）上逐对分数优势大多显著 | 小基准（TB4 N=63、TB-Science N=70）上逐对 2–6 pp 差异各自独立显著 |
| 运行时优势由受控 5 路并跑独立佐证（Freehand 1.00×，其余 1.17×–1.62×） | 所有硬件、所有 API 端点、所有时间窗下都保持同样的排序 |

具体来说，有十个口径需要提醒：

1. **“更好、更便宜、更快”是汇总级结论。** 逐设置看，成本优势巨大且几乎普遍，但小基准上的分数差（2–6 pp）单独看往往落在噪声里；论文正是用跨基准分层检验来处理这一点。引用时最好带“平均”二字。
2. **速度是归一化 + 受控重测两条腿。** 主表的运行时经过 API 漂移、主机硬件代际、并发度归一化；这一做法本身可质疑。好在附录 H.2 的 5 路并跑（同机同 API 同时间窗）独立复现了排序，这是比归一化更硬的证据。
3. **+5.1 pp 是 11 个设置、first-party 对照的平均。** 只算 10 个 Astra/Opus 设置是 +4.9 pp（63.2% vs 58.4%）；$3.23 vs $6.70（约 −52%）是 10 设置的汇总，$3.73 vs $7.34（−49%）才是 11 设置的汇总。这两个口径不要混用。
4. **“工具少”不是充分条件。** mini-swe-agent 也是单 bash，却更差更贵；论文的控制变量恰恰是“是否把流程、超时、历史也交还”。把 Freehand 的成功归因于“简”，会漏掉“交还控制权”这一半。
5. **上下文自管主要省的是长程任务的成本。** 短任务上 99.8% 根本不触发编辑；去掉自管，准确率统计上不变（ALE 上 90% TOST 区间落在 ±3 pp 等价边界内），成本才升 7%–19%。所以别把“自管记忆”说成准确率的来源。
6. **crutch-to-cage 的“cage”是相对 frontier 而言的。** 论文用的是未公开评测的“frontier 模型 + 高推理强度”；换更小的、或非思考型的 frontier 模型，拐点位置可能移动。论文把“拐点在哪”明确列为未来工作。
7. **弱模型对照来自同家族、同 first-party harness。** GPT-6 Sol vs GPT-6-astra、Sonnet 5.5 vs Opus 5.5 的配对很干净；但 DeepSeek V4.1 Flash 是自托管部署、无公开 API 定价，成本那一列被省略，只比较了运行时间和累计输入 token。
8. **“frontier 全胜”依赖任务集。** 11 个设置里有些分数差很小（如 TB-Science Opus +0.9 pp）；论文诚实地把这类归到“跨基准分层检验显著”，而不是声称每个设置单独显著。
9. **基准和模型都是 2026 年的快照。** 论文的“frontier”是 GPT-6-astra、Claude Opus 5.5、Gemini 4 Carbon 这一代；harness 版本也都按评估时的最新默认版本锁定。换一代模型或换一版 harness，绝对数字会变；论文的主张是“方向随能力反转”，而不是“这些数字永久成立”。
10. **安全边界不在 harness 里，在环境里。** 论文强调 Freehand 只在隔离容器/虚拟机里跑，权限和沙箱由执行环境强制，不由提示词规则兜底。把“harness 少做决定”误读成“可以少做安全约束”，是最危险的误读。

![证据边界](images/fig12-evidence-boundary.png)

*图 12：论文支持的是“在受控设置下，把 A1–A3 的决定交还模型，会让 frontier agent 更好、更便宜、更快，且方向随能力反转”；不支持“任意模型、任意 harness、任意部署都如此”。*

## 11 | 工程启示与结论

把这篇论文落到工程上，有几条可以直接用。

**一、先问“这个预设什么时候会挡路”。** 每一个硬编码的决定——固定超时、强制工作流、专用工具、阈值压缩——都可以问：它能预防什么错误？它又会挡掉哪些基于任务证据的正确调整？模型越强，后者的权重越高。这条问题本身就是一份设计审查清单。

**二、把“杠杆”和“决定”一起交还。** 只删预设不够。论文的洞察是：一个只剩 shell、却仍被固定超时和只增不减的历史困住的模型，依然没法决定“这条命令能等多久、该忘掉什么、何时值得为进度付费”。**交还一项决定，前提是把做这项决定的手段也交出去**——自定超时、可编辑的原生格式 transcript、显式成本仪表。

**三、用“原生格式 + 通用原语”最大化复用。** transcript 用 provider 原生消息格式，于是“看图”不需要图像工具；“剪枝/压缩/checkpoint”全部复用同一个 bash。一个通用机制替代许多专用机制，同一套 harness 跨五类任务、零领域工具。这对维护成本的降低，可能比 benchmark 分数更实在。

**四、把安全边界放在环境里，不放在提示词里。** 论文反复强调：权限、沙箱、总预算限制“能做什么”，不规定“该怎么做”。把解题决定交给模型，把安全边界交给操作系统级的沙箱和权限系统——这是一个清爽的责任划分，也是论文认为 Freehand 能与安全基础设施自然结合的原因。

**五、评测要能看出“谁在做决定”。** 如果你的评测只报端到端分数，你就分不清提升来自“模型更强”“预设更少”还是“某个工具更好用”。论文给的模板是：受控因子消融（w/o self-management、+first-party prompt+tools、mini-swe-agent 式最小基线）+ 受控并跑重测 + 能力分档对照 + 轨迹级行为统计。这套组合拳，比单一跑分有信息量得多。

**六、对 harness 进化的含义。** 如果“越强越少决定”成立，那么“自动搜索更重的 harness”这条路在 frontier 上可能是负收益的。论文的相关工作里已经引到“进化出的基准特定验证与冲突工作流造成跨任务退化”的证据。一个可检验的推论是：harness 进化应当优化“交还哪些决定、留下哪些边界”，而不是一味增加外部控制。

**七、注意拐点，别一刀切。** 论文没有说“所有模型都该用最薄的 harness”。弱模型上 first-party harness 仍然赢 5.1–6.7 pp。现实做法是：**按模型能力分档配置 harness 厚度**，而不是用一个“最先进”的 harness 套所有模型。这也正是论文把“拐点在哪”列为第一项未来工作的原因。

最后，回到标题。Sutton 的“苦涩教训”讲的是：人类精心编码的知识，一开始有用，最终会被通用方法超越。这篇论文把它带到了 harness 层：**人类精心设计的提示词、工具集、超时、压缩规则，一开始有用，随着模型变强，会被模型自己的运行时判断超越。** Freehand 的贡献不在于“又一个更简单的 agent”，而在于它把这句话变成了一条可测的、带统计检验的能力反转，并给出了一个“把决定连同杠杆一起交还”的具体配方。

一句话总结：**模型越强，harness 该替它做的决定越少。** 而在弱模型上，拐杖仍然有用——所以真正的工程问题不是“要不要预设”，而是“对当前这代模型，预设的边界应该画在哪里”。

---

## 参考文献

1. Z. Zeng, Y. Zhao, M. Tian, et al. Freehand: The Bitter Lesson Comes to Agent Harnesses. arXiv:2612.02442v1, 2026.
2. R. S. Sutton. The Bitter Lesson. 2019. http://www.incompleteideas.net/IncIdeas/BitterLesson.html
3. S. Yao, J. Zhao, D. Yu, et al. ReAct: Synergizing Reasoning and Acting in Language Models. ICLR, 2023.
4. OpenAI. Codex CLI: Lightweight coding agent that runs in your terminal. github.com/openai/codex, 2026.
5. Anthropic. Tools reference — Claude Code documentation. 2026.
6. Google. Gemini CLI: An open-source AI agent that brings the power of Gemini directly into your terminal. github.com/google-gemini/gemini-cli, 2026.
7. M. Zechner. What I learned building an opinionated and minimal coding agent. Blog post, 2025.
8. Anomaly. OpenCode: The open source AI coding agent. github.com/anomalyco/opencode, 2026.
9. DeepSeek-AI. DeepSeek Harness: Everything is a plugin. github.com/deepseek-ai/deepseek-harness, 2026.
10. K. Lieret, J. Yang, and SWE-agent contributors. mini-SWE-agent. github.com/SWE-agent/mini-swe-agent, 2026.
11. J. Yang, C. E. Jimenez, A. Wettig, et al. SWE-agent: Agent-Computer Interfaces Enable Automated Software Engineering. NeurIPS, 2024.
12. F. de Sant'Anna Paixão, D. Tavares, E. Almeida, I. Ahmed. Hidden in Plain Sight: An Empirical Study about the Instruction Stacks of Coding Agents. arXiv:2610.37332, 2026.
13. M. A. Merrill, A. G. Shaw, N. Carlini, et al. Terminal-Bench: Benchmarking Agents on Hard, Realistic Tasks in Command Line Interfaces. arXiv:2601.11868, 2026.
14. Harbor Framework Contributors. Terminal-Bench Science. Version 0.1.0, 2026.
15. Y. Sun, X. Han, W. Zhang, et al. Agents' Last Exam. arXiv:2606.05405, 2026.
16. T. Xie, D. Zhang, J. Chen, et al. OSWorld: Benchmarking Multimodal Agents for Open-Ended Tasks in Real Computer Environments. NeurIPS, 2024.
17. D. Shepard, R. Salimans. AutomationBench. arXiv:2604.18934, 2026.
18. Y. Lee, R. Nair, Q. Zhang, et al. Meta-Harness: End-to-End Optimization of Model Harnesses. arXiv:2603.28052, 2026.
19. J. Lin, S. Liu, C. Pan, et al. Agentic Harness Engineering: Observability-Driven Automatic Evolution of Coding-Agent Harnesses. arXiv:2604.25850, 2026.
20. Y. Yang, Z. Gong, W. Huang, et al. SkillOpt: Executive Strategy for Self-Evolving Agent Skills. arXiv:2605.23904, 2026.
21. S. Zhao, Y. Zhang, J. Li. Can Coding Agents Sustain Continual Evolution without Forgetting? arXiv:2611.03219, 2026.
22. Y. Zhang, J. Wang, Y. Ge, et al. Stop Comparing LLM Agents without Disclosing the Harness. arXiv:2605.23950, 2026.
23. H. Hu, Q. Zhang, S. Yu, et al. Beyond the Model: Demystifying Harness Effects in Software Engineering Agents. arXiv:2609.32459, 2026.
24. I. Patel, S. Sen, E. Lumer, V. K. Subbiah. The Bitter Lesson of Tool Calling. arXiv:2608.06370, 2026.
25. L. Patel, S. Jha, N. Arabzadeh, et al. What Happens When the Model Eats the Stack? Rethinking the Research Agenda for Data Agents to Withstand the Bitter Lesson. arXiv:2609.03141, 2026.
26. K. Brilliantov, A. Hernández-Cano, E. Abbé. How Much of a Harness Does a Strong Agent Need for Autonomous ML Engineering? arXiv:2609.40303, 2026.
27. Y. Li, Y. Zhou, Y. L. Teng, et al. Finding the Right Fit: Model–Harness Interactions across Agent Tasks. arXiv:2610.00917, 2026.
