"""python tools/make_author_folders.py [again]: one closed folder per author of part 2 of docs/hardening-test-plan.md, 48 in all.

Every task gets two authors, one who sees set A and one who doesn't. The folders are numbered in a random order, so a number tells
nothing. docs/hardening-2/authors.json says which is which; it isn't shown to authors or to the reviewer. With `again`, the folders of the
second set of 48 authors: the same brief and files, in another order, with docs/hardening-3/authors.json.
"""
import json
import random
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "harden" / "two"
KEY = ROOT / "docs" / "hardening-2" / "authors.json"
CODE = ("runner.py", "container.py", "child.py", "task.py", "measure.py", "harden.py")
FILES = ("spec.md", "examples.json", "valid.py", "check.py", "random_inputs.py")
ARMS = ("with", "without")
SEED = 20261225
AGAIN = (ROOT / "harden" / "three", ROOT / "docs" / "hardening-3" / "authors.json", 20261227)


def brief(text, arm):
    """The brief for one kind of author: [[BUGS|...]] is only for those who see set A, [[NOBUGS|...]] only for the others."""
    keep, drop = ("BUGS", "NOBUGS") if arm == "with" else ("NOBUGS", "BUGS")
    text = re.sub(rf"\[\[{drop}\|.*?\]\]", "", text, flags=re.S)
    return re.sub(rf"\[\[{keep}\|(.*?)\]\]", r"\1", text, flags=re.S).replace("<repo>", ROOT.as_posix())


def main(out=OUT, key=KEY, seed=SEED):
    pairs = [(path.parent, arm) for path in sorted(ROOT.glob("tasks/*/spec.md")) for arm in ARMS]
    random.Random(seed).shuffle(pairs)
    text = (ROOT / "docs" / "hardening-2" / "brief.md").read_text(encoding="utf-8")
    authors = {}
    for number, (task, arm) in enumerate(pairs, 1):
        folder = out / f"{number:02}"
        (folder / "convgate").mkdir(parents=True)
        (folder / "BRIEF.md").write_text(brief(text, arm), encoding="utf-8", newline="\n")
        for name in CODE:
            shutil.copy(ROOT / "convgate" / name, folder / "convgate" / name)
        inside = folder / "tasks" / task.name
        inside.mkdir(parents=True)
        for name in FILES:
            shutil.copy(task / name, inside / name)
        for part in ("correct/tuning", *(["wrong/a"] if arm == "with" else [])):
            shutil.copytree(task / part, inside / part, ignore=shutil.ignore_patterns("__pycache__"))
        authors[folder.name] = {"task": task.name, "arm": arm}
    key.parent.mkdir(parents=True, exist_ok=True)
    key.write_text(json.dumps(authors, indent=1) + "\n", encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main(*(AGAIN if sys.argv[1:] == ["again"] else ()))
