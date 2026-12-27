"""python -m convgate.harden <task> [--right]: how the targeted and the hardened grader do on set A, seeds 1 to 40.

Reads tasks/<task>/targeted_inputs.py and properties.py. With --right only the right solutions are tried, as often as you
like. Without it, the made-up bugs too, if there are any: that is one round. Rounds are logged in rounds.jsonl, and a task gets 3.

Since docs/hardening-test-plan.md: if the task has random_inputs.py, the properties must hold for the right solutions on those inputs
too; no round follows one in which every bug was caught; and both files are kept in rounds/<task>-<round>/.
"""
import json
import shutil
import sys

from convgate.measure import HARDENING_SEEDS, SIZES, by_properties, by_reference, first_failures, passes, targeted_stream
from convgate.task import TASKS, load_module

ROUNDS = 3
LOG = TASKS.parent / "rounds.jsonl"
OTHER_SEEDS, OTHER_SIZE = range(1, 11), 50


def table(folder, only_right=False):
    """{solution: {grader: (passes at each size, the first rejection as (seed, place, reason) or None)}}"""
    properties, valid = load_module(folder / "properties.py"), load_module(folder / "valid.py")
    generate = load_module(folder / "targeted_inputs.py").generate
    streams = [targeted_stream(generate, properties.changes, seed) for seed in HARDENING_SEEDS]
    for seed, stream in zip(HARDENING_SEEDS, streams):
        for i, case in enumerate(stream):
            if problem := valid.problem(case.data):
                raise SystemExit(f"seed {seed}, input {i} ({case.change or 'generated'}) is not allowed: {problem}")
    judges = {"targeted": by_reference(load_module(folder / "check.py").check), "hardened": by_properties(properties)}
    rows = {}
    for path in sorted([*folder.glob("correct/tuning/*.py"), *([] if only_right else folder.glob("wrong/a/*.py"))]):
        row = rows[path.relative_to(folder).with_suffix("").as_posix()] = {}
        for grader, judge in judges.items():
            found = first_failures(path, streams, judge)
            first = next(((seed, *hit) for seed, hit in zip(HARDENING_SEEDS, found) if hit), None)
            row[grader] = ([passes(found, size) for size in SIZES], first)
    return rows, streams


def elsewhere(folder):
    """Stops if the properties reject a right solution on plain random inputs, or make an input there that isn't allowed."""
    if not (folder / "random_inputs.py").exists():
        return
    properties, valid = load_module(folder / "properties.py"), load_module(folder / "valid.py")
    generate = load_module(folder / "random_inputs.py").generate
    streams = [targeted_stream(generate, properties.changes, seed, OTHER_SIZE) for seed in OTHER_SEEDS]
    for stream in streams:
        for case in stream:
            if problem := valid.problem(case.data):
                raise SystemExit(f"on plain random inputs, a changed input ({case.change}) is not allowed: {problem}\n"
                                 f"  {json.dumps(case.data)[:3000]}")
    for path in sorted(folder.glob("correct/tuning/*.py")):
        for stream, hit in zip(streams, first_failures(path, streams, by_properties(properties))):
            if hit:
                raise SystemExit(f"on plain random inputs, the properties reject {path.stem}: {hit[1]}\n"
                                 f"  {json.dumps(stream[hit[0]].data)[:3000]}")


def caught_all(passed):
    """Whether a logged round had bugs, let none through at the largest size, and passed the right solutions on every seed."""
    bugs = [n[-1] for solution, row in passed.items() if solution.startswith("wrong/") for n in row.values()]
    right = [n[-1] for solution, row in passed.items() if solution.startswith("correct/") for n in row.values()]
    return bool(bugs) and not any(bugs) and all(n == len(HARDENING_SEEDS) for n in right)


def main(name, only_right):
    done = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines()] if LOG.exists() else []
    number = 1 + sum(row["task"] == name for row in done)
    if not only_right and number > ROUNDS:
        raise SystemExit(f"{name} has had its {ROUNDS} rounds")
    before = [row for row in done if row["task"] == name]
    if not only_right and before and caught_all(before[-1]["passes"]):
        raise SystemExit(f"{name} is done: round {number - 1} caught every bug. Its files count, so change nothing")
    elsewhere(TASKS / name)
    rows, streams = table(TASKS / name, only_right)
    print(f"passes on how many of {len(streams)} seeds, at {', '.join(map(str, SIZES))} inputs")
    for solution, row in rows.items():
        print(f"{solution:<45}" + "   ".join(f"{grader} {' '.join(f'{n:>2}' for n in row[grader][0])}" for grader in row))
        for grader, (_, first) in row.items():
            if solution.startswith("correct/") and first:
                seed, i, reason = first
                print(f"  {grader} rejects it, seed {seed}, input {i}: {reason}")
                print(f"  {json.dumps(streams[seed - HARDENING_SEEDS[0]][i].data)[:3000]}")
    if not only_right:
        kept = LOG.parent / "rounds" / f"{name}-{number}"
        kept.mkdir(parents=True, exist_ok=True)
        for file in ("targeted_inputs.py", "properties.py"):
            shutil.copy(TASKS / name / file, kept / file)
        with LOG.open("a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps({"task": name, "round": number, "passes": {
                solution: {grader: row[grader][0] for grader in row} for solution, row in rows.items()}}) + "\n")
        print(f"round {number} of {ROUNDS} for {name}")


if __name__ == "__main__":
    names = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in names or sys.argv[2:] not in ([], ["--right"]):
        sys.exit(f"usage: python -m convgate.harden <task> [--right], where <task> is one of: {', '.join(names)}")
    main(sys.argv[1], "--right" in sys.argv)
