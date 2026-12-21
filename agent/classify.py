import sys
from collections import Counter

from .runner import run_pytest
from .schemas import FlakinessReport


def classify_failures(repo_path: str, runs: int = 8, timeout: int = 60) -> list[FlakinessReport]:
    fail_counts: Counter[str] = Counter()
    for _ in range(runs):
        result = run_pytest(repo_path, timeout=timeout)
        for test_id in {f.test_id for f in result.failures}:
            fail_counts[test_id] += 1

    reports = []
    for test_id, n in sorted(fail_counts.items()):
        label = "deterministic" if n == runs else "flaky"
        reports.append(FlakinessReport(test_id=test_id, runs=runs, failures=n, label=label))
    return reports


if __name__ == "__main__":
    for r in classify_failures(sys.argv[1]):
        print(r.model_dump_json())