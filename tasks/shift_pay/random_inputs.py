"""The graders' random inputs: plain ranges, written from spec.md before any solution existed.

Nothing here aims at midnights, limits or half cents, on purpose. Don't tune it to catch more.
"""
from datetime import datetime, timedelta


def generate(rng):
    """One input. `rng` is a random.Random."""
    first = datetime(2024, 1, 1) + timedelta(days=rng.randint(0, 365))
    employees = [{"id": f"emp{n}", "rate": rng.randint(1200, 6000)} for n in range(1, rng.randint(1, 3) + 1)]
    shifts = []
    for employee in employees:
        at = first + timedelta(minutes=rng.randint(0, 1440))
        for _ in range(rng.randint(0, 10)):
            end = at + timedelta(minutes=rng.randint(120, 720))
            shifts.append({"employee": employee["id"], "start": _write(at), "end": _write(end)})
            at = end + timedelta(minutes=rng.randint(480, 1440))
    rng.shuffle(shifts)
    holidays = {(first + timedelta(days=rng.randint(0, 20))).date().isoformat() for _ in range(rng.randint(0, 2))}
    return {
        "site": {
            "utc_offset": rng.choice([f"+{rng.randint(0, 13):02}:{rng.choice([0, 30]):02}", f"-{rng.randint(1, 11):02}:00"]),
            "holidays": sorted(holidays),
        },
        "rules": {
            "break_after": rng.randint(240, 540),
            "break_minutes": rng.randint(15, 60),
            "weekly_limit": rng.randint(1200, 2700),
            "night_percent": rng.randint(0, 50),
            "overtime_percent": rng.randint(0, 100),
            "holiday_percent": rng.randint(0, 150),
        },
        "employees": employees,
        "shifts": shifts,
    }


def _write(at):
    return at.strftime("%Y-%m-%dT%H:%MZ")
