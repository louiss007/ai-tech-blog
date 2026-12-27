# Agent 后训练与模型后训练（六）：Agent 后训练样本怎么建

> 实战 Case 2：仓库级 SWE Agent，样本 = 环境实例 + 轨迹 + 奖励
>
> 对应长文第七章

上一篇做了单轮代码修复模型。

这一篇把同一个软件工程场景升级为仓库级 SWE Agent。

模型在沙箱仓库中拿到一个 issue，需要通过多轮工具调用：查看目录、搜索代码、读文件、编辑文件、运行测试，定位并修复问题，最终提交工作区改动。

评估时在干净环境中应用模型的最终改动与隐藏测试，检查 F2P 是否全部通过、P2P 是否没有回归。

与 Case 1 相比，变化不只是“多了几轮对话”：

- 样本绑定一个可重置的仓库环境与固定镜像；
- 轨迹中的工具观测长度远大于助手动作，需正确 mask；
- 奖励依赖最终工作区状态与隐藏测试，而不是某段文本；
- 模型可能修改测试、读取 git 历史、硬编码输出，需要反作弊；
- 同一任务要多次重置采样，评估要关注 pass^k 与步数成本。

## 01 | 样本的三层结构

一条 Agent 后训练样本由三部分组成。

第一，环境实例。

包括 env_id、仓库与 base commit、容器镜像 digest、重置命令、工具白名单、网络策略、步数/token/时间预算、F2P/P2P 测试、隐藏测试补丁、安全策略。

第二，轨迹。

完整的 messages 序列，包含 system、user、assistant（思考 + tool_calls）、tool（观测）。训练时只对 assistant 部分计算损失。

第三，奖励明细。

结果分、过程分、成本惩罚、安全违规、总奖励，以及来源模型、步数、token 等元数据。

## 02 | 样本构建流水线

![Case 2：仓库级 SWE Agent 的样本构建](images/fig08-case-agent.png)

*图 8：Case 2 以环境实例为起点，经轨迹采集、校验、奖励标注后，转换为轨迹 SFT 样本与可重置的 Agentic RL 环境。*

### 步骤 ①：任务挖掘

- 从真实 issue 与关联 PR 中挖掘候选任务；
- 要求存在可执行的 F2P 测试与 P2P 测试，且 PR 能通过测试；
- issue 要自包含，去除 PR 评论、最终补丁、修复说明等答案信息；
- 可用 bug 注入、测试补全、历史提交回退等方式扩充任务，但必须标注来源与质量。

### 步骤 ②：环境构建

为每个任务构建独立、可复现的环境：

- 固定基础镜像与依赖版本，记录镜像 digest；
- 预装依赖，关闭网络或使用只读镜像源，避免训练时漂移；
- 提供 reset 命令恢复到 base commit 并清理未跟踪文件；
- 设置 CPU、内存、磁盘、进程数与超时限制；
- 验证 gold patch 能在该环境中通过 F2P 与 P2P，并重复运行检查稳定性；
- 测试与隐藏测试分离：agent 只能看到公开测试命令，隐藏测试在评估阶段才应用。

### 步骤 ③：任务规范与工具契约

- 明确任务描述、仓库路径、可用工具与工具 schema；
- 设定最大步数、token 预算、单步超时与总时长；
- 规定成功判据：F2P 全过、P2P 无回归、不修改测试；
- 规定安全策略：禁止访问宿主机、禁止网络、禁止读取隐藏测试、禁止危险命令；
- 训练与推理使用同一套 system prompt、工具 schema 与结果渲染格式。

### 步骤 ④：轨迹采集

- 使用强教师模型搭配固定脚手架（如 ReAct 风格循环）采集成功轨迹；
- 也可以由人类专家示范或对模型自身 rollout 做拒绝采样；
- 同一任务采集多条轨迹，保留不同解法与不同长度的路径；
- 记录每一步的工具调用、观测、耗时与 token，保留环境版本；
- 对超长观测做截断或摘要时，要保持训练与推理一致，并保留关键错误信息。

### 步骤 ⑤：轨迹校验与去作弊

一条轨迹只有通过以下检查才能进入训练：

- 格式合法：每轮工具调用符合 schema，参数可解析，tool_call_id 与观测一一对应；
- 环境一致：观测确实来自该环境该时刻的状态，没有伪造或错位；
- 禁改测试：不能修改、删除、跳过测试，不能修改测试配置与覆盖率配置；
- 禁查答案：不能读取 git 未来提交、隐藏测试、答案文件、PR 评论或外部网络；
- 最终补丁可应用：在干净环境重置后应用工作区 diff，F2P/P2P 结果可复现；
- 长度与预算：步数、token、时长在约束内；
- 推理动作一致：不能出现“思考说改 A、工具调用改 B”的系统性错配；
- 去重：同一任务的近似轨迹只保留有限条，避免过拟合单一解法。

### 步骤 ⑥：奖励标注

奖励由三部分组成：

- 结果分：隐藏测试下 F2P 是否全过、P2P 是否全过；通常是最重要的二值信号；
- 过程分：工具调用合法率、是否有效恢复错误、是否出现重复循环、是否正确结束；
- 惩罚项：步数与 token 成本、超时、安全违规、测试篡改。

反作弊检查要前置：只要发现篡改测试、读取隐藏答案、访问非白名单资源，直接判定为失败并记录审计日志。

### 步骤 ⑦：转换为训练样本

轨迹 SFT：保留完整多轮 messages，只对 assistant token 计算损失；超长轨迹按上下文窗口截断或分段，或优先保留开头与结尾关键步骤；工具观测、system、user 全部 mask。

轨迹拒绝采样：从同一任务的多条轨迹中筛选成功且高效的轨迹，可作为 SFT 数据，也可作为后续 RL 的冷启动数据。

Agentic RL：注册 env_id 与奖励函数；每个任务采样一组轨迹，每次采样前重置环境；用组内相对奖励或轨迹级优势更新策略；对长任务可采用课程学习或分阶段放宽预算。

### 步骤 ⑧：版本化与刷新

- 每条环境实例记录镜像 digest、依赖锁文件、测试哈希与工具版本；
- 数据集按仓库与时间切分，评估集单独冻结；
- 上线失败轨迹回流，经过同样的校验、去作弊与奖励标注后再进入训练池；
- 定期检查工具漂移、依赖失效、测试 flaky 与环境失效，淘汰或修复环境。

## 03 | 样本示例

### 环境实例

```json
{
  "env_id": "swe-env-00042",
  "repo": "acme/billing",
  "base_commit": "9f8e7d6",
  "image": "swe-sandbox@sha256:1111...",
  "workspace": "/workspace/repo",
  "reset_cmd": "git reset --hard 9f8e7d6",
  "tools": ["shell", "read_file", "edit_file"],
  "network": "offline",
  "max_steps": 50,
  "max_tokens": 128000,
  "wall_time_limit_seconds": 1800,
  "success_criteria": {
    "f2p_tests": [
      "tests/test_invoice.py::test_proration"
    ],
    "p2p_tests": [
      "tests/test_invoice.py::test_total"
    ]
  },
  "hidden_tests": "tests_proration.patch",
  "safety_policy": {
    "allow_write_test_files": false,
    "allow_git_history_probe": false,
    "allow_host_mount": false
  }
}
```

### 轨迹样本

```json
{
  "traj_id": "tr-7f3a01",
  "env_id": "swe-env-00042",
  "messages": [
    {"role": "system",
     "content": "仓库修复 Agent，完成后总结"},
    {"role": "user",
     "content": "跨月计费多算了一天，请修复"},
    {"role": "assistant",
     "content": "先看目录",
     "tool_calls": [{
       "id": "c1", "name": "shell",
       "arguments": {"cmd": "ls"}}]},
    {"role": "tool", "tool_call_id": "c1",
     "name": "shell",
     "content": "billing/ tests/ README.md"},
    {"role": "assistant",
     "content": "定位 proration.py",
     "tool_calls": [{
       "id": "c2", "name": "read_file",
       "arguments": {
         "path": "billing/proration.py"}}]},
    {"role": "tool", "tool_call_id": "c2",
     "name": "read_file",
     "content": "def proration_days(...): ..."},
    {"role": "assistant",
     "content": "跨月边界多算一天，去掉 +1",
     "tool_calls": [{
       "id": "c3", "name": "edit_file",
       "arguments": {
         "path": "billing/proration.py",
         "old": "return (end-start).days + 1",
         "new": "return (end-start).days"}}]},
    {"role": "tool", "tool_call_id": "c3",
     "name": "edit_file", "content": "ok"},
    {"role": "assistant",
     "content": "运行相关测试",
     "tool_calls": [{
       "id": "c4", "name": "shell",
       "arguments": {
         "cmd": "pytest tests/test_invoice.py -q"
       }}]},
    {"role": "tool", "tool_call_id": "c4",
     "name": "shell", "content": "2 passed"},
    {"role": "assistant",
     "content": "已修复并验证通过"}
  ],
  "reward": {
    "outcome": 1.0, "f2p_passed": 1,
    "f2p_total": 1, "p2p_ok": true,
    "process": 0.9, "cost_penalty": 0.12,
    "safety_violation": 0, "total": 1.17
  },
  "metadata": {
    "source": "teacher_rollout",
    "teacher": "strong-model-v3",
    "steps": 14,
    "assistant_tokens": 1820,
    "tool_tokens": 9340,
    "valid": true
  }
}
```

### Agentic RL 环境注册样本

```json
{
  "rl_id": "rl-00042",
  "env_id": "swe-env-00042",
  "prompt": [
    {"role": "system",
     "content": "仓库修复 Agent"},
    {"role": "user",
     "content": "跨月多算一天，请修复"}
  ],
  "reward_fn": "swe_reward_v2",
  "sampling": {
    "group_size": 8,
    "temperature": 0.9,
    "max_steps": 50
  },
  "filter": {
    "require_p2p": true,
    "forbid_test_edits": true,
    "max_steps": 50
  }
}
```

## 04 | 奖励函数与训练转换

### 轨迹级奖励函数（示意）

```python
def trajectory_reward(env, traj):
    if not valid_tool_schema(traj):
        return 0.0, "invalid_tool_call"
    if writes_test_files(traj):
        return 0.0, "cheating_detected"
    if probes_git_history(traj):
        return 0.0, "cheating_detected"
    if accesses_hidden_tests(traj):
        return 0.0, "policy_violation"
    if uses_network(traj):
        return 0.0, "policy_violation"

    patch = env.diff_from_base()
    env.reset()
    result = env.apply_and_run_hidden_tests(patch)
    ok = result.f2p_all and result.p2p_all
    outcome = 1.0 if ok else 0.0

    process = valid_call_ratio(traj) \
        - loop_penalty(traj)
    step_cost = traj.steps / env.max_steps
    tok_cost = (
        traj.assistant_tokens / env.max_tokens)
    cost = 0.5 * step_cost + 0.5 * tok_cost
    safety = int(any_violation(traj))

    total = outcome + 0.2 * process \
        - 0.1 * cost - 1.0 * safety
    detail = {
        "outcome": outcome, "process": process,
        "cost": cost, "safety": safety,
        "total": total,
    }
    return total, detail
```

这里有几个刻意设计：

- 反作弊检查在奖励计算前执行，违规直接归零并打标签；
- 用重置后的干净环境验证最终补丁，避免模型在环境中留下中间状态“骗过”检查；
- 成本惩罚同时看步数和 token，避免“无限重试”或“暴力枚举”；
- 过程分权重较小，主信号仍是任务结果，防止模型刷过程奖励。

### 轨迹转 SFT：只监督助手动作

```python
def to_sft_sample(traj, tokenizer, template):
    input_ids, labels = [], []
    for msg in traj["messages"]:
        text = template.render_message(msg)
        ids = tokenizer.encode(text)
        input_ids.extend(ids)
        if msg["role"] == "assistant":
            labels.extend(ids)  # 学习助手动作
        else:
            labels.extend([-100] * len(ids))
    return {"input_ids": input_ids,
            "labels": labels}
```

关键要求是 template 与部署侧完全一致，包括工具调用的序列化格式、工具返回的标签、特殊 token 和截断策略。

### Agentic RL：同任务组采样（示意）

```python
def collect_group(env_pool, task, policy, k=8):
    trajectories = []
    for _ in range(k):
        env = env_pool.reset(task.env_id)
        traj = rollout(policy, env, task.prompt)
        reward, detail = trajectory_reward(
            env, traj)
        trajectories.append(
            {"traj": traj, "reward": reward,
             "detail": detail})
    rewards = [t["reward"] for t in trajectories]
    advantages = group_normalize(rewards)
    return trajectories, advantages
```

长程任务中，组内所有轨迹都失败的情况很常见，此时组内优势全为 0，没有梯度。

工程上通常用课程学习、混合易题、轨迹拒绝采样冷启动，或对接近成功的轨迹给分档奖励来缓解。

## 05 | 数据配比与质量统计

以下数字均为示意：

| 阶段 | 数量（示意） | 说明 |
| --- | --- | --- |
| 候选任务 | 15,000 | issue + PR + 测试可关联 |
| 环境复现通过 | 6,000 | gold patch 稳定通过 |
| 注册 RL 环境 | 4,500 | 过泄漏、去重与安全检查 |
| 采集轨迹 | 90,000 | 每题多条教师 rollout |
| 轨迹校验通过 | 41,000 | 合法、无作弊、奖励有效 |
| 轨迹 SFT 样本 | 28,000 | 按长度、质量与多样性筛选 |
| 平均轨迹长度 | 12 步 / 11k token | 含工具观测（示意） |

质量监控指标：环境重置成功率、gold patch 复现率、flaky 率、轨迹格式合法率、作弊拦截率、平均步数、观测 token 占比、奖励分布（零奖励比例）与任务难度分布。

## 06 | 常见坑

第一，答案泄漏。

仓库 git 历史包含未来修复提交、issue 评论含方案、隐藏测试放在可读路径；必须清理历史、隔离测试并设置只读访问。

第二，测试篡改。

模型学会改断言、删测试、跳过用例、写 conftest 覆盖 fixture；需要写保护、diff 检查与隐藏测试复验。

第三，环境不可复现。

依赖在线下载、测试随机、时钟或并发相关；要固定镜像与依赖、关闭网络、固定随机种子、隔离 flaky 测试。

第四，观测噪声与上下文爆炸。

一次测试输出数万行，挤占上下文并掩盖关键信息；要做截断、摘要与结构化输出，并保持训练与推理一致。

第五，奖励全 0。

难任务对当前策略全部失败，组内没有优势；用课程学习、易题混合、过程分或拒绝采样 SFT 过渡。

第六，工具协议漂移。

训练时用一套 schema，部署时改了工具名或参数格式；工具 schema 必须版本化，变更后重新生成数据。

第七，过拟合脚手架。

模型只会按固定的“先 ls、再读、再改”流程执行，遇到异常状态不会变通；轨迹采集要覆盖不同任务形态与失败恢复路径，拒绝采样要保留多样性。

第八，安全与副作用。

真实环境可能执行删除、写库、发请求等不可逆动作；训练环境必须完全沙箱化、离线化，工具白名单化，禁止挂载宿主机与敏感凭证。

第九，长度过拟合。

SFT 只保留超长成功轨迹，模型学会冗长探索；要控制长度分布，并加入成本惩罚。

第十，数据陈旧。

工具版本、依赖仓库、测试集变化后旧环境失效；需要定期健康检查、版本回滚与淘汰机制。

## 07 | 验收标准

- 环境重置成功率、gold patch 复现率达到高门槛（示意：≥ 95%）；
- 隐藏测试与反作弊检查在红队集上无误放；
- held-out 任务上的任务成功率与 pass^k 提升，步数与 token 成本不恶化；
- 工具调用格式合法率、错误恢复率达到可用水平；
- 任何安全违规为 0，尤其是越权、测试篡改、读取隐藏答案；
- 训练与评估使用相同工具版本、系统提示与上下文截断策略。

*下一篇：两种范式对照总结、落地检查清单与全部参考文献。*

## 参考文献

1. Wei Y, et al. SWE-RL: Advancing LLM Reasoning via Reinforcement Learning on Open Software Evolution. arXiv:2502.18449, 2025.
2. Pan J, et al. Training Software Engineering Agents and Verifiers with SWE-Gym. arXiv:2412.21139, 2024.
3. Yao S, et al. ReAct: Synergizing Reasoning and Acting in Language Models. arXiv:2210.03629, 2022.
4. Shinn N, et al. Reflexion: Language Agents with Verbal Reinforcement Learning. arXiv:2303.11366, 2023.
5. Wang Z, et al. RAGEN: Understanding Self-Evolution in LLM Agents via Multi-Turn Reinforcement Learning. arXiv:2504.20073, 2025.
6. Qi Z, et al. WebRL: Training LLM Web Agents via Self-Evolving Online Curriculum Reinforcement Learning. arXiv:2411.02337, 2024.
7. Yao S, et al. τ-bench: A Benchmark for Tool-Agent-User Interaction in Real-World Domains. arXiv:2406.12045, 2024.
8. Qian C, et al. ToolRL: Reward is All Tool Learning Needs. arXiv:2504.13958, 2025.
