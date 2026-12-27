# Labels of the mistakes: shift_pay, survey_scale, trailing_stats, grade_book

## For the user

- All 30 wrong solutions now have labels: 51 mistakes, 23 different bugs (counted per task).
- Each solution gives the right answer on every truth input the tool ran once its labelled mistakes are repaired.
- In shift_pay and survey_scale nearly all solutions share one bug each, so 22 of the 51 labels are only two bugs.
- shift_pay: 11 of 12 add up slightly rounded amounts per minute, so exact half cents are sometimes rounded down.
- survey_scale: 11 of 11 list people by their first sheet, not by the sheet that is used.
- Most debatable: whether that shift_pay rounding is a misread rule or a slip in the code. A person should decide.
- Two grade_book solutions (01, 03) also cut results to 28 digits. That is wrong by the spec, but no truth input shows it, so it is not labelled.
- I found nothing wrong in the four specs or their reference answers.

## shift_pay: 12 wrong, 12 brought to right, 17 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `pay_not_added_up_exactly` | convention | 11: all but 05 |
| `pay_cut_to_whole_cents` | convention | 2: 03, 09 |
| `employees_ordered_by_length_first` | convention | 2: 04, 09 |
| `night_ignored_on_holidays` | convention | 1: 05 |
| `break_per_week_part` | convention | 1: 09 |

Unclear:
- `pay_not_added_up_exactly`: the code means to round once at the end; the early rounding is a side effect of `Decimal(rate) / 60`. Could be logic.
- `pay_cut_to_whole_cents`: rounds half up, but at the wrong digit, then cuts. Could be logic.

## survey_scale: 11 wrong, 11 brought to right, 14 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `people_in_order_of_first_sheet` | convention | 11: all |
| `exact_score_as_float` | convention | 2: 05, 07 |
| `variance_n_times_too_big` | logic | 1: 07 |

Unclear:
- `exact_score_as_float`: what shows is an exception, so it could be called a crash. Keeping the score exact is what repairs it, so it is
  labelled convention. In 07 the repair also lets the helper that reduces fractions take a fraction.

## trailing_stats: 4 wrong, 4 brought to right, 12 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `samples_at_restart_left_out` | convention | 3: 01, 02, 03 |
| `window_cut_by_restart_at_own_time` | convention | 2: 02, 03 |
| `window_start_left_out` | convention | 1: 02 |
| `half_away_from_zero` | convention | 1: 02 |
| `flags_decided_with_flagged_samples_in_window` | convention | 1: 02 |
| `rank_without_trimmed_values` | convention | 1: 03 |
| `same_time_in_reverse_order` | convention | 1: 03 |
| `negative_mean_always_rounded_down` | logic | 1: 03 |
| `ties_get_the_first_place` | convention | 1: 04 |

Unclear, all convention or logic:
- `flags_decided_with_flagged_samples_in_window`: the rule is known, but applied in two rounds instead of sample by sample.
- `rank_without_trimmed_values`: a list is overwritten by the trimmed one and used again, perhaps an oversight.
- `same_time_in_reverse_order` and `ties_get_the_first_place`: a comment in the code states the right rule, the code does another.

## grade_book: 3 wrong, 3 brought to right, 8 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `missing_work_due_today_counts` | convention | 2: 01, 03 |
| `dropped_in_order_of_dropping` | convention | 2: 01, 03 |
| `points_cut_to_whole` | convention | 1: 01 |
| `deduction_limit_is_half_of_max` | convention | 1: 03 |
| `lowered_by_one_step_at_most` | convention | 1: 02 |
| `category_used_as_its_name` | crash | 1: 03 |

Unclear:
- `category_used_as_its_name`: a mix-up of variables, so it could be called logic.

Left out: 01 and 03 work out results with `Decimal`, cut to 28 digits, though the spec says "All results are worked out exactly". I wrote a
repair, but it had `alone` 0 and `only` 0 in both, so by the brief it is no label. My own arithmetic (`scratch/digits.py`, no attempt
code) shows that it can matter: of 300,000 random totals, 2 were rounded differently and 4 whole-number totals came out just too
low, which would miss a grade limit. Example: results 3/36 (weight 77) and 3/45 (weight 23) give exactly 7.95 percent, but 7.94999... in `Decimal`.

## Deviations and oddities

- `points_cut_to_whole` in 01, repaired alone, `breaks` 1 input. I did not look into that input. With all repairs, 01 is right on every input, so it is
  probably another of its mistakes that shows once the points are right.
- In shift_pay 03 and 09, `pay_not_added_up_exactly` has `alone` 0 because `pay_cut_to_whole_cents` hides it; `only` is 18 in both.
- In grade_book 03 every input raises the exception, so its other three mistakes have `alone` 0 and rest on `only`.
- No solution holds text that speaks to the reader. I saw nothing about how a grader did.
- The labels are made by `scratch/build.py`; `scratch/log.txt` is the first full run (before the 28-digit label was removed).

## Which solutions seem to come from the same model

I think two groups can be told apart by style; this is an impression, not a test.
- shift_pay 03, 09; survey_scale 05, 07; trailing_stats 02, 03; grade_book 01, 03: often an unused `import json`, blank lines with
  spaces in them, short comments such as "Build ..." or "Process each ...". All solutions with three or more mistakes are in this group.
- Most of the rest of shift_pay and survey_scale: near copies of each other in structure and names (`person_order`, `band_of`,
  `paid_count`, `rounded_pay`), and in shift_pay long comments that think aloud. Whether they are one model or several I can't tell.
- shift_pay 05 stands apart (helpers with a leading underscore, whole-number arithmetic). trailing_stats 01, 04 and grade_book 02 I can't place.
