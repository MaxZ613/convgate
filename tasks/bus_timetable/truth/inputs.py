"""Truth inputs: mostly small and close to the boundaries. No grader sees them."""
from datetime import date, timedelta

WEEKDAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
END = 29 * 60 + 59  # the last service time


def generate(rng):
    """One input. `rng` is a random.Random."""
    return rng.choice([_mixed, _mixed, _days, _days, _edges, _edges, _crowded, _crowded, _large])(rng)


def _text(minutes):
    return f"{minutes // 60:02}:{minutes % 60:02}"


def _today(rng):
    year = rng.choice([2001, 2023, 2024, 2098])
    return rng.choice([date(year, 1, 1), date(year, 12, 31), date(year, 3, 1), date(year, 2, 28),
                       date(year, 1, 1) + timedelta(rng.randrange(365))])


def _calendar(rng, name, today, share=0.6):
    return {
        "id": name,
        "weekdays": rng.sample(WEEKDAYS, 7) if rng.random() < share else rng.sample(WEEKDAYS, rng.randint(0, 6)),
        "from": str(today - timedelta(rng.choice([0, 1, 2, 30]))),
        "to": str(today + timedelta(rng.choice([0, 1, 2, 30]))),
    }


def _trip(rng, name, calendar, first, last, every, lines=3):
    first = min(END, max(0, first))
    return {"id": name, "line": rng.randint(1, lines), "calendar": calendar,
            "first": _text(first), "last": _text(min(END, max(first, last))), "every": every}


def _input(rng, today, minute, calendars, trips, within, per_line, delays, exceptions=0, holidays=0, share=0.4):
    """`minute` is the time of day now; `share` of the trips have an update for each of the days around today."""
    around = [str(today + timedelta(n)) for n in (-1, 0, 1)]
    updates = [{"trip": trip["id"], "day": day, "delay": rng.choice(delays)}
               for trip in trips for day in around if rng.random() < share]
    chosen = {(rng.choice(calendars)["id"], rng.choice(around)): rng.random() < 0.6 for _ in range(exceptions)}
    data = {
        "calendars": calendars,
        "exceptions": [{"calendar": name, "day": day, "runs": runs} for (name, day), runs in chosen.items()],
        "holidays": rng.sample(around, holidays),
        "trips": trips,
        "updates": updates,
        "now": f"{today} {_text(minute)}",
        "within": within,
        "per_line": per_line,
    }
    for key in ("calendars", "exceptions", "trips", "updates"):
        rng.shuffle(data[key])
    return data


def _names(rng, count):
    return rng.sample([a + b for a in ("", "a", "b", "z") for b in "abcxyz"], count)


def _mixed(rng):
    """A few trips through the whole day, looked at from any time."""
    today, minute = _today(rng), rng.choice([0, 1, 30, 240, 359, 360, 720, 1380, 1439, rng.randrange(1440)])
    calendars = [_calendar(rng, name, today) for name in _names(rng, rng.randint(1, 3))]
    trips = []
    for name in _names(rng, rng.randint(0, 5)):
        first = minute + rng.choice([0, 0, 1440]) + rng.randint(-90, 60)
        trips.append(_trip(rng, name, rng.choice(calendars)["id"], first, first + rng.randint(0, 300),
                           rng.choice([5, 10, 15, 30, 60])))
    return _input(rng, today, minute, calendars, trips, rng.choice([15, 60, 120]), rng.randint(1, 4),
                  [None, -5, 0, 5, 20, 60], rng.randint(0, 1), rng.randint(0, 1))


def _days(rng):
    """Which calendars run: ends of periods, holidays and exceptions, often seen from the night after."""
    today, minute = _today(rng), rng.choice([0, 20, 200, 700, 1300, 1430])
    calendars = [_calendar(rng, name, today + timedelta(rng.choice([0, 0, -3, 3, -40])), 0.4)
                 for name in _names(rng, rng.randint(2, 4))]
    trips = [_trip(rng, name, calendar["id"], minute + shift + rng.randint(1, 30), END, 1440)
             for name, calendar, shift in zip(_names(rng, 8), calendars * 2, rng.choices([0, 0, 1440], k=8))]
    return _input(rng, today, minute, calendars, trips, rng.choice([30, 60, 1440]), 20, [None, 0, 10],
                  rng.randint(0, 5), rng.randint(0, 3), 0.15)


def _edges(rng):
    """Departures exactly at now and at the end of the board, and trips that end exactly on a departure or not."""
    today, minute, within = _today(rng), rng.randrange(1440), rng.choice([1, 5, 10, 30, 60])
    calendars = [_calendar(rng, "daily", today, 1)]
    trips = []
    for name in _names(rng, rng.randint(1, 5)):
        delays_ahead = rng.choice([0, 0, 5, 10])
        final = minute + rng.choice([0, 1, within, within, within + 1]) - delays_ahead + rng.choice([0, 1440])
        every = rng.choice([5, 10, 30])
        trips.append(_trip(rng, name, "daily", final - every * rng.randint(0, 3), final + rng.choice([0, 0, 1, every - 1]),
                           every))
    return _input(rng, today, minute, calendars, trips, within, rng.randint(1, 5), [None, -10, -1, 0, 5, 5, 10, 10])


def _crowded(rng):
    """Many departures at the same moments on few lines, some late, some cancelled, more than the board keeps."""
    today, minute = _today(rng), rng.choice([10, 60, 300, 800, 1420])
    calendars = [_calendar(rng, "daily", today, 1)]
    every = rng.choice([5, 10, 20])
    trips = []
    for name in _names(rng, rng.randint(2, 6)):
        first = minute + rng.choice([0, 0, 1440]) - every * rng.randint(0, 4)
        trips.append(_trip(rng, name, "daily", first, first + 1440 * rng.choice([0, 0, 1]) + every * rng.randint(2, 9),
                           every, 2))
    return _input(rng, today, minute, calendars, trips, every * rng.randint(2, 6), rng.randint(1, 4),
                  [None, None, -every, every, 2 * every, 600], share=0.45)


def _large(rng):
    """Big sizes, the longest delays and boards, and sometimes nothing at all."""
    if rng.random() < 0.1:
        return _input(rng, _today(rng), 0, [], [], 1440, 1, [0])
    today, minute = _today(rng), rng.choice([0, 958, 959, 960, 1439])
    calendars = [_calendar(rng, name, today, 0.8) for name in _names(rng, rng.randint(1, 20))]
    trips = [_trip(rng, name, rng.choice(calendars)["id"], rng.choice([0, 600, END - 5, END]), END,
                   rng.choice([60, 77, 1440]), 999) for name in _names(rng, rng.choice([3, 8]))]
    return _input(rng, today, minute, calendars, trips, rng.choice([1, 60, 1440]), rng.choice([1, 20]),
                  [None, -60, 599, 600], rng.randint(0, 10), rng.randint(0, 3))
