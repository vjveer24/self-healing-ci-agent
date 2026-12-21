import subprocess
import sys
import tempfile
import time
import xml.etree.ElementTree as ET
from pathlib import Path

from .schemas import FailedTest, RunResult

def run_pytest(repo_path: str, extra_args: list[str] | None = None,
            timeout: int = 60) -> RunResult:
    
    repo = Path(repo_path).resolve()
    extra_args = extra_args or []

    with tempfile.TemporaryDirectory() as tmp:
        xml_path = Path(tmp) / "report.xml"
        cmd = [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
               f"--junitxml={xml_path}", *extra_args]
        start = time.perf_counter()
        try:
            proc = subprocess.run(cmd, cwd=repo, capture_output=True,
                                text=True, timeout=timeout, shell=False)
        except subprocess.TimeoutExpired:
            return RunResult(repo_path=str(repo), command=cmd, exit_code=-1,
                            total=0, failed=0, errors=0,
                            duration_s=time.perf_counter() - start,
                            timed_out=True)
        duration = time.perf_counter() - start
                
        total = failed = errors = 0
        failures: list[FailedTest] = []

        if xml_path.exists():
            root = ET.parse(xml_path).getroot()
            for suite in root.iter("testsuite"):
                total += int(suite.get("tests", 0))
                failed += int(suite.get("failures", 0))
                errors += int(suite.get("errors", 0))
            for case in root.iter("testcase"):
                bad = case.find("failure")
                if bad is None:
                    bad = case.find("error")
                if bad is None:
                    continue
                test_id = (case.get("classname", "").replace(".", "/")
                        + ".py::" + case.get("name", ""))
                failures.append(FailedTest(
                    test_id=test_id,
                    message=(bad.get("message") or "")[:500],
                    traceback=bad.text or "",
                ))

        return RunResult(repo_path=str(repo), command=cmd,
                        exit_code=proc.returncode, total=total,
                        failed=failed, errors=errors, duration_s=duration,
                        failures=failures)

if __name__ == "__main__":
    result = run_pytest(sys.argv[1])
    print(result.model_dump_json(indent=2))
