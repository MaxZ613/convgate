"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at closed days, due dates or the grace limit, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

KINDS = ("book", "film", "game")
MEMBERS = ("ana", "ben", "cleo", "dan", "eva", "finn", "gina", "hugo")


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = date(2024, 1, 1) + timedelta(days=rng.randint(0, 700))
    today = first + timedelta(days=rng.randint(30, 120))
    exceptions = rng.sample(range((today - first).days + 1), 6)
    return {
        "today": today.isoformat(),
        "grace": rng.randint(0, 5),
        "closed_weekdays": rng.sample(range(1, 8), rng.randint(0, 3)),
        "closed_dates": [_day(first, n) for n in exceptions[: rng.randint(0, 4)]],
        "open_dates": [_day(first, n) for n in exceptions[4: 4 + rng.randint(0, 2)]],
        "kinds": {
            kind: {"days": rng.randint(5, 30), "renewal_days": rng.randint(5, 30), "max_renewals": rng.randint(0, 4)}
            for kind in KINDS
        },
        "loans": [_loan(rng, first, (today - first).days) for _ in range(rng.randint(0, 15))],
    }


def _day(first, n):
    return (first + timedelta(days=n)).isoformat()


def _loan(rng, first, last):
    borrowed = rng.randint(0, last)
    returned = rng.randint(borrowed, last) if rng.random() < 0.7 else None
    possible = range(borrowed + 1, last + 1 if returned is None else returned)
    requests = rng.sample(possible, min(len(possible), rng.randint(0, 4)))
    return {
        "member": rng.choice(MEMBERS),
        "kind": rng.choice(KINDS),
        "borrowed": _day(first, borrowed),
        "requests": [_day(first, n) for n in requests],
        "reserved": _day(first, rng.randint(borrowed, last)) if rng.random() < 0.3 else None,
        "returned": None if returned is None else _day(first, returned),
    }
