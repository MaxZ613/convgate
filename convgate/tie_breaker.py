"""docs/tie-breaker-plan.md: when two answers differ, does a third one, or the hardened tests, pick the right one?

python -m convgate.tie_breaker        the results, from the lines that convgate.second_answer saved; runs nothing

A draw is (first, second, third). Two that agree: the first is kept. Otherwise the one that the third agrees with, if that is exactly one.
Seeds are bits of a number: bit n of `agree(a, b)` is set if a and b agree on seed n.
"""
import sys
from itertools import permutations, product
from statistics import fmean

from convgate.measure import SIZES
from convgate.second_answer import MAIN, OUT, SIZE, Checks, read, real_answers, saved_scores, without
from convgate.stronger_score import detected, sign_flip
from convgate.tables import cell, contrast

RESULTS = ("right", "wrong", "nothing")
OLDER = "Haiku 4.5"
SUSPECT = "shift_pay"  # named by the plan


def bits(places, size):
    return sum(1 << n for n, place in enumerate(places) if place is None or place >= size)


class Votes:
    def __init__(self, lines, wrong):
        self.checks, self.lines, self.wrong, self.known = Checks(lines, wrong), lines, wrong, {}
        self.tasks = sorted({key[0] for key in lines})
        self.seeds = len(next(iter(lines.values()))["errors"])

    def agree(self, one, other, size):
        """The seeds on which the two agree. One that fails the examples agrees with nothing."""
        key = (frozenset((one, other)), size)
        if key not in self.known:
            refused = self.lines[one]["naive_rejects"] or self.lines[other]["naive_rejects"]
            self.known[key] = 0 if refused else bits(self.checks.places(one, other), size)
        return self.known[key]

    def accepted(self, one, size):
        """The seeds on which the examples and the hardened tests accept it."""
        return 0 if self.lines[one]["naive_rejects"] else bits(self.lines[one]["hardened"], size)

    def draws(self, task, way, models=MAIN):
        """Every draw of this kind, each as likely as the others. `way`: "one model" (each of `models`), or one that needs both main models:
        "mixed", "two and one" (the third from the other model), "older third"; or "pair", "same pair" for the first two alone."""
        answers = {model: [key for key in self.lines if key[:2] == (task, model)] for model in (*MAIN, OLDER)}
        mine, others = (answers[model] for model in MAIN)
        crossed = [pair for one, other in product(mine, others) for pair in ((one, other), (other, one))]
        twice = [(pair, model) for model in models for pair in permutations(answers[model], 2)]
        if way == "one model":
            return [draw for model in models for draw in permutations(answers[model], 3)]
        if way == "mixed":
            return [(*pair, third) for pair in crossed for third in mine + others if third not in pair]
        if way == "two and one":
            return [(*pair, third) for pair, model in twice for third in (others if model == MAIN[0] else mine)]
        if way == "older third":
            return [(*pair, third) for pair in crossed for third in answers[OLDER]]
        return {"pair": crossed, "same pair": [pair for pair, _ in twice]}[way]

    def outcome(self, draw, size, tests=False):
        """(seeds on which the first is kept, on which the second is kept, on which the first two differ)"""
        first, second, *third = draw
        together, every = self.agree(first, second, size), (1 << self.seeds) - 1
        apart = every & ~together
        if tests:
            a, b = self.accepted(first, size), self.accepted(second, size)
        elif third:
            a, b = self.agree(first, third[0], size), self.agree(second, third[0], size)
        else:
            a = b = 0
        return together | apart & a & ~b, apart & b & ~a, apart

    def shares(self, way, size=SIZE, tests=False, models=MAIN, only=None):
        """{"right" | "wrong" | "nothing" | "asked": {task: share of draws and seeds}}; "asked" is the mean number of answers.
        `only`: count just the seeds on which the first two differ, and of them "all" draws, or those in which so many (0, 1) of the two are right.
        A task without any is left out."""
        found = {name: {} for name in (*RESULTS, "asked")}
        for task in self.tasks:
            right = wrong = differ = counted = 0
            for draw in self.draws(task, way, models):
                good = [not self.wrong[key] for key in draw[:2]]
                if only not in (None, "all") and sum(good) != only:
                    continue
                first, second, apart = self.outcome(draw, size, tests)
                if only is not None:
                    first &= apart
                for kept, is_right in zip((first, second), good):
                    right, wrong = right + is_right * kept.bit_count(), wrong + (not is_right) * kept.bit_count()
                differ += apart.bit_count()
                counted += self.seeds if only is None else apart.bit_count()
            if counted:
                thirds = 0 if tests or way.endswith("pair") else differ / counted
                for name, share in zip(found, (right / counted, wrong / counted, 1 - (right + wrong) / counted, 2 + thirds)):
                    found[name][task] = share
        return found

    def alone(self, models=MAIN):
        """One answer, kept if it passes the examples."""
        found = {name: {} for name in (*RESULTS, "asked")}
        for task in self.tasks:
            mine = [key for key in self.lines if key[0] == task and key[1] in models]
            kept = [key for key in mine if not self.lines[key]["naive_rejects"]]
            wrong = sum(self.wrong[key] for key in kept) / len(mine)
            for name, share in zip(found, (len(kept) / len(mine) - wrong, wrong, 1 - len(kept) / len(mine), 1)):
                found[name][task] = share
        return found


def row(title, found):
    sure = fmean(found["right"].values()) + fmean(found["wrong"].values())
    share = f"{fmean(found['wrong'].values()) / sure:.1%}" if sure else "none kept"
    return f"| {title} | {' | '.join(cell(found[name]) for name in RESULTS)} | {share} | {fmean(found['asked'].values()):.2f} |"


def verdict(one, other):
    """The plan's words for a difference, and which single tasks it needs."""
    interval, p = bool(detected(one, other)), sign_flip([one[task] - other[task] for task in one])
    needs = [task for task in one if interval and not detected(without(one, task), without(other, task))]
    needs.sort(key=lambda task: task != SUSPECT)
    why = (["the sign flip disagrees"] if interval != (p < 0.05) else []) + ([f"not detected without {' or without '.join(needs)}"] if needs else [])
    return f"{'detected' if interval else 'not detected'}{', fragile: ' + '; '.join(why) if why else ''} (sign flip p = {p:.3f})"


def compare(title, one, other):
    return [f"- {title}, {name} kept: {contrast(one[name], other[name])}; {verdict(one[name], other[name])}" for name in ("wrong", "right")]


HEAD = ["| Way | Right kept | Wrong kept | Nothing kept | Wrong among the kept | Answers asked for |", "|---|---|---|---|---|---|"]


def report(votes):
    single, mixed = votes.shares("one model"), votes.shares("mixed")
    pair, tests = votes.shares("pair"), votes.shares("pair", tests=True)
    text = [f"{len(votes.tasks)} tasks, {SIZE} inputs, {votes.seeds} seeds. Shares are averaged over draws, then tasks; intervals resample tasks.\n",
            "## 1. Two different models disagree: what then?\n", "| The first two | Settled by | Tasks | Right kept | Wrong kept | Nothing kept |",
            "|---|---|---|---|---|---|"]
    for title, only in (("any that differ", "all"), ("one of them right (not in the plan)", 1), ("both wrong (not in the plan)", 0)):
        for by, way, use in (("a third answer", "mixed", False), ("the tests", "pair", True)):
            found = votes.shares(way, tests=use, only=only)
            text.append(f"| {title} | {by} | {len(found['right'])} | {' | '.join(cell(found[name]) for name in RESULTS)} |")
    text += ["\n## 2. Mixed or one model\n", *HEAD, row("one answer alone", votes.alone()), row("two, one model", votes.shares("same pair")),
             row("two, different models", pair), row("three, one model", single), row("three, mixed", mixed),
             row("two different models, then the tests", tests), "", *compare("**Main:** mixed minus one model", mixed, single)]
    text += compare("Mixed minus one answer alone", mixed, votes.alone())
    text += ["\n## 3. A third answer or the tests, for two different models\n", *compare("third answer minus tests", mixed, tests)]
    text += ["\n## 4. Beside them\n", *HEAD]
    for model in MAIN:
        text += [row(f"{model} alone", votes.alone((model,))), row(f"three from {model}", votes.shares("one model", models=(model,)))]
    text += [row("two from one model, third from the other", votes.shares("two and one")), row(f"two different models, third from {OLDER}", votes.shares("older third"))]
    for size in SIZES:
        ways = {"three, one model": votes.shares("one model", size), "three, mixed": votes.shares("mixed", size),
                "two different models, then the tests": votes.shares("pair", size, tests=True)}
        text += [row(f"{size} inputs: {way}", found) for way, found in ways.items()]
    text += ["\n| Task | One model: right | wrong | Mixed: right | wrong | Tests: right | wrong |", "|---|---|---|---|---|---|---|"]
    text += [f"| {task} | " + " | ".join(f"{found[name][task]:.1%}" for found in (single, mixed, tests) for name in ("right", "wrong")) + " |" for task in votes.tasks]
    return "\n".join(text)


def main():
    answers = real_answers()
    lines = read(answers, OUT, saved_scores(False))
    sys.stdout.reconfigure(encoding="utf-8")
    print(report(Votes(lines, {key: wrong for key, (_, wrong) in answers.items()})))


if __name__ == "__main__":
    main()
