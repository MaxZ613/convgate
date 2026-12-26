# sensor_rollup

**Rounds used:** 1 of 3. The round caught every bug of set A at 200 inputs for both graders; both right solutions passed on
all 40 seeds. Nothing was changed after it.

**Still past the graders** (seeds of 40; the same for the targeted and the hardened grader):

| Bug | 5 inputs | 20 | 50 | 200 |
|---|---|---|---|---|
| alarm_hold | 10 | 0 | 0 | 0 |
| alarm_limits | 11 | 0 | 0 | 0 |
| leading_gap | 19 | 1 | 0 | 0 |
| fill_limit, label, outside_readings, readings_count | 0 | 0 | 0 | 0 |

## Properties

On one output (`check`):
- Kind 1: keys, types, one entry per interval.
- Kind 1: labels are one width apart; every label is after `start`.
- Kind 1: an interval with readings has a value; a value occurs among the readings that are not suspect; the value of an
  interval with readings occurs among those in that interval.
- Kind 1: an interval without readings has no value or the one before it; at most `max_fill` filled in a row.
- Kind 1: the alarm goes on only at a value >= `alarm_on`, and off only at a value < `alarm_off`.
- Kind 1: the summary is null only without readings, else the value of an interval with readings, and at least
  `percentile` percent of those values are at or below it (lower bound only).
- Kind 2: the counts add up to the times inside the intervals; times with both suspect and other readings may go either way.

On a changed input (`changes`, `compare`), all kind 3:
- `same`: times moved and stretched, values and limits moved, new order, plus readings that must have no effect (outside,
  suspect, superseded, tied but later). Labels, values and summary move alike; counts and alarm stay.
- `append`: intervals added at the end, with one reading at or next to an alarm limit, or `max_fill` + 1 empty in a row.
  Earlier intervals stay; the spec states the added ones' value, filling and alarm.
- `extreme`: a highest or lowest reading added to some intervals. Counts go up by one; the median stays or can't move the
  other way, depending on whether the count was odd.
- `settings`: `max_fill` and `percentile` one up or down. One more or one fewer interval filled per gap; counts, labels and
  alarm stay; the summary stays if the percentile rounds up to the same position, else it moves no other way.

## For the reviewer: closest to the line

- The total of the counts has a lower and an upper bound. They meet if no time has both kinds of readings. It is a total, not
  an output field.
- "Value occurs in that interval" leaves one candidate if the interval has one reading.
- The two alarm conditions are necessary ones; that the alarm must go on or off is only tested by `append`.
- `append` states the value and alarm of the added intervals in full, as the effect of the addition.
- `settings` uses the rounding rule to tell whether two percentiles share a position, never which value stands there.

## What no allowed property could catch

Nothing in set A. By reasoning only, not tested: a summary that is wrong in the same way at neighbouring percentiles and not
too low could pass the hardened grader; an upper bound on it, next to the lower one, would have pinned the value.

## Deviations

- None from the rules. No wrong solution was written, and set A was run only in the round.
- `scratch/` holds an edit script and a stress test: only the two right solutions, on 12,000 inputs, 8,000 of them at the
  limits of the spec. No property rejected them and every changed input was allowed.
- Nothing outside this folder was opened. The session's own setup text had shown me the project's CLAUDE.md, which describes
  the study in general (its sets and rules) but no wrong solution.
