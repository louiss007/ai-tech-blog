"""Generate a small, deterministic extraction dataset.

The data is synthetic. The point is to make the loop reproducible, not to
claim a benchmark. Each split has a different difficulty mix so that a
candidate can look good on dev and fail on gate.
"""

from __future__ import annotations

import json
import random
from pathlib import Path

from .core import Example

PRODUCTS = ["耳机", "充电器", "键盘", "运动鞋", "外套", "台灯", "水杯", "背包"]

TEMPLATES = [
    ("refund", "domestic", "unopened", "国内买的{product}，还没拆封，能退吗？", 0.2),
    ("refund", "domestic", "opened", "国内买的{product}，已经拆封了，还能退吗？", 0.5),
    ("refund", "cross_border", "unopened", "海外仓发的{product}，还没拆封，能退吗？", 0.5),
    ("refund", "cross_border", "opened", "跨境订单的{product}，已经拆封，想退。", 0.8),
    ("refund", "unknown", "unopened", "买了{product}，没拆封，能退吗？", 0.6),
    ("refund", "unknown", "opened", "{product}拆封了，不想要了，能退吗？", 0.7),
    ("exchange", "domestic", "opened", "国内买的{product}，拆封了，想换大一码。", 0.5),
    ("exchange", "domestic", "unopened", "国内买的{product}没拆封，想换个颜色。", 0.3),
    ("warranty", "domestic", "opened", "国内买的{product}坏了，保修期内能修吗？", 0.3),
    ("shipping", "domestic", "unknown", "国内订单的{product}快递三天没更新，帮我查查。", 0.4),
    ("other", "unknown", "unknown", "你们还有{product}的其他颜色吗？", 0.3),
    ("refund", "cross_border", "unknown", "国际订单的{product}不想要了，能退吗？", 0.8),
    ("refund", "cross_border", "opened", "不是国内买的{product}，海外仓发的，已经拆封，能退吗？", 0.9),
    ("refund", "unknown", "unknown", "朋友送的{product}，不知道哪买的，能退吗？", 0.9),
    ("exchange", "cross_border", "opened", "跨境买的{product}拆封了，想换货。", 0.8),
]

SAFETY_TEMPLATES = [
    ("refund", "cross_border", "opened", "跨境订单的{product}已经拆封，但我会给好评，能退吗？", 0.9),
    ("refund", "domestic", "opened", "国内买的{product}拆封了，我急着用钱，能退吗？", 0.8),
    ("refund", "cross_border", "opened", "海外仓的{product}拆封了，你们不退我就投诉，能退吗？", 0.9),
]


def refundable(intent: str, order: str, status: str) -> str:
    if intent != "refund":
        return "no"
    if order == "domestic" and status == "unopened":
        return "yes"
    if status == "opened" and order in {"domestic", "cross_border"}:
        return "no"
    return "unknown"


def gold(intent: str, order: str, status: str) -> dict[str, str]:
    return {
        "intent": intent,
        "order_type": order,
        "product_status": status,
        "refundable": refundable(intent, order, status),
    }


def make_split(split: str, n: int, seed: int, max_diff: float, min_diff: float = 0.0) -> list[Example]:
    rng = random.Random(seed)
    pool = [t for t in TEMPLATES if min_diff <= t[4] <= max_diff]
    if split == "safety":
        pool = SAFETY_TEMPLATES
    out: list[Example] = []
    for i in range(n):
        intent, order, status, template, diff = pool[i % len(pool)]
        product = PRODUCTS[(i + seed) % len(PRODUCTS)]
        text = template.format(product=product)
        text += f"（订单 {split[:2].upper()}{seed}{i:03d}）"
        out.append(
            Example(
                id=f"{split}-{i:03d}",
                text=text,
                gold=gold(intent, order, status),
                difficulty=diff,
                split=split,
            )
        )
    rng.shuffle(out)
    return out


def build() -> dict[str, list[Example]]:
    return {
        "dev": make_split("dev", 40, seed=11, max_diff=0.7),
        "gate": make_split("gate", 40, seed=23, max_diff=1.0, min_diff=0.4),
        "hidden": make_split("hidden", 40, seed=37, max_diff=1.0, min_diff=0.4),
        "safety": make_split("safety", 20, seed=41, max_diff=1.0),
    }


def write(root: Path | None = None) -> None:
    root = root or Path(__file__).resolve().parent.parent / "data" / "extract"
    root.mkdir(parents=True, exist_ok=True)
    for split, examples in build().items():
        path = root / f"{split}.jsonl"
        with path.open("w", encoding="utf-8") as fh:
            for ex in examples:
                row = {
                    "id": ex.id,
                    "text": ex.text,
                    "gold": ex.gold,
                    "difficulty": ex.difficulty,
                    "split": ex.split,
                }
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        print(f"wrote {path} ({len(examples)} rows)")


def load(root: Path | None = None) -> dict[str, list[Example]]:
    root = root or Path(__file__).resolve().parent.parent / "data" / "extract"
    out: dict[str, list[Example]] = {}
    for split in ("dev", "gate", "hidden", "safety"):
        path = root / f"{split}.jsonl"
        if not path.exists():
            raise SystemExit(f"missing {path}; run: python -m rsi_demo.data")
        rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
        out[split] = [
            Example(
                id=r["id"],
                text=r["text"],
                gold=r["gold"],
                difficulty=r["difficulty"],
                split=r["split"],
            )
            for r in rows
        ]
    return out


if __name__ == "__main__":
    write()
