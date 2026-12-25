"""Give out the reported time from the last cover back to the first, and what is left to the turns; all in minutes."""

from datetime import date

DAY = 1440


def minute_of(stamp):
    day, clock = stamp.split("T")
    hours, minutes = clock.split(":")
    return date.fromisoformat(day).toordinal() * DAY + int(hours) * 60 + int(minutes)


def stamp_of(minute):
    day, rest = divmod(minute, DAY)
    return f"{date.fromordinal(day).isoformat()}T{rest // 60:02d}:{rest % 60:02d}"


def weekend_minutes_before(minute):
    """Saturday and Sunday minutes since the start of ordinal day 1, which was a Monday."""
    weeks, rest = divmod(minute - DAY, 7 * DAY)
    return weeks * 2 * DAY + max(0, rest - 5 * DAY)


def take(gaps, start, end):
    """Split off the parts of the free gaps between start and end. Return these parts and the gaps that remain."""
    taken, remaining = [], []
    for low, high in gaps:
        s, e = max(low, start), min(high, end)
        if s >= e:
            remaining.append((low, high))
            continue
        taken.append((s, e))
        remaining += [(a, b) for a, b in ((low, s), (e, high)) if a < b]
    return taken, remaining


def solve(data):
    people = data["people"]
    begin = minute_of(f"{data['first_day']}T{data['handover']}")
    length = data["turn_days"] * DAY
    off = {name: [] for name in people}
    for entry in data["days_off"]:
        off[entry["person"]].append(date.fromisoformat(entry["date"]).toordinal())

    def free(name, turn):
        first = (begin + turn * length) // DAY
        last = (begin + (turn + 1) * length - 1) // DAY
        return all(day < first or day > last for day in off[name])

    # The queue is in order of the last turn planned; before that, in the order of `people`.
    last_turn = {name: place - len(people) for place, name in enumerate(people)}
    holder = {}
    for turn in range(data["turns"]):
        able = [name for name in people if last_turn[name] != turn - 1 or turn == 0]
        able = [name for name in able if free(name, turn)]
        if able:
            holder[turn] = min(able, key=last_turn.get)
            last_turn[holder[turn]] = turn

    for a, b in data["swaps"]:
        moved = {}
        if a - 1 in holder:
            moved[b - 1] = holder[a - 1]
        if b - 1 in holder:
            moved[a - 1] = holder[b - 1]
        if all(free(name, turn) for turn, name in moved.items()):
            holder.pop(a - 1, None)
            holder.pop(b - 1, None)
            holder.update(moved)

    gaps = [(minute_of(data["report"]["start"]), minute_of(data["report"]["end"]))]
    pieces = []
    for cover in reversed(data["covers"]):
        taken, gaps = take(gaps, minute_of(cover["start"]), minute_of(cover["end"]))
        pieces += [(s, e, cover["person"]) for s, e in taken]
    for turn in range(data["turns"]):
        taken, gaps = take(gaps, begin + turn * length, begin + (turn + 1) * length)
        pieces += [(s, e, holder.get(turn)) for s, e in taken]
    pieces.sort(key=lambda piece: piece[0])

    stretches = []
    while pieces:
        start, end, person = pieces.pop(0)
        while pieces and pieces[0][2] == person:
            end = pieces.pop(0)[1]
        stretches.append((start, end, person))

    points = dict.fromkeys(people, 0)
    for start, end, person in stretches:
        if person is not None:
            weighted = end - start + weekend_minutes_before(end) - weekend_minutes_before(start)
            points[person] += -(-weighted // 60)
    return {
        "stretches": [{"start": stamp_of(s), "end": stamp_of(e), "person": p} for s, e, p in stretches],
        "points": [{"person": p, "points": points[p]} for p in sorted(people, key=points.get, reverse=True)],
    }
