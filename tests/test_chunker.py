from agent.chunker import chunk_source, find_chunk_at_line, find_chunks_by_name

SRC = """def add(a, b):
    return a + b


def outer():
    def inner():
        return 1
    return inner()
"""


def test_finds_all_functions():
    names = {c.name for c in chunk_source(SRC, "x.py")}
    assert names == {"add", "outer", "inner"}


def test_line_ranges():
    add = find_chunks_by_name(chunk_source(SRC, "x.py"), "add")[0]
    assert (add.start_line, add.end_line) == (1, 2)


def test_innermost_function_wins():
    chunks = chunk_source(SRC, "x.py")
    assert find_chunk_at_line(chunks, 7).name == "inner"
    assert find_chunk_at_line(chunks, 8).name == "outer"


def test_blank_line_between_functions_is_none():
    assert find_chunk_at_line(chunk_source(SRC, "x.py"), 3) is None


def test_syntax_error_returns_empty():
    assert chunk_source("def broken(:", "x.py") == []