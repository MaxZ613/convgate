"""Wrong: the good minutes between the joined stretches of an incident are not counted as down time."""
from datetime import datetime, timedelta
from itertools import chain

FORMAT = "%Y-%m-%d %H:%M"
MINUTE = timedelta(minutes=1)


def parse(text):
    return datetime.strptime(text, FORMAT)


def union(spans):
    result = []
    for start, stop in sorted(spans):
        if result and start <= result[-1][1]:
            result[-1] = (result[-1][0], max(stop, result[-1][1]))
        else:
            result.append((start, stop))
    return result


def overlap(a, b):
    return max(0, (min(a[1], b[1]) - max(a[0], b[0])) // MINUTE)


def find_incidents(data):
    by_probe = {}
    for report in data["reports"]:
        by_probe.setdefault(report["probe"], []).append((parse(report["start"]), parse(report["end"]) + MINUTE))
    steps = []
    for spans in by_probe.values():
        for start, stop in union(spans):
            steps += [(start, 1), (stop, -1)]
    steps.sort()
    incidents, depth, begun = [], 0, None
    for moment, step in steps:
        depth += step
        if depth >= data["quorum"] and begun is None:
            begun = moment
        elif depth < data["quorum"] and begun is not None:
            if incidents and begun - incidents[-1][-1][1] <= data["join_gap"] * MINUTE:
                incidents[-1].append((begun, moment))
            else:
                incidents.append([(begun, moment)])
            begun = None
    return [stretches for stretches in incidents if stretches[-1][1] - stretches[0][0] >= data["min_length"] * MINUTE]


def solve(data):
    incidents = find_incidents(data)
    windows = union(
        (parse(w["start"]), parse(w["end"])) for w in data["maintenance"]
        if parse(w["start"]) - parse(w["announced"]) >= timedelta(hours=data["notice"])
    )

    begin = datetime.strptime(data["first_month"], "%Y-%m")
    rows, all_service, all_down = [], 0, 0
    for _ in range(data["months"]):
        stop = (begin + timedelta(days=31)).replace(day=1)
        month = (begin, stop)
        excused, left = [], data["allowance"]
        for window in windows:
            size = min(left, overlap(window, month))
            if size:
                start = max(window[0], begin)
                excused.append((start, start + size * MINUTE))
                left -= size
        down = 0
        for stretch in chain.from_iterable(incidents):
            inside = (max(stretch[0], begin), min(stretch[1], stop))
            if inside[0] < inside[1]:
                down += overlap(inside, month) - sum(overlap(inside, span) for span in excused)
        service = (stop - begin) // MINUTE - (data["allowance"] - left)
        rows.append({
            "month": begin.strftime("%Y-%m"),
            "incidents": sum(begin <= stretches[0][0] < stop for stretches in incidents),
            "excused": data["allowance"] - left,
            "down": down,
            "availability": (service - down) * 100000 // service if service else None,
        })
        all_service += service
        all_down += down
        begin = stop
    overall = (all_service - all_down) * 100000 // all_service if all_service else None
    return {"months": rows, "overall": overall}
