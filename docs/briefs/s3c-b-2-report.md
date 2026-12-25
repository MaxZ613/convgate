# Report s3c-b-2: set B for eight tasks

## For the user

- All 56 made-up bugs of this group are written: 7 for each of the 8 tasks, one per kind on the list. None was thrown out.
- Each one is wrong on truth, on between 30 and 2,018 of the 3,000 truth inputs.
- The naive grader rejects 25 of the 56, the random grader 47. These verdicts were not used to choose or change a bug.
- No bug crashes or returns something of the wrong shape on any truth input.
- I opened no pilot file, attempt, edge generator or set A file. What I saw beyond my task is under "Deviations".
- Nothing was downloaded, no paid call was made, nothing is committed.

## Files

`tasks/<task>/wrong/b/<kind>.py`, 56 files, and this report. Nothing else was changed.

## How it was checked

- `python -m convgate <task> wrong/b` for each task; the tables below come from its output. "Random" is the column it calls
  `more examples`: the naive examples plus 200 random inputs.
- For every bug I read one failing input with the bug's output and the reason truth gave, and found the failure to be caused
  by the rule of its kind.
- A throwaway script ran all bugs on all truth inputs: no errors, and no keys or value types that the right solutions don't
  also return.
- Each bug starts from one of the two tuning solutions, 3 or 4 bugs per solution in every task.
- The test suite was not run.

## Results

### `season_table`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `end_of_the_list` | Places beyond the end of `points` earn the last points in the list instead of 0. | 620 | passes | rejects |
| `shared_points` | Tied players each get the full points of their place instead of sharing the points of the places they take up. | 1170 | rejects | rejects |
| `half_day` | Results of the day `half_until` itself get full points. | 1341 | passes | rejects |
| `half_points` | Halved points are rounded down instead of up. | 1374 | passes | rejects |
| `best_results` | The best results are chosen by their points before halving. | 560 | rejects | rejects |
| `shared_rank` | The ranks after a shared rank are not skipped: 1, 2, 2, 3. | 190 | rejects | rejects |
| `listing_order` | The dropped days are listed by points, highest first, instead of earliest first. | 1192 | passes | rejects |

Rejected of 7: naive 3, random 7.

### `bus_timetable`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `wrong_day_name` | `day` is the date on which the bus is planned to leave, not the service day. | 1019 | rejects | rejects |
| `update_by_clock_date` | An update is applied to the departures planned on its date by the clock, not to those of its service day. | 671 | rejects | rejects |
| `period_end_out` | A calendar doesn't run on the last day of its period. | 506 | passes | passes |
| `early_bus` | A departure that is early is expected before its planned time. | 253 | passes | rejects |
| `board_ends` | A departure expected exactly at `now` is still on the board. | 996 | passes | rejects |
| `window_by_plan` | The planned time decides whether a departure is on the board, not the expected time. | 685 | rejects | rejects |
| `tie_order` | Departures of a line planned for the same moment are not put in order by trip id. | 300 | passes | passes |

Rejected of 7: naive 3, random 5.

### `field_parser`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `join_after_comments` | Comments are removed before lines are joined, so a comment that ends in a backslash doesn't take in the next line. | 368 | passes | rejects |
| `quoted_marks` | A `#` after a space starts a comment inside quoted text too. | 553 | passes | passes |
| `quoted_text` | Spaces at the start and end of quoted text are removed. | 902 | passes | passes |
| `empty_items` | The quoted empty item `""` is left out like an empty one. | 419 | passes | passes |
| `letter_case` | Keys that differ only in case are kept apart, each as it was written. | 1363 | rejects | rejects |
| `section_again` | A header whose name was used before starts the section afresh. | 441 | rejects | rejects |
| `set_nothing` | `=` without items leaves the key as it was instead of removing it. | 631 | passes | rejects |

Rejected of 7: naive 2, random 4.

### `rating_update`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `running_ratings` | Each game is calculated with the ratings as changed by the earlier games of the period. | 1142 | rejects | rejects |
| `rounding_half` | A change of exactly a half is rounded to the even number. | 257 | passes | rejects |
| `factor_moment` | The games of the period itself are counted when it is decided whether a player is new. | 720 | rejects | rejects |
| `pair_count` | The games of a pair are counted apart for each order of the two names. | 813 | rejects | rejects |
| `first_rating_games` | A player gets a first rating only when a single period has `min_games` games. | 339 | rejects | rejects |
| `first_rating_value` | The average worth is rounded to the nearest whole number instead of down. | 205 | passes | rejects |
| `decay_floor` | A rating below `floor` is lifted up to it when the player decays. | 310 | passes | rejects |

Rejected of 7: naive 4, random 7.

### `uptime_report`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `who_counts_for_the_quorum` | Overlapping reports of one probe count as several probes. | 303 | passes | rejects |
| `time_between_stretches` | The good minutes between the joined stretches of an incident are not counted as down time. | 400 | rejects | rejects |
| `length_limit` | An incident of exactly `min_length` minutes is discarded. | 257 | passes | passes |
| `allowance_period` | The allowance is one amount for the whole report instead of one for each month. | 124 | passes | rejects |
| `allowance_overrun` | A month with more than `allowance` minutes of maintenance has none of them excused. | 998 | rejects | rejects |
| `service_time` | Excused minutes are taken out of the down time but stay in the service time. | 232 | rejects | rejects |
| `month_of_an_incident` | An incident is counted in every month it touches, not only in that of its first minute. | 617 | rejects | rejects |

Rejected of 7: naive 4, random 6.

### `survey_scale`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `reversing_formula` | A reversed item scores `highest + 1 - answer`, whatever `lowest` is. | 1411 | rejects | rejects |
| `codes_as_answers` | Answers outside the range count as valid answers and are scored. | 2018 | rejects | rejects |
| `equally_full_sheets` | Of equally full sheets the first one is used instead of the last. | 919 | passes | rejects |
| `reach_of_the_limit` | The missing answers of the whole sheet are held against each scale. | 483 | rejects | rejects |
| `rounding` | An exact half is rounded to the even number instead of up. | 265 | passes | rejects |
| `flat_as_given` | A sheet is flat if its item scores after reversing are all the same, not its answers as given. | 667 | passes | passes |
| `flat_in_the_statistics` | People with a flat sheet are counted in the statistics. | 869 | rejects | rejects |

Rejected of 7: naive 4, random 6.

### `version_pick`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `place_of_fix` | A `fix` version is lower than the version without a stage. | 721 | rejects | rejects |
| `missing_counter` | A stage without a counter has the counter 0. | 140 | passes | passes |
| `reach_of_upto` | `upto` compares the whole version with the limit, not only the parts written in it. | 210 | rejects | rejects |
| `withdrawn_and_installed` | A withdrawn release stays on offer only if it is written exactly like `current`. | 30 | passes | passes |
| `who_has_to_wait` | `fix` releases have to wait like all others. | 204 | rejects | rejects |
| `choice_of_the_line` | The highest version of all lines is picked, even if something is installed. | 273 | rejects | rejects |
| `no_step_back` | Releases of the installed line take part even if they are lower than `current`. | 115 | passes | rejects |

Rejected of 7: naive 4, random 5.

### `stock_expiry`

| Kind | The way chosen | Truth, of 3,000 | Naive | Random |
|---|---|---|---|---|
| `arrival_day` | Orders on the day a batch arrives can use it. | 302 | passes | rejects |
| `days_to_keep` | The last day must be more than `min_days` days after the order, not at least that many. | 136 | passes | rejects |
| `open_hold` | A hold without `held_until` is treated as no hold. | 139 | passes | rejects |
| `no_expiry` | Batches that don't expire are put first in the sequence. | 749 | passes | rejects |
| `single_batch` | An order is always taken from the batches in sequence, even if one of them could cover it alone. | 523 | rejects | rejects |
| `moment_of_the_count` | The orders of the day `count_on` are handled before the count. | 806 | passes | rejects |
| `expired_at_the_count` | A batch whose last day is `count_on` is counted as expired. | 415 | passes | rejects |

Rejected of 7: naive 1, random 7.


## Thrown out

None. Every bug was wrong on truth at the first try, so no second way was needed.

## Choices worth knowing

Where the list gives several ways, the table says which one was taken. These have effects beyond the obvious one:

- `running_ratings`: the changed ratings are also used for the worth of games of players without a rating. The change is
  still rounded once, from the sum so far.
- `join_after_comments`: comments are cut on each line as it stands in the file, so a `#` in quoted text that is continued
  over two lines is also misread.
- `letter_case`: the keys come out as written, so any key with a capital letter fails, not only pairs that differ in case.
- `days_to_keep`: with `min_days` 0, a batch can't be used on its last day.
- `expired_at_the_count`: units counted as expired are no longer on hand, so they are not expiring either.
- `moment_of_the_count`: only orders of the day `count_on` are let in, not arrivals.
- `best_results`: only the choice of results uses the points before halving; all sums use the halved ones.

## Deviations

- I read all of `docs/rules.md`, not only sections 1, 2 and 4. Its list of changes gives how many pilot attempts were wrong,
  but describes no mistake.
- `split.json` and the kind lists also show the kinds of set A. The brief asks for these files, and I used only the B kinds.
- Listing `tasks/season_table/` showed that it has an `attempts` folder. I didn't open or list it.
- To see how a report looks, I read the first 40 lines of `docs/briefs/s3a-a-report.md`, about three tasks of group 3.
- The bugs were written by a throwaway script that rewrites parts of a tuning solution, so the rest of each file is the same
  as that solution. Side by side the change is easy to find; read alone, nothing but the first line points to it.

## Open questions

- `withdrawn_and_installed` fails only 30 of 3,000 truth inputs. It is a real bug, but a copy of it in set C could be missed
  more easily by truth than others. Is that enough, or should the truth generator write `current` in another spelling more
  often?
- The way chosen for each "or" is my judgement of what a hurried programmer would write. Nobody else has checked it.
