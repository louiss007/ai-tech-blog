# Agent 后训练与模型后训练（五）：模型后训练样本怎么建

> 实战 Case 1：单轮代码修复模型，从真实 PR 到三类样本
>
> 对应长文第六章

前面讲了概念、区别和选型。

从这一篇开始，进入两个样本构建的实战 Case。

第一个 Case 是模型后训练：训练一个单轮代码修复模型。

输入是 issue 描述、仓库相关文件和上下文，输出是简要根因分析与一个可应用的 unified diff。

模型不直接操作仓库，也没有多轮工具调用；修复是否正确由隐藏测试验证。

## 01 | 目标与任务设定

这个任务适合模型后训练，因为：

- 任务在一次生成内完成，上下文固定；
- 成败可以由单测客观判断；
- 样本构造成本可控，适合大规模扩量；
- 不需要维护复杂的环境池，只需要离线沙箱做验证。

训练目标包含三类数据。

SFT 样本用于教会输出格式与基本修复模式。

偏好对用于区分“能通过测试的补丁”和“看似合理但失败的补丁”。

RLVR 提示用于在可验证奖励下进一步提升正确率。

## 02 | 样本构建流水线

![Case 1：单轮代码修复模型的样本构建](images/fig07-case-model.png)

*图 7：Case 1 从真实 PR 出发，经合规、去重、可执行验证和分层后，转换为 SFT、偏好对与 RLVR 提示三类样本。*

### 步骤 ①：采集

从公开 GitHub PR 与内部仓库中采集：

- issue 标题、正文、标签与关联 PR；
- base commit、gold patch、test patch；
- 失败转通过（F2P）测试与原本通过（P2P）测试；
- 许可证、仓库语言、文件路径、代码行数等元数据。

要求 issue 描述自包含，不能依赖“见评论区”或“按讨论修改”。

对依赖大量评论才能理解的任务，要么补全上下文，要么丢弃。

### 步骤 ②：合规与去重

- 许可证过滤：只保留允许用于训练的许可证；内部仓库需要明确授权与脱敏；
- 隐私与密钥扫描：去除个人信息、凭证、内部域名、密钥；
- 去重：在仓库级、issue 级、补丁级做近似去重，避免同一问题换皮出现多次；
- 去污：与评估集（公开 benchmark、内部 held-out、人工构造集）按仓库、文件、issue 文本和补丁指纹做交叉检查，防止泄漏。

### 步骤 ③：沙箱可执行验证

这是 Case 1 最关键的步骤。对每条候选任务，在固定镜像中：

1. 检出 base commit，确认依赖可安装、测试可运行；
2. 应用 gold patch 与 test patch；
3. 确认所有 F2P 测试通过、所有 P2P 测试通过；
4. 重复执行若干次，剔除 flaky 测试（示意：至少 2 次结果一致）；
5. 检查测试是否真正覆盖问题，只断言“函数被调用”或恒真断言的任务要丢弃。

只有通过可执行验证的任务，才能进入后续 SFT、偏好与 RLVR 构造。

### 步骤 ④：分层与质量打分

按以下维度给任务打标签：

- 难度：基线模型多次采样的通过率，可分成 easy、medium、hard；
- 质量：issue 清晰度、补丁规模、修改文件数、测试数量与覆盖度；
- 风险：是否需要网络、是否涉及数据库、是否依赖私有服务；
- 泄漏风险：issue 中是否直接包含答案、补丁是否与评估集高度相似。

难度分层用于控制训练配比。

全 easy 会让模型收益饱和，全 hard 会导致 RLVR 奖励稀疏。

通常按中等难度为主、易题为辅、少量难题探索的方式混合。数值需按模型能力调整。

### 步骤 ⑤：三路转换

SFT 样本：把 issue 与相关文件上下文组织成 prompt，把“根因分析 + unified diff”作为 assistant 回答。

如果使用教师模型生成分析，必须保证分析与补丁一致，避免“推理与答案两张皮”。

偏好对：chosen 使用通过测试的补丁；rejected 使用模型采样中失败但格式合法、长度相近的补丁，或者对 gold patch 做轻微扰动生成“错得可信”的负例。

拒绝理由要打标签，便于后续分析。

RLVR 提示：只保留题面与验证器，不给参考答案。

训练时模型采样输出，由沙箱验证补丁格式、是否修改测试、F2P 与 P2P 通过情况，然后给分。

### 步骤 ⑥：配比与封存

- 按仓库与时间切分 train、dev、test，而不是随机按样本切分，避免同一仓库的近似题泄漏；
- 生成 manifest，记录数据版本、镜像 digest、测试哈希、过滤规则版本和样本数量；
- 冻结评估集，训练期间不得调整。

## 03 | 样本示例

### SFT 样本

```json
{
  "id": "sft-000123",
  "task_type": "bug_fix",
  "messages": [
    {"role": "system",
     "content": "先分析根因，再输出 diff"},
    {"role": "user",
     "content": "Issue: 空串抛 ValueError"},
    {"role": "assistant",
     "content": "根因 + 可应用 unified diff"}
  ],
  "metadata": {
    "repo": "acme/config",
    "base_commit": "1a2b3c4",
    "source": "github_pr",
    "license": "MIT",
    "verified": true,
    "f2p": 1, "p2p": 12,
    "difficulty": "medium",
    "token_count": 1842
  }
}
```

assistant 内容示意如下：

```text
根因：空串 split 后解包失败
--- a/config/parser.py
+++ b/config/parser.py
@@ -1,8 +1,10 @@
 def parse_config(text):
+    if "=" not in text:
+        return {}
     key, value = text.split("=", 1)
     return {key.strip(): value.strip()}
```

训练时只对 role 为 assistant 的消息计算交叉熵损失，system 与 user 部分设为 -100。

### 偏好对样本

```json
{
  "id": "dpo-000456",
  "prompt": [
    {"role": "system", "content": "修复助手"},
    {"role": "user",
     "content": "空串抛 ValueError"}
  ],
  "chosen": "通过：补空串判断",
  "rejected": "失败：只判 None",
  "metadata": {
    "same_task": true,
    "chosen_f2p": "1/1",
    "chosen_p2p": "12/12",
    "rejected_f2p": "0/1",
    "rejected_p2p": "12/12",
    "rejected_source": "policy_rollout_v3",
    "reject_reason": "缺少空串分支",
    "length_ratio": 1.02
  }
}
```

chosen 的补丁在 split 前增加 `if "=" not in text: return {}`。

rejected 的补丁只增加 `if text is None: return {}`。

它“看起来很合理”，但犯的是边界判断错误，比随机乱码或截断文本更有训练价值。

偏好对要尽量做到：同题、同语言风格、长度接近、失败原因明确。

### RLVR 提示样本

```json
{
  "id": "rlvr-000789",
  "prompt": [
    {"role": "system", "content": "修复助手"},
    {"role": "user",
     "content": "空串抛 ValueError"}
  ],
  "verifier": {
    "type": "patch_and_tests",
    "image": "sandbox-py311@sha256:...",
    "base_commit": "1a2b3c4",
    "test_patch": "test_parser.patch",
    "f2p_tests": [
      "tests/test_parser.py::test_empty_input"
    ],
    "p2p_tests": [
      "tests/test_parser.py::test_basic"
    ],
    "timeout_seconds": 300
  },
  "reward_spec": {
    "format_ok": 0.1,
    "f2p_ratio": 0.7,
    "p2p_all_pass": 0.2,
    "penalty_test_edits": -1.0
  }
}
```

## 04 | 验证器与奖励函数

下面是一个示意性的奖励函数，重点展示“格式校验 + 反作弊 + 沙箱执行 + 分档给分”的结构：

```python
def reward_single_turn(task, output):
    patch = extract_unified_diff(output)
    if patch is None:
        return 0.0, "no_valid_diff"
    if touches_test_files(patch):
        return 0.0, "test_tampering"
    limit = task["max_patch_lines"]
    if exceeds_limit(patch, limit):
        return 0.0, "patch_too_large"

    result = sandbox.run(
        image=task["image"],
        base_commit=task["base_commit"],
        patch=patch,
        test_patch=task["test_patch"],
        f2p=task["f2p_tests"],
        p2p=task["p2p_tests"],
        timeout=task["timeout_seconds"],
    )
    if result.apply_error:
        return 0.0, "apply_failed"

    f2p_ratio = result.f2p_passed / max(
        len(task["f2p_tests"]), 1)
    p2p_ok = result.p2p_failed == 0
    if not p2p_ok:
        return 0.2 * f2p_ratio, "p2p_regression"
    if f2p_ratio == 1.0:
        return 1.0, "all_passed"
    return 0.5 * f2p_ratio, "partial_f2p"
```

注意几个工程细节：

- extract_unified_diff 要容忍模型在补丁前后输出解释文字，但必须严格校验 diff 的路径与格式；
- touches_test_files 要检查新增、修改、删除测试文件以及测试配置；
- 沙箱必须只读挂载测试文件，禁止访问网络和宿主机；
- 对部分分要谨慎：partial credit 会鼓励模型“只修一半”，实际配比中可只对接近全通过的结果给部分分，或直接使用二值奖励配合拒绝采样。

## 05 | 数据配比与质量统计

以下数字均为示意，用来说明流水线各阶段的过滤比例和三类数据的相对规模：

| 阶段 | 数量（示意） | 说明 |
| --- | --- | --- |
| 原始 PR 记录 | 120,000 | 覆盖 3,000+ 仓库 |
| 合规与去重后 | 86,000 | 许可证、隐私、去重 |
| 沙箱复现通过 | 24,000 | gold patch 与测试稳定 |
| 分层后可用任务 | 18,000 | 去泄漏、过易、flaky |
| SFT 样本 | 12,000 | 含分析或结构化补丁 |
| 偏好对 | 30,000 | 同题 chosen / rejected |
| RLVR 提示 | 8,000 | 只给题面与验证器 |

质量指标建议持续监控：可执行验证通过率、flaky 率、去污命中率、重复率、长度分布、难度分布、偏好对失败原因分布、验证器与人工抽检的一致率。

## 06 | 常见坑

第一，测试泄漏。

issue 或仓库中直接包含答案、补丁、相关讨论或未来提交；必须清理 issue 评论、git 历史与测试文件中的提示。

第二，测试太弱。

测试只检查函数不报错、只断言日志或存在恒真断言，错误补丁也能通过；需要人工抽检测试有效性。

第三，答案在提示里。

把 gold patch 或相关 diff 误拼进 prompt；构造时要严格字段隔离。

第四，偏好对负例太假。

用截断文本、语法错误或无关补丁做 rejected，模型学不到细粒度偏好；负例要来自模型真实失败或高质量扰动。

第五，长度偏差。

偏好优化偏好更长的回答；要控制 chosen 与 rejected 的长度比例，并评估长度与胜率的相关性。

第六，难度失衡。

大量简单题让损失很快饱和，模型在高难度题上没有提升；要按基线通过率分层采样。

第七，验证器只看格式。

模型学会输出合法 diff 但内容空洞；必须以沙箱执行结果为主奖励。

第八，RLVR 过早引入。

SFT 还没学会输出可解析的 diff 就直接做 RL，奖励几乎全为 0；先用 SFT 或拒绝采样冷启动。

## 07 | 验收标准

- 沙箱复现率与 gold patch 通过率达到预期门槛（示意：≥ 95%）；
- held-out 测试集上 pass@1 相对基线提升，且按仓库与时间切分无泄漏；
- 输出格式合法率、diff 可应用率达到可用水平；
- 偏好对人工抽检一致率达标，长度与胜率无明显异常相关；
- 奖励作弊检查在红队集上全部拦截；
- 训练数据 manifest 与评估集版本可追溯。

*下一篇：同样是代码场景，升级成仓库级 SWE Agent 后，样本该怎么建？*

## 参考文献

1. Jimenez C E, et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? arXiv:2310.06770, 2023.
2. Pan J, et al. Training Software Engineering Agents and Verifiers with SWE-Gym. arXiv:2412.21139, 2024.
3. Zhou C, et al. LIMA: Less Is More for Alignment. arXiv:2305.11206, 2023.
4. Wang Y, et al. Self-Instruct: Aligning Language Models with Self-Generated Instructions. arXiv:2212.10560, 2022.
5. Bai Y, et al. Constitutional AI: Harmlessness from AI Feedback. arXiv:2212.08073, 2022.
6. Singh A, et al. Beyond Human Data: Scaling Self-Training for Problem-Solving with Language Models. arXiv:2312.06585, 2023.
