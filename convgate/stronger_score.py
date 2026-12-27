"""Step 2 of docs/stronger-models-plan.md: do more of a newer model's wrong solutions get past the frozen graders than of Haiku 4.5's?

python -m convgate.stronger_score run [--jobs N]   scores the wrong solutions of the two models, in Docker; carries on where it stopped
python -m convgate.stronger_score table            the comparison with Haiku 4.5's wrong solutions, scored in the first study
python -m convgate.stronger_score doubts           how fragile that is; thought of after the result was known

A solution is wrong if the truth check says so (`convgate.stronger check`, `convgate.set_c check`), whatever the mistake. Each counts once.
As in the first study: the share of the 40 seeds on which it passes, averaged over a task's wrong solutions, then over tasks.
"""
import argparse
import json
import os
import random
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor, as_completed
from statistics import fmean

from convgate import again, score
from convgate.measure import SCORING_SEEDS, SIZES, by_properties, by_reference, plain_stream, targeted_stream
from convgate.stronger import GO_ON
from convgate.tables import GRADERS, by_task, cell, contrast, escape, interval, load, percent
from convgate.task import TASKS, load_module

OUT, TRUTH, OLD_TRUTH = score.RESULTS / "stronger", score.RESULTS / "stronger_truth", score.RESULTS / "c_truth"
MAIN = ("hardened", 20)
ATTEMPTS = 10  # per model and task, for each of the 24 tasks
FLIPS = 20_000


def wrong(folder):
    """{(task, solution)} that the saved truth check calls wrong."""
    return {(path.stem, solution) for path in sorted(folder.glob("*.json"))
            for solution, one in json.loads(path.read_text(encoding="utf-8")).items() if one["verdict"] == "wrong"}


def places(folder, path, source, seeds=SCORING_SEEDS):
    """{grader: where it first rejects this one solution, per seed}, with the same inputs and judges as score.score."""
    generate = score.allowed_only(load_module(folder / f"{source}_inputs.py").generate, load_module(folder / "valid.py").problem)
    judges = {source: by_reference(load_module(folder / "check.py").check)}
    if source == "targeted":
        properties = load_module(folder / "properties.py")
        streams = [targeted_stream(generate, properties.changes, seed) for seed in seeds]
        judges["hardened"] = by_properties(properties)
    else:
        streams = [plain_stream(generate, seed) for seed in seeds]
    return {grader: score.first_hits(path, streams, judge) for grader, judge in judges.items()}


def row(task, solution, tasks=TASKS, seeds=SCORING_SEEDS):
    """One line, as score.main writes them. What the examples reject isn't run any further: it passes nowhere."""
    folder = tasks / task
    path = folder / "attempts" / "stronger" / f"{solution}.py"
    found = {}
    rejected = score.rejected_by_examples(folder, path)
    if not rejected:
        for source in score.STREAMS:
            found |= places(folder, path, source, seeds)
    return {"task": task, "solution": solution, "naive_rejects": rejected,
            "first": {grader: [hit and hit[0] for hit in hits] for grader, hits in found.items()},
            "trouble": {grader: kinds for grader, hits in found.items() if (kinds := score.trouble(hits))}}


def run(jobs):
    again.require_frozen()
    OUT.mkdir(parents=True, exist_ok=True)
    out = OUT / "wrong.jsonl"
    done = {(one["task"], one["solution"]): one for one in (load("wrong", OUT) if out.exists() else [])}
    todo = sorted(key for key in wrong(TRUTH) - done.keys() if key[1].split("/")[0] in GO_ON)
    with ProcessPoolExecutor(jobs) as pool, out.open("a", encoding="utf-8", newline="\n") as file:
        for n, future in enumerate(as_completed([pool.submit(row, *key) for key in todo]), 1):
            one = future.result()
            done[one["task"], one["solution"]] = one
            file.write(json.dumps(one) + "\n")
            file.flush()
            print(f"{n} of {len(todo)} solutions done", flush=True)
    out.write_text("".join(json.dumps(done[key]) + "\n" for key in sorted(done)), encoding="utf-8", newline="\n")


def rows_of(model, rows, truth=TRUTH):
    """The scores of a model's wrong solutions; stops if one is missing."""
    keys = {key for key in wrong(truth) if key[1].startswith(f"{model}/")}
    found = [one for one in rows if (one["task"], one["solution"]) in keys]
    if len(found) != len(keys):
        raise SystemExit(f"{len(keys) - len(found)} wrong solutions of {model} aren't scored yet")
    return found


def old_rows():
    keys = wrong(OLD_TRUTH)
    found = [one for one in load("c", score.RESULTS / "sealed") if (one["task"], one["solution"]) in keys]
    if len(found) != len(keys):
        raise SystemExit("a wrong solution of Haiku 4.5 has no score")
    return found


def detected(new, old):
    """The plan's rule: the 95 % interval of the difference on the tasks that both have excludes 0. None if there are too few tasks."""
    spread = interval([new[task] - old[task] for task in new if task in old])
    return None if spread is None else spread[0] > 0 or spread[1] < 0


def shared(new, old):
    """Both sets of rows, on the tasks that both have."""
    tasks = {one["task"] for one in new} & {one["task"] for one in old}
    return [[one for one in rows if one["task"] in tasks] for rows in (new, old)]


def table(new, old):
    head = ["| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|"]
    lines = []
    for model, rows in new.items():
        mine, theirs = shared(rows, old)
        lines += [f"## {model} against Haiku 4.5\n",
                  f"{len(rows)} wrong solutions in {len({one['task'] for one in rows})} tasks. Haiku 4.5 has {len(old)} in "
                  f"{len({one['task'] for one in old})}. Tasks that both have: {len({one['task'] for one in mine})}, "
                  f"with {len(mine)} and {len(theirs)} wrong solutions. Only these are compared.\n"]
        rate, before = (by_task(side, *MAIN) for side in (mine, theirs))
        verdict = {True: "detected", False: "not detected", None: "too few tasks"}[detected(rate, before)]
        lines += [f"**Main result**, {MAIN[0]} at {MAIN[1]} inputs, {model} minus Haiku 4.5: {contrast(rate, before)}; {verdict}\n",
                  "Everything below is descriptive.\n"]
        for title, side in ((model, mine), ("Haiku 4.5", theirs)):
            lines += [f"{title}:\n", *head]
            lines += [f"| {grader} | " + " | ".join(cell(by_task(side, grader, size)) for size in SIZES) + " |" for grader in GRADERS]
            past = [one for one in side if not one["naive_rejects"]]
            lines += [f"\nPast the examples: {len(past)} of {len(side)}; of these, share passing {MAIN[0]} at {MAIN[1]}: "
                      f"{percent(fmean(escape(one, *MAIN) for one in past)) if past else 'none'} (mean over solutions)\n"]
        for grader in GRADERS:
            for size in SIZES:
                if (grader, size) != MAIN:
                    lines.append(f"- {grader}, {size} inputs, {model} minus Haiku 4.5: "
                                 + contrast(by_task(mine, grader, size), by_task(theirs, grader, size)))
        past = [[one for one in side if not one["naive_rejects"]] for side in (mine, theirs)]
        lines.append(f"- {MAIN[0]}, {MAIN[1]} inputs, only solutions past the examples: "
                     + contrast(*(by_task(side, *MAIN) for side in past)))
        lines += ["\n| Task | " + f"{model}: wrong, share passing | Haiku 4.5: wrong, share passing |", "|---|---|---|"]
        for task in sorted(rate):
            counts = [sum(one["task"] == task for one in side) for side in (mine, theirs)]
            lines.append(f"| {task} | {counts[0]}, {percent(rate[task])} | {counts[1]}, {percent(before[task])} |")
        lines.append("")
    return "\n".join(lines)


def sign_flip(values):
    """Two-sided p: how often the mean is at least this far from 0 if each task's difference could as well have had the other sign."""
    rng, far = random.Random(0), abs(fmean(values)) - 1e-12
    return sum(abs(fmean(value * rng.choice((-1, 1)) for value in values)) >= far for _ in range(FLIPS)) / FLIPS


def per_attempt(rows):
    """{task: share of all attempts at it that are wrong and still pass}, 0 where the model got nothing wrong."""
    found = dict.fromkeys((folder.name for folder in TASKS.iterdir() if (folder / "attempts" / "stronger").is_dir()), 0.0)
    for one in rows:
        found[one["task"]] += escape(one, *MAIN) / ATTEMPTS
    return found


def twins(rows, singles):
    """The solutions that each grader first rejects at the same place on every seed as a copy of Haiku 4.5's with one mistake."""
    known = {(one["task"], json.dumps(one["first"], sort_keys=True)) for one in singles if not one["naive_rejects"]}
    return [one for one in rows if not one["naive_rejects"] and (one["task"], json.dumps(one["first"], sort_keys=True)) in known]


def longest_open_step(data):
    """room_bookings: the longest step of a series without an end, 0 if there is none."""
    return max((one["every"] for one in data["series"] if one["stop"] is None and one["times"] is None), default=0)


def grader_inputs(task, seeds=SCORING_SEEDS):
    folder = TASKS / task
    problem, changes = load_module(folder / "valid.py").problem, load_module(folder / "properties.py").changes
    for source in score.STREAMS:
        generate = score.allowed_only(load_module(folder / f"{source}_inputs.py").generate, problem)
        for seed in seeds:
            stream = targeted_stream(generate, changes, seed) if source == "targeted" else plain_stream(generate, seed)
            yield from (case.data for case in stream)


def doubts(new, old, singles):
    lines = []
    for model, rows in new.items():
        rate, before = (by_task(side, *MAIN) for side in shared(rows, old))
        gap = {task: rate[task] - before[task] for task in rate}
        top = sorted(gap, key=lambda task: -abs(gap[task]))
        lines += [f"## {model}\n", f"- all {len(gap)} tasks: {contrast(rate, before)}; sign flip over tasks p = {sign_flip(list(gap.values())):.3f}"]
        for left_out in [[task] for task in top if gap[task]] + [top[:2]]:
            rest = {task: share for task, share in rate.items() if task not in left_out}
            lines.append(f"- without {' and '.join(left_out)}: {contrast(rest, before)}"
                         + ("" if detected(rest, before) else "; not detected"))
        lines.append(f"- the two largest are {percent(sum(gap[task] for task in top[:2]) / sum(gap.values()))} of the sum of differences")
        mine, theirs = per_attempt(rows), per_attempt(old)
        lines.append(f"- wrong and passing, of all attempts: {percent(fmean(mine.values()))} against {percent(fmean(theirs.values()))}; "
                     + contrast(mine, theirs) + ("" if detected(mine, theirs) else "; not detected"))
        past, same = [one for one in rows if not one["naive_rejects"]], twins(rows, singles)
        lines.append(f"- rejected at exactly the same places as one of Haiku 4.5's single mistakes: {len(same)} of {len(past)} past the examples: "
                     + ", ".join(f"{task} {sum(one['task'] == task for one in same)}" for task in sorted({one["task"] for one in same})))
        never = [f"{one['task']} {one['solution']}" for one in past if all(hit is None for hits in one["first"].values() for hit in hits)]
        lines.append(f"- rejected by no grader at {SIZES[-1]} inputs: {', '.join(never) or 'none'}\n")
    steps = [longest_open_step(data) for data in grader_inputs("room_bookings")]
    lines.append(f"room_bookings: the longest step of a series without an end in the graders' {len(steps)} inputs is {max(steps)}; the spec allows 12.")
    held = {one["solution"].split("__")[0] for one in singles if one["task"] == "shift_pay" and one["solution"].endswith("__pay_not_added_up_exactly")}
    lines.append(f"shift_pay: {len(held)} of Haiku 4.5's {sum(one['task'] == 'shift_pay' for one in old)} wrong solutions don't add up pay exactly.")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="python -m convgate.stronger_score")
    parser.add_argument("action", choices=["run", "table", "doubts"])
    parser.add_argument("--jobs", type=int, default=4)
    args = parser.parse_args()
    if args.action == "run":
        return run(args.jobs)
    rows = load("wrong", OUT)
    new = {model: rows_of(model, rows) for model in GO_ON}
    print(table(new, old_rows()) if args.action == "table" else doubts(new, old_rows(), load("c_own", score.RESULTS / "sealed")))


if __name__ == "__main__":
    if os.environ.get("PYTHONHASHSEED") != "0":  # as in convgate/score.py
        sys.exit(subprocess.call([sys.executable, "-m", "convgate.stronger_score", *sys.argv[1:]], env={**os.environ, "PYTHONHASHSEED": "0"}))
    main()
