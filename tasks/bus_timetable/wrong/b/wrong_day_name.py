"""Wrong: `day` is the date on which the bus is planned to leave, not the service day."""
from datetime import date

DAY = 1440
NAMES = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def minutes(text):
    return int(text[:2]) * 60 + int(text[3:])


def clock(moment):
    return f"{moment % DAY // 60:02d}:{moment % 60:02d}"


def solve(data):
    exceptions = {(e["calendar"], e["day"]): e["runs"] for e in data["exceptions"]}
    delays = {(u["trip"], u["day"]): u["delay"] for u in data["updates"]}
    calendars = {c["id"]: c for c in data["calendars"]}

    def runs(name, day):
        text = day.isoformat()
        if (name, text) in exceptions:
            return exceptions[name, text]
        calendar = calendars[name]
        weekday = "sun" if text in data["holidays"] else NAMES[day.weekday()]
        return calendar["from"] <= text <= calendar["to"] and weekday in calendar["weekdays"]

    today = date.fromisoformat(data["now"][:10]).toordinal()
    now = today * DAY + minutes(data["now"][11:])

    # Service times end at 29:59 and a delay is at most 600 minutes, so only yesterday can still matter.
    # The board looks at most one day ahead.
    found = []
    for ordinal in (today - 1, today, today + 1):
        day = date.fromordinal(ordinal)
        for trip in data["trips"]:
            if not runs(trip["calendar"], day):
                continue
            delay = delays.get((trip["id"], day.isoformat()), 0)
            for service in range(minutes(trip["first"]), minutes(trip["last"]) + 1, trip["every"]):
                planned = ordinal * DAY + service
                expected = None if delay is None else planned + max(delay, 0)
                moment = planned if expected is None else expected
                if now < moment <= now + data["within"]:
                    found.append((planned, trip["line"], trip["id"], day.isoformat(), expected))
    found.sort(key=lambda item: item[:4])

    shown = {}
    board = []
    for planned, line, trip, day, expected in found:
        if expected is not None:
            shown[line] = shown.get(line, 0) + 1
            if shown[line] > data["per_line"]:
                continue
        board.append({"line": line, "trip": trip, "day": date.fromordinal(planned // DAY).isoformat(),
                      "planned": clock(planned), "expected": None if expected is None else clock(expected)})
    return board
