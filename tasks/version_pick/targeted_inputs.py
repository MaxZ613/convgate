"""Releases crowded round two or three numbers, in every stage and in several spellings of equal versions, with limits and
`current` taken from the same few versions, and with ages at and next to `wait`."""
from datetime import date, timedelta

STAGES = ["", "", "", "-preview", "-beta", "-beta1", "-beta2", "-beta10", "-rc", "-rc1", "-rc2", "-rc11", "-fix", "-fix1", "-fix2",
          "-fix10"]


def meaning(text):
    number, _, stage = text.partition("-")
    parts = [int(part) for part in number.split(".")]
    name = stage.rstrip("0123456789")
    return *parts, *[0] * (4 - len(parts)), name, int(stage[len(name):] or 1)


def respelled(rng, text):
    number, dash, stage = text.partition("-")
    parts = number.split(".")
    while len(parts) > 1 and parts[-1] == "0" and rng.random() < 0.5:
        parts.pop()
    while len(parts) < 4 and rng.random() < 0.4:
        parts.append("0")
    if dash and rng.random() < 0.5:
        stage = stage + "1" if stage.isalpha() else stage[:-1] if stage[-2:].lstrip("abcdefghijklmnopqrstuvwxyz") == "1" else stage
    return ".".join(parts) + dash + stage


def generate(rng):
    lines = rng.sample([1, 2, 3, 9, 10, 11, 0, 100], rng.choice([1, 2, 2, 3]))
    numbers = []
    for line in lines:
        numbers += [str(line)] if rng.random() < 0.6 else []
        numbers += [f"{line}.9", f"{line}.10"] if rng.random() < 0.4 else []  # which text would order wrongly
        middle = rng.choice([1, 2, 9])
        numbers += rng.sample([f"{line}.{middle}", f"{line}.10", f"{line}.{middle}.0.1", f"{line}.{middle}.3", f"{line}.0.5",
                               f"{line}.{middle}.10", f"{line}.0"], rng.choice([1, 2, 3]))
    today = date(rng.randrange(2004, 2100), rng.choice([1, 3, 3, 12]), rng.randrange(1, 29))
    wait = rng.choice([0, 1, 7, 30, 365])
    numbers = sorted(set(numbers), key=meaning)
    finished = [stage for stage in STAGES if not stage or "fix" in stage]
    pool = [number + rng.choice(finished if rng.random() < 0.75 else STAGES) for number in numbers for _ in range(3)]
    hot = rng.choice([numbers[0], rng.choice(numbers)])  # the number at which most limits and unfinished releases are
    pool += [hot + stage for stage in rng.sample(STAGES, 10)]

    limits = []
    if rng.random() < 0.8:
        limits.append({"kind": "from", "version": rng.choice([hot, hot, hot, hot, numbers[0]]) + rng.choice(
            ["-preview", "-preview", "-preview", "-beta", "-beta2", "-rc"])})
        if rng.random() < 0.55:  # an end near the same number, before or after its unfinished versions
            limits.append({"kind": "below", "version": hot + rng.choice(["", "", "", "-rc2", "-rc11", "-beta10", "-fix"])})
    if rng.random() < 0.12:
        limits.append({"kind": "from", "version": rng.choice([*pool, str(min(lines)), "0"])})
    if rng.random() < 0.12:
        limits.append({"kind": "below", "version": rng.choice(pool)})
    if rng.random() < 0.25:
        number = rng.choice([hot, rng.choice(numbers)]).split(".")
        limits.append({"kind": "upto", "version": ".".join(number[:rng.choice([1, 2, 2, 3, 4])])})
    for _ in range(rng.choice([0, 0, 1, 2])):
        limits.append({"kind": "not", "version": rng.choice(pool)})
    rng.shuffle(limits)

    releases, seen = [], set()
    for _ in range(rng.choice([8, 16, 24, 32, 40])):
        version = respelled(rng, rng.choice([r["version"] for r in releases] if releases and rng.random() < 0.15 else pool))
        build = rng.choice([rng.randrange(1, 30), rng.randrange(1, 10001)])
        if (meaning(version), build) in seen:
            continue
        seen.add((meaning(version), build))
        age = rng.choice([wait, wait, wait + 1, wait + 1, wait + 1, wait + 2, wait + 30, wait + 30, wait + 400, max(0, wait - 1), 0])
        releases.append({"version": version, "build": build, "released": (today - timedelta(days=age)).isoformat(),
                         "withdrawn": rng.random() < 0.15})
    current = respelled(rng, rng.choice(pool)) if rng.random() < 0.7 else None
    for limit in limits:
        if limit["kind"] != "upto":
            limit["version"] = respelled(rng, limit["version"])
    return {"releases": releases, "limits": limits, "current": current, "today": today.isoformat(), "wait": wait}
