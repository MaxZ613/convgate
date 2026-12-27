"""Targeted inputs for daily_z: one allowed input per call, every choice made through `rng`."""
from datetime import date, datetime, time, timedelta

OFFSETS = ["Z", "Z", "+00:00", "-00:00", "+14:00", "-12:00", "+05:30", "-03:30", "+05:45", "-09:30", "+02:00", "-05:00",
           "+09:00", "-08:00", "+00:30", "-00:45", "+12:45", "-11:59", "+13:59", "+00:01", "-00:01"]
LANDMARKS = [date(2024, 2, 29), date(2023, 3, 1), date(2000, 2, 29), date(2023, 12, 31), date(2025, 1, 1),
             date(2024, 3, 10), date(2024, 11, 3), date(2024, 3, 31), date(2025, 10, 26), date(2096, 2, 29)]


def generate(rng):
    kind = rng.random()
    if kind < 0.04:
        lookback = rng.randint(20, 60)
    else:
        lookback = rng.choice([2, 3, 3, 4, 4, 5, 6, 7])
    totals = _timeline(rng, lookback)
    # The output starts once a baseline can be full, and ends just before the last day with events.
    begin = lookback + rng.randint(1, 2)
    end = max(begin, max(totals) - rng.randint(0, 2))
    if 0.04 <= kind < 0.07:
        end = begin
    elif 0.07 <= kind < 0.09:
        end = begin + rng.randint(60, 99)
    end = min(end, begin + 99)

    where = rng.random()
    if where < 0.03:
        origin = date(2000, 1, 1) - timedelta(days=rng.randint(0, begin))
    elif where < 0.06:
        origin = date(2099, 12, 31) - timedelta(days=end)
    elif where < 0.6:
        origin = rng.choice(LANDMARKS) - timedelta(days=rng.randint(begin, max(begin, min(end, begin + 12))))
    else:
        origin = date(2001, 1, 1) + timedelta(days=rng.randint(0, 35000))

    events = []
    if kind < 0.99:
        for i, total in totals.items():
            events += _day(rng, origin + timedelta(days=i), total)
    rng.shuffle(events)
    return {"events": events[:100], "first_day": (origin + timedelta(days=begin)).isoformat(),
            "last_day": (origin + timedelta(days=end)).isoformat(), "lookback": lookback}


def _timeline(rng, lookback):
    """{day number: total}, in stretches of varied totals, of equal totals and of hardly any events."""
    size = rng.choice([4, 12, 12, 40, 100, 150])
    gap = rng.choice([0.15, 0.3, 0.3, 0.45])
    if lookback >= 20:
        stretches = ["varied", "varied"]
    else:
        stretches = ["varied", "level", rng.choice(["varied", "sparse", "level"])]
        rng.shuffle(stretches)
    totals, day = {}, 0
    for stretch in stretches:
        length = lookback + rng.randint(1, 3)
        if stretch == "varied":
            for i in range(length + 1):
                if rng.random() >= gap:
                    totals[day + i] = 0 if rng.random() < 0.12 else rng.randint(-size, size)
            day += length + 1
        elif stretch == "level":
            level = rng.choice([0, rng.randint(-size, size), rng.randint(1, size)])
            for i in range(length):
                if i in (0, length - 1) or rng.random() >= gap:
                    totals[day + i] = level
            totals[day + length] = level + rng.choice([-1, 1]) * rng.randint(1, size)
            day += length + 1
        else:
            for i in {0, rng.randint(1, lookback), lookback + 1}:
                totals[day + i] = rng.randint(-size, size)
            day += lookback + 2
    totals.setdefault(day, rng.randint(-size, size))
    return totals


def _day(rng, day, total):
    """Events of one UTC day that add up to `total`, some with the same `at`."""
    shape = rng.random()
    if abs(total) > 100 and shape < 0.6:
        shape = 0.7
    if shape < 0.6:
        values = [total]
    elif shape < 0.8:
        part = rng.randint(max(-100, total - 100), min(100, total + 100)) if abs(total) <= 200 else None
        values = [part, total - part] if part is not None else []
    else:
        low, high = -(-(total - 100) // 2), (total + 100) // 2
        part = rng.randint(max(-100, low), min(100, high)) if max(-100, low) <= min(100, high) else None
        values = [part, part, total - 2 * part] if part is not None else []
    if not values:
        values = [100 if total > 0 else -100] * (abs(total) // 100) + [total - (abs(total) // 100) * (100 if total > 0 else -100)]
    at = _at(rng, day)
    events = []
    for n, value in enumerate(values):
        if n and rng.random() < 0.35:
            at = _at(rng, day)
        if at is None:
            return []
        events.append({"at": at, "value": value})
    return events


def _at(rng, day):
    """A time on the UTC day `day`, often close to its edges, or None if no allowed time was found."""
    pick = rng.random()
    if pick < 0.15:
        second = 0
    elif pick < 0.3:
        second = 86399
    elif pick < 0.5:
        second = rng.randint(0, 3599)
    elif pick < 0.7:
        second = rng.randint(82800, 86399)
    else:
        second = rng.randint(0, 86399)
    moment = datetime.combine(day, time()) + timedelta(seconds=second)
    for offset in [rng.choice(OFFSETS), "Z", "+14:00", "-12:00"]:
        local = moment
        if offset != "Z":
            shift = timedelta(hours=int(offset[1:3]), minutes=int(offset[4:6]))
            local = moment + shift if offset[0] == "+" else moment - shift
        if 2000 <= local.year <= 2099:
            return local.isoformat() + offset
    return None
