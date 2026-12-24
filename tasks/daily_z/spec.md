# Daily scores against the days before

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"events": [{"at": str, "value": int}, ...],
     "first_day": "YYYY-MM-DD", "last_day": "YYYY-MM-DD", "lookback": int}

- `at` is a local time followed by its offset from UTC: `YYYY-MM-DDTHH:MM:SS`, then `Z`, `+HH:MM` or `-HH:MM`. The UTC
  time is the local time minus the offset. `Z` is an offset of 0.
- `events` is in no particular order and may be empty. Several events may have the same `at`, and each one counts.
- `value` may be 0 or negative.
- `first_day` is not after `last_day`.
- Sizes: at most 100 events, at most 100 days from `first_day` to `last_day` (both counted), `lookback` from 2 to 60, and
  every `value` from -100 to 100. Every date in the input is a real calendar date in the years 2000 to 2099, times run
  from `00:00:00` to `23:59:59`, and offsets are whole minutes, none below `-12:00` or above `+14:00`.

## Output

A list with one entry per calendar day from `first_day` to `last_day`, both included, in date order. Each entry is a
number or `null`.

Days are calendar days in UTC. An event belongs to the day that holds its UTC time. A day's total is the sum of `value`
over its events. A day has a total only if it has at least one event; that total may be 0.

The baseline of day `d` is the list of totals of the `lookback` calendar days just before `d`. `d` itself is not one of
them. Days with no events are left out of the baseline: they do not count as 0, and no earlier day takes their place.
Events before `first_day` count towards baselines like any others.

The entry for day `d` is

    (total of d - mean of the baseline) / standard deviation of the baseline

where the standard deviation is the sample standard deviation, with `n - 1` in the denominator for a baseline of `n`
totals.

The entry is `null` if `d` has no events, if its baseline has fewer than 2 totals, or if all totals in its baseline are
equal, which makes the standard deviation 0.

Entries need not be rounded in any particular way. An entry is accepted if it differs from the exact value by at most
`1e-6 * max(1, |exact value|)`. `2` and `2.0` are the same number.
