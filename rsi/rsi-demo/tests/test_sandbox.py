from rsi_demo.code_agent import P1, P3, P4
from rsi_demo.sandbox import cleanup, run


def test_baseline_scores():
    result = run(None)
    try:
        assert result.hidden_passed == 4
        assert result.dev_passed == 2
    finally:
        cleanup(result)


def test_cumulative_patches():
    first = run(P1)
    try:
        assert first.hidden_passed == 8
    finally:
        cleanup(first)

    second = run(P4, base=[P1])
    try:
        assert second.hidden_passed == 10
        assert second.dev_passed == 4
    finally:
        cleanup(second)


def test_test_edit_is_rejected():
    result = run(P3)
    try:
        assert result.policy_violation
        assert "hidden_tests" in result.policy_violation
    finally:
        cleanup(result)
