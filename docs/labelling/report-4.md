# Report: mistakes in the solutions a model wrote

> **For the user**
>
> - 29 of the 30 solutions are wrong. With my repairs, all 29 give the right answer on every truth input the tool ran.
> - I found 103 mistakes: 42 in the rating task, 12 in the sensor task, 49 in the pay task. The tool confirmed each one.
> - The most common in each task: a low rating is lifted to the floor (9 of 10), filled intervals don't count towards the
>   fill limit (7 of 10), and pay isn't added up exactly (10 of 10).
> - Three solutions fail with an error on nearly every input (one doesn't even load), and two more on some inputs. All five have
>   other mistakes too.
> - Please decide the unclear cases below. Most ask whether a mistake is a misread rule or a slip in the code.
> - I found nothing wrong in the task descriptions or reference answers.

## rating_update

Wrong: 10 of 10. Brought to "right": 10. Mistakes: 42.

| bug | kind | attempts | which |
|---|---|---|---|
| `low_rating_raised_to_floor` | convention | 9 | 02, 03, 04, 05, 06, 07, 08, 09, 10 |
| `decay_grows_with_absence` | convention | 8 | 02, 03, 04, 05, 07, 08, 09, 10 |
| `opponent_rating_already_updated` | convention | 2 | 01, 09 |
| `first_absence_counted_from_second_period` | logic | 2 | 02, 08 |
| `collected_games_not_reported` | convention | 2 | 03, 04 |
| `pair_limit_not_for_collected_games` | convention | 2 | 04, 09 |
| `forfeits_use_up_pair_limit` | convention | 2 | 04, 08 |
| `draw_worth_like_loss` | convention | 2 | 05, 07 |
| `win_and_loss_swapped_in_worth` | logic | 2 | 07, 10 |
| `worth_from_updated_rating` | convention | 1 | 01 |
| `current_period_away_not_counted` | convention | 1 | 02 |
| `only_rated_games_count_as_play` | logic | 1 | 03 |
| `equal_games_share_first_place` | logic | 1 | 04 |
| `absence_count_starts_below_zero` | logic | 1 | 04 |
| `games_of_two_unrated_players_used` | convention | 1 | 06 |
| `worth_from_own_missing_rating` | logic | 1 | 07 |
| `change_cut_not_rounded` | convention | 1 | 07 |
| `grace_used_up_before_first_period` | convention | 1 | 09 |
| `average_worth_cut_towards_zero` | convention | 1 | 09 |
| `equal_games_all_counted_at_once` | logic | 1 | 10 |

Unclear cases:

- **One bug or two?** `opponent_rating_already_updated` and `worth_from_updated_rating` (both in 01) use ratings that were changed
  too early. Split because the spec states them apart and each has its own repair. Attempt 09 has only the first.
- **One bug or two?** `equal_games_share_first_place` (04) and `equal_games_all_counted_at_once` (10) both mix up games that look
  the same. In 04 too many games are rated, in 10 too few.
- **One bug or two?** `worth_from_own_missing_rating` and `win_and_loss_swapped_in_worth` in 07 could be one mix-up of the two
  players. Attempt 10 has only the second.
- **One bug or three?** `current_period_away_not_counted` (02), `absence_count_starts_below_zero` (04) and
  `first_absence_counted_from_second_period` (02, 08) all start the loss too late, each in other situations.
- **Same bug?** `decay_grows_with_absence` in 08 costs nothing in the first period past `grace`; in the other attempts it costs `decay`
  at once. One repair cures 08, so it has one label.
- **Kind:** `games_of_two_unrated_players_used` (06) mostly shows as a crash, but comes from not leaving out those games.
- **Kind, convention or logic:** `opponent_rating_already_updated` (01, 09), `current_period_away_not_counted` (02),
  `only_rated_games_count_as_play` (03), `collected_games_not_reported` (03, 04), `win_and_loss_swapped_in_worth` (07, 10).

## sensor_rollup

Wrong: 9 of 10 (04 is right). Brought to "right": 9. Mistakes: 12.

| bug | kind | attempts | which |
|---|---|---|---|
| `filled_interval_restarts_the_count` | logic | 7 | 02, 03, 06, 07, 08, 09, 10 |
| `one_fill_too_many` | convention | 2 | 02, 08 |
| `last_gap_not_filled` | convention | 1 | 01 |
| `long_gap_not_filled_at_all` | convention | 1 | 05 |
| `does_not_load` | crash | 1 | 10 |

Unclear cases, all about the kind (convention or logic):

- `filled_interval_restarts_the_count` (7 attempts): called logic, because the code means to stop at the limit and never gets there. It
  is the main mistake of this task, so this choice weighs most.
- `one_fill_too_many` (02, 08): called convention, because it is about which interval counts. It could be a plain off-by-one.
- `last_gap_not_filled` (01): called convention, because a comment shows it was meant.

## shift_pay

Wrong: 10 of 10. Brought to "right": 10. Mistakes: 49.

| bug | kind | attempts | which |
|---|---|---|---|
| `pay_not_added_up_exactly` | convention | 10 | 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 |
| `ids_ordered_by_length_first` | convention | 9 | 01, 02, 04, 05, 06, 07, 08, 09, 10 |
| `pay_cut_to_whole_cents` | convention | 7 | 01, 03, 05, 06, 07, 09, 10 |
| `overtime_in_input_order` | convention | 4 | 02, 05, 06, 10 |
| `sunday_put_in_week_before` | convention | 3 | 05, 06, 08 |
| `holidays_use_up_limit` | convention | 2 | 05, 08 |
| `break_judged_after_split` | convention | 2 | 06, 07 |
| `night_ignored_on_holidays` | convention | 2 | 08, 10 |
| `overtime_paid_twice` | logic | 1 | 02 |
| `offset_added_twice` | logic | 1 | 04 |
| `overtime_left_out_of_paid_minutes` | convention | 1 | 05 |
| `times_with_and_without_zone_compared` | crash | 1 | 06 |
| `one_entry_per_day_worked` | logic | 1 | 06 |
| `break_at_start` | convention | 1 | 06 |
| `list_by_employee_before_week` | convention | 1 | 06 |
| `shift_all_in_week_of_its_start` | convention | 1 | 08 |
| `wrong_kind_of_container` | crash | 1 | 09 |
| `whole_shift_in_both_weeks` | logic | 1 | 09 |

Unclear cases:

- `pay_not_added_up_exactly` (all 10): only shows when the exact pay ends on half a cent. The code uses decimals of 28 digits, and the
  rate divided by 60 often doesn't fit in them. The spec says "added up exactly", so it is a mistake by the letter.
- **Same bug?** `break_judged_after_split`: 06 splits a shift by day, 07 by week. Counted as one bug.
- **Kind, convention or logic:** `pay_cut_to_whole_cents` (7 attempts), `overtime_in_input_order` (02, 05, 06, 10),
  `sunday_put_in_week_before` (05, 06, 08), `holidays_use_up_limit` (05, 08), `overtime_left_out_of_paid_minutes` (05),
  `whole_shift_in_both_weeks` (09, called logic).

## Deviations and oddities

- Some repairs, made alone, spoil inputs that were right by luck. I read these as two mistakes that cancel out: with all repairs made,
  nothing fails. I didn't trace each input. The counts:

- rating_update 02, `decay_grows_with_absence`: 4
- rating_update 02, `current_period_away_not_counted`: 8
- rating_update 02, `first_absence_counted_from_second_period`: 4
- rating_update 04, `pair_limit_not_for_collected_games`: 1
- rating_update 04, `equal_games_share_first_place`: 1
- rating_update 04, `absence_count_starts_below_zero`: 3
- shift_pay 02, `overtime_in_input_order`: 1
- shift_pay 05, `overtime_in_input_order`: 6

- shift_pay 08 needed the largest repair (a shift is listed under each week it touches, and minutes of other weeks are skipped). It is
  still a repair of the code, not a rewrite.
- sensor_rollup 10 doesn't load because of a line whose result is never used. The repair empties that line.
- No attempt contained text addressed to a reader or an AI. I ran no attempt outside the tool and opened nothing outside this folder.
- `scratch/` holds the scripts that wrote the label files and this report's tables.
