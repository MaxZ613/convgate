"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at equal versions, limits that hit a release or exact waits, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta

STAGES = ["preview", "beta", "rc", "fix"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    today = date(2020, 1, 1) + timedelta(days=rng.randint(0, 2000))
    builds = rng.sample(range(1, 1000), rng.randint(0, 30))  # all different, so equal versions never share one
    return {
        "releases": [_release(rng, today, build) for build in builds],
        "limits": [_limit(rng) for _ in range(rng.randint(0, 3))],
        "current": _version(rng) if rng.random() < 0.7 else None,
        "today": today.isoformat(),
        "wait": rng.randint(0, 60),
    }


def _number(rng):
    return ".".join([str(rng.randint(0, 4)), *(str(rng.randint(0, 12)) for _ in range(rng.randint(0, 2)))])


def _version(rng):
    if rng.random() < 0.7:
        return _number(rng)
    return f"{_number(rng)}-{rng.choice(STAGES)}{rng.choice(['', rng.randint(1, 5)])}"


def _release(rng, today, build):
    return {
        "version": _version(rng),
        "build": build,
        "released": (today - timedelta(days=rng.randint(0, 400))).isoformat(),
        "withdrawn": rng.random() < 0.1,
    }


def _limit(rng):
    kind = rng.choice(["from", "below", "upto", "not"])
    return {"kind": kind, "version": _number(rng) if kind == "upto" else _version(rng)}
