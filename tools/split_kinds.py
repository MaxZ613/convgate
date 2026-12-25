"""python tools/split_kinds.py: gives each kind of mistake in docs/kinds/ to set A or set B, at random.

Whole kinds, half of each task's to each set; with an odd number, chance decides which set gets one more. Each task has its
own seed, so a change in one list leaves the other tasks' split alone. Writes docs/kinds/split.json.
"""
import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KINDS = ROOT / "docs" / "kinds"
SEED = 20261224


def kinds(path):
    """The names in the first column of the table, in its order."""
    rows = [line for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("|")]
    return [row.split("|")[1].strip() for row in rows[2:]]


def split(task, names):
    rng = random.Random(f"{SEED} {task}")
    shuffled = rng.sample(names, len(names))
    size = len(names) // 2 + (len(names) % 2 and rng.randrange(2))
    in_a = set(shuffled[:size])
    return {"A": [name for name in names if name in in_a], "B": [name for name in names if name not in in_a]}


def main():
    table = {path.stem: split(path.stem, kinds(path)) for path in sorted(KINDS.glob("*.md"))}
    text = json.dumps(table, indent=1, ensure_ascii=False) + "\n"
    (KINDS / "split.json").write_text(text, encoding="utf-8", newline="\n")
    print(f"{len(table)} tasks, {sum(len(s['A']) for s in table.values())} kinds in A, "
          f"{sum(len(s['B']) for s in table.values())} in B")


if __name__ == "__main__":
    main()
