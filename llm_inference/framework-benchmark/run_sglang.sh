#!/usr/bin/env bash
# SGLang 0.5.23 / Qwen2.5-14B-Instruct / 2x RTX 4090 (TP=2)
set -euo pipefail
source /home/louiss007/miniconda3/etc/profile.d/conda.sh
conda activate py311_sglang

MODEL=${MODEL:-/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct}
PORT=${PORT:-30001}
TP=${TP:-2}
MEM_FRACTION=${MEM_FRACTION:-0.85}

exec env CUDA_VISIBLE_DEVICES=0,1 \
  python -m sglang.launch_server \
  --model-path "$MODEL" \
  --served-model-name qwen2.5-14b \
  --tp-size "$TP" \
  --context-length 8192 \
  --mem-fraction-static "$MEM_FRACTION" \
  --max-running-requests 64 \
  --dtype bfloat16 \
  --host 0.0.0.0 --port "$PORT"
