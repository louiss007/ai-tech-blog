#!/usr/bin/env python3
"""Uniform OpenAI-compatible benchmark for vLLM / SGLang / TensorRT-LLM.

Measures TTFT, inter-token latency, end-to-end latency and throughput under
fixed prompt/output lengths and a range of concurrency levels.

Usage:
  python bench.py --base-url http://127.0.0.1:30000/v1 --model qwen2.5-14b \
      --engine vllm --tokenizer /path/to/Qwen2.5-14B-Instruct \
      --corpus ../模型推理与推理加速技术详解.md --suite all \
      --out results/vllm.json
"""
from __future__ import annotations

import argparse
import asyncio
import json
import random
import subprocess
import threading
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any

import numpy as np
from openai import AsyncOpenAI
from transformers import AutoTokenizer


# ---------------------------------------------------------------- prompts

class PromptFactory:
    def __init__(self, tokenizer, corpus: str, seed: int = 42):
        self.tok = tokenizer
        ids = tokenizer(corpus, add_special_tokens=False).input_ids
        if len(ids) < 8192:
            ids = ids * (8192 // max(len(ids), 1) + 1)
        self.ids = ids
        self.rng = random.Random(seed)

    def _decode(self, ids: list[int]) -> str:
        return self.tok.decode(ids, skip_special_tokens=True)

    def unique(self, n_tokens: int) -> str:
        start = self.rng.randrange(0, max(1, len(self.ids) - n_tokens))
        return self._decode(self.ids[start:start + n_tokens])

    def shared_prefix(self, prefix_tokens: int, suffix_tokens: int) -> str:
        prefix = self._decode(self.ids[:prefix_tokens])
        start = self.rng.randrange(prefix_tokens, len(self.ids) - suffix_tokens)
        return prefix + self._decode(self.ids[start:start + suffix_tokens])


# ---------------------------------------------------------------- metrics

@dataclass
class RequestResult:
    ok: bool
    ttft_ms: float = 0.0
    itl_ms: float = 0.0
    e2e_ms: float = 0.0
    prompt_tokens: int = 0
    completion_tokens: int = 0
    chunks: int = 0
    error: str = ""


def _pct(values: list[float], p: float) -> float:
    if not values:
        return 0.0
    return float(np.percentile(values, p))


def summarize(results: list[RequestResult], wall_s: float) -> dict[str, Any]:
    ok = [r for r in results if r.ok]
    ttft = [r.ttft_ms for r in ok]
    itl = [r.itl_ms for r in ok]
    e2e = [r.e2e_ms for r in ok]
    out_tokens = sum(r.completion_tokens for r in ok)
    in_tokens = sum(r.prompt_tokens for r in ok)
    return {
        "requests": len(results),
        "ok": len(ok),
        "errors": len(results) - len(ok),
        "wall_s": round(wall_s, 3),
        "ttft_p50_ms": round(_pct(ttft, 50), 2),
        "ttft_p95_ms": round(_pct(ttft, 95), 2),
        "ttft_p99_ms": round(_pct(ttft, 99), 2),
        "itl_p50_ms": round(_pct(itl, 50), 3),
        "itl_p95_ms": round(_pct(itl, 95), 3),
        "e2e_p50_ms": round(_pct(e2e, 50), 2),
        "e2e_p95_ms": round(_pct(e2e, 95), 2),
        "output_tps": round(out_tokens / wall_s, 2) if wall_s > 0 else 0.0,
        "request_rps": round(len(ok) / wall_s, 3) if wall_s > 0 else 0.0,
        "input_tps": round(in_tokens / wall_s, 2) if wall_s > 0 else 0.0,
        "avg_prompt_tokens": round(in_tokens / len(ok), 1) if ok else 0.0,
        "avg_completion_tokens": round(out_tokens / len(ok), 1) if ok else 0.0,
        "per_request_ttft_ms": [round(x, 2) for x in ttft],
        "sample_errors": [r.error for r in results if not r.ok][:3],
    }


# ---------------------------------------------------------------- memory

class GpuMemorySampler:
    def __init__(self, interval: float = 0.5):
        self.interval = interval
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.peak: dict[int, float] = {}

    def _loop(self):
        while not self._stop.is_set():
            try:
                out = subprocess.check_output(
                    ["nvidia-smi", "--query-gpu=index,memory.used",
                     "--format=csv,noheader,nounits"],
                    text=True, timeout=5,
                )
                for line in out.strip().splitlines():
                    idx, used = [x.strip() for x in line.split(",")]
                    self.peak[int(idx)] = max(self.peak.get(int(idx), 0.0), float(used))
            except Exception:
                pass
            self._stop.wait(self.interval)

    def start(self):
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self) -> dict[int, float]:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=2)
        return {k: round(v, 0) for k, v in sorted(self.peak.items())}


# ---------------------------------------------------------------- runner

async def one_request(client: AsyncOpenAI, model: str, prompt: str,
                      output_len: int) -> RequestResult:
    t0 = time.perf_counter()
    first_t = last_t = None
    chunks = 0
    usage = None
    try:
        stream = await client.completions.create(
            model=model,
            prompt=prompt,
            max_tokens=output_len,
            temperature=0,
            top_p=1,
            stream=True,
            stream_options={"include_usage": True},
            extra_body={"ignore_eos": True},
        )
        async for chunk in stream:
            now = time.perf_counter()
            if chunk.choices:
                text = chunk.choices[0].text or ""
                if text:
                    if first_t is None:
                        first_t = now
                    last_t = now
                    chunks += 1
            if getattr(chunk, "usage", None):
                usage = chunk.usage
        if first_t is None:
            raise RuntimeError("empty stream")
        completion_tokens = (usage.completion_tokens if usage else chunks)
        prompt_tokens = usage.prompt_tokens if usage else 0
        itl = ((last_t - first_t) * 1000.0 / (completion_tokens - 1)
               if completion_tokens > 1 else 0.0)
        return RequestResult(
            ok=True,
            ttft_ms=(first_t - t0) * 1000.0,
            itl_ms=itl,
            e2e_ms=(last_t - t0) * 1000.0,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            chunks=chunks,
        )
    except Exception as exc:  # noqa: BLE001
        return RequestResult(ok=False, error=f"{type(exc).__name__}: {exc}"[:300])


async def run_point(client: AsyncOpenAI, model: str, factory: PromptFactory,
                    *, concurrency: int, num_requests: int,
                    input_len: int, output_len: int,
                    mode: str, prefix_len: int = 0,
                    warmup: int = 0) -> dict[str, Any]:
    # Build prompts up front so prompt construction is not part of the timing.
    if mode == "prefix":
        prompts = [factory.shared_prefix(prefix_len, input_len) for _ in range(num_requests)]
    else:
        prompts = [factory.unique(input_len) for _ in range(num_requests)]

    # Warm up connections and kernels.
    for _ in range(warmup):
        await one_request(client, model, factory.unique(input_len), min(output_len, 32))

    queue: asyncio.Queue[int] = asyncio.Queue()
    for i in range(num_requests):
        queue.put_nowait(i)
    results: list[RequestResult | None] = [None] * num_requests

    async def worker():
        while True:
            try:
                i = queue.get_nowait()
            except asyncio.QueueEmpty:
                return
            results[i] = await one_request(client, model, prompts[i], output_len)

    t0 = time.perf_counter()
    await asyncio.gather(*(worker() for _ in range(concurrency)))
    wall = time.perf_counter() - t0
    return summarize([r for r in results if r is not None], wall)


SUITE_POINTS = [
    # name              mode      input  output  conc  n
    ("chat_c1",        "unique",   512,   256,    1,   32),
    ("chat_c2",        "unique",   512,   256,    2,   32),
    ("chat_c4",        "unique",   512,   256,    4,   48),
    ("chat_c8",        "unique",   512,   256,    8,   64),
    ("chat_c16",       "unique",   512,   256,   16,   96),
    ("chat_c32",       "unique",   512,   256,   32,  128),
    ("long_c1",        "unique",  4096,   128,    1,   16),
    ("long_c4",        "unique",  4096,   128,    4,   32),
    ("prefix_c1",      "prefix",    64,    64,    1,   16),
    ("prefix_c4",      "prefix",    64,    64,    4,   32),
]


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--engine", required=True)
    ap.add_argument("--tokenizer", required=True)
    ap.add_argument("--corpus", required=True)
    ap.add_argument("--suite", default="all",
                    choices=["all", "chat", "long", "prefix"])
    ap.add_argument("--out", required=True)
    ap.add_argument("--points", default="", help="comma-separated point names")
    args = ap.parse_args()

    tok = AutoTokenizer.from_pretrained(args.tokenizer, trust_remote_code=True)
    corpus = Path(args.corpus).read_text(encoding="utf-8")
    factory = PromptFactory(tok, corpus)
    client = AsyncOpenAI(base_url=args.base_url, api_key="EMPTY",
                         timeout=900, max_retries=0)

    wanted = set(args.points.split(",")) if args.points else None
    points = [p for p in SUITE_POINTS
              if (args.suite == "all" or p[0].startswith(args.suite))
              and (wanted is None or p[0] in wanted)]

    out: dict[str, Any] = {"engine": args.engine, "base_url": args.base_url,
                           "model": args.model, "points": {}}
    if Path(args.out).exists():
        out.update(json.loads(Path(args.out).read_text(encoding="utf-8")))
        out["points"] = out.get("points", {})
    out["engine"] = args.engine
    out["base_url"] = args.base_url
    out["model"] = args.model
    for name, mode, inp, outp, conc, n in points:
        sampler = GpuMemorySampler()
        sampler.start()
        res = await run_point(
            client, args.model, factory,
            concurrency=conc, num_requests=n,
            input_len=inp, output_len=outp,
            mode=mode, prefix_len=2048 if mode == "prefix" else 0,
            warmup=min(max(conc, 2), 8),
        )
        res["peak_gpu_mem_mib"] = sampler.stop()
        res["config"] = {"mode": mode, "input_len": inp, "output_len": outp,
                         "concurrency": conc, "num_requests": n,
                         "prefix_len": 2048 if mode == "prefix" else 0}
        out["points"][name] = res
        print(f"[{args.engine}] {name}: ttft_p95={res['ttft_p95_ms']}ms "
              f"itl_p95={res['itl_p95_ms']}ms out={res['output_tps']}tok/s "
              f"ok={res['ok']}/{res['requests']} mem={res['peak_gpu_mem_mib']}",
              flush=True)
        Path(args.out).parent.mkdir(parents=True, exist_ok=True)
        Path(args.out).write_text(json.dumps(out, ensure_ascii=False, indent=2),
                                  encoding="utf-8")

    await client.close()
    print(f"wrote {args.out}", flush=True)


if __name__ == "__main__":
    asyncio.run(main())
