"""How many new tasks would settle whether newer models' wrong solutions pass the hardened grader more often?

python -m convgate.how_many        simulated from the per-task differences of convgate.stronger_score; no new data, no model calls; needs numpy

A new task's difference is drawn from the ones seen, under three guesses about how common tasks like the two largest are. "Settled" asks for
both rules: the 95 % interval from resampling tasks excludes 0 on the high side, and the sign flip over tasks gives p < 0.05.
"""
from concurrent.futures import ProcessPoolExecutor

import numpy as np

from convgate.stronger import GO_ON
from convgate.stronger_score import MAIN, OUT, old_rows, rows_of, shared
from convgate.tables import by_task, load

COMPARABLE = (14, 20, 30, 40, 60, 80, 120)
TASKS_WRITTEN = 24  # of these, 14 and 15 could be compared
RUNS, DRAWS = 1000, 1000
GUESSES = {"as often as seen": 1.0, "half as often": 0.5, "never": 0.0}  # how common tasks like the two largest are


def odds(gaps, share):
    """The chance of drawing each seen difference, with the two largest made rarer."""
    weights = np.ones(len(gaps))
    weights[np.argsort(-np.abs(gaps))[:2]] = share
    return weights / weights.sum()


def verdicts(sample, rng):
    """(interval above 0, sign flip p < 0.05) for one simulated set of tasks."""
    n = len(sample)
    low = np.quantile(sample[rng.integers(n, size=(DRAWS, n))].mean(axis=1), 0.025)
    flips = np.abs((rng.choice((-1.0, 1.0), size=(DRAWS, n)) * sample).mean(axis=1))
    return low > 0, sample.mean() > 0 and (flips >= abs(sample.mean()) - 1e-12).mean() < 0.05


def settled(gaps, n, share, rng, known=(), runs=RUNS, no_effect=False):
    """Shares of the simulated studies with n new comparable tasks in which the interval, and both rules, say yes."""
    hits = np.zeros(2)
    for _ in range(runs):
        new = rng.choice(gaps, size=n, p=odds(gaps, share))
        if no_effect:
            new = new * rng.choice((-1.0, 1.0), size=n)
        interval, flip = verdicts(np.concatenate([new, known]), rng)
        hits += interval, interval and flip
    return hits / runs


def report(model):
    rate, before = (by_task(side, *MAIN) for side in shared(rows_of(model, load("wrong", OUT)), old_rows()))
    gaps = np.array([rate[task] - before[task] for task in sorted(rate)])
    rng = np.random.default_rng(0)
    lines = [f"## {model}: {len(gaps)} of {TASKS_WRITTEN} tasks could be compared\n",
             "Chance of settling it, both rules (the interval alone in brackets)\n",
             "| Tasks like the two largest turn up | True difference | Tasks | " + " | ".join(f"{n}" for n in COMPARABLE) + " |",
             "|---" * (len(COMPARABLE) + 3) + "|"]
    for name, share in GUESSES.items():
        for label, known in (("new alone", ()), ("new and old", gaps)):
            cells = [settled(gaps, n, share, rng, known) for n in COMPARABLE]
            lines.append(f"| {name} | {100 * odds(gaps, share) @ gaps:+.1f} points | {label} | "
                         + " | ".join(f"{both:.0%} ({interval:.0%})" for interval, both in cells) + " |")
    cells = [settled(gaps, n, 1.0, rng, no_effect=True) for n in COMPARABLE]
    lines.append("| false alarms, if there were no difference | 0 | new alone | "
                 + " | ".join(f"{both:.1%} ({interval:.1%})" for interval, both in cells) + " |")
    lines.append("\nTo write, at the same share of comparable tasks: "
                 + ", ".join(f"{n} -> {round(n * TASKS_WRITTEN / len(gaps))}" for n in COMPARABLE) + "\n")
    return "\n".join(lines)


def main():
    with ProcessPoolExecutor(len(GO_ON)) as pool:
        print("\n".join(pool.map(report, GO_ON)))


if __name__ == "__main__":
    main()
