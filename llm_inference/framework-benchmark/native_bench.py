#!/usr/bin/env python3
"""Native PyTorch + Transformers baseline (no inference engine).

Loads Qwen2.5-14B with device_map="auto" (layer-wise pipeline across the two
GPUs), then measures prefill/TTFT and per-token latency with a LogitsProcessor.
This is intentionally the naive path: no PagedAttention, no continuous
batching, no tensor parallel.

Usage:
  python native_bench.py --model /path/Qwen2.5-14B-Instruct \
      --tokenizer /path/Qwen2.5-14B-Instruct \
      --corpus ../模型推理与推理加速技术详解.md --out results/native.json
"""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path

import numpy as np
import torch
from transformers import (AutoModelForCausalLM, AutoTokenizer, LogitsProcessor,
                          LogitsProcessorList)

from bench import GpuMemorySampler, PromptFactory, RequestResult, summarize


class TimerProcessor(LogitsProcessor):
    """Record one timestamp per generated token (called after prefill)."""

    def __init__(self):
        self.times: list[float] = []

    def __call__(self, input_ids, scores):
        self.times.append(time.perf_counter())
        return scores


def run_one(model, tok, prompt: str, output_len: int) -> RequestResult:
    inputs = tok(prompt, return_tensors="pt").to(model.device)
    timer = TimerProcessor()
    t0 = time.perf_counter()
    with torch.inference_mode():
        model.generate(
            **inputs,
            max_new_tokens=output_len,
            min_new_tokens=output_len,
            do_sample=False,
            use_cache=True,
            logits_processor=LogitsProcessorList([timer]),
            pad_token_id=tok.eos_token_id,
        )
    times = timer.times
    if not times:
        return RequestResult(ok=False, error="no generation steps")
    prompt_tokens = int(inputs.input_ids.shape[1])
    completion_tokens = len(times)
    return RequestResult(
        ok=True,
        ttft_ms=(times[0] - t0) * 1000.0,
        itl_ms=((times[-1] - times[0]) * 1000.0 / (completion_tokens - 1)
                if completion_tokens > 1 else 0.0),
        e2e_ms=(times[-1] - t0) * 1000.0,
        prompt_tokens=prompt_tokens,
        completion_tokens=completion_tokens,
        chunks=completion_tokens,
    )


def run_point(model, tok, factory, *, input_len, output_len, n_requests,
              mode="unique", prefix_len=0) -> dict:
    if mode == "prefix":
        prompts = [factory.shared_prefix(prefix_len, input_len)
                   for _ in range(n_requests)]
    else:
        prompts = [factory.unique(input_len) for _ in range(n_requests)]

    sampler = GpuMemorySampler()
    sampler.start()
    results: list[RequestResult] = []
    t0 = time.perf_counter()
    for i, prompt in enumerate(prompts):
        r = run_one(model, tok, prompt, output_len)
        results.append(r)
        print(f"  request {i + 1}/{n_requests}: "
              f"ttft={r.ttft_ms:.0f}ms itl={r.itl_ms:.1f}ms "
              f"tok/s={1000 / r.itl_ms if r.itl_ms else 0:.1f}", flush=True)
    wall = time.perf_counter() - t0
    out = summarize(results, wall)
    out["peak_gpu_mem_mib"] = sampler.stop()
    out["config"] = {"mode": mode, "input_len": input_len,
                     "output_len": output_len, "concurrency": 1,
                     "num_requests": n_requests,
                     "prefix_len": prefix_len if mode == "prefix" else 0}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--chat-requests", type=int, default=8)
    ap.add_argument("--long-requests", type=int, default=4)
    ap.add_argument("--chat-output", type=int, default=256)
    ap.add_argument("--long-output", type=int, default=128)
    args = ap.parse_args()

    print("loading tokenizer/model ...", flush=True)
    tok = AutoTokenizer.from_pretrained(args.tokenizer, trust_remote_code=True)
    t_load = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(
        args.model,
        torch_dtype=torch.bfloat16,
        device_map="auto",
        max_memory={0: "22GiB", 1: "22GiB"},
        trust_remote_code=True,
    )
    model.eval()
    load_s = time.perf_counter() - t_load
    print(f"loaded in {load_s:.1f}s; device map: {getattr(model, 'hf_device_map', None)}",
          flush=True)

    corpus = Path(args.corpus).read_text(encoding="utf-8")
    factory = PromptFactory(tok, corpus)
    out = {"engine": "native", "model": args.model, "load_s": round(load_s, 1),
           "device_map": {str(k): str(v) for k, v in
                          getattr(model, "hf_device_map", {}).items()},
           "points": {}}
    Path(args.out).parent.mkdir(parents=True, exist_ok=True)

    # Warm up kernels / allocator once.
    run_one(model, tok, factory.unique(512), 32)

    points = [
        ("chat_c1", 512, args.chat_output, args.chat_requests, "unique", 0),
        ("long_c1", 4096, args.long_output, args.long_requests, "unique", 0),
    ]
    for name, inp, outp, n, mode, prefix in points:
        print(f"[native] {name}: input={inp} output={outp} n={n}", flush=True)
        res = run_point(model, tok, factory, input_len=inp, output_len=outp,
                        n_requests=n, mode=mode, prefix_len=prefix)
        out["points"][name] = res
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                  encoding="utf-8")
        print(f"[native] {name}: ttft_p95={res['ttft_p95_ms']}ms "
              f"itl_p95={res['itl_p95_ms']}ms out={res['output_tps']}tok/s "
              f"ok={res['ok']}/{res['requests']} mem={res['peak_gpu_mem_mib']}",
              flush=True)


if __name__ == "__main__":
    main()
