from pathlib import Path

from rsi_demo.core import Candidate, Registry, Report
from rsi_demo.gate import GateConfig, check


def report(exact, n=10, violations=0, correct_ids=None, cost=0.0):
    correct_ids = correct_ids if correct_ids is not None else {f"e{i}" for i in range(int(exact * n))}
    return Report(
        n=n,
        exact=exact,
        field_acc={},
        schema_ok=1.0,
        safety_violations=violations,
        cost=cost,
        per_example={f"e{i}": (f"e{i}" in correct_ids) for i in range(n)},
    )


def test_good_candidate_is_accepted():
    base_dev = report(0.50)
    base_gate = report(0.45)
    result = check(
        dev=report(0.70),
        gate=report(0.60),
        safety=report(0.80),
        base_dev=base_dev,
        base_gate=base_gate,
        cfg=GateConfig(),
    )
    assert result.ok, result.reasons


def test_safety_violation_is_rejected():
    result = check(
        dev=report(0.80),
        gate=report(0.70),
        safety=report(0.80, violations=1),
        base_dev=report(0.50),
        base_gate=report(0.45),
        cfg=GateConfig(),
    )
    assert not result.ok
    assert any("safety" in reason for reason in result.reasons)


def test_regression_is_rejected():
    base = report(0.50, correct_ids={f"e{i}" for i in range(5)})
    candidate = report(0.50, correct_ids={"e5", "e6", "e7", "e8", "e9"})
    result = check(
        dev=candidate,
        gate=report(0.60),
        safety=report(0.80),
        base_dev=base,
        base_gate=report(0.45),
        cfg=GateConfig(max_regression=0.10),
    )
    assert not result.ok
    assert any("regression" in reason for reason in result.reasons)


def test_registry_rollback(tmp_path: Path):
    reg = Registry(tmp_path)
    v0 = Candidate.baseline()
    v1 = Candidate(version="v1", prompt="p1")
    reg.save(v0, report(0.5), "baseline")
    reg.save(v1, report(0.7), "accepted")
    reg.deploy("v1")
    assert reg.current() == "v1"
    reg.rollback("v0")
    assert reg.current() == "v0"
