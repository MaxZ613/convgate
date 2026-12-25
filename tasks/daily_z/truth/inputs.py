"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, datetime, timedelta

DAY = 86400
FIRST, LAST = date(2000, 1, 1), date(2099, 12, 31)  # the dates an input may hold
# Minutes ahead of UTC. The odd ones break code that drops the minutes, or the minus sign of -00:30.
OFFSETS = [0, 60, 120, 330, 345, 540, 840, 30, 1, -30, -1, -60, -210, -300, -480, -719, -720]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_edges, _edges, _counts, _counts, _equal, _level, _quiet, _large, _heavy])(rng)


def _day(rng):
    """A day, often next to a leap day or a change of year, or at either end of the calendar."""
    if rng.random() < 0.3:
        return rng.choice([date(2024, 3, 1), date(2000, 3, 1), date(2023, 3, 1), date(2025, 1, 1), FIRST, LAST])
    return date(2001, 1, 1) + timedelta(days=rng.randint(0, 365 * 97))


def _event(rng, day, value):
    """An event on UTC day `day`, half the time in its first or last seconds, written in some local time."""
    second = rng.choice([0, 0, 1, 1800, DAY - 1800, DAY - 1, DAY - 1]) if rng.random() < 0.5 else rng.randrange(DAY)
    offset = rng.choice(OFFSETS)
    local = datetime(day.year, day.month, day.day) + timedelta(seconds=second, minutes=offset)
    sign = "+" if offset > 0 else "-" if offset < 0 else rng.choice("+-")
    zone = f"{sign}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
    if offset == 0 and rng.random() < 0.8:
        zone = "Z"
    return {"at": local.isoformat() + zone, "value": value}


def _split(rng, day, total):
    """One to three events on `day` that add up to `total`."""
    values = [rng.randint(-5, 5) for _ in range(rng.randint(0, 2))]
    return [_event(rng, day, value) for value in [*values, total - sum(values)]]


def _input(rng, totals, first, days, lookback):
    """The input whose UTC days have these {day: total}."""
    events = [event for day, total in totals.items() for event in _split(rng, day, total)]
    return _shuffled(rng, events, first, days, lookback)


def _shuffled(rng, events, first, days, lookback):
    events = [event for event in events if FIRST.isoformat() <= event["at"][:10] <= LAST.isoformat()]
    rng.shuffle(events)
    last = min(first + timedelta(days=days - 1), LAST)
    return {"events": events, "first_day": first.isoformat(), "last_day": last.isoformat(), "lookback": lookback}


def _edges(rng):
    """Events on most days around a short range, from before the first baseline to after the last day."""
    first, days, lookback = _day(rng), rng.randint(1, 6), rng.randint(2, 5)
    reach = range(-lookback - 2, days + 2)
    events = [
        _event(rng, first + timedelta(days=rng.choice(reach)), rng.randint(-9, 9)) for _ in range(rng.randint(4, 18))
    ]
    return _shuffled(rng, events, first, days, lookback)


def _around(rng, first, lookback, before):
    """A range holding a target day near its start; the target has a total and so have the days `before` days earlier."""
    target = first + timedelta(days=rng.choice([0, 0, 0, 1, 2]))
    totals = {target - timedelta(days=back): rng.randint(-6, 6) for back in before}
    totals[target] = rng.randint(-6, 6)
    return target, totals


def _counts(rng):
    """Exactly 0, 1, 2 or 3 baseline totals, often one at its far end, and often a total one day too early."""
    first, lookback = _day(rng), rng.randint(3, 8)
    before = set(rng.sample(range(1, lookback + 1), rng.choice([0, 1, 1, 2, 2, 3])))
    if before and rng.random() < 0.6:
        before.remove(max(before))
        before.add(lookback)
    if rng.random() < 0.7:
        before.add(lookback + 1)
    if rng.random() < 0.3:
        before.add(lookback + rng.randint(2, 5))
    _, totals = _around(rng, first, lookback, before)
    return _input(rng, totals, first, rng.randint(1, 5), lookback)


def _equal(rng):
    """Equal baseline totals; sometimes one of them, or the day just before the baseline, differs."""
    first, lookback = _day(rng), rng.randint(2, 12)
    before = rng.sample(range(1, lookback + 1), rng.randint(2, lookback))
    target, totals = _around(rng, first, lookback, before)
    same = rng.choice([0, 0, 1, -3, 7, 80])
    for back in before:
        totals[target - timedelta(days=back)] = same
    if rng.random() < 0.3:
        totals[target - timedelta(days=rng.choice(before))] = same + rng.choice([-1, 1])
    if rng.random() < 0.5:
        totals[target - timedelta(days=lookback + 1)] = same + rng.choice([-2, 0, 2])
    if rng.random() < 0.3:
        totals[target] = same
    return _input(rng, totals, first, rng.randint(1, 4), lookback)


def _level(rng):
    """Many equal totals of any size, one event each. A mean from `x / n` or `1 / n` can miss the deviation of 0."""
    first = _day(rng)
    count = rng.choice([49, rng.randint(6, 60), rng.randint(6, 60)])  # as floats, 49 * (1 / 49) isn't 1
    lookback = rng.randint(count, 60)
    same = rng.randint(-100, 100)
    before = rng.sample(range(1, lookback + 1), count)
    events = [_event(rng, first, rng.randint(-100, 100))]
    events += [_event(rng, first - timedelta(days=back), same) for back in before]
    return _shuffled(rng, events, first, rng.randint(1, 3), lookback)


def _quiet(rng):
    """Few events or none, and many days whose events add up to 0."""
    first, days, lookback = _day(rng), rng.randint(1, 6), rng.randint(2, 6)
    reach = range(-lookback - 1, days + 1)
    chosen = rng.sample(reach, rng.choice([0, 1, 3, 5, len(reach)]))
    totals = {first + timedelta(days=place): rng.choice([0, 0, 0, 2, -3]) for place in chosen}
    return _input(rng, totals, first, days, lookback)


def _large(rng):
    """The biggest sizes the spec allows."""
    first, days, lookback = _day(rng), rng.randint(30, 100), rng.randint(20, 60)
    reach = range(-lookback - 2, days + 1)
    events = [
        _event(rng, first + timedelta(days=rng.choice(reach)), rng.randint(-100, 100))
        for _ in range(rng.randint(60, 100))
    ]
    return _shuffled(rng, events, first, days, lookback)


def _heavy(rng):
    """The hardest case for floats: 100 events on few days, so totals are large and nearly equal."""
    first, lookback = _day(rng), rng.randint(2, 6)
    count = rng.randint(2, lookback)
    before = rng.sample(range(1, lookback + 1), count)
    each = 99 // count
    events = [_event(rng, first, rng.randint(-100, 100))]
    level = rng.choice([-1, 1]) * rng.randint(95, 99)
    for back in before:
        values = [level] * each
        values[0] += rng.choice([-1, 0, 0, 1])
        events += [_event(rng, first - timedelta(days=back), value) for value in values]
    return _shuffled(rng, events, first, rng.randint(1, 3), lookback)
