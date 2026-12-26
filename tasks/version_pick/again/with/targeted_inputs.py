"""Inputs aimed at the rules of spec.md: few numbers in many spellings and stages, limits that touch them, waits hit to the day."""
from datetime import date, timedelta

STAGES = ["preview", "beta", "rc", "", "fix"]
FIRST = date(2000, 1, 1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    numbers = _numbers(rng)
    today = _today(rng)
    wait = rng.choice([0, 1, 7, 14, 30, 31, 60, 90, 365, rng.randint(0, 365), rng.randint(2, 40)])
    size = rng.choices([rng.randint(0, 3), rng.randint(9, 16), rng.randint(17, 24), rng.randint(40, 70)], [4, 60, 32, 4])[0]

    focus = rng.choice(numbers[:3])  # its unfinished versions are often let in
    limits = _limits(rng, numbers, focus)
    versions = []
    for _ in range(size):
        roll = rng.random()
        if versions and roll < 0.2:
            versions.append(rng.choice(versions))
        elif roll < 0.5:
            versions.append((focus, *_stage(rng, 0.2)))
        elif limits and roll < 0.62:
            versions.append(rng.choice(limits)[1:3] + (rng.choice([1, 1, 2]),))
        else:
            versions.append((rng.choice(numbers), *_stage(rng, 0.5)))
    versions = [(number, stage, counter if stage else 1) for number, stage, counter in versions]

    current = None
    if rng.random() < 0.7:
        if versions and rng.random() < 0.75:
            current = rng.choice(sorted(versions)[: 1 + len(versions) * 2 // 3])
        else:
            current = (rng.choice(numbers), *_stage(rng, 0.5))

    top = rng.choice([30, 120, 1200, 10000])
    top = max(top, size)
    builds = rng.sample(range(1, top + 1), size)
    releases = []
    for version, build in zip(versions, builds):
        gone = 0.5 if version == current else 0.12
        releases.append({
            "version": _write(rng, *version),
            "build": build,
            "released": max(FIRST, today - timedelta(days=_age(rng, wait, version[1]))).isoformat(),
            "withdrawn": rng.random() < gone,
        })
    return {
        "releases": releases,
        "limits": [{"kind": kind, "version": _write(rng, number, stage, counter) if kind != "upto" else _cut(number, counter)}
                   for kind, number, stage, counter in limits],
        "current": None if current is None else _write(rng, *current),
        "today": today.isoformat(),
        "wait": wait,
    }


def _numbers(rng):
    """Five to eight numbers of four parts, lowest first, in two to four neighbouring lines."""
    line = rng.choice([0, 1, 2, 8, 9, 9, 98, 99, rng.randint(0, 990)])
    lines = [line, line, line + 1, line + 1, line + rng.choice([2, 3, 9])]
    small = [0, 0, 1, 2, 9, 10, 11, rng.choice([99, 100, 101, 999])]
    numbers = {(line, 0, 0, 0)}
    for _ in range(rng.randint(4, 7)):
        if rng.random() < 0.4:  # close to one that is there: one part changed
            parts = list(rng.choice(sorted(numbers)))
            parts[rng.choice([1, 1, 2, 2, 3])] = rng.choice(small)
        else:
            parts = [rng.choice(lines), rng.choice(small), rng.choice([0, 0, rng.choice(small)]), 0]
        numbers.add(tuple(parts))
    return sorted(numbers)


def _stage(rng, plain):
    if rng.random() < plain:
        return "", 1
    return rng.choice(["preview", "beta", "beta", "rc", "rc", "fix", "fix"]), rng.choice([1, 1, 2, 3, 9, 10, 11])


def _limits(rng, numbers, focus):
    """(kind, number, stage, counter); for `upto` the last is how many parts are written."""
    unfinished = rng.choice(["preview", "preview", "beta", "beta", "rc"]), rng.choice([1, 1, 2])
    shape = rng.random()
    limits = []
    if shape < 0.10:
        limits = [("from", focus, *unfinished), ("below", focus, "", 1)]
    elif shape < 0.24:
        limits = [("from", focus, "preview", rng.choice([1, 1, 2])),
                  ("below", focus, rng.choice(["rc", "rc", "fix"]), rng.choice([2, 3, 10]))]
    elif shape < 0.70:
        limits = [("from", focus, *unfinished)]
    elif shape < 0.82:
        limits = [("from", rng.choice(numbers[:3]), *_stage(rng, 0.8))]
    if limits and rng.random() < 0.3:
        limits.append(("from", numbers[0], *_stage(rng, 0.5)))
    if shape >= 0.24:
        if rng.random() < 0.25:
            limits.append(("below", rng.choice(numbers[-3:]), *_stage(rng, 0.6)))
        if rng.random() < 0.3:
            limits.append(("upto", rng.choice(numbers[-4:]), "", rng.choice([1, 1, 2, 2, 3, 4])))
    for _ in range(rng.choice([0, 0, 1, 1, 2])):
        limits.append(("not", rng.choice([focus, rng.choice(numbers)]), *_stage(rng, 0.4)))
    rng.shuffle(limits)
    return limits


def _today(rng):
    year = rng.randint(2002, 2099)
    if rng.random() < 0.3:
        return date(year, rng.choice([1, 3, 3, 4, 11]), rng.randint(1, 12))
    return date(year, 1, 1) + timedelta(days=rng.randint(0, 364))


def _age(rng, wait, stage):
    if stage == "fix" and rng.random() < 0.6:
        return rng.randint(0, wait)
    return rng.choices([wait, wait + 1, rng.randint(0, wait), wait + rng.randint(2, 300)], [12, 28, 8, 52])[0]


def _write(rng, number, stage, counter):
    """One of the ways to write a version."""
    least = max([1] + [i + 1 for i in range(4) if number[i]])
    text = _cut(number, rng.choice([least, least, max(least, 2), rng.randint(least, 4)]))
    if not stage:
        return text
    return f"{text}-{stage}{'' if counter == 1 and rng.random() < 0.5 else counter}"


def _cut(number, length):
    return ".".join(map(str, number[:length]))
