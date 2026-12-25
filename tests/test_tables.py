"""How escapes are averaged."""
import pytest

from convgate import tables
from convgate.tables import by_task, cell, contrast, escape, interval, on_their_own, set_c_report, table, with_bugs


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
    bugs = [one | {"bug": bug} for one, bug in zip(rows, (1, 1, 2, 1))]
    assert by_task(bugs, "edge", 20) == {"t": 0.5, "u": 0.5}
    assert by_task(rows, "edge", 20)["t"] == pytest.approx(2 / 3)
    assert contrast(by_task(bugs, "edge", 20), by_task(bugs, "targeted", 20)) == "+50.0 points; higher in 2, lower in 0 of 2 tasks"


def test_no_difference_and_all_and_tiny_shares_get_no_empty_interval():
    same = {str(n): 0.5 for n in range(8)}
    assert contrast(same, same | {"other": 1}) == "no difference in any of 8 tasks"
    assert cell(dict.fromkeys("abcdefgh", 1)) == "all"
    assert cell(dict.fromkeys("abcdefg", 0) | {"h": 1 / 960}).startswith("under 0.1% (0.0% to")


MISTAKE = {"bug": "late", "kind": "convention"}


def test_a_solution_counts_once_for_each_convention_mistake_and_right_ones_never():
    rows = [row("t", "01", [None, 0]), row("t", "02", [None, None]), row("t", "03", [0, 0])]
    labels = {"t": {"01": [MISTAKE, {"bug": "ends", "kind": "convention"}, {"bug": "loop", "kind": "logic"}], "03": [MISTAKE]}}
    found = with_bugs(rows, labels)
    assert [(one["solution"], one["bug"]) for one in found] == [("01", "late"), ("01", "ends"), ("03", "late")]
    assert by_task(found, "edge", 20) == {"t": (0.25 + 0.5) / 2}
    assert [one["bug"] for one in on_their_own([row("t", "01__late", [0])])] == ["late"]


def test_the_set_c_report_holds_the_two_planned_comparisons():
    c = [row("t", "01", [None, 0]), row("utc_days", "01", [0, 0]), row("u", "01", [None, None])]
    labels = {"t": {"01": [MISTAKE]}, "utc_days": {"01": [MISTAKE]}}
    report = set_c_report(c, [row("t", "01__late", [None, None])], [row("t", "b", [0, 0]), row("v", "b", [0, 0])], labels)
    assert report.startswith("3 solutions, 2 distinct convention mistakes in 2 tasks.")
    main, comparison = report.split("## Main question")[1].split("## Main comparison")
    assert "no difference in any of 1 tasks" in main
    assert "-25.0 points; higher in 0, lower in 1 of 2 tasks" in comparison
    assert "- t, late (1 solutions): random 0.0%, edge 50.0%" in report
    assert "### Only the 0 that all three sortings call a convention\n\nnone" in report


def test_the_report_repeats_the_comparisons_for_what_all_sortings_agree_on():
    c = [row("t", "01", [None, None]), row("u", "01", [0, 0])]
    labels = {"t": {"01": [MISTAKE | {"agreed": False}]}, "u": {"01": [MISTAKE | {"agreed": True}]}}
    part = set_c_report(c, [], [row("u", "b", [0, 0])], labels).split("### Only the 1 that all three")[1].split("###")[0]
    assert "Targeted minus edge: no difference in any of 1 tasks" in part


def test_intervals():
    assert interval([0.5] * 5) is None
    low, high = interval([0, 0, 0, 1, 1, 1])
    assert low < 0.5 < high and interval([0, 0, 0, 1, 1, 1]) == (low, high)
    assert cell({str(n): 0 for n in range(24)}) == "0 (at most 12% of tasks)"


def test_table_has_a_line_per_grader_with_equal_columns():
    lines = table([row("t", "s", [None, None])]).splitlines()
    assert len(lines) == 7 and {line.count("|") for line in lines} == {6}


def test_solutions_are_grouped_by_their_number_of_mistakes():
    def row(solution, naive, place):
        return {"task": "t", "solution": solution, "naive_rejects": naive, "first": {g: [place, None] for g in tables.GRADERS}}

    labels = {"t": {"1": [{}], "2": [{}] * 5, "3": []}}
    lines = tables.by_mistakes([row("1", False, 0), row("2", True, 0), row("3", False, 0)], labels).splitlines()
    assert lines[2] == "| 1 | 1 | 1 | 50.0% | 50.0% | 50.0% | 50.0% | 1 |"
    assert lines[3] == "| 3 or more | 1 | 0 | 0.0% | 0.0% | 0.0% | 0.0% | 0 |"
    assert lines[4].startswith("| all | 2 | 1 | 25.0%")
    assert tables.rejected_right([row("3", False, 0), row("4", False, None)], labels) == ["t 3"]


def test_new_inputs_are_counted_apart_from_changed_copies():
    counts = tables.fresh_inputs((5, 20), range(1001, 1003))
    assert len(counts) == 24
    assert all(1 <= first <= second < 20 for first, second in counts.values())
