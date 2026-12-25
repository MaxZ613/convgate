# Irrigation plan

The controller of a garden waters a number of zones, each every few days. From the settings and the rain of a period it works
out which zones ran on which day, and when.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"rain": [int, ...], "off_days": [int, ...],
     "rain_limit": int, "rain_delay": int,
     "open": int, "close": int, "max_zones": int, "max_flow": int,
     "percent": int, "minutes_per_mm": int, "min_run": int,
     "zones": [{"name": str, "first_due": int, "interval": int, "minutes": int, "flow": int, "covered": bool}, ...]}

| Field | Meaning |
|---|---|
| `rain` | the rain of each day in millimetres; the first number is day 1, and the period has as many days as there are numbers |
| `off_days` | the numbers of the days on which watering is not allowed |
| `rain_limit`, `rain_delay` | the rain that stops watering, in millimetres, and for how many further days |
| `open`, `close` | the time of day between which zones may run, in minutes after midnight |
| `max_zones`, `max_flow` | how many zones may run at once, and how much water they may draw together, in litres per minute |
| `percent` | the seasonal setting, a percentage of the zones' `minutes` |
| `minutes_per_mm` | by how many minutes a millimetre of rain shortens a run |
| `min_run` | the shortest useful run, in minutes |
| `name` | the zone's name, made of the letters `a` to `z`; all names are different |
| `first_due` | the number of the day on which the zone is first due |
| `interval` | the number of days from one watering to the next |
| `minutes` | how long the zone runs at a seasonal setting of 100 |
| `flow` | the water the zone draws while it runs, in litres per minute |
| `covered` | `true` if the zone is under a roof |

`off_days` is in no particular order and has no repeats. It may be empty.

Sizes: 1 to 60 days, 1 to 20 zones, `off_days` from 1 to the number of days, `rain` from 0 to 100, `rain_limit` from 1 to 100,
`rain_delay` from 0 to 10, `open` from 0 to 1439, `close` from `open + 1` to 1440, `max_zones` from 1 to 20, `max_flow` from 1
to 1000, `percent` from 1 to 200, `minutes_per_mm` from 0 to 20, `min_run` from 1 to 60, `first_due` and `interval` from 1 to
60, `minutes` from 1 to 600, and `flow` from 1 to `max_flow`. Names have 1 to 12 letters.

## Days without watering

Nothing is watered on an off day.

A day with `rain_limit` millimetres of rain or more is a rain day, whether or not it is an off day. Nothing is watered on a rain
day, nor on the `rain_delay` days that follow it. Off days are not counted among these following days: with a delay of 2, the
stop covers the next 2 days that are not off days. If another rain day comes during the delay, its own delay is counted from
that day, and watering resumes when no delay is left.

All other days are open days.

## Due zones

A zone is due for the first time on day `first_due`. After it has been watered, it is next due `interval` days after the day
on which it was watered. A zone that is due and isn't watered that day, for whatever reason, stays due until it is.

## Run time

The run time of a due zone is worked out on each open day:

1. Take `percent` percent of the zone's `minutes`, rounded up to a whole minute.
2. Unless the zone is covered, subtract `minutes_per_mm` minutes for each millimetre of rain since the zone was last watered.
   This is the rain of all days after the day of that watering, up to and including the current day. For a zone that
   hasn't been watered yet, it is the rain of all days from day 1 on.

If the result is less than `min_run` minutes, the zone doesn't need to run. It is then skipped, which counts as being watered
on that day.

## Order and start times

The due zones that are not skipped are placed one after the other, in this order:

1. the zone that has been due since the earliest day first;
2. of zones due since the same day, the one with the longer run time first;
3. then in the order of `zones`.

Each zone runs once, without interruption, for its run time. It starts at the earliest minute that meets all of these:

- it is not before `open`, and not before the start of any zone already placed on that day;
- at no time during the run are more than `max_zones` zones running, this one included;
- at no time during the run do the running zones draw more than `max_flow` together, this one included.

A zone no longer runs at the minute at which it ends, so another one can take its place at that minute.

A zone whose run would end after `close` is not placed. It is put off, which means it isn't watered on that day and doesn't
affect the zones after it, which are still placed if they can be. A run may end exactly at `close`.

## Output

A list with one entry per day, day 1 first:

    {"day": int, "status": "open" or "off" or "rain", "runs": [{"zone": str, "start": int, "end": int}, ...],
     "skipped": [str, ...], "put_off": [str, ...]}

- `status` is `off` on every off day, `rain` on the other days without watering, and `open` on open days.
- `runs` holds the zones that ran, in the order in which they were placed. `start` and `end` are in minutes after midnight.
- `skipped` holds the names of the skipped zones, in the order of `zones`.
- `put_off` holds the names of the zones that were put off, in the order in which their turn came.

On days that are not open, the three lists are empty.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
