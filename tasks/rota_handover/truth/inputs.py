"""Truth inputs: small teams, crowded days off, handovers around midnight, touching covers. No grader sees them."""
from datetime import datetime, timedelta

NAMES = ("zed", "amy", "bo", "cy", "di", "ed", "flo", "gus", "hal", "ida", "jo", "kai")
HANDOVERS = ("00:00", "00:00", "00:01", "08:00", "09:30", "17:00", "23:59")


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _mixed, _scarce, _scarce, _swaps, _swaps, _short, _extreme])(rng)


def _input(rng, people, turn_days, turns, off_share, swaps, covers, whole=0.5):
    first = datetime(rng.randint(2001, 2096), *rng.choice([(1, 1), (2, 20), (6, 3), (12, 24)]))
    first += timedelta(days=rng.randint(0, 6))
    handover = rng.choice(HANDOVERS)
    start = datetime.fromisoformat(f"{first.date().isoformat()}T{handover}")
    days = turn_days * turns
    off = [(person, day) for person in people for day in range(-1, days + 2) if rng.random() < off_share]
    off = rng.sample(off, min(len(off), 200))
    moments = _moments(rng, start, turn_days, turns)
    report = (start, start + timedelta(days=days)) if rng.random() < whole else _period(rng, moments, 0, days, start)
    return {
        "people": people,
        "first_day": first.date().isoformat(),
        "handover": handover,
        "turn_days": turn_days,
        "turns": turns,
        "days_off": [{"person": who, "date": (first + timedelta(days=day)).date().isoformat()} for who, day in off],
        "swaps": [rng.sample(range(1, turns + 1), 2) for _ in range(swaps)] if turns > 1 else [],
        "covers": [
            {"person": rng.choice(people)} | _texts(_period(rng, moments, -2, days + 2, start)) for _ in range(covers)
        ],
        "report": _texts(report),
    }


def _moments(rng, start, turn_days, turns):
    """A few moments that covers and the reported time share, most of them handovers or midnights."""
    some = []
    for _ in range(rng.randint(2, 6)):
        moment = start + timedelta(days=turn_days * rng.randint(0, turns))
        kind = rng.random()
        if kind < 0.3:
            moment = moment.replace(hour=0, minute=0)
        elif kind < 0.7:
            moment += timedelta(minutes=rng.choice([-61, -60, -30, -1, 1, 20, 60, 90, 720, 1441]))
        some.append(moment)
    return some


def _period(rng, moments, low, high, start):
    """Two different moments between `low` and `high` days after `start`."""
    first, last = start + timedelta(days=low), start + timedelta(days=high)
    inside = sorted({moment for moment in moments if first <= moment <= last})
    if len(inside) > 1 and rng.random() < 0.8:
        return sorted(rng.sample(inside, 2))
    minutes = int((last - first).total_seconds()) // 60
    a, b = sorted(rng.sample(range(minutes + 1), 2))
    return first + timedelta(minutes=a), first + timedelta(minutes=b)


def _texts(period):
    return {key: moment.isoformat(timespec="minutes") for key, moment in zip(("start", "end"), period)}


def _team(rng, least, most):
    return rng.sample(NAMES, rng.randint(least, most))


def _mixed(rng):
    """A bit of everything."""
    return _input(rng, _team(rng, 2, 5), rng.randint(1, 3), rng.randint(1, 8), rng.choice([0, 0.1, 0.2]),
                  rng.randint(0, 3), rng.randint(0, 4))


def _scarce(rng):
    """So many days off that people are passed over and turns stay vacant."""
    return _input(rng, _team(rng, 2, 4), rng.randint(1, 2), rng.randint(3, 12), rng.choice([0.2, 0.35, 0.5]),
                  rng.randint(0, 2), rng.randint(0, 1), whole=0.9)


def _swaps(rng):
    """Several swaps that build on each other, some of them void."""
    return _input(rng, _team(rng, 3, 5), rng.randint(1, 2), rng.randint(2, 6), rng.choice([0.1, 0.2]),
                  rng.randint(2, 6), 0, whole=0.9)


def _short(rng):
    """Few turns and many overlapping covers."""
    return _input(rng, _team(rng, 2, 3), rng.randint(1, 7), rng.randint(1, 3), 0.05, 0, rng.randint(2, 8), whole=0.3)


def _extreme(rng):
    """The biggest sizes the spec allows."""
    turns, turn_days = rng.choice([(60, 1), (60, 14), (1, 14), (1, 1)])
    return _input(rng, _team(rng, 12, 12), turn_days, turns, rng.choice([0, 0.02, 0.3]),
                  rng.choice([0, 20]), rng.choice([0, 20]))
