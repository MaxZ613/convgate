# Labels for the mistakes in set C, folder 6

> **For the user**
>
> - All 38 wrong attempts now pass every truth input once their mistakes are repaired (the other 2 of the 40 were right already).
> - I found 114 mistakes, which are 49 different bugs. Each one is shown by a repair.
> - Most are conventions handled wrongly: 80 of the 114. 24 are slips in the logic and 10 are crashes.
> - 22 of the 49 bugs have a label one could argue with. The main ones are under "Clearest questions for a person".
> - One more real mistake (version_pick 03, build number 999) can't be shown, as no truth input has that number. It isn't labelled.
> - I found nothing wrong in the specs or the reference answers.

## rota_handover

Wrong attempts: 10 of 10. Brought to "right": 10 of 10. Mistakes labelled: 53.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `float_hours_rounded_up` | logic | 10: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 | The kind: the rule is understood and only the arithmetic is inexact, so logic. One could call it a mistake in how rounding is done (convention). |
| `seconds_in_times` | convention | 10: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 | The kind: it is a stated output format, but one could call it a wrong shape (crash) and not a convention. |
| `last_date_not_checked` | convention | 8: 01, 02, 04, 05, 07, 08, 09, 10 | - |
| `later_starting_cover_wins` | convention | 4: 02, 08, 09, 10 | - |
| `passed_over_moved_back` | convention | 3: 01, 03, 04 | - |
| `weekend_by_start_of_block` | convention | 3: 01, 02, 05 | Whether it is one bug: attempts 01 and 05 use blocks of one hour and attempt 02 blocks of 24 hours. The mistake is the same, the size of the error is not. |
| `cover_takes_whole_turn` | convention | 2: 06, 07 | - |
| `minute_by_minute_too_slow` | crash | 2: 01, 05 | - |
| `stretches_not_joined` | convention | 2: 03, 08 | - |
| `cover_end_drops_all` | logic | 1: 02 | - |
| `empty_stretch_at_start` | logic | 1: 10 | - |
| `end_minute_counted` | convention | 1: 01 | The kind: it treats the end of the report as part of it (convention), but one could call it a loop that goes one step too far (logic). |
| `free_never_true` | logic | 1: 09 | - |
| `joined_end_not_text` | crash | 1: 09 | Whether this and points_from_text are one bug: both come from mixing times and text in the same list. They need separate repairs. |
| `null_compared_with_name` | crash | 1: 09 | - |
| `points_from_text` | crash | 1: 09 | Whether this and joined_end_not_text are one bug: both come from mixing times and text in the same list. They need separate repairs. |
| `same_minute_changes_split` | logic | 1: 02 | The kind: it does join stretches elsewhere, so this looks like a slip (logic), but it breaks the stated rule on stretches (convention). |
| `vacant_start_left_out` | logic | 1: 07 | - |

Not shown: none - repairs that break inputs: [('01', 'seconds_in_times', 14), ('01', 'passed_over_moved_back', 218), ('01', 'minute_by_minute_too_slow', 2753), ('05', 'seconds_in_times', 9), ('05', 'minute_by_minute_too_slow', 2753)] - evidence missing: none

## survey_scale

Wrong attempts: 9 of 10. Brought to "right": 9 of 9. Mistakes labelled: 26.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `inexact_mean_of_answers` | convention | 9: 01, 02, 04, 05, 06, 07, 08, 09, 10 | The kind: the spec asks for exact scores and the code uses approximate ones (convention), but what one sees is mostly an exception (crash), and one could also call it a slip in arithmetic (logic). |
| `people_by_first_sheet` | convention | 4: 01, 02, 05, 06 | - |
| `half_to_even` | convention | 2: 08, 09 | - |
| `numerator_cut_to_whole` | convention | 2: 09, 10 | Whether it is the same bug as statistics_to_nine_decimals: both make a fraction from an inexact number, in another way. The kind could also be logic. |
| `tie_keeps_first_sheet` | convention | 2: 06, 10 | - |
| `variance_n_times_too_big` | logic | 2: 01, 05 | - |
| `exact_score_shown` | logic | 1: 04 | The kind: the rounded score is worked out and then not used, so logic. One could call it a rounding rule not followed (convention). |
| `null_in_flat_check` | crash | 1: 04 | The kind: elsewhere it treats empty answers rightly, so this is a slip that ends in an error, not another reading of what a missing answer means. |
| `place_among_all_sheets` | crash | 1: 10 | - |
| `scales_missing_without_sheets` | logic | 1: 04 | - |
| `statistics_to_nine_decimals` | convention | 1: 04 | Whether it is the same bug as numerator_cut_to_whole: both make a fraction from an inexact number, but this one rounds to nine decimals and the other one drops everything after the point. The kind could also be logic. |

Not shown: none - repairs that break inputs: none - evidence missing: none

## uptime_report

Wrong attempts: 9 of 10. Brought to "right": 9 of 9. Mistakes labelled: 15.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `gap_one_short` | convention | 9: 01, 02, 03, 04, 06, 07, 08, 09, 10 | The kind: it counts the minutes between two stretches wrongly (convention), but one could call it a slip by one (logic). With a `join_gap` of 0 it also breaks the rule that bad minutes that follow each other directly form a stretch. |
| `down_only_in_first_month` | convention | 1: 03 | - |
| `incident_in_every_month` | convention | 1: 04 | - |
| `leftover_lines_fail` | crash | 1: 07 | Whether the two leftover lines are one bug or two: they are taken as one, as both are abandoned tries at the same sum. |
| `module_not_available` | crash | 1: 06 | The kind: the spec does say "standard library only", but that is a condition for running and not a convention of the report. |
| `next_month_first_minute` | convention | 1: 01 | The kind: which minute ends a month (convention), but one could call it a loop that goes one step too far (logic). |
| `quorum_after_joining` | convention | 1: 04 | - |

Not shown: none - repairs that break inputs: [('04', 'gap_one_short', 1)] - evidence missing: none

## version_pick

Wrong attempts: 10 of 10. Brought to "right": 10 of 10. Mistakes labelled: 20.

| Bug | Kind | Attempts | Unclear |
|---|---|---|---|
| `offered_highest_build_first` | convention | 4: 04, 07, 09, 10 | - |
| `below_finished_not_stageless` | convention | 3: 02, 05, 06 | Whether it is the same bug as below_any_stage: both use the rule for a `V` that has a stage, here only for the stage `fix` and there for every stage. |
| `picks_lowest_build` | logic | 2: 01, 03 | The kind: the pick uses the order that is right for the list of offers, which looks like a slip (logic), but it could be called a convention handled the wrong way round. |
| `unwritten_parts_not_zero` | convention | 2: 02, 03 | - |
| `below_any_stage` | convention | 1: 03 | Whether it is the same bug as below_finished_not_stageless: both use the rule for a `V` that has a stage, there only for the stage `fix` and here for every stage. |
| `below_check_never_reached` | logic | 1: 01 | - |
| `fix_with_counter_waits` | convention | 1: 06 | - |
| `minus_before_a_version` | crash | 1: 06 | - |
| `same_number_by_first_part` | convention | 1: 06 | - |
| `stages_sorted_by_name` | logic | 1: 07 | The kind: the right order is in the code and used elsewhere, so logic. Many of the failures are exceptions (crash), and the effect is a stated order not followed (convention). |
| `upto_counts_unwritten_parts` | convention | 1: 01 | Whether it is the same bug as upto_drops_written_zeros: both guess the number of written parts from the values, but in another way and mostly with the opposite effect. |
| `upto_drops_written_zeros` | convention | 1: 10 | Whether it is the same bug as upto_counts_unwritten_parts: both guess the number of written parts from the values, but in another way and mostly with the opposite effect. |
| `version_order_undone` | logic | 1: 08 | - |

Not shown: none - repairs that break inputs: [('03', 'unwritten_parts_not_zero', 2)] - evidence missing: none

Total wrong, right, labels: [38, 38, 114]

## Clearest questions for a person

1. **Seconds in the times** (rota, all ten attempts): called a convention, as the format is stated. If it counts as a wrong shape (crash), it changes a label in every rota attempt, and it hides all other rota mistakes unless it is repaired.
2. **Inexact numbers.** In the survey the spec asks for *exact* scores, so using decimals is called a convention there, although it mostly ends in an exception. In the rota the spec doesn't mention exactness, so the same habit is called logic.
3. **`gap_one_short`** (uptime, nine attempts): called a convention (what counts as "minutes between"), but it could be an ordinary slip by one.
4. **Pairs that could be one bug:** `below_any_stage` and `below_finished_not_stageless`; `upto_counts_unwritten_parts` and `upto_drops_written_zeros`; `numerator_cut_to_whole` and `statistics_to_nine_decimals`; `points_from_text` and `joined_end_not_text`.
5. **One bug that could be two:** `weekend_by_start_of_block` (blocks of one hour in 01 and 05, of 24 hours in 02).

## Deviations and odd things

- **A mistake that the truth inputs can't show:** version_pick 03 lets a release with build number 999 skip the waiting time. No truth input has a build 999 (0 of 3000), so it had neither `alone` nor `only`, and I removed its label as the brief says. It is a real mistake by the spec.
- **A possible slowness that isn't shown:** uptime_report 01 walks minute by minute from the first report to the last. The spec allows reports many years apart, but the truth inputs spread them over at most 115 days, so it never ran out of time. It has no label. I didn't test it.
- **Repairs that break inputs:** version_pick 03 `unwritten_parts_not_zero` (2) and uptime_report 04 `gap_one_short` (1). Reading the code, both come from another mistake in the same attempt: the repaired rule then reaches inputs on which the other mistake shows. With all repairs both attempts are right.
- In rota 01 and 05 the evidence shows large `breaks` (up to 2753). Those are inputs that the first run never tried, because the attempts were too slow: it stopped after 247, all of them failures. They aren't new failures.
- Some repairs are longer than the mistake, because the code had no place for a small one: the covers in rota 02 and 07, the steps in rota 01 and 05, and the stand-in for dateutil in uptime 06.
- Many rota mistakes have `alone` 0, because the seconds in the times make every input fail until that is repaired. Their proof is `only`.
- I found no text in the attempts that speaks to the reader, and nothing on how a grader did.
- `scratch/` holds the scripts that write the labels, and `report.py`, which counts the tables above.
