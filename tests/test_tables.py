"""How escapes are averaged."""
import pytest

from convgate.tables import by_task, cell, difference, escape, interval, table


def row(task, solution, edge, naive=False, targeted=(0, 0)):
    first = {"edge": list(edge), "targeted": list(targeted), "random": [0, 0], "hardened": [0, 0]}
    return {"task": task, "solution": solution, "naive_rejects": naive, "first": first}


def test_a_bug_passes_up_to_the_input_that_rejects_it():
    one = row("t", "s", [None, 19])
    assert [escape(one, "edge", size) for size in (5, 19, 20, 200)] == [1, 1, 0.5, 0.5]
    assert escape(one, "naive", 0) == 1


def test_what_the_examples_reject_never_passes():
    assert escape(row("t", "s", [None, None], naive=True), "edge", 5) == escape(row("t", "s", [None], naive=True), "naive", 0) == 0


def test_copies_then_bugs_then_tasks_count_equally():
    rows = [row("t", "a", [None, None]), row("t", "b", [None, None]), row("t", "c", [0, 0]), row("u", "d", [None, 0])]
    bugs = {("t", "a"): 1, ("t", "b"): 1, ("t", "c"): 2, ("u", "d"): 1}
    assert by_task(rows, "edge", 20, bugs) == {"t": 0.5, "u": 0.5}
    assert by_task(rows, "edge", 20)["t"] == pytest.approx(2 / 3)
    assert difference(rows, "edge", "targeted", 20, bugs) == (0.5, None)


def test_intervals():
    assert interval([0.5] * 5) is None
    low, high = interval([0, 0, 0, 1, 1, 1])
    assert low < 0.5 < high and interval([0, 0, 0, 1, 1, 1]) == (low, high)
    assert cell({str(n): 0 for n in range(24)}) == "0 (up to 12% of tasks)"


def test_table_has_a_line_per_grader_with_equal_columns():
    lines = table([row("t", "s", [None, None])]).splitlines()
    assert len(lines) == 7 and {line.count("|") for line in lines} == {6}
