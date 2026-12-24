# Totals per UTC day

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"events": [{"at": str, "value": int}, ...],
     "first_day": "YYYY-MM-DD", "last_day": "YYYY-MM-DD"}

- `at` is `YYYY-MM-DDTHH:MM:SS` followed by `Z` or by an offset, `+HH:MM` or `-HH:MM`. The time runs from `00:00:00` to
  `23:59:59`.
- The date and time in `at` are local time, which is UTC plus the offset. `Z`, `+00:00` and `-00:00` all mean an offset
  of zero.
- `+HH:MM` is an offset of HH hours and MM minutes, and `-HH:MM` is minus that. An offset is at most 14 hours in either
  direction, and its minutes run from 00 to 59.
- `events` is in no particular order and may be empty.
- `first_day` is never after `last_day`.
- `value` may be negative.
- Dates are in the Gregorian calendar, and every date in the input is from 1900-01-01 to 2100-12-31.
- Sizes: at most 100 events, at most 400 days in the output, and every value and every sum is below 2^53 in size.

## Output

A list of pairs `[day, total]`, one for every calendar day from `first_day` to `last_day`, both included, in date order.
`day` is written `YYYY-MM-DD`. `total` is the sum of `value` over all events on that day.

- An event belongs to its calendar day in UTC, and `first_day` and `last_day` are days in UTC.
- A day with no events is listed with total 0.
- Events on other days are ignored.

Totals are integers (`1`, not `1.0`).
