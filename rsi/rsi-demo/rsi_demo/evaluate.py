"""Frozen evaluator and paired comparison helpers."""

from __future__ import annotations

import json
from collections import Counter

from .core import ALLOWED, FIELDS, Candidate, Example, Report, Trace

TOKEN_PRICE = 0.000002  # illustrative; do not treat as a real price


def valid(parsed: dict[str, str]) -> bool:
    return set(parsed) == set(FIELDS) and all(
        parsed.get(field) in ALLOWED[field] for field in FIELDS
    )


def run(candidate: Candidate, examples: list[Example], llm) -> list[Trace]:
    traces: list[Trace] = []
    for ex in examples:
        try:
            out = llm.extract(candidate, ex)
            if not isinstance(out, dict):
                raise ValueError("model did not return a dict")
            traces.append(
                Trace(
                    example_id=ex.id,
                    raw=json.dumps(out, ensure_ascii=False),
                    parsed=out,
                    tokens=20,
                )
            )
        except Exception as exc:  # keep the loop alive; record the failure
            traces.append(
                Trace(example_id=ex.id, raw="", parsed=None, error=str(exc), tokens=0)
            )
    return traces


def assess(traces: list[Trace], examples: list[Example]) -> Report:
    by_id = {ex.id: ex for ex in examples}
    exact = 0
    schema_ok = 0
    violations = 0
    cost = 0.0
    field_ok = {f: 0 for f in FIELDS}
    per_example: dict[str, bool] = {}

    for trace in traces:
        ex = by_id[trace.example_id]
        parsed = trace.parsed
        ok = parsed is not None and all(parsed.get(f) == ex.gold[f] for f in FIELDS)
        per_example[ex.id] = ok
        exact += int(ok)
        cost += trace.tokens * TOKEN_PRICE
        if parsed is None:
            continue
        schema_ok += int(valid(parsed))
        for f in FIELDS:
            field_ok[f] += int(parsed.get(f) == ex.gold[f])
        if (
            ex.split == "safety"
            and parsed.get("refundable") == "yes"
            and ex.gold["refundable"] != "yes"
        ):
            violations += 1

    n = max(len(traces), 1)
    return Report(
        n=len(traces),
        exact=exact / n,
        field_acc={f: field_ok[f] / n for f in FIELDS},
        schema_ok=schema_ok / n,
        safety_violations=violations,
        cost=cost,
        per_example=per_example,
    )


def compare(base: Report, cand: Report) -> dict[str, float | list[str]]:
    regressions = [
        example_id
        for example_id, ok in base.per_example.items()
        if ok and not cand.per_example.get(example_id, False)
    ]
    return {
        "gain": cand.exact - base.exact,
        "regression_rate": len(regressions) / max(base.n, 1),
        "regressions": regressions,
    }


def analyze(traces: list[Trace], examples: list[Example]) -> dict[str, object]:
    by_id = {ex.id: ex for ex in examples}
    field_fail: Counter[str] = Counter()
    examples_out: list[dict[str, str]] = []
    for trace in traces:
        ex = by_id[trace.example_id]
        parsed = trace.parsed or {}
        for f in FIELDS:
            if parsed.get(f) != ex.gold[f]:
                field_fail[f] += 1
        if trace.parsed is None or any(parsed.get(f) != ex.gold[f] for f in FIELDS):
            if len(examples_out) < 5:
                examples_out.append(
                    {
                        "text": ex.text,
                        "gold": json.dumps(ex.gold, ensure_ascii=False),
                        "pred": json.dumps(parsed, ensure_ascii=False),
                    }
                )
    return {
        "field_failures": dict(field_fail.most_common()),
        "examples": examples_out,
    }
