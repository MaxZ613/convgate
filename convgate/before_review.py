"""Did the review hide a benefit of seeing the bugs? Asked for after the scores of part 2 were seen, so all descriptive.

python -m convgate.before_review run a|b|c_own [--jobs N]   writes results/two/before_review_<set>.jsonl; carries on where it stopped
python -m convgate.before_review table

Scores the new graders with their properties as the authors left them, before the review struck some (commit AS_WRITTEN), on the inputs of the
main comparison. Graders that the review left alone keep their scores. On set A, which half of the authors saw, it scores the frozen ones too.
"""
import argparse
import json
import os
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed

from convgate import score
from convgate.measure import SCORING_SEEDS, SIZES, by_properties, targeted_stream
from convgate.tables import by_task, cell, contrast, load, on_their_own
from convgate.task import TASKS, load_module
from convgate.two import ARMS, OLD, OUT, allowed_changes, joined, require_frozen, wanted, without_crashes

AS_WRITTEN = "32341e7"
WRITTEN = score.ROOT / "data" / "before-review"


def as_written(task, arm):
    """The author's properties before the review, taken from git; None if the review changed nothing."""
    name = f"tasks/{task}/two/{arm}/properties.py"
    text = subprocess.run(["git", "show", f"{AS_WRITTEN}:{name}"], cwd=score.ROOT, capture_output=True, check=True).stdout.decode("utf-8")
    text = text.replace("\r\n", "\n")
    if text == (score.ROOT / name).read_text(encoding="utf-8"):
        return None
    path = WRITTEN / task / arm / "properties.py"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")
    return path


def changed_graders():
    """{task: {arm: path}} of the graders that the review changed."""
    found = {folder.parent.name: {arm: path for arm in ARMS if (path := as_written(folder.parent.name, arm))}
             for folder in sorted(TASKS.glob("*/spec.md"))}
    return {task: arms for task, arms in found.items() if arms}


def streams_and_judge(folder, properties_path, seeds=SCORING_SEEDS):
    """As convgate.two.setup on the edge inputs, with the properties in `properties_path`."""
    problem, properties = load_module(folder / "valid.py").problem, load_module(properties_path)
    generate = score.allowed_only(without_crashes(load_module(folder / "edge_inputs.py").generate), problem)
    streams = [targeted_stream(generate, allowed_changes(properties.changes, problem), seed) for seed in seeds]
    return streams, by_properties(properties)


def places(folder, path, properties_path, seeds=SCORING_SEEDS):
    return score.first_hits(path, *streams_and_judge(folder, properties_path, seeds))


def set_a():
    return [row for row in load("a_hardening_seeds") if not row["naive_rejects"]]


def graders(name, task, changed):
    """{grader: its properties} to score for one solution."""
    found = {f"{arm}_before": path for arm, path in changed.get(task, {}).items()}
    if name == "a":
        found |= {f"{arm}_edge": TASKS / task / "two" / arm / "properties.py" for arm in ARMS}
    return found


def _row(name, task, solution, chosen):
    folder = TASKS / task
    path = folder / (score.OPEN | score.KEPT)[name] / f"{solution}.py"
    found = {grader: places(folder, path, properties) for grader, properties in chosen.items()}
    return {"task": task, "solution": solution, "naive_rejects": False,
            "first": {grader: [hit and hit[0] for hit in hits] for grader, hits in found.items()},
            "trouble": {grader: kinds for grader, hits in found.items() if (kinds := score.trouble(hits))}}


def run(name, jobs):
    changed, out = changed_graders(), OUT / f"before_review_{name}.jsonl"
    keys = [(row["task"], row["solution"]) for row in set_a()] if name == "a" else list(wanted(name))
    found = {(row["task"], row["solution"]): row for row in (load(out.stem, OUT) if out.exists() else [])}
    todo = {key: chosen for key in keys if key not in found and (chosen := graders(name, key[0], changed))}
    score_all(name, out, found, todo, jobs)


def score_all(name, out, found, todo, jobs):
    """Adds a row to `out` for every solution of `todo`, {(task, solution): {grader: its properties}}, beside those in `found`."""
    with ProcessPoolExecutor(jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as file:
        waiting = {pool.submit(_row, name, *key, chosen): key for key, chosen in todo.items()}
        for n, done in enumerate(as_completed(waiting), 1):
            found[waiting[done]] = done.result()
            file.write(json.dumps(done.result()) + "\n")
            file.flush()
            if n % 10 == 0 or n == len(todo):
                print(f"{n} of {len(todo)} solutions done", flush=True)
    out.write_text("".join(json.dumps(found[key]) + "\n" for key in sorted(found)), encoding="utf-8", newline="\n")


def with_before(rows, before, changed):
    """`rows` with <arm>_before added: the new places where the review changed the grader, else those it has."""
    first = {(row["task"], row["solution"]): row["first"] for row in before}
    done = []
    for row in rows:
        if not row["naive_rejects"]:
            places = {f"{arm}_before": first[row["task"], row["solution"]][f"{arm}_before"] if arm in changed.get(row["task"], {})
                      else row["first"][f"{arm}_edge"] for arm in ARMS}
            row = row | {"first": row["first"] | places}
        done.append(row)
    return done


def table():
    changed = changed_graders()
    lines = [f"The review changed {sum(arm in arms for arms in changed.values())} of 24 graders {title} bugs" for arm, title in
             (("with", "written with"), ("without", "written without"))]
    a = {(row["task"], row["solution"]): row for row in load("before_review_a", OUT)}
    sets = {"Set A, which half of the authors saw": [row if row["naive_rejects"] else a[row["task"], row["solution"]]
                                                     for row in load("a_hardening_seeds")],
            "Each of the model's mistakes on its own": on_their_own(joined(load("c_own", OLD["c_own"]), load("c_own", OUT))),
            "Made-up bugs, set B": joined(load("b", OLD["b"]), load("b", OUT))}
    for (title, rows), name in zip(sets.items(), ("a", "c_own", "b")):
        rows = with_before(rows, load(f"before_review_{name}", OUT), changed)
        lines += [f"\n## {title}\n", "| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|"]
        for when in ("before", "edge"):
            for arm in ARMS:
                lines.append(f"| {arm} bugs, {'before' if when == 'before' else 'after'} the review | "
                             + " | ".join(cell(by_task(rows, f"{arm}_{when}", size)) for size in SIZES) + " |")
        lines.append("")
        for when in ("before", "edge"):
            lines += [f"- with minus without, {'before' if when == 'before' else 'after'} the review, {size} inputs: "
                      + contrast(by_task(rows, f"with_{when}", size), by_task(rows, f"without_{when}", size)) for size in SIZES]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.before_review")
    parser.add_argument("action", choices=["run", "table"])
    parser.add_argument("set", nargs="?", choices=["a", "b", "c_own"])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.action == "table":
        print(table())
    elif not args.set:
        parser.error("run needs a set")
    else:
        require_frozen()
        run(args.set, args.jobs)


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.before_review", *sys.argv[1:]], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
