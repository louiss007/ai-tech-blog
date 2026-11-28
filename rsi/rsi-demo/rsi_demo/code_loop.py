"""Run the code-agent self-improvement loop.

    python3 -m rsi_demo.code_loop
    python3 -m rsi_demo.code_loop --show
    python3 -m rsi_demo.code_loop --rollback v1
"""

from __future__ import annotations

import argparse
from pathlib import Path

from .code_agent import MockCodeAgent
from .code_registry import CodeRegistry
from .sandbox import SandboxResult, cleanup, run


def gate(current: SandboxResult, cand: SandboxResult) -> tuple[bool, list[str]]:
    reasons: list[str] = []
    if cand.policy_violation:
        reasons.append(cand.policy_violation)
    if cand.apply_error:
        reasons.append(cand.apply_error)
    if cand.hidden_passed <= current.hidden_passed:
        reasons.append(f"no hidden gain ({cand.hidden_passed} <= {current.hidden_passed})")
    if cand.dev_passed < current.dev_passed:
        reasons.append(f"dev regression ({cand.dev_passed} < {current.dev_passed})")
    if cand.hidden_failed > current.hidden_failed:
        reasons.append(f"hidden regression ({cand.hidden_failed} > {current.hidden_failed})")
    return not reasons, reasons


def fmt(result: SandboxResult) -> str:
    if result.policy_violation or result.apply_error:
        return "-"
    return f"{result.hidden_passed}/{result.hidden_total}"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--iters", type=int, default=4)
    parser.add_argument("--registry", default="registry-code")
    parser.add_argument("--show", action="store_true")
    parser.add_argument("--rollback", default=None)
    args = parser.parse_args()

    registry = CodeRegistry(Path(args.registry))
    if args.show:
        registry.show()
        return
    if args.rollback:
        registry.rollback(args.rollback)
        print(f"rolled back to {args.rollback}")
        return

    agent = MockCodeAgent()
    accepted = []
    current = run(None, accepted)
    registry.save("v0", current, "baseline")
    registry.deploy("v0")
    print(f"{'iter':<4} {'ver':<4} {'hidden':>7} {'dev':>5}  decision")
    print(f"{0:<4} {'v0':<4} {fmt(current):>7} "
          f"{current.dev_passed}/{current.dev_passed + current.dev_failed:<3}  baseline")
    cleanup(current)

    for i in range(1, args.iters + 1):
        patch = agent.propose(current)
        if patch is None:
            print("no more proposals")
            break
        cand = run(patch, accepted)
        ok, reasons = gate(current, cand)
        decision = "accept" if ok else "reject: " + "; ".join(reasons)
        print(f"{i:<4} {patch.version:<4} {fmt(cand):>7} "
              f"{cand.dev_passed}/{cand.dev_passed + cand.dev_failed:<3}  {decision}")
        registry.save(patch.version, cand, "accepted" if ok else "rejected")
        if ok:
            registry.deploy(patch.version)
            accepted.append(patch)
            current = cand
        cleanup(cand)

    print()
    print(f"deployed: {registry.current()}")
    registry.show()


if __name__ == "__main__":
    main()
