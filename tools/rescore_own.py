"""python tools/rescore_own.py <task>: scores one task of c_own again, after a label changed, and puts it into the sealed file.

Prints no score: only whether the solutions that were there before got the same result again.
"""
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from convgate import score

SEALED = score.RESULTS / "sealed" / "c_own.jsonl"


def merge(old, new, task):
    """The old rows with this task's replaced, in the old order, and how many of its solutions came out differently."""
    before = {row["solution"]: row for row in old if row["task"] == task}
    changed = sum(row["solution"] in before and before[row["solution"]] != row for row in new)
    return sorted([row for row in old if row["task"] != task] + new, key=lambda row: (row["task"], row["solution"])), changed


def main(task):
    score.require_all_frozen()
    folder, part = score.TASKS / task, score.KEPT["c_own"]
    with ProcessPoolExecutor(4) as pool:
        naive = pool.submit(score._naive, folder, part)
        parts = [found.result() for found in [pool.submit(score.score, folder, part, source) for source in score.STREAMS]]
    new = []
    for solution, rejected in naive.result().items():
        hits = {grader: found for scored in parts for grader, found in scored[solution].items()}
        new.append({"task": task, "solution": solution, "naive_rejects": rejected,
                    "first": {grader: [hit and hit[0] for hit in found] for grader, found in hits.items()},
                    "trouble": {grader: kinds for grader, found in hits.items() if (kinds := score.trouble(found))}})
    old = [json.loads(line) for line in SEALED.read_text(encoding="utf-8").splitlines()]
    rows, changed = merge(old, new, task)
    SEALED.write_text("\n".join(map(json.dumps, rows)) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(old)} rows before, {len(rows)} now; {changed} of the earlier ones changed")


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, *sys.argv], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main(sys.argv[1])
