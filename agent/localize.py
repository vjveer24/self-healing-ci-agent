import ast
import re
import subprocess
import sys
import textwrap
from pathlib import Path

from .chunker import chunk_file, chunk_repo, find_chunk_at_line, find_chunks_by_name
from .runner import run_pytest
from .schemas import FailedTest, FunctionChunk, Suspect

FRAME_RE = re.compile(r"^(\S+?\.py):(\d+):", re.MULTILINE)


def is_test_file(path: str) -> bool:
    p = Path(path)
    return p.name.startswith("test_") or p.name.endswith("_test.py") or "tests" in p.parts

def parse_frames(traceback: str, repo: Path) -> list[tuple[str, int]]:
    frames = []
    for m in FRAME_RE.finditer(traceback):
        rel, line = m.group(1).replace("\\", "/"), int(m.group(2))
        if (repo / rel).is_file():      # ignore library files outside the repo
            frames.append((rel, line))
    return frames


def called_names(func_source: str) -> list[str]:
    tree = ast.parse(textwrap.dedent(func_source))
    names = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call):
            if isinstance(node.func, ast.Name):
                names.append(node.func.id)
            elif isinstance(node.func, ast.Attribute):
                names.append(node.func.attr)
    return list(dict.fromkeys(names))   # remove duplicates, keep order

def git_history(repo: Path, chunk: FunctionChunk, n: int = 3, max_chars: int = 3000) -> str:
    cmd = ["git", "log", f"-n{n}", "--format=commit %h %s (%ar)",
        "-L", f"{chunk.start_line},{chunk.end_line}:{chunk.file}"]
    try:
        r = subprocess.run(cmd, cwd=repo, capture_output=True, text=True, timeout=15)
    except (subprocess.TimeoutExpired, FileNotFoundError):
        return ""
    return r.stdout[:max_chars] if r.returncode == 0 else ""

def _make(chunk: FunctionChunk, reason: str, repo: Path) -> Suspect:
    return Suspect(chunk=chunk, reason=reason, history=git_history(repo, chunk))


def localize_failure(failure: FailedTest, repo: Path) -> list[Suspect]:
    frames = parse_frames(failure.traceback, repo)
    suspects: list[Suspect] = []

    # Strategy 1: crashed inside a source (non-test) file. Innermost frame first.
    for rel, line in reversed(frames):
        if is_test_file(rel):
            continue
        chunk = find_chunk_at_line(chunk_file(repo / rel, repo), line)
        if chunk:
            suspects.append(_make(chunk, "in traceback", repo))

    # Strategy 2: the traceback only reaches the test, so look at what the test calls.
    if not suspects:
        source_chunks = [c for c in chunk_repo(repo) if not is_test_file(c.file)]
        for rel, line in reversed(frames):
            if not is_test_file(rel):
                continue
            test_chunk = find_chunk_at_line(chunk_file(repo / rel, repo), line)
            if test_chunk is None:
                continue
            for name in called_names(test_chunk.source):
                for c in find_chunks_by_name(source_chunks, name):
                    suspects.append(_make(c, f"called by {test_chunk.name}", repo))
            break

    return suspects


if __name__ == "__main__":
    repo = Path(sys.argv[1]).resolve()
    result = run_pytest(str(repo))
    for failure in result.failures:
        print(f"\n== {failure.test_id}")
        for s in localize_failure(failure, repo):
            c = s.chunk
            print(f"suspect: {c.file}::{c.name} lines {c.start_line}-{c.end_line} ({s.reason})")
            print(s.history or "(no git history)")