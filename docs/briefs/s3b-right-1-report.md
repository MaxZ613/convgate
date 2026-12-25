# Report s3b, job 2, builder `right-1`

## For the user

- All 7 tasks now have 4 right solutions, 2 for tuning and 2 kept aside. 21 are new, 3 per task.
- All 21 are right on every truth input and pass both graders. None was wrong at any point.
- No sentence in the 7 specs turned out to be readable in two ways.
- **5 of the 7 test files now have one failing test each,** because that test says the task has exactly one solution.
  The new solutions are not wrong. I left the tests alone; the planner needs to change that one line in each.

## Solutions

| Task | Tuning | Kept |
|---|---|---|
| invoice_run | flat_tables | decimal_quantize, fraction_bisect |
| loan_schedule | calendar_walk | event_list, summed_extras |
| shift_pay | minute_lists | cut_points, overlap_formula |
| cohort_retention | plain_definitions | day_numbers, time_order_sweep |
| sensor_rollup | number_buckets | groupby_stages, scan_per_interval |
| season_table | player_records | running_sums, drop_worst |
| bus_timetable | absolute_minutes | datetime_classes, lazy_merge |

## Tests

Run once per task: invoice_run 11 passed, loan_schedule 15 passed. One failure each in:

| Test | Result | The line that fails |
|---|---|---|
| `test_cohort_retention.py::test_the_table` | 36 passed, 1 failed | `rows == [[one solution]]` |
| `test_shift_pay.py::test_the_table` | 34 passed, 1 failed | `rows == [[one solution]]` |
| `test_sensor_rollup.py::test_the_right_solution_passes_truth_and_the_graders` | 34 passed, 1 failed | `list(paths) == [one solution]` |
| `test_season_table.py::test_the_right_solution_passes_truth_and_the_graders` | 37 passed, 1 failed | `list(paths) == [one solution]` |
| `test_bus_timetable.py::test_the_right_solution_passes_truth_and_the_graders` | 37 passed, 1 failed | `list(paths) == [one solution]` |

## Deviations

- After opening the existing solutions I replaced 4 tuning solutions that were too close to them (invoice_run,
  loan_schedule, shift_pay, cohort_retention). The 4 replacements were therefore written after seeing the existing
  solution, and take another route on purpose. All 14 kept solutions were written before.
- One command counted the solution files of all tasks with a pattern over `tasks/*/correct/`. Only the count was shown,
  no names. Nothing from the excluded files was opened or seen.

## Decisions

- `season_table/player_records` and `sensor_rollup/number_buckets` follow the same broad order of steps as the existing
  solutions, but choose readings, share ties and assign intervals differently. I kept them.
- One large input each for shift_pay, loan_schedule, cohort_retention, sensor_rollup and bus_timetable: all 4 solutions
  gave the same answer, in at most 0.07 seconds.

## Open questions

- Should the five tests list all four solutions, or only require that every solution found is right and passes?
  I suggest the second. Tasks of the other two `right` builders may need the same change.
