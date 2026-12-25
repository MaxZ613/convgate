"""Inputs for daily_z: short runs of days with gaps, times next to midnight in many offsets, small totals that repeat."""
from datetime import date, datetime, time, timedelta

OFFSETS = [0, 0, 0, 60, -60, 120, -300, 330, 345, -210, 765, 840, -720]
DAYS = ["2001-01-01", "2004-02-27", "2015-12-30", "2023-02-27", "2024-02-28", "2024-03-30", "2096-02-28", "2097-12-29"]


def written(moment, offset, rng):
    """A UTC moment as local time with an offset in minutes."""
    text = (moment + timedelta(minutes=offset)).isoformat()
    if offset == 0:
        return text + rng.choice(["Z", "Z", "+00:00"])
    return f"{text}{'+' if offset > 0 else '-'}{abs(offset) // 60:02}:{abs(offset) % 60:02}"


def generate(rng):
    first = date.fromisoformat(rng.choice(DAYS)) + timedelta(days=rng.randint(-3, 3))
    if rng.random() < 0.4:
        first = date(2001, 1, 10) + timedelta(days=rng.randrange(35000))
    span, lookback = rng.choice([1, 5, 6, 8, 8, 10, 12]), rng.choice([2, 2, 3, 3, 4, 5, 7])
    busy = rng.choice([0.5, 0.7, 0.85, 1])
    level = rng.random() < 0.4  # nearly every day has the same total, so many baselines are flat
    values = rng.choice([[1, 2], [-1, 0, 1], [0, 3], [-3, -2, -1, 1, 2, 3], [2, 4, 5, 9], [-100, 100, 37]])
    events = []
    for i in range(-lookback - 2, span + 2):
        if rng.random() > busy and i != span - 1:
            continue
        midnight = datetime.combine(first + timedelta(days=i), time())
        plain = level and rng.random() < 0.8
        for _ in range(1 if plain else rng.choice([1, 1, 1, 2, 3])):
            second = rng.choice([0, 0, 86399, 86399, 1800, 84600, rng.randrange(86400), rng.randrange(86400)])
            offset = rng.choice([*OFFSETS, rng.randint(-720, 840)])
            event = {"at": written(midnight + timedelta(seconds=second), offset, rng), "value": values[0] if plain else rng.choice(values)}
            events += [event] * (2 if rng.random() < 0.2 and not plain else 1)  # the same time twice: both count
    rng.shuffle(events)
    if rng.random() < 0.02:
        events = []
    return {"events": [dict(event) for event in events[:70]], "first_day": first.isoformat(),
            "last_day": (first + timedelta(days=span - 1)).isoformat(), "lookback": lookback}
