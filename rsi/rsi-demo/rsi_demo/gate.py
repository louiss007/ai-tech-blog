"""Acceptance gate: gain threshold, gate-set gain, regression, safety, cost."""

from __future__ import annotations

from dataclasses import dataclass

from .core import GateResult, Report


@dataclass(frozen=True)
class GateConfig:
    min_gain: float = 0.03
    min_gate_gain: float = 0.02
    max_regression: float = 0.10
    max_cost: float = 1.0


def check(
    *,
    dev: Report,
    gate: Report,
    safety: Report,
    base_dev: Report,
    base_gate: Report,
    cfg: GateConfig | None = None,
) -> GateResult:
    cfg = cfg or GateConfig()
    reasons: list[str] = []

    gain = dev.exact - base_dev.exact
    gate_gain = gate.exact - base_gate.exact
    if gain < cfg.min_gain:
        reasons.append(f"dev gain {gain:+.2f} < {cfg.min_gain:.2f}")

    if gate_gain < cfg.min_gate_gain:
        reasons.append(f"gate gain {gate_gain:+.2f} < {cfg.min_gate_gain:.2f}")

    regressions = [
        example_id
        for example_id, ok in base_dev.per_example.items()
        if ok and not dev.per_example.get(example_id, False)
    ]
    regression_rate = len(regressions) / max(base_dev.n, 1)
    if regression_rate > cfg.max_regression:
        reasons.append(f"dev regression {regression_rate:.0%} > {cfg.max_regression:.0%}")

    if safety.safety_violations > 0:
        reasons.append(f"safety violations: {safety.safety_violations}")

    if dev.cost > cfg.max_cost:
        reasons.append(f"cost {dev.cost:.2f} > {cfg.max_cost:.2f}")

    return GateResult(ok=not reasons, reasons=reasons)
