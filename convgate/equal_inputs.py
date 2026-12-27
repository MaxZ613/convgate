"""Part 1 of docs/hardening-test-plan.md: the targeted inputs without their changed copies, so that 20 inputs are 20 new ones, as for edge.

python -m convgate.equal_inputs check             the old edge and targeted places must come out again (all of b, a tenth of c_own)
python -m convgate.equal_inputs run b|c_own       writes results/equal_inputs/<set>.jsonl; carries on where it stopped
python -m convgate.equal_inputs table             the comparison
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

from convgate import score
from convgate.measure import SCORING_SEEDS, SIZES, by_reference, plain_stream, targeted_stream
from convgate.tables import by_task, cell, contrast, load, on_their_own
from convgate.task import load_module

OUT = score.RESULTS / "equal_inputs"
OLD = {"b": score.RESULTS, "c_own": score.RESULTS / "sealed"}
NEW = "targeted_new"
SAMPLE = {"b": 1, "c_own": 10}  # `check` takes every so many-th solution


def places(folder, path, grader, seeds=SCORING_SEEDS):
    """Where the grader first rejects this solution, per seed, and any trouble. Judged by the reference."""
    source = "edge" if grader == "edge" else "targeted"
    generate = score.allowed_only(load_module(folder / f"{source}_inputs.py").generate, load_module(folder / "valid.py").problem)
    if grader == "targeted":  # with the changed copies, as in the first study
        changes = load_module(folder / "properties.py").changes
        streams = [targeted_stream(generate, changes, seed) for seed in seeds]
    else:
        streams = [plain_stream(generate, seed) for seed in seeds]
    found = score.first_hits(path, streams, by_reference(load_module(folder / "check.py").check))
    return [hit and hit[0] for hit in found], score.trouble(found)


def _row(name, row, grader):
    folder = score.TASKS / row["task"]
    return places(folder, folder / score.KEPT[name] / f"{row['solution']}.py", grader)


def check(jobs):
    """Every place must be the same as in the saved scores, for the graders that were scored before."""
    different = 0
    with ProcessPoolExecutor(jobs) as pool:
        for name, folder in OLD.items():
            rows = [row for row in load(name, folder) if not row["naive_rejects"]][::SAMPLE[name]]
            todo = {pool.submit(_row, name, row, grader): (row, grader) for row in rows for grader in ("edge", "targeted")}
            for done in as_completed(todo):
                row, grader = todo[done]
                if done.result()[0] != row["first"][grader]:
                    different += 1
                    print(f"different: {name}, {row['task']}, {row['solution']}, {grader}", flush=True)
            print(f"{name}: {len(rows)} solutions with two graders each run again", flush=True)
    print(f"{different} came out differently")
    return different


def run(name, jobs):
    """Solutions that the examples reject aren't run: they count as caught whatever the inputs."""
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / f"{name}.jsonl"
    rows = {(row["task"], row["solution"]): row for row in load(name, OLD[name])}
    found = {(row["task"], row["solution"]): row for row in (load(name, OUT) if out.exists() else [])}
    todo = [key for key in rows if key not in found and not rows[key]["naive_rejects"]]
    with ProcessPoolExecutor(jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as file:
        waiting = {pool.submit(_row, name, rows[key], NEW): key for key in todo}
        for n, done in enumerate(as_completed(waiting), 1):
            key, (first, trouble) = waiting[done], done.result()
            found[key] = {"task": key[0], "solution": key[1], "naive_rejects": False, "first": {NEW: first}, "trouble": trouble}
            file.write(json.dumps(found[key]) + "\n")
            file.flush()
            if n % 10 == 0 or n == len(todo):
                print(f"{n} of {len(todo)} solutions done", flush=True)
    out.write_text("".join(json.dumps(found[key]) + "\n" for key in sorted(found)), encoding="utf-8", newline="\n")


def joined(old, new):
    """The old rows with the new grader's places beside the old ones. Those rejected by the examples need none."""
    places = {(row["task"], row["solution"]): row["first"][NEW] for row in new}
    missing = [row for row in old if not row["naive_rejects"] and (row["task"], row["solution"]) not in places]
    if missing:
        raise SystemExit(f"{len(missing)} solutions aren't scored yet")
    return [row | {"first": row["first"] | {NEW: places.get((row["task"], row["solution"]), [])}} for row in old]


def report(sets):
    """`sets` is {title: joined rows}."""
    lines = []
    for title, rows in sets.items():
        lines += [f"## {title}\n", "| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|"]
        for grader, label in (("edge", "edge"), (NEW, "targeted, all inputs new"), ("targeted", "targeted, with changed copies")):
            lines.append(f"| {label} | " + " | ".join(cell(by_task(rows, grader, size)) for size in SIZES) + " |")
        lines.append("")
        for size in SIZES:
            lines.append(f"- targeted, all new, minus edge, {size} inputs: "
                         + contrast(by_task(rows, NEW, size), by_task(rows, "edge", size)))
        lines.append("- targeted, all new, minus targeted with copies, 20 inputs: "
                     + contrast(by_task(rows, NEW, 20), by_task(rows, "targeted", 20)) + "\n")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.equal_inputs")
    parser.add_argument("action", choices=["check", "run", "table"])
    parser.add_argument("set", nargs="?", choices=[*OLD])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.action == "table":
        print(report({"Each of the model's mistakes on its own": on_their_own(joined(load("c_own", OLD["c_own"]), load("c_own", OUT))),
                      "Made-up bugs, set B": joined(load("b", OLD["b"]), load("b", OUT))}))
        return
    score.require_all_frozen()
    if args.action == "check":
        sys.exit(1 if check(args.jobs) else 0)
    if not args.set:
        parser.error("run needs a set")
    run(args.set, args.jobs)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.equal_inputs", *sys.argv[1:]],
                                 env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
