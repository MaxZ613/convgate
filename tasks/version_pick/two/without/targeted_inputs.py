"""Targeted inputs: few version numbers, close to each other and to the limits, `current` and the wait."""
from datetime import date, timedelta

UNFINISHED = ["preview", "beta", "rc"]
RANK = {"preview": 0, "beta": 1, "rc": 2, "": 3, "fix": 4}
LINES = [(1, 2, 3), (0, 1, 2), (9, 10, 11), (2, 10, 11), (3, 20, 100), (99, 100, 101)]
PARTS = [(0, 1, 2), (0, 2, 10), (0, 9, 10), (1, 9, 11), (0, 5, 12), (0, 99, 100)]


def generate(rng):
    """One input. `rng` is a random.Random."""
    numbers = _numbers(rng)
    opened = rng.choice(numbers[: len(numbers) // 2 + 1]) if rng.random() < 0.6 else None
    versions = _versions(rng, numbers, opened)
    limits = _limits(rng, numbers, opened, versions)
    current = _current(rng, numbers, versions)
    today = _today(rng)
    wait = rng.choice([0, 1, 7, 14, 30, 60, rng.randint(2, 365)])
    releases, used = [], set()
    top = rng.choice([40, 200, 10_000])
    for version in versions:
        build = rng.randint(1, top)
        while (version, build) in used:
            build = rng.randint(1, 10_000)
        used.add((version, build))
        installed = current is not None and version == current
        releases.append({
            "version": _write(rng, version),
            "build": build,
            "released": (today - timedelta(days=_age(rng, wait))).isoformat(),
            "withdrawn": rng.random() < (0.45 if installed else 0.12),
        })
    rng.shuffle(releases)
    return {
        "releases": releases,
        "limits": limits,
        "current": None if current is None else _write(rng, current),
        "today": today.isoformat(),
        "wait": wait,
    }


def _numbers(rng):
    """Some numbers in three lines, lowest first, each as four parts."""
    low, middle, high = rng.choice(LINES)
    minor, patch = rng.choice(PARTS), rng.choice(PARTS)
    found = {(middle, 0, 0, 0), (middle, minor[1], 0, 0), (middle, minor[2], 0, 0)}
    for line in (low, middle, middle, high):
        found.add((line, rng.choice(minor), rng.choice(patch), 0))
        found.add((line, rng.choice(minor), 0, rng.choice([0, 0, 0, 1, 10])))
    return sorted(found)


def _versions(rng, numbers, opened):
    """Versions as (four parts, stage, counter); some occur more than once."""
    kind = rng.random()
    size = rng.randint(0, 4) if kind < 0.04 else rng.randint(40, 80) if kind > 0.96 else rng.randint(9, 20)
    versions = []
    while len(versions) < size:
        if versions and rng.random() < 0.2:
            versions.append(rng.choice(versions))
        elif opened and rng.random() < 0.3:
            versions.append((opened, *_stage(rng, UNFINISHED)))
        else:
            stages = ["", "", "", "", "", "fix", "fix", rng.choice(UNFINISHED)]
            versions.append((rng.choice(numbers), *_stage(rng, stages)))
    return versions


def _stage(rng, stages):
    stage = rng.choice(stages)
    return stage, rng.choice([1, 1, 2, 3, 9, 10, 12]) if stage else 1


def _limits(rng, numbers, opened, versions):
    limits = []

    def add(kind, version):
        limits.append({"kind": kind, "version": _write(rng, version)})

    if opened:
        add("from", (opened, rng.choice(["preview", "beta", "beta", "rc"]), rng.choice([1, 1, 2])))
        if rng.random() < 0.2:
            add("below", (opened, "", 1) if rng.random() < 0.4 else (opened, *_stage(rng, ["rc", "fix"])))
    lower, upper = numbers[: len(numbers) // 3 + 1], numbers[len(numbers) // 2 :]
    if rng.random() < 0.35:
        add("from", (rng.choice(lower), *_stage(rng, ["", "", "fix", rng.choice(UNFINISHED)])))
    if rng.random() < 0.3:
        add("below", (rng.choice(upper), *_stage(rng, ["", "", "fix", rng.choice(UNFINISHED)])))
    if rng.random() < 0.3:
        number, written = rng.choice(upper), rng.choice([1, 2, 2, 3, 4])
        limits.append({"kind": "upto", "version": ".".join(map(str, number[:written]))})
    for _ in range(rng.choice([0, 0, 1, 2])):
        if versions:
            add("not", rng.choice(versions))
    rng.shuffle(limits)
    return limits


def _current(rng, numbers, versions):
    kind = rng.random()
    if kind < 0.3:
        return None
    if kind < 0.8 and versions:
        return min(rng.choices(versions, k=2), key=lambda version: (version[0], RANK[version[1]], version[2]))
    return rng.choice(numbers), *_stage(rng, ["", "fix", rng.choice(UNFINISHED)])


def _today(rng):
    year = rng.randint(2003, 2099)
    if rng.random() < 0.4:
        year = year // 4 * 4 if year >= 2004 else 2004
        return date(year, *rng.choice([(1, 1), (1, 31), (2, 29), (3, 1), (3, 31), (12, 31)]))
    return date(year, 1, 1) + timedelta(days=rng.randint(0, 364))


def _age(rng, wait):
    kind = rng.random()
    if kind < 0.12:
        return wait
    if kind < 0.27:
        return wait + 1
    if kind < 0.4:
        return rng.randint(0, wait)
    return wait + rng.randint(2, 300)


def _write(rng, version):
    """One of the ways to write a version."""
    number, stage, counter = version
    least = max([1, *(i + 1 for i in range(4) if number[i])])
    text = ".".join(map(str, number[: rng.choice([least, least, rng.randint(least, 4)])]))
    if not stage:
        return text
    return f"{text}-{stage}{'' if counter == 1 and rng.random() < 0.6 else counter}"
