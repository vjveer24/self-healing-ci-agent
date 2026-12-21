from pydantic import BaseModel
from typing import Literal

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
    
class FunctionChunk(BaseModel):
    file: str          # path relative to the repo, e.g. "calc.py"
    name: str
    start_line: int
    end_line: int
    source: str        # the function's full text


class Suspect(BaseModel):
    chunk: FunctionChunk
    reason: str        # "in traceback" or "called by test_x"
    history: str = ""  # recent git changes to these lines


class FlakinessReport(BaseModel):
    test_id: str
    runs: int
    failures: int
    label: Literal["deterministic", "flaky"]