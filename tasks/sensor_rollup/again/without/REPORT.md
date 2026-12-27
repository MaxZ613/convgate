# sensor_rollup

Rounds used: 1 of 3. A rereading of the spec after it found nothing to change.
The right solutions pass on all 40 seeds at 5, 20, 50 and 200 inputs, on the plain random inputs, and on 6000 extra inputs
near the limits of the spec (`scratch/stress.py`), where every changed input was allowed.

## Properties of one answer (`check`), all kind 1

- Keys, types, `count` intervals, no negative number of readings.
- Labels lie one width apart, and all after `start`.
- No more readings used than there are different times.
- A value is the value of some reading that isn't suspect; an interval with readings has one.
- At most `max_fill` filled intervals in a row, and only after an interval with a value.
- The alarm is only on once a value has reached `alarm_on`.
- The summary is a value of an interval with readings, and is there if there is such an interval.
- Fewer than `percentile` in 100 of those values lie below the summary (an upper bound only).

## Changes (`changes`, `compare`), all kind 3

Each generated input gets up to six: the first three, both repeats, and one of the last three.

- no effect: readings outside the intervals, suspect ones, good ones replaced by a suspect one, resent ones that lose. Nothing
  changes.
- more intervals: intervals added at the end, with one reading or none. Old ones stay; the new ones follow from the added
  values (count, value, filling, alarm at and just below both limits).
- at the ends: a highest or lowest reading at the second at which an interval ends. Its count rises by one; the median
  stays or can't move away from the added value, by the rule of the lower middle value.
- repeated: the series twice. Same rows, copied values, same summary.
- repeated higher: the copy has higher values, and `percentile` is 50. The summary is the highest old value.
- moved: times shifted, values scaled and shifted with the limits, `received` later, other order. The answer moves along.
- fill limit: `max_fill` 0 or one higher. Only values of intervals without readings change, as the limit says.
- earlier start: empty intervals before the first. They have no value and no alarm; the rest stays.

No conserved total (kind 2) was usable: the number of used readings can only be bounded without working out the selection.

## What no allowed property could catch, or only weakly

- The exact alarm in the original intervals isn't checked, only in the added ones. A mistake that needs a special
  history of values is seen only by the targeted grader.
- The same goes for a wrong value that is some usable reading's value and stays consistent under all changes.
- A percentile position one too high from float rounding (such as 28 in 100 of 25 values) is caught only by the upper
  bound on the summary. If the reviewer strikes that bound, nothing in the hardened grader catches it.

## For the reviewer

The bound on the summary and the statements about the added intervals come closest to working out an answer. The first is
one-sided and doesn't fix the summary. The second speak only of intervals that the change added.

## Deviations

None. No wrong solutions were written or run. I saw nothing outside this folder; only the named Python was run. `check.py`
and the two right solutions were read, not copied.
