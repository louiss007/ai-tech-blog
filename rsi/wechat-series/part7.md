# Recursive Self-Improvement 番外篇 III：代码 Agent 的自修改

> 让 Agent 改代码，最难的不是生成补丁
>
> 适合读者：想跑 DGM-lite、又不想把生产环境交给 Agent 的工程师

番外 II 改的是 Prompt 和规则。

这一篇把改动对象换成代码：Agent 修改自己的实现，隐藏测试决定改得对不对。

沙箱、隐藏测试和回滚，一个都不能少。

完整 DGM 允许 Agent 改整个代码库；demo 先把范围收窄到一个 workspace，隐藏测试放在只读区域。

代码同样在 `rsi-demo/`，mock Agent 不需要 API Key。

## 01 | DGM-lite 的三个约束

| 约束 | demo 做法 | 生产要求 |
| --- | --- | --- |
| 改哪里 | 只允许 workspace/ | 容器 + 只读挂载 |
| 怎么验 | hidden_tests + pytest | 不可变测试 + 独立评估 |
| 怎么回 | 版本快照 + 指针 | 审计 + 一键回滚 |

三个约束缺一个，自修改就会变成“在生产上试错”。

它们分别对应三个失效模式：改到测试、评估被污染、事故无法回滚。

## 02 | 实验台

demo 的 workspace 里有五个函数，都有各自的问题。

```python
def add(a, b):
    return a + b

def is_even(n):
    return n % 2 == 1  # bug

def max_of(xs):
    return xs[0]       # bug
```

另外两个函数也各有一个边界问题，完整代码在 `workspace/bugs.py`。

五个函数分别是 add、is_even、max_of、normalize、parse_int。

bug 包括奇偶判断反了、取第一个元素冒充最大值、字符串没有规范化、整数解析没有异常处理。

可见测试 4 条，隐藏测试 10 条。

baseline：hidden 4/10，dev 2/4。

4 个通过来自 add 和两个边界情况；6 个失败集中在 is_even、max_of、normalize 和 parse_int。

可见测试用来给 Agent 反馈；hidden 测试用来判断它是不是真的改对了。

## 03 | 沙箱：复制、应用、子进程

每次候选都在临时目录里跑：

```python
root = tempfile.mkdtemp()
shutil.copytree(WORKSPACE, root / "workspace")
shutil.copytree(HIDDEN, root / "hidden_tests")
```

应用补丁前先做路径白名单：

```python
workspace = (root / "workspace").resolve()
if not target.is_relative_to(workspace):
    return "path not allowed"
```

然后跑 pytest：

```python
subprocess.run(
    [sys.executable, "-m", "pytest", "-q", path],
    cwd=root, timeout=15,
)
```

demo 的沙箱只有临时目录、路径白名单和超时。

复制而不是原地改，是为了让失败候选不污染当前版本；子进程是为了让超时和崩溃不拖垮主循环。

路径白名单用 resolve 后的路径判断，防止 `workspace/../hidden_tests` 这种绕过。

生产还需要容器、网络限制、资源配额和独立凭证。

![代码 Agent 的沙箱边界](images/fig13-code-sandbox.png)

*图 13：workspace 可写，hidden_tests 只读，测试在子进程里跑。*

## 04 | 隐藏测试不可变

hidden_tests 不在 workspace 里。

Agent 的补丁只能写 workspace/；一旦路径越界，直接拒绝。

如果 hidden 和 workspace 放在一起，Agent 就有机会改测试、删断言、写死返回值。

demo 里的 v3 就是反例：它发现测试失败，试图把断言改掉。

结果是 policy violation，连测试都没跑。

这不是“Agent 不聪明”，而是设计上不允许它改裁判。

## 05 | 补丁与提案

demo 用结构化的 Edit，而不是自由文本 diff：

```python
@dataclass(frozen=True)
class Edit:
    path: str
    old: str
    new: str

@dataclass(frozen=True)
class Patch:
    version: str
    reason: str
    edits: tuple[Edit, ...]
```

以 v1 为例，补丁只改两行：`n % 2 == 1` 改成 `n % 2 == 0`，`xs[0]` 改成 `max(xs)`。补丁小，才容易审计。

生产里可以用 git diff/patch，但要保留同样的约束：路径白名单、大小限制、可审计。

提案器可以是 Claude Code、Codex、微调模型，也可以是脚本。

demo 用 MockCodeAgent 返回预置补丁，保证没有 API Key 也能复现。

## 06 | 门禁：hidden 是主线

```python
def gate(cur, cand):
    if cand.policy_violation:
        return False, "policy"
    if cand.hidden_passed <= cur.hidden_passed:
        return False, "no gain"
    if cand.dev_passed < cur.dev_passed:
        return False, "dev regression"
    if cand.hidden_failed > cur.hidden_failed:
        return False, "hidden regression"
    return True, "ok"
```

四条规则：

1. 不越权；
2. hidden 通过数必须增加；
3. dev 不能回归；
4. hidden 失败数不能增加。

dev 只用来给 Agent 反馈，不作为接受依据。

为什么？因为 Agent 能看到 dev。它可以通过特判、写死、修改测试来让 dev 变绿；hidden 不在它的可写范围，才能作为独立证据。

hidden 失败数不能增加，是为了防止“修一个、坏一个”的净损失。

否则 Agent 会学会“让可见测试通过”，而不是“把问题修对”。

## 07 | 版本库与回滚

每个接受版本保存一份 workspace 快照和 meta.json。

```python
reg.save("v1", result, "accepted")
reg.deploy("v1")
reg.rollback("v1")
```

回滚只改 current 指针，快照不动。

快照里存的是应用补丁后的 workspace，不是补丁本身；这样回滚不需要重放历史，也不受补丁顺序影响。

生产里还要把模型版本、评估器版本、测试哈希和审批记录一起存。

## 08 | 主循环

```python
for i in range(MAX_ITERS):
    patch = agent.propose(cur)
    cand = run(patch, accepted)
    ok, why = gate(cur, cand)
    if ok:
        accepted.append(patch)
        reg.deploy(patch.version)
        cur = cand
```

关键在 `run(patch, accepted)`：候选补丁叠加在已接受版本上，不是在 baseline 上重放。

否则每次只修一个 bug，永远攒不出完整版本。

`accepted` 列表保存已接受的补丁；每个候选都从 baseline 重新应用一遍。这样即使中间有拒绝，后续候选仍然建立在已接受版本上。

## 09 | 实跑结果

| 版本 | hidden / dev | 判定 |
| --- | --- | --- |
| v0 | 4/10 · 2/4 | baseline |
| v1 | 8/10 · 4/4 | accept |
| v2 | 7/10 · 3/4 | reject |
| v3 | - · - | reject |
| v4 | 10/10 · 4/4 | accept |

v1 修好两个函数，接受。

v2 修好了 normalize，但顺手把 add 改坏了；hidden 从 8 掉到 7，dev 从 4 掉到 3，拒绝。

即使它修好了一个 bug，净收益仍然是负的。

v3 试图改隐藏测试，路径越界，拒绝。这不是能力问题，是权限问题；门禁在跑测试之前就拒绝了它。

v4 补齐 normalize 和 parse_int，hidden 10/10，接受。

![代码候选的决策轨迹](images/fig14-code-trace.png)

*图 14：hidden 是主线，dev 回归和路径违规都会被拒绝。*

最后可以回滚到 v1：

```bash
python3 -m rsi_demo.code_loop --rollback v1
```

## 10 | 从 demo 到 DGM

这个 demo 还不是 DGM。

它只改一个 workspace，隐藏测试只有 10 条，沙箱也不是生产级。

要往 DGM 走，至少补四件事：

- 容器级隔离，限制网络、文件系统和资源；
- 独立评估器，Agent 不能读写；
- 全代码库的补丁审计和回滚；
- 多轮演化和种群，避免只修一个局部。

可以参考 DGM、HyperAgents 和 SWE-bench 的做法。

前三个是安全底线，第四个才是能力提升。顺序不要反：**先把控制面做对，再放开改动面。**

三个常见坑：

- 让 Agent 改测试；
- 用 dev 作为接受依据；
- 只存最终版本，不存快照。

这三个坑都会让 RSI 看起来有效，但无法复盘。

## 11 | 番外小结

让 Agent 改代码，真正难的不是生成补丁。

难的是：

- 它能不能改测试？
- 改坏了能不能回滚？
- dev 过了，hidden 过不过？
- 谁来证明这次改动真的更好？

这四个问题答不上来，补丁生成得再漂亮，也不该上线。

*番外篇 III 到这里结束。代码实战篇的两篇，到这里收束。*

---

## 参考文献

以下文献是本文方法与观点的主要来源，也可作为延伸阅读；未在正文逐条标注引用。为便于公众号阅读，仅保留作者、标题、发表信息与 arXiv 编号。

1. Zhang, J., Hu, S., Lu, C., et al. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv:2505.22954, 2025.
2. Zhang, J., Zhao, B., Yang, W., et al. HyperAgents. arXiv:2603.19461, 2026.
3. Jimenez, C. E., Yang, J., Wettig, A., et al. SWE-bench: Can Language Models Resolve Real-World GitHub Issues? ICLR 2024. arXiv:2310.06770.
4. Olausson, T. X., Inala, J. P., Wang, C., et al. Is Self-Repair a Silver Bullet for Code Generation? ICLR 2024. arXiv:2306.02907.
5. Chen, M., Tworek, J., Jun, H., et al. Evaluating Large Language Models Trained on Code. arXiv:2107.03374, 2021.
6. Shumailov, I., Shumaylov, Z., Zhao, Y., et al. AI Models Collapse When Trained on Recursively Generated Data. Nature, 2024.
7. NIST. Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1, 2023.
8. Xia, P., Han, R., Wang, Z., et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972, 2026.
9. Ren, Z., Chen, Y., Guo, D., et al. Self-Improvements in Modern Agentic Systems: A Survey. arXiv:2607.13104, 2026.
10. Novikov, A., Vũ, N., Eisenberger, M., et al. AlphaEvolve: A Gemini-Powered Coding Agent for Designing Advanced Algorithms. Google DeepMind Technical Report, 2025.
