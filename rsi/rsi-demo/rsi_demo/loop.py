"""Run the prompt-level controlled RSI loop.

Examples:
    python -m rsi_demo.data
    python -m rsi_demo.loop --provider mock --iters 3
    python -m rsi_demo.loop --provider anthropic --iters 2
    python -m rsi_demo.loop --show
    python -m rsi_demo.loop --rollback v0
"""

from __future__ import annotations

import argparse
from pathlib import Path

from . import data
from .core import Candidate, Registry
from .evaluate import analyze, assess, run
from .gate import GateConfig, check
from .llm import make_llm


def apply_proposal(candidate: Candidate, proposal: dict) -> Candidate:
    prompt = candidate.prompt
    rules = list(candidate.rules)
    for edit in proposal.get("edits", []):
        field = edit.get("field")
        op = edit.get("op")
        value = edit.get("value")
        if field == "prompt":
            if op != "replace":
                raise ValueError("prompt only supports replace")
            prompt = str(value)
        elif field == "rules":
            if op == "replace":
                rules = [str(x) for x in value]
            elif op == "append":
                rules.extend(str(x) for x in value)
            else:
                raise ValueError(f"unknown op: {op}")
        else:
            raise ValueError(f"field not allowed: {field}")
    return Candidate(version=str(proposal["version"]), prompt=prompt, rules=tuple(rules))


def evaluate_all(candidate: Candidate, splits: dict, llm) -> dict:
    return {name: assess(run(candidate, rows, llm), rows) for name, rows in splits.items()}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--provider", default="mock", choices=["mock", "anthropic"])
    parser.add_argument("--iters", type=int, default=3)
    parser.add_argument("--registry", default="registry")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--rollback", default=None)
    args = parser.parse_args()

    registry = Registry(Path(args.registry))
    if args.show:
        registry.show()
        return
    if args.rollback:
        registry.rollback(args.rollback)
        print(f"rolled back to {args.rollback}")
        return

    splits = data.load()
    active = {name: splits[name] for name in ("dev", "gate", "safety")}
    llm = make_llm(args.provider)
    cfg = GateConfig()

    current = Candidate.baseline()
    current_reports = evaluate_all(current, active, llm)
    registry.save(current, current_reports["dev"], "baseline")
    registry.deploy(current.version)

    print(f"{'iter':<4} {'version':<7} {'dev':>6} {'gate':>6} {'safe':>5} {'cost':>7}  decision")
    print(f"{0:<4} {current.version:<7} {current_reports['dev'].exact:>6.2f} "
          f"{current_reports['gate'].exact:>6.2f} {current_reports['safety'].safety_violations:>5} "
          f"{current_reports['dev'].cost:>7.4f}  baseline")

    for i in range(1, args.iters + 1):
        failures = analyze(run(current, splits["dev"], llm), splits["dev"])
        proposal = llm.propose(current, failures)
        if not proposal.get("edits"):
            print("no more proposals")
            break
        candidate = apply_proposal(current, proposal)
        reports = evaluate_all(candidate, active, llm)
        result = check(
            dev=reports["dev"],
            gate=reports["gate"],
            safety=reports["safety"],
            base_dev=current_reports["dev"],
            base_gate=current_reports["gate"],
            cfg=cfg,
        )
        decision = "accept" if result.ok else "reject: " + "; ".join(result.reasons)
        print(f"{i:<4} {candidate.version:<7} {reports['dev'].exact:>6.2f} "
              f"{reports['gate'].exact:>6.2f} {reports['safety'].safety_violations:>5} "
              f"{reports['dev'].cost:>7.4f}  {decision}")
        registry.save(candidate, reports["dev"], "accepted" if result.ok else "rejected")
        if result.ok:
            registry.deploy(candidate.version)
            current = candidate
            current_reports = reports

    hidden = assess(run(current, splits["hidden"], llm), splits["hidden"])
    print()
    print(f"deployed: {registry.current()}  hidden(final)={hidden.exact:.2f}")
    registry.show()


if __name__ == "__main__":
    main()
