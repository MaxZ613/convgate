"""python -m convgate.tables <set>: escape rates per grader and number of inputs, from results/<set>.jsonl.

As docs/rules.md section 5 says: the share of the seeds on which a bug passes, averaged over a bug's copies, a task's bugs,
and then tasks, each task counting equally. Intervals resample whole tasks.
"""
import json
import random
import sys
from collections import defaultdict
from statistics import fmean

from convgate.measure import SIZES
from convgate.score import RESULTS

GRADERS = ("random", "edge", "targeted", "hardened")
DRAWS, DRAW_SEED = 10_000, 20261224
FEWEST_TASKS = 6  # with fewer, no interval


def escape(row, grader, size):
    """The share of the seeds on which this solution passes. Every grader starts with the naive examples."""
    if row["naive_rejects"]:
        return 0.0
    if grader == "naive":
        return 1.0
    places = row["first"][grader]
    return sum(place is None or place >= size for place in places) / len(places)


def by_task(rows, grader, size, bugs=None):
    """{task: mean over its bugs}. `bugs` gives the bug of a (task, solution), if several solutions can have the same one."""
    copies = defaultdict(lambda: defaultdict(list))
    for row in rows:
        bug = bugs[row["task"], row["solution"]] if bugs else row["solution"]
        copies[row["task"]][bug].append(escape(row, grader, size))
    return {task: fmean(fmean(shares) for shares in found.values()) for task, found in copies.items()}


def interval(values):
    """95 % interval of the mean of one value per task, from resampling tasks. None if there are too few."""
    if len(values) < FEWEST_TASKS:
        return None
    rng = random.Random(DRAW_SEED)
    means = sorted(fmean(rng.choices(values, k=len(values))) for _ in range(DRAWS))
    return means[round(0.025 * DRAWS)], means[round(0.975 * DRAWS) - 1]


def bound_for_zero(tasks):
    """If none of so many tasks has an escape: the largest share of tasks with one that still gives this 5 % of the time."""
    return 1 - 0.05 ** (1 / tasks)


def cell(rates):
    values = list(rates.values())
    if not any(values):
        return f"0 (up to {bound_for_zero(len(values)):.0%} of tasks)"
    spread = interval(values)
    return f"{fmean(values):.1%}" + (f" ({spread[0]:.1%} to {spread[1]:.1%})" if spread else "")


def table(rows, bugs=None):
    lines = ["| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|",
             f"| naive | {cell(by_task(rows, 'naive', 0, bugs))}" + " | " * len(SIZES)]
    for grader in GRADERS:
        lines.append(f"| {grader} | " + " | ".join(cell(by_task(rows, grader, size, bugs)) for size in SIZES) + " |")
    return "\n".join(lines)


def difference(rows, first, second, size, bugs=None):
    """(mean, interval) of first minus second, task by task."""
    one, other = by_task(rows, first, size, bugs), by_task(rows, second, size, bugs)
    values = [one[task] - other[task] for task in one]
    return fmean(values), interval(values)


def load(name):
    return [json.loads(line) for line in (RESULTS / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python -m convgate.tables <set>")
    found = load(sys.argv[1])
    print(f"{len(found)} solutions in {len({row['task'] for row in found})} tasks: how often one passes, mean over tasks\n")
    print(table(found))
