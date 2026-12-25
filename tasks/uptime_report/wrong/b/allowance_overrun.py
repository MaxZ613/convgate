"""Wrong: a month with more than `allowance` minutes of maintenance has none of them excused."""

from collections import Counter
from datetime import datetime

START = datetime(2000, 1, 1)


def minute(text):
    gap = datetime.strptime(text, "%Y-%m-%d %H:%M") - START
    return gap.days * 1440 + gap.seconds // 60


def share(service, down):
    return None if service == 0 else (service - down) * 100000 // service


def solve(data):
    seen = {}
    for report in data["reports"]:
        minutes = range(minute(report["start"]), minute(report["end"]) + 1)
        seen.setdefault(report["probe"], set()).update(minutes)
    votes = Counter()
    for minutes in seen.values():
        votes.update(minutes)
    bad = sorted(m for m, count in votes.items() if count >= data["quorum"])

    incidents = []
    for m in bad:
        if incidents and m - incidents[-1][1] - 1 <= data["join_gap"]:
            incidents[-1][1] = m
        else:
            incidents.append([m, m])
    incidents = [(first, last) for first, last in incidents if last - first + 1 >= data["min_length"]]
    down = set()
    for first, last in incidents:
        down.update(range(first, last + 1))

    planned = set()
    for window in data["maintenance"]:
        start = minute(window["start"])
        if start - minute(window["announced"]) >= data["notice"] * 60:
            planned.update(range(start, minute(window["end"])))

    year, month = map(int, data["first_month"].split("-"))
    rows = []
    all_service = all_down = 0
    for _ in range(data["months"]):
        name = f"{year:04d}-{month:02d}"
        begin = minute(name + "-01 00:00")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
        end = (datetime(year, month, 1) - START).days * 1440
        excused = {m for m in planned if begin <= m < end}
        if len(excused) > data["allowance"]:
            excused = set()
        service = end - begin - len(excused)
        lost = sum(1 for m in down if begin <= m < end and m not in excused)
        rows.append(
            {
                "month": name,
                "incidents": sum(1 for first, _ in incidents if begin <= first < end),
                "excused": len(excused),
                "down": lost,
                "availability": share(service, lost),
            }
        )
        all_service += service
        all_down += lost
    return {"months": rows, "overall": share(all_service, all_down)}
