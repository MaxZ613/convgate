# Kinds of mistake: `daily_z`

From `tasks/daily_z/spec.md` alone, in the order of the spec.

| Kind | Rule it breaks | What the solution does |
|---|---|---|
| UTC day | Output: an event belongs to the day that holds its UTC time | It takes the date as written in `at`, or applies the offset the wrong way round. |
| output days | Output: one entry per day, `first_day` and `last_day` included | It leaves out one end of the range, or lists only days with events. |
| day total | Output: a day's total is the sum over all its events | It scores single events, or counts events with the same `at` once. |
| own day | Output: `d` is not in its own baseline | It takes the total of `d` into the baseline. |
| lookback length | Output: the baseline covers exactly `lookback` days | It reaches one day too far back or not far enough. |
| gaps as zero | Output: days with no events don't count as 0 | It puts a 0 in the baseline for each day without events. |
| gaps replaced | Output: no earlier day takes the place of a day with no events | It uses the last `lookback` days that have events. |
| zero total | Output: a day with events has a total, which may be 0 | It treats a day whose total is 0 as a day with no events. |
| early events | Output: events before `first_day` count towards baselines | It drops all events before `first_day` first. |
| score formula | Output: total minus mean, divided by the standard deviation, within the tolerance | It leaves out the mean, divides by the variance, or rounds the score to a few decimals. |
| sample deviation | Output: `n - 1` in the denominator | It divides by `n`. |
| short baseline | Output: `null` only below 2 totals | It gives a number for a baseline of one total, or asks for more than 2 totals. |
| flat baseline | Output: `null` if all totals of the baseline are equal | It gives 0 or another number instead of `null`. |
| empty day scored | Output: `null` if `d` has no events | It scores a day without events as if its total were 0. |
