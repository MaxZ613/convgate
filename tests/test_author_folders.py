"""What the authors of part 2 find in their folders, and the tool's new stops."""
import json

import pytest

from convgate import harden
from convgate.task import TASKS, load_module
from tests.test_score import CHECK, PROPERTIES

tool = load_module(TASKS.parent / "tools" / "make_author_folders.py")


def test_each_author_gets_what_the_plan_allows_and_nothing_else(tmp_path):
    out, key = tmp_path / "two", tmp_path / "authors.json"
    tool.main(out, key)
    authors = json.loads(key.read_text(encoding="utf-8"))
    names = {path.parent.name for path in TASKS.glob("*/spec.md")}
    assert sorted((a["task"], a["arm"]) for a in authors.values()) == sorted((name, arm) for name in names for arm in tool.ARMS)
    for number, author in authors.items():
        found = {path.relative_to(out / number).as_posix() for path in (out / number).rglob("*") if path.is_file()}
        inside = f"tasks/{author['task']}/"
        allowed = {"BRIEF.md", *(f"convgate/{name}" for name in tool.CODE), *(inside + name for name in tool.FILES)}
        parts = {"/".join(path.removeprefix(inside).split("/")[:2]) for path in found - allowed}
        assert allowed <= found and parts == ({"correct/tuning", "wrong/a"} if author["arm"] == "with" else {"correct/tuning"})
        text = (out / number / "BRIEF.md").read_text(encoding="utf-8")
        assert "[[" not in text and "<repo>" not in text and ("set A" in text) == (author["arm"] == "with")


@pytest.fixture
def folder(tmp_path, monkeypatch):
    task = tmp_path / "tasks" / "echo"
    files = {"check.py": CHECK, "valid.py": "def problem(data): return None", "properties.py": PROPERTIES,
             "targeted_inputs.py": "def generate(rng): return rng.randint(0, 9)",
             "random_inputs.py": "def generate(rng): return rng.randint(20, 29)",
             "wrong/a/one_more.py": "def solve(data): return data * 2",
             "correct/tuning/right.py": "def solve(data): return data"}
    for name, text in files.items():
        (task / name).parent.mkdir(parents=True, exist_ok=True)
        (task / name).write_text(text, encoding="utf-8")
    monkeypatch.setattr(harden, "TASKS", tmp_path / "tasks")
    monkeypatch.setattr(harden, "LOG", tmp_path / "rounds.jsonl")
    return task


def test_no_round_follows_one_that_caught_everything(folder):
    harden.main("echo", False)
    assert (folder.parents[1] / "rounds" / "echo-1" / "properties.py").read_text(encoding="utf-8") == PROPERTIES
    with pytest.raises(SystemExit, match="echo is done"):
        harden.main("echo", False)
    harden.main("echo", True)  # the right solutions may still be tried


def test_without_bugs_there_are_three_rounds(folder):
    (folder / "wrong" / "a" / "one_more.py").unlink()
    for _ in range(3):
        harden.main("echo", False)
    with pytest.raises(SystemExit, match="had its 3 rounds"):
        harden.main("echo", False)


def test_properties_must_hold_on_plain_random_inputs_too(folder):
    (folder / "properties.py").write_text(PROPERTIES.replace("return None\ndef changes", "return 'too high' if data > 15 else None\ndef changes"),
                                          encoding="utf-8")
    with pytest.raises(SystemExit, match="reject right: too high"):
        harden.main("echo", True)
    (folder / "properties.py").write_text(PROPERTIES, encoding="utf-8")
    (folder / "valid.py").write_text("def problem(data): return 'above 29' if data > 29 else None", encoding="utf-8")
    with pytest.raises(SystemExit, match="changed input .one more. is not allowed: above 29"):
        harden.main("echo", True)
