#!/usr/bin/env python3
"""Derive comparison tables (cold/warm prefix, SLO goodput, ratios) from results."""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ENGINES = ["vllm", "sglang", "trtllm", "llamacpp", "native"]


def load():
    out = {}
    for e in ENGINES:
        p = HERE / "results" / f"{e}.json"
        if p.exists():
            out[e] = json.loads(p.read_text(encoding="utf-8"))
    return out


def fmt(x, nd=1):
    return f"{x:.{nd}f}"


def main():
    data = load()

    print("## 单请求 (chat_c1, 512/256)\n")
    print("| engine | TTFT p50 | TTFT p95 | ITL p50 | ITL p95 | E2E p95 | out tok/s |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
    for e, d in data.items():
        p = d["points"].get("chat_c1")
        if not p:
            continue
        print(f"| {e} | {p['ttft_p50_ms']} | {p['ttft_p95_ms']} | {p['itl_p50_ms']} | "
              f"{p['itl_p95_ms']} | {p['e2e_p95_ms']} | {p['output_tps']} |")

    print("\n## 高并发 (chat_c32, 512/256)\n")
    print("| engine | out tok/s | req/s | TTFT p95 | ITL p95 |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for e, d in data.items():
        p = d["points"].get("chat_c32")
        if p:
            print(f"| {e} | {p['output_tps']} | {p['request_rps']} | "
                  f"{p['ttft_p95_ms']} | {p['itl_p95_ms']} |")
        else:
            print(f"| {e} | - | - | - | - |")

    print("\n## 前缀复用 (prefix_c1: 2048 共享前缀 + 64 输出)\n")
    print("| engine | cold TTFT | warm TTFT (median) | speedup |")
    print("| --- | ---: | ---: | ---: |")
    for e, d in data.items():
        p = d["points"].get("prefix_c1")
        if not p:
            continue
        xs = p["per_request_ttft_ms"]
        cold, warm = xs[0], float(np.median(xs[1:]))
        print(f"| {e} | {cold} | {fmt(warm)} | {fmt(cold / warm, 2)}x |")

    print("\n## TTFT P95 < 1000ms 下的最高吞吐\n")
    for e, d in data.items():
        rows = [(pt["output_tps"], n) for n, pt in d["points"].items()
                if n.startswith("chat_c") and pt["ttft_p95_ms"] < 1000]
        if rows:
            tps, name = max(rows)
            print(f"- {e}: {tps} tok/s @ {name}")
        else:
            print(f"- {e}: 无")

    print("\n## 长上下文 (4096/128)\n")
    print("| engine | c1 TTFT p95 | c1 out tok/s | c4 TTFT p95 | c4 out tok/s |")
    print("| --- | ---: | ---: | ---: | ---: |")
    for e, d in data.items():
        a = d["points"].get("long_c1")
        b = d["points"].get("long_c4")
        av = f"{a['ttft_p95_ms']} | {a['output_tps']}" if a else "- | -"
        bv = f"{b['ttft_p95_ms']} | {b['output_tps']}" if b else "- | -"
        print(f"| {e} | {av} | {bv} |")


if __name__ == "__main__":
    main()
