"""Part 2 of docs/hardening-test-plan.md: brings the authors' files home, and the reviewers' cuts.

python tools/collect_authors.py home [again]      harden/two/<number>/ to tasks/<task>/two/<arm>/, and folders for eight blind reviewers
python tools/collect_authors.py cuts [again]      the reviewers' cut files over the originals; prints every line that is new

With `again`, for the second set of 48 authors: harden/three/, tasks/<task>/again/<arm>/ and docs/hardening-3/. There the author's version of a
file that the review cut stays beside it as properties_as_written.py.
"""
import difflib
import json
import random
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AGAIN = sys.argv[2:] == ["again"]
HOME = "again" if AGAIN else "two"
AUTHORS = ROOT / "harden" / ("three" if AGAIN else "two")
REVIEWS = AUTHORS.with_name(f"{AUTHORS.name}-review")
BRIEFS = ROOT / "docs" / "hardening-2"
DOCS = ROOT / "docs" / "hardening-3" if AGAIN else BRIEFS
FILES = ("properties.py", "targeted_inputs.py")
REVIEWERS, SEED = 8, 20261228 if AGAIN else 20261226


def groups(tasks):
    """The tasks of each reviewer. Both graders of a task go to the same one."""
    tasks = sorted(tasks)
    random.Random(SEED).shuffle(tasks)
    return [sorted(tasks[n::REVIEWERS]) for n in range(REVIEWERS)]


def home(key):
    rounds = []
    for number, author in key.items():
        source, target = AUTHORS / number, ROOT / "tasks" / author["task"] / HOME / author["arm"]
        target.mkdir(parents=True)
        for name in FILES:
            shutil.copy(source / "tasks" / author["task"] / name, target / name)
        shutil.copy(source / "REPORT.md", target / "REPORT.md")
        rounds += [json.dumps(author | json.loads(line)) + "\n" for line in (source / "rounds.jsonl").read_text("utf-8").splitlines()]
    (DOCS / "rounds.jsonl").write_text("".join(rounds), encoding="utf-8", newline="\n")
    brief = (BRIEFS / "review-brief.md").read_text("utf-8").replace("<repo>", ROOT.as_posix())
    for n, tasks in enumerate(groups({author["task"] for author in key.values()}), 1):
        (REVIEWS / str(n)).mkdir(parents=True)
        (REVIEWS / str(n) / "BRIEF.md").write_text(brief, encoding="utf-8", newline="\n")
        for number, author in key.items():
            if author["task"] in tasks:
                folder = REVIEWS / str(n) / author["task"] / number
                folder.mkdir(parents=True)
                shutil.copy(ROOT / "tasks" / author["task"] / "spec.md", folder.parent / "spec.md")
                for name in FILES:
                    shutil.copy(AUTHORS / number / "tasks" / author["task"] / name, folder / name)


def added(old, new):
    """The lines of `new` that aren't in `old`. A cut should have next to none."""
    return [line[1:] for line in difflib.unified_diff(old.splitlines(), new.splitlines(), lineterm="", n=0)
            if line.startswith("+") and not line.startswith("+++")]


def cuts(key):
    for path in sorted(REVIEWS.glob("*/*/*/properties_cut.py")):
        author = key[path.parent.name]
        target = ROOT / "tasks" / author["task"] / HOME / author["arm"] / "properties.py"
        old, new = target.read_text("utf-8"), path.read_text("utf-8")
        compile(new, path.name, "exec")
        print(f"{author['task']} {path.parent.name}: {len(old.splitlines()) - len(new.splitlines())} lines shorter")
        for line in added(old, new):
            print("   new line:", line)
        if AGAIN:
            target.with_name("properties_as_written.py").write_text(old, encoding="utf-8", newline="\n")
        target.write_text(new, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    {"home": home, "cuts": cuts}[sys.argv[1]](json.loads((DOCS / "authors.json").read_text("utf-8")))
