import ast
from pathlib import Path

from .schemas import FunctionChunk

SKIP_DIRS = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", "node_modules"}


def chunk_source(source: str, file: str) -> list[FunctionChunk]:
    try:
        tree = ast.parse(source)
    except SyntaxError:
        return []
    lines = source.splitlines()
    chunks = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            chunks.append(FunctionChunk(
                file=file,
                name=node.name,
                start_line=node.lineno,
                end_line=node.end_lineno,
                source="\n".join(lines[node.lineno - 1:node.end_lineno]),
            ))
    return chunks


def chunk_file(path: Path, repo: Path) -> list[FunctionChunk]:
    rel = path.relative_to(repo).as_posix()
    return chunk_source(path.read_text(encoding="utf-8"), rel)


def chunk_repo(repo: Path) -> list[FunctionChunk]:
    chunks = []
    for path in sorted(repo.rglob("*.py")):
        if SKIP_DIRS & set(path.relative_to(repo).parts):
            continue
        chunks.extend(chunk_file(path, repo))
    return chunks


def find_chunk_at_line(chunks: list[FunctionChunk], line: int) -> FunctionChunk | None:
    hits = [c for c in chunks if c.start_line <= line <= c.end_line]
    return min(hits, key=lambda c: c.end_line - c.start_line) if hits else None


def find_chunks_by_name(chunks: list[FunctionChunk], name: str) -> list[FunctionChunk]:
    return [c for c in chunks if c.name == name]