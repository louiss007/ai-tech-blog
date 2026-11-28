#!/usr/bin/env python3
"""Render mobile-friendly benchmark charts for the WeChat practice series.

Reads ../framework-benchmark/results/*.json and writes 1500px-wide PNGs into
images/. Kept separate from make_diagrams.py (which owns fig01-14).
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BASE = Path(__file__).resolve().parent
RESULTS = BASE.parent / "framework-benchmark" / "results"
IMAGES = BASE / "images"

ENGINES = ["vllm", "sglang", "trtllm", "llamacpp", "native"]
LABELS = {"vllm": "vLLM", "sglang": "SGLang", "trtllm": "TRT-LLM",
          "llamacpp": "llama.cpp", "native": "PyTorch"}
LONG = {"vllm": "vLLM 0.19.1", "sglang": "SGLang 0.5.23",
        "trtllm": "TensorRT-LLM 1.2.1", "llamacpp": "llama.cpp",
        "native": "PyTorch 原生"}
COLORS = {"vllm": "#2563EB", "sglang": "#EA580C", "trtllm": "#7C3AED",
          "llamacpp": "#16A34A", "native": "#6B7280"}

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


def load():
    data = {}
    for e in ENGINES:
        p = RESULTS / f"{e}.json"
        if p.exists():
            data[e] = json.loads(p.read_text(encoding="utf-8"))
    return data


def save(fig, name):
    fig.savefig(IMAGES / f"{name}.png", dpi=200)
    plt.close(fig)


def five_stacks(data):
    metrics = [("output_tps", "输出吞吐 (tok/s)", "{:.1f}"),
               ("ttft_p50_ms", "TTFT P50 (ms)", "{:.0f}"),
               ("itl_p50_ms", "ITL P50 (ms/token)", "{:.1f}")]
    engines = [e for e in ENGINES if "chat_c1" in data[e]["points"]]
    fig, axes = plt.subplots(3, 1, figsize=(7.5, 9.2))
    pos = np.arange(len(engines))
    for ax, (key, ylabel, fmt) in zip(axes, metrics):
        vals = [data[e]["points"]["chat_c1"][key] for e in engines]
        ax.bar(pos, vals, 0.62, color=[COLORS[e] for e in engines])
        for x, v in zip(pos, vals):
            ax.text(x, v * 1.01, fmt.format(v), ha="center", va="bottom",
                    fontsize=9)
        ax.set_ylim(0, max(vals) * 1.18)
        ax.set_xticks(pos)
        ax.set_xticklabels([LABELS[e] for e in engines], fontsize=10)
        ax.set_ylabel(ylabel, fontsize=10)
        ax.set_title(ylabel.split(" (")[0], fontsize=12)
        ax.spines[["top", "right"]].set_visible(False)
    fig.suptitle("单请求：输入 512 / 输出 256", fontsize=14)
    fig.tight_layout(rect=(0, 0, 1, 0.97))
    save(fig, "fig15-five-stacks")


def line_chart(data, key, ylabel, title, name):
    fig, ax = plt.subplots(figsize=(7.5, 5.0))
    for e in ENGINES:
        if e not in data:
            continue
        xs, ys = [], []
        for pname, pt in data[e]["points"].items():
            if pname.startswith("chat_c"):
                xs.append(pt["config"]["concurrency"])
                ys.append(pt[key])
        order = np.argsort(xs)
        ax.plot(np.array(xs)[order], np.array(ys)[order], marker="o",
                markersize=5, linewidth=2, color=COLORS[e], label=LABELS[e])
    ax.set_xscale("log", base=2)
    ax.set_xticks([1, 2, 4, 8, 16, 32])
    ax.set_xticklabels(["1", "2", "4", "8", "16", "32"])
    ax.set_xlabel("并发请求数", fontsize=10)
    ax.set_ylabel(ylabel, fontsize=10)
    ax.set_title(title, fontsize=13, pad=10)
    ax.legend(frameon=False, fontsize=9, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, name)


def long_context(data):
    fig, ax = plt.subplots(figsize=(7.5, 5.0))
    points = ["long_c1", "long_c4"]
    engines = [e for e in ENGINES if e in data]
    pos = np.arange(len(points))
    width = 0.8 / len(engines)
    for i, e in enumerate(engines):
        vals = [data[e]["points"].get(p, {}).get("ttft_p95_ms", np.nan)
                for p in points]
        ax.bar(pos + (i - (len(engines) - 1) / 2) * width, vals, width,
               color=COLORS[e], label=LABELS[e])
    ax.set_xticks(pos)
    ax.set_xticklabels(["4K 输入 c=1", "4K 输入 c=4"], fontsize=10)
    ax.set_ylabel("TTFT P95 (ms)", fontsize=10)
    ax.set_title("长上下文 4K 输入的 TTFT", fontsize=13, pad=10)
    ax.legend(frameon=False, fontsize=8, ncol=2, loc="upper left")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    save(fig, "fig18-long-context")


def prefix_cache(data):
    engines = [e for e in ENGINES
               if "prefix_c1" in data[e]["points"]]
    cold, warm = [], []
    for e in engines:
        xs = data[e]["points"]["prefix_c1"]["per_request_ttft_ms"]
        cold.append(xs[0])
        warm.append(float(np.median(xs[1:])))
    fig, ax = plt.subplots(figsize=(7.5, 5.3))
    pos = np.arange(len(engines))
    ax.bar(pos - 0.19, cold, 0.38, color="#CBD5E1", label="冷启动")
    ax.bar(pos + 0.19, warm, 0.38, color=[COLORS[e] for e in engines],
           label="命中缓存（颜色对应引擎）")
    for i, e in enumerate(engines):
        ax.text(pos[i] - 0.19, cold[i] + 10, f"{cold[i]:.0f}",
                ha="center", fontsize=8)
        ax.text(pos[i] + 0.19, warm[i] + 10, f"{warm[i]:.1f}",
                ha="center", fontsize=8)
        ax.text(pos[i], max(cold[i], warm[i]) + 45,
                f"{cold[i] / warm[i]:.2f}×", ha="center", fontsize=10,
                color=COLORS[e], fontweight="bold")
    ax.set_xticks(pos)
    ax.set_xticklabels([LABELS[e] for e in engines], fontsize=9)
    ax.set_ylabel("TTFT (ms)", fontsize=10)
    ax.set_ylim(0, max(cold) * 1.30)
    ax.set_title("前缀复用：冷启动 vs 命中缓存", fontsize=13, pad=10)
    ax.legend(frameon=False, loc="upper center",
              bbox_to_anchor=(0.5, -0.13), ncol=2, fontsize=9)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout(rect=(0, 0.05, 1, 1))
    save(fig, "fig19-prefix-cache")


def main():
    IMAGES.mkdir(exist_ok=True)
    data = load()
    five_stacks(data)
    line_chart(data, "output_tps", "输出吞吐 (tok/s)",
               "输出吞吐随并发变化", "fig16-throughput")
    line_chart(data, "ttft_p95_ms", "TTFT P95 (ms)",
               "TTFT 随并发变化", "fig17-ttft")
    long_context(data)
    prefix_cache(data)
    print("wrote fig15-19 to", IMAGES)


if __name__ == "__main__":
    main()
