# rsi-demo — 两个最小 RSI 闭环

配套公众号番外篇 II 和 III 的可运行示例。

- `rsi_demo.loop`：Prompt 级受控 RSI Loop（结构化抽取）
- `rsi_demo.code_loop`：代码 Agent 自修改（沙箱 + 隐藏测试 + 回滚）

默认使用 mock 模型，不需要 API Key。mock 的数字是脚本化示意，不是模型实测。

## 安装

```bash
cd rsi/rsi-demo
python3 -m pip install -r requirements.txt
```

## 运行

```bash
cd rsi/rsi-demo
python3 -m rsi_demo.data          # 生成抽取数据
python3 -m rsi_demo.loop          # 跑 Prompt 级闭环
python3 -m rsi_demo.code_loop     # 跑代码 Agent 闭环
python3 -m pytest -q              # 跑门禁与沙箱测试
```

真实模型是可选的：

```bash
pip install anthropic
export ANTHROPIC_API_KEY=...
python3 -m rsi_demo.loop --provider anthropic --iters 2
```

模型默认 `claude-opus-5-5`，可用 `RSI_MODEL` 覆盖。

## 版本库

```bash
python3 -m rsi_demo.loop --show
python3 -m rsi_demo.loop --rollback v0
```

`registry/versions/*.json` 保存候选、哈希、状态和报告；`registry/current.json`
只保存当前部署版本。代码示例另有 `registry-code/`。

## 边界

- 沙箱只做路径白名单、超时和临时目录隔离，不是生产级容器隔离。
- 评估器、数据切分和门禁阈值都是教学示例，不是 benchmark。
- 生产环境还需要独立凭证、网络限制、审计日志和人工审批。
