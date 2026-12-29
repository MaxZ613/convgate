"""docs/count-plan.md: do newer models leave fewer mistakes in each wrong solution than Haiku 4.5?

python -m convgate.counting        the tables, from docs/counting/ (labels by neutral number, the key, the reviewer's corrections)

A solution's count is its number of labelled mistakes that a repair shows (`alone` or `only` above 0), plus what the blind reviewer corrected.
Haiku 4.5's counts are those of the first study, labels/, plus what inputs added since then show (docs/counting/found_later/). A few of its solutions were counted again, to see whether both rounds count alike.
"""
import json
from collections import Counter
from math import prod
from statistics import fmean

from convgate.score import RESULTS
from convgate.stronger import GO_ON
from convgate.stronger_score import ATTEMPTS, MAIN, OUT, detected, old_rows, rows_of, sign_flip
from convgate.tables import by_task, contrast, escape, interval, load, percent
from convgate.task import TASKS

ROOT = TASKS.parent
FOLDER, FIRST = ROOT / "docs" / "counting", ROOT / "labels"
LATER = FOLDER / "found_later"  # solutions of the first study in which the inputs added on 2026-12-28 show more: all their mistakes, old and new
OLD = "claude-haiku-4-5"
MOST_APART = 0.5  # mistakes per solution between the two rounds, before the main result has to hold without that difference too
LEANED_ON = ("shift_pay", "room_bookings")


def read(path):
    return json.loads(path.read_text(encoding="utf-8"))


def shown(labels, evidence):
    """{attempt: number of mistakes that a repair shows}. Stops if a label has no such proof, as it should have been removed."""
    for attempt, mistakes in labels.items():
        proof = {row["bug"]: (row["alone"] or 0) > 0 or (row["only"] or 0) > 0 for row in evidence[attempt]["mistakes"]}
        if missing := [one["bug"] for one in mistakes if not proof[one["bug"]]]:
            raise SystemExit(f"{attempt}: no proof of {', '.join(missing)}")
    return {attempt: len(mistakes) for attempt, mistakes in labels.items()}


def first_labels(folder=FIRST, later=LATER):
    """{task: {attempt: its mistakes}} of Haiku 4.5's wrong solutions, as labelled in the first study, with what was found later."""
    found = {path.stem: read(path) for path in sorted(folder.glob("*.json")) if "." not in path.stem}
    if later and not later.is_dir():
        raise SystemExit(f"{later} is missing, so mistakes found later would not count")
    for path in sorted(later.glob("*.json")) if later else []:
        if "." not in path.stem:
            more = read(path)
            shown(more, read(path.with_suffix(".evidence.json")))
            if not more.keys() <= found[path.stem].keys():
                raise SystemExit(f"{path.stem}: {sorted(more.keys() - found[path.stem].keys())} have no labels in the first study")
            found[path.stem] |= more
    return found


def first_counts(folder=FIRST, later=LATER):
    """{(task, solution): mistakes} of Haiku 4.5's wrong solutions."""
    return {(task, attempt): len(mistakes) for task, attempts in first_labels(folder, later).items() for attempt, mistakes in attempts.items()}


def new_counts(folder=FOLDER, corrected=True):
    """({model: {(task, solution): mistakes}}, {(task, solution) of Haiku 4.5: mistakes in this round})."""
    changes = read(folder / "corrections.json") if corrected else []
    new, again = {model: {} for model in GO_ON}, {}
    for task, numbers in read(folder / "key.json").items():
        counts = shown(read(folder / "labels" / f"{task}.json"), read(folder / "labels" / f"{task}.evidence.json"))
        if counts.keys() != numbers.keys():
            raise SystemExit(f"{task}: labels for {sorted(counts)}, not {sorted(numbers)}")
        for change in changes:
            if change["task"] == task:
                for attempt in change["attempts"]:
                    counts[attempt] += change["add"]
        for number, place in numbers.items():
            kind, solution = place.split("/", 1)
            (again if kind == "c" else new[solution.split("/")[0]])[task, solution] = counts[number]
    return new, again


def per_task(counts):
    """{task: mean over its solutions}."""
    return {task: fmean(count for (name, _), count in counts.items() if name == task) for task in sorted({name for name, _ in counts})}


def difference(one, other):
    """The mean of one minus other over the tasks both have, with its interval."""
    values = [one[task] - other[task] for task in one if task in other]
    spread = interval(values)
    higher, lower = sum(value > 0 for value in values), sum(value < 0 for value in values)
    return (f"{fmean(values):+.2f}" + (f" ({spread[0]:+.2f} to {spread[1]:+.2f})" if spread else "")
            + f"; higher in {higher}, lower in {lower} of {len(values)} tasks")


def rounds_differ(again, first):
    """(new round minus first round per task, whether that is too much by the plan)."""
    now, then = per_task(again), per_task({key: first[key] for key in again})
    gaps = {task: now[task] - then[task] for task in now}
    return gaps, bool(detected(now, then)) or abs(fmean(gaps.values())) > MOST_APART


def verdict(mine, theirs, shift, too_much):
    """The plan's rule for the main result. `shift` is what the new round counts more than the first."""
    plain = detected(mine, theirs)
    if plain and too_much and not detected({task: count - shift for task, count in mine.items()}, theirs):
        return "not detected, as it doesn't hold without the difference between the two rounds"
    return {True: "detected", False: "not detected", None: "too few tasks"}[plain]


def by_number(counts, rows):
    """[(1, 2 or "3 or more", solutions, mean share passing)], over solutions."""
    share = {(row["task"], row["solution"]): escape(row, *MAIN) for row in rows}
    found = []
    for name, fits in (("1", lambda n: n == 1), ("2", lambda n: n == 2), ("3 or more", lambda n: n >= 3)):
        chosen = [share[key] for key, count in counts.items() if fits(count)]
        found.append((name, len(chosen), fmean(chosen) if chosen else None))
    return found


def report(new, again, first, scores):
    """`scores`: {model: rows of its wrong solutions}, Haiku 4.5's under OLD."""
    gaps, too_much = rounds_differ(again, first)
    shift, lines = fmean(gaps.values()), []
    lines += ["## Do both rounds count alike?\n", f"{len(again)} of Haiku 4.5's solutions counted twice, new count minus first: "
              + difference(per_task(again), per_task({key: first[key] for key in again}))
              + f"; the same in {sum(again[key] == first[key] for key in again)} of {len(again)}. " + ("Too far apart" if too_much else "Close enough") + " by the plan.\n"]
    base = per_task(first)
    for model, counts in new.items():
        mine = per_task(counts)
        both = [task for task in mine if task in base]
        lines += [f"## {model}\n", f"- {len(counts)} wrong solutions, {sum(counts.values())} mistakes. Per solution, tasks counting once: "
                  f"{fmean(mine[task] for task in both):.2f} against {fmean(base[task] for task in both):.2f}",
                  f"- **Main result**, minus Haiku 4.5: {difference(mine, base)}; {verdict(mine, base, shift, too_much)}",
                  f"- without the difference between the rounds: {difference({task: count - shift for task, count in mine.items()}, base)}"]
        for left_out in [LEANED_ON] + [(task,) for task in both]:
            rest = {task: count for task, count in mine.items() if task not in left_out}
            if left_out == LEANED_ON or detected(rest, base) != detected(mine, base):
                lines.append(f"- without {' and '.join(left_out)}: {difference(rest, base)}; {verdict(rest, base, shift, too_much)}")
        lines += [f"- exactly one mistake: {percent(fmean(count == 1 for count in counts.values()))} of its wrong solutions, "
                  f"{percent(fmean(count == 1 for (task, _), count in first.items() if task in both))} of Haiku 4.5's on these tasks\n",
                  "| Task | " + f"{model} | Haiku 4.5 |", "|---|---|---|", *(f"| {task} | {mine[task]:.1f} | {base[task]:.1f} |" for task in both), ""]
    lines += [f"## Share passing {MAIN[0]} at {MAIN[1]} inputs, by number of mistakes (mean over solutions)\n", "| Model | 1 | 2 | 3 or more |", "|---|---|---|---|"]
    for model, counts in {**new, OLD: first}.items():
        cells = [f"{percent(share)} of {n}" if n else "none" for _, n, share in by_number(counts, scores[model])]
        lines.append(f"| {model} | " + " | ".join(cells) + " |")
    single = {model: per_task({(row["task"], row["solution"]): escape(row, *MAIN) for row in scores[model]
                               if counts[row["task"], row["solution"]] == 1}) for model, counts in {**new, OLD: first}.items()}
    lines += [""] + [f"- with exactly one mistake, {model} minus Haiku 4.5, on tasks both have such solutions in: "
                     + (contrast(single[model], single[OLD]) if single[model].keys() & single[OLD].keys() else "no such task") for model in new]
    return "\n".join(lines)


def against_single_mistakes(rows, singles):
    """Thought of after the counts were known: a newer model's wrong solutions as they are, against Haiku 4.5's repaired down to one mistake."""
    mine, theirs = by_task(rows, *MAIN), by_task(singles, *MAIN)
    both = [task for task in mine if task in theirs]
    return (f"{percent(fmean(mine[task] for task in both))} against {percent(fmean(theirs[task] for task in both))} of copies with one mistake, "
            f"{contrast(mine, theirs)}")


def bugs(folder=FOLDER, first=FIRST, later=LATER):
    """{model: {task: Counter of how many of its solutions have each bug}}, before the reviewer's corrections; without the solutions counted again."""
    found = {model: {} for model in (*GO_ON, OLD)}
    for task, attempts in first_labels(first, later).items():
        found[OLD][task] = Counter(one["bug"] for mistakes in attempts.values() for one in mistakes)
    for task, numbers in read(folder / "key.json").items():
        labels = read(folder / "labels" / f"{task}.json")
        for number, place in numbers.items():
            kind, solution = place.split("/", 1)
            if kind != "c":
                found[solution.split("/")[0]].setdefault(task, Counter()).update(one["bug"] for one in labels[number])
    return found


def if_independent(counter):
    """Mistakes to expect per wrong solution of a task if each bug came up on its own at the rate at which it did."""
    rates = [count / ATTEMPTS for count in counter.values()]
    return sum(rates) / (1 - prod(1 - rate for rate in rates))


def afterthoughts(new, again, first, scores, singles):
    """Checks thought of after the counts were known, most of them by the reviewer."""
    lines, found = [], bugs()
    base, same_round = per_task(first), per_task(again)
    attempts = ATTEMPTS * len([folder for folder in TASKS.iterdir() if (folder / "attempts" / "stronger").is_dir()])
    for model, counts in new.items():
        mine = per_task(counts)
        both = [task for task in mine if task in base]
        rest = [[row for row in rows if row["task"] not in LEANED_ON] for rows in (scores[model], singles)]
        lines += [f"## {model}",
                  f"- mistakes per attempt, right ones included: {sum(counts.values()) / attempts:.2f} against {sum(first.values()) / attempts:.2f}",
                  f"- sign flip over tasks: p = {sign_flip([mine[task] - base[task] for task in both]):.4f}",
                  f"- against only the Haiku 4.5 solutions counted in the same round: {difference(mine, same_round)}",
                  "- to expect per wrong solution if mistakes came up independently: "
                  + " against ".join(f"{fmean(if_independent(found[one][task]) for task in both):.2f}" for one in (model, OLD)),
                  f"- share passing against copies of Haiku 4.5's solutions with one convention mistake left: {against_single_mistakes(scores[model], singles)}",
                  f"- the same without {' and '.join(LEANED_ON)}: {against_single_mistakes(*rest)}"]
    share = {(model, row["task"], row["solution"]): escape(row, *MAIN) for model, rows in scores.items() for row in rows}
    lines.append("## shift_pay")
    for model, counts in {**new, OLD: first}.items():
        cells = Counter((count, percent(share[model, *key])) for key, count in counts.items() if key[0] == "shift_pay")
        lines.append(f"- {model}: " + "; ".join(f"{n} with {count} passing {passes}" for (count, passes), n in sorted(cells.items())))
    alone = {row["solution"]: escape(row, *MAIN) for row in singles if row["task"] == "shift_pay"}
    for bug in ("pay_not_added_up_exactly", "night_ignored_on_holidays"):
        chosen = [passes for name, passes in alone.items() if name.endswith(f"__{bug}")]
        lines.append(f"- {OLD} repaired down to {bug}: {len(chosen)} copies passing {percent(fmean(chosen))}")
    return lines


def main():
    rows, first = load("wrong", OUT), first_counts()
    scores = {**{model: rows_of(model, rows) for model in GO_ON}, OLD: old_rows()}
    for corrected in (False, True):
        new, again = new_counts(corrected=corrected)
        print(f"# {'With' if corrected else 'Before'} the reviewer's corrections\n\n{report(new, again, first, scores)}\n")
    print("# Afterthoughts, once the counts were known")
    print(*afterthoughts(new, again, first, scores, load("c_own", RESULTS / "sealed")), sep="\n")


if __name__ == "__main__":
    main()
