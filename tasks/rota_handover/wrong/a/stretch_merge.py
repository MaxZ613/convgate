"""Wrong: a stretch ends at every change of turn or cover, even if the person stays the same."""

from datetime import datetime, timedelta
from itertools import groupby

MINUTE = timedelta(minutes=1)


def plan(people, turns, blocked):
    queue = list(range(len(people)))
    planned = []
    for turn in range(turns):
        before = planned[-1] if planned else None
        able = [p for p in queue if p != before and (p, turn) not in blocked]
        if able:
            queue.remove(able[0])
            queue.append(able[0])
        planned.append(able[0] if able else None)
    return planned


def solve(data):
    people = data["people"]
    index = {name: i for i, name in enumerate(people)}
    rota_start = datetime.fromisoformat(f"{data['first_day']}T{data['handover']}")
    length = timedelta(days=data["turn_days"])
    spans = [(rota_start + n * length, rota_start + (n + 1) * length) for n in range(data["turns"])]

    blocked = set()  # (person, turn) for turns that touch one of the person's days off
    for off in data["days_off"]:
        midnight = datetime.fromisoformat(off["date"])
        for turn, (begin, end) in enumerate(spans):
            if begin < midnight + timedelta(days=1) and midnight < end:
                blocked.add((index[off["person"]], turn))

    holder = plan(people, data["turns"], blocked)
    for a, b in data["swaps"]:
        a, b = a - 1, b - 1
        if (holder[a], b) not in blocked and (holder[b], a) not in blocked:
            holder[a], holder[b] = holder[b], holder[a]

    origin = datetime.fromisoformat(data["report"]["start"])
    size = (datetime.fromisoformat(data["report"]["end"]) - origin) // MINUTE
    cells = bytearray(size)
    on_call = []  # who is on call in each turn and then in each cover

    def paint(target, begin, end, value):
        low = min(max((begin - origin) // MINUTE, 0), size)
        high = min(max((end - origin) // MINUTE, 0), size)
        target[low:high] = bytes([value]) * (high - low)

    for person, (begin, end) in zip(holder, spans):
        paint(cells, begin, end, len(on_call))
        on_call.append(person)
    for cover in data["covers"]:
        begin, end = datetime.fromisoformat(cover["start"]), datetime.fromisoformat(cover["end"])
        paint(cells, begin, end, len(on_call))
        on_call.append(index[cover["person"]])

    weights = bytearray([1]) * size
    day = datetime.combine(origin.date(), datetime.min.time())
    while day < origin + size * MINUTE:
        if day.weekday() >= 5:
            paint(weights, day, day + timedelta(days=1), 2)
        day += timedelta(days=1)

    stretches = []
    points = [0] * len(people)
    position = 0
    for value, run in groupby(cells):
        person = on_call[value]
        end = position + sum(1 for _ in run)
        if person is not None:
            points[person] += (sum(weights[position:end]) + 59) // 60
        stretches.append(
            {
                "start": (origin + position * MINUTE).isoformat(timespec="minutes"),
                "end": (origin + end * MINUTE).isoformat(timespec="minutes"),
                "person": None if person is None else people[person],
            }
        )
        position = end

    ranking = sorted(range(len(people)), key=lambda p: (-points[p], p))
    return {"stretches": stretches, "points": [{"person": people[p], "points": points[p]} for p in ranking]}
