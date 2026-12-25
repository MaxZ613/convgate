# Kinds of mistake: `sensor_rollup`

From `tasks/sensor_rollup/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| interval edges | Intervals: the end is included, the beginning is excluded | It includes the beginning and excludes the end. |
| label | Intervals: the label is the time at which the interval ends | It uses the time at which the interval begins. |
| outside readings | Intervals: readings in none of the intervals are ignored | It counts them in the first or the last interval. |
| resent choice | Resent readings: the highest `received` wins, then the first in the list | It uses all of them, the last in the list, or the later one when `received` is equal. |
| suspect too early | Resent readings: suspect readings are removed after the selection | It removes them first, so an older reading takes their place, or doesn't remove them. |
| even median | Interval values: the lower of the two middle values | It takes the mean of the two or the upper one. |
| fill limit | Interval values: at most `max_fill` intervals in a row are filled, the rest have no value | It fills without limit, one too many, or nothing at all in a gap that is too long. |
| leading gap | Interval values: no value before the first interval with readings | It fills these intervals backwards or with 0. |
| alarm limits | Alarm: on at or above `alarm_on`, off only below `alarm_off` | It turns on only above `alarm_on`, or off at exactly `alarm_off`. |
| alarm hold | Alarm: once on, it stays on until a value below `alarm_off` | It compares each value with `alarm_on` alone. |
| alarm without value | Alarm: an interval without a value leaves it as it was | It turns the alarm off there. |
| summary values | Summary: filled intervals are left out, and interval values are used | It takes filled intervals into the percentile, or uses the single readings. |
| percentile position | Summary: `percentile * n / 100`, rounded up, counted from 1 | It rounds down or to the nearest number, counts from 0, or takes a value between two others. |
| readings count | Output: `readings` is the number of remaining readings, 0 if filled | It counts suspect or replaced readings, or repeats the number for a filled interval. |
