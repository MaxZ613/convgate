"""Events packed around the UTC midnights of a short range of days, written with every sort of offset."""
from datetime import date, datetime, timedelta

LOW, HIGH = date(1900, 1, 1), date(2100, 12, 31)
SPECIAL = [date(1900, 2, 28), date(2000, 2, 28), date(2024, 2, 28), date(2023, 2, 28), date(2100, 2, 28),
           date(2023, 12, 30), date(1999, 12, 31), date(2024, 3, 30), date(2024, 10, 26), LOW, HIGH - timedelta(days=3)]


def offset(rng):
    """(text, minutes)"""
    kind = rng.randrange(10)
    if kind < 2:
        return rng.choice([("Z", 0), ("+00:00", 0), ("-00:00", 0)])
    if kind < 4:
        size = rng.choice([14 * 60, 13 * 60 + 59, 30, 1, 59])
    else:
        size = rng.randrange(0, 14) * 60 + rng.choice([0, 0, 15, 30, 30, 45, 59, rng.randrange(60)])
    sign = rng.choice("+-")
    return f"{sign}{size // 60:02}:{size % 60:02}", size if sign == "+" else -size


def generate(rng):
    first = rng.choice(SPECIAL) if rng.random() < 0.5 else LOW + timedelta(days=rng.randrange((HIGH - LOW).days))
    length = rng.choice([1, 1, 2, 3, 3, 4, 5, 6, rng.randrange(7, 60), rng.choice([366, 400])])
    last = min(first + timedelta(days=length - 1), HIGH)
    length = (last - first).days + 1
    size = rng.choice([9, 1000, 10**6, 10**13])
    events = []
    for _ in range(rng.choice([0, 6, 12, 25, 40]) if rng.random() < 0.3 else 25):
        # Half of them near an end of the range, so that a wrong day also falls outside it.
        day = rng.choice([0, length]) if rng.random() < 0.4 else rng.randrange(-1, length + 2)
        near = rng.choice([0, 0, -1, 1, -60, 60, rng.randrange(-3600, 3600), rng.randrange(-50400, 50400),
                           rng.randrange(-86400, 86400)])
        utc = datetime(first.year, first.month, first.day) + timedelta(days=day, seconds=near)
        text, minutes = offset(rng)
        local = utc + timedelta(minutes=minutes)
        if LOW <= local.date() <= HIGH:
            value = rng.randint(1, size) * rng.choice([1, 1, 1, -1])
            events.append({"at": local.isoformat() + text, "value": value})
    if events and rng.random() < 0.3:
        events.append(dict(rng.choice(events)))
    rng.shuffle(events)
    return {"events": events, "first_day": first.isoformat(), "last_day": last.isoformat()}
