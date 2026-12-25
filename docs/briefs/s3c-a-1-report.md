# Report s3c, set A, group 1

## For the user

- All 52 made-up bugs are written, one for every kind in set A of the 8 tasks. Nothing was thrown out.
- Every one is wrong on truth. For each I read one failing input and its output, and the bug's own rule explains it.
- No bug crashed or timed out on any of the 3,000 truth inputs of its task.
- The naive grader rejects 24 of 52, the random grader 50 of 52. No bug was chosen or changed because of that.
- Nothing is committed. No calls, downloads or new dependencies.

## Bugs

"Truth" is the number of the 3,000 truth inputs failed. "Naive" is the spec's examples alone. "Random" is the 200 random
inputs alone, with the seed that `python -m convgate` uses.


### window_top

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| absent_keys | it lists keys with no event in the window with total 0 | 2397 | rejects | rejects |
| order | it lists the largest totals of a window smallest first | 1147 | rejects | rejects |
| outside_events | it counts events before the first window or after the last one in the nearest window | 1810 | passes | rejects |
| ranking_scope | it picks the top `k` keys over all events and shows only those in each window | 688 | rejects | rejects |
| window_origin | it lines the windows up with multiples of `width` instead of with `start` | 1383 | passes | rejects |

### utc_days

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| day_total | it counts the events of a day instead of adding up their values | 2102 | rejects | rejects |
| local_day | it takes the date as written in `at`, without converting it to UTC | 1931 | rejects | rejects |
| negative_minutes | it takes the hours of a negative offset as negative but its minutes as positive | 1039 | passes | rejects |
| offset_minutes | it uses only the hours of the offset | 1229 | passes | rejects |
| range_ends | it leaves out the last day of the list | 3000 | rejects | rejects |

### daily_z

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| day_total | it counts several events with the same `at` only once | 358 | passes | passes |
| empty_day_scored | it scores a day without events as if its total were 0 | 1693 | rejects | rejects |
| flat_baseline | it gives 0 instead of `null` when all totals of the baseline are equal | 717 | passes | passes |
| gaps_as_zero | it counts days without events as 0 in the baseline | 1951 | rejects | rejects |
| output_days | it leaves out the entry for `last_day` | 3000 | rejects | rejects |
| own_day | it takes the total of the day itself into its baseline | 2338 | rejects | rejects |
| sample_deviation | it divides by `n` instead of `n - 1` in the standard deviation | 1443 | rejects | rejects |

### invoice_run

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| classes_listed | it leaves out tax classes whose tax is 0 | 799 | passes | rejects |
| credit_customer_discount | it gives credit lines no customer discount | 1623 | rejects | rejects |
| invoice_order | it turns round the input order of a customer's invoices issued on the same day | 859 | passes | rejects |
| minimum_base | it compares the amount before discounts with the minimum | 979 | passes | rejects |
| tier_edge | it puts a volume equal to a tier's `up_to` in the next tier | 860 | passes | rejects |
| top_up_use | it leaves the top-up out of the taxable amount | 1072 | rejects | rejects |
| whole_line | it gives each tier's discount only to the part of the volume that lies in that tier | 1380 | rejects | rejects |

### loan_schedule

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| end_of_schedule | it goes on listing payments of 0 after the balance has reached 0 | 456 | rejects | rejects |
| extra_too_large | it reports the whole amount of an extra payment in `extra`, also the part that is not owed | 272 | passes | rejects |
| extras_on_the_day | it takes extra payments made on the payment date off before the interest is worked out | 776 | passes | rejects |
| interest_rounding | it rounds an exact half of a cent of interest up | 158 | passes | rejects |
| last_payment | its last payment repays only the regular part and leaves the remainder owed | 809 | rejects | rejects |
| short_month | after a month that is too short it keeps the shortened day for all later due dates | 611 | passes | rejects |
| working_days | it steps over a holiday once and then over a weekend, without looking for a holiday again | 313 | passes | rejects |

### shift_pay

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| break_limit | it takes a break from a shift of exactly `break_after` minutes | 471 | passes | rejects |
| entries_listed | it orders the entries by employee first and then by week | 720 | passes | rejects |
| highest_extra | it adds up all the percentages that apply to a minute | 1497 | passes | rejects |
| holiday_in_the_limit | it counts minutes on holidays towards the weekly limit and as overtime | 609 | passes | rejects |
| minute_totals | it leaves overtime that earned another percentage out of `overtime_minutes` | 878 | passes | rejects |
| overtime_scope | it goes on counting an employee's regular minutes from one week into the next | 868 | passes | rejects |
| site_offset | it takes the site's offset off UTC instead of adding it | 2055 | rejects | rejects |

### cohort_retention

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| cohort_size | `users` counts only the users who are observed on at least one of the days | 802 | passes | rejects |
| cohort_week | it begins weeks on Monday | 2861 | rejects | rejects |
| rate | it rounds the rate to the nearest basis point | 398 | passes | rejects |
| retained_unobserved | it counts a return on a day that is not fully observed as retained | 379 | passes | rejects |
| weeks_between | it leaves out weeks without users | 287 | rejects | rejects |
| whole_day_observed | it counts a user as observed on a day that has only begun before the end of observation | 974 | rejects | rejects |
| written_offset | it ignores the offset written with a time and takes the time as UTC | 2098 | passes | rejects |

### sensor_rollup

| Kind | Way chosen | Truth | Naive | Random |
|---|---|---|---|---|
| alarm_hold | it turns the alarm off at any value below `alarm_on` | 491 | rejects | rejects |
| alarm_limits | it turns the alarm off at a value of exactly `alarm_off` | 243 | passes | rejects |
| fill_limit | it fills one interval more than `max_fill` in a row | 1207 | passes | rejects |
| label | it labels an interval with the time at which it begins | 3000 | rejects | rejects |
| leading_gap | it fills intervals before the first one with readings with 0 | 1040 | rejects | rejects |
| outside_readings | it counts readings before the first interval or after the last one in the nearest interval | 1097 | passes | rejects |
| readings_count | it counts suspect readings in `readings` | 1588 | rejects | rejects |

## Thrown out

None. No bug needed a second way either: each was wrong on truth as first written.

## Checks

- The test files of the 8 tasks, `test_tasks.py` and `test_end_to_end.py`: 422 passed, none failed. The rest of the suite
  was not run.
- Each bug starts from one of its task's two tuning solutions. Uses per solution are 2 and 3 in the tasks with 5 kinds, and
  3 and 4 in the tasks with 7.

## Deviations

- `python -m convgate` has no column for the random grader alone: "more examples" is the naive examples plus the random
  inputs. I worked out the random column separately, with the same inputs and seed. Naive plus random also rejects 50.
- The two batches of test files took 2 to 3 minutes, over the brief's limit of about one minute per command. So did some
  of the checks that ran several tasks in one command.
- I took the failing input to read from all failures of a bug (the shortest one), not from the first five in `data/`.
- The bugs were made by a script that edits the tuning solutions, so they share most of their code with them.

## Open questions

- Some kinds have knock-on effects by nature. With `written_offset` the end of observation moves too, and with
  `gaps_as_zero` a baseline is never too short. I counted these as the same rule.
- `minimum_base` also works the top-up out from the amount before discounts, because the spec calls the top-up "the
  difference". I took that as one mistake, not two.
