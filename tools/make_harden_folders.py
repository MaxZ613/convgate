"""python tools/make_harden_folders.py: the closed folders in which the graders are hardened, one per hardener.

Each gets its brief, the code it needs, and per task only what docs/rules.md section 2 allows. Stops if a folder is already
there.
"""
import shutil
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "harden"
CODE = ("runner.py", "container.py", "child.py", "task.py", "measure.py", "harden.py")
FILES = ("spec.md", "examples.json", "valid.py", "check.py")
GROUPS = 4


def main(out=OUT):
    tasks = sorted(path.parent for path in ROOT.glob("tasks/*/spec.md"))
    for number in range(GROUPS):
        folder = out / str(number + 1)
        folder.mkdir(parents=True)
        shutil.copy(ROOT / "docs" / "briefs" / "s4-harden.md", folder / "BRIEF.md")
        (folder / "convgate").mkdir()
        for name in CODE:
            shutil.copy(ROOT / "convgate" / name, folder / "convgate" / name)
        for task in tasks[number::GROUPS]:
            for name in FILES:
                target = folder / "tasks" / task.name / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy(task / name, target)
            for part in ("correct/tuning", "wrong/a"):
                shutil.copytree(task / part, folder / "tasks" / task.name / part, ignore=shutil.ignore_patterns("__pycache__"))
        print(folder.relative_to(out.parent), *(task.name for task in tasks[number::GROUPS]))


if __name__ == "__main__":
    main()
