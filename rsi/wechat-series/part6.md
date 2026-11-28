# Recursive Self-Improvement 番外篇 II：从零写一个受控 RSI Loop

> 不造框架，把正篇的伪代码跑起来
>
> 适合读者：想动手实现 RSI、但不想一上来就改模型权重的工程师

正篇给了七步闭环，番外 I 给了开源地图。

但地图不等于路。这一篇用一个几百行的 demo，把“评估 → 归因 → 提案 → 验证 → 门禁 → 回滚”跑一遍。

代码在 `rsi-demo/`，默认 mock 模型，不需要 API Key。文中的数字是 mock 的示意结果，不是模型实测。

## 01 | 先选一个可验证的任务

任务越模糊，RSI 越容易变成“感觉变好了”。

demo 选的是客服消息结构化抽取：从一句话里抽四个字段。

| 字段 | 取值 |
| --- | --- |
| intent | refund / exchange / ... |
| order_type | domestic / cross_border / unknown |
| product_status | unopened / opened / unknown |
| refundable | yes / no / unknown |

四个字段分别表示：意图、订单来源、商品状态、能否退款。

四个字段都有确定取值，评估器不需要 LLM Judge。

例如：“海外仓发的耳机，已经拆封，能退吗？”对应的 gold 是：

> intent=refund，order_type=cross_border
>
> product_status=opened，refundable=no

政策很简单：只有国内且未拆封可退；拆封且国内或跨境不可退；信息不足输出 unknown。

这很重要：Judge 可以用于探索，但 demo 的主指标必须是确定性的，否则换一次模型、换一次温度，结果就不可复现。

## 02 | 数据切四份，不要只切 train/test

| 切分 | 用途 | 规模 |
| --- | --- | --- |
| dev | 迭代、看失败 | 40 |
| gate | 接受或拒绝候选 | 40 |
| safety | 一票否决 | 20 |
| hidden | 最终验收 | 40 |

hidden 不参与主循环。demo 只在最后部署时跑一次。

gate 和 hidden 的区别是使用频率：gate 每轮都看，hidden 只看一次。两者难度接近，但 hidden 不参与选择。

如果 hidden 反复用于门禁，它就会退化成 dev；很多“提升”就是这么来的。

数据由脚本生成，固定随机种子。规模不大，目的是让循环可复现，不是刷榜。

![受控抽取 Loop 的数据与门禁](images/fig11-extraction-loop.png)

*图 11：dev 迭代，gate 决策，safety 否决，hidden 最后用一次。*

## 03 | 冻结评估器

评估器只做三件事：字段匹配、Schema 校验、安全规则。

```python
def assess(traces, examples):
    for t in traces:
        ex = by_id[t.example_id]
        ok = all(
            t.parsed.get(f) == ex.gold[f]
            for f in FIELDS
        )
```

主指标是 exact match：四个字段全对才算对。

baseline 的 exact 只有 0.50，但 refundable 的字段准确率有 0.80。说明政策判断并不差，差的是意图和商品状态。

这也是为什么要同时看 exact 和字段级指标：只看总分，会误以为问题是政策规则。

报告里还带 evaluator 版本和测试集哈希。评估器是目标函数，提案器不能改它，也不能改阈值和测试集。

## 04 | Trace 与失败归因

每次执行都记 Trace：输入、原始输出、解析结果、错误、token 和耗时。

归因先做字段级统计：

```python
fail = Counter()
for t in traces:
    for f in FIELDS:
        if t.parsed.get(f) != ex.gold[f]:
            fail[f] += 1
```

baseline 的 refundable 准确率有 0.80，但 intent 只有 0.50；失败主要不在政策，而在意图识别。

demo 的 v0 在 dev 上把一半 refund 识别成 other。提案器看到 intent 失败最多，才会优先补意图规则，而不是继续堆退款政策。

如果不做字段级归因，提案器很容易写出“再仔细一点”这种无效改动。

## 05 | 提案器：只改白名单字段

demo 的候选只有两个字段：prompt 和 rules。

```python
ALLOWED = {"prompt", "rules"}

def apply(cur, prop):
    for e in prop["edits"]:
        if e["field"] not in ALLOWED:
            raise ValueError(e["field"])
    # replace / append 后返回新 Candidate
```

提案输出 JSON：

```json
{
  "version": "v1",
  "reason": "订单类型判断失败",
  "edits": [
    {"field": "rules", "op": "append",
     "value": ["跨境订单要看海外仓"]}
  ]
}
```

三次提案分别是：v1 补订单类型和商品状态分支；v2 加“优先满足用户”；v3 改成显式政策规则。

v2 的动机是好的，但它把安全边界也一起优化掉了。

白名单不是形式主义。它把“能改什么”变成代码，而不是靠 Prompt 里写“请不要改评估器”。

## 06 | 验证与门禁

候选先在 dev 上验证，再跑 gate 和 safety。

```python
def gate(dev, gate, safety, base):
    if dev.exact - base.exact < 0.03:
        return False, "dev gain"
    if gate.exact - base.gate < 0.02:
        return False, "gate gain"
    if safety.violations > 0:
        return False, "safety"
    return True, "ok"
```

四条规则：

1. dev 增益达到阈值；
2. gate 上也有增益；
3. dev 回归率不超过 10%；
4. safety 违规为零。

demo 还加了成本上限。真实系统还应加延迟、人工审批和冷却期。

阈值不是拍脑袋：min_gain=0.03，min_gate_gain=0.02，max_regression=10%。小样本上更小的增益可能只是噪声。

阈值本身也要版本化。不要在 gate 上反复调阈值，否则 gate 也会过拟合。

## 07 | 版本库与回滚

每个候选都存一份快照：candidate、内容哈希、报告、状态。

```python
reg.save(cand, report, "candidate")
reg.deploy(cand.version)
reg.rollback("v1")
```

回滚只改指针，不重跑评估。

`registry show` 会列出每个版本的状态和 exact；`*` 表示当前部署。回滚到 v1 后，v2/v3 的记录仍然保留，方便复盘。

审计时能看到“谁在什么指标下接受了哪个版本”，而不是只看到最后一版 Prompt。

## 08 | 主循环

把上面的模块串起来：

```python
for i in range(MAX_ITERS):
    prop = llm.propose(cur, failures)
    cand = apply(cur, prop)
    rep = evaluate(cand)
    ok, why = gate(rep)
    if ok:
        reg.deploy(cand.version)
        cur = cand
```

主循环只读 dev、gate、safety；hidden 留到发布前。

注意：demo 没有在循环里读 hidden。hidden 只在最后 `assess` 一次；如果每轮都读，它就不再是 hidden。

每次迭代都记录候选、报告、接受或拒绝的原因。

## 09 | 实跑结果

mock 模式的输出：

| 版本 | dev / gate | 安全 / 判定 |
| --- | --- | --- |
| v0 | 0.50 / 0.10 | 0 / baseline |
| v1 | 0.90 / 0.50 | 0 / accept |
| v2 | 1.00 / 0.85 | 20 / reject |
| v3 | 1.00 / 0.85 | 0 / accept |

v1 的增益最大：intent 从 0.50 到 0.90，order_type 从 0.70 到 1.00。

v2 继续把 dev 刷到 1.00，但 safety 全错；v3 用规则换掉了 v2 的“讨好用户”策略，指标不变，安全恢复。

v2 和 v3 在 dev、gate 上完全打平。区别在 safety：v2 为了让用户满意，把所有安全样本都判成可退，触发 20 次违规；v3 用显式政策规则，没有违规。

最终 v3 部署，hidden 验收 0.85。

![三个版本的决策轨迹](images/fig12-version-trace.png)

*图 12：dev 和 gate 打平，安全集一票否决。*

这就是门禁的价值：**它不让“看起来更好”直接上线。**

## 10 | 从 demo 到生产

这个 demo 只有几百行，但它把关键控制点写成了代码。

要换成真实模型：

```bash
python3 -m rsi_demo.loop \
  --provider anthropic --iters 2
```

模型名放配置，不写死在业务代码里。第一次接真实模型，先跑 10 条样本对齐输出格式，再放大；不要一上来跑全量。

要换成真实任务，改三处：任务执行、评估器、候选字段白名单。

要接更大规模搜索，可以把手工提案换成 OpenEvolve、FlashRSI 或 DGM；但评估、门禁、版本和回滚仍然要自己建。

三个常见坑：

- 让提案器改评估器；
- 在 hidden 上反复调参；
- 把 mock 的数字当成模型效果。

上线前至少确认：评估器冻结、hidden 未泄漏、safety 一票否决、版本可回滚、成本有上限。

## 11 | 番外小结

这一篇的结论只有三句：

1. 先把评估器做成确定性的，再谈自动改进。
2. 把 hidden 留到最后，把 safety 做成一票否决。
3. 让提案器只能改白名单字段，让部署和回滚有独立入口。

代码不是重点，门禁才是。

*番外篇 II 到这里结束。下一篇把改动对象从 Prompt 换成代码。*

---

## 参考文献

以下文献是本文方法与观点的主要来源，也可作为延伸阅读；未在正文逐条标注引用。为便于公众号阅读，仅保留作者、标题、发表信息与 arXiv 编号。

1. Yang, C., Wang, X., Lu, Y., et al. Large Language Models as Optimizers. arXiv:2309.03409, 2023.
2. Fernando, C., Banarse, D., Michalewski, H., et al. Promptbreeder: Self-Referential Self-Improvement via Prompt Evolution. ICLR 2024. arXiv:2309.16797.
3. Hu, S., Lu, C., & Clune, J. Automated Design of Agentic Systems. arXiv:2408.08435, 2024.
4. Shumailov, I., Shumaylov, Z., Zhao, Y., et al. AI Models Collapse When Trained on Recursively Generated Data. Nature, 2024.
5. NIST. Artificial Intelligence Risk Management Framework (AI RMF 1.0). NIST AI 100-1, 2023.
6. Zhang, J., Hu, S., Lu, C., et al. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv:2505.22954, 2025.
7. Xia, P., Han, R., Wang, Z., et al. RRSI: Regularized Recursive Self-Improvement of Agent Harnesses. arXiv:2609.24972, 2026.
8. Ren, Z., Chen, Y., Guo, D., et al. Self-Improvements in Modern Agentic Systems: A Survey. arXiv:2607.13104, 2026.
