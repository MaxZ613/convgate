"""Wrong: the points of a stretch that reaches outside the reported time are worked out from the whole stretch."""
from bisect import bisect_right
from collections import defaultdict
from datetime import date, datetime, timedelta
from itertools import groupby


def solve(data):
    first = datetime.fromisoformat(f"{data['first_day']}T{data['handover']}")
    starts = [first + timedelta(days=data["turn_days"] * n) for n in range(data["turns"] + 1)]
    off = defaultdict(set)
    for entry in data["days_off"]:
        off[entry["person"]].add(date.fromisoformat(entry["date"]))

    def free(person, turn):
        """Turns are numbered from 0 here."""
        last_day = (starts[turn + 1] - timedelta(minutes=1)).date()
        return not any(starts[turn].date() <= day <= last_day for day in off[person])

    queue = data["people"][:]
    holders = []
    for turn in range(data["turns"]):
        for place, person in enumerate(queue):
            if free(person, turn) and holders[-1:] != [person]:
                queue.append(queue.pop(place))
                holders.append(person)
                break
        else:
            holders.append(None)

    for x, y in data["swaps"]:
        x, y = x - 1, y - 1
        moves = [(holders[x], y), (holders[y], x)]
        if all(person is None or free(person, turn) for person, turn in moves):
            for person, turn in moves:
                holders[turn] = person

    begin, end = starts[0], starts[-1]
    covers = [(datetime.fromisoformat(c["start"]), datetime.fromisoformat(c["end"]), c["person"]) for c in data["covers"]]
    cuts = {begin, end, *starts}
    for a, b, _ in covers:
        cuts |= {a, b}
    midnight = datetime(begin.year, begin.month, begin.day)
    while midnight < end:
        cuts.add(midnight)
        midnight += timedelta(days=1)
    cuts = sorted(cut for cut in cuts if begin <= cut <= end)

    pieces = []
    for a, b in zip(cuts, cuts[1:]):
        person = holders[bisect_right(starts, a) - 1]
        for from_, to, name in covers:
            if from_ <= a < to:
                person = name
        minutes = int((b - a).total_seconds()) // 60
        pieces.append((person, a, b, minutes * 2 if a.isoweekday() > 5 else minutes))

    report_start = datetime.fromisoformat(data["report"]["start"])
    report_end = datetime.fromisoformat(data["report"]["end"])
    stretches = []
    points = {person: 0 for person in data["people"]}
    for person, group in groupby(pieces, key=lambda piece: piece[0]):
        group = list(group)
        start, stop = max(group[0][1], report_start), min(group[-1][2], report_end)
        if start >= stop:
            continue
        stretches.append({
            "start": start.strftime("%Y-%m-%dT%H:%M"), "end": stop.strftime("%Y-%m-%dT%H:%M"), "person": person,
        })
        if person is not None:
            whole, rest = divmod(sum(piece[3] for piece in group), 60)
            points[person] += whole + (rest > 0)
    table = sorted(points.items(), key=lambda pair: pair[1], reverse=True)
    return {"stretches": stretches, "points": [{"person": person, "points": n} for person, n in table]}
