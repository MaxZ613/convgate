"""Wrong: excused minutes are taken out of the bad ones before incidents are formed."""
from datetime import datetime, timedelta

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


def without(span, holes):
    """The pieces of a span that are left between the holes, which are sorted and disjoint."""
    start, stop = span
    for a, b in holes:
        if a < stop and b > start:
            if a > start:
                yield start, a
            start = b
    if start < stop:
        yield start, stop


def excused_spans(data, months):
    """The excused time of each month."""
    windows = union(
        (parse(w["start"]), parse(w["end"])) for w in data["maintenance"]
        if parse(w["start"]) - parse(w["announced"]) >= timedelta(hours=data["notice"])
    )
    result = []
    for month in months:
        spans, left = [], data["allowance"]
        for window in windows:
            size = min(left, overlap(window, month))
            if size:
                start = max(window[0], month[0])
                spans.append((start, start + size * MINUTE))
                left -= size
        result.append(spans)
    return result


def find_incidents(data, excused):
    by_probe = {}
    for report in data["reports"]:
        by_probe.setdefault(report["probe"], []).append((parse(report["start"]), parse(report["end"]) + MINUTE))
    steps = []
    for spans in by_probe.values():
        for start, stop in union(spans):
            steps += [(start, 1), (stop, -1)]
    # Ends sort before starts, so touching stretches come out apart. The join below puts them together again.
    steps.sort()
    stretches, depth, begun = [], 0, None
    for moment, step in steps:
        depth += step
        if depth >= data["quorum"] and begun is None:
            begun = moment
        elif depth < data["quorum"] and begun is not None:
            stretches += without((begun, moment), excused)
            begun = None
    incidents = []
    for start, stop in stretches:
        if incidents and start - incidents[-1][1] <= data["join_gap"] * MINUTE:
            incidents[-1] = (incidents[-1][0], stop)
        else:
            incidents.append((start, stop))
    return [(a, b) for a, b in incidents if b - a >= data["min_length"] * MINUTE]


def solve(data):
    months, begin = [], datetime.strptime(data["first_month"], "%Y-%m")
    for _ in range(data["months"]):
        stop = (begin + timedelta(days=31)).replace(day=1)
        months.append((begin, stop))
        begin = stop
    excused_by_month = excused_spans(data, months)
    incidents = find_incidents(data, [span for spans in excused_by_month for span in spans])

    rows, all_service, all_down = [], 0, 0
    for month, excused in zip(months, excused_by_month):
        begin, stop = month
        quiet = sum(overlap(span, month) for span in excused)
        down = 0
        for incident in incidents:
            inside = (max(incident[0], begin), min(incident[1], stop))
            if inside[0] < inside[1]:
                down += overlap(inside, month) - sum(overlap(inside, span) for span in excused)
        service = (stop - begin) // MINUTE - quiet
        rows.append({
            "month": begin.strftime("%Y-%m"),
            "incidents": sum(begin <= a < stop for a, _ in incidents),
            "excused": quiet,
            "down": down,
            "availability": (service - down) * 100000 // service if service else None,
        })
        all_service += service
        all_down += down
    overall = (all_service - all_down) * 100000 // all_service if all_service else None
    return {"months": rows, "overall": overall}
