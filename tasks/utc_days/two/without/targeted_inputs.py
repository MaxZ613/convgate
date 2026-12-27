"""Inputs aimed at the rules of spec.md: UTC days, signs and minutes of offsets, both ends of the range, the calendar."""
from datetime import date, datetime, timedelta

LOWEST, HIGHEST = date(1900, 1, 1), date(2100, 12, 31)
PLACES = [date(1900, 1, 1), date(1900, 3, 1), date(1969, 12, 31), date(1970, 1, 1), date(1999, 12, 31), date(2000, 2, 29),
          date(2023, 3, 1), date(2023, 12, 31), date(2024, 2, 29), date(2024, 3, 10), date(2024, 3, 31), date(2024, 11, 3),
          date(2100, 2, 28), date(2100, 12, 31)]
# Minutes east of UTC.
OFFSETS = [-840, -839, -765, -720, -570, -300, -210, -90, -59, -30, -1, 1, 30, 59, 60, 90, 330, 345, 540, 765, 780, 839, 840]
# Seconds from a UTC midnight.
NEAR = [0, 0, 0, -1, -1, -1, 1, 59, -60, 900, -900, 2700, -2700, 5400, -5400]


def _write(rng, utc, offset):
    """The UTC moment as `at` text with that offset, or None if its written date is not allowed."""
    local = utc + timedelta(minutes=offset)
    if not LOWEST <= local.date() <= HIGHEST:
        return None
    if offset == 0:
        return local.isoformat() + rng.choice(["Z", "Z", "+00:00", "-00:00"])
    hours, minutes = divmod(abs(offset), 60)
    return f"{local.isoformat()}{'-' if offset < 0 else '+'}{hours:02}:{minutes:02}"


def _offset(rng):
    kind = rng.random()
    return 0 if kind < 0.2 else rng.choice(OFFSETS) if kind < 0.8 else rng.randint(-840, 840)


def _range(rng):
    kind = rng.random()
    if kind < 0.15:
        days = 1
    elif kind < 0.9:
        days = rng.randint(2, 7)
    elif kind < 0.98:
        days = rng.randint(28, 70)
    else:
        days = rng.randint(366, 400)
    if rng.random() < 0.65:
        near = rng.choice(PLACES)
    else:
        near = LOWEST + timedelta(days=rng.randrange((HIGHEST - LOWEST).days + 1))
    first = near.toordinal() - rng.randrange(days)
    first = min(max(first, LOWEST.toordinal()), HIGHEST.toordinal() - days + 1)
    return date.fromordinal(first), date.fromordinal(first + days - 1)


def generate(rng):
    """One input. `rng` is a random.Random."""
    first, last = _range(rng)
    start = datetime(first.year, first.month, first.day)
    days = (last - first).days + 1
    end = start + timedelta(days=days)
    second = timedelta(seconds=1)
    moments = []
    if rng.random() < 0.95:
        # Both sides of both ends of the range, with offsets in both directions.
        for moment in (start - second, start, end - second, end):
            moments += [(moment, rng.choice([o for o in OFFSETS if o < 0])), (moment, rng.choice([o for o in OFFSETS if o > 0]))]
        moments += [(rng.choice([start, end - second]), 0), (rng.choice([start - second, end]), 0)]
        # Midnights inside the range, and any time on or around it.
        for _ in range(rng.choice([4, 8, 8, 12, 60])):
            midnight = start + timedelta(days=rng.randint(0, days))
            moments.append((midnight + timedelta(seconds=rng.choice(NEAR)), _offset(rng)))
        for _ in range(rng.randint(1, 6)):
            moments.append((start + timedelta(seconds=rng.randrange(-3 * 86400, (days + 3) * 86400)), _offset(rng)))
        # The same month and day in another year.
        moments.append((start + timedelta(days=rng.choice([-366, -365, 365, 366]), hours=12), 0))
    size = rng.choice([100, 1000, 1000, 10**13])
    events = []
    for moment, offset in moments:
        if at := _write(rng, moment, offset):
            events.append({"at": at, "value": rng.choice([-1, 1, 1]) * rng.randint(0 if rng.random() < 0.05 else 1, size)})
    if events:
        events += [dict(rng.choice(events)) for _ in range(2)]
    rng.shuffle(events)
    return {"events": events, "first_day": first.isoformat(), "last_day": last.isoformat()}
