# Weekly cohorts and their retention

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

The function builds the retention report of an app: users are grouped into cohorts by the week they started, and for each
cohort the report says how many of its users came back on given days.

## Input

    {"observed_until": str,
     "activity_types": [str, ...], "closing_types": [str, ...],
     "days": [int, ...],
     "users": [{"id": str, "utc_offset": str}, ...],
     "events": [{"user": str, "type": str, "at": str}, ...]}

- `observed_until` and `at` are times written `YYYY-MM-DDTHH:MM:SS` followed by an offset, `+HH:MM` or `-HH:MM`. The UTC
  time is the time written minus the offset. The offset is that of the machine that wrote the time, and it may differ from
  one event of a user to the next.
- `utc_offset` is the user's own offset from UTC, written `+HH:MM` or `-HH:MM`. It never changes.
- `events` is in no particular order and may be empty. Each event belongs to a user in `users`, whose ids are all different.
  A user may have no events.
- `activity_types` and `closing_types` have no type in common, and no repeats. Either may be empty. An event's type may be
  in neither of them.
- `days` holds different numbers in increasing order.
- Several events may be equal in every field, and each one counts as an event of its own.
- Sizes: at most 200 users and 1000 events, 1 to 20 entries in `days`, each from 0 to 100, and at most 10 types in each list.
  The times in one input, `observed_until` among them, are at most 400 days apart. All times written are real ones in the
  years 2001 to 2098, with a time of day from `00:00:00` to `23:59:59`, and offsets are from `-12:00` to `+14:00`.

## Observation

A user is observed until `observed_until`, or until the user's earliest event with a type in `closing_types` if that is
earlier. This moment is the end of the user's observation. Events at the end of observation or after it are ignored.

## Activity

The user's activity consists of the events that are not ignored and have a type in `activity_types`. Events of all other types
are not activity.

The earliest activity event is the user's start. If several activity events share the earliest time, one of them is the start
and the others are not. Every activity event except the start is a return.

A user without activity is in no cohort and appears nowhere in the report.

## Cohorts

A user's cohort is the calendar week that holds the user's start, on a calendar in the user's own offset. Weeks run from
Sunday to Saturday, and a cohort is named by the date of its Sunday.

## Day N

Day N of a user is a period of exactly 24 hours that begins N times 24 hours after the time of the user's start. The moment
it begins is part of it and the moment it ends is not. Day 0 begins at the start itself.

A user is observed on day N if the whole of day N lies before the end of the user's observation; a day that ends at the very
moment observation ends still does. The user is retained on day N if the user is observed on day N and has at least one
return in it.

## Output

A list of cohorts in date order. It runs from the earliest cohort that has a user to the latest one, and includes every week
between them, also those without users. If no user is in a cohort, the list is empty. Each entry is

    {"week": "YYYY-MM-DD", "users": int,
     "retention": [{"day": int, "observed": int, "retained": int, "rate": int or null}, ...]}

- `week` is the Sunday that names the cohort.
- `users` is the number of users in the cohort, however long they were observed.
- `retention` has one entry for each number in `days`, in the same order. `day` is that number.
- `observed` is the number of the cohort's users who are observed on that day, and `retained` the number who are retained
  on it.
- `rate` is `retained` divided by `observed` in basis points, which are hundredths of a percent, rounded down to a whole
  number. It is `null` if `observed` is 0.
