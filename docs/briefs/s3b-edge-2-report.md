# Report s3b, job 1, builder `edge-2`

## For the user

- Eight tasks now have a check of what the spec allows (`valid.py`) and a generator of edge inputs (`edge_inputs.py`):
  season_table, bus_timetable, field_parser, rating_update, uptime_report, survey_scale, version_pick, stock_expiry.
- The files list 298 edges. In 200 inputs (seed 1) each occurs at least 5 times.
- All 24 tests for these tasks pass: examples, random inputs and edge inputs are allowed by the specs, and the existing
  right solutions are accepted on all 200 edge inputs per task.
- No example or random input breaks its spec, and no sentence of a spec has to change.

| Task | Edges | Lowest counts in 200 inputs | Edges in the first 20 inputs |
|---|---|---|---|
| season_table | 28 | no-events 8, large 16, cut-off 26 | 28 |
| bus_timetable | 34 | midnight 8, holiday-runs 9, no-trips 9 | 32 |
| field_parser | 40 | empty 6, plus-apart 7, hash-indented 10 | 38 |
| rating_update | 36 | first-negative 6, no-periods 6, tie-name 11 | 34 |
| uptime_report | 40 | late-overlap 7, month-gap 11, overall-none 11 | 36 |
| survey_scale | 35 | no-sheets 7, large 13, half-odd 18 | 34 |
| version_pick | 41 | line-highest 6, line-ten 7, large 8 | 34 |
| stock_expiry | 44 | no-orders 6, not-arrived 6, split-all 8 | 40 |

## Deviations

- The counting script holds my own solution of each task, written from the spec, because many edges (ties, limits after
  rounding) show only in the result. It was used to count edges and gives the right output for all 24 examples. No wrong
  solution was written, and nothing was tuned on what a grader catches. It is not in the repo.
- The scratchpad folder is shared by all agents. Another agent's `c1.py` replaced mine, and I saw its first line in an
  error message (an import path, nothing about a task). I may have overwritten files of others there with the names
  `v.py`, `p.py`, `p2.py`, `p3.py`, `c1.py` or `c2.py`. I then listed that folder's file names once, and some name repairs
  and mutants. I opened none of them and moved to a folder of my own.
- The counts of the first four tasks were made before that. Their generators have only had long lines wrapped since, with
  the same output for seed 1.

## Decisions

- After counting, generators were changed to bring rare edges to 5 or more, and version_pick also because 88 of 200 inputs had
  nothing on offer (51 now, that being an edge too).
- Inputs are small (median 150 to 1,600 characters); roughly 1 in 10 to 1 in 20 is large.
- In rating_update, inputs without any period were made rarer (30 of 200 at first).
- `valid.py` also refuses what follows from a promise: places that no order with ties can give, and a report that would
  run past 2099.

## Open questions

- None that block. The specs are silent on a few things that `valid.py` therefore allows: a hold that starts before the batch
  arrives, a batch that expires before it arrives, an order for a product without batches.
