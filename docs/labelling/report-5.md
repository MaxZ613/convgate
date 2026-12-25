# Labels of set C

> **For the user**
>
> - All 30 solutions are wrong, and all 30 come out right once the labelled mistakes are repaired (room_bookings: on its first 300 inputs).
> - 116 labels, 47 different bugs: 12 in stock_expiry, 15 in trailing_stats, 20 in room_bookings.
> - In stock_expiry and trailing_stats most bugs are broken conventions. In room_bookings most are crashes or slips in the logic.
> - 8 of 10 room_bookings solutions return text instead of a list, so any grader rejects them whatever else is wrong.
> - 26 labels carry a note for you to judge, mostly "logic or convention?" and "one bug or two?".
> - One real mistake (room_bookings 08, years with 53 weeks) has no label, as the 300 inputs don't show it.
> - I found no mistake in the specs or the references.

## stock_expiry

Wrong attempts: 10 of 10. Brought to "right": 10 of 10. Every mistake has `alone` or `only` above 0.

| Bug | Kind | Attempts |
|---|---|---|
| `undated_tie_ignores_units_left` | convention | 7 (01, 04, 05, 06, 07, 08, 10) |
| `orders_not_by_date` | convention | 5 (01, 04, 06, 09, 10) |
| `still_on_hold_on_release_day` | convention | 5 (04, 05, 06, 09, 10) |
| `on_hold_before_held_from` | convention | 4 (04, 05, 06, 10) |
| `count_includes_later_batches` | convention | 3 (03, 05, 07) |
| `refused_order_takes_stock` | logic | 3 (02, 05, 09) |
| `needs_a_package_outside_the_standard_library` | crash | 2 (06, 07) |
| `loops_over_the_unsorted_orders` | crash | 1 (03) |
| `tie_by_units_on_arrival` | convention | 1 (03) |
| `dated_tie_ignores_units_left` | convention | 1 (08) |
| `refused_order_is_null` | convention | 1 (08) |
| `product_not_yet_received_left_out` | convention | 1 (08) |

Unclear:
- `refused_order_takes_stock` (02, 05, 09): logic or convention. The code turns the order down but forgets to put the units back.
- `on_hold_before_held_from`: 04 does it only for holds with a release day, 05 only for holds without one, 06 and 10 for both. Counted as one bug.
- `dated_tie_ignores_units_left` (08): 08 ignores the units left in all ties. Counted as two bugs, as six others have only the undated half.
- `loops_over_the_unsorted_orders` (03): crash or logic.

The repair of `on_hold_before_held_from` in 05 breaks one input when made alone. With the other repairs in place nothing fails, so another mistake in 05 had hidden it there.

## trailing_stats

Wrong attempts: 10 of 10. Brought to "right": 10 of 10. Every mistake has `alone` or `only` above 0.

| Bug | Kind | Attempts |
|---|---|---|
| `equal_values_take_the_first_place` | convention | 8 (01, 02, 03, 04, 07, 08, 09, 10) |
| `flags_ignore_earlier_flags` | convention | 7 (03, 04, 05, 07, 08, 09, 10) |
| `half_away_from_zero` | convention | 6 (01, 03, 04, 05, 08, 10) |
| `samples_at_the_restart_left_out` | convention | 5 (02, 05, 06, 08, 09) |
| `restart_at_own_time_cuts_window` | convention | 4 (03, 05, 06, 09) |
| `same_time_in_reverse_order` | convention | 2 (02, 06) |
| `start_of_window_left_out` | convention | 2 (05, 08) |
| `sort_key_looks_into_the_list_being_sorted` | crash | 1 (03) |
| `rank_one_too_low` | logic | 1 (03) |
| `rank_without_the_trimmed_values` | convention | 1 (06) |
| `negative_mean_always_rounded_down` | logic | 1 (06) |
| `mean_cut_off_instead_of_rounded` | logic | 1 (08) |
| `flagged_not_reported_as_missing` | convention | 1 (09) |
| `rank_counts_flagged_values` | convention | 1 (09) |
| `output_is_the_input_reversed` | convention | 1 (09) |

Unclear:
- `negative_mean_always_rounded_down` (06): logic or convention. The code aims at the right rule; one wrong function undoes it.
- `flagged_not_reported_as_missing` and `rank_counts_flagged_values` (09): two more uses of the sentence behind `flags_ignore_earlier_flags`. Labelled separately, as each needs its own repair; one could count them as one.
- `half_away_from_zero` (08): hidden by the other rounding mistake there. It shows only once that one is repaired.

The repair of `mean_cut_off_instead_of_rounded` in 08 breaks 17 inputs when made alone: cutting off the decimals happened to be right for
exact halves, and once that is gone `half_away_from_zero` shows. With both repaired nothing fails.

## room_bookings

Wrong attempts: 10 of 10. Brought to "right": 10 of 10, on the first 300 truth inputs. Every mistake has `alone` or `only` above 0.

| Bug | Kind | Attempts |
|---|---|---|
| `returns_text_instead_of_a_list` | crash | 8 (01, 02, 03, 04, 05, 07, 08, 09) |
| `series_without_end_runs_on` | crash | 6 (01, 02, 03, 05, 09, 10) |
| `clash_only_on_the_same_day` | convention | 3 (05, 06, 07) |
| `crash_on_month_without_the_day` | crash | 3 (08, 09, 10) |
| `dates_before_period_ignored` | convention | 2 (01, 09) |
| `weekly_every_ignored` | logic | 2 (01, 07) |
| `move_wins_over_skip` | convention | 2 (04, 09) |
| `monthly_every_ignored` | logic | 2 (08, 09) |
| `month_without_the_day_jumps_to_january` | logic | 1 (02) |
| `series_ends_at_month_without_the_day` | logic | 1 (04) |
| `asks_a_time_of_day_for_its_day` | crash | 1 (04) |
| `blocked_by_is_a_time` | logic | 1 (04) |
| `blocker_with_the_earliest_series_date` | convention | 1 (05) |
| `blocked_by_holds_id_and_length` | logic | 1 (06) |
| `blocker_considered_first` | convention | 1 (06) |
| `missing_day_becomes_an_earlier_day` | convention | 1 (07) |
| `weeks_go_backwards` | logic | 1 (09) |
| `dates_after_period_ignored` | convention | 1 (09) |
| `refused_bookings_block_too` | logic | 1 (09) |
| `start_of_a_move_kept_for_later_dates` | logic | 1 (10) |

Unclear:
- `returns_text_instead_of_a_list` (8 attempts): called crash because of the wrong shape. The spec says "the return value must be a JSON value",
  which these attempts seem to have read as "JSON text". The Output section does ask for a list.
- `weekly_every_ignored` (01, 07) and `monthly_every_ignored` (08, 09): logic or convention. In 08 the code simply never uses `every` for
  monthly series, so there the case for logic is weakest.
- `series_ends_at_month_without_the_day` (04): logic or convention. The code's comment states the right rule.
- `refused_bookings_block_too` (09): logic or convention (which bookings count).
- `dates_before_period_ignored` and `dates_after_period_ignored` (09): one line of code, labelled as two bugs, as 01 has only the first.

Seen, but not labelled, as the 300 inputs don't show it:
- 08 counts the weeks since `first` as if every year had 52 weeks. After a year with 53 it picks the wrong weeks. By my own calculation
  (`scratch/weeks.py`, runs no attempt) this can matter in 0 of the first 300 truth inputs and in 5 of all 3000 (640, 1374, 1882, 2042, 2049).
- 07 and 08 stop making dates 365 and 400 days after `to`, so a booking moved into the period from a later date would be lost.

## Deviations and oddities

- `breaks` is 247, 148, 42, 247 and 247 for five repairs in room_bookings 01, 02, 03 and 05. Those attempts hung too often, so 247 (01, 03, 05)
  or 148 (02) inputs were never run in the first scoring. The tool takes such inputs as ones that passed, and counts them as newly
  broken when they fail. I take this to be the cause and not the repairs, as nothing fails with all repairs in place.
- The repair of a series without an end (room_bookings) sets a last day: the later of `to` and the latest date in `moves`.
- Two repairs widen `span` by 1 second instead of changing each comparison (trailing_stats 05 and 08). Times are whole seconds, so it's the same.
- No text in the attempts speaks to the reader. I saw nothing about how a grader did.
- I found no mistake in the specs or the references.
