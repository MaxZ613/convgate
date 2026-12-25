# Bus timetable

The departure board of a bus stop shows the buses that leave there in the next while. It is worked out from the
timetable, the calendars that say on which days trips run, and the latest updates from the drivers.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"calendars": [{"id": str, "weekdays": [str, ...], "from": "YYYY-MM-DD", "to": "YYYY-MM-DD"}, ...],
     "exceptions": [{"calendar": str, "day": "YYYY-MM-DD", "runs": bool}, ...],
     "holidays": ["YYYY-MM-DD", ...],
     "trips": [{"id": str, "line": int, "calendar": str, "first": "HH:MM", "last": "HH:MM", "every": int}, ...],
     "updates": [{"trip": str, "day": "YYYY-MM-DD", "delay": int or null}, ...],
     "now": "YYYY-MM-DD HH:MM", "within": int, "per_line": int}

| Field | Meaning |
|---|---|
| `weekdays` | the weekdays of the calendar, from `mon`, `tue`, `wed`, `thu`, `fri`, `sat`, `sun`; no repeats, may be empty |
| `from`, `to` | the period of the calendar; `to` is not before `from` |
| `runs` | whether the calendar runs on that day |
| `line` | the line number of the trip |
| `first`, `last` | service times, see below; `last` is not before `first` |
| `every` | minutes between two departures of the trip |
| `delay` | minutes the trip is late, negative if it is early, `null` if it is cancelled |
| `within` | how many minutes the board looks ahead |
| `per_line` | how many departures the board shows per line |

All lists are in no particular order and may be empty. Calendar ids and trip ids are made of the letters `a` to `z`, with 1
to 8 letters, and each is unique. Every `calendar` and `trip` that is referred to exists. There is at most one exception
per calendar and day, and at most one update per trip and day. No holiday is listed twice.

Sizes: at most 20 calendars, 100 exceptions, 50 holidays, 50 trips and 100 updates. `line` runs from 1 to 999, `every`
from 5 to 1440, `delay` from -60 to 600, `within` from 1 to 1440 and `per_line` from 1 to 20. All days are real calendar
dates in the years 2000 to 2099, and `now` lies in the years 2001 to 2098. All times are local, and every day has 24
hours.

## Service days

A trip belongs to the service day on which its calendar runs. Service times count from the start of that day and go on past
midnight, from `00:00` to `29:59`: on the service day 2024-05-03, `25:10` is ten past one in the night of 2024-05-04.

A calendar runs on its weekdays, from the day `from` to the day `to`, both included. A holiday counts as a Sunday, whatever
weekday it falls on. An exception decides for its calendar and day alone, before weekdays, holidays and the period are
looked at.

## Departures

On each service day on which its calendar runs, a trip departs at `first` and then again every `every` minutes. Its final
departure is the latest one that is not after `last`.

These are the planned departures. An update applies to all departures of its trip on the service day `day`. A departure
with a delay is expected that many minutes after its planned time. Drivers who are early wait at the stop, so an early
departure is expected at its planned time, as is one without an update.

## The board

A departure is on the board if its expected time is later than `now` and at most `within` minutes after `now`. A cancelled
departure has no expected time, and its planned time is used instead.

The board is in order of planned time. Departures planned for the same moment are ordered by line number, lowest first,
then by trip id in alphabetical order, then by service day, earliest first.

Of each line, the board keeps the first `per_line` departures in this order that are not cancelled. Cancelled departures
are all kept and don't use up any of the `per_line`.

## Output

A list with one entry per departure on the board, in the order of the board:

    {"line": int, "trip": str, "day": "YYYY-MM-DD", "planned": "HH:MM", "expected": "HH:MM" or null}

- `day` is the service day of the departure.
- `planned` and `expected` are times of day as on a clock, from `00:00` to `23:59`.
- `expected` is `null` for a cancelled departure.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
