# Report s3c, set B, group 3

> **For the user**
>
> - All 56 made-up bugs of set B for these 8 tasks are written, 7 per task, one for every kind on the list. None was
>   thrown out.
> - Each one gives wrong answers on the truth inputs (at least 67 of 3,000), and none ever crashes on them.
> - The naive grader already rejects 27 of the 56, the random grader 51. These numbers played no part in the choices.
> - Nothing for you to decide. Nothing is committed.

| Task | Bugs | Naive rejects | Random rejects |
|---|---|---|---|
| port_rules | 7 | 3 | 7 |
| click_sessions | 7 | 3 | 6 |
| trailing_stats | 7 | 5 | 7 |
| room_bookings | 7 | 2 | 3 |
| irrigation_plan | 7 | 5 | 7 |
| library_loans | 7 | 4 | 7 |
| rota_handover | 7 | 2 | 7 |
| grade_book | 7 | 3 | 7 |
| All | 56 | 27 | 51 |

The random verdict is the one `python -m convgate <task> wrong/b` prints under "more examples".

## port_rules

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| which rule decides | the first open or close rule read for a port decides, and later ones don't replace it | 920 | rejects | rejects |
| reset and limits | a reset cancels the decision for a port but leaves the limits of earlier rules in place | 249 | passes | rejects |
| lowest limit | the limit of an open port is the one of the rule that decides, not the lowest of all open rules read | 436 | passes | rejects |
| limits past a close | a close rule wipes the limits of the rules before it, so they are gone when a later rule opens the port | 89 | passes | rejects |
| forming ranges | neighbouring open ports with the same limit are split into two ranges where the deciding rule changes | 1,083 | rejects | rejects |
| gaps closed by a rule | a short gap between two ranges is left out even if a rule closes ports in it | 246 | rejects | rejects |
| rule of a range | of the rules that decide equally many ports of a range, the one met first is given, not the highest number | 257 | passes | rejects |

## click_sessions

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| missing user | an event without a user goes to the user of the event before it on the same device, not after it | 900 | rejects | rejects |
| repeat limit | a click exactly `repeat` seconds after the last kept one on the same page is kept | 483 | passes | rejects |
| idle limit | an event exactly `idle` seconds after the latest one still belongs to the session | 744 | passes | passes |
| pings and the ends | a session ends at its last ping if that comes after its last click | 726 | rejects | rejects |
| new source | a click without a source also begins a new session if the open one has a source | 730 | rejects | rejects |
| source of a session | the source of a session is that of its first click, even if that click has none and a later one does | 708 | passes | rejects |
| average | an average that lies exactly on a half is rounded to the even second, not up | 114 | passes | rejects |

## trailing_stats

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| window start | samples taken exactly `span` seconds earlier are not in the window | 1,411 | rejects | rejects |
| missing limit | a window with exactly `max_missing` missing samples is taken as not usable | 1,371 | rejects | rejects |
| trim threshold | the mean is already trimmed when the window has exactly `trim_over` values | 391 | passes | rejects |
| trim amount | trimming leaves out every copy of the highest and of the lowest value, not one of each | 464 | passes | rejects |
| half rounding | a mean exactly halfway between two whole numbers is rounded to the even one, not towards zero | 531 | rejects | rejects |
| trimmed rank | a sample is ranked only among the values that are left after trimming | 927 | rejects | rejects |
| flagged later on | a flagged sample keeps its value in the windows of later samples | 1,197 | rejects | rejects |

## room_bookings

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| short month | in a month without the day of `first`, a monthly series has a date on the last day of the month | 89 | passes | passes |
| skipped in times | skipped dates are not counted in `times`, so the series gets a later date for each of them | 100 | rejects | rejects |
| times start | `times` is counted from the first date in the period instead of the earliest date of the series | 569 | rejects | rejects |
| day before move | closed days and the period are checked against the date a booking was moved from, not the new day | 657 | passes | rejects |
| gap limit | two bookings with exactly `gap` minutes between them are taken to clash | 419 | passes | passes |
| refused blockers | bookings that were refused also keep later ones out of the room | 330 | passes | passes |
| named blocker | of several clashing bookings, the one that was granted first is named, not the one that starts earliest | 67 | passes | passes |

## irrigation_plan

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| rain limit | a day with exactly `rain_limit` millimetres of rain is not a rain day | 792 | passes | rejects |
| off days in delay | off days use up days of the rain delay | 205 | passes | rejects |
| next due day | a zone is next due `interval` days after the day it was due, not after the day it was watered | 1,123 | rejects | rejects |
| late zone | a zone that isn't watered on the day it is due waits for its next turn, `interval` days later | 1,478 | rejects | rejects |
| rain counted | the rain of the day of the last watering is counted too when a run is shortened | 750 | rejects | rejects |
| queue order | of zones due since the same day, the one with the shorter run is placed first | 1,847 | rejects | rejects |
| start before others | a zone may start before a zone that was placed earlier on the same day, if there is room | 266 | rejects | rejects |

## library_loans

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| `due_on_closed_day` | a due date that falls on a closed day stays there instead of moving to the next open day | 1,769 | rejects | rejects |
| `request_deadline` | a renewal request made on the due date itself is refused as too late | 481 | passes | rejects |
| `reservation_day` | a reservation made on the day of a renewal request already blocks it | 606 | passes | rejects |
| `closed_day_return` | an item returned on a closed day is checked in on that day, not on the next open one | 853 | passes | rejects |
| `grace_use` | `grace` days are taken off every number of overdue days, also when there are more than `grace` | 1,083 | rejects | rejects |
| `suspension_length` | a suspension begins on the day of check-in, not on the day after it | 1,732 | rejects | rejects |
| `suspended_list` | members whose last suspension is over before `today` are left out of the list | 680 | rejects | rejects |

## rota_handover

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| `day_off_overlap` | a day off on the date on which a turn ends is not looked at, though the turn runs into that date | 745 | passes | rejects |
| `row_of_turns` | somebody can be planned for two turns in a row when nobody else is free | 405 | passes | rejects |
| `swap_sequence` | every swap exchanges the people who were planned for the two turns, whatever earlier swaps did | 433 | passes | rejects |
| `swap_with_vacant` | a swap with a vacant turn is ignored | 92 | passes | rejects |
| `cover_reach` | a cover has no effect while the turn is vacant | 363 | passes | rejects |
| `report_cut` | the points of a stretch that reaches outside the reported time are worked out from the whole stretch | 724 | rejects | rejects |
| `weekend_time` | a stretch counts twice as a whole if it starts on a Saturday or Sunday, and once as a whole if not | 2,008 | rejects | rejects |

## grade_book

| Kind | The way chosen | Truth inputs failed of 3,000 | Naive | Random |
|---|---|---|---|---|
| `excused_mark` | excused work is treated as missing work, so it counts as 0 points once its due date has passed | 941 | rejects | rejects |
| `late_limit` | the deduction for late work can take all of its points, not only half of them | 429 | passes | rejects |
| `drop_measure` | the lowest marks are found by their plain points, not by their share of `max` | 562 | rejects | rejects |
| `drop_tie` | of marks with equal shares, the first in `assignments` is dropped, whatever their `max` | 322 | passes | rejects |
| `drop_limit` | all regular marks of a category are dropped if there are no more than `drop`, which leaves it without a result | 1,235 | passes | rejects |
| `empty_category` | a category without a result keeps its weight in the total, where it counts as 0 percent | 730 | rejects | rejects |
| `early_rounding` | category results are rounded to tenths before they go into the total and are compared with `minimum` | 474 | passes | rejects |

## Thrown out

None. Every first try was wrong on truth, so no second way was needed.

## How it was checked

- `python -m convgate <task> wrong/b` for all 8 tasks. The tables above were filled in from its output by a script.
- For every bug, one failing truth input was cut down (list entries removed while it stayed valid and still failed). The
  cut-down input, the right output and the bug's output were read, and the difference came from the broken rule each time.
- Every bug was also called on all 3,000 truth inputs of its task to look for crashes. There were none.
- The two tuning solutions of each task were used 4 and 3 times.
- The repo's test suite was not run: these files only add solutions, and nothing else was changed.

## Deviations

- The outputs were read on cut-down copies of truth inputs, not on the full inputs, which are too long to follow by hand.
- Some bugs need a choice where the broken rule leaves a case open: `trim threshold` leaves a mean of two values
  untrimmed, `trim amount` uses all values if none would be left, and `drop_limit` gives a category no result once all
  its regular marks are dropped.
- `times start` still lets dates before the period be moved into it, so that only the counting is wrong.
- A command to reread my own long output was refused by the privacy hook, because the output had been saved in Claude's
  own folder. I ran the check again with less output and did not open that file.

## Open questions

None.
