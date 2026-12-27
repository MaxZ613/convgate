"""The second set of 48 authors of docs/hardening-test-plan.md: scored on the edge inputs only, then averaged with the first set.

python -m convgate.again edge                                 the properties with the tuning solutions on the edge inputs, seeds 1 to 40
python -m convgate.again freeze                               records the new graders and the scripts, once
python -m convgate.again run a|b|c_own|kept|c [--jobs N]      writes results/again/<set>.jsonl; carries on where it stopped
python -m convgate.again table                                the second set alone, and each task's rate averaged over its two authors

The graders are in tasks/<task>/again/<with or without>/. <arm>_edge has the properties after the review; <arm>_before has them as the author
wrote them, where the review changed them.
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from statistics import fmean

from convgate import score, two
from convgate.before_review import changed_graders, score_all, set_a, streams_and_judge, with_before
from convgate.measure import HARDENING_SEEDS, SIZES
from convgate.tables import by_task, cell, contrast, interval, load, on_their_own
from convgate.task import TASKS
from convgate.two import ARMS, OLD, joined

OUT = score.RESULTS / "again"
FROZEN = score.ROOT / "docs" / "hardening-3" / "frozen.json"
CODE = ("again.py", "before_review.py", "two.py", "tables.py")
SETS = ("a", "b", "c_own", "kept", "c")
TITLES = {"c_own": "Each of the model's mistakes on its own", "b": "Made-up bugs, set B", "a": "Made-up bugs, set A, which half of the authors saw"}


def graders(task, tasks=TASKS):
    """{grader: its properties} of one task."""
    folder = tasks / task / "again"
    found = {f"{arm}_edge": folder / arm / "properties.py" for arm in ARMS}
    return found | {f"{arm}_before": path for arm in ARMS if (path := folder / arm / "properties_as_written.py").exists()}


def edge_check(folder, properties_path):
    """Right solutions that the properties reject on the edge inputs: [(solution, reason, input)]."""
    streams, judge = streams_and_judge(folder, properties_path, HARDENING_SEEDS)
    found = []
    for path in sorted(folder.glob("correct/tuning/*.py")):
        hits = score.first_hits(path, streams, judge)
        found += [(path.stem, hit[1], stream[hit[0]]) for stream, hit in zip(streams, hits) if hit][:1]
    return found


def fingerprints():
    paths = [*(score.ROOT / "convgate" / name for name in CODE), *sorted(TASKS.glob("*/again/*/*.py"))]
    return {path.relative_to(score.ROOT).as_posix(): hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
            for path in paths}


def require_frozen():
    two.require_frozen()
    if not FROZEN.exists():
        raise SystemExit("the second set's graders are not frozen yet")
    if json.loads(FROZEN.read_text(encoding="utf-8")) != fingerprints():
        raise SystemExit("a grader of the second set or a script changed since it was frozen")


def run(name, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.jsonl"
    keys = [(row["task"], row["solution"]) for row in set_a()] if name == "a" else list(two.wanted(name))
    found = {(row["task"], row["solution"]): row for row in (load(name, OUT) if out.exists() else [])}
    score_all(name, out, found, {key: graders(key[0]) for key in keys if key not in found}, jobs)


def average(one, other):
    """{task: mean of the two rates}. Both sets have the same tasks."""
    if one.keys() != other.keys():
        raise ValueError("the two sets have different tasks")
    return {task: fmean((one[task], other[task])) for task in one}


def detected(both, second):
    """The rule fixed in advance, for two {task: with minus without}: the interval of the average excludes 0, and the second set alone
    points the same way."""
    low, high = interval(list(both.values()))
    return low > 0 and fmean(second.values()) > 0 or high < 0 and fmean(second.values()) < 0


def rates(rows, when):
    """{(arm, size): {task: rate}}"""
    return {(arm, size): by_task(rows, f"{arm}_{when}", size) for arm in ARMS for size in SIZES}


def minus(found, size):
    return {task: rate - found["without", size][task] for task, rate in found["with", size].items()}


def section(name, first, second):
    """The tables of one set of bugs; `first` and `second` are the rows of the two sets of authors, with <arm>_edge and <arm>_before."""
    lines = [f"## {TITLES[name]}"]
    for when, title in (("edge", "after the review"), ("before", "as the authors wrote them (descriptive)")):
        one, other = rates(first, when), rates(second, when)
        sets = {"both sets": {key: average(one[key], other[key]) for key in one}, "first set": one, "second set": other}
        lines += [f"\n### Properties {title}\n", "| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |",
                  "|---" * (len(SIZES) + 1) + "|"]
        lines += [f"| {arm} bugs, {label} | " + " | ".join(cell(found[arm, size]) for size in SIZES) + " |"
                  for label, found in sets.items() for arm in ARMS]
        lines.append("")
        for label, found in sets.items():
            for size in SIZES:
                main = (name, when, label, size) == ("c_own", "edge", "both sets", 20)
                verdict = f"; {'detected' if detected(minus(found, size), minus(other, size)) else 'not detected'}" if main else ""
                lines.append(f"- {'**main result** ' if main else ''}with minus without, {label}, {size} inputs: "
                             + contrast(found["with", size], found["without", size]) + verdict)
    return "\n".join(lines) + "\n"


def fill_before(rows):
    """`rows` with <arm>_before the same as <arm>_edge where the review changed nothing."""
    return [row if row["naive_rejects"] else
            row | {"first": {f"{arm}_before": row["first"][f"{arm}_edge"] for arm in ARMS} | row["first"]} for row in rows]


def table():
    changed, parts = changed_graders(), []
    for name in ("c_own", "b", "a"):
        old = load("a_hardening_seeds") if name == "a" else load(name, OLD[name])
        first = joined(old, load("before_review_a" if name == "a" else name, two.OUT))
        first = with_before(first, load(f"before_review_{name}", two.OUT), changed)
        second = fill_before(joined(old, load(name, OUT)))
        if name == "c_own":
            first, second = on_their_own(first), on_their_own(second)
        parts.append(section(name, first, second))
    right = load("kept", OUT) + load("c", OUT)
    rejected = [f"{row['task']}/{row['solution']} by {grader}" for row in right for grader, hits in row["first"].items()
                if any(hit is not None for hit in hits)]
    parts.append(f"Right solutions that a grader of the second set rejects, of {len(right)}: {', '.join(rejected) or 'none'}")
    cut = [sum((folder / arm / "properties_as_written.py").exists() for folder in TASKS.glob("*/again")) for arm in ARMS]
    parts.append(f"The review changed {cut[0]} graders of the second set written with bugs and {cut[1]} written without")
    return "\n".join(parts)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.again")
    parser.add_argument("action", choices=["edge", "freeze", "run", "table"])
    parser.add_argument("set", nargs="?", choices=SETS)
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.action == "edge":
        chosen = [(TASKS / task, path) for task in sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
                  for path in graders(task).values()]
        with ProcessPoolExecutor(args.jobs) as pool:
            for (folder, properties), found in zip(chosen, pool.map(edge_check, *zip(*chosen))):
                for solution, reason, case in found:
                    print(f"{folder.name}, {properties.parent.name}, {properties.name}: rejects {solution}: {reason}\n"
                          f"  {case.change}: {json.dumps(case.data)[:3000]}")
        print(f"{len(chosen)} graders tried")
    elif args.action == "freeze":
        if FROZEN.exists():
            raise SystemExit("already frozen")
        FROZEN.write_text(json.dumps(fingerprints(), indent=1) + "\n", encoding="utf-8", newline="\n")
    elif args.action == "table":
        print(table())
    elif not args.set:
        parser.error("run needs a set")
    else:
        require_frozen()
        run(args.set, args.jobs)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.again", *sys.argv[1:]], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
