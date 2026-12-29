"""Counting mistakes per wrong solution: what counts, who is compared, and when a difference counts. Made-up numbers only."""
import json

import pytest

from convgate import counting as c


def label(*bugs):
    return [{"bug": bug} for bug in bugs]


def proof(**found):
    return {"mistakes": [{"bug": bug, "alone": alone, "only": only} for bug, (alone, only) in found.items()]}


def write(folder, key, labels, evidence, corrections=()):
    (folder / "labels").mkdir(parents=True)
    for name, data in (("key", key), ("corrections", list(corrections))):
        (folder / f"{name}.json").write_text(json.dumps(data), encoding="utf-8")
    for task in labels:
        (folder / "labels" / f"{task}.json").write_text(json.dumps(labels[task]), encoding="utf-8")
        (folder / "labels" / f"{task}.evidence.json").write_text(json.dumps(evidence[task]), encoding="utf-8")


def test_a_mistake_counts_if_either_repair_shows_it():
    assert c.shown({"01": label("a", "b")}, {"01": proof(a=(3, None), b=(0, 2))}) == {"01": 2}
    with pytest.raises(SystemExit, match="no proof of b"):
        c.shown({"01": label("a", "b")}, {"01": proof(a=(3, 0), b=(None, 0))})


def test_numbers_lead_back_to_the_model_and_corrections_apply_to_the_named_solutions(tmp_path):
    key = {"t": {"01": "stronger/claude-sonnet-5/07", "02": "c/03", "03": "stronger/claude-haiku-5-5/01"}}
    labels = {"t": {"01": label("a"), "02": label("a", "b"), "03": label("b")}}
    evidence = {"t": {"01": proof(a=(1, 1)), "02": proof(a=(1, 1), b=(1, 1)), "03": proof(b=(1, 1))}}
    write(tmp_path, key, labels, evidence, [{"task": "t", "attempts": ["01", "02"], "add": 1}, {"task": "u", "attempts": ["03"], "add": 1}])
    new, again = c.new_counts(tmp_path)
    assert new == {"claude-haiku-5-5": {("t", "claude-haiku-5-5/01"): 1}, "claude-sonnet-5": {("t", "claude-sonnet-5/07"): 2}}
    assert again == {("t", "03"): 3}
    assert c.new_counts(tmp_path, corrected=False)[1] == {("t", "03"): 2}


def test_an_unlabelled_solution_stops_the_count(tmp_path):
    write(tmp_path, {"t": {"01": "c/01", "02": "c/02"}}, {"t": {"01": label("a")}}, {"t": {"01": proof(a=(1, 1))}})
    with pytest.raises(SystemExit, match="t: labels for"):
        c.new_counts(tmp_path)


def test_what_was_found_later_replaces_the_first_labels_and_needs_proof(tmp_path):
    first, later = tmp_path / "first", tmp_path / "later"
    for folder in (first, later):
        folder.mkdir()
    (first / "t.json").write_text(json.dumps({"01": label("a"), "02": label("a", "b")}), encoding="utf-8")
    (first / "t.evidence.json").write_text("{}", encoding="utf-8")
    assert c.first_counts(first, later) == {("t", "01"): 1, ("t", "02"): 2}
    (later / "t.json").write_text(json.dumps({"01": label("a", "z")}), encoding="utf-8")
    (later / "t.evidence.json").write_text(json.dumps({"01": proof(a=(1, 1), z=(0, 0))}), encoding="utf-8")
    with pytest.raises(SystemExit, match="no proof of z"):
        c.first_counts(first, later)
    (later / "t.evidence.json").write_text(json.dumps({"01": proof(a=(1, 1), z=(0, 4))}), encoding="utf-8")
    assert c.first_counts(first, later) == {("t", "01"): 2, ("t", "02"): 2} and c.first_counts(first, None)["t", "01"] == 1
    (later / "t.json").write_text(json.dumps({"03": label("a")}), encoding="utf-8")
    (later / "t.evidence.json").write_text(json.dumps({"03": proof(a=(1, 1))}), encoding="utf-8")
    with pytest.raises(SystemExit, match="03.*no labels in the first study"):
        c.first_counts(first, later)


def test_a_missing_folder_of_later_finds_stops_the_count_and_the_real_one_adds_three(tmp_path):
    with pytest.raises(SystemExit, match="is missing"):
        c.first_counts(later=tmp_path / "none")
    first, now = c.first_counts(later=None), c.first_counts()
    assert (sum(first.values()), sum(now.values())) == (665, 668) and first.keys() == now.keys()


def test_every_task_counts_once():
    assert c.per_task({("t", "1"): 1, ("t", "2"): 3, ("u", "1"): 5}) == {"t": 2, "u": 5}


def test_a_gap_between_the_rounds_must_not_make_the_result():
    first = {(f"t{n}", "1"): 3 for n in range(8)}
    assert c.rounds_differ(first, first) == ({f"t{n}": 0 for n in range(8)}, False)
    low = {key: 2 for key in first}
    gaps, too_much = c.rounds_differ(low, first)
    assert set(gaps.values()) == {-1} and too_much
    base = c.per_task(first)
    assert c.verdict(c.per_task(low), base, -1, True).startswith("not detected, as it doesn't hold")
    assert c.verdict({task: 1 for task in base}, base, -1, True) == "detected"
    assert c.verdict(base, base, 0, False) == "not detected"


def test_share_passing_by_number_of_mistakes():
    rows = [{"task": "t", "solution": str(n), "naive_rejects": False, "first": {c.MAIN[0]: [None] * passes + [0] * (4 - passes)}}
            for n, passes in ((1, 4), (2, 2), (3, 0), (4, 0))]
    counts = {("t", "1"): 1, ("t", "2"): 1, ("t", "3"): 3, ("t", "4"): 7}
    assert c.by_number(counts, rows) == [("1", 2, 0.75), ("2", 0, None), ("3 or more", 2, 0)]


def test_copies_with_one_mistake_are_compared_on_shared_tasks_only():
    def one(task, passes):
        return {"task": task, "solution": f"{task}{passes}", "naive_rejects": False, "first": {c.MAIN[0]: [None] * passes + [0] * (4 - passes)}}
    text = c.against_single_mistakes([one("t", 4), one("new only", 4)], [one("t", 2), one("t", 0), one("old only", 4)])
    assert text.startswith("100.0% against 25.0%") and "+75.0 points; higher in 1, lower in 0 of 1 tasks" in text


def test_expected_mistakes_per_wrong_solution_if_independent():
    assert c.if_independent({"a": 3}) == pytest.approx(1)  # one bug alone: each wrong solution has it
    assert c.if_independent({"a": 5, "b": 5}) == pytest.approx(1 / 0.75)
    assert c.if_independent({"a": 10, "b": 10, "c": 10}) == pytest.approx(3)


def test_bugs_are_counted_per_model_without_the_solutions_counted_again(tmp_path):
    key = {"t": {"01": "stronger/claude-sonnet-5/07", "02": "c/03"}}
    write(tmp_path, key, {"t": {"01": label("a", "b"), "02": label("a")}}, {"t": {}})
    first = tmp_path / "first"
    first.mkdir()
    (first / "t.json").write_text(json.dumps({"03": label("a"), "04": label("a", "z")}), encoding="utf-8")
    (first / "t.evidence.json").write_text("{}", encoding="utf-8")
    assert c.bugs(tmp_path, first, None) == {"claude-haiku-5-5": {}, "claude-sonnet-5": {"t": {"a": 1, "b": 1}}, c.OLD: {"t": {"a": 2, "z": 1}}}
