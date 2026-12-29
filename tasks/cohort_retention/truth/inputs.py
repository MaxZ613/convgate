"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import datetime, timedelta

DAY = 86400
OFFSETS = [0, 0, 60, 120, 330, 345, 540, 840, -30, -60, -210, -300, -480, -720]
ACTIVITY, CLOSING, OTHER = ["open", "purchase"], ["closed", "banned"], ["email", "Open", "import"]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_week_edges, _week_edges, _day_edges, _day_edges, _endings, _endings, _starts, _rates, _sparse,
                       _large])(rng)


def _sunday(rng):
    """A Sunday at 00:00, sometimes next to a leap day, a change of year or near the end of the calendar."""
    if rng.random() < 0.25:
        return rng.choice([datetime(2024, 2, 25), datetime(2023, 12, 31), datetime(2024, 12, 29), datetime(2001, 1, 7),
                           datetime(2098, 1, 5)])
    return datetime(2001, 1, 7) + timedelta(weeks=rng.randint(0, 5000))


def _zone(minutes):
    return f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"


def _write(rng, utc):
    offset = rng.choice(OFFSETS)
    return (utc + timedelta(minutes=offset)).isoformat() + _zone(offset)


def _build(rng, plans, until, days):
    """The input in which each plan is a user's (offset in minutes, [(type, UTC time), ...])."""
    names = rng.sample([f"u{n}" for n in range(1, 3 * len(plans) + 1)], len(plans))
    events = [{"user": name, "type": kind, "at": _write(rng, at)}
              for name, (_, plan) in zip(names, plans) for kind, at in plan]
    rng.shuffle(events)
    return {
        "observed_until": _write(rng, until), "activity_types": rng.sample(ACTIVITY, 2),
        "closing_types": rng.sample(CLOSING, 2), "days": sorted(set(days)),
        "users": [{"id": name, "utc_offset": _zone(offset)} for name, (offset, _) in zip(names, plans)],
        "events": events,
    }


def _seconds(count):
    return timedelta(seconds=count)


def _start(rng, sunday, offset):
    """A UTC time in the week of `sunday`, often in the first or last moments of a week at the user's place."""
    if rng.random() < 0.6:
        local = rng.choice([0, 0, 1, 3600, -1, -1, -3600, DAY - 1, DAY, DAY + 3600, 7 * DAY - 1, 7 * DAY])
    else:
        local = rng.randrange(7 * DAY)
    return sunday + _seconds(local - offset * 60)


def _returns(rng, start, days):
    """Activity close to the edges of the given days, and at random."""
    found = []
    for n in days:
        if rng.random() < 0.6:
            second = rng.choice([0, 0, 1, DAY - 1, DAY - 1, DAY, -1, rng.randrange(DAY)])
            if n * DAY + second >= 0:
                found.append((rng.choice(ACTIVITY), start + _seconds(n * DAY + second)))
    return found


def _week_edges(rng):
    """Starts around the midnight that begins a week, in many offsets."""
    sunday, days = _sunday(rng), rng.sample(range(8), rng.randint(1, 3))
    plans = []
    for _ in range(rng.randint(1, 5)):
        offset = rng.choice(OFFSETS)
        start = _start(rng, sunday, offset)
        plans.append((offset, [("open", start), *_returns(rng, start, days)]))
    return _build(rng, plans, sunday + _seconds(rng.randint(5 * DAY, 25 * DAY)), days)


def _day_edges(rng):
    """Returns in the first and last seconds of the days that are asked for."""
    sunday, days = _sunday(rng), rng.sample([0, 1, 2, 3, 7, 14, 30], rng.randint(1, 4))
    plans = []
    for _ in range(rng.randint(1, 4)):
        offset = rng.choice(OFFSETS)
        start = sunday + _seconds(rng.randrange(7 * DAY))
        plans.append((offset, [(rng.choice(ACTIVITY), start), *_returns(rng, start, days)]))
    return _build(rng, plans, sunday + _seconds(rng.randint(10 * DAY, 45 * DAY)), days)


def _endings(rng):
    """Observation that ends just before, at or just after the end of a day, by the clock or by a closing event."""
    sunday, days = _sunday(rng), rng.sample(range(6), rng.randint(1, 3))
    until = sunday + _seconds(rng.randint(8 * DAY, 12 * DAY))
    plans = []
    for _ in range(rng.randint(1, 5)):
        length = _seconds(rng.choice(days) * DAY + rng.choice([DAY, DAY, DAY - 1, DAY + 1, 0, rng.randrange(DAY)]))
        by_clock = rng.random() < 0.4
        start = until - length if by_clock else sunday + _seconds(rng.randrange(7 * DAY))
        end = start + length
        plan = [("open", start), *_returns(rng, start, days)]
        if not by_clock:
            plan.append((rng.choice(CLOSING), end))
        if rng.random() < 0.6:
            plan.append((rng.choice(CLOSING), end + _seconds(rng.choice([0, 1, DAY]))))
        for second in (-1, 0, 1, DAY):
            if rng.random() < 0.2:
                plan.append((rng.choice(ACTIVITY), end + _seconds(second)))
        plans.append((rng.choice(OFFSETS), plan))
    return _build(rng, plans, until, days)


def _starts(rng):
    """Users whose first events don't count, or who have several at the same time."""
    sunday, days = _sunday(rng), [0, *rng.sample(range(1, 9), rng.randint(0, 2))]
    until = sunday + _seconds(rng.randint(9 * DAY, 20 * DAY))
    plans = []
    for _ in range(rng.randint(1, 5)):
        offset = rng.choice(OFFSETS)
        start = _start(rng, sunday, offset)
        plan = [(rng.choice(ACTIVITY), start) for _ in range(rng.choice([1, 1, 2, 3]))]
        if rng.random() < 0.4:
            plan += _returns(rng, start, days)
        if rng.random() < 0.5:
            plan.append((rng.choice(OTHER), start - _seconds(rng.choice([0, 1, 5 * DAY]))))
        if rng.random() < 0.3:
            plan.append((rng.choice(OTHER), start + _seconds(rng.randrange(2 * DAY))))
        if rng.random() < 0.35:
            plan.append((rng.choice(CLOSING), start + _seconds(rng.choice([-DAY, -1, 0, 0, 1]))))
        plans.append((offset, plan))
    return _build(rng, plans, until, days)


def _rates(rng):
    """Many users in one cohort, so that rates don't come out even."""
    sunday, days = _sunday(rng), rng.sample(range(5), rng.randint(1, 3))
    plans = []
    for _ in range(rng.randint(3, 14)):
        start = sunday + _seconds(rng.randint(DAY, 6 * DAY))
        plan = [("open", start)]
        plan += [("purchase", start + _seconds(n * DAY + rng.randint(1, DAY - 1))) for n in days if rng.random() < 0.6]
        plans.append((rng.choice(OFFSETS), plan))
    return _build(rng, plans, sunday + _seconds(rng.randint(7 * DAY, 12 * DAY)), days)


def _sparse(rng):
    """Few users, weeks apart, or none at all."""
    sunday, days = _sunday(rng), rng.sample([0, 1, 7, 28, 100], rng.randint(1, 3))
    until = sunday + _seconds(rng.randint(20 * DAY, 60 * DAY))
    plans = []
    for _ in range(rng.choice([0, 1, 2, 2, 3, 4])):
        start = sunday + _seconds(rng.randint(0, 60 * DAY))
        kind = rng.choice(["open", "open", "open", "email"])
        plans.append((rng.choice(OFFSETS), [(kind, start), *_returns(rng, start, days)] if rng.random() < 0.9 else []))
    return _build(rng, plans, until, days)


def _large(rng):
    """More users and events, over up to a year."""
    sunday, days = _sunday(rng), rng.sample(range(101), rng.randint(5, 20))
    length = rng.randint(30, 340)
    plans = []
    for _ in range(rng.randint(20, 40)):
        start = rng.randrange(length * DAY)
        plan = [(rng.choice([*ACTIVITY, *ACTIVITY, "email"]), sunday + _seconds(rng.randrange(start, length * DAY)))
                for _ in range(rng.randint(0, 9))]
        if rng.random() < 0.2:
            plan.append(("closed", sunday + _seconds(rng.randrange(start, length * DAY))))
        plans.append((rng.choice(OFFSETS), plan))
    return _build(rng, plans, sunday + _seconds(rng.randint(length // 2 * DAY, length * DAY)), days)


def _whole_rate(rng):
    """One day's rate in one cohort is a whole number of basis points before any rounding, mostly with 40 or more observed users. For
    half of the inputs a common float formula lands just below that number."""
    slips, formula, most = rng.random() < 0.5, rng.randrange(3), rng.choice([39, 100, 190])
    while True:
        observed = rng.randint(5, 200 if slips else most)
        if slips and rng.random() < 0.8:
            observed = rng.choice([40, 50, 80, 100, 100, 120, 125, 150, 160, 200, 200])
        retained = rng.randint(1, observed - 1)
        rate = retained * 10000 // observed
        floats = retained / observed * 10000, retained / observed * 100 * 100, 100 * retained / observed * 100
        if retained * 10000 % observed == 0 and (not slips or int(floats[formula]) < rate):
            break
    sunday, days = _sunday(rng), rng.sample([0, 1, 2, 3, 7, 14, 30], rng.randint(1, 3))
    day, others = days[0], rng.choice([0, 0.2, 0.7])
    plans = []
    for n in range(observed):
        offset = rng.choice(OFFSETS)
        start = sunday + _seconds(rng.randrange(7 * DAY) - offset * 60)
        plan = [(rng.choice(ACTIVITY), start)]
        for other in days:
            if n < retained if other == day else rng.random() < others:
                plan.append((rng.choice(ACTIVITY), start + _seconds(other * DAY + rng.choice([0, DAY - 1, rng.randrange(DAY)]))))
        plans.append((offset, plan))
    spare = 200 - observed
    for _ in range(min(spare, rng.choice([0, 0, 3, 20]))):  # the same cohort, but not observed on the whole of the day
        offset = rng.choice(OFFSETS)
        start = sunday + _seconds(rng.randrange(7 * DAY) - offset * 60)
        end = start + _seconds(day * DAY + rng.randint(1, DAY - 1))
        plans.append((offset, [("open", start), ("open", start + _seconds(day * DAY)), (rng.choice(CLOSING), end)]))
    for _ in range(min(200 - len(plans), rng.choice([0, 0, 2, 10]))):  # a later cohort
        start = sunday + _seconds(rng.randint(15 * DAY, 20 * DAY))
        plans.append((rng.choice(OFFSETS), [("open", start), *_returns(rng, start, days)]))
    rng.shuffle(plans)
    return _build(rng, plans, sunday + _seconds((max(days) + 9) * DAY + rng.randrange(20 * DAY)), days)


GAPS = [("whole_rate", 150, _whole_rate)]
