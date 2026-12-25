# Report s3b, job 3: kinds of mistake for nine older tasks

## For the user

- Each of the nine older tasks now has a list of the kinds of mistake a solver could make: 118 kinds in all.
- The lists come from the task texts alone. I opened no solutions, checks, model attempts or earlier results.
- For every kind there is an allowed input below on which the mistake changes the answer. I worked these out by hand and
  didn't run them.
- Nothing needs a decision from you.

| Task | Kinds |
|---|---|
| window_top | 10 |
| utc_days | 10 |
| daily_z | 14 |
| invoice_run | 14 |
| loan_schedule | 14 |
| shift_pay | 14 |
| cohort_retention | 14 |
| sensor_rollup | 14 |
| season_table | 14 |

## Deviations

- None from the brief. `docs/progress.md` is left to the planner.

## Decisions

- Several ways to break the same rule are usually one kind with an "or", as in `room_bookings.md`. This also keeps the
  longer tasks at 14. The input given below shows at least one of the ways, not always all of them.
- "Each call must be independent of the others" stands in every spec but is no kind. Breaking it shows only over several
  calls, not on one input.
- The limits on time and memory, and `1` against `1.0`, are no kinds either: they are about form, not about the rules
  of a task.

## Open questions

- Some kinds sit close together, such as "disqualification dropped" and "disqualification for free" in season_table, or
  "whole day observed" and "retained unobserved" in cohort_retention. They break different rules, but an input that
  shows one often shows the other. If they land in different sets, the sets are a little less separate there.

## An input that shows each kind

### window_top

| Kind | Input, and the right answer where it helps |
|---|---|
| window edges | `start` 0, `width` 10, `count` 2, one event at `t` 10: it belongs to window 1 only. |
| window origin | `start` 3, `width` 10, `count` 2, one event at `t` 11: window 0. |
| outside events | `start` 0, `width` 10, one event at `t` -5. |
| key total | One key with values 2 and 3 in the same window: 5. |
| order | Totals 2 and -9 with `k` 1: the key with 2 is kept. |
| cut at k | Three keys with equal totals and `k` 2: two pairs. |
| ranking scope | `k` 1, key a has 9 in window 0, key b has 1 in window 1: window 1 shows b. |
| low totals | One key with values 3 and -3 in a window: it is listed with 0. |
| absent keys | `k` 2, key a only in window 0, key b only in window 1. |
| empty windows | `count` 3 and one event, in window 0: two empty lists follow. |

### utc_days

| Kind | Input, and the right answer where it helps |
|---|---|
| local day | `2024-05-01T23:30:00-02:00` belongs to 2 May. |
| offset sign | `2024-05-01T20:00:00+05:00` belongs to 1 May, not 2 May. |
| offset minutes | `2024-05-02T00:15:00+00:30` belongs to 1 May. |
| negative minutes | `2024-05-01T20:45:00-03:30` belongs to 2 May. |
| midnight | `2024-05-02T00:00:00Z` belongs to 2 May. |
| range ends | `first_day` and `last_day` both 2024-05-01: one pair. |
| empty days | Three days and one event, on the first day. |
| other days | One event on the day before `first_day`. |
| day total | Values 5 and -2 on one day: 3. |
| leap years | `first_day` 1900-02-28, `last_day` 1900-03-01: two days, no 29 February. |

### daily_z

| Kind | Input, and the right answer where it helps |
|---|---|
| UTC day | An event at `2024-03-02T00:30:00+01:00` belongs to 1 March. |
| output days | `first_day` equal to `last_day`: one entry. |
| day total | Two identical events of value 5 on the day scored, baseline 1 and 3: the total is 10. |
| own day | `lookback` 2, totals 1, 3 and 10 on three days in a row, third day scored. |
| lookback length | `lookback` 2, totals 50, 1, 3 and 5 on four days in a row, fourth day scored: 50 stays out. |
| gaps as zero | `lookback` 3, totals 1, none, 3 and 5 on four days, fourth day scored. |
| gaps replaced | `lookback` 3, totals 10, 1, none, 3 and 5 on five days, fifth day scored: 10 stays out. |
| zero total | Values 3 and -3 on the day scored, baseline 1 and 3: a number, not `null`. |
| early events | Events on the two days before `first_day` and on `first_day`, which is scored. |
| score formula | Baseline 1 and 5, total 10: 7 divided by the square root of 8. |
| sample deviation | Baseline 1 and 3, total 5: the deviation is the square root of 2, not 1. |
| short baseline | `lookback` 5 and only two earlier days with events, totals 1 and 3: a number. |
| flat baseline | Baseline 2 and 2, total 5. |
| empty day scored | Baseline 1 and 3, no events on the day scored. |

### invoice_run

| Kind | Input, and the right answer where it helps |
|---|---|
| tier edge | `up_to` 10 without discount, then 10 %; one line with quantity 10: no discount. |
| product volume | Two lines of one product, 6 each, `up_to` 10 in the first tier: both are in the second. |
| credit in volume | Lines of 12 and -5 of one product, `up_to` 10 in the first tier: the volume is 12. |
| credit volume discount | Lines of 12 and -5 of one product with a discount in the tier of 12. |
| whole line | Quantity 12, no discount up to 10, 10 % above: all 12 get 10 %. |
| credit customer discount | Customer discount 10 %, lines of 10 and -5 at price 100: the credit line's net is -450. |
| discount base | Gross 1000, both discounts 10 %: 100 and then 90. |
| discount rounding | Gross 50 with a customer discount of 1 %: a discount of 0. |
| minimum base | Minimum 500, gross 550, customer discount 10 %: a top-up of 5. |
| credit-only invoice | One line with quantity -1 and price 100, minimum 500. |
| top-up use | One line of 300, minimum 500, rate 20 %: `net` 500, tax 100. |
| tax rounding | Net amounts 2 and 3 in one class at 10 %: 0.5, so a tax of 1. |
| classes listed | One line in a class with rate 0: the pair is listed with 0. |
| invoice order | One customer with invoices of 1 and 2 January: the later one comes first. |

### loan_schedule

| Kind | Input, and the right answer where it helps |
|---|---|
| short month | `first_due` 2025-01-31, every month: 28 February, then 31 March. |
| working days | Due on Friday 2025-07-04, a holiday: paid on Monday 7 July. |
| month turn | Due on Saturday 2025-05-31: paid on Friday 30 May. |
| period ends | Due on Sunday 2025-06-15, paid on the 16th: interest runs to the 15th. |
| 30-day months | `start` 2025-01-15, `first_due` 2025-03-15: 60 days, not 59. |
| month-end steps | A period from 2025-02-28 to 2025-03-31: 30 days. |
| interest rounding | `principal` 10000, `rate` 6, 30 days: 0.5, so 0. |
| earlier extras | A large extra payment ten days before the first payment. |
| extras on the day | A large extra payment on the first payment date. |
| extras by payment date | Due on Sunday 2025-06-15, paid on the 16th, an extra payment dated the 15th: it comes off before the interest. |
| regular part | `principal` 10000, `count` 3, an extra payment of 1000 before the first payment: the part stays 3333. |
| last payment | `principal` 10000, `count` 3, no extra payments: the last part is 3334. |
| extra too large | `principal` 10000 and an extra payment of 20000: `extra` is 10000. |
| end of schedule | The whole loan paid back by an extra payment before the first of 3 payments: one payment is listed. |

### shift_pay

| Kind | Input, and the right answer where it helps |
|---|---|
| site offset | Offset `+02:00`, a shift from `2025-06-07T21:00Z` to `23:00Z`: half of it is on Sunday. |
| week start | One shift on a Sunday. |
| past midnight | A shift from Saturday 22:00 to Sunday 02:00 site time. |
| break limit | `break_after` 360, `break_minutes` 30, a shift of 360 minutes: all are paid. |
| break place | A shift from 16:00 to 23:00 with a break of 30 minutes and a night extra: 30 night minutes, not 60. |
| break minutes counted | Two shifts with breaks whose paid minutes together equal `weekly_limit`: no overtime. |
| overtime order | Limit 480, night and overtime extras both 50, a night shift and a later day shift of 480 minutes each, listed the other way round. |
| overtime scope | One employee with 300 minutes in each of two weeks, limit 480: no overtime. |
| holiday in the limit | Limit 480, 480 minutes on a holiday and 480 on the next day: no overtime. |
| night hours | A shift from 05:00 to 07:00 with a night extra: 60 night minutes. |
| highest extra | A night shift on a holiday, night extra 50, holiday extra 100: 100, not 150. |
| pay rounding | Rate 30 and one shift of 1 minute: 0.5, so 1. |
| minute totals | Night extra 100, overtime extra 50, limit 0, one night shift: all its minutes are overtime minutes. |
| entries listed | A shift that ends on Sunday at 00:30 with a break of 30 minutes: no entry for the new week. |

### cohort_retention

| Kind | Input, and the right answer where it helps |
|---|---|
| written offset | A user with offset `+00:00` whose first activity is written `2024-03-09T23:00:00-05:00`: it is on Sunday 10 March. |
| closing event | A user who starts, closes a day later and has another activity event after that; day 2 is asked for. |
| end of observation | A user whose only activity is at `observed_until`: in no cohort. |
| activity types | A user whose only event has a type in neither list: in no cohort. |
| start and returns | A user with two equal activity events, day 0 fully observed: retained on day 0. |
| cohort week | A user who starts on a Sunday. |
| own calendar | Offset `+01:00`, start on a Saturday at 23:30 UTC: the week that begins the next day. |
| 24-hour days | Start at 20:00, return at 08:00 the next morning: day 0, not day 1. |
| day edges | A return exactly 24 hours after the start: day 1. |
| whole day observed | `observed_until` 36 hours after the start: not observed on day 1. |
| retained unobserved | `observed_until` 36 hours after the start, a return after 30 hours: `retained` 0 on day 1. |
| weeks between | Two users whose starts are two weeks apart: three entries. |
| cohort size | A user who closes an hour after the start: `users` 1, `observed` 0. |
| rate | Three users observed on a day, two of them retained: 6666. |

### sensor_rollup

| Kind | Input, and the right answer where it helps |
|---|---|
| interval edges | `start` 0, `width` 10, `count` 2, a reading at time 10: the first interval. |
| label | `start` 0, `width` 10: the first label is 10. |
| outside readings | `start` 100, `width` 10, a reading at time 50. |
| resent choice | Two readings at time 5: value 1 received at 8, then value 9 received at 6. Value 1 is used. |
| suspect too early | Two readings at time 5: a good one received at 6 and a suspect one received at 8. None remains. |
| even median | Values 1 and 4 in one interval: 1. |
| fill limit | `max_fill` 1, three empty intervals after one with readings: only the first is filled. |
| leading gap | `count` 2, one reading, in the second interval. |
| alarm limits | `alarm_on` 10 and a value of 10: on. |
| alarm hold | `alarm_on` 10, `alarm_off` 5, values 10 and then 7: still on. |
| alarm without value | `max_fill` 0, a value at `alarm_on`, then an empty interval: still on. |
| summary values | `percentile` 75, `max_fill` 2, values 1, filled, filled, 9: the summary is 9. |
| percentile position | Values 1, 2 and 3, `percentile` 40: position 1.2 becomes 2, so 2. |
| readings count | A good and a suspect reading at different times in one interval: 1. |

### season_table

| Kind | Input, and the right answer where it helps |
|---|---|
| end of the list | `points` 10 and 5, a player in place 3: 0. |
| shared points | `points` 10, 5 and 2, two players in place 2: 3 each. |
| half day | One event, on `half_until`. |
| half points | `points` 5, a win in the early season: 3. |
| disqualification dropped | `best` 2, results of 10 and 8 and a disqualification: the 8 is dropped. |
| disqualification for free | `best` 2, results of 10 and 8 and a disqualification: only the 10 and the disqualification count. |
| best results | `best` 1, a win in the early season worth 5 after halving and a later result worth 6: the 6 counts. |
| equal results | `best` 1, two results of 10 points: the earlier day is dropped. |
| starts | `min_starts` 3, `best` 2, two placed results and a disqualification: 3 starts, ranked. |
| players not ranked | `min_starts` 2, the player with the most points has one start: listed last, and another player has rank 1. |
| first places | `best` 2, one player with a win of 10 and another with two results of 5: the first is ahead. |
| points of all results | `best` 1, two players with a win of 10 each and dropped results of 4 and 2: the one with 4 is ahead. |
| shared rank | Two players tied for second place in every respect and one below them: 1, 2, 2, 4. |
| listing order | `best` 1, three results, where the later of the two dropped ones comes first in `events`. |
