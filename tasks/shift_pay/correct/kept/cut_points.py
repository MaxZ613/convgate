"""Cuts shifts into pieces at midnight, 06:00 and 22:00, then cuts one more time where overtime begins."""
import math
from collections import defaultdict
from datetime import datetime, time, timedelta, timezone
from fractions import Fraction


def pieces(start, end):
    """Yields (from, to, is_night) with every piece inside one day and wholly night or wholly not."""
    while start < end:
        midnight = datetime.combine(start.date(), time())
        for hour, is_night in ((6, True), (22, False), (24, True)):
            stop = midnight + timedelta(hours=hour)
            if start < stop:
                break
        stop = min(stop, end)
        yield start, stop, is_night
        start = stop


def solve(data):
    rules = data["rules"]
    sign = -1 if data["site"]["utc_offset"].startswith("-") else 1
    hours, minutes = data["site"]["utc_offset"][1:].split(":")
    zone = timezone(sign * timedelta(hours=int(hours), minutes=int(minutes)))
    holidays = set(data["site"]["holidays"])
    rates = {employee["id"]: employee["rate"] for employee in data["employees"]}

    def local(text):
        return datetime.fromisoformat(text.replace("Z", "+00:00")).astimezone(zone).replace(tzinfo=None)

    work = defaultdict(list)
    for shift in data["shifts"]:
        start, end = local(shift["start"]), local(shift["end"])
        if end - start > timedelta(minutes=rules["break_after"]):
            end -= timedelta(minutes=rules["break_minutes"])
        for a, b, is_night in pieces(start, end):
            sunday = a.date() - timedelta(days=a.isoweekday() % 7)
            work[sunday, shift["employee"]].append((a, (b - a) // timedelta(minutes=1), is_night))

    rows = []
    for (sunday, employee), parts in sorted(work.items()):
        regular_left = rules["weekly_limit"]
        paid = overtime = 0
        weighted = Fraction(0)
        for start, length, is_night in sorted(parts):
            paid += length
            base = rules["night_percent"] if is_night else 0
            if start.date().isoformat() in holidays:
                weighted += length * (1 + Fraction(max(base, rules["holiday_percent"]), 100))
                continue
            regular = min(length, regular_left)
            regular_left -= regular
            late = length - regular
            overtime += late
            weighted += regular * (1 + Fraction(base, 100))
            weighted += late * (1 + Fraction(max(base, rules["overtime_percent"]), 100))
        pay = math.floor(weighted * rates[employee] / 60 + Fraction(1, 2))
        rows.append({"week": sunday.isoformat(), "employee": employee, "paid_minutes": paid,
                     "overtime_minutes": overtime, "pay": pay})
    return rows
