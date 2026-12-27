"""Small inputs whose events lie close to UTC midnights, written with many different offsets."""
from calendar import monthrange
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
DAY = 86400


def generate(rng):
    """One input. `rng` is a random.Random."""
    anchor, clock_change = _anchor(rng)
    length = _length(rng)
    first = max(LOW, anchor - timedelta(days=rng.randrange(length)))
    last = min(HIGH, first + timedelta(days=length - 1))
    length = (last - first).days + 1
    events = []
    if rng.random() >= 0.02:
        value = _values(rng)
        for seconds in _seconds(rng, length):
            _add(events, first, seconds, _offset(rng), value())
        if clock_change:
            for _ in range(3):
                near = (anchor - first).days * DAY + rng.choice([0, -1, rng.randint(-3600, 3600)])
                _add(events, first, near, rng.randint(60, 180), value())
        if rng.random() < 0.1:
            _add(events, first, rng.choice([-365, 365]) * DAY + rng.randrange(length * DAY), _offset(rng), value())
        for _ in range(rng.choice([0, 0, 1, 2])):
            if events:
                event = rng.choice(events)
                events.append({"at": event["at"], "value": rng.choice([event["value"], value()])})
        rng.shuffle(events)
    return {"events": events[:100], "first_day": first.isoformat(), "last_day": last.isoformat()}


def _anchor(rng):
    """A day the range should hold, and whether clocks change on it in the US."""
    kind = rng.random()
    year = rng.choice([1900, 1904, 1969, 1970, 1999, 2000, 2024, 2038, 2099, 2100, rng.randint(1900, 2100)])
    if kind < 0.15:
        return date(year, 3, 1) - timedelta(days=rng.randint(0, 1)), False
    if kind < 0.25:
        return rng.choice([date(year, 1, 1), date(year, 12, 31)]), False
    if kind < 0.4:
        month = rng.randint(1, 12)
        return date(year, month, monthrange(year, month)[1]), False
    if kind < 0.5:
        year = rng.randint(2007, 2037)
        start = rng.choice([date(year, 3, 8), date(year, 11, 1)])
        return start + timedelta(days=(6 - start.weekday()) % 7), True
    if kind < 0.75:
        return date(2000, 1, 1) + timedelta(days=rng.randrange(12000)), False
    return LOW + timedelta(days=rng.randrange((HIGH - LOW).days + 1)), False


def _length(rng):
    kind = rng.random()
    if kind < 0.12:
        return 1
    if kind < 0.75:
        return rng.randint(2, 5)
    if kind < 0.92:
        return rng.randint(6, 20)
    if kind < 0.97:
        return rng.randint(21, 60)
    return rng.choice([365, 366, 367, 400, rng.randint(100, 400)])


def _values(rng):
    """A function that gives a value. All values of 100 events together stay below 2^53."""
    top = rng.choice([2**31, 2**45]) if rng.random() < 0.08 else 999

    def value():
        return 0 if rng.random() < 0.02 else rng.choice([1, 1, -1]) * rng.randint(1, top)

    return value


def _seconds(rng, length):
    """UTC times, in seconds after the start of first_day."""
    end = length * DAY
    times = [0, -1, end, end - 1]
    more = 90 if rng.random() < 0.03 else rng.randint(4, 9)
    for _ in range(more):
        midnight = rng.choice([0, end, rng.randint(0, length) * DAY, rng.randint(0, length) * DAY])
        kind = rng.random()
        if kind < 0.45:
            times.append(midnight + rng.choice([0, -1]))
        elif kind < 0.7:
            times.append(midnight + rng.randint(-3600, 3600))
        elif kind < 0.9:
            times.append(midnight + rng.randint(-14 * 3600, 14 * 3600))
        else:
            times.append(rng.randint(-2 * DAY, end + 2 * DAY))
    return times


def _offset(rng):
    """Minutes, or None for Z."""
    kind = rng.random()
    if kind < 0.12:
        return rng.choice([None, 0])
    if kind < 0.25:
        size = rng.randint(1, 59)
    elif kind < 0.33:
        size = 14 * 60
    elif kind < 0.45:
        size = rng.randint(12 * 60 + 1, 14 * 60)
    elif kind < 0.6:
        size = rng.randint(1, 13) * 60
    else:
        size = rng.randint(1, 13) * 60 + rng.choice([15, 30, 30, 45, rng.randint(1, 59)])
    return rng.choice([-1, 1]) * size


def _add(events, first, seconds, offset, value):
    """Adds the event at that UTC time, unless its local date is out of bounds."""
    local = datetime(first.year, first.month, first.day)
    try:
        local += timedelta(seconds=seconds, minutes=offset or 0)
    except OverflowError:
        return
    if LOW <= local.date() <= HIGH:
        zone = "Z" if offset is None else f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"
        if offset == 0 and seconds % 2:
            zone = "-00:00"
        events.append({"at": local.isoformat() + zone, "value": value})
