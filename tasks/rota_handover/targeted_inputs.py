"""A rota whose first part is full of days off, swaps and vacant turns, and whose last part often has none of them."""
from datetime import datetime, timedelta

DAY = timedelta(days=1)
MINUTE = timedelta(minutes=1)
NAMES = ["zoe", "ana", "ben", "an", "yan", "cleo", "bea", "max", "kim", "lou", "ida", "tom"]


def text(moment):
    return moment.isoformat(timespec="minutes")


def generate(rng):
    people = rng.sample(NAMES, rng.choice([2, 3, 3, 3, 4, 4, 5, 6]))
    n = len(people)
    turn_days = rng.choice([1, 1, 1, 1, 2, 2, 3, 7])
    handover = rng.choice(["00:00", "00:00", "00:01", "08:00", "09:30", "18:00", "23:59", "12:17"])
    full = rng.randint(4, 8) if turn_days < 7 else rng.randint(2, 3)  # turns with days off and swaps
    calm = rng.randint(n + 2, n + 4) if turn_days < 7 else rng.randint(2, n + 2)
    if rng.random() < 0.1:
        full, calm = full + calm, 0
    turns = full + calm
    first = datetime(rng.randint(2000, 2098), rng.randint(1, 12), rng.randint(1, 28))
    if rng.random() < 0.3:
        first = datetime(rng.choice([2024, 2023, 2000, 2096]), rng.choice([2, 12]), rng.randint(22, 28))
    begin = datetime.fromisoformat(f"{first.date()}T{handover}")
    length = turn_days * DAY
    end = begin + turns * length

    off = set()
    busy_days = full * turn_days  # dates that touch no turn of the calm part
    for _ in range(rng.choice([0, 2, 5, 8]) if turn_days < 7 else rng.randint(0, 5)):
        off.add((rng.choice(people), rng.randrange(busy_days)))
    for _ in range(rng.choice([0, 1, 1, 2])):  # nobody, or only one person, can take a turn on this day
        day, spared = rng.randrange(busy_days), rng.choice([None, None, rng.choice(people)])
        off |= {(person, day) for person in people if person != spared}
    days_off = [{"person": person, "date": (first + day * DAY).date().isoformat()} for person, day in off]
    rng.shuffle(days_off)

    swaps = []
    for _ in range(rng.choice([0, 1, 2, 3])):
        one = rng.randint(1, full)
        other = one + rng.choice([1, n - 1, n - 1, n - 1, n + 1, rng.randint(1, full)])
        if other > full:
            other = rng.randint(1, full)
        if one != other:
            swaps.append(rng.sample([one, other], 2))

    start = begin + rng.choice([0, 0, 1, 61, 600, rng.randrange(1440)]) * MINUTE
    stop = end - rng.choice([0, 0, 1, 90, 600, rng.randrange(1440)]) * MINUTE
    if not start < stop:
        start, stop = begin, end

    covers = []
    minutes = (end - begin) // MINUTE
    for _ in range(rng.choice([0, 1, 2, 3, 4, 6])):
        if covers and rng.random() < 0.6:  # overlaps or touches one there is
            other = rng.choice(covers)
            a = rng.choice([other[1], other[2], other[1] + (other[2] - other[1]) // 2])
        else:
            a = begin + rng.randrange(-300, minutes) * MINUTE
            if rng.random() < 0.3:  # from a change of turn on
                a = begin + rng.randrange(turns) * length
        a = a.replace(second=0, microsecond=0)
        covers.append((rng.choice(people), a, a + rng.choice([1, 30, 45, 61, 200, 1440, rng.randint(1, 2000)]) * MINUTE))
    if rng.random() < 0.15:
        covers.append((rng.choice(people), begin - DAY, end + DAY))
        rng.shuffle(covers)
    covers = [{"person": person, "start": text(a), "end": text(b)} for person, a, b in covers if 2000 <= a.year]
    return {"people": people, "first_day": first.date().isoformat(), "handover": handover, "turn_days": turn_days,
            "turns": turns, "days_off": days_off, "swaps": swaps, "covers": covers,
            "report": {"start": text(start), "end": text(stop)}}
