"""python -m convgate.tables a_hardening_seeds | b: escape rates per grader and number of inputs, from results/<set>.jsonl.
python -m convgate.tables c: the main results, from the sealed scores and labels/. Only once the user has checked the labels.
python -m convgate.tables fresh: how many of the targeted and hardened graders' first inputs are new ones, not changed copies.

As docs/rules.md section 5 says: the share of the seeds on which a bug passes, averaged over a bug's copies, a task's bugs,
and then tasks, each task counting equally. Intervals resample whole tasks.
"""
import json
import random
import sys
from collections import defaultdict
from statistics import fmean

from convgate.measure import SCORING_SEEDS, SIZES, targeted_stream
from convgate.pilot import ROUND_1, ROUND_2
from convgate.score import RESULTS, ROOT, allowed_only
from convgate.task import TASKS, load_module

GRADERS = ("random", "edge", "targeted", "hardened")
DRAWS, DRAW_SEED = 10_000, 20261224
FEWEST_TASKS = 6  # with fewer, no interval
PILOT = {*ROUND_1, *ROUND_2}
LABELS = ROOT / "labels"
CHECKED = LABELS / "checked-by-user.md"


def escape(row, grader, size):
    """The share of the seeds on which this solution passes. Every grader starts with the naive examples."""
    if row["naive_rejects"]:
        return 0.0
    if grader == "naive":
        return 1.0
    places = row["first"][grader]
    return sum(place is None or place >= size for place in places) / len(places)


def by_task(rows, grader, size):
    """{task: mean over its bugs}. A row is one solution with one bug; without a `bug`, each solution has its own."""
    copies = defaultdict(lambda: defaultdict(list))
    for row in rows:
        copies[row["task"]][row.get("bug", row["solution"])].append(escape(row, grader, size))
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


def percent(share):
    return f"{share:.1%}" if share == 0 or abs(share) >= 0.001 else "under 0.1%" if share > 0 else "above -0.1%"


def cell(rates):
    values = list(rates.values())
    if not any(values):
        return f"0 (at most {bound_for_zero(len(values)):.0%} of tasks)"
    if all(value == 1 for value in values):
        return "all"
    spread = interval(values)
    return percent(fmean(values)) + (f" ({percent(spread[0])} to {percent(spread[1])})" if spread else "")


def table(rows):
    lines = ["| Grader | " + " | ".join(f"{size} inputs" for size in SIZES) + " |", "|---" * (len(SIZES) + 1) + "|",
             f"| naive | {cell(by_task(rows, 'naive', 0))}" + " | " * len(SIZES)]
    for grader in GRADERS:
        lines.append(f"| {grader} | " + " | ".join(cell(by_task(rows, grader, size)) for size in SIZES) + " |")
    return "\n".join(lines)


def contrast(one, other):
    """The difference of two {task: rate}, over the tasks that have both."""
    values = [one[task] - other[task] for task in one if task in other]
    if not any(values):
        return f"no difference in any of {len(values)} tasks"
    spread = interval(values)
    higher, lower = sum(value > 0 for value in values), sum(value < 0 for value in values)
    return (f"{100 * fmean(values):+.1f} points" + (f" ({100 * spread[0]:+.1f} to {100 * spread[1]:+.1f})" if spread else "")
            + f"; higher in {higher}, lower in {lower} of {len(values)} tasks")


def with_bugs(rows, labels, kinds=("convention",)):
    """One row per mistake of such a kind. `labels` is {task: {attempt: [mistake, ...]}}; right solutions have none."""
    return [row | {"bug": mistake["bug"]} for row in rows for mistake in labels.get(row["task"], {}).get(row["solution"], [])
            if mistake["kind"] in kinds]


def on_their_own(rows):
    """The rows of set c_own, whose solutions are called <attempt>__<bug>."""
    return [row | {"bug": row["solution"].split("__", 1)[1]} for row in rows]


def cases(rows, size):
    """Each bug that some grader lets through, for reading and in place of intervals when there are few tasks."""
    lines = []
    for task, bug in sorted({(row["task"], row["bug"]) for row in rows}):
        same = [row for row in rows if (row["task"], row["bug"]) == (task, bug)]
        rates = {grader: fmean(escape(row, grader, size) for row in same) for grader in GRADERS}
        if any(rates.values()):
            lines.append(f"- {task}, {bug} ({len(same)} solutions): " + ", ".join(f"{g} {percent(r)}" for g, r in rates.items()))
    return "\n".join(lines) or "none"


def by_mistakes(c, labels, size=20):
    """The wrong solutions by how many mistakes they have, and how often they pass; each solution counts once."""
    groups = defaultdict(list)
    for row in c:
        if found := len(labels.get(row["task"], {}).get(row["solution"], [])):
            groups[min(found, 3)].append(row)
    groups["all"] = [row for rows in groups.values() for row in rows]
    lines = ["| Mistakes | Solutions | Pass the examples | " + " | ".join(GRADERS) + " | Hardened ever passes |", "|---" * 8 + "|"]
    for count, rows in sorted(groups.items(), key=lambda item: str(item[0])):
        shares = {grader: [escape(row, grader, size) for row in rows] for grader in GRADERS}
        lines.append(f"| {'3 or more' if count == 3 else count} | {len(rows)} | {sum(not row['naive_rejects'] for row in rows)} | "
                     + " | ".join(percent(fmean(shares[grader])) for grader in GRADERS)
                     + f" | {sum(map(bool, shares['hardened']))} |")
    return "\n".join(lines)


def rejected_right(c, labels):
    """The solutions without a mistake that some grader rejects on some seed."""
    return [f"{row['task']} {row['solution']}" for row in c if not labels.get(row["task"], {}).get(row["solution"])
            and (row["naive_rejects"] or any(place is not None for places in row["first"].values() for place in places))]


def set_c_report(c, own, b, labels, size=20):
    mistakes, single = with_bugs(c, labels), on_their_own(own)
    tasks = {row["task"] for row in mistakes}
    counts = f"{len({(row['task'], row['bug']) for row in mistakes})} distinct convention mistakes in {len(tasks)} tasks"
    parts = [f"{len(c)} solutions, {counts}.", "\n## Convention mistakes of set C\n", table(mistakes),
             f"\n## Main question: hardened on C minus B, {size} inputs, tasks that have both\n",
             contrast(by_task(mistakes, "hardened", size), by_task(b, "hardened", size)),
             f"\n## Main comparison: targeted minus edge on C, {size} inputs\n",
             contrast(by_task(mistakes, "targeted", size), by_task(mistakes, "edge", size)),
             "\n## Everything below is descriptive\n\nHardened minus targeted on C: "
             + contrast(by_task(mistakes, "hardened", size), by_task(mistakes, "targeted", size))]
    pilot, others = tasks & PILOT, tasks - PILOT
    for title, chosen in ((f"The {len(pilot)} of 9 pilot tasks with a convention mistake", pilot),
                          (f"The {len(others)} other tasks with one", others)):
        found = [row for row in mistakes if row["task"] in chosen]
        parts += [f"\n### {title}\n", table(found) if found else "none"]
    parts += [f"\n### Each convention mistake on its own ({len(single)} solutions with all other mistakes repaired)\n",
              table(single) if single else "none"]
    if single:
        parts += ["\nHardened, C on its own minus B: " + contrast(by_task(single, "hardened", size), by_task(b, "hardened", size)),
                  "Targeted minus edge, on its own: " + contrast(by_task(single, "targeted", size), by_task(single, "edge", size))]
    sure = {task: {attempt: [mistake for mistake in found if mistake.get("agreed")] for attempt, found in attempts.items()}
            for task, attempts in labels.items()}
    strict = with_bugs(c, sure)
    parts += [f"\n### Only the {len({(row['task'], row['bug']) for row in strict})} that all three sortings call a convention\n",
              table(strict) if strict else "none"]
    if strict:
        parts += ["\nHardened, C minus B: " + contrast(by_task(strict, "hardened", size), by_task(b, "hardened", size)),
                  "Targeted minus edge: " + contrast(by_task(strict, "targeted", size), by_task(strict, "edge", size))]
    right = sum(not labels.get(row["task"], {}).get(row["solution"]) for row in c)
    parts += [f"\n### Wrong solutions by number of mistakes, {size} inputs (mean over solutions; added after the scores were seen)\n",
              by_mistakes(c, labels, size),
              f"\nRight solutions that a grader rejects, of {right}: {', '.join(rejected_right(c, labels)) or 'none'}"]
    every = with_bugs(c, labels, ("convention", "logic", "crash"))
    parts += ["\n### Every mistake, logic mistakes and crashes too\n", table(every),
              f"\n### Mistakes that get past a grader at {size} inputs\n", cases(mistakes, size),
              "\nOn their own:\n", cases(single, size)]
    return "\n".join(parts)


def rival_explanations(c, own, b, labels):
    """Checks a reviewer asked for after the scores were seen. All descriptive."""
    sets = (("C as written", with_bugs(c, labels)), ("C on its own", on_their_own(own)), ("B", b))
    lines = ["\n### Asked for by a reviewer, after the scores were seen\n"]
    for name, rows in sets:
        lines.append(f"- {name}, hardened minus random, 20 inputs: " + contrast(by_task(rows, "hardened", 20), by_task(rows, "random", 20)))
        lines.append(f"- {name}, targeted at 50 minus edge at 20: " + contrast(by_task(rows, "targeted", 50), by_task(rows, "edge", 20)))
    lines.append("- C on its own, hardened minus targeted, 20 inputs: "
                 + contrast(by_task(sets[1][1], "hardened", 20), by_task(sets[1][1], "targeted", 20)))
    return "\n".join(lines)


def fresh_inputs(sizes=SIZES, seeds=SCORING_SEEDS):
    """{task: [new inputs among the first n, for each size]}; the others are changed copies, which the properties need."""
    found = {}
    for folder in sorted(path.parent for path in TASKS.glob("*/spec.md")):
        generate = allowed_only(load_module(folder / "targeted_inputs.py").generate, load_module(folder / "valid.py").problem)
        changes = load_module(folder / "properties.py").changes
        streams = [targeted_stream(generate, changes, seed, max(sizes)) for seed in seeds]
        found[folder.name] = [fmean(sum(case.parent is None for case in stream[:size]) for stream in streams) for size in sizes]
    return found


def load(name, folder=RESULTS):
    return [json.loads(line) for line in (folder / f"{name}.jsonl").read_text(encoding="utf-8").splitlines()]


def load_labels():
    return {path.stem: json.loads(path.read_text(encoding="utf-8")) for path in LABELS.glob("*.json") if "." not in path.stem}


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if sys.argv[1] == "c":
        if not CHECKED.exists():
            sys.exit(f"the user has not checked the labels yet ({CHECKED} is missing), so the scores of set C stay sealed")
        sets = load("c", RESULTS / "sealed"), load("c_own", RESULTS / "sealed"), load("b"), load_labels()
        print(set_c_report(*sets) + "\n" + rival_explanations(*sets))
    elif sys.argv[1] == "fresh":
        counts = fresh_inputs((20, 50), SCORING_SEEDS[:10])  # the size of the sample hardly matters
        for place, size in enumerate((20, 50)):
            values = [found[place] for found in counts.values()]
            print(f"of the first {size}: {fmean(values):.1f} new on average, {min(values):.1f} to {max(values):.1f} by task")
    else:
        found = load(sys.argv[1])
        print(f"{len(found)} solutions in {len({row['task'] for row in found})} tasks: how often one passes, mean over tasks\n")
        print(table(found))
