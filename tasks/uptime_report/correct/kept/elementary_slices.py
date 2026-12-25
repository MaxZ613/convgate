"""Cuts the time line at every start and end, so that nothing changes inside a slice, and looks at slice after slice."""

from calendar import monthrange
from datetime import date
from itertools import pairwise


def to_minutes(text):
    day, clock = text.split(" ")
    hours, minutes = clock.split(":")
    return date.fromisoformat(day).toordinal() * 1440 + int(hours) * 60 + int(minutes)


def find_incidents(data):
    reports = [(r["probe"], to_minutes(r["start"]), to_minutes(r["end"]) + 1) for r in data["reports"]]
    cuts = sorted({cut for _, start, end in reports for cut in (start, end)})
    incidents = []
    open_from = open_to = None
    for left, right in pairwise(cuts):
        probes = {probe for probe, start, end in reports if start <= left and right <= end}
        if len(probes) < data["quorum"]:
            continue
        if open_from is not None and left - open_to > data["join_gap"]:
            incidents.append((open_from, open_to))
            open_from = None
        if open_from is None:
            open_from = left
        open_to = right
    if open_from is not None:
        incidents.append((open_from, open_to))
    return [(start, end) for start, end in incidents if end - start >= data["min_length"]]


def rate(service, down):
    if service == 0:
        return None
    return 100000 * (service - down) // service


def solve(data):
    incidents = find_incidents(data)
    windows = []
    for window in data["maintenance"]:
        start = to_minutes(window["start"])
        if to_minutes(window["announced"]) <= start - 60 * data["notice"]:
            windows.append((start, to_minutes(window["end"])))
    all_cuts = {cut for span in incidents + windows for cut in span}

    year, month = int(data["first_month"][:4]), int(data["first_month"][5:])
    rows = []
    total = {"service": 0, "down": 0}
    for index in range(data["months"]):
        y, m = divmod(year * 12 + month - 1 + index, 12)
        begin = date(y, m + 1, 1).toordinal() * 1440
        end = begin + monthrange(y, m + 1)[1] * 1440

        allowance = data["allowance"]
        excused = down = 0
        cuts = sorted({begin, end} | {cut for cut in all_cuts if begin < cut < end})
        for left, right in pairwise(cuts):
            size = right - left
            free = 0
            if any(start <= left < stop for start, stop in windows):
                free = min(size, allowance - excused)
                excused += free
            if any(start <= left < stop for start, stop in incidents):
                down += size - free

        service = end - begin - excused
        total["service"] += service
        total["down"] += down
        rows.append(
            {
                "month": f"{y}-{m + 1:02}",
                "incidents": sum(begin <= start < end for start, _ in incidents),
                "excused": excused,
                "down": down,
                "availability": rate(service, down),
            }
        )
    return {"months": rows, "overall": rate(total["service"], total["down"])}
