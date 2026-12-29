"""Made-up slips for the gap of click_sessions: each is the first reference with another order of the sessions."""
from pathlib import Path

SOURCE = (Path(__file__).parents[2] / "tasks" / "click_sessions" / "check.py").read_text(encoding="utf-8")
SORT = 'sessions.sort(key=lambda row: row["start"])'


def _slip(name, key):
    assert SOURCE.count(SORT) == 1
    space = {}
    exec(SOURCE.replace(SORT, f"sessions.sort(key=lambda row: {key})"), space)
    solve = space["reference"]
    solve.__name__ = name
    return solve


whole_rows = _slip("whole_rows", '(row["start"], row["user"], row["end"], row["clicks"], row["source"])')  # can crash on null
whole_rows_null_safe = _slip("whole_rows_null_safe", '(row["start"], row["user"], row["end"], row["clicks"], row["source"] or "")')
by_source = _slip("by_source", '(row["start"], row["user"], row["source"] or "")')
by_end_and_source = _slip("by_end_and_source", '(row["start"], row["user"], row["end"], row["source"] or "")')

SLIPS = {"same_start": [whole_rows, whole_rows_null_safe, by_source, by_end_and_source]}
