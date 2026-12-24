"""The reference answer, and the check the graders use. Every input has exactly one right answer.

Each shift is cut into pieces wherever a day, a night or overtime begins or ends, so a piece has one rate throughout.
"""
from datetime import date, datetime, time, timedelta
from fractions import Fraction
from math import floor


def reference(data):
    site, rules = data["site"], data["rules"]
    hours, minutes = int(site["utc_offset"][1:3]), int(site["utc_offset"][4:6])
    offset = timedelta(hours=hours, minutes=minutes) * (-1 if site["utc_offset"][0] == "-" else 1)
    holidays = {date.fromisoformat(day) for day in site["holidays"]}
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}
    weeks = {}  # (week, employee): [paid minutes, overtime minutes, exact pay, minutes used of the limit]
    for shift in sorted(data["shifts"], key=lambda shift: shift["start"]):
        start = datetime.strptime(shift["start"], "%Y-%m-%dT%H:%MZ") + offset
        end = datetime.strptime(shift["end"], "%Y-%m-%dT%H:%MZ") + offset
        if end - start > timedelta(minutes=rules["break_after"]):
            end -= timedelta(minutes=rules["break_minutes"])
        while start < end:
            day = start.date()
            midnight = datetime.combine(day, time())
            cuts = [midnight + timedelta(hours=hour) for hour in (6, 22, 24)]
            stop = min([end] + [cut for cut in cuts if cut > start])
            night = start.hour < 6 or start.hour >= 22
            holiday = day in holidays
            sunday = day - timedelta(days=day.isoweekday() % 7)
            week = weeks.setdefault((sunday, shift["employee"]), [0, 0, Fraction(0), 0])
            left = rules["weekly_limit"] - week[3]
            overtime = not holiday and left <= 0
            if not holiday and not overtime:
                stop = min(stop, start + timedelta(minutes=left))
            length = (stop - start) // timedelta(minutes=1)
            percents = [0]
            if night:
                percents.append(rules["night_percent"])
            if overtime:
                percents.append(rules["overtime_percent"])
            if holiday:
                percents.append(rules["holiday_percent"])
            percent = max(percents)
            week[0] += length
            week[1] += length if overtime else 0
            week[2] += Fraction(length * rates[shift["employee"]] * (100 + percent), 6000)
            week[3] += 0 if holiday else length
            start = stop
    return [
        {"week": sunday.isoformat(), "employee": employee, "paid_minutes": paid, "overtime_minutes": overtime,
         "pay": floor(pay + Fraction(1, 2))}
        for (sunday, employee), (paid, overtime, pay, _) in sorted(weeks.items())
    ]


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} entries"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"entry {i}: not an object with the keys {', '.join(want)}"
        for name, value in want.items():
            # A whole number may be written 5 or 5.0, which are the same JSON number. True is not a number.
            if type(got[name]) not in ((str,) if type(value) is str else (int, float)) or got[name] != value:
                return f"entry {i}: {name} is not {value}"
    return None
