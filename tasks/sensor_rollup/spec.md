# Sensor rollup

A rollup turns the raw readings of one sensor into a series of equal intervals, with one value per interval, an alarm
state and one summary figure for the whole series.

Write a Python function `solve(data)`. `data` is a decoded JSON object and the return value must be a JSON value.

Use Python 3.13 and its standard library only. `solve` is called many times in one process, and each call must be
independent of the others. A call may take at most 5 seconds. The process has 512 MB of memory and can't write
files.

## Input

    {"readings": [{"time": int, "received": int, "value": int, "suspect": bool}, ...],
     "start": int, "width": int, "count": int,
     "max_fill": int, "percentile": int,
     "alarm_on": int, "alarm_off": int}

| Field | Meaning |
|---|---|
| `time` | when the sensor took the reading, in whole seconds |
| `received` | when the server got it, in whole seconds, never before `time` |
| `value` | the measured value; it may be negative |
| `suspect` | `true` if the sensor marked the reading as unreliable |
| `start` | where the first interval begins, in whole seconds |
| `width` | length of an interval in seconds |
| `count` | number of intervals |
| `max_fill` | the limit on filling intervals |
| `percentile` | which percentile the summary reports |
| `alarm_on`, `alarm_off` | the two alarm limits; `alarm_off` is not above `alarm_on` |

`readings` is in no particular order and may be empty.

Sizes: at most 200 readings, `width` from 1 to 86400, `count` from 1 to 100, `max_fill` from 0 to 100, `percentile`
from 1 to 100. Times, `received` and `start` run from 0 to 2,000,000,000. Values and alarm limits run from -1,000,000 to
1,000,000.

## Intervals

The intervals follow each other without gaps from `start` on, each `width` seconds long. An interval includes the
second at which it ends and excludes the second at which it begins. Its label is the time at which it ends.

Readings that fall in none of the `count` intervals are ignored.

## Resent readings

Sensors resend readings after a lost connection, sometimes with a corrected value or mark. Of all readings with the same
`time`, only the one with the highest `received` is used. If several of them share that `received`, the one that comes
first in `readings` is used.

Suspect readings are removed after this selection.

## Interval values

The value of an interval is the median of the values of its remaining readings. With an even number of readings, the
median is the lower of the two middle values.

An interval without remaining readings is filled: it takes the value of the interval just before it. At most `max_fill`
intervals in a row are filled. Any further intervals up to the next one with readings have no value, and neither do
intervals before the first one with readings.

## Alarm

The alarm is off before the first interval. It turns on in an interval whose value is at or above `alarm_on`. Once on, it
stays on until an interval whose value is below `alarm_off`, and it is off from that interval on, until it turns on again.
An interval without a value leaves the alarm as it was.

## Summary

The summary figure is a percentile of the interval values. Filled intervals and intervals without a value are left out of
it. With the `n` values that are left sorted from lowest to highest, it is the value at position
`percentile * n / 100`, rounded up to a whole number, where the lowest value has position 1.

## Output

    {"intervals": [{"label": int, "readings": int, "value": int or null, "alarm": bool}, ...],
     "summary": int or null}

- `intervals` has one entry per interval, `count` in all, earliest first.
- `readings` is the number of remaining readings in the interval, so 0 for a filled one.
- `value` is `null` if the interval has no value.
- `alarm` is `true` if the alarm is on in that interval.
- `summary` is `null` if no interval has readings.

Objects have exactly the keys shown. Numbers are integers (`1`, not `1.0`).
