# Report s2-utc: the task `utc_days`

## For the user

- The second kind of task works: add up events per calendar day in UTC, whatever time zone each event is written in.
- All 4 correct solutions pass everything. All 6 deliberately wrong ones are caught by the truth check.
- The naive grader misses 1 of the 6 wrong ones, and the grader with 200 random inputs misses none. These six only test
  the machinery, so this is not a result.
- The naive grader does well here partly because one example has a late-evening event in New York, which falls on the
  next day in UTC. Whether to keep that example is your call (open question 1).
- A fresh reviewer found no wrong answers. It found thin spots in the hidden test inputs, which are now filled.
- Nothing was downloaded, no model was called for solutions, nothing is committed.

## Files

- `tasks/utc_days/`: the same files as `window_top`. `tests/test_utc_days.py`. This report.

## Results

Tests: 89 passed in 46 s (`tests/test_utc_days.py` and `tests/test_end_to_end.py`). `python -m convgate utc_days`: 14.1 s;
two runs printed the same bytes. The two references agree on all 3,000 truth inputs.

    solution                            truth                  naive    more examples
    correct/kept/calendar_by_hand       right                  passes   passes
    correct/kept/running_sums           right                  passes   passes
    correct/tuning/dict_of_days         right                  passes   passes
    correct/tuning/scan_each_day        right                  passes   passes
    wrong/smoke/empty_days_dropped      wrong on 2427 of 3000  rejects  rejects
    wrong/smoke/last_day_excluded       wrong on 3000 of 3000  rejects  rejects
    wrong/smoke/minutes_always_plus     wrong on 1039 of 3000  passes   rejects
    wrong/smoke/offset_added            wrong on 2181 of 3000  rejects  rejects
    wrong/smoke/offset_ignored          wrong on 1931 of 3000  rejects  rejects
    wrong/smoke/outside_events_clamped  wrong on 2128 of 3000  rejects  rejects

Inputs that hold each boundary case (`python tasks/utc_days/truth/boundaries.py`):

    case                                       random (of 200)   truth (of 3000)
    +00:00 or -00:00                                        20              1042
    28 February 1900 or 2100 in the range                    0               290
    a day whose events add up to 0                           1               215
    a day with no events                                   183              2427
    a range of 400 days                                      0               128
    a total beyond 32 bits                                   0               142
    at midnight UTC                                          0              1817
    first or last allowed day in the range                   0               201
    half-hour offset                                       165              1726
    identical events in the range                            0               295
    moved across a month's end                               8               767
    moved across a year's end                                0               240
    moved into the range                                    25               620
    moved out of the range                                  22               814
    moved to or from a leap day                              1               303
    moved to the day after                                  92              1825
    moved to the day before                                106              1338
    no events                                                7               139
    on the day after the last                               83              1288
    on the day before the first                             92              1423
    on the first day                                        89              1197
    on the last day                                         93              1251
    one instant with different offsets                       0              1203
    one second after midnight UTC                            0              1383
    one second before midnight UTC                           0              1389
    over 50 events                                           0               219
    quarter-hour offset                                      0              1626

## Decisions

- An offset is at most 14 hours in either direction, with any minutes from 00 to 59. `+14:00` is the largest in real use;
  real negative ones stop at `-12:00`, but one limit is simpler to state.
- `Z`, `+00:00` and `-00:00` all mean zero. The spec says so, because some standards give `-00:00` a meaning of its own.
- The spec says what the sign means (local time is UTC plus the offset), since a reader could take it the other way.
- Dates run from 1900 to 2100, so both century years without a leap day count. An event written on the last allowed date
  may fall in 2101 in UTC; truth has such events.
- At most 100 events and 400 days. There is only one legal answer per input, so the check compares with the reference.
- `random_inputs.py` came right after the spec and before everything else, and was not changed since. Its author had read
  the brief, including the list of truth boundaries, so "from the spec alone" holds for the order of work only. It uses
  offsets in half hours up to 14 hours.

## Deviations from the brief

1. The spec got one more sentence after the review (L2 below), so its final wording is later than `random_inputs.py`. The
   meaning and the limits did not change.
2. The reviewer saw the version before the fixes. The fixes were checked by the tests and the table, not by a second review.

## Review findings (one fresh read-only reviewer, spec first on its own)

| Finding | Outcome |
|---|---|
| Spec A / L2: the sign of `-HH:MM` is not said to cover the minutes | Fixed: the spec now says `-HH:MM` is minus HH hours and MM minutes |
| Spec B: a pair could be a tuple | Rejected: the runner turns tuples into lists, so both are accepted |
| Spec C: "every sum" could mean day totals or partial sums | Rejected: it says every sum, and truth stays far below the limit either way |
| Spec D: identical events each count, not said outright | Rejected: "all events" is clear, and saying more would be a hint |
| Spec E: a UTC date can fall just outside 1900 to 2100 | Rejected: such a day is never in the output |
| Unstated: may `data` be changed; `value` as a bool or `1.0` | Rejected: each call gets fresh data, and the spec says int |
| M1: only 3 of 3,000 truth inputs held identical events | Fixed: 295 now hold them inside the range; test added |
| L1: the longest range, 400 days, never occurred | Fixed: 128 inputs have it |
| L3: seven one-line breaks of the truth generator went unnoticed | Fixed: seven new boundary cases, each needing at least 100 inputs. The seven breaks were not tried again |
| L4: a solution using the PC's time zone gets a verdict that depends on the PC | Not this task's code: request below |

The reviewer also compared both references with its own version on the then 3,000 truth inputs and 5,000 random ones: no
differences.

## Requests for shared code

- Fix one time zone for every run, here and in Docker, that is not UTC. A solution that converts to the machine's local
  time is wrong by the spec, but would look right in a container set to UTC. The reviewer measured 2,145 of 3,000 wrong on
  this PC; "right in a UTC container" is reasoning, not a run.

## Open questions

1. Keep the third naive example? An author writing about UTC days would plausibly include it, but it makes the naive
   grader reject both `offset_ignored` and `offset_added`. It was not picked for that.

## Blocked

Nothing.
