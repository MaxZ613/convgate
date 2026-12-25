# Report s3b, job 1, builder edge-1

## For the user

- All eight tasks now have a check of what the spec allows (`valid.py`) and a generator of edge inputs (`edge_inputs.py`).
- The input tests pass: 24 of 24 (3 tests for each of 8 tasks). Examples, random inputs and edge inputs are all allowed, and
  the right solution in each task is accepted on all 200 edge inputs of seed 1.
- I counted 266 edges over the eight tasks. In 200 inputs of seed 1 the rarest occurs 7 times; the brief asks for 5.
- No example or random input broke its spec, and nothing in a spec or check needs to change.
- Written from `spec.md`, `examples.json` and `random_inputs.py` alone. No wrong solution was written or looked at.

| Task | Edges counted | Rarest three, inputs out of 200 |
|---|---|---|
| window_top | 28 | no events 11, totals near 2^53 11, 100 events 20 |
| utc_days | 32 | end of February 1900 or 2100 8, 2100-12-31 12, 1900-01-01 13 |
| daily_z | 30 | no events 8, an entry of exactly 0 13, lookback 60 20 |
| sensor_rollup | 36 | all readings outside 8, max_fill 0 with a gap 15, a filled value that would change the summary 15 |
| invoice_run | 33 | no invoices 13, 40 invoices 15, one tier 25 |
| loan_schedule | 38 | first payment on or before start 7, due on 29 February 8, a period to the 31st from an earlier day 8 |
| shift_pay | 33 | no shifts 14, only the break in the last week 15, a break of 0 minutes 28 |
| cohort_retention | 36 | no events 7, no activity types 12, no closing types 16 |

## Deviations

- The count script is throwaway and not in the repo, as the brief asks. So these counts can't be rerun from the repo.
- Some docstring lines name two or three edges; those are counted one by one.
- To count edges such as "a subtotal equal to the minimum" the script works out parts of the answer. The generators do the
  same where an input must land on such an edge.

- The scratch folder turned out to be shared: another agent overwrote one of my count scripts under the same name (`c1.py`), and
  mine may have overwritten one of theirs. I saw one line of theirs in an error message, an import line. I recounted
  utc_days, the only one of its four tasks changed since, with a new script in a folder of my own.

## Decisions

- "Every sum is below 2^53" (window_top, utc_days): `valid.py` applies it to all positive values together and all negative
  values together, so no order of adding can pass the limit.
- An empty list of customers, employees or users is allowed, since no spec sets a minimum. The generators never send one.
- window_top, cohort_retention: keys, ids and types may be any text, the empty one included.
- After the first count two choices changed, both to raise edges counted below 5: 29 February 2000 in utc_days (4), and a
  start on 28 February of a leap year in loan_schedule (3).

## Open questions

- loan_schedule: `first_due` can be a weekend at a month's end right after `start`, so the first payment moves back to `start`
  or before it. The spec's rules still give one answer, and the right solution agrees. It is an edge here; say if it should
  not be.
