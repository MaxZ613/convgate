# Report s3c-a-2: made-up bugs, set A, group 2

> **For the user**
>
> - All 56 made-up bugs of set A for the eight tasks of group 2 are written, one per kind. None was thrown out.
> - Each is wrong on truth. I read one failing output of each and it comes from the intended rule.
> - The naive grader rejects 27 of 56, the random grader 48 of 56. No bug was chosen or changed because of that.
> - Nothing to decide.

| Task | Bugs | Naive rejects | Random rejects |
|---|---|---|---|
| season_table | 7 | 4 | 7 |
| bus_timetable | 7 | 4 | 6 |
| field_parser | 7 | 2 | 4 |
| rating_update | 7 | 5 | 7 |
| uptime_report | 7 | 4 | 6 |
| survey_scale | 7 | 4 | 6 |
| version_pick | 7 | 3 | 5 |
| stock_expiry | 7 | 1 | 7 |
| **all** | 56 | 27 | 48 |

"Random" is the column "more examples" of `python -m convgate`: the examples plus 200 random inputs. All counts below
come from `python -m convgate <task> wrong/a`.

## season_table

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `disqualification_dropped` | A disqualification is dropped like any other result with 0 points. | 1,076 | rejects | rejects |
| `disqualification_for_free` | Disqualifications don't use up any of the results that count. | 1,086 | rejects | rejects |
| `equal_results` | Of results with equal points, the earlier day counts first. | 1,100 | passes | rejects |
| `first_places` | First places in dropped results count in the ranking too. | 218 | passes | rejects |
| `players_not_ranked` | Players with too few starts are left out of the table. | 842 | rejects | rejects |
| `points_of_all_results` | Players with equal points and first places share a rank without a look at the points of all results. | 509 | passes | rejects |
| `starts` | A disqualification is not counted as a start. | 1,734 | rejects | rejects |

## bus_timetable

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `cancelled_counted` | Cancelled departures use up places of their line and can be cut off. | 301 | passes | rejects |
| `exception_too_weak` | An exception has no effect outside the period of its calendar. | 180 | passes | passes |
| `holiday_weekday` | No calendar runs on a holiday unless an exception says so. | 387 | rejects | rejects |
| `last_departure` | A departure exactly at `last` is missing. | 554 | rejects | rejects |
| `limit_scope` | The limit is applied to each trip and not to each line. | 519 | passes | rejects |
| `night_trips_lost` | Departures after midnight of yesterday's service day are missing. | 691 | rejects | rejects |
| `order_by_expected` | Departures are sorted, and cut per line, by expected time. | 461 | rejects | rejects |

## field_parser

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `comment_start` | Every `#` outside quotes starts a comment, also one inside a word. | 1,068 | passes | passes |
| `error_effect` | Fields after a header with an error are thrown away. | 497 | passes | passes |
| `error_missed` | An item that has a double quote further on is accepted as it stands. | 339 | passes | rejects |
| `join_spaces` | A joined line keeps the spaces at the start of the next line. | 136 | passes | passes |
| `line_number` | Lines are numbered after joining. | 322 | rejects | rejects |
| `section_list` | Sections are listed in the order in which they got their first key. | 102 | passes | rejects |
| `set_place` | A key that is set again keeps its place. | 353 | rejects | rejects |

## rating_update

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `break_count` | The decay starts one period early, in the last period of `grace`. | 528 | rejects | rejects |
| `difference_limit` | The limit on rating differences only holds for the higher rated player. | 569 | rejects | rejects |
| `factor_choice` | A top player is one whose present rating, not peak, is `top` or more. | 632 | rejects | rejects |
| `forfeit_part` | A forfeited game doesn't count as played for its winner either. | 138 | passes | rejects |
| `forfeit_rated` | A forfeited game is rated like any other win. | 1,470 | rejects | rejects |
| `rounding_when` | The change of every game is rounded before the changes are added up. | 856 | passes | rejects |
| `unrated_opponent` | Games against an unrated opponent are added to `games`. | 1,436 | rejects | rejects |

## uptime_report

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `join_before_discard` | Stretches shorter than `min_length` are discarded before joining. | 207 | passes | rejects |
| `join_limit` | Stretches with exactly `join_gap` minutes between them are not joined. | 285 | passes | rejects |
| `maintenance_shapes_incidents` | Excused minutes are taken out of the bad ones before incidents are formed. | 449 | rejects | rejects |
| `notice` | A window announced exactly `notice` hours before its start is refused. | 954 | passes | passes |
| `report_end` | The last minute of a report is not covered. | 2,103 | rejects | rejects |
| `size_of_the_quorum` | A minute is bad only if more than `quorum` probes cover it. | 2,259 | rejects | rejects |
| `window_end` | The minute `end` of a maintenance window is excused too. | 705 | rejects | rejects |

## survey_scale

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `basis_of_the_statistics` | Mean and variance are those of the rounded scores. | 898 | passes | rejects |
| `divisor` | The variance divides by `n`. | 1,840 | rejects | rejects |
| `flat_with_gaps` | A sheet with a missing answer is never flat. | 375 | passes | passes |
| `limit_on_missing` | Exactly `max_missing` missing answers already cost the score. | 1,189 | rejects | rejects |
| `replacing` | A missing answer is replaced by the person's mean over all scales. | 909 | rejects | rejects |
| `score_on_a_cut` | A score equal to a cut is put in the band above it. | 1,289 | rejects | rejects |
| `which_sheet` | The last sheet of a person is used, however few valid answers it has. | 580 | passes | rejects |

## version_pick

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `below_with_a_stage` | `below` a version with a stage shuts out all unfinished ones of its number. | 212 | passes | passes |
| `builds_of_equal_versions` | Equal versions are listed with the highest build first. | 991 | rejects | rejects |
| `length_of_the_wait` | A release that is exactly `wait` days old is offered. | 717 | passes | rejects |
| `parts_as_text` | The parts of a number are compared as text. | 517 | rejects | rejects |
| `parts_not_written` | A number with fewer parts is lower than the same one with zeros written out. | 855 | rejects | rejects |
| `unfinished_under_below` | `below` a version without a stage lets the unfinished versions of that number through. | 163 | passes | passes |
| `what_opens_unfinished_versions` | One unfinished `from` limit lets in the unfinished versions of all numbers. | 200 | passes | rejects |

## stock_expiry

| Kind | The way chosen | Truth failures of 3,000 | Naive | Random |
|---|---|---|---|---|
| `equal_last_days` | Batches with the same last day are used by their units on arrival. | 61 | passes | rejects |
| `handling_order` | Orders are handled as they are listed, whatever their dates. | 501 | passes | rejects |
| `held_stock` | Units on hold are left out of the stock on hand. | 484 | passes | rejects |
| `hold_ends` | A batch is still on hold on the day `held_until`. | 130 | passes | rejects |
| `month_end` | A printed month ends on its first day. | 634 | passes | rejects |
| `too_large` | An order that is too large takes the units there are. | 898 | rejects | rejects |
| `warning_period` | The warning period is a day too long. | 336 | passes | rejects |

## Thrown out

Nothing. The first way chosen was wrong on truth for every kind, so no second way was tried.

## How it was checked

- For each bug, the smallest failing truth input was read next to the right answer and the bug's own answer, and explained
  by the rule of its kind. The other failures were not read one by one, so "breaks no second rule" rests on the code.
- No bug crashed, timed out or left inputs unrun on the 3,000 truth inputs.
- The bugs were made from the tuning solutions, each used 3 or 4 times per task.

## Deviations

- The names in `tasks/window_top/wrong/` were listed once, although that task isn't in this group. It showed one folder
  name, `smoke`. Nothing in it was opened.
- The files are edited copies of the tuning solutions, with the changed part rewritten to fit. Much of their code is
  therefore the same as in a tuning solution.

## Open questions

- Some bugs have knock-on effects of the same rule. `forfeit_rated` lets forfeits use up `pair_limit`, and `limit_on_missing`
  gives nobody a score if `max_missing` is 0. I kept both as part of the kind.
