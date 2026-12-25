"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import datetime, timedelta

DAY = timedelta(days=1)


def reference(data):
    people = data["people"]
    first = datetime.fromisoformat(data["first_day"] + "T" + data["handover"])
    length = data["turn_days"] * DAY
    days_off = {(off["person"], off["date"]) for off in data["days_off"]}

    def free(person, turn):
        """Turns are numbered from 0 here."""
        start = first + turn * length
        end = start + length
        day = start.replace(hour=0, minute=0)
        while day < end:
            if (person, day.date().isoformat()) in days_off:
                return False
            day += DAY
        return True

    queue, rota = list(people), []
    for turn in range(data["turns"]):
        before = rota[-1] if rota else None
        chosen = next((person for person in queue if person != before and free(person, turn)), None)
        rota.append(chosen)
        if chosen is not None:
            queue.remove(chosen)
            queue.append(chosen)

    for one, other in data["swaps"]:
        a, b = one - 1, other - 1
        if (rota[a] is None or free(rota[a], b)) and (rota[b] is None or free(rota[b], a)):
            rota[a], rota[b] = rota[b], rota[a]

    start, end = (datetime.fromisoformat(data["report"][key]) for key in ("start", "end"))
    duty = [(first + turn * length, first + (turn + 1) * length, person) for turn, person in enumerate(rota)]
    for cover in data["covers"]:
        a, b = datetime.fromisoformat(cover["start"]), datetime.fromisoformat(cover["end"])
        left = [(s, min(e, a), who) for s, e, who in duty if s < a]
        right = [(max(s, b), e, who) for s, e, who in duty if e > b]
        duty = [*left, (a, b, cover["person"]), *right]

    stretches = []
    for s, e, who in duty:
        s, e = max(s, start), min(e, end)
        if s >= e:
            continue
        if stretches and stretches[-1][2] == who:
            stretches[-1][1] = e
        else:
            stretches.append([s, e, who])

    points = dict.fromkeys(people, 0)
    for s, e, who in stretches:
        if who is not None:
            points[who] += -(-_counted_minutes(s, e) // 60)
    ranking = sorted(people, key=lambda person: -points[person])
    return {
        "stretches": [{"start": _text(s), "end": _text(e), "person": who} for s, e, who in stretches],
        "points": [{"person": person, "points": points[person]} for person in ranking],
    }


def _counted_minutes(start, end):
    total = 0
    while start < end:
        midnight = start.replace(hour=0, minute=0) + DAY
        stop = min(end, midnight)
        total += (stop - start) // timedelta(minutes=1) * (2 if start.weekday() >= 5 else 1)
        start = stop
    return total


def _text(time):
    return time.isoformat(timespec="minutes")


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not dict or output.keys() != expected.keys():
        return "not an object with the keys stretches and points"
    for name, rows in expected.items():
        if type(output[name]) is not list or len(output[name]) != len(rows):
            return f"{name}: not a list of {len(rows)} entries"
        for i, (got, want) in enumerate(zip(output[name], rows)):
            if type(got) is not dict or got.keys() != want.keys():
                return f"{name} {i}: not an object with the right keys"
            for key in want:
                if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                    return f"{name} {i}: {key} is not {want[key]}"
    return None
