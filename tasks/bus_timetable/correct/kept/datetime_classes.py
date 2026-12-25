"""Real datetime objects and a Calendar class; each line's departures are cut separately and merged again."""
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import date, datetime, time, timedelta


@dataclass
class Calendar:
    first: date
    last: date
    weekdays: set
    exceptions: dict = field(default_factory=dict)

    def runs(self, day, holidays):
        if day in self.exceptions:
            return self.exceptions[day]
        if not self.first <= day <= self.last:
            return False
        return (7 if day in holidays else day.isoweekday()) in self.weekdays


@dataclass(order=True)
class Departure:
    planned: datetime
    line: int
    trip: str
    day: date
    expected: datetime | None = field(compare=False)

    def as_json(self):
        return {
            "line": self.line,
            "trip": self.trip,
            "day": self.day.isoformat(),
            "planned": self.planned.strftime("%H:%M"),
            "expected": self.expected and self.expected.strftime("%H:%M"),
        }


def service_time(text):
    hours, minutes = map(int, text.split(":"))
    return timedelta(hours=hours, minutes=minutes)


def solve(data):
    number = {name: n for n, name in enumerate(["mon", "tue", "wed", "thu", "fri", "sat", "sun"], start=1)}
    calendars = {
        c["id"]: Calendar(date.fromisoformat(c["from"]), date.fromisoformat(c["to"]), {number[d] for d in c["weekdays"]})
        for c in data["calendars"]
    }
    for item in data["exceptions"]:
        calendars[item["calendar"]].exceptions[date.fromisoformat(item["day"])] = item["runs"]
    holidays = {date.fromisoformat(day) for day in data["holidays"]}
    updates = defaultdict(dict)
    for item in data["updates"]:
        updates[item["trip"]][date.fromisoformat(item["day"])] = item["delay"]

    now = datetime.strptime(data["now"], "%Y-%m-%d %H:%M")
    end = now + timedelta(minutes=data["within"])
    per_line = defaultdict(list)
    board = []
    for trip in data["trips"]:
        day = now.date() - timedelta(days=2)
        while day <= end.date():
            if calendars[trip["calendar"]].runs(day, holidays):
                delay = updates[trip["id"]].get(day, 0)
                planned = datetime.combine(day, time()) + service_time(trip["first"])
                final = datetime.combine(day, time()) + service_time(trip["last"])
                while planned <= final:
                    if delay is None:
                        if now < planned <= end:
                            board.append(Departure(planned, trip["line"], trip["id"], day, None))
                    else:
                        expected = max(planned, planned + timedelta(minutes=delay))
                        if now < expected <= end:
                            per_line[trip["line"]].append(Departure(planned, trip["line"], trip["id"], day, expected))
                    planned += timedelta(minutes=trip["every"])
            day += timedelta(days=1)

    for departures in per_line.values():
        board.extend(sorted(departures)[:data["per_line"]])
    return [departure.as_json() for departure in sorted(board)]
