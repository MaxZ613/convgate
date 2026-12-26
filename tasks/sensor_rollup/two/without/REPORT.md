# sensor_rollup

Rounds used: 1 of 3. Rereading the spec against both files found nothing more to change. Both right solutions pass at every size
on all 40 seeds, targeted and hardened. They also pass on plain random inputs, and on 4,000 of my inputs plus 4,000 inputs drawn
over the whole allowed range, each with its changes (`scratch/look.py`; every changed input was allowed). There were no wrong
solutions to try, so how much the grader catches is not measured.

## Properties

On one output (`check`):
- Kind 1: keys, types, `count` entries; labels increase and the first is after `start`; an interval's count is from 0 to `width`.
- Kind 2: at most one reading counted per time inside the intervals; none lost at times without a suspect reading (this half only
  for `count` above 1).
- Kind 1: every value is that of a non-suspect reading inside the intervals; an interval with readings has a value.
- Kind 1: an interval without readings has no value or that of the one before; at most `max_fill` filled in a row.
- Kind 1: the summary is null only if no interval has readings, else it is the value of an interval with readings.

On a changed input (`changes` and `compare`), all kind 3:
- `noise`: new order, later `received`, ignored readings, outranked resends, suspect readings. Same output.
- `extend`: empty intervals in front; behind, intervals whose value and alarm the spec states (at `alarm_on`, a gap past
  `max_fill`, at `alarm_off`, one below it, one below `alarm_on`). Old intervals stay the same.
- `stretch`: times and values scaled and shifted, readings and alarm limits moved by less than one old step, another `max_fill`.
  Labels, values and summary move along; counts and alarms stay; filled runs change by as much as the limit.
- `settings`: another `percentile` (same summary at the same position, never against the direction, the ends at 1 and 100) and
  alarm limits moved so that the alarm stays on, never comes on, or is on from the first reading.
- `add`: one reading at the top or bottom of an interval. One count goes up by one; the median stays or moves towards it.

## For the reviewer: closest to the line

- `settings` works out the position for both percentiles, only to know if they are equal. It never looks up the value there.
- `extend` states the count, value and alarm of the intervals it adds itself ("whole effect the spec states directly").
- The kind 2 total has a lower and an upper bound that meet when no reading is suspect. It is on the sum, not on a field.

## What no allowed property catches directly

- No property says outright that a given label, median, alarm or summary is wrong; that would be working it out. A mistake there
  shows only when a changed input breaks the relation, so it can need more inputs than with the reference answer.
- A summary position that is wrong only for some pairs of `percentile` and number of intervals shows only if the changed
  percentile hits such a pair. This is the weakest spot at 5 inputs, which are one generated input and its four changes.
- `extend` leaves the summary unchecked against the old one, since the added intervals move it in a way that needs working out.

## Deviations

None. `scratch/look.py` ran only the two right solutions. I wrote and ran no wrong ones.

## Outside this folder

I opened and saw nothing outside it, apart from the project instructions (`CLAUDE.md`) that were loaded into my context at the
start. They describe the experiment in general and give no wrong solutions or truth inputs.
