# Report s3b, job 2, builder right-2

## For the user

- Seven tasks now have four right solutions each instead of one: 21 new files, 7 for tuning and 14 kept aside.
- All 21 are right on all 3,000 truth inputs of their task, and both graders pass them.
- None was wrong at first, so no sentence in the specs was found that can be read in two ways.
- The tests of five tasks now fail, only because each expects exactly one solution in the folder. The fix is one line
  per test and is left to the planner.

| Task | Tuning | Kept |
|---|---|---|
| field_parser | regex_tokens | quote_pieces, statements_then_replay |
| rating_update | snapshot_dicts | new_state_per_period, grouped_by_pair |
| uptime_report | minute_sets | interval_algebra, elementary_slices |
| survey_scale | statistics_module | whole_numbers_by_scale, filled_in_sheets |
| version_pick | tuple_keys | version_class, filter_by_filter |
| stock_expiry | day_numbers | ledger_of_takes, one_product_at_a_time |
| port_rules | replay_per_block | bit_per_rule, split_when_needed |

## Deviations

- The five failing tests are `test_the_right_solution_passes_truth_and_the_graders` in `tests/test_field_parser.py`,
  `test_rating_update.py`, `test_uptime_report.py`, `test_survey_scale.py` and `test_version_pick.py`. They compare
  `list(paths)` with the one old file. The other tests in those files pass, and so do all tests of port_rules and
  stock_expiry, which only ask that the old file is there (`"correct/tuning/..." in paths`).
- A throwaway script outside the repo also compared all solutions of a task with each other on inputs of the largest
  size and on odd random ones (4,009 for field_parser, 300 each for port_rules and version_pick, 3 or 4 for the others).
  No answers differed, no solution changed its input, and the slowest call took 0.44 s (uptime_report/minute_sets).

## Decisions

- `stock_expiry/kept/batch_objects.py` was right, but nearly the same as the existing `day_by_day.py`, which I opened
  after writing mine. `ledger_of_takes.py` replaces it, so that one file was written after seeing the existing solution.
- Closest to an existing solution among those that stay: `rating_update/tuning/snapshot_dicts.py`. It takes the same
  steps as `player_objects.py`, with dictionaries instead of objects.

## Open questions

- Should the five tests be changed to the form port_rules uses?
- field_parser doesn't say whether a double quote that is never closed starts quoted text, which matters for a `#` after
  it. It can't change an answer: such a line is an error either way.
