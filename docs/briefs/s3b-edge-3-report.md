# Report s3b, job 1, builder edge-3

## For the user

- Eight tasks now have a check that says whether an input is allowed by the spec, and a generator of edge inputs:
  port_rules, click_sessions, trailing_stats, room_bookings, irrigation_plan, library_loans, rota_handover, grade_book.
- `tests/test_grader_inputs.py` passes for all eight (24 tests). The examples, 400 random and 400 edge inputs per task
  are all allowed, and the right solution's answers are accepted on 200 edge inputs per task.
- Every edge listed in the files occurs in at least 5 of 200 inputs (seed 1). The rarest is a sample with the value
  1,000,000 in trailing_stats, in exactly 5.
- As an extra check, 136 inputs broken on purpose were all refused by the input checks.
- Written from `spec.md`, `examples.json` and `random_inputs.py` only. No example or random input breaks its spec.

## Lowest counts in 200 inputs of seed 1

| Task | Rarest edges |
|---|---|
| port_rules | no rules 7; gap one below `max_gap` 11; tie with the default 12 |
| click_sessions | one event 7; no events 8; second leave 15 |
| trailing_stats | value 1,000,000 5; no samples 6; value -1,000,000 9 |
| room_bookings | no series 10; `times` over a month without the day 12; two rooms with the same start 12 |
| irrigation_plan | one zone 7; held back by the start of the one before 11; `open` 0 and `close` 1440 12 |
| library_loans | suspension starting two days after the earlier one ends 8; no loans 11 |
| rota_handover | report of one minute 10; swap of two vacant turns 13 |
| grade_book | result rounded up to the minimum 7; total rounded up to `from` 8; no assignments 8 |

Most other edges occur in 20 to 170 of the 200.

## Deviations

- The counting scripts were throwaway, as the brief asks, so the counts above can't be repeated from the repo.
- The scratch folder is shared by all builders. Another builder's script replaced my second counting script, and my
  `lib.py` and `c1.py` may have replaced files of theirs. I wrote mine again in a folder of my own; nothing in the
  worktree was affected. Listing that folder showed me file and folder names such as `attempts` and `repairs.py`. I
  opened none of them.

## Decisions

- After the first counts I raised edges that were rare (port_rules, room_bookings, irrigation_plan, grade_book). Nothing
  was tuned against solutions.
- Some generators keep a rough account of the state (latest event, due date, rounded mean) in order to hit a limit
  exactly. It only aims the input; expected answers still come from the reference.
- An input with a missing or extra key is not allowed ("exactly the keys shown" is said of the output only).

## Open questions

- None that block.
