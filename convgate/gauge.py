"""python -m convgate.gauge: docs/gauge-plan.md, from the saved scores. Part 1, do made-up bugs tell how leaky a grader is?
Part 2, how fast does passing fall as mistakes add up?
"""
import json
import random
from collections import defaultdict
from itertools import combinations
from statistics import fmean

from convgate import again, score, two
from convgate.measure import SIZES
from convgate.tables import DRAW_SEED, GRADERS, by_task, escape, load, load_labels, on_their_own, percent
from convgate.two import OLD, joined

AUTHORS = tuple(f"{which}_{arm}" for which in ("first", "second") for arm in two.ARMS)
DRAWS, SPLITS, MAIN = 2_000, 200, 20
SAME = score.ROOT / "docs" / "gauge-same-mistakes.json"  # [real mistake, made-up bug] by task, matched by the reviewer from the descriptions


def ranks(values):
    """1 for the smallest; equal values share their mean rank."""
    values = [round(value, 9) for value in values]
    order = sorted(values)
    return [order.index(value) + (order.count(value) + 1) / 2 for value in values]


def spearman(pairs):
    """Rank correlation; None if one side doesn't vary."""
    xs, ys = (ranks(side) for side in zip(*pairs))
    mx, my = fmean(xs), fmean(ys)
    spread = (sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys)) ** 0.5
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / spread if spread else None


def mean(values):
    values = [value for value in values if value is not None]
    return fmean(values) if values else None


def with_interval(tasks, statistic):
    """The statistic on the tasks, and its 95 % interval from drawing whole tasks again. None if one side never varies."""
    rng, tasks = random.Random(DRAW_SEED), sorted(tasks)
    drawn = [statistic(rng.choices(tasks, k=len(tasks))) for _ in range(DRAWS)]
    drawn = sorted(value for value in drawn if value is not None)
    if statistic(tasks) is None or not drawn:
        return None
    return statistic(tasks), drawn[round(0.025 * len(drawn))], drawn[round(0.975 * len(drawn)) - 1]


def levels(gauge, truth, tasks):
    """1a. `gauge` and `truth` are {grader: {task: rate}}; the mean over graders of the correlation over tasks."""
    return mean([spearman([(gauge[g][t], truth[g][t]) for t in tasks]) for g in gauge])


def pairs(gauge, truth, task):
    """1b. For each two graders that differ in both: is the one that the gauge calls better really better?"""
    found = []
    for one, other in combinations(gauge, 2):
        by_gauge, really = (round(side[one][task] - side[other][task], 9) for side in (gauge, truth))
        if by_gauge and really:
            found.append((by_gauge > 0) == (really > 0))
    return found


def undecided(gauge, truth, tasks):
    """How many pairs differ in truth while the gauge sees no difference."""
    return sum(round(gauge[a][t] - gauge[b][t], 9) == 0 != round(truth[a][t] - truth[b][t], 9) for t in tasks for a, b in combinations(gauge, 2))


def order(gauge, truth, tasks):
    return mean([right for task in tasks for right in pairs(gauge, truth, task)])


def bug_rates(rows, grader, size):
    """{task: [the rate of each bug]}."""
    copies = defaultdict(lambda: defaultdict(list))
    for row in rows:
        copies[row["task"]][row.get("bug", row["solution"])].append(escape(row, grader, size))
    return {task: [fmean(shares) for _, shares in sorted(bugs.items())] for task, bugs in copies.items()}


def halves(b, own, size, graders=GRADERS):
    """Mean correlation with one random half of the real mistakes: of the other half, of as many made-up bugs, the 95 % interval of the
    difference (from drawing tasks and splits again), and the number of tasks."""
    made = {grader: bug_rates(b, grader, size) for grader in graders}
    real = {grader: bug_rates(own, grader, size) for grader in graders}
    tasks = sorted(task for task, rates in real[graders[0]].items() if len(rates) >= 2)
    rng, found, points_of = random.Random(DRAW_SEED), {"real": [], "made up": []}, []

    def both(points, chosen):
        return [mean([spearman([points[name, grader][task] for task in chosen]) for grader in graders]) for name in found]

    for _ in range(SPLITS):
        cuts = {}
        for task in tasks:
            places = list(range(len(real[graders[0]][task])))
            rng.shuffle(places)
            few = min(len(places) // 2, len(made[graders[0]][task]))
            cuts[task] = places[:few], places[len(places) // 2:], rng.sample(range(len(made[graders[0]][task])), few)
        points = {}
        for grader in graders:
            for name, source, which in (("real", real, 0), ("made up", made, 2)):
                points[name, grader] = {task: (fmean(source[grader][task][n] for n in cut[which]), fmean(real[grader][task][n] for n in cut[1]))
                                        for task, cut in cuts.items()}
        points_of.append(points)
        for name, value in zip(found, both(points, tasks)):
            found[name].append(value)
    drawn = [both(points_of[n % SPLITS], rng.choices(tasks, k=len(tasks))) for n in range(DRAWS // 2)]
    drawn = sorted(one - other for one, other in drawn if None not in (one, other))
    return mean(found["real"]), mean(found["made up"]), (drawn[round(0.025 * len(drawn))], drawn[round(0.975 * len(drawn)) - 1]), len(tasks)


def misses(gauge, truth, tasks):
    """(mean error of the gauge, mean error of guessing the other tasks' mean truth), for one grader."""
    guess = {task: fmean(truth[other] for other in tasks if other != task) for task in tasks}
    return fmean(abs(gauge[t] - truth[t]) for t in tasks), fmean(abs(guess[t] - truth[t]) for t in tasks)


def authors(name):
    """The rows of set b or c_own with the places of the four new property graders on the edge inputs."""
    old = load(name, OLD[name])
    first, second = joined(old, load(name, two.OUT)), joined(old, load(name, again.OUT))
    return [row | {"first": {f"{which}_{arm}": found["first"].get(f"{arm}_edge", []) for which, found in (("first", row), ("second", other))
                             for arm in two.ARMS}} for row, other in zip(first, second)]


def singles(own):
    """{(task, attempt): [row of each convention mistake on its own]}."""
    found = defaultdict(list)
    for row in own:
        found[row["task"], row["solution"].split("__", 1)[0]].append(row)
    return found


def stacked(rows, grader):
    """The row of a solution with all these mistakes, if it is caught as soon as one of them is."""
    if any(row["naive_rejects"] for row in rows):
        return {"naive_rejects": True, "first": {}}
    places = [min((hit for hit in hits if hit is not None), default=None) for hits in zip(*(row["first"][grader] for row in rows))]
    return {"naive_rejects": False, "first": {grader: places}}


def falling(own, grader, size, most=3, past_examples=False):
    """{number of mistakes: {task: share that passes}}, over the attempts with at least `most` of them; if asked, only those mistakes that
    get past the examples on their own."""
    chosen = singles([row for row in own if not (past_examples and row["naive_rejects"])])
    chosen = {key: rows for key, rows in chosen.items() if len(rows) >= most}
    found = {count: defaultdict(list) for count in range(1, most + 1)}
    for (task, _), rows in chosen.items():
        for count in found:
            found[count][task].append(fmean(escape(stacked(group, grader), grader, size) for group in combinations(rows, count)))
    return {count: {task: fmean(shares) for task, shares in by.items()} for count, by in found.items()}, len(chosen)


def shortcut(c, own, labels, grader, size):
    """Verdicts of attempts whose mistakes were all scored on their own: (attempts, verdicts, only predicted to pass, only really passing)."""
    whole, count = {(row["task"], row["solution"]): row for row in c}, [0, 0, 0, 0]
    for (task, attempt), rows in singles(own).items():
        if {mistake["bug"] for mistake in labels[task][attempt]} != {row["bug"] for row in rows}:
            continue
        verdicts = []
        for row in (stacked(rows, grader), whole[task, attempt]):
            seeds = len(rows[0]["first"].get(grader) or ()) or 40
            verdicts.append([False] * seeds if row["naive_rejects"] else [hit is None or hit >= size for hit in row["first"][grader]])
        seeds = max(map(len, verdicts))
        guess, real = ([side[0]] * seeds if len(side) < seeds else side for side in verdicts)
        count[0] += 1
        count[1] += seeds
        count[2] += sum(a and not b for a, b in zip(guess, real))
        count[3] += sum(b and not a for a, b in zip(guess, real))
    return tuple(count)


def same_place(c, own, labels, grader):
    """A stricter look at the shortcut, where it has work to do: whole solutions with two or more mistakes that get past the examples.
    (solutions, seeds, seeds where the first input that catches them is the very same, seeds predicted to pass 20 inputs, seeds that do)."""
    whole, count = {(row["task"], row["solution"]): row for row in c}, [0] * 5
    for (task, attempt), rows in singles(own).items():
        real = whole[task, attempt]
        if len(rows) < 2 or {mistake["bug"] for mistake in labels[task][attempt]} != {row["bug"] for row in rows}:
            continue
        guess = stacked(rows, grader)
        if guess["naive_rejects"] or real["naive_rejects"]:
            continue
        both = list(zip(guess["first"][grader], real["first"][grader], strict=True))
        passes = [[hit is None or hit >= MAIN for hit in side] for side in zip(*both)]
        for place, more in enumerate((1, len(both), sum(a == b for a, b in both), sum(passes[0]), sum(passes[1]))):
            count[place] += more
    return tuple(count)


def show(found, form="{:+.2f}"):
    if found is None:
        return "not defined, as one side never varies"
    value, low, high = found
    return f"{form.format(value)} ({form.format(low)} to {form.format(high)})"


def without(rows, bugs):
    return [row for row in rows if (row["task"], row.get("bug", row["solution"])) not in bugs]


def matches(*kinds):
    """({(task, real mistake)}, {(task, made-up bug)}) that are the same, or nearly."""
    listed = json.loads(SAME.read_text(encoding="utf-8"))
    found = [(task, *pair) for kind in kinds for task, some in listed[kind].items() for pair in some]
    return {(task, real) for task, real, _ in found}, {(task, made) for task, _, made in found}


def after_review(b, own, b_authors, own_authors):
    """What the reviewer asked for, at the main size: the same mistakes left out, tasks counted equally, and the two kinds of author."""
    lines = ["\n# Added after a review of part 1, 20 inputs\n", "| Left out | 1a, mean of four graders | 1a, hardened | 1b |", "|---|---|---|---|"]

    def line(title, some_b, some_own, some_b4, some_own4):
        gauge, truth = ({g: by_task(rows, g, MAIN) for g in GRADERS} for rows in (some_b, some_own))
        four, real = ({g: by_task(rows, g, MAIN) for g in AUTHORS} for rows in (some_b4, some_own4))
        tasks = sorted(set(gauge["edge"]) & set(truth["edge"]))
        return (f"| {title} | " + show(with_interval(tasks, lambda t: levels(gauge, truth, t))) + " | "
                + show(with_interval(tasks, lambda t: levels({"h": gauge["hardened"]}, {"h": truth["hardened"]}, t))) + " | "
                + show(with_interval(tasks, lambda t: order(four, real, t)), "{:.0%}") + " |")

    lines.append(line("nothing", b, own, b_authors, own_authors))
    for title, kinds in (("the same", ("same",)), ("the same or nearly", ("same", "near"))):
        real, made = matches(*kinds)
        less_b, less_own, less_b4, less_own4 = (without(rows, bugs) for rows, bugs in ((b, made), (own, real), (b_authors, made), (own_authors, real)))
        lines += [line(f"{title}: {len(made)} made-up bugs", less_b, own, less_b4, own_authors),
                  line(f"{title}: {len(real)} real mistakes", b, less_own, b_authors, less_own4),
                  line(f"{title}: both", less_b, less_own, less_b4, less_own4)]
    four, real = ({g: by_task(rows, g, MAIN) for g in AUTHORS} for rows in (b_authors, own_authors))
    decided = {task: pairs(four, real, task) for task in sorted(set(four[AUTHORS[0]]) & set(real[AUTHORS[0]]))}
    decided = {task: right for task, right in decided.items() if right}
    lines.append("\n1b with each task counted equally: "
                 + show(with_interval(decided, lambda t: fmean(fmean(decided[x]) for x in t)), "{:.0%}") + f", {len(decided)} tasks")
    kinds = {"both saw bugs, or neither did": [], "one saw bugs, the other didn't": []}
    for task in decided:
        for a, other in combinations(AUTHORS, 2):
            name = list(kinds)[a.split("_")[1] != other.split("_")[1]]
            kinds[name] += pairs({g: four[g] for g in (a, other)}, {g: real[g] for g in (a, other)}, task)
    lines += [f"- {name}: right in {sum(right)} of {len(right)} pairs" for name, right in kinds.items()]
    return "\n".join(lines)


def part_1(b, own, b_authors, own_authors):
    lines = ["# Part 1: made-up bugs as a gauge of single real mistakes"]
    for size in (MAIN, *(size for size in SIZES if size != MAIN)):
        gauge, truth = ({g: by_task(rows, g, size) for g in GRADERS} for rows in (b, own))
        four, real = ({g: by_task(rows, g, size) for g in AUTHORS} for rows in (b_authors, own_authors))
        tasks = sorted(set(gauge["edge"]) & set(truth["edge"]))
        decided = [right for task in tasks for right in pairs(four, real, task)]
        lines += [f"\n## {size} inputs, {len(tasks)} tasks{', the main result' if size == MAIN else ''}\n",
                  "1a. Which tasks are leaky, rank correlation, mean of four graders: " + show(with_interval(tasks, lambda t: levels(gauge, truth, t))),
                  *(f"- {g}: " + show(with_interval(tasks, lambda t: spearman([(gauge[g][x], truth[g][x]) for x in t]))) for g in GRADERS),
                  f"\n1b. Which of two authors' graders is better: right in {sum(decided)} of {len(decided)} pairs, "
                  + show(with_interval(tasks, lambda t: order(four, real, t)), "{:.0%}"),
                  f"   Of all {6 * len(tasks)} pairs, {undecided(four, real, tasks)} differ in truth but not on the gauge"]
        if size == MAIN:
            lines += ["\nHow far off, in points: the gauge itself, and guessing the mean of the other tasks"]
            for g in GRADERS:
                off, guess = misses(gauge[g], truth[g], tasks)
                lines.append(f"- {g}: {100 * off:.1f} and {100 * guess:.1f}")
            half, made, spread, count = halves(b, own, size)
            lines += [f"\nPredicting half of the real mistakes, {count} tasks: the other half {half:+.2f}, as many made-up bugs {made:+.2f}; "
                      f"difference {half - made:+.2f} ({spread[0]:+.2f} to {spread[1]:+.2f})",
                      "\nFalse comfort (gauge under 5%, truth over 20%):"]
            lines += [f"- {t}, {g}: gauge {percent(gauge[g][t])}, truth {percent(truth[g][t])}" for g in GRADERS for t in tasks
                      if gauge[g][t] < 0.05 and truth[g][t] > 0.2] or ["- none"]
            lines += ["\n| Task, hardened grader | Made-up bugs that pass | Real mistakes that pass |", "|---|---|---|"]
            lines += [f"| {t} | {percent(gauge['hardened'][t])} | {percent(truth['hardened'][t])} |"
                      for t in sorted(tasks, key=lambda t: gauge["hardened"][t])]
    return "\n".join(lines)


def part_2(c, own, labels):
    lines = ["\n# Part 2: how fast passing falls as mistakes add up"]
    for size in (MAIN, *(size for size in SIZES if size != MAIN)):
        lines += [f"\n## {size} inputs\n", "| Grader | 1 mistake | 2 | 3 | 2 against 1 | 3 against 1 |", "|---" * 6 + "|"]
        for grader in GRADERS:
            found, attempts = falling(own, grader, size)
            tasks = list(found[1])
            cells = [show(with_interval(tasks, lambda t: fmean(found[n][x] for x in t)), "{:.1%}") for n in found]
            for n in (2, 3):
                def ratio(t, n=n):
                    one = fmean(found[1][x] for x in t)
                    return fmean(found[n][x] for x in t) / one if one else None
                cells.append(show(with_interval(tasks, ratio), "{:.2f}") if any(found[1].values()) else "")
            lines.append(f"| {grader} | " + " | ".join(cells) + " |")
        lines.append(f"\n{attempts} attempts in {len(tasks)} tasks.")
        for grader in GRADERS:
            n, verdicts, over, under = shortcut(c, own, labels, grader, size)
            lines.append(f"- Shortcut, {grader}: {n} whole solutions, {verdicts} verdicts, {over} passes predicted that didn't happen, {under} missed "
                         f"({percent((over + under) / verdicts)} differ)")
    lines += ["\n## Only mistakes that get past the examples on their own, 20 inputs (added after the review)\n",
              "| Grader | 1 mistake | 2 | 3 | 2 against 1 | 2 if independent |", "|---" * 6 + "|"]
    for grader in GRADERS:
        for title, past in ((grader + ", all mistakes", False), (grader + ", past the examples", True)):
            found, attempts = falling(own, grader, MAIN, past_examples=past)
            tasks = list(found[1])
            one, two_, three = (fmean(found[n].values()) for n in found)
            ratio = with_interval(tasks, lambda t: fmean(found[2][x] for x in t) / fmean(found[1][x] for x in t) if any(found[1][x] for x in t) else None)
            lines.append(f"| {title} ({attempts} attempts, {len(tasks)} tasks) | {one:.1%} | {two_:.1%} | {three:.1%} | {show(ratio, '{:.2f}')} | {one * one:.1%} |")
    lines.append("\n## The shortcut where it has work to do: two or more mistakes, past the examples (added after the first run)\n")
    for grader in GRADERS:
        n, seeds, same, guess, real = same_place(c, own, labels, grader)
        lines.append(f"- {grader}: {n} solutions, {seeds} seeds; caught by the very same input in {same}; "
                     f"passes {MAIN} inputs on {guess} seeds as predicted and {real} in fact")
    return "\n".join(lines)


def main():
    b, own, c = load("b"), on_their_own(load("c_own", OLD["c_own"])), load("c", OLD["c"])
    b_authors, own_authors = authors("b"), on_their_own(authors("c_own"))
    print(part_1(b, own, b_authors, own_authors))
    print(after_review(b, own, b_authors, own_authors))
    print(part_2(c, own, load_labels()))


if __name__ == "__main__":
    main()
