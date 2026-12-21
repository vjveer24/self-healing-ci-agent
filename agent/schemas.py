from pydantic import BaseModel


class FailedTest(BaseModel):
    test_id: str      # e.g. "tests/test_calc.py::test_average_basic"
    message: str      # the short assertion message
    traceback: str    # the full failure text


class RunResult(BaseModel):
    repo_path: str
    command: list[str]
    exit_code: int
    total: int
    failed: int
    errors: int
    duration_s: float
    timed_out: bool = False
    failures: list[FailedTest] = []