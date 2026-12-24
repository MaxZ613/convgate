# Report s2-z: the task `daily_z`

## For the user

- The second kind of task works: "how unusual is each day compared with the days before it", with UTC days, gaps and the
  `n - 1` deviation all interacting.
- All 4 correct solutions pass everything. All 6 deliberately wrong ones are caught by the truth check.
- The three naive examples already catch 4 of the 6. The grader with 200 random inputs catches 5; it never notices a 0
  given where the answer should be "no score". These six only test the machinery; this is not a result.
- A fresh reviewer found one wrong number in my examples and one kind of mistake the truth check missed. Both are fixed.
- One thing to decide: a solution can follow every rule and still be marked wrong because of a tiny computer rounding
  error when all earlier days are equal. See open question 1.
- Nothing was downloaded, no model was called, nothing is committed.

## Files

`tasks/daily_z/` with the same files as `window_top`, and `tests/test_daily_z.py`. Nothing shared was changed.

## Results

Tests: 70 passed in 54 s (69 in `test_daily_z.py`, 1 in `test_end_to_end.py`). The other test files were not run.
`python -m convgate daily_z`: 29 s with other work on the PC (33 s in an earlier run); two runs printed the same bytes. The
two references agree on all 3,000 truth inputs.

    solution                                 truth                  naive    more examples
    correct/kept/epoch_sort_and_bisect       right                  passes   passes
    correct/kept/push_to_later_days          right                  passes   passes
    correct/tuning/datetimes_and_statistics  right                  passes   passes
    correct/tuning/sliding_sums              right                  passes   passes
    wrong/smoke/equal_totals_give_zero       wrong on 717 of 3000   passes   passes
    wrong/smoke/gaps_as_zeros                wrong on 1951 of 3000  rejects  rejects
    wrong/smoke/last_days_with_events        wrong on 1245 of 3000  rejects  rejects
    wrong/smoke/local_days                   wrong on 2072 of 3000  rejects  rejects
    wrong/smoke/population_deviation         wrong on 1443 of 3000  rejects  rejects
    wrong/smoke/zero_total_is_no_events      wrong on 330 of 3000   passes   rejects

Inputs that hold each case (`python tasks/daily_z/truth/boundaries.py`):

    case                                               random (of 200)   truth (of 3000)
    baseline reaches before the first day                          115              2046
    day whose events sum to 0                                        4               369
    day without events in the range                                180              2269
    equal baseline totals                                            0               717
    event after the last day                                       185              1014
    event at 00:00:00 UTC                                            0              2296
    event at 23:59:59 UTC                                            0              2333
    exactly 0 baseline totals                                       37               316
    exactly 1 baseline totals                                       60               543
    exactly 2 baseline totals                                       70               833
    gap inside a baseline                                          117              1664
    no events                                                        2                66
    offset moves an event out of the range                          15               586
    offset moves an event to another day                           174              2736
    offset of -00:MM moves an event to another day                   0              1185
    total exactly lookback + 1 days before                         103              1407
    total exactly lookback days before                             113              1967
    total of 0 in an unequal baseline                                6               285

## Floats and the size limits

At most 100 events of size at most 100 keep the sum of all totals' sizes at or below 10,000. A test tries every equal
baseline that fits (2 to 60 totals), and baselines where one total is off by 1, on four usual ways to get the variance:

| Formula | Equal totals | Worst relative error of the deviation |
|---|---|---|
| two passes | always exactly 0 | 1.1e-16 |
| Welford | always exactly 0 | 1.1e-13 |
| sum of squares minus squared sum over n | always exactly 0 | 9.3e-10 |
| mean of squares minus squared mean | always exactly 0 | 3.7e-9 |

The tolerance is 1e-6. **The brief's "every reasonable formula" can't be met by size limits, though.** A mean from
`sum(x / n)` already misses the 0 for 7 totals of 29, and one from `sum(xs) * (1 / n)` for 49 totals of 1. Both then give
a huge number instead of `null`, which breaks the spec. The truth inputs now show this: these two fail 20 and 53 of 3,000.
A sliding Welford that also removes old totals has the same weakness (reviewer's finding, not rerun since).

## Decisions

- Spec, then `random_inputs.py`, then the rest. The random generator was not changed afterwards. I had read the brief
  first, which lists what the truth inputs must stress, so "from the spec alone" holds for the order, not for what I knew.
- The spec's sizes line was reworded after the review; its limits stayed the same.
- One example has an evening event in New York that falls on the next UTC day, because an author showing offsets would
  likely include one. It is why the naive grader catches `local_days`.
- Offsets run from -12:00 to +14:00 in whole minutes, so `-00:30` is legal. Truth uses it often, since reading the hours
  as a number loses its minus sign.
- Smoke mistakes: my own choice of six, listed in the table.
- Extra check, not in the repo: 27 one-line changes to correct solutions. 24 fail on at least 512 truth inputs; the other
  3 stay correct (rounding to 6 decimals, a changed line that is never reached, treating a spread below 1e-9 as 0).

## Review findings (one fresh read-only reviewer)

| Finding | Outcome |
|---|---|
| High: example 3's second output was wrong (2.2912878) | Fixed: 2.5095057, checked by hand and by both references. The table can't show this, since graders use only the examples' inputs; a test does |
| Medium: some float formulas miss a deviation of 0, and truth didn't notice | Fixed: new truth inputs with 6 to 60 equal totals, a test, and the claim above narrowed |
| Low: the two checks disagreed exactly on the edge of the tolerance | Fixed: both now compare exactly; test added |
| Low: `check.py` could crash writing its message for a deeply nested answer | Fixed; test added |
| Low: truth never reached 2000-01-01 or 2099-12-31 | Fixed: both added |
| Spec: is 100 days inclusive, may offsets pass the limits, which dates have the year limit | Fixed in the spec |
| Spec: NaN, tuples, Decimal, changing `data`, "is 0" with float residue, invalid input | Not changed: "must be a JSON value", "independent" and the exact value settle them, or they affect nothing |
| Spec: possible give-aways, mostly "they do not count as 0, and no earlier day takes their place" | Kept: it states the rule once, in the brief's own words, and a vaguer text would be ambiguous |

The fixes were tested but not reviewed again.

## Deviations

- The "every reasonable float formula" guarantee holds for the four formulas above, not for all (see there).

## Requests for shared code

None needed. Possibly useful: a shared test that each `examples.json` output passes its own check, since a wrong output
stays invisible in the table.

## Open questions

1. A model that computes the mean as `sum(x / n)` and compares the deviation with 0 is wrong by the spec, but it is a float
   slip, not a misread convention. Under `rules.md` section 4 I'd label it "another logic mistake". Agreed?
2. The naive examples catch 4 of 6 smoke mistakes. If the study wants tasks with room for the better graders, the examples
   may be too good here. I left them natural.

## Blocked

Nothing.
