# Report s3c-a-3: set A for the group 3 tasks

## For the user

- Each of the eight tasks now has 7 made-up bugs, one for every kind of set A: 56 in all.
- All 56 are wrong on truth. None had to be thrown out, and none needed a second try.
- The naive grader rejects 18 of 56, the random grader 48 of 56.
- For every bug I read the shortest truth input it fails, with its output, and found the failure caused by the broken rule.
  None of them crashes or times out on any of the 3,000 truth inputs of its task.
- Nothing was downloaded, no paid call was made, nothing is committed.

| Task | Bugs | Naive rejects | Random rejects |
|---|---|---|---|
| port_rules | 7 | 2 | 6 |
| click_sessions | 7 | 2 | 3 |
| trailing_stats | 7 | 4 | 7 |
| room_bookings | 7 | 0 | 4 |
| irrigation_plan | 7 | 1 | 7 |
| library_loans | 7 | 5 | 7 |
| rota_handover | 7 | 1 | 7 |
| grade_book | 7 | 3 | 7 |
| All | 56 | 18 | 48 |

"Random" is the column `more examples` of `python -m convgate <task> wrong/a`: the naive examples plus 200 random inputs, seed 1.

## The bugs

### port_rules

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| missing to | A rule without `to` applies to all ports from `from` on. | 1,012 | rejects | rejects |
| missing protocol | A missing protocol is taken from the last rule that is switched on. | 75 | passes | rejects |
| rule numbers | Rules are numbered after the switched-off ones have been taken out. | 621 | passes | rejects |
| final rules | After a `final` rule nothing more is read for any port of the protocol, whether or not the rule applies to it. | 431 | passes | rejects |
| reset and decision | After a `reset` the port counts as decided by the `reset` rule. | 121 | rejects | rejects |
| size of a gap | The gap between two ranges is measured one port too long, so a gap of exactly `max_gap` ports stays. | 350 | passes | passes |
| number of open ports | `open` is the sum of the lengths of the listed ranges, closed ports inside them included. | 482 | passes | rejects |

### click_sessions

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| devices apart | The events of a user are taken apart by device, for repeated clicks and for sessions. | 1,086 | passes | rejects |
| equal times | Events with the same time are put in order of their type instead of as listed. | 180 | passes | passes |
| repeat compared with | A click is compared with the click before it, even if that one was removed. | 220 | passes | passes |
| removed clicks | A removed click still keeps the session from going idle. | 117 | passes | passes |
| longest session | An event exactly `max_length` seconds after the first click no longer belongs to the session. | 113 | passes | passes |
| pings and idle time | Idle time is measured from click to click, so pings don't keep a session going. | 370 | rejects | rejects |
| leaves | A session with a `leave` ends at its last click instead of at the `leave`. | 825 | rejects | rejects |

### trailing_stats

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| own time in window | Samples with the same time that are listed earlier are part of a sample's window. | 2,296 | rejects | rejects |
| restart ignored | Windows reach back past restarts. | 921 | rejects | rejects |
| restart boundary | A restart also cuts the windows of samples taken at the very time of the restart. | 749 | passes | rejects |
| minimum count | Only samples with a value count towards `min_samples`. | 372 | passes | rejects |
| tied rank | Equal values all have the first of the places they take up together. | 1,436 | rejects | rejects |
| flag limit | A sample is flagged only if it differs from the mean by more than `limit`. | 731 | rejects | rejects |
| output order | Samples with the same time are turned around in the output as well. | 1,162 | passes | rejects |

### room_bookings

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| week anchor | Weeks are counted as periods of 7 days from `first` instead of calendar weeks from Monday. | 499 | passes | rejects |
| stop day | The day `stop` itself can still be a date of the series. | 702 | passes | rejects |
| stop after move | A booking that is moved to `stop` or later is dropped. | 262 | passes | rejects |
| skip against move | A date that is both skipped and moved keeps its moved booking. | 158 | passes | passes |
| stray move | A move makes a booking even if its `date` is not a date of the series. | 1,189 | passes | rejects |
| past midnight | Clashes are looked for only among bookings that start on the same day. | 165 | passes | passes |
| claim order | With equal priority, moved bookings are not put after the others. | 124 | passes | passes |

### irrigation_plan

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| rain on off day | Heavy rain on an off day doesn't start a delay. | 155 | passes | rejects |
| overlapping delays | The delays of several rain days are added up. | 164 | passes | rejects |
| percent rounding | The run time at the seasonal setting is rounded down. | 1,258 | passes | rejects |
| shortest run | A run of exactly `min_run` minutes is skipped too. | 546 | passes | rejects |
| skip as watering | A skipped zone doesn't count as watered, so it stays due and keeps its rain. | 889 | rejects | rejects |
| closing time | A run that would end exactly at `close` is put off. | 606 | passes | rejects |
| zone that doesn't fit | After the first zone that doesn't fit, no more zones are placed that day. | 553 | passes | rejects |

### library_loans

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| first_day_uncounted | Loan and renewal periods begin on the day after the borrowing or the request. | 2,392 | rejects | rejects |
| exceptions_misread | `open_dates` has no effect, so closed weekdays are always closed. | 519 | rejects | rejects |
| renewal_base | A renewal period is added to the due date instead of beginning on the day of the request. | 1,579 | rejects | rejects |
| renewal_shortens | A renewal replaces the due date even if the new one is earlier. | 530 | passes | rejects |
| renewal_count | A granted renewal that leaves the due date as it was isn't counted. | 1,062 | passes | rejects |
| overdue_day_count | Closed days count as overdue days too. | 1,911 | rejects | rejects |
| suspension_chain | Suspensions of one member run side by side. | 454 | rejects | rejects |

### rota_handover

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| lost_place | The rota goes round in a fixed order, so whoever is passed over waits a full round. | 511 | rejects | rejects |
| vacant_turn | A vacant turn sends the front of the queue to its back. | 240 | passes | rejects |
| void_swap | Swaps are made even if somebody isn't free for the turn they get. | 768 | passes | rejects |
| swap_in_a_row | A swap that would give somebody two turns in a row is void. | 316 | passes | rejects |
| cover_priority | Where covers overlap, the one that comes first in `covers` holds. | 745 | passes | rejects |
| stretch_merge | A stretch ends at every change of turn or cover, even if the person stays the same. | 824 | passes | rejects |
| points_rounding | The points are rounded up once per person instead of for each stretch. | 190 | passes | rejects |

### grade_book

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| missing_work | Missing work counts as 0 already on the day it is due. | 402 | passes | rejects |
| late_base | The deduction for late work is a percentage of the points given instead of `max`. | 456 | rejects | rejects |
| category_average | A category result is the average of the shares of its marks, each counting equally. | 1,526 | rejects | rejects |
| bonus_use | The `max` of bonus assignments is added to the sum of `max` too. | 1,035 | rejects | rejects |
| result_limit | A category result above 100 percent stays as it is. | 623 | passes | rejects |
| half_tenth | An exact half of a tenth is rounded to the even tenth. | 144 | passes | rejects |
| minimum_steps | The grade falls by one step at most, however many categories are below their minimum. | 102 | passes | rejects |

## Thrown out

Nothing.

## Deviations

- File names leave out the characters a module name can't have: `zone_that_doesnt_fit.py`, `missing_to.py`.
- The bugs were made by rewriting passages of the tuning solutions, so most differ from one in a few lines. Per task, one
  tuning solution was used 4 times and the other 3 times.
- The page `docs/kinds/<task>.md` lists the kinds of both sets, so I have read the names and descriptions of set B's kinds. I
  opened no file of `wrong/b/`, `correct/kept/`, `edge_inputs.py`, `attempts`, or the pilot. While checking the form of
  earlier reports I saw the file names of the solutions in `correct/kept/`, in the first lines of `s3b-right-3-report.md`.

## Open questions

- Some bugs break a rule in both places where it holds, because leaving one right would have looked odd: `devices_apart`
  (sessions and repeated clicks), `first_day_uncounted` (loans and renewals), `skip_as_watering` (due day and rain). I count
  each as one rule.
- In `category_average`, a bonus mark adds its share of its own `max` to the sum of shares, but isn't counted in the number
  of marks. The spec's rule for bonus marks has no exact counterpart once shares are averaged, so another reading is possible.
