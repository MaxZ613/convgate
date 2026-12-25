# Labels of the mistakes

> **For the user**
> - 28 of the 40 solutions are wrong. All 28 give right answers on every truth input once their labelled mistakes are repaired.
> - They hold 81 mistakes, 33 different bugs. Each mistake is shown by a repair that makes failing inputs pass.
> - 25 of the 33 bugs are a misread convention, 4 are slips in the logic, 4 are crashes or a wrong shape.
> - Two bugs are in all ten solutions of their task: late pings and leaves (click sessions) and work due today (grade book).
> - Please look at the unclear cases. The main ones: are two bugs with the same effect one bug (library 02 and 07), and is
>   rounding too early one bug or two (grade book)?
> - I found nothing wrong in the specs or the reference answers.

The numbers in the tables count attempts. `labels/<task>.evidence.json` holds the tool's results.

## daily_z: 1 wrong, 1 brought to "right"

| Bug | Kind | Attempts | Which |
|---|---|---|---|
| `baseline_reaches_past_lookback` | convention | 1 | 02 |

Unclear: most of its failures look like a crash (date out of range), but that comes from searching back for days without a limit.

## library_loans: 7 wrong, 7 brought to "right"

| Bug | Kind | Attempts | Which |
|---|---|---|---|
| `overlapping_suspensions_merged` | convention | 2 | 01, 04 |
| `suspension_from_first_open_day_after_return` | convention | 2 | 08, 10 |
| `still_out_counted_past_today` | convention | 1 | 01 |
| `still_out_never_overdue` | convention | 1 | 02 |
| `suspension_always_after_earlier_one` | convention | 1 | 02 |
| `suspensions_in_input_order` | convention | 1 | 08 |
| `running_check_uses_old_start` | logic | 1 | 07 |
| `due_not_turned_into_text` | crash | 1 | 02 |
| `minus_sign_on_a_date` | crash | 1 | 05 |

Unclear:
- `suspension_always_after_earlier_one` (02) and `running_check_uses_old_start` (07) have the same effect. 02 has no check at all;
  07 plainly means to check but compares the wrong date. Called two bugs of different kinds.
- `suspension_from_first_open_day_after_return` could be split in two (day of return for day of check-in; start moved to an open day).
- `still_out_never_overdue` could be a forgotten case (logic).

## click_sessions: 10 wrong, 10 brought to "right"

| Bug | Kind | Attempts | Which |
|---|---|---|---|
| `ping_or_leave_counts_after_session_ended` | convention | 10 | all |
| `repeat_checked_per_page` | convention | 4 | 02, 03, 04, 08 |
| `user_from_event_before` | convention | 3 | 01, 06, 08 |
| `half_rounded_to_even` | convention | 3 | 02, 04, 09 |
| `average_cut_off` | logic | 2 | 03, 05 |
| `user_from_last_event_on_device` | convention | 1 | 03 |
| `same_time_not_next_event` | convention | 1 | 07 |
| `source_only_from_first_click` | convention | 1 | 10 |
| `pings_and_leaves_dropped` | logic | 1 | 06 |

Unclear:
- In 07 and 09 a second leave also moves the end of a session that already has one. Counted under
  `ping_or_leave_counts_after_session_ended`, as the same sentence of the spec covers it.
- `average_cut_off` is a rounding error in effect, but comes from a misplaced bracket, so it is called logic.
- `user_from_last_event_on_device` and `source_only_from_first_click` could be called logic.

## grade_book: 10 wrong, 10 brought to "right"

| Bug | Kind | Attempts | Which |
|---|---|---|---|
| `missing_due_today_counts_as_0` | convention | 10 | all |
| `dropped_in_order_of_dropping` | convention | 9 | all but 02 |
| `half_rounded_to_even` | convention | 4 | 02, 05, 09, 10 |
| `total_and_minimum_from_rounded_results` | convention | 3 | 02, 04, 09 |
| `points_cut_to_whole` | convention | 3 | 03, 04, 07 |
| `inexact_arithmetic` | convention | 3 | 05, 09, 10 |
| `grade_from_rounded_total` | convention | 2 | 02, 04 |
| `deduction_cut_to_whole` | convention | 1 | 02 |
| `result_cut_off` | convention | 1 | 02 |
| `tie_drops_last_assignment_first` | convention | 1 | 05 |
| `deduction_limit_half_of_max` | convention | 1 | 08 |
| `result_capped_at_10_percent` | logic | 1 | 02 |
| `returned_as_json_text` | crash | 3 | 05, 09, 10 |
| `category_record_used_as_name` | crash | 1 | 08 |

Unclear:
- `total_and_minimum_from_rounded_results` and `grade_from_rounded_total` could be one bug, "rounds too early". Kept apart because
  09 does only the first.
- `points_cut_to_whole` and `deduction_cut_to_whole` both drop fractions, but the errors go in opposite directions.
- `inexact_arithmetic` could be called logic. It rests on little in 09 and 10: one input each.
- `tie_drops_last_assignment_first`: the code's own comment says the opposite of what it does, so it could be logic.
- `returned_as_json_text` could be a misread convention about what `solve` returns.
- `result_capped_at_10_percent` could be called a convention (units).

## Deviations and odd things

- Two flaws I saw in the code but took out, as no truth input shows them: 28-digit decimals in place of exact fractions
  (grade_book 01, 03, 04, 06, 07, 08), and a wrong starting place for identical events (click_sessions 09). So the truth inputs
  don't test either of them in these solutions.
- Some repairs break inputs when made alone: 38 in click_sessions 06, where the pings and leaves that come back meet the next bug,
  and 1 each in click_sessions 01, 03, 08 and grade_book 03, 04, 07. With all repairs made, none is left.
- `half_rounded_to_even` is used in two tasks for the same misreading of the same kind of sentence. 33 counts it once per task.
- No attempt holds text that speaks to a reader. I saw nothing about how a grader did.
- Attempts were run only through the tool. `scratch/` holds the scripts that wrote the labels and one check that runs the
  project's generator only.
