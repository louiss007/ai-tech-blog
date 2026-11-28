#!/usr/bin/env bash
# TensorRT-LLM 1.2.1 (PyTorch backend) / Qwen2.5-14B-Instruct / 2x RTX 4090 (TP=2)
# Multi-GPU is launched through mpirun + trtllm-llmapi-launch; plain trtllm-serve
# relies on MPI_Comm_spawn, which can hang with system OpenMPI 4.1.
set -euo pipefail
source /home/louiss007/miniconda3/etc/profile.d/conda.sh
conda activate py312_trtllm_qwen3

MODEL=${MODEL:-/home/louiss007/workshop/nlp/llm-in-action-x/pre_model/Qwen2.5-14B-Instruct}
PORT=${PORT:-30002}
TP=${TP:-2}
KV_FRACTION=${KV_FRACTION:-0.5}

exec env CUDA_VISIBLE_DEVICES=0,1 \
  mpirun -np "$TP" trtllm-llmapi-launch \
  trtllm-serve serve "$MODEL" \
  --backend pytorch \
  --tp_size "$TP" \
  --max_seq_len 8192 \
  --max_batch_size 64 \
  --kv_cache_free_gpu_memory_fraction "$KV_FRACTION" \
  --host 0.0.0.0 --port "$PORT"
