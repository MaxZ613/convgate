"""Inputs aimed at the rules of spec.md: few numbers in many spellings and stages, limits and `current` close to releases, exact waits."""
from datetime import date, timedelta

RANKS = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
FIRST_DAY = date(2000, 1, 1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    numbers = _numbers(rng)
    size = rng.choice([4, 8, 10, 12, 12, 14, 16, 16, 20, 30])
    if rng.random() < 0.03:
        size = rng.choice([0, 1, 60])
    wanted = [(rng.choice(numbers), *_stage(rng)) for _ in range(size)]
    ladder = sorted(wanted or [(numbers[0], "", 1)], key=_order)

    limits = _limits(rng, ladder, numbers)
    current = None
    if rng.random() < 0.7:
        current = ladder[int(len(ladder) * rng.random() * 0.7)]
        if rng.random() < 0.25:
            current = (current[0], *_stage(rng))
    # Some unfinished versions whose number a `from` limit names, and more releases that equal `current` or a limit.
    named = [version for kind, version in limits if kind == "from" and version[1] in ("preview", "beta", "rc")]
    for i in range(len(wanted)):
        chance = rng.random()
        if named and chance < 0.2:
            wanted[i] = (rng.choice(named)[0], *_stage(rng, 0.8))
        elif current and chance < 0.32:
            wanted[i] = current
        elif limits and chance < 0.42:
            wanted[i] = rng.choice(limits)[1]

    wait = rng.choice([0, 1, 2, 7, 14, 28, 30, 31, 60, 90, 365, rng.randint(0, 365)])
    today = _today(rng)
    releases, seen = [], set()
    top = rng.choice([12, 120, 1200, 10_000])
    for version in wanted:
        build = rng.randint(1, max(top, 2 * size))
        while (_order(version), build) in seen:
            build = rng.randint(1, 10_000)
        seen.add((_order(version), build))
        withdrawn = rng.random() < (0.5 if version == current else 0.12)
        age = wait + rng.choice([0, 1, 1, 1, 1, 2, 30, 400]) if rng.random() < 0.88 else rng.randint(0, wait)
        released = max(FIRST_DAY, today - timedelta(days=age))
        releases.append({"version": _spell(rng, version), "build": build, "released": released.isoformat(),
                         "withdrawn": withdrawn})
    rng.shuffle(limits)
    del limits[10:]
    return {
        "releases": releases,
        "limits": [{"kind": kind, "version": _cut(rng, version) if kind == "upto" else _spell(rng, version)}
                   for kind, version in limits],
        "current": _spell(rng, current) if current else None,
        "today": today.isoformat(),
        "wait": wait,
    }


def _numbers(rng):
    """A handful of numbers in two to four lines, many of them neighbours."""
    lines = rng.sample(rng.choice([[0, 1, 2, 3], [1, 2, 9, 10], [8, 9, 10, 11], [2, 3, 10, 20], [9, 99, 100, 999]]),
                       rng.randint(2, 4))
    parts = rng.choice([[0, 0, 1, 2], [0, 2, 9, 10], [0, 1, 10, 100], [0, 9, 10, 999]])
    found = [(line, 0, 0, 0) for line in lines if rng.random() < 0.6]
    for _ in range(rng.randint(3, 6)):
        depth = rng.choice([1, 1, 2, 2, 3])
        found.append((rng.choice(lines), *(rng.choice(parts) for _ in range(depth)), *[0] * (3 - depth)))
    return found


def _stage(rng, unfinished=0.35):
    chance = rng.random()
    counter = rng.choice([1, 1, 1, 2, 2, 3, 9, 10, 11, 99])
    if chance < unfinished:
        return rng.choice(["preview", "beta", "rc"]), counter
    if chance < unfinished + (1 - unfinished) * 0.3:
        return "fix", counter
    return "", 1


def _limits(rng, ladder, numbers):
    """(kind, version) pairs that mostly leave a good part of the releases."""
    def at(low, high):
        return ladder[min(len(ladder) - 1, int(len(ladder) * rng.uniform(low, high)))]

    limits = []
    for _ in range(rng.choice([0, 1, 1, 1, 1, 2])):
        version = at(0, 0.3)
        if rng.random() < 0.55:
            version = (version[0], rng.choice(["preview", "beta", "beta", "rc"]), rng.choice([1, 1, 2, 9]))
        limits.append(("from", version))
    for _ in range(rng.choice([0, 0, 1, 1, 2])):
        number, stage, counter = at(0.75, 1)
        limits.append(("below", (number, "", 1) if rng.random() < 0.5 else (number, stage, counter)))
        if rng.random() < 0.3:  # the same number named by a `from` limit too
            limits.append(("from", (number if rng.random() < 0.3 else at(0, 0.3)[0], "beta", 1)))
    for _ in range(rng.choice([0, 0, 0, 1, 1, 2])):
        limits.append(("upto", (at(0.75, 1)[0], "", 1)))
    for _ in range(rng.choice([0, 0, 1, 1, 2, 3])):
        number, stage, counter = rng.choice(ladder)
        limits.append(("not", (number, stage, counter) if rng.random() < 0.7 else (number, *_stage(rng))))
    return limits


def _order(version):
    number, stage, counter = version
    return number, RANKS[stage], counter


def _today(rng):
    if rng.random() < 0.5:
        return date(rng.choice([2004, 2023, 2024, 2025, 2028]), rng.choice([1, 3, 3, 5, 12]), rng.randint(1, 31))
    return date(2002, 1, 1) + timedelta(days=rng.randint(0, 35_000))


def _spell(rng, version):
    """One of the ways to write a version."""
    number, stage, counter = version
    needed = max([i + 1 for i in range(4) if number[i]] or [1])
    text = ".".join(map(str, number[:rng.choice([needed, rng.randint(needed, 4)])]))
    if stage:
        text += f"-{stage}" + ("" if counter == 1 and rng.random() < 0.6 else str(counter))
    return text


def _cut(rng, version):
    """The first few parts of the number."""
    return ".".join(map(str, version[0][:rng.choice([1, 2, 2, 3, 4])]))
