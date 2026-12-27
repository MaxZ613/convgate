# Report: labels for uptime_report, version_pick, rating_update, sensor_rollup

> **For the user**
> - All 35 wrong solutions were brought to "right": with every labelled mistake repaired, none fails a truth input the tool ran.
> - 44 mistakes were labelled, 21 different ones: 39 are broken conventions, 3 logic, 2 crashes.
> - The same mistakes return often: 10 of 13 uptime solutions count reports instead of probes, and 6 of 9 version solutions let 2.0-rc pass "below 2.0".
> - 17 of the 44 labels are marked as arguable, nearly all on one question: is it a broken convention or a slip in the logic?
> - The one worth deciding first is the "below" mistake, as it returns 6 times: the code checks the exception, but too late to matter.
> - I found nothing wrong in the four specs or the reference answers.
> - Nothing in the attempts spoke to the reader, and I saw no results of any grader.

"Shown" below means `alone` or `only` above 0. The tool's counts come from part of the inputs, so they are no totals.

## uptime_report: 13 wrong, 13 right, 15 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `reports_counted_not_probes` | convention | 10: 01, 02, 03, 04, 05, 07, 08, 09, 10, 12 |
| `gap_measured_from_minute_to_minute` | convention | 2: 11, 13 |
| `excused_minutes_count_as_down` | convention | 1: 04 |
| `stretch_ends_at_the_next_change` | logic | 1: 06 |
| `needs_a_package_outside_the_library` | crash | 1: 11 |

Unclear: the gap mistake could be called a counting slip. The missing package breaks a rule of the task, not a convention; its repair
adds a small stand-in for the package. The gap mistake in 11 is hidden until the program loads (`alone` 0, `only` 66).

## version_pick: 9 wrong, 9 right, 10 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `below_lets_in_unfinished_of_same_number` | convention | 6: 01, 03, 05, 06, 08, 09 |
| `equal_versions_highest_build_first` | convention | 2: 04, 07 |
| `upto_ignores_written_zeros_at_the_end` | convention | 1: 07 |
| `sort_negates_a_tuple` | crash | 1: 02 |

Unclear: in all six, `below` contains a check for the exception that can never take effect. By its outcome it is another rule
(convention); by its cause it could be logic.

## rating_update: 7 wrong, 7 right, 12 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `top_player_by_rating_not_peak` | convention | 3: 04, 05, 07 |
| `decay_grows_each_period` | convention | 2: 01, 02 |
| `floor_raises_low_ratings` | convention | 2: 01, 02 |
| `draw_worth_as_a_loss` | convention | 2: 02, 03 |
| `collected_games_not_reported` | convention | 1: 06 |
| `absence_counted_one_short` | convention | 1: 01 |
| `first_absence_restarted` | logic | 1: 01 |

Unclear: the kind of `decay_grows_each_period`, `absence_counted_one_short`, `collected_games_not_reported` and
`first_absence_restarted`, and whether the two absence mistakes in 01 are one. I kept them apart: repairing either leaves the other.

In 01, three repairs made alone break 4 to 8 inputs. The mistakes partly cancel out: the loss starts late but then grows, so
repairing one alone can spoil an answer that was right by luck. With the others repaired, each one shows clearly (`only` 37 to 170).

## sensor_rollup: 6 wrong, 6 right, 7 mistakes

| Bug | Kind | Attempts |
|---|---|---|
| `interval_includes_start_not_end` | convention | 3: 01, 03, 06 |
| `reading_on_a_boundary_is_dropped` | convention | 1: 05 |
| `gap_at_the_end_not_filled` | convention | 1: 02 |
| `filled_interval_restarts_the_fill_count` | logic | 1: 04 |
| `fills_one_interval_too_many` | convention | 1: 04 |

Unclear: 05 states the right rule and checks it, but looks up the interval by the opposite rule, so it could be logic. The two in 04
could each be the other kind. The first of them shows only once the second is repaired (`alone` 0, `only` 131).

## Deviations and odd things

- No deviations from the brief. `scratch/make.py` writes the label files.
- That the reference is right is supported by the repairs: all 35 repaired solutions agree with it. I didn't run the second reference.
- In several tasks, attempts fail on exactly the same inputs: nine in uptime_report, six in version_pick, three in rating_update
  (04, 05, 07) and three in sensor_rollup (01, 03, 06).

## Could I tell which come from the same model?

Partly, by style; this is a guess and nothing here can confirm it.

- One style imports `json` without using it and gives short headings or docstrings for each part: uptime 11, 13; version 04, 07;
  rating 01, 02; sensor 02, 04. Its mistakes are mostly its own; only `draw_worth_as_a_loss` also occurs outside it (rating 03).
- A second style thinks aloud in comments ("Let's redo this properly") and leaves dead code: most of the rest, such as uptime 01, 09, 10;
  version 03, 06, 09; sensor 03, 05, 06.
- Uptime 06 and version 02 are tidier, with short helpers and few asides, and may come from a third.
