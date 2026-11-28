#!/usr/bin/env bash
# llama.cpp b9299 / Qwen2.5-14B-Instruct BF16 GGUF / 2x RTX 4090
# Chat suite: CTX=32768 SLOTS=32 (1024 tokens per slot)
# Long/prefix: CTX=17408 SLOTS=4 (4352 tokens per slot)
set -euo pipefail

MODEL=${MODEL:-/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct-GGUF/Qwen2.5-14B-Instruct-bf16.gguf}
PORT=${PORT:-30003}
CTX=${CTX:-32768}
SLOTS=${SLOTS:-32}

exec env CUDA_VISIBLE_DEVICES=0,1 \
  llama-server -m "$MODEL" \
  --host 0.0.0.0 --port "$PORT" \
  -c "$CTX" -ngl 99 \
  --split-mode layer --tensor-split 1,1 \
  -np "$SLOTS" -b 2048 -ub 512 \
  --alias qwen2.5-14b \
  --cache-reuse 256
