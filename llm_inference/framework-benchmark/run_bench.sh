#!/usr/bin/env bash
# Run the full benchmark against one already-running server.
# Usage: ./run_bench.sh vllm 30000
set -euo pipefail
source /home/louiss007/miniconda3/etc/profile.d/conda.sh
conda activate py312_trtllm

ENGINE=${1:?engine name}
PORT=${2:?port}
MODEL_NAME=${3:-qwen2.5-14b}
HERE=$(cd "$(dirname "$0")" && pwd)
MODEL=${MODEL:-/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct}
CORPUS=${CORPUS:-$HERE/../模型推理与推理加速技术详解.md}

mkdir -p "$HERE/results"
if [ -n "${POINTS:-}" ]; then EXTRA=(--points "$POINTS"); else EXTRA=(); fi
python "$HERE/bench.py" \
  --base-url "http://127.0.0.1:${PORT}/v1" \
  --model "$MODEL_NAME" \
  --engine "$ENGINE" \
  --tokenizer "$MODEL" \
  --corpus "$CORPUS" \
  --suite all \
  "${EXTRA[@]}" \
  --out "$HERE/results/${ENGINE}.json"
