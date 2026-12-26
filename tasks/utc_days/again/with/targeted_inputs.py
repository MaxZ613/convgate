"""Allowed inputs for utc_days: events around UTC midnights, with every kind of offset the spec names."""
from datetime import date, datetime, timedelta

LOWEST, HIGHEST = date(1900, 1, 1), date(2100, 12, 31)
BIG = 2**53
DAY = 86400
# Ends of months and years, leap days and missing ones, clock changes, and the ends of the allowed dates.
SPECIAL = [date(*d) for d in (
    (1900, 1, 1), (1900, 2, 28), (1900, 3, 1), (1970, 1, 1), (1969, 12, 31), (1999, 12, 31), (2000, 2, 29), (2000, 3, 1),
    (2023, 2, 28), (2024, 2, 29), (2024, 3, 1), (2024, 3, 10), (2024, 3, 31), (2024, 10, 27), (2024, 11, 3), (2024, 12, 31),
    (2025, 1, 1), (2025, 4, 30), (2038, 1, 19), (2100, 2, 28), (2100, 3, 1), (2100, 12, 31))]


def generate(rng):
    """One input. `rng` is a random.Random."""
    first, last = _range(rng)
    days = (last - first).days + 1
    kind = rng.random()
    count = 0 if kind < 0.02 else rng.randint(1, 4) if kind < 0.08 else rng.randint(60, 100) if kind < 0.12 else rng.randint(9, 16)
    value = _values(rng, count)

    # Seconds from the start of first_day in UTC: both sides of both ends come first, then a mix.
    end = days * DAY
    spots = [rng.choice((0, rng.randint(0, 3540))), end - rng.choice((1, rng.randint(1, 3540))),
             -rng.choice((1, rng.randint(1, 3540))), end + rng.choice((0, rng.randint(0, 3540)))]
    rng.shuffle(spots)
    spots = (spots + [_spot(rng, days) for _ in range(count)])[:count]

    events = []
    for spot in spots:
        at = _write(rng, first, spot)
        if at:
            events.append({"at": at, "value": value()})
    if 2 <= len(events) <= 90:
        if rng.random() < 0.4:
            events.append(dict(rng.choice(events)))
        if rng.random() < 0.4:
            events.append({"at": rng.choice(events)["at"], "value": value()})
    rng.shuffle(events)
    return {"events": events, "first_day": first.isoformat(), "last_day": last.isoformat()}


def _range(rng):
    kind = rng.random()
    if kind < 0.15:
        days = 1
    elif kind < 0.75:
        days = rng.randint(2, 5)
    elif kind < 0.95:
        days = rng.randint(6, 14)
    elif kind < 0.98:
        days = rng.randint(28, 70)
    else:
        days = rng.choice((365, 366, 367, 400))
    if rng.random() < 0.5:
        first = rng.choice(SPECIAL) - timedelta(days=rng.randrange(days))
    else:
        first = date(1901, 1, 1) + timedelta(days=rng.randrange(198 * 365))
    first = min(max(first, LOWEST), HIGHEST - timedelta(days=days - 1))
    return first, first + timedelta(days=days - 1)


def _values(rng, count):
    """Mostly small values of both signs, sometimes ones whose sums come near 2^53."""
    kind = rng.random()
    if kind < 0.1:
        top = (BIG - 10000) // (count + 2)
        return lambda: rng.choice((-1, 1)) * rng.randint(top // 2, top)
    if kind < 0.2:
        return lambda: rng.randint(1, 999)
    return lambda: 0 if rng.random() < 0.03 else rng.choice((-1, 1, 1)) * rng.randint(2, 999)


def _spot(rng, days):
    """A moment, mostly within an hour or a few hours of some UTC midnight."""
    midnight = rng.choice((0, days, rng.randint(0, days), rng.randint(0, days))) * DAY
    kind = rng.random()
    if kind < 0.2:
        return midnight + rng.choice((0, 0, -1, 1))
    if kind < 0.55:
        return midnight + rng.randint(-3540, 3540)
    if kind < 0.85:
        return midnight + rng.randint(-14 * 3600, 14 * 3600)
    return rng.randint(-2 * DAY, (days + 2) * DAY)


def _offset(rng):
    """An offset as (sign, minutes)."""
    sign, kind = rng.choice("+--"), rng.random()
    if kind < 0.12:
        return sign, 0
    if kind < 0.3:
        return sign, rng.choice((1, 15, 30, 45, 59, rng.randint(1, 59)))
    if kind < 0.4:
        return sign, rng.choice((14 * 60, 13 * 60 + 59, 13 * 60, 12 * 60 + 45))
    if kind < 0.55:
        return sign, rng.randint(1, 14) * 60
    return sign, rng.randint(0, 13) * 60 + rng.choice((15, 30, 45, 59, rng.randint(1, 59)))


def _write(rng, first, spot):
    """The moment `spot` seconds after the start of `first` in UTC as an `at`, or None if no allowed date fits."""
    utc = datetime(first.year, first.month, first.day) + timedelta(seconds=spot)
    choices = [("Z", 0)] if rng.random() < 0.15 else [_offset(rng), _offset(rng), ("+", 840), ("-", 840), ("Z", 0)]
    for sign, minutes in choices:
        local = utc + timedelta(minutes=-minutes if sign == "-" else minutes)
        if LOWEST <= local.date() <= HIGHEST:
            return local.isoformat() + ("Z" if sign == "Z" else f"{sign}{minutes // 60:02}:{minutes % 60:02}")
    return None
