"""The split of kinds of mistake into sets A and B."""
import json

import pytest

from convgate.task import TASKS, load_module

tool = load_module(TASKS.parent / "tools" / "split_kinds.py")
NAMES = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))


@pytest.mark.parametrize("name", NAMES)
def test_every_task_lists_its_kinds_once(name):
    names = tool.kinds(tool.KINDS / f"{name}.md")
    assert 5 <= len(names) == len(set(names)) and all(names)


def test_the_committed_split_is_the_one_the_script_makes():
    committed = json.loads((tool.KINDS / "split.json").read_text(encoding="utf-8"))
    assert sorted(committed) == NAMES
    for name, sets in committed.items():
        names = tool.kinds(tool.KINDS / f"{name}.md")
        assert sets == tool.split(name, names)
        assert sorted(sets["A"] + sets["B"]) == sorted(names)
        assert abs(len(sets["A"]) - len(sets["B"])) <= 1


def test_chance_decides_who_gets_the_odd_one():
    names = [str(number) for number in range(5)]
    assert {len(tool.split(f"task {number}", names)["A"]) for number in range(30)} == {2, 3}
