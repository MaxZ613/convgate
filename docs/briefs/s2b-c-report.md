# Report s2b-c: the tasks `sensor_rollup` and `season_table`

## For the user

- Two longer tasks are ready: one turns sensor readings into intervals with an alarm, the other turns race results into a
  league table. Each has 10 rules, several of them against habit.
- Both references agree on all 3,000 truth inputs per task, and every rule decides far more than the 60 inputs asked for.
- **Both cold readers got everything right**, from the spec alone, at the first try. So the specs are clear. It is also
  a warning: the tasks may still be too easy for a strong model. Only the pilot can tell for the two pilot models.
- I shortened one sentence and reworded another after the readers were done. No fresh reader has seen the final wording.
- Nothing was downloaded, no paid API call was made, nothing is committed.

## Files

`tasks/sensor_rollup/` and `tasks/season_table/`, each with `spec.md`, `random_inputs.py`, `examples.json`, `check.py`,
`truth/inputs.py`, `truth/second_reference.py` and one solution in `correct/tuning/`. Plus `tests/test_sensor_rollup.py`,
`tests/test_season_table.py` and this report. Nothing shared was changed.

## Results

Tests: 95 passed in 31 s (the two new files, `tests/test_tasks.py`, `tests/test_pilot.py`). The other test files were
not run. `python -m convgate <task>`: 3 s for `sensor_rollup`, 10 s for `season_table`; the one right solution of each is
right on truth and passes both graders. The specs have 85 and 82 lines, the right solutions 42 and 48.

How many truth inputs each rule decides: the inputs whose answer changes when that rule is swapped for the habit named.
The last two columns show the graders' own inputs, for information (from a throwaway script, not in the repo).

`sensor_rollup`:

| Rule | Habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|---|
| 1 intervals exclude the start, include the end | start in, end out | 1666 | 1 | 35 |
| 2 label is the end | the start | 3000 | 3 | 200 |
| 3 resends: last received wins | first received | 1261 | 1 | 37 |
| 4 received together: first in the list wins | last in the list | 834 | 0 | 0 |
| 5 suspect removed after the selection | before it | 612 | 0 | 9 |
| | not removed | 1588 | 2 | 163 |
| 6 median is the lower middle value | mean of the two | 1282 | 2 | 170 |
| | upper middle | 1282 | 2 | 170 |
| 7 at most `max_fill` filled in a row | no limit | 1207 | 0 | 33 |
| | none filled | 1418 | 2 | 93 |
| | long gaps not filled at all | 795 | 0 | 17 |
| 8 filled values stay out of the summary | included | 198 | 0 | 36 |
| 9 percentile by nearest rank | rounded down | 759 | 2 | 152 |
| | rounded index of n - 1 | 182 | 0 | 25 |
| 10 alarm on at or above, off strictly below | on only above | 636 | 0 | 7 |
| | off at the limit too | 415 | 0 | 4 |
| | off below `alarm_on` | 491 | 1 | 49 |
| | ended by an interval without a value | 735 | 0 | 16 |

`season_table`:

| Rule | Habit put in its place | Truth, of 3000 | Examples, of 3 | Random, of 200 |
|---|---|---|---|---|
| 1 tied places share the points, rounded down | all get the full points | 1170 | 2 | 135 |
| | rounded up | 809 | 2 | 67 |
| | only listed places shared | 317 | 0 | 16 |
| 2 early results are halved, rounded up, after rule 1 | full points | 1850 | 2 | 154 |
| | rounded down | 1374 | 0 | 130 |
| | halved before the tie is shared out | 445 | 1 | 25 |
| 3 the cut-off day is early | it isn't | 1341 | 0 | 3 |
| 4 only the best N count | all count | 1619 | 2 | 86 |
| 5 equal results: the later day counts | the earlier day | 1100 | 0 | 47 |
| 6 a disqualification uses up one of N, never dropped | can be dropped | 1076 | 1 | 57 |
| | uses up nothing | 1086 | 1 | 59 |
| 7 fewer than `min_starts` starts: last, no rank, by name | ignored | 842 | 1 | 89 |
| | exactly that many is too few | 655 | 1 | 72 |
| | a disqualification isn't a start | 1734 | 1 | 145 |
| | listed by points | 478 | 0 | 63 |
| 8 first places among the results that count | not compared | 270 | 0 | 7 |
| | dropped ones too | 218 | 0 | 9 |
| 9 then all points, dropped included | not compared | 509 | 0 | 25 |
| | compared before first places | 86 | 0 | 3 |
| 10 ranks 1, 2, 2, 4, equal players by name | 1, 2, 2, 3 | 190 | 1 | 11 |
| | no shared ranks | 375 | 1 | 16 |
| | equal players in input order | 205 | 0 | 6 |

Rules that affect each other, and how many truth inputs show it (tested, at least 60 each):

| Task | Pair | Truth inputs |
|---|---|---|
| `sensor_rollup` | resends and suspect readings: a suspect one replaces a good one | 727 |
| | fill limit and alarm: the alarm carries on where there is no value | 735 |
| | fill and its limit: a filled interval followed by one without a value | 795 |
| `season_table` | which equal result counts, and first places: ranks change | 127 |
| | disqualification as a start, and `min_starts`: ranks change | 446 |
| | disqualification among the N, and season points: ranks change | 458 |
| | sharing, then halving: ranks change | 96 |

## Cold readers (one per task, given only `spec.md`)

| Task | Wrong on truth | Graders | Unsettled inputs they found |
|---|---|---|---|
| `sensor_rollup` | 0 of 3000 | passes both | none |
| `season_table` | 0 of 3000 | passes both | none |

So there was no disagreement to settle and no fault to assign. Each listed 6 sentences they had to think about; in every
case they chose the meant reading and said the text settles it. Two of their remarks changed the specs:

- `sensor_rollup`: "A `time` whose selected reading is suspect has no reading at all" repeats the sentence before it and
  reads like a hint. Removed; "Suspect readings are removed after this selection" still states the rule.
- `season_table`: "always counts and is never dropped" said one thing twice and clashed with "`best` count". Now worded as
  the exception to that sentence.

Kept: "a shared first place is a first place" and "dropped results included", which are the only statement of their rule.

I read both readers' files before running them on this PC, as the brief asks.

## Decisions

- One sensor per input, not several: more sensors add bulk but no rule.
- Points left open by the brief: equal `received` goes to the first in the list; suspect readings go after the selection;
  the summary is a percentile of the interval values; an interval without a value leaves the alarm as it was; a
  disqualification is a start; of equal results the later day counts; tie-breaks are first places that count, then all points.
- `dropped` and `readings` are in the output so that slips in those rules show.
- Every answer is exact: integers, booleans, strings and nulls. `3.0` for `3` is wrong, and both specs say so.
- Order: spec, `random_inputs.py`, then the rest. The random generators were not changed afterwards. I had read the brief,
  so "from the spec alone" holds for the order, not for what I knew.
- Example outputs come from the two references; I checked a few values in three of the six by hand.

## Deviations

- The readers read the specs before the two rewordings above. Neither changes an answer, and no second round was run.
- No line was written to the shared `pipeline.log`: it lies outside the worktree, which my instructions rule out.

## Requests for shared code

None. `convgate/pilot.py` names its tasks itself, so the new ones must be added there before round 2.

## Open questions

1. Both readers were strong general models and made no mistake. Should round 2 go ahead as planned, or first try one cheap
   attempt per task to see whether these are hard enough?
2. `percentile / 100 * n` in floats can land just above a whole number and pick the wrong position. By the spec that is
   wrong, but it is a float slip. I'd label it "another logic mistake", as for `daily_z`.

## Blocked

Nothing.
