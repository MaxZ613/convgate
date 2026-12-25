"""The reference answer, and the check the graders use. Every input has exactly one answer."""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY = 1440


def _minutes(clock):
    return int(clock[:2]) * 60 + int(clock[3:])


def _clock(moment):
    return f"{moment % DAY // 60:02}:{moment % 60:02}"


def _running(data, day):
    """The ids of the calendars that run on the service day `day`."""
    text = str(day)
    weekday = "sun" if text in data["holidays"] else WEEKDAYS[day.weekday()]
    running = {c["id"] for c in data["calendars"] if weekday in c["weekdays"] and c["from"] <= text <= c["to"]}
    for exception in data["exceptions"]:
        if exception["day"] == text:
            (running.add if exception["runs"] else running.discard)(exception["calendar"])
    return running


def reference(data):
    """Moments are minutes since midnight at the start of today."""
    today = date.fromisoformat(data["now"][:10])
    now = _minutes(data["now"][11:])
    end = now + data["within"]
    updates = {(update["trip"], update["day"]): update["delay"] for update in data["updates"]}

    found = []
    for offset in (-1, 0, 1):  # the longest service time and delay reach into the next day, but not beyond
        day = today + timedelta(offset)
        running = _running(data, day)
        for trip in data["trips"]:
            if trip["calendar"] not in running:
                continue
            delay = updates.get((trip["id"], str(day)), 0)
            late = max(0, delay or 0)
            for time in range(_minutes(trip["first"]), _minutes(trip["last"]) + 1, trip["every"]):
                planned = offset * DAY + time
                if now < planned + late <= end:
                    expected = None if delay is None else planned + late
                    found.append((planned, trip["line"], trip["id"], str(day), expected))
    found.sort(key=lambda departure: departure[:4])

    board, shown = [], {}
    for planned, line, trip, day, expected in found:
        if expected is not None:
            shown[line] = shown.get(line, 0) + 1
            if shown[line] > data["per_line"]:
                continue
        board.append({"line": line, "trip": trip, "day": day, "planned": _clock(planned),
                      "expected": None if expected is None else _clock(expected)})
    return board


def check(data, output):
    """Why `output` is wrong, or None if the spec allows it. `output` is a decoded JSON value."""
    expected = reference(data)
    if type(output) is not list or len(output) != len(expected):
        return f"not a list of {len(expected)} departures"
    for i, (got, want) in enumerate(zip(output, expected)):
        if type(got) is not dict or got.keys() != want.keys():
            return f"departure {i}: not an object with the right keys"
        for key in want:
            if type(got[key]) is not type(want[key]) or got[key] != want[key]:
                return f"departure {i}: {key} is not {want[key]}"
    return None
