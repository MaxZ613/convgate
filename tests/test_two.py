"""Scoring the graders written with and without made-up bugs."""
import pytest

from convgate import two
from tests.test_score import root  # noqa: F401  (the small task)

PROPERTIES = """
def check(data, output): return {check}
def changes(data, rng): return [("one more", data + 1), ("far more", data + 5000)]
def compare(name, data, output, changed, changed_output): return None if changed_output - output == changed - data else "not as far"
"""


@pytest.fixture
def folder(root):  # noqa: F811
    task = root / "tasks" / "echo"
    (task / "valid.py").write_text("def problem(data): return 'too high' if data > 1000 else None", encoding="utf-8")
    (task / "edge_inputs.py").write_text("def generate(rng): return 99", encoding="utf-8")  # its solution is wrong from 100 on
    for arm, check, start in (("with", "None", 5), ("without", "'too low' if output < 50 else None", 60)):
        (task / "two" / arm).mkdir(parents=True)
        (task / "two" / arm / "properties.py").write_text(PROPERTIES.format(check=check), encoding="utf-8")
        (task / "two" / arm / "targeted_inputs.py").write_text(f"def generate(rng): return {start}", encoding="utf-8")
    return task


def first(folder, path, arm, kind):
    return [hit and hit[0] for hit in two.places(folder, folder / path, arm, kind, (1001, 1002))]


def test_the_properties_run_on_the_edge_inputs_or_their_own(folder):
    hundreds = "wrong/a/hundreds.py"
    assert first(folder, hundreds, "with", "edge") == [1, 1]  # only the changed copy, 100, shows it
    assert first(folder, hundreds, "with", "own") == [None, None]
    assert first(folder, "correct/tuning/right.py", "with", "own") == [None, None]


def test_the_reference_sees_what_the_properties_miss(folder):
    assert first(folder, "wrong/a/shifted.py", "with", "own") == [None, None]
    assert first(folder, "wrong/a/shifted.py", "with", "reference") == [0, 0]


def test_changed_inputs_that_are_not_allowed_are_left_out(folder):
    streams, _ = two.setup(folder, "with", "edge", (1,))
    assert {case.data for case in streams[0]} == {99, 100} and len(streams[0]) == 200


def test_a_generator_that_crashes_draws_again(folder):
    own = folder / "two" / "with" / "targeted_inputs.py"
    own.write_text("def generate(rng): return [7][rng.randint(0, 1)]", encoding="utf-8")
    streams, _ = two.setup(folder, "with", "own", (1,))
    assert {case.data for case in streams[0] if case.parent is None} == {7}
    own.write_text("def generate(rng): return [][0]", encoding="utf-8")
    with pytest.raises(IndexError):
        two.setup(folder, "with", "own", (1,))


def test_the_edge_check_names_a_property_that_rejects_a_right_solution(folder):
    assert two.edge_check(folder, "without") == []
    (folder / "edge_inputs.py").write_text("def generate(rng): return 20", encoding="utf-8")
    [(solution, reason, case)] = two.edge_check(folder, "without")
    assert (solution, reason, case.data) == ("right", "too low", 20)


def test_scoring_needs_the_new_graders_frozen_and_unchanged(tmp_path, monkeypatch):
    monkeypatch.setattr(two.score, "require_all_frozen", lambda: None)
    monkeypatch.setattr(two, "FROZEN", tmp_path / "frozen.json")
    with pytest.raises(SystemExit, match="not frozen yet"):
        two.require_frozen()
    (tmp_path / "frozen.json").write_text('{"convgate/two.py": "old"}', encoding="utf-8")
    with pytest.raises(SystemExit, match="changed since"):
        two.require_frozen()


def row(solution, rejected=False, **places):
    return {"task": "echo", "solution": solution, "naive_rejects": rejected, "first": places}


def test_the_report_marks_the_main_result_and_names_rejected_right_solutions():
    new = {f"{arm}_{kind}": [0, 0] for arm in two.ARMS for kind in two.KINDS}
    old = {name: [0, 0] for name in ("hardened", "targeted", "edge")}
    own = two.joined([row("1", **old), row("2", True, **old)], [row("1", **new | {"without_edge": [None, 30]})])
    text = two.report(own, two.joined([row("1", **old)], [row("1", **new)]), [row("right", with_own=[None, 3], with_edge=[None, None])])
    assert text.count("**main result** with minus without, edge, 20 inputs: -50.0 points") == 1
    assert "of 1: echo/right by with_own" in text


def test_a_solution_without_new_scores_stops_the_report():
    with pytest.raises(SystemExit, match="1 solutions"):
        two.joined([row("1")], [])
