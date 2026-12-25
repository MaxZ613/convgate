"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- equal-parts: equal versions on offer, one written with more parts
- equal-counter: equal versions on offer, one with the counter 1 and one without a counter
- part-ten: versions on offer whose order depends on a part of one digit and one of two
- counter-ten: the same for a counter
- stage-order: versions on offer with the same number and different stages
- same-build: different versions with the same `build`
- from-equal: a release equal to the version of a `from` limit
- below-equal: a release equal to the version of a `below` limit
- below-unfinished: an unfinished release with the number of a `below` limit without a stage
- below-stage: a release with the number of a `below` limit that has a stage, and lower than it
- upto-longer: a release that is higher than an `upto` limit only in parts that are cut off
- upto-shorter: a release with fewer parts than the `upto` limit
- upto-fix: a `fix` release with the number of an `upto` limit
- upto-over: a release that is one too high in the last part of an `upto` limit
- not-written: a release equal to the version of a `not` limit, but written differently
- not-stage: a release with the number of a `not` limit, but another stage
- unfinished-in: an unfinished release on offer thanks to a `from` limit
- unfinished-finished: an unfinished release that is higher than a finished `from` limit
- unfinished-other: an unfinished release that is higher than an unfinished `from` limit with another number
- unfinished-second: an unfinished release on offer although another `from` limit is finished or has another number
- withdrawn-current: a withdrawn release on offer because it is equal to `current`
- withdrawn-written: the same, but written differently
- withdrawn-out: a withdrawn release that is only kept out by that
- wait-equal: a release that came out exactly `wait` days ago
- wait-over: a release that came out one day earlier than that
- wait-zero: `wait` is 0 and a release came out today
- wait-fix: a `fix` release on offer that didn't have to wait
- wait-february: a wait across the end of February
- current-equal: a release on offer that is equal to `current`
- current-highest: releases on offer, all lower than `current`
- current-stage: `current` is unfinished and a finished release with its number is on offer
- line-lowest: releases of several lines take part, with `current` given
- line-highest: releases of several lines take part, without `current`
- line-next: nothing of the line of `current` takes part, but a higher line does
- line-ten: the lines 9 and 10 both take part
- pick-build: the pick is one of several releases with equal versions
- line-zero: the pick is from line 0
- no-releases: `releases` is empty
- no-limits: `limits` is empty
- none-offered: no release is on offer although there are some
- large: 50 or more releases
"""
from datetime import date, timedelta

FAMILIES = [
    ["2.0", "2.0.1", "2.1"], ["9.9", "9.10", "10.1"], ["9.0", "10.0", "9.1"], ["9", "10", "11.2"],
    ["0.9", "0.10", "1.0"], ["1.4.0.2", "1.4", "1.4.1"], ["0", "0.0.1", "1"], ["3.2", "3.2.5", "4.0", "5.0"],
    ["999.999", "998.0", "999.0"],
]
STAGES = ["preview", "beta", "rc", "", "fix"]  # lowest first
COUNTERS = ["", "", "1", "2", "2", "9", "10", "99"]
TODAYS = [
    date(2024, 3, 1), date(2025, 3, 1), date(2025, 1, 1), date(2024, 12, 31), date(2025, 6, 15),
    date(2024, 3, 10),
]


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    family, today, wait = rng.choice(FAMILIES), rng.choice(TODAYS), rng.choice([0, 0, 1, 7, 30, 365])
    large = rng.random() < 0.06
    count = rng.randint(50, 90) if large else 0 if rng.random() < 0.07 else rng.randint(3, 11)
    releases, seen = [], set()
    while len(releases) < count:
        version = _next_version(rng, family, [release["version"] for release in releases])
        build = rng.randint(1, 10_000) if large else rng.randint(1, 12)
        if (_order(version), build) in seen:
            continue
        seen.add((_order(version), build))
        age = rng.choice([0, wait, wait, wait + 1, wait + 1, max(wait - 1, 0)]) if rng.random() < 0.45 else 400
        released = str(today - timedelta(age))
        releases.append({"version": version, "build": build, "released": released, "withdrawn": rng.random() < 0.12})
    versions = sorted((release["version"] for release in releases), key=_order) or family
    limits = [_limit(rng, versions) for _ in range(rng.choice([0, 1, 1, 2, 2, 3]))]
    if rng.random() < 0.4:  # opens the unfinished versions of one number
        unfinished = [version for version in versions if "-" in version and "-fix" not in version]
        version = rng.choice(unfinished or versions)
        stage = rng.choice(["-preview", "-beta", "-rc1"])
        limits.append({"kind": "from", "version": version.partition("-")[0] + stage})
        if rng.random() < 0.6:  # and one more that asks for less
            limits.append({"kind": "from", "version": rng.choice(["0", versions[0], versions[0].partition("-")[0]])})
    return {
        "releases": releases,
        "limits": limits,
        "current": _current(rng, releases, versions),
        "today": str(today),
        "wait": wait,
    }


def _next_version(rng, family, versions):
    """A new version, or one that is equal to one of `versions` or differs from it only in its stage or counter."""
    kind = rng.random()
    if versions and kind < 0.25:
        return _rewritten(rng, rng.choice(versions))
    number, dash, stage = (rng.choice(versions) if versions and kind < 0.5 else rng.choice(family)).partition("-")
    if dash and rng.random() < 0.6:
        return number + dash + stage.rstrip("0123456789") + rng.choice(COUNTERS)
    stage = rng.choice(["", "", "", *STAGES, "fix"])
    return f"{number}-{stage}{rng.choice(COUNTERS)}" if stage else number


def _rewritten(rng, version):
    """An equal version, written differently if the scheme allows it: 2.0-rc, 2-rc1, 2.0.0-rc."""
    number, dash, stage = version.partition("-")
    parts = number.split(".")
    if len(parts) < 4 and rng.random() < 0.5:
        parts.append("0")
    elif len(parts) > 1 and parts[-1] == "0" and rng.random() < 0.7:
        parts.pop()
    if stage.isalpha() and rng.random() < 0.6:
        stage += "1"
    return ".".join(parts) + dash + stage


def _order(version):
    """A key that sorts versions as the scheme does and is the same for equal ones."""
    number, _, stage = version.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return *parts, *[0] * (4 - len(parts)), STAGES.index(name), int(stage[len(name):] or 1)


def _limit(rng, versions):
    """A limit on one of the releases: mostly a low one for `from`, a high one for `below` and `upto`."""
    kind = rng.choice(["from", "below", "upto", "not"])
    half = len(versions) // 2
    if rng.random() < 0.8:
        versions = versions[: half + 1] if kind == "from" else versions[half:] if kind != "not" else versions
    version = _rewritten(rng, rng.choice(versions))
    number = version.partition("-")[0]
    if kind == "upto":
        parts = number.split(".")
        return {"kind": kind, "version": ".".join(parts[: rng.randint(1, len(parts))])}
    return {"kind": kind, "version": number if rng.random() < 0.3 else version}


def _current(rng, releases, versions):
    """Nothing, a release (a low one more often, or one that is then withdrawn), or a version that is no release."""
    kind = rng.random()
    if kind < 0.3:
        return None
    if kind < 0.4:
        return rng.choice(["0", "0.0-beta", "8.5", "999.999.999.999"])
    if releases and kind < 0.6:
        release = rng.choice(releases)
        release["withdrawn"] = True
        return _rewritten(rng, release["version"])
    return _rewritten(rng, rng.choice(versions[: len(versions) // 2 + 1] if kind < 0.85 else versions))
