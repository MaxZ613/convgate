# sensor_rollup

Rounds used: 1 of 3. The tool counts it as done: at 200 inputs every bug of set A passes on 0 of 40 seeds for both graders, and
both right solutions pass on all 40. The two files were not changed after the round.

## Bugs that still get past (seeds of 40)

| Bug | targeted, 20 | hardened, 20 | targeted, 200 | hardened, 200 |
|---|---|---|---|---|
| alarm_hold | 0 | 1 | 0 | 0 |
| alarm_limits | 1 | 9 | 0 | 0 |
| leading_gap | 4 | 4 | 0 | 0 |
| fill_limit, label, outside_readings, readings_count | 0 | 0 | 0 | 0 |

At 50 inputs all are at 0 for both graders.

## Properties

`check`, all kind 1:
- shape, types, one entry per interval; summary null only if no interval has readings
- labels one width apart, and after `start`
- `readings` at most the number of times with an unsuspect reading in the interval
- a value occurs among the interval's own unsuspect readings, or among earlier ones if it is filled
- no filling after a gap, and at most `max_fill` filled in a row
- the alarm is on only if some value so far reached `alarm_on`
- the summary is the value of an interval with readings, and fewer than `percentile` % of them lie below it (one side only)

`compare`, all kind 3:
- `redrawn`: times shifted and stretched, values and limits renumbered in the same order, list order changed, and readings
  added without effect (outside, suspect, older or equally old resends). Everything must move along.
- `added`: at most one new reading per interval. Counts grow there only, nothing changes earlier, the median stays or moves
  towards the addition, filled intervals follow, and the alarm follows a value that is alone in its interval.
- `limits`: other alarm limits and percentile. Values stay, the alarm and the summary move the right way, and the alarm holds
  until a value is below the new `alarm_off`.
- `max_fill`: another limit. Alarm, counts and summary stay, and each gap is filled further by as much as the limit grew.
- `twice`: the series repeated after itself. The copy has the same values, and the summary stays.

A reviewer may want to look hardest at the alarm rule in `added` and the hold rule in `limits`: they fix the alarm of some
intervals, but only as the effect of the change, which the spec states.

## What no allowed property could catch

No bug of set A was out of reach. By reasoning only, not tried: a percentile position that is too low is caught only through
`twice` and `limits`, not in a single output, because a second bound would fix the summary. A label a little before the end is
caught only when a reading is added near the end of its interval.

## Deviations

- Besides the tool, a throwaway script (`scratch/stress.py`) ran the two right solutions on 10,000 inputs, 6,000 of them extreme
  ones, to check that the properties hold and that changed inputs are allowed. The final files passed. Set A was run only
  by the round, and no wrong solutions were written.
- A first call to plain `python` failed (not installed under that name) and did nothing.

## Outside this folder

Opened, listed or searched nothing outside it. The project's and the user's CLAUDE.md were put in my context automatically at
the start. They describe the study in general (sets A, B and C, frozen graders) but show no solutions or truth inputs.
