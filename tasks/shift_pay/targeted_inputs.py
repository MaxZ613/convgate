"""Inputs for shift_pay, made to sit on the edges of the rules of spec.md."""
from datetime import datetime, timedelta

IDS = ["b", "a", "a1", "ab", "1", "10", "2", "b0", "z", "9a"]


def generate(rng):
    # Everything is worked out in site time first, from the start of a Sunday
    if rng.random() < 0.2:
        sunday = datetime(rng.randint(2001, 2097), *rng.choice([(1, 2), (12, 31), (3, 1)]))
    else:
        sunday = datetime(2001, 1, 1) + timedelta(rng.randrange(35000))
    sunday -= timedelta(sunday.isoweekday() % 7)
    offset = rng.choice([0, 60, -60, 330, -210, 720, 840, -720, 345, -300, -480, 540, rng.randint(-720, 840)])

    after = rng.choice([60, 120, 240, 360, 360, 480, rng.randint(60, 600), 1440])
    pause = rng.choice([0, 15, 30, 30, 45, 60, rng.randint(1, 60)])
    limit = rng.choice([0, 60, 300, 480, 600, 900, 1200, 1500, 2400, 10080])
    percents = rng.sample([0, 10, 25, 50, 75, 100, 150, 200], 3)
    if rng.random() < 0.1:
        percents[1] = percents[0]
    holidays = {n for n in range(-9, 10) if rng.random() < 0.2}

    employees, shifts = [], []
    names = rng.sample(IDS, rng.randint(3, 4))
    for name in names:
        employees.append({"id": name, "rate": rng.choice([1, 7, 30, 45, 90, 1530, 1999, 2001, 2345, 20000, rng.randint(1, 3000)])})
        # most work lies around the start of a week, where the days before and after it both matter
        now = 1440 * rng.choice([-3, -2, -1, -1, 0]) + rng.choice([0, 300, 480, 1200, 1320])
        for _ in range(rng.randint(4, 8)):
            spot = rng.random()
            if spot < 0.45:  # begin at an edge of the day or the night, or a minute next to it
                edge = rng.choice([0, 360, 1320, 1320]) + rng.choice([0, 0, 0, -1, 1])
                now += (edge - now) % 1440
            elif spot < 0.85:
                now += rng.choice([1, 30, 480, 600, 720, rng.randint(1, 900)])
            length = rng.choice([after, after, after + 1, after - 1, after + pause, after + pause + 1, 1, 2, 480, 540, 1440,
                                 rng.randint(1, 1440), rng.randint(1, 600), rng.randint(1, 600)])
            if rng.random() < 0.15:  # end at an edge
                length = (rng.choice([0, 360, 1320]) - now) % 1440 or 1440
            length = min(max(length, 1), 1440)
            shifts.append({"employee": name, "start": now, "end": now + length})
            now += length
    if rng.random() < 0.3:
        employees.append({"id": rng.choice([name for name in IDS if name not in names]), "rate": 100})
    for shift in shifts:
        for key in ("start", "end"):
            shift[key] = (sunday + timedelta(minutes=shift[key] - offset)).strftime("%Y-%m-%dT%H:%MZ")
    holidays = [(sunday + timedelta(n)).strftime("%Y-%m-%d") for n in sorted(holidays)]
    for rows in (employees, shifts, holidays):
        rng.shuffle(rows)
    return {"site": {"utc_offset": f"{'-' if offset < 0 else '+'}{abs(offset) // 60:02}:{abs(offset) % 60:02}", "holidays": holidays},
            "rules": {"break_after": after, "break_minutes": pause, "weekly_limit": limit, "night_percent": percents[0],
                      "overtime_percent": percents[1], "holiday_percent": percents[2]},
            "employees": employees, "shifts": shifts}
