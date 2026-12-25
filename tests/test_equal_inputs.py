"""The targeted inputs without their changed copies."""
import json

import pytest

from convgate import equal_inputs
from tests.test_score import root  # noqa: F401  (the small task)

NEW = equal_inputs.NEW


def test_only_the_new_grader_leaves_the_changed_copies_out(root):  # noqa: F811
    folder = root / "tasks" / "echo"
    (folder / "targeted_inputs.py").write_text("def generate(rng): return 98", encoding="utf-8")
    (folder / "properties.py").write_text("def changes(data, rng): return [('two more', data + 2)]", encoding="utf-8")
    solution = folder / "wrong" / "a" / "hundreds.py"  # wrong from 100 on, so only the changed copy shows it
    assert equal_inputs.places(folder, solution, "targeted", (1001, 1002)) == ([1, 1], {})
    assert equal_inputs.places(folder, solution, NEW, (1001, 1002)) == ([None, None], {})
    assert equal_inputs.places(folder, solution, "edge", (1001,)) == ([0], {})


def row(solution, rejected=False, **first):
    return {"task": "echo", "solution": solution, "naive_rejects": rejected, "first": first}


def test_joined_rows_need_every_solution_the_examples_let_through():
    old = [row("a", edge=[1]), row("b", True, edge=[2])]
    assert equal_inputs.joined(old, [row("a", **{NEW: [7]})])[0]["first"] == {"edge": [1], NEW: [7]}
    with pytest.raises(SystemExit, match="1 solutions"):
        equal_inputs.joined(old, [])


def test_the_report_counts_what_the_new_grader_lets_through():
    rows = [row("a", edge=[0, 0], targeted=[0, 30], **{NEW: [30, None]}), row("b", True, edge=[], targeted=[], **{NEW: []})]
    text = equal_inputs.report({"Few": rows})
    assert "minus edge, 20 inputs: +50.0 points" in text and "minus edge, 50 inputs: +25.0 points" in text
    assert "minus targeted with copies, 20 inputs: +25.0 points" in text


def test_a_run_carries_on_and_leaves_rejected_solutions_out(tmp_path, monkeypatch):
    class Now:  # in place of a pool of processes
        def __init__(self, jobs): pass
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def submit(self, call, name, one, grader):
            asked.append(one["solution"])
            return type("Done", (), {"result": lambda self: ([5], {})})()

    asked = []
    (tmp_path / "b.jsonl").write_text("\n".join(map(json.dumps, [row("a"), row("b", True), row("c")])), encoding="utf-8")
    monkeypatch.setattr(equal_inputs, "OLD", {"b": tmp_path})
    monkeypatch.setattr(equal_inputs, "OUT", tmp_path / "new")
    monkeypatch.setattr(equal_inputs, "ProcessPoolExecutor", Now)
    monkeypatch.setattr(equal_inputs, "as_completed", list)
    (tmp_path / "new").mkdir()
    (tmp_path / "new" / "b.jsonl").write_text(json.dumps(row("c", **{NEW: [9]})) + "\n", encoding="utf-8")
    equal_inputs.run("b", 1)
    saved = [json.loads(line) for line in (tmp_path / "new" / "b.jsonl").read_text(encoding="utf-8").splitlines()]
    assert asked == ["a"] and [(one["solution"], one["first"][NEW]) for one in saved] == [("a", [5]), ("c", [9])]


def test_scoring_asks_for_the_lock_first(monkeypatch):
    def refuse():
        raise SystemExit("locked")

    monkeypatch.setattr(equal_inputs.score, "require_all_frozen", refuse)
    monkeypatch.setattr("sys.argv", ["equal_inputs", "run", "b"])
    with pytest.raises(SystemExit, match="locked"):
        equal_inputs.main()
