# Report: mistakes in the solutions of irrigation_plan, port_rules and bus_timetable

> **For the user**
>
> - All 31 wrong solutions could be repaired until they passed every test input: 16 irrigation, 10 port, 5 bus.
> - They hold 52 mistakes: 24, 17 and 11. Counting each kind of mistake once, there are 30 different ones.
> - 47 of the 52 are a stated rule handled another way, 3 are slips in the logic, 2 are crashes.
> - The most common: 11 of the 16 irrigation solutions ignore heavy rain that falls on an off day.
> - 13 of the 52 are marked "unclear". For most, the code hints that the author knew the rule and slipped. A person should decide.
> - Every mistake was shown by a test: repairing it removes failures. Two suspected mistakes (slow code) could not be shown, so I left them out.
> - I found no error in the three specs or their reference answers.

Counts are attempts. "Unclear" means that the label could be argued with; the reason is in `labels/<task>.json`.

## irrigation_plan: 16 wrong, 16 brought to "right", 24 mistakes

| Bug | Kind | Attempts | |
|---|---|---|---|
| `off_day_rain_starts_no_delay` | convention | 11 | 02 03 05 07 08 09 10 11 12 15 16 |
| `due_since_stays_first_due` | convention, unclear | 3 | 04 06 14 |
| `delay_counts_off_days` | convention | 2 | 07 10 |
| `starts_after_previous_run_ends` | convention | 2 | 07 10 |
| `skip_does_not_restart_rain_sum` | convention | 1 | 07 |
| `rain_during_delay_ignored` | convention | 1 | 10 |
| `ordered_by_last_watered` | convention | 1 | 10 |
| `waits_until_all_overlapping_end` | convention, unclear | 1 | 10 |
| `skipped_in_placing_order` | convention | 1 | 13 |
| `due_day_deleted_after_watering` | crash | 1 | 01 |

Unclear cases:

- `due_since_stays_first_due`: the code keeps a "due since" day but never moves it on. Another rule for the order, or a forgotten update (logic).
- `waits_until_all_overlapping_end`: another rule for the start time, or a search that steps too far (logic). It only shows once
  `starts_after_previous_run_ends` is repaired, because until then no two zones run at the same time.
- `due_since_stays_first_due` and `ordered_by_last_watered` both get the order wrong, but by different rules (first due day;
  last watering), so they are two bugs.

## port_rules: 10 wrong, 10 brought to "right", 17 mistakes

| Bug | Kind | Attempts | |
|---|---|---|---|
| `gap_ports_count_for_default` | convention | 4 | 01 04 06 09 |
| `gap_closed_by_rule_is_joined` | convention, unclear | 3 | 05 08 10 |
| `closed_gap_ports_counted_as_open` | convention | 2 | 02 10 |
| `reset_port_counts_as_ruled` | convention | 2 | 06 09 |
| `switched_off_rule_passes_no_protocol` | convention | 1 | 03 |
| `range_rule_is_highest_number` | convention | 1 | 03 |
| `any_is_for_neither_protocol` | convention, unclear | 1 | 07 |
| `gap_measured_one_too_long` | convention | 1 | 10 |
| `equal_rule_mistaken_for_first` | logic, unclear | 1 | 03 |
| `final_leaves_the_port_loop` | logic, unclear | 1 | 03 |

Unclear cases:

- `gap_closed_by_rule_is_joined`: in all three the author knew the rule (05 and 08 have a flag for it that is never set for closed ports; 10
  has a comment), so it may be logic. I chose convention, as the behaviour is a plain other rule: "any short gap is joined".
- `any_is_for_neither_protocol`: a comment says that a missing value means "any", but the word `any` itself is not tested for. May be logic.
- `final_leaves_the_port_loop`: one misplaced stop with two effects (the rule covers only its first port; later rules are still
  read). Could be counted as two, or as convention.
- `equal_rule_mistaken_for_first`: this search probably also causes the 5 timeouts of 03. It is counted once, as logic, not also as a crash.

## bus_timetable: 5 wrong, 5 brought to "right", 11 mistakes

| Bug | Kind | Attempts | |
|---|---|---|---|
| `early_departure_expected_early` | convention | 2 | 02 04 |
| `cancelled_taken_as_no_update` | convention, unclear | 1 | 01 |
| `board_window_by_planned_time` | convention | 1 | 01 |
| `sorted_by_time_of_day` | convention | 1 | 01 |
| `previous_service_day_left_out` | convention, unclear | 1 | 02 |
| `holiday_ignores_period` | convention | 1 | 02 |
| `exception_far_outside_period_ignored` | convention, unclear | 1 | 03 |
| `nothing_runs_on_holidays` | convention | 1 | 05 |
| `next_day_not_shifted` | logic | 1 | 02 |
| `minutes_added_to_a_plain_date` | crash | 1 | 01 |

Unclear cases:

- `cancelled_taken_as_no_update`: the code has a branch for cancelled departures that is never reached. May be logic.
- `exception_far_outside_period_ignored`: a shortcut that skips days before the exceptions are read. May be logic.
- `previous_service_day_left_out`: the label itself is not in doubt; it mostly shows once `next_day_not_shifted` is repaired.
- The three mistakes of 01 besides the crash only show with the crash repaired (`alone` 0, `only` 37, 41 and 18).

## Repairs that also break inputs

All repairs together leave no failure, so these come from two mistakes that hide each other. The causes are read from the code;
the tool doesn't name the inputs.

- irrigation 10, `delay_counts_off_days` and `off_day_rain_starts_no_delay` (1 each): a longer stop swallows the next rain day, which
  this solution ignores during a delay.
- bus 02, `previous_service_day_left_out` (40): yesterday's departures are then shown as today's, as the days are not shifted.
- port 10, `gap_measured_one_too_long` (19): more gaps are joined, which brings out the other two gap mistakes.
- port 03, `final_leaves_the_port_loop` (1): probably the same, with one of the other three mistakes. I did not trace it.

## Deviations and odd things

- **Two labels removed.** I first labelled 03 and 10 of port_rules as too slow with many rules, as both go through all rules for each of
  the 65535 ports. With only that left in, nothing failed (`alone` 0, `only` 0), so by the brief it is no label.
- **A tool error.** The first run on port_rules 10 stopped with `DockerFailed: ... was stopped or lost from outside: running`, after a reply
  over 1,000,000 bytes. It looks like a race in `container.why_lost`: the container still counts as running when the client has just
  ended. The second run went through. As the tool saves only at the end, the results of the other attempts were lost and run again.
- **"breaks" can mislead** for an attempt with inputs "not run" in `results/c_truth`: they count as inputs that didn't fail before.
- I read `convgate/set_c.py` in this folder to see how inputs are run. It says how set C was collected (which setting of the model,
  how many attempts). It says nothing about graders, and I saw nothing about how any grader did.
- No attempt contains text that speaks to the reader.

## Could I tell which solutions come from the same model?

Partly, by style. This is a guess that nothing here confirms.

- **One group:** irrigation 07 and 10, port 03 and 10, bus 01 and 02. They start with an unused `import json`, often use `defaultdict` or
  `ceil`, leave blank lines with spaces in them and put a short comment above each step. They hold 3 to 6 mistakes each, 25 of the 52.
- **The rest:** short names (`d`, `z`, `pe`, `cnt`), or long comments that quote and discuss the spec. They hold 1 or 2 mistakes each. I
  can't say whether these are one model or several.
- Nine of the eleven solutions with `off_day_rain_starts_no_delay` are of the second group and look much alike, so they may not
  be independent of each other.
