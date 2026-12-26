"""Part 2 of docs/hardening-test-plan.md: properties written with and without seeing made-up bugs.

python -m convgate.two edge                   the properties with the tuning solutions on the edge inputs, seeds 1 to 40
python -m convgate.two freeze                 records the new graders and this script, once
python -m convgate.two run b|c_own|kept|c     writes results/two/<set>.jsonl; carries on where it stopped
python -m convgate.two table                  the comparison

The graders are in tasks/<task>/two/<with or without>/. Graders are named <arm>_edge (its properties on the edge inputs, the main
comparison), <arm>_own (its properties on its own inputs) and <arm>_reference (its own inputs judged by the right answer).
"""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from statistics import fmean

from convgate import score
from convgate.measure import HARDENING_SEEDS, SCORING_SEEDS, SIZES, by_properties, by_reference, targeted_stream
from convgate.tables import by_task, cell, contrast, load, load_labels, on_their_own
from convgate.task import TASKS, load_module

ARMS = ("with", "without")
KINDS = ("edge", "own", "reference")
OUT = score.RESULTS / "two"
FROZEN = score.ROOT / "docs" / "hardening-2" / "frozen.json"
OLD = {"b": score.RESULTS, "kept": score.RESULTS, "c_own": score.RESULTS / "sealed", "c": score.RESULTS / "sealed"}


def allowed_changes(changes, problem):
    """`changes` without the changed inputs that the spec doesn't allow."""
    return lambda data, rng: [(name, changed) for name, changed in changes(data, rng) if not problem(changed)]


def without_crashes(generate):
    """The generator, drawing again where an author's code crashes, as for an input that isn't allowed. At most 100 times in a row."""
    def draw(rng):
        for _ in range(99):
            try:
                return generate(rng)
            except Exception:
                pass
        return generate(rng)

    return draw


def setup(folder, arm, kind, seeds):
    """(streams, judge) of one new grader."""
    own = folder / "two" / arm
    source = folder / "edge_inputs.py" if kind == "edge" else own / "targeted_inputs.py"
    problem, properties = load_module(folder / "valid.py").problem, load_module(own / "properties.py")
    generate = score.allowed_only(without_crashes(load_module(source).generate), problem)
    streams = [targeted_stream(generate, allowed_changes(properties.changes, problem), seed) for seed in seeds]
    return streams, by_reference(load_module(folder / "check.py").check) if kind == "reference" else by_properties(properties)


def places(folder, path, arm, kind, seeds=SCORING_SEEDS):
    """Where the grader first rejects the solution, per seed, with why."""
    return score.first_hits(path, *setup(folder, arm, kind, seeds))


def edge_check(folder, arm):
    """Right solutions that the properties reject on the edge inputs: [(solution, reason, input)]."""
    streams, judge = setup(folder, arm, "edge", HARDENING_SEEDS)
    found = []
    for path in sorted(folder.glob("correct/tuning/*.py")):
        hits = score.first_hits(path, streams, judge)
        found += [(path.stem, hit[1], stream[hit[0]]) for stream, hit in zip(streams, hits) if hit][:1]
    return found


def fingerprints():
    paths = [score.ROOT / "convgate" / "two.py", *sorted(TASKS.glob("*/two/*/*.py"))]
    return {path.relative_to(score.ROOT).as_posix(): hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()
            for path in paths}


def require_frozen():
    score.require_all_frozen()
    if not FROZEN.exists():
        raise SystemExit("the new graders are not frozen yet")
    if json.loads(FROZEN.read_text(encoding="utf-8")) != fingerprints():
        raise SystemExit("a new grader or its script changed since it was frozen")


def _row(name, row):
    folder = TASKS / row["task"]
    path = folder / score.KEPT[name] / f"{row['solution']}.py"
    found = {f"{arm}_{kind}": places(folder, path, arm, kind) for arm in ARMS for kind in KINDS}
    return {"task": row["task"], "solution": row["solution"], "naive_rejects": False,
            "first": {grader: [hit and hit[0] for hit in hits] for grader, hits in found.items()},
            "trouble": {grader: kinds for grader, hits in found.items() if (kinds := score.trouble(hits))}}


def wanted(name):
    """The rows of the first study to score. Of set c only the right solutions, to see whether a new grader rejects one."""
    rows = [row for row in load(name, OLD[name]) if not row["naive_rejects"]]
    if name == "c":
        labels = load_labels()
        rows = [row for row in rows if not labels.get(row["task"], {}).get(row["solution"])]
    return {(row["task"], row["solution"]): row for row in rows}


def run(name, jobs):
    OUT.mkdir(parents=True, exist_ok=True)
    out, rows = OUT / f"{name}.jsonl", wanted(name)
    found = {(row["task"], row["solution"]): row for row in (load(name, OUT) if out.exists() else [])}
    todo = [key for key in rows if key not in found]
    with ProcessPoolExecutor(jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as file:
        waiting = {pool.submit(_row, name, rows[key]): key for key in todo}
        for n, done in enumerate(as_completed(waiting), 1):
            found[waiting[done]] = done.result()
            file.write(json.dumps(done.result()) + "\n")
            file.flush()
            if n % 10 == 0 or n == len(todo):
                print(f"{n} of {len(todo)} solutions done", flush=True)
    out.write_text("".join(json.dumps(found[key]) + "\n" for key in sorted(found)), encoding="utf-8", newline="\n")


def joined(old, new):
    """The old rows with the new graders' places beside the old ones. Solutions that the examples reject need none."""
    first = {(row["task"], row["solution"]): row["first"] for row in new}
    missing = [row for row in old if not row["naive_rejects"] and (row["task"], row["solution"]) not in first]
    if missing:
        raise SystemExit(f"{len(missing)} solutions aren't scored yet")
    return [row | {"first": row["first"] | first.get((row["task"], row["solution"]), {})} for row in old]


def report(own, b, right):
    """`own` and `b` are joined rows, `right` the new rows of right solutions."""
    lines = []
    for title, rows in (("Each of the model's mistakes on its own", own), ("Made-up bugs, set B", b)):
        lines += [f"## {title}\n", "| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|"]
        for grader in (*(f"{arm}_{kind}" for kind in KINDS for arm in ARMS), "hardened", "targeted", "edge"):
            lines.append(f"| {grader} | " + " | ".join(cell(by_task(rows, grader, size)) for size in SIZES) + " |")
        lines.append("")
        for kind in KINDS:
            for size in SIZES:
                main = "**main result** " if (rows is own, kind, size) == (True, "edge", 20) else ""
                lines.append(f"- {main}with minus without, {kind}, {size} inputs: "
                             + contrast(by_task(rows, f"with_{kind}", size), by_task(rows, f"without_{kind}", size)))
        lines.append("")
    rejected = [f"{row['task']}/{row['solution']} by {grader}" for row in right for grader, hits in row["first"].items()
                if any(hit is not None for hit in hits)]
    lines.append(f"Right solutions that a new grader rejects, of {len(right)}: {', '.join(rejected) or 'none'}")
    return "\n".join(lines)


def about_inputs(seeds=SCORING_SEEDS[:10]):
    """Per arm: new inputs among the first 20, and the length of an own input, both as means over tasks."""
    lines = []
    for arm in ARMS:
        new, length = {"edge": [], "own": []}, []
        for folder in sorted(path.parent for path in TASKS.glob("*/spec.md")):
            for kind in new:
                streams = setup(folder, arm, kind, seeds)[0]
                new[kind].append(fmean(sum(case.parent is None for case in stream[:20]) for stream in streams))
            length.append(fmean(len(json.dumps(case.data)) for stream in streams for case in stream if case.parent is None))
        lines.append(f"{arm}: of the first 20 inputs, {fmean(new['edge']):.1f} new on edge inputs and {fmean(new['own']):.1f} on its own; "
                     f"an own input has {fmean(length):.0f} characters")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.two")
    parser.add_argument("action", choices=["edge", "freeze", "run", "table"])
    parser.add_argument("set", nargs="?", choices=[*OLD])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.action == "edge":
        pairs = [(folder.parents[1], folder.name) for folder in sorted(TASKS.glob("*/two/*")) if folder.is_dir()]
        with ProcessPoolExecutor(args.jobs) as pool:
            for (folder, arm), found in zip(pairs, pool.map(edge_check, *zip(*pairs))):
                for solution, reason, case in found:
                    print(f"{folder.name}, {arm}: rejects {solution}: {reason}\n  {case.change}: {json.dumps(case.data)[:3000]}")
        print(f"{len(pairs)} graders tried")
    elif args.action == "freeze":
        if FROZEN.exists():
            raise SystemExit("already frozen")
        FROZEN.write_text(json.dumps(fingerprints(), indent=1) + "\n", encoding="utf-8", newline="\n")
    elif args.action == "table":
        print(report(on_their_own(joined(load("c_own", OLD["c_own"]), load("c_own", OUT))), joined(load("b", OLD["b"]), load("b", OUT)),
                     load("kept", OUT) + load("c", OUT)) + "\n\n" + about_inputs())
    else:
        if not args.set:
            parser.error("run needs a set")
        require_frozen()
        run(args.set, args.jobs)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.two", *sys.argv[1:]], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
