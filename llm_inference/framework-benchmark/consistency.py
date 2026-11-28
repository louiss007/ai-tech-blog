#!/usr/bin/env python3
"""Greedy-output sanity check across engines (same prompts, non-streaming)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from openai import OpenAI

PROMPTS = [
    "用三句话解释 Prefill 和 Decode 的区别。",
    "写一个 Python 函数，计算两个矩阵的乘积。",
    "KV Cache 的显存占用为什么随上下文长度线性增长？",
    "比较 vLLM、SGLang、TensorRT-LLM 各自适合的场景。",
    "什么是 Continuous Batching？它解决了什么问题？",
    "估算 70B 模型在 8 卡 H100 上做 BF16 推理的显存分配。",
    "解释 PagedAttention 中 block table 的作用。",
    "用一句话总结推理成本的两个放大器。",
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--max-tokens", type=int, default=128)
    args = ap.parse_args()

    client = OpenAI(base_url=args.base_url, api_key="EMPTY", timeout=600)
    outputs = []
    for p in PROMPTS:
        r = client.completions.create(
            model=args.model, prompt=p, max_tokens=args.max_tokens,
            temperature=0, top_p=1, extra_body={"ignore_eos": True},
        )
        outputs.append({"prompt": p, "text": r.choices[0].text,
                        "completion_tokens": r.usage.completion_tokens})
        print(f"[{args.engine}] {p[:24]}... -> {r.usage.completion_tokens} tokens",
              flush=True)
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    Path(args.out).write_text(json.dumps(outputs, ensure_ascii=False, indent=2),
                              encoding="utf-8")


if __name__ == "__main__":
    main()
