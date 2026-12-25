# Labels of set C, folder 3

> **For the user**
>
> All 35 wrong solutions (of 40) are labelled, and with their mistakes repaired all 35 pass every truth input.
> Every listed mistake is shown by a repair. I found no mistake in the specs or the reference answers.
> Loan: all 10 round to a hundredth of a cent instead of whole cents; 6 count interest from the wrong date, 6 add interest to the debt.
> Irrigation: all 10 let off days use up the rain delay; 8 never let two zones run at once.
> Season table: 7 of 8 crash on the same wrong date call, which hides their other mistakes. Port rules: the mistakes vary a lot.
> To decide 1: is the loan rounding one mistake or two (regular part, interest)? I kept two; it touches all 10 solutions.
> To decide 2: is returning the list as text (6 irrigation solutions) a wrong shape (crash) or a misread rule? I chose crash.
> To decide 3: several labels lie between slip (logic) and misread rule (convention); they are under "Unclear" per task.

## season_table

Wrong: 8 of 10 (01, 02, 03, 04, 05, 06, 08, 10). Brought to "right": 8 of 8.

| Bug | Kind | Attempts |
|---|---|---|
| `date_has_no_timestamp` | crash | 7: 01, 03, 02, 04, 05, 06, 08 |
| `negative_room_for_results` | logic | 4: 05, 06, 08, 10 |
| `tied_players_get_full_points` | convention | 2: 08, 10 |
| `tied_players_split_one_place` | convention | 1: 02 |
| `sorts_missing_place_with_numbers` | crash | 1: 04 |
| `missing_points_field` | crash | 1: 08 |

Unclear:

- `tied_players_split_one_place` (02): The code adds up a slice that always holds one place, so it may have been meant to add more (a slip, logic) rather than be a misreading.
- `negative_room_for_results` (05, 08, 10): The code sees that disqualifications use up `best` and only forgets that the rest can't go below 0, so it is taken as a slip; one could call it a missed convention, as the spec names this case.
- `negative_room_for_results` (06): The code sees that disqualifications use up `best` and only forgets that the rest can't go below 0, so it is taken as a slip; one could call it a missed convention, as the spec names this case. Here only the list of dropped results is wrong, not the points as in the other attempts; the cause is the same negative number.
- `tied_players_get_full_points` (10): The code sets out to add up the points of all tied places, but its list holds the same place again and again. So one could call it a slip (logic); its result is the same as that of attempt 08, which has no rule for ties at all.

## loan_schedule

Wrong: 10 of 10 (01, 02, 03, 04, 05, 06, 07, 08, 09, 10). Brought to "right": 10 of 10.

| Bug | Kind | Attempts |
|---|---|---|
| `regular_part_not_whole_cent` | convention | 10: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 |
| `interest_not_whole_cent` | convention | 10: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 |
| `interest_from_payment_date` | convention | 6: 01, 03, 05, 06, 07, 09 |
| `interest_added_to_balance` | convention | 6: 02, 03, 04, 05, 09, 10 |
| `paid_off_payment_not_listed` | convention | 1: 03 |
| `search_back_never_runs` | logic | 1: 04 |
| `earlier_extras_taken_off_again` | logic | 1: 05 |
| `first_period_has_no_days` | logic | 1: 08 |
| `uses_missing_package` | crash | 1: 10 |

Unclear:

- `regular_part_not_whole_cent` (01, 02, 03, 04, 05, 06, 07, 08, 09, 10): This mistake and the one about the interest both treat whole cents as if they were euros with two decimals. One could call them one mistake; they are kept apart because the spec has a separate rounding rule for each and each needs its own repair.
- `interest_not_whole_cent` (01, 02, 03, 04, 05, 06, 07, 08, 09, 10): This mistake and the one about the regular principal part both treat whole cents as if they were euros with two decimals. One could call them one mistake; they are kept apart because the spec has a separate rounding rule for each and each needs its own repair.
- `search_back_never_runs` (04): The code's own comment says 'use last working day of due month', so it set out to do nearly the right thing. One could still call it a wrongly handled payment date (convention).
- `first_period_has_no_days` (08): Taken as a slip, as a period from a date to itself makes no sense; one could also call it a wrong start of the first period (convention).

## irrigation_plan

Wrong: 10 of 10 (01, 02, 03, 04, 05, 06, 07, 08, 09, 10). Brought to "right": 10 of 10.

| Bug | Kind | Attempts |
|---|---|---|
| `off_days_use_up_delay` | convention | 10: 01, 02, 03, 04, 05, 06, 07, 08, 09, 10 |
| `rain_on_off_day_ignored` | convention | 9: 01, 02, 03, 04, 05, 06, 08, 09, 10 |
| `starts_after_earlier_runs_end` | convention | 8: 01, 02, 03, 04, 06, 07, 08, 10 |
| `returns_text_not_list` | crash | 6: 03, 04, 05, 06, 09, 10 |
| `skipped_in_placing_order` | convention | 3: 01, 03, 06 |
| `due_since_leaves_out_interval` | convention | 2: 03, 07 |
| `rain_during_delay_ignored` | convention | 2: 06, 08 |
| `skip_not_counted_as_watering` | convention | 2: 06, 10 |
| `skip_does_not_restart_rain` | convention | 1: 02 |
| `first_due_taken_as_today` | convention | 1: 04 |
| `undefined_name_in_flow_sum` | crash | 1: 05 |
| `least_overdue_first` | convention | 1: 05 |
| `starts_before_earlier_placed_zone` | convention | 1: 05 |
| `end_and_flow_read_as_start_and_end` | logic | 1: 06 |
| `runs_with_same_start_overwritten` | logic | 1: 06 |
| `longest_unwatered_first` | convention | 1: 08 |
| `jumps_past_first_free_minute` | logic | 1: 08 |

Unclear:

- `skip_does_not_restart_rain` (02): In attempts 06 and 10 a skip isn't counted as a watering at all; this one gets half of it right, so it is kept as another bug.
- `returns_text_not_list` (03, 04, 05, 06, 09, 10): Called a wrong shape; one could say that it misreads 'the return value must be a JSON value' (convention).
- `starts_after_earlier_runs_end` (03, 07): The repair also needs a search for a later start, as the code tries one start only; that is enough as long as zones never overlap, so it isn't listed as a mistake of its own.
- `due_since_leaves_out_interval` (03, 07): Attempt 08 also orders by the last watering, but there zones never watered all count as day 0 and `first_due` isn't used; kept as another bug.
- `least_overdue_first` (05): The code sorts by the number of days overdue, smallest first; that may be a slip in the direction (logic) rather than a misreading.
- `runs_with_same_start_overwritten` (06): Only shows once zones may overlap, that is, with starts_after_earlier_runs_end repaired.
- `longest_unwatered_first` (08): Close to due_since_leaves_out_interval (attempts 03 and 07), which does use `first_due` for zones never watered; one could call them the same bug.
- `jumps_past_first_free_minute` (08): Only shows once zones may overlap, that is, with starts_after_earlier_runs_end repaired.
- `off_days_use_up_delay` (10): The code's comment says 'Count non-off days for rain delay' but the code doesn't, so one could call it a slip (logic).

## port_rules

Wrong: 7 of 10 (01, 02, 03, 04, 05, 07, 09). Brought to "right": 7 of 7.

| Bug | Kind | Attempts |
|---|---|---|
| `largest_gap_not_joined` | convention | 2: 01, 02 |
| `gap_closed_by_rule_joined` | convention | 2: 01, 02 |
| `final_stops_ports_not_rules` | logic | 2: 07, 09 |
| `search_for_next_range_never_ends` | logic | 1: 01 |
| `gap_ports_counted_as_open` | convention | 1: 02 |
| `reset_closes_port` | convention | 1: 03 |
| `gap_ports_counted_for_default` | convention | 1: 03 |
| `too_slow_with_many_open_ports` | crash | 1: 04 |
| `joined_range_loses_first_part` | logic | 1: 04 |
| `any_close_rule_blocks_joining` | convention | 1: 04 |
| `range_runs_into_gap` | logic | 1: 05 |
| `switched_off_rule_passed_over_for_protocol` | convention | 1: 07 |
| `looks_up_first_equal_rule` | logic | 1: 07 |
| `highest_rule_number_named` | convention | 1: 07 |

Unclear:

- `largest_gap_not_joined` (02): Attempt 01 also stops one port too early, but still joins neighbouring ports when `max_gap` is 0. One could call these two bugs, or this one an ordinary off-by-one slip (logic).
- `gap_closed_by_rule_joined` (02): The code's comment says that it checks for ports closed by a rule, but it only looks for open ports, so one could call it a slip (logic).
- `final_stops_ports_not_rules` (07, 09): Taken as a slip, as the exit is in the wrong loop; one could call it a wrongly handled `final` (convention).

## Deviations and oddities

- The first run of the tool on port_rules stopped with `DockerFailed: container ... was stopped or lost from outside: running`, during attempt 02, and saved no evidence. That version returns results over the size limit. My reading, not tested: the Docker client ended just before its container, and `why_lost` takes that for an outside stop. I changed nothing in the tool and ran the task again, with 02 on its own; that went through at the first try.
- `breaks` above 0: in port_rules 01, 02, 04 and 07 the original stopped early, so the saved failures cover only its first inputs, and later failures of the original can be counted as new. In loan_schedule (1 input each) and irrigation_plan 08 (1 input each) the likely cause is an input that passed only because two mistakes cancelled out. I didn't look at these inputs one by one. With all repairs none of them fails.
- Some mistakes show only after others are repaired (`alone` 0, `only` above 0), such as `jumps_past_first_free_minute`.
- irrigation_plan and port_rules were tested partly at the same time, and other convgate containers that I had not counted on may have been running too. No result ended in "not run".
- No file in `attempts/` contains text addressed to the reader. Scripts that wrote the labels and this report are in `scratch/`.
