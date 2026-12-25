"""Truth inputs: few different numbers, so that equal versions and limits that hit a release are common. No grader sees them."""
from datetime import date, timedelta

STAGES = ["preview", "beta", "rc", "fix"]
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)


def generate(rng):
    """One input. `rng` is a random.Random."""
    kinds = [_mixed] * 4 + [_spellings] * 3 + [_unfinished] * 4 + [_closed] * 4 + [_zeros] + [_lines] * 5 + [_waits] * 2
    return rng.choice([_extreme] if rng.random() < 0.02 else kinds)(rng)


def _spell(rng, parts):
    """The number written out, with some of the zeros at its end left off."""
    parts = list(parts)
    while len(parts) > 1 and parts[-1] == 0 and rng.random() < 0.5:
        parts.pop()
    while len(parts) < 4 and rng.random() < 0.15:
        parts.append(0)
    return ".".join(map(str, parts))


def _stage(rng, chance):
    if rng.random() >= chance:
        return ""
    return f"-{rng.choice(STAGES)}{rng.choice(['', '', '1', '2', '3', '10'])}"


def _version(rng, numbers, chance=0.4):
    return _spell(rng, rng.choice(numbers)) + _stage(rng, chance)


def _numbers(rng, first=(1, 2)):
    """A few numbers that lie close together, with parts on both sides of 9."""
    return [(rng.choice(first), rng.choice([0, 0, 2, 9, 10]), *rng.choice([(), (0,), (1,), (0, 1), (10,)]))
            for _ in range(rng.randint(1, 6))]


def _release(rng, version, build, today, wait, withdrawn=0.12):
    age = max(0, wait + rng.choice([-1, 0, 1, 1, 5, 50, 50, 50]))
    released = max(FIRST, today - timedelta(days=age))
    return {"version": version, "build": build, "released": released.isoformat(), "withdrawn": rng.random() < withdrawn}


def _limit(rng, kind, version):
    return {"kind": kind, "version": version.partition("-")[0] if kind == "upto" else version}


def _input(rng, versions, limits, current, withdrawn=0.12, wait=None):
    today = rng.choice([date(2024, 3, 1), date(2025, 1, 5), FIRST + timedelta(days=rng.randint(800, 36000))])
    wait = rng.choice([0, 1, 7, 30]) if wait is None else wait
    builds = rng.sample(range(1, 2 * len(versions) + 5), len(versions))
    releases = [_release(rng, version, build, today, wait, withdrawn) for version, build in zip(versions, builds)]
    return {"releases": releases, "limits": limits, "current": current, "today": today.isoformat(), "wait": wait}


def _mixed(rng):
    """A bit of everything."""
    numbers = _numbers(rng, (0, 1, 2, 10))
    versions = [_version(rng, numbers) for _ in range(rng.randint(0, 12))]
    limits = [_limit(rng, rng.choice(["from", "below", "upto", "not"]), _version(rng, numbers))
              for _ in range(rng.choice([0, 1, 1, 2, 3]))]
    return _input(rng, versions, limits, rng.choice([None, _version(rng, numbers)]))


def _spellings(rng):
    """Equal versions written differently, among the releases, the limits and as the current one."""
    numbers = [(1, 0, 0), (1, 0), (1, 2, 0), (1, 2, 0, 0), (1, 10)][: rng.randint(2, 5)]
    chance = rng.choice([0, 0.5])
    versions = [_version(rng, numbers, chance).replace("beta", "fix").replace("rc", "fix") for _ in range(rng.randint(2, 9))]
    limits = [_limit(rng, kind, rng.choice(versions)) for kind in ["not", "from", "upto", "upto"] if rng.random() < 0.35]
    return _input(rng, versions, limits, rng.choice([None, rng.choice(versions)]), withdrawn=0.25)


def _unfinished(rng):
    """Unfinished versions of one or two numbers, opened by `from` limits and often closed by `below` limits."""
    numbers = rng.sample([(1, 0), (1, 2), (1, 2, 1), (2,), (2, 0, 0, 1), (2, 10)], rng.randint(1, 3))
    versions = [_version(rng, numbers, 0.8) for _ in range(rng.randint(2, 10))]
    opener = _spell(rng, numbers[0]) + rng.choice(["-preview", "-preview", "-preview2", "-beta", "-beta1", "-rc", "-rc2"])
    limits = [_limit(rng, "from", opener)]
    if rng.random() < 0.2:
        limits.append(_limit(rng, "from", _version(rng, numbers, 0.8)))
    if rng.random() < 0.5:
        limits.append(_limit(rng, "below", _version(rng, [numbers[0], numbers[0], (3,)], 0.5)))
    if rng.random() < 0.15:
        limits.append(_limit(rng, rng.choice(["upto", "not"]), _version(rng, numbers, 0.5)))
    rng.shuffle(limits)
    current = rng.choice([None, None, rng.choice(versions), _spell(rng, (1,))])
    data = _input(rng, versions, limits, current, withdrawn=0.05, wait=rng.choice([0, 7]))
    for release in data["releases"]:
        if rng.random() < 0.8:
            release["released"] = "2001-05-04"
    return data


def _closed(rng):
    """One number with many stages, some written with the counter 1 and some without, opened by `from`, near a `below`."""
    number = rng.choice([(1, 0), (2, 1), (3,)])
    other = (number[0] - 1, 10)
    stages = ["", "-fix", "-fix1", "-beta", "-beta1", "-beta2", "-rc", "-rc1", "-preview", "-preview1"]
    versions = [_spell(rng, number) + rng.choice(stages) for _ in range(rng.randint(3, 9))]
    versions += [_spell(rng, other) + rng.choice(stages) for _ in range(rng.randint(0, 3))]
    limits = [_limit(rng, "from", _spell(rng, number) + rng.choice(["-preview", "-preview", "-beta"]))]
    if rng.random() < 0.3:
        limits = [_limit(rng, "from", _spell(rng, other) + "-beta")]
    limits.append(_limit(rng, "below", _spell(rng, number) + rng.choice(["", "", "-fix", "-fix2", "-rc1"])))
    current = rng.choice([None, None, rng.choice(versions)])
    data = _input(rng, versions, limits, current, withdrawn=0.05, wait=1)
    for release in data["releases"]:
        if rng.random() < 0.8:
            release["released"] = "2001-05-04"
    return data


def _zeros(rng):
    """`upto` limits with zeros written at their end, and releases just above and below them."""
    number = rng.choice([(1, 0), (2, 0, 0), (1, 3, 0), (3, 0)])
    versions = []
    for _ in range(rng.randint(2, 8)):
        parts = [*number, *rng.choice([(), (1,), (0,)])][:4]
        if rng.random() < 0.5:
            parts[rng.randrange(1, len(parts))] = rng.choice([1, 2, 10])
        versions.append(".".join(map(str, parts)) + _stage(rng, 0.2))
    limits = [_limit(rng, "upto", ".".join(map(str, number)))]
    return _input(rng, versions, limits, rng.choice([None, rng.choice(versions)]), withdrawn=0.05, wait=0)


def _lines(rng):
    """Several lines, with the current version near the end of one of them."""
    numbers = [(line, *rng.choice([(), (0,), (1,), (9,), (10,), (9, 5)])) for line in (1, 2, 3, 9, 10) for _ in range(2)]
    versions = [_version(rng, numbers, 0.2) for _ in range(rng.randint(2, 12))]
    limits = [_limit(rng, rng.choice(["upto", "upto", "below", "not"]), _version(rng, numbers, 0.1))
              for _ in range(rng.choice([0, 0, 1, 2]))]
    middle = _version(rng, numbers[2:6], 0.2)  # in line 2 or 3
    current = rng.choice([None, middle, middle, middle, rng.choice(versions)])
    return _input(rng, versions, limits, current, withdrawn=0.05)


def _waits(rng):
    """Releases about as old as the wait, many of them fixes, and withdrawn ones equal to the current version."""
    numbers = _numbers(rng)[:3]
    versions = [_version(rng, numbers, 0.6) for _ in range(rng.randint(1, 8))]
    return _input(rng, versions, [], rng.choice([None, rng.choice(versions), rng.choice(versions)]), withdrawn=0.4,
                  wait=rng.choice([1, 2, 3, 29, 365]))


def _extreme(rng):
    """The biggest sizes and numbers the spec allows, and sometimes no releases at all."""
    numbers = [(999, 999, 999, 999), (999,), (0,), (0, 0, 0, 1), (999, 999), (999, 999, 999)]
    versions = []
    for _ in range(rng.choice([0, 1, 100])):
        stage = f"-{rng.choice(STAGES)}{rng.choice([1, 9, 10, 98, 99])}" if rng.random() < 0.6 else ""
        versions.append(_spell(rng, rng.choice(numbers)) + stage)
    limits = [_limit(rng, rng.choice(["from", "below", "not", "upto"]), _version(rng, numbers, 0.5))
              for _ in range(rng.choice([0, 1, 10]))]
    data = _input(rng, versions, limits, rng.choice([None, "0", "999.999.999.999-fix99"]))
    shift = LAST - date.fromisoformat(data["today"])
    for release in data["releases"]:
        release["released"] = (date.fromisoformat(release["released"]) + shift).isoformat()
    return data | {"today": LAST.isoformat()}
