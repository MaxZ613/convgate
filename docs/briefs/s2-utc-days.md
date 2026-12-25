# Brief s2-utc: the task `utc_days` (two conventions)

Follow `s2-task-common.md`. Difficulty: medium.

Input: `{"events": [{"at": str, "value": int}], "first_day": "YYYY-MM-DD", "last_day": "YYYY-MM-DD"}`. `at` is always
`YYYY-MM-DDTHH:MM:SS` followed by `Z` or an offset `+HH:MM` / `-HH:MM` (say how large an offset can be). Events are in no
particular order and may be empty. `first_day` is never after `last_day`.

Output: a list of `[day, total]`, one for every calendar day from `first_day` to `last_day`, both included, in date
order. `total` is the sum of `value` over the events on that day.

Conventions: an event belongs to its calendar day in UTC, whatever its offset; both ends of the day range are included; a
day with no events is listed with total 0; events on other days are ignored.

Truth inputs must be heavy on: offsets that move an event to the day before or after, across month, year and leap-day
edges; events at exactly midnight UTC and one second either side; events on the first and last day and just outside; one
instant written with different offsets; quarter- and half-hour offsets.
