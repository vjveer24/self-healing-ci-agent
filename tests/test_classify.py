from pathlib import Path

from agent.classify import classify_failures

CASES = Path(__file__).resolve().parents[1] / "evals" / "cases"


def test_deterministic_failure_is_labeled():
    reports = classify_failures(str(CASES / "toy_offbyone"), runs=3)
    assert len(reports) == 2
    assert all(r.label == "deterministic" and r.failures == 3 for r in reports)