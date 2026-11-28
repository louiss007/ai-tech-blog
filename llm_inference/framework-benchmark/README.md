# framework-benchmark

Qwen2.5-14B-Instruct 上 vLLM / SGLang / TensorRT-LLM 的统一压测工具。

配套文章：`../大模型推理框架实战对比.md`。

## 环境

- 2 × RTX 4090 24GB，PCIe，无 NVLink
- 模型：`/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct`
- vLLM 0.19.1 / SGLang 0.5.23 / TensorRT-LLM 1.2.1
- TP=2，BF16，`max_model_len=8192`
- 客户端依赖：`openai`、`transformers`、`numpy`；图表依赖 `matplotlib`
- 三个引擎各自使用独立的 conda 环境，启动脚本会自动 `conda activate`
- 脚本里的环境名（`py311_deploy` / `py311_sglang` / `py312_trtllm_qwen3`）是本机命名，换机器时需要改

## 使用

一次只启动一个引擎：

```bash
bash run_vllm.sh      # 端口 30000
bash run_sglang.sh    # 端口 30001
bash run_trtllm.sh    # 端口 30002
```

另一个终端跑压测：

```bash
bash run_bench.sh vllm 30000 qwen2.5-14b
bash run_bench.sh sglang 30001 qwen2.5-14b
bash run_bench.sh trtllm 30002 Qwen2.5-14B-Instruct
```

注意 TensorRT-LLM 暴露的模型名是 `Qwen2.5-14B-Instruct`，不是 `qwen2.5-14b`；启动后可以用 `curl http://127.0.0.1:30002/v1/models` 确认。

结果在 `results/<engine>.json`。全部跑完后：

```bash
python analyze.py     # 汇总表
python collect.py     # 图表 -> figures/
```

## 关键结果

| 维度 | vLLM | SGLang | TensorRT-LLM |
| --- | ---: | ---: | ---: |
| 单请求输出吞吐 | 56.6 tok/s | 56.2 tok/s | 56.1 tok/s |
| 32 并发输出吞吐 | 915.5 tok/s | 905.7 tok/s | 876.3 tok/s |
| 32 并发 TTFT P95 | 2354 ms | 2544 ms | 2572 ms |
| 4K 输入 c4 TTFT P95 | 2157 ms | 2635 ms | 3495 ms |
| 前缀命中 TTFT | 52.1 ms | 48.5 ms | 52.8 ms |
| 峰值显存/卡 | 20.6–21.8 GiB | 22.2–22.8 GiB | 19.3–20.7 GiB |
| 启动时间 | 101s 冷 / 31s 热 | 78s | 46s |

## 注意

- 两个 4090 会被 TP=2 占满，不要同时启动两个引擎；
- TensorRT-LLM 测的是 1.x 默认 PyTorch 后端，不是 `trtllm-build` 预编译 engine；
- TensorRT-LLM 必须用 `mpirun -np 2 trtllm-llmapi-launch trtllm-serve ...` 启动；直接 `trtllm-serve --tp_size 2` 在本机 OpenMPI 4.1.2 上会卡在 `MPI_Comm_spawn`；
- 绝对数字只适用于这套消费级双卡环境，换 H100/B200 需要重测。

## 口径

- 输入 512 / 输出 256，并发 1–32，测 TTFT、ITL、E2E、吞吐；
- 输入 4096 / 输出 128，测长上下文；
- 2048 共享前缀 + 64 后缀，测前缀复用；
- 温度 0，`ignore_eos=True`，每个请求输出长度固定；
- 每点先 warmup，再计时；
- 显存由 `nvidia-smi` 每 0.5 秒采样，取峰值。

## 注意

- 两个 4090 会被 TP=2 占满，不要同时启动两个引擎；
- TensorRT-LLM 测的是 1.x 默认 PyTorch 后端，不是 `trtllm-build` 预编译 engine；
- 绝对数字只适用于这套消费级双卡环境，换 H100/B200 需要重测。
