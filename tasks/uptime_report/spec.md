# Uptime report

The uptime report shows, month by month, how much of the time a service was available. It is worked out from what a set of
probes saw from outside and from the maintenance that was planned.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"first_month": "YYYY-MM", "months": int,
     "reports": [{"probe": str, "start": TIME, "end": TIME}, ...],
     "quorum": int, "join_gap": int, "min_length": int,
     "maintenance": [{"start": TIME, "end": TIME, "announced": TIME}, ...],
     "notice": int, "allowance": int}

| Field | Meaning |
|---|---|
| `first_month`, `months` | the first calendar month of the report, and how many months it covers |
| `reports` | the times during which a probe could not reach the service |
| `probe` | the name of the probe, made of the letters `a` to `z` |
| `quorum` | the number of probes needed to call the service down |
| `join_gap`, `min_length` | limits for incidents, in minutes |
| `maintenance` | the planned maintenance windows |
| `announced` | when the window was announced to customers |
| `notice` | how long before a window it has to be announced, in hours |
| `allowance` | the limit on excused maintenance, in minutes per month |

Every `TIME` is a string `"YYYY-MM-DD HH:MM"` in UTC and stands for the minute that begins then. The service is measured in
whole minutes, and every day has 1440 of them.

Both lists are in no particular order and may be empty. Reports may overlap, those of one probe included, and so may
windows. Reports and windows may lie partly or wholly outside the months of the report.

Sizes: `months` from 1 to 12, at most 60 reports and 30 windows, `quorum` from 1 to 10, `join_gap` and `min_length` from 0
to 1440, `notice` from 0 to 720, `allowance` from 0 to 50000. Probe names have 1 to 12 letters. In a report, `end` is not
before `start`. In a window, `end` is after `start` and `announced` is not after `start`. From `start` to `end` is never
more than 7 days. All times and all months of the report lie in the years 2000 to 2099.

## Incidents

A report covers the minutes from `start` to `end`, both included.

A minute is bad if at least `quorum` different probes have a report that covers it. Bad minutes that follow each other
directly form a stretch.

Two stretches with `join_gap` or fewer minutes between them belong to the same incident. The incident runs from its first
bad minute to its last, and the service counts as down in all of it, the minutes between its stretches included.

Incidents shorter than `min_length` minutes are then discarded. They count neither as down time nor as incidents.

Incidents are worked out from the reports alone, over all time, before anything is divided into months.

## Maintenance

A maintenance window covers the minutes from `start` up to but not including `end`.

A window is valid if it was announced `notice` hours or more before its `start`. Windows announced later than that are
treated as if there had been no maintenance.

The minutes covered by valid windows are excused, up to `allowance` minutes in each month. If a month has more of them,
the earliest `allowance` of them are excused and the rest are not.

## Availability

The service time of a month is all its minutes except the excused ones. The down time is the part of the service time
that lies in incidents.

    availability = (service time - down time) / service time * 100000

This gives thousandths of a percent. It is worked out exactly and then rounded down to a whole number. If the
service time is 0, there is no availability.

The overall availability uses the same formula with the service time and the down time of all months added up.

## Output

    {"months": [{"month": "YYYY-MM", "incidents": int, "excused": int, "down": int,
                 "availability": int or null}, ...],
     "overall": int or null}

- `months` has one entry per month of the report, earliest first.
- `incidents` is the number of incidents whose first minute lies in the month.
- `excused` is the number of excused minutes, and `down` the down time in minutes.
- `availability` and `overall` are `null` if there is no availability.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
