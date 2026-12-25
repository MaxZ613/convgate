"""The made-up bugs of sets A and B: one per kind the split gives them, or a stated reason why there is none."""
import ast
import json

import pytest

from convgate.task import TASKS

ROOT = TASKS.parent
SPLIT = json.loads((ROOT / "docs" / "kinds" / "split.json").read_text(encoding="utf-8"))
THROWN_OUT = ROOT / "docs" / "kinds" / "thrown_out.json"  # {"<task>/<set>/<kind>": why}
CASES = [(task, letter) for task in SPLIT for letter in "AB" if (TASKS / task / "wrong" / letter.lower()).is_dir()]


def file_name(kind):
    return "".join(c if c.isalnum() else "_" for c in kind.lower() if c not in "`'’")


@pytest.mark.parametrize("task, letter", CASES)
def test_every_kind_has_its_bug(task, letter):
    out = json.loads(THROWN_OUT.read_text(encoding="utf-8")) if THROWN_OUT.exists() else {}
    wanted = {file_name(kind) for kind in SPLIT[task][letter] if f"{task}/{letter}/{kind}" not in out}
    folder = TASKS / task / "wrong" / letter.lower()
    assert {path.stem for path in folder.glob("*.py")} == wanted


@pytest.mark.parametrize("task, letter", CASES)
def test_only_the_first_line_says_it_is_wrong(task, letter):
    right = "".join(path.read_text(encoding="utf-8") for path in (TASKS / task / "correct" / "tuning").glob("*.py"))
    for path in (TASKS / task / "wrong" / letter.lower()).glob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert ast.get_docstring(ast.parse(source)).startswith("Wrong: "), path.stem
        for line in source.split('"""', 2)[2].splitlines():
            told = any(word in line.lower() for word in ("wrong", "mistake", "bug", "incorrect"))
            assert not told or line in right, path.stem  # a right solution may speak of wrong input
