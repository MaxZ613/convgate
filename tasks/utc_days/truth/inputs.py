"""Truth inputs: mostly events close to midnight, on days near month, year and leap-day edges. No grader sees them."""
from datetime import date, datetime, timedelta

EARLIEST, LATEST = date(1900, 1, 1), date(2100, 12, 31)
# The day before an edge. 1900 and 2100 are not leap years, 2000 is.
EDGES = [date(2024, 2, 28), date(2024, 2, 29), date(2000, 2, 28), date(2000, 2, 29), date(2023, 2, 28),
         date(1900, 2, 28), date(2100, 2, 28), date(2023, 12, 31), date(2024, 12, 31), date(1999, 12, 31),
         date(1969, 12, 31), date(2024, 4, 30), date(2025, 7, 31), date(2025, 9, 30)]
ENDS = [EARLIEST, LATEST]
# In minutes. Whole, half and quarter hours in use, the largest allowed, and a few odd ones.
OFFSETS = [60, 120, 180, 300, 480, 540, 720, 30, 210, 330, 345, 570, 525, 765, 840, 839, 1, 15, 59]


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_midnights, _midnights, _offsets, _same_instant, _outside, _large])(rng)


def _range(rng, shortest=1, longest=5):
    """(first, last) around an edge, now and then at either end of the allowed dates."""
    length = rng.randint(shortest, longest)
    first = rng.choice(EDGES * 2 + ENDS) + timedelta(days=rng.randint(1 - length, 1))
    first = min(max(first, EARLIEST), LATEST - timedelta(days=length - 1))
    return first, first + timedelta(days=length - 1)


def _instant(day, seconds=0):
    return datetime(day.year, day.month, day.day) + timedelta(seconds=seconds)


def _offset(rng):
    return rng.choice([0, 1, 1, -1, -1]) * rng.choice(OFFSETS)


def _write(rng, utc, offset):
    """The UTC instant as `at`: in local time at this offset, else in UTC, else None if neither date is allowed."""
    for minutes in (offset, 0):
        local = utc + timedelta(minutes=minutes)
        if EARLIEST <= local.date() <= LATEST:
            zone = f"{'-' if minutes < 0 else '+'}{abs(minutes) // 60:02}:{abs(minutes) % 60:02}"
            return local.isoformat() + (zone if minutes else rng.choice(["Z", "Z", "+00:00", "-00:00"]))


def _input(rng, first, last, events):
    """`events` holds (UTC instant, offset, value). An event whose date can't be written is dropped.

    Now and then an event is there twice, exactly the same.
    """
    written = [{"at": _write(rng, utc, offset), "value": value} for utc, offset, value in events]
    written = [event for event in written if event["at"]]
    if written and rng.random() < 0.2:
        written.append(dict(rng.choice(written)))
    rng.shuffle(written)
    return {"events": written, "first_day": first.isoformat(), "last_day": last.isoformat()}


def _any_day(rng, first, last):
    """A day in the range, or the one before or after it."""
    return first + timedelta(days=rng.randint(-1, (last - first).days + 1))


def _midnights(rng):
    """Events at midnight UTC or one second either side, the range's own two ends included."""
    first, last = _range(rng)
    return _input(rng, first, last, [
        (_instant(_any_day(rng, first, last), rng.choice([-1, 0, 0, 1])), _offset(rng), rng.randint(-5, 9))
        for _ in range(rng.randint(1, 8))
    ])


def _offsets(rng):
    """Local times close to local midnight or anywhere in the day, so many offsets change the date."""
    first, last = _range(rng)
    events = []
    for _ in range(rng.randint(1, 8)):
        offset = _offset(rng)
        seconds = rng.choice([0, 1, 86399, rng.randrange(86400), rng.randrange(86400)])
        local = _instant(_any_day(rng, first, last), seconds)
        events.append((local - timedelta(minutes=offset), offset, rng.randint(-5, 9)))
    return _input(rng, first, last, events)


def _same_instant(rng):
    """One or two instants, each written several times with different offsets."""
    first, last = _range(rng)
    events = []
    for _ in range(rng.randint(1, 2)):
        near_midnight = rng.choice([-1, 0, 1])
        utc = _instant(_any_day(rng, first, last), rng.choice([near_midnight, rng.randrange(86400)]))
        for minutes in rng.sample(OFFSETS, rng.randint(2, 4)):
            events.append((utc, rng.choice([-1, 1]) * minutes, rng.randint(1, 9)))
    return _input(rng, first, last, events)


def _outside(rng):
    """No events, or none inside the range: just before it, just after it, or a month or a year away."""
    first, last = _range(rng)
    end = last + timedelta(days=1)
    spots = [_instant(first, seconds) for seconds in (-1, -86400, -365 * 86400)]
    spots += [_instant(end, seconds) for seconds in (0, 1, 30 * 86400)]
    return _input(rng, first, last, [
        (rng.choice(spots), _offset(rng), rng.randint(-5, 9)) for _ in range(rng.randint(0, 3))
    ])


def _large(rng):
    """Realistic sizes: up to 100 events, ranges up to the longest allowed (400 days), large values."""
    first, last = _range(rng, *rng.choice([(1, 31), (1, 31), (300, 400), (400, 400)]))
    size = rng.choice([5, 1000, 1_000_000_000, 10**13])
    span = (last - first).days + 1
    events = []
    for _ in range(rng.randint(0, 99)):
        near_midnight = rng.random() < 0.3
        seconds = rng.choice([-1, 0, 1]) if near_midnight else rng.randrange(86400)
        day = first + timedelta(days=rng.randint(-2, span + 1))
        events.append((_instant(day, seconds), _offset(rng), rng.randint(-size, size)))
    return _input(rng, first, last, events)
