"""Union and intersection of lists of half-open intervals of datetimes; the quorum is built up probe by probe."""

from datetime import datetime, timedelta
from fractions import Fraction
from math import floor

MINUTE = timedelta(minutes=1)


def union(intervals, gap=timedelta(0)):
    """Sorted intervals without overlap; those with at most `gap` between them are joined."""
    merged = []
    for start, end in sorted(intervals):
        if merged and start - merged[-1][1] <= gap:
            if end > merged[-1][1]:
                merged[-1] = (merged[-1][0], end)
        else:
            merged.append((start, end))
    return merged


def intersection(left, right):
    common = []
    i = j = 0
    while i < len(left) and j < len(right):
        start = max(left[i][0], right[j][0])
        end = min(left[i][1], right[j][1])
        if start < end:
            common.append((start, end))
        if left[i][1] <= right[j][1]:
            i += 1
        else:
            j += 1
    return common


def length(intervals):
    return sum((end - start for start, end in intervals), timedelta(0)) // MINUTE


def first_minutes(intervals, limit):
    """The earliest `limit` minutes of the intervals."""
    kept, left = [], limit * MINUTE
    for start, end in intervals:
        if not left:
            break
        end = min(end, start + left)
        kept.append((start, end))
        left -= end - start
    return kept


def covered_by(quorum, probes):
    """Where at least `quorum` of the probes' interval lists overlap."""
    # levels[k] holds the times covered by at least k + 1 of the probes looked at so far.
    levels = [[] for _ in range(quorum)]
    for probe in probes:
        for k in range(quorum - 1, 0, -1):
            levels[k] = union(levels[k] + intersection(levels[k - 1], probe))
        levels[0] = union(levels[0] + probe)
    return levels[-1]


def availability(service, down):
    if not service:
        return None
    return floor(Fraction(service - down, service) * 100000)


def solve(data):
    reports = {}
    for report in data["reports"]:
        span = (datetime.fromisoformat(report["start"]), datetime.fromisoformat(report["end"]) + MINUTE)
        reports.setdefault(report["probe"], []).append(span)
    bad = covered_by(data["quorum"], [union(spans) for spans in reports.values()])
    incidents = [
        (start, end)
        for start, end in union(bad, data["join_gap"] * MINUTE)
        if end - start >= data["min_length"] * MINUTE
    ]

    valid = []
    for window in data["maintenance"]:
        start, end, announced = (datetime.fromisoformat(window[k]) for k in ("start", "end", "announced"))
        if announced + timedelta(hours=data["notice"]) <= start:
            valid.append((start, end))
    valid = union(valid)

    months = []
    services, downs = [], []
    begin = datetime.fromisoformat(data["first_month"] + "-01")
    for _ in range(data["months"]):
        end = (begin + timedelta(days=31)).replace(day=1)
        month = [(begin, end)]
        excused = first_minutes(intersection(valid, month), data["allowance"])
        in_month = intersection(incidents, month)
        services.append(length(month) - length(excused))
        downs.append(length(in_month) - length(intersection(in_month, excused)))
        months.append(
            {
                "month": begin.strftime("%Y-%m"),
                "incidents": len([1 for start, _ in incidents if begin <= start < end]),
                "excused": length(excused),
                "down": downs[-1],
                "availability": availability(services[-1], downs[-1]),
            }
        )
        begin = end
    return {"months": months, "overall": availability(sum(services), sum(downs))}
