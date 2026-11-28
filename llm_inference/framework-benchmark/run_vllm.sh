#!/usr/bin/env bash
# vLLM 0.19.1 / Qwen2.5-14B-Instruct / 2x RTX 4090 (TP=2)
set -euo pipefail
source /home/louiss007/miniconda3/etc/profile.d/conda.sh
conda activate py311_deploy

MODEL=${MODEL:-/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct}
PORT=${PORT:-30000}
TP=${TP:-2}
GPU_MEM=${GPU_MEM:-0.85}

exec env CUDA_VISIBLE_DEVICES=0,1 VLLM_LOGGING_LEVEL=INFO \
  vllm serve "$MODEL" \
  --served-model-name qwen2.5-14b \
  --tensor-parallel-size "$TP" \
  --max-model-len 8192 \
  --gpu-memory-utilization "$GPU_MEM" \
  --dtype bfloat16 \
  --enable-prefix-caching \
  --max-num-seqs 64 \
  --port "$PORT" --host 0.0.0.0
