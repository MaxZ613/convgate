# Report s3c, set B, group 1

## For the user

- All 52 kinds of mistake that set B has in these eight tasks now have one made-up wrong solution each. Every one is wrong
  on truth, and none was thrown out.
- The grader with only the examples (naive) rejects 26 of 52. The one with extra random inputs rejects 45 of 52.
- None of them crashes, times out or returns an unreadable answer on any of the 3,000 truth inputs.
- Nothing needs a decision from you.

| Task | Bugs | Naive rejects | Random rejects |
|---|---|---|---|
| window_top | 5 | 3 | 4 |
| utc_days | 5 | 3 | 3 |
| daily_z | 7 | 6 | 7 |
| invoice_run | 7 | 3 | 7 |
| loan_schedule | 7 | 4 | 6 |
| shift_pay | 7 | 2 | 7 |
| cohort_retention | 7 | 2 | 5 |
| sensor_rollup | 7 | 3 | 6 |
| All | 52 | 26 | 45 |

## The bugs

They are in `tasks/<task>/wrong/b/`. "Random" is the column `more examples` of `python -m convgate <task> wrong/b`.

### window_top

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| window edges | counts an event exactly at the end of a window in that window too | 1,912 | passes | rejects |
| key total | adds up the number of events per key instead of their values | 2,285 | rejects | rejects |
| cut at k | keeps every key whose total ties with the last one inside the cut | 694 | passes | passes |
| low totals | leaves out keys whose total is 0 or negative | 1,820 | rejects | rejects |
| empty windows | leaves out the windows that have no events | 2,073 | rejects | rejects |

### utc_days

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| offset sign | adds the offset to the local time instead of taking it off | 2,181 | rejects | rejects |
| midnight | counts an event at exactly midnight UTC in the day before | 1,473 | passes | passes |
| empty days | lists only the days that have events | 2,427 | rejects | rejects |
| other days | also lists days outside the range when they have events | 2,172 | rejects | rejects |
| leap years | takes every fourth year as a leap year, 1900 and 2100 included | 234 | passes | passes |

### daily_z

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| UTC day | puts an event on the date written in `at`, whatever its offset | 2,072 | rejects | rejects |
| lookback length | takes one day too few into the baseline | 1,262 | rejects | rejects |
| gaps replaced | takes the last `lookback` days that have events, however far back they are | 1,245 | rejects | rejects |
| zero total | treats a day whose total is 0 as a day with no events | 330 | passes | rejects |
| early events | drops all events before `first_day`, also for the baselines | 1,383 | rejects | rejects |
| score formula | rounds each score to 4 decimals | 1,154 | rejects | rejects |
| short baseline | gives `null` for a baseline of exactly 2 totals as well | 664 | rejects | rejects |

### invoice_run

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| product volume | looks up the tier with the quantity of each line alone | 1,012 | passes | rejects |
| credit in volume | takes the quantity of credit lines off the volume of their product | 557 | passes | rejects |
| credit volume discount | gives credit lines the volume discount of their product | 1,700 | passes | rejects |
| discount base | works the customer discount out on the gross amount | 1,756 | rejects | rejects |
| discount rounding | rounds an exact half cent of a discount up | 784 | rejects | rejects |
| credit-only invoice | tops an invoice with only credit lines up to the minimum | 1,072 | rejects | rejects |
| tax rounding | rounds an exact half cent of tax to the even cent | 650 | passes | rejects |

### loan_schedule

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| month turn | moves a payment to the next working day even if that is in the next month | 1,532 | passes | rejects |
| period ends | counts the interest days between payment dates instead of due dates | 2,094 | rejects | rejects |
| 30-day months | counts calendar days for the interest instead of months of 30 days | 2,459 | rejects | rejects |
| month-end steps | leaves the last day of February as it is when a period starts there | 707 | passes | rejects |
| earlier extras | works the interest out before the earlier extra payments are taken off | 1,088 | rejects | rejects |
| extras by payment date | places extra payments by due dates instead of payment dates | 804 | passes | passes |
| regular part | works the regular part out again after an extra payment | 1,025 | rejects | rejects |

### shift_pay

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| week start | begins weeks on Monday | 2,868 | rejects | rejects |
| past midnight | gives every minute of a shift to the day and week in which the shift starts | 1,192 | passes | rejects |
| break place | puts the break in the middle of the shift | 1,107 | passes | rejects |
| break minutes counted | lets break minutes use up `weekly_limit` | 706 | rejects | rejects |
| overtime order | takes an employee's shifts in input order when it counts towards `weekly_limit` | 694 | passes | rejects |
| night hours | counts the minute that begins at 06:00 as night work | 1,212 | passes | rejects |
| pay rounding | rounds an exact half cent of pay to the even cent | 301 | passes | rejects |

### cohort_retention

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| closing event | ends the observation at the latest closing event instead of the earliest | 130 | passes | rejects |
| end of observation | still counts an event at exactly the end of observation | 131 | passes | passes |
| activity types | counts events of every type that isn't a closing type as activity | 543 | passes | rejects |
| start and returns | counts the start as a return on day 0 | 804 | rejects | rejects |
| own calendar | puts users in cohorts by the week in UTC | 583 | passes | rejects |
| 24-hour days | uses the calendar days of the user's own offset, day 0 being the date of the start | 1,945 | rejects | rejects |
| day edges | puts a return at exactly N times 24 hours after the start into the day before | 1,190 | passes | passes |

### sensor_rollup

| Kind | Way chosen: the solution | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| interval edges | counts the second at which an interval begins as part of it and leaves out the one at which it ends | 1,666 | rejects | rejects |
| resent choice | uses the last reading in the list when several share the highest `received` | 834 | passes | passes |
| suspect too early | removes suspect readings first, so an older reading can take the place of one | 612 | passes | rejects |
| even median | takes the upper of the two middle values | 1,282 | rejects | rejects |
| alarm without value | turns the alarm off in an interval without a value | 735 | passes | rejects |
| summary values | takes the values of filled intervals into the percentile | 198 | passes | rejects |
| percentile position | rounds the position of the percentile down, to 1 at least | 759 | rejects | rejects |

## How they were checked

- The table comes from `python -m convgate <task> wrong/b`, run once more on the final files.
- For each bug I took its shortest failing truth input, dropped list items while it still failed and stayed allowed by
  the task's `valid.py`, and read what came out against the reference. In each case the difference comes from the kind's
  own rule.

## Thrown out

None. No bug needed a second way, and none was changed after its verdicts were known.

## Deviations

- Two solutions, `utc_days/offset_sign` and `utc_days/leap_years`, are written from scratch: neither right solution does its
  own calendar or offset arithmetic. The other 50 start from the two tuning solutions: 4 and 3 bugs in the
  tasks with seven kinds, 3 and 2 in `window_top`, 2 and 1 in `utc_days`.
- Hyphens in a kind's name became underscores too: `30_day_months.py`, `24_hour_days.py`, `month_end_steps.py`.
- My first shrinking run didn't check that the shrunk inputs were still allowed. I fixed that and ran it again; the
  failures relied on here are from the second run.
- I listed the names in the `wrong` folders of `window_top`, `utc_days` and `daily_z`, which held only `smoke`, and the names in
  `docs/briefs/` that contain "report". I also read the start of `s3b-kinds-report.md` for its layout. I opened nothing the
  brief excludes.

## Open questions

- `cohort_retention/end_of_observation` shows only through users whose start lies exactly at the end, because a day that
  holds a return at that moment is never fully observed.
