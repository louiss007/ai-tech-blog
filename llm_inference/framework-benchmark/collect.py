#!/usr/bin/env python3
"""Aggregate benchmark JSON files and render comparison charts."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

HERE = Path(__file__).resolve().parent
RESULTS = HERE / "results"
FIGURES = HERE / "figures"
FIGURES.mkdir(exist_ok=True)

ENGINES = ["vllm", "sglang", "trtllm", "llamacpp", "native"]
LABELS = {"vllm": "vLLM 0.19.1", "sglang": "SGLang 0.5.23",
          "trtllm": "TensorRT-LLM 1.2.1", "llamacpp": "llama.cpp (BF16 GGUF)",
          "native": "PyTorch 原生 generate"}
COLORS = {"vllm": "#2563EB", "sglang": "#EA580C", "trtllm": "#7C3AED",
          "llamacpp": "#16A34A", "native": "#6B7280"}
SHORT = {"vllm": "vLLM", "sglang": "SGLang", "trtllm": "TRT-LLM",
         "llamacpp": "llama.cpp", "native": "PyTorch"}

matplotlib.rcParams.update({
    "font.sans-serif": ["Noto Sans CJK JP", "Noto Sans CJK SC",
                        "Droid Sans Fallback", "DejaVu Sans"],
    "axes.unicode_minus": False,
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#D1D5DB",
    "axes.grid": True,
    "grid.color": "#E5E7EB",
    "grid.linewidth": 0.8,
    "font.size": 11,
})


def load() -> dict[str, dict]:
    data = {}
    for e in ENGINES:
        p = RESULTS / f"{e}.json"
        if p.exists():
            data[e] = json.loads(p.read_text(encoding="utf-8"))
    return data


def chat_series(data, key):
    out = {}
    for e, d in data.items():
        xs, ys = [], []
        for name, pt in d["points"].items():
            if name.startswith("chat_c"):
                xs.append(pt["config"]["concurrency"])
                ys.append(pt[key])
        order = np.argsort(xs)
        out[e] = (np.array(xs)[order], np.array(ys)[order])
    return out


def line_chart(data, key, ylabel, title, fname, logy=False):
    fig, ax = plt.subplots(figsize=(8, 4.8))
    series = chat_series(data, key)
    for e, (xs, ys) in series.items():
        ax.plot(xs, ys, marker="o", markersize=5, linewidth=2,
                color=COLORS[e], label=LABELS[e])
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8, 16, 32])
    ax.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    if logy:
        ax.set_yscale("log")
    ax.set_xlabel("并发请求数 (concurrency)")
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{fname}.svg")
    fig.savefig(FIGURES / f"{fname}.png", dpi=200)
    plt.close(fig)


def bar_chart(data, points, metric, ylabel, title, fname):
    fig, ax = plt.subplots(figsize=(9, 4.6))
    xs = np.arange(len(points))
    engines = [e for e in ENGINES if e in data]
    width = 0.8 / max(len(engines), 1)
    for i, e in enumerate(engines):
        vals = [data[e]["points"].get(p, {}).get(metric, np.nan) for p in points]
        ax.bar(xs + (i - (len(engines) - 1) / 2) * width, vals, width,
               color=COLORS[e], label=LABELS[e])
    labels = [{"long_c1": "长上下文 4K\nc=1",
               "long_c4": "长上下文 4K\nc=4",
               "prefix_c1": "前缀复用 2K\nc=1",
               "chat_c1": "短输入 512\nc=1"}.get(p, p) for p in points]
    ax.set_xticks(xs)
    ax.set_xticklabels(labels)
    ax.set_ylabel(ylabel)
    ax.set_title(title, fontsize=13, pad=12)
    ax.legend(frameon=False)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    fig.savefig(FIGURES / f"{fname}.svg")
    fig.savefig(FIGURES / f"{fname}.png", dpi=200)
    plt.close(fig)


def prefix_chart(data):
    engines = [e for e in ENGINES
               if e in data and "prefix_c1" in data[e]["points"]]
    cold, warm = [], []
    for e in engines:
        xs = data[e]["points"]["prefix_c1"]["per_request_ttft_ms"]
        cold.append(xs[0])
        warm.append(float(np.median(xs[1:])))

    fig, ax = plt.subplots(figsize=(8, 5.0))
    pos = np.arange(len(engines))
    ax.bar(pos - 0.19, cold, 0.38, color="#CBD5E1", label="冷启动（首个请求）")
    ax.bar(pos + 0.19, warm, 0.38, color=[COLORS[e] for e in engines],
           label="命中缓存（后续中位数，颜色对应引擎）")
    for i, e in enumerate(engines):
        ax.text(pos[i] - 0.19, cold[i] + 10, f"{cold[i]:.0f}", ha="center", fontsize=9)
        ax.text(pos[i] + 0.19, warm[i] + 10, f"{warm[i]:.1f}", ha="center", fontsize=9)
        ax.text(pos[i], max(cold[i], warm[i]) + 55, f"{cold[i] / warm[i]:.2f}×",
                ha="center", fontsize=11, color=COLORS[e], fontweight="bold")
    ax.set_xticks(pos)
    ax.set_xticklabels([LABELS[e] for e in engines], fontsize=10)
    ax.set_ylabel("TTFT (ms)")
    ax.set_ylim(0, max(cold) * 1.30)
    ax.set_title("前缀复用：冷启动 vs 命中缓存（2K 共享前缀）", fontsize=13, pad=12)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.14),
              ncol=2, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    fig.savefig(FIGURES / "fig_prefix.svg")
    fig.savefig(FIGURES / "fig_prefix.png", dpi=200)
    plt.close(fig)


def stack_chart(data):
    """Single-request comparison across all five stacks (3 panels)."""
    engines = [e for e in ENGINES
               if e in data and "chat_c1" in data[e]["points"]]
    metrics = [("output_tps", "输出吞吐 (tokens/s)", "{:.1f}"),
               ("ttft_p50_ms", "TTFT P50 (ms)", "{:.0f}"),
               ("itl_p50_ms", "ITL P50 (ms/token)", "{:.1f}")]
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.4))
    pos = np.arange(len(engines))
    for ax, (key, ylabel, fmt) in zip(axes, metrics):
        vals = [data[e]["points"]["chat_c1"][key] for e in engines]
        ax.bar(pos, vals, 0.62, color=[COLORS[e] for e in engines])
        for x, v in zip(pos, vals):
            ax.text(x, v * 1.02, fmt.format(v), ha="center", va="bottom", fontsize=9)
        ax.set_xticks(pos)
        ax.set_xticklabels([SHORT[e] for e in engines], fontsize=9)
        ax.set_ylabel(ylabel)
        ax.set_title(ylabel.split(" (")[0], fontsize=11)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("单请求（输入 512 / 输出 256，c=1）", fontsize=13)
    fig.tight_layout()
    fig.savefig(FIGURES / "fig_stacks.svg")
    fig.savefig(FIGURES / "fig_stacks.png", dpi=200)
    plt.close(fig)


def main():
    data = load()
    if not data:
        raise SystemExit("no results found")

    line_chart(data, "ttft_p95_ms", "TTFT P95 (ms)",
               "首 Token 延迟随并发变化（输入 512 / 输出 256）", "fig_ttft")
    line_chart(data, "itl_p95_ms", "ITL P95 (ms/token)",
               "Token 间延迟随并发变化（输入 512 / 输出 256）", "fig_itl")
    line_chart(data, "output_tps", "输出吞吐 (tokens/s)",
               "输出吞吐随并发变化（输入 512 / 输出 256）", "fig_throughput")
    line_chart(data, "e2e_p95_ms", "端到端 P95 (ms)",
               "端到端延迟随并发变化（输入 512 / 输出 256）", "fig_e2e")

    bar_chart(data, ["long_c1", "long_c4"], "ttft_p95_ms",
              "TTFT P95 (ms)", "长上下文 4K 输入的 TTFT", "fig_long")
    prefix_chart(data)
    stack_chart(data)

    # Summary table
    rows = ["| engine | point | ttft_p95 | itl_p95 | e2e_p95 | out_tps | rps | mem |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |"]
    for e in ENGINES:
        if e not in data:
            continue
        for name, p in data[e]["points"].items():
            mem = p.get("peak_gpu_mem_mib", {})
            mem_s = "/".join(str(int(v)) for v in mem.values()) if mem else "-"
            rows.append(f"| {e} | {name} | {p['ttft_p95_ms']} | {p['itl_p95_ms']} | "
                        f"{p['e2e_p95_ms']} | {p['output_tps']} | {p['request_rps']} | {mem_s} |")
    (RESULTS / "summary.md").write_text("\n".join(rows), encoding="utf-8")
    for f in FIGURES.glob("*.svg"):
        f.write_text("\n".join(line.rstrip() for line in
                               f.read_text(encoding="utf-8").splitlines()) + "\n",
                     encoding="utf-8")
    print("\n".join(rows))
    print(f"figures -> {FIGURES}")


if __name__ == "__main__":
    main()
