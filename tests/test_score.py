"""Scoring one small task, and the lock on the kept-aside sets."""
import json

import pytest

from convgate import score

CHECK = "def check(data, output): return None if output == data else 'no'\n"
GENERATE = "def generate(rng): return rng.randint({}, {})\n"
PROPERTIES = """
def check(data, output): return None
def changes(data, rng): return [("one more", data + 1)]
def compare(name, data, output, changed, changed_output): return None if changed_output == output + 1 else "not one more"
"""


@pytest.fixture
def root(tmp_path):
    folder = tmp_path / "tasks" / "echo"
    files = {
        "spec.md": "Return the input.", "check.py": CHECK, "valid.py": "def problem(data): return None", "properties.py": PROPERTIES,
        "examples.json": json.dumps([{"input": 1}, {"input": 2}]),
        "random_inputs.py": GENERATE.format(0, 9), "edge_inputs.py": GENERATE.format(100, 109),
        "targeted_inputs.py": GENERATE.format(50, 59),
        "wrong/a/hundreds.py": "def solve(data): return min(data, 99)",
        "wrong/a/shifted.py": "def solve(data): return data + 3",
        "correct/tuning/right.py": "def solve(data): return data",
    }
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text, encoding="utf-8")
    (tmp_path / "convgate").mkdir()
    for name in score.CODE:
        (tmp_path / "convgate" / name).write_text("", encoding="utf-8")
    return tmp_path


def places(folder, part, source, seeds=(1001, 1002)):
    return {solution: {grader: [hit and hit[0] for hit in found] for grader, found in by.items()}
            for solution, by in score.score(folder, part, source, seeds).items()}


def test_each_grader_uses_its_own_inputs(root):
    folder = root / "tasks" / "echo"
    assert places(folder, "wrong/a", "random") == {"hundreds": {"random": [None, None]}, "shifted": {"random": [0, 0]}}
    assert places(folder, "wrong/a", "edge")["hundreds"] == {"edge": [0, 0]}
    # without a reference, the same shift everywhere looks right
    assert places(folder, "wrong/a", "targeted")["shifted"] == {"targeted": [0, 0], "hardened": [None, None]}
    assert places(folder, "correct/tuning", "targeted")["right"] == {"targeted": [None, None], "hardened": [None, None]}


def test_inputs_that_are_not_allowed_are_drawn_again(root):
    folder = root / "tasks" / "echo"
    (folder / "valid.py").write_text("def problem(data): return 'too high' if data >= 100 else None", encoding="utf-8")
    (folder / "edge_inputs.py").write_text("def generate(rng): return rng.choice([5, 200])", encoding="utf-8")
    assert places(folder, "wrong/a", "edge")["hundreds"] == {"edge": [None, None]}


def test_trouble_caused_by_other_seeds_is_no_rejection(root, monkeypatch):
    folder = root / "tasks" / "echo"
    (folder / "correct" / "tuning" / "right.py").write_text("def solve(data): return data", encoding="utf-8")
    monkeypatch.setattr(score.runner, "MAX_REPLIES", 5000)  # enough for one seed, not for both
    monkeypatch.setattr(score.runner, "MAX_REPLY", 1000)
    assert places(folder, "correct/tuning", "random")["right"] == {"random": [None, None]}


def test_trouble_is_counted_by_kind():
    assert score.trouble([None, (3, "timed out after 5 s"), (1, "wrong sum"), (0, "timed out after 5 s")]) == {"timed out": 2}


def test_the_naive_grader_uses_the_examples_only(root):
    folder = root / "tasks" / "echo"
    assert score._naive(folder, "wrong/a") == {"hundreds": False, "shifted": True}


def test_kept_sets_need_frozen_and_unchanged_graders(root):
    frozen = root / "frozen.json"
    with pytest.raises(SystemExit, match="not frozen yet"):
        score.require_frozen(root, frozen)
    frozen.write_text(json.dumps(score.fingerprints(root)), encoding="utf-8")
    score.require_frozen(root, frozen)
    spec = root / "tasks" / "echo" / "properties.py"
    spec.write_bytes(spec.read_bytes().replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    score.require_frozen(root, frozen)  # other line endings are no change
    spec.write_text(PROPERTIES + "# more\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="tasks/echo/properties.py"):
        score.require_frozen(root, frozen)


def test_main_asks_for_the_lock_before_any_kept_set(monkeypatch):
    def refuse():
        raise SystemExit("locked")

    monkeypatch.setattr(score, "require_all_frozen", refuse)
    for name in score.KEPT:
        with pytest.raises(SystemExit, match="locked"):
            score.main(name, 1)


def test_set_c_goes_to_the_sealed_folder_and_nothing_of_it_is_printed(root, monkeypatch, capsys):
    folder = root / "tasks" / "echo"
    (folder / "attempts" / "c").mkdir(parents=True)

    class Now:  # in place of a pool of processes
        def __init__(self, jobs): pass
        def __enter__(self): return self
        def __exit__(self, *_): pass
        def submit(self, call, *args):
            found = {"01": True} if call is score._naive else {"01": {g: [(7, "no")] for g in score.STREAMS[args[2]]}}
            return type("Done", (), {"result": lambda self: found})()

    monkeypatch.setattr(score, "ProcessPoolExecutor", Now)
    monkeypatch.setattr(score, "require_all_frozen", lambda: None)
    monkeypatch.setattr(score, "TASKS", root / "tasks")
    monkeypatch.setattr(score, "RESULTS", root / "results")
    score.main("c", 1)
    line = json.loads((root / "results" / "sealed" / "c.jsonl").read_text(encoding="utf-8"))
    assert line["first"]["hardened"] == [7] and not (root / "results" / "c.jsonl").exists()
    assert "7" not in capsys.readouterr().out.replace(str(root), "")
