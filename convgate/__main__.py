"""python -m convgate <task> [folder ...]: every solution's truth verdict and what each grader says.

With folders, such as `correct` or `wrong/a`, only the solutions in them.
"""
import json
import sys
from dataclasses import asdict

from convgate import runner
from convgate.graders import grade
from convgate.task import TASKS, Task
from convgate.truth import Truth

KEPT_FAILURES = 5


def _describe(failures, not_run, total):
    if not failures:
        return "right"
    timeouts = sum(failure.reason.startswith(runner.TIMED_OUT) for failure in failures)
    notes = [f"{timeouts} timed out"] * bool(timeouts) + [f"{not_run} not run"] * bool(not_run)
    return f"wrong on {len(failures)} of {total}" + (f" ({', '.join(notes)})" if notes else "")


def main(folder, out_folder, only=()):
    task = Task(folder)
    truth = Truth(task)
    rows = [("solution", "truth", "naive", "more examples")]
    kept = {}
    for name, path in task.solutions().items():
        if only and not name.startswith(tuple(f"{part.rstrip('/')}/" for part in only)):
            continue
        failures, not_run = truth.failures(path)
        verdicts = grade(task, path)
        rows.append((
            name,
            _describe(failures, not_run, len(truth.inputs)),
            *("rejects" if verdicts[grader] else "passes" for grader in rows[0][2:]),
        ))
        if failures:
            kept[name] = [asdict(failure) for failure in failures[:KEPT_FAILURES]]

    widths = [max(len(row[column]) for row in rows) for column in range(len(rows[0]))]
    for row in rows:
        print("  ".join(cell.ljust(width) for cell, width in zip(row, widths)).rstrip())

    out_folder.mkdir(parents=True, exist_ok=True)
    out = out_folder / f"{task.folder.name}_truth_failures.json"
    out.write_text(json.dumps(kept, indent=1, ensure_ascii=False), encoding="utf-8", errors="backslashreplace")
    print(f"\nFirst {KEPT_FAILURES} truth failures of each wrong solution: {out}")


if __name__ == "__main__":
    names = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
    if len(sys.argv) < 2 or sys.argv[1] not in names:
        sys.exit(f"usage: python -m convgate <task> [folder ...], where <task> is one of: {', '.join(names)}")
    main(TASKS / sys.argv[1], TASKS.parent / "data", sys.argv[2:])
