"""python -m convgate.harden <task> [--right]: how the targeted and the hardened grader do on set A, seeds 1 to 40.

Reads tasks/<task>/targeted_inputs.py and properties.py. With --right only the right solutions are tried, as often as you
like. Without it, the made-up bugs too: that is one round. Rounds are logged in rounds.jsonl, and a task gets 3.
"""
import json
import sys

from convgate.measure import HARDENING_SEEDS, SIZES, by_properties, by_reference, first_failures, passes, targeted_stream
from convgate.task import TASKS, load_module

ROUNDS = 3
LOG = TASKS.parent / "rounds.jsonl"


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


def main(name, only_right):
    done = [json.loads(line) for line in LOG.read_text(encoding="utf-8").splitlines()] if LOG.exists() else []
    number = 1 + sum(row["task"] == name for row in done)
    if not only_right and number > ROUNDS:
        raise SystemExit(f"{name} has had its {ROUNDS} rounds")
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
        with LOG.open("a", encoding="utf-8", newline="\n") as log:
            log.write(json.dumps({"task": name, "round": number, "passes": {
                solution: {grader: row[grader][0] for grader in row} for solution, row in rows.items()}}) + "\n")
        print(f"round {number} of {ROUNDS} for {name}")


if __name__ == "__main__":
    names = sorted(path.parent.name for path in TASKS.glob("*/spec.md"))
    if len(sys.argv) not in (2, 3) or sys.argv[1] not in names or sys.argv[2:] not in ([], ["--right"]):
        sys.exit(f"usage: python -m convgate.harden <task> [--right], where <task> is one of: {', '.join(names)}")
    main(sys.argv[1], "--right" in sys.argv)
