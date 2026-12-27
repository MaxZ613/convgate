"""Inputs for utc_days: events close to midnight UTC, at both ends of the day range, with all kinds of offsets."""
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
DAY = 86400
ZERO = ("Z", "+00:00", "-00:00")
OFFSETS = (840, -840, 839, -839, 825, -765, 720, -720, 660, 570, 345, 330, -210, -570, -300, 60, -60, 59, -59, 45, -45,
           30, -30, 1, -1)
STARTS = ("2024-02-27", "2023-02-27", "2000-02-27", "1900-02-27", "2100-02-26", "2024-12-29", "1999-12-30",
          "1969-12-30", "2024-03-08", "2024-11-01", "2024-03-30", "2025-10-24", "2024-04-29", "1900-01-01")


def _spell(rng, utc):
    """An instant, given as its UTC date and time, in an allowed way of writing it; None if there is none."""
    for _ in range(20):
        kind = rng.random()
        offset = 0 if kind < 0.15 else rng.choice(OFFSETS) if kind < 0.65 else rng.randint(-840, 840)
        local = utc + timedelta(minutes=offset)
        if LOW <= local.date() <= HIGH:
            sign, size = "-" if offset < 0 else "+", abs(offset)
            return local.isoformat() + (f"{sign}{size // 60:02}:{size % 60:02}" if offset else rng.choice(ZERO))
    return None


def _seconds(rng):
    """How long after a midnight, or how long before it less one second."""
    return rng.choice((0, 0, rng.randrange(60), rng.randrange(3600), rng.randrange(3600), rng.randrange(14 * 3600)))


def _near(rng, midnight, after):
    return midnight + timedelta(seconds=_seconds(rng) if after else -1 - _seconds(rng))


def _start(rng, days):
    kind = rng.random()
    if kind < 0.5:
        return min(date.fromisoformat(rng.choice(STARTS)), HIGH - timedelta(days=days - 1))
    if kind < 0.55:
        return HIGH - timedelta(days=days - 1)
    return LOW + timedelta(days=rng.randrange((HIGH - LOW).days - days + 2))


def _elsewhere(rng, day):
    """The same day of the month in another month or year, where there is one."""
    year, month = rng.choice(((day.year + rng.choice((-1, 1)), day.month), (day.year, rng.randint(1, 12))))
    try:
        other = date(year, month, day.day)
    except ValueError:
        return day
    return other if LOW <= other <= HIGH else day


def generate(rng):
    kind = rng.random()
    days = (1 if kind < 0.12 else rng.randint(2, 3) if kind < 0.27 else rng.randint(4, 10) if kind < 0.9
            else rng.randint(20, 45) if kind < 0.97 else rng.randint(365, 400))
    first = _start(rng, days)
    last = first + timedelta(days=days - 1)
    opening = datetime(first.year, first.month, first.day)
    closing = opening + timedelta(days=days)

    size = rng.random()
    extra = rng.randint(50, 90) if size < 0.03 else rng.randint(3, 9)
    times = [_near(rng, midnight, after) for midnight in (opening, closing) for after in (False, True)]
    for _ in range(extra):
        what = rng.random()
        if what < 0.6:
            times.append(_near(rng, opening + timedelta(days=rng.randint(0, days)), rng.random() < 0.5))
        elif what < 0.85:
            times.append(opening + timedelta(seconds=rng.randrange(-2 * DAY, (days + 2) * DAY)))
        else:
            day = _elsewhere(rng, first + timedelta(days=rng.randrange(days)))
            times.append(datetime(day.year, day.month, day.day) + timedelta(seconds=rng.randrange(DAY)))
    if size > 0.97:
        times = []

    top = (2**53 - 1) // 100 if rng.random() < 0.05 else 999
    events = []
    for utc in times:
        at = _spell(rng, utc)
        if at:
            events.append({"at": at, "value": rng.randint(1, top) * rng.choice((1, 1, -1))})
    if events and rng.random() < 0.3:
        events.append(dict(rng.choice(events)))
    if events and rng.random() < 0.1:
        rng.choice(events)["value"] = 0
    rng.shuffle(events)
    return {"events": events, "first_day": first.isoformat(), "last_day": last.isoformat()}
