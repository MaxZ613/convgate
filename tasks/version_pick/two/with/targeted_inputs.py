"""Inputs for version_pick."""
from datetime import date, timedelta

STAGES = ["preview", "beta", "rc", "", "fix"]
UNFINISHED = STAGES[:3]
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def _write(rng, version):
    """One of the ways to write (four parts, stage, counter)."""
    number, stage, counter = version
    least = max([i + 1 for i in range(4) if number[i]], default=1)
    length = least if rng.random() < 0.4 else rng.randint(least, 4)
    text = ".".join(map(str, number[:length]))
    if not stage:
        return text
    return f"{text}-{stage}{'' if counter == 1 and rng.random() < 0.6 else counter}"


def _rank(version):
    return version[0], STAGES.index(version[1]), version[2]


def _staged(rng, number, stages):
    stage = rng.choice(stages)
    return number, stage, rng.choice([1, 1, 2, 3, 9, 10, 11]) if stage else 1


def _numbers(rng, large):
    """Numbers that lie close together, in a few lines."""
    start = rng.choice([0, 1, 1, 2, 8, 9, 9, 98, 99, 996])
    lines = [start, start + 1] + ([start + rng.choice([2, 3])] if rng.random() < 0.6 else [])
    numbers = set()
    for line in lines:
        minor = rng.choice([0, 1, 2, 9])
        for _ in range(rng.randint(5, 9) if large else rng.randint(1, 2)):
            numbers.add((line, rng.choice([minor, minor + 1, 10, 0]), rng.choice([0, 0, 0, 1, 9, 10]),
                         rng.choice([0, 0, 0, 0, 1, 10])))
    for number in rng.sample(sorted(numbers), min(2, len(numbers))):
        parts = list(number)
        place = rng.randint(1, 3)
        parts[place] += rng.choice([1, 1, 8])
        numbers.add(tuple(parts))
    return sorted(numbers)


def _limits(rng, numbers, special, known):
    half = len(numbers) // 2
    limits = []

    def add(kind, version):
        limits.append({"kind": kind, "version": _write(rng, version)})

    def add_upto(number):
        length = rng.choice([1, 1, 2, 2, 3, 4])
        limits.append({"kind": "upto", "version": ".".join(map(str, number[:length]))})

    shape = rng.random()
    window = shape < 0.36
    if shape < 0.8:
        add("from", (special, rng.choice(["preview", "beta", "beta", "rc"]), rng.choice([1, 1, 2, 3])))
        if rng.random() < 0.3:
            add("from", _staged(rng, rng.choice([n for n in numbers if n <= special]), ["", "fix", "rc", "beta"]))
    elif shape < 0.9:
        add("from", _staged(rng, rng.choice(numbers[:half + 1]), ["", "", "fix"]))
    if window:
        add("below", (special, "", 1) if shape < 0.16 else (special, rng.choice(["rc", "fix"]), rng.choice([3, 10, 12])))
    else:
        for _ in range(rng.choice([0, 0, 1, 1, 2])):
            add("below", _staged(rng, rng.choice(numbers[half:]), ["", "", "rc", "beta", "fix"]))
        for _ in range(rng.choice([0, 0, 0, 1, 1, 2])):
            add_upto(rng.choice(numbers[half:]))
    if window and rng.random() < 0.3:
        add_upto(special)
    for _ in range(rng.choice([0, 1, 1, 2])):
        add("not", rng.choice(known))
    rng.shuffle(limits)
    return limits


def generate(rng):
    """One input. `rng` is a random.Random."""
    large = rng.random() < 0.04
    numbers = _numbers(rng, large)
    special = rng.choice(numbers[:max(1, len(numbers) // 2)])

    versions = [_staged(rng, special, UNFINISHED) for _ in range(3)]
    versions += [(special, "rc", rng.choice([1, 2, 9, 10])), (special, "", 1)]
    versions += [(number, "", 1) for number in numbers if rng.random() < 0.7]
    versions += [_staged(rng, rng.choice(numbers), STAGES + ["fix"]) for _ in range(rng.randint(30, 60) if large else rng.randint(2, 5))]
    versions += rng.sample(versions, rng.randint(1, 3))
    if rng.random() < 0.02:
        versions = versions[:rng.randint(0, 1)]
    rng.shuffle(versions)

    known = versions or [(special, "", 1)]
    pick = rng.random()
    if pick < 0.3:
        current = None
    elif pick < 0.75:
        current = min(rng.sample(known, min(2, len(known))), key=_rank)
    else:
        current = _staged(rng, rng.choice(numbers), ["rc", "", "fix", "fix"])

    wait = rng.choice([0, 1, 2, 7, 14, 30, 60, 90, 180, 364, 365, rng.randint(0, 365)])
    today = FIRST + timedelta(days=rng.randint(800, (LAST - FIRST).days))
    if rng.random() < 0.3:
        today = date(rng.randint(2003, 2099), *rng.choice([(1, 1), (3, 1), (3, 20), (4, 10), (12, 31)]))

    releases, used = [], set()
    shared = rng.sample([1, 2, 8, 9, 10, 11, 99, 100, 101, 999, 1000, 9999, 10000], 5)
    for version in versions:
        build = rng.choice(shared)
        while (version, build) in used:
            build = rng.randint(1, 10000)
        used.add((version, build))
        if version[1] == "fix":
            age = rng.choice([0, 0, wait, wait + 1])
        else:
            age = rng.choice([wait + 1, wait + 1, wait + 1, wait + 2, wait + rng.randint(1, 400), wait + 30, wait, rng.randint(0, wait)])
        releases.append({
            "version": _write(rng, version),
            "build": build,
            "released": (today - timedelta(days=age)).isoformat(),
            "withdrawn": rng.random() < (0.5 if version == current else 0.1),
        })
    return {
        "releases": releases,
        "limits": _limits(rng, numbers, special, known),
        "current": None if current is None else _write(rng, current),
        "today": today.isoformat(),
        "wait": wait,
    }
