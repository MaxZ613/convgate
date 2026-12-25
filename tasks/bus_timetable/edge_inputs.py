"""The edge grader's inputs: what a careful tester takes from spec.md. See docs/briefs/s3b-before-the-bugs.md.

Edges:
- at-now: a departure expected exactly at `now`
- after-now: one expected a minute after `now`
- at-end: one expected exactly `within` minutes after `now`
- after-end: one expected a minute later than that
- late-in: planned at or before `now`, but on the board because it is late
- late-out: planned within the board, but too late to be on it
- early: an early departure whose own time would put it on the other side of `now`
- cancelled-limit: a cancelled departure planned at `now` or at the end of the board, or a minute after either
- cancelled-room: a cancelled departure on a line that has more departures than `per_line`
- line-full: a line with exactly `per_line` departures that are not cancelled
- line-over: a line with one more than that
- late-order: departures on the board whose order by expected time differs from the planned order
- last-hit: a departure exactly at `last`
- last-missed: `last` is a minute before what would be another departure
- single: `first` equals `last`
- night: a departure after midnight that belongs to the service day before
- latest-time: a service time of `29:59`
- next-day: the board reaches the next service day
- midnight: a departure planned at 00:00 of a day
- period-first: a trip on the first day of its calendar's period
- period-last: a trip on the last day of the period
- period-outside: a trip that would be on the board if the period started a day earlier or ended a day later
- night-after-period: a departure on the board after midnight, when the period is already over
- holiday-runs: a holiday that is no Sunday, and a calendar that runs only because it counts as one
- holiday-stops: a holiday on which a calendar for that weekday doesn't run
- exception-holiday: an exception on a holiday
- exception-period: an exception for a day outside the period
- same-moment-line: two lines planned for the same moment
- same-moment-trip: two trips of one line planned for the same moment
- same-moment-day: one trip, planned for the same moment on two service days
- day-of-update: a trip with departures on the board from two service days and an update for one of them
- no-weekdays: a calendar without weekdays
- no-trips: `trips` is empty
- calendar-turn: the board or the service day touches the end of February or of a year
"""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
TODAYS = [
    date(2024, 2, 28), date(2024, 2, 29), date(2024, 3, 1), date(2023, 3, 1), date(2024, 12, 31),
    date(2025, 1, 1), date(2024, 3, 10), date(2024, 11, 3), date(2025, 5, 7), date(2025, 5, 9), date(2025, 5, 10),
    date(2025, 5, 12), date(2001, 1, 1), date(2098, 12, 31),
]
IDS = ["b", "ab", "a", "ba", "aa", "c", "zz", "bus", "night", "owl"]
LAST_MINUTE = 29 * 60 + 59


def generate(rng):
    """One allowed input. `rng` is a random.Random."""
    today = rng.choice(TODAYS)
    now = rng.choice([0, 1, 10, 45, 300, 359, 480, 720, 1380, 1430, 1439, rng.randrange(1440)])
    within = rng.choice([1, 15, 30, 60, 90, 240, 1440])
    calendars = [_calendar(rng, name, today) for name in ["work", "a", "rest", "extra"][: rng.randint(1, 4)]]
    days = [today + timedelta(offset) for offset in (-1, 0, 1)]
    exceptions = [
        {"calendar": calendar["id"], "day": str(day), "runs": rng.random() < 0.6}
        for calendar in calendars for day in days if rng.random() < 0.2
    ]
    holidays = [str(day) for day in days if rng.random() < 0.25]
    trips, updates, waits = [], {}, [0, 1, within, within + 1]
    count = 0 if rng.random() < 0.03 else rng.randint(12, 26) if rng.random() < 0.06 else rng.randint(1, 7)
    names = IDS if count <= len(IDS) else [a + b for a in "abcde" for b in "vwxyz"] + ["a"]
    for name in rng.sample(names, count):
        delay = rng.choice([0, 0, 0, None, None, 1, 5, 20, 90, 600, -1, -5, -60])
        # The moment the trip aims at, in minutes after `now`: a limit of the board, or that of another trip.
        wait = rng.choice(waits) if rng.random() < 0.75 else rng.randint(1, within)
        if delay and delay < 0:
            wait = rng.choice([0, 1, wait])
        waits.append(wait)
        planned = now + wait - max(delay or 0, 0)
        offset = rng.choice([offset for offset in (-1, 0, 1) if 0 <= planned - offset * 1440 <= LAST_MINUTE])
        trips.append(_trip(rng, name, rng.choice(calendars)["id"], planned - offset * 1440))
        if delay != 0:
            updates[name, str(today + timedelta(offset))] = delay
        if rng.random() < 0.15:
            updates.setdefault((name, str(rng.choice(days))), rng.choice([None, 3, -3, 30]))
    rng.shuffle(exceptions)
    return {
        "calendars": calendars,
        "exceptions": exceptions,
        "holidays": holidays,
        "trips": trips,
        "updates": [{"trip": name, "day": day, "delay": delay} for (name, day), delay in updates.items()],
        "now": f"{today} {_clock(now)}",
        "within": within,
        "per_line": rng.choice([1, 1, 2, 2, 3, 20]),
    }


def _calendar(rng, name, today):
    workdays, weekend = WEEKDAYS[:5], WEEKDAYS[5:]
    turn = [WEEKDAYS[(today + timedelta(offset)).weekday()] for offset in (-1, 0)]
    weekdays = rng.choice([WEEKDAYS, WEEKDAYS, WEEKDAYS, workdays, workdays, weekend, ["sun"], turn[:1], turn[1:], []])
    start = today + timedelta(rng.choice([-60, -60, -60, -1, 0, 1]))
    end = today + timedelta(rng.choice([-1, -1, 0, 1, 60, 60, 60]))
    return {
        "id": name,
        "weekdays": rng.sample(weekdays, len(weekdays)),
        "from": str(min(start, end)),
        "to": str(end),
    }


def _trip(rng, name, calendar, minute):
    """A trip with a departure at the service time `minute`."""
    every = rng.choice([5, 7, 10, 30, 60, 240, 1440])
    first = minute - every * rng.randint(0, min(3, minute // every))
    last = minute + every * rng.randint(0, 3) + rng.choice([0, 0, every - 1, rng.randrange(every)])
    if minute < 360 and rng.random() < 0.5:  # until the same time of the next day: planned twice for one moment
        every, first, last = rng.choice([60, 240, 1440]), minute, minute + 1440
    return {
        "id": name,
        "line": rng.choice([2, 2, 10, 10, 9, 999]),
        "calendar": calendar,
        "first": _clock(first),
        "last": _clock(min(last, LAST_MINUTE)),
        "every": every,
    }


def _clock(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"
