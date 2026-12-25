"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at month ends, gaps or moved dates that matter, on purpose. Don't tune it to catch more.
"""
from datetime import date, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    begin = date(2024, 1, 1) + timedelta(days=rng.randint(0, 700))
    days = rng.randint(1, 62)

    def day():
        return (begin + timedelta(days=rng.randint(-60, days + 20))).isoformat()

    def days_list(most):
        return sorted({day() for _ in range(rng.randint(0, most))})

    rooms = [{"name": name, "gap": rng.randint(0, 30)} for name in ("oak", "elm", "ash")[: rng.randint(1, 3)]]
    series = []
    for number in range(rng.randint(0, 8)):
        repeat = rng.choice(["weekly", "monthly"])
        series.append({
            "id": "abcdefgh"[number],
            "room": rng.choice(rooms)["name"],
            "priority": rng.randint(1, 9),
            "first": day(),
            "repeat": repeat,
            "every": rng.randint(1, 4),
            "weekdays": sorted(rng.sample(range(1, 8), rng.randint(1, 5))) if repeat == "weekly" else [],
            "times": rng.choice([None, rng.randint(1, 30)]),
            "stop": rng.choice([None, day()]),
            "start": _time(rng),
            "minutes": rng.randint(15, 240),
            "skip": days_list(3),
            "moves": [{"date": old, "to_date": day(), "to_start": _time(rng)} for old in days_list(3)],
        })
    return {
        "from": begin.isoformat(), "to": (begin + timedelta(days=days - 1)).isoformat(), "closed": days_list(5),
        "rooms": rooms, "series": series,
    }


def _time(rng):
    return f"{rng.randint(7, 19):02}:{rng.randint(0, 59):02}"
