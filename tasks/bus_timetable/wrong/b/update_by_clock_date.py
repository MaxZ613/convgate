"""Wrong: an update is applied to the departures planned on its date by the clock, not to those of its service day."""
from collections import defaultdict
from datetime import datetime, timedelta
from heapq import merge

NAMES = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")


def solve(data):
    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    until = now + timedelta(minutes=data["within"])
    midnight = now.replace(hour=0, minute=0)
    calendars = {calendar["id"]: calendar for calendar in data["calendars"]}
    exceptions = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
    holidays = set(data["holidays"])
    updates = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}

    def runs(name, day):
        text = day.strftime("%Y-%m-%d")
        if (name, text) in exceptions:
            return exceptions[name, text]
        calendar = calendars[name]
        weekday = "sun" if text in holidays else NAMES[day.weekday()]
        return calendar["from"] <= text <= calendar["to"] and weekday in calendar["weekdays"]

    def after(day, time):
        return day + timedelta(minutes=int(time[:2]) * 60 + int(time[3:]))

    lines = defaultdict(list)
    for shift in range(-2, 2):
        day = midnight + timedelta(days=shift)
        text = day.strftime("%Y-%m-%d")
        for trip in data["trips"]:
            if not runs(trip["calendar"], day):
                continue
            step = timedelta(minutes=trip["every"])
            planned, last = after(day, trip["first"]), after(day, trip["last"])
            while planned <= last:
                delay = updates.get((trip["id"], planned.strftime("%Y-%m-%d")), 0)
                cancelled = delay is None
                wait = timedelta(minutes=0 if cancelled else max(delay, 0))
                if now < planned + wait <= until:
                    lines[trip["line"]].append((planned, trip["line"], trip["id"], text, cancelled, planned + wait))
                planned += step

    kept = []
    for departures in lines.values():
        departures.sort()
        regular = [d for d in departures if not d[4]][: data["per_line"]]
        kept.append(sorted(regular + [d for d in departures if d[4]]))
    return [
        {"line": line, "trip": trip, "day": text, "planned": planned.strftime("%H:%M"),
         "expected": None if cancelled else expected.strftime("%H:%M")}
        for planned, line, trip, text, cancelled, expected in merge(*kept)
    ]
